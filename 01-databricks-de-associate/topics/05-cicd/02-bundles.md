# Bundles (Declarative Automation Bundles) — Databricks DE Associate
> Fiche détaillée du sujet « Bundles » de la mind map de [05 — CI/CD](../05-cicd.md). Section du guide officiel : **Section 5 — Implementing CI/CD**, objectifs 2 et 3 (configurer et déployer des bundles pour packager et promouvoir jobs, pipelines et autres assets).

## L'essentiel en 5 lignes
- **Principe :** un bundle décrit en YAML les ressources d'un projet (jobs, pipelines, schémas…) et leur code ; le CLI les déploie par target.
- Nom actuel **Declarative Automation Bundles**, ex-**Databricks Asset Bundles (DABs)** ; l'examen peut utiliser les deux noms.
- **Un seul `databricks.yml` à la racine** ; les autres YAML (souvent `resources/*.yml`) sont chargés par **`include`**.
- `resources` décrit les objets ; `run_as` fixe l'identité d'exécution ; `permissions` donne `CAN_VIEW` / `CAN_RUN` / `CAN_MANAGE` partout.
- Déploiement par défaut sous `/Workspace/Users/<user>/.bundle/<bundle>/<target>` ; on démarre avec **`databricks bundle init <template>`**.

## Nom et positionnement
- La doc actuelle s'intitule « **Declarative Automation Bundles** (formerly known as Databricks Asset Bundles) ». Les commandes ne changent pas : toujours **`databricks bundle …`** et le fichier **`databricks.yml`**.
- Objectif : appliquer les pratiques du génie logiciel (source control, revue de code, tests, CI/CD) aux projets data et IA.
- Un bundle est une **définition de bout en bout d'un projet** : configuration cloud et workspace, ressources, fichiers source (notebooks, Python, SQL), tests.
- **Un seul codebase, plusieurs targets** : seules la configuration et les variables changent entre dev, test et prod (voir [03 — Targets](03-targets.md) et [04 — Variables](04-variables.md)).
- Prérequis : **workspace files** activés (défaut en DBR 11.3 LTS+), **Databricks CLI ≥ 0.218.0**, CLI authentifié (OAuth U2M recommandé en interactif).

### Ce qu'un bundle n'est pas

| Mauvaise réponse classique | Pourquoi |
|---|---|
| Wheel déposé dans un volume | Déploie une **librairie**, pas les jobs ni les pipelines |
| Models Unity Catalog + alias | Versionne des **modèles ML**, pas l'orchestration ETL |
| Historique de révisions des notebooks | Pas de déploiement, pas de targets, pas d'orchestration |
| Git folder seul | Synchronise du **code**, ne crée pas les jobs |

## Cycle de vie

| Étape | Commande | Effet |
|---|---|---|
| Init | `databricks bundle init [template]` | Squelette du projet |
| Develop | — | Édition de `databricks.yml` et `resources/*.yml` |
| Validate | `databricks bundle validate -t <target>` | Vérifie la config (ne crée rien) |
| Plan | `databricks bundle plan -t <target>` | Montre ce que ferait un deploy |
| Deploy | `databricks bundle deploy -t <target>` | Pousse fichiers et artefacts, crée ou met à jour les ressources |
| Run | `databricks bundle run -t <target> <clé>` | Lance une ressource **déjà déployée** |
| Destroy | `databricks bundle destroy -t <target>` | Supprime ressources et fichiers du target |

Détail des commandes dans [05 — CLI](05-cli.md).

## Le fichier `databricks.yml` à la racine
- Un bundle contient **un et un seul** fichier de configuration nommé **`databricks.yml`**, à la **racine** du projet. C'est sa présence qui fait d'un dossier un bundle (y compris dans un Git folder).
- Les commandes `databricks bundle` se lancent depuis ce dossier (ou un sous-dossier).
- Arborescence typique :

```text
sales_etl/
├── databricks.yml           # bundle, include, variables, targets
├── resources/
│   ├── sales.job.yml        # resources.jobs.sales_job
│   └── sales.pipeline.yml   # resources.pipelines.sales_pipeline
├── src/
│   ├── ingest.py
│   └── pipeline.py
├── tests/
└── .gitignore               # contient .databricks/
```

- Le dossier local **`.databricks/`** (cache de déploiement, `variable-overrides.json`) ne se commite pas.

## Mappings top-level

| Mapping | Rôle | Points clés |
|---|---|---|
| `bundle` | Identité du bundle | `name` **obligatoire** ; `databricks_cli_version` ; `cluster_id` (dev seulement) ; `git` (`branch`, `origin_url`, remplis automatiquement) ; `deployment` (`fail_on_active_runs`, `lock.enabled`, `lock.force`) ; `uuid` (généré par `init`) ; `engine` |
| `include` | Autres fichiers de config | Globs **relatifs au `databricks.yml`** ; top-level seulement |
| `variables` | Variables custom | `description`, `default`, `lookup`, `type: complex`, `sensitive` |
| `workspace` | Où et comment déployer | `host`, `profile`, `root_path`, `file_path`, `artifact_path`, `state_path`, `resource_path`… |
| `artifacts` | Build d'artefacts | `type` (`whl`, `jar`, `tgz`), `build`, `path`, `files`, `dynamic_version` |
| `sync` | Fichiers à pousser | `include`, `exclude` (syntaxe `.gitignore`), `paths` (défaut : racine du bundle) |
| `resources` | Objets Databricks | `jobs`, `pipelines`, `dashboards`, `schemas`, `volumes`, `apps`, … |
| `permissions` | Droits sur toutes les ressources | `CAN_VIEW`, `CAN_RUN`, `CAN_MANAGE` |
| `run_as` | Identité d'exécution | `user_name` ou `service_principal_name` |
| `scripts` | Commandes custom | Lancées avec `bundle run <nom>` |
| `targets` | Environnements | Surchargent les mappings ci-dessus |

- Vieux vocabulaire : `environments:` → **`targets:`** ; `${bundle.environment}` → **`${bundle.target}`**.
- `bundle.databricks_cli_version` fixe une contrainte de version, ex. `">= 0.218.0, <= 1.0.0"`.

## Charger les fichiers de ressources avec `include`
- Tout fichier de config autre que `databricks.yml` **doit être listé** dans `include`, sinon il est ignoré.
- Les globs sont **relatifs à l'emplacement du `databricks.yml`**.

```yaml
include:
  - resources/*.yml
  - resources/*/*.yml
```

- Chaque fichier inclus peut contenir les mêmes mappings (`resources`, `targets`, `variables`…) : tout est fusionné en une seule config.
- Convention des templates : un fichier par ressource, suffixé par le type (`*.job.yml`, `*.pipeline.yml`).
- **Chemins relatifs** dans une ressource (`notebook_path`, `libraries.file.path`…) : **relatifs au fichier YAML où ils sont écrits**. Depuis `resources/sales.job.yml`, le notebook `src/ingest.py` s'écrit `../src/ingest.py`.

## Les ressources (`resources`)
### Types de ressources

| Famille | Clés sous `resources` |
|---|---|
| Orchestration | `jobs`, `pipelines` |
| Analytique | `dashboards`, `alerts`, `sql_warehouses`, `quality_monitors` |
| Unity Catalog | `catalogs`, `schemas`, `volumes`, `registered_models` |
| ML / IA | `experiments`, `model_serving_endpoints` |
| Apps et compute | `apps`, `clusters` |
| Sécurité | `secret_scopes` |
| Lakebase | `database_instances`, `database_catalogs`, `synced_database_tables`, `postgres_*` |

### Clé de ressource vs nom
- La **clé YAML** (`sales_job`) est l'identifiant **local** au bundle : c'est elle qu'on passe à `bundle run sales_job` et qu'on référence avec `${resources.jobs.sales_job.id}`.
- Le **`name`** est le nom affiché dans le workspace (`sales-job-${bundle.target}`), préfixé `[dev …]` en mode développement.
- Le bundle garde l'association **clé ↔ ID** dans son **état de déploiement** (`state_path`). Un job du même nom créé à la main n'est **pas** repris : il faut `bundle deployment bind` (voir [05 — CLI](05-cli.md)).

### Exemple job + pipeline
Ces deux fichiers sont ceux du lab de la [fiche de topic](../05-cicd.md#lab-guidé).

```yaml
# resources/sales.pipeline.yml
resources:
  pipelines:
    sales_pipeline:
      name: sales-pipeline-${bundle.target}
      catalog: ${var.catalog}
      schema: ${var.schema}
      serverless: true
      libraries:
        - file:
            path: ../src/pipeline.py
```

```yaml
# resources/sales.job.yml
resources:
  jobs:
    sales_job:
      name: sales-job-${bundle.target}
      schedule:
        quartz_cron_expression: "0 0 6 * * ?"
        timezone_id: Europe/Paris
      parameters:
        - name: catalog
          default: ${var.catalog}
        - name: schema
          default: ${var.schema}
        - name: row_limit
          default: ${var.row_limit}
      tasks:
        - task_key: ingest
          notebook_task:
            notebook_path: ../src/ingest.py
        - task_key: refresh_pipeline
          depends_on:
            - task_key: ingest
          pipeline_task:
            pipeline_id: ${resources.pipelines.sales_pipeline.id}
```

- `${resources.pipelines.sales_pipeline.id}` : l'ID réel est connu **au déploiement**. On ne code jamais un ID en dur.
- Les champs d'une ressource suivent l'API REST correspondante (Jobs API, Pipelines API…).

### Autres ressources utiles
```yaml
resources:
  schemas:
    sales_schema:
      catalog_name: ${var.catalog}
      name: sales_${bundle.target}
  volumes:
    landing:
      catalog_name: ${var.catalog}
      schema_name: ${resources.schemas.sales_schema.name}
      name: landing
      volume_type: MANAGED
```

## Identité d'exécution (`run_as`)
- Sépare **qui déploie** de **qui exécute** les jobs et pipelines.
- Clés : `user_name` (email d'un utilisateur actif) ou `service_principal_name` (**application ID** d'un SP actif). `group_name` n'est accepté que dans le `run_as` **d'une ressource** job ou pipeline, pas au top-level ni dans un target.
- Se place au top-level ou dans un target (le plus courant : un `run_as` par target).
- **Un non-admin ne peut mettre que son propre email** dans `run_as`.
- Identité de déploiement ≠ identité d'exécution : supporté **seulement pour les jobs et les pipelines**. `run_as` n'est pas supporté pour les model serving endpoints (erreur si présents).
- En prod : **service principal** recommandé, « the most secure way » ; il découple le droit d'exécuter de l'identité qui a déployé et permet de donner moins de droits à l'identité d'exécution.

```yaml
run_as:
  service_principal_name: "<application-id>"   # défaut pour tous les targets
targets:
  dev:
    mode: development
    default: true
    run_as:
      user_name: alice@example.com
  prod:
    mode: production
    run_as:
      service_principal_name: "<application-id>"
```

## Droits sur les ressources (`permissions`)
- Le mapping **top-level** `permissions` s'applique à **toutes les ressources supportées** ; c'est l'approche recommandée.
- Niveaux top-level : **`CAN_VIEW`**, **`CAN_RUN`**, **`CAN_MANAGE`**, attribués à `user_name`, `group_name` ou `service_principal_name`. Ils sont traduits pour chaque type (ex. pour un job : `CAN_VIEW`, `CAN_MANAGE_RUN`, `CAN_MANAGE`).
- On peut aussi mettre `permissions` **sous une ressource** avec les niveaux propres à son type :

| Ressource | Niveaux |
|---|---|
| Jobs | `CAN_VIEW`, `CAN_MANAGE_RUN`, `CAN_MANAGE`, `IS_OWNER` (+ `CAN_EDIT`) |
| Pipelines | `CAN_VIEW`, `CAN_RUN`, `CAN_MANAGE`, `IS_OWNER` (+ `CAN_EDIT`) |
| SQL warehouses | `CAN_VIEW`, `CAN_MONITOR`, `CAN_USE`, `CAN_MANAGE`, `IS_OWNER` |
| Secret scopes | `READ`, `WRITE`, `MANAGE` |

- Règles de fusion : une permission définie **sur la ressource** pour un principal **ignore** la permission top-level de ce même principal ; des entrées de même niveau (top-level + target) se combinent vers la **plus haute** (un target peut augmenter un droit, pas le baisser).

```yaml
permissions:
  - group_name: data-engineers
    level: CAN_MANAGE
  - group_name: analysts
    level: CAN_VIEW
  - service_principal_name: "<application-id>"
    level: CAN_RUN
```

- En `mode: production` **sans** service principal dans `run_as`, `run_as` **et** `permissions` doivent être définis (voir [03 — Targets](03-targets.md)).

## Artefacts construits (`artifacts`)
- Pour **construire** un artefact local et le déployer avec le bundle (wheel Python, JAR).

```yaml
artifacts:
  sales_lib:
    type: whl                    # whl | jar | tgz
    build: uv build --wheel      # défaut wheel : python setup.py bdist_wheel
    path: .                      # relatif au fichier de config

resources:
  jobs:
    sales_job:
      tasks:
        - task_key: main
          python_wheel_task:
            package_name: sales_lib
            entry_point: main
          libraries:
            - whl: ./dist/*.whl
```

- Les artefacts sont uploadés sous `workspace.artifact_path` (défaut `${workspace.root_path}/artifacts`, pas de DBFS).
- `dynamic_version: true` (whl) ajoute un suffixe de version à chaque déploiement pour forcer la mise à jour de la librairie. Preset équivalent : `artifacts_dynamic_version`.

## Chemins de déploiement (`workspace`, `root_path`)

| Clé | Défaut |
|---|---|
| `root_path` | `/Workspace/Users/${workspace.current_user.userName}/.bundle/${bundle.name}/${bundle.target}` |
| `file_path` | `${workspace.root_path}/files` (code source synchronisé) |
| `artifact_path` | `${workspace.root_path}/artifacts` |
| `state_path` | `${workspace.root_path}/state` (état de déploiement) |

- `host` : URL du workspace. Le CLI cherche dans `~/.databrickscfg` un profil avec le même `host` (plusieurs profils correspondants → préciser `-p`). `profile` force un profil, mais `host` est plus portable.
- **Aucun secret** dans `workspace` : les credentials viennent de l'environnement ou du profil.
- Prod : remplacer le `root_path` par un dossier **partagé ou du SP**, ex. `/Workspace/Shared/.bundle/${bundle.name}/${bundle.target}` ; en mode production sans SP, ces chemins ne doivent **pas** pointer vers un dossier utilisateur.
- `sync_mode` : `overwrite` (défaut), `in-place` (défaut des bundles déployés depuis le workspace, édition directe des sources), `immutable`. Remplace le preset déprécié `source_linked_deployment`.

## Fichiers synchronisés et scripts (approfondissement)
```yaml
sync:
  exclude:
    - "*.csv"
    - tests/fixtures/**
scripts:
  smoke_test:
    content: pytest tests/ -q      # databricks bundle run smoke_test
```
- Par défaut, tout le dossier du bundle est synchronisé (hors fichiers ignorés par `.gitignore`).

## Démarrer avec `bundle init` et les templates

| Template | Contenu |
|---|---|
| `default-python` | Projet Python avec un **job** et un **pipeline ETL** ; demande **`uv`** |
| `default-sql` | Job qui exécute des requêtes SQL sur un **SQL warehouse** |
| `dbt-sql` | dbt-core en local + job avec tâche dbt |
| `default-minimal` | Bundle vide : fichiers requis et variables de catalog, pas d'exemple |
| `default-scala` | JAR Scala pour le serverless |
| `pydabs` | Variante de `default-python` avec la **config en Python** au lieu du YAML |
| `mlops-stacks` | Template MLOps complet |

- Sans nom de template, `bundle init` propose une liste.
- **Templates custom** : `databricks_template_schema.json` (questions posées, ex. `project_name`) + dossier `template/` avec `databricks.yml.tmpl` (syntaxe Go `text/template`, helpers `{{workspace_host}}`, `{{user_name}}`, `{{default_catalog}}`). Source locale ou URL Git (`--template-dir` si le schéma n'est pas à la racine du repo), réponses non interactives avec `--config-file`.

## Moteur de déploiement (approfondissement)
- Historiquement **Terraform**, désormais le moteur **`direct`** : le CLI récent n'accepte plus que `direct`, et `databricks bundle deployment migrate` migre un bundle existant.
- Clé associée : `bundle.engine`.

## Bundles dans le workspace
- Un dossier avec `databricks.yml` à la racine (dans un **Git folder**) est un bundle éditable dans l'UI : changer de target, **Deploy**, lancer une ressource (icône play dans **Bundle resources**).
- Prérequis : workspace files, **Git folder**, **serverless** activé. Aucun CLI local requis.
- S'exécute **en tant qu'utilisateur courant** ; **pas de déploiement vers un autre workspace** depuis l'UI (utiliser une CI).

## Tableaux de comparaison / de décision

| Question | Réponse |
|---|---|
| Où déclarer un nouveau fichier YAML ? | Dans `include` du `databricks.yml` |
| Comment référencer l'ID d'un pipeline du bundle dans un job ? | `${resources.pipelines.<clé>.id}` |
| Qui exécute le job en prod ? | `run_as.service_principal_name` |
| Donner le droit de lancer tous les jobs à un groupe ? | `permissions` top-level, `CAN_RUN` |
| Construire un wheel et le joindre au job ? | `artifacts` (`type: whl`) + `libraries: - whl:` |
| Démarrer vite un projet job + pipeline ? | `bundle init default-python` |
| Éviter qu'on modifie à la main ce que la CI déploie ? | `root_path` partagé en lecture seule + `permissions` |

## Pièges d'examen
- Croire qu'il peut y avoir plusieurs `databricks.yml` ou un autre nom de fichier racine : **un seul `databricks.yml`**.
- Oublier `include` : les fichiers `resources/*.yml` ne sont pas lus.
- Écrire un chemin relatif à la racine du bundle depuis `resources/x.yml` : il est relatif **au fichier YAML**.
- Penser qu'un job créé à la main avec le même `name` sera mis à jour par `deploy` : un **nouveau** job est créé (doublon) sans `bind`.
- Mettre `group_name` dans le `run_as` top-level ou d'un target : seulement au niveau d'un job ou pipeline.
- Penser qu'un non-admin peut mettre l'email d'un collègue dans `run_as` : seulement le sien.
- Confondre les niveaux top-level (`CAN_VIEW` / `CAN_RUN` / `CAN_MANAGE`) et ceux des ressources (`CAN_MANAGE_RUN`, `IS_OWNER`…).
- Choisir un wheel dans un volume ou des models UC pour « déployer jobs et pipelines » : c'est un bundle.
- Mettre un token ou un mot de passe dans `workspace` ou dans `databricks.yml`.
- Utiliser `environments:` ou `${bundle.environment}` : ancien vocabulaire, remplacé par `targets` et `${bundle.target}`.

## Questions flash
1. Quel est le nom actuel des DABs ?
<details><summary>Réponse</summary>

**Declarative Automation Bundles** (formerly Databricks Asset Bundles). Les commandes restent `databricks bundle …`.
</details>

2. Quel mapping est obligatoire dans `bundle` ?
<details><summary>Réponse</summary>

`name`.
</details>

3. Comment charger `resources/jobs.yml` ?
<details><summary>Réponse</summary>

Avec `include: - resources/*.yml` dans `databricks.yml` (globs relatifs au `databricks.yml`).
</details>

4. Un `notebook_path: ../src/x.py` dans `resources/job.yml` est relatif à quoi ?
<details><summary>Réponse</summary>

Au fichier `resources/job.yml` lui-même.
</details>

5. Quel est le `root_path` par défaut ?
<details><summary>Réponse</summary>

`/Workspace/Users/${workspace.current_user.userName}/.bundle/${bundle.name}/${bundle.target}`.
</details>

6. Quelles clés accepte `run_as` au top-level ?
<details><summary>Réponse</summary>

`user_name` ou `service_principal_name` (application ID). `group_name` seulement dans le `run_as` d'un job ou d'un pipeline.
</details>

7. Quels niveaux accepte le mapping `permissions` top-level ?
<details><summary>Réponse</summary>

`CAN_VIEW`, `CAN_RUN`, `CAN_MANAGE`.
</details>

8. Quel template crée un job et un pipeline Python ?
<details><summary>Réponse</summary>

`default-python` (il demande `uv`).
</details>

9. Qu'est-ce qui fait d'un dossier de Git folder un bundle ?
<details><summary>Réponse</summary>

Un fichier `databricks.yml` à sa racine.
</details>

10. Comment le job référence-t-il l'ID du pipeline déployé par le même bundle ?
<details><summary>Réponse</summary>

`pipeline_id: ${resources.pipelines.<clé>.id}`.
</details>

## Sources
- https://docs.databricks.com/aws/en/dev-tools/bundles/ — nom actuel (formerly Databricks Asset Bundles), définition, prérequis CLI 0.218.0, cycle de vie
- https://docs.databricks.com/aws/en/dev-tools/bundles/settings — un seul `databricks.yml`, mappings top-level, mappings d'un target, types de ressources
- https://docs.databricks.com/aws/en/dev-tools/bundles/reference — clés `bundle`, `workspace` (défauts des chemins, `sync_mode`), `artifacts`, `sync`, `scripts`, `include`, `run_as`, `permissions`
- https://docs.databricks.com/aws/en/dev-tools/bundles/resources — liste des ressources, clé vs nom
- https://docs.databricks.com/aws/en/dev-tools/bundles/run-as — `run_as`, restrictions, recommandation SP
- https://docs.databricks.com/aws/en/dev-tools/bundles/permissions — permissions top-level et par ressource, règles de fusion
- https://docs.databricks.com/aws/en/dev-tools/bundles/templates — templates `bundle init`, templates custom
- https://docs.databricks.com/aws/en/dev-tools/bundles/workspace — bundles dans le workspace
- https://docs.databricks.com/aws/en/dev-tools/bundles/workspace-deploy — déploiement depuis l'UI
- https://docs.databricks.com/aws/en/dev-tools/bundles/migrate-resources — doublons sans `bind`
