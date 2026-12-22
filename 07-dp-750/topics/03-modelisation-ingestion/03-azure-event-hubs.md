# Ingérer depuis Azure Event Hubs — DP-750
> Fiche détaillée du sujet « Event Hubs » de [03 — Modélisation et ingestion](../03-modelisation-ingestion.md). Objectif(s) officiel(s) : **Ingest streaming data from Azure Event Hubs** ; **Ingest data by using Spark Structured Streaming** ; **Ingest data by using Lakeflow Spark Declarative Pipelines, including Auto Loader**.

## L'essentiel en 5 lignes
- Principe : Azure Databricks lit Event Hubs par son **endpoint Kafka** (`<namespace>.servicebus.windows.net:9093`) avec le connecteur Kafka de Structured Streaming.
- Endpoint Kafka disponible en **Standard, Premium, Dedicated** ; **pas en Basic**. Namespace = cluster Kafka, event hub = topic.
- Authentification : **service credential UC** (recommandé, sans secret), ou SAS (`$ConnectionString`) lu dans un **secret scope**, ou OAuth Entra.
- Les pipelines Lakeflow ne peuvent **pas** utiliser la bibliothèque `azure-eventhubs-spark` (format `eventhubs`) : pas dans le runtime, et pas de JVM tierce.
- Alternative batch : **Event Hubs Capture** écrit des fichiers **Avro** dans ADLS Gen2, puis Auto Loader les ingère.

## Event Hubs vu par un data engineer Databricks
### Correspondance des concepts

| Apache Kafka | Azure Event Hubs |
|---|---|
| Cluster | **Namespace** |
| Topic | **Event hub** |
| Partition | Partition |
| Consumer group | Consumer group |
| Offset | Offset |

- Event Hubs parle trois protocoles en même temps : AMQP, HTTP et Kafka (clients Kafka **1.0+**). On peut écrire en AMQP et lire en Kafka.
- Livraison **at-least-once** : un consommateur peut recevoir un événement plusieurs fois. Côté Databricks, prévoir une déduplication (clé métier, `dropDuplicatesWithinWatermark`, `MERGE` ou AUTO CDC).

### Niveaux (tiers) et limites utiles à l'examen

| Limite | Basic | Standard | Premium | Dedicated |
|---|---|---|---|---|
| Endpoint Kafka | **Non** | Oui | Oui | Oui |
| Rétention maximale | 1 jour | **7 jours** | 90 jours | 90 jours |
| Partitions par event hub | 32 | 32 | 100 | 1 024 |
| Consumer groups par event hub | 1 | 20 | 100 | 1 000 |
| Taille max d'une publication | 256 Ko | 1 Mo | 1 Mo | 20 Mo |
| Capture | Non | Payante (par TU) | Incluse | Incluse |
| Unité de capacité | TU (40 max) | TU (40 max) | PU (16 max) | CU |

- Une **throughput unit** (TU) donne 1 Mo/s ou 1 000 événements/s en entrée, 2 Mo/s ou 4 096 événements/s en sortie. **Auto-Inflate** augmente les TU automatiquement en Standard.
- Les consumer groups Kafka n'ont pas besoin d'être créés à l'avance (1 000 par namespace en Standard et au-dessus).
- Conséquence pratique : un stream Databricks arrêté plus longtemps que la **rétention** (7 jours en Standard) perd des événements ; `failOnDataLoss` décide alors si la requête échoue.

## Lire Event Hubs avec Structured Streaming (endpoint Kafka)
### Méthode 1 : SAS + secret scope (exemple de la doc Azure Databricks)
```python
EH_NAMESPACE = "evh-lab03"
EH_NAME      = "orders"                      # l'event hub = le topic Kafka
KEY_NAME     = "listen-only"                 # politique SAS avec le seul droit Listen
KEY_VALUE    = dbutils.secrets.get(scope="lab03", key="eh-listen-key")
EH_CONN_STR  = (f"Endpoint=sb://{EH_NAMESPACE}.servicebus.windows.net/;"
                f"SharedAccessKeyName={KEY_NAME};SharedAccessKey={KEY_VALUE}")

kafka_options = {
  "kafka.bootstrap.servers": f"{EH_NAMESPACE}.servicebus.windows.net:9093",
  "subscribe": EH_NAME,
  "kafka.security.protocol": "SASL_SSL",
  "kafka.sasl.mechanism": "PLAIN",
  "kafka.sasl.jaas.config":
    f'kafkashaded.org.apache.kafka.common.security.plain.PlainLoginModule required '
    f'username="$ConnectionString" password="{EH_CONN_STR}";',
  "startingOffsets": "earliest",
  "maxOffsetsPerTrigger": "50000",
}

raw = spark.readStream.format("kafka").options(**kafka_options).load()
```
- `username` vaut littéralement **`$ConnectionString`** ; le mot de passe est la chaîne de connexion.
- Classe **`kafkashaded.`…`PlainLoginModule`** : sans le préfixe `kafkashaded`, erreur sur le compute standard et serverless (voir DE Pro).
- La chaîne de connexion n'a pas besoin d'`EntityPath` avec le connecteur Kafka : le topic est donné par `subscribe`.
- La politique `RootManageSharedAccessKey` (manage, send, listen) est créée par défaut sur chaque namespace. Pour un lecteur, la doc recommande une **politique Listen seulement**.
- Les jetons SAS **générés** ne sont pas acceptés sur l'endpoint Kafka : il faut la chaîne de connexion d'une politique.
- La clé peut venir d'un secret scope **adossé à Azure Key Vault** : le code est le même (`dbutils.secrets.get`), seule la création du scope change (topic 02 de la DP-750).

### Méthode 2 : service credential Unity Catalog (sans secret)
```python
raw = (spark.readStream.format("kafka")
       .option("kafka.bootstrap.servers", "evh-lab03.servicebus.windows.net:9093")
       .option("subscribe", "orders")
       .option("databricks.serviceCredential", "eh_reader_cred")
       .load())
```
- Le service credential pointe sur un **Access Connector for Azure Databricks** dont l'identité managée a le rôle **Azure Event Hubs Data Receiver** sur le namespace ou l'event hub.
- DBR **16.1+** ; recommandé en compute standard (*shared compute* dans le vocabulaire du programme) et en serverless. **Aucune** option `kafka.sasl.*` ni `kafka.security.protocol` en plus.
- C'est la réponse aux énoncés « pas de chaîne de connexion ni de secret dans le code, accès gouverné par UC ». Détail et autres méthodes (OAUTHBEARER Entra avec client secret) : [DE Pro — Bus de messages](../../../02-databricks-de-professional/topics/02-ingestion-acquisition/02-message-buses.md).

### Méthode 3 : OAuth 2.0 Entra ID
- Event Hubs recommande OAuth plutôt que SAS : « *superior security and ease of use* ». Côté client Kafka : `SASL_SSL` + `OAUTHBEARER`.
- Avec un service principal Entra (client ID + secret dans un secret scope), on utilise le callback handler shaded de Databricks (voir DE Pro). Dans un pipeline **avec Unity Catalog**, préférer le service credential.

### Ce que renvoie la source
| Colonne | Type | Usage |
|---|---|---|
| `key`, `value` | binary | `CAST(value AS STRING)`, puis `from_json` ou `parse_json` (VARIANT) |
| `topic` | string | Nom de l'event hub |
| `partition`, `offset` | int, long | Position ; dédoublonnage technique |
| `timestamp` | timestamp | Heure d'enqueue dans Event Hubs |

```python
from pyspark.sql.functions import col, from_json, to_date

schema = "order_id BIGINT, customer_id STRING, amount DECIMAL(10,2), event_ts TIMESTAMP"
bronze = (raw.select(col("value").cast("string").alias("json"),
                     col("timestamp").alias("eh_enqueued_ts"), "partition", "offset")
             .withColumn("data", from_json("json", schema))
             .select("data.*", "eh_enqueued_ts", "partition", "offset"))

(bronze.writeStream
   .option("checkpointLocation", "/Volumes/prod/bronze/_checkpoints/orders_eh")
   .trigger(availableNow=True)                    # incrémental planifié ; en continu : sans trigger
   .toTable("prod.bronze.orders_eh"))
```

### Options qui reviennent dans les questions
| Option | Défaut | À retenir |
|---|---|---|
| `startingOffsets` | **`latest`** en streaming | Un premier run sur un event hub déjà rempli ne lit rien ; `earliest` pour reprendre la rétention. Ignoré une fois le checkpoint créé |
| `maxOffsetsPerTrigger` | Non défini | Plafonne le nombre d'offsets par micro-batch (lissage) |
| `failOnDataLoss` | `true` | Échoue si des offsets ont expiré (rétention dépassée) ; `false` = continuer en acceptant la perte |
| `subscribe` / `subscribePattern` / `assign` | — | Un seul des trois |
| `kafka.group.id` | Généré par requête | Spark gère les offsets dans le **checkpoint**, pas dans le consumer group |

- Un checkpoint **par requête**, sur un stockage durable (volume UC ou ADLS). Supprimer le checkpoint = repartir de `startingOffsets`.
- Parallélisme : par défaut, une partition Event Hubs = une tâche Spark. 32 partitions Standard = 32 tâches au plus en lecture ; la partition est fixée à la création en Standard.

## Event Hubs dans un pipeline Lakeflow (SDP)
```python
from pyspark import pipelines as dp
from pyspark.sql.functions import col, from_json

@dp.table(
  comment="Événements de commandes depuis Event Hubs",
  table_properties={"quality": "bronze", "pipelines.reset.allowed": "false"},
)
@dp.expect("payload_ok", "data IS NOT NULL")
def orders_eh_raw():
    return (spark.readStream.format("kafka")
            .options(**kafka_options)            # options lues dans la configuration du pipeline
            .load()
            .select(from_json(col("value").cast("string"), schema).alias("data"),
                    col("timestamp").alias("eh_enqueued_ts")))
```
- La doc Azure Databricks dit : le connecteur Event Hubs de Structured Streaming « *is not available as part of Databricks Runtime, and Lakeflow pipelines don't allow you to use third-party JVM libraries* ». Dans un pipeline, c'est donc **toujours** l'endpoint Kafka.
- Paramètres : dans la **configuration** du pipeline (`spark.conf.get("…")`), pas en dur dans le code.
- **`pipelines.reset.allowed = false`** : un *full refresh* du pipeline ne vide pas cette table. Indispensable pour un bronze dont la source n'a que 7 jours de rétention : on ne pourrait pas la relire.
- SQL : `STREAM read_kafka(bootstrapServers => '…:9093', subscribe => 'orders', serviceCredential => 'eh_reader_cred')` dans une streaming table.

## Event Hubs Capture + Auto Loader : la voie « fichiers »
| | Lecture directe (Kafka) | Capture → ADLS → Auto Loader |
|---|---|---|
| Latence | Secondes | Minutes (fenêtre de capture) |
| Rejouer au-delà de la rétention | Non | **Oui** : les fichiers restent dans ADLS |
| Compute Databricks | Stream actif ou `availableNow` fréquent | Batch planifié possible (file arrival trigger) |
| Quota de sortie Event Hubs | Consommé | **Non consommé** (Capture lit le stockage interne) |
| Format | Message brut (`value` binaire) | **Avro** (corps dans le champ `Body`) ; Parquet via l'éditeur sans code de Stream Analytics |

- Capture : Standard (payante), Premium et Dedicated (incluse). Fenêtre de **temps** et de **taille**, « *first wins* ». Chemin : `{Namespace}/{EventHub}/{PartitionId}/{Year}/{Month}/{Day}/{Hour}/{Minute}/{Second}`.
- Capture écrit des **fichiers vides** quand il n'y a pas de données, et ne capture que les événements arrivés **après** son activation.
- Pour configurer Capture vers un compte de stockage, il faut un rôle avec l'écriture de conteneurs et de blobs (par exemple **Storage Blob Data Owner**).

```python
from pyspark.sql.functions import col
capt = (spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "avro")
        .option("cloudFiles.schemaLocation", "/Volumes/prod/bronze/_schemas/eh_capture")
        .load("abfss://capture@stlake.dfs.core.windows.net/evh-lab03/orders/")
        .select(col("Body").cast("string").alias("json"), "EnqueuedTimeUtc"))
```
- Le nom exact des champs Avro (`Body`, `EnqueuedTimeUtc`…) est à confirmer sur un fichier réel (voir Points non confirmés). Filtrer les fichiers vides n'est pas nécessaire : ils ne contiennent aucune ligne.

## L'ancienne bibliothèque `azure-eventhubs-spark` (format `eventhubs`)
- Bibliothèque Maven open source (`com.microsoft.azure:azure-eventhubs-spark_2.12`, dernière version affichée 2.3.22). Le module Microsoft Learn la présente encore comme « *native Event Hubs connector* ».
- Schéma différent : charge utile dans **`body`** (et non `value`), plus `partition`, `offset`, `sequenceNumber`, `enqueuedTime`, `publisher`, `partitionKey`, `properties`, `systemProperties`. Options `eventhubs.connectionString`, `eventhubs.consumerGroup`, `eventhubs.startingPosition`.
- Elle **n'est pas** dans le Databricks Runtime et **ne fonctionne pas** dans les pipelines Lakeflow. Sur un cluster classique, il faut l'installer comme bibliothèque Maven.
- À l'examen : reconnaître le format `eventhubs` et la colonne `body`, mais choisir l'endpoint Kafka dès qu'il est question de pipeline Lakeflow, de serverless ou de gouvernance UC.

## Tableaux de comparaison / de décision
| L'énoncé dit… | Réponse |
|---|---|
| « Namespace Event Hubs Basic, le stream Kafka n'arrive pas à se connecter » | Le tier Basic n'a pas d'endpoint Kafka : passer en Standard ou plus |
| « Pas de secret dans le code, accès gouverné par UC, serverless » | Service credential UC (`databricks.serviceCredential`) + rôle Event Hubs Data Receiver sur l'access connector |
| « Lire depuis un pipeline Lakeflow » | Connecteur Kafka sur l'endpoint Event Hubs, jamais `format("eventhubs")` |
| « Premier run : 0 ligne alors que l'event hub contient des données » | `startingOffsets` vaut `latest` par défaut : mettre `earliest` (avant le premier checkpoint) |
| « Le stream a été arrêté 10 jours sur un namespace Standard » | Données au-delà de la rétention (7 jours max) perdues ; `failOnDataLoss` contrôle l'échec |
| « Garder un historique brut rejouable au-delà de la rétention, à faible coût » | Event Hubs Capture (Avro) vers ADLS, puis Auto Loader |
| « Un full refresh ne doit pas vider le bronze » | `pipelines.reset.allowed = false` sur la table |
| « Doublons occasionnels dans le bronze » | Livraison at-least-once : dédupliquer en silver (clé métier, watermark) |

## Pièges d'examen
- Pointer `kafka.bootstrap.servers` sur le port **9092** : Event Hubs écoute en Kafka sur **9093**.
- Utiliser le tier **Basic** : pas d'endpoint Kafka, pas de Capture.
- Mettre `subscribe` sur le **namespace** : le topic Kafka est l'**event hub**.
- Oublier le préfixe `kafkashaded.` dans `kafka.sasl.jaas.config`.
- Combiner `databricks.serviceCredential` avec des options `kafka.sasl.*` : avec un service credential, aucune option SASL.
- Utiliser `format("eventhubs")` dans un pipeline Lakeflow : bibliothèque absente du runtime, JVM tierce interdite.
- Lire la colonne `body` d'une source Kafka : c'est `value` (binaire) ; `body` est la colonne de l'ancienne bibliothèque `eventhubs`.
- Croire que changer `startingOffsets` relit l'historique d'un stream déjà démarré : le checkpoint prime.
- Penser qu'Event Hubs garantit exactly-once : il livre au moins une fois ; Spark garantit l'exactly-once vers Delta grâce au checkpoint, mais pas l'absence de doublons envoyés par le producteur.
- Utiliser `RootManageSharedAccessKey` pour un lecteur : créer une politique **Listen** seulement.

## Questions flash
1. Quel est le port de l'endpoint Kafka d'Event Hubs ?
<details><summary>Réponse</summary>

9093 (`<namespace>.servicebus.windows.net:9093`).
</details>

2. Quels tiers d'Event Hubs exposent l'endpoint Kafka ?
<details><summary>Réponse</summary>

Standard, Premium et Dedicated. Pas Basic.
</details>

3. Que met-on dans `username` du JAAS avec une authentification SAS ?
<details><summary>Réponse</summary>

La chaîne littérale `$ConnectionString` ; le mot de passe est la chaîne de connexion de la politique.
</details>

4. Pourquoi un pipeline Lakeflow ne peut-il pas utiliser `format("eventhubs")` ?
<details><summary>Réponse</summary>

La bibliothèque `azure-eventhubs-spark` n'est pas dans le Databricks Runtime, et les pipelines n'autorisent pas les bibliothèques JVM tierces.
</details>

5. Quel rôle Azure donner à l'access connector derrière un service credential qui lit Event Hubs ?
<details><summary>Réponse</summary>

**Azure Event Hubs Data Receiver** (sur le namespace ou l'event hub).
</details>

6. Quelle est la rétention maximale d'un event hub Standard ?
<details><summary>Réponse</summary>

7 jours (Basic : 1 jour ; Premium et Dedicated : 90 jours).
</details>

7. Dans quel format Event Hubs Capture écrit-il ?
<details><summary>Réponse</summary>

Avro (Parquet possible via l'éditeur sans code de Stream Analytics).
</details>

8. Que vaut `startingOffsets` par défaut en streaming ?
<details><summary>Réponse</summary>

`latest` : seuls les nouveaux événements sont lus au premier démarrage.
</details>

9. Où Spark stocke-t-il la position de lecture dans Event Hubs ?
<details><summary>Réponse</summary>

Dans le **checkpoint** de la requête (pas dans le consumer group).
</details>

10. Quelle propriété protège une table bronze d'un full refresh du pipeline ?
<details><summary>Réponse</summary>

`pipelines.reset.allowed = false`.
</details>

## Points non confirmés
- Le **connecteur managé Kafka** de Lakeflow Connect (Beta) ne mentionne pas Event Hubs comme source : son usage avec l'endpoint Kafka d'Event Hubs est à vérifier.
- Les noms exacts des champs Avro de Capture (`Body`, `EnqueuedTimeUtc`, `SequenceNumber`…) viennent du schéma Capture habituel ; la page relue renvoie à une page dédiée non relue (à vérifier).
- La compatibilité de `azure-eventhubs-spark` (artefacts Scala 2.11 et 2.12) avec les runtimes récents n'est pas documentée sur le dépôt (à vérifier).
- Le défaut « une partition Kafka = une tâche Spark » est le comportement standard du connecteur Kafka de Spark (option `minPartitions` pour en créer plus) ; non relu sur la doc Azure Databricks.

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/ldp/event-hubs — Event Hubs comme source de pipeline : endpoint Kafka, bibliothèque `eventhubs` non disponible, politique Listen, secret scope, `pipelines.reset.allowed`, configuration du pipeline
- https://learn.microsoft.com/en-us/azure/event-hubs/azure-event-hubs-apache-kafka-overview — tiers Standard/Premium/Dedicated, Kafka 1.0+, correspondance des concepts, SAS (`$ConnectionString`) et OAuth, at-least-once
- https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-quotas — rétention, partitions, consumer groups, taille d'événement, TU, Capture par tier
- https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-capture-overview — Avro, Parquet via Stream Analytics, fenêtres « first wins », nommage, fichiers vides, quota de sortie, rôle de stockage
- https://learn.microsoft.com/en-us/azure/databricks/connect/streaming/kafka/authentication — service credential, OAUTHBEARER, port 9093 (déjà relu pour la fiche DE Pro)
- https://learn.microsoft.com/en-us/azure/databricks/ingestion/lakeflow-connect/kafka — connecteur managé Kafka (Beta), service credential, limites
- https://learn.microsoft.com/en-us/training/modules/ingest-data-into-unity-catalog/6-ingest-data-spark-structured-streaming — angle Microsoft : Kafka et Event Hubs, connecteur `eventhubs` et colonne `body`, checkpoints, triggers
- https://github.com/Azure/azure-event-hubs-spark/blob/master/docs/structured-streaming-eventhubs-integration.md — schéma de la source `eventhubs`
