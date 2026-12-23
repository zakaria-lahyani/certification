# Comptes de stockage — AZ-104
> Fiche détaillée du sujet « Compte » de la mind map de [02 — Stockage](../02-stockage.md). Domaine officiel : **Implement and manage storage (15–20 %)**, sous-domaine **Configure and manage storage accounts** (create and configure storage accounts, storage redundancy, object replication, storage account encryption, Azure Storage Explorer and AzCopy).

## L'essentiel en 5 lignes
- Le principe : type, performance, région et double chiffrement se fixent à la création ; redondance, clés et niveau par défaut restent réglables ensuite.
- Redondance : **LRS** (un datacenter), **ZRS** (trois zones), **GRS / GZRS** (+ région pairée) ; le préfixe **RA-** permet de lire le secondaire sans failover.
- Géo ou RA = **changement de SKU** immédiat ; zones = **conversion** (démarre sous 72 h, sans SLA) ; autre région = migration manuelle.
- **Object replication** copie des block blobs entre comptes : versioning des deux côtés, change feed sur la source, ni HNS ni Archive.
- Chiffrement **AES-256** toujours actif ; clés Microsoft ou client (Key Vault) ; **AzCopy** copie ou synchronise, **Storage Explorer** gère les données graphiquement.

## Créer et configurer un compte

### Types de comptes

| Type (`--kind` / `--sku`) | Services | Redondance | Usage |
|---|---|---|---|
| **Standard general-purpose v2** (`StorageV2`, `Standard_*`) | Blob (et ADLS Gen2), Files, Queue, Table | LRS, ZRS, GRS, RA-GRS, GZRS, RA-GZRS | Le défaut, la plupart des scénarios |
| **Premium block blobs** (`BlockBlobStorage`, `Premium_*`) | Block et append blobs | LRS, ZRS | Faible latence, transactions nombreuses |
| **Premium file shares** (`FileStorage`) | Azure Files SMB **et NFS** | LRS, ZRS (SSD) | Partages d'entreprise haute performance |
| **Premium page blobs** (`StorageV2`, `Premium_LRS`) | Page blobs | **LRS** | Disques non managés, page blobs |

- **Premium page blobs = LRS seulement** : c'est la seule option que liste la page de référence sur la redondance, et la conversion de zone ne les accepte pas.
- Azure Files **HDD provisioned v2** utilise aussi un compte `FileStorage` (SKU `StandardV2_LRS/ZRS/GRS/GZRS`) ; les partages HDD **pay-as-you-go** sont dans un compte GPv2. Détails dans [Données](03-donnees.md).
- **Legacy** : GPv1 et *Blob Storage* se mettent à niveau vers GPv2 (**irréversible**, sans coupure) ; les comptes classiques (ASM) sont retirés depuis le 31/08/2024.

### Nom, endpoints et limites
- Nom : **3 à 24 caractères**, **minuscules et chiffres** uniquement, **unique dans Azure**.
- Endpoints standard : `https://<nom>.blob.core.windows.net`, `.dfs.`, `.file.`, `.queue.`, `.table.`, `.web.` (site statique). Endpoints *Azure DNS zone* (preview) : jusqu'à 5 000 comptes par région, mais annoncés en retrait (mars 2027).
- **250 comptes** avec endpoints standard par région et par abonnement, jusqu'à **1 000** par demande de quota en libre-service.
- Comptes standard : **pas de limite architecturale** de capacité, de débit ni de requêtes (contacter Microsoft au-delà de 100 PiB) ; un block blob fait au plus ≈ 190,7 Tio.
- On ne **change pas le type** d'un compte : nouveau compte + copie (AzCopy).

### Choix faits à la création seulement
- Type et **performance** (Standard / Premium), **région**.
- **Infrastructure encryption** (jamais modifiable ensuite).
- **Hierarchical namespace** (ADLS Gen2) : activable ensuite par migration, mais bloquée si le soft delete des blobs, le versioning, etc. sont actifs.
- CMK avec **user-assigned identity** au moment de la création (sur un compte existant, system-assigned possible).

### Assistant de création : réglages et défauts

| Onglet | Réglage | Défaut / à retenir |
|---|---|---|
| Basics | *Primary service* | Aide à préremplir ; *Azure Files* obligatoire pour les partages provisioned v2 |
| Basics | *Performance* | **Standard** ; Premium → choisir block blobs, file shares ou page blobs |
| Basics | *Redundancy* + *Make read access to data available…* | La case transforme GRS/GZRS en **RA-** |
| Basics | *Geo priority replication* | Option des comptes GRS/GZRS (voir plus bas) |
| Advanced | *Require secure transfer for REST API operations* | **Activé** (HTTPS seulement ; vaut aussi pour SMB/NFS, sauf réglage *Encryption in transit* propre à Azure Files) |
| Advanced | *Allow enabling anonymous access on individual containers* | À laisser **désactivé** (anonyme interdit par défaut) |
| Advanced | *Enable storage account key access* | **Activé** ; décocher = Entra uniquement |
| Advanced | *Default to Microsoft Entra authorization in the Azure portal* | Décoché ; coché = le portail tente Entra d'abord, et retombe sur la clé si l'utilisateur n'a pas de rôle data |
| Advanced | *Minimum TLS version* | **TLS 1.2** |
| Advanced | *Permitted scope for copy operations* (preview) | **From any storage account** ; restreignable au même tenant (`AAD`) ou aux comptes avec private endpoint sur le même VNet (`PrivateLink`) |
| Advanced | *Enable hierarchical namespace*, SFTP, NFSv3 | Décochés ; NFSv3 exige HNS |
| Advanced | *Allow cross-tenant replication* | Décoché (object replication cross-tenant interdite) |
| Advanced | *Access tier* | **Hot** (ou Cool, Cold ; jamais Archive) |
| Networking | *Network access* | Public depuis tous les réseaux ; voir [Accès](01-acces.md) |
| Networking | *Network routing* | **Microsoft network routing** ; *Internet routing* = sortie au POP le plus proche, moins cher |
| Data protection | Soft delete blobs / conteneurs / partages, versioning, change feed, PITR | 7 jours recommandés ; PITR active versioning + soft delete + change feed |
| Encryption | *Encryption type* | **Microsoft-managed keys (MMK)** |
| Encryption | *Enable support for customer-managed keys* | *Blobs and files only* ; *All service types* pour Queue/Table (choix définitif) |
| Encryption | *Enable infrastructure encryption* | Décoché, **non modifiable après** |

```bash
az storage account create -g rg -n monsa -l francecentral --kind StorageV2 --sku Standard_GZRS \
  --access-tier Hot --min-tls-version TLS1_2 --https-only true \
  --allow-blob-public-access false --allow-shared-key-access false --require-infrastructure-encryption
```
```powershell
New-AzStorageAccount -ResourceGroupName rg -Name monsa -Location francecentral -Kind StorageV2 `
  -SkuName Standard_GZRS -AccessTier Hot -MinimumTlsVersion TLS1_2 -AllowBlobPublicAccess $false `
  -RequireInfrastructureEncryption
```
```bicep
resource sa 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: 'monsa'
  location: 'francecentral'
  kind: 'StorageV2'
  sku: { name: 'Standard_GZRS' }
  properties: {
    accessTier: 'Hot'
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
    allowBlobPublicAccess: false
    encryption: {
      requireInfrastructureEncryption: true
      keySource: 'Microsoft.Storage'
      services: { blob: { enabled: true }, file: { enabled: true } }
    }
  }
}
```
Déploiement de modèles, modules et `what-if` : voir [ARM et Bicep](../03-compute/01-arm-bicep.md).

## Redondance

### Les quatre options : LRS, ZRS, GRS, GZRS

| Option | Copies | Survit à | Durabilité annuelle (min) |
|---|---|---|---|
| **LRS** | 3, un datacenter (synchrone) | Disque, serveur, rack | 11 neuf |
| **ZRS** | 3, trois zones de disponibilité (synchrone) | Perte d'une zone | 12 neuf |
| **GRS** | LRS + LRS en région **pairée** (asynchrone) | Perte de la région, après failover | 16 neuf |
| **GZRS** | ZRS + LRS en région pairée | Zone **et** région | 16 neuf |

- La région secondaire est la **région pairée**, imposée (pas de choix).
- La réplication géo est **asynchrone** : la *Last Sync Time* (LST) donne le point de cohérence. Une suppression ou une corruption est **répliquée** : la redondance ne remplace pas la protection des données (voir [Données](03-donnees.md)).
- **Archive** n'existe qu'en LRS, GRS, RA-GRS. Microsoft recommande **ZRS** pour ADLS Gen2 et Azure Files.
- Azure Files : **jamais de RA** (RA-GRS/RA-GZRS facturés comme GRS/GZRS sans lecture secondaire) ; partages SSD en LRS/ZRS ; NFS HDD (preview) en LRS.
- Ordre de prix croissant : LRS < ZRS < GRS < RA-GRS < GZRS < RA-GZRS.

### Le préfixe RA- : lire dans la région secondaire
- **RA-GRS / RA-GZRS** : lecture permanente sur `https://<nom>-secondary.blob.core.windows.net` (mêmes clés), sans attendre un failover. SLA de lecture **99,99 %** (Hot) contre 99,9 % sans RA.
- Sans RA, le secondaire n'est accessible qu'**après failover**.
- Retirer le RA : facturé en RA-* encore **30 jours**.

```bash
az storage account show -g rg -n monsa --expand geoReplicationStats \
  --query "{lst:geoReplicationStats.lastSyncTime, status:geoReplicationStats.status}"
```

### Geo priority replication (approfondissement)
- Option des comptes **GRS/GZRS** (case *Geo priority replication (Blob only)*) : priorise la réplication géo des block blobs, avec un SLA : **LST ≤ 15 min pendant 99,0 %** du mois. Exclusions : append/page blobs utilisés dans les 30 derniers jours, débit > 35 Gbit/s, etc.
- Facturée au Go depuis le 01/01/2026 ; désactivée automatiquement par un failover **non planifié**. Peu probable à l'examen.

```bash
az storage account update -g rg -n monsa --enable-blob-geo-priority-replication true
```

### Changer la redondance : SKU ou conversion

| Changement | Méthode | Délai / impact |
|---|---|---|
| Ajouter/retirer le géo ou le RA (LRS ↔ GRS ↔ RA-GRS, ZRS ↔ GZRS ↔ RA-GZRS) | **Changement de SKU** : portail *Redundancy*, `az storage account update --sku`, `Set-AzStorageAccount -SkuName` | Immédiat, sans coupure ; ajout du géo = egress ponctuel ; failover impossible avant la fin de la synchro initiale |
| Ajouter/retirer les zones (LRS ↔ ZRS, GRS ↔ GZRS) | **Conversion** : portail, `az storage account migration start`, `Start-AzStorageAccountMigration`, ou demande au support | Démarre en général sous **72 h**, **sans SLA**, sans coupure ; attendre **24 h** avant un autre changement |
| LRS → GZRS | Deux étapes (géo par SKU + zones par conversion), ordre libre | |
| Changer de région, compte premium block blob, archive à ne pas réhydrater | **Migration manuelle** (AzCopy vers un nouveau compte) | Date maîtrisée, coupure possible |

- Conversion **non supportée** : NFSv3 activé, Azure Files NFS 4.1 avec endpoint public, compte **LRS issu d'un failover non planifié**, *boot diagnostics* activé (bloque la conversion de zone), premium page blobs. Les **premium file shares** acceptent la conversion LRS ↔ ZRS.
- Blobs en **Archive** : réhydrater ou déplacer avant une conversion de zone. Un compte **LRS qui contient des blobs archivés** ne passe en GRS / RA-GRS qu'**après réhydratation complète** de tous ces blobs vers Hot ou Cool (sinon : migration manuelle).
- Retirer le géo supprime les données du secondaire.

```bash
az storage account update -g rg -n monsa --sku Standard_RAGRS                     # géo / RA
az storage account migration start -g rg --account-name monsa --sku Standard_ZRS --no-wait   # zones
az storage account migration show -g rg --account-name monsa --name default
```
```powershell
Set-AzStorageAccount -ResourceGroupName rg -Name monsa -SkuName Standard_GRS
Start-AzStorageAccountMigration -ResourceGroupName rg -AccountName monsa -TargetSku Standard_ZRS -AsJob
```

### Failover du compte

| Type | Quand | Perte de données | Redondance après |
|---|---|---|---|
| **Customer-managed planned failover** | Test de PRA, primaire disponible | Non | Régions inversées, **géo conservé** (GZRS → GRS pendant le failover, GZRS après failback) |
| **Customer-managed (unplanned) failover** | Primaire indisponible | Oui : écritures après la **LST** | **LRS** dans la nouvelle primaire ; réactiver GRS (payant, réhydrater l'Archive avant) |
| **Microsoft-managed failover** | Désastre sur toute la région | Oui | Ne pas en faire un PRA |

- Durée habituelle : **moins d'1 h**. DNS des endpoints basculé automatiquement ; HNS supporté.
- Non supporté : Azure File Sync, premium block blobs, comptes avec **NFSv3**. **Planned** failover non supporté avec **object replication**, change feed ou point-in-time restore. Après un failover, le premier point de restauration PITR repart de la fin du failover.

```bash
az storage account failover -g rg -n monsa --failover-type Planned --yes
az storage account failover -g rg -n monsa --yes                 # unplanned
```
```powershell
Invoke-AzStorageAccountFailover -ResourceGroupName rg -Name monsa -FailoverType Planned
```

## Object replication

### Prérequis et limites
- Copie **asynchrone de block blobs** d'un conteneur source vers un conteneur destination, dans la même région ou non, autre abonnement possible, autre tenant seulement si `AllowCrossTenantReplication = true` (false par défaut depuis le 15/12/2023).
- Prérequis :
  - **blob versioning** activé sur la **source et la destination** ;
  - **change feed** activé sur la **source** ;
  - comptes **GPv2 ou premium block blob** des deux côtés ;
  - clés MMK ou CMK (pas de *customer-provided key*).
- Non supporté : **hierarchical namespace**, uploads via l'API Data Lake, append/page blobs, **snapshots**, blobs en **Archive** (échec), failover client.
- Impossible de désactiver le versioning tant qu'une politique existe. Une immutabilité sur la destination peut faire échouer la réplication.

```bash
az storage account blob-service-properties update -g rg --account-name src --enable-versioning true --enable-change-feed true
az storage account blob-service-properties update -g rg --account-name dst --enable-versioning true
```

### Politique, règles et comportement de la destination
- Politique créée **d'abord sur la destination** (`policyId: default`, `ruleId` vide), qui renvoie les ID ; on applique ensuite la même politique (mêmes ID) sur la source. ID de ressource complets exigés si le cross-tenant est interdit.
- Limites : une source → **2 destinations** max ; un compte destination de **2 politiques** max ; **une politique par paire** de comptes ; **1 000 règles** par politique ; une règle = une paire de conteneurs.
- Par défaut seuls les **nouveaux** blobs sont copiés ; option *copy over* pour l'existant (`minCreationTime`, `1601-01-01T00:00:00Z` = tout). Filtre `prefixMatch`.
- Répliqués : contenu, versions, métadonnées, et désormais les tags d'index. Une suppression sur la source fait de la version courante une version précédente, état répliqué. Un changement de niveau sur la source ne se propage **pas**.
- Destination : écriture refusée (**409**), lecture et suppression autorisées ; *Set Blob Tier* vers Archive autorisé.
- *Priority replication* : 99,0 % des objets répliqués en 15 min (même continent, SLA). Configuration gratuite ; on paie transactions et egress. Métriques de réplication en attente par tranches de temps.

```bash
az storage account or-policy create -g rg --account-name dst --source-account src --destination-account dst \
  --source-container in --destination-container out --min-creation-time '1601-01-01T00:00:00Z' --prefix-match logs/
az storage account or-policy show -g rg --account-name dst --policy-id <id> \
  | az storage account or-policy create -g rg --account-name src --policy @-
```

## Chiffrement

### Clés gérées par Microsoft ou par le client
- **Storage Service Encryption (SSE)** : AES-256, conforme FIPS 140-2, **toujours actif**, **non désactivable**, gratuit, pour tous les niveaux (Archive compris), la région secondaire et les métadonnées.

| Option de clé | Où est la clé | Services | Rotation |
|---|---|---|---|
| **Microsoft-managed keys** (défaut) | Microsoft | Tous | Microsoft |
| **Customer-managed keys (CMK)** | **Key Vault** ou **Managed HSM** (autre abonnement, région ou tenant possible) | Blob et Files ; Queue/Table si le compte a été créé avec *All service types* | Client ; automatique si l'URI de clé **n'est pas versionnée** (vérif quotidienne) |
| **Customer-provided keys** | Fournie à chaque requête | Blob seulement | Client |

- CMK, prérequis :
  - vault avec **soft delete** et **purge protection** ;
  - clé RSA ou RSA-HSM de 2048, 3072 ou 4096 bits ;
  - **managed identity** du compte avec les permissions `get`, `wrapKey`, `unwrapKey` (rôle *Key Vault Crypto Service Encryption User* en RBAC) ;
  - à la création, identité **user-assigned** obligatoire (la system-assigned n'existe pas encore) ; sur un compte existant, system- ou user-assigned.
- Désactiver ou supprimer la clé = **403** sur les données (révocation). On peut passer de MMK à CMK et inversement à tout moment. Azure Policy intégrée pour exiger les CMK.
- Chiffrement côté client : v2 (GCM) recommandé, v1 (CBC) vulnérable.

```bash
az storage account update -g rg -n monsa --encryption-key-source Microsoft.Keyvault \
  --encryption-key-vault https://kv1.vault.azure.net --encryption-key-name cle-sa \
  --identity-type UserAssigned --user-identity-id <uami-id> --key-vault-user-identity-id <uami-id>
```

### Double chiffrement : infrastructure encryption
- **Infrastructure encryption** = deuxième couche AES-256 au niveau infrastructure, clé **toujours Microsoft**, algorithme et clé distincts. Pour la conformité (double chiffrement).
- **Uniquement à la création** du compte, jamais activable ni désactivable ensuite. Comptes GPv2, premium block blob, premium page blob. Aussi possible par encryption scope, à sa création.

```bash
az storage account create -g rg -n monsa -l francecentral --sku Standard_LRS --kind StorageV2 --require-infrastructure-encryption
az storage account show -g rg -n monsa --query encryption.requireInfrastructureEncryption
```

### Encryption scopes
- Une clé (MMK ou CMK) par **conteneur** (scope par défaut, avec ou sans interdiction de surcharge) ou par **blob**, pour isoler plusieurs clients dans un compte. Jusqu'à 10 000 scopes CMK avec mise à jour automatique de version.
- Un blob avec encryption scope **ne peut pas** aller en **Archive**. Désactiver un scope = 403 ; on ne supprime pas un scope ; facturé 30 jours minimum.

```bash
az storage account encryption-scope create -g rg --account-name monsa -n scope-clientA --key-source Microsoft.Storage
az storage container create --account-name monsa -n clienta --default-encryption-scope scope-clientA \
  --prevent-encryption-scope-override true --auth-mode login
```

## Outils de transfert : AzCopy et Storage Explorer

### AzCopy v10
- **v10 seule version supportée** ; Windows, Linux, macOS, image Docker ; **préinstallé dans Cloud Shell**. Au-delà de 1 To à migrer, Microsoft oriente vers **Azure Storage Mover**.
- Sources/destinations : Blob, ADLS Gen2, Files (blob ↔ fichier supporté), import depuis **Amazon S3** et Google Cloud Storage (preview). Entre comptes, copie **serveur à serveur**.
- Commandes : `copy`, `sync`, `remove`, `make`, `list`, `set-properties`, `jobs` (`list`, `show`, `resume`, `clean`, `remove`), `login` / `logout`, `bench`, `env`. **Pas de commande de renommage**. Télémétrie depuis 10.34.0 (`--disable-telemetry=true`).
- `copy` transfère tout ; `sync` compare (date de modification) et ne transfère que les différences, avec suppression à la destination si `--delete-destination=true`.
- Authentification :
  - **Entra ID** (`azcopy login --tenant-id`, ou `AZCOPY_AUTO_LOGIN_TYPE=DEVICE|AZCLI|PSCRED|MSI|SPN` + `AZCOPY_TENANT_ID`) : Blob et Files ;
  - **SAS** ajouté à l'URL.
- Rôles requis en Entra : téléchargement *Storage Blob Data Reader* (Files : *Storage File Data Privileged Reader*) ; envoi *Storage Blob Data Contributor / Owner* (Files : *Storage File Data Privileged Contributor*). *Owner* seul ne suffit **pas**. Propagation jusqu'à 5 min.

```bash
export AZCOPY_AUTO_LOGIN_TYPE=AZCLI
azcopy copy './data' 'https://monsa.blob.core.windows.net/raw' --recursive
azcopy copy 'https://src.blob.core.windows.net/c?<SAS>' 'https://dst.blob.core.windows.net/c?<SAS>' --recursive
azcopy sync './data' 'https://monsa.blob.core.windows.net/raw?<SAS>' --delete-destination=true
azcopy set-properties 'https://monsa.blob.core.windows.net/raw/old/*' --block-blob-tier=Cool
azcopy jobs list ; azcopy jobs resume <job-id>
```

### Azure Storage Explorer
- Application de bureau gratuite : Windows 10/11 (64 bits), macOS 10.15+, Linux (snap).
- Connexions :
  - **sign-in Azure** (Entra : il faut des droits **ARM et données**) ;
  - **nom + clé** du compte ;
  - **chaîne de connexion** ou **URL SAS** ;
  - accès public anonyme (blob) ;
  - émulateurs **Azurite** et Azure Storage Emulator.
- Gère blobs, ADLS Gen2 (ACL), partages, files d'attente, tables ; génère des **account SAS et service SAS**, gère stored access policies, niveaux d'accès, snapshots.
- **Partages de fichiers : pas d'Entra ID dans Storage Explorer** (RBAC supporté pour comptes, blobs, ADLS, files d'attente et tables seulement). Il faut un rôle qui liste les clés, ou un SAS. Avec Shared Key désactivé, les partages ne s'ouvrent donc plus.
- Storage Explorer utilise par défaut les clés quand il peut les lire ; option *Disable Usage of Keys* dans les paramètres. Méthodes d'authentification comparées : [Accès](01-acces.md#outils--quelle-méthode-dauthentification-).

Pour la gestion des coûts liés aux transactions et à l'egress de ces outils, voir [Coûts](../01-identites-gouvernance/04-couts.md).

## Tableaux de comparaison / de décision

**Quelle redondance ?**

| Exigence | Choix |
|---|---|
| Moins cher, données recréables | **LRS** |
| Survivre à une zone, données confinées à la région | **ZRS** |
| Survivre à la région | **GRS** |
| Zone + région | **GZRS** |
| Lire le secondaire en permanence | **RA-GRS / RA-GZRS** |
| Blobs en Archive + géo | **GRS / RA-GRS** (pas de GZRS) |
| Partages premium avec résilience de zone | **FileStorage ZRS** |

**Quel outil de copie ?**

| Situation | Outil |
|---|---|
| Script, gros volumes, entre comptes, depuis S3 | **AzCopy** |
| Garder un dossier et un conteneur identiques | **`azcopy sync --delete-destination=true`** |
| Gestion graphique ponctuelle, SAS, policies | **Storage Explorer** |
| Copie continue entre comptes, sans code | **Object replication** |
| Migration de plus de 1 To depuis l'on-prem | **Azure Storage Mover** (ou Data Box hors ligne) |

**Qu'est-ce qui se change après création ?**

| Paramètre | Modifiable ? |
|---|---|
| Type / performance | Non (nouveau compte) |
| Géo, RA | Oui, SKU immédiat |
| Zones | Oui, conversion (≤ 72 h pour démarrer) |
| Infrastructure encryption | Non |
| MMK ↔ CMK | Oui |
| Niveau d'accès par défaut | Oui (Hot / Cool / Cold) |
| Hierarchical namespace | Activation par migration seulement |

## Pièges d'examen
- Choisir **GRS** alors que l'énoncé exige de lire la région secondaire en permanence : il faut **RA-GRS / RA-GZRS**.
- Croire que LRS → ZRS est un simple changement de SKU : c'est une **conversion** (sous 72 h, sans SLA) ou une migration manuelle.
- Choisir **GZRS** ou **ZRS** pour un compte qui doit stocker de l'**Archive** : non supporté.
- Oublier qu'après un failover **non planifié** le compte est **LRS** (et non convertible en zones).
- Activer object replication avec versioning sur la source seulement, ou sur un compte **ADLS Gen2** : échec.
- Créer la politique d'object replication d'abord sur la **source** : elle se crée sur la destination.
- Vouloir activer l'**infrastructure encryption** ou changer le **type** d'un compte existant : nouveau compte + copie.
- Configurer des CMK **à la création** avec une **system-assigned** identity : il faut une **user-assigned**.
- Penser qu'*Owner* suffit pour `azcopy login` : il faut un rôle *Storage Blob Data …* ou *Storage File Data Privileged …*.
- Confondre `azcopy copy` (tout) et `azcopy sync` (différentiel, suppression possible à la destination).

## Questions flash
1. Quelles redondances pour un compte premium block blobs ?
<details><summary>Réponse</summary>

LRS ou ZRS uniquement.
</details>

2. Comment passer de LRS à RA-GRS, et de LRS à ZRS ?
<details><summary>Réponse</summary>

LRS → RA-GRS : changement de SKU, immédiat. LRS → ZRS : conversion (portail ou `az storage account migration start`), qui démarre en général sous 72 h sans SLA.
</details>

3. Quelle est la durabilité annuelle minimale de LRS, ZRS et GRS ?
<details><summary>Réponse</summary>

11 neuf (LRS), 12 neuf (ZRS), 16 neuf (GRS/GZRS).
</details>

4. Quelle redondance a le compte après un failover client non planifié ?
<details><summary>Réponse</summary>

LRS dans la nouvelle région primaire ; il faut réactiver GRS (payant).
</details>

5. Quels sont les prérequis d'object replication ?
<details><summary>Réponse</summary>

Versioning sur la source et la destination, change feed sur la source, comptes GPv2 ou premium block blob, pas de hierarchical namespace, pas de blobs en Archive.
</details>

6. Combien de destinations maximum pour un compte source d'object replication ?
<details><summary>Réponse</summary>

Deux (une politique par paire de comptes, 1 000 règles max par politique).
</details>

7. Quelles conditions sur le Key Vault pour utiliser des customer-managed keys ?
<details><summary>Réponse</summary>

Soft delete et purge protection activés, clé RSA/RSA-HSM 2048–4096, et une managed identity du compte avec get, wrapKey, unwrapKey.
</details>

8. Quand peut-on activer l'infrastructure encryption ?
<details><summary>Réponse</summary>

Uniquement à la création du compte (ou d'un encryption scope) ; jamais ensuite.
</details>

9. Quelle variable d'environnement permet à AzCopy de réutiliser la session `az login` ?
<details><summary>Réponse</summary>

`AZCOPY_AUTO_LOGIN_TYPE=AZCLI` (avec `AZCOPY_TENANT_ID` si besoin).
</details>

10. Combien de comptes de stockage par région et par abonnement ?
<details><summary>Réponse</summary>

250 par défaut avec endpoints standard, jusqu'à 1 000 par demande de quota.
</details>

## Points non confirmés
- **Unplanned failover avec object replication** : la page *Disaster recovery* dit à la fois « customer-managed failover isn't supported for either the source or the destination account » (liste) et « Object Replication : unplanned failover supported » (tableau). Seul le planned failover est exclu sans ambiguïté.
- **ZRS pour premium page blobs** : la page *Storage account overview* l'affiche, la page *Data redundancy* (référence, mise à jour le 01/12/2026) ne garde que LRS. La fiche retient LRS.

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences du sous-domaine *Configure and manage storage accounts*
- https://learn.microsoft.com/en-us/azure/storage/common/storage-account-overview — types de comptes, nommage, endpoints, legacy
- https://learn.microsoft.com/en-us/azure/storage/common/storage-account-create — onglets et valeurs par défaut de l'assistant
- https://learn.microsoft.com/en-us/azure/storage/common/scalability-targets-standard-account — 250/1 000 comptes, pas de limite de capacité, limites réseau
- https://learn.microsoft.com/en-us/azure/storage/common/storage-redundancy — LRS/ZRS/GRS/GZRS, durabilité, RA, Archive, premium page blobs LRS
- https://learn.microsoft.com/en-us/azure/storage/common/storage-redundancy-priority-replication — geo priority replication, SLA 15 min, facturation
- https://learn.microsoft.com/en-us/azure/storage/common/redundancy-migration — SKU vs conversion, 72 h, limitations, migration manuelle
- https://learn.microsoft.com/en-us/azure/storage/common/storage-disaster-recovery-guidance — types de failover, perte de données, fonctionnalités non supportées
- https://learn.microsoft.com/en-us/azure/storage/common/storage-failover-customer-managed-planned — planned failover, redondance conservée
- https://learn.microsoft.com/en-us/azure/storage/blobs/object-replication-overview — prérequis, limites, comportement destination, cross-tenant
- https://learn.microsoft.com/en-us/azure/storage/blobs/object-replication-configure — création de la politique destination puis source
- https://learn.microsoft.com/en-us/azure/storage/common/storage-service-encryption — SSE AES-256, options de clés par service
- https://learn.microsoft.com/en-us/azure/storage/common/customer-managed-keys-overview — CMK, Key Vault / Managed HSM, identité, rotation automatique
- https://learn.microsoft.com/en-us/azure/storage/common/infrastructure-encryption-enable — double chiffrement à la création
- https://learn.microsoft.com/en-us/azure/storage/blobs/encryption-scope-overview — scopes par conteneur ou blob, pas d'Archive
- https://learn.microsoft.com/en-us/azure/storage/common/storage-use-azcopy-v10 — AzCopy v10, commandes, Storage Mover
- https://learn.microsoft.com/en-us/azure/storage/common/storage-use-azcopy-authorize-user-identity — rôles requis, AZCOPY_AUTO_LOGIN_TYPE
- https://learn.microsoft.com/en-us/azure/storage/storage-explorer/vs-azure-tools-storage-manage-with-storage-explorer — OS supportés, modes de connexion
- https://learn.microsoft.com/en-us/azure/storage/common/storage-explorer-security — RBAC supporté sauf pour les partages de fichiers, option *Disable Usage of Keys*
- https://learn.microsoft.com/en-us/azure/cloud-shell/features — AzCopy préinstallé dans Cloud Shell
