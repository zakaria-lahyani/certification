# Dénormaliser, pivoter, dépivoter — DP-750
> Fiche détaillée du sujet « Dénormalisation et pivot » de [04 — Nettoyage, transformation et qualité](../04-transformation-qualite.md). Objectif(s) officiel(s) : **Transform data by denormalizing, pivoting, and unpivoting data** (texte anglais du programme).

## L'essentiel en 5 lignes
- Dénormaliser, c'est payer en redondance pour économiser des jointures à la lecture : table large pré-jointe, ou enfants imbriqués en `ARRAY<STRUCT>`.
- Le sens inverse sur des données imbriquées s'appelle aplatir : `s.*`, `explode`, `explode_outer`, `inline`.
- `PIVOT` (lignes → colonnes) groupe **implicitement** par toutes les colonnes non citées, et exige des valeurs **littérales**.
- `UNPIVOT` (colonnes → lignes, DBR 12.2 LTS+) **exclut les NULL** par défaut ; `INCLUDE NULLS` les garde.
- En gold BI, l'étoile (faits + dimensions dénormalisées) reste la cible ; une table « tout-en-un » sert un usage précis : export, ML, API.

## Dénormaliser : deux formes
| Forme | Ce qu'on fait | Exemple | Pour |
|---|---|---|---|
| **Table large** (pré-jointe) | Recopier les attributs des dimensions dans chaque ligne de faits | `orders` + nom du client + région + catégorie produit | Export, extraction pour un outil sans jointure, feature table ML |
| **Imbrication** | Regrouper les enfants dans la ligne du parent | Une ligne par commande avec `ARRAY<STRUCT<sku, qty, price>>` | Document JSON, API, lecture « un objet = une ligne » |
| **Dimension dénormalisée** (étoile) | Aplatir une hiérarchie dans une seule dimension | `dim_product` avec catégorie et département (au lieu d'un flocon) | Modèle BI, une jointure par dimension |

| Gain | Coût |
|---|---|
| Moins de jointures, requêtes plus simples et plus rapides | Données répétées : plus de stockage |
| Une ligne contient tout le contexte | Mise à jour d'un attribut = réécriture de nombreuses lignes |
| Adapté aux outils qui ne joignent pas | Risque d'incohérence si la table n'est pas reconstruite |
| | Choix d'historique figé : quel nom de client garder si la dimension change (voir SCD, topic 03) ? |

- Dans Databricks, la table large se maintient le plus simplement en **materialized view** (rafraîchie à partir des sources normalisées) plutôt qu'en table recopiée à la main : voir [Materialized views](../../../02-databricks-de-professional/topics/09-data-modeling/06-materialized-views.md) (DE Pro) et le [modèle en étoile](../../../02-databricks-de-professional/topics/09-data-modeling/05-etoile.md) (DE Pro).

### Table large pré-jointe
```sql
CREATE OR REPLACE MATERIALIZED VIEW main.gold.sales_wide AS
SELECT f.order_id, f.order_date, f.qty, f.amount,
       c.customer_name, c.segment, c.country,
       p.product_name, p.category, p.department
FROM main.silver.order_lines f
LEFT JOIN main.silver.customers c ON f.customer_id = c.customer_id
LEFT JOIN main.silver.products  p ON f.product_id  = p.product_id;
```
- `LEFT JOIN` pour ne perdre aucun fait si une dimension manque (les orphelins se contrôlent à part, voir [03 — Contrôles de validation](03-controles-validation.md)).
- Contrôler l'**unicité** de chaque dimension sur la clé de jointure **avant** : une dimension non unique duplique les faits (fan-out) et gonfle les sommes.

### La même table large en PySpark
```python
from pyspark.sql import functions as F
f = spark.read.table("main.silver.order_lines")
c = spark.read.table("main.silver.customers").select("customer_id", "customer_name", "segment", "country")
p = spark.read.table("main.silver.products").select("product_id", "product_name", "category", "department")

wide = (f.join(F.broadcast(c), "customer_id", "left")      # petites dimensions : broadcast
         .join(F.broadcast(p), "product_id", "left"))
wide.write.mode("overwrite").saveAsTable("main.gold.sales_wide_tbl")
```
- `select` des seules colonnes utiles **avant** la jointure : moins de données déplacées, et pas de colonnes homonymes ambiguës.
- Joindre sur le **nom** de la clé (`"customer_id"`) garde une seule colonne de clé ; une jointure par expression en garde deux.
- Le broadcast ne vaut que pour une dimension **petite** ; sinon, laisser l'AQE choisir (voir [Jointures et unions](../../../01-databricks-de-associate/topics/03-transformation-modeling/02-combiner-jointures-unions.md)).

### Imbriquer les enfants dans le parent
```sql
CREATE OR REPLACE TABLE main.gold.orders_nested AS
SELECT o.order_id, o.order_date, o.customer_id,
       named_struct('city', o.ship_city, 'zip', o.ship_zip)        AS ship_to,
       collect_list(named_struct('sku', l.sku, 'qty', l.qty, 'price', l.price)) AS lines,
       sum(l.qty * l.price)                                        AS order_total
FROM main.silver.orders o
JOIN main.silver.order_lines l ON l.order_id = o.order_id
GROUP BY o.order_id, o.order_date, o.customer_id, o.ship_city, o.ship_zip;
```
```python
from pyspark.sql import functions as F
nested = (lines.groupBy("order_id")
  .agg(F.collect_list(F.struct("sku", "qty", "price")).alias("lines")))
```
- `collect_list` garde les doublons et **ne garantit pas l'ordre** : trier avec `array_sort` (ou `sort_array`) si l'ordre compte.
- `struct` / `named_struct` pour un objet, `collect_list(struct(...))` pour une liste d'objets, `map_from_entries` pour une map clé-valeur.

## Aplatir : le chemin inverse
| Fonction | Entrée | Sortie | NULL ou tableau vide |
|---|---|---|---|
| `s.*` (expansion de struct) | `STRUCT` | Une colonne par champ | — |
| `explode(arr)` | `ARRAY` ou `MAP` | Une ligne par élément | **Ligne supprimée** |
| `explode_outer(arr)` | idem | idem | Ligne gardée avec `NULL` |
| `posexplode(arr)` | `ARRAY` | Position + élément | Ligne supprimée |
| `inline(arr_of_structs)` | `ARRAY<STRUCT>` | Une ligne par struct, une colonne par champ | Ligne supprimée |
| `inline_outer(...)` | idem | idem | Ligne gardée |

```sql
SELECT order_id, ship_to.*, l.sku, l.qty
FROM main.gold.orders_nested
LATERAL VIEW explode(lines) t AS l;

SELECT order_id, inline(lines) FROM main.gold.orders_nested;     -- colonnes sku, qty, price
```
- Le détail de `explode` et des fonctions d'ordre supérieur (`transform`, `filter`, `aggregate`) est dans [Colonnes et lignes](../../../01-databricks-de-associate/topics/03-transformation-modeling/03-colonnes-et-lignes.md) (DE Associate) et [Agrégations avancées](../../../02-databricks-de-professional/topics/03-data-manipulation/03-agregations.md) (DE Pro).
- Piège classique : `explode` sur une commande **sans lignes** la fait disparaître du résultat ; `explode_outer` la garde.

## PIVOT : lignes → colonnes
```sql
SELECT year, region, q1, q2, q3, q4
FROM sales
PIVOT (sum(sales) AS sales FOR quarter IN (1 AS q1, 2 AS q2, 3 AS q3, 4 AS q4));
```
Règles de la référence SQL :
- **Groupement implicite** : toutes les colonnes de l'entrée qui ne sont ni dans l'agrégat ni dans le `FOR` deviennent des colonnes de groupement. Pour agréger **toutes** les régions, il faut **retirer** `region` de l'entrée par une sous-requête.
- Les valeurs de `IN (...)` doivent être des **littéraux** (`NON_LITERAL_PIVOT_VALUES` sinon) : la liste des colonnes est fixe.
- Plusieurs agrégats : colonnes nommées `alias-valeur_alias-agrégat`, par exemple `q1_total`, `q1_avg`.
- Pivot sur plusieurs colonnes : `FOR (quarter, region) IN ((1, 'east') AS q1_east, ...)`.
- Équivalent sans `PIVOT` : `sum(sales) FILTER (WHERE quarter = 1) AS q1`, avec `GROUP BY` explicite.

```sql
-- Agréger toutes les régions : retirer region AVANT le pivot
SELECT year, q1, q2, q3, q4
FROM (SELECT year, quarter, sales FROM sales) AS s
PIVOT (sum(sales) AS sales FOR quarter IN (1 AS q1, 2 AS q2, 3 AS q3, 4 AS q4));
```
```python
(df.groupBy("year")
   .pivot("quarter", [1, 2, 3, 4])          # liste fournie : pas de job pour découvrir les valeurs
   .agg(F.sum("sales")))
```
- En PySpark, le groupement est **explicite** (`groupBy`) ; sans liste de valeurs, Spark calcule d'abord les valeurs distinctes (un job de plus, plafond `spark.sql.pivotMaxValues`).
- Une combinaison absente donne `NULL`, pas `0` : `coalesce(q1, 0)` si le rapport l'exige.

## UNPIVOT : colonnes → lignes
```sql
-- Une colonne de valeurs
SELECT * FROM quarterly_sales
UNPIVOT INCLUDE NULLS (sales FOR quarter IN (q1 AS `Jan-Mar`, q2 AS `Apr-Jun`, q3 AS `Jul-Sep`, q4 AS `Oct-Dec`));

-- Plusieurs colonnes de valeurs à la fois
SELECT * FROM oncall
UNPIVOT ((name, email, phone) FOR precedence IN ((name1, email1, phone1) AS primary,
                                                 (name2, email2, phone2) AS secondary));
```
- **DBR 12.2 LTS+** et Databricks SQL. Défaut : **`EXCLUDE NULLS`** (les lignes dont la valeur est NULL disparaissent).
- La colonne de noms (`quarter`) est de type `STRING` ; la colonne de valeurs prend le **type commun** des colonnes dépivotées, sinon `UNPIVOT_VALUE_DATA_TYPE_MISMATCH`.
- Multi-valeurs : chaque tuple doit avoir autant de colonnes que de colonnes de valeurs (`UNPIVOT_VALUE_SIZE_MISMATCH`) ; sans alias, le nom est la concaténation des colonnes avec `_`.
- Équivalent documenté : `inline(arrays_zip(array('Jan-Mar', ...), array(q1, ...))) AS (quarter, sales)`.
- PySpark : `df.unpivot(ids, values, "quarter", "sales")` (alias `melt`, Spark 3.4+) ; en SQL plus ancien, `stack(n, ...)`.

## Quand utiliser quoi
| Besoin | Transformation |
|---|---|
| Rapport « un mois par colonne » | `PIVOT` (ou `FILTER` par colonne) |
| Fichier Excel avec une colonne par mois à charger en silver | `UNPIVOT` vers un format long (une ligne par mois) |
| Plusieurs colonnes « téléphone1, téléphone2 » à normaliser | `UNPIVOT` multi-valeurs |
| Export d'un fichier plat pour un partenaire | Table large (MV ou `CREATE TABLE AS`) |
| API qui veut une commande et ses lignes en un objet | Imbrication `collect_list(named_struct(...))` |
| JSON imbriqué à exploiter en SQL | Aplatir : `s.*`, `explode_outer`, `inline` |
| Modèle Power BI ou dashboard | Étoile : faits + dimensions dénormalisées, pas une seule table géante |
| Feature table pour un modèle ML (une ligne par client) | Agrégats par client + `PIVOT` des comportements (une colonne par canal) |
| Hiérarchie produit → catégorie → département à simplifier | Dimension aplatie (jointures dans une MV), au lieu d'un flocon |
| Comparer deux périodes côte à côte | `PIVOT` sur la période, ou `FILTER (WHERE ...)` par colonne |

- Format **long** (une ligne par mesure) : facile à filtrer, agréger, faire évoluer (un nouveau mois = de nouvelles lignes). Format **large** (une colonne par mesure) : lisible, mais chaque nouvelle valeur ajoute une colonne, donc un changement de schéma. Le silver est en général long ; on pivote au plus près de l'affichage.

## Tableaux de comparaison / de décision
| | `PIVOT` | `UNPIVOT` |
|---|---|---|
| Sens | Lignes → colonnes | Colonnes → lignes |
| Groupement | Implicite sur les colonnes non citées | Aucun : les colonnes non citées sont recopiées |
| Valeurs | Littéraux obligatoires dans `IN` | Noms de colonnes dans `IN` |
| NULL | Combinaison absente = `NULL` | Exclus par défaut (`EXCLUDE NULLS`) |
| Équivalent | `agg(...) FILTER (WHERE ...)` + `GROUP BY` | `inline(arrays_zip(...))`, `stack` |
| PySpark | `groupBy().pivot(col, values).agg(...)` | `unpivot` / `melt` |

| | Table large | Imbrication | Étoile |
|---|---|---|---|
| Jointures à la lecture | Aucune | Aucune | Une par dimension |
| Redondance | Forte | Faible (le parent n'est pas répété) | Faible |
| Évolution d'un attribut | Réécriture massive | Réécriture du parent | Mise à jour de la dimension |
| Usage type | Export, ML | API, documents | BI, dashboards |

## Pièges d'examen
- Laisser une colonne inutile dans l'entrée d'un `PIVOT` : elle devient une clé de groupement et multiplie les lignes.
- Mettre une expression ou une sous-requête dans `IN (...)` du `PIVOT` : seules des valeurs littérales sont acceptées.
- Oublier que `UNPIVOT` supprime les lignes dont la valeur est NULL : `INCLUDE NULLS` pour les garder.
- `UNPIVOT` de colonnes de types incompatibles (`INT` et `STRING`) : erreur de type commun ; caster avant.
- `explode` sur un tableau vide ou NULL : la ligne parente disparaît ; `explode_outer`.
- Croire que `collect_list` conserve l'ordre des lignes : non garanti, trier explicitement.
- Joindre une dimension non unique pour dénormaliser : les faits sont dupliqués, les totaux faussés.
- Proposer une seule table géante pour un modèle BI : l'étoile reste la recommandation, la table large sert un usage précis.
- Lire un `NULL` de pivot comme un zéro : c'est une combinaison absente.
- Pivoter dès le silver : chaque nouvelle valeur (un nouveau mois, un nouveau statut) devient une nouvelle colonne, donc un changement de schéma ; garder le format long et pivoter au plus près de l'affichage.

## Questions flash
1. Quelles colonnes deviennent des colonnes de groupement dans un `PIVOT` SQL ?
<details><summary>Réponse</summary>

Toutes les colonnes de l'entrée qui ne sont ni dans l'expression d'agrégat ni dans la liste `FOR`.
</details>

2. Comment obtenir un pivot par année seulement, alors que la table a aussi `region` ?
<details><summary>Réponse</summary>

Retirer `region` de l'entrée : `FROM (SELECT year, quarter, sales FROM sales) PIVOT (...)`.
</details>

3. Quel est le comportement par défaut d'`UNPIVOT` vis-à-vis des NULL ?
<details><summary>Réponse</summary>

`EXCLUDE NULLS` : les lignes dont la valeur est NULL sont retirées.
</details>

4. Comment nommer les colonnes d'un pivot à deux agrégats `total` et `avg` sur la valeur `q1` ?
<details><summary>Réponse</summary>

`q1_total` et `q1_avg`.
</details>

5. Quelle fonction transforme un `ARRAY<STRUCT>` en lignes et colonnes en une seule étape ?
<details><summary>Réponse</summary>

`inline` (ou `inline_outer` pour garder les lignes dont le tableau est vide ou NULL).
</details>

6. Comment imbriquer les lignes de commande dans la commande ?
<details><summary>Réponse</summary>

`collect_list(named_struct('sku', sku, 'qty', qty, ...))` avec un `GROUP BY` sur la commande.
</details>

7. Quel risque si la dimension jointe n'est pas unique sur sa clé ?
<details><summary>Réponse</summary>

Fan-out : chaque fait est dupliqué autant de fois que la clé apparaît, et les sommes sont gonflées.
</details>

8. Depuis quel runtime `UNPIVOT` est-il disponible ?
<details><summary>Réponse</summary>

DBR 12.2 LTS et plus (et Databricks SQL).
</details>

9. Quel objet Databricks pour maintenir une table large à jour à partir de sources normalisées ?
<details><summary>Réponse</summary>

Une materialized view, rafraîchie à partir des tables sources.
</details>

10. Quel équivalent sans `PIVOT` pour une colonne `q1` ?
<details><summary>Réponse</summary>

`sum(sales) FILTER (WHERE quarter = 1) AS q1` avec un `GROUP BY` explicite.
</details>

## Points non confirmés
- Aucun.

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-syntax-qry-select-pivot — syntaxe `PIVOT`, groupement implicite, littéraux, nommage multi-agrégats, équivalent `FILTER`
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-syntax-qry-select-unpivot — syntaxe `UNPIVOT`, DBR 12.2 LTS+, `EXCLUDE NULLS` par défaut, multi-valeurs, type commun, équivalent `inline(arrays_zip(...))`
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-functions-builtin — `inline`, `inline_outer`, `explode_outer`, `posexplode`, `stack`
