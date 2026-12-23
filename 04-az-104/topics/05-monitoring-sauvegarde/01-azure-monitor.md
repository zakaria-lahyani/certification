# Azure Monitor : métriques, logs et Log Analytics — AZ-104

> Fiche détaillée du sujet « Azure Monitor » de la mind map de [05 — Monitoring et sauvegarde](../05-monitoring-sauvegarde.md). Domaine officiel : **Monitor and maintain Azure resources (10–15 %)**, sous-partie *Monitor resources in Azure* : « Interpret metrics in Azure Monitor », « Configure log settings in Azure Monitor », « Query and analyze logs in Azure Monitor ».

## L'essentiel en 5 lignes

- **Principe :** deux magasins. Les **métriques** : chiffres légers, quasi temps réel, gardés **93 jours**. Les **logs** : enregistrements riches, requêtés en **KQL**.
- Les métriques de plateforme arrivent seules et gratuitement ; les **resource logs** n'existent que si un **diagnostic setting** les envoie quelque part.
- L'**Activity log** (qui a créé, modifié, supprimé) est gratuit **90 jours** ; un diagnostic setting d'**abonnement** l'exporte vers la table `AzureActivity`.
- Le système invité d'une VM (perfs, événements, Syslog) se collecte avec l'agent **AMA** piloté par une **DCR** ; l'ancien agent MMA est retiré.
- Workspace : **30 jours** par défaut, **2 ans** en analytics, **12 ans** au total ; **Monitoring Reader** lit, **Monitoring Contributor** configure.

## Métriques (Metrics) : 93 jours et agrégation

### Ce qui est collecté et combien de temps

| Type de métrique | Collecte | Coût | Rétention |
|---|---|---|---|
| Platform metrics (hôte, ressource) | Automatique, fréquence 1 minute sauf indication contraire | Pas de coût d'ingestion ni de stockage | **93 jours** |
| Custom metrics (application, agent) | Envoyées par l'application ou un agent | Facturées | 93 jours |
| Guest OS metrics via AMA | DCR vers Azure Monitor Metrics ou Log Analytics | Selon destination | 93 jours (Metrics) / rétention du workspace (Logs) |
| Prometheus metrics (Azure Monitor workspace) | Managed Prometheus (AKS, OpenTelemetry) | Facturées | 18 mois ; requête PromQL limitée à 32 jours |

- **Metrics explorer** affiche au maximum **30 jours par graphique** ; on fait défiler (pan) pour remonter jusqu'aux 93 jours.
- Pour garder des métriques au-delà de 93 jours : diagnostic setting **AllMetrics** vers Log Analytics (table `AzureMetrics`) ou vers Storage.
- **Déplacer ou renommer** une ressource peut faire perdre l'historique de ses métriques.
- Les **native custom metrics** restent en préversion et ne passeront pas en GA : Microsoft oriente vers **OpenTelemetry**.
- Noms et valeurs de **dimensions** insensibles à la casse.
- API **Metrics Batch** : jusqu'à **50 resource IDs** par appel, dans le même abonnement et la même région.

### Les 5 agrégations

| Agrégation | Ce qu'elle calcule | Piège |
|---|---|---|
| **Sum** (Total) | Somme des valeurs de la période | Adaptée aux compteurs (octets, requêtes) |
| **Count** | **Nombre de mesures**, pas leur valeur | Count = Sum seulement si chaque mesure vaut 1 |
| **Average** | Sum / Count | Jamais stockée, **recalculée** pour chaque granularité |
| **Min** | Plus petite valeur | Repère les creux |
| **Max** | Plus grande valeur | Repère les pics que Average lisse |

- Le portail présélectionne l'agrégation par défaut de chaque métrique et masque celles qui n'ont pas de sens pour elle.

### Granularité (time grain) et plage de temps

- Plage par défaut courante : **24 h** ; granularité minimale **1 minute**, sinon choisie automatiquement.
- Nombre de points sur 24 h : 1 min → 1 440 ; 5 min → 288 ; 15 min → 96 ; 30 min → 48.
- Plus la granularité est grande, plus les pics sont **lissés** : utile pour une alerte (moins de faux positifs), trompeur pour un diagnostic.
- Exemple : le CPU d'une VM est mesuré toutes les **15 secondes** ; à 1 minute, Max montre le pic, Average le noie.
- **NULL n'est pas zéro** : une période sans donnée apparaît en **pointillés** dans un graphique en courbe et réduit le nombre de points pris dans Average. Les custom metrics sans donnée sont toujours NULL.
- Dans Metrics explorer : **Apply splitting** (une courbe par valeur de dimension, par exemple `ApiName`), **Add filter**, **Add metric**, puis épingler sur un **dashboard** ou enregistrer dans un **workbook**.

```bash
# Lire le CPU d'une VM, moyenne par minute, sur la dernière heure
VMID=$(az vm show -g rg-app -n vm-web01 --query id -o tsv)
az monitor metrics list --resource $VMID \
  --metric "Percentage CPU" --interval PT1M --aggregation Average Maximum \
  --offset 1h

# Lister les définitions de métriques disponibles pour une ressource
az monitor metrics list-definitions --resource $VMID -o table
```

```powershell
$vm = Get-AzVM -ResourceGroupName rg-app -Name vm-web01
Get-AzMetric -ResourceId $vm.Id -MetricName "Percentage CPU" `
  -TimeGrain 00:01:00 -AggregationType Average `
  -StartTime (Get-Date).AddHours(-1)
```

## Diagnostic settings : Log Analytics, Storage, Event Hubs

### Principe

Un **diagnostic setting** dit, pour une ressource, quelles **catégories** de logs et de métriques envoyer et **où**. Sans lui, les resource logs ne sont ni collectés ni conservés.

| Règle | Valeur |
|---|---|
| Nombre maximal de diagnostic settings par ressource | **5** |
| Destinations par setting | **une de chaque type** (1 workspace, 1 storage, 1 event hub, 1 partenaire) |
| Destination | Doit **exister avant** la création du setting |
| Abonnement de la destination | Peut être différent si l'identité a les droits (Lighthouse pour un autre tenant) |
| Région du workspace | Libre : un workspace peut recevoir les logs d'une ressource d'une autre région (seuls Storage et Event Hubs doivent être dans la même région) |
| Délai d'arrivée | Données en général sous **90 minutes** ; vérifier après **24 h** si rien n'arrive |
| Ressource supprimée ou renommée | Supprimer d'abord ses diagnostic settings (sinon réassociés si une ressource du même nom est recréée) |

### Les destinations

| Destination | Usage | Contraintes |
|---|---|---|
| **Log Analytics workspace** | Requêtes KQL, alertes de logs, workbooks, insights | Mode **resource-specific** (une table par catégorie) recommandé ; mode **Azure diagnostics** = table `AzureDiagnostics` unique |
| **Storage account** | Archivage bon marché, audit | Compte **Standard** (pas Premium) ; **même région** que la ressource régionale |
| **Event Hubs** | Streaming vers un SIEM ou outil tiers | Même région ; droits Manage, Send, Listen sur la règle d'accès ; pas de hub compacté |
| **Partner solution** | Datadog, Elastic, etc. via Azure Native ISV | Intégration partenaire installée |

- Pare-feu sur le storage ou l'event hub : cocher **Allow trusted Microsoft services**.
- Pas de rétention dans le diagnostic setting lui-même pour Storage : on utilise une **lifecycle management policy** sur le compte (voir [Données de stockage](../02-stockage/03-donnees.md)).

### Catégories et category groups

- **Category groups** : `allLogs` (toutes les catégories, y compris celles ajoutées plus tard) et `audit` (catégories d'audit). On ne mélange pas un groupe et des catégories individuelles dans le même setting.
- Métriques : une seule catégorie, **AllMetrics** ; les métriques multidimensionnelles sont exportées **aplaties** (sans dimensions).
- Ressources inactives : l'export ralentit (back-off) ; un setting qui ne reçoit rien pendant longtemps n'est pas « cassé ».

```bash
# Envoyer tous les logs et toutes les métriques d'un Key Vault vers un workspace
KVID=$(az keyvault show -n kv-prod01 --query id -o tsv)
LAWID=$(az monitor log-analytics workspace show -g rg-mon -n law-prod --query id -o tsv)
az monitor diagnostic-settings create --name diag-kv \
  --resource $KVID --workspace $LAWID \
  --export-to-resource-specific true \
  --logs '[{"categoryGroup":"allLogs","enabled":true}]' \
  --metrics '[{"category":"AllMetrics","enabled":true}]'

# Lister les catégories disponibles pour une ressource
az monitor diagnostic-settings categories list --resource $KVID -o table
```

```powershell
$log = New-AzDiagnosticSettingLogSettingsObject -Enabled $true -CategoryGroup allLogs
$met = New-AzDiagnosticSettingMetricSettingsObject -Enabled $true -Category AllMetrics
New-AzDiagnosticSetting -Name diag-kv -ResourceId $kv.ResourceId `
  -WorkspaceId $law.ResourceId -Log $log -Metric $met
```

```bicep
resource sa 'Microsoft.Storage/storageAccounts@2023-05-01' existing = {
  name: 'stprod01'
}

resource diag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-audit'
  scope: sa
  properties: {
    workspaceId: lawId
    logs: [
      { categoryGroup: 'audit', enabled: true }
    ]
    metrics: [
      { category: 'Transaction', enabled: true }
    ]
  }
}
```

À grande échelle : initiatives **Azure Policy** intégrées de type *DeployIfNotExists* pour créer les diagnostic settings sur toutes les ressources d'un type (voir [Gouvernance](../01-identites-gouvernance/03-gouvernance.md)).

## Activity log : 90 jours, plan de contrôle

### Ce qu'il contient

- Les opérations **de plan de contrôle** (PUT, POST, DELETE via Azure Resource Manager) : qui a créé, modifié, supprimé, arrêté quoi et quand. Les lectures (GET) ne sont en général pas journalisées.
- Catégories : Administrative, Service Health, Resource Health, Alert, Autoscale, Recommendation, Security, Policy.
- Ce **n'est pas** un journal d'audit d'authentification : une requête rejetée à l'authentification n'y figure pas.
- Disponible en **3 à 20 minutes** ; conservé **90 jours** gratuitement ; seul endroit qui garde l'auteur de la création d'une ressource.
- Vue **Change history** d'un événement : montre les modifications de propriétés détectées dans une fenêtre de ± 30 minutes autour de l'opération.

### Garder plus de 90 jours

| Besoin | Solution |
|---|---|
| Requêtes KQL, corrélation | Diagnostic setting d'abonnement → workspace, table **`AzureActivity`** (pas de frais d'ingestion ; frais de rétention seulement au-delà de 90 jours ; jusqu'à 12 ans) |
| Archivage long terme | Diagnostic setting → Storage |
| SIEM externe | Diagnostic setting → Event Hubs |
| Plusieurs abonnements | Diagnostic setting au niveau **management group** |
| Workbook *Activity Logs Insights* | Nécessite l'export vers un workspace |

Les anciens **log profiles** sont un mécanisme hérité ; on utilise les diagnostic settings.

```bash
# Exporter l'Activity log d'un abonnement vers un workspace
az monitor diagnostic-settings subscription create --name activity-to-law \
  --location westeurope --workspace $LAWID \
  --logs '[{"category":"Administrative","enabled":true},{"category":"Policy","enabled":true}]'

# Lire les opérations des 14 derniers jours sur un groupe de ressources
az monitor activity-log list --resource-group rg-app --offset 14d \
  --query "[].{op:operationName.localizedValue, who:caller, when:eventTimestamp}" -o table
```

En PowerShell, `Get-AzActivityLog -ResourceGroupName rg-app -StartTime (Get-Date).AddDays(-7)` lit les événements. La cmdlet `New-AzDiagnosticSetting` ne crée pas le setting de l'Activity log ; en PowerShell on passe par un **template ARM** ou l'API REST.

## AMA et DCR : collecter les données de l'OS invité

### Azure Monitor Agent (AMA)

- Extension de VM : `AzureMonitorWindowsAgent` ou `AzureMonitorLinuxAgent` (éditeur `Microsoft.Azure.Monitor`) ; l'agent lui-même est gratuit (on paie les données ingérées).
- Machines hors Azure (on-premises, autres clouds) : d'abord **Azure Arc**, puis AMA.
- Remplace le **Log Analytics agent** (MMA/OMS, retiré en août 2024) et l'extension Diagnostics pour la plupart des scénarios.
- Utilise de préférence une **managed identity** (attribuée par le système ou par l'utilisateur).

### Data Collection Rule (DCR)

Une DCR décrit **quoi** collecter, **comment** le transformer et **où** l'envoyer ; on l'associe à une ou plusieurs machines (Data Collection Rule Association).

| Source (data source) | Windows | Linux | Table de destination typique |
|---|---|---|---|
| Compteurs de performance | Oui | Oui | Tables Log Analytics `Perf` ou `InsightsMetrics`, ou Azure Monitor Metrics |
| Événements | Windows Event Logs (filtre XPath) | Syslog (facility + niveau) | `Event` / `Syslog` |
| Fichiers texte / JSON | Oui | Oui | Table personnalisée `_CL` |
| Logs IIS | Oui | — | `W3CIISLog` |

- Une machine peut avoir **plusieurs DCR** ; une DCR peut cibler **plusieurs machines**.
- Transformation KQL possible dans la DCR (filtrer, masquer des colonnes) avant ingestion pour réduire le coût.
- Depuis la page de la VM, **Enable enhanced monitoring** (VM insights) installe AMA et crée la DCR (voir [Insights et réseau](03-insights-reseau.md)).

```bash
# Installer AMA sur une VM Windows
az vm extension set --resource-group rg-app --vm-name vm-web01 \
  --name AzureMonitorWindowsAgent --publisher Microsoft.Azure.Monitor \
  --enable-auto-upgrade true

# Créer une DCR à partir d'un fichier JSON et l'associer à la VM
az monitor data-collection rule create -g rg-mon -n dcr-win-events \
  --location westeurope --rule-file dcr-win-events.json
az monitor data-collection rule association create --name dcra-web01 \
  --rule-id $(az monitor data-collection rule show -g rg-mon -n dcr-win-events --query id -o tsv) \
  --resource $VMID
```

## KQL et Log Analytics workspace

### Le workspace

- Conteneur des logs ; région choisie à la création ; modèle de prix par défaut **Pay-as-you-go** (`PerGB2018`), ou **commitment tiers** pour les gros volumes.
- **Access control mode** : *Use resource or workspace permissions* (défaut des workspaces récents) permet à un utilisateur de lire les logs **de ses ressources** (resource-context) sans droit sur tout le workspace ; *Require workspace permissions* impose un droit sur le workspace.
- Rôles : **Log Analytics Reader** (lire et requêter), **Log Analytics Contributor** (configurer, y compris la rétention), plus Monitoring Reader/Contributor.

### Rétention

| Réglage | Valeur |
|---|---|
| Analytics retention par défaut | **30 jours** (31 jours inclus dans le prix d'ingestion) |
| Tables gratuites 90 jours | `Usage`, `AzureActivity`, tables Application Insights |
| Analytics retention maximale | **2 ans** (730 jours) |
| Total retention (analytics + long terme) | jusqu'à **12 ans** (4 383 jours) |
| Lire les données de long terme | **search job** ou **restore** (pas de requête interactive directe) |
| Réduire la rétention totale | La suppression effective attend 30 jours |

```bash
az monitor log-analytics workspace create -g rg-mon -n law-prod \
  --location westeurope --retention-time 30

# Rétention par table : 30 j interactifs, 2 ans au total
az monitor log-analytics workspace table update -g rg-mon \
  --workspace-name law-prod --name SecurityEvent \
  --retention-time 30 --total-retention-time 730
```

```bicep
resource law 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'law-prod'
  location: location
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}
```

### Plans de table (table plans)

| Plan | Ingestion | Requêtes | Alertes | Insights | Fenêtre de requête directe |
|---|---|---|---|---|---|
| **Analytics** (défaut) | Prix standard | Incluses | Toutes | Oui | Analytics retention : 30 j par défaut, jusqu'à 2 ans |
| **Basic** | Réduit | Facturées au volume scanné | Simple log alerts seulement | Non | **30 jours fixes**, ensuite search job |
| **Auxiliary / Lake** | Minimal | Plus lentes, facturées | Aucune | Non | Toute la rétention totale |

- Changement de plan limité à **une fois par semaine** par table.
- Rétention totale jusqu'à 12 ans quel que soit le plan ; Basic et Auxiliary n'ont qu'une rétention totale (30 jours par défaut).
- Passer une table d'Analytics vers Auxiliary **coupe les alertes** qui l'utilisent.

### KQL à connaître

```kusto
// Machines qui n'envoient plus de heartbeat depuis 15 minutes
// (AMA envoie un heartbeat par minute ; 15 min laissent une marge pour la latence d'ingestion)
Heartbeat
| summarize LastSeen = max(TimeGenerated) by Computer
| where LastSeen < ago(15m)

// CPU moyen par machine, par tranches de 5 minutes, en graphique
Perf
| where ObjectName == "Processor" and CounterName == "% Processor Time"
| where TimeGenerated > ago(1h)
| summarize AvgCPU = avg(CounterValue) by Computer, bin(TimeGenerated, 5m)
| render timechart

// Qui a supprimé des ressources cette semaine (la casse varie : =~)
AzureActivity
| where TimeGenerated > ago(7d)
| where OperationNameValue =~ "Microsoft.Compute/virtualMachines/delete"
| where ActivityStatusValue =~ "Success"
| project TimeGenerated, Caller, ResourceGroup, _ResourceId

// Refus 403 sur un compte de stockage (diagnostic setting blob, mode resource-specific)
StorageBlobLogs
| where TimeGenerated > ago(1d) and StatusCode == 403
| summarize Requests = count() by CallerIpAddress, OperationName, AuthenticationType

// Échecs de connexion Entra (diagnostic setting Entra ID → workspace)
SigninLogs
| where ResultType != "0"
| summarize Failures = count() by UserPrincipalName, ResultDescription
| top 10 by Failures desc

// Erreurs Windows les plus fréquentes
Event
| where EventLevelName == "Error" and TimeGenerated > ago(24h)
| summarize count() by Computer, Source
| top 10 by count_ desc

// Volume ingéré par table sur 30 jours (coûts Log Analytics)
Usage
| where TimeGenerated > ago(30d) and IsBillable == true
| summarize GB = sum(Quantity) / 1024 by DataType
| order by GB desc
```

Tables à connaître : `Heartbeat`, `Perf`, `InsightsMetrics`, `Event` (Windows), `Syslog` (Linux), `AzureActivity`, `AzureDiagnostics`, `AzureMetrics`, `StorageBlobLogs`, `SigninLogs`, `Usage`. Pour les jobs de sauvegarde (`AddonAzureBackupJobs`) : voir [Rapports et alertes backup](07-rapports-alertes-backup.md).

| Opérateur | Rôle |
|---|---|
| `where` | Filtrer les lignes (à placer tôt, sur `TimeGenerated` d'abord) |
| `project` / `extend` | Choisir / calculer des colonnes |
| `summarize ... by` | Agréger (`count()`, `avg()`, `max()`, `dcount()`) |
| `bin(TimeGenerated, 5m)` | Regrouper par tranche de temps |
| `top N by` / `sort by` | Classer |
| `join` / `union` | Combiner des tables |
| `render timechart` | Afficher en graphique |
| `=~` / `has` / `contains` | Égalité insensible à la casse / mot entier / sous-chaîne |

```bash
# Requête depuis la CLI (le -w attend le customerId GUID du workspace)
WSGUID=$(az monitor log-analytics workspace show -g rg-mon -n law-prod --query customerId -o tsv)
az monitor log-analytics query -w $WSGUID \
  --analytics-query "Heartbeat | summarize max(TimeGenerated) by Computer" -o table
```

```powershell
Invoke-AzOperationalInsightsQuery -WorkspaceId $wsGuid `
  -Query "AzureActivity | where TimeGenerated > ago(1d) | count"
```

## Rôles RBAC de la supervision

| Rôle | Peut | Ne peut pas |
|---|---|---|
| **Monitoring Reader** | Voir métriques, alertes, diagnostic settings, autoscale ; requêter Activity log et Log Analytics | Créer ou modifier |
| **Monitoring Contributor** | Tout Reader + créer diagnostic settings, règles d'alerte, action groups, recherches enregistrées, dashboards privés, tests web ; lister les clés du workspace | Lire les logs déposés dans un storage ou un event hub |
| **Log Analytics Reader** | Lire et requêter le workspace | Modifier le workspace |
| **Log Analytics Contributor** | Configurer le workspace (rétention, sources, solutions) | — |

- Créer un diagnostic setting vers Storage ou Event Hubs demande en plus **ListKeys** sur la destination (jamais à la portée abonnement).
- Créer une règle d'alerte : lecture sur la cible, écriture sur le groupe de ressources de la règle, lecture sur l'action group (voir [Alertes](02-alertes.md)).
- Rappel des rôles intégrés et de leur portée : [Azure RBAC](../01-identites-gouvernance/02-azure-rbac.md).

## Tableaux de comparaison / de décision

### Métriques ou logs ?

| Critère | Metrics | Logs |
|---|---|---|
| Nature | Valeurs numériques horodatées | Enregistrements texte/structurés |
| Latence | Quasi temps réel | Minutes |
| Rétention par défaut | 93 jours fixes | 30 jours (configurable jusqu'à 12 ans) |
| Requête | Metrics explorer, PromQL | KQL (Log Analytics) |
| Coût plateforme | Gratuit | Ingestion + rétention |
| Alerte typique | Metric alert (rapide, stateful) | Log search alert |

### Où envoyer les logs ?

| Besoin | Destination |
|---|---|
| Interroger, corréler, alerter, workbooks | Log Analytics workspace |
| Conserver des années à bas coût (audit) | Storage account Standard (+ lifecycle) ou rétention longue du workspace |
| Envoyer à Splunk, QRadar, un SIEM tiers | Event Hubs |
| Envoyer à un outil partenaire intégré | Partner solution |

### Quel outil pour quelle question ?

| Question | Outil |
|---|---|
| « Qui a supprimé la VM hier ? » | Activity log |
| « Le CPU a-t-il dépassé 90 % ? » | Metrics explorer (Max) |
| « Quelles requêtes ont été refusées par le Key Vault ? » | Resource logs via diagnostic setting + KQL |
| « Quels événements Windows d'erreur sur 50 VM ? » | AMA + DCR + KQL sur `Event` |
| « Garder l'Activity log 2 ans » | Diagnostic setting d'abonnement → workspace ou storage |

## Pièges d'examen

- Les **resource logs** ne sont pas collectés par défaut : sans diagnostic setting, aucune requête KQL ne les trouvera.
- **93 jours** pour les métriques, **90 jours** pour l'Activity log, **30 jours** par défaut pour un workspace : trois chiffres différents à ne pas mélanger.
- Metrics explorer n'affiche que **30 jours par graphique**, même si 93 jours sont stockés.
- **Count** compte les mesures, pas leur valeur ; **Average** n'est jamais stocké.
- Diagnostic setting vers Storage : compte **Standard** et **même région** ; maximum **5 settings** par ressource et une destination de chaque type par setting.
- L'Activity log se configure au niveau **abonnement** (ou management group), pas sur chaque ressource ; `New-AzDiagnosticSetting` ne le fait pas.
- Collecter les événements du guest OS : **AMA + DCR**, pas un diagnostic setting (qui ne voit que la plateforme).
- Monitoring Contributor ne lit pas les logs stockés dans un storage account : il faut un rôle sur le compte.
- Un plan **Basic** ou **Auxiliary** ne supporte pas les alertes de logs classiques ni les insights.

## Questions flash

1. Combien de temps sont conservées les métriques de plateforme d'une VM ?
<details><summary>Réponse</summary>

93 jours. Metrics explorer en affiche au maximum 30 par graphique ; au-delà de 93 jours il faut exporter AllMetrics vers un workspace ou un storage.
</details>

2. Vous voulez interroger en KQL les accès refusés à un Key Vault. Que configurer ?
<details><summary>Réponse</summary>

Un diagnostic setting sur le Key Vault envoyant la catégorie AuditEvent (ou le groupe `audit`/`allLogs`) vers un Log Analytics workspace.
</details>

3. Quelle agrégation choisir pour voir un pic de CPU de 30 secondes sur une période d'une heure ?
<details><summary>Réponse</summary>

Max, avec la granularité la plus fine (1 minute). Average lisse le pic.
</details>

4. Combien de diagnostic settings au maximum sur une même ressource ?
<details><summary>Réponse</summary>

5, chacun avec au plus une destination de chaque type.
</details>

5. Le compte de stockage cible d'un diagnostic setting est Premium et dans une autre région. Que se passe-t-il ?
<details><summary>Réponse</summary>

Ça ne fonctionne pas : il faut un compte Standard dans la même région que la ressource surveillée.
</details>

6. Comment conserver l'Activity log 2 ans et l'interroger en KQL ?
<details><summary>Réponse</summary>

Diagnostic setting au niveau abonnement vers un Log Analytics workspace (table AzureActivity) et rétention de la table portée à 2 ans.
</details>

7. Quel composant installer pour collecter le Syslog de VM Linux ?
<details><summary>Réponse</summary>

L'Azure Monitor Agent (extension AzureMonitorLinuxAgent) associé à une Data Collection Rule qui définit les facilities et niveaux Syslog.
</details>

8. Quelle est la rétention par défaut d'un Log Analytics workspace et le maximum en rétention interactive ?
<details><summary>Réponse</summary>

30 jours par défaut ; jusqu'à 2 ans d'analytics retention, et jusqu'à 12 ans de rétention totale.
</details>

9. Quel rôle minimal permet de créer des diagnostic settings et des règles d'alerte sans donner Contributor ?
<details><summary>Réponse</summary>

Monitoring Contributor (avec ListKeys sur la destination si c'est un storage ou un event hub).
</details>

10. Une table passe en plan Basic. Quelles conséquences ?
<details><summary>Réponse</summary>

Ingestion moins chère, requêtes facturées, requêtes directes sur 30 jours fixes (au-delà : search job), uniquement des simple log search alerts, pas d'insights.
</details>

## Sources

- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences « Monitor resources in Azure » (au 17 avril 2026)
- https://learn.microsoft.com/en-us/azure/azure-monitor/metrics/data-platform-metrics — types de métriques, 93 jours, Prometheus 18 mois, custom metrics en préversion
- https://learn.microsoft.com/en-us/azure/azure-monitor/metrics/metrics-aggregation-explained — agrégations, granularité, NULL vs zéro, nombre de points
- https://learn.microsoft.com/en-us/azure/azure-monitor/metrics/analyze-metrics — Metrics explorer, 30 jours par graphique, splitting et filtres
- https://learn.microsoft.com/en-us/azure/azure-monitor/platform/diagnostic-settings — destinations, 5 settings, Standard storage même région, category groups, délais
- https://learn.microsoft.com/en-us/azure/azure-monitor/platform/activity-log — contenu, 90 jours, export, AzureActivity, CLI et PowerShell
- https://learn.microsoft.com/en-us/azure/azure-monitor/agents/azure-monitor-agent-overview — AMA, DCR, sources de données, retrait du Log Analytics agent
- https://learn.microsoft.com/en-us/azure/azure-monitor/logs/data-retention-configure — rétention 30 jours, 2 ans, 12 ans, Basic 30 jours de requête, Auxiliary requêtable sur toute la rétention, commandes de table
- https://learn.microsoft.com/en-us/azure/azure-monitor/vm/monitor-virtual-machine-alerts — heartbeat AMA chaque minute, latence d'ingestion, alerte métrique Heartbeat recommandée pour l'absence de données
- https://learn.microsoft.com/en-us/azure/azure-monitor/logs/data-platform-logs — plans de table Analytics, Basic, Auxiliary / Lake
- https://learn.microsoft.com/en-us/azure/azure-monitor/fundamentals/roles-permissions-security — Monitoring Reader / Contributor, ListKeys
- https://learn.microsoft.com/en-us/cli/azure/monitor/diagnostic-settings — syntaxe `az monitor diagnostic-settings create`
