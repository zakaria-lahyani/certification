# 6. Troubleshooting, Monitoring, and Optimization — 10 %
> Databricks DE Associate · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [Lakeflow Jobs UI](06-troubleshooting-optimization/01-lakeflow-jobs-ui.md) — matrix view, statuts et DAG, Repair run, timeouts, requêtes `system.lakeflow.*`
- [Spark UI et query profile](06-troubleshooting-optimization/02-spark-ui.md) — démarche officielle, Summary Metrics, skew, spill, shuffle, AQE, query profile serverless
- [Liquid Clustering](06-troubleshooting-optimization/03-liquid-clustering.md) — `CLUSTER BY` (4 clés), `CLUSTER BY AUTO`, `OPTIMIZE FULL`, clustering on write, versions
- [Predictive Optimization](06-troubleshooting-optimization/04-predictive-optimization.md) — OPTIMIZE/VACUUM/ANALYZE, tables managées UC, héritage, facturation, system table
- [Dépannage du compute](06-troubleshooting-optimization/05-troubleshooting-compute.md) — event log et codes de terminaison, init scripts, librairies, OOM driver et executor, limites serverless

## Ce qu'il faut maîtriser

### 1. Historique des runs : comparer à la baseline (Lakeflow Jobs)
- Chemin : **Jobs & Pipelines** → nom du job → onglet **Runs**. Deux vues :
  - **Matrix view** : une colonne par run. La ligne **Run total duration** affiche une barre par run : la **hauteur = durée**, la **couleur = état**. La ligne **Tasks** affiche une cellule par tâche et par run. Survoler une barre ou une cellule donne le détail.
  - **List view** : start time, run ID, trigger, duration, status, **error code**, paramètres. On peut la trier et la filtrer.
- Couleurs de la matrice : **vert** = succès, **rouge** = échec, **rose** = skipped, **jaune** = waiting for retry, **gris** = pending, canceled ou timed out.
- Vue **Runs** globale (Jobs & Pipelines → Runs) : tous les jobs sur les **60 derniers jours**. Filtres : statut, error code, run as, période, run ID… Un graphe *Finished runs count* couvre 48 h.
- Historique d'une **tâche** : ouvrir la tâche dans *Job run details*, puis le menu déroulant *run history*.
- ⚠️ L'UI conserve **60 jours** d'historique. Pour une baseline plus longue, un dashboard ou un taux d'échec calculé, on utilise les **system tables** (rétention gratuite de **395 jours**).

| Forme de la courbe des durées | Cause probable | Action |
|---|---|---|
| Hausse **progressive** sur des semaines | Croissance du volume, petits fichiers qui s'accumulent | `OPTIMIZE` / Predictive Optimization, liquid clustering, recalibrer le compute |
| **Saut brutal** à une date | Nouvelle source, changement de code, skew sur une nouvelle clé, autre runtime | Comparer le code et la config, ouvrir la Spark UI du run lent |
| Durée **bimodale** | Démarrage à froid du cluster contre un pool, retries, contention | Regarder les retries (jaune) et le temps en *Pending* |
| Échecs **intermittents** | Ressource externe, spot perdu, OOM selon le volume | Lire l'error code dans la list view, regarder l'event log du compute |

Requête de baseline sur les system tables (noms vérifiés : `system.lakeflow.jobs`, `job_tasks`, `job_run_timeline`, `job_task_run_timeline`, `pipelines`, `pipeline_update_timeline`) :
```sql
-- Les lignes sont découpées par heure : un run long = plusieurs lignes avec le même run_id.
-- result_state n'est renseigné que sur la dernière ligne du run.
WITH runs AS (
  SELECT workspace_id, job_id, run_id,
         MIN(period_start_time) AS start_time,
         SUM(unix_timestamp(period_end_time) - unix_timestamp(period_start_time)) AS duration_s,
         MAX_BY(result_state, period_end_time) AS result_state
  FROM system.lakeflow.job_run_timeline
  WHERE period_start_time > current_timestamp() - INTERVAL 30 DAYS
  GROUP BY ALL
)
SELECT workspace_id, job_id,
       PERCENTILE(duration_s, 0.5)       AS p50_s,        -- baseline
       PERCENTILE(duration_s, 0.95)      AS p95_s,
       MAX_BY(duration_s, start_time)    AS last_run_s,   -- à comparer au p50
       AVG(CASE WHEN result_state IN ('FAILED','TIMED_OUT','ERROR') THEN 1 ELSE 0 END) AS failure_rate
FROM runs GROUP BY ALL ORDER BY last_run_s / p50_s DESC;
```
- Valeurs de `result_state` : `SUCCEEDED`, `FAILED`, `SKIPPED`, `CANCELLED`, `TIMED_OUT`, `ERROR`, `BLOCKED` (`NULL` sur les tranches intermédiaires). `termination_code` donne la raison : `DRIVER_ERROR`, `CLUSTER_ERROR`, `RUN_EXECUTION_ERROR`…
- En joignant ces tables avec `system.billing.usage`, on obtient le coût par job.

### 2. Santé des pipelines : statuts, DAG, repair, alertes
**Statuts d'un run** (niveau job) :

| Statut | Sens exact | Réflexe |
|---|---|---|
| Succeeded | Toutes les tâches ont réussi | — |
| **Succeeded with failures** | Des tâches ont échoué, mais **toutes les tâches feuilles** ont réussi (ex. une tâche finale en *Run if = All done*) | Regarder quelle tâche intermédiaire a échoué |
| **Failed** | Au moins une **tâche feuille** a échoué | Trouver la **première** tâche rouge du DAG |
| **Timed Out** | Le run a dépassé son **timeout** | Augmenter le **timeout** du job ou de la tâche, ou optimiser |
| Skipped | Run non lancé, par exemple parce que *max concurrent runs* était atteint | Revoir la concurrence ou le planning |
| Canceled | Annulé par un utilisateur ou par le système | — |
| Queued / Pending / Running / Canceling | En file / attend le compute / en cours / en cours d'annulation | Un *Queued* prolongé signale une limite de concurrence |

**Statuts propres aux tâches** (règles *Run if*) :

| Statut | Quand | Compté comme |
|---|---|---|
| **Upstream failed** | Condition non remplie pour *All succeeded* (défaut), *At least one succeeded* ou *None failed* | Échec, pour l'aval |
| **Upstream canceled** | Une dépendance a été annulée | Échec, pour l'aval |
| **Excluded** | Condition non remplie pour *At least one failed* ou *All failed* : la branche de gestion d'erreur n'a pas servi | **Succès**, pour l'aval (la tâche est sautée) |
| Waiting for retry | Échec, retry programmé | — |
| Disabled | Tâche désactivée dans les réglages du job, ou en aval d'une tâche désactivée | — |

- Lire un **DAG** (vue Graph du run) : la **cause** est la tâche rouge la plus en amont. Les tâches *Upstream failed* sont des victimes. La vue **Timeline** montre les chevauchements et le chemin critique.
- Cliquer sur une tâche ouvre *Task run details* : sortie, erreur, durée, cluster, liens vers les logs, l'historique des requêtes et les métriques.
- **Repair run** : relance **uniquement les tâches non réussies et leurs dépendantes**, avec les réglages **actuels** du job (on corrige le code, puis on répare). Points à connaître :
  - les paramètres saisis dans la boîte de dialogue écrasent les valeurs existantes ;
  - on ne peut pas ajouter ni retirer de tâches, ni changer les dépendances ;
  - impossible tant qu'une tâche tourne encore ;
  - réservé aux jobs d'**au moins 2 tâches** (sinon : *Run now*) ;
  - pas de repair par itération d'un *For each* ;
  - chaque repair a son **repair ID** ; la durée affichée couvre du premier run au dernier repair ;
  - les tâches repartent de zéro : il faut des écritures **idempotentes** (`MERGE`, overwrite).
- **Seuils de durée** : une *expected duration* déclenche une alerte **Duration warning** sans tuer le run. Le **timeout** arrête le run (statut *Timed Out*). Ces deux réglages existent au niveau job et au niveau tâche.
- **Notifications** : Start, Success, Failure, Duration warning, Streaming backlog. Destinations : email, Slack, Teams, PagerDuty, webhook (3 *system destinations* max par type d'événement). Les notifications **de job** ne partent pas à chaque retry d'une tâche : pour être alerté à chaque tentative, on met les notifications **sur la tâche**.

### 3. Spark UI : où trouver chaque symptôme
Accès : page du compute → **Spark UI**, ou lien depuis *Task run details* (compute classique). ⚠️ **Le compute serverless n'a pas de Spark UI** : on utilise le **query profile** (lien *See performance* sous la cellule) et les **performance insights**.

| Onglet | Ce qu'on y lit |
|---|---|
| **Jobs** | Timeline globale, jobs en échec, **trous entre les jobs** (temps passé sur le driver), multitude de petits jobs |
| **Stages** | Stage le plus long, **Summary Metrics** par tâche, shuffle read/write, **spill**, tâches en échec |
| **Executors** | **GC time** (rouge s'il dépasse 10 % du temps de tâche), shuffle par executor, tâches en échec, executors perdus, logs stdout/stderr |
| **SQL / DataFrame** | Plan physique en graphe : `Exchange` = shuffle, `BroadcastHashJoin` ou `SortMergeJoin`, nœuds AQE, lignes par opérateur |
| Storage / Environment | Données en cache / configuration Spark effective |

Démarche officielle : **jobs timeline → stage le plus long → skew ou spill ? → I/O bound ? → autres causes**.

**Summary Metrics** d'un stage : Min / 25th percentile / **Median** / 75th percentile / **Max** pour Duration, GC Time, Input Size, Shuffle Read Size/Records, Shuffle Write, **Spill (Memory)**, **Spill (Disk)**, Peak Execution Memory.
- **Skew** : la doc donne ce seuil : skew possible si **Max ≥ 75e percentile + 50 %**. À l'examen, la formule est « **Max ≫ Median** » (ex. 30 s contre 10 min).
- **Spill** : les colonnes de spill n'apparaissent **que si le stage a spillé**. *Spill (Memory)* = taille désérialisée des données évacuées ; *Spill (Disk)* = la même chose, sérialisée sur disque.
- **I/O bound** : gros Input Size, beaucoup de fichiers lus, peu de pruning.

### 4. Remèdes : skew, spill, shuffle, petits fichiers
**Skew** (une clé chaude, souvent `NULL` ou un client géant) :
- **Jointure** : l'AQE skew join découpe la partition géante. Il ne gère que les **sort-merge join** et **shuffle hash join**. Une partition est jugée skewed si elle dépasse **5 × la médiane** *et* **256 Mo**.
- **Petite table** : un **broadcast join** supprime le shuffle, donc le skew.
- **Agrégation** (`groupBy`) : l'AQE ne fait **rien**. On **sale** la clé, puis on fait une seconde agrégation.
- **Clés `NULL`** : les filtrer, ou les traiter à part, avant la jointure.
- **Écriture** : hint `REBALANCE` (ignoré si l'AQE est désactivé). Si c'est le layout de la table qui crée le skew, liquid clustering.
- ❌ `repartition(n, "cle")` ne règle rien : la même clé va toujours dans la même partition. Plus d'executors non plus : la grosse tâche reste seule. Baisser `shuffle.partitions` aggrave le problème.
- Nuance : `sum` et `count` font une agrégation partielle côté map, ce qui amortit en partie le skew. Il fait le plus mal avec `collect_list`, les window `PARTITION BY clé` et les jointures.

```python
# Salting d'une agrégation (deux passes)
salted  = df.withColumn("salt", (F.rand() * 16).cast("int"))
partial = salted.groupBy("customer_id", "salt").agg(F.sum("amount").alias("s"))
result  = partial.groupBy("customer_id").agg(F.sum("s").alias("amount"))
```
- Salting d'une **jointure** : on ajoute `salt` (0..N-1) côté gros, on duplique le petit côté N fois (`explode(sequence(0, N-1))`), puis on joint sur `(clé, salt)`.

**Spill** : `spark.sql.shuffle.partitions = auto` (ou une valeur plus haute), moins de lignes et de colonnes en mémoire (filtrer et projeter tôt), plus de **mémoire par cœur** (c'est le ratio qui compte, pas le total), corriger le skew. En streaming, limiter la taille des micro-batchs.

**Shuffle coûteux** : broadcast de la petite table, filtrer avant les jointures et agrégations, supprimer les `repartition` inutiles, pré-agréger.

**Petits fichiers** (insight `DATA_FILE_SIZE`) : `OPTIMIZE`, **Predictive Optimization**, liquid clustering ; éviter de partitionner sur une colonne à forte cardinalité.

**AQE** (actif par défaut sur Databricks), 4 fonctions :

| Fonction | Ce qu'elle fait | Trace dans le plan |
|---|---|---|
| Changement de jointure | Sort-merge → **broadcast hash join** à l'exécution (seuil AQE : `spark.databricks.adaptive.autoBroadcastJoinThreshold` = **30 Mo** ; seuil statique Spark : `spark.sql.autoBroadcastJoinThreshold`, 10 Mo par défaut) | Nœud de jointure différent du plan initial |
| Coalesce | Fusionne les petites partitions après un shuffle (cible `advisoryPartitionSizeInBytes` = 64 Mo) | `CustomShuffleReader` *Coalesced* (nom de la doc Databricks ; `AQEShuffleRead` dans les plans Spark 3.2+) |
| Skew join | Découpe les partitions géantes d'une jointure (facteur 5, seuil 256 Mo) | `SortMergeJoin isSkew=true` |
| Relations vides | Propage les résultats vides | `LocalTableScan` vide |

- `AdaptiveSparkPlan isFinalPlan=true` n'apparaît qu'**après** l'exécution. `EXPLAIN` en SQL ne montre que le plan initial.
- Sur **serverless**, seules 6 confs Spark sont modifiables : `spark.sql.shuffle.partitions`, `spark.sql.files.maxPartitionBytes`, `spark.sql.ansi.enabled`, `spark.sql.session.timeZone`, `spark.sql.legacy.timeParserPolicy`, `spark.databricks.execution.timeout`.
- Performance insights utiles du query profile : `DATA_SKEW`, `DATA_SPILL`, `DATA_FILE_SIZE`, `EXPLODING_JOIN`, `COVERAGE_STATS_DELTA`, `MANUAL_DATA_LAYOUT`.

### 5. Liquid Clustering
```sql
CREATE TABLE main.silver.events (...) CLUSTER BY (customer_id, event_date);
ALTER TABLE main.silver.events CLUSTER BY (event_type);   -- nouvelles clés, sans réécriture
ALTER TABLE main.silver.events CLUSTER BY NONE;           -- désactive ; ne réécrit rien
CREATE TABLE main.gold.kpis (...) CLUSTER BY AUTO;        -- automatic liquid clustering
ALTER TABLE main.gold.kpis CLUSTER BY AUTO;
OPTIMIZE main.silver.events;          -- clustering incrémental
OPTIMIZE main.silver.events FULL;     -- reclusterise l'existant (DBR 16.0+)
DESCRIBE DETAIL main.silver.events;   -- colonne clusteringColumns
```
- **4 clés maximum**. L'ordre des clés n'a pas d'importance. Si deux colonnes sont très corrélées, on n'en garde qu'une.
- **Incompatible avec le partitionnement et `ZORDER`**.
- **Incrémental** : `OPTIMIZE` ne réécrit que ce qui doit l'être. Changer les clés ne réécrit **pas** l'existant : les écritures et `OPTIMIZE` suivants utilisent les nouvelles clés, et `OPTIMIZE ... FULL` reclusterise l'historique (cela peut prendre des heures sur une grosse table).
- **Clustering on write** : `INSERT INTO`, CTAS/RTAS, `COPY INTO` (Parquet), append. Il ne se déclenche qu'au-dessus d'un seuil de taille de transaction. Sinon, c'est `OPTIMIZE` qui clusterise.
- Les clés doivent avoir des **statistiques** (32 premières colonnes par défaut). Types acceptés : date, timestamp, string, numériques. Les types complexes (`MAP`, `ARRAY`, `STRUCT` entier) sont refusés, mais un champ de struct est accepté.
- Écrire dans une table clusterisée demande **DBR 13.3 LTS+**.
- **`CLUSTER BY AUTO`** : Databricks choisit les clés à partir de l'**historique des requêtes**, et ne change de clés que si le gain estimé dépasse le coût du clustering. Conditions : **table managée UC**, **DBR 15.4 LTS+** et **Predictive Optimization activée**. Vérification : `SHOW TBLPROPERTIES` → `clusterByAuto = true`. Disponible aussi sur les materialized views et les streaming tables.
- ⚠️ Un `CREATE OR REPLACE` sans `CLUSTER BY AUTO` désactive le clustering automatique.
- Bons candidats : colonnes très filtrées, forte cardinalité, données très déséquilibrées, tables qui grossissent vite, écritures concurrentes, schémas d'accès qui évoluent.

| | Partitionnement | ZORDER | **Liquid clustering** |
|---|---|---|---|
| Changer les clés | Réécriture complète | À refaire à chaque `OPTIMIZE` | `ALTER TABLE ... CLUSTER BY`, sans réécriture |
| Forte cardinalité | ❌ petits fichiers | ✅ | ✅ |
| Incrémental | — | ❌ (réécrit tout) | ✅ |
| Combinable | — | Avec des partitions | ❌ ni partition ni ZORDER |
| Choix auto des clés | ❌ | ❌ | ✅ `CLUSTER BY AUTO` |

### 6. Predictive Optimization (PO)
- Lance automatiquement **`OPTIMIZE`**, **`VACUUM`**, **`ANALYZE`** et **`REFRESH INDEX`** (index de search optimization et vector index). Son `OPTIMIZE` fait le clustering incrémental des tables liquid ; il **ne fait jamais de `ZORDER`**.
- Ne concerne que les tables **managées Unity Catalog** (Delta et Iceberg). **Jamais** les tables externes, ni les tables reçues par Delta Sharing.
- Tourne sur du **serverless jobs** (SKU serverless jobs). Demande le **plan Premium** et une région supportée.
- **Activée par défaut**. Héritage compte → catalog → schema → table :
```sql
ALTER CATALOG main ENABLE PREDICTIVE OPTIMIZATION;          -- ENABLE | DISABLE | INHERIT
ALTER SCHEMA main.silver DISABLE PREDICTIVE OPTIMIZATION;
ALTER TABLE main.silver.events INHERIT PREDICTIVE OPTIMIZATION;
DESCRIBE SCHEMA EXTENDED main.silver;                       -- état et origine de l'héritage
SELECT * FROM system.storage.predictive_optimization_operations_history;
```
- Le `VACUUM` respecte `delta.deletedFileRetentionDuration` (7 jours par défaut).
- Quand PO est active, on supprime les jobs `OPTIMIZE` / `VACUUM` / `ANALYZE` planifiés à la main.

### 7. Compute qui ne démarre pas
Où regarder : page du compute → onglet **Event log** (60 jours ; termination reason, code, paramètres comme `databricks_error_message`), puis l'onglet **Driver logs** (stdout, stderr, log4j). Les **logs d'init script** se trouvent dans `<log-path>/<cluster-id>/init_scripts` si la **log delivery** est configurée. Sans elle, ils restent en local sur le nœud (`/databricks/init_scripts`), donc illisibles si le cluster ne démarre pas : il faut l'avoir configurée **avant** l'échec.

| Code / indice | Cause | Correction |
|---|---|---|
| `CLOUD_PROVIDER_LAUNCH_FAILURE` | Le cloud n'a pas pu lancer la VM (souvent transitoire) | Lire le message d'erreur cloud dans les paramètres, réessayer |
| `AWS_INSUFFICIENT_INSTANCE_CAPACITY_FAILURE` / capacité Azure | Plus de capacité pour ce type d'instance dans cette zone | Autre zone (`auto`), autre type d'instance, on-demand au lieu de spot |
| `AWS_RESOURCE_QUOTA_EXCEEDED` / quota de vCPU Azure | Quota du compte cloud atteint | Demander une hausse du quota, libérer des ressources |
| `INIT_SCRIPT_FAILURE` / `GLOBAL_INIT_SCRIPT_FAILURE` | Le script a renvoyé un code ≠ 0 ou est introuvable | Lire les logs d'init script, corriger le chemin, les droits ou la commande |
| `NETWORK_CONFIGURATION_FAILURE`, *Node daemon ping timeout* | Routes, NSG ou security group, DNS, subnet sans IP libre, inspection TLS | Corriger le réseau (VNet injection, pare-feu) |
| `SPARK_STARTUP_FAILURE` | Le driver Spark ne démarre pas dans le délai imparti | Retirer les confs Spark et init scripts custom, essayer une instance plus grosse |
| `INVALID_ARGUMENT` | Configuration invalide, secret manquant, permissions (ex. instance profile) | Corriger le paramètre cité |
| `INSTANCE_POOL_MAX_CAPACITY_REACHED` | Pool plein | Augmenter le max du pool, libérer des clusters |
| Création refusée, options grisées | **Compute policy** ou droits manquants | Choisir une policy adaptée, demander *Can attach to* / *Can restart* / *Can manage* |

### 8. Conflits de librairies
| Portée | Comment | Points clés |
|---|---|---|
| Compute-scoped | Onglet **Libraries** du cluster | Pour tous les notebooks attachés. Statut *Failed* + bouton **Diagnose error** |
| Notebook-scoped | `%pip install pkg==x.y` | Seulement pour ce notebook. **Ne survit pas** à un détachement ou à une nouvelle session |
| Serverless | Panneau **Environment** (dépendances, base environment) ou `%pip` | **Pas** de librairies de compute ni d'init scripts sur serverless |
| Tâche de job | Dependent libraries / environment de la tâche | Versions **épinglées** |

- Symptômes : `ModuleNotFoundError`, `ImportError`, `AttributeError` dû à une API qui a changé, version inattendue, `pip` qui échoue avec *ResolutionImpossible* / *conflicting dependencies*.
- Causes : version incompatible avec celle livrée par le **Databricks Runtime**, deux librairies qui exigent des versions incompatibles d'une même dépendance, module déjà importé avant le `%pip`.
- Remèdes :
  - **épingler** chaque version (`==`), via `%pip install -r requirements.txt` ;
  - mettre les `%pip` **en tête** du notebook, puis appeler `dbutils.library.restartPython()`, car `%pip` ne redémarre pas Python tout seul et un module déjà importé reste en mémoire ;
  - aligner la version du DBR ou de l'environnement serverless.
- On **ne peut pas désinstaller** une librairie livrée avec le DBR ; on peut seulement l'écraser par une autre version, au risque de casser des fonctions.

### 9. Out of memory (OOM)
| Côté | Message typique | Causes | Remèdes |
|---|---|---|---|
| **Driver** | *The spark driver has stopped unexpectedly and is restarting*, driver injoignable, gros GC | `collect()`, `toPandas()`, broadcast trop gros, boucle Python sur les lignes, `display` énorme | Rester distribué (écrire en table, agréger avant), baisser le seuil de broadcast, **driver plus gros** |
| **Executor** | `ExecutorLostFailure`, *Remote RPC client disassociated*, tâches relancées | Skew, trop peu de partitions, UDF qui charge une partition entière, window sans `PARTITION BY`, broadcast trop gros, état de streaming | `shuffle.partitions=auto` ou plus, salting ou AQE skew, fonctions natives à la place des UDF, `PARTITION BY`, RocksDB, **plus de mémoire par cœur** |

- **Spill ≠ OOM** : le spill est une dégradation (c'est lent mais ça passe) ; l'OOM fait échouer la tâche ou le run.
- Test de la doc : **doubler la mémoire par cœur** à nombre de cœurs égal. Si l'échec recule ou disparaît, c'est bien la mémoire.
- Avant d'accuser la mémoire : vérifier dans l'event log une perte d'instance **spot** ou un downscaling de l'autoscaling.
- **Ajouter des workers ne corrige pas un OOM du driver.**

### Tableau réflexe : symptôme → où regarder → cause → fix
| Symptôme | Où regarder | Cause | Fix |
|---|---|---|---|
| Job 2× plus lent depuis lundi | Runs (matrix), puis Spark UI du run | Nouvelle donnée, skew, code | Comparer à la baseline, stage le plus long |
| Hausse lente sur 3 mois | `system.lakeflow.job_run_timeline` | Volume, petits fichiers | PO, `OPTIMIZE`, liquid clustering |
| Tâche *Upstream failed* | Graph du run | Tâche amont en échec | Corriger l'amont + **Repair run** |
| *Timed Out* | Réglages de la tâche | Timeout trop court | Monter le **timeout de la tâche** |
| 1 tâche à 10 min, les autres à 30 s | Stage → Summary Metrics | **Skew** | Join : AQE / broadcast ; groupBy : **salting** |
| Spill (Disk) dans toutes les tâches | Stage details | Partitions trop grosses | `shuffle.partitions=auto` ou plus, mémoire |
| `Exchange` énorme | Onglet SQL | Shuffle | Broadcast, filtrer tôt |
| Milliers de tâches minuscules | Stage, `DATA_FILE_SIZE` | Petits fichiers | `OPTIMIZE`, PO |
| GC time en rouge | Executors | Pression mémoire | Plus de mémoire par cœur, moins de cache |
| Cluster *Terminated* au démarrage | **Event log** | Quota, capacité, init script, réseau | Selon le code de terminaison |
| `ModuleNotFoundError` après `%pip` | Sortie de la cellule, Libraries | Pas de restart, conflit | `restartPython()`, épingler |
| Driver redémarre | Driver logs | `collect` / `toPandas` | Rester distribué |

## Mind map
```mermaid
mindmap
  root((Troubleshoot Optimize))
    Lakeflow Jobs UI
      Runs matrix view
        Duree vs baseline
        Taux echec
      DAG graph
        Upstream failed cause amont
        Excluded branche echec
      Repair run
      Timed out timeout tache
      system lakeflow 395 jours
    Spark UI
      Summary metrics
        Max vs 75e percentile
      Skew
        AQE joins seulement
        Salting si groupBy
      Spill
        Plus de partitions
      Shuffle
        Broadcast petite table
      Serverless query profile
    Liquid Clustering
      CLUSTER BY 4 cles
      CLUSTER BY AUTO
      OPTIMIZE FULL apres changement
      Pas partition ni ZORDER
    Predictive Optimization
      OPTIMIZE VACUUM ANALYZE
      Managed UC seulement
      Serverless herite
    Compute
      Event log
        Code de terminaison
      Init script logs
      Quota capacite cloud
      Librairies pip restartPython
      OOM driver collect
      OOM executor skew
```

## Cheat codes
- **« Max ≫ Médiane = Skew »** (seuil de la doc : Max ≥ 1,5 × P75). On regarde toujours la ligne Max des Summary Metrics.
- **« AQE = JOINs only »** (sort-merge et shuffle hash). Le skew d'un `groupBy` se règle par **salting** + une seconde agrégation.
- **« Plus de machines ne coupe pas la grosse tâche ».** Le skew se règle dans les données, pas par la taille du cluster.
- **« Spill = partitions trop grasses ».** `shuffle.partitions=auto` ou plus haut, et plus de mémoire **par cœur**.
- **« 60 / 395 »** : 60 jours d'historique dans l'UI, 395 jours dans `system.lakeflow.*`.
- **« Upstream failed = regarde à gauche ».** La cause est en amont : on la corrige, puis **Repair run**.
- **« Excluded = branche d'erreur au repos ».** C'est normal, et l'aval le compte comme un succès.
- **« Feuilles vertes = Succeeded with failures ».**
- **« Timeout tue, Warning prévient ».**
- **« L-4 »** : liquid = 4 clés max, ni partition ni ZORDER.
- **« FULL après changement ».** Nouvelles clés → `OPTIMIZE ... FULL` pour l'historique.
- **« AUTO = UC managé + PO + 15.4 ».**
- **« PO = OVA(R) »** : OPTIMIZE, VACUUM, ANALYZE (+ REFRESH INDEX), tables **managées** seulement, jamais de ZORDER.
- **« Serverless = pas de Spark UI → query profile ».**
- **« Collect = Crash du driver ».** Et des workers en plus n'y changent rien.
- **« Démarre pas → Event log → code ».** Pour un init script, il faut la log delivery configurée **avant** l'échec.
- **« %pip puis restartPython ».**

## Pièges d'examen
- Compter sur l'AQE pour le skew d'une **agrégation** : il ne gère que les **jointures**.
- Agrandir le cluster face à un skew : la tâche géante reste seule et tout aussi lente.
- Réduire `spark.sql.shuffle.partitions` face au skew ou au spill : les partitions grossissent, c'est pire.
- `repartition(n, "clé_chaude")` pour corriger un skew : la clé chaude reste dans une seule partition.
- Confondre **Timed Out** (timeout de la tâche ou du job) avec l'**auto-termination** du cluster (inactivité d'un all-purpose).
- Chercher la cause d'un *Upstream failed* dans la tâche qui porte ce statut : la cause est **en amont**.
- Croire qu'*Excluded* signale une erreur : c'est une branche de gestion d'échec qui n'a pas servi.
- Relancer **tout** le job après un échec en fin de DAG : **Repair run** ne relance que ce qui a échoué et l'aval.
- Chercher 6 mois d'historique dans l'UI des runs : elle garde 60 jours. Il faut les system tables.
- Activer PO sur une **table externe** : PO ne s'applique qu'aux tables managées UC.
- Attendre de PO qu'elle fasse du `ZORDER` : elle ne le fait jamais.
- Combiner liquid clustering avec `PARTITIONED BY` ou `ZORDER` : incompatible.
- Croire que changer les clés de clustering réécrit toute la table immédiatement.
- Mettre plus de 4 clés de clustering.
- `CLUSTER BY AUTO` sur une table externe, ou avec PO désactivée.
- Chercher la Spark UI d'un notebook serverless : elle n'existe pas, il faut le **query profile**.
- Ajouter des workers pour un OOM du **driver**.
- Confondre spill (lent) et OOM (échec).
- Installer une librairie de compute sur serverless : impossible, on passe par l'Environment ou `%pip`.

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
   👉 **Attendu** : la majeure partie du temps tombe sur l'opérateur d'agrégation ou de shuffle. Un insight `DATA_SKEW` peut apparaître dans *Performance insights* (pas garanti sur un si petit volume). Sur un cluster classique : Spark UI → Stages → Summary Metrics, Max ≫ Median sur Duration et Shuffle Read.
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
   (à vérifier) Selon le compte Free Edition, PO peut être indisponible et la system table vide ou inaccessible. Les opérations PO apparaissent de façon **asynchrone**, parfois après plusieurs heures.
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
25. Optionnel : lancer la requête de baseline de la section 1 sur `system.lakeflow.job_run_timeline`. (à vérifier) L'accès aux system tables peut être limité en Free Edition ; la latence d'arrivée des lignes est de l'ordre de quelques heures.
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
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/long-spark-stage-page — skew et spill, seuil Max vs P75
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
