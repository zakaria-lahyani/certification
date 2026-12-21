# 8. Debugging and Deploying — 10 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md)

~6 questions. Deux réflexes : **le bon outil de diagnostic pour le bon symptôme**, et **bundles pour déployer**. Les bases (Spark UI, statuts de run, codes d'erreur cluster, anatomie d'un bundle, variables, modes, CLI, Git folders) sont dans les fiches Associate : [05 — CI/CD](../../01-databricks-de-associate/topics/05-cicd.md) et [06 — Troubleshooting](../../01-databricks-de-associate/topics/06-troubleshooting-optimization.md). Cette fiche va **plus loin** : scénarios, repair en profondeur, bundles Python avec wheel, `generate` / `bind`, Git folder de prod.

## Fiches détaillées par sujet
- [Diagnostic](08-debugging-deploying/01-diagnostic.md) — quel outil pour quel symptôme : Spark UI (skew, spill, executors), driver logs, event log du compute, log delivery, query profile, tables système, event log du pipeline
- [Erreurs](08-debugging-deploying/02-erreurs.md) — OOM driver / executor, permissions et `run_as`, schema mismatch, checkpoint incompatible, conflits d'écriture Delta, idempotence
- [Repair run](08-debugging-deploying/03-repair-run.md) — tâches relancées, surcharge des job parameters, contraintes, API `runs/repair` et `latest_repair_id`, CLI `repair-run`, alternatives (Run now, retries)
- [Bundles](08-debugging-deploying/04-bundles.md) — validate / plan / deploy / run / destroy, modes development / production, état et lock, migration vers le moteur direct, generate + bind, `run_as`, CI OIDC / M2M, erreurs de déploiement
- [Git folders](08-debugging-deploying/05-git-folders.md) — flux admin / user / merge, Git folder de prod en Can Run, `repos update` branche / tag, jobs à source Git, bundles recommandés

## Ce qu'il faut maîtriser

**Objectifs officiels :**
1. Trouver l'info de diagnostic pertinente : **Spark UI, logs de cluster, tables système, query profile**.
2. Analyser l'erreur et réparer le run : **repair run** + **surcharge de paramètres**.
3. Déployer avec les **Declarative Automation Bundles** (ex-Databricks Asset Bundles).
4. CI/CD Git avec les **Git folders** (ex-Repos) pour déployer notebooks et code.

### 1. Sources de diagnostic : laquelle pour quelle question ?
| Source | Ce qu'elle montre | Compute | Rétention / accès |
|---|---|---|---|
| **Spark UI** — Jobs / Stages / Executors / SQL / Structured Streaming | Un run précis : stage le plus long, skew (Max ≥ 1,5 × 75e percentile), spill, GC, executors perdus, plan physique, input rate vs processing rate | **Classique uniquement** | Onglet du compute ou lien depuis *Task run details*. Après un restart, la Spark UI montre le nouveau cluster |
| **Driver logs** — stdout, stderr, log4j | `print`, stack traces Python/JVM, `OutOfMemoryError`, erreurs de librairie | Classique | Onglet *Driver logs* du compute |
| **Compute event log** | Cycle de vie : création, resize, autoscaling, perte de spot, **raison de terminaison** | Classique | **60 jours**, export CSV (10 000 lignes max) |
| **Cluster log delivery** | Driver, workers et events **persistés** dans `<dest>/<cluster-id>/…`, y compris `init_scripts` | Classique (all-purpose **et** job) | Livraison toutes les **5 min**. Destination recommandée : **Volume UC** (S3/ADLS possible, DBFS = legacy) |
| **Metrics** du compute | CPU, mémoire, réseau par nœud, collectés chaque minute | Classique | Onglet *Metrics* |
| `system.compute.node_timeline` | Les mêmes métriques en SQL, sur la durée | Classique | Table système |
| **Query profile** + *Performance insights* | Opérateurs, temps, lignes, fichiers lus / élagués, spill, shuffle, `DATA_SKEW`, `DATA_SPILL`… | **Warehouse SQL et serverless** | Query history → requête → *See query profile* |
| `system.query.history` | Toutes les requêtes : `execution_status` (`FINISHED`/`FAILED`/`CANCELED`), `error_message`, `total_duration_ms`, `read_bytes`, `spilled_local_bytes`, `query_source.job_info.job_id` | Warehouses, serverless (notebooks, jobs, pipelines), pipelines classiques | Table système |
| `system.lakeflow.job_run_timeline` / `job_task_run_timeline` | Tendances : taux d'échec, durées, `result_state`, `termination_code` sur des mois | Tous | **395 jours** (UI des runs : 60 jours) |
| **Pipeline event log** | `event_type` (`flow_progress`, `update_progress`…), erreurs, expectations, lineage | Pipelines | `event_log('<pipeline_id>')` ou `event_log(TABLE(cat.sch.table))` |
| **Task run details** | Sortie de la tâche, message d'erreur, paramètres résolus, liens logs / Spark UI / query history | Tous | Page du run |

- Démarche : **Task run details** (message) → si Spark : **Spark UI** (classique) ou **query profile** (serverless/SQL) → si le cluster ne démarre pas : **event log** + **logs d'init script** → si c'est récurrent : **tables système**.
- ⚠️ Les logs d'init script ne sont disponibles que si la **log delivery était configurée avant l'échec**.
- ⚠️ Volume comme destination de logs : compute UC en mode *Standard* ou *Dedicated* assigné à un user (pas à un groupe), avec `READ VOLUME` + `WRITE VOLUME`.
- `statement_text` de `system.query.history` est `<REDACTED>` sauf pour les admins de compte ou le groupe `databricks_pii_access`.

```sql
-- Quelles tâches échouent le plus, et pourquoi, sur 90 jours ?
SELECT job_id, task_key, termination_code, COUNT(DISTINCT run_id) AS failures
FROM system.lakeflow.job_task_run_timeline
WHERE period_start_time > current_timestamp() - INTERVAL 90 DAYS
  AND result_state IN ('FAILED', 'TIMED_OUT', 'ERROR')
GROUP BY ALL ORDER BY failures DESC;

-- Requêtes SQL serverless en échec d'un job donné
SELECT start_time, execution_status, error_message, total_duration_ms
FROM system.query.history
WHERE query_source.job_info.job_id = '123456' AND execution_status = 'FAILED';
```

### 2. Erreurs classiques : symptôme → où regarder → fix
| Symptôme / message | Où regarder | Cause | Fix |
|---|---|---|---|
| *The spark driver has stopped unexpectedly*, `java.lang.OutOfMemoryError` dans log4j du driver | Driver logs, event log | `collect()`, `toPandas()`, broadcast trop gros, boucle Python | Rester distribué (join, écrire en table), driver plus gros. **Des workers en plus ne changent rien** |
| `ExecutorLostFailure`, *Container killed… exceeding memory limits* | Spark UI → Executors, Stages | Partitions trop grosses, skew, UDF, état streaming | `shuffle.partitions=auto` ou plus, salting / AQE, plus de mémoire **par cœur** |
| 1 tâche à 20 min, médiane à 20 s | Stage → Summary Metrics | **Skew** | Join : AQE skew join, broadcast. `groupBy` : salting |
| `ModuleNotFoundError`, *ResolutionImpossible* | Sortie de la tâche, onglet Libraries | Lib absente de l'environnement, conflit de versions | Déclarer et épingler la lib dans l'**environment** de la tâche serverless, `libraries` de la tâche ou du bundle |
| `PERMISSION_DENIED`, *User does not have USE SCHEMA / SELECT…* | Message d'erreur, identité **Run as** du job | Le `run_as` (souvent un SP) n'a pas les droits UC | `GRANT` au SP (`USE CATALOG`, `USE SCHEMA`, `SELECT`/`MODIFY`), pas au développeur |
| `DELTA_METADATA_MISMATCH` (*A schema mismatch detected when writing*), `DELTA_FAILED_TO_MERGE_FIELDS` (type incompatible) | Message d'erreur | Colonne ajoutée ou type changé à la source | `mergeSchema` / évolution de schéma explicite, `CAST`, ou corriger la source |
| Stream qui ne redémarre pas après un changement de code | Driver logs, message de démarrage | Changement **interdit** avec le même checkpoint : clés de `groupBy`, clés de dédup, type de jointure stream-stream, schéma d'état, source ou sink changés | **Nouveau checkpoint** (le stream repart de zéro : prévoir le backfill). Autorisé : ajouter un filtre, changer le trigger ou un rate limit |
| `ConcurrentAppendException` | Message d'erreur, `DESCRIBE HISTORY` | Une autre écriture a ajouté des fichiers que l'opération a lus | Conditions **disjointes** (prédicat de partition explicite dans le `MERGE`), row-level concurrency |
| `ConcurrentDeleteReadException` / `ConcurrentDeleteDeleteException` | Idem | Fichiers lus / supprimés réécrits par un autre `MERGE`/`UPDATE`/`DELETE` ou une compaction | Idem, retry **sur l'opération qui lit** (`MERGE`, `UPDATE`, `DELETE`) |
| `MetadataChangedException` | Idem | `ALTER TABLE` ou écriture qui change le schéma en parallèle | Sérialiser les changements de schéma |
| `ConcurrentTransactionException` | Idem | **Deux streams partagent le même checkpoint** | Un checkpoint par requête, jamais partagé |
| Doublons après une relance | Données | Tâche non idempotente rejouée (repair repart du début de la tâche) | `MERGE`, `replaceWhere`, overwrite, `txnAppId` / `txnVersion` dans `foreachBatch` |
| Cluster *Terminated* au démarrage | Event log → code | Quota, capacité, init script, réseau | Voir la table des codes de la [fiche Associate 06](../../01-databricks-de-associate/topics/06-troubleshooting-optimization.md) |

- **Row-level concurrency** : activée automatiquement si **DBR 14.3 LTS+**, table **non partitionnée** (donc compatible Liquid Clustering) et **deletion vectors** activés. Les conflits se jugent alors à la ligne, plus au fichier.
- Les conflits n'arrivent que si deux opérations touchent les **mêmes fichiers**.

### 3. Repair run en profondeur
**Ce qui est relancé**
- Les tâches **non réussies** (failed, canceled, timed out, upstream failed…) et leurs **dépendantes**. Les tâches réussies ne sont pas rejouées.
- Chaque tâche relancée repart **du début**, avec les **réglages actuels** du job et des tâches : on corrige le code ou la config, puis on répare.
- La réparation se base sur l'**état du run** de la tâche, pas sur son statut *disabled*. Pour forcer une tâche désactivée, il faut la mettre dans `rerun_tasks`.

**Paramètres**
- Les valeurs saisies dans la boîte **Repair job run** **remplacent** celles du run d'origine, seulement pour la réparation.
- Lors d'une réparation suivante, on revient à la valeur d'origine en **effaçant la clé et la valeur** dans la boîte.
- Ce sont des **job parameters**. Un job parameter **gagne sur un task parameter de même clé**, et il est poussé automatiquement aux tâches à paramètres clé-valeur (notebook…). Les tâches à paramètres en **liste** (wheel `parameters`, script Python) doivent le référencer : `{{job.parameters.run_date}}`.
- Job sans job parameters (seulement des task parameters) : la boîte propose *Switch to legacy parameters*, déconseillé.

**Contraintes**
- Job d'**au moins 2 tâches**. Job à une seule tâche → **Run now**.
- Une tâche **encore en cours** ne peut pas être réparée : il faut qu'elle finisse ou soit annulée. On peut réparer les tâches terminées pendant que d'autres tournent. Une requête qui inclut une tâche non terminée (même dépendante) est rejetée.
- **Ne pas ajouter ni retirer de tâches, ni changer les dépendances** avant de réparer.
- **Impossible de réparer une itération isolée d'un For each**.
- Job cluster : réutilisé seulement si ses réglages et le *run as* n'ont pas changé. La réparation d'un run **terminé** crée toujours une nouvelle instance (`my_job_cluster_v1`).
- Chaque réparation a son **repair ID**. La durée affichée va du premier run à la fin de la dernière réparation.
- Historique : `runs/get` avec `include_history=true` → `repair_history`.

**API `POST /api/2.2/jobs/runs/repair`**
| Champ | Rôle |
|---|---|
| `run_id` (obligatoire) | Run à réparer |
| `rerun_tasks` | Liste des `task_key` à relancer |
| `rerun_all_failed_tasks` | `true` = toutes les tâches en échec. **Exclusif** avec `rerun_tasks` |
| `rerun_dependent_tasks` | Relance aussi les dépendantes des tâches choisies, **même si elles avaient réussi**. Combinable avec `rerun_all_failed_tasks` |
| `latest_repair_id` | Pas requis pour la 1re réparation, **obligatoire ensuite** (= `repair_id` renvoyé par la précédente) |
| `job_parameters` | Surcharge des job parameters, ex. `{"run_date": "2027-03-01"}` |
| `pipeline_params` | Pour une tâche pipeline : `full_refresh`, `refresh_selection`, `full_refresh_selection`, `reset_checkpoint_selection`… |
| `performance_target` | Mode serverless : `PERFORMANCE_OPTIMIZED` / `STANDARD` |

Réponse : `repair_id`.

**CLI** (vérifié) : `databricks jobs repair-run RUN_ID` avec `--rerun-all-failed-tasks`, `--rerun-dependent-tasks`, `--latest-repair-id`, `--no-wait`, `--timeout`, `--performance-target`, `--json`. Il n'y a **pas** de flag pour `rerun_tasks` ni pour les paramètres : on passe par `--json`.
```bash
databricks jobs get-run 987654 --include-history      # repair_history, état des tâches
databricks jobs repair-run 987654 --rerun-all-failed-tasks
databricks jobs repair-run --json @repair.json        # run_id dans le JSON, pas en argument
```
```json
{ "run_id": 987654, "latest_repair_id": 734650698524280,
  "rerun_tasks": ["transform"], "rerun_dependent_tasks": true,
  "job_parameters": { "run_date": "2027-03-01" } }
```
- (à vérifier) Avec le CLI Go, quand `--json` est fourni, `run_id` se met dans le JSON et non en argument positionnel (comportement habituel des commandes générées).
- (à vérifier) Le détail exact des tâches incluses par `rerun_all_failed_tasks` pour les tâches *upstream failed* n'est pas documenté. Dans l'UI, la boîte liste les tâches non réussies **et** leurs dépendantes.

**Repair ou autre chose ? Table de décision**
| Situation | Action |
|---|---|
| Tâche finale d'un job multi-tâches en échec, cause corrigée | **Repair run** |
| Mauvais paramètre (date, chemin) | **Repair run + surcharge** du job parameter |
| Job à **une seule** tâche | **Run now** (avec d'autres paramètres si besoin) |
| Une tâche **réussie** a produit des données fausses, il faut la relancer avec l'aval | API `rerun_tasks` + `rerun_dependent_tasks: true` |
| Une itération de For each sur 200 a échoué | Pas de repair d'itération : réparer la tâche For each, ou rendre l'itération idempotente / avec retries |
| Tâche pipeline à reconstruire | Repair avec `pipeline_params.full_refresh` |
| Il faut **ajouter** une tâche ou changer les dépendances | Modifier le job puis **Run now** (pas de repair après un changement du graphe) |
| Relancer seulement une partie du DAG, hors échec | **Run now** sur un sous-ensemble : `only` (API), `--only +task_a,task_b+` (`bundle run`) ; `+x` = avec l'amont, `x+` = avec l'aval |
| Erreurs transitoires fréquentes | **Retries** sur la tâche (pas un repair manuel à chaque fois) |

- **Run now with different parameters** : surcharge des job parameters (et ajout de nouveaux) pour **ce** run, choix des tâches à lancer, mode performance serverless.

### 4. Declarative Automation Bundles au niveau Pro
Rappels (fiche Associate) : `bundle` / `include` / `variables` / `resources` / `targets`, priorité `--var` > `BUNDLE_VAR_` > `variable-overrides.json` > target > `default`, modes development / production, V-D-R (validate → deploy → run).

**Projet Python avec wheel**
```
sales_etl/
├── databricks.yml
├── pyproject.toml          # [project.scripts] → entry points du wheel
├── src/sales_etl/main.py
├── resources/sales.job.yml
└── tests/
```
```yaml
# databricks.yml (extrait)
artifacts:
  sales_wheel:
    type: whl                 # whl | jar | tgz
    build: uv build --wheel   # commande locale, lancée avant l'upload
    path: .                   # relatif au fichier de config
    # dynamic_version: true   # patch la version du wheel (timestamp) pour éviter le cache
sync:
  exclude: ["tests/**", "*.ipynb_checkpoints"]   # syntaxe .gitignore, en plus du .gitignore
```
```yaml
# resources/sales.job.yml — job serverless
resources:
  jobs:
    sales_job:
      name: sales-job-${bundle.target}
      parameters:
        - { name: run_date, default: "2027-01-15" }
      environments:
        - environment_key: default
          spec:
            environment_version: "2"
            dependencies:
              - ../dist/*.whl          # relatif à CE fichier YAML
      tasks:
        - task_key: transform
          environment_key: default     # obligatoire pour un wheel sur serverless
          python_wheel_task:
            package_name: sales_etl
            entry_point: transform     # = clé de [project.scripts]
            parameters: ["--run_date", "{{job.parameters.run_date}}"]
```
- Sur compute classique : `libraries: - whl: ../dist/*.whl` dans la tâche.
- `bundle deploy` : lance le `build`, uploade le wheel sous `${workspace.root_path}/artifacts/.internal/`, synchronise les fichiers, crée ou met à jour les ressources.
- `artifacts_dynamic_version` (preset) ou `artifacts.<nom>.dynamic_version` : évite qu'un cluster garde l'**ancien wheel en cache** quand la version n'a pas changé.
- `sync.include` réintègre ce que `.gitignore` exclut (ex. un fichier généré). `sync.exclude` s'applique par-dessus. `sync.paths` peut pointer hors de la racine du bundle.

**Ressources au-delà des jobs**
```yaml
resources:
  schemas:
    sales:
      catalog_name: main
      name: sales_${bundle.target}
      grants:
        - principal: data-analysts
          privileges: [USE_SCHEMA, SELECT]
  volumes:
    landing:
      catalog_name: main
      schema_name: ${resources.schemas.sales.name}
      name: landing
      volume_type: MANAGED
  pipelines:
    sales_pipeline:
      catalog: main
      schema: ${resources.schemas.sales.name}
      serverless: true
      libraries:
        - file: { path: ../src/pipeline.py }
```
- Autres types : `dashboards`, `apps`, `secret_scopes`, `sql_warehouses`, `quality_monitors`, `registered_models`…
- ⚠️ `bundle destroy` supprime aussi les **schémas et volumes** déclarés. Une ressource avec un réglage `lifecycle` peut être protégée de la suppression (à vérifier : clé exacte et types supportés).
- `presets.tags` ne s'applique pas aux schémas.

**Identités : déploiement vs exécution**
- Identité de **déploiement** = celle qui lance le CLI (en CI : un SP en OAuth M2M ou fédération).
- Identité d'**exécution** = `run_as` (`user_name` ou `service_principal_name` ; `group_name` seulement au niveau d'un job ou pipeline). Si elle diffère de l'identité de déploiement, seuls **jobs et pipelines** sont supportés. Pas de `run_as` pour les model serving endpoints.
- Un non-admin ne peut mettre que **son propre email** en `user_name`. Pour `service_principal_name`, il faut déployer avec ce SP ou avoir **CAN_USE** sur le SP.
- `permissions` (top-level ou target) : `CAN_VIEW`, `CAN_RUN`, `CAN_MANAGE` sur toutes les ressources.

**Targets multi-workspaces**
```yaml
targets:
  dev:
    mode: development
    default: true
    workspace: { host: https://adb-111.azuredatabricks.net }
  prod:
    mode: production
    git: { branch: main }
    workspace:
      host: https://adb-222.azuredatabricks.net
      root_path: /Workspace/Shared/.bundle/${bundle.name}/${bundle.target}
    run_as: { service_principal_name: "<application-id>" }
    presets:
      artifacts_dynamic_version: true
```
| `mode: development` | `mode: production` |
|---|---|
| Préfixe `[dev <short_name>]` + tag `dev` (sauf fichiers et notebooks) | Pipelines vérifiés `development: false` |
| Pipelines `development: true` | Branche Git = `git.branch` du target (`--force` pour passer outre) |
| **Schedules et triggers en pause** | SP recommandé en `run_as`. Sans SP : `run_as` et `permissions` obligatoires, chemins non liés à un user |
| Runs concurrents autorisés, **deployment lock désactivé** | **Pas d'override de cluster** (`--cluster-id` interdit) |
| `--cluster-id` autorisé | Lock actif (`--force-lock` après un deploy interrompu) |

- `presets` : `name_prefix`, `trigger_pause_status`, `jobs_max_concurrent_runs`, `pipelines_development`, `tags`, `artifacts_dynamic_version`. Priorité : **ressource > presets > mode**. `source_linked_deployment` est déprécié au profit de `workspace.sync_mode`.

**Commandes avancées**
| Commande | Usage Pro |
|---|---|
| `bundle plan -t prod` | Affiche `create` / `update` / `delete` par ressource **sans rien changer**. Vérifier qu'un bind a marché (update, pas create) |
| `bundle deploy --fail-on-active-runs` | Refuse de déployer si un job ou pipeline du bundle tourne |
| `bundle deploy --auto-approve` | Obligatoire en CI quand un deploy supprime ou recrée des ressources (pas de prompt) |
| `bundle generate job --existing-job-id <id>` | Écrit le YAML dans `resources/` et télécharge le code dans `src/`. Aussi `pipeline`, `dashboard`, `app`. `--bind` pour lier dans la foulée |
| `bundle deployment bind <clé> <id>` / `unbind <clé>` | Lie la clé du bundle à la ressource existante. ID : numérique (job), UUID (pipeline), `catalog.schema` (schéma), `catalog.schema.volume` (volume) |
| `bundle run <clé> --params k=v` | Lance avec des job parameters ; `--only` pour un sous-ensemble de tâches ; `--restart` annule et relance |
| `bundle deployment migrate` | Passe du moteur Terraform au **moteur direct** (automatique avec les CLI récents) |

- ⚠️ **Deploy avant bind = job en double.** L'ordre : `generate` → `bind` → `plan` (doit montrer `update`) → `deploy`.
- Même job dans deux workspaces : `bind my_job <dev_id> -t dev` puis `bind my_job <prod_id> -t prod`.

**Déployer depuis la CI**
- **OAuth M2M** : `DATABRICKS_HOST`, `DATABRICKS_CLIENT_ID`, `DATABRICKS_CLIENT_SECRET` (SP).
- **Workload identity federation** (recommandée, aucun secret stocké) sur GitHub Actions : `permissions: id-token: write`, `DATABRICKS_AUTH_TYPE: github-oidc`, `DATABRICKS_CLIENT_ID`, `DATABRICKS_HOST`. Le SP a une **federation policy** dont le *subject* doit correspondre exactement au token (ex. `repo:org/repo:environment:prod`).
- Workflow complet GitHub Actions : voir la [fiche Associate 05](../../01-databricks-de-associate/topics/05-cicd.md).

### 5. CI/CD avec les Git folders (ex-Repos)
| Flux | Qui | Quoi |
|---|---|---|
| **Admin** | Admin | Crée le **Git folder de prod** hors des dossiers utilisateurs (ex. `/Workspace/Production/sales_etl`), sur la branche de déploiement, avec un **SP** qui a un Git credential |
| **User** | Chaque dev | Clone dans `/Workspace/Users/<email>/`, **sa** branche de feature, Commit & Push, PR **chez le provider** |
| **Merge** | Automatisation | Après merge, met à jour le Git folder de prod |

- Droits sur le Git folder de prod : **Can Run** pour les utilisateurs du projet et le SP d'automatisation, *Can View* optionnel pour tous. Seuls les admins et SP le modifient.
- Mise à jour du Git folder de prod :
  - CI externe : `databricks repos update /Workspace/Production/sales_etl --branch main` (vérifié : `repos update REPO_ID_OR_PATH`, flags `--branch` / `--tag`) ;
  - ou job planifié avec le SDK : `w.repos.update(repo_id, branch="main")`.
- `databricks repos create <url> gitHub --path /Workspace/Production/sales_etl` crée un Git folder par le CLI.
- **Tag** pour une release figée : `databricks repos update <path> --tag v1.4.0`.
- **Jobs avec source Git** (`git_source` : `git_url`, `git_provider`, et **un seul** de `git_branch` / `git_tag` / `git_commit`) : snapshot au **début du run**, toutes les tâches utilisent **le même commit**, visible dans l'UI du run. Cache par commit : une branche de release mise à jour à intervalle fixe évite les cache misses.
- **Recommandation Databricks** : **bundles** pour la CI/CD (jobs, pipelines et code versionnés). Le Git folder de prod suffit si on veut **seulement pousser du code** dans le workspace.

| Besoin | Bundle | Git folder de prod | Job à source Git |
|---|---|---|---|
| Déployer jobs, pipelines, permissions, schedules | ✅ | ❌ (code seulement) | ❌ (code seulement) |
| Plusieurs workspaces dev / staging / prod | ✅ targets | Un Git folder par workspace | Une config par job |
| Version exacte du code par run | ✅ (fichiers déployés) | Dernier `update` | ✅ commit par run |
| Revue des changements d'infra | ✅ YAML dans la PR | ❌ | ❌ |

## Mind map
```mermaid
mindmap
  root((Debug et Deploy))
    Diagnostic
      Spark UI classique
        Stages skew spill
        Executors GC perdus
      Logs driver log4j
      Event log 60 jours
      Log delivery Volume
      Query profile serverless
      Tables systeme 395 jours
      Event log pipeline
    Erreurs
      OOM driver collect
      OOM executor partitions
      Permission run as SP
      Schema mismatch
      Checkpoint incompatible
      ConcurrentAppend disjoint
    Repair run
      Non reussies et aval
      Surcharge job parameters
      Min deux taches
      Pas iteration For each
      latest repair id
      CLI repair run json
    Bundles
      Wheel artifacts build
      Environments serverless
      Generate puis bind
      Plan avant deploy
      run as vs deployeur
      CI OAuth M2M OIDC
    Git folders
      Branche par dev
      PR chez provider
      Prod folder Can Run
      repos update branch tag
      Bundles recommandes
```

## Cheat codes
- **« Une run → Spark UI ; des mois → system tables ; serverless → query profile »**
  Choisir l'échelle et le type de compute avant l'outil.
- **« Démarre pas → Event log ; init script → log delivery AVANT »**
  Sans log delivery configurée, pas de logs d'init script.
- **« Collect = Crash du driver »**
  Et des workers en plus n'y changent rien.
- **« Permission denied en job → regarde le Run as »**
  Le GRANT va au SP qui exécute, pas au développeur.
- **« Clé d'état changée = nouveau checkpoint »**
  `groupBy`, dédup, jointure stream-stream : on repart de zéro. Filtre ou trigger : OK.
- **« Concurrent = Disjoint »**
  Prédicat de partition dans le `MERGE`, ou row-level concurrency (DV + non partitionnée + 14.3).
- **« Repair = ce qui a cassé + l'aval, avec les réglages d'aujourd'hui »**
- **« Repair 2 = latest_repair_id »**
  Chaque nouvelle réparation cite la précédente.
- **« 1 tâche = Run now ; graphe modifié = Run now ; itération For each = pas de repair »**
- **« CLI repair : flags pour ALL, JSON pour la liste »**
  `--rerun-all-failed-tasks` existe, `rerun_tasks` et `job_parameters` passent par `--json`.
- **« Job param écrase task param »**
  Même clé : le job parameter gagne.
- **« G-B-P-D » = Generate → Bind → Plan → Deploy**
  Deploy avant bind = doublon.
- **« Wheel : build local, upload artifacts, environment_key »**
- **« Déployeur ≠ exécuteur »**
  CI = SP qui déploie ; `run_as` = SP qui exécute.
- **« Git folder prod = Can Run + repos update »**
  Mis à jour par la CI, jamais à la main.

## Pièges d'examen
- **Chercher la Spark UI d'un job serverless** : elle n'existe pas → query profile, `system.query.history`.
- **Chercher 6 mois d'échecs dans l'UI des runs** (60 jours) ou dans l'event log du compute (60 jours) → `system.lakeflow.*` (395 jours).
- **Ajouter des workers pour un OOM du driver.**
- **Donner le GRANT au développeur** alors que le job tourne en `run_as` SP.
- **Supprimer quelques fichiers du checkpoint** pour faire passer un changement de clé de `groupBy` : on démarre un **nouveau** checkpoint en connaissance de cause (backfill).
- **Partager un checkpoint entre deux streams** → `ConcurrentTransactionException`.
- **Mettre le retry sur l'`INSERT`** après un `ConcurrentAppendException` : c'est l'opération qui **lit** (`MERGE`/`UPDATE`/`DELETE`) qui échoue et qu'on relance.
- **Relancer tout le job** après l'échec de la dernière tâche : **Repair run**.
- **Repair d'un job à une seule tâche** : non supporté → Run now.
- **Ajouter une tâche puis réparer** : ne pas modifier le graphe avant un repair.
- **Réparer une seule itération d'un For each** : impossible.
- **Deuxième appel `runs/repair` sans `latest_repair_id`** : requis à partir de la 2e réparation.
- **`rerun_tasks` + `rerun_all_failed_tasks` ensemble** : exclusifs.
- **Inventer `databricks jobs repair-run --rerun-tasks` ou `--job-parameters`** : ces flags n'existent pas, on passe par `--json`.
- **Croire que le repair rend une tâche idempotente** : elle repart du début, un `append` crée des doublons.
- **`bundle deploy` avant `deployment bind`** sur un job créé dans l'UI : doublon.
- **Wheel sur serverless sans `environment_key`** dans la tâche.
- **Penser que `bundle validate` construit le wheel** : c'est `deploy` qui lance le `build`.
- **Créer la PR dans Databricks** : elle se fait chez le provider Git.
- **Laisser les utilisateurs éditer le Git folder de prod** : Can Run seulement, mise à jour par automation.
- **Choisir le Git folder de prod pour déployer des jobs et pipelines** : il ne déploie que du code → bundles.
- **Stocker un secret client dans `databricks.yml`** : variables d'environnement de la CI, ou mieux la fédération OIDC.

## Lab guidé
**Durée : ~80 min.** Objectif : un bundle Python avec wheel et job à 3 tâches, un échec corrigé par repair avec surcharge, un job UI repris par `generate` + `bind`, un Git folder de prod mis à jour par le CLI.

| Élément | Free Edition | Workspace payant |
|---|---|---|
| Bundle, wheel, job serverless, repair UI et CLI | Oui (serverless uniquement) | Oui |
| Spark UI, driver logs, log delivery | **Non** (pas de compute classique) | Oui |
| `system.lakeflow.*`, `system.query.history` | (à vérifier) accès limité | Oui (Premium, tables système activées) |
| `generate` + `bind`, Git folder + PAT, `repos update` | Oui | Oui |
| SP en OAuth M2M / fédération GitHub | (à vérifier) pas de console de compte | Oui |

Prérequis : CLI installé et authentifié (`databricks auth login`, voir fiche Associate 05), `uv` installé, schéma `workspace.lab08` créé (`CREATE SCHEMA IF NOT EXISTS workspace.lab08;`).

**Étape 1 — Squelette (5 min)**
```powershell
mkdir sales_etl; cd sales_etl
mkdir src/sales_etl, resources -Force
New-Item src/sales_etl/__init__.py
```

**Étape 2 — `pyproject.toml` (5 min)**
```toml
[project]
name = "sales_etl"
version = "0.1.0"
requires-python = ">=3.10"

[project.scripts]
ingest = "sales_etl.main:ingest"
transform = "sales_etl.main:transform"
publish = "sales_etl.main:publish"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

**Étape 3 — `src/sales_etl/main.py` (5 min)**
```python
import argparse
from datetime import date
from pyspark.sql import SparkSession, functions as F

def _args():
    p = argparse.ArgumentParser()
    p.add_argument("--catalog", default="workspace")
    p.add_argument("--schema", default="lab08")
    p.add_argument("--run_date", default=None)
    return p.parse_args()

def ingest():
    a = _args(); spark = SparkSession.builder.getOrCreate()
    (spark.read.table("samples.nyctaxi.trips").limit(1000)
          .write.mode("overwrite").saveAsTable(f"{a.catalog}.{a.schema}.raw_trips"))

def transform():
    a = _args(); spark = SparkSession.builder.getOrCreate()
    d = date.fromisoformat(a.run_date)          # ValueError si "15/01/2027"
    (spark.read.table(f"{a.catalog}.{a.schema}.raw_trips")
          .groupBy("pickup_zip").count().withColumn("run_date", F.lit(str(d)))
          .write.mode("overwrite").saveAsTable(f"{a.catalog}.{a.schema}.trips_by_zip"))   # idempotent

def publish():
    a = _args(); spark = SparkSession.builder.getOrCreate()
    print(spark.read.table(f"{a.catalog}.{a.schema}.trips_by_zip").count())
```

**Étape 4 — `databricks.yml` (5 min)**
```yaml
bundle:
  name: sales_etl
include:
  - resources/*.yml
artifacts:
  sales_wheel:
    type: whl
    build: uv build --wheel
    path: .
targets:
  dev:
    mode: development
    default: true
    workspace:
      host: https://<ton-workspace>.cloud.databricks.com
```

**Étape 5 — `resources/sales.job.yml` (5 min)**
```yaml
resources:
  jobs:
    sales_job:
      name: sales-job-${bundle.target}
      parameters:
        - { name: run_date, default: "2027-01-15" }
      environments:
        - environment_key: default
          spec:
            environment_version: "2"
            dependencies:
              - ../dist/*.whl
      tasks:
        - task_key: ingest
          environment_key: default
          python_wheel_task: { package_name: sales_etl, entry_point: ingest }
        - task_key: transform
          depends_on: [{ task_key: ingest }]
          environment_key: default
          python_wheel_task:
            package_name: sales_etl
            entry_point: transform
            parameters: ["--run_date", "{{job.parameters.run_date}}"]
        - task_key: publish
          depends_on: [{ task_key: transform }]
          environment_key: default
          python_wheel_task: { package_name: sales_etl, entry_point: publish }
```

**Étape 6 — Valider, prévisualiser, déployer (5 min)**
```powershell
databricks bundle validate
databricks bundle plan          # attendu : create jobs.sales_job
databricks bundle deploy
```
👉 Attendu : `dist/sales_etl-0.1.0-py3-none-any.whl` créé localement. Dans le workspace, le wheel est sous `.bundle/sales_etl/dev/artifacts/.internal/`. Job `[dev <short_name>] sales-job-dev`.

**Étape 7 — Provoquer l'échec (5 min)**
```powershell
databricks bundle run sales_job --params run_date=15/01/2027
```
👉 Attendu : `ingest` = Succeeded, `transform` = **Failed** (`ValueError: Invalid isoformat string`), `publish` = **Upstream failed**, run = Failed. Note le **run ID** affiché.

**Étape 8 — Diagnostiquer (5 min)**
1. Ouvre le run → `transform` → *Task run details* : lis la stack trace et les **paramètres résolus** (`--run_date 15/01/2027`).
2. `databricks jobs get-run <RUN_ID>` : regarde `state` de chaque tâche.
3. Optionnel (workspace payant) : la requête `job_task_run_timeline` de la section 1, quelques heures plus tard.

**Étape 9 — Repair dans l'UI avec surcharge (5 min)**
1. Sur le run → **Repair run**. 👉 Attendu : `transform` et `publish` cochées, `ingest` non.
2. Dans *Job parameters*, mets `run_date = 2027-01-15` → **Repair run**.
3. 👉 Attendu : `ingest` n'est pas relancée, `transform` et `publish` réussissent. La durée du run couvre du 1er run à la fin du repair.

**Étape 10 — Repair par le CLI (10 min)**
1. Relance un run en échec : `databricks bundle run sales_job --params run_date=bad`.
2. Première réparation, **sans** corriger : `databricks jobs repair-run <RUN_ID> --rerun-all-failed-tasks`. 👉 Attendu : `transform` échoue encore. Récupère le `repair_id` : `databricks jobs get-run <RUN_ID> --include-history` → `repair_history`.
3. Crée `repair.json` :
```json
{ "run_id": <RUN_ID>, "latest_repair_id": <REPAIR_ID>,
  "rerun_tasks": ["transform", "publish"],
  "job_parameters": { "run_date": "2027-02-01" } }
```
4. `databricks jobs repair-run --json "@repair.json"`. 👉 Attendu : succès, `trips_by_zip.run_date = 2027-02-01`. Essaie sans `latest_repair_id` : 👉 l'API refuse la requête.

**Étape 11 — `generate` + `bind` d'un job UI (15 min)**
1. Dans l'UI, crée un job `ui_job` avec une tâche notebook (n'importe quel notebook simple, serverless). Note son **job ID**.
2. ```powershell
   databricks bundle generate job --existing-job-id <JOB_ID> --key ui_job
   ```
   👉 Attendu : `resources/ui_job.job.yml` (ou nom proche) et le notebook téléchargé dans `src/`.
3. ```powershell
   databricks bundle deployment bind ui_job <JOB_ID>
   databricks bundle plan          # attendu : update jobs.ui_job (PAS create)
   databricks bundle deploy
   ```
   👉 Attendu : **le même job ID** est mis à jour et renommé `[dev <short_name>] …` (mode development), son historique de runs est conservé. Aucun doublon.
4. Contre-épreuve : `databricks bundle deployment unbind ui_job`, puis `bundle plan` → `create`. Ne déploie pas, re-bind.

**Étape 12 — Git folder de prod par le CLI (10 min)**
1. Pousse le dossier `sales_etl` sur un repo GitHub (`.databricks/` et `dist/` dans `.gitignore`). Git credential (PAT) configuré dans *Settings > Linked accounts*.
2. ```powershell
   databricks repos create https://github.com/<toi>/sales_etl gitHub --path /Workspace/Shared/prod/sales_etl
   ```
3. Sur GitHub, modifie `main.py` sur `main` et crée un tag `v1.0.0`.
4. ```powershell
   databricks repos update /Workspace/Shared/prod/sales_etl --branch main
   databricks repos get /Workspace/Shared/prod/sales_etl      # head_commit_id mis à jour
   databricks repos update /Workspace/Shared/prod/sales_etl --tag v1.0.0
   ```
   👉 Attendu : le Git folder suit la branche puis le tag (HEAD détachée). Dans la vraie vie, c'est le SP de la CI qui lance `repos update` après le merge, et les utilisateurs ont **Can Run**.

**Étape 13 — Nettoyage (2 min)**
```powershell
databricks bundle destroy --auto-approve       # supprime sales_job ET ui_job (lié)
```
Puis `DROP SCHEMA workspace.lab08 CASCADE;` et suppression du Git folder.

## Questions d'entraînement

**Q1.** *(Obj. 1 — diagnostic)* A task running on serverless compute for jobs has become 4× slower after a source table doubled in size. The engineer wants to see which operator dominates the runtime and whether files were pruned. Where should they look?
- A. The Spark UI Stages tab of the job cluster
- B. The query profile of the task's statements, opened from the query history
- C. The compute event log
- D. The driver log4j file downloaded from the cluster log delivery location

<details><summary>Réponse</summary>

**B.** Sur serverless, il n'y a ni Spark UI ni logs de cluster. Le query profile montre le temps par opérateur, les fichiers lus et élagués, le spill, et les performance insights.
- A : pas de Spark UI ni de job cluster en serverless.
- C : l'event log décrit le cycle de vie d'un compute classique, pas l'exécution d'une requête.
- D : la log delivery n'existe que pour le compute classique, et un log4j ne montre pas le pruning par opérateur.
</details>

**Q2.** *(Obj. 1 — logs)* A job on a classic cluster fails. The driver log4j shows:
```
java.lang.OutOfMemoryError: Java heap space
  at ... org.apache.spark.sql.Dataset.collectToPython
```
The failing line is `pdf = spark.table("silver.events").toPandas()` (≈400 M rows). The Executors tab shows no failed tasks. What is the best fix?
- A. Double the number of workers
- B. Increase `spark.sql.shuffle.partitions`
- C. Keep the processing distributed (aggregate or write to a table in Spark) instead of pulling all rows to the driver
- D. Enable AQE skew join handling

<details><summary>Réponse</summary>

**C.** `toPandas()` (`collectToPython`) rapatrie toutes les lignes dans la JVM puis le Python du **driver** : OOM du driver. La correction est de rester distribué.
- A : les workers n'ajoutent pas de mémoire au driver.
- B : les partitions de shuffle concernent les executors, qui sont sains.
- D : ni jointure ni skew en cause.
</details>

**Q3.** *(Obj. 1 — tables système)* A platform team runs 300 jobs. They must find, for the last 4 months, which tasks fail most often and the termination reason for each, in a single query. Which source fits?
- A. The Runs tab of each job, list view
- B. `system.lakeflow.job_task_run_timeline`, grouping failed rows by `job_id`, `task_key` and `termination_code`
- C. The compute event log of each job cluster
- D. The pipeline event log via `event_log()`

<details><summary>Réponse</summary>

**B.** Les tables `system.lakeflow.*` gardent 395 jours, couvrent tous les jobs et exposent `result_state` et `termination_code` par tâche.
- A : l'UI garde 60 jours, et il faudrait ouvrir 300 jobs un par un.
- C : 60 jours, une seule ressource de compute à la fois, et rien sur les tâches.
- D : il ne concerne que les pipelines, pas les jobs.
</details>

**Q4.** *(Obj. 2 — erreurs)* Two jobs run concurrently. Each runs a `MERGE` into `sales.orders`, which is partitioned by `country`. Job A processes only France, job B only Germany, but the `ON` clause is `t.order_id = s.order_id`. Job B often fails with `ConcurrentAppendException`. What is the best fix?
- A. Add `t.country = 'DE'` (respectively `'FR'`) to each MERGE condition so each job reads disjoint partitions
- B. Retry the job A INSERTs on failure
- C. Run `VACUUM` before each MERGE
- D. Set `spark.sql.shuffle.partitions` to a higher value

<details><summary>Réponse</summary>

**A.** Sans prédicat de partition, chaque `MERGE` lit toute la table : il entre en conflit avec les fichiers ajoutés par l'autre. Un prédicat explicite sur `country` rend les ensembles de fichiers **disjoints**.
- B : c'est l'opération qui lit (le `MERGE`) qui échoue, et relancer ne supprime pas le conflit.
- C : `VACUUM` supprime d'anciens fichiers, il n'agit pas sur les conflits de transaction.
- D : réglage de performance sans lien avec la concurrence Delta.
</details>

**Q5.** *(Obj. 2 — repair + surcharge)* A 5-task job (`extract → clean → enrich → aggregate → export`) failed at `aggregate` because the job parameter `region` was `"EU-W"` instead of `"EUW"`. `export` shows Upstream failed. What is the cheapest correct remediation?
- A. Edit the job default for `region`, then click Run now
- B. Click Repair run, override the job parameter `region = EUW` in the dialog; only `aggregate` and `export` rerun
- C. Click Repair run with no change; Databricks will retry with corrected values automatically
- D. Delete `export`, then repair `aggregate`

<details><summary>Réponse</summary>

**B.** Le repair relance les tâches non réussies et leurs dépendantes, et la valeur saisie dans la boîte remplace celle du run. `extract`, `clean` et `enrich` ne sont pas rejouées.
- A : Run now relance les 5 tâches, donc plus cher et plus long.
- C : sans surcharge, la même mauvaise valeur est réutilisée.
- D : il ne faut ni ajouter ni retirer de tâches avant un repair.
</details>

**Q6.** *(Obj. 2 — API)* A script already repaired run `555` once (repair ID `9001`). It now sends:
```json
POST /api/2.2/jobs/runs/repair
{ "run_id": 555, "rerun_tasks": ["load"], "rerun_all_failed_tasks": true }
```
The request is rejected. What should be changed?
- A. Replace `run_id` with `job_id`
- B. Keep only one of `rerun_tasks` / `rerun_all_failed_tasks` and add `"latest_repair_id": 9001`
- C. Add `"include_history": true`
- D. Call `jobs/run-now` with `"repair": true`

<details><summary>Réponse</summary>

**B.** `rerun_tasks` et `rerun_all_failed_tasks` sont exclusifs, et `latest_repair_id` est obligatoire à partir de la 2e réparation d'un même run.
- A : le repair porte sur un `run_id`.
- C : `include_history` est un paramètre de `runs/get`, pas de `runs/repair`.
- D : ce champ n'existe pas. `run-now` crée un nouveau run.
</details>

**Q7.** *(Obj. 1/2 — streaming)* A streaming query aggregates by `customer_id`. The team changes it to aggregate by `(customer_id, region)` and restarts with the same checkpoint. The restart fails. What should they do?
- A. Delete the `state/` folder inside the checkpoint and restart
- B. Point the query to a new checkpoint location and plan the reprocessing / backfill of the target
- C. Share the checkpoint with a second query that uses the old keys
- D. Add `.option("mergeSchema", "true")` on the sink

<details><summary>Réponse</summary>

**B.** Changer les clés d'une agrégation streaming n'est pas autorisé avec le même checkpoint. On démarre un **nouveau** checkpoint, ce qui fait repartir le stream de zéro : il faut prévoir le backfill.
- A : bricoler le checkpoint le corrompt (offsets et état incohérents).
- C : un checkpoint ne se partage jamais (`ConcurrentTransactionException`).
- D : `mergeSchema` concerne le schéma de la table cible, pas l'état du stream.
</details>

**Q8.** *(Obj. 3 — bundles, wheel)* Given:
```yaml
artifacts:
  pkg:
    type: whl
    build: uv build --wheel
resources:
  jobs:
    etl:
      environments:
        - environment_key: default
          spec: { environment_version: "2", dependencies: ["../dist/*.whl"] }
      tasks:
        - task_key: main
          python_wheel_task: { package_name: pkg, entry_point: run }
```
`databricks bundle deploy` succeeds, but the run fails on serverless before starting the task. What is missing?
- A. `environment_key: default` on the task
- B. A `libraries: - pypi:` entry for `uv`
- C. `mode: production` on the target
- D. Running `databricks bundle validate` after deploy

<details><summary>Réponse</summary>

**A.** Sur serverless, une tâche wheel doit référencer un environnement via `environment_key` : c'est là que le wheel est déclaré comme dépendance.
- B : `uv` sert au build **local**, il n'est pas installé sur le compute.
- C : le mode change le nommage et les contrôles, pas l'installation des dépendances.
- D : `validate` ne fait que vérifier la config et ne change rien au run.
</details>

**Q9.** *(Obj. 3 — generate / bind)* A production job created in the UI (ID `7788`) must be managed by a bundle without losing its run history. The engineer ran `bundle generate job --existing-job-id 7788 --key nightly`. Before deploying, `databricks bundle plan -t prod` shows `create jobs.nightly`. What should they do next?
- A. Deploy now; the CLI will match the existing job by name
- B. Run `databricks bundle deployment bind nightly 7788 -t prod`, check that `plan` now shows an update, then deploy
- C. Delete job `7788`, then deploy
- D. Deploy with `--force` to overwrite the existing job

<details><summary>Réponse</summary>

**B.** `create` veut dire que la clé n'est liée à aucune ressource : un deploy créerait un **doublon**. Le `bind` lie la clé à l'ID existant, et `plan` doit alors afficher `update`.
- A : le nom ne sert jamais de clé de liaison.
- C : on perd l'ID et l'historique des runs.
- D : `--force` contourne le contrôle de branche Git, il ne lie rien.
</details>

**Q10.** *(Obj. 4 — Git folders)* A team deploys notebooks only (no job definitions in source) through a production Git folder `/Workspace/Production/etl`. After each merge to `main`, the folder must reflect the new code, and users must not edit it. Which setup follows Databricks guidance?
- A. Each user pulls `main` into the production folder after merging
- B. A CI pipeline authenticated as a service principal runs `databricks repos update /Workspace/Production/etl --branch main`; users get Can Run on the folder
- C. Users get Can Manage on the folder so they can fix issues quickly
- D. Copy notebooks into the folder with `databricks workspace import` from developers' laptops

<details><summary>Réponse</summary>

**B.** Le Git folder de prod est mis à jour **uniquement par l'automatisation** (CI ou job SDK `w.repos.update`) avec un SP qui a un Git credential. Les utilisateurs ont Can Run.
- A : une mise à jour manuelle par les utilisateurs est justement ce qu'il faut éviter.
- C : Can Manage permet des modifications manuelles en prod.
- D : un import depuis des postes perso n'est pas reproductible et contourne Git.
</details>

## Auto-test
1. The last task of a 6-task job failed because of a wrong date parameter. How do you fix it cheaply?
<details><summary>Réponse</summary>Repair run de la tâche en échec avec une surcharge du job parameter de date dans la boîte de réparation : les tâches réussies ne sont pas rejouées. Par l'API : <code>runs/repair</code> avec <code>rerun_tasks</code> et <code>job_parameters</code> (plus <code>latest_repair_id</code> si ce n'est pas la première réparation).</details>

2. The same job and pipeline must be deployed identically to dev, staging and prod with environment overrides. How?
<details><summary>Réponse</summary>Un bundle <code>databricks.yml</code> avec une cible par environnement (workspace, variables, <code>run_as</code>) et des surcharges, déployé par <code>databricks bundle deploy -t &lt;target&gt;</code> depuis la CI avec un service principal.</details>

3. One Spark task runs 40 minutes while others take 30 seconds. What is it and where do you see it?
<details><summary>Réponse</summary>Du skew (partition déséquilibrée), visible dans la Spark UI, page Stages, Summary Metrics : Max ≫ 75e percentile. Sur serverless : insight <code>DATA_SKEW</code> du query profile.</details>

4. What does mode: development change on deployed jobs?
<details><summary>Réponse</summary>Préfixe <code>[dev &lt;short_name&gt;]</code> et tag dev, schedules et triggers en pause, runs concurrents autorisés, pipelines en mode développement, <code>--cluster-id</code> autorisé, deployment lock désactivé.</details>

5. A job fails intermittently over the last month. Where do you analyze the failure trend across runs?
<details><summary>Réponse</summary>Dans les tables système <code>system.lakeflow.job_run_timeline</code> / <code>job_task_run_timeline</code> (<code>result_state</code>, <code>termination_code</code>), pas dans la Spark UI d'un seul run.</details>

## Sources
- https://docs.databricks.com/aws/en/jobs/repair-job-failures — repair : tâches relancées, réglages actuels, surcharge et effacement des paramètres, contraintes (2 tâches, tâches en cours, For each, graphe), job cluster, repair_history
- https://docs.databricks.com/api/jobs/v2/repair.md — `runs/repair` : `rerun_tasks`, `rerun_all_failed_tasks`, `rerun_dependent_tasks`, `latest_repair_id`, `job_parameters`, `pipeline_params`, `repair_id`
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/jobs-commands — `databricks jobs repair-run` et ses flags, `run-now`
- https://docs.databricks.com/aws/en/jobs/run-now — Run now with different settings, sous-ensemble de tâches `+task`
- https://docs.databricks.com/aws/en/jobs/job-parameters — job parameter > task parameter, pushdown, surcharge au repair
- https://docs.databricks.com/aws/en/compute/clusters-manage — event log (60 jours, export), driver logs, Spark UI, metrics
- https://docs.databricks.com/aws/en/compute/configure — compute log delivery (Volume, 5 min, prérequis)
- https://docs.databricks.com/aws/en/admin/system-tables/query-history — `system.query.history`, colonnes et compute couverts
- https://docs.databricks.com/aws/en/optimizations/isolation/row-level-concurrency — exceptions de conflit, row-level concurrency, conditions disjointes
- https://docs.databricks.com/aws/en/structured-streaming/checkpoints — changements autorisés / interdits avec un checkpoint
- https://docs.databricks.com/aws/en/dev-tools/cli/bundle-commands — `plan`, `deploy` flags, `generate`, `deployment bind/unbind/migrate`, `run --only`
- https://docs.databricks.com/aws/en/dev-tools/bundles/reference — presets, `sync`, `artifacts` (`dynamic_version`), `run_as`, permissions
- https://docs.databricks.com/aws/en/dev-tools/bundles/deployment-modes — modes development / production, presets
- https://docs.databricks.com/aws/en/dev-tools/bundles/library-dependencies — `artifacts` whl, `libraries` whl
- https://docs.databricks.com/aws/en/dev-tools/bundles/python-wheel — tutoriel wheel, `python_wheel_task`, emplacement du wheel
- https://docs.databricks.com/aws/en/dev-tools/bundles/examples — environnement serverless, `environment_key` requis pour les wheels
- https://docs.databricks.com/aws/en/dev-tools/bundles/run-as — identité de déploiement vs exécution, limites
- https://docs.databricks.com/aws/en/dev-tools/bundles/migrate-resources — `generate`, `bind`, doublons si deploy avant bind, deux workspaces
- https://docs.databricks.com/aws/en/repos/ci-cd — flux admin / user / merge, Git folder de prod, Can Run, recommandation bundles
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/repos-commands — `databricks repos create/update` (`--branch`, `--tag`, ID ou chemin)
- https://docs.databricks.com/aws/en/dev-tools/ci-cd/github — GitHub Actions, fédération OIDC (`github-oidc`), `repos update` en CI
- https://docs.databricks.com/aws/en/jobs/git — jobs à source Git : branche/tag/commit, même commit pour tout le run, cache
