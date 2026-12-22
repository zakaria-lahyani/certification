# Les alertes SQL (« Lakehouse alerts ») — Databricks DE Professional
> Fiche détaillée du sujet « Alertes SQL » de la mind map de [04 — Monitoring and Alerting](../04-monitoring-alerting.md). Section(s) du guide officiel : **Section 4 — Monitoring and Alerting** (use Databricks Lakehouse alerts to monitor governed business metrics, data quality and anomaly signals, usage and cost, SQL warehouse/query health, audit and security events, AI agent quality, and Lakeflow Job branching).

## L'essentiel en 5 lignes
- Une alerte SQL = une requête planifiée sur un SQL warehouse, une condition sur le résultat, puis des notifications vers des personnes ou destinations.
- Le guide d'examen dit « Lakehouse alerts » ; la documentation dit **Databricks SQL alerts**. L'ancienne version s'appelle *legacy alerts*.
- États : `OK`, `TRIGGERED`, `ERROR`. Résultat vide → `ERROR` par défaut. Au-delà de **250** runs actifs, l'évaluation planifiée est sautée.
- Une **tâche d'alerte** de job réussit dès que l'évaluation réussit, déclenchée ou non : on branche avec **If/else** sur `alert_state`.
- Fraîcheur ou volume de centaines de tables : **anomaly detection** sur le schéma. Distribution et drift : **data profiling**, puis alerte SQL.

## Créer une alerte : requête, condition, planning
- Nom dans la documentation : **Databricks SQL alerts** (version actuelle, API `/api/2.0/alerts`, dite *alerts v2*, GA). Aucune page officielle n'emploie « Lakehouse alerts », le libellé du guide d'examen : c'est le même produit. Les anciennes alertes s'appellent *legacy alerts* et coexistent pendant la transition.

### Créer une alerte (UI)
1. **Alerts → Create Alert** ; écrire la requête dans l'éditeur de l'alerte (on **ne réutilise pas** une requête sauvegardée), **Run all**.
2. Choisir le **SQL warehouse**.
3. Définir la **condition**, cliquer **Test condition** (aperçu de l'état avec les données actuelles).
4. Ajouter les **destinataires** : utilisateurs ou **notification destinations** (email, Slack, Microsoft Teams, PagerDuty, webhook), créées par un **workspace admin**.
5. Définir le **planning** (menus d'intervalle, ou *Show cron syntax* pour du Quartz) ; **Save**.

### Les éléments d'une alerte

| Élément | Détail |
|---|---|
| Requête (`query_text`) | Appartient à l'alerte ; peut lire tables, vues, **metric views**, tables système |
| Source (`evaluation.source`) | Nom de colonne + `aggregation` optionnelle ; sans agrégat = valeur de la **première ligne** (*First row*) |
| Agrégat | `SUM`, `COUNT`, `COUNT_DISTINCT`, `AVG`, `MEDIAN`, `MIN`, `MAX`, `STDDEV`. La requête est enveloppée dans une CTE : `WITH q AS (<requête>) SELECT SUM(col) FROM q` ; `QUERY_RESULT_ROWS/COLS` montrent alors le résultat agrégé |
| Opérateur | `GREATER_THAN`, `GREATER_THAN_OR_EQUAL`, `LESS_THAN`, `LESS_THAN_OR_EQUAL`, `EQUAL`, `NOT_EQUAL`, `IS_NULL`, `IS_NOT_NULL` (ces deux derniers sans seuil) |
| Seuil | Valeur fixe (défaut) ou **autre colonne** du résultat |
| Planning | `quartz_cron_schedule` + `timezone_id` ; `pause_status` `UNPAUSED` (défaut) / `PAUSED` : en pause, **aucune évaluation** |
| Résultat vide | `empty_result_state` : `OK`, `TRIGGERED` ou `ERROR` ; **non défini → `ERROR`** |
| Notifications | `subscriptions` (utilisateurs, destinations) ; `notify_on_ok` (retour à la normale) ; `retrigger_seconds` |
| Modèle de message | Sujet et corps personnalisés |
| Run as | Créateur par défaut, ou service principal |

**`retrigger_seconds`** : `0` ou absent = une seule notification au premier déclenchement, puis silence tant que l'alerte reste `TRIGGERED` ; `N` = renotifier au plus toutes les N secondes ; `1` = notifier à **chaque** évaluation déclenchée.

**Variables de modèle** (éditeur standard, `{{...}}`) : `ALERT_STATUS`, `ALERT_NAME`, `ALERT_URL`, `ALERT_CONDITION`, `ALERT_THRESHOLD`, `ALERT_COLUMN`, `QUERY_RESULT_VALUE`, `QUERY_RESULT_ROWS`, `QUERY_RESULT_COLS`, `QUERY_RESULT_TABLE` (tableau HTML des **100 premières lignes**, email seulement). Éditeur Markdown : `@ALERT_NAME`, etc.

### Motifs de requête
```sql
-- Plusieurs critères : la logique va dans la requête, l'alerte teste = 1
SELECT CASE WHEN count_if(status = 'draft') > 100
             AND count_if(status = 'archived') > 50 THEN 1 ELSE 0 END AS breach
FROM main.cms.articles;
-- Condition : breach EQUAL 1
```
```sql
-- Seuil dynamique : comparer à une autre colonne du résultat
SELECT today_cnt, 0.8 * avg_7d AS floor_cnt
FROM main.ops.daily_volume_kpi;
-- Condition : today_cnt LESS_THAN colonne floor_cnt
```

### Alerte en code (Declarative Automation Bundles)
```yaml
resources:
  alerts:
    orders_negative_amount:
      display_name: orders_negative_amount
      warehouse_id: ${var.warehouse_id}
      query_text: |
        SELECT count(*) AS bad FROM main.sales.orders WHERE amount <= 0
      evaluation:
        source: { name: bad }
        comparison_operator: GREATER_THAN
        threshold: { value: { double_value: 0 } }
        notification:
          notify_on_ok: true
          retrigger_seconds: 3600
          subscriptions:
            - destination_id: ${var.pagerduty_destination_id}
      schedule:
        quartz_cron_schedule: "0 0/15 * * * ?"   # toutes les 15 min
        timezone_id: Europe/Paris
      run_as:
        service_principal_name: ${var.sp_app_id}
```
Champs obligatoires du bundle : `display_name`, `query_text`, `warehouse_id`, `evaluation`, `schedule` (`quartz_cron_schedule` + `timezone_id`). Le déploiement des bundles lui-même est traité dans [08 — Bundles](../08-debugging-deploying/04-bundles.md).

## États d'une alerte et gouvernance

| État | Sens | Notification |
|---|---|---|
| `OK` | La condition n'est **pas** remplie | Seulement si `notify_on_ok` et qu'on revient de `TRIGGERED` |
| `TRIGGERED` | La condition est remplie | Oui (puis selon `retrigger_seconds`) |
| `ERROR` | L'évaluation a échoué : requête invalide, droits, warehouse injoignable, **résultat vide** par défaut | Oui |
| `UNKNOWN` | État des **legacy alerts** ; non supporté (planifié pour dépréciation dans l'API) | — |

### Run-as, partage, propriété, Git
- Le run-as doit avoir des droits sur l'**alerte**, le **warehouse** et les **données** lues. Une alerte sur `system.access.audit` doit donc tourner sous une identité qui lit cette table (account admin ou grants accordés).
- Changer le run-as : **CAN MANAGE** sur l'alerte ; on peut se mettre soi-même ou un service principal dont on a le rôle **Service Principal User**. API : champ `run_as` (et `update_mask` en mise à jour) ; `effective_run_as` montre l'identité réellement utilisée.
- Enregistrer une alerte en fait le **propriétaire** ; un owner supprimé laisse l'alerte sans owner ; un **workspace admin** peut réassigner (*Assign new owner*) ou via l'API Permissions.
- **Git folder** : une alerte peut être versionnée ; une alerte **clonée** a son planning **en pause** et n'apparaît qu'après une interaction de l'utilisateur.
- Genie Code analysis (Beta) : investigation automatique quand une alerte passe en `TRIGGERED` ou `ERROR`, seulement pour une alerte qui tourne sous un **utilisateur**.

### Historique et audit des alertes
```sql
-- Alertes déclenchées le plus souvent sur 7 jours
SELECT a.display_name, count(*) AS n_triggered
FROM system.alert.alert_evaluation_history h
JOIN (SELECT * FROM system.alert.alerts
      QUALIFY ROW_NUMBER() OVER (PARTITION BY workspace_id, alert_id ORDER BY change_time DESC) = 1) a
  ON h.workspace_id = a.workspace_id AND h.alert_id = a.alert_id
WHERE h.evaluated_state = 'TRIGGERED' AND h.start_time >= current_timestamp() - INTERVAL 7 DAYS
GROUP BY ALL ORDER BY n_triggered DESC;
```
- `alert_evaluation_history` : `evaluated_state`, `evaluated_source_result`, `evaluated_threshold_result`, `error_code`, `error_message`, `notified_subscriptions`, `failed_subscriptions`, `job_id` / `task_key` (**NULL** si évaluation planifiée, remplis si lancée par une tâche de job). Latence ~1 h.
- `alerts` : SCD (une ligne par changement de config) avec `run_as`, `schedule`, `evaluation_*`, `notify_on_ok`, `retrigger_seconds`, `subscriptions`, `compute` (`WAREHOUSE` ou `SERVERLESS_COMPUTE`). Non-admins : vues `system.alert_by_principal` (CAN MANAGE, DBR 19+).
- Les requêtes d'alerte apparaissent dans `system.query.history` avec `query_source.alert_id`.

## Les 7 signaux du programme

| Signal | Source de la requête | Exemple de condition |
|---|---|---|
| Métriques métier gouvernées | **Metric view UC** (`MEASURE()`) | CA d'hier < 80 % de la moyenne 7 j |
| Qualité et anomalies | Event log (`flow_progress.data_quality`), `system.data_quality_monitoring.table_results`, `_profile_metrics` / `_drift_metrics` | `failed_records > 0`, table *stale*, `js_distance > 0.2` |
| Usage et coût | `system.billing.usage` ⨝ `list_prices` (ou `billing.cost`) | Coût serverless du jour > budget |
| Santé warehouses et requêtes | `system.query.history`, `system.compute.warehouse_events` | p95 > 30 s, `waiting_at_capacity` élevé, `execution_status = 'FAILED'` |
| Audit et sécurité | `system.access.audit` | `updatePermissions` sur `prod`, rafale de 401/403 |
| Qualité des agents IA | Tables de traces / évaluations des agents (scorers MLflow) | Part de réponses jugées incorrectes > 20 % |
| Branchement de job | **Tâche d'alerte SQL** dans Lakeflow Jobs | La suite du DAG dépend de l'état |

```sql
-- Coût : DBU serverless des dernières 24 h > budget (latence billing ~12 h : seuil sur J-1 plutôt)
SELECT SUM(usage_quantity) AS dbu_yesterday
FROM system.billing.usage
WHERE product_features.is_serverless AND usage_date = current_date() - INTERVAL 1 DAY;
-- Condition : dbu_yesterday GREATER_THAN 5000
```
```sql
-- Sécurité : changements de grants sur le catalogue prod dans la dernière heure
SELECT count(*) AS n
FROM system.access.audit
WHERE event_date >= current_date() - INTERVAL 1 DAY
  AND event_time >= current_timestamp() - INTERVAL 1 HOUR
  AND service_name = 'unityCatalog' AND action_name = 'updatePermissions'
  AND request_params['securable_full_name'] LIKE 'prod%';   -- clé documentée pour updatePermissions
-- Condition : n GREATER_THAN 0
```
```sql
-- Santé warehouse : p95 sur 1 h
SELECT percentile(total_duration_ms, 0.95) / 1000 AS p95_s
FROM system.query.history
WHERE compute.warehouse_id = '<id>' AND start_time >= current_timestamp() - INTERVAL 1 HOUR;
-- Condition : p95_s GREATER_THAN 30
```
- Une alerte sur une table système hérite de sa **latence** (jusqu'à 1 h, 12 h pour billing) : choisir des fenêtres glissantes plus larges que la latence, sinon faux `OK`.
- Qualité des agents : la page des alertes cite « catch failures in agents » à partir des **métriques de qualité des agents**. Le monitoring de production (scorers MLflow, Beta) attache les évaluations aux **traces** ; l'alerte SQL interroge la table où ces évaluations sont stockées, comme n'importe quelle table.

## Alerter sur une metric view
- Une alerte sur une metric view fonctionne **comme sur n'importe quel dataset** : la requête référence la metric view par son **nom complet** et agrège les mesures avec `MEASURE()`.
- Intérêt : la **même définition gouvernée** du KPI pour le dashboard, Genie et l'alerte ; pas de formule recopiée dans la requête d'alerte.

```sql
WITH daily AS (
  SELECT order_date, MEASURE(net_revenue) AS rev
  FROM finance.kpi.sales_metrics                 -- metric view UC
  WHERE order_date BETWEEN date_sub(current_date(), 8) AND date_sub(current_date(), 1)
  GROUP BY order_date
)
SELECT max(CASE WHEN order_date = date_sub(current_date(), 1) THEN rev END)
     / avg(CASE WHEN order_date <  date_sub(current_date(), 1) THEN rev END) AS ratio
FROM daily;
-- Condition : ratio LESS_THAN 0.8 ; destinations email + Slack
```
La conception des metric views (YAML, dimensions, mesures, jointures) est dans [09 — Metric views](../09-data-modeling/07-metric-views.md).

## Surveiller la qualité sans écrire d'alerte : anomaly detection et data profiling
Les deux briques de **data quality monitoring** (serverless, `billing_origin_product = 'DATA_QUALITY_MONITORING'`, ne modifient jamais les tables surveillées ni n'alourdissent les jobs qui les alimentent).

### Anomaly detection (niveau schéma)
- Activation : onglet **Details** du schéma → *Data Quality Monitoring* → **Enable** ; ou depuis le catalogue, jusqu'à **50 schémas** à la fois (les schémas ajoutés plus tard ne sont pas inclus). Exige **`MANAGE`** sur le schéma (ou le catalogue parent), Unity Catalog et serverless.
- Contrôles par table :
  - **Freshness** : modèle de l'historique de commits ; commit anormalement en retard → **stale**.
  - **Completeness** : lignes des dernières **24 h** sous la borne basse prédite → **incomplete** (ne regarde pas nulls, zéros, NaN).
  - **Percent null** (Beta) et **completeness slicing** (Beta, jusqu'à 3 colonnes de ≤ 50 valeurs distinctes).
- *Intelligent scanning* : chaque table est scannée à son rythme de mise à jour, priorité aux tables populaires et très consommées ; exclusions via `excluded_table_full_names`. **Vues et foreign tables non supportées.**
- Statuts : Healthy, Unhealthy, Training, Error, Excluded, Not enabled. Incidents : *Assign to me* et *Not an issue* valent **7 jours** ; root cause via le lineage UC.
- Résultats : **`system.data_quality_monitoring.table_results`** (account admins par défaut). Alertes : configurables depuis l'UI de résultats ou la boîte de dialogue du schéma, ou alerte SQL sur la table de résultats.
- Désactiver supprime le job et **toutes** les tables associées (irréversible).

### Data profiling (ex-Lakehouse Monitoring, niveau table)

| Profil | Fenêtre |
|---|---|
| **Snapshot** | Toute la table à l'instant du refresh |
| **TimeSeries** | Fenêtres selon `granularities` et `timestamp_col` |
| **InferenceLog** | Comme TimeSeries + métriques de modèle (`label_col`, `prediction_col`, `model_id_col`) |

- Produit `{output_schema}.{table}_profile_metrics` (`num_nulls`, `percent_null`, stats par colonne ; `column_name = ':table'` pour les métriques de table) et `{table}_drift_metrics` (`drift_type` = `CONSECUTIVE` ou `BASELINE` ; `ks_test`, `wasserstein_distance`, `population_stability_index` pour le numérique ; `chi_squared_test`, `js_distance` pour le catégoriel), plus un **dashboard** généré.
- PSI : < 0,1 pas de changement notable ; 0,1 à 0,2 modéré ; ≥ 0,2 significatif.
- Alerte = **alerte SQL** sur ces tables :

```sql
SELECT max(js_distance) AS max_js
FROM main.ml.orders_drift_metrics
WHERE drift_type = 'CONSECUTIVE' AND column_name = 'country'
  AND window.start >= current_timestamp() - INTERVAL 1 DAY;
-- Condition : max_js GREATER_THAN 0.2
```

## Tâche d'alerte SQL et branchement If/else
### Configuration

| Champ | Règle |
|---|---|
| Alert | Alerte SQL **actuelle** (pas de legacy) ; **CAN RUN** au minimum |
| SQL warehouse | Optionnel (sinon celui de l'alerte) ; **serverless ou pro** |
| Subscribers | Optionnel (sinon ceux de l'alerte) ; ≤ 100 abonnements |
| Parameters | Clés = paramètres de l'alerte ; valeurs scalaires, ex. `{{job.parameters.run_date}}` ; clés inconnues ignorées |
| Notifications, duration threshold, retries | Réglages de tâche classiques |

- **Succeeded** : l'alerte a été évaluée, **que la condition soit déclenchée ou non**. **Failed** : erreur d'évaluation (requête, connexion au warehouse).
- La tâche évalue l'alerte **indépendamment** de son planning, qui n'est **pas modifié**.
- L'évaluation lancée par le job apparaît dans `alert_evaluation_history` avec `job_id` et `task_key`.

### Brancher avec If/else
```yaml
resources:
  jobs:
    orders_publish:
      name: orders_publish
      tasks:
        - task_key: check
          alert_task:
            workspace_path: ./alerts/orders_negative_amount.dbalert.json  # ou alert_id
            warehouse_id: ${var.warehouse_id}
        - task_key: branch
          depends_on: [{ task_key: check }]
          condition_task:
            op: EQUAL_TO
            left: "{{tasks.check.output.alert_state}}"
            right: "TRIGGERED"
        - task_key: quarantine
          depends_on: [{ task_key: branch, outcome: "true" }]
          notebook_task: { notebook_path: ../src/quarantine.py }
        - task_key: publish
          depends_on: [{ task_key: branch, outcome: "false" }]
          notebook_task: { notebook_path: ../src/publish.py }
```
- `{{tasks.<t>.output.alert_state}}` vaut `UNKNOWN`, `OK` ou `TRIGGERED` (pas `ERROR` : une erreur fait échouer la tâche, et les tâches dépendantes ne tournent pas, sauf *Run if* adapté).
- Les dépendances **Run if** (`ALL_SUCCESS`, `AT_LEAST_ONE_FAILED`…) réagissent au **statut de la tâche**, pas à l'état de l'alerte : elles servent à gérer une **erreur** d'évaluation, pas un déclenchement.
- La branche non prise est marquée **Excluded**. Tâche d'alerte dans un bundle : *alert (v2) task* (`alert_task`, CLI 0.296.0+). Les tâches If/else et Run if en général : [01 — Jobs](../01-code-python-sql/06-jobs.md).

## Tableaux de comparaison / de décision

| Besoin | Outil | Pas… |
|---|---|---|
| Seuil sur un résultat SQL, notifié | Alerte SQL | Un notebook qui interroge en boucle |
| KPI métier gouverné | Alerte sur **metric view** | Formule recopiée, abonnement PDF |
| Fraîcheur / volume de centaines de tables | **Anomaly detection** sur le schéma | Une alerte par table |
| Distribution, drift d'une table ou d'un modèle | **Data profiling** + alerte SQL | Anomaly detection (fraîcheur/complétude seulement) |
| Échec technique d'un job | Notifications du job (`on_failure`) | Une alerte SQL sur `job_run_timeline` (latence 1 h) |
| Décider de la suite d'un DAG selon les données | Tâche d'alerte + **If/else** | Run if = At least one failed |

| | Alertes SQL actuelles | Legacy alerts |
|---|---|---|
| Requête | Propre à l'alerte | Requête sauvegardée réutilisée |
| États | `OK`, `TRIGGERED`, `ERROR` | `OK`, `TRIGGERED`, `UNKNOWN` |
| Tâche d'alerte de job | Supportée | Non supportée |
| Bundles | Ressource `alerts` | — |

## Pièges d'examen
- Réutiliser une requête sauvegardée pour une nouvelle alerte : l'alerte possède sa propre requête.
- Croire qu'une alerte déclenchée fait échouer la tâche d'alerte, puis brancher en *Run if = At least one failed* : la tâche réussit ; il faut If/else sur `alert_state`.
- Utiliser une legacy alert ou un warehouse classic dans une tâche d'alerte : non supporté (serverless ou pro).
- Oublier le résultat vide : non configuré, il met l'alerte en **ERROR**.
- Attendre une notification à chaque évaluation avec `retrigger_seconds = 0` : une seule, au premier déclenchement.
- Faire tourner une alerte d'audit sous un utilisateur sans accès à `system.access.audit` : état `ERROR`.
- Alerter sur des données de billing des 2 dernières heures : latence ~12 h.
- Écrire une alerte par table pour surveiller la fraîcheur de centaines de tables : anomaly detection.
- Attendre de l'anomaly detection qu'elle détecte un drift de distribution : c'est le data profiling.
- Croire que la tâche d'alerte remplace le planning de l'alerte : il reste inchangé.

## Questions flash
1. Quels sont les trois états d'une alerte SQL actuelle ?
<details><summary>Réponse</summary>

`OK`, `TRIGGERED`, `ERROR` (`UNKNOWN` est celui des legacy alerts).
</details>

2. Que se passe-t-il si la requête ne renvoie aucune ligne et que rien n'est configuré ?
<details><summary>Réponse</summary>

L'alerte passe en **ERROR** (réglage *empty result state*).
</details>

3. Comment alerter sur deux conditions combinées ?
<details><summary>Réponse</summary>

Calculer un `CASE WHEN ... THEN 1 ELSE 0 END` dans la requête et déclencher quand la valeur vaut 1.
</details>

4. Combien de runs d'alerte actifs simultanés par workspace par défaut ?
<details><summary>Réponse</summary>

**250** ; au-delà, les évaluations planifiées sont sautées.
</details>

5. Que faut-il pour faire tourner une alerte sous un service principal ?
<details><summary>Réponse</summary>

**CAN MANAGE** sur l'alerte et le rôle **Service Principal User** sur le SP.
</details>

6. Quand une tâche d'alerte SQL échoue-t-elle ?
<details><summary>Réponse</summary>

Seulement sur une erreur d'évaluation (requête invalide, warehouse injoignable) ; une alerte déclenchée donne *Succeeded*.
</details>

7. Quelle référence utiliser dans l'If/else après une tâche d'alerte `check` ?
<details><summary>Réponse</summary>

`{{tasks.check.output.alert_state}}` comparé à `"TRIGGERED"`.
</details>

8. Comment activer l'anomaly detection et avec quel droit ?
<details><summary>Réponse</summary>

Au niveau du **schéma** (ou jusqu'à 50 schémas depuis le catalogue), avec **`MANAGE`** sur le schéma.
</details>

9. Quelles tables produit le data profiling ?
<details><summary>Réponse</summary>

`{table}_profile_metrics` et `{table}_drift_metrics` (+ un dashboard).
</details>

10. Où voir si une évaluation d'alerte a été lancée par un job ?
<details><summary>Réponse</summary>

`system.alert.alert_evaluation_history` : `job_id` et `task_key` remplis (NULL pour une évaluation planifiée).
</details>

## Points non confirmés
- Nom exact de la table d'évaluations d'agents à interroger : il dépend de la version de MLflow et de la configuration du monitoring (la page MLflow 2 parlait d'une table de traces évaluées ; la page MLflow 3 ne cite aucune table d'alerte).

## Sources
- https://docs.databricks.com/aws/en/sql/user/alerts/ — Databricks SQL alerts : principe, requête propre, états, cas d'usage (metric views, qualité, coût, warehouses, audit, agents, jobs)
- https://docs.databricks.com/aws/en/sql/user/alerts/create — création, condition, Test condition, notifications, variables de modèle, limite de 250 runs
- https://docs.databricks.com/aws/en/sql/user/alerts/manage — run-as, propriété, partage, Git folders
- https://docs.databricks.com/aws/en/sql/user/alerts/query-patterns — agrégats en CTE, multi-colonnes, metric views
- https://docs.databricks.com/api/workspace/alertsv2/createalert — API `/api/2.0/alerts` (GA) : opérateurs, agrégats, `empty_result_state`, `retrigger_seconds`, `notify_on_ok`, `pause_status`
- https://docs.databricks.com/aws/en/admin/system-tables/alerts — `system.alert.alerts`, `alert_evaluation_history`
- https://docs.databricks.com/aws/en/jobs/tasks/alert — tâche d'alerte SQL : prérequis, statut, paramètres, planning inchangé
- https://docs.databricks.com/aws/en/jobs/dynamic-value-references — `{{tasks.<t>.output.alert_state}}`
- https://docs.databricks.com/aws/en/dev-tools/bundles/resources — ressource `alerts`
- https://docs.databricks.com/aws/en/dev-tools/bundles/job-task-types — `alert_task` (alert v2)
- https://docs.databricks.com/aws/en/data-quality-monitoring/ — data quality monitoring, facturation
- https://docs.databricks.com/aws/en/data-quality-monitoring/anomaly-detection/ — anomaly detection : activation, contrôles, table de résultats
- https://docs.databricks.com/aws/en/data-quality-monitoring/data-profiling/monitor-output — tables `_profile_metrics` / `_drift_metrics`
- https://docs.databricks.com/aws/generative-ai/agent-evaluation/monitoring-features — alertes SQL sur les traces évaluées (agents)
- https://docs.databricks.com/aws/en/generative-ai/agent-evaluation/evaluating-production-traffic — monitoring de production MLflow 3 (Beta), évaluations attachées aux traces
- https://docs.databricks.com/aws/en/admin/account-settings/audit-logs — paramètres de `updatePermissions` (`securable_full_name`)
