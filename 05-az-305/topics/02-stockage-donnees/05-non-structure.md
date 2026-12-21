# Données non structurées : Blob, ADLS Gen2, Files, NetApp, disques — AZ-305
> Fiche détaillée du sujet « Non structuré » de la mind map de [02 — Stockage des données](../02-stockage-donnees.md). Domaine officiel : **Design data storage solutions (20–25 %)** — *Recommend a solution for storing unstructured data* et *Recommend a data storage solution to balance features, performance, and costs*.

## L'essentiel en 5 lignes
- Principe : le mode d'accès décide : HTTP → Blob, analytique → ADLS Gen2, partage de fichiers → Azure Files, NAS critique → NetApp Files.
- ADLS Gen2 = GPv2 + hierarchical namespace : renommages atomiques et ACL POSIX ; activation irréversible ; ni versioning, ni PITR, ni object replication.
- Azure Files : SMB ou NFS 4.1, provisioned v2 recommandé ; File Sync ajoute cache local et cloud tiering ; NetApp Files vise le sub-ms.
- Tiers : Hot, Cool 30 j, Cold 90 j, Archive 180 j hors ligne (réhydratation jusqu'à 15 h) ; Archive interdit en ZRS et GZRS.
- Disques de VM : Premium SSD v2 pour les bases, Ultra Disk pour l'extrême (LRS, jamais OS) ; Elastic SAN pour un SAN iSCSI partagé.

## Vue d'ensemble : quel service pour quelle charge

| Charge | Service | Pourquoi pas les autres |
|---|---|---|
| Objets (images, vidéos, sauvegardes, logs) via HTTP/SDK | **Blob Storage** (block blobs, GPv2) | Files : protocole fichier inutile et plus cher |
| Data lake analytique (Spark, Databricks, Fabric), ACL POSIX | **ADLS Gen2** (HNS) | Blob plat : renommer un « dossier » = copier chaque objet |
| IoT, IA, interactif : petites transactions à faible latence | **Premium block blobs** | GPv2 standard : latence variable |
| Partage Windows (ACL NTFS), lift-and-shift de serveur de fichiers | **Azure Files SMB** (+ File Sync) | Blob : pas de sémantique fichier |
| Partage Linux NFS 4.1 | **Azure Files NFS** | — |
| Montage NFS 3.0 d'un conteneur blob (gros volumes, HPC en lecture) | **Blob NFS 3.0** (HNS requis) | — |
| NAS très performant, sub-ms, SAP HANA, Oracle, HPC | **Azure NetApp Files** | Azure Files : latence et débit inférieurs |
| Disques de VM (SQL, Oracle sur IaaS) | **Managed disks** (Premium SSD v2, Ultra) | — |
| SAN en bloc consolidé partagé par plusieurs workloads | **Azure Elastic SAN** | — |

Bases d'administration (création de comptes, conteneurs, partages) : [AZ-104 comptes](../../../04-az-104/topics/02-stockage/02-compte.md) et [AZ-104 données](../../../04-az-104/topics/02-stockage/03-donnees.md).

## Types de comptes de stockage

| Type | Services | Redondance |
|---|---|---|
| **Standard general-purpose v2** | Blob (dont ADLS Gen2), Files, Queue, Table | LRS, GRS, RA-GRS, ZRS, GZRS, RA-GZRS |
| **Premium block blobs** (`BlockBlobStorage`) | Block blobs et append blobs | LRS, ZRS |
| **Premium file shares** (`FileStorage`) | Azure Files SSD | LRS, ZRS |
| **Premium page blobs** | Page blobs | LRS, ZRS |

- On **ne peut pas changer** le type d'un compte après création.
- GPv1 et Blob Storage (legacy) : « retired or scheduled for retirement » ; comptes classiques retirés le 31/08/2024.

## ADLS Gen2 : le hierarchical namespace
### Ce qu'apporte le hierarchical namespace
- Vrais **répertoires** : renommer ou supprimer un dossier devient « single atomic metadata operations on the directory » (crucial pour les commits Spark/Delta).
- **ACL POSIX** (accès et défaut) en plus d'Azure RBAC → sécurité fine par dossier/fichier.
- Pilote **ABFS** utilisé par Spark, Databricks, Synapse, Fabric (raccourcis OneLake).
- **NFS 3.0** sur Blob exige le HNS.

### Points de conception
- Activable sur un compte existant (upgrade), mais **irréversible** : « you can't revert it back to a flat namespace ».
- Copie vers une autre région pour un lac : redondance **GZRS/RA-GZRS**, ou copie par **AzCopy** / **Azure Data Factory** (l'object replication n'est pas une option).
- Fonctions **indisponibles** avec HNS : **versioning**, **change feed**, **point-in-time restore**, **WORM au niveau version**, **object replication** (« isn't supported in accounts that have a hierarchical namespace enabled »). Restent disponibles : soft delete, WORM au niveau conteneur, Azure Backup vaulted (voir [Protection des blobs](06-protection-blobs.md)).
- Redondance : **ZRS** recommandé pour un lac (HA zonale) ; GZRS si exigence régionale.
- Organisation type : zones *bronze / silver / gold* (ou raw / curated), formats **Parquet / Delta**, lifecycle Hot → Cool → Cold sur l'historique.

## Premium block blobs
- « Ideal for workloads that require fast and consistent response times and/or have a high number of input output operations per second ».
- Seuil de rentabilité indiqué : plus de **35 à 40 transactions par seconde par TB**.
- **Pas de tiers** Hot/Cool/Cold/Archive (ni Set Blob Tier ni lifecycle).
- Pas de conversion depuis GPv2 : créer un nouveau compte et migrer.

## Azure Files : partages SMB et NFS
### Médias, protocoles, facturation

| | SSD (premium) | HDD (standard) |
|---|---|---|
| SMB 3.x | Oui | Oui |
| NFS 4.1 | Oui | **Preview** (provisioned v2, LRS) |
| Modèles de facturation | **Provisioned v2**, provisioned v1 | **Provisioned v2**, pay-as-you-go (SMB seulement) |
| Redondance | LRS, ZRS | SMB : LRS, ZRS, GRS, GZRS ; NFS HDD : LRS |

- **Provisioned v2** : recommandé pour les nouveaux déploiements, capacité, IOPS et débit provisionnés séparément ; partage jusqu'à **256 TiB** (provisioned v1 : 100 TiB).
- **Pas de lecture sur le secondaire** : RA-GRS et RA-GZRS non supportés pour Azure Files.
- Identités SMB : **AD DS** on-prem, **Microsoft Entra Domain Services**, **Microsoft Entra Kerberos** (identités hybrides, clients joints à Entra) ; clé de compte déconseillée. Détails RBAC + NTFS : [AZ-104 accès](../../../04-az-104/topics/02-stockage/01-acces.md).

### Azure File Sync
- Agent sur **Windows Server** ; un partage Azure Files est le **cloud endpoint** central.
- **Cloud tiering** : garder localement les fichiers chauds, envoyer les fichiers rarement utilisés vers Azure.
- **Multi-site** : plusieurs serveurs (agences) synchronisés sans connexion serveur à serveur.
- Cas d'examen : « cache local en agence », « libérer de l'espace sur le serveur », « reprise rapide d'un serveur de fichiers ».
- Migration de partages : [Migration des fichiers](../05-infra-migration-reseau/04-fichiers.md).

## Azure NetApp Files : NAS sous la milliseconde

| Niveau de service | Débit par TiB provisionné |
|---|---|
| Standard | Jusqu'à 16 MiB/s |
| Premium | Jusqu'à 64 MiB/s |
| Ultra | Jusqu'à 128 MiB/s |
| Flexible | 128 MiB/s minimum, débit découplé de la capacité (pools QoS manuels) |

- Protocoles : **NFSv3**, **NFSv4.1**, **SMB 3.x**, **dual-protocol** (même volume en SMB et NFS), API objet compatible S3.
- Performances all-flash, **latence inférieure à la milliseconde**.
- Cas : **SAP HANA**, **Oracle**, HPC, bases sur NFS, VDI, home directories exigeants.
- Organisation : compte NetApp → **capacity pool** (niveau de service) → **volumes**, déployés dans un **subnet délégué**.
- Incompatible avec Azure File Sync (qui ne fonctionne qu'avec Azure Files).

## Disques managés et Elastic SAN

| Disque | Taille max | IOPS max | Débit max | Disque OS |
|---|---|---|---|---|
| **Ultra Disk** | 64 TiB | 400 000 | 10 000 MB/s | Non |
| **Premium SSD v2** | 64 TiB | 80 000 | 2 000 MB/s | Non |
| Premium SSD | 32 TiB | 20 000 | 900 MB/s | Oui |
| Standard SSD | 32 TiB | 6 000 | 750 MB/s | Oui |
| Standard HDD | 32 TiB | 2 000 (3 000 avec performance plus) | 500 MB/s | Oui, mais **retrait le 8 septembre 2028** |

- **Ultra Disk** : LRS seulement (pas de ZRS) ; IOPS et débit réglables à chaud → logs de bases très exigeants.
- **Premium SSD v2** : IOPS, débit et taille réglables indépendamment → choix par défaut pour SQL Server/Oracle sur VM.
- Les disques managés sont **LRS ou ZRS** (selon le type) : pas de redondance géographique native (→ Azure Site Recovery, voir [Site Recovery](../03-continuite/02-site-recovery.md)).
- **Azure Elastic SAN** : SAN managé, volumes **iSCSI**, « millions of IOPS », jusqu'à 80 000 IOPS par volume, **LRS ou ZRS** ; pour consolider le stockage bloc de VM, AKS, Azure VMware Solution. Le tier MI **Next-gen General Purpose** repose sur Elastic SAN.

## Tiers d'accès : Hot, Cool, Cold, Archive

| Tier | Durée min. facturée | Disponibilité | Usage |
|---|---|---|---|
| **Hot** | — | En ligne, ms | Accès fréquent ; stockage le plus cher, accès le moins cher |
| **Cool** | **30 jours** | En ligne | Peu consulté, sauvegardes courtes |
| **Cold** | **90 jours** | En ligne | Rarement lu, doit rester lisible immédiatement |
| **Archive** | **180 jours** | **Hors ligne** | Conformité, archives ; lecture après réhydratation |

- Seulement pour les **block blobs** ; tier par défaut du compte : Hot, Cool (ou Cold) ; **jamais Archive** par défaut.
- **Early deletion** : suppression ou changement de tier avant la durée minimale → frais au prorata (ex. blob archivé supprimé à 45 jours : 135 jours facturés).
- **Archive** : disponible en **LRS, GRS, RA-GRS** seulement.

### Réhydratation depuis Archive

| Priorité | Délai (objets < 10 GB) | Remarque |
|---|---|---|
| **Standard** | Jusqu'à **15 heures** | Moins cher |
| **High** | Souvent **moins d'une heure** | Max **10 GiB par heure** par compte |

- Deux méthodes : **Copy Blob** vers un tier en ligne (recommandé, évite l'early deletion, mais crée une seconde copie facturée) ou **Set Blob Tier** (non annulable).
- Le lifecycle management **ne réhydrate pas** depuis Archive.

### Lifecycle management
- Règles gratuites : déplacer vers Cool, Cold, Archive ou supprimer selon la date de **création**, de **dernière modification** ou de **dernier accès** (si le suivi des accès est activé) ; s'applique aux versions actuelles, versions précédentes et snapshots.
- Filtres : jusqu'à **10 préfixes** et **10 conditions de blob index tags** par règle.
- Prise d'effet : jusqu'à **24 h** pour la première exécution.
- Pas de tiering en premium block blobs.

### Smart tier et Turbo tier
- **Smart tier** : **GA** ; nouvelles données en Hot, objet non lu depuis **30 jours** → Cool, **90 jours** → Cold, un accès le ramène en Hot ; GPv2 en **ZRS, GZRS ou RA-GZRS** seulement ; pas d'Archive ; transitions internes, frais d'early deletion et de récupération **non facturés** (frais de monitoring pour les objets > 128 KiB).
- **Turbo tier** : **preview**, performance SSD dans un compte GPv2.

## Exemples CLI et Bicep (approfondissement)

Syntaxe utile pour un lab, hors du périmètre d'AZ-305 (l'examen ne teste pas la syntaxe).

**Créer un compte ADLS Gen2 en ZRS**

```bash
az storage account create -g rg-lake -n stlakeprod01 --kind StorageV2 \
  --sku Standard_ZRS --hns true --min-tls-version TLS1_2 --allow-blob-public-access false
```

## Tableaux de comparaison / de décision
### Équilibrer fonctionnalités, performance et coût

| Contrainte | Choix | Piège |
|---|---|---|
| Archivage rarement lu, coût minimal | **Archive** + LRS ou GRS | Pas d'Archive en ZRS/GZRS |
| Rarement lu mais lisible immédiatement | **Cold** | Archive = heures de réhydratation |
| Accès imprévisible, pas envie de gérer des règles | **Smart tier** (compte zone-redondant) | Pas d'Archive |
| Analytique | **ADLS Gen2** + Parquet/Delta, lifecycle sur l'historique | — |
| Clé-valeur simple, budget serré | **Table Storage** | Cosmos DB for Table si latence garantie |
| Partage de fichiers peu sensible à la latence | Azure Files **HDD provisioned v2** | SSD inutile |
| Partage de fichiers transactionnel (bases, VDI) | Azure Files **SSD** | — |
| NAS sub-ms | **Azure NetApp Files** | Plus cher |
| Disque de base de données sur VM | **Premium SSD v2** (Ultra si besoin extrême) | Ultra : LRS seulement, pas OS |

### Azure Files ou NetApp Files ou Blob NFS ?

| Besoin | Choix |
|---|---|
| SMB Windows, ACL NTFS, cache en agence | **Azure Files + File Sync** |
| NFS 4.1 Linux généraliste | **Azure Files NFS (SSD)** |
| SMB et NFS sur le même volume, sub-ms | **Azure NetApp Files** (dual-protocol) |
| Lire en NFS 3.0 des pétaoctets d'objets | **Blob NFS 3.0** (HNS) |

## Pièges d'examen
- **Archive en ZRS/GZRS** : non supporté.
- **Archive comme tier par défaut** du compte : impossible.
- **Lifecycle pour réhydrater** : non, Copy Blob ou Set Blob Tier.
- **Supprimer un blob Cool après 10 jours** : 20 jours d'early deletion facturés.
- **HNS désactivable** : non, l'activation est définitive.
- **Object replication sur ADLS Gen2** : non supporté ; copier avec GZRS, AzCopy ou Data Factory.
- **Premium block blobs + tier Cool** : pas de tiers sur ce type de compte.
- **Azure Files RA-GRS** : pas de lecture sur le secondaire.
- **File Sync avec NetApp Files** : File Sync ne fonctionne qu'avec Azure Files.
- **Ultra Disk en disque OS** ou en ZRS : non.
- **Standard HDD** pour un nouveau design de long terme : retrait annoncé le 08/09/2028.

## Questions flash
1. Qu'apporte le hierarchical namespace à un compte GPv2 ?
<details><summary>Réponse</summary>

Des répertoires réels (renommage/suppression **atomiques**) et des **ACL POSIX** : c'est ADLS Gen2.
</details>

2. Peut-on désactiver le HNS après l'avoir activé ?
<details><summary>Réponse</summary>

**Non**, l'activation est irréversible.
</details>

3. Durées minimales facturées de Cool, Cold et Archive ?
<details><summary>Réponse</summary>

**30**, **90** et **180** jours.
</details>

4. Délais de réhydratation standard et haute priorité ?
<details><summary>Réponse</summary>

Standard **jusqu'à 15 h** ; haute priorité souvent **< 1 h** pour les objets < 10 GB (10 GiB/h max par compte).
</details>

5. Sur quelles redondances Smart tier est-il disponible ?
<details><summary>Réponse</summary>

**ZRS, GZRS, RA-GZRS** (GPv2) ; c'est un tier GA qui n'inclut pas Archive.
</details>

6. Quel modèle de facturation Azure Files recommander pour un nouveau déploiement ?
<details><summary>Réponse</summary>

**Provisioned v2** (SSD ou HDD), jusqu'à 256 TiB par partage.
</details>

7. Débit par TiB du niveau Premium d'Azure NetApp Files ?
<details><summary>Réponse</summary>

Jusqu'à **64 MiB/s** (Standard 16, Ultra 128).
</details>

8. Quel disque managé pour un SQL Server sur VM qui veut régler IOPS et débit indépendamment de la taille ?
<details><summary>Réponse</summary>

**Premium SSD v2** (Ultra Disk si les besoins dépassent 80 000 IOPS).
</details>

9. Quel service pour un cache de fichiers en agence avec cloud tiering ?
<details><summary>Réponse</summary>

**Azure File Sync** avec un partage **Azure Files**.
</details>

10. À partir de quel volume de transactions les premium block blobs deviennent-ils rentables ?
<details><summary>Réponse</summary>

Au-delà de **35 à 40 transactions par seconde par TB**.
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/storage/common/storage-account-overview — types de comptes et redondances, legacy
- https://learn.microsoft.com/en-us/azure/storage/blobs/access-tiers-overview — tiers, durées minimales, early deletion, Archive et redondance, Turbo tier (preview)
- https://learn.microsoft.com/en-us/azure/storage/blobs/access-tiers-smart — Smart tier GA, 30/90 jours, redondances, facturation
- https://learn.microsoft.com/en-us/azure/storage/blobs/archive-rehydrate-overview — priorités, 15 h, < 1 h, 10 GiB/h, Copy vs Set Blob Tier
- https://learn.microsoft.com/en-us/azure/storage/blobs/lifecycle-management-overview — conditions, versions, 24 h, 10 préfixes
- https://learn.microsoft.com/en-us/azure/storage/blobs/data-lake-storage-introduction — HNS, ACL POSIX
- https://learn.microsoft.com/en-us/azure/storage/blobs/data-lake-storage-namespace — opérations atomiques, irréversibilité
- https://learn.microsoft.com/en-us/azure/storage/blobs/storage-feature-support-in-storage-accounts — matrice des fonctions avec HNS (versioning, change feed, PITR, object replication non supportés)
- https://learn.microsoft.com/en-us/azure/storage/blobs/storage-blob-block-blob-premium — cas d'usage, 35–40 TPS/TB
- https://learn.microsoft.com/en-us/azure/storage/blobs/network-file-system-protocol-support — NFS 3.0 exige HNS
- https://learn.microsoft.com/en-us/azure/storage/files/storage-files-planning — SSD/HDD, SMB/NFS, identités, redondance
- https://learn.microsoft.com/en-us/azure/storage/files/understanding-billing — provisioned v2/v1, pay-as-you-go, 256 TiB
- https://learn.microsoft.com/en-us/azure/storage/file-sync/file-sync-introduction — cloud tiering, multi-site
- https://learn.microsoft.com/en-us/azure/azure-netapp-files/azure-netapp-files-introduction — protocoles, latence sub-ms
- https://learn.microsoft.com/en-us/azure/azure-netapp-files/azure-netapp-files-service-levels — 16/64/128 MiB/s par TiB, Flexible
- https://learn.microsoft.com/en-us/azure/virtual-machines/disks-types — types de disques, limites, retrait Standard HDD
- https://learn.microsoft.com/en-us/azure/storage/elastic-san/elastic-san-introduction — Elastic SAN, iSCSI, LRS/ZRS
