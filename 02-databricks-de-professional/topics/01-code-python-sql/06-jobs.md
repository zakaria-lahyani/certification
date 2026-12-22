# Lakeflow Jobs : contrôle de flux, UI / API / CLI et triggers — Databricks DE Professional
> Fiche détaillée du sujet « Jobs » de la mind map de [01 — Code Python & SQL](../01-code-python-sql.md). Section(s) du guide officiel : **Section 1 — Developing Code for Data Processing using Python and SQL**, objectifs « Create and automate ETL workloads using Lakeflow Jobs via the UI, API, and CLI » et « Create Lakeflow Jobs that use control-flow operators such as If/Else conditions and For Each loops ».

## L'essentiel en 5 lignes
- Principe : un job enchaîne des tâches. If/else réagit à une **valeur**, *Run if* à un **statut**, For each **répète** une tâche.
- If/else : `==` et `!=` comparent des **chaînes**, `>` `>=` `<` `<=` des **nombres** ; branches par `outcome: "true"` ou `"false"`.
- For each : tableau JSON, `{{input}}`, `concurrency` défaut **1**, **jamais imbriqué** ; limites 5 000 caractères, 48 Ko, 10 000 caractères.
- Triggers : scheduled (cron), file arrival (fichiers), table update (≤ 25 tables), continuous (seul, sans override) ; **5 triggers** par job maximum.
- Défauts : `max_concurrent_runs = 1`, queue jusqu'à **48 h**, `max_retries = 0`, aucun timeout. En CI/CD : bundle `deploy` puis `run`.

## Tâche If/else : brancher selon une valeur
### Règles

| Élément | Règle |
|---|---|
| Opérandes | 2 opérandes : littéraux, `{{job.parameters.x}}`, `{{tasks.<t>.values.<k>}}`, variables de paramètres de tâche |
| `==`, `!=` | Comparaison de **chaînes** (`EQUAL_TO`, `NOT_EQUAL`) |
| `>`, `>=`, `<`, `<=` | Comparaison **numérique** (`GREATER_THAN`, `GREATER_THAN_OR_EQUAL`, `LESS_THAN`, `LESS_THAN_OR_EQUAL`) |
| Types de task values | Numérique, chaîne, booléen uniquement ; autres types → la condition échoue ; booléen sérialisé en `"true"` / `"false"` |
| Dépendances aval | Défaut `<tâche> (true)` ; `outcome: "false"` pour l'autre branche |
| Échec | Si la tâche amont fournissant la valeur est **désactivée** |

```yaml
tasks:
  - task_key: count_bad
    notebook_task: { notebook_path: ../src/count_bad.py }   # taskValues.set("bad", n)
  - task_key: has_bad
    depends_on: [ { task_key: count_bad } ]
    condition_task:
      op: GREATER_THAN
      left: "{{tasks.count_bad.values.bad}}"
      right: "0"
  - task_key: quarantine
    depends_on: [ { task_key: has_bad, outcome: "true" } ]
    notebook_task: { notebook_path: ../src/quarantine.py }
  - task_key: publish
    depends_on: [ { task_key: has_bad, outcome: "false" } ]
    notebook_task: { notebook_path: ../src/publish.py }
```

### Run if : réagir aux statuts

| Condition (UI) | API `run_if` | Exécute si… | Sinon |
|---|---|---|---|
| All succeeded (défaut) | `ALL_SUCCESS` | Toutes les dépendances ont réussi | *Upstream failed* |
| At least one succeeded | `AT_LEAST_ONE_SUCCESS` | Au moins une a réussi | *Upstream failed* |
| None failed | `NONE_FAILED` | Aucune n'a échoué et au moins une a tourné | *Upstream failed* |
| All done | `ALL_DONE` | Toutes ont terminé, quel que soit le statut | — |
| At least one failed | `AT_LEAST_ONE_FAILED` | Au moins une a échoué | *Excluded* |
| All failed | `ALL_FAILED` | Toutes ont échoué | *Excluded* |
- Une dépendance *Excluded* (branche non prise d'un If/else) compte comme **réussie** ; *Upstream failed* / *Upstream canceled* comptent comme **échouées**. Si toutes les dépendances sont exclues, la tâche est exclue ; l'exclusion se propage le long d'une chaîne.
- Cas d'usage : tâche de nettoyage `ALL_DONE`, alerte `AT_LEAST_ONE_FAILED`.

## Tâche For each : itérer avec un parallélisme borné

| Élément | Règle |
|---|---|
| `inputs` | Tableau JSON : littéral, `{{tasks.<t>.values.<k>}}`, `{{job.parameters.<p>}}` ; éléments = chaînes, nombres, booléens, objets |
| Élément courant | `{{input}}` ; champ d'objet `{{input.<clé>}}` |
| `concurrency` | Défaut **1** = itérations séquentielles |
| Tâche imbriquée | N'importe quel type de tâche standard, **sauf un autre For each** |
| Limites | *Inputs* ≤ **5 000 caractères** ; via task values ≤ **48 Ko** ; job parameter ≤ **10 000 caractères** → au-delà, passer une référence à une table / un fichier de config |
| Task values des itérations | Agrégées en **liste ordonnée par index** (Beta, DBR 15.4 LTS+ ; `get` en serverless : env. version ≥ 5) ; l'aval dépend du For each, pas de la tâche imbriquée |
| Échec | Si la tâche amont qui fournit le tableau est **désactivée** (même règle que If/else) |
| UI | Tableau des itérations dans le run |

```yaml
  - task_key: list_tables
    notebook_task: { notebook_path: ../src/list_tables.py }
    # dbutils.jobs.taskValues.set(key="tables", value=[{"name": "orders"}, {"name": "items"}])
  - task_key: load_all
    depends_on: [ { task_key: list_tables } ]
    for_each_task:
      inputs: "{{tasks.list_tables.values.tables}}"
      concurrency: 5
      task:
        task_key: load_one
        notebook_task:
          notebook_path: ../src/load_one.py
          base_parameters: { table: "{{input.name}}" }
        max_retries: 2
```

### Task values et références dynamiques
```python
# Tâche amont (notebook Python)
dbutils.jobs.taskValues.set(key="tables", value=["orders", "items"])   # JSON ≤ 48 KiB
# Tâche aval (déconseillé : couple au nom de la tâche)
tables = dbutils.jobs.taskValues.get(taskKey="list_tables", key="tables", debugValue=[])
```

| Référence | Valeur |
|---|---|
| `{{job.id}}`, `{{job.name}}`, `{{job.run_id}}`, `{{job.repair_count}}` | Identité du job / run |
| `{{job.start_time.iso_date}}` (et autres formats) | Date de démarrage |
| `{{job.trigger.type}}`, `{{job.trigger.file_arrival.location}}` | Trigger |
| `{{job.trigger.table_update.updated_tables}}` | Tables mises à jour |
| `{{job.parameters.<nom>}}` | Paramètre de job |
| `{{task.name}}`, `{{task.run_id}}`, `{{task.execution_count}}` | Tâche courante |
| `{{tasks.<t>.result_state}}`, `{{tasks.<t>.error_code}}`, `{{tasks.<t>.values.<k>}}` | Tâche amont |
| `{{workspace.id}}`, `{{workspace.url}}` | Workspace |
- Variables dépréciées : `{{job_id}}` → `{{job.id}}`, `{{run_id}}` → `{{task.run_id}}`, `{{parent_run_id}}` → `{{job.run_id}}`, `{{task_retry_count}}` → `{{task.execution_count}}`, `{{start_date}}` → `{{job.start_time.<arg>}}`.

## Créer et lancer un job : UI, API, CLI et bundle
### Types de tâches
Notebook, Python script, Python wheel, SQL (requête, fichier, alerte, dashboard), pipeline, dbt, JAR, Spark Submit (legacy), **If/else condition**, **For each**, **Run Job** (job enfant). Serverless supporte notebook, Python script, Python wheel, dbt et JAR.

### Les canaux

| Canal | Commandes / usages |
|---|---|
| UI | Jobs & Pipelines → Create job ; *Run now*, *Run now with different parameters* ; *Repair run* ; Job details (triggers, paramètres, performance mode, tags, concurrence, seuils) |
| CLI | `databricks jobs …` : voir la liste sous le tableau |
| REST (Jobs API 2.2) | `POST /api/2.2/jobs/create`, `/jobs/run-now`, `/jobs/reset` (**remplace tout**), `/jobs/update` (**partiel**, `new_settings`), `/jobs/runs/submit` (run ponctuel) |
| SDK Python | `WorkspaceClient().jobs.run_now(job_id=..., job_parameters={...})`, `.jobs.create(...)` |
| Bundle | `databricks bundle deploy -t prod` puis `databricks bundle run <clé> -t prod` (recommandé en CI/CD) |

Commandes CLI `databricks jobs` :
- Créer et lancer : `jobs create --json @job.json` ; `jobs run-now <JOB_ID> --json '{"job_parameters": {"env": "prod"}}'` (options `--no-wait`, `--performance-target STANDARD`).
- Consulter : `jobs list --name x`, `jobs get <JOB_ID>`, `jobs get-run <RUN_ID>`.
- Modifier : `jobs reset --json ...` (remplace tout), `jobs update --json ...` (partiel).
- Piloter un run : `jobs repair-run <RUN_ID> --rerun-all-failed-tasks`, `jobs cancel-run <RUN_ID>`, `jobs submit --json ...` (run ponctuel).

- `runs/submit` : run **non sauvegardé**, **sans retry**, pas d'auto-optimisation serverless possible ; performance-optimized sauf `performance_target` dans la requête.
- `reset` vs `update` : un `reset` sans `performance_target` repasse le job en performance-optimized ; un `update` ne touche que les champs fournis.
- Suivi des runs, repair et overrides : voir [04 — Jobs UI](../04-monitoring-alerting/05-jobs-ui.md) et [08 — Repair run](../08-debugging-deploying/03-repair-run.md).

### Job parameters vs task parameters
- **Job parameters** (`parameters: [{name, default}]`) : poussés à toutes les tâches qui acceptent des paramètres clé-valeur (y compris wheel en `named_parameters`), surchargeables par run (`run-now`, trigger `overrides.job_parameters` sauf continuous).
- Variables de bundle ≠ job parameters : les premières sont figées au déploiement.

## Les triggers : planning, fichier, table, continu

| Trigger | Se déclenche quand… | Règles clés |
|---|---|---|
| **Scheduled** | Planning Quartz cron + `timezone_id` | `quartz_cron_expression: "0 0 6 * * ?"`, pause / reprise |
| **File arrival** | Nouveaux fichiers dans un **volume UC** ou une **external location** (racine ou sous-chemin, récursif) | Contrôle ~**1 fois / minute** (best effort) ; limites détaillées sous le tableau |
| **Table update** | Une (*Any*) ou toutes (*All*) les tables surveillées mises à jour | **25 tables** max (> 10 : file events requis) ; détails sous le tableau |
| **Continuous** | Nouveau run dès la fin du précédent (succès ou échec) | **Seul** trigger du job, **pas d'override de paramètres** ; stream permanent ou pipeline continu |
| Job completion / Model update | Fin d'un job amont / nouvelle version de modèle UC | Beta |

File arrival :
- Avec **file events** activés sur l'external location : pas de limite de fichiers (recommandé).
- Sans file events : **50 jobs** file arrival max par workspace sur ces emplacements et **10 000 fichiers** max dans le chemin surveillé.
- Pas de wildcard. Un fichier **écrasé** ou déjà traité ne relance pas de run.
- Droits : `READ` sur l'emplacement et CAN MANAGE sur le job.

Table update :
- Tables surveillables : Delta / Iceberg managées UC, Delta externes, MV, ST, vues, metric views, tables partagées (OpenSharing), **tables système**.
- Le **run-as** doit avoir `SELECT` sur les tables (+ `USE CATALOG` / `USE SCHEMA`).
- Paramètres dynamiques : `{{job.trigger.table_update.updated_tables}}`, `{{job.trigger.table_update.<table>.version}}`, `{{job.trigger.table_update.<table>.commit_timestamp.iso_datetime}}`.

- Options file arrival / table update : **Minimum time between triggers** (au plus un run par intervalle) et **Wait after last change** (attendre un calme, minuteur relancé à chaque événement).
- Tableau `triggers` (Jobs API 2.2) : jusqu'à **5** par job, **12 000** triggers actifs par workspace (en pause non comptés) ; ne pas mélanger avec les anciens champs `schedule` / `trigger` / `continuous` ; mettre à jour `triggers` remplace tout le tableau.
- Pattern recommandé : **file arrival + Auto Loader** (`cloudFiles.useManagedFileEvents = true`, `trigger(availableNow=True)`) → exactly-once.

```yaml
resources:
  jobs:
    partner_ingest:
      name: partner_ingest
      max_concurrent_runs: 1
      queue: { enabled: true }
      timeout_seconds: 3600
      trigger:
        pause_status: UNPAUSED
        file_arrival:
          url: /Volumes/main/landing/partner/
          min_time_between_triggers_seconds: 900
          wait_after_last_change_seconds: 60
      tasks:
        - task_key: ingest
          notebook_task: { notebook_path: ../src/autoloader_ingest.py }
```
- La ressource job d'un bundle accepte la forme unique `trigger:` (exemple ci-dessus) et la forme tableau `triggers:` (Jobs API 2.2). `triggers` ne se combine pas avec les anciens champs `schedule`, `trigger` ou `continuous`.

## Réglages de job qui changent le comportement

| Réglage | Défaut | Effet |
|---|---|---|
| `max_concurrent_runs` | **1** | Au-delà, sans queue : run **sauté** (`MAXIMUM_CONCURRENT_RUNS_REACHED`) |
| `queue.enabled` | Activée (jobs UI depuis le 15/04/2024) | Attente jusqu'à **48 h** (concurrence max du job, du workspace ou des Run Job atteinte) |
| `timeout_seconds` | 0 (aucun) | Run arrêté → *Timed Out* |
| Duration warning | — | Événement de notification seulement |
| `max_retries` / `min_retry_interval_millis` / `retry_on_timeout` | 0 / — / `false` | `-1` = sans limite |
| Auto-optimisation serverless | Activée | Peut ajouter des retries → décocher pour tâche non idempotente (voir [07 — Compute](07-compute.md)) |
| Tags | — | Filtre de la liste, propagés aux job clusters et à `system.billing.usage.custom_tags` |
| Notifications | — | `on_start`, `on_success`, `on_failure`, `on_duration_warning_threshold_exceeded`, `on_streaming_backlog_exceeded` |

## Tableaux de comparaison / de décision

| Besoin | Réponse |
|---|---|
| Lancer le chargement seulement s'il y a des lignes | If/else `>` sur une task value |
| Comparer un code statut `"OK"` | If/else `==` (chaîne) |
| Charger 30 tables, 5 en parallèle | For each, `concurrency: 5` |
| Itérer sur 10 000 tables | Passer une table de lookup (limites de taille) |
| Nettoyer quoi qu'il arrive | Tâche `run_if: ALL_DONE` |
| Alerter si une tâche échoue | `run_if: AT_LEAST_ONE_FAILED` |
| Lancer quand un fichier arrive | File arrival trigger + Auto Loader |
| Lancer quand une table amont change | Table update trigger |
| Stream toujours actif | Continuous trigger |
| Run ponctuel non sauvegardé | `jobs submit` (sans retry) |
| Promouvoir la définition du job | Bundle `deploy -t prod` |

## Pièges d'examen
- `12.0 == 12` vrai : faux, `==` compare des chaînes.
- `concurrency` = nombre d'itérations : non, c'est le parallélisme max.
- For each imbriqué dans un For each : impossible.
- Désactiver la tâche qui fournit la valeur d'un If/else : la condition échoue.
- Utiliser un If/else pour réagir à un échec : c'est *Run if*.
- Continuous trigger avec un schedule ou des paramètres par run : impossible.
- Table update trigger sur un dossier de fichiers : c'est file arrival.
- Cron toutes les 5 minutes pour « surveiller » un dossier : file arrival.
- `jobs/reset` pour changer un seul champ : remplace toute la configuration (`update` est partiel).
- `runs/submit` pour un job critique avec retries : pas de retry.

## Questions flash
1. `{{tasks.a.values.n}} == 12` avec `n = 12.0` : résultat ?
<details><summary>Réponse</summary>

Faux : `==` compare des chaînes (`"12.0"` ≠ `"12"`). Utiliser `>=` / `<=` pour une comparaison numérique.
</details>

2. Quelle est la `concurrency` par défaut d'un For each ?
<details><summary>Réponse</summary>

1 (itérations séquentielles).
</details>

3. Quelles sont les limites de taille des entrées d'un For each ?
<details><summary>Réponse</summary>

5 000 caractères dans *Inputs*, 48 Ko via task values, 10 000 caractères pour un job parameter.
</details>

4. Quelle condition *Run if* pour une tâche de nettoyage qui doit toujours tourner ?
<details><summary>Réponse</summary>

All done (`ALL_DONE`).
</details>

5. Comment compte une dépendance *Excluded* pour *Run if* ?
<details><summary>Réponse</summary>

Comme réussie. *Upstream failed* et *Upstream canceled* comptent comme échouées.
</details>

6. Combien de triggers par job et combien de tables pour un table update trigger ?
<details><summary>Réponse</summary>

5 triggers par job ; 25 tables maximum (au-delà de 10, file events requis).
</details>

7. Quelle est la limite sans file events pour les file arrival triggers ?
<details><summary>Réponse</summary>

50 jobs par workspace sur ces emplacements et 10 000 fichiers dans le chemin surveillé.
</details>

8. Que se passe-t-il si un run est déclenché alors que `max_concurrent_runs` est atteint et la queue désactivée ?
<details><summary>Réponse</summary>

Le run est sauté (`MAXIMUM_CONCURRENT_RUNS_REACHED`). Avec la queue, il attend jusqu'à 48 h.
</details>

9. Différence entre `jobs/reset` et `jobs/update` ?
<details><summary>Réponse</summary>

`reset` remplace toute la configuration ; `update` modifie seulement les champs de `new_settings`.
</details>

10. Taille maximale d'une task value ?
<details><summary>Réponse</summary>

48 KiB pour la représentation JSON ; seules les valeurs exprimables en JSON sont permises.
</details>

## Points non confirmés
- Types de tâches Power BI et Dashboard : présence non confirmée sur tous les workspaces.

## Sources
- https://docs.databricks.com/aws/en/jobs/if-else — opérateurs, comparaison chaîne / numérique, types, échec si amont désactivé
- https://docs.databricks.com/aws/en/jobs/for-each — entrées, `{{input}}`, concurrency 1, pas d'imbrication, limites 5 000 / 48 Ko / 10 000
- https://docs.databricks.com/aws/en/jobs/run-if — conditions *Run if*, Excluded, Upstream failed
- https://docs.databricks.com/aws/en/jobs/task-values — `taskValues.set/get`, 48 KiB, agrégation For each
- https://docs.databricks.com/aws/en/jobs/dynamic-value-references — références dynamiques, variables dépréciées
- https://docs.databricks.com/aws/en/jobs/configure-job — concurrence 1, queue 48 h, timeout, tags
- https://docs.databricks.com/aws/en/jobs/triggers — types de triggers, 5 par job, 12 000 par workspace
- https://docs.databricks.com/aws/en/jobs/file-arrival-triggers — file events, 50 jobs / 10 000 fichiers
- https://docs.databricks.com/aws/en/jobs/trigger-table-update — 25 tables, Any / All
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/jobs-commands — commandes `databricks jobs`
- https://docs.databricks.com/aws/en/compute/serverless/performance-modes — `performance_target`, `reset` vs `update`, `runs/submit`
- https://docs.databricks.com/aws/en/dev-tools/bundles/resources — ressource job : `trigger` et `triggers`
