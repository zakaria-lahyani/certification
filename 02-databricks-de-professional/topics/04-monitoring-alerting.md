# 4. Monitoring and Alerting — 10 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-04)

~6 questions. Réflexe : **une donnée gouvernée et requêtable en SQL** (table système, event log publié dans UC) bat toujours un export, un log téléchargé, la Spark UI ou un PDF.

## Le principe
- **En une phrase :** surveiller, c'est requêter en SQL des données gouvernées (tables système, event log) ; être prévenu, c'est une alerte ou une notification native, jamais du polling.
- **L'image à retenir :** l'avion. Les tables système et l'event log sont la **boîte noire** : tout y est enregistré, mais on la lit après coup, avec du retard. L'UI et l'API sont le **tableau de bord** du cockpit : l'instant présent, sur 60 jours. Alertes, health rules et notifications sont la **sirène** : elles sonnent sans arrêter l'avion. Seul le **timeout** coupe le moteur.
- **La question à se poser à l'examen :** « Ai-je besoin de l'historique (tables système), de l'instant présent (API, UI) ou d'être prévenu (alerte, health rule, notification) ? » Puis : la réponse proposée lit-elle une donnée **gouvernée et requêtable** ? Si c'est un export, un log téléchargé, la Spark UI ou un PDF, elle est fausse.

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Coût en $ par job, warehouse ou équipe | `billing.usage` ⨝ `list_prices` **dans la fenêtre de prix** (DBU × prix) |
| Coût du serverless par équipe | Usage policy → `custom_tags` (pas de cluster à taguer) |
| Échecs ou durées des runs sur plus de 60 jours | `system.lakeflow.job_run_timeline` (UI et API : 60 jours) |
| État d'un run maintenant, dans une CI | API `runs/get`, CLI ou SDK (temps réel) |
| Message d'erreur d'une tâche | `runs/get-output` sur l'id du **run de tâche** |
| Lignes rejetées par une expectation | Event log : `flow_progress` → `data_quality` |
| Event log lisible par des non-propriétaires | Publier l'event log dans UC, vue, `GRANT SELECT` |
| Qui a changé un grant ou lu une table | `system.access.audit` |
| CPU d'un cluster classique, scaling d'un warehouse | `compute.node_timeline` / `compute.warehouse_events` |
| Prévenir quand un KPI, un coût ou un événement d'audit franchit un seuil | Alerte SQL (sur une **metric view** pour un KPI gouverné) |
| Fraîcheur de centaines de tables | **Anomaly detection** au niveau du schéma |
| La suite du DAG dépend des données | Tâche d'alerte SQL + **If/else** |
| Prévenir si le run est trop long ou le backlog trop haut, sans arrêter | **Health rule** (le timeout, lui, arrête) |
| Relancer seulement les tâches en échec (et leurs dépendantes) | **Repair run** |

## Fiches détaillées par sujet
- [Tables système](04-monitoring-alerting/01-tables-systeme.md) — accès, latence, billing × list_prices et usage policies, compute, audit et lineage, timelines Lakeflow, query history, streaming
- [REST API, CLI et SDK](04-monitoring-alerting/02-api-cli-sdk.md) — runs/list et runs/get, get-output du run de tâche, `status` vs `state`, vocabulaire des états, événements et updates de pipelines
- [Event log des pipelines](04-monitoring-alerting/03-event-log.md) — TVF `event_log()`, publication dans UC, `pipeline_events`, `flow_progress.data_quality`, `update_progress`, `user_action`, event hooks
- [Alertes SQL](04-monitoring-alerting/04-alertes-sql.md) — requête, condition, planning, états, run-as, 7 signaux, metric views, anomaly detection et data profiling, tâche d'alerte + If/else
- [Jobs UI](04-monitoring-alerting/05-jobs-ui.md) — matrix view et onglet Runs (60 jours), Timeline, phases de durée, Metrics streaming, Repair run, health rules, notifications, timeout

## Ce qu'il faut maîtriser

### 0. Besoin de monitoring → outil

| Besoin | Outil | Pourquoi pas l'autre |
|---|---|---|
| Coût en $ par job, warehouse, tag, équipe, mois | `system.billing.usage` ⨝ `system.billing.list_prices` (ou `system.billing.cost`, Beta) | Spark UI, logs du driver et PDF de facturation ne sont ni gouvernés ni requêtables |
| Coût du **serverless** par équipe ou projet | `billing.usage` : `custom_tags` + `usage_metadata.usage_policy_id` (usage policies) | Pas de cluster à taguer en serverless |
| Taux d'échec, durées, retries sur 3–12 mois | `system.lakeflow.job_run_timeline` / `job_task_run_timeline` | L'UI des runs ne garde que **60 jours** |
| État d'un run **maintenant**, dans un script ou un pipeline CI | Jobs API 2.2 (`runs/get`), CLI `databricks jobs get-run`, SDK `w.jobs.get_run` | Les tables système ont de la latence (pas de temps réel) |
| Sortie ou erreur d'une tâche | `runs/get-output` (CLI `get-run-output`) | `runs/get` ne renvoie que les métadonnées |
| Qualité des données d'un pipeline (expectations) | Event log : `flow_progress` → `details:flow_progress.data_quality` | La Spark UI n'a pas ces métriques |
| Événements de tous les pipelines du compte | `system.lakeflow.pipeline_events` | `event_log()` ne voit qu'un pipeline à la fois |
| Qui a changé un grant, qui a lu une table | `system.access.audit` (Public Preview) | — |
| D'où vient et où va une table | `system.access.table_lineage` / `column_lineage` | — |
| Requêtes lentes, spill, file d'attente des warehouses | `system.query.history` | — |
| Démarrages et scaling des SQL warehouses | `system.compute.warehouse_events` | `compute.clusters` ne couvre pas les warehouses |
| CPU et mémoire des nœuds (compute **classique**) | `system.compute.node_timeline` | Ne couvre ni le serverless ni les warehouses |
| Être **notifié** quand un seuil SQL est franchi | **Databricks SQL alert** (« Lakehouse alert ») | Un notebook qui interroge l'API en boucle |
| Fraîcheur et volume anormaux sur des centaines de tables | **Anomaly detection** (data quality monitoring, niveau schéma) | Écrire une alerte par table |
| Distribution et drift d'une table ou d'un modèle | **Data profiling** (ex-Lakehouse Monitoring) + alerte sur `_profile_metrics` / `_drift_metrics` | — |
| Job trop long, backlog streaming trop élevé | **Health rules** du job + notifications | `timeout_seconds` arrête le run |
| Brancher la suite d'un job sur une condition de données | **Tâche d'alerte SQL** + If/else | — |

### 1. Tables système (`system.*`)
Détail complet (catalogue, colonnes, requêtes, audit, streaming) : [fiche Tables système](04-monitoring-alerting/01-tables-systeme.md).
- **Accès** : Unity Catalog requis. Par défaut, **seuls les account admins** lisent les tables (un metastore admin seul, non). Un account admin qui est aussi metastore admin, ou qui a `MANAGE` sur `system` ou le schéma, accorde `USE CATALOG` + `USE SCHEMA` + `SELECT`. Les vues `*_by_principal` montrent à chacun les lignes de ses objets (DBR 19+).
- **Périmètre** : tous les workspaces du compte dans la région ; `billing.usage` et `list_prices` sont globales.
- **Pas de temps réel** : billing en général sous **12 h** (lignes `ORIGINAL`), `lakeflow.*`, `query.history`, `compute.*`, `warehouse_events` et `alert_evaluation_history` sous **1 h**, `pipeline_events` sous **5 min**.
- **Statuts** : tout est GA sauf `access.audit` (**Public Preview**) et `billing.cost` (**Beta**). Rétention 395 jours, indéfinie pour billing, `list_prices`, `cost`, `compute.clusters`, `node_types`, `lakeflow.pipelines`.
- `compute.clusters` et `node_timeline` ne couvrent **ni le serverless ni les SQL warehouses**.
- `billing.usage` : `usage_quantity` en DBU, ids dans `usage_metadata`, `identity_metadata.run_as`, `custom_tags`. `record_type` = `ORIGINAL`, `RETRACTION`, `RESTATEMENT` : toujours **sommer**. Serverless : les tags de l'**usage policy** arrivent dans `custom_tags`, son id dans `usage_metadata.usage_policy_id` (`budget_policy_id` est déprécié).

```sql
-- Coût en $ par job, mois dernier (prix catalogue)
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
GROUP BY ALL ORDER BY cost_usd DESC LIMIT 10;
```
- Sans la condition sur la **fenêtre de prix**, chaque ligne d'usage est multipliée par tous les prix historiques du SKU.
- Prix : **`pricing.default`**, comme dans les exemples officiels. Le struct `pricing` contient aussi `promotional` et `effective_list` (prix réellement appliqué pendant une promotion). Coût après remises et add-ons : `system.billing.cost` (Beta).
- **Timelines** (`job_run_timeline`, `job_task_run_timeline`) : un run de plus d'une heure = plusieurs lignes avec le même `run_id`, donc agréger ou `COUNT(DISTINCT run_id)`. `result_state` n'est rempli que sur la dernière tranche. Les colonnes de durée valent 0 en multi-tâches.
- Tables SCD2 (`lakeflow.jobs`, `pipelines`, `compute.clusters`) : prendre la dernière version avec `QUALIFY ROW_NUMBER() ... = 1`, puis `delete_time IS NULL`.
- **Audit** : `unityCatalog` / `updatePermissions` (grant), `generateTemporaryTableCredential` (lecture d'une table) ; `workspace_id = 0` = événement de compte ; filtrer sur `event_date`.
- Lecture en streaming : DBR 16.4+, `skipChangeCommits = true`, et pas plus de 7 jours de retard (VACUUM).

### 2. REST API, CLI et SDK Python
Détail (paramètres, champs, scripts) : [fiche REST API, CLI et SDK](04-monitoring-alerting/02-api-cli-sdk.md).
- Jobs API **2.2** : `runs/list`, `runs/get`, `runs/get-output`. CLI : `databricks jobs list-runs`, `get-run`, `get-run-output` (`-o json` + `jq` en CI). SDK : `w.jobs.list_runs()` (itérateur paginé), `get_run()`, `get_run_output()`.
- `runs/get-output` veut l'id du **run de tâche** (`tasks[].run_id`) et renvoie les 5 premiers Mo. Les runs sont purgés après **60 jours**.
- `runs/list` : `limit` 20 par défaut, 25 au maximum ; `active_only` **ou** `completed_only` ; dates en ms UTC ; pagination par `page_token`.
- Lire **`status`** (`state` + `termination_details.code` / `type`), pas `state` (déprécié). L'API dit `SUCCESS`, `TIMEDOUT`, `CANCELED` ; les tables système `SUCCEEDED`, `TIMED_OUT`, `CANCELLED`.
- Pipelines API 2.0 : `databricks pipelines list-pipeline-events <id> --filter "level='ERROR'"` (filtre sur `level`, `timestamp`, `id`, pas sur `event_type`), `list-updates`, `get`.
- Usage : contrôle **ponctuel** (CI, smoke test après déploiement). Pour l'historique : tables système. Pour être prévenu : notifications ou alertes, pas de polling.

### 3. Event log des pipelines
Détail (16 `event_type`, requêtes, event hooks) : [fiche Event log](04-monitoring-alerting/03-event-log.md).
- Par défaut, table Delta **cachée** `event_log_{pipeline_id}`, lisible par le **run-as** du pipeline, c'est-à-dire l'identité sous laquelle il s'exécute (par défaut son **propriétaire**, sinon l'utilisateur ou le service principal choisi). Livraison *best effort*.
- Trois accès : TVF `event_log('<pipeline-id>')` ou `event_log(TABLE(st))` (réservée au **propriétaire** du pipeline ou de la ST/MV ; une vue dessus n'est pas partageable) ; event log **publié dans UC** (*Advanced settings*), puis vue + `GRANT SELECT` ; `system.lakeflow.pipeline_events` (tous les pipelines, `details` en VARIANT, horodatage `event_time`).
- Ne **jamais supprimer** l'event log publié, ni son catalogue ou son schéma : les updates suivants risquent d'échouer.
- `details` est une chaîne JSON dans `event_log()` : `details:flow_progress.metrics.backlog_bytes::bigint`, `from_json` + `explode` pour un tableau.
- Événements clés : `flow_progress` (`metrics.backlog_*`, `data_quality.dropped_records`, `data_quality.expectations[]`), `update_progress` (`COMPLETED`, `FAILED`…), `user_action`, `flow_definition` (lineage), `planning_information` (MV en refresh complet ou incrémental), `cluster_resources` / `autoscale` (classique seulement).
- Expectation *warn* : ligne écrite, comptée dans `failed_records`. *Drop* : comptée aussi dans `dropped_records`. *Fail* : `update_progress` = `FAILED`.

### 4. Alertes : Databricks SQL alerts (« Lakehouse alerts » dans le guide)
Détail (champs, modèles, run-as, 7 signaux, data quality monitoring) : [fiche Alertes SQL](04-monitoring-alerting/04-alertes-sql.md).
- Le guide d'examen dit « Lakehouse alerts » ; la documentation dit **Databricks SQL alerts** (anciennes : *legacy alerts*). C'est le même produit.
- Une **requête propre à l'alerte** (pas de requête sauvegardée), exécutée selon un **planning** (Quartz cron) sur un **SQL warehouse**, puis une **condition** (première valeur ou agrégat, comparé à un seuil ; plusieurs critères = `CASE WHEN ... THEN 1 ELSE 0 END`), puis des **notifications** (email, Slack, Teams, PagerDuty, webhook).
- États `OK`, `TRIGGERED`, `ERROR` ; résultat vide = `ERROR` par défaut ; *notify on OK* pour le retour à la normale. Run-as : créateur ou **service principal**. Historique : `system.alert.alerts`, `alert_evaluation_history`.
- Les 7 signaux du guide : KPI gouverné (**metric view**, `MEASURE()`), qualité et anomalies, usage et coût, santé des warehouses et requêtes, audit et sécurité, qualité des agents IA (S4.4 : `mlflow.genai.evaluate`, juges LLM, scorers de production, détail dans [Fonctions IA](03-data-manipulation/05-fonctions-ia.md#évaluer-la-qualité-dun-agent-ia-objectif-léger-de-la-section-4)), branchement de job.
- **Tâche d'alerte SQL** : alerte nouvelle version, CAN RUN, warehouse serverless ou pro. Elle **réussit dès que l'évaluation réussit**, condition déclenchée ou non : on branche avec **If/else** sur `{{tasks.<t>.output.alert_state}}`. Le planning de l'alerte n'est pas modifié.
- **Data quality monitoring** : *anomaly detection* activée sur un **schéma** (`MANAGE`), fraîcheur et complétude de chaque table, résultats dans `system.data_quality_monitoring.table_results` ; *data profiling* (ex-Lakehouse Monitoring) produit `_profile_metrics` et `_drift_metrics`, sur lesquels on pose une alerte SQL.

### 5. Lakeflow Jobs : UI et notifications
Détail (écrans, couleurs, repair, health rules, notifications) : [fiche Jobs UI](04-monitoring-alerting/05-jobs-ui.md).
- Liste des jobs : **5 derniers runs**. Onglet **Runs** : graphe des runs terminés sur **48 h**, **Top 5 error types**. Historique de **60 jours**.
- Runs d'un job : **matrix view** (hauteur de barre = durée, couleur de cellule = statut de la tâche). Détail du run : vues **Graph**, **Timeline** (tâches longues, chevauchements), **List**. Survoler *Duration* : **Queued / Waiting for resources / Library installation / Running**.
- Onglet **Metrics** des tâches streaming (Public Preview) : backlog selon la source. Jobs serverless : lignes lues et écrites, **performance insights**.
- **Repair run** : relance les tâches non réussies et leurs dépendantes, paramètres modifiables (job d'au moins deux tâches). **Run now with different settings** : un run avec d'autres valeurs.
- **Health rules** : `RUN_DURATION_SECONDS` (*duration warning*) et `STREAMING_BACKLOG_BYTES` / `_RECORDS` / `_SECONDS` / `_FILES`, toujours `GREATER_THAN`, préviennent sans arrêter. `timeout_seconds` **arrête** le run.
- Notifications : `on_start`, `on_success`, `on_failure`, `on_duration_warning_threshold_exceeded`, `on_streaming_backlog_exceeded`. Au plus 3 destinations système par type d'événement. Celles du **job** ne partent pas à chaque retry (notifications de **tâche** pour ça). *Succeeded with failures* compte comme un succès. Backlog streaming non supporté pour les tâches de pipeline. Pas d'`awaitTermination()` dans un job.

## Mind map
```mermaid
mindmap
  root((Monitoring et alerting))
    Tables système
      Billing
        usage fois list_prices
        usage policies et tags
        cost en Beta
      Compute
        node_timeline classique
        warehouse_events
      Access
        audit en Public Preview
        lineage
      Lakeflow
        runs en tranches horaires
        pipeline_events
      Historique des requêtes
      Account admin par défaut
    API, CLI et SDK
      runs list et get
      get-output par tâche
      status remplace state
      list_pipeline_events
    Event log
      event_log réservé au propriétaire
      Publier dans UC
      flow_progress qualité
      update_progress
      user_action
    Alertes SQL
      Requête seuil planning
      OK TRIGGERED ERROR
      Metric view
      Anomaly detection
      Tâche d'alerte et If/else
    Jobs UI
      Matrix view 60 jours
      Timeline et Metrics
      Repair run
      Health rules
      Timeout arrête le run
```

## Cheat codes
- **« Qui paie ? billing. Qui a fait ? access. Qui a tourné ? lakeflow. Sur quoi ? compute. Quelle requête ? query. »**
  La question de l'énoncé donne le schéma de table système.
- **« Maintenant → API. Historique → tables système. Prévenir → alerte. »**
  Trois besoins, trois outils : le temps réel n'existe que dans l'API et l'UI, l'historique long que dans les tables système.
- **« Prix sans fenêtre, facture qui gonfle. »**
  Joindre `list_prices` sans `price_start_time ≤ usage_start_time < price_end_time` multiplie chaque usage par tous les prix du SKU.
- **« Toujours SUM, jamais COUNT. »**
  Les retractions annulent les originaux, et un run long occupe plusieurs tranches horaires.
- **« L'API est pressée, la table prend son temps. »**
  L'API, en temps réel, écrit des mots courts : `SUCCESS`, `TIMEDOUT`, `CANCELED`. Les tables système, en retard, écrivent des mots longs : `SUCCEEDED`, `TIMED_OUT`, `CANCELLED`.
- **« `event_log()` est un journal intime : pour le partager, on le publie. »**
  Seul le propriétaire lit la TVF ; pour d'autres lecteurs, publier dans UC, créer une vue, `GRANT SELECT`.
- **« Alerte déclenchée ≠ tâche en échec. »**
  La tâche d'alerte réussit dès que l'évaluation réussit ; on branche avec If/else sur `alert_state`.
- **« Timeout tue, health rule prévient. »**
  `timeout_seconds` arrête le run ; `RUN_DURATION_SECONDS` et `STREAMING_BACKLOG_*` envoient une notification.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 10 % | Poids du domaine, environ 6 questions | |
| 12 h | Latence typique de `billing.usage` (lignes `ORIGINAL`) | La facture arrive le lendemain |
| 1 h | Latence de `lakeflow.*`, `query.history`, `warehouse_events`, `compute.*`, `alert_evaluation_history` | |
| 5 min | Latence de `system.lakeflow.pipeline_events` | |
| 395 j | Rétention par défaut des tables système | Un an et un mois (365 + 30) |
| 30 à 3 650 j | Rétention réglable par un account admin | De un mois à dix ans |
| 60 j | Historique des runs dans l'UI et l'API | 60 / 395 : UI courte, tables longues |
| 48 h | Graphe des runs terminés (onglet Runs) ; profondeur de l'onglet Metrics streaming | |
| 5 | Derniers runs dans la liste des jobs ; *Top 5 error types* | |
| 7 j | VACUUM des tables système : retard maximal d'un stream qui les lit | |
| DBR 16.4+ / DBR 19+ | Lecture en streaming des tables système / vues `*_by_principal` | |
| 2.2 / 2.0 | Version de la Jobs API / de la Pipelines API | |
| 20 / 25 | `limit` de `runs/list` : défaut / maximum | |
| 5 Mo | Sortie renvoyée par `runs/get-output` (les 5 premiers) | |
| 1 000 | `max_results` maximal de `list-pipeline-events` | |
| 250 | Runs d'alerte actifs simultanés par workspace ; au-delà, l'évaluation est sautée | |
| 3 | Destinations système par type d'événement d'un job ou d'une tâche | |
| 10 min / 30 min | Moyenne du backlog avant notification / intervalle de renvoi | |
| 50 | Schémas activables d'un coup pour l'anomaly detection | |
| 24 h | Fenêtre du contrôle de complétude de l'anomaly detection | |
| 2 tâches | Minimum pour un *Repair run* | |
| 0 | `timeout_seconds = 0` = pas de timeout ; `workspace_id = 0` = événement de compte | |

## Pièges d'examen
- **Spark UI, logs du driver ou PDF de la console** pour attribuer un coût : ni gouvernés ni requêtables à l'échelle. Réponse : `system.billing.usage` + tables de prix et de compute.
- **`billing.usage` seul pour un montant en $** : il donne des DBU, il faut `list_prices` (ou `billing.cost`, Beta).
- **Joindre `list_prices` sur `sku_name` seul** : chaque usage est multiplié par tous les prix historiques.
- **Taguer un cluster pour attribuer un coût serverless** : il n'y a pas de cluster. Les tags viennent de l'usage policy (`custom_tags`, `usage_policy_id`).
- **`COUNT(*)` sur `job_run_timeline` pour compter des runs** : un run long a plusieurs lignes. Faire `COUNT(DISTINCT run_id)`, ou agréger par `run_id`.
- **Chercher le CPU d'un job serverless dans `node_timeline`** : cette table ne couvre que le compute classique ; pour les warehouses, `warehouse_events` et `query.history`.
- **Supposer qu'un metastore admin lit les tables système par défaut** : c'est l'account admin.
- **Présenter `system.access.audit` ou `system.billing.cost` comme GA** : Public Preview et Beta.
- **Polling de l'API Jobs depuis un notebook pour alerter** : utiliser les notifications du job, une health rule ou une alerte SQL.
- **Analyser 6 mois de runs avec l'API ou l'UI** : 60 jours seulement. Il faut les tables système.
- **Tester `result_state == "SUCCEEDED"` dans l'API**, ou utiliser `state` au lieu de `status` : l'API dit `SUCCESS`, et `state` est déprécié.
- **`runs/get-output` sur l'id d'un run multi-tâches** : il faut l'id du run de tâche.
- **Chercher les métriques d'expectations dans la Spark UI ou dans `system.query.history`** : elles sont dans l'event log (`flow_progress.data_quality`).
- **Partager une vue sur `event_log()`** : impossible, seul le propriétaire la lit. Il faut publier l'event log dans UC.
- **Supprimer le catalogue ou schéma de l'event log publié** : les updates suivants peuvent échouer.
- **Réutiliser une requête sauvegardée pour une nouvelle alerte** : l'alerte possède sa propre requête.
- **Recopier la formule d'un KPI métier dans la requête d'alerte** : alerter sur la **metric view**, qui garde une seule définition pour le dashboard et l'alerte.
- **Croire qu'une alerte déclenchée fait échouer la tâche d'alerte**, puis brancher en *Run if = At least one failed* : la tâche réussit, il faut If/else.
- **Utiliser une legacy alert dans une tâche d'alerte**, ou un warehouse *classic* : non supporté (serverless ou pro).
- **Mettre un timeout pour être simplement prévenu** : le timeout arrête le run. C'est la health rule `RUN_DURATION_SECONDS`.
- **Notification de backlog streaming sur une tâche de pipeline** : non supportée ; alerter sur l'event log.
- **Notifications de job pour suivre chaque retry** : elles ne partent pas à chaque retry, il faut les notifications de tâche.
- **Écrire une alerte par table pour la fraîcheur** de centaines de tables : l'anomaly detection au niveau du schéma le fait.
- **Chercher *Repair run* sur un job mono-tâche** : le repair exige au moins deux tâches ; relancer avec *Run now*.

## Lab guidé
**Durée** : 60 min. **Environnement** : Databricks **Free Edition** (ou un workspace Premium d'essai).
- Free Edition : **pas de console de compte ni d'API de compte**, un seul SQL warehouse 2X-Small, un pipeline actif par type, 5 tâches de job concurrentes.
- Si une table système est vide ou refusée sur votre compte, sauter la partie E. Les destinations Slack, Teams et webhook demandent un admin ; si l'anomaly detection ou le data profiling ne sont pas proposés, ignorer ces fonctions dans le lab.
- Les lignes arrivent dans les tables système avec du retard (jusqu'à 12 h pour billing) : faire la partie E **le lendemain** si elle est vide.

### A. Pipeline avec expectations (10 min)
1. Dans un notebook serverless, créer la source avec ~5 % de lignes invalides :
```sql
CREATE SCHEMA IF NOT EXISTS workspace.lab04;
CREATE OR REPLACE TABLE workspace.lab04.orders_raw AS
SELECT id AS order_id,
       CASE WHEN id % 20 = 0 THEN NULL ELSE CAST(rand() * 1000 AS INT) END AS customer_id,
       CASE WHEN id % 33 = 0 THEN -1 ELSE round(rand() * 500, 2) END      AS amount,
       current_timestamp() AS ts
FROM range(100000);
```
2. Créer un pipeline (Jobs & Pipelines → ETL pipeline, catalogue `workspace`, schéma `lab04`) avec ce fichier SQL :
```sql
CREATE OR REFRESH STREAMING TABLE orders_clean (
  CONSTRAINT positive_amount EXPECT (amount > 0),                                -- warn
  CONSTRAINT has_customer    EXPECT (customer_id IS NOT NULL) ON VIOLATION DROP ROW
) AS SELECT * FROM STREAM workspace.lab04.orders_raw;
```
3. Dans *Settings* → *Advanced*, publier l'event log sous `workspace.lab04.orders_event_log` (s'il n'est pas déjà publié). Lancer l'update.
   👉 **Attendu** : l'onglet *Data quality* de la table affiche environ 5 000 lignes supprimées (`has_customer`) et environ 3 000 en avertissement (`positive_amount`).

### B. Requêter l'event log (10 min)
4. Récupérer le pipeline ID (URL ou panneau *Pipeline details*), puis :
```sql
SELECT event_type, count(*) FROM event_log('<pipeline-id>') GROUP BY ALL ORDER BY 2 DESC;
```
   👉 **Attendu** : `flow_progress`, `update_progress`, `create_update`, `flow_definition`, `user_action`… (pas de `cluster_resources` en serverless).
5. Lancer la requête « qualité par expectation sur le dernier update » de la [fiche Event log](04-monitoring-alerting/03-event-log.md). 👉 **Attendu** : `positive_amount` a ~3 000 en `ko`, `has_customer` ~5 000.
6. Interroger la table publiée et créer une vue partageable :
```sql
SELECT timestamp, details:user_action:action, details:user_action:user_name
FROM workspace.lab04.orders_event_log WHERE event_type = 'user_action';
CREATE VIEW workspace.lab04.v_pipeline_quality AS
SELECT * FROM workspace.lab04.orders_event_log WHERE event_type = 'flow_progress';
```

### C. Job : health rule, alerte et branchement (15 min)
7. Créer une **alerte SQL** (New → Alert) nommée `lab04_bad_amounts` :
```sql
SELECT count(*) AS bad FROM workspace.lab04.orders_raw WHERE amount <= 0;
```
   Condition : `bad` > 0. Planning : quotidien. Destination : ton email. Cliquer **Test condition**. 👉 **Attendu** : *TRIGGERED*.
8. Créer le notebook `lab04_task` (`import time; time.sleep(int(dbutils.widgets.get("sleep")))`, widget `sleep`, défaut 0), puis un job `lab04_job` :
   - tâche `check` de type **SQL alert** → `lab04_bad_amounts` (warehouse serverless) ;
   - tâche `branch` de type **If/else** après `check`. Choisir la sortie de l'alerte dans le sélecteur de valeurs dynamiques, condition `{{tasks.check.output.alert_state}} == "TRIGGERED"` ;
   - tâche `quarantine` (notebook, `sleep=0`) sur la branche **true**, tâche `publish` (notebook, `sleep=90`) sur la branche **false**.
9. Dans le job → *Duration and streaming backlog thresholds*, ajouter une **expected duration** de 60 s, puis une notification *Duration warning* et *Failure* vers ton email.
10. **Run now**. 👉 **Attendu** : `check` = **Succeeded** alors que l'alerte est *TRIGGERED*, `quarantine` tourne, `publish` = *Excluded*. Corriger la donnée (`UPDATE workspace.lab04.orders_raw SET amount = 1 WHERE amount <= 0`), relancer : l'autre branche tourne, et un email *duration warning* arrive (90 s > 60 s) sans que le run soit arrêté.
11. Ouvrir la **matrix view**, puis la **Timeline** du run, et survoler *Duration* pour voir Queued / Waiting for resources / Running.

### D. API, CLI et SDK (10 min)
12. Depuis un terminal local avec la CLI authentifiée (`databricks auth login`) :
```bash
databricks jobs list --name lab04_job -o json
databricks jobs list-runs --job-id <job-id> --completed-only -o json
databricks jobs get-run <run-id> -o json        # tasks[].run_id, status, termination_details
databricks jobs get-run-output <task-run-id>    # id du run de TÂCHE
databricks pipelines list-pipeline-events <pipeline-id> --filter "level in ('WARN','ERROR')"
```
13. Dans un notebook (le SDK est préinstallé) :
```python
from databricks.sdk import WorkspaceClient
w = WorkspaceClient()
for r in w.jobs.list_runs(job_id=<job-id>, completed_only=True):
    print(r.run_id, r.status.state, r.status.termination_details.code if r.status.termination_details else None)
print([(e.event_type, e.level) for e in w.pipelines.list_pipeline_events("<pipeline-id>", max_results=10)])
```
   👉 **Attendu** : les codes affichés sont `SUCCESS`… et non `SUCCEEDED`, qui est le vocabulaire des tables système.

### E. Tables système (10 min, si disponibles)
14. Explorer : `SHOW SCHEMAS IN system;` puis `SELECT * FROM system.lakeflow.job_run_timeline WHERE job_id = '<job-id>';`
   👉 **Attendu** : une ou plusieurs lignes par run, `result_state` rempli sur la dernière tranche.
15. Coût du job : lancer la requête « coût en $ par job » de la section 1 en filtrant sur `usage_metadata.job_id = '<job-id>'`, puis la requête « durée réelle des tâches » de la [fiche Tables système](04-monitoring-alerting/01-tables-systeme.md).
16. Coût du pipeline : `SELECT SUM(usage_quantity) FROM system.billing.usage WHERE usage_metadata.dlt_pipeline_id = '<pipeline-id>';`
17. Requêtes de l'alerte : `SELECT statement_text, total_duration_ms, query_source FROM system.query.history WHERE query_source.alert_id IS NOT NULL ORDER BY start_time DESC LIMIT 5;`
18. Historique de l'alerte : `SELECT evaluated_state, job_id, task_key, start_time FROM system.alert.alert_evaluation_history ORDER BY start_time DESC;`
   👉 **Attendu** : `job_id` et `task_key` sont remplis pour l'évaluation lancée par le job, `NULL` pour l'évaluation planifiée.
19. Nettoyage : supprimer le job, le pipeline et l'alerte, puis `DROP SCHEMA workspace.lab04 CASCADE;` (seulement **après** avoir supprimé le pipeline, qui y publie son event log).

## Questions d'entraînement

**Q1.** *(Objective: system tables for cost analysis)* An engineer runs this query to compute last month's job cost and finds totals that are several times higher than the invoice.
```sql
SELECT u.usage_metadata.job_id, SUM(u.usage_quantity * p.pricing.default) AS cost
FROM system.billing.usage u
JOIN system.billing.list_prices p ON u.sku_name = p.sku_name
WHERE u.usage_date >= '2027-02-01' AND u.usage_date < '2027-03-01'
GROUP BY 1;
```
What is the most likely cause?
- A. `usage_quantity` is expressed in dollars, so multiplying by a price double-counts
- B. The join matches every historical price row of each SKU; it must also restrict to the price period covering `usage_start_time`
- C. `system.billing.usage` excludes serverless usage, so prices are applied to the wrong SKUs
- D. `pricing.default` is a monthly price and must be divided by the number of hours in the month
<details><summary>Réponse</summary>

**B.** `list_prices` est un historique : une ligne par changement de prix d'un SKU. Sans la condition `price_start_time <= usage_start_time < price_end_time` (ou `price_end_time IS NULL`), chaque ligne d'usage est dupliquée autant de fois que le SKU a eu de prix.
- A : `usage_quantity` est une quantité (en général des DBU, cf. `usage_unit`), pas un montant.
- C : le serverless est bien dans `billing.usage` (`product_features.is_serverless`).
- D : `pricing.default` est un prix **par unité** (par DBU), pas un forfait mensuel.
</details>

**Q2.** *(Objective: system tables for workload monitoring)* A platform team wants to find SQL warehouses that scaled up to two or more clusters last week and never scaled back down. Which table answers this directly?
- A. `system.compute.clusters`
- B. `system.compute.node_timeline`
- C. `system.compute.warehouse_events`
- D. `system.lakeflow.job_run_timeline`
<details><summary>Réponse</summary>

**C.** `warehouse_events` trace `SCALED_UP`, `SCALED_DOWN`, `STARTING`, `STOPPED`… avec `cluster_count` : on cherche un `SCALED_UP` avec `cluster_count >= 2` sans `SCALED_DOWN` ultérieur.
- A : `compute.clusters` décrit les clusters classiques et **ne contient pas les SQL warehouses**.
- B : `node_timeline` ne couvre que les nœuds du compute classique, pas les warehouses.
- D : cette table décrit les runs de jobs, pas le scaling des warehouses.
</details>

**Q3.** *(Objective: REST API / CLI for monitoring jobs)* A CI pipeline triggers a multi-task job and, when the run fails, must print the error message raised by the failing notebook task. Which sequence works?
- A. `databricks jobs get-run-output <job-run-id>` on the job run ID returned by `run-now`
- B. `databricks jobs get-run <job-run-id>`, find the failed entry in `tasks[]`, then `databricks jobs get-run-output <task-run-id>`
- C. `databricks jobs list-runs --active-only` and read the `error` field of each run
- D. Query `system.lakeflow.job_task_run_timeline` right after the run finishes
<details><summary>Réponse</summary>

**B.** `get-run` renvoie les métadonnées et la liste des tâches, avec leur propre `run_id`. `get-run-output` renvoie la sortie et l'erreur d'**un run de tâche** (5 premiers Mo).
- A : pour un job multi-tâches, il faut l'id du run de **tâche**, pas celui du run de job.
- C : `--active-only` exclut justement les runs terminés, et `list-runs` ne renvoie pas la sortie des tâches.
- D : les tables système ont de la latence et ne contiennent pas le message d'erreur du notebook ; elles servent à l'historique, pas à une CI immédiate.
</details>

**Q4.** *(Objective: SDK for monitoring jobs)* A monitoring script built on the Databricks Python SDK never reports any successful run:
```python
for r in w.jobs.list_runs(job_id=42, completed_only=True):
    if r.state.result_state.value == "SUCCEEDED":
        ok += 1
```
What is the best fix?
- A. Add `active_only=True`, because completed runs are not returned with their state
- B. Use the API's vocabulary and the non-deprecated field: check `r.status.termination_details.code` for `SUCCESS` (the deprecated `state.result_state` also says `SUCCESS`, not `SUCCEEDED`)
- C. Replace the SDK with `GET /api/2.0/jobs/runs/list`, which returns `SUCCEEDED`
- D. Increase `limit` to 1000 so successful runs are included
<details><summary>Réponse</summary>

**B.** L'API Jobs dit `SUCCESS` (et `TIMEDOUT`, `CANCELED`) ; c'est le vocabulaire des **tables système** qui dit `SUCCEEDED`. En plus, `state` est déprécié au profit de `status` (`state` + `termination_details`).
- A : `active_only` et `completed_only` s'excluent, et les runs actifs n'ont pas de résultat final.
- C : changer de version d'API ne change pas ces valeurs, et la version courante est la 2.2.
- D : `limit` est plafonné à 25, et le SDK pagine déjà tout seul ; le problème vient de la valeur comparée.
</details>

**Q5.** *(Objective: pipeline event logs for data quality)* A pipeline table uses `EXPECT (email IS NOT NULL) ON VIOLATION DROP ROW`. The team wants the number of rows removed per flow in the latest updates. Which query is correct?
- A. `SELECT origin.flow_name, SUM(details:flow_progress.data_quality.dropped_records::bigint) FROM event_log('<id>') WHERE event_type = 'flow_progress' GROUP BY 1`
- B. `SELECT origin.flow_name, COUNT(*) FROM event_log('<id>') WHERE level = 'ERROR' GROUP BY 1`
- C. `SELECT origin.flow_name, SUM(details:update_progress.dropped_records::bigint) FROM event_log('<id>') WHERE event_type = 'update_progress' GROUP BY 1`
- D. `SELECT statement_text, produced_rows FROM system.query.history WHERE statement_type = 'DELETE'`
<details><summary>Réponse</summary>

**A.** Les métriques de qualité sont dans les événements `flow_progress`, sous `details:flow_progress.data_quality` : `dropped_records` pour les lignes supprimées, et `expectations` pour le détail passed/failed par expectation.
- B : une ligne supprimée par une expectation n'est pas un événement `ERROR` ; on compterait des erreurs, pas des lignes.
- C : `update_progress` décrit l'état de l'update entier (`RUNNING`, `COMPLETED`…), sans métriques de qualité.
- D : les lignes supprimées par une expectation ne sont pas des instructions `DELETE` ; `query.history` ne contient pas ces métriques.
</details>

**Q6.** *(Objective: pipeline event logs for pipeline health)* A production pipeline runs as a service principal. Data stewards (not owners) must query its event log in Databricks SQL and build dashboards. What should the engineer do?
- A. Create a view over `event_log('<pipeline-id>')` and grant `SELECT` on the view to the stewards
- B. Publish the event log to Unity Catalog in the pipeline's advanced settings, create a view over the published table and grant `SELECT` on the view
- C. Download the driver logs of each update to a volume
- D. Transfer pipeline ownership to the stewards' group
<details><summary>Réponse</summary>

**B.** Publié dans UC, l'event log devient une table gouvernée. La documentation recommande de créer une vue dessus avant de donner des droits, puis de faire `GRANT SELECT`.
- A : `event_log()` n'est utilisable que par le propriétaire, et une vue construite dessus ne peut pas être partagée.
- C : les logs du driver ne sont ni structurés ni gouvernés, et ne contiennent pas les métriques de flow.
- D : transférer l'ownership d'un pipeline de production pour donner un accès en lecture viole le moindre privilège.
</details>

**Q7.** *(Objective: Lakehouse alerts for governed business metrics)* Finance defines "net revenue" in a Unity Catalog metric view used by all dashboards. They want an email and a Slack message when daily net revenue drops below 80 % of its 7-day average, using the same governed definition. What should the engineer build?
- A. A dashboard subscription that emails a PDF snapshot every morning
- B. A Databricks SQL alert whose query reads the metric view, with a condition on the computed ratio and email plus Slack destinations
- C. A data profiling monitor on the fact table with drift metrics
- D. A job-level `on_failure` notification on the job that refreshes the gold tables
<details><summary>Réponse</summary>

**B.** Une alerte SQL peut interroger une metric view par son nom complet. La requête calcule le ratio, l'alerte compare au seuil (ou on renvoie 1/0 avec un `CASE WHEN`), puis notifie les destinations configurées. On garde la définition gouvernée unique.
- A : un abonnement envoie un instantané sans condition : il ne détecte rien.
- C : le data profiling mesure distributions et drift statistique, pas un KPI métier défini dans la metric view.
- D : `on_failure` signale l'échec technique du job, pas une baisse de chiffre d'affaires.
</details>

**Q8.** *(Objective: Lakehouse alerts for Lakeflow Job branching)* A job's first task is a SQL alert task checking whether any orders have a negative amount. When the alert is TRIGGERED, a `quarantine` task must run; otherwise `publish` must run. Which statement is correct?
- A. The alert task fails when the condition is triggered, so `quarantine` should use Run if = At least one failed
- B. The alert task succeeds whenever the evaluation completes, triggered or not; branch with an If/else condition task on the alert's result
- C. The alert task requires a legacy alert and a classic SQL warehouse
- D. Running the alert task replaces the alert's own schedule with the job's schedule
<details><summary>Réponse</summary>

**B.** Selon la documentation, la tâche est *Succeeded* dès que l'évaluation a réussi, que la condition soit déclenchée ou non. Elle n'échoue que sur une erreur (requête invalide, warehouse injoignable). Le branchement se fait donc avec une tâche If/else.
- A : une alerte déclenchée ne fait pas échouer la tâche, donc `quarantine` ne tournerait jamais.
- C : c'est l'inverse : les legacy alerts ne sont pas supportées, et il faut un warehouse serverless ou pro.
- D : le planning propre de l'alerte n'est pas modifié par l'exécution dans le job.
</details>

**Q9.** *(Objective: Jobs UI and Jobs API for status and performance)* A continuous Structured Streaming job reads from Kafka. The on-call team must be notified when the consumer falls behind, but the stream must never be stopped automatically. Which configuration fits?
- A. Set `timeout_seconds` on the task to 600
- B. Add a health rule `STREAMING_BACKLOG_RECORDS` `GREATER_THAN` a threshold, with `on_streaming_backlog_exceeded` notifications
- C. Add a health rule `RUN_DURATION_SECONDS` `GREATER_THAN` 600
- D. Call `query.awaitTermination(600)` in the notebook and send an email from Python if it returns
<details><summary>Réponse</summary>

**B.** Les health rules `STREAMING_BACKLOG_*` (bytes, records, seconds, files selon la source ; Kafka publie bytes et records) déclenchent la notification `on_streaming_backlog_exceeded` quand la moyenne sur 10 min dépasse le seuil, sans arrêter le stream.
- A : le timeout **arrête** le run, ce qui est interdit ici.
- C : un job continu tourne en permanence : un seuil de durée se déclencherait toujours et ne mesure pas le retard.
- D : la documentation déconseille `awaitTermination()` dans les jobs, et ce bricolage remplace mal une fonction native.
</details>

**Q10.** *(Objective: system tables for auditing)* Security asks for every grant change made on Unity Catalog securables during the last 30 days, with who made it and from which IP. Which query is appropriate?
- A. `SELECT * FROM system.access.table_lineage WHERE entity_type = 'GRANT'`
- B. `SELECT event_time, user_identity.email, source_ip_address, request_params FROM system.access.audit WHERE service_name = 'unityCatalog' AND action_name = 'updatePermissions' AND event_date >= current_date() - INTERVAL 30 DAYS`
- C. `SELECT executed_by, statement_text FROM system.query.history WHERE statement_type = 'GRANT'` run by any workspace user
- D. `SELECT * FROM system.lakeflow.jobs WHERE change_time >= current_date() - INTERVAL 30 DAYS`
<details><summary>Réponse</summary>

**B.** L'audit UC trace les changements de grants sous `service_name = 'unityCatalog'`, `action_name = 'updatePermissions'`, avec l'identité, l'IP et les paramètres. Filtrer sur `event_date` accélère la requête. La table est en Public Preview.
- A : le lineage décrit les flux de données entre tables ; `GRANT` n'est pas un `entity_type`.
- C : `query.history` ne voit que les instructions SQL (pas les grants faits par l'UI ou l'API), n'est lisible que par les account admins par défaut, et `statement_text` est masqué pour les autres.
- D : `lakeflow.jobs` contient les définitions des jobs, pas les permissions UC.
</details>

## Auto-test
1. Finance wants last month's spend per SQL warehouse, in dollars, from governed data. Which tables?
<details><summary>Réponse</summary><code>system.billing.usage</code> (filtré sur <code>usage_metadata.warehouse_id</code>), joint à <code>system.billing.list_prices</code> sur le SKU (et le cloud) <b>et</b> sur la période de validité du prix, puis <code>SUM(usage_quantity * pricing.default)</code>. Alternative : <code>system.billing.cost</code> (Beta), qui donne des coûts précalculés.</details>

2. Where do you find how many records failed each expectation in the last pipeline update?
<details><summary>Réponse</summary>Dans l'event log du pipeline (<code>event_log()</code>, la table publiée dans UC ou <code>system.lakeflow.pipeline_events</code>), événements <code>flow_progress</code>, champ <code>details:flow_progress.data_quality.expectations</code> (<code>passed_records</code> / <code>failed_records</code>) ; <code>dropped_records</code> pour les lignes supprimées. On filtre sur l'<code>update_id</code> du dernier <code>create_update</code>.</details>

3. Security wants to be notified when grants are changed on a production catalog. What do you build?
<details><summary>Réponse</summary>Une alerte SQL planifiée sur <code>system.access.audit</code> (<code>service_name = 'unityCatalog'</code>, <code>action_name = 'updatePermissions'</code>, filtrée sur le catalogue dans <code>request_params</code>), avec la condition « nombre de lignes > 0 » sur la dernière fenêtre et une destination (email, Slack, PagerDuty…). Elle doit tourner sous une identité qui a accès à la table système.</details>

4. Which system table gives start/end times and outcome of individual job task runs?
<details><summary>Réponse</summary><code>system.lakeflow.job_task_run_timeline</code> (et <code>job_run_timeline</code> pour le run entier). Les lignes sont découpées par heure : il faut agréger par <code>run_id</code>, et <code>result_state</code> n'est rempli que sur la dernière tranche.</details>

5. A job should keep running but the team must be told when it exceeds 2 hours. Which setting?
<details><summary>Réponse</summary>Une health rule <code>RUN_DURATION_SECONDS</code> <code>GREATER_THAN</code> 7200 (« expected duration » dans l'UI) avec une notification <code>on_duration_warning_threshold_exceeded</code>. Pas de <code>timeout_seconds</code>, qui arrêterait le run.</details>

## Sources
- https://docs.databricks.com/aws/en/admin/system-tables/ — index des tables système : statuts, rétention, accès, latence, streaming
- https://docs.databricks.com/aws/en/admin/system-tables/billing — schéma de `system.billing.usage`, `record_type`, `usage_policy_id`
- https://docs.databricks.com/aws/en/admin/system-tables/pricing — `system.billing.list_prices`, struct `pricing`
- https://docs.databricks.com/aws/en/admin/system-tables/serverless-billing — attribution du serverless (tags, usage policies)
- https://docs.databricks.com/aws/en/admin/system-tables/compute — `clusters`, `node_types`, `node_timeline` (sans serverless ni warehouses)
- https://docs.databricks.com/aws/en/admin/system-tables/warehouses — `system.compute.warehouses`, vues by_principal
- https://docs.databricks.com/aws/en/admin/system-tables/warehouse-events — `system.compute.warehouse_events`
- https://docs.databricks.com/aws/en/admin/system-tables/audit-logs — `system.access.audit` (Public Preview)
- https://docs.databricks.com/aws/en/admin/account-settings/audit-logs — actions d'audit (`updatePermissions`, `generateTemporaryTableCredential`, connexions)
- https://docs.databricks.com/aws/en/admin/system-tables/lineage — `table_lineage`, `column_lineage`
- https://docs.databricks.com/aws/en/admin/system-tables/jobs — tables `system.lakeflow.*`, SCD2, découpage horaire, valeurs d'état
- https://docs.databricks.com/aws/en/admin/system-tables/pipeline-events — `system.lakeflow.pipeline_events`
- https://docs.databricks.com/aws/en/admin/system-tables/query-history — `system.query.history`
- https://docs.databricks.com/aws/en/admin/system-tables/alerts — `system.alert.alerts`, `alert_evaluation_history`
- https://docs.databricks.com/aws/en/ldp/monitor-event-logs — event log, publication dans UC, exemples
- https://docs.databricks.com/aws/en/ldp/monitor-event-log-schema — colonnes et `event_type`, `flow_progress`, `update_progress`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/event_log — TVF `event_log()`, restriction au propriétaire
- https://docs.databricks.com/aws/en/sql/user/alerts/ — Databricks SQL alerts, cas d'usage, états
- https://docs.databricks.com/aws/en/sql/user/alerts/create — condition, notifications, empty result, modèles
- https://docs.databricks.com/aws/en/sql/user/alerts/manage — run-as, ownership, Git
- https://docs.databricks.com/aws/en/sql/user/alerts/query-patterns — agrégats, multi-colonnes, metric views
- https://docs.databricks.com/aws/en/jobs/tasks/alert — tâche d'alerte SQL dans un job
- https://docs.databricks.com/aws/en/jobs/if-else — tâche If/else
- https://docs.databricks.com/aws/en/data-quality-monitoring/ — data quality monitoring
- https://docs.databricks.com/aws/en/data-quality-monitoring/anomaly-detection/ — anomaly detection (fraîcheur, complétude)
- https://docs.databricks.com/aws/en/data-quality-monitoring/data-profiling/ — data profiling (ex-Lakehouse Monitoring)
- https://docs.databricks.com/aws/en/data-quality-monitoring/data-profiling/monitor-output — tables `_profile_metrics` / `_drift_metrics`
- https://docs.databricks.com/aws/en/generative-ai/agent-evaluation/evaluating-production-traffic — alertes SQL sur la qualité des agents
- https://docs.databricks.com/aws/en/jobs/monitor — UI des runs, matrix view, 60 jours
- https://docs.databricks.com/aws/en/jobs/diagnose-job-performance — phases du run, métriques streaming, insights serverless
- https://docs.databricks.com/aws/en/jobs/notifications — notifications, backlog streaming, retries, muting
- https://docs.databricks.com/api/workspace/jobs/create — `health.rules`, `email_notifications`, `notification_settings` (API 2.2)
- https://docs.databricks.com/api/workspace/jobs/listruns — `runs/list`, `status` vs `state` déprécié, valeurs d'état
- https://databricks-sdk-py.readthedocs.io/en/latest/workspace/jobs/jobs.html — SDK : `list_runs`, `get_run`, `get_run_output`
- https://databricks-sdk-py.readthedocs.io/en/latest/workspace/pipelines/pipelines.html — SDK : `list_pipeline_events`, `list_updates`
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/jobs-commands — CLI `databricks jobs`
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/pipelines-commands — CLI `databricks pipelines`
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations — limites de la Free Edition
