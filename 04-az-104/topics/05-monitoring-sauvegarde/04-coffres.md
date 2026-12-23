# Coffres de sauvegarde et stratégies : Recovery Services vault et Backup vault — AZ-104

> Fiche détaillée du sujet « Coffres » de la mind map de [05 — Monitoring et sauvegarde](../05-monitoring-sauvegarde.md). Domaine officiel : **Monitor and maintain Azure resources (10–15 %)**, sous-partie *Implement backup and recovery* : « Create a Recovery Services vault », « Create an Azure Backup vault », « Create and configure a backup policy », « Perform backup and restore operations by using Azure Backup ».

## L'essentiel en 5 lignes

- **Principe :** **Recovery Services vault** pour les charges historiques (VM, SQL/HANA, Files, MARS, ASR) ; **Backup vault** pour les récentes (disques, blobs, PostgreSQL, AKS).
- Le coffre de sauvegarde vit **dans la région des données** ; sa redondance (**GRS** par défaut, LRS, ZRS) se fige dès la première sauvegarde.
- La stratégie fixe fréquence et rétention : **Standard** = une sauvegarde par jour ; **Enhanced** = jusqu'à toutes les 4 h, snapshots jusqu'à 30 jours.
- **Enhanced obligatoire** pour Premium SSD v2 et Ultra Disk ; Trusted Launch : Enhanced, ou Standard uniquement via CLI, PowerShell ou API récents.
- **Soft delete** imposé, non désactivable (14 jours gratuits, jusqu'à 180), sur les données vaultées et les snapshots (VM, disques) ; absent des operational backups de blobs et d'Azure Files ; **immutable vault** et **MUA** bloquent les suppressions malveillantes.

## Recovery Services vault

### Ce qu'il protège

| Charge | Agent / mécanisme |
|---|---|
| **Azure VM** (Windows, Linux) | Extension de sauvegarde installée automatiquement ; snapshot puis transfert au coffre |
| **SQL Server dans une VM Azure** | Extension de charge de travail, sauvegardes full, différentielles, journaux |
| **SAP HANA dans une VM Azure** | Extension et script de pré-enregistrement |
| **Azure Files** | Snapshots du partage (tier snapshot) et/ou vaulted backup |
| **Fichiers, dossiers, system state on-premises** | **MARS agent** (Microsoft Azure Recovery Services) |
| **Serveurs et applications on-premises** | **MABS** (Azure Backup Server) ou **DPM** |
| **Réplication de VM (DR)** | **Azure Site Recovery** (voir [Site Recovery](06-site-recovery.md)) |

### Créer le coffre

```bash
az backup vault create -g rg-bkp -n rsv-prod --location westeurope

# Redondance : à régler AVANT de protéger le premier élément
az backup vault backup-properties set -g rg-bkp -n rsv-prod \
  --backup-storage-redundancy LocallyRedundant

# Ou GRS + Cross Region Restore
az backup vault backup-properties set -g rg-bkp -n rsv-prod \
  --backup-storage-redundancy GeoRedundant --cross-region-restore-flag True
```

```powershell
$v = New-AzRecoveryServicesVault -Name rsv-prod -ResourceGroupName rg-bkp -Location westeurope
Set-AzRecoveryServicesBackupProperty -Vault $v -BackupStorageRedundancy LocallyRedundant
```

```bicep
resource rsv 'Microsoft.RecoveryServices/vaults@2023-04-01' = {
  name: 'rsv-prod'
  location: location
  sku: { name: 'RS0', tier: 'Standard' }
  properties: { publicNetworkAccess: 'Enabled' }
}

resource storageCfg 'Microsoft.RecoveryServices/vaults/backupstorageconfig@2023-04-01' = {
  parent: rsv
  name: 'vaultstorageconfig'
  properties: { storageModelType: 'LocallyRedundant' }
}
```

### Limites et règles du RSV

| Règle | Valeur |
|---|---|
| Coffres par région et par abonnement | 500 |
| VM Azure par coffre | 1 000 |
| Sources de données recommandées par coffre | 2 000 |
| Stratégies par coffre | 200 |
| Serveurs MARS par coffre | 50 |
| Serveurs MABS / DPM par coffre | 50 |
| Points de restauration par instance protégée | 9 999 |
| Région | Celle de la ressource protégée (sauvegarde) |
| Déplacer les données vers un autre coffre | Impossible |
| Déplacer le coffre vers un autre abonnement / groupe | Possible |

### MARS agent en bref

- Sauvegarde **fichiers, dossiers et system state** de machines **Windows** (on-premises ou VM Azure) ; jusqu'à **3 sauvegardes par jour**.
- Dans l'assistant : *Where is your workload running?* → **On-premises** (même pour une VM Azure), *What do you want to back up?* → Files and folders / System State.
- Télécharger l'agent et les **vault credentials**, installer en administrateur local ; dossier de cache d'au moins **5 %** des données.
- **Passphrase** de chiffrement : 16 caractères minimum, à conserver (par exemple dans Key Vault) ; Microsoft ne peut pas la récupérer.
- Sortie réseau HTTPS 443 vers les service tags **AzureBackup**, **Storage**, **AzureActiveDirectory**.

## Backup vault

### Ce qu'il protège

| Charge | Points clés |
|---|---|
| **Azure Disks** (managed disks) | Snapshots incrémentiels dans un groupe de ressources de snapshots ; sans agent ; indépendant de la VM |
| **Azure Blobs** | **Operational backup** (local au compte, restauration à un instant donné) et **vaulted backup** (copie dans le coffre) |
| **Azure Database for PostgreSQL** (flexible server) | Sauvegarde longue durée |
| **AKS** (Azure Kubernetes Service) | Extension de sauvegarde dans le cluster |
| Autres | Azure Data Lake Storage ; MySQL flexible et Cosmos DB en préversion |

### Créer le coffre

```bash
# Extension dataprotection (installée automatiquement au premier appel)
az dataprotection backup-vault create -g rg-bkp -v bv-prod \
  --location westeurope --type SystemAssigned \
  --storage-setting "[{type:'LocallyRedundant',datastore-type:'VaultStore'}]"
```

- Le Backup vault agit avec sa **managed identity**, à laquelle on donne des rôles sur les ressources protégées. Pour Azure Disks : **Disk Backup Reader** sur le disque source et **Disk Snapshot Contributor** sur le groupe de ressources des snapshots (le portail propose *Add missing roles*).
- Azure Disks : coffre et disque dans la **même région** ; groupe de snapshots dans l'abonnement du disque, différent du groupe du disque, non modifiable ensuite ; sauvegarde **opérationnelle** seulement (snapshots incrémentiels, la redondance du coffre ne s'y applique pas).
- Il n'envoie ses données de diagnostic qu'en mode **resource-specific** (voir [Rapports et alertes backup](07-rapports-alertes-backup.md)).
- Son abonnement ne peut pas être déplacé vers un autre tenant.

## Redondance, Cross Region Restore, Cross Subscription Restore

| Option | Effet | Remarques |
|---|---|---|
| **GRS** (défaut) | Copie dans la région appairée | Base du **Cross Region Restore** |
| **LRS** | 3 copies dans un datacenter | Moins cher, pas de protection régionale |
| **ZRS** | Copies sur 3 zones | Résilience zonale, restauration inter-zones |
| **Cross Region Restore (CRR)** | Restaurer depuis la région secondaire | Coffre **GRS** uniquement ; coût en plus ; une fois activé et la protection démarrée, on ne revient pas en arrière ; jusqu'à **48 h** pour voir les éléments côté secondaire ; RPO secondaire jusqu'à **36 h** |
| **Cross Subscription Restore (CSR)** | Restaurer dans un autre abonnement du même tenant | Activé par défaut sur le RSV ; peut être désactivé, ou désactivé définitivement |

- Changer la redondance après la première sauvegarde est **impossible** : créer un nouveau coffre, arrêter la protection dans l'ancien, reprotéger.
- Lien avec la redondance du stockage classique : [Compte de stockage](../02-stockage/02-compte.md).

## Stratégies de sauvegarde (backup policy)

### VM Azure : Standard vs Enhanced

| Élément | Standard | Enhanced |
|---|---|---|
| Fréquence | 1 par jour (ou hebdomadaire) | **Hourly** (toutes les 4, 6, 8, 12 ou 24 h), daily, weekly |
| Instant restore (snapshots locaux) | 1 à 5 jours, **2 par défaut** ; 5 fixes en hebdomadaire | 1 à **30 jours**, **7 par défaut** |
| Première sauvegarde | Incrémentielle : les snapshots instant restore (blob snapshots) ne stockent que les pages modifiées, donc pas de point complet si le disque d'origine est perdu | Complète : le premier snapshot (snapshot de disque managé) copie tout le disque, les suivants sont incrémentiels ; d'où un coût de snapshot plus élevé |
| Premium SSD v2, Ultra Disk | **Non** | **Oui** (obligatoire) |
| Trusted Launch | Seulement via CLI ≥ 2.73, PowerShell Az ≥ 14 ou API REST ≥ 2025-01-01 (pas le portail) | **Oui** (portail compris) |
| Snapshots ZRS, crash-consistent multidisque | Non | Oui |
| Retour en arrière | Migration Standard → Enhanced possible (préversion) | **Impossible** de repasser une VM d'Enhanced à Standard |

- Rétention par défaut proposée en Enhanced : 180 jours (daily), 12 semaines, 60 mois, 10 ans. La stratégie intégrée **DefaultPolicy** (Standard) : une sauvegarde par jour, gardée 30 jours.
- En Enhanced, le maximum de snapshots instant restore baisse quand la fréquence monte : **17 jours** à 4 h, **22 jours** à 6 h, **30 jours** à 12 h.
- En Enhanced horaire, la **dernière** sauvegarde du jour est transférée vers le coffre ; les autres restent des snapshots.
- L'instant restore ne se désactive pas (minimum 1 jour).
- Types de point de restauration affichés : *Snapshot*, puis *Snapshot and Vault* une fois transférés.
- Azure Advisor signale les VM **non protégées**.

### Azure Files

| Tier | Contenu | Limites retenues |
|---|---|---|
| **Snapshot** | Snapshots du partage **dans le compte de stockage** (le coffre ne garde que leur référence) ; ne protège pas contre la perte du compte | Jusqu'à 200 snapshots par partage ; 24 planifiés et 10 à la demande par jour |
| **Vault-Standard** (vaulted) | Snapshot puis transfert incrémental **dans le coffre** ; protège contre la perte du compte et le ransomware, CRR possible | Seul le dernier snapshot du jour part au coffre ; restauration du partage complet (pas de fichier isolé) ; partage jusqu'à 10 To et 10 millions de fichiers |

- Rétention du tier snapshot : daily 200 jours, weekly 200 semaines, monthly 120 mois, yearly 10 ans. Tier vaulted : rétention jusqu'à 99 ans, snapshots locaux 30 jours maximum.
- Coffre : un **Recovery Services vault** de la **même région** que le compte de stockage, compte enregistré dans le coffre.
- Azure Backup active le **soft delete des partages** (14 jours) et pose un **verrou (lease)** sur les snapshots qu'il gère.
- Le compte de stockage doit autoriser l'accès par clé (*Allow storage account key access*).

```bash
# Voir puis réutiliser la stratégie par défaut
az backup policy list -g rg-bkp -v rsv-prod -o table
az backup policy show -g rg-bkp -v rsv-prod -n DefaultPolicy > pol.json
# (modifier pol.json : nom, horaire, rétention)
az backup policy create -g rg-bkp -v rsv-prod -n pol-vm-daily-30 \
  --policy pol.json --backup-management-type AzureIaasVM

# Stratégies Enhanced existantes
az backup policy list -g rg-bkp -v rsv-prod --policy-sub-type Enhanced --workload-type VM

# Protéger une VM et lancer une sauvegarde à la demande (date jj-mm-aaaa)
az backup protection enable-for-vm -g rg-bkp -v rsv-prod --vm $VMID --policy-name pol-vm-daily-30
az backup protection backup-now -g rg-bkp -v rsv-prod \
  -c vm-web01 -i vm-web01 --backup-management-type AzureIaasVM --retain-until 31-01-2027

# Protéger un partage Azure Files
az backup protection enable-for-azurefileshare -g rg-bkp -v rsv-prod \
  --storage-account stfiles01 --azure-file-share partage1 --policy-name pol-files
```

```powershell
$v   = Get-AzRecoveryServicesVault -ResourceGroupName rg-bkp -Name rsv-prod
$pol = Get-AzRecoveryServicesBackupProtectionPolicy -Name DefaultPolicy -VaultId $v.ID
Enable-AzRecoveryServicesBackupProtection -Policy $pol -Name vm-web01 `
  -ResourceGroupName rg-app -VaultId $v.ID
```

## Soft delete : 14 à 180 jours

- **Toujours actif** sur RSV et Backup vault dans les régions publiques (« secure by default ») ; on ne peut plus le désactiver.
- Données d'une sauvegarde supprimée conservées **14 jours sans frais**, durée réglable de **14 à 180 jours** (facturée au-delà de 14).
- Pendant la rétention : **Undelete** puis reprise de la protection.
- **Vault soft delete** : un coffre qui ne contient plus que des éléments soft-deleted peut lui-même être soft-deleted, puis récupéré ; on peut recréer un coffre du même nom dans le même groupe.
- Ne s'applique **pas** aux operational backups des blobs ni au tier snapshot d'Azure Files (qui ont leurs propres mécanismes).
- Réduire la rétention d'une stratégie : les points de restauration expirés sont aussi soft-deleted (sauf points de journaux SQL/HANA).

```bash
az backup vault backup-properties set -g rg-bkp -n rsv-prod --soft-delete-duration 30
```

## Immutable vault et MUA

### Immutable vault

| État | Signification | Réversible ? |
|---|---|---|
| **Disabled** (CLI `Disabled`) | Pas d'immutabilité | — |
| **Enabled** (CLI `Unlocked`) | Opérations destructrices bloquées | Oui |
| **Enabled and locked** (CLI `Locked`) | WORM : opérations bloquées définitivement | **Non** |

- Opérations bloquées : **stop protection with delete data**, réduction de la rétention, passage à une stratégie de rétention plus courte.
- Disponible sur **RSV et Backup vault** ; ne couvre pas les operational backups (blobs, files snapshot, disques).

```bash
az dataprotection backup-vault update -g rg-bkp -v bv-prod --immutability-state Unlocked
```

### Multi-User Authorization (MUA)

- Une **Resource Guard** (idéalement dans un autre abonnement ou tenant, gérée par une équipe sécurité) protège les **opérations critiques** du coffre : désactiver des fonctions de sécurité, réduire la rétention, arrêter la protection avec suppression des données.
- L'opérateur de sauvegarde doit obtenir un accès temporaire (souvent via **PIM**) sur la Resource Guard pour effectuer l'opération.
- Paramètre `--tenant-id` des commandes `az backup` : utilisé quand la Resource Guard est dans un autre tenant.

### Autres protections

- **CMK** (clé gérée par le client) : à définir **avant** de protéger le premier élément ; irréversible.
- **Private endpoints** pour le coffre.
- Supprimer un RSV : arrêter toutes les sauvegardes et purger les éléments soft-deleted, désinscrire serveurs et comptes de stockage, désactiver la réplication ASR, supprimer les private endpoints.

## Rôles RBAC de sauvegarde

| Rôle | Peut | Ne peut pas |
|---|---|---|
| **Backup Contributor** | Tout gérer : coffre, stratégies, activer et arrêter la protection | Supprimer le coffre, donner des accès |
| **Backup Operator** | Activer la sauvegarde, sauvegarde à la demande, restaurer, enregistrer un serveur | Supprimer des sauvegardes, gérer les stratégies |
| **Backup Reader** | Consulter | Modifier |

| Scénario | Rôles requis |
|---|---|
| Activer la sauvegarde d'une VM | Backup Operator sur le groupe du coffre + Virtual Machine Contributor sur la VM |
| Activer la sauvegarde d'Azure Files | Backup Contributor + Storage Account Contributor |
| Supprimer un serveur on-premises inscrit | Backup Contributor |

Rôles intégrés et portée : [Azure RBAC](../01-identites-gouvernance/02-azure-rbac.md). Restauration : [Restauration](05-restauration.md).

## Tableaux de comparaison / de décision

### Quel coffre ?

| Charge | Coffre |
|---|---|
| VM Azure, SQL ou SAP HANA dans une VM | Recovery Services vault |
| Azure Files | Recovery Services vault |
| Fichiers on-premises (MARS), MABS, DPM | Recovery Services vault |
| Réplication de VM (Site Recovery) | Recovery Services vault |
| Managed disks seuls | Backup vault |
| Blobs | Backup vault |
| PostgreSQL flexible, AKS | Backup vault |

### Standard ou Enhanced ?

| Besoin | Stratégie |
|---|---|
| Une sauvegarde par jour, coût minimal | Standard |
| RPO de quelques heures | Enhanced (hourly) |
| VM Premium SSD v2 ou Ultra Disk | Enhanced (obligatoire) |
| VM Trusted Launch depuis le portail | Enhanced (Standard possible seulement en CLI, PowerShell ou API récents) |
| Snapshots locaux plus de 5 jours | Enhanced (jusqu'à 30) |

### Quelle redondance ?

| Besoin | Choix |
|---|---|
| Restaurer dans la région appairée en cas de sinistre régional | GRS + Cross Region Restore |
| Coût minimal, données non critiques | LRS |
| Résilience zonale dans la région, résidence des données | ZRS |

## Pièges d'examen

- Une VM se sauvegarde dans un coffre **de la même région** ; pour la DR inter-régions on utilise **Site Recovery** (coffre dans une **autre** région).
- La redondance du coffre (GRS/LRS/ZRS) se fixe **avant** la première sauvegarde.
- **Cross Region Restore** exige un coffre **GRS** et ne se désactive plus une fois la protection démarrée.
- **Backup vault** ≠ **Recovery Services vault** : les VM et Azure Files vont dans un RSV ; disques et blobs dans un Backup vault.
- Le soft delete est **toujours actif** : 14 jours gratuits, 14 à 180 jours configurables.
- **Enhanced** est obligatoire pour Premium SSD v2 et Ultra Disk, et on ne revient pas à Standard. Une VM **Trusted Launch** se protège en Enhanced ; en Standard seulement via CLI, PowerShell ou API récents.
- Un coffre **immutable locked** ne peut plus être déverrouillé.
- **Backup Operator** ne peut pas modifier les stratégies ni supprimer des données de sauvegarde.
- MARS : choisir *On-premises* même pour une VM Azure ; la passphrase perdue = sauvegardes illisibles.

## Questions flash

1. Quel coffre créer pour sauvegarder des VM Azure et des partages Azure Files ?
<details><summary>Réponse</summary>

Un Recovery Services vault, dans la même région que les ressources.
</details>

2. Quel coffre pour protéger des managed disks indépendamment de leur VM et des blobs ?
<details><summary>Réponse</summary>

Un Backup vault.
</details>

3. Vous avez déjà sauvegardé 10 VM dans un coffre GRS et voulez passer en LRS. Que faire ?
<details><summary>Réponse</summary>

Impossible sur ce coffre : créer un nouveau coffre LRS, y reprotéger les VM et arrêter la protection dans l'ancien.
</details>

4. Quelle est la durée de soft delete par défaut et la plage configurable ?
<details><summary>Réponse</summary>

14 jours par défaut (gratuits), configurable de 14 à 180 jours.
</details>

5. Une VM utilise des disques Premium SSD v2. Quelle stratégie ?
<details><summary>Réponse</summary>

Une stratégie Enhanced.
</details>

6. Combien de jours de snapshots instant restore par défaut en Standard et en Enhanced ?
<details><summary>Réponse</summary>

2 jours en Standard (1 à 5), 7 jours en Enhanced (1 à 30).
</details>

7. Quel rôle donner à un opérateur qui lance des sauvegardes et des restaurations sans pouvoir modifier les stratégies ?
<details><summary>Réponse</summary>

Backup Operator.
</details>

8. Comment empêcher qu'un administrateur compromis réduise la rétention ou supprime les données de sauvegarde ?
<details><summary>Réponse</summary>

Immutable vault (éventuellement verrouillé) et Multi-User Authorization avec une Resource Guard gérée par une autre équipe.
</details>

9. Quel prérequis pour restaurer depuis la région appairée ?
<details><summary>Réponse</summary>

Un coffre GRS avec Cross Region Restore activé.
</details>

10. Combien de VM Azure au maximum dans un Recovery Services vault ?
<details><summary>Réponse</summary>

1 000.
</details>

## Sources

- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences « Implement backup and recovery »
- https://learn.microsoft.com/en-us/azure/backup/backup-overview — charges prises en charge, types de coffres
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-recovery-services-vault-overview — Recovery Services vault, redondance
- https://learn.microsoft.com/en-us/azure/backup/backup-vault-overview — Backup vault et charges protégées
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-backup-faq — tableau RSV vs Backup vault, limites (500 coffres, 1 000 VM, 9 999 points)
- https://learn.microsoft.com/en-us/azure/backup/backup-create-recovery-services-vault — création, redondance avant protection, CRR, CSR
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-vms-enhanced-policy — Enhanced policy, fréquences, instant restore 1 à 30 jours (17 j à 4 h, 22 j à 6 h), Trusted Launch en Standard via CLI 2.73+, PowerShell Az 14+, REST 2025-01-01+
- https://learn.microsoft.com/en-us/azure/backup/backup-support-matrix-iaas — Trusted Launch via Enhanced et Standard, Premium SSD v2 et Ultra Disk via Enhanced
- https://learn.microsoft.com/en-us/azure/backup/backup-managed-disks — rôles Disk Backup Reader et Disk Snapshot Contributor, groupe de snapshots
- https://learn.microsoft.com/en-us/azure/backup/backup-vault-overview — Backup vault, managed identity, charges protégées
- https://learn.microsoft.com/en-us/azure/backup/backup-instant-restore-capability — instant restore Standard 1 à 5 jours, défaut 2
- https://learn.microsoft.com/en-us/azure/backup/azure-file-share-support-matrix — Azure Files : tiers, limites, rétention
- https://learn.microsoft.com/en-us/azure/backup/secure-by-default — soft delete toujours actif, 14 à 180 jours
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-immutable-vault-concept — états de l'immutable vault, opérations bloquées
- https://learn.microsoft.com/en-us/azure/backup/multi-user-authorization-concept — MUA et Resource Guard
- https://learn.microsoft.com/en-us/azure/backup/backup-rbac-rs-vault — rôles Backup Contributor / Operator / Reader et scénarios
- https://learn.microsoft.com/en-us/azure/backup/backup-windows-with-mars-agent — MARS agent, passphrase, cache
- https://learn.microsoft.com/en-us/cli/azure/backup/vault/backup-properties — paramètres de redondance, CRR, soft delete
- https://learn.microsoft.com/en-us/cli/azure/dataprotection/backup-vault — création du Backup vault, immutability
