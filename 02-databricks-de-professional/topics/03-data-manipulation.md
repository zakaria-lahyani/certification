# 3. Data Manipulation — 12 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-03)

~7 questions sur 60. Les bases (jointures, unions, dédoublonnage `row_number`, `explode`, expectations simples) sont dans la fiche Associate [03 — Transformation & Modeling](../../01-databricks-de-associate/topics/03-transformation-modeling.md) : relis-la si besoin. Ici, on va plus loin : **cadres de fenêtre, stratégies de jointure, agrégations multi-niveaux, VARIANT, fonctions IA, quarantaine**. Les questions Pro sont des **scénarios** : « quelle est la meilleure approche ? » ou « que renvoie ce code ? ».

## Le principe
- **En une phrase :** la réponse correcte rend explicite ce que le défaut cache : cadre `ROWS`, `NOT EXISTS`, `grouping()`, `cast`, `try_*` / `failOnError => false`, quarantaine, streaming table pour l'inférence par ligne.
- **L'image à retenir :** l'appareil photo en mode auto, dont les réglages par défaut sont des pièges : le cadre `RANGE` additionne les ex aequo, `NOT IN` ne renvoie rien dès qu'un NULL est dans la liste, le NULL de `ROLLUP` se confond avec un vrai NULL, le JSON reste une chaîne, une erreur fait tomber toute la requête, une MV ré-infère tout. La bonne réponse passe en manuel sur le réglage qui compte.
- **La question à se poser à l'examen :** « Quelles lignes entrent dans le calcul, et que devient la ligne qui pose problème ? »

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Cumul faux quand deux lignes ont la même date | `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` (`RANGE` additionne les ex aequo) |
| Garder la dernière version par clé, une seule ligne | `QUALIFY row_number() OVER (…) = 1` + clé de départage (`rank` garde les ex aequo) |
| Lignes de A sans correspondance dans B, colonne nullable | `LEFT ANTI` / `NOT EXISTS` (`NOT IN` + `NULL` = vide) |
| Petite dimension jointe à une grosse table de faits | Broadcast, ou laisser l'AQE convertir (aucun shuffle du gros côté) |
| `BETWEEN` dans le `ON`, nested loop qui dure des heures | `RANGE_JOIN` avec un bin size (binning des intervalles) |
| Quelques clés énormes : jointure / `groupBy` | AQE skew join / salting (l'AQE ne traite que les jointures) |
| Sous-totaux à étiqueter alors que la donnée a de vrais `NULL` | `grouping(col) = 1` (`coalesce` confond les deux) |
| JSON de formes variables, extraction rapide, pas de schéma fixe | `VARIANT` + `parse_json` / `variant_get` (binaire, sans schéma déclaré) |
| `GROUP BY` ou `CLUSTER BY` sur un champ `VARIANT` échoue | Caster : `payload:x::string`, ou colonne typée en silver |
| Classer ou extraire du texte avec un LLM | Fonction spécialisée d'abord, sinon `ai_query` |
| Quelques erreurs de l'endpoint ne doivent pas arrêter le batch | `failOnError => false` → `errorMessage` par ligne, table de rejeu |
| Historique + flux quotidien à enrichir par IA, coût minimal | Streaming table (une inférence par ligne) |
| Lignes invalides exclues mais conservées pour analyse | Quarantaine : `expect_all` + flag `is_quarantined` + deux vues filtrées (temporaires, ou MV si on les interroge hors du pipeline) |
| Il faut connaître le taux de violation d'une règle | Warn ou drop, jamais fail (fail ne mesure rien) |

## Fiches détaillées par sujet
- [Les fonctions de fenêtre](03-data-manipulation/01-fenetres.md) — ranking sans cadre, cadre implicite `RANGE`, `ROWS` vs `RANGE`, piège `last_value`, `QUALIFY`, sessionisation (lag / flag / sum, `session_window`)
- [Les jointures avancées et leurs stratégies](03-data-manipulation/02-jointures.md) — semi / anti / `NOT IN`, hints et plans physiques, AQE et skew, range join et bin size, pattern as-of, jointures en streaming
- [Les agrégations avancées et les fonctions d'ordre supérieur](03-data-manipulation/03-agregations.md) — `ROLLUP` / `CUBE` / `GROUPING SETS`, `grouping_id`, `PIVOT` / `UNPIVOT`, `max_by`, `transform` / `filter` / `aggregate`, générateurs
- [Le type VARIANT](03-data-manipulation/04-variant.md) — `try_parse_json`, chemins sensibles à la casse, `variant_get` / `try_variant_get`, `variant_explode`, restrictions, shredding
- [Les fonctions IA dans un pipeline](03-data-manipulation/05-fonctions-ia.md) — `ai_query` et ses paramètres, `failOnError`, `ai_classify` / `ai_extract` / `ai_mask` (statut et versions), prérequis, streaming table et coûts, qualité d'un agent (juges MLflow)
- [Les expectations : warn, drop, fail et quarantaine](03-data-manipulation/06-expectations.md) — actions et métriques, MV de validation, règles en table, quarantaine, event log, contraintes Delta

## Ce qu'il faut maîtriser

### 1. Fonctions de fenêtre (Spark SQL et PySpark)
Détail, exemples PySpark et moyennes mobiles : [fiche Fenêtres](03-data-manipulation/01-fenetres.md).

| Famille | Fonctions | Cadre (frame) autorisé ? |
|---|---|---|
| Ranking | `row_number`, `rank`, `dense_rank`, `percent_rank`, `ntile` | **Non** : `ORDER BY` obligatoire, pas de clause de cadre |
| Analytiques | `lag`, `lead`, `first_value`, `last_value`, `nth_value`, `cume_dist` | Oui pour `first/last/nth_value` |
| Agrégats | `sum`, `avg`, `count`, `min`, `max`, `max_by`… | Oui |

- **Cadre implicite** : sans `ORDER BY`, toute la partition ; avec `ORDER BY`, `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, donc les ex aequo sur la clé de tri sont additionnés ensemble. Cumul ligne à ligne : `ROWS` + tri départagé.
- `ROWS` compte des lignes (`ROWS 6 PRECEDING` = 7 lignes, pas 7 jours) ; `RANGE` compare des valeurs (une seule clé de tri ; `INTERVAL 7 DAYS PRECEDING` pour du temps).
- `last_value(x) OVER (… ORDER BY ts)` renvoie la valeur de la ligne courante, ou du **dernier ex aequo** sur `ts` (cadre `RANGE` jusqu'à `CURRENT ROW`) ; vraie dernière valeur : `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`. Forward-fill : `last_value(x) IGNORE NULLS` + `ROWS … CURRENT ROW`.
- `QUALIFY` filtre **après** les fenêtres (le `HAVING` des fenêtres) ; une fenêtre est interdite dans `WHERE`. Dernière version par clé : `QUALIFY row_number() OVER (PARTITION BY k ORDER BY ts DESC, id DESC) = 1`.
- **Sessionisation** : `lag` (écart) → flag 1 si écart > 30 min → `sum` cumulée en `ROWS` = id de session (étiquette chaque ligne). Version agrégée : `GROUP BY user_id, session_window(ts, '30 minutes')`, avec watermark en streaming.
- Fenêtre sans `PARTITION BY` : tout sur une tâche. Fenêtre `OVER` sur un flux : non supportée (→ `window` / `session_window`, `foreachBatch` ou MV).

### 2. Jointures avancées et stratégies
Détail (types, hints, AQE, bin size, streaming) : [fiche Jointures](03-data-manipulation/02-jointures.md).

- `LEFT SEMI` = `EXISTS` (ni colonnes de droite, ni duplication) ; `LEFT ANTI` = `NOT EXISTS`. `NOT IN (sous-requête)` renvoie **0 ligne** si la sous-requête contient un `NULL`. Égalité qui matche les `NULL` : `<=>` / `eqNullSafe`.

| Plan physique | Quand | Hint |
|---|---|---|
| **Broadcast hash join** | Un côté petit, aucun shuffle du gros côté | `BROADCAST` (alias `BROADCASTJOIN`, `MAPJOIN`) |
| **Sort-merge join** | Défaut pour deux grosses tables en équi-jointure | `MERGE` (alias `SHUFFLE_MERGE`, `MERGEJOIN`) |
| **Shuffle hash join** | Shuffle sans tri, un côté moyen | `SHUFFLE_HASH` |
| Broadcast nested loop / cartésien | Jointure **non-équi** | `SHUFFLE_REPLICATE_NL` |

- Un hint n'est **pas garanti** ; priorité `BROADCAST` > `MERGE` > `SHUFFLE_HASH` > `SHUFFLE_REPLICATE_NL` ; le côté préservé d'un outer join n'est jamais broadcasté.
- **AQE** (actif par défaut, batch seulement) : convertit un sort-merge en broadcast à l'exécution, coalesce les partitions, découpe les partitions skewées **des jointures**. Hint `SKEW` retiré. Skew d'un `groupBy` → **salting** (clé + `rand()` modulo N, double agrégation).
- **Range join** : `/*+ RANGE_JOIN(r, binSize) */` ou `df.hint("range_join", n)` ; colonnes numériques, `DATE` ou `TIMESTAMP` du **même type** ; `INNER`, ou outer seulement pour point dans intervalle avec le point du côté préservé ; automatique en **Databricks SQL**. Bin size = longueur typique d'un intervalle.
- **As-of** (dernière valeur antérieure) : la référence `JOIN` n'a pas de type as-of → jointure bornée (`p.ts <= t.ts AND p.ts > t.ts - INTERVAL 1 DAY`) + `QUALIFY row_number() OVER (PARTITION BY t.id ORDER BY p.ts DESC) = 1`.
- Streaming : **stream-static** relit la dernière version de la table Delta à chaque micro-batch ; **stream-stream** = watermark des deux côtés + condition de temps (obligatoire pour les outer joins).
- Lire le plan : `EXPLAIN FORMATTED` ou le **query profile** (`BroadcastHashJoin`, `SortMergeJoin`, `BroadcastNestedLoopJoin`, `RangeJoin`).

### 3. Agrégations avancées
Détail (équivalences, `grouping_id`, `PIVOT`, fonctions utiles, générateurs) : [fiche Agrégations](03-data-manipulation/03-agregations.md).

- `ROLLUP(a, b)` = `GROUPING SETS ((a, b), (a), ())` : N+1 niveaux. `CUBE(a, b)` = 2^N combinaisons. `GROUPING SETS` = à la carte. PySpark : `df.rollup(...)`, `df.cube(...)`.
- `grouping(col)` = 1 sur une ligne où `col` est agrégée ; `grouping_id()` = bitmap (1re colonne = bit de poids fort). `coalesce(col, 'TOTAL')` confond sous-totaux et vrais `NULL`.
- `PIVOT (sum(x) FOR q IN ('Q1', 'Q2'))` : valeurs littérales (évite un job de calcul des valeurs distinctes, fige le schéma). `UNPIVOT` (DBR 12.2 LTS+) exclut les `NULL` par défaut.
- `max_by(status, ts)` = valeur à la date max ; `SELECT k, max_by(struct(*), ts) FROM t GROUP BY k` = dernier état par clé en une passe. `count_if(cond)`, `sum(x) FILTER (WHERE cond)`. `collect_list` n'a pas d'ordre garanti.
- **Fonctions d'ordre supérieur** (sans `explode` ni UDF) : `transform(arr, x -> f)`, `filter(arr, x -> cond)`, `aggregate(arr, start, (acc, x) -> f)` (accumulateur du type de `start` : `0D` pour des `DOUBLE`), `exists`, `forall`, `zip_with`.
- `explode` supprime les tableaux vides ou `NULL`, `explode_outer` les garde ; `posexplode` ajoute la position ; `inline` éclate un tableau de structs en colonnes.

### 4. VARIANT (semi-structuré)
Détail (ingestion, syntaxe des chemins, restrictions, shredding) : [fiche VARIANT](03-data-manipulation/04-variant.md).

- **Choisir** : `VARIANT` pour des formes changeantes ou du JSON imbriqué (binaire, sans schéma déclaré) ; `STRUCT` si le schéma est stable ; `STRING` + regex seulement pour l'archivage brut.
- **Créer** : `try_parse_json(raw)` renvoie `NULL` sur un JSON invalide, `parse_json` lève `MALFORMED_RECORD_IN_PARSING`. Auto Loader : `singleVariantColumn` (pas de `rescuedDataColumn`) ou `schemaHints 'address VARIANT'`.
- **Lire** : `payload:user.id::bigint`, `payload:items[0].sku`, `payload:['zip code']`, `variant_get(payload, '$.user.id', 'bigint')`.
- Chemins **sensibles à la casse**. Chemin absent → `NULL` ; valeur non convertible → `INVALID_VARIANT_CAST` (sauf `try_variant_get` / `try_cast`). `[*]` non supporté → `LATERAL variant_explode(...)`. `"x": null` se teste avec `is_variant_null`.
- **Interdits** sur un `VARIANT` : `GROUP BY`, `ORDER BY`, `DISTINCT`, opérateurs ensemblistes, partition, clé de clustering, colonne générée → caster d'abord. Pas de stats min/max.
- **Shredding** (DBR 17.3+) : champs fréquents en colonnes Parquet ; automatique sur `CREATE TABLE` (pas `CREATE OR REPLACE`) ; existant via `REORG TABLE t APPLY (SHRED VARIANT)` ; ne lève aucune restriction de type. Bonne pratique : champs très filtrés en colonnes typées.

### 5. Fonctions IA dans un pipeline
Détail (paramètres, versions, coûts, évaluation d'un agent) : [fiche Fonctions IA](03-data-manipulation/05-fonctions-ia.md).

- **Deux familles** : les fonctions spécialisées (`ai_classify`, `ai_extract`, `ai_mask`, `ai_analyze_sentiment`…, modèle géré par Databricks) **à essayer en premier** ; `ai_query` (modèle hébergé, externe ou custom) quand aucune ne convient.
- `ai_query(endpoint, request [, returnType, failOnError, modelParameters, responseFormat, files])` : `CAN QUERY` sur l'endpoint ; `modelParameters` constants ; `responseFormat` pour les modèles chat. `failOnError => false` → STRUCT `response` + `errorMessage` ; une erreur hors endpoint fait quand même échouer la requête.
- **Statut au 21/12/2026** : `ai_classify` et `ai_extract` **GA** (11 juin 2026), version déduite des types d'entrée avec repli sur 1.0 ; `ai_mask` en **Public Preview**, v1.0 sans option, v2.0 en Beta. Fixe `version` en production. Tableau complet : [fiche Fonctions IA](03-data-manipulation/05-fonctions-ia.md).
- **Prérequis** : pas sur SQL warehouse **Classic** ; minimum actuel **DBR 15.4 LTS**, qui passera à **17.3 LTS** (18.2+ recommandé) ; région supportant Model Serving.
- **Coût** : une ligne = une inférence. Tout le dataset en **une** requête ; enrichir dans une **streaming table** ; une MV avec une fonction non déterministe risque un recalcul complet. Suivi : `system.billing.usage`.
- **Qualité d'un agent** (objectif léger, section 4) : `mlflow.genai.evaluate` + juges LLM (`Correctness`, `Safety`, `RetrievalGroundedness`, `Guidelines`…), scorers sur le trafic de production, puis alerte SQL.
- Exemple complet (streaming table enrichie + table de rejeu des `errorMessage`) : [fiche Fonctions IA](03-data-manipulation/05-fonctions-ia.md#gérer-les-erreurs--failonerror-response-et-errormessage).

### 6. Expectations : warn, drop, fail, quarantaine
Détail (règles autorisées, MV de validation, règles en table, event log) : [fiche Expectations](03-data-manipulation/06-expectations.md).

| Action | SQL | Python (`from pyspark import pipelines as dp`) | Ligne invalide | Métriques |
|---|---|---|---|---|
| **Warn** (défaut) | `CONSTRAINT c EXPECT (cond)` | `@dp.expect("c", "cond")` | Écrite | Oui |
| **Drop** | `... ON VIOLATION DROP ROW` | `@dp.expect_or_drop` | Supprimée avant écriture | Oui |
| **Fail** | `... ON VIOLATION FAIL UPDATE` | `@dp.expect_or_fail` | Le flow fautif échoue, rollback atomique de sa table ; en **triggered** les autres flows continuent, en **continuous** ses dépendants s'arrêtent aussi | **Non** |

- Prérequis : pipeline **serverless**, ou édition **Advanced** sur compute classic. Supporté sur streaming tables, MV et vues temporaires ; **pas** sur les sinks, ni `AUTO CDC FROM SNAPSHOT`, ni une cible de flows `REPLACE WHERE`. `expect_all*` (dict de règles) : Python seulement.
- Expression SQL **par ligne** : pas d'UDF Python, pas d'appel externe, pas de sous-requête. Contrôles inter-lignes → **MV de validation**, qui ne bloque pas les autres tables : pour bloquer l'aval, deux pipelines et une dépendance de tâche dans un job.
- **Quarantaine** : une table avec `@dp.expect_all(rules)` (warn) + colonne `is_quarantined = NOT(règles)` + deux sorties filtrées sur le flag, valide et invalide : des vues temporaires (`@dp.temporary_view`) dans le pattern documenté, des MV dans le lab (étape 11) pour pouvoir les interroger hors du pipeline. Règles **NULL-safe** (`amount IS NOT NULL AND amount > 0`).
- Métriques : `event_log(pipeline_id)`, événements `flow_progress`, `details:flow_progress.data_quality` (`expectations`, `dropped_records`).
- Contrainte Delta `CHECK` : toute la transaction échoue. `PRIMARY KEY` / `FOREIGN KEY` : informatives ; `RELY` laisse l'optimiseur supprimer un `DISTINCT` ou une jointure (résultats faux si la donnée viole la clé).

## Mind map
```mermaid
mindmap
  root((Data Manipulation))
    Fenêtres
      Ranking sans cadre
      ORDER BY donne RANGE
      ROWS lignes, RANGE valeurs
      last_value regarde en arrière
      QUALIFY après la fenêtre
      Sessions lag flag sum
    Jointures
      Semi anti et piège NOT IN
      Broadcast ou sort-merge
      AQE contre le skew
      RANGE_JOIN et bin size
      As-of borné puis QUALIFY
    Agrégations
      ROLLUP CUBE GROUPING SETS
      grouping égal 1 = sous-total
      PIVOT et UNPIVOT
      max_by dernière valeur
      transform filter aggregate
    VARIANT
      try_parse_json sans crash
      Chemins sensibles à la casse
      try_variant_get
      variant_explode avec LATERAL
      Caster avant GROUP BY
      Shredding dès DBR 17.3
    Fonctions IA
      Spécialisée d'abord
      ai_query et failOnError
      Pas de warehouse Classic
      Streaming table, une inférence
      Qualité agent, juges MLflow
    Expectations
      Warn Drop Fail
      Fail sans métriques
      Quarantaine flag deux vues
      Event log flow_progress
```

## Cheat codes
- **« ORDER BY dans OVER = RANGE caché »**
  Un cumul avec `ORDER BY` additionne les ex aequo ensemble ; pour un cumul ligne à ligne, écris `ROWS`.
- **« last_value regarde dans le rétro »**
  Sans `UNBOUNDED FOLLOWING`, le cadre s'arrête à la ligne courante : `last_value` la renvoie.
- **« Lag, flag, sum »**
  La recette de sessionisation dans l'ordre : écart avec la ligne d'avant, 1 si l'écart dépasse le seuil, somme cumulée = id de session.
- **« NOT IN + NULL = vide »**
  Un seul `NULL` dans la sous-requête et `NOT IN` ne renvoie rien : écris `LEFT ANTI` ou `NOT EXISTS`.
- **« ROLLUP = escalier, CUBE = tout, GROUPING SETS = à la carte »**
  `ROLLUP` descend la hiérarchie (N+1 niveaux), `CUBE` croise tout (2^N), `GROUPING SETS` prend ce qu'on liste.
- **« VARIANT : la casse compte, l'étoile non »**
  `payload:Customer` ≠ `payload:customer`, et `[*]` n'existe pas sur un VARIANT (→ `variant_explode`).
- **« Warn garde, Drop jette, Fail bloque… et Fail ne raconte rien »**
  Les trois actions d'une expectation ; seul fail n'écrit aucune métrique dans l'event log.
- **« Quarantaine : 1 table, 1 flag, 2 vues »**
  `expect_all` (warn) garde tout et mesure, le flag `is_quarantined` trie, deux vues servent l'aval.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| N+1 / 2^N | Ensembles produits par `ROLLUP` / `CUBE` sur N colonnes | Escalier / toutes les combinaisons |
| 30 Mo | Seuil de l'AQE pour convertir un sort-merge en broadcast | — |
| 5 × médiane et > 256 Mo | Partition considérée comme skewée par l'AQE | Les deux conditions à la fois |
| p90, p99 / 10, p99,9 / 100 | Bin size sur des intervalles de longueur skewée : le max des trois | — |
| Base 0 / base 1 | `arr[0]` et `payload:items[0]` / `element_at(arr, 1)` | — |
| 128 Mio | Taille max d'une valeur `VARIANT` (16 Mio en DBR ≤ 17.1) | — |
| 16 Mo | Au-delà, enregistrement corrompu à l'ingestion `singleVariantColumn` | — |
| 2 à 20 / 2 à 500 | Labels de `ai_classify` v1.0 / v2.x | — |
| 500 pages, 100 Mo | Limites de `ai_parse_document` | — |
| 50 mots | Longueur par défaut de `ai_summarize` | — |
| 0.0 | `temperature` par défaut dans `modelParameters` | — |
| 11 juin 2026 | GA de `ai_classify` et `ai_extract` | — |
| 15 min, 20 scorers | Monitoring de production MLflow : fréquence par défaut, scorers max par expérience | — |

#### Versions DBR (approfondissement)

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| DBR 10.4 LTS | `QUALIFY`, `session_window` | — |
| DBR 12.2 LTS | `UNPIVOT`, `GROUP BY ALL` | — |
| DBR 15.3 | Type `VARIANT` et ses fonctions ; `singleVariantColumn` JSON | — |
| DBR 15.4 LTS | Tables Delta avec `VARIANT` ; minimum des AI Functions | — |
| DBR 16.4 | `singleVariantColumn` pour CSV et XML | — |
| DBR 17.3 | Variant shredding ; `ai_parse_document` ; futur minimum des AI Functions | « Shred 17.3 » |
| DBR 18.1 | Stats et data skipping sur variant ; `max_by(x, ord, n)` | « Skip 18.1 » |
| DBR 18.2+ | Version recommandée pour les AI Functions | — |

## Pièges d'examen
**Fenêtres**
- Cumul avec `ORDER BY` seul sur des clés en double : les ex aequo reçoivent le **même** total (cadre `RANGE`).
- `last_value` sans cadre explicite pour « la dernière valeur » ; fenêtre dans `WHERE` (→ `QUALIFY`) ; `RANK` pour dédoublonner (garde les ex aequo).
- Ajouter `ROWS BETWEEN …` à `row_number()` / `rank()` : erreur, le ranking refuse le cadre.

**Jointures et agrégations**
- `NOT IN (SELECT ...)` sur une colonne nullable : 0 ligne → `LEFT ANTI` / `NOT EXISTS`.
- Hint `SKEW` : retiré, l'AQE gère le skew des **jointures** ; un `groupBy` skewé demande du salting.
- Nested loop sur un `BETWEEN` : augmenter `spark.sql.shuffle.partitions` ne change rien → `RANGE_JOIN`.
- Broadcaster le côté préservé d'un `LEFT JOIN` : hint ignoré. Range join sur types différents (INT/BIGINT, DECIMAL d'échelles différentes) : pas d'optimisation.
- `coalesce(col, 'TOTAL')` après `ROLLUP` avec des NULL réels → `grouping()` ; `collect_list` supposé ordonné ; `aggregate(arr, 0, ...)` sur des DOUBLE → accumulateur INT, erreur.

**VARIANT**
- JSON en `STRING` + `regexp_extract`, ou `STRUCT` figé pour des formes changeantes : la réponse attendue est **VARIANT**.
- `payload:UserId` pour `userId` → **NULL silencieux** ; `payload:items[*]` → non supporté ; `payload:x IS NULL` pour un `null` JSON → faux (`is_variant_null`).
- Confondre « absent » et « mauvais type » : chemin absent → `NULL`, mauvais type → erreur avec `::` / `variant_get`, `NULL` seulement avec `try_*`.
- `GROUP BY payload:country`, `CLUSTER BY (payload)`, `DISTINCT` : interdits → cast ou colonne typée.
- `parse_json` sur une source sale dans un pipeline : une ligne malformée fait échouer le batch → `try_parse_json` + expectation `payload IS NOT NULL`.
- Croire que le shredding réécrit l'existant : seulement les nouvelles écritures, sauf `REORG ... APPLY (SHRED VARIANT)`.

**Fonctions IA**
- UDF Python + `requests` au lieu d'`ai_query` (natif, gouverné, parallélisé, retries) ; `ai_query` sur warehouse **Classic** : indisponible.
- `ai_query` choisi alors qu'une fonction spécialisée couvre la tâche : la doc recommande la spécialisée d'abord.
- Croire que `failOnError => false` renvoie un `NULL` muet : c'est un STRUCT avec `errorMessage`.
- `modelParameters` calculés par ligne (doivent être constants) ; `responseFormat` sur un modèle non-chat ; lots manuels de 1 000 lignes (moins de débit).
- `ai_query` dans une MV qui recalcule tout l'historique : coût répété → streaming table.
- Dire « v1.0 par défaut » pour `ai_classify` / `ai_extract` : la version est déduite des types d'entrée (repli 1.0) ; seul `ai_mask` tourne en v1.0 sans option.

**Expectations**
- `DROP ROW` quand il faut **conserver** les lignes (→ quarantaine) ; `FAIL UPDATE` pour un contrôle non bloquant (→ warn) ; chercher les métriques d'un `FAIL` (il n'y en a pas).
- Croire qu'une MV de validation en échec bloque les autres tables du pipeline ; expectation avec sous-requête vers une autre table ou UDF Python.
- `CHECK` Delta en espérant rejeter seulement la ligne fautive : toute la transaction échoue. `PRIMARY KEY` supposée appliquée : elle est informative (seul `RELY` sert à l'optimiseur).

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

**10. Fonctions IA (8 min)** — Free Edition : Model Serving existe avec des limites (nombre d'endpoints, pas de GPU, pas de provisioned throughput, certains modèles absents) ; la page des limites ne mentionne ni les Foundation Model APIs ni les AI Functions. Va donc dans **Serving** : si un endpoint `databricks-...` pay-per-token apparaît, lance :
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
- Guide officiel (PDF du 9 oct. 2026) : https://www.databricks.com/sites/default/files/2026-10/Databricks-Certified-Data-Engineer-Professional-Exam-Guide-9-Oct-2026.pdf (objectifs section 3, objectif « AI agent quality » de la section 4, question d'exemple VARIANT)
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
  - https://docs.databricks.com/aws/en/sql/language-manual/functions/ai_classify · `.../ai_extract` · `.../ai_mask` · `.../ai_summarize` · `.../ai_analyze_sentiment` · `.../ai_translate` · `.../ai_gen` · `.../ai_parse_document` (statut, version par défaut, DBR minimum)
  - https://docs.databricks.com/aws/en/release-notes/product/2026/june (`ai_classify` et `ai_extract` GA, 11 juin 2026)
- Qualité des agents : https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/concepts/eval-harness · https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/concepts/judges/ · https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/production-monitoring
- Expectations : https://docs.databricks.com/aws/en/ldp/expectations · https://docs.databricks.com/aws/en/ldp/expectation-patterns (quarantaine, PK, règles stockées) · https://docs.databricks.com/aws/en/ldp/monitor-event-logs (métriques, `dropped_records`)
- Contraintes : https://docs.databricks.com/aws/en/sql/user/queries/query-optimization-constraints (`RELY`)
- Free Edition : https://docs.databricks.com/aws/en/getting-started/free-edition-limitations
