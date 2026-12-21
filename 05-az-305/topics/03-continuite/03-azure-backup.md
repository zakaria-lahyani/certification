# Azure Backup : coffres, politiques et cyber-résilience — AZ-305

> Fiche détaillée du sujet « Azure Backup » de la mind map de [03 — Continuité d'activité](../03-continuite.md). Domaine officiel : **Design business continuity solutions (15–20 %)**, compétences « Recommend a backup and recovery solution for compute » et « Recommend a recovery solution for Azure and hybrid workloads that meets recovery objectives ».

## L'essentiel en 5 lignes

- Deux coffres : le **Recovery Services vault** (VMs Azure, SQL ou SAP HANA dans une VM, Azure Files, MARS, MABS/DPM, et ASR) et le **Backup vault** (Disks, Blobs, ADLS, PostgreSQL, AKS, Cosmos DB). Le type de coffre se déduit de la charge à protéger.
- Politique de VM **Standard** : 1 sauvegarde par jour. **Enhanced** : sauvegardes **toutes les 4, 6, 8, 12 ou 24 h**, instant restore de 1 à 30 jours, snapshots ZRS. Enhanced est obligatoire pour Trusted Launch (hors CLI ou API récentes), Premium SSD v2 et Ultra, et on ne peut pas revenir de Enhanced à Standard.
- **Cyber-résilience** : soft delete **toujours actif** (14 jours gratuits, jusqu'à 180), **immutable vault** (Enabled puis *locked*, irréversible) et **multi-user authorization** via un **Resource Guard** détenu par une autre équipe, idéalement dans un autre abonnement ou tenant.
- **Cross Region Restore (CRR)** : restaurer dans la **région appairée** à tout moment depuis un coffre GRS, sans attendre une déclaration de panne. Pris en charge pour les VMs (disques managés), SQL et SAP HANA dans une VM, Azure Files et PostgreSQL, pas pour MABS/DPM.
- Hybride : **MARS** (fichiers, dossiers, état système Windows, 3 sauvegardes par jour) ; **MABS / DPM** pour les applications on-premises (SQL toutes les 15 min). Azure Backup sert à la **restauration dans le temps** ; pour une reprise régionale rapide, il faut ASR.

## Recovery Services vault

### Charges protégées et limites

| Charge | Fréquence maximale | Remarques de conception |
|---|---|---|
| VM Azure (politique Standard) | 1 par jour | Snapshot + transfert vers le coffre |
| VM Azure (politique Enhanced) | Toutes les 4 h (RPO 4 h) | Voir section dédiée |
| SQL Server dans une VM | Logs toutes les 15 min | Restauration à la seconde (streaming) |
| SAP HANA dans une VM | Logs toutes les 15 min | Certifié Backint |
| Azure Files | Selon la politique (snapshots) | Snapshot tier ou vault-standard tier |
| MARS (Windows on-premises ou VM) | 3 par jour | Fichiers, dossiers, état système ; pas d'application |
| MABS / DPM | 2 par jour vers Azure (en local : SQL toutes les 15 min, autres charges toutes les heures) | Applications : SQL, Exchange, SharePoint, Hyper-V, VMware |

Limites utiles : **500 coffres** (Recovery Services ou Backup) par abonnement, **2 000 sources de données** par coffre, **1 000 VMs Azure** par coffre (250 enregistrements de VM par jour au plus), **50 serveurs MABS** par coffre, **100 VMs** par politique, **9 999 points de récupération** par instance protégée, et aucune limite de durée d'expiration d'un point.

### Redondance du stockage du coffre

- **GRS par défaut** pour un Recovery Services vault ; options LRS, ZRS, GRS.
- La redondance **ne se modifie qu'avant** la première sauvegarde stockée. Ensuite, il faut un nouveau coffre.
- Le niveau **Archive** n'est pas pris en charge sur un coffre ZRS.
- La sauvegarde d'une VM **vers une autre région** n'est pas prise en charge : le coffre est dans la région de la VM, et la protection géographique passe par GRS + CRR.

### Cohérence des sauvegardes de VM

| Système | Cohérence obtenue | Mécanisme |
|---|---|---|
| Windows | Application-consistent | VSS |
| Linux | File-system consistent par défaut | App-consistent avec scripts pre/post |
| Plusieurs VMs | Pas de cohérence entre VMs | Azure Backup ne coordonne pas plusieurs VMs |
| MARS | Pas d'app-consistent | Fichiers et dossiers |

### Standard ou Enhanced

| Critère | Standard | Enhanced |
|---|---|---|
| Fréquence | 1 par jour (ou hebdomadaire) | Toutes les 4, 6, 8, 12 ou 24 h |
| Instant restore (snapshots locaux) | 1 à 5 jours, 2 par défaut (5 fixes en hebdomadaire) | 1 à 30 jours, 7 par défaut |
| Redondance des snapshots | Locale | ZRS (survit à une panne de zone) |
| Trusted Launch | Uniquement via CLI ≥ 2.73, PowerShell Az ≥ 14.0 ou REST 2025-01-01 | Oui |
| Premium SSD v2, Ultra Disk | Non | Oui |
| Multi-disques crash-consistent | Non | Oui |
| Exclusion des disques partagés | Non | Oui |
| Changement de type | Migration vers Enhanced possible | Impossible de revenir en Standard |

## Backup vault

### Charges protégées

| Charge | Type de sauvegarde | Points clés |
|---|---|---|
| Azure Disks | Snapshots incrémentaux, **operational tier uniquement** | Pas de copie dans le coffre, la redondance du coffre ne s'applique pas |
| Blobs | Operational (dans le compte) et **vaulted** (copie dans le coffre) | Voir [05 — Non structuré](05-non-structure.md) |
| ADLS Gen2 | Vaulted | Jusqu'à 10 ans |
| Azure Database for PostgreSQL | LTR jusqu'à 10 ans | CRR pris en charge (facturé au tarif RA-GRS) |
| AKS | Vaulted ou operational | Sauvegarde des clusters et volumes persistants |
| Cosmos DB | Vaulted (selon disponibilité) | Complète le continuous backup natif |

Le Backup vault accède aux ressources via son **identité managée**. Il faut lui attribuer les rôles adéquats sur les ressources sources (par exemple **Disk Backup Reader** sur le disque, **Disk Snapshot Contributor** sur le groupe de ressources des snapshots, **Storage Account Backup Contributor** sur le compte pour les blobs). Sans CRR, la copie GRS du Backup vault n'est accessible que si Microsoft déclare une panne régionale. La restauration interlocataires (cross-tenant) est en préversion.

### Azure Disk Backup

- **Agentless**, crash-consistent, snapshots incrémentaux.
- Fréquence : toutes les 1, 2, 4, 6, 8 ou 12 h, ou quotidienne (12 h ou quotidienne pour Premium SSD v2 et Ultra).
- Rétention : **450 snapshots** de politique (500 au maximum, 50 réservés aux sauvegardes à la demande). Une sauvegarde quotidienne donne donc environ 450 jours, une sauvegarde horaire environ 18 jours.
- Pour de l'app-consistent, une restauration de VM complète, de fichiers individuels ou dans une autre région, il faut la **sauvegarde de VM** (Recovery Services vault).
- Cas d'usage : RPO horaire sur un disque de données critique à faible coût.

## Politique Enhanced : sauvegardes toutes les 4 h

### Paramètres

- Fréquences horaires : **4, 6, 8, 12 ou 24 h**, dans une fenêtre de sauvegarde définie. Le RPO minimal est donc **4 h**.
- Instant restore : **1 à 30 jours** (7 par défaut). Avec une fréquence de **4 h**, le maximum est de **17 jours** ; avec **6 h**, de **22 jours**.
- Seule la **dernière sauvegarde de la journée** est transférée dans le coffre : la rétention longue reste quotidienne.
- Rétention par défaut : **180 jours** (quotidienne), **12 semaines**, **60 mois**, **10 ans**.

### Création en PowerShell

```powershell
$vault = Get-AzRecoveryServicesVault -ResourceGroupName "rg-backup" -Name "rsv-prod-weu"

$schPol = Get-AzRecoveryServicesBackupSchedulePolicyObject -WorkloadType AzureVM `
  -BackupManagementType AzureVM -PolicySubType Enhanced -ScheduleRunFrequency Hourly
$schPol.HourlySchedule.Interval = 4          # toutes les 4 h
$schPol.HourlySchedule.WindowDuration = 24   # fenêtre de 24 h

$retPol = Get-AzRecoveryServicesBackupRetentionPolicyObject -WorkloadType AzureVM `
  -BackupManagementType AzureVM -ScheduleRunFrequency Hourly

New-AzRecoveryServicesBackupProtectionPolicy -Name "pol-enhanced-4h" -WorkloadType AzureVM `
  -RetentionPolicy $retPol -SchedulePolicy $schPol -VaultId $vault.ID
```

### Quand la recommander

- RPO inférieur à 24 h sur des VMs sans réplication applicative.
- VMs **Trusted Launch**, disques **Premium SSD v2 / Ultra**, ou besoin de cohérence crash multi-disques.
- Restaurations rapides fréquentes (instant restore jusqu'à 30 jours, résilient aux pannes de zone).
- Attention : les snapshots plus fréquents et plus longs augmentent le coût de stockage des snapshots.

## Immuable et MUA

### Soft delete

- **Imposé** dans toutes les régions publiques : il ne peut être désactivé par aucun client.
- **14 jours gratuits**, extensible de 14 à **180 jours** (rétention supplémentaire facturée).
- S'applique aux coffres et à leurs éléments. Il ne s'applique pas aux sauvegardes **operational** des blobs et d'Azure Files, ni aux points de récupération de **log** SQL et SAP HANA.

### Immutable vault

| État | Effet | Réversible ? |
|---|---|---|
| Disabled | Aucune protection supplémentaire | Oui |
| Enabled | Bloque les opérations qui réduisent la protection | Oui (on peut désactiver) |
| Enabled and locked | Comportement WORM définitif | **Non** |

- Pris en charge sur **les deux types de coffre** et pour toutes les charges.
- Opérations bloquées : arrêt de protection avec suppression des données, réduction de la rétention d'une politique, suppression de points avant expiration.
- Deux modes : immutabilité **fondée sur la politique** (par défaut) ou pour une **durée spécifique**.
- **Ne couvre pas** les sauvegardes operational (blobs, fichiers, disques), qui restent dans le compte source.

### Multi-user authorization (MUA) avec Resource Guard

- Le **Resource Guard** est une ressource Azure détenue par un **autre utilisateur ou une autre équipe** (sécurité), idéalement dans un **autre abonnement ou tenant**.
- L'administrateur de sauvegarde n'a que **Reader** sur le Resource Guard. Pour une opération critique, il doit obtenir un accès temporaire (idéalement via **PIM**, en juste-à-temps).
- Rôles dédiés : **Backup MUA Admin** et **Backup MUA Operator**.
- Opérations protégées **obligatoirement** : désactiver le soft delete, retirer la protection MUA. Opérations **optionnelles** : suppression de la protection, modification de politique (réduction de rétention), désactivation de l'immutabilité, restauration (désactivée par défaut), etc.

### Configuration d'un coffre durci

```bash
# Immutabilité (Unlocked = Enabled réversible ; Locked = irréversible)
az backup vault update --resource-group rg-backup --name rsv-prod-weu \
  --immutability-state Unlocked

# Soft delete étendu à 30 jours
az backup vault update --resource-group rg-backup --name rsv-prod-weu \
  --soft-delete-state AlwaysON --soft-delete-duration 30

# Associer un Resource Guard (MUA) détenu par l'équipe sécurité
az backup vault resource-guard-mapping update --resource-group rg-backup \
  --name rsv-prod-weu --resource-guard-id "/subscriptions/<sub-secu>/resourceGroups/rg-guard/providers/Microsoft.DataProtection/resourceGuards/rg-backup-guard"
```

```bicep
resource rsv 'Microsoft.RecoveryServices/vaults@2024-04-01' = {
  name: 'rsv-prod-weu'
  location: location
  sku: { name: 'RS0', tier: 'Standard' }
  properties: {
    publicNetworkAccess: 'Disabled'
    securitySettings: {
      immutabilitySettings: { state: 'Unlocked' }   // passer à 'Locked' après validation
      softDeleteSettings: {
        softDeleteState: 'AlwaysON'
        softDeleteRetentionPeriodInDays: 30
      }
    }
  }
}
```

### Chaîne de défense contre le ransomware

1. **Soft delete** : rattrape une suppression (14 à 180 jours).
2. **Immutable vault locked** : empêche de réduire la rétention ou de supprimer des points.
3. **MUA** : une seule identité compromise ne suffit plus pour affaiblir la protection.
4. **Private endpoints** et accès réseau désactivé sur le coffre ; chiffrement avec clés gérées par le client si exigé.
5. **CRR** ou copie dans une autre région pour survivre à une panne régionale.

## Cross Region Restore

### Fonctionnement

- Disponible sur un coffre **GRS** (option à activer). Permet de restaurer dans la **région appairée** **à tout moment**, pour un exercice ou une panne, sans attendre que Microsoft déclare une panne.
- Charges : VMs Azure (disques managés), SQL et SAP HANA dans une VM, Azure Files, PostgreSQL (Backup vault), MARS (préversion). **Pas** MABS/DPM.
- Le RPO côté secondaire est supérieur à celui du primaire : la réplication GRS est asynchrone.
- Confidential VMs (préversion, série v6) : CRR seulement vers la région appairée.

```bash
az backup vault backup-properties set --resource-group rg-backup --name rsv-prod-weu \
  --backup-storage-redundancy GeoRedundant --cross-region-restore-flag true
```

### CRR ou ASR ?

| Critère | CRR (Azure Backup) | ASR |
|---|---|---|
| Région cible | Région **appairée** uniquement | N'importe quelle région |
| RPO | Dernier point répliqué (au moins 24 h en Standard, 4 h en Enhanced, plus le décalage GRS) | Minutes |
| RTO | Heures (restauration complète) | Minutes à ~2 h |
| Coût | Faible (supplément de stockage GRS) | Réplication continue + stockage cible |
| Usage | DR économique, exercices de restauration | DR à RTO court |

## Hybride : MARS, MABS et DPM

| Outil | Protège | Cohérence | Destination |
|---|---|---|---|
| Agent MARS | Fichiers, dossiers, état système (Windows uniquement) | Pas app-aware | Recovery Services vault directement |
| MABS (Azure Backup Server) | Applications (SQL, Exchange, SharePoint), VMs Hyper-V et VMware, Linux invités | App-aware | Disque local puis coffre |
| System Center DPM | Mêmes charges que MABS, avec licence System Center | App-aware | Disque local puis coffre |

- MABS sur une VM Azure sert aussi à sauvegarder des charges Azure avec une logique applicative.
- MABS/DPM : sauvegarde locale fréquente (SQL toutes les 15 min) et copie vers Azure 2 fois par jour, sans CRR.
- Pilotage global : alertes Azure Monitor pour tous les coffres, vue multi-coffres dans **Resiliency** (hub de gestion de la résilience), rapports. Voir [Rapports et alertes Backup (AZ-104)](../../../04-az-104/topics/05-monitoring-sauvegarde/07-rapports-alertes-backup.md).

### SQL Server dans une VM : deux modes

| Mode | Principe | RPO | Limites |
|---|---|---|---|
| Streaming (extension AzureBackupWindowsWorkload) | Full, différentiel, log | 15 min, restauration à la seconde | Une politique par base |
| Snapshot | Snapshots de VM (≥ 6 h) + logs (≥ 15 min) | 15 min | Jusqu'à 12 bases, snapshots conservés 7 jours au plus |

## Tableaux de comparaison / de décision

### Quel coffre ?

| Ressource à protéger | Coffre |
|---|---|
| VM Azure, SQL ou SAP HANA dans une VM, Azure Files | Recovery Services vault |
| Serveur on-premises (MARS, MABS, DPM) | Recovery Services vault |
| Réplication ASR | Recovery Services vault |
| Disques managés seuls, blobs, ADLS | Backup vault |
| PostgreSQL (LTR), AKS, Cosmos DB | Backup vault |

### Exigence → fonctionnalité

| Exigence | Fonctionnalité |
|---|---|
| RPO de 4 h sur des VMs | Politique Enhanced |
| Restaurer dans la région appairée sans attendre Microsoft | CRR |
| Empêcher un administrateur de réduire la rétention | Immutable vault (locked) |
| Exiger l'approbation de l'équipe sécurité pour une opération critique | MUA + Resource Guard |
| Récupérer une sauvegarde supprimée il y a 10 jours | Soft delete (actif par défaut) |
| Sauvegarder des fichiers d'un serveur Windows on-premises | MARS |
| Sauvegarder SQL Server on-premises avec cohérence applicative | MABS ou DPM |
| Sauvegarde horaire peu coûteuse d'un disque de données | Azure Disk Backup |

Pour la mise en œuvre détaillée des coffres et des restaurations, voir les prérequis AZ-104 : [Coffres](../../../04-az-104/topics/05-monitoring-sauvegarde/04-coffres.md) et [Restauration](../../../04-az-104/topics/05-monitoring-sauvegarde/05-restauration.md).

## Pièges d'examen

- Mettre des disques ou des blobs dans un Recovery Services vault : ils vont dans un **Backup vault** (Azure Files, lui, va dans un Recovery Services vault).
- Croire qu'Enhanced permet une sauvegarde **toutes les heures** de VM : le minimum est **4 h**. La fréquence de 1 h concerne Azure Disk Backup.
- Vouloir repasser de Enhanced à Standard : impossible.
- Changer la redondance d'un coffre après la première sauvegarde : impossible, il faut un nouveau coffre.
- Penser que l'état **Enabled** de l'immutabilité est définitif : seul **Enabled and locked** l'est.
- Croire que l'immutabilité protège les sauvegardes **operational** (blobs, fichiers, disques) : non.
- Placer le Resource Guard dans le **même** abonnement géré par le même administrateur : cela annule l'intérêt de MUA.
- Proposer CRR vers une région **non appairée** : CRR restaure uniquement dans la région appairée.
- Attendre d'Azure Backup une **cohérence entre plusieurs VMs** : non prise en charge (ASR la fournit via les replication groups).
- Choisir MARS pour une sauvegarde applicative SQL on-premises : MARS n'est pas app-aware, il faut MABS ou DPM.

## Questions flash

1. Quel coffre pour sauvegarder des disques managés avec une fréquence horaire ?
<details><summary>Réponse</summary>

Un Backup vault avec Azure Disk Backup (snapshots incrémentaux, operational tier).
</details>

2. Quelles fréquences propose la politique Enhanced pour une VM Azure ?
<details><summary>Réponse</summary>

Toutes les 4, 6, 8, 12 ou 24 h. Le RPO minimal est donc de 4 h.
</details>

3. Quelle est la durée maximale d'instant restore avec une politique Enhanced toutes les 4 h ?
<details><summary>Réponse</summary>

17 jours (22 jours avec une fréquence de 6 h, 30 jours au maximum pour les autres fréquences).
</details>

4. Peut-on désactiver le soft delete d'un Recovery Services vault ?
<details><summary>Réponse</summary>

Non. Il est imposé dans toutes les régions publiques ; on peut seulement porter sa durée de 14 à 180 jours.
</details>

5. Quelle différence entre un immutable vault Enabled et Enabled and locked ?
<details><summary>Réponse</summary>

Enabled bloque les opérations destructrices mais peut être désactivé ; Enabled and locked est irréversible (WORM).
</details>

6. Qui doit posséder le Resource Guard dans une conception MUA ?
<details><summary>Réponse</summary>

Une autre équipe (par exemple la sécurité), idéalement dans un autre abonnement ou tenant. L'administrateur de sauvegarde n'a que Reader dessus.
</details>

7. Vers quelle région CRR peut-il restaurer, et à quel moment ?
<details><summary>Réponse</summary>

Vers la région appairée du coffre GRS, à tout moment, sans attendre une déclaration de panne.
</details>

8. Quel outil pour sauvegarder des fichiers et l'état système d'un serveur Windows on-premises, sans infrastructure supplémentaire ?
<details><summary>Réponse</summary>

L'agent MARS, directement vers un Recovery Services vault (jusqu'à 3 sauvegardes par jour).
</details>

9. Quelle est la redondance par défaut d'un Recovery Services vault, et quand peut-on la changer ?
<details><summary>Réponse</summary>

GRS. On ne peut la changer qu'avant que des sauvegardes y soient stockées.
</details>

10. Une VM SQL Server doit avoir un RPO de 15 minutes avec restauration à la seconde. Quelle solution ?
<details><summary>Réponse</summary>

La sauvegarde SQL Server dans une VM d'Azure Backup (mode streaming : full, différentiel et logs toutes les 15 min).
</details>

## Sources

- https://learn.microsoft.com/en-us/azure/backup/backup-support-matrix — limites des coffres, fréquences par charge, redondance, CRR, rétention maximale
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-vms-enhanced-policy — fréquences horaires, instant restore, limites 17 et 22 jours, rétention par défaut, irréversibilité
- https://learn.microsoft.com/en-us/azure/backup/backup-instant-restore-capability — durées d'instant restore Standard et Enhanced
- https://learn.microsoft.com/en-us/azure/backup/backup-vault-overview — charges du Backup vault, identité managée, CRR PostgreSQL
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-immutable-vault-concept — états de l'immutabilité, opérations bloquées, exclusion des sauvegardes operational
- https://learn.microsoft.com/en-us/azure/backup/secure-by-default — soft delete imposé, durées 14 à 180 jours
- https://learn.microsoft.com/en-us/azure/backup/multi-user-authorization-concept — Resource Guard, rôles, opérations protégées obligatoires et optionnelles
- https://learn.microsoft.com/en-us/azure/backup/disk-backup-overview — Disk Backup agentless, fréquences, 450 snapshots
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-sql-database — SQL Server dans une VM, sauvegardes de log toutes les 15 min
- https://learn.microsoft.com/en-us/azure/backup/backup-architecture — MARS, MABS, DPM, cohérence Windows et Linux
