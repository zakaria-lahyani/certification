# Les tâches — Databricks DE Associate
> Fiche détaillée du sujet « Tâches » de la mind map de [04 — Lakeflow Jobs](../04-lakeflow-jobs.md). Section(s) du guide officiel : **Section 4 — Working with Lakeflow Jobs** (types de tâches : notebook, SQL, dashboard, pipeline ; dépendances dans le DAG).

## L'essentiel en 5 lignes
- Une **tâche** = une unité de travail du DAG : un **type** (quoi exécuter), un **compute** (où), des paramètres et des dépendances.
- Types d'examen : **Notebook**, **Python script** et **wheel**, **SQL**, **Dashboard**, **Pipeline**, **Run Job**, **dbt**, **JAR**, plus **If/else** et **For each**.
- SQL, Dashboard et dbt exigent un **warehouse serverless ou pro** ; la tâche **Pipeline** garde le compute du pipeline.
- **Job parameters** : poussés aux tâches clé-valeur, prioritaires sur un task parameter de même clé ; tâches à liste JSON : `{{job.parameters.<nom>}}`.
- **Références dynamiques** `{{…}}` : résolues en chaînes, heures en UTC, utilisables dans la configuration du job, jamais directement dans le code.

## Anatomie d'une tâche

| Élément | Champ API / bundle | À retenir |
|---|---|---|
| Nom | `task_key` | Unique dans le job, 1 à 100 caractères, lettres, chiffres, `_` et `-` |
| Type | `notebook_task`, `sql_task`… | Un seul type par tâche |
| Compute | `environment_key` (serverless), `job_cluster_key`, `new_cluster`, `existing_cluster_id`, `warehouse_id` | Voir [02 — Compute](02-compute-des-jobs.md) |
| Dépendances | `depends_on`, `run_if` | Voir [03 — DAG](03-dag-et-dependances.md) |
| Robustesse | `max_retries`, `min_retry_interval_millis`, `retry_on_timeout`, `timeout_seconds`, `health` | Voir [04 — Contrôle de flux](04-controle-de-flux.md) |
| Notifications | `email_notifications`, `webhook_notifications`, `notification_settings` | Niveau tâche ou job |
| Désactivation | `disabled: true` | Tâche sautée, config et historique gardés |
| Description | `description` | 1 000 caractères max |

- Un job accepte jusqu'à **1 000 tâches** dans les endpoints d'écriture de l'API (les lectures paginent par 100).
- UI : **Jobs & Pipelines → job → onglet Tasks → Add task** ; choisir le *Type*, puis **Save task**. Une tâche peut être **clonée** (avec ses dépendances amont), **désactivée** ou **supprimée** (supprimer efface l'historique, désactiver le garde).
- Renommage : *Databricks Workflows* → **Lakeflow Jobs** ; le menu latéral s'appelle **Jobs & Pipelines**.

## Panorama des types de tâches

| Type (UI) | Champ | Compute recommandé | Compute supporté |
|---|---|---|---|
| **Notebook** | `notebook_task` | Serverless jobs | Serverless, jobs compute, all-purpose ; **SQL warehouse** si notebook 100 % SQL |
| **Python script** | `spark_python_task` | Serverless jobs | Serverless, jobs compute, all-purpose |
| **Python wheel** | `python_wheel_task` | Serverless jobs | Serverless, jobs compute, all-purpose |
| **JAR** | `spark_jar_task` | Serverless jobs | Serverless, jobs compute, all-purpose |
| **Spark Submit** (legacy) | `spark_submit_task` | Jobs compute | **Jobs compute classique uniquement** |
| **SQL** | `sql_task` | Serverless SQL warehouse | Warehouse serverless ou pro |
| **SQL Alert** (Public Preview) | `alert_task` | Warehouse | Serverless ou pro |
| **Dashboard** | `dashboard_task` | Warehouse | Serverless ou pro |
| **Pipeline** | `pipeline_task` | Pipeline serverless | Compute du pipeline (serverless ou classique) |
| **dbt** | `dbt_task` | Serverless (dbt CLI) + warehouse | dbt CLI sur serverless / jobs compute / all-purpose ; SQL sur warehouse serverless ou pro |
| **Run Job** | `run_job_task` | — | Le job appelé utilise ses propres computes |
| **If/else condition** | `condition_task` | Aucun | Aucun |
| **For each** | `for_each_task` | Celui de la tâche imbriquée | — |

> Hors périmètre Associate mais présents dans l'UI : Power BI, Clean Room notebook, Genie Code, AI Function (Beta), Lakeflow Integrations (Beta), Visual data prep (fichier Lakeflow Designer `*.designer.ipynb`).

## Tâche Notebook
- **Source** : *Workspace* (notebook du workspace, y compris dans un **Git folder**) ou *Git provider* (`source: GIT`, dépôt distant déclaré dans `git_source` au niveau job).
- Avec *Git provider* : **un seul dépôt distant** pour toutes les tâches du job ; chemin **relatif**, sans `/` ni `./` au début (ex. `etl/bronze/ingest.py`). Les notebooks récupérés depuis Git sont **éphémères** : pour MLflow, appeler `mlflow.set_experiment("/chemin/experience")`.
- **Paramètres** : paires clé-valeur (`base_parameters`) lues avec `dbutils.widgets.get("clé")`. Les job parameters sont poussés automatiquement.
- **Compute** : serverless (librairies via le panneau *Environment* ou `%pip install`), cluster (librairies via *Dependent libraries*), ou SQL warehouse si le notebook est entièrement SQL et que SQL est sa langue par défaut.
- **Limites de sortie** : **30 MB** pour l'ensemble des cellules, **8 MB** par cellule ; au-delà le run est annulé et marqué **échoué**.
- `dbutils.notebook.exit("valeur")` termine le notebook en renvoyant une chaîne visible dans la sortie du run ; pour passer une valeur à une **autre tâche**, utiliser les **task values** (fiche 04).

```yaml
- task_key: ingest
  notebook_task:
    notebook_path: ../src/ingest.ipynb     # chemin relatif au YAML du bundle
    base_parameters:
      source_dir: /Volumes/main/raw/landing/
      run_date: "{{job.start_time.iso_date}}"
```

## Lire les paramètres avec les widgets
```python
dbutils.widgets.text("source_dir", "/Volumes/main/raw/landing/")   # valeur par défaut en interactif
dbutils.widgets.dropdown("env", "dev", ["dev", "test", "prod"])
src = dbutils.widgets.get("source_dir")      # toujours une chaîne
n = int(dbutils.widgets.get("batch_size"))   # convertir soi-même
```
- Types : `text`, `dropdown`, `combobox`, `multiselect` ; `get`, `remove`, `removeAll`.
- En job, la valeur du paramètre de tâche (ou du job parameter de même clé) **remplace** la valeur par défaut du widget.
- En job, `dbutils.widgets.get("clé")` lit le paramètre même si le notebook ne déclare pas le widget ; hors job, sans widget déclaré, le même code échoue. Déclarer le widget avec une valeur par défaut permet donc de tester en interactif, mais la doc prévient qu'un défaut peut **masquer** un paramètre mal configuré.
- En SQL, un widget se lit avec un **marqueur de paramètre nommé** : `SELECT * FROM t WHERE pays = :pays` (Databricks Runtime **15.2+** ; les runtimes 15.1 et antérieurs utilisent l'ancienne syntaxe des widgets).

## Tâche Python script
- **Sources** : *Workspace* (recommandé : fichiers workspace, y compris Git folder), *DBFS/S3* (URI de **volume UC** ou de stockage cloud, ex. `s3://bucket/script.py` ; éviter la racine DBFS et les mounts), *Git provider* (chemin relatif).
- **Paramètres** : une **liste de chaînes** passée en arguments de ligne de commande. Les job parameters **ne sont pas poussés** (paramètres en tableau JSON) : il faut écrire `{{job.parameters.env}}` dans la liste.
- Serverless : un **environnement** est obligatoire (`environment_key`).

```yaml
- task_key: compute_kpis
  environment_key: default
  spark_python_task:
    python_file: ../src/kpis.py
    parameters: ["--env", "{{job.parameters.env}}", "--date", "{{job.trigger.time.iso_date}}"]
```
```python
# src/kpis.py
import argparse
p = argparse.ArgumentParser()
p.add_argument("--env"); p.add_argument("--date")
args = p.parse_args()          # ou sys.argv[1:]
```

## Tâche Python wheel
- Exige le **nom du package** (`name` dans `setup.py` / `pyproject.toml`) et un **entry point** (clé du dictionnaire `entry_points`).
- Paramètres : **positionnels** (`parameters`, liste) ou **nommés** (`named_parameters`, dictionnaire). Les job parameters sont poussés si la tâche est configurée en arguments nommés (*keyword arguments*).
- Serverless : la wheel se déclare dans l'**environnement** (`dependencies`, chemin `/Workspace/...` ou `/Volumes/...`) ; sur cluster, dans *Dependent libraries*.

```yaml
environments:
  - environment_key: default
    spec:
      environment_version: "4"           # figer la version pour des runs reproductibles
      dependencies:
        - ../dist/*.whl                  # wheel construite par le bundle
tasks:
  - task_key: main
    environment_key: default
    python_wheel_task:
      package_name: my_etl
      entry_point: main
      named_parameters: { env: "{{job.parameters.env}}" }
```

## Tâche JAR et Spark Submit (approfondissement)
- **JAR** (`spark_jar_task`) : `main_class_name` + `parameters` (liste) ; le JAR se déclare en librairie (cluster) ou en *JAR Dependencies* (serverless, pas d'environnement de base workspace).
- **Spark Submit** : **legacy**, jobs compute classique uniquement ; préférer JAR ou Python script.

## Tâche SQL

| Sous-type | Exécute | Détails |
|---|---|---|
| **Query** | Une requête SQL enregistrée | `query: { query_id }` |
| **File** | Un fichier `.sql` | *Workspace* (y compris Git folder) ou *Git provider* (chemin relatif, un seul dépôt par job). Plusieurs instructions séparées par `;` |
| **Alert** | Évalue une alerte SQL | Abonnés optionnels ; Databricks recommande plutôt la tâche **SQL Alert** |
| Dashboard *legacy* | Rafraîchit un ancien dashboard SQL | Encore dans l'API (`sql_task.dashboard`), absent de la page actuelle de la tâche SQL : utiliser la tâche **Dashboard** |

- Exige **Databricks SQL** et un warehouse **serverless ou pro** (pas *classic*). L'utilisateur qui configure doit avoir accès à l'asset SQL.
- **Paramètres** : paires clé-valeur optionnelles, lues dans l'asset SQL comme **paramètres nommés** (`:nom`).
- **Sortie réutilisable** en aval : `{{tasks.<t>.output.rows}}` (toutes les lignes, idéal en *inputs* de For each), `{{tasks.<t>.output.first_row}}`, `{{tasks.<t>.output.first_row.<alias>}}`. Limites : **1 000 lignes** et **48 KB** ; sortie conservée **7 jours**.
- Sortie d'une alerte : `{{tasks.<t>.output.alert_state}}` = `UNKNOWN`, `OK` ou `TRIGGERED`.

```yaml
- task_key: summary
  sql_task:
    warehouse_id: ${var.warehouse_id}
    file: { path: ../src/summary.sql, source: WORKSPACE }
    parameters: { run_date: "{{job.start_time.iso_date}}" }
```

## Tâche Dashboard (AI/BI)
- Rafraîchit un **dashboard AI/BI publié** et envoie un **e-mail** (snapshot) aux **abonnés** de la tâche (utilisateurs et notification destinations ; liste distincte des abonnements définis dans l'UI des dashboards).
- Prérequis : dashboard **publié**, au moins **CAN VIEW** pour l'utilisateur qui configure. Warehouse **optionnel** (sinon celui du dashboard), mais forcément **serverless ou pro**.
- **Pièces jointes** : PDF de **15 pages max** (dans l'ordre choisi ; sans sélection, seule la 1re page), données de **5 widgets max** (CSV, TSV ou Excel), sélection de filtres en fichier séparé (si au moins un widget).
- **Filtres** : valeurs de widgets de filtre globaux ou de page ; un filtre dont l'*URL identifier* égale la clé d'un **job parameter** reçoit automatiquement sa valeur.
- **Identité** : dashboard publié **avec** données partagées (*embed credentials*) → identifiants de l'éditeur, *Run as* non modifiable ; **sans** → rafraîchi avec l'identité *Run as* du job.

## Tâche Pipeline
- Lance une **mise à jour** d'un Lakeflow pipeline (ex-DLT / Lakeflow Declarative Pipelines) ; option **full refresh**.
- **Pas de compute à choisir** : la définition du pipeline porte le code et le compute (serverless ou classique). Les modes de performance serverless s'appliquent.
- Job **planifié ou déclenché** → une mise à jour puis arrêt. Job **continu** → le pipeline tourne en continu (le mode du job prime sur le *Pipeline mode*) ; Databricks recommande un **job continu** plutôt que le mode continu intégré, avec le pipeline laissé en *triggered*.
- **Concurrence** : un pipeline = une mise à jour à la fois ; un job contenant une tâche pipeline est plafonné à **1 run concurrent** ; dans un For each, **1 itération** à la fois.
- Pas de seuil ni de notification *streaming backlog* sur une tâche pipeline. Paramètres : références dynamiques et paires clé-valeur dans *Parameters*.

```yaml
- task_key: refresh_pipeline
  pipeline_task:
    pipeline_id: ${resources.pipelines.sales_pipeline.id}
    full_refresh: false
```

## Tâche Run Job
- Déclenche **un autre job** du workspace ; on peut lui passer des **job parameters**, qui **surchargent** ses valeurs par défaut (comme *Run now with different parameters*).
- **Pas de cycle** (A → B → A interdit, même indirectement) et **pas plus de 3 niveaux** d'imbrication de tâches Run Job.
- Le run enfant apparaît avec le type de déclencheur `run_job_task`. Les runs Run Job ont leur propre plafond de concurrence au niveau workspace (la file d'attente s'y applique).
- Usage : réutiliser un job commun (ex. un job d'ingestion partagé) ou découper un gros flux en jobs gérés par des équipes différentes.

```yaml
- task_key: call_shared_ingest
  run_job_task:
    job_id: ${resources.jobs.shared_ingest.id}
    job_parameters: { source: crm, env: "{{job.parameters.env}}" }
```

## Tâche dbt (approfondissement)
- Source : projet dbt dans un dossier du workspace ou dépôt Git (champ *Project directory* si pas à la racine).
- Commandes par défaut : `dbt deps`, `dbt seed`, `dbt run` ; chaque commande commence par `dbt`, **10 commandes max** (API).
- Deux computes : le **dbt CLI compute** (serverless recommandé, ou jobs compute mono-nœud) et un **SQL warehouse serverless ou pro** qui exécute le SQL généré. Catalogue par défaut = celui du workspace, schéma par défaut = `default`.
- Le *Run as* doit avoir **CAN USE** sur le warehouse et les droits UC des modèles ; Databricks injecte `DBT_ACCESS_TOKEN`. Variables : `--vars '{"clé": "valeur"}'`, avec références dynamiques possibles.
- Hors serverless, version par défaut `dbt-databricks>=1.0.0,<2.0.0` : épingler une version ≥ 1.6.0.

## Paramètres : job, tâche, override

| | Job parameters | Task parameters |
|---|---|---|
| Où | `parameters: [{name, default}]` au niveau job | Sur la tâche (clé-valeur ou tableau JSON selon le type) |
| Clés | Lettres, chiffres, `_`, `-`, `.` | Selon le type |
| Valeurs | Chaîne, **n'importe quel JSON** (tableaux compris) ou référence dynamique | Constante ou référence dynamique |
| Portée | Poussés à **toutes** les tâches clé-valeur ; ailleurs `{{job.parameters.<nom>}}` | La tâche seule |
| Override | *Run now with different parameters*, API `run-now` (`job_parameters`), **override par trigger**, **repair**, tâche Run Job | Uniquement en modifiant la tâche (valeur statique) |
| Conflit | **Le job parameter gagne** | |

- Une valeur par défaut **n'est pas une sécurité** : tout détenteur de **CAN MANAGE RUN** peut la surcharger sur un run manuel.
- Valeurs résolues visibles dans le détail du run (section *Parameters*).
- Config propre à un environnement (dev/prod) sur serverless : Databricks conseille les **variables d'environnement** plutôt que des paramètres.

```bash
databricks jobs run-now 123456 --json '{"job_parameters": {"env": "prod", "run_date": "2027-01-29"}}'
```

| Type de tâche | Comment le code lit la valeur | Job parameters poussés ? |
|---|---|---|
| Notebook | `dbutils.widgets.get("clé")` | Oui |
| Python script | `sys.argv` / `argparse` | **Non** → `{{job.parameters.x}}` |
| Python wheel | Arguments de l'entry point | Oui en *keyword arguments* |
| JAR | `args` du `main` | Non (liste) |
| SQL | Paramètres de l'asset SQL | Oui (clé-valeur) |
| dbt | Pas de champ Parameters : références dans les commandes (`--vars`) | Via `{{…}}` |
| If/else | Références dans `left` / `right` | Via `{{…}}` |

## Références dynamiques
Règles : `{{ }}` ; remplacées par une **chaîne** au runtime ; **pas d'expression** (sauf l'arithmétique de dates, Beta) ; identifiants alphanumériques + `_`, sinon **backticks** ; une référence mal écrite reste du **texte littéral** sans erreur (sauf espace de noms connu avec clé invalide) ; utilisables dans les champs du job, **pas** directement dans un notebook, une requête ou un JAR ; heures en **UTC**.

| Référence | Valeur |
|---|---|
| `{{job.id}}`, `{{job.name}}`, `{{job.run_id}}`, `{{job.repair_count}}` | Job et run |
| `{{job.start_time.<format>}}`, `{{job.trigger.time.<format>}}` | Début du run / heure du déclencheur (cron arrondi à la minute) |
| `{{job.parameters.<nom>}}` | Job parameter |
| `{{job.trigger.type}}` | `periodic`, `one_time`, `run_job_task`, `file_arrival`, `continuous`, `table`, `model` |
| `{{job.trigger.file_arrival.location}}` | Emplacement surveillé |
| `{{job.trigger.table_update.updated_tables}}`, `…version`, `…commit_timestamp.iso_datetime` | Table update (fiche 05) |
| `{{task.name}}`, `{{task.run_id}}`, `{{task.execution_count}}`, `{{task.notebook_path}}` | Tâche courante (le compteur inclut retries et repairs) |
| `{{tasks.<t>.run_id}}`, `{{tasks.<t>.result_state}}`, `{{tasks.<t>.error_code}}`, `{{tasks.<t>.execution_count}}` | Tâche nommée |
| `{{tasks.<t>.values.<k>}}` | Task value |
| `{{tasks.<t>.output.rows}}` / `first_row` / `alert_state` | Sorties SQL |
| `{{input}}`, `{{input.<clé>}}` | Élément courant d'un For each |
| `{{workspace.id}}`, `{{workspace.url}}` | Workspace |
| `{{backfill.*}}` | Seulement pour les runs de backfill |

- Formats de date : `iso_date`, `iso_datetime`, `iso_weekday` (1–7), `is_weekday`, `year`, `month`, `day`, `hour`, `minute`, `second`, `timestamp_ms`.
- `result_state` : `success`, `failed`, `excluded`, `canceled`, `evicted`, `timedout`, `upstream_canceled`, `upstream_evicted`, `upstream_failed`, `disabled`.
- Arithmétique de dates (**Beta**, à activer par un admin dans *Previews*) : `{{(job.start_time - 1.day).iso_date}}`.
- **Dépréciées** → remplaçantes : `{{job_id}}` → `job.id` ; `{{run_id}}` → `task.run_id` ; `{{parent_run_id}}` → `job.run_id` ; `{{task_key}}` → `task.name` ; `{{start_date}}` / `{{start_time}}` → `job.start_time.<format>` ; `{{task_retry_count}}` → `task.execution_count`.

## Tableaux de comparaison / de décision

| Besoin | Type de tâche |
|---|---|
| Code PySpark exploratoire devenu prod | Notebook |
| Code packagé, testé, versionné | Python wheel (ou script) |
| Transformation SQL simple sur warehouse | SQL (File) |
| Rafraîchir les tables d'un pipeline déclaratif | Pipeline |
| Envoyer un rapport PDF après le chargement | Dashboard |
| Réutiliser un job existant | Run Job |
| Projet dbt existant | dbt |
| Aiguiller selon une valeur | If/else (fiche 04) |
| Même logique sur une liste | For each (fiche 04) |

| Valeur à transmettre | Mécanisme |
|---|---|
| Configuration connue avant le run | Job parameter |
| Réglage propre à une tâche | Task parameter |
| Résultat calculé par une tâche amont | Task value |
| Métadonnée du run (id, date, déclencheur) | Référence dynamique |

## Pièges d'examen
- Choisir un warehouse **classic** pour une tâche SQL, Dashboard ou dbt : il faut **serverless ou pro**.
- Chercher à configurer le cluster d'une **tâche Pipeline** : c'est le pipeline qui porte son compute.
- Croire qu'un job parameter arrive tout seul dans `sys.argv` d'un Python script : il faut `{{job.parameters.x}}`.
- Croire qu'un task parameter de même clé l'emporte : c'est le **job parameter**.
- Écrire `{{job_id}}` ou `{{task_retry_count}}` : syntaxes dépréciées.
- Utiliser `{{job.run_id}}` dans le code Python : impossible, il faut le passer en paramètre.
- Croire qu'une faute dans `{{…}}` lève une erreur : la chaîne reste littérale.
- Imbriquer 4 niveaux de Run Job, ou créer A → B → A.
- Envoyer un dashboard par e-mail avec un notebook `smtplib` : la tâche **Dashboard** le fait nativement.
- Compter sur une valeur par défaut de paramètre pour protéger la prod : **CAN MANAGE RUN** peut la changer.

## Questions flash
1. Quel warehouse exige une tâche SQL ?
<details><summary>Réponse</summary>

Un SQL warehouse **serverless ou pro**.
</details>

2. Une tâche Python script reçoit-elle automatiquement les job parameters ?
<details><summary>Réponse</summary>

Non : ses paramètres sont un tableau JSON ; il faut référencer `{{job.parameters.<nom>}}` dans la liste.
</details>

3. Combien de niveaux de Run Job peut-on imbriquer ?
<details><summary>Réponse</summary>

**Trois** au maximum, et sans dépendance circulaire.
</details>

4. Job parameter `env=prod`, task parameter `env=dev` : quelle valeur lit le notebook ?
<details><summary>Réponse</summary>

`prod` : le job parameter l'emporte.
</details>

5. Combien de pages et de widgets peut joindre une tâche Dashboard ?
<details><summary>Réponse</summary>

**15 pages** (PDF) et **5 widgets** de données.
</details>

6. Quelle référence donne le nombre d'exécutions d'une tâche, retries compris ?
<details><summary>Réponse</summary>

`{{task.execution_count}}` (inclut retries et repairs ; remplace `{{task_retry_count}}`).
</details>

7. Quelles limites pour `{{tasks.<t>.output.rows}}` ?
<details><summary>Réponse</summary>

**1 000 lignes** et **48 KB** ; sortie conservée 7 jours.
</details>

8. Un job contient une tâche pipeline et `max_concurrent_runs` = 5. Combien de runs simultanés ?
<details><summary>Réponse</summary>

**Un seul** : un pipeline ne fait qu'une mise à jour à la fois.
</details>

9. Quelle est la limite de sortie d'un notebook en job ?
<details><summary>Réponse</summary>

30 MB au total, 8 MB par cellule ; au-delà le run est marqué échoué.
</details>

10. Dans quel fuseau sont `{{job.start_time.iso_date}}` et consorts ?
<details><summary>Réponse</summary>

En **UTC**.
</details>

## Sources
- https://docs.databricks.com/aws/en/jobs/configure-task
- https://docs.databricks.com/aws/en/jobs/compute
- https://docs.databricks.com/aws/en/jobs/notebook
- https://docs.databricks.com/aws/en/jobs/python-script
- https://docs.databricks.com/aws/en/jobs/python-wheel
- https://docs.databricks.com/aws/en/jobs/sql
- https://docs.databricks.com/aws/en/jobs/dashboard
- https://docs.databricks.com/aws/en/jobs/pipeline
- https://docs.databricks.com/aws/en/jobs/run-job
- https://docs.databricks.com/aws/en/jobs/dbt
- https://docs.databricks.com/aws/en/jobs/parameters
- https://docs.databricks.com/aws/en/jobs/job-parameters
- https://docs.databricks.com/aws/en/jobs/dynamic-value-references
- https://docs.databricks.com/aws/en/jobs/parameter-use — `dbutils.widgets.get` en job, paramètres nommés `:nom` en SQL
- https://docs.databricks.com/aws/en/notebooks/widgets — marqueurs `:nom` (DBR 15.2+)
- https://docs.databricks.com/api/jobs/v2/create-job — `task_key`, 1 000 tâches, `dbt_task.commands` (10), `sql_task` sous-types
