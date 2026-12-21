# Les agrégations avancées et les fonctions d'ordre supérieur — Databricks DE Professional
> Fiche détaillée du sujet « Agregations » de la mind map de [03 — Data Manipulation](../03-data-manipulation.md). Section(s) du guide officiel : **Section 3 — Data Manipulation** (« Apply advanced data transformations, including window functions, joins, and aggregations, using Spark SQL and PySpark to process large datasets »).

## L'essentiel en 5 lignes
- `ROLLUP(a, b)` = `GROUPING SETS ((a, b), (a), ())` → **N+1** niveaux ; `CUBE(a, b)` = toutes les combinaisons → **2^N** ; `GROUPING SETS` = à la carte.
- `grouping(col)` = **1** sur une ligne où `col` est agrégée (sous-total), 0 sinon ; `grouping_id()` = bitmap, **1re colonne = bit de poids fort** (BIGINT). `coalesce(col, 'TOTAL')` confond sous-totaux et vrais `NULL`.
- `PIVOT (agg FOR col IN (littéraux))` : valeurs **littérales** obligatoires (`NON_LITERAL_PIVOT_VALUES`) ; `UNPIVOT` (DBR **12.2 LTS+**) exclut les `NULL` par défaut (`EXCLUDE NULLS`).
- `max_by(x, ord)` = valeur de `x` sur la ligne où `ord` est max (ex aequo → non déterministe ; forme top-N `max_by(x, ord, n)` en DBR **18.1+**) ; `count_if`, `FILTER (WHERE ...)`, `collect_list` **sans ordre garanti**.
- Ordre supérieur : `transform`, `filter`, `aggregate` (= `reduce`, accumulateur du **type de `start`**), `exists`, `forall`, `zip_with` : traitement des tableaux **sans `explode` ni UDF**.

## ROLLUP CUBE GROUPING SETS
### Équivalences
| Écriture | Ensembles de regroupement | Nombre |
|---|---|---|
| `GROUP BY ROLLUP(region, product)` = `GROUP BY region, product WITH ROLLUP` | `(region, product)`, `(region)`, `()` | N+1 = 3 |
| `GROUP BY CUBE(region, product)` = `... WITH CUBE` | `(region, product)`, `(region)`, `(product)`, `()` | 2^N = 4 |
| `GROUP BY GROUPING SETS ((region, product), (product))` | exactement ceux listés | à la carte |
| `GROUP BY year, ROLLUP(region, product)` | produit croisé : `(year, region, product)`, `(year, region)`, `(year)` | — |

- Plusieurs clauses de grouping sets dans un même `GROUP BY` sont combinées par **produit croisé** ; des `GROUPING SETS` imbriqués sont aplatis.
- `GROUPING SETS ((a), (b))` = `GROUPING SETS (a, b)` (parenthèses facultatives pour un élément).
- `CUBE` sur 10 colonnes = 1 024 ensembles : l'explosion 2^N est la vraie limite (erreur `GROUPING_SIZE_LIMIT_EXCEEDED` au-delà d'un seuil non chiffré par la doc).
- `GROUP BY ALL` (DBR **12.2 LTS+**) : groupe sur toutes les expressions non agrégées du `SELECT` ; s'il n'y en a aucune → agrégation globale.

```sql
SELECT region, product, sum(amount) AS revenue
FROM gold.sales
GROUP BY ROLLUP(region, product)
ORDER BY region NULLS LAST, product NULLS LAST;
```
```python
df.rollup("region", "product").agg(F.sum("amount").alias("revenue"))
df.cube("region", "product").agg(F.sum("amount").alias("revenue"))
# GROUPING SETS : pas de méthode DataFrame dédiée dans l'API classique -> spark.sql(...)
# (Spark 4 ajoute DataFrame.groupingSets, à vérifier selon la version DBR)
```

## grouping id sous total
### grouping()
```sql
SELECT CASE WHEN grouping(region) = 1 THEN 'ALL REGIONS' ELSE coalesce(region, 'UNKNOWN') END AS region_label,
       CASE WHEN grouping(product) = 1 THEN 'ALL PRODUCTS' ELSE product END              AS product_label,
       sum(amount) AS revenue
FROM gold.sales
GROUP BY ROLLUP(region, product);
```
- Une ligne de détail dont `region` est réellement `NULL` a `grouping(region) = 0` : elle reste « UNKNOWN » et n'est pas prise pour un sous-total.

### grouping_id()
- `grouping_id(c1, c2, ...)` : un bit par colonne, **c1 = bit de poids fort** ; sans argument = toutes les colonnes de regroupement. Type **BIGINT**.

| Ligne (`ROLLUP(type, grp)`) | bit `type` | bit `grp` | `grouping_id()` |
|---|---|---|---|
| Détail | 0 | 0 | **0** |
| Sous-total par `type` | 0 | 1 | **1** |
| (n'existe qu'en `CUBE`) total par `grp` | 1 | 0 | **2** |
| Total général | 1 | 1 | **3** |

- Usage : filtrer un niveau (`HAVING grouping_id() = 1`), ou trier les niveaux dans un rapport. Une MV gold peut stocker tous les niveaux avec une colonne `level = grouping_id()`.
- PySpark : `F.grouping("region")`, `F.grouping_id()` dans un `.agg(...)` après `rollup` / `cube`.

## PIVOT UNPIVOT
### PIVOT (lignes → colonnes)
```sql
SELECT * FROM (SELECT year, region, quarter, sales FROM gold.sales)
PIVOT (sum(sales) AS total, avg(sales) AS avg
       FOR quarter IN (1 AS q1, 2 AS q2, 3 AS q3, 4 AS q4));
-- colonnes : year, region, q1_total, q1_avg, q2_total, ...
```
- Les colonnes de l'entrée absentes de l'agrégat et du `FOR` deviennent les **colonnes de regroupement implicites** : sélectionne en amont uniquement les colonnes utiles, sinon une colonne parasite (`id`) multiplie les lignes.
- Un seul agrégat → colonnes nommées par l'alias de valeur (`q1`) ; plusieurs → `q1_total`, `q1_avg`.
- Valeurs du `IN` : **littéraux** (`NON_LITERAL_PIVOT_VALUES` sinon), de type compatible (`PIVOT_VALUE_DATA_TYPE_MISMATCH`). Pivot multi-colonnes : `FOR (quarter, region) IN ((1, 'east') AS q1_east, ...)`.
- Chaque cellule = l'agrégat avec `FILTER (WHERE quarter = 1)` : un pivot s'écrit aussi à la main avec `sum(sales) FILTER (WHERE quarter = 1) AS q1`.

```python
(df.groupBy("year", "region")
   .pivot("quarter", [1, 2, 3, 4])      # liste fournie : pas de job pour calculer les valeurs distinctes
   .agg(F.sum("sales")))
```
- Sans liste de valeurs, Spark lance un job supplémentaire pour calculer les valeurs distinctes, et le **schéma de sortie dépend des données** (une nouvelle valeur = une nouvelle colonne) : à éviter en production (schéma instable en aval).

### UNPIVOT (colonnes → lignes)
```sql
SELECT * FROM gold.quarterly_sales
UNPIVOT INCLUDE NULLS (sales FOR quarter IN (q1 AS 'Q1', q2 AS 'Q2', q3 AS 'Q3', q4 AS 'Q4'));

-- Multi-valeurs : deux mesures par trimestre
SELECT * FROM gold.quarterly
UNPIVOT ((sales, cost) FOR quarter IN ((q1_sales, q1_cost) AS Q1, (q2_sales, q2_cost) AS Q2));
```
- DBR **12.2 LTS+** ; défaut **`EXCLUDE NULLS`** (les cellules `NULL` disparaissent : un comptage de trimestres peut baisser silencieusement) → `INCLUDE NULLS` pour les garder.
- `unpivot_column` est un `STRING` ; chaque `value_column` prend le type commun des colonnes listées (`UNPIVOT_VALUE_DATA_TYPE_MISMATCH` si incompatible).
- PySpark (3.4+) : `df.unpivot(["year", "region"], ["q1", "q2"], "quarter", "sales")`, alias `melt`.

## max_by derniere valeur
### Fonctions d'agrégation utiles
| Besoin | SQL | Remarque |
|---|---|---|
| Valeur liée au max / min | `max_by(status, ts)`, `min_by(status, ts)` | Ex aequo sur `ts` → non déterministe ; aussi utilisable en fenêtre (`OVER`) |
| Top-N valeurs | `max_by(sku, sales, 3)` → `ARRAY` | DBR **18.1+**, `1 <= n <= 100 000`, `NULL` d'ordre exclus |
| Ligne entière la plus récente | `max_by(struct(*), ts)` | Une passe, pas de fenêtre ni de tri global |
| Compter sous condition | `count_if(status = 'KO')` | = `count(*) FILTER (WHERE status = 'KO')` |
| Agrégat filtré | `sum(amount) FILTER (WHERE channel = 'web')` | `FILTER` interdit sur un agrégat utilisé en fenêtre |
| Distinct approché | `approx_count_distinct(user_id [, relativeSD])` | HyperLogLog++, beaucoup moins cher que `count(DISTINCT)` |
| Percentile | `percentile_approx(x, 0.95)` / `approx_percentile` ; exact : `percentile`, `median` | |
| Tableau | `collect_list(x)` (= `array_agg`), `collect_set(x)` | Ordre non garanti, `NULL` ignorés |
| Booléens | `bool_and` / `every`, `bool_or` / `any` | |

```sql
-- Dernier état par commande, sans fenêtre
SELECT last.* FROM (
  SELECT max_by(struct(*), updated_at) AS last FROM bronze.order_events GROUP BY order_id);

-- Historique ordonné de statuts
SELECT order_id,
       transform(array_sort(collect_list(struct(updated_at, status))), s -> s.status) AS status_path
FROM bronze.order_events GROUP BY order_id;
```
- `collect_list` est **non déterministe** quant à l'ordre (dépend de l'ordre d'arrivée des lignes après shuffle) : trie un tableau de `struct(clé_de_tri, valeur)` puis projette.
- `max_by(struct(*), ts)` vs `row_number` : même résultat logique ; `max_by` évite le tri par partition de la fenêtre, mais n'a pas de clé de départage intégrée (mets-la dans `ord` : `max_by(struct(*), struct(ts, seq))`).
- Dans une **MV incrémentale** : `GROUP BY` supporté ; `HAVING` supporté mais plus lent ; `SUM`/`AVG` sur `FLOAT`/`DOUBLE` peuvent forcer un refresh complet → caster en `DECIMAL` (doc *incremental refresh*). Voir [06 — Materialized views](../09-data-modeling/06-materialized-views.md).

## transform filter aggregate
### Fonctions d'ordre supérieur (lambda)
| Fonction | Signature | Exemple | Résultat |
|---|---|---|---|
| `transform` | `(arr, x -> f)` ou `(arr, (x, i) -> f)` | `transform(array(1,2,3), x -> x * 10)` | `[10, 20, 30]` |
| `filter` | `(arr, x -> cond)` ou `(x, i)` | `filter(array(1,2,3), x -> x > 1)` | `[2, 3]` |
| `aggregate` / `reduce` | `(arr, start, (acc, x) -> f [, acc -> fin])` | `aggregate(array(1,2,3), 0, (acc, x) -> acc + x)` | `6` |
| `exists` | `(arr, x -> cond)` | `exists(tags, t -> t = 'vip')` | `true` / `false` |
| `forall` | `(arr, x -> cond)` | `forall(items, i -> i.qty > 0)` | |
| `zip_with` | `(a, b, (x, y) -> f)` | `zip_with(array(1,2), array(10,20), (x, y) -> x + y)` | `[11, 22]` |
| `map_filter` | `(m, (k, v) -> cond)` | `map_filter(attrs, (k, v) -> v IS NOT NULL)` | |
| `transform_values` / `transform_keys` | `(m, (k, v) -> f)` | `transform_values(prices, (k, v) -> v * 1.2)` | |
| `array_sort` | `(arr [, (l, r) -> cmp])` | tri personnalisé (comparateur -1/0/1) | |

### aggregate en détail
```sql
SELECT aggregate(array(1, 2, 3), 0, (acc, x) -> acc + x, acc -> acc * 10);                 -- 60
SELECT aggregate(prices, 0D, (acc, p) -> acc + p);                                         -- DOUBLE
SELECT aggregate(array(1, 2, 3, 4), named_struct('sum', 0, 'cnt', 0),
                 (acc, x) -> named_struct('sum', acc.sum + x, 'cnt', acc.cnt + 1),
                 acc -> acc.sum / acc.cnt) AS avg;                                         -- 2.5
```
- « L'accumulateur et le résultat doivent être du type de `start` » : `aggregate(array_de_double, 0, ...)` → accumulateur `INT` → erreur de type ; écrire `0D`, `0.0D` ou `CAST(0 AS DOUBLE)`. Avec `finish`, le résultat prend le type de `finish`.

### Exemple pipeline : lignes de commande
```sql
SELECT order_id,
       aggregate(transform(filter(items, i -> i.qty > 0), i -> i.qty * i.price), 0D, (a, x) -> a + x) AS total,
       exists(items, i -> i.sku LIKE 'PROMO%')                                                AS has_promo,
       size(filter(items, i -> i.qty <= 0))                                                   AS bad_lines
FROM silver.orders;
```
```python
df.select("order_id",
          F.aggregate(F.transform("items", lambda i: i.qty * i.price), F.lit(0.0), lambda a, x: a + x).alias("total"),
          F.exists("items", lambda i: i.sku.startswith("PROMO")).alias("has_promo"))
```
- Avantage : pas d'`explode` + `groupBy` (donc pas de shuffle) et pas d'UDF Python (pas de sérialisation vers Python, optimisable par Photon).
- Sur un `VARIANT`, caster d'abord : `CAST(payload:items AS ARRAY<STRUCT<sku STRING, qty INT>>)` (voir [04 — VARIANT](04-variant.md)).

### Utilitaires et générateurs
- Tableaux : `array_contains`, `array_distinct`, `array_union`, `array_except`, `arrays_overlap`, `flatten`, `slice(arr, start, len)`, `element_at(arr, i)` (base **1**, négatif = depuis la fin), `arr[i]` (base **0**), `size`, `sequence(start, stop [, step])`.

| Générateur | Tableau vide / `NULL` | Ajoute |
|---|---|---|
| `explode(arr)` | ligne **supprimée** | — |
| `explode_outer(arr)` | ligne gardée avec `NULL` | — |
| `posexplode(arr)` | supprimée | colonne `pos` (base 0) |
| `inline(array<struct>)` | supprimée | une colonne par champ du struct |

## Tableaux de comparaison / de décision
| Besoin | Outil |
|---|---|
| Sous-totaux hiérarchiques (année → mois → jour) | `ROLLUP` |
| Toutes les combinaisons de dimensions | `CUBE` (attention à 2^N) |
| Quelques niveaux précis | `GROUPING SETS` |
| Distinguer sous-total et `NULL` réel | `grouping()` / `grouping_id()` |
| Une colonne par trimestre | `PIVOT` avec liste de valeurs |
| Normaliser des colonnes répétées | `UNPIVOT` (`INCLUDE NULLS` si besoin) |
| Dernier état par clé, gros volume | `max_by(struct(*), ts)` ou `row_number` + `QUALIFY` |
| Calcul par élément d'un tableau | `transform` / `filter` / `aggregate` |
| Une ligne par élément (jointure en aval) | `explode` / `explode_outer` / `inline` |
| Cardinalité approximative rapide | `approx_count_distinct` |

| `explode` + `groupBy` | Fonction d'ordre supérieur |
|---|---|
| Shuffle, multiplication des lignes | Calcul local à la ligne |
| Perd les lignes à tableau vide (sauf `_outer`) | Garde la ligne (résultat vide / 0) |
| Nécessaire pour joindre les éléments à une autre table | Suffisant pour calculer sur le tableau |

## Pièges d'examen
- `coalesce(region, 'TOTAL')` après `ROLLUP` alors que `region` contient de vrais `NULL` : sous-totaux et données inconnues confondus → `grouping(region)`.
- Confondre le nombre de niveaux : `ROLLUP` de 3 colonnes = 4 ensembles, `CUBE` de 3 colonnes = 8.
- `grouping_id()` : la **première** colonne est le bit de poids fort (sous-total par la 1re colonne d'un `ROLLUP(a, b)` = 1, pas 2).
- `PIVOT` sur une sous-requête qui garde une colonne `id` : regroupement implicite par `id`, aucune agrégation utile.
- `PIVOT ... IN (SELECT DISTINCT ...)` : interdit, valeurs littérales seulement.
- `UNPIVOT` qui fait « disparaître » des lignes : `EXCLUDE NULLS` par défaut.
- Supposer `collect_list` ordonné ; supposer `max_by` déterministe en cas d'ex aequo.
- `aggregate(arr_double, 0, ...)` : accumulateur `INT`, erreur de type.
- `element_at(arr, 0)` : base 1, l'indice 0 est une erreur ; `arr[0]` est la forme base 0.
- `explode` sur un tableau vide supprime la ligne parent : utiliser `explode_outer` si la ligne doit rester.

## Questions flash
1. `GROUP BY ROLLUP(a, b, c)` produit combien d'ensembles de regroupement ?
<details><summary>Réponse</summary>

4 : `(a,b,c)`, `(a,b)`, `(a)`, `()`.
</details>

2. Et `CUBE(a, b, c)` ?
<details><summary>Réponse</summary>

8 (2^3).
</details>

3. Valeur de `grouping_id()` sur la ligne de total général d'un `ROLLUP(a, b)` ?
<details><summary>Réponse</summary>

3 (binaire 11).
</details>

4. Comment étiqueter « ALL » les sous-totaux sans toucher aux vrais `NULL` ?
<details><summary>Réponse</summary>

`CASE WHEN grouping(col) = 1 THEN 'ALL' ELSE col END`.
</details>

5. Comportement par défaut d'`UNPIVOT` vis-à-vis des `NULL`, et version minimale ?
<details><summary>Réponse</summary>

`EXCLUDE NULLS` ; DBR 12.2 LTS+.
</details>

6. Pourquoi fournir la liste de valeurs à `pivot()` en PySpark ?
<details><summary>Réponse</summary>

Éviter le job qui calcule les valeurs distinctes et figer le schéma de sortie.
</details>

7. Que renvoie `max_by(x, y, 2)` et depuis quelle version ?
<details><summary>Réponse</summary>

Un `ARRAY` des valeurs de `x` pour les 2 plus grands `y` ; DBR 18.1+.
</details>

8. Résultat de `aggregate(transform(filter(array(1,2,3), x -> x > 1), x -> x * 10), 0, (acc, x) -> acc + x)` ?
<details><summary>Réponse</summary>

50 (`[2,3]` → `[20,30]` → 0 + 20 + 30).
</details>

9. Quel type prend l'accumulateur de `aggregate` ?
<details><summary>Réponse</summary>

Celui de `start` (et le résultat aussi, sauf si une fonction `finish` est fournie).
</details>

10. Différence entre `explode` et `explode_outer` ?
<details><summary>Réponse</summary>

`explode` supprime les lignes dont le tableau est vide ou `NULL` ; `explode_outer` les garde avec une valeur `NULL`.
</details>

## Sources
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-groupby — `ROLLUP`, `CUBE`, `GROUPING SETS`, N+1 / 2^N, produit croisé, `GROUP BY ALL` (12.2 LTS+), `FILTER`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/grouping_id — bit de poids fort = 1re colonne, BIGINT
- https://docs.databricks.com/aws/en/sql/language-manual/functions/grouping — `grouping()`
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-pivot — `PIVOT`, regroupement implicite, nommage, littéraux
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-unpivot — `UNPIVOT`, `EXCLUDE NULLS` par défaut, 12.2 LTS+, multi-valeurs
- https://docs.databricks.com/aws/en/sql/language-manual/functions/max_by — ex aequo non déterministes, forme `limit` (18.1+)
- https://docs.databricks.com/aws/en/sql/language-manual/functions/aggregate — type de l'accumulateur, `finish`, alias `reduce`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/collect_list — ordre non déterministe
- https://docs.databricks.com/aws/en/ldp/incremental-refresh — agrégations incrémentales, `DOUBLE` → `DECIMAL`
