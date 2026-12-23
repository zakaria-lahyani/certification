# 2. Data Ingestion and Loading — 21 %
> Databricks DE Associate · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-02)

## Le principe
- **En une phrase :** ingérer, c'est copier une source dans des tables Delta UC en ne traitant que le nouveau, avec l'outil le plus managé qui couvre la source.
- **L'image à retenir :** chaque outil incrémental tient un **carnet de livraison** (checkpoint, liste des fichiers chargés, curseur). Avec le carnet, on ne livre que le nouveau ; sans carnet, on relit tout.
- **La question à se poser à l'examen :** « D'où viennent les données (fichiers, SaaS, base, bus, API) et combien ? » puis « Quelle est la couche la plus managée qui couvre ce cas ? »

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Salesforce, Workday, ServiceNow, « minimal code / maintenance » | **Connecteur managé Lakeflow Connect** (Databricks maintient l'API) |
| SQL Server, MySQL, PostgreSQL, « toutes les modifications, deletes compris » | **Connecteur managé CDC** (gateway + staging) |
| Base sans CDC, colonne `updated_at`, sync planifiée | **Connecteur query-based** (colonne curseur, dernier état) |
| Fichiers dans S3/ADLS/GCS, **millions**, schéma qui évolue, Python | **Auto Loader** (`cloudFiles`, exactly-once) |
| Ingestion de fichiers en **SQL** (équipe SQL only, milliers ou millions de fichiers) | **Streaming table + `STREAM read_files`** (Auto Loader dessous ; choix SQL recommandé par la doc) |
| `COPY INTO` **déjà en place**, ou recharger un fichier précis | **`COPY INTO`** (`FILES` + `force`) ; sinon, en SQL, la streaming table |
| Explorer un dossier, snapshot ponctuel | **`read_files` sans `STREAM`** ou CTAS (relit tout) |
| Kafka, Kinesis, faible latence, transformations sur mesure | **Structured Streaming / Lakeflow pipelines** (API standard : tu écris le code) |
| Kafka vers des streaming tables, « zéro code », aucune transformation sur mesure | **Connecteur managé Kafka** Lakeflow Connect (Beta) |
| Base sans connecteur, lecture en parallèle | **JDBC Spark** (4 options) ou **connexion JDBC UC** (gouvernée) |
| API HTTP maison | **Notebook REST → volume → Auto Loader**, planifié par Lakeflow Jobs |
| Source non couverte, outil déjà en place (Fivetran…) | **Partner Connect** / partenaire d'ingestion |
| « Interroger sans copier » | **Lakehouse Federation** (ce n'est pas de l'ingestion) |
| Un CSV sur le laptop, une seule fois | UI **Add data** (table) ou upload dans un volume |

Critères de l'examen : **volume** (milliers ou millions), **fréquence** (ponctuel, planifié, continu), **type de données** (structuré, JSON, binaire), **gouvernance UC** (tout atterrit dans des tables UC ; connection et external location sont des securables).

## Fiches détaillées par sujet
- [Modes d'ingestion](02-ingestion-loading/01-modes-ingestion.md) — batch complet, incrémental, Structured Streaming (triggers, checkpoints, Kafka), upload local one-shot
- [COPY INTO](02-ingestion-loading/02-copy-into.md) — syntaxe complète, idempotence, `force`, `mergeSchema`, `VALIDATE`, milliers de fichiers vs Auto Loader
- [Auto Loader](02-ingestion-loading/03-auto-loader.md) — options, inférence, schema hints, modes d'évolution, `_rescued_data`, listing vs file events, production
- [Ingestion en SQL : `read_files` et streaming tables](02-ingestion-loading/04-ingestion-sql-read-files.md) — options, `STREAM`, `SCHEDULE`, refresh, droits et limites
- [Lakeflow Connect](02-ingestion-loading/05-lakeflow-connect.md) — standard vs managé, connections UC, gateway et staging, query-based, SCD, Partner Connect, choix de la méthode
- [Ingestion depuis un notebook : JDBC, ODBC, REST](02-ingestion-loading/06-ingestion-notebook-jdbc-rest.md) — lecture JDBC parallèle, connexion JDBC UC, ODBC (`pyodbc`), REST vers un volume, secrets, Lakeflow Jobs
- [Données semi-structurées et non structurées](02-ingestion-loading/07-donnees-semi-structurees.md) — syntaxe `:`, `from_json`, `explode`, VARIANT, XML, CSV, `binaryFile`

## Ce qu'il faut maîtriser

### Vocabulaire : « standard » vs « managé » (ancien nom → nom actuel)
La doc actuelle a renommé la page « *Standard connectors in Lakeflow Connect* » en **« Ingest with SQL and Spark APIs »**.

| Terme de l'examen | Terme dans la doc actuelle | Qui maintient |
|---|---|---|
| **Connecteurs standard** | *SQL and Spark APIs* : Auto Loader, `read_files`, `COPY INTO`, SFTP, Kafka, Kinesis, Pub/Sub… | **Toi** (tu écris le pipeline) |
| **Connecteurs managés** | *Managed connectors* : SaaS, bases CDC, SharePoint, Google Drive, Kafka, RabbitMQ | **Databricks** (auth, CDC, retries, schéma, API) |

> **Kafka est dans les deux lignes, et ce n'est pas une erreur.** En **standard** (`readStream.format("kafka")`), tu écris le code : c'est le choix pour des transformations sur mesure ou une faible latence maîtrisée. En **managé** (connecteur Lakeflow Connect, Beta), Databricks fait tout jusqu'aux streaming tables : c'est le choix « zéro code ». Même logique pour une question : « sur mesure » → standard, « minimum de code » → managé.
| Connecteurs partenaires | *Ingestion partners* (Fivetran…, certains via Partner Connect) | Le partenaire |
| — | *Community* / *Custom connectors* | Communauté (sans SLA) ou toi |

- 3 couches, de la plus personnalisable à la plus automatisée : **Structured Streaming → Lakeflow pipelines (ex-DLT) → managed connectors**. Règle de la doc : commencer par la plus managée.
- **Partner Connect** : crée un compte d'essai chez le partenaire et provisionne un SQL warehouse, un service principal et un PAT. Exige Premium et un workspace admin. Détail : [fiche 05](02-ingestion-loading/05-lakeflow-connect.md).

### Modes d'ingestion et fichiers locaux

| Mode | Principe | Outils typiques |
|---|---|---|
| **Batch complet** | Relit toute la source à chaque run | `spark.read`, CTAS + `read_files`, `INSERT OVERWRITE` |
| **Incrémental** | Ne traite que le nouveau grâce à un état | `COPY INTO`, Auto Loader `availableNow`, streaming table, connecteur managé |
| **Streaming** | Traitement continu à faible latence | Auto Loader sans `availableNow`, Kafka, pipeline *continuous* |

- « Batch Auto Loader » = trigger `availableNow`. Ça n'a **rien à voir** avec le mode de détection des fichiers (listing ou notification).
- Upload local (UI *Add data*) = **one-shot**, pas un pipeline : table Delta managée (< 2 Go, 10 fichiers, pas de zip) ou fichiers bruts dans un volume (5 Go par fichier, `WRITE VOLUME`). Détail : [fiche 01](02-ingestion-loading/01-modes-ingestion.md).

### COPY INTO

```sql
CREATE TABLE IF NOT EXISTS main.bronze.orders;          -- table vide sans schéma, réservée à COPY INTO
COPY INTO main.bronze.orders
FROM '/Volumes/main/raw/landing/orders/'                -- ou abfss://, s3://, gs://
FILEFORMAT = JSON
FORMAT_OPTIONS ('mergeSchema' = 'true')                 -- le reader fusionne les schémas des fichiers
COPY_OPTIONS ('mergeSchema' = 'true');                  -- la table cible évolue
```
- **Idempotent** : un fichier déjà chargé est ignoré, même modifié. `COPY_OPTIONS ('force' = 'true')` le recharge (avec `FILES`, 1 000 max, exclusif avec `PATTERN`).
- `VALIDATE` contrôle sans écrire. Droits : `READ FILES` sur l'external location (ou `READ VOLUME`), `CREATE TABLE` sur le schéma.
- Milliers de fichiers → `COPY INTO` ; millions → Auto Loader ; utilisateurs SQL → streaming table recommandée. Détail : [fiche 02](02-ingestion-loading/02-copy-into.md).

### Auto Loader (`cloudFiles`)

```python
(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "json")                          # obligatoire
   .option("cloudFiles.schemaLocation", "/Volumes/main/raw/meta/orders")
   .option("cloudFiles.inferColumnTypes", "true")                # sinon tout en STRING (JSON/CSV/XML)
   .load("/Volumes/main/raw/landing/orders/")
 .writeStream
   .option("checkpointLocation", "/Volumes/main/raw/meta/orders")
   .option("mergeSchema", "true")
   .trigger(availableNow=True)                                   # batch : traite le nouveau puis s'arrête
   .toTable("main.bronze.orders"))
```
- Le **checkpoint** (RocksDB des fichiers découverts) donne l'exactly-once. Dans un Lakeflow pipeline, schéma et checkpoint sont gérés.
- **Évolution du schéma** : `addNewColumns` (défaut sans schéma) ajoute la colonne, échoue, puis repart au redémarrage ; `rescue` ne change jamais le schéma et range l'inattendu dans `_rescued_data` ; `failOnNewColumns` bloque jusqu'à correction ; `none` (défaut avec schéma) ignore.
- **Détection** : directory listing par défaut ; **file events** (`useManagedFileEvents`, external location) recommandés ; notifications classiques (`useNotifications`) = une file par stream et des droits cloud élevés.
- **Serverless** : seuls `availableNow` et `once` (déprécié) ; sans trigger → `INFINITE_STREAMING_TRIGGER_NOT_SUPPORTED`. Détail : [fiche 03](02-ingestion-loading/03-auto-loader.md).

### SQL : `read_files` et streaming tables

```sql
SELECT * FROM read_files('/Volumes/main/raw/landing/orders/', format => 'json');   -- batch : relit tout
CREATE OR REFRESH STREAMING TABLE main.bronze.orders_st
SCHEDULE EVERY 1 HOUR
AS SELECT *, _metadata.file_path AS src_file
   FROM STREAM read_files('/Volumes/main/raw/landing/orders/', format => 'json'); -- incrémental
```
- **`STREAM` est obligatoire** dans une streaming table : c'est lui qui fait passer `read_files` par Auto Loader.
- `read_files` infère les types par défaut (`inferColumnTypes = true`), à l'inverse d'Auto Loader Python. Le refresh tourne sur un pipeline serverless géré, pas sur le SQL warehouse. `REFRESH … FULL` retraite toute la source. Détail : [fiche 04](02-ingestion-loading/04-ingestion-sql-read-files.md).

### Message bus en API standard : Kafka
- `spark.readStream.format("kafka")` avec `kafka.bootstrap.servers` et **une seule** option parmi `subscribe`, `subscribePattern`, `assign`.
- `key` et `value` arrivent en **binaire** : `cast("string")` puis `from_json` (ou `parse_json` vers VARIANT).
- SQL : `read_kafka(bootstrapServers => …, subscribe => …)` fonctionne en batch ; en streaming (`STREAM read_kafka`), seulement dans un Lakeflow pipeline ou une streaming table. Détail : [fiche 01](02-ingestion-loading/01-modes-ingestion.md).

### Lakeflow Connect : connecteurs managés
- Briques : **connection UC** (`CREATE CONNECTION` sur le metastore, puis `USE CONNECTION`) → **ingestion pipeline** serverless → **streaming tables** UC. Chaque planning crée un job.
- Bases CDC : **gateway** continue sur compute classique + **staging** (volume purgé à 30 jours). Query-based : pas de gateway, **colonne curseur**, dernier état seulement.
- Historique : **SCD type 1 par défaut**, SCD type 2 en option (`__START_AT`, `__END_AT`). Pas de logique de transformation sur mesure dans le connecteur. Détail : [fiche 05](02-ingestion-loading/05-lakeflow-connect.md).

### Notebook : JDBC, ODBC, REST (orchestré par Lakeflow Jobs)
- **JDBC** : mono-thread par défaut ; parallèle avec `partitionColumn` + `lowerBound` + `upperBound` + `numPartitions` (les bornes ne filtrent pas). `fetchsize` réduit les allers-retours sans paralléliser.
- **Connexion JDBC UC** (`TYPE JDBCENVIRONMENT`) : identifiants portés par la connexion, l'utilisateur a `USE CONNECTION` (+ `READ VOLUME` pour le driver) et lit via `databricks.connection` ou `remote_query`.
- **ODBC** : `pyodbc` + driver ODBC natif installé par init script (compute classique, pas de serverless). Le code tourne sur le **driver** : non distribué, petits volumes seulement. Dans l'autre sens, le driver ODBC Databricks sert aux outils externes qui interrogent un SQL warehouse.
- **REST** : token dans un secret, JSON brut écrit dans un **volume UC**, puis Auto Loader `availableNow`. Tout se planifie dans une tâche Lakeflow Jobs. Détail : [fiche 06](02-ingestion-loading/06-ingestion-notebook-jdbc-rest.md).

### Semi-structuré et non structuré
- JSON en STRING : `raw:a.b`, `raw:items[0].sku`, `raw:items[*].qty` renvoient des **STRING** (cast avec `::`). `from_json` donne des types, `explode` une ligne par élément.
- **VARIANT** : `parse_json`, ingestion avec `singleVariantColumn` (pas de `_rescued_data`), champs sensibles à la casse, pas de clé de clustering.
- Non structuré : `binaryFile` = une ligne par fichier (`path`, `modificationTime`, `length`, `content`). Détail : [fiche 07](02-ingestion-loading/07-donnees-semi-structurees.md).

### Logs d'audit (question officielle)
- Livrés en **JSON**, en général **moins de 15 min** après l'événement. Une livraison ultérieure **peut écraser** un fichier : avec Auto Loader, `cloudFiles.allowOverwrites = true`.

## Mind map
```mermaid
mindmap
  root((Ingestion))
    Modes
      Batch complet relit tout
      Incremental avec un etat
      Streaming continu
      Upload local one shot
    COPY INTO
      Idempotent
      force pour recharger
      mergeSchema dans COPY_OPTIONS
      Milliers de fichiers
    Auto Loader
      cloudFiles et checkpoint
      Evolution Add Rescue Fail None
      Listing defaut ou file events
      availableNow pour le batch
    SQL
      read_files relit tout
      STREAM read_files incremental
      Streaming table planifiee
    Lakeflow Connect
      Standard SQL et Spark APIs
      Manage SaaS CDC fichiers
      Connection UC
      Gateway pour les bases CDC
      Query based et curseur
    Notebook
      JDBC partitionColumn et bornes
      Connexion JDBC UC
      ODBC sur le driver
      REST vers un volume
      Secrets et Lakeflow Jobs
    Semi structure
      Syntaxe deux points
      from_json et explode
      VARIANT
      binaryFile
```

## Cheat codes
- **« Mille → COPY, Million → Loader ».**
  La règle de la doc : `COPY INTO` pour des milliers de fichiers dans le temps, Auto Loader pour des millions.
- **« COPY a une mémoire d'éléphant ».**
  Un fichier déjà chargé est ignoré même modifié ; seul `force = true` lui fait oublier.
- **« Format lit, Copy écrit ».**
  `FORMAT_OPTIONS` parle au reader des fichiers source ; `COPY_OPTIONS` à la table cible (`mergeSchema`, `force`).
- **« Add grandit, Rescue range, Fail bloque, None ignore ».**
  Les 4 modes d'évolution d'Auto Loader dans l'ordre de la doc. Défaut sans schéma : Add ; avec schéma : None.
- **« availableNow = un batch déguisé en stream ».**
  Il traite tout le nouveau puis s'arrête : c'est le batch Auto Loader, et le trigger recommandé en serverless (`once` déprécié, les autres refusés).
- **« Pas de STREAM, pas de stream ».**
  Sans le mot-clé `STREAM`, `read_files` relit tout à chaque exécution.
- **« Kafka parle binaire ».**
  `value` arrive en `BINARY` : `cast("string")` puis `from_json`, sinon rien ne se parse.
- **« Federation regarde, Connect copie ».**
  Lakehouse Federation interroge la source sur place ; Lakeflow Connect ingère dans des tables Delta.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 21 % | Poids de la section Ingestion à l'examen | Un cinquième de l'examen |
| Milliers / millions | `COPY INTO` / Auto Loader | « Mille → COPY, Million → Loader » |
| 1 000 | Fichiers max dans `FILES = (...)` de `COPY INTO` | |
| 1 000 | Défaut de `cloudFiles.maxFilesPerTrigger` (plafond strict par micro-batch) | Même chiffre que `FILES` |
| 50 Go ou 1 000 fichiers | Échantillon d'inférence d'Auto Loader (première limite atteinte) | |
| 7 jours | Fréquence minimale de run d'un stream en file events | Une fois par semaine |
| 100 / 500 | Streams en notifications classiques par bucket S3 ou GCS / par compte de stockage Azure | |
| DBR 14.3 LTS | File events Auto Loader ; XML natif | |
| DBR 11.3 LTS | Table cible sans schéma pour `COPY INTO` ; `once` déprécié | |
| < 2 Go, 10 fichiers | Upload UI vers une table (pas de zip/tar) | |
| 5 Go | Taille max d'un fichier uploadé dans un volume via l'UI | |
| 30 jours | Purge du staging des connecteurs CDC | |
| 50 | Seuil de prudence pour `numPartitions` en JDBC | |
| 10 | `fetchsize` par défaut du driver Oracle | |
| DBR 17.3 LTS / 19 | Connexion JDBC UC en Public Preview / GA | |
| 15 min | Délai habituel de livraison des logs d'audit (JSON, écrasables) | |
| 16 Mo | Taille max d'un enregistrement VARIANT | |
| DBR 15.3 | Ingestion JSON en VARIANT, `parse_json` | |
| 0 ms | Intervalle du trigger par défaut (micro-batches enchaînés) | |

## Pièges d'examen
- Croire que `COPY INTO` recharge les mêmes fichiers à chaque run : il est **idempotent**. Croire à l'inverse qu'un fichier **modifié** sera rechargé : non, il faut `force`.
- Mettre `mergeSchema` seulement dans `FORMAT_OPTIONS` en pensant faire évoluer la table : l'évolution de la cible se règle dans `COPY_OPTIONS`.
- Utiliser `FILES` avec plus de 1 000 fichiers, ou combiner `FILES` et `PATTERN`.
- Prendre l'arrêt d'Auto Loader en `addNewColumns` pour une panne : c'est voulu, un job avec retries relance le stream.
- Confondre `addNewColumns` (redémarre seul) et `failOnNewColumns` (bloque jusqu'à une action manuelle).
- Choisir `rescue` quand on veut que le schéma **évolue** : `rescue` ne l'évolue jamais.
- Croire qu'avec un schéma fourni, les nouvelles colonnes sont sauvées : par défaut (`none`), elles sont **ignorées**.
- Croire que `schemaHints` fige le schéma : ce sont des indices, ignorés si un schéma complet est fourni.
- Oublier qu'Auto Loader Python infère JSON/CSV/XML en **STRING** sans `inferColumnTypes`, alors que `read_files` infère les types par défaut.
- Oublier `schemaLocation` / `checkpointLocation` : sans eux, pas d'inférence persistée ni d'exactly-once. Supprimer le checkpoint = tout retraiter.
- Penser que « batch Auto Loader » = directory listing : le batch, c'est le **trigger** `availableNow`.
- Croire que les file events sont le défaut : le défaut est le **directory listing**.
- Choisir `useNotifications` quand l'énoncé dit « *sans permissions cloud supplémentaires* » ou « *minimal setup* » : la bonne réponse, ce sont les **file events** sur l'external location.
- Proposer `useIncrementalListing` : c'est déprécié.
- Écrire un `readStream` sans trigger sur serverless : il échoue. Il faut `availableNow`.
- Oublier `STREAM` devant `read_files` dans une streaming table.
- Écrire un connecteur JDBC maison pour Salesforce alors qu'un **connecteur managé** existe.
- Croire qu'un connecteur managé permet de coder sa propre logique de transformation à l'ingestion : non, il faut descendre aux SQL/Spark APIs.
- Oublier que les connecteurs de **bases CDC** ont besoin d'une **gateway** (compute classique, continue) et que les connecteurs query-based n'en ont pas.
- Attendre de l'historique (SCD2) par défaut : le défaut est **SCD type 1**.
- Proposer Partner Connect sans plan Premium ni workspace admin.
- Croire que l'upload local est un pipeline récurrent, ou qu'il accepte des zip ou plus de 2 Go.
- Supposer que les fichiers de logs d'audit sont **immuables** : penser à `cloudFiles.allowOverwrites`.
- Confondre **Lakehouse Federation** (requête sur place) et ingestion (copie dans Delta).
- Croire que `fetchsize` parallélise une lecture JDBC, ou que `lowerBound` / `upperBound` filtrent les lignes.
- Faire `.repartition(16)` après un `spark.read.jdbc` mono-thread en croyant accélérer la lecture.
- Croire qu'une lecture `pyodbc` dans un notebook est distribuée, ou qu'elle marche en serverless : elle tourne sur le driver et exige un driver natif installé par init script.
- Mettre un token d'API ou un mot de passe JDBC en clair dans le notebook : `dbutils.secrets.get`.
- Lire Kafka et appliquer `from_json` directement sur `value` sans le caster : `value` est binaire.
- Lancer `STREAM read_kafka` dans une requête SQL ad hoc : le streaming SQL n'existe que dans un Lakeflow pipeline ou une streaming table (la lecture batch `read_kafka`, elle, est permise).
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
- 👀 Le stream **échoue** (`UnknownFieldException`, nouvelle colonne `channel`) et `schema_al/_schemas` contient une nouvelle version du schéma.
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
- **Premium uniquement** : *Data Ingestion → Salesforce* (ou SQL Server). Crée une connection UC, choisis 2 objets, une destination et un planning, puis lance le pipeline. 👀 Des streaming tables apparaissent, ainsi qu'un job par planning. Active SCD type 2 et observe `__START_AT` / `__END_AT` après une modification dans la source.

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

Les **file events gérés** (`cloudFiles.useManagedFileEvents = true`), activés sur l'external location, sur DBR 14.3 LTS+ : c'est la forme recommandée du mode file notification. À ne pas confondre avec `useNotifications`, le mode classique (une file et des droits cloud par stream). Le directory listing reste le défaut.
</details>

5. Comment exécuter Auto Loader comme un batch planifié ?
<details><summary>Réponse</summary>

Avec `.trigger(availableNow=True)` dans une tâche Lakeflow Jobs planifiée ou déclenchée par l'arrivée de fichiers (*file arrival*). C'est aussi le trigger recommandé sur serverless : `once` y est accepté mais déprécié, `processingTime` et `continuous` y sont refusés (`INFINITE_STREAMING_TRIGGER_NOT_SUPPORTED`).
</details>

## Sources
Sources principales ; chaque fiche détaillée liste en fin de page les sources précises de son sujet.
- https://docs.databricks.com/aws/en/ingestion/ — Ingest with SQL and Spark APIs (ex-« Standard connectors »), 3 couches, « start with the most managed layer »
- https://learn.microsoft.com/en-us/azure/databricks/ingestion/ — même page (miroir Azure, mise à jour du 10/12/2026), tableau des options par source
- https://docs.databricks.com/aws/en/ingestion/overview — catégories Lakeflow Connect (managed, community, custom, ingestion partners)
- https://docs.databricks.com/aws/en/connect/streaming/kafka — Kafka : options `kafka.bootstrap.servers` / `subscribe`, schéma binaire, `from_json`, streaming SQL limité aux pipelines et streaming tables, service credentials
- https://docs.databricks.com/aws/en/sql/language-manual/functions/read_kafka — `read_kafka` : `bootstrapServers`, `subscribe`, batch et streaming
- https://docs.databricks.com/aws/en/connect/jdbc-connection — connexion JDBC Unity Catalog (`JDBCENVIRONMENT`, `databricks.connection`, `remote_query`, `USE CONNECTION`, DBR 17.3+ / GA 19+)
- https://docs.databricks.com/aws/en/partner-connect/ — Partner Connect : essai partenaire, SQL warehouse + service principal + PAT provisionnés, Premium + admin
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/ — briques (connection, gateway, staging, pipeline), plannings, query-based
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/scd — SCD type 1 par défaut, `scd_type`, `__START_AT` / `__END_AT`
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/ — `COPY INTO` (milliers) vs Auto Loader (millions)
- https://docs.databricks.com/aws/en/sql/language-manual/delta-copy-into — syntaxe, `force`, `mergeSchema`, `FILES` (1 000), `VALIDATE`
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/ — Auto Loader, RocksDB, exactly-once, formats
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema — inférence, modes d'évolution, hints, `_rescued_data`
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/file-detection-modes — directory listing vs notification, recommandation file events
- https://docs.databricks.com/aws/en/sql/language-manual/functions/read_files — `read_files`, `STREAM`, `inferColumnTypes = true` par défaut
- https://docs.databricks.com/aws/en/sql/mv-st/streaming — streaming tables en SQL, `SCHEDULE`, `REFRESH … FULL`
- https://docs.databricks.com/aws/en/connect/external-systems/jdbc — options JDBC, mono-thread par défaut, `fetchsize`, secrets
- https://kb.databricks.com/clusters/microsoft-odbc-driver-fails-to-install-on-a-shared-cluster — driver ODBC natif par init script (allowlist en standard access mode)
- https://docs.databricks.com/aws/en/semi-structured/json — syntaxe `:`, `[*]`, `::`, `from_json`
- https://docs.databricks.com/aws/en/compute/serverless/limitations — triggers supportés en serverless
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations — Free Edition : serverless seul, pas de connecteurs CDC
