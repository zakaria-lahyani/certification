# 2. Data Ingestion & Acquisition — 12 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-02)

~7 questions. L'examen teste surtout **« quel outil pour quelle source et quelle contrainte »** (CDC, confidentialité, zéro copie, gouvernance). Les bases (Auto Loader, `COPY INTO`, vocabulaire Lakeflow Connect) sont dans la [fiche Associate 02](../../01-databricks-de-associate/topics/02-ingestion-loading.md) : ici on va plus loin.

## Le principe
- **En une phrase :** chaque outil répond à un verbe (regarder sur place, copier en continu, donner à lire, calculer ensemble) ; la source et la contrainte choisissent le verbe.
- **L'image à retenir :** les données du partenaire sont une maison. **Federation** regarde par la fenêtre, **Lakeflow Connect** déménage les meubles au fil de l'eau, **OpenSharing** prête une clé en lecture seule, **Clean Room** loue une salle neutre où l'on travaille ensemble sans ouvrir les cartons de l'autre.
- **La question à se poser à l'examen :** « Faut-il copier la donnée, et qui a le droit de la voir ? » Puis : la source, ce sont des fichiers, un bus, une base ou un autre Databricks ? Et pour partager : le partenaire a-t-il Databricks (D2D) ou non (D2O) ?

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Fichiers dans S3/ADLS/GCS ou un volume, millions, schéma qui évolue | **Auto Loader** (`cloudFiles`) ou `STREAM read_files` (incrémental, exactly-once) |
| Bucket énorme, listing lent, pas de permission cloud en plus | **File events** (`cloudFiles.useManagedFileEvents`), même checkpoint |
| Kafka, Event Hubs, Kinesis, Pub/Sub, transformations sur mesure | **Structured Streaming** ou pipeline (`read_kafka`), offsets dans le checkpoint |
| Event Hubs ou MSK « sans secret dans le code, gouverné par UC » | **Service credential UC** (`databricks.serviceCredential`) |
| Table Delta source qui reçoit updates et deletes, l'aval doit les refléter | **Change Data Feed** + AUTO CDC (`skipChangeCommits` les ignorerait) |
| SQL Server, MySQL, PostgreSQL, deletes compris, continu, peu de code | **Lakeflow Connect** (connecteur CDC managé) |
| Flux de changements déjà dans le lakehouse (Debezium, CDF, fichiers CDC) | **AUTO CDC** dans un pipeline (SCD 1 ou 2, `SEQUENCE BY`) |
| Seulement des snapshots complets périodiques | **AUTO CDC FROM SNAPSHOT** (compare les snapshots) |
| CDC + lecteurs Iceberg externes (Trino, Snowflake) | AUTO CDC vers une cible **Delta** + Iceberg reads **V3** (AUTO CDC jamais dans une cible `USING ICEBERG`) |
| Interroger une base externe **sans copier**, gouverné par UC | **Query federation** (JDBC, pushdown, lecture seule) |
| Tables Hive metastore ou Glue à gouverner dans UC sans copier | **Catalog federation** (stockage direct, compute Databricks) |
| Donner des données à un partenaire, zéro copie | **OpenSharing** : D2D s'il est sur Databricks, sinon D2O |
| Analyse conjointe sans que personne ne voie les données de l'autre | **Clean Rooms** (notebooks approuvés, sorties seulement) |

## Fiches détaillées par sujet
- [Formats de données et de tables](02-ingestion-acquisition/01-formats.md) — Delta source (`skipChangeCommits`), CDF, `binaryFile`, Iceberg (REST catalog, Iceberg reads), JSON/CSV/VARIANT, Auto Loader niveau Pro
- [Bus de messages](02-ingestion-acquisition/02-message-buses.md) — Kafka/Event Hubs (options, `value` binaire, auth, service credential), Kinesis, Pub/Sub, `read_kafka`, écriture vers Kafka
- [Pipelines CDC incrémentaux](02-ingestion-acquisition/03-cdc-pipelines.md) — AUTO CDC (SCD 1/2, bitemporal), FROM SNAPSHOT, tables Iceberg de pipeline et leurs limites, Iceberg reads V3
- [Lakeflow Connect pour bases relationnelles](02-ingestion-acquisition/04-lakeflow-connect.md) — gateway vs integrated CDC, prérequis SQL Server / MySQL / PostgreSQL, SCD, schéma, query-based
- [OpenSharing (ex-Delta Sharing)](02-ingestion-acquisition/05-opensharing.md) — D2D vs D2O, shares, recipients, token et OIDC federation, `GRANT SELECT ON SHARE`, limites
- [Clean Rooms](02-ingestion-acquisition/06-clean-rooms.md) — prérequis, assets, approbation des notebooks, runner, output tables 30 jours, privilèges, quotas
- [Lakehouse Federation](02-ingestion-acquisition/07-federation.md) — query vs catalog federation, connexion et secrets, `CREATE FOREIGN CATALOG`, privilèges, pushdown, limites

## Ce qu'il faut maîtriser

### Formats de fichiers et de tables

| Format | Lecture | Points clés |
|---|---|---|
| **Delta** | `spark.readStream.table("t")` | Source streaming native, **append only** par défaut (voir plus bas) |
| **Parquet** | `cloudFiles.format = parquet` | Types encodés dans le fichier, pas d'inférence coûteuse |
| **JSON** | `cloudFiles.format = json` | Tout en STRING sans `inferColumnTypes`, `_rescued_data`, ou ingestion en **VARIANT** (`singleVariantColumn`) |
| **CSV** | `header`, `delimiter`, schéma ou `schemaHints` | Fournir un schéma pour éviter l'inférence |
| **Binary** | `format("binaryFile")`, `cloudFiles.format = binaryFile`, `read_files(..., format => 'binaryFile')` | **Une ligne par fichier** : `path`, `modificationTime`, `length`, `content`. Filtres `pathGlobFilter`, `recursiveFileLookup`. Écrire ensuite en Delta |
| **Iceberg** | Table managée UC : `spark.read.table(...)` ; table **étrangère** (Glue, HMS, Snowflake Horizon) via catalog federation | Pas un format `cloudFiles` : on lit des **tables** Iceberg, pas des fichiers |

#### Delta comme source streaming
- **Append only** : un `UPDATE`, `DELETE`, `MERGE` ou `OVERWRITE` sur la source fait **échouer** le stream.
- **Ignorer** ces commits : `skipChangeCommits = true` (`ignoreChanges` est **déprécié**). **Propager** toutes les modifications : **CDF** (`readChangeFeed = true` sur une table avec `delta.enableChangeDataFeed = true`), puis AUTO CDC ou `MERGE`.
- Départ : `startingVersion` **ou** `startingTimestamp`, jamais les deux. Débit : `maxFilesPerTrigger` (**1 000** par défaut), `maxBytesPerTrigger` (non défini). Détail : [fiche Formats](02-ingestion-acquisition/01-formats.md).

### Auto Loader au niveau Pro : détection, débit, nettoyage

| Mode | Activation | À retenir |
|---|---|---|
| **Directory listing** | **Défaut** | Liste le répertoire à chaque micro-batch ; ne demande que l'accès aux données |
| **File events** (recommandé) | `cloudFiles.useManagedFileEvents = true`, DBR **14.3 LTS+** ; automatique dès DBR **18.1** | External location UC avec file events ; une file partagée par tous, aucune permission cloud en plus |
| Notifications classiques | `cloudFiles.useNotifications = true` | Une file **par stream** dans le compte cloud ; ne pas combiner avec les file events |

- File events : lancer le stream **au moins tous les 7 jours**, sinon retour à un listing complet ; non supportés sur Azure Blob Storage. Changer de mode en gardant le **même checkpoint** conserve l'exactly-once.
- Défauts : `includeExistingFiles = true` (lu au **premier** démarrage seulement), `maxFilesPerTrigger = 1 000`, `cleanSource = OFF` (`DELETE` ou `MOVE` après **30 jours**), `allowOverwrites = false` (fichier réécrit non retraité).
- Production : **file arrival trigger** de job + `trigger(availableNow=True)`. Détail : [fiche Formats](02-ingestion-acquisition/01-formats.md#fichiers-en-stockage-cloud--auto-loader-au-niveau-pro) ; triggers : [fiche 01](01-code-python-sql.md).

### Bus de messages

| Source | Départ par défaut | Authentification recommandée | À retenir |
|---|---|---|---|
| **Kafka** / Event Hubs (port **9093**) / MSK / Confluent | `startingOffsets` : **latest** en streaming, earliest en batch | `databricks.serviceCredential` (UC, DBR **16.1+**) | Un seul parmi `subscribe` / `subscribePattern` / `assign` ; `failOnDataLoss = true` |
| **Kinesis** | `initialPosition` : **latest** (`trim_horizon` = depuis le début) | `serviceCredential` (DBR 16.1+), instance profile, `roleArn` | `streamName` **ou** `streamARN` ; `consumerMode` = `polling` ou `efo` |
| **Pub/Sub** | Souscription, créée si absente | `serviceCredential` (DBR 16.1+) ou clés du compte de service en secrets | `subscriptionId`, `topicId`, `projectId` requis ; doublons possibles |

- Configs du client Kafka : préfixe **`kafka.`** ; options du connecteur Spark (`subscribe`, `startingOffsets`) : sans préfixe. Avec un service credential, **aucune** option `kafka.sasl.*` ni `kafka.security.protocol`. Classes JAAS : préfixe **`kafkashaded.`**.
- `key` et `value` arrivent en **binary** : les décoder. Pub/Sub : **dédupliquer** (`dropDuplicatesWithinWatermark`, AUTO CDC). Serverless : `trigger(availableNow=True)` uniquement.
- SQL : `read_kafka` lit en **batch** (simple `SELECT`, y compris dans Databricks SQL) et en **streaming** (`STREAM read_kafka(...)`, seulement dans une streaming table ou un pipeline Lakeflow) ; équivalents `read_kinesis`, `read_pubsub`. Détail : [fiche Bus de messages](02-ingestion-acquisition/02-message-buses.md).

### CDC incrémental avec Lakeflow Pipelines (cible Delta ou Iceberg)
- Squelette SQL : `CREATE OR REFRESH STREAMING TABLE t;` puis `CREATE FLOW f AS AUTO CDC INTO t FROM STREAM(src) KEYS (...) APPLY AS DELETE WHEN ... SEQUENCE BY ... STORED AS SCD TYPE 2` (exemple complet dans le lab, étape 5).
- Python : `dp.create_auto_cdc_flow(target=..., source=..., keys=[...], sequence_by=..., stored_as_scd_type=2)`. **FROM SNAPSHOT** existe en SQL **et** Python. 3e mode : `STORED AS BITEMPORAL`.
- Prérequis : pipeline **serverless** ou édition **Pro / Advanced**. `APPLY CHANGES` marche encore mais n'est plus recommandé. Sources typiques : Debezium sur Kafka, CDF d'une table Delta, fichiers CDC, tables de Lakeflow Connect.

#### Et la cible Iceberg ? (point à bien comprendre)

| Option | AUTO CDC ? | Statut | Clients Iceberg externes |
|---|---|---|---|
| **Streaming table Iceberg managée** (`USING ICEBERG CLUSTER BY (...)`) | **Non**, ni `REPLACE WHERE` / `REPLACE USING` | **Beta** | Lecture + écriture |
| **MV Iceberg managée** (`USING ICEBERG`) | Sans objet | **Public Preview** | Lecture seule |
| **Streaming table Delta + Iceberg reads V3** (`IcebergCompatV3`, `pipelines.externalMetadata.enabled`) | **Oui** : la cible reste Delta | DBR **17.3+** | **Lecture seule**, clients v3 via Iceberg REST |

- Tables Iceberg de pipeline : **pas de colonnes de partition** (liquid clustering), **v3 par défaut**, format **figé à la création**. Iceberg reads `IcebergCompatV2` : **impossibles** sur streaming tables et MV.
- **Comment répondre à l'examen** : « CDC + historique SCD » → AUTO CDC dans une streaming table Delta. « Consommateurs Iceberg externes » → catalogue **Iceberg REST d'UC** (table Iceberg managée en append, MV, ou Delta + Iceberg reads V3). « AUTO CDC dans `USING ICEBERG` » ou « `PARTITIONED BY` sur une table Iceberg de pipeline » → **faux**. Ne pas confondre avec une table Iceberg managée **hors pipeline** (`CREATE TABLE ... USING ICEBERG`) : la doc liquid clustering indique que ses colonnes `PARTITIONED BY` servent de clés de clustering liquid (les pages `CREATE TABLE` disent encore « utiliser `CLUSTER BY` » : à l'examen, `CLUSTER BY` reste la réponse sûre).
- L'objectif « *Delta or Iceberg as target* » vise surtout à savoir que **le format est un paramètre de la table** (`USING ICEBERG` / `format="iceberg"`) et à connaître ses limites. Détail : [fiche CDC](02-ingestion-acquisition/03-cdc-pipelines.md).

### Iceberg dans Unity Catalog : lecture et exposition
- **Table Iceberg managée** UC : lecture + écriture dans Databricks (DBR 16.4 LTS+) **et** pour les clients externes via l'API **Iceberg REST Catalog** d'UC.
- **Table Iceberg étrangère** (Glue, HMS, Snowflake Horizon, via catalog federation) : **lecture seule**. **Delta + Iceberg reads** (UniForm) : clients externes en **lecture seule**.
- Lecteur externe : **`EXTERNAL USE SCHEMA`** sur le schéma + `SELECT` sur la table (client Iceberg 1.9.2+). Détail : [fiche Formats](02-ingestion-acquisition/01-formats.md#iceberg-dans-unity-catalog-et-api-iceberg-rest).

### Lakeflow Connect : bases relationnelles en CDC
- **Gateway-based** : connexion UC + **ingestion gateway** sur compute classique, **continue** et payée même pipeline inactif (capte les changements avant troncature des logs) + **staging volume** + **ingestion pipeline** serverless planifié. SQL Server ; PostgreSQL (Public Preview) ; MySQL fermé aux nouveaux clients.
- **Integrated CDC** : **un seul pipeline** qui extrait à chaque update, sans gateway continue ; plus simple et moins cher sans besoin de capture continue. SQL Server et MySQL. Briques de base : [fiche Associate](../../01-databricks-de-associate/topics/02-ingestion-loading.md#lakeflow-connect--connecteurs-managés).

**Prérequis côté source**

| Source | Mécanisme | À configurer |
|---|---|---|
| **SQL Server** | **Change Tracking** (CT) ou **CDC** | CT exige une **clé primaire** et est **recommandé** ; CDC pour les tables sans PK (plus lourd). Les deux actifs → CT. Script d'objets utilitaires fourni |
| **MySQL** | **Binlog** | `binlog_format = ROW`, `binlog_row_image = FULL` ; utilisateur `REPLICATION SLAVE` + `REPLICATION CLIENT` ; **5.7.44+** ; Aurora : primaire seulement ; pas de RDS Proxy |
| **PostgreSQL** (Public Preview) | **Réplication logique** (`pgoutput`) | `wal_level = logical` ; user `WITH REPLICATION` ; **1 publication + 1 slot par base** ; `REPLICA IDENTITY FULL` sans PK ; PostgreSQL **13+** |

- Destination : **streaming tables** Delta, **250 tables** max par pipeline, staging purgé après **30 jours**. SCD 1 par défaut, **SCD 2** en option. Changement de **type** de colonne non supporté.
- Auth : basic pour MySQL et PostgreSQL ; SQL Server accepte aussi OAuth U2M / M2M. Pas en Free Edition (gateway sur compute classique).
- À éliminer : JDBC nocturne en full reload, export CSV + Auto Loader (perdent les deletes), OpenSharing, Federation. Base sans CDC activable → **connecteur query-based** (colonne curseur). Détail : [fiche Lakeflow Connect](02-ingestion-acquisition/04-lakeflow-connect.md).

### OpenSharing (ex-Delta Sharing, renommé en juin 2026)

| | **Databricks-to-Databricks (D2D)** | **Databricks-to-Open (D2O)** |
|---|---|---|
| Destinataire | Workspace **UC**, n'importe quel compte, cloud ou région | N'importe quelle plateforme : pandas, Spark OSS, Power BI, Tableau, clients Iceberg… |
| Auth | **Sharing identifier** du metastore destinataire, **sans token** | **Bearer token** (lien d'activation **une seule fois**, **1 an max**) **ou OIDC federation** (JWT de l'IdP échangé contre un token court) |
| Contenu | Tables, vues, MV, streaming tables **+ volumes, notebooks, modèles, metric views** | Tables, vues, MV, streaming tables |
| Côté destinataire | `CREATE CATALOG … USING SHARE provider.share`, gouverné par UC | Client open source `delta-sharing` ou connecteur BI |

- Chaîne : `CREATE SHARE` → `ALTER SHARE … ADD TABLE … WITH HISTORY` → `CREATE RECIPIENT` (`USING ID '<sharing identifier>'` en D2D, sans option en D2O) → `GRANT SELECT ON SHARE … TO RECIPIENT …` (lab, étape 6).
- Accorder : metastore admin, ou (`USE SHARE` + `SET SHARE PERMISSION` ou owner du share) **et** (`USE RECIPIENT` ou owner du recipient).
- **Zero-copy**, **lecture seule**, révocable. Même région : pas d'egress ; cross-region ou cross-cloud : egress facturé. Anciens tokens D2O sans expiration : fin forcée le **25/02/2027**. Détail : [fiche OpenSharing](02-ingestion-acquisition/05-opensharing.md).

### Clean Rooms
- Environnement **central géré par Databricks** (serverless isolé). Son **cloud est celui du workspace créateur** ; seule la **région** est au choix. **Aucun** collaborateur n'y est admin.
- Prérequis : **chaque** collaborateur a un workspace Databricks avec **UC + serverless + OpenSharing**. Une organisation sans Databricks **ne peut pas** participer. Pas en Free Edition.
- **10 collaborateurs max** (créateur inclus), éventuellement dans d'autres régions ou clouds. **100 clean rooms par metastore** (quota fixe).
- Assets : tables **Delta ou Iceberg managée** (pas d'external tables Parquet/CSV/JSON), vues, volumes, notebooks. Les autres voient **noms et types de colonnes**, jamais les données.
- **Notebooks** : approuvés par **tous les collaborateurs sauf l'uploader**, dernière version seulement, exécutés par le **runner désigné**. **Output tables** : lecture seule, **30 jours**.
- Privilèges : `CREATE CLEAN ROOM` (création depuis Catalog Explorer), `MODIFY CLEAN ROOM` (assets, approbation), `EXECUTE CLEAN ROOM TASK` (exécution). Audit : `system.access.clean_room_events`. Détail : [fiche Clean Rooms](02-ingestion-acquisition/06-clean-rooms.md).

### Lakehouse Federation

| | **Query federation** | **Catalog federation** |
|---|---|---|
| Principe | Requête envoyée à la base en **JDBC**, avec **pushdown** | Lit les tables **directement dans le stockage objet** |
| Compute | Databricks + compute de la source | **Databricks seulement** → moins cher, plus rapide |
| Sources | MySQL, PostgreSQL, SQL Server, Synapse, Oracle, Teradata, Redshift, Snowflake, BigQuery, Data 360, Databricks | Hive metastore, AWS Glue, Snowflake, Salesforce Data 360, Palantir Foundry, Workday Data Connect |
| Objets | Connexion (host, port, credentials) + foreign catalog | Connexion + foreign catalog + storage credential / external location |
| Écriture | **Lecture seule** | Lecture seule (sauf Hive metastore interne) |
| Cas d'usage | Ad hoc, BI, POC, accès live | Migration progressive vers UC, hybride long terme |

- **Snowflake apparaît dans les deux colonnes** : en query federation, la requête part en **JDBC** avec pushdown, calculée par l'entrepôt Snowflake ; en catalog federation, Databricks lit les **tables Iceberg** du catalogue **Horizon** de Snowflake **directement dans le stockage objet**, sans compute Snowflake. Les tables Snowflake non Iceberg et les vues passent toujours par la query federation.

- Chaîne : `CREATE CONNECTION … OPTIONS (host, port, user secret(...), password secret(...))` (metastore admin ou `CREATE CONNECTION`) → `CREATE FOREIGN CATALOG … USING CONNECTION …` (`CREATE CATALOG` + owner ou `CREATE FOREIGN CATALOG` sur la connexion) → grants UC (lab, étape 7).
- **Identifiants au niveau de la connexion** (via `secret()`), jamais connus des utilisateurs, qui reçoivent des **grants UC** (lineage et audit inclus). `USE CONNECTION` sert à **réutiliser** la connexion, pas à interroger.
- Compute : DBR **13.3 LTS+** (Standard ou Dedicated) ou SQL warehouse **Pro / Serverless** 2023.40+. Catalog federation : planifier des `REFRESH FOREIGN …`.
- « *Databricks recommends Lakeflow Connect if performance on higher data volumes and lower latency are priorities* ». Écrire ou source non supportée → Spark JDBC. Détail : [fiche Federation](02-ingestion-acquisition/07-federation.md).

## Mind map
```mermaid
mindmap
  root((Ingestion Pro))
    Formats
      Delta skipChangeCommits
      CDF readChangeFeed
      binaryFile une ligne par fichier
      Iceberg REST catalog
      Auto Loader
        Listing par défaut
        File events recommandés
        Lancer chaque semaine
    Message buses
      Kafka value binaire
      Service credential UC
      Kinesis démarre à latest
      PubSub doublons possibles
    CDC pipelines
      AUTO CDC vers Delta
      FROM SNAPSHOT
      Iceberg sans AUTO CDC
      Iceberg reads V3
    Lakeflow Connect
      SQL Server CT ou CDC
      MySQL binlog ROW FULL
      PostgreSQL wal logical
      Gateway continue payée
      Integrated CDC
    OpenSharing
      D2D sharing identifier
      D2O token ou OIDC
      GRANT SELECT ON SHARE
    Clean Rooms
      Cloud du créateur région libre
      Notebooks approuvés
      Output tables trente jours
      Dix collaborateurs
    Federation
      Query federation JDBC
      Catalog federation stockage
      Connexion porte les secrets
      CREATE FOREIGN CATALOG
```

## Cheat codes
- **« Regarder, Copier, Donner, Calculer ensemble ».**
  Federation regarde sur place, Lakeflow Connect copie en continu, OpenSharing donne à lire, Clean Room calcule sans montrer.
- **« Kafka parle binaire et ne lit que la suite ».**
  `key` et `value` arrivent en bytes (`cast("string")`) ; `startingOffsets = latest` en streaming, donc un topic déjà rempli ne renvoie rien sans `earliest`.
- **« `kafka.` parle au client, rien ne parle à Spark ».**
  `kafka.bootstrap.servers`, `kafka.security.protocol` vont au client Kafka ; `subscribe`, `startingOffsets` au connecteur Spark, sans préfixe.
- **« Le badge UC remplace le mot de passe ».**
  Avec un service credential (`databricks.serviceCredential`, DBR 16.1+), on ne met aucune option `kafka.sasl.*`.
- **« Skip ignore, CDF raconte ».**
  `skipChangeCommits` fait comme si les updates et deletes n'existaient pas ; le CDF raconte chaque changement (`_change_type`) pour le propager.
- **« Le CDC en Delta, l'Iceberg en vitrine ».**
  AUTO CDC n'écrit jamais dans une table `USING ICEBERG` ; on expose la table Delta en Iceberg reads V3, en lecture seule.
- **« La gateway ne dort jamais ».**
  Compute classique continu, payé même pipeline à l'arrêt : l'arrêter, c'est risquer des logs source tronqués.
- **« Le secret dans la connexion, le droit dans UC ».**
  Federation : les identifiants restent dans la connexion, les utilisateurs reçoivent `USE CATALOG`, `USE SCHEMA`, `SELECT`.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 12 %, ~7 questions | Poids de la section à l'examen | |
| 1 000 | `maxFilesPerTrigger` par défaut (source Delta et Auto Loader) | |
| 30 jours | `cloudFiles.cleanSource.retentionDuration` par défaut | |
| 7 jours | Fréquence minimale d'un stream Auto Loader en file events | « Lancer chaque semaine » |
| DBR 14.3 LTS / 18.1 | File events (`useManagedFileEvents`) / utilisés automatiquement si disponibles | |
| DBR 19 | CDF automatique sur tables UC avec row tracking | |
| DBR 13.3 LTS | `read_kafka` ; compute minimal pour Lakehouse Federation | |
| DBR 16.1 | Service credential UC pour Kafka, Kinesis, Pub/Sub | |
| 9093 | Port Kafka d'Event Hubs | |
| DBR 13.1 | `availableNow` pour Kinesis (indispensable en serverless) | |
| 2 MB/s, 20 | Kinesis EFO : débit par shard et par consumer, consumers max par stream | |
| DBR 17.3 | Iceberg reads V3 sur streaming tables et MV | |
| 1.9.2 | Version de client Iceberg recommandée pour l'API REST d'UC | |
| 250 | Tables max par pipeline Lakeflow Connect | |
| 30 jours | Purge du staging volume de la gateway | |
| 5.7.44 / 13 | Versions minimales MySQL / PostgreSQL pour Lakeflow Connect | |
| 2012 / 2012 SP1 CU3 | SQL Server minimal pour Change Tracking / pour CDC (Enterprise avant 2016) | |
| 1 an, 2 tokens | Durée max d'un token D2O ; tokens actifs pendant une rotation | |
| 25/02/2027 | Expiration forcée des anciens tokens D2O sans expiration | |
| 10 | Collaborateurs max d'une clean room, créateur inclus | |
| 100 | Clean rooms par metastore (quota fixe) | |
| 30 jours | Conservation des output tables de clean room | « Un mois pour copier » |
| 2023.40 | Version minimale d'un SQL warehouse Pro ou Serverless pour Federation | |

## Pièges d'examen
- **Export CSV + Auto Loader** ou **JDBC full reload** pour répliquer une base OLTP : perd les deletes, latence. Réponse : Lakeflow Connect.
- **OpenSharing pour lire une base PostgreSQL** : OpenSharing partage des objets UC, il ne se connecte pas à une base opérationnelle.
- **Federation pour de gros volumes à faible latence** : la doc recommande Lakeflow Connect. Federation ne sait pas **écrire** non plus.
- **Query federation pour des tables AWS Glue ou Hive metastore** : ce sont des catalogues, il faut la **catalog federation**.
- **Donner le mot de passe aux analystes** : les identifiants restent dans la connexion, les analystes reçoivent `USE CATALOG` / `USE SCHEMA` / `SELECT`.
- **Accorder `CREATE CONNECTION` pour interroger** un foreign catalog : excès de privilèges.
- **Clean Room alors qu'un simple accès en lecture suffit** : OpenSharing suffit si aucune contrainte de confidentialité.
- **Clean Room avec un partenaire sans Databricks** : impossible. Pour lui donner des données → D2O.
- **Partager un volume ou un notebook en D2O** : seulement en D2D.
- **`GRANT MODIFY` ou `ALL PRIVILEGES` sur un share** : `SELECT` est le seul privilège accordable à un recipient.
- **Central clean room dans un autre cloud que celui du créateur** : impossible, seule la région se choisit.
- **Croire qu'un notebook de clean room s'exécute dès l'upload** : il doit être approuvé par les autres collaborateurs.
- **Stream Kafka qui ne renvoie rien** au premier lancement : `startingOffsets` vaut `latest` par défaut en streaming.
- **Croire que `read_kafka` ne sert qu'en streaming** : un `SELECT … FROM read_kafka(...)` lit en batch, y compris dans Databricks SQL ; seul `STREAM read_kafka` exige une streaming table ou un pipeline Lakeflow.
- **Configurer `kafka.sasl.*` en plus d'un service credential**, ou utiliser des classes non shaded (`org.apache.kafka…` au lieu de `kafkashaded.…`).
- **Oublier de dédupliquer Pub/Sub** : doublons et désordre possibles.
- **Lire un Delta mis à jour en streaming sans option** : échec. `ignoreChanges` est déprécié → `skipChangeCommits` ou CDF.
- **AUTO CDC vers une streaming table `USING ICEBERG`**, ou `PARTITIONED BY` sur une table Iceberg **de pipeline** : non supporté (hors pipeline, une table Iceberg managée traduit `PARTITIONED BY` en clés liquid).
- **Activer Iceberg reads (`IcebergCompatV2`) sur une MV ou streaming table** : refusé, utiliser `IcebergCompatV3` / `pipelines.externalMetadata.enabled`.
- **Penser qu'un client Iceberg externe peut écrire dans une table de pipeline exposée par Iceberg reads (Delta + `IcebergCompatV3`) ou dans une MV Iceberg** : lecture seule (une streaming table **Iceberg managée** de pipeline, elle, accepte lectures et écritures externes via Iceberg REST).
- **SQL Server sans PK avec Change Tracking** : CT exige une PK, il faut activer CDC sur ces tables.
- **MySQL avec `binlog_format = STATEMENT` ou `MIXED`** ou derrière RDS Proxy : non supporté.
- **PostgreSQL sans `REPLICA IDENTITY FULL`** sur une table sans PK, ou `max_slot_wal_keep_size = -1` : risque de disque saturé par le WAL si la gateway s'arrête.
- **Lakeflow Connect database en Free Edition** : la gateway demande du compute classique.
- **Arrêter la gateway la nuit pour économiser** : elle doit tourner en continu, sinon les logs source peuvent être tronqués avant d'être lus.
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
- **Premium** (la page des limites de Free Edition ne cite pas OpenSharing parmi les fonctionnalités non supportées : essaie aussi en Free Edition) :
```sql
CREATE SHARE lab_share;
ALTER SHARE lab_share ADD TABLE workspace.lab_ing2.customers WITH HISTORY;
CREATE RECIPIENT lab_open COMMENT 'test D2O';
DESCRIBE RECIPIENT lab_open;                       -- 👀 activation_link
GRANT SELECT ON SHARE lab_share TO RECIPIENT lab_open;
SHOW GRANTS TO RECIPIENT lab_open;
```
- Ouvre le lien d'activation, télécharge le fichier de credentials (**une seule fois**), puis lis la table sur ton laptop avec `delta_sharing.load_as_pandas("config.share#lab_share.lab_ing2.customers")` (`pip install delta-sharing` ; code complet dans la [fiche OpenSharing](02-ingestion-acquisition/05-opensharing.md)).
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
- Côté PostgreSQL, joue le script de la [fiche Lakeflow Connect](02-ingestion-acquisition/04-lakeflow-connect.md#postgresql--réplication-logique) : `wal_level = logical` (puis redémarrage), utilisateur `WITH REPLICATION`, publication, `REPLICA IDENTITY FULL` sur la table sans PK, slot `pgoutput`.
- Puis *Data Ingestion → PostgreSQL* : connexion UC, gateway, pipeline, destination, planning. Fais un `UPDATE` et un `DELETE` dans PostgreSQL → 👀 propagés à la streaming table au run suivant.
- **En fin de lab**, supprime gateway et pipeline, puis le slot (`pg_drop_replication_slot`) : un slot orphelin fait grossir le WAL (à surveiller dans `pg_replication_slots`).

**9. Clean Rooms** (Premium, **2 metastores différents**, donc 2 régions ou 2 comptes ; non disponible en Free Edition) : *Catalog Explorer → Clean Rooms → Create*. Ajoute une table, invite le 2e metastore via son sharing identifier, dépose un notebook d'intersection, fais-le approuver par l'autre partie, exécute-le, puis lis l'output table depuis l'autre workspace. Souvent hors de portée : fais au minimum le tour de la doc et de l'UI.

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

**C.** Les clean rooms suivent un modèle « no trust » : **tout notebook doit être approuvé** par tous les collaborateurs **sauf celui qui l'a déposé**, y compris le notebook du créateur. Les output tables sont en **lecture seule** et conservées **30 jours**.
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
- **Bus de messages** : https://docs.databricks.com/aws/en/connect/streaming/kafka (options Kafka, schéma `key`/`value` binaire, écriture) ; https://docs.databricks.com/aws/en/sql/language-manual/functions/read_kafka (`read_kafka` en batch et en streaming, DBR 13.3 LTS+) ; https://docs.databricks.com/aws/en/connect/streaming/kafka/authentication (`databricks.serviceCredential` (DBR 16.1+), SASL/SSL, classes `kafkashaded`) ; https://learn.microsoft.com/en-us/azure/databricks/connect/streaming/kafka/authentication (Event Hubs avec service credential UC, port 9093, OAUTHBEARER) ; https://docs.databricks.com/aws/en/spark/api-options (défauts `startingOffsets`, `failOnDataLoss`, Kinesis `initialPosition`/`consumerMode`, Pub/Sub, `serviceCredential`) ; https://docs.databricks.com/aws/en/connect/streaming/kinesis (`streamName`/`streamARN`, EFO, `availableNow`) ; https://docs.databricks.com/aws/en/connect/streaming/pub-sub (options requises, schéma, doublons, création de souscription)
- **Formats et Auto Loader** : https://docs.databricks.com/aws/en/query/formats/binary (`binaryFile`, colonnes, `pathGlobFilter`, `recursiveFileLookup`) ; https://docs.databricks.com/aws/en/structured-streaming/delta-lake (source Delta, `skipChangeCommits`, `ignoreChanges` déprécié, limites de débit) ; https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/file-detection-modes (directory listing (défaut) vs file notification avec file events) ; https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/file-events-explained (`useManagedFileEvents`, DBR 14.3+, cache 7 jours) ; https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/options (`includeExistingFiles`, `maxFilesPerTrigger`, `cleanSource`, `allowOverwrites`)
- **CDC et Iceberg** : https://docs.databricks.com/aws/en/ldp/cdc (AUTO CDC, FROM SNAPSHOT (SQL + Python), bitemporal, prérequis) ; https://docs.databricks.com/aws/en/ldp/managed-iceberg (tables Iceberg de pipeline (Beta), MV (Public Preview), pas d'AUTO CDC, pas de partitions, v3 par défaut) ; https://docs.databricks.com/aws/en/external-access/external-for-pipelines (Iceberg reads sur streaming tables/MV (IcebergCompatV3, DBR 17.3+, `EXTERNAL USE SCHEMA`)) ; https://docs.databricks.com/aws/en/delta/uniform (Iceberg reads (UniForm), IcebergCompatV2 impossible sur ST/MV, deletion vectors) ; https://docs.databricks.com/aws/en/iceberg/ (tables Iceberg managées vs étrangères, API Iceberg REST, credential vending)
- **Lakeflow Connect** : https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/cdc-overview (gateway classique continue, staging 30 jours, pipeline serverless) ; https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/sql-server-overview (gateway vs integrated CDC, 250 tables) ; https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/sql-server-source-setup (CT vs CDC, versions, script d'objets utilitaires) ; https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/mysql (integrated CDC, gateway-based fermé aux nouveaux clients) ; https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/mysql-source-setup (binlog ROW/FULL, versions, RDS Proxy non supporté) ; https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/mysql-privileges (`REPLICATION SLAVE`, `REPLICATION CLIENT`, `SELECT`) ; https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/postgresql (Public Preview, limites) ; https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/postgresql-source-setup (`wal_level`, slots, publications, replica identity, `pgoutput`)
- **OpenSharing** : https://docs.databricks.com/aws/en/opensharing/ (OpenSharing, D2D vs D2O, objets partageables, egress) ; https://docs.databricks.com/aws/en/opensharing/grant-access (privilèges de grant, `SELECT` seul privilège) ; https://docs.databricks.com/aws/en/opensharing/create-recipient-token (recipient token, activation, durée, rotation, expiration 25/02/2027)
- **Clean Rooms** : https://docs.databricks.com/aws/en/clean-rooms/ (prérequis, 10 collaborateurs, approbation des notebooks, output tables 30 jours, audit) ; https://docs.databricks.com/aws/en/clean-rooms/create-clean-room (cloud = celui du workspace créateur, région au choix, Catalog Explorer, `MODIFY CLEAN ROOM`, `EXECUTE CLEAN ROOM TASK`, sharing identifier)
- **Federation** : https://docs.databricks.com/aws/en/query-federation/ (query vs catalog federation, sources, recommandation Lakeflow Connect) ; https://docs.databricks.com/aws/en/query-federation/postgresql (prérequis compute, privilèges, syntaxe, pushdowns) ; https://docs.databricks.com/aws/en/query-federation/catalog-federation (accès direct au stockage, `REFRESH FOREIGN`)
- **Free Edition** : https://docs.databricks.com/aws/en/getting-started/free-edition-limitations (Clean Rooms et connecteurs CDC non supportés en Free Edition)
