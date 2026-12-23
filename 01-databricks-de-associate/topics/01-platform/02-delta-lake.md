# Delta Lake — Databricks DE Associate
> Fiche détaillée du sujet « Delta Lake » de la mind map de [01 — Platform](../01-platform.md). Section(s) du guide officiel : Section 1 « Databricks Intelligence Platform » (6 %), objectif « composants clés : architecture, Delta Lake, Unity Catalog » (Delta revient aussi en sections 3 et 6).

## L'essentiel en 5 lignes
- **Principe** : une table Delta = des fichiers Parquet + un journal `_delta_log` ; chaque écriture est un commit atomique qui crée une version.
- Les versions donnent le **time travel** (`VERSION AS OF`, `TIMESTAMP AS OF`, `@v12`) et **`RESTORE`**, qui ajoute un nouveau commit.
- Rétentions par défaut : **log 30 jours**, **fichiers retirés 7 jours** ; `VACUUM` supprime ces fichiers et coupe le time travel vers eux.
- **`OPTIMIZE`** compacte les petits fichiers sans changer les données et il est idempotent ; liquid clustering plutôt que `ZORDER BY`.
- **Schema enforcement** rejette une écriture incompatible ; l'évolution est explicite : `mergeSchema`, `WITH SCHEMA EVOLUTION`, `ALTER TABLE`, `overwriteSchema`.

## Fichiers Parquet et journal de transactions
- Delta est le **format par défaut** de toute table Databricks, sauf `USING iceberg` ou autre format explicite.

### Ce qu'il y a dans le répertoire d'une table
```
<table_location>/
├── part-00000-....snappy.parquet        ← fichiers de données (Parquet, colonnaire)
├── part-00001-....snappy.parquet
├── deletion_vector_....bin              ← si deletion vectors activés
└── _delta_log/
    ├── 00000000000000000000.json        ← commit version 0
    ├── 00000000000000000001.json        ← commit version 1
    ├── ...
    └── 000000000000000000NN.checkpoint.parquet   ← checkpoint (état agrégé)
```
- Chaque **commit JSON** liste des **actions** : ajout de fichiers (`add`), retrait logique de fichiers (`remove`), changement de métadonnées / schéma, protocole, infos de commit (opération, utilisateur, timestamp, métriques).
- Les commits JSON sont régulièrement agrégés en **checkpoints Parquet** pour accélérer la reconstruction de l'état ; **Databricks fixe la fréquence** (elle peut changer sans préavis) — on ne gère pas les checkpoints à la main.
- L'**état courant** d'une table = dernier checkpoint + commits JSON suivants. Les fichiers Parquet non listés dans cet état ne font **pas** partie de la table (même s'ils sont encore sur le disque).
- Le **protocole est ouvert** : n'importe quel moteur peut lire le log. Databricks a créé le protocole et contribue au projet open source.
- Les **statistiques par fichier** (min/max, nombre de nulls) stockées dans le log permettent le **data skipping**.
- ⚠️ Ne jamais modifier ou supprimer à la main des fichiers de données ou du `_delta_log` : risque de corruption.

### Créer une table Delta
```sql
-- Delta est implicite
CREATE TABLE main.silver.orders (order_id BIGINT, customer STRING, amount DOUBLE, order_ts TIMESTAMP);
CREATE TABLE main.silver.orders_2027 AS SELECT * FROM main.bronze.orders WHERE year(order_ts) = 2027;  -- CTAS
CREATE OR REPLACE TABLE main.silver.orders ...;   -- remplace contenu + schéma, garde l'historique (nouvelle version)
```
```python
df.write.saveAsTable("main.silver.orders")                    # format delta par défaut
df.write.mode("append").saveAsTable("main.silver.orders")
df.write.mode("overwrite").saveAsTable("main.silver.orders")  # nouvelle version, l'ancienne reste en time travel
```

### Inspecter une table
```sql
DESCRIBE DETAIL main.silver.orders;           -- format, location, numFiles, sizeInBytes, partitionColumns, clusteringColumns, properties, minReaderVersion/minWriterVersion
DESCRIBE TABLE EXTENDED main.silver.orders;   -- colonnes + Type (MANAGED/EXTERNAL), Location, Provider
DESCRIBE HISTORY main.silver.orders;          -- versions
SHOW TBLPROPERTIES main.silver.orders;
```

## Transactions ACID et versions

| Propriété | Comment Delta la garantit |
|---|---|
| **Atomicité** | Un commit = l'écriture atomique d'un fichier de log ; soit tous les fichiers d'une écriture sont visibles, soit aucun |
| **Cohérence** | Schema enforcement, contraintes (`NOT NULL`, `CHECK`) vérifiées à l'écriture |
| **Isolation** | Les lecteurs lisent un **snapshot** cohérent pris au début de leur requête, même si la table change pendant |
| **Durabilité** | Données et log dans le stockage objet cloud |

- **Contrôle de concurrence optimiste** (*optimistic concurrency control*) : **pas de verrous** en lecture ni en écriture, donc pas de deadlock.
- À la validation, Delta vérifie si un commit concurrent entre en conflit ; si oui, une exception est levée (ex. `ConcurrentAppendException`) et l'opération doit être relancée.
- **Niveaux d'isolation** (propriété `delta.isolationLevel`) :

| Niveau | Garantie | Défaut ? |
|---|---|---|
| **WriteSerializable** | Seules les **écritures** sont sérialisables ; les appends purs (sans lecture) n'entrent en conflit avec rien | **Oui** |
| **Serializable** | Écritures **et** lectures sérialisables ; plus strict, plus de conflits | Non |

```sql
ALTER TABLE main.silver.orders SET TBLPROPERTIES ('delta.isolationLevel' = 'Serializable');
```
- **Row-level concurrency** et **deletion vectors** réduisent les conflits entre écritures concurrentes sur les mêmes fichiers.
- Les changements de **métadonnées** (schéma, propriétés, protocole, ajout de colonnes…) entrent en conflit avec **toutes** les écritures concurrentes et arrêtent les streams qui lisent la table (à redémarrer).
- **Versions** : numérotées à partir de 0, chaque commit incrémente de 1. `OPTIMIZE`, `VACUUM`, `ALTER TABLE`, `RESTORE` créent aussi des versions.
- DML complet : `INSERT`, `UPDATE`, `DELETE`, `MERGE INTO` (upsert), overwrite sélectif (`REPLACE WHERE`).

## Deletion vectors (approfondissement)
- Accélèrent `DELETE`, `UPDATE`, `MERGE` : au lieu de réécrire tout un fichier Parquet pour une ligne, les lignes sont **marquées comme supprimées** dans un fichier à part ; la lecture applique le masque.
- Activation : propriété `delta.enableDeletionVectors` ; pour les nouvelles tables, un **paramètre de workspace** décide (défaut variable selon la région).
- Les lignes « soft-deleted » restent physiquement dans les anciens fichiers jusqu'à `OPTIMIZE`, `REORG TABLE ... APPLY (PURGE)` ou l'auto-compaction ; ensuite seulement `VACUUM` (après la rétention) supprime ces anciens fichiers.
- Activer les deletion vectors **monte la version du protocole** : des clients anciens ne pourront plus lire la table.

## Time travel et RESTORE
### DESCRIBE HISTORY
```sql
DESCRIBE HISTORY main.silver.orders;          -- plus récent en premier
DESCRIBE HISTORY main.silver.orders LIMIT 1;  -- dernière opération
```
Colonnes principales : `version`, `timestamp`, `userName`, `operation` (WRITE, MERGE, UPDATE, DELETE, OPTIMIZE, RESTORE, CREATE OR REPLACE TABLE…), `operationParameters`, `operationMetrics` (ex. `numOutputRows`, `numFiles`). Aussi visible dans l'onglet **History** du Catalog Explorer.

### Lire une ancienne version
```sql
SELECT * FROM main.silver.orders VERSION AS OF 12;
SELECT * FROM main.silver.orders@v12;                                -- raccourci version
SELECT * FROM main.silver.orders TIMESTAMP AS OF '2027-01-10';
SELECT * FROM main.silver.orders TIMESTAMP AS OF current_timestamp() - INTERVAL 12 HOURS;
SELECT * FROM main.silver.orders@20270110000000000;                  -- raccourci timestamp yyyyMMddHHmmssSSS
-- Comparer deux versions
SELECT * FROM main.silver.orders EXCEPT SELECT * FROM main.silver.orders VERSION AS OF 12;
```
```python
spark.read.option("versionAsOf", 12).table("main.silver.orders")
spark.read.option("timestampAsOf", "2027-01-10").table("main.silver.orders")
```
- Le timestamp accepte une chaîne castable (`'2027-01-10'`, `'2027-01-10 08:00:00'`), `cast(... as timestamp)`, `date_sub(current_date(), 1)`… **Ni la version ni le timestamp ne peuvent être une sous-requête.**
- Pour lire une version, il faut **son log ET ses fichiers de données**.

### RESTORE
```sql
RESTORE TABLE main.silver.orders TO VERSION AS OF 12;
RESTORE TABLE main.silver.orders TO TIMESTAMP AS OF '2027-01-10 08:00:00';
```
```python
from delta.tables import DeltaTable
DeltaTable.forName(spark, "main.silver.orders").restoreToVersion(12)
```
- Crée un **nouveau commit** (opération `RESTORE`) : les versions intermédiaires restent dans l'historique et restent lisibles.
- Exige le privilège **`MODIFY`** sur la table.
- Renvoie une ligne de métriques : `table_size_after_restore`, `num_of_files_after_restore`, `num_removed_files`, `num_restored_files`, `removed_files_size`, `restored_files_size`.
- On peut restaurer une table déjà restaurée, ou une table clonée.
- Si `VACUUM` (ou une suppression manuelle) a supprimé les fichiers de la version cible, le restore complet **échoue** ; restore partiel possible avec `spark.sql.files.ignoreMissingFiles = true`.
- Le commit `RESTORE` a `dataChange = true` → un **stream aval** le voit comme de nouvelles données et peut **retraiter** des lignes (doublons possibles). À l'inverse `OPTIMIZE` a `dataChange = false`.

### Rétention

| Propriété | Défaut | Rôle |
|---|---|---|
| `delta.logRetentionDuration` | **30 jours** | Durée de l'historique (log) ; les vieux JSON sont purgés après checkpoint |
| `delta.deletedFileRetentionDuration` | **7 jours** | Âge minimal d'un fichier retiré avant que `VACUUM` puisse le supprimer |

```sql
ALTER TABLE main.silver.orders SET TBLPROPERTIES (
  'delta.logRetentionDuration' = 'interval 60 days',
  'delta.deletedFileRetentionDuration' = 'interval 30 days');
```
- **DBR 18.0+** : le time travel vers une version plus ancienne que `deletedFileRetentionDuration` est **bloqué** (dès **DBR 12.2 LTS** pour les tables managées UC), et `logRetentionDuration` doit être ≥ `deletedFileRetentionDuration`.
- La doc déconseille d'utiliser l'historique comme **backup long terme** : compter sur ~7 jours sauf à augmenter les deux rétentions (coût de stockage). Pour archiver : **deep clone**.
- **In-commit timestamps** (`delta.enableInCommitTimestamps`, DBR 15.4 LTS+) : conservent l'heure d'origine des commits même si les fichiers sont copiés → time travel par timestamp fiable.

## VACUUM : supprimer les anciens fichiers
```sql
VACUUM main.silver.orders;            -- mode FULL par défaut, seuil = delta.deletedFileRetentionDuration (7 j)
VACUUM main.silver.orders DRY RUN;    -- liste (jusqu'à 1 000) fichiers qui seraient supprimés, sans rien supprimer
VACUUM main.silver.orders LITE;       -- utilise le log au lieu de lister le répertoire (DBR 16.1+)
VACUUM main.silver.orders FULL;       -- scan du répertoire (DBR 16.1+ pour le mot-clé)
```
```python
DeltaTable.forName(spark, "main.silver.orders").vacuum()
```
- Supprime les **fichiers de données** qui ne sont plus référencés par la version courante **et** dont le retrait logique date de plus que le seuil. Le calcul part de la date de **retrait dans le log**, pas de la date de modification du fichier.
- `FULL` supprime aussi les fichiers du répertoire **non gérés par Delta** (non référencés). Il ignore les répertoires commençant par `_` (dont `_delta_log`).
- `LITE` échoue avec `DELTA_CANNOT_VACUUM_LITE` si le log a été purgé.
- **Ne supprime jamais le `_delta_log`** : l'historique (`DESCRIBE HISTORY`) reste listé, mais les versions dont les fichiers ont disparu ne sont plus lisibles.
- **Safety check** : un seuil < 7 jours est refusé tant que `spark.databricks.delta.retentionDurationCheck.enabled` est `true`. À ne désactiver que si aucune opération ne dure plus que le nouveau seuil, sinon VACUUM peut supprimer des fichiers **non encore commités** d'un job en cours.
- Le seuil se règle par la propriété de table `delta.deletedFileRetentionDuration` ; la syntaxe de référence est `VACUUM t [FULL | LITE | DRY RUN]`. L'ancienne forme `VACUUM t RETAIN 168 HOURS` (168 h = 7 jours) peut encore figurer dans des questions.
- `VACUUM` écrit des informations d'audit dans le log : on le voit dans `DESCRIBE HISTORY`.
- Sur une table **managée UC** avec **Predictive Optimization**, VACUUM est lancé automatiquement.
- Coût : `VACUUM` FULL liste tout le répertoire → peut être long sur une grosse table ; `LITE` est plus rapide.

## OPTIMIZE : compacter les petits fichiers
```sql
OPTIMIZE main.silver.orders;                                    -- bin-packing (compaction)
OPTIMIZE main.silver.orders WHERE order_date >= '2027-01-01';   -- filtre sur colonnes de partition / clustering uniquement
OPTIMIZE main.silver.orders ZORDER BY (customer_id);            -- legacy, tables non clusterisées
OPTIMIZE main.silver.orders FULL;                               -- réécrit tout selon la disposition actuelle (liquid clustering, DBR 16.0+)
```
```python
DeltaTable.forName(spark, "main.silver.orders").optimize().executeCompaction()
```
- **Bin-packing** : regroupe les petits fichiers en fichiers plus gros (taille cible par défaut ≈ **1 Go**, conf `spark.databricks.delta.optimize.maxFileSize`).
- **Idempotent** : un 2ᵉ `OPTIMIZE` sans nouvelles données ne fait rien. `ZORDER BY` **n'est pas idempotent** (mais sans nouvelles données dans la partition il n'a pas d'effet).
- Ne change **pas** les données (`dataChange = false`) : les streams en aval ne voient pas de nouvelles lignes. Il crée une version, et les anciens petits fichiers deviennent candidats au `VACUUM`.
- `ZORDER BY` : colocalise les valeurs pour le data skipping ; plus on met de colonnes, moins c'est efficace ; **incompatible avec le liquid clustering** (et les tables Iceberg).
- **Liquid clustering** (`CLUSTER BY (col)` ou `CLUSTER BY AUTO`) : recommandé pour les nouvelles tables, remplace partitionnement + Z-order ; `OPTIMIZE` fait alors un clustering incrémental. Détail → [fiche 06](../06-troubleshooting-optimization.md).
- Dans `DESCRIBE HISTORY`, une ligne `OPTIMIZE` avec `auto = true` = **auto compaction** ; `clusterBy` non vide = liquid clustering ; `zOrderBy` non vide = Z-order ; `predicate` vide = toute la table.

### Predictive Optimization
- Lance automatiquement **`OPTIMIZE`** (dont clustering incrémental, **sans** `ZORDER`), **`VACUUM`**, **`ANALYZE`** et **`REFRESH INDEX`** (index de *search optimization* et de *vector optimization*).
- Uniquement sur les **tables managées UC** (Delta et Iceberg) ; **pas** sur les tables external ni les tables reçues par OpenSharing.
- **Activé par défaut** sur les comptes créés depuis le 11 nov. 2024 (déploiement progressif sur les plus anciens) ; réglable au niveau compte (account console) puis `ALTER CATALOG | SCHEMA | TABLE ... { ENABLE | DISABLE | INHERIT } PREDICTIVE OPTIMIZATION` (héritage parent → enfant).
- Exige le plan **Premium** et une région supportée ; facturé en **SKU serverless jobs** ; suivi dans `system.storage.predictive_optimization_operations_history`.

## Schéma : validation puis évolution
### Schema enforcement : la validation à l'écriture
- S'applique aux **tables Delta** (pas aux fichiers CSV/JSON bruts).
- Règles :
  - toute colonne insérée doit **exister** dans la table → sinon `UNRESOLVED_COLUMN.WITH_SUGGESTION` (SQL) ou erreur de schema mismatch (DataFrame) ; **rien n'est écrit** ;
  - les types doivent **correspondre ou être castables sans perte** (ex. `INT` 42 → `BIGINT` OK) ; sinon exception à l'exécution ;
  - contraintes `NOT NULL` et `CHECK` vérifiées : une violation fait échouer toute l'écriture.
- En `MERGE` avec `INSERT *` / `UPDATE SET *`, la source doit contenir toutes les colonnes cibles ; les colonnes source en trop sont **ignorées** (sans évolution).

```sql
ALTER TABLE main.silver.orders ADD CONSTRAINT positive_amount CHECK (amount > 0);
ALTER TABLE main.silver.orders ALTER COLUMN order_id SET NOT NULL;
```

### Schema evolution : l'évolution explicite

| Besoin | Syntaxe | Remarques |
|---|---|---|
| Ajouter une colonne à la main | `ALTER TABLE t ADD COLUMNS (channel STRING COMMENT 'web/app' AFTER customer)` | Nullable ; `FIRST` / `AFTER` possibles |
| Ajouter les colonnes nouvelles **pour une écriture** | `.option("mergeSchema", "true")` | Batch ou streaming ; colonnes ajoutées **en fin** de schéma, casse préservée |
| MERGE qui ajoute les colonnes source | `MERGE WITH SCHEMA EVOLUTION INTO ...` | SQL DBR 15.4 LTS+ ; `.withSchemaEvolution()` en Python DBR 16.0+ |
| INSERT SQL avec évolution | `INSERT WITH SCHEMA EVOLUTION INTO ...` | DBR **18.1+** (sinon `mergeSchema`) |
| Remplacer tout le schéma | `.mode("overwrite").option("overwriteSchema", "true")` | Change aussi le partitionnement ; pas avec le dynamic partition overwrite |
| Renommer / supprimer une colonne | `ALTER TABLE t RENAME COLUMN a TO b` / `DROP COLUMN c` | Exige le **column mapping** ; métadonnées seulement (données purgées par `REORG` + `VACUUM`) |
| Élargir un type | **Type widening** (ex. INT → BIGINT) | Sinon réécriture avec `overwriteSchema` |
| Évolution pour toute la session | `spark.databricks.delta.schema.autoMerge.enabled = true` | **Legacy**, déconseillé en prod ; l'option par opération est prioritaire |

```python
# Append avec une nouvelle colonne 'channel'
(df.write.mode("append")
   .option("mergeSchema", "true")
   .saveAsTable("main.silver.orders"))

# Changer un type : réécriture complète
(spark.table("main.silver.orders")
   .withColumn("amount", col("amount").cast("decimal(12,2)"))
   .write.mode("overwrite").option("overwriteSchema", "true")
   .saveAsTable("main.silver.orders"))
```
```sql
MERGE WITH SCHEMA EVOLUTION INTO main.silver.orders t
USING updates s ON t.order_id = s.order_id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
```
- En MERGE avec évolution : les colonnes **uniquement dans la source** sont ajoutées si elles sont nommées dans une action ou via `*` ; les colonnes **uniquement dans la cible** restent inchangées en update et passent à `NULL` en insert.
- Toute mise à jour de schéma entre en conflit avec les écritures concurrentes et **arrête les streams** qui lisent la table.
- Auto Loader a ses propres modes d'évolution (`cloudFiles.schemaEvolutionMode`) → [fiche 02](../02-ingestion-loading.md).

## Clones deep et shallow (approfondissement)
```sql
CREATE TABLE main.archive.orders_2027_01 DEEP CLONE main.silver.orders;               -- copie données + métadonnées
CREATE TABLE main.dev.orders_test SHALLOW CLONE main.silver.orders VERSION AS OF 12;  -- métadonnées seulement, pointe vers les fichiers source
```
- **Deep clone** : indépendant de la source (archivage, DR) ; copie aussi les métadonnées de stream et de `COPY INTO`.
- **Shallow clone** : rapide et peu coûteux (tests) ; dépend des fichiers de la source. Supporté sur tables managées UC en DBR 13.3 LTS+.
- Ni l'**historique** ni les tags UC ni la description ne sont copiés : un clone démarre à sa propre version 0.

## Tableaux de comparaison et de décision
### Quelle commande pour quel besoin ?

| Besoin | Commande |
|---|---|
| Voir qui a modifié la table et quand | `DESCRIBE HISTORY` |
| Lire l'état d'hier | `TIMESTAMP AS OF` / `VERSION AS OF` |
| Annuler un mauvais ingest | `RESTORE TABLE ... TO VERSION AS OF n` |
| Réduire le nombre de petits fichiers | `OPTIMIZE` |
| Supprimer les vieux fichiers / réduire le stockage | `VACUUM` |
| Supprimer physiquement des lignes soft-deleted (RGPD) | `REORG TABLE ... APPLY (PURGE)` puis `VACUUM` |
| Garder 90 jours de time travel | augmenter les **deux** rétentions |
| Archiver un état figé | `DEEP CLONE` |
| Ajouter une colonne arrivée de la source | `mergeSchema` / `WITH SCHEMA EVOLUTION` |

### VACUUM vs OPTIMIZE vs RESTORE

| | VACUUM | OPTIMIZE | RESTORE |
|---|---|---|---|
| Change les données lisibles ? | Non | Non | **Oui** |
| Écrit dans le log ? | Oui (infos d'audit visibles dans `DESCRIBE HISTORY`) | Oui (nouvelle version) | Oui (nouvelle version) |
| `dataChange` | — | `false` | `true` |
| Effet sur le time travel | **Réduit** la fenêtre | Aucun (les anciens fichiers restent jusqu'au VACUUM) | Aucun (historique conservé) |
| Idempotent | Oui | Oui (bin-packing) | Oui pour une même cible |

### mergeSchema vs overwriteSchema

| | `mergeSchema` | `overwriteSchema` |
|---|---|---|
| Mode d'écriture | append ou overwrite | **overwrite** uniquement |
| Effet | **Ajoute** les nouvelles colonnes | **Remplace** schéma (et partitionnement) |
| Colonnes existantes | Conservées | Peuvent disparaître / changer de type |

## Pièges d'examen
- `VACUUM` supprime le **log** → faux, il supprime des **fichiers de données**.
- `VACUUM` sans conséquence → faux : time travel impossible vers les versions dont les fichiers ont été retirés de la table depuis plus de 7 jours.
- Le log est conservé 7 jours → faux : **30 jours** ; c'est la rétention des fichiers supprimés qui est de 7 jours.
- `RESTORE` efface les versions postérieures → faux, il **ajoute** un commit.
- `RESTORE` est transparent pour un stream aval → faux : `dataChange = true`, retraitement/doublons possibles.
- `OPTIMIZE` modifie ou dédoublonne les données → faux, il réécrit seulement la disposition.
- Utiliser `ZORDER BY` sur une table en liquid clustering → impossible.
- `mergeSchema` pour changer le type d'une colonne → non : type widening ou réécriture `overwriteSchema`.
- `overwriteSchema` sur un append → non, il va avec un **overwrite**.
- `RENAME COLUMN` / `DROP COLUMN` sans column mapping → erreur.
- Désactiver la vérification de schéma pour « corriger » un mismatch → on ne désactive pas l'enforcement ; on fait évoluer le schéma.
- Predictive Optimization sur une table **external** → non, managées UC uniquement.
- Sous-requête dans `VERSION AS OF (SELECT max(version) …)` → non supporté.

## Questions flash
1. Où Delta stocke-t-il la liste des fichiers qui composent une version ?
<details><summary>Réponse</summary>

Dans le journal `_delta_log` : commits JSON (actions add/remove/metadata) agrégés périodiquement en checkpoints Parquet.
</details>

2. Quel est le niveau d'isolation par défaut et que garantit-il ?
<details><summary>Réponse</summary>

WriteSerializable : écritures sérialisables, lectures sur snapshot ; les appends purs n'entrent pas en conflit.
</details>

3. Deux syntaxes courtes pour lire la version 7 ?
<details><summary>Réponse</summary>

`SELECT * FROM t VERSION AS OF 7` et `SELECT * FROM t@v7` (PySpark : `.option("versionAsOf", 7)`).
</details>

4. Quel privilège exige `RESTORE` et que voit-on ensuite dans l'historique ?
<details><summary>Réponse</summary>

`MODIFY` ; une nouvelle version d'opération `RESTORE`, les versions intermédiaires restant visibles.
</details>

5. Comment garder 30 jours de time travel fiable ?
<details><summary>Réponse</summary>

`delta.deletedFileRetentionDuration = 'interval 30 days'` (et `logRetentionDuration` ≥ 30 jours, défaut 30).
</details>

6. Que fait `VACUUM t DRY RUN` ?
<details><summary>Réponse</summary>

Liste (jusqu'à 1 000) fichiers qui seraient supprimés, sans rien supprimer.
</details>

7. Pourquoi `VACUUM t` avec un seuil de 1 heure échoue-t-il ?
<details><summary>Réponse</summary>

Safety check `spark.databricks.delta.retentionDurationCheck.enabled` : seuil < 7 jours refusé (risque de supprimer des fichiers non commités).
</details>

8. Un deuxième `OPTIMIZE` juste après le premier : que se passe-t-il ?
<details><summary>Réponse</summary>

Rien à compacter : le bin-packing est idempotent.
</details>

9. Un append DataFrame contient une colonne inconnue de la table : comportement par défaut et correctif ciblé ?
<details><summary>Réponse</summary>

Rejet (schema mismatch, aucune donnée écrite) ; ajouter `.option("mergeSchema", "true")` à cette écriture.
</details>

10. Quelle différence entre deep et shallow clone ?
<details><summary>Réponse</summary>

Deep copie données et métadonnées (indépendant) ; shallow copie les métadonnées et référence les fichiers source (dépendant, pour tests).
</details>

## Points non confirmés
- Un `TIMESTAMP AS OF` antérieur à la première version ou postérieur au dernier commit provoque une erreur : comportement connu de Delta, non décrit sur la page *history* actuelle.
- Un append DataFrame avec **moins** de colonnes que la table remplit les colonnes absentes avec `NULL` : règle historique de Delta, non décrite sur la page *schema enforcement* actuelle.

## Sources
- https://docs.databricks.com/aws/en/delta/ — Delta format par défaut, Parquet + transaction log, protocole ouvert, ne pas toucher aux fichiers
- https://docs.databricks.com/aws/en/delta/history — DESCRIBE HISTORY, time travel, rétentions, DBR 18.0 / 12.2, RESTORE, métriques, streaming, checkpoints
- https://docs.databricks.com/aws/en/delta/vacuum — VACUUM écrit des infos d'audit dans le log (DESCRIBE HISTORY), seuil par propriété de table
- https://docs.databricks.com/aws/en/sql/language-manual/delta-vacuum — VACUUM FULL/LITE/DRY RUN, safety check, ce qui est supprimé
- https://docs.databricks.com/aws/en/sql/language-manual/delta-optimize — OPTIMIZE, WHERE, ZORDER, FULL, idempotence, taille cible 1 Go
- https://docs.databricks.com/aws/en/tables/schema-enforcement — règles d'enforcement INSERT / MERGE
- https://docs.databricks.com/aws/en/delta/update-schema — mergeSchema, WITH SCHEMA EVOLUTION, overwriteSchema, column mapping, autoMerge
- https://docs.databricks.com/aws/en/optimizations/isolation-level — isolation, conflits, métadonnées
- https://docs.databricks.com/aws/en/optimizations/isolation/isolation-levels — WriteSerializable vs Serializable, concurrence optimiste
- https://docs.databricks.com/aws/en/delta/deletion-vectors — deletion vectors, REORG PURGE
- https://docs.databricks.com/aws/en/optimizations/predictive-optimization — opérations (OPTIMIZE, VACUUM, ANALYZE, REFRESH INDEX), tables managées, activation, SKU
- https://docs.databricks.com/aws/en/delta/clone — deep / shallow clone
