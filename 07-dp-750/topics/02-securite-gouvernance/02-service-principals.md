# Service principals et accès aux données — DP-750
> Fiche détaillée du sujet « Service principals » de [02 — Sécurité et gouvernance Unity Catalog](../02-securite-gouvernance.md). Objectif(s) officiel(s) : **Authenticate data access by using service principals** ; **Grant privileges to a principal (user, service principal, or group) for securable objects in Unity Catalog**.

## L'essentiel en 5 lignes
- Principe : l'automatisation (jobs, CI/CD, ADF, applications) tourne sous un **service principal**, jamais sous un humain ; ses droits UC décident des données lues.
- Deux familles : **Azure Databricks managed** (recommandé pour Databricks seul) et **Microsoft Entra ID managed** (quand il faut aussi accéder à d'autres ressources Azure).
- Authentification : **OAuth M2M** Databricks (recommandé) ; jeton **Entra ID** (client credentials, resource `2ff814a6-...`) ; PAT en dernier recours.
- Données : `GRANT ... TO` l'**application ID** du SP ; un job choisit le SP en **Run as** (rôle *Service principal: User* requis).
- Stockage ADLS : par **external location** UC (managed identity) ; la config Spark OAuth avec secret de SP est un **pattern legacy**.

## Deux sortes de service principals sur Azure Databricks
Un service principal est une identité **API-only** pour les outils automatisés. Il se gère comme un utilisateur : rôle d'admin, membre de groupes, grants Unity Catalog, permissions sur les jobs et le compute.

| | Azure Databricks managed | Microsoft Entra ID managed |
|---|---|---|
| Où il est créé | Dans Azure Databricks (compte ou workspace) | **App registration** dans Microsoft Entra ID, puis ajout à Databricks par son **Application (client) ID** |
| Authentification à Databricks | OAuth Databricks, PAT | OAuth Databricks, **jetons Microsoft Entra ID** |
| Accès à d'autres ressources Azure | Non | **Oui** (Storage, Key Vault, ADF…) avec la même identité |
| Recommandation Databricks | **Par défaut** pour l'automatisation Databricks | Quand il faut s'authentifier **à la fois** à Databricks et à d'autres ressources Azure |
| Synchronisation depuis Entra | Sans objet | **Automatic identity management** (le SCIM ne synchronise pas les SP) |

- Avec **identity federation** (cas par défaut), on ajoute le SP au **compte** (account console → *User management → Service principals*), puis on l'assigne au workspace.
- Dans le SQL et les API, un SP se désigne par son **application ID** (un GUID), jamais par son nom d'affichage.
- Les **system / application service principals** (gérés par Databricks pour Predictive Optimization, refresh planifié de dashboards…) apparaissent dans les logs ; on ne peut ni les créer ni les usurper.

## Qui gère, qui utilise

| Rôle | Peut |
|---|---|
| Account admin | Ajouter des SP au compte, les assigner aux workspaces ; est **Service principal: Manager** de tous les SP du compte |
| Workspace admin | Ajouter des SP au workspace ; Manager des SP qu'il crée |
| **Service principal: Manager** | Gérer les rôles sur le SP, déléguer le rôle Manager |
| **Service principal: User** | **Lancer des jobs en tant que** ce SP (Run as) |

- Le créateur devient Manager, mais **pas** User : pour l'utiliser comme run-as, il doit s'attribuer **explicitement** le rôle User.
- Run as d'un job : CAN MANAGE ou IS OWNER sur le job **et** rôle *Service principal: User* sur le SP. Détail des ACL : [DE Pro — ACL du workspace](../../../02-databricks-de-professional/topics/06-security-compliance/02-acl-workspace.md).
- Les grants UC vérifiés au run sont ceux du **run-as**, pas ceux de la personne qui clique sur *Run now*.

## S'authentifier à Azure Databricks avec un service principal
### OAuth M2M (recommandé)
- Secret OAuth généré dans Databricks (onglet *Secrets* du SP), échangé contre un jeton d'accès court renouvelé par les outils.
- Variables : `DATABRICKS_HOST`, `DATABRICKS_CLIENT_ID`, `DATABRICKS_CLIENT_SECRET`. Détail CI/CD et fédération OIDC : [DE Associate — Sécurité CI/CD](../../../01-databricks-de-associate/topics/05-cicd/06-securite-ci.md).

### Jeton Microsoft Entra ID (SP Entra)
À utiliser seulement quand le même SP doit aussi accéder à d'autres ressources Azure.
```bash
# Unified authentication : variables lues par la CLI, les SDK et Terraform
export DATABRICKS_HOST=https://adb-1234567890123456.7.azuredatabricks.net
export ARM_TENANT_ID=<tenant-id>
export ARM_CLIENT_ID=<application-client-id>
export ARM_CLIENT_SECRET=<client-secret>       # à lire depuis un coffre, jamais en dur
databricks clusters list
```
```bash
# Jeton manuel (déconseillé : expire en 60 à 90 minutes)
az login --service-principal -t <tenant-id> -u <client-id> -p <client-secret>
az account get-access-token --resource 2ff814a6-3304-4ab8-85cb-cd0e6f879c1d --query accessToken -o tsv
```
- `2ff814a6-3304-4ab8-85cb-cd0e6f879c1d` : identifiant de la ressource **AzureDatabricks**, le même dans tous les environnements Azure (audience `aud` du jeton).
- Databricks recommande de viser l'**URL du workspace** et d'assigner explicitement le SP au workspace. L'alternative `DATABRICKS_AZURE_RESOURCE_ID` / `azure_workspace_resource_id` exige **Contributor ou Owner** sur la ressource Azure.
- Piège Azure : un SP Entra qui a **Contributor ou Owner sur la ressource workspace** mais n'est pas encore dans le workspace peut s'y connecter (en-têtes `X-Databricks-Azure-SP-Management-Token` et `X-Databricks-Azure-Workspace-Resource-Id`) ; **après sa première authentification, il devient workspace admin**. Le RBAC Azure sur la ressource donne donc beaucoup plus que prévu.
- Profil `.databrickscfg` équivalent : `host`, `azure_tenant_id`, `azure_client_id`, `azure_client_secret`. Les variables d'environnement passent avant le profil.

## Secrets OAuth d'un service principal : durée, portée, rotation
Le secret OAuth est le seul secret long d'un SP Databricks managed : c'est lui qu'il faut protéger et faire tourner.

| Règle | Valeur documentée (décembre 2026) |
|---|---|
| Secrets par SP | **5** au plus (permet la rotation sans coupure) |
| Durée maximale | **365 jours** à partir du **15 mars 2027** ; jusque-là **730 jours** |
| Durée par défaut (aucune durée donnée) | **14 jours** : immédiat pour les comptes créés depuis le 17 décembre 2026, au 15 mars 2027 pour les autres |
| Secret inutilisé | Supprimé automatiquement après **90 jours** sans usage |
| Durée demandée au-delà du maximum | Erreur `INVALID_PARAMETER_VALUE` (pas de raccourcissement silencieux, contrairement aux PAT) |
| Affichage | **Une seule fois** à la création ; le client ID est l'**application ID** du SP |
| Jeton d'accès obtenu | **1 heure** (`expires_in: 3600`), renouvelé automatiquement par l'unified authentication |

- Création : *Settings → Identity and access → Service principals → Manage →* SP *→ Secrets → Generate secret* (account admin ou workspace admin), ou account console *User management →* SP *→ Credentials & secrets*.
- **Scoped OAuth secrets** : à la création, limiter le secret à des portées d'API (`sql`, `jobs`, `unity-catalog`…) avec un niveau d'accès ; les portées ne se modifient pas ensuite (bouton *Clone* pour en créer un nouveau). Un jeton issu d'un secret restreint ne peut pas dépasser ses portées.
- **Scope modifiers** : `clusters:read`, `sql:restricted-query` réduisent encore une portée.
- Attention : un secret qui porte la portée `authentication` peut créer des jetons de **n'importe quelle** portée ; à réserver aux secrets qui gèrent d'autres identifiants.
- Points de jeton : workspace `https://<workspace>/oidc/v1/token` ; compte `https://accounts.azuredatabricks.net/oidc/accounts/<account-id>/v1/token` (les API de compte exigent un SP **account admin**).
- **OAuth on-behalf-of (OBO)** : un humain qui a le rôle **Service principal: Manager** peut agir en tant que SP via `databricks auth login --host <workspace-url>` et choisir le SP dans le navigateur, **sans** secret OAuth. Utile pour tester les droits du SP.

```bash
# Jeton M2M manuel au niveau workspace, portée réduite
curl --request POST --url https://adb-1234567890123456.7.azuredatabricks.net/oidc/v1/token \
  --user "$CLIENT_ID:$CLIENT_SECRET" \
  --data 'grant_type=client_credentials&scope=clusters:read'
```

### Dépannage rapide
| Symptôme | Cause probable |
|---|---|
| **401 Unauthorized** | Client ID ou secret faux ou expiré, mauvais point de jeton (IdP au lieu de Databricks), `DATABRICKS_HOST` différent du workspace appelé |
| **403 Forbidden** | SP non assigné au workspace, permission manquante sur le cluster, le warehouse ou les données UC, API d'admin sans rôle admin |
| Authentification inattendue | Variables concurrentes (`DATABRICKS_TOKEN`, `DATABRICKS_USERNAME`) : les variables d'environnement passent avant `.databrickscfg` |

## Accorder des données à un service principal (Unity Catalog)
```sql
-- Job d'ingestion : lit le bronze, écrit le silver (tables futures comprises)
GRANT USE CATALOG ON CATALOG prod TO `5d1f9c8e-1234-4abc-9def-0123456789ab`;
GRANT USE SCHEMA, SELECT ON SCHEMA prod.bronze TO `5d1f9c8e-1234-4abc-9def-0123456789ab`;
GRANT USE SCHEMA, SELECT, MODIFY ON SCHEMA prod.silver TO `5d1f9c8e-1234-4abc-9def-0123456789ab`;
-- Fichiers bruts d'un volume externe
GRANT READ VOLUME ON VOLUME prod.landing.raw_files TO `5d1f9c8e-1234-4abc-9def-0123456789ab`;
SHOW GRANTS `5d1f9c8e-1234-4abc-9def-0123456789ab` ON SCHEMA prod.silver;
```
- Mieux : mettre le SP dans un **groupe de compte** (`grp-etl-prod`) et accorder au groupe ; le principe des trois clés (`USE CATALOG` + `USE SCHEMA` + `SELECT`) est détaillé dans [DE Associate — Privilèges](../../../01-databricks-de-associate/topics/07-governance-security/03-privileges.md).
- En prod, rendre le SP ou un groupe **propriétaire** des objets créés par le pipeline évite les objets orphelins.
- Nouveauté (Beta) : privilèges DML fins `INSERT`, `UPDATE`, `DELETE` sur une table, à côté de `MODIFY`.
- Vérifier les droits effectifs : `SHOW GRANTS` sur l'objet, ou se connecter en OBO comme le SP pour reproduire son accès.

## ADLS Gen2 avec un service principal : le pattern legacy
La doc Azure Databricks classe cette page « retired » : Databricks recommande les **external locations Unity Catalog** avec une **managed identity** ([03 — Managed identities](03-managed-identities-access-connector.md)). Mais l'examen peut montrer ce code.
1. App registration dans Entra (rôle **Application Administrator** ou permission `Application.ReadWrite.All`), client secret.
2. Rôle **Storage Blob Data Contributor** au SP sur le compte de stockage (il faut **Owner** ou **User Access Administrator** pour l'attribuer).
3. Secret client rangé dans un **secret scope** (idéalement Key Vault-backed).
4. Configuration Spark (cluster ou notebook) :
```python
sp_secret = dbutils.secrets.get(scope="kv-dp750", key="sp-adls-secret")
acct = "stdp750.dfs.core.windows.net"
spark.conf.set(f"fs.azure.account.auth.type.{acct}", "OAuth")
spark.conf.set(f"fs.azure.account.oauth.provider.type.{acct}",
               "org.apache.hadoop.fs.azurebfs.oauth2.ClientCredsTokenProvider")
spark.conf.set(f"fs.azure.account.oauth2.client.id.{acct}", "<application-id>")
spark.conf.set(f"fs.azure.account.oauth2.client.secret.{acct}", sp_secret)
spark.conf.set(f"fs.azure.account.oauth2.client.endpoint.{acct}",
               "https://login.microsoftonline.com/<tenant-id>/oauth2/token")
df = spark.read.load("abfss://raw@stdp750.dfs.core.windows.net/orders/")
```
```ini
# Même chose dans la Spark config du cluster (préfixe spark.hadoop.)
spark.hadoop.fs.azure.account.oauth2.client.secret.stdp750.dfs.core.windows.net {{secrets/kv-dp750/sp-adls-secret}}
```
- Le **Hive metastore** ignore les confs posées par `spark.conf.set()` dans le notebook : pour du DDL Hive, mettre la conf dans le cluster.
- Ce pattern **contourne Unity Catalog** : pas de grants par table, pas de lineage ni d'audit UC sur ces chemins.
- Autres credentials legacy : **SAS** (`FixedSASTokenProvider`) et **account key** (`fs.azure.account.key...`, accès total au compte, déconseillé). **WASB**, **mounts** DBFS et **credential passthrough** sont dépréciés.
- Une **storage credential** UC peut encore contenir un service principal, mais Databricks recommande la managed identity : un SP **ne passe pas** les règles réseau du stockage et impose une rotation de secret.

## Tableaux de comparaison / de décision

| L'énoncé dit… | Réponse |
|---|---|
| Job de prod qui ne doit pas échouer au départ d'un salarié | Run as **service principal** |
| CI/CD qui ne parle qu'à Databricks | SP **Databricks managed** + OAuth M2M (ou fédération OIDC) |
| Script qui appelle Databricks **et** écrit dans Key Vault ou Storage | SP **Entra ID managed** (jeton Entra) |
| Désigner le SP dans un `GRANT` | **Application ID** entre backticks |
| L'ingénieur crée un SP mais ne peut pas le choisir en Run as | Lui attribuer le rôle **Service principal: User** |
| Lire ADLS « de la façon recommandée » | External location UC + **managed identity**, pas la Spark config OAuth |
| Stockage derrière un pare-feu, credential UC | **Managed identity** (un SP ne passe pas les règles réseau) |
| Les SP Entra doivent arriver automatiquement dans Databricks | **Automatic identity management** (pas le SCIM) |
| Un SP Contributor sur la ressource devient admin du workspace | Comportement documenté à la première connexion : limiter le RBAC Azure |
| Limiter ce qu'un secret OAuth fuité permet de faire | **Scoped OAuth secret** (`sql`, `jobs`…) + durée courte |
| Tester à la main les droits d'un SP sans créer de secret | **OAuth OBO** (`databricks auth login`, rôle Manager) |

| Identité | Secret à gérer | Usage type sur l'examen |
|---|---|---|
| Utilisateur (Entra ID) | Aucun (SSO) ; PAT à éviter | Travail interactif, notebooks, requêtes SQL |
| SP Databricks managed | Secret OAuth (5 max, durée bornée) | Jobs, CI/CD, applications qui ne parlent qu'à Databricks |
| SP Entra ID managed | Client secret ou certificat Entra | Script qui appelle Databricks **et** d'autres services Azure |
| Managed identity (Access Connector) | **Aucun** | UC vers ADLS (storage credential), services Azure (service credential) |
| Managed identity d'une ressource Azure (ADF, VM, Function) | **Aucun** | Une ressource Azure qui appelle Databricks ([03](03-managed-identities-access-connector.md)) |

- Ordre de préférence quand l'énoncé demande « le moins de secrets possible » : managed identity, puis fédération OIDC, puis secret OAuth à durée courte, en dernier PAT.

## Pièges d'examen
- Référencer un SP par son **nom d'affichage** dans un `GRANT` ou un `put-acl` : il faut l'**application ID**.
- Croire que le créateur d'un SP peut l'utiliser en Run as : il est Manager, pas User.
- Choisir un SP Entra « par défaut » : Databricks recommande le SP **Databricks managed**, sauf besoin d'accès à d'autres ressources Azure.
- Mettre le client secret en dur dans `spark.conf.set` : toujours `dbutils.secrets.get()` ou `{{secrets/...}}`.
- Présenter la config Spark OAuth comme la méthode recommandée pour ADLS : c'est **legacy**, la recommandation est l'external location UC.
- Utiliser l'**account key** du stockage : accès total, déconseillé.
- Penser que le SCIM synchronise les SP Entra : c'est l'**automatic identity management**.
- Générer des jetons Entra à la main pour un job récurrent : ils expirent en 60 à 90 minutes ; utiliser l'unified authentication.
- Oublier que Contributor ou Owner sur la ressource Azure Databricks donne un accès admin au workspace.
- Créer un secret OAuth « sans durée » en croyant qu'il est permanent : défaut de **14 jours**, maximum **365 jours** à partir du 15 mars 2027.

## Questions flash
1. Quelle sorte de SP Databricks recommande-t-il pour automatiser Databricks seul ?
<details><summary>Réponse</summary>

Le service principal **Azure Databricks managed**, avec OAuth M2M.
</details>

2. Quand préférer un SP Microsoft Entra ID managed ?
<details><summary>Réponse</summary>

Quand la même identité doit s'authentifier à Databricks **et** à d'autres ressources Azure (Storage, Key Vault…).
</details>

3. Quel rôle permet de lancer un job en tant que SP ?
<details><summary>Réponse</summary>

**Service principal: User** (en plus de CAN MANAGE ou IS OWNER sur le job).
</details>

4. Quelles variables d'environnement pour un SP Entra sur un workspace ?
<details><summary>Réponse</summary>

`DATABRICKS_HOST`, `ARM_TENANT_ID`, `ARM_CLIENT_ID`, `ARM_CLIENT_SECRET`.
</details>

5. Quel identifiant de ressource demander pour un jeton Entra vers Azure Databricks ?
<details><summary>Réponse</summary>

`2ff814a6-3304-4ab8-85cb-cd0e6f879c1d` (ressource AzureDatabricks), par exemple `az account get-access-token --resource 2ff814a6-...`.
</details>

6. Que se passe-t-il quand un SP Contributor sur la ressource workspace s'y connecte pour la première fois ?
<details><summary>Réponse</summary>

Il est ajouté au workspace et devient **workspace admin**.
</details>

7. Quel rôle Azure donner au SP pour lire et écrire dans ADLS (pattern legacy) ?
<details><summary>Réponse</summary>

**Storage Blob Data Contributor** sur le compte de stockage (ou le conteneur).
</details>

8. Quelles sont les 5 clés Spark de l'accès ADLS par OAuth ?
<details><summary>Réponse</summary>

`fs.azure.account.auth.type` (`OAuth`), `fs.azure.account.oauth.provider.type` (`ClientCredsTokenProvider`), `fs.azure.account.oauth2.client.id`, `fs.azure.account.oauth2.client.secret`, `fs.azure.account.oauth2.client.endpoint`, chacune suffixée par `<compte>.dfs.core.windows.net`.
</details>

9. Pourquoi une storage credential à base de SP est-elle déconseillée ?
<details><summary>Réponse</summary>

Un SP ne passe pas les règles réseau du stockage, et son secret doit être géré et tourné ; la managed identity n'a aucun de ces défauts.
</details>

10. Comment les SP Entra arrivent-ils automatiquement dans le compte Databricks ?
<details><summary>Réponse</summary>

Par l'**automatic identity management** ; le provisioning SCIM ne synchronise pas les service principals.
</details>

## Points non confirmés
- Statut des privilèges DML fins (`INSERT`, `UPDATE`, `DELETE`) : marqués Beta dans la référence des privilèges de décembre 2026 ; leur présence à l'examen est peu probable.
- Dates d'entrée en vigueur des durées de secret OAuth (14 jours par défaut, 365 jours maximum au 15 mars 2027) : annoncées dans *What's coming?*, susceptibles d'évoluer (à vérifier avant l'examen).

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/admin/users-groups/service-principals — deux types de SP, rôles Manager et User, automatic identity management, system service principals
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/auth/azure-sp — variables `ARM_*`, recommandation OAuth M2M, `DATABRICKS_AZURE_RESOURCE_ID` et rôle Contributor
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/auth/aad-token-manual — ressource `2ff814a6-...`, expiration 60 à 90 min, SP Contributor devenu workspace admin
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/auth/oauth-m2m — secrets OAuth (5 par SP, durées, 90 jours sans usage), portées, points de jeton, OBO, dépannage 401/403
- https://learn.microsoft.com/en-us/azure/databricks/connect/storage/azure-storage — pattern legacy OAuth / SAS / account key, Storage Blob Data Contributor, dépréciations
- https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-storage/azure-managed-identities — managed identity préférée au SP pour les storage credentials
- https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/manage-privileges/privileges — privilèges UC, DML fins en Beta
