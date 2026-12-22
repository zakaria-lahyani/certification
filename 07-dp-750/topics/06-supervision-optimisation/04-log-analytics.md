# Diagnostic settings et Log Analytics pour Azure Databricks — DP-750
> Fiche détaillée du sujet « Log Analytics » de [06 — Supervision, dépannage et optimisation](../06-supervision-optimisation.md). Objectif(s) officiel(s) : **Implement log streaming by using Log Analytics in Azure Monitor**.

## L'essentiel en 5 lignes
- Principe : un **diagnostic setting** posé sur la ressource `Microsoft.Databricks/workspaces` envoie les logs d'audit du workspace vers Log Analytics, un compte de stockage ou Event Hubs.
- Exige le plan **Premium**. Livraison en général sous **15 minutes**, sans garantie ; une table par catégorie (`DatabricksJobs`, `DatabricksClusters`, `DatabricksUnityCatalog`…).
- On interroge ces tables en **KQL** ; `RequestParams` est une chaîne JSON (`parse_json`). Les actions automatiques sont signées `System-User`.
- Databricks **recommande** plutôt la table système `system.access.audit`, plus complète. Le diagnostic setting sert quand l'entreprise centralise tout dans Azure Monitor ou un SIEM.
- Les logs Spark (driver, workers, événements) passent par la **compute log delivery** vers un volume UC, pas par le diagnostic setting.

## Quels logs, par quel chemin ?
| Logs | Chemin | Destination | Pour quoi |
|---|---|---|---|
| Audit du workspace (jobs, clusters, notebooks, secrets, UC…) | **Diagnostic setting** de la ressource Azure Databricks | Log Analytics, Storage, Event Hubs | KQL, alertes Azure Monitor, SIEM, corrélation avec d'autres ressources Azure |
| Audit du compte et du workspace, complet | Table système `system.access.audit` | Unity Catalog | SQL, alertes SQL ; source recommandée par Databricks |
| Driver, workers, événements du compute, init scripts | **Compute log delivery** (réglage du compute) | Volume UC (recommandé) ou DBFS (legacy) | Debug d'un job, logs après la mort d'un job compute |
| Logs applicatifs du code (métriques métier, compteurs) | Code qui appelle la **Logs Ingestion API** d'Azure Monitor | Table custom `_CL` de Log Analytics | Tableaux de bord et alertes Azure sur des signaux métier |
| Opérations ARM sur la ressource (création du workspace, tags) | **Activity log** Azure | Portail, ou diagnostic setting d'abonnement | Qui a modifié la ressource Azure |
| Pipelines ADF qui orchestrent Databricks | Diagnostic setting de la Data Factory | `ADFPipelineRun`, `ADFActivityRun` | Garder plus que les 45 jours d'ADF, alertes |

## Configurer le diagnostic setting

### Prérequis
- Workspace sur le plan **Premium**.
- Rôle **Owner** ou **Contributor** sur le workspace, ou un rôle custom avec `Microsoft.Databricks/workspaces/assignWorkspaceAdmin/action`.
- Si l'erreur dit que l'abonnement n'est pas enregistré pour `microsoft.insights`, enregistrer ce fournisseur de ressources puis réessayer.

### Dans le portail
1. Ressource Azure Databricks → section **Monitoring** → **Diagnostic settings** → **Turn on diagnostics** (ou **Add diagnostic setting**).
2. Nommer le setting, choisir les **catégories** (services) à envoyer.
3. Cocher une ou plusieurs destinations :
   - **Send to Log Analytics workspace** : requêtes KQL, alertes ;
   - **Archive to a storage account** : archivage bon marché ; la rétention se règle par une **lifecycle management policy** du compte ;
   - **Stream to an event hub** : flux continu vers un SIEM ou un outil tiers. C'est le « log streaming » au sens strict.
4. **Save**.

### En ligne de commande
```bash
DBX_ID=$(az resource show -g rg-data -n dbx-prod \
  --resource-type Microsoft.Databricks/workspaces --query id -o tsv)
LAW_ID=$(az monitor log-analytics workspace show -g rg-ops -n law-ops --query id -o tsv)

az monitor diagnostic-settings create --name dbx-to-law \
  --resource "$DBX_ID" --workspace "$LAW_ID" \
  --logs '[{"category":"jobs","enabled":true},
           {"category":"clusters","enabled":true},
           {"category":"unityCatalog","enabled":true},
           {"category":"notebook","enabled":true}]'
```
```powershell
$law = Get-AzResource -ResourceGroupName rg-ops -ResourceName law-ops -ResourceType "Microsoft.OperationalInsights/workspaces"
$dbx = Get-AzResource -ResourceGroupName rg-data -ResourceName dbx-prod -ResourceType "Microsoft.Databricks/workspaces"
New-AzDiagnosticSetting -ResourceId $dbx.ResourceId -WorkspaceId $law.ResourceId -Enabled $true -Name "dbx-to-law" -Category jobs,clusters
```
- API REST : `PUT https://management.azure.com/{resourceUri}/providers/microsoft.insights/diagnosticSettings/{name}`, corps avec `workspaceId` et la liste `logs` (`category`, `enabled`).
- À grande échelle : **Azure Policy** (déployer un diagnostic setting sur chaque workspace), comme pour toute ressource Azure (voir la fiche AZ-104).

## Catégories et tables Log Analytics
| Catégorie | Table | Exemples d'événements utiles |
|---|---|---|
| `jobs` | `DatabricksJobs` | `runNow`, `runStart`, `runSucceeded`, `runFailed`, `cancel`, `repairRun`, `create`, `update` |
| `clusters` | `DatabricksClusters` | `create`, `start`, `restart`, `delete` (arrêt), `resize`, `edit`, `*Result` avec `clusterTerminationReasonCode` |
| `unityCatalog` | `DatabricksUnityCatalog` | Accès et changements de droits UC (`updatePermissions`…) |
| `notebook` | `DatabricksNotebook` | Ouverture, exécution de commandes (`runCommand` en mode verbeux) |
| `secrets` | `DatabricksSecrets` | Lecture et gestion des secrets |
| `databrickssql` | `DatabricksSQL` | Warehouses, commandes SQL (`commandSubmit`, `commandFinish` en mode verbeux) |
| `deltaPipelines` | `DatabricksDeltaPipelines` | Pipelines Lakeflow (ex-DLT) |
| `accounts` | `DatabricksAccounts` | Connexions et événements du service accounts |
| `workspace`, `instancePools`, `clusterLibraries`, `repos`, `dbfs`… | `DatabricksWorkspace`, `DatabricksInstancePools`… | Configuration du workspace, pools, librairies, Git folders |

- Certaines catégories (par exemple `Apps`, `Dashboards`, `PredictiveOptimization`, `VectorSearch`) n'ont **pas de table dédiée** dans la référence Azure Monitor.
- Certains services ne passent **pas** par les diagnostic settings : groupes, cluster policies, Genie, pipelines UC (`ucPipelinesService`), et tous les événements **de niveau compte**, c'est-à-dire de l'account console (la catégorie `accounts` ci-dessus reste au niveau du workspace). Il faut alors `system.access.audit`.
- Les tables Databricks acceptent le plan **Basic**, moins cher à l'ingestion, mais limité : rétention interactive fixe, requêtes facturées, alertes réduites. Pour une table sur laquelle on alerte, garder le plan **Analytics**.

### Schéma commun (exemple `DatabricksJobs`)
| Colonne | Contenu |
|---|---|
| `TimeGenerated` | Horodatage UTC |
| `ServiceName`, `Category` | Service (`jobs`) |
| `ActionName`, `OperationName` | Action (`runFailed`) ; `Microsoft.Databricks/jobs/...` |
| `Identity` | Utilisateur (email) ; `System-User` pour les actions automatiques (autoscaling, run planifié) |
| `RequestParams` | Paramètres en **chaîne JSON** ; tronqués au-delà de **100 Ko** |
| `Response` | `statusCode`, `result`, message d'erreur |
| `RequestId`, `SessionId`, `SourceIPAddress`, `UserAgent` | Corrélation et origine |
| `_ResourceId` | Id ARM du workspace (plusieurs workspaces dans un même Log Analytics) |

- Une action longue produit une requête et une réponse séparées, avec le même `RequestId`.

## Requêtes KQL à savoir écrire
```kusto
// Runs de tâches en échec (ou annulés) sur la dernière heure
DatabricksJobs
| where TimeGenerated > ago(1h)
| where ActionName == "runFailed"
| extend p = parse_json(RequestParams)
| project TimeGenerated, Workspace = _ResourceId, JobId = tostring(p.jobId),
          RunId = tostring(p.runId), TaskKey = tostring(p.taskKey),
          TerminalState = tostring(p.jobTerminalState), Trigger = tostring(p.jobTriggerType)
```
```kusto
// Qui a annulé ou réparé des runs cette semaine
DatabricksJobs
| where TimeGenerated > ago(7d) and ActionName in ("cancel", "cancelAllRuns", "repairRun")
| project TimeGenerated, ActionName, Who = tostring(parse_json(Identity).email), RequestParams
```
```kusto
// Démarrages et redémarrages de compute, avec la cause d'arrêt éventuelle
DatabricksClusters
| where TimeGenerated > ago(1d)
| where ActionName in ("start", "restart", "startResult", "restartResult", "deleteResult")
| extend p = parse_json(RequestParams)
| project TimeGenerated, ActionName, Cluster = coalesce(tostring(p.clusterName), tostring(p.cluster_id)),
          State = tostring(p.clusterState), Reason = tostring(p.clusterTerminationReasonCode)
```
```kusto
// Changements de droits Unity Catalog par jour
DatabricksUnityCatalog
| where ActionName == "updatePermissions"
| summarize Changes = count() by bin(TimeGenerated, 1d), Who = tostring(parse_json(Identity).email)
```
- `runFailed` couvre « a run fails **or is canceled** » : filtrer sur `jobTerminalState` pour ne garder que les échecs (valeurs à vérifier sur vos données).
- L'événement porte `taskKey` et `multitaskParentRunId` : un run multi-tâches peut produire plusieurs lignes. Pour compter des **runs de job**, regrouper par le run parent.

## Verbose audit logs
- Désactivés par défaut. Workspace admin → **Settings** → onglet **Advanced** → **Verbose Audit Logs**. Le changement est lui-même audité (`workspace` / `workspaceConfKeys`, clé `enableVerboseAuditLogs`).
- Ajoutent le **texte** des commandes : `notebook` / `runCommand` (cellule exécutée par un utilisateur), `jobs` / `runCommand` (cellule exécutée par un job), `databrickssql` / `commandSubmit` et `commandFinish`.
- Champs : `commandText`, `executionTime`, `status`, `commandId` ; `response.errorMessage` en cas d'échec (pas toujours rempli pour les commandes longues).
- Utile pour une enquête de sécurité ou de conformité, mais volumineux (coût d'ingestion) et sensible (texte des requêtes).

## Compute log delivery : les logs Spark
- Réglage du compute : **Advanced** → **Logging** → destination **Volumes** (recommandé) ou DBFS (legacy), puis le chemin.
- Livraison toutes les **5 minutes**, archivage **horaire**, jusqu'à l'arrêt du compute. Sous-dossier `<cluster_id>` : driver (stdout, stderr, log4j), workers, événements, init scripts.
- Volume : compute UC en mode **Standard**, ou **Dedicated** attribué à un utilisateur (pas à un groupe). Le propriétaire doit avoir `READ VOLUME` et `WRITE VOLUME`.
- Indispensable pour un **job compute**, qui disparaît à la fin du run, et pour lire les logs d'un init script qui a empêché le démarrage. Il faut l'avoir configurée **avant**.
- Serverless : livraison des logs vers des volumes UC par une fonction dédiée.

## Envoyer des logs applicatifs dans Log Analytics
- Le chemin documenté par Azure Monitor est la **Logs Ingestion API** :
  - une table custom suffixée `_CL` ;
  - une **data collection rule** (DCR) qui décrit le flux ;
  - une identité (managed identity ou service principal) avec le rôle **Monitoring Metrics Publisher** sur la DCR.
- Elle remplace l'ancienne HTTP Data Collector API. Les tables `Databricks*` ne l'acceptent pas : on écrit dans sa propre table.

```python
# Illustration : pousser une métrique de pipeline depuis un notebook
from azure.identity import ClientSecretCredential
from azure.monitor.ingestion import LogsIngestionClient

cred = ClientSecretCredential(
    tenant_id="<tenant-id>", client_id="<app-id>",
    client_secret=dbutils.secrets.get("kv-scope", "monitor-sp-secret"))
client = LogsIngestionClient(endpoint="<dcr-logs-ingestion-endpoint>", credential=cred)
client.upload(rule_id="<dcr-immutable-id>", stream_name="Custom-PipelineMetrics",
              logs=[{"TimeGenerated": "2026-12-22T10:00:00Z", "Pipeline": "orders", "RowsRejected": 42}])
```
- La bibliothèque open source **spark-monitoring** (Log4j et métriques Dropwizard vers Log Analytics, tables `SparkMetric_CL`, `SparkLoggingEvent_CL`, `SparkListenerEvent_CL`) a longtemps été la réponse de l'Architecture Center. Ces pages ne sont plus publiées : c'est un chemin legacy (à vérifier).

## Tableaux de comparaison / de décision
| L'énoncé dit… | Réponse |
|---|---|
| « Centraliser l'audit de 20 workspaces dans Log Analytics et alerter avec Azure Monitor » | Diagnostic setting sur chaque workspace → un seul workspace Log Analytics (Azure Policy pour l'imposer) |
| « Envoyer l'audit en continu vers un SIEM tiers » | Diagnostic setting → **Event Hubs** |
| « Garder l'audit 5 ans au moindre coût » | Diagnostic setting → **Storage** + lifecycle management |
| « Requêter l'audit en SQL dans Databricks, événements du compte inclus » | `system.access.audit` |
| « Le texte des requêtes SQL exécutées doit être audité » | Verbose audit logs |
| « Lire les stdout et log4j d'un job compute déjà arrêté » | Compute log delivery vers un volume UC, configurée avant le run |
| « Le menu Diagnostic settings refuse d'enregistrer » | Plan Premium ? Fournisseur `microsoft.insights` enregistré ? Rôle Owner ou Contributor ? |
| « Compteur métier calculé dans un notebook, à afficher dans Azure Monitor » | Logs Ingestion API vers une table `_CL` |
| « Qui a créé ou supprimé le workspace Azure Databricks » | Activity log Azure (plan de contrôle ARM) |

| Critère | Diagnostic settings → Log Analytics | `system.access.audit` |
|---|---|---|
| Langage | KQL | SQL |
| Événements du compte | Non | Oui |
| Couverture | Sous-ensemble des services | Tous les services listés dans la référence |
| Latence | ~15 min typique | Selon la table système |
| Alertes | Azure Monitor (action groups) | Alertes SQL Databricks |
| Coût | Ingestion et rétention Log Analytics | Inclus dans la plateforme |
| Corrélation avec d'autres ressources Azure | **Oui** | Non |

## Pièges d'examen
- Chercher les diagnostic settings sur un workspace **Standard** : il faut le plan Premium.
- Croire que le diagnostic setting envoie les **logs Spark** (stdout, log4j) : il envoie l'audit. Les logs Spark passent par la compute log delivery.
- Attendre les événements **de niveau compte** dans Log Analytics : ils n'y sont pas, il faut `system.access.audit`.
- Traiter `RequestParams` comme un objet : c'est une chaîne, il faut `parse_json()`.
- Compter les échecs avec `runFailed` sans filtrer : il inclut les annulations, et un run multi-tâches peut produire plusieurs lignes.
- Choisir Storage pour du « streaming » vers un SIEM : c'est **Event Hubs**.
- Croire que la livraison est temps réel : 15 minutes typiques, sans garantie.
- Activer les verbose audit logs sans mesurer le volume : coût d'ingestion et données sensibles.
- Écrire des logs applicatifs dans `DatabricksJobs` : la table n'accepte pas l'ingestion, il faut une table `_CL`.
- Mettre en plan **Basic** la table sur laquelle on veut une alerte riche.

## Questions flash
1. Quel plan Azure Databricks exige le diagnostic setting ?
<details><summary>Réponse</summary>

Le plan Premium.
</details>

2. Quelles sont les trois destinations d'un diagnostic setting ?
<details><summary>Réponse</summary>

Log Analytics workspace, compte de stockage (archivage) et Event Hubs (streaming vers un SIEM ou un outil tiers).
</details>

3. Dans quelle table arrivent les événements de la catégorie `jobs` ?
<details><summary>Réponse</summary>

`DatabricksJobs`.
</details>

4. Quel délai de livraison annonce la doc ?
<details><summary>Réponse</summary>

En général moins de 15 minutes après l'événement, sans garantie.
</details>

5. Qui apparaît comme auteur d'un autoscaling ou d'un run planifié ?
<details><summary>Réponse</summary>

`System-User`.
</details>

6. Comment lire `jobId` dans `RequestParams` en KQL ?
<details><summary>Réponse</summary>

`extend p = parse_json(RequestParams) | project tostring(p.jobId)`.
</details>

7. Quels événements ajoutent les verbose audit logs ?
<details><summary>Réponse</summary>

`runCommand` (services `notebook` et `jobs`), `commandSubmit` et `commandFinish` (`databrickssql`), avec le texte de la commande.
</details>

8. Toutes les combien de minutes la compute log delivery livre-t-elle les logs ?
<details><summary>Réponse</summary>

Toutes les 5 minutes, avec un archivage horaire ; destination recommandée : un volume UC.
</details>

9. Quelle source Databricks recommande-t-elle pour l'audit, plutôt qu'un export ?
<details><summary>Réponse</summary>

La table système `system.access.audit`, qui contient aussi les événements du compte.
</details>

10. Quel rôle faut-il pour envoyer des logs custom via la Logs Ingestion API ?
<details><summary>Réponse</summary>

**Monitoring Metrics Publisher** sur la data collection rule, attribué à l'identité qui appelle l'API.
</details>

## Points non confirmés
- La référence Azure Monitor liste une catégorie `ClusterPolicies`, alors que la référence d'audit Databricks dit que les événements de cluster policies ne passent pas par les diagnostic settings (à vérifier).
- La table de destination des catégories sans table dédiée n'est pas précisée (à vérifier).
- Les valeurs exactes de `jobTerminalState` dans `runFailed` ne sont pas listées dans la référence (à vérifier sur des données réelles).
- Statut actuel de la bibliothèque spark-monitoring (à vérifier sur son dépôt GitHub).

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/audit-log-delivery — Premium, portail, PowerShell, CLI, REST, 15 min, `System-User`, troncature à 100 Ko, recommandation de `system.access.audit`
- https://learn.microsoft.com/en-us/azure/azure-monitor/reference/supported-logs/microsoft-databricks-workspaces-logs — catégories, tables `Databricks*`, plan Basic
- https://learn.microsoft.com/en-us/azure/azure-monitor/reference/tables/databricksjobs — colonnes de `DatabricksJobs`, pas d'ingestion API
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/audit-logs — actions `jobs` et `clusters`, services absents des diagnostic settings, pas d'événements de compte
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/verbose-logs — activation et événements des verbose audit logs
- https://learn.microsoft.com/en-us/azure/databricks/compute/configure — compute log delivery (5 min, volumes, permissions)
- https://learn.microsoft.com/en-us/azure/azure-monitor/logs/logs-ingestion-api-overview — Logs Ingestion API, DCR, `_CL`, Monitoring Metrics Publisher
- https://techcommunity.microsoft.com/blog/analyticsonazure/end-to-end-observability-for-azure-databricks-from-infrastructure-to-internal-ap/4475692 — couches d'observabilité Azure Databricks (déc. 2025)
