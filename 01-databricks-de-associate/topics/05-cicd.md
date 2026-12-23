# 5. Implementing CI/CD — 10 %
> Databricks DE Associate · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-05)

## Le principe
- **En une phrase :** le code vit dans Git ; un bundle YAML décrit jobs et pipelines ; le CLI redéploie le même commit vers chaque environnement.
- **L'image à retenir :** une seule recette (le bundle) cuisinée dans trois cuisines (dev, test, prod) : seuls les ingrédients locaux (variables, targets) changent, jamais la recette.
- **La question à se poser à l'examen :** « Est-ce qu'on versionne du code (Git folder), décrit et déploie des ressources (bundle), ou automatise sans humain (CLI + service principal) ? »

### Arbre de décision

| L'énoncé dit… | Réponse | Pourquoi |
|---|---|---|
| Branche, commit et revue de code depuis l'UI | Git folder : Create Branch → Commit & Push → PR chez le provider | La PR vit chez GitHub / Azure DevOps |
| Versionner et promouvoir jobs + pipelines en dev / test / prod | Bundle (`databricks.yml`) + `databricks bundle deploy -t` | Infrastructure as code, un seul codebase |
| Catalog ou schéma différent par environnement | `targets.<t>.variables` | Le target surcharge le default |
| ID de warehouse ou de cluster différent par workspace | `lookup` | Nom résolu en ID au déploiement |
| Changer une valeur ponctuellement sans toucher au YAML | `--var="x=…"` | Priorité la plus forte |
| Mot de passe fourni par la CI au déploiement | Variable + `BUNDLE_VAR_<nom>` | Valeur sortie du coffre CI, mais **résolue au déploiement** (elle peut apparaître dans la définition déployée) : pour un vrai secret, préférer un secret scope |
| Secret lu par le code pendant le run | Secret scope + `dbutils.secrets.get` | Rien en clair nulle part |
| Valeur qui change à chaque exécution | Job parameter (`bundle run --params`) | Variables figées au déploiement |
| Job de prod créé à la main, à reprendre sans doublon | `bundle generate` puis `bundle deployment bind` | Sans bind, deploy crée un doublon |
| Déploiement automatisé, sans humain | Service principal en OAuth M2M ou fédération OIDC | `auth login` est interactif |
| Lancer un job défini dans le bundle | `deploy` puis `run <clé>` | `run` ne déploie pas |
| Deploy prod refusé depuis une feature branch | `mode: production` + `git.branch` | Garde-fou, `--force` le contourne |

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

### 1. Git folders → [fiche détaillée](05-cicd/01-git-folders.md)
- Un Git folder = **clone d'un repo distant** dans le workspace, sur **une branche courante**. Repo privé ou push → **Git credential** (PAT ou OAuth) dans **Settings > Linked accounts**.
- Flux : **Create Branch** depuis `main` → modifier → **Commit & Push** (un seul bouton, message obligatoire) → **PR créée et fusionnée chez le provider** → **Pull** sur `main`.
- **Merge** est poussé ; **Rebase** et **Reset** font un **force push** (Reset = `git reset --hard` + `git push --force`). Conflit : résoudre → **Mark As Resolved** → **Continue Merge/Rebase**.
- Changer de branche supprime les assets absents de la branche cible ; au retour, ils ont **un nouvel ID**.
- **Un Git folder par utilisateur.** Git folder de prod : créé par un admin, mis à jour **seulement par la CI**, users en **Can Run**. Databricks recommande plutôt les **bundles**.
- Un Git folder avec un `databricks.yml` à la racine se déploie depuis l'UI, mais **seulement vers le workspace courant**.

### 2. Bundles → [fiche détaillée](05-cicd/02-bundles.md)
- **Infrastructure as code** : jobs, pipelines, schémas, dashboards… et leur code décrits en YAML, versionnés dans Git, déployés par le CLI. Commandes : `databricks bundle …`.
- **Un seul `databricks.yml`** à la racine (`bundle.name` obligatoire) ; les autres YAML sont chargés par **`include`**. Un chemin relatif est relatif **au fichier YAML** qui le contient.
- Mappings clés : `variables`, `workspace` (`host`, `root_path`), `resources`, `permissions` (`CAN_VIEW` / `CAN_RUN` / `CAN_MANAGE` ; le `CAN_RUN` du bundle devient `CAN_MANAGE_RUN` sur un job), `run_as` (`user_name` ou `service_principal_name`), `targets`.
- Référencer une autre ressource du bundle : `${resources.pipelines.<clé>.id}`, jamais d'ID en dur.
- Ancien vocabulaire : `environments:` → **`targets:`**, `${bundle.environment}` → **`${bundle.target}`**.

### 3. Targets et modes → [fiche détaillée](05-cicd/03-targets.md)
- Un target = un environnement ; **un seul** `default: true`, utilisé quand on oublie `-t`. Un override de target **fusionne** avec la définition top-level (par `task_key`, `job_cluster_key`, `label`).

| `mode: development` | `mode: production` |
|---|---|
| Préfixe `[dev ${workspace.current_user.short_name}]` + tag `dev` | Pas de préfixe |
| Schedules et triggers **en pause** | Schedules actifs |
| Runs concurrents permis, pipelines `development: true` | Vérifie que les pipelines ont `development: false` |
| `--cluster-id` permis, deployment lock désactivé | Override de cluster interdit, lock actif |
| Déploiement isolé dans le dossier de l'utilisateur | Branche courante = `git.branch` du target (sinon `--force`) |
| — | SP en `run_as` ; sans SP, `run_as` + `permissions` + chemins non personnels |

- `presets` (`name_prefix`, `trigger_pause_status`…) : **réglage de la ressource > presets > défauts du mode**.

### 4. Variables → [fiche détaillée](05-cicd/04-variables.md)
- Déclarées sous `variables:`, référencées par **`${var.<nom>}`** ; sans `default` = obligatoire. `type: complex` (seule valeur de `type`) pour un objet ou une liste.
- **`lookup`** : nom → ID au déploiement (warehouse, cluster, job, pipeline, policy…). Échec si le nom n'existe pas ou est ambigu.
- Résolues **au déploiement** ; pour une valeur différente à chaque run, utiliser les **job parameters**.

- **Priorité**, de la plus forte à la plus faible : `--var="x=…"` > `BUNDLE_VAR_<nom>` > `.databricks/bundle/<target>/variable-overrides.json` > `targets.<t>.variables` > `default`.
- Une variable **complex** ne passe ni par `--var` ni par `BUNDLE_VAR_` : seulement par le fichier d'overrides, le target ou le `default`.

### 5. Databricks CLI → [fiche détaillée](05-cicd/05-cli.md)
- Auth dev : `databricks auth login --host <url>` (OAuth U2M, profil dans `~/.databrickscfg`, sélection avec `-p <profil>`). Les variables `DATABRICKS_*` passent avant le profil.

| Commande `databricks bundle …` | Rôle |
|---|---|
| `validate` | Vérifie la config, ne crée rien (`-o json` = config résolue) |
| `plan` | Montre ce que ferait un deploy, sans rien changer |
| `deploy` | Crée ou met à jour fichiers et ressources du target |
| `run <clé>` | Lance une ressource **déjà déployée** (`--params`, `--only`) |
| `summary` / `open` | Montre ce qui est déployé / l'ouvre dans le navigateur |
| `destroy` | **Supprime définitivement** ressources et fichiers du target |
| `generate` + `deployment bind` | Reprend une ressource créée dans l'UI, sans doublon |

- Flags à distinguer : `--force` (contrôle de branche Git), `--force-lock` (verrou de déploiement), `--auto-approve` (pas de confirmation, indispensable en CI).

### 6. Sécurité et pipeline CI/CD → [fiche détaillée](05-cicd/06-securite-ci.md)
- CI = **service principal** en **OAuth M2M** (`DATABRICKS_HOST`, `DATABRICKS_CLIENT_ID`, `DATABRICKS_CLIENT_SECRET` lus dans le coffre de la CI), ou **fédération OIDC** (*workload identity federation*) sur GitHub Actions (`github-oidc`, aucun secret stocké).
- Secret au déploiement : variable + **`BUNDLE_VAR_<nom>`**, résolue au déploiement (la valeur peut se retrouver dans la ressource déployée) ; dès que c'est possible, préférer un secret scope. Secret à l'exécution : **secret scope** (`dbutils.secrets.get`, `{{secrets/<scope>/<key>}}`). `databricks bundle encrypt` n'existe pas.
- Pipeline type : **PR** → `validate` + `deploy -t test` + `run -t test` ; **merge sur `main`** → `deploy -t prod` avec le SP. Même commit, autre target.
- Variables `DATABRICKS_*` au niveau du **job** CI : `validate` a aussi besoin d'auth.

## Mind map
```mermaid
mindmap
  root((CI CD))
    Git folders
      Ex Repos clone d un repo
      Credential PAT ou OAuth
      Branche puis Commit and Push
      PR chez le provider
      Rebase Reset force push
      Prod mise à jour par la CI
    Bundles
      Ex DABs infra as code
      databricks yml unique
      include resources yml
      run as et permissions
      bundle init templates
    Targets
      default true sans option t
      Dev préfixe et pause
      Prod branche et SP
      Override fusionné par clé
      Presets ressource avant mode
    Variables
      Référence var nom
      lookup nom vers ID
      complex sans ligne de commande
      Le plus près du clavier gagne
      Figées au déploiement
    CLI
      auth login et profil
      validate deploy run
      plan summary destroy
      generate puis bind
    Sécurité
      SP en OAuth M2M
      Fédération OIDC sans secret
      BUNDLE VAR depuis la CI
      Secret scope au runtime
```

## Cheat codes
- **« V-D-R » = Validate → Deploy → Run.**
  L'ordre réel des commandes en CI, `-t <target>` à chaque fois : on vérifie, on pose, on lance (`run` ne lance que ce que `deploy` a posé).
- **« Le plus près du clavier gagne. »**
  Priorité des variables : ce qu'on tape (`--var`) > ce que la CI exporte (`BUNDLE_VAR_`) > le fichier local (`variable-overrides.json`) > le target > le `default`.
- **« Un objet ne tient pas sur une ligne. »**
  Une variable `type: complex` (objet ou liste) ne passe ni par `--var` ni par `BUNDLE_VAR_` : target, `variable-overrides.json` ou `default`.
- **« Dev bricole, Prod verrouille. »**
  Dev : préfixe `[dev short_name]`, schedules en pause, runs concurrents, `--cluster-id`, pas de lock. Prod : branche Git vérifiée, SP en `run_as` (ou `run_as` + `permissions`), pas d'override, lock.
- **« Même code, autre target. »**
  La promotion redéploie le même commit vers un autre `-t` ; on ne copie jamais de notebooks à la main.
- **« PR = Provider. »**
  Branche, commit et push dans Databricks ; la pull request se crée et se fusionne chez GitHub / Azure DevOps.
- **« Les deux R réécrivent. »**
  Rebase et Reset réécrivent l'historique, donc force push : jamais sur une branche partagée.
- **« Generate écrit, Bind relie. »**
  `generate` écrit le YAML d'un job créé dans l'UI ; `deployment bind` le relie à l'ID existant pour éviter le doublon.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 10 % | Poids du domaine CI/CD (≈ 4-5 questions) | |
| 1 | `databricks.yml` par bundle, à la racine | Une seule recette |
| 1 | Target avec `default: true` | Sinon le CLI ne saurait pas lequel prendre |
| 1 | Utilisateur par Git folder | Chacun son clone, chacun sa branche |
| 5 | Niveaux de priorité d'une variable | `--var`, ENV, fichier, target, default |
| 3 | Niveaux du mapping `permissions` top-level | `CAN_VIEW`, `CAN_RUN` (= `CAN_MANAGE_RUN` sur un job), `CAN_MANAGE` |
| 10 | Git credentials max par utilisateur (1 par défaut par provider) | |
| 1 Go | Taille max d'une branche de travail de Git folder (< 20 000 assets recommandé) | |
| 30 jours | Durée de vie d'une branche locale après suppression de la distante | |
| 1 heure | Validité d'un access token OAuth M2M (renouvelé automatiquement) | |
| 365 jours | Durée max d'un secret OAuth de SP (730 jours tolérés jusqu'au 15 mars 2027) | Une rotation par an |
| 0.218.0 | Version minimale du CLI pour les bundles | |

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
- Écrire un ID de warehouse ou de cluster en dur (ou le ranger dans un secret scope) : `lookup` résout le nom en ID au déploiement.
- Fournir un secret de déploiement autrement que par une variable + `BUNDLE_VAR_<nom>` lue dans le coffre de la CI.
- Utiliser `--force` pour débloquer un verrou de déploiement : c'est `--force-lock`.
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
| Service principal OAuth M2M, CI GitHub Actions | Non prévu : pas d'accès à la console ni aux API de compte, et les SP n'y sont pas documentés | Oui |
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

**Étape 6 — Les ressources (5 min)** : crée `resources/sales.pipeline.yml` et `resources/sales.job.yml` en recopiant l'« Exemple job + pipeline » de la fiche [Bundles](05-cicd/02-bundles.md). À remarquer :
- `path: ../src/pipeline.py` et `notebook_path: ../src/ingest.py` sont relatifs **au fichier YAML**, pas à la racine du bundle.
- La tâche `refresh_pipeline` reçoit `pipeline_id: ${resources.pipelines.sales_pipeline.id}`, résolu au déploiement.
- Les job parameters `catalog`, `schema`, `row_limit` prennent leur default dans `${var.…}`.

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
À observer dans l'UI : job **`[dev <ton_short_name>] sales-job-dev`** tagué `dev`, schedule **Paused**, pipeline en mode **Development**, fichiers sous `/Workspace/Users/<toi>/.bundle/sales_etl/dev/`, tables `workspace.sales_dev.raw_trips` (100 lignes) et `trips_by_zip`.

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
À observer : job `sales-job-prod` **sans préfixe**, schedule **actif**, pipeline non-development, 1000 lignes dans `sales_prod`, fichiers sous `/Workspace/Shared/.bundle/sales_etl/prod/`. C'est le **même code** que dans les étapes précédentes, déployé vers un autre target.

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

**Étape 14 (workspace payant) — CI** : crée un service principal, génère un **OAuth secret** (Settings > Identity and access > Service principals > Secrets), donne-lui les droits, mets `SP_CLIENT_ID` / `SP_CLIENT_SECRET` dans les secrets GitHub, ajoute le workflow de la fiche [Sécurité et pipeline CI/CD](05-cicd/06-securite-ci.md) (variante secret OAuth M2M), remplace `run_as` par `service_principal_name`, puis merge une PR et regarde le deploy partir.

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

Ressources préfixées `[dev <short_name>]` et taguées `dev` ; schedules et triggers en pause ; runs concurrents autorisés ; pipelines en `development: true` ; override de cluster (`--cluster-id`) permis ; deployment lock désactivé ; chaque utilisateur déploie dans son propre `root_path`.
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
