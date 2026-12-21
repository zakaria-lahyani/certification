# 2. Data Ingestion & Acquisition — 12 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md)

~7 questions. L'examen teste surtout **« quel outil pour quelle source et quelle contrainte »** (CDC, confidentialité, zéro copie, gouvernance). Les bases (Auto Loader, `COPY INTO`, vocabulaire Lakeflow Connect) sont dans la [fiche Associate 02](../../01-databricks-de-associate/topics/02-ingestion-loading.md) : ici on va plus loin.

## Fiches détaillées par sujet
- [Formats de données et de tables](02-ingestion-acquisition/01-formats.md) — Delta source (`skipChangeCommits`), CDF, `binaryFile`, Iceberg (REST catalog, Iceberg reads), JSON/CSV/VARIANT, Auto Loader niveau Pro
- [Bus de messages](02-ingestion-acquisition/02-message-buses.md) — Kafka/Event Hubs (options, `value` binaire, auth, service credential), Kinesis, Pub/Sub, `read_kafka`, écriture vers Kafka
- [Pipelines CDC incrémentaux](02-ingestion-acquisition/03-cdc-pipelines.md) — AUTO CDC (SCD 1/2, bitemporal), FROM SNAPSHOT, tables Iceberg de pipeline et leurs limites, Iceberg reads V3
- [Lakeflow Connect pour bases relationnelles](02-ingestion-acquisition/04-lakeflow-connect.md) — gateway vs integrated CDC, prérequis SQL Server / MySQL / PostgreSQL, SCD, schéma, query-based
- [OpenSharing (ex-Delta Sharing)](02-ingestion-acquisition/05-opensharing.md) — D2D vs D2O, shares, recipients, token et OIDC federation, `GRANT SELECT ON SHARE`, limites
- [Clean Rooms](02-ingestion-acquisition/06-clean-rooms.md) — prérequis, assets, approbation des notebooks, runner, output tables 30 jours, privilèges, quotas
- [Lakehouse Federation](02-ingestion-acquisition/07-federation.md) — query vs catalog federation, connexion et secrets, `CREATE FOREIGN CATALOG`, privilèges, pushdown, limites

## Ce qu'il faut maîtriser

### Arbre de décision : quel outil ?
| Besoin dans l'énoncé | Outil attendu | Pourquoi / mot-clé |
|---|---|---|
| Fichiers qui arrivent dans S3/ADLS/GCS ou un volume, millions de fichiers | **Auto Loader** (`cloudFiles`) ou `STREAM read_files` | Incrémental, exactly-once, évolution de schéma |
| Kafka, Event Hubs, Kinesis, Pub/Sub, transformations sur mesure | **Structured Streaming** ou Lakeflow pipeline (`read_kafka`…) | Offsets dans le checkpoint |
| SQL Server / MySQL / PostgreSQL, inserts + updates + **deletes**, continu, peu de code | **Lakeflow Connect** (connecteur managé CDC) | « *minimal custom code* », « *replicate changes* » |
| Flux de changements déjà dans le lakehouse (Debezium, CDF, fichiers CDC) | **AUTO CDC** dans un Lakeflow pipeline | SCD 1 / SCD 2, gestion du désordre via `SEQUENCE BY` |
| Seulement des snapshots complets périodiques | **AUTO CDC FROM SNAPSHOT** | Dérive les changements par comparaison |
| Interroger une base externe **sans copier**, gouverné par UC | **Lakehouse Federation** (query federation) | Lecture seule, pushdown JDBC |
| Tables d'un Hive metastore / Glue / Snowflake à gouverner dans UC sans copier | **Catalog federation** | Lit directement le stockage objet, compute Databricks |
| Donner des données à un partenaire (lecture seule, zéro copie) | **OpenSharing** (ex-Delta Sharing) | D2D ou Databricks-to-Open |
| Analyse conjointe **sans que personne ne voie les données brutes de l'autre** | **Clean Rooms** | Notebooks approuvés, sorties seulement |

> Règle 2026 : Federation = **regarder** sur place. Connect = **copier** en continu. Sharing = **donner** à lire. Clean Room = **calculer ensemble** sans montrer.

### Formats de fichiers et de tables
| Format | Lecture | Points clés |
|---|---|---|
| **Delta** | `spark.readStream.table("t")` | Source streaming native, **append-only** par défaut (voir plus bas) |
| **Parquet** | `cloudFiles.format = parquet` | Types encodés dans le fichier, pas d'inférence coûteuse |
| **JSON** | `cloudFiles.format = json` | Tout en STRING sans `inferColumnTypes`, `_rescued_data`, ou ingestion en **VARIANT** (`singleVariantColumn`) |
| **CSV** | `header`, `delimiter`, schéma ou `schemaHints` | Fournir un schéma pour éviter l'inférence |
| **Binary** | `format("binaryFile")`, `cloudFiles.format = binaryFile`, `read_files(..., format => 'binaryFile')` | **Une ligne par fichier** : `path`, `modificationTime`, `length`, `content` (+ colonnes de partition). Options `pathGlobFilter` (`*.pdf`), `recursiveFileLookup`. Écrire ensuite en Delta |
| **Iceberg** | Table Iceberg managée UC : `spark.read.table(...)` ; table Iceberg **étrangère** (Glue, HMS, Snowflake Horizon) via catalog federation | Pas un format `cloudFiles`. On lit des **tables** Iceberg, pas des fichiers |

#### Delta comme source streaming
- Le stream n'accepte que des **appends** : un `UPDATE`, `DELETE`, `MERGE` ou `OVERWRITE` sur la source le fait **échouer**.
- `skipChangeCommits = true` : ignore les commits qui modifient des lignes existantes, ne traite que les appends. Les changements ignorés doivent être propagés autrement.
- `ignoreChanges` est **déprécié** (remplacé par `skipChangeCommits`). `ignoreDeletes` ne gère que les suppressions de partitions entières.
- Besoin de propager **toutes** les modifications (insert, update, delete) → **Change Data Feed** : `option("readChangeFeed", "true")` sur une table avec `delta.enableChangeDataFeed = true`, puis AUTO CDC ou `MERGE` en aval.
- Point de départ : `startingVersion` **ou** `startingTimestamp` (pas les deux). Débit : `maxFilesPerTrigger` (défaut **1 000**), `maxBytesPerTrigger` (non défini par défaut).
- `withEventTimeOrder` : évite de perdre des lignes à cause du watermark pendant le snapshot initial.

### Auto Loader au niveau Pro : détection, débit, nettoyage
**Modes de détection des fichiers**
| Mode | Activation | À retenir |
|---|---|---|
| **Directory listing** | **Défaut** | Liste le répertoire à chaque micro-batch ; ne demande que l'accès aux données ; démarre vite. Volume UC : DBR 13.3 LTS+ |
| **File notification avec file events** (recommandé « pour la plupart des workloads ») | `cloudFiles.useManagedFileEvents = true` (défaut `false`, **DBR 14.3 LTS+**) ; automatique quand c'est possible dès **DBR 18.1** | Exige une **external location UC avec file events activés** (owner ou `MANAGE` pour l'activer). Une seule file d'événements par emplacement, partagée par tous les consommateurs, aucune permission cloud supplémentaire. Cache des événements = fichiers modifiés sur les **7 derniers jours** : lancer le stream au moins tous les 7 jours, sinon retour à un listing complet. Non supporté sur Azure Blob Storage |
| File notification « classique » | `cloudFiles.useNotifications = true` (+ options cloud) | Une souscription + une queue **par stream** créées dans le compte cloud. Ne pas combiner avec `useManagedFileEvents` |
- On peut **changer de mode entre deux redémarrages** en gardant le **même checkpoint** : l'exactly-once est conservé. L'ordre de découverte des fichiers n'est garanti dans aucun mode.
- Avec file events, `cloudFiles.backfillInterval` est inutile (à ne pas utiliser). En cas d'erreur `CF_MANAGED_FILE_EVENTS_INVALID_CONTINUATION_TOKEN` : `cloudFiles.listOnStart = true` le temps d'un run.

**Options de production**
| Option | Défaut | Effet |
|---|---|---|
| `cloudFiles.includeExistingFiles` | `true` | Traite les fichiers déjà présents au **premier** démarrage. Sans effet après le premier run (stocké dans le checkpoint) |
| `cloudFiles.maxFilesPerTrigger` | **1 000** | Plafond de fichiers par micro-batch |
| `cloudFiles.maxBytesPerTrigger` | Aucun | Plafond **souple** d'octets par micro-batch (avec les deux, le premier atteint s'applique) |
| `cloudFiles.cleanSource` | `OFF` | `DELETE` ou `MOVE` (+ `cloudFiles.cleanSource.moveDestination`) les fichiers traités, après `cloudFiles.cleanSource.retentionDuration` (**30 jours** par défaut) |
| `cloudFiles.allowOverwrites` | `false` | Un fichier réécrit sous le même nom n'est **pas** retraité par défaut |
| `cloudFiles.backfillInterval` | Aucun | Listing asynchrone périodique pour rattraper des notifications perdues (mode classique) |
| `modifiedAfter` / `modifiedBefore`, `pathGlobFilter` | Aucun | Filtrer par date de modification / par motif de nom |
- Combiné à un **file arrival trigger** de job + `trigger(availableNow=True)` : pas de cluster allumé en permanence, exactly-once (détails des triggers : [fiche 01](01-code-python-sql.md)).

### Bus de messages
```python
kafka = (spark.readStream.format("kafka")
  .option("kafka.bootstrap.servers", "myns.servicebus.windows.net:9093")  # obligatoire, host:port séparés par des virgules
  .option("subscribe", "orders")                 # ou subscribePattern (regex) ou assign (JSON partitions)
  .option("startingOffsets", "earliest")         # défaut streaming = latest !
  .option("maxOffsetsPerTrigger", 100000)        # limite le volume par micro-batch
  .option("databricks.serviceCredential", "eh_cred")  # DBR 16.1+, credential UC (Event Hubs, MSK IAM)
  .load()
  .select(col("key").cast("string"),
          parse_json(col("value").cast("string")).alias("payload"),   # ou from_json / from_avro
          "topic", "partition", "offset", "timestamp"))
```
| Source | Format | Options clés (vérifiées) | Authentification |
|---|---|---|---|
| **Kafka** / Event Hubs (endpoint Kafka, port **9093**) / MSK / Confluent | `kafka` | `kafka.bootstrap.servers` ; **un** parmi `subscribe` / `subscribePattern` / `assign` ; `startingOffsets` (**latest** en streaming, **earliest** en batch) ; `maxOffsetsPerTrigger` ; `failOnDataLoss` (défaut `true`) ; `includeHeaders` (défaut `false`) | `databricks.serviceCredential` (UC, **DBR 16.1+**, recommandé en standard/serverless), SASL/PLAIN, SCRAM, SSL, OAUTHBEARER Entra ID |
| **Kinesis** | `kinesis` | `streamName` **ou** `streamARN` (DBR 16.1+) ; `region` ; `initialPosition` (défaut **latest** ; `trim_horizon` = `earliest`, `at_timestamp`) ; `consumerMode` = `polling` (défaut) ou `efo` | `serviceCredential` (DBR 16.1+), instance profile, `roleArn`, `awsAccessKey` + `awsSecretKey` |
| **Pub/Sub** | `pubsub` | `subscriptionId`, `topicId`, `projectId` (requis) ; la souscription est **créée** si absente (rôle editor) ; `deleteSubscriptionOnStreamStop` | `serviceCredential` (DBR 16.1+) ou `clientEmail`, `clientId`, `privateKey`, `privateKeyId` (en secrets) |

- **Toutes les configs du client Kafka passent avec le préfixe `kafka.`** (`kafka.security.protocol`, `kafka.sasl.mechanism`, `kafka.group.id`…). Les options du connecteur Spark (`subscribe`, `startingOffsets`…) n'ont pas de préfixe.
- Colonnes Kafka : `key` et `value` en **binary**, `topic`, `partition`, `offset`, `timestamp`, `timestampType`. Kinesis : champ `data` binaire. Pub/Sub : `payload` binaire, `messageId`, `attributes`, `publishTimestampInMillis`.
- Avec un service credential, **ne pas** définir `kafka.sasl.mechanism`, `kafka.sasl.jaas.config`, `kafka.security.protocol`.
- Classes dans `kafka.sasl.jaas.config` : utiliser le préfixe **`kafkashaded.`**, sinon erreur `RESTRICTED_STREAMING_OPTION_PERMISSION_ENFORCED`.
- Pub/Sub : traitement exactly-once côté abonné, mais Pub/Sub **peut publier des doublons et du désordre** → dédupliquer (`dropDuplicatesWithinWatermark`, AUTO CDC).
- SQL : `read_kafka(bootstrapServers => ..., subscribe => ...)`, `read_kinesis`, `read_pubsub`. En streaming seulement dans une **streaming table** ou un pipeline (`STREAM read_kafka(...)`).
- Serverless : `trigger(availableNow=True)` uniquement (Kafka, Kinesis 13.1+ et Pub/Sub le supportent).
- Écrire vers Kafka : colonne `value` obligatoire (STRING/BINARY), écritures idempotentes par défaut en DBR 13.3+.

### CDC incrémental avec Lakeflow Pipelines (cible Delta ou Iceberg)
```sql
CREATE OR REFRESH STREAMING TABLE customers_scd2;            -- cible Delta (défaut)

CREATE FLOW customers_cdc AS AUTO CDC INTO customers_scd2
FROM STREAM(customers_changes)
KEYS (customer_id)
APPLY AS DELETE WHEN op = 'd'
SEQUENCE BY event_ts                     -- STRUCT(col1, col2) pour départager
COLUMNS * EXCEPT (op, event_ts)
STORED AS SCD TYPE 2
TRACK HISTORY ON * EXCEPT (last_login);   -- SCD2 : n'historise pas ce champ
```
- Python : `dp.create_streaming_table("customers_scd2")` puis `dp.create_auto_cdc_flow(target=..., source=..., keys=[...], sequence_by=..., apply_as_deletes=expr("op = 'd'"), stored_as_scd_type=2)`.
- **AUTO CDC FROM SNAPSHOT** : SQL **et** Python (`create_auto_cdc_from_snapshot_flow`). 3e mode de stockage récent : `STORED AS BITEMPORAL` (AUTO CDC seulement).
- Prérequis : pipeline **serverless** ou édition **Pro / Advanced**. `APPLY CHANGES` marche encore mais n'est plus recommandé. Détails SCD : [fiche 01](01-code-python-sql.md).
- Sources typiques : topic Kafka Debezium, CDF d'une table Delta, fichiers CDC déposés par un outil tiers, tables de Lakeflow Connect.

#### Et la cible **Iceberg** ? (point à bien comprendre)
| Option | Syntaxe | AUTO CDC ? | Statut (déc. 2026) |
|---|---|---|---|
| **Streaming table Iceberg managée** | `CREATE OR REFRESH STREAMING TABLE t USING ICEBERG CLUSTER BY (...)` / Python `format="iceberg"` | **Non** : « *Managed Iceberg tables in pipelines don't support AUTO CDC, REPLACE WHERE, or REPLACE USING flows* » | **Beta** |
| **MV Iceberg managée** | `CREATE MATERIALIZED VIEW mv USING ICEBERG` | N/A (MV recalculée incrémentalement) | **Public Preview**, lecture seule pour les clients externes |
| **Streaming table Delta + Iceberg reads** | `TBLPROPERTIES ('delta.columnMapping.mode'='name', 'delta.enableRowTracking'='true', 'delta.enableIcebergCompatV3'='true', 'delta.universalFormat.enabledFormats'='iceberg', 'pipelines.externalMetadata.enabled'='true')` | Cible Delta classique, exposée en Iceberg v3 (combinaison AUTO CDC + IcebergCompatV3 non citée explicitement par la doc, à vérifier) | DBR **17.3+**, clients Iceberg **v3** via l'API Iceberg REST, **lecture seule** |

- Limites des tables Iceberg de pipeline : **pas de colonnes de partition** (Liquid Clustering), pas de CDF « legacy » (CDF automatique en **Iceberg v3** seulement). Nouvelles tables en **v3 par défaut** (v2 si `delta.enableRowTracking = false`). Le format est **figé à la création**.
- Iceberg reads classiques (`IcebergCompatV2`) : **impossibles** sur streaming tables et MV, et incompatibles avec les deletion vectors. Pour un objet de pipeline, il faut **`IcebergCompatV3`**.
- **Comment répondre à l'examen** :
  1. « CDC + historique SCD » → **AUTO CDC** dans une streaming table (Delta par défaut).
  2. « Consommateurs Iceberg externes (Trino, Snowflake, Spark OSS) » → exposer via le **catalogue Iceberg REST d'Unity Catalog** : table Iceberg managée (append, MV) ou Delta avec Iceberg reads.
  3. Une option « AUTO CDC dans une table `USING ICEBERG` » ou « `PARTITIONED BY` sur une table Iceberg de pipeline » est **fausse** selon la doc actuelle.
- L'objectif « *Delta or Iceberg as target* » vise surtout à savoir que **le format est un paramètre de la table** (`USING ICEBERG` / `format="iceberg"`), et à connaître ses limites.

### Iceberg dans Unity Catalog : lecture et exposition
| Type | Qui gère les métadonnées | Lecture/écriture Databricks | Clients externes |
|---|---|---|---|
| **Table Iceberg managée** (UC) | Unity Catalog. Maintenance auto (compaction, expiration des snapshots) | Lecture + écriture (DBR 16.4 LTS+, serverless pour la maintenance) | **Lecture + écriture** via l'API **Iceberg REST Catalog** d'UC, avec credential vending |
| **Table Iceberg étrangère** | Glue, Hive metastore, Snowflake Horizon… (catalog federation) | **Lecture seule** | Leur propre catalogue |
| **Delta + Iceberg reads (UniForm)** | Delta (métadonnées Iceberg générées en asynchrone) | Lecture + écriture en Delta | **Lecture seule** |

- Lecteur externe : privilège **`EXTERNAL USE SCHEMA`** sur le schéma + `SELECT` sur la table. Client Iceberg recommandé : 1.9.2+.
- Uniquement Parquet. Pas de position/equality deletes en Iceberg v2. Iceberg v3 = deletion vectors, `VARIANT`, row lineage.
- Métadonnées Iceberg en retard → `REPAIR TABLE … SYNC METADATA` (aussi écrit `MSCK REPAIR TABLE … SYNC METADATA`).

### Lakeflow Connect : bases relationnelles en CDC
**Architectures** (briques : [fiche Associate](../../01-databricks-de-associate/topics/02-ingestion-loading.md#lakeflow-connect--connecteurs-managés))

| | **Gateway-based** | **Integrated CDC** |
|---|---|---|
| Composants | Connexion UC + **ingestion gateway** (continue) + **staging volume** UC + **ingestion pipeline** | Connexion UC + **un seul pipeline** qui extrait à chaque update |
| Compute | Gateway sur **compute classique** dans ton VNet, **payée même si le pipeline est inactif**. Pipeline sur **serverless** | Pas de gateway continue |
| Intérêt | Capte les changements **avant que les logs source soient tronqués**, planning libre du pipeline | Plus simple et moins cher quand une capture continue n'est pas nécessaire |
| Disponibilité | SQL Server ; PostgreSQL (Public Preview) ; MySQL : « *Public Preview and isn't available to new customers* » | **SQL Server**, **MySQL** (chemin documenté pour les nouveaux clients) |

- Staging purgé automatiquement après **30 jours**. Destination : **streaming tables** (Delta). Max **250 tables** par pipeline.
- SCD type 1 par défaut, **SCD type 2** supporté (`__START_AT`, `__END_AT`).
- Évolution de schéma : ajout/suppression de colonnes OK. **Changement de type non supporté**, renommage = full refresh (SQL Server, PostgreSQL) ou « nouvelle colonne + colonne supprimée » (MySQL).
- Auth : **basic (user/password)** pour MySQL et PostgreSQL ; SQL Server accepte aussi **OAuth U2M / M2M**.
- Réseau : tout chemin qui permet à la gateway de joindre la base (VPN, ExpressRoute, peering, endpoint public), y compris **cross-cloud**. Pas en Free Edition.

**Prérequis côté source (vérifiés)**
| Source | Mécanisme | À configurer |
|---|---|---|
| **SQL Server** | **Change Tracking** (CT) ou **Change Data Capture** (CDC) | CT exige une **clé primaire** et est **recommandé** pour toute table avec PK. CDC fonctionne sans PK mais pèse plus sur la source. Si les deux sont actifs → CT est utilisé. CT : SQL Server **2012+**. CDC : 2012 SP1 CU3+ (et Enterprise avant 2016). Préparer avec le **script d'objets utilitaires** fourni, utilisateur dédié |
| **MySQL** | **Binlog** | Binlog activé, `binlog_format = ROW`, `binlog_row_image = FULL`, `binlog_row_value_options` vide (pas `PARTIAL_JSON`). Utilisateur avec privilèges de réplication (détail des GRANT : à vérifier). RDS, Aurora (primaire seulement), Aurora Serverless, Azure Flexible, EC2, Cloud SQL, **5.7.44+**. Pas de proxy (RDS Proxy non supporté) |
| **PostgreSQL** (Public Preview) | **Réplication logique** (plugin `pgoutput` uniquement) | `wal_level = logical` (+ redémarrage). Azure : paramètre serveur ; RDS/Aurora : `rds.logical_replication = 1` ; Cloud SQL : `cloudsql.logical_decoding`. User `ALTER USER … WITH REPLICATION` (+ `rds_replication` sur AWS). **1 publication + 1 slot par base** (publication avant le slot). `REPLICA IDENTITY FULL` pour les tables sans PK ou avec colonnes TOAST. `max_replication_slots`, `max_wal_senders` suffisants. Ne pas laisser `max_slot_wal_keep_size = -1` (WAL illimité). PostgreSQL **13+** |

- Alternatives à éliminer : JDBC nocturne en full reload (pas de deletes, pas continu), export CSV + Auto Loader (perd les deletes, latence), OpenSharing (ne lit pas une base OLTP), Federation (ne réplique pas).
- Base sans CDC activable → **connecteur query-based** (colonne curseur, via une connexion Federation). Ne capte pas les deletes intermédiaires.

### OpenSharing (ex-Delta Sharing, renommé en juin 2026)
| | **Databricks-to-Databricks (D2D)** | **Databricks-to-Open (D2O)** |
|---|---|---|
| Destinataire | Workspace **UC**, n'importe quel compte, cloud ou région | N'importe quelle plateforme : pandas, Spark OSS, Power BI, Tableau, clients Iceberg (via Iceberg REST)… |
| Auth | **Sharing identifier** du metastore destinataire, **sans token** | **Bearer token** long (fichier de credentials, lien d'activation téléchargeable **une seule fois**, **1 an max**, rotation avec 2 tokens max) **ou OIDC federation** (JWT de l'IdP du destinataire échangé contre un token OAuth Databricks court) |
| Contenu partageable | Tables (Delta, Iceberg managée), vues, MV, streaming tables **+ volumes, notebooks, modèles, metric views** | Tables, vues, MV, streaming tables |
| Côté destinataire | `CREATE CATALOG … USING SHARE provider.share` (privilège `CREATE CATALOG`), gouverné par UC | Client open source `delta-sharing` ou connecteur BI |

```sql
CREATE SHARE sales_share;                                       -- CREATE SHARE sur le metastore
ALTER SHARE sales_share ADD TABLE main.gold.sales WITH HISTORY;  -- historique : time travel + streaming côté destinataire
CREATE RECIPIENT partner_db USING ID 'aws:eu-west-1:<metastore-uuid>';  -- D2D
CREATE RECIPIENT partner_open;                                   -- D2O : type TOKEN
DESCRIBE RECIPIENT partner_open;                                 -- activation_link
GRANT SELECT ON SHARE sales_share TO RECIPIENT partner_db;       -- SELECT = seul privilège possible
REVOKE SELECT ON SHARE sales_share FROM RECIPIENT partner_db;
```
- Créer un recipient : metastore admin ou `CREATE RECIPIENT`. Accorder : metastore admin, ou (`USE SHARE` + `SET SHARE PERMISSION` ou owner du share) **et** (`USE RECIPIENT` ou owner du recipient).
- Partage **zero-copy**, **lecture seule**, révocable. Même région : **pas d'egress** ; cross-region/cloud : egress facturé.
- Option D2O : **listes d'IP** sur le recipient. ⚠️ Les tokens émis avant le 25/02/2026 sans expiration (ou au-delà du 25/02/2027) expirent automatiquement le **25/02/2027**.
- Invitation par email (Beta) : pas compatible avec OIDC federation.

### Clean Rooms
- Environnement **central géré par Databricks** (serverless isolé, cloud/région au choix). **Aucun** collaborateur n'y est admin.
- Prérequis : **chaque** collaborateur a un workspace Databricks avec **UC + serverless + OpenSharing** activés. Une organisation sans Databricks **ne peut pas** rejoindre.
- **10 collaborateurs max** (créateur inclus). Cross-cloud et cross-region possibles. Limite : **100 clean rooms par metastore** (quota fixe).
- Assets : tables (**Delta ou Iceberg managée** ; pas d'external tables Parquet/CSV/JSON), vues, volumes, notebooks. Partagés vers la clean room via OpenSharing.
- Confidentialité : les autres voient **noms et types de colonnes**, jamais les données.
- **Notebooks** : chaque notebook doit être **approuvé par tous les collaborateurs sauf celui qui l'a déposé** avant exécution (modèle « no trust »), y compris le tien. Seule la dernière version tourne. Seul le **runner désigné** par l'uploader peut le lancer ; l'auto-approbation est le défaut quand on est le runner désigné du notebook d'un autre.
- **Output tables** : tables **lecture seule** produites par un notebook, lisibles par le collaborateur dans son workspace, conservées **30 jours**.
- Privilèges : `CREATE CLEAN ROOM` (ou metastore admin) pour créer, **uniquement depuis Catalog Explorer**. `MODIFY CLEAN ROOM` pour ajouter des assets, `EXECUTE CLEAN ROOM TASK` pour lancer un notebook. Invitation par le **clean room sharing identifier** (global metastore ID + workspace ID + email du contact).
- Audit : `system.access.clean_room_events` et logs d'audit (service `clean-room`).

### Lakehouse Federation
| | **Query federation** | **Catalog federation** |
|---|---|---|
| Principe | Requête envoyée à la base externe en **JDBC**, avec **pushdown** | Lit les tables **directement dans le stockage objet** |
| Compute | Databricks + compute de la source | **Databricks seulement** → moins cher, plus rapide |
| Sources | MySQL, PostgreSQL, SQL Server, Azure Synapse, Oracle, Teradata, Redshift, Snowflake, BigQuery, Salesforce Data 360, Databricks | Hive metastore (legacy ou externe), AWS Glue, Snowflake, Salesforce Data 360, Palantir Foundry, Workday Data Connect |
| Objets | Connexion (host, port, credentials) + foreign catalog | Connexion au catalogue externe + foreign catalog + storage credential / external location (chemins autorisés) |
| Écriture | **Lecture seule** | Lecture seule (sauf Hive metastore interne) |
| Cas d'usage | Ad hoc, BI, POC, accès live | Migration progressive vers UC, hybride long terme |

```sql
CREATE CONNECTION pg_conn TYPE postgresql                 -- metastore admin ou CREATE CONNECTION
OPTIONS (host 'pg.example.com', port '5432',
         user secret('fed', 'pg_user'), password secret('fed', 'pg_pwd'));

CREATE FOREIGN CATALOG pg_sales USING CONNECTION pg_conn  -- CREATE CATALOG (metastore) + owner ou CREATE FOREIGN CATALOG (connexion)
OPTIONS (database 'sales');

GRANT USE CATALOG, USE SCHEMA, SELECT ON CATALOG pg_sales TO `analysts`;
```
- Catalog federation : métadonnées rafraîchies à la requête, mais Databricks recommande des `REFRESH FOREIGN …` planifiés (Lakeflow Jobs).
- **Identifiants au niveau de la connexion** (idéalement via `secret()`). Les utilisateurs n'en ont jamais connaissance : ils reçoivent des **grants UC** sur le foreign catalog (lineage et audit inclus). Connexion toujours chiffrée SSL.
- `USE CONNECTION` sert à **réutiliser** une connexion (pipelines Lakeflow Connect, query-based). Pour interroger un foreign catalog, les grants catalog/schéma/table suffisent.
- Compute : DBR **13.3 LTS+** en accès *Standard* ou *Dedicated*, ou SQL warehouse **Pro / Serverless** (2023.40+). Accès réseau à la source requis.
- Pushdown (PostgreSQL) : filtres, projections, `LIMIT`, agrégats, opérateurs booléens… Fonctions date/math/string poussées **dans les filtres seulement**.
- Doc : « *Databricks recommends Lakeflow Connect if performance on higher data volumes and lower latency are priorities* ». Besoin d'écrire ou source non supportée → Spark data source / JDBC.

## Mind map
```mermaid
mindmap
  root((Ingestion Pro))
    Formats
      Delta skipChangeCommits
      CDF readChangeFeed
      binaryFile une ligne
      Iceberg REST catalog
    Message buses
      Kafka value binaire
      databricks serviceCredential
      Kinesis initialPosition latest
      PubSub doublons possibles
    CDC pipelines
      AUTO CDC Delta
      FROM SNAPSHOT
      Iceberg sans AUTO CDC
      Iceberg reads V3
    Lakeflow Connect
      SQL Server CT ou CDC
      MySQL binlog ROW FULL
      PostgreSQL wal logical
      Gateway classique continue
      Integrated CDC
    OpenSharing
      D2D sharing identifier
      D2O token ou OIDC
      GRANT SELECT ON SHARE
    Clean Rooms
      Notebooks approuves
      Output tables 30 jours
      Dix collaborateurs
    Federation
      Query federation JDBC
      Catalog federation stockage
      Connexion porte secrets
      CREATE FOREIGN CATALOG
```

## Cheat codes
- **« Regarder, Copier, Donner, Calculer ensemble »** = Federation, Connect, Sharing, Clean Rooms.
- **« Base + CDC + peu de code = Lakeflow Connect »**. Jamais JDBC nocturne, export CSV ou OpenSharing.
- **« Kafka value = bytes, Kafka démarre à latest »** : `cast("string")` puis `from_json`/`parse_json`, et `startingOffsets = earliest` pour l'historique.
- **« kafka. pour le client, rien pour Spark »** : `kafka.bootstrap.servers` mais `subscribe`, `startingOffsets`.
- **« Service credential = pas de SASL »** : `databricks.serviceCredential` (Kafka) / `serviceCredential` (Kinesis, Pub/Sub), DBR 16.1+.
- **« Delta stream = append only »** : update en amont → `skipChangeCommits` (ignorer) ou **CDF** (propager).
- **« Iceberg de pipeline : ni AUTO CDC, ni partition »** → Liquid Clustering, et CDC dans une table Delta.
- **« V2 sur table, V3 sur pipeline »** : Iceberg reads `IcebergCompatV2` impossible sur ST/MV, il faut `IcebergCompatV3`.
- **« CT = PK, CDC = sans PK »** (SQL Server). **« ROW + FULL »** (MySQL binlog). **« logical + pgoutput + slot »** (PostgreSQL).
- **« La gateway ne dort jamais »** : compute classique continu, payé même pipeline à l'arrêt.
- **« D2D = identifiant, D2O = token ou OIDC »**. **« Notebooks et volumes = D2D only »**.
- **« Sur un share, on ne donne que SELECT »**.
- **« Clean Room : tout le monde sur Databricks, tout le monde approuve, 10 max, 30 jours de sortie »**.
- **« Le secret dans la connexion, le droit dans UC »** (Federation).
- **« Query = JDBC pushdown, Catalog = stockage direct »**.
- **« Listing par défaut, file events recommandé »** : `cloudFiles.useManagedFileEvents = true` (DBR 14.3+), external location avec file events, stream lancé au moins tous les 7 jours.
- **« Auto Loader : 1 000 fichiers par batch, existants inclus, rien n'est nettoyé »** : `maxFilesPerTrigger`, `includeExistingFiles = true`, `cleanSource = OFF`.

## Pièges d'examen
- **Export CSV + Auto Loader** ou **JDBC full reload** pour répliquer une base OLTP : perd les deletes, latence. Réponse : Lakeflow Connect.
- **OpenSharing pour lire une base PostgreSQL** : OpenSharing partage des objets UC, il ne se connecte pas à une base opérationnelle.
- **Federation pour de gros volumes à faible latence** : la doc recommande Lakeflow Connect. Federation ne sait pas **écrire** non plus.
- **Donner le mot de passe aux analystes** : les identifiants restent dans la connexion, les analystes reçoivent `USE CATALOG` / `USE SCHEMA` / `SELECT`.
- **Accorder `CREATE CONNECTION` pour interroger** un foreign catalog : excès de privilèges.
- **Clean Room alors qu'un simple accès en lecture suffit** : OpenSharing suffit si aucune contrainte de confidentialité.
- **Clean Room avec un partenaire sans Databricks** : impossible. Pour lui donner des données → D2O.
- **Partager un volume ou un notebook en D2O** : seulement en D2D.
- **Croire qu'un notebook de clean room s'exécute dès l'upload** : il doit être approuvé par les autres collaborateurs.
- **Stream Kafka qui ne renvoie rien** au premier lancement : `startingOffsets` vaut `latest` par défaut en streaming.
- **Configurer `kafka.sasl.*` en plus d'un service credential**, ou utiliser des classes non shaded (`org.apache.kafka…` au lieu de `kafkashaded.…`).
- **Oublier de dédupliquer Pub/Sub** : doublons et désordre possibles.
- **Lire un Delta mis à jour en streaming sans option** : échec. `ignoreChanges` est déprécié → `skipChangeCommits` ou CDF.
- **AUTO CDC vers une streaming table `USING ICEBERG`**, ou `PARTITIONED BY` sur une table Iceberg de pipeline : non supporté.
- **Activer Iceberg reads (`IcebergCompatV2`) sur une MV ou streaming table** : refusé, utiliser `IcebergCompatV3` / `pipelines.externalMetadata.enabled`.
- **Penser qu'un client Iceberg externe peut écrire dans une table de pipeline exposée par Iceberg reads (Delta + `IcebergCompatV3`) ou dans une MV Iceberg** : lecture seule (une streaming table **Iceberg managée** de pipeline, elle, accepte lectures et écritures externes via Iceberg REST).
- **SQL Server sans PK avec Change Tracking** : CT exige une PK, il faut activer CDC sur ces tables.
- **MySQL avec `binlog_format = STATEMENT` ou `MIXED`** ou derrière RDS Proxy : non supporté.
- **PostgreSQL sans `REPLICA IDENTITY FULL`** sur une table sans PK, ou `max_slot_wal_keep_size = -1` : risque de disque saturé par le WAL si la gateway s'arrête.
- **Lakeflow Connect database en Free Edition** : la gateway demande du compute classique.
- **`COPY INTO` ou listing manuel** pour des millions de fichiers en continu : Auto Loader.
- **Auto Loader lent sur un bucket énorme en directory listing** : passer en **file events** (`useManagedFileEvents`), sans changer de checkpoint.
- **Changer `includeExistingFiles` après le premier démarrage** pour rattraper l'historique : sans effet (lu une seule fois) ; il faut un nouveau checkpoint ou un backfill séparé.
- **Fichier corrigé réécrit sous le même nom** et attendu en réingestion : ignoré par défaut (`allowOverwrites = false`).

## Lab guidé
**Durée** : 75–90 min. **Environnement** : étapes 1 à 5 en **Databricks Free Edition** (serverless, catalog `workspace`). Les étapes 6 à 9 demandent un workspace **Azure Databricks Premium** et des ressources payantes. Chaque fois, une alternative Free Edition est donnée.

> Rappel serverless : toujours `trigger(availableNow=True)`.

**1. Préparer le terrain** (SQL)
```sql
CREATE SCHEMA IF NOT EXISTS workspace.lab_ing2;
CREATE VOLUME IF NOT EXISTS workspace.lab_ing2.raw;
```

**2. Binary + glob filter** (Python)
```python
base = "/Volumes/workspace/lab_ing2/raw"
meta = f"{base}/_meta"
dbutils.fs.put(f"{base}/docs/contrat.txt", "Contrat signé", True)
dbutils.fs.put(f"{base}/docs/2026/annexe.txt", "Annexe", True)
dbutils.fs.put(f"{base}/docs/notes.csv", "a,b\n1,2", True)

df = (spark.read.format("binaryFile")
        .option("pathGlobFilter", "*.txt")
        .option("recursiveFileLookup", "true")
        .load(f"{base}/docs"))
display(df.select("path", "length", "modificationTime"))
```
- 👀 2 lignes (les `.txt`, sous-dossier compris), colonne `content` en binaire. Sans `recursiveFileLookup`, `annexe.txt` (dans `2026/`) n'est pas lu.
- Variante SQL : `SELECT path, length FROM read_files('/Volumes/workspace/lab_ing2/raw/docs', format => 'binaryFile');`

**3. Kafka simulé : décoder `value`** (Free Edition, pas de broker)
```python
from pyspark.sql.functions import col, parse_json
fake = (spark.createDataFrame([("k1", '{"order_id":1,"amount":10.5}'),
                               ("k2", '{"order_id":2,"amount":7,"coupon":"XMAS"}')], "k string, v string")
          .select(col("k").cast("binary").alias("key"), col("v").cast("binary").alias("value")))
fake.printSchema()                                   # 👀 key/value: binary, comme un vrai topic
parsed = fake.select(col("key").cast("string").alias("key"),
                     parse_json(col("value").cast("string")).alias("payload"))
display(parsed.selectExpr("key", "payload:order_id::int AS order_id", "payload:coupon::string AS coupon"))
```
- 👀 `coupon` est NULL pour k1, sans erreur : VARIANT absorbe les formes variables.
- **Payant (Event Hubs Standard+)** : remplace `fake` par le `readStream.format("kafka")` de la fiche, avec `kafka.bootstrap.servers = <ns>.servicebus.windows.net:9093` et un **service credential UC** sur un access connector qui a le rôle *Azure Event Hubs Data Receiver*. Lance une fois sans `startingOffsets` → 👀 0 ligne sur un topic déjà rempli, puis avec `earliest`.

**4. Delta comme source : updates, `skipChangeCommits`, CDF** (Python)
```python
spark.sql("""CREATE OR REPLACE TABLE workspace.lab_ing2.customers (id INT, name STRING, city STRING)
             TBLPROPERTIES (delta.enableChangeDataFeed = true)""")
spark.sql("INSERT INTO workspace.lab_ing2.customers VALUES (1,'acme','Lyon'), (2,'globex','Paris')")

def copy_stream(opts, ck):
    (spark.readStream.options(**opts).table("workspace.lab_ing2.customers")
       .writeStream.option("checkpointLocation", f"{meta}/{ck}")
       .trigger(availableNow=True).toTable("workspace.lab_ing2.customers_copy").awaitTermination())

copy_stream({}, "ck_copy")                                   # OK : 2 lignes
spark.sql("UPDATE workspace.lab_ing2.customers SET city = 'Nice' WHERE id = 1")
copy_stream({}, "ck_copy")                                   # 👀 échec : changement détecté dans la source
copy_stream({"skipChangeCommits": "true"}, "ck_copy")         # 👀 passe, mais la copie garde 'Lyon'
```
```python
display(spark.read.option("readChangeFeed", "true").option("startingVersion", 1)
          .table("workspace.lab_ing2.customers"))
```
- 👀 `_change_type` = `insert`, `update_preimage`, `update_postimage`, avec `_commit_version`. C'est ce flux qu'on donnerait à AUTO CDC pour propager aussi les updates et deletes.

**5. Pipeline CDC : AUTO CDC SCD2 vers Delta, puis test Iceberg** (Free Edition : *Jobs & Pipelines → ETL pipeline*, catalog `workspace`, schéma `lab_ing2`)

Données CDC (Python, notebook) :
```python
import json
rows = [{"id": 1, "name": "acme",   "city": "Lyon",  "op": "c", "ts": 1},
        {"id": 2, "name": "globex", "city": "Paris", "op": "c", "ts": 1},
        {"id": 1, "name": "acme",   "city": "Nice",  "op": "u", "ts": 3},
        {"id": 1, "name": "acme",   "city": "Lille", "op": "u", "ts": 2},   # arrive en retard
        {"id": 2, "name": "globex", "city": "Paris", "op": "d", "ts": 4}]
dbutils.fs.put(f"{base}/cdc/batch1.json", "\n".join(json.dumps(r) for r in rows), True)
```
Fichier SQL du pipeline :
```sql
CREATE OR REFRESH STREAMING TABLE customers_changes
AS SELECT * FROM STREAM read_files('/Volumes/workspace/lab_ing2/raw/cdc/', format => 'json');

CREATE OR REFRESH STREAMING TABLE customers_scd2;

CREATE FLOW customers_flow AS AUTO CDC INTO customers_scd2
FROM STREAM(customers_changes)
KEYS (id)
APPLY AS DELETE WHEN op = 'd'
SEQUENCE BY ts
COLUMNS * EXCEPT (op, ts, _rescued_data)
STORED AS SCD TYPE 2;
```
- 👀 `SELECT * FROM workspace.lab_ing2.customers_scd2 ORDER BY id, __START_AT` : id 1 a les versions Lyon → Lille → Nice (l'événement en retard est **remis dans l'ordre** par `ts`). id 2 a une version fermée (`__END_AT` renseigné) suite au delete.
- Ajoute au pipeline une table Iceberg en **append** :
```sql
CREATE OR REFRESH STREAMING TABLE customers_changes_ice
USING ICEBERG CLUSTER BY (id)
AS SELECT id, name, city, op, ts FROM STREAM(customers_changes);
```
- 👀 Soit elle se crée (`DESCRIBE EXTENDED` montre le format Iceberg), soit une erreur indique que la fonctionnalité **Beta** n'est pas activée sur le workspace : les deux sont instructifs.
- Remplace `CLUSTER BY (id)` par `PARTITIONED BY (city)` → 👀 refus (pas de colonnes de partition). Change ensuite la cible de `customers_flow` en une streaming table `USING ICEBERG` → 👀 refus attendu (pas d'AUTO CDC sur Iceberg de pipeline).

**6. OpenSharing**
- **Premium (ou Free Edition si OpenSharing y est disponible, à vérifier)** :
```sql
CREATE SHARE lab_share;
ALTER SHARE lab_share ADD TABLE workspace.lab_ing2.customers WITH HISTORY;
CREATE RECIPIENT lab_open COMMENT 'test D2O';
DESCRIBE RECIPIENT lab_open;                       -- 👀 activation_link
GRANT SELECT ON SHARE lab_share TO RECIPIENT lab_open;
SHOW GRANTS TO RECIPIENT lab_open;
```
- Ouvre le lien d'activation, télécharge le fichier de credentials (**une seule fois**), puis sur ton laptop :
```python
# pip install delta-sharing
import delta_sharing
profile = "config.share"                            # fichier téléchargé
print(delta_sharing.SharingClient(profile).list_all_tables())
df = delta_sharing.load_as_pandas(f"{profile}#lab_share.lab_ing2.customers")
```
- **Fallback sans workspace payant** : même code avec le profil public de démo `examples/open-datasets.share` du dépôt GitHub `delta-io/delta-sharing` (si le serveur de démo est toujours en ligne). 👀 Tu joues le rôle du destinataire D2O, sans Databricks.

**7. Lakehouse Federation** (Premium + Azure Database for PostgreSQL Flexible Server, ~15 €/mois en Burstable B1ms)
```sql
CREATE CONNECTION lab_pg TYPE postgresql
OPTIONS (host '<srv>.postgres.database.azure.com', port '5432',
         user secret('lab', 'pg_user'), password secret('lab', 'pg_pwd'));
CREATE FOREIGN CATALOG lab_pg_cat USING CONNECTION lab_pg OPTIONS (database 'postgres');
GRANT USE CATALOG, USE SCHEMA, SELECT ON CATALOG lab_pg_cat TO `account users`;
EXPLAIN FORMATTED SELECT count(*) FROM lab_pg_cat.public.orders WHERE amount > 100;
```
- 👀 Le plan montre la requête envoyée à PostgreSQL avec le filtre et l'agrégat poussés à la source.
- Essaie `INSERT INTO lab_pg_cat.public.orders ...` → 👀 refus (lecture seule).
- Fallback Free Edition : lire la page Federation et écrire de mémoire la chaîne connexion → foreign catalog → grants.

**8. Lakeflow Connect PostgreSQL** (Premium, **Public Preview** à demander à l'account team ; gateway = compute classique facturé en continu)
```sql
-- Côté PostgreSQL (admin). Azure : paramètre serveur wal_level = logical, puis redémarrage
SHOW wal_level;
CREATE USER databricks_replication WITH PASSWORD '<pwd>';
ALTER USER databricks_replication WITH REPLICATION;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO databricks_replication;
CREATE PUBLICATION databricks_pub FOR TABLE public.orders, public.events;
ALTER TABLE public.events REPLICA IDENTITY FULL;     -- table sans PK
-- en tant que databricks_replication :
SELECT pg_create_logical_replication_slot('databricks_slot', 'pgoutput');
```
- Puis *Data Ingestion → PostgreSQL* : connexion UC, gateway, pipeline, destination, planning. Fais un `UPDATE` et un `DELETE` dans PostgreSQL → 👀 propagés à la streaming table au run suivant.
- **Arrête la gateway en fin de lab** (et surveille `pg_replication_slots` : un slot orphelin fait grossir le WAL).

**9. Clean Rooms** (Premium, **2 metastores différents**, donc 2 régions ou 2 comptes) : *Catalog Explorer → Clean Rooms → Create*. Ajoute une table, invite le 2e metastore via son sharing identifier, dépose un notebook d'intersection, fais-le approuver par l'autre partie, exécute-le, puis lis l'output table depuis l'autre workspace. Souvent hors de portée : fais au minimum le tour de la doc et de l'UI.

**Nettoyage** : `DROP SHARE IF EXISTS lab_share; DROP RECIPIENT IF EXISTS lab_open; DROP SCHEMA workspace.lab_ing2 CASCADE;` + suppression du pipeline, de la gateway et du serveur PostgreSQL.

## Questions d'entraînement

**Q1.** *(Objectif : formats et message buses)* A serverless job ingests events from Azure Event Hubs through its Kafka endpoint. The security team forbids storing connection strings or client secrets in code or secret scopes, and wants access governed in Unity Catalog. Which configuration should the data engineer use?

- A. Set `kafka.sasl.mechanism = PLAIN` and pass the Event Hubs connection string in `kafka.sasl.jaas.config`
- B. Create a Unity Catalog service credential and set the `databricks.serviceCredential` source option, without any `kafka.sasl.*` options
- C. Mount the Event Hubs namespace as a DBFS path and read it with Auto Loader
- D. Use Lakehouse Federation to create a foreign catalog on the Event Hubs namespace

<details><summary>Réponse</summary>

**B.** Depuis DBR 16.1, le connecteur Kafka accepte un **service credential UC** (`databricks.serviceCredential`), recommandé en mode standard et en serverless. Il ne faut alors définir aucune option `kafka.sasl.*` ni `kafka.security.protocol`.
- A : la chaîne de connexion est un secret dans le code, ce qui est explicitement interdit.
- C : Event Hubs n'est pas un stockage de fichiers, et les montages DBFS sont une pratique héritée hors UC.
- D : Federation interroge des bases relationnelles ou des catalogues, pas un bus de messages.
</details>

**Q2.** *(Objectif : formats, Delta source)* A silver table is built by streaming from a bronze Delta table. Bronze now receives GDPR `DELETE` and correction `UPDATE` statements, and the stream fails. Silver must reflect these deletes and updates. What should the engineer do?

- A. Set `skipChangeCommits = true` on the stream
- B. Set `ignoreChanges = true` on the stream
- C. Enable Change Data Feed on bronze, read it with `readChangeFeed = true`, and apply the changes to silver with AUTO CDC
- D. Delete the checkpoint and restart the stream every night

<details><summary>Réponse</summary>

**C.** Le CDF expose les changements au niveau ligne (`insert`, `update_postimage`, `delete`…). AUTO CDC (ou un `MERGE` en `foreachBatch`) les applique en aval, deletes compris.
- A : `skipChangeCommits` **ignore** les modifications : silver ne refléterait ni les deletes ni les corrections.
- B : `ignoreChanges` est déprécié, réémet des doublons et ne propage pas les deletes.
- D : supprimer le checkpoint retraite tout, c'est coûteux, et ça ne supprime pas les lignes déjà écrites.
</details>

**Q3.** *(Objectif : CDC incrémental vers Delta ou Iceberg)* A team processes a Debezium change feed in a Lakeflow pipeline and must keep SCD Type 2 history. External Trino users must read the result as Iceberg through the Unity Catalog Iceberg REST catalog. Based on current documentation, which design is valid?

- A. Declare the target with `CREATE OR REFRESH STREAMING TABLE ... USING ICEBERG PARTITIONED BY (event_date)` and an AUTO CDC flow into it
- B. Apply the changes with AUTO CDC into a Delta streaming table, and expose it to Iceberg clients with Iceberg reads (`IcebergCompatV3`, external metadata enabled)
- C. Enable `IcebergCompatV2` Iceberg reads on the streaming table and let Trino write the SCD2 rows directly
- D. Use `COPY INTO` with `FILEFORMAT = ICEBERG` to load the change feed

<details><summary>Réponse</summary>

**B.** AUTO CDC alimente une streaming table (Delta par défaut). Pour l'exposer en Iceberg, les objets de pipeline acceptent les Iceberg reads en **IcebergCompatV3** (DBR 17.3+, clients v3, lecture seule).
- A : deux fautes. Les tables Iceberg managées de pipeline **ne supportent pas AUTO CDC** ni les colonnes de partition.
- C : `IcebergCompatV2` est impossible sur une streaming table ou une MV, et les clients externes ne peuvent pas écrire dans un dataset de pipeline.
- D : `ICEBERG` n'est pas un `FILEFORMAT` de `COPY INTO`, qui n'applique pas non plus de logique CDC.
</details>

**Q4.** *(Objectif : Lakeflow Connect, SQL Server)* A data engineer configures the Lakeflow Connect SQL Server connector. Most tables have primary keys, but several legacy tables have none. Which source configuration follows Databricks guidance?

- A. Enable Change Tracking on all tables, including those without primary keys
- B. Enable Change Tracking on tables with primary keys and Change Data Capture on tables without primary keys
- C. Enable Change Data Capture only on the tables with primary keys
- D. No source configuration is needed; the connector reads the transaction log through JDBC

<details><summary>Réponse</summary>

**B.** Databricks recommande le **Change Tracking** pour toute table avec une clé primaire (moins d'impact sur la source). CT **exige** une PK, donc les tables sans PK passent par **CDC**.
- A : CT ne peut pas être activé sur une table sans PK.
- C : c'est l'inverse : CDC est justement l'option pour les tables sans PK, et CT est préféré quand une PK existe.
- D : la source doit être préparée (CT ou CDC, utilisateur dédié, script d'objets utilitaires).
</details>

**Q5.** *(Objectif : Lakeflow Connect, PostgreSQL)* Before creating a Lakeflow Connect PostgreSQL ingestion, which set of source-side steps is required?

- A. Set `wal_level = logical`, grant the `REPLICATION` attribute to a dedicated user, create a publication and a logical replication slot using `pgoutput`, and set `REPLICA IDENTITY FULL` on tables without a primary key
- B. Enable binary logging with `binlog_format = ROW` and `binlog_row_image = FULL`
- C. Enable Change Tracking on the database and run the utility objects script
- D. Install the Debezium connector on the PostgreSQL server and publish to Kafka

<details><summary>Réponse</summary>

**A.** Le connecteur PostgreSQL s'appuie sur la **réplication logique** : `wal_level = logical`, un utilisateur `WITH REPLICATION` (+ `rds_replication` sur AWS), une publication puis un slot `pgoutput` par base, et `REPLICA IDENTITY FULL` pour les tables sans PK ou avec colonnes TOAST.
- B : ce sont les prérequis **MySQL** (binlog).
- C : ce sont les prérequis **SQL Server**.
- D : Debezium + Kafka est une architecture maison. Le connecteur managé n'en a pas besoin.
</details>

**Q6.** *(Objectif : OpenSharing D2D)* A provider must share gold tables, a volume of PDF contracts, and a notebook with a partner that runs a Unity Catalog-enabled Databricks workspace on another cloud. The partner's security team refuses to manage tokens. Which approach fits?

- A. Databricks-to-Open sharing with a bearer token recipient
- B. Databricks-to-Databricks sharing using the partner metastore's sharing identifier
- C. A clean room with the partner as collaborator
- D. Lakehouse Federation from the partner's workspace to the provider's SQL warehouse

<details><summary>Réponse</summary>

**B.** Le D2D fonctionne entre comptes et clouds, **sans token** (sharing identifier), et c'est le seul mode qui partage **volumes et notebooks**.
- A : le D2O demande un token (ou OIDC) et ne partage pas les volumes ni les notebooks.
- C : une clean room cache les données brutes. Ici, le partenaire doit simplement y accéder en lecture.
- D : la Federation de type Databricks interroge sur place ; ce n'est pas un mécanisme de partage gouverné côté fournisseur, et il faudrait des identifiants.
</details>

**Q7.** *(Objectif : OpenSharing D2O)* An external partner analyzes shared data in Power BI and has no Databricks account. Their policy forbids long-lived static credentials; they use Microsoft Entra ID. Which recipient configuration is most appropriate?

- A. A Databricks-to-Databricks recipient created with `USING ID`
- B. An open sharing recipient with a bearer token that never expires
- C. An open sharing recipient using OIDC federation, so the partner's Entra ID tokens are exchanged for short-lived Databricks OAuth tokens
- D. A Databricks service principal personal access token sent by email

<details><summary>Réponse</summary>

**C.** Avec l'**OIDC federation**, le destinataire présente un JWT de son propre IdP, échangé contre un token OAuth Databricks **de courte durée**. Pas de secret long terme à transmettre.
- A : le D2D exige un workspace Databricks avec UC.
- B : un token sans expiration contredit la politique (et la durée maximale est d'un an).
- D : un PAT n'est pas un mécanisme OpenSharing, et l'envoyer par email est une mauvaise pratique.
</details>

**Q8.** *(Objectif : Clean Rooms)* A retailer and an advertiser, both on Databricks, create a clean room to measure campaign overlap. The advertiser uploads a notebook that joins both parties' customer tables. Which statement is true?

- A. The advertiser can run the notebook immediately because they uploaded it
- B. The retailer can query the advertiser's tables directly in the clean room to validate the join
- C. The notebook must be approved by the other collaborator before it runs; results can be written to read-only output tables available for 30 days
- D. Output tables are written back into the retailer's production catalog as managed tables

<details><summary>Réponse</summary>

**C.** Les clean rooms suivent un modèle « no trust » : **tout notebook doit être approuvé** par les autres collaborateurs, le sien compris. Les output tables sont en **lecture seule** et conservées **30 jours**.
- A : l'upload ne vaut pas approbation des autres parties.
- B : les collaborateurs voient les noms et types de colonnes, jamais les données de l'autre.
- D : les output tables vivent dans le stockage de la clean room centrale, pas dans le catalogue de production d'un collaborateur.
</details>

**Q9.** *(Objectif : Lakehouse Federation, permissions)* An admin created the connection `sqlsrv_conn` (Azure SQL Database) with credentials stored in secrets. A data engineer must create a foreign catalog from it, and the `analysts` group must only query its tables. Which grants follow least privilege?

- A. Grant `CREATE CONNECTION` on the metastore to the engineer and to `analysts`
- B. Grant the engineer `CREATE CATALOG` on the metastore and `CREATE FOREIGN CATALOG` on `sqlsrv_conn`; grant `analysts` `USE CATALOG`, `USE SCHEMA` and `SELECT` on the foreign catalog
- C. Share the Azure SQL username and password with `analysts` so they can run JDBC queries
- D. Make `analysts` owners of `sqlsrv_conn`

<details><summary>Réponse</summary>

**B.** Créer un foreign catalog demande `CREATE CATALOG` sur le metastore **et** la propriété de la connexion ou `CREATE FOREIGN CATALOG` sur celle-ci. Les lecteurs n'ont besoin que des grants UC habituels sur le catalogue.
- A : `CREATE CONNECTION` permet de créer de nouvelles connexions, ce qui dépasse le besoin.
- C : les identifiants doivent rester au niveau de la connexion. Les exposer casse la gouvernance et l'audit UC.
- D : la propriété de la connexion donne bien plus que le droit de requêter.
</details>

**Q10.** *(Objectif : Lakehouse Federation, sources supportées)* A company has hundreds of Parquet and Delta tables registered in AWS Glue. It wants to govern and query them from Unity Catalog without copying data, run queries on Databricks compute, and migrate to UC progressively. What should the engineer configure?

- A. Query federation with a JDBC connection to Glue
- B. Catalog federation: a Glue connection and foreign catalog, with storage credentials and external locations covering the table paths
- C. A Lakeflow Connect managed connector replicating Glue into streaming tables
- D. OpenSharing from Glue to Unity Catalog

<details><summary>Réponse</summary>

**B.** La **catalog federation** lit les tables directement dans le stockage objet sur compute Databricks (moins cher, plus rapide), avec la gouvernance UC. C'est le cas d'usage « migration progressive / hybride ».
- A : la query federation pousse des requêtes en JDBC vers une **base de données**. Glue est un catalogue de métadonnées.
- C : l'énoncé demande de ne pas copier ; Lakeflow Connect réplique.
- D : Glue n'est pas un fournisseur OpenSharing.
</details>

## Auto-test
1. You must continuously replicate inserts, updates and deletes from MySQL with minimal code. What do you use, and what must be set on the source?
<details><summary>Réponse</summary>Un connecteur managé Lakeflow Connect pour MySQL (pipeline integrated CDC pour un nouveau client) qui alimente des streaming tables UC. Côté source : binlog activé, <code>binlog_format = ROW</code>, <code>binlog_row_image = FULL</code>, un utilisateur avec privilèges de réplication.</details>

2. New JSON fields must not stop the Auto Loader stream, and the schema must stay fixed. Which mode?
<details><summary>Réponse</summary><code>cloudFiles.schemaEvolutionMode = rescue</code> : les nouveaux champs vont dans <code>_rescued_data</code>, le schéma ne change pas et le stream ne s'arrête pas.</details>

3. Analysts need to query a Snowflake table from Databricks without copying data or knowing credentials. How?
<details><summary>Réponse</summary>Lakehouse Federation : une <code>CONNECTION</code> qui porte les identifiants (secrets), un <code>FOREIGN CATALOG</code>, puis des grants UC (<code>USE CATALOG</code>, <code>USE SCHEMA</code>, <code>SELECT</code>). Pour de gros volumes à faible latence, préférer une ingestion Lakeflow Connect.</details>

4. Two companies want to compute the overlap of their customer lists without either seeing the other's raw data. What feature, and what are the prerequisites?
<details><summary>Réponse</summary>Clean Rooms : notebook approuvé par les autres collaborateurs, exécuté dans la clean room centrale serverless ; seuls les résultats (output tables) sortent. Les deux parties doivent avoir un workspace Databricks avec UC, serverless et OpenSharing activés.</details>

5. A partner uses pandas outside Databricks and needs read access to a gold table. Which sharing mode?
<details><summary>Réponse</summary>OpenSharing en Databricks-to-Open : recipient avec bearer token (fichier de credentials via le lien d'activation, 1 an max) ou OIDC federation, accès en lecture seule, zero-copy, <code>GRANT SELECT ON SHARE … TO RECIPIENT …</code>.</details>

## Sources
- https://docs.databricks.com/aws/en/connect/streaming/kafka — options Kafka, schéma `key`/`value` binaire, écriture
- https://docs.databricks.com/aws/en/connect/streaming/kafka/authentication — `databricks.serviceCredential` (DBR 16.1+), SASL/SSL, classes `kafkashaded`
- https://learn.microsoft.com/en-us/azure/databricks/connect/streaming/kafka/authentication — Event Hubs avec service credential UC, port 9093, OAUTHBEARER
- https://docs.databricks.com/aws/en/spark/api-options — défauts `startingOffsets`, `failOnDataLoss`, Kinesis `initialPosition`/`consumerMode`, Pub/Sub, `serviceCredential`
- https://docs.databricks.com/aws/en/connect/streaming/kinesis — `streamName`/`streamARN`, EFO, `availableNow`
- https://docs.databricks.com/aws/en/connect/streaming/pub-sub — options requises, schéma, doublons, création de souscription
- https://docs.databricks.com/aws/en/query/formats/binary — `binaryFile`, colonnes, `pathGlobFilter`, `recursiveFileLookup`
- https://docs.databricks.com/aws/en/structured-streaming/delta-lake — source Delta, `skipChangeCommits`, `ignoreChanges` déprécié, limites de débit
- https://docs.databricks.com/aws/en/ldp/cdc — AUTO CDC, FROM SNAPSHOT (SQL + Python), bitemporal, prérequis
- https://docs.databricks.com/aws/en/ldp/managed-iceberg — tables Iceberg de pipeline (Beta), MV (Public Preview), pas d'AUTO CDC, pas de partitions, v3 par défaut
- https://docs.databricks.com/aws/en/external-access/external-for-pipelines — Iceberg reads sur streaming tables/MV (IcebergCompatV3, DBR 17.3+, `EXTERNAL USE SCHEMA`)
- https://docs.databricks.com/aws/en/delta/uniform — Iceberg reads (UniForm), IcebergCompatV2 impossible sur ST/MV, deletion vectors
- https://docs.databricks.com/aws/en/iceberg/ — tables Iceberg managées vs étrangères, API Iceberg REST, credential vending
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/cdc-overview — gateway classique continue, staging 30 jours, pipeline serverless
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/sql-server-overview — gateway vs integrated CDC, 250 tables
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/sql-server-source-setup — CT vs CDC, versions, script d'objets utilitaires
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/mysql — integrated CDC, gateway-based fermé aux nouveaux clients
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/mysql-source-setup — binlog ROW/FULL, versions, RDS Proxy non supporté
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/postgresql — Public Preview, limites
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/postgresql-source-setup — `wal_level`, slots, publications, replica identity, `pgoutput`
- https://docs.databricks.com/aws/en/delta-sharing/ — OpenSharing, D2D vs D2O, objets partageables, egress
- https://docs.databricks.com/aws/en/delta-sharing/grant-access — privilèges de grant, `SELECT` seul privilège
- https://docs.databricks.com/aws/en/delta-sharing/create-recipient-token — recipient token, activation, durée, rotation, expiration 25/02/2027
- https://docs.databricks.com/aws/en/clean-rooms/ — prérequis, 10 collaborateurs, approbation des notebooks, output tables 30 jours, audit
- https://docs.databricks.com/aws/en/clean-rooms/create-clean-room — Catalog Explorer, `MODIFY CLEAN ROOM`, `EXECUTE CLEAN ROOM TASK`, sharing identifier
- https://docs.databricks.com/aws/en/query-federation/ — query vs catalog federation, sources, recommandation Lakeflow Connect
- https://docs.databricks.com/aws/en/query-federation/postgresql — prérequis compute, privilèges, syntaxe, pushdowns
- https://docs.databricks.com/aws/en/query-federation/catalog-federation — accès direct au stockage, `REFRESH FOREIGN`
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/file-detection-modes — directory listing (défaut) vs file notification avec file events
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/file-events-explained — `useManagedFileEvents`, DBR 14.3+, cache 7 jours
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/options — `includeExistingFiles`, `maxFilesPerTrigger`, `cleanSource`, `allowOverwrites`
