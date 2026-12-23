# 6. Troubleshooting, Monitoring, and Optimization — 10 %
> Databricks DE Associate · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-06)

## Le principe
- **En une phrase :** comparer à la baseline, ouvrir le bon outil, trouver la première cause, puis corriger données, code ou config plutôt qu'ajouter des workers.
- **L'image à retenir :** un convoi avance à la vitesse du camion le plus lent. Un stage dure autant que sa tâche la plus lente, et ajouter des camions ne fait pas avancer celui qui est en panne.
- **La question à se poser à l'examen :** « Quel outil montre ce symptôme, et le correctif agit-il sur la cause (données, code, config) ou seulement sur la taille du cluster ? »

### Arbre de décision : symptôme → outil → correctif

| L'énoncé dit… | Outil à ouvrir | Réponse |
|---|---|---|
| Job plus lent qu'avant, sur moins de 60 jours | Runs → **matrix view**, puis Spark UI du run | Comparer à la baseline, ouvrir le stage le plus long |
| Tendance sur des mois, taux d'échec, dashboard | **`system.lakeflow.job_run_timeline`** | SQL sommé par `run_id` (395 jours) |
| Tâche *Upstream failed* | **Graph** du run | Corriger la tâche rouge la plus en amont, puis **Repair run** |
| Run *Timed Out* | Réglages du job ou de la tâche | Monter le **timeout**, ou optimiser |
| Une tâche à 10 min, les autres à 30 s | Stage → **Summary Metrics** | Skew. Jointure : AQE ou broadcast ; `groupBy` : **salting** |
| Colonnes Spill dans toutes les tâches | Stage → Summary Metrics | `spark.sql.shuffle.partitions = auto`, mémoire **par cœur** |
| Gros `Exchange`, petite dimension, tâches équilibrées | Onglet **SQL / DataFrame** | **Broadcast** de la petite table |
| Milliers de petits fichiers lus | Stage, insight `DATA_FILE_SIZE` | `OPTIMIZE`, **Predictive Optimization**, liquid clustering |
| Notebook ou job **serverless** à diagnostiquer | **Query profile** (pas de Spark UI) | Top operators, performance insights |
| Filtres qui changent, peu de maintenance voulue | Définition de la table | **`CLUSTER BY AUTO`** (managée UC + PO) |
| Cluster *Terminated* au démarrage | **Event log** du compute | Agir selon le code de terminaison |
| Ancienne version après `%pip` | Sortie de la cellule | `%pip` en tête + `dbutils.library.restartPython()` |
| Driver qui redémarre après `collect()` | Driver logs | Rester distribué ; des workers en plus n'y changent rien |
| `ExecutorLostFailure` | Spark UI, event log | Plus de partitions, traiter le skew, mémoire par cœur |

## Fiches détaillées par sujet
- [Lakeflow Jobs UI](06-troubleshooting-optimization/01-lakeflow-jobs-ui.md) — matrix view, statuts et DAG, Repair run, timeouts, requêtes `system.lakeflow.*`
- [Spark UI et query profile](06-troubleshooting-optimization/02-spark-ui.md) — démarche officielle, Summary Metrics, skew, spill, shuffle, AQE, query profile serverless
- [Liquid Clustering](06-troubleshooting-optimization/03-liquid-clustering.md) — `CLUSTER BY` (4 clés), `CLUSTER BY AUTO`, `OPTIMIZE FULL`, clustering on write, versions
- [Predictive Optimization](06-troubleshooting-optimization/04-predictive-optimization.md) — OPTIMIZE/VACUUM/ANALYZE, tables managées UC, héritage, facturation, system table
- [Dépannage du compute](06-troubleshooting-optimization/05-troubleshooting-compute.md) — event log et codes de terminaison, init scripts, librairies, OOM driver et executor, limites serverless

## Ce qu'il faut maîtriser

### 1. Historique des runs : comparer à la baseline
- **Jobs & Pipelines** → job → onglet **Runs**. **Matrix view** : une barre par run, **hauteur = durée**, **couleur = état** (vert succès, rouge échec, rose skipped, jaune waiting for retry, gris pending, canceled ou timed out). **List view** : error code et paramètres.
- L'UI garde **60 jours**. Au-delà (tendance, taux d'échec, dashboard) : **`system.lakeflow.*`**, **395 jours**. Un run long y est découpé en tranches horaires : on somme par `run_id`, et `result_state` n'est rempli que sur la dernière tranche.
- Forme de la courbe : hausse progressive = volume ou petits fichiers ; saut brutal = code, source ou skew ; durée bimodale = démarrage à froid ou retries ; échecs intermittents = ressource externe, spot, OOM.
- Détail, vue Runs globale et requêtes SQL : [fiche Lakeflow Jobs UI](06-troubleshooting-optimization/01-lakeflow-jobs-ui.md).

### 2. Santé des pipelines : statuts, DAG, repair, alertes
- Le statut d'un run se calcule sur les **tâches feuilles** : *Failed* si une feuille échoue ; *Succeeded with failures* si des tâches intermédiaires échouent mais que toutes les feuilles réussissent ; *Skipped* si la concurrence max est atteinte.
- Dans le **Graph**, la cause est la tâche rouge **la plus en amont**. *Upstream failed* et *Upstream canceled* = victimes, comptées comme échecs. *Excluded* = branche *At least one failed* ou *All failed* non utilisée, comptée comme **succès**.
- **Repair run** relance les tâches non réussies et leurs dépendantes, avec les réglages **actuels**. Limites : au moins 2 tâches, graphe inchangé, rien d'encore en cours, écritures idempotentes.
- **Timeout** de la tâche ou du job : dépassé → statut **Timed Out** (le timeout de tâche s'applique à chaque retry) ; **Duration warning** alerte seulement. Pour être alerté à chaque retry : notifications **sur la tâche**.
- Tableaux complets des statuts et des règles *Run if* : [fiche Lakeflow Jobs UI](06-troubleshooting-optimization/01-lakeflow-jobs-ui.md).

### 3. Spark UI : où lire chaque symptôme
- Démarche officielle : **jobs timeline → stage le plus long → skew ou spill ? → I/O bound ? → autres causes**.
- **Summary Metrics** d'un stage (Min, P25, Median, P75, Max). **Skew** — doc : Max ≥ 1,5 × P75 ; examen : Max ≫ Median. **Spill** : les colonnes *Spill (Memory)* / *Spill (Disk)* n'apparaissent que si le stage a spillé.
- Onglets : **Stages** (durées, shuffle, spill), **Executors** (GC time en rouge au-delà de 10 %), **SQL / DataFrame** (`Exchange` = shuffle, type de jointure, nœuds AQE).
- ⚠️ **Serverless et SQL warehouses : pas de Spark UI.** On ouvre le **query profile** (*See performance* sous la cellule) et ses performance insights (`DATA_SKEW`, `DATA_SPILL`, `DATA_FILE_SIZE`…).
- Détail : [fiche Spark UI et query profile](06-troubleshooting-optimization/02-spark-ui.md).

### 4. Remèdes : skew, spill, shuffle, petits fichiers

| Problème | Correctif | Ce qui ne marche pas |
|---|---|---|
| **Skew** sur une jointure | AQE skew join (sort-merge, shuffle hash ; partition > 5 × médiane **et** > 256 Mo), ou broadcast si petite table | Ajouter des workers |
| **Skew** sur un `groupBy` | **Salting** puis seconde agrégation (l'AQE ne fait rien) | `repartition(n, "clé_chaude")` |
| **Spill** | `spark.sql.shuffle.partitions = auto` ou plus, filtrer et projeter tôt, mémoire **par cœur** | Baisser `shuffle.partitions` |
| **Shuffle** coûteux | Broadcast de la petite table, filtrer avant, retirer les `repartition` inutiles | Saler des tâches équilibrées |
| **Petits fichiers** | `OPTIMIZE`, Predictive Optimization, liquid clustering | Partitionner sur une forte cardinalité |

- AQE (actif par défaut) : conversion en broadcast à l'exécution (30 Mo), coalesce des petites partitions, skew join, relations vides. Il ne traite le skew que des **jointures**.
- Serverless : 6 confs Spark seulement, dont `spark.sql.shuffle.partitions`. Code du salting, seuils AQE et nœuds du plan : [fiche Spark UI](06-troubleshooting-optimization/02-spark-ui.md).

### 5. Liquid Clustering
```sql
CREATE TABLE main.silver.events (...) CLUSTER BY (customer_id, event_date);
ALTER TABLE main.silver.events CLUSTER BY (event_type);   -- nouvelles clés, sans réécriture
OPTIMIZE main.silver.events FULL;                         -- reclusterise l'existant (DBR 16.0+)
ALTER TABLE main.gold.kpis CLUSTER BY AUTO;               -- clés choisies par Databricks
```
- **4 clés maximum**, ordre indifférent, **ni partitionnement ni `ZORDER`**. `OPTIMIZE` est incrémental ; changer les clés ne réécrit rien.
- **`CLUSTER BY AUTO`** : table **managée UC**, **DBR 15.4 LTS+**, **PO activée**. Un `CREATE OR REPLACE` sans `CLUSTER BY AUTO` le désactive.
- Versions, clustering on write, types de clés, conversion : [fiche Liquid Clustering](06-troubleshooting-optimization/03-liquid-clustering.md).

### 6. Predictive Optimization (PO)
- Lance seule **`OPTIMIZE`** (compaction et clustering incrémental, **jamais `ZORDER`**), **`VACUUM`**, **`ANALYZE`** et **`REFRESH INDEX`**.
- **Tables managées Unity Catalog uniquement** : jamais les tables externes ni les tables reçues par Delta Sharing. Plan **Premium**, compute **serverless jobs**.
- **Activée par défaut** (comptes créés depuis le 11 novembre 2024). Héritage compte → catalog → schema → table avec `ENABLE | DISABLE | INHERIT` ; historique dans `system.storage.predictive_optimization_operations_history`.
- Quand PO est active, on supprime les jobs `OPTIMIZE` / `VACUUM` / `ANALYZE` planifiés. Détail : [fiche Predictive Optimization](06-troubleshooting-optimization/04-predictive-optimization.md).

### 7. Compute qui ne démarre pas
- Onglet **Event log** du compute (60 jours) → **code de terminaison**. Capacité (changer de zone ou de type) ≠ quota (demander une hausse) ≠ init script (lire ses logs) ≠ réseau (corriger routes, pare-feu, DNS).
- Les logs d'init script ne sont lisibles après un échec de démarrage que si la **log delivery** était configurée **avant**.
- Tableau des codes de terminaison : [fiche Dépannage du compute](06-troubleshooting-optimization/05-troubleshooting-compute.md).

### 8. Conflits de librairies
- `%pip install pkg==x.y` **en tête** du notebook, puis `dbutils.library.restartPython()` : `%pip` ne redémarre pas Python, un module déjà importé garde l'ancienne version.
- Notebook-scoped (`%pip`) = ce notebook seulement, non persistant ; compute-scoped = tous les notebooks du cluster ; serverless = panneau **Environment** (pas de librairie de compute ni d'init script). Épingler les versions.
- On ne peut pas désinstaller une librairie livrée avec le DBR. Détail : [fiche Dépannage du compute](06-troubleshooting-optimization/05-troubleshooting-compute.md).

### 9. Out of memory (OOM)
- **Driver** (*The spark driver has stopped unexpectedly and is restarting*) : `collect()`, `toPandas()`, broadcast trop gros. Rester distribué ou driver plus gros ; **des workers en plus n'y changent rien**.
- **Executor** (`ExecutorLostFailure`) : skew, trop peu de partitions, UDF, fenêtre sans `PARTITION BY`. Plus de partitions, traiter le skew, **plus de mémoire par cœur** (test de la doc : la doubler).
- **Spill ≠ OOM** : le spill ralentit, l'OOM fait échouer. Avant d'accuser la mémoire, chercher dans l'event log une perte de nœuds spot.

## Mind map
```mermaid
mindmap
  root((Troubleshoot Optimize))
    Lakeflow Jobs UI
      Runs matrix view
        Durée contre baseline
        Historique UI 60 jours
      Graph du run
        Upstream failed cause en amont
        Excluded branche au repos
      Repair run échecs et aval
      Timeout tue Warning prévient
      system lakeflow 395 jours
    Spark UI
      Summary Metrics
        Skew doc Max ≥ 1,5 × P75 ; examen Max ≫ Median
        Spill colonnes présentes
      Skew
        Jointure AQE ou broadcast
        groupBy salting
      Spill plus de partitions
      Shuffle broadcast petite table
      Serverless query profile
    Liquid Clustering
      CLUSTER BY quatre clés max
      ALTER sans réécriture
      OPTIMIZE FULL pour l'historique
      CLUSTER BY AUTO
      Ni partition ni ZORDER
    Predictive Optimization
      OPTIMIZE VACUUM ANALYZE REFRESH INDEX
      Tables managées UC seulement
      Héritage compte catalog schema
      Jamais de ZORDER
    Compute
      Démarrage event log et code
      Init script log delivery
      Librairies pip restartPython
      OOM driver collect
      OOM executor skew partitions
```

## Cheat codes
- **« Une tâche obèse = skew ; toutes grasses = spill. »**
  Skew — doc : Max ≥ 1,5 × P75 ; examen : Max ≫ Median, et une machine de plus ne coupe pas la grosse tâche. Spill partout : plus de partitions (`auto`), mémoire par cœur.
- **« AQE = JOINs only. »**
  L'AQE découpe le skew des jointures sort-merge et shuffle hash ; pour un `groupBy`, c'est le **salting** puis une seconde agrégation.
- **« Upstream failed = regarde à gauche. »**
  La tâche qui porte ce statut est une victime : on corrige la tâche rouge la plus en amont, puis **Repair run**.
- **« Feuilles vertes = Succeeded with failures. »**
  Le statut d'un run se lit sur les feuilles du DAG : feuilles vertes malgré un échec au milieu = *Succeeded with failures* ; une feuille rouge = *Failed*.
- **« Timeout tue, Warning prévient. »**
  Le timeout (de la tâche ou du job) arrête l'exécution (*Timed Out*) ; l'expected duration est le seuil du *Duration warning* : dépassée, elle n'envoie qu'une alerte.
- **« Le liquide se réordonne sans vider le verre ; FULL remue le fond. »**
  `ALTER TABLE … CLUSTER BY` ne réécrit rien ; `OPTIMIZE … FULL` reclusterise l'historique.
- **« PO fait le ménage chez les locataires managés : range, jette, compte, réindexe — jamais de ZORDER. »**
  `OPTIMIZE`, `VACUUM`, `ANALYZE`, `REFRESH INDEX`, uniquement sur les tables managées UC.
- **« Collect = Crash du driver. »**
  `collect()` et `toPandas()` remplissent la mémoire du driver ; ajouter des workers n'y change rien.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 60 jours | Historique des runs dans l'UI ; rétention de l'event log du compute | Deux mois d'écran |
| 395 jours | Rétention des tables `system.lakeflow.*` | Un an et un mois |
| < 1 heure | Latence habituelle des lignes `system.lakeflow.*` | |
| 48 heures | Graphe *Finished runs count* de la vue Runs globale | |
| 3 | *System destinations* max par type d'événement de notification | |
| 2 tâches | Minimum pour un Repair run (sinon *Run now*) | |
| 1,5 × P75 | Seuil de skew de la doc (examen : Max ≫ Median) | P75 + 50 % |
| 5 × médiane et 256 Mo | Partition jugée skewed par l'AQE | Les deux conditions à la fois |
| 30 Mo / 10 Mo | Seuil de broadcast de l'AQE / seuil statique Spark | L'AQE voit plus large |
| 64 Mo | Taille cible des partitions après coalesce AQE | |
| 200 | `spark.sql.shuffle.partitions` par défaut (classique) ; `auto` sur serverless | |
| 10 % | GC time affiché en rouge dans l'onglet Executors | |
| 1 minute | Trou dans la jobs timeline qui mérite une enquête | |
| 3 Mo/s par cœur | Débit qui signale un stage I/O bound | |
| 6 | Confs Spark modifiables sur serverless | |
| 4 clés | Maximum de clés de liquid clustering | |
| 32 colonnes | Colonnes avec statistiques par défaut (une clé doit en avoir) | |
| DBR 13.3 / 15.4 / 16.0 | Écrire dans une table liquid / `CLUSTER BY AUTO` / `OPTIMIZE FULL` | Écrire, automatiser, tout refaire |
| 1 à 2 heures | Fréquence d'`OPTIMIZE` conseillée sans PO sur une table très mise à jour | |
| 7 jours | Rétention par défaut du `VACUUM` (`delta.deletedFileRetentionDuration`) | Une semaine |
| ~12 heures | Délai d'arrivée des lignes dans la system table de PO | |
| 11 novembre 2024 | PO activée par défaut pour les nouveaux comptes | |

## Pièges d'examen
- Compter sur l'AQE pour le skew d'une **agrégation** : il ne gère que les **jointures**.
- Agrandir le cluster face à un skew : la tâche géante reste seule et tout aussi lente.
- Réduire `spark.sql.shuffle.partitions` face au skew ou au spill : les partitions grossissent, c'est pire.
- `repartition(n, "clé_chaude")` pour corriger un skew : la clé chaude reste dans une seule partition.
- Lire la colonne Median seule : le skew se voit sur la ligne **Max**.
- Confondre **Timed Out** (timeout de la tâche ou du job) avec l'**auto-termination** du cluster (inactivité d'un all-purpose).
- Confondre **Timeout** (arrête le run) et **Duration warning** (alerte seulement).
- Chercher la cause d'un *Upstream failed* dans la tâche qui porte ce statut : la cause est **en amont**.
- Croire qu'*Excluded* signale une erreur : c'est une branche de gestion d'échec qui n'a pas servi, comptée comme un succès.
- Relancer **tout** le job après un échec en fin de DAG : **Repair run** ne relance que ce qui a échoué et l'aval.
- Chercher 6 mois d'historique dans l'UI des runs : elle garde 60 jours. Il faut les system tables.
- Activer PO sur une **table externe** : PO ne s'applique qu'aux tables managées UC.
- Attendre de PO qu'elle fasse du `ZORDER` : elle ne le fait jamais.
- Combiner liquid clustering avec `PARTITIONED BY` ou `ZORDER` : incompatible.
- Croire que changer les clés de clustering réécrit toute la table immédiatement : il faut `OPTIMIZE … FULL`.
- Mettre plus de 4 clés de clustering.
- `CLUSTER BY AUTO` sur une table externe, avec PO désactivée ou en DBR < 15.4 LTS ; ou un `CREATE OR REPLACE` qui l'oublie.
- Chercher la Spark UI d'un notebook serverless : elle n'existe pas, il faut le **query profile**.
- Chercher la cause d'un échec de démarrage dans la Spark UI : c'est l'**event log** ; et la log delivery doit être configurée **avant** pour lire les logs d'init script.
- Faire `%pip install` au milieu du notebook sans `dbutils.library.restartPython()`.
- Installer une librairie de compute ou un init script sur serverless : impossible, on passe par l'Environment ou `%pip`.
- Ajouter des workers pour un OOM du **driver**.
- Confondre spill (lent) et OOM (échec).

## Lab guidé
**Durée** : 50–60 min. **Environnement** : Databricks **Free Edition**.
- Limites : **serverless uniquement**, donc **pas de Spark UI**. On observe avec le **query profile** et avec `spark_partition_id()`.
- Maximum 5 tâches de job concurrentes. Accès Internet sortant restreint (PyPI est normalement accessible pour `%pip`).
- Avec un cluster classique (essai Azure/AWS), les mêmes étapes se vérifient dans la **Spark UI**.

### A. Skew et salting (15 min)
1. Créer un notebook serverless et le schéma :
```sql
CREATE SCHEMA IF NOT EXISTS workspace.lab06;
```
2. Générer 10 M de lignes, dont 80 % sur `customer_id = 0` :
```python
from pyspark.sql import functions as F
n = 10_000_000
(spark.range(n)
   .withColumn("customer_id", F.when(F.rand(1) < 0.8, F.lit(0)).otherwise((F.rand(2) * 100_000).cast("int")))
   .withColumn("amount", F.round(F.rand(3) * 100, 2))
   .write.mode("overwrite").saveAsTable("workspace.lab06.sales"))
sales = spark.table("workspace.lab06.sales")
```
3. Mesurer la taille des partitions après un shuffle sur la clé. C'est l'équivalent de la colonne Shuffle Read des Summary Metrics :
```python
def part_stats(df, *keys):
    p = df.repartition(64, *keys).groupBy(F.spark_partition_id().alias("pid")).count()
    p.agg(F.min("count").alias("min"), F.expr("percentile(count,0.5)").alias("median"),
          F.expr("percentile(count,0.75)").alias("p75"), F.max("count").alias("max")).show()
part_stats(sales, "customer_id")
```
   👉 **Attendu** : max ≈ 8 M contre une médiane d'environ 30 k. C'est un skew massif.
4. Lancer une agrégation non combinable sur la clé chaude, puis ouvrir le query profile (**See performance** sous la cellule → requête → **See query profile**) :
```python
(sales.groupBy("customer_id").agg(F.size(F.collect_list("amount")).alias("n"))
      .write.mode("overwrite").saveAsTable("workspace.lab06.agg_skewed"))
```
   👉 **Attendu** : la majeure partie du temps tombe sur l'opérateur d'agrégation ou de shuffle. Un insight `DATA_SKEW` peut apparaître dans *Performance insights* (pas garanti sur un si petit volume). Sur un cluster classique : Spark UI → Stages → Summary Metrics, skew visible sur Duration et Shuffle Read (doc : Max ≥ 1,5 × P75 ; examen : Max ≫ Median).
5. Saler et remesurer :
```python
SALT = 32
salted = sales.withColumn("salt", (F.rand(4) * SALT).cast("int"))
part_stats(salted, "customer_id", "salt")
```
   👉 **Attendu** : le max tombe autour de 250–500 k. La charge est répartie.
6. Agréger en deux passes et vérifier qu'on obtient le même résultat :
```python
partial = salted.groupBy("customer_id", "salt").agg(F.sum("amount").alias("s"))
result  = partial.groupBy("customer_id").agg(F.sum("s").alias("amount"))
ref     = sales.groupBy("customer_id").agg(F.sum("amount").alias("amount"))
print(result.exceptAll(ref).count())   # 0 attendu, à l'arrondi flottant près
```
7. Activer le réglage auto des partitions de shuffle (c'est l'une des 6 confs autorisées sur serverless) :
```python
spark.conf.set("spark.sql.shuffle.partitions", "auto")
```

### B. Liquid clustering et OPTIMIZE (15 min)
8. Créer une table clusterisée :
```sql
CREATE OR REPLACE TABLE workspace.lab06.events CLUSTER BY (customer_id) AS
SELECT id AS event_id, CAST(rand() * 100000 AS INT) AS customer_id,
       date_add('2026-01-01', CAST(rand() * 365 AS INT)) AS event_date,
       element_at(array('click','view','buy'), CAST(rand() * 3 AS INT) + 1) AS event_type
FROM range(5000000);
DESCRIBE DETAIL workspace.lab06.events;   -- clusteringColumns = ["customer_id"], noter numFiles
```
9. Faire 5 petits appends (exécuter 5 fois), puis compacter :
```sql
INSERT INTO workspace.lab06.events
SELECT id + 10000000, CAST(rand() * 100000 AS INT), current_date(), 'view' FROM range(20000);
DESCRIBE DETAIL workspace.lab06.events;   -- numFiles a augmenté
OPTIMIZE workspace.lab06.events;
DESCRIBE HISTORY workspace.lab06.events;  -- ligne OPTIMIZE : numRemovedFiles / numAddedFiles
```
   👉 **Attendu** : `numFiles` diminue après `OPTIMIZE`.
10. Changer les clés, puis reclusteriser l'historique :
```sql
ALTER TABLE workspace.lab06.events CLUSTER BY (event_date, customer_id);
OPTIMIZE workspace.lab06.events FULL;
```
11. Vérifier les incompatibilités (on **attend une erreur** à chaque commande) :
```sql
OPTIMIZE workspace.lab06.events ZORDER BY (customer_id);
CREATE TABLE workspace.lab06.bad (a INT, d DATE) PARTITIONED BY (d) CLUSTER BY (a);
CREATE TABLE workspace.lab06.bad2 (a INT, b INT, c INT, d INT, e INT) CLUSTER BY (a, b, c, d, e);
```
12. Passer en automatique et contrôler PO :
```sql
ALTER TABLE workspace.lab06.events CLUSTER BY AUTO;
SHOW TBLPROPERTIES workspace.lab06.events;     -- clusterByAuto = true
DESCRIBE SCHEMA EXTENDED workspace.lab06;      -- Predictive Optimization : ENABLE (inherited…)
SELECT * FROM system.storage.predictive_optimization_operations_history
WHERE table_name = 'events' ORDER BY start_time DESC;
```
   Si la system table est vide ou inaccessible (possible en Free Edition), passer à la suite : PO est **asynchrone** et ses lignes arrivent en général sous 12 heures.
13. Lancer `SELECT count(*) FROM workspace.lab06.events WHERE customer_id = 42 AND event_date = '2026-03-01'`, puis ouvrir le query profile. 👉 **Attendu** : sur le scan, l'icône de filtre indique un fort pourcentage de fichiers **élagués** (pruned).

### C. Conflit de librairies (10 min)
14. Noter la version installée : `import requests; print(requests.__version__)`
15. Provoquer un conflit de résolution :
```python
%pip install requests==2.28.2 "urllib3>=2.0"
```
   👉 **Attendu** : pip échoue (*ResolutionImpossible* / *conflicting dependencies*), car requests 2.28.2 exige `urllib3<1.27`.
16. Installer une version compatible **sans redémarrer**, puis relire la version :
```python
%pip install requests==2.31.0
```
```python
import requests; print(requests.__version__)   # souvent encore l'ancienne version : module déjà chargé
```
17. Redémarrer Python dans une cellule seule, puis réimporter :
```python
dbutils.library.restartPython()
```
```python
import requests; print(requests.__version__)   # 2.31.0
```
18. Fixer la correction proprement : ajouter `requests==2.31.0` dans le panneau **Environment** (dépendances) du notebook, puis appliquer. Ouvrir ensuite une nouvelle session pour constater qu'une installation `%pip` seule n'est **pas** persistante.

### D. Historique de runs, DAG et repair (15 min)
19. Créer un notebook `lab06_task` :
```python
dbutils.widgets.text("fail", "false"); dbutils.widgets.text("sleep", "0")
import time; time.sleep(int(dbutils.widgets.get("sleep")))
if dbutils.widgets.get("fail") == "true":
    raise Exception("Échec volontaire")
print("OK")
```
20. Créer un job `lab06_job` (compute serverless), où chaque tâche pointe vers `lab06_task` :
    - `ingest` ;
    - `transform` (dépend de `ingest`, paramètre `fail=true`) ;
    - `publish` (dépend de `transform`, *Run if* = All succeeded) ;
    - `on_error` (dépend de `transform`, *Run if* = At least one failed) ;
    - `audit` (dépend de `ingest`, *Run if* = At least one failed).
21. Lancer **Run now** deux fois. 👉 **Attendu** dans la matrix view :
    - `transform` = **Failed** ;
    - `publish` = **Upstream failed** ;
    - `on_error` = **Succeeded** ;
    - `audit` = **Excluded** ;
    - run = **Failed** (une feuille est en échec).
22. Passer `fail=false` sur `transform`, puis cliquer **Repair run** sur le dernier run. 👉 **Attendu** : seules `transform` et `publish` sont relancées.
23. Sur `ingest`, mettre `sleep=120` avec un **timeout de 60 s**, et une *expected duration* de 30 s sur le job. Relancer. 👉 **Attendu** : une alerte **duration warning**, puis `ingest` = **Timed Out**. `transform` et `publish` passent en *Upstream failed* ; les branches *At least one failed* (`audit`, `on_error`) s'exécutent normalement.
24. Comparer les barres de *Run total duration* (hauteur et couleur), puis passer en **list view** : error code, durée.
25. Optionnel : lancer la requête « baseline et dernier run » de la [fiche Lakeflow Jobs UI](06-troubleshooting-optimization/01-lakeflow-jobs-ui.md) sur `system.lakeflow.job_run_timeline`. Les lignes arrivent en général en moins d'une heure (plus longtemps sur un workspace neuf). Si l'accès aux system tables est refusé, sauter l'étape.
26. Nettoyage : `DROP SCHEMA workspace.lab06 CASCADE;`, puis supprimer le job.

## Questions d'entraînement

**Q1.** *(Objective: run history trends)* A data engineer must show that a nightly job's runtime has grown steadily over the last 5 months and compute its failure rate for a quarterly review. Which approach provides this data?
- A. Open the job's Runs tab and read the matrix view's Run total duration bars
- B. Query `system.lakeflow.job_run_timeline`, aggregating duration per `run_id` and grouping by month
- C. Read the compute event log of the job cluster
- D. Open the Spark UI Jobs timeline of the most recent run
<details><summary>Réponse</summary>

**B.** Les system tables `system.lakeflow.*` gardent 395 jours et permettent de calculer durées et taux d'échec en SQL. Attention : les lignes sont découpées par heure, il faut donc sommer par `run_id`.
- A : l'UI des runs ne garde que **60 jours**, ce qui ne couvre pas 5 mois.
- C : l'event log décrit le cycle de vie du cluster, pas les durées des runs, et il ne garde que 60 jours.
- D : la Spark UI ne montre qu'un seul run, sans historique.
</details>

**Q2.** *(Objective: Jobs UI, DAG, upstream blockers)* A job has tasks `extract → clean → [load, notify_failure]`. In the latest run, `extract` succeeded, `clean` failed, `load` shows **Upstream failed** and `notify_failure` (Run if: At least one failed) succeeded. The bug in `clean` has been fixed. What is the most efficient next step?
- A. Edit `load`, because its status shows where the error is
- B. Click Run now to rerun the whole job
- C. Use Repair run to rerun `clean` and its dependent `load`
- D. Delete `notify_failure`, because it caused the run to fail
<details><summary>Réponse</summary>

**C.** Repair run relance uniquement les tâches non réussies et leurs dépendantes, avec les réglages actuels (le code corrigé). `extract` n'est pas relancé.
- A : *Upstream failed* signale une victime ; la cause est `clean`.
- B : Run now marche aussi, mais il relance `extract` pour rien (temps et coût).
- D : `notify_failure` est une branche de gestion d'erreur qui a fonctionné normalement ; ce n'est pas elle qui a fait échouer le run.
</details>

**Q3.** *(Objective: job statuses)* A run shows the status **Succeeded with failures**. What does this indicate?
- A. Some tasks failed, but every leaf task of the DAG succeeded
- B. All tasks succeeded after one or more automatic retries
- C. The run exceeded its duration warning threshold but completed
- D. Some tasks were Excluded because their Run if condition was not met
<details><summary>Réponse</summary>

**A.** C'est la définition officielle : des tâches ont échoué, mais toutes les tâches feuilles ont réussi. Cas typique : une tâche finale en *Run if = All done*.
- B : un succès obtenu après des retries donne *Succeeded*.
- C : un dépassement de l'expected duration déclenche une alerte, pas ce statut.
- D : *Excluded* compte comme un succès et ne crée pas d'échec.
</details>

**Q4.** *(Objective: Spark UI, spill)* A stage shuffles about 1.8 TB using `spark.sql.shuffle.partitions = 200`. Summary Metrics: Duration median 6.1 min, max 6.9 min; Spill (Disk) median 4.2 GB, max 4.6 GB. What is the most appropriate fix?
- A. Salt the join key to spread the hot key
- B. Set `spark.sql.shuffle.partitions` to `auto` (or a much higher value)
- C. Reduce `spark.sql.shuffle.partitions` to 50 to cut task overhead
- D. Add more workers of the same instance type and keep the configuration unchanged
<details><summary>Réponse</summary>

**B.** Max ≈ médiane : il n'y a **pas** de skew. Mais **toutes** les tâches spillent : 1,8 To / 200 ≈ 9 Go par partition, c'est trop pour la mémoire. Plus de partitions (ou `auto`) donne des partitions plus petites.
- A : le salting traite le skew, absent ici.
- C : moins de partitions = des partitions plus grosses, donc plus de spill.
- D : avec 200 partitions, chaque tâche garde la même taille de partition et spille autant ; c'est la mémoire **par cœur** ou la taille des partitions qui compte.
</details>

**Q5.** *(Objective: Spark UI, shuffling)* A join between a 3 TB fact table and a 15 MB country dimension is slow. The SQL/DataFrame tab shows a `SortMergeJoin` with a large `Exchange` on both sides. Task metrics are balanced. Which change most reduces runtime?
- A. Apply a broadcast hint to the country dimension
- B. Salt the join key on both sides
- C. Run `OPTIMIZE` on the dimension table
- D. Enable predictive optimization on the catalog
<details><summary>Réponse</summary>

**A.** Avec un broadcast, chaque executor reçoit la petite table : le shuffle de la table de faits (le gros `Exchange`) disparaît.
- B : le salting traite un skew, alors que les tâches sont équilibrées ici ; il ajouterait même du travail.
- C : compacter une table de 15 Mo ne supprime pas le shuffle de la jointure.
- D : PO améliore le layout des tables, pas la stratégie de jointure d'une requête.
</details>

**Q6.** *(Objective: Liquid Clustering)* A Unity Catalog managed table is partitioned by `event_date` and Z-ordered by `customer_id`. Query filters now mostly use `customer_id` and `region` and keep changing. The team wants the least maintenance and no manual key tuning. Predictive optimization is enabled. What should they do?
- A. Keep the partitioning and add `CLUSTER BY (customer_id, region)`
- B. Recreate the table with `CLUSTER BY AUTO` (no partitioning, no ZORDER)
- C. Partition by `customer_id` and Z-order by `region`
- D. Add `region` and four more columns to the `ZORDER BY` clause
<details><summary>Réponse</summary>

**B.** L'automatic liquid clustering choisit les clés à partir des requêtes et les adapte dans le temps. Les conditions (table managée UC, PO activée) sont remplies.
- A : le liquid clustering est incompatible avec le partitionnement.
- C : partitionner sur une colonne à forte cardinalité crée des petits fichiers, et ZORDER reste manuel.
- D : ZORDER n'est pas incrémental et perd en efficacité avec beaucoup de colonnes ; c'est une maintenance manuelle.
</details>

**Q7.** *(Objective: predictive optimization)* Predictive optimization is enabled on catalog `main`. A month later, `main.raw.clicks_ext` (an **external** Delta table) still has thousands of small files, while managed tables in the same schema were compacted. Why?
- A. Predictive optimization runs only once per quarter
- B. Predictive optimization must be enabled table by table with `ALTER TABLE`
- C. Predictive optimization applies only to Unity Catalog managed tables
- D. The table must be Z-ordered before predictive optimization can compact it
<details><summary>Réponse</summary>

**C.** PO ne traite que les tables **managées** UC. Les tables externes sont exclues : on y lance `OPTIMIZE` soi-même, ou on convertit la table en managée.
- A : PO tourne en continu, selon ses propres estimations de gain.
- B : l'activation se propage par héritage catalog → schema → table, et les tables managées du même schéma ont bien été compactées.
- D : PO ne fait jamais de ZORDER et n'en a pas besoin.
</details>

**Q8.** *(Objective: cluster startup failures)* A job cluster terminates 4 minutes after creation. The event log shows `INIT_SCRIPT_FAILURE`. The cluster-scoped init script installs a driver package from an internal repository. What should the engineer do first?
- A. Increase the driver node size
- B. Inspect the init script logs (via cluster log delivery) and fix the failing command or path
- C. Raise the cluster auto-termination timeout
- D. Request a cloud vCPU quota increase
<details><summary>Réponse</summary>

**B.** `INIT_SCRIPT_FAILURE` veut dire que le script a renvoyé un code non nul ou n'a pas pu être chargé. Les logs se trouvent dans `<log-path>/<cluster-id>/init_scripts`, si la log delivery est configurée. Ici, le dépôt interne est probablement injoignable ou le chemin est faux.
- A : la taille du driver n'a aucun rapport avec un script qui échoue.
- C : l'auto-termination concerne l'inactivité, pas un échec au démarrage.
- D : un problème de quota donnerait un code de lancement cloud (`*_QUOTA_EXCEEDED`), pas `INIT_SCRIPT_FAILURE`.
</details>

**Q9.** *(Objective: library conflicts)* In a notebook, cell 1 runs `import pandas as pd`. Cell 5 runs `%pip install pandas==2.2.2`. Cell 6 prints `pd.__version__` and still shows the runtime's original version. Other users share the cluster. What should the engineer do?
- A. Restart the cluster so all notebooks pick up the new version
- B. Move `%pip install` to the top of the notebook and call `dbutils.library.restartPython()` before importing
- C. Uninstall the runtime's built-in pandas with `%pip uninstall pandas`
- D. Install pandas 2.2.2 as a cluster library and detach the notebook
<details><summary>Réponse</summary>

**B.** `%pip` ne redémarre pas Python : le module importé en cellule 1 reste en mémoire. Mettre les `%pip` en tête et redémarrer Python isole le changement dans **ce** notebook.
- A : redémarrer le cluster coupe le travail des autres utilisateurs et ne règle pas l'ordre des cellules.
- C : on ne peut pas désinstaller une librairie livrée avec le DBR.
- D : une librairie de cluster impose la version à tous les notebooks ; c'est disproportionné et cela peut créer d'autres conflits.
</details>

**Q10.** *(Objective: out-of-memory)* A job fails with "The spark driver has stopped unexpectedly and is restarting." The failing step is `ids = [r.id for r in spark.table("silver.orders").collect()]` (≈300 M rows), followed by `df.filter(col("id").isin(ids))`. Executors show no spill or failed tasks. What is the best fix?
- A. Add more worker nodes
- B. Increase `spark.sql.shuffle.partitions`
- C. Replace the collect + `isin` with a distributed join (or semi-join) between the DataFrames
- D. Enable AQE skew join handling
<details><summary>Réponse</summary>

**C.** `collect()` rapatrie 300 M de lignes dans la mémoire du **driver**, d'où l'OOM. Une jointure (`left_semi`) laisse le travail distribué.
- A : les workers n'augmentent pas la mémoire du driver.
- B : les partitions de shuffle concernent les executors ; le problème est côté driver.
- D : il n'y a ni skew ni jointure en cause, et les executors sont sains.
</details>

## Auto-test
1. Dans un stage, le shuffle read médian est de 400 Mo et le max de 5 Go, sur un `groupBy(customer_id)`. L'AQE est actif. Que faire ?
<details><summary>Réponse</summary>

**Saler** la clé d'agrégation : `groupBy(clé, salt)`, puis une seconde agrégation sur la clé seule. L'AQE ne gère le skew que pour les jointures (sort-merge et shuffle hash).
</details>

2. Une colonne *Spill (Disk)* importante apparaît dans un stage. Quelle est l'interprétation, et quelle est la première action ?
<details><summary>Réponse</summary>

Les partitions sont trop grosses pour la mémoire d'exécution. Première action : `spark.sql.shuffle.partitions = auto`, ou une valeur plus haute. Ensuite : plus de mémoire par cœur, filtrer et projeter tôt, corriger un éventuel skew.
</details>

3. Quelles opérations Predictive Optimization exécute-t-elle, et sur quelles tables ?
<details><summary>Réponse</summary>

`OPTIMIZE` (y compris le clustering liquid, jamais de ZORDER), `VACUUM`, `ANALYZE` et `REFRESH INDEX`, sur les tables **managées Unity Catalog** uniquement (Delta et Iceberg), en serverless.
</details>

4. On change les clés de liquid clustering d'une grosse table. Les données existantes sont-elles réorganisées ?
<details><summary>Réponse</summary>

Non. Seules les nouvelles écritures et les `OPTIMIZE` suivants utilisent les nouvelles clés ; `OPTIMIZE ... FULL` reclusterise l'historique.
</details>

5. Un notebook plante avec un OOM du driver juste après `df.toPandas()` sur 200 M de lignes. Pourquoi ?
<details><summary>Réponse</summary>

`toPandas()`, comme `collect()`, rapatrie toutes les données dans la mémoire du driver. Il faut rester distribué : agréger ou filtrer avant, ou écrire en table. Ajouter des workers n'y change rien.
</details>

## Sources
- https://docs.databricks.com/aws/en/jobs/monitor — Runs tab, matrix view et list view, statuts des runs, rétention de 60 jours
- https://docs.databricks.com/aws/en/jobs/run-if — conditions Run if, Upstream failed et Excluded
- https://docs.databricks.com/aws/en/jobs/repair-job-failures — Repair run
- https://docs.databricks.com/aws/en/jobs/notifications — notifications, duration warning
- https://docs.databricks.com/aws/en/admin/system-tables/jobs — tables `system.lakeflow.*`, découpage horaire, rétention de 395 jours
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/ — démarche de diagnostic dans la Spark UI
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/long-spark-stage-page — skew et spill (doc : Max ≥ 1,5 × P75)
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/spark-memory-issues — problèmes mémoire
- https://docs.databricks.com/aws/en/optimizations/aqe — fonctions et confs de l'AQE
- https://docs.databricks.com/aws/en/optimizations/skew-join — skew join, hints
- https://docs.databricks.com/aws/en/sql/user/queries/query-profile — query profile
- https://docs.databricks.com/aws/en/sql/user/queries/performance-insights — DATA_SKEW, DATA_SPILL, DATA_FILE_SIZE
- https://docs.databricks.com/aws/en/tables/clustering — liquid clustering
- https://docs.databricks.com/aws/en/tables/automatic-liquid-clustering — CLUSTER BY AUTO
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-cluster-by — syntaxe CLUSTER BY
- https://docs.databricks.com/aws/en/optimizations/predictive-optimization — Predictive Optimization
- https://docs.databricks.com/aws/en/compute/troubleshooting/cluster-error-codes — codes de terminaison
- https://docs.databricks.com/aws/en/compute/troubleshooting/index — dépannage du démarrage du compute
- https://docs.databricks.com/aws/en/compute/clusters-manage — event log, driver logs
- https://docs.databricks.com/aws/en/libraries/notebooks-python-libraries — `%pip`, restartPython
- https://docs.databricks.com/aws/en/compute/serverless/limitations — pas de Spark UI, pas de librairies de compute
- https://docs.databricks.com/aws/en/spark/conf — confs Spark autorisées sur serverless
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations — limites de la Free Edition
- https://kb.databricks.com/cloud/apache-spark-driver-failing-with-unexpected-stop-and-restart-message — OOM du driver
