# Formats de données et de tables — Databricks DE Professional
> Fiche détaillée du sujet « Formats » de la mind map de [02 — Data Ingestion & Acquisition](../02-ingestion-acquisition.md). Section(s) du guide officiel : **Section 2 — Data Ingestion & Acquisition** (« *Develop data ingestion pipelines to ingest a variety of data formats, including Delta Lake, Parquet, JSON, Iceberg, CSV, and Binary from diverse sources such as message buses (Kafka, Kinesis, Pub/Sub) and cloud storage* »).

## L'essentiel en 5 lignes
- **Delta comme source streaming = append only** : un `UPDATE`, `DELETE`, `MERGE` ou `OVERWRITE` sur la source fait échouer le stream ; `skipChangeCommits` **ignore** ces commits, `ignoreChanges` est **déprécié** ; débit : `maxFilesPerTrigger` = **1 000** par défaut, `maxBytesPerTrigger` non défini.
- **Change Data Feed** pour propager inserts, updates **et** deletes : `readChangeFeed = true`, colonnes `_change_type` (`insert`, `update_preimage`, `update_postimage`, `delete`), `_commit_version`, `_commit_timestamp` ; *legacy* CDF via `delta.enableChangeDataFeed = true`, **CDF automatique** en DBR **19+** sur tables UC avec row tracking.
- **`binaryFile` = une ligne par fichier** : `path`, `modificationTime`, `length`, `content` (+ partitions) ; `pathGlobFilter`, `recursiveFileLookup` ; puis écrire en Delta.
- **Iceberg n'est pas un format de fichiers** pour `cloudFiles` / `COPY INTO` : on lit des **tables** Iceberg (managées UC, étrangères via catalog federation) ; exposition aux moteurs externes par l'**API Iceberg REST Catalog** d'UC (`EXTERNAL USE SCHEMA` + `SELECT`, client 1.9.2+).
- **Auto Loader** : directory listing **par défaut**, **file events** recommandé (`cloudFiles.useManagedFileEvents`, DBR 14.3 LTS+, automatique *if available* en DBR 18.1+) ; `includeExistingFiles = true`, `cleanSource = OFF` (DBR 16.4+), `allowOverwrites = false`.

## Panorama des formats du guide
| Format | Lecture type | Points clés niveau Pro |
|---|---|---|
| **Delta** | `spark.readStream.table("t")` | Source streaming native, append only, CDF pour les changements |
| **Parquet** | `cloudFiles.format = parquet`, `read_files(..., format => 'parquet')` | Types encodés dans le fichier ; inférence bon marché ; `CONVERT TO DELTA` en place |
| **JSON** | `cloudFiles.format = json` | Tout en `STRING` sans `cloudFiles.inferColumnTypes = true` ; `_rescued_data` ; ingestion en **VARIANT** (`singleVariantColumn`) |
| **CSV** | `header`, `sep`/`delimiter`, `schemaHints` | `header` = `false` par défaut ; fournir un schéma ; `mode` = `PERMISSIVE` |
| **Binary** | `format("binaryFile")` | Une ligne par fichier, contenu brut en `BinaryType` |
| **Iceberg** | `spark.read.table("cat.sch.t")` | Format de **table**, pas de fichiers ; managé UC ou étranger |
| Avro, ORC, XML, text | `cloudFiles.format` | Aussi supportés par Auto Loader |

Valeurs autorisées de `cloudFiles.format` : `avro`, `binaryFile`, `csv`, `json`, `orc`, `parquet`, `text`, `xml`. **Pas `delta`, pas `iceberg`** : une table Delta se lit avec `readStream.table()`, une table Iceberg avec `read.table()`.

### JSON et CSV en production
| Option | Défaut | Effet |
|---|---|---|
| `cloudFiles.inferColumnTypes` | `false` | Sans elle, colonnes JSON/CSV inférées en `STRING` |
| `cloudFiles.schemaEvolutionMode` | `addNewColumns` sans schéma fourni, sinon `none` | Aussi `rescue`, `failOnNewColumns` |
| `cloudFiles.schemaLocation` | Aucun | Obligatoire pour inférer le schéma |
| `cloudFiles.schemaHints` | Aucun | Forcer des types (`"amount DECIMAL(10,2), address VARIANT"`) |
| `rescuedDataColumn` | `_rescued_data` inclus par défaut avec Auto Loader | Données qui ne collent pas au schéma |
| `multiLine` | `false` | Un document JSON / un enregistrement CSV sur plusieurs lignes |
| `mode` | `PERMISSIVE` | `DROPMALFORMED`, `FAILFAST` |
| `badRecordsPath` | Aucun | Non transactionnel (résultats incohérents possibles) |
| `header` (CSV) | `false` | Première ligne = noms de colonnes |
| `sep` / `delimiter` (CSV) | `,` | CSV uniquement |

### Ingestion en VARIANT
- **DBR 15.3+** pour JSON, **DBR 16.4+** pour XML et CSV.
- `singleVariantColumn` : tout l'enregistrement dans **une** colonne `VARIANT`. Pas d'évolution de schéma, et `rescuedDataColumn` **non supporté** dans ce mode. CSV : exige `header = true`.
- Enregistrements limités à **16 MB** ; en `PERMISSIVE`, un enregistrement trop gros va dans la colonne de corrupt record. Un enregistrement mal formé ne peut pas être encodé en VARIANT.

```python
(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "json")
   .option("singleVariantColumn", "raw")            # colonne VARIANT unique
   .load("/Volumes/main/raw/landing/events/")
   .writeStream.option("checkpointLocation", "/Volumes/main/raw/_meta/ck_events")
   .trigger(availableNow=True)
   .toTable("main.bronze.events_variant"))
```
Requête ensuite : `raw:order_id::int`, `variant_get(raw, '$.amount', 'decimal(10,2)')` (détails : [03 — VARIANT](../03-data-manipulation/04-variant.md)).

## Delta skipChangeCommits
### Delta comme source streaming
- Par défaut le stream démarre sur la **dernière version** de la table, avec un **snapshot initial** de la table à ce moment-là.
- Structured Streaming « *only accepts append inputs and throws an exception* » si la source subit `UPDATE`, `DELETE`, `MERGE INTO` ou `OVERWRITE`.
- Le schéma lu est toujours le **dernier** schéma de la table : un changement de schéma après le démarrage fait échouer la requête (un redémarrage suffit le plus souvent).

### Les options qui gèrent les modifications
| Option | Comportement | Statut |
|---|---|---|
| `skipChangeCommits = true` | Ignore entièrement les commits qui **modifient ou suppriment** des lignes existantes ; ne traite que les appends | **Recommandé** quand on n'utilise pas le CDF |
| `ignoreChanges` | Réémettait les fichiers réécrits (doublons possibles) | **Déprécié**, remplacé par `skipChangeCommits` |
| `ignoreDeletes` | Ne gère que les suppressions **aux frontières de partition** (drop de partitions entières) | Legacy |

```python
silver = (spark.readStream
            .option("skipChangeCommits", "true")     # ignore UPDATE/DELETE/MERGE/OVERWRITE
            .table("main.bronze.orders"))
```
- Les changements ignorés doivent être **propagés autrement** (CDF, recalcul, MV). On peut activer l'option temporairement pour sauter une correction ponctuelle, puis la retirer.
- Cas typique : purge RGPD dans bronze (`DELETE`) sans vouloir casser le stream silver ; mais silver garde alors les lignes purgées. Si silver doit refléter la purge, il faut le **CDF** (voir [06 — Purge RGPD](../06-security-compliance/06-purge-rgpd.md)).

### Point de départ et débit
| Option | Défaut | À retenir |
|---|---|---|
| `startingVersion` | Dernière version + snapshot | Changements commités **à partir de** cette version ; `latest` = seulement les nouveaux ; échec si la version n'existe plus |
| `startingTimestamp` | Idem | Timestamp ou date ; antérieur à tous les commits = départ au plus ancien |
| `maxFilesPerTrigger` | **1 000** | Fichiers par micro-batch |
| `maxBytesPerTrigger` | Non défini | Plafond **souple** ; avec les deux, le premier atteint gagne |
| `withEventTimeOrder` | Désactivé | Snapshot initial découpé par event time (DBR **11.3 LTS+**) |

- `startingVersion` **ou** `startingTimestamp`, **jamais les deux**. Ces options ne valent que pour une **nouvelle** requête : ignorées une fois la progression dans le checkpoint.
- `withEventTimeOrder` : sans lui, le snapshot initial est traité par date de modification des fichiers ; avec un watermark, des lignes peuvent être jugées en retard et **perdues**. Non modifiable pendant le snapshot initial ; non supporté avec plusieurs sources Delta dans une requête à watermark.

### Rétention et erreurs de production
- Le stream doit tourner au moins une fois dans la fenêtre de rétention : **7 jours** pour les fichiers supprimés par `VACUUM`, **30 jours** pour le journal (`logRetentionDuration`).
- En retard au-delà : `DELTA_FILE_NOT_FOUND_DETAILED`, **full refresh** nécessaire. Ne pas contourner avec `spark.sql.files.ignoreMissingFiles = true` (« *silently produces incorrect results* »).
- DBR **12.2 LTS et moins** : impossible de streamer une table avec column mapping ayant subi un renommage ou un drop de colonne.

### Delta comme cible (rappel)
- Mode **append** par défaut ; `complete` remplace la table à chaque batch. Exactly-once via le journal de transactions.
- Écritures idempotentes en `foreachBatch` : options `txnAppId` (chaîne unique) + `txnVersion` (croissant). Nouveau checkpoint → **nouveau `txnAppId`** (les batch IDs repartent à 0).
- Une écriture streaming **par cible** plutôt que plusieurs cibles dans un `foreachBatch` (sérialisation). Détails état et checkpoints : [01 — Streaming et état](../01-code-python-sql/09-streaming-etat.md).

## CDF readChangeFeed
### Activer
| Mode | Activation | Prérequis |
|---|---|---|
| **Legacy CDF** | `delta.enableChangeDataFeed = true` (`CREATE TABLE ... TBLPROPERTIES` ou `ALTER TABLE ... SET TBLPROPERTIES`) | Ne capture que les changements **après** l'activation |
| **CDF automatique** | Rien à faire | DBR **19+**, table UC : Delta managée avec row tracking, **Iceberg v3 managée**, ou Delta externe avec row tracking |

```sql
ALTER TABLE main.bronze.customers SET TBLPROPERTIES (delta.enableChangeDataFeed = true);
SELECT * FROM table_changes('main.bronze.customers', 5);          -- depuis la version 5 incluse
SELECT * FROM table_changes('main.bronze.customers', 5, 8);       -- bornes incluses
```

### Lire
```python
# Batch
changes = (spark.read.option("readChangeFeed", "true")
             .option("startingVersion", 5).option("endingVersion", 8)
             .table("main.bronze.customers"))

# Streaming : 1er run = snapshot courant en "insert", puis les changements
cdf = (spark.readStream.option("readChangeFeed", "true")
         .table("main.bronze.customers"))
```
| Colonne | Contenu |
|---|---|
| `_change_type` | `insert`, `update_preimage` (avant), `update_postimage` (après), `delete` |
| `_commit_version` | Version Delta du changement |
| `_commit_timestamp` | Horodatage du commit |

- Bornes de version **incluses** ; timestamps au format `yyyy-MM-dd[ HH:mm:ss[.SSS]]`. Lire une version antérieure à l'activation = erreur. Version au-delà de la dernière : erreur `timestampGreaterThanLatestCommit` par défaut (tolérance activable en DBR 11.3 LTS+).
- Un même commit reste dans un même micro-batch (sauf overwrite). `maxFilesPerTrigger` / `maxBytesPerTrigger` s'appliquent.
- Doc : « *Databricks recommends streaming from the CDC feed of a Delta Lake table rather than directly from the table whenever possible.* »

### Limites à connaître
- Pas de lecture CDF sur un intervalle qui contient un changement de schéma **non additif** (renommage, drop, changement de type ou de nullabilité).
- Rétention : les données CDF sont **transitoires** ; en legacy, `VACUUM` supprime les fichiers de changements. Pour un historique permanent, copier le flux dans une autre table.
- Inserts purs et suppressions de partitions entières ne produisent pas de fichiers de changements : le CDF est calculé depuis le journal. Coût legacy : « *small increase in storage costs* ».
- CDF automatique : non lisible par les clients Iceberg externes ; échoue sur une table avec row filter / column mask (`DELTA_READ_TIME_CDC_NOT_SUPPORTED_FOR_TABLES_WITH_ACCESS_POLICIES`) sauf exemption ABAC.
- Une table dont le schéma contient déjà des colonnes `_change_type`, `_commit_version`… ne peut pas utiliser le CDF : les renommer.

### CDF + AUTO CDC (pattern bronze → silver)
```python
from pyspark import pipelines as dp
from pyspark.sql.functions import expr

@dp.temporary_view
def customers_cdf():
    return (spark.readStream.option("readChangeFeed", "true")
              .table("main.bronze.customers")
              .filter("_change_type != 'update_preimage'"))   # garder l'état après update

dp.create_streaming_table("silver_customers")
dp.create_auto_cdc_flow(
    target="silver_customers", source="customers_cdf", keys=["id"],
    sequence_by="_commit_version",
    apply_as_deletes=expr("_change_type = 'delete'"),
    except_column_list=["_change_type", "_commit_version", "_commit_timestamp"],
    stored_as_scd_type=1)
```
- On filtre `update_preimage` pour ne garder que l'état final. La logique AUTO CDC complète est dans [03 — CDC pipelines](03-cdc-pipelines.md).

## binaryFile une ligne
- Source `binaryFile` : **chaque fichier devient un enregistrement**, sans configuration supplémentaire.

| Colonne | Type | Contenu |
|---|---|---|
| `path` | `StringType` | Chemin du fichier |
| `modificationTime` | `TimestampType` | Date de modification (valeur par défaut si le FS ne la fournit pas) |
| `length` | `LongType` | Taille en octets |
| `content` | `BinaryType` | Contenu brut |
| *partitions* | — | Colonnes de partition découvertes (`date=2026-12-01`) |

| Option | Effet |
|---|---|
| `pathGlobFilter` | Ne charge que les fichiers dont le nom correspond (`*.pdf`), **en gardant** la découverte de partitions |
| `recursiveFileLookup = true` | Parcourt tous les sous-dossiers, même hors schéma de partition, mais **désactive** la découverte de partitions |
| `mimeType = "image/*"` | Force l'aperçu image dans `display` (bmp, gif, jpeg, png) |

```python
docs = (spark.read.format("binaryFile")
          .option("pathGlobFilter", "*.pdf")
          .option("recursiveFileLookup", "true")
          .load("/Volumes/main/raw/contracts"))
docs.write.format("delta").saveAsTable("main.bronze.contracts_bin")   # recommandé pour relire vite
```
```sql
SELECT path, length FROM read_files('/Volumes/main/raw/contracts',
       format => 'binaryFile', pathGlobFilter => '*.pdf');
```
```python
# Incrémental : Auto Loader accepte cloudFiles.format = binaryFile
(spark.readStream.format("cloudFiles").option("cloudFiles.format", "binaryFile")
   .option("pathGlobFilter", "*.pdf").load("/Volumes/main/raw/contracts")
   .writeStream.option("checkpointLocation", "/Volumes/main/raw/_meta/ck_pdf")
   .trigger(availableNow=True).toTable("main.bronze.contracts_bin"))
```
- **Pas d'écriture** au format `binaryFile` : on écrit le DataFrame en Delta. Pour largeur/hauteur/canaux d'images : source `image` (autre page).
- Cas d'usage Pro : PDF à passer ensuite à `ai_parse_document` ou à un pipeline RAG (voir [03 — Fonctions IA](../03-data-manipulation/05-fonctions-ia.md)), images pour du ML.

## Iceberg REST catalog
### Trois façons d'avoir de l'Iceberg dans UC
| Type | Métadonnées gérées par | Databricks | Clients externes |
|---|---|---|---|
| **Iceberg managée** (UC) | Unity Catalog ; maintenance auto (predictive optimization : `OPTIMIZE`, expiration de snapshots) | Lecture + écriture, DBR **16.4 LTS+** | **Lecture + écriture** via l'API **Iceberg REST Catalog**, avec **credential vending** |
| **Iceberg étrangère** | Glue, Hive metastore, Snowflake Horizon… (catalog federation) | **Lecture seule** | Leur propre catalogue |
| **Delta + Iceberg reads** (UniForm) | Delta ; métadonnées Iceberg générées **en asynchrone** après chaque commit | Lecture + écriture en Delta | **Lecture seule** |

```sql
CREATE TABLE main.gold.orders_ice (id BIGINT, amount DECIMAL(10,2), dt DATE)
USING ICEBERG CLUSTER BY (dt);                       -- liquid clustering plutôt que partitions
```

### Accès depuis un moteur externe (Trino, Spark OSS, Snowflake…)
- Le lecteur externe a besoin de **`EXTERNAL USE SCHEMA`** sur le schéma **et** `SELECT` sur la table. `EXTERNAL USE SCHEMA` n'est **pas** inclus dans `ALL PRIVILEGES` et seul le **propriétaire du catalogue** peut l'accorder.
- Credential vending : UC fournit des identifiants temporaires vers le stockage ; non supporté sur les workspaces en *default storage*.
- Client Iceberg recommandé : **1.9.2+**.

### Contraintes Iceberg managé
- Parquet uniquement. Iceberg **v3** = deletion vectors, `VARIANT`, row lineage ; **pas** de position/equality deletes v2. Clients externes qui font `DELETE`/`UPDATE`/`MERGE` sur une v3 : copy-on-write ou deletion vectors.
- Évolution de partition seulement depuis un moteur externe, pas de transforms `years()`/`bucket()` via Databricks SQL, pas de sort orders : **liquid clustering** recommandé.
- MV Iceberg managées : **Public Preview**, lecture seule pour les clients externes ; métadonnées à resynchroniser par `REPAIR TABLE <mv> SYNC METADATA`.

### Iceberg reads (UniForm) sur une table Delta
```sql
ALTER TABLE main.gold.sales SET TBLPROPERTIES (
  'delta.columnMapping.mode' = 'name',
  'delta.enableIcebergCompatV2' = 'true',
  'delta.universalFormat.enabledFormats' = 'iceberg');
```
- Prérequis : table UC, column mapping, `minReaderVersion` ≥ 2, `minWriterVersion` ≥ 7, écritures en DBR **14.3 LTS+**. Parquet compressé en **Zstandard**.
- `IcebergCompatV2` **incompatible avec les deletion vectors** (sinon `REORG TABLE ... APPLY (UPGRADE UNIFORM(ICEBERG_COMPAT_VERSION=2))`), et **impossible sur MV / streaming tables** : pour les objets de pipeline il faut `IcebergCompatV3` (voir [03 — CDC pipelines](03-cdc-pipelines.md)).
- Métadonnées en retard (cluster tué, job échoué) : `MSCK REPAIR TABLE <t> SYNC METADATA` (« *not necessary under normal conditions* »). Table accédée **par nom** pour déclencher la génération.
- Le CDF legacy marche côté Delta, pas côté Iceberg.
- Modélisation (choix Delta vs Iceberg, layout) : [09 — Iceberg](../09-data-modeling/04-iceberg.md).

## Fichiers en stockage cloud : Auto Loader au niveau Pro
Bases (schema location, rescue, `availableNow`) : [fiche Associate Auto Loader](../../../01-databricks-de-associate/topics/02-ingestion-loading/03-auto-loader.md).

### Modes de détection
| Mode | Activation | À retenir |
|---|---|---|
| **Directory listing** | **Défaut** | Liste le répertoire à chaque micro-batch ; volumes UC en DBR 13.3 LTS+ |
| **File notification avec file events** (recommandé) | `cloudFiles.useManagedFileEvents = true` (DBR **14.3 LTS+**) ; utilisé automatiquement quand disponible en DBR **18.1+** | External location UC avec **file events activés** ; une seule file partagée par tous les consommateurs (Auto Loader, triggers) ; pas de permission cloud en plus pour le stream |
| File notification classique | `cloudFiles.useNotifications = true` | Une file **par stream** ; droits élevés dans le cloud ; limites : 100 par bucket S3 / GCS, 500 par compte de stockage Azure |

- **Changer de mode entre deux redémarrages** avec le **même checkpoint** : exactly-once conservé. Migrer d'une external location ou d'un montage DBFS vers un volume UC : idem.
- L'**ordre** de découverte n'est garanti dans aucun mode.
- File events : cache des fichiers récents ; lancer le stream **au moins tous les 7 jours**, sinon listing complet de resynchronisation. Le **premier run fait toujours un listing complet**, même avec `includeExistingFiles = false`.
- Avec file events, options **non supportées** : `useNotifications`, `useIncremental`, `cloudFiles.backfillInterval`, `cloudFiles.fetchParallelism`, `cloudFiles.pathRewrites`, `resourceTags` (le backfill est géré par Databricks). File events **non supportés sur Azure Blob Storage**.

### Options de production
| Option | Défaut | Effet |
|---|---|---|
| `cloudFiles.includeExistingFiles` | `true` | Lu **une seule fois** au premier démarrage |
| `cloudFiles.maxFilesPerTrigger` | **1 000** | Configuré dynamiquement en DBR 18.0+ |
| `cloudFiles.maxBytesPerTrigger` | Aucun | Plafond souple (`10g`) |
| `cloudFiles.cleanSource` | `OFF` | `DELETE` ou `MOVE` (DBR **16.4+**) après `cleanSource.retentionDuration` (**30 days**) ; `cleanSource.moveDestination` = chemin cloud ou volume |
| `cloudFiles.allowOverwrites` | `false` | Fichier réécrit sous le même nom **non** retraité |
| `cloudFiles.backfillInterval` | Aucun | Listing périodique (mode classique seulement) |
| `cloudFiles.maxFileAge` | Aucun | 90 jours suggérés ; trop agressif = doublons ou fichiers ratés |
| `cloudFiles.useIncrementalListing` | `false` en DBR 17.3+ | **Déprécié** : passer aux file events |
| `modifiedAfter` / `modifiedBefore`, `pathGlobFilter` | Aucun | Filtrer par date / par nom |

```python
(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "csv").option("header", "true")
   .option("cloudFiles.schemaLocation", "/Volumes/main/raw/_meta/schema_orders")
   .option("cloudFiles.useManagedFileEvents", "true")
   .option("cloudFiles.cleanSource", "MOVE")
   .option("cloudFiles.cleanSource.moveDestination", "/Volumes/main/raw/archive/orders")
   .load("/Volumes/main/raw/landing/orders")
   .writeStream.option("checkpointLocation", "/Volumes/main/raw/_meta/ck_orders")
   .trigger(availableNow=True)
   .toTable("main.bronze.orders"))
```
- Pattern recommandé : **file arrival trigger** de job + `availableNow` (exactly-once, pas de cluster permanent) ; triggers : [01 — Jobs](../01-code-python-sql/06-jobs.md).

## Tableaux de comparaison / de décision
| Besoin | Réponse |
|---|---|
| Stream sur une table Delta qui reçoit des corrections, silver n'a pas à les refléter | `skipChangeCommits = true` |
| Silver doit refléter updates **et** deletes de bronze | CDF (`readChangeFeed`) + AUTO CDC ou `MERGE` en `foreachBatch` |
| Rejouer depuis une version précise | `startingVersion` (nouveau checkpoint) |
| Millions de PDF à indexer | `binaryFile` / Auto Loader `binaryFile` + `pathGlobFilter`, puis Delta |
| JSON à formes très variables | `singleVariantColumn` (VARIANT) ou `schemaEvolutionMode = rescue` |
| Lire une table Glue Iceberg sans copie | Catalog federation (table Iceberg étrangère, lecture seule) |
| Trino doit **écrire** dans une table du lakehouse | Table **Iceberg managée** UC via Iceberg REST |
| Trino doit seulement **lire** une table Delta existante | Iceberg reads (UniForm) + `EXTERNAL USE SCHEMA` |
| Bucket énorme, listing lent | File events (`useManagedFileEvents`), même checkpoint |

| | `skipChangeCommits` | CDF (`readChangeFeed`) |
|---|---|---|
| Updates/deletes source | Ignorés | Émis comme lignes de changement |
| Prérequis table | Aucun | `enableChangeDataFeed` (legacy) ou CDF automatique |
| Aval | Append simple | AUTO CDC / `MERGE` |
| Coût | Nul | Petit surcoût de stockage (legacy) |

## Pièges d'examen
- **`ignoreChanges = true`** proposé comme solution moderne : déprécié, remplacé par `skipChangeCommits`.
- **`skipChangeCommits` pour propager des deletes RGPD** : il les **ignore** ; il faut le CDF.
- **`startingVersion` + `startingTimestamp`** ensemble, ou changés sur un checkpoint existant : interdit / sans effet.
- **`cloudFiles.format = "delta"`** ou **`FILEFORMAT = ICEBERG`** : n'existent pas ; Delta se lit par `readStream.table`, Iceberg comme table.
- **Croire que `recursiveFileLookup` garde les colonnes de partition** : il désactive la découverte de partitions ; `pathGlobFilter` la conserve.
- **`binaryFile` vu comme un format d'écriture** : on écrit en Delta.
- **Iceberg reads `IcebergCompatV2` sur une MV, une streaming table ou une table avec deletion vectors** : refusé.
- **Client externe sans `EXTERNAL USE SCHEMA`** : `SELECT` seul ne suffit pas pour l'accès Iceberg REST ; et `ALL PRIVILEGES` ne l'inclut pas.
- **Lire un CDF sur un intervalle avec renommage de colonne** : échec (changement non additif).
- **Stream Auto Loader lancé tous les 15 jours en file events** : cache de 7 jours expiré, retour à un listing complet.

## Questions flash
1. Que se passe-t-il quand on fait un `MERGE` sur la table Delta source d'un stream sans option ?
<details><summary>Réponse</summary>

Le stream échoue : la source Delta n'accepte que des appends. Solutions : `skipChangeCommits = true` (ignorer) ou CDF (propager).
</details>

2. Défauts de `maxFilesPerTrigger` et `maxBytesPerTrigger` pour une source Delta ?
<details><summary>Réponse</summary>

**1 000** fichiers ; `maxBytesPerTrigger` non défini (plafond souple quand on le fixe). Avec les deux, le premier atteint s'applique.
</details>

3. Les quatre valeurs de `_change_type` ?
<details><summary>Réponse</summary>

`insert`, `update_preimage`, `update_postimage`, `delete`.
</details>

4. Quand le CDF est-il disponible sans `delta.enableChangeDataFeed` ?
<details><summary>Réponse</summary>

Avec le **CDF automatique** : DBR 19+, table UC Delta managée avec row tracking, Iceberg v3 managée, ou Delta externe avec row tracking.
</details>

5. Colonnes produites par `binaryFile` ?
<details><summary>Réponse</summary>

`path`, `modificationTime`, `length`, `content` (+ colonnes de partition).
</details>

6. Différence entre `pathGlobFilter` et `recursiveFileLookup` vis-à-vis des partitions ?
<details><summary>Réponse</summary>

`pathGlobFilter` filtre par nom et **garde** la découverte de partitions ; `recursiveFileLookup` parcourt tous les sous-dossiers et **désactive** la découverte de partitions.
</details>

7. Quels privilèges pour qu'un moteur externe lise une table UC via Iceberg REST ?
<details><summary>Réponse</summary>

`EXTERNAL USE SCHEMA` sur le schéma (accordé par le propriétaire du catalogue, hors `ALL PRIVILEGES`) et `SELECT` sur la table (plus les `USE` habituels).
</details>

8. Un client externe peut-il écrire dans une table Delta exposée par Iceberg reads ?
<details><summary>Réponse</summary>

Non : « *Iceberg client support is read-only* ». Pour des écritures externes, utiliser une table **Iceberg managée** UC.
</details>

9. Mode de détection par défaut d'Auto Loader et mode recommandé ?
<details><summary>Réponse</summary>

Directory listing par défaut ; file notification **avec file events** recommandé (`cloudFiles.useManagedFileEvents = true`, DBR 14.3 LTS+, automatique si disponible en 18.1+).
</details>

10. À partir de quelle version DBR `cloudFiles.cleanSource` est-il disponible, et avec quelle rétention par défaut ?
<details><summary>Réponse</summary>

DBR **16.4+**, `cleanSource.retentionDuration` = **30 days** ; valeurs `OFF` (défaut), `DELETE`, `MOVE`.
</details>

## Sources
- https://docs.databricks.com/aws/en/structured-streaming/delta-lake — source Delta append only, `skipChangeCommits`, `ignoreChanges` déprécié, `startingVersion`, limites de débit, `withEventTimeOrder`, rétention 7/30 jours, `txnAppId`
- https://docs.databricks.com/aws/en/tables/features/change-data-feed — CDF legacy vs automatique (DBR 19+), colonnes, `table_changes`, limites
- https://docs.databricks.com/aws/en/query/formats/binary — `binaryFile`, colonnes, `pathGlobFilter`, `recursiveFileLookup`, `mimeType`
- https://docs.databricks.com/aws/en/spark/api-options — options Auto Loader (`cloudFiles.format`, `cleanSource` DBR 16.4+, `allowOverwrites`, `schemaEvolutionMode`…), options JSON/CSV
- https://docs.databricks.com/aws/en/ingestion/variant — ingestion VARIANT (DBR 15.3+ JSON, 16.4+ CSV/XML), `singleVariantColumn`, 16 MB
- https://docs.databricks.com/aws/en/iceberg/ — Iceberg managé vs étranger, DBR 16.4 LTS+, REST catalog lecture/écriture, credential vending, v3, client 1.9.2+
- https://docs.databricks.com/aws/en/delta/iceberg-reads — Iceberg reads (UniForm), prérequis, V2 vs deletion vectors, interdit sur ST/MV, lecture seule, `MSCK REPAIR TABLE ... SYNC METADATA`
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/access-control/privileges-reference — `EXTERNAL USE SCHEMA`
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/file-detection-modes — listing par défaut, changement de mode, support par stockage
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/file-notification-mode — file events (DBR 14.3 LTS+), options non supportées, limites des notifications classiques
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/file-events-explained — file events, cache 7 jours, file partagée
- https://docs.databricks.com/aws/en/connect/unity-catalog/cloud-storage/file-events-faq — usage automatique (`if_available`) en DBR 18.1+
