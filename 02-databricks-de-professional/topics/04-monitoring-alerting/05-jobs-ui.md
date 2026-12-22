# Surveiller les jobs dans l'UI Lakeflow Jobs — Databricks DE Professional
> Fiche détaillée du sujet « Jobs UI » de la mind map de [04 — Monitoring and Alerting](../04-monitoring-alerting.md). Libellés exacts du guide officiel (oct. 2026) : **Section 4 — Monitoring and Alerting**, « Use Lakeflow Jobs UI and Jobs API to monitor job status and performance metrics » ; en lien avec la **Section 1**, « Create and automate ETL workloads using Lakeflow Jobs via the UI, API, and CLI ».

## L'essentiel en 5 lignes
- L'UI des jobs sert à voir puis agir : tendance (matrix view), goulot (Timeline), cause (détail du run), réparation (Repair run), prévention (notifications).
- Historique de **60 jours**. Onglet Runs : graphe sur **48 h**, **Top 5 error types**. Matrix view : hauteur = durée, couleur = statut.
- Survoler *Duration* décompose le run : **Queued**, **Waiting for resources**, **Library installation**, **Running**. La Timeline montre tâches longues et chevauchements.
- **Repair run** relance les tâches en échec et leurs dépendantes, avec des paramètres modifiables ; seulement pour un job d'au moins deux tâches.
- Une **health rule** prévient sans arrêter (`GREATER_THAN` seul) ; un **timeout** arrête le run, et s'applique à chaque retry.

## Où regarder : liste des jobs, onglet Runs, matrix view
### Où regarder quoi

| Écran | Contenu | Usage |
|---|---|---|
| Liste **Jobs & Pipelines** | Créateur, trigger, **5 derniers runs** ; filtres nom/ID/tags (≤ 5 tags), type, owner, favoris, run-as (≤ 2 valeurs) | Vue d'ensemble, repérer un job rouge |
| Onglet **Runs** (tous jobs et pipelines) | Runs en cours et récents, y compris lancés par Airflow ou ADF ; graphe *Finished runs count* (48 h) ; **Top 5 error types** ; filtres statut, error code, run-as, run ID, dates | Incident transverse : « tout casse depuis 2 h ? » |
| Runs d'un job : **matrix view** | Ligne *Run total duration* : une barre par run, plus haute = plus long. Ligne *Tasks* : une cellule par tâche, colorée selon le statut. Survol : début, durée, cluster, statut | Tendance de durée, tâche instable |
| Runs d'un job : **list view** | Début, run ID, trigger, durée, statut, error code, paramètres ; annulation des runs actifs ou en file | Retrouver un run précis, *Go to the latest successful run* |

- Dans l'onglet Runs, un avertissement s'affiche quand un run dépasse sa durée attendue (health rule `RUN_DURATION_SECONDS`).
- Le graphe des 48 h n'apparaît qu'en filtrant sur **Jobs** ou **Pipelines** ; un non-admin doit choisir Run as = **me**. On peut sélectionner une plage en glissant sur le graphe.
- Les runs `runs/submit` n'ont pas de job : les chercher par **Run ID**, run-as ou date.

### Couleurs de la matrix view

| Couleur | Statut |
|---|---|
| Vert | Succès |
| Rouge | Échec |
| Rose | Skipped |
| Jaune | En attente de retry |
| Gris | Pending, canceled, timed out |

### Statut d'un run
- Le statut du run dépend des **tâches feuilles** (une tâche en échec contournée par des *Run if* dont les feuilles réussissent donne *Succeeded with failures*). Statuts affichés : *Queued*, *Pending*, *Running*, *Succeeded*, *Succeeded with failures*, *Failed*, *Skipped*, *Timed Out*, *Canceling*, *Canceled* ; tâches désactivées : *Disabled*.
- **Historique de 60 jours** dans l'UI (et l'API) : exporter les résultats avant expiration (notebooks en HTML, logs livrés vers un stockage via la config du compute), ou s'appuyer sur `system.lakeflow.job_run_timeline` (395 j, voir [01 — Tables système](01-tables-systeme.md)).
- Historique d'une **tâche** : cliquer la tâche puis choisir un run dans la liste déroulante. Tâche **For each** : tableau des itérations, filtre sur les **échecs**, sortie de chaque itération.
- **Lineage** : avec UC, le panneau du job affiche le nombre de tables amont et aval (lien vers Catalog Explorer).
- Jobs déployés par un **bundle** : en lecture seule dans l'UI par défaut ; *Disconnect from source* permet d'éditer, mais le bundle n'est pas mis à jour.

L'analyse d'un run en échec (lire l'erreur, la stack trace, les logs, la Spark UI) est dans [08 — Diagnostic](../08-debugging-deploying/01-diagnostic.md), et la version API du repair dans [08 — Repair run](../08-debugging-deploying/03-repair-run.md). Ici on **surveille**, on **répare depuis l'UI** et on **prévient**.

## Détail d'un run : Graph, Timeline, durée et métriques
### Page de détail d'un run

| Vue | Usage |
|---|---|
| **Graph** | DAG ; clic sur une tâche : run-as, trigger, timing, statut, code source, compute (liens vers query history et logs), métriques |
| **Timeline** | Tâches longues, **chevauchements**, chemin critique ; en serverless, requêtes et query profiles inline |
| **List** | Statut, nom, type, ressource, durée, dépendances ; tri, filtre, colonnes |

### Décomposition de la durée
Survoler **Duration** (run ou tâche) :

| Phase | Causes | Remèdes |
|---|---|---|
| **Queued** | Limite de runs concurrents du job ou du workspace | Augmenter `max_concurrent_runs`, étaler les plannings |
| **Waiting for resources** | Serverless *standard* : démarrage typique **4 à 6 min** ; classique : lancement des VM, quotas | Mode *performance optimized*, pools avec auto-termination, regrouper des jobs en un multi-tâches qui partage un cluster, flexible node types |
| **Library installation** | Environnement non mis en cache, beaucoup de paquets, PyPI lent, init scripts | Réduire les paquets, *base environment* du workspace |
| **Running** | Volume de données, changement de config ou de code | Query history et query profile (serverless), Spark UI (classique), tables système |

- Pour un job multi-tâches, le *Waiting for resources* du job ne compte que jusqu'au démarrage de la **première** tâche.
- Tâche de pipeline : phases propres (created, waiting for resources, initializing, setting up tables, running).
- Dans l'API, les mêmes informations sont dans `queue_duration`, `setup_duration`, `execution_duration`, `run_duration` de `runs/get` ([02 — API CLI SDK](02-api-cli-sdk.md)).

### Onglet Metrics des tâches streaming (Public Preview)

| Source | Métriques de backlog publiées |
|---|---|
| Kafka | bytes, records |
| Kinesis | bytes, seconds |
| Delta | bytes, files |
| Auto Loader | bytes, files |
| Google Pub/Sub | bytes, records |

- Valeurs agrégées en **maximum par minute**, sur **48 h** au plus ; mise à jour chaque minute (toutes les **5 min** au-delà de 4 streams) ; seuls les **50 premiers streams** d'un run sont collectés ; collecte à la seconde, donc rien si `triggerInterval` < 1 s.
- Certaines sources n'émettent rien sans `spark.sql.streaming.metricsEnabled = true`.
- Ne pas appeler `awaitTermination()` dans un job : le service Jobs doit pouvoir suivre la requête streaming.

### Jobs serverless : métriques de requêtes et insights
- Dans le run et la tâche : **lignes lues et écrites**, nombre de requêtes, **performance insights** (ampoule) dans les vues Graph, Timeline et List.
- Démarche : Timeline → tâche la plus longue → comparer lignes lues et nombre de requêtes avec les runs précédents → ouvrir la requête marquée → panneau d'insights / query profile ; bouton *Optimize* (Genie Code) à relire avant d'accepter.
- Limites : serverless seulement ; **100 premières requêtes** par run de tâche ; métriques de job agrégées sur **50 runs de tâche** au plus.

## Agir depuis l'UI : relancer et réparer un run
### Relancer avec d'autres paramètres
- **Run now with different settings** (flèche à côté de *Run now*, ou bouton dans le tableau des runs actifs) : on remplace les valeurs des paramètres existants, et on peut désélectionner des tâches **pour ce run seulement**. Pour sauter une tâche à chaque run, il faut la désactiver dans les réglages du job.

### Réparer un run en échec (*Repair run*)
1. **Jobs & Pipelines** → le job → onglet **Runs** → ouvrir le run (colonne *Start time* ou cellule de la matrix view) : page *Job run details*.
2. Cliquer **Repair run**. La boîte *Repair job run* liste les tâches à relancer : les tâches **non réussies** (en échec, annulées, skipped) ; on peut y ajouter des tâches réussies. Une tâche non terminée ne peut pas être choisie.
3. Saisir au besoin des **paramètres** : ils **remplacent** les valeurs existantes. Pour revenir à la valeur d'origine lors d'un repair suivant, vider la clé et la valeur.
4. Valider avec **Repair run**, puis vérifier le résultat dans la matrix view.

Règles à retenir :
- Le repair relance les tâches non réussies **et leurs tâches dépendantes**, avec les réglages **actuels** du job et des tâches : un chemin de notebook ou un cluster modifié s'applique.
- Chaque tâche repart **du début** : une tâche non idempotente peut dupliquer des données (préférer overwrite ou `MERGE`).
- Repair seulement pour un job d'**au moins deux tâches** ; pour un job mono-tâche, *Run now*. Pas de repair d'une **itération** isolée de *For each*.
- Le graphe de tâches doit être celui du run d'origine : ne pas ajouter, supprimer de tâches ni changer les dépendances avant le repair.
- On peut réparer un run **encore en cours**, pour ses tâches déjà terminées.
- Après coup : la matrix view montre réussites et échecs de chaque tâche ; *Duration* va du début du premier run à la fin du dernier repair ; *Task run details* montre l'historique de toutes les exécutions de la tâche. Côté API : `runs/get` avec `include_history` renvoie `repair_history`.

La version API et CLI du repair (`rerun_all_failed_tasks`, `rerun_tasks`, `latest_repair_id`) et les cas avancés sont dans [08 — Repair run](../08-debugging-deploying/03-repair-run.md).

## Prévenir : health rules et notifications
### Configuration
- UI : **Job details → Duration and streaming backlog thresholds** (niveau job) ou **Metric thresholds** dans le panneau de la tâche. *Metric* = *Run duration* → champ **Warning** (durée attendue) et champ **Timeout** (durée maximale) ; ou une métrique de backlog + seuil.
- API / bundle : `health.rules[]` avec `metric`, `op` (**seulement `GREATER_THAN`**), `value`.

```yaml
resources:
  jobs:
    orders_stream:
      name: orders_stream
      health:
        rules:
          - { metric: RUN_DURATION_SECONDS,      op: GREATER_THAN, value: 7200 }
          - { metric: STREAMING_BACKLOG_SECONDS, op: GREATER_THAN, value: 600 }
      email_notifications:
        on_failure: [oncall@corp.com]
        on_duration_warning_threshold_exceeded: [oncall@corp.com]
        on_streaming_backlog_exceeded: [oncall@corp.com]
      webhook_notifications:
        on_failure: [{ id: "<destination-uuid>" }]          # 3 destinations max par événement
      notification_settings:
        no_alert_for_skipped_runs: true
        no_alert_for_canceled_runs: true
```

| Métrique | Sens | Statut |
|---|---|---|
| `RUN_DURATION_SECONDS` | Durée totale attendue d'un run | GA |
| `STREAMING_BACKLOG_BYTES` | Max d'octets en attente sur tous les streams | Public Preview |
| `STREAMING_BACKLOG_RECORDS` | Max de **retard d'offset** | Public Preview |
| `STREAMING_BACKLOG_SECONDS` | Max de **délai consommateur** | Public Preview |
| `STREAMING_BACKLOG_FILES` | Max de fichiers en attente | Public Preview |

- Notification de backlog : quand la **moyenne sur 10 min** dépasse le seuil ; tant que ça dure, renvoi toutes les **30 min**.
- `on_duration_warning_threshold_exceeded` n'envoie rien s'il n'existe pas de règle `RUN_DURATION_SECONDS`.
- Attention : backlog streaming **non supporté pour les tâches de pipeline** : alerter sur `flow_progress.metrics.backlog_*` de l'event log ([03 — Event log](03-event-log.md)).

### Notifications : ce qui part, quand

| Événement | Clé | Remarque |
|---|---|---|
| Start | `on_start` | |
| Success | `on_success` | *Succeeded with failures* compte comme succès : cocher **Success** pour en être averti |
| Failure | `on_failure` | Les notifications de **job** ne partent **pas à chaque retry** de tâche |
| Duration warning | `on_duration_warning_threshold_exceeded` | Exige une règle `RUN_DURATION_SECONDS` |
| Streaming backlog | `on_streaming_backlog_exceeded` | Public Preview |
| Maintenance (job continu) | `on_maintenance_start` / `on_maintenance_complete` | |

- Canaux : **email** (aussi Amazon SES/SNS par email) et **destinations système** (Slack, Microsoft Teams, PagerDuty, webhook), créées par un **admin** ; au plus **3 destinations par type d'événement** sur un job ou une tâche.
- **Notifications de tâche** : pour être prévenu à **chaque** tentative en échec. *Mute notifications until the last retry* (tâche) ou `alert_on_last_attempt` (API) : rien avant la dernière tentative.
- Muting au niveau job (runs skipped / canceled) **n'affecte pas** les notifications de tâche : muter aussi côté tâche.
- Modifier les notifications : **CAN MANAGE** ou **IS OWNER** sur le job.
- Payload webhook : `jobs.on_start`, `jobs.on_success`, `jobs.on_failure`, `jobs.on_duration_warning_threshold_exceeded`, avec des liens vers le run et le job. Le contenu Slack/Teams peut changer : pour un schéma stable, webhook utilisateur.

## Arrêter : timeout ou health rule

| Réglage | Effet sur le run | Prévient ? |
|---|---|---|
| `timeout_seconds` (job ou tâche) | **Arrête** le run, statut **Timed Out** ; `0` = pas de timeout (défaut) | Via `on_failure` |
| Health rule `RUN_DURATION_SECONDS` | Aucun | Oui : *duration warning* |
| Health rules `STREAMING_BACKLOG_*` | Aucun | Oui : *streaming backlog* |
| `max_retries` + timeout | Le timeout s'applique **à chaque retry** | — |

- Règle d'examen : « **être prévenu sans arrêter** » = health rule ; « **garantir une durée maximale** » = timeout. Un job **continu** ne doit pas recevoir de règle de durée (il tourne en permanence) : surveiller son **backlog**.
- Le timeout de tâche protège un DAG d'une tâche bloquée ; celui du job borne le run entier. Combiner les deux : timeout pour couper, health rule plus basse pour prévenir **avant**.
- Queueing : activé par défaut pour les jobs créés dans l'UI depuis le 15 avril 2024 ; un run en file n'est pas *Skipped* quand la concurrence est saturée, mais son temps de file compte dans *Queued*.

## Jobs API : les mêmes indicateurs
L'objectif du guide associe l'UI et la **Jobs API** : ce que montre la page de run se lit aussi dans `runs/get` (détail et commandes dans [02 — API CLI SDK](02-api-cli-sdk.md)).

| UI | Champ de `runs/get` (ms) |
|---|---|
| Statut du run | `status.state`, `status.termination_details.code` / `.type` |
| Queued | `queue_duration` |
| Waiting for resources + Library installation | `setup_duration` (0 en multi-tâches) |
| Running | `execution_duration` (0 en multi-tâches) |
| Duration totale (repairs compris) | `run_duration` |
| Tentative | `attempt_number` (0 = première) |
| Lien vers la page | `run_page_url` |

```bash
# Durées (s) des 10 derniers runs terminés : la matrix view en ligne de commande
databricks jobs list-runs --job-id 123 --completed-only -o json \
  | jq -r '.[:10][] | [.run_id, .status.termination_details.code, (.run_duration/1000), (.queue_duration/1000)] | @tsv'
```

## Tableaux de comparaison / de décision

| Besoin | Solution |
|---|---|
| Voir la tendance de durée d'un job | Matrix view |
| Comprendre pourquoi un run a démarré tard | Survol de *Duration* : Queued / Waiting for resources |
| Trouver la tâche qui allonge le run | Vue **Timeline** |
| Erreur la plus fréquente sur le workspace | Onglet Runs → **Top 5 error types** |
| Être prévenu si > 2 h sans arrêter | Health rule `RUN_DURATION_SECONDS` > 7200 + duration warning |
| Couper un run bloqué | `timeout_seconds` |
| Retard d'un consommateur Kafka | `STREAMING_BACKLOG_RECORDS` + `on_streaming_backlog_exceeded` |
| Retard d'un pipeline streaming | Alerte SQL sur l'event log (`backlog_*`) |
| Être prévenu à chaque retry | Notifications **de tâche** |
| Historique > 60 jours | `system.lakeflow.*` |
| Relancer les seules tâches en échec | **Repair run** (job d'au moins deux tâches) |
| Lancer une fois avec d'autres paramètres | **Run now with different settings** |

| | UI Jobs | Jobs API | Tables système |
|---|---|---|---|
| Historique | 60 j | 60 j | 395 j |
| Fraîcheur | Temps réel | Temps réel | ~1 h |
| Portée | Workspace | Workspace | Compte (région) |
| Usage | Investigation visuelle | Scripts, CI | Tendances, coûts, SLA |

## Pièges d'examen
- Mettre un `timeout_seconds` pour « être prévenu » : il **arrête** le run ; c'est une health rule.
- Utiliser `LESS_THAN` dans une health rule : seul `GREATER_THAN` existe.
- Health rule de backlog streaming sur une tâche de pipeline : non supportée ; passer par l'event log.
- Attendre une notification de job à chaque retry : il faut des notifications de tâche.
- Ne pas cocher *Success* et rater les *Succeeded with failures*.
- Chercher un run d'il y a 3 mois dans l'UI : 60 jours seulement.
- Appeler `awaitTermination()` dans un notebook de job streaming : le service Jobs ne suit plus la requête.
- Une règle `RUN_DURATION_SECONDS` sur un job continu : se déclenche toujours et ne mesure pas le retard.
- Lire « Waiting for resources » élevé comme un problème de code : c'est du démarrage de compute (ou mode serverless standard).
- Penser que le muting des runs skipped au niveau job coupe aussi les notifications de tâche.
- Chercher *Repair run* sur un job mono-tâche ou pour une seule itération de *For each* : non supporté ; relancer avec *Run now*.
- Croire que le repair relance seulement la tâche en échec : ses tâches **dépendantes** repartent aussi, avec les réglages actuels du job.

## Questions flash
1. Combien de temps l'UI garde-t-elle l'historique des runs ?
<details><summary>Réponse</summary>

**60 jours**.
</details>

2. Que représente la hauteur d'une barre dans la matrix view ?
<details><summary>Réponse</summary>

La **durée** totale du run (plus haute = plus long) ; les cellules montrent le statut de chaque tâche.
</details>

3. Quelles phases montre le survol de *Duration* ?
<details><summary>Réponse</summary>

**Queued**, **Waiting for resources**, **Library installation**, **Running**.
</details>

4. Quelles métriques de backlog Kafka publie-t-il dans l'onglet Metrics ?
<details><summary>Réponse</summary>

**Bytes** et **records**.
</details>

5. Seul opérateur accepté dans `health.rules` ?
<details><summary>Réponse</summary>

`GREATER_THAN`.
</details>

6. Fréquence d'évaluation et de renvoi d'une notification de backlog streaming ?
<details><summary>Réponse</summary>

Moyenne sur **10 min** ; renvoi toutes les **30 min** tant que le backlog reste haut.
</details>

7. Différence entre le champ Warning et le champ Timeout de *Run duration* ?
<details><summary>Réponse</summary>

Warning = durée attendue, déclenche une notification sans arrêter ; Timeout = durée maximale, le run passe en **Timed Out**.
</details>

8. Combien de destinations système par type d'événement ?
<details><summary>Réponse</summary>

**3** au maximum, par job ou par tâche.
</details>

9. Un *Succeeded with failures* déclenche-t-il `on_failure` ?
<details><summary>Réponse</summary>

Non : il compte comme un succès ; il faut cocher **Success**.
</details>

10. Où trouver les erreurs les plus fréquentes de tous les jobs ?
<details><summary>Réponse</summary>

Onglet **Runs** de Jobs & Pipelines : tableau **Top 5 error types**.
</details>

11. Que relance un *Repair run* ?
<details><summary>Réponse</summary>

Les tâches non réussies (en échec, annulées, skipped) et leurs tâches dépendantes, chacune depuis le début, avec les réglages actuels du job ; les paramètres saisis remplacent les valeurs existantes.
</details>

12. Comment lancer un job une fois avec d'autres valeurs de paramètres depuis l'UI ?
<details><summary>Réponse</summary>

**Run now with different settings** (flèche à côté de *Run now*) : les valeurs saisies valent pour ce run.
</details>

## Sources
- https://docs.databricks.com/aws/en/jobs/monitor — liste Jobs & Pipelines, onglet Runs (48 h, Top 5 error types, 60 jours), matrix et list views, Graph / Timeline / List, statuts, For each, lineage
- https://docs.databricks.com/aws/en/jobs/diagnose-job-performance — phases de durée et remèdes, métriques streaming (Public Preview), insights serverless
- https://docs.databricks.com/aws/en/jobs/notifications — événements, destinations (3 max), job vs tâche, retries, Succeeded with failures, muting, backlog 10/30 min, pipeline tasks, `awaitTermination`
- https://docs.databricks.com/aws/en/jobs/repair-job-failures — Repair run depuis l'UI : sélection des tâches, paramètres, dépendantes, limites, historique
- https://docs.databricks.com/aws/en/jobs/run-now — Run now with different settings
- https://docs.databricks.com/aws/en/jobs/configure-job — *Duration and streaming backlog thresholds*, Warning vs Timeout, queueing
- https://docs.databricks.com/aws/en/jobs/configure-task — seuils de tâche, timeout appliqué à chaque retry
- https://docs.databricks.com/api/workspace/jobs/create — `health.rules` (`GREATER_THAN`), métriques, notifications, `timeout_seconds`, `alert_on_last_attempt`
