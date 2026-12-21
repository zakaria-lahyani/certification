# Modes d'ingestion — Databricks DE Associate
> Fiche détaillée du sujet « Modes » de la mind map de [02 — Ingestion](../02-ingestion-loading.md). Section(s) du guide officiel : **Section 2 — Data Ingestion and Loading (21 %)**, objectif « modes d'ingestion batch, streaming et incrémental ; fichiers locaux, connecteurs Lakeflow Connect standard et managés ».

## L'essentiel en 5 lignes
- **Principe** : un mode se définit par ce qu'il retient entre deux runs. Sans état, on relit tout ; avec un état, seulement le nouveau.
- **Batch complet** : relit toute la source à chaque run. Simple, mais coûteux, et un `append` crée des doublons à chaque run.
- **Incrémental** : un état (checkpoint, fichiers chargés, curseur, position CDC) limite chaque run au nouveau. C'est le mode à viser par défaut.
- **Streaming** : micro-batches continus ; le même code devient du batch incrémental avec `trigger(availableNow=True)`. Un checkpoint par requête, jamais partagé.
- **Upload local** (UI *Add data*) : one-shot manuel vers une table (< 2 Go, 10 fichiers) ou un volume (5 Go par fichier), pas un pipeline.

## Le cadre : 3 couches et une règle
La doc classe les outils d'ingestion en trois couches, de la plus personnalisable à la plus automatisée :

| Couche | Ce que c'est | Qui maintient quoi |
|---|---|---|
| **Structured Streaming** | Moteur de streaming Spark, « *end-to-end fault tolerance with exactly-once processing guarantees* » | Tu écris tout : source, transformations, checkpoint, trigger |
| **Lakeflow pipelines** (Lakeflow Spark Declarative Pipelines, ex-DLT) | Framework déclaratif au-dessus de Structured Streaming | Databricks gère checkpoints, schéma, retries, infra ; tu écris des tables déclaratives |
| **Managed connectors** (Lakeflow Connect) | Connecteurs construits sur Lakeflow pipelines | Databricks gère auth, CDC, retries, évolution du schéma, maintenance des API |

- Règle officielle : « *Databricks recommends starting with the most managed layer* » ; on ne descend que si la couche ne couvre pas le besoin.
- Les trois modes (batch, incrémental, streaming) se retrouvent dans les trois couches : ce sont deux axes différents (comment je lis / qui gère le pipeline).

## Batch complet
**Définition** : chaque run lit **la totalité** de la source et produit (ou remplace) la cible. Aucun état n'est conservé entre deux runs.

```python
# PySpark : lecture complète puis remplacement
df = spark.read.format("parquet").load("/Volumes/main/raw/landing/customers/")
df.write.mode("overwrite").saveAsTable("main.bronze.customers")
```
```sql
-- SQL : CTAS ou remplacement complet
CREATE OR REPLACE TABLE main.bronze.customers AS
SELECT * FROM read_files('/Volumes/main/raw/landing/customers/', format => 'parquet');

INSERT OVERWRITE main.bronze.customers
SELECT * FROM read_files('/Volumes/main/raw/landing/customers/', format => 'parquet');
```
- **Quand** : petite source, référentiel complet livré à chaque fois (snapshot), exploration, rechargement après correction.
- **Coût** : proportionnel à la taille totale de la source, pas au delta. Devient vite cher.
- **Piège** : `mode("append")` en batch complet = **doublons** à chaque run (rien ne mémorise ce qui a déjà été chargé).
- Une **vue** sur `read_files` relit aussi tout à chaque requête et ne matérialise rien.
- Lecture JDBC « classique » sans watermark = batch complet (voir [fiche 06](06-ingestion-notebook-jdbc-rest.md)).

## Incrémental
**Définition** : chaque run ne traite que les données **nouvelles ou modifiées** depuis le run précédent, grâce à un état persistant.

| Outil | Où est l'état | Granularité |
|---|---|---|
| `COPY INTO` | Métadonnées de chargement associées à la table cible (fichiers déjà chargés) | Fichier (un fichier modifié n'est **pas** rechargé) |
| Auto Loader / `STREAM read_files` | Checkpoint (RocksDB des fichiers découverts + offsets + commits) | Fichier |
| Streaming sur table Delta | Checkpoint (version Delta lue) | Commit Delta |
| Kafka + Structured Streaming | Checkpoint (offsets par partition) | Message |
| Connecteur managé CDC | Gateway + staging + position dans le journal de la source | Changement (insert/update/delete) |
| Connecteur query-based | High-water mark de la **colonne curseur** | Ligne (dernier état seulement) |
| JDBC maison | Ce que **tu** stockes (max(updated_at) dans une table de contrôle) | Ligne |

- **Batch incrémental** = un stream lancé avec `trigger(availableNow=True)` dans un job planifié : il traite tout ce qui est arrivé **avant** le démarrage, en plusieurs micro-batches, puis s'arrête.
- Dans Lakeflow pipelines, le mode **triggered** (planifié ou manuel) est du batch incrémental ; le mode **continuous** est du streaming.
- Idempotence : relancer un run incrémental ne doit pas dupliquer les données. C'est le cas de `COPY INTO` (fichiers déjà chargés ignorés) et des streams avec checkpoint (exactly-once).

## Streaming : bases de Structured Streaming
### Le modèle
- Un flux est vu comme une **table illimitée** à laquelle des lignes sont ajoutées. Spark l'exécute en **micro-batches** successifs.
- Lecture : `spark.readStream` ; écriture : `df.writeStream` … `.toTable("cat.sch.table")` (ou `.start(path)`).
- Sources courantes sur Databricks : `cloudFiles` (Auto Loader), `kafka`, table **Delta** (`spark.readStream.table("…")`), Kinesis, Pub/Sub, Pulsar, SQS.
- Modes de sortie (Spark standard) : **append** (défaut, seules les nouvelles lignes), **complete** (réécrit tout le résultat, agrégations), **update** (lignes modifiées). Pour l'ingestion bronze, c'est toujours `append`.

```python
q = (spark.readStream.table("main.bronze.orders")          # source Delta en streaming
       .filter("amount > 0")
       .writeStream
       .option("checkpointLocation", "/Volumes/main/meta/ckpt/orders_silver")
       .trigger(availableNow=True)
       .toTable("main.silver.orders"))
q.awaitTermination()   # utile dans un notebook/job pour attendre la fin
```

### Checkpoints
Contenu d'un checkpoint (doc *Structured Streaming checkpoints*) :

| Élément | Rôle |
|---|---|
| **Offsets** | Ce que chaque micro-batch a lu dans la source, pour reprendre sans relire |
| **Commits** | Les micro-batches validés dans le sink → **exactly-once** |
| **State** | État des opérateurs stateful (agrégations, dédoublonnage…) |
| **Metadata** | Identifiant unique de la requête ; la config est stockée dans le log des offsets |

- « *Each query must have a different checkpoint location* » : **jamais** de checkpoint partagé entre deux requêtes.
- Toujours définir `checkpointLocation` (un volume UC est l'exemple de la doc). `display()` et le sink `memory` peuvent générer un emplacement temporaire, sans garantie.
- Supprimer le checkpoint ou en changer = « *the next run of the query begins fresh* » (tout est retraité selon les options de départ).
- Placer le checkpoint dans un chemin **sans lifecycle policy** cloud (sinon état corrompu, redémarrage from scratch).
- Changements entre deux redémarrages :

| Changement | Verdict |
|---|---|
| Ajouter/retirer un filtre, changer un rate limit ou l'intervalle du trigger | Généralement sûr |
| Passer de time-based à `availableNow` et inversement | Autorisé (même checkpoint) |
| Changer le nombre/type de sources, les topics Kafka abonnés, les chemins Auto Loader | Nouveau checkpoint en général |
| Changer le schéma d'un opérateur stateful | Interdit |
| Sink fichier → Kafka | Autorisé ; Kafka → fichier : interdit |

- Nouveauté : *source evolution* (DBR 18.2+, sources nommées avec `.name()`) permet d'ajouter/retirer des sources sans nouveau checkpoint ; c'est irréversible pour le checkpoint. Hors périmètre Associate, à connaître de nom.

### Triggers

| Trigger | Syntaxe PySpark | Comportement |
|---|---|---|
| Défaut (aucun) | — | Équivaut à `processingTime` à **0 ms** : un micro-batch démarre dès que le précédent finit. Sonde la source en permanence (coûts d'API de stockage) |
| `processingTime` | `.trigger(processingTime="1 minute")` | Micro-batches à intervalle fixe, en continu |
| **`availableNow`** | `.trigger(availableNow=True)` | Consomme tout ce qui est disponible en **plusieurs** batches (dimensionnés par `maxFilesPerTrigger`, `maxBytesPerTrigger`, `maxOffsetsPerTrigger`…), puis s'arrête |
| `once` | `.trigger(once=True)` | Un seul batch. **Déprécié depuis DBR 11.3 LTS** → `availableNow` |
| Real-time mode | (config dédiée) | Latence sub-seconde (jusqu'à ~5 ms) ; l'intervalle fixe la durée des batches longs et des checkpoints |
| `continuous` (Spark) | `.trigger(continuous=…)` | « *Databricks doesn't support or recommend this mode* » → real-time mode |

- Versions minimales d'`availableNow` : sources fichiers 9.1 LTS, Delta et Auto Loader 10.4 LTS, Kafka 10.4 LTS, Kinesis et Pub/Sub 13.1.
- ⚠️ **Serverless** (notebooks et jobs, donc Free Edition) : seuls `availableNow` (recommandé) et `once` sont supportés. Sans trigger → erreur `INFINITE_STREAMING_TRIGGER_NOT_SUPPORTED`. Les **Lakeflow pipelines** ne sont pas soumis à cette restriction.
- On peut changer de trigger entre deux runs avec le même checkpoint. Un batch incrémental en échec ne se répare pas en changeant de trigger : augmenter le compute (rarement, nouveau checkpoint).

### Source Kafka (API standard)
```python
from pyspark.sql import functions as F
raw = (spark.readStream.format("kafka")
         .option("kafka.bootstrap.servers", "b1:9092,b2:9092")   # obligatoire (host:port, séparés par des virgules)
         .option("subscribe", "orders")                           # OU subscribePattern (regex Java) OU assign (JSON)
         .option("startingOffsets", "earliest")
         .option("maxOffsetsPerTrigger", "100000")                # option Spark standard : plafond par micro-batch
         .load())
parsed = raw.select(F.col("key").cast("string").alias("k"),
                    F.from_json(F.col("value").cast("string"), "order_id BIGINT, amount DOUBLE").alias("o"),
                    "topic", "partition", "offset", "timestamp")
(parsed.writeStream.option("checkpointLocation", "/Volumes/main/meta/ckpt/kafka_orders")
       .trigger(availableNow=True).toTable("main.bronze.orders_kafka"))
```
- Schéma fixe : `key` (binary), `value` (binary), `topic` (string), `partition` (int), `offset` (long), `timestamp` (timestamp), `timestampType` (int). « *The key and the value are always deserialized as byte arrays* » → `cast("string")`, `from_json`, `from_avro` ou `from_protobuf`.
- Exactement **une** option d'abonnement parmi `subscribe`, `subscribePattern`, `assign` (`{"topicA":[0,1]}`).
- Offsets : en streaming, `startingOffsets` vaut `latest` par défaut ; en batch (`spark.read`), `startingOffsets` vaut `earliest` et `endingOffsets` vaut `latest` (comportement Spark standard ; la doc Databricks montre ces valeurs dans ses exemples).
- `failOnDataLoss` (défaut `true`, option Apache Spark) : la requête échoue si des offsets ont disparu (rétention Kafka dépassée).
- Robustesse au schéma : stocker `value` en **VARIANT** avec `parse_json(cast(value as string))` (exemple de la doc ingestion VARIANT).
- SQL : `read_kafka(bootstrapServers => '…', subscribe => '…')` (DBR 13.3 LTS+, Databricks SQL). En **batch** (`SELECT … FROM read_kafka(...) LIMIT 10`), il marche partout ; en **streaming** (`STREAM read_kafka`), seulement dans un Lakeflow pipeline ou une streaming table.
- Auth : plusieurs méthodes (SSL, SASL…) ; la doc montre l'option `databricks.serviceCredential` (service credential UC).
- Écriture vers Kafka : colonne `value` obligatoire (STRING ou BINARY), `key`, `topic`, `partition`, `headers` optionnels ; écritures idempotentes par défaut depuis DBR 13.3 LTS (broker ≥ 2.8.0 si ACLs).
- Recommandations : incrémental planifié → `Trigger.AvailableNow` ; faible latence → Lakeflow pipeline en mode **continuous**.

### Autres message buses (approfondissement)

| Source | API standard | Remarque |
|---|---|---|
| Amazon Kinesis | Structured Streaming, Lakeflow pipelines, Databricks SQL | `availableNow` DBR 13.1+ |
| Google Pub/Sub | Structured Streaming | `availableNow` DBR 13.1+ |
| Apache Pulsar, Amazon SQS | Structured Streaming | SQS : `availableNow` DBR 19+ |
| Kafka, RabbitMQ | **Connecteur managé** streaming (serverless) | Alternative sans code au Structured Streaming |

## Lakeflow pipelines : triggered vs continuous

| Mode | Comportement | Usage |
|---|---|---|
| **Triggered** | Le pipeline traite ce qui est disponible puis s'arrête ; lancé à la main, par un job ou par un planning | Batch incrémental, le moins cher |
| **Continuous** | Le pipeline tourne en permanence et traite les données dès leur arrivée | Faible latence (streaming) |

- Une streaming table Databricks SQL (`CREATE OR REFRESH STREAMING TABLE … SCHEDULE EVERY 1 HOUR`) tourne sur un pipeline serverless géré, en mode triggered.

## Upload local one-shot (UI *Add data*)
### Créer ou modifier une table
Chemin : *New → Add or upload data → Create or modify a table* (ou Catalog Explorer → *Add data*).

| Point | Détail |
|---|---|
| Formats | CSV, TSV, JSON, Avro, Parquet, Excel (`.xlsx`, `.xls`, `.xlsm`), texte (`.txt`) |
| Limites | **10 fichiers max** par upload, **< 2 Go** au total ; **un seul fichier Excel** à la fois |
| Archives | `zip` et `tar` **non supportés** |
| Résultat | Table **Delta managée** dans Unity Catalog ou dans le `hive_metastore` legacy |
| Mode | *Create new table* ou *Overwrite existing table* ; conflit de nom → erreur |
| Compute | Un compute actif (SQL warehouse, serverless ou cluster) pour l'aperçu ; **group clusters non supportés** ; Excel : SQL warehouse, serverless ou DBR 17.1+ |
| Schéma | Types inférés par défaut (CSV, JSON) ; décocher « *Automatically detect column types* » → tout en STRING ; renommer et retyper les colonnes (sauf `STRUCT`/`ARRAY` imbriqués) |
| Options CSV | Header (activé par défaut), délimiteur (1 caractère, virgule par défaut), lignes multi-lignes, fusion du schéma |
| Options JSON | Multiline, commentaires, single quotes, inférence des timestamps (activés par défaut) |
| Plusieurs fichiers | Ajoutés **en lignes** (append), headers cohérents obligatoires |
| Droits | Accès à un compute + droit de créer des tables dans le schéma cible ; un admin peut désactiver la page |

- Limites connues : cast `BIGINT` → `DATE`/`TIMESTAMP` non supporté dans l'UI (créer la table puis transformer en SQL) ; les commentaires de colonnes s'ajoutent après coup dans Catalog Explorer ; les fichiers sont stockés dans un emplacement interne nettoyé quotidiennement.

### Uploader dans un volume
Chemin : *New → Add or upload data → Upload files to a volume*, Catalog Explorer → *Add data*, ou depuis un notebook *File → Upload files to volume*.
- **Tous formats** (structurés, semi-structurés, non structurés), fichiers bruts dans `/Volumes/<catalog>/<schema>/<volume>/…`.
- **5 Go par fichier** dans l'UI. Au-delà : SDK Python (v0.72.0+) ou upload multipart de la Files API.
- Droits : **`WRITE VOLUME`** sur le volume, `USE SCHEMA`, `USE CATALOG`.
- Ensuite : *Create table* depuis le fichier (exige `CREATE TABLE` + un SQL warehouse actif), ingestion par Auto Loader ou `COPY INTO`, trigger *file arrival* d'un job, `ai_parse_document`…
- Limites : pas d'écriture en append ni aléatoire dans un volume (créer zip/Excel en local puis copier), pas de fichiers sparse.

## Logs d'audit (cas d'école officiel)
- Livrés en **JSON**, en général **moins de 15 min** après l'événement une fois la livraison commencée.
- Une livraison ultérieure **peut écraser** un fichier existant : Auto Loader doit le tolérer avec `cloudFiles.allowOverwrites = true` (voir [fiche 03](03-auto-loader.md)).

## Tableaux de comparaison / de décision
**Mode selon la fréquence et la latence**

| Énoncé | Mode | Implémentation typique |
|---|---|---|
| « une fois », « fichier sur mon laptop » | One-shot | UI *Add data* (table) ou upload dans un volume |
| « snapshot complet livré chaque nuit », petite table | Batch complet | CTAS / `INSERT OVERWRITE` / `mode("overwrite")` |
| « chaque heure / chaque nuit, seulement le nouveau » | Batch incrémental | Auto Loader `availableNow` dans un job, streaming table planifiée, `COPY INTO` |
| « dès qu'un fichier arrive » sans latence stricte | Batch incrémental déclenché | Job avec trigger *file arrival* + `availableNow` |
| « quasi temps réel », « secondes » | Streaming | Lakeflow pipeline **continuous**, `processingTime` sur compute classique |
| « sub-seconde » | Streaming | Real-time mode |

**Batch complet vs incrémental vs streaming**

| Critère | Batch complet | Incrémental | Streaming |
|---|---|---|---|
| État entre runs | Aucun | Oui (checkpoint, liste de fichiers, curseur) | Oui (checkpoint) |
| Coût | ∝ taille totale | ∝ delta | Compute allumé en permanence |
| Latence | Planning | Planning | Secondes |
| Rejouable sans doublon | Oui si overwrite | Oui (idempotent / exactly-once) | Oui (exactly-once) |
| Serverless | Oui | Oui (`availableNow`) | Non en notebook/job (oui en pipeline continuous) |

## Pièges d'examen
- Confondre **mode d'exécution** (trigger `availableNow`) et **mode de détection** des fichiers (listing ou notification) : ce sont deux réglages indépendants.
- Croire que `trigger(once=True)` est la bonne réponse moderne : il est déprécié, c'est `availableNow`.
- Croire que `availableNow` traite tout en **un seul** batch : il découpe en plusieurs batches selon les rate limits.
- Croire que `availableNow` traite les fichiers arrivés **pendant** le run : seulement ceux arrivés avant le démarrage.
- Partager un checkpoint entre deux streams, ou le supprimer « pour nettoyer » : tout est retraité.
- Lancer un `readStream` sans trigger sur serverless : erreur, il faut `availableNow`.
- Faire un batch complet en `append` : doublons à chaque run.
- Prendre l'upload UI pour un pipeline récurrent, ou y glisser un zip / plus de 2 Go / plus de 10 fichiers.
- Oublier que `value` Kafka est binaire.
- Croire que `read_kafka` est interdit hors pipeline : la lecture batch marche partout ; seul le streaming SQL exige un pipeline ou une streaming table.
- Choisir le trigger `continuous` de Spark : non supporté sur Databricks.
- Croire que les fichiers de logs d'audit sont immuables.

## Questions flash
1. Quel trigger transforme un stream Auto Loader en batch incrémental planifiable ?
<details><summary>Réponse</summary>

`trigger(availableNow=True)` : traite tout ce qui est arrivé avant le démarrage, en plusieurs batches, puis s'arrête.
</details>

2. Quel est le trigger par défaut si on n'en précise aucun ?
<details><summary>Réponse</summary>

Un `processingTime` de 0 ms : micro-batches enchaînés en continu, qui sondent la source en permanence.
</details>

3. Quels triggers sont acceptés dans un notebook ou un job serverless ?
<details><summary>Réponse</summary>

`availableNow` (recommandé) et `once` (déprécié). Les autres provoquent `INFINITE_STREAMING_TRIGGER_NOT_SUPPORTED`.
</details>

4. Que contient un checkpoint Structured Streaming ?
<details><summary>Réponse</summary>

Les offsets lus, les commits vers le sink, l'état des opérateurs stateful et les métadonnées (ID de requête, config).
</details>

5. Deux streams peuvent-ils partager un checkpoint ?
<details><summary>Réponse</summary>

Non : « *Each query must have a different checkpoint location* ».
</details>

6. Peut-on passer d'un trigger `processingTime` à `availableNow` sans nouveau checkpoint ?
<details><summary>Réponse</summary>

Oui, le changement de trigger est autorisé entre deux runs.
</details>

7. Limites de l'upload UI vers une table ?
<details><summary>Réponse</summary>

10 fichiers, moins de 2 Go au total, pas de zip/tar, un seul Excel à la fois, compute actif requis.
</details>

8. Limite d'upload d'un fichier vers un volume dans l'UI, et alternative ?
<details><summary>Réponse</summary>

5 Go par fichier ; au-delà, SDK Python (v0.72.0+) ou Files API multipart. Privilège `WRITE VOLUME`.
</details>

9. Lakeflow pipeline : quel mode pour du batch incrémental, quel mode pour la faible latence ?
<details><summary>Réponse</summary>

Triggered (planifié ou manuel) pour le batch incrémental ; continuous pour la faible latence.
</details>

10. Quelle est la règle de choix entre les 3 couches d'ingestion ?
<details><summary>Réponse</summary>

Commencer par la plus managée (connecteurs managés), puis descendre à Lakeflow pipelines, puis à Structured Streaming si le besoin n'est pas couvert.
</details>

## Sources
- https://docs.databricks.com/aws/en/ingestion/ — 3 couches, « start with the most managed layer », options par source
- https://docs.databricks.com/aws/en/ingestion/overview — catégories de connecteurs, upload local
- https://docs.databricks.com/aws/en/structured-streaming/triggers — types de triggers, défaut 0 ms, `once` déprécié, serverless, real-time mode
- https://docs.databricks.com/aws/en/structured-streaming/checkpoints — contenu du checkpoint, règles, changements autorisés
- https://docs.databricks.com/aws/en/connect/streaming/kafka — options Kafka, schéma, « *Streaming with SQL is supported only in Lakeflow pipelines or with streaming tables* », recommandations
- https://docs.databricks.com/aws/en/sql/language-manual/functions/read_kafka — arguments `bootstrapServers`, `subscribe`, batch et streaming
- https://spark.apache.org/docs/latest/structured-streaming-kafka-integration.html — options Spark Kafka (`failOnDataLoss`, offsets par défaut)
- https://docs.databricks.com/aws/en/ingestion/variant — Kafka + `parse_json`
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/production — `availableNow`, checkpoint sans lifecycle policy
- https://docs.databricks.com/aws/en/compute/serverless/limitations — triggers en serverless
- https://docs.databricks.com/aws/en/ingestion/create-or-modify-table — upload UI vers une table
- https://docs.databricks.com/aws/en/ingestion/file-upload/upload-to-volume — upload vers un volume
