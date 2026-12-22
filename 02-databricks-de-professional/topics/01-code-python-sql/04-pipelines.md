# Lakeflow Pipelines en production : Auto Loader, ST, MV, AUTO CDC — Databricks DE Professional
> Fiche détaillée du sujet « Pipelines » de la mind map de [01 — Code Python & SQL](../01-code-python-sql.md). Section(s) du guide officiel : **Section 1 — Developing Code for Data Processing using Python and SQL**, objectifs « Create production-ready data pipelines for streaming data using Lakeflow Pipelines and Auto Loader », « Choose between a streaming table and a materialized view for a given latency, cost, and refresh requirement » et « Implement CDC pipelines using AUTO CDC APIs (formerly APPLY CHANGES) … SCD Type 1 and Type 2 via stored_as_scd_type ».

## L'essentiel en 5 lignes
- Principe : on déclare les tables voulues ; le pipeline calcule l'ordre, les checkpoints, les retries et l'infrastructure.
- `from pyspark import pipelines as dp` : `@dp.table` sur une lecture streaming = streaming table, `@dp.materialized_view` = MV. `import dlt` = ancien module.
- Auto Loader : `addNewColumns` échoue puis repart, `rescue` ne s'arrête jamais (`_rescued_data`), `none` ignore les nouvelles colonnes.
- Streaming table : source append-only, chaque ligne traitée une fois. Materialized view : toujours correcte, incrémentale **seulement en serverless**.
- AUTO CDC : `KEYS` + `SEQUENCE BY` (jamais NULL) + `STORED AS SCD TYPE 1|2`, défaut 1. Version courante SCD 2 : `__END_AT IS NULL`.

## Le modèle déclaratif en bref

| Objet | Python | SQL | Persisté | Visible hors pipeline |
|---|---|---|---|---|
| Streaming table | `@dp.table` sur `readStream` / `dp.create_streaming_table()` | `CREATE OR REFRESH STREAMING TABLE` | Oui | Oui |
| Materialized view | `@dp.materialized_view` | `CREATE OR REFRESH MATERIALIZED VIEW` | Oui | Oui |
| Vue temporaire | `@dp.temporary_view` | `CREATE TEMPORARY VIEW` | Non | Non |
| Table privée | `@dp.table(private=True)` (ex-`temporary`) | `CREATE [OR REFRESH] PRIVATE STREAMING TABLE` / `PRIVATE MATERIALIZED VIEW` | Oui (durée de vie du pipeline) | Non publiée |
| Flow d'append | `@dp.append_flow(target=...)` | `CREATE FLOW ... AS INSERT INTO ... BY NAME` | — | — |
| Sink externe | `dp.create_sink` + `@dp.append_flow`, `@dp.foreach_batch_sink` (Public Preview) | — | Kafka, Event Hubs, Delta externe | — |

### Paramètres de `@dp.table`

| Paramètre | Défaut / note |
|---|---|
| `name` | Nom de la fonction |
| `comment`, `table_properties`, `spark_conf` | — |
| `path` | Emplacement managé du schéma |
| `format` | `"delta"` (défaut) ou `"iceberg"` (**Beta**), non modifiable après création |
| `partition_cols` | Non supporté pour Iceberg → `cluster_by` |
| `cluster_by` / `cluster_by_auto` | Liquid clustering manuel / automatique (`False` par défaut) |
| `schema` | DDL ou `StructType` complet |
| `override_schema` | **Beta**, partiel, exclusif avec `schema` |
| `row_filter` | **Public Preview** |
| `private` | `False` ; `True` = non publiée au metastore |
| `replace_using` + `sequence_by` | Flow REPLACE USING (source streaming) |

## Auto Loader : évolution de schéma et inférence
### Modes d'évolution de schéma

| `cloudFiles.schemaEvolutionMode` | Nouvelle colonne | Arrêt du stream |
|---|---|---|
| `addNewColumns` (défaut **sans** schéma fourni) | Ajoutée au schéma | **Oui** (`UnknownFieldException`), repart avec le nouveau schéma au redémarrage |
| `addNewColumnsWithTypeWidening` (**Public Preview**, DBR 16.4+) | Ajoutée + élargissement de type (`int` → `long`) ; changements non supportés → données sauvées | Oui, puis reprise |
| `rescue` | Schéma **jamais** modifié ; nouvelles colonnes → `_rescued_data` | **Jamais** |
| `failOnNewColumns` | Rien | Oui, **reste arrêté** jusqu'à correction du schéma ou retrait du fichier |
| `none` (défaut **avec** schéma fourni) | Ignorée (sauvée seulement si `rescuedDataColumn` défini) | Non |
- `addNewColumns` n'est pas autorisé si on fournit un schéma explicite (le passer en `schemaHints`).
- En production avec `addNewColumns` : laisser le **job / pipeline** redémarrer automatiquement (retries) ; c'est le comportement attendu.

### Options d'inférence

| Option | Règle |
|---|---|
| `cloudFiles.schemaLocation` | Active inférence + évolution ; **géré automatiquement dans un pipeline** |
| `cloudFiles.inferColumnTypes` | JSON / CSV / XML inférés en `STRING` sauf `true` |
| `cloudFiles.schemaHints` | Ex. `"tags map<string,string>, version int"` ; seulement si aucun schéma complet fourni |
| Échantillon d'inférence | **50 Go ou 1 000 fichiers** (premier atteint) ; `spark.databricks.cloudFiles.schemaInference.sampleSize.numBytes` / `.numFiles` |
| `_rescued_data` | Colonnes inconnues, types incompatibles, différences de casse + chemin du fichier (JSON) ; renommable via `rescuedDataColumn` |
| Colonnes de partition Hive | Inférées depuis le chemin (`event=click/date=...`) ; `cloudFiles.partitionColumns` pour en capter de nouvelles |

```python
from pyspark import pipelines as dp
from pyspark.sql import functions as F

@dp.table(comment="Bronze commandes partenaires",
          cluster_by_auto=True,
          table_properties={"pipelines.reset.allowed": "false"})
def bronze_orders():
    return (spark.readStream.format("cloudFiles")
            .option("cloudFiles.format", "json")
            .option("cloudFiles.inferColumnTypes", "true")
            .option("cloudFiles.schemaEvolutionMode", "rescue")
            .option("cloudFiles.schemaHints", "amount decimal(12,2)")
            .load("/Volumes/main/raw/orders")
            .select("*", F.col("_metadata.file_path").alias("src_file"),
                    F.current_timestamp().alias("ingested_at")))
```
```sql
CREATE OR REFRESH STREAMING TABLE bronze_orders
AS SELECT *, _metadata.file_path AS src_file
FROM STREAM read_files('/Volumes/main/raw/orders',
                       format => 'json',
                       schemaEvolutionMode => 'rescue');
```
- Détection par file events, `maxFilesPerTrigger`, `cleanSource`, formats : voir [02 — Formats](../02-ingestion-acquisition/01-formats.md).

## Streaming tables : des sources en ajout seul
- Définition doc : une streaming table est une table Delta avec support du traitement incrémental, conçue pour des sources **append-only**, chaque entrée traitée **une seule fois** ; une seule pipeline la possède.
- **Source modifiée** (update / delete en amont) : la lecture streaming d'une table Delta échoue ; options : `skipChangeCommits` (ignorer les commits de modification), lire le **change data feed**, ou **AUTO CDC** pour appliquer les changements.
- **Changement de requête** : s'applique aux **nouvelles lignes seulement** ; full refresh pour retraiter le passé.
- **Jointure stream-static** : la dimension est lue à chaque micro-batch mais **les lignes déjà écrites ne sont pas recalculées** (« fast-but-wrong »).
- État : flux **bornés naturellement ou par watermark** ; pas de `CLONE`.
- Latence la plus faible : mode continu, voire **real-time mode** (latence sub-seconde, `"continuous": true` + `"pipelines.trigger": "RealTime"`).

### Plusieurs sources vers une ST : `append_flow`
```python
dp.create_streaming_table("all_orders")

@dp.append_flow(target="all_orders", name="orders_eu")
def orders_eu():
    return spark.readStream.table("main.raw.orders_eu")

@dp.append_flow(target="all_orders", name="orders_us")
def orders_us():
    return spark.readStream.table("main.raw.orders_us")
```
- Ajouter une région = ajouter un flow, **sans full refresh** de la cible ; `once=True` pour un backfill ponctuel.

## Materialized views : le refresh incrémental en serverless
- **Incrémental = serverless obligatoire** ; sur classic, la MV est **recalculée entièrement** à chaque update.
- Limites : pas de `CLONE` (comme les ST), pas d'`OPTIMIZE` / `VACUUM` manuels, pas de colonnes identity. Une seule pipeline possède et met à jour chaque MV.
- Sources : Delta, tables Iceberg managées UC, MV, ST. **Row tracking** requis pour certaines opérations ; **deletion vectors** recommandés ; CDF legacy non nécessaire.
- Opérateurs incrémentalisables : `SELECT`, `WHERE`/`HAVING`, `GROUP BY`, CTE, `UNION ALL`, jointures inner / left / right / full outer, semi / anti (égalité seulement), fenêtres `OVER`, `QUALIFY`. **Pas** de CTE récursive ; pas de volumes / external locations / foreign catalogs comme source.
- Non déterministe : `current_date()` / `now()` seulement dans un `WHERE` sur une table d'entrée ; `SUM`/`AVG` sur `DOUBLE` peut forcer un full → caster en `DECIMAL`.

### `REFRESH POLICY`

| Valeur | Comportement |
|---|---|
| `AUTO` (défaut) | Choix incrémental / full par modèle de coût ; full refresh si l'incrémental n'est pas disponible |
| `INCREMENTAL` | Incrémental dès que possible (sans modèle de coût). Refresh où l'incrémental n'est pas disponible → **full refresh**. À la création, requête non incrémentalisable → **échec** |
| `INCREMENTAL STRICT` | Création : même règle. Refresh où l'incrémental n'est pas disponible → **échec** `MATERIALIZED_VIEW_NOT_INCREMENTALIZABLE` (pas de repli) |
| `FULL` | Toujours recalcul complet |

- Ré-initialisation nécessaire (ex. changement de schéma) avec `INCREMENTAL` ou `INCREMENTAL STRICT` : full refresh si la requête est incrémentalisable, sinon échec.
- L'erreur `MATERIALIZED_VIEW_NOT_INCREMENTALIZABLE` précise la cause (ex. `OPERATOR_NOT_SUPPORTED`, `EXPRESSION_NOT_DETERMINSTIC` avec `RAND`).

```sql
CREATE OR REFRESH MATERIALIZED VIEW gold_daily
REFRESH POLICY INCREMENTAL
AS SELECT order_date, sum(CAST(amount AS DECIMAL(18,2))) AS total
FROM silver_orders GROUP BY order_date;

-- Vérifier l'éligibilité avant création
EXPLAIN CREATE MATERIALIZED VIEW gold_daily AS SELECT ...;

-- Vérifier la technique réellement utilisée
SELECT timestamp, message FROM event_log(TABLE(main.gold.gold_daily))
WHERE event_type = 'planning_information' ORDER BY timestamp DESC;
```
- Python : `@dp.materialized_view(refresh_policy="incremental_strict")`.
- Techniques visibles dans l'event log : `ROW_BASED`, `PARTITION_OVERWRITE`, `WINDOW_FUNCTION`, `APPEND_ONLY`, `GROUP_AGGREGATE`, `GENERIC_AGGREGATE`, `COMPLETE_RECOMPUTE`, `NO_OP`.
- MV et modélisation dimensionnelle : voir [09 — Materialized views](../09-data-modeling/06-materialized-views.md).

## AUTO CDC : SCD de type 1 et 2
### Syntaxe
```sql
CREATE OR REFRESH STREAMING TABLE dim_customer;

CREATE FLOW dim_customer_cdc AS AUTO CDC INTO dim_customer
FROM stream(cdc_customers)
KEYS (customer_id)
IGNORE NULL UPDATES
APPLY AS DELETE WHEN op = 'DELETE'
SEQUENCE BY STRUCT(event_ts, lsn)
COLUMNS * EXCEPT (op, event_ts, lsn)
STORED AS SCD TYPE 2
TRACK HISTORY ON * EXCEPT (email);
```
```python
from pyspark import pipelines as dp
from pyspark.sql.functions import col, expr, struct

dp.create_streaming_table("dim_customer")
dp.create_auto_cdc_flow(
    target="dim_customer", source="cdc_customers",
    keys=["customer_id"],
    sequence_by=struct("event_ts", "lsn"),       # départage les égalités
    ignore_null_updates=True,
    apply_as_deletes=expr("op = 'DELETE'"),
    except_column_list=["op", "event_ts", "lsn"],
    stored_as_scd_type=2,
    track_history_except_column_list=["email"])
```

### Paramètres clés

| Paramètre | Défaut / règle |
|---|---|
| `keys`, `sequence_by` | **Obligatoires** ; séquence triable, **NULL non supporté** ; `struct()` = tri lexicographique |
| `ignore_null_updates` | `False` : un NULL **écrase** ; `True` pour des mises à jour partielles (+ `ignore_null_updates_column_list` / `_except_column_list`) |
| `apply_as_deletes` | Tombstone conservée **2 jours** par défaut (`pipelines.cdc.tombstoneGCThresholdInSeconds`), à régler au-delà du retard max |
| `apply_as_truncates` | **SCD 1 uniquement** (ni SCD 2, ni bitemporal) |
| `stored_as_scd_type` | `1` (défaut), `2`, ou `"bitemporal"` (exige `system_sequence_by`) |
| `track_history_column_list` / `_except_column_list` | SCD 2 : défaut = toutes les colonnes historisées |
| `once` | `False` ; `True` = backfill ponctuel, rejoué par full refresh |
| `name` | Défaut = `target` ; noms distincts pour plusieurs flows vers une cible |

### Comportements à connaître
- **SCD 1** : écrase, pas d'historique. Événement hors ordre plus ancien que l'état courant → ignoré.
- **SCD 2** : une ligne par version, `__START_AT` / `__END_AT` (type de `sequence_by`), `__END_AT IS NULL` = version courante. Changement sur une colonne **non historisée** → mise à jour **en place** de la version courante.
- Schéma cible fourni en SCD 2 : inclure `__START_AT` et `__END_AT`. Les colonnes `NOT NULL` deviennent nullables sauf dans une `PRIMARY KEY` → expectation sur la cible (évaluée **sur la ligne résultante**).
- **AUTO CDC FROM SNAPSHOT** : pas de flux CDC mais des snapshots (table Delta, fichiers, JDBC) ; Python = fonction de version, SQL = `WITH VERSION` ; pas en bitemporal. Combinable avec des flows AUTO CDC sur une cible **SCD 1** en pipeline **triggered** (mêmes clés, pas d'expectations sur le flow snapshot, pas d'`IGNORE NULL UPDATES`).
- Lire une cible AUTO CDC en aval en streaming : via son **change data feed**.
- Requis : pipeline **serverless** ou édition **Pro / Advanced** ; absent d'Apache Spark Declarative Pipelines open source.
- CDC depuis des bases relationnelles (Lakeflow Connect) et cibles Iceberg : voir [02 — CDC pipelines](../02-ingestion-acquisition/03-cdc-pipelines.md).

## Exploitation en production

| Réglage | Valeur / règle |
|---|---|
| Pipeline mode | Triggered (`"continuous": false`, **défaut**) : 10 min → quotidien, flows en `AvailableNow`, s'arrête après l'update. Continuous : 10 s → quelques minutes, cluster toujours allumé |
| `pipelines.trigger.interval` | **Continu seulement**, à régler par table. Défauts : 5 s (requêtes streaming), 1 min (requêtes complètes sur sources Delta), 10 min (sources pas toutes Delta) |
| Run manuel (UI, ad hoc, non continu) | Cluster réutilisé (**2 h**, `pipelines.clusterShutdown.delay`), **retries désactivés** |
| Run par job / API / continu | Restart sur erreurs récupérables, retries, cluster arrêté **dès la fin** |
| Pipeline continu | Databricks recommande un **job continu** qui lance un pipeline laissé en triggered (le job prime sur le pipeline mode, et permet le performance mode Standard) |
| Types d'update | Refresh, Full refresh, Reset streaming flow checkpoints, Refresh selection, Full refresh selection, Validate (dry run, Public Preview) |
| Refresh selection | Les tables exclues ne sont pas rafraîchies, même si elles dépendent d'une table en échec |
| Reset de checkpoint (API seulement, pas dans l'UI) | `POST /api/2.0/pipelines/<id>/updates` avec `reset_checkpoint_selection: ["catalog.schema.flow"]` (nom simple → `IllegalArgumentException`) ; données de la ST conservées |
| Protection | `pipelines.reset.allowed = false` sur la table |
| Historique | 60 jours d'updates conservés |
- Full refresh d'une **ST** : vide données + checkpoints, retraite tout → **perte** si Kafka a une rétention courte ou si des fichiers ont été purgés. Full refresh d'une **MV** : même résultat qu'un refresh normal (juste plus cher).
- Qualité des données (expectations, quarantaine) : voir [03 — Expectations](../03-data-manipulation/06-expectations.md). Event log et monitoring : voir [04 — Event log](../04-monitoring-alerting/03-event-log.md).

## Tableaux de comparaison / de décision

| Critère | Streaming table | Materialized view |
|---|---|---|
| Source | Append-only | Quelconque, y compris modifiée |
| Traitement | Chaque ligne une fois | Résultat toujours correct |
| Corrections amont | Ignorées / erreur (sauf AUTO CDC) | Reflétées |
| Jointure à une dimension qui change | Non recalculée | Recalculée |
| Changement de requête | Nouvelles lignes seulement | Recalcul |
| Latence | Secondes (continu), sub-seconde (real-time) | Secondes à minutes |
| Coût | Faible, rien n'est relu | Incrémental en serverless, complet sur classic |
| Couche typique | Bronze / silver, cible AUTO CDC | Gold, agrégats, jointures |

| Énoncé | Réponse |
|---|---|
| Partenaire qui ajoute des champs, jamais d'arrêt, rien perdu, schéma figé | `rescue` |
| Nouveaux champs à intégrer automatiquement au schéma | `addNewColumns` + restart automatique |
| Agrégat gold qui doit refléter des corrections tardives | MV |
| Source n'envoyant que les colonnes modifiées | `ignore_null_updates=True` |
| Historiser la ville mais pas l'email | SCD 2 + `track_history_except_column_list=["email"]` |
| Exports complets quotidiens sans CDC | AUTO CDC FROM SNAPSHOT |
| Empêcher un full refresh d'une bronze Kafka | `pipelines.reset.allowed = false` |
| MV qui doit échouer si elle perd l'incrémental | `REFRESH POLICY INCREMENTAL STRICT` |

## Pièges d'examen
- `APPLY CHANGES INTO` / `dlt.apply_changes` comme seule bonne réponse : la syntaxe actuelle est AUTO CDC (même signature).
- ST pour un agrégat qui doit refléter le passé : c'est une MV.
- « MV toujours incrémentale » : seulement en serverless.
- `SEQUENCE BY` sur une colonne parfois NULL : non supporté.
- `APPLY AS TRUNCATE WHEN` en SCD 2 : non supporté.
- AUTO CDC sur pipeline classic édition Core : non supporté.
- `rescue` confondu avec `none` : `none` ignore (perte) les nouvelles colonnes.
- Full refresh « pour corriger » une bronze Kafka : perte des données hors rétention.
- `pipelines.trigger.interval` sur un pipeline triggered : sans effet.
- Confondre `INCREMENTAL` et `INCREMENTAL STRICT` : au refresh, le premier se replie sur un full refresh, le second échoue.
- Croire qu'un run manuel en production a des retries : ils sont désactivés.

## Questions flash
1. Quel mode d'évolution de schéma par défaut sans schéma fourni, et que fait-il ?
<details><summary>Réponse</summary>

`addNewColumns` : ajoute la colonne, le stream échoue avec `UnknownFieldException`, puis repart avec le nouveau schéma au redémarrage.
</details>

2. Quelle taille d'échantillon Auto Loader utilise-t-il pour inférer le schéma ?
<details><summary>Réponse</summary>

Les premiers 50 Go ou 1 000 fichiers, selon la limite atteinte en premier.
</details>

3. Pourquoi une MV est-elle recalculée entièrement à chaque update ?
<details><summary>Réponse</summary>

Le pipeline tourne sur classic compute (l'incrémental exige serverless), ou la requête n'est pas incrémentalisable, ou le modèle de coût a choisi le full (`AUTO`).
</details>

4. Comment savoir quelle technique de refresh a été utilisée pour une MV ?
<details><summary>Réponse</summary>

Événements `planning_information` de l'event log (`ROW_BASED`, `COMPLETE_RECOMPUTE`…). `EXPLAIN CREATE MATERIALIZED VIEW` donne l'éligibilité avant création.
</details>

5. Quel est le défaut de `stored_as_scd_type` ?
<details><summary>Réponse</summary>

1 (SCD type 1). Valeurs possibles : 1, 2, `"bitemporal"`.
</details>

6. Combien de temps une tombstone de suppression AUTO CDC est-elle conservée par défaut ?
<details><summary>Réponse</summary>

Deux jours, réglable avec `pipelines.cdc.tombstoneGCThresholdInSeconds`.
</details>

7. Un événement SCD 2 ne change qu'une colonne non historisée. Résultat ?
<details><summary>Réponse</summary>

La version courante (`__END_AT IS NULL`) est mise à jour en place, sans nouvelle version.
</details>

8. Que fait un full refresh sur une streaming table ?
<details><summary>Réponse</summary>

Il vide les données et les checkpoints des flows puis retraite toute la source. Les données qui ne sont plus dans la source sont perdues.
</details>

9. Comment réinitialiser seulement le checkpoint d'un flow sans perdre les données de la ST ?
<details><summary>Réponse</summary>

Par l'API seulement (update *Reset streaming flow checkpoints*) : `POST /api/2.0/pipelines/<id>/updates` avec `reset_checkpoint_selection: ["catalog.schema.flow"]`.
</details>

10. Comment ajouter une nouvelle source à une ST existante sans full refresh ?
<details><summary>Réponse</summary>

Avec un nouveau `@dp.append_flow(target=...)` vers la même streaming table.
</details>

## Sources
- https://docs.databricks.com/aws/en/ldp/developer/python-ref — module `pyspark.pipelines`, liste des décorateurs et fonctions
- https://docs.databricks.com/aws/en/ldp/developer/ldp-sql-ref-apply-changes-into — syntaxe SQL AUTO CDC
- https://docs.databricks.com/aws/en/ldp/concepts — vues vs MV vs ST
- https://docs.databricks.com/aws/en/ldp/developer/ldp-python-ref-table — paramètres de `@dp.table`, `private` ex-`temporary`, `format` Iceberg Beta
- https://docs.databricks.com/aws/en/ldp/developer/ldp-python-ref-apply-changes — signature `create_auto_cdc_flow`, tombstones 2 jours
- https://docs.databricks.com/aws/en/ldp/cdc — AUTO CDC, SCD 1 / 2, bitemporal, FROM SNAPSHOT, éditions, change data feed en aval
- https://docs.databricks.com/aws/en/ldp/streaming-tables — append-only, jointures, changement de requête, real-time mode
- https://docs.databricks.com/aws/en/ldp/materialized-views — MV incrémentale serverless, recalcul complet sur classic
- https://docs.databricks.com/aws/en/ldp/incremental-refresh — opérateurs supportés, row tracking, `REFRESH POLICY`, `planning_information`
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-materialized-view-refresh-policy — comportement de chaque `REFRESH POLICY` à la création, au refresh et à la ré-initialisation
- https://docs.databricks.com/aws/en/ldp/developer/ldp-sql-ref-create-streaming-table — `CREATE [OR REFRESH] [PRIVATE] STREAMING TABLE`
- https://docs.databricks.com/aws/en/ldp/developer/ldp-sql-ref-create-materialized-view — `CREATE [OR REFRESH] [PRIVATE] MATERIALIZED VIEW`
- https://docs.databricks.com/aws/en/ldp/properties — défauts de `pipelines.trigger.interval`
- https://docs.databricks.com/aws/en/ldp/updates — types d'update, comportements manuel vs job, `reset_checkpoint_selection`, `pipelines.reset.allowed`, 60 jours
- https://docs.databricks.com/aws/en/ldp/pipeline-mode — triggered vs continuous, real-time mode, job continu
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema — modes d'évolution, inférence, `_rescued_data`, 50 Go / 1 000 fichiers
- https://docs.databricks.com/aws/en/ldp/for-each-batch — `foreach_batch_sink` (Public Preview)
