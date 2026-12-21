# Restauration avec Azure Backup — AZ-104

> Fiche détaillée du sujet « Restauration » de la mind map de [05 — Monitoring et sauvegarde](../05-monitoring-sauvegarde.md). Domaine officiel : **Monitor and maintain Azure resources (10–15 %)**, sous-partie *Implement backup and recovery* : « Perform backup and restore operations by using Azure Backup ».

## L'essentiel en 5 lignes

- **Principe :** restaurer le minimum : fichiers → **File Recovery** ; même VM → **Replace existing** ; VM neuve → **Create new VM** / **Restore disks**.
- **Restore disks** donne des disques managés et un **template ARM** pour personnaliser la VM (taille, réseau, availability set).
- **Replace existing** exige que la VM **existe encore** ; impossible en Cross Region Restore.
- **Cross Region Restore** : coffre **GRS** avec l'option activée, tier **vault** seulement, compte de **staging** dans la région secondaire.
- Azure Files : partage complet ou jusqu'à **99 fichiers** par restauration depuis les snapshots ; le tier vaulted ne restaure que le partage complet.

## Points de restauration et préparation

### Types de points

| Type affiché | Où sont les données | Vitesse de restauration |
|---|---|---|
| **Snapshot** | Snapshots locaux (instant restore, 1 à 5 jours en Standard, 1 à 30 en Enhanced) | Rapide |
| **Snapshot and Vault** | Snapshot + copie dans le coffre | Rapide (via snapshot) |
| **Vault** | Coffre seulement | Plus lente |
| **Vault (Secondary region)** | Copie GRS dans la région appairée | Utilisée par CRR |

### Compte de stockage de staging

- Utilisé pour stocker la configuration de la VM et, selon les cas, les VHD restaurés ou le template.
- Doit être dans la **même région que le coffre** (ou dans la **région secondaire** pour CRR) ; seuls ces comptes sont proposés.
- Redondance **ZRS** acceptée ; compte *Blob Storage* refusé ; compte **Premium** refusé pour restaurer une VM non premium (et refusé s'il a des règles réseau pour une VM managée).

### Rôles pour restaurer une VM

| Portée | Rôle |
|---|---|
| Coffre | **Backup Operator** |
| VM source | **Virtual Machine Contributor** |
| Groupe de ressources cible | **Contributor** |
| Compte de staging | **Storage Account Contributor** |
| CRR | Backup Operator sur l'**abonnement** du coffre |

Rappel : Backup Operator peut restaurer mais pas modifier les stratégies ni supprimer des sauvegardes (voir [Coffres](04-coffres.md) et [Azure RBAC](../01-identites-gouvernance/02-azure-rbac.md)).

## Créer une nouvelle VM ou restaurer les disques

### Create new VM

- Crée une **nouvelle VM** à partir du point de restauration, dans la **même région** (sauf CRR), avec un nom, un groupe, un VNet et un sous-réseau existants.
- Paramétrage simple : pas de choix fin de taille ou de disques (pour ça, *Restore disks*).
- Si la création de la VM échoue, les **disques** sont tout de même restaurés.
- Pas de restauration sur une VM déjà existante avec cette option.

### Restore disks

- Restaure les **managed disks** dans un groupe de ressources cible, plus un **template ARM** (et la configuration) dans le compte de staging.
- Usages : personnaliser la VM avant création (taille, availability set, extensions, IP), attacher les disques à une autre VM, créer une VM par template.
- Pour les points **Vault-Standard** de moins de 4 To et moins de 16 disques, des copies VHD sont aussi placées dans le compte de staging.
- Restauration du seul disque OS possible (`--restore-only-osdisk`) ou d'une liste de disques.

```bash
# 1. Lister les points de restauration
az backup recoverypoint list -g rg-bkp -v rsv-prod \
  -c vm-web01 -i vm-web01 --backup-management-type AzureIaasVM -o table

# 2. Restaurer les disques + template dans rg-restore
az backup restore restore-disks -g rg-bkp -v rsv-prod \
  -c vm-web01 -i vm-web01 -r <rp-name> \
  --storage-account stbkpstaging --target-resource-group rg-restore

# 2bis. Ou créer directement une nouvelle VM (alternate location)
az backup restore restore-disks -g rg-bkp -v rsv-prod \
  -c vm-web01 -i vm-web01 -r <rp-name> \
  --storage-account stbkpstaging --target-resource-group rg-restore \
  --target-vm-name vm-web01-restored --target-vnet-name vnet-app \
  --target-vnet-resource-group rg-net --target-subnet-name snet-web

# 3. Suivre le job
az backup job list -g rg-bkp -v rsv-prod -o table
```

```powershell
$v    = Get-AzRecoveryServicesVault -ResourceGroupName rg-bkp -Name rsv-prod
$cont = Get-AzRecoveryServicesBackupContainer -ContainerType AzureVM -FriendlyName vm-web01 -VaultId $v.ID
$item = Get-AzRecoveryServicesBackupItem -Container $cont -WorkloadType AzureVM -VaultId $v.ID
$rp   = Get-AzRecoveryServicesBackupRecoveryPoint -Item $item -VaultId $v.ID
Restore-AzRecoveryServicesBackupItem -RecoveryPoint $rp[0] `
  -StorageAccountName stbkpstaging -StorageAccountResourceGroupName rg-bkp `
  -TargetResourceGroupName rg-restore -VaultId $v.ID
```

## Replace existing : remplacer les disques de la VM

- Remplace les **disques** de la VM existante par ceux du point de restauration ; la VM garde sa configuration (NIC, IP, extensions).
- La VM doit **exister**.
- Azure Backup prend un **snapshot** des disques actuels avant le remplacement et le copie dans le coffre ; les **disques d'origine** restent dans le groupe de ressources (à supprimer manuellement).
- Non supporté : VM classiques, disques **non managés**, VM **généralisées**.
- Uniquement dans l'abonnement de la VM protégée ; à utiliser quand le transfert *Transfer data to vault* du point est terminé.
- En CLI : `az backup restore restore-disks ... --restore-mode OriginalLocation`.

## File Recovery : récupérer des fichiers isolés

### Déroulé

1. Coffre > Backup items > VM > **File Recovery**.
2. Choisir un point de restauration, **Download Executable** (Windows) ou **script** Python (Linux) ; noter le **mot de passe** affiché.
3. Exécuter le script **en administrateur** sur une machine compatible : il monte les volumes du point de restauration comme **disques iSCSI** (lettres de lecteur).
4. Copier les fichiers voulus (accès **en lecture seule**).
5. **Unmount Disks** dans le portail (ou après 12 h, le montage expire).

### Contraintes

| Contrainte | Valeur |
|---|---|
| Validité du script | **12 heures** |
| Ports sortants | **443** (et **3260** pour iSCSI) |
| Débit indicatif | Environ 1 Go par heure ; conseillé pour **10 Go** ou moins |
| VM chiffrées (ADE) | Non supporté pour ce scénario |
| Plus de 16 disques ou plus de 4 To, Storage Spaces, LVM, RAID | Exécuter le script sur **une autre machine** avec un OS compatible |
| Système d'exploitation | La machine qui exécute le script doit pouvoir lire le système de fichiers de la VM sauvegardée |

```bash
# Télécharger le script de montage puis fermer l'accès
az backup restore files mount-rp -g rg-bkp -v rsv-prod -c vm-web01 -i vm-web01 -r <rp-name>
az backup restore files unmount-rp -g rg-bkp -v rsv-prod -c vm-web01 -i vm-web01 -r <rp-name>
```

```powershell
Get-AzRecoveryServicesBackupRPMountScript -RecoveryPoint $rp[0] -VaultId $v.ID
Disable-AzRecoveryServicesBackupRPMountScript -RecoveryPoint $rp[0] -VaultId $v.ID
```

Pour gros volumes : préférer *Restore disks* et attacher le disque restauré à une VM.

## Cross Region Restore : restaurer dans la région appairée

| Point | Règle |
|---|---|
| Prérequis | Coffre **GRS** + **Cross Region Restore** activé (coût supplémentaire) |
| Tier utilisé | **Vault** uniquement (points *Vault (Secondary region)*) |
| Options | **Create VM** ou **Restore disks** ; pas *Replace existing* |
| Staging | Compte de stockage dans la **région secondaire** |
| Délai | Jusqu'à **48 h** pour que les éléments apparaissent côté secondaire ; RPO secondaire jusqu'à **36 h** |
| Jobs | Les jobs CRR **ne peuvent pas être annulés** |
| Non supporté | Restauration avec **managed identities** ; Ultra Disk et Premium SSD v2 hors des régions listées par la matrice de support ; au-delà de 16 disques, pas de VHD créés |
| Rôle | Backup Operator sur l'abonnement du coffre |

```bash
az backup recoverypoint list -g rg-bkp -v rsv-prod -c vm-web01 -i vm-web01 \
  --backup-management-type AzureIaasVM --use-secondary-region -o table
az backup restore restore-disks -g rg-bkp -v rsv-prod -c vm-web01 -i vm-web01 -r <rp-name> \
  --storage-account <id-du-compte-en-region-secondaire> \
  --target-resource-group rg-restore-ne --use-secondary-region
```

## Restaurer dans un autre abonnement, une autre zone ou un autre tenant

| Option | Règles clés |
|---|---|
| **Cross Subscription Restore (CSR)** | Même **tenant** ; tier **snapshot** seulement vers l'abonnement de la VM protégée ; tier **vault** vers l'abonnement de la VM ou du coffre ou un autre abonnement du tenant ; CSR activé par défaut sur le coffre ; non supporté pour VM ADE ou CMK |
| **Cross Zonal Restore (CZR)** | VM **managées** ; tier **vault** ; coffre **ZRS** ou coffre avec CRR ; pas de VM chiffrées ; option `--target-zone 1|2|3` |
| **Cross Tenant Restore** | En **préversion** ; rôles dédiés côté tenant cible |

## Autres charges

### Azure Files

| Option | Détail |
|---|---|
| Partage complet | Emplacement d'origine ou autre partage (autre compte possible) |
| Fichiers / dossiers | Jusqu'à **99** éléments par restauration ; depuis le tier snapshot |
| Conflits | **Overwrite** ou **Skip** |
| Vault-Standard | Restauration du **partage complet** uniquement |
| Fréquence | Jusqu'à 20 restaurations par jour |
| Rôles | Backup Operator + **Storage Account Backup Contributor** |

```bash
# Partage complet vers l'emplacement d'origine
az backup restore restore-azurefileshare -g rg-bkp -v rsv-prod \
  -c stfiles01 -i partage1 -r <rp-name> \
  --restore-mode OriginalLocation --resolve-conflict Overwrite

# Un fichier vers un autre partage
az backup restore restore-azurefiles -g rg-bkp -v rsv-prod \
  -c stfiles01 -i partage1 -r <rp-name> \
  --restore-mode AlternateLocation --resolve-conflict Skip \
  --source-file-type File --source-file-path dossier/rapport.xlsx \
  --target-storage-account stfiles02 --target-file-share restore --target-folder recup
```

### MARS (fichiers on-premises)

- Assistant **Recover Data** dans la console de l'agent : *This server* ou *Another server* (avec vault credentials et la **passphrase**), choix du point, montage du volume puis copie.

### Backup vault (disques, blobs)

- **Azure Disks** : restauration en **nouveau disque** (pas d'écrasement du disque source), puis attachement à une VM.
- **Blobs operational backup** : restauration à un **instant donné** dans le même compte (tous les conteneurs ou une sélection).

### Opérations de sauvegarde à connaître

- **Backup now** (à la demande) : choisir la date d'expiration du point (`--retain-until`).
- **Stop backup** : *Retain backup data* (les points restent selon la stratégie, facturés) ou *Delete backup data* (soft delete s'applique ; bloqué par un immutable vault).
- **Resume backup** après un arrêt avec conservation.

## Tableaux de comparaison / de décision

### Quelle option de restauration de VM ?

| Situation | Option |
|---|---|
| La VM a été supprimée, la recréer telle quelle | Create new VM |
| Recréer la VM avec une autre taille ou un availability set | Restore disks + template |
| Revenir à l'état d'hier sur la même VM (corruption) | Replace existing |
| Récupérer quelques fichiers effacés | File Recovery |
| Région primaire indisponible | Cross Region Restore |
| Restaurer dans l'abonnement de test | Cross Subscription Restore |
| Zone indisponible | Cross Zonal Restore |

### Ce qui est possible selon l'option

| Option | VM doit exister | Tier | CRR | Staging requis |
|---|---|---|---|---|
| Create new VM | Non | Snapshot ou vault | Oui | Oui |
| Restore disks | Non | Snapshot ou vault | Oui | Oui |
| Replace existing | **Oui** | Snapshot ou vault | **Non** | Oui |
| File Recovery | Non | Snapshot ou vault | Non (CRR = Create VM ou Restore disks) | Non |

## Pièges d'examen

- **Replace existing** exige que la VM existe et n'est pas possible en Cross Region Restore.
- **CRR** exige un coffre **GRS** avec l'option activée ; il ne restaure que depuis le tier **vault**.
- Le compte de **staging** doit être dans la région du coffre (ou la région secondaire pour CRR).
- **File Recovery** : script valide **12 h**, montage iSCSI en **lecture seule**, port **3260** sortant ; pas pour les VM chiffrées ADE.
- Restore disks ≠ nouvelle VM : on obtient des disques et un template, à déployer soi-même.
- Azure Files Vault-Standard : pas de restauration de fichier isolé, seulement le partage complet.
- Backup Operator restaure mais ne gère pas les stratégies.
- Un job de **Cross Region Restore** ne peut pas être annulé une fois lancé.

## Questions flash

1. Un administrateur a supprimé par erreur trois fichiers sur une VM sauvegardée. Méthode la plus rapide ?
<details><summary>Réponse</summary>

File Recovery : télécharger le script, le lancer pour monter le point de restauration, copier les fichiers, puis Unmount Disks.
</details>

2. Quelles conditions pour utiliser Replace existing ?
<details><summary>Réponse</summary>

La VM doit exister, avoir des disques managés et ne pas être généralisée ; restauration dans l'abonnement de la VM.
</details>

3. La région primaire est indisponible. Que faut-il avoir configuré pour restaurer la VM dans la région appairée ?
<details><summary>Réponse</summary>

Un coffre GRS avec Cross Region Restore activé, et un compte de staging dans la région secondaire.
</details>

4. Pourquoi choisir Restore disks plutôt que Create new VM ?
<details><summary>Réponse</summary>

Pour personnaliser la VM (taille, availability set, extensions, réseau) via le template, ou attacher les disques à une autre VM.
</details>

5. Combien de temps le script de File Recovery reste-t-il valide ?
<details><summary>Réponse</summary>

12 heures.
</details>

6. Quels ports sortants sont nécessaires pour File Recovery ?
<details><summary>Réponse</summary>

443 et 3260 (iSCSI).
</details>

7. Peut-on restaurer un seul fichier depuis un point Vault-Standard d'Azure Files ?
<details><summary>Réponse</summary>

Non : le tier vault ne permet que la restauration du partage complet ; la restauration de fichiers passe par les snapshots.
</details>

8. Quels rôles pour qu'un opérateur restaure une VM dans un nouveau groupe de ressources ?
<details><summary>Réponse</summary>

Backup Operator sur le coffre, Contributor sur le groupe cible, Virtual Machine Contributor sur la VM source, Storage Account Contributor sur le compte de staging.
</details>

9. Une restauration Create new VM échoue à la création de la VM. Les données sont-elles perdues ?
<details><summary>Réponse</summary>

Non : les disques sont quand même restaurés et peuvent servir à créer la VM.
</details>

10. Avec quelle option restaurer une VM dans une autre zone de disponibilité ?
<details><summary>Réponse</summary>

Cross Zonal Restore (VM managée, tier vault, coffre ZRS ou avec CRR).
</details>

## Sources

- https://learn.microsoft.com/en-us/azure/backup/backup-azure-arm-restore-vms — options de restauration, compte de staging (région, ZRS accepté, Premium), Replace existing, CRR (Create VM / Restore disks, pas de managed identities, jobs non annulables, RPO 36 h), CSR, CZR, rôles
- https://learn.microsoft.com/en-us/azure/backup/backup-support-matrix-iaas — options de restauration par scénario, Ultra Disk et Premium SSD v2 en CRR
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-restore-files-from-vm — File Recovery : script, 12 h, iSCSI, ports, limites
- https://learn.microsoft.com/en-us/azure/backup/backup-create-recovery-services-vault — Cross Region Restore, délais, RPO secondaire
- https://learn.microsoft.com/en-us/azure/backup/restore-afs — restauration Azure Files, conflits, fichiers et partages
- https://learn.microsoft.com/en-us/azure/backup/azure-file-share-support-matrix — limites de restauration Azure Files
- https://learn.microsoft.com/en-us/azure/backup/backup-rbac-rs-vault — rôles requis pour la restauration
- https://learn.microsoft.com/en-us/cli/azure/backup/restore — `restore-disks`, `--use-secondary-region`, `--target-zone`, `mount-rp`, restaurations Azure Files
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-restore-windows-server — restauration MARS (Recover Data)
