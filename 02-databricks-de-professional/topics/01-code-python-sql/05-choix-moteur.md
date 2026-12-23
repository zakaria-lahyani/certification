# Structured Streaming ou Spark Declarative Pipelines — Databricks DE Professional
> Fiche détaillée du sujet « Choix moteur » de la mind map de [01 — Code Python & SQL](../01-code-python-sql.md). Section(s) du guide officiel : **Section 1 — Developing Code for Data Processing using Python and SQL**, objectif « Choose between Spark Structured Streaming and Apache Spark™ Declarative Pipelines for scalable ETL given operational constraints ».

## L'essentiel en 5 lignes
- Principe : même moteur, deux styles. SDP déclare le résultat et gère l'exploitation ; Structured Streaming donne le contrôle explicite de tout.
- Lakeflow Spark Declarative Pipelines ajoute à Apache SDP open source : AUTO CDC, expectations gérées, event log, MV incrémentales serverless.
- Énoncé « minimum de code, qualité et CDC gérés, équipe SQL » → **SDP**.
- Énoncé « checkpoint et trigger explicites, sink arbitraire, code Spark existant » → **Structured Streaming dans un Job**.
- Mêmes watermarks, mêmes sémantiques d'état, mêmes limites serverless : `availableNow` oui, `processingTime` non.

## SDP : le déclaratif géré
- **Spark Declarative Pipelines (SDP)** = moteur déclaratif open source (ex-DLT). Sur Databricks : **Lakeflow Spark Declarative Pipelines** (« Lakeflow Pipelines »), avec serverless géré en plus.
- **Structured Streaming** = API impérative : on écrit la requête, on choisit checkpoint, trigger et sink, on gère cycle de vie et redémarrages (via un Job).
- Une streaming table est une requête Structured Streaming gérée : le moteur sous-jacent est le même.

### Ce que le moteur gère à ta place

| Responsabilité | En SDP (Lakeflow Pipelines) | En Structured Streaming (Job) |
|---|---|---|
| Ordre d'exécution | **DAG inféré** des dépendances entre datasets | Ordonnancement manuel (tâches de job) |
| Checkpoints | Gérés, un par flow, invisibles | `checkpointLocation` à choisir, un par requête |
| Schéma Auto Loader | `schemaLocation` géré | `cloudFiles.schemaLocation` obligatoire |
| Retries / restart | Automatiques pour les runs job / API / continus | Retries de tâche du job à configurer |
| Infra | Serverless recommandé, autoscaling géré | Cluster ou serverless de la tâche |
| Qualité | `@dp.expect*`, métriques dans l'event log | Code maison (filtres, DLQ) |
| CDC / SCD | `AUTO CDC`, `STORED AS SCD TYPE 1/2` | `foreachBatch` + `MERGE` à écrire et à rendre idempotent |
| Lineage / observabilité | Graphe, event log, lineage UC | Query listener, métriques de la requête |
| Agrégats incrémentaux corrects | **Materialized views** incrémentales (serverless) | Agrégats streaming avec état + watermark |
| Full refresh / backfill | Bouton, sélection, `once=True` | Nouveau checkpoint + code de backfill |

### Forces typiques
- ETL médaillon déclaratif (bronze ST → silver ST → gold MV) avec très peu de code, en SQL ou en Python.
- Équipe orientée SQL : `CREATE OR REFRESH STREAMING TABLE` / `MATERIALIZED VIEW`.
- Exigence de **qualité tracée** (expectations, quarantaine) et de **CDC SCD 2** sans code de merge.
- Sinks gérés : `dp.create_sink` (Kafka, Event Hubs, Delta externe) ; `@dp.foreach_batch_sink` (**Public Preview**) pour une logique par micro-batch.
- Modes d'exécution : triggered (défaut, coût minimal), continu, real-time mode (`"continuous": true` + `"pipelines.trigger": "RealTime"`).

### Limites à connaître
- Une table appartient à **une seule** pipeline ; pas de `CLONE` sur ST / MV.
- Contrôle limité sur le checkpoint (pas de chemin choisi ; reset via full refresh ou `reset_checkpoint_selection`).
- État personnalisé avancé (timers, TTL, plusieurs variables d'état par clé) : pas d'opérateur déclaratif ; `transformWithState` s'utilise dans un **flow Python** du pipeline, mais checkpoint et cycle de vie restent gérés par le pipeline.
- `pipelines.trigger.interval` uniquement en mode continu.
- Éditions sur classic : **Core** = ingestion streaming ; **Pro** = Core + CDC (AUTO CDC) ; **Advanced** (défaut) = Pro + expectations. Serverless = toutes les fonctionnalités.

## Structured Streaming : le contrôle explicite
### Quand c'est la bonne réponse

| Besoin | Pourquoi Structured Streaming |
|---|---|
| État arbitraire (sessions par inactivité, timers, TTL) **avec** contrôle du checkpoint et du cycle de vie | **`transformWithState`** (DBR 16.2+) dans une requête dont on maîtrise tout |
| Contrôle explicite du checkpoint, du trigger, du cycle de vie | `checkpointLocation`, `.trigger(...)`, `query.stop()`, `awaitTermination()` |
| Sink non géré (API REST, base externe, plusieurs tables par lot) | `foreachBatch` / `foreach` |
| Code Spark streaming existant à migrer tel quel | Pas de réécriture déclarative |
| Options fines par requête | `multipleWatermarkPolicy`, `maxOffsetsPerTrigger`, source evolution (DBR 18.2+) |
| Pipeline partagé entre plusieurs propriétaires de tables | Pas de contrainte « une table = une pipeline » |

### `transformWithState` en bref

| Point | Règle |
|---|---|
| Versions | DBR **16.2+** ; standard access mode : Python 16.3+, Scala 17.3 LTS+ ; serverless : **environment version ≥ 4** |
| API | PySpark : `transformWithState` (lignes) et `transformWithStateInPandas` ; Scala : `transformWithState` seulement |
| State store | **RocksDB** par défaut dès **DBR 17.3 LTS** (avant : à configurer, recommandé) |
| Types d'état | `ValueState`, `ListState`, `MapState` |
| Timers | `handleExpiredTimer`, déclenché même sans nouvelle ligne pour la clé |
| TTL | Par valeur, réinitialisé à la mise à jour ; non supporté en `EventTime` |
| Time modes | `ProcessingTime`, `EventTime` (watermark), `NoTime` |
| Remplace | `mapGroupsWithState` / `flatMapGroupsWithState` |
| Real-time mode | `transformWithState` (pas la version Pandas), DBR 17.3 LTS+ |
| Lecture de l'état | Reader `statestore` (batch, debug) |
| Dans un pipeline | Utilisable dans un flow Python de Lakeflow Pipelines (traitement asynchrone : canal PREVIEW) |

```python
from pyspark.sql.streaming import StatefulProcessor, StatefulProcessorHandle
from pyspark.sql.types import StructType, StructField, TimestampType, LongType
import pandas as pd

class Sessionizer(StatefulProcessor):
    def init(self, handle: StatefulProcessorHandle) -> None:
        self.handle = handle
        self.count = handle.getValueState("count", StructType([StructField("c", LongType())]))

    def handleInputRows(self, key, rows, timerValues):
        n = self.count.get()[0] if self.count.exists() else 0
        for pdf in rows:
            n += len(pdf)
        self.count.update((n,))
        # (ré)arme un timer d'inactivité de 30 min
        self.handle.registerTimer(timerValues.getCurrentProcessingTimeInMs() + 30 * 60 * 1000)
        return iter([])

    def handleExpiredTimer(self, key, timerValues, expiredTimerInfo):
        n = self.count.get()[0]
        self.count.clear()
        yield pd.DataFrame({"user_id": [key[0]], "clicks": [n]})

    def close(self) -> None:
        pass

(clicks.groupBy("user_id")
   .transformWithStateInPandas(Sessionizer(),
        outputStructType="user_id string, clicks long",
        outputMode="Append", timeMode="ProcessingTime")
   .writeStream.option("checkpointLocation", "/Volumes/main/chk/vol/sessions")
   .trigger(availableNow=True)
   .toTable("main.silver.sessions"))
```
- Esquisse pédagogique : se reporter à la doc `transformWithState` de la version cible pour la signature exacte de `handleInputRows` / `handleExpiredTimer`.

### Ce que tu dois gérer toi-même
- Un **checkpoint par requête** dans un volume UC, jamais partagé, jamais supprimé à la légère.
- Idempotence de `foreachBatch` (at-least-once) : `txnAppId` / `txnVersion` ou `MERGE` par clé.
- Évolution du code compatible avec le checkpoint (pas de changement d'opérateur à état).
- Orchestration : tâche de Job (retries, `availableNow` planifié, ou job **continuous** pour un stream permanent).
- Détail des sémantiques : [09 — Streaming avec état](09-streaming-etat.md).

## Même besoin, deux implémentations
Besoin : ingérer des fichiers JSON, dédupliquer, maintenir une table clients SCD 1 à partir d'un flux CDC.

**Lakeflow Pipelines (déclaratif)**
```python
from pyspark import pipelines as dp
from pyspark.sql.functions import col, expr

@dp.table
@dp.expect_or_drop("valid_id", "customer_id IS NOT NULL")
def customers_cdc_bronze():
    return (spark.readStream.format("cloudFiles")
            .option("cloudFiles.format", "json")
            .load("/Volumes/main/raw/customers_cdc"))

dp.create_streaming_table("customers")
dp.create_auto_cdc_flow(target="customers", source="customers_cdc_bronze",
    keys=["customer_id"], sequence_by=col("event_ts"),
    apply_as_deletes=expr("op = 'DELETE'"), except_column_list=["op"])
```

**Structured Streaming (impératif, dans une tâche de job)**
```python
from pyspark.sql import functions as F, Window

def apply_cdc(batch_df, batch_id):
    w = Window.partitionBy("customer_id").orderBy(F.col("event_ts").desc())
    latest = (batch_df.where("customer_id IS NOT NULL")
              .withColumn("rn", F.row_number().over(w)).where("rn = 1").drop("rn"))
    latest.createOrReplaceTempView("latest")
    batch_df.sparkSession.sql("""
      MERGE INTO main.silver.customers t USING latest s ON t.customer_id = s.customer_id
      WHEN MATCHED AND s.op = 'DELETE' THEN DELETE
      WHEN MATCHED AND s.event_ts > t.event_ts THEN UPDATE SET *
      WHEN NOT MATCHED AND s.op != 'DELETE' THEN INSERT *""")

(spark.readStream.format("cloudFiles").option("cloudFiles.format", "json")
   .option("cloudFiles.schemaLocation", "/Volumes/main/chk/vol/customers_schema")
   .load("/Volumes/main/raw/customers_cdc")
   .writeStream.foreachBatch(apply_cdc)
   .option("checkpointLocation", "/Volumes/main/chk/vol/customers_cdc")
   .trigger(availableNow=True).start())
```
- La version impérative doit gérer **à la main** : l'ordre hors séquence (`s.event_ts > t.event_ts`), les doublons dans un lot, les suppressions, le schéma, le checkpoint, l'idempotence, et elle ne trace pas la qualité. La table cible doit aussi exister avec la colonne `op` (simplification de l'exemple).
- La version déclarative obtient tout cela d'AUTO CDC, des expectations et du pipeline ; en contrepartie, moins de contrôle sur l'exécution.

## Contraintes opérationnelles qui tranchent

| Contrainte de l'énoncé | Moteur | Raison |
|---|---|---|
| « Équipe SQL, le moins de code possible » | SDP | `CREATE OR REFRESH STREAMING TABLE` |
| « Données de qualité suivies et mesurées » | SDP | Expectations + event log |
| « SCD Type 2 sur un flux CDC » | SDP | AUTO CDC |
| « Agrégat gold toujours exact malgré corrections tardives » | SDP (MV) | Recalcul incrémental |
| « Sessionisation avec timer d'inactivité et TTL, checkpoint maîtrisé » | Structured Streaming | `transformWithState` + contrôle explicite |
| « Choisir où est le checkpoint et quand arrêter la requête » | Structured Streaming | Contrôle explicite |
| « Appeler une API externe par micro-batch » | Structured Streaming (`foreachBatch`) ou SDP `foreach_batch_sink` (Preview) | Code arbitraire |
| « Écrire vers Kafka depuis le pipeline » | SDP (`create_sink`) ou Structured Streaming | Les deux |
| « Latence milliseconde » | Real-time mode (SDP ou Structured Streaming) | Trigger Real-time |
| « Migrer 50 jobs streaming Spark existants sans réécriture » | Structured Streaming | Code inchangé |
| « Pipeline portable hors Databricks (Spark open source) » | Apache SDP sans AUTO CDC ni MV incrémentale serverless | Fonctionnalités Databricks-only |

## Points communs à ne pas oublier
- Serverless (job ou pipeline) : triggers `availableNow` (recommandé) ou `once` (déprécié) ; **pas** de `processingTime` ni de continuous trigger pour une requête dans un job serverless (`INFINITE_STREAMING_TRIGGER_NOT_SUPPORTED`). Le mode continu des pipelines est un réglage du pipeline, pas un trigger de requête.
- Même sink Delta : append et complete, **pas update** (upsert = `foreachBatch` + `MERGE` ou AUTO CDC).
- Mêmes watermarks : état borné, données en retard au-delà du seuil non garanties.
- Coût : un pipeline **triggered** lancé par un job planifié est généralement moins cher qu'un stream permanent ; un continu (pipeline ou job continuous) garde le compute allumé.

## Tableaux de comparaison / de décision

| Critère | Lakeflow SDP | Structured Streaming (Job) |
|---|---|---|
| Style | Déclaratif (quoi) | Impératif (comment) |
| Langages | SQL, Python | Python, Scala, SQL (via `spark.sql`) |
| Checkpoint | Géré | Explicite |
| DAG multi-tables | Automatique | Tâches de job |
| CDC SCD 1/2 | AUTO CDC | `foreachBatch` + `MERGE` |
| Qualité | Expectations | Code maison |
| État custom | `transformWithState` dans un flow Python (checkpoint géré) | `transformWithState`, contrôle complet |
| Sinks | Tables gérées, `create_sink`, `foreach_batch_sink` (Preview) | Tout sink, `foreachBatch`, `foreach` |
| Agrégats exacts sur historique | MV incrémentale | État + watermark, ou recalcul batch |
| Opérations | Full refresh, refresh selection, event log | À construire |

## Pièges d'examen
- Choisir Structured Streaming « parce que c'est plus performant » : le moteur est le même ; le choix porte sur le contrôle vs la gestion.
- Croire que SDP interdit l'état custom : `transformWithState` s'utilise aussi dans un flow Python de pipeline. Structured Streaming reste la réponse quand l'énoncé exige de maîtriser checkpoint, trigger et cycle de vie.
- AUTO CDC sur une pipeline classic en édition Core, ou expectations hors édition Advanced : refusé.
- Choisir AUTO CDC dans un projet Apache Spark open source : Databricks uniquement.
- Croire qu'un pipeline donne le choix du chemin de checkpoint : non, géré.
- `processingTime` dans un job serverless : refusé.
- `mapGroupsWithState` comme réponse « moderne » : remplacé par `transformWithState`.
- Mode complete pour « garder tout l'état » : l'état n'est jamais purgé (même avec un watermark). Bonne réponse : watermark + `append` (ou `foreachBatch` + `MERGE` pour des mises à jour) en Structured Streaming, ou une **materialized view** si on passe au déclaratif.
- Pipeline continu pour un besoin horaire : triggered + job planifié.

## Questions flash
1. Quel est le nom Databricks du moteur déclaratif open source Spark Declarative Pipelines ?
<details><summary>Réponse</summary>

Lakeflow Spark Declarative Pipelines (Lakeflow Pipelines), ex-Delta Live Tables.
</details>

2. Quelles fonctionnalités de Lakeflow Pipelines n'existent pas dans Apache SDP open source ?
<details><summary>Réponse</summary>

AUTO CDC / AUTO CDC FROM SNAPSHOT (et les fonctionnalités gérées Databricks : refresh incrémental serverless des MV, event log Databricks).
</details>

3. Quelle API pour un état custom avec timers et TTL ?
<details><summary>Réponse</summary>

`transformWithState` (PySpark : aussi `transformWithStateInPandas`), DBR 16.2+, serverless environment version ≥ 4.
</details>

4. Quels types d'état propose `transformWithState` ?
<details><summary>Réponse</summary>

`ValueState`, `ListState`, `MapState`.
</details>

5. Quel state store par défaut à partir de DBR 17.3 LTS ?
<details><summary>Réponse</summary>

RocksDB.
</details>

6. Une équipe SQL veut ingérer des fichiers, appliquer des règles de qualité et un SCD 2 avec le minimum de code. Quel moteur ?
<details><summary>Réponse</summary>

Lakeflow Pipelines : streaming table Auto Loader, expectations, AUTO CDC `STORED AS SCD TYPE 2`.
</details>

7. Une requête doit écrire chaque micro-batch dans une API externe et trois tables. Quel outil ?
<details><summary>Réponse</summary>

`foreachBatch` dans Structured Streaming (en rendant les écritures idempotentes) ; dans un pipeline, `foreach_batch_sink` existe en Public Preview.
</details>

8. Quels triggers sont autorisés pour une requête streaming sur serverless ?
<details><summary>Réponse</summary>

`availableNow` (recommandé) et `once` (déprécié). Pas `processingTime` ni continuous.
</details>

9. Qu'est-ce qui distingue `handleExpiredTimer` de `handleInputRows` ?
<details><summary>Réponse</summary>

`handleInputRows` ne s'exécute que si la clé a des lignes dans le micro-batch ; un timer expiré se déclenche même sans nouvelle ligne pour la clé.
</details>

## Sources
- https://docs.databricks.com/aws/en/ldp/ — Lakeflow Spark Declarative Pipelines, concepts
- https://docs.databricks.com/aws/en/ldp/cdc — AUTO CDC non supporté par Apache Spark Declarative Pipelines
- https://docs.databricks.com/aws/en/ldp/pipeline-mode — triggered / continu / real-time mode, job continu
- https://docs.databricks.com/aws/en/ldp/for-each-batch — `foreach_batch_sink` (Public Preview)
- https://docs.databricks.com/aws/en/stateful-applications/ — `transformWithState` : versions, API, RocksDB, types d'état, timers, TTL, usage dans Lakeflow Pipelines
- https://docs.databricks.com/aws/en/ldp/configure-pipeline — éditions Core / Pro / Advanced
- https://docs.databricks.com/aws/en/structured-streaming/checkpoints — checkpoint par requête, changements autorisés, source evolution DBR 18.2
- https://docs.databricks.com/aws/en/structured-streaming/output-mode — sink Delta append / complete
- https://docs.databricks.com/aws/en/compute/serverless/limitations — triggers serverless, `INFINITE_STREAMING_TRIGGER_NOT_SUPPORTED`
