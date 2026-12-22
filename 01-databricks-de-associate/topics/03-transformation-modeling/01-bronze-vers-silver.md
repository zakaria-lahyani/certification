# Bronze vers Silver : nulls, types, écriture — Databricks DE Associate
> Fiche détaillée du sujet « Bronze vers Silver » de la mind map de [03 — Transformation](../03-transformation-modeling.md). Section(s) du guide officiel : **3. Data Transformation and Modeling** — « Implement data cleaning by reading bronze tables with PySpark/SQL, cleaning nulls, standardizing data types, and writing to new silver tables ».

## L'essentiel en 5 lignes
- Le Silver, c'est le bronze **lu, filtré, typé, normalisé, dédoublonné puis écrit** : chaque colonne reçoit son vrai type, les clés NULL sont écartées.
- NULL : `dropna` supprime des lignes, `fillna` remplace (ignore en silence les colonnes d'un autre type), `coalesce` prend le premier non-NULL.
- Types : `cast` **échoue** sur une valeur invalide quand ANSI est actif (serverless, SQL warehouses, DBR 17.0+) ; `try_cast` renvoie **NULL**.
- Dates : `to_date` / `to_timestamp` avec un **pattern** (`dd/MM/yyyy`, `HH:mm:ss`) ; `MM` = mois, `mm` = minutes.
- Écrire : `CREATE OR REPLACE` (atomique, historique gardé), `INSERT`, `REPLACE WHERE`, `MERGE` (une ligne source par cible), `saveAsTable` (défaut `errorifexists`).

## Le pattern complet en PySpark et en SQL
Lire → filtrer les clés NULL → typer → normaliser le texte → remplir les NULL → garder la dernière version → écrire.

```python
from pyspark.sql import functions as F, Window as W
bronze = spark.read.table("main.bronze.orders")
w = W.partitionBy("order_id").orderBy(F.desc("ingest_ts"))
silver = (bronze
  .filter(F.col("order_id").isNotNull())                         # clé obligatoire
  .withColumn("order_id", F.col("order_id").cast("bigint"))
  .withColumn("amount",   F.col("amount").cast("decimal(10,2)"))
  .withColumn("order_ts", F.to_timestamp("order_ts", "yyyy-MM-dd HH:mm:ss"))
  .withColumn("status",   F.upper(F.trim("status")))
  .fillna({"country": "UNKNOWN"})                                # dict = par colonne
  .withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn"))  # dernière version
silver.write.mode("overwrite").saveAsTable("main.silver.orders")
```
```sql
CREATE OR REPLACE TABLE main.silver.orders AS
SELECT CAST(order_id AS BIGINT)                          AS order_id,
       CAST(amount AS DECIMAL(10,2))                     AS amount,
       to_timestamp(order_ts, 'yyyy-MM-dd HH:mm:ss')     AS order_ts,
       upper(trim(status))                               AS status,
       coalesce(country, 'UNKNOWN')                      AS country
FROM main.bronze.orders
WHERE order_id IS NOT NULL
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY ingest_ts DESC) = 1;
```
- `SELECT DISTINCT` (toutes les colonnes) ≠ dédoublonnage sur la clé : deux versions d'une même commande avec un montant différent survivent à un `DISTINCT` ([fiche 04](04-dedup-et-agregats.md)).

## 1. Lire le bronze
```python
bronze = spark.read.table("main.bronze.orders")        # = spark.table("main.bronze.orders")
bronze_stream = spark.readStream.table("main.bronze.orders")   # lecture incrémentale (append-only)
```
```sql
SELECT * FROM main.bronze.orders;
SELECT * FROM STREAM(main.bronze.orders);   -- dans une streaming table / un pipeline
```
- Nom à **3 niveaux** `catalog.schema.table` en Unity Catalog ; Databricks recommande de référencer les tables **par nom**, pas par chemin.
- Le bronze garde souvent tout en `STRING` (ou en `VARIANT`) + des colonnes techniques (`_rescued_data` d'Auto Loader, `ingest_ts`, `_metadata.file_path`) : le silver est l'endroit où l'on **type** et **valide**.

## 2. Les NULL
### 2.1 Supprimer des lignes : `dropna` = `na.drop`
```python
df.dropna()                                   # how="any" : une seule colonne NULL suffit à supprimer la ligne
df.dropna(how="all")                          # supprime si TOUTES les colonnes sont NULL
df.dropna(thresh=3)                           # garde les lignes ayant au moins 3 valeurs non-NULL (thresh prime sur how)
df.na.drop(subset=["order_id", "customer_id"])# ne regarde que ces colonnes
df.filter(F.col("order_id").isNotNull())      # équivalent ciblé, souvent plus lisible
```
```sql
SELECT * FROM bronze WHERE order_id IS NOT NULL AND customer_id IS NOT NULL;
```
- Signature : `dropna(how='any', thresh=None, subset=None)`. `thresh` **remplace** `how` quand il est fourni.
- `NaN` (float) est traité comme une valeur manquante par `dropna`/`fillna` sur les colonnes flottantes ; `isnan()` le teste explicitement (`isNull()` ne le voit pas).

### 2.2 Remplacer des valeurs : `fillna` = `na.fill`
```python
df.fillna(0)                                  # TOUTES les colonnes numériques ; les strings sont ignorées
df.fillna("UNKNOWN", subset=["country"])      # seulement country (si c'est une string)
df.fillna({"country": "UNKNOWN", "qty": 0})   # dict : une valeur par colonne ; subset est ignoré
df.fillna(False, subset=["is_vip"])           # booléens acceptés
```
- Valeur acceptée : `int`, `float`, `str`, `bool` ou `dict`. Une colonne dont le type ne correspond pas à la valeur est **ignorée sans erreur** (`fillna(0)` sur une string ne fait rien).
- Avec un **dict**, l'argument `subset` est ignoré.
- `fillna` ne touche pas les colonnes `date`/`timestamp` avec une valeur scalaire non compatible → utiliser `coalesce(col, lit(...))`.

### 2.3 Remplacer une valeur par une autre : `replace` = `na.replace`
```python
df.replace("N/A", None, subset=["country"])            # 'N/A' → NULL
df.na.replace({"FR": "France", "DE": "Germany"}, subset=["country"])
```
```sql
SELECT nullif(country, 'N/A') AS country FROM bronze;   -- NULL si égal à 'N/A'
```

### 2.4 Fonctions NULL côté SQL / `functions`

| Fonction | Rôle | Exemple |
|---|---|---|
| `coalesce(a, b, ...)` | Premier argument non-NULL | `coalesce(country, 'UNKNOWN')` |
| `ifnull(a, b)` = `nvl(a, b)` | `coalesce` à 2 arguments | `nvl(qty, 0)` |
| `nvl2(a, b, c)` | `b` si `a` non-NULL, sinon `c` | `nvl2(email, 'ok', 'missing')` |
| `nullif(a, b)` | NULL si `a = b` | `nullif(trim(c), '')` (chaîne vide → NULL) |
| `isnull(a)` / `isnotnull(a)` | Test | `a IS NULL` |
| `a <=> b` | Égalité **null-safe** (`NULL <=> NULL` = true) | PySpark : `col.eqNullSafe(other)` |

```python
from pyspark.sql import functions as F
df.withColumn("country", F.coalesce("country", "country_fallback", F.lit("UNKNOWN")))
df.withColumn("email", F.when(F.trim("email") == "", None).otherwise(F.col("email")))
df.select([F.count(F.when(F.col(c).isNull(), 1)).alias(c) for c in df.columns])  # nb de NULL par colonne
```
- `F.coalesce` prend des **colonnes** : une constante doit passer par `F.lit(...)` (un nom de colonne en string est interprété comme une colonne).
- Agrégats : `count(col)`, `sum`, `avg`, `min`, `max` **ignorent** les NULL ; `count(*)` compte toutes les lignes. `NULL + 1 = NULL`, `NULL = NULL` → NULL (donc filtré par `WHERE`).

## 3. Les types
### 3.1 `cast` et la syntaxe `::`
```python
df.withColumn("order_id", F.col("order_id").cast("bigint"))
df.withColumn("amount",   F.col("amount").cast("decimal(10,2)"))
from pyspark.sql.types import IntegerType
df.withColumn("qty", F.col("qty").cast(IntegerType()))
df.selectExpr("CAST(order_id AS BIGINT) AS order_id", "amount::decimal(10,2) AS amount")
```
```sql
SELECT CAST(order_id AS BIGINT), amount::DECIMAL(10,2), CAST(order_dt AS DATE) FROM bronze;
```
- Types courants : `STRING`, `INT`, `BIGINT`, `DOUBLE`, `DECIMAL(p,s)` (montants : jamais `DOUBLE`), `BOOLEAN`, `DATE`, `TIMESTAMP` (avec fuseau de session), `TIMESTAMP_NTZ` (sans fuseau), `ARRAY<T>`, `MAP<K,V>`, `STRUCT<...>`, `VARIANT` (semi-structuré).
- `DECIMAL(10,2)` = 10 chiffres au total dont 2 après la virgule. Une valeur qui dépasse la précision → **erreur** en ANSI, NULL sinon.

### 3.2 ANSI mode et `try_cast`

| Situation | ANSI actif (`spark.sql.ansi.enabled=true`) | ANSI inactif |
|---|---|---|
| `CAST('abc' AS INT)` | **Erreur** `CAST_INVALID_INPUT` | NULL |
| `try_cast('abc' AS INT)` | NULL | NULL |
| Division par zéro `1/0` | **Erreur** (`try_divide` → NULL) | NULL |
| Dépassement d'entier | **Erreur** (`try_add`, `try_multiply`) | Valeur « enroulée » |
| `to_date('31/12/2016')` sans format | **Erreur** | NULL |

- ANSI est **actif par défaut** : serverless (`spark.sql.ansi.enabled` = `true`, l'une des 6 confs modifiables), SQL warehouses (`ANSI_MODE`), Spark 4.0 / **DBR 17.0+**. Sur les DBR plus anciens en classic, il est désactivé par défaut.
- PySpark : `F.expr("try_cast(amount AS DECIMAL(18,2))")` fonctionne partout ; `Column.try_cast("int")` existe à partir de **Spark 4.0**.
- Famille `try_*` : `try_cast`, `try_divide`, `try_add`, `try_subtract`, `try_multiply`, `try_element_at`, `try_to_timestamp`, `try_to_number`, `try_to_date` (listée par Databricks comme fonction liée de `to_date`).

### 3.3 Dates et timestamps
```python
df = (df.withColumn("order_date", F.to_date("order_date", "dd/MM/yyyy"))
  .withColumn("order_ts",   F.to_timestamp("order_ts", "yyyy-MM-dd HH:mm:ss"))
  .withColumn("label",      F.date_format("order_ts", "yyyy-MM"))          # timestamp → string
  .withColumn("epoch",      F.unix_timestamp("order_ts"))                   # secondes depuis 1970
  .withColumn("from_epoch", F.from_unixtime("epoch").cast("timestamp")))
```
```sql
SELECT to_date('31/12/2016', 'dd/MM/yyyy'),            -- 2016-12-31
       to_date('2009-07-30 04:17:52'),                 -- sans format : yyyy-MM-dd[ HH:mm:ss] → 2009-07-30
       to_timestamp('2026-12-21 08:30', 'yyyy-MM-dd HH:mm'),
       date_format(current_timestamp(), 'dd/MM/yyyy HH:mm'),
       try_cast('not-a-date' AS DATE);                 -- NULL
```
- **Sans format**, `to_date(expr)` = `CAST(expr AS DATE)` : l'entrée doit être `yyyy-MM-dd` (ou `yyyy-MM-dd HH:mm:ss`). Tout autre format **exige** `fmt`.
- Entrée mal formée : erreur `CAST_INVALID_INPUT` (sans format) ou `CANNOT_PARSE_TIMESTAMP` (avec format) quand ANSI est actif ; NULL si ANSI est inactif. Pour un NULL garanti : `try_cast` / `try_to_timestamp`.
- Patterns (datetime patterns Spark) :

| Lettre | Sens | Exemple |
|---|---|---|
| `yyyy` | Année | 2026 |
| `MM` / `MMM` | Mois numérique / abrégé | 12 / Dec |
| `dd` | Jour du mois | 21 |
| `HH` | Heure 0-23 | 08 |
| `hh` + `a` | Heure 1-12 + AM/PM | 08 AM |
| `mm` | **Minutes** (piège avec `MM`) | 30 |
| `ss` / `SSS` | Secondes / millisecondes | 05 / 123 |
| `E` | Jour de la semaine | Mon |
| `XXX` / `Z` | Décalage horaire | +01:00 |

- Fuseau : `spark.sql.session.timeZone` (serverless : `Etc/UTC` par défaut, modifiable). Parser : `spark.sql.legacy.timeParserPolicy` (`CORRECTED` par défaut en serverless).

### 3.4 Nettoyer le texte

| Besoin | PySpark | SQL |
|---|---|---|
| Espaces | `F.trim`, `F.ltrim`, `F.rtrim` | `trim(c)` |
| Casse | `F.upper`, `F.lower`, `F.initcap` | `upper`, `lower`, `initcap` |
| Regex | `F.regexp_replace(c, "[^0-9]", "")`, `F.regexp_extract(c, r"(\d+)", 1)` | `regexp_replace`, `regexp_extract` |
| Sous-chaîne | `F.substring(c, 1, 3)` (**base 1**) | `substring(c, 1, 3)` / `left(c, 3)` |
| Concaténer | `F.concat`, `F.concat_ws("-", a, b)` | `concat`, `concat_ws`, `a \|\| b` |
| Remplir | `F.lpad(c, 5, "0")` | `lpad(c, 5, '0')` |

- `concat` renvoie NULL si **un** argument est NULL ; `concat_ws` **saute** les NULL.

### 3.5 Données semi-structurées (rappel)
```python
from pyspark.sql.types import StructType, StructField, StringType, IntegerType
schema = "id INT, address STRUCT<city: STRING, zip: STRING>"
df.withColumn("j", F.from_json("raw", schema)).select("j.id", "j.address.city")
```
```sql
SELECT from_json(raw, 'id INT, city STRING').city, raw:address.city::STRING FROM bronze;  -- raw:... = chemin JSON
SELECT parse_json(raw):address.city::STRING FROM bronze;                              -- VARIANT
```
- `from_json` avec un schéma : un JSON qui ne respecte pas le schéma donne des champs NULL (mode PERMISSIVE par défaut).

## 4. Écrire la table silver
### 4.1 CTAS et `CREATE OR REPLACE TABLE`
```sql
CREATE TABLE IF NOT EXISTS main.silver.orders AS SELECT ...;   -- ne fait rien si la table existe
CREATE OR REPLACE TABLE main.silver.orders
COMMENT 'Commandes nettoyées'
TBLPROPERTIES ('delta.enableChangeDataFeed' = 'true')
AS SELECT CAST(order_id AS BIGINT) AS order_id, ... FROM main.bronze.orders WHERE order_id IS NOT NULL;
```
- Schéma **déduit** de la requête ; table **Delta managée** par défaut en Unity Catalog.
- CTAS **n'accepte pas** la clause de contraintes (PK/FK) ; on ajoute `CHECK` / `NOT NULL` ensuite par `ALTER TABLE` ([fiche 07](07-qualite-des-donnees.md)).
- `CREATE OR REPLACE` : **atomique**, remplace données **et** schéma, l'**historique Delta est conservé** (`DESCRIBE HISTORY`, `RESTORE`), les lecteurs concurrents continuent de lire l'ancienne version. `DROP` + `CREATE` = anti-pattern (fenêtre sans table, historique perdu).

### 4.2 `INSERT INTO`, `INSERT OVERWRITE`, `REPLACE WHERE`, `BY NAME`
```sql
INSERT INTO main.silver.orders SELECT ...;                       -- ajoute (doublons si on rejoue)
INSERT INTO main.silver.orders BY NAME SELECT amount, order_id;  -- associe par nom (DBR 13.3 LTS+)
INSERT INTO main.silver.orders (order_id, amount) VALUES (1, 9.99);  -- colonnes non citées → NULL / DEFAULT
INSERT OVERWRITE main.silver.orders SELECT ...;                  -- tronque puis insère (schéma conservé)
INSERT INTO main.silver.orders REPLACE WHERE order_date >= '2026-12-01'
SELECT * FROM staging WHERE order_date >= '2026-12-01';          -- overwrite sélectif (Delta)
```
- Sans liste de colonnes ni `BY NAME`, `INSERT` associe **par position**.
- `INSERT OVERWRITE` sans partition : la table est **tronquée** avant l'insertion ; le schéma Delta est **appliqué** (schema enforcement) : une colonne en trop → erreur, sauf schema evolution.
- `REPLACE WHERE` : toutes les lignes de la requête doivent satisfaire le prédicat, sinon l'insertion **échoue sans rien écrire**.
- Récents (culture) : `INSERT ... REPLACE USING` (DBR 16.3+), `REPLACE ON` (DBR 17.1+), `INSERT WITH SCHEMA EVOLUTION` (DBR 18.1+).

### 4.3 `MERGE INTO` (upsert)
```sql
MERGE INTO main.silver.customers AS t
USING (SELECT * FROM updates
       QUALIFY row_number() OVER (PARTITION BY customer_id ORDER BY updated_at DESC) = 1) AS s
ON t.customer_id = s.customer_id
WHEN MATCHED AND s.op = 'DELETE' THEN DELETE
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED AND s.op <> 'DELETE' THEN INSERT *          -- = WHEN NOT MATCHED BY TARGET
WHEN NOT MATCHED BY SOURCE THEN DELETE;                        -- cibles absentes de la source (DBR 12.2 LTS+)
```
```python
from delta.tables import DeltaTable
t = DeltaTable.forName(spark, "main.silver.customers")
(t.alias("t").merge(src.alias("s"), "t.customer_id = s.customer_id")
  .whenMatchedDelete(condition="s.op = 'DELETE'")
  .whenMatchedUpdateAll()                         # = UPDATE SET *
  .whenNotMatchedInsertAll()                      # = INSERT *
  .whenNotMatchedBySourceDelete()
  .execute())
```
Règles à connaître :
- **Une seule ligne source** peut matcher une ligne cible, sinon erreur `DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE` (exception : un `DELETE` inconditionnel tolère plusieurs correspondances). → Dédoublonner la source (`row_number`/`QUALIFY`).
- DBR 16.0+ : la détection des correspondances multiples tient compte des conditions `ON` **et** `WHEN MATCHED` ; DBR 15.4 LTS et moins : seulement `ON`.
- Clauses du même type évaluées **dans l'ordre** ; toutes sauf la dernière doivent avoir une condition (`NON_LAST_MATCHED_CLAUSE_OMIT_CONDITION`).
- `WHEN MATCHED` : `UPDATE` ou `DELETE`. `WHEN NOT MATCHED [BY TARGET]` : `INSERT` uniquement (colonnes non listées → NULL). `WHEN NOT MATCHED BY SOURCE` : `UPDATE` ou `DELETE`, **sans référencer la source** (littéraux ou colonnes cible).
- `UPDATE SET *` / `INSERT *` associent **par nom** ; la source doit avoir les mêmes colonnes, sinon erreur d'analyse (sauf schema evolution). Variante `UPDATE SET * EXCEPT (c)` / `INSERT * EXCEPT (c)` : les colonnes exclues sont mises à NULL côté insertion.
- Schema evolution : `MERGE WITH SCHEMA EVOLUTION INTO ...` disponible à partir de DBR 15.2 (référence SQL `MERGE INTO`), donc en 15.4 LTS, première LTS concernée (page *schema evolution*) ; Python `.withSchemaEvolution()` (DBR 16.0+). Ancienne méthode, déconseillée en prod : `spark.databricks.delta.schema.autoMerge.enabled=true`.
- **Insert-only merge** (dédoublonnage contre la cible) : seulement `WHEN NOT MATCHED THEN INSERT *` → les clés déjà présentes sont ignorées ; les doublons **internes** à la source sont quand même insérés.

### 4.4 Écrire depuis PySpark : `saveAsTable`, `insertInto`, `writeTo`
```python
silver.write.mode("overwrite").saveAsTable("main.silver.orders")          # remplace les données
silver.write.mode("append").saveAsTable("main.silver.orders")             # ajoute (résolution PAR NOM)
silver.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("main.silver.orders")
silver.write.mode("append").option("mergeSchema", "true").saveAsTable("main.silver.orders")
silver.write.mode("overwrite").option("replaceWhere", "order_date >= '2026-12-01'").saveAsTable("main.silver.orders")
silver.write.insertInto("main.silver.orders")                              # résolution PAR POSITION !
silver.writeTo("main.silver.orders").createOrReplace()                     # API v2 (= CREATE OR REPLACE)
```

| Mode | Table absente | Table présente |
|---|---|---|
| `errorifexists` / `error` (**défaut**) | Créée | **Erreur** |
| `append` | Créée | Lignes ajoutées |
| `overwrite` | Créée | Données remplacées (schéma conservé sauf `overwriteSchema`) |
| `ignore` | Créée | **Rien** (aucune erreur) |

- `saveAsTable` en `append` résout les colonnes **par nom** ; `insertInto` les résout **par position** (ignore les noms) : un ordre différent mélange les valeurs.
- Format par défaut sur Databricks : **Delta**. `mergeSchema` ajoute les nouvelles colonnes ; `overwriteSchema` remplace schéma et partitionnement (incompatible avec le dynamic partition overwrite).

## Tableaux de comparaison / de décision

| Besoin | Choix |
|---|---|
| Écarter les lignes sans clé | `filter(col.isNotNull())` / `WHERE k IS NOT NULL` / `dropna(subset=[k])` |
| Valeur par défaut par colonne | `fillna({...})` ou `coalesce(c, lit(...))` |
| Chaîne vide → NULL | `nullif(trim(c), '')` / `when(trim(c) == "", None)` |
| Conversion qui ne doit jamais planter | `try_cast` / `try_to_timestamp` |
| Reconstruire toute la table silver | `CREATE OR REPLACE TABLE ... AS` / `mode("overwrite")` |
| Ajouter un lot de nouvelles lignes | `INSERT INTO` / `mode("append")` |
| Remplacer une plage (un mois) | `REPLACE WHERE` / `option("replaceWhere", ...)` |
| Appliquer inserts + updates + deletes | `MERGE INTO` |
| Supprimer les cibles absentes du snapshot source | `WHEN NOT MATCHED BY SOURCE THEN DELETE` |

| | `cast` | `try_cast` |
|---|---|---|
| Valeur invalide, ANSI on | Erreur, la requête échoue | NULL |
| Valeur invalide, ANSI off | NULL | NULL |
| Usage | Données déjà propres, on veut être alerté | Bronze sale, on isole les NULL ensuite (quarantaine) |

## Pièges d'examen
- `fillna(0)` sur une colonne string, `fillna("X")` sur une colonne int : **ignorés** sans erreur.
- `fillna(value, subset=...)` avec un dict : `subset` ignoré.
- `dropna()` sans argument supprime une ligne dès qu'**une** colonne est NULL (`how="any"`), pas seulement la clé.
- Croire que `CAST('abc' AS INT)` renvoie NULL sur serverless : **erreur** (ANSI) → `try_cast`.
- `to_date('31/12/2016')` sans format : erreur (ou NULL sans ANSI) ; il faut `'dd/MM/yyyy'`.
- `'yyyy-mm-dd'` : `mm` = minutes ; le mois s'écrit `MM`.
- `F.coalesce("c", "UNKNOWN")` : `"UNKNOWN"` est pris pour un **nom de colonne** → `F.lit("UNKNOWN")`.
- `concat(a, NULL)` = NULL ; `concat_ws` ignore les NULL.
- MERGE avec une source non dédoublonnée → échec si plusieurs lignes source matchent la même cible.
- Insert-only MERGE pour dédoublonner : les doublons **dans** la source passent quand même.
- `WHEN NOT MATCHED BY SOURCE THEN UPDATE SET c = s.c` : interdit, la source n'existe pas pour ces lignes.
- `mode("overwrite")` ne change pas le schéma sans `overwriteSchema=true` ; `mode` par défaut = erreur si la table existe.
- `insertInto` aligne **par position** ; `saveAsTable(append)` par **nom**.
- `DROP TABLE` + `CREATE` au lieu de `CREATE OR REPLACE` : historique perdu, non atomique.

## Questions flash
1. Que renvoie `df.dropna(thresh=2)` ?
<details><summary>Réponse</summary>

Les lignes ayant **au moins 2 valeurs non-NULL** ; `thresh` remplace `how`.
</details>

2. `df.fillna(0, subset=["country", "qty"])` avec `country` string et `qty` int : quel effet ?
<details><summary>Réponse</summary>

Seule `qty` est remplie ; `country` est ignorée silencieusement (type incompatible).
</details>

3. Sur serverless, que fait `SELECT CAST('12,5' AS DOUBLE)` ?
<details><summary>Réponse</summary>

Erreur `CAST_INVALID_INPUT` (ANSI actif). `try_cast('12,5' AS DOUBLE)` renverrait NULL.
</details>

4. Quel pattern pour parser `21/12/2026 08:30` ?
<details><summary>Réponse</summary>

`to_timestamp(c, 'dd/MM/yyyy HH:mm')`.
</details>

5. Comment transformer une chaîne vide en NULL en SQL ?
<details><summary>Réponse</summary>

`nullif(trim(c), '')`.
</details>

6. Quel est le mode d'écriture par défaut de `df.write.saveAsTable("t")` si `t` existe ?
<details><summary>Réponse</summary>

`errorifexists` : l'écriture échoue.
</details>

7. Quelle différence entre `saveAsTable` (append) et `insertInto` ?
<details><summary>Réponse</summary>

`saveAsTable` associe les colonnes **par nom**, `insertInto` **par position**.
</details>

8. Quelle clause MERGE supprime les lignes cibles absentes de la source, et depuis quel DBR ?
<details><summary>Réponse</summary>

`WHEN NOT MATCHED BY SOURCE THEN DELETE`, DBR 12.2 LTS+ (et Databricks SQL).
</details>

9. Pourquoi préférer `CREATE OR REPLACE TABLE` à `DROP` + `CREATE` ?
<details><summary>Réponse</summary>

Atomique (pas de fenêtre sans table, les lecteurs continuent), historique Delta conservé (`RESTORE` possible).
</details>

10. Un MERGE échoue avec `DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE`. Correctif ?
<details><summary>Réponse</summary>

Dédoublonner la source sur la clé de jointure (ex. `QUALIFY row_number() OVER (PARTITION BY k ORDER BY ts DESC) = 1`).
</details>

## Sources
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.dropna.html — `how`, `thresh`, `subset`
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.fillna.html — types ignorés, dict
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrameWriter.saveAsTable.html — modes, résolution par nom vs `insertInto`
- https://spark.apache.org/docs/latest/sql-ref-datetime-pattern.html — patterns de date
- https://docs.databricks.com/aws/en/sql/language-manual/functions/to_date — format par défaut, erreurs `CAST_INVALID_INPUT` / `CANNOT_PARSE_TIMESTAMP`
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-ansi-compliance — ANSI par défaut, `try_*`
- https://docs.databricks.com/aws/en/spark/conf — confs serverless (`ansi.enabled`, `session.timeZone`, `timeParserPolicy`)
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-dml-insert-into — `INSERT INTO/OVERWRITE`, `BY NAME`, `REPLACE WHERE/USING/ON`
- https://docs.databricks.com/aws/en/delta/merge — MERGE, `NOT MATCHED BY SOURCE`, insert-only merge, API Python
- https://docs.databricks.com/aws/en/sql/language-manual/delta-merge-into — syntaxe complète, `EXCEPT`, erreurs, `WITH SCHEMA EVOLUTION`
- https://docs.databricks.com/aws/en/delta/update-schema — `mergeSchema`, `overwriteSchema`, schema evolution dans MERGE
- https://docs.databricks.com/aws/en/delta/drop-table — `CREATE OR REPLACE` vs `DROP` + `CREATE`
- https://docs.databricks.com/aws/en/delta/selective-overwrite — `replaceWhere`
- https://docs.databricks.com/aws/en/tables/constraints — CTAS sans clause de contraintes
