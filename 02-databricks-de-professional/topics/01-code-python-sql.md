# 1. Developing Code for Data Processing (Python & SQL) — 23 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md)

Section la plus lourde : ~14 questions sur 60. Priorité absolue. Fiche validée contre la doc Databricks / Spark de déc. 2026.

## Fiches détaillées par sujet
- [Bundles](01-code-python-sql/01-bundles.md) — structure de projet, `databricks.yml`, resources, artifacts / wheel, targets et presets, variables
- [Dépendances](01-code-python-sql/02-dependances.md) — où déclarer les libs, environment version, wheels en volume, sdist natives, PySpark, diagnostic des échecs
- [UDF](01-code-python-sql/03-udf.md) — natif vs SQL UDF vs Pandas UDF vs Python UDF, fonctions UC Python (`ENVIRONMENT`, batch), limites serverless
- [Pipelines](01-code-python-sql/04-pipelines.md) — API `dp`, Auto Loader et évolution de schéma, ST vs MV, refresh policy, AUTO CDC SCD 1/2, exploitation
- [Choix moteur](01-code-python-sql/05-choix-moteur.md) — Lakeflow SDP vs Structured Streaming, `transformWithState`, contraintes qui tranchent
- [Jobs](01-code-python-sql/06-jobs.md) — If/else, For each, Run if, task values, UI / CLI / API / bundle, triggers, réglages de job
- [Compute](01-code-python-sql/07-compute.md) — serverless vs classic, performance mode, high memory, auto-optimisation, usage policies
- [Tests](01-code-python-sql/08-tests.md) — `assertDataFrameEqual`, `assertSchemaEqual`, `DataFrame.transform`, pytest, Databricks Connect, intégration
- [Streaming avec état](01-code-python-sql/09-streaming-etat.md) — watermarks, output modes, `foreachBatch` idempotent, checkpoints, triggers

## Ce qu'il faut maîtriser

### 1. Structure de projet pour Declarative Automation Bundles (ex-DABs)
- Un seul `databricks.yml` à la racine (`bundle`, `include`, `variables`, `targets`), les ressources dans `resources/*.yml`, le code dans `src/`, les tests dans `tests/`, le build dans `pyproject.toml`.
- Point de départ : `databricks bundle init` → templates `default-python` (job + pipeline ETL, **requiert `uv`**), `default-minimal`, `default-sql`, `dbt-sql`, `default-scala`, `mlops-stacks`, `pydabs` (ressources définies en Python).
- Code métier = **package Python** (wheel) importable et testable hors notebook. Les notebooks restent de fines couches d'orchestration. Pas de `%run` en cascade.
- Cycle CLI : `databricks bundle validate` → `deploy -t <target>` → `run <resource_key> -t <target>` → `destroy`.
- `targets` : `mode: development` (ressources préfixées par l'utilisateur, schedules en pause) vs `mode: production`. Surcharges par cible (catalogue, compute, permissions).

```text
my_project/
├── databricks.yml          # bundle + include + targets dev/staging/prod
├── resources/
│   ├── etl.job.yml         # jobs
│   └── etl.pipeline.yml    # pipelines
├── src/my_package/         # __init__.py, transforms.py, main.py
├── tests/                  # pytest (conftest.py = fixture spark)
└── pyproject.toml          # [project.scripts] main = "my_package.main:main"
```

```yaml
# databricks.yml
bundle: { name: my_project }
include: [ resources/*.yml ]
artifacts:
  default:
    type: whl
    build: uv build --wheel        # ou poetry build / python -m build
targets:
  dev:  { mode: development, default: true }
  prod: { mode: production }
# resources/etl.job.yml — tâche wheel en serverless
resources:
  jobs:
    etl:
      name: etl
      tasks:
        - task_key: main
          python_wheel_task: { package_name: my_package, entry_point: main }
          environment_key: default        # obligatoire en serverless (script, wheel, dbt)
      environments:
        - environment_key: default
          spec:
            environment_version: "2"      # figer la version = runs reproductibles
            dependencies:
              - ../dist/*.whl
```
- Sur **classic compute**, la wheel se déclare plutôt via `libraries: [ { whl: ./dist/*.whl } ]` + `new_cluster` / `job_cluster_key`.

### 2. Dépendances et conflits (PyPI, wheels locaux, archives source)
| Contexte | Où déclarer | À retenir |
|---|---|---|
| Notebook (serverless ou classic) | `%pip install pkg==x.y` puis `dbutils.library.restartPython()`, ou panneau **Environment** | Scope notebook. En serverless, l'env virtuel est **mis en cache** |
| Tâche notebook serverless | Environnement **du notebook** | **Task libraries non supportées** pour les tâches notebook serverless |
| Tâche script / wheel / dbt serverless | `environments:` job → `environment_key` + `spec` (`environment_version`, `dependencies`) | `environment_key` **obligatoire** pour ces 3 types |
| Pipeline serverless | `environment: dependencies:` dans la ressource pipeline | Ex. `- dist/*.whl` ou `- --editable ${workspace.file_path}` |
| Classic compute | Bibliothèques du cluster / de la tâche (PyPI, whl, requirements, Volume) | Init scripts possibles (pas en serverless) |
| UC Python UDF | Clause `ENVIRONMENT (dependencies = ..., environment_version = ...)` | Dépendances isolées par fonction |

Format `dependencies` serverless = tout ce qui est valide dans un `requirements.txt` : `pandas==2.2.2`, `-r /Workspace/.../requirements.txt`, chemin de wheel `/Volumes/...` ou `/Workspace/...`, dossier projet avec `pyproject.toml`, `--index-url` / `--extra-index-url`.

**Diagnostic d'un échec d'installation**
| Symptôme | Cause probable | Correction |
|---|---|---|
| `ModuleNotFoundError` dans une tâche wheel serverless | Pas d'`environment_key` / wheel absente des `dependencies`, ou `package_name` ≠ nom du package | Déclarer l'environnement, vérifier `package_name` / `entry_point` |
| *Failed building wheel* sur une archive `.tar.gz` | sdist avec extension C à compiler | Construire la **wheel** en CI, la publier dans un **Volume UC** ou un index privé |
| Wheel native qui échoue sur certains runs | Serverless **ne garantit pas l'architecture CPU** | Wheel pure Python, ou wheels `x86_64` **et** `aarch64` avec marqueur `platform_machine` |
| Session serverless cassée après un `%pip install` | La lib installe **PySpark** en dépendance | Ne jamais installer PySpark. Retirer la lib puis **Reset to defaults** (une nouvelle session ne vide pas le cache) |
| Conflit avec une lib préinstallée (numpy, pandas…) | Version incompatible avec l'*environment version* | Épingler une version compatible ou changer d'*environment version* |
| Le job tourne avec l'ancienne version de mon package | Cache d'environnement | **Incrémenter le numéro de version** du package |
| Pas d'accès à PyPI public | Réseau / politique | `--index-url` dans les dépendances ou dépôt par défaut défini par un admin. Les proxys définis au runtime n'affectent pas l'installation |
| Wheel référencée par un chemin local du poste | Fichier jamais uploadé | Laisser le bundle builder/uploader l'artefact, ou chemin `/Volumes/...` |
| Lib dans la racine DBFS | Déprécié, désactivé par défaut dès DBR 15.1 | Volumes UC ou fichiers workspace |
| JAR / Maven dans un notebook serverless | Non supporté | Tâche JAR, ou classic compute |

### 3. UDF : laquelle choisir ?
| Type | Exécution | Gouvernance | Compute | Quand |
|---|---|---|---|---|
| Fonction native Spark SQL | JVM / Photon, optimisée | — | Partout | **Toujours en premier** |
| SQL UDF `CREATE FUNCTION ... RETURN expr` | Inlinée par l'optimiseur, aussi efficace que le natif | UC si créée dans un schéma | Partout, y compris SQL warehouse | Logique SQL réutilisable, row filters / column masks |
| Pandas UDF `@pandas_udf` | Vectorisée, Apache Arrow, par lots (jusqu'à ~100x plus rapide qu'une Python UDF) | Session | Serverless, classic, pipelines | Calcul Python lourd (numpy, scipy, modèle) |
| Python UDF `@udf` | Ligne par ligne, sérialisation Python ↔ JVM | Session | Serverless, classic standard, pipelines (pas SQL warehouse) | Dernier recours. `useArrow=True` (Spark ≥ 3.5) réduit le coût |
| **UC Python UDF** `LANGUAGE PYTHON` | Sandbox isolée, sans accès au système de fichiers ni aux services internes | **UC** : `EXECUTE`, découvrable dans Catalog Explorer | Serverless, classic ≥ 13.3 standard, **SQL warehouse pro/serverless**, pipelines | Logique Python partagée entre équipes, appelable en SQL |
| **Batch UC Python UDF** `PARAMETER STYLE PANDAS` + `HANDLER` | Lots pandas (itérateur de `pd.Series`) | UC | Serverless, warehouses, DBR ≥ 16.3 | Comme ci-dessus, mais vectorisé |

- Privilèges : créer → `USE CATALOG` + `USE SCHEMA` + `CREATE FUNCTION` ; appeler → `EXECUTE`.
- UC Python UDF : gérer les `NULL` soi-même. `DETERMINISTIC` si même entrée = même sortie. Batch UDF : même nombre de lignes en sortie qu'en entrée.
- Serverless : les PySpark UDF tournent dans des sandboxes limitées à **1 GiB** de mémoire (non configurable).
- Doc : les UDF conviennent au petit / moyen volume et à l'ad hoc. Pour l'ETL massif et le streaming, privilégier les fonctions Spark natives.

```sql
-- SQL UDF gouvernée par UC (inlinée)
CREATE FUNCTION main.utils.mask_email(e STRING) RETURNS STRING
RETURN concat('***@', split(e, '@')[1]);

-- UC Python UDF avec dépendances propres
CREATE OR REPLACE FUNCTION main.utils.norm_phone(p STRING) RETURNS STRING
LANGUAGE PYTHON
ENVIRONMENT (
  dependencies = '["phonenumbers==8.13.40"]',
  environment_version = '6'
)
AS $$
import phonenumbers
if p is None:
    return None
return phonenumbers.format_number(phonenumbers.parse(p, "FR"),
                                  phonenumbers.PhoneNumberFormat.E164)
$$;
GRANT EXECUTE ON FUNCTION main.utils.norm_phone TO `analysts`;
```

```python
import pandas as pd
from typing import Iterator
from pyspark.sql.functions import pandas_udf

@pandas_udf("double")                       # Series -> Series (scalaire)
def to_eur(usd: pd.Series) -> pd.Series:
    return usd * 0.92

@pandas_udf("double")                       # Iterator -> Iterator : init coûteuse une seule fois
def predict(batches: Iterator[pd.Series]) -> Iterator[pd.Series]:
    model = load_model()                    # chargé une fois par worker
    for s in batches:
        yield pd.Series(model.predict(s))

# Aussi : Series -> scalaire (agrégat dans groupBy().agg), applyInPandas, mapInPandas
```

### 4. Lakeflow Pipelines (Spark Declarative Pipelines, ex-DLT) + Auto Loader
- API Python actuelle : `from pyspark import pipelines as dp` (`import dlt` fonctionne encore mais n'est plus recommandé).
| API `dp` | Rôle |
|---|---|
| `@dp.table` | Streaming table si la fonction renvoie un DataFrame **streaming** |
| `@dp.materialized_view` | Materialized view (recommandé pour les MV plutôt que `@dp.table` sur un batch) |
| `@dp.temporary_view` | Vue interne au pipeline, non persistée |
| `dp.create_streaming_table(name)` | Déclare une cible (pour `append_flow` ou AUTO CDC) |
| `@dp.append_flow(target=...)` | Plusieurs flux qui ajoutent dans une même ST |
| `dp.create_auto_cdc_flow` / `dp.create_auto_cdc_from_snapshot_flow` | CDC (Databricks uniquement, pas dans Apache Spark) |
| `dp.create_sink` / `@dp.foreach_batch_sink` | Écrire vers Kafka, Event Hubs, Delta externe / code arbitraire par micro-batch (foreach_batch_sink : Public Preview) |
| `@dp.expect`, `expect_or_drop`, `expect_or_fail` | Qualité (section 3) |
- Paramètres utiles de `@dp.table` : `name`, `comment`, `table_properties`, `cluster_by`, `cluster_by_auto`, `partition_cols`, `schema`, `row_filter`, `private=True` (ex-`temporary`, table non publiée dans le metastore).

```sql
CREATE OR REFRESH STREAMING TABLE bronze_orders
AS SELECT *, _metadata.file_path AS src_file
FROM STREAM read_files('/Volumes/main/raw/orders', format => 'json');

CREATE OR REFRESH MATERIALIZED VIEW gold_daily
AS SELECT order_date, sum(amount) AS total FROM silver_orders GROUP BY order_date;
```
```python
from pyspark import pipelines as dp

@dp.table                                   # readStream → streaming table
def bronze_orders():
    return (spark.readStream.format("cloudFiles").option("cloudFiles.format", "json")
            .load("/Volumes/main/raw/orders"))

@dp.materialized_view                       # read batch → materialized view
def gold_daily():
    return spark.read.table("silver_orders").groupBy("order_date").sum("amount")
```
Version complète (expectations, AUTO CDC) : voir le Lab, étape 2.
**Auto Loader en production**
| `cloudFiles.schemaEvolutionMode` | Nouvelle colonne |
|---|---|
| `addNewColumns` (défaut sans schéma fourni) | Ajoute la colonne, **le stream échoue** (`UnknownFieldException`) puis repart au redémarrage → lancer via Jobs / pipeline pour le restart auto |
| `addNewColumnsWithTypeWidening` (Preview, DBR 16.4+) | Idem + élargit les types (int → long) |
| `rescue` | Schéma figé, **jamais d'échec**, nouvelles données dans `_rescued_data` |
| `failOnNewColumns` | Échoue et reste arrêté jusqu'à correction du schéma |
| `none` (défaut avec schéma fourni) | Nouvelles colonnes **ignorées**, pas d'échec |
- JSON / CSV / XML : tout est inféré en `STRING` sauf `cloudFiles.inferColumnTypes = true`. `cloudFiles.schemaHints` pour forcer des types.
- Dans un pipeline, **schemaLocation et checkpoints sont gérés automatiquement**. Hors pipeline : `cloudFiles.schemaLocation` obligatoire pour l'inférence / l'évolution.
- Le pipeline gère seul : DAG des dépendances, checkpoints, retries, infra (serverless recommandé). Un run lancé par Job ou API = **retries et restart automatiques**. Un *Run now* manuel réutilise le cluster et **désactive les retries** (debug).
- *Full refresh* d'une ST : vide les données **et** les checkpoints puis retraite tout. À éviter si la source a une rétention courte (Kafka).

**Pipeline en production : réglages à connaître**
| Réglage | Valeurs / défaut | À retenir |
|---|---|---|
| **Pipeline mode** (`"continuous"`) | `false` = **triggered** (**défaut**) / `true` = continuous | Triggered : traite ce qui est là au démarrage puis **s'arrête** (flows en `AvailableNow`), cible 10 min → quotidien, compute payé le temps de l'update. Continuous : tourne **jusqu'à l'arrêt manuel**, latence ~10 s à quelques minutes, compute **toujours allumé** (plus cher) |
| `pipelines.trigger.interval` | Défauts : **5 s** (requêtes streaming), **1 min** (requêtes complètes sur sources Delta), **10 min** (sources pas toutes Delta) | **Continuous seulement** (sans effet en triggered). À régler **par table** plutôt que sur tout le pipeline |
| Real-time mode | `"continuous": true` + `"pipelines.trigger": "RealTime"` | Latence de l'ordre de la milliseconde, s'active **en plus** du mode continu |
| Pipeline continu orchestré | Job **continuous** qui lance le pipeline | Le job **écrase** le *pipeline mode* : laisser le pipeline en triggered |
| Comportement « debug » | *Run now* manuel / ad hoc (pipeline non continu) | Réutilise le cluster (**2 h** par défaut, `pipelines.clusterShutdown.delay`), **retries désactivés** |
| Comportement « production » | Updates lancés par **Job**, **API**, ou pipeline continu | Restart du cluster sur erreurs récupérables, retries, cluster **arrêté dès la fin** du run |
| Types d'update | Refresh (défaut), **Full refresh**, **Refresh selection**, **Full refresh selection**, **Validate** (dry run, Public Preview) | Refresh selection : les tables exclues ne sont pas rafraîchies, même si elles dépendent d'une table en échec |
| Reset du checkpoint seul | API `POST /api/2.0/pipelines/<id>/updates` avec `reset_checkpoint_selection` (noms **`catalog.schema.flow`**) | Données de la ST **conservées**, le flow retraite toute la source. Pas dans l'UI |
| Interdire le full refresh | `pipelines.reset.allowed = false` (propriété de table) | Protège une ST dont la source n'a plus l'historique (Kafka, fichiers purgés) |
- Auto Loader en production (détection par **file events**, `includeExistingFiles`, `maxFilesPerTrigger`, `cleanSource`) : voir [fiche 02](02-ingestion-acquisition.md#auto-loader-au-niveau-pro--détection-débit-nettoyage).

### 5. Streaming table vs materialized view
| Critère | Streaming table | Materialized view |
|---|---|---|
| Source | **Append-only** (fichiers, Kafka, Delta en append) | N'importe quelle source, y compris modifiée |
| Traitement | Chaque ligne **une seule fois** | Résultat toujours correct, recalculé **incrémentalement si possible** |
| Mises à jour / suppressions en amont | Erreur à la lecture (contournement `skipChangeCommits`) ou AUTO CDC | **Reflétées** au refresh |
| Changement de la requête | S'applique aux **nouvelles lignes seulement** (full refresh pour le passé) | Recalcul |
| Jointure avec une dimension | Stream-static : **pas recalculée** quand la dimension change | **Recalculée** |
| Latence | Faible (secondes, mode continu ou *real-time mode*) | Secondes à minutes, pas faite pour la faible latence |
| Coût | Efficace : rien n'est relu | Incrémental **seulement en serverless**. **Classic = recalcul complet à chaque update** |
| Cas typique | Bronze / silver, ingestion, cible AUTO CDC | Gold : agrégats, jointures, plusieurs consommateurs |
- `REFRESH POLICY` d'une MV : `AUTO` (défaut, choix par modèle de coût), `INCREMENTAL` (échec à la création si non incrémentalisable), `INCREMENTAL STRICT` (erreur `MATERIALIZED_VIEW_NOT_INCREMENTALIZABLE` au refresh), `FULL`. Vérifier avec `EXPLAIN CREATE MATERIALIZED VIEW`.
- **Vue** (temporary view) : résultat non persisté, utilisable uniquement **dans le pipeline** → coût de stockage nul.
- MV et ST : pas de `CLONE`. MV : pas d'`OPTIMIZE` / `VACUUM` manuels ni de colonnes identity. Une seule pipeline possède et met à jour chaque table.

### 6. AUTO CDC (ex-`APPLY CHANGES`)
```sql
CREATE OR REFRESH STREAMING TABLE customers;

CREATE FLOW customers_cdc AS AUTO CDC INTO customers
FROM stream(cdc_feed)
KEYS (customer_id)
IGNORE NULL UPDATES
APPLY AS DELETE WHEN op = 'DELETE'
SEQUENCE BY event_ts
COLUMNS * EXCEPT (op, event_ts)
STORED AS SCD TYPE 2
TRACK HISTORY ON (city, segment);
```
```python
from pyspark import pipelines as dp
from pyspark.sql.functions import col, expr

dp.create_streaming_table("customers")
dp.create_auto_cdc_flow(
    target="customers", source="cdc_feed",
    keys=["customer_id"],
    sequence_by=col("event_ts"),            # str, col() ou struct() pour départager
    apply_as_deletes=expr("op = 'DELETE'"),
    except_column_list=["op", "event_ts"],
    stored_as_scd_type=2,                   # int ou str ; défaut 1 ; aussi "bitemporal"
    track_history_column_list=["city", "segment"])
```
| Paramètre Python | Clause SQL | Rôle / défaut |
|---|---|---|
| `keys` | `KEYS` | **Obligatoire**. Identifie une ligne |
| `sequence_by` | `SEQUENCE BY` | **Obligatoire**. Ordre logique, gère le **hors ordre**. Type triable, **NULL non supporté** |
| `ignore_null_updates` | `IGNORE NULL UPDATES` | Défaut `False` : un NULL **écrase** la valeur. `True` si la source n'envoie que les colonnes modifiées |
| `apply_as_deletes` | `APPLY AS DELETE WHEN` | Suppression. Tombstones conservées 2 jours (`pipelines.cdc.tombstoneGCThresholdInSeconds`) |
| `apply_as_truncates` | `APPLY AS TRUNCATE WHEN` | **SCD 1 uniquement** |
| `column_list` / `except_column_list` | `COLUMNS` | Défaut : toutes les colonnes |
| `stored_as_scd_type` | `STORED AS SCD TYPE` | Défaut **1** |
| `track_history_column_list` / `..._except_column_list` | `TRACK HISTORY ON` | SCD 2 : défaut = toutes les colonnes historisées |
| `once=True` | `AUTO CDC ONCE` | Backfill ponctuel |
| `name` | nom du flow | Plusieurs flows vers une même cible |
- **SCD 1** = écrase (pas d'historique). **SCD 2** = une ligne par version, `__START_AT` / `__END_AT` (même type que `sequence_by`). **`__END_AT IS NULL` = version courante**.
- SCD 2 + `TRACK HISTORY ON (city)` : un changement sur une autre colonne **met à jour la ligne courante en place**, sans nouvelle version.
- Si on fournit le schéma cible en SCD 2 : inclure `__START_AT` et `__END_AT`. Les colonnes `NOT NULL` deviennent nullable sauf si elles sont dans une `PRIMARY KEY` → utiliser une expectation.
- Les expectations sont évaluées **sur la ligne cible résultante**, pas sur l'événement entrant.
- Pas de flux CDC mais des **snapshots** complets (table Delta, fichiers, JDBC) → **AUTO CDC FROM SNAPSHOT** (`create_auto_cdc_from_snapshot_flow`), qui compare des snapshots successifs.
- Lire en aval une cible AUTO CDC : via son **change feed** (elle subit des updates/deletes, ce n'est pas une source append-only).
- Requis : pipeline **serverless** ou édition **Pro / Advanced**. AUTO CDC n'existe pas dans Apache Spark Declarative Pipelines open source.
- Cible : à déclarer avant (`create_streaming_table`). En pipeline triggered, une cible SCD 1 peut être partagée avec un flow FROM SNAPSHOT (conditions strictes, interdit en SCD 2).

### 7. Structured Streaming vs Spark Declarative Pipelines
| Choisir SDP (Lakeflow Pipelines) si… | Choisir Structured Streaming (dans un Job) si… |
|---|---|
| ETL médaillon déclaratif, peu de code, équipe SQL | Contrôle explicite du checkpoint, du trigger et du cycle de vie de la requête |
| Expectations, **AUTO CDC**, event log, lineage intégrés | État personnalisé avancé : **`transformWithState`** (timers, TTL, plusieurs variables d'état) |
| Checkpoints, retries, DAG, infra gérés | Code Spark existant à migrer tel quel |
| MV incrémentales, refresh orchestré | Logique `foreachBatch` complexe déjà écrite (même si SDP propose `foreach_batch_sink` en Preview) |
| Sinks Kafka / Event Hubs / Delta via `create_sink` | Besoin d'options fines par requête (multiples watermarks, `multipleWatermarkPolicy`) |
- Règle d'examen : « minimum de code, qualité et CDC gérés, opérations simples » → **SDP**. « Contrôle fin, état custom, sink arbitraire » → **Structured Streaming**.
- `transformWithState` remplace `mapGroupsWithState` / `flatMapGroupsWithState`. PySpark : `transformWithState` (par ligne) et `transformWithStateInPandas`. DBR ≥ 16.2, RocksDB par défaut dès 17.3 LTS, serverless environment version ≥ 4.

### 8. Lakeflow Jobs : UI, API, CLI et contrôle de flux
- Types de tâches : notebook, Python script, Python wheel, SQL, pipeline, dbt, JAR, **If/else condition**, **For each**, Run Job…
- **If/else** (`condition_task`) : deux opérandes + opérateur. `==` / `!=` = **comparaison de chaînes**. `>`, `>=`, `<`, `<=` = **comparaison numérique**. Valeurs autorisées : numériques, chaînes, booléens (un booléen devient `"true"` / `"false"`). Branches via `depends_on: [{task_key: cond, outcome: "true"}]`.
- **For each** (`for_each_task`) : `inputs` = tableau JSON (littéral, `{{tasks.<t>.values.<k>}}` ou `{{job.parameters.<p>}}`). Élément courant `{{input}}` ou `{{input.<champ>}}`. `concurrency` par défaut **1**. **Pas de For each imbriqué**. Limites : 5 000 caractères dans la zone *Inputs*, task value ≤ 48 Ko, job parameter ≤ 10 000 caractères → au-delà, table de lookup.
- Une tâche If/else ou For each **échoue si sa tâche amont fournissant la valeur est désactivée**.
- Passer des valeurs : `dbutils.jobs.taskValues.set(key="tables", value=[...])` / `dbutils.jobs.taskValues.get(taskKey="t", key="tables")`.
- Références dynamiques : `{{job.parameters.env}}`, `{{job.run_id}}`, `{{tasks.<t>.values.<k>}}`, `{{job.start_time.iso_date}}`.
- *Run if* : All succeeded (défaut), At least one succeeded, None failed, All done, At least one failed, All failed → pour réagir aux **échecs**. If/else → pour réagir à une **valeur**.
- YAML : `condition_task: { op: GREATER_THAN, left: ..., right: ... }` et `for_each_task: { inputs, concurrency, task }` (exemple complet : Lab, étape 6).
| Canal | Commandes clés |
|---|---|
| UI | Jobs & Pipelines → Create job, *Run now with different parameters*, *Repair run* |
| CLI | `databricks jobs create --json @job.json` · `databricks jobs run-now <JOB_ID> --json '{"job_parameters": {"env": "prod"}}'` (`--no-wait`, `--performance-target`) · `jobs list --name x` · `jobs get <JOB_ID>` · `jobs reset --json ...` · `jobs get-run <RUN_ID>` · `jobs repair-run <RUN_ID> --rerun-all-failed-tasks` · `jobs cancel-run <RUN_ID>` · `jobs submit --json ...` (run ponctuel) |
| REST | `POST /api/2.2/jobs/create`, `/jobs/run-now`, `/jobs/reset` (remplace tout), `/jobs/update` (partiel), `/jobs/runs/submit` |
| SDK Python | `WorkspaceClient().jobs.run_now(job_id=..., job_parameters={...})` |
| Bundle (recommandé en CI/CD) | `databricks bundle deploy -t prod` puis `databricks bundle run etl -t prod` |
- `runs/submit` : run non sauvegardé comme job, **pas de retry**, donc pas d'auto-optimisation serverless possible.

**Automatiser : les triggers d'un job**
| Trigger | Se déclenche quand… | À retenir |
|---|---|---|
| **Scheduled** | Planning **Quartz cron** + fuseau (`quartz_cron_expression: "0 0 8 * * ?"`, `timezone_id`) | Pause / reprise possibles |
| **File arrival** | Nouveaux fichiers dans un **volume UC** ou une **external location** (racine ou sous-chemin, récursif) | Vérifié ~**1 fois par minute** (best effort). Avec **file events** activés sur l'external location : pas de limite de fichiers (recommandé). Sans file events : **50 jobs** max par workspace sur ces emplacements et **10 000 fichiers** max dans le chemin. Pas de wildcard. Un fichier **écrasé** ou déjà traité ne relance pas. Droits : `READ` sur l'emplacement + CAN MANAGE sur le job |
| **Table update** | Une (*Any*) ou toutes (*All*) les tables surveillées ont été mises à jour | Tables Delta/Iceberg managées UC, externes Delta, MV, ST, vues, metric views, tables OpenSharing, **tables système**. **25 tables** max (au-delà de 10 : file events requis). Le **run-as** doit avoir `SELECT` (+ `USE CATALOG` / `USE SCHEMA`). Paramètres dynamiques : `{{job.trigger.table_update.updated_tables}}`, `...<table>.version`, `...<table>.commit_timestamp.iso_datetime` |
| **Continuous** | Un nouveau run démarre dès que le précédent se termine (succès **ou** échec) | **Non combinable** avec d'autres triggers, **pas d'override de paramètres**. Pour un stream toujours actif ou un pipeline continu |
| Job completion (Beta) / Model update (Beta) | Fin d'un job amont avec le bon résultat / nouvelle version de modèle UC | — |
| Aucun (manuel) | *Run now*, API, orchestrateur externe | — |
- Options file arrival et table update : **Minimum time between triggers** (au plus un run par intervalle, ex. 900 s) et **Wait after last change** (attendre un temps calme ; chaque nouvel événement relance le minuteur, ex. 60 s).
- Jusqu'à **5 triggers par job** (tableau `triggers` de Jobs API 2.2, à ne pas mélanger avec les anciens champs `schedule` / `trigger` / `continuous` ; mettre à jour `triggers` remplace tout le tableau). Max **12 000** triggers actifs par workspace (les triggers en pause ne comptent pas). Override de paramètres par trigger : `overrides.job_parameters` (sauf continuous).
- Pattern recommandé par la doc : **file arrival trigger + Auto Loader** (`cloudFiles.useManagedFileEvents = true`, `trigger(availableNow=True)`) → exactly-once, alors qu'un `foreachBatch` maison n'est qu'at-least-once.

**Réglages de job qui changent le comportement**
| Réglage | Défaut | Effet |
|---|---|---|
| **Max concurrent runs** (`max_concurrent_runs`) | **1** | Au-delà, sans queue, les runs déclenchés sont **sautés** (`MAXIMUM_CONCURRENT_RUNS_REACHED`) |
| **Queue** (`queue.enabled`) | Activée par défaut pour les jobs créés dans l'UI depuis le 15/04/2024 | Run mis en file jusqu'à **48 h** si la concurrence max est atteinte ou si les ressources manquent |
| **Timeout** (`timeout_seconds`) | 0 = aucun | Arrête le run → *Timed Out* (≠ duration warning, qui prévient seulement : fiche 04) |
| **Retries** de tâche (`max_retries`, `min_retry_interval_millis`, `retry_on_timeout`) | `max_retries = 0` (pas de retry ; `-1` = sans limite), `retry_on_timeout = false` | Pour les erreurs transitoires. En serverless, l'auto-optimisation peut ajouter des retries (voir §9) |
| **Job tags** | — | Filtrer la liste des jobs, propagés aux job clusters (et dans `custom_tags` de `system.billing.usage`) |

### 9. Choix du compute et de la configuration
- Serverless = défaut pour les tâches de job qui le supportent. Pas de Spark UI (query profile), pas d'init scripts ni de bibliothèques compute-scoped, pas de RDD, peu de confs Spark réglables.
- **Performance mode** (`performance_target`) : `PERFORMANCE_OPTIMIZED` (**défaut**, démarrage et scaling rapides) vs **`STANDARD`** (démarrage typique de **4 à 6 min**, **moins de DBU**) → batch non urgent = Standard. S'applique à toutes les tâches serverless du job. Sans rapport avec le *standard access mode* du classic compute.
- **High memory** (Public Preview) : option *Memory* de l'environnement du notebook, Standard 16 Go → **High 32 Go** de mémoire **REPL** (pas la mémoire Spark), DBU plus élevés, **uniquement pour les tâches notebook**. Pour un OOM côté driver Python (pandas, toPandas…).
- **Auto-optimisation serverless** : activée par défaut, ajuste le compute et **peut relancer la tâche en échec**. Tâche **non idempotente** → décocher *Enable serverless auto-optimization (may include additional retries)* dans la Retry Policy (champ API `disable_auto_optimization`).
- **Environment version** : non fixée = dernière version à la création du job, puis figée. Databricks recommande de la **fixer explicitement**.
- **Serverless usage policy** (ex-*budget policy*, Public Preview) : jeu de **tags** créé par un workspace admin, choisi à la création d'un notebook, job ou pipeline (appliqué d'office si l'utilisateur n'en a qu'une ; sinon la première par ordre alphabétique). Sert à **attribuer** le coût (tags dans `custom_tags` de `system.billing.usage`), pas à le plafonner. ⚠️ Un **pipeline lancé par un job n'hérite pas** de la policy du job : la définir sur le pipeline. Les assets existants ne sont pas mis à jour automatiquement. Bundles : `usage_policy_id` sur un pipeline, `budget_policy_id` encore utilisé sur un job (à vérifier selon la version du CLI).
- Classic compute reste nécessaire pour : JAR/Maven dans les notebooks, init scripts, confs Spark avancées, Spark UI, GPU spécifique, triggers `processingTime` / continu.

### 10. Tests unitaires et d'intégration
```python
from pyspark.testing import assertDataFrameEqual, assertSchemaEqual
from pyspark.sql import DataFrame, functions as F

def add_vat(df: DataFrame, rate: float = 0.2) -> DataFrame:
    return df.withColumn("ttc", F.col("ht") * (1 + rate))

def test_add_vat(spark):
    out = spark.createDataFrame([(10.0,)], "ht double").transform(add_vat)
    expected = spark.createDataFrame([(10.0, 12.0)], "ht double, ttc double")
    assertDataFrameEqual(out, expected)
    assertSchemaEqual(out.schema, expected.schema)
```
| Fonction | Signature (défauts) | À retenir |
|---|---|---|
| `assertDataFrameEqual(actual, expected, ...)` | `checkRowOrder=False`, `rtol=1e-5`, `atol=1e-8`, `ignoreNullable=True`, `ignoreColumnOrder=False`, `ignoreColumnName=False`, `ignoreColumnType=False` | Ordre des lignes **ignoré par défaut**. Accepte DataFrame Spark / Spark Connect, pandas, pandas-on-Spark, **liste de `Row`**. Schéma vérifié seulement si `expected` est un DataFrame |
| `assertSchemaEqual(actual, expected, ...)` | `ignoreNullable=True`, `ignoreColumnOrder=False`, `ignoreColumnName=False` | Prend des **`StructType`** (`df.schema`), pas des DataFrames |
- Options `ignore*`, `maxErrors`, `showOnlyDiff`, `includeDiffRows` : ajoutées en Spark 4.0.
- `DataFrame.transform(f, *args)` → fonctions pures chaînables (`df.transform(clean).transform(add_vat, 0.055)`) = testables unitairement sans I/O.
- Fixture `spark` dans `tests/conftest.py` : `SparkSession` locale ou **Databricks Connect** (`DatabricksSession.builder.getOrCreate()`).
- Intégration : déployer sur une cible `staging` (`bundle deploy -t staging`), `bundle run` sur des données de test, vérifier les tables produites, puis promouvoir.
- CI : `pytest` → `bundle validate` → `bundle deploy -t staging` → tests d'intégration → `bundle deploy -t prod`.

### 11. Streaming avec état
| Notion | Règle |
|---|---|
| **Watermark** `withWatermark("ts", "10 minutes")` | Seuil au-delà duquel l'état d'une clé / fenêtre est purgé. Données dans le seuil : **toujours** traitées. Au-delà : traitement **non garanti** |
| **Append** (défaut) | Avec agrégat : une fenêtre n'est émise **qu'une fois finalisée** (watermark dépassé) → watermark requis, latence ≥ délai du watermark |
| **Update** | Émet les lignes modifiées à chaque micro-batch. **Non supporté par le sink Delta** |
| **Complete** | Réécrit tout le résultat. **Agrégats uniquement**. État jamais purgé |
| Stream-stream join | Micro-batch : **append uniquement**. Watermark **recommandé** pour inner, **obligatoire** pour outer |
| Plusieurs watermarks | Global = **min** par défaut. `spark.sql.streaming.multipleWatermarkPolicy=max` → latence moindre mais **perte** des données du flux le plus lent |
| `dropDuplicatesWithinWatermark(cols)` | Déduplication à état borné. **Watermark obligatoire** |
| **Checkpoint** | Offsets + commits + état + id de requête → reprise **exactly-once**. **Un checkpoint par requête**, jamais partagé |
| **`foreachBatch`** | Code batch par micro-batch (MERGE, API). **At-least-once** par défaut → rendre idempotent |
| Triggers serverless | `availableNow=True` (recommandé), `once` (déprécié mais supporté). **Pas** de `processingTime` ni de continu |

Changements autorisés sur un checkpoint existant :
- ✅ Ajouter / retirer un filtre. Certains changements de sink (fichiers → Kafka).
- ❌ Changer les clés de regroupement ou les agrégats, ajouter / retirer / modifier un opérateur à état → **nouveau checkpoint** (et souvent nouvelle table cible).

```python
from pyspark.sql.functions import window

(events.withWatermark("ts", "10 minutes")
   .groupBy(window("ts", "5 minutes"), "store").count()
   .writeStream.outputMode("append")
   .option("checkpointLocation", "/Volumes/main/chk/vol/store_counts")
   .trigger(availableNow=True)
   .toTable("main.gold.store_counts"))
```
```python
# Upsert par micro-batch : foreachBatch + MERGE
def upsert(batch_df, batch_id):
    (batch_df.dropDuplicates(["order_id"])            # 1 ligne par clé dans le lot
             .createOrReplaceTempView("updates"))
    batch_df.sparkSession.sql("""
      MERGE INTO main.silver.orders t USING updates s ON t.order_id = s.order_id
      WHEN MATCHED THEN UPDATE SET *
      WHEN NOT MATCHED THEN INSERT *""")

# Append idempotent vers Delta dans foreachBatch
def append_idem(batch_df, batch_id):
    (batch_df.write.format("delta")
        .option("txnAppId", "orders_stream")         # id stable de l'application
        .option("txnVersion", batch_id)              # rejouer le même lot = ignoré
        .mode("append").saveAsTable("main.silver.orders_log"))

(stream.writeStream.foreachBatch(upsert)
   .option("checkpointLocation", "/Volumes/main/chk/vol/orders_upsert")
   .trigger(availableNow=True).start())
```
- Un MERGE « set » par clé est idempotent par nature (rejouer donne le même état). Un MERGE qui **incrémente** (`cnt = cnt + s.cnt`) ne l'est pas.
- `foreachBatch` : gérer les lots vides. Plusieurs sinks dans un même `foreachBatch` = écritures **sérialisées** → préférer plusieurs requêtes streaming pour le débit.

## Mind map
```mermaid
mindmap
  root((Code Python SQL))
    Bundles
      src package wheel
      tests pytest en CI
      targets dev prod
    Dependances
      environment version figee
      wheel dans Volume
      eviter sdist natif
      jamais PySpark
    UDF
      natif puis SQL UDF
      Pandas UDF vectorisee
      UC Python ENVIRONMENT
    Pipelines
      Auto Loader rescue
      ST append only
      MV incremental serverless
      AUTO CDC SCD 1 2
    Choix moteur
      SDP declaratif gere
      Structured Streaming custom
    Jobs
      If else condition
      For each concurrency
      UI API CLI bundle
      triggers fichier table continu
    Compute
      performance mode Standard
      high memory notebook
      auto optimisation retries
    Tests
      assertDataFrameEqual
      assertSchemaEqual
      DataFrame transform
    Streaming etat
      watermark borne etat
      output modes
      foreachBatch idempotent
      checkpoint par requete
```

## Cheat codes
| Formule | Ce qu'elle rappelle |
|---|---|
| **« Append-only → ST, ça change → MV »** | Source qui ne fait qu'ajouter : streaming table. Historique modifié, dimension qui change, agrégats : materialized view |
| **« MV incrémentale = serverless »** | Sur classic, une MV est recalculée entièrement à chaque update |
| **« KEYS – SEQUENCE – STORED – TRACK »** | AUTO CDC : clé, ordre, type SCD (défaut 1), colonnes historisées. Courant = `__END_AT IS NULL` |
| **« NULL écrase, sauf IGNORE NULL UPDATES »** | Source qui n'envoie que les colonnes modifiées → `ignore_null_updates=True` |
| **« TRUNCATE = SCD 1 seulement »** | `APPLY AS TRUNCATE WHEN` interdit en SCD 2 |
| **« Snapshot sans CDC → FROM SNAPSHOT »** | AUTO CDC FROM SNAPSHOT compare des snapshots successifs |
| **« Natif > SQL UDF > Pandas UDF > Python UDF »** | Du plus rapide au plus lent. Gouvernance ou SQL warehouse → fonction **UC** |
| **« Script, Wheel, dbt → environment_key »** | Serverless : ces 3 types exigent un environnement de job. Notebook → environnement du notebook |
| **« Natif cassé ? x86 + ARM »** | Serverless ne garantit pas l'architecture CPU |
| **« rescue = jamais d'arrêt, rien de perdu »** | `addNewColumns` = échec puis restart. `none` = colonnes ignorées |
| **« W + C = borné + exactly-once »** | Watermark borne l'état, Checkpoint garantit la reprise sans doublon |
| **« Upsert en streaming → foreachBatch + MERGE »** | Le sink Delta accepte append et complete, pas update |
| **« foreachBatch = at-least-once »** | Idempotence : `txnAppId` + `txnVersion`, ou MERGE par clé |
| **« Serverless streaming = availableNow »** | Pas de `processingTime` ni de continu |
| **« == compare du texte, > compare des nombres »** | Opérateurs de la tâche If/else |
| **« For each : 1 par défaut, jamais imbriqué »** | `concurrency` = parallélisme max |
| **« Non idempotent → coupe l'auto-optimisation »** | Elle peut rejouer la tâche |
| **« Pas pressé → Standard »** | Démarrage 4–6 min, moins de DBU |
| **« OOM pandas dans un notebook → High memory »** | 32 Go de REPL, tâches notebook seulement |
| **« transform = testable, ordre ignoré »** | `df.transform(f)` + `assertDataFrameEqual` (`checkRowOrder=False` par défaut) |
| **« Fichier → file arrival, table → table update, toujours → continuous »** | Triggers de job. Continuous = seul, sans override de paramètres |
| **« File events = pas de limite »** | Sans file events : 50 jobs file arrival par workspace, 10 000 fichiers par chemin |
| **« Triggered s'arrête, continuous tourne »** | Pipeline mode : triggered par défaut ; `pipelines.trigger.interval` ne vaut qu'en continu |
| **« 1 run à la fois, 48 h de file »** | `max_concurrent_runs = 1` par défaut ; queue jusqu'à 48 h, sinon run sauté |

## Pièges d'examen
- **`APPLY CHANGES INTO` / `dlt.apply_changes`** : ancienne syntaxe. Sur le nouvel examen, cherche **AUTO CDC** / `dp.create_auto_cdc_flow` (même signature).
- **`import dlt` / `@dlt.table`** : ancienne API, encore fonctionnelle. L'API recommandée est `from pyspark import pipelines as dp`.
- **Streaming table pour un agrégat ou une jointure qui doit refléter des corrections passées** : faux, c'est une **materialized view**.
- **« MV = toujours incrémentale »** : seulement en serverless. Sur classic, recalcul complet.
- **Mode complete pour « garder tout l'état pour être correct »** : l'état n'est jamais borné. La bonne réponse combine watermark et checkpoint.
- **`outputMode("update")` vers une table Delta** : non supporté. Upsert = `foreachBatch` + `MERGE`.
- **Partager un checkpoint entre deux requêtes**, le supprimer pour « accélérer la reprise » ou le garder après avoir changé les clés d'agrégation : casse l'exactly-once / la reprise.
- **`foreachBatch` « exactly-once » par défaut** : non, at-least-once. Il faut `txnAppId` / `txnVersion` ou un MERGE idempotent.
- **`processingTime` ou trigger continu en serverless** : non supportés. `availableNow` (ou `once`, déprécié).
- **UDF de session (`@udf`, `spark.udf.register`) appelée depuis un SQL warehouse ou par une autre équipe** : impossible, il faut une **fonction UC**.
- **Init scripts pour installer des libs en serverless** : n'existent pas, passe par l'environnement serverless.
- **`libraries:` sur une tâche notebook serverless** : *task libraries* non supportées. Environnement du notebook.
- **Installer une lib qui tire PySpark** sur serverless : casse la session.
- **`SEQUENCE BY` sur une colonne parfois NULL** : non supporté.
- **`APPLY AS TRUNCATE WHEN` avec SCD 2** : non supporté.
- **AUTO CDC sur un pipeline classic édition Core** : non supporté (serverless ou Pro/Advanced).
- **For each imbriqué** ou tableau de 10 000 éléments dans *Inputs* : impossible. Table de lookup.
- **High memory pour accélérer Spark** : non, c'est la mémoire REPL du notebook (driver Python), pas celle des exécuteurs.
- **`assertSchemaEqual(df1, df2)`** : prend des `StructType` (`df.schema`).
- **Job planifié toutes les 5 min qui « surveille » un dossier** : la réponse attendue est un **file arrival trigger** (idéalement + Auto Loader). Pour réagir à la mise à jour d'une table amont : **table update trigger**, pas un cron.
- **Continuous trigger + paramètres différents par run** ou combiné à un schedule : impossible.
- **Pipeline continuous pour un rafraîchissement horaire** : triggered (plus économique), lancé par un job planifié.
- **Pipeline lancé par un job qui « hérite » de la usage policy du job** : non, la policy se règle sur le pipeline.

## Lab guidé
Durée : 75–90 min. **Free Edition suffit** pour les étapes 1 à 6 (serverless, UC, pipelines, jobs). Performance mode Standard, High memory et `disable_auto_optimization` sont à tester sur un workspace payant (disponibilité en Free Edition à vérifier). Remplace `workspace` par ton catalogue (en Free Edition, le catalogue par défaut s'appelle `workspace`).

**Étape 1 — Préparer les données (10 min)** · notebook serverless
```python
CAT, SCH = "workspace", "lab01"
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CAT}.{SCH}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {CAT}.{SCH}.raw")
base = f"/Volumes/{CAT}/{SCH}/raw"

import json, random
for i in range(3):
    rows = [{"order_id": i*100+j, "store": random.choice(["PAR","LYO"]),
             "amount": round(random.uniform(-5, 100), 2),
             "ts": f"2027-02-01T10:{j%60:02d}:00"} for j in range(100)]
    dbutils.fs.put(f"{base}/orders/part_{i}.json", "\n".join(json.dumps(r) for r in rows), True)

spark.sql(f"""CREATE OR REPLACE TABLE {CAT}.{SCH}.cdc_customers
  (customer_id INT, name STRING, city STRING, email STRING, op STRING, seq INT)""")
spark.sql(f"""INSERT INTO {CAT}.{SCH}.cdc_customers VALUES
  (1,'Ana','Paris','a@x.fr','UPSERT',1), (2,'Bob','Lyon','b@x.fr','UPSERT',1),
  (1,'Ana','Lille','a@x.fr','UPSERT',2), (2,'Bob','Lyon','bob@x.fr','UPSERT',2)""")
```
→ Attendu : 3 fichiers JSON dans le Volume, 4 événements CDC.

**Étape 2 — Pipeline Auto Loader + AUTO CDC + MV (25 min)** · Jobs & Pipelines → *ETL pipeline* → serverless, catalogue/schéma `workspace.lab01`, fichier Python :
```python
from pyspark import pipelines as dp
from pyspark.sql.functions import col, expr, to_timestamp

RAW = "/Volumes/workspace/lab01/raw/orders"

@dp.table
def bronze_orders():
    return (spark.readStream.format("cloudFiles")
            .option("cloudFiles.format", "json")
            .option("cloudFiles.inferColumnTypes", "true")
            .option("cloudFiles.schemaEvolutionMode", "rescue")
            .load(RAW))

@dp.table
@dp.expect_or_drop("positive_amount", "amount > 0")
def silver_orders():
    return spark.readStream.table("bronze_orders").withColumn("ts", to_timestamp("ts"))

@dp.materialized_view
def gold_store_totals():
    return spark.read.table("silver_orders").groupBy("store").sum("amount")

@dp.temporary_view
def cdc_src():
    return spark.readStream.table("workspace.lab01.cdc_customers")

dp.create_streaming_table("dim_customer")
dp.create_auto_cdc_flow(
    target="dim_customer", source="cdc_src", keys=["customer_id"],
    sequence_by=col("seq"), apply_as_deletes=expr("op = 'DELETE'"),
    except_column_list=["op", "seq"], stored_as_scd_type=2,
    track_history_column_list=["city"])
```
→ Lance *Start*. Attendu : graphe à 5 nœuds. Dans `dim_customer`, client 1 a **2 lignes** (Paris fermée, Lille courante avec `__END_AT` NULL). Client 2 a **1 ligne** avec `bob@x.fr` : le changement d'email (non historisé) a mis à jour la ligne en place. Le panneau qualité montre des lignes supprimées par `positive_amount`.

**Étape 3 — Faire évoluer les sources (10 min)**
```python
dbutils.fs.put(f"{base}/orders/part_9.json",
  json.dumps({"order_id": 999, "store": "PAR", "amount": 10.0,
              "ts": "2027-02-01T11:00:00", "coupon": "WELCOME"}), True)
spark.sql(f"""INSERT INTO {CAT}.{SCH}.cdc_customers VALUES
  (2,'Bob','Lyon','bob@x.fr','DELETE',3), (1,'Ana','Nice','a@x.fr','UPSERT',0)""")
```
→ Relance le pipeline. Attendu : le pipeline **n'échoue pas**, `coupon` apparaît dans `_rescued_data` de `bronze_orders`. Client 2 : plus de version courante (supprimé). L'événement `seq=0` pour Ana arrive en retard : la version courante **reste Lille** (hors ordre géré par `SEQUENCE BY`). L'événement ancien peut apparaître comme version historique : observe-le. Change le mode en `addNewColumns`, full refresh de `bronze_orders` puis ajoute un nouveau champ : observe l'échec puis la reprise au run suivant.

**Étape 4 — Structured Streaming avec état (15 min)** · notebook serverless
```python
from pyspark.sql.functions import window, col
chk = f"/Volumes/{CAT}/{SCH}/raw/_chk/store_counts"
q = (spark.readStream.table(f"{CAT}.{SCH}.silver_orders")
     .withWatermark("ts", "10 minutes")
     .groupBy(window("ts", "5 minutes"), "store").count()
     .writeStream.outputMode("update")
     .option("checkpointLocation", chk)
     .trigger(availableNow=True)
     .toTable(f"{CAT}.{SCH}.store_counts"))
```
→ Attendu : **erreur**, le sink Delta ne supporte pas `update`. Remplace par un `foreachBatch` qui fait un `MERGE` sur `(window, store)` (modèle de la section 11), avec un nouveau checkpoint. Relance deux fois : la seconde exécution ne traite **rien** (offsets déjà commités dans le checkpoint). Essaie `.trigger(processingTime="1 minute")` : refusé en serverless.

**Étape 5 — Test unitaire local (10 min)** · sur ton poste (`pip install pyspark pytest`)
```python
# tests/test_transforms.py
from pyspark.sql import SparkSession
from pyspark.testing import assertDataFrameEqual

def clean(df): return df.where("amount > 0").withColumn("amount", df.amount * 1.0)

def test_clean():
    spark = SparkSession.builder.master("local[1]").getOrCreate()
    src = spark.createDataFrame([(2, 0.1 + 0.2), (1, -1.0), (3, 5.0)], "id int, amount double")
    exp = spark.createDataFrame([(3, 5.0), (2, 0.3)], "id int, amount double")
    assertDataFrameEqual(src.transform(clean), exp)              # passe
    assertDataFrameEqual(src.transform(clean), exp, checkRowOrder=True)  # échoue
```
→ Attendu : le 1er assert passe (ordre ignoré, tolérance `rtol`), le 2e échoue avec un diff lisible.

**Étape 6 — Bundle + Job If/else + For each via CLI (15 min)** · CLI installée et authentifiée (`databricks auth login`)
```bash
databricks bundle init default-python      # nom : lab01_bundle
cd lab01_bundle
```
Crée `src/count_rows.py` (`dbutils.jobs.taskValues.set(key="n", value=spark.table("workspace.lab01.silver_orders").count())`) et `src/load_one.py` (`print(dbutils.widgets.get("table"))`), puis `resources/control.job.yml` :
```yaml
resources:
  jobs:
    lab_control_flow:
      name: lab_control_flow
      parameters:
        - { name: tables, default: '["orders","customers","stores"]' }
      tasks:
        - task_key: count
          notebook_task: { notebook_path: ../src/count_rows.py }
        - task_key: check
          depends_on: [ { task_key: count } ]
          condition_task: { op: GREATER_THAN, left: "{{tasks.count.values.n}}", right: "0" }
        - task_key: load_all
          depends_on: [ { task_key: check, outcome: "true" } ]
          for_each_task:
            inputs: "{{job.parameters.tables}}"
            concurrency: 2
            task:
              task_key: load_one
              notebook_task:
                notebook_path: ../src/load_one.py
                base_parameters: { table: "{{input}}" }
```
```bash
databricks bundle validate
databricks bundle deploy -t dev
databricks bundle run lab_control_flow -t dev
databricks jobs list --name lab_control_flow          # récupère le JOB_ID (préfixé [dev ...])
databricks jobs run-now <JOB_ID> --json '{"job_parameters": {"tables": "[\"orders\"]"}}'
```
→ Attendu : 3 itérations (2 en parallèle) au 1er run, 1 seule au 2e. Dans l'UI, le tableau des itérations du For each. Modifie `right: "100000"` : la branche `load_all` est sautée.

**Étape 7 — Workspace payant uniquement (5 min)** · Job details : décoche *Performance optimized* (Standard) et note le temps de démarrage. Retry policy d'une tâche : décoche *Enable serverless auto-optimization*. Environnement d'un notebook : *Memory* → High. Puis `databricks bundle destroy -t dev` et `DROP SCHEMA workspace.lab01 CASCADE`.

## Questions d'entraînement

**Q1.** *(Obj. : project structures for Declarative Automation Bundles / CI/CD)*
A team has 40 notebooks with copy-pasted transformation functions. They want to share the logic between a Lakeflow Job and a Lakeflow pipeline, run unit tests in their CI system on every pull request, and promote the same code to production. What should they do?
- A. Keep the functions in a shared notebook, `%run` it from every notebook, and validate changes by running the notebooks in production.
- B. Copy the functions into a production workspace folder, append it to `sys.path`, and deploy with `databricks workspace import-dir`.
- C. Move the logic into a Python package under `src/` built as a wheel by the bundle's `artifacts`, keep notebooks thin, run `pytest` in CI, then deploy with `databricks bundle deploy -t prod`.
- D. Merge all logic into a single large notebook task so that no dependency management is needed.
<details><summary>Réponse</summary>

**C.** Le package dans `src/` est importable par le job (wheel) et le pipeline, testable hors notebook avec pytest en CI, et le bundle déploie le même artefact sur chaque cible.
- A : `%run` n'est pas testable unitairement en CI et tester en prod est l'inverse du CI/CD.
- B : manipulation de `sys.path` fragile, pas de versionnage ni de cibles. `import-dir` ne gère pas jobs et pipelines.
- D : un notebook monolithique n'est ni modulaire ni testable.
</details>

**Q2.** *(Obj. : dependency troubleshooting / serverless environments)*
This bundle resource runs on serverless compute (no cluster is defined). The deployment is rejected because the task configuration is invalid for serverless.
```yaml
resources:
  jobs:
    ingest:
      tasks:
        - task_key: main
          python_wheel_task: { package_name: my_pkg, entry_point: main }
          libraries:
            - whl: ../dist/*.whl
```
What is the correct fix?
- A. Add a compute-scoped init script that runs `pip install` on the wheel.
- B. Add a job-level `environments` entry whose `spec` sets `environment_version` and lists `../dist/*.whl` in `dependencies`, and set `environment_key` on the task.
- C. Add the Spark configuration `spark.jars` pointing to the wheel.
- D. Convert the task to a notebook task and keep the `libraries` block, because notebook tasks accept task libraries on serverless.
<details><summary>Réponse</summary>

**B.** En serverless, les tâches Python script, wheel et dbt exigent un `environment_key` qui pointe vers un environnement de job (`environment_version` + `dependencies`).
- A : les init scripts n'existent pas en serverless.
- C : `spark.jars` concerne les JAR, et la plupart des confs Spark ne sont pas réglables en serverless.
- D : les *task libraries* ne sont justement pas supportées pour les tâches notebook serverless.
</details>

**Q3.** *(Obj. : UDFs including Unity Catalog functions)*
Analysts query a serverless SQL warehouse. They need a reusable function that normalizes phone numbers with the `phonenumbers` PyPI library. Access must be governed with grants, and other teams must be able to discover it. What should the engineer create?
- A. A Unity Catalog function with `LANGUAGE PYTHON` and an `ENVIRONMENT` clause listing `phonenumbers` in `dependencies`, then `GRANT EXECUTE` to the analysts group.
- B. A `@udf` function registered with `spark.udf.register` in a shared notebook that analysts run before their queries.
- C. A `@pandas_udf` deployed in a nightly job that writes normalized numbers back into every table.
- D. An init script on the SQL warehouse that installs `phonenumbers`, plus a SQL UDF that calls it.
<details><summary>Réponse</summary>

**A.** Une UC Python UDF est gouvernée par UC (`EXECUTE`), découvrable, appelable depuis un SQL warehouse pro/serverless, et la clause `ENVIRONMENT` déclare ses dépendances PyPI.
- B : une UDF de session n'existe que dans la SparkSession courante et n'est pas utilisable depuis un SQL warehouse.
- C : ce n'est pas une fonction réutilisable, et cela duplique les données.
- D : pas d'init scripts sur un SQL warehouse, et une SQL UDF ne peut pas importer une lib Python.
</details>

**Q4.** *(Obj. : UDFs — performance)*
A job processes 2 billion rows with this code and is slow:
```python
from pyspark.sql.functions import udf
@udf("double")
def score(x):
    import math
    return math.log1p(x) * 3.0

df = df.withColumn("s", score("amount"))
```
Which change gives the largest speed-up with the least code?
- A. Register the same logic as a scalar Unity Catalog Python UDF.
- B. Increase `spark.sql.shuffle.partitions` to 2000.
- C. Rewrite it as a `@pandas_udf` taking and returning a `pd.Series`.
- D. Replace the UDF with the built-in expression `F.log1p("amount") * 3.0`.
<details><summary>Réponse</summary>

**D.** `log1p` existe en fonction native : exécution JVM/Photon, sans sérialisation vers Python ni UDF. Le natif bat toujours n'importe quelle UDF.
- A : une UC Python UDF scalaire reste une exécution Python ligne par ligne, en sandbox.
- B : le code ne fait aucun shuffle, ce réglage ne change rien.
- C : une Pandas UDF serait bien plus rapide que `@udf`, mais reste plus lente et plus complexe que la fonction native.
</details>

**Q5.** *(Obj. : production streaming pipelines with Lakeflow Pipelines and Auto Loader)*
A bronze streaming table ingests partner JSON files with Auto Loader. The partner adds fields without notice. The pipeline must never stop because of a new field, no incoming data may be lost, and the table schema must stay unchanged until a reviewed release. Which setting meets all requirements?
- A. `cloudFiles.schemaEvolutionMode = "rescue"`
- B. `cloudFiles.schemaEvolutionMode = "addNewColumns"`
- C. `cloudFiles.schemaEvolutionMode = "none"` without a rescued data column
- D. `cloudFiles.schemaEvolutionMode = "failOnNewColumns"`
<details><summary>Réponse</summary>

**A.** `rescue` ne fait jamais évoluer le schéma, n'échoue pas, et range les champs inconnus dans `_rescued_data` : rien n'est perdu.
- B : ajoute la colonne (le schéma change) et le stream échoue avec `UnknownFieldException` avant de repartir.
- C : les nouvelles colonnes sont ignorées → perte de données.
- D : le stream s'arrête jusqu'à intervention manuelle.
</details>

**Q6.** *(Obj. : streaming table vs materialized view)*
In a serverless pipeline, `silver_orders_enriched` is a streaming table that joins the orders stream with the `customers` dimension. When a customer's segment changes, dashboards must show the new segment on all of that customer's orders, including old ones. Hourly freshness is acceptable and cost matters. What should the engineer do?
- A. Keep the streaming table and schedule a full refresh every hour.
- B. Define `orders_enriched` as a materialized view that performs the join, refreshed hourly.
- C. Add a watermark on the orders stream so the join is recomputed when the dimension changes.
- D. Define the join as a temporary view in the pipeline and point dashboards to it.
<details><summary>Réponse</summary>

**B.** Une jointure stream-static dans une streaming table n'est pas recalculée quand la dimension change. Une materialized view recalcule la jointure et, en serverless, se rafraîchit de façon incrémentale quand c'est possible.
- A : un full refresh horaire retraite toute la source et vide les checkpoints : coûteux et risqué.
- C : le watermark borne l'état, il ne déclenche aucun recalcul des lignes déjà émises.
- D : une vue temporaire n'est pas persistée et n'est utilisable que dans le pipeline, pas par des dashboards.
</details>

**Q7.** *(Obj. : AUTO CDC, SCD Type 1/2)*
```python
dp.create_streaming_table("dim_customer")
dp.create_auto_cdc_flow(
    target="dim_customer", source="customers_cdc", keys=["customer_id"],
    sequence_by=col("event_ts"), stored_as_scd_type=2,
    track_history_column_list=["city"])
```
Customer 42 currently has one active row. A new event with a later `event_ts` changes only their `email`. What happens in `dim_customer`?
- A. The current row is closed (`__END_AT` set) and a new version is inserted.
- B. The event is discarded because `email` is not tracked.
- C. The update fails because every changed column must appear in `track_history_column_list`.
- D. The active row (`__END_AT IS NULL`) is updated in place with the new email; no new version is created.
<details><summary>Réponse</summary>

**D.** Avec `track_history_column_list`, seules les colonnes listées créent une nouvelle version SCD 2. Les autres colonnes sont mises à jour sur la version courante.
- A : ce serait le comportement si `email` était historisée (ou sans liste, où toutes les colonnes le sont).
- B : la valeur n'est pas ignorée, elle est appliquée sans historique.
- C : aucune contrainte de ce type, la liste sert justement à limiter l'historique.
</details>

**Q8.** *(Obj. : Structured Streaming vs Spark Declarative Pipelines)*
A team must sessionize clickstream events per user: keep several custom state variables per user, emit a session when a 30-minute inactivity timer fires, and expire state with a TTL. They also require explicit control over the checkpoint location, trigger and query lifecycle. Which approach fits best?
- A. A materialized view grouping clicks by user and 30-minute windows.
- B. An AUTO CDC flow with `stored_as_scd_type=2` keyed on user ID.
- C. A Structured Streaming query using `transformWithState`, run as a Lakeflow Job task.
- D. A pipeline streaming table using `dropDuplicatesWithinWatermark` on user ID.
<details><summary>Réponse</summary>

**C.** `transformWithState` offre plusieurs variables d'état, des timers et un TTL. Structured Streaming donne le contrôle explicite du checkpoint, du trigger et du cycle de vie demandé.
- A : une MV n'est pas faite pour un état custom à faible latence, et des fenêtres fixes ne sont pas des sessions par inactivité.
- B : AUTO CDC applique des changements de lignes, ce n'est pas un moteur d'état arbitraire.
- D : déduplique des événements, ne construit pas de sessions.
</details>

**Q9.** *(Obj. : Lakeflow Jobs control flow, If/Else and For Each)*
`check_new_files` is an If/else condition task that depends on `list_tables`, which calls `dbutils.jobs.taskValues.set(key="tables", value=[{"name": "orders"}, {"name": "items"}, ...])`.
```yaml
- task_key: load_tables
  depends_on:
    - { task_key: check_new_files, outcome: "true" }
  for_each_task:
    inputs: "{{tasks.list_tables.values.tables}}"
    concurrency: 4
    task:
      task_key: load_one
      notebook_task:
        notebook_path: ../src/load.py
        base_parameters: { table: "{{input.name}}" }
```
Which statement is true?
- A. `load_one` runs exactly 4 times, once per concurrency slot.
- B. When the condition is true, `load_one` runs once per array element, at most 4 at a time, each receiving the element's `name` field.
- C. The nested task could be replaced by another `for_each_task` to iterate over partitions of each table.
- D. `check_new_files` must be a notebook that returns a boolean through `dbutils.notebook.exit()`.
<details><summary>Réponse</summary>

**B.** For each itère sur chaque élément du tableau (ici fourni par une task value), `concurrency` limite le parallélisme, `{{input.name}}` lit le champ de l'objet courant, et `outcome: "true"` rattache la tâche à la branche vraie.
- A : `concurrency` = parallélisme max, pas nombre d'itérations.
- C : un For each ne peut pas contenir un autre For each.
- D : une tâche If/else compare deux opérandes, elle n'exécute pas de notebook.
</details>

**Q10.** *(Obj. : compute and configuration — serverless performance mode, auto-optimization)*
A nightly serverless job has a 3-hour window and a tight budget. One of its tasks calls an external billing API that charges customers and is not idempotent. Which configuration is most appropriate?
- A. Keep performance-optimized mode and raise the task's maximum retries to 3.
- B. Move to a classic job cluster with an init script that disables retries.
- C. Use standard performance mode and enable high memory on the API task.
- D. Use standard performance mode (`performance_target: STANDARD`) and disable serverless auto-optimization in the API task's retry policy.
<details><summary>Réponse</summary>

**D.** Standard démarre plus lentement (4–6 min) mais consomme moins de DBU, ce qui convient à une fenêtre de 3 h. Désactiver l'auto-optimisation empêche les retries automatiques qui factureraient deux fois.
- A : plus cher, et plus de retries = plus de risque de double facturation.
- B : abandonne le serverless sans raison. Les retries se règlent sur la tâche, pas par init script.
- C : high memory augmente les DBU, est réservé aux tâches notebook et ne règle pas les retries.
</details>

**Q11.** *(Obj. : unit tests with assertDataFrameEqual / DataFrame.transform)*
```python
actual = spark.createDataFrame([(2, 0.1 + 0.2), (1, 1.0)], "id int, v double")
expected = spark.createDataFrame([(1, 1.0), (2, 0.3)], "id int, v double")
assertDataFrameEqual(actual, expected)
```
What is the result?
- A. The assertion passes: row order is ignored by default and `0.30000000000000004` is within the default relative tolerance.
- B. The assertion fails because rows are in a different order.
- C. The assertion fails because floating-point values are compared exactly.
- D. The assertion raises an error because `checkRowOrder=True` is required when both inputs are DataFrames.
<details><summary>Réponse</summary>

**A.** `checkRowOrder=False` par défaut, et les doubles sont comparés avec `rtol=1e-5` / `atol=1e-8`.
- B : il faudrait passer `checkRowOrder=True` pour que l'ordre compte.
- C : les tolérances s'appliquent par défaut.
- D : aucun paramètre n'est obligatoire, `checkRowOrder` vaut `False` par défaut.
</details>

**Q12.** *(Obj. : stateful Structured Streaming — output modes, foreachBatch, checkpoints)*
```python
(events.withWatermark("ts", "10 minutes")
   .groupBy(window("ts", "5 minutes"), "store").count()
   .writeStream.outputMode("update")
   .option("checkpointLocation", chk)
   .trigger(availableNow=True)
   .toTable("main.gold.store_counts"))
```
The query fails. Dashboards must see partial counts updated on every run (not only after a window closes), state must stay bounded, and restarts must not double-count. What should the engineer do?
- A. Switch to `outputMode("complete")` and keep the watermark.
- B. Remove the watermark so that update mode is accepted.
- C. Keep update mode and write with `foreachBatch`, merging each micro-batch into the table on `(window, store)` with `WHEN MATCHED THEN UPDATE SET *`.
- D. Replace `availableNow` with `trigger(processingTime="1 minute")`.
<details><summary>Réponse</summary>

**C.** Le sink Delta ne supporte pas `update`. `foreachBatch` + `MERGE` applique les compteurs mis à jour de chaque lot. Un MERGE qui écrase par clé est idempotent en cas de rejeu, le watermark borne l'état et le checkpoint assure la reprise.
- A : complete fonctionne sur Delta mais réécrit tout le résultat et ne purge jamais l'état.
- B : le problème vient du sink, pas du watermark. Sans watermark, l'état devient non borné.
- D : le trigger n'a rien à voir avec le mode de sortie, et `processingTime` n'est pas supporté en serverless.
</details>

**Q13.** *(Obj. : create and automate ETL workloads using Lakeflow Jobs)*
A partner drops CSV files at irregular times into a Unity Catalog volume. Today a job runs every 5 minutes on a schedule, lists the folder and often starts runs that find nothing. The team wants runs to start only when new files land, at most once every 15 minutes, and each file to be processed exactly once. What should the engineer configure?
- A. A continuous trigger on the job, with a job parameter override that passes the new file names.
- B. A file arrival trigger on the volume path with *Minimum time between triggers* = 900 seconds, and a task that reads the files with Auto Loader using `trigger(availableNow=True)`.
- C. A table update trigger on the volume, with *Wait after last change* = 900 seconds.
- D. Keep the 5-minute schedule and add an If/else task that checks `dbutils.fs.ls` before running the notebook.
<details><summary>Réponse</summary>

**B.** Le **file arrival trigger** surveille un volume UC ou une external location (environ une fois par minute) et ne lance un run que s'il y a de nouveaux fichiers. *Minimum time between triggers* = 900 s limite à un run par 15 min. Auto Loader en `availableNow` garantit le traitement exactly-once (la doc recommande ce couple).
- A : un trigger continuous relance un run dès que le précédent finit, même sans fichier, et n'accepte pas d'override de paramètres.
- C : le table update trigger surveille des **tables** (Delta, Iceberg, MV, ST, vues…), pas des fichiers d'un volume.
- D : on garde des runs inutiles toutes les 5 minutes, et le listing manuel ne garantit pas l'exactly-once.
</details>

**Q14.** *(Obj. : production-ready pipelines with Lakeflow Pipelines)*
A Lakeflow pipeline refreshes gold materialized views. The business needs data refreshed once per hour, at minimal cost. The pipeline is currently set to continuous mode with `pipelines.trigger.interval = 1 hour`, and its cluster runs 24/7. What should the engineer change?
- A. Lower `pipelines.trigger.interval` to 5 seconds so updates finish faster.
- B. Keep continuous mode but enable development mode to reuse the cluster.
- C. Switch the pipeline to triggered mode and run it from a job with an hourly schedule.
- D. Switch every materialized view to a streaming table.
<details><summary>Réponse</summary>

**C.** En mode **triggered** (le défaut), le pipeline traite les données disponibles puis s'arrête : le compute n'est payé que pendant l'update. Un job planifié toutes les heures le lance (et apporte retries et restart automatiques). Le mode continuous garde un cluster toujours allumé.
- A : réduire l'intervalle augmente la fréquence de calcul, donc le coût.
- B : le comportement « debug » (réutilisation du cluster, retries désactivés) concerne les runs manuels, pas la production, et ne coupe pas le compute continu.
- D : une MV gold reflète les corrections amont ; la remplacer par une ST change la sémantique sans résoudre le coût du compute continu.
</details>

## Auto-test
1. A gold aggregate must reflect late updates to past days. Streaming table or materialized view?
<details><summary>Réponse</summary>Materialized view : elle maintient le résultat complet et reflète les changements tardifs au refresh (incrémentalement en serverless, recalcul complet sur classic). La streaming table ne traite que les nouvelles lignes ajoutées.</details>

2. Which AUTO CDC clause handles out-of-order change events?
<details><summary>Réponse</summary><code>SEQUENCE BY</code> (Python : <code>sequence_by</code>). La colonne doit être triable et jamais NULL. Plusieurs colonnes : un <code>struct()</code>.</details>

3. A serverless job writes to an external non-idempotent API. What setting should you change?
<details><summary>Réponse</summary>Décocher <i>Enable serverless auto-optimization (may include additional retries)</i> dans la Retry Policy de la tâche (API : <code>disable_auto_optimization</code>).</details>

4. You need to upsert each micro-batch of a stream into a Delta table. Which API?
<details><summary>Réponse</summary><code>foreachBatch</code> avec un <code>MERGE INTO</code> dans la fonction. <code>foreachBatch</code> est at-least-once : le MERGE doit être idempotent (écrasement par clé, lot dédupliqué). Pour un append dans <code>foreachBatch</code>, utiliser <code>txnAppId</code> + <code>txnVersion</code> = <code>batch_id</code>.</details>

5. A Job must run the same notebook for 30 tables, 5 at a time. How?
<details><summary>Réponse</summary>Une tâche For each avec un tableau JSON des tables en entrée (paramètre de job ou task value), <code>concurrency</code> = 5, et <code>{{input}}</code> passé en paramètre au notebook. Pas de For each imbriqué.</details>

## Sources
- https://docs.databricks.com/aws/en/ldp/developer/python-ref — module `pyspark.pipelines`, liste des décorateurs/fonctions
- https://docs.databricks.com/aws/en/ldp/developer/ldp-python-ref-table — paramètres de `@dp.table`
- https://docs.databricks.com/aws/en/ldp/developer/ldp-python-ref-apply-changes — signature `create_auto_cdc_flow`
- https://docs.databricks.com/aws/en/ldp/developer/ldp-sql-ref-apply-changes-into — syntaxe SQL AUTO CDC
- https://docs.databricks.com/aws/en/ldp/cdc — limites AUTO CDC, SCD 2, FROM SNAPSHOT, éditions
- https://docs.databricks.com/aws/en/ldp/streaming-tables — streaming tables, jointures, full refresh
- https://docs.databricks.com/aws/en/ldp/materialized-views — MV, refresh incrémental serverless
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-materialized-view-refresh-policy — `REFRESH POLICY`
- https://docs.databricks.com/aws/en/ldp/concepts — vues vs MV vs ST
- https://docs.databricks.com/aws/en/ldp/updates — modes de run, retries, full refresh
- https://docs.databricks.com/aws/en/ldp/for-each-batch — `foreach_batch_sink` (Public Preview)
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema — modes d'évolution de schéma Auto Loader
- https://docs.databricks.com/aws/en/dev-tools/bundles/templates — templates `bundle init`
- https://docs.databricks.com/aws/en/dev-tools/bundles/python-wheel — artefact wheel, `python_wheel_task`
- https://docs.databricks.com/aws/en/dev-tools/bundles/resource-examples — job serverless `environments`, pipeline `environment`
- https://docs.databricks.com/aws/en/dev-tools/bundles/library-dependencies — dépendances dans les bundles
- https://docs.databricks.com/aws/en/compute/serverless/dependencies — environnements serverless, conflits, high memory
- https://docs.databricks.com/aws/en/compute/serverless/limitations — limites serverless (triggers, UDF, caches)
- https://docs.databricks.com/aws/en/compute/serverless/performance-modes — performance mode
- https://docs.databricks.com/aws/en/jobs/run-serverless-jobs — auto-optimisation, high memory, performance mode
- https://docs.databricks.com/aws/en/jobs/for-each — tâche For each
- https://docs.databricks.com/aws/en/jobs/if-else — tâche If/else
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/jobs-commands — commandes `databricks jobs`
- https://docs.databricks.com/aws/en/udf/ — comparatif des UDF
- https://docs.databricks.com/aws/en/udf/unity-catalog — UC Python UDF, `ENVIRONMENT`, privilèges
- https://docs.databricks.com/aws/en/udf/python-batch-udf — batch UC Python UDF
- https://raw.githubusercontent.com/apache/spark/master/python/pyspark/testing/utils.py — signatures `assertDataFrameEqual` / `assertSchemaEqual`
- https://docs.databricks.com/aws/en/structured-streaming/output-mode — modes de sortie, sink Delta
- https://docs.databricks.com/aws/en/structured-streaming/foreach — `foreachBatch`, `txnAppId` / `txnVersion`
- https://docs.databricks.com/aws/en/structured-streaming/watermarks — watermarks, jointures, `dropDuplicatesWithinWatermark`
- https://docs.databricks.com/aws/en/structured-streaming/checkpoints — contenu du checkpoint, changements autorisés
- https://docs.databricks.com/aws/en/stateful-applications/ — `transformWithState`
- https://docs.databricks.com/aws/en/jobs/triggers — types de triggers, 5 par job, 12 000 par workspace, continuous
- https://docs.databricks.com/aws/en/jobs/file-arrival-triggers — file arrival : file events, limites 50 jobs / 10 000 fichiers, options
- https://docs.databricks.com/aws/en/jobs/trigger-table-update — table update : 25 tables, Any/All, paramètres dynamiques
- https://docs.databricks.com/aws/en/jobs/configure-job — max concurrent runs, queue 48 h, timeout, tags
- https://docs.databricks.com/aws/en/ldp/pipeline-mode — triggered vs continuous, real-time mode
- https://docs.databricks.com/aws/en/ldp/properties — `pipelines.trigger.interval`, `pipelines.reset.allowed`
- https://docs.databricks.com/aws/en/admin/usage/budget-policies — serverless usage policies
