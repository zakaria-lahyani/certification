# 2. Data Ingestion and Loading — 21 %
> Databricks DE Associate · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [Modes d'ingestion](02-ingestion-loading/01-modes-ingestion.md) — batch complet, incrémental, Structured Streaming (triggers, checkpoints, Kafka), upload local one-shot
- [COPY INTO](02-ingestion-loading/02-copy-into.md) — syntaxe complète, idempotence, `force`, `mergeSchema`, `VALIDATE`, milliers de fichiers vs Auto Loader
- [Auto Loader](02-ingestion-loading/03-auto-loader.md) — options, inférence, schema hints, ARFN, `_rescued_data`, listing vs file events, production
- [Ingestion en SQL : `read_files` et streaming tables](02-ingestion-loading/04-ingestion-sql-read-files.md) — options, `STREAM`, `SCHEDULE`, refresh, droits et limites
- [Lakeflow Connect](02-ingestion-loading/05-lakeflow-connect.md) — standard vs managé, connections UC, gateway et staging, query-based, SCD, Partner Connect, choix de la méthode
- [Ingestion depuis un notebook : JDBC, ODBC, REST](02-ingestion-loading/06-ingestion-notebook-jdbc-rest.md) — lecture JDBC parallèle, connexion JDBC UC, REST vers un volume, secrets, Lakeflow Jobs
- [Données semi-structurées et non structurées](02-ingestion-loading/07-donnees-semi-structurees.md) — syntaxe `:`, `from_json`, `explode`, VARIANT, XML, CSV, `binaryFile`

## Ce qu'il faut maîtriser

### Vocabulaire 2026 : « standard » vs « managé »
Le guide d'examen parle de connecteurs Lakeflow Connect **standard** et **managés**. La doc actuelle (déc. 2026) a renommé la page « *Standard connectors in Lakeflow Connect* » en **« Ingest with SQL and Spark APIs »**. Correspondance :

| Terme de l'examen | Terme dans la doc actuelle | Contenu |
|---|---|---|
| **Connecteurs standard** | *SQL and Spark APIs* : Structured Streaming, Lakeflow pipelines, Databricks SQL | Auto Loader / `read_files` (stockage objet), `COPY INTO`, SFTP, Kafka, Kinesis, Pub/Sub, Pulsar, SQS. **Tu écris et maintiens le pipeline.** |
| **Connecteurs managés** | *Managed connectors* (*fully-managed*) | SaaS (Salesforce, Workday, ServiceNow, HubSpot, Jira, Google Analytics…), bases en CDC (SQL Server, MySQL, PostgreSQL, Oracle), fichiers d'entreprise (SharePoint, Google Drive), message buses (Kafka, RabbitMQ). **Databricks gère auth, CDC, retries, évolution du schéma et maintenance des API.** |
| Connecteurs partenaires | *Ingestion partners* (Fivetran, etc., certains via Partner Connect) | Outils tiers validés par Databricks |
| — | *Community connectors* / *Custom connectors* | Sources sans connecteur managé : open source sans SLA Databricks, ou connecteur maison |

- Les 3 couches, de la plus personnalisable à la plus automatisée : **Structured Streaming → Lakeflow pipelines (Lakeflow Spark Declarative Pipelines, ex-DLT) → managed connectors**.
- Règle de la doc : **commencer par la couche la plus managée**, et ne descendre d'un niveau que si elle ne couvre pas le besoin (source non supportée, logique sur mesure).
- Un même produit peut exister sur 2 couches. SharePoint, par exemple, a un connecteur managé (recommandé) **et** un accès par API standard (Auto Loader, `COPY INTO` ou `read_files` avec l'option `databricks.connection`).
- **Partner Connect** (connecteurs partenaires) : crée depuis l'UI un **compte d'essai** chez un partenaire (ex. **Fivetran** pour l'ingestion) et **provisionne automatiquement** côté Databricks un **SQL warehouse**, un **service principal** et un **personal access token** transmis au partenaire. Exige le plan **Premium** et un **workspace admin**. Les tables créées par un partenaire d'ingestion appartiennent à son service principal. À choisir quand la source n'a **pas de connecteur managé** mais qu'un outil partenaire la couvre, ou que l'entreprise utilise déjà cet outil.

### Modes d'ingestion
| Mode | Principe | Outils typiques |
|---|---|---|
| **Batch complet** | Relit toute la source à chaque run | `spark.read`, CTAS + `read_files`, `INSERT OVERWRITE` |
| **Incrémental** | Ne traite que le nouveau et mémorise ce qui est déjà chargé | `COPY INTO`, Auto Loader + `trigger(availableNow=True)`, streaming table, connecteur managé |
| **Streaming** | Traitement continu à faible latence | Auto Loader sans `availableNow`, Kafka, pipeline en mode *continuous* |

- Les pipelines d'ingestion tournent soit en mode **triggered** (planifié ou manuel, donc du batch incrémental), soit en mode **continuous**.
- **Batch Auto Loader** = `availableNow` : ça n'a **rien à voir** avec le mode de détection des fichiers (listing ou notification). Ce sont deux réglages indépendants.

### Fichiers locaux (one-shot, pas un pipeline)
| Chemin UI | Résultat | Limites |
|---|---|---|
| *New → Add or upload data → Create or modify a table* | Table **Delta managée** (UC ou Hive metastore) avec aperçu du schéma, renommage et typage des colonnes. Choix entre *Create new table* et *Overwrite existing table* | CSV, TSV, JSON, Avro, Parquet, Excel, texte. **< 2 Go au total**, **10 fichiers max** par upload, **pas de zip/tar**. Demande un compute actif (SQL warehouse, serverless ou dedicated) |
| *Upload files to a volume* | Fichiers bruts dans `/Volumes/<catalog>/<schema>/<volume>/…` | Tous formats. **5 Go par fichier** dans l'UI (au-delà : SDK Python ou Files API). Privilège **`WRITE VOLUME`** + `USE SCHEMA` / `USE CATALOG` |

- Le cas typique : déposer dans un volume, puis ingérer avec Auto Loader ou `COPY INTO`.

### COPY INTO (SQL, incrémental, idempotent)
```sql
CREATE TABLE IF NOT EXISTS main.bronze.orders;   -- table vide sans schéma (DBR 11.3+), utilisable seulement par COPY INTO
COPY INTO main.bronze.orders
FROM 'abfss://raw@monstockage.dfs.core.windows.net/orders/'   -- ou s3://, gs://, /Volumes/...
FILEFORMAT = JSON                                             -- CSV, JSON, AVRO, ORC, PARQUET, TEXT, BINARYFILE, XML (DBR 14.3+, avec rowTag)
FORMAT_OPTIONS ('multiLine' = 'true', 'mergeSchema' = 'true') -- options du reader : fusionne les schémas des fichiers source
COPY_OPTIONS ('mergeSchema' = 'true');                        -- fait évoluer le schéma de la table cible
```
| Clause / option | Rôle |
|---|---|
| `FROM (SELECT … FROM '<chemin>')` | Projection ou transformation légère à la volée. Pas de `GROUP BY` |
| `FILES = ('a.json', …)` | Liste explicite, **1 000 fichiers max**. Exclusif avec `PATTERN` |
| `PATTERN = '2026/12/*.json'` | Filtre glob |
| `VALIDATE [ALL \| n ROWS]` | Valide le parsing, le schéma et les contraintes **sans écrire** |
| `FORMAT_OPTIONS (...)` | Options du reader Spark : `header`, `inferSchema`, `multiLine`, `mergeSchema`… |
| `COPY_OPTIONS ('mergeSchema'='true')` | Évolution du schéma de la cible (défaut `false`) |
| `COPY_OPTIONS ('force'='true')` | **Désactive l'idempotence** : recharge même les fichiers déjà chargés (défaut `false`) |

- **Idempotent et rejouable** : les fichiers déjà chargés sont ignorés, **même s'ils ont été modifiés depuis**. Pour recharger un fichier corrigé, il faut `force = true` (idéalement avec `FILES`).
- **Accès** : external location avec `READ FILES` (ou volume), `CREATE TABLE` sur le schéma cible.
- **Concurrence** : plusieurs `COPY INTO` en parallèle sur des fichiers distincts finissent par passer, mais une seule commande sur plusieurs fichiers est plus performante.
- **Seuil de la doc (confirmé)** : fichiers « *in the order of thousands over time* » → `COPY INTO` ; « *millions or more over time* » → **Auto Loader**, qui demande moins d'opérations de découverte, découpe le travail en batches et gère mieux l'évolution du schéma. `COPY INTO` reste plus simple pour **recharger un sous-ensemble** de fichiers.
- Pour les utilisateurs SQL, Databricks recommande désormais une **streaming table + `read_files`** à la place de `COPY INTO`.

### Auto Loader (`cloudFiles`)
```python
(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "json")                                   # obligatoire
   .option("cloudFiles.schemaLocation", "/Volumes/main/raw/meta/orders_schema")
   .option("cloudFiles.inferColumnTypes", "true")                         # sinon tout en STRING pour JSON/CSV/XML
   .option("cloudFiles.schemaEvolutionMode", "addNewColumns")
   .option("cloudFiles.schemaHints", "amount DECIMAL(10,2), payload VARIANT")
   .load("abfss://raw@monstockage.dfs.core.windows.net/orders/")
 .writeStream
   .option("checkpointLocation", "/Volumes/main/raw/meta/orders_ckpt")
   .option("mergeSchema", "true")                  # laisse la table Delta cible suivre le nouveau schéma
   .trigger(availableNow=True)                     # « batch » : traite tout le nouveau puis s'arrête
   .toTable("main.bronze.orders"))
```
- Sources : S3, ADLS, GCS, Azure Blob, **volumes UC**. Formats `cloudFiles.format` : `json`, `csv`, `xml`, `parquet`, `avro`, `orc`, `text`, `binaryFile`.
- **Checkpoint** : les fichiers découverts sont mémorisés dans un RocksDB, dans le checkpoint → **exactly-once**, reprise après panne. Place-le dans un chemin **sans lifecycle policy**.
- Dans **Lakeflow pipelines** (le mode recommandé en production), le schéma et le checkpoint sont gérés pour toi.
- Options utiles :

| Option | Défaut | À retenir |
|---|---|---|
| `cloudFiles.maxFilesPerTrigger` | 1000 | Limite stricte de fichiers par micro-batch |
| `cloudFiles.maxBytesPerTrigger` | — | Limite souple, peut être dépassée |
| `cloudFiles.includeExistingFiles` | `true` | `false` = ignore l'historique déjà présent au 1er démarrage |
| `cloudFiles.allowOverwrites` | `false` | Retraiter un fichier réécrit (cas des **audit logs**, qui peuvent être écrasés) |
| `cloudFiles.cleanSource` | `OFF` | `DELETE` / `MOVE` des fichiers traités |
| `cloudFiles.partitionColumns` | — | Colonnes de partition Hive (`date=…/`), qui ne participent pas à l'évolution du schéma |
| `rescuedDataColumn` | `_rescued_data` | Renomme la colonne de secours |

**Inférence du schéma**
- JSON / CSV / XML : toutes les colonnes sont inférées en **STRING**, sauf avec `cloudFiles.inferColumnTypes = true` (défaut `false`). Parquet et Avro gardent leurs types encodés.
- Échantillon d'inférence : **50 Go ou 1 000 fichiers**, la première limite atteinte.
- Le schéma inféré et son historique sont stockés dans `cloudFiles.schemaLocation` (obligatoire pour inférer).
- `cloudFiles.schemaHints` force le type de certaines colonnes, `VARIANT` compris. Les hints sont **ignorés si tu fournis un schéma complet**.
- **`_rescued_data`** : un blob JSON contenant ce qui ne colle pas au schéma (type incompatible, colonne absente du schéma, casse différente), plus le chemin du fichier source. Ajoutée par défaut quand le schéma est inféré.

**Évolution du schéma (`cloudFiles.schemaEvolutionMode`)**
| Mode | Nouvelle colonne détectée |
|---|---|
| **`addNewColumns`** (défaut **sans** schéma fourni) | Ajoute la colonne au schéma, puis le stream **échoue** (`UnknownFieldException`). Au redémarrage, il repart avec le nouveau schéma |
| `addNewColumnsWithTypeWidening` | Pareil, et élargit aussi les types (int → long). Public Preview, DBR 16.4+ |
| **`rescue`** | Le schéma **n'évolue jamais** et le stream n'échoue pas : la colonne part dans `_rescued_data` |
| **`failOnNewColumns`** | Le stream échoue et **ne repart pas** tant que tu n'as pas mis à jour le schéma ou retiré le fichier fautif |
| **`none`** (défaut **avec** schéma fourni) | La colonne est ignorée sans échec. Pas de rescue, sauf si `rescuedDataColumn` est défini |

**Détection des fichiers**
| Mode | Fonctionnement | Quand |
|---|---|---|
| **Directory listing** (**défaut**) | Liste le répertoire à chaque micro-batch | Démarrage simple, aucune permission en plus. Coûteux sur de gros répertoires, surtout en continu |
| **File notification avec file events** (`cloudFiles.useManagedFileEvents = true`) | Cache d'événements géré par Databricks, alimenté par l'**external location avec file events activés** | **Recommandé pour la plupart des charges.** DBR 14.3 LTS+. Aucune permission à fournir dans le stream. Backfill automatique. Lancer le stream **au moins une fois tous les 7 jours** |
| File notification classique (`cloudFiles.useNotifications = true`) | Auto Loader crée **une file + un service de notification par stream** : SNS+SQS, Event Grid+Queue Storage ou Pub/Sub | Latence minimale. Demande des droits cloud élevés. Limites : 100 par bucket S3 ou GCS, 500 par compte de stockage Azure. Prévoir un `backfillInterval` |

- On peut **changer de mode entre deux redémarrages** sans perdre l'exactly-once.
- `cloudFiles.useIncrementalListing` est **déprécié** : migrer vers les file events.
- Aucun mode ne garantit l'**ordre** de traitement des fichiers.
- Monitoring : `SELECT * FROM cloud_files_state('<checkpoint>')`, et les métriques `numFilesOutstanding` / `numBytesOutstanding`.

**Triggers**
| Trigger | Comportement | Usage |
|---|---|---|
| `availableNow=True` | Traite tout le backlog en plusieurs batches, puis **s'arrête** | Job planifié ou déclenché par *file arrival*. Le moins cher |
| `processingTime='1 minute'` ou défaut (`0 seconds`) | Tourne **en continu** | Faible latence. Cher en directory listing |
| `once=True` | Un seul batch | **Déprécié**, à remplacer par `availableNow` |

- ⚠️ Sur **compute serverless** (et donc dans Free Edition), seuls `availableNow` (recommandé) et `once` sont supportés. Sans trigger explicite → erreur `INFINITE_STREAMING_TRIGGER_NOT_SUPPORTED`.

### SQL : `read_files` et streaming tables
```sql
-- Exploration ou batch (relit tout à chaque fois)
SELECT * FROM read_files('/Volumes/main/raw/landing/orders/', format => 'json', schemaHints => 'amount DECIMAL(10,2)');

-- Ingestion incrémentale (Auto Loader sous le capot), refresh planifié
CREATE OR REFRESH STREAMING TABLE main.bronze.orders_st
SCHEDULE EVERY 1 HOUR
AS SELECT *, _metadata.file_path AS src_file
   FROM STREAM read_files('/Volumes/main/raw/landing/orders/', format => 'json');

REFRESH STREAMING TABLE main.bronze.orders_st;        -- incrémental
REFRESH STREAMING TABLE main.bronze.orders_st FULL;   -- tronque puis retraite toute la source (risqué si la source ne garde pas l'historique, Kafka par ex.)
```
- **`STREAM` est obligatoire** dans une streaming table : c'est lui qui fait passer `read_files` par Auto Loader.
- ⚠️ Pour `read_files`, `inferColumnTypes` vaut **`true` par défaut** (contrairement à Auto Loader en Python, où c'est `false`).
- `read_files` : format auto-détecté si omis ; options `schema`, `schemaHints`, `schemaEvolutionMode` (défaut `addNewColumns` sans schéma), `rescuedDataColumn` présente par défaut.
- Chaque streaming table créée en Databricks SQL a son **pipeline serverless** dédié, géré par le système : la création et le refresh ne consomment pas de SQL warehouse.

### Message bus en API standard : Kafka avec Structured Streaming
```python
from pyspark.sql import functions as F
raw = (spark.readStream.format("kafka")
         .option("kafka.bootstrap.servers", "broker1:9092,broker2:9092")   # obligatoire
         .option("subscribe", "orders")            # ou subscribePattern (regex) ou assign (JSON de partitions) : un seul des trois
         .option("startingOffsets", "earliest")    # exemple de la doc en streaming : "latest"
         .load())
orders = (raw.select(F.from_json(F.col("value").cast("string"),
                                 "order_id BIGINT, amount DOUBLE, ts TIMESTAMP").alias("o"),
                     "topic", "partition", "offset", "timestamp")
             .select("o.*", "topic", "partition", "offset", "timestamp"))
(orders.writeStream.option("checkpointLocation", "/Volumes/main/raw/meta/kafka_ckpt")
       .trigger(availableNow=True).toTable("main.bronze.orders_kafka"))
```
- Schéma renvoyé : `key` et **`value` en binaire** (`BINARY`), `topic`, `partition`, `offset`, `timestamp`, `timestampType`. Il faut **caster `value` en string** puis `from_json` (ou `from_avro`).
- Batch Kafka : `spark.read` avec `startingOffsets = earliest` et `endingOffsets = latest`.
- SQL : `read_kafka(...)` n'est supporté **que** dans un Lakeflow pipeline ou une streaming table Databricks SQL.
- Auth : la doc cite les **service credentials Unity Catalog** (option `databricks.serviceCredential`).
- Faible latence continue → Lakeflow pipeline en mode continuous ; incrémental planifié → `availableNow`.

### Lakeflow Connect — connecteurs managés
**Briques**

| Brique | Rôle |
|---|---|
| **Connection** (securable UC) | Stocke l'authentification à la source. Créer : `CREATE CONNECTION` sur le **metastore**. Réutiliser : `USE CONNECTION` |
| **Ingestion pipeline** | Lit la source et écrit des **streaming tables** UC. Serverless |
| **Ingestion gateway** + **staging** (bases CDC uniquement) | Extrait les changements **en continu** vers un volume de staging. Tourne sur du **compute classique**, donc indisponible dans Free Edition |
| **Job** | Chaque planning ajouté crée un job Lakeflow Jobs, avec le pipeline comme tâche (on peut y ajouter des tâches) |

- Prérequis : workspace **Unity Catalog** + **serverless activé**, `USE CATALOG`, `USE SCHEMA`, `CREATE TABLE` (ou `CREATE SCHEMA`) sur la destination.
- Étapes dans l'UI (*Data Ingestion → Databricks connectors*) : connection → nom du pipeline et schéma des event logs → objets source (« tout sélectionner » inclut les **tables futures**) → catalog et schéma de destination → planning → notifications.
- Autres interfaces : API, SDK, CLI (`databricks connections create`, pipelines) et **Declarative Automation Bundles** (ex-DABs) : YAML avec `connection_name`, `objects`, destination, puis `databricks bundle deploy`.
- Comportement : le **1er run charge tout**, les suivants **seulement les changements** (quand la source le permet ; certaines tables ne supportent pas l'incrémental).
- **Historique** : SCD type 1 par **défaut** (écrasement). SCD type 2 via `scd_type = SCD_TYPE_2`, qui ajoute `__START_AT` et `__END_AT` (`__END_AT` NULL = version courante). Pas supporté par tous les connecteurs. `APPEND_ONLY` est réservé aux connecteurs query-based.
- Types de connecteurs managés :

| Type | Exemples | Particularité |
|---|---|---|
| SaaS | Salesforce, Workday (Reports), ServiceNow, HubSpot, Jira, Google Analytics, Zendesk… | API maintenue par Databricks |
| Base de données CDC | SQL Server, MySQL, PostgreSQL, Oracle | Gateway + staging, CDC continu. SQL Server propose aussi un mode *integrated CDC* à un seul pipeline ; Oracle (Beta) passe par l'*integrated CDC* (LogMiner), **sans gateway séparée** |
| Query-based | Oracle, Teradata, SQL Server, MySQL, MariaDB, PostgreSQL via une connexion **Lakehouse Federation** | Pas de gateway. Interroge la source selon un planning avec une **colonne curseur** (high-water mark). Ne capte que le dernier état, pas les états intermédiaires |
| Fichiers | SharePoint, Google Drive | Non structuré : `BINARYFILE`, **une ligne par fichier** avec ses métadonnées |
| Streaming | Kafka, RabbitMQ | Serverless |

- Pas de logique d'ingestion sur mesure : pour plus de contrôle, passer aux SQL/Spark APIs (Lakeflow pipelines, Structured Streaming).
- Coût : table système `system.billing.usage`.

### JDBC / ODBC / REST dans un notebook (orchestré par Lakeflow Jobs)
```python
user = dbutils.secrets.get(scope="erp", key="jdbc_user")       # jamais en dur
pwd  = dbutils.secrets.get(scope="erp", key="jdbc_password")
df = (spark.read.format("jdbc")
        .option("url", "jdbc:sqlserver://erp:1433;database=sales")
        .option("dbtable", "(SELECT * FROM dbo.orders WHERE order_date >= '2026-01-01') q")  # pushdown
        .option("user", user).option("password", pwd)
        .option("partitionColumn", "order_id")       # colonne numérique, date ou timestamp, bien répartie
        .option("lowerBound", "1").option("upperBound", "50000000")
        .option("numPartitions", "16")               # = nb de lectures parallèles (prudence au-delà de 50)
        .option("fetchsize", "10000")                # lignes par aller-retour (Oracle : 10 par défaut)
        .load())
df.write.mode("append").saveAsTable("main.bronze.erp_orders")
```
- **Par défaut, une lecture JDBC est mono-thread** (une seule tâche). Pour paralléliser, il faut **les 4 options** `partitionColumn` + `lowerBound` + `upperBound` + `numPartitions`. Les bornes servent à calculer le pas de découpage, **elles ne filtrent pas** les lignes (comportement Spark standard).
- `fetchsize` réduit les allers-retours réseau, mais ne parallélise rien.
- **Connexion JDBC Unity Catalog** (gouvernée, recommandée sur serverless et standard access mode) : le driver JAR est déposé dans un **volume**, puis `CREATE CONNECTION c TYPE JDBCENVIRONMENT (java_dependencies '[...jar]') OPTIONS (url ..., user ..., password ..., externalOptionsAllowList 'dbtable,query')`. Lecture : `spark.read.format("jdbc").option("databricks.connection", "c").option("query", "...").load()`, ou en SQL `remote_query('c', query => '...')`. Droits des utilisateurs : **`USE CONNECTION`** + `READ VOLUME` sur le volume du driver ; ils **ne voient jamais les identifiants**. Compute : serverless, DBR **17.3 LTS+** (Public Preview), **GA en DBR 19+** ; SQL warehouse pro ou serverless.
- **ODBC dans un notebook** : passe par une librairie Python côté **driver** (ex. `pyodbc`), donc **non distribuée** ; réservé aux petits volumes ou aux sources sans driver JDBC *(à vérifier : la doc Databricks ne documente pas ce cas)*. JDBC/ODBC sert surtout dans l'autre sens : des outils externes (BI) qui se connectent à un SQL warehouse.
- Doc Databricks : si **Lakehouse Federation** supporte la source, elle est préférée au JDBC brut. Pour une ingestion gouvernée et planifiée, le **connecteur query-based** ou CDC est encore mieux.
- **REST** : `requests.get(...)` avec pagination, retry et token dans un secret scope. Écrire le **JSON brut dans un volume** UC, puis l'ingérer avec Auto Loader (rejouable, auditable). Pour les petits volumes, on peut aussi créer un DataFrame et l'écrire directement en table UC.
- **Planifier** le notebook dans une tâche **Lakeflow Jobs** : planning, retries, alertes, ou déclencheur *file arrival* pour la suite du pipeline.
- **Lakehouse Federation** = interroger la source **sur place sans copier** les données. Ce n'est pas de l'ingestion.

### Choisir la méthode
| Besoin | Choix |
|---|---|
| Salesforce, Workday, ServiceNow… vers UC, peu de code, maintenance minimale | **Lakeflow Connect managé** (SaaS) |
| SQL Server, MySQL, PostgreSQL avec capture de **toutes** les modifications, quasi temps réel | **Connecteur managé CDC** (gateway) |
| Base sans CDC, ou avec CDC impossible à activer, sync planifiée | **Connecteur query-based** (colonne curseur) |
| Fichiers dans S3/ADLS/GCS, **millions** de fichiers, schéma qui évolue | **Auto Loader** (Python) ou **streaming table + `STREAM read_files`** (SQL) |
| **Milliers** de fichiers, SQL, rechargement ciblé de fichiers | **`COPY INTO`** |
| Kafka, Kinesis, Pub/Sub, faible latence, transformations sur mesure | Structured Streaming ou Lakeflow pipelines (API standard), voire connecteur managé Kafka |
| PDF, DOCX dans SharePoint ou Google Drive (RAG) | Connecteur managé **fichiers** (`BINARYFILE`) |
| Source sans connecteur, API maison | **Notebook REST/JDBC + Lakeflow Jobs**, connecteur **partenaire**, community ou custom |
| Un CSV sur ton laptop, une seule fois | UI *Add data* → table, ou upload dans un volume |
| Interroger sans copier | **Lakehouse Federation** (pas de l'ingestion) |

Critères de l'examen : **volume** (milliers ou millions), **fréquence** (ponctuel, planifié, continu), **type de données** (structuré, JSON, binaire), **gouvernance UC** (tout atterrit dans des tables UC ; connection et external location sont des securables).

### Semi-structuré et non structuré (JSON imbriqué, VARIANT, binaire)
```sql
-- Colonne STRING contenant du JSON : syntaxe « : » (renvoie une STRING)
SELECT raw:customer.address.city            AS city,
       raw:items[0].sku                     AS first_sku,     -- index à partir de 0
       raw:items[*].qty                     AS all_qty,       -- tous les éléments
       raw:amount::double                   AS amount,        -- cast avec ::
       from_json(raw, 'id INT, items ARRAY<STRUCT<sku STRING, qty INT>>') AS parsed
FROM main.bronze.events;

SELECT schema_of_json('{"id":1,"items":[{"sku":"A","qty":2}]}');       -- renvoie le DDL inféré
SELECT id, item.sku, item.qty
FROM (SELECT parsed.id, explode(parsed.items) AS item FROM ...);      -- une ligne par élément

SELECT parse_json(raw) AS v FROM main.bronze.events;   -- STRING → VARIANT (DBR 15.3+)
```
- Syntaxe `:` : le nom de champ est insensible à la casse, **sauf entre crochets** (`raw:['City']`). Un `null` JSON donne un vrai NULL SQL.
- PySpark : `from_json(col, schema)`, `schema_of_json(lit(sample))`, `col("a.b")` pour les structs, `explode` / `explode_outer` pour les tableaux (voir [fiche 03](03-transformation-modeling.md)).
- `multiLine = true` quand un objet JSON s'étend sur plusieurs lignes (un tableau JSON par fichier).
- **VARIANT** à l'ingestion : Auto Loader `.option("singleVariantColumn", "data")` (tout l'enregistrement dans une colonne, **pas de `rescuedDataColumn`**), `COPY INTO … FORMAT_OPTIONS ('singleVariantColumn'='data')`, ou `schemaHints 'payload VARIANT'`. Un enregistrement **malformé** ne peut pas être encodé en VARIANT. Une colonne VARIANT ne peut pas servir de clé de clustering, de partition ou de Z-order : extraire les champs souvent requêtés en colonnes typées.
- **Non structuré** : `binaryFile` (Auto Loader, `read_files`, `COPY INTO … FILEFORMAT = BINARYFILE`) donne une ligne par fichier (`path`, `modificationTime`, `length`, `content`). Le connecteur managé SharePoint ou Google Drive fait la même chose, en gérant la sync.

### Logs d'audit (question officielle)
- Livrés en **JSON**, en général **moins de 15 min** après l'événement une fois la livraison commencée. Une livraison ultérieure **peut écraser** un fichier existant : l'ingestion doit le tolérer (Auto Loader : penser à `cloudFiles.allowOverwrites`).

## Mind map
```mermaid
mindmap
  root((Ingestion))
    Modes
      Batch complet
      Incremental
      Streaming
      Upload local one shot
    COPY INTO
      Idempotent
      force recharge
      mergeSchema
      Milliers de fichiers
    Auto Loader
      cloudFiles format
      schemaLocation
      Checkpoint exactly once
      Schema evolution
        addNewColumns stop restart
        rescue jamais evolue
        failOnNewColumns
        none ignore
      Detection
        Directory listing defaut
        File events recommande
      availableNow batch
    SQL
      read_files
      STREAM read_files
    Lakeflow Connect
      Standard SQL Spark APIs
      Manage SaaS et CDC
      Connection UC
      Gateway et staging
      Query based curseur
    Notebook
      JDBC partitionColumn
      REST vers volume
      Secrets et Lakeflow Jobs
    Semi structure
      from json explode
      VARIANT
      binaryFile
```

## Cheat codes
- **« Mille → COPY, Million → Loader ».** C'est la règle de la doc : `COPY INTO` pour des milliers de fichiers dans le temps, Auto Loader pour des millions.
- **« COPY n'oublie jamais »** : un fichier déjà chargé est ignoré, **même modifié**. Seul `force = true` le recharge.
- **« Format = lire, Copy = écrire »** : `FORMAT_OPTIONS` parle au reader (fichiers source), `COPY_OPTIONS` à la table cible (`mergeSchema`, `force`).
- **« SaaS ou CDC → Connect managé ».** Salesforce, Workday, SQL Server : aucune raison d'écrire un JDBC à la main.
- **« Standard = Spark/SQL que j'écris, Managé = Databricks maintient ».**
- **ARFN = Add, Rescue, Fail, None** : les 4 modes d'évolution du schéma.
  - **A**dd évolue puis redémarre.
  - **R**escue ne change rien et range l'inattendu dans `_rescued_data`.
  - **F**ail bloque jusqu'à correction.
  - **N**one ignore en silence.
- **« Sans schéma : Add ; avec schéma : None »** : les deux valeurs par défaut.
- **« Stop puis repart » = addNewColumns.** Un arrêt après une nouvelle colonne est le comportement prévu : un job avec retries relance le stream.
- **« Tout en string » = JSON/CSV/XML sans `inferColumnTypes`.** Piège inverse : `read_files` infère les types par défaut.
- **« Hints = indices, pas schéma »** : `schemaHints` est ignoré si un schéma complet est fourni.
- **availableNow = « batch déguisé en stream ».** Traite tout le nouveau puis s'arrête. C'est le seul trigger « infini-safe » en serverless.
- **« Listing par défaut, Events recommandés, Notifications classiques = 1 file par stream ».**
- **« STREAM ou pas de stream »** : sans le mot-clé `STREAM`, `read_files` relit tout.
- **« JDBC = 1 thread tant que les 4 options ne sont pas là »** (partitionColumn, lowerBound, upperBound, numPartitions).
- **« Federation = regarder, Connect = copier ».**
- **Secret → `dbutils.secrets.get`**, jamais dans le code.
- **« Kafka parle binaire »** : `value` arrive en `BINARY` → `cast("string")` puis `from_json`. Options : `kafka.bootstrap.servers` + **un seul** parmi `subscribe` / `subscribePattern` / `assign`.
- **« JDBC gouverné = connexion UC »** : `option("databricks.connection", ...)` + `USE CONNECTION` ; l'utilisateur ne voit pas le mot de passe.
- **« Partner Connect = essai + SP + token + warehouse »** créés automatiquement (Premium, admin).
- **Audit logs = J.15.E : JSON, ~15 min, Écrasables.**

## Pièges d'examen
- Croire que `COPY INTO` recharge les mêmes fichiers à chaque run : il est **idempotent**. Croire à l'inverse qu'un fichier **modifié** sera rechargé : non, il faut `force`.
- Mettre `mergeSchema` seulement dans `FORMAT_OPTIONS` en pensant faire évoluer la table : l'évolution de la cible se règle dans `COPY_OPTIONS`.
- Utiliser `FILES` avec plus de 1 000 fichiers, ou combiner `FILES` et `PATTERN`.
- Prendre l'arrêt d'Auto Loader en `addNewColumns` pour une panne : il suffit de redémarrer.
- Confondre `addNewColumns` (redémarre seul) et `failOnNewColumns` (bloque jusqu'à une action manuelle).
- Choisir `rescue` quand on veut que le schéma **évolue** : `rescue` ne l'évolue jamais.
- Croire qu'avec un schéma fourni, les nouvelles colonnes sont sauvées : par défaut (`none`), elles sont **ignorées**.
- Oublier `schemaLocation` / `checkpointLocation` : sans eux, pas d'inférence persistée ni d'exactly-once. Supprimer le checkpoint = tout retraiter.
- Penser que « batch Auto Loader » = directory listing : le batch, c'est le **trigger** `availableNow`.
- Choisir `useNotifications` quand l'énoncé dit « *sans permissions cloud supplémentaires* » ou « *minimal setup* » : la bonne réponse, ce sont les **file events** sur l'external location.
- Proposer `useIncrementalListing` : c'est déprécié.
- Écrire un `readStream` sans trigger sur serverless : il échoue. Il faut `availableNow`.
- Oublier `STREAM` devant `read_files` dans une streaming table.
- Écrire un connecteur JDBC maison pour Salesforce alors qu'un **connecteur managé** existe.
- Croire qu'un connecteur managé permet de coder sa propre logique de transformation à l'ingestion : non, il faut descendre aux SQL/Spark APIs.
- Oublier que les connecteurs de **bases CDC** ont besoin d'une **gateway** (compute classique, continue) et que les connecteurs query-based n'en ont pas.
- Attendre de l'historique (SCD2) par défaut : le défaut est **SCD type 1**.
- Croire que l'upload local est un pipeline récurrent, ou qu'il accepte des zip ou plus de 2 Go.
- Supposer que les fichiers de logs d'audit sont **immuables**.
- Confondre **Lakehouse Federation** (requête sur place) et ingestion (copie dans Delta).
- Croire que `fetchsize` parallélise une lecture JDBC, ou que `lowerBound` / `upperBound` filtrent les lignes.
- Faire `.repartition(16)` après un `spark.read.jdbc` mono-thread en croyant accélérer la lecture.
- Mettre un token d'API ou un mot de passe JDBC en clair dans le notebook.
- Lire Kafka et appliquer `from_json` directement sur `value` sans le caster : `value` est binaire.
- Utiliser `read_kafka` dans une requête SQL ad hoc sur un warehouse : supporté seulement dans un Lakeflow pipeline ou une streaming table.
- Croire qu'il faut fournir url, user et password à chaque lecture avec une connexion JDBC UC : la connexion les porte, il suffit de `USE CONNECTION`.

## Lab guidé
**Durée** : 45–60 min · **Environnement** : Databricks **Free Edition** (serverless, catalog `workspace`) pour les étapes 1 à 9. L'étape 10 demande un workspace **Premium (Azure Databricks)** et un compte source (Salesforce Developer Edition ou SQL Server). Ne fais que la lecture dans Free Edition.

> Free Edition = serverless uniquement → **toujours** `trigger(availableNow=True)`. L'accès Internet sortant est restreint : l'étape REST simule la réponse de l'API.

**1. Préparer le schéma et le volume** (notebook, cellule SQL)
```sql
CREATE SCHEMA IF NOT EXISTS workspace.lab_ingest;
CREATE VOLUME IF NOT EXISTS workspace.lab_ingest.raw;
```

**2. Générer des fichiers JSON source** (Python)
```python
import json
base = "/Volumes/workspace/lab_ingest/raw"
def put(path, rows):
    dbutils.fs.put(path, "\n".join(json.dumps(r) for r in rows), overwrite=True)

put(f"{base}/orders/2026-12-01.json", [{"order_id": 1, "customer": "acme", "amount": 10.5},
                                       {"order_id": 2, "customer": "globex", "amount": 20.0}])
put(f"{base}/orders/2026-12-02.json", [{"order_id": 3, "customer": "acme", "amount": 7.25}])
display(dbutils.fs.ls(f"{base}/orders"))
```

**3. COPY INTO : idempotence et `force`**
```sql
CREATE TABLE IF NOT EXISTS workspace.lab_ingest.orders_copy;
COPY INTO workspace.lab_ingest.orders_copy
FROM '/Volumes/workspace/lab_ingest/raw/orders/'
FILEFORMAT = JSON
FORMAT_OPTIONS ('mergeSchema' = 'true')
COPY_OPTIONS ('mergeSchema' = 'true');
```
- 👀 Résultat : `num_affected_rows = 3`. **Relance la même commande** → 0 ligne, car les fichiers sont déjà chargés.
- Relance avec `COPY_OPTIONS ('force' = 'true')` et `FILES = ('2026-12-02.json')` → +1 ligne, un **doublon**. Vérifie avec `SELECT order_id, count(*) FROM workspace.lab_ingest.orders_copy GROUP BY 1`.
- Teste `VALIDATE ALL` à la place des options : rien n'est écrit.

**4. Auto Loader : inférence (Python)**
```python
meta = "/Volumes/workspace/lab_ingest/raw/_meta"
def run_loader(mode="addNewColumns", infer="false", target="orders_al", suffix="al"):
    return (spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "json")
        .option("cloudFiles.schemaLocation", f"{meta}/schema_{suffix}")
        .option("cloudFiles.inferColumnTypes", infer)
        .option("cloudFiles.schemaEvolutionMode", mode)
        .load(f"{base}/orders/")
        .writeStream
        .option("checkpointLocation", f"{meta}/ckpt_{suffix}")
        .option("mergeSchema", "true")
        .trigger(availableNow=True)
        .toTable(f"workspace.lab_ingest.{target}"))

run_loader().awaitTermination()
spark.table("workspace.lab_ingest.orders_al").printSchema()
```
- 👀 Toutes les colonnes sont en `string`, et la colonne `_rescued_data` est présente.
- Supprime la table et les dossiers `schema_al` / `ckpt_al` (`dbutils.fs.rm(..., True)`), puis relance avec `infer="true"` → `order_id: long`, `amount: double`.
- Relance une 2e fois sans rien changer → 0 nouvelle ligne : c'est le **checkpoint** qui joue.

**5. Évolution du schéma : `addNewColumns`**
```python
put(f"{base}/orders/2026-12-03.json", [{"order_id": 4, "customer": "initech", "amount": 5.0, "channel": "web"}])
run_loader(infer="true").awaitTermination()      # 1er run
```
- 👀 Le stream **échoue** avec une erreur qui mentionne `UnknownFieldException` / nouvelle colonne `channel`.
- Ouvre le dossier `schema_al/_schemas` : une nouvelle version du schéma y a été écrite.
- **Relance la même cellule** → succès. `channel` existe désormais dans la table (NULL pour les anciennes lignes).

**6. Données sauvées : type incompatible**
```python
put(f"{base}/orders/2026-12-04.json", [{"order_id": 5, "customer": "acme", "amount": "N/A", "channel": "store"}])
run_loader(infer="true").awaitTermination()
display(spark.sql("SELECT order_id, amount, _rescued_data FROM workspace.lab_ingest.orders_al WHERE order_id = 5"))
```
- 👀 `amount` est NULL et `_rescued_data` contient `{"amount":"N/A","_file_path":"…"}`.

**7. Mode `rescue` : schéma figé**
```python
put(f"{base}/orders/2026-12-05.json", [{"order_id": 6, "customer": "umbrella", "amount": 9.9, "channel": "web", "coupon": "XMAS"}])
run_loader(mode="rescue", infer="true", target="orders_rescue", suffix="rescue").awaitTermination()   # 1er run : schéma inféré sur les fichiers existants
put(f"{base}/orders/2026-12-06.json", [{"order_id": 7, "customer": "acme", "amount": 3.0, "promo": "BF26"}])
run_loader(mode="rescue", infer="true", target="orders_rescue", suffix="rescue").awaitTermination()   # 2e run
display(spark.sql("SELECT order_id, _rescued_data FROM workspace.lab_ingest.orders_rescue WHERE order_id = 7"))
```
- 👀 Le 2e run passe **sans échec**. Il n'y a pas de colonne `promo` : `{"promo":"BF26",…}` est dans `_rescued_data`. Compare avec l'étape 5.

**8. Suivi de l'état d'Auto Loader**
```sql
SELECT path, commit_time FROM cloud_files_state('/Volumes/workspace/lab_ingest/raw/_meta/ckpt_al');
```
- 👀 Une ligne par fichier découvert.

**9. SQL : streaming table + `read_files` + JSON imbriqué**
```python
put(f"{base}/events/e1.json", [{"id": 1, "customer": {"name": "acme", "address": {"city": "Lyon"}},
                                "items": [{"sku": "A", "qty": 2}, {"sku": "B", "qty": 1}]}])
```
```sql
CREATE OR REFRESH STREAMING TABLE workspace.lab_ingest.events_st
AS SELECT *, _metadata.file_path AS src_file
   FROM STREAM read_files('/Volumes/workspace/lab_ingest/raw/events/', format => 'json');

DESCRIBE workspace.lab_ingest.events_st;            -- 👀 types inférés (inferColumnTypes=true par défaut), customer en STRUCT, items en ARRAY<STRUCT>

SELECT id, customer.address.city, item.sku, item.qty
FROM workspace.lab_ingest.events_st LATERAL VIEW explode(items) t AS item;   -- 👀 2 lignes

-- JSON brut en STRING → syntaxe « : », from_json, VARIANT
SELECT value:customer.address.city AS city,
       from_json(value, 'id INT, items ARRAY<STRUCT<sku STRING, qty INT>>').items AS items,
       parse_json(value):items[0].sku::string AS first_sku
FROM read_files('/Volumes/workspace/lab_ingest/raw/events/', format => 'text');
```
- Ajoute un fichier `e2.json` puis lance `REFRESH STREAMING TABLE workspace.lab_ingest.events_st;` → 👀 seule la nouvelle ligne est traitée.
- Si Free Edition refuse le pipeline (limite d'1 pipeline actif par type), supprime la streaming table d'un ancien lab. Si la création échoue depuis le notebook, exécute le `CREATE` dans le **SQL Editor** (SQL warehouse).

**10. REST simulé + Job (Free Edition), puis Lakeflow Connect (Premium)**
```python
import requests, json, datetime   # en vrai : resp = requests.get(url, headers={"Authorization": f"Bearer {dbutils.secrets.get('api','token')}"}, timeout=30)
payload = [{"ticket_id": 101, "status": "open", "tags": ["vip"]}]          # simule resp.json()
ts = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%S")
dbutils.fs.put(f"{base}/api_tickets/{ts}.json", "\n".join(json.dumps(r) for r in payload), overwrite=True)
```
- Mets cette cellule et un Auto Loader `availableNow` vers `tickets_bronze` dans un notebook. Crée un **job Lakeflow Jobs** (planning horaire, 2 retries) : les retries absorbent l'arrêt `addNewColumns`.
- **Premium uniquement** : *Data Ingestion → Salesforce* (ou SQL Server). Crée une connection UC, choisis 2 objets, une destination et un planning, puis lance le pipeline.
  - 👀 Des streaming tables apparaissent, ainsi qu'un job par planning.
  - Active SCD type 2 et observe `__START_AT` / `__END_AT` après une modification dans la source.

**Nettoyage** : `DROP SCHEMA workspace.lab_ingest CASCADE;`

## Questions d'entraînement

**Q1.** *(Objectif : COPY INTO)* A data engineer loads daily CSV files from an ADLS external location into a Unity Catalog table with `COPY INTO`. A vendor re-uploads a corrected version of `sales_2026_12_01.csv` with the same name. The next scheduled `COPY INTO` run inserts no rows from that file. What is the simplest way to load the corrected file?

- A. Add `COPY_OPTIONS ('mergeSchema' = 'true')` to the command
- B. Rerun `COPY INTO` with `FILES = ('sales_2026_12_01.csv')` and `COPY_OPTIONS ('force' = 'true')`
- C. Run `REFRESH TABLE` on the target table, then rerun `COPY INTO`
- D. Add `VALIDATE ALL` to the command so modified files are detected

<details><summary>Réponse</summary>

**B.** `COPY INTO` ignore les fichiers déjà chargés, **même modifiés**. `force = true` désactive l'idempotence, et `FILES` limite le rechargement au seul fichier corrigé. Il faudra ensuite gérer l'ancienne version des lignes, par exemple avec un `DELETE` ciblé ou un `MERGE` en aval.
- A : `mergeSchema` ne sert qu'à l'évolution du schéma, pas au suivi des fichiers.
- C : `REFRESH TABLE` invalide un cache de métadonnées, il ne touche pas à l'état de chargement de `COPY INTO`.
- D : `VALIDATE` contrôle les données sans rien écrire.
</details>

**Q2.** *(Objectif : Auto Loader, évolution du schéma)* An Auto Loader stream ingests JSON from cloud storage without a user-provided schema. Upstream teams frequently add new fields, and the business wants these fields to appear as new columns in the bronze table automatically, with no manual intervention. Which configuration meets the requirement?

- A. `cloudFiles.schemaEvolutionMode = rescue` and a job with no retries
- B. `cloudFiles.schemaEvolutionMode = addNewColumns` (default), run in a Lakeflow Jobs task configured with retries
- C. `cloudFiles.schemaEvolutionMode = failOnNewColumns` with an alert to the data team
- D. `cloudFiles.schemaEvolutionMode = none` with `cloudFiles.inferColumnTypes = true`

<details><summary>Réponse</summary>

**B.** `addNewColumns` met à jour le schéma dans `schemaLocation`, puis arrête le stream. Le retry de la tâche (ou un pipeline Lakeflow) le relance avec la nouvelle colonne.
- A : `rescue` ne fait jamais évoluer le schéma ; les champs atterrissent dans `_rescued_data`.
- C : `failOnNewColumns` exige une intervention manuelle.
- D : `none` ignore les nouvelles colonnes. `inferColumnTypes` ne concerne que les types.
</details>

**Q3.** *(Objectif : Auto Loader, application du schéma)* A regulated pipeline must keep a fixed, approved schema for a bronze table. The stream must never stop because of unexpected fields, but those unexpected values must not be lost so they can be audited later. Which Auto Loader setting is most appropriate?

- A. `cloudFiles.schemaEvolutionMode = rescue`
- B. `cloudFiles.schemaEvolutionMode = none` without a rescued data column
- C. `cloudFiles.schemaEvolutionMode = addNewColumns`
- D. `cloudFiles.schemaHints` listing all approved columns

<details><summary>Réponse</summary>

**A.** `rescue` garde le schéma figé, ne fait jamais échouer le stream et range les données inattendues dans `_rescued_data`.
- B : `none` ignore les nouvelles colonnes : les données sont **perdues** si aucune colonne de secours n'est définie.
- C : `addNewColumns` modifie le schéma approuvé et arrête le stream.
- D : les hints guident l'inférence des types, ils ne figent pas le schéma et ne décident pas de la gestion des nouvelles colonnes.
</details>

**Q4.** *(Objectif : Auto Loader, détection des fichiers)* An Auto Loader stream reads from an ADLS container that now holds tens of millions of files. Directory listing has become slow and expensive. The platform team wants the recommended approach that avoids creating cloud queues per stream and requires no extra cloud permissions in the stream configuration. What should the data engineer do?

- A. Set `cloudFiles.useNotifications = true` so Auto Loader creates an Event Grid subscription and a queue
- B. Increase `cloudFiles.maxFilesPerTrigger` to 100000
- C. Enable file events on the Unity Catalog external location and set `cloudFiles.useManagedFileEvents = true`
- D. Set `cloudFiles.useIncrementalListing = true`

<details><summary>Réponse</summary>

**C.** Les file events gérés par Databricks, activés sur l'external location, sont le mode **recommandé pour la plupart des charges**. La découverte devient incrémentale, sans file par stream ni permission à fournir dans le stream.
- A : le mode notification classique crée une file **par stream** et demande des rôles Azure élevés.
- B : `maxFilesPerTrigger` dimensionne les batches, mais ne change pas le coût de la découverte.
- D : `useIncrementalListing` est **déprécié**.
</details>

**Q5.** *(Objectif : configurer Lakeflow Connect)* A company wants to replicate an on-premises SQL Server database into Unity Catalog, capturing inserts, updates and deletes continuously, with minimal custom code. Which set of components does the managed solution require?

- A. A Unity Catalog connection, an ingestion gateway with staging storage, and an ingestion pipeline writing streaming tables
- B. A Lakehouse Federation foreign catalog queried directly by BI dashboards
- C. An Auto Loader stream pointing to the SQL Server transaction log directory
- D. A notebook using `spark.read.format("jdbc")` scheduled nightly with a full overwrite

<details><summary>Réponse</summary>

**A.** Un connecteur managé de base de données CDC combine une connection UC (l'authentification), une **gateway** continue qui extrait les changements vers un **staging**, et un pipeline d'ingestion serverless qui alimente des streaming tables.
- B : Federation interroge la source sur place, ce n'est pas une réplication.
- C : Auto Loader lit des fichiers dans un stockage objet, pas un journal de transactions SQL Server.
- D : un JDBC nocturne en full overwrite n'est ni continu ni incrémental, et demande du code maison.
</details>

**Q6.** *(Objectif : choisir la méthode)* An HR analytics team needs Workday report data refreshed daily in Unity Catalog. Requirements: governed tables, scheduled refresh, minimal maintenance when the Workday API changes. Which option should the data engineer choose first?

- A. A Python notebook calling the Workday REST API, scheduled with Lakeflow Jobs
- B. A Lakeflow Connect managed connector for Workday with a daily schedule
- C. `COPY INTO` pointing to the Workday API endpoint
- D. Lakehouse Federation to query Workday in place

<details><summary>Réponse</summary>

**B.** La doc recommande de commencer par la couche la plus managée. Le connecteur Workday gère l'authentification, l'incrémental, les retries et la **maintenance de l'API**, et il écrit des tables UC.
- A : fonctionne, mais c'est toi qui maintiens le code et les changements d'API.
- C : `COPY INTO` charge des **fichiers** depuis un stockage, pas un endpoint d'API.
- D : Federation ne copie pas les données, et Workday n'est pas une source Federation de base de données.
</details>

**Q7.** *(Objectif : JDBC dans un notebook)* A notebook reads a 400-million-row PostgreSQL table with `spark.read.format("jdbc")` using only `url`, `dbtable`, `user` and `password`. The Spark UI shows a single task running for hours. Which change most directly fixes the bottleneck?

- A. Call `.repartition(64)` on the DataFrame after `load()`
- B. Increase `spark.sql.shuffle.partitions` to 400
- C. Set `partitionColumn`, `lowerBound`, `upperBound` and `numPartitions` on the JDBC reader
- D. Set `fetchsize` to 100000 and keep the other options unchanged

<details><summary>Réponse</summary>

**C.** Par défaut, une lecture JDBC est mono-thread. Les 4 options découpent la requête en `numPartitions` lectures parallèles sur une colonne bien répartie.
- A : le `repartition` intervient **après** la lecture mono-thread, qui reste le goulot.
- B : `shuffle.partitions` ne concerne que les shuffles, pas la lecture.
- D : `fetchsize` réduit les allers-retours, mais il n'y a toujours qu'une seule connexion.
</details>

**Q8.** *(Objectif : client REST dans un notebook)* A partner exposes order events through a paginated REST API. The team must ingest hourly, keep an immutable replayable copy of raw responses, and govern everything with Unity Catalog. Which design is best?

- A. Store the API token in a notebook variable, call the API, and overwrite a Delta table each hour
- B. Call the API in a notebook using a token from a secret scope, write raw JSON files to a Unity Catalog volume, ingest them with Auto Loader `availableNow`, and schedule the notebook with Lakeflow Jobs
- C. Write the API responses to the driver's local `/tmp` directory and run `COPY INTO` from there
- D. Use `COPY INTO ... FROM 'https://partner/api/orders'` in a SQL warehouse

<details><summary>Réponse</summary>

**B.** Les secrets restent dans un secret scope. Le JSON brut dans un volume UC est gouverné et rejouable, Auto Loader l'ingère de façon incrémentale et exactly-once, et Lakeflow Jobs planifie l'ensemble avec des retries.
- A : un token en clair est une faille de sécurité, et l'overwrite perd l'historique brut.
- C : le disque local du driver est éphémère et non gouverné.
- D : `COPY INTO` lit des chemins de stockage, pas une API REST.
</details>

**Q9.** *(Objectif : semi-structuré, JSON imbriqué)* A bronze table has a STRING column `raw` containing JSON like `{"id":1,"items":[{"sku":"A","qty":2},{"sku":"B","qty":1}]}`. The silver table must have one row per item with typed `sku` and `qty` columns. Which approach is correct?

- A. `SELECT raw:items.sku, raw:items.qty FROM bronze`
- B. `SELECT schema_of_json(raw) FROM bronze`
- C. Parse with `from_json(raw, 'id INT, items ARRAY<STRUCT<sku STRING, qty INT>>')`, then `explode` the `items` array and select `item.sku`, `item.qty`
- D. Apply `flatten(raw)` to turn the nested array into rows

<details><summary>Réponse</summary>

**C.** `from_json` produit un `ARRAY<STRUCT>` typé, et `explode` génère une ligne par élément.
- A : la syntaxe `:` renvoie des **STRING** et ne génère pas une ligne par élément.
- B : `schema_of_json` renvoie seulement la définition du schéma, pas les données.
- D : `flatten` aplatit un tableau de tableaux en un seul tableau, sans créer de lignes, et ne s'applique pas à une STRING.
</details>

**Q10.** *(Objectif : modes d'ingestion, streaming tables SQL)* A SQL-only analyst team receives new CSV files every few minutes in a Unity Catalog volume. They want incremental ingestion (each file processed once), refreshed every hour, without writing Python. What should they create?

- A. `CREATE TABLE t AS SELECT * FROM read_files('/Volumes/.../landing', format => 'csv')`, recreated every hour
- B. `CREATE OR REFRESH STREAMING TABLE t SCHEDULE EVERY 1 HOUR AS SELECT * FROM STREAM read_files('/Volumes/.../landing', format => 'csv')`
- C. A view over `read_files('/Volumes/.../landing', format => 'csv')`
- D. Upload the files each hour through the *Add data* UI

<details><summary>Réponse</summary>

**B.** Une streaming table avec `STREAM read_files` utilise Auto Loader : chaque fichier est traité une seule fois, avec un refresh planifié sur un pipeline serverless dédié. C'est l'alternative recommandée à `COPY INTO` pour les utilisateurs SQL.
- A : un CTAS relit **tous** les fichiers à chaque fois, ce qui n'est pas incrémental et coûte cher.
- C : une vue relit tous les fichiers à chaque requête et ne matérialise rien.
- D : l'upload UI est manuel et ponctuel, ce n'est pas un pipeline.
</details>

## Auto-test
1. Un stream Auto Loader s'arrête avec `UnknownFieldException` après l'arrivée d'une nouvelle colonne. Que se passe-t-il, et que faire ?
<details><summary>Réponse</summary>

C'est le mode `addNewColumns` (défaut sans schéma fourni) : le schéma a été mis à jour dans `schemaLocation`. Il suffit de redémarrer le stream ; un job avec retries ou un pipeline Lakeflow le fait automatiquement.
</details>

2. Tu veux garder un schéma figé sans jamais faire échouer le stream, tout en conservant les données inattendues. Quel mode ?
<details><summary>Réponse</summary>

`rescue` : les données inattendues vont dans `_rescued_data`. Attention, `none` les ignorerait.
</details>

3. Ingestion quotidienne de tables Salesforce dans UC avec un minimum de code. Quelle solution ?
<details><summary>Réponse</summary>

Un connecteur **managé** Lakeflow Connect : une connection UC (`CREATE CONNECTION` sur le metastore), un ingestion pipeline serverless vers des streaming tables, puis un planning (qui crée un job).
</details>

4. Quel mode de détection Auto Loader est recommandé pour la production à grande échelle ?
<details><summary>Réponse</summary>

La **file notification avec file events** (`cloudFiles.useManagedFileEvents = true`), activée sur l'external location, sur DBR 14.3 LTS+. Le directory listing reste le défaut, et `useNotifications` est le mode classique (une file par stream).
</details>

5. Comment exécuter Auto Loader comme un batch planifié ?
<details><summary>Réponse</summary>

Avec `.trigger(availableNow=True)` dans une tâche Lakeflow Jobs planifiée ou déclenchée par l'arrivée de fichiers (*file arrival*). C'est aussi le seul trigger « infini » accepté sur serverless.
</details>

## Sources
- https://docs.databricks.com/aws/en/ingestion/ — Ingest with SQL and Spark APIs (ex-« Standard connectors »), 3 couches, « start with the most managed layer »
- https://learn.microsoft.com/en-us/azure/databricks/ingestion/ — même page (miroir Azure, mise à jour du 10/12/2026), tableau des options par source
- https://docs.databricks.com/aws/en/ingestion/overview — catégories Lakeflow Connect (managed, community, custom, ingestion partners)
- https://docs.databricks.com/aws/en/connect/streaming/kafka — Kafka : options `kafka.bootstrap.servers` / `subscribe`, schéma binaire, `from_json`, `read_kafka`, service credentials
- https://docs.databricks.com/aws/en/connect/jdbc-connection — connexion JDBC Unity Catalog (`JDBCENVIRONMENT`, `databricks.connection`, `remote_query`, `USE CONNECTION`, DBR 17.3+ / GA 19+)
- https://docs.databricks.com/aws/en/partner-connect/ — Partner Connect : essai partenaire, SQL warehouse + service principal + PAT provisionnés, Premium + admin
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/ — briques (connection, gateway, staging, pipeline), plannings, query-based
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/salesforce-pipeline — prérequis, privilèges, étapes UI et bundles
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/sql-server-overview — gateway vs integrated CDC
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/oracle-integrated-overview — Oracle : integrated CDC (Beta, LogMiner), sans gateway séparée
- https://docs.databricks.com/aws/en/query/formats/xml — XML natif (DBR 14.3+) dans Auto Loader, `read_files` et `COPY INTO`
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/scd — SCD type 1 par défaut, `scd_type`, `__START_AT` / `__END_AT`
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/query-based-overview — connecteurs query-based (colonne curseur, Federation)
- https://docs.databricks.com/aws/en/ingestion/sharepoint — SharePoint par SQL/Spark APIs (`binaryFile`, `databricks.connection`) vs connecteur managé
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/ — `COPY INTO` (milliers) vs Auto Loader (millions)
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/copy-into/ — idempotence, table vide sans schéma, recommandation streaming tables
- https://docs.databricks.com/aws/en/sql/language-manual/delta-copy-into — syntaxe, `force`, `mergeSchema`, `FILES` (1 000), `VALIDATE`
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/ — Auto Loader, RocksDB, exactly-once, formats
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema — inférence, modes d'évolution, hints, `_rescued_data`
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/options — options et valeurs par défaut
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/file-detection-modes — directory listing vs notification, recommandation file events
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/file-notification-mode — `useManagedFileEvents`, `useNotifications`, limites
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/production — `availableNow`, coûts, `cloud_files_state`, `maxFilesPerTrigger`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/read_files — `read_files`, `STREAM`, `inferColumnTypes = true` par défaut
- https://docs.databricks.com/aws/en/sql/mv-st/streaming — streaming tables en SQL, `SCHEDULE`, `REFRESH … FULL`
- https://docs.databricks.com/aws/en/ingestion/create-or-modify-table — upload UI : formats, < 2 Go, 10 fichiers, pas de zip
- https://docs.databricks.com/aws/en/ingestion/file-upload/upload-to-volume — upload vers un volume : 5 Go, `WRITE VOLUME`
- https://docs.databricks.com/aws/en/connect/external-systems/jdbc — options JDBC, mono-thread par défaut, `fetchsize`, secrets
- https://docs.databricks.com/aws/en/semi-structured/json — syntaxe `:`, `[*]`, `::`, `from_json`
- https://docs.databricks.com/aws/en/ingestion/variant — ingestion en VARIANT (`singleVariantColumn`, DBR 15.3+)
- https://docs.databricks.com/aws/en/compute/serverless/limitations — triggers supportés en serverless
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations — Free Edition : serverless seul, pas de connecteurs CDC
