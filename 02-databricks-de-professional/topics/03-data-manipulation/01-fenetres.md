# Les fonctions de fenêtre — Databricks DE Professional
> Fiche détaillée du sujet « Fenêtres » de la mind map de [03 — Data Manipulation](../03-data-manipulation.md). Section(s) du guide officiel : **Section 3 — Data Manipulation** (« Apply advanced data transformations, including window functions, joins, and aggregations, using Spark SQL and PySpark to process large datasets »).

## L'essentiel en 5 lignes
- **Principe** : une fenêtre calcule sur des lignes voisines sans les fusionner ; le **cadre** (quelles lignes entrent dans le calcul) décide du résultat.
- Le **ranking** (`row_number`, `rank`, `dense_rank`, `ntile`…) exige un `ORDER BY` et refuse toute clause de cadre `ROWS` / `RANGE`.
- Cadre implicite : sans `ORDER BY`, toute la partition ; avec `ORDER BY`, `RANGE … CURRENT ROW`, donc les ex aequo sont cumulés ensemble.
- `ROWS` compte des lignes physiques, `RANGE` compare des valeurs ; `last_value` sans cadre complet renvoie la ligne courante (ou le dernier ex aequo, cadre `RANGE`).
- `QUALIFY` filtre après le calcul des fenêtres ; sessionisation = `lag` → flag → somme cumulée en `ROWS`, ou `session_window`.

## Rappel : anatomie d'une fenêtre
```sql
fonction(args) [IGNORE NULLS | RESPECT NULLS]
OVER ( [PARTITION BY expr, ...]
       [ORDER BY expr [ASC|DESC] [NULLS FIRST|LAST], ...]
       [ {ROWS | RANGE} { frame_start | BETWEEN frame_start AND frame_end } ] )
-- frame_start : UNBOUNDED PRECEDING | n PRECEDING | CURRENT ROW | n FOLLOWING
-- frame_end   : n PRECEDING | CURRENT ROW | n FOLLOWING | UNBOUNDED FOLLOWING
```
- Sans `PARTITION BY`, la partition contient **toutes les lignes** : tout part sur **une seule tâche** (Spark journalise « No Partition Defined for Window operation! Moving all data to a single partition »). À proscrire sur gros volume.
- Alias historiques : `DISTRIBUTE BY` = `PARTITION BY`, `SORT BY` = `ORDER BY` ; `CLUSTER BY` = `PARTITION BY` seulement sans `ORDER BY`.
- Un agrégat utilisé comme fenêtre **ne doit pas** porter de clause `FILTER`.
- Si l'on ne donne qu'un `frame_start` (`ROWS UNBOUNDED PRECEDING`), le cadre s'arrête à `CURRENT ROW`.
- Fenêtre nommée réutilisable :
```sql
SELECT ts, amount,
       sum(amount) OVER w AS running,
       avg(amount) OVER w AS running_avg
FROM silver.orders
WINDOW w AS (PARTITION BY customer_id ORDER BY ts ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW);
```

| Famille | Fonctions | `ORDER BY` | Cadre |
|---|---|---|---|
| Ranking | `row_number`, `rank`, `dense_rank`, `percent_rank`, `ntile(n)` | **Obligatoire** | **Interdit** |
| Analytiques | `lag`, `lead`, `first_value`, `last_value`, `nth_value`, `cume_dist` | Selon la fonction | Pris en compte pour `first/last/nth_value` |
| Agrégats | `sum`, `avg`, `count`, `min`, `max`, `max_by`, `collect_list`… | Optionnel | Oui |

## Les fonctions de classement refusent le cadre
### Différences entre les fonctions
Données `score` triées décroissant : 100, 90, 90, 80.

| Fonction | Résultat | Usage type |
|---|---|---|
| `row_number()` | 1, 2, 3, 4 | Dédoublonnage (une seule ligne par clé) |
| `rank()` | 1, 2, 2, **4** | Classement « olympique » (trous après ex aequo) |
| `dense_rank()` | 1, 2, 2, **3** | Top-N « par valeur » sans trou |
| `percent_rank()` | 0, 1/3, 1/3, 1 | `(rank - 1) / (n - 1)` |
| `ntile(2)` | 1, 1, 2, 2 | Découpage en n seaux de taille quasi égale |
| `cume_dist()` | 0.25, 0.75, 0.75, 1 | Part des lignes `<=` la ligne courante (analytique) |

### Règles
- `ROW_NUMBER() OVER (PARTITION BY k ORDER BY ts DESC ROWS BETWEEN ...)` lève une erreur d'analyse : le cadre est interdit pour le ranking (doc Databricks des fonctions de fenêtre).
- `row_number` est **non déterministe** si la clé de tri a des ex aequo : ajoute une **clé de départage** (`ORDER BY updated_at DESC, ingest_id DESC`). C'est critique en production (re-run = autre résultat).
- Dédoublonner avec `rank` garde **plusieurs** lignes en cas d'ex aequo : la réponse attendue est `row_number`.
- Top-N par groupe « en incluant les ex aequo » → `dense_rank() <= N` ; « exactement N lignes » → `row_number() <= N`.

```python
from pyspark.sql import Window, functions as F
w = Window.partitionBy("order_id").orderBy(F.col("updated_at").desc(), F.col("ingest_id").desc())
latest = (df.withColumn("rn", F.row_number().over(w))
            .filter("rn = 1").drop("rn"))
```

## Le cadre implicite : ORDER BY ajoute un RANGE
### Le cadre implicite

| `OVER (...)` | Cadre implicite (SQL et PySpark) | Effet d'un `sum(x)` |
|---|---|---|
| `PARTITION BY k` seul | Toute la partition (`ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`) | Total de la partition sur chaque ligne |
| `PARTITION BY k ORDER BY ts` | `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` | Cumul, **ex aequo additionnés ensemble** |

La référence PySpark `Window` le dit explicitement : sans ordre, *unbounded frame* (`rowFrame`, `unboundedPreceding`, `unboundedFollowing`) ; avec ordre, *growing frame* (`rangeFrame`, `unboundedPreceding`, `currentRow`).

### Démonstration
```sql
CREATE OR REPLACE TEMP VIEW ties AS
SELECT * FROM VALUES ('c1', 1, 10), ('c1', 2, 20), ('c1', 2, 30), ('c1', 3, 40) AS t(cust, ts, amount);

SELECT *,
  sum(amount) OVER (PARTITION BY cust)                                    AS total,       -- 100 partout
  sum(amount) OVER (PARTITION BY cust ORDER BY ts)                        AS cum_range,   -- 10, 60, 60, 100
  sum(amount) OVER (PARTITION BY cust ORDER BY ts, amount
                    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)     AS cum_rows     -- 10, 30, 60, 100
FROM ties;
```
- La doc Databricks illustre le même phénomène : deux salariés à 23 000 reçoivent **le même** total cumulé en `RANGE`, des totaux distincts en `ROWS`.
- Pour un cumul ligne à ligne **reproductible** : `ROWS` **et** un tri sans ex aequo. `ROWS` seul sur une clé avec ex aequo donne un résultat correct en somme finale mais un ordre intermédiaire arbitraire.

## ROWS compte des lignes, RANGE compare des valeurs
### ROWS
- Offsets en **nombre de lignes** : `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` = moyenne mobile sur **7 lignes**, quelle que soit la distance temporelle (attention aux trous dans les données : 7 lignes ≠ 7 jours).

### RANGE
- Offsets **ajoutés / soustraits à la valeur** de l'unique expression de tri ; toutes les lignes ex aequo sont dans le cadre.
- Contraintes documentées :
  - `ORDER BY` obligatoire, sinon `DATATYPE_MISMATCH.RANGE_FRAME_WITHOUT_ORDER` ;
  - **exactement une** expression de tri, sinon `DATATYPE_MISMATCH.RANGE_FRAME_MULTI_ORDER` ;
  - offsets **littéraux positifs** d'un type additionnable à la clé, de même type au début et à la fin (sinon `RANGE_FRAME_INVALID_TYPE`).
- Clé numérique : `RANGE BETWEEN 5000 PRECEDING AND 5000 FOLLOWING` (exemple de la doc : salaires à ±5 000).
- Clé `DATE` / `TIMESTAMP` : offsets en `INTERVAL`.

```sql
-- Moyenne mobile sur 7 jours calendaires (fenêtre temporelle, robuste aux trous)
SELECT sensor_id, ts, value,
       avg(value) OVER (PARTITION BY sensor_id ORDER BY ts
                        RANGE BETWEEN INTERVAL 7 DAYS PRECEDING AND CURRENT ROW) AS avg_7d,
       avg(value) OVER (PARTITION BY sensor_id ORDER BY ts
                        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)                AS avg_7_rows
FROM silver.readings;
```
```python
# PySpark : rangeBetween travaille sur une clé numérique -> timestamp converti en secondes
w_time = (Window.partitionBy("sensor_id")
                .orderBy(F.col("ts").cast("long"))
                .rangeBetween(-7 * 86400, 0))
w_rows = Window.partitionBy("sensor_id").orderBy("ts").rowsBetween(-6, Window.currentRow)
df = (df.withColumn("avg_7d", F.avg("value").over(w_time))
        .withColumn("avg_7_rows", F.avg("value").over(w_rows)))
```
- `rowsBetween(start, end)` et `rangeBetween(start, end)` sont **inclusifs** aux deux bornes ; constantes `Window.unboundedPreceding`, `Window.unboundedFollowing`, `Window.currentRow` (= 0).

### Autres besoins classiques

| Besoin | SQL |
|---|---|
| Part du total | `x / sum(x) OVER (PARTITION BY k)` |
| Écart avec la ligne précédente | `x - lag(x) OVER (PARTITION BY k ORDER BY ts)` |
| Valeur suivante | `lead(x, 1, 0) OVER (...)` (3e argument = défaut si hors partition) |
| Forward-fill | `last_value(x) IGNORE NULLS OVER (PARTITION BY k ORDER BY ts ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)` |
| Back-fill | `first_value(x) IGNORE NULLS OVER (PARTITION BY k ORDER BY ts ROWS BETWEEN CURRENT ROW AND UNBOUNDED FOLLOWING)` |
| 2e meilleure vente | `nth_value(sku, 2) OVER (PARTITION BY cat ORDER BY sales DESC ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)` |

- `IGNORE NULLS` est accepté par `lag`, `lead`, `nth_value`, `first_value`, `last_value` (référence Spark). Pour `last_value`, la doc Databricks donne aussi la forme `last_value(expr, true)` (2e argument `ignoreNull`, défaut `false`) ; défaut `RESPECT NULLS`. `last_value` / `first_value` sont documentées **non déterministes** (elles dépendent de l'ordre des lignes).

## Le piège de last_value
```sql
SELECT *,
  last_value(amount) OVER (PARTITION BY cust ORDER BY ts)                         AS last_wrong,
  last_value(amount) OVER (PARTITION BY cust ORDER BY ts
                           ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS last_ok,
  first_value(amount) OVER (PARTITION BY cust ORDER BY ts DESC)                    AS last_alt
FROM ties;
-- last_wrong : 10, puis le dernier ex aequo de ts=2 (même valeur pour les 2 lignes), puis 40
-- last_ok    : 40 partout ; last_alt : 40 partout (first_value n'a pas le problème)
```
- Cause : le cadre implicite s'arrête à `CURRENT ROW` (et à ses pairs en `RANGE`), donc « la dernière ligne du cadre » est la ligne courante.
- Trois corrections équivalentes : cadre `UNBOUNDED FOLLOWING`, `first_value` avec tri inversé, ou un agrégat `max_by(x, ts) OVER (PARTITION BY k)` (sans `ORDER BY` → toute la partition).
- Même piège pour `nth_value` : sans cadre complet, la n-ième valeur n'existe pas encore sur les premières lignes (NULL).

## QUALIFY : filtrer après le calcul des fenêtres
- Syntaxe : `QUALIFY boolean_expression` (Databricks SQL, DBR **10.4 LTS+**). Au moins **une fonction de fenêtre** doit figurer dans le `SELECT` ou dans le `QUALIFY` ; la doc précise que l'expression ne peut pas contenir de fonction d'agrégation.
- Ordre logique d'une requête : `FROM` → `WHERE` → `GROUP BY` → `HAVING` → **fenêtres** → **`QUALIFY`** → `SELECT DISTINCT` → `ORDER BY` → `LIMIT`. D'où : une fenêtre est **interdite dans `WHERE`** (elle n'est pas encore calculée) ; `QUALIFY` est aux fenêtres ce que `HAVING` est au `GROUP BY`.

```sql
-- Dernière version par clé, sans sous-requête
SELECT * FROM bronze.customers_cdc
QUALIFY row_number() OVER (PARTITION BY customer_id ORDER BY _commit_ts DESC, _seq DESC) = 1;

-- Top 3 produits par catégorie, ex aequo inclus
SELECT category, product, sales FROM gold.sales_by_product
QUALIFY dense_rank() OVER (PARTITION BY category ORDER BY sales DESC) <= 3;

-- Avec alias défini dans le SELECT
SELECT *, rank() OVER (PARTITION BY car_model ORDER BY quantity) AS rnk FROM dealer QUALIFY rnk = 1;
```
- Équivalent PySpark : pas de `QUALIFY`, on calcule la colonne puis `filter` (voir le bloc Ranking).
- Dans une **materialized view** Lakeflow, `QUALIFY` et les fenêtres sont compatibles avec le refresh incrémental, **à condition d'avoir un `PARTITION BY`** (doc *incremental refresh*). Sans `PARTITION BY` → recalcul complet. Détails MV : [06 — Materialized views](../09-data-modeling/06-materialized-views.md).

## La sessionisation : lag, flag, somme cumulée
### Recette « lag, flag, sum »
```sql
WITH flagged AS (
  SELECT *,
         CASE WHEN ts - lag(ts) OVER (PARTITION BY user_id ORDER BY ts) <= INTERVAL 30 MINUTES
              THEN 0 ELSE 1 END AS new_session          -- 1re ligne : lag = NULL -> ELSE -> 1
  FROM silver.clicks)
SELECT *,
       sum(new_session) OVER (PARTITION BY user_id ORDER BY ts
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS session_id
FROM flagged;
```
1. **lag** : écart avec l'événement précédent du même utilisateur.
2. **flag** : 1 si écart > seuil (ou première ligne), sinon 0.
3. **sum** cumulée en `ROWS` : numéro de session (1, 1, 1, 2, 2…). Avec le cadre `RANGE` implicite, deux clics au **même** timestamp feraient bondir le compteur de façon incohérente : écris `ROWS` (et départage le tri si besoin).
- Clé de session globale : `concat(user_id, '-', session_id)` ou `xxhash64(user_id, session_id)`.

```python
w = Window.partitionBy("user_id").orderBy("ts")
df = (df.withColumn("prev_ts", F.lag("ts").over(w))
        .withColumn("new_session",
            F.when((F.col("ts").cast("long") - F.col("prev_ts").cast("long")) <= 1800, 0).otherwise(1))
        .withColumn("session_id",
            F.sum("new_session").over(w.rowsBetween(Window.unboundedPreceding, Window.currentRow))))
```

### Alternative agrégée : `session_window`
```sql
SELECT user_id, session_window.start, session_window.end, count(*) AS n_events
FROM silver.clicks
GROUP BY user_id, session_window(ts, '30 minutes');

-- Gap dynamique par groupe
GROUP BY user_id, session_window(ts, CASE WHEN device = 'mobile' THEN '10 minutes' ELSE '30 minutes' END)
```
- `session_window(expr, gapDuration)` (DBR 10.4 LTS+) renvoie une colonne `session_window` de type `STRUCT<start: TIMESTAMP, end: TIMESTAMP>`.
- Fonctionne en batch **et** en Structured Streaming ; en streaming, ajoute un **watermark** (`withWatermark("ts", "1 hour")`) pour borner l'état (voir [09 — Streaming avec état](../01-code-python-sql/09-streaming-etat.md)).
- Différence : `session_window` **agrège** (une ligne par session) ; « lag, flag, sum » **étiquette** chaque événement (on garde le détail).

### Fenêtres et streaming
- Les fenêtres **non temporelles** (`OVER (PARTITION BY ... ORDER BY ...)`) ne sont pas supportées sur un DataFrame streaming (règle Structured Streaming). En streaming : `window()` / `session_window()` + watermark, ou calcul dans `foreachBatch`, ou une **materialized view** en aval.

### Gaps and islands (approfondissement)
```sql
-- Séquences de jours consécutifs d'activité par utilisateur
SELECT user_id, min(d) AS start_d, max(d) AS end_d, count(*) AS days
FROM (SELECT user_id, d, date_sub(d, row_number() OVER (PARTITION BY user_id ORDER BY d)) AS grp
      FROM (SELECT DISTINCT user_id, to_date(ts) AS d FROM silver.clicks))
GROUP BY user_id, grp;
```

## Tableaux de comparaison / de décision

| Besoin | Choix | Pourquoi |
|---|---|---|
| Une ligne par clé (la plus récente) | `row_number` + `QUALIFY = 1` + départage | Déterministe, une ligne exactement |
| Une ligne par clé, sans tri global | `max_by(struct(*), ts)` + `GROUP BY` | Une passe d'agrégation (voir [03 — Agrégations](03-agregations.md)) |
| Top-N avec ex aequo | `dense_rank() <= N` | Pas de trou dans les rangs |
| Cumul ligne à ligne | `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` | Ignore les pairs |
| Cumul « par valeur de date » | Cadre implicite `RANGE` | Les lignes du même jour reçoivent le même cumul |
| Moyenne mobile 7 jours | `RANGE ... INTERVAL 7 DAYS PRECEDING` | Robuste aux jours manquants |
| Moyenne mobile 7 points | `ROWS 6 PRECEDING` | Nombre fixe de lignes |
| Dernière valeur non nulle | `last_value(x) IGNORE NULLS` + `ROWS ... CURRENT ROW` | Forward-fill |
| Sessions, détail conservé | lag / flag / sum | Étiquette chaque ligne |
| Sessions agrégées, streaming | `session_window` + watermark | État borné |

| Erreur / symptôme | Cause |
|---|---|
| Erreur d'analyse sur `row_number() OVER (... ROWS ...)` | Cadre sur une fonction de ranking |
| `WINDOW_FUNCTION_AND_FRAME_MISMATCH` | Cadre incompatible sur une fonction à offset (`lag`, `lead`) : « ordered row-based window frame with a single offset » |
| `RANGE_FRAME_WITHOUT_ORDER` | `RANGE` avec offset sans `ORDER BY` |
| `RANGE_FRAME_MULTI_ORDER` | `RANGE` avec offset et plusieurs clés de tri |
| Une seule tâche très longue dans le query profile | Fenêtre sans `PARTITION BY` ou partition dominante (skew) |
| Résultat différent à chaque exécution | `row_number` sur clé avec ex aequo, `first/last_value` sans tri total |

## Pièges d'examen
- `sum(x) OVER (PARTITION BY k ORDER BY ts)` sur des `ts` dupliqués : les ex aequo reçoivent le **même** cumul (cadre `RANGE` implicite), pas un cumul ligne à ligne.
- `last_value` sans cadre explicite pour « la dernière valeur de la partition » : renvoie la ligne courante (ou le dernier ex aequo sur la clé de tri, cadre `RANGE`).
- Ajouter `ROWS BETWEEN ...` à `row_number()` / `rank()` : erreur, le ranking refuse le cadre.
- Mettre `row_number() OVER (...) = 1` dans `WHERE` : interdit → `QUALIFY` ou sous-requête.
- Dédoublonner avec `rank()` : garde les ex aequo ; avec `row_number()` sans départage : résultat non reproductible.
- `RANGE BETWEEN 7 PRECEDING AND CURRENT ROW` avec `ORDER BY a, b` : une seule clé de tri autorisée.
- Croire que `ROWS 6 PRECEDING` = « 7 derniers jours » : c'est 7 **lignes**.
- Fenêtre sans `PARTITION BY` sur des milliards de lignes : tout sur une tâche ; dans une MV, empêche aussi le refresh incrémental.
- Fenêtre `OVER` sur un `readStream` : non supporté → `window`/`session_window` + watermark, `foreachBatch` ou MV.

## Questions flash
1. Quel cadre s'applique à `avg(x) OVER (PARTITION BY k ORDER BY d)` ?
<details><summary>Réponse</summary>

`RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` : moyenne cumulée, les lignes de même `d` sont incluses ensemble.
</details>

2. Et sans `ORDER BY` ?
<details><summary>Réponse</summary>

Toute la partition : chaque ligne reçoit la moyenne globale de `k`.
</details>

3. Valeurs de `rank()` et `dense_rank()` pour les scores 50, 40, 40, 30 (tri décroissant) ?
<details><summary>Réponse</summary>

`rank` : 1, 2, 2, 4 ; `dense_rank` : 1, 2, 2, 3.
</details>

4. Pourquoi `RANGE BETWEEN 10 PRECEDING AND CURRENT ROW` échoue-t-il avec `ORDER BY a, b` ?
<details><summary>Réponse</summary>

Un `RANGE` avec offset exige exactement une expression de tri (`DATATYPE_MISMATCH.RANGE_FRAME_MULTI_ORDER`).
</details>

5. Comment faire un forward-fill de `price` par `symbol` ?
<details><summary>Réponse</summary>

`last_value(price) IGNORE NULLS OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`.
</details>

6. Que renvoie `last_value(x) OVER (PARTITION BY k ORDER BY ts)` sur une ligne sans ex aequo ?
<details><summary>Réponse</summary>

La valeur de la ligne courante, car le cadre implicite s'arrête à `CURRENT ROW`.
</details>

7. Depuis quelle version `QUALIFY` existe-t-il et quelle condition impose-t-il ?
<details><summary>Réponse</summary>

DBR 10.4 LTS+ (et Databricks SQL) ; au moins une fonction de fenêtre dans le `SELECT` ou le `QUALIFY`.
</details>

8. Les trois étapes de la sessionisation par fenêtres ?
<details><summary>Réponse</summary>

`lag` pour l'écart, un flag 1/0 si l'écart dépasse le seuil, puis une somme cumulée en `ROWS` du flag = identifiant de session.
</details>

9. Type de la colonne produite par `session_window(ts, '30 minutes')` ?
<details><summary>Réponse</summary>

`STRUCT<start: TIMESTAMP, end: TIMESTAMP>`, nommée `session_window`.
</details>

10. Quelle condition une fenêtre doit-elle remplir pour qu'une MV reste incrémentale ?
<details><summary>Réponse</summary>

Avoir un `PARTITION BY` (doc *incremental refresh*).
</details>

## Points non confirmés
- Nom exact de la classe d'erreur levée par un cadre explicite sur `row_number` / `rank` : la doc Databricks dit seulement que le cadre est interdit ; la liste des classes d'erreur ne cite pas de classe dédiée.

## Sources
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-window-functions — ranking : `ORDER BY` obligatoire, pas de cadre ; partition = toutes les lignes sans `PARTITION BY` ; pas de `FILTER`
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-window-functions-frame — syntaxe du cadre, `ROWS` vs `RANGE`, erreurs `RANGE_FRAME_*`, exemple des ex aequo
- https://docs.databricks.com/aws/en/pyspark/reference/classes/window — cadres par défaut PySpark, `rowsBetween` / `rangeBetween` inclusifs
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-named-window — clause `WINDOW`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/last_value — `IGNORE NULLS`, `ignoreNull`, non déterministe
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-qualify — `QUALIFY`, DBR 10.4 LTS+, règles
- https://docs.databricks.com/aws/en/sql/language-manual/functions/session_window — `session_window`, gap dynamique, struct `start`/`end`
- https://docs.databricks.com/aws/en/ldp/incremental-refresh — fenêtres et `QUALIFY` incrémentaux avec `PARTITION BY`
- https://docs.databricks.com/aws/en/error-messages/error-classes — `WINDOW_FUNCTION_AND_FRAME_MISMATCH`, `RANGE_FRAME_*`
- https://spark.apache.org/docs/latest/sql-ref-syntax-qry-select-window.html — `IGNORE NULLS` (lag, lead, nth_value, first_value, last_value)
