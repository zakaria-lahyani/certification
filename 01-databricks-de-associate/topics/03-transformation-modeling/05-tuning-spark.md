# Paramètres de tuning Spark — Databricks DE Associate
> Fiche détaillée du sujet « Tuning » de la mind map de [03 — Transformation](../03-transformation-modeling.md). Section(s) du guide officiel : **3. Data Transformation and Modeling** — « Understand the basic tuning parameters (spark.sql.shuffle.partitions, spark.default.parallelism, spark.executor/driver.memory, spark.sql.autoBroadcastJoinThreshold) and re-measure the performance ». Diagnostic Spark UI détaillé : [fiche 06](../06-troubleshooting-optimization.md).

## L'essentiel en 5 lignes
- Mesurer, changer **un seul** paramètre, re-mesurer : chaque réglage agit à un niveau précis (shuffle, RDD, mémoire du compute, plan de jointure).
- `spark.sql.shuffle.partitions` : partitions après un shuffle DataFrame/SQL ; **200** en Spark, **`auto`** en serverless ; réglable en session.
- `spark.default.parallelism` ne vise que les **RDD** ; `executor/driver.memory` se règlent sur le compute classic, jamais en session.
- `autoBroadcastJoinThreshold` = **10 Mo** au plan (`-1` désactive) ; l'AQE broadcast sous **30 Mo** à l'exécution ; serverless → hint `BROADCAST`.
- **AQE** (actif par défaut) : coalesce vers ~64 Mo, SMJ → BHJ, skew des **jointures**, relations vides ; jamais sur une requête streaming.

## 1. Rappels : partitions, tâches, shuffle
- **Partition** = morceau de données traité par **une tâche** sur **un cœur**. Nombre de tâches d'un stage = nombre de partitions.
- **Lecture de fichiers** : partitions d'au plus `spark.sql.files.maxPartitionBytes` (**128 Mo**, modifiable en serverless), avec un coût d'ouverture par fichier `spark.sql.files.openCostInBytes` (4 Mo).
- **Transformation étroite** (`filter`, `select`, `withColumn`) : pas d'échange entre partitions. **Large** (`groupBy`, `join` non broadcast, `distinct`, `orderBy`, fenêtre, `repartition`) : **shuffle** = écriture disque + réseau + nouveau stage.
- Trop de partitions : des milliers de tâches minuscules, overhead de planification, petits fichiers. Trop peu : tâches énormes, **spill** sur disque, OOM, cœurs inactifs.
- Plan : `df.explain("formatted")` → `Exchange hashpartitioning(k, 200)` = shuffle vers 200 partitions ; `BroadcastExchange` + `BroadcastHashJoin` ; `SortMergeJoin` ; `AdaptiveSparkPlan isFinalPlan=true` ; `AQEShuffleRead coalesced` (nom Spark 3.2+ ; la page AQE de Databricks écrit encore `CustomShuffleReader` *Coalesced* : c'est le même nœud).

## 2. `spark.sql.shuffle.partitions`
```python
spark.conf.get("spark.sql.shuffle.partitions")        # '200' sur classic par défaut, 'auto' en serverless
spark.conf.set("spark.sql.shuffle.partitions", 64)    # session (notebook / job)
spark.conf.set("spark.sql.shuffle.partitions", "auto")# Databricks : auto-optimized shuffle
```
```sql
SET spark.sql.shuffle.partitions = 64;
```
- Rôle (doc Spark) : nombre de partitions utilisé lors du shuffle pour les **jointures et agrégations**. Défaut **200** depuis Spark 1.1.
- Databricks : valeur **`auto`** = *auto-optimized shuffle* ; c'est le **défaut en serverless** (l'une des 6 confs modifiables). Sur classic, le défaut reste 200 et `auto` doit être demandé.
- Avec l'AQE, `shuffle.partitions` (ou `spark.sql.adaptive.coalescePartitions.initialPartitionNum`) est le nombre **initial** ; l'AQE fusionne ensuite les partitions trop petites.
- Ajuster : volume shufflé ÷ taille cible de partition. Gros volume + spill → **augmenter** ; petit volume + tâches de quelques Ko → **diminuer** (ou laisser l'AQE coalescer).
- **Ne corrige pas un skew** : baisser le nombre grossit toutes les partitions, y compris la partition skewée.
- N'affecte **pas** le nombre de partitions à la lecture (→ `maxPartitionBytes`) ni les RDD (→ `default.parallelism`).

## 3. `spark.default.parallelism`

| | `spark.sql.shuffle.partitions` | `spark.default.parallelism` |
|---|---|---|
| API concernée | DataFrame / SQL / Dataset | **RDD** (`parallelize`, `reduceByKey`, `join` RDD) |
| Défaut | 200 (Spark), `auto` (serverless) | Shuffle RDD : plus grand nb de partitions des RDD parents ; `parallelize` : nb de cœurs (local) ou **total des cœurs des executors, min 2** (cluster) |
| Où le régler | Session (`spark.conf.set`, `SET`) | Config du cluster classic au démarrage |
| Serverless / standard access mode | Modifiable (serverless) | Sans objet : **API RDD non supportée** (Spark Connect) |

- Piège type : « le groupBy DataFrame est lent, on augmente `spark.default.parallelism` » → **aucun effet**.

## 4. `repartition` vs `coalesce`
```python
df.repartition(100)                       # shuffle complet, partitions équilibrées (round-robin)
df.repartition("country")                 # hash sur la colonne, nb = shuffle.partitions
df.repartition(50, "country")             # hash, 50 partitions
df.repartitionByRange(50, "order_date")   # par plages (tri)
df.coalesce(8)                            # fusionne sans shuffle complet ; ne peut que DIMINUER
```
```sql
SELECT /*+ REPARTITION(100) */ * FROM t;
SELECT /*+ REPARTITION(50, country) */ * FROM t;
SELECT /*+ COALESCE(8) */ * FROM t;
SELECT /*+ REBALANCE(country) */ * FROM t;      -- tailles raisonnables, best effort ; ignoré sans AQE
```

| | `repartition(n)` | `coalesce(n)` |
|---|---|---|
| Shuffle | **Oui** (complet) | **Non** (fusion de partitions voisines) |
| Augmenter le nombre | Oui | **Non** (n supérieur = sans effet) |
| Équilibre | Partitions homogènes | Peut être déséquilibré |
| Coût caché | Shuffle | Réduit le parallélisme du **stage amont** (`coalesce(1)` → tout le stage sur 1 tâche) |
| Usage | Augmenter le parallélisme, partitionner par clé avant une écriture | Réduire le nombre de fichiers en sortie après un filtre |

- Nombre de partitions : `df.rdd.getNumPartitions()` sur classic (API RDD) ; en serverless, regarder le **query profile**.
- Sur Delta, la taille des fichiers se gère plutôt avec l'**optimized writes**, l'**auto compaction**, `OPTIMIZE` et le **liquid clustering** ([fiche 06](../06-troubleshooting-optimization.md)).

## 5. Mémoire : executor et driver
### 5.1 Modèle
- Sur Databricks classic : **1 driver** + N workers, **un executor par worker** ; la mémoire de l'executor est dérivée du **type de nœud** (Databricks la calcule, on ne la fixe normalement pas).
- `spark.executor.memory` : heap JVM de chaque executor (Spark brut : `1g`). `spark.driver.memory` : heap du driver (Spark brut : `1g`).
- `spark.executor.memoryOverhead` : mémoire hors heap (Python, buffers natifs) = max(384 Mo, 10 % de l'executor) en Spark.
- Heap partagé (*unified memory*) : `spark.memory.fraction` = **0.6** du heap (moins 300 Mo réservés) pour exécution + stockage, dont `spark.memory.storageFraction` = 0.5 protégé pour le cache. Quand l'exécution déborde → **spill** disque.
- `spark.driver.maxResultSize` (Spark : 1g) limite la taille totale des résultats renvoyés au driver par une action (`collect`).

### 5.2 Où et comment

| Compute | Régler la mémoire |
|---|---|
| Classic (all-purpose / jobs) | **Advanced → Spark → Spark config** (une paire `clé valeur` par ligne), API `spark_conf`, ou **compute policy** ; ou choisir un **type de nœud** plus gros (driver plus gros pour `collect`/`toPandas`/broadcast) |
| Session de notebook | **Impossible** : la JVM est déjà lancée, `spark.conf.set("spark.executor.memory", ...)` est sans effet |
| Serverless | **Pas de réglage** Spark (géré par Databricks) ; le panneau *Environment* d'un notebook serverless propose une mémoire **Standard (16 Go)** ou **High (32 Go)**, en préversion publique : elle agrandit la mémoire du REPL du notebook, pas celle de la session Spark |
| SQL warehouse | Taille du warehouse (2X-Small … 4X-Large) |

```text
# Classic compute → Advanced → Spark → Spark config
spark.executor.memory 16g
spark.driver.memory 32g
spark.sql.shuffle.partitions 400
```
- Le type de driver est par défaut **identique** au type de worker ; prendre un driver plus gros si l'on collecte beaucoup de données vers le driver.
- Symptômes : **OOM driver** → `collect()`, `toPandas()`, broadcast trop gros, trop de petits fichiers à lister ; **OOM / spill executor** → partitions trop grosses, skew, `explode` massif → plus de partitions, nœuds plus gros, corriger le skew.

## 6. `spark.sql.autoBroadcastJoinThreshold`
```python
spark.conf.set("spark.sql.autoBroadcastJoinThreshold", 50 * 1024 * 1024)   # 50 Mo (classic uniquement)
spark.conf.set("spark.sql.autoBroadcastJoinThreshold", -1)                 # désactiver le broadcast auto
fact.join(F.broadcast(dim), "key")                                         # forcer (partout, y compris serverless)
```
```sql
ANALYZE TABLE main.silver.dim_country COMPUTE STATISTICS;   -- statistiques pour l'estimation de taille
```
- Taille max (en octets) d'une table broadcastée **à la planification**, d'après la taille **estimée** (statistiques) : **10 Mo** (10485760). `-1` désactive.
- Sans statistiques fiables (sous-requête filtrée, fichiers sans stats), l'estimation peut empêcher le broadcast → l'AQE rattrape à l'exécution (taille réelle) sous **30 Mo** (`spark.databricks.adaptive.autoBroadcastJoinThreshold`).
- Spark OSS : `spark.sql.adaptive.autoBroadcastJoinThreshold` vaut par défaut la valeur du seuil statique ; Databricks utilise sa propre conf à 30 Mo.
- **Serverless** : non modifiable → hint. `spark.sql.broadcastTimeout` = 300 s.
- Trop haut = risque d'OOM driver/executors ; trop bas = shuffles évitables. Le broadcast n'est possible que du côté **non préservé** (voir [fiche 02](02-combiner-jointures-unions.md)).

## 7. Adaptive Query Execution (AQE)
### 7.1 Ce qu'elle fait
Réoptimise le plan **pendant** l'exécution, avec les tailles réelles mesurées aux échanges (shuffle, broadcast) :
1. **Coalesce** les petites partitions post-shuffle (cible `advisoryPartitionSizeInBytes` = **64 Mo**, plancher `minPartitionSize` = 1 Mo).
2. **Convertit** un sort-merge join en **broadcast hash join** quand un côté passe sous **30 Mo** (Databricks).
3. **Découpe** les partitions skewées des **sort-merge / shuffle hash joins** en tâches de taille homogène.
4. **Propage** les relations vides (une branche sans ligne court-circuite la suite).

### 7.2 Réglages et défauts (Databricks)

| Propriété | Défaut |
|---|---|
| `spark.databricks.optimizer.adaptive.enabled` (Spark : `spark.sql.adaptive.enabled`) | `true` (Spark ≥ 3.2) |
| `spark.sql.adaptive.coalescePartitions.enabled` | `true` |
| `spark.sql.adaptive.advisoryPartitionSizeInBytes` | 64 Mo |
| `spark.sql.adaptive.coalescePartitions.minPartitionSize` | 1 Mo |
| `spark.databricks.adaptive.autoBroadcastJoinThreshold` | 30 Mo |
| `spark.sql.adaptive.skewJoin.enabled` | `true` |
| `spark.sql.adaptive.skewJoin.skewedPartitionFactor` | 5 |
| `spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes` | 256 Mo |
| `spark.databricks.adaptive.emptyRelationPropagation.enabled` | `true` |

- Une partition est **skewée** si elle dépasse **à la fois** 5 × la médiane **et** 256 Mo.

### 7.3 Ce qu'elle ne fait pas
- Pas de requêtes **streaming** ; il faut au moins un échange (shuffle) ou une sous-requête.
- Pas de skew sur les **agrégations** (`groupBy`) : la page AQE Databricks ne traite le skew que des jointures sort-merge et shuffle hash → *salting* (ajouter une clé aléatoire, agréger en deux temps).
- Pas de skew dans un broadcast join ; côtés optimisables selon le type (gauche d'un left outer oui, droite non ; full outer : aucun).
- Ne **réordonne pas** les jointures (→ statistiques + CBO).
- Peut ne pas broadcaster si trop peu de partitions sont non vides (`nonEmptyPartitionRatioForBroadcastJoin`). Un hint juste peut battre l'AQE (qui ne convertit qu'après avoir shufflé).

## 8. Serverless : ce qui reste réglable

| Conf modifiable en serverless | Défaut |
|---|---|
| `spark.sql.shuffle.partitions` | `auto` |
| `spark.sql.ansi.enabled` | `true` |
| `spark.sql.session.timeZone` | `Etc/UTC` |
| `spark.sql.legacy.timeParserPolicy` | `CORRECTED` |
| `spark.sql.files.maxPartitionBytes` | 128 Mo |
| `spark.databricks.execution.timeout` | 9000 s (notebooks) |

- Tout le reste (mémoire, `autoBroadcastJoinThreshold`, `default.parallelism`...) : non supporté.
- Pas de **Spark UI** ni de logs Spark → **query profile** ; pas d'API RDD ; `CACHE TABLE`, `spark.catalog.cacheTable`, `df.checkpoint()` non supportés ; `df.cache()` seulement avec une préversion récente (environnement serverless 5+).
- SQL warehouses : quelques confs aliasées réglables en session (ex. `SET ANSI_MODE = false`), les autres au niveau admin.

## 9. Re-mesurer (méthode attendue)
1. **Référence** : durée du run + métriques (classic : Spark UI → onglet SQL/DataFrame, Stages : nb de tâches, shuffle read/write, **spill**, durée min/médiane/max ; serverless / warehouse : **query profile**).
2. **Lire le plan** : `explain("formatted")` → type de jointure, nombre de partitions d'`Exchange`, nœuds AQE.
3. **Changer un seul paramètre** (ex. `shuffle.partitions`, hint broadcast), relancer **la même** action sur les mêmes données.
```python
import time
for p in ["50", "200", "800", "auto"]:
    spark.conf.set("spark.sql.shuffle.partitions", p)
    t0 = time.time()
    agg.write.format("noop").mode("overwrite").save()      # exécute tout sans écrire
    print(p, round(time.time() - t0, 1), "s")
```
4. **Comparer** durée, nombre de tâches, spill ; garder le changement seulement s'il améliore sans créer d'OOM. Attention au **cache disque** et au warm-up : relancer plusieurs fois.

| Symptôme | Levier |
|---|---|
| Centaines de tâches de quelques Ko | ↓ `shuffle.partitions`, `auto`, AQE coalesce |
| Peu de tâches énormes + spill | ↑ `shuffle.partitions`, nœuds plus gros |
| SortMergeJoin avec une petite dimension | `broadcast()` / hint, ↑ seuil (classic), `ANALYZE TABLE` |
| OOM driver | Nœud driver plus gros, éviter `collect`, broadcast plus petit |
| Max >> médiane sur un join | AQE skew join (déjà actif) |
| Max >> médiane sur un groupBy | Salting |
| Trop de petits fichiers en sortie | `coalesce`, optimized writes, `OPTIMIZE` |

## Tableaux de comparaison / de décision

| Paramètre | Portée | Défaut | Session ? | Serverless ? |
|---|---|---|---|---|
| `spark.sql.shuffle.partitions` | Shuffles DataFrame/SQL | 200 / `auto` | Oui | Oui |
| `spark.default.parallelism` | RDD | Total cœurs (min 2) | Non (démarrage) | Non (pas d'RDD) |
| `spark.executor.memory` | Heap executor | Dérivée du nœud (Spark : 1g) | Non | Non |
| `spark.driver.memory` | Heap driver | Dérivée du nœud (Spark : 1g) | Non | Non |
| `spark.sql.autoBroadcastJoinThreshold` | Broadcast au plan | 10 Mo | Oui (classic) | Non |
| `spark.databricks.adaptive.autoBroadcastJoinThreshold` | Broadcast AQE | 30 Mo | Oui (classic) | Non |
| `spark.sql.files.maxPartitionBytes` | Partitions de lecture | 128 Mo | Oui | Oui |

## Pièges d'examen
- Augmenter `spark.default.parallelism` pour un groupBy/join DataFrame : sans effet.
- `spark.conf.set("spark.executor.memory", "16g")` dans un notebook : sans effet.
- Régler `autoBroadcastJoinThreshold` en serverless : refusé → hint.
- Croire que 10 Mo est la seule limite : l'AQE Databricks broadcast jusqu'à 30 Mo à l'exécution, le hint au-delà.
- Baisser `shuffle.partitions` pour corriger un skew : pire.
- Croire que l'AQE corrige le skew d'un `groupBy` : jointures seulement.
- `coalesce(100)` sur un DataFrame de 10 partitions : reste à 10 ; il faut `repartition`.
- `coalesce(1)` avant l'écriture d'un gros résultat : tout le dernier stage tourne sur un seul cœur.
- `repartition` « gratuit » : c'est un shuffle complet.
- L'AQE sur une requête streaming : ne s'applique pas.
- `shuffle.partitions` ne change pas le nombre de tâches de lecture (→ `maxPartitionBytes`).

## Questions flash
1. Défaut de `spark.sql.shuffle.partitions` en Spark ? En serverless ?
<details><summary>Réponse</summary>

200 ; `auto`.
</details>

2. Quel paramètre fixe le nombre de partitions d'un `reduceByKey` RDD ?
<details><summary>Réponse</summary>

`spark.default.parallelism` (si aucun nombre n'est passé).
</details>

3. Où augmenter la mémoire des executors sur un cluster classic ?
<details><summary>Réponse</summary>

Dans la config du compute (Advanced → Spark config, `spark.executor.memory`) ou en choisissant un type de nœud plus gros ; redémarrage nécessaire.
</details>

4. Seuil de broadcast statique par défaut, et comment le désactiver ?
<details><summary>Réponse</summary>

10 Mo ; `-1`.
</details>

5. Les 4 optimisations de l'AQE ?
<details><summary>Réponse</summary>

Coalesce des partitions post-shuffle, SMJ → BHJ à l'exécution, skew join, propagation des relations vides.
</details>

6. Quand une partition est-elle considérée comme skewée par l'AQE ?
<details><summary>Réponse</summary>

Taille > 5 × médiane **et** > 256 Mo.
</details>

7. `repartition` ou `coalesce` pour passer de 2 000 à 20 partitions avant écriture ?
<details><summary>Réponse</summary>

`coalesce(20)` (pas de shuffle complet), en sachant qu'il réduit le parallélisme du stage amont ; `repartition(20)` si les partitions doivent être équilibrées.
</details>

8. Citer 3 confs Spark modifiables en serverless.
<details><summary>Réponse</summary>

`spark.sql.shuffle.partitions`, `spark.sql.ansi.enabled`, `spark.sql.session.timeZone` (aussi `legacy.timeParserPolicy`, `files.maxPartitionBytes`, `databricks.execution.timeout`).
</details>

9. Comment exécuter une requête entière pour la chronométrer sans écrire de données ?
<details><summary>Réponse</summary>

`df.write.format("noop").mode("overwrite").save()`.
</details>

10. Taille cible des partitions après coalescence AQE ?
<details><summary>Réponse</summary>

64 Mo (`spark.sql.adaptive.advisoryPartitionSizeInBytes`).
</details>

## Sources
- https://spark.apache.org/docs/latest/sql-performance-tuning.html — `shuffle.partitions` 200, `maxPartitionBytes`, `openCostInBytes`, `autoBroadcastJoinThreshold`, `broadcastTimeout`, AQE (≥ 3.2), hints de partitionnement
- https://spark.apache.org/docs/latest/configuration.html — `spark.default.parallelism`, `spark.executor.memory`, `spark.driver.memory`, `memoryOverhead`, `memory.fraction`, `driver.maxResultSize`
- https://spark.apache.org/docs/latest/tuning.html — modèle mémoire unifié
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.coalesce.html — `coalesce` sans shuffle, effet sur le parallélisme
- https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.repartition.html — `repartition`
- https://docs.databricks.com/aws/en/optimizations/aqe — fonctionnalités et défauts AQE Databricks, 30 Mo, skew sur jointures, FAQ
- https://docs.databricks.com/aws/en/spark/conf — 6 confs serverless et leurs défauts, `SET` / `spark.conf.set`, Databricks SQL
- https://docs.databricks.com/aws/en/compute/configure — Spark config du compute, un executor par worker, driver = type du worker
- https://docs.databricks.com/aws/en/compute/serverless/limitations — pas de Spark UI, pas d'RDD, cache, confs
- https://docs.databricks.com/aws/en/compute/serverless/dependencies — mémoire Standard 16 Go / High 32 Go des notebooks serverless (REPL, pas la session Spark)
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-hints — hints `COALESCE`, `REPARTITION`, `REBALANCE`
