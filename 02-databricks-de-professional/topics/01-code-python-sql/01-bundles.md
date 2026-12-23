# Structure de projet pour les bundles — Databricks DE Professional
> Fiche détaillée du sujet « Bundles » de la mind map de [01 — Code Python & SQL](../01-code-python-sql.md). Section(s) du guide officiel : **Section 1 — Developing Code for Data Processing using Python and SQL**, objectif « Implement scalable Python project structures for Declarative Automation Bundles (formerly Databricks Asset Bundles / DABs) to support modular development and CI/CD integration ».

## L'essentiel en 5 lignes
- Principe : un bundle décrit tout le projet (code, jobs, pipelines, environnements) en fichiers versionnés, déployés à l'identique sur chaque cible.
- Un seul `databricks.yml` à la racine ; ressources dans `resources/*.yml` chargées par `include` ; code dans `src/`, tests dans `tests/`.
- Le code métier est un **package Python construit en wheel** par `artifacts` ; les notebooks restent de fines couches d'orchestration.
- `mode: development` préfixe les ressources et met les schedules en pause ; `mode: production` vérifie branche Git, `run_as` et permissions.
- Variables `${var.x}` résolues **au déploiement** : `--var` > `BUNDLE_VAR_x` > overrides > target > `default`. Valeur par run = job parameter.

## Angle de cette fiche
Nom actuel : **Declarative Automation Bundles** (ex-Databricks Asset Bundles, DABs). Les commandes restent `databricks bundle …` et le fichier racine reste un seul `databricks.yml`.

Cette fiche traite la **structure et la configuration** d'un projet bundle (section 1 du guide). Le **déploiement et le débogage** (`validate`, `plan`, `deploy`, `bind`, `deployment migrate`, erreurs de déploiement, CI/CD de promotion) sont détaillés dans [08 — Bundles (déploiement)](../08-debugging-deploying/04-bundles.md). En résumé côté 08 : cycle `validate → deploy -t <target> → run → destroy`, état de déploiement par target, moteur `direct` seul depuis le CLI 1.20.0 (migration par `databricks bundle deployment migrate`).

## Structure d'un projet scalable

### Arborescence type (proche du template `default-python`)
```text
sales_etl/
├── databricks.yml              # bundle, include, variables, artifacts, targets
├── pyproject.toml              # métadonnées du package, dépendances, entry points, build backend
├── resources/
│   ├── sales_etl.job.yml       # resources.jobs.sales_etl_job
│   └── sales_etl.pipeline.yml  # resources.pipelines.sales_etl_pipeline
├── src/
│   └── sales_etl/
│       ├── __init__.py
│       ├── transforms.py       # fonctions pures DataFrame -> DataFrame
│       ├── main.py             # entry point de la tâche wheel
│       └── pipeline/           # code des pipelines (sources @dp.table…)
├── tests/
│   ├── conftest.py             # fixture spark (locale ou Databricks Connect)
│   └── test_transforms.py
├── fixtures/                   # petits jeux de données de test (optionnel)
└── .gitignore                  # .databricks/, dist/, build/, *.egg-info
```
- `.databricks/` (cache local, `variable-overrides.json`), `dist/`, `build/`, `*.egg-info` : **ne se commitent pas** (la doc wheel recommande de les ajouter à `.gitignore`).
- Le template `default-python` crée un job **et** un pipeline ETL et **requiert `uv`**. Autres templates : `default-minimal` (fichiers requis + variables de catalogue, aucun exemple), `default-sql`, `dbt-sql`, `default-scala` (JAR pour serverless), `mlops-stacks`, `pydabs` (configuration en Python au lieu du YAML).

### Principes de modularité attendus à l'examen

| Principe | Mise en œuvre | Anti-pattern |
|---|---|---|
| Code réutilisable | Package dans `src/`, importé par jobs **et** pipelines | Fonctions copiées dans 40 notebooks |
| Testabilité | Fonctions pures `DataFrame -> DataFrame`, appelées via `df.transform(f)` | Logique enfouie dans des cellules avec I/O |
| Orchestration mince | Notebook / tâche wheel qui appelle `main()` | `%run` en cascade |
| Un codebase, N environnements | `targets` + `variables` | Une copie du projet par environnement |
| Artefact versionné | Wheel construite par `artifacts`, version incrémentée | Manipulation de `sys.path` vers un dossier workspace |
| Ressources découpées | Un fichier par ressource (`*.job.yml`, `*.pipeline.yml`) chargé par `include` | Un `databricks.yml` géant de 2 000 lignes |

## `databricks.yml` : les mappings de premier niveau (approfondissement)

| Mapping | Rôle | Points Pro |
|---|---|---|
| `bundle` | Identité | `name` obligatoire ; `databricks_cli_version` (contrainte semver, ex. `'>= 0.218.0'`, `validate` échoue si hors contrainte) ; `engine` (seul `direct` valide à partir du CLI 1.20.0) ; `deployment.fail_on_active_runs`, `deployment.lock` ; `git` ; `uuid` (réservé) |
| `include` | Fichiers de config additionnels | Globs relatifs au `databricks.yml`, top-level seulement |
| `variables` | Variables custom | `description`, `default`, `type: complex`, `lookup` |
| `artifacts` | Build local avant déploiement | `type` (`whl`, `jar`, `tgz`), `build`, `path`, `files`, `dynamic_version`, `executable` |
| `resources` | Jobs, pipelines, schemas, volumes, dashboards, apps… | Champs = API REST correspondante |
| `workspace` | Où déployer | `host`, `profile`, `root_path`, `file_path`, `artifact_path`, `state_path`, `sync_mode` |
| `sync` | Fichiers poussés | `include`, `exclude`, `paths` (défaut : racine du bundle) ; base = `.gitignore` |
| `permissions`, `run_as` | Droits et identité d'exécution | Détail sécurité : fiche 08 et fiche Associate |
| `presets` | Surcharges de comportement | `name_prefix`, `tags`, `trigger_pause_status`, `jobs_max_concurrent_runs`, `pipelines_development`, `artifacts_dynamic_version` |
| `python` | Ressources définies en Python | `resources`, `mutators`, `venv_path` (CLI ≥ 0.238.0, sorti de `experimental` en 0.275.0) |
| `scripts` | Commandes custom | Lancées par `bundle run <nom>` |
| `targets` | Environnements | Surchargent les mappings ci-dessus |

```yaml
# databricks.yml
bundle:
  name: sales_etl
  databricks_cli_version: ">= 0.275.0"

include:
  - resources/*.yml

variables:
  catalog:
    description: Catalogue cible
    default: dev
  warehouse_id:
    lookup:
      warehouse: "Shared SQL Warehouse"   # résout l'ID à partir du nom

artifacts:
  sales_etl_whl:
    type: whl
    build: uv build --wheel
    path: .

targets:
  dev:
    mode: development
    default: true
    workspace:
      host: https://dbc-dev.cloud.databricks.com
  staging:
    workspace:
      host: https://dbc-stg.cloud.databricks.com
    variables:
      catalog: staging
  prod:
    mode: production
    workspace:
      host: https://dbc-prod.cloud.databricks.com
      root_path: /Workspace/Shared/.bundle/${bundle.name}/${bundle.target}
    variables:
      catalog: prod
    run_as:
      service_principal_name: "00000000-0000-0000-0000-000000000000"
```

## `resources` : déclarer jobs et pipelines
- Tout fichier autre que `databricks.yml` doit être listé dans `include`, sinon il est **ignoré**.
- Les chemins relatifs dans une ressource (`notebook_path`, `path`, `whl`) sont relatifs **au fichier YAML qui les contient** : depuis `resources/x.yml`, le code s'écrit `../src/...`.
- La **clé** YAML (`sales_etl_job`) est l'identifiant local (`bundle run sales_etl_job`, `${resources.jobs.sales_etl_job.id}`) ; `name` est le nom affiché.
- Références croisées : un job lance le pipeline du même bundle via `pipeline_id: ${resources.pipelines.<clé>.id}` (ID connu au déploiement, jamais en dur).

```yaml
# resources/sales_etl.pipeline.yml
resources:
  pipelines:
    sales_etl_pipeline:
      name: sales_etl_pipeline
      catalog: ${var.catalog}
      schema: sales
      serverless: true
      environment:
        dependencies:
          - --editable ${workspace.file_path}   # installe le projet (pyproject.toml) en mode éditable
      libraries:
        - glob:
            include: ../src/sales_etl/pipeline/**
```

```yaml
# resources/sales_etl.job.yml
resources:
  jobs:
    sales_etl_job:
      name: sales_etl_job
      tasks:
        - task_key: ingest
          python_wheel_task:
            package_name: sales_etl
            entry_point: main
            named_parameters: { catalog: "${var.catalog}" }
          environment_key: default
        - task_key: refresh
          depends_on: [ { task_key: ingest } ]
          pipeline_task:
            pipeline_id: ${resources.pipelines.sales_etl_pipeline.id}
      environments:
        - environment_key: default
          spec:
            environment_version: "4"     # figer la version (à adapter à la version courante)
            dependencies:
              - ../dist/*.whl
```
- Le bloc `libraries: - glob: include:` référence un dossier de sources de pipeline (chemin terminé par `/**`, relatif au fichier YAML). Il ne se combine pas avec `notebook` ou `file` dans la même entrée ; ces deux formes restent valides pour un fichier isolé.

### Ressources définies en Python (`pydabs`)
- Package `databricks-bundles`, CLI **≥ 0.275.0**, `uv` recommandé.
- `databricks.yml` : `python: { venv_path: .venv, resources: ["resources:load_resources"], mutators: [...] }`.
- `Job.from_dict({...})` (même format que le YAML) ou dataclasses `Job(...)`, `Task`, `NotebookTask`.
- Intérêt Pro : **générer des ressources à partir de métadonnées** (une boucle qui crée un job par pays) et des **mutators** (`@job_mutator`) qui modifient toutes les ressources (ajout de tags, de notifications) ; une exception dans un mutator arrête le déploiement.

## Le code dans `src/` : un package construit en wheel
### `pyproject.toml`
```toml
[project]
name = "sales_etl"
version = "0.3.1"                       # à incrémenter à chaque release (cache serverless)
requires-python = ">=3.10"
dependencies = ["requests>=2.31"]      # JAMAIS pyspark ici (fourni par le runtime)

[project.scripts]
main = "sales_etl.main:main"           # entry_point de python_wheel_task

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```
- `python_wheel_task.package_name` = nom du **package** ; `entry_point` = nom déclaré dans `[project.scripts]` (Poetry : `[tool.poetry.scripts]`, setuptools : `entry_points`). Une incohérence → `ModuleNotFoundError` ou entry point introuvable.
- `pyspark` et `databricks-connect` restent des dépendances **de développement** (groupe `dev` hors `[project].dependencies`) : les installer dans l'environnement serverless casse la session.

### Mapping `artifacts`

| Clé | Rôle / défaut |
|---|---|
| `type` | `whl`, `jar` ou `tgz` ; **requis** pour une wheel |
| `build` | Commande locale avant déploiement. Défaut wheel : `python setup.py bdist_wheel` |
| `path` | Dossier du fichier de build, relatif au fichier de config ; défaut : racine du bundle |
| `files` | Liste de `source` (fichiers produits) |
| `dynamic_version` | (CLI ≥ 0.245.0, `whl` seulement) patche la version de la wheel avec un horodatage → force la réinstallation à chaque déploiement |
| `executable` | `bash`, `sh` ou `cmd` |
- Preset équivalent : `presets.artifacts_dynamic_version: true` (CLI ≥ 0.256.0) ; `artifacts.<n>.dynamic_version` est prioritaire.
- Sans mapping `artifacts`, le CLI déploie les wheels **déjà construites** référencées dans les `libraries` / `dependencies`.
- Upload sous `${workspace.artifact_path}` (défaut `${workspace.root_path}/artifacts`, sous-dossier `.internal`) : jamais DBFS.
- Outils : uv (template par défaut), Poetry ≥ 1.6 et Python ≥ 3.10, setuptools (+ `wheel`).

### Brancher la wheel selon le compute

| Compute | Déclaration |
|---|---|
| Job serverless (wheel, script, dbt) | `environments[].spec.dependencies: [../dist/*.whl]` + `environment_key` sur la tâche (**obligatoire**) |
| Job classic | `libraries: [ { whl: ../dist/*.whl } ]` + `new_cluster` / `job_cluster_key` |
| Pipeline serverless | `environment.dependencies: [ dist/*.whl ]` ou `--editable ${workspace.file_path}` |
| DBR ≤ 12.2 LTS (legacy) | `experimental.python_wheel_wrapper: true` |
Détail des conflits et diagnostics : [02 — Dépendances](02-dependances.md).

## Les tests pytest dans la CI
- Les tests unitaires vivent dans `tests/`, importent `sales_etl.transforms` et tournent **avant** tout déploiement (sur le runner CI, Spark local ou Databricks Connect).
- `scripts` peut exposer une commande : `scripts: { unit: { content: "uv run pytest -q" } }` → `databricks bundle run unit`.
- `sync.exclude` évite de pousser `tests/fixtures/**` volumineux dans le workspace.
- Chaîne CI type :
```bash
uv run pytest tests/ -q                       # 1. tests unitaires (sans workspace)
databricks bundle validate -t staging         # 2. config valide, variables résolues
databricks bundle deploy -t staging           # 3. build wheel + upload + ressources
databricks bundle run sales_etl_job -t staging  # 4. test d'intégration sur données de test
databricks bundle deploy -t prod              # 5. promotion du même code
```
- `databricks bundle validate --output json` affiche la configuration **résolue** (variables substituées) : outil de débogage des targets.
- Détail des frameworks de test : [08 — Tests](08-tests.md).

## Les targets : développement, staging, production
### Ce que fait chaque mode

| Comportement | `mode: development` | `mode: production` |
|---|---|---|
| Préfixe des ressources | `[dev ${workspace.current_user.short_name}]` + tag `dev` | Aucun |
| Schedules / triggers | **En pause** (réactivables par `pause_status: UNPAUSED` sur une ressource) | Actifs |
| Concurrence des jobs | Runs concurrents autorisés (sauf `max_concurrent_runs: 1` explicite) | Valeur du job |
| Pipelines | `development: true` | Vérifie `development: false` |
| `--cluster-id` / `cluster_id` | Autorisé (remplace **toutes** les définitions de cluster) | **Interdit** |
| Lock de déploiement | Désactivé (`bundle.deployment.lock.enabled: true` pour le réactiver) | Actif |
| Branche Git | — | Vérifie que la branche courante = `git.branch` du target (contournable par `--force`) |
| Identité | — | Sans SP dans `run_as` : `run_as` **et** `permissions` obligatoires, chemins (`root_path`…) non personnels |

### Presets (surcharges fines)

| Preset | Effet |
|---|---|
| `name_prefix` | Préfixe custom (ex. `testing_`) |
| `tags` | Tags sur toutes les ressources qui en supportent (pas `schema`) |
| `trigger_pause_status` | `PAUSED` / `UNPAUSED` pour tous les triggers ; toujours `PAUSED` en `development` |
| `jobs_max_concurrent_runs` | Concurrence max de tous les jobs |
| `pipelines_development` | Pipelines verrouillés en development mode : cluster réutilisé entre updates, retries désactivés (≠ production mode : restart et retries automatiques, cluster arrêté en fin de run) |
| `artifacts_dynamic_version` | Version dynamique des wheels |
| `source_linked_deployment` | **Déprécié** → `workspace.sync_mode` (`in-place` / `overwrite`) |
- Ordre de priorité : réglage de la ressource > preset > défaut du mode.

### Un target de staging réaliste
```yaml
targets:
  staging:
    presets:
      name_prefix: "stg_"
      tags: { env: staging, cost_center: data-eng }
      trigger_pause_status: PAUSED
    workspace:
      root_path: /Workspace/Shared/.bundle/${bundle.name}/${bundle.target}
    resources:
      jobs:
        sales_etl_job:
          max_concurrent_runs: 1
          email_notifications: { on_failure: [ "data-oncall@example.com" ] }
```
- Les `resources` d'un target **fusionnent** avec la définition top-level (seules les clés surchargées changent).

## Variables et substitutions
### Déclaration
- Chaîne par défaut ; `type: complex` pour une valeur structurée (map, liste) — seule valeur valide de `type`, et une variable complexe ne peut pas avoir un `default` scalaire.
- `lookup` résout un **ID à partir d'un nom** : `alert`, `cluster_policy`, `cluster`, `dashboard`, `instance_pool`, `job`, `metastore`, `notification_destination`, `pipeline`, `query`, `service_principal`, `warehouse`. Erreur si 0 ou plusieurs objets correspondent.

```yaml
variables:
  job_cluster:
    type: complex
    default:
      spark_version: 16.4.x-scala2.12
      node_type_id: i3.xlarge
      num_workers: 2
resources:
  jobs:
    legacy_job:
      job_clusters:
        - job_cluster_key: main
          new_cluster: ${var.job_cluster}
```

### Précédence (le CLI s'arrête à la première trouvée)
1. `--var="catalog=prod"` sur la commande `bundle`
2. Variable d'environnement `BUNDLE_VAR_catalog`
3. `.databricks/bundle/<target>/variable-overrides.json`
4. `targets.<target>.variables`
5. `default` de la déclaration top-level

### Substitutions utiles

| Substitution | Valeur |
|---|---|
| `${bundle.name}` / `${bundle.target}` | Nom du bundle / target courant (`${bundle.environment}` = ancien nom) |
| `${workspace.current_user.userName}` / `short_name` / `domain_friendly_name` | Utilisateur qui déploie |
| `${workspace.root_path}` / `${workspace.file_path}` | Racine de déploiement / code synchronisé |
| `${workspace.host}` | URL du workspace |
| `${resources.jobs.<clé>.id}` / `${resources.pipelines.<clé>.name}` | Attributs d'une ressource du bundle |
| `${var.<nom>}` | Variable custom |
- **Variable ≠ paramètre de job** : une variable est figée au `deploy` ; une valeur qui change à chaque run passe par `parameters` du job (`{{job.parameters.x}}`).

## Tableaux de comparaison / de décision

| Besoin | Réponse |
|---|---|
| Partager la logique entre un job et un pipeline + tests en CI | Package dans `src/`, wheel via `artifacts`, `pytest` en CI |
| Le job tourne avec l'ancienne version de la wheel | Incrémenter la version ou `dynamic_version: true` |
| Même code, catalogue différent par environnement | `variables` + `targets.<t>.variables` |
| Injecter un secret CI dans une variable | `BUNDLE_VAR_x` ou `--var` (pas en dur dans le YAML) |
| Référencer un warehouse existant par son nom | `variables.x.lookup.warehouse` |
| Taguer toutes les ressources d'un target | `presets.tags` |
| Développer sur un cluster interactif existant | `--cluster-id` (mode `development` uniquement) |
| Créer 30 jobs quasi identiques | Ressources Python (`pydabs`) générées depuis des métadonnées |
| Valeur différente à chaque run | Job parameter, pas variable de bundle |

## Pièges d'examen
- Plusieurs `databricks.yml` ou un nom différent : il n'y en a **qu'un**, à la racine.
- Oublier `include` : les `resources/*.yml` ne sont pas chargés et `bundle run` ne trouve pas la clé.
- Chemin relatif écrit depuis la racine dans `resources/x.yml` : il est relatif **au fichier YAML**.
- `libraries: - whl:` sur une tâche wheel **serverless** : il faut `environments` + `environment_key`.
- `pyspark` déclaré dans les `dependencies` du `pyproject.toml` installé sur serverless : casse la session.
- Croire qu'une variable de bundle peut changer à chaque run : elle est résolue **au déploiement**.
- Croire que `mode: production` met les schedules en pause : c'est `development` qui les met en pause.
- `--cluster-id` sur un target `production` : refusé.
- `source_linked_deployment` ou `environments:` / `${bundle.environment}` : vocabulaire déprécié (`workspace.sync_mode`, `targets`, `${bundle.target}`).
- `engine: terraform` avec un CLI ≥ 1.20.0 : seul `direct` est accepté.

## Questions flash
1. Quel template `bundle init` crée un job et un pipeline Python, et quel outil exige-t-il ?
<details><summary>Réponse</summary>

`default-python`, qui requiert `uv`. `pydabs` est sa variante où la configuration est écrite en Python.
</details>

2. Quelle est la précédence des sources de valeur d'une variable de bundle ?
<details><summary>Réponse</summary>

`--var` > `BUNDLE_VAR_<nom>` > `.databricks/bundle/<target>/variable-overrides.json` > `targets.<t>.variables` > `default`.
</details>

3. Que fait `lookup` dans une variable ?
<details><summary>Réponse</summary>

Il résout l'**ID** d'un objet existant à partir de son nom (warehouse, cluster, job, pipeline, service_principal, cluster_policy…). Erreur si aucun ou plusieurs objets correspondent.
</details>

4. Quelle est la commande de build par défaut d'un artefact `whl` sans `build` ?
<details><summary>Réponse</summary>

`python setup.py bdist_wheel`. Les templates récents utilisent `uv build --wheel`.
</details>

5. À quoi sert `dynamic_version: true` sur un artefact ?
<details><summary>Réponse</summary>

À patcher la version de la wheel avec un horodatage à chaque déploiement, pour que le compute réinstalle la nouvelle wheel (évite l'effet de cache). `whl` uniquement, CLI ≥ 0.245.0.
</details>

6. Citer quatre comportements de `mode: development`.
<details><summary>Réponse</summary>

Préfixe `[dev <short_name>]` et tag `dev`, schedules et triggers en pause, runs concurrents autorisés, pipelines `development: true`, lock désactivé, `--cluster-id` autorisé.
</details>

7. En `mode: production` sans service principal, que vérifie le CLI ?
<details><summary>Réponse</summary>

Que `run_as` et `permissions` sont définis et que `root_path`, `file_path`, `artifact_path`, `state_path` ne pointent pas vers un dossier utilisateur. Il vérifie aussi la branche Git si `git.branch` est défini et que les pipelines ne sont pas en développement.
</details>

8. Comment une tâche wheel serverless reçoit-elle la wheel construite par le bundle ?
<details><summary>Réponse</summary>

Via un environnement de job : `environments: - environment_key: default, spec: { environment_version, dependencies: [../dist/*.whl] }` et `environment_key: default` sur la tâche.
</details>

9. Comment générer 30 jobs similaires à partir d'une liste de pays sans dupliquer le YAML ?
<details><summary>Réponse</summary>

Définir les ressources en Python (`databricks-bundles`, `python.resources`), boucler sur les métadonnées et ajouter chaque `Job` avec `resources.add_resource`. CLI ≥ 0.275.0.
</details>

10. Comment voir la configuration finale avec les variables résolues pour un target ?
<details><summary>Réponse</summary>

`databricks bundle validate -t <target> --output json`.
</details>

## Sources
- https://docs.databricks.com/aws/en/dev-tools/bundles/ — nom actuel, définition des bundles
- https://docs.databricks.com/aws/en/dev-tools/bundles/reference — clés `bundle` (`engine`, `databricks_cli_version`), `artifacts`, `presets`, `targets`, `python`, `sync`
- https://docs.databricks.com/aws/en/dev-tools/bundles/deployment-modes — comportements de `development` / `production`, presets
- https://docs.databricks.com/aws/en/dev-tools/bundles/variables — déclaration, `lookup`, `type: complex`, précédence, substitutions
- https://docs.databricks.com/aws/en/dev-tools/bundles/python-wheel — artefact wheel, uv / Poetry / setuptools, `python_wheel_task`, emplacement des artefacts
- https://docs.databricks.com/aws/en/dev-tools/bundles/library-dependencies — types de bibliothèques, `--editable ${workspace.file_path}`, DBFS
- https://docs.databricks.com/aws/en/dev-tools/bundles/resources — ressource pipeline : `libraries` en `glob` (`include`, chemin `/**`)
- https://docs.databricks.com/aws/en/dev-tools/bundles/resource-examples — job serverless avec `environments`, pipeline serverless avec `environment`
- https://docs.databricks.com/aws/en/dev-tools/bundles/templates — templates `bundle init`
- https://docs.databricks.com/aws/en/dev-tools/bundles/python/ — ressources en Python, mutators, CLI 0.275.0
