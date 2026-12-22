# Foreign catalog et connexions vers les sources Azure — DP-750
> Fiche détaillée du sujet « Foreign catalog » de [01 — Environnement Azure Databricks](../01-environnement-compute-uc.md). Objectif(s) officiel(s) : **Implement a foreign catalog by configuring connections**.

## L'essentiel en 5 lignes
- Principe : une **connexion** UC porte l'adresse et les identifiants ; un **foreign catalog** reflète une base ou un catalogue externe ; tout est en **lecture seule**.
- Azure SQL Database, Azure SQL Managed Instance et SQL Server : `TYPE sqlserver`, authentification par mot de passe ou **Microsoft Entra ID** (OAuth U2M ou M2M).
- Azure Synapse (SQL Data Warehouse) : `TYPE sqldw`, utilisateur et mot de passe ; pas de pushdown des jointures.
- **OneLake** (Fabric Lakehouse ou Warehouse) : **catalog federation** via un **Access Connector** (managed identity) ou un service principal ; DBR 18.0+, mode Standard.
- Compute : DBR 13.3 LTS+ en Standard ou Dedicated, ou warehouse **pro/serverless** ; le réseau doit joindre la source, et le **control plane** doit joindre l'endpoint OAuth Entra.

## Rappel : la chaîne connexion → foreign catalog → grants
- **Query federation** : la requête est poussée en JDBC vers la base ; elle tourne sur Databricks **et** sur la source.
- **Catalog federation** : Databricks lit directement le stockage objet du catalogue externe ; seul le compute Databricks travaille, d'où un coût et des performances meilleurs.
- Étapes : connexion (`CREATE CONNECTION`) → foreign catalog (`CREATE FOREIGN CATALOG`) → grants `USE CATALOG`, `USE SCHEMA`, `SELECT`. L'utilisateur final n'a besoin d'**aucun** droit sur la connexion pour lire.
- Le détail générique (pushdown, `remote_query`, catalog federation HMS et Glue, choix Federation / Lakeflow Connect / Spark JDBC) est dans [DE Pro — Lakehouse Federation](../../../02-databricks-de-professional/topics/02-ingestion-acquisition/07-federation.md). Cette fiche ajoute l'angle Azure.

### Privilèges

| Étape | Privilège |
|---|---|
| Créer la connexion | Metastore admin ou `CREATE CONNECTION` sur le metastore |
| Créer la connexion OneLake | `CREATE CONNECTION` **et** `CREATE STORAGE CREDENTIAL` |
| Créer le foreign catalog | `CREATE CATALOG` sur le metastore **et** (propriété de la connexion **ou** `CREATE FOREIGN CATALOG` sur elle) |
| Lire | `USE CATALOG` + `USE SCHEMA` + `SELECT` |

- Workspaces activés automatiquement pour UC (créés après le 9 novembre 2023) : les **workspace admins** ont `CREATE CONNECTION` et `CREATE CATALOG` par défaut.

## Sources fédérées utiles dans un énoncé Azure

| Source | Type | `TYPE` de connexion | Authentification |
|---|---|---|---|
| Azure SQL Database, Azure SQL Managed Instance, SQL Server | Query federation | `sqlserver` | Utilisateur/mot de passe ; **OAuth** (U2M) ; **OAuth Machine to Machine** (M2M, service principal) |
| Azure Synapse (SQL Data Warehouse) | Query federation | `sqldw` | Utilisateur/mot de passe |
| Microsoft Fabric **OneLake** (Lakehouse, Warehouse) | Catalog federation | `onelake` | **Managed identity** (Access Connector, recommandé) ou **service principal** |
| Autre workspace Databricks | Query federation | Voir la page de la source | Option `catalog '<catalogue distant>'` au lieu de `database` |
| Hive metastore legacy du workspace | Catalog federation | — | Migration progressive vers UC |

Autres sources de query federation documentées : MySQL, PostgreSQL, Teradata, Oracle, Amazon Redshift, Salesforce Data 360, Snowflake, Google BigQuery.

## Azure SQL Database et SQL Server
### Compte technique (utilisateur et mot de passe)

```sql
-- Secrets d'un scope adossé à Azure Key Vault
CREATE CONNECTION azsql_erp TYPE sqlserver
OPTIONS (
  host 'sql-erp-prod.database.windows.net',
  port '1433',
  user     secret('kv-erp', 'sql-user'),
  password secret('kv-erp', 'sql-password')
);

CREATE FOREIGN CATALOG IF NOT EXISTS erp_sql
USING CONNECTION azsql_erp
OPTIONS (database 'erp');

GRANT USE CATALOG, USE SCHEMA, SELECT ON CATALOG erp_sql TO `grp-finance-analysts`;
```

- Les identifiants viennent de **secrets**, jamais en clair. Deux façons :
  - `secret('<scope>', '<clé>')` : scope de workspace, par exemple adossé à **Azure Key Vault** ;
  - `{{secrets/<catalogue>.<schéma>.<secret>}}` : **secret Unity Catalog**. Le propriétaire de la connexion a besoin de `READ SECRET` ; les appelants ont seulement besoin de `USE CONNECTION`, sans droit sur le secret.
- Toutes les requêtes passent par le compte de la connexion : côté SQL, lui donner le **minimum** (rôle `db_datareader`, ou mieux, les seules tables utiles).
- TLS : `trustServerCertificate` vaut `false` par défaut. Pour une autorité de certification interne, fournir `userProvidedServerCertificate` (PEM), qui prime sur `trustServerCertificate`.

### Microsoft Entra ID : U2M ou M2M

| | **OAuth** (U2M) | **OAuth Machine to Machine** (M2M) |
|---|---|---|
| Jeton émis pour | L'utilisateur qui se connecte | L'application (service principal) |
| App registration Entra | Redirect URI `https://<workspace-url>/login/oauth/azure.html` | Redirect URI vide |
| Endpoint d'autorisation | `https://login.microsoftonline.com/<tenant-id>/oauth2/v2.0/authorize` | `https://login.microsoftonline.com/<tenant-id>/oauth2/v2.0/token` |
| Scope | `https://database.windows.net/.default offline_access` | — |
| Côté base | Principal Entra de l'utilisateur autorisé dans la base | Login et user créés pour l'application |

Étapes communes :
1. **Entra ID** → **App registrations** → **New registration** ; noter **Application (client) ID** et **Directory (tenant) ID** ; créer un **client secret**.
2. **API permissions** → **Azure SQL Database** → `user_impersonation` (délégué).
3. M2M : créer l'identité dans la base, puis lui donner la lecture :

```sql
-- Côté Azure SQL, connecté avec un compte Entra autorisé
CREATE LOGIN [app-dbx-federation] FROM EXTERNAL PROVIDER;
CREATE USER  [app-dbx-federation] FROM LOGIN [app-dbx-federation];
ALTER ROLE db_datareader ADD MEMBER [app-dbx-federation];
```

4. Azure SQL Managed Instance en M2M : l'identité de l'instance doit avoir le rôle Entra **Directory Readers**.
5. Dans Databricks : *Catalog* → **Add** → **Create a connection** → type **SQL Server** → *Auth type* **OAuth** ou **OAuth Machine to Machine** → host, port, client ID, client secret (ou référence à un secret UC), endpoint ; en U2M, **Sign in with Azure Entra ID**.

- L'échange du jeton OAuth part du **control plane** Databricks, pas du compute : le pare-feu de l'endpoint OAuth doit accepter les IP du control plane de la région.
- Choix : **M2M** pour un usage partagé et automatisé (un SP, pas de dépendance à un humain) ; **U2M** quand la base doit voir l'identité de la personne qui a créé la connexion.

### Pushdown SQL Server (rappel ciblé)
- Tous les compute : filtres, projections, `LIMIT`, fonctions partielles dans les filtres.
- DBR 13.3 LTS+ et warehouses : agrégats, opérateurs, tri avec `LIMIT`.
- **Jointures** : DBR 17.2+ et warehouses, en **Public Preview** (option *Join Pushdown for Federated Queries*). **Fonctions de fenêtre** : jamais poussées.
- Types : `datetime` et `datetime2` deviennent `TimestampType` (ou `TimestampNTZType` si `preferTimestampNTZ = true`) ; `money` et `decimal` deviennent `DecimalType`.

## Azure Synapse (SQL Data Warehouse)

```sql
CREATE CONNECTION synapse_dw TYPE sqldw
OPTIONS (
  host 'sqldws-demo.database.windows.net',
  port '1433',
  user     secret('kv-dw', 'user'),
  password secret('kv-dw', 'password')
);
CREATE FOREIGN CATALOG dw_legacy USING CONNECTION synapse_dw OPTIONS (database 'dw');
```

- Mêmes prérequis de compute que SQL Server (DBR 13.3 LTS+, warehouse pro/serverless 2023.40+).
- Pushdown : filtres, agrégats (`AVG`, `COUNT`, `MAX`, `MIN`, `SUM`, écarts-types, variances), opérateurs, tri avec `LIMIT` sur **tous** les compute ; **pas de jointures** ni de fonctions de fenêtre.
- Cas d'usage typique : interroger un entrepôt Synapse en cours de migration sans le recopier.

## OneLake (Microsoft Fabric) : catalog federation

```sql
-- 1. Storage credential sur l'Access Connector (Catalog Explorer > Create a credential > Azure Managed Identity)
-- 2. Connexion vers l'espace de travail Fabric
CREATE CONNECTION onelake_sales TYPE onelake
OPTIONS (
  workspace '<fabric-workspace-guid>',
  credential 'onelake_storage_cred'
);
-- 3. Foreign catalog sur un Lakehouse ou un Warehouse Fabric
CREATE FOREIGN CATALOG fabric_sales USING CONNECTION onelake_sales
OPTIONS (
  data_item '<data-item-guid>',
  item_type 'Lakehouse',
  create_volume_for_lakehouse_files 'true'
);
SELECT COUNT(*) FROM fabric_sales.silver.customer_details;
```

| Point | Détail |
|---|---|
| Objets Fabric supportés | **Fabric Lakehouse** et **Fabric Warehouse** |
| Compute | DBR **18.0+** en mode **Standard** (Dedicated non supporté) ; SQL warehouse **2025.40+** |
| Identité | **Access Connector for Azure Databricks** (managed identity, recommandé) ou service principal Entra (seul moyen en multi-tenant) |
| Droits côté Fabric | Rôle d'espace de travail **Contributor** au minimum, ou **Viewer** + permission d'item *Read all* (OneLake) ; *Read all with SQL analytics endpoint* ne suffit pas |
| Paramètres tenant Fabric | *Service principals can call Fabric public APIs*, *Allow apps running outside of Fabric to access data via OneLake*, *Use short-lived user-delegated SAS tokens* ; dans l'espace : *Authenticate with OneLake user-delegated SAS tokens* |
| Fichiers | Volume en lecture seule sur `/Files` du Lakehouse, sous le schéma `onelake-folders` |
| Limites | Lecture seule ; pas de types complexes, de vues ni de vues matérialisées ; options de connexion non modifiables ; colonnes qui ne diffèrent que par la casse refusées |

- Réseau : si l'espace Fabric bloque l'accès public, ajouter l'**ID de ressource de l'Access Connector** en *resource instance rule* (même tenant) ou passer par un **private endpoint** (autre tenant ; serverless via une NCC).
- Les commentaires des tables Fabric se synchronisent (DBR 18 LTS+ ou warehouse 2026.15+) et servent de contexte à Genie.
- Pour **écrire** dans OneLake, ce n'est pas la fédération : il faut une **external location OneLake**.

## Réseau : rendre la source joignable

| Situation | Solution documentée |
|---|---|
| Base et compute accessibles depuis Internet | Rien à faire |
| Base restreinte, compute classique | IP de sortie stable (NAT gateway sur le subnet du workspace) à autoriser, ou **Private Link** (même cloud) |
| Base restreinte, compute **serverless** | **Private endpoint rule** dans la **network connectivity configuration** (NCC) du workspace (supporté pour le connecteur SQL Server) |
| Compute avec restrictions de sortie (VNet injection) | Autoriser le nom d'hôte de la base dans le pare-feu, ou Private Link |
| DNS personnalisé | Ajouter le nom d'hôte de la base au DNS |
| Connexion OAuth | Le **control plane** doit joindre l'endpoint OAuth |

- Le trafic des requêtes fédérées va **directement** du compute à la base : ni Unity Catalog ni le control plane ne sont sur ce chemin (sauf l'échange OAuth).

## Tableaux de comparaison / de décision

| Besoin | Réponse |
|---|---|
| Rapports ponctuels sur la base Azure SQL de l'ERP, sans copie | Connexion `sqlserver` + foreign catalog |
| Aucun mot de passe SQL autorisé par la sécurité | Entra ID **M2M** (service principal) |
| Lire un Lakehouse Fabric depuis Databricks sans copie | **OneLake catalog federation** |
| Fabric dans un autre tenant Entra | Service principal présent dans ce tenant, `directory_id` du tenant Fabric |
| Gros volumes, faible latence, historique complet | Ingestion : Lakeflow Connect (connecteur SQL Server) ou Azure Data Factory, pas la fédération |
| Écrire dans la base source | Spark JDBC, pas la fédération (lecture seule) |
| Requête native dans le dialecte de la source | `remote_query` (`USE CONNECTION`) ; support par source à vérifier |
| Rotation du mot de passe sans casser la connexion | Secret UC `{{secrets/cat.sch.secret}}` ou scope Key Vault |

## Pièges d'examen
- Proposer un warehouse **classic** pour la fédération : il faut pro ou serverless.
- Donner `USE CONNECTION` aux analystes pour lire un foreign catalog : `USE CATALOG`, `USE SCHEMA` et `SELECT` suffisent.
- Écrire dans un foreign catalog (`INSERT`, `MERGE`) : lecture seule.
- Utiliser un compute **Dedicated** pour OneLake : seul le mode Standard est supporté.
- Croire qu'il suffit d'ouvrir le pare-feu au compute pour une connexion OAuth : l'échange de jeton vient du **control plane**.
- Choisir une **managed identity** pour un espace Fabric d'un autre tenant : une managed identity ne s'authentifie pas hors de son tenant, il faut un service principal.
- Attendre le pushdown des jointures sur Synapse ou des fonctions de fenêtre sur SQL Server.
- Confondre fédération (requête sur place) et ingestion (copie dans Delta).
- Mettre un mot de passe en clair dans `OPTIONS` au lieu d'un secret.

## Questions flash
1. Quelle valeur de `TYPE` pour Azure SQL Database ? Et pour Azure Synapse ?
<details><summary>Réponse</summary>

`sqlserver` (aussi pour Azure SQL Managed Instance et SQL Server) ; `sqldw` pour Synapse.
</details>

2. Quels privilèges faut-il pour créer un foreign catalog ?
<details><summary>Réponse</summary>

`CREATE CATALOG` sur le metastore, et la propriété de la connexion ou `CREATE FOREIGN CATALOG` sur elle.
</details>

3. Que signifient « OAuth » et « OAuth Machine to Machine » dans une connexion SQL Server ?
<details><summary>Réponse</summary>

OAuth = flux U2M (jeton émis pour l'utilisateur, redirect URI du workspace) ; OAuth Machine to Machine = flux M2M (jeton émis pour un service principal).
</details>

4. Quelle permission d'API ajouter à l'app registration ?
<details><summary>Réponse</summary>

Azure SQL Database → `user_impersonation` (permission déléguée).
</details>

5. Quelle commande T-SQL crée l'identité d'un service principal dans Azure SQL ?
<details><summary>Réponse</summary>

`CREATE LOGIN [app] FROM EXTERNAL PROVIDER;` puis `CREATE USER [app] FROM LOGIN [app];` et `ALTER ROLE db_datareader ADD MEMBER [app];`.
</details>

6. Quel runtime et quel mode d'accès pour la fédération OneLake ?
<details><summary>Réponse</summary>

DBR 18.0+ en mode Standard (Dedicated non supporté), ou un SQL warehouse 2025.40+.
</details>

7. Quels objets Fabric peut-on fédérer ?
<details><summary>Réponse</summary>

Les Fabric Lakehouse et Fabric Warehouse.
</details>

8. Comment un compute serverless joint-il une base Azure SQL fermée au public ?
<details><summary>Réponse</summary>

Par une private endpoint rule dans la network connectivity configuration (NCC) attachée au workspace.
</details>

9. Quel privilège sur un secret UC faut-il au propriétaire d'une connexion qui l'utilise ?
<details><summary>Réponse</summary>

`READ SECRET` ; les appelants n'ont besoin d'aucun droit sur le secret.
</details>

10. Quelles opérations ne sont jamais poussées vers Azure Synapse ?
<details><summary>Réponse</summary>

Les jointures et les fonctions de fenêtre.
</details>

## Points non confirmés
- Le statut (Preview ou GA) de la fédération OneLake n'est pas indiqué sur la page consultée (mise à jour le 17 décembre 2026) : à vérifier.
- Les noms d'hôtes, scopes et GUID des exemples sont fictifs.
- Le support de `remote_query` pour SQL Server et Synapse n'a pas été vérifié sur les pages de ces sources.

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/query-federation/ — query federation vs catalog federation, liste des sources (SQL Server, Synapse, OneLake…)
- https://learn.microsoft.com/en-us/azure/databricks/query-federation/sql-server — prérequis, privilèges, `CREATE CONNECTION ... TYPE sqlserver`, certificats, pushdown, types, endpoint OAuth et control plane
- https://learn.microsoft.com/en-us/azure/databricks/query-federation/sql-server-entra — U2M et M2M, app registration, redirect URI, endpoints, scope, `CREATE LOGIN ... FROM EXTERNAL PROVIDER`, Directory Readers
- https://learn.microsoft.com/en-us/azure/databricks/query-federation/sqldw — `TYPE sqldw`, pushdown sans jointures
- https://learn.microsoft.com/en-us/azure/databricks/query-federation/onelake — catalog federation OneLake : prérequis, Access Connector, paramètres Fabric, syntaxe, volume `/Files`, limites, réseau
- https://learn.microsoft.com/en-us/azure/databricks/query-federation/networking — chemins réseau, NCC serverless, OAuth depuis le control plane
- https://learn.microsoft.com/en-us/azure/databricks/security/secrets/unity-catalog-secrets — secrets UC dans les connexions, `READ SECRET`, syntaxe `{{secrets/catalog.schema.secret_name}}`
- https://learn.microsoft.com/en-us/azure/databricks/catalogs/create-catalog — `CREATE FOREIGN CATALOG`, options `database` et `catalog`
