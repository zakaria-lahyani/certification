# Protection des données non structurées — AZ-305

> Fiche détaillée du sujet « Non structuré » de la mind map de [03 — Continuité d'activité](../03-continuite.md). Domaine officiel : **Design business continuity solutions (15–20 %)**, compétence « Recommend a backup and recovery solution for unstructured data ».

## L'essentiel en 5 lignes

- **Soft delete** (blobs et conteneurs) rattrape une suppression ; le **versioning** conserve chaque état précédent d'un blob et rattrape un écrasement. Avec le **change feed**, ils permettent le **PITR de blobs**, qui remet un ensemble de block blobs à un instant donné.
- **Azure Backup pour blobs** : la sauvegarde **operational** reste dans le compte (PITR géré, jusqu'à 360 jours, restauration dans le même compte) ; la sauvegarde **vaulted** copie les données dans un **Backup vault** isolé (jusqu'à 10 ans, restauration dans un **autre** compte). Seule la vaulted protège contre la perte ou la compromission du compte.
- **La redondance n'est pas une sauvegarde** : LRS, ZRS, GRS et GZRS répliquent aussi les suppressions et les corruptions. Ils protègent contre les pannes matérielles, de zone ou de région, pas contre l'erreur humaine ni le ransomware.
- **Failover géré par le client** (GRS, GZRS, RA-*) : le **planned failover** est sans perte et conserve la géo-redondance ; l'**unplanned failover** perd les écritures postérieures au **Last Sync Time** et laisse le compte en **LRS**. La bascule gérée par Microsoft ne doit pas entrer dans un plan de DR.
- Compléments : **immutabilité WORM** (time-based ou legal hold) pour la conformité et le ransomware ; **object replication** pour une copie asynchrone vers un autre compte (pas une sauvegarde) ; Azure Files protégé par snapshots et vault-standard tier.

## Soft delete et versioning

### Mécanismes de protection natifs

| Mécanisme | Protège contre | Rétention | Remarque |
|---|---|---|---|
| Soft delete de blob | Suppression d'un blob ou d'un snapshot | 1 à 365 jours | Récupération par undelete |
| Soft delete de conteneur | Suppression d'un conteneur | 1 à 365 jours | Ne protège pas les blobs supprimés un par un |
| Versioning | Écrasement et suppression | Illimitée (à gérer par lifecycle) | Chaque écriture crée une version ; coût de stockage |
| Change feed | Traçabilité des modifications | Configurable | Prérequis du PITR et de l'object replication |
| PITR de blobs | Corruption à grande échelle, erreur applicative | Inférieure d'au moins 1 jour au soft delete | Restaure des plages de block blobs |
| Verrou de ressource `CanNotDelete` | Suppression du compte | Permanent | Ne protège pas les données à l'intérieur |

### PITR de blobs : prérequis et limites

- Compte **GPv2 standard**, block blobs uniquement, tiers **hot et cool** (pas archive).
- Nécessite **soft delete + versioning + change feed**.
- La rétention PITR doit être inférieure d'**au moins un jour** à celle du soft delete.
- **Pas d'espace de noms hiérarchique** (ADLS Gen2 exclu).
- Ne restaure **pas les conteneurs supprimés** (utiliser le soft delete de conteneur).
- Incompatible avec l'immutabilité au niveau **version**, et pas pris en charge avec le planned failover géré par le client.

```bash
az storage account blob-service-properties update \
  --account-name stdocsweu --resource-group rg-data \
  --enable-delete-retention true --delete-retention-days 14 \
  --enable-container-delete-retention true --container-delete-retention-days 14 \
  --enable-versioning true --enable-change-feed true \
  --enable-restore-policy true --restore-days 13
```

## Sauvegarde operational ou vaulted des blobs

### Comparatif

| Critère | Operational backup | Vaulted backup |
|---|---|---|
| Emplacement des données | Dans le compte source | Copie dans un **Backup vault** |
| Mécanisme | PITR géré (soft delete, versioning, change feed) + verrou de suppression | Object replication vers le coffre, points quotidiens ou hebdomadaires |
| Rétention | Jusqu'à **360 jours** | Jusqu'à **10 ans** |
| Granularité | Continue (instant quelconque) | Points planifiés |
| Restauration | **Même compte** | **Autre compte** uniquement |
| Protège si le compte est supprimé ou compromis | Non | Oui |
| Immutabilité et soft delete du coffre | Non applicables | Oui |
| Échelle | Compte entier | Jusqu'à 1 000 conteneurs |

- Les **nouvelles politiques** incluent toujours le niveau vaulted : on ne peut plus créer de politique uniquement operational.
- L'operational backup règle lui-même le soft delete à la rétention PITR + 5 jours et pose un **verrou de suppression** sur le compte.
- Rôle à donner à l'identité managée du Backup vault : **Storage Account Backup Contributor** sur le compte.

### ADLS Gen2

- **Vaulted backup** dans un Backup vault, dans des régions précises ; fréquence quotidienne ou hebdomadaire ; rétention jusqu'à **10 ans**.
- Restauration vers un **autre compte**, dans la **même région** que le coffre.
- Une sauvegarde prend au moins 30 à 40 minutes (snapshots toutes les 15 minutes).
- Le PITR de blobs et l'object replication ne s'appliquent pas aux comptes à espace de noms hiérarchique : la vaulted backup est donc la voie de sauvegarde d'ADLS Gen2.

### Azure Files

| Option | Principe | Usage |
|---|---|---|
| Soft delete des partages | Récupère un partage supprimé | Protection de base, à activer partout |
| Share snapshots | Snapshots en lecture seule, dans le compte | Restauration de fichiers par l'utilisateur (Previous Versions) |
| Azure Backup, snapshot tier | Snapshots planifiés gérés par un Recovery Services vault | Restauration rapide, rétention moyenne |
| Azure Backup, vault-standard tier (GA) | Copie des données dans le coffre | Isolation, rétention longue, protection ransomware, CRR |

Azure Backup protège ses snapshots par un **bail** (leased snapshots), ce qui empêche leur suppression accidentelle avec le partage. Azure File Sync **ne prend pas en charge** le failover du compte : pour la DR, prévoir un autre compte et un autre Storage Sync Service.

## La redondance n'est pas une sauvegarde

### Options de redondance

| Option | Copies | Survit à | Lecture secondaire | Durabilité annuelle |
|---|---|---|---|---|
| LRS | 3 dans un datacenter | Panne de disque ou de rack | Non | ≥ 11 neuf |
| ZRS | 3 dans 3 zones | Panne de zone | Non | ≥ 12 neuf |
| GRS | LRS primaire + LRS dans la région appairée | Panne régionale | Non (après failover) | ≥ 16 neuf |
| RA-GRS | Comme GRS | Panne régionale | **Oui**, endpoint `-secondary` | ≥ 16 neuf |
| GZRS | ZRS primaire + LRS secondaire | Zone et région | Non (après failover) | ≥ 16 neuf |
| RA-GZRS | Comme GZRS | Zone et région | **Oui** | ≥ 16 neuf |

Le choix détaillé de la redondance est traité dans [07 — Redondance](../02-stockage-donnees/07-redondance.md) ; la configuration est dans [Compte de stockage (AZ-104)](../../../04-az-104/topics/02-stockage/02-compte.md).

### Ce que chaque menace exige

| Menace | Redondance suffit ? | Protection adaptée |
|---|---|---|
| Panne d'un disque ou d'un rack | Oui (LRS) | — |
| Panne d'une zone | Oui (ZRS, GZRS) | — |
| Panne d'une région | Oui (GRS, GZRS) avec failover | Failover client |
| Suppression accidentelle d'un blob | **Non** | Soft delete, versioning |
| Écrasement ou corruption applicative | **Non** | Versioning, PITR blob |
| Ransomware avec identifiants admin | **Non** | Vaulted backup + immutable vault + MUA, WORM |
| Suppression du compte | **Non** | Verrou `CanNotDelete` + vaulted backup |
| Rétention réglementaire 7 ans | **Non** | Immutabilité time-based + lifecycle |

### Immutabilité (WORM)

- **Time-based retention** : 1 à 146 000 jours. États *unlocked* (modifiable, pour tester) puis *locked* (ne peut plus qu'être prolongée, au plus 5 fois pour une politique de conteneur).
- **Legal hold** : conservation sans durée, jusqu'à la levée explicite du tag.
- Portée **conteneur** ou **version** (la portée version n'est pas disponible avec un espace de noms hiérarchique).
- Conforme SEC 17a-4(f), FINRA, CFTC. Sans coût supplémentaire.
- **Incompatible avec le PITR de blobs**.

```bash
# Rétention WORM de 7 ans sur le conteneur d'archives, puis verrouillage
az storage container immutability-policy create --resource-group rg-data \
  --account-name starchweu --container-name invoices --period 2557

etag=$(az storage container immutability-policy show --resource-group rg-data \
  --account-name starchweu --container-name invoices --query etag -o tsv)
az storage container immutability-policy lock --resource-group rg-data \
  --account-name starchweu --container-name invoices --if-match "$etag"
```

### Object replication

- Copie **asynchrone** de block blobs d'un compte source vers un ou deux comptes de destination (n'importe quelle région).
- Prérequis : **versioning** des deux côtés, **change feed** sur la source ; GPv2 ou premium block blob ; pas d'espace de noms hiérarchique.
- Limites : **2 comptes de destination** par source, **1 000 règles** par politique ; le conteneur de destination est en **lecture seule** tant que la règle existe.
- **Priority replication** : 99 % des objets répliqués en moins de 15 minutes, avec SLA, entre régions d'un même continent.
- Réplication entre tenants désactivée par défaut pour les nouveaux comptes (depuis décembre 2023).
- **Pas une sauvegarde** : une suppression ou un écrasement est répliqué. Incompatible avec le failover géré par le client.

## Failover géré par le client (GRS)

### Types de bascule

| Type | Déclenchement | Perte de données | Redondance après bascule |
|---|---|---|---|
| **Planned failover** (customer-managed) | Client, primaire disponible | **Aucune** | Géo-redondance conservée (rôles inversés) |
| **Unplanned failover** (customer-managed) | Client, primaire indisponible | Écritures après le **Last Sync Time** | Compte en **LRS** ; la copie de l'ancien primaire est supprimée |
| **Microsoft-managed failover** | Microsoft, panne régionale majeure | Possible | Région entière ; ne pas compter dessus |

- Après un unplanned failover, il faut **reconfigurer la géo-redondance** (nouvelle copie complète, facturée). Un compte GZRS passe en LRS, puis en ZRS après le retour.
- Le planned failover prend en charge l'espace de noms hiérarchique, mais pas le change feed, l'object replication ni le PITR de blobs.
- Non pris en charge par le failover : Azure File Sync, premium block blobs, comptes source ou destination d'object replication, NFSv3.
- Le **fournisseur de ressources** (plan de contrôle) ne bascule pas : certaines opérations de gestion peuvent rester indisponibles.

### Last Sync Time et conception

- Le **Last Sync Time** indique jusqu'à quand les écritures sont garanties sur le secondaire. Le décalage est généralement **inférieur à 1 heure**, sans garantie.
- Pour une **lecture continue** pendant une panne, utiliser **RA-GRS ou RA-GZRS** (RA-GZRS recommandé pour la disponibilité maximale) et coder l'application pour lire sur l'endpoint secondaire en cas d'échec.

```bash
# Dernier instant synchronisé vers le secondaire
az storage account show --name stdocsweu --resource-group rg-data \
  --expand geoReplicationStats --query geoReplicationStats.lastSyncTime

# Bascule planifiée sans perte (primaire disponible)
az storage account failover --name stdocsweu --resource-group rg-data --failover-type Planned

# Bascule non planifiée (panne du primaire, perte possible)
az storage account failover --name stdocsweu --resource-group rg-data
```

## Tableaux de comparaison / de décision

### Exigence → solution

| Exigence | Solution |
|---|---|
| Récupérer un blob supprimé il y a 3 jours | Soft delete de blob |
| Revenir à la version d'hier d'un fichier écrasé | Versioning |
| Remettre un conteneur entier à l'état d'il y a 2 heures | PITR de blobs (ou operational backup) |
| Copie isolée des blobs, résistante à la compromission du compte, 7 ans | Vaulted backup + immutable vault |
| Sauvegarde d'ADLS Gen2 | Vaulted backup (Backup vault) |
| Archives non modifiables 10 ans (SEC 17a-4) | Immutabilité time-based locked |
| Lire les données pendant une panne régionale | RA-GRS / RA-GZRS |
| Basculer un compte pour un exercice sans perte | Planned failover |
| Copie quasi temps réel vers un compte d'une autre région, lisible | Object replication (priority replication si SLA requis) |
| Partage Azure Files protégé contre le ransomware | Azure Backup vault-standard tier + immutable vault |

### Arbre de décision

1. La menace est-elle une **panne d'infrastructure** ? → Redondance (ZRS, GZRS) et failover client.
2. Est-ce une **erreur humaine ou applicative** récente ? → Soft delete, versioning, PITR ou operational backup.
3. Faut-il survivre à la **compromission du compte** ou d'un administrateur ? → Vaulted backup + immutable vault + MUA.
4. Existe-t-il une **obligation réglementaire** de non-modification ? → Immutabilité WORM (time-based locked ou legal hold).
5. Faut-il une **copie lisible** ailleurs ? → RA-GZRS ou object replication.

## Pièges d'examen

- Proposer GRS ou GZRS comme protection contre la suppression ou le ransomware : la suppression est répliquée.
- Croire qu'un unplanned failover conserve la géo-redondance : le compte devient LRS.
- Oublier le Last Sync Time : les écritures postérieures sont perdues lors d'un unplanned failover.
- Activer le PITR de blobs sur un compte ADLS Gen2 (espace de noms hiérarchique) : non pris en charge, il faut la vaulted backup.
- Restaurer une vaulted backup dans le compte d'origine : elle restaure uniquement dans un autre compte.
- Prendre l'object replication pour une sauvegarde : elle réplique aussi les suppressions.
- Combiner PITR de blobs et immutabilité WORM sur les mêmes données : incompatible.
- Penser que l'immutable vault protège la sauvegarde operational : elle reste dans le compte, hors du coffre.
- Croire que le soft delete de conteneur restaure des blobs supprimés individuellement : il faut le soft delete de blob.
- Compter sur le Microsoft-managed failover pour un RTO : il n'intervient que pour une panne régionale majeure, à la discrétion de Microsoft.

## Questions flash

1. Quels mécanismes faut-il activer pour le PITR de blobs ?
<details><summary>Réponse</summary>

Soft delete de blob, versioning et change feed, avec une rétention PITR inférieure d'au moins un jour à celle du soft delete.
</details>

2. Quelle sauvegarde de blobs protège contre la suppression du compte de stockage ?
<details><summary>Réponse</summary>

La vaulted backup, car les données sont copiées dans un Backup vault séparé.
</details>

3. Quelle est la rétention maximale de l'operational backup et de la vaulted backup des blobs ?
<details><summary>Réponse</summary>

Operational : 360 jours. Vaulted : 10 ans.
</details>

4. Après un unplanned failover d'un compte GRS, quelle est la redondance du compte ?
<details><summary>Réponse</summary>

LRS. Il faut reconfigurer la géo-redondance, ce qui déclenche une copie complète.
</details>

5. Quelle différence entre planned et unplanned failover géré par le client ?
<details><summary>Réponse</summary>

Planned : primaire disponible, aucune perte, géo-redondance conservée. Unplanned : primaire indisponible, perte des écritures après le Last Sync Time, compte en LRS.
</details>

6. Comment lire des blobs pendant une panne de la région primaire sans attendre une bascule ?
<details><summary>Réponse</summary>

Avec RA-GRS ou RA-GZRS, en lisant sur l'endpoint secondaire (`<compte>-secondary`).
</details>

7. Quelle solution pour garantir que des factures ne peuvent pas être modifiées ni supprimées pendant 7 ans ?
<details><summary>Réponse</summary>

Une politique d'immutabilité time-based de 7 ans, verrouillée (locked), sur le conteneur ou au niveau version.
</details>

8. L'object replication peut-elle servir de sauvegarde ?
<details><summary>Réponse</summary>

Non : elle réplique aussi les suppressions et les écrasements. C'est une copie asynchrone, pas une protection dans le temps.
</details>

9. Comment sauvegarder un compte ADLS Gen2 ?
<details><summary>Réponse</summary>

Avec la vaulted backup dans un Backup vault (quotidienne ou hebdomadaire, jusqu'à 10 ans, restauration vers un autre compte de la même région que le coffre).
</details>

10. Quel tier d'Azure Backup pour Azure Files assure l'isolation des données contre le ransomware ?
<details><summary>Réponse</summary>

Le vault-standard tier, qui copie les données dans le Recovery Services vault (à combiner avec un immutable vault et MUA).
</details>

## Sources

- https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-blob-overview — soft delete de blob, durées de rétention
- https://learn.microsoft.com/en-us/azure/storage/blobs/versioning-overview — versioning, coût, interactions
- https://learn.microsoft.com/en-us/azure/storage/blobs/point-in-time-restore-overview — prérequis et limites du PITR de blobs
- https://learn.microsoft.com/en-us/azure/backup/blob-backup-overview — operational vs vaulted, 360 jours et 10 ans, restauration, 1 000 conteneurs
- https://learn.microsoft.com/en-us/azure/backup/azure-data-lake-storage-backup-overview — vaulted backup ADLS Gen2, restauration, durée de sauvegarde
- https://learn.microsoft.com/en-us/azure/backup/azure-file-share-backup-overview — snapshot tier et vault-standard tier, leased snapshots
- https://learn.microsoft.com/en-us/azure/storage/common/storage-disaster-recovery-guidance — types de failover, Last Sync Time, limitations, RA-GZRS
- https://learn.microsoft.com/en-us/azure/storage/common/storage-redundancy — LRS, ZRS, GRS, GZRS, durabilité
- https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-storage-overview — time-based, legal hold, portée conteneur ou version, conformité
- https://learn.microsoft.com/en-us/azure/storage/blobs/object-replication-overview — prérequis, limites, priority replication, cross-tenant
