# Le contrôle de flux — Databricks DE Associate
> Fiche détaillée du sujet « Contrôle » de la mind map de [04 — Lakeflow Jobs](../04-lakeflow-jobs.md). Section(s) du guide officiel : **Section 4 — Working with Lakeflow Jobs** (flux de contrôle : retries, tâches conditionnelles If/Else, boucles For Each).

## L'essentiel en 5 lignes
- **Retries** par tâche : `max_retries` (0 par défaut, `-1` = infini), intervalle `min_retry_interval_millis` en **millisecondes** mesuré depuis le **début** de la tentative échouée ; un *Timed Out* n'est relancé qu'avec `retry_on_timeout: true`.
- **Timeout** (`timeout_seconds`) **tue** la tâche → *Timed Out*, et s'applique à **chaque** tentative ; le **duration warning** (`health.rules`) **notifie sans tuer**.
- **Notifications** : e-mail ou **system destinations** (Slack, Teams, PagerDuty, webhook) créées par un admin, max **3** par type d'événement ; les notifications **job** ne partent pas à chaque retry → notifier **sur la tâche**.
- **If/else** : `left op right` sans compute ; `==` / `!=` comparent des **chaînes**, `>` `>=` `<` `<=` des **nombres** ; la branche non prise est **Excluded**.
- **For each** : boucle une tâche imbriquée sur un tableau (`{{input}}`), `concurrency` défaut **1** ; pas de For each dans un For each. **Task values** : `dbutils.jobs.taskValues.set/get`, JSON, **48 KiB** max.

## Retries
| Réglage (UI) | Champ | Défaut | À retenir |
|---|---|---|---|
| Retries | `max_retries` | `0` | `-1` = relancer indéfiniment |
| Intervalle | `min_retry_interval_millis` | retry immédiat | **ms**, depuis le **début** du run échoué jusqu'au retry |
| Retry on timeout | `retry_on_timeout` | `false` | Un *Timed Out* n'est pas relancé par défaut |
| Mute until last retry | `notification_settings.alert_on_last_attempt` | `false` | Pas de notification avant la dernière tentative |

- UI : tâche → **Retries → +** (Retry Policy) ; nombre de tentatives, intervalle, case *retry on timeout*.
- Une tentative compte comme échouée si la tâche finit en `FAILED` ou `INTERNAL_ERROR`.
- Le **même task run** est réessayé ; `{{task.execution_count}}` vaut 1, 2, 3… (retries et repairs compris) : utile pour simuler une panne à la 1re tentative ou adapter le comportement.
- Le retry relance la tâche **depuis le début** : la tâche doit être **idempotente**.
- **Serverless** : auto-optimisation activée par défaut, qui **ajoute des retries** automatiques ; à désactiver pour les tâches à exécuter au plus une fois ([02](02-compute-des-jobs.md)).
- **Jobs continus** : pas de retry policy de job ; backoff exponentiel du job entier, retries de tâche via *Task retry mode* ([05](05-declencheurs.md)).
- Il n'existe **pas** de retry au niveau du job pour les jobs non continus : on règle chaque tâche (ou on fait un **repair**, [03](03-dag-et-dependances.md)).

```yaml
- task_key: call_partner_api
  notebook_task: { notebook_path: ../src/partner.ipynb }
  max_retries: 3
  min_retry_interval_millis: 300000     # 5 min
  retry_on_timeout: false               # défaut, explicité ici
  timeout_seconds: 1800                 # 30 min par tentative
  notification_settings: { alert_on_last_attempt: true }
  email_notifications: { on_failure: [data-oncall@example.com] }
```
Lecture : jusqu'à **4 tentatives** (1 + 3 retries) de 30 min chacune au plus. Comme l'intervalle se mesure depuis le **début** de la tentative échouée, une tentative qui a échoué après plus de 5 min est relancée presque aussitôt (déduction de la définition, à vérifier en lab).

## Timeout
- `timeout_seconds` sur la tâche : `0` = pas de timeout (défaut). Dépassé → statut **Timed Out** ; les tâches aval en *All succeeded* passent en **Upstream failed**.
- Le timeout s'applique à **chaque tentative** quand retries et timeout sont réglés.
- **Timeout du job** (Job details → *Duration and streaming backlog thresholds*) : s'applique au **run entier** ; dépassé → run *Timed Out*.
- UI : tâche → **Duration threshold** → champ **Timeout** (et **Warning**).
- Corriger un *Timed Out* légitime : **augmenter le timeout** de la tâche avec de la marge ; l'auto-termination du cluster ou `max_concurrent_runs` n'ont rien à voir.

## Duration warning et streaming backlog
```yaml
health:
  rules:
    - metric: RUN_DURATION_SECONDS
      op: GREATER_THAN          # seul opérateur
      value: 3600
email_notifications:
  on_duration_warning_threshold_exceeded: [data-oncall@example.com]
```
- **Warning** = durée attendue : son dépassement émet un **événement** (*duration warning*) qui alimente une notification ; la tâche **continue**. Une notification de durée exige un seuil configuré.
- Métriques **streaming backlog** (Public Preview) : `STREAMING_BACKLOG_BYTES`, `STREAMING_BACKLOG_RECORDS`, `STREAMING_BACKLOG_SECONDS`, `STREAMING_BACKLOG_FILES`. Alerte quand la **moyenne sur 10 min** dépasse le seuil, puis au plus une alerte toutes les **30 min**. Non supportées sur les tâches **pipeline** ; ne pas appeler `awaitTermination()` (le service doit suivre la requête).
- Disponible au niveau **tâche** et au niveau **job**.

## Notifications
### Événements et destinations
| Événement | Champ e-mail | Webhook (system destination) |
|---|---|---|
| Start | `on_start` | `jobs.on_start` |
| Success | `on_success` | `jobs.on_success` |
| Failure | `on_failure` | `jobs.on_failure` |
| Duration warning | `on_duration_warning_threshold_exceeded` | `jobs.on_duration_warning_threshold_exceeded` |
| Streaming backlog | `on_streaming_backlog_exceeded` (Public Preview) | — (payload webhook limité aux 4 événements ci-dessus) |
| Maintenance (jobs continus avec fenêtre) | `on_maintenance_start`, `on_maintenance_complete` | — |

- **Destinations** : adresses e-mail ou **system destinations** — Slack, Microsoft Teams, PagerDuty, webhook HTTP — créées par un **admin** (*Settings → Notifications → Edit system notifications → Create new destination*). Amazon SES/SNS via e-mail.
- Max **3 system destinations par type d'événement**, par job ou par tâche.
- Contenu Slack/Teams non contractuel : pour un schéma fixe, un **webhook** (payload : `event_type`, `workspace_id`, détails du run et du job, tableau `links`).
- Ajouter ou modifier les notifications d'un job : **CAN MANAGE** ou **IS OWNER**.

### Job ou tâche ?
| | Notification **job** | Notification **tâche** |
|---|---|---|
| Où | Job details → *Job notifications* | Tâche → *Notifications* |
| Échec | Quand le **run** finit en échec | À chaque échec de la tâche (y compris entre retries, sauf *mute until last retry*) |
| Pendant les retries | **Rien** | Oui |
| Silences | *Mute for skipped runs*, *Mute for canceled runs* (`notification_settings.no_alert_for_skipped_runs` / `no_alert_for_canceled_runs`) | *Mute notifications until the last retry* (`alert_on_last_attempt`) ; skipped/canceled filtrables aussi |

- Les silences du job **n'affectent pas** les notifications des tâches.
- Un run *Succeeded with failures* compte comme **succès** : il faut cocher *Success* pour être prévenu.

```yaml
email_notifications:
  on_failure: [data-team@example.com]
webhook_notifications:
  on_failure: [{ id: "8f1c2a3b-0000-4000-8000-000000000000" }]   # UUID de la system destination
notification_settings:
  no_alert_for_skipped_runs: true
  no_alert_for_canceled_runs: true
```

## If/else condition
- `condition_task` : `left`, `op`, `right`. **Sans compute** (aucun coût), **sans retries ni notifications**.
- Opérandes : constantes, job parameters, task parameters, task values, autres références dynamiques. Task value acceptée : nombre, chaîne ou booléen (un booléen devient `"true"` / `"false"`).

| UI | API | Type de comparaison | Exemple |
|---|---|---|---|
| `==` | `EQUAL_TO` | **Chaîne** | `12.0 == 12` → **faux** |
| `!=` | `NOT_EQUAL` | **Chaîne** | `"FR" != "fr"` → vrai |
| `>` | `GREATER_THAN` | Nombre | `12.0 > 12` → faux |
| `>=` | `GREATER_THAN_OR_EQUAL` | Nombre | `12.0 >= 12` → vrai |
| `<` | `LESS_THAN` | Nombre | |
| `<=` | `LESS_THAN_OR_EQUAL` | Nombre | |

- Aval : `depends_on: [{task_key: <if>, outcome: "true"}]` ou `"false"` (UI : *Depends on* → `has_rows (true)`). La branche non prise passe en **Excluded** (et ses descendants, par cascade).
- Le résultat de l'évaluation (opérandes résolus, vrai/faux) s'affiche dans le détail du run.
- Si la tâche qui fournit la valeur est **désactivée**, l'If/else **échoue**.
- Test numérique d'égalité : combiner `>=` et `<=`, ou normaliser la valeur en chaîne dans la tâche amont.

```yaml
- task_key: has_rows
  depends_on: [{ task_key: ingest }]
  condition_task:
    op: GREATER_THAN
    left: "{{tasks.ingest.values.row_count}}"
    right: "0"
- task_key: process
  depends_on: [{ task_key: has_rows, outcome: "true" }]
  notebook_task: { notebook_path: ../src/process.ipynb }
- task_key: nothing_to_do
  depends_on: [{ task_key: has_rows, outcome: "false" }]
  notebook_task: { notebook_path: ../src/log_empty.ipynb }
```

## For each
| Élément | Détail |
|---|---|
| `inputs` | Tableau JSON **statique** (5 000 caractères max dans le champ), **task value** (`{{tasks.<t>.values.<k>}}`, valeur ≤ **48 KB**), **job parameter** (≤ **10 000** caractères), ou lignes d'une tâche SQL (`{{tasks.<t>.output.rows}}`) |
| `concurrency` | Défaut **1** ; l'API accepte **1 à 100** |
| `task` | La tâche imbriquée : un type standard (notebook, Python, SQL, Run Job…), **jamais un For each** |
| Paramètre de l'itération | `{{input}}` (élément) ou `{{input.<clé>}}` (tableau d'objets) |

- Éléments possibles : chaînes, nombres, booléens, objets JSON arbitraires. Au-delà de 48 KB : passer le chemin d'un **fichier de config** et le lire dans la tâche.
- Retries, timeout, notifications se règlent sur la **tâche imbriquée** (par itération) ; des notifications start/success/failure existent aussi sur le For each.
- L'aval dépend du **For each**, jamais de la tâche imbriquée. Une itération en échec fait échouer le For each (constaté en lab : l'aval passe en *Upstream failed*).
- Une **tâche pipeline** imbriquée est plafonnée à **1 itération** à la fois, quelle que soit la concurrence.
- Historique : un **tableau des itérations** ; on bascule For each / tâche imbriquée en cliquant dans le graphe.
- **Repair** : le For each est relancé **en entier** (toutes ses itérations), pas une itération isolée.
- `concurrency` ≠ `max_concurrent_runs` : le premier limite les itérations **dans** un run, le second les **runs** simultanés du job.
- Si la tâche source des inputs est désactivée, le For each **échoue**.

```yaml
- task_key: per_table
  depends_on: [{ task_key: list_tables }]
  for_each_task:
    inputs: "{{tasks.list_tables.values.tables}}"     # ex. [{"schema":"s1","table":"t1"}, ...]
    concurrency: 8
    task:
      task_key: per_table_iteration
      max_retries: 1
      notebook_task:
        notebook_path: ../src/process_table.ipynb
        base_parameters: { schema: "{{input.schema}}", table: "{{input.table}}" }
- task_key: report
  depends_on: [{ task_key: per_table }]
  notebook_task: { notebook_path: ../src/report.ipynb }
```

## Task values
```python
# tâche amont "check" (notebook Python)
dbutils.jobs.taskValues.set(key="row_count", value=n)            # valeur JSON sérialisable
dbutils.jobs.taskValues.set(key="countries", value=["FR", "DE"])

# tâche aval (notebook Python)
n = dbutils.jobs.taskValues.get(taskKey="check", key="row_count", debugValue=0)
```
- Clé = chaîne unique dans le notebook ; valeur = JSON valide, **48 KiB max** une fois sérialisée.
- `get(taskKey, key, default, debugValue)` : `debugValue` = valeur renvoyée en **interactif** (hors job) ; `default` = valeur si la clé manque, **déconseillé** (masque une clé ou un nom de tâche erroné).
- `set` / `get` sont des fonctions **Python** (notebooks Python). Méthode recommandée pour lire : une **référence dynamique** `{{tasks.<t>.values.<k>}}` dans un paramètre, qui marche pour tout type de tâche et résiste mieux au renommage.
- **Depuis un For each** : référencer la clé de la **tâche imbriquée** ; l'aval reçoit une **liste ordonnée par itération** (`null` pour une itération qui n'a rien posé). Beta activée par défaut ; DBR 15.4 LTS+ sur classique ; `get` exige l'environnement serverless **v5+** (les références dynamiques renvoient la liste partout). Agrégat limité à ~48 KB par valeur et **3 références agrégées** par valeur de paramètre.
- Valeurs visibles dans le panneau *Output* du détail du task run.

## Tableaux de comparaison / de décision
| Besoin | Mécanisme |
|---|---|
| Erreur transitoire (API 503, conflit d'écriture) | **Retries** + intervalle |
| Tâche bloquée, ne doit pas dépasser 1 h | **Timeout** |
| Être prévenu d'une lenteur sans arrêter | **Duration warning** |
| Être alerté à chaque échec de tâche | Notification **de tâche** |
| Alerte seulement si le run échoue au final | Notification **de job** |
| Choisir une branche selon une valeur | **If/else** |
| Réagir à l'échec technique d'un parent | **Run if** ([03](03-dag-et-dependances.md)) |
| Même traitement sur une liste | **For each** |
| Passer un résultat calculé à l'aval | **Task values** |

| | Warning | Timeout |
|---|---|---|
| Effet | Événement + notification | Tâche tuée, *Timed Out* |
| Champ | `health.rules` `RUN_DURATION_SECONDS` | `timeout_seconds` |
| Retry ? | Non concerné | Seulement avec `retry_on_timeout` |

## Pièges d'examen
- Écrire `min_retry_interval_millis: 300` pour 5 minutes : c'est 300 **ms** ; il faut `300000`.
- Croire qu'un *Timed Out* est relancé par les retries : il faut `retry_on_timeout: true`.
- Croire que le timeout couvre toutes les tentatives : il s'applique à **chaque** tentative.
- Confondre **warning** (prévient) et **timeout** (tue).
- Mettre la notification d'échec au niveau **job** et attendre des alertes pendant les retries.
- Tester `== 10` sur une valeur `10.0` : comparaison de **chaînes**, résultat faux.
- Attendre des retries ou des notifications sur une tâche **If/else** : elle n'en a pas.
- Mettre un For each dans un For each, ou faire dépendre l'aval de la tâche imbriquée.
- Augmenter `max_concurrent_runs` pour paralléliser une boucle : c'est `concurrency` du For each.
- Utiliser `dbutils.jobs.taskValues.set` dans un notebook SQL ou Scala : fonctions Python.
- Dépasser 48 KiB en task value : passer un chemin de fichier.

## Questions flash
1. Unité de `min_retry_interval_millis` et point de départ de la mesure ?
<details><summary>Réponse</summary>

Millisecondes, depuis le **début** de la tentative échouée.
</details>

2. Valeur de `max_retries` pour relancer indéfiniment ?
<details><summary>Réponse</summary>

`-1`.
</details>

3. Une tâche dépasse son timeout avec `max_retries: 2` et les autres réglages par défaut. Combien de tentatives ?
<details><summary>Réponse</summary>

**Une seule** : `retry_on_timeout` vaut `false` par défaut, le *Timed Out* n'est pas relancé.
</details>

4. Combien de system destinations par type d'événement ?
<details><summary>Réponse</summary>

**3**.
</details>

5. `{{job.parameters.v}} == 3` avec `v = 3.0` : quelle branche ?
<details><summary>Réponse</summary>

**false** : `==` compare des chaînes.
</details>

6. Concurrence par défaut d'un For each, et maximum dans l'API ?
<details><summary>Réponse</summary>

**1** par défaut ; **100** max.
</details>

7. Comment l'aval lit-il les task values posées par les itérations d'un For each ?
<details><summary>Réponse</summary>

Comme **une liste** ordonnée par itération, via la clé de la tâche imbriquée (`null` si une itération n'a rien posé).
</details>

8. À quoi sert `debugValue` ?
<details><summary>Réponse</summary>

Valeur renvoyée par `taskValues.get` quand le notebook tourne **hors job** (interactif).
</details>

9. Quelle notification pour être alerté d'un run *Succeeded with failures* ?
<details><summary>Réponse</summary>

**Success** (ce statut compte comme un succès).
</details>

10. Taille max d'une task value ?
<details><summary>Réponse</summary>

**48 KiB** (représentation JSON).
</details>

## Sources
- https://docs.databricks.com/aws/en/jobs/configure-task — retries, timeout, warning
- https://docs.databricks.com/aws/en/jobs/notifications
- https://docs.databricks.com/aws/en/jobs/control-flow
- https://docs.databricks.com/aws/en/jobs/if-else
- https://docs.databricks.com/aws/en/jobs/for-each
- https://docs.databricks.com/aws/en/jobs/task-values
- https://docs.databricks.com/aws/en/jobs/pipeline — tâche pipeline dans un For each
- https://docs.databricks.com/aws/en/jobs/run-serverless-jobs — auto-optimisation et retries
- https://docs.databricks.com/api/jobs/v2/create-job — `max_retries`, `min_retry_interval_millis`, `health`, `for_each_task.concurrency` (1–100), webhooks (3), `notification_settings`
