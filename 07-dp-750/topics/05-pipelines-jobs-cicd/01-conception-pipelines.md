# Concevoir un pipeline : ordre des opérations, notebook ou SDP, precedence constraints — DP-750
> Fiche détaillée du sujet « Conception » de [05 — Pipelines, Lakeflow Jobs et cycle de vie](../05-pipelines-jobs-cicd.md). Objectif(s) officiel(s) : **Design order of operations for a data pipeline**, **Choose between notebook and Lakeflow Spark Declarative Pipelines**, **Design task logic for Lakeflow Jobs**, **Create a data pipeline by using a notebook, including precedence constraints**, **Create a data pipeline by using Lakeflow Spark Declarative Pipelines**.

## L'essentiel en 5 lignes
- Un pipeline suit l'ordre du médaillon : ingérer (bronze), nettoyer et valider (silver), transformer et charger (gold), servir, surveiller.
- « Precedence constraints » est un mot SSIS / ADF : dans Lakeflow Jobs, ce sont les **dépendances** (`depends_on`) et leur condition **Run if**.
- Notebook = contrôle procédural (logique complexe, API, prototypage). SDP = déclaratif : ordre, incrémental, retries, expectations et lignage gérés.
- Orchestrer des notebooks : **Lakeflow Jobs** recommandé ; `dbutils.notebook.run()` seulement pour le metadata-driven ; `%run` pour inclure du code.
- ADF orchestre Databricks avec l'activité **Job** (serverless, `jobId`) ; ses chemins Upon Success / Failure / Completion / Skip sont ses precedence constraints.

## Ordre des opérations d'un pipeline
Le module Microsoft Learn du programme décrit six étapes, alignées sur l'architecture médaillon.

| Étape | Couche | Ce qu'on y fait | Erreur de conception typique |
|---|---|---|---|
| Ingest | Bronze | Capturer la source **telle quelle**, en incrémental (nouveaux fichiers, CDC) | Transformer dès l'ingestion : on perd la possibilité de rejouer |
| Clean and validate | Silver | Types, schéma, nulls, doublons, règles de qualité | Valider en gold : les erreurs se sont déjà propagées |
| Transform | Silver vers gold | Jointures, agrégats, dénormalisation, logique métier testable | Logique métier dans 10 notebooks copiés-collés |
| Load | Gold | Choisir full refresh, append ou `MERGE` ; layout ; évolution du schéma | `overwrite` d'une table que d'autres lisent pendant le run |
| Serve | Gold, vues | Vues, warehouses, droits UC | Donner `SELECT` sur bronze aux analystes |
| Monitor | Toutes | Durées, volumes, qualité, coût | Découvrir un échec par un utilisateur métier |

Règles de conception qui reviennent dans les scénarios :
- **Garder le brut** : le bronze permet de retraiter si la logique change ; c'est aussi la trace d'audit.
- **Valider tôt** : un contrôle en silver coûte moins cher qu'une correction en gold.
- **Idempotence** : chaque étape doit pouvoir être relancée (repair, retry) sans doublon : `MERGE` sur une clé, `COPY INTO`, Auto Loader avec checkpoint, `INSERT OVERWRITE` d'une partition.
- **Paralléliser ce qui est indépendant** : trois sources sans lien = trois tâches sans dépendance entre elles.

## Notebook ou Lakeflow Spark Declarative Pipelines

| Critère | Notebook (procédural) | Lakeflow Spark Declarative Pipelines |
|---|---|---|
| Ce que tu écris | **Comment** : lecture, jointure, écriture, dans l'ordre | **Quoi** : streaming tables, materialized views, flows |
| Ordre d'exécution | Toi (cellules, tâches de job) | Calculé à partir des dépendances entre datasets |
| Incrémental | Checkpoints, `MERGE`, watermark à gérer | ST : chaque ligne une fois ; MV : refresh incrémental quand c'est possible |
| Erreurs | `try/except`, retries à coder | Retries intégrés : tâche Spark, puis flow, puis pipeline |
| Qualité | Code de validation à écrire | **Expectations** (warn, drop, fail) |
| Lignage et monitoring | Lignage UC des tables ; pas de graphe des étapes | Graphe du pipeline, event log, lignage automatique |
| Cas d'usage | Logique complexe, appels d'API en boucle, bibliothèques spécifiques, tuning fin, prototypage | ETL de production répétable, SCD via AUTO CDC, équipe à l'aise en SQL |
| Sorties | Tout ce que Spark sait écrire | Tables UC et **sinks** (Kafka, Event Hubs, Delta, sources Python personnalisées) |

- Les deux se combinent : un job peut enchaîner une tâche notebook (appel d'API, préparation) puis une tâche **Pipeline**.
- Microsoft conseille de **refactoriser en SDP** un prototype notebook une fois la logique stabilisée.
- Détail du choix SDP ou Structured Streaming « pur » : [DE Pro — Choix moteur](../../../02-databricks-de-professional/topics/01-code-python-sql/05-choix-moteur.md).

## Precedence constraints : le vocabulaire SSIS et ADF traduit en Lakeflow Jobs
Le programme dit « Create a data pipeline by using a notebook, including precedence constraints ». Le module Microsoft Learn correspondant parle de **task dependencies** : une tâche attend que ses parents soient terminés, et sa condition **Run if** décide si elle s'exécute.

### Trois outils, une même idée

| Besoin | SSIS (precedence constraint) | ADF (dependency condition) | Lakeflow Jobs (Run if) |
|---|---|---|---|
| Continuer si le parent réussit | Success | **Upon Success** (défaut) | **All succeeded** (défaut) |
| Lancer une tâche de secours si le parent échoue | Failure | **Upon Failure** | **At least one failed** (ou **All failed**) |
| Lancer quoi qu'il arrive (nettoyage, log) | Completion | **Upon Completion** | **All done** |
| Lancer si le parent n'a pas tourné | — | **Upon Skip** | Pas d'équivalent direct |
| Plusieurs parents, il en faut un seul réussi | Contraintes en OR logique | Upon Completion + activité **If Condition** avec `@or(...)` | **At least one succeeded** |
| Aucun parent en échec, même si certains n'ont pas tourné | — | — | **None failed** |
| Brancher sur une **valeur** (pas un statut) | Expression sur la contrainte | If Condition | Tâche **If/else** |

- Dans ADF, plusieurs dépendances entrantes sur une activité = **ET** logique ; le OU passe par *Upon Completion* + *If Condition* et `@activity('X').Status`.
- Dans ADF, *Upon Completion* ne peut pas coexister avec *Upon Success* ou *Upon Failure* sur la même activité.
- Dans Lakeflow Jobs, les six conditions Run if couvrent directement le ET et le OU, sans expression.
- Règles d'évaluation (Excluded compte comme un succès, feuilles qui fixent le statut du run, *Succeeded with failures*) : [DE Associate — DAG et dépendances](../../../01-databricks-de-associate/topics/04-lakeflow-jobs/03-dag-et-dependances.md).

### Pipeline de notebooks avec dépendances (YAML de bundle ou JSON Jobs API)
```yaml
resources:
  jobs:
    sales_daily:
      name: sales_daily
      parameters:
        - name: process_date
          default: "{{job.trigger.time.iso_date}}"
      tasks:
        - task_key: bronze_ingest_orders
          notebook_task:
            notebook_path: ../src/bronze_ingest_orders.py
        - task_key: silver_transform_customers
          depends_on: [{ task_key: bronze_ingest_orders }]
          notebook_task: { notebook_path: ../src/silver_customers.py }
        - task_key: silver_transform_orders
          depends_on: [{ task_key: bronze_ingest_orders }]
          notebook_task: { notebook_path: ../src/silver_orders.py }
        - task_key: gold_report
          depends_on:
            - task_key: silver_transform_customers
            - task_key: silver_transform_orders
          notebook_task: { notebook_path: ../src/gold_report.py }
        - task_key: notify_failure
          depends_on:
            - task_key: gold_report
          run_if: AT_LEAST_ONE_FAILED
          notebook_task: { notebook_path: ../src/notify.py }
```
- `silver_transform_customers` et `silver_transform_orders` tournent **en parallèle** après l'ingestion ; `gold_report` attend les deux.
- Dans l'UI, ajouter une tâche **pendant qu'une autre est sélectionnée** crée automatiquement la dépendance vers celle-ci.
- Valeurs de `run_if` dans l'API : `ALL_SUCCESS`, `AT_LEAST_ONE_SUCCESS`, `NONE_FAILED`, `ALL_DONE`, `AT_LEAST_ONE_FAILED`, `ALL_FAILED`.
- Bonnes pratiques Microsoft : noms de tâches explicites (`bronze_ingest_orders`), dossiers qui reflètent les couches, **pas de dépendance sans vraie relation de données** (sinon on perd du parallélisme).
- Sortie des cellules d'un notebook : 20 Mo au total, 8 Mo par cellule selon le module Microsoft Learn. Un gros résultat s'écrit dans une table, pas dans la sortie.

### Paramètres et valeurs entre tâches
- **Job parameters** (`{{job.parameters.x}}`) : poussés à toutes les tâches ; lus dans le notebook par `dbutils.widgets.get("x")`.
- **Références dynamiques** utiles au scénario « date de traitement » : `{{job.trigger.time.iso_date}}` (date du déclenchement) ; pour un backfill, `{{backfill.iso_datetime}}` est cité par le module Microsoft Learn.
- **Task values** (`dbutils.jobs.taskValues.set/get`) : passer une petite valeur (compteur, liste) à une tâche suivante, par exemple pour un **If/else** (`{{tasks.quality_check.values.invalid_count}} > 100`) ou un **For each**. Détail : [DE Associate — Contrôle de flux](../../../01-databricks-de-associate/topics/04-lakeflow-jobs/04-controle-de-flux.md).
- **Désactiver** une tâche (au lieu de la supprimer) : elle est sautée au run mais garde configuration, dépendances et historique.

## Orchestrer des notebooks : Jobs, `dbutils.notebook.run()` ou `%run`

| Méthode | Usage | À retenir |
|---|---|---|
| **Lakeflow Jobs** | Orchestration (recommandée) | Dépendances, planning, triggers, retries, repair, notifications |
| `dbutils.notebook.run(path, timeout_seconds, arguments)` | Orchestration quand un job ne suffit pas, ex. **ETL piloté par métadonnées** | Lance un **job éphémère** par appel ; renvoie la chaîne passée à `exit` ; erreur = `WorkflowException` ; `timeout_seconds = 0` = pas de timeout ; arguments ASCII seulement ; 30 jours maximum |
| **Workspace files** (`import`) | Modularisation (recommandée) | Code Python réutilisable, testable par pytest, versionné |
| `%run ./notebook` | Modularisation si pas de workspace files | Exécute le notebook **en ligne** (même session), seul dans sa cellule, **ne renvoie pas de valeur** |

```python
# Notebook "orchestrateur" piloté par une table de métadonnées
import json
sources = [r.asDict() for r in spark.table("ops.meta.sources").where("enabled").collect()]
for s in sources:
    result = dbutils.notebook.run("./ingest_one_source", 3600,
                                  {"source": s["name"], "path": s["path"]})
    print(s["name"], json.loads(result)["status"])
```
- Paramètres et valeurs de retour sont des **chaînes** : pour plusieurs valeurs, `json.dumps` dans l'appelé et `json.loads` dans l'appelant.
- Parallélisme : threads ou futures Python autour de `dbutils.notebook.run()` ; mais dans un job, préférer une tâche **For each** (concurrence réglable, repair, visibilité dans l'UI).

## Créer un pipeline avec Lakeflow Spark Declarative Pipelines
1. **Jobs & Pipelines** → **Create** → **ETL pipeline** : choisir le **catalogue** et le **schéma** par défaut (publication UC), compute **serverless** par défaut.
2. Le **Lakeflow Pipelines Editor** crée une arborescence (transformations, explorations, utilitaires). On y écrit des fichiers `.sql` ou `.py`.
3. **Dry run** pour valider sans écrire de données ; exécution d'un fichier ou d'une table seule pendant le développement.
4. Mettre le pipeline en production dans un job (tâche **Pipeline**) ou un bundle.

```sql
CREATE OR REFRESH STREAMING TABLE orders_bronze
AS SELECT * FROM STREAM read_files('/Volumes/raw/sales/orders', format => 'json');

CREATE OR REFRESH MATERIALIZED VIEW orders_by_region (
  CONSTRAINT positive_amount EXPECT (amount > 0) ON VIOLATION DROP ROW
) AS SELECT region, SUM(amount) AS total
     FROM orders_silver GROUP BY region;
```
```python
from pyspark import pipelines as dp

@dp.table
def customers_bronze():
    return (spark.readStream.format("cloudFiles")
            .option("cloudFiles.format", "json")
            .load("/Volumes/raw/sales/customers"))
```
- Streaming table pour une source **append-only** et la faible latence ; materialized view pour les agrégats, jointures, sources avec updates et deletes.
- Le code SDP ne s'exécute **pas** dans un notebook classique : `pyspark.pipelines` n'existe que dans le runtime des pipelines.
- Syntaxe complète (AUTO CDC, `append_flow`, Auto Loader) : [DE Pro — Pipelines](../../../02-databricks-de-professional/topics/01-code-python-sql/04-pipelines.md).

## Azure Data Factory comme orchestrateur de Databricks
Scénario d'entreprise fréquent : ADF orchestre déjà des copies (SQL, SAP, fichiers) et doit lancer un traitement Databricks.

| Activité ADF | Ce qu'elle lance | Compute |
|---|---|---|
| **Job** (type `DatabricksJob`) | Un **Lakeflow Job existant** par son `jobId`, avec `jobParameters` | **Serverless** automatiquement |
| **Notebook** | Un notebook, avec `baseParameters` | Défini dans le linked service : cluster interactif existant, **nouveau job cluster** ou pool |
| **Jar**, **Python** | Un JAR, un script Python | Idem Notebook |

```json
{ "name": "RunSalesDaily", "type": "DatabricksJob",
  "linkedServiceName": { "referenceName": "AzureDatabricks_LS", "type": "LinkedServiceReference" },
  "typeProperties": { "jobID": "012345678910112",
                      "jobParameters": { "process_date": "@pipeline().parameters.runDate" } } }
```
- Linked service Azure Databricks : authentification par **access token** ou par **managed identity** (system-assigned) de la fabrique, sans token à stocker. La managed identity doit avoir des droits sur le workspace (rôle Azure ou droits Databricks : à vérifier selon le scénario).
- Pour l'activité Notebook, la doc ADF conseille un **nouveau cluster** par run plutôt qu'un cluster interactif partagé, pour la fiabilité.
- Choix d'outil : ADF quand l'orchestration est **transverse** (services Azure hors Databricks, sources on-premises via self-hosted IR) ; Lakeflow Jobs quand tout se passe dans Databricks. On évite de dupliquer le DAG : ADF lance **un** job Databricks, qui porte lui-même ses dépendances.

## Tableaux de comparaison / de décision

| L'énoncé dit… | Réponse |
|---|---|
| « Ingestion, transformation, publication ; la transformation ne doit pas démarrer avant la fin de l'ingestion » | Tâches de job avec `depends_on` (precedence constraint) |
| « Une tâche de nettoyage doit tourner même si une étape échoue » | Run if = **All done** |
| « Envoyer une alerte seulement si une étape a échoué » | Run if = **At least one failed** (ou une notification de job) |
| « Continuer dès qu'une des deux sources alternatives a réussi » | Run if = **At least one succeeded** |
| « Choisir le traitement selon le nombre de lignes invalides » | Task value + tâche **If/else** |
| « Même logique pour 40 pays » | Tâche **For each** sur une liste |
| « Liste de sources lue dans une table de configuration, nombre variable » | For each, ou `dbutils.notebook.run()` en boucle (metadata-driven) |
| « ETL standard, qualité déclarative, lignage automatique, équipe SQL » | Lakeflow Spark Declarative Pipelines |
| « Appels d'API paginés avec retry personnalisé, bibliothèque spécifique » | Notebook (tâche de job) |
| « ADF orchestre déjà tout ; lancer un job serverless Databricks existant » | Activité ADF **Job** |

## Pièges d'examen
- Croire que « precedence constraints » désigne une fonction Databricks : c'est le vocabulaire SSIS / ADF pour les **dépendances** et leurs conditions.
- Utiliser `%run` pour récupérer une valeur de retour : seul `dbutils.notebook.run()` renvoie la chaîne passée à `exit`.
- Choisir `dbutils.notebook.run()` pour une orchestration planifiée simple : Databricks recommande **Lakeflow Jobs** (repair, triggers, UI).
- Ajouter des dépendances « par prudence » : on sérialise des tâches indépendantes et le run s'allonge.
- Exécuter du code `@dp.table` ou `CREATE STREAMING TABLE` dans un notebook interactif pour le tester : il faut un pipeline (dry run, run d'une table).
- Prendre une materialized view pour une ingestion append-only à faible latence : c'est une **streaming table**.
- Confondre Run if (réagit à un **statut**) et If/else (réagit à une **valeur**).
- Recréer dans ADF le DAG interne d'un traitement Databricks : ADF lance le job, le job porte le DAG.
- Penser que l'activité ADF Job demande de choisir un cluster : elle tourne en **serverless**.

## Questions flash
1. Quelles sont les six étapes d'un pipeline selon le module Microsoft Learn ?
<details><summary>Réponse</summary>

Ingest (bronze), clean and validate (silver), transform, load (gold), serve, monitor.
</details>

2. Quel est l'équivalent Lakeflow Jobs d'une precedence constraint « Completion » de SSIS ?
<details><summary>Réponse</summary>

Une dépendance avec Run if = **All done** : la tâche tourne quand tous les parents sont terminés, quel que soit leur statut.
</details>

3. Quelles sont les quatre dependency conditions d'ADF ?
<details><summary>Réponse</summary>

Upon Success (défaut), Upon Failure, Upon Completion, Upon Skip.
</details>

4. Comment exprimer « au moins une des deux sources a réussi » dans ADF, puis dans Lakeflow Jobs ?
<details><summary>Réponse</summary>

ADF : chemins Upon Completion vers une activité If Condition avec `@or(equals(activity('A').Status,'Succeeded'), ...)`. Lakeflow Jobs : Run if = **At least one succeeded**.
</details>

5. Quand utiliser `dbutils.notebook.run()` plutôt qu'un job ?
<details><summary>Réponse</summary>

Quand un job ne couvre pas le besoin, par exemple un ETL piloté par métadonnées qui choisit dynamiquement les notebooks à lancer.
</details>

6. Que renvoie `dbutils.notebook.run()` et que lève-t-il en cas d'erreur ?
<details><summary>Réponse</summary>

La chaîne passée à `dbutils.notebook.exit()` dans le notebook appelé ; une `WorkflowException` en cas d'erreur ou de timeout.
</details>

7. Que signifie `timeout_seconds = 0` dans `dbutils.notebook.run()` ?
<details><summary>Réponse</summary>

Pas de timeout.
</details>

8. Pourquoi ne peut-on pas tester un fichier SDP en l'exécutant dans un notebook ?
<details><summary>Réponse</summary>

Le module `pyspark.pipelines` et le DDL des streaming tables ne sont disponibles que dans le runtime du pipeline : on valide par dry run puis on lance le pipeline.
</details>

9. Quel compute utilise l'activité ADF « Job » pour Azure Databricks ?
<details><summary>Réponse</summary>

Du serverless, automatiquement ; on choisit l'option Serverless dans le linked service.
</details>

10. Quelle référence dynamique donne la date du déclenchement d'un job planifié ?
<details><summary>Réponse</summary>

`{{job.trigger.time.iso_date}}`.
</details>

## Points non confirmés
- Droits exacts à donner à la managed identity d'ADF sur le workspace Azure Databricks (rôle Azure ou droits Databricks) : à vérifier dans la doc ADF du linked service.
- Référence `{{backfill.iso_datetime}}` : citée par le module Microsoft Learn, non retrouvée dans la page de référence des valeurs dynamiques (à vérifier).
- Limites de sortie des notebooks (20 Mo au total, 8 Mo par cellule) : chiffres du module Microsoft Learn, non recoupés dans la doc produit (à vérifier).

## Sources
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-pipelines/2-design-order-operations-pipeline — six étapes, médaillon
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-pipelines/3-choose-notebook-lakeflow-pipelines — critères notebook vs SDP, sinks Event Hubs et Kafka
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-pipelines/4-design-task-logic-lakeflow-job — six conditions de dépendance, If/else, For each, paramètres, compute par type de tâche
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-pipelines/6-create-pipeline-notebook-precedence — dépendances entre notebooks, bonnes pratiques, limites de sortie
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-pipelines/7-create-pipeline-lakeflow-declarative — ST, MV, expectations, Lakeflow Pipelines Editor, dry run
- https://learn.microsoft.com/en-us/azure/databricks/notebooks/notebook-workflows — Jobs vs `dbutils.notebook.run()` vs `%run`, signature, `WorkflowException`, 30 jours, ASCII
- https://learn.microsoft.com/en-us/azure/databricks/jobs/configure-task — types de tâches, désactivation d'une tâche
- https://learn.microsoft.com/en-us/azure/data-factory/tutorial-pipeline-failure-error-handling — dependency conditions ADF, ET / OU, Try-Catch
- https://learn.microsoft.com/en-us/azure/data-factory/transform-data-databricks-job — activité ADF Job, serverless, `jobId`, `jobParameters`
- https://learn.microsoft.com/en-us/azure/data-factory/compute-linked-services — linked service Azure Databricks : access token, MSI, job cluster ou cluster existant
