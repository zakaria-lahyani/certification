# Bus de messages (Kafka, Event Hubs, Kinesis, Pub/Sub) — Databricks DE Professional
> Fiche détaillée du sujet « Message buses » de la mind map de [02 — Data Ingestion & Acquisition](../02-ingestion-acquisition.md). Section(s) du guide officiel : **Section 2 — Data Ingestion & Acquisition** (« *ingest a variety of data formats [...] from diverse sources such as message buses (Kafka, Kinesis, Pub/Sub) and cloud storage* »).

## L'essentiel en 5 lignes
- **Principe** : un bus livre des **octets** à partir d'une **position** ; on décode le payload, on choisit le départ, le checkpoint garde les offsets.
- **Kafka** : `kafka.bootstrap.servers` + un seul parmi `subscribe` / `subscribePattern` / `assign` ; `startingOffsets` = `latest` en streaming, `earliest` en batch.
- **Préfixe `kafka.`** pour les configs du client Kafka (`kafka.security.protocol`, `kafka.sasl.*`) ; aucun préfixe pour les options Spark (`subscribe`, `startingOffsets`).
- **Service credential UC** (DBR 16.1+, recommandé en standard et serverless) : `databricks.serviceCredential` pour Kafka, alors **aucune** option `kafka.sasl.*`.
- **Kinesis** démarre à `latest` (`trim_horizon` pour l'historique) ; **Pub/Sub** peut livrer doublons et désordre : toujours dédupliquer.

## Kafka : lire et décoder la valeur binaire
### Lecture
```python
from pyspark.sql.functions import col, parse_json

raw = (spark.readStream.format("kafka")
  .option("kafka.bootstrap.servers", "b1:9092,b2:9092")   # host:port séparés par des virgules
  .option("subscribe", "orders,payments")                # ou subscribePattern / assign
  .option("startingOffsets", "earliest")                 # défaut streaming = latest
  .option("maxOffsetsPerTrigger", 500000)                # plafond d'offsets par micro-batch
  .option("includeHeaders", "true")                      # défaut false
  .load())

orders = raw.select(
  col("key").cast("string").alias("key"),
  parse_json(col("value").cast("string")).alias("payload"),  # ou from_json(..., schema) / from_avro
  "topic", "partition", "offset", "timestamp")
```

| Colonne | Type |
|---|---|
| `key` | **binary** |
| `value` | **binary** |
| `topic` | string |
| `partition` | int |
| `offset` | long |
| `timestamp` | timestamp |
| `timestampType` | int |
| `headers` | array (si `includeHeaders = true`) |

- « *The key and the value are always deserialized as byte arrays with the ByteArrayDeserializer* » : il faut toujours **décoder** (`cast("string")`, `from_json`, `parse_json`, `from_avro`, `from_protobuf`). Intégration possible avec un schema registry.
- Pour du JSON à forme variable, `parse_json` vers **VARIANT** évite les échecs de schéma (voir [03 — VARIANT](../03-data-manipulation/04-variant.md)).

### Options du connecteur

| Option | Défaut | Rôle |
|---|---|---|
| `subscribe` / `subscribePattern` / `assign` | — | **Exactement un** : liste de topics, regex Java, JSON de partitions (`{"topicA":[0,1]}`) |
| `startingOffsets` | `latest` (streaming), `earliest` (batch) | Aussi JSON par partition ; ne s'applique qu'à une **nouvelle** requête |
| `startingOffsetsByTimestamp` / `startingTimestamp` | Aucun | Démarrer à une date |
| `endingOffsets` | `latest` | **Batch seulement** ; `-2` (earliest) interdit comme fin |
| `maxOffsetsPerTrigger` | Aucun | Limite d'offsets par micro-batch |
| `minOffsetsPerTrigger` + `maxTriggerDelay` | Aucun / `15m` | Attendre un volume minimum, avec un délai max |
| `minPartitions` | Aucun | Découper les partitions Kafka en plus de tâches Spark |
| `failOnDataLoss` | `true` | Échec si des offsets ont disparu (rétention Kafka dépassée) |
| `groupIdPrefix` | `spark-kafka-source` | Préfixe des consumer groups générés |
| `kafka.group.id` | Aucun | Group ID fixe (à éviter sauf contrainte d'ACL) |
| `includeHeaders` | `false` | Ajoute la colonne `headers` |

- Les offsets consommés vivent dans le **checkpoint** Spark, pas dans les commits du consumer group : supprimer le checkpoint = repartir de `startingOffsets`.
- Métriques de retard : `avgOffsetsBehindLatest`, `maxOffsetsBehindLatest`, `minOffsetsBehindLatest`, `estimatedTotalBytesBehindLatest` (fenêtre de 300 s, option `bytesEstimateWindowLength`). En DBR **17.1+**, les derniers offsets sont lus **après** chaque micro-batch : un petit backlog non nul peut persister sur un topic actif. Supervision : [04 — Tables système](../04-monitoring-alerting/01-tables-systeme.md).

### SQL et pipelines
```sql
CREATE OR REFRESH STREAMING TABLE bronze_orders AS
SELECT CAST(key AS STRING) AS key, parse_json(CAST(value AS STRING)) AS payload,
       topic, partition, offset, timestamp
FROM STREAM read_kafka(
  bootstrapServers => 'b1:9092',
  subscribe => 'orders',
  startingOffsets => 'earliest');
```
- `read_kafka` : table-valued function, DBR **13.3 LTS+**, pour le **batch et le streaming**. En **batch**, un simple `SELECT ... FROM read_kafka(...)` marche aussi en Databricks SQL. En **streaming** (`STREAM read_kafka(...)`), uniquement dans une **streaming table** ou un **pipeline Lakeflow**.
- Options client avec backticks : `` `kafka.security.protocol` => 'SASL_SSL' ``.
- Équivalents : `read_kinesis`, `read_pubsub`.

### Écrire vers Kafka (approfondissement)
```python
(df.selectExpr("CAST(order_id AS STRING) AS key", "to_json(struct(*)) AS value")
   .writeStream.format("kafka")
   .option("kafka.bootstrap.servers", "b1:9092")
   .option("topic", "orders_enriched")              # écrase une éventuelle colonne topic
   .option("checkpointLocation", "/Volumes/main/ops/_ck/kafka_out")
   .start())
```
- Colonne **`value` obligatoire** (STRING ou BINARY) ; `key`, `headers`, `topic`, `partition` optionnelles.
- **Écritures idempotentes par défaut en DBR 13.3 LTS+** : sur un broker < 2.8.0 avec ACL sans `IDEMPOTENT_WRITE`, erreur `Cannot execute transactional method...` → mettre le broker à jour ou `kafka.enable.idempotence = false`.
- Dans un pipeline : `dp.create_sink(...)` (format `kafka`) + `@dp.append_flow` ; voir [01 — Pipelines](../01-code-python-sql/04-pipelines.md).

## Authentification Kafka et service credential UC
### Les méthodes d'authentification Kafka

| Méthode | Options | Quand |
|---|---|---|
| **Service credential UC** | `databricks.serviceCredential = '<nom>'` (+ `databricks.serviceCredential.scope` si non inférable) | **DBR 16.1+**, recommandé sur compute standard (shared) et serverless ; MSK IAM, Event Hubs |
| SASL/PLAIN | `kafka.security.protocol = SASL_SSL`, `kafka.sasl.mechanism = PLAIN`, `kafka.sasl.jaas.config` (`kafkashaded...PlainLoginModule`) | Confluent Cloud, Event Hubs par chaîne de connexion |
| SASL/SCRAM | `SCRAM-SHA-512` ou `SCRAM-SHA-256` + `ScramLoginModule` shaded | Kafka autogéré |
| SSL / mTLS | `kafka.security.protocol = SSL`, `kafka.ssl.truststore.*` (+ `keystore.*` pour mTLS) | Certificats dans un **volume UC**, mots de passe en secrets |
| OAUTHBEARER Entra ID | `SASL_SSL` + `OAUTHBEARER` + `kafka.sasl.login.callback.handler.class` shaded + `kafka.sasl.oauthbearer.token.endpoint.url` | Event Hubs avec client ID / secret (DBR 12.2 LTS+ dedicated, 14.3 LTS+ standard) |
| IAM instance profile | `kafka.sasl.mechanism = AWS_MSK_IAM` | MSK, compute classique |

```python
# Event Hubs (endpoint Kafka) ou MSK IAM avec un service credential UC
df = (spark.readStream.format("kafka")
  .option("kafka.bootstrap.servers", "myns.servicebus.windows.net:9093")
  .option("subscribe", "telemetry")
  .option("databricks.serviceCredential", "eh_reader_cred")
  .load())
```
```sql
SELECT * FROM read_kafka(
  bootstrapServers => 'myns.servicebus.windows.net:9093',
  subscribe => 'telemetry',
  serviceCredential => 'eh_reader_cred');
```

### Règles à connaître
- Avec un service credential, **ne pas définir** : `kafka.sasl.mechanism`, `kafka.sasl.jaas.config`, `kafka.security.protocol`, `kafka.sasl.client.callback.handler.class`, `kafka.sasl.oauthbearer.token.endpoint.url`.
- Le service credential pointe sur un **access connector** (Azure) ou un rôle IAM (AWS) qui porte les droits côté cloud (Azure : rôle intégré *Azure Event Hubs Data Receiver* pour lire). On gouverne qui peut l'utiliser par le privilège UC **`ACCESS`** sur le service credential (ou sa propriété) ; détails : [06 — Moindre privilège UC](../06-security-compliance/01-moindre-privilege-uc.md).
- **Event Hubs** expose son endpoint Kafka sur le port **9093** (« *Port 9093 is the EventHubs Kafka port* »). Le `:9092` des exemples génériques est le port Kafka habituel, pas celui d'Event Hubs.
- **Classes shaded** : toute classe citée dans `kafka.sasl.jaas.config`, `kafka.sasl.login.callback.handler.class`, `kafka.sasl.client.callback.handler.class` doit commencer par **`kafkashaded.`** (ex. `kafkashaded.org.apache.kafka.common.security.plain.PlainLoginModule`), sinon erreur **`RESTRICTED_STREAMING_OPTION_PERMISSION_ENFORCED`**.
- Entra ID par **certificat** : non supporté ; pas d'Entra ID client secret dans les pipelines **avec** Unity Catalog (utiliser le service credential).
- Mots de passe : `dbutils.secrets.get(...)` en Python, `secret('scope', 'key')` en SQL ; jamais en clair.
- Diagnostic Event Hubs : `Failed to create a new KafkaAdminClient` = tenant, client ID ou serveur erroné ; « *No records* » = mauvais topic ou `startingOffsets = latest` sur un topic sans nouveaux messages.

## Kinesis : position initiale et modes de consommation
```python
kin = (spark.readStream.format("kinesis")
  .option("streamName", "clickstream")           # ou streamARN (DBR 16.1+), pas les deux
  .option("region", "eu-west-1")
  .option("initialPosition", "trim_horizon")     # défaut : latest
  .option("serviceCredential", "kinesis_cred")   # DBR 16.1+
  .load())
events = kin.selectExpr("CAST(data AS STRING) AS json", "approximateArrivalTimestamp")
```

| Option | Défaut | À retenir |
|---|---|---|
| `streamName` / `streamARN` | — | **L'un ou l'autre** ; `streamARN` en DBR 16.1+ ; DBR 19+ : liste séparée par des virgules (nouveaux streams lus depuis le plus ancien offset) |
| `region` | Région résolue localement | |
| `initialPosition` | **`latest`** | `trim_horizon` (= earliest), `at_timestamp` |
| `consumerMode` | `polling` | `efo` (Enhanced Fan-Out), DBR 11.3 LTS+ |
| `maxFetchRate` | `1.0` (max `2.0`) | Mo/s par shard |
| `maxRecordsPerFetch` | `10000` | |
| `fetchBufferSize` | `20gb` | |
| `failOnDataLoss` | — | DBR 19+, `false` pour sauter les enregistrements illisibles |

- **Polling** : 5 appels `GetRecords` par seconde et par shard, partagés entre lecteurs ; `minFetchPeriod` ≥ 200 ms × N requêtes sur le même stream.
- **EFO** : « *dedicated throughput of 2 MB/s per shard per consumer (maximum of 20 consumers per stream)* », push au lieu de pull ; `requireConsumerDeregistration = true` pour désenregistrer le consumer à l'arrêt.
- **Resharding** à la hausse sans redémarrer le stream.
- Auth : service credential (16.1+), connexion UC, instance profile, `roleArn`, `awsAccessKey` + `awsSecretKey` (en secrets).
- `Trigger.AvailableNow` supporté en DBR **13.1+** (indispensable en serverless).
- Écrire vers Kinesis : `foreach` sink, **at-least-once** seulement.

## Pub/Sub : doublons et désordre possibles
```python
ps = (spark.readStream.format("pubsub")
  .option("subscriptionId", "orders-sub")         # créée si absente (rôle editor)
  .option("topicId", "orders")
  .option("projectId", "acme-prod")
  .option("serviceCredential", "gcp_pubsub_cred") # DBR 16.1+ ; sinon clientEmail, clientId, privateKey, privateKeyId
  .load())

dedup = (ps.selectExpr("messageId", "CAST(payload AS STRING) AS body",
                       "timestamp_millis(publishTimestampInMillis) AS published_at")
           .withWatermark("published_at", "10 minutes")
           .dropDuplicatesWithinWatermark(["messageId"]))
```

| Colonne | Type |
|---|---|
| `messageId` | string |
| `payload` | binaire (`ArrayType[ByteType]`) |
| `attributes` | string (JSON clé/valeur) |
| `publishTimestampInMillis` | long |

| Option | Défaut |
|---|---|
| `subscriptionId`, `topicId`, `projectId` | **Requis** |
| `deleteSubscriptionOnStreamStop` | `false` (exige le rôle editor) |
| `numFetchPartitions` | Moitié des executors au démarrage |
| `maxRecordsPerFetch` | `1000` |
| `maxFetchPeriod` | `10s` |
| `maxBytesPerTrigger` | Aucun |

- Rôles GCP : `roles/pubsub.viewer` (ou `roles/viewer`) + `roles/pubsub.subscriber` requis ; `roles/pubsub.editor` optionnel (création de souscription, suppression à l'arrêt). Rôles au niveau ressource : sur le topic **et** la souscription.
- « *exactly-once processing semantics for rows from the subscriber* », mais « *Pub/Sub might publish duplicate rows, or rows might arrive to the subscriber out of order* » → dédupliquer (`dropDuplicatesWithinWatermark`, AUTO CDC avec `SEQUENCE BY`).
- `availableNow` : traite ce qui a été publié **avant** l'horodatage de démarrage du batch.
- Pas de `spark.speculation`. Métriques : `numDuplicatesSinceStreamStart`, `numRecordsReadyToProcess`.

## Serverless, pipelines et choix d'architecture
- Serverless : `trigger(availableNow=True)` pour Kafka, Kinesis (13.1+) et Pub/Sub ; basse latence → **pipeline Lakeflow en mode continu** ou job continu.
- Pipeline déclaratif : streaming table sur `read_kafka` / `spark.readStream.format("kafka")`, puis AUTO CDC si le topic porte du CDC Debezium ([03 — CDC pipelines](03-cdc-pipelines.md)).
- Kafka Connect / Debezium vs Lakeflow Connect : si la source est une **base** SQL Server/MySQL/PostgreSQL et que l'énoncé dit « *minimal custom code* », la réponse est **Lakeflow Connect** ([04](04-lakeflow-connect.md)), pas un Kafka maison.

## Tableaux de comparaison / de décision

| | Kafka / Event Hubs / MSK | Kinesis | Pub/Sub |
|---|---|---|---|
| Format | `kafka` | `kinesis` | `pubsub` |
| Identifiant | `subscribe` / `subscribePattern` / `assign` | `streamName` / `streamARN` | `subscriptionId` + `topicId` + `projectId` |
| Payload | `value` binary | `data` binary | `payload` binaire |
| Départ par défaut (streaming) | `latest` | `latest` | Souscription (créée si absente) |
| Revenir au début | `startingOffsets = earliest` | `initialPosition = trim_horizon` | Souscription existante / nouvelle |
| Débit | `maxOffsetsPerTrigger` | `maxFetchRate`, `maxRecordsPerFetch` | `maxBytesPerTrigger`, `maxRecordsPerFetch` |
| Service credential | `databricks.serviceCredential` | `serviceCredential` | `serviceCredential` |
| SQL | `read_kafka` | `read_kinesis` | `read_pubsub` |
| Piège | Préfixe `kafka.`, classes shaded | EFO : 20 consumers | Doublons, désordre |

| Énoncé | Réponse |
|---|---|
| « *no secrets in code, governed by UC* », serverless | Service credential UC (DBR 16.1+) |
| Premier run qui ne renvoie rien | `startingOffsets = earliest` / `initialPosition = trim_horizon` |
| Micro-batches trop gros au rattrapage | `maxOffsetsPerTrigger` |
| Topics créés dynamiquement `orders_*` | `subscribePattern = "orders_.*"` |
| Échec « offsets were out of range » après rétention Kafka | Données perdues : `failOnDataLoss = false` seulement si la perte est acceptée, sinon recharger |
| Plusieurs applis consomment le même stream Kinesis à plein débit | `consumerMode = efo` |

## Pièges d'examen
- **Oublier le `cast`** : `value` est binaire, `from_json(col("value"), schema)` sans `cast("string")` échoue.
- **Stream Kafka vide au premier lancement** : `startingOffsets` vaut `latest` en streaming.
- **`bootstrap.servers` sans préfixe** ou **`kafka.subscribe`** : c'est `kafka.bootstrap.servers` et `subscribe`.
- **Combiner `subscribe` et `subscribePattern`** : un seul des trois modes.
- **Service credential + `kafka.sasl.jaas.config`** : à ne pas combiner.
- **Classe `org.apache.kafka...` non shaded** dans la config JAAS : `RESTRICTED_STREAMING_OPTION_PERMISSION_ENFORCED`.
- **Changer `startingOffsets` pour rejouer** sur un checkpoint existant : ignoré ; il faut un nouveau checkpoint.
- **Croire que Pub/Sub garantit l'unicité** : doublons et désordre possibles, dédupliquer.
- **Kinesis : `streamName` et `streamARN` ensemble** : interdit.
- **Trigger par défaut (`processingTime`) en serverless** : seul `availableNow` est supporté.

## Questions flash
1. Défaut de `startingOffsets` en streaming et en batch ?
<details><summary>Réponse</summary>

`latest` en streaming, `earliest` en batch.
</details>

2. Type des colonnes `key` et `value` lues depuis Kafka ?
<details><summary>Réponse</summary>

**binary** : à décoder avec `cast("string")`, `from_json`, `parse_json` ou `from_avro`.
</details>

3. Quelle version DBR pour `databricks.serviceCredential`, et quelles options faut-il alors omettre ?
<details><summary>Réponse</summary>

DBR **16.1+** ; ne pas définir `kafka.sasl.mechanism`, `kafka.sasl.jaas.config`, `kafka.security.protocol`, `kafka.sasl.client.callback.handler.class` (ni `kafka.sasl.oauthbearer.token.endpoint.url`).
</details>

4. Quelle erreur si on met une classe non shaded dans `kafka.sasl.jaas.config` ?
<details><summary>Réponse</summary>

`RESTRICTED_STREAMING_OPTION_PERMISSION_ENFORCED` : il faut le préfixe `kafkashaded.`.
</details>

5. Valeur par défaut de `failOnDataLoss` pour Kafka ?
<details><summary>Réponse</summary>

`true` : la requête échoue si des offsets attendus ont disparu.
</details>

6. Défaut de `initialPosition` Kinesis, et comment lire depuis le début ?
<details><summary>Réponse</summary>

`latest` ; `trim_horizon` pour le plus ancien enregistrement disponible (ou `at_timestamp`).
</details>

7. Débit et limite de consumers en Kinesis EFO ?
<details><summary>Réponse</summary>

2 MB/s par shard et par consumer, 20 consumers max par stream.
</details>

8. Options requises pour Pub/Sub ?
<details><summary>Réponse</summary>

`subscriptionId`, `topicId`, `projectId` (+ authentification : `serviceCredential` en DBR 16.1+ ou `clientEmail`, `clientId`, `privateKey`, `privateKeyId`).
</details>

9. Que doit faire le pipeline aval d'une source Pub/Sub ?
<details><summary>Réponse</summary>

Gérer les **doublons** et le **désordre** : `dropDuplicatesWithinWatermark` sur `messageId`, ou AUTO CDC avec `SEQUENCE BY`.
</details>

10. Colonne obligatoire pour écrire vers Kafka, et comportement d'idempotence en DBR 13.3+ ?
<details><summary>Réponse</summary>

`value` (STRING ou BINARY) ; écritures **idempotentes par défaut** (désactivables par `kafka.enable.idempotence = false` sur vieux brokers avec ACL).
</details>

## Sources
- https://docs.databricks.com/aws/en/connect/streaming/kafka — options de souscription, schéma `key`/`value` binary, écriture, idempotence DBR 13.3+, `read_kafka`, métriques de retard
- https://docs.databricks.com/aws/en/connect/streaming/kafka/authentication — service credential (DBR 16.1+, MSK IAM), options interdites, SASL/SCRAM/SSL, classes `kafkashaded`
- https://learn.microsoft.com/en-us/azure/databricks/connect/streaming/kafka/authentication — Event Hubs avec service credential, `databricks.serviceCredential.scope`, OAUTHBEARER Entra ID, port 9093
- https://docs.databricks.com/aws/en/spark/api-options — défauts Kafka (`startingOffsets`, `failOnDataLoss`, `maxTriggerDelay`, `groupIdPrefix`), Kinesis (`initialPosition`, `consumerMode`, `maxFetchRate`), Pub/Sub (`deleteSubscriptionOnStreamStop`, `maxRecordsPerFetch`, `maxFetchPeriod`)
- https://docs.databricks.com/aws/en/connect/streaming/kinesis — `streamName`/`streamARN`, EFO, polling, `AvailableNow` DBR 13.1+, resharding, écriture at-least-once
- https://docs.databricks.com/aws/en/connect/streaming/pub-sub — options requises, rôles, schéma, doublons et désordre, `availableNow`, `read_pubsub`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/read_kafka — `read_kafka` en batch et en streaming, DBR 13.3 LTS+
- https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-services/use-service-credentials — privilège `ACCESS` (ou propriété) pour utiliser un service credential
