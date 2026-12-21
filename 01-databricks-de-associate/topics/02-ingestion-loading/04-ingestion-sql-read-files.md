# Ingestion en SQL : `read_files` et streaming tables — Databricks DE Associate
> Fiche détaillée du sujet « SQL » de la mind map de [02 — Ingestion](../02-ingestion-loading.md). Section(s) du guide officiel : **Section 2 — Data Ingestion and Loading (21 %)**, objectifs « modes d'ingestion batch / streaming / incrémental » et « choisir entre Auto Loader, `COPY INTO`, Lakeflow Connect… » ; recoupe la Section 3 (streaming table vs materialized view).

## L'essentiel en 5 lignes
- **Principe** : `read_files` lit des fichiers en SQL ; seul le mot-clé `STREAM` dans une streaming table le rend incrémental, avec Auto Loader dessous.
- Sans `STREAM` : lecture batch qui relit tout à chaque exécution, pour explorer un dossier ou faire un CTAS.
- Format et schéma auto-détectés, `inferColumnTypes = true` par défaut (inverse d'Auto Loader Python), colonne `_rescued_data` présente par défaut.
- `CREATE OR REFRESH STREAMING TABLE … SCHEDULE EVERY 1 HOUR` tourne sur un pipeline serverless géré, sans consommer de SQL warehouse.
- `REFRESH STREAMING TABLE t` traite le nouveau ; `… FULL` retraite toute la source, risqué si elle ne garde pas l'historique.

## `read_files` : la fonction
### Syntaxe et arguments
```sql
read_files(path [, option_key => option_value ] [...])
```
- `path` : URI `abfss://`, `s3://`, `gs://` ou `/Volumes/...` ; **globs** autorisés (`/landing/*.csv`).
- Options en **paramètres nommés** (`=>`) uniquement. Les noms d'options contenant un point s'écrivent entre backticks (ex. `` `databricks.connection` => 'conn' ``).
- Sans glob, la découverte est **récursive** sous le répertoire.
- Privilèges : **`READ FILES`** sur l'external location, ou **`READ VOLUME`** sur le volume.

### Formats

| `format =>` | Schéma |
|---|---|
| `json`, `csv`, `xml`, `parquet`, `avro`, `orc` | Inféré (sauf `schema` fourni) |
| `text` | Fixe : une colonne `value STRING` |
| `binaryFile` | Fixe : `path`, `modificationTime`, `length`, `content` |
| omis | **Auto-détecté** |

### Options de base

| Option | Défaut | À retenir |
|---|---|---|
| `format` | auto-inféré | Préciser pour lever toute ambiguïté |
| `schema` | aucun | Schéma complet DDL ; sinon inférence |
| `inferColumnTypes` | **`true`** | ⚠️ inverse d'Auto Loader Python (`false`) |
| `schemaHints` | aucun | Force le type de certaines colonnes (`'id int, payload VARIANT'`) |
| `schemaEvolutionMode` | `addNewColumns` sans schéma, sinon `none` | `'none'` retire aussi la colonne de secours |
| `rescuedDataColumn` | `_rescued_data` (ajoutée par défaut) | Renommer la colonne de secours |
| `partitionColumns` | colonnes Hive détectées | Chaîne vide = ignorer toutes les partitions |
| `useStrictGlobber` | `true` | `false` = slashs finaux ignorés, `*` peut couvrir plusieurs répertoires |
| options du format | — | `header`, `sep`, `multiLine`, `mode`, `rowTag`, `singleVariantColumn`… |

- **Inférence** : en batch, elle lit tous les fichiers sauf `LIMIT` (et peut en lire plus que le `LIMIT` pour que le schéma soit représentatif).
- CSV sans `schema` : les fichiers sont supposés **avoir un header**.

### Options streaming (avec `STREAM`)

| Option | Défaut | À retenir |
|---|---|---|
| `includeExistingFiles` | `true` | Évalué seulement au **premier** démarrage ; `false` = ne prendre que les nouveaux fichiers |
| `maxFilesPerTrigger` | `1000` | À **ne pas** régler sur serverless SQL warehouse (admission dynamique) |
| `maxBytesPerTrigger` | aucun | Idem |
| `allowOverwrites` | `false` | Retraiter les fichiers réécrits |
| `schemaLocation` | — | **Pas requis** dans une streaming table (géré par le pipeline) |

### Colonne `_metadata`
- Champs : `file_path`, `file_name`, `file_size`, `file_modification_time`, `file_block_start`, `file_block_length`.
- **Absente de `SELECT *`** : la sélectionner explicitement (`_metadata.file_path AS src_file`).

### Exemples
```sql
-- Exploration : format et schéma auto-détectés
SELECT * FROM read_files('abfss://raw@monstockage.dfs.core.windows.net/base/path') LIMIT 100;

-- CSV sans header avec schéma explicite
SELECT * FROM read_files('s3://bucket/path', format => 'csv',
                         schema => 'id int, ts timestamp, event string');

-- CSV avec header, séparateur ;, glob
SELECT * FROM read_files('/Volumes/main/raw/landing/sales/*.csv',
                         format => 'csv', header => true, sep => ';');

-- JSON avec un type forcé
SELECT * FROM read_files('/Volumes/main/raw/landing/orders/', format => 'json',
                         schemaHints => 'amount DECIMAL(10,2)');

-- XML
SELECT * FROM read_files('/Volumes/main/raw/landing/reviews/', format => 'xml', rowTag => 'review');

-- Batch matérialisé (relit tout à chaque recréation)
CREATE OR REPLACE TABLE main.bronze.customers AS
SELECT *, _metadata.file_name AS src
FROM read_files('/Volumes/main/raw/landing/customers/', format => 'parquet');
```

## Streaming tables en SQL
### Créer
```sql
CREATE OR REFRESH STREAMING TABLE main.bronze.orders_st
  COMMENT 'Commandes brutes'
  CLUSTER BY (order_date)
  SCHEDULE EVERY 1 HOUR                       -- ou SCHEDULE CRON '0 0 2 * * ?' AT TIME ZONE 'Europe/Paris'
AS SELECT *, _metadata.file_path AS src_file
   FROM STREAM read_files('/Volumes/main/raw/landing/orders/',
                          format => 'json',
                          includeExistingFiles => true);
```
Grammaire utile :
```sql
CREATE [OR REFRESH] STREAMING TABLE [IF NOT EXISTS] table_name
  [ ( column_def, ..., CONSTRAINT expectation ... ) ]
  [ CLUSTER BY ... | PARTITIONED BY ... | COMMENT '...' | TBLPROPERTIES (...) | WITH ROW FILTER ... ]
  [ SCHEDULE [REFRESH] { EVERY n { HOUR[S] | DAY[S] | WEEK[S] } | CRON 'cron' [AT TIME ZONE 'tz'] }
    | TRIGGER ON UPDATE [AT MOST EVERY interval] ]
  AS query
```

| Clause | Détails |
|---|---|
| `STREAM` | **Obligatoire** : la requête doit être un streaming query ; `STREAM` devant chaque relation lue en incrémental |
| `OR REFRESH` | Déclaratif : une métadonnée omise lors d'un nouveau `CREATE OR REFRESH` est **supprimée** |
| `IF NOT EXISTS` | Ignore la commande si la table existe ; **au plus un** de `IF NOT EXISTS` / `OR REFRESH` |
| `SCHEDULE EVERY` | HOUR 1–72, DAY 1–31, WEEK 1–8 ; `SCHEDULE` = `SCHEDULE REFRESH` |
| `SCHEDULE CRON` | Cron Quartz à **6 champs** (secondes en premier), `?` pour un jour non spécifié ; sans `AT TIME ZONE`, fuseau de la session |
| `TRIGGER ON UPDATE` | Refresh quand les sources amont changent ; intervalle minimum 1 minute ; 10 sources amont max |
| `CONSTRAINT … EXPECT` | Expectations : défaut *warn*, `ON VIOLATION DROP ROW`, `ON VIOLATION FAIL UPDATE` |
| `CLUSTER BY` | Liquid clustering (recommandé), incompatible avec `PARTITIONED BY` ; `CLUSTER BY AUTO` possible |

### Rafraîchir
```sql
REFRESH STREAMING TABLE main.bronze.orders_st;        -- incrémental : nouvelles données arrivées avant le début du refresh
REFRESH STREAMING TABLE main.bronze.orders_st FULL;   -- retraite toute la source avec la définition actuelle
DESCRIBE TABLE EXTENDED main.bronze.orders_st;        -- statut du dernier refresh, planning
ALTER STREAMING TABLE main.bronze.orders_st ADD SCHEDULE EVERY 4 HOURS;      -- ajouter un planning après coup
ALTER STREAMING TABLE main.bronze.orders_st ALTER SCHEDULE EVERY 1 DAY;      -- le modifier
ALTER STREAMING TABLE main.bronze.orders_st DROP SCHEDULE;                   -- le retirer
```
- « *Only new data that arrives before the query starts is processed* ».
- `ALTER STREAMING TABLE { ADD | ALTER } SCHEDULE …` accepte aussi `TRIGGER ON UPDATE` ; il ne s'applique pas aux streaming tables définies dans un Lakeflow pipeline (planning géré par le pipeline).
- **Full refresh** : déconseillé sur des sources qui ne gardent pas tout l'historique (Kafka, fichiers purgés) → perte de données.
- Création et refresh tournent sur un **pipeline serverless géré par le système**, pas sur le SQL warehouse ; la population initiale démarre immédiatement.

### Droits et propriété

| Action | Privilèges |
|---|---|
| Créer | `USE CATALOG`, `USE SCHEMA`, `CREATE TABLE` sur le schéma, `SELECT` sur les sources (ou `READ FILES` / `READ VOLUME`) |
| Rafraîchir | Être **propriétaire**, ou avoir `SELECT` **et** `MANAGE` ; le refresh s'exécute avec les droits du propriétaire. Sur serverless general compute : propriétaire seulement |
| Lire | `USE CATALOG`, `USE SCHEMA`, `SELECT` |
| Donner `SELECT` | Propriétaire ou détenteur de `MANAGE` |

### Limites
- Supportées seulement dans **Lakeflow pipelines** et **Databricks SQL avec Unity Catalog** (ailleurs, la syntaxe est seulement parsée).
- `ALTER TABLE` interdit → `CREATE OR REFRESH` ou `ALTER STREAMING TABLE`.
- Pas d'évolution de schéma par DML (`INSERT INTO`, `MERGE`).
- Commandes non supportées : `CLONE`, **`COPY INTO`**, `ANALYZE TABLE`, `RESTORE`, `TRUNCATE`, `GENERATE MANIFEST`, `[CREATE OR] REPLACE TABLE`.
- Pas de renommage ni de changement de propriétaire.
- Conçues pour des sources **append-only**.

## Dans un Lakeflow pipeline (SQL)
```sql
-- Fichier SQL d'un pipeline : même syntaxe, schéma et checkpoint gérés
CREATE OR REFRESH STREAMING TABLE orders_bronze
AS SELECT * FROM STREAM read_files('/Volumes/main/raw/landing/orders/', format => 'json');

CREATE OR REFRESH STREAMING TABLE orders_silver (
  CONSTRAINT valid_id EXPECT (order_id IS NOT NULL) ON VIOLATION DROP ROW
) AS SELECT * FROM STREAM(orders_bronze);

CREATE OR REFRESH MATERIALIZED VIEW orders_by_day
AS SELECT order_date, sum(amount) AS total FROM orders_silver GROUP BY order_date;
```
- L'ancienne fonction `cloud_files()` des pipelines DLT est l'ancêtre de `read_files` ; c'est une syntaxe legacy, la doc actuelle utilise `read_files`.
- Kafka en SQL : `STREAM read_kafka(bootstrapServers => '…', subscribe => 'topic')` ; le streaming SQL n'est possible que dans un pipeline ou une streaming table. En batch, `SELECT … FROM read_kafka(...)` fonctionne aussi dans une requête ordinaire.
- SharePoint en SQL via API standard : `read_files` sur l'URL SharePoint avec l'option `` `databricks.connection` => 'my_sharepoint_conn' `` et `format => 'binaryFile'` (DBR 17.3 LTS+).

## Tableaux de comparaison / de décision
**`read_files` sans / avec `STREAM`**

| Critère | `SELECT … FROM read_files(...)` | `… FROM STREAM read_files(...)` |
|---|---|---|
| Sémantique | Batch : relit tout | Incrémental : chaque fichier une fois (Auto Loader) |
| Où | Partout (requête, CTAS, vue) | Streaming table (Databricks SQL ou pipeline) |
| État | Aucun | Checkpoint géré |
| Usage | Exploration, snapshot, petite source | Ingestion bronze récurrente |

**Objet SQL pour ingérer des fichiers**

| Besoin | Objet |
|---|---|
| Explorer un dossier | `SELECT * FROM read_files(...) LIMIT n` |
| Charger une fois / snapshot | CTAS + `read_files` |
| Ingestion incrémentale planifiée, SQL only | **Streaming table + `STREAM read_files` + `SCHEDULE`** |
| Recharger un fichier précis, milliers de fichiers | `COPY INTO` |
| Agrégat à jour sur la table ingérée | Materialized view |
| Vue logique toujours recalculée | View (relit tout) |

**Auto Loader Python vs `read_files`**

| Option | Auto Loader (`cloudFiles`) | `read_files` |
|---|---|---|
| `inferColumnTypes` | `false` | **`true`** |
| `schemaLocation` | Requis pour inférer (hors pipeline) | Pas requis en streaming table |
| `_rescued_data` | Si schéma inféré | Par défaut |
| `format` | Obligatoire | Auto-détecté |
| `useStrictGlobber` | `false` | `true` |

## Pièges d'examen
- Oublier `STREAM` dans une streaming table : la requête n'est pas un streaming query (erreur) ; et sans `STREAM`, `read_files` relit tout.
- Croire qu'un CTAS sur `read_files` recréé chaque heure est incrémental : il relit tout.
- Croire que `read_files` infère tout en STRING : c'est Auto Loader Python ; `read_files` infère les types par défaut.
- Oublier que `_metadata` n'apparaît pas dans `SELECT *`.
- Lancer `REFRESH … FULL` sur une source Kafka à rétention courte : perte de l'historique.
- Croire que le refresh consomme le SQL warehouse : il tourne sur un pipeline serverless géré.
- Faire un `COPY INTO` ou un `ALTER TABLE` sur une streaming table : non supporté.
- Mettre `IF NOT EXISTS` et `OR REFRESH` ensemble.
- Écrire un cron Unix à 5 champs dans `SCHEDULE CRON` : c'est du Quartz à 6 champs.
- Croire qu'un non-propriétaire avec seulement `SELECT` peut rafraîchir : il faut aussi `MANAGE` (ou être propriétaire).

## Questions flash
1. Quelle est la valeur par défaut d'`inferColumnTypes` dans `read_files` ?
<details><summary>Réponse</summary>

`true` (contrairement à Auto Loader Python, `false`).
</details>

2. Qu'est-ce qui rend `read_files` incrémental ?
<details><summary>Réponse</summary>

Le mot-clé `STREAM` dans une streaming table : Auto Loader est utilisé sous le capot.
</details>

3. Sur quel compute tourne le refresh d'une streaming table créée en Databricks SQL ?
<details><summary>Réponse</summary>

Un pipeline serverless dédié géré par le système, pas le SQL warehouse.
</details>

4. Différence entre `REFRESH STREAMING TABLE t` et `… FULL` ?
<details><summary>Réponse</summary>

Le premier traite seulement les nouvelles données ; `FULL` retraite toute la source disponible avec la définition actuelle.
</details>

5. Comment récupérer le chemin du fichier source d'une ligne ?
<details><summary>Réponse</summary>

`_metadata.file_path`, à sélectionner explicitement (absent de `SELECT *`).
</details>

6. Quels privilèges pour lire un volume avec `read_files` ?
<details><summary>Réponse</summary>

`READ VOLUME` (ou `READ FILES` sur une external location), plus `USE CATALOG` / `USE SCHEMA`.
</details>

7. Comment ne prendre que les fichiers arrivés après la création de la streaming table ?
<details><summary>Réponse</summary>

`includeExistingFiles => false`, évalué au premier démarrage seulement.
</details>

8. Quel format de cron pour `SCHEDULE CRON` ?
<details><summary>Réponse</summary>

Quartz à 6 champs (secondes, minutes, heures, jour du mois, mois, jour de la semaine), avec `?` ; `AT TIME ZONE` optionnel.
</details>

9. Qui peut rafraîchir une streaming table ?
<details><summary>Réponse</summary>

Le propriétaire, ou un utilisateur avec `SELECT` et `MANAGE` (propriétaire seulement sur serverless general compute).
</details>

10. Faut-il un `schemaLocation` dans une streaming table ?
<details><summary>Réponse</summary>

Non, le pipeline géré s'en occupe.
</details>

## Sources
- https://docs.databricks.com/aws/en/sql/language-manual/functions/read_files — syntaxe, formats, options, `_metadata`, `STREAM`, privilèges
- https://docs.databricks.com/aws/en/sql/mv-st/streaming — streaming tables en SQL, refresh, `FULL`, droits, monitoring
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-streaming-table — grammaire, `SCHEDULE`, `TRIGGER ON UPDATE`, limites, droits
- https://docs.databricks.com/aws/en/ingestion/ — streaming table « recommended alternative to COPY INTO »
- https://docs.databricks.com/aws/en/connect/streaming/kafka — streaming SQL limité aux pipelines et streaming tables
- https://docs.databricks.com/aws/en/sql/language-manual/functions/read_kafka — arguments `bootstrapServers`, `subscribe`, `subscribePattern`, `assign` ; batch et streaming
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-alter-streaming-table — `ADD`, `ALTER`, `DROP SCHEDULE`
- https://docs.databricks.com/aws/en/ingestion/sharepoint — `read_files` avec `databricks.connection`
- https://docs.databricks.com/aws/en/query/formats/xml — `read_files` en XML avec `rowTag`
