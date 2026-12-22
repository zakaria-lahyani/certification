# Alertes Azure Monitor pour Azure Databricks — DP-750
> Fiche détaillée du sujet « Alertes Azure Monitor » de [06 — Supervision, dépannage et optimisation](../06-supervision-optimisation.md). Objectif(s) officiel(s) : **Configure alerts by using Azure Monitor**.

## L'essentiel en 5 lignes
- Principe : pour Databricks, l'alerte Azure Monitor type est une **log search alert** (KQL) sur les tables `Databricks*` remplies par le diagnostic setting, reliée à un **action group**.
- Autres alertes utiles : **activity log alert** (suppression ou modification de la ressource), **Service Health**, **budget** Cost Management, **metric alert** sur ADF (*Failed pipeline runs*).
- Réglages clés : fréquence (1 min à 24 h), fenêtre, mesure (lignes ou colonne numérique), dimensions (6 au plus), sévérité Sev0 à Sev4, auto-résolution.
- Latence : livraison des logs (~15 min) plus fréquence d'évaluation. Pour être prévenu tout de suite d'un échec de job, la **notification native** du job est plus rapide.
- Azure Monitor quand l'équipe d'exploitation vit dans Azure (action groups, ITSM, astreinte) ; alerte SQL Databricks quand la condition porte sur des **données**.

## Quel signal, quel type d'alerte ?
| Ce qu'on veut savoir | Signal | Type d'alerte Azure Monitor |
|---|---|---|
| Un job ou une tâche a échoué | `DatabricksJobs`, `ActionName == "runFailed"` | **Log search alert** |
| Un compute a été arrêté pour une cause anormale, ou redémarré | `DatabricksClusters` (`*Result`, `clusterTerminationReasonCode`, `restart`) | Log search alert |
| Quelqu'un a modifié des droits UC ou lu un secret | `DatabricksUnityCatalog`, `DatabricksSecrets` | Log search alert |
| Le workspace Azure Databricks a été supprimé ou modifié (ARM) | Activity log, `Microsoft.Databricks/workspaces/delete` | **Activity log alert** (stateless) |
| Incident Azure Databricks dans ma région | Service Health | Activity log alert Service Health |
| Le pipeline ADF qui lance Databricks a échoué | Métrique ADF *Failed pipeline runs* | **Metric alert** (> 0) |
| La facture Azure du groupe de ressources dépasse 80 % du budget | Cost Management | **Budget** + action group |
| Un compteur métier poussé par un notebook dépasse un seuil | Table custom `_CL` (Logs Ingestion API) | Log search alert (mesure sur une colonne numérique) |

- La ressource `Microsoft.Databricks/workspaces` ne semble pas exposer de **métriques de plateforme** Azure Monitor (l'index des métriques n'en liste pas, à vérifier). On ne fait donc pas de metric alert « CPU du cluster » dans Azure Monitor : on lit l'onglet Metrics ou `system.compute.node_timeline`, ou on alerte sur des logs.

## Les briques d'une règle d'alerte
| Brique | Rôle | Point DP-750 |
|---|---|---|
| **Scope** | Ressource surveillée | Pour une log search alert : le **Log Analytics workspace** (ou la ressource Databricks, en requête centrée ressource) |
| **Condition** | Signal + logique | Requête KQL, mesure, agrégation, seuil |
| **Actions** | **Action groups** | Email, SMS, push, voix, webhook, Logic App, Function, runbook, ITSM ; jusqu'à 5 par règle |
| **Details** | Sévérité, nom, identité | Sev0 (critique) à Sev4 (verbose) ; managed identity recommandée |
| **Alert processing rules** | Couper ou ajouter des actions | Suppression pendant une maintenance planifiée du workspace |

## Configurer une log search alert
1. Portail : **Monitor** → **Alerts** → **+ Create** → **Alert rule**, ou depuis le Log Analytics workspace.
2. **Scope** : le Log Analytics workspace qui reçoit les logs Databricks.
3. **Condition** : signal **Custom log search**, écrire la requête KQL, **Run**, puis **Continue Editing Alert**.
4. **Measurement** :
   - **Measure** : *Table rows* (compter des événements) ou une **colonne numérique** (par exemple des lignes rejetées) ;
   - **Aggregation type** : Total, Average, Minimum, Maximum ;
   - **Aggregation granularity** (fenêtre) : par défaut, la règle compte les résultats des **5 dernières minutes**.
5. **Split by dimensions** (facultatif) : jusqu'à **6** colonnes string ou numériques (par exemple `JobId`). Chaque combinaison devient une alerte distincte, **facturée à part**. Éviter les dimensions volatiles (`RunId`, timestamps), qui créent une nouvelle alerte à chaque évaluation et contournent le *mute*.
6. **Alert logic** : seuil **statique** ou **dynamique** (sensibilité High, Medium par défaut, Low), opérateur, **Frequency of evaluation** de **1 minute à 1 jour**.
7. **Advanced options** : *Number of violations* sur une période d'évaluation (la requête doit renvoyer une colonne datetime) ; *Override query time range*, plafonné à **2 jours** (un `ago(7d)` ne lit que 48 h).
8. **Actions** : choisir ou créer l'action group ; objet d'email personnalisable.
9. **Details** : groupe de ressources, **Severity**, nom (pas de `;` si la règle a une identité), région, **identité**, puis les options :
   - **Automatically resolve alerts** (stateful) ;
   - **Mute actions** pendant une durée ;
   - **Custom properties** : ajoutées au payload webhook, Logic App ou Function, pas aux emails.
10. **Review + create**.

### Contraintes des requêtes d'alerte
- Pas de `bag_unpack()`, `pivot()`, `narrow()` ; `ago()` seulement avec un littéral de durée ; `AggregatedValue` est réservé ; 64 Ko au plus pour les propriétés de la règle.
- Fréquence de **1 minute** impossible si la table est vide, ou si la requête utilise `search`, `union`, `take`, `ingestion_time()` ou `adx`.
- Définir les clauses de temps relatives **dans** la requête, pas dans une fonction appelée.

### Identité et permissions
- Créer la règle : lecture sur la cible, écriture sur le groupe de ressources de la règle, lecture sur l'action group.
- Identité de la règle : **None** (droits du dernier éditeur, au moment de l'édition), **system-assigned** ou **user-assigned managed identity**. L'identité doit être **Reader** sur chaque Log Analytics workspace interrogé.
- Avec *None*, si le dernier éditeur perd ses droits, l'alerte peut ne plus se déclencher : préférer une managed identity.

### Stateful ou stateless : prévenu une fois ou à chaque échec ?
| Réglage | Comportement | Cas Databricks |
|---|---|---|
| **Automatically resolve** activé (stateful, défaut de la CLI) | Une alerte *Fired* ne renotifie pas tant qu'elle n'est pas résolue. Résolution : 10 min sans condition à 1 min de fréquence ; 3 périodes de 5 à 15 min ; 2 périodes de 15 min à 11 h ; 1 période de 11 à 12 h ; pas de stateful au-delà de 12 h | « Prévenir quand le taux d'échec est anormal, puis quand il redevient normal » |
| Désactivé (stateless, `--auto-mitigate false`) | Chaque évaluation qui remplit la condition déclenche une alerte | « Prévenir à **chaque** run en échec » |
| **Mute actions** | Pas de nouvelle action pendant la durée choisie après un déclenchement | Éviter une rafale d'emails pendant un incident |

### En ligne de commande
```bash
LAW_ID=$(az monitor log-analytics workspace show -g rg-ops -n law-ops --query id -o tsv)

az monitor action-group create -g rg-ops -n ag-data-oncall --short-name dataops \
  --action email oncall dataops@contoso.com

AG_ID=$(az monitor action-group show -g rg-ops -n ag-data-oncall --query id -o tsv)

az monitor scheduled-query create -g rg-ops -n dbx-job-failed \
  --scopes "$LAW_ID" \
  --condition "count 'Failures' > 0" \
  --condition-query Failures="DatabricksJobs | where ActionName == 'runFailed'" \
  --evaluation-frequency 5m --window-size 15m \
  --severity 1 --auto-mitigate false \
  --action-groups "$AG_ID" \
  --description "Run Databricks en échec ou annulé"
```
- `az monitor scheduled-query` est une **extension** de l'Azure CLI (installée au premier usage). Défauts : `--evaluation-frequency 5m`, `--window-size 5m`, `--severity 2`, `--auto-mitigate true`.
- `--condition` suit la forme `{avg|min|max|total|count} ["colonne" from] 'placeholder' opérateur seuil [where dimension includes valeur] [at least N violations out of M aggregated points]`.
- Fenêtre plus large que la fréquence : la livraison des diagnostic logs prend souvent jusqu'à 15 minutes. Une fenêtre trop courte risque de rater des événements arrivés en retard (à vérifier selon la latence observée).

### Activity log alert sur la ressource
```bash
SUB=/subscriptions/$(az account show --query id -o tsv)
az monitor activity-log alert create -n dbx-workspace-deleted -g rg-ops --scope $SUB \
  --condition category=Administrative and operationName=Microsoft.Databricks/workspaces/delete \
  --action-group "$AG_ID" --description "Suppression d'un workspace Azure Databricks"
```
- Toujours **stateless** : l'alerte reste *Fired* jusqu'à ce qu'on la ferme.
- Ne voit que le **plan de contrôle ARM** : elle ne voit pas un job qui échoue dans le workspace.

## Requêtes d'alerte types
Une requête d'alerte renvoie soit des **lignes** (mesure *Table rows*), soit une **colonne numérique** à agréger. Les noms de colonnes de `RequestParams` sont ceux de la fiche [Log Analytics](04-log-analytics.md).

```kusto
// 1. Une alerte par job en échec : dimension JobId (Split by dimensions)
DatabricksJobs
| where ActionName == "runFailed"
| extend JobId = tostring(parse_json(RequestParams).jobId)
| project TimeGenerated, JobId
```
```kusto
// 2. Lectures de secrets par une identité inattendue
DatabricksSecrets
| where ActionName == "getSecret"
| extend Who = tostring(parse_json(Identity).email)
| where Who !endswith "@contoso.com"
```
```kusto
// 3. Compteur métier poussé par un notebook (table custom de la Logs Ingestion API)
PipelineMetrics_CL
| project TimeGenerated, Pipeline, RowsRejected
```
- Requête 1 : mesure *Table rows*, agrégation *Count*, seuil `> 0`, dimension `JobId`.
- Requête 2 : mesure *Table rows*, seuil `> 0`. Le domaine `contoso.com` est un exemple.
- Requête 3 : mesure sur la colonne `RowsRejected`, agrégation *Total*, dimension `Pipeline`, seuil `> 1000` par exemple.
- Le nom exact de l'action de lecture d'un secret dans `DatabricksSecrets` est à contrôler sur vos données (à vérifier).

## États d'une alerte et dépannage
- Deux notions distinctes :
  - la **condition de surveillance** (*monitor condition*) : *Fired*, puis *Resolved* si la règle est stateful et que la condition disparaît ;
  - l'**état** géré par l'équipe (*user response*) : *New*, *Acknowledged*, *Closed*.
- Une alerte stateless reste *Fired* : c'est l'équipe qui la passe en *Closed*.

Checklist quand une log search alert ne se déclenche pas :
1. Le **diagnostic setting** envoie-t-il la bonne catégorie vers le **bon** Log Analytics workspace ?
2. La requête renvoie-t-elle des lignes dans **Logs** sur la même fenêtre ? Penser aux ~15 min de livraison.
3. La **fenêtre** est-elle plus large que la fréquence pour absorber le retard ?
4. L'**identité** de la règle est-elle Reader sur le workspace ? Avec *None*, le dernier éditeur a-t-il encore ses droits ?
5. La règle est-elle **stateful** et déjà *Fired* (pas de nouvelle notification avant résolution) ?
6. Une **alert processing rule** ou un *mute* retire-t-il les actions ?
7. L'action group est-il correct (adresse, webhook) ?

## Azure Monitor ou alerte native Databricks ?
| Besoin | Meilleur choix | Pourquoi |
|---|---|---|
| Prévenir le propriétaire dès qu'un job échoue | **Notification du job** (`on_failure`, email, Teams, webhook) | Immédiat, sans diagnostic setting |
| Prévenir à chaque retry d'une tâche | Notification **de tâche** | Celles du job ne partent pas à chaque retry |
| Prévenir si un run dure trop, sans l'arrêter | **Health rule** `RUN_DURATION_SECONDS` | Natif, ne tue pas le run |
| Condition sur des **données** (KPI, lignes rejetées, coût en DBU) | **Alerte SQL** Databricks | La donnée est dans une table UC |
| Incident vers l'outil ITSM et l'astreinte de l'équipe Azure | **Azure Monitor** + action group (ITSM, webhook, Logic App) | Processus d'exploitation centralisé |
| Corréler les échecs Databricks avec ADF, Event Hubs, le stockage | **Azure Monitor** (Log Analytics commun) | Un seul langage (KQL), un seul workspace |
| Modification de droits UC à signaler à la sécurité, qui utilise Sentinel | Diagnostic setting + log search alert (ou Sentinel) | Le SOC travaille dans Azure |
| Dépassement de budget Databricks au prix catalogue | Budget Databricks | En $ catalogue, filtré par tags |
| Dépassement de la facture Azure réelle (DBU + VM) | Budget Cost Management + action group | Inclut l'infrastructure |
| Couper les alertes pendant la maintenance du week-end | **Alert processing rule** de suppression | Les règles restent actives, les actions sont retirées |

## Tableaux de comparaison / de décision
| L'énoncé dit… | Réponse |
|---|---|
| « Alerte Azure Monitor quand un job Databricks échoue » | Diagnostic setting `jobs` → Log Analytics, log search alert sur `DatabricksJobs` `runFailed`, action group |
| « Un email par échec, même s'il y en a trois en dix minutes » | Log search alert **stateless** (`--auto-mitigate false`) |
| « Une alerte par job, pas une alerte globale » | **Split by dimensions** sur `JobId` |
| « L'alerte ne se déclenche jamais alors que la requête renvoie des lignes dans Logs » | Vérifier la fenêtre et la latence, l'identité (Reader sur le workspace), les opérateurs interdits |
| « Être prévenu si quelqu'un supprime le workspace » | Activity log alert `Microsoft.Databricks/workspaces/delete` |
| « Pas d'alerte pendant la fenêtre de maintenance » | Alert processing rule (suppression) |
| « Payload webhook enrichi avec le nom de l'environnement » | Custom properties de la règle |
| « Alerte sur une table Log Analytics en plan Basic » | Possibilités limitées : garder le plan Analytics pour les tables surveillées |
| « Alerte sur la CPU d'un cluster Databricks dans Azure Monitor » | Pas de métrique de plateforme : onglet Metrics, `node_timeline` ou logs |

## Pièges d'examen
- Créer une **metric alert** sur le workspace Databricks pour un échec de job : le signal est dans les **logs**.
- Oublier le **diagnostic setting** : sans lui, les tables `Databricks*` sont vides et la log search alert ne voit rien.
- Attendre une alerte Azure Monitor « temps réel » : livraison jusqu'à ~15 min, plus la fréquence.
- Laisser l'alerte **stateful** pour « un email par échec » : après le premier déclenchement, rien jusqu'à la résolution.
- Utiliser `RunId` comme dimension : alerte nouvelle à chaque évaluation, coût et bruit.
- Mettre un `ago(7d)` dans la requête : la fenêtre est plafonnée à 2 jours.
- Croire qu'une **activity log alert** voit les runs de jobs : elle ne voit que les opérations ARM.
- Croire qu'un **budget** arrête les clusters : il notifie ; l'arrêt demande un runbook ou une Logic App dans l'action group.
- Répondre « Azure Monitor » pour une condition sur une table Delta (KPI, qualité) : c'est l'alerte SQL Databricks.
- Utiliser une alert processing rule pour **supprimer** l'alerte elle-même : elle retire seulement les actions.

## Questions flash
1. Quel type d'alerte Azure Monitor détecte un job Databricks en échec ?
<details><summary>Réponse</summary>

Une log search alert (KQL) sur `DatabricksJobs`, `ActionName == "runFailed"`, après avoir activé le diagnostic setting `jobs` vers Log Analytics.
</details>

2. Quelle plage de fréquence accepte une log search alert ?
<details><summary>Réponse</summary>

De 1 minute à 1 jour (24 h).
</details>

3. Combien de dimensions au plus peut-on utiliser pour séparer les alertes ?
<details><summary>Réponse</summary>

Six, de type string ou numérique.
</details>

4. Quelle durée de données une règle peut-elle lire au maximum ?
<details><summary>Réponse</summary>

Deux jours : même avec `ago(7d)` dans la requête, l'évaluation ne lit que 48 h.
</details>

5. Comment recevoir une notification à chaque échec, sans regroupement ?
<details><summary>Réponse</summary>

Désactiver l'auto-résolution (règle stateless, `--auto-mitigate false`).
</details>

6. Quelles sont les sévérités possibles et la valeur par défaut de la CLI ?
<details><summary>Réponse</summary>

Sev0 (critique) à Sev4 (verbose) ; `--severity 2` par défaut.
</details>

7. Pourquoi associer une managed identity à une log search alert ?
<details><summary>Réponse</summary>

Sans identité, la règle prend les droits du dernier éditeur au moment de l'édition ; avec une managed identity Reader sur le workspace, les droits sont explicites et stables.
</details>

8. Comment être prévenu de la suppression du workspace Azure Databricks ?
<details><summary>Réponse</summary>

Activity log alert sur `Microsoft.Databricks/workspaces/delete` (catégorie Administrative), stateless.
</details>

9. Quelle alerte ADF signale l'échec d'un pipeline qui orchestre Databricks ?
<details><summary>Réponse</summary>

Une metric alert sur *Failed pipeline runs* > 0, avec un action group.
</details>

10. Dans quel cas préférer une notification native du job à Azure Monitor ?
<details><summary>Réponse</summary>

Pour prévenir vite le propriétaire d'un échec : pas de diagnostic setting, pas de latence de livraison des logs.
</details>

## Points non confirmés
- Absence de métriques de plateforme Azure Monitor pour `Microsoft.Databricks/workspaces` : déduite de l'index des métriques (à vérifier).
- Nom exact de l'action de lecture d'un secret (`getSecret`) dans `DatabricksSecrets` (à vérifier).
- Comportement des log search alerts face à la latence de livraison des diagnostic logs Databricks (à vérifier en pratique ; d'où la fenêtre plus large que la fréquence).

## Sources
- https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-create-log-alert-rule — assistant, mesure, dimensions (6), fréquence 1 min à 1 jour, limites 1 min, 2 jours, identité, stateful, mute, custom properties
- https://learn.microsoft.com/en-us/cli/azure/monitor/scheduled-query — `az monitor scheduled-query create` (extension), format de `--condition`, défauts
- https://learn.microsoft.com/en-us/azure/azure-monitor/reference/tables/databricksjobs — colonnes de `DatabricksJobs`
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/audit-logs — `runFailed` (échec ou annulation), événements `clusters`
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/audit-log-delivery — latence de 15 min des diagnostic logs
- https://learn.microsoft.com/en-us/azure/data-factory/monitor-data-factory — alerte *Failed pipeline runs*, 45 jours, requêtes KQL ADF
- https://learn.microsoft.com/en-us/azure/databricks/jobs/notifications — notifications natives des jobs et des tâches
