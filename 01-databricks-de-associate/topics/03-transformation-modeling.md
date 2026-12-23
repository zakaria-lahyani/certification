# 3. Data Transformation and Modeling — 22 %
> Databricks DE Associate · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-03)

## Le principe
- **En une phrase :** silver = typer, nettoyer et dédoublonner par clé (`row_number`) ; gold = choisir quand le calcul a lieu (view, MV, ST ou table) ; toujours vérifier la sémantique par défaut de l'opération.
- **L'image à retenir :** une cuisine de restaurant. On lave et on calibre les légumes (silver), on assemble les plats (jointures, agrégats), puis on sert à la minute (view), préparé d'avance (MV) ou au tapis roulant (ST).
- **La question à se poser à l'examen :** « Quelle est la sémantique **par défaut** de cette opération (position ou nom, ALL ou DISTINCT, base 0 ou 1, NULL ignoré ou non) et **quand** le calcul a-t-il lieu ? »

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Garder la version la plus récente par clé | `row_number()` + `rn = 1` / `QUALIFY` (dropDuplicates ne choisit pas) |
| Empiler des DataFrames aux colonnes dans un autre ordre ou manquantes | `unionByName(allowMissingColumns=True)` (union aligne par position) |
| Lignes de A sans correspondance dans B | `left_anti` (orphelins, colonnes de A seulement) |
| Petite dimension jointe à une énorme table de faits | `F.broadcast(dim)` / `/*+ BROADCAST */` (pas de shuffle du gros côté) |
| Découper une chaîne sur un point ou une barre verticale | `split(col, "\\.")`, idem pour la barre : le séparateur est une **regex**, à échapper avec `\\` |
| Exploser un tableau sans perdre les lignes au tableau vide ou NULL | `explode_outer` (`explode` les supprime) |
| Convertir une colonne sale sans faire planter la requête | `try_cast` (ANSI actif → `cast` échoue) |
| Appliquer inserts, updates et deletes d'un lot | `MERGE INTO` avec une source dédoublonnée |
| Des centaines de tâches minuscules après un `groupBy` | ↓ `spark.sql.shuffle.partitions` ou `auto` / AQE |
| Résultat utile seulement dans ce notebook ou cette étape de pipeline | **Temp view** (rien n'est enregistré dans UC) |
| Renommer ou filtrer pour la BI, toujours à jour, requête légère | **View** (calcul à chaque lecture) |
| Agrégat coûteux lu par des dizaines de dashboards, source avec updates | **Materialized view** (précalculée, rafraîchie) |
| Ingestion incrémentale append-only, chaque ligne une fois | **Streaming table** |
| Upserts maison, identity, contrôle total | **Table Delta** écrite par un job |
| Écarter les lignes invalides sans arrêter le pipeline | Expectation `ON VIOLATION DROP ROW` |
| Interdire une valeur dans une table Delta hors pipeline | Contrainte `CHECK` (toute la transaction échoue) |

## Fiches détaillées par sujet
- [Bronze vers Silver : nulls, types, écriture](03-transformation-modeling/01-bronze-vers-silver.md) — `dropna`/`fillna`/`coalesce`, `cast` vs `try_cast` (ANSI), formats de date, CTAS, `INSERT`, `MERGE`, modes de `saveAsTable`
- [Combiner : jointures et unions](03-transformation-modeling/02-combiner-jointures-unions.md) — 7 types de jointure en SQL et PySpark, broadcast et hints, colonnes dupliquées, `union` vs `unionByName`, `UNION`/`INTERSECT`/`EXCEPT`
- [Colonnes et lignes](03-transformation-modeling/03-colonnes-et-lignes.md) — `withColumn(s)`, `select`, `drop`, renommage, `split` regex, `explode` et variantes, filtres, `when`, fonctions d'ordre supérieur
- [Dédoublonnage et agrégats](03-transformation-modeling/04-dedup-et-agregats.md) — `distinct` vs `dropDuplicates`, `row_number`/`rank`/`dense_rank`, `groupBy`/`agg`, comptages et NULL, `approx_count_distinct`, `describe` vs `summary`, `pivot`
- [Paramètres de tuning Spark](03-transformation-modeling/05-tuning-spark.md) — `shuffle.partitions`, `default.parallelism`, `repartition` vs `coalesce`, mémoire au niveau compute, seuils de broadcast, AQE, limites serverless, méthode de re-mesure
- [Couche Gold](03-transformation-modeling/06-couche-gold.md) — view, temp view, materialized view, streaming table, table : arbre de décision, refresh, droits, limites, datasets des pipelines déclaratifs
- [Qualité des données](03-transformation-modeling/07-qualite-des-donnees.md) — expectations warn/drop/fail, `expect_all`, `CHECK`/`NOT NULL`, quarantaine, MV de validation, anomaly detection et data profiling

## Ce qu'il faut maîtriser

> Section la plus lourde (~10 questions sur 45). Beaucoup de questions « quel code produit X ? » : connais l'équivalent **PySpark ↔ SQL** de chaque opération. Les syntaxes complètes et les exemples chiffrés sont dans les fiches détaillées.

### 1. Bronze → Silver : nettoyer, typer, écrire
- Pattern : lire → filtrer les clés NULL → `cast` → `trim`/`upper` → remplir les NULL → garder la dernière version → écrire. Code complet PySpark et SQL : [fiche 01](03-transformation-modeling/01-bronze-vers-silver.md).
- NULL : `dropna` supprime des lignes (`how="any"` par défaut), `fillna` remplace, `coalesce` prend le premier non-NULL. `fillna(0)` ne touche que les colonnes numériques ; avec un dict, `subset` est ignoré.
- **ANSI** actif par défaut (serverless, SQL warehouses, DBR 17.0+) : `CAST('abc' AS INT)` lève une erreur ; `try_cast` renvoie NULL.
- Écrire : `CREATE OR REPLACE TABLE ... AS` (atomique, historique conservé) plutôt que `DROP` + `CREATE` ; `INSERT INTO` ajoute, `INSERT OVERWRITE` remplace, `REPLACE WHERE` remplace une plage.
- `MERGE INTO` : une seule ligne source par ligne cible, sinon échec → dédoublonner la source avant. Les doublons internes à la source sans correspondance sont insérés en double. `WHEN NOT MATCHED BY SOURCE` (DBR 12.2+) traite les cibles absentes.

### 2. Combiner des DataFrames
- `join` : `inner` par défaut ; `left_semi` = filtre « a un match », `left_anti` = orphelins (aucune colonne de droite).
- `on=["id"]` → une seule colonne `id` ; `on=a.id == b.id` → deux colonnes `id` (`AMBIGUOUS_REFERENCE` sur `select("id")`).
- Les clés NULL ne matchent jamais (`<=>` / `eqNullSafe` pour les apparier) ; une clé non unique à droite multiplie les lignes (fan-out).
- Broadcast : `F.broadcast(dim)` ou `/*+ BROADCAST(d) */` ; jamais le côté préservé d'un outer join, jamais en full outer.
- `union` = `unionAll` = `UNION ALL`, **par position**, noms du premier ; `unionByName` **par nom**. SQL `UNION` / `INTERSECT` / `EXCEPT` (`MINUS`) = **DISTINCT** par défaut, pas de `UNION BY NAME`.
- Détail : [fiche 02](03-transformation-modeling/02-combiner-jointures-unions.md).

### 3. Colonnes, lignes, structure
- `withColumn` ajoute ou remplace (constante → `F.lit`) ; `drop` = `SELECT * EXCEPT (...)` ; `withColumnRenamed` = `AS`.
- `split` prend une **regex** (`"\\."`, `"\\|"`) ; `[0]` / `getItem(0)` en base 0, `element_at(arr, 1)` en base 1.
- `explode` supprime les tableaux vides ou NULL, `explode_outer` les garde ; SQL : générateur dans le `FROM` ou `LATERAL VIEW [OUTER]`.
- PySpark : `&`, `|`, `~` avec des parenthèses autour de chaque condition. Delta : `RENAME COLUMN` / `DROP COLUMN` exigent le column mapping.
- Détail : [fiche 03](03-transformation-modeling/03-colonnes-et-lignes.md).

### 4. Dédoublonnage et agrégations
- `distinct()` = `SELECT DISTINCT *` (lignes entièrement identiques). Dernière version par clé : `row_number()` + `rn = 1` (SQL `QUALIFY`) ; `dropDuplicates(["k"])` ne garantit pas la ligne gardée.
- `count(*)` compte tout, `count(col)` et `avg(col)` ignorent les NULL, `count(DISTINCT c)` ne compte pas NULL. `approx_count_distinct` : HyperLogLog++, `rsd` 5 %.
- `describe()` : count, mean, stddev, min, max ; `summary()` ajoute 25 %, 50 %, 75 % ; résultats renvoyés en **STRING** (caster avant de calculer). `groupBy("k").count()` = transformation, `df.count()` = action.
- Streaming : `dropDuplicates` sans `withWatermark` garde un état illimité.
- Détail : [fiche 04](03-transformation-modeling/04-dedup-et-agregats.md).

### 5. Paramètres de tuning de base

| Paramètre | Ce qu'il règle | Défaut, où le régler |
|---|---|---|
| `spark.sql.shuffle.partitions` | Partitions après un shuffle DataFrame/SQL | 200 (Spark), `auto` en serverless ; session |
| `spark.default.parallelism` | Partitions des **RDD** seulement | Total des cœurs ; config du cluster classic |
| `spark.executor.memory` / `spark.driver.memory` | Heap JVM executor / driver | Dérivée du type de nœud ; compute classic uniquement |
| `spark.sql.autoBroadcastJoinThreshold` | Broadcast décidé au plan | 10 Mo, `-1` désactive ; non modifiable en serverless |
| `spark.databricks.adaptive.autoBroadcastJoinThreshold` | Broadcast décidé à l'exécution (AQE) | 30 Mo |

- **AQE** (actif par défaut, pas en streaming) : coalesce les petites partitions (~64 Mo), convertit SMJ → BHJ, découpe le skew des **jointures** seulement (`groupBy` skewé → salting).
- Re-mesurer : référence (Spark UI sur classic, **query profile** en serverless) → `explain("formatted")` → changer **un** paramètre → relancer la même action (`format("noop")`) → comparer durée, tâches, spill.
- Détail et symptômes : [fiche 05](03-transformation-modeling/05-tuning-spark.md).

### 6. Objets Gold dans Unity Catalog
- **Choisir quand le calcul a lieu** : à chaque lecture (view), au refresh (MV), à l'arrivée de chaque nouvelle ligne (ST), ou quand ton job écrit (table Delta).
- **View** : texte seul, calcul à chaque lecture. **Temp view** : hors UC, portée session (une requête en DBSQL) ; global temp views non supportées en serverless.
- **MV** : résultat stocké, refresh manuel, `SCHEDULE` ou `TRIGGER ON UPDATE`, incrémental si possible ; créée sur SQL warehouse **Pro/Serverless**, pipeline, ou notebook serverless DBR 18.1+ ; privilège `CREATE MATERIALIZED VIEW`.
- **ST** : append, chaque ligne une fois ; créable depuis **tout** warehouse UC (même Classic) ; privilège `CREATE TABLE`. Changer sa requête ne retraite pas l'existant → `REFRESH STREAMING TABLE t FULL`.
- Refresh : MV → propriétaire ou `SELECT` + `REFRESH` ; ST → propriétaire ou `SELECT` + `MANAGE` (il n'existe pas de privilège `REFRESH` sur une ST) ; il tourne avec les droits du propriétaire.
- MV : pas de time travel, pas d'`OPTIMIZE` / `VACUUM` manuels, pas d'identity. ST : time travel possible.
- Pipeline : `@dp.table` (DataFrame streaming → ST), `@dp.materialized_view`, `@dp.temporary_view` ; CDC / SCD via **AUTO CDC** (ex-`APPLY CHANGES INTO`).
- Détail et arbre de décision : [fiche 06](03-transformation-modeling/06-couche-gold.md).

### 7. Qualité des données

| Action | SQL | Python | Ligne invalide | Métriques |
|---|---|---|---|---|
| **warn** (défaut) | `CONSTRAINT c EXPECT (cond)` | `@dp.expect` | Écrite | Oui |
| **drop** | `... ON VIOLATION DROP ROW` | `@dp.expect_or_drop` | Supprimée | Oui |
| **fail** | `... ON VIOLATION FAIL UPDATE` | `@dp.expect_or_fail` | Update en échec, rollback | **Non** |

- Groupes de règles (`expect_all*` + dict) : **Python uniquement**. Expression ligne à ligne, sans agrégat ni sous-requête → unicité via une **MV de validation**.
- Contraintes Delta : `CHECK` / `NOT NULL` font échouer **toute** la transaction ; `ADD CONSTRAINT` vérifie d'abord les lignes existantes ; PK/FK informatives.
- Quarantaine : colonne `is_quarantined`, puis vues `valid` / `invalid` ; jamais automatique.
- Data quality monitoring : **anomaly detection** (par schéma : fraîcheur, complétude) et **data profiling** (par table : profils, dérive) ; observe sans bloquer.
- Détail : [fiche 07](03-transformation-modeling/07-qualite-des-donnees.md).

## Mind map
```mermaid
mindmap
  root((Transformation))
    Bronze vers Silver
      Nulls dropna fillna coalesce
      Types cast ou try_cast
      Ecriture CTAS MERGE
    Combiner
      Inner left semi anti
      Broadcast sans shuffle
      Liste de noms une cle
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
      broadcast 10 Mo au plan
      AQE 30 Mo a l execution
    Gold
      View calcul a la lecture
      Temp view hors UC
      MV precalcul rafraichi
      Streaming table append
      Table ton code
    Qualite
      Expect warn par defaut
      Drop row
      Fail update
      CHECK tout ou rien
      Quarantaine
```

## Cheat codes
- **« PySpark empile à l'aveugle, SQL fait le tri. »**
  `union` aligne par position et garde les doublons (`UNION ALL`) ; le SQL `UNION`, `INTERSECT`, `EXCEPT` dédoublonne par défaut. `unionByName` lit les étiquettes.
- **« Semi = le videur, Anti = la liste des absents. »**
  Le semi laisse passer les lignes de gauche qui ont un match, l'anti garde celles qui n'en ont pas ; aucun des deux n'ajoute de colonne de droite.
- **« explode mange les vides, explode_outer les garde. »**
  Les tableaux vides ou NULL disparaissent avec `explode`, restent (valeur NULL) avec `explode_outer`.
- **« count(\*) compte les chaises, count(col) compte les gens assis. »**
  `count(*)` compte toutes les lignes ; `count(col)`, `avg(col)` et `count(DISTINCT col)` ignorent les NULL.
- **« row_number tranche, rank partage. »**
  Pour garder une seule ligne par clé, `row_number` ; `rank` et `dense_rank` donnent le même rang aux ex aequo (plusieurs lignes à 1).
- **« La mémoire s'achète avec la machine, les partitions se règlent en route. »**
  `executor/driver.memory` = config du compute (ou nœud plus gros) ; `shuffle.partitions` = session ; `default.parallelism` ne sert qu'aux RDD.
- **« Recette, plat au frigo, tapis roulant, cuisine maison. »**
  View = la recette refaite à chaque commande ; MV = le plat préparé et réchauffé au refresh ; ST = le tapis roulant append-only ; Table = tu cuisines toi-même (`MERGE`).
- **« Warn, Drop, Fail : feu orange, videur, frein à main. »**
  Sévérité croissante des expectations : warn écrit et compte (défaut), drop retire la ligne, fail arrête l'update sans métriques. `CHECK` Delta = frein à main sur toute la transaction.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 22 %, ~10 questions sur 45 | Poids de la section 3 | Section la plus lourde |
| 200 | `spark.sql.shuffle.partitions` par défaut en Spark / classic | Le « 200 » de tous les plans `Exchange hashpartitioning(k, 200)` |
| `auto` | `shuffle.partitions` par défaut en serverless | Serverless décide seul |
| 10 Mo | `autoBroadcastJoinThreshold`, décidé au plan ; `-1` désactive | 10 au plan, 30 à l'exécution |
| 30 Mo | Seuil de broadcast de l'AQE Databricks | |
| 64 Mo | Taille cible des partitions coalescées par l'AQE | |
| 5 × médiane et 256 Mo | Seuil d'une partition skewée pour l'AQE | Les deux conditions à la fois |
| 128 Mo | `spark.sql.files.maxPartitionBytes` (partitions de lecture) | |
| 6 | Confs Spark modifiables en serverless (dont `shuffle.partitions`, `ansi.enabled`) | |
| 300 s | `spark.sql.broadcastTimeout` | |
| 1g | `executor.memory` / `driver.memory` en Spark brut | Databricks dérive du nœud |
| 5 % | Erreur relative par défaut d'`approx_count_distinct` (`rsd=0.05`) | |
| 5 et 8 | Statistiques de `describe()` (5) et de `summary()` (8, avec 25/50/75 %) | summary = describe + quartiles |
| Base 0 / base 1 | `[0]`, `getItem`, `posexplode` / `element_at`, `substring`, `slice`, `split_part` | |
| DBR 17.0+ | ANSI actif par défaut (aussi serverless et SQL warehouses) | |
| DBR 12.2+ | `WHEN NOT MATCHED BY SOURCE` dans `MERGE` | |
| DBR 18.1+ | Créer une MV ou ST depuis un notebook serverless | |
| 1 min, 10 sources | Minimum de `TRIGGER ON UPDATE AT MOST EVERY` ; sources amont max | |
| 1–72 h, 1–31 j, 1–8 sem. | Plages de `SCHEDULE EVERY` | |
| 50 | Schémas activables d'un coup pour l'anomaly detection | |
| 24 h | Fenêtre de la complétude (anomaly detection) | |

## Pièges d'examen
- Croire que `df.union()` supprime les doublons comme le SQL `UNION`.
- `union` aligne **par position** : deux DataFrames aux colonnes dans un autre ordre (mêmes types) donnent des données fausses **sans erreur**, avec les noms du premier.
- Croire que SQL `UNION` ne retire que les doublons « entre » les deux requêtes : il retire aussi ceux **internes** à chaque côté.
- Joindre sur une expression puis faire `select("id")` → erreur de **colonne ambiguë**.
- Oublier que les clés NULL ne matchent jamais dans une jointure d'égalité.
- Une dimension avec des clés dupliquées multiplie les lignes du fait après un join.
- Utiliser `explode` quand les lignes à tableau vide doivent rester → `explode_outer`.
- `split(c, ".")` ou `split(c, "|")` sans échappement : `split` prend une regex, le résultat est absurde sans erreur.
- Confondre `[0]` / `getItem(0)` (base 0) et `element_at(arr, 1)` (base 1).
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
- Croire qu'une streaming table exige aussi un warehouse Pro : tout warehouse UC convient, même Classic.
- Modifier la requête d'une ST et s'attendre à ce que l'historique soit retraité : il faut un `FULL` refresh.
- Croire qu'une expectation sans `ON VIOLATION` supprime les lignes : par défaut, elle les **garde**.
- Chercher les métriques d'une expectation `FAIL UPDATE` : il n'y en a pas.
- Croire qu'une contrainte `CHECK` rejette seulement la ligne fautive : elle rejette **toute** la transaction.
- Croire qu'une `PRIMARY KEY` empêche les doublons : informative uniquement.
- Croire que l'anomaly detection ou le data profiling bloquent une écriture : ils observent et alertent ; bloquer ou filtrer = expectations ou `CHECK`.
- `MERGE` avec une source contenant deux lignes pour la même clé cible : le MERGE échoue → dédoublonner la source avant.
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
