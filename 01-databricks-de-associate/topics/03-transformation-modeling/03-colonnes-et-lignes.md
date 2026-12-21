# Colonnes et lignes : ajouter, renommer, découper, filtrer, exploser — Databricks DE Associate
> Fiche détaillée du sujet « Colonnes et lignes » de la mind map de [03 — Transformation](../03-transformation-modeling.md). Section(s) du guide officiel : **3. Data Transformation and Modeling** — « Manipulate columns, rows, and table structures by adding, dropping, splitting, renaming column names, applying filters, and exploding arrays ».

## L'essentiel en 5 lignes
1. Les DataFrames sont **immuables** : `withColumn`, `drop`, `withColumnRenamed`, `filter` renvoient un **nouveau** DataFrame (transformations paresseuses).
2. `withColumn("c", expr)` ajoute **ou remplace** ; `withColumns({...})` pour plusieurs ; `drop` ignore une colonne absente ; `withColumnRenamed` ne fait rien si l'ancienne colonne n'existe pas.
3. `split(str, pattern)` prend une **regex** : échapper `.` `|` `$` ; indexation `[0]`/`getItem(0)` **base 0**, `element_at(arr, 1)` **base 1**.
4. `explode` **supprime** les lignes au tableau vide ou NULL, `explode_outer` les **garde** (NULL), `posexplode` ajoute la position (**base 0**).
5. Filtres PySpark : `&`, `|`, `~` avec **parenthèses** autour de chaque condition ; `when/otherwise` = `CASE WHEN` (sans `otherwise` → NULL) ; fonctions d'ordre supérieur (`transform`, `filter`, `exists`, `aggregate`) pour travailler **dans** un tableau sans l'exploser.

## 1. Ajouter ou remplacer des colonnes
```python
from pyspark.sql import functions as F
df = df.withColumn("total", F.col("qty") * F.col("price"))       # ajoute
df = df.withColumn("status", F.upper("status"))                   # remplace (même nom)
df = df.withColumn("source", F.lit("web"))                        # constante : F.lit obligatoire
df = df.withColumns({"total": F.col("qty") * F.col("price"),      # plusieurs d'un coup (Spark 3.3+)
                     "load_dt": F.current_date()})
```
```sql
SELECT *, qty * price AS total, 'web' AS source, current_date() AS load_dt FROM orders;
```
- `withColumn` en **boucle** sur des dizaines de colonnes alourdit le plan (une projection par appel) → préférer `withColumns` ou un seul `select`.
- La valeur doit être une **Column** : `withColumn("x", 1)` échoue, il faut `F.lit(1)`.

## 2. `select`, `selectExpr`, `expr`
```python
df.select("order_id", F.col("amount").cast("double").alias("amount_d"), (F.col("q") * 2).alias("q2"))
df.select("*", F.year("order_date").alias("yr"))
df.selectExpr("order_id", "amount * 1.2 AS amount_ttc", "CAST(qty AS INT) qty")
df.withColumn("flag", F.expr("CASE WHEN amount > 100 THEN 'big' ELSE 'small' END"))
df.select(df.colRegex("`^addr_.*`"))                                # sélection par regex de nom
```
- Façons de référencer une colonne : `"c"`, `F.col("c")`, `df.c`, `df["c"]`. `df.c` lie la colonne **à ce DataFrame** (utile après une jointure).
- Champs de struct : `F.col("address.city")`, `select("address.*")` aplatit le struct.

## 3. Supprimer des colonnes
```python
df.drop("tmp1", "tmp2")          # plusieurs noms ; un nom absent est IGNORÉ sans erreur
df.drop(df.tmp)                  # une Column (utile pour lever une ambiguïté après jointure)
```
```sql
SELECT * EXCEPT (tmp1, tmp2) FROM t;                        -- exclusion de colonnes
ALTER TABLE t DROP COLUMN tmp1;                             -- DDL Delta : exige le column mapping
```

## 4. Renommer
```python
df.withColumnRenamed("cust_id", "customer_id")              # ancienne absente → no-op, pas d'erreur
df.withColumnsRenamed({"cust_id": "customer_id", "amt": "amount"})   # Spark 3.4+
df.select(F.col("cust_id").alias("customer_id"))            # alias (= .name())
df.toDF("id", "name", "amount")                             # renomme TOUTES les colonnes par position
df.select([F.col(c).alias(c.lower().replace(" ", "_")) for c in df.columns])   # normaliser tous les noms
```
```sql
SELECT cust_id AS customer_id FROM t;
ALTER TABLE t RENAME COLUMN cust_id TO customer_id;         -- Delta : column mapping requis
ALTER TABLE t SET TBLPROPERTIES ('delta.columnMapping.mode' = 'name');   -- prérequis (non activé par défaut)
ALTER TABLE t ADD COLUMNS (channel STRING COMMENT 'web / store');       -- toujours possible
```
- Noms avec espaces ou caractères spéciaux : backticks en SQL (`` `order id` ``) ; Delta sans column mapping refuse certains caractères (espace, `,;{}()=`) dans les noms de colonnes → renommer au bronze/silver.

## 5. Découper : `split` et l'accès aux éléments
```python
df.withColumn("parts", F.split("full_name", " "))                      # array<string>
df.withColumn("first", F.split("full_name", " ")[0])                   # base 0
df.withColumn("first", F.split("full_name", " ").getItem(0))           # base 0
df.withColumn("last",  F.element_at(F.split("full_name", " "), -1))    # base 1, négatif = depuis la fin
df.withColumn("ext",   F.split("file", "\\.")[1])                      # '.' échappé
df.withColumn("a",     F.split("path", "\\|", 2))                      # limit=2 : au plus 2 éléments (Spark 3.0+)
df.withColumn("n",     F.size(F.split("tags", ",")))                   # nb d'éléments
```
```sql
SELECT split(full_name, ' ')[0]           AS first,      -- opérateur [] : base 0
       element_at(split(full_name, ' '), 1) AS first_b1, -- base 1
       split_part(full_name, ' ', 2)       AS second,    -- délimiteur LITTÉRAL, base 1
       split(file, '\\.')[1]               AS ext,
       substring_index(email, '@', -1)     AS domain
FROM people;
```
- `split(str, regex, limit=-1)` : `limit > 0` → au plus `limit` éléments (le dernier contient le reste) ; `limit <= 0` → autant que possible.
- **Regex** : `split(c, ".")` découpe sur **chaque caractère** (tableau de chaînes vides) ; `split(c, "|")` découpe entre chaque caractère. Échapper : `"\\."`, `"\\|"`, ou classe `"[.]"`.
- Hors limites : `element_at` et `[]` lèvent une **erreur en ANSI** ; `try_element_at` / `get(arr, i)` (base 0) renvoient NULL.
- `split_part(str, delim, n)` (Databricks SQL) : délimiteur **littéral** et base 1.

## 6. Exploser des tableaux et des maps
### 6.1 Les variantes
| Fonction | Tableau vide / NULL | Colonnes produites |
|---|---|---|
| `explode(arr)` | Ligne **supprimée** | `col` |
| `explode_outer(arr)` | Ligne **gardée**, valeur NULL | `col` |
| `posexplode(arr)` | Supprimée | `pos` (**base 0**), `col` |
| `posexplode_outer(arr)` | Gardée (pos et col NULL) | `pos`, `col` |
| `explode(map)` | Supprimée | `key`, `value` |
| `inline(array<struct>)` | Supprimée | une colonne par champ du struct |

### 6.2 Syntaxe
```python
df.select("order_id", F.explode("items").alias("item"))
df.select("order_id", F.explode_outer("items").alias("item"))
df.select("order_id", F.posexplode("items").alias("pos", "item"))
df.select("id", F.explode("attrs").alias("k", "v"))                   # map
df.select("order_id", F.inline("lines"))                              # array<struct<sku,qty>> → sku, qty
df.select("order_id", F.explode("items").alias("item")).select("order_id", "item.sku", "item.qty")
```
```sql
-- Forme recommandée DBR 12.2 LTS+ : générateur dans la clause FROM (corrélation latérale)
SELECT o.order_id, i.item FROM orders o, LATERAL explode(o.items) AS i(item);
-- Formes historiques (encore valides, dépréciées depuis DBR 12.2 LTS)
SELECT order_id, explode(items) AS item FROM orders;
SELECT order_id, item FROM orders LATERAL VIEW OUTER explode(items) t AS item;
```
- Un seul générateur (`explode`, …) par `SELECT` dans la forme historique.
- Explosion = **multiplication** des lignes : un tableau de 1 000 éléments × 1 M de lignes = 1 milliard de lignes. Pour un calcul **par ligne** sur le tableau, préférer les fonctions d'ordre supérieur.
- Inverse : `collect_list` / `collect_set` (agrégats, [fiche 04](04-dedup-et-agregats.md)), `array_agg`.

## 7. Filtrer des lignes
```python
df.filter(F.col("country") == "FR")                                   # = where(...)
df.where((F.col("country") == "FR") & (F.col("amount") > 0))          # parenthèses obligatoires
df.filter((F.col("a") > 1) | ~F.col("is_test"))
df.filter(F.col("country").isin("FR", "BE", "CH"))
df.filter(F.col("email").isNull())
df.filter(F.col("name").like("A%")).filter(F.col("name").rlike("^A[a-z]+$"))
df.filter(F.col("amount").between(10, 100))                           # bornes INCLUSES
df.filter("country = 'FR' AND amount > 0")                            # chaîne SQL acceptée
```
```sql
SELECT * FROM t WHERE country IN ('FR','BE') AND amount BETWEEN 10 AND 100 AND email IS NOT NULL;
```
- Sans parenthèses, `F.col("a") == 1 & F.col("b") == 2` est évalué comme `F.col("a") == (1 & F.col("b")) == 2` → erreur ou résultat faux (priorité de `&` en Python).
- Pas de `and` / `or` / `not` Python sur des Column (erreur « Cannot convert column into bool »).
- `filter(col != 'X')` **exclut aussi les NULL** (comparaison avec NULL → NULL → ligne écartée).
- `limit(n)`, `sample(fraction=0.1, seed=42)` : réduire les lignes pour un test.

## 8. Logique conditionnelle : `when` / `otherwise`
```python
df.withColumn("segment",
    F.when(F.col("amount") >= 1000, "gold")
     .when(F.col("amount") >= 100, "silver")
     .otherwise("bronze"))                       # sans otherwise : NULL pour les cas non couverts
```
```sql
SELECT CASE WHEN amount >= 1000 THEN 'gold'
            WHEN amount >= 100  THEN 'silver'
            ELSE 'bronze' END AS segment,
       if(amount > 0, 'pos', 'neg') AS sign,               -- iff / if
       CASE status WHEN 'O' THEN 'open' WHEN 'F' THEN 'filled' END AS status_label
FROM orders;
```
- Les conditions sont évaluées **dans l'ordre** : la première vraie gagne.

## 9. Fonctions d'ordre supérieur (tableaux et maps)
| Fonction | Rôle | SQL | PySpark (3.1+) |
|---|---|---|---|
| `transform` | Applique une lambda à chaque élément | `transform(arr, x -> x * 2)` | `F.transform("arr", lambda x: x * 2)` |
| `filter` | Garde les éléments vérifiant la condition | `filter(arr, x -> x > 0)` | `F.filter("arr", lambda x: x > 0)` |
| `exists` | Vrai si **au moins un** élément vérifie | `exists(arr, x -> x = 'promo')` | `F.exists("arr", lambda x: x == "promo")` |
| `forall` | Vrai si **tous** vérifient | `forall(arr, x -> x > 0)` | `F.forall(...)` |
| `aggregate` (= `reduce`) | Réduit à une valeur | `aggregate(arr, 0, (acc, x) -> acc + x)` | `F.aggregate("arr", F.lit(0), lambda acc, x: acc + x)` |
| `zip_with` | Combine deux tableaux élément par élément | `zip_with(a, b, (x, y) -> x * y)` | `F.zip_with(...)` |
| `transform_values` / `transform_keys` / `map_filter` | Idem sur une map | `map_filter(m, (k, v) -> v > 0)` | `F.map_filter(...)` |

```sql
SELECT order_id,
       transform(items, i -> i.qty * i.price)               AS line_totals,
       aggregate(items, 0D, (acc, i) -> acc + i.qty * i.price) AS order_total,
       filter(tags, t -> t <> '')                            AS clean_tags,
       exists(tags, t -> t = 'promo')                        AS has_promo,
       transform(items, (i, idx) -> idx)                     AS positions   -- 2e argument = index (base 0)
FROM orders;
```
- Autres fonctions de tableau utiles : `size` (NULL pour un tableau NULL quand ANSI est actif ; ‑1 sinon, avec le réglage legacy `sizeOfNull`), `array_contains`, `array_distinct`, `array_union`, `array_except`, `array_intersect`, `array_join(arr, ',')`, `flatten`, `sort_array`, `array_sort`, `slice(arr, start, len)` (base 1), `sequence(1, 5)`.
- L'accumulateur d'`aggregate` doit avoir le **type du résultat** : `0` (INT) avec des doubles → erreur de type ; utiliser `0D` ou `CAST(0 AS DOUBLE)`.

## 10. Structure : types complexes et DDL
```python
df.withColumn("address", F.struct("street", "city", "zip"))           # construit un struct
df.withColumn("tags", F.array("t1", "t2"))                            # construit un array
df.withColumn("attrs", F.create_map(F.lit("color"), F.col("color")))  # construit une map
df.withColumn("address", F.col("address").withField("country", F.lit("FR")))   # ajoute un champ (3.1+)
df.printSchema(); df.schema; df.dtypes; df.columns
```
```sql
DESCRIBE TABLE main.silver.orders;              -- schéma
ALTER TABLE main.silver.orders ALTER COLUMN amount COMMENT 'TTC en EUR';
```

## Tableaux de comparaison / de décision
| Besoin | PySpark | SQL |
|---|---|---|
| Ajouter / remplacer | `withColumn`, `withColumns` | `SELECT *, expr AS c` |
| Supprimer | `drop("c")` | `SELECT * EXCEPT (c)` |
| Renommer | `withColumnRenamed`, `withColumnsRenamed`, `alias` | `AS`, `ALTER TABLE ... RENAME COLUMN` |
| Découper une chaîne | `F.split(c, regex)` | `split(c, regex)`, `split_part(c, delim, n)` |
| 1er élément | `[0]`, `getItem(0)` | `arr[0]`, `element_at(arr, 1)` |
| 1 ligne par élément | `explode` / `explode_outer` | `explode` dans `FROM` / `LATERAL VIEW [OUTER]` |
| Filtrer | `filter` = `where` | `WHERE` |
| Conditionnel | `when().otherwise()` | `CASE WHEN`, `if` |
| Calcul dans un tableau | `F.transform`, `F.filter`, `F.aggregate` | `transform`, `filter`, `aggregate` |

| | `explode` | `explode_outer` | `posexplode` |
|---|---|---|---|
| `[a, b]` | 2 lignes | 2 lignes | 2 lignes + pos 0, 1 |
| `[]` | 0 ligne | 1 ligne (NULL) | 0 ligne |
| `NULL` | 0 ligne | 1 ligne (NULL) | 0 ligne |

## Pièges d'examen
- `split(c, ".")` ou `split(c, "|")` sans échappement : résultat absurde, sans erreur.
- Confondre `[0]` / `getItem(0)` (base 0) et `element_at(arr, 1)` (base 1) ; `substring` et `slice` sont aussi **base 1**.
- `explode` sur des lignes aux tableaux vides : elles **disparaissent** ; il fallait `explode_outer`.
- `posexplode` : `pos` commence à **0**.
- Oublier les parenthèses autour des conditions avec `&` / `|`.
- `withColumn("x", 1)` : erreur, il faut `F.lit(1)`.
- `withColumnRenamed` avec une faute de frappe : **pas d'erreur**, rien n'est renommé.
- `drop("colonne_inexistante")` : pas d'erreur.
- `when` sans `otherwise` : NULL pour les autres lignes (pas la valeur d'origine).
- `filter(col != 'X')` élimine aussi les lignes où `col` est NULL.
- `ALTER TABLE ... RENAME COLUMN` / `DROP COLUMN` sans `delta.columnMapping.mode = 'name'` : erreur.
- `between(10, 100)` inclut 10 et 100.

## Questions flash
1. Que fait `df.withColumn("status", F.upper("status"))` si `status` existe déjà ?
<details><summary>Réponse</summary>

Il **remplace** la colonne `status` (même position).
</details>

2. `F.split(F.lit("a.b.c"), ".")` donne-t-il `["a","b","c"]` ?
<details><summary>Réponse</summary>

Non : `.` est une regex (tout caractère). Il faut `"\\."`.
</details>

3. Quel index pour le 1er élément avec `element_at` ? Avec `[ ]` ?
<details><summary>Réponse</summary>

`element_at(arr, 1)` (base 1) ; `arr[0]` (base 0). `element_at(arr, -1)` = dernier.
</details>

4. 3 lignes : `[a,b]`, `[]`, `NULL`. Résultat de `explode` puis de `explode_outer` ?
<details><summary>Réponse</summary>

2 lignes ; 4 lignes.
</details>

5. Comment savoir si un tableau `tags` contient `'promo'` sans l'exploser ?
<details><summary>Réponse</summary>

`array_contains(tags, 'promo')` ou `exists(tags, t -> t = 'promo')`.
</details>

6. Que vaut `segment` pour une ligne non couverte par `F.when(...).when(...)` sans `otherwise` ?
<details><summary>Réponse</summary>

NULL.
</details>

7. Quel prérequis pour `ALTER TABLE t RENAME COLUMN a TO b` sur Delta ?
<details><summary>Réponse</summary>

Column mapping : `'delta.columnMapping.mode' = 'name'` (non activé par défaut).
</details>

8. Équivalent SQL de `df.drop("c1", "c2")` dans une requête ?
<details><summary>Réponse</summary>

`SELECT * EXCEPT (c1, c2) FROM t`.
</details>

9. Où placer `explode` en SQL selon la recommandation DBR 12.2 LTS+ ?
<details><summary>Réponse</summary>

Dans la clause `FROM`, comme fonction table (`FROM t, LATERAL explode(t.arr) AS x(item)`) ; `SELECT` et `LATERAL VIEW` restent valides mais dépréciés.
</details>

10. Comment calculer la somme `qty * price` d'un tableau de structs `items` par commande, sans explode ?
<details><summary>Réponse</summary>

`aggregate(items, 0D, (acc, i) -> acc + i.qty * i.price)`.
</details>

## Sources
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.withColumn.html — ajout/remplacement, avertissement sur les boucles
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.withColumns.html — `withColumns` (3.3)
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.withColumnsRenamed.html — `withColumnsRenamed` (3.4)
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.drop.html — colonne absente ignorée
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.functions.split.html — regex, `limit`
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.functions.explode_outer.html — `explode_outer`
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.functions.transform.html — fonctions d'ordre supérieur
- https://docs.databricks.com/aws/en/sql/language-manual/functions/explode — `col`/`key`/`value`, usage dans `FROM` (DBR 12.2 LTS+), fonctions liées
- https://docs.databricks.com/aws/en/sql/language-manual/functions/split — `split` SQL
- https://docs.databricks.com/aws/en/sql/language-manual/functions/element_at — base 1, indices négatifs
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-lateral-view — `LATERAL VIEW [OUTER]`
- https://docs.databricks.com/aws/en/semi-structured/higher-order-functions — fonctions d'ordre supérieur en SQL
- https://docs.databricks.com/aws/en/delta/column-mapping — rename/drop de colonnes
