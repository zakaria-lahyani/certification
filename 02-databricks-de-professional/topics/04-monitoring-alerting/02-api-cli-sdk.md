# REST API, CLI et SDK Python pour le monitoring — Databricks DE Professional
> Fiche détaillée du sujet « API CLI SDK » de la mind map de [04 — Monitoring and Alerting](../04-monitoring-alerting.md). Section(s) du guide officiel : **Section 4 — Monitoring and Alerting** (use Databricks REST APIs / CLI and SDK for monitoring and analyzing jobs and pipelines ; use Lakeflow Jobs UI and Jobs API to monitor job status and performance metrics).

## L'essentiel en 5 lignes
- Jobs API **2.2** (`/api/2.2/jobs/...`) et Pipelines API **2.0** (`/api/2.0/pipelines/...`) ; la CLI (`databricks jobs ...`, `databricks pipelines ...`) et le SDK (`WorkspaceClient().jobs`, `.pipelines`) en sont des enveloppes : mêmes paramètres, mêmes valeurs.
- `runs/list` : `limit` **20 par défaut, 25 max**, `active_only` **xor** `completed_only`, `start_time_from/to` en **ms UTC**, pagination par `page_token` ; runs triés du plus récent au plus ancien.
- `runs/get-output` prend l'id du **run de tâche** (`tasks[].run_id`), renvoie au plus les **5 premiers Mo** ; les runs sont **purgés après 60 jours**.
- Lire **`status`** (`state` + `termination_details`), pas `state` (déprécié). Vocabulaire API : `SUCCESS`, `TIMEDOUT`, `CANCELED` ≠ tables système : `SUCCEEDED`, `TIMED_OUT`, `CANCELLED`.
- Événements de pipeline : `GET /api/2.0/pipelines/{id}/events`, filtre SQL-like `level='ERROR'`, `level in (...)`, `timestamp > '...'`, `id='...'`, combinables avec `AND` ; tri par défaut **timestamp décroissant**, `max_results` ≤ **1000**.

## Runs list get
### Carte des commandes
| Besoin | REST | CLI | SDK Python |
|---|---|---|---|
| Lister les jobs | `GET /api/2.2/jobs/list` | `databricks jobs list --name x` | `w.jobs.list(name="x")` |
| Lister les runs | `GET /api/2.2/jobs/runs/list` | `databricks jobs list-runs --job-id 123 --completed-only` | `w.jobs.list_runs(job_id=123, completed_only=True)` |
| Détail d'un run | `GET /api/2.2/jobs/runs/get?run_id=...` | `databricks jobs get-run 456 --include-history` | `w.jobs.get_run(456, include_history=True)` |
| Sortie d'une tâche | `GET /api/2.2/jobs/runs/get-output?run_id=...` | `databricks jobs get-run-output 789` | `w.jobs.get_run_output(789)` |
| Exporter un run | `GET /api/2.2/jobs/runs/export` | `databricks jobs export-run 789 --views-to-export ALL` | `w.jobs.export_run(789)` |
| Lancer / attendre | `POST /api/2.2/jobs/run-now` | `databricks jobs run-now 123` (attend la fin, `--timeout` 20 min par défaut ; `--no-wait`) | `w.jobs.run_now(123).result()` / `run_now_and_wait` |
| Annuler | `POST /api/2.2/jobs/runs/cancel` | `databricks jobs cancel-run 456` | `w.jobs.cancel_run(456)` |

`databricks jobs list --name` fait une correspondance **exacte, insensible à la casse**.

### `runs/list` en détail
| Paramètre | Règle |
|---|---|
| `job_id` | Omis = runs de **tous** les jobs du workspace |
| `active_only` | Seulement `QUEUED`, `PENDING`, `RUNNING`, `TERMINATING` ; incompatible avec `completed_only` |
| `completed_only` | Seulement les runs terminés ; incompatible avec `active_only` |
| `limit` | 1 à **25**, défaut **20** ; `0` = maximum |
| `run_type` | `JOB_RUN`, `WORKFLOW_RUN`, `SUBMIT_RUN` |
| `expand_tasks` | Inclut tâches et clusters (100 premiers éléments, `has_more` sinon) ; défaut `false` |
| `start_time_from` / `start_time_to` | Timestamp **UTC en millisecondes**, bornes incluses |
| `page_token` | `next_page_token` / `prev_page_token` de la réponse précédente |

- La CLI accepte encore `--offset` ; la référence 2.2 de `runs/list` ne documente plus que `page_token` : paginer par token.
- Les runs `SUBMIT_RUN` (créés par `runs/submit`) n'ont **pas de job enregistré** : on les retrouve par `run_id`, run-as ou date, pas par nom de job.

### `runs/get` en détail
- Paramètres : `run_id` (obligatoire), `include_history` (historique des **repairs**, défaut `false`), `include_resolved_values` (valeurs de paramètres résolues), `page_token`.
- Les tableaux `tasks`, `job_clusters`, `job_parameters`, `repair_history` sont **paginés au-delà de 100 éléments** : suivre `next_page_token` (le SDK agrège les pages tout seul).
- Champs utiles : `tasks[].run_id`, `tasks[].task_key`, `status`, `attempt_number` (0 = première tentative), `run_page_url`, `queue_details`, `cluster_instance`, `start_time`, `end_time` (0 si en cours).
- Durées (ms) : `setup_duration`, `execution_duration`, `cleanup_duration` (0 pour un run multi-tâches : prendre `run_duration`), `run_duration` (run **et ses repairs**), `queue_duration`.

```bash
# CI : dernier run terminé d'un job, état et code de fin
databricks jobs list-runs --job-id 123 --completed-only --limit 1 -o json \
  | jq '.[0] | {run_id, state: .status.state, code: .status.termination_details.code}'
# Runs démarrés depuis 24 h (ms UTC)
FROM=$(( ($(date +%s) - 86400) * 1000 ))
databricks jobs list-runs --job-id 123 --start-time-from "$FROM" -o json
```

## Get-output tâche
- `runs/get-output` renvoie la sortie et les métadonnées d'**un run de tâche**. Pour un job multi-tâches, l'id du run de job ne convient pas : il faut d'abord `runs/get`, puis lire `tasks[].run_id`.
- Contenu de la réponse :

| Champ | Contenu |
|---|---|
| `metadata` | Tout le run sauf la sortie (état, durées, tâche) |
| `notebook_output.result` | Valeur passée à `dbutils.notebook.exit()` (vide si le notebook ne l'appelle pas) ; `truncated` |
| `error`, `error_trace` | Message d'erreur et stack trace si la tâche a échoué |
| `logs`, `logs_truncated` | stdout/stderr des tâches **JAR / Python / wheel** (5 **derniers** Mo) ; pas pour notebook, pipeline ni spark-submit |
| `sql_output`, `dbt_output`, `run_job_output` | Sorties des autres types de tâches |

- Limite : **5 premiers Mo** de la sortie. Pour plus : écrire le résultat dans un volume ou un stockage cloud, ou configurer la livraison des logs du cluster (`cluster_log_conf`).
- Les runs sont **supprimés après 60 jours** : exporter (`runs/export`, HTML des notebooks) ou s'appuyer sur `system.lakeflow.*` (395 j) pour l'historique.
- Un `run_id` invalide renvoie **HTTP 400**.

```python
from databricks.sdk import WorkspaceClient
w = WorkspaceClient()

run = w.jobs.get_run(456)                       # run de JOB
for t in run.tasks:                             # chaque tâche a son propre run_id
    td = t.status.termination_details if t.status else None
    if td and td.code.value != "SUCCESS":
        out = w.jobs.get_run_output(t.run_id)   # run de TÂCHE
        print(t.task_key, td.code.value, out.error)
        print((out.error_trace or "")[:2000])
```

## Status remplace state
### Les deux structures
| Champ | Valeurs |
|---|---|
| `status.state` (**recommandé**) | `BLOCKED`, `PENDING`, `QUEUED`, `RUNNING`, `TERMINATING`, `TERMINATED`, `WAITING` |
| `status.termination_details.code` | `SUCCESS`, `SUCCESS_WITH_FAILURES`, `CANCELED`, `USER_CANCELED`, `SKIPPED`, `DISABLED`, `RUN_EXECUTION_ERROR`, `DRIVER_ERROR`, `CLUSTER_ERROR`, `LIBRARY_INSTALLATION_ERROR`, `UNAUTHORIZED_ERROR`, `STORAGE_ACCESS_ERROR`, `REPOSITORY_CHECKOUT_FAILED`, `INVALID_CLUSTER_REQUEST`, `INVALID_RUN_CONFIGURATION`, `RESOURCE_NOT_FOUND`, `MAX_CONCURRENT_RUNS_EXCEEDED`, `MAX_JOB_QUEUE_SIZE_EXCEEDED`, `WORKSPACE_RUN_LIMIT_EXCEEDED`, `CLOUD_FAILURE`, `INTERNAL_ERROR`, `BUDGET_POLICY_LIMIT_EXCEEDED`… |
| `status.termination_details.type` | `SUCCESS`, `CLIENT_ERROR` (erreur de l'utilisateur : code, config), `INTERNAL_ERROR` (Databricks), `CLOUD_FAILURE` (fournisseur cloud) |
| `status.termination_details.message` | Texte libre |
| `state.life_cycle_state` (**déprécié**) | `PENDING`, `RUNNING`, `TERMINATING`, `TERMINATED`, `SKIPPED`, `INTERNAL_ERROR`, `BLOCKED`, `WAITING_FOR_RETRY`, `QUEUED` |
| `state.result_state` (**déprécié**) | `SUCCESS`, `FAILED`, `TIMEDOUT`, `CANCELED`, `UPSTREAM_FAILED`, `UPSTREAM_CANCELED`, `EXCLUDED`, `SUCCESS_WITH_FAILURES`, `MAXIMUM_CONCURRENT_RUNS_REACHED`, `DISABLED` |

- `type` sert au tri d'incident : `CLIENT_ERROR` = à corriger par l'équipe ; `CLOUD_FAILURE` / `INTERNAL_ERROR` = souvent transitoire, un retry ou un repair suffit.
- Le diagnostic détaillé d'un échec (lire la stack trace, Spark UI, logs) est dans [08 — Diagnostic](../08-debugging-deploying/01-diagnostic.md) ; relancer seulement les tâches en échec (`repair-run --rerun-all-failed-tasks`, `latest_repair_id`) est dans [08 — Repair run](../08-debugging-deploying/03-repair-run.md).

### Vocabulaire : API vs tables système vs références dynamiques
| Source | Succès | Timeout | Annulé |
|---|---|---|---|
| Jobs API (`state.result_state`, `termination_details.code`) | `SUCCESS` | `TIMEDOUT` | `CANCELED` |
| `system.lakeflow.*_timeline.result_state` | `SUCCEEDED` | `TIMED_OUT` | `CANCELLED` |
| `{{tasks.<t>.result_state}}` (If/else) | `success` | `timedout` | `canceled` |

### Script de supervision avec le SDK
```python
from datetime import datetime, timedelta, timezone
from databricks.sdk import WorkspaceClient

w = WorkspaceClient()   # auth unifiée : profil ~/.databrickscfg, env DATABRICKS_HOST/TOKEN
                        # ou OAuth M2M (DATABRICKS_CLIENT_ID/SECRET), auto dans un notebook
since = int((datetime.now(timezone.utc) - timedelta(days=1)).timestamp() * 1000)

ko = []
for r in w.jobs.list_runs(job_id=123, completed_only=True, start_time_from=since):
    code = r.status.termination_details.code.value if r.status.termination_details else None
    if code not in ("SUCCESS", "SUCCESS_WITH_FAILURES"):
        ko.append((r.run_id, code, r.run_page_url))
print(f"{len(ko)} run(s) en échec", ko)
```
- `list_runs` renvoie un **itérateur** : la pagination est gérée par le SDK.
- `run_now()`, `cancel_run()`, `repair_run()` renvoient un `Wait[Run]` : `.result()` bloque jusqu'à `TERMINATED` ou `SKIPPED` (timeout par défaut **20 min**) ; équivalents `run_now_and_wait()` et `wait_get_run_job_terminated_or_skipped(run_id)`.

```python
# Smoke test après déploiement : lancer, attendre, échouer la CI si KO
run = w.jobs.run_now_and_wait(job_id=123, job_parameters={"env": "staging"})
code = run.status.termination_details.code.value
assert code == "SUCCESS", f"Run {run.run_id} : {code} -> {run.run_page_url}"
```

## List_pipeline_events
### REST, CLI, SDK
| Besoin | REST | CLI | SDK |
|---|---|---|---|
| État du pipeline | `GET /api/2.0/pipelines/{id}` | `databricks pipelines get <id>` | `w.pipelines.get(id)` |
| Updates | `GET /api/2.0/pipelines/{id}/updates` | `databricks pipelines list-updates <id>` | `w.pipelines.list_updates(id)` |
| Un update | `GET /api/2.0/pipelines/{id}/updates/{update_id}` | `databricks pipelines get-update <id> <update_id>` | `w.pipelines.get_update(id, update_id)` |
| Événements | `GET /api/2.0/pipelines/{id}/events` | `databricks pipelines list-pipeline-events <id> --filter "..."` | `w.pipelines.list_pipeline_events(id, filter=...)` |
| Lister les pipelines | `GET /api/2.0/pipelines` | `databricks pipelines list-pipelines --filter "name LIKE '%sales%'"` | `w.pipelines.list_pipelines(filter=...)` |
| Logs lisibles | — | `databricks pipelines logs <nom> --level ERROR,METRICS --event-type update_progress --start-time 2026-12-01T00:00:00Z` | — |

### Paramètres de `/events`
| Paramètre | Règle |
|---|---|
| `filter` | `level='INFO'` (ou `WARN`, `ERROR`), `level in ('ERROR','WARN')`, `id='<event-id>'`, `timestamp > 'TIMESTAMP'` (`>=`, `<`, `<=`, `=`) ; composables : `level in ('ERROR','WARN') AND timestamp > '2026-12-20T06:00:00Z'` |
| `order_by` | `["timestamp asc"]` ou desc ; **défaut : timestamp décroissant** |
| `max_results` | ≤ **1000** par page (peut en renvoyer moins) |
| `page_token` | Exclusif avec tous les autres champs sauf `max_results` |

- Le filtre ne connaît **pas** `event_type` ni les champs de `details` : pour la qualité des données (`flow_progress.data_quality`) ou pour plusieurs pipelines, interroger l'**event log en SQL** ([03 — Event log](03-event-log.md)) ou `system.lakeflow.pipeline_events`.
- `list-pipelines` : `max_results` défaut 25, max 100 ; filtres `notebook='<path>'` ou `name LIKE '...'`, **pas de filtre composite**.

### Réponse de `pipelines get`
- `state` du pipeline : `DEPLOYING`, `STARTING`, `RUNNING`, `STOPPING`, `DELETED`, `RECOVERING`, `FAILED`, `RESETTING`, `IDLE`.
- `health` : `HEALTHY` / `UNHEALTHY`.
- `latest_updates[]` (du plus récent au plus ancien) avec `state` d'update : `QUEUED`, `CREATED`, `WAITING_FOR_RESOURCES`, `INITIALIZING`, `RESETTING`, `SETTING_UP_TABLES`, `RUNNING`, `STOPPING`, `COMPLETED`, `FAILED`, `CANCELED`.
- `run_as_user_name`, `effective_publishing_mode` (`DEFAULT_PUBLISHING_MODE` / `LEGACY_PUBLISHING_MODE`).

```python
p = w.pipelines.get(pipeline_id="<id>")
print(p.state, p.health, [(u.update_id, u.state) for u in p.latest_updates[:3]])

for ev in w.pipelines.list_pipeline_events(
        pipeline_id="<id>",
        filter="level in ('ERROR','WARN') AND timestamp > '2026-12-20T00:00:00Z'",
        max_results=100):                       # itérateur paginé
    print(ev.timestamp, ev.level, ev.event_type, ev.message)

upd = w.pipelines.list_updates("<id>", max_results=5)   # une seule page (pas un itérateur)
```
- `start_update(pipeline_id, full_refresh=..., validate_only=...)` : échoue si un update est déjà actif. `stop_and_wait()` / `wait_get_pipeline_idle()` attendent l'état `IDLE` (20 min par défaut).

## Tableaux de comparaison / de décision
| Besoin | Outil | Pourquoi |
|---|---|---|
| État d'un run **maintenant** (CI, smoke test) | API / CLI / SDK | Temps réel ; les tables système ont jusqu'à 1 h de latence |
| Message d'erreur d'une tâche | `get-run-output` sur le run de tâche | `runs/get` ne renvoie que les métadonnées |
| Taux d'échec, durées sur 6 mois | `system.lakeflow.*_timeline` | L'API ne garde que 60 jours |
| Erreurs récentes d'un pipeline | `list-pipeline-events --filter "level='ERROR'"` | Rapide, pas besoin de SQL |
| Métriques d'expectations | Event log en SQL | Le filtre de l'API ne lit pas `details` |
| Être **prévenu** d'un échec | Notifications du job, health rules, alerte SQL | Pas de polling maison |

| Outil | Points forts | Limites |
|---|---|---|
| REST | Universel (curl, Airflow, outils externes) | Pagination et auth à gérer soi-même |
| CLI | Scripts shell et CI, `-o json` + `jq`, profils `-p` | Une commande par appel |
| SDK Python | Itérateurs paginés, waiters `.result()`, objets typés | Python uniquement |

## Pièges d'examen
- `get-run-output` sur l'id d'un run multi-tâches : il faut l'id du **run de tâche** (`tasks[].run_id`).
- Comparer `result_state` à `SUCCEEDED` dans l'API : c'est `SUCCESS` (et `SUCCEEDED` dans les tables système).
- Lire `state.life_cycle_state` dans un nouveau script : déprécié, utiliser `status.state` + `termination_details`.
- `active_only=True` et `completed_only=True` ensemble : refusé.
- `limit=1000` sur `runs/list` : maximum 25 (le SDK pagine déjà).
- Analyser 6 mois de runs avec l'API : les runs sont purgés après **60 jours**.
- Attendre plus de 5 Mo de sortie via `get-output` : stocker le résultat dans un volume.
- Filtrer `event_type='flow_progress'` dans `list-pipeline-events` : non supporté par le filtre.
- Interroger l'API en boucle depuis un notebook pour alerter : utiliser notifications, health rules ou alertes SQL.
- `start_time_from` en secondes : ce sont des **millisecondes** UTC.

## Questions flash
1. Quelle version de la Jobs API est courante ?
<details><summary>Réponse</summary>

**2.2** (`/api/2.2/jobs/...`).
</details>

2. Valeur par défaut et maximum de `limit` dans `runs/list` ?
<details><summary>Réponse</summary>

**20** par défaut, **25** au maximum.
</details>

3. Comment obtenir l'erreur d'une tâche d'un job multi-tâches ?
<details><summary>Réponse</summary>

`runs/get` sur le run de job pour lire `tasks[].run_id`, puis `runs/get-output` sur ce run de tâche (`error`, `error_trace`).
</details>

4. Quelle quantité de sortie `get-output` renvoie-t-il au plus ?
<details><summary>Réponse</summary>

Les **5 premiers Mo** (les logs JAR/Python : les 5 derniers Mo).
</details>

5. Quel champ remplace `state` ?
<details><summary>Réponse</summary>

`status` : `status.state` + `status.termination_details` (`code`, `type`, `message`).
</details>

6. Que signifie `termination_details.type = CLIENT_ERROR` ?
<details><summary>Réponse</summary>

Une erreur imputable à l'utilisateur (code, configuration, droits), par opposition à `INTERNAL_ERROR` ou `CLOUD_FAILURE`.
</details>

7. Quels filtres accepte `list-pipeline-events` ?
<details><summary>Réponse</summary>

`level='...'`, `level in (...)`, `id='...'`, `timestamp` avec `>`, `>=`, `<`, `<=`, `=`, combinés par `AND`.
</details>

8. Ordre par défaut des événements de pipeline renvoyés par l'API ?
<details><summary>Réponse</summary>

**Timestamp décroissant** (modifiable avec `order_by`).
</details>

9. Combien de temps les runs restent-ils consultables par l'API ?
<details><summary>Réponse</summary>

**60 jours** ; au-delà, `system.lakeflow.*` (395 jours).
</details>

10. Comment lancer un job et attendre sa fin avec le SDK ?
<details><summary>Réponse</summary>

`w.jobs.run_now(job_id).result()` ou `w.jobs.run_now_and_wait(job_id)` (timeout par défaut 20 min).
</details>

## Sources
- https://docs.databricks.com/api/workspace/jobs/listruns — `runs/list` : paramètres, limites, `status` vs `state`, codes de fin
- https://docs.databricks.com/api/workspace/jobs/getrun — `runs/get` : `include_history`, pagination des tableaux > 100, durées
- https://docs.databricks.com/api/workspace/jobs/getrunoutput — `runs/get-output` : 5 Mo, 60 jours, champs de sortie
- https://docs.databricks.com/api/workspace/pipelines/listpipelineevents — `/events` : filtre, tri, `max_results` ; états du pipeline et des updates
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/jobs-commands — CLI `databricks jobs` et options globales
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/pipelines-commands — CLI `databricks pipelines` (dont `logs`)
- https://databricks-sdk-py.readthedocs.io/en/latest/workspace/jobs/jobs.html — SDK jobs : signatures, `Wait[Run]`, pagination
- https://databricks-sdk-py.readthedocs.io/en/latest/workspace/pipelines/pipelines.html — SDK pipelines : `list_pipeline_events`, `list_updates`, waiters
- https://docs.databricks.com/aws/en/jobs/dynamic-value-references — valeurs de `{{tasks.<t>.result_state}}`
- https://docs.databricks.com/aws/en/admin/system-tables/jobs — vocabulaire des tables système
