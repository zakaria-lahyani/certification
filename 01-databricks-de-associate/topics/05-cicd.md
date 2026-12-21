# 5. Implementing CI/CD — 10 %
> Databricks DE Associate · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [Databricks Git folders](05-cicd/01-git-folders.md) — credentials, Create Branch, Commit & Push, Merge/Rebase/Reset, conflits, PR chez le provider, Git folder de prod, limites, sparse checkout
- [Bundles](05-cicd/02-bundles.md) — `databricks.yml`, `include`, `resources`, `run_as`, `permissions`, `artifacts`, `root_path`, templates `bundle init`
- [Targets, modes et presets](05-cicd/03-targets.md) — `default: true`, `mode: development` / `production`, fusion des overrides, presets, promotion
- [Variables et substitutions](05-cicd/04-variables.md) — `${var.x}`, `lookup`, `type: complex`, ordre de priorité, substitutions, deploy-time only
- [Databricks CLI](05-cicd/05-cli.md) — `auth login` et profils, `validate` / `plan` / `deploy` / `run` / `summary` / `destroy`, `generate` + `bind`
- [Sécurité et pipeline CI/CD](05-cicd/06-securite-ci.md) — SP en OAuth M2M, workload identity federation, GitHub Actions / Azure DevOps, `BUNDLE_VAR_`, secret scopes

## Ce qu'il faut maîtriser

**Objectifs officiels (≈ 4-5 questions) :**
1. Workflow de code dans l'UI : branches, commit & push, pull request avec les **Databricks Git folders** (ex-*Repos*).
2. Config par environnement avec les **variables** et **overrides** de targets des **Declarative Automation Bundles** (ex-*Databricks Asset Bundles*, DABs).
3. **Déployer** des bundles pour packager et promouvoir Lakeflow Jobs, pipelines et autres assets en dev / test / prod.
4. Le **Databricks CLI** pour valider, déployer et gérer bundles et assets dans une CI/CD automatisée.

### 1. Databricks Git folders (ex-*Repos*)
- Un Git folder = un **clone d'un dépôt distant** dans le workspace : **Create > Git folder**, URL du repo, provider, nom (sparse checkout optionnel).
- Providers : GitHub, GitLab, Azure DevOps, Bitbucket, AWS CodeCommit. Un repo public se clone sans identifiant ; un repo privé et toute écriture (push) exigent un **Git credential**.
- **Git credential** : **Settings > Linked accounts > Add Git credential** → OAuth (ex. Databricks GitHub App) ou **PAT** du provider. Jusqu'à 10 credentials par user, un credential **par défaut** par provider (utilisé par les jobs et l'API).
- **Service principal** : peut avoir son propre Git credential. C'est le compte à utiliser pour l'automatisation (jobs qui lisent depuis Git, mise à jour d'un Git folder de prod).

**Opérations dans la boîte de dialogue Git** (bouton de branche en haut du notebook ou du dossier) :

| Action | Où / comment | À retenir |
|---|---|---|
| Créer une branche | **Create Branch** → nom + **branche de base** | Toujours à partir de `main` à jour |
| Changer de branche | Liste déroulante des branches | Les changements non commités suivent s'il n'y a pas de conflit |
| Commit & push | Sélectionner les fichiers, **message obligatoire**, **Commit & Push** | Un seul bouton : commit + push |
| Pull | **Pull** | Efface l'état des notebooks (variables en mémoire) |
| Merge | Menu ⋮ → **Merge** | Si pas de conflit, le merge est poussé (`git push`) |
| Rebase | Menu ⋮ → **Rebase** | Réécrit l'historique → **force push** |
| Reset | Menu ⋮ → **Reset** → **Run Git Reset** | = `git reset --hard` + `git push --force` : perd les changements |
| Conflit | Éditer, **Keep all current changes** / **Take all incoming changes**, ou abort → **Mark As Resolved** → **Continue Merge/Rebase** | |

- **Pull request** : la doc actuelle dit de **créer et fusionner la PR dans l'interface du provider Git** (GitHub, Azure DevOps…). L'ancienne UI avait un lien *Create PR* vers GitHub. L'objectif dit « creating pull requests using Databricks Git integration » : retiens **branche dans Databricks → PR chez le provider**.
- Changer de branche **supprime** du workspace les assets absents de la nouvelle branche. En revenant, ils sont recréés avec **de nouveaux IDs et URLs**.
- **Un seul utilisateur** fait les opérations Git sur un Git folder donné. Chaque dev a **son** Git folder dans `/Workspace/Users/<email>/` et **sa** branche.
- **Git folder de production** : créé par un admin hors des dossiers utilisateurs, mis à jour **uniquement par l'automatisation** (CI qui appelle l'API Repos / SDK `w.repos.update(...)` après merge). Les users ont au plus **Can Run**.
- **Recommandation Databricks** : pour la CI/CD, utiliser les **bundles**. Le Git folder de prod suffit seulement si on veut juste pousser du code.
- Workflow type : `feature/x` → Commit & Push → PR vers `main` → revue → merge → la CI valide et déploie le bundle.

### 2. Declarative Automation Bundles : anatomie
- **Infrastructure as code** : jobs, pipelines, dashboards, schémas, volumes, apps, etc. et leur code source décrits en YAML (`databricks.yml` à la racine), versionnés dans Git, déployés par le CLI.
- **Un seul codebase, plusieurs targets** : seules la configuration et les variables changent entre dev, test et prod.

| Mapping top-level | Rôle |
|---|---|
| `bundle` | `name` (**obligatoire**), `git`, `databricks_cli_version`, `deployment`… |
| `include` | Globs des autres fichiers YAML (`resources/*.yml`) |
| `variables` | Variables custom (`description`, `default`, `lookup`, `type: complex`) |
| `workspace` | `host`, `profile`, `root_path`, `artifact_path`, `state_path`… |
| `artifacts` | Build d'artefacts (`type: whl` / `jar`, `build`, `path`) |
| `sync` | `include` / `exclude` / `paths` des fichiers à pousser |
| `resources` | `jobs`, `pipelines`, `dashboards`, `schemas`, `volumes`, `apps`, `secret_scopes`, `sql_warehouses`, `quality_monitors`, `registered_models`… |
| `permissions` | Droits sur toutes les ressources : `CAN_VIEW`, `CAN_RUN`, `CAN_MANAGE` (user, groupe ou SP) |
| `run_as` | Identité d'exécution des jobs : `user_name` ou `service_principal_name` (application ID) ; `group_name` seulement dans le `run_as` d'un job ou d'un pipeline |
| `scripts` | Commandes custom lançables avec `bundle run` |
| `targets` | Environnements, chacun pouvant surcharger les mappings ci-dessus |

- **Sous un target** on peut mettre : `default`, `mode`, `presets`, `workspace`, `variables`, `resources`, `artifacts`, `sync`, `permissions`, `run_as`, `git`, `bundle`, `cluster_id`.
- **Exactement un** target peut avoir `default: true`. Sans `-t`, c'est lui qui est utilisé.
- Les chemins relatifs (`notebook_path: ../src/x.py`) sont **relatifs au fichier YAML où ils sont écrits**.
- `workspace.root_path` par défaut : `/Workspace/Users/${workspace.current_user.userName}/.bundle/${bundle.name}/${bundle.target}`.
- Ancien vocabulaire : `environments:` → **`targets:`**, `${bundle.environment}` → **`${bundle.target}`**.

```yaml
# databricks.yml
bundle:
  name: sales_etl

include:
  - resources/*.yml             # définitions de jobs et de pipelines

variables:
  catalog:
    description: Catalog cible
    default: dev_catalog
  warehouse_id:
    lookup:
      warehouse: "Shared SQL"   # nom → ID, résolu au déploiement
  job_cluster:
    type: complex               # objet / map, pas une simple chaîne
    default:
      spark_version: 15.4.x-scala2.12
      node_type_id: Standard_DS3_v2
      num_workers: 2
  db_password:
    description: Pas de default → doit être fourni (BUNDLE_VAR_db_password)

resources:
  jobs:
    sales_job:
      name: sales-job-${bundle.target}
      tasks:
        - task_key: ingest
          notebook_task:
            notebook_path: ./src/ingest.ipynb
            base_parameters:
              catalog: ${var.catalog}

targets:
  dev:
    mode: development
    default: true
    workspace:
      host: https://adb-111.azuredatabricks.net
  prod:
    mode: production
    git:
      branch: main              # prod refuse de déployer depuis une autre branche
    variables:
      catalog: prod_catalog
    workspace:
      host: https://adb-222.azuredatabricks.net
      root_path: /Workspace/Shared/.bundle/${bundle.name}/${bundle.target}
    run_as:
      service_principal_name: "<application-id>"
    resources:
      jobs:
        sales_job:
          schedule:
            quartz_cron_expression: "0 0 6 * * ?"
            timezone_id: Europe/Paris
```

### 3. Variables, substitutions et overrides
- **Déclaration** dans `variables:`. Type string par défaut. `type: complex` est la **seule** autre valeur (objet ou liste). La validation échoue si une variable complexe a un `default` scalaire.
- **Référence** : `${var.<nom>}`.
- **Variable sans `default`** = obligatoire : le déploiement échoue si personne ne la fournit.
- **`lookup`** : résout un **nom** en **ID** au déploiement. Types : `alert`, `cluster`, `cluster_policy`, `dashboard`, `instance_pool`, `job`, `metastore`, `notification_destination`, `pipeline`, `query`, `service_principal`, `warehouse`. Échec si le nom n'existe pas ou correspond à plusieurs objets.
- **`sensitive`** (récent) : la valeur est masquée dans `bundle validate -o json`.
- Les variables de bundle sont résolues **au déploiement**, pas à l'exécution. Pour une valeur qui change à chaque run, utilise les **job parameters**.

**Priorité des valeurs** (de la plus forte à la plus faible) :

| # | Source | Exemple |
|---|---|---|
| 1 | Option `--var` | `databricks bundle deploy -t prod --var="catalog=hotfix"` |
| 2 | Variable d'environnement `BUNDLE_VAR_<nom>` | `export BUNDLE_VAR_catalog=hotfix` |
| 3 | Fichier `.databricks/bundle/<target>/variable-overrides.json` | `{"catalog": "hotfix"}` |
| 4 | `variables:` sous le target | `targets.prod.variables.catalog` |
| 5 | `default` de la variable | `variables.catalog.default` |

- Une variable **complexe** ne peut **pas** être passée par `--var` ni par `BUNDLE_VAR_` : `default`, target ou `variable-overrides.json` seulement. Confirmé dans le code source actuel du CLI (messages `setting variables of complex type via --var flag is not supported` et `setting via environment variables (...) is not supported for complex variable`) ; la doc officielle dit seulement que les complexes peuvent aller dans `variable-overrides.json`.

**Substitutions prédéfinies**

| Famille | Exemples |
|---|---|
| Bundle | `${bundle.name}`, `${bundle.target}` |
| Workspace | `${workspace.host}`, `${workspace.root_path}`, `${workspace.file_path}` |
| Utilisateur courant | `${workspace.current_user.userName}` (email), `${workspace.current_user.short_name}` |
| Ressources | `${resources.jobs.<clé>.id}`, `${resources.pipelines.<clé>.id}` (ex. `pipeline_task.pipeline_id`) |
| Variables | `${var.<nom>}` |

**Overrides de target** : un target peut redéfinir n'importe quel morceau d'une ressource (taille du compute, schedule, notifications…). La définition du target est **fusionnée** avec la définition top-level et la remplace pour ce target.

### 4. Modes de déploiement et presets

| `mode: development` | `mode: production` |
|---|---|
| Noms préfixés **`[dev ${workspace.current_user.short_name}]`** (sauf fichiers et notebooks) + tag `dev` sur jobs et pipelines | Pas de préfixe |
| **Schedules et triggers en pause** (rétablir avec `pause_status: UNPAUSED`) | Schedules actifs |
| **Runs concurrents autorisés** (`max_concurrent_runs: 1` pour annuler) | Valeurs du YAML |
| Pipelines déployés avec `development: true` | Vérifie que les pipelines ont `development: false` |
| `--cluster-id` / `cluster_id` autorisés pour réutiliser un cluster | Override de cluster **interdit** |
| **Deployment lock désactivé** | Lock actif (`--force-lock` pour forcer) |
| Déploiement isolé par utilisateur (dans son `root_path` perso) | Vérifie que la branche Git courante = `git.branch` du target (sinon `--force`) |
| | **Service principal recommandé** (`run_as`). Sans SP : `run_as` et `permissions` doivent être définis, et les chemins (`root_path`, `state_path`…) ne doivent pas pointer vers un utilisateur |

- **`presets`** (sous un target) : `name_prefix`, `trigger_pause_status` (`PAUSED`/`UNPAUSED`), `jobs_max_concurrent_runs`, `pipelines_development`, `tags`, `artifacts_dynamic_version`.
- Ordre : **réglage de la ressource > presets > défauts du mode**.
- Bonne pratique prod : déployer dans un dossier en lecture seule (`/Workspace/Shared/...` ou dossier du SP) pour que personne ne modifie à la main ce que la CI a déployé.

### 5. Databricks CLI
- CLI actuel = binaire Go (≥ 0.205), pas l'ancien `pip install databricks-cli`. Install : `winget install Databricks.DatabricksCLI`, `brew install databricks/tap/databricks`, ou script `curl … setup-cli/main/install.sh | sh`. Version : `databricks -v`.
- **Auth interactive (dev)** : `databricks auth login --host <url>` (OAuth U2M, crée un profil dans `~/.databrickscfg`) ; `databricks auth profiles` ; `-p <profil>` sur n'importe quelle commande.
- **Auth CI (non interactive)** : **service principal** en **OAuth M2M** via `DATABRICKS_HOST` + `DATABRICKS_CLIENT_ID` (application ID) + `DATABRICKS_CLIENT_SECRET`. Les variables d'environnement passent avant le profil. Sur GitHub Actions, Databricks recommande la **workload identity federation** (`DATABRICKS_AUTH_TYPE: github-oidc`) pour ne stocker aucun secret.

| Commande `databricks bundle …` | Rôle | Flags utiles |
|---|---|---|
| `init [template]` | Squelette depuis un template | `--output-dir`, `--template-dir` |
| `validate` | Vérifie la config (syntaxe, schéma, références) | `-t`, `-o json` (config résolue) |
| `plan` | Montre ce que ferait un deploy, sans rien changer | `-t` |
| `deploy` | Pousse fichiers et artefacts, crée ou met à jour les ressources | `-t`, `--var`, `--force`, `--force-lock`, `--auto-approve`, `--fail-on-active-runs`, `-c/--cluster-id` |
| `run <clé>` | Lance un job, un pipeline, une app ou un script **déjà déployé** | `--params k=v`, `--only <task>`, `--no-wait`, `--full-refresh-all`, `--validate-only` |
| `summary` | Identité du bundle et ressources déployées, avec liens | `-t` |
| `open <clé>` | Ouvre la ressource dans le navigateur | |
| `destroy` | **Supprime définitivement** ressources et fichiers du target | `--auto-approve` |
| `generate job\|pipeline\|dashboard` | Génère le YAML d'une ressource **existante** (créée dans l'UI) | `--existing-job-id`, `--bind` |
| `deployment bind <clé> <id>` / `unbind` | Lie une ressource du bundle à une ressource existante (pas de doublon) | `--auto-approve` |
| `sync` | Synchronisation one-way des fichiers locaux vers le workspace | `--watch`, `--dry-run` |

- **Templates** `bundle init` : `default-python` (job + pipeline ETL, demande `uv`), `default-sql` (job SQL sur warehouse), `dbt-sql`, `default-minimal` (vide), `default-scala`, `pydabs` (config en Python), `mlops-stacks`. Templates custom : `databricks_template_schema.json` + dossier `template/`.
- **Autres groupes du CLI** : `databricks workspace` (list, import, export), `databricks fs` (`ls`, `cp` sur volumes et DBFS), `databricks jobs` (list, run-now, get), `databricks pipelines`, `databricks secrets` (create-scope, put-secret, list-secrets), `databricks repos` (Git folders), `databricks clusters`.
- **Bundles dans le workspace** : un Git folder avec un `databricks.yml` à la racine est reconnu comme bundle. On peut le **déployer et le lancer depuis l'UI** (bouton Deploy). Prérequis : workspace files + serverless. Pas de déploiement vers **un autre workspace** depuis l'UI : il faut une CI avec le CLI.

### 6. Secrets
- **Jamais** dans `databricks.yml`, un notebook, un fichier texte, ni un `spark.conf.set` en clair.
- Pour l'examen : on déclare une **variable** (`db_password`) et la CI la fournit via **`BUNDLE_VAR_db_password`**, lue dans le coffre de la CI (GitHub Secrets, variable secrète Azure DevOps, Key Vault).
- En pratique, le mieux est que le code lise le secret **à l'exécution** dans un **secret scope** : `dbutils.secrets.get(scope="kv", key="db_pwd")`, ou `{{secrets/kv/db_pwd}}` dans une conf Spark ou une variable d'environnement du cluster. Le bundle ne transporte alors que les noms de scope et de clé.
- `databricks bundle encrypt` **n'existe pas**.

### 7. Pipeline CI/CD type (GitHub Actions)

```yaml
# .github/workflows/deploy.yml
name: deploy-bundle
on:
  push:
    branches: [main]          # après merge de la PR
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: prod
    env:                      # au niveau du job : valable pour validate ET deploy
      DATABRICKS_HOST: ${{ vars.DATABRICKS_HOST }}
      DATABRICKS_CLIENT_ID: ${{ secrets.SP_CLIENT_ID }}
      DATABRICKS_CLIENT_SECRET: ${{ secrets.SP_CLIENT_SECRET }}
      BUNDLE_VAR_db_password: ${{ secrets.DB_PASSWORD }}
    steps:
      - uses: actions/checkout@v4
      - uses: databricks/setup-cli@main     # installe le CLI
      - run: databricks bundle validate -t prod
      - run: databricks bundle deploy -t prod
```

- Sur **Azure DevOps** : même logique (installer le CLI, variables `DATABRICKS_*` en variables secrètes du pipeline, `validate` puis `deploy -t`).
- Variante typique : PR ouverte → `validate` + `deploy -t test` + `run -t test` (tests d'intégration) ; merge sur `main` → `deploy -t prod`.

### 8. Promotion dev → test → prod
1. **Dev** : `bundle deploy` (target par défaut, `mode: development`) → ressources `[dev <short_name>]`, schedules en pause.
2. **PR** → la CI lance `validate`, puis `deploy -t test` et `run -t test`.
3. **Merge** → la CI lance `deploy -t prod` avec le service principal. **Même commit, autre target** : on ne copie jamais de notebooks à la main.

## Mind map
```mermaid
mindmap
  root((CI CD))
    Git folders
      Ex Repos
      Git credential PAT OAuth
      Create Branch base main
      Commit and Push message
      Pull Merge Rebase Reset
      PR chez le provider
      Prod folder via automation
    Bundles
      Ex DABs
      databricks yml racine
      include resources yml
      resources jobs pipelines
      run as permissions
    Targets
      default true sans t
      mode development
      prefixe dev short name
      schedules en pause
      mode production
      branche git verifiee
      presets
    Variables
      var nom
      lookup nom vers ID
      type complex
      CLI ENV fichier target default
      deploy time only
    CLI
      auth login profil
      validate plan deploy
      run summary destroy
      generate et bind
    Securite
      Service principal M2M
      BUNDLE VAR depuis CI
      secret scope runtime
```

## Cheat codes
- **« V-D-R » = Validate → Deploy → Run.** L'ordre des commandes dans un pipeline CI, avec `-t <target>` à chaque fois.
- **« Secret en CI → BUNDLE_VAR_ ».** Variable déclarée dans `databricks.yml`, valeur injectée par le coffre de la CI. `bundle encrypt` n'existe pas.
- **« CLI > ENV > fichier > target > default »** : l'ordre de priorité des variables. Moyen mnémo : **« Ce Est Facile, Tu Devines »**.
- **« Complex = pas de CLI ni d'ENV ».** Une variable `type: complex` vient de `default`, du target ou de `variable-overrides.json`.
- **« Même code, autre target ».** La promotion redéploie le même commit vers un autre `-t`, elle ne copie pas de notebooks.
- **« DEV = Décoré, Endormi, Variable »** : préfixe `[dev short_name]`, schedules en pause, runs concurrents et cluster override permis.
- **« PROD = Pas de préfixe, Run_as, Origine Git, Droits »** : pas de préfixe, `run_as` (SP), branche Git vérifiée, `permissions` exigées sans SP.
- **« PR = Provider ».** Branche, commit et push dans Databricks ; la pull request se crée et se fusionne chez GitHub / Azure DevOps.
- **« Rebase et Reset = force push ».** À éviter sur une branche partagée.
- **« Lookup = Nom → ID ».** On écrit le nom du warehouse ou du cluster, le CLI trouve l'ID au déploiement.
- **« Generate puis Bind ».** Pour reprendre un job créé dans l'UI sans le dupliquer.
- **« Deploy, versionner, orchestrer » → Bundles.** Pas les models UC, pas un wheel dans un volume, pas l'historique des notebooks.

## Pièges d'examen
- Croire que l'historique de révisions d'un notebook suffit comme versioning : il ne versionne pas l'orchestration.
- Packager des wheels dans un volume : ça déploie une librairie, pas les jobs ni les pipelines.
- Utiliser des **models UC** et leurs alias pour représenter des jobs ETL : hors sujet.
- Mettre un mot de passe dans `databricks.yml`, un `passwords.txt` ou un `spark.conf.set`.
- Inventer `databricks bundle encrypt` : n'existe pas.
- Oublier `-t` : c'est le target `default: true` qui est déployé, souvent dev.
- Créer la PR « dans Databricks » : la doc actuelle la place chez le provider Git.
- Penser que `bundle run` déploie : il lance une ressource **déjà déployée**. Il faut `deploy` avant.
- Croire que `bundle validate` crée quelque chose : il ne fait que vérifier. `plan` prévisualise, `deploy` applique.
- Confondre **variable de bundle** (résolue au déploiement) et **job parameter** (valeur au run).
- `BUNDLE_VAR_x` défini en CI **et** `--var="x=…"` sur la commande : c'est `--var` qui gagne.
- Passer une variable `complex` par `--var` : non supporté.
- Croire que `mode: development` utilise un autre workspace : il change seulement le nommage, les schedules, la concurrence et le lock. Le workspace vient de `workspace.host` ou du profil.
- Deploy prod qui échoue parce que la branche locale n'est pas celle du `git.branch` du target : c'est un garde-fou du mode production (`--force` pour passer outre).
- Deploy prod qui échoue faute de `run_as` / `permissions` alors qu'on n'utilise pas de SP : contrôle du mode production.
- `destroy` supprime les ressources du target **et** les fichiers déployés. À ne jamais lancer en prod par réflexe.
- Le CI qui met les variables `DATABRICKS_*` seulement sur l'étape `deploy` : `validate` échoue aussi sans auth. Mets-les au niveau du job.
- Changer de branche dans un Git folder : les notebooks absents de la branche disparaissent du workspace, et reviennent avec un **nouvel ID**. Les jobs qui pointaient dessus par ID cassent.
- Plusieurs devs dans le même Git folder : non supporté, chacun son Git folder.

## Lab guidé
**Durée : ~60 min.** Objectif : un bundle avec un job et un pipeline, deux targets, des variables surchargées, puis le flux Git.

| Élément | Free Edition | Workspace payant (Azure Premium…) |
|---|---|---|
| CLI, `auth login`, `bundle init / validate / deploy / run / destroy` | Oui (serverless uniquement) | Oui |
| Deux environnements | **Simulés** : deux targets sur le même workspace, schémas différents | Vrais workspaces dev / prod (`host` différents) |
| Pipelines | Un seul pipeline actif à la fois par type → lance dev et prod l'un après l'autre | Sans limite pratique |
| Git folder + GitHub PAT | Oui | Oui |
| Service principal OAuth M2M, CI GitHub Actions | Non : pas de console de compte (à vérifier) | Oui |
| Clusters custom, `type: complex` pour un job cluster | Non (serverless only) | Oui |

**Étape 1 — Installer le CLI (5 min)**
```powershell
winget install Databricks.DatabricksCLI
databricks -v          # attendu : 0.2xx ou plus récent
```

**Étape 2 — S'authentifier (3 min)**
```powershell
databricks auth login --host https://<ton-workspace>.cloud.databricks.com
# nom de profil proposé : accepte ou tape "lab"
databricks auth profiles     # attendu : ton profil avec Valid = YES
```

**Étape 3 — Préparer deux schémas (2 min)** : dans le SQL editor :
```sql
CREATE SCHEMA IF NOT EXISTS workspace.sales_dev;
CREATE SCHEMA IF NOT EXISTS workspace.sales_prod;
```

**Étape 4 — Initialiser le bundle (3 min)**
```powershell
databricks bundle init default-minimal   # nom du projet : sales_etl
cd sales_etl
```
Observe les fichiers générés (`databricks.yml`, dossiers). Tu vas remplacer `databricks.yml` par celui de l'étape 7. Variante : `default-python` génère un job et un pipeline tout faits, mais demande `uv`.

**Étape 5 — Le code source (5 min)**

`src/ingest.py` :
```python
# Databricks notebook source
catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
row_limit = int(dbutils.widgets.get("row_limit"))
df = spark.read.table("samples.nyctaxi.trips").limit(row_limit)
df.write.mode("overwrite").saveAsTable(f"{catalog}.{schema}.raw_trips")
```

`src/pipeline.py` :
```python
from pyspark import pipelines as dp

@dp.materialized_view
def trips_by_zip():
    return spark.read.table("raw_trips").groupBy("pickup_zip").count()
```

**Étape 6 — Les ressources (5 min)**

`resources/sales.pipeline.yml` :
```yaml
resources:
  pipelines:
    sales_pipeline:
      name: sales-pipeline-${bundle.target}
      catalog: ${var.catalog}
      schema: ${var.schema}
      serverless: true
      libraries:
        - file:
            path: ../src/pipeline.py     # relatif à CE fichier YAML
```

`resources/sales.job.yml` :
```yaml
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

**Étape 7 — `databricks.yml` avec variables et targets (5 min)**
```yaml
bundle:
  name: sales_etl

include:
  - resources/*.yml

variables:
  catalog:
    description: Catalog UC cible
    default: workspace
  schema:
    description: Schéma cible
    default: sales_dev
  row_limit:
    description: Nombre de lignes ingérées
    default: "100"

targets:
  dev:
    mode: development
    default: true
    workspace:
      host: https://<ton-workspace>.cloud.databricks.com
  prod:
    mode: production
    workspace:
      host: https://<ton-workspace>.cloud.databricks.com   # même workspace en Free Edition
      root_path: /Workspace/Shared/.bundle/${bundle.name}/${bundle.target}
    variables:
      schema: sales_prod
      row_limit: "1000"
    run_as:
      user_name: ${workspace.current_user.userName}
    permissions:
      - user_name: ${workspace.current_user.userName}
        level: CAN_MANAGE
```

**Étape 8 — Valider (2 min)**
```powershell
databricks bundle validate            # target par défaut = dev
databricks bundle validate -t prod -o json   # cherche "schema": "sales_prod"
```
Attendu : `Validation OK!` pour dev. En prod, un avertissement sur `run_as` / `permissions` / `root_path` vient du garde-fou du mode production : lis-le et corrige.

**Étape 9 — Déployer et lancer en dev (8 min)**
```powershell
databricks bundle deploy -t dev
databricks bundle summary -t dev
databricks bundle run -t dev sales_job
```
À observer dans l'UI :
- Job nommé **`[dev <ton_short_name>] sales-job-dev`**, avec le tag `dev`.
- Son schedule est **Paused**.
- Pipeline en mode **Development**.
- Fichiers sous `/Workspace/Users/<toi>/.bundle/sales_etl/dev/`.
- Tables `workspace.sales_dev.raw_trips` (100 lignes) et `trips_by_zip`.

**Étape 10 — Surcharger une variable (5 min)**
```powershell
$env:BUNDLE_VAR_row_limit = "500"          # bash : export BUNDLE_VAR_row_limit=500
databricks bundle validate -o json | Select-String row_limit    # attendu : 500
databricks bundle deploy --var="row_limit=42"
```
Attendu : le paramètre `row_limit` du job vaut **42**, car `--var` passe avant `BUNDLE_VAR_`. Ensuite :
```powershell
Remove-Item Env:BUNDLE_VAR_row_limit
databricks bundle deploy               # revient à 100 (default)
```
Bonus : crée `.databricks/bundle/dev/variable-overrides.json` contenant `{"row_limit": "250"}`, redéploie et vérifie que la valeur est 250.

**Étape 11 — Promouvoir en prod (5 min)**
```powershell
databricks bundle deploy -t prod
databricks bundle run -t prod sales_job
```
À observer :
- Job nommé `sales-job-prod`, **sans préfixe**.
- Schedule **actif**.
- Pipeline non-development.
- Données dans `sales_prod`, avec 1000 lignes.
- Fichiers sous `/Workspace/Shared/.bundle/sales_etl/prod/`.

C'est le **même code** que dans les étapes précédentes, déployé vers un autre target.

**Étape 12 — Nettoyer (2 min)**
```powershell
databricks bundle destroy -t dev --auto-approve
databricks bundle destroy -t prod --auto-approve
```
Attendu : jobs, pipelines et dossiers `.bundle/...` supprimés. Les schémas créés à la main restent.

**Étape 13 — Git folder (10 min)**
1. Sur GitHub : crée un repo `sales-etl` et pousse-y le dossier du bundle (`git init`, `git add .`, `git commit`, `git push`). Ajoute `.databricks/` au `.gitignore`.
2. Sur GitHub, crée un **PAT** (fine-grained, accès *Contents* en lecture et écriture). Dans Databricks : **Settings > Linked accounts > Add Git credential** → GitHub → colle le PAT.
3. **Workspace > Create > Git folder** → URL du repo. Attendu : le dossier apparaît dans ton espace utilisateur, sur la branche `main`.
4. Ouvre la boîte de dialogue Git → **Create Branch** `feature/limit-200` à partir de `main`.
5. Dans `databricks.yml`, passe le `default` de `row_limit` à `"200"`. La boîte de dialogue Git montre le diff. Saisis un message → **Commit & Push**.
6. Sur GitHub, ouvre une **pull request** `feature/limit-200` → `main`, puis merge.
7. Dans Databricks, reviens sur `main` et clique sur **Pull**. Attendu : la valeur 200 est présente.
8. Bonus : le Git folder contient un `databricks.yml` à sa racine, donc il est reconnu comme bundle. Essaie le **déploiement depuis l'UI** du workspace.

**Étape 14 (workspace payant) — CI** : crée un service principal, génère un **OAuth secret** (Settings > Identity and access > Service principals > Secrets), donne-lui les droits, mets `SP_CLIENT_ID` / `SP_CLIENT_SECRET` dans les secrets GitHub, ajoute le workflow de la section 7, remplace `run_as` par `service_principal_name`, puis merge une PR et regarde le deploy partir.

## Questions d'entraînement

**Q1.** *(Obj. 1 — Git folders)* A data engineer must change a notebook stored in a Databricks Git folder. Team policy forbids direct commits to `main`, and every change must be reviewed. What is the correct workflow?
- A. Edit the notebook on `main`, then use **Commit & Push**; reviewers check the notebook revision history.
- B. In the Git dialog, use **Create Branch** from `main`, edit, **Commit & Push** to the new branch, then open a pull request in the Git provider and merge it after review.
- C. Clone the notebook into the user's home folder, edit it, and use **Reset** on `main` to replace the old version.
- D. Use **Rebase** on `main` so the change is applied without a commit.

<details><summary>Réponse</summary>

**B.** Branche créée depuis `main` dans la boîte de dialogue Git, puis Commit & Push, puis PR et revue chez le provider avant le merge.
- A : commit direct sur `main`, interdit ici. L'historique de révisions n'est pas une revue de code.
- C : Reset = `git reset --hard` + force push. On perd des changements, et il n'y a aucune revue.
- D : un rebase réécrit l'historique (force push). Il n'applique pas de modification sans commit.
</details>

**Q2.** *(Obj. 1 — Git folders)* A job references a notebook by its workspace path inside a user's Git folder. The user switches the Git folder to a branch where this notebook does not exist, then switches back. What happens?
- A. Nothing; Git folders keep all notebooks from every branch.
- B. The notebook is removed while on the other branch and recreated with a new ID and URL when switching back.
- C. The switch is blocked until the job is deleted.
- D. The notebook is moved to the Trash with its original ID and restored unchanged.

<details><summary>Réponse</summary>

**B.** Changer de branche supprime les assets absents de la branche cible. En revenant, ils sont recréés avec de **nouveaux IDs et URLs**, et cette perte d'ID est irréversible.
- A : faux, le Git folder reflète uniquement la branche courante.
- C : aucun blocage de ce type n'existe.
- D : l'ID d'origine n'est pas conservé.
</details>

**Q3.** *(Obj. 2 — Variables)* Given:
```yaml
variables:
  catalog:
    default: dev_cat
targets:
  prod:
    variables:
      catalog: prod_cat
```
The CI runner exports `BUNDLE_VAR_catalog=stage_cat` and runs `databricks bundle deploy -t prod --var="catalog=hotfix_cat"`. Which catalog is used?
- A. `dev_cat`
- B. `prod_cat`
- C. `stage_cat`
- D. `hotfix_cat`

<details><summary>Réponse</summary>

**D.** Priorité : `--var` > `BUNDLE_VAR_` > `variable-overrides.json` > target > default.
- A : le default est la source la plus faible.
- B : la valeur du target perd face à l'env et à `--var`.
- C : `BUNDLE_VAR_` perd seulement face à `--var`, qui est présent ici.
</details>

**Q4.** *(Obj. 2 — Variables)* A bundle defines `job_cluster` with `type: complex`, holding `spark_version`, `node_type_id` and `num_workers`. The team wants a larger cluster in `prod` only, without changing the CLI command used by CI. Which approach works?
- A. `export BUNDLE_VAR_job_cluster='{"num_workers": 8}'`
- B. Override `variables.job_cluster` under `targets.prod` with the full object.
- C. `databricks bundle deploy -t prod --var="job_cluster.num_workers=8"`
- D. Change the variable to `type: string` and parse JSON at run time.

<details><summary>Réponse</summary>

**B.** Une variable complexe se surcharge dans le target, dans `variable-overrides.json` ou dans son default.
- A et C : une variable complexe ne peut **pas** être passée par `BUNDLE_VAR_` ni par `--var`.
- D : bricolage inutile. Une variable de bundle est résolue au déploiement, pas au run.
</details>

**Q5.** *(Obj. 2 — Variables)* A SQL task must use the warehouse named "Analytics WH", whose ID differs in each workspace. Which configuration avoids hardcoding IDs?
- A.
```yaml
variables:
  wh_id:
    lookup:
      warehouse: "Analytics WH"
```
- B.
```yaml
variables:
  wh_id:
    default: ${warehouse.Analytics WH.id}
```
- C.
```yaml
variables:
  wh_id:
    type: complex
    default: "Analytics WH"
```
- D. Store the ID in a secret scope and read it with `dbutils.secrets.get` in `databricks.yml`.

<details><summary>Réponse</summary>

**A.** `lookup` résout un nom (warehouse, cluster, job, pipeline, policy…) en ID au moment du déploiement, dans le workspace du target.
- B : cette substitution n'existe pas.
- C : `complex` attend un objet, et un default scalaire fait échouer la validation.
- D : `dbutils` s'exécute dans un notebook, pas dans le YAML. Et un ID de warehouse n'est pas un secret.
</details>

**Q6.** *(Obj. 3 — Deploy)* A developer runs `databricks bundle deploy` with this target:
```yaml
targets:
  dev:
    mode: development
    default: true
```
The job in the bundle has a daily schedule. What do they see in the workspace?
- A. A job named `sales-job` with an active schedule, identical to production.
- B. A job prefixed `[dev <short_name>]`, tagged `dev`, with its schedule paused.
- C. Nothing, because `-t dev` is mandatory.
- D. A job deployed to a separate development workspace created automatically.

<details><summary>Réponse</summary>

**B.** `mode: development` préfixe les noms par `[dev ${workspace.current_user.short_name}]`, ajoute le tag `dev` et met schedules et triggers en pause. Il autorise aussi les runs concurrents.
- A : c'est le comportement de `mode: production`.
- C : sans `-t`, la CLI utilise le target `default: true`, ici dev.
- D : le mode ne crée aucun workspace. Le workspace vient de `host` ou du profil.
</details>

**Q7.** *(Obj. 3 — Deploy)* A production job was built by hand in the Jobs UI. The team wants to manage it with a bundle from now on, **without** creating a duplicate job or losing its run history. Which sequence is correct?
- A. `databricks bundle generate job --existing-job-id <id>`, then `databricks bundle deployment bind <key> <id>`, then `databricks bundle deploy -t prod`.
- B. Delete the job, then `databricks bundle deploy -t prod`.
- C. `databricks jobs export <id>` then `databricks bundle init --from-job <id>`.
- D. `databricks bundle deploy -t prod --force` with a resource of the same name.

<details><summary>Réponse</summary>

**A.** `generate` écrit le YAML de la ressource existante. `deployment bind` lie la clé du bundle à l'ID existant, et le deploy met à jour ce job au lieu d'en créer un. On peut aussi faire `generate … --bind` en une seule commande.
- B : on perd l'historique des runs et l'ID.
- C : ces commandes et flags n'existent pas.
- D : le nom ne sert pas de clé de liaison. Un deploy sans bind crée un **nouveau** job. `--force` sert à passer outre le contrôle de branche Git.
</details>

**Q8.** *(Obj. 4 — CLI en CI)* A GitHub Actions workflow must deploy a bundle to production non-interactively, following Databricks recommendations for automation. Which setup is appropriate?
- A. Run `databricks auth login` in the workflow and paste the browser code.
- B. Use a service principal: set `DATABRICKS_HOST`, `DATABRICKS_CLIENT_ID` and `DATABRICKS_CLIENT_SECRET` from repository secrets, or use workload identity federation, then run `databricks bundle validate -t prod` and `databricks bundle deploy -t prod`.
- C. Commit a `.databrickscfg` with a developer's personal access token to the repository.
- D. Put the client secret in `databricks.yml` under `workspace.client_secret`.

<details><summary>Réponse</summary>

**B.** OAuth M2M avec un SP, dont les identifiants viennent du coffre de la CI. Databricks recommande même la fédération OIDC pour ne stocker aucun secret.
- A : U2M est interactif, impossible dans un runner.
- C : un secret dans Git, lié à un humain, est une double faute.
- D : jamais de secret dans le YAML.
</details>

**Q9.** *(Obj. 4 — CLI)* A pipeline runs:
```bash
databricks bundle validate -t test
databricks bundle run -t test nightly_job
```
The run fails with an error saying that the job cannot be found, although `nightly_job` is defined in `resources/jobs.yml`. What is missing?
- A. `databricks bundle deploy -t test` between validate and run.
- B. `databricks bundle init` before validate.
- C. `databricks bundle summary` before run.
- D. `--full-refresh-all` on the run command.

<details><summary>Réponse</summary>

**A.** `validate` ne crée rien. `run` lance une ressource **déjà déployée**. Il faut donc `deploy` entre les deux (V-D-R).
- B : `init` crée un nouveau projet, ce qui ne sert à rien ici.
- C : `summary` affiche l'état sans rien déployer.
- D : ce flag concerne le rafraîchissement complet des pipelines, et le job doit d'abord exister.
</details>

**Q10.** *(Obj. 3/4 — mode production)* With this target, an engineer runs `databricks bundle deploy -t prod` from branch `feature/x`:
```yaml
prod:
  mode: production
  git:
    branch: main
  run_as:
    service_principal_name: "6a1b-..."
```
What happens?
- A. Deployment succeeds; `git.branch` is informational only.
- B. Deployment fails because the current branch does not match the target's `git.branch`, unless `--force` is used.
- C. The CLI automatically checks out `main` and deploys it.
- D. Deployment succeeds but resources are prefixed `[dev]`.

<details><summary>Réponse</summary>

**B.** En `mode: production`, le CLI vérifie que la branche Git courante correspond au `git.branch` du target. `--force` permet de passer outre, mais c'est déconseillé.
- A : c'est justement un contrôle du mode production.
- C : le CLI ne fait jamais de checkout.
- D : le préfixe `[dev …]` n'existe qu'en `mode: development`.
</details>

## Auto-test
1. Le mot de passe d'une base doit être fourni à un bundle pendant un déploiement automatisé. Comment faire ?
<details><summary>Réponse</summary>

Déclarer une variable dans `variables:` (par exemple `db_password`), puis la fournir en CI avec la variable d'environnement `BUNDLE_VAR_db_password`, tirée du coffre de secrets de la CI. En production réelle, le code peut aussi lire le secret au run via `dbutils.secrets.get` sur un secret scope.
</details>

2. `default` vaut `dev_catalog`, le target prod définit `prod_catalog`, et la CI exporte `BUNDLE_VAR_catalog=hotfix_catalog`. Quelle valeur est utilisée en prod ?
<details><summary>Réponse</summary>

`hotfix_catalog` : la variable d'environnement passe avant la valeur du target. Seul `--var` serait prioritaire sur elle.
</details>

3. Quelles commandes, dans quel ordre, pour déployer et tester en `test` ?
<details><summary>Réponse</summary>

`databricks bundle validate -t test`, puis `databricks bundle deploy -t test`, puis `databricks bundle run -t test <clé_ressource>`.
</details>

4. Que change `mode: development` ?
<details><summary>Réponse</summary>

- Ressources préfixées `[dev <short_name>]` et taguées `dev`.
- Schedules et triggers en pause.
- Runs concurrents autorisés.
- Pipelines en `development: true`.
- Override de cluster (`--cluster-id`) permis.
- Deployment lock désactivé.
- Chaque utilisateur déploie dans son propre `root_path`.
</details>

5. Un développeur a fini sa feature dans un Git folder. Quelles sont les étapes jusqu'au merge ?
<details><summary>Réponse</summary>

Sur sa branche (créée avec **Create Branch** depuis `main`) : **Commit & Push** depuis la boîte de dialogue Git avec un message, puis création de la pull request chez le provider Git, revue et merge. La CI valide et déploie ensuite le bundle.
</details>

## Sources
- https://docs.databricks.com/aws/en/repos/git-operations-with-repos — opérations Git folders, conflits, rebase/reset, PR chez le provider
- https://docs.databricks.com/aws/en/repos/repos-setup — Git credentials, providers, credentials multiples
- https://docs.databricks.com/aws/en/repos/ci-cd — Git folders de prod, SP, recommandation bundles
- https://docs.databricks.com/aws/en/dev-tools/bundles/settings — mappings top-level, mappings d'un target, default target, types de ressources
- https://docs.databricks.com/aws/en/dev-tools/bundles/reference — root_path par défaut, presets, permissions, run_as, sensitive
- https://docs.databricks.com/aws/en/dev-tools/bundles/variables — variables, lookup, complex, priorité, substitutions
- https://docs.databricks.com/aws/en/dev-tools/bundles/deployment-modes — mode development / production, presets
- https://docs.databricks.com/aws/en/dev-tools/bundles/templates — templates `bundle init`
- https://docs.databricks.com/aws/en/dev-tools/bundles/workspace — bundles dans le workspace (Deploy depuis l'UI)
- https://docs.databricks.com/aws/en/dev-tools/cli/bundle-commands — sous-commandes et flags `databricks bundle`
- https://docs.databricks.com/aws/en/dev-tools/cli/install — installation du CLI
- https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m — OAuth M2M, variables `DATABRICKS_*`, `auth login`
- https://docs.databricks.com/aws/en/dev-tools/ci-cd/github — GitHub Actions, `databricks/setup-cli`, workload identity federation
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations — limites Free Edition
- https://github.com/databricks/cli/blob/main/bundle/config/root.go et https://github.com/databricks/cli/blob/main/bundle/config/mutator/set_variables.go — complex variables refusées via `--var` / `BUNDLE_VAR_`
- https://docs.databricks.com/aws/en/dev-tools/bundles/run-as — `group_name` seulement dans le `run_as` d'une ressource job ou pipeline
