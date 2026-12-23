# L'event log des pipelines — Databricks DE Professional
> Fiche détaillée du sujet « Event log » de la mind map de [04 — Monitoring and Alerting](../04-monitoring-alerting.md). Section(s) du guide officiel : **Section 4 — Monitoring and Alerting** (use Pipeline event logs to monitor pipeline health and data quality).

## L'essentiel en 5 lignes
- L'event log est le journal de bord du pipeline : qualité des données, santé des updates, lineage et actions des utilisateurs, requêtables en SQL.
- Par défaut : table Delta **cachée** `event_log_{pipeline_id}`, absente de Catalog Explorer, lisible par le **run-as** du pipeline (l'identité sous laquelle il s'exécute : par défaut son **propriétaire**) ; livraison *best effort*.
- Trois accès : TVF `event_log()` (réservée au **propriétaire** du pipeline ou de la ST/MV), event log **publié dans UC** (vue + `GRANT`), `system.lakeflow.pipeline_events` (tous les pipelines).
- Qualité : `flow_progress` → `details:flow_progress.data_quality` (`dropped_records`, `expectations[]` passed / failed) ; backlog : `flow_progress.metrics.backlog_*`.
- Santé : `update_progress` ; qui a fait quoi : `user_action` ; lineage : `flow_definition` ; MV recalculée en complet : `planning_information`.

## Ce que contient l'event log
- Chaque pipeline Lakeflow Spark Declarative Pipelines écrit un event log : progression, erreurs, lineage, **métriques de qualité**, backlog, autoscaling, actions des utilisateurs. La livraison est **best effort** (pas de garantie d'exhaustivité).
- Emplacement par défaut : table Delta cachée `event_log_{pipeline_id}` (tirets de l'id remplacés par des underscores) dans le catalogue et le schéma par défaut du pipeline. Elle n'apparaît pas dans Catalog Explorer, et seul le run-as du pipeline peut la lire.

### Colonnes

| Colonne | Contenu |
|---|---|
| `id` | Identifiant unique de l'événement |
| `sequence` | JSON pour identifier et ordonner les événements |
| `origin` | Contexte : `pipeline_id`, `pipeline_name`, `update_id`, `flow_id`, `flow_name`, `dataset_name`, `cluster_id`, `cloud`, `region`… |
| `timestamp` | Horodatage UTC (`event_time` dans la table système) |
| `message` | Description lisible |
| `level` | `INFO`, `WARN`, `ERROR`, `METRICS` (`METRICS` stocké dans la table, **pas affiché dans l'UI**) |
| `maturity_level` | `STABLE`, `NULL` (= stable, anciens événements), `EVOLVING`, `DEPRECATED` |
| `error` | Détail de l'erreur (dans la table système : `fatal`, `exceptions[]` avec `error_class`, `sql_state`) |
| `details` | Charge utile propre au type d'événement (JSON string, VARIANT dans la table système) |
| `event_type` | Type d'événement |

Ne pas construire d'alerte sur des champs `EVOLVING` ou `DEPRECATED` : leur schéma peut changer.

### Les 16 `event_type`

| `event_type` | Usage |
|---|---|
| `create_update` | Configuration complète au démarrage d'un update (cause, full refresh…) |
| `update_progress` | Cycle de vie de l'update |
| `flow_progress` | Cycle de vie d'un flow + `metrics` + `data_quality` |
| `flow_definition` | Schéma, plan, `input_datasets` → `output_dataset` (**lineage**) |
| `dataset_definition`, `sink_definition` | Définition des datasets et des sinks |
| `planning_information` | Refresh **incrémental ou complet** d'une MV, et pourquoi |
| `user_action` | Création, démarrage, arrêt par un utilisateur |
| `runtime_details` | Runtime utilisé par l'update |
| `cluster_resources`, `autoscale` | Ressources et autoscaling (**compute classique** seulement) |
| `stream_progress`, `operation_progress` | Progression des streams et des opérations |
| `hook_progress` | Statut des event hooks |
| `deprecation` | Fonctionnalités dépréciées utilisées |
| `behavior_change_in_spark_connect` | Résultats du scan de compatibilité |

## Lire l'event log avec la fonction `event_log()`
### Syntaxe et règles
```sql
-- Par id de pipeline
SELECT * FROM event_log('a1b2c3d4-...');
-- Par table (streaming table ou materialized view), nom qualifié conseillé
SELECT * FROM event_log(TABLE(main.sales.orders_clean));
```
- Disponible en **Databricks SQL** et **DBR 13.3 LTS+**. Le nom de table ne doit pas porter de time travel.
- Seul le **propriétaire** de la streaming table ou de la materialized view peut appeler la fonction ; `event_log('<id>')` lit le log **en tant que run-as** du pipeline.
- Une vue créée sur `event_log()` ne peut être interrogée **que par ce propriétaire** : elle **n'est pas partageable**. Pour partager, publier l'event log dans UC.
- `details` est une **chaîne JSON** : on la lit avec l'opérateur `:` (`details:flow_progress.metrics.num_output_rows`) et on caste (`::bigint`) ; pour un tableau, `from_json` puis `explode`.

### Retrouver le dernier update
```sql
CREATE OR REPLACE TEMP VIEW latest_update AS
SELECT origin.update_id AS id
FROM event_log('<pipeline-id>')
WHERE event_type = 'create_update'
ORDER BY timestamp DESC LIMIT 1;
```
Ce filtre sur `origin.update_id` sert de base à presque toutes les requêtes de diagnostic (qualité, lineage, backlog) : sans lui, on agrège tous les updates de l'historique.

### Lineage depuis l'event log
```sql
SELECT details:flow_definition.output_dataset AS output_dataset,
       details:flow_definition.input_datasets  AS input_datasets
FROM event_log('<pipeline-id>'), latest_update
WHERE event_type = 'flow_definition' AND origin.update_id = latest_update.id;
```
Pour le lineage inter-pipelines et inter-jobs, préférer `system.access.table_lineage` ([01 — Tables système](01-tables-systeme.md)).

## Publier et partager l'event log dans Unity Catalog
### Configuration
- Dans le pipeline : **Settings → Advanced settings → publier l'event log** ; en JSON (ou dans un bundle) :

```yaml
resources:
  pipelines:
    orders:
      name: orders
      catalog: main
      schema: sales
      event_log:
        catalog: main          # optionnel
        schema: ops_logs       # optionnel
        name: orders_event_log # obligatoire
```
- L'event log devient une table UC **normale**, visible dans Catalog Explorer, requêtable par quiconque a les droits.
- Cet emplacement sert aussi d'emplacement de **schéma Auto Loader** pour les requêtes du pipeline.
- Le comportement des pipelines en *legacy publishing mode* et Hive metastore est documenté à part (`effective_publishing_mode` = `LEGACY_PUBLISHING_MODE`).

### Partager proprement
```sql
-- La doc recommande une vue avant de toucher aux droits
CREATE VIEW main.ops_logs.v_orders_quality AS
SELECT timestamp, origin.flow_name, details
FROM main.ops_logs.orders_event_log
WHERE event_type = 'flow_progress';

GRANT SELECT ON VIEW main.ops_logs.v_orders_quality TO `data-stewards`;
```
- Pourquoi une vue : selon certains réglages de compute, partager directement la table pourrait exposer des métadonnées de schéma. Les vues UC supportent aussi le **streaming** (alimenter une table d'historique ou un dashboard).
- Attention : ne **jamais supprimer** l'event log publié, ni son catalogue ou son schéma : les updates suivants peuvent **échouer**. Penser à l'ordre de nettoyage (supprimer le pipeline **avant** `DROP SCHEMA ... CASCADE`).

### `system.lakeflow.pipeline_events` : le compte entier
- Même contenu pour **tous les pipelines** de tous les workspaces de la région ; c'est l'accès que Databricks recommande pour la supervision centrale ; latence ~**5 min** ; rétention 395 jours ; append-only ; clé `(account_id, pipeline_event_id)`.
- Colonnes : `pipeline_id`, `update_id`, `event_type`, `origin`, `level`, `maturity_level`, `error`, `details` (**VARIANT**), `event_time`.
- Accès : account admin, ou `USE` + `SELECT` accordés sur le schéma système. Ancien chemin `system.lakeflow_pipeline_events_preview.pipeline_events` encore valide.

```sql
-- Échecs d'expectations sur 24 h, tous pipelines (exemple de la doc, simplifié)
SELECT pipeline_id, update_id,
       coalesce(e.dataset, origin.dataset_name) AS dataset_name,
       e.name AS expectation, SUM(e.failed_records) AS failed_records
FROM system.lakeflow.pipeline_events
  LATERAL VIEW explode(variant_get(details, '$.flow_progress.data_quality.expectations',
     'ARRAY<STRUCT<name:STRING,dataset:STRING,passed_records:BIGINT,failed_records:BIGINT>>')) AS e
WHERE event_type = 'flow_progress'
  AND event_time >= current_timestamp() - INTERVAL 1 DAY
GROUP BY ALL HAVING SUM(e.failed_records) > 0
ORDER BY failed_records DESC;
```

## Mesurer la qualité des données : `flow_progress`
### Structure

| Chemin | Contenu |
|---|---|
| `details:flow_progress.status` | `QUEUED`, `STARTING`, `RUNNING`, `COMPLETED`, `FAILED`, `SKIPPED`, `STOPPED`, `IDLE`, `EXCLUDED` |
| `details:flow_progress.metrics` | `num_output_rows`, `num_upserted_rows`, `num_deleted_rows`, `num_output_bytes`, `backlog_bytes`, `backlog_records`, `backlog_files`, `backlog_seconds`, `executor_time_ms`, `executor_cpu_time_ms`, `source_metrics[]` |
| `details:flow_progress.data_quality.dropped_records` | Lignes supprimées par les expectations `ON VIOLATION DROP ROW` |
| `details:flow_progress.data_quality.expectations[]` | `name`, `dataset`, `passed_records`, `failed_records` |

### Comportement selon l'action de l'expectation

| Expectation | Ligne invalide | Event log |
|---|---|---|
| `EXPECT (...)` (warn, défaut) | Écrite dans la cible | `failed_records` augmente |
| `... ON VIOLATION DROP ROW` | Supprimée | `failed_records` **et** `dropped_records` augmentent |
| `... ON VIOLATION FAIL UPDATE` | L'update s'arrête | `update_progress` = `FAILED`, détail dans `error` |

La définition des expectations (syntaxe, `expect_all_or_drop`, quarantaine) est dans [03 — Expectations](../03-data-manipulation/06-expectations.md) ; ici on **mesure** leur effet.

```sql
-- Qualité par expectation sur le dernier update (TVF : details = JSON string)
SELECT e.dataset, e.name,
       SUM(e.passed_records) AS ok, SUM(e.failed_records) AS ko,
       round(100 * SUM(e.failed_records) / NULLIF(SUM(e.passed_records) + SUM(e.failed_records), 0), 2) AS ko_pct
FROM (
  SELECT explode(from_json(details:flow_progress.data_quality.expectations,
         'array<struct<name:string,dataset:string,passed_records:bigint,failed_records:bigint>>')) AS e
  FROM event_log('<pipeline-id>'), latest_update
  WHERE event_type = 'flow_progress' AND origin.update_id = latest_update.id
) GROUP BY ALL;
```
```sql
-- Lignes supprimées et backlog maximal par flow
SELECT origin.flow_name,
       SUM(details:flow_progress.data_quality.dropped_records::bigint) AS dropped,
       MAX(details:flow_progress.metrics.backlog_bytes::bigint)        AS max_backlog_bytes,
       MAX(details:flow_progress.metrics.backlog_seconds::bigint)      AS max_backlog_s
FROM event_log('<pipeline-id>')
WHERE event_type = 'flow_progress'
GROUP BY ALL;
```
- Toutes les sources ne publient pas toutes les métriques de backlog : Kafka = bytes et records, Kinesis = bytes et seconds, Delta / Auto Loader = bytes et files.
- Les health rules de backlog streaming des jobs **ne s'appliquent pas aux tâches de pipeline** : pour un pipeline, on alerte sur `backlog_*` de l'event log avec une alerte SQL ([04 — Alertes SQL](04-alertes-sql.md)).

## Suivre la santé des updates : `update_progress`
- États : `QUEUED`, `CREATED`, `WAITING_FOR_RESOURCES`, `INITIALIZING`, `RESETTING`, `SETTING_UP_TABLES`, `RUNNING`, `STOPPING`, `COMPLETED`, `FAILED`, `CANCELED`. Les mêmes états apparaissent dans `latest_updates[].state` de l'API (`pipelines get`).

```sql
-- Historique des updates : état final et durée
SELECT origin.update_id,
       max_by(details:update_progress.state::string, timestamp) AS final_state,
       min(timestamp) AS start_ts, max(timestamp) AS end_ts,
       timestampdiff(SECOND, min(timestamp), max(timestamp)) AS duration_s
FROM event_log('<pipeline-id>')
WHERE event_type = 'update_progress'
GROUP BY 1 ORDER BY start_ts DESC;
```
```sql
-- Erreurs du dernier update
SELECT timestamp, origin.flow_name, message, error
FROM event_log('<pipeline-id>'), latest_update
WHERE level = 'ERROR' AND origin.update_id = latest_update.id
ORDER BY timestamp;
```
- Santé des updates **à l'échelle du compte** : `system.lakeflow.pipeline_update_timeline` (`result_state`). Coût d'un pipeline : `system.billing.usage` filtré sur `usage_metadata.dlt_pipeline_id` (et `dlt_update_id`).
- `planning_information` explique pourquoi une MV a été rafraîchie en **complet** au lieu d'incrémental (`technique_information` : techniques envisagées, `is_chosen`, `incrementalization_issues`) :

```sql
SELECT timestamp, message, details:planning_information
FROM event_log(TABLE(main.sales.mv_daily_revenue))
WHERE event_type = 'planning_information'
ORDER BY timestamp DESC LIMIT 5;
```

## Réagir depuis le pipeline : event hooks (approfondissement)
Fonction en **Public Preview**. Elle sert à **réagir** à un événement depuis le pipeline lui-même (Python uniquement ; pour un pipeline SQL, ajouter un fichier Python) :

```python
from pyspark import pipelines as dp

@dp.on_event_hook(max_allowable_consecutive_failures=3)
def notify_on_failure(event):
    if (event["event_type"] == "update_progress"
            and event["details"]["update_progress"]["state"] == "FAILED"):
        post_to_webhook(event)          # fonction utilisateur
```
- Ne voit que les événements `STABLE` ; best effort ; hooks exécutés un par un (un hook lent bloque les autres) ; après N échecs consécutifs le hook est désactivé jusqu'au redémarrage (trace dans `hook_progress`).

## Savoir qui a fait quoi : `user_action`
```sql
SELECT timestamp,
       details:user_action.action    AS action,     -- START, CREATE, STOP...
       details:user_action.user_name AS user_name
FROM event_log('<pipeline-id>')
WHERE event_type = 'user_action'
ORDER BY timestamp DESC;
```
- Répond à « qui a lancé ce full refresh, qui a modifié le pipeline ? » au niveau du pipeline. Exemples d'actions documentés : `START`, `CREATE`.
- Le journal d'audit (`system.access.audit`) trace aussi la création, les modifications de configuration et les déclenchements d'updates, au niveau du compte.
- Rappel : un pipeline s'exécute avec les droits de son **propriétaire / run-as** ; changer le run-as change aussi qui peut lire l'event log caché.

## Tableaux de comparaison / de décision

| Accès | Qui peut lire | Portée | `details` | Cas d'usage |
|---|---|---|---|---|
| `event_log('<id>')` / `event_log(TABLE(...))` | Propriétaire de la ST/MV (run-as) | Un pipeline | JSON string (`:` + `from_json`) | Debug ponctuel par l'équipe propriétaire |
| Event log publié dans UC | Quiconque reçoit `SELECT` (via une vue) | Un pipeline | JSON string | Dashboards, alertes, stewards |
| `system.lakeflow.pipeline_events` | Account admin ou grants système | Tous les pipelines de la région | VARIANT (`variant_get`, `:`) | Supervision centrale, alertes multi-pipelines |
| API `list-pipeline-events` | Droits sur le pipeline | Un pipeline | Objet JSON | CI, script, erreurs récentes (`level='ERROR'`) |

| Question | `event_type` / champ |
|---|---|
| Combien de lignes ont échoué à chaque expectation ? | `flow_progress` → `data_quality.expectations` |
| Combien de lignes supprimées ? | `flow_progress` → `data_quality.dropped_records` |
| Le stream prend-il du retard ? | `flow_progress` → `metrics.backlog_*` |
| L'update a-t-il réussi ? | `update_progress` → `state` |
| Pourquoi un full refresh de la MV ? | `planning_information` |
| Qui a démarré le pipeline ? | `user_action` |
| D'où vient ce dataset ? | `flow_definition` |
| Le cluster a-t-il scalé ? | `autoscale`, `cluster_resources` (classique seulement) |

## Pièges d'examen
- Chercher les métriques d'expectations dans la Spark UI ou dans `system.query.history` : elles sont dans l'event log (`flow_progress`).
- Compter les lignes supprimées avec `level = 'ERROR'` : une ligne supprimée n'est pas un événement d'erreur.
- Lire `data_quality` dans `update_progress` : c'est dans `flow_progress`.
- Créer une vue sur `event_log()` et la partager : seul le propriétaire peut l'interroger ; il faut publier l'event log dans UC.
- Supprimer le schéma qui héberge l'event log publié : les updates suivants peuvent échouer.
- Chercher `cluster_resources` sur un pipeline serverless : ces événements n'existent qu'en classique.
- Oublier de filtrer sur le dernier `update_id` : on agrège tout l'historique.
- Accéder à `details` comme une struct dans `event_log()` : c'est une chaîne JSON (`:`), mais un VARIANT dans la table système.
- Croire que l'event log est exhaustif : livraison **best effort**.
- Configurer une health rule de backlog streaming sur une tâche de pipeline : non supporté.

## Questions flash
1. Où se trouve l'event log d'un pipeline par défaut ?
<details><summary>Réponse</summary>

Dans une table Delta cachée `event_log_{pipeline_id}` du catalogue et du schéma par défaut du pipeline, absente de Catalog Explorer ; lisible par le run-as.
</details>

2. Qui peut appeler `event_log(TABLE(ma_st))` ?
<details><summary>Réponse</summary>

Le **propriétaire** de la streaming table ou de la MV ; une vue construite dessus n'est pas partageable.
</details>

3. Comment donner l'event log à des data stewards non propriétaires ?
<details><summary>Réponse</summary>

Publier l'event log dans UC (Advanced settings, `event_log.name`), créer une vue dessus et `GRANT SELECT` sur la vue.
</details>

4. Quel `event_type` contient les métriques de qualité ?
<details><summary>Réponse</summary>

`flow_progress`, sous `details:flow_progress.data_quality` (`dropped_records`, `expectations`).
</details>

5. Une expectation en mode warn : où apparaissent les lignes invalides ?
<details><summary>Réponse</summary>

Elles sont écrites dans la cible et comptées dans `failed_records` (pas dans `dropped_records`).
</details>

6. Quel type d'événement indique l'échec d'un update ?
<details><summary>Réponse</summary>

`update_progress` avec `state = FAILED` (détail dans `error` et les événements `ERROR`).
</details>

7. Quelle différence d'accès à `details` entre `event_log()` et `system.lakeflow.pipeline_events` ?
<details><summary>Réponse</summary>

JSON string dans `event_log()` (`:` + `from_json`), **VARIANT** dans la table système (`variant_get` ou `:`) ; l'horodatage s'y appelle `event_time`.
</details>

8. Comment savoir qui a démarré un pipeline ?
<details><summary>Réponse</summary>

Événements `user_action` : `details:user_action.action` et `details:user_action.user_name`.
</details>

9. Pourquoi une MV a-t-elle été recalculée entièrement ?
<details><summary>Réponse</summary>

Événement `planning_information` : technique choisie et raisons de non-incrémentalisation.
</details>

10. Quelle latence pour `system.lakeflow.pipeline_events` ?
<details><summary>Réponse</summary>

En général moins de **5 minutes**.
</details>

## Sources
- https://docs.databricks.com/aws/en/ldp/monitor-event-logs — event log caché, run-as, publication dans UC, vue avant grant, ne pas supprimer, best effort
- https://docs.databricks.com/aws/en/ldp/monitor-event-log-schema — colonnes, `level`, `maturity_level`, 16 `event_type`, états `update_progress` et `flow_progress`, métriques, `data_quality`, `planning_information`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/event_log — TVF `event_log()`, DBR 13.3 LTS+, propriétaire seulement, vue non partageable
- https://docs.databricks.com/aws/en/admin/system-tables/pipeline-events — `system.lakeflow.pipeline_events`, VARIANT, latence 5 min, exemples
- https://docs.databricks.com/aws/en/ldp/event-hooks — event hooks (Public Preview)
- https://docs.databricks.com/aws/en/jobs/notifications — backlog streaming non supporté pour les tâches de pipeline
- https://docs.databricks.com/aws/en/dev-tools/bundles/resources — clé `event_log` d'un pipeline dans un bundle
