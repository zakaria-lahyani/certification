# Spark UI et query profile (skew, spill, shuffle) — Databricks DE Associate
> Fiche détaillée du sujet « Spark UI » de la mind map de [06 — Troubleshooting et optimisation](../06-troubleshooting-optimization.md). Section(s) du guide officiel : **6.3** *Identify common performance bottlenecks such as data skew, shuffling, and disk spilling by interpreting stage-level metrics in the Spark UI*.

## L'essentiel en 5 lignes
- **Principe** : un stage dure autant que sa tâche la plus lente. On cherche quelle tâche traîne et pourquoi : skew, spill, shuffle ou I/O.
- Démarche officielle : **jobs timeline → stage le plus long → skew ou spill ? → I/O bound ? → autres causes**.
- **Skew** — doc : Max ≥ 1,5 × P75 ; examen : Max ≫ Median. Jointure → AQE ou broadcast ; `groupBy` → **salting**.
- **Spill** (colonnes Spill présentes) → plus de partitions (`auto`), mémoire **par cœur**. **Shuffle** (nœud `Exchange`) → broadcast de la petite table, filtrer tôt.
- **Serverless et SQL warehouses : pas de Spark UI.** On lit le **query profile** et ses **performance insights** (`DATA_SKEW`, `DATA_SPILL`, `DATA_FILE_SIZE`).

## Vocabulaire Spark à maîtriser

| Terme | Définition | Où le voir |
|---|---|---|
| **Job** | Déclenché par une **action** (`count`, `write`, `collect`, `display`…) | Onglet Jobs |
| **Stage** | Morceau d'un job sans shuffle. Une transformation *wide* (join, groupBy, distinct, repartition, window) crée une **frontière de stage** | Onglet Stages |
| **Task** | Unité de travail sur **une partition**, exécutée par un cœur d'executor | Détail du stage |
| **Partition** | Morceau des données. Nombre de tâches d'un stage = nombre de partitions | Colonne *Tasks* |
| **Shuffle** | Redistribution des données entre executors (réseau + disque) | Shuffle Read/Write, nœud `Exchange` |
| **Driver** | Planifie le travail, reçoit les résultats des actions | Onglet Executors (ligne driver) |
| **Executor** | Processus JVM sur un worker qui exécute les tâches | Onglet Executors |

- Transformations *narrow* (`filter`, `select`, `withColumn`) : pas de shuffle, même stage.
- Une tâche lente bloque tout le stage : le stage dure autant que **sa tâche la plus longue**.

## Accéder à la Spark UI
- Compute classique : page du compute → onglet **Spark UI**. Depuis un job : *Task run details* → lien vers le compute et ses logs.
- Les **logs des workers** se consultent via la Spark UI ; les logs du driver via l'onglet **Driver logs** du compute.
- Si on redémarre un compute terminé, la Spark UI affiche les informations du **nouveau** démarrage, pas l'historique du run précédent.
- ⚠️ **Serverless (notebooks, jobs, pipelines) et SQL warehouses : pas de Spark UI.** Les logs Spark ne sont pas non plus disponibles en serverless.

## La démarche officielle en 5 étapes

| Étape | Question | Page de la doc |
|---|---|---|
| 1. Jobs timeline | Jobs en échec ? Trous ? Petits jobs ? | *Jobs timeline* |
| 2. Stage le plus long | Quel stage domine ? | *Long Spark stage* |
| 3. Skew ou spill ? | Summary Metrics, colonnes de spill | *Long stage page* |
| 4. I/O bound ? | Débit par cœur ≈ 3 Mo/s ? | *Spark stage high I/O* |
| 5. Autres causes | Petits fichiers, UDF, cartesian, explosion | *Slow stage with little I/O* |

**Jobs timeline** (onglet Jobs → *Event Timeline*) :
- **Jobs en échec ou executors retirés** : statut rouge → page *Failing jobs or executors removed*.
- **Trous** d'**une minute ou plus** au milieu d'un pipeline : à investiguer (le driver travaille seul : code Python local, `collect`, listing de fichiers…). Les trous courts sont normaux (le driver coordonne). Sur un cluster qui tourne en continu, un trou peut être une pause entre deux workloads.
- **Beaucoup de petits jobs** (quelques secondes ou moins) : page *Many small Spark jobs*.
- **Un ou quelques jobs longs** dominent : trier par durée, cliquer le plus long, puis son stage le plus long.
- Un job apparaît « en cours » dès sa soumission : des jobs soumis en parallèle semblent démarrer ensemble, c'est normal.

## Onglets de la Spark UI

| Onglet | Ce qu'on y lit | Symptôme typique |
|---|---|---|
| **Jobs** | Timeline, durée par job, jobs en échec | Trous = driver occupé ; rouge = échec |
| **Stages** | Durée, nombre de tâches, Input, Output, Shuffle Read/Write, spill | Stage dominant, spill |
| **Détail d'un stage** | *Summary Metrics*, liste des tâches, DAG du stage, *Associated Job Ids* | Skew (doc : Max ≥ 1,5 × P75 ; examen : Max ≫ Median), spill |
| **Executors** | Cœurs, mémoire, **GC time** (rouge s'il dépasse 10 % du temps de tâche), tâches en échec, shuffle, logs stdout/stderr | Pression mémoire, executors perdus |
| **SQL / DataFrame** | Plan physique en graphe avec métriques par opérateur | `Exchange` énorme, type de jointure, nœuds AQE |
| Storage | Données en cache | Cache inutile qui prend la mémoire |
| Environment | Configuration Spark effective | Vérifier `spark.sql.shuffle.partitions`, seuils |

## Summary Metrics d'un stage
Le détail d'un stage affiche un tableau **Min / 25th percentile / Median / 75th percentile / Max** pour chaque métrique de tâche :

| Métrique | Ce qu'elle révèle |
|---|---|
| **Duration** | Skew — doc : Max ≥ 1,5 × P75 ; examen : Max ≫ Median |
| GC Time | Pression mémoire |
| Input Size / Records | Lecture déséquilibrée, gros fichiers |
| **Shuffle Read Size / Records** | Une partition de shuffle énorme = clé chaude |
| Shuffle Write Size / Records | Volume envoyé au stage suivant |
| **Spill (Memory)** | Taille **désérialisée** (en mémoire) des données évacuées |
| **Spill (Disk)** | Taille **sérialisée** de ces mêmes données sur disque |
| Peak Execution Memory | Mémoire d'exécution maximale d'une tâche |

**Lecture** :
- Stage sain : **P75 ≈ Max**.
- **Skew** — règle unique : **doc : Max ≥ 1,5 × P75 ; examen : Max ≫ Median**. La doc dit : « *If the Max duration exceeds the 75th percentile by 50% or more, the stage might have skew* » ; les questions d'examen donnent plutôt un écart énorme avec la médiane (30 s contre 10 min). Même lecture sur Shuffle Read : Max 5 Go contre médiane 400 Mo = clé chaude.
- **Spill** : les statistiques de spill n'apparaissent (en haut de la page du stage et dans les Summary Metrics) **que si le stage a spillé** ; pas de colonne Spill = pas de spill. Spill dans **toutes** les tâches (médiane ≈ max) = partitions trop grosses ; spill seulement sur la tâche max = skew.
- Stage à **une seule tâche** : page dédiée *Long Spark stage with one task* (souvent une fenêtre sans `PARTITION BY`, un fichier non splittable, un `coalesce(1)`).
- Retour au job : en haut de la page du stage, **Associated Job Ids**.

## Skew (données déséquilibrées)
**Définition** : données inégalement réparties entre partitions. Une clé « chaude » (souvent `NULL`, un client géant, une valeur par défaut) concentre les lignes dans **une** partition, traitée par **une** tâche.

**Signes** : la requête semble bloquée sur les dernières tâches (ex. 197/200 terminées) ; sur Duration et Shuffle Read, doc : Max ≥ 1,5 × P75 ; examen : Max ≫ Median ; insight `DATA_SKEW` dans le query profile.

**Remèdes selon le cas** :

| Cas | Remède | Détail |
|---|---|---|
| Jointure sort-merge / shuffle hash | **AQE skew join** (actif par défaut) | Découpe la partition géante. Partition skewed si > **5 × médiane** **et** > **256 Mo** |
| Jointure avec une petite table | **Broadcast join** | Plus de shuffle côté gros, donc plus de skew |
| Agrégation `groupBy` | **Salting** + 2e agrégation | L'AQE ne fait rien pour une agrégation |
| Clés `NULL` | Filtrer ou traiter à part | Les `NULL` ne matchent jamais dans une inner join |
| Écriture | Hint `REBALANCE` | Nécessite l'AQE |
| Layout de la table source | Liquid clustering | Voir [Liquid clustering](03-liquid-clustering.md) |
| Partitions sous les seuils AQE | Ajuster `skewedPartitionFactor` / `skewedPartitionThresholdInBytes` | — |

**AQE skew join par type de jointure** :

| Type de jointure | Côté optimisé |
|---|---|
| `INNER`, `CROSS` | Les deux côtés |
| `LEFT OUTER`, `LEFT SEMI`, `LEFT ANTI` | Gauche seulement |
| `RIGHT OUTER` | Droite seulement |
| `FULL OUTER` | Aucun |
| Broadcast join | **Jamais** (pas de shuffle à découper) |

**Salting d'une agrégation** :
```python
from pyspark.sql import functions as F
N = 16
salted  = df.withColumn("salt", (F.rand() * N).cast("int"))
partial = salted.groupBy("customer_id", "salt").agg(F.sum("amount").alias("s"))
result  = partial.groupBy("customer_id").agg(F.sum("s").alias("amount"))
```

**Salting d'une jointure** (si l'AQE ne suffit pas) :
```python
N = 16
big   = big.withColumn("salt", (F.rand() * N).cast("int"))
small = small.withColumn("salt", F.explode(F.sequence(F.lit(0), F.lit(N - 1))))
joined = big.join(small, ["customer_id", "salt"]).drop("salt")
```

**Hint SKEW** (page archivée, l'AQE le rend facultatif) :
```sql
SELECT /*+ SKEW('orders', 'o_custId', 0) */ *
FROM orders o JOIN customers c ON o.o_custId = c.c_custId;
```

**Ce qui ne marche pas** :
- `repartition(n, "clé_chaude")` : la même clé va toujours dans la même partition.
- Ajouter des workers : la grosse tâche reste seule sur un cœur.
- Baisser `spark.sql.shuffle.partitions` : les partitions grossissent.
- Nuance : `sum` et `count` font une agrégation partielle côté map, ce qui amortit le skew. Il fait le plus mal avec `collect_list`, les fenêtres `PARTITION BY clé` et les jointures.

## Spill
**Définition** : quand la **mémoire d'exécution** (shuffles, jointures, tris, agrégations) manque, Spark écrit des données sur disque, puis les relit. C'est **lent mais ça passe**. Le plus fréquent pendant les shuffles.

**Où le voir** : en haut de la page du stage (stats de spill), colonnes *Spill (Memory)* et *Spill (Disk)* des Summary Metrics, métrique *spill size* d'un opérateur dans le DAG SQL ; insight `DATA_SPILL` en serverless/SQL.

**Remèdes officiels** :
1. `spark.sql.shuffle.partitions = auto` (ou une valeur plus haute) : partitions plus petites.
2. Réduire les données en mémoire : filtrer et projeter tôt, moins de colonnes larges.
3. Plus de mémoire d'executor, ou des workers moins nombreux et plus gros pour l'ETL batch complexe. C'est la **mémoire par cœur** qui compte.
4. Streaming : limiter la taille des micro-batchs (`maxFilesPerTrigger`, `maxBytesPerTrigger`).
5. Corriger le skew si le spill est concentré sur une tâche.

```python
spark.conf.set("spark.sql.shuffle.partitions", "auto")   # autorisé aussi en serverless
```

Calcul de tête : 1,8 To shufflés / 200 partitions ≈ 9 Go par tâche → spill garanti. Avec `auto`, l'AQE dimensionne à partir du plan et de la taille d'entrée.

**Spill ≠ OOM** : le spill dégrade ; l'OOM fait échouer la tâche (voir [Compute](05-troubleshooting-compute.md)).

## Shuffle
**Définition** : redistribution des lignes par clé entre executors. Coûteux : sérialisation, réseau, disque. Il apparaît comme un nœud **`Exchange`** (ex. `Exchange hashpartitioning(customer_id, 200)`) et dans les colonnes Shuffle Read/Write.

**Opérations qui shufflent** : `join` (sauf broadcast), `groupBy`, `distinct`, `orderBy`, fenêtres, `repartition`.

**Remèdes** :
- **Broadcast** de la petite table : chaque executor en reçoit une copie, plus d'`Exchange` côté gros.
```python
from pyspark.sql.functions import broadcast
facts.join(broadcast(countries), "country_code")
```
```sql
SELECT /*+ BROADCAST(c) */ * FROM facts f JOIN countries c ON f.country_code = c.code;
```
- Seuils : statique `spark.sql.autoBroadcastJoinThreshold` (10 Mo par défaut dans Spark) ; à l'exécution, l'AQE convertit en broadcast sous `spark.databricks.adaptive.autoBroadcastJoinThreshold` (**30 Mo**). Le hint reste utile : il est appliqué **avant** l'exécution, alors que l'AQE ne bascule qu'après avoir shufflé les deux côtés.
- Côté non broadcastable : le côté gauche d'une `LEFT OUTER JOIN` ne peut pas être broadcasté.
- Filtrer avant les jointures et agrégations, pré-agréger.
- Supprimer les `repartition` inutiles ; préférer `coalesce` pour réduire le nombre de partitions sans shuffle.
- `spark.sql.shuffle.partitions = auto` pour dimensionner le shuffle.

## Stage limité par les I/O (I/O bound)
- À examiner **après** avoir écarté skew et spill.
- Repère de la doc : **un cœur lit et écrit environ 3 Mo/s**. Calcul : plus grande valeur I/O du stage ÷ nombre total de cœurs ÷ durée du stage en secondes. Si on tombe vers **3 Mo/s par cœur**, le stage est probablement I/O bound.
- **Input élevé** : tables Delta, **liquid clustering** pour le data skipping, Photon, requête plus sélective, disk cache, dynamic file pruning, cluster plus gros ou serverless.
- **Output élevé** : éviter les réécritures inutiles (MERGE optimisés, **deletion vectors**), Photon, cluster plus gros.
- **Shuffle élevé** : `spark.sql.shuffle.partitions = auto`.

## Autres causes d'un stage lent (peu d'I/O)

| Cause | Signe | Remède |
|---|---|---|
| Lecture de **petits fichiers** | Des dizaines de milliers de fichiers dans le scan ; fichiers < **8 Mo** | `OPTIMIZE`, Predictive Optimization, revoir le layout (pas de partition à forte cardinalité) |
| Écriture de petits fichiers | Beaucoup de fichiers dans l'opérateur d'écriture | Predictive Optimization, optimized writes, layout |
| **UDF** lente | Nœud UDF dans le DAG ; plus rapide si on la commente | Fonctions natives ; `repartition(nb_cœurs)` si moins de tâches que de cœurs |
| Cartesian / nested loop join | Nœud correspondant dans le DAG | Vérifier la condition, range join optimization |
| **Exploding join** / `explode` | Peu de lignes en entrée, énormément en sortie | Corriger la condition de jointure, réduire les entrées |

Les durées affichées sur les nœuds du DAG SQL sont **cumulées** (somme du temps de toutes les tâches), pas du temps réel écoulé.

## Onglet SQL / DataFrame et plans
Nœuds à reconnaître :

| Nœud | Sens |
|---|---|
| `Scan` / `PhotonScan` | Lecture (fichiers lus, élagués, octets) |
| `Filter`, `Project` | Filtre, projection |
| **`Exchange`** | **Shuffle** |
| `BroadcastExchange` + `BroadcastHashJoin` | Broadcast join |
| `SortMergeJoin` (`isSkew=true` si l'AQE a découpé) | Jointure par tri-fusion |
| `ShuffledHashJoin` | Jointure par hachage après shuffle |
| `HashAggregate` (partial puis final) | Agrégation en deux phases |
| `AdaptiveSparkPlan isFinalPlan=true` | Plan AQE final (après exécution) |
| `CustomShuffleReader` *Coalesced* (nom de la doc Databricks) / `AQEShuffleRead` (Spark 3.2+) | Partitions fusionnées par l'AQE |
| `LocalTableScan` vide | Relation vide propagée par l'AQE |

```python
df.explain(mode="formatted")   # plan initial et courant ; stats isRuntime=false (estimées) / true (mesurées)
```
```sql
EXPLAIN FORMATTED SELECT ...;  -- n'exécute pas la requête : plan initial seulement
```

## AQE (exécution adaptative des requêtes)
Actif par défaut sur Databricks (`spark.databricks.optimizer.adaptive.enabled = true`). Ne s'applique pas aux requêtes **streaming**. Il faut au moins un exchange (join, agrégat, fenêtre) ou une sous-requête.

| Fonction | Effet | Trace dans le plan |
|---|---|---|
| Changement de jointure | Sort-merge → broadcast hash join à l'exécution | Nœud de jointure différent du plan initial |
| Coalesce | Fusionne les petites partitions après shuffle | `CustomShuffleReader` / `AQEShuffleRead` *Coalesced* |
| Skew join | Découpe les partitions géantes (SMJ, SHJ) | `SortMergeJoin isSkew=true` |
| Relations vides | Propage les résultats vides | `LocalTableScan` vide |

| Configuration | Défaut |
|---|---|
| `spark.sql.shuffle.partitions` | `200` (peut valoir `auto`) |
| `spark.databricks.adaptive.autoBroadcastJoinThreshold` | `30MB` |
| `spark.sql.adaptive.coalescePartitions.enabled` | `true` |
| `spark.sql.adaptive.advisoryPartitionSizeInBytes` | `64MB` |
| `spark.sql.adaptive.coalescePartitions.minPartitionSize` | `1MB` |
| `spark.sql.adaptive.skewJoin.enabled` | `true` |
| `spark.sql.adaptive.skewJoin.skewedPartitionFactor` | `5` |
| `spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes` | `256MB` |

- L'AQE ne **réordonne pas** les jointures : pour ça, le cost-based optimizer avec des statistiques (`ANALYZE TABLE`).

## Serverless et SQL warehouses : le query profile
**Ouvrir le query profile** :
- Notebook serverless ou sur SQL warehouse : **See performance** sous la cellule → choisir la requête → **See query profile**.
- **Query History** (barre latérale) → clic sur la requête → **See query profile**.
- Jobs serverless : vue **Timeline** du run (requêtes sous chaque tâche) ou lien *Query history* de la tâche.
- Pipelines Lakeflow : onglet **Query History** du pipeline.

**Contenu** :
- Panneau de détails : statut, compute, durée **wall-clock**, **aggregated task time** (peut dépasser largement la durée réelle si beaucoup de tâches en parallèle), I/O, avec une icône de filtre donnant le **pourcentage de données élaguées** au scan.
- **DAG des opérateurs** : métrique affichable **Time spent**, **Memory peak** ou **Rows**. Clic sur un opérateur = détails.
- Onglet **Top operators** (*See longest operators for this query*) : les opérateurs les plus coûteux. C'est le point de départ.
- Onglet **Performance insights**.
- **Verbose mode** (menu kebab) pour afficher les métriques masquées.
- Partage : **Share** (URL, si l'autre a CAN MANAGE sur la requête) ou **Download** en JSON, puis *Import query profile (JSON)*.
- Droits : propriétaire de la requête, ou **CAN MONITOR** sur le SQL warehouse.
- Pas de profile pour une requête servie par le **query cache** (modifier la requête, par exemple le `LIMIT`).

**Performance insights utiles** :

| Insight | Sens | Remède |
|---|---|---|
| `DATA_SKEW` | Données mal réparties | Salting, pré-agrégation |
| `DATA_SPILL` | Spill sur disque | Warehouse plus gros, moins de lignes/colonnes |
| `DATA_FILE_SIZE` | Beaucoup de petits fichiers lus | Predictive Optimization, `OPTIMIZE`, liquid clustering |
| `EXPLODING_JOIN` | La jointure produit bien plus de lignes qu'elle n'en lit | Corriger la condition |
| `SELECTIVE_JOIN` | La jointure élimine presque tout | Filtrer avant |
| `WIDE_PROJECTION` | `SELECT *` | Ne lire que les colonnes utiles |
| `COVERAGE_STATS_DELTA` | Stats de data skipping manquantes | Collecter les stats |
| `COVERAGE_FILTER_KEYS_CLUSTERING` | Les clés de clustering ne sont pas filtrées | Filtrer sur les clés |
| `MANUAL_DATA_LAYOUT` | Layout manuel | Table managée + PO + `CLUSTER BY AUTO` |
| `EXCESSIVE_QUEUE_TIME` | Attente dans la file du warehouse | Plus de clusters max |
| `COMPUTE_SIZE` | Job serverless limité par la taille de son compute | Compute serverless plus gros |

**Confs Spark modifiables en serverless (notebooks et jobs)** : seulement `spark.sql.shuffle.partitions` (défaut `auto`), `spark.sql.files.maxPartitionBytes` (128 Mo), `spark.sql.ansi.enabled` (`true`), `spark.sql.session.timeZone` (`Etc/UTC`), `spark.sql.legacy.timeParserPolicy` (`CORRECTED`), `spark.databricks.execution.timeout` (9000 s, notebooks seulement).

## Tableaux de comparaison / de décision

| Symptôme | Où regarder | Diagnostic | Fix |
|---|---|---|---|
| 1 tâche à 10 min, les autres à 30 s | Stage → Summary Metrics | Skew | Join : AQE / broadcast ; groupBy : salting |
| Spill (Disk) dans toutes les tâches | Stage details | Partitions trop grosses | `shuffle.partitions=auto` ou plus, mémoire par cœur |
| Spill sur la seule tâche max | Summary Metrics | Skew | Traiter le skew |
| `Exchange` énorme des deux côtés, tâches équilibrées | Onglet SQL | Shuffle évitable | Broadcast de la petite table |
| Milliers de tâches minuscules | Stage, `DATA_FILE_SIZE` | Petits fichiers | `OPTIMIZE`, PO, liquid clustering |
| Trou d'une minute entre jobs | Jobs timeline | Driver occupé | Rester distribué, éviter le code local |
| GC time en rouge | Executors | Pression mémoire | Plus de mémoire par cœur, moins de cache |
| Rows out ≫ rows in sur une jointure | DAG / `EXPLODING_JOIN` | Mauvaise condition | Corriger la jointure |
| ≈ 3 Mo/s par cœur | Calcul I/O | I/O bound | Data skipping, liquid clustering, Photon |

| Problème | Skew | Spill | Shuffle |
|---|---|---|---|
| Signe | Doc : Max ≥ 1,5 × P75 ; examen : Max ≫ Median | Colonnes Spill présentes | `Exchange`, gros Shuffle Read/Write |
| Plus de partitions ? | ❌ (la clé reste groupée) | ✅ | Ça dépend (`auto`) |
| Plus de workers ? | ❌ | Partiellement (mémoire par cœur) | ❌ en soi |
| Broadcast ? | ✅ si petite table | Indirect | ✅ |
| AQE automatique ? | Joins seulement | Coalesce, `auto` | Conversion en broadcast |

## Pièges d'examen
- Compter sur l'AQE pour le skew d'un `groupBy` : il ne traite que les **jointures**.
- Croire que l'AQE optimise le skew d'un **broadcast join** : jamais.
- Agrandir le cluster face au skew.
- Baisser `spark.sql.shuffle.partitions` face au skew ou au spill.
- `repartition(n, "clé_chaude")` pour corriger un skew.
- Confondre spill et OOM.
- Lire la colonne **Median** seule : le skew se voit sur **Max**.
- Prendre `EXPLAIN` SQL pour le plan final : il ne montre que le plan initial.
- Chercher la Spark UI d'un notebook **serverless** ou d'un SQL warehouse.
- Saler une jointure dont les tâches sont équilibrées : on ajoute du travail sans rien gagner.
- Penser que `OPTIMIZE` d'une petite dimension supprime le shuffle d'une jointure.

## Questions flash
1. Quelle règle permet de repérer un skew dans les Summary Metrics ?
<details><summary>Réponse</summary>

Doc : Max ≥ 1,5 × P75 (la durée max dépasse le 75e percentile d'au moins 50 %) ; examen : Max ≫ Median.
</details>

2. Quels types de jointure l'AQE skew join gère-t-il ?
<details><summary>Réponse</summary>

Sort-merge join et shuffle hash join. Jamais le broadcast join, et rien pour les agrégations.
</details>

3. Quelles deux conditions rendent une partition « skewed » pour l'AQE ?
<details><summary>Réponse</summary>

Plus de 5 × la taille médiane **et** plus de 256 Mo.
</details>

4. Différence entre *Spill (Memory)* et *Spill (Disk)* ?
<details><summary>Réponse</summary>

Même données évacuées : taille désérialisée en mémoire pour l'une, taille sérialisée sur disque pour l'autre.
</details>

5. Premier remède au spill selon la doc ?
<details><summary>Réponse</summary>

`spark.sql.shuffle.partitions = auto` (ou plus de partitions).
</details>

6. Quel nœud du plan correspond à un shuffle ?
<details><summary>Réponse</summary>

`Exchange`.
</details>

7. Quelle est la trace de l'AQE coalesce dans le plan ?
<details><summary>Réponse</summary>

`CustomShuffleReader` avec la propriété *Coalesced* (doc Databricks), `AQEShuffleRead` dans les plans Spark 3.2+.
</details>

8. Que regarde-t-on dans la jobs timeline ?
<details><summary>Réponse</summary>

Jobs ou executors en échec (rouge), trous d'une minute ou plus, multitude de petits jobs, jobs longs dominants.
</details>

9. Sur serverless, où trouve-t-on l'équivalent de la Spark UI ?
<details><summary>Réponse</summary>

Le query profile (See performance → requête → See query profile), avec Top operators et performance insights.
</details>

10. Quel repère de débit indique un stage I/O bound ?
<details><summary>Réponse</summary>

Environ 3 Mo/s par cœur (I/O max ÷ cœurs ÷ durée).
</details>

## Sources
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/ — démarche de diagnostic
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/jobs-timeline — jobs timeline, trous, petits jobs
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/long-spark-stage-page — skew (Max vs P75), spill
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/long-spark-stage-io — stage I/O bound, 3 Mo/s par cœur
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/slow-spark-stage-low-io — petits fichiers, UDF, exploding join
- https://docs.databricks.com/aws/en/optimizations/aqe — fonctions et confs de l'AQE, types de jointure
- https://docs.databricks.com/aws/en/optimizations/skew-join — hint SKEW (page archivée)
- https://docs.databricks.com/aws/en/sql/user/queries/query-profile — query profile
- https://docs.databricks.com/aws/en/sql/user/queries/performance-insights — performance insights
- https://docs.databricks.com/aws/en/spark/conf — confs Spark modifiables en serverless
- https://docs.databricks.com/aws/en/compute/serverless/limitations — pas de Spark UI ni de logs Spark en serverless
- https://docs.databricks.com/aws/en/compute/clusters-manage — Spark UI d'un compute redémarré, logs
