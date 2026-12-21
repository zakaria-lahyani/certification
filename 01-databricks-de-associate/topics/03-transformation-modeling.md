# 3. Data Transformation and Modeling — 22 %
> Databricks DE Associate · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [Bronze vers Silver : nulls, types, écriture](03-transformation-modeling/01-bronze-vers-silver.md) — `dropna`/`fillna`/`coalesce`, `cast` vs `try_cast` (ANSI), formats de date, CTAS, `INSERT`, `MERGE`, modes de `saveAsTable`
- [Combiner : jointures et unions](03-transformation-modeling/02-combiner-jointures-unions.md) — 7 types de jointure en SQL et PySpark, broadcast et hints, colonnes dupliquées, `union` vs `unionByName`, `UNION`/`INTERSECT`/`EXCEPT`
- [Colonnes et lignes](03-transformation-modeling/03-colonnes-et-lignes.md) — `withColumn(s)`, `select`, `drop`, renommage, `split` regex, `explode` et variantes, filtres, `when`, fonctions d'ordre supérieur
- [Dédoublonnage et agrégats](03-transformation-modeling/04-dedup-et-agregats.md) — `distinct` vs `dropDuplicates`, `row_number`/`rank`/`dense_rank`, `groupBy`/`agg`, comptages et NULL, `approx_count_distinct`, `describe` vs `summary`, `pivot`
- [Paramètres de tuning Spark](03-transformation-modeling/05-tuning-spark.md) — `shuffle.partitions`, `default.parallelism`, `repartition` vs `coalesce`, mémoire au niveau compute, seuils de broadcast, AQE, limites serverless, méthode de re-mesure
- [Couche Gold](03-transformation-modeling/06-couche-gold.md) — view, temp view, materialized view, streaming table, table : refresh, droits, limites, datasets des pipelines déclaratifs
- [Qualité des données](03-transformation-modeling/07-qualite-des-donnees.md) — expectations warn/drop/fail, `expect_all`, `CHECK`/`NOT NULL`, quarantaine, MV de validation, anomaly detection et data profiling

## Ce qu'il faut maîtriser

> Section la plus lourde (~10 questions sur 45). Beaucoup de questions « quel code produit X ? » : connais l'équivalent **PySpark ↔ SQL** de chaque opération.

### 1. Bronze → Silver : nettoyage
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
⚠️ `SELECT DISTINCT` (toutes les colonnes) ≠ `dropDuplicates(["order_id"])` (sous-ensemble). Deux versions d'une même commande avec un montant différent survivent à un `DISTINCT`.

| Besoin | PySpark | SQL |
|---|---|---|
| Retirer les lignes avec NULL | `df.na.drop()` = `dropna(how="any", thresh=None, subset=None)` | `WHERE c IS NOT NULL` |
| Remplacer les NULL | `df.na.fill({"c": "X", "n": 0})` = `fillna(...)` | `coalesce(c, 'X')`, `ifnull`, `nvl` |
| Premier non-NULL entre colonnes | `F.coalesce("a", "b", F.lit(0))` | `coalesce(a, b, 0)` |
| Tester NULL | `isNull()` / `isNotNull()` | `IS NULL` / `IS NOT NULL` |
| Typer | `col.cast("int")` | `CAST(c AS INT)`, `c::int` |
| Typer sans échouer | `F.expr("try_cast(c AS INT)")` | `try_cast(c AS INT)` → NULL si invalide |
| Date / timestamp | `F.to_date(c, "dd/MM/yyyy")`, `F.to_timestamp(c, fmt)` | `to_date(c, 'dd/MM/yyyy')`, `to_timestamp(c, fmt)` |
| Nettoyer du texte | `F.trim`, `F.lower`, `F.upper`, `F.regexp_replace` | `trim`, `lower`, `upper`, `regexp_replace` |

- `fillna(valeur, subset)` **ignore silencieusement** les colonnes dont le type ne correspond pas : `fillna(0)` ne touche que les colonnes numériques, `fillna("X")` que les chaînes. Avec un **dict**, `subset` est ignoré.
- **ANSI mode** : activé par défaut en Spark 4.0 / **DBR 17.0+**, sur **serverless** (`spark.sql.ansi.enabled=true`) et sur les SQL warehouses. Avec ANSI, `CAST('abc' AS INT)` **lève une erreur** ; sans ANSI, il renvoie NULL. `try_cast` renvoie toujours NULL.
- `count(col)` / `avg(col)` ignorent les NULL ; `count(*)` compte toutes les lignes.

### 2. Écrire la table Silver/Gold
| Commande | Effet | À retenir |
|---|---|---|
| `CREATE TABLE ... AS SELECT` (CTAS) | Crée la table, schéma **déduit** de la requête | Pas de clause de contrainte en CTAS |
| `CREATE OR REPLACE TABLE ... AS` | Remplace contenu **et** schéma | **Atomique**, l'historique est **conservé** (`RESTORE` possible), les lecteurs ne sont pas interrompus |
| `DROP TABLE` puis `CREATE` | — | Anti-pattern : non atomique, historique perdu |
| `INSERT INTO` / `mode("append")` | Ajoute | Doublons possibles si on rejoue |
| `INSERT OVERWRITE` / `mode("overwrite")` | Remplace les données | Le schéma doit être compatible |
| `INSERT INTO ... REPLACE WHERE pred` / `.option("replaceWhere", pred)` | Remplace seulement les lignes du prédicat | Overwrite sélectif |
| `MERGE INTO` | Upsert / delete incrémental | Pattern standard Silver |

```sql
MERGE INTO main.silver.customers t
USING updates s                      -- source DÉJÀ dédoublonnée sur la clé
ON t.customer_id = s.customer_id
WHEN MATCHED AND s.op = 'DELETE' THEN DELETE
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *
WHEN NOT MATCHED BY SOURCE THEN DELETE;   -- cibles absentes de la source (DBR 12.2+)
```
- **Une seule ligne source** peut matcher une ligne cible ; sinon le MERGE **échoue** → dédoublonne la source (`row_number`) avant.
- Les doublons **internes à la source** sans correspondance cible sont **insérés en double** : MERGE ne dédoublonne que contre la cible.
- Plusieurs clauses du même type sont évaluées **dans l'ordre** ; toutes sauf la dernière doivent avoir une condition.
- `UPDATE SET *` / `INSERT *` mappent par **nom** : erreur d'analyse si les colonnes diffèrent (sauf schema evolution).

### 3. Combiner des DataFrames
| Opération | PySpark | SQL | Résultat |
|---|---|---|---|
| Inner | `a.join(b, "id")` (défaut `how="inner"`) | `a JOIN b USING (id)` | Lignes présentes des deux côtés |
| Left | `a.join(b, "id", "left")` | `LEFT JOIN` | Tout `a`, NULL si absent de `b` |
| Full | `"full"` / `"outer"` | `FULL OUTER JOIN` | Tout des deux côtés |
| Semi | `"left_semi"` / `"semi"` | `LEFT SEMI JOIN` | Lignes de `a` qui ont un match ; **colonnes de `a` seulement**, pas de duplication |
| Anti | `"left_anti"` / `"anti"` | `LEFT ANTI JOIN` | Lignes de `a` **sans** match (orphelins) |
| Multi-clés | `a.join(b, ["id", "dt"])` | `USING (id, dt)` ou `ON a.id=b.id AND a.dt=b.dt` | Toutes les clés doivent matcher |
| Broadcast | `a.join(F.broadcast(b), "id")` ou `b.hint("broadcast")` | `SELECT /*+ BROADCAST(b) */ ...` (alias `BROADCASTJOIN`, `MAPJOIN`) | Petite table copiée sur chaque executor → **pas de shuffle du gros côté** |
| Cross | `a.crossJoin(b)` | `CROSS JOIN` | Produit cartésien : N × M lignes |
| Union | `a.union(b)` (= `unionAll`) | `UNION ALL` | **Garde les doublons**, aligne **par position**, noms de `a` |
| Union par nom | `a.unionByName(b, allowMissingColumns=True)` | Pas de `BY NAME` dans la page *Set operators* de Databricks SQL → lister les colonnes **dans le même ordre** dans chaque `SELECT` | Aligne par **nom** ; colonnes absentes → NULL |
| Union dédoublonnée | `a.union(b).distinct()` | `UNION` (= `UNION DISTINCT`) | Supprime **tous** les doublons, y compris ceux internes à `a` |

- **Colonnes dupliquées** : `on="id"` ou `on=["id","dt"]` (noms) → la clé n'apparaît **qu'une fois**. `on=a.id == b.id` (expression) → **deux colonnes `id`**, à lever avec `.drop(b.id)`, `select(a.id, ...)` ou des alias (`a.alias("a")`).
- **NULL dans les clés** : `NULL = NULL` n'est pas vrai → ces lignes ne matchent jamais. Pour les faire matcher : `a.k.eqNullSafe(b.k)` / `a.k <=> b.k`.
- **Clés non uniques** à droite : un inner/left join **multiplie** les lignes de gauche (fan-out). Dédoublonne la dimension avant.
- Un hint n'est **pas garanti** : la stratégie doit supporter le type de jointure. On ne broadcast pas le côté préservé (ex. la gauche d'un `LEFT JOIN`), ni un full outer en broadcast hash join.
- `unionByName` sans `allowMissingColumns` → **erreur** si une colonne manque d'un côté.
- **Opérateurs ensemblistes SQL** : `UNION`, `INTERSECT`, `EXCEPT` (alias **`MINUS`**), chacun avec `[ALL | DISTINCT]` ; **`DISTINCT` est le défaut**. PySpark : `intersect` / `intersectAll`, `subtract` (= `EXCEPT DISTINCT`) / `exceptAll`.

### 4. Colonnes, lignes, structure
| Besoin | PySpark | SQL |
|---|---|---|
| Ajouter / remplacer | `withColumn("total", F.col("q") * F.col("p"))`, `withColumns({...})` | `SELECT *, q*p AS total` |
| Supprimer | `drop("c1", "c2")` (colonne absente = ignorée) | `SELECT * EXCEPT (c1, c2)` |
| Renommer | `withColumnRenamed("old", "new")`, `alias` | `AS new` |
| Découper | `F.split("full_name", " ")` → array ; `[0]` ou `getItem(0)` (**base 0**) | `split(full_name, ' ')[0]`, `element_at(arr, 1)` (**base 1**) |
| Filtrer | `filter((F.col("c") == "FR") & (F.col("t") > 0))` = `where(...)` | `WHERE c = 'FR' AND t > 0` |
| Exploser un tableau | `F.explode("items")`, `F.explode_outer`, `F.posexplode` | `explode(items)` dans le `SELECT` ou `LATERAL VIEW [OUTER] explode(items) t AS item` |
| Champ de struct | `F.col("address.city")`, `select("address.*")` | `address.city`, `address.*` |
| JSON string → struct | `F.from_json("raw", schema)` | `from_json(raw, 'a INT, b STRING')`, `raw:a` (variant/JSON path) |

- `split` prend une **regex** : `split(c, ".")` ou `split(c, "|")` ne font pas ce que tu crois → échappe : `"\\."`, `"\\|"`.
- `explode` **supprime** les lignes dont le tableau est vide ou NULL ; `explode_outer` les **garde** avec NULL ; `posexplode` ajoute la colonne `pos` (base 0). Une map explosée donne `key`, `value`.
- **Opérateurs `&` / `|`** en PySpark : parenthèses obligatoires autour de chaque condition.
- DDL Delta : `ALTER TABLE t ADD COLUMNS (c INT)` ; `RENAME COLUMN` et `DROP COLUMN` exigent le **column mapping** (`'delta.columnMapping.mode' = 'name'`), qui n'est pas activé par défaut.

### 5. Dédoublonnage et agrégations
| Besoin | PySpark | SQL |
|---|---|---|
| Doublons exacts | `distinct()` = `dropDuplicates()` | `SELECT DISTINCT *` |
| Doublons sur une clé | `dropDuplicates(["k"])` — **ligne gardée non garantie** | — |
| Garder la plus récente | `row_number().over(Window.partitionBy("k").orderBy(F.desc("ts")))` puis `rn == 1` | `QUALIFY row_number() OVER (PARTITION BY k ORDER BY ts DESC) = 1` |
| Compter les lignes | `df.count()` (action → int), `F.count("*")` | `count(*)` |
| Compter les non-NULL | `F.count("c")` | `count(c)` |
| Distinct exact | `F.count_distinct("c")` (alias `countDistinct`) | `count(DISTINCT c)` |
| Distinct approché | `F.approx_count_distinct("c", rsd=0.05)` | `approx_count_distinct(c[, 0.05])` |
| Moyenne | `F.mean("c")` = `F.avg("c")` | `avg(c)` / `mean(c)` |
| Profil rapide | `df.describe()`, `df.summary()` | — (`DESCRIBE` = schéma, pas des stats) |

- `approx_count_distinct` : **HyperLogLog++**, erreur relative max par défaut **5 %** (`rsd=0.05`) ; bien plus rapide et moins gourmand qu'un distinct exact sur des cardinalités énormes. Les NULL ne sont pas comptés (comme `count(DISTINCT)`).
- `describe()` : count, mean, stddev, min, max. `summary()` : idem **+ quartiles approchés 25 %, 50 %, 75 %**, et accepte une liste (`summary("count", "min", "90%")`). Les deux renvoient des colonnes **string**.
- `groupBy("k").count()` est une **transformation** (colonne `count`) ; `df.count()` est une **action**.
- `dropDuplicates` en streaming garde tout l'état → borne-le avec `withWatermark` (ou `dropDuplicatesWithinWatermark`).

### 6. Paramètres de tuning de base
| Paramètre | Rôle | Défaut | Où le régler |
|---|---|---|---|
| `spark.sql.shuffle.partitions` | Nb de partitions après un shuffle **DataFrame/SQL** (join, groupBy, distinct, window) | **200** (Spark). Databricks : `auto` = *auto-optimized shuffle* ; **serverless : `auto`** | Session : `spark.conf.set(...)` / `SET` — modifiable en serverless |
| `spark.default.parallelism` | Nb de partitions par défaut des **RDD** (`parallelize`, `reduceByKey`, `join` RDD) | Total des cœurs des executors (min 2) ; en local, nb de cœurs | Config du cluster classic. **Sans effet** sur DataFrame/SQL ; API RDD indisponible en serverless / standard access mode |
| `spark.executor.memory` | Mémoire JVM par executor | 1g en Spark brut ; Databricks la dérive du **type de nœud** | **Compute classic uniquement** (ou choisir un plus gros nœud). Pas en session, pas en serverless |
| `spark.driver.memory` | Mémoire JVM du driver | 1g en Spark brut ; dérivée du type de nœud | Idem. Utile pour `collect()`, `toPandas()`, construction des broadcasts |
| `spark.sql.autoBroadcastJoinThreshold` | Taille max (estimée par les stats) d'une table broadcastée **à la planification** | **10 Mo** ; `-1` désactive | Session sur classic ; **non modifiable en serverless** |
| `spark.databricks.adaptive.autoBroadcastJoinThreshold` | Seuil de conversion en broadcast **à l'exécution** (AQE) | **30 Mo** sur Databricks | Bonus, culture |

**AQE (Adaptive Query Execution)** — activé par défaut (Spark ≥ 3.2, Databricks) ; ne s'applique pas aux requêtes **streaming** :
- **Coalesce** les petites partitions post-shuffle vers ~64 Mo (`advisoryPartitionSizeInBytes`) → 200 partitions minuscules deviennent quelques tâches.
- **Convertit** un sort-merge join en **broadcast hash join** quand la taille réelle d'un côté passe sous 30 Mo.
- **Split** les partitions skewées des **jointures** (sort-merge / shuffle hash) — pas des agrégations (`groupBy` skewé → *salting*).
- Propage les relations vides.
- `spark.sql.shuffle.partitions=auto` (Databricks) : le nombre initial de partitions est choisi automatiquement.

**Re-mesurer (méthode)** :
1. Mesure de référence : durée du run + **Spark UI** (classic : onglets SQL/DataFrame et Stages — nb de tâches, shuffle read/write, **spill**, min/médiane/max) ou **query profile** (serverless : pas de Spark UI).
2. Lis le plan : `df.explain("formatted")` → `BroadcastHashJoin` vs `SortMergeJoin`, `AdaptiveSparkPlan isFinalPlan=true`, `AQEShuffleRead coalesced` (nom Spark 3.2+ ; la page AQE de Databricks écrit encore `CustomShuffleReader` *Coalesced*, même nœud).
3. Change **un seul** paramètre, relance la même action (ex. `df.write.format("noop").mode("overwrite").save()` pour exécuter sans écrire), compare.
4. Garde le changement seulement s'il améliore la durée **et** ne crée pas de spill / d'OOM. Détails : [fiche 06](06-troubleshooting-optimization.md).

| Symptôme (Spark UI) | Levier |
|---|---|
| Des centaines de tâches de quelques Ko/Mo | ↓ `shuffle.partitions` ou laisser AQE coalescer / `auto` |
| Peu de tâches énormes, **spill** disque | ↑ `shuffle.partitions` (ou nœuds plus gros) |
| Sort-merge join avec une petite dimension | `broadcast()` / hint, ou ↑ seuil (classic) |
| OOM driver sur un broadcast ou `collect()` | ↑ mémoire driver (nœud plus gros), réduire ce qui est broadcasté |
| Une tâche max >> médiane sur un join | AQE skew join (déjà actif) ; sur un `groupBy` → salting |

### 7. Objets Gold dans Unity Catalog
| | **View** | **Materialized view (MV)** | **Streaming table (ST)** | **Table Delta** |
|---|---|---|---|---|
| Stockage | Aucun : texte de la requête dans le metastore | Résultat stocké dans une table Delta sous-jacente | Table Delta | Table Delta |
| Calcul | À **chaque lecture** | Au **refresh** (manuel, `SCHEDULE`, `TRIGGER ON UPDATE`, update de pipeline) | Au refresh / en continu dans un pipeline | Quand **ton code** écrit |
| Incrémental | Non (toujours à jour) | **Oui si possible** (sources Delta avec *row tracking*), sinon full ; un cost model choisit | Oui : chaque ligne source traitée **une fois** (append) | Selon ton code (`MERGE`) |
| Créer en SQL hors pipeline | Toute compute UC | **SQL warehouse Pro ou Serverless**, ou notebook serverless DBR 18.1+ | Tout SQL warehouse UC (même classic), ou notebook serverless DBR 18.1+ | Toute compute UC |
| Dans un pipeline | `CREATE TEMPORARY VIEW` / `@dp.temporary_view` | `CREATE OR REFRESH MATERIALIZED VIEW` / `@dp.materialized_view` | `CREATE OR REFRESH STREAMING TABLE` / `@dp.table` | — |
| Prérequis | — | Workspace **UC + serverless** ; refresh par un **pipeline serverless** auto-créé | Idem | — |
| Privilège schéma | `CREATE TABLE` | `CREATE MATERIALIZED VIEW` | `CREATE TABLE` | `CREATE TABLE` |
| Cas d'usage Gold | Logique légère, sécurité, renommage pour la BI | **Agrégats coûteux lus souvent** par la BI | Ingestion / transformations **append-only** à faible latence | Contrôle total, upserts, SCD maison |

```sql
-- MV standalone (SQL warehouse Pro/Serverless), rafraîchie toutes les heures
CREATE OR REPLACE MATERIALIZED VIEW main.gold.daily_revenue
SCHEDULE EVERY 1 HOUR
AS SELECT order_date, country, SUM(amount) AS revenue, COUNT(*) AS n_orders
FROM main.silver.orders GROUP BY order_date, country;
REFRESH MATERIALIZED VIEW main.gold.daily_revenue;          -- SYNC par défaut ; ASYNC possible ; FULL = tout recalculer

-- ST standalone sur des fichiers (Auto Loader)
CREATE OR REFRESH STREAMING TABLE main.bronze.sales
SCHEDULE EVERY 1 HOUR
AS SELECT * FROM STREAM read_files('/Volumes/main/raw/sales', format => 'json');
```
```python
# Lakeflow Spark Declarative Pipelines (ex-Delta Live Tables) — `import dlt` marche encore, `pipelines` est recommandé
from pyspark import pipelines as dp
from pyspark.sql import functions as F

@dp.table                                   # retourne un DataFrame streaming → streaming table
def silver_orders():
    return spark.readStream.table("bronze_orders").where("order_id IS NOT NULL")

@dp.materialized_view                       # DataFrame batch → materialized view
def gold_daily_revenue():
    return spark.read.table("silver_orders").groupBy("order_date").agg(F.sum("amount").alias("revenue"))
```
- **Refresh MV** : le propriétaire, ou un utilisateur avec `SELECT` + `REFRESH`. **Refresh ST** : le propriétaire, ou `SELECT` + `MANAGE`. Le refresh tourne avec les **droits du propriétaire**.
- **ST** : changer la requête ne retraite **pas** l'existant (seules les nouvelles lignes suivent la nouvelle définition) → `REFRESH STREAMING TABLE t FULL` (tronque puis relit tout ; dangereux si la source a une rétention courte, ex. Kafka).
- **MV** : pas de time travel, pas d'`OPTIMIZE`/`VACUUM` manuels (maintenance automatique), pas de colonnes identity ; `CREATE` est synchrone (bloque jusqu'au premier chargement).
- **CDC / SCD** dans un pipeline : **AUTO CDC** (ex-`APPLY CHANGES INTO`, Python `dp.create_auto_cdc_flow`) avec `KEYS`, `SEQUENCE BY`, `STORED AS SCD TYPE 1 | 2`.
- **Metric views** (bonus) : mesures et dimensions métier définies en **YAML**, interrogées en SQL.
- **Temporary view** : non enregistrée dans UC ; portée notebook/session (requête en DBSQL). Les *global temp views* ne sont pas supportées en serverless.

### 8. Qualité des données
**Expectations** (MV, ST et temporary views d'un pipeline, ou MV/ST standalone) :

| Action | SQL | Python | Ligne invalide | Métriques |
|---|---|---|---|---|
| **warn** (défaut) | `CONSTRAINT c EXPECT (cond)` | `@dp.expect("c", "cond")` | **Écrite** dans la cible | Oui |
| **drop** | `... ON VIOLATION DROP ROW` | `@dp.expect_or_drop` | Supprimée avant écriture | Oui (compteur) |
| **fail** | `... ON VIOLATION FAIL UPDATE` | `@dp.expect_or_fail` | L'update **échoue**, rollback **atomique** de la table | **Non** (l'update a échoué) |

- Plusieurs expectations en SQL : séparées par des **virgules** dans la liste. Regroupement avec une action commune : **Python uniquement** (`@dp.expect_all`, `expect_all_or_drop`, `expect_all_or_fail` avec un dict `{nom: condition}`).
- L'expression : littéraux, colonnes, fonctions **déterministes** ; pas d'agrégat, de window, de sous-requête. Pour un contrôle d'unicité ou de nombre de lignes → une **MV de validation** (`GROUP BY pk HAVING`) avec `expect_or_fail`.
- Métriques : bouton **View data quality** dans l'onglet *Tables* du pipeline, et l'**event log**. Pour une MV/ST standalone : event log seulement.
- Fail en mode **triggered** : les autres flows parallèles continuent ; en **continuous** : le flow et ses dépendants s'arrêtent.
- **Quarantaine** : garder toutes les lignes, calculer `is_quarantined = NOT (règle1 AND règle2)`, puis une vue/table `valid` (`is_quarantined = false`) et une `invalid` (`= true`). Les métriques sont gardées, rien n'est perdu.

**Contraintes Delta** (toute table Delta, hors pipeline) :
```sql
ALTER TABLE main.silver.orders ADD CONSTRAINT amount_pos CHECK (amount >= 0);
ALTER TABLE main.silver.orders ALTER COLUMN order_id SET NOT NULL;
ALTER TABLE main.silver.orders DROP CONSTRAINT amount_pos;
```
- Une écriture qui viole une contrainte → **toute la transaction échoue** (rien n'est écrit), contrairement à `DROP ROW`.
- `ADD CONSTRAINT` / `SET NOT NULL` **vérifient d'abord les lignes existantes** et échouent si l'une viole la règle.
- `PRIMARY KEY` / `FOREIGN KEY` sont **informatives**, **non appliquées** : elles n'empêchent pas les doublons.

**Data quality monitoring** (surveillance après coup, sans bloquer les écritures) :
| Brique | Niveau | Ce qu'elle fait |
|---|---|---|
| **Anomaly detection** | **Schéma** (activable sur jusqu'à 50 schémas à la fois depuis le catalog) | Évalue automatiquement la **fraîcheur** (*freshness*) et la **complétude** (*completeness*) de chaque table à partir de son historique |
| **Data profiling** (ex-**Lakehouse Monitoring**) | **Table** | Statistiques de profil et dérive dans le temps (tables de métriques + dashboard) |
- Tourne en **serverless**, facturé dans le produit `DATA_QUALITY_MONITORING` ; **ne modifie pas** les tables surveillées.
- Différence avec les expectations / `CHECK` : celles-ci **agissent à l'écriture** (garder, supprimer, échouer) ; le monitoring **observe et alerte** ensuite.

## Mind map
```mermaid
mindmap
  root((Transformation))
    Bronze vers Silver
      Nulls dropna fillna coalesce
      Types cast try_cast to_date
      Ecriture CTAS MERGE
    Combiner
      Inner left semi anti
      Broadcast sans shuffle
      Multi cles via liste
      Cross N fois M
      union par position
      unionByName par nom
    Colonnes et lignes
      withColumn drop rename
      split prend une regex
      explode vs explode outer
    Dedup et agregats
      distinct vs dropDuplicates
      row number derniere version
      count col ignore NULL
      approx count distinct
      summary avec quartiles
    Tuning
      shuffle partitions 200 ou auto
      default parallelism RDD
      memoire au niveau compute
      broadcast 10 Mo statique
      AQE 30 Mo runtime
    Gold
      View calcul a la lecture
      MV precalcul rafraichi
      Streaming table append
      Table ton code
    Qualite
      Expect warn par defaut
      Drop row
      Fail update
      CHECK et NOT NULL
      Quarantaine
```

## Cheat codes
- **« PySpark union ne dédoublonne JAMAIS ».** `union` = `unionAll` = SQL `UNION ALL`. Seul le SQL `UNION` (sans ALL) ou `.distinct()` dédoublonne.
- **« union = position, unionByName = nom ».** Colonnes dans un autre ordre → `unionByName`, colonnes manquantes → `allowMissingColumns=True`.
- **« Liste de noms = une colonne ; expression = deux colonnes ».** `join(b, ["id"])` vs `join(b, a.id == b.id)`.
- **« Semi = filtre, Anti = orphelins ».** Ni l'un ni l'autre n'ajoute de colonnes de droite.
- **« Petite table ? Broadcast ! »** 10 Mo au plan (stats), 30 Mo à l'exécution (AQE Databricks), le hint force au-delà.
- **« explode mange les vides, outer les garde ».**
- **« split = regex »** : échappe `.` et `|`.
- **« [0] en PySpark, element_at 1 »** : indexation base 0 vs base 1.
- **« count(*) compte tout, count(col) saute les NULL ».**
- **« Dernière version ? row_number, pas dropDuplicates. »**
- **« describe = 5, summary = 5 + quartiles ».**
- **« 200 / 10 Mo / auto »** : défauts Spark de `shuffle.partitions` et `autoBroadcastJoinThreshold` ; Databricks serverless = `auto`.
- **« default.parallelism = RDD only ».** Pour un groupBy DataFrame, c'est `shuffle.partitions`.
- **« Mémoire = compute, pas session ».** `executor/driver.memory` se règlent dans la config du cluster (ou en changeant de nœud).
- **« Serverless : 6 confs seulement »** (dont `shuffle.partitions` et `ansi.enabled`), pas de Spark UI → query profile.
- **« V-M-S-T » = View / MV / Streaming / Table**, de la plus légère à la plus manuelle.
- **« Agrégat lourd lu par 100 dashboards » → MV. « Append-only, chaque ligne une fois » → ST.**
- **« MV = warehouse Pro ou Serverless ».**
- **« W-D-F » = Warn, Drop, Fail** : sévérité croissante, warn est le défaut, fail ne produit pas de métriques.
- **« CHECK = tout ou rien »** : une ligne invalide fait échouer toute l'écriture.
- **« MERGE : une source par cible »** : dédoublonne la source avant.
- **« Expectation agit, Monitoring observe ».** Bloquer ou filtrer à l'écriture → expectations / `CHECK` ; détecter une table en retard ou incomplète → **anomaly detection** (data quality monitoring).
- **« SQL ensembliste = DISTINCT par défaut »** (`UNION`, `INTERSECT`, `EXCEPT`/`MINUS`) ; PySpark `union` = ALL.

## Pièges d'examen
- Croire que `df.union()` supprime les doublons comme le SQL `UNION`.
- `union` aligne **par position** : deux DataFrames aux colonnes dans un autre ordre (mêmes types) donnent des données fausses **sans erreur**, avec les noms du premier.
- Croire que SQL `UNION` ne retire que les doublons « entre » les deux requêtes : il retire aussi ceux **internes** à chaque côté.
- Joindre sur une expression puis faire `select("id")` → erreur de **colonne ambiguë**.
- Oublier que les clés NULL ne matchent jamais dans une jointure d'égalité.
- Une dimension avec des clés dupliquées multiplie les lignes du fait après un join.
- Utiliser `explode` quand les lignes à tableau vide doivent rester → `explode_outer`.
- `fillna(0)` sur une colonne string : **ignorée** sans erreur.
- `CAST` qui « devrait » renvoyer NULL mais **échoue** : ANSI est actif par défaut en serverless / DBR 17+ → `try_cast`.
- `SELECT DISTINCT` pour dédoublonner sur une clé : deux versions différentes d'une même ligne restent.
- `dropDuplicates(["k"])` après un `orderBy` ne garantit **pas** la ligne conservée.
- Croire que `describe()` donne les percentiles : c'est `summary()`.
- Modifier `spark.default.parallelism` pour accélérer un join ou un groupBy DataFrame : sans effet.
- `spark.conf.set("spark.executor.memory", ...)` en cours de session : sans effet, la JVM est déjà lancée.
- Régler `autoBroadcastJoinThreshold` en **serverless** : non supporté → hint `broadcast`.
- Baisser `shuffle.partitions` pour corriger un skew : les partitions grossissent, le skew empire.
- Croire que l'AQE corrige le skew d'un `groupBy` : seulement les **jointures**.
- Prendre une **view** pour un agrégat lourd consulté en permanence : elle recalcule tout à chaque lecture.
- Prendre une **streaming table** pour un agrégat qui doit refléter des updates/deletes de la source : ST = append ; une MV recalcule correctement.
- Créer une MV sur un SQL warehouse **Classic** : impossible (Pro ou Serverless).
- Modifier la requête d'une ST et s'attendre à ce que l'historique soit retraité : il faut un `FULL` refresh.
- Croire qu'une expectation sans `ON VIOLATION` supprime les lignes : par défaut, elle les **garde**.
- Chercher les métriques d'une expectation `FAIL UPDATE` : il n'y en a pas.
- Croire qu'une contrainte `CHECK` rejette seulement la ligne fautive : elle rejette **toute** la transaction.
- Croire qu'une `PRIMARY KEY` empêche les doublons : informative uniquement.
- `RENAME COLUMN` sur une table Delta sans column mapping : erreur.
- `DROP TABLE` + `CREATE TABLE` au lieu de `CREATE OR REPLACE` : perte d'historique, fenêtre sans table.

## Lab guidé
**Objectif (60 min, Databricks Free Edition, compute serverless)** : bronze sale → silver propre → jointures → agrégats → tuning re-mesuré → MV Gold avec expectation → contraintes et quarantaine.
Prérequis : un notebook Python attaché au serverless, et le SQL editor sur le warehouse 2X-Small. Le catalogue par défaut de Free Edition s'appelle normalement `workspace` : adapte `CAT` si besoin.

**1. Setup (2 min)**
```python
CAT, SCH = "workspace", "lab03"
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CAT}.{SCH}")
spark.sql(f"USE {CAT}.{SCH}")
```

**2. Générer un bronze « sale » à partir de `samples.tpch.orders` (5 min)**
```python
from pyspark.sql import functions as F, Window as W
src = spark.read.table("samples.tpch.orders").limit(50000)
k = F.col("o_orderkey")
base = src.select(
    F.when(k % 97 == 0, None).otherwise(k.cast("string")).alias("order_id"),      # ~1 % de clés NULL
    F.col("o_custkey").cast("string").alias("customer_id"),
    F.when(k % 41 == 0, F.lit("abc")).otherwise(F.col("o_totalprice").cast("string")).alias("amount"),  # valeurs invalides
    F.date_format("o_orderdate", "dd/MM/yyyy").alias("order_date"),
    F.concat(F.lit("  "), F.lower("o_orderstatus"), F.lit(" ")).alias("status"),
    F.when(k % 3 == 0, F.array().cast("array<string>"))
     .when(k % 5 == 0, F.lit(None).cast("array<string>"))
     .otherwise(F.split(F.lit("web|promo"), "\\|")).alias("tags"),                 # split = regex
    F.current_timestamp().alias("ingest_ts"))
dups = (base.where(F.col("order_id").cast("bigint") % 50 == 0)  # ~2 % ré-ingérées 1 h plus tard, nouveau montant
        .withColumn("amount", F.lit("999.99"))
        .withColumn("ingest_ts", F.col("ingest_ts") + F.expr("INTERVAL 1 HOUR")))
bronze = base.unionByName(dups)
bronze.write.mode("overwrite").saveAsTable("bronze_orders")
print(spark.table("bronze_orders").count())
```
*Observation* : ~51 000 lignes (50 000 + les doublons).

**3. Profiler (5 min)**
```python
b = spark.table("bronze_orders")
b.describe().show()                                  # count, mean, stddev, min, max
b.summary("count", "min", "50%", "max").show()       # quartiles à la demande
b.select([F.count(F.when(F.col(c).isNull(), 1)).alias(c) for c in b.columns]).show()
b.select(F.count("*"), F.count("order_id"), F.count_distinct("order_id"),
         F.approx_count_distinct("order_id")).show()
```
*Observation* : `count(order_id)` < `count(*)` (NULL ignorés) ; `approx_count_distinct` est proche du distinct exact (≤ 5 % d'écart).

**4. Silver en PySpark : nettoyage + dédoublonnage (8 min)**
```python
w = W.partitionBy("order_id").orderBy(F.desc("ingest_ts"))
silver = (b.filter(F.col("order_id").isNotNull())
  .withColumn("order_id", F.col("order_id").cast("bigint"))
  .withColumn("customer_id", F.col("customer_id").cast("bigint"))
  .withColumn("amount", F.expr("try_cast(amount AS DECIMAL(18,2))"))      # 'abc' → NULL au lieu d'une erreur ANSI
  .withColumn("order_date", F.to_date("order_date", "dd/MM/yyyy"))
  .withColumn("status", F.upper(F.trim("status")))
  .fillna({"status": "UNKNOWN"})
  .withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn"))
silver.write.mode("overwrite").saveAsTable("silver_orders")
```
Teste ensuite `spark.sql("SELECT CAST('abc' AS INT)").show()` : *observation* → **erreur** (ANSI actif en serverless).
*Observation* : `silver_orders` a 1 ligne par `order_id` ; pour les commandes dupliquées, `amount = 999.99` (la version la plus récente).

**5. Le même Silver en SQL (5 min)** — dans une cellule `%sql` :
```sql
CREATE OR REPLACE TABLE silver_orders_sql AS
SELECT CAST(order_id AS BIGINT) AS order_id, CAST(customer_id AS BIGINT) AS customer_id,
       try_cast(amount AS DECIMAL(18,2)) AS amount, to_date(order_date, 'dd/MM/yyyy') AS order_date,
       coalesce(upper(trim(status)), 'UNKNOWN') AS status, tags, ingest_ts
FROM bronze_orders
WHERE order_id IS NOT NULL
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY ingest_ts DESC) = 1;
SELECT (SELECT count(*) FROM silver_orders) AS py, (SELECT count(*) FROM silver_orders_sql) AS sql;
DESCRIBE HISTORY silver_orders_sql;  -- relance le CREATE OR REPLACE : une 2e version apparaît (historique conservé)
```

**6. Jointures (8 min)**
```python
cust   = spark.read.table("samples.tpch.customer").select(F.col("c_custkey").alias("customer_id"), "c_nationkey", "c_mktsegment")
nation = spark.read.table("samples.tpch.nation").select(F.col("n_nationkey").alias("c_nationkey"), F.col("n_name").alias("nation"))
s = spark.table("silver_orders")
enriched = (s.join(cust, "customer_id", "left")             # liste de noms → une seule colonne customer_id
              .join(F.broadcast(nation), "c_nationkey", "left"))
enriched.explain("formatted")                                # cherche BroadcastHashJoin
orphans = s.join(cust, "customer_id", "left_anti")           # commandes sans client
print(enriched.count(), s.count(), orphans.count())
bad = s.join(cust, s.customer_id == cust.customer_id)        # expression → 2 colonnes customer_id
# bad.select("customer_id")  → décommente : AMBIGUOUS_REFERENCE
enriched.write.mode("overwrite").saveAsTable("silver_orders_enriched")
```
*Observation* : `enriched.count() == s.count()` (left join sur clé unique, pas de fan-out) ; le plan contient `BroadcastHashJoin` pour `nation`.

**7. Explode et union (5 min)**
```python
t = spark.table("silver_orders").select("order_id", "tags")
print(t.select("order_id", F.explode("tags")).count(),        # lignes vides/NULL disparues
      t.select("order_id", F.explode_outer("tags")).count())  # gardées avec NULL
a = spark.createDataFrame([("Ada", "Lovelace")], "first STRING, last STRING")
c = spark.createDataFrame([("Hopper", "Grace")], "last STRING, first STRING")
a.union(c).show(); a.unionByName(c).show()
```
*Observation* : `explode` < `explode_outer` ; `union` met `Hopper` dans `first` sans erreur, `unionByName` aligne correctement.

**8. Agrégats + tuning re-mesuré (8 min)**
```python
import time
print(spark.conf.get("spark.sql.shuffle.partitions"))          # 'auto' en serverless
try:
    spark.conf.set("spark.sql.autoBroadcastJoinThreshold", -1)
except Exception as e:
    print("Non supporté en serverless :", type(e).__name__)

agg = (spark.table("silver_orders_enriched").groupBy("nation", "c_mktsegment")
       .agg(F.count("*").alias("n"), F.count_distinct("customer_id").alias("clients"),
            F.approx_count_distinct("customer_id").alias("clients_approx"), F.mean("amount").alias("panier")))
for p in ["8", "400", "auto"]:
    spark.conf.set("spark.sql.shuffle.partitions", p)
    t0 = time.time(); agg.write.format("noop").mode("overwrite").save(); print(p, round(time.time() - t0, 1), "s")
```
Si le format `noop` est refusé, remplace l'écriture par `agg.collect()`.
*Observation* : l'appel sur le seuil de broadcast lève une erreur ; les durées varient peu sur 50 000 lignes (l'AQE coalesce les partitions) : ouvre le **query profile** du run `400` et compare le nombre de tâches. Sur un cluster classic, tu verrais la même chose dans la Spark UI (onglet SQL : `AQEShuffleRead coalesced`).

**9. Gold : view vs materialized view avec expectation (8 min)** — dans le **SQL editor** (warehouse) :
```sql
USE workspace.lab03;
CREATE OR REPLACE VIEW gold_revenue_v AS
SELECT order_date, nation, SUM(amount) AS revenue FROM silver_orders_enriched GROUP BY ALL;

CREATE OR REPLACE MATERIALIZED VIEW gold_revenue_mv (
  CONSTRAINT revenue_known EXPECT (revenue IS NOT NULL) ON VIOLATION DROP ROW,
  CONSTRAINT has_nation   EXPECT (nation IS NOT NULL)                          -- warn
) AS SELECT order_date, nation, SUM(amount) AS revenue, COUNT(*) AS n_orders
FROM silver_orders_enriched GROUP BY ALL;

DESCRIBE EXTENDED gold_revenue_mv;
REFRESH MATERIALIZED VIEW gold_revenue_mv;
```
*Observation* : le `CREATE` de la MV bloque jusqu'au premier chargement ; un pipeline serverless apparaît dans **Jobs & Pipelines** (filtre MV/ST) avec les métriques de qualité dans son event log. La view, elle, ne stocke rien (`DESCRIBE EXTENDED` → `Type: VIEW` et son texte).

**10. Contraintes Delta et quarantaine (6 min)**
```sql
ALTER TABLE silver_orders ADD CONSTRAINT status_ok CHECK (status IN ('O', 'F'));  -- échoue : des lignes 'P' existent déjà
ALTER TABLE silver_orders ADD CONSTRAINT amount_pos CHECK (amount IS NULL OR amount > 0);  -- passe
INSERT INTO silver_orders (order_id, amount) VALUES (-1, 10.00), (-2, -5.00); -- toute la transaction échoue
SELECT count(*) FROM silver_orders WHERE order_id < 0;                        -- 0 : -1 non plus n'est pas écrit

CREATE OR REPLACE TABLE silver_orders_flagged AS
SELECT *, NOT (amount IS NOT NULL AND customer_id IS NOT NULL) AS is_quarantined FROM silver_orders;
CREATE OR REPLACE VIEW silver_valid   AS SELECT * FROM silver_orders_flagged WHERE NOT is_quarantined;
CREATE OR REPLACE VIEW silver_invalid AS SELECT * FROM silver_orders_flagged WHERE is_quarantined;
```
*Observation* : le premier `ALTER` échoue (lignes existantes vérifiées) ; `INSERT` → erreur de violation de `CHECK`, **aucune** ligne écrite ; les lignes `amount = NULL` (ex-`'abc'`) partent en quarantaine.

**Bonus (si le temps le permet)** : crée un pipeline Lakeflow (Free Edition : 1 pipeline actif par type) avec un fichier SQL contenant `CREATE OR REFRESH MATERIALIZED VIEW ... (CONSTRAINT ... EXPECT ... ON VIOLATION FAIL UPDATE)` et une règle volontairement fausse : l'update échoue, sans métrique pour cette règle. Nettoyage final : `DROP SCHEMA workspace.lab03 CASCADE`.

## Questions d'entraînement

**Q1.** *(Objectif : combiner des DataFrames)*
```python
a = spark.createDataFrame([("Ada", "Lovelace")], "first STRING, last STRING")
b = spark.createDataFrame([("Hopper", "Grace")], "last STRING, first STRING")
a.union(b).show()
```
What is the output?
- A. An `AnalysisException` because the column order differs
- B. Two rows: `Ada | Lovelace` and `Grace | Hopper`
- C. Two rows: `Ada | Lovelace` and `Hopper | Grace`, under columns `first`, `last`
- D. One row, because duplicates are removed

<details><summary>Réponse</summary>

**C.** `union` résout les colonnes **par position** et garde les noms du premier DataFrame : `Hopper` atterrit dans `first`, sans erreur puisque les types sont identiques.
- A : pas d'erreur, les deux colonnes sont des STRING compatibles.
- B : c'est le résultat de `unionByName`.
- D : `union` ne dédoublonne jamais (et les lignes ne sont de toute façon pas identiques).
</details>

**Q2.** *(Objectif : union / union all)* Table `t1(v)` contains `1, 1, 2`; table `t2(v)` contains `2, 3`. How many rows does `SELECT v FROM t1 UNION SELECT v FROM t2` return?
- A. 3
- B. 4
- C. 5
- D. 2

<details><summary>Réponse</summary>

**A.** `UNION` (= `UNION DISTINCT`) supprime **tous** les doublons du résultat, y compris le `1` dupliqué à l'intérieur de `t1` → `{1, 2, 3}`.
- B : ce serait le cas si seuls les doublons entre les deux tables (le `2`) étaient retirés, ce qui n'est pas la sémantique SQL.
- C : c'est le résultat de `UNION ALL`.
- D : aucune règle ne retire le `3`.
</details>

**Q3.** *(Objectif : nettoyage bronze → silver)* A DataFrame has many string and numeric columns. You must replace NULLs in `country` (string) with `'UNKNOWN'` and in `qty` (int) with `0`, leaving all other columns untouched. Which code does this?
- A. `df.na.fill({"country": "UNKNOWN", "qty": 0})`
- B. `df.na.fill("UNKNOWN").na.fill(0)`
- C. `df.na.drop(subset=["country", "qty"])`
- D. `df.fillna(0, subset=["country", "qty"])`

<details><summary>Réponse</summary>

**A.** Un dict applique une valeur par colonne et n'affecte que les colonnes citées.
- B : remplit **toutes** les colonnes string puis **toutes** les numériques → touche les autres colonnes.
- C : supprime les lignes au lieu de remplacer les valeurs.
- D : `0` ne s'applique qu'aux colonnes numériques du subset ; `country` (string) est **ignorée silencieusement**.
</details>

**Q4.** *(Objectif : manipuler colonnes et lignes)* `df` has 3 rows: `id=1, items=["a","b"]`, `id=2, items=[]`, `id=3, items=NULL`. How many rows does `df.select("id", F.explode("items")).count()` return?
- A. 2
- B. 3
- C. 4
- D. It fails because of the NULL array

<details><summary>Réponse</summary>

**A.** `explode` produit une ligne par élément et **supprime** les lignes dont le tableau est vide ou NULL : seules les 2 lignes de `id=1` restent.
- B : il faudrait garder une ligne par id, ce que ne fait aucun explode.
- C : c'est le résultat de `explode_outer` (2 + 1 + 1).
- D : un tableau NULL ne provoque pas d'erreur.
</details>

**Q5.** *(Objectif : agrégations)* Column `email` contains `'a', NULL, 'a', 'b', NULL`. What does `SELECT count(*), count(email), count(DISTINCT email) FROM t` return?
- A. `5, 5, 3`
- B. `5, 3, 2`
- C. `5, 3, 3`
- D. `3, 3, 2`

<details><summary>Réponse</summary>

**B.** `count(*)` compte les 5 lignes ; `count(email)` ignore les 2 NULL → 3 ; `count(DISTINCT email)` compte les valeurs non-NULL distinctes `a`, `b` → 2.
- A : `count(col)` n'inclut pas les NULL.
- C : NULL n'est pas compté comme une valeur distincte.
- D : `count(*)` inclut les lignes contenant des NULL.
</details>

**Q6.** *(Objectif : dédoublonnage)* A silver table must keep only the most recent record per `customer_id` (by `updated_at`), with all columns. Which approach is correct and deterministic?
- A. `df.orderBy(F.desc("updated_at")).dropDuplicates(["customer_id"])`
- B. `df.withColumn("rn", F.row_number().over(Window.partitionBy("customer_id").orderBy(F.desc("updated_at")))).filter("rn = 1").drop("rn")`
- C. `df.distinct()`
- D. `df.groupBy("customer_id").agg(F.max("updated_at"))`

<details><summary>Réponse</summary>

**B.** `row_number` sur une fenêtre partitionnée par la clé et triée par date décroissante garantit de garder la version la plus récente, avec toutes ses colonnes.
- A : `dropDuplicates` ne garantit pas quelle ligne est conservée ; le tri préalable n'est pas une garantie.
- C : ne retire que les lignes **entièrement** identiques.
- D : renvoie seulement la clé et la date max, les autres colonnes sont perdues.
</details>

**Q7.** *(Objectif : tuning)* On a classic cluster with AQE disabled, a `groupBy` stage runs 200 tasks that each read about 1 MB of shuffle data, and scheduling overhead dominates. What should you change first, then re-measure?
- A. Increase `spark.default.parallelism`
- B. Lower `spark.sql.shuffle.partitions` (or re-enable AQE partition coalescing)
- C. Increase `spark.driver.memory`
- D. Increase `spark.sql.autoBroadcastJoinThreshold`

<details><summary>Réponse</summary>

**B.** Le nombre de tâches post-shuffle d'une agrégation DataFrame vient de `spark.sql.shuffle.partitions` (200 par défaut) ; moins de partitions (ou la coalescence de l'AQE) = moins de petites tâches.
- A : `default.parallelism` concerne les RDD, pas les shuffles DataFrame/SQL.
- C : le driver n'est pas le goulot ; la mémoire ne change pas le nombre de tâches.
- D : il n'y a pas de jointure ; le seuil de broadcast est sans objet.
</details>

**Q8.** *(Objectif : jointures / tuning)* A notebook on **serverless** compute joins a 3 TB fact table with a 60 MB dimension table. The plan shows a `SortMergeJoin`. How do you get a broadcast join?
- A. `spark.conf.set("spark.sql.autoBroadcastJoinThreshold", "100MB")`
- B. `fact.join(F.broadcast(dim), "key")` or the SQL hint `/*+ BROADCAST(dim) */`
- C. `spark.conf.set("spark.sql.shuffle.partitions", 1)`
- D. `fact.crossJoin(dim).filter("fact.key = dim.key")`

<details><summary>Réponse</summary>

**B.** Le hint (ou `F.broadcast`) demande le broadcast même au-delà des seuils automatiques (10 Mo statique, 30 Mo AQE) et ne nécessite aucune conf.
- A : `autoBroadcastJoinThreshold` ne fait pas partie des confs modifiables en serverless (et serait de toute façon moins direct).
- C : une seule partition de shuffle détruirait le parallélisme sans éviter le shuffle.
- D : un produit cartésien filtré est bien plus coûteux et ne garantit pas de broadcast.
</details>

**Q9.** *(Objectif : objets Gold)* The BI team needs a daily revenue aggregate over a large silver table that receives inserts and updates. Dozens of dashboards read it; it must be precomputed, refreshed every hour, incrementally when possible, and created from Databricks SQL. What should you build?
- A. A standard view
- B. A materialized view with `SCHEDULE EVERY 1 HOUR`
- C. A streaming table reading the silver table with `STREAM`
- D. A temporary view

<details><summary>Réponse</summary>

**B.** La MV stocke le résultat précalculé, se rafraîchit selon un `SCHEDULE` et incrémentalement quand c'est possible ; elle se crée depuis un SQL warehouse Pro/Serverless.
- A : une view recalcule l'agrégat à **chaque** lecture, coûteux pour des dizaines de dashboards.
- C : une ST traite chaque ligne source une seule fois en **append** ; les updates de la source ne sont pas pris en compte (et la lecture en streaming d'une source modifiée échoue par défaut).
- D : une temporary view n'est pas enregistrée dans UC et ne vit que dans la session.
</details>

**Q10.** *(Objectif : écrire une table silver / MERGE)* Target `silver.orders` contains `order_id = 42`. The source batch contains two rows with `order_id = 42` (two successive updates). You run:
```sql
MERGE INTO silver.orders t USING updates s ON t.order_id = s.order_id
WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *;
```
What happens?
- A. The last source row wins
- B. The MERGE fails because multiple source rows match the same target row
- C. Both rows are inserted as new rows
- D. One of the two rows is applied at random

<details><summary>Réponse</summary>

**B.** Une ligne cible ne peut être matchée que par **une seule** ligne source ; sinon la mise à jour est ambiguë et le MERGE échoue. Correctif : dédoublonner `updates` avec `row_number()` sur `order_id` avant le MERGE.
- A : il n'existe aucune notion d'ordre « dernière ligne » dans la source.
- C : les lignes matchent la cible, elles passent par `WHEN MATCHED`, pas par l'insertion (elles seraient insérées en double seulement si 42 était **absent** de la cible).
- D : Delta refuse l'ambiguïté au lieu de choisir au hasard.
</details>

**Q11.** *(Objectif : qualité des données)* A pipeline defines:
```sql
CREATE OR REFRESH STREAMING TABLE silver_tx (
  CONSTRAINT valid_id     EXPECT (tx_id IS NOT NULL) ON VIOLATION DROP ROW,
  CONSTRAINT valid_amount EXPECT (amount > 0),
  CONSTRAINT valid_ts     EXPECT (ts IS NOT NULL)    ON VIOLATION FAIL UPDATE
) AS SELECT * FROM STREAM(bronze_tx);
```
A batch contains one record with `amount = -5` (other fields valid). What happens?
- A. The record is dropped and counted
- B. The update fails and is rolled back
- C. The record is written to `silver_tx` and the violation is recorded in the data quality metrics
- D. The record is sent to a quarantine table automatically

<details><summary>Réponse</summary>

**C.** `valid_amount` n'a pas de clause `ON VIOLATION` → action **warn** par défaut : la ligne est écrite, la violation est comptée (UI *View data quality*, event log).
- A : ce serait le comportement de `DROP ROW`, qui ne s'applique qu'à `valid_id`.
- B : `FAIL UPDATE` ne concerne que `valid_ts`, qui est respectée.
- D : la quarantaine n'est jamais automatique ; c'est un pattern à coder (`is_quarantined`).
</details>

**Q12.** *(Objectif : qualité des données)* Delta table `silver.payments` already contains one row with `amount = -1`. You run `ALTER TABLE silver.payments ADD CONSTRAINT amount_pos CHECK (amount >= 0)`. What happens?
- A. The constraint is added and applies only to future writes
- B. The command fails because existing rows violate the constraint
- C. The constraint is added and the violating row is deleted
- D. The constraint is added as informational (not enforced)

<details><summary>Réponse</summary>

**B.** `ADD CONSTRAINT` vérifie d'abord que **toutes les lignes existantes** respectent la règle ; sinon la commande échoue. Il faut corriger les données avant.
- A : Delta ne laisse pas une table en état de violation de ses propres contraintes.
- C : une contrainte ne supprime jamais de données.
- D : seules `PRIMARY KEY` / `FOREIGN KEY` sont informatives ; `CHECK` est appliquée (toute écriture en violation fait échouer la transaction).
</details>

## Auto-test
1. `df1.union(df2)` : que se passe-t-il pour les lignes identiques présentes dans les deux DataFrames ?
<details><summary>Réponse</summary>

Elles sont gardées en double. `union` et `unionAll` sont équivalents en PySpark (sémantique `UNION ALL`, alignement par position) ; ajoute `.distinct()` pour dédoublonner.
</details>

2. Une table de 5 Mo de pays est jointe à 2 To de transactions. Comment éviter le shuffle de la grosse table ?
<details><summary>Réponse</summary>

Avec un broadcast join : `F.broadcast(pays)` ou `/*+ BROADCAST(pays) */`. À 5 Mo, sous le seuil statique de 10 Mo (si les statistiques sont connues) et sous le seuil AQE de 30 Mo sur Databricks, Spark le fait normalement tout seul ; le hint le garantit quand c'est possible.
</details>

3. Un agrégat quotidien est lu par de nombreux dashboards, et sa source reçoit de nouvelles lignes chaque heure. Quel objet Gold ?
<details><summary>Réponse</summary>

Une **materialized view** (avec `SCHEDULE EVERY 1 HOUR` ou `TRIGGER ON UPDATE`) : résultat précalculé, rafraîchi incrémentalement quand c'est possible. Création sur un SQL warehouse Pro/Serverless ou dans un pipeline.
</details>

4. On veut écarter les lignes dont `email` est NULL sans arrêter le pipeline. Quelle syntaxe ?
<details><summary>Réponse</summary>

`CONSTRAINT valid_email EXPECT (email IS NOT NULL) ON VIOLATION DROP ROW`, ou `@dp.expect_or_drop("valid_email", "email IS NOT NULL")` en Python. Pour les garder à part plutôt que les perdre : pattern quarantaine.
</details>

5. Comment garder la ligne la plus récente par `customer_id` ?
<details><summary>Réponse</summary>

`row_number()` sur `Window.partitionBy("customer_id").orderBy(F.desc("updated_at"))`, puis filtrer `rn == 1` (en SQL : `QUALIFY row_number() OVER (...) = 1`). `dropDuplicates` ne garantit pas laquelle des lignes est conservée.
</details>

## Sources
- https://www.databricks.com/learn/certification/data-engineer-associate — guide officiel (objectifs de la section 3)
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-setops — UNION / INTERSECT / EXCEPT (MINUS), DISTINCT par défaut, pas de BY NAME
- https://docs.databricks.com/aws/en/data-quality-monitoring — data quality monitoring : anomaly detection (schema/catalog), data profiling (ex-Lakehouse Monitoring)
- https://spark.apache.org/docs/latest/sql-performance-tuning.html — `shuffle.partitions` 200, `autoBroadcastJoinThreshold` 10 Mo, AQE, hints
- https://spark.apache.org/docs/latest/configuration.html — `spark.default.parallelism`, `spark.driver.memory`, `spark.executor.memory`
- https://docs.databricks.com/aws/en/optimizations/aqe — AQE Databricks, seuil 30 Mo, `shuffle.partitions=auto`, skew sur jointures seulement
- https://docs.databricks.com/aws/en/spark/conf — confs Spark modifiables en serverless
- https://docs.databricks.com/aws/en/compute/serverless/limitations — pas de Spark UI ni d'API RDD en serverless
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-ansi-compliance — ANSI par défaut en DBR 17.0+, `try_cast`
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.join.html — types de jointure, colonnes de jointure
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.union.html — union par position, sans dédoublonnage
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.unionByName.html — `allowMissingColumns`
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.fillna.html — types ignorés, dict
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.dropDuplicates.html — subset, streaming
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.summary.html — statistiques de `summary`
- https://docs.databricks.com/aws/en/delta/merge — MERGE, correspondances multiples, `NOT MATCHED BY SOURCE`
- https://docs.databricks.com/aws/en/delta/drop-table — `CREATE OR REPLACE` vs `DROP` + `CREATE`
- https://docs.databricks.com/aws/en/delta/selective-overwrite — `REPLACE WHERE`, `replaceWhere`
- https://docs.databricks.com/aws/en/delta/column-mapping — rename/drop de colonnes
- https://docs.databricks.com/aws/en/tables/constraints — `CHECK`, `NOT NULL`, PK/FK informatives
- https://docs.databricks.com/aws/en/views/ — vues standard, MV, metric views, vues temporaires
- https://docs.databricks.com/aws/en/ldp/dbsql/materialized — MV en Databricks SQL, refresh, limites
- https://docs.databricks.com/aws/en/ldp/dbsql/streaming — ST en Databricks SQL, `FULL` refresh
- https://docs.databricks.com/aws/en/sql/mv-st/compute — prérequis compute et privilèges MV/ST
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-materialized-view — syntaxe MV, `SCHEDULE`, expectations
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-refresh-full — `REFRESH ... FULL | SYNC | ASYNC`
- https://docs.databricks.com/aws/en/ldp/developer/python-ref — `from pyspark import pipelines as dp`, décorateurs
- https://docs.databricks.com/aws/en/ldp/expectations — actions warn/drop/fail, métriques
- https://docs.databricks.com/aws/en/ldp/expectation-patterns — quarantaine, validation PK et nombre de lignes
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations — limites Free Edition
- https://docs.databricks.com/aws/en/discover/databricks-datasets — catalogue `samples`
