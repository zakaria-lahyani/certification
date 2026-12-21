# Données : Azure Files et Blob Storage — AZ-104
> Fiche détaillée du sujet « Données » de la mind map de [02 — Stockage](../02-stockage.md). Domaine officiel : **Implement and manage storage (15–20 %)**, sous-domaine **Configure Azure Files and Azure Blob Storage** (file share, container, storage tiers, soft delete for blobs and containers, snapshots and soft delete for Azure Files, blob lifecycle management, blob versioning).

## L'essentiel en 5 lignes
- **Partages Azure Files** : SSD (`FileStorage`, provisioned v2/v1, SMB et NFS 4.1, LRS/ZRS) ou HDD (provisioned v2 en `FileStorage`, ou pay-as-you-go en GPv2 avec *Transaction optimized* / *Hot* / *Cool*, SMB) ; **conteneurs Blob** privés par défaut, accès anonyme interdit au niveau compte par défaut.
- **Niveaux** (block blobs seulement) : **Hot**, **Cool** (30 j min), **Cold** (90 j), **Archive** (180 j, **hors ligne**, LRS/GRS/RA-GRS seulement) ; réhydratation par **Set Blob Tier** ou **Copy Blob**, priorité **Standard** (≤ 15 h) ou **High** (< 1 h sous 10 Go).
- **Soft delete** 1–365 jours pour blobs, conteneurs et partages (partages : activé par défaut, 7 jours) ; **versioning** = une version à chaque écriture, restaurer = copier ; **snapshots** manuels (blob) ou de partage (200 max, 10 ans, supprimés avec le partage).
- **Point-in-time restore** = versioning + change feed + soft delete, GPv2 standard, Hot/Cool ; rien de tout ça ne protège la **suppression du compte** → **resource lock** + Azure Backup.
- **Lifecycle management** : une politique JSON par compte, **100 règles**, filtres `blobTypes` (obligatoire), `prefixMatch` (commence par le conteneur), `blobIndexMatch` ; actions `tierToCool/Cold/Archive`, `enableAutoTierToHotFromCool`, `delete` ; l'action la moins chère gagne ; jusqu'à 24 h avant effet ; ne réhydrate jamais.

## Partages et conteneurs

### Créer un partage Azure Files

| Média / modèle | Type de compte et SKU | Protocoles | Redondance | Taille |
|---|---|---|---|---|
| **SSD provisioned v2** | `FileStorage`, `PremiumV2_LRS/ZRS` | SMB, NFS 4.1 | LRS, ZRS | 32 Gio – 256 Tio, IOPS et débit provisionnés à part |
| **SSD provisioned v1** | `FileStorage`, `Premium_LRS/ZRS` | SMB, NFS 4.1 | LRS, ZRS | 100 Gio – 100 Tio |
| **HDD provisioned v2** (recommandé en HDD) | `FileStorage`, `StandardV2_LRS/ZRS/GRS/GZRS` | SMB (NFS HDD en preview, LRS) | LRS, ZRS, GRS, GZRS | 32 Gio – 256 Tio |
| **HDD pay-as-you-go** | GPv2 `StorageV2`, `Standard_LRS/ZRS/GRS/GZRS` | SMB | LRS, ZRS, GRS, GZRS | Niveaux *Transaction optimized* (défaut), *Hot*, *Cool* |

- Un partage est **SMB ou NFS**, jamais les deux. On ne change pas un partage de média (HDD ↔ SSD) : nouveau partage + copie.
- SMB 3.1.1 / 3.0 / 2.1, port **445** ; NFS 4.1, port **2049**, sans authentification par identité ni IP rules (réseau privé : service endpoint ou private endpoint). Accès par identité : voir [Accès](01-acces.md).
- *Require Encryption in Transit* activé par défaut (SMB 3.x chiffré, HTTPS). **SMB Multichannel** activé par défaut sur SSD.
- Nom de partage : minuscules, chiffres et tirets simples, 3–63 caractères.
- Nouveau modèle **Microsoft.FileShares** : partages de premier niveau sans compte de stockage, aujourd'hui **NFS seulement**, provisioned v2, SSD LRS/ZRS (HDD en preview), sans géo ni CMK ni soft delete de partage (`az fileshare create`, extension CLI `fileshare`). Le portail parle désormais de *Classic file shares* pour les partages dans un compte.
- Onglet *Backup* de la création : Azure Backup proposé par défaut pour SMB, pas disponible pour NFS.

```bash
az storage account create -g rg -n monsafiles -l francecentral --kind FileStorage --sku PremiumV2_ZRS
az storage share-rm create -g rg --storage-account monsafiles -n partage --quota 1024 --enabled-protocols SMB \
  --provisioned-iops 4000 --provisioned-bandwidth-mibps 200
az storage share-rm create -g rg --storage-account monsa -n archives --quota 100 --access-tier Cool   # GPv2 pay-as-you-go
az storage share-rm update -g rg --storage-account monsa -n archives --access-tier Hot
```
```powershell
New-AzStorageAccount -ResourceGroupName rg -Name monsafiles -Location francecentral -Kind FileStorage -SkuName PremiumV2_LRS
New-AzRmStorageShare -ResourceGroupName rg -StorageAccountName monsa -Name archives -QuotaGiB 100 -AccessTier TransactionOptimized
```

### Créer un conteneur et l'accès anonyme
- Nom de conteneur : 3–63 caractères, minuscules, chiffres et tirets, commence par une lettre ou un chiffre. Conteneurs spéciaux : `$root`, `$web` (site statique, toujours public), `$logs`.
- Accès anonyme à deux étages :
  - au niveau **compte** : *Allow Blob anonymous access* (`allowBlobPublicAccess`), **interdit par défaut** ; il l'emporte toujours ;
  - au niveau **conteneur** : *Private* (défaut), *Blob* (lecture des blobs connus, pas de listing), *Container* (lecture + listing).
- Interdire au niveau compte prend jusqu'à **30 s** ; requêtes anonymes ensuite refusées (401/404/409 selon la version). Il faut `storageAccounts/write` pour changer ce réglage.

```bash
az storage account update -g rg -n monsa --allow-blob-public-access false
az storage container create --account-name monsa -n raw --public-access off --auth-mode login
az storage container set-permission --account-name monsa -n images --public-access blob --account-key <clé>
```

### Types de blobs

| Type | Optimisé pour | Limites et règles |
|---|---|---|
| **Block blob** | Fichiers, images, sauvegardes, analytique | 50 000 blocs × 4 000 Mio ≈ **190,7 Tio** ; Put Blob unique jusqu'à 5 000 Mio ; seul type avec **niveaux** et **object replication** |
| **Append blob** | Journaux, ajout en fin | Blocs de 4 Mio × 50 000 ≈ 195 Gio ; pas de modification ni suppression de blocs |
| **Page blob** | Lecture/écriture aléatoire, pages de 512 octets | **8 Tio** ; support des disques de VM (VHD) |

- Le type est fixé à la création du blob, **jamais modifiable**. Blocs non validés : 100 000 max, supprimés après une semaine.

## Niveaux

### Hot Cool Cold

| Niveau | Usage type | Durée minimale (suppression anticipée) | Latence | Disponibilité (SLA) |
|---|---|---|---|---|
| **Hot** | Accès fréquent | — | ms | 99,9 % (99,99 % en lecture RA-GRS) |
| **Cool** | Peu fréquent, gardé ≥ 30 j | **30 jours** | ms | 99 % (99,9 % en lecture RA-GRS) |
| **Cold** | Rare, lecture immédiate, ≥ 90 j | **90 jours** | ms | 99 % (99,9 % en lecture RA-GRS) |
| **Archive** | Quasi jamais, **hors ligne** | **180 jours** | **Heures** | Hors ligne |

- Niveaux pour **block blobs** seulement (versions et snapshots compris), sur GPv2 et Blob Storage legacy ; **premium block blob : pas de niveaux** (copier vers un GPv2).
- Niveau **par défaut du compte** : Hot (défaut), Cool ou Cold, jamais Archive ; un blob sans niveau explicite a un niveau « inferred ». Changer le défaut facture le changement de niveau des blobs « inferred ».
- Frais de suppression anticipée **au prorata**, y compris en cas d'écrasement (Put Blob, Put Block List, Copy Blob) ou de changement de niveau. Exemple : Archive supprimé à 45 jours → 135 jours facturés. Un blob soft-deleted n'est pas compté comme supprimé.
- Coût : plus le niveau est froid, moins le stockage coûte et plus l'accès coûte.
- Nouveautés hors examen probable : **Smart tier** (déplacement automatique Hot/Cool/Cold), **Turbo tier** (preview, SSD).

```bash
az storage account update -g rg -n monsa --access-tier Cool
az storage blob set-tier --account-name monsa -c raw -n f.parquet --tier Cold --auth-mode login
```
```powershell
$blob = Get-AzStorageBlob -Container raw -Blob f.parquet -Context $ctx
$blob.BlobClient.SetAccessTier("Cold")
```

**Calcul des frais anticipés, pas à pas**
1. Blob passé en **Cool** le 1er du mois, déplacé en **Archive** le 21 (20 jours en Cool) : frais anticipés Cool = 30 − 20 = **10 jours** de stockage Cool.
2. Le même blob, réhydraté par **Set Blob Tier** 45 jours après son archivage : frais Archive = 180 − 45 = **135 jours** de stockage Archive.
3. Réhydraté plutôt par **Copy Blob** : pas de frais anticipés pour la source (elle reste en Archive), mais on paie le stockage des **deux** blobs tant que la source existe ; la supprimer avant 180 jours déclenche alors les frais.

### Archive hors ligne
- Disponible seulement en **LRS, GRS, RA-GRS** (pas ZRS, GZRS, RA-GZRS) et pas pour un blob avec **encryption scope**.
- Contenu illisible ; **métadonnées en lecture seule**, tags lisibles et modifiables ; pas de snapshot. Opérations possibles : Copy Blob, Delete, Undelete, Get Blob Properties/Metadata/Tags, Set Blob Tags, Find by tags, List Blobs, **Set Blob Tier**.

### Réhydratation

| Méthode | Effet | Frais anticipés | À retenir |
|---|---|---|---|
| **Set Blob Tier** | Change le niveau du blob lui-même | Oui si < 180 j en Archive | Non annulable ; le blob reste Archive jusqu'à la fin ; la date de modification ne change pas |
| **Copy Blob** vers un **nouveau** blob | Copie en Hot/Cool/Cold, la source reste en Archive | Non | Autre nom ou conteneur ; autre compte **de la même région** possible ; deux blobs facturés |

- Priorité (`x-ms-rehydrate-priority`) : **Standard** (défaut) jusqu'à **15 h** ; **High** en général **< 1 h** pour un objet < 10 Go (plafond de 10 Gio/h par compte). Passer de Standard à High en cours est possible, pas l'inverse.
- Les **versions et snapshots** archivés se réhydratent par copie vers un nouveau blob.
- Fin de réhydratation : événement Event Grid `Microsoft.Storage.BlobTierChanged` (copie : `BlobCreated` au démarrage).
- **Lifecycle ne réhydrate jamais**. Après un Set Blob Tier, une règle `tierToArchive` basée sur la modification peut ré-archiver le blob : ajouter `daysAfterLastTierChangeGreaterThan`.

```bash
az storage blob set-tier --account-name monsa -c raw -n big.parquet --tier Hot --rehydrate-priority High --auth-mode login
az storage blob copy start --account-name monsa --destination-container hot --destination-blob big.parquet \
  --source-uri "https://monsa.blob.core.windows.net/raw/big.parquet" --tier Hot --rehydrate-priority Standard --auth-mode login
```

## Protection

### Soft delete 1 à 365

| Fonction | Protège | Rétention | Restauration |
|---|---|---|---|
| **Soft delete blobs** | Suppression et écrasement d'un blob, snapshot ou version | 1–365 j (7 recommandé) | *Undelete Blob* (blob + snapshots / versions) |
| **Soft delete conteneurs** | Suppression d'un conteneur | 1–365 j (7 par défaut) | *Restore Container*, **sous le nom d'origine** seulement |
| **Soft delete partages** | Suppression d'un partage (classique) | 1–365 j, **7 par défaut, activé par défaut** | Restaure le partage **et ses snapshots** |

- Blobs, sans versioning : un **écrasement** crée un snapshot soft-deleted. Les métadonnées et propriétés modifiées ne sont pas protégées. Avec HNS, pas de protection contre l'écrasement.
- Soft delete blobs sur un compte **sans HNS** : bloque l'endpoint `dfs` (`EndpointUnsupportedAccountFeatures`) et la migration vers HNS.
- Données soft-deleted facturées comme des données actives. Modifier la rétention n'est pas rétroactif.
- Conteneurs : impossible de restaurer un blob seul depuis un conteneur supprimé ; le nom doit être libre ; rôle minimal pour restaurer : *Storage Blob Data Contributor*.
- Partages : restauration au niveau partage seulement (pas fichier par fichier) ; le quota provisionné reste compté pendant la rétention ; non disponible pour Microsoft.FileShares.

```bash
az storage account blob-service-properties update -g rg --account-name monsa \
  --enable-delete-retention true --delete-retention-days 14 \
  --enable-container-delete-retention true --container-delete-retention-days 14
az storage blob undelete --account-name monsa -c raw -n f.csv --auth-mode login
az storage container restore --account-name monsa -n tmp --deleted-version <version> --auth-mode login
az storage account file-service-properties update -g rg --account-name monsa --enable-delete-retention true --delete-retention-days 14
az storage share-rm list -g rg --storage-account monsa --include-deleted
az storage share-rm restore -g rg --storage-account monsa -n partage --deleted-version <version>
```
```powershell
Enable-AzStorageBlobDeleteRetentionPolicy -ResourceGroupName rg -StorageAccountName monsa -RetentionDays 14
Enable-AzStorageContainerDeleteRetentionPolicy -ResourceGroupName rg -StorageAccountName monsa -RetentionDays 14
Update-AzStorageFileServiceProperty -ResourceGroupName rg -StorageAccountName monsa -EnableShareDeleteRetentionPolicy $true -ShareRetentionDays 14
Restore-AzRmStorageShare -ResourceGroupName rg -StorageAccountName monsa -Name partage -DeletedShareVersion <version>
```
```bicep
resource blobSvc 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: sa
  name: 'default'
  properties: {
    isVersioningEnabled: true
    changeFeed: { enabled: true }
    deleteRetentionPolicy: { enabled: true, days: 14 }
    containerDeleteRetentionPolicy: { enabled: true, days: 14 }
    restorePolicy: { enabled: true, days: 13 }
    lastAccessTimeTrackingPolicy: { enable: true }
  }
}
resource fileSvc 'Microsoft.Storage/storageAccounts/fileServices@2023-05-01' = {
  parent: sa
  name: 'default'
  properties: {
    shareDeleteRetentionPolicy: { enabled: true, days: 14 }
  }
}
```

### Versioning
- Chaque écriture (Put Blob, Put Block List, Copy Blob, Set Blob Metadata) crée une **version** ; Put Block, Put Page, Append Block n'en créent pas. ID de version = horodatage ; versions précédentes **immuables**.
- Restaurer = **copier** une version précédente sur le blob de base (ce qui crée une nouvelle version).
- Avec soft delete : supprimer un blob fait de la version courante une **version précédente** (pas de soft delete) ; supprimer une version précédente la **soft-delete** ; *Undelete* restaure les versions sans en promouvoir une.
- Supprimer une version : `deleteBlobVersion/action` (*Storage Blob Data Owner*), permission SAS `x`.
- Moins de **1 000 versions** par blob recommandé (lifecycle pour purger). **Pas avec HNS**. Requis par object replication et point-in-time restore ; impossible à désactiver tant qu'une politique OR ou une immutabilité de niveau version existe. Désactiver garde les versions existantes.
- Une fois le versioning actif, inutile de prendre des snapshots.

**Versioning et soft delete activés ensemble : que se passe-t-il ?**

| Opération | Résultat |
|---|---|
| Écraser un blob | L'ancienne version devient une **version précédente** |
| Supprimer le blob (version courante) | La version courante devient une version précédente ; **pas de blob soft-deleted** |
| Supprimer une version précédente | La version est **soft-deleted** pendant la rétention |
| *Undelete Blob* | Restaure les versions soft-deleted, sans promouvoir de version courante |
| Retrouver le contenu courant | **Copier** la version voulue sur le blob de base |

```bash
az storage account blob-service-properties update -g rg --account-name monsa --enable-versioning true
az storage blob list --account-name monsa -c raw --include v --auth-mode login --query "[].{n:name,v:versionId,cur:isCurrentVersion}" -o table
```
```powershell
Update-AzStorageBlobServiceProperty -ResourceGroupName rg -StorageAccountName monsa -IsVersioningEnabled $true
```

### Snapshots
- **Snapshot de blob** : copie manuelle en lecture seule à un instant T (`?snapshot=<date>`), facturée sur les blocs différents. Supprimer le blob impose de supprimer ses snapshots (`--delete-snapshots include`).
- **Snapshot de partage** (SMB et NFS) : **200 max** par partage, **incrémental**, conservé jusqu'à **10 ans**, lecture seule ; « Versions précédentes » sous Windows, répertoire `.snapshots` en NFS. **Supprimé avec le partage** → c'est le soft delete du partage qui protège l'ensemble. Retirer les locks du compte avant de supprimer des snapshots.
- Azure Backup pour Azure Files orchestre ces snapshots (rétention GFS, lock contre la suppression), pas pour NFS. Voir [Coffres](../05-monitoring-sauvegarde/04-coffres.md) et [Restauration](../05-monitoring-sauvegarde/05-restauration.md).

```bash
az storage blob snapshot --account-name monsa -c raw -n f.csv --auth-mode login
az storage share snapshot --account-name monsa -n partage
az storage share delete --account-name monsa -n partage --delete-snapshots include
```
```powershell
New-AzRmStorageShare -ResourceGroupName rg -StorageAccountName monsa -Name partage -Snapshot
```

### Point-in-time restore et protection du compte
- **Point-in-time restore** (PITR) : remet un ensemble de **block blobs** (jusqu'à 10 plages) à un état antérieur. GPv2 **standard** seulement, Hot/Cool, pas HNS. Exige **versioning + change feed + soft delete**, rétention PITR inférieure d'au moins 1 jour à celle du soft delete. Une restauration à la fois ; ne restaure ni conteneur supprimé ni blob Archive. Rôle : *Storage Account Contributor*.
- Aucun de ces mécanismes ne survit à la **suppression du compte** : poser un **resource lock** `CanNotDelete` (voir [Gouvernance](../01-identites-gouvernance/03-gouvernance.md)) et, pour Azure Files ou les blobs, **Azure Backup** (vault).
- **Immutabilité** (WORM : time-based retention, legal hold) : hors liste du guide, mais bloque les suppressions par lifecycle et peut bloquer l'object replication.

```bash
az storage account blob-service-properties update -g rg --account-name monsa --enable-change-feed true \
  --enable-versioning true --enable-delete-retention true --delete-retention-days 14 \
  --enable-restore-policy true --restore-days 13
az storage blob restore -g rg --account-name monsa --time-to-restore 2027-07-01T08:00:00Z --blob-range raw/a raw/m
```

## Lifecycle JSON

### Structure et filtres
- Une politique par compte, **100 règles max**, nom de règle jusqu'à 256 caractères (sensible à la casse), politique **lue et écrite en entier**. GPv2, premium block blob (sans tiering), Blob Storage ; block et append blobs ; ignore `$logs` et `$web`.
- Filtres (ET logique, pas d'exclusion) : `blobTypes` (**obligatoire** : `blockBlob`, `appendBlob`) ; `prefixMatch` (jusqu'à 10, **commence par le nom du conteneur**, sans joker) ; `blobIndexMatch` (tags, 10 max, espace de noms plat).
- Cibles : `baseBlob` (version courante), `version`, `snapshot`.

### Actions et conditions

| Action | Restrictions |
|---|---|
| `tierToCool`, `tierToCold` | Block blobs, comptes avec niveaux |
| `tierToArchive` | Pas en ZRS/GZRS/RA-GZRS, ni append, ni encryption scope, ni premium |
| `enableAutoTierToHotFromCool` | Avec `daysAfterLastAccessTimeGreaterThan` seulement ; pas pour versions et snapshots |
| `delete` | Pas pour les blobs immuables ; avec soft delete → blob soft-deleted |

| Condition | S'applique à |
|---|---|
| `daysAfterModificationGreaterThan` | Version courante |
| `daysAfterCreationGreaterThan` | Courante, versions (âge depuis la création des données), snapshots |
| `daysAfterLastAccessTimeGreaterThan` | Exige l'**access time tracking** (sinon date d'activation du suivi) |
| `daysAfterLastTierChangeGreaterThan` | `tierToArchive` seulement (évite de ré-archiver un blob réhydraté) |

- Plusieurs actions éligibles : la **moins chère** gagne (exemple de la doc : delete < tierToArchive < tierToCool). La version courante n'est pas supprimée tant que ses versions et snapshots existent.
- Exécution : jusqu'à **24 h** après une modification, puis périodique. Pour retirer une politique : la désactiver, attendre 24 h, la supprimer. Gratuit (on paie les Set Blob Tier) ; mise à jour du dernier accès facturée au plus une fois par 24 h. Événement `LifecyclePolicyCompleted`.
- À grande échelle multi-comptes : **Azure Storage Actions**.

```json
{
  "rules": [
    {
      "name": "logs-cycle",
      "enabled": true,
      "type": "Lifecycle",
      "definition": {
        "filters": { "blobTypes": ["blockBlob"], "prefixMatch": ["raw/logs/"] },
        "actions": {
          "baseBlob": {
            "tierToCool":    { "daysAfterModificationGreaterThan": 30 },
            "tierToArchive": { "daysAfterModificationGreaterThan": 90, "daysAfterLastTierChangeGreaterThan": 7 },
            "delete":        { "daysAfterModificationGreaterThan": 365 }
          },
          "version":  { "delete": { "daysAfterCreationGreaterThan": 90 } },
          "snapshot": { "delete": { "daysAfterCreationGreaterThan": 90 } }
        }
      }
    }
  ]
}
```
```bash
az storage account blob-service-properties update -g rg --account-name monsa --enable-last-access-tracking true
az storage account management-policy create -g rg --account-name monsa --policy @policy.json
az storage account management-policy show -g rg --account-name monsa
```
```powershell
Enable-AzStorageBlobLastAccessTimeTracking -ResourceGroupName rg -StorageAccountName monsa
```

## Tableaux de comparaison / de décision

**Quel niveau ?**

| Profil d'accès | Niveau |
|---|---|
| Lu plusieurs fois par jour | Hot |
| Quelques fois par mois, gardé ≥ 30 j | Cool |
| Quelques fois par an, lecture immédiate, ≥ 90 j | Cold |
| Conformité, délai de plusieurs heures accepté, ≥ 180 j | Archive (LRS/GRS/RA-GRS) |
| Premium block blob | Pas de niveaux : copier vers GPv2 |

**Quelle protection pour quel incident ?**

| Incident | Fonction |
|---|---|
| Blob écrasé | Versioning (ou soft delete blobs) |
| Blob supprimé | Soft delete blobs (ou versioning) |
| Conteneur supprimé | Soft delete conteneurs |
| Fichier corrompu dans un partage | Snapshot de partage |
| Partage supprimé | Soft delete partages |
| Retour arrière massif à une date | Point-in-time restore |
| Compte supprimé | Resource lock + Azure Backup |

**Quel partage ?**

| Besoin | Choix |
|---|---|
| Latence faible, NFS ou IOPS élevées | SSD provisioned v2 (`FileStorage`) |
| Partage SMB général, coûts prévisibles | HDD provisioned v2 |
| Partage SMB peu utilisé, géo-redondance | HDD pay-as-you-go *Cool* en GRS |

## Pièges d'examen
- Mettre **Archive** comme niveau par défaut du compte, ou archiver dans un compte **ZRS/GZRS** : impossible.
- Réhydrater avec une règle lifecycle : impossible ; et sans `daysAfterLastTierChangeGreaterThan`, une règle ré-archive le blob réhydraté.
- Choisir **Set Blob Tier** pour éviter les frais anticipés : c'est **Copy Blob** qui les évite.
- Compter sur les **snapshots** pour récupérer un partage supprimé : ils partent avec lui → soft delete des partages.
- Compter sur le soft delete des **blobs** pour récupérer un **conteneur** : il faut le soft delete des conteneurs.
- Restaurer un conteneur sous un nouveau nom : seulement sous le nom d'origine, une fois libéré.
- Écrire `prefixMatch: ["logs/"]` en oubliant le **nom du conteneur** en tête.
- Utiliser `daysAfterLastAccessTimeGreaterThan` sans activer l'**access time tracking**.
- Activer le versioning sur un compte **ADLS Gen2** ou croire qu'il protège contre la suppression du **compte**.
- Archiver un **append** ou **page** blob, ou changer le type d'un blob : impossible.

## Questions flash
1. Quelles durées minimales pour Cool, Cold et Archive ?
<details><summary>Réponse</summary>

30, 90 et 180 jours (frais de suppression anticipée au prorata).
</details>

2. Quelles redondances supportent le niveau Archive ?
<details><summary>Réponse</summary>

LRS, GRS et RA-GRS uniquement.
</details>

3. Délai d'une réhydratation Standard et High ?
<details><summary>Réponse</summary>

Standard : jusqu'à 15 h. High : en général moins d'1 h pour un objet de moins de 10 Go.
</details>

4. Quelle méthode de réhydratation évite les frais de suppression anticipée ?
<details><summary>Réponse</summary>

Copy Blob vers un nouveau blob en ligne : la source reste en Archive.
</details>

5. Valeurs par défaut du soft delete des partages sur un nouveau compte ?
<details><summary>Réponse</summary>

Activé, 7 jours de rétention (plage 1–365).
</details>

6. Combien de snapshots par partage et combien de temps ?
<details><summary>Réponse</summary>

200 snapshots maximum, conservés jusqu'à 10 ans ; ils sont supprimés avec le partage.
</details>

7. Comment restaurer la version précédente d'un blob versionné ?
<details><summary>Réponse</summary>

Copier la version précédente sur le blob de base (Copy Blob avec `?versionid=`), ce qui crée une nouvelle version courante.
</details>

8. Quels prérequis pour point-in-time restore ?
<details><summary>Réponse</summary>

Compte GPv2 standard sans HNS, versioning, change feed et soft delete activés, rétention PITR inférieure à celle du soft delete.
</details>

9. Combien de règles par politique lifecycle et quel filtre est obligatoire ?
<details><summary>Réponse</summary>

100 règles ; `blobTypes` est obligatoire.
</details>

10. Deux actions lifecycle s'appliquent au même blob (tierToCool et delete) : laquelle gagne ?
<details><summary>Réponse</summary>

La moins chère : delete.
</details>

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences du sous-domaine *Configure Azure Files and Azure Blob Storage*
- https://learn.microsoft.com/en-us/azure/storage/files/storage-files-planning — protocoles, médias, modèles de facturation, redondance, soft delete et snapshots
- https://learn.microsoft.com/en-us/azure/storage/files/create-classic-file-share — types de comptes et SKU par modèle, tailles, niveaux pay-as-you-go, commandes
- https://learn.microsoft.com/en-us/azure/storage/blobs/storage-blob-container-create — création de conteneurs
- https://learn.microsoft.com/en-us/azure/storage/blobs/anonymous-read-access-prevent — accès anonyme interdit par défaut, niveaux de conteneur
- https://learn.microsoft.com/en-us/rest/api/storageservices/understanding-block-blobs--append-blobs--and-page-blobs — types de blobs et limites
- https://learn.microsoft.com/en-us/azure/storage/blobs/access-tiers-overview — niveaux, durées minimales, défaut du compte, Archive, SLA
- https://learn.microsoft.com/en-us/azure/storage/blobs/archive-rehydrate-overview — Set Blob Tier vs Copy Blob, priorités, événements
- https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-blob-overview — soft delete blobs, interaction avec le versioning
- https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-container-overview — soft delete conteneurs, restauration sous le nom d'origine
- https://learn.microsoft.com/en-us/azure/storage/blobs/versioning-overview — versions, restauration par copie, limites
- https://learn.microsoft.com/en-us/azure/storage/blobs/snapshots-overview — snapshots de blobs
- https://learn.microsoft.com/en-us/azure/storage/blobs/point-in-time-restore-overview — prérequis et limites de PITR
- https://learn.microsoft.com/en-us/azure/storage/files/storage-snapshots-files — snapshots de partage, 200, 10 ans
- https://learn.microsoft.com/en-us/azure/storage/files/storage-files-prevent-file-share-deletion — soft delete des partages, commandes de restauration
- https://learn.microsoft.com/en-us/azure/storage/blobs/lifecycle-management-overview — exécution, 24 h, facturation, limites
- https://learn.microsoft.com/en-us/azure/storage/blobs/lifecycle-management-policy-structure — 100 règles, filtres, actions, conditions, action la moins chère
