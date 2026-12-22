# Diagnostic (Spark UI, logs, tables système, query profile) — Databricks DE Professional
> Fiche détaillée du sujet « Diagnostic » de la mind map de [08 — Debugging and Deploying](../08-debugging-deploying.md). Section(s) du guide officiel : **Section 8 — Debugging and Deploying**, objectif 1 (*Identify pertinent diagnostic information using Spark UI, cluster logs, system tables, and query profiles to troubleshoot errors*).

## L'essentiel en 5 lignes
- **Principe** : on choisit l'outil selon deux questions, **un run ou des mois ?** et **compute classique ou serverless / SQL ?**
- **Classique** : Spark UI, driver logs, event log, log delivery. **Serverless** : ni Spark UI ni logs Spark, on ouvre le **query profile**.
- **Skew** : dans *Summary Metrics* du stage, **Max ≥ 1,5 × 75e percentile**. **Spill** : statistiques en tête de la page du stage.
- **Event log du compute : 60 jours** (export 10 000 lignes). **Log delivery** : toutes les **5 minutes**, vers un **Volume UC** de préférence.
- **Tables système** pour les tendances : `system.lakeflow.*` garde **395 jours** (UI des runs : 60) ; `system.query.history` couvre warehouses et serverless.

## Démarche : quel outil pour quelle question ?
Le réflexe d'examen : identifier **l'échelle** (un run ou des mois) et **le type de compute** (classique ou serverless / SQL) avant de choisir l'outil.

| Question posée | Outil | Pourquoi pas un autre |
|---|---|---|
| Pourquoi CE run a échoué ? | **Task run details** (message, stack trace, paramètres résolus) | Toujours le point de départ, sur tout compute |
| Pourquoi ce stage est lent (classique) ? | **Spark UI** → Stages → Summary Metrics | Le query profile ne couvre pas le compute classique all-purpose / job |
| Pourquoi cette requête est lente (serverless, warehouse) ? | **Query profile** + Performance insights | Pas de Spark UI en serverless |
| Le cluster ne démarre pas / s'est arrêté | **Event log du compute** (raison de terminaison) + **logs d'init script** | La Spark UI n'existe pas tant que le driver n'a pas démarré |
| `print`, exception Python, `OutOfMemoryError` du driver | **Driver logs** (stdout, stderr, log4j) | — |
| Quelles tâches échouent le plus sur 6 mois ? | `system.lakeflow.job_task_run_timeline` | UI des runs = 60 jours, event log = 60 jours |
| Quelles requêtes SQL d'un job ont échoué ? | `system.query.history` (`query_source.job_info.job_id`) | — |
| Santé et qualité d'un pipeline | **Event log du pipeline** (`event_log()`) | La Spark UI ne montre pas les expectations |

Ordre de travail recommandé :
1. *Task run details* : lire le message d'erreur et les **paramètres résolus** (`databricks jobs get-run <run_id> --include-resolved-values`).
2. Si c'est une erreur Spark : **Spark UI** (classique) ou **query profile** (serverless / SQL).
3. Si le compute ne démarre pas : **event log** puis **logs d'init script** livrés.
4. Si c'est récurrent ou qu'il faut une tendance : **tables système**.

## Spark UI (compute classique)
### Accès et périmètre
- Onglet **Spark UI** de la page du compute, ou lien depuis *Task run details* d'un run de job.
- **Compute classique uniquement** (all-purpose et job compute). En serverless : « *The Spark UI is not available. Instead, use the query profile* ».
- Après le **redémarrage** d'un compute terminé, la Spark UI montre le compute redémarré, **pas l'historique** du compute terminé.
- Les **worker logs** (stdout/stderr/log4j des executors) s'ouvrent aussi depuis la Spark UI (onglet Executors).
- Pour une requête Databricks SQL, le query profile propose aussi *Open in Spark UI* (menu kebab).

### Méthode officielle de diagnostic (Spark UI guide)
1. **Jobs timeline** : forme générale du workload.
2. **Stage le plus long** du job le plus long.
3. **Skew ou spill** dans ce stage.
4. Stage **I/O bound** ? (lecture lourde, peu de pruning)
5. Autres causes de lenteur du stage.

Motifs de la timeline :

| Motif | Signification | Suite |
|---|---|---|
| Barres rouges (jobs échoués, executors retirés) | Échecs | Page *Failing jobs or executors removed* |
| **Trous ≥ 1 minute** au milieu d'un pipeline | Le driver travaille seul (code non Spark, plan complexe, driver surchargé) | Page *Gaps between Spark jobs* |
| Un ou quelques jobs longs | Le gros du temps | Stage le plus long |
| Beaucoup de petits jobs (traits fins de quelques secondes) | Boucle de petites actions | Regrouper le travail |

- Les trous courts sont normaux (coordination du driver). Un job s'affiche « en cours » dès sa **soumission**, pas au démarrage de sa 1re tâche.

### Stages : skew et spill
**Skew**
- Page du stage → **Summary Metrics** → comparer **Max** et **75th percentile** de *Duration*. Doc : si le **Max dépasse le 75e percentile de 50 % ou plus**, le stage a probablement du skew. Stage sain : p75 ≈ Max.
- Correctifs, dans l'ordre :
  - Vérifier que **AQE** gère déjà le skew : il s'applique aux **sort merge joins** et **shuffle hash joins**, **pas aux broadcast joins**.
  - Ajuster `spark.sql.adaptive.skewJoin.skewedPartitionFactor` et `spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes` si les partitions skewées restent sous les seuils.
  - Quelques valeurs de clé dominantes : **salting** (suffixe aléatoire) puis agrégation en **deux étapes**.
  - Skew venant du layout : **Liquid Clustering** (voir [../09-data-modeling/02-liquid-clustering.md](../09-data-modeling/02-liquid-clustering.md)).
  - Écritures déséquilibrées : hint **`REBALANCE`** (AQE requis).

```python
# Salting d'un groupBy sur une clé très déséquilibrée
from pyspark.sql import functions as F
N = 16
salted = df.withColumn("salt", (F.rand() * N).cast("int"))
partial = salted.groupBy("customer_id", "salt").agg(F.sum("amount").alias("s"))
result  = partial.groupBy("customer_id").agg(F.sum("s").alias("amount"))
```

**Spill**
- Statistiques de spill en tête de la page du stage, avec *Peak Execution Memory*. « *If no spill statistics appear, the stage has no spill.* »
- Correctifs : `spark.sql.shuffle.partitions=auto` ; réduire lignes, colonnes ou grosses valeurs (strings, arrays, maps, structs) gardées en mémoire ; instances avec **plus de mémoire** (pour l'ETL batch complexe : **moins de workers, plus gros**) ; en streaming, **limiter le débit d'entrée** pour garder des micro-batches petits.

**Ni skew ni spill** → stage probablement **I/O bound** : revenir au job (*Associated Job Ids*) et regarder lecture et pruning.

### Executors : GC, pertes, mémoire
- **Executors retirés** : regarder d'abord l'**event log du compute** (resize par autoscaling = **normal**, perte d'instances **spot** reprises par le cloud provider). Si l'event log est vide : onglet **Executors** de la Spark UI → logs des executors perdus.
- Cause inexpliquée : la doc indique que « *the likeliest explanation is a memory issue* » (OOM d'executor : partitions trop grosses, skew, UDF, état streaming).
- **GC** : colonne *GC Time* de l'onglet Executors ; un GC élevé par rapport au *Task Time* signale une pression mémoire (règle empirique, pas de seuil officiel).
- **Driver surchargé** : DBR **13.0+**, onglet **Metrics** → *Server load distribution* ; rouge = forte charge. Si c'est le driver, les workers attendent (boucle Python, `collect()`, `withColumn()` en boucle qui construit un plan énorme).
- **Thread dumps** (Executors → *Thread Dump*) : tâche bloquée ou driver figé à 100 %.

### Onglets à connaître

| Onglet | Usage diagnostic |
|---|---|
| Jobs | Timeline, jobs échoués, trous |
| Stages | Summary Metrics (skew), spill, shuffle read/write, input |
| Executors | Executors perdus, GC Time, logs, thread dumps |
| SQL / DataFrame | Plan physique, type de jointure choisi (broadcast, sort merge), métriques par opérateur |
| Structured Streaming | Input rate vs processing rate, durée des batches, état |
| Environment | Configs Spark effectives |
| Storage | Données en cache |

## Driver logs (stdout, stderr, log4j)
- Onglet **Driver logs** de la page du compute : **standard output**, **standard error**, **Log4j**.
- Contenu : `print`, `logging`, stack traces Python et JVM, `java.lang.OutOfMemoryError`, erreurs d'installation de librairies.
- **Accès** : par défaut seuls les utilisateurs **CAN MANAGE** voient les driver logs (job compute et all-purpose en mode *dedicated* ou *standard*). `spark.databricks.acl.needAdminPermissionToViewLogs false` ouvre l'accès à CAN ATTACH TO et CAN RESTART. En **mode Standard**, la doc de débogage streaming précise que seuls les admins voient les driver logs et que les **logs d'executors ne sont pas disponibles**.
- ⚠️ Les **secrets ne sont pas masqués** dans stdout/stderr du driver.
- Serverless : seulement les **logs applicatifs côté client** ; pour les jobs serverless, livraison des logs vers un Volume UC en **Beta** (voir plus bas).

## Event log du compute (60 jours)
- Cycle de vie du compute : création, démarrage, **resize / autoscaling**, perte d'instances, édition de config, **terminaison et sa raison** (`termination_reason`).
- Rétention : **60 jours**. Export **CSV ou Excel**, limité aux événements filtrés et à **10 000 lignes**.
- Événements d'init scripts : `INIT_SCRIPTS_STARTED`, `INIT_SCRIPTS_FINISHED` (avec la durée ; scripts globaux sous la clé `"global"`, cluster-scoped sous `"cluster"` ; loggés pour un seul nœud).
- Non disponible en serverless.
- Compute **terminé** : supprimé définitivement **30 jours** après la terminaison, sauf s'il est **épinglé** (jusqu'à **100** computes, par les admins) ou redémarré.

```bash
# Événements d'un compute par le CLI, filtrés par type
databricks clusters events 0123-456789-abcde123
databricks clusters events --json '{"cluster_id": "0123-456789-abcde123", "event_types": ["TERMINATING", "INIT_SCRIPTS_FINISHED"]}'
```
- Avec `--json`, le `cluster_id` va **dans le JSON** : le CLI refuse alors tout argument positionnel.
- `TERMINATING`, `INIT_SCRIPTS_STARTED` et `INIT_SCRIPTS_FINISHED` sont des valeurs de l'énumération `EventType` de l'API Clusters.

## Metrics et `system.compute.node_timeline`
- Onglet **Metrics** (compute classique all-purpose et job) : CPU, mémoire, réseau, disque par nœud, **collectés chaque minute**, avec sélecteur de dates pour l'historique.
- Équivalent SQL sur la durée : `system.compute.node_timeline` (voir [../04-monitoring-alerting/01-tables-systeme.md](../04-monitoring-alerting/01-tables-systeme.md)).

## Cluster log delivery (Volume UC)

| Point | Valeur |
|---|---|
| Destinations | **Volume UC** (recommandé, « *most secure* » avec UC), **S3**, **DBFS** (legacy, seulement si DBFS root et mounts non désactivés) |
| Fréquence | Livraison **toutes les 5 minutes**, **archivage horaire** ; continue jusqu'à la terminaison |
| Chemin | `<log-path>/<cluster_id>/…` (driver, executors, events) ; init scripts : `<cluster_id>/init_scripts/<cluster_id>_<container-ip>/` |
| Volume : prérequis | Compute UC en mode **Standard**, ou **Dedicated assigné à un utilisateur** (pas à un groupe) ; le propriétaire ou l'utilisateur assigné a **`READ VOLUME` + `WRITE VOLUME`** |
| S3 : prérequis | Instance profile avec **`PutObject` + `PutObjectAcl`** |
| Configuration | Compute → *Advanced* → onglet **Logging**. Job compute : Job details → section Compute → *Configure* → *Advanced* → *Logging* |
| DBR 19+ | Logs des UDF isolées (`spark.databricks.safespark.logsInjection.udfLogDelivery.enabled true`) dans un sous-dossier `udf` |

```json
"cluster_log_conf": {
  "volumes": { "destination": "/Volumes/ops/logs/cluster_logs" }
}
```

- **Init scripts** : sans log delivery, les logs vont dans `/databricks/init_scripts` **sur le nœud** (lisibles par `%sh` tant que le compute tourne). Un cluster qui **échoue au démarrage** n'est plus accessible : seule la log delivery **configurée avant l'échec** permet de lire stdout/stderr du script (fichiers `<timestamp>_<log-id>_<script>.sh.stdout.log` / `.stderr.log`).
- **Serverless (jobs uniquement)** : *Serverless log delivery to Unity Catalog volumes*, **Beta** ; environnement serverless **version 5+**, activé par un admin dans *Settings > Compute > Log delivery* (niveau workspace) ; livraison **asynchrone après la fin du job** (plusieurs minutes) ; pas pour les pipelines ni les notebooks interactifs ; ni métriques ni query profiles.

## Query profile (warehouses SQL et serverless)
### Accès
- **Query history** → requête → *See query profile*.
- **Notebook** attaché à un warehouse ou au serverless : *See performance* sous la cellule → requête.
- **Jobs UI** : pour les jobs exécutés sur warehouse SQL ou serverless. **Pipelines** : onglet *Query History*.
- Droits : **propriétaire de la requête** ou au moins **CAN MONITOR** sur le warehouse. *Share* (URL) nécessite **CAN MANAGE** ; sinon *Download* en **JSON**, puis *Import query profile (JSON)* (non sauvegardé dans le workspace).

### Ce qu'il montre
- DAG d'opérateurs (Scan, Join, Union, Shuffle, Hash/Sort, Filter) avec **temps passé**, **lignes**, **pic mémoire** par opérateur.
- Résumé : temps de tâches agrégé, I/O, découpage du temps (scheduling, optimisation et **pruning de fichiers**, exécution) ; icône filtre = **% de données élaguées** au scan.
- **Performance insights** (classés par impact estimé) :

| Insight | Signal |
|---|---|
| `DATA_SKEW` | Données réparties de façon inégale |
| `DATA_SPILL` | Spill disque (warehouse : augmenter la taille) |
| `DATA_FILE_SIZE` | Beaucoup de petits fichiers lus |
| `COVERAGE_FILTER_KEYS_CLUSTERING` / `_PARTITIONING` | Clés de clustering / partition absentes des filtres |
| `COVERAGE_STATS_DELTA` / `COVERAGE_STATS_OPTIMIZER` | Statistiques de data skipping / CBO manquantes |
| `EXPLODING_JOIN` / `SELECTIVE_JOIN` | Jointure qui multiplie / réduit fortement les lignes |
| `CONCURRENT_WRITE` | Conflits d'écriture concurrente |
| `EXCESSIVE_QUEUE_TIME` | Attente dans la file du warehouse |
| `COMPUTE_SIZE` | Job ou pipeline serverless limité par le rate limit de son compute |
| `MANUAL_DATA_LAYOUT` | Table qui gagnerait au Liquid Clustering automatique |

Détail de la lecture d'un profil (join strategy, shuffle, data skipping) : [../05-cost-performance/06-query-profile.md](../05-cost-performance/06-query-profile.md).

## Tables système (395 jours)
### `system.lakeflow.*` (jobs et pipelines)
- Tables : `jobs`, `job_tasks`, `job_run_timeline`, `job_task_run_timeline`, `pipelines`, `pipeline_update_timeline` (schéma anciennement nommé `workflow`).
- Rétention **395 jours** (`pipelines` : indéfinie ; `jobs`/`job_tasks` SCD2 gardent le dernier enregistrement de chaque entité).
- Données de **tous les workspaces du compte dans la même région cloud** ; disponibles en général **en moins d'une heure**.
- Chaque ligne de timeline couvre **au plus 1 heure** : un run long produit plusieurs lignes avec le même `run_id`. `result_state` et `termination_code` ne sont remplis que sur la **dernière tranche** (NULL sinon) → filtrer `result_state IS NOT NULL`.
- `result_state` : `SUCCEEDED`, `FAILED`, `SKIPPED`, `CANCELLED`, `TIMED_OUT`, `ERROR`, `BLOCKED`. `termination_code` : `SUCCESS`, `DRIVER_ERROR`, `CLUSTER_ERROR`, `RUN_EXECUTION_ERROR`, `UNAUTHORIZED_ERROR`, `LIBRARY_INSTALLATION_ERROR`, `CLOUD_FAILURE`…

```sql
-- Taux d'échec par job sur 6 mois (une ligne par run grâce au filtre sur la dernière tranche)
SELECT job_id,
       COUNT(*) AS runs,
       COUNT_IF(result_state IN ('FAILED','TIMED_OUT','ERROR')) AS failures,
       ROUND(100 * COUNT_IF(result_state IN ('FAILED','TIMED_OUT','ERROR')) / COUNT(*), 1) AS pct_failed
FROM system.lakeflow.job_run_timeline
WHERE period_start_time >= current_timestamp() - INTERVAL 180 DAYS
  AND result_state IS NOT NULL
GROUP BY job_id
ORDER BY failures DESC;

-- Quelles tâches échouent le plus, et pourquoi, sur 90 jours ?
SELECT job_id, task_key, termination_code, COUNT(DISTINCT run_id) AS failures
FROM system.lakeflow.job_task_run_timeline
WHERE period_start_time > current_timestamp() - INTERVAL 90 DAYS
  AND result_state IN ('FAILED', 'TIMED_OUT', 'ERROR')
GROUP BY ALL ORDER BY failures DESC;
```

### `system.query.history`
- Couvre : **warehouses SQL**, **serverless** (notebooks et jobs), **pipelines** (serverless ou classiques). `compute.type` ∈ `WAREHOUSE`, `SERVERLESS_COMPUTE`, `CLASSIC_COMPUTE` (pipelines classiques). Ne couvre pas les notebooks/jobs sur compute classique.
- Accès par défaut : **account admins**. `statement_text` = `<REDACTED>` sauf pour les account admins et le groupe **`databricks_pii_access`**.
- Colonnes clés : `execution_status` (`FINISHED`/`FAILED`/`CANCELED`), `error_message`, `total_duration_ms` (hors fetch), `read_bytes`, `spilled_local_bytes`, `query_source.job_info.job_id`, `compute.warehouse_id`.

```sql
SELECT start_time, execution_status, error_message, total_duration_ms, spilled_local_bytes
FROM system.query.history
WHERE query_source.job_info.job_id = '123456'
  AND start_time >= current_date() - INTERVAL 7 DAYS
ORDER BY total_duration_ms DESC;
```

Détail de toutes les tables (billing, access, compute) : [../04-monitoring-alerting/01-tables-systeme.md](../04-monitoring-alerting/01-tables-systeme.md).

## Event log du pipeline
- Fonction : `event_log( { TABLE(table_name) | pipeline_id } )` ; Databricks SQL ou DBR **13.3 LTS+** ; appelable seulement par le **propriétaire** de la streaming table / MV (par défaut, seul le **run-as** du pipeline lit la table d'event log).
- `event_type` utiles : `flow_progress` (métriques, **expectations** dans `details:flow_progress.data_quality.expectations`), `update_progress` (`COMPLETED`/`FAILED`/`CANCELED`), `flow_definition` (lineage), `user_action`, `operation_progress` (Auto Loader), `autoscale`, `cluster_resources`.

```sql
SELECT timestamp, message, error
FROM event_log('a1b2c3d4-…')
WHERE level = 'ERROR' OR event_type = 'update_progress'
ORDER BY timestamp DESC;
```
Approfondissement : [../04-monitoring-alerting/03-event-log.md](../04-monitoring-alerting/03-event-log.md).

## Tableaux de comparaison / de décision

| Source | Compute | Rétention | Granularité |
|---|---|---|---|
| Spark UI | Classique | Vie du compute (perdue au restart) | Un run, stage, tâche |
| Driver logs | Classique | Vie du compute (sauf log delivery) | Un compute |
| Event log du compute | Classique | **60 jours** | Un compute |
| Log delivery | Classique (+ jobs serverless en Beta) | Celle du stockage cible | Un compute, toutes les 5 min |
| Query profile | Warehouse, serverless | Non précisée par la doc : *Download* en JSON pour garder un profil | Une requête |
| `system.query.history` | Warehouse, serverless, pipelines | Table système | Toutes les requêtes du compte (région) |
| `system.lakeflow.*` | Tous | **395 jours** | Tous les jobs/pipelines (région) |
| Event log du pipeline | Pipelines | Table d'event log | Un pipeline |

| Symptôme | Premier réflexe |
|---|---|
| Task lente sur serverless | Query profile, insight `DATA_SKEW` / `DATA_SPILL` |
| Une tâche Spark 30× plus longue que les autres | Stage → Summary Metrics, Max vs p75 |
| Cluster *Terminated* avant de démarrer | Event log (raison) puis logs d'init script livrés |
| Trou de plusieurs minutes entre deux jobs Spark | Metrics → charge du driver, code non Spark |
| Tendance d'échecs sur un trimestre | `job_task_run_timeline` |

## Pièges d'examen
- Chercher la **Spark UI** ou les **driver logs** d'un job **serverless** : n'existent pas → query profile, `system.query.history`.
- Chercher 6 mois d'échecs dans l'**UI des runs** ou l'**event log** (60 jours) au lieu de `system.lakeflow.*` (395 jours).
- Croire que la Spark UI d'un compute redémarré montre encore le run d'avant.
- Penser que la log delivery est rétroactive : les logs d'init script d'un cluster qui n'a jamais démarré ne sont lisibles que si elle était **configurée avant**.
- Volume de logs sur un compute **Dedicated assigné à un groupe** : non supporté.
- Compter les runs de `job_run_timeline` sans filtrer `result_state IS NOT NULL` : les runs de plus d'une heure sont comptés plusieurs fois.
- Croire que `system.query.history` montre le texte SQL à tout le monde : `<REDACTED>` hors account admins / `databricks_pii_access`.
- Diagnostiquer du skew avec la **moyenne** : on compare **Max** et **75e percentile**.
- Ajouter des workers quand la timeline montre des **trous** dus au driver : le goulot est le driver.

## Questions flash
1. Un job serverless est lent. Où voir le temps par opérateur et le pruning ?
<details><summary>Réponse</summary>

Dans le **query profile** (depuis la query history ou le run du job). La Spark UI n'est pas disponible en serverless.
</details>

2. Quel critère officiel signale du skew dans la Spark UI ?
<details><summary>Réponse</summary>

Dans *Summary Metrics* du stage, une durée **Max** supérieure d'au moins **50 %** au **75e percentile**.
</details>

3. Combien de temps l'event log d'un compute est-il conservé, et quelle est la limite d'export ?
<details><summary>Réponse</summary>

**60 jours** ; export CSV/Excel des événements filtrés, **10 000 lignes** max.
</details>

4. À quelle fréquence la cluster log delivery écrit-elle, et où ?
<details><summary>Réponse</summary>

Toutes les **5 minutes** (archivage horaire), dans `<log-path>/<cluster_id>/` ; Volume UC recommandé.
</details>

5. Quels prérequis pour livrer les logs dans un Volume ?
<details><summary>Réponse</summary>

Compute UC en mode **Standard** ou **Dedicated assigné à un utilisateur** (pas à un groupe), et `READ VOLUME` + `WRITE VOLUME` pour le propriétaire ou l'utilisateur assigné.
</details>

6. Quelle est la rétention des tables `system.lakeflow.*` ?
<details><summary>Réponse</summary>

**395 jours** (la table `pipelines` : indéfinie).
</details>

7. Pourquoi `result_state` est-il NULL sur certaines lignes de `job_run_timeline` ?
<details><summary>Réponse</summary>

Chaque ligne couvre au plus une heure ; `result_state` et `termination_code` ne sont remplis que sur la **dernière tranche** du run.
</details>

8. Qui peut lire `statement_text` en clair dans `system.query.history` ?
<details><summary>Réponse</summary>

Les **account admins** et les membres du groupe **`databricks_pii_access`** ; sinon `<REDACTED>`.
</details>

9. Les executors disparaissent pendant un job classique. Que regarder en premier ?
<details><summary>Réponse</summary>

L'**event log du compute** (autoscaling = normal, perte de spot). S'il ne dit rien : onglet **Executors** de la Spark UI et leurs logs ; cause la plus probable : mémoire.
</details>

10. Qui peut appeler `event_log(TABLE(cat.sch.mv))` ?
<details><summary>Réponse</summary>

Seulement le **propriétaire** de la streaming table ou de la materialized view.
</details>

## Sources
- https://docs.databricks.com/aws/en/compute/serverless/limitations — pas de Spark UI ni de Spark logs en serverless, query profile à la place, pas d'event log de compute
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/ — méthode en 5 étapes du diagnostic Spark UI
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/jobs-timeline — motifs de la timeline, trous ≥ 1 minute
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/long-spark-stage-page — skew (Max vs p75, +50 %), spill, correctifs (AQE, salting, REBALANCE)
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/failing-spark-jobs — jobs échoués, executors retirés, event log d'abord
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/spark-job-gaps — trous : driver surchargé, code non Spark, Server load distribution (DBR 13.0+)
- https://docs.databricks.com/aws/en/compute/clusters-manage — event log 60 jours / 10 000 lignes, driver logs et droits, Metrics chaque minute, compute terminé supprimé après 30 jours
- https://docs.databricks.com/aws/en/compute/configure — compute log delivery (Volume, S3, DBFS legacy, 5 min, prérequis)
- https://docs.databricks.com/aws/en/init-scripts/logs — chemin `init_scripts`, `/databricks/init_scripts`, événements INIT_SCRIPTS_*
- https://docs.databricks.com/aws/en/compute/serverless/log-delivery — log delivery serverless (Beta, jobs seulement, environnement 5+)
- https://docs.databricks.com/aws/en/compute/troubleshooting/debugging-spark-ui — thread dumps, accès aux logs selon le mode d'accès
- https://docs.databricks.com/aws/en/sql/user/queries/query-profile — accès, droits (CAN MONITOR), Share / Download JSON
- https://docs.databricks.com/aws/en/sql/user/queries/performance-insights — liste des performance insights
- https://docs.databricks.com/aws/en/admin/system-tables/jobs — tables `system.lakeflow`, 395 jours, tranches horaires, `result_state`, `termination_code`
- https://docs.databricks.com/aws/en/admin/system-tables/query-history — `system.query.history`, compute couvert, redaction
- https://docs.databricks.com/aws/en/sql/language-manual/functions/event_log — syntaxe `event_log`, propriétaire seulement
- https://docs.databricks.com/aws/en/ldp/monitor-event-logs — `event_type` du pipeline event log
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/jobs-commands — `get-run --include-resolved-values`
- https://github.com/databricks/cli/blob/main/cmd/workspace/clusters/clusters.go — `clusters events` : avec `--json`, aucun argument positionnel, `cluster_id` dans le JSON
- https://github.com/databricks/databricks-sdk-go/blob/main/service/compute/model.go — énumération `EventType` (`TERMINATING`, `INIT_SCRIPTS_STARTED`, `INIT_SCRIPTS_FINISHED`)
