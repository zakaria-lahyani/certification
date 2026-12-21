# Les jointures avancées et leurs stratégies — Databricks DE Professional
> Fiche détaillée du sujet « Jointures » de la mind map de [03 — Data Manipulation](../03-data-manipulation.md). Section(s) du guide officiel : **Section 3 — Data Manipulation** (« Apply advanced data transformations, including window functions, joins, and aggregations, using Spark SQL and PySpark to process large datasets ») ; recoupe **Section 5** (« Use the query profile to identify [...] join strategies, and shuffle operations »).

## L'essentiel en 5 lignes
- `LEFT SEMI` = `EXISTS` (colonnes de gauche seulement, pas de duplication) ; `LEFT ANTI` = `NOT EXISTS` ; `NOT IN (sous-requête)` renvoie **0 ligne** dès que la sous-requête contient un `NULL`.
- Hints : `BROADCAST` (alias `BROADCASTJOIN`, `MAPJOIN`) > `MERGE` (alias `SHUFFLE_MERGE`, `MERGEJOIN`) > `SHUFFLE_HASH` > `SHUFFLE_REPLICATE_NL` ; un hint n'est **pas garanti** (type de jointure non supporté → ignoré).
- **AQE** actif par défaut (batch uniquement) : sort-merge → broadcast à l'exécution (seuil **30 Mo**), coalesce des partitions, **découpe des partitions skewées** (facteur **5** × médiane et > **256 Mo**). Hint `SKEW` **retiré**. Skew d'un `groupBy` → **salting**.
- **Range join** : `/*+ RANGE_JOIN(r, binSize) */` ou `df.hint("range_join", binSize)` ; colonnes numériques / `DATE` / `TIMESTAMP` **du même type** ; automatique (bin size dérivé) en **Databricks SQL**.
- As-of : pas de `ASOF JOIN` dans la référence `JOIN` → pattern **jointure bornée + `QUALIFY row_number() = 1`** ; streaming : stream-static = dernière version Delta à chaque micro-batch, stream-stream = watermarks des deux côtés.

## Semi anti NOT EXISTS
### Types de jointure Databricks SQL
| Syntaxe | Résultat | Remarque |
|---|---|---|
| `[INNER] JOIN` | Lignes qui matchent des deux côtés | Défaut |
| `LEFT/RIGHT/FULL [OUTER] JOIN` | Complète avec des `NULL` | Côté préservé |
| `[LEFT] SEMI JOIN` | Lignes de gauche ayant au moins un match | Pas de colonnes de droite, **jamais de duplication** |
| `[LEFT] ANTI JOIN` | Lignes de gauche sans match | Colonnes de gauche seulement |
| `CROSS JOIN` | Produit cartésien | Omettre `ON` sur n'importe quelle jointure = sémantique `CROSS` |
| `NATURAL` | Jointure implicite sur les colonnes homonymes | Incompatible avec `CROSS` et `LATERAL` |
| `JOIN LATERAL` | La droite référence la gauche | Seulement avec `INNER`, `CROSS`, `LEFT OUTER` |

- `USING (col)` et `NATURAL` : `SELECT *` montre la colonne de jointure **une seule fois**.
- Le `ON` doit renvoyer un `BOOLEAN`.

### NOT IN et les NULL
```sql
-- customers sans commande
SELECT * FROM customers c WHERE c.id NOT IN (SELECT customer_id FROM orders);
-- Si UNE commande a customer_id = NULL : c.id NOT IN (1, 2, NULL) -> NULL pour tous -> 0 ligne

SELECT * FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id);
SELECT c.* FROM customers c LEFT ANTI JOIN orders o ON o.customer_id = c.id;   -- même résultat, NULL-proof
```
- `x NOT IN (liste)` = `x <> v1 AND x <> v2 AND ...` : un `NULL` rend le tout `NULL` (≠ vrai) → ligne filtrée.
- `SEMI` vs `INNER` + `DISTINCT` : la semi-jointure ne duplique pas et n'a pas besoin de dédoublonner → moins de shuffle.
- PySpark : `df.join(other, "k", "left_semi")`, `"left_anti"` (aussi `"semi"`, `"anti"`).

### NULL-safe
| Comparaison | `NULL` vs `NULL` | `1` vs `NULL` |
|---|---|---|
| `a = b` | `NULL` (pas de match) | `NULL` |
| `a <=> b` | **`true`** | `false` |
| PySpark | `df1.k.eqNullSafe(df2.k)` | |

- Usage : rapprocher deux tables sur des clés composites où une partie peut être `NULL` (ex. `MERGE` de dimensions avec des attributs optionnels).

### Expansion (fan-out)
- Une jointure sur une clé **non unique** des deux côtés multiplie les lignes (n × m). Vérifie l'unicité (`GROUP BY k HAVING count(*) > 1`) avant un `INNER JOIN` en gold ; dans un pipeline, une MV de validation de PK fait ce contrôle (voir [06 — Expectations](06-expectations.md)).

## Broadcast sort merge
### Stratégies physiques
| Stratégie | Plan | Quand | Coût |
|---|---|---|---|
| **Broadcast hash join** | `BroadcastHashJoin` | Un côté petit (équi-jointure) | Aucun shuffle du gros côté |
| **Sort-merge join** | `SortMergeJoin` | Deux grosses tables, équi-jointure (défaut) | Shuffle + tri des deux côtés |
| **Shuffle hash join** | `ShuffledHashJoin` | Un côté moyen, tri coûteux | Shuffle, table de hachage en mémoire |
| **Broadcast nested loop** | `BroadcastNestedLoopJoin` | Non-équi, un côté petit | O(n × m) |
| **Cartésien** | `CartesianProduct` | Non-équi, deux gros côtés | O(n × m), à éviter |
| **Range join** (Databricks) | `RangeJoin` | Point dans intervalle / chevauchement | Binning |

### Hints
```sql
SELECT /*+ BROADCAST(d) */ f.*, d.label FROM fact f JOIN dim d ON f.dim_id = d.id;
SELECT /*+ MERGE(a, b) */ ...;            -- forcer sort-merge
SELECT /*+ SHUFFLE_HASH(b) */ ...;
SELECT /*+ SHUFFLE_REPLICATE_NL(b) */ ...; -- nested loop "shuffle-replicate"
```
```python
from pyspark.sql import functions as F
fact.join(F.broadcast(dim), "dim_id")
fact.join(dim.hint("merge"), "dim_id")
```
- Priorité si deux côtés portent des hints différents : **BROADCAST > MERGE > SHUFFLE_HASH > SHUFFLE_REPLICATE_NL** ; le hint écrasé est ignoré avec un warning (« is overridden by another hint »).
- Deux `BROADCAST` (ou deux `SHUFFLE_HASH`) : le côté de build est choisi selon le type de jointure et la taille.
- `BROADCAST` s'applique **quel que soit** `spark.sql.autoBroadcastJoinThreshold`.
- Un hint n'est pas garanti : une stratégie ne supporte pas tous les types de jointure. Règle Spark : dans un `LEFT OUTER JOIN`, seul le côté **droit** (non préservé) peut être broadcasté → `BROADCAST(left_table)` est ignoré.
- Hints de partitionnement (même famille) : `COALESCE(n)`, `REPARTITION(n, cols)`, `REPARTITION_BY_RANGE`, `REBALANCE` (découpe les partitions trop grosses, **ignoré sans AQE**).
- Vérifier : `EXPLAIN EXTENDED` / `EXPLAIN FORMATTED`, `df.explain("formatted")`, ou le **query profile** (seule vue disponible en serverless, pas de Spark UI). Lecture approfondie : [06 — Query profile](../05-cost-performance/06-query-profile.md).

## AQE skew jointures
### Ce que fait l'AQE
| Fonction | Paramètre (défaut) |
|---|---|
| Activation | `spark.databricks.optimizer.adaptive.enabled` = `true` |
| Sort-merge → broadcast à l'exécution | `spark.databricks.adaptive.autoBroadcastJoinThreshold` = **30MB** |
| Coalesce des petites partitions après shuffle | automatique |
| Skew join (sort-merge et shuffle hash) | `spark.sql.adaptive.skewJoin.enabled` = `true` ; partition skewée si > **5** × médiane (`skewedPartitionFactor`) **et** > **256MB** (`skewedPartitionThresholdInBytes`) |
| Propagation des relations vides | automatique |

- S'applique aux requêtes **non streaming** contenant au moins un échange (jointure, agrégation, fenêtre) ou une sous-requête. **Pas d'AQE en Structured Streaming**.
- Avantage décisif : il décide avec les **statistiques réelles** après un shuffle (un filtre très sélectif rend une table « broadcastable » à l'exécution).

### Le hint SKEW (retiré)
- `/*+ SKEW('orders', 'o_custId', (0, 1, 2)) */` est documenté dans l'**archive** (« no longer supported ») : « Skew join hints are not required », l'AQE gère le skew par défaut. Réponse d'examen : **AQE**, pas `SKEW`.

### Skew hors jointure : salting
L'AQE découpe les partitions skewées **de jointures**, pas celles d'un `groupBy` ni d'une fenêtre. Pour une clé dominante dans une agrégation :
```python
N = 16
partial = (df.withColumn("salt", (F.rand() * N).cast("int"))
             .groupBy("customer_id", "salt").agg(F.sum("amount").alias("s"), F.count("*").alias("c")))
result  = partial.groupBy("customer_id").agg(F.sum("s").alias("amount"), F.sum("c").alias("n"))
```
- Double agrégation : agrégats **décomposables** seulement (`sum`, `count`, `min`, `max`) ; `avg` = `sum / count` recombinés, pas une moyenne de moyennes.
- Autres leviers : filtrer / traiter à part la valeur dominante (`NULL` souvent), `REBALANCE`.

## RANGE_JOIN bin size
### Formes reconnues
| Forme | Prédicat |
|---|---|
| Point dans intervalle | `p.v BETWEEN r.start AND r.end`, ou `p.v >= r.start AND p.v < r.end` ; aussi longueur fixe (`end = start + c`) et distance (`abs(a - b) <= N`) |
| Chevauchement d'intervalles | `r1.start < r2.end AND r2.start < r1.end` |

### Conditions
- Types : numériques (entiers, flottants, `DECIMAL`), `DATE`, `TIMESTAMP` ; **même type** des deux côtés (`DECIMAL` : même précision et échelle). `INT` contre `BIGINT` → pas d'optimisation.
- Jointures : `INNER` pour toute forme ; `LEFT OUTER` seulement pour point dans intervalle **avec le point à gauche** ; `RIGHT OUTER` avec le point à droite.

### Activer
```sql
SELECT /*+ RANGE_JOIN(r, 65536) */ e.*, r.country
FROM events e JOIN ip_ranges r ON e.ip_num BETWEEN r.start_ip AND r.end_ip;

-- Jointures à 3 tables : associatives à gauche, le hint va sur la relation de la jointure visée
SELECT /*+ RANGE_JOIN(c, 10) */ * FROM a JOIN b ON ... JOIN c ON a.v BETWEEN c.s AND c.e;
```
```python
events.join(ip_ranges.hint("range_join", 65536),
            (events.ip_num >= ip_ranges.start_ip) & (events.ip_num <= ip_ranges.end_ip))
spark.conf.set("spark.databricks.optimizer.rangeJoin.binSize", 65536)   # toute la session
```
- Unités du bin size : la valeur numérique ; **jours** pour `DATE` (7 = une semaine) ; **secondes** pour `TIMESTAMP` (60 = une minute, 0.1 = 100 ms).
- **Databricks SQL** : détection et bin size **automatiques** (échantillonnage de la table d'intervalles), désactivables par `spark.databricks.optimizer.autoRangeJoin.enabled = false` ; un hint ou la conf session écrase la valeur dérivée. Sur les autres computes : réglage **manuel**.

### Choisir le bin size
- Intervalles homogènes : la **longueur typique** d'un intervalle.
- Distribution skewée : calcule `approx_percentile(CAST(end - start AS DOUBLE), array(0.5, 0.9, 0.99, 0.999, 0.9999))` et prends le **max** de : p90, p99 / 10, p99,9 / 100.
- Trop petit : chaque long intervalle couvre beaucoup de bins ; trop grand : filtrage faible. Point de départ, à ajuster.

### Équi + range dans la même condition
- Si une colonne d'**égalité numérique** (ID entier, `DATE`) pourrait elle aussi être vue comme une colonne de range, l'optimiseur peut la biner et dégrader le plan : la doc conseille de **caster la colonne d'égalité en `STRING`** pour l'exclure.

## As of QUALIFY
### Le problème
« Pour chaque trade, le **dernier prix connu à ou avant** l'instant du trade ». Pas d'égalité de temps possible ; la référence `JOIN` de Databricks SQL ne documente pas de clause `ASOF JOIN`. Il existe pourtant une classe d'erreur `AS_OF_JOIN` (`MATCH_CONDITION`, `tolerance`, directions) dans la doc des messages d'erreur : une syntaxe as-of native existe peut-être, mais sans page de référence (à vérifier). À l'examen, raisonne avec le pattern ci-dessous.

### Pattern jointure bornée + QUALIFY
```sql
SELECT t.*, p.price, p.ts AS price_ts
FROM trades t
LEFT JOIN prices p
  ON  p.symbol = t.symbol
  AND p.ts <= t.ts
  AND p.ts >  t.ts - INTERVAL 1 DAY          -- borne : limite le fan-out (et l'état en streaming)
QUALIFY row_number() OVER (PARTITION BY t.trade_id ORDER BY p.ts DESC) = 1;
```
- Sans borne inférieure, chaque trade matche **tous** les prix antérieurs : explosion n × m avant le `QUALIFY`.
- `LEFT JOIN` garde les trades sans prix dans la fenêtre (prix `NULL`).
- Alternative « union + forward-fill » : `UNION ALL` des trades et des prix triés par `(symbol, ts)`, puis `last_value(price) IGNORE NULLS OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)` et filtre sur les trades : une seule passe triée, pas de fan-out.
- Variante « point dans intervalle » quand la droite est historisée SCD2 (`valid_from`, `valid_to`) : `ON f.k = d.k AND f.ts >= d.valid_from AND (f.ts < d.valid_to OR d.valid_to IS NULL)` → candidate au range join.
- pandas API on Spark : `pyspark.pandas.merge_asof` existe (hors périmètre probable).

## Jointures en streaming
| Type | État | Règles |
|---|---|---|
| **Stream-static** | Sans état | Chaque micro-batch joint la **dernière version valide** de la table Delta statique ; pas de watermark ; si la table statique change, rejouer le flux peut donner un autre résultat |
| **Stream-stream** | Avec état | Watermark **des deux côtés** recommandé ; types supportés : inner, left/right/full outer, left semi ; pour les outer : watermark + **condition de temps** pour pouvoir émettre les lignes sans match |

```python
imp = spark.readStream.table("bronze.impressions").withWatermark("imp_ts", "2 hours")
clk = spark.readStream.table("bronze.clicks").withWatermark("click_ts", "3 hours")
joined = imp.join(clk, F.expr("""
    clk_ad_id = imp_ad_id AND
    click_ts >= imp_ts AND click_ts <= imp_ts + interval 1 hour"""), "leftOuter")
```
- Pour un résultat de jointure **incrémental et toujours à jour** en batch : une **materialized view** (les jointures inner/outer/semi/anti sont incrémentalisables ; une semi-jointure non-équi ou un range join forcent un recalcul ou nuisent à l'incrémental). Détails streaming : [09 — Streaming avec état](../01-code-python-sql/09-streaming-etat.md).

## Tableaux de comparaison / de décision
| Situation | Réponse |
|---|---|
| Lignes de A ayant un match dans B, sans colonnes de B | `LEFT SEMI` / `EXISTS` |
| Lignes de A sans match, colonne nullable | `LEFT ANTI` / `NOT EXISTS` (jamais `NOT IN`) |
| Clés pouvant être `NULL` des deux côtés | `<=>` / `eqNullSafe` |
| Dimension de quelques Mo | `BROADCAST` (ou laisser l'AQE convertir) |
| Deux tables de plusieurs To, équi-jointure | Sort-merge (défaut) ; clustering / partitionnement aligné en amont |
| Quelques clés énormes dans une jointure | AQE skew join (rien à faire) |
| Clé énorme dans un `groupBy` | Salting / traitement à part |
| `BETWEEN` / chevauchement dans le `ON` | `RANGE_JOIN` (auto en Databricks SQL) |
| Dernière valeur antérieure | Jointure bornée + `QUALIFY row_number() = 1` |
| Enrichir un flux avec une dimension Delta | Stream-static |
| Corréler deux flux | Stream-stream + watermarks + borne de temps |

| Lu dans le plan / query profile | Interprétation |
|---|---|
| `BroadcastHashJoin` | Petit côté diffusé, aucun shuffle du gros |
| `SortMergeJoin` + gros `Exchange` | Shuffle des deux côtés ; vérifier skew et taille |
| `BroadcastNestedLoopJoin` sur gros volumes | Jointure non-équi non optimisée → range join |
| `RangeJoin` | Optimisation de range join appliquée |
| Une tâche bien plus longue que les autres | Skew (AQE pour jointure, salting pour agrégation) |

## Pièges d'examen
- `NOT IN (SELECT col ...)` avec une colonne nullable : 0 ligne → `LEFT ANTI` / `NOT EXISTS`.
- Proposer le hint `SKEW` : retiré ; l'AQE gère le skew des **jointures**. Un `groupBy` skewé demande du **salting**.
- Croire que l'AQE optimise un flux Structured Streaming : il ne s'applique qu'aux requêtes non streaming.
- `BROADCAST` sur le côté préservé d'un `LEFT JOIN` : ignoré.
- Augmenter `spark.sql.shuffle.partitions` pour réparer un nested loop : l'algorithme reste quadratique → range join.
- Range join entre `INT` et `BIGINT` ou `DECIMAL(10,2)` et `DECIMAL(12,2)` : pas d'optimisation (types différents).
- Range join `LEFT OUTER` avec l'intervalle à gauche : non supporté (le point doit être du côté préservé).
- Pattern as-of sans borne inférieure : fan-out énorme avant le filtre.
- Stream-static : croire que la table statique est figée au démarrage du flux (elle est relue à sa dernière version à chaque micro-batch).

## Questions flash
1. Équivalent de `EXISTS` sous forme de jointure ?
<details><summary>Réponse</summary>

`LEFT SEMI JOIN` : lignes de gauche avec au moins un match, sans colonnes de droite ni duplication.
</details>

2. Pourquoi `NOT IN` peut-il renvoyer 0 ligne ?
<details><summary>Réponse</summary>

Si la sous-requête contient un `NULL`, `x NOT IN (...)` vaut `NULL` pour toutes les lignes, donc aucune ne passe le filtre.
</details>

3. Ordre de priorité des hints de jointure ?
<details><summary>Réponse</summary>

`BROADCAST` > `MERGE` > `SHUFFLE_HASH` > `SHUFFLE_REPLICATE_NL`.
</details>

4. Seuil AQE de conversion sort-merge → broadcast sur Databricks ?
<details><summary>Réponse</summary>

`spark.databricks.adaptive.autoBroadcastJoinThreshold` = 30 Mo.
</details>

5. Quand une partition est-elle jugée skewée par l'AQE ?
<details><summary>Réponse</summary>

Plus de 5 fois la taille médiane (`skewedPartitionFactor`) **et** plus de 256 Mo (`skewedPartitionThresholdInBytes`).
</details>

6. Deux façons de donner le bin size d'un range join en PySpark ?
<details><summary>Réponse</summary>

`df.hint("range_join", binSize)` ou la conf `spark.databricks.optimizer.rangeJoin.binSize`.
</details>

7. Unité du bin size pour des colonnes `TIMESTAMP` ?
<details><summary>Réponse</summary>

Secondes (60 = une minute).
</details>

8. Règle de choix du bin size pour des intervalles skewés ?
<details><summary>Réponse</summary>

Le maximum entre p90, p99 / 10 et p99,9 / 100 des longueurs d'intervalle.
</details>

9. Que lit une jointure stream-static à chaque micro-batch ?
<details><summary>Réponse</summary>

La dernière version valide de la table Delta statique.
</details>

10. Comment récupérer le dernier prix antérieur à chaque trade ?
<details><summary>Réponse</summary>

`LEFT JOIN` sur `symbol` avec `p.ts <= t.ts` et une borne inférieure, puis `QUALIFY row_number() OVER (PARTITION BY trade_id ORDER BY p.ts DESC) = 1`.
</details>

## Sources
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-join — types de jointure, `SEMI`/`ANTI`, `LATERAL`, `NATURAL`, absence de clause as-of
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-hints — hints, alias, priorité, `REBALANCE` ignoré sans AQE, `BROADCAST` indépendant du seuil
- https://docs.databricks.com/aws/en/optimizations/aqe — fonctions de l'AQE, 30MB, facteur 5, 256MB, pas en streaming
- https://docs.databricks.com/aws/en/archive/legacy/skew-join — hint `SKEW` retiré, AQE par défaut
- https://docs.databricks.com/aws/en/optimizations/range-join — formes, types, jointures supportées, bin size, auto en Databricks SQL, cast en `STRING`
- https://docs.databricks.com/aws/en/transform/join — stream-static, stream-stream (types, watermarks), hints
- https://docs.databricks.com/aws/en/error-messages/as-of-join-error-class — classe d'erreur `AS_OF_JOIN` (`MATCH_CONDITION`, tolérance)
- https://docs.databricks.com/aws/en/ldp/incremental-refresh — jointures incrémentalisables dans une MV
