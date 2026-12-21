# 3. Data Manipulation — 12 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md)

~7 questions sur 60. Les bases (jointures, unions, dédoublonnage `row_number`, `explode`, expectations simples) sont dans la fiche Associate [03 — Transformation & Modeling](../../01-databricks-de-associate/topics/03-transformation-modeling.md) : relis-la si besoin. Ici, on va plus loin : **cadres de fenêtre, stratégies de jointure, agrégations multi-niveaux, VARIANT, fonctions IA, quarantaine**. Les questions Pro sont des **scénarios** : « quelle est la meilleure approche ? » ou « que renvoie ce code ? ».

## Fiches détaillées par sujet
- [Les fonctions de fenêtre](03-data-manipulation/01-fenetres.md) — ranking sans cadre, cadre implicite `RANGE`, `ROWS` vs `RANGE`, piège `last_value`, `QUALIFY`, sessionisation (lag / flag / sum, `session_window`)
- [Les jointures avancées et leurs stratégies](03-data-manipulation/02-jointures.md) — semi / anti / `NOT IN`, hints et plans physiques, AQE et skew, range join et bin size, pattern as-of, jointures en streaming
- [Les agrégations avancées et les fonctions d'ordre supérieur](03-data-manipulation/03-agregations.md) — `ROLLUP` / `CUBE` / `GROUPING SETS`, `grouping_id`, `PIVOT` / `UNPIVOT`, `max_by`, `transform` / `filter` / `aggregate`, générateurs
- [Le type VARIANT](03-data-manipulation/04-variant.md) — `try_parse_json`, chemins sensibles à la casse, `variant_get` / `try_variant_get`, `variant_explode`, restrictions, shredding
- [Les fonctions IA dans un pipeline](03-data-manipulation/05-fonctions-ia.md) — `ai_query` et ses paramètres, `failOnError`, `ai_classify` / `ai_extract` / `ai_mask` (versions), prérequis, streaming table et coûts
- [Les expectations : warn, drop, fail et quarantaine](03-data-manipulation/06-expectations.md) — actions et métriques, MV de validation, règles en table, quarantaine, event log, contraintes Delta

## Ce qu'il faut maîtriser

### 1. Fonctions de fenêtre (Spark SQL et PySpark)
| Famille | Fonctions | Cadre (frame) autorisé ? |
|---|---|---|
| Ranking | `row_number`, `rank`, `dense_rank`, `percent_rank`, `ntile` | **Non** : `ORDER BY` obligatoire, pas de clause de cadre |
| Analytiques | `lag`, `lead`, `first_value`, `last_value`, `nth_value`, `cume_dist` | Oui pour `first/last/nth_value` |
| Agrégats | `sum`, `avg`, `count`, `min`, `max`, `max_by`… | Oui |

**Cadre par défaut** (la source n° 1 de pièges) :
| `OVER (...)` | Cadre implicite | Conséquence |
|---|---|---|
| Sans `ORDER BY` | Toute la partition | `sum` = total de la partition sur chaque ligne |
| Avec `ORDER BY` | `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` | Cumul, **mais les ex aequo sur la clé de tri sont additionnés ensemble** |

- `ROWS` compte des **lignes physiques** ; `RANGE` raisonne sur la **valeur** de la clé de tri (toutes les lignes ex aequo font partie du cadre). Un `RANGE` avec offset exige **une seule** expression de tri, numérique ou date/timestamp (avec `INTERVAL`).
- Cumul exact ligne à ligne même avec des ex aequo → `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` + tri déterministe (ajoute une clé de départage).
- `last_value(x) OVER (PARTITION BY k ORDER BY ts)` renvoie… **la ligne courante** (le cadre s'arrête à `CURRENT ROW`). Pour la vraie dernière valeur : `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`.
- `IGNORE NULLS` : seulement `lag`, `lead`, `nth_value`, `first_value`, `last_value`. Forward-fill = `last_value(x) IGNORE NULLS OVER (... ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`.

| Besoin | SQL | PySpark |
|---|---|---|
| Dernière version par clé | `QUALIFY row_number() OVER (PARTITION BY k ORDER BY ts DESC) = 1` | `row_number().over(w)` puis `filter("rn = 1")` |
| Top-N par groupe | `QUALIFY dense_rank() OVER (PARTITION BY cat ORDER BY sales DESC) <= 3` | idem avec `dense_rank` |
| Écart avec la ligne précédente | `ts - lag(ts) OVER (PARTITION BY k ORDER BY ts)` | `F.lag("ts").over(w)` |
| Cumul | `sum(x) OVER (PARTITION BY k ORDER BY ts ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)` | `.rowsBetween(Window.unboundedPreceding, Window.currentRow)` |
| Moyenne mobile 7 jours (temps) | `avg(x) OVER (PARTITION BY k ORDER BY ts RANGE BETWEEN INTERVAL 7 DAYS PRECEDING AND CURRENT ROW)` | `orderBy(F.col("ts").cast("long")).rangeBetween(-7*86400, 0)` |
| Moyenne mobile 7 lignes | `... ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` | `.rowsBetween(-6, 0)` |
| Part du total | `x / sum(x) OVER (PARTITION BY k)` | `F.sum("x").over(Window.partitionBy("k"))` |

**Sessionisation** (nouvelle session après 30 min d'inactivité) :
```sql
WITH flagged AS (
  SELECT *, CASE WHEN ts - lag(ts) OVER (PARTITION BY user_id ORDER BY ts) <= INTERVAL 30 MINUTES
                 THEN 0 ELSE 1 END AS new_session
  FROM silver.clicks)
SELECT *, sum(new_session) OVER (PARTITION BY user_id ORDER BY ts
                                 ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS session_id
FROM flagged;
```
- Alternative agrégée (batch et streaming) : `GROUP BY user_id, session_window(ts, '30 minutes')` → struct `session_window.start` / `.end`. En streaming, ajoute un **watermark**.
- `QUALIFY` filtre **après** le calcul des fenêtres (comme `HAVING` après `GROUP BY`). Une fenêtre ne peut pas aller dans `WHERE`.
- Une fenêtre **sans `PARTITION BY`** envoie tout sur une seule tâche : à éviter sur gros volume.

```python
from pyspark.sql import Window, functions as F
w = Window.partitionBy("user_id").orderBy("ts")
df = (df.withColumn("prev_ts", F.lag("ts").over(w))
        .withColumn("new_session", F.when((F.col("ts").cast("long") - F.col("prev_ts").cast("long")) <= 1800, 0).otherwise(1))
        .withColumn("session_id", F.sum("new_session").over(w.rowsBetween(Window.unboundedPreceding, 0))))
```

### 2. Jointures avancées et stratégies
| Jointure | Sens | Piège |
|---|---|---|
| `LEFT SEMI` | Lignes de gauche qui ont un match (= `EXISTS`) | Pas de colonnes de droite, pas de duplication |
| `LEFT ANTI` | Lignes de gauche sans match (= `NOT EXISTS`) | `NOT IN (sous-requête)` renvoie **0 ligne** si la sous-requête contient un NULL → préfère `ANTI` / `NOT EXISTS` |
| Null-safe | `a.k <=> b.k` / `eqNullSafe` | `NULL = NULL` n'est pas vrai |
| Range join | `ON p.v BETWEEN r.start AND r.end` | Sans optimisation → nested loop |
| « As-of » | Dernière valeur de droite **antérieure** à la ligne de gauche | Pas de mot-clé `ASOF JOIN` documenté en Databricks SQL (à vérifier) → pattern ci-dessous |

| Stratégie (plan physique) | Quand | Hint |
|---|---|---|
| **Broadcast hash join** | Un côté petit ; aucun shuffle du gros côté | `BROADCAST` (alias `BROADCASTJOIN`, `MAPJOIN`) |
| **Sort-merge join** | Défaut pour deux grosses tables en équi-jointure | `MERGE` (alias `SHUFFLE_MERGE`, `MERGEJOIN`) |
| **Shuffle hash join** | Shuffle sans tri, un côté moyen | `SHUFFLE_HASH` |
| Broadcast nested loop / cartésien | Jointure **non-équi** | `SHUFFLE_REPLICATE_NL` |

- Priorité si plusieurs hints : `BROADCAST` > `MERGE` > `SHUFFLE_HASH` > `SHUFFLE_REPLICATE_NL`. Un hint n'est **pas garanti** : le côté préservé d'un outer join ne peut pas être broadcasté.
- **AQE** (actif par défaut) : convertit un sort-merge en broadcast à l'exécution, coalesce les partitions, **découpe les partitions skewées des jointures**. Le hint `SKEW` est **retiré** (doc archivée) : l'AQE gère le skew des jointures. Skew sur un `groupBy` → **salting** (clé + `rand()` modulo N, double agrégation).
- **Range join optimization** (Databricks) : `/*+ RANGE_JOIN(r, 10) */` ou `df.hint("range_join", 10)` ; conf `spark.databricks.optimizer.rangeJoin.binSize`. Colonnes numériques, `DATE` ou `TIMESTAMP` du **même type**. `INNER` pour tout range join ; `LEFT/RIGHT OUTER` seulement pour point-dans-intervalle, le point du côté préservé. En **Databricks SQL**, détection et bin size **automatiques**.
- Bin size : longueur typique des intervalles ; si distribution skewée, le max entre p90, p99/10 et p99,9/100.

```sql
-- Point dans intervalle : chaque event rattaché à sa promo
SELECT /*+ RANGE_JOIN(p, 86400) */ e.*, p.promo_code
FROM events e JOIN promos p ON e.ts_s >= p.start_s AND e.ts_s < p.end_s;

-- Pattern as-of : dernier prix connu avant chaque trade (borner la fenêtre limite le fan-out)
SELECT t.*, p.price
FROM trades t LEFT JOIN prices p
  ON p.symbol = t.symbol AND p.ts <= t.ts AND p.ts > t.ts - INTERVAL 1 DAY
QUALIFY row_number() OVER (PARTITION BY t.trade_id ORDER BY p.ts DESC) = 1;
```
- Joins en streaming : **stream-static** = le côté Delta statique est relu à sa dernière version à chaque micro-batch ; **stream-stream** = watermark des deux côtés + condition de temps pour borner l'état (obligatoire pour les outer joins).
- Lire le plan : `df.explain("formatted")` ou le **query profile** (serverless, pas de Spark UI) → `BroadcastHashJoin`, `SortMergeJoin`, `BroadcastNestedLoopJoin`, `RangeJoin`.

### 3. Agrégations avancées
| Besoin | SQL | PySpark |
|---|---|---|
| Sous-totaux hiérarchiques | `GROUP BY ROLLUP(region, product)` | `df.rollup("region", "product")` |
| Toutes les combinaisons | `GROUP BY CUBE(region, product)` | `df.cube(...)` |
| Combinaisons choisies | `GROUP BY GROUPING SETS ((region, product), (region), ())` | — |
| Distinguer sous-total / vrai NULL | `grouping(region)` (1 = agrégé), `grouping_id()` | `F.grouping`, `F.grouping_id` |
| Lignes → colonnes | `PIVOT (sum(x) FOR q IN ('Q1','Q2'))` | `groupBy("k").pivot("q", ["Q1","Q2"]).sum("x")` |
| Colonnes → lignes | `UNPIVOT (val FOR q IN (q1, q2))` (DBR 12.2+, `EXCLUDE NULLS` par défaut) | `df.unpivot(ids, values, "q", "val")` (alias `melt`) |
| Valeur liée au max | `max_by(status, ts)` / `min_by` | `F.max_by("status", "ts")` |
| Compter sous condition | `count_if(cond)`, `sum(x) FILTER (WHERE cond)` | `F.count_if(...)` |
| Approché | `approx_count_distinct`, `percentile_approx` | idem |
| Tableau | `collect_list` (= `array_agg`), `collect_set` | idem |

- `ROLLUP(a, b)` = `GROUPING SETS ((a,b), (a), ())` : n+1 niveaux. `CUBE(a, b)` = 2ⁿ combinaisons.
- `coalesce(region, 'TOTAL')` confond les sous-totaux et les **vrais NULL** de la donnée → `grouping(region)`.
- `PIVOT` : donne la liste des valeurs (`IN (...)` / `pivot("q", [...])`) pour éviter un job supplémentaire qui calcule les valeurs distinctes et pour figer le schéma.
- `collect_list` n'a **pas d'ordre garanti** → `array_sort(collect_list(struct(ts, v)))` puis `.v`, ou `max_by` pour « la dernière valeur ».
- Agrégat « dernière valeur par clé » sans fenêtre : `SELECT k, max_by(struct(*), ts) FROM t GROUP BY k` (une passe, pas de tri global).

**Fonctions d'ordre supérieur** (lambda `x -> ...`, s'exécutent sans `explode` ni UDF) :
| Fonction | Effet | Exemple |
|---|---|---|
| `transform(arr, x -> f)` | Map élément par élément (`(x, i)` pour l'index) | `transform(items, i -> i.qty * i.price)` |
| `filter(arr, x -> cond)` | Garde les éléments vrais | `filter(items, i -> i.qty > 0)` |
| `aggregate(arr, start, (acc, x) -> f [, acc -> fin])` | Réduction (alias `reduce`) | `aggregate(prices, 0D, (acc, p) -> acc + p)` |
| `exists` / `forall` | Au moins un / tous | `exists(tags, t -> t = 'vip')` |
| `zip_with`, `map_filter`, `transform_values` | Tableaux parallèles, maps | `zip_with(a, b, (x, y) -> x + y)` |
- Utilitaires : `array_contains`, `array_distinct`, `array_sort`, `arrays_overlap`, `flatten`, `slice`, `element_at` (base 1), `size`, `sequence`.
- Le type de `start` dans `aggregate` fixe le type de l'accumulateur : `0` (INT) avec des DOUBLE → erreur de type ; écris `0D` ou `CAST(0 AS DOUBLE)`.
- `explode` supprime les tableaux vides/NULL, `explode_outer` les garde, `posexplode` ajoute la position, `inline` explose un tableau de structs en colonnes.

### 4. VARIANT (semi-structuré)
| Option | Stockage | Schéma | Lecture | Quand |
|---|---|---|---|---|
| `STRING` + `from_json` / `:` / regex | Texte | Re-parsé à chaque requête | Lente | Archivage brut seulement |
| `STRUCT` déclaré | Colonnaire | Figé, doit être maintenu | Rapide, stats min/max | Schéma stable et connu |
| **`VARIANT`** | Binaire encodé (+ shredding) | **Flexible, sans déclaration** | Rapide | Formes changeantes, JSON imbriqué, bronze/silver |

- Disponible en **DBR 15.3+** (fonctions SQL) ; tables Delta avec variant : lecture/écriture **DBR 15.4 LTS+**. Créer une table avec une colonne VARIANT active la table feature `variantType` (upgrade de protocole → clients Delta externes potentiellement incompatibles). Iceberg : **v3** seulement.

**Créer / ingérer**
```sql
CREATE TABLE bronze.events AS
SELECT id, try_parse_json(raw) AS payload FROM bronze.raw_events;  -- NULL si JSON invalide
-- parse_json(raw) lèverait MALFORMED_RECORD_IN_PARSING
SELECT to_variant_object(named_struct('a', 1, 'b', 'x'));          -- STRUCT/MAP → VARIANT objet
```
```python
(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "json")
   .option("singleVariantColumn", "payload")            # tout l'enregistrement dans une colonne VARIANT
   # ou .option("cloudFiles.schemaHints", "address VARIANT")  # un seul champ en VARIANT, le reste inféré
   .load("/Volumes/main/raw/events")
   .writeStream.option("checkpointLocation", ckpt).toTable("main.bronze.events"))
```
- `singleVariantColumn` : la table cible doit exister avec cette colonne ; pas d'évolution de schéma et **pas de `rescuedDataColumn`** ; JSON en DBR 15.3+, CSV et XML en 16.4+. `COPY INTO` : `FORMAT_OPTIONS ('singleVariantColumn' = 'payload')` (Auto Loader recommandé).
- Enregistrements malformés ou > 16 Mo à l'ingestion → traités comme corrompus (`corruptRecordColumn` en mode `PERMISSIVE`).

**Interroger**
| Syntaxe | Rôle |
|---|---|
| `payload:user.id` | Champ de premier niveau avec `:`, sous-champ avec `.` |
| `payload:items[0].sku` | Élément de tableau (base 0) |
| `payload:['zip code']` | Nom avec espace, point, `:` ou crochets |
| `payload:user.id::bigint` | Cast (`::` = `cast`). Échec de cast → erreur `INVALID_VARIANT_CAST` |
| `variant_get(payload, '$.user.id', 'bigint')` | Extraction + cast par chemin JSON (`$.a.b`, `$.items[0]`) |
| `try_variant_get(...)` / `try_cast(... AS INT)` | NULL au lieu d'une erreur de cast |
| `schema_of_variant(v)` / `schema_of_variant_agg(v)` | Schéma d'une valeur / union sur toutes les lignes (types conflictuels → `VARIANT`) |
| `variant_explode(v)` / `variant_explode_outer(v)` | TVF dans `FROM` (avec `LATERAL`) → colonnes `pos`, `key` (NULL pour un tableau), `value` |
| `is_variant_null(v)` | Vrai seulement pour un **null JSON** stocké, pas pour un NULL SQL ni un champ absent |

```sql
SELECT e.id, x.pos, x.value:sku::string AS sku, x.value:qty::int AS qty
FROM bronze.events e, LATERAL variant_explode(e.payload:items) AS x;   -- un tableau vide ne produit aucune ligne
```
```python
from pyspark.sql import functions as F   # Spark 4 : F.parse_json, F.try_parse_json, F.variant_get, F.try_variant_get
df.select(F.variant_get("payload", "$.user.id", "bigint").alias("user_id"))
```

**Règles à connaître par cœur**
- Chemins VARIANT **sensibles à la casse** : `payload:Customer` ≠ `payload:customer` (pour une colonne JSON **STRING**, `:` est insensible à la casse).
- Chemin absent → **NULL** (pas d'erreur). Valeur présente mais non convertible → **erreur** avec `::` / `variant_get`, NULL avec `try_*`.
- **`[*]` n'est pas supporté** sur VARIANT (il l'est sur un JSON STRING) → `variant_explode` ou cast en `ARRAY<...>`.
- `payload:coupon IS NULL` est **faux** si le JSON contient `"coupon": null` → `is_variant_null(payload:coupon)`.
- Interdits sur une colonne VARIANT : **partitionnement, clé de clustering / Z-order, `GROUP BY`, `ORDER BY`, `DISTINCT`, `UNION` / `INTERSECT` / `EXCEPT`, colonne générée**. → caster d'abord (`payload:device::string`).
- Pas de statistiques min/max sur VARIANT → pas de data skipping classique ; valeur max **128 Mio** (16 Mio en DBR ≤ 17.1).

**Performance : shredding**
- Le **variant shredding** stocke les champs fréquents d'un VARIANT comme des colonnes Parquet séparées → moins d'I/O, meilleure compression.
- **DBR 17.3+** pour lire/écrire des tables shreddées ; activé **automatiquement** sur les nouvelles tables `CREATE TABLE` avec VARIANT (pas sur `CREATE OR REPLACE` ni `ALTER TABLE`). Propriété `delta.enableVariantShredding` ; données existantes : `REORG TABLE t APPLY (SHRED VARIANT)`. Stats et data skipping sur variant : **DBR 18.1+** recommandé.
- Ne shredde pas les VARIANT à l'intérieur de tableaux ou de maps ; léger surcoût à l'écriture.
- Bonne pratique documentée : **extraire en colonnes typées** les champs très filtrés/joints (silver), garder le VARIANT pour le reste.

### 5. Fonctions IA dans un pipeline
**Deux familles**
| | `ai_query` (généraliste) | Fonctions spécialisées |
|---|---|---|
| Modèle | Celui que tu choisis : Foundation Model API hébergé, endpoint externe ou custom | Systèmes gérés par Databricks, pas de choix de modèle |
| Contrôle | Prompt, paramètres, sortie structurée | Une tâche, peu de paramètres |
| Facturation | Endpoint Model Serving appelé (+ compute de la requête) | Inférence serverless gérée (+ compute de la requête) |
| Conseil doc | Quand aucune fonction spécialisée ne convient | **À essayer en premier** |

**`ai_query(endpoint, request [, returnType, failOnError, modelParameters, responseFormat, files])`**
| Paramètre | À retenir |
|---|---|
| `endpoint` | Littéral STRING : endpoint Model Serving (`CAN QUERY` requis). Modèles hébergés : préfixe `databricks-` (ex. `databricks-meta-llama-3-3-70b-instruct`) ; la doc 2026 référence aussi `system.ai.<modèle>` |
| `request` | STRING (prompt) pour un modèle de fondation/externe ; colonne ou `struct(*)` pour un modèle custom |
| `returnType` | Optionnel depuis DBR 15.2 ; utile pour les modèles custom (`'FLOAT'`) |
| `failOnError` | Défaut `true`. `false` → STRUCT **`response`** + **`errorMessage`** (null si succès) ; une erreur hors endpoint fait quand même échouer la requête |
| `modelParameters` | `named_struct('max_tokens', 100, 'temperature', 0.0)` : **constant**, pas dépendant de la ligne ; `temperature` défaut 0.0 |
| `responseFormat` | Modèles **chat** seulement : DDL (`'STRUCT<...>'`) ou JSON `text` / `json_object` / `json_schema` → la réponse est une chaîne JSON à parser |
| `files` | Multimodal : `files => content` (binaire de `read_files`), images JPEG/PNG |

**Fonctions spécialisées** (les plus probables à l'examen)
| Fonction | Signature | Retour |
|---|---|---|
| `ai_analyze_sentiment` | `(content)` | `positive` / `negative` / `neutral` / `mixed` |
| `ai_classify` | `(content, labels [, options])` | v1.0 legacy : `labels` = `ARRAY('a','b')` (2 à 20) → STRING. v2.x : `labels` = chaîne JSON (2 à 500, avec descriptions, `multilabel`) → VARIANT `response`/`metadata`/`error_message` |
| `ai_extract` | `(content, labels ou schema [, options])` | v1.0 : `ARRAY('person','location')` → STRUCT. v2.x : schéma JSON (types, imbrication) → VARIANT |
| `ai_mask` | `(content, labels [, options])` | v1.0 (défaut) : STRING avec `[MASKED]`. v2.0 (Beta, `map('version','2.0')`) : classifieurs (`NAME`, `EMAIL_ADDRESS`…) → VARIANT |
| `ai_summarize` | `(content [, max_words])` | STRING, 50 mots par défaut (0 = sans limite) |
| `ai_translate` | `(content, to_lang)` | STRING |
| `ai_fix_grammar`, `ai_gen(prompt)`, `ai_similarity(a, b)` | — | STRING / score |
| `ai_parse_document` | `(content [, map('version','2.0')])` | Fichier **BINARY** (`read_files(..., format => 'binaryFile')`, PDF/images/DOCX/PPTX, ≤ 500 pages, ≤ 100 Mo, DBR 17.3+) → VARIANT, souvent suivi de `ai_extract` |
- Sans `version` : `ai_mask` tourne en **v1.0** ; `ai_classify` / `ai_extract` déduisent la version des types d'entrée (repli **v1.0**) : fixe `version` explicitement en production.

**Prérequis et bonnes pratiques batch**
- **Pas disponible sur un SQL warehouse Classic** (Pro ou Serverless, ou compute DBR 15.4 LTS+ ; passage annoncé à 17.3 LTS ; 18.2+ recommandé). Workspace dans une **région** supportant Model Serving.
- Utilisable en SQL, notebooks, **Lakeflow pipelines**, jobs et Structured Streaming. Les AI Functions gèrent **parallélisation, retries et scaling**.
- **Soumets tout le dataset en une seule requête** (découper en petits lots réduit le débit) ; choisis un modèle hébergé optimisé batch ; `failOnError => false` sur les gros volumes pour garder les succès et rejouer les erreurs.
- **Coût** : chaque ligne traitée = une inférence. Enrichis dans une **streaming table** (chaque ligne source traitée **une fois**). Une MV avec une fonction non déterministe dans le `SELECT` risque un **recalcul complet** à chaque refresh (la doc sur l'incrémental exclut les fonctions non déterministes ; cas précis d'`ai_query` à vérifier).
- Suivi des coûts : `system.billing.usage` (catégories `MODEL_SERVING` / `BATCH_INFERENCE` ou `AI_FUNCTIONS` selon la fonction).

```sql
CREATE OR REFRESH STREAMING TABLE silver_tickets_enriched AS
SELECT t.*,
  ai_analyze_sentiment(body) AS sentiment,
  ai_query('databricks-meta-llama-3-3-70b-instruct',
           concat('Return the product category of this ticket as one word: ', body),
           failOnError => false) AS category_raw          -- STRUCT<response, errorMessage>
FROM STREAM(bronze_tickets) t;
-- Aval : category_raw.response pour les succès, category_raw.errorMessage IS NOT NULL → table de rejeu
```

### 6. Expectations : warn, drop, fail, quarantaine
| Action | SQL | Python (`from pyspark import pipelines as dp`) | Ligne invalide | Métriques |
|---|---|---|---|---|
| **Warn** (défaut) | `CONSTRAINT c EXPECT (cond)` | `@dp.expect("c", "cond")` | Écrite | Oui |
| **Drop** | `... ON VIOLATION DROP ROW` | `@dp.expect_or_drop` | Supprimée avant écriture | Oui |
| **Fail** | `... ON VIOLATION FAIL UPDATE` | `@dp.expect_or_fail` | L'update échoue, **rollback atomique** | **Non** |
| Groupé | — (plusieurs `CONSTRAINT` séparées par des virgules) | `@dp.expect_all({...})`, `expect_all_or_drop`, `expect_all_or_fail` | Une action pour toutes | — |

- Supporté sur **streaming tables, materialized views et temporary views** d'un pipeline (et MV/ST standalone). **Pas sur les sinks**, ni avec `AUTO CDC FROM SNAPSHOT`, ni sur une table cible de flows `REPLACE WHERE`.
- Expression : SQL valide évaluée **par ligne** ; pas d'UDF Python custom, pas d'appel à un service externe, pas de sous-requête vers d'autres tables. Noms uniques par dataset.
- Fail : en mode **triggered**, les autres flows parallèles continuent ; en **continuous**, le flow et ses dépendants s'arrêtent.
- Contrôles **inter-lignes** (unicité de PK, nombre de lignes) → une **MV de validation** (`GROUP BY pk` → `EXPECT (num_entries = 1) ON VIOLATION FAIL UPDATE`). ⚠️ Elle **ne bloque pas** les autres tables du pipeline : pour bloquer l'aval, mets la validation dans un pipeline séparé et une dépendance de tâche dans un job.
- Règles réutilisables : table Delta `rules(name, constraint, tag)` + `get_rules(tag)` → `@dp.expect_all_or_drop(get_rules('validity'))` (Python uniquement).
- Écris des règles **NULL-safe** (`amount IS NOT NULL AND amount > 0`) : la doc ne précise pas comment une règle qui vaut NULL est comptée, et `NOT(NULL)` = NULL casse un flag de quarantaine.

**Quarantaine** (pattern documenté : une table, un flag, deux vues)
```python
rules = {"valid_id": "order_id IS NOT NULL", "valid_amount": "amount IS NOT NULL AND amount > 0"}
quarantine_rules = "NOT({0})".format(" AND ".join(rules.values()))

@dp.table(private=True, partition_cols=["is_quarantined"])
@dp.expect_all(rules)                                   # warn : tout est gardé, chaque règle est mesurée
def orders_quarantine():
    return spark.readStream.table("bronze_orders").withColumn("is_quarantined", F.expr(quarantine_rules))

@dp.temporary_view
def valid_orders():   return spark.read.table("orders_quarantine").filter("is_quarantined = false")

@dp.temporary_view
def invalid_orders(): return spark.read.table("orders_quarantine").filter("is_quarantined = true")
```
- Variante à deux tables : `expect_all_or_drop(rules)` sur la silver + une table qui lit la même source avec `where(quarantine_rules)` (deux lectures de la source).

**Métriques dans l'event log**
```sql
SELECT e.dataset, e.name, SUM(e.passed_records) AS passed, SUM(e.failed_records) AS failed
FROM (SELECT explode(from_json(details:flow_progress:data_quality:expectations,
        'array<struct<name:string, dataset:string, passed_records:int, failed_records:int>>')) AS e
      FROM event_log('<pipeline-id>') WHERE event_type = 'flow_progress')
GROUP BY ALL;
-- Lignes supprimées : details:flow_progress.data_quality.dropped_records
```
- L'event log se lit avec `event_log(pipeline_id)` ou en le **publiant dans UC** (réglage `event_log` du pipeline). Détails : fiche [04](04-monitoring-alerting.md).

**Expectations vs contraintes Delta**
| | Expectation (pipeline) | `CHECK` / `NOT NULL` Delta | `PRIMARY KEY` / `FOREIGN KEY` |
|---|---|---|---|
| Portée | Datasets Lakeflow | Toute écriture sur la table | Informative |
| Ligne invalide | Warn / drop / fail selon l'action | **Toute la transaction échoue** | Rien, jamais appliquée |
| Métriques | Event log | Non | — |
| Bonus | — | `ADD CONSTRAINT` vérifie l'existant | `RELY` : l'optimiseur peut supprimer un `DISTINCT` ou une jointure inutile (warehouse Pro/Serverless) ; résultats faux si la donnée viole la clé |

## Mind map
```mermaid
mindmap
  root((Data Manipulation))
    Fenetres
      Ranking sans frame
      ORDER BY donne RANGE
      ROWS lignes RANGE valeurs
      last_value piege
      QUALIFY apres fenetre
      Sessionisation lag sum
    Jointures
      Semi anti NOT EXISTS
      Broadcast sort merge
      AQE skew jointures
      RANGE_JOIN bin size
      As of QUALIFY
    Agregations
      ROLLUP CUBE GROUPING SETS
      grouping id sous total
      PIVOT UNPIVOT
      max_by derniere valeur
      transform filter aggregate
    VARIANT
      try_parse_json
      chemin sensible casse
      try_variant_get
      variant_explode LATERAL
      pas de GROUP BY
      shredding DBR 17.3
    Fonctions IA
      ai_query endpoint
      failOnError response errorMessage
      ai_classify ai_extract ai_mask
      pas de warehouse Classic
      streaming table une fois
    Expectations
      warn drop fail
      fail sans metriques
      quarantaine flag deux vues
      event log flow_progress
```

## Cheat codes
- **« ORDER BY dans OVER = RANGE caché »** : un cumul additionne les ex aequo ensemble ; pour ligne à ligne, écris `ROWS`.
- **« last_value regarde dans le rétro »** : sans `UNBOUNDED FOLLOWING`, il renvoie la ligne courante.
- **« Ranking = pas de frame »** : `row_number`, `rank`, `dense_rank` refusent `ROWS/RANGE`.
- **« Lag, flag, sum »** : la recette de sessionisation (écart > seuil → 1 → cumul = id de session).
- **« QUALIFY = HAVING des fenêtres »**.
- **« NOT IN + NULL = vide »** : préfère `LEFT ANTI` / `NOT EXISTS`.
- **« BETWEEN dans un ON → RANGE_JOIN »** ; **« Skew de join → AQE, skew de groupBy → salt »**.
- **« ROLLUP = escalier, CUBE = tout, GROUPING SETS = à la carte »** ; **grouping() = 1 → sous-total**.
- **« TFA » = Transform, Filter, Aggregate** : les tableaux sans `explode`.
- **« VARIANT : la casse compte, l'étoile non »** : chemins sensibles à la casse, `[*]` interdit.
- **« try_ = NULL au lieu de crash »** : `try_parse_json`, `try_variant_get`, `try_cast`.
- **« Absent = NULL, faux type = erreur »** pour `::` et `variant_get`.
- **« Variant ne se groupe pas »** : `GROUP BY`, `ORDER BY`, `DISTINCT`, partition, cluster → cast d'abord.
- **« Shred 17.3, skip 18.1 »** : versions du shredding et du data skipping sur variant.
- **« Spécialisée d'abord, ai_query ensuite »** ; **« Classic = pas d'IA »**.
- **« failOnError false → R & E »** : `response` et `errorMessage`.
- **« IA en ST : une ligne, une inférence »** ; **« Tout le dataset, une requête »**.
- **« W-D-F »** : Warn garde, Drop jette, Fail bloque (et Fail ne mesure rien).
- **« Quarantaine = 1 table, 1 flag, 2 vues »** avec `expect_all` (warn).
- **« CHECK = tout ou rien, PK = déco (sauf RELY pour l'optimiseur) »**.

## Pièges d'examen
**Fenêtres**
- Cumul avec `ORDER BY` seul sur des clés en double : les ex aequo reçoivent le **même** total (cadre `RANGE`).
- `last_value` sans cadre explicite pour « la dernière valeur » ; fenêtre dans `WHERE` (→ `QUALIFY`) ; `RANK` pour dédoublonner (garde les ex aequo).

**Jointures et agrégations**
- `NOT IN (SELECT ...)` sur une colonne nullable : 0 ligne → `LEFT ANTI` / `NOT EXISTS`.
- Hint `SKEW` : retiré, l'AQE gère le skew des **jointures** ; un `groupBy` skewé demande du salting.
- Broadcaster le côté préservé d'un `LEFT JOIN` : hint ignoré. Range join sur types différents (INT/BIGINT, DECIMAL d'échelles différentes) : pas d'optimisation.
- `coalesce(col, 'TOTAL')` après `ROLLUP` avec des NULL réels → `grouping()` ; `collect_list` supposé ordonné ; `aggregate(arr, 0, ...)` sur des DOUBLE → accumulateur INT, erreur.

**VARIANT**
- JSON en `STRING` + `regexp_extract`, ou `STRUCT` figé pour des formes changeantes : la réponse attendue est **VARIANT**.
- `payload:UserId` pour `userId` → **NULL silencieux** ; `payload:items[*]` → non supporté ; `payload:x IS NULL` pour un `null` JSON → faux (`is_variant_null`).
- `GROUP BY payload:country`, `CLUSTER BY (payload)`, `DISTINCT` : interdits → cast ou colonne typée.
- `parse_json` sur une source sale dans un pipeline : une ligne malformée fait échouer le batch → `try_parse_json` + expectation `payload IS NOT NULL`.
- Croire que le shredding réécrit l'existant : seulement les nouvelles écritures, sauf `REORG ... APPLY (SHRED VARIANT)`.

**Fonctions IA**
- UDF Python + `requests` au lieu d'`ai_query` (natif, gouverné, parallélisé, retries) ; `ai_query` sur warehouse **Classic** : indisponible.
- `modelParameters` calculés par ligne (doivent être constants) ; `responseFormat` sur un modèle non-chat ; lots manuels de 1 000 lignes (moins de débit).
- `ai_query` dans une MV qui recalcule tout l'historique : coût répété → streaming table.

**Expectations**
- `DROP ROW` quand il faut **conserver** les lignes (→ quarantaine) ; `FAIL UPDATE` pour un contrôle non bloquant (→ warn) ; chercher les métriques d'un `FAIL` (il n'y en a pas).
- Croire qu'une MV de validation en échec bloque les autres tables du pipeline ; expectation avec sous-requête vers une autre table ou UDF Python.
- `CHECK` Delta en espérant rejeter seulement la ligne fautive : toute la transaction échoue.

## Lab guidé
**Objectif (75–90 min, Databricks Free Edition, serverless)** : JSON brut → VARIANT → silver typée → fenêtres et sessionisation → agrégations multi-niveaux → range join → fonctions IA → pipeline avec expectations et quarantaine.
Prérequis : un notebook **SQL** sur serverless (ou le SQL editor, warehouse 2X-Small). Catalogue par défaut `workspace` (adapte si besoin). Free Edition : 1 pipeline actif par type, serverless uniquement.

**1. Setup (2 min)**
```sql
CREATE SCHEMA IF NOT EXISTS workspace.pro03;
USE workspace.pro03;
```

**2. JSON brut de formes variables (5 min)** — 10 000 événements, 20 utilisateurs, une pause de 45 min tous les 5 événements, 1 ligne sur 50 malformée.
```sql
CREATE OR REPLACE TABLE raw_events AS
WITH base AS (
  SELECT id, id % 20 AS uid, CAST(id DIV 20 AS INT) AS k FROM range(0, 10000)),
t AS (
  SELECT *, timestampadd(MINUTE, k*10 + (k DIV 5)*45, timestamp'2027-01-04 08:00:00') AS ts FROM base)
SELECT id,
  CASE
    WHEN id % 50 = 0 THEN '{"user": {"id": ' || uid || ', broken'
    WHEN id % 3 = 0 THEN format_string(
      '{"user":{"id":%d,"Country":"FR"},"type":"purchase","ts":"%s","amount":%.2f,"items":[{"sku":"A%d","qty":%d},{"sku":"B1","qty":1}],"coupon":null}',
      uid, CAST(ts AS STRING), (id % 97) * 1.5, id % 7, id % 4 + 1)
    ELSE format_string('{"user":{"id":%d},"type":"view","ts":"%s","page":"/p/%d"}', uid, CAST(ts AS STRING), id % 13)
  END AS raw
FROM t;
SELECT * FROM raw_events LIMIT 5;
```

**3. Parser : parse_json vs try_parse_json (5 min)**
```sql
SELECT count(parse_json(raw)) FROM raw_events;                 -- erreur MALFORMED_RECORD_IN_PARSING
CREATE OR REPLACE TABLE bronze_events AS
SELECT id, try_parse_json(raw) AS payload FROM raw_events;
SELECT count(*) AS total, count_if(payload IS NULL) AS malformed FROM bronze_events;
SELECT schema_of_variant_agg(payload) FROM bronze_events;
```
*Observation* : la 1re requête échoue ; ensuite `malformed = 200`. Le schéma agrégé montre `amount`, `items`, `page`, `coupon` (champs optionnels) et `user` avec `Country` et `id`.

**4. Chemins, casse, cast (10 min)**
```sql
SELECT payload:user.id::int            AS uid,
       payload:User.id::int            AS uid_wrong_case,   -- NULL : sensible à la casse
       payload:user.Country::string    AS country,
       payload:user.country::string    AS country_wrong,    -- NULL
       payload:items[0].sku::string    AS first_sku,
       variant_get(payload, '$.amount', 'double') AS amount,
       try_variant_get(payload, '$.type', 'int')  AS type_as_int,   -- NULL
       payload:coupon IS NULL          AS coupon_sql_null,          -- false sur les achats
       is_variant_null(payload:coupon) AS coupon_json_null          -- true sur les achats
FROM bronze_events WHERE payload IS NOT NULL LIMIT 6;
SELECT variant_get(payload, '$.type', 'int') FROM bronze_events WHERE payload IS NOT NULL;  -- INVALID_VARIANT_CAST
SELECT payload:type, count(*) FROM bronze_events GROUP BY payload:type;                     -- erreur : VARIANT non groupable
SELECT payload:type::string AS type, count(*) FROM bronze_events GROUP BY ALL;
```
*Observation* : colonnes `_wrong` à NULL ; `try_variant_get` renvoie NULL là où `variant_get` lève `INVALID_VARIANT_CAST` ; le `GROUP BY` sur VARIANT échoue, après cast : `view` = 6 533, `purchase` = 3 267 (hors 200 malformées).

**5. Exploser et silver typée (8 min)**
```sql
SELECT e.id, x.pos, x.key, x.value:sku::string AS sku, x.value:qty::int AS qty
FROM bronze_events e, LATERAL variant_explode(e.payload:items) AS x LIMIT 6;   -- key = NULL (tableau)

DROP TABLE IF EXISTS silver_events;
CREATE TABLE silver_events AS          -- CREATE TABLE (pas OR REPLACE) : active le shredding auto en DBR 17.3+
SELECT id,
       payload:user.id::int          AS user_id,
       payload:type::string          AS type,
       payload:ts::timestamp         AS ts,
       payload:amount::decimal(10,2) AS amount,
       payload:items                 AS items          -- reste en VARIANT
FROM bronze_events WHERE payload IS NOT NULL;
SHOW TBLPROPERTIES silver_events;
```
*Observation* : 2 lignes par achat dans l'explode. Dans les propriétés, cherche `delta.feature.variantType` et `delta.enableVariantShredding` (`CREATE TABLE` sur un runtime 17.3+ → shredding attendu à `true` ; avec `CREATE OR REPLACE`, il ne serait pas activé automatiquement ; s'il n'apparaît pas, note la version du runtime).

**6. Fenêtres : ROWS vs RANGE, last_value, QUALIFY (10 min)**
```sql
CREATE OR REPLACE TEMP VIEW ties AS
SELECT * FROM VALUES ('c1', 1, 10), ('c1', 2, 20), ('c1', 2, 30), ('c1', 3, 40) AS t(cust, ts, amount);
SELECT *, sum(amount) OVER (PARTITION BY cust ORDER BY ts)                                          AS default_range,
          sum(amount) OVER (PARTITION BY cust ORDER BY ts, amount ROWS UNBOUNDED PRECEDING)         AS rows_cum,
          last_value(amount) OVER (PARTITION BY cust ORDER BY ts)                                   AS last_wrong,
          last_value(amount) OVER (PARTITION BY cust ORDER BY ts
                                   ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)        AS last_ok
FROM ties;
SELECT * FROM silver_events QUALIFY row_number() OVER (PARTITION BY user_id ORDER BY ts DESC, id DESC) = 1;
```
*Observation* : `default_range` = 10, 60, 60, 100 ; `rows_cum` = 10, 30, 60, 100 ; `last_wrong` suit la ligne (ou le dernier ex aequo), `last_ok` = 40 partout. Le `QUALIFY` renvoie 20 lignes.

**7. Sessionisation (8 min)**
```sql
CREATE OR REPLACE TABLE sessions AS
WITH f AS (
  SELECT *, CASE WHEN ts - lag(ts) OVER (PARTITION BY user_id ORDER BY ts) <= INTERVAL 30 MINUTES THEN 0 ELSE 1 END AS new_session
  FROM silver_events)
SELECT *, sum(new_session) OVER (PARTITION BY user_id ORDER BY ts ROWS UNBOUNDED PRECEDING) AS session_id FROM f;
SELECT user_id, max(session_id) AS n_sessions, round(count(*) / max(session_id), 1) AS events_per_session
FROM sessions GROUP BY user_id ORDER BY user_id LIMIT 5;
SELECT user_id, session_window.start, count(*) AS n
FROM silver_events GROUP BY user_id, session_window(ts, '30 minutes') ORDER BY 1, 2 LIMIT 5;
```
*Observation* : ~100 sessions par utilisateur, ~5 événements chacune (un peu moins là où une ligne malformée a été retirée) ; `session_window` donne les mêmes coupures.

**8. Agrégations multi-niveaux et ordre supérieur (8 min)**
```sql
SELECT type, user_id % 2 AS grp, grouping(type) AS g_type, grouping_id() AS gid, count(*) AS n, sum(amount) AS revenue
FROM silver_events GROUP BY ROLLUP(type, user_id % 2) ORDER BY gid, type;

SELECT * FROM (SELECT user_id, type, id FROM silver_events)
PIVOT (count(id) FOR type IN ('view' AS views, 'purchase' AS purchases)) ORDER BY user_id LIMIT 5;

SELECT id, items,
       aggregate(transform(CAST(items AS ARRAY<STRUCT<sku STRING, qty INT>>), i -> i.qty), 0, (acc, q) -> acc + q) AS total_qty,
       exists(CAST(items AS ARRAY<STRUCT<sku STRING, qty INT>>), i -> i.sku = 'B1') AS has_b1
FROM silver_events WHERE items IS NOT NULL LIMIT 5;

SELECT user_id, max_by(type, ts) AS last_type FROM silver_events GROUP BY user_id LIMIT 5;
```
*Observation* : `gid = 0` (détail), `1` (sous-total par type), `3` (total général) ; le cast VARIANT → `ARRAY<STRUCT>` permet `transform`/`aggregate` ; `total_qty = qty + 1`.

**9. Range join et plan (7 min)**
```sql
CREATE OR REPLACE TABLE promos AS
SELECT * FROM VALUES ('WINTER', timestamp'2027-01-04 08:00:00', timestamp'2027-01-06 00:00:00'),
                     ('FLASH',  timestamp'2027-01-07 12:00:00', timestamp'2027-01-07 18:00:00') AS t(code, start_ts, end_ts);
EXPLAIN FORMATTED
SELECT /*+ RANGE_JOIN(p, 3600) */ e.id, p.code
FROM silver_events e JOIN promos p ON e.ts >= p.start_ts AND e.ts < p.end_ts;
SELECT p.code, count(*) FROM silver_events e JOIN promos p ON e.ts >= p.start_ts AND e.ts < p.end_ts GROUP BY ALL;
SELECT count(*) FROM silver_events e LEFT ANTI JOIN promos p ON e.ts >= p.start_ts AND e.ts < p.end_ts;
```
*Observation* : cherche `RangeJoin` (ou un `BroadcastNestedLoopJoin` si la table est si petite que le broadcast l'emporte : sur de vraies volumétries, c'est la différence entre minutes et heures). L'anti join compte les événements hors promo. Ouvre le **query profile** de la requête pour voir la stratégie choisie.

**10. Fonctions IA (8 min)** — Free Edition : Model Serving existe avec des limites (nombre d'endpoints, pas de GPU, pas de provisioned throughput, certains modèles absents) ; la disponibilité des Foundation Model APIs et des AI Functions n'y est **pas documentée** (à vérifier). Va dans **Serving** : si un endpoint `databricks-...` pay-per-token apparaît, lance :
```sql
CREATE OR REPLACE TEMP VIEW tickets AS SELECT * FROM VALUES
  (1, 'The app crashes every time I pay, I want a refund now!'),
  (2, 'Love the new dashboard, great job.'),
  (3, 'Where can I change my billing address?') AS t(id, body);
SELECT id, ai_analyze_sentiment(body) AS sentiment,
       ai_classify(body, ARRAY('bug', 'billing', 'feedback')) AS label_v1,
       ai_mask(body, ARRAY('person', 'email')) AS masked,
       ai_query('databricks-meta-llama-3-3-70b-instruct',            -- remplace par un endpoint de ta page Serving
                'Answer with one word, the product area: ' || body, failOnError => false) AS r
FROM tickets;
```
*Observation attendue* : `negative` / `positive` / `neutral` ; `label_v1` est une STRING (`bug`, `feedback`, `billing`) ; `r` est un STRUCT `{response, errorMessage}` avec `errorMessage = null`. Si l'endpoint n'existe pas, l'erreur porte sur l'endpoint : c'est attendu, note-le et passe à l'étape 11.

**11. Pipeline avec expectations et quarantaine (15 min)** — *Jobs & Pipelines* → *Create ETL pipeline* → catalogue `workspace`, schéma `pro03`, fichier Python :
```python
from pyspark import pipelines as dp
from pyspark.sql import functions as F

rules = {"valid_user": "user_id IS NOT NULL",
         "valid_amount": "type <> 'purchase' OR (amount IS NOT NULL AND amount > 0)"}

@dp.table(comment="bronze → typé")
@dp.expect_or_drop("parsable", "payload IS NOT NULL")
def events_typed():
    return (spark.readStream.table("workspace.pro03.raw_events")
            .select("id", F.expr("try_parse_json(raw)").alias("payload"))
            .select("id", "payload",
                    F.expr("payload:user.id::int").alias("user_id"),
                    F.expr("payload:type::string").alias("type"),
                    F.expr("payload:amount::decimal(10,2)").alias("amount")))

@dp.table(private=True, partition_cols=["is_quarantined"])
@dp.expect_all(rules)
def events_flagged():
    return spark.readStream.table("events_typed").withColumn(
        "is_quarantined", F.expr("NOT({})".format(" AND ".join(rules.values()))))

@dp.materialized_view
def events_valid():   return spark.read.table("events_flagged").filter("is_quarantined = false")

@dp.materialized_view
def events_invalid(): return spark.read.table("events_flagged").filter("is_quarantined = true")
```
Lance l'update, puis : `INSERT INTO raw_events VALUES (20000, '{"user":{"id":1},"type":"purchase","ts":"2027-01-10 10:00:00","amount":-5}')` et relance.
*Observation* : dans l'onglet de `events_typed`, `parsable` montre **200 lignes supprimées** ; `valid_amount` compte **34 échecs** (achats à montant 0, id multiple de 291), visibles dans `events_invalid` ; au 2e update, +1 échec pour la ligne à -5. Dans le SQL editor :
```sql
SELECT details:flow_progress.data_quality FROM event_log('<pipeline-id>')
WHERE event_type = 'flow_progress' AND details:flow_progress.data_quality IS NOT NULL;
```
**Bonus fail** : remplace `@dp.expect_or_drop("parsable", ...)` par `@dp.expect_or_fail` et relance en **full refresh** → l'update échoue (rollback), **aucune** métrique pour cette règle.

**12. Nettoyage (1 min)** : supprime le pipeline, puis `DROP SCHEMA workspace.pro03 CASCADE;`

## Questions d'entraînement

**Q1.** *(Objectif : advanced transformations — window functions)* Table `t(cust, ts, amount)` contains `('c1', 1, 10), ('c1', 2, 20), ('c1', 2, 30), ('c1', 3, 40)`. What does this query return in `running`, ordered by `ts`?
```sql
SELECT *, SUM(amount) OVER (PARTITION BY cust ORDER BY ts) AS running FROM t;
```
- A. `10, 30, 60, 100`
- B. `10, 60, 60, 100`
- C. `100, 100, 100, 100`
- D. An error, because a frame clause is required with `ORDER BY`

<details><summary>Réponse</summary>

**B.** Avec un `ORDER BY` et sans cadre explicite, le cadre est `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` : les deux lignes `ts = 2` sont des pairs et sont additionnées ensemble (10 + 20 + 30 = 60 pour chacune).
- A : c'est le résultat avec `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` (et un départage de l'ordre).
- C : ce serait le résultat sans `ORDER BY` (cadre = toute la partition).
- D : le cadre est optionnel ; il a une valeur par défaut.
</details>

**Q2.** *(Objectif : advanced transformations — joins)* A daily job joins 3 billion network events with a 200,000-row table of IP ranges using `ON e.ip_num >= r.start_ip AND e.ip_num <= r.end_ip`. The query profile shows a nested loop join that runs for hours. Both columns are `BIGINT`. What is the most effective fix on Databricks?
- A. Add the hint `/*+ SKEW('events', 'ip_num') */`
- B. Add the hint `/*+ RANGE_JOIN(r, <bin_size>) */` with a bin size based on the typical range length
- C. Increase `spark.sql.shuffle.partitions` to 10,000
- D. Rewrite it as `CROSS JOIN` followed by `WHERE e.ip_num BETWEEN r.start_ip AND r.end_ip`

<details><summary>Réponse</summary>

**B.** C'est une jointure « point dans intervalle » sur des colonnes de même type : la range join optimization de Databricks (hint `RANGE_JOIN` ou détection automatique en Databricks SQL) bine les intervalles et évite le nested loop. Le bin size se choisit d'après la longueur typique des intervalles.
- A : le hint de skew est retiré (l'AQE gère le skew des équi-jointures) et le problème n'est pas un skew mais un prédicat non-équi.
- C : plus de partitions ne change pas l'algorithme quadratique.
- D : un produit cartésien filtré est exactement le plan lent actuel.
</details>

**Q3.** *(Objectif : advanced transformations — aggregations)* A report uses `GROUP BY ROLLUP(region, product)`. Some sales rows genuinely have `region = NULL` (unknown region). The BI tool must label subtotal rows as `'ALL REGIONS'` without mislabeling the unknown-region rows. What should you use?
- A. `coalesce(region, 'ALL REGIONS')`
- B. `CASE WHEN grouping(region) = 1 THEN 'ALL REGIONS' ELSE region END`
- C. Replace `ROLLUP` with `CUBE`
- D. `HAVING region IS NOT NULL`

<details><summary>Réponse</summary>

**B.** `grouping(region)` vaut 1 seulement quand `region` est agrégée (ligne de sous-total ou de total) ; un vrai NULL de la donnée donne 0.
- A : `coalesce` étiquette aussi les vraies lignes `region = NULL` comme sous-totaux.
- C : `CUBE` ajoute des combinaisons mais ne résout pas l'ambiguïté des NULL.
- D : supprime à la fois les sous-totaux et les régions inconnues.
</details>

**Q4.** *(Objectif : advanced transformations — higher-order functions)* What does this return?
```sql
SELECT aggregate(transform(filter(array(1, 2, 3), x -> x > 1), x -> x * 10), 0, (acc, x) -> acc + x);
```
- A. `60`
- B. `50`
- C. `[20, 30]`
- D. `5`

<details><summary>Réponse</summary>

**B.** `filter` garde `[2, 3]`, `transform` donne `[20, 30]`, `aggregate` réduit à partir de 0 : 0 + 20 + 30 = 50.
- A : ce serait sans le `filter` (10 + 20 + 30).
- C : c'est le résultat intermédiaire avant `aggregate`.
- D : c'est la somme de `[2, 3]` sans le `transform`.
</details>

**Q5.** *(Objectif : VARIANT)* Column `payload` is `VARIANT` and holds `{"customer": {"Id": 42}}`. Which query returns `42`?
- A. `SELECT payload:customer.id::int FROM t`
- B. `SELECT payload:Customer.Id::int FROM t`
- C. `SELECT payload:customer.Id::int FROM t`
- D. `SELECT payload:customer[*].Id::int FROM t`

<details><summary>Réponse</summary>

**C.** Les chemins sur VARIANT sont **sensibles à la casse** : il faut `customer` puis `Id`, exactement comme dans le JSON.
- A : `id` ≠ `Id` → chemin introuvable → NULL (sans erreur).
- B : `Customer` ≠ `customer` → NULL.
- D : `[*]` n'est pas supporté sur VARIANT (et `customer` n'est pas un tableau).
</details>

**Q6.** *(Objectif : VARIANT)* A query fails on a table where `payload` is `VARIANT`:
```sql
SELECT payload:device.os AS os, count(*) FROM silver.events GROUP BY payload:device.os;
```
What is the correct fix?
- A. Re-create the column with `try_parse_json` instead of `parse_json`
- B. Cast the extracted value, e.g. `payload:device.os::string`, and group by that typed expression
- C. Enable `delta.enableVariantShredding` on the table
- D. Replace the path with `schema_of_variant(payload)`

<details><summary>Réponse</summary>

**B.** Une valeur VARIANT ne peut pas être utilisée dans `GROUP BY` (ni `ORDER BY`, `DISTINCT`, opérateurs ensemblistes) ; il faut la caster en type SQL avant de grouper.
- A : `try_parse_json` change le comportement sur JSON invalide, pas le type du résultat (toujours VARIANT).
- C : le shredding améliore les performances de lecture mais ne lève pas la restriction de type.
- D : `schema_of_variant` renvoie une description du schéma, pas la valeur à grouper.
</details>

**Q7.** *(Objectif : AI functions)* An engineer runs:
```sql
SELECT id, ai_query('databricks-meta-llama-3-3-70b-instruct',
                    'Classify the intent of: ' || body, failOnError => false) AS r
FROM silver.tickets;
```
For a few rows, the model endpoint returns an error. What happens?
- A. The whole query fails on the first endpoint error
- B. Failed rows return `NULL` in `r`, with no way to know why
- C. `r` is a STRUCT; failed rows have `r.response = NULL` and a non-null `r.errorMessage`, successful rows have `r.errorMessage = NULL`
- D. Databricks retries the failed rows indefinitely until they succeed

<details><summary>Réponse</summary>

**C.** Avec `failOnError => false`, `ai_query` renvoie un STRUCT `response` + `errorMessage` : on filtre `r.errorMessage IS NOT NULL` pour isoler et rejouer les lignes en erreur, les succès sont conservés.
- A : c'est le comportement par défaut (`failOnError => true`).
- B : l'erreur est exposée dans `errorMessage`, ce n'est pas un NULL muet.
- D : les AI Functions gèrent des retries, mais pas à l'infini ; les erreurs persistantes sont rendues par ligne.
</details>

**Q8.** *(Objectif : AI functions)* A Lakeflow pipeline must add a sentiment label to 80 million historical support tickets and then to about 50,000 new tickets per day, with minimal inference cost. Which design is best?
- A. A materialized view over the full ticket table that calls `ai_analyze_sentiment(body)`, refreshed hourly
- B. A streaming table reading `STREAM(bronze_tickets)` that calls `ai_analyze_sentiment(body)`
- C. A Python UDF that calls the model endpoint with `requests` for each row
- D. A notebook loop that sends the tickets to `ai_query` in batches of 1,000 rows

<details><summary>Réponse</summary>

**B.** Une streaming table traite chaque ligne source **une seule fois** : l'historique est classé une fois, puis seuls les nouveaux tickets sont inférés. La fonction spécialisée est le premier choix recommandé quand elle couvre la tâche.
- A : une fonction non déterministe dans le `SELECT` d'une MV empêche le refresh incrémental → risque de ré-inférer tout l'historique à chaque refresh.
- C : contourne la gouvernance, la parallélisation et les retries gérés des AI Functions.
- D : la doc recommande de soumettre tout le dataset dans une seule requête ; le découpage manuel réduit le débit.
</details>

**Q9.** *(Objectif : expectations)* A pipeline defines:
```python
@dp.table
@dp.expect("valid_email", "email IS NOT NULL")
@dp.expect_or_drop("valid_amount", "amount > 0")
@dp.expect_or_fail("valid_id", "id IS NOT NULL")
def silver_payments():
    return spark.readStream.table("bronze_payments")
```
A micro-batch contains: row 1 `(id=1, email=NULL, amount=10)`, row 2 `(id=2, email='a@x.io', amount=-5)`, row 3 `(id=3, email='b@x.io', amount=7)`. What is written to `silver_payments`?
- A. Row 3 only
- B. Rows 1 and 3; the event log records one `valid_email` failure and one dropped row
- C. Nothing; the update fails
- D. Rows 1, 2 and 3, all flagged in the event log

<details><summary>Réponse</summary>

**B.** `valid_email` est en warn (défaut) : la ligne 1 est écrite et la violation comptée. `valid_amount` supprime la ligne 2. `valid_id` est respectée par toutes les lignes, donc pas d'échec.
- A : warn ne supprime pas la ligne 1.
- C : `expect_or_fail` ne se déclenche que si `id` est NULL, ce qui n'arrive pas.
- D : `expect_or_drop` retire la ligne 2 de la cible.
</details>

**Q10.** *(Objectif : expectations — quarantine)* Requirements: invalid orders must not reach downstream consumers, must be retained for investigation, every rule's pass/fail counts must appear in the event log, and the source should be read once. What should you implement?
- A. `@dp.expect_all_or_drop(rules)` on the silver table only
- B. `@dp.expect_all_or_fail(rules)` on the silver table
- C. One table with `@dp.expect_all(rules)` and an `is_quarantined = NOT(rules)` column, plus valid and invalid views filtering on the flag
- D. A Delta `CHECK` constraint on the silver table for each rule

<details><summary>Réponse</summary>

**C.** C'est le pattern de quarantaine documenté : `expect_all` (warn) garde toutes les lignes et mesure chaque règle, le flag sépare les lignes valides et invalides en aval, avec une seule lecture de la source.
- A : les lignes invalides sont perdues (seulement comptées).
- B : la première ligne invalide fait échouer l'update, sans métriques.
- D : une violation de `CHECK` fait échouer toute la transaction, sans conservation des lignes ni métriques.
</details>

## Auto-test
1. Raw JSON payloads have changing shapes. You need efficient storage and fast field extraction without a fixed schema, and some payloads are malformed. What do you do?
<details><summary>Réponse</summary>Colonne VARIANT avec <code>try_parse_json</code> (NULL au lieu d'une erreur sur le JSON invalide, que l'on peut écarter avec une expectation), puis extraction avec <code>payload:field::type</code> ou <code>variant_get</code> ; les champs très filtrés sont extraits en colonnes typées.</details>

2. Invalid rows must be removed from the silver output but kept for investigation. How?
<details><summary>Réponse</summary>Pattern quarantaine : une table avec <code>@dp.expect_all(rules)</code> et une colonne <code>is_quarantined = NOT(règles)</code>, puis des vues valides et invalides filtrées sur ce flag (variante : <code>expect_all_or_drop</code> sur la silver + une seconde table filtrée sur <code>NOT(règles)</code>).</details>

3. Which expectation action records no data-quality metrics in the event log, and why?
<details><summary>Réponse</summary><code>ON VIOLATION FAIL UPDATE</code> / <code>expect_or_fail</code> : l'update échoue et la transaction est annulée atomiquement, donc aucune métrique n'est enregistrée.</details>

4. A pipeline must classify support tickets with an LLM without failing on a single bad response. Which function and option, and how do you find the failed rows?
<details><summary>Réponse</summary><code>ai_query(endpoint, prompt, failOnError => false)</code> : renvoie un STRUCT <code>response</code> + <code>errorMessage</code> ; les lignes en échec ont <code>errorMessage IS NOT NULL</code>. Si une fonction spécialisée convient (<code>ai_classify</code>), elle est à privilégier.</details>

5. How do you keep only the latest record per order_id in a single SQL statement, deterministically?
<details><summary>Réponse</summary><code>QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY updated_at DESC, &lt;clé de départage&gt; DESC) = 1</code>. <code>RANK</code> garderait plusieurs lignes en cas d'ex aequo.</details>

## Sources
- Guide officiel : https://www.databricks.com/learn/certification/data-engineer-professional (objectifs section 3, question d'exemple VARIANT)
- Fenêtres : https://spark.apache.org/docs/latest/sql-ref-syntax-qry-select-window.html (cadres, `IGNORE NULLS`) · https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.Window.html · https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-window-functions (ranking sans cadre)
- Jointures : https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-hints (hints, priorité) · https://docs.databricks.com/aws/en/optimizations/range-join (range join, bin size, auto en DBSQL) · https://docs.databricks.com/aws/en/archive/legacy/skew-join (hint `SKEW` retiré)
- Agrégations / MV : https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-unpivot · https://docs.databricks.com/aws/en/ldp/incremental-refresh (fonctions non déterministes, QUALIFY, fenêtres)
- VARIANT :
  - https://docs.databricks.com/aws/en/semi-structured/variant · https://docs.databricks.com/aws/en/semi-structured/variant-json-diff (casse, `[*]`, NULL)
  - https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-json-path-expression (`:`, `::`, `[*]` non supporté sur VARIANT)
  - https://docs.databricks.com/aws/en/sql/language-manual/data-types/variant-type · https://docs.databricks.com/aws/en/tables/features/variant (limites, 128 Mio)
  - https://docs.databricks.com/aws/en/tables/features/variant-shredding (DBR 17.3 / 18.1, `REORG`) · https://docs.databricks.com/aws/en/ingestion/variant (`singleVariantColumn`)
  - Fonctions : https://docs.databricks.com/aws/en/sql/language-manual/functions/parse_json · `.../try_parse_json` · `.../variant_get` · `.../variant_explode`
- Fonctions IA :
  - https://docs.databricks.com/aws/en/sql/language-manual/functions/ai_query (signature, `failOnError`, `responseFormat`, prérequis)
  - https://docs.databricks.com/aws/en/large-language-models/ai-query (batch, nommage) · https://docs.databricks.com/aws/en/large-language-models/ai-functions (liste, facturation, Lakeflow)
  - https://docs.databricks.com/aws/en/sql/language-manual/functions/ai_classify · `.../ai_extract` · `.../ai_mask` · `.../ai_summarize` · `.../ai_analyze_sentiment` · `.../ai_translate` · `.../ai_gen` · `.../ai_parse_document`
- Expectations : https://docs.databricks.com/aws/en/ldp/expectations · https://docs.databricks.com/aws/en/ldp/expectation-patterns (quarantaine, PK, règles stockées) · https://docs.databricks.com/aws/en/ldp/monitor-event-logs (métriques, `dropped_records`)
- Contraintes : https://docs.databricks.com/aws/en/sql/user/queries/query-optimization-constraints (`RELY`)
- Free Edition : https://docs.databricks.com/aws/en/getting-started/free-edition-limitations
