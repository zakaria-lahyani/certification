# Combiner : jointures et unions — Databricks DE Associate
> Fiche détaillée du sujet « Combiner » de la mind map de [03 — Transformation](../03-transformation-modeling.md). Section(s) du guide officiel : **3. Data Transformation and Modeling** — « Combine DataFrames with operations such as Inner join, left join, broadcast join, multiple keys, cross join, union, and union all ».

## L'essentiel en 5 lignes
1. `a.join(b, on, how)` : `how` par défaut = **`inner`** ; `on` = nom, **liste de noms** (clé gardée une fois) ou **expression** (deux colonnes homonymes → ambiguïté).
2. **Semi** = filtre « a un match », **anti** = « n'a pas de match » (orphelins) : aucune colonne de droite, aucune duplication.
3. **Broadcast join** : la petite table est copiée sur chaque executor → le gros côté **n'est pas shufflé**. Auto sous **10 Mo** (plan) / **30 Mo** (AQE Databricks), forcé par `F.broadcast()` ou `/*+ BROADCAST(t) */`.
4. `union` = `unionAll` = SQL `UNION ALL` : **par position**, **garde les doublons**. `unionByName` : **par nom**, `allowMissingColumns=True` pour les colonnes absentes.
5. SQL `UNION` / `INTERSECT` / `EXCEPT` (= `MINUS`) : **DISTINCT par défaut**, `ALL` pour garder les doublons. Pas de `UNION BY NAME` en Databricks SQL.

## 1. Les types de jointure
### 1.1 Syntaxe
```python
a.join(b, "id")                                  # inner par défaut, une seule colonne id
a.join(b, "id", "left")                          # how en 3e argument positionnel
a.join(b, on=["id", "dt"], how="full")           # multi-clés
a.join(b, a.id == b.id, "left")                  # expression : a.id ET b.id dans le résultat
a.join(b, (a.id == b.cust_id) & (a.dt >= b.start_dt), "inner")   # clés de noms différents / non-équi
a.crossJoin(b)                                   # produit cartésien
```
```sql
SELECT * FROM a JOIN b USING (id);                         -- INNER implicite
SELECT * FROM a LEFT JOIN b ON a.id = b.id;
SELECT * FROM a FULL OUTER JOIN b USING (id, dt);
SELECT * FROM a LEFT SEMI JOIN b ON a.id = b.id;
SELECT * FROM a LEFT ANTI JOIN b ON a.id = b.id;
SELECT * FROM a CROSS JOIN b;
SELECT * FROM a NATURAL JOIN b;                            -- égalité sur TOUTES les colonnes de même nom
```

### 1.2 Sémantique et chaînes `how` acceptées
| Type | Résultat | `how` PySpark (alias) | SQL |
|---|---|---|---|
| Inner | Lignes présentes des deux côtés | `inner` (défaut) | `[INNER] JOIN` |
| Left outer | Tout `a` + match de `b` ou NULL | `left`, `leftouter`, `left_outer` | `LEFT [OUTER] JOIN` |
| Right outer | Tout `b` + match de `a` ou NULL | `right`, `rightouter`, `right_outer` | `RIGHT [OUTER] JOIN` |
| Full outer | Tout `a` et tout `b`, NULL du côté manquant | `outer`, `full`, `fullouter`, `full_outer` | `FULL [OUTER] JOIN` |
| Left semi | Lignes de `a` ayant **au moins un** match ; colonnes de `a` seulement ; jamais dupliquées | `semi`, `leftsemi`, `left_semi` | `[LEFT] SEMI JOIN` |
| Left anti | Lignes de `a` **sans** match ; colonnes de `a` | `anti`, `leftanti`, `left_anti` | `[LEFT] ANTI JOIN` |
| Cross | N × M lignes | `cross` ou `crossJoin()` | `CROSS JOIN` |

- SQL : **sans critère de jointure** (`ON` / `USING`), n'importe quel type de jointure se comporte comme un `CROSS JOIN`.
- `LEFT SEMI JOIN` ≈ `WHERE EXISTS (...)` / `WHERE id IN (SELECT ...)` ; `LEFT ANTI JOIN` ≈ `WHERE NOT EXISTS (...)`. Attention : `NOT IN` avec un NULL dans la sous-requête ne renvoie **rien**, l'anti-join n'a pas ce problème.
- `LATERAL` (culture) : la partie droite peut référencer les colonnes de gauche (`JOIN LATERAL (subquery)`, ou un TVF comme `explode`).

### 1.3 Exemple chiffré
`a(id) = 1, 2, 3` ; `b(id, v) = (2,'x'), (2,'y'), (4,'z')`.

| Jointure | Lignes |
|---|---|
| inner | 2 (id=2 ×2, fan-out) |
| left | 4 (1-NULL, 2-x, 2-y, 3-NULL) |
| right | 3 (2-x, 2-y, 4-z avec id de `a` NULL si on sélectionne `a.id`) |
| full | 5 (1, 2-x, 2-y, 3, 4) |
| left_semi | 1 (id=2 une seule fois) |
| left_anti | 2 (id=1, id=3) |
| cross | 9 |

## 2. Multi-clés et colonnes dupliquées
```python
# Liste de noms : clés fusionnées, une seule colonne par clé
a.join(b, ["id", "dt"], "left")

# Expression : deux colonnes id → désambiguïser
j = a.join(b, a.id == b.id, "left")
j.select(a.id, b.v)                              # référence par DataFrame
j.drop(b.id)                                     # ou supprimer la copie de droite
x, y = a.alias("x"), b.alias("y")
x.join(y, F.col("x.id") == F.col("y.id")).select("x.id", "y.v")   # alias
# j.select("id") → erreur AMBIGUOUS_REFERENCE
```
```sql
SELECT * FROM a JOIN b USING (id, dt);     -- id, dt une fois, en tête ; puis le reste de a, puis le reste de b
SELECT a.*, b.v FROM a JOIN b ON a.id = b.id AND a.dt = b.dt;
```
- `USING` / liste de noms : les colonnes de jointure doivent **exister des deux côtés** avec le même nom (`UNRESOLVED_USING_COLUMN_FOR_JOIN` sinon). Pour des noms différents : `ON a.id = b.cust_id` ou renommer avant.
- Avec `USING`, `SELECT *` = les colonnes de jointure une fois **d'abord**, puis le reste de gauche, puis le reste de droite.
- En **full outer** avec une liste de noms, la colonne clé est la fusion des deux côtés (non-NULL de l'un ou de l'autre) ; avec une expression, on garde `a.id` et `b.id`, l'un des deux étant NULL selon le côté.
- Colonnes **non-clés** homonymes (ex. `updated_at` des deux côtés) : ambiguës même avec une liste de noms → renommer (`withColumnRenamed`) ou préfixer avant la jointure.

## 3. NULL et fan-out
- `NULL = NULL` n'est pas vrai : les lignes à clé NULL **ne matchent jamais** (inner : perdues ; left : gardées avec NULL à droite).
- Égalité null-safe : `a.k.eqNullSafe(b.k)` / SQL `a.k <=> b.k`.
- **Fan-out** : clé non unique à droite → chaque ligne de gauche est **dupliquée** autant de fois qu'il y a de matchs. Vérifier l'unicité de la dimension (`groupBy(k).count().filter("count > 1")`) ou la dédoublonner avant ([fiche 04](04-dedup-et-agregats.md)).
- Le semi-join, lui, ne duplique jamais : utile pour « filtrer les faits qui ont un client » sans risque.

## 4. Broadcast join et stratégies de jointure
### 4.1 Principe
- **Broadcast hash join (BHJ)** : le driver collecte la petite table, la diffuse à tous les executors ; chaque tâche joint sa partition du gros côté **localement** → **aucun shuffle** du gros côté.
- **Sort-merge join (SMJ)** : les deux côtés sont **shufflés** sur la clé puis triés ; stratégie par défaut pour deux grosses tables.
- **Shuffle hash join** : shuffle des deux côtés, table de hachage du plus petit par partition.
- **Broadcast nested loop / cartesian** : pour les jointures sans égalité (non-équi) ou le cross join.

### 4.2 Déclencher un broadcast
```python
from pyspark.sql import functions as F
fact.join(F.broadcast(dim), "key")            # fonction broadcast
fact.join(dim.hint("broadcast"), "key")       # hint DataFrame
fact.join(dim, "key").explain("formatted")    # chercher BroadcastHashJoin / BroadcastExchange
```
```sql
SELECT /*+ BROADCAST(d) */ f.*, d.label FROM fact f JOIN dim d ON f.key = d.key;
-- alias du hint : BROADCASTJOIN, MAPJOIN ; si la table a un alias, le hint doit utiliser l'alias
```
| Seuil | Valeur | Quand |
|---|---|---|
| `spark.sql.autoBroadcastJoinThreshold` | **10 Mo** (`-1` désactive) | À la **planification**, d'après les statistiques estimées |
| `spark.databricks.adaptive.autoBroadcastJoinThreshold` | **30 Mo** | À l'**exécution** (AQE), d'après la taille réelle après shuffle |
| Hint `BROADCAST` / `F.broadcast` | Ignore les seuils | Demande explicite (si le type de jointure le permet) |

- En **serverless**, `autoBroadcastJoinThreshold` ne fait pas partie des confs modifiables → utiliser le **hint**.
- Côté diffusable selon le type : inner → l'un ou l'autre ; **left outer / left semi / left anti → seulement la droite** ; right outer → seulement la gauche ; **full outer → pas de BHJ**. Un hint impossible est ignoré.
- Risques : broadcaster une table trop grosse → **OOM du driver** ou des executors, `spark.sql.broadcastTimeout` (300 s) dépassé.

### 4.3 Autres hints de jointure
| Hint (alias) | Stratégie |
|---|---|
| `BROADCAST` (`BROADCASTJOIN`, `MAPJOIN`) | Broadcast hash join |
| `MERGE` (`SHUFFLE_MERGE`, `MERGEJOIN`) | Sort-merge join |
| `SHUFFLE_HASH` | Shuffle hash join |
| `SHUFFLE_REPLICATE_NL` | Nested loop (cartésien) |

- Priorité si deux hints différents : **BROADCAST > MERGE > SHUFFLE_HASH > SHUFFLE_REPLICATE_NL**. Les hints ne sont **pas garantis**.

## 5. Cross join
```python
dates.crossJoin(stores)          # toutes les combinaisons date × magasin (ex. calendrier complet)
```
```sql
SELECT d.dt, s.store_id FROM dates d CROSS JOIN stores s;
```
- N × M lignes : 10 000 × 10 000 = 100 millions. Usage légitime : générer une grille (calendrier × entités) avant un left join pour combler les trous.

## 6. Unions
### 6.1 Par position : `union` / `unionAll`
```python
a.union(b)          # = a.unionAll(b) : UNION ALL, par POSITION, noms de a, doublons gardés
a.union(b).distinct()   # = SQL UNION (DISTINCT)
```
- Même **nombre** de colonnes exigé (sinon erreur) ; types compatibles élargis (int + bigint → bigint) ; **noms ignorés** → deux colonnes string inversées sont mélangées **sans erreur**.

### 6.2 Par nom : `unionByName`
```python
a.unionByName(b)                              # aligne par nom ; erreur si une colonne manque d'un côté
a.unionByName(b, allowMissingColumns=True)    # colonnes absentes → NULL (Spark 3.1+)
```
```python
from functools import reduce
from pyspark.sql import DataFrame
all_months = reduce(lambda x, y: x.unionByName(y, allowMissingColumns=True), [jan, feb, mar])
```
- Résultat : colonnes de `a` dans leur ordre, puis les colonnes propres à `b` ajoutées à la fin (avec `allowMissingColumns`).
- **Pas de `UNION BY NAME`** en Databricks SQL (page *Set operators*) : lister explicitement les colonnes dans le même ordre dans chaque `SELECT`, avec `CAST(NULL AS type) AS col` pour une colonne manquante.

### 6.3 Opérateurs ensemblistes SQL
```sql
SELECT id FROM t1 UNION SELECT id FROM t2;            -- = UNION DISTINCT
SELECT id FROM t1 UNION ALL SELECT id FROM t2;
SELECT id FROM t1 INTERSECT SELECT id FROM t2;        -- présents des deux côtés, distincts
SELECT id FROM t1 INTERSECT ALL SELECT id FROM t2;    -- garde min(nb occurrences)
SELECT id FROM t1 EXCEPT SELECT id FROM t2;           -- = MINUS : dans t1, pas dans t2, distincts
SELECT id FROM t1 EXCEPT ALL SELECT id FROM t2;       -- soustraction avec multiplicité
```
| SQL | PySpark | Doublons |
|---|---|---|
| `UNION ALL` | `union` / `unionAll` | Gardés |
| `UNION` (`DISTINCT`) | `union(...).distinct()` | Supprimés (y compris internes à un côté) |
| `INTERSECT` (`DISTINCT`) | `intersect` | Supprimés |
| `INTERSECT ALL` | `intersectAll` | Multiplicité min |
| `EXCEPT` / `MINUS` (`DISTINCT`) | `subtract` | Supprimés |
| `EXCEPT ALL` / `MINUS ALL` | `exceptAll` | Multiplicité soustraite |

- **DISTINCT est le défaut** des opérateurs SQL ; PySpark `union` = ALL (piège inverse).
- Exemple : `t1 = 1,1,2,3` et `t2 = 1,4` → `EXCEPT` = `{2,3}` ; `EXCEPT ALL` = `1,2,3` ; `INTERSECT` = `{1}` ; `UNION` = `{1,2,3,4}` ; `UNION ALL` = 6 lignes.
- Ces opérateurs comparent **toutes** les colonnes, et considèrent deux NULL comme égaux (contrairement à une jointure d'égalité).
- Ne pas confondre `EXCEPT` ensembliste avec `SELECT * EXCEPT (c1, c2)` (exclusion de colonnes).

## Tableaux de comparaison / de décision
| Besoin | Opération |
|---|---|
| Enrichir les faits avec les attributs d'une dimension, garder tous les faits | `left` join (sur clé unique) |
| Garder seulement les faits qui ont un client, sans ses colonnes | `left_semi` |
| Trouver les commandes sans client (orphelins) | `left_anti` |
| Rapprocher deux sources et voir les écarts des deux côtés | `full` outer |
| Toutes les combinaisons | `crossJoin` |
| Petite dimension × énorme fait | broadcast |
| Empiler des fichiers mensuels au même schéma, même ordre | `union` |
| Empiler des DataFrames aux colonnes dans un autre ordre / manquantes | `unionByName(allowMissingColumns=True)` |
| Lignes de A absentes de B (toutes colonnes) | `EXCEPT` / `subtract` |

| | Liste de noms `["id"]` / `USING` | Expression `a.id == b.id` / `ON` |
|---|---|---|
| Colonne clé dans le résultat | Une seule | Deux (`a.id`, `b.id`) |
| Noms de clé différents | Impossible | Possible |
| Conditions non-équi | Impossible | Possible |
| Risque | — | `AMBIGUOUS_REFERENCE` sur `select("id")` |

## Pièges d'examen
- `df.union()` ne dédoublonne **jamais** ; SQL `UNION` dédoublonne **toujours** (sauf `ALL`).
- `union` aligne **par position** : colonnes dans un autre ordre → données fausses sans erreur.
- `unionByName` sans `allowMissingColumns` → erreur si une colonne manque.
- SQL `UNION` retire aussi les doublons **internes** à chaque requête.
- Chercher `UNION BY NAME` en Databricks SQL : n'existe pas → `unionByName` en PySpark.
- Joindre sur une expression puis `select("id")` → colonne ambiguë.
- Semi-join : on n'obtient **aucune** colonne de la table de droite.
- Une dimension avec des doublons de clé multiplie les lignes du fait (fan-out).
- Les clés NULL ne matchent pas → `<=>` / `eqNullSafe`.
- Broadcaster le côté **préservé** d'un outer join (gauche d'un left join) : impossible, hint ignoré.
- Régler `autoBroadcastJoinThreshold` sur serverless : non supporté → hint.
- Oublier la condition de jointure en SQL : produit cartésien.
- `NOT IN (sous-requête contenant NULL)` : résultat vide → préférer `LEFT ANTI JOIN` / `NOT EXISTS`.

## Questions flash
1. Quel est le `how` par défaut de `DataFrame.join` ?
<details><summary>Réponse</summary>

`inner`.
</details>

2. `a(id)=1,2,3`, `b(id)=2,2,4` : combien de lignes pour `a.join(b, "id", "left_semi")` ?
<details><summary>Réponse</summary>

1 (id=2, une seule fois : le semi-join ne duplique pas).
</details>

3. Même données : combien pour un inner join ?
<details><summary>Réponse</summary>

2 (id=2 apparaît deux fois à droite → fan-out).
</details>

4. Comment obtenir les clients sans commande ?
<details><summary>Réponse</summary>

`customers.join(orders, "customer_id", "left_anti")` / `LEFT ANTI JOIN`.
</details>

5. Quelles sont les deux valeurs de seuil de broadcast automatique sur Databricks ?
<details><summary>Réponse</summary>

10 Mo à la planification (`spark.sql.autoBroadcastJoinThreshold`), 30 Mo à l'exécution via AQE (`spark.databricks.adaptive.autoBroadcastJoinThreshold`).
</details>

6. Peut-on broadcaster la table de gauche d'un `LEFT JOIN` ?
<details><summary>Réponse</summary>

Non : seul le côté droit (non préservé) peut être broadcasté ; un full outer ne peut pas utiliser de broadcast hash join.
</details>

7. `a` a les colonnes `(x, y)`, `b` a `(y, x)`, mêmes types. Que donne `a.union(b)` ?
<details><summary>Réponse</summary>

Les valeurs de `b.y` atterrissent dans `x` (alignement par position), sans erreur ; `unionByName` corrige.
</details>

8. Quel est l'équivalent PySpark de SQL `EXCEPT` ? Et de `EXCEPT ALL` ?
<details><summary>Réponse</summary>

`subtract` ; `exceptAll`.
</details>

9. Priorité des hints de jointure en cas de conflit ?
<details><summary>Réponse</summary>

BROADCAST > MERGE > SHUFFLE_HASH > SHUFFLE_REPLICATE_NL.
</details>

10. Comment faire matcher des clés NULL entre elles ?
<details><summary>Réponse</summary>

Égalité null-safe : `a.k <=> b.k` en SQL, `a.k.eqNullSafe(b.k)` en PySpark.
</details>

## Sources
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.join.html — `on`, `how` et alias
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.union.html — par position, doublons gardés
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.unionByName.html — `allowMissingColumns`
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.exceptAll.html — `exceptAll`
- https://spark.apache.org/docs/latest/sql-performance-tuning.html — `autoBroadcastJoinThreshold`, `broadcastTimeout`, priorité des hints
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-join — types SQL, `USING`, `NATURAL`, `LATERAL`, jointure sans critère = cross
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-hints — hints, alias, priorité, alias de table
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-setops — UNION / INTERSECT / EXCEPT (MINUS), DISTINCT par défaut
- https://docs.databricks.com/aws/en/optimizations/aqe — seuil AQE 30 Mo, côtés diffusables
- https://docs.databricks.com/aws/en/spark/conf — confs modifiables en serverless
