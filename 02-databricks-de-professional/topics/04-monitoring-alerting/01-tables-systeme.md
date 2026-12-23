# Les tables système — Databricks DE Professional
> Fiche détaillée du sujet « Tables système » de la mind map de [04 — Monitoring and Alerting](../04-monitoring-alerting.md). Section(s) du guide officiel : **Section 4 — Monitoring and Alerting** (use Databricks system tables — billing, compute, access, lakeflow — for cost analysis, auditing, and workload monitoring).

## L'essentiel en 5 lignes
- Les tables système sont la mémoire gouvernée du compte : du SQL sur coûts, audit, runs et requêtes, mais jamais du temps réel.
- Par défaut, seuls les **account admins** les lisent ; un metastore admin seul, non. On partage avec `USE CATALOG`, `USE SCHEMA` et `SELECT`.
- Latence typique : billing sous **12 h**, `lakeflow.*`, `query.history`, `compute.*`, `warehouse_events` et `alert_evaluation_history` sous **1 h**, `pipeline_events` sous **5 min**.
- Rétention **395 jours** pour la plupart ; **indéfinie** pour billing, `list_prices`, `compute.clusters`, `node_types` et `lakeflow.pipelines`.
- Trois réflexes de requête : toujours **`SUM`**, prendre la **dernière version** des tables SCD2, filtrer sur la **colonne date** (`usage_date`, `event_date`).

## Fonctionnement : périmètre, latence, rétention
- Le catalogue `system` est géré par Databricks et partagé en OpenSharing depuis un compte hébergé dans la **région du metastore**. Il faut **Unity Catalog** (au moins un workspace UC, metastore en Privilege Model 1.0).
- Une table système contient les données de **tous les workspaces du compte dans la même région**. Les tables *globales* (`billing.usage`, `list_prices`, `access.workspaces_latest`) couvrent toutes les régions.
- **Latence** (valeurs « typiques » des pages de référence) : `billing.usage` en général sous **12 h**, mais seulement pour les lignes `ORIGINAL` (pas les `RETRACTION` ni les `RESTATEMENT`), et plus longtemps pour un nouveau workspace ; `lakeflow.*`, `query.history`, `compute.*`, `warehouse_events`, `alert_evaluation_history` sous **1 h** ; `pipeline_events` sous **5 min**.
- **Rétention** : 395 jours par défaut (gratuite) ; indéfinie pour `billing.usage`, `list_prices`, `billing.cost`, `compute.clusters`, `node_types`, `lakeflow.pipelines`. Un account admin peut la régler de **30 à 3 650 jours** sur les tables compatibles (pas sur celles à rétention indéfinie).

### Catalogue des tables à connaître
Statuts et rétention d'après l'index des tables système (déc. 2026). L'index ne marque que les tables qui ne sont pas GA.

| Table | Statut | Rétention | Contenu |
|---|---|---|---|
| `system.billing.usage` | GA | Indéfinie | Consommation horaire (DBU…) par SKU, avec ids et tags |
| `system.billing.list_prices` | GA | Indéfinie | Historique des prix catalogue par SKU |
| `system.billing.cost` | **Beta** | Indéfinie | Coûts **précalculés**, y compris les add-ons |
| `system.compute.clusters` | GA | Indéfinie | Config des clusters classiques (SCD2, `change_time`) |
| `system.compute.node_types` | GA | Indéfinie | Types de nœuds : cœurs, mémoire, GPU |
| `system.compute.node_timeline` | GA | 395 j | CPU, mémoire, réseau **par nœud et par minute** (classique) |
| `system.compute.warehouses` | GA | 395 j | Config des SQL warehouses (une ligne par changement) |
| `system.compute.warehouse_events` | GA | 395 j | Démarrage, scaling et arrêt des warehouses + `cluster_count` |
| `system.access.audit` | **Public Preview** | 395 j | Journal d'audit (workspace et compte) |
| `system.access.table_lineage` / `column_lineage` | GA | 395 j | Lineage source → cible, entité (`JOB`, `PIPELINE`, `NOTEBOOK`…) |
| `system.lakeflow.jobs` / `job_tasks` | GA | 395 j | Définitions des jobs et tâches (SCD2) |
| `system.lakeflow.job_run_timeline` / `job_task_run_timeline` | GA | 395 j | Runs découpés par heure, `result_state`, `termination_code` |
| `system.lakeflow.pipelines` | GA | Indéfinie | Définitions des pipelines (SCD2) |
| `system.lakeflow.pipeline_update_timeline` | GA | 395 j | Updates des pipelines : `COMPLETED`, `FAILED`, `CANCELED` |
| `system.lakeflow.pipeline_events` | GA | 395 j | Event log de **tous** les pipelines (`details` en VARIANT) |
| `system.query.history` | GA | 395 j | Requêtes des warehouses, du serverless (notebooks, jobs) et des pipelines |
| `system.storage.predictive_optimization_operations_history` | GA | 395 j | Opérations de PO (OPTIMIZE, VACUUM, ANALYZE…) |
| `system.alert.alerts` / `alert_evaluation_history` | GA | 395 j | Config des alertes SQL / une ligne par évaluation |
| `system.data_quality_monitoring.table_results` | GA | 395 j | Résultats de l'anomaly detection |

- `system.compute.clusters` et `node_timeline` **ne contiennent ni le serverless ni les SQL warehouses**.
- L'ancien chemin `system.lakeflow_pipeline_events_preview.pipeline_events` renvoie encore les mêmes données ; on utilise `system.lakeflow.pipeline_events`.

## Facturation : mesurer et attribuer les coûts
### `system.billing.usage` (GA, globale, rétention indéfinie)
Une ligne = une consommation horaire d'un SKU, avec ses identifiants et tags.

| Colonne | À retenir |
|---|---|
| `usage_quantity`, `usage_unit` | Quantité consommée (en général des **DBU**) ; **négative** sur une `RETRACTION` |
| `sku_name`, `cloud` | Clés de jointure avec `list_prices` |
| `usage_date`, `usage_start_time`, `usage_end_time` | Fenêtre horaire ; filtrer sur `usage_date` pour le pruning |
| `usage_metadata` | Struct d'ids : `job_id`, `job_run_id`, `job_name`, `warehouse_id`, `cluster_id`, `instance_pool_id`, `notebook_id`, `notebook_path`, `dlt_pipeline_id`, `dlt_update_id`, `endpoint_name`, `app_id`, `usage_policy_id`, `budget_policy_id` (déprécié)… Seul un sous-ensemble est rempli selon le produit |
| `identity_metadata` | `run_as` (qui a exécuté), `owned_by` (propriétaire du warehouse ou du compute all-purpose), `created_by` |
| `custom_tags` | Tags du compute ou du job, et tags **hérités d'une usage policy** serverless |
| `billing_origin_product` | `JOBS`, `DLT`, `SQL`, `ALL_PURPOSE`, `INTERACTIVE`, `MODEL_SERVING`, `PREDICTIVE_OPTIMIZATION`, `DATA_QUALITY_MONITORING`, `LAKEFLOW_CONNECT`, `APPS`, `VECTOR_SEARCH`… |
| `product_features` | `is_serverless`, `is_photon`, `jobs_tier`, `sql_tier`, `dlt_tier`, `performance_target`, `serving_type`… |
| `record_type` | `ORIGINAL`, `RETRACTION`, `RESTATEMENT` |

**Corrections** : Databricks ne réécrit jamais une ligne. Il ajoute une `RETRACTION` (mêmes champs, `usage_quantity` opposée) puis une `RESTATEMENT` (valeurs corrigées). Si l'original n'aurait jamais dû exister, il n'y a qu'une retraction. Conséquence : **sommer** `usage_quantity` par clés de regroupement donne le bon total ; un `COUNT(*)` ou un filtre `record_type = 'ORIGINAL'` donne un faux total. La latence de 12 h ne vaut que pour les `ORIGINAL`.

**Compute classique** : si driver et workers ont le même type d'instance, leur usage est **fusionné** dans un seul enregistrement ; sinon deux lignes. Pour répartir par rôle de nœud : joindre `usage_metadata.cluster_id` à `compute.clusters` (`driver_node_type`, `worker_node_type`) ou à `compute.node_timeline` (booléen `driver`).

Limites d'attribution à connaître :
- `usage_metadata.job_id` n'est rempli que pour le **job compute** ou le **serverless** ; un job sur un cluster all-purpose partagé n'a qu'un coût **approximatif**.
- Les runs `WORKFLOW_RUN` (`dbutils.notebook.run`) sont attribués au **notebook parent**.
- Un même workload serverless peut produire plusieurs lignes dans une même heure : la somme donne la consommation horaire.

### `usage × list_prices` = dollars
`system.billing.list_prices` (GA, globale) est un **historique** : une ligne par prix d'un SKU, avec `price_start_time`, `price_end_time` (NULL = prix courant), `currency_code`, `usage_unit` et le struct `pricing`, qui contient trois clés :

| Champ | Sens |
|---|---|
| `pricing.default` | Prix catalogue unique, pour les estimations. C'est la clé utilisée par tous les exemples officiels |
| `pricing.promotional` (`.default`) | Prix promotionnel temporaire appliqué à tous les clients |
| `pricing.effective_list` (`.default`) | Prix catalogue ou promotionnel **effectivement** retenu pour le calcul du coût |

```sql
-- Coût catalogue en $ par job, mois dernier
SELECT u.workspace_id, u.usage_metadata.job_id,
       SUM(u.usage_quantity * p.pricing.default) AS cost_usd
FROM system.billing.usage u
JOIN system.billing.list_prices p
  ON  u.sku_name = p.sku_name AND u.cloud = p.cloud
  AND u.usage_start_time >= p.price_start_time
  AND (p.price_end_time IS NULL OR u.usage_start_time < p.price_end_time)
WHERE u.usage_metadata.job_id IS NOT NULL
  AND p.currency_code = 'USD'
  AND u.usage_date >= date_trunc('month', add_months(current_date(), -1))
  AND u.usage_date <  date_trunc('month', current_date())
GROUP BY ALL ORDER BY cost_usd DESC;
```
- Sans la condition sur la **fenêtre de prix**, chaque ligne d'usage est multipliée par tous les prix historiques du SKU : total gonflé (piège classique).
- Règle : multiplier par **`pricing.default`**, comme les requêtes d'exemple des pages `list_prices` et *serverless billing*. Pendant une promotion, `pricing.effective_list.default` donne le prix réellement appliqué ; pour le coût après remises et add-ons, utiliser `system.billing.cost` (Beta).
- Pour le nom du job, joindre la **dernière version** de `system.lakeflow.jobs` (SCD2, voir section Lakeflow).

### Usage policies et tags (serverless)
- En serverless, **pas de cluster à taguer** : l'attribution passe par les **serverless usage policies** (ex-*budget policies*). Une policy porte des tags ; ils arrivent dans `custom_tags` de chaque ligne d'usage, et l'id de la policy dans `usage_metadata.usage_policy_id` (`budget_policy_id` est **déprécié**).
- Pour le classique : tags de cluster, de pool, de job ; pour les warehouses : tags du warehouse.

```sql
-- DBU serverless des 30 derniers jours par équipe
SELECT custom_tags['team'] AS team, billing_origin_product, SUM(usage_quantity) AS dbu
FROM system.billing.usage
WHERE product_features.is_serverless AND usage_unit = 'DBU'
  AND usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL ORDER BY dbu DESC;
```
- Certains produits serverless sont facturés sans compute utilisateur (donc sans `job_id` ni `notebook_id`) : `PREDICTIVE_OPTIMIZATION`, `DATA_QUALITY_MONITORING` / `LAKEHOUSE_MONITORING`, `FINE_GRAINED_ACCESS_CONTROL`, `LAKEFLOW_CONNECT`, `VECTOR_SEARCH`.

### `system.billing.cost` (Beta)
- À activer par un account admin dans **Previews** de la console de compte (*Cost System Table*). Données à partir du **1er janvier 2026**, en **USD**, tous les workspaces du compte.
- Une ligne par enregistrement de coût : `list_cost`, `applicable_discounts`, `effective_cost` (après remises), `charge_type` (`USAGE` ou `ADD_ON` : enhanced security, Mission Critical…), `record_type`, `related_usage_record_id` (jointure vers `billing.usage.record_id`).
- Ne correspond **pas** à la facture : crédits, support, amortissement d'engagement, taxes exclus ; Azure et revendeurs : coût catalogue seulement.
- Pour analyser par job, tag ou identité : joindre `cost` à `usage` via `related_usage_record_id`.

L'angle « réduire les coûts » (choix de compute, photon, serverless performance mode) est traité dans [05 — Coûts](../05-cost-performance/07-couts.md) ; ici on se limite à **mesurer et attribuer**.

## Compute : clusters classiques et SQL warehouses
### `system.compute.clusters`, `node_types`, `node_timeline`

| Table | Contenu | Rétention |
|---|---|---|
| `clusters` | Configuration des computes **all-purpose et jobs** (et pipelines classiques) dans le temps : SCD (`change_time`, `delete_time` NULL si actif) | Indéfinie |
| `node_types` | Types de nœuds disponibles : `core_count`, `memory_mb`, `gpu_count` | Indéfinie |
| `node_timeline` | Utilisation **par nœud et par minute** : `cpu_user_percent`, `cpu_system_percent`, `cpu_wait_percent`, `mem_used_percent`, `mem_swap_percent`, `network_sent_bytes`, `network_received_bytes`, `disk_free_bytes_per_mount_point`, `driver` | 395 j |
| `instance_events`, `instance_pools` | Transitions d'état des instances, configuration des pools | — |

- Attention : ces tables **ne contiennent ni le serverless ni les SQL warehouses**. CPU d'un job serverless : introuvable ici ; utiliser `query.history` et le query profile.
- Les nœuds qui ont tourné **moins de 10 minutes** peuvent ne pas apparaître dans `node_timeline`.
- Les clusters supprimés avant le 23 octobre 2023 n'apparaissent pas dans `clusters`.

```sql
-- Clusters classiques les plus chargés (CPU moyen et pic) sur 24 h
SELECT cluster_id, driver,
       avg(cpu_user_percent + cpu_system_percent) AS avg_cpu,
       max(cpu_user_percent + cpu_system_percent) AS peak_cpu,
       max(mem_used_percent) AS peak_mem
FROM system.compute.node_timeline
WHERE start_time >= current_timestamp() - INTERVAL 1 DAY
GROUP BY ALL ORDER BY avg_cpu DESC LIMIT 20;
```
Lecture : CPU moyen bas + mémoire haute → cluster surdimensionné en cœurs ; `cpu_wait_percent` élevé → attente I/O ; swap > 0 → mémoire insuffisante.

### `system.compute.warehouse_events` et `warehouses`
- `warehouse_events` : `event_type` ∈ `STARTING`, `RUNNING`, `SCALED_UP`, `SCALED_DOWN`, `STOPPING`, `STOPPED` ; `cluster_count` = nombre de clusters actifs (classic, pro et serverless) ; `event_time` en UTC. Latence ~1 h.
- `warehouses` : configuration des SQL warehouses (une ligne par changement : taille, min/max clusters, type, auto stop).
- Usages typiques (modèles de la doc) : warehouses actifs et depuis combien de temps, warehouses restés **upscalés** plus longtemps que prévu, warehouses inutilisés depuis 30 jours, temps passé upscalé par mois.

```sql
-- Warehouses montés à >= 2 clusters la semaine dernière sans redescendre ensuite
WITH ev AS (
  SELECT warehouse_id, event_type, cluster_count, event_time,
         ROW_NUMBER() OVER (PARTITION BY warehouse_id ORDER BY event_time DESC) AS rn
  FROM system.compute.warehouse_events
  WHERE event_time >= current_timestamp() - INTERVAL 7 DAYS
)
SELECT warehouse_id, cluster_count, event_time
FROM ev WHERE rn = 1 AND event_type = 'SCALED_UP' AND cluster_count >= 2;
```

## Accès : audit et lineage
### `system.access.audit` (Public Preview)
- Journal d'audit workspace **et** compte. Colonnes : `event_time`, `event_date` (**filtrer dessus**), `user_identity` (`email`, `subject_name`), `service_name`, `action_name`, `request_params` (map), `response` (`statusCode`, `errorMessage`, `result`), `source_ip_address`, `workspace_id` (**`0` = événement de compte**), `audit_level` (`ACCOUNT_LEVEL` / `WORKSPACE_LEVEL`).
- `response.statusCode` différent de 200 = requête refusée ou en erreur.
- Régional pour les événements de workspace, global pour ceux de compte. Certaines clés de `request_params` contenant du SQL (`view_definition`…) sont masquées hors account admin ou groupe `databricks_pii_access`.
- Depuis un compute en mode dédié : DBR **15.4 LTS+** et workspace activé pour le serverless.

| Question | `service_name` / `action_name` |
|---|---|
| Qui a changé un grant UC ? | `unityCatalog` / `updatePermissions` (`request_params` : `securable_type`, `securable_full_name`, `changes`) |
| Qui a consulté des droits ? | `unityCatalog` / `getPermissions` |
| Qui a lu quelle table, quand ? | `unityCatalog` / `generateTemporaryTableCredential` (aussi `getTable`) |
| Connexions | `accounts` / `login`, `tokenLogin`, `samlLogin`, `oidcBrowserLogin` |
| ACL de workspace | `workspace` / `changeWorkspaceAcl` ; aussi le service `sqlPermissions` |
| Cycle de vie des clusters | `clusters` / `create`, `edit`, `delete`, `resize` |

```sql
-- Refus d'accès en rafale (401/403) sur 24 h, par utilisateur
SELECT user_identity.email, response.statusCode, count(*) AS n
FROM system.access.audit
WHERE event_date >= current_date() - INTERVAL 1 DAY
  AND response.statusCode IN (401, 403)
GROUP BY ALL HAVING n > 20 ORDER BY n DESC;
```
Les politiques de sécurité elles-mêmes (moindre privilège, ABAC) sont dans [06 — Moindre privilège UC](../06-security-compliance/01-moindre-privilege-uc.md).

### Lineage : `table_lineage` et `column_lineage` (GA)
- Une ligne par événement de lecture ou d'écriture sur une table ou un chemin UC : `source_table_full_name`, `target_table_full_name`, `source_path`, `target_path`, `source_type` / `target_type` (`TABLE`, `PATH`, `VIEW`, `MATERIALIZED_VIEW`, `METRIC_VIEW`, `STREAMING_TABLE`).
- `entity_type` : `NOTEBOOK`, `JOB`, `PIPELINE`, `DASHBOARD_V3`, `DBSQL_QUERY`… ; `entity_metadata` (job_info, dlt_pipeline_info, alert_id…) ; `created_by` ; `statement_id` (jointure vers `query.history`) ; `event_date` = colonne de partition.
- Source seule = lecture ; cible seule = écriture ; les deux = lecture-écriture. Rétention **395 jours** glissants (au-delà : Catalog Explorer / API lineage, depuis le 1er sept. 2024).
- Ne couvre que les événements où le lineage peut être inféré (pas de JDBC, pas de Spark Submit).

## Lakeflow : jobs, runs et pipelines
### Tables et nature

| Table | Type | Rétention |
|---|---|---|
| `system.lakeflow.jobs`, `job_tasks` | SCD2 (définitions) | 395 j (la dernière version est gardée même plus ancienne) |
| `system.lakeflow.job_run_timeline`, `job_task_run_timeline` | Immuables, **découpées par heure** | 395 j |
| `system.lakeflow.pipelines` | SCD2 | Indéfinie |
| `system.lakeflow.pipeline_update_timeline` | Immuable (updates : `COMPLETED`, `FAILED`, `CANCELED`…) | 395 j |
| `system.lakeflow.pipeline_events` | Append-only, `details` en **VARIANT** | 395 j |

**SCD2** : une modification = une nouvelle ligne ; une suppression = une nouvelle ligne avec `delete_time`. Enregistrer un job sans changement n'émet pas de ligne.

```sql
-- Version courante des jobs (supprimés exclus)
SELECT * FROM system.lakeflow.jobs
QUALIFY ROW_NUMBER() OVER (PARTITION BY workspace_id, job_id ORDER BY change_time DESC) = 1
  AND delete_time IS NULL;   -- QUALIFY : filtre appliqué après la fenêtre
```

### Run timelines horaires
- Chaque ligne couvre **au plus une heure** : un run de 3 h = ≥ 3 lignes avec le même `run_id`. Depuis le **19 janvier 2026**, les tranches sont alignées sur l'heure d'horloge (16:47–17:00, puis 17:00–18:00) ; avant, elles partaient de l'heure de début.
- `result_state` et `termination_code` ne sont remplis que sur la **dernière tranche** (`NULL` ailleurs). Un run jamais démarré a `period_start_time = period_end_time`.
- `result_state` : `SUCCEEDED`, `FAILED`, `SKIPPED`, `CANCELLED`, `TIMED_OUT`, `ERROR`, `BLOCKED`, `NULL`.
- `termination_code` : `SUCCESS`, `CANCELLED`, `SKIPPED`, `DRIVER_ERROR`, `CLUSTER_ERROR`, `RUN_EXECUTION_ERROR`, `LIBRARY_INSTALLATION_ERROR`, `UNAUTHORIZED_ERROR`, `STORAGE_ACCESS_ERROR`, `MAX_CONCURRENT_RUNS_EXCEEDED`, `CLOUD_FAILURE`, `MAX_JOB_QUEUE_SIZE_EXCEEDED`…
- `run_type` : `JOB_RUN` (visible partout), `SUBMIT_RUN` (runs ponctuels, seulement dans les deux timelines), `WORKFLOW_RUN` (`dbutils.notebook.run`, seulement dans `job_run_timeline`).
- Dans `job_task_run_timeline` : `run_id` = run de **tâche**, `job_run_id` = run **parent**, plus `task_key`, `compute_ids`.
- Colonnes de durée (`setup_`, `queue_`, `run_`, `execution_`, `cleanup_duration_seconds`) de `job_run_timeline` : remplies **seulement** pour les jobs mono-tâche créés avec les anciennes API ; sinon **0**. Calculer à partir de `period_*` ou utiliser `job_task_run_timeline`.
- **Retries** : chaque tentative ajoute une ligne avec `result_state` non nul ; retries = nombre de ces lignes − 1.

```sql
-- Taux d'échec par job sur 90 jours (un run = un run_id, état final uniquement)
SELECT workspace_id, job_id,
       count(DISTINCT run_id) AS runs,
       count(DISTINCT CASE WHEN result_state IN ('FAILED','ERROR','TIMED_OUT') THEN run_id END) AS ko,
       round(100 * count(DISTINCT CASE WHEN result_state IN ('FAILED','ERROR','TIMED_OUT') THEN run_id END)
             / count(DISTINCT run_id), 1) AS fail_pct
FROM system.lakeflow.job_run_timeline
WHERE period_start_time >= current_timestamp() - INTERVAL 90 DAYS
  AND result_state IS NOT NULL        -- dernière tranche de chaque tentative
GROUP BY workspace_id, job_id ORDER BY fail_pct DESC;
```
Nuance : un run qui échoue puis réussit sur retry compte ici comme « ko ». Pour l'état **final** seul, garder par `run_id` la ligne non nulle de plus grand `period_end_time` (`QUALIFY ROW_NUMBER() OVER (PARTITION BY run_id ORDER BY period_end_time DESC) = 1`).
```sql
-- Durée réelle des tâches sur 7 jours (somme des tranches)
SELECT job_id, task_key, run_id,
       SUM(unix_timestamp(period_end_time) - unix_timestamp(period_start_time)) AS duration_s
FROM system.lakeflow.job_task_run_timeline
WHERE period_start_time >= current_timestamp() - INTERVAL 7 DAYS
GROUP BY ALL ORDER BY duration_s DESC LIMIT 20;
```

### `pipeline_events` et `pipeline_update_timeline`
- `system.lakeflow.pipeline_events` = event log de **tous les pipelines** de la région ; latence ~**5 min** ; colonnes `pipeline_id`, `update_id`, `event_type`, `origin`, `level`, `error`, `details` (VARIANT), `event_time`. L'ancien chemin `system.lakeflow_pipeline_events_preview.pipeline_events` renvoie les mêmes données. Détail dans [03 — Event log](03-event-log.md).
- `pipeline_update_timeline` : santé des updates sur le compte (`result_state`), à joindre à `billing.usage` via `usage_metadata.dlt_pipeline_id` pour le coût par pipeline.

## Historique des requêtes
`system.query.history` couvre les requêtes des **SQL warehouses**, du **serverless** (notebooks et jobs) et des **pipelines** (serverless ou classiques), pour tous les workspaces de la région. Latence ~1 h. Par défaut, **account admins seulement**.

| Colonne | Usage |
|---|---|
| `execution_status` | `FINISHED`, `FAILED`, `CANCELED` |
| `total_duration_ms` | Durée totale (hors récupération du résultat) |
| `waiting_for_compute_duration_ms` | Attente de provisionnement du compute |
| `waiting_at_capacity_duration_ms` | **File d'attente** faute de capacité → warehouse sous-dimensionné (max clusters) |
| `spilled_local_bytes` | Spill disque → mémoire insuffisante, requête à revoir |
| `read_bytes`, `pruned_files_bytes`, `read_files_bytes` | Efficacité du pruning |
| `query_source` | `alert_id`, `sql_query_id`, `dashboard_id`, `notebook_id`, `genie_space_id`, `job_info` (`job_id`, `job_run_id`, `job_task_run_id`) |
| `executed_by`, `statement_text` | `statement_text` = `<REDACTED>` sauf account admin ou groupe `databricks_pii_access` |

```sql
-- p95 de durée et file d'attente par warehouse sur 24 h
SELECT compute.warehouse_id,
       percentile(total_duration_ms, 0.95) / 1000 AS p95_s,
       SUM(waiting_at_capacity_duration_ms) / 1000 AS queued_s,
       count_if(execution_status = 'FAILED') AS failed
FROM system.query.history
WHERE start_time >= current_timestamp() - INTERVAL 1 DAY
GROUP BY ALL ORDER BY p95_s DESC;
```
- Depuis un compute dédié : DBR 15.4 LTS+. Avec des clés gérées par le client, `statement_text` et `error_message` sont chiffrés.
- Analyse détaillée d'une requête (query profile, spill, skew) : [05 — Query profile](../05-cost-performance/06-query-profile.md).

## Droits d'accès, vues par principal et streaming
### Activer et donner l'accès
1. Prérequis : au moins un workspace UC dans le compte, metastore en Privilege Model 1.0.
2. Par défaut : **account admins** uniquement. Un metastore admin qui n'est pas account admin ne lit **rien**.
3. Pour accorder : être account admin **et** metastore admin, ou account admin **et** `MANAGE` sur le catalogue `system` ou sur le schéma. Avec `MANAGE` sur un schéma seulement, on peut accorder `USE SCHEMA` et `SELECT` mais pas `USE CATALOG`.

```sql
GRANT USE CATALOG ON CATALOG system TO `finops`;
GRANT USE SCHEMA ON SCHEMA system.billing TO `finops`;
GRANT SELECT ON SCHEMA system.billing TO `finops`;
```

### Vues `*_by_principal`
- Ex. `system.compute_by_principal.warehouses`, `system.alert_by_principal.*`. Chaque utilisateur ne voit **que les lignes de ses objets** : CAN VIEW sur jobs et pipelines, CAN MONITOR sur warehouses, CAN MANAGE sur clusters et alertes, workspace admin pour le billing du workspace.
- Interrogeables par tout utilisateur du compte ayant `USE CATALOG` / `USE SCHEMA` / `SELECT` (recommandé de garder ce défaut). Exigent **DBR 19+** sur un compute compatible ABAC.

### Lecture en streaming et copie
- Streaming possible depuis **DBR 16.4+** ; `readChangeFeed` depuis 17.3+ ; `Trigger.AvailableNow` réel depuis 18.0 (avant : se comporte comme `Trigger.Once`).
- Mettre **`skipChangeCommits = true`** : les suppressions de rétention ne doivent pas casser le stream. `VACUUM` à **7 jours** : un stream en retard de plus de 7 jours peut casser.
- Des colonnes et champs de struct peuvent **apparaître** à tout moment (jamais modifiés ni supprimés) : activer l'évolution de schéma si on copie dans une table à soi.

```python
(spark.readStream.option("skipChangeCommits", "true")
   .table("system.lakeflow.job_run_timeline")
   .writeStream.option("checkpointLocation", "/Volumes/ops/mon/chk/jrt")
   .option("mergeSchema", "true")
   .trigger(availableNow=True)
   .toTable("ops.mon.job_run_timeline_copy"))
```

## Tableaux de comparaison / de décision

| Question | Table |
|---|---|
| Qui paie ? Combien en $ ? | `billing.usage` ⨝ `billing.list_prices` (ou `billing.cost`, Beta) |
| Coût serverless par équipe | `billing.usage.custom_tags` (usage policy) + `usage_policy_id` |
| Qui a fait quoi (grant, lecture, login) ? | `access.audit` (Public Preview) |
| D'où vient une table, qui la consomme ? | `access.table_lineage` / `column_lineage` |
| Quels runs, combien d'échecs, sur 3–12 mois ? | `lakeflow.job_run_timeline` / `job_task_run_timeline` |
| Santé des pipelines du compte | `lakeflow.pipeline_update_timeline`, `pipeline_events` |
| CPU / mémoire d'un cluster classique | `compute.node_timeline` |
| Scaling et uptime des SQL warehouses | `compute.warehouse_events` |
| Requêtes lentes, en file, en spill | `query.history` |
| Historique des alertes SQL | `alert.alerts`, `alert.alert_evaluation_history` ([04](04-alertes-sql.md)) |

| Besoin | Tables système | API Jobs / UI |
|---|---|---|
| Historique | 395 j (indéfini pour certaines) | 60 j |
| Fraîcheur | Minutes à 12 h | Temps réel |
| Périmètre | Tous les workspaces de la région | Un workspace |
| Accès | Account admin par défaut + grants UC | ACL du job (CAN VIEW…) |

## Pièges d'examen
- Attribuer un coût depuis la Spark UI, les logs du driver ou le PDF de facturation : réponse = `system.billing.usage` (+ `list_prices`).
- Joindre `list_prices` sur `sku_name` seul : chaque usage est multiplié par tous les prix historiques.
- `COUNT(*)` sur `job_run_timeline` pour compter des runs : un run long a plusieurs lignes ; utiliser `COUNT(DISTINCT run_id)`.
- Filtrer `record_type = 'ORIGINAL'` ou compter des lignes de billing : il faut **sommer** toutes les lignes.
- Chercher le CPU d'un job serverless ou d'un warehouse dans `node_timeline` : classique seulement.
- Croire qu'un metastore admin lit les tables système par défaut : c'est l'**account admin**.
- Présenter `access.audit` comme GA (Public Preview) ou `billing.cost` comme GA (Beta).
- Lire `run_duration_seconds` de `job_run_timeline` pour un job multi-tâches : vaut 0.
- Compter sur une table système pour une alerte en temps réel : latence jusqu'à 1 h (12 h pour billing).
- Utiliser `budget_policy_id` : déprécié, c'est `usage_policy_id`.

## Questions flash
1. Qui a accès aux tables système par défaut ?
<details><summary>Réponse</summary>

Les **account admins** uniquement. Un metastore admin qui n'est pas account admin n'y a pas accès.
</details>

2. Quelle condition manque souvent dans la jointure `usage` / `list_prices` ?
<details><summary>Réponse</summary>

La fenêtre de validité du prix : `usage_start_time >= price_start_time AND (price_end_time IS NULL OR usage_start_time < price_end_time)`, en plus de `sku_name` et `cloud`.
</details>

3. Que signifie une ligne `RETRACTION` dans `billing.usage` ?
<details><summary>Réponse</summary>

Elle annule une ligne erronée (même contenu, `usage_quantity` opposée) ; elle est suivie d'une `RESTATEMENT` corrigée. On somme tout.
</details>

4. Où trouver le coût d'un notebook serverless d'une équipe sans cluster ?
<details><summary>Réponse</summary>

`billing.usage` : `custom_tags` hérités de la **serverless usage policy** et `usage_metadata.usage_policy_id` (ou `notebook_id`).
</details>

5. Pourquoi un run de 3 h donne-t-il plusieurs lignes dans `job_run_timeline` ?
<details><summary>Réponse</summary>

Les timelines sont découpées en tranches d'au plus une heure ; `result_state` n'est rempli que sur la dernière.
</details>

6. Dans `job_task_run_timeline`, que désignent `run_id` et `job_run_id` ?
<details><summary>Réponse</summary>

`run_id` = run de la **tâche** ; `job_run_id` = run du job parent.
</details>

7. Quelle table pour savoir si un warehouse est resté à 4 clusters ?
<details><summary>Réponse</summary>

`system.compute.warehouse_events` (`SCALED_UP` / `SCALED_DOWN` + `cluster_count`).
</details>

8. Quelle action d'audit permet de savoir qui a lu une table UC ?
<details><summary>Réponse</summary>

`unityCatalog` / `generateTemporaryTableCredential` (avec `getTable`).
</details>

9. Quelle option est indispensable pour lire une table système en streaming ?
<details><summary>Réponse</summary>

`skipChangeCommits = true` (DBR 16.4+) ; et ne pas prendre plus de 7 jours de retard (VACUUM 7 jours).
</details>

10. Quelle colonne de `query.history` révèle un warehouse sous-dimensionné en concurrence ?
<details><summary>Réponse</summary>

`waiting_at_capacity_duration_ms` (temps en file faute de capacité).
</details>

## Sources
- https://docs.databricks.com/aws/en/admin/system-tables/ — index : statuts, rétention, accès, vues by_principal, streaming, évolution de schéma, rétention réglable
- https://docs.databricks.com/aws/en/admin/system-tables/billing — colonnes de `billing.usage`, `record_type`, fusion driver/workers, latence 12 h
- https://docs.databricks.com/aws/en/admin/system-tables/pricing — `list_prices`, struct `pricing`
- https://docs.databricks.com/aws/en/admin/system-tables/cost — `billing.cost` (Beta), add-ons, limites
- https://docs.databricks.com/aws/en/admin/system-tables/serverless-billing — attribution serverless, produits facturés sans compute utilisateur
- https://docs.databricks.com/aws/en/admin/system-tables/compute — `clusters`, `node_types`, `node_timeline` (sans serverless ni warehouses)
- https://docs.databricks.com/aws/en/admin/system-tables/warehouse-events — `warehouse_events`, `cluster_count`
- https://docs.databricks.com/aws/en/admin/system-tables/audit-logs — `access.audit` (Public Preview), colonnes
- https://docs.databricks.com/aws/en/admin/account-settings/audit-logs — actions `updatePermissions`, `generateTemporaryTableCredential`, connexions, `changeWorkspaceAcl`
- https://docs.databricks.com/aws/en/admin/system-tables/lineage — `table_lineage`, `column_lineage`
- https://docs.databricks.com/aws/en/admin/system-tables/jobs — tables `lakeflow.*`, SCD2, tranches horaires, états, durées, retries
- https://docs.databricks.com/aws/en/admin/system-tables/pipeline-events — `pipeline_events`, latence 5 min
- https://docs.databricks.com/aws/en/admin/system-tables/query-history — `query.history`, colonnes, masquage
