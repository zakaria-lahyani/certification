# Managed identities et Access Connector for Azure Databricks — DP-750
> Fiche détaillée du sujet « Managed identities » de [02 — Sécurité et gouvernance Unity Catalog](../02-securite-gouvernance.md). Objectif(s) officiel(s) : **Authenticate resource access by using managed identities**.

## L'essentiel en 5 lignes
- Principe : une managed identity est une identité Entra **sans secret** qu'Azure gère ; Databricks l'utilise via l'**Access Connector for Azure Databricks**.
- Stockage : access connector → rôle **Storage Blob Data Contributor** → **storage credential** UC → **external location** → grants UC.
- Avantages sur un service principal : **aucun secret à faire tourner**, et accès possible à un stockage **protégé par des règles réseau**.
- Services Azure (Key Vault, autres API) : **service credential** UC + `dbutils.credentials.getServiceCredentialsProvider()` (DBR **16.2+**, privilège `ACCESS`).
- Dans l'autre sens, une ressource Azure (VM, Azure Data Factory) peut appeler Databricks avec **sa** managed identity (ADF : rôle **Contributor** sur le workspace).

## Rappel : system-assigned ou user-assigned
| | System-assigned | User-assigned |
|---|---|---|
| Cycle de vie | Lié à la ressource : supprimée avec elle | Ressource Azure autonome (`Microsoft.ManagedIdentity/userAssignedIdentities`) |
| Partage | Une ressource = une identité | Une identité peut être attachée à **plusieurs** ressources |
| Sur un access connector | Par défaut (*Status = On*) | Ajoutée à la création (*+ Add*) ; son resource ID se saisit en plus dans Databricks |
| Recommandé par Databricks pour | Cas simple (un connector, un usage) | L'authentification **d'une ressource Azure vers Databricks** (azure-mi-auth) |

Une managed identity n'a aucun secret visible : la ressource obtient ses jetons auprès d'Entra ID. On lui donne des droits par **Azure RBAC**, comme à n'importe quel principal.

## L'Access Connector for Azure Databricks
- Ressource Azure **first-party** (`Microsoft.Databricks/accessConnectors`) qui relie des managed identities à un **compte** Azure Databricks.
- Peut porter une identité **system-assigned**, une ou plusieurs **user-assigned**, ou les deux.
- Région : **la même que le compte de stockage** visé (co-localiser connector, workspaces, metastore et stockage).
- Créer : **Contributor** ou **Owner** sur le resource group. Attribuer ses rôles sur le stockage : **Owner** ou **User Access Administrator** sur le compte de stockage. Le référencer dans un service credential : **Contributor** ou plus sur le connector.

```bash
# CLI Azure (extension databricks, installée automatiquement)
az databricks access-connector create -g rg-dp750 -n ac-dp750 -l westeurope --identity-type SystemAssigned
AC_ID=$(az databricks access-connector show -g rg-dp750 -n ac-dp750 --query id -o tsv)
AC_PRINCIPAL=$(az databricks access-connector show -g rg-dp750 -n ac-dp750 --query identity.principalId -o tsv)
# Resource ID : /subscriptions/<sub>/resourceGroups/rg-dp750/providers/Microsoft.Databricks/accessConnectors/ac-dp750
```

## Chaîne d'accès au stockage ADLS Gen2
### 1. Rôles RBAC sur le stockage
| Rôle | Portée | Pourquoi |
|---|---|---|
| **Storage Blob Data Contributor** | Compte de stockage (ou conteneur) | Lecture et écriture des données |
| Storage Blob Delegator + Storage Blob Data Contributor | Compte + **conteneur** | Variante plus restreinte : écriture limitée à un conteneur |
| **Storage Queue Data Contributor** | Compte de stockage | **File events** : s'abonner aux notifications de fichiers |
| **Storage Account Contributor** | Compte de stockage | File events : créer la file et le routage automatiquement |
| **EventGrid EventSubscription Contributor** | **Resource group** du stockage | File events : créer les abonnements Event Grid automatiquement |

```bash
ST_ID=$(az storage account show -g rg-dp750 -n stdp750 --query id -o tsv)
az role assignment create --assignee-object-id $AC_PRINCIPAL --assignee-principal-type ServicePrincipal \
  --role "Storage Blob Data Contributor" --scope $ST_ID
```
Les file events servent à Auto Loader (mode notifications) et aux déclencheurs *file arrival* ; ils ne transportent pas le contenu des fichiers.

### 2. Storage credential (Unity Catalog)
- Catalog Explorer → **+ → Create a credential** → *Credential Type* = **Azure Managed Identity** → nom, **Access Connector ID** (resource ID), et le **Managed Identity ID** seulement si on utilise une user-assigned.
- Option **Limit to read-only use** ; **workspace binding** possible (onglet *Workspaces*).
- Privilège requis : `CREATE STORAGE CREDENTIAL` sur le metastore (account admins et metastore admins par défaut ; workspace admins sur les workspaces activés automatiquement pour UC).
```bash
databricks storage-credentials create --json '{
  "name": "cred_adls_dp750",
  "azure_managed_identity": {"access_connector_id": "'"$AC_ID"'"}
}'
```

### 3. External location et grants
```sql
CREATE EXTERNAL LOCATION IF NOT EXISTS `loc_raw_dp750`
URL 'abfss://raw@stdp750.dfs.core.windows.net/'
WITH (STORAGE CREDENTIAL `cred_adls_dp750`)
COMMENT 'Zone brute DP-750';

GRANT READ FILES ON EXTERNAL LOCATION `loc_raw_dp750` TO `grp-ingestion`;          -- à limiter aux pipelines
GRANT CREATE EXTERNAL TABLE ON EXTERNAL LOCATION `loc_raw_dp750` TO `grp-data-eng`;
GRANT CREATE EXTERNAL VOLUME ON EXTERNAL LOCATION `loc_raw_dp750` TO `grp-data-eng`;
GRANT CREATE MANAGED STORAGE ON EXTERNAL LOCATION `loc_raw_dp750` TO `grp-platform`;
```
- `CREATE EXTERNAL LOCATION` exige ce privilège sur le **metastore et** sur la storage credential.
- Exigences du compte : **hierarchical namespace** activé ; chemins en ASCII standard ; **pas** de conteneur avec politique d'**immutabilité** (WORM), car UC doit pouvoir supprimer ; même région que le workspace pour éviter l'egress.
- Si l'accès public du compte est **désactivé**, activer l'exception *Allow Azure trusted services* (`az storage account update --bypass AzureServices`).
- File events activés par défaut à la création de l'external location (type *Automatic* recommandé, ou *Provided*) ; sans les rôles, la validation échoue (on peut forcer la création).
- Les principes UC (ne pas donner `READ FILES` aux utilisateurs finaux, un répertoire par table externe, pas de chevauchement avec le stockage managé) sont dans [DE Associate — Hiérarchie UC](../../../01-databricks-de-associate/topics/07-governance-security/01-hierarchie-uc.md).

### 4. Stockage derrière un pare-feu
Pour un workspace en **VNet injection** et un ADLS protégé par un pare-feu :
1. Ouvrir le chemin réseau depuis les sous-réseaux du workspace : **private endpoint** ou **service endpoint**.
2. Pour le serverless (SQL warehouses, notebooks, jobs serverless) : autoriser le **serverless compute plane** (configuration de pare-feu ou NCC, voir le topic 01).
3. Autoriser l'identité : dans *Networking → Resource instances*, type **Microsoft.Databricks/accessConnectors**, choisir le connector (`az storage account network-rule add --resource-id <AC_ID> --tenant-id <tenant>`).
4. Puis **décocher** *Allow Azure services on the trusted services list to access this storage account*. Tant qu'elle est cochée, **tout access connector du même tenant** et tout service de confiance peut atteindre le compte.
- *Public Network Access* peut même passer à **Disabled** : la managed identity contourne ce contrôle.

### 5. Root storage du metastore
- À la création d'un metastore (account console → *Catalog → Create Metastore*) : chemin `abfss://` du conteneur racine + **Access Connector ID** (+ Managed Identity ID si user-assigned).
- Un metastore créé avec un SP peut migrer vers une managed identity : `databricks storage-credentials create` puis `databricks metastores update <id> --storage-root-credential-id <id>`.

## Service credentials : appeler un service Azure depuis Databricks
Une **storage credential** sert au stockage ; une **service credential** sert aux **autres services cloud** (Key Vault, API Azure, etc.). On ne mélange pas les deux.

| Point | Règle |
|---|---|
| Identité | Access connector avec managed identity (un SP reste possible mais « strongly » déconseillé) |
| Créer | `CREATE SERVICE CREDENTIAL` sur le metastore (account et metastore admins). Un **SP** qui crée une service credential à base de MI doit être **account admin** : ce privilège ne se délègue pas à un SP |
| Utiliser | `ACCESS` sur la service credential (ou propriété) |
| Compute | **DBR 16.2+** (Public Preview dès 15.4 LTS, Python seulement) ; **pas** directement sur SQL warehouse (passer par une UDF Python UC) |
| Langage | **Python uniquement** |
| Isolation | Workspace binding (*Workspaces* → décocher *All workspaces have access*) |

```python
# Notebook : client Azure SDK authentifié par la managed identity du connector
from azure.keyvault.secrets import SecretClient
credential = dbutils.credentials.getServiceCredentialsProvider("svc_cred_kv")
client = SecretClient(vault_url="https://kv-dp750.vault.azure.net/", credential=credential)
print(client.get_secret("sql-password").name)
```
- Dans une UDF : `databricks.service_credentials.getServiceCredentialsProvider()` (`dbutils` n'existe pas dans le contexte UDF).
- Crédential par défaut d'un cluster classique : variable `DATABRICKS_DEFAULT_SERVICE_CREDENTIAL_NAME`, puis `DefaultAzureCredential()` ; non supporté en serverless et sur warehouse, et déconseillé (code moins portable).
- La service credential sert aussi de base à un **schéma UC adossé à Key Vault** ([01 — Secrets et Key Vault](01-secrets-key-vault.md)).

## Une ressource Azure qui appelle Databricks avec sa managed identity
### Azure Data Factory
- Le linked service **Azure Databricks** accepte l'authentification **MSI** (identité system-assigned de la fabrique), et aussi une user-assigned via un objet *credential* : **aucun PAT** à stocker.
- Il faut donner à l'identité de la fabrique le rôle **Contributor** sur la ressource Azure Databricks (*Access control (IAM)*).
- Le linked service choisit le compute : nouveau job cluster (`newClusterVersion`, `newClusterNodeType`, `newClusterNumOfWorker` comme `"1:10"` pour l'autoscaling), cluster existant (`existingClusterId`, déconseillé) ou pool (`instancePoolId`). L'orchestration ADF elle-même est traitée dans les topics 03 et 05.

### VM, Function, conteneur : azure-mi-auth
1. Créer une **user-assigned managed identity** (recommandée par Databricks) et copier son **Client ID**.
2. L'ajouter au compte Databricks comme service principal **Microsoft Entra ID managed** (Client ID = application ID), puis l'assigner au workspace.
3. L'attacher à la VM (*Identity → User assigned → + Add*).
4. Profil CLI sur la VM :
```ini
[AZURE_MI_WORKSPACE]
host                        = https://adb-1234567890123456.7.azuredatabricks.net
azure_workspace_resource_id = /subscriptions/<sub>/resourceGroups/<rg>/providers/Microsoft.Databricks/workspaces/<ws>
azure_client_id             = <client-id-de-la-managed-identity>
azure_use_msi               = true
```
5. `databricks users list -p AZURE_MI_WORKSPACE`. Une fois dans Databricks, cette identité se gère comme un SP : groupes, grants UC, Run as.

## Dépannage : de l'erreur à la cause
Ce tableau reprend les règles des sections précédentes sous l'angle « symptôme ». C'est souvent ainsi que l'examen les pose.

| Symptôme | Cause probable | Correction |
|---|---|---|
| Validation de l'external location en échec sur la lecture ou l'écriture | Rôle manquant sur le stockage, ou rôle de plan de contrôle (Contributor) au lieu d'un rôle de données | **Storage Blob Data Contributor** à l'identité du connector |
| Validation en échec sur les **file events** seulement | Rôles file events absents | Storage Queue Data Contributor, Storage Account Contributor, EventGrid EventSubscription Contributor (resource group), ou forcer la création sans file events |
| Accès refusé depuis un cluster classique, alors que les rôles sont bons | Pare-feu du stockage : pas de chemin réseau ou pas de règle d'instance | Private endpoint ou service endpoint + resource instance rule `Microsoft.Databricks/accessConnectors` |
| Accès refusé depuis le **serverless** seulement | Le serverless compute plane n'est pas autorisé | Configuration de pare-feu serverless ou NCC |
| Création de la storage credential impossible | Pas de `CREATE STORAGE CREDENTIAL` sur le metastore | Le faire accorder par un metastore admin ou un account admin |
| Le conteneur refuse les suppressions d'UC | Politique d'**immutabilité** sur le conteneur | Utiliser un conteneur sans politique WORM |
| `getServiceCredentialsProvider` introuvable | Runtime trop ancien ou langage non Python | DBR **16.2+** (15.4 LTS en Public Preview), Python |
| Un SP ne parvient pas à créer une service credential à base de MI | Le SP n'est pas **account admin** | Faire créer la credential par un account admin |
| Erreur à la création du connector | Droits insuffisants sur le resource group | **Contributor** ou **Owner** sur le resource group |

## Tableaux de comparaison / de décision

| L'énoncé dit… | Réponse |
|---|---|
| Accès UC à ADLS sans secret à faire tourner | **Access connector** (MI) + storage credential |
| ADLS derrière un pare-feu, workspace VNet-injected | MI + **resource instance rule** `Microsoft.Databricks/accessConnectors` |
| N'importe quel connector du tenant atteint le stockage | L'exception *trusted services* est cochée : la décocher après la resource instance rule |
| Appeler Key Vault ou une API Azure depuis un notebook Python | **Service credential** + `getServiceCredentialsProvider` |
| Lire des fichiers ADLS depuis un notebook | **External location** (pas une service credential) |
| ADF lance un notebook sans PAT | Linked service en **MSI** + **Contributor** sur le workspace |
| Une VM appelle l'API Databricks sans secret | User-assigned MI ajoutée comme SP Entra + `azure_use_msi = true` |
| Partager une même identité entre plusieurs connectors | **User-assigned** |
| Auto Loader en mode notifications sur l'external location | Rôles file events : Storage Queue Data Contributor, Storage Account Contributor, EventGrid EventSubscription Contributor |

## Pièges d'examen
- Utiliser une **service credential** pour lire du stockage, ou une **storage credential** pour appeler Key Vault : chacune son usage.
- Donner au connector **Contributor** sur le compte de stockage : rôle de plan de contrôle, il ne lit pas les blobs ; il faut **Storage Blob Data Contributor**.
- Créer le connector dans une autre région que le stockage : coût d'egress et latence ; la doc demande la même région.
- Croire qu'une storage credential à base de SP passe le pare-feu du stockage : seule la managed identity le permet.
- Laisser cochée l'exception *trusted services* en pensant restreindre l'accès au seul connector.
- Activer une politique d'**immutabilité** sur le conteneur d'une external location : refusé.
- Appeler `dbutils.credentials.getServiceCredentialsProvider` sur un DBR 15.3 ou depuis un SQL warehouse : non supporté.
- Croire qu'on peut déléguer `CREATE SERVICE CREDENTIAL` à un SP : il doit être account admin.
- Donner à ADF un PAT d'un ingénieur dans le linked service : préférer la managed identity de la fabrique.

## Questions flash
1. Quel type de ressource Azure relie une managed identity à Azure Databricks ?
<details><summary>Réponse</summary>

L'**Access Connector for Azure Databricks** (`Microsoft.Databricks/accessConnectors`).
</details>

2. Quel rôle donner au connector pour lire et écrire dans ADLS ?
<details><summary>Réponse</summary>

**Storage Blob Data Contributor** (ou Storage Blob Delegator sur le compte + Storage Blob Data Contributor sur un conteneur).
</details>

3. Quels droits Azure faut-il pour créer le connector, puis pour lui attribuer un rôle sur le stockage ?
<details><summary>Réponse</summary>

**Contributor ou Owner** du resource group ; puis **Owner ou User Access Administrator** sur le compte de stockage.
</details>

4. Deux avantages d'une managed identity sur un SP pour une storage credential ?
<details><summary>Réponse</summary>

Pas de secret à gérer ni à faire tourner, et accès à un stockage protégé par des règles réseau.
</details>

5. Quel type de resource instance autoriser dans le pare-feu du stockage ?
<details><summary>Réponse</summary>

`Microsoft.Databricks/accessConnectors`, en choisissant le connector, puis décocher l'exception *trusted services*.
</details>

6. Quelle exigence de compte de stockage pour une external location ADLS ?
<details><summary>Réponse</summary>

Le **hierarchical namespace** activé (et pas de politique d'immutabilité sur le conteneur).
</details>

7. Quel privilège faut-il pour utiliser une service credential ?
<details><summary>Réponse</summary>

`ACCESS` sur la service credential (ou en être propriétaire).
</details>

8. Quelle fonction renvoie un credential Azure SDK depuis une service credential, et sur quel runtime ?
<details><summary>Réponse</summary>

`dbutils.credentials.getServiceCredentialsProvider('<nom>')`, DBR **16.2+**, Python seulement.
</details>

9. Quel rôle donner à la managed identity d'ADF sur Azure Databricks ?
<details><summary>Réponse</summary>

**Contributor** sur la ressource Azure Databricks (IAM du workspace).
</details>

10. Quel champ de profil active l'authentification par managed identity pour la CLI Databricks ?
<details><summary>Réponse</summary>

`azure_use_msi = true`, avec `azure_client_id` = Client ID de la managed identity.
</details>

## Points non confirmés
- Statut GA de l'authentification MSI du linked service ADF vers Databricks : documentée dans la page *Compute environments* (2026), sans mention de préversion.
- Aucun autre.

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-storage/azure-managed-identities — access connector, rôles, file events, pare-feu et resource instances, root storage, migration depuis un SP
- https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-storage/external-locations-adls — storage credential (Azure Managed Identity), external location SQL, HNS, immutabilité, `--bypass AzureServices`
- https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-services/service-credentials — création d'une service credential, `CREATE SERVICE CREDENTIAL`, SP account admin, workspace binding
- https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-services/use-service-credentials — `ACCESS`, DBR 16.2+, Python, `getServiceCredentialsProvider`, UDF, crédential par défaut
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/auth/azure-mi-auth — managed identity d'une VM vers Databricks, `azure_use_msi`
- https://learn.microsoft.com/en-us/azure/data-factory/compute-linked-services — linked service Azure Databricks, MSI, propriétés du compute
- https://learn.microsoft.com/en-us/azure/data-factory/transform-data-using-databricks-notebook — rôle Contributor de l'identité ADF sur le workspace
- https://learn.microsoft.com/en-us/cli/azure/databricks/access-connector — `az databricks access-connector create`
- https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/manage-privileges/privileges — `CREATE MANAGED STORAGE`, `ACCESS`, privilèges des credentials
