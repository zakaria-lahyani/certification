# Repair run et surcharge de paramètres — Databricks DE Professional
> Fiche détaillée du sujet « Repair run » de la mind map de [08 — Debugging and Deploying](../08-debugging-deploying.md). Section(s) du guide officiel : **Section 8 — Debugging and Deploying**, objectif 2 (*Analyze the errors and remediate the failed job runs with job repairs and parameter overrides*).

## L'essentiel en 5 lignes
- **Principe** : on corrige la cause, puis le repair relance **ce qui a cassé et son aval**, dans le même run, avec les **réglages actuels**.
- Les tâches réussies ne sont pas rejouées. Chaque tâche relancée **repart du début** : elle doit être idempotente.
- Les **job parameters** saisis dans la boîte de réparation **remplacent** ceux du run d'origine, pour la réparation seulement.
- Impossible : job d'**une seule tâche** (→ *Run now*), tâche **encore en cours**, **graphe modifié**, **itération isolée** d'un For each.
- API `runs/repair` : `rerun_tasks` **ou** `rerun_all_failed_tasks`, et **`latest_repair_id` dès la 2e réparation**. CLI : listes et paramètres via `--json`.

## Ce qui est relancé : tâches non réussies et aval
- Le repair relance les **tâches en échec** (failed, timed out, canceled, skipped / upstream failed…) **et leurs dépendantes**. Les tâches **réussies ne sont pas rejouées** par défaut.
- Avec l'API, on peut aussi viser une tâche **réussie** : la doc indique que les tâches réparables peuvent avoir échoué, été annulées, ignorées **ou réussi** (`rerun_tasks` + éventuellement `rerun_dependent_tasks`).
- Chaque tâche relancée **repart du début** : pas de reprise au milieu d'un notebook. « *Lakeflow Jobs doesn't make tasks idempotent* » : un `append` partiel rejoué crée des doublons (voir [02-erreurs.md](02-erreurs.md), section idempotence).
- Les tâches sont relancées avec les **réglages actuels** du job et des tâches : un chemin de notebook, un code de bundle redéployé ou une config de cluster corrigés **avant** le repair sont pris en compte.
- **Tâches désactivées** : le repair décide selon l'**état de run** de la tâche, pas selon son statut *disabled*. Pour forcer une tâche désactivée, la mettre explicitement dans `rerun_tasks`.

Exemple : `extract → clean → enrich → aggregate → export`, échec sur `aggregate`, `export` en *Upstream failed*.

| Tâche | État du run d'origine | Relancée par le repair ? |
|---|---|---|
| `extract`, `clean`, `enrich` | Succeeded | Non |
| `aggregate` | Failed | **Oui** |
| `export` | Upstream failed | **Oui** (dépendante) |

## Surcharge des job parameters
- Dans l'UI : run en échec → **Repair run** → la boîte liste les tâches cochées et la section **Job parameters**. Les valeurs saisies **remplacent** celles du run d'origine, **pour la réparation uniquement** (la définition du job ne change pas).
- Réparation suivante : la surcharge précédente reste ; pour revenir à la valeur d'origine, **effacer la clé et la valeur** dans la boîte.
- Rappels sur les job parameters :
  - **Job parameter > task parameter** de même clé (« *the job parameter takes precedence* »).
  - Poussés **automatiquement** aux tâches à paramètres clé-valeur (notebook…).
  - Tâches à paramètres en **tableau JSON** (Python script, wheel `parameters`, spark-submit) : il faut les **référencer** explicitement avec `{{job.parameters.<nom>}}`.
  - Clés : seulement alphanumériques et `_ - .` ; valeurs : chaînes, JSON (y compris tableaux) ou **dynamic value references**.
- On peut surcharger les job parameters à trois moments : **Run now with different parameters**, sur le **trigger**, et au **repair**.
- Job sans job parameters (seulement des task parameters) : la boîte propose *Switch to legacy parameters*, déconseillé. Mieux vaut définir des job parameters.

```yaml
# Tâche wheel : la valeur surchargée au repair arrive via la référence dynamique
- task_key: transform
  python_wheel_task:
    package_name: sales_etl
    entry_point: transform
    parameters: ["--run_date", "{{job.parameters.run_date}}"]
```

## Contraintes : au moins deux tâches, graphe figé, tâches terminées

| Contrainte | Conséquence |
|---|---|
| Job d'**au moins 2 tâches** | Job mono-tâche en échec → **Run now** |
| Tâche **encore en cours** | Il faut qu'elle finisse ou soit **annulée** (annulation terminée). Une requête qui contient une tâche non terminée (même dépendante) est **rejetée**. On peut réparer des tâches terminées pendant que d'autres tournent |
| **Graphe** | Ne pas **ajouter ni retirer** de tâches, ni **changer les dépendances** avant de réparer : le graphe doit correspondre au run d'origine |
| `run_id` | Le run doit être **en cours ou terminé** ; un run en cours ne répare que ses tâches terminées |

**Job cluster pendant un repair**
- Réutilisation d'une instance de job cluster **en cours d'exécution** seulement si ses **réglages** et l'identité **run as** n'ont pas changé.
- Sinon, nouvelle instance suffixée (`my_job_cluster_v1`).
- La réparation d'un run **terminé** crée **toujours** une nouvelle instance.

**Historique et durée**
- Chaque réparation a son **repair ID**. Historique : `runs/get` avec `include_history=true` → `repair_history`. Des réparations qui se chevauchent peuvent laisser plusieurs entrées `RUNNING`, qui prennent l'état et l'heure de fin du run à la fin.
- La **Duration** de l'onglet Runs va du **début du premier run** à la **fin de la dernière réparation** (un run échoué deux fois puis réussi compte les trois tentatives).
- *Task run details* montre l'historique de toutes les tentatives de la tâche.

## Pas de repair d'une itération de For each
- « *Individual iterations of a For each task can't be repaired.* » On répare la tâche **For each** entière (toutes ses itérations repartent) ou on corrige le design :
  - **retries** sur la tâche imbriquée pour les erreurs transitoires ;
  - itérations **idempotentes** (`MERGE`, `replaceWhere`) pour que relancer tout le For each soit sans danger ;
  - ou découpage en plusieurs jobs si une itération isolée doit pouvoir être relancée.
- Control flow (If/Else, For each) : [../01-code-python-sql/06-jobs.md](../01-code-python-sql/06-jobs.md).

## API `runs/repair` et `latest_repair_id`
`POST /api/2.2/jobs/runs/repair` (GA)

| Champ | Type / défaut | Rôle |
|---|---|---|
| `run_id` | int64, **obligatoire** | Run à réparer (en cours ou terminé) |
| `rerun_tasks` | liste de `task_key` | Tâches à relancer |
| `rerun_all_failed_tasks` | bool, `false` | Toutes les tâches en échec ; **incompatible** avec `rerun_tasks` |
| `rerun_dependent_tasks` | bool, `false` | Relance aussi les dépendantes des tâches de `rerun_tasks`, **même réussies**. La référence API précise : « *Can be also used in combination with `rerun_all_failed_tasks`* » |
| `latest_repair_id` | int64 | Inutile à la 1re réparation, **requis pour les suivantes** du même run |
| `job_parameters` | objet | Surcharge des job parameters |
| `pipeline_params` | objet | `full_refresh`, `refresh_selection`, `full_refresh_selection`, `reset_checkpoint_selection`, `refresh_flow_selection` |
| `performance_target` | string | Serverless : `PERFORMANCE_OPTIMIZED`, `STANDARD`, `COST_OPTIMIZED` (Beta) ; remplace le réglage du job |

Réponse : `{ "repair_id": 734650698524280 }`, à passer en `latest_repair_id` à la réparation suivante pour les garder **séquentielles**.

```json
POST /api/2.2/jobs/runs/repair
{
  "run_id": 987654,
  "latest_repair_id": 734650698524280,
  "rerun_tasks": ["transform"],
  "rerun_dependent_tasks": true,
  "job_parameters": { "run_date": "2027-03-01" }
}
```

```json
// Tâche pipeline : reconstruire une table et réinitialiser le checkpoint d'un flow
{
  "run_id": 987654,
  "rerun_tasks": ["refresh_pipeline"],
  "pipeline_params": {
    "full_refresh_selection": ["silver.orders"],
    "reset_checkpoint_selection": ["orders_flow"]
  }
}
```

Erreurs de requête classiques :
- `rerun_tasks` **et** `rerun_all_failed_tasks: true` ensemble → rejet.
- 2e réparation sans `latest_repair_id` → rejet.
- `job_id` à la place de `run_id` : le repair porte sur un **run**.
- `include_history` est un paramètre de **`runs/get`**, pas de `runs/repair`.

## CLI `repair-run` et `--json`
```bash
# État des tâches et historique des réparations
databricks jobs get-run 987654 --include-history
databricks jobs get-run 987654 --include-resolved-values     # paramètres résolus

# Toutes les tâches en échec (1re réparation)
databricks jobs repair-run 987654 --rerun-all-failed-tasks

# Réparation suivante, avec les dépendantes, sans attendre la fin
databricks jobs repair-run 987654 --rerun-all-failed-tasks --rerun-dependent-tasks \
  --latest-repair-id 734650698524280 --no-wait

# Liste de tâches + surcharge de paramètres : seulement via --json
databricks jobs repair-run --json @repair.json
```

| Flag de `repair-run` | Rôle |
|---|---|
| `--rerun-all-failed-tasks` | `rerun_all_failed_tasks: true` |
| `--rerun-dependent-tasks` | `rerun_dependent_tasks: true` |
| `--latest-repair-id int` | `latest_repair_id` |
| `--performance-target` | `PERFORMANCE_OPTIMIZED` / `STANDARD` |
| `--no-wait` | Ne pas attendre `TERMINATED` ou `SKIPPED` |
| `--timeout duration` | Attente max, défaut **20m0s** |
| `--json` | Corps JSON inline ou `@fichier` |

- **Pas** de `--rerun-tasks` ni de `--job-parameters` : `rerun_tasks`, `job_parameters` et `pipeline_params` passent par `--json`.
- Avec `--json`, `run_id` se met **dans le JSON** : le CLI refuse alors l'argument positionnel (« *when --json flag is specified, no positional arguments are allowed. Provide 'run_id' in your JSON input* »).
- `run-now` a la même famille de flags (`--json`, `--no-wait`, `--timeout`, `--performance-target`, `--idempotency-token`).

## Repair ou autre chose ? Alternatives
**Run now with different settings**
- Choisir **quelles tâches** lancer, **surcharger** les job parameters existants ou en **ajouter**, régler *Performance optimized* (serverless). Crée un **nouveau run** (nouvel historique).
- Sous-ensemble de tâches : `my_task` seule, `+my_task` (avec l'amont), `my_task+` (avec l'aval), `+my_task+` (les deux). API : champ **`only`** de `jobs/run-now` ; bundle : `databricks bundle run my_job --only +task_1,task_2+`. L'expansion `+` **exclut les tâches désactivées** (les sélectionner explicitement).

**Retries**
- Pour les erreurs **transitoires** fréquentes : retries sur la tâche (`max_retries`, `min_retry_interval_millis`, `retry_on_timeout`) plutôt qu'un repair manuel à chaque fois. Les jobs streaming doivent être configurés pour **redémarrer automatiquement**.

**Jobs continus**
- Après des échecs consécutifs : **backoff exponentiel** ; *Job details* montre le nombre d'échecs et le délai avant le prochain essai. **Restart run** annule le run actif, réinitialise la période de retry et démarre un nouveau run.

## Tableaux de comparaison / de décision

| Situation | Action |
|---|---|
| Dernière tâche d'un job multi-tâches en échec, cause corrigée | **Repair run** |
| Mauvais job parameter (date, chemin, région) | **Repair run + surcharge** dans la boîte |
| Job à **une seule** tâche | **Run now** (avec d'autres paramètres si besoin) |
| Une tâche **réussie** a produit des données fausses, relancer avec l'aval | API `rerun_tasks` + `rerun_dependent_tasks: true` |
| Une itération de For each sur 200 a échoué | Réparer le For each entier (itérations idempotentes) ou retries |
| Tâche pipeline à reconstruire | Repair avec `pipeline_params.full_refresh` ou `full_refresh_selection` |
| Il faut **ajouter** une tâche ou changer une dépendance | Modifier le job puis **Run now** |
| Relancer une partie du DAG hors échec | **Run now** avec `only` / `--only` |
| Tâche encore en cours | L'annuler (et attendre la fin de l'annulation) avant de réparer |
| Erreurs transitoires fréquentes | **Retries** sur la tâche |
| Job continu en backoff | **Restart run** |

| | Repair run | Run now (différents paramètres) |
|---|---|---|
| Nouveau run ? | Non, même `run_id` + `repair_id` | Oui |
| Tâches réussies rejouées ? | Non (sauf `rerun_tasks`) | Oui, sauf sous-ensemble `only` |
| Job mono-tâche | Non supporté | Oui |
| Après modification du graphe | Non | Oui |
| Surcharge des job parameters | Oui | Oui (+ ajout) |

## Pièges d'examen
- Relancer **tout le job** après l'échec de la dernière tâche : **Repair run** évite de rejouer les tâches réussies.
- **Repair d'un job à une seule tâche** : non supporté → Run now.
- **Ajouter une tâche puis réparer** : le graphe doit rester identique.
- **Réparer une seule itération d'un For each** : impossible.
- **Deuxième appel `runs/repair` sans `latest_repair_id`** : rejeté.
- **`rerun_tasks` + `rerun_all_failed_tasks`** ensemble : exclusifs.
- Inventer `databricks jobs repair-run --rerun-tasks` ou `--job-parameters` : ces flags n'existent pas.
- Croire qu'un repair sans surcharge « corrige » un mauvais paramètre : la **même valeur** est réutilisée.
- Croire que le repair reprend la tâche là où elle s'est arrêtée : elle **repart du début**.
- Croire que la surcharge d'un task parameter gagne sur un job parameter de même clé : c'est le **job parameter** qui gagne.

## Questions flash
1. Quelles tâches un repair relance-t-il par défaut ?
<details><summary>Réponse</summary>

Les tâches **non réussies** et leurs **dépendantes** ; les tâches réussies ne sont pas rejouées.
</details>

2. Avec quels réglages les tâches réparées tournent-elles ?
<details><summary>Réponse</summary>

Les **réglages actuels** du job et des tâches : une correction faite avant le repair est prise en compte.
</details>

3. Comment revenir à la valeur d'origine d'un paramètre surchargé lors d'une réparation précédente ?
<details><summary>Réponse</summary>

**Effacer la clé et la valeur** dans la boîte *Repair job run*.
</details>

4. Un job d'une seule tâche a échoué. Peut-on le réparer ?
<details><summary>Réponse</summary>

Non : le repair exige **au moins 2 tâches**. Utiliser **Run now**.
</details>

5. Quand `latest_repair_id` est-il obligatoire ?
<details><summary>Réponse</summary>

À partir de la **deuxième** réparation du même run ; c'est le `repair_id` renvoyé par la réparation précédente.
</details>

6. Comment relancer une tâche réussie et tout son aval par l'API ?
<details><summary>Réponse</summary>

`rerun_tasks: ["<tâche>"]` + `rerun_dependent_tasks: true`.
</details>

7. Comment passer une liste de tâches et des job parameters au CLI ?
<details><summary>Réponse</summary>

`databricks jobs repair-run --json @repair.json` : il n'existe pas de flag pour `rerun_tasks` ni pour les paramètres.
</details>

8. Comment forcer une tâche désactivée pendant un repair ?
<details><summary>Réponse</summary>

L'inclure explicitement dans `rerun_tasks` : le repair se base sur l'état du run, pas sur le statut *disabled*.
</details>

9. Un repair d'un run terminé peut-il réutiliser le job cluster d'origine ?
<details><summary>Réponse</summary>

Non : la réparation d'un run **terminé** crée toujours une **nouvelle instance** (ex. `my_job_cluster_v1`).
</details>

10. Comment relancer seulement `task_b` et toute son aval sans échec préalable ?
<details><summary>Réponse</summary>

**Run now** sur un sous-ensemble : `only: ["task_b+"]` (API) ou `databricks bundle run my_job --only task_b+`.
</details>

## Points non confirmés
- Le détail des tâches couvertes par `rerun_all_failed_tasks` (tâches *upstream failed*, dépendantes) n'est pas décrit : la référence API dit seulement « *repair all failed tasks* ». Dans l'UI, la boîte coche les tâches non réussies **et** leurs dépendantes. Pour être explicite par l'API : `rerun_tasks` + `rerun_dependent_tasks: true`.

## Sources
- https://github.com/databricks/cli/blob/main/cmd/workspace/jobs/jobs.go — `repair-run` : avec `--json`, aucun argument positionnel, `run_id` dans le JSON
- https://docs.databricks.com/aws/en/jobs/repair-job-failures — tâches relancées, réglages actuels, surcharge et effacement des paramètres, contraintes (2 tâches, tâches en cours, graphe, For each), job cluster, repair ID, durée, tâches désactivées, jobs continus
- https://docs.databricks.com/api/jobs/v2/repair.md — `POST /api/2.2/jobs/runs/repair` : champs, exclusivité, `latest_repair_id`, `pipeline_params`, `performance_target`, `repair_id`
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/jobs-commands — `repair-run`, `get-run --include-history / --include-resolved-values`, `run-now`, flags et timeout 20m
- https://docs.databricks.com/aws/en/jobs/job-parameters — job parameter > task parameter, pushdown, `{{job.parameters.<name>}}`, surcharge au repair
- https://docs.databricks.com/aws/en/jobs/run-now — Run now with different settings, sous-ensemble `+task`, champ `only`, `--only`
- https://docs.databricks.com/aws/en/dev-tools/cli/bundle-commands — `bundle run --only`, `--params`
- https://docs.databricks.com/aws/en/structured-streaming/query-recovery — redémarrage automatique des jobs streaming
