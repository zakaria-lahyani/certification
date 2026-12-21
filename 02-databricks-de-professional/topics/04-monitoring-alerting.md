# 4. Monitoring and Alerting — 10 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md)

~6 questions. Réflexe : **une donnée gouvernée et requêtable en SQL** (table système, event log publié dans UC) bat toujours un export, un log téléchargé, la Spark UI ou un PDF.

## Fiches détaillées par sujet
- [Tables système](04-monitoring-alerting/01-tables-systeme.md) — accès, latence, billing × list_prices et usage policies, compute, audit et lineage, timelines Lakeflow, query history, streaming
- [REST API, CLI et SDK](04-monitoring-alerting/02-api-cli-sdk.md) — runs/list et runs/get, get-output du run de tâche, `status` vs `state`, vocabulaire des états, événements et updates de pipelines
- [Event log des pipelines](04-monitoring-alerting/03-event-log.md) — TVF `event_log()`, publication dans UC, `pipeline_events`, `flow_progress.data_quality`, `update_progress`, `user_action`, event hooks
- [Alertes SQL](04-monitoring-alerting/04-alertes-sql.md) — requête, condition, planning, états, run-as, 7 signaux, metric views, anomaly detection et data profiling, tâche d'alerte + If/else
- [Jobs UI](04-monitoring-alerting/05-jobs-ui.md) — matrix view et onglet Runs (60 jours), Timeline, phases de durée, Metrics streaming, health rules, notifications, timeout

## Ce qu'il faut maîtriser

### 0. Besoin de monitoring → outil
| Besoin | Outil | Pourquoi pas l'autre |
|---|---|---|
| Coût en $ par job, warehouse, tag, équipe, mois | `system.billing.usage` ⨝ `system.billing.list_prices` (ou `system.billing.cost`, Beta) | Spark UI, logs du driver et PDF de facturation ne sont ni gouvernés ni requêtables |
| Coût du **serverless** par équipe ou projet | `billing.usage` : `custom_tags` + `usage_metadata.usage_policy_id` (usage policies) | Pas de cluster à taguer en serverless |
| Taux d'échec, durées, retries sur 3–12 mois | `system.lakeflow.job_run_timeline` / `job_task_run_timeline` | L'UI des runs ne garde que **60 jours** |
| État d'un run **maintenant**, dans un script ou un pipeline CI | Jobs API 2.2 (`runs/get`), CLI `databricks jobs get-run`, SDK `w.jobs.get_run` | Les tables système ont de la latence (pas de temps réel) |
| Sortie ou erreur d'une tâche | `runs/get-output` (CLI `get-run-output`) | `runs/get` ne renvoie que les métadonnées |
| Qualité des données d'un pipeline (expectations) | Event log : `flow_progress` → `details:flow_progress.data_quality` | La Spark UI n'a pas ces métriques |
| Événements de tous les pipelines du compte | `system.lakeflow.pipeline_events` | `event_log()` ne voit qu'un pipeline à la fois |
| Qui a changé un grant, qui a lu une table | `system.access.audit` (Public Preview) | — |
| D'où vient et où va une table | `system.access.table_lineage` / `column_lineage` | — |
| Requêtes lentes, spill, file d'attente des warehouses | `system.query.history` | — |
| Démarrages et scaling des SQL warehouses | `system.compute.warehouse_events` | `compute.clusters` ne couvre pas les warehouses |
| CPU et mémoire des nœuds (compute **classique**) | `system.compute.node_timeline` | Ne couvre ni le serverless ni les warehouses |
| Être **notifié** quand un seuil SQL est franchi | **Databricks SQL alert** (« Lakehouse alert ») | Un notebook qui interroge l'API en boucle |
| Fraîcheur et volume anormaux sur des centaines de tables | **Anomaly detection** (data quality monitoring, niveau schéma) | Écrire une alerte par table |
| Distribution et drift d'une table ou d'un modèle | **Data profiling** (ex-Lakehouse Monitoring) + alerte sur `_profile_metrics` / `_drift_metrics` | — |
| Job trop long, backlog streaming trop élevé | **Health rules** du job + notifications | `timeout_seconds` arrête le run |
| Brancher la suite d'un job sur une condition de données | **Tâche d'alerte SQL** + If/else | — |

### 1. Tables système (`system.*`)
**Accès et fonctionnement**
- Exigent **Unity Catalog** (au moins un workspace UC). Elles sont lisibles depuis n'importe quel workspace UC et contiennent les données de **tous les workspaces du compte dans la même région**. Les tables *globales* (billing, `workspaces_latest`…) couvrent toutes les régions.
- Par défaut, **seuls les account admins** y ont accès. Un metastore admin qui n'est pas account admin n'y a **pas** accès.
- Pour accorder l'accès, il faut être account admin **et**, en plus, metastore admin ou titulaire de `MANAGE` sur le catalogue `system` ou sur le schéma. Le lecteur a besoin de `USE CATALOG` sur `system`, `USE SCHEMA` sur le schéma et `SELECT` sur la table ou le schéma.
- Vues **`*_by_principal`** (ex. `system.compute_by_principal.warehouses`) : chaque utilisateur ne voit que les lignes de ses objets (ex. **CAN MONITOR** ou plus sur le warehouse). Elles demandent DBR 19+ sur du compute compatible ABAC.
- **Pas de temps réel** : billing arrive en général sous **12 h**, `query.history`, `warehouse_events` et les évaluations d'alertes sous **1 h**.
- On peut les lire en streaming (DBR 16.4+), avec `skipChangeCommits = true`. Le `VACUUM` y est de 7 jours : un stream qui prend plus de 7 jours de retard casse.
- Des colonnes peuvent apparaître à tout moment : activer l'évolution de schéma si on les copie ailleurs.

**Catalogue à connaître** (statuts et rétention : index des tables système, déc. 2026)

| Table | Statut | Rétention | Contenu |
|---|---|---|---|
| `system.billing.usage` | GA | Indéfinie | Consommation horaire (DBU…) par SKU, avec ids et tags |
| `system.billing.list_prices` | GA | Indéfinie | Historique des prix catalogue par SKU |
| `system.billing.cost` | **Beta** | Indéfinie | Coûts **précalculés**, y compris les add-ons |
| `system.compute.clusters` | GA | Indéfinie | Config des clusters classiques (SCD2, `change_time`) |
| `system.compute.node_types` | GA | Indéfinie | Types de nœuds : cœurs, mémoire, GPU |
| `system.compute.node_timeline` | GA | 395 j | CPU, mémoire, réseau **par nœud et par minute** (classique) |
| `system.compute.warehouses` | GA | 395 j | Config des SQL warehouses (une ligne par changement) |
| `system.compute.warehouse_events` | GA | 395 j | `STARTING`, `RUNNING`, `SCALED_UP`, `SCALED_DOWN`, `STOPPING`, `STOPPED` + `cluster_count` |
| `system.access.audit` | **Public Preview** | 395 j | Journal d'audit (workspace et compte) |
| `system.access.table_lineage` / `column_lineage` | GA | 395 j | Lineage source → cible, entité (`JOB`, `PIPELINE`, `NOTEBOOK`…) |
| `system.lakeflow.jobs` / `job_tasks` | GA | 395 j | Définitions des jobs et tâches (SCD2) |
| `system.lakeflow.job_run_timeline` / `job_task_run_timeline` | GA | 395 j | Runs découpés par heure, `result_state`, `termination_code` |
| `system.lakeflow.pipelines` | GA | Indéfinie | Définitions des pipelines (SCD2) |
| `system.lakeflow.pipeline_update_timeline` | GA | 395 j | Updates des pipelines : `COMPLETED`, `FAILED`, `CANCELED` |
| `system.lakeflow.pipeline_events` | GA selon l'index (la page de la table ne précise pas) | 395 j | Event log de **tous** les pipelines (`details` en VARIANT) |
| `system.query.history` | GA | 395 j | Requêtes des warehouses, du serverless (notebooks, jobs) et des pipelines |
| `system.storage.predictive_optimization_operations_history` | GA | 395 j | Opérations de PO (OPTIMIZE, VACUUM, ANALYZE…) |
| `system.alert.alerts` / `alert_evaluation_history` | GA selon l'index (à vérifier : une traduction indique Public Preview) | 395 j | Config des alertes SQL / une ligne par évaluation |
| `system.data_quality_monitoring.table_results` | GA | 395 j | Résultats de l'anomaly detection |

- ⚠️ `system.compute.clusters` et `node_timeline` **ne contiennent ni le serverless ni les SQL warehouses**.
- L'ancien chemin `system.lakeflow_pipeline_events_preview.pipeline_events` renvoie encore les mêmes données, mais on utilise `system.lakeflow.pipeline_events`.

**`system.billing.usage` : colonnes clés**

| Colonne | Contenu |
|---|---|
| `usage_quantity` (+ `usage_unit`) | Quantité consommée, en général des **DBU** (négative sur une `RETRACTION`) |
| `sku_name` | SKU facturé : clé de jointure avec `list_prices` |
| `usage_date`, `usage_start_time`, `usage_end_time` | Fenêtre horaire. Filtrer sur `usage_date` pour aller vite |
| `usage_metadata` | Ids : `job_id`, `job_run_id`, `job_name`, `warehouse_id`, `cluster_id`, `dlt_pipeline_id`, `dlt_update_id`, `notebook_id`, `notebook_path`, `endpoint_name`, `usage_policy_id`… |
| `identity_metadata` | `run_as` (qui a exécuté), `owned_by` (propriétaire du warehouse ou du cluster), `created_by` |
| `custom_tags` | Tags du compute, du job ou hérités d'une **usage policy** serverless |
| `billing_origin_product` | `JOBS`, `DLT`, `SQL`, `ALL_PURPOSE`, `INTERACTIVE`, `MODEL_SERVING`, `PREDICTIVE_OPTIMIZATION`, `DATA_QUALITY_MONITORING`… |
| `product_features` | `is_serverless`, `is_photon`, `jobs_tier`, `sql_tier`, `dlt_tier`, `performance_target` |
| `record_type` | `ORIGINAL`, `RETRACTION`, `RESTATEMENT` : toujours **sommer**, les corrections s'annulent |

- **Serverless** : l'attribution passe par les **usage policies** (ex-*budget policies*). Les tags de la policy arrivent dans `custom_tags`, son id dans `usage_metadata.usage_policy_id`. `budget_policy_id` est déprécié.
- Compute classique : driver et workers du même type d'instance sont fusionnés dans un seul enregistrement. Pour séparer, joindre `cluster_id` à `compute.clusters` ou `node_timeline`.

```sql
-- Coût en $ par job, mois dernier (prix catalogue)
SELECT u.workspace_id, u.usage_metadata.job_id,
       SUM(u.usage_quantity * p.pricing.default) AS cost_usd
FROM system.billing.usage u
JOIN system.billing.list_prices p
  ON  u.sku_name = p.sku_name AND u.cloud = p.cloud
  AND u.usage_start_time >= p.price_start_time
  AND (p.price_end_time IS NULL OR u.usage_start_time < p.price_end_time)
WHERE u.usage_metadata.job_id IS NOT NULL
  AND p.currency_code = 'USD'
  AND u.usage_date >= date_trunc('month', add_months(current_date(), -1))
  AND u.usage_date <  date_trunc('month', current_date())
GROUP BY ALL ORDER BY cost_usd DESC LIMIT 10;
```
- Sans la condition sur la **fenêtre de prix**, chaque ligne d'usage est multipliée par tous les prix historiques du SKU : le coût est gonflé.
- `pricing.default` donne le prix catalogue. `pricing.effective_list.default` intègre les promotions. Pour le coût réel avec les add-ons : `system.billing.cost` (Beta).
- Pour le nom du job, prendre la **dernière version** dans `system.lakeflow.jobs` (table SCD2) :

```sql
-- Dernière version de chaque job, jobs supprimés exclus
SELECT * FROM system.lakeflow.jobs
QUALIFY ROW_NUMBER() OVER (PARTITION BY workspace_id, job_id ORDER BY change_time DESC) = 1
  AND delete_time IS NULL;   -- QUALIFY s'applique après la fenêtre : on filtre bien la dernière version
```

```sql
-- DBU serverless des 30 derniers jours par équipe (tag hérité de l'usage policy)
SELECT custom_tags['team'] AS team, SUM(usage_quantity) AS dbu
FROM system.billing.usage
WHERE product_features.is_serverless AND usage_unit = 'DBU'
  AND usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL ORDER BY dbu DESC;
```

```sql
-- Runs en échec des dernières 24 h (result_state n'est rempli que sur la dernière tranche horaire)
SELECT workspace_id, job_id, run_id, result_state, termination_code, period_end_time
FROM system.lakeflow.job_run_timeline
WHERE result_state IN ('FAILED', 'ERROR', 'TIMED_OUT')
  AND period_end_time >= current_timestamp() - INTERVAL 1 DAY;
```

```sql
-- Tâches les plus longues sur 7 jours (dans cette table, run_id = run de la tâche, job_run_id = run parent)
SELECT workspace_id, job_id, task_key, run_id,
       SUM(unix_timestamp(period_end_time) - unix_timestamp(period_start_time)) AS duration_s
FROM system.lakeflow.job_task_run_timeline
WHERE period_start_time >= current_timestamp() - INTERVAL 7 DAYS
GROUP BY ALL ORDER BY duration_s DESC LIMIT 20;
```

```sql
-- Audit : qui a modifié des permissions UC cette semaine ?
SELECT event_time, user_identity.email, source_ip_address, request_params, response.statusCode
FROM system.access.audit
WHERE service_name = 'unityCatalog' AND action_name = 'updatePermissions'
  AND event_date >= current_date() - INTERVAL 7 DAYS     -- filtrer sur event_date (plus rapide)
ORDER BY event_time DESC;
```

| `job_run_timeline` / `job_task_run_timeline` | À retenir |
|---|---|
| Découpage | Un run de plus d'une heure = **plusieurs lignes** avec le même `run_id`. Il faut agréger |
| `result_state` | `SUCCEEDED`, `FAILED`, `SKIPPED`, `CANCELLED`, `TIMED_OUT`, `ERROR`, `BLOCKED`, `NULL` sur les tranches intermédiaires |
| `termination_code` | `SUCCESS`, `DRIVER_ERROR`, `CLUSTER_ERROR`, `RUN_EXECUTION_ERROR`, `LIBRARY_INSTALLATION_ERROR`, `UNAUTHORIZED_ERROR`… |
| Retries | Chaque tentative ajoute une ligne avec un `result_state` non nul : retries = nombre − 1 |
| Colonnes de durée | Dans `job_run_timeline`, elles valent 0 pour les jobs multi-tâches : calculer à partir de `period_*` ou utiliser `job_task_run_timeline` |
| `run_type` | `JOB_RUN`, `SUBMIT_RUN` (runs ponctuels), `WORKFLOW_RUN` (lancé par `dbutils.notebook.run`) |

Audit : actions utiles (`service_name` / `action_name`)
- `unityCatalog` / `updatePermissions` (changement de grant), `getPermissions`, `getTable`, `generateTemporaryTableCredential` (permet de savoir **qui a lu quelle table**).
- `accounts` / `login`, `tokenLogin`, `samlLogin`, `oidcBrowserLogin`… (connexions).
- `clusters` / `create`, `edit`, `delete`, `resize`. `sqlPermissions` et `workspace` / `changeWorkspaceAcl` pour les ACL d'espace de travail.
- `response.statusCode` (≠ 200 = refusé ou en erreur). `workspace_id = 0` pour un événement de niveau compte.

### 2. REST API, CLI et SDK Python
| Besoin | REST (Jobs API **2.2**) | CLI | SDK Python (`WorkspaceClient`) |
|---|---|---|---|
| Lister les jobs | `GET /api/2.2/jobs/list` | `databricks jobs list --name x` | `w.jobs.list(name=...)` |
| Lister les runs | `GET /api/2.2/jobs/runs/list` | `databricks jobs list-runs --job-id 123 --completed-only` | `w.jobs.list_runs(job_id=123)` |
| Détail d'un run | `GET /api/2.2/jobs/runs/get?run_id=...` | `databricks jobs get-run 456 --include-history` | `w.jobs.get_run(456, include_history=True)` |
| Sortie d'une tâche | `GET /api/2.2/jobs/runs/get-output?run_id=...` | `databricks jobs get-run-output 789` | `w.jobs.get_run_output(789)` |
| Réparer / annuler | `POST .../runs/repair`, `.../runs/cancel` | `databricks jobs repair-run 456 --rerun-all-failed-tasks` | `w.jobs.repair_run(...)`, `w.jobs.cancel_run(...)` |
| Événements d'un pipeline | `GET /api/2.0/pipelines/{id}/events` | `databricks pipelines list-pipeline-events <id> --filter "level='ERROR'"` | `w.pipelines.list_pipeline_events(pipeline_id, filter=...)` |
| Updates d'un pipeline | `GET /api/2.0/pipelines/{id}/updates` | `databricks pipelines list-updates <id>`, `get-update <id> <update_id>` | `w.pipelines.list_updates(...)`, `get_update(...)` |
| État d'un pipeline | `GET /api/2.0/pipelines/{id}` | `databricks pipelines get <id>` | `w.pipelines.get(id)` |

- Option globale `-o json` sur la CLI, à combiner avec `jq` dans un script de CI.
- `runs/list` : `job_id`, `active_only` **ou** `completed_only` (pas les deux), `start_time_from` / `start_time_to` (ms UTC), `run_type`, `expand_tasks`. Pagination par `page_token` (`offset` est déprécié). `limit` vaut 20 par défaut, 25 au maximum. Le SDK pagine tout seul.
- `runs/get-output` : il faut l'id du **run de tâche** (dans `tasks[].run_id`), pas celui du run de job multi-tâches. Il renvoie au plus les **5 premiers Mo** de sortie, et les runs sont purgés après **60 jours**.
- Filtre des événements de pipeline : `level='ERROR'`, `level in ('ERROR','WARN')`, `timestamp > '...'`, combinables avec `AND`. Tri par défaut : timestamp décroissant.

**États dans l'API Jobs** (≠ tables système !)

| Champ | Valeurs |
|---|---|
| `status.state` (recommandé) | `BLOCKED`, `PENDING`, `QUEUED`, `RUNNING`, `TERMINATING`, `TERMINATED`, `WAITING` |
| `status.termination_details` | `code` (`SUCCESS`, `RUN_EXECUTION_ERROR`, `CLUSTER_ERROR`…) + `type` (`SUCCESS`, `INTERNAL_ERROR`, `CLIENT_ERROR`, `CLOUD_FAILURE`) |
| `state.life_cycle_state` (**déprécié**) | `PENDING`, `RUNNING`, `TERMINATING`, `TERMINATED`, `SKIPPED`, `INTERNAL_ERROR`, `BLOCKED`, `WAITING_FOR_RETRY`, `QUEUED` |
| `state.result_state` (**déprécié**) | `SUCCESS`, `FAILED`, `TIMEDOUT`, `CANCELED`, `UPSTREAM_FAILED`, `UPSTREAM_CANCELED`, `EXCLUDED`, `SUCCESS_WITH_FAILURES`, `MAXIMUM_CONCURRENT_RUNS_REACHED`, `DISABLED` |

- ⚠️ L'API écrit `SUCCESS` / `TIMEDOUT` / `CANCELED` ; les tables système écrivent `SUCCEEDED` / `TIMED_OUT` / `CANCELLED`.

```python
from databricks.sdk import WorkspaceClient
w = WorkspaceClient()                       # auth : profil ~/.databrickscfg, variables d'env ou notebook

for run in w.jobs.list_runs(job_id=123, completed_only=True):   # itérateur, pagination incluse
    print(run.run_id, run.status.state, run.status.termination_details, run.run_duration)

run = w.jobs.get_run(456, include_history=True)                 # + repair_history
for t in run.tasks:
    if t.status.termination_details and t.status.termination_details.code.value != "SUCCESS":
        print(t.task_key, w.jobs.get_run_output(t.run_id).error)  # sortie du run de TÂCHE

for ev in w.pipelines.list_pipeline_events(pipeline_id="<id>", filter="level='ERROR'"):
    print(ev.timestamp, ev.event_type, ev.message)
```
- Usage : contrôle **ponctuel** et immédiat (CI/CD, script de supervision externe, smoke test après un déploiement). Pour l'historique et l'analyse à l'échelle du compte, les **tables système** sont plus simples. Pour être prévenu, on utilise des **notifications ou des alertes**, pas du polling.

### 3. Event log des pipelines (Lakeflow Spark Declarative Pipelines)
- Chaque pipeline écrit un event log : progression, erreurs, lineage, **métriques de qualité**, backlog, autoscaling, actions des utilisateurs. La livraison est *best effort*.
- Par défaut, c'est une table Delta **cachée** (`event_log_{pipeline_id}`), invisible dans Catalog Explorer. Seul le **run-as** du pipeline peut la lire.

| Accès | Syntaxe | Qui |
|---|---|---|
| TVF | `SELECT * FROM event_log('<pipeline-id>')` ou `event_log(TABLE(cat.sch.ma_streaming_table))` | **Propriétaire** de la ST ou MV. Une vue sur `event_log()` n'est pas partageable |
| Publication dans UC | Pipeline → *Advanced settings* → publier l'event log (`"event_log": {"catalog", "schema", "name"}`) | Table UC normale. Créer une **vue** dessus, puis faire `GRANT SELECT` sur la vue |
| Compte entier | `system.lakeflow.pipeline_events` | Tous les pipelines de la région |

- ⚠️ Ne **jamais supprimer** l'event log publié, ni son catalogue ou son schéma : les updates suivants risquent d'échouer.
- Colonnes : `id`, `sequence`, `origin` (`pipeline_id`, `update_id`, `flow_name`, `dataset_name`…), `timestamp`, `message`, `level` (`INFO`, `WARN`, `ERROR`, `METRICS`), `maturity_level`, `error`, `details`, `event_type`.
- Avec `event_log()`, `details` est une chaîne JSON (accès avec `details:chemin`). Dans `system.lakeflow.pipeline_events`, c'est un **VARIANT** (accès avec `variant_get` ou `:`), et l'horodatage s'appelle `event_time`.

| `event_type` | Usage |
|---|---|
| `create_update` | Configuration complète au démarrage d'un update |
| `update_progress` | État de l'update : `QUEUED`, `CREATED`, `WAITING_FOR_RESOURCES`, `INITIALIZING`, `SETTING_UP_TABLES`, `RUNNING`, `COMPLETED`, `FAILED`, `CANCELED`… |
| `flow_progress` | État du flow + `metrics` (`num_output_rows`, `backlog_bytes`, `backlog_records`, `backlog_seconds`, `backlog_files`) + **`data_quality`** (`dropped_records`, `expectations`) |
| `flow_definition` / `dataset_definition` | Schéma, plan, `input_datasets` → `output_dataset` (**lineage**) |
| `planning_information` | Refresh incrémental ou complet d'une MV, et pourquoi |
| `user_action` | Qui a créé, démarré ou arrêté le pipeline (`details:user_action:user_name`) |
| `cluster_resources` / `autoscale` | Ressources et autoscaling (compute **classique** seulement) |
| `runtime_details`, `stream_progress`, `operation_progress`, `deprecation` | Version du runtime, progression des streams, fonctions dépréciées |

```sql
-- Qualité par expectation sur le dernier update (TVF)
WITH last_update AS (
  SELECT origin.update_id AS id FROM event_log('<pipeline-id>')
  WHERE event_type = 'create_update' ORDER BY timestamp DESC LIMIT 1
)
SELECT e.dataset, e.name, SUM(e.passed_records) AS ok, SUM(e.failed_records) AS ko
FROM (
  SELECT explode(from_json(details:flow_progress.data_quality.expectations,
         'array<struct<name:string,dataset:string,passed_records:bigint,failed_records:bigint>>')) AS e
  FROM event_log('<pipeline-id>')
  WHERE event_type = 'flow_progress' AND origin.update_id = (SELECT id FROM last_update)
) GROUP BY ALL;
```
```sql
-- Enregistrements supprimés (ON VIOLATION DROP ROW) et backlog, par flow
SELECT origin.flow_name,
       SUM(details:flow_progress.data_quality.dropped_records::bigint) AS dropped,
       MAX(details:flow_progress.metrics.backlog_bytes::bigint)        AS max_backlog_bytes
FROM event_log('<pipeline-id>')
WHERE event_type = 'flow_progress'
GROUP BY ALL;
```
- Expectation en *warn* : la ligne passe et est comptée dans `failed_records`. En *drop* : elle est aussi comptée dans `dropped_records`. En *fail* : l'update échoue (`update_progress` = `FAILED`, détail dans `error`).
- Santé des updates sur tout le compte : `system.lakeflow.pipeline_update_timeline` (`result_state`). Coût d'un pipeline : `billing.usage` filtré sur `usage_metadata.dlt_pipeline_id`.

### 4. Alertes : Databricks SQL alerts (« Lakehouse alerts » dans le guide)
- Le guide d'examen dit « Lakehouse alerts ». La documentation de déc. 2026 parle de **Databricks SQL alerts** (nouvelle version, API *alerts v2*), les anciennes étant les *legacy alerts*. (à vérifier) : aucune page officielle n'utilise l'appellation « Lakehouse alerts » ; c'est le même produit.
- Principe : une **requête SQL** exécutée **selon un planning** sur un **SQL warehouse**, puis une **condition** évaluée sur le résultat, puis des **notifications**.

| Élément | Détail |
|---|---|
| Requête | **Appartient à l'alerte** et s'écrit dans l'éditeur d'alerte. On ne réutilise pas une requête sauvegardée existante |
| Valeur testée | Première valeur d'une colonne, ou agrégat sur toutes les lignes (`SUM`, `AVG`…). L'agrégat enveloppe la requête dans une CTE |
| Condition | Opérateur (`>`, `<`, `=`…) + seuil. Plusieurs colonnes : on calcule un `CASE WHEN ... THEN 1 ELSE 0 END` dans la requête, puis on alerte sur 1 |
| Planning | Intervalle ou syntaxe **Quartz cron** |
| États | `OK`, `TRIGGERED`, `ERROR` (plus de `UNKNOWN` comme dans les legacy alerts) |
| Notifications | Utilisateurs ou **destinations** : email, Slack, Teams, PagerDuty, webhook. Option *notify on OK* (retour à la normale) et répétition tant que l'alerte n'est pas revenue à `OK` |
| Résultat vide | *Empty result state* configurable |
| Modèle | Sujet et corps personnalisés : `{{ALERT_STATUS}}`, `{{ALERT_NAME}}`, `{{QUERY_RESULT_VALUE}}`, `{{QUERY_RESULT_TABLE}}`… |
| Run as | Par défaut, le créateur. Peut être un **service principal** (rôle *Service Principal User* requis, et **CAN MANAGE** sur l'alerte pour changer le run-as) |
| Limites | 250 runs actifs simultanés par workspace par défaut. Au-delà, l'évaluation planifiée est **sautée** |
| Gouvernance | Partage et ownership (un workspace admin peut réassigner), versionnable dans un **Git folder** (cloné = planning en pause) |
| Historique | `system.alert.alerts` (config, SCD) et `system.alert.alert_evaluation_history` (`evaluated_state`, erreurs, notifications envoyées ou en échec, `job_id`/`task_key` si lancée par un job) |

**Les 7 signaux du programme**

| Signal | Source de la requête d'alerte | Exemple de condition |
|---|---|---|
| Métriques métier gouvernées | **Metric view UC** (nom complet), mesure via `MEASURE()` | CA de la semaine < 90 % de la semaine précédente |
| Qualité et anomalies | Event log (`flow_progress.data_quality`), `system.data_quality_monitoring.table_results`, tables `_profile_metrics` / `_drift_metrics` | `failed_records > 0`, table *stale*, `js_distance > 0.2` |
| Usage et coût | `system.billing.usage` ⨝ `list_prices` | Coût du jour > budget |
| Santé des warehouses et requêtes | `system.query.history` (durée, `waiting_at_capacity_duration_ms`, `execution_status = 'FAILED'`), `system.compute.warehouse_events` | p95 > 30 s, warehouse resté à 4 clusters |
| Audit et sécurité | `system.access.audit` | `updatePermissions` sur `prod`, rafale de `statusCode` 401/403 |
| Qualité des agents IA | Tables d'évaluation et de traces MLflow (scores des *scorers* en production) | Taux de réponses jugées correctes < 80 % |
| Branchement de job | **Tâche d'alerte SQL** dans Lakeflow Jobs | La suite du DAG dépend du résultat |

**Tâche d'alerte SQL dans un job**
- Elle exige une alerte SQL **nouvelle version** (pas de legacy), **CAN RUN** sur l'alerte et un SQL warehouse **serverless ou pro**.
- Champs : alerte, warehouse (sinon celui de l'alerte), *subscribers* (sinon ceux de l'alerte), paramètres (ex. `{{job.parameters.date}}`), seuil de durée, retries.
- La tâche est **Succeeded dès que l'évaluation a réussi, que la condition soit déclenchée ou non**. Elle n'échoue que sur une **erreur** d'évaluation (requête invalide, warehouse injoignable).
- Donc : pour brancher sur « déclenchée / non déclenchée », on utilise une tâche **If/else** sur la sortie de l'alerte. Les dépendances *Run if* ne servent que pour les échecs. Référence : `{{tasks.<alert_task>.output.alert_state}}` (valeurs `UNKNOWN`, `OK`, `TRIGGERED`, page des dynamic value references).
- La tâche évalue l'alerte **indépendamment** de son propre planning, qui n'est pas modifié.
- Dans un bundle, c'est la tâche *alert (v2)*.

**Data quality monitoring** (facturé en serverless, `billing_origin_product = 'DATA_QUALITY_MONITORING'` ; ne modifie jamais les tables)
- **Anomaly detection** : s'active d'un clic sur un **schéma** (ou jusqu'à 50 schémas depuis le catalogue), avec `MANAGE` sur le schéma. Pour chaque table, elle apprend un modèle de **fraîcheur** (commit anormalement en retard → *stale*) et de **complétude** (lignes des dernières 24 h sous la borne basse → *incomplete*). Résultats dans `system.data_quality_monitoring.table_results`. Option *Alerts* dans la boîte d'activation.
- **Data profiling** (ex-Lakehouse Monitoring) : profils *Snapshot*, *Time series* et *Inference* (journaux de requêtes de modèles). Produit `{schema}.{table}_profile_metrics` (`num_nulls`, `percent_null`…) et `{table}_drift_metrics` (`js_distance`, `ks_test`, `population_stability_index`… ; `drift_type` = `CONSECUTIVE` ou `BASELINE`), plus un **dashboard** généré. On alerte avec une alerte SQL sur ces tables.

### 5. Lakeflow Jobs : UI et API de suivi
**UI** (Jobs & Pipelines)
- Liste des jobs : résultat des **5 derniers runs**, filtres par owner, tag, run-as.
- Onglet **Runs** global : graphe des runs terminés sur 48 h, **Top 5 error types**, liste filtrable (statut, error code, run-as). L'historique est de **60 jours**.
- Runs d'un job : **matrix view** (hauteur de la barre = durée, couleur = statut ; une cellule par tâche) et **list view**.
- Détail d'un run : vue **Graph** (DAG), **Timeline** (tâches longues, chevauchements, chemin critique), **List**. Survoler *Duration* affiche la répartition **Queued / Waiting for resources / Library installation / Running**.
- Onglet **Metrics** d'une tâche streaming (Public Preview) : backlog seconds, bytes, records, files selon la source (Kafka : bytes et records ; Kinesis : bytes et seconds ; Delta et Auto Loader : bytes et files ; Pub/Sub : bytes et records). Si une source ne publie rien : `spark.sql.streaming.metricsEnabled = true`.
- Jobs **serverless** : métriques de requêtes (lignes lues et écrites) et **performance insights** (ampoule sur les tâches) dans le run.
- Historique d'une tâche, itérations d'un *For each* (filtre sur les échecs), lineage UC dans le panneau du job.

**Health rules et notifications**

| Réglage | Effet |
|---|---|
| `timeout_seconds` | **Arrête** le run, qui passe en *Timed Out* (0 = pas de timeout) |
| `health.rules` : `RUN_DURATION_SECONDS` > X | **Prévient** seulement (*duration warning*) |
| `health.rules` : `STREAMING_BACKLOG_BYTES` / `_RECORDS` / `_SECONDS` / `_FILES` > X | Prévient sur le backlog (Public Preview). Moyenne sur **10 min**, puis 30 min de silence tant que le backlog reste haut |
| Événements | `on_start`, `on_success`, `on_failure`, `on_duration_warning_threshold_exceeded`, `on_streaming_backlog_exceeded` (+ maintenance des jobs continus) |
| `notification_settings` | `no_alert_for_skipped_runs`, `no_alert_for_canceled_runs`, `alert_on_last_attempt` |

```json
"health": { "rules": [
  { "metric": "RUN_DURATION_SECONDS",      "op": "GREATER_THAN", "value": 7200 },
  { "metric": "STREAMING_BACKLOG_SECONDS", "op": "GREATER_THAN", "value": 600 } ] },
"email_notifications": { "on_duration_warning_threshold_exceeded": ["oncall@corp.com"],
                         "on_streaming_backlog_exceeded":          ["oncall@corp.com"] },
"webhook_notifications": { "on_failure": [ { "id": "<destination-uuid>" } ] }
```
- `op` n'accepte que `GREATER_THAN`. Les destinations système (Slack, Teams, PagerDuty, webhook) sont créées par un **admin** ; on en met au plus **3 par type d'événement**.
- Les notifications **de job** ne partent pas à chaque retry d'une tâche : pour être prévenu à chaque tentative, on configure les notifications **sur la tâche**.
- *Succeeded with failures* compte comme un succès : il faut cocher **Success** pour être prévenu.
- Les notifications de backlog streaming **ne sont pas supportées pour les tâches de pipeline**. Pour un pipeline, on alerte sur `backlog_*` dans l'event log.
- Ne pas utiliser `awaitTermination()` dans un job.

## Mind map
```mermaid
mindmap
  root((Monitoring Alerting))
    Tables systeme
      Billing
        usage x list_prices
        usage policies tags
        cost Beta
      Compute
        node_timeline classique
        warehouse_events
      Access
        audit Public Preview
        lineage
      Lakeflow
        run timelines horaires
        pipeline_events
      query history
      Account admin par defaut
    API CLI SDK
      runs list get
      get-output tache
      status remplace state
      list_pipeline_events
    Event log
      event_log TVF owner
      Publier dans UC
      flow_progress data_quality
      update_progress
      user_action
    Alertes SQL
      Requete seuil planning
      OK TRIGGERED ERROR
      Metric view
      Anomaly detection
      Tache alerte branchement
    Jobs UI
      Matrix view 60 jours
      Timeline et Metrics
      Health rules
      Timeout tue
```

## Cheat codes
- **« Qui paie ? billing. Qui a fait ? access. Qui a tourné ? lakeflow. Sur quoi ? compute. Quelle requête ? query »**
  Le schéma de table système selon la question.
- **« usage × list_prices, dans la fenêtre de prix = $ »**
  Jointure sur `sku_name` (+ `cloud`) **et** `price_start_time ≤ usage_start_time < price_end_time`.
- **« Toujours SUM, jamais COUNT »**
  Les retractions annulent les originaux ; les runs longs sont découpés en tranches horaires.
- **« Serverless = pas de cluster → usage policy → custom_tags »**
- **« node_timeline = classique seulement »**
  Ni serverless ni warehouses ; pour les warehouses : `warehouse_events` et `query.history`.
- **« System tables = admin du compte d'abord »**
  Un metastore admin seul n'y a pas accès ; ensuite `USE CATALOG` + `USE SCHEMA` + `SELECT`.
- **« Maintenant → API. Historique → tables système. Prévenir → alerte »**
- **« get-output veut l'id de la TÂCHE »**
- **« API : SUCCESS / TIMEDOUT ; tables : SUCCEEDED / TIMED_OUT »**
- **« Qualité de pipeline → event log → flow_progress.data_quality »**
  `expectations` (passed / failed) + `dropped_records`.
- **« event_log() = owner ; partager = publier dans UC + vue »**
- **« Requête + condition + planning + destination = alerte »**
  États : OK, TRIGGERED, ERROR.
- **« Alerte déclenchée ≠ tâche en échec »**
  La tâche d'alerte réussit dès que l'évaluation réussit ; on branche avec If/else.
- **« Métrique métier gouvernée → alerte sur metric view »**
  Une seule définition pour le dashboard et l'alerte.
- **« Des centaines de tables à surveiller → anomaly detection sur le schéma »**
- **« Timeout tue, health rule prévient »**
  `RUN_DURATION_SECONDS` et `STREAMING_BACKLOG_*`, toujours en `GREATER_THAN`.
- **« 60 / 395 »** : 60 jours dans l'UI et l'API, 395 jours dans `system.lakeflow.*`.

## Pièges d'examen
- **Spark UI, logs du driver ou PDF de la console** pour attribuer un coût : ni gouvernés ni requêtables à l'échelle. Réponse : `system.billing.usage` + tables de prix et de compute.
- **`billing.usage` seul pour un montant en $** : il donne des DBU, il faut `list_prices` (ou `billing.cost`, Beta).
- **Joindre `list_prices` sur `sku_name` seul** : chaque usage est multiplié par tous les prix historiques.
- **`COUNT(*)` sur `job_run_timeline` pour compter des runs** : un run long a plusieurs lignes. Faire `COUNT(DISTINCT run_id)`, ou agréger par `run_id`.
- **Chercher le CPU d'un job serverless dans `node_timeline`** : cette table ne couvre que le compute classique.
- **Supposer qu'un metastore admin lit les tables système par défaut** : c'est l'account admin.
- **Présenter `system.access.audit` ou `system.billing.cost` comme GA** : Public Preview et Beta.
- **Polling de l'API Jobs depuis un notebook pour alerter** : utiliser les notifications du job, une health rule ou une alerte SQL.
- **Analyser 6 mois de runs avec l'API ou l'UI** : 60 jours seulement. Il faut les tables système.
- **Tester `result_state == "SUCCEEDED"` dans l'API**, ou utiliser `state` au lieu de `status` : l'API dit `SUCCESS`, et `state` est déprécié.
- **`runs/get-output` sur l'id d'un run multi-tâches** : il faut l'id du run de tâche.
- **Chercher les métriques d'expectations dans la Spark UI ou dans `system.query.history`** : elles sont dans l'event log.
- **Partager une vue sur `event_log()`** : impossible, seul le propriétaire la lit. Il faut publier l'event log dans UC.
- **Supprimer le catalogue ou schéma de l'event log publié** : les updates suivants peuvent échouer.
- **Réutiliser une requête sauvegardée pour une nouvelle alerte** : l'alerte possède sa propre requête.
- **Croire qu'une alerte déclenchée fait échouer la tâche d'alerte**, puis brancher en *Run if = At least one failed* : la tâche réussit, il faut If/else.
- **Utiliser une legacy alert dans une tâche d'alerte**, ou un warehouse *classic* : non supporté (serverless ou pro).
- **Mettre un timeout pour être simplement prévenu** : le timeout arrête le run. C'est la health rule `RUN_DURATION_SECONDS`.
- **Notification de backlog streaming sur une tâche de pipeline** : non supportée ; alerter sur l'event log.
- **Notifications de job pour suivre chaque retry** : elles ne partent pas à chaque retry, il faut les notifications de tâche.
- **Écrire une alerte par table pour la fraîcheur** de centaines de tables : l'anomaly detection au niveau du schéma le fait.

## Lab guidé
**Durée** : 60 min. **Environnement** : Databricks **Free Edition** (ou un workspace Premium d'essai).
- Free Edition : **pas de console de compte ni d'API de compte**, un seul SQL warehouse 2X-Small, un pipeline actif par type, 5 tâches de job concurrentes.
- (à vérifier) L'accès aux tables système (`billing`, `lakeflow`, `access.audit`, `query.history`) dépend du compte Free Edition : certaines peuvent être vides ou refusées. Les destinations Slack, Teams et webhook demandent un admin. L'anomaly detection et le data profiling peuvent être indisponibles.
- Les lignes arrivent dans les tables système avec du retard (jusqu'à 12 h pour billing) : faire la partie E **le lendemain** si elle est vide.

### A. Pipeline avec expectations (10 min)
1. Dans un notebook serverless, créer la source avec ~5 % de lignes invalides :
```sql
CREATE SCHEMA IF NOT EXISTS workspace.lab04;
CREATE OR REPLACE TABLE workspace.lab04.orders_raw AS
SELECT id AS order_id,
       CASE WHEN id % 20 = 0 THEN NULL ELSE CAST(rand() * 1000 AS INT) END AS customer_id,
       CASE WHEN id % 33 = 0 THEN -1 ELSE round(rand() * 500, 2) END      AS amount,
       current_timestamp() AS ts
FROM range(100000);
```
2. Créer un pipeline (Jobs & Pipelines → ETL pipeline, catalogue `workspace`, schéma `lab04`) avec ce fichier SQL :
```sql
CREATE OR REFRESH STREAMING TABLE orders_clean (
  CONSTRAINT positive_amount EXPECT (amount > 0),                                -- warn
  CONSTRAINT has_customer    EXPECT (customer_id IS NOT NULL) ON VIOLATION DROP ROW
) AS SELECT * FROM STREAM workspace.lab04.orders_raw;
```
3. Dans *Settings* → *Advanced*, publier l'event log sous `workspace.lab04.orders_event_log` (s'il n'est pas déjà publié). Lancer l'update.
   👉 **Attendu** : l'onglet *Data quality* de la table affiche environ 5 000 lignes supprimées (`has_customer`) et environ 3 000 en avertissement (`positive_amount`).

### B. Requêter l'event log (10 min)
4. Récupérer le pipeline ID (URL ou panneau *Pipeline details*), puis :
```sql
SELECT event_type, count(*) FROM event_log('<pipeline-id>') GROUP BY ALL ORDER BY 2 DESC;
```
   👉 **Attendu** : `flow_progress`, `update_progress`, `create_update`, `flow_definition`, `user_action`… (pas de `cluster_resources` en serverless).
5. Lancer la requête « qualité par expectation » de la section 3. 👉 **Attendu** : `positive_amount` a ~3 000 en `ko`, `has_customer` ~5 000.
6. Interroger la table publiée et créer une vue partageable :
```sql
SELECT timestamp, details:user_action:action, details:user_action:user_name
FROM workspace.lab04.orders_event_log WHERE event_type = 'user_action';
CREATE VIEW workspace.lab04.v_pipeline_quality AS
SELECT * FROM workspace.lab04.orders_event_log WHERE event_type = 'flow_progress';
```

### C. Job : health rule, alerte et branchement (15 min)
7. Créer une **alerte SQL** (New → Alert) nommée `lab04_bad_amounts` :
```sql
SELECT count(*) AS bad FROM workspace.lab04.orders_raw WHERE amount <= 0;
```
   Condition : `bad` > 0. Planning : quotidien. Destination : ton email. Cliquer **Test condition**. 👉 **Attendu** : *TRIGGERED*.
8. Créer le notebook `lab04_task` (`import time; time.sleep(int(dbutils.widgets.get("sleep")))`, widget `sleep`, défaut 0), puis un job `lab04_job` :
   - tâche `check` de type **SQL alert** → `lab04_bad_amounts` (warehouse serverless) ;
   - tâche `branch` de type **If/else** après `check`. Choisir la sortie de l'alerte dans le sélecteur de valeurs dynamiques, condition `{{tasks.check.output.alert_state}} == "TRIGGERED"` ;
   - tâche `quarantine` (notebook, `sleep=0`) sur la branche **true**, tâche `publish` (notebook, `sleep=90`) sur la branche **false**.
9. Dans le job → *Duration and streaming backlog thresholds*, ajouter une **expected duration** de 60 s, puis une notification *Duration warning* et *Failure* vers ton email.
10. **Run now**. 👉 **Attendu** : `check` = **Succeeded** alors que l'alerte est *TRIGGERED*, `quarantine` tourne, `publish` = *Excluded*. Corriger la donnée (`UPDATE workspace.lab04.orders_raw SET amount = 1 WHERE amount <= 0`), relancer : l'autre branche tourne, et un email *duration warning* arrive (90 s > 60 s) sans que le run soit arrêté.
11. Ouvrir la **matrix view**, puis la **Timeline** du run, et survoler *Duration* pour voir Queued / Waiting for resources / Running.

### D. API, CLI et SDK (10 min)
12. Depuis un terminal local avec la CLI authentifiée (`databricks auth login`) :
```bash
databricks jobs list --name lab04_job -o json
databricks jobs list-runs --job-id <job-id> --completed-only -o json
databricks jobs get-run <run-id> -o json        # tasks[].run_id, status, termination_details
databricks jobs get-run-output <task-run-id>    # id du run de TÂCHE
databricks pipelines list-pipeline-events <pipeline-id> --filter "level in ('WARN','ERROR')"
```
13. Dans un notebook (le SDK est préinstallé) :
```python
from databricks.sdk import WorkspaceClient
w = WorkspaceClient()
for r in w.jobs.list_runs(job_id=<job-id>, completed_only=True):
    print(r.run_id, r.status.state, r.status.termination_details.code if r.status.termination_details else None)
print([(e.event_type, e.level) for e in w.pipelines.list_pipeline_events("<pipeline-id>", max_results=10)])
```
   👉 **Attendu** : les codes affichés sont `SUCCESS`… et non `SUCCEEDED`, qui est le vocabulaire des tables système.

### E. Tables système (10 min, si disponibles)
14. Explorer : `SHOW SCHEMAS IN system;` puis `SELECT * FROM system.lakeflow.job_run_timeline WHERE job_id = '<job-id>';`
   👉 **Attendu** : une ou plusieurs lignes par run, `result_state` rempli sur la dernière tranche.
15. Coût du job : lancer la requête « coût en $ par job » de la section 1 en filtrant sur `usage_metadata.job_id = '<job-id>'`, et la requête des tâches les plus longues.
16. Coût du pipeline : `SELECT SUM(usage_quantity) FROM system.billing.usage WHERE usage_metadata.dlt_pipeline_id = '<pipeline-id>';`
17. Requêtes de l'alerte : `SELECT statement_text, total_duration_ms, query_source FROM system.query.history WHERE query_source.alert_id IS NOT NULL ORDER BY start_time DESC LIMIT 5;`
18. Historique de l'alerte : `SELECT evaluated_state, job_id, task_key, start_time FROM system.alert.alert_evaluation_history ORDER BY start_time DESC;`
   👉 **Attendu** : `job_id` et `task_key` sont remplis pour l'évaluation lancée par le job, `NULL` pour l'évaluation planifiée.
19. Nettoyage : supprimer le job, le pipeline et l'alerte, puis `DROP SCHEMA workspace.lab04 CASCADE;` (seulement **après** avoir supprimé le pipeline, qui y publie son event log).

## Questions d'entraînement

**Q1.** *(Objective: system tables for cost analysis)* An engineer runs this query to compute last month's job cost and finds totals that are several times higher than the invoice.
```sql
SELECT u.usage_metadata.job_id, SUM(u.usage_quantity * p.pricing.default) AS cost
FROM system.billing.usage u
JOIN system.billing.list_prices p ON u.sku_name = p.sku_name
WHERE u.usage_date >= '2027-02-01' AND u.usage_date < '2027-03-01'
GROUP BY 1;
```
What is the most likely cause?
- A. `usage_quantity` is expressed in dollars, so multiplying by a price double-counts
- B. The join matches every historical price row of each SKU; it must also restrict to the price period covering `usage_start_time`
- C. `system.billing.usage` excludes serverless usage, so prices are applied to the wrong SKUs
- D. `pricing.default` is a monthly price and must be divided by the number of hours in the month
<details><summary>Réponse</summary>

**B.** `list_prices` est un historique : une ligne par changement de prix d'un SKU. Sans la condition `price_start_time <= usage_start_time < price_end_time` (ou `price_end_time IS NULL`), chaque ligne d'usage est dupliquée autant de fois que le SKU a eu de prix.
- A : `usage_quantity` est une quantité (en général des DBU, cf. `usage_unit`), pas un montant.
- C : le serverless est bien dans `billing.usage` (`product_features.is_serverless`).
- D : `pricing.default` est un prix **par unité** (par DBU), pas un forfait mensuel.
</details>

**Q2.** *(Objective: system tables for workload monitoring)* A platform team wants to find SQL warehouses that scaled up to two or more clusters last week and never scaled back down. Which table answers this directly?
- A. `system.compute.clusters`
- B. `system.compute.node_timeline`
- C. `system.compute.warehouse_events`
- D. `system.lakeflow.job_run_timeline`
<details><summary>Réponse</summary>

**C.** `warehouse_events` trace `SCALED_UP`, `SCALED_DOWN`, `STARTING`, `STOPPED`… avec `cluster_count` : on cherche un `SCALED_UP` avec `cluster_count >= 2` sans `SCALED_DOWN` ultérieur.
- A : `compute.clusters` décrit les clusters classiques et **ne contient pas les SQL warehouses**.
- B : `node_timeline` ne couvre que les nœuds du compute classique, pas les warehouses.
- D : cette table décrit les runs de jobs, pas le scaling des warehouses.
</details>

**Q3.** *(Objective: REST API / CLI for monitoring jobs)* A CI pipeline triggers a multi-task job and, when the run fails, must print the error message raised by the failing notebook task. Which sequence works?
- A. `databricks jobs get-run-output <job-run-id>` on the job run ID returned by `run-now`
- B. `databricks jobs get-run <job-run-id>`, find the failed entry in `tasks[]`, then `databricks jobs get-run-output <task-run-id>`
- C. `databricks jobs list-runs --active-only` and read the `error` field of each run
- D. Query `system.lakeflow.job_task_run_timeline` right after the run finishes
<details><summary>Réponse</summary>

**B.** `get-run` renvoie les métadonnées et la liste des tâches, avec leur propre `run_id`. `get-run-output` renvoie la sortie et l'erreur d'**un run de tâche** (5 premiers Mo).
- A : pour un job multi-tâches, il faut l'id du run de **tâche**, pas celui du run de job.
- C : `--active-only` exclut justement les runs terminés, et `list-runs` ne renvoie pas la sortie des tâches.
- D : les tables système ont de la latence et ne contiennent pas le message d'erreur du notebook ; elles servent à l'historique, pas à une CI immédiate.
</details>

**Q4.** *(Objective: SDK for monitoring jobs)* A monitoring script built on the Databricks Python SDK never reports any successful run:
```python
for r in w.jobs.list_runs(job_id=42, completed_only=True):
    if r.state.result_state.value == "SUCCEEDED":
        ok += 1
```
What is the best fix?
- A. Add `active_only=True`, because completed runs are not returned with their state
- B. Use the API's vocabulary and the non-deprecated field: check `r.status.termination_details.code` for `SUCCESS` (the deprecated `state.result_state` also says `SUCCESS`, not `SUCCEEDED`)
- C. Replace the SDK with `GET /api/2.0/jobs/runs/list`, which returns `SUCCEEDED`
- D. Increase `limit` to 1000 so successful runs are included
<details><summary>Réponse</summary>

**B.** L'API Jobs dit `SUCCESS` (et `TIMEDOUT`, `CANCELED`) ; c'est le vocabulaire des **tables système** qui dit `SUCCEEDED`. En plus, `state` est déprécié au profit de `status` (`state` + `termination_details`).
- A : `active_only` et `completed_only` s'excluent, et les runs actifs n'ont pas de résultat final.
- C : changer de version d'API ne change pas ces valeurs, et la version courante est la 2.2.
- D : `limit` est plafonné à 25, et le SDK pagine déjà tout seul ; le problème vient de la valeur comparée.
</details>

**Q5.** *(Objective: pipeline event logs for data quality)* A pipeline table uses `EXPECT (email IS NOT NULL) ON VIOLATION DROP ROW`. The team wants the number of rows removed per flow in the latest updates. Which query is correct?
- A. `SELECT origin.flow_name, SUM(details:flow_progress.data_quality.dropped_records::bigint) FROM event_log('<id>') WHERE event_type = 'flow_progress' GROUP BY 1`
- B. `SELECT origin.flow_name, COUNT(*) FROM event_log('<id>') WHERE level = 'ERROR' GROUP BY 1`
- C. `SELECT origin.flow_name, SUM(details:update_progress.dropped_records::bigint) FROM event_log('<id>') WHERE event_type = 'update_progress' GROUP BY 1`
- D. `SELECT statement_text, produced_rows FROM system.query.history WHERE statement_type = 'DELETE'`
<details><summary>Réponse</summary>

**A.** Les métriques de qualité sont dans les événements `flow_progress`, sous `details:flow_progress.data_quality` : `dropped_records` pour les lignes supprimées, et `expectations` pour le détail passed/failed par expectation.
- B : une ligne supprimée par une expectation n'est pas un événement `ERROR` ; on compterait des erreurs, pas des lignes.
- C : `update_progress` décrit l'état de l'update entier (`RUNNING`, `COMPLETED`…), sans métriques de qualité.
- D : les lignes supprimées par une expectation ne sont pas des instructions `DELETE` ; `query.history` ne contient pas ces métriques.
</details>

**Q6.** *(Objective: pipeline event logs for pipeline health)* A production pipeline runs as a service principal. Data stewards (not owners) must query its event log in Databricks SQL and build dashboards. What should the engineer do?
- A. Create a view over `event_log('<pipeline-id>')` and grant `SELECT` on the view to the stewards
- B. Publish the event log to Unity Catalog in the pipeline's advanced settings, create a view over the published table and grant `SELECT` on the view
- C. Download the driver logs of each update to a volume
- D. Transfer pipeline ownership to the stewards' group
<details><summary>Réponse</summary>

**B.** Publié dans UC, l'event log devient une table gouvernée. La documentation recommande de créer une vue dessus avant de donner des droits, puis de faire `GRANT SELECT`.
- A : `event_log()` n'est utilisable que par le propriétaire, et une vue construite dessus ne peut pas être partagée.
- C : les logs du driver ne sont ni structurés ni gouvernés, et ne contiennent pas les métriques de flow.
- D : transférer l'ownership d'un pipeline de production pour donner un accès en lecture viole le moindre privilège.
</details>

**Q7.** *(Objective: Lakehouse alerts for governed business metrics)* Finance defines "net revenue" in a Unity Catalog metric view used by all dashboards. They want an email and a Slack message when daily net revenue drops below 80 % of its 7-day average, using the same governed definition. What should the engineer build?
- A. A dashboard subscription that emails a PDF snapshot every morning
- B. A Databricks SQL alert whose query reads the metric view, with a condition on the computed ratio and email plus Slack destinations
- C. A data profiling monitor on the fact table with drift metrics
- D. A job-level `on_failure` notification on the job that refreshes the gold tables
<details><summary>Réponse</summary>

**B.** Une alerte SQL peut interroger une metric view par son nom complet. La requête calcule le ratio, l'alerte compare au seuil (ou on renvoie 1/0 avec un `CASE WHEN`), puis notifie les destinations configurées. On garde la définition gouvernée unique.
- A : un abonnement envoie un instantané sans condition : il ne détecte rien.
- C : le data profiling mesure distributions et drift statistique, pas un KPI métier défini dans la metric view.
- D : `on_failure` signale l'échec technique du job, pas une baisse de chiffre d'affaires.
</details>

**Q8.** *(Objective: Lakehouse alerts for Lakeflow Job branching)* A job's first task is a SQL alert task checking whether any orders have a negative amount. When the alert is TRIGGERED, a `quarantine` task must run; otherwise `publish` must run. Which statement is correct?
- A. The alert task fails when the condition is triggered, so `quarantine` should use Run if = At least one failed
- B. The alert task succeeds whenever the evaluation completes, triggered or not; branch with an If/else condition task on the alert's result
- C. The alert task requires a legacy alert and a classic SQL warehouse
- D. Running the alert task replaces the alert's own schedule with the job's schedule
<details><summary>Réponse</summary>

**B.** Selon la documentation, la tâche est *Succeeded* dès que l'évaluation a réussi, que la condition soit déclenchée ou non. Elle n'échoue que sur une erreur (requête invalide, warehouse injoignable). Le branchement se fait donc avec une tâche If/else.
- A : une alerte déclenchée ne fait pas échouer la tâche, donc `quarantine` ne tournerait jamais.
- C : c'est l'inverse : les legacy alerts ne sont pas supportées, et il faut un warehouse serverless ou pro.
- D : le planning propre de l'alerte n'est pas modifié par l'exécution dans le job.
</details>

**Q9.** *(Objective: Jobs UI and Jobs API for status and performance)* A continuous Structured Streaming job reads from Kafka. The on-call team must be notified when the consumer falls behind, but the stream must never be stopped automatically. Which configuration fits?
- A. Set `timeout_seconds` on the task to 600
- B. Add a health rule `STREAMING_BACKLOG_RECORDS` `GREATER_THAN` a threshold, with `on_streaming_backlog_exceeded` notifications
- C. Add a health rule `RUN_DURATION_SECONDS` `GREATER_THAN` 600
- D. Call `query.awaitTermination(600)` in the notebook and send an email from Python if it returns
<details><summary>Réponse</summary>

**B.** Les health rules `STREAMING_BACKLOG_*` (bytes, records, seconds, files selon la source ; Kafka publie bytes et records) déclenchent la notification `on_streaming_backlog_exceeded` quand la moyenne sur 10 min dépasse le seuil, sans arrêter le stream.
- A : le timeout **arrête** le run, ce qui est interdit ici.
- C : un job continu tourne en permanence : un seuil de durée se déclencherait toujours et ne mesure pas le retard.
- D : la documentation déconseille `awaitTermination()` dans les jobs, et ce bricolage remplace mal une fonction native.
</details>

**Q10.** *(Objective: system tables for auditing)* Security asks for every grant change made on Unity Catalog securables during the last 30 days, with who made it and from which IP. Which query is appropriate?
- A. `SELECT * FROM system.access.table_lineage WHERE entity_type = 'GRANT'`
- B. `SELECT event_time, user_identity.email, source_ip_address, request_params FROM system.access.audit WHERE service_name = 'unityCatalog' AND action_name = 'updatePermissions' AND event_date >= current_date() - INTERVAL 30 DAYS`
- C. `SELECT executed_by, statement_text FROM system.query.history WHERE statement_type = 'GRANT'` run by any workspace user
- D. `SELECT * FROM system.lakeflow.jobs WHERE change_time >= current_date() - INTERVAL 30 DAYS`
<details><summary>Réponse</summary>

**B.** L'audit UC trace les changements de grants sous `service_name = 'unityCatalog'`, `action_name = 'updatePermissions'`, avec l'identité, l'IP et les paramètres. Filtrer sur `event_date` accélère la requête. La table est en Public Preview.
- A : le lineage décrit les flux de données entre tables ; `GRANT` n'est pas un `entity_type`.
- C : `query.history` ne voit que les instructions SQL (pas les grants faits par l'UI ou l'API), n'est lisible que par les account admins par défaut, et `statement_text` est masqué pour les autres.
- D : `lakeflow.jobs` contient les définitions des jobs, pas les permissions UC.
</details>

## Auto-test
1. Finance wants last month's spend per SQL warehouse, in dollars, from governed data. Which tables?
<details><summary>Réponse</summary><code>system.billing.usage</code> (filtré sur <code>usage_metadata.warehouse_id</code>), joint à <code>system.billing.list_prices</code> sur le SKU (et le cloud) <b>et</b> sur la période de validité du prix, puis <code>SUM(usage_quantity * pricing.default)</code>. Alternative : <code>system.billing.cost</code> (Beta), qui donne des coûts précalculés.</details>

2. Where do you find how many records failed each expectation in the last pipeline update?
<details><summary>Réponse</summary>Dans l'event log du pipeline (<code>event_log()</code>, la table publiée dans UC ou <code>system.lakeflow.pipeline_events</code>), événements <code>flow_progress</code>, champ <code>details:flow_progress.data_quality.expectations</code> (<code>passed_records</code> / <code>failed_records</code>) ; <code>dropped_records</code> pour les lignes supprimées. On filtre sur l'<code>update_id</code> du dernier <code>create_update</code>.</details>

3. Security wants to be notified when grants are changed on a production catalog. What do you build?
<details><summary>Réponse</summary>Une alerte SQL planifiée sur <code>system.access.audit</code> (<code>service_name = 'unityCatalog'</code>, <code>action_name = 'updatePermissions'</code>, filtrée sur le catalogue dans <code>request_params</code>), avec la condition « nombre de lignes > 0 » sur la dernière fenêtre et une destination (email, Slack, PagerDuty…). Elle doit tourner sous une identité qui a accès à la table système.</details>

4. Which system table gives start/end times and outcome of individual job task runs?
<details><summary>Réponse</summary><code>system.lakeflow.job_task_run_timeline</code> (et <code>job_run_timeline</code> pour le run entier). Les lignes sont découpées par heure : il faut agréger par <code>run_id</code>, et <code>result_state</code> n'est rempli que sur la dernière tranche.</details>

5. A job should keep running but the team must be told when it exceeds 2 hours. Which setting?
<details><summary>Réponse</summary>Une health rule <code>RUN_DURATION_SECONDS</code> <code>GREATER_THAN</code> 7200 (« expected duration » dans l'UI) avec une notification <code>on_duration_warning_threshold_exceeded</code>. Pas de <code>timeout_seconds</code>, qui arrêterait le run.</details>

## Sources
- https://docs.databricks.com/aws/en/admin/system-tables/ — index des tables système : statuts, rétention, accès, latence, streaming
- https://docs.databricks.com/aws/en/admin/system-tables/billing — schéma de `system.billing.usage`, `record_type`, `usage_policy_id`
- https://docs.databricks.com/aws/en/admin/system-tables/pricing — `system.billing.list_prices`, struct `pricing`
- https://docs.databricks.com/aws/en/admin/system-tables/serverless-billing — attribution du serverless (tags, usage policies)
- https://docs.databricks.com/aws/en/admin/system-tables/compute — `clusters`, `node_types`, `node_timeline` (sans serverless ni warehouses)
- https://docs.databricks.com/aws/en/admin/system-tables/warehouses — `system.compute.warehouses`, vues by_principal
- https://docs.databricks.com/aws/en/admin/system-tables/warehouse-events — `system.compute.warehouse_events`
- https://docs.databricks.com/aws/en/admin/system-tables/audit-logs — `system.access.audit` (Public Preview)
- https://docs.databricks.com/aws/en/admin/account-settings/audit-logs — actions d'audit (`updatePermissions`, `generateTemporaryTableCredential`, connexions)
- https://docs.databricks.com/aws/en/admin/system-tables/lineage — `table_lineage`, `column_lineage`
- https://docs.databricks.com/aws/en/admin/system-tables/jobs — tables `system.lakeflow.*`, SCD2, découpage horaire, valeurs d'état
- https://docs.databricks.com/aws/en/admin/system-tables/pipeline-events — `system.lakeflow.pipeline_events`
- https://docs.databricks.com/aws/en/admin/system-tables/query-history — `system.query.history`
- https://docs.databricks.com/aws/en/admin/system-tables/alerts — `system.alert.alerts`, `alert_evaluation_history`
- https://docs.databricks.com/aws/en/ldp/monitor-event-logs — event log, publication dans UC, exemples
- https://docs.databricks.com/aws/en/ldp/monitor-event-log-schema — colonnes et `event_type`, `flow_progress`, `update_progress`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/event_log — TVF `event_log()`, restriction au propriétaire
- https://docs.databricks.com/aws/en/sql/user/alerts/ — Databricks SQL alerts, cas d'usage, états
- https://docs.databricks.com/aws/en/sql/user/alerts/create — condition, notifications, empty result, modèles
- https://docs.databricks.com/aws/en/sql/user/alerts/manage — run-as, ownership, Git
- https://docs.databricks.com/aws/en/sql/user/alerts/query-patterns — agrégats, multi-colonnes, metric views
- https://docs.databricks.com/aws/en/jobs/tasks/alert — tâche d'alerte SQL dans un job
- https://docs.databricks.com/aws/en/jobs/if-else — tâche If/else
- https://docs.databricks.com/aws/en/data-quality-monitoring/ — data quality monitoring
- https://docs.databricks.com/aws/en/data-quality-monitoring/anomaly-detection/ — anomaly detection (fraîcheur, complétude)
- https://docs.databricks.com/aws/en/data-quality-monitoring/data-profiling/ — data profiling (ex-Lakehouse Monitoring)
- https://docs.databricks.com/aws/en/data-quality-monitoring/data-profiling/monitor-output — tables `_profile_metrics` / `_drift_metrics`
- https://docs.databricks.com/aws/en/generative-ai/agent-evaluation/evaluating-production-traffic — alertes SQL sur la qualité des agents
- https://docs.databricks.com/aws/en/jobs/monitor — UI des runs, matrix view, 60 jours
- https://docs.databricks.com/aws/en/jobs/diagnose-job-performance — phases du run, métriques streaming, insights serverless
- https://docs.databricks.com/aws/en/jobs/notifications — notifications, backlog streaming, retries, muting
- https://docs.databricks.com/api/workspace/jobs/create — `health.rules`, `email_notifications`, `notification_settings` (API 2.2)
- https://docs.databricks.com/api/workspace/jobs/listruns — `runs/list`, `status` vs `state` déprécié, valeurs d'état
- https://databricks-sdk-py.readthedocs.io/en/latest/workspace/jobs/jobs.html — SDK : `list_runs`, `get_run`, `get_run_output`
- https://databricks-sdk-py.readthedocs.io/en/latest/workspace/pipelines/pipelines.html — SDK : `list_pipeline_events`, `list_updates`
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/jobs-commands — CLI `databricks jobs`
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/pipelines-commands — CLI `databricks pipelines`
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations — limites de la Free Edition
