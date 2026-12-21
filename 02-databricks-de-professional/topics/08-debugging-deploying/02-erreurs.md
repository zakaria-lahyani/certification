# Erreurs classiques : symptôme → cause → correctif — Databricks DE Professional
> Fiche détaillée du sujet « Erreurs » de la mind map de [08 — Debugging and Deploying](../08-debugging-deploying.md). Section(s) du guide officiel : **Section 8 — Debugging and Deploying**, objectifs 1 et 2 (*Identify pertinent diagnostic information… to troubleshoot errors* ; *Analyze the errors and remediate the failed job runs*).

## L'essentiel en 5 lignes
- **OOM du driver** (`collect()`, `toPandas()`, gros broadcast, boucle Python) : on reste **distribué** ou on grossit le **driver** ; **ajouter des workers ne change rien**.
- **OOM / perte d'executor** : partitions trop grosses, **skew**, UDF, état streaming → `spark.sql.shuffle.partitions=auto`, AQE / salting, **plus de mémoire par cœur**.
- **Permission refusée dans un job** : regarder l'identité **Run as** ; le `GRANT` va au **service principal** qui exécute, pas au développeur.
- **Changement d'opération avec état** (clés de `groupBy`, dédup, type de jointure stream-stream, schéma d'état) = **nouveau checkpoint** + backfill ; ajouter un filtre ou changer le trigger / un rate limit est permis.
- **Conflits Delta** : rendre les opérations **disjointes** (prédicat de partition explicite) ou bénéficier de la **row-level concurrency** (DBR **14.3 LTS+**, deletion vectors, table **non partitionnée**) ; un checkpoint partagé par deux streams = `ConcurrentTransactionException`.

## Méthode : lire l'erreur avant d'agir
1. **Message de la tâche** (*Task run details*) : classe d'erreur (`[ERROR_CLASS] … SQLSTATE: xxxxx`), stack trace, paramètres résolus.
2. **Où l'erreur s'est produite** : driver (stack trace Python / `OutOfMemoryError` dans log4j du driver) ou executors (tâches en échec dans Stages / Executors).
3. **Qui exécute** : identité *Run as* du job, mode d'accès du compute.
4. **Ce qui a changé** : code, schéma de la source, config du job, version du runtime, autre job qui écrit la même table.
5. Corriger, puis **réparer** le run (voir [03-repair-run.md](03-repair-run.md)) en pensant à l'**idempotence**.

Outils de diagnostic détaillés : [01-diagnostic.md](01-diagnostic.md).

## OOM du driver (`collect`, `toPandas`)
**Symptômes**
- Notebook ou tâche : *The spark driver has stopped unexpectedly and is restarting* ; log4j du driver : `java.lang.OutOfMemoryError: Java heap space`, souvent avec `collectToPython` / `collect` dans la stack trace.
- Onglet Executors **sain** (pas de tâches en échec) : le problème n'est pas distribué.
- Timeline : longs **trous** pendant lesquels seul le driver travaille ; Metrics → *Server load distribution* rouge sur le driver.

**Causes**
- `collect()`, `toPandas()`, `take(n)` énorme : toutes les lignes reviennent dans la JVM puis dans le Python du driver.
- **Broadcast** d'une table trop grosse (le driver la construit avant de l'envoyer).
- Boucle Python sur des lignes, `withColumn()` en boucle (plan gigantesque), beaucoup de petits jobs.
- Trop de notebooks / requêtes concurrents sur un même compute all-purpose.

**Correctifs**
| Cause | Correctif |
|---|---|
| `toPandas()` d'une grosse table | Agréger ou filtrer **avant**, écrire le résultat dans une table, pandas API on Spark |
| Broadcast trop gros | Laisser AQE choisir, retirer le hint `BROADCAST`, baisser le seuil de broadcast |
| Boucle Python / `withColumn` en boucle | `select` unique avec toutes les colonnes, opérations vectorisées |
| Vrai besoin de mémoire driver | **Type de driver plus gros** (option *high memory* en serverless pour les notebooks, voir [../01-code-python-sql/07-compute.md](../01-code-python-sql/07-compute.md)) |

```python
# Mauvais : 400 M de lignes rapatriées sur le driver
pdf = spark.table("silver.events").toPandas()

# Bon : le calcul reste distribué, seul un petit résultat revient
(spark.table("silver.events")
      .groupBy("event_date", "country").count()
      .write.mode("overwrite").saveAsTable("gold.events_daily"))
```

⚠️ **Ajouter des workers** n'ajoute pas un octet de mémoire au driver.

## OOM et perte d'executors (partitions)
**Symptômes** : `ExecutorLostFailure`, tâches en échec puis relancées, executors marqués *dead* dans l'onglet Executors, spill important, GC Time élevé.

**Diagnostic**
1. **Event log du compute** d'abord : un executor retiré par **autoscaling** est normal ; une **perte d'instance spot** n'est pas un bug de code.
2. Sinon : Spark UI → Stages → Summary Metrics. Max ≥ 1,5 × p75 → **skew**. Spill présent → partitions trop grosses.
3. Logs de l'executor perdu (onglet Executors). Doc : sans cause claire, « *the likeliest explanation is a memory issue* ».

**Causes et correctifs**
| Cause | Correctif |
|---|---|
| Partitions de shuffle trop grosses | `spark.sql.shuffle.partitions=auto` (ou une valeur plus haute) |
| Skew de jointure | AQE skew join (sort merge / shuffle hash, pas broadcast), seuils `skewJoin.*`, ou broadcast du petit côté |
| Skew d'agrégation | **Salting** + agrégation en deux étapes |
| UDF Python gourmande | Fonction native Spark, pandas UDF avec batches plus petits |
| État streaming qui gonfle | **Watermark** pour borner l'état (voir [../01-code-python-sql/09-streaming-etat.md](../01-code-python-sql/09-streaming-etat.md)) |
| Données volumineuses par tâche | Instances avec **plus de mémoire par cœur** ; pour l'ETL complexe, moins de workers plus gros |

## `ModuleNotFoundError` et conflits de librairies (rappel)
- Symptômes : `ModuleNotFoundError`, `ResolutionImpossible`, erreur `LIBRARY_INSTALLATION_ERROR` (valeur de `termination_code` dans `system.lakeflow`).
- Correctif : déclarer et **épingler** la librairie dans l'**environment** serverless de la tâche (`environment_key` + `dependencies`), dans `libraries` de la tâche classique, ou dans le bundle.
- Traité en profondeur dans [../01-code-python-sql/02-dependances.md](../01-code-python-sql/02-dependances.md).

## Permission refusée : penser au `run_as`
**Symptômes** : `[INSUFFICIENT_PERMISSIONS] Insufficient privileges: User does not have USE SCHEMA on Schema 'main.sales'` (ou `SELECT`, `MODIFY`, `READ VOLUME`…), `PERMISSION_DENIED`, `UNAUTHORIZED_ERROR` dans `termination_code`.

**Piège classique** : le notebook marche quand le développeur le lance, mais échoue dans le job. Le job tourne avec l'identité **Run as** (souvent un **service principal** en prod) qui n'a pas les mêmes droits.

**Correctif** : donner le **minimum** au principal d'exécution, pas au développeur.
```sql
GRANT USE CATALOG ON CATALOG main                TO `sp-etl-prod`;
GRANT USE SCHEMA  ON SCHEMA  main.sales          TO `sp-etl-prod`;
GRANT SELECT      ON TABLE   main.sales.orders   TO `sp-etl-prod`;
GRANT MODIFY      ON TABLE   main.sales.orders_agg TO `sp-etl-prod`;
GRANT READ VOLUME ON VOLUME  main.sales.landing  TO `sp-etl-prod`;
```
- Pour **créer** une table : `CREATE TABLE` sur le schéma (+ `USE CATALOG`, `USE SCHEMA`).
- Dans un bundle, l'identité d'exécution vient de `run_as` ; l'identité qui **déploie** peut être différente (voir [04-bundles.md](04-bundles.md)).
- Modèle de privilèges UC : [../06-security-compliance/01-moindre-privilege-uc.md](../06-security-compliance/01-moindre-privilege-uc.md).

## Schema mismatch à l'écriture
| Message / classe | Cause | Correctif |
|---|---|---|
| `DELTA_METADATA_MISMATCH` (SQLSTATE 42KDG) : *A schema mismatch detected when writing to the Delta table* | Nouvelle colonne dans la source | `.option("mergeSchema", "true")` (append) ; pour les autres opérations `spark.databricks.delta.schema.autoMerge.enabled = true` |
| `DELTA_METADATA_MISMATCH` sous-cas *OVERWRITE_REQUIRED* | Changement de schéma ou de partitionnement par overwrite | `.option("overwriteSchema", "true")` |
| `DELTA_METADATA_MISMATCH` sous-cas *ACL_ENABLED* | Table ACLs actives : pas de migration automatique | `ALTER TABLE … ADD COLUMNS` |
| `DELTA_FAILED_TO_MERGE_FIELDS` : *Failed to merge fields 'x' and 'x'* | **Type incompatible** (INT vs STRING, échelle de DECIMAL différente) | `CAST` explicite dans la source, ou réécriture / full refresh volontaire |

```python
(df.write.format("delta")
   .mode("append")
   .option("mergeSchema", "true")        # ajoute les nouvelles colonnes
   .saveAsTable("main.sales.orders"))
```
```sql
-- MERGE avec évolution de schéma (DBR 15.2+ ; Databricks recommande l'évolution par opération plutôt que la conf de session)
MERGE WITH SCHEMA EVOLUTION INTO main.sales.orders t
USING updates s ON t.order_id = s.order_id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
```
- `mergeSchema` **ajoute** des colonnes ; il ne convertit pas un type incompatible.
- **Streaming** : une lecture en streaming **échoue** quand elle rencontre un commit qui change les métadonnées de la table source ; il faut redémarrer le stream. L'évolution de schéma d'Auto Loader arrête aussi le stream à la découverte d'une nouvelle colonne : Databricks recommande de configurer les jobs streaming pour **redémarrer automatiquement** (retries), car « *some capabilities, including schema evolution, require that Structured Streaming workloads retry automatically* ».

## Checkpoint incompatible après un changement de code
Règle : un **checkpoint** mémorise offsets **et état**. Certains changements de requête sont incompatibles avec un checkpoint existant ; le redémarrage échoue alors avec des erreurs imprévisibles.

| Changement | Avec le même checkpoint ? |
|---|---|
| Ajouter / retirer un **filtre** | Autorisé |
| Projection de même schéma de sortie | Autorisé |
| Changer le **trigger** (intervalle ↔ incrémental) | Autorisé |
| Ajouter / changer un **rate limit** (`maxFilesPerTrigger`, `maxOffsetsPerTrigger`) | Autorisé |
| Changer le **topic Kafka de sortie** | Autorisé |
| Changer le nombre ou le type de **sources** | Interdit par défaut (*source evolution* avec sources nommées : DBR **18.2+**, nécessite un checkpoint neuf) |
| Changer les topics / chemins **souscrits** | « *Generally not allowed* » (résultats imprévisibles) |
| Changer le **chemin d'un file sink**, passer d'un sink Kafka à un sink fichier | Interdit |
| Changer les **clés de `groupBy`** ou les agrégats | **Interdit** |
| Changer les clés de **déduplication** | **Interdit** |
| Jointure stream-stream : colonnes d'équi-jointure, **type de jointure**, schéma | **Interdit** |
| `flatMapGroupsWithState` : schéma d'état ou type de timeout | **Interdit** |

**Correctif quand le changement est interdit** : nouveau `checkpointLocation`. Le stream **repart de zéro** (ou du point de départ configuré de la source) : prévoir le **backfill** ou le retraitement de la cible (souvent un overwrite / full refresh).

```python
(spark.readStream.table("bronze.orders")
      .withWatermark("event_ts", "1 hour")
      .groupBy("customer_id", "region")                      # clés modifiées
      .count()
      .writeStream
      .option("checkpointLocation", "/Volumes/ops/chk/orders_by_cust_v2")   # NOUVEAU checkpoint
      .outputMode("update")
      .toTable("silver.orders_by_customer_v2"))
```
- ⚠️ Ne **jamais** supprimer à la main des fichiers d'un checkpoint pour « faire passer » un changement : offsets et état deviennent incohérents.
- ⚠️ **Un checkpoint par requête**, jamais partagé (sinon `ConcurrentTransactionException`).

## Conflits d'écriture concurrente Delta
| Exception | Cause | Correctif |
|---|---|---|
| `ConcurrentAppendException` (`DELTA_CONCURRENT_APPEND`) | Une autre transaction a **ajouté des fichiers** dans une partition (ou n'importe où dans une table non partitionnée) que **votre opération lit** | Rendre les lectures **disjointes** : prédicat de partition explicite dans le `MERGE`/`UPDATE`/`DELETE` ; retry |
| `ConcurrentDeleteReadException` | Un fichier lu a été **supprimé/réécrit** par une autre transaction (`MERGE`, `UPDATE`, `DELETE`, compaction) | Opérations sur des fichiers disjoints, retry de l'opération qui lit |
| `ConcurrentDeleteDeleteException` | Deux opérations suppriment le **même fichier** (ex. deux compactions) | Sérialiser les opérations de maintenance |
| `MetadataChangedException` | `ALTER TABLE` ou écriture qui change le schéma en parallèle | Sérialiser les changements de métadonnées (ils peuvent faire échouer **toutes** les écritures concurrentes, même `INSERT`) |
| `ConcurrentTransactionException` | **Deux streams partagent le même checkpoint** | Un checkpoint par requête |
| `ProtocolChangedException` | Upgrade de protocole, ou création/remplacement concurrent d'une table | Éviter les créations concurrentes, mettre à jour le runtime |

Sous-cas de `DELTA_CONCURRENT_APPEND` dans le message : `WITH_PARTITION_HINT` (partition modifiée qu'il fallait lire → retry), `ROW_LEVEL_CHANGES` (mêmes lignes → retry), `WHOLE_TABLE_READ` (la transaction a lu **toute la table** → ajouter des filtres).

```sql
-- Deux jobs, l'un pour FR, l'autre pour DE, sur une table partitionnée par country
MERGE INTO sales.orders t
USING updates_fr s
ON t.order_id = s.order_id AND t.country = 'FR'    -- prédicat explicite : fichiers disjoints
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
```

**Row-level concurrency**
- Activée **automatiquement** si : DBR **14.3 LTS+**, **deletion vectors** activés, table **non partitionnée** (« *Partitioned tables don't allow row-level concurrency* » ; une table en Liquid Clustering est non partitionnée).
- Conflits alors jugés **à la ligne** : en WriteSerializable (défaut), `INSERT` ne conflit plus avec `UPDATE`/`DELETE`/`MERGE` ; deux `UPDATE`/`DELETE`/`MERGE` ne conflictent que s'ils modifient **la même ligne**.
- Avec **row tracking**, résout aussi les conflits entre écritures et `OPTIMIZE` (Liquid Clustering ou `ZORDER BY`).
- Limites : conditions sur types complexes, expressions non déterministes, sous-requêtes → retour au comportement classique.

## Doublons après une relance (idempotence)
- Un repair ou un retry **relance la tâche depuis le début** ; « *Lakeflow Jobs doesn't make tasks idempotent* ». Un `append` partiellement écrit puis rejoué crée des **doublons**.
- Écritures idempotentes :
  - `MERGE` sur une clé ;
  - `INSERT OVERWRITE` / `replaceWhere` sur la tranche traitée ;
  - `foreachBatch` (garantie *at-least-once* seulement) : options `txnAppId` + `txnVersion` liée au `batchId` (Delta ignore un batch rejoué) ; changer `txnAppId` à chaque **nouveau checkpoint** ;
  - Auto Loader / streaming avec checkpoint : exactly-once vers une table Delta.

```python
def upsert(batch_df, batch_id):
    (batch_df.write.format("delta")
        .option("txnAppId", "orders_upsert")
        .option("txnVersion", batch_id)
        .mode("append").saveAsTable("silver.orders"))
```

## Cluster *Terminated* au démarrage
- Event log du compute → **raison de terminaison** (quota de cloud, capacité insuffisante, échec d'init script, réseau, instance profile).
- Init script en échec : logs dans `<log-path>/<cluster-id>/init_scripts/` si la log delivery était configurée (voir [01-diagnostic.md](01-diagnostic.md)).
- Codes de terminaison détaillés : fiche Associate [06 — Troubleshooting](../../../01-databricks-de-associate/topics/06-troubleshooting-optimization.md).

## Tableaux de comparaison / de décision
| Symptôme | Où regarder | Correctif type | Mauvaise réponse classique |
|---|---|---|---|
| OOM driver après `toPandas()` | log4j du driver | Rester distribué, driver plus gros | Plus de workers |
| `ExecutorLostFailure` + 1 tâche très longue | Stages → Summary Metrics | AQE skew / salting | Driver plus gros |
| `INSUFFICIENT_PERMISSIONS` en job seulement | Run as du job | `GRANT` au SP | `GRANT` au développeur |
| *A schema mismatch detected when writing* | Message | `mergeSchema` | `overwriteSchema` sur un append |
| *Failed to merge fields* | Message | `CAST` | `mergeSchema` |
| Stream ne redémarre pas après changement des clés | Driver logs | Nouveau checkpoint + backfill | Effacer `state/` |
| `ConcurrentAppendException` sur `MERGE` | Message, `DESCRIBE HISTORY` | Prédicat disjoint, row-level concurrency | Retry sur l'`INSERT` de l'autre job |
| `ConcurrentTransactionException` | Config des streams | Checkpoint distinct | Plus de partitions |
| Doublons après repair | Données | `MERGE` / `replaceWhere` / `txnVersion` | Compter sur le repair |

## Pièges d'examen
- Ajouter des **workers** pour un OOM du **driver**.
- Donner le `GRANT` au **développeur** alors que le job tourne en `run_as` service principal.
- Croire que `mergeSchema` règle un **changement de type** incompatible (`DELTA_FAILED_TO_MERGE_FIELDS`).
- **Supprimer des fichiers du checkpoint** pour faire passer un changement de clé de `groupBy` : on crée un **nouveau** checkpoint et on prévoit le backfill.
- Penser qu'**ajouter un filtre** ou changer le **trigger** impose un nouveau checkpoint : c'est autorisé.
- **Partager un checkpoint** entre deux streams → `ConcurrentTransactionException`.
- Relancer l'**`INSERT`** de l'autre job après un `ConcurrentAppendException` : c'est l'opération qui **lit** (`MERGE`/`UPDATE`/`DELETE`) qui échoue.
- Croire que la row-level concurrency marche sur une table **partitionnée**.
- Croire qu'un repair rend la tâche idempotente.

## Questions flash
1. Un `toPandas()` sur 400 M de lignes fait tomber le driver. Doubler les workers aide-t-il ?
<details><summary>Réponse</summary>

Non. Les workers n'ajoutent pas de mémoire au driver. Il faut rester distribué (agréger, écrire en table) ou grossir le driver.
</details>

2. Un notebook marche en interactif mais échoue en job avec `INSUFFICIENT_PERMISSIONS`. Que vérifier ?
<details><summary>Réponse</summary>

L'identité **Run as** du job (souvent un SP) : c'est elle qui doit recevoir `USE CATALOG`, `USE SCHEMA`, `SELECT`/`MODIFY`.
</details>

3. *A schema mismatch detected when writing to the Delta table* sur un append avec une nouvelle colonne : correctif ?
<details><summary>Réponse</summary>

`.option("mergeSchema", "true")` (classe `DELTA_METADATA_MISMATCH`). Pour les autres opérations : `spark.databricks.delta.schema.autoMerge.enabled`.
</details>

4. Que signifie `DELTA_FAILED_TO_MERGE_FIELDS` ?
<details><summary>Réponse</summary>

Un **type incompatible** entre la source et la table (ex. INT vs STRING, échelle DECIMAL). Corriger par un `CAST` ; `mergeSchema` ne suffit pas.
</details>

5. Quels changements sont autorisés avec le même checkpoint ?
<details><summary>Réponse</summary>

Ajouter/retirer un filtre, projection de même schéma, changer le trigger, ajouter/changer un rate limit, changer le topic Kafka de sortie.
</details>

6. On passe d'un `groupBy("customer_id")` à `groupBy("customer_id","region")`. Que faire ?
<details><summary>Réponse</summary>

Nouveau `checkpointLocation` (le stream repart de zéro) et backfill / retraitement de la cible.
</details>

7. Quelles conditions activent la row-level concurrency ?
<details><summary>Réponse</summary>

DBR **14.3 LTS+**, **deletion vectors** activés, table **non partitionnée**. Activation automatique.
</details>

8. Deux `MERGE` concurrents sur une table partitionnée par `country`, l'un pour FR, l'autre pour DE, échouent en `ConcurrentAppendException`. Correctif ?
<details><summary>Réponse</summary>

Ajouter un prédicat explicite sur `country` dans la condition de chaque `MERGE` pour que les ensembles de fichiers lus soient **disjoints**.
</details>

9. Quelle exception signale deux streams sur le même checkpoint ?
<details><summary>Réponse</summary>

`ConcurrentTransactionException`.
</details>

10. Comment rendre idempotente une écriture `foreachBatch` rejouée ?
<details><summary>Réponse</summary>

Options `txnAppId` + `txnVersion` (= `batch_id`) sur l'écriture Delta, ou un `MERGE` sur une clé.
</details>

## Sources
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/long-spark-stage-page — skew (Max vs p75), spill, correctifs AQE / salting / REBALANCE / mémoire
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/failing-spark-jobs — executors retirés : event log, autoscaling, spot, mémoire
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/spark-job-gaps — driver surchargé, code non Spark, plan complexe
- https://docs.databricks.com/aws/en/optimizations/isolation/row-level-concurrency — exceptions de conflit, causes, row-level concurrency (14.3 LTS, DV, non partitionnée), matrice de conflits
- https://docs.databricks.com/aws/en/optimizations/isolation-level — changements de métadonnées, streaming reads qui échouent sur un commit de métadonnées
- https://docs.databricks.com/aws/en/error-messages/delta-concurrent-append-error-class — `DELTA_CONCURRENT_APPEND` et ses sous-cas
- https://docs.databricks.com/aws/en/error-messages/delta-metadata-mismatch-error-class — `DELTA_METADATA_MISMATCH` (42KDG), `mergeSchema`, `overwriteSchema`, autoMerge
- https://kb.databricks.com/dbsql/error-delta_merge_incompatible_decimal_type-when-performing-a-merge-operation-in-databricks-runtime-143-lts-or-above — `DELTA_FAILED_TO_MERGE_FIELDS` sur types incompatibles
- https://docs.databricks.com/aws/en/structured-streaming/checkpoints — changements autorisés / interdits, checkpoint jamais partagé, source evolution DBR 18.2+
- https://docs.databricks.com/aws/en/structured-streaming/query-recovery — redémarrage automatique des jobs streaming, évolution de schéma
- https://docs.databricks.com/aws/en/jobs/repair-job-failures — « Lakeflow Jobs doesn't make tasks idempotent »
- https://docs.databricks.com/aws/en/structured-streaming/foreach — écritures idempotentes `txnAppId` / `txnVersion` dans `foreachBatch`, at-least-once
- https://docs.databricks.com/aws/en/tables/update-schema — `MERGE WITH SCHEMA EVOLUTION` (DBR 15.2+), évolution par opération recommandée
- https://docs.databricks.com/aws/en/admin/system-tables/jobs — `termination_code` (`UNAUTHORIZED_ERROR`, `LIBRARY_INSTALLATION_ERROR`…)
