# Lakeflow Jobs UI (monitoring des runs) — Databricks DE Associate
> Fiche détaillée du sujet « Lakeflow Jobs UI » de la mind map de [06 — Troubleshooting et optimisation](../06-troubleshooting-optimization.md). Section(s) du guide officiel : **6.1** *Identify trends in job performance using the Lakeflow Jobs run history view to compare current execution times against historical baselines* et **6.2** *Use the Lakeflow Jobs UI to monitor pipeline health by interpreting job statuses, viewing DAG-based task graphs to spot upstream blockers, and tracking pipeline run times and failure rates*.

## L'essentiel en 5 lignes
1. Onglet **Runs** d'un job : la **matrix view** (barres, hauteur = durée, couleur = état) sert à comparer le run courant à la baseline ; la **list view** donne l'error code et les paramètres.
2. L'UI garde **60 jours** d'historique. Au-delà (tendance sur des mois, taux d'échec calculé, dashboard) : **`system.lakeflow.*`**, rétention **395 jours**.
3. Dans le **Graph** d'un run, la cause est la tâche rouge **la plus en amont**. *Upstream failed* = victime ; *Excluded* = branche « en cas d'échec » qui n'a pas servi (comptée comme un succès).
4. **Repair run** relance les tâches non réussies et leurs dépendantes, avec les réglages **actuels** du job. Il faut au moins 2 tâches, et rien ne doit encore tourner.
5. **Timeout** = le run ou la tâche est tué (statut *Timed Out*). **Duration warning** (expected duration) = simple alerte.

## Navigation : où se trouve quoi
| Je veux… | Chemin dans l'UI |
|---|---|
| L'historique d'un job | **Jobs & Pipelines** → nom du job → onglet **Runs** |
| Tous les runs du workspace | **Jobs & Pipelines** → **Runs** (vue globale) |
| Le détail d'un run | Clic sur le **start time** (list view) ou sur une barre (matrix view) → *Job run details* |
| Le détail d'une tâche | Dans *Job run details*, clic sur le nœud de la tâche → *Task run details* |
| L'historique d'une tâche seule | *Task run details* → menu déroulant **run history** |
| Le dernier run réussi | List view → **Go to the latest successful run** |

- La liste unifiée *Jobs & pipelines* est en Public Preview et peut être désactivée dans les previews du workspace.
- Un job déployé par **bundle** est en lecture seule dans l'UI, sauf s'il est déconnecté de sa source. Les changements faits dans l'UI ne remontent pas dans le bundle.
- Si Unity Catalog est actif, la page du job affiche un lien vers le **lineage** (tables amont et aval).

## Runs tab : matrix view
- Une **colonne par run**.
- Ligne **Run total duration** : une barre par run. **Hauteur = durée**, **couleur = état**. Survol : start time, durée, statut.
- Ligne **Tasks** : une cellule par tâche et par run. Survol : start time, durée, **cluster**, statut.
- Si une durée attendue (*expected completion time*) est configurée, un avertissement apparaît quand un run la dépasse.

| Couleur | État |
|---|---|
| Vert | Succès |
| Rouge | Échec |
| Rose | Skipped |
| Jaune | Waiting for retry |
| Gris | Pending, canceled, **timed out** |

⚠️ Un run *Timed Out* est **gris**, pas rouge. Une baisse de hauteur suivie d'une barre grise peut donc cacher un timeout.

**Lire la baseline à l'œil** : on compare la hauteur de la dernière barre aux précédentes. Pour savoir **quelle tâche** a ralenti, on descend dans la ligne *Tasks* et on cherche la cellule qui a changé.

## Runs tab : list view
- Colonnes par défaut : **start time**, **run ID**, **trigger** (schedule, API request, manual), durée (écoulée ou totale), **status**, **error code**, **parameters**.
- Tri et filtres disponibles.
- Un run actif affiche un bouton stop. Le menu déroulant propose **Cancel runs** ou **Cancel all queued runs**.
- Menu kebab : arrêter un run actif, **supprimer** un run terminé.
- La list view est la vue à utiliser pour **lire l'error code** de chaque échec et voir avec quels paramètres le run a tourné.

## Vue Runs globale (tous les jobs et pipelines)
- Liste les runs en cours et récents auxquels on a accès, y compris ceux lancés par un orchestrateur externe (Airflow, Azure Data Factory).
- **Filtres** : nom, All / Jobs / Pipelines, type de pipeline (ETL, Ingestion, MV/ST, Database Table Sync), *Run as*, start ou end time, statut, run ID, **error code**. Les filtres s'appliquent au graphe, aux error codes et à la liste.
- Graphe **Finished runs count** : runs terminés sur les **48 dernières heures** (failed, skipped, successful). Il n'apparaît que si on filtre sur Jobs **ou** Pipelines (pas *All*). Un non-admin doit filtrer *Run as* = *me*.
- Tableau **Top 5 error types** sur la période choisie.
- Liste des runs : **60 derniers jours**.
- Les runs `runs/submit` (one-time runs, par exemple l'opérateur Airflow `DatabricksSubmitRunOperator`) n'ont pas de job sauvegardé : on les retrouve par **run ID**, *run as* ou start time, pas par nom de job.

## Comparer à la baseline : méthode
1. Matrix view : repérer le run anormal (hauteur, couleur).
2. Ligne *Tasks* : isoler la tâche qui a changé.
3. Survoler la **Duration** du run ou de la tâche pour voir la **décomposition** (voir plus bas) : file d'attente, attente du compute, installation des librairies, exécution.
4. Si c'est l'exécution qui a grossi : Spark UI (compute classique) ou query profile (serverless). Voir [Spark UI](02-spark-ui.md).
5. Pour une tendance sur plusieurs mois : requête sur `system.lakeflow.job_run_timeline` (plus bas).

| Forme de la courbe des durées | Cause probable | Action |
|---|---|---|
| Hausse **progressive** sur des semaines | Volume qui grossit, petits fichiers qui s'accumulent | `OPTIMIZE` ou Predictive Optimization, liquid clustering, recalibrer le compute |
| **Saut brutal** à une date | Nouvelle source, code modifié, skew sur une nouvelle clé, autre runtime | Comparer code et config, ouvrir la Spark UI du run lent |
| Durée **bimodale** | Démarrage à froid contre pool, retries, contention | Regarder les retries (jaune) et le temps d'attente du compute |
| Échecs **intermittents** | Ressource externe, spot perdu, OOM selon le volume | Error code dans la list view, event log du compute |

## Décomposer la durée d'un run
Survoler **Duration** sur la page du run affiche où le temps est passé. Phases d'un job :

| Phase | Sens | Causes typiques d'un allongement | Pistes |
|---|---|---|---|
| **Queued** | En file à cause d'une limite de concurrence (max concurrent runs du job, ou limite du workspace) | Trop de runs simultanés | Revoir la concurrence, le planning |
| **Waiting for resources** | Attente du démarrage du compute | Classique : VM lentes, quota, capacité. Serverless en mode *standard* : démarrage typique de **4 à 6 min** | Pools avec idle auto-termination, regrouper les tâches dans un même job, mode *performance optimized* en serverless |
| **Library installation** | Installation des packages avant l'exécution | Gros environnement, init scripts, PyPI privé lent, environnement serverless non mis en cache | N'installer que le nécessaire, base environment |
| **Running** | Exécution | Plus de données, config ou code modifiés | Spark UI / query profile |

- Les tâches de pipeline ont leurs propres phases : created, waiting for resources, initializing, setting up tables, running.
- En serverless, la vue **Timeline** intègre les requêtes et leurs query profiles. Une **ampoule** signale les tâches et requêtes qui ont des *performance insights*. Les métriques (rows read/written, nombre de requêtes) couvrent les **100 premières requêtes** par task run et jusqu'à **50 task runs** par job run.

## Job run details : Graph, Timeline, List
| Vue | Usage |
|---|---|
| **Graph** | DAG des tâches et dépendances. Clic sur un nœud = détails de la tâche. C'est ici qu'on cherche la cause d'un échec |
| **Timeline** | Tâches longues, chevauchements, chemin critique. En serverless : requêtes et query profiles sous chaque tâche |
| **List** | Statut, nom, type, ressource, durée, dépendances ; recherche, filtres, tri, colonnes ajoutables |

## Lire le DAG et les statuts
### Statuts d'un run (niveau job)
Le statut du run se calcule sur les **tâches feuilles** (sans aval).

| Statut | Sens exact | Réflexe |
|---|---|---|
| Succeeded | Toutes les tâches ont réussi | — |
| **Succeeded with failures** | Des tâches ont échoué, mais **toutes les feuilles** ont réussi (ex. tâche finale en *All done*) | Chercher la tâche intermédiaire en échec |
| **Failed** | Au moins une **feuille** a échoué | Trouver la tâche rouge la plus en amont |
| **Timed Out** | Le run a dépassé son timeout | Monter le timeout ou optimiser |
| Skipped | Run non lancé (ex. limite de concurrence atteinte) | Revoir *max concurrent runs*, le planning |
| Canceled | Annulé (manuellement ou par le système) | — |
| Queued / Pending / Running / Canceling | En file / attend le compute / en cours / en cours d'annulation | *Queued* prolongé = limite de concurrence |

### Statuts d'une tâche et règles *Run if*
| *Run if* | La tâche s'exécute quand… | Statut si la condition n'est pas remplie |
|---|---|---|
| **All succeeded** (défaut) | Toutes les dépendances ont réussi | **Upstream failed** |
| At least one succeeded | Au moins une dépendance a réussi | Upstream failed |
| None failed | Au moins une a tourné et aucune n'a échoué | Upstream failed |
| All done | Toutes ont fini, quel que soit leur résultat | — (s'exécute toujours) |
| At least one failed | Au moins une a échoué | **Excluded** |
| All failed | Toutes ont échoué | **Excluded** |

- *Upstream failed* et *Upstream canceled* comptent comme des **échecs** pour l'aval.
- *Excluded* : la tâche est **sautée**, et elle compte comme un **succès** pour l'évaluation des *Run if* en aval.
- Si **toutes** les dépendances d'une tâche sont *Excluded*, elle est *Excluded* elle aussi, quel que soit son *Run if*. L'exclusion **cascade** le long d'une chaîne A → B → C.
- Annuler une tâche propage l'annulation vers l'aval, mais une tâche dont le *Run if* gère l'échec (cleanup) s'exécute quand même.
- **Disabled** : tâche désactivée dans les réglages du job, ou en aval d'une tâche désactivée (icône en haut à droite du nœud).
- **Waiting for retry** : échec, nouvelle tentative programmée (jaune dans la matrice).

### Méthode « regarder à gauche »
```text
extract (Succeeded) ──► clean (Failed) ──► load (Upstream failed)
                                     └──► notify_failure [At least one failed] (Succeeded)
audit [At least one failed, dépend de extract] ──► (Excluded)
```
- La **cause** : `clean` (première tâche rouge en partant de la gauche).
- `load` : victime. On ne cherche pas de bug dans son code.
- `notify_failure` : la gestion d'erreur a joué son rôle.
- `audit` : *Excluded*, normal, `extract` ayant réussi.
- Statut du run : **Failed**, car la feuille `load` est en échec.

## Task run details
- Run as, mode de lancement, start/end time, durée, statut.
- Le code source exécuté, la **sortie** et l'**erreur** (stack trace).
- Le **compute** qui a exécuté la tâche, avec liens vers l'**historique des requêtes** et les **logs** (compute classique : driver logs et Spark UI).
- Les **métriques** de la tâche.
- Le menu **run history** pour passer à un autre run de la **même tâche** (comparer une tâche à sa propre baseline).
- Tâche **For each** : un tableau des itérations, filtre **Only failed iterations**, clic sur le start/end time d'une itération pour voir sa sortie.
- Export : **Export to HTML** d'un run de notebook (fichier statique du code et des sorties). Pour garder les logs au-delà de 60 jours : **log delivery** du job compute (`new_cluster.cluster_log_conf`).
- Serverless : les logs de plusieurs tâches ne sont pas séparés par task run sur la page du run ; pour des logs par tâche, il faut les livrer dans un volume.

## Timeout, retries, duration warning
| Réglage | Niveau | Effet |
|---|---|---|
| **Timeout** | Job et tâche | Au-delà, Databricks passe le statut à **Timed Out** et arrête l'exécution |
| **Retries** | Tâche | Par défaut, **pas** de retry dans la plupart des configurations. Serverless : retries auto-optimisés par défaut. Jobs continus : backoff exponentiel |
| Retry interval | Tâche | En millisecondes, entre le **début** du run en échec et le retry |
| **Run duration (Warning)** | Job et tâche (*Metric thresholds*) | Durée attendue. Dépassement = événement et notification *Duration warning*, **le run continue** |
| Streaming backlog | Job et tâche (Public Preview) | Seuil sur le retard d'un stream (secondes, octets, records, fichiers selon la source) |

- ⚠️ Si on configure **Timeout et Retries**, le timeout s'applique **à chaque tentative**.
- *Timed Out* ≠ **auto-termination** d'un cluster all-purpose (arrêt après inactivité, réglable de 10 à 43 200 min).
- Le timeout d'une tâche qui expire rend ses dépendantes *Upstream failed*. Les branches *At least one failed* s'exécutent.

## Notifications
- Événements : **Start**, **Success**, **Failure**, **Duration warning**, **Streaming backlog**.
- Destinations : email, Slack, Microsoft Teams, PagerDuty, webhook. Maximum **3 system destinations** par type d'événement.
- Niveau **job** ou **tâche**. Les notifications de job ne partent pas à chaque retry d'une tâche : pour être alerté à chaque tentative, on les met **sur la tâche**.

## Repair run
**Principe** : après un échec, on corrige le code, puis on relance **seulement** les tâches non réussies et leurs dépendantes. Les tâches déjà réussies en amont ne sont pas relancées.

Étapes :
1. Ouvrir le run (start time ou matrix view) → *Job run details*.
2. Cliquer **Repair run**. La boîte *Repair job run* liste les tâches à relancer.
3. Saisir au besoin des paramètres : ils **écrasent** les valeurs existantes. Pour revenir à la valeur d'origine lors d'un repair suivant, on efface la clé et la valeur.
4. Valider **Repair run**, puis suivre le résultat dans la matrix view.

Règles à connaître :
- Les tâches relancées utilisent les réglages **actuels** du job et des tâches (nouveau chemin de notebook, nouveau cluster…).
- Seules les tâches **terminées** sont sélectionnables : failed, canceled, skipped, ou même succeeded. Une tâche encore en cours doit finir (ou être annulée) ; une demande qui contient une tâche non terminée est rejetée, même si c'est une dépendante.
- On peut lancer un repair pour des tâches finies **pendant** que d'autres tâches du run tournent encore.
- Le graphe doit être **identique** à celui du run d'origine : pas d'ajout ni de suppression de tâche, pas de changement de dépendances.
- Pas de repair par **itération** d'un *For each*.
- Réservé aux jobs d'**au moins 2 tâches**. Pour une tâche unique : **Run now**.
- Les tâches repartent **de zéro** : des écritures non idempotentes peuvent dupliquer des données (privilégier `MERGE`, overwrite).
- Le repair se base sur l'**état du run** des tâches, pas sur leur état *disabled*. Pour forcer une tâche désactivée, on l'ajoute à `rerun_tasks` dans la requête API.
- Chaque repair a son **repair ID**. Historique : API *Get a single job run* avec `include_history=true` (champ `repair_history`).
- La **durée** affichée dans l'onglet Runs va du début du premier run à la fin du dernier repair.
- Job cluster : un repair pendant que le run tourne peut réutiliser le cluster en cours si sa config et l'identité *run as* n'ont pas changé ; sinon un nouveau cluster est créé (ex. `my_job_cluster_v1`). Le repair d'un run terminé crée toujours un nouveau cluster.

## System tables `system.lakeflow`
| Table | Contenu | Type | Rétention |
|---|---|---|---|
| `jobs` | Jobs du compte | SCD2 | 395 jours |
| `job_tasks` | Tâches des jobs | SCD2 | 395 jours |
| `job_run_timeline` | Runs de jobs | Immutable | 395 jours |
| `job_task_run_timeline` | Runs de tâches | Immutable | 395 jours |
| `pipelines` | Pipelines | SCD2 | Indéfinie |
| `pipeline_update_timeline` | Updates de pipelines | Immutable | 395 jours |

- Le schéma s'appelait autrefois **`system.workflow`**.
- SCD2 : chaque modification ajoute une ligne. La dernière version d'une entité est conservée même au-delà de la rétention. Un job supprimé = nouvelle ligne avec `delete_time` renseigné.
- Données **régionales** : on ne voit que les jobs de la région du workspace.
- Latence : en général **moins d'une heure** (mesurée depuis `period_end_time` pour les timelines).
- **Découpage horaire** : un run est découpé en tranches d'au plus une heure, plusieurs lignes partagent le même `run_id`. Depuis le **19 janvier 2026**, les tranches sont alignées sur les heures pleines (4:47–5:00, 5:00–6:00…) ; avant, elles partaient de l'heure de début. Les lignes anciennes ne sont pas modifiées.
- `result_state` et `termination_code` ne sont renseignés que sur la **dernière tranche** (`NULL` sinon).
- Un run jamais démarré a `period_start_time = period_end_time` : lire `termination_code`.

Colonnes utiles :
- `job_run_timeline` : `workspace_id`, `job_id`, `run_id`, `period_start_time`, `period_end_time`, `run_type`, `trigger_type`, `run_name`, `result_state`, `termination_code`, `termination_type`, `compute_ids`, `job_parameters`.
- `job_task_run_timeline` : `job_id`, `run_id`, `job_run_id`, `parent_run_id`, `task_key`, `period_*`, `result_state`, `termination_code`, `compute_ids`, `task_parameters`.
- Valeurs de `result_state` : `SUCCEEDED`, `FAILED`, `SKIPPED`, `CANCELLED`, `TIMED_OUT`, `ERROR`, `BLOCKED`, `NULL`.
- Exemples de `termination_code` : `SUCCESS`, `CANCELLED`, `SKIPPED`, `DRIVER_ERROR`, `CLUSTER_ERROR`, `RUN_EXECUTION_ERROR`, `UNAUTHORIZED_ERROR`, `LIBRARY_INSTALLATION_ERROR`, `MAX_CONCURRENT_RUNS_EXCEEDED`, `CLOUD_FAILURE`.
- `trigger_type` : `CRON`, `PERIODIC`, `FILE_ARRIVAL`, `TABLE`, `CONTINUOUS`, `ONETIME`, `ONETIME_RETRY`, `RUN_JOB_TASK`, `MODEL`, `MULTIPLE` (dans `jobs` seulement).
- `run_type` : `JOB_RUN` (toutes les tables), `SUBMIT_RUN` (timelines seulement), `WORKFLOW_RUN` (runs lancés par `dbutils.notebook.run`, dans `job_run_timeline` seulement). `SUBMIT_RUN` et `WORKFLOW_RUN` n'apparaissent pas dans `jobs`.
- ⚠️ Les colonnes de durée de `job_run_timeline` (`run_duration_seconds`…) ne sont remplies que pour les jobs mono-tâche de l'ancienne API ; sinon elles valent 0. On calcule la durée à partir de `period_*`, ou on passe par `job_task_run_timeline`.

### Requête 1 : dernière version de chaque job (pattern SCD2)
```sql
SELECT *
FROM system.lakeflow.jobs
QUALIFY ROW_NUMBER() OVER (PARTITION BY workspace_id, job_id ORDER BY change_time DESC) = 1;
-- Filtrer delete_time IS NULL APRÈS avoir pris la dernière ligne (sous-requête),
-- sinon on récupère l'avant-dernier état des jobs supprimés.
```

### Requête 2 : baseline et dernier run, par job
```sql
WITH runs AS (
  SELECT workspace_id, job_id, run_id,
         MIN(period_start_time) AS start_time,
         SUM(unix_timestamp(period_end_time) - unix_timestamp(period_start_time)) AS duration_s,
         MAX_BY(result_state, period_end_time) AS result_state
  FROM system.lakeflow.job_run_timeline
  WHERE period_start_time > current_timestamp() - INTERVAL 90 DAYS
  GROUP BY ALL
)
SELECT workspace_id, job_id,
       PERCENTILE(duration_s, 0.5)    AS p50_s,
       PERCENTILE(duration_s, 0.95)   AS p95_s,
       MAX_BY(duration_s, start_time) AS last_run_s,
       AVG(CASE WHEN result_state IN ('FAILED','TIMED_OUT','ERROR') THEN 1 ELSE 0 END) AS failure_rate
FROM runs
GROUP BY ALL
ORDER BY last_run_s / p50_s DESC;
```

### Requête 3 : nombre de runs par jour et par résultat (requête de la doc)
```sql
SELECT workspace_id, COUNT(DISTINCT run_id) AS job_count, result_state,
       to_date(period_start_time) AS date
FROM system.lakeflow.job_run_timeline
WHERE period_start_time > CURRENT_TIMESTAMP() - INTERVAL 7 DAYS
  AND result_state IS NOT NULL
GROUP BY ALL;
```

### Requête 4 : tendance mensuelle d'un job
```sql
WITH runs AS (
  SELECT run_id, MIN(period_start_time) AS start_time,
         SUM(unix_timestamp(period_end_time) - unix_timestamp(period_start_time)) AS duration_s
  FROM system.lakeflow.job_run_timeline
  WHERE job_id = '123456789'
  GROUP BY run_id
)
SELECT date_trunc('MONTH', start_time) AS month,
       COUNT(*) AS runs, PERCENTILE(duration_s, 0.5) AS p50_s
FROM runs GROUP BY ALL ORDER BY month;
```

### Requête 5 : tâches les plus longues de la semaine
```sql
SELECT job_id, task_key, run_id,
       SUM(unix_timestamp(period_end_time) - unix_timestamp(period_start_time)) AS duration_s
FROM system.lakeflow.job_task_run_timeline
WHERE period_start_time > current_timestamp() - INTERVAL 7 DAYS
GROUP BY ALL
ORDER BY duration_s DESC
LIMIT 20;
```

### Requête 6 : runs relancés (requête de la doc)
```sql
-- Un run réparé a plusieurs tranches « finales » (result_state non NULL) pour le même run_id.
WITH repaired_runs AS (
  SELECT workspace_id, job_id, run_id, COUNT(*) - 1 AS retries_count
  FROM system.lakeflow.job_run_timeline
  WHERE result_state IS NOT NULL
  GROUP BY ALL
  HAVING retries_count > 0
)
SELECT * FROM repaired_runs ORDER BY retries_count DESC LIMIT 10;
```

- Coût par job : jointure avec **`system.billing.usage`** (`usage_metadata.job_id`, `usage_metadata.job_run_id`). L'attribution est exacte sur job compute ou serverless, approximative sur un all-purpose partagé.

## Tableaux de comparaison / de décision
| Besoin | UI des runs | `system.lakeflow.*` |
|---|---|---|
| Voir le dernier run anormal | ✅ matrix view | Possible |
| Historique > 60 jours | ❌ | ✅ 395 jours |
| Taux d'échec calculé, percentiles | ❌ (lecture visuelle) | ✅ SQL |
| Dashboard, alerte SQL | ❌ | ✅ |
| Logs, sortie, stack trace | ✅ Task run details | ❌ |
| Plusieurs workspaces d'une région | ❌ | ✅ |

| Symptôme dans l'UI | Interprétation | Action |
|---|---|---|
| Tâche *Upstream failed* | Victime d'un échec amont | Remonter à gauche, corriger, **Repair run** |
| Tâche *Excluded* | Branche d'erreur non utilisée | Rien |
| Run *Succeeded with failures* | Échec intermédiaire, feuilles vertes | Trouver la tâche rouge |
| Run *Timed Out* (gris) | Timeout dépassé | Monter le timeout ou optimiser |
| Run *Skipped* | Concurrence atteinte | *Max concurrent runs*, planning, queueing |
| Barre jaune | Waiting for retry | Lire l'erreur de la tentative |
| Barre plus haute depuis une date | Saut brutal | Comparer code/config, Spark UI |
| *Queued* long | Limite de concurrence | Revoir la concurrence |

## Pièges d'examen
- Chercher 5 mois d'historique dans l'UI : elle garde **60 jours**. Il faut les system tables (395 jours).
- Corriger la tâche *Upstream failed* : la cause est **en amont**.
- Croire qu'*Excluded* est une erreur : c'est un **succès** pour l'aval.
- Confondre *Succeeded with failures* avec un succès après retries (qui donne *Succeeded*).
- Relancer tout le job par **Run now** alors que **Repair run** suffit et évite de relancer l'amont.
- Croire que Repair run reprend les **anciens** réglages : il prend les réglages **actuels**.
- Repair run sur un job **mono-tâche** : impossible, on fait *Run now*.
- Ajouter une tâche puis réparer : le graphe doit être identique.
- Confondre **Timeout** (tue le run) et **Duration warning** (alerte seulement).
- Confondre *Timed Out* et **auto-termination** du cluster.
- Oublier que le timeout s'applique **à chaque retry**.
- Calculer une durée en prenant une seule ligne de `job_run_timeline` : un run long a **plusieurs** lignes. Il faut sommer par `run_id`.
- Filtrer `result_state = 'FAILED'` sans savoir qu'il est `NULL` sur les tranches intermédiaires.
- Lire `system.lakeflow.jobs` sans prendre la **dernière** version (SCD2).

## Questions flash
1. Combien de jours d'historique dans l'UI des runs ? Dans `system.lakeflow.job_run_timeline` ?
<details><summary>Réponse</summary>

60 jours dans l'UI ; 395 jours dans les system tables.
</details>

2. Que signifient la hauteur et la couleur d'une barre de *Run total duration* ?
<details><summary>Réponse</summary>

Hauteur = durée du run ; couleur = état (vert succès, rouge échec, rose skipped, jaune waiting for retry, gris pending/canceled/timed out).
</details>

3. Une tâche affiche *Upstream failed*. Où est la cause ?
<details><summary>Réponse</summary>

Dans une tâche amont en échec : la tâche rouge la plus à gauche du graphe.
</details>

4. Une tâche en *Run if = At least one failed* ne s'est pas exécutée. Quel statut, et comment l'aval le compte-t-il ?
<details><summary>Réponse</summary>

*Excluded* ; l'aval le compte comme un succès.
</details>

5. Quand un run est-il *Failed* plutôt que *Succeeded with failures* ?
<details><summary>Réponse</summary>

Quand au moins une tâche **feuille** a échoué. Si toutes les feuilles ont réussi malgré des échecs intermédiaires : *Succeeded with failures*.
</details>

6. Quelles tâches un Repair run relance-t-il, avec quels réglages ?
<details><summary>Réponse</summary>

Les tâches non réussies sélectionnées et leurs dépendantes, avec les réglages **actuels** du job ; les paramètres saisis écrasent les valeurs existantes.
</details>

7. Citez trois limites du Repair run.
<details><summary>Réponse</summary>

Au moins 2 tâches ; aucune tâche concernée encore en cours ; graphe inchangé (pas d'ajout ou suppression de tâche ni de changement de dépendances) ; pas de repair par itération de *For each*.
</details>

8. Timeout de 60 s et 2 retries sur une tâche : combien de temps au maximum par tentative ?
<details><summary>Réponse</summary>

60 s : le timeout s'applique à chaque tentative.
</details>

9. Pourquoi faut-il agréger par `run_id` dans `job_run_timeline` ?
<details><summary>Réponse</summary>

Les runs sont découpés en tranches d'au plus une heure ; un run long a plusieurs lignes, et `result_state` n'est renseigné que sur la dernière.
</details>

10. Quelle phase de la décomposition de durée signale une limite de concurrence ?
<details><summary>Réponse</summary>

**Queued**. *Waiting for resources* correspond à l'attente du compute.
</details>

## Sources
- https://docs.databricks.com/aws/en/jobs/monitor — matrix view, list view, vue Runs globale, statuts, Task run details, 60 jours
- https://docs.databricks.com/aws/en/jobs/run-if — conditions *Run if*, Upstream failed, Excluded, cascade
- https://docs.databricks.com/aws/en/jobs/repair-job-failures — Repair run, limites, repair ID, job clusters
- https://docs.databricks.com/aws/en/jobs/configure-task — timeout, retries, metric thresholds
- https://docs.databricks.com/aws/en/jobs/notifications — notifications, system destinations
- https://docs.databricks.com/aws/en/jobs/diagnose-job-performance — décomposition de la durée, timeline serverless, métriques
- https://docs.databricks.com/aws/en/admin/system-tables/jobs — tables `system.lakeflow.*`, colonnes, découpage horaire, requêtes d'exemple
- https://docs.databricks.com/aws/en/admin/system-tables/jobs-cost — coût des jobs avec les system tables
- https://docs.databricks.com/aws/en/compute/clusters-manage — auto-termination (10 à 43 200 min)
