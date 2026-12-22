# Lakehouse Federation — Databricks DE Professional
> Fiche détaillée du sujet « Federation » de la mind map de [02 — Data Ingestion & Acquisition](../02-ingestion-acquisition.md). Section(s) du guide officiel : **Section 2 — Data Ingestion & Acquisition** (« *Configure Lakehouse Federation with governance across supported source systems, applying UC permissions and connection-level credentials* »).

## L'essentiel en 5 lignes
- **Principe** : Lakehouse Federation **regarde sur place** : on interroge une source externe sans copier, gouvernée par UC, en lecture seule.
- **Query federation** : requête poussée en **JDBC** vers une base (PostgreSQL, SQL Server, Snowflake…) ; compute Databricks plus compute de la source.
- **Catalog federation** : lecture **directe du stockage objet** d'un catalogue externe (Hive metastore, Glue) ; compute Databricks seul, moins cher.
- **Chaîne** : connexion (identifiants en `secret()`) → foreign catalog → grants `USE CATALOG`, `USE SCHEMA`, `SELECT` ; les lecteurs ne voient jamais les identifiants.
- **Limites** : DBR 13.3 LTS+ ou warehouse Pro/Serverless ; gros volumes et faible latence → Lakeflow Connect ; écriture → Spark JDBC.

## Query federation : la requête part en JDBC
### Fonctionnement
- « *With query federation, queries are pushed down to the foreign database using JDBC APIs* ». La partie poussée s'exécute sur la base source, le reste sur Databricks.
- Sources : MySQL, PostgreSQL, SQL Server, Oracle, Teradata, Amazon Redshift, Snowflake, Google BigQuery, Azure Synapse, Salesforce Data 360, Databricks (autre workspace).
- Cas d'usage : reporting ad hoc, POC, accès **live** à une base opérationnelle, données qu'on ne veut pas ingérer, chargement de MV à partir de sources externes (« *Databricks recommends loading external data using query federation when you are creating materialized views* »).

### Pushdown (exemple PostgreSQL)

| Toujours poussé | Poussé **dans les filtres seulement** |
|---|---|
| Agrégats, filtres, `LIMIT`, `OFFSET`, projections, `TABLESAMPLE` (sans remise), opérateurs booléens, arithmétiques (si ANSI activé), bitwise | Fonctions date/time/timestamp, mathématiques, diverses (`CAST`, alias…), chaînes |

```sql
EXPLAIN FORMATTED
SELECT region, sum(amount) FROM pg_sales.public.orders
WHERE order_date >= '2026-12-01' GROUP BY region;   -- montre la requête envoyée à PostgreSQL
```
- Vérifier le pushdown : `EXPLAIN FORMATTED` ou le **Query Profile** (voir [05 — Query profile](../05-cost-performance/06-query-profile.md)).

### Limites de la query federation
- **Lecture seule** (`INSERT`, `UPDATE` refusés sur une foreign table JDBC).
- Noms de tables et schémas convertis en **minuscules** ; collisions non résolues ; identifiants sensibles à la casse non fédérables pour Synapse et Redshift.
- **Pas de cache** : « *Databricks query caching (Result Cache and Disk Cache) is not supported for federated queries* ».
- Résultat d'une foreign table renvoyé par **un seul flux** : gros résultats → mémoire de l'executor saturée.
- Accès *Dedicated* : réservé aux utilisateurs **propriétaires** de la connexion.

## Catalog federation : lecture directe du stockage
### Fonctionnement
- « *With catalog federation, you directly access the foreign table in object storage* » ; UC « crawle » le catalogue externe pour peupler un foreign catalog, applique contrôles d'accès et audit ; la requête s'exécute **uniquement sur le compute Databricks**, sur les dernières métadonnées et partitions du catalogue externe.
- Sources : Hive metastore (legacy ou externe), AWS Glue, Snowflake, Salesforce Data 360, Palantir Foundry, Workday Data Connect.
- Écriture : lecture seule, sauf le **Hive metastore interne** fédéré, dont les foreign tables restent inscriptibles.
- Objets : connexion au **catalogue externe** + **storage credential** et **external location** couvrant les chemins des tables + foreign catalog avec les **chemins autorisés** (*authorized paths*) ; privilège **`CREATE FOREIGN SECURABLE`** sur l'external location pour déclarer ces chemins.
- Tables Iceberg étrangères (Glue, HMS, Snowflake Horizon) : **lecture seule** dans Databricks, support plateforme limité ; voir [01 — Formats](01-formats.md#iceberg-dans-unity-catalog-et-api-iceberg-rest).

### Rafraîchir les métadonnées
```sql
REFRESH FOREIGN CATALOG glue_cat;
REFRESH FOREIGN SCHEMA  glue_cat.sales;
REFRESH FOREIGN TABLE   glue_cat.sales.orders;
```
- UC rafraîchit automatiquement à la requête, mais Databricks recommande des `REFRESH FOREIGN ...` **planifiés** (Lakeflow Jobs), surtout juste après la création, pour la cohérence avec les moteurs externes et les performances.

### Cas d'usage
1. **Migration progressive** vers UC : on fédère le Hive metastore / Glue, on gouverne tout de suite dans UC, puis on migre table par table.
2. **Hybride long terme** : certaines données restent dans un catalogue externe à côté des tables UC.

| | **Query federation** | **Catalog federation** |
|---|---|---|
| Principe | Requête poussée en **JDBC** | Lecture **directe du stockage objet** |
| Compute | Databricks + source | **Databricks seul** |
| Coût / perf | Charge sur la source | « *more cost-effective and performance-optimized* » |
| Sources | Bases et entrepôts | Catalogues (HMS, Glue, Snowflake, Data 360, Foundry, Workday) |
| Objets | Connexion + foreign catalog | Connexion + storage credential / external location + foreign catalog |
| Écriture | Non | Non (sauf Hive metastore interne) |
| Usage | Ad hoc, BI, POC | Migration vers UC, hybride |

## La connexion porte les secrets
### Créer la connexion
```sql
-- metastore admin ou CREATE CONNECTION sur le metastore
CREATE CONNECTION pg_conn TYPE postgresql
OPTIONS (
  host 'pg.example.com',
  port '5432',
  user     secret('fed', 'pg_user'),       -- jamais en clair
  password secret('fed', 'pg_pwd')
  -- , userProvidedServerCertificate '<PEM>'   -- vérification TLS du serveur (prioritaire sur trustServerCertificate)
);
```
- La connexion = securable UC qui contient **chemin + identifiants**. Connexion toujours **chiffrée SSL**. Identifiants idéalement lus via `secret()` (secrets Databricks).
- Les utilisateurs finaux **n'ont jamais connaissance** des identifiants : ils interrogent avec leurs **grants UC** ; toutes les requêtes utilisent le compte technique de la connexion → bien choisir ses droits **côté source** (lecture seule, tables utiles).
- Auth : user/password pour la plupart des sources ; autres méthodes selon la source (ex. IAM pour RDS PostgreSQL, OAuth pour certaines bases ; voir la page de chaque source).

### Privilèges sur la connexion

| Privilège | Sur | Permet |
|---|---|---|
| `CREATE CONNECTION` | Metastore | Créer des connexions |
| `CREATE FOREIGN CATALOG` | Connexion | Créer un foreign catalog à partir de la connexion |
| `USE CONNECTION` | Connexion | Lister / voir la connexion, **réutiliser** la connexion (pipelines Lakeflow Connect, query-based) ; requis pour `remote_query` |
| `MANAGE` | Connexion | Gérer grants, propriété, suppression sans être owner |
| Owner | Connexion | Tout, dont créer des foreign catalogs |

- Pour **interroger** un foreign catalog, aucun droit sur la connexion n'est nécessaire : `USE CATALOG` + `USE SCHEMA` + `SELECT` suffisent.
- Workspaces activés automatiquement pour UC (créés après le 8 nov. 2023) : les **workspace admins** ont `CREATE CONNECTION` et `CREATE CATALOG` par défaut.
- Quota : **1 000 connexions** par metastore (relevable).
- Angle moindre privilège détaillé : [06 — Moindre privilège UC](../06-security-compliance/01-moindre-privilege-uc.md).

### `remote_query`, requête native (approfondissement)
```sql
SELECT * FROM remote_query('pg_conn', database => 'sales',
                            query => 'SELECT id, amount FROM public.orders WHERE amount > 100');
```
- Envoie une requête **dans le dialecte de la source** via la connexion. Syntaxe : `remote_query(connectionName, key => value, ...)`, paramètres nommés obligatoires ; PostgreSQL : `database` + `query` **ou** `dbtable`.
- Exige **`USE CONNECTION`** sur la connexion (ou `SELECT` sur une vue qui enveloppe l'appel) ; DBR **18 LTS+** ou SQL warehouse Pro/Serverless **2025.35+**.
- Plus puissant mais moins gouverné qu'un foreign catalog (pas de grants table par table).

## Créer le foreign catalog et accorder les droits
```sql
-- CREATE CATALOG sur le metastore + (owner de la connexion OU CREATE FOREIGN CATALOG sur elle)
CREATE FOREIGN CATALOG IF NOT EXISTS pg_sales
USING CONNECTION pg_conn
OPTIONS (database 'sales');

GRANT USE CATALOG, USE SCHEMA, SELECT ON CATALOG pg_sales TO `analysts`;
GRANT SELECT ON TABLE pg_sales.public.customers TO `crm_team`;   -- granularité table possible
```
- Un foreign catalog **reflète une base** externe : schémas et tables apparaissent dans UC (Catalog Explorer, lineage, audit, tags).
- Créer la connexion dans Catalog Explorer inclut l'étape foreign catalog.
- Les foreign tables peuvent être ajoutées à un **share OpenSharing** (matérialisées en default storage) : voir [05](05-opensharing.md).
- Ingestion à partir d'un foreign catalog : connecteurs **query-based** de Lakeflow Connect (`cursor_columns`), voir [04](04-lakeflow-connect.md).
- Gouvernance (commentaires, tags, découverte) : [07 — Gouvernance](../07-governance/04-decouverte.md).

### Requis de compute et réseau

| Compute | Exigence |
|---|---|
| Cluster | DBR **13.3 LTS+**, accès **Standard** ou **Dedicated** |
| SQL warehouse | **Pro** ou **Serverless**, version **2023.40+** (pas Classic) |
| Réseau | Le compute doit joindre la base (Private Link, peering, IP autorisées, règles serverless) |

## Scénarios de production
### Fédérer un SQL Server opérationnel pour la BI
1. Admin : `CREATE CONNECTION sqlsrv_conn TYPE sqlserver OPTIONS (host '...', port '1433', user secret(...), password secret(...))`.
2. Côté SQL Server : compte technique **en lecture seule** sur les seules tables utiles (la connexion agit pour tous les utilisateurs).
3. Ingénieur : `CREATE FOREIGN CATALOG erp USING CONNECTION sqlsrv_conn OPTIONS (database 'erp')` (avec `CREATE CATALOG` + `CREATE FOREIGN CATALOG`).
4. Grants : `USE CATALOG` / `USE SCHEMA` / `SELECT` au groupe BI ; tags et commentaires dans UC ; lineage et audit automatiques.
5. Si les dashboards deviennent lents ou chargent trop la base : **MV** alimentée par query federation, ou bascule vers **Lakeflow Connect** (CDC).

### Migrer un Hive metastore ou Glue vers UC
1. Storage credential + external location couvrant les chemins des tables.
2. Connexion au catalogue externe, puis foreign catalog avec les **authorized paths** (privilège `CREATE FOREIGN SECURABLE` sur l'external location).
3. Les utilisateurs interrogent tout de suite via UC (compute Databricks, pas de JDBC).
4. `REFRESH FOREIGN ...` planifiés tant que des moteurs externes écrivent encore.
5. Migration table par table vers des tables managées UC, puis retrait progressif du catalogue externe.

| Indice dans l'énoncé | Variante |
|---|---|
| « *JDBC* », « *pushdown* », base opérationnelle | Query federation |
| « *object storage* », « *Glue / Hive metastore* », « *Databricks compute only* » | Catalog federation |
| « *incremental migration to Unity Catalog* » | Catalog federation |
| « *ad hoc reporting*, *proof of concept* » | Query federation |

## Gouvernance appliquée aux données fédérées
- Un foreign catalog est un **catalogue UC comme un autre** pour la gouvernance : grants hiérarchiques (catalogue → schéma → table), propriétaire, commentaires, tags, recherche dans Catalog Explorer, **lineage** et **audit** des requêtes.
- Deux niveaux de contrôle se superposent : les **grants UC** (qui peut interroger quoi dans Databricks) et les **droits du compte technique** côté source (ce que la connexion peut lire au maximum). Le moindre privilège s'applique aux deux.
- Les identifiants ne sont stockés qu'une fois, dans la connexion ; leur **rotation** se fait en mettant à jour le secret ou la connexion, sans toucher aux grants des utilisateurs.
- Propriété : confier la connexion et le foreign catalog à un **groupe** (pas à une personne), et déléguer `MANAGE` plutôt que la propriété quand c'est possible (voir [07 — Propriété](../07-governance/06-propriete.md)).
- Les foreign catalogs peuvent alimenter des MV, des pipelines (ingestion query-based) ou des shares OpenSharing : la gouvernance UC suit la donnée jusque dans ces objets.

## Federation, Lakeflow Connect ou Spark JDBC ?

| Besoin | Outil |
|---|---|
| Requêtes ponctuelles, données fraîches, pas de copie | **Query federation** |
| Tables Glue / HMS / Snowflake à gouverner sans copie, compute Databricks | **Catalog federation** |
| Gros volumes, faible latence, CDC | **Lakeflow Connect** (« *recommends Lakeflow Connect if performance on higher data volumes and lower latency are priorities* ») |
| Écrire dans la base, source non supportée, contrôle du parallélisme | **Spark data source / JDBC** (connecteurs intégrés PostgreSQL, SQL Server, MySQL, Snowflake, Redshift ; driver JDBC via connexion UC ; data source Python PySpark) |
| Donner des données à un partenaire | OpenSharing |

## Tableaux de comparaison / de décision

| Énoncé | Réponse |
|---|---|
| « *query without copying, governed by UC* », base PostgreSQL | Query federation |
| Analystes ne doivent pas connaître le mot de passe | Identifiants dans la connexion (`secret()`), grants UC aux analystes |
| Ingénieur doit créer un foreign catalog sur une connexion existante | `CREATE CATALOG` (metastore) + `CREATE FOREIGN CATALOG` (connexion) |
| Analystes doivent seulement lire | `USE CATALOG`, `USE SCHEMA`, `SELECT` |
| Centaines de tables Glue, migration progressive | Catalog federation + storage credential / external location |
| Tableau de bord lent sur une foreign table | Vérifier le pushdown (`EXPLAIN FORMATTED`), matérialiser (MV) ou ingérer avec Lakeflow Connect |
| Mettre à jour une table de la base depuis Databricks | Pas Federation (lecture seule) : JDBC |
| SQL warehouse Classic qui échoue | Federation exige Pro ou Serverless |

## Pièges d'examen
- **Donner le mot de passe aux analystes** ou le mettre en clair dans `OPTIONS` : identifiants via `secret()` dans la connexion, grants UC aux utilisateurs.
- **Accorder `CREATE CONNECTION`** à des analystes qui veulent juste lire : excès de privilèges.
- **Croire que `USE CONNECTION` est requis pour interroger** un foreign catalog : non, les grants catalog/schéma/table suffisent.
- **Federation pour répliquer** ou pour de gros volumes à faible latence : Lakeflow Connect.
- **`INSERT INTO` une foreign table** JDBC : lecture seule.
- **Query federation pour Glue** : Glue est un catalogue, c'est de la **catalog federation**.
- **SQL warehouse Classic** ou DBR < 13.3 LTS : non supporté.
- **Fonction de chaîne dans le `SELECT`** en espérant un pushdown : poussée seulement dans les filtres.
- **Compter sur le result cache** pour accélérer une requête fédérée : non supporté.
- **Oublier les `REFRESH FOREIGN`** planifiés en catalog federation après des changements de schéma externes.

## Questions flash
1. Différence fondamentale entre query federation et catalog federation ?
<details><summary>Réponse</summary>

Query : requête **poussée en JDBC** à la base (compute Databricks + source). Catalog : lecture **directe du stockage objet** via les métadonnées du catalogue externe, compute **Databricks seul**.
</details>

2. Privilège pour créer une connexion ?
<details><summary>Réponse</summary>

Metastore admin ou **`CREATE CONNECTION`** sur le metastore.
</details>

3. Privilèges pour créer un foreign catalog ?
<details><summary>Réponse</summary>

`CREATE CATALOG` sur le metastore **et** (propriété de la connexion **ou** `CREATE FOREIGN CATALOG` sur la connexion).
</details>

4. Ce qu'il faut accorder à des analystes pour lire un foreign catalog ?
<details><summary>Réponse</summary>

`USE CATALOG`, `USE SCHEMA`, `SELECT` (aucun droit sur la connexion).
</details>

5. Requis de compute pour Federation ?
<details><summary>Réponse</summary>

DBR **13.3 LTS+** en accès Standard ou Dedicated, ou SQL warehouse **Pro / Serverless 2023.40+**.
</details>

6. Federation peut-elle écrire dans la base source ?
<details><summary>Réponse</summary>

Non, lecture seule (exception : Hive metastore interne fédéré). Pour écrire : Spark JDBC / data source.
</details>

7. Que recommande la doc quand les volumes sont gros et la latence critique ?
<details><summary>Réponse</summary>

**Lakeflow Connect**.
</details>

8. Commandes pour rafraîchir les métadonnées en catalog federation ?
<details><summary>Réponse</summary>

`REFRESH FOREIGN CATALOG | SCHEMA | TABLE ...`, à planifier dans un job.
</details>

9. Comment vérifier ce qui est poussé à la source ?
<details><summary>Réponse</summary>

`EXPLAIN FORMATTED` ou le Query Profile.
</details>

10. Où sont stockés les identifiants, et comment les protéger ?
<details><summary>Réponse</summary>

Dans la **connexion** UC, de préférence via `secret('scope', 'key')` ; la connexion est toujours chiffrée SSL.
</details>

## Sources
- https://docs.databricks.com/aws/en/query-federation/ — query vs catalog federation, sources, lecture seule, objets, recommandation Lakeflow Connect, alternative Spark data sources
- https://docs.databricks.com/aws/en/query-federation/database-federation — fonctionnement JDBC, privilèges, MV, pas de cache, minuscules, limites
- https://docs.databricks.com/aws/en/query-federation/postgresql — compute (DBR 13.3 LTS+, warehouses Pro/Serverless 2023.40+), privilèges, `CREATE CONNECTION` avec `secret()`, `CREATE FOREIGN CATALOG`, pushdowns
- https://docs.databricks.com/aws/en/query-federation/catalog-federation — accès direct au stockage, sources, `REFRESH FOREIGN`, cas d'usage, écritures HMS interne
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/access-control/privileges-reference — `CREATE CONNECTION`, `CREATE FOREIGN CATALOG`, `USE CONNECTION` (`remote_query`), `CREATE FOREIGN SECURABLE`, `MANAGE`
- https://docs.databricks.com/aws/en/query-federation/sql-server — `CREATE CONNECTION ... TYPE sqlserver`, options `host`, `port`, `user`, `password`
- https://docs.databricks.com/aws/en/query-federation/remote-queries — `remote_query` : `USE CONNECTION`, DBR 18 LTS+, options PostgreSQL
- https://docs.databricks.com/aws/en/resources/limits — 1 000 connexions par metastore
