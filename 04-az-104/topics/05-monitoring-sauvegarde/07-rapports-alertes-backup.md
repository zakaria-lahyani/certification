# Rapports et alertes de sauvegarde — AZ-104

> Fiche détaillée du sujet « Rapports et alertes backup » de la mind map de [05 — Monitoring et sauvegarde](../05-monitoring-sauvegarde.md). Domaine officiel : **Monitor and maintain Azure resources (10–15 %)**, sous-partie *Implement backup and recovery* : « Configure and interpret reports and alerts for backups ».

## L'essentiel en 5 lignes

- **Principe :** les alertes de sauvegarde naissent seules ; à vous de les **router** (processing rule + action group) et d'alimenter le workspace des rapports.
- **Resiliency** (ex Backup center, puis Business Continuity Center) est la vue unique : éléments protégés, jobs, alertes, rapports, gouvernance.
- Alertes intégrées : **sécurité Sev0** (toujours actives) et **échec de job Sev1** (actives par défaut) ; les alertes classiques sont **dépréciées depuis le 31/03/2026**.
- Ces alertes n'ont **pas de règle** : pour recevoir un email, une **alert processing rule** *Apply action groups* y attache un action group.
- **Backup Reports** : diagnostic setting de chaque coffre vers Log Analytics en mode **resource-specific** ; premières données sous 24 h, jour en cours exclu.

## Resiliency : la vue unifiée (ex Business Continuity Center)

### Ce que l'on y trouve

| Zone | Contenu |
|---|---|
| **Protectable / protected resources** | Ressources protégées ou non par Azure Backup et Site Recovery, filtrables par abonnement, région, type |
| **Jobs** | Sauvegardes, restaurations, réplications : état, durée, erreurs |
| **Alerts** | Alertes Azure Monitor des coffres et des éléments protégés |
| **Metrics** | Métriques de santé des sauvegardes et restaurations |
| **Reports** | Backup Reports basés sur Log Analytics |
| **Governance** | Affectation d'**Azure Policy** (sauvegarde automatique, diagnostic settings) |
| **Security / Cyber recovery** | Niveau de sécurité des coffres : immutabilité, soft delete, MUA, private endpoints, CMK, détection de menaces |
| **Vaults** | Création et gestion des coffres (recherche *Resiliency* dans le portail, puis **+ Vault**) |

- Vue à l'échelle : plusieurs abonnements, régions, tenants (via Lighthouse), pour Azure Backup **et** Site Recovery.
- Pour la gouvernance par stratégie, voir [Gouvernance](../01-identites-gouvernance/03-gouvernance.md).

### Surveiller les jobs

- Coffre > **Backup jobs** (ou Resiliency > **Jobs**) : filtrer par statut (*In progress*, *Completed*, *Failed*, *Completed with warnings*), opération, type d'élément.
- Le détail d'un job échoué donne le **code d'erreur** et l'action recommandée.

```bash
az backup job list -g rg-bkp -v rsv-prod --status Failed -o table
az backup job show -g rg-bkp -v rsv-prod -n <job-id>
```

```powershell
$v = Get-AzRecoveryServicesVault -ResourceGroupName rg-bkp -Name rsv-prod
Get-AzRecoveryServicesBackupJob -VaultId $v.ID -Status Failed -From (Get-Date).AddDays(-7).ToUniversalTime()
```

## Alertes Azure Monitor pour la sauvegarde

### Alertes intégrées (built-in)

| Catégorie | Sévérité | Activation | Exemples de déclencheurs |
|---|---|---|---|
| **Security alerts** | **Sev0** | Toujours générées, **non désactivables** | Delete Backup Data, Upcoming Purge, Purge Complete, Soft Delete Disabled, Modify Policy / Protection with Shorter Retention, MUA Disabled, désactivation des fonctions de sécurité hybrides |
| **Job failure alerts** | **Sev1** | **Activées par défaut**, désactivables | Backup Failure, Restore Failure, Unsupported backup type, Workload extension unhealthy |

- Visibles dans **Monitor > Alerts**, dans le coffre et dans Resiliency.
- Les **alertes classiques** (anciennes, propres au coffre) sont dépréciées depuis le **31 mars 2026** ; l'option `--classic-alerts` des commandes ne sert plus qu'à la transition.

```bash
# RSV : garder les alertes d'échec de job dans Azure Monitor, couper les classiques
az backup vault backup-properties set -g rg-bkp -n rsv-prod \
  --job-failure-alerts Enable --classic-alerts Disable

# Backup vault : même réglage
az dataprotection backup-vault update -g rg-bkp -v bv-prod \
  --azure-monitor-alerts-for-job-failures Enabled
```

### Recevoir les notifications

Les alertes intégrées n'ont pas d'*alert rule* : on attache les destinataires avec une **alert processing rule**.

1. Créer un **action group** (email, SMS, ITSM, Logic App…).
2. Créer une **alert processing rule** de type **Apply action group** :
   - portée : abonnement, groupe de ressources ou coffre ;
   - filtres : type de ressource du coffre (`Microsoft.RecoveryServices/vaults`), sévérité Sev0/Sev1 ; dans le portail, la vue Alerts se filtre aussi par *Monitor service* = **Azure Backup** ;
   - planning : toujours.
3. Optionnel : une règle de **suppression** pendant une maintenance prévue.

```bash
# Ajouter un action group à toutes les alertes des coffres de l'abonnement (Recovery Services vaults et Backup vaults)
az monitor alert-processing-rule create -n backup-to-ops -g rg-mon \
  --scopes /subscriptions/<sub-id> \
  --rule-type AddActionGroups --action-groups $AGID \
  --filter-resource-type Equals "Microsoft.RecoveryServices/vaults" "Microsoft.DataProtection/backupVaults"
```

Détails des alert processing rules et action groups : [Alertes](02-alertes.md).

### Metric alerts (préversion)

- Métriques de coffre : **Backup Health Events** et **Restore Health Events** (nombre d'événements de santé, avec dimensions comme l'état de santé, l'élément, la stratégie).
- Permettent de créer de vraies **alert rules** (seuil, fréquence, action groups), par exemple « plus de 0 événement *Unhealthy* sur 1 h ».
- Une metric alert multi-ressources sur des RSV ne fonctionne qu'avec des métriques **globales**.

### Alertes personnalisées par logs

- Avec les données envoyées au workspace (voir section suivante), une **log search alert** peut détecter par exemple 2 échecs consécutifs d'une même VM, ou une sauvegarde manquante depuis 26 h.
- **Azure Resource Graph** expose aussi les jobs et éléments protégés pour des requêtes inter-abonnements.

```kusto
// Jobs de sauvegarde en échec sur 24 h (diagnostic setting resource-specific)
AddonAzureBackupJobs
| where TimeGenerated > ago(24h)
| where JobOperation == "Backup"
| summarize arg_max(TimeGenerated, *) by JobUniqueId
| where JobStatus == "Failed"
| project TimeGenerated, BackupItemUniqueId, JobFailureCode
```

### Santé des coffres (approfondissement)

- **Resource Health** du coffre : disponibilité du service pour ce coffre ; alerte possible via une **Resource Health alert** (activity log).

## Backup Reports (via Log Analytics)

### Mise en place

| Étape | Détail |
|---|---|
| 1. Workspace | Un ou plusieurs **Log Analytics workspaces**, dans n'importe quelle région ou abonnement ; rétention par défaut 30 jours, à augmenter pour l'historique |
| 2. Diagnostic setting sur chaque coffre | Destination workspace, mode **resource-specific** obligatoire pour les rapports |
| 3. Catégories (RSV) | Core Azure Backup Data, Addon Azure Backup Job Data, Addon Azure Backup Policy Data, Addon Azure Backup Storage Data, Addon Azure Backup Protected Instance Data, Azure Backup Operations |
| 4. Patience | Jusqu'à **24 h** pour la première remontée ; données visibles après environ **2 jours** |
| 5. Consulter | Coffre > **Backup Reports**, ou Resiliency > **Reports**, choisir le ou les workspaces |

- Ne **pas** sélectionner *Addon Azure Backup Alerts* (lié aux alertes classiques).
- *Azure Backup Reporting Data* n'existe qu'en mode **Azure diagnostics** (hérité) : à éviter.
- **Backup vault** : n'envoie qu'en **resource-specific** et pas d'événement *Storage*.
- Destination storage d'un diagnostic setting de RSV : **même région** que le coffre ; le workspace peut être dans une autre région.
- À l'échelle : stratégie **Azure Policy** intégrée qui déploie les diagnostic settings sur tous les coffres d'une portée (rôle **Owner** nécessaire pour l'affectation avec remédiation).

```bash
RSVID=$(az backup vault show -g rg-bkp -n rsv-prod --query id -o tsv)
az monitor diagnostic-settings create --name diag-rsv-reports \
  --resource $RSVID --workspace $LAWID --export-to-resource-specific true \
  --logs '[{"category":"CoreAzureBackup","enabled":true},
           {"category":"AddonAzureBackupJobs","enabled":true},
           {"category":"AddonAzureBackupPolicy","enabled":true},
           {"category":"AddonAzureBackupStorage","enabled":true},
           {"category":"AddonAzureBackupProtectedInstance","enabled":true},
           {"category":"AzureBackupOperations","enabled":true}]'
```

### Les rapports disponibles

| Rapport | Contenu |
|---|---|
| **Backup Reports** | Vue consolidée : éléments, usage (stockage facturable), jobs, stratégies, optimisation, conformité aux stratégies |
| **Backup Configuration Status** | Quelles ressources sont protégées et comment |
| **Backup Job History** | Historique des jobs, taux de succès |
| **Backup Schedule and Retention** | Planning et rétention configurés |
| **User Triggered Operations** | Opérations manuelles (backup à la demande, restaurations) |
| **ASR Job History** | Jobs Site Recovery |
| **ASR Replication History** | Santé de réplication Site Recovery |

- Le rapport consolidé couvre les éléments sauvegardés (onglet *Backup Items*), l'usage, les jobs, les stratégies, la conformité aux stratégies (*Policy adherence*) et l'optimisation.
- Granularité : vue **quotidienne** jusqu'à 30 jours de plage, **hebdomadaire** jusqu'à 90 jours, **mensuelle** au-delà.
- Le **jour en cours** (UTC) n'est pas inclus.
- **Email reports** : envoi planifié d'un rapport par Logic App.
- L'ancienne application **Power BI** et le schéma V1 sont dépréciés.

### Interpréter

| Question | Où regarder |
|---|---|
| « Quelles VM ne sont pas sauvegardées ? » | Resiliency > ressources non protégées ; Azure Advisor |
| « Combien coûte le stockage de sauvegarde par coffre ? » | Backup Reports > Usage |
| « Quel est le taux d'échec des jobs ce mois-ci ? » | Backup Reports > Jobs ou Backup Job History |
| « Quelles stratégies gardent des données trop longtemps ? » | Backup Reports > Optimize / Policies |
| « Qui a lancé une restauration ? » | User Triggered Operations ; Activity log |

## Tableaux de comparaison / de décision

### Quel mécanisme pour quel besoin ?

| Besoin | Mécanisme |
|---|---|
| Être prévenu par email de tout échec de sauvegarde | Alertes intégrées (job failure) + alert processing rule *Apply action group* |
| Être prévenu si quelqu'un supprime des données de sauvegarde | Alerte de sécurité intégrée (Sev0, toujours active) + action group via processing rule |
| Alerte « plus de 3 échecs en 24 h sur tout le parc » | Log search alert sur `AddonAzureBackupJobs` |
| Tableau de bord d'usage et de tendance sur 6 mois | Backup Reports (workspace avec rétention suffisante) |
| Vue unique Backup + Site Recovery multi-abonnements | Resiliency |
| Déployer les diagnostic settings sur 300 coffres | Azure Policy intégrée |

### Alertes classiques vs Azure Monitor

| Critère | Alertes classiques | Alertes Azure Monitor |
|---|---|---|
| Statut | Dépréciées depuis le 31 mars 2026 | Solution actuelle |
| Notifications | Email configuré dans le coffre | Action groups (email, SMS, ITSM, webhook…) via processing rules |
| Gestion à l'échelle | Par coffre | Monitor > Alerts, Resiliency, multi-coffres |
| Intégration | Limitée | ITSM, Logic Apps, automatisation |

## Pièges d'examen

- Pas de Backup Reports sans **diagnostic setting** vers un **Log Analytics workspace** en mode **resource-specific**.
- Les rapports ne montrent pas les données du jour : prévoir **24 h** de latence initiale.
- Les **alertes de sécurité** (Sev0) ne se désactivent pas ; les **alertes d'échec de job** (Sev1) si.
- Pour recevoir un email d'une alerte intégrée de sauvegarde : **alert processing rule**, pas une alert rule.
- Les **alertes classiques** sont dépréciées : une réponse qui configure l'email dans les propriétés d'alertes du coffre est obsolète.
- Un storage account de destination du diagnostic setting doit être dans la **même région** que le coffre ; le workspace peut être ailleurs.
- **Resiliency** remplace l'ancien Backup center / Business Continuity Center comme vue unifiée.
- Ne pas cocher *Addon Azure Backup Alerts* ni utiliser le mode *Azure diagnostics* pour les rapports.

## Questions flash

1. Que faut-il configurer pour que les Backup Reports affichent un coffre ?
<details><summary>Réponse</summary>

Un diagnostic setting sur le coffre, vers un Log Analytics workspace, en mode resource-specific, avec les catégories Core et Addon Azure Backup.
</details>

2. Les sauvegardes d'hier n'apparaissent pas encore dans les rapports après la configuration. Normal ?
<details><summary>Réponse</summary>

Oui : jusqu'à 24 h pour la première remontée, et le jour en cours est exclu ; compter environ 2 jours.
</details>

3. Comment recevoir un SMS à chaque échec de sauvegarde, sur tous les coffres de l'abonnement ?
<details><summary>Réponse</summary>

Créer un action group SMS et une alert processing rule Apply action group, portée abonnement, filtrée sur le service Azure Backup (ou sur les types de ressources `Microsoft.RecoveryServices/vaults` **et** `Microsoft.DataProtection/backupVaults`, pour couvrir aussi les Backup vaults).
</details>

4. Peut-on désactiver l'alerte générée lors de la suppression des données de sauvegarde ?
<details><summary>Réponse</summary>

Non : les alertes de sécurité (Sev0) sont toujours générées.
</details>

5. Quelle sévérité ont les alertes intégrées d'échec de job ?
<details><summary>Réponse</summary>

Sev1 ; elles sont activées par défaut et peuvent être désactivées.
</details>

6. Quel service offre une vue unifiée Azure Backup et Site Recovery sur plusieurs abonnements ?
<details><summary>Réponse</summary>

Resiliency (évolution d'Azure Business Continuity Center).
</details>

7. Quelle table interroger pour lister les jobs de sauvegarde échoués ?
<details><summary>Réponse</summary>

AddonAzureBackupJobs (filtrer JobOperation == "Backup" et JobStatus == "Failed").
</details>

8. Comment déployer les diagnostic settings de rapport sur tous les coffres existants et futurs ?
<details><summary>Réponse</summary>

Affecter la stratégie Azure Policy intégrée correspondante (DeployIfNotExists) avec une tâche de remédiation.
</details>

9. Depuis quand les alertes classiques d'Azure Backup sont-elles dépréciées ?
<details><summary>Réponse</summary>

Depuis le 31 mars 2026.
</details>

10. Le diagnostic setting d'un RSV de West Europe peut-il écrire dans un workspace de North Europe ?
<details><summary>Réponse</summary>

Oui pour un workspace ; c'est un compte de stockage de destination qui doit être dans la même région que le coffre.
</details>

## Points non confirmés

- Comportement de résolution des alertes intégrées d'échec de job (résolution automatique quand un job suivant réussit) : non décrit par les pages consultées ; en cas de doute, fermer l'alerte via la *user response* (Acknowledged, Closed).

## Sources

- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — « Configure and interpret reports and alerts for backups »
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-monitoring-built-in-monitor — alertes intégrées, sécurité Sev0, job failure Sev1, dépréciation des alertes classiques
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-monitoring-alerts — alert processing rules et action groups pour les alertes de sauvegarde (exemple CLI avec `--filter-resource-type`), filtre *Monitor Service = Azure Backup*
- https://learn.microsoft.com/en-us/azure/backup/metrics-overview — métriques Backup Health Events et Restore Health Events
- https://learn.microsoft.com/en-us/azure/backup/configure-reports — diagnostic settings, resource-specific, délais, rapports, granularité
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-diagnostic-events — catégories de diagnostic, tables, mode Azure diagnostics hérité
- https://learn.microsoft.com/en-us/azure/backup/azure-policy-configure-diagnostics — Azure Policy pour les diagnostic settings des coffres
- https://learn.microsoft.com/en-us/azure/resiliency/resiliency-overview — Resiliency, extension d'Azure Business Continuity Center
- https://learn.microsoft.com/en-us/cli/azure/backup/vault/backup-properties — options `--job-failure-alerts` et `--classic-alerts`
