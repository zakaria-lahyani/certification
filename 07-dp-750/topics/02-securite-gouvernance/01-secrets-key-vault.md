# Secrets et Azure Key Vault — DP-750
> Fiche détaillée du sujet « Key Vault et secrets » de [02 — Sécurité et gouvernance Unity Catalog](../02-securite-gouvernance.md). Objectif(s) officiel(s) : **Access Azure Key Vault secrets from within Azure Databricks**.

## L'essentiel en 5 lignes
- Principe : un secret ne s'écrit jamais dans le code ; on le lit au run par une référence (`dbutils.secrets.get`, `secret()`, `{{secrets/...}}`).
- Deux mondes : **secret scope du workspace** (Databricks-backed ou **Azure Key Vault-backed**) et **secrets Unity Catalog** (`catalog.schema.secret`).
- Un scope adossé à Key Vault est **en lecture seule** côté Databricks et exige le modèle **Vault access policy**, pas Azure RBAC.
- Droits d'un scope : `READ` < `WRITE` < `MANAGE`, au niveau du **scope entier** ; un secret UC a ses propres privilèges (`READ SECRET`).
- Pour donner Key Vault à plusieurs workspaces avec un droit par secret : schéma UC **adossé à Key Vault** via service credential et connexion.

## Les trois façons de stocker un secret sur Azure Databricks
La doc Azure Databricks (page *Secret management*, décembre 2026) compare trois options. À l'examen, le scénario donne presque toujours l'indice : « un seul workspace », « plusieurs workspaces », « droit par secret », « rotation dans Azure ».

| | Secret scope du workspace | Secret UC géré par Databricks | Secret UC adossé à Key Vault |
|---|---|---|---|
| Où vit la valeur | Base chiffrée Databricks, **ou** ton Key Vault (scope Key Vault-backed) | Unity Catalog | **Azure Key Vault** (UC ne stocke que le nom) |
| Visible depuis | **Un seul workspace** | Tous les workspaces qui voient le catalogue | Tous les workspaces qui voient le catalogue |
| Contrôle d'accès | ACL du **scope** (pas de droit par secret) | Privilèges UC sur le secret, le schéma ou le catalogue | Privilèges UC sur le secret, le schéma ou le catalogue |
| Rotation | Dans Databricks, ou dans Key Vault pour un scope Key Vault-backed | Dans Databricks | **Dans Key Vault**, rien à changer dans Databricks |
| Clé client (CMK) | Oui (CMK des *managed services*) | Oui (CMK sur le catalogue) | Chiffrement propre à Key Vault |

Où chaque type fonctionne :

| Surface | Secret scope | Secret UC |
|---|---|---|
| `dbutils.secrets` (notebook, job) | Oui | Oui : serverless **environment version 4+** ou **DBR 17.3 LTS+** |
| Fonction SQL `secret()` sur SQL warehouse | Oui | Non directement : via une UDF Python ou Scala UC |
| Propriété Spark et variable d'environnement du compute | Oui | **Non** |
| Connexion UC (Federation, Lakeflow Connect, Kafka) | Seulement en copiant la valeur avec `secret()` à la création | **Oui** : `{{secrets/catalog.schema.secret}}`, l'appelant n'a besoin que de `USE CONNECTION` |
| UDF Python / Scala UC | Non | Oui, clause `SECRETS` ; l'appelant n'a besoin que d'`EXECUTE` |
| Init scripts | Oui (via variable d'environnement) | **Non** |
| Databricks Connect, JAR compilés | Oui | Non |

Statut des secrets UC : documentés sur learn.microsoft.com en décembre 2026 ; statut exact (Public Preview ou GA) à vérifier.

## Scope adossé à Azure Key Vault (Key Vault-backed secret scope)
### Ce qu'il faut savoir
- Interface **en lecture seule** vers un Key Vault : on crée, modifie, fait tourner et supprime les secrets **dans Azure** (portail, `az keyvault secret set`, API *Set Secret*), jamais avec `databricks secrets put-secret`.
- **Modèle de permission** : le scope ne supporte que **Vault access policy**. Un Key Vault neuf est en **Azure RBAC** par défaut : il faut basculer le modèle (*Access configuration → Permission model → Vault access policy*) **avant** de créer le scope.
- À la création, Databricks accorde lui-même **Get** et **List** à l'application **AzureDatabricks** par une access policy.
- Qui crée : rôle **Key Vault Contributor, Contributor ou Owner** sur le Key Vault (même si l'accès Databricks existe déjà).
- Key Vault dans un **autre tenant** : le créateur doit pouvoir créer des service principals dans ce tenant, sinon erreur `Authorization_RequestDenied` (403).
- **Réseau** : si le pare-feu du Key Vault est actif, cocher **Allow trusted Microsoft services to bypass this firewall** (ou ouvrir à tous les réseaux).
- Les ACL étant au niveau du scope, un utilisateur qui lit le scope lit **tous les secrets du Key Vault**. Pour séparer, la doc recommande **plusieurs Key Vaults** (un par équipe ou application).

### Création pas à pas
1. Portail Azure → Key Vault → *Settings → Access configuration* → **Vault access policy**.
2. *Networking* → autoriser les réseaux choisis et cocher l'exception *trusted Microsoft services*.
3. Relever le **Vault URI** (DNS name, ex. `https://kv-dp750.vault.azure.net/`) et le **Resource ID** (*Settings → Properties*).
4. Ouvrir `https://<workspace-url>#secrets/createScope` : URL **sensible à la casse** (`createScope` avec un S majuscule).
5. Nom du scope (insensible à la casse), *Manage Principal* = **Creator** (Premium requis) ou **All workspace users**, DNS name, Resource ID → *Create*.
6. Vérifier : `databricks secrets list-scopes`.

```bash
# Côté Azure : Key Vault en mode access policy et secret
az keyvault create -g rg-dp750 -n kv-dp750 -l westeurope --enable-rbac-authorization false
az keyvault secret set --vault-name kv-dp750 --name sql-password --value '<valeur>'
az keyvault show -n kv-dp750 --query "{dns:properties.vaultUri, id:id}" -o json

# Côté Databricks : la CLI accepte aussi le type de backend
databricks secrets create-scope kv-dp750 --scope-backend-type AZURE_KEYVAULT --json @scope.json
databricks secrets list-scopes
```
Le contenu exact du JSON (`backend_azure_keyvault` avec `resource_id` et `dns_name`) et l'éventuelle obligation d'un jeton Entra ID pour cet appel sont à vérifier ; l'UI `#secrets/createScope` est la méthode documentée pas à pas.

### Nommage et limites (scope Databricks-backed, CLI)
- Nom de scope : unique dans le workspace, alphanumérique plus `-`, `_`, `@`, `.`, **128 caractères** au plus, insensible à la casse, **non sensible** (visible de tous).
- Clé de secret : 128 caractères au plus ; valeur : **128 Ko** au plus ; **1 000 secrets** au plus par scope.
- `databricks secrets create-scope <scope>` crée un scope Databricks-backed (CLI 0.205+) ; le créateur reçoit `MANAGE`.

## Droits sur un scope : READ, WRITE, MANAGE

| Niveau | Permet |
|---|---|
| `READ` | Lire les secrets du scope et **lister** leurs noms |
| `WRITE` | Lire et écrire (sans objet pour un scope Key Vault-backed, en lecture seule) |
| `MANAGE` | Lire, écrire et **gérer les ACL** |

```bash
databricks secrets put-acl kv-dp750 data-engineers READ          # groupe par son nom
databricks secrets put-acl kv-dp750 <application-id-du-sp> READ  # service principal = applicationId
databricks secrets list-acls kv-dp750
databricks secrets get-acl kv-dp750 data-engineers
databricks secrets delete-acl kv-dp750 data-engineers
```
- Accorder des droits sur un scope exige le **Premium plan**. Un `put-acl` sur un principal déjà présent **remplace** son niveau.
- Un utilisateur prend le niveau le plus fort dont il dispose (directement ou par groupe).
- Les **workspace admins** peuvent lire les secrets : la redaction ne les arrête pas.

## Lire un secret
```python
# Scope du workspace (Key Vault-backed ou Databricks-backed)
pwd = dbutils.secrets.get(scope="kv-dp750", key="sql-password")
dbutils.secrets.list("kv-dp750")              # métadonnées seulement

# Secret Unity Catalog (3 niveaux)
pwd = dbutils.secrets.get(catalog="main", schema="orders_app", key="db_password")
dbutils.secrets.list(catalog="main", schema="orders_app")
```
```sql
-- SQL (notebook ou SQL warehouse) : scope du workspace
CREATE TABLE IF NOT EXISTS ora_tab USING ORACLE
OPTIONS (url '<jdbc-url>', dbtable '<table>',
         user secret('kv-dp750', 'oracleUser'),
         password secret('kv-dp750', 'oraclePassword'));
```
```ini
# Configuration Spark du cluster (Public Preview) : une référence par propriété
spark.password {{secrets/kv-dp750/sql-password}}
# Variable d'environnement du cluster
SPARKPASSWORD={{secrets/kv-dp750/sql-password}}
```
- Spark config ou variable d'environnement : le **propriétaire du cluster** doit avoir `READ` sur le scope ; secret modifié → **redémarrer le cluster**.
- Tout utilisateur `CAN ATTACH TO` peut lire les variables d'environnement du cluster ; les secrets **ne sont pas** masqués dans `stdout` / `stderr` du driver.
- CLI : `databricks secrets get-secret <scope> <key>` renvoie la valeur en **base64** (décoder avec `jq -r .value | base64 --decode`), **sans** redaction.

## Redaction : utile, pas suffisante
- Une valeur lue par `dbutils.secrets.get()` ou une propriété Spark s'affiche `[REDACTED]`.
- SQL : les requêtes qui appellent `secret()` sont masquées quand c'est possible ; en DML, Databricks **bloque** l'écriture d'un secret en clair dans une table, sauf s'il est passé dans une fonction cryptographique (`sha()`, `aes_encrypt()`).
- La redaction ne vise que la **valeur littérale** : `secret[::-1]` ou une boucle caractère par caractère la contournent. La vraie protection, ce sont les **droits** (qui peut lire le scope, qui peut exécuter des commandes).

## Secrets Unity Catalog et schéma adossé à Key Vault
### Privilèges

| Pour… | Accorder |
|---|---|
| Lire la valeur (notebook, job, API) | `READ SECRET` (+ `USE CATALOG`, `USE SCHEMA`) |
| Voir le secret sans sa valeur | `BROWSE` sur le catalogue, ou `READ METADATA` |
| Changer la valeur | `WRITE SECRET` (ne donne **pas** la lecture) |
| Créer des secrets | `CREATE SECRET` sur le schéma ou le catalogue |
| Donner des droits à d'autres | Propriété, ou `MANAGE` |

```sql
GRANT USE CATALOG ON CATALOG main TO `sp-etl-appid`;
GRANT USE SCHEMA, READ SECRET ON SCHEMA main.orders_app TO `sp-etl-appid`;   -- secrets futurs inclus
GRANT USE SCHEMA, CREATE SECRET ON SCHEMA main.orders_app TO `orders-developers`;
```
- Quotas : **1 000 secrets par schéma**, **10 000 par metastore**. Pas visibles dans la recherche globale ni dans `information_schema`.
- Audit : `system.access.audit`, `service_name = 'unityCatalog'`, lecture = `action_name = 'getSecret'`.

### Adosser un schéma à Key Vault (external secrets)
1. Créer un **service credential** (access connector avec managed identity, voir [03 — Managed identities](03-managed-identities-access-connector.md)).
2. Donner à cette identité le rôle **Key Vault Secrets User** (ou une access policy *get* + *list*) : ici, **Azure RBAC est accepté**.
3. Créer une **connexion UC** de type `AZURE_KEY_VAULT` (`CREATE CONNECTION` sur le metastore) :
```bash
databricks connections create --json '{
  "name": "kv_conn", "connection_type": "AZURE_KEY_VAULT",
  "options": {"vault_name": "kv-dp750", "credential": "kv_service_cred"}}'
```
4. Dans Catalog Explorer, sur un schéma **vide de secrets**, *External secrets manager → Enable* → choisir la connexion (`USE CATALOG`, propriété ou `MANAGE` sur le schéma, `USE CONNECTION`).
5. `dbutils.secrets.list(catalog=..., schema=...)` lance l'import asynchrone (quelques minutes pour un gros coffre).

Règles : secrets **en lecture seule** dans UC ; un secret supprimé définitivement dans Key Vault disparaît au prochain import ; noms > 255 caractères ignorés ; `.` devient `:` et `/` devient `|` ; au-delà de 1 000 secrets, les plus anciens sont importés d'abord ; pas de cross-cloud ; chaque lecture interroge Key Vault (latence, coût). Les logs UC tracent le **principal Databricks**, les logs Key Vault tracent le **service credential**.

## Tableaux de comparaison / de décision

| L'énoncé dit… | Réponse |
|---|---|
| « Les secrets sont déjà gérés par l'équipe sécurité dans Key Vault », un workspace | **Scope Key Vault-backed** |
| Le scope Key Vault-backed échoue à la création, coffre neuf | Le coffre est en **Azure RBAC** : passer en **Vault access policy** |
| Ajouter un secret dans un scope Key Vault-backed avec `put-secret` | Impossible : **créer le secret dans Key Vault** |
| Un groupe ne doit lire qu'**un** secret sur dix | Scope séparé / Key Vault séparé, ou **secret UC** avec `READ SECRET` sur ce secret |
| Même secret dans 5 workspaces, rotation dans Azure | **Schéma UC adossé à Key Vault** |
| Les utilisateurs d'une connexion Federation ne doivent pas voir le mot de passe | Secret UC référencé dans la connexion (`USE CONNECTION` suffit) |
| Secret utilisé dans la Spark config d'un cluster | `{{secrets/<scope>/<key>}}`, owner du cluster en `READ` |
| Secret dans une requête SQL sur warehouse | `secret('<scope>', '<key>')` |
| Pare-feu Key Vault actif, scope inaccessible | Exception **trusted Microsoft services** |

## Pièges d'examen
- Croire qu'un scope Key Vault-backed fonctionne avec un coffre en **Azure RBAC** : seulement **Vault access policy**.
- Vouloir écrire un secret dans un scope Key Vault-backed depuis Databricks : il est **en lecture seule**.
- Penser que la redaction `[REDACTED]` empêche toute fuite : elle ne masque que la valeur littérale ; les workspace admins lisent les secrets.
- Accorder `READ` sur un scope Key Vault-backed en croyant ne donner qu'un secret : c'est **tout le coffre**.
- Mettre un mot de passe en clair dans la Spark config ou dans une variable d'environnement : toujours `{{secrets/...}}`.
- Lire un secret UC avec `dbutils` sur un DBR 15.4 : il faut **17.3 LTS+** ou serverless env 4+.
- Utiliser un secret UC dans un **init script** ou dans la Spark config : non supporté (scope du workspace).
- Confondre `WRITE SECRET` et `READ SECRET` : écrire ne donne pas la lecture.
- Oublier que le **propriétaire du cluster** (pas l'utilisateur) doit lire le scope référencé dans la Spark config.

## Questions flash
1. Quel modèle de permission Key Vault exige un scope Key Vault-backed ?
<details><summary>Réponse</summary>

**Vault access policy**. Azure RBAC n'est pas supporté ; un coffre neuf est en RBAC par défaut, il faut le basculer.
</details>

2. Quelles permissions Databricks reçoit-il sur le coffre à la création du scope ?
<details><summary>Réponse</summary>

**Get** et **List**, accordées à l'application AzureDatabricks par une access policy.
</details>

3. Quelle URL ouvre l'écran de création d'un scope Key Vault-backed ?
<details><summary>Réponse</summary>

`https://<workspace-url>#secrets/createScope`, sensible à la casse (S majuscule).
</details>

4. Quels champs du Key Vault faut-il saisir ?
<details><summary>Réponse</summary>

Le **DNS Name** (Vault URI) et le **Resource ID**, dans *Settings → Properties*.
</details>

5. Quels sont les trois niveaux d'ACL d'un scope, et lequel gère les droits ?
<details><summary>Réponse</summary>

`READ`, `WRITE`, `MANAGE` ; seul `MANAGE` gère les ACL.
</details>

6. Comment désigner un service principal dans `put-acl` ?
<details><summary>Réponse</summary>

Par son **applicationId** (un utilisateur par son email, un groupe par son nom).
</details>

7. Quelle syntaxe référence un secret dans la configuration Spark d'un cluster ?
<details><summary>Réponse</summary>

`spark.<propriété> {{secrets/<scope>/<clé>}}` ; une seule référence par propriété ; redémarrer après rotation.
</details>

8. Quel privilège UC permet de lire la valeur d'un secret UC ?
<details><summary>Réponse</summary>

`READ SECRET` (avec `USE CATALOG` et `USE SCHEMA`).
</details>

9. Quel rôle Azure donner au service credential d'un schéma UC adossé à Key Vault ?
<details><summary>Réponse</summary>

**Key Vault Secrets User** (ou une access policy *get* et *list*).
</details>

10. Taille maximale d'une valeur de secret et nombre maximal de secrets par scope ?
<details><summary>Réponse</summary>

**128 Ko** et **1 000** secrets par scope (référence CLI `put-secret`).
</details>

## Points non confirmés
- Statut (Public Preview ou GA) des secrets Unity Catalog et des schémas adossés à Key Vault : non affiché dans la page consultée (à vérifier).
- Contenu exact du JSON `databricks secrets create-scope --json` pour un backend `AZURE_KEYVAULT` et besoin éventuel d'un jeton Microsoft Entra ID pour cet appel (à vérifier).
- Nombre maximal de scopes par workspace : non relevé dans la doc actuelle.

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/security/secrets/ — comparaison des trois options, surfaces supportées
- https://learn.microsoft.com/en-us/azure/databricks/security/secrets/workspace-secret-scopes — scopes Key Vault-backed (access policy, Get/List, trusted services, `#secrets/createScope`), ACL, redaction
- https://learn.microsoft.com/en-us/azure/databricks/security/secrets/unity-catalog-secrets — secrets UC, privilèges, quotas, DBR 17.3 LTS, audit `getSecret`
- https://learn.microsoft.com/en-us/azure/databricks/security/secrets/external-secrets — schéma UC adossé à Key Vault, connexion `AZURE_KEY_VAULT`, Key Vault Secrets User
- https://learn.microsoft.com/en-us/azure/databricks/security/secrets/secrets-spark-conf-env-var — `{{secrets/...}}` dans la Spark config et les variables d'environnement (Public Preview)
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/cli/reference/secrets-commands — `create-scope --scope-backend-type`, `put-acl`, 128 Ko, 1 000 secrets
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-syntax-ddl-create-table-using — exemple `secret()` dans `OPTIONS`
