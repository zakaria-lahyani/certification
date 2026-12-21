# Dédoublonnage et agrégats — Databricks DE Associate
> Fiche détaillée du sujet « Dedup et agrégats » de la mind map de [03 — Transformation](../03-transformation-modeling.md). Section(s) du guide officiel : **3. Data Transformation and Modeling** — « Perform data deduplication operations and aggregate operations on DataFrames, such as count, approximate count distinct, and mean, summary ».

## L'essentiel en 5 lignes
- Dédoublonner, c'est choisir **quelle** ligne garder : identique partout → `distinct` ; une par clé, la plus récente → `row_number`.
- `distinct()` = `dropDuplicates()` = `SELECT DISTINCT *` ; `dropDuplicates(["k"])` garde une ligne par clé **sans garantir laquelle**.
- `row_number` (1, 2, 3) garantit une ligne par clé ; `rank` (1, 1, 3) et `dense_rank` (1, 1, 2) gardent les ex aequo.
- `count(*)` compte toutes les lignes, `count(col)` ignore les NULL ; `approx_count_distinct` = HyperLogLog++, 5 % d'erreur par défaut.
- `describe()` : count, mean, stddev, min, max ; `summary()` ajoute 25, 50 et 75 % ; résultats en string. `pivot` : valeurs → colonnes.

## 1. Doublons exacts : `distinct` / `dropDuplicates()`
```python
df.distinct()                   # toutes les colonnes
df.dropDuplicates()             # identique à distinct()
df.drop_duplicates()            # alias snake_case
df.select("country").distinct() # valeurs distinctes d'une colonne
```
```sql
SELECT DISTINCT * FROM bronze_orders;
SELECT DISTINCT country FROM bronze_orders;
```
- Deux versions d'une même commande qui diffèrent sur **une** colonne (montant, `ingest_ts`) sont **gardées toutes les deux** : `DISTINCT` ne dédoublonne pas sur une clé.
- Coût : un shuffle sur toutes les colonnes ([fiche 05](05-tuning-spark.md)).

## 2. Doublons sur une clé : `dropDuplicates(subset)`
```python
df.dropDuplicates(["order_id"])                 # 1 ligne par order_id, laquelle ? non garantie
df.dropDuplicates(["order_id", "line_no"])
```
- Toutes les colonnes sont conservées, mais la ligne gardée dépend de l'ordre de traitement des partitions : un `orderBy` **avant** ne garantit rien.
- Pas d'équivalent SQL direct : utiliser `QUALIFY row_number()` (section 3).
- **Streaming** : `dropDuplicates` garde en état **toutes** les clés vues → l'état croît sans fin. Le borner :
```python
(spark.readStream.table("bronze_events")
   .withWatermark("event_ts", "10 minutes")
   .dropDuplicates(["event_id", "event_ts"])          # colonne de watermark incluse dans les clés
)
stream.withWatermark("event_ts", "1 hour").dropDuplicatesWithinWatermark(["event_id"])   # Spark 3.5+
```

## 3. Garder la dernière version : fonctions de fenêtre
### 3.1 Le pattern
```python
from pyspark.sql import functions as F, Window as W
w = W.partitionBy("customer_id").orderBy(F.col("updated_at").desc(), F.col("ingest_ts").desc())
latest = (df.withColumn("rn", F.row_number().over(w))
            .filter(F.col("rn") == 1)
            .drop("rn"))
```
```sql
SELECT * FROM customers_raw
QUALIFY row_number() OVER (PARTITION BY customer_id ORDER BY updated_at DESC, ingest_ts DESC) = 1;

-- Sans QUALIFY (SQL standard) :
SELECT * EXCEPT (rn) FROM (
  SELECT *, row_number() OVER (PARTITION BY customer_id ORDER BY updated_at DESC) AS rn
  FROM customers_raw) WHERE rn = 1;
```
- Ajouter une colonne de **départage** (ex. `ingest_ts`, numéro de fichier) dans l'`ORDER BY` : en cas d'égalité sur `updated_at`, `row_number` choisit arbitrairement.
- `QUALIFY` filtre sur le résultat d'une fonction de fenêtre, comme `HAVING` pour un agrégat.
- Alternative par agrégat : `max_by(struct(*), updated_at)` / `F.max_by(F.struct(*df.columns), "updated_at")` (Spark 3.3+) puis `select("r.*")`.

### 3.2 `row_number`, `rank`, `dense_rank` et les autres
Valeurs triées : 100, 100, 90.

| Fonction | Résultat | Usage |
|---|---|---|
| `row_number()` | 1, 2, 3 | **Dédoublonnage** : exactement une ligne par rang 1 |
| `rank()` | 1, 1, 3 | Classement avec **trous** après les ex aequo |
| `dense_rank()` | 1, 1, 2 | Classement **sans trou** (« top 3 des montants distincts ») |
| `percent_rank()` / `cume_dist()` | 0, 0, 1 / 0.67, 0.67, 1 | Rang relatif |
| `ntile(4)` | Quartile 1..4 | Segmenter |
| `lag(c, 1)` / `lead(c, 1)` | Valeur précédente / suivante | Écarts entre événements |
| `first(c)` / `last(c, ignorenulls=True)` | Première / dernière valeur du cadre | Remplir vers l'avant |

- Avec `rank`/`dense_rank`, `= 1` peut renvoyer **plusieurs** lignes par clé (ex aequo).
- Les fonctions de rang **exigent** un `orderBy` dans la fenêtre.
- Cadre par défaut **avec** `orderBy` : `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` (→ `last()` renvoie la ligne courante, pas la dernière de la partition) ; **sans** `orderBy` : toute la partition. Cadre explicite : `w.rowsBetween(W.unboundedPreceding, W.unboundedFollowing)`.
- Une fenêtre **sans** `partitionBy` envoie toutes les lignes dans **une seule** partition (avertissement Spark, risque d'OOM).

### 3.3 Agrégats glissants (rappel)
```python
w7 = W.partitionBy("store").orderBy("dt").rowsBetween(-6, 0)
df = (df.withColumn("ca_7j", F.sum("amount").over(w7))
        .withColumn("cum", F.sum("amount").over(W.partitionBy("store").orderBy("dt"))))
```
```sql
SELECT store, dt, sum(amount) OVER (PARTITION BY store ORDER BY dt ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS ca_7j
FROM sales;
```

## 4. `groupBy` / `agg`
```python
from pyspark.sql import functions as F
(df.groupBy("country", "status")
   .agg(F.count("*").alias("n"),
        F.count("email").alias("n_email"),                 # non-NULL
        F.count_distinct("customer_id").alias("clients"),  # alias countDistinct
        F.approx_count_distinct("customer_id", rsd=0.02).alias("clients_approx"),
        F.sum("amount").alias("ca"),
        F.mean("amount").alias("panier"),                  # = F.avg
        F.min("order_ts"), F.max("order_ts"),
        F.collect_set("channel").alias("channels"),        # tableau de valeurs distinctes
        F.percentile_approx("amount", 0.5).alias("median_approx"))
   .filter(F.col("n") > 10))                               # = HAVING
df.groupBy("country").count()                              # transformation → colonne "count"
df.groupBy("country").agg({"amount": "sum", "*": "count"}) # forme dict (noms générés : sum(amount))
df.agg(F.max("amount")).first()[0]                         # agrégat global
```
```sql
SELECT country, status, count(*) AS n, count(email) AS n_email,
       count(DISTINCT customer_id) AS clients,
       approx_count_distinct(customer_id, 0.02) AS clients_approx,
       sum(amount) AS ca, avg(amount) AS panier, collect_set(channel) AS channels,
       percentile_approx(amount, 0.5) AS median_approx
FROM orders
GROUP BY ALL                         -- regroupe par toutes les colonnes non agrégées
HAVING count(*) > 10;

SELECT country, status, sum(amount) FROM orders GROUP BY ROLLUP (country, status);   -- sous-totaux + total
SELECT country, status, sum(amount) FROM orders GROUP BY CUBE (country, status);     -- toutes les combinaisons
SELECT country, sum(amount) FILTER (WHERE status = 'F') AS ca_filled FROM orders GROUP BY country;
```
- `HAVING` filtre **après** l'agrégation, `WHERE` **avant**.
- `groupBy("k").count()` = transformation (DataFrame avec `k`, `count`) ; `df.count()` = **action** qui renvoie un `int`.
- `collect_list` garde les doublons (ordre non garanti), `collect_set` les retire.

## 5. Comptages et NULL
Colonne `email` = `'a', NULL, 'a', 'b', NULL` (5 lignes).

| Expression | Résultat | Pourquoi |
|---|---|---|
| `count(*)` / `count(1)` | 5 | Toutes les lignes |
| `count(email)` | 3 | NULL ignorés |
| `count(DISTINCT email)` | 2 | Valeurs non-NULL distinctes |
| `approx_count_distinct(email)` | ≈ 2 | NULL ignorés, estimation |
| `sum(x)` sur une colonne entièrement NULL | NULL | Aucune valeur (une MV renvoie 0, cf. [fiche 06](06-couche-gold.md)) |
| `avg(x)` avec 2, NULL, 4 | 3 | Moyenne des **non-NULL** (pas 2) |

- `count(DISTINCT a, b)` compte les couples distincts où **aucune** des colonnes n'est NULL.
- `avg` d'un ensemble vide → NULL ; `count` d'un ensemble vide → 0.

## 6. `approx_count_distinct`
```python
df.agg(F.approx_count_distinct("user_id").alias("u"))              # rsd par défaut 0.05
df.agg(F.approx_count_distinct("user_id", rsd=0.01).alias("u"))    # plus précis, plus de mémoire
```
```sql
SELECT approx_count_distinct(user_id) FROM events;           -- relativeSD par défaut 0.05
SELECT approx_count_distinct(user_id, 0.01) FROM events;
```
- Algorithme **HyperLogLog++** : mémoire **bornée** (sketch), une passe, pas de shuffle de toutes les valeurs distinctes → beaucoup plus rapide qu'un `count(DISTINCT)` exact sur des milliards de lignes à forte cardinalité.
- `rsd` = erreur relative **maximale** (écart-type relatif) autorisée ; plus petit = plus précis, plus coûteux.
- Usage : tableaux de bord, ordre de grandeur, monitoring ; pas de facturation ni de chiffres réglementaires (→ distinct exact).
- Culture : percentiles approchés avec `percentile_approx(col, p, accuracy)` (défaut 10000) ; `median` (Spark 3.4+) ; sketches HLL réutilisables `hll_sketch_agg` / `hll_union_agg` / `hll_sketch_estimate` (Databricks SQL).

## 7. Profiler : `describe` et `summary`
```python
df.describe().show()                       # toutes les colonnes numériques et string
df.describe("amount", "qty").show()
df.summary().show()                        # count, mean, stddev, min, 25%, 50%, 75%, max
df.summary("count", "min", "10%", "90%", "max").show()        # statistiques à la carte, percentiles arbitraires
df.select("amount").summary().show()       # sur une sélection de colonnes
```

| | `describe(*cols)` | `summary(*statistics)` |
|---|---|---|
| Argument | **Colonnes** à décrire | **Statistiques** à calculer |
| Statistiques par défaut | count, mean, stddev, min, max | count, mean, stddev, min, **25 %, 50 %, 75 %**, max |
| Percentiles arbitraires | Non | Oui (`"90%"`), **approchés** |
| Type du résultat | Colonnes **string** | Colonnes **string** |

- Les deux renvoient un **DataFrame** (à afficher avec `.show()` / `display`), pas un dict Python ; pour exploiter un chiffre, `collect()` puis convertir la string.
- Sur Databricks : `display(df)` puis onglet **Data Profile**, ou `dbutils.data.summarize(df)` (culture).
- SQL `DESCRIBE TABLE` / `DESCRIBE DETAIL` décrivent le **schéma** et les métadonnées, pas les statistiques. `DESCRIBE TABLE EXTENDED t col` peut afficher les stats de colonne si `ANALYZE TABLE ... COMPUTE STATISTICS FOR COLUMNS` a été exécuté.

## 8. `pivot` et `unpivot` (approfondissement)
```python
(df.groupBy("store")
   .pivot("quarter", ["Q1", "Q2", "Q3", "Q4"])      # valeurs fournies = pas de job pour les découvrir
   .agg(F.sum("amount")))
df.groupBy("store").pivot("quarter").sum("amount")  # sans liste : Spark calcule les valeurs distinctes d'abord
long = wide.unpivot(["store"], ["Q1", "Q2", "Q3", "Q4"], "quarter", "amount")   # Spark 3.4+ (alias melt)
```
```sql
SELECT * FROM (SELECT store, quarter, amount FROM sales)
PIVOT (sum(amount) FOR quarter IN ('Q1', 'Q2', 'Q3', 'Q4'));

SELECT * FROM sales_wide
UNPIVOT (amount FOR quarter IN (Q1, Q2, Q3, Q4));   -- les NULL sont exclus par défaut (EXCLUDE NULLS)
```
- Sans liste de valeurs, le nombre de colonnes est limité par `spark.sql.pivotMaxValues` (10 000).
- Une combinaison absente donne NULL dans la cellule.

## Tableaux de comparaison / de décision

| Besoin | PySpark | SQL |
|---|---|---|
| Doublons exacts | `distinct()` / `dropDuplicates()` | `SELECT DISTINCT *` |
| 1 ligne par clé, peu importe laquelle | `dropDuplicates(["k"])` | `QUALIFY row_number() ... = 1` sans ordre significatif |
| 1 ligne par clé, la plus récente | `row_number().over(w)` + `rn == 1` | `QUALIFY row_number() OVER (PARTITION BY k ORDER BY ts DESC) = 1` |
| Top-N avec ex aequo | `dense_rank()` / `rank()` | idem |
| Nombre de lignes (int Python) | `df.count()` | `SELECT count(*)` |
| Nombre de non-NULL | `F.count("c")` | `count(c)` |
| Distinct exact | `F.count_distinct("c")` | `count(DISTINCT c)` |
| Distinct approché rapide | `F.approx_count_distinct("c", rsd)` | `approx_count_distinct(c, rsd)` |
| Moyenne | `F.mean` / `F.avg` | `avg` / `mean` |
| Profil rapide | `describe()` / `summary()` | — |
| Lignes → colonnes | `pivot` | `PIVOT` |

## Pièges d'examen
- `SELECT DISTINCT` pour dédoublonner sur une clé : deux versions différentes restent.
- `orderBy(...).dropDuplicates(["k"])` : la ligne gardée **n'est pas** garantie.
- `rank() = 1` pour dédoublonner : plusieurs lignes en cas d'égalité → `row_number`.
- Oublier un départage dans l'`ORDER BY` de la fenêtre : résultat non déterministe sur les ex aequo.
- `last()` sur une fenêtre ordonnée sans cadre explicite : renvoie la ligne courante.
- `count(col)` = `count(*)` ? Non dès qu'il y a des NULL.
- `count(DISTINCT c)` compte NULL comme une valeur ? Non.
- `avg` divise par le nombre de **non-NULL**, pas par le nombre de lignes.
- `describe()` ne donne **pas** les quartiles ; `summary()` oui.
- `summary("amount")` : erreur, l'argument est une **statistique** ; pour une colonne : `df.select("amount").summary()`.
- `groupBy("k").count()` n'est pas une action.
- `dropDuplicates` en streaming sans watermark : état illimité.
- `approx_count_distinct` n'est pas exact : à éviter quand le chiffre doit être juste à l'unité.

## Questions flash
1. Différence entre `distinct()` et `dropDuplicates(["k"])` ?
<details><summary>Réponse</summary>

`distinct()` retire les lignes identiques sur **toutes** les colonnes ; `dropDuplicates(["k"])` garde une ligne (arbitraire) par valeur de `k`.
</details>

2. Valeurs 50, 40, 40, 30 triées desc : `rank` et `dense_rank` de 30 ?
<details><summary>Réponse</summary>

`rank` = 4, `dense_rank` = 3.
</details>

3. Écrire en SQL « dernière ligne par `id` selon `ts` ».
<details><summary>Réponse</summary>

`SELECT * FROM t QUALIFY row_number() OVER (PARTITION BY id ORDER BY ts DESC) = 1`.
</details>

4. `x` = 2, NULL, 4 : que vaut `avg(x)` ? `count(x)` ? `count(*)` ?
<details><summary>Réponse</summary>

3 ; 2 ; 3.
</details>

5. Erreur relative par défaut d'`approx_count_distinct` ?
<details><summary>Réponse</summary>

5 % (`rsd=0.05`).
</details>

6. Quelles statistiques `summary()` ajoute-t-il par rapport à `describe()` ?
<details><summary>Réponse</summary>

Les percentiles approchés 25 %, 50 %, 75 % (et, à la demande, n'importe quel percentile, ex. `"90%"`).
</details>

7. Quel est le type des colonnes renvoyées par `describe()` ?
<details><summary>Réponse</summary>

String.
</details>

8. Pourquoi fournir la liste des valeurs à `pivot` ?
<details><summary>Réponse</summary>

Spark n'a pas à lancer un job pour calculer les valeurs distinctes, et l'ordre/le nombre de colonnes sont maîtrisés.
</details>

9. Comment borner l'état d'un `dropDuplicates` en streaming ?
<details><summary>Réponse</summary>

`withWatermark(...)` avant, en incluant la colonne d'event time dans les clés, ou `dropDuplicatesWithinWatermark` (Spark 3.5+).
</details>

10. `df.groupBy("k").count()` déclenche-t-il un job ?
<details><summary>Réponse</summary>

Non, c'est une transformation ; le job part à l'action (`show`, `write`, `collect`...).
</details>

## Points non confirmés
- `summary("count_distinct", "approx_count_distinct")` : la doc PySpark de `summary` ne liste que count, mean, stddev, min, max et les percentiles ; la doc de l'API Scala `Dataset.summary` cite aussi ces deux statistiques. Hors examen : ne retiens que la liste PySpark.

## Sources
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.dropDuplicates.html — subset, streaming, watermark
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.dropDuplicatesWithinWatermark.html — Spark 3.5
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.describe.html — statistiques de `describe`
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.summary.html — statistiques de `summary`, percentiles approchés
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.functions.approx_count_distinct.html — `rsd` 0.05
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.GroupedData.pivot.html — pivot avec/sans valeurs
- https://spark.apache.org/docs/latest/sql-ref-syntax-qry-select-window.html — fonctions de fenêtre, cadres
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-qualify — `QUALIFY`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/approx_count_distinct — `relativeSD`, HyperLogLog++
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-groupby — `GROUP BY ALL`, `ROLLUP`, `CUBE`, `FILTER`
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-pivot — `PIVOT`
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-unpivot — `UNPIVOT`
- https://docs.databricks.com/aws/en/ldp/dbsql/materialized — somme d'une colonne entièrement NULL = 0 dans une MV
