# 3. Modélisation et ingestion — part de 30–35 %
> DP-750 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-03)

Ce topic couvre deux blocs de la section *Prepare and process data* (30–35 % pour toute la section, partagés avec le topic 04) : **Design and implement data modeling in Unity Catalog** et **Ingest data into Unity Catalog**. Presque tout le contenu Databricks a déjà été vu en DE Associate et DE Pro. Ce qui est nouveau : l'**angle Microsoft** (raisonner à partir des exigences), **Azure Data Factory**, **Azure Event Hubs**, les **SCD 0 à 3** et les **tables d'historique**.

## Le principe
- **En une phrase :** partir des exigences (volume, fraîcheur, capacités de la source, consommateurs), puis choisir dans l'ordre l'extraction, l'outil le plus managé, le format et le type de table, le layout, et la façon de garder l'historique.
- **L'image à retenir :** un entrepôt logistique. Les camions (ADF, Event Hubs, Lakeflow Connect) livrent au **quai** (ADLS, bronze) ; le **cariste** (Auto Loader, pipeline) range sans jamais traiter deux fois le même colis (checkpoint) ; les **rayonnages** sont rangés par ce qu'on cherche le plus (liquid clustering) ; le **registre** garde chaque mouvement (CDF, SCD 2), et l'on n'emballe en lots (agrégats) qu'après avoir gardé les pièces à l'unité (grain atomique).
- **La question à se poser à l'examen :** « Quelle exigence l'énoncé met-il en avant : supprimer, rejouer, interopérer, réduire le coût, ne pas exposer de secret, garder l'historique ? » Puis : « Quelle est l'option **la plus managée** qui la satisfait ? »

### Arbre de décision

| L'énoncé dit… | Réponse (pourquoi) |
|---|---|
| Les **deletes** de la base source doivent se retrouver dans le lakehouse | **CDC** : Lakeflow Connect (CDC ou CT) ou CDF + AUTO CDC (un incrémental par `updated_at` ne voit pas les suppressions) |
| Pas de CDC sur la base, colonne `modified_at` fiable, fraîcheur horaire | Connecteur **query-based** ou incrémental par watermark (pas de streaming continu) |
| Base **on-premises** sans connectivité directe, ADF déjà utilisé | ADF Copy activity sur **self-hosted IR** → ADLS Gen2 → **Auto Loader** |
| Salesforce, Dynamics 365, ServiceNow, « minimum de maintenance » | **Lakeflow Connect**, connecteur managé (le plus managé d'abord) |
| Des millions de fichiers JSON arrivent en continu dans ADLS, le schéma évolue | **Auto Loader** (`cloudFiles`), dans un pipeline SDP ou en Structured Streaming |
| Chargement **ponctuel** de quelques To de Parquet, équipe SQL | **`COPY INTO`** (idempotent, pas de checkpoint à gérer) ou CTAS |
| Lire Azure **Event Hubs** depuis un pipeline Lakeflow | Connecteur **Kafka** sur `<ns>.servicebus.windows.net:9093` (jamais `format("eventhubs")`) |
| Event Hubs, « aucun secret dans le code, gouverné par UC » | **Service credential** UC (access connector avec *Azure Event Hubs Data Receiver*) |
| Trino et Snowflake doivent **lire et écrire** les mêmes tables | Table **Iceberg managée** (Iceberg REST catalog d'UC) ; sinon Delta par défaut |
| Table de 300 Go filtrée sur `customer_id` et `order_date` | **Liquid clustering** `CLUSTER BY (customer_id, order_date)`, pas de partition sous 1 To |
| Analyser les ventes par **région du client au moment de la vente** | **SCD 2** (clé de substitution, `valid_from` / `valid_to`) |
| Corriger une faute dans l'email d'un client | **SCD 1** (écraser) |
| Audit de **chaque** changement de ligne pendant plusieurs années | **CDF** + table d'historique persistée (le time travel ne garde que 7 jours de fichiers par défaut) |
| Besoin futur d'analyses plus fines que l'horaire, incertain | Grain **atomique**, agrégats en **materialized views** |
| Fichiers JSON historiques dans ADLS à exposer sans copie | Table **externe** au format JSON (les tables managées sont Delta ou Iceberg) |

## Fiches détaillées par sujet
- [Concevoir l'ingestion](03-modelisation-ingestion/01-conception-ingestion.md) — démarche Microsoft en 4 étapes, types d'extraction, formats source, zone d'atterrissage ADLS, format de table, batch ou streaming, choix d'outil, managée ou externe sur Azure
- [Azure Data Factory avec Azure Databricks](03-modelisation-ingestion/02-azure-data-factory.md) — briques ADF et integration runtimes, connecteur Azure Databricks Delta Lake (copie directe ou staged), activités Notebook / Jar / Python / Job, linked service, `baseParameters` et `runOutput`, motifs incrémentaux, ADF ou Lakeflow Jobs
- [Ingérer depuis Azure Event Hubs](03-modelisation-ingestion/03-azure-event-hubs.md) — concepts Kafka ↔ Event Hubs, tiers et limites, endpoint Kafka (SAS, service credential, OAuth), pipeline Lakeflow, Capture + Auto Loader, ancienne bibliothèque `eventhubs`
- [SCD, tables d'historique et granularité](03-modelisation-ingestion/04-scd-historisation-granularite.md) — SCD 0 à 3 et stratégie mixte, SCD 2 en AUTO CDC ou en `MERGE` préparé, CDF et `table_changes`, time travel, table d'audit persistée, grain des faits et des colonnes

## Déjà vu dans DE Associate, DE Pro ou AZ-104
| Objectif du programme | Où réviser | Ce qui change pour la DP-750 |
|---|---|---|
| Choose a data loading method, including batch and streaming | [DE Associate — Modes d'ingestion](../../01-databricks-de-associate/topics/02-ingestion-loading/01-modes-ingestion.md) | Le programme dit « loading method » ; l'option clé est `availableNow` (batch planifié avec la sémantique du streaming) |
| Choose a data table format (Parquet, Delta, CSV, JSON, Iceberg) | [DE Pro — Formats](../../02-databricks-de-professional/topics/02-ingestion-acquisition/01-formats.md), [DE Pro — Iceberg](../../02-databricks-de-professional/topics/09-data-modeling/04-iceberg.md) | Microsoft classe CSV/JSON en « landing zone only » ; Delta par défaut, Iceberg pour l'interopérabilité |
| Design and implement a data partitioning scheme | [DE Pro — Partitionnement](../../02-databricks-de-professional/topics/09-data-modeling/01-partitionnement.md) | Mêmes seuils (1 To, 1 Go par partition) ; le module montre la partition sur **colonne générée** |
| Design and implement a clustering strategy, including liquid clustering and Z-ordering | [DE Pro — Liquid Clustering](../../02-databricks-de-professional/topics/09-data-modeling/02-liquid-clustering.md), [DE Associate — Liquid Clustering](../../01-databricks-de-associate/topics/06-troubleshooting-optimization/03-liquid-clustering.md) | Z-order présenté comme **héritage** à migrer (`CLUSTER BY` puis `OPTIMIZE FULL`) ; deletion vectors dans la même unité |
| Choose between managed and external tables | [DE Associate — Managée vs externe](../../01-databricks-de-associate/topics/07-governance-security/02-managee-vs-externe.md) | Chemins `abfss://`, external location adossée à l'Access Connector ; formats autorisés par type |
| Choose a slowly changing dimension (SCD) type | [DE Pro — Modèle en étoile](../../02-databricks-de-professional/topics/09-data-modeling/05-etoile.md) | Types **0 et 3** en plus, stratégie mixte par colonne : voir la fiche 04 |
| Ingest data by using Lakeflow Connect, including batch and streaming | [DE Associate — Lakeflow Connect](../../01-databricks-de-associate/topics/02-ingestion-loading/05-lakeflow-connect.md), [DE Pro — Lakeflow Connect](../../02-databricks-de-professional/topics/02-ingestion-acquisition/04-lakeflow-connect.md) | Query-based vs CDC ; ingestion **planifiée** ou à la demande ; connecteur managé Kafka (Beta) |
| Ingest data by using notebooks, including batch and streaming | [DE Associate — Notebook JDBC, ODBC, REST](../../01-databricks-de-associate/topics/02-ingestion-loading/06-ingestion-notebook-jdbc-rest.md) | On-premises : ExpressRoute/VPN, ou ADF + self-hosted IR |
| Ingest data by using SQL methods (CTAS, CREATE OR REPLACE TABLE, COPY INTO) | [DE Associate — COPY INTO](../../01-databricks-de-associate/topics/02-ingestion-loading/02-copy-into.md), [DE Associate — `read_files`](../../01-databricks-de-associate/topics/02-ingestion-loading/04-ingestion-sql-read-files.md), [DE Associate — Bronze vers Silver](../../01-databricks-de-associate/topics/03-transformation-modeling/01-bronze-vers-silver.md) | `COPY INTO` pour un gros chargement **ponctuel** (Microsoft le préfère alors à Auto Loader) |
| Ingest data by using a change data capture (CDC) feed | [DE Pro — Pipelines CDC](../../02-databricks-de-professional/topics/02-ingestion-acquisition/03-cdc-pipelines.md), [DE Pro — Formats (CDF)](../../02-databricks-de-professional/topics/02-ingestion-acquisition/01-formats.md) | CDF aussi comme brique de **table d'historique** (fiche 04) |
| Ingest data by using Spark Structured Streaming | [DE Pro — Streaming avec état](../../02-databricks-de-professional/topics/01-code-python-sql/09-streaming-etat.md) | Checkpoint par requête dans un volume UC ou ADLS ; triggers |
| Ingest streaming data from Azure Event Hubs | [DE Pro — Bus de messages](../../02-databricks-de-professional/topics/02-ingestion-acquisition/02-message-buses.md) | Côté Azure : tiers, rétention, Capture, politiques SAS, pipeline Lakeflow : fiche 03 |
| Ingest data by using Lakeflow Spark Declarative Pipelines, including Auto Loader | [DE Associate — Auto Loader](../../01-databricks-de-associate/topics/02-ingestion-loading/03-auto-loader.md), [DE Pro — Pipelines](../../02-databricks-de-professional/topics/01-code-python-sql/04-pipelines.md) | Nom Microsoft « Lakeflow Spark Declarative Pipelines » = ex-DLT ; `pipelines.reset.allowed` pour un bronze non rejouable |
| Design and implement a temporal (history) table (time travel, rétention) | [DE Associate — Delta Lake](../../01-databricks-de-associate/topics/01-platform/02-delta-lake.md) | La table d'historique **persistée** depuis le CDF : fiche 04 |
| ADLS Gen2 comme zone d'atterrissage | [AZ-104 — Compte de stockage](../../04-az-104/topics/02-stockage/02-compte.md) | Espace de noms hiérarchique requis pour `abfss://` et les external locations |

## Ce qu'il faut maîtriser

### 1. Concevoir l'ingestion : extraction, fichiers, méthode
| Extraction | Quand | Prérequis source |
|---|---|---|
| **Complète** | Petit volume, pas de suivi des changements, reconstruction acceptable | Aucun |
| **Incrémentale** | Gros volume, fraîcheur horaire ou quotidienne | Colonne de changement fiable, état de la dernière position |
| **Streaming** | Fraîcheur en secondes ou minutes | Bus d'événements ou flux de changements |
| **CDC** | Deletes à propager, type d'opération, audit | Journal (CDC, Change Tracking), CDF, ou snapshots ; **colonne de séquence** |

- Formats source : Parquet (colonnaire, à préférer quand on contrôle l'export), CSV/JSON (universels, coût de parsing), XML/JSON imbriqué (hiérarchies), Avro (streaming avec registre de schémas, format d'Event Hubs Capture).
- Zone d'atterrissage ADLS Gen2 : par source puis par date, style Hive `year=2027/month=08/day=02/`.
- Méthode : batch complet (CTAS, `CREATE OR REPLACE`), incrémental batch (`COPY INTO`, streaming en `availableNow`), streaming continu. Le critère est la **fraîcheur exigée**.

### 2. Choisir l'outil d'ingestion (Lakeflow Connect, notebooks, Azure Data Factory)
| Source | Outil | Pourquoi |
|---|---|---|
| SaaS, bases relationnelles supportées | **Lakeflow Connect** | Le plus managé : auth, CDC, retries, évolution de schéma ; destination streaming tables UC |
| Base sans CDC mais avec colonne curseur | Lakeflow Connect **query-based** | Pas de gateway ; plus de charge sur la source |
| Base non supportée, logique spécifique | **Notebook** JDBC/ODBC + secrets + Lakeflow Jobs | Contrôle total ; plus de maintenance |
| Fichiers dans ADLS | **Auto Loader** ; `COPY INTO` en batch SQL | Incrémental exactly-once |
| Event Hubs, Kafka | **Structured Streaming** / pipeline SDP (connecteur Kafka) | Contrôle du parsing, des triggers, du checkpoint |
| Sources Azure à coordonner, on-premises, politique d'entreprise | **Azure Data Factory** | Orchestration et dépôt ; la transformation reste dans Databricks |

- Règle : « *Databricks recommends starting with the most managed layer* ». Dans le vocabulaire actuel, les couches sont : Structured Streaming → pipelines Lakeflow → connecteurs managés.
- Microsoft : « Avoid using ADF for core ETL transformations inside Databricks ». ADF déplace et orchestre, Databricks transforme.

### 3. Choisir le format de table et le type de table
| | Delta | Iceberg | Parquet, CSV, JSON, Avro, ORC, texte |
|---|---|---|---|
| Table managée UC | **Oui (défaut)** | Oui (`USING iceberg`) | Non |
| Table externe UC | Oui | — | Oui |
| ACID, time travel | Oui | Oui | Non |
| CDF | **Oui (propre à Delta)** | Non | Non |
| Quand | Par défaut | Moteurs externes qui lisent **et écrivent** | Zone d'atterrissage, fichiers existants |

```sql
-- Managée (recommandée) : pas de LOCATION
CREATE TABLE prod.silver.orders (order_id BIGINT, customer_id STRING, amount DECIMAL(10,2), order_ts TIMESTAMP);

-- Externe : LOCATION dans une external location ; CREATE EXTERNAL TABLE sur l'external location
CREATE TABLE prod.bronze.legacy_events
USING JSON
LOCATION 'abfss://raw@stlake.dfs.core.windows.net/legacy/events/';
```
- Managée : Predictive Optimization, liquid clustering automatique, suppression des fichiers après la période de récupération (7 jours, `UNDROP`). Accès par chemin **non supporté**.
- Externe : `DROP` ne supprime que les métadonnées ; les accès directs au stockage échappent aux privilèges UC. Usage : fichiers existants non compatibles, lecteurs non Databricks, migration Hive metastore.

### 4. Partitionnement et clustering
| Technique | Règle | Syntaxe |
|---|---|---|
| **Partitionnement** | Pas sous **1 To** ; au moins **1 Go** par partition ; colonne à faible cardinalité alignée sur les filtres (date) ; changer = réécrire la table | `PARTITIONED BY (order_date)` ; `.partitionBy("order_date")` |
| **Liquid clustering** | **Recommandé** pour toute nouvelle table (DBR 13.3+) ; **4 clés** max ; clés modifiables sans réécriture | `CLUSTER BY (customer_id, order_date)` ; `CLUSTER BY AUTO` (managée + Predictive Optimization) |
| **Z-order** | Héritage ; colonnes à forte cardinalité avec statistiques ; **incompatible** avec liquid ; non idempotent | `OPTIMIZE t ZORDER BY (event_type)` |

```sql
-- Partition dérivée d'un timestamp par colonne générée (exemple du module Microsoft)
CREATE TABLE prod.silver.transactions (
  transaction_id STRING, amount DECIMAL(12,2), transaction_ts TIMESTAMP,
  transaction_date DATE GENERATED ALWAYS AS (CAST(transaction_ts AS DATE))
) PARTITIONED BY (transaction_date);

-- Migrer un Z-order vers liquid (table non partitionnée)
ALTER TABLE prod.silver.legacy_tx CLUSTER BY (region, transaction_date);
OPTIMIZE prod.silver.legacy_tx FULL;     -- reclusterise l'existant ; OPTIMIZE simple est incrémental
```
- Partition et liquid clustering (ou Z-order) ne se combinent pas.
- Statistiques de data skipping : 32 premières colonnes par défaut sur les tables externes ; Predictive Optimization en ajoute sur les tables managées.
- Sans partition, les tables profitent de l'**ingestion time clustering**.

### 5. SCD, table d'historique et granularité
| Type | Effet | Lien avec les faits |
|---|---|---|
| 0 | Jamais mis à jour | Clé naturelle |
| 1 | Écrase | Clé naturelle |
| 2 | Nouvelle ligne par version (`valid_from`, `valid_to`, `is_current`) | **Clé de substitution** |
| 3 | Colonne `previous_*` | Clé naturelle |

- SCD 2 en pipeline : `AUTO CDC … SEQUENCE BY … STORED AS SCD TYPE 2` (gère le désordre). En batch : `MERGE` avec les **mises à jour préparées** (lignes modifiées dupliquées avec une clé `NULL`). Code complet : [fiche 04](03-modelisation-ingestion/04-scd-historisation-granularite.md).
- Table d'historique (temporelle) : `delta.enableChangeDataFeed = true`, `table_changes('t', debut, fin)` (`_change_type`, `_commit_version`, `_commit_timestamp`), time travel (`VERSION AS OF`, `TIMESTAMP AS OF`), et une table d'audit alimentée par `readChangeFeed` pour dépasser la rétention.
- Rétention par défaut : **7 jours** pour les fichiers (`delta.deletedFileRetentionDuration`), **30 jours** pour le journal (`delta.logRetentionDuration`) ; régler les deux ensemble.
- Granularité : déclarer le grain avant les colonnes ; **atomique** = flexibilité maximale ; on ne peut jamais désagréger. Colonnes : `TIMESTAMP` plutôt que `DATE` si l'heure compte, `DECIMAL` pour les montants, colonne grossière **dérivée** (colonne générée, MV).

### 6. Ingestion : Lakeflow Connect, notebooks et SQL
```sql
-- CTAS : instantané complet (relit tout à chaque exécution)
CREATE TABLE prod.bronze.products AS
SELECT * FROM read_files('abfss://landing@stlake.dfs.core.windows.net/erp/products/', format => 'parquet');

-- CREATE OR REPLACE : remplacement atomique, historique Delta conservé (préférer à DROP + CREATE)
CREATE OR REPLACE TABLE prod.bronze.products AS
SELECT * FROM read_files('abfss://landing@stlake.dfs.core.windows.net/erp/products/', format => 'parquet');

-- COPY INTO : incrémental et idempotent (les fichiers déjà chargés sont ignorés)
CREATE TABLE IF NOT EXISTS prod.bronze.orders;
COPY INTO prod.bronze.orders
FROM 'abfss://landing@stlake.dfs.core.windows.net/erp/orders/'
FILEFORMAT = PARQUET
COPY_OPTIONS ('mergeSchema' = 'true');
```
- Lakeflow Connect : connecteurs managés en pipelines serverless vers des **streaming tables** ; ingestion planifiée (horaire, quotidienne…) ou à la demande ; gateway continue pour les bases en CDC.
- Notebooks : `spark.read` (batch, JDBC avec options de parallélisme) ou `spark.readStream` (Auto Loader, Kafka) ; secrets via `dbutils.secrets.get` ; planification par Lakeflow Jobs.

### 7. Flux CDC et Structured Streaming
- **Flux CDC entre tables Delta** : activer le CDF à la source, lire `readChangeFeed = true` en streaming, appliquer avec AUTO CDC (ou `MERGE` dans `foreachBatch`). `skipChangeCommits` **ignore** les changements, il ne les propage pas.
- **Flux CDC externe** (Debezium, Lakeflow Connect) : AUTO CDC avec `KEYS`, `SEQUENCE BY`, `APPLY AS DELETE WHEN`.
- **Structured Streaming** : `readStream` → transformations → `writeStream` avec un **checkpoint unique par requête** ; triggers : défaut (micro-batchs enchaînés), `processingTime`, `availableNow` (tout le disponible puis arrêt), `once` (déprécié).
- Mode de sortie `append` pour l'ingestion ; `update` / `complete` pour des agrégations.

### 8. Azure Event Hubs
```python
kafka_options = {
  "kafka.bootstrap.servers": "evh-prod.servicebus.windows.net:9093",
  "subscribe": "orders",                                     # l'event hub = le topic
  "databricks.serviceCredential": "eh_reader_cred",           # DBR 16.1+, aucune option SASL en plus
  "startingOffsets": "earliest",                              # défaut : latest
}
df = spark.readStream.format("kafka").options(**kafka_options).load()   # key/value en binaire
```
- Endpoint Kafka en **Standard, Premium, Dedicated** (pas Basic). Rétention max : 1 jour (Basic), **7 jours** (Standard), 90 jours (Premium, Dedicated). 32 partitions max en Standard.
- Sans service credential : SAS avec `username="$ConnectionString"`, classe `kafkashaded.…PlainLoginModule`, chaîne de connexion dans un **secret scope** (éventuellement adossé à Key Vault), politique **Listen** seulement.
- Pipeline Lakeflow : connecteur Kafka obligatoire (la bibliothèque `azure-eventhubs-spark` n'est pas dans le runtime) ; `pipelines.reset.allowed = false` pour protéger le bronze d'un full refresh.
- **Capture** : fichiers **Avro** dans ADLS (Standard payant, Premium/Dedicated inclus), puis Auto Loader `cloudFiles.format = avro` ; rejouable au-delà de la rétention.

### 9. Lakeflow Spark Declarative Pipelines et Auto Loader
```sql
-- Bronze en SQL : Auto Loader sous le capot
CREATE OR REFRESH STREAMING TABLE prod.bronze.orders_files
AS SELECT *, _metadata.file_path AS source_file
FROM STREAM read_files('abfss://landing@stlake.dfs.core.windows.net/erp/orders/',
                       format => 'json');
```
```python
from pyspark import pipelines as dp

@dp.table(comment="Commandes brutes depuis ADLS")
def orders_files():
    return (spark.readStream.format("cloudFiles")
            .option("cloudFiles.format", "json")
            .load("abfss://landing@stlake.dfs.core.windows.net/erp/orders/"))
```
- Dans un pipeline, l'emplacement du schéma et le checkpoint d'Auto Loader sont gérés par le pipeline.
- Modes d'évolution de schéma, `_rescued_data`, file events : voir DE Associate et DE Pro.

### 10. Azure Data Factory
| Élément | À retenir |
|---|---|
| Integration runtime | **Azure IR** (cloud, dispatch des activités Databricks), **Self-hosted IR** (copie depuis un réseau privé), Azure-SSIS IR |
| Activités Databricks | `DatabricksNotebook` (`notebookPath` absolu, `baseParameters`), `DatabricksSparkJar`, `DatabricksSparkPython`, **`DatabricksJob`** (`jobId`, `jobParameters`, serverless) |
| Linked service `AzureDatabricks` | `domain` ; auth `accessToken` ou **MSI** ; compute : nouveau job cluster (`newCluster*`, `"1:10"` = autoscaling), `existingClusterId`, `instancePoolId` |
| Retour d'un notebook | `dbutils.notebook.exit(v)` → `@activity('X').output.runOutput` (**2 Mo** max) |
| Copy activity vers Delta | Connecteur **Azure Databricks Delta Lake** : exige un cluster ; copie directe depuis Blob/ADLS en Parquet, CSV ou Avro, sinon **staged copy** |
| Incrémental | Watermark + table de contrôle, Change Tracking, LastModifiedDate, dossiers partitionnés par date |

## Mind map
```mermaid
mindmap
  root((Modélisation et ingestion))
    Concevoir
      Full incrémental streaming CDC
      Parquet en dépôt
      Delta par défaut
      Managée sauf exception
    Outils
      Lakeflow Connect d'abord
      Auto Loader et COPY INTO
      Notebooks JDBC
      ADF dépose et orchestre
    Layout
      Pas de partition sous 1 To
      Liquid clustering 4 clés
      Z-order héritage
    Historique
      SCD 0 1 2 3
      AUTO CDC SCD 2
      MERGE préparé
      CDF et time travel
      Grain atomique
    Event Hubs
      Endpoint Kafka 9093
      Pas en Basic
      Service credential
      Capture en Avro
    Data Factory
      Self-hosted IR
      Notebook et Job
      runOutput 2 Mo
      Connecteur Delta Lake
```

## Cheat codes
- **« Supprimer ? CDC. Rejouer ? Capture ou bronze protégé. Partager l'écriture ? Iceberg. Sinon : Delta. »**
  Chaque exigence forte de l'énoncé désigne une technologie ; sans exigence particulière, la réponse par défaut est Delta managé.
- **« Le plus managé d'abord. »**
  Lakeflow Connect, puis Auto Loader et pipelines, puis Structured Streaming, puis le notebook fait main ; ADF quand il faut sortir de Databricks.
- **« ADF porte les cartons, Databricks cuisine. »**
  ADF copie et orchestre ; la transformation se fait dans Databricks, pas dans une Mapping Data Flow.
- **« Event Hubs parle Kafka sur 9093, sauf en Basic. »**
  Endpoint Kafka en Standard, Premium et Dedicated ; le topic est l'event hub, pas le namespace.
- **« Sous le To, pas de partition. »**
  En dessous de 1 To : liquid clustering (4 clés max) ; une partition doit peser au moins 1 Go.
- **« 0 garde, 1 écrase, 2 empile, 3 se souvient d'hier. »**
  Les quatre types de SCD ; seul le type 2 exige une clé de substitution dans les faits.
- **« Time travel 7 jours, audit pour toujours : CDF dans une table. »**
  Le time travel est borné par la rétention ; l'historique long se persiste depuis le Change Data Feed.
- **« On agrège toujours, on ne désagrège jamais. »**
  En cas de doute, grain atomique ; les agrégats viennent ensuite en materialized views.

### Chiffres à connaître
| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 30–35 % | Poids de *Prepare and process data* (topics 03 et 04 ensemble) | Le plus gros bloc avec *Deploy and maintain* |
| 9093 | Port Kafka d'Event Hubs | 9092 est le port Kafka habituel, Event Hubs ajoute 1 |
| 7 j / 90 j / 1 j | Rétention max Event Hubs Standard / Premium et Dedicated / Basic | Une semaine en Standard |
| 32 | Partitions max par event hub en Basic et Standard | |
| 20 | Consumer groups par event hub en Standard (1 en Basic) | |
| 1 Mo/s, 1 000 évt/s | Entrée d'une throughput unit (sortie : 2 Mo/s, 4 096 évt/s) | La sortie vaut le double |
| DBR 16.1 | Service credential UC pour Kafka et Event Hubs | |
| 1 To / 1 Go | Pas de partition sous 1 To ; au moins 1 Go par partition | Mille pour un |
| 4 | Clés de liquid clustering au maximum | |
| DBR 13.3 | Liquid clustering recommandé pour les nouvelles tables | |
| 32 | Colonnes avec statistiques par défaut (tables externes) | |
| 7 j / 30 j | `deletedFileRetentionDuration` / `logRetentionDuration` | Une semaine de fichiers, un mois de journal |
| 7 j | Récupération d'une table managée supprimée (`UNDROP`) | |
| 2 Mo | Taille max de `runOutput` d'un notebook lancé par ADF | |
| 1 000 | Lignes renvoyées au plus par une Lookup activity ADF | |
| 9999-12-31 | Date de fin conventionnelle d'une version SCD 2 courante | |

## Pièges d'examen
- **Incrémental par `updated_at` pour répliquer des suppressions** : il ne voit pas les deletes ; il faut du CDC.
- **Streaming continu pour une fraîcheur horaire** : `availableNow` planifié ou `COPY INTO` coûtent moins cher.
- **Transformation principale dans ADF** (Mapping Data Flow) alors que Databricks est disponible : Microsoft recommande ADF pour déposer et orchestrer seulement.
- **Self-hosted IR présenté comme moteur d'exécution du notebook** : il copie depuis le réseau privé ; l'activité Databricks est dispatchée par l'Azure IR.
- **`output.result` ou `output.value`** pour lire le résultat d'un notebook dans ADF : c'est `output.runOutput`.
- **Event Hubs Basic** avec le connecteur Kafka, ou port **9092** : pas d'endpoint Kafka en Basic, port 9093.
- **`format("eventhubs")` dans un pipeline Lakeflow** : bibliothèque absente du runtime, JVM tierce interdite ; connecteur Kafka.
- **Service credential combiné à `kafka.sasl.*`** : avec un service credential, aucune option SASL.
- **Partitionner une table de 200 Go par `customer_id`** : sous 1 To et colonne à forte cardinalité ; liquid clustering.
- **`ZORDER BY` sur une table en liquid clustering** : incompatible.
- **CSV ou JSON en table managée** : managée = Delta ou Iceberg ; sinon table externe.
- **SCD 1 pour une analyse « au moment de la vente »**, ou jointure SCD 2 sur la clé naturelle seule : réattribution du passé ou multiplication des lignes.
- **Time travel comme historique d'audit sur des années** : 7 jours de fichiers par défaut ; CDF + table persistée.
- **Agréger à la minute dès l'ingestion** alors qu'un besoin plus fin est possible : le détail perdu ne revient pas.

## Lab guidé
**Durée** : 2 h. **Environnement** : un abonnement Azure, un workspace **Azure Databricks Premium** avec Unity Catalog, un catalogue où tu as `CREATE SCHEMA`, Azure CLI et Databricks CLI authentifiés. **Coût à surveiller** : namespace Event Hubs **Standard** (facturé à l'heure par TU, plus les événements), cluster Databricks (DBU + VM), exécutions d'activités ADF. Tout supprimer le jour même ; vérifier les montants dans la calculatrice de prix Azure avant de commencer.

### A. Event Hubs et secret (15 min)
1. Créer les ressources (Bash, Azure CLI) :
```bash
RG=rg-dp750-lab03; LOC=francecentral; NS=evh-dp750-$RANDOM
az group create -n $RG -l $LOC
az eventhubs namespace create -g $RG -n $NS -l $LOC --sku Standard
az eventhubs eventhub create -g $RG --namespace-name $NS -n customers --partition-count 2
az eventhubs namespace authorization-rule create -g $RG --namespace-name $NS -n lab-rw --rights Listen Send
CONN=$(az eventhubs namespace authorization-rule keys list -g $RG --namespace-name $NS -n lab-rw --query primaryConnectionString -o tsv)
echo $NS
```
2. Stocker la chaîne de connexion dans un secret scope Databricks :
```bash
databricks secrets create-scope lab03
databricks secrets put-secret lab03 eh-conn --string-value "$CONN"
```
   👉 **Attendu** : `databricks secrets list-secrets lab03` affiche `eh-conn`, sans la valeur. En production : une politique **Listen** seule pour le lecteur, ou un service credential.

### B. Produire puis ingérer avec l'endpoint Kafka (25 min)
3. Créer un cluster (mode d'accès **Standard**, runtime LTS récent, 1 worker, arrêt automatique 20 min), puis un notebook Python attaché. Remplacer `<ns>` et `<catalogue>` :
```python
NS, CAT = "<ns>", "<catalogue>"
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CAT}.lab03")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {CAT}.lab03.chk")
conn = dbutils.secrets.get("lab03", "eh-conn")
common = {
  "kafka.bootstrap.servers": f"{NS}.servicebus.windows.net:9093",
  "kafka.security.protocol": "SASL_SSL",
  "kafka.sasl.mechanism": "PLAIN",
  "kafka.sasl.jaas.config": f'kafkashaded.org.apache.kafka.common.security.plain.PlainLoginModule required username="$ConnectionString" password="{conn}";',
}
from pyspark.sql import functions as F
def send(rows):
    df = spark.createDataFrame(rows, "customer_id string, city string, region string, updated_at string")
    (df.select(F.col("customer_id").alias("key"), F.to_json(F.struct("*")).alias("value"))
       .write.format("kafka").options(**common).option("topic", "customers").save())
send([("C1", "Seattle", "West", "2027-07-20 10:00:00"), ("C2", "Lyon", "EU", "2027-07-20 10:00:00")])
```
4. Ingérer en bronze, d'abord **sans** `startingOffsets` :
```python
schema = "customer_id STRING, city STRING, region STRING, updated_at TIMESTAMP"
def ingest(extra):
    (spark.readStream.format("kafka").options(**common).option("subscribe", "customers").options(**extra).load()
       .select(F.from_json(F.col("value").cast("string"), schema).alias("d"), F.col("timestamp").alias("eh_ts"))
       .select("d.*", "eh_ts")
       .writeStream.option("checkpointLocation", f"/Volumes/{CAT}/lab03/chk/bronze_{len(extra)}")
       .trigger(availableNow=True).toTable(f"{CAT}.lab03.bronze_customers").awaitTermination())
ingest({})
display(spark.table(f"{CAT}.lab03.bronze_customers"))
```
   👉 **Attendu** : **0 ligne** (`startingOffsets` vaut `latest` au premier démarrage).
5. Relancer avec un nouveau checkpoint et `earliest` : `ingest({"startingOffsets": "earliest"})`. 👉 **Attendu** : 2 lignes. Relancer la même commande : toujours 2 lignes (le checkpoint mémorise les offsets).

### C. Dimension SCD 2 avec MERGE et CDF (30 min)
6. Créer la dimension et la vue « dernière version par client » :
```python
spark.sql(f"""CREATE TABLE IF NOT EXISTS {CAT}.lab03.dim_customer (
  customer_sk BIGINT GENERATED ALWAYS AS IDENTITY, customer_id STRING NOT NULL,
  city STRING, region STRING, valid_from TIMESTAMP NOT NULL, valid_to TIMESTAMP NOT NULL,
  is_current BOOLEAN NOT NULL) TBLPROPERTIES (delta.enableChangeDataFeed = true)""")
spark.sql(f"""CREATE OR REPLACE VIEW {CAT}.lab03.customers_latest AS
  SELECT * FROM {CAT}.lab03.bronze_customers
  QUALIFY row_number() OVER (PARTITION BY customer_id ORDER BY updated_at DESC) = 1""")
```
7. Lancer le `MERGE` des « mises à jour préparées » de la [fiche 04](03-modelisation-ingestion/04-scd-historisation-granularite.md) en remplaçant les noms par `{CAT}.lab03.dim_customer` et `{CAT}.lab03.customers_latest` (sans la colonne `customer_name`). 👉 **Attendu** : 2 lignes, `is_current = true`.
8. Envoyer un déménagement, réingérer, refaire le `MERGE` :
```python
send([("C1", "Portland", "West", "2027-07-25 09:00:00")])
ingest({"startingOffsets": "earliest"})
```
   👉 **Attendu** : C1 a deux versions (Seattle fermée le 25/07, Portland courante) ; C2 n'a pas bougé.
9. Lire l'historique technique : `SELECT customer_id, city, _change_type, _commit_version FROM table_changes('<catalogue>.lab03.dim_customer', 1)`. 👉 **Attendu** : un `update_preimage` / `update_postimage` (fermeture de Seattle) et un `insert` (Portland).
10. Requête à une date : `WHERE valid_from <= '2027-07-22' AND valid_to > '2027-07-22'` → C1 à Seattle.

### D. Layout (10 min)
11. `ALTER TABLE <catalogue>.lab03.dim_customer CLUSTER BY (customer_id); OPTIMIZE <catalogue>.lab03.dim_customer;` puis `DESCRIBE DETAIL` : 👉 **Attendu** : `clusteringColumns = [customer_id]`. Essayer `OPTIMIZE … ZORDER BY (city)` : 👉 **Attendu** : refus (incompatible avec le liquid clustering).

### E. Azure Data Factory lance le notebook (30 min)
12. Créer un notebook `/Workspace/Shared/lab03_count` :
```python
dbutils.widgets.text("cat", "")
cat = dbutils.widgets.get("cat")
n = spark.table(f"{cat}.lab03.dim_customer").where("is_current").count()
dbutils.notebook.exit(str(n))
```
13. Portail Azure : créer une Data Factory dans `rg-dp750-lab03`. Dans ADF Studio → *Manage* → *Linked services* → **Azure Databricks** : workspace, **New job cluster** (petit type de nœud, 1 worker), authentification **Managed service identity** (donner d'abord à l'identité de la factory un rôle sur la ressource workspace, Contributor selon la doc du connecteur Delta Lake ; à défaut, un PAT de test).
14. Pipeline : activité **Notebook** (`/Workspace/Shared/lab03_count`, *Base parameters* `cat` = ton catalogue), puis une activité **If Condition** avec l'expression `@greater(int(activity('Notebook1').output.runOutput), 1)`. **Debug**. 👉 **Attendu** : le run apparaît aussi dans l'onglet **Runs** de Lakeflow Jobs ; `runOutput` vaut `2` dans la sortie de l'activité.

### F. Nettoyage (10 min)
15. Supprimer la Data Factory, le cluster, puis :
```bash
databricks secrets delete-scope lab03
az group delete -n rg-dp750-lab03 --yes --no-wait
```
```sql
DROP SCHEMA <catalogue>.lab03 CASCADE;
```
   👉 **Attendu** : plus aucune ressource facturable dans le groupe ; le namespace Event Hubs est la ressource la plus importante à ne pas oublier.

## Questions d'entraînement

**Q1.** *(Objective: Design logic for data ingestion and data source configuration, including extraction type and file type)* An Azure SQL Database table receives inserts, updates, and hard deletes. Analysts need the lakehouse copy to reflect all three operations within an hour. Today, a job loads rows where `modified_at` is greater than the last run. What should the data engineer change?
- A. Keep the `modified_at` watermark and run the job every 15 minutes
- B. Switch to a CDC-based extraction (Lakeflow Connect SQL Server connector with Change Tracking or CDC) so deletes are captured with their operation type
- C. Switch to a full extraction once per hour with `INSERT INTO`
- D. Export the table to CSV every hour and ingest it with Auto Loader
<details><summary>Réponse</summary>

**B.** Seule une extraction CDC transporte le type d'opération, donc les suppressions. Le connecteur SQL Server de Lakeflow Connect s'appuie sur Change Tracking (tables avec clé primaire) ou CDC.
- A : un watermark plus fréquent ne voit toujours pas les lignes supprimées, qui n'ont plus de `modified_at`.
- C : `INSERT INTO` d'un full ajoute des doublons et ne retire pas les lignes supprimées (il faudrait au moins un remplacement complet, coûteux).
- D : un export CSV est un instantané : Auto Loader ajoute des fichiers, il ne supprime rien en aval.
</details>

**Q2.** *(Objective: Choose an appropriate data ingestion tool, including Lakeflow Connect, notebooks, and Azure Data Factory)* An on-premises Oracle database sits behind a corporate firewall with no network path from Azure Databricks. The company already runs Azure Data Factory with a self-hosted integration runtime. Data must land in Unity Catalog daily. What is the recommended design?
- A. Use an ADF Copy activity on the self-hosted integration runtime to land files in ADLS Gen2, then ingest them with Auto Loader into Unity Catalog tables
- B. Run the Databricks notebook activity on the self-hosted integration runtime so the notebook can reach Oracle
- C. Use an ADF Mapping Data Flow to perform all bronze-to-gold transformations, then copy gold to Databricks
- D. Create a Lakehouse Federation foreign catalog on Oracle from Azure Databricks
<details><summary>Réponse</summary>

**A.** Le self-hosted IR sert justement à copier depuis un réseau privé. ADF dépose dans ADLS Gen2, puis Databricks ingère et transforme sous la gouvernance UC, ce qui correspond au rôle d'ADF décrit par Microsoft.
- B : le self-hosted IR ne dispatch pas les activités Databricks ; le notebook tourne sur le compute Databricks, qui n'a toujours pas de route vers Oracle.
- C : Microsoft déconseille de faire l'ETL principal dans ADF quand Databricks est disponible.
- D : la Federation exige elle aussi une connectivité réseau depuis Databricks, et elle ne copie pas les données.
</details>

**Q3.** *(Objective: Choose a data table format, such as Parquet, Delta, CSV, JSON, or Iceberg)* A silver table is produced in Azure Databricks. Trino and Snowflake teams must both read and write it, and it must stay governed by Unity Catalog. Which table format should be used?
- A. A managed Delta table with Iceberg reads enabled
- B. A managed Apache Iceberg table (`USING iceberg`), accessed by external engines through the Unity Catalog Iceberg REST catalog
- C. An external Parquet table in ADLS Gen2
- D. An external CSV table so that every engine can parse it
<details><summary>Réponse</summary>

**B.** Iceberg se justifie par l'interopérabilité ; une table Iceberg **managée** UC accepte les lectures et les écritures des moteurs externes via le catalogue Iceberg REST, avec la gouvernance UC.
- A : les Iceberg reads (UniForm) sur une table Delta donnent un accès en **lecture seule** aux clients Iceberg.
- C : du Parquet nu n'a ni transactions ni time travel, et l'accès direct aux fichiers échappe aux privilèges UC.
- D : CSV est réservé à la zone d'atterrissage : pas d'ACID, performances faibles.
</details>

**Q4.** *(Objective: Design and implement a data partitioning scheme)* A 250 GB Delta table is queried mostly with filters on `customer_id` (millions of values) and `order_date`. A developer proposes `PARTITIONED BY (customer_id)`. What should the data engineer recommend?
- A. Keep the proposal; partitioning by the most filtered column always helps
- B. Partition by `order_date` and Z-order by `customer_id`
- C. Do not partition; use liquid clustering with `CLUSTER BY (customer_id, order_date)`
- D. Partition by both `customer_id` and `order_date`
<details><summary>Réponse</summary>

**C.** Databricks recommande de ne pas partitionner sous 1 To, et jamais sur une colonne à forte cardinalité. Le liquid clustering (jusqu'à 4 clés) couvre les deux filtres et reste modifiable sans réécriture.
- A : des millions de partitions minuscules : problème de petits fichiers.
- B : la table est sous 1 To ; la partition par date n'est pas justifiée, et le Z-order est une technique héritée.
- D : pire encore, la combinaison multiplie le nombre de partitions.
</details>

**Q5.** *(Objective: Choose a slowly changing dimension (SCD) type)* Sales managers want revenue reported by the sales region a customer belonged to at the time of each order. Customers sometimes move between regions. Email changes do not matter historically. Which design is appropriate for the customer dimension?
- A. SCD Type 1 for all attributes
- B. SCD Type 2 for `region` and SCD Type 1 for `email`, with a surrogate key referenced by the fact table
- C. SCD Type 3 for `email` and SCD Type 0 for `region`
- D. SCD Type 0 for all attributes
<details><summary>Réponse</summary>

**B.** La région doit être versionnée (type 2) pour attribuer chaque vente à la région du moment ; l'email peut être écrasé (type 1). Les faits pointent la clé de substitution de la version. C'est la stratégie mixte décrite par Microsoft.
- A : le type 1 réattribuerait toutes les ventes passées à la nouvelle région.
- C : le type 0 fige la région d'origine, et le type 3 sur l'email n'apporte rien.
- D : aucune mise à jour : les données deviennent fausses.
</details>

**Q6.** *(Objective: Design and implement a temporal (history) table to record changes over time)* Compliance requires every row-level change to a Delta table to be queryable for five years. The team plans to rely on time travel. What should the data engineer do?
- A. Rely on time travel with default settings
- B. Increase only `delta.logRetentionDuration` to five years
- C. Enable Change Data Feed on the table and continuously append the change feed (`readChangeFeed`) into a separate history table
- D. Run `VACUUM` with a five-year retention every day
<details><summary>Réponse</summary>

**C.** Le time travel est borné par la rétention (7 jours de fichiers, 30 jours de journal par défaut). Le CDF expose chaque changement (`_change_type`, `_commit_version`, `_commit_timestamp`) ; le persister en ajout dans une table d'audit garde l'historique sans limite.
- A : 7 jours de fichiers par défaut, très loin de cinq ans.
- B : sans `deletedFileRetentionDuration`, `VACUUM` supprime les fichiers et le time travel échoue ; et conserver toutes les versions pendant cinq ans coûte cher.
- D : `VACUUM` supprime des fichiers, il ne crée aucun historique.
</details>

**Q7.** *(Objective: Choose granularity on a column or table based on requirements)* IoT sensors send readings every 10 milliseconds. Today, dashboards only show hourly averages, but the reliability team may later need to investigate sub-second vibration spikes. Storage budget is available. Which design is best?
- A. Aggregate to hourly averages during ingestion and discard raw readings
- B. Store readings at the atomic grain, and serve hourly averages through a materialized view
- C. Store only per-minute maximums
- D. Store hourly averages and rebuild sub-second detail later from them if needed
<details><summary>Réponse</summary>

**B.** Le grain atomique garde toutes les analyses possibles ; les agrégats horaires sont maintenus par une materialized view pour les dashboards. On peut toujours agréger, jamais désagréger.
- A : le détail jeté ne pourra jamais servir à l'enquête annoncée.
- C : un maximum par minute ne permet pas d'analyser les pics sous la seconde.
- D : impossible : on ne reconstruit pas un détail à partir d'une moyenne.
</details>

**Q8.** *(Objective: Choose between managed and external tables)* A team must expose years of existing Avro files stored in ADLS Gen2 to Unity Catalog users without copying them. A separate legacy application will keep reading the files directly. Which option fits?
- A. A managed table created with `CREATE TABLE … USING AVRO`
- B. An external table with `USING AVRO` and a `LOCATION` inside a Unity Catalog external location
- C. A managed Delta table loaded by CTAS from the Avro files
- D. A volume, because tables cannot point to existing files
<details><summary>Réponse</summary>

**B.** Les tables managées sont Delta ou Iceberg ; des fichiers Avro existants, lus aussi par une autre application, relèvent d'une table **externe** dans une external location (privilège `CREATE EXTERNAL TABLE` requis).
- A : une table managée ne peut pas être au format Avro.
- C : CTAS copie les données, ce que l'énoncé interdit.
- D : un volume gouverne des fichiers mais n'offre pas de table requêtable en SQL ; une table externe peut pointer des fichiers existants.
</details>

**Q9.** *(Objective: Ingest streaming data from Azure Event Hubs)* A Structured Streaming job reads from an Event Hubs namespace with the Kafka connector and fails to connect. The configuration uses `kafka.bootstrap.servers = evh-sales.servicebus.windows.net:9092` and the namespace is on the Basic tier. What should be fixed?
- A. Nothing in Event Hubs; add `failOnDataLoss = false`
- B. Upgrade the namespace to Standard (or higher) and use port 9093
- C. Replace `subscribe` with the namespace name
- D. Use port 443 with the AMQP protocol in the Kafka connector
<details><summary>Réponse</summary>

**B.** L'endpoint Kafka n'existe qu'en Standard, Premium et Dedicated, et il écoute sur le port 9093.
- A : `failOnDataLoss` concerne les offsets expirés, pas la connexion.
- C : le topic Kafka est l'**event hub**, pas le namespace.
- D : le connecteur Kafka parle le protocole Kafka ; AMQP est un autre protocole d'Event Hubs.
</details>

**Q10.** *(Objective: Ingest data by using Lakeflow Spark Declarative Pipelines, including Auto Loader)* A data engineer wants a Lakeflow Spark Declarative Pipeline to read Azure Event Hubs. A colleague suggests installing the `azure-eventhubs-spark` Maven library and using `spark.readStream.format("eventhubs")`. What is correct?
- A. It works if the library is added to the pipeline's cluster policy
- B. Pipelines cannot use that library; read Event Hubs through its Kafka-compatible endpoint with the built-in Kafka connector
- C. Pipelines cannot read Event Hubs at all; use Event Hubs Capture only
- D. Use Auto Loader with `cloudFiles.format = "eventhubs"`
<details><summary>Réponse</summary>

**B.** La doc Azure Databricks l'écrit : la bibliothèque n'est pas dans le Databricks Runtime et les pipelines n'autorisent pas les bibliothèques JVM tierces. On utilise le connecteur Kafka intégré sur l'endpoint Event Hubs (port 9093).
- A : aucun réglage ne lève l'interdiction des JVM tierces dans un pipeline.
- C : faux : la doc donne un exemple complet de pipeline lisant Event Hubs par Kafka. Capture est une option, pas la seule.
- D : `eventhubs` n'est pas un format Auto Loader ; Auto Loader lit des fichiers (par exemple les Avro de Capture).
</details>

**Q11.** *(Objective: Choose an appropriate data ingestion tool, including Lakeflow Connect, notebooks, and Azure Data Factory)* An ADF pipeline runs a Databricks notebook activity named `LoadOrders`. The next activity must run only if the notebook loaded more than zero rows. How should the notebook and pipeline communicate?
- A. The notebook prints the count; ADF reads `@activity('LoadOrders').output.stdout`
- B. The notebook calls `dbutils.notebook.exit(str(count))`; an If Condition uses `@activity('LoadOrders').output.runOutput`
- C. The notebook writes the count to a widget; ADF reads `baseParameters`
- D. The notebook raises an exception when the count is zero, which is the only supported mechanism
<details><summary>Réponse</summary>

**B.** `dbutils.notebook.exit()` renvoie une valeur (2 Mo max) que l'on lit dans `output.runOutput` ; une activité If Condition peut alors brancher.
- A : la sortie console n'est pas exposée sous ce nom ; le mécanisme documenté est `runOutput`.
- C : `baseParameters` va d'ADF **vers** le notebook (widgets), pas l'inverse.
- D : lever une exception fait échouer l'activité ; c'est possible, mais ce n'est pas le seul mécanisme, et cela mélange erreur et règle métier.
</details>

**Q12.** *(Objective: Ingest data by using SQL methods, including CREATE TABLE … AS (CTAS), CREATE OR REPLACE TABLE, and COPY INTO)* Every night, new Parquet files land in an ADLS Gen2 folder. A SQL-only team must load only the new files into a Unity Catalog table, and re-running the statement after a failure must not duplicate data. Which statement fits?
- A. `CREATE OR REPLACE TABLE t AS SELECT * FROM read_files('abfss://…/orders/')`
- B. `COPY INTO t FROM 'abfss://…/orders/' FILEFORMAT = PARQUET`
- C. `INSERT INTO t SELECT * FROM read_files('abfss://…/orders/')`
- D. ``CREATE TABLE t AS SELECT * FROM parquet.`abfss://…/orders/` ``
<details><summary>Réponse</summary>

**B.** `COPY INTO` mémorise les fichiers déjà chargés : il est incrémental et idempotent, donc rejouable sans doublon.
- A : remplace toute la table en relisant tous les fichiers à chaque fois (correct mais pas incrémental, coût croissant).
- C : relit tous les fichiers et les ajoute à chaque run : doublons.
- D : CTAS échoue si la table existe déjà, et ne gère pas l'incrémental.
</details>

**Q13.** *(Objective: Design and implement a clustering strategy, including liquid clustering and Z-ordering)* An existing unpartitioned Delta table is optimized nightly with `OPTIMIZE … ZORDER BY (region, event_date)`. Query patterns now change often. The team wants to switch keys without rewriting the table each time. What should they do?
- A. Keep Z-ordering and change the `ZORDER BY` columns whenever needed
- B. Enable liquid clustering with `ALTER TABLE … CLUSTER BY (region, event_date)`, run `OPTIMIZE … FULL` once, then change keys later with `ALTER TABLE … CLUSTER BY`
- C. Partition the table by `region` and keep Z-ordering on `event_date`
- D. Combine `CLUSTER BY` and `ZORDER BY` on the same table
<details><summary>Réponse</summary>

**B.** Le liquid clustering permet de changer les clés sans réécrire les données existantes ; un `OPTIMIZE FULL` initial reclusterise l'historique, puis `OPTIMIZE` reste incrémental. C'est la migration décrite par Microsoft.
- A : changer les colonnes de Z-order impose une réécriture complète à chaque changement.
- C : la partition n'est pas justifiée sans 1 To, et partition + clustering ne se combinent pas.
- D : liquid clustering et `ZORDER BY` sont incompatibles.
</details>

**Q14.** *(Objective: Ingest data by using a change data capture (CDC) feed)* A bronze Delta table receives `UPDATE` and `DELETE` statements for data corrections and GDPR requests. A downstream silver table, built by streaming from bronze, must reflect those changes. What should the data engineer use?
- A. `skipChangeCommits = true` on the stream
- B. Enable Change Data Feed on bronze, read it with `readChangeFeed = true`, and apply changes to silver with AUTO CDC
- C. Delete the checkpoint every night and reprocess everything with `INSERT INTO`
- D. Time travel on bronze to compare yesterday and today with `EXCEPT`, then append the difference
<details><summary>Réponse</summary>

**B.** Le CDF expose chaque changement de ligne ; AUTO CDC (ou un `MERGE`) l'applique en aval, suppressions comprises, dans l'ordre de séquence.
- A : `skipChangeCommits` **ignore** les modifications : silver ne verrait ni les corrections ni les suppressions.
- C : retraiter tout chaque nuit est coûteux et `INSERT INTO` crée des doublons.
- D : un `EXCEPT` ajouté en append ne supprime rien et duplique les lignes modifiées.
</details>

## Auto-test
- [ ] Je sais associer chaque exigence (deletes, fraîcheur, volume, interopérabilité) à un type d'extraction et à un format.
- [ ] Je sais choisir entre Lakeflow Connect, Auto Loader, `COPY INTO`, notebook et ADF, et dire quand ADF est le bon choix.
- [ ] Je sais citer les formats autorisés pour une table managée et pour une table externe.
- [ ] Je sais dire quand partitionner (1 To, 1 Go) et quand utiliser le liquid clustering, et pourquoi le Z-order est un héritage.
- [ ] Je sais distinguer les SCD 0, 1, 2 et 3 et écrire un SCD 2 en `MERGE` avec les mises à jour préparées.
- [ ] Je sais construire une table d'historique avec le CDF et expliquer les limites du time travel (7 jours, 30 jours).
- [ ] Je sais déclarer le grain d'une table de faits et justifier un grain atomique.
- [ ] Je sais configurer la lecture d'Event Hubs par l'endpoint Kafka (port 9093, tiers, SAS ou service credential) dans un notebook et dans un pipeline.
- [ ] Je sais passer des paramètres d'ADF à un notebook et récupérer `runOutput`, et choisir l'activité Job pour un job multi-tâches.

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/dp-750 — objectifs officiels du topic (compétences au 14 janvier 2027)
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-modeling-unity-catalog/2-design-data-ingestion-logic — module Microsoft : types d'extraction, formats source, organisation de la zone d'atterrissage
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-modeling-unity-catalog/3-choose-data-ingestion-tool — module Microsoft : choix d'outil, rôle d'ADF, pas d'ETL principal dans ADF
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-modeling-unity-catalog/6-choose-slowly-changing-dimension-type — module Microsoft : SCD 0 à 3, stratégie mixte
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-modeling-unity-catalog/8-design-temporal-history-table — module Microsoft : table temporelle, CDF, rétentions
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-modeling-unity-catalog/9-choose-granularity — module Microsoft : grain atomique ou agrégé
- https://learn.microsoft.com/en-us/training/modules/ingest-data-into-unity-catalog/6-ingest-data-spark-structured-streaming — module Microsoft : Structured Streaming, Kafka et Event Hubs, checkpoints, triggers
- https://learn.microsoft.com/en-us/azure/databricks/ingestion/overview — couches d'ingestion, « start with the most managed layer »
- https://learn.microsoft.com/en-us/azure/databricks/ingestion/lakeflow-connect/streaming-overview — connecteurs de streaming managés (Kafka, RabbitMQ)
- https://learn.microsoft.com/en-us/azure/databricks/tables/managed — tables managées Delta et Iceberg, fonctionnalités exclusives, récupération 7 jours
- https://learn.microsoft.com/en-us/azure/databricks/tables/external — formats des tables externes, privilèges, `abfss://`
- https://learn.microsoft.com/en-us/azure/databricks/tables/data-skipping — liquid recommandé (DBR 13.3+), Z-order incompatible et non idempotent, 32 colonnes de statistiques
- https://learn.microsoft.com/en-us/azure/databricks/delta/merge — sémantique `MERGE`, renvoi vers AUTO CDC pour SCD 1 et 2
- https://learn.microsoft.com/en-us/azure/databricks/ldp/event-hubs — Event Hubs comme source de pipeline par l'endpoint Kafka
- https://learn.microsoft.com/en-us/azure/event-hubs/azure-event-hubs-apache-kafka-overview — endpoint Kafka (tiers, SAS, OAuth, correspondance des concepts)
- https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-quotas — limites par tier
- https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-capture-overview — Capture en Avro vers ADLS
- https://learn.microsoft.com/en-us/azure/data-factory/transform-data-databricks-notebook — activité Notebook, `baseParameters`, `runOutput` (2 Mo)
- https://learn.microsoft.com/en-us/azure/data-factory/transform-data-databricks-job — activité Job, serverless
- https://learn.microsoft.com/en-us/azure/data-factory/connector-azure-databricks-delta-lake — connecteur Delta Lake d'ADF
- https://learn.microsoft.com/en-us/azure/data-factory/concepts-integration-runtime — integration runtimes
- https://learn.microsoft.com/en-us/fabric/data-warehouse/dimensional-modeling-dimension-tables — SCD et clé de substitution (modélisation dimensionnelle Microsoft)
