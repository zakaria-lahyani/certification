# Gestion des erreurs, alertes et redémarrages automatiques — DP-750
> Fiche détaillée du sujet « Erreurs et redémarrages » de [05 — Pipelines, Lakeflow Jobs et cycle de vie](../05-pipelines-jobs-cicd.md). Objectif(s) officiel(s) : **Design and implement error handling in data pipelines, notebooks, and jobs**, **Configure alerts for a job**, **Configure automatic restarts for a job or a data pipeline**.

## L'essentiel en 5 lignes
- La plateforme gère les pannes d'infrastructure ; toi, tu gères les erreurs de **données** et de **logique**, à quatre niveaux : code, tâche, job, pipeline.
- Notebook : `try/except` ciblé, puis **`raise`** pour échouer. `dbutils.notebook.exit()` termine le notebook normalement : la tâche est **Succeeded**.
- Job : retries par tâche (aucun par défaut, sauf serverless auto-optimisé), timeout, Run if, notifications ; job continu = **backoff exponentiel**.
- Pipeline : retries intégrés (tâche Spark, flow, update) seulement s'il est lancé par un **job, l'API ou en continu** ; `pipelines.numUpdateRetryAttempts` = 5 en triggered.
- Alertes : email ou destinations système (Teams, Slack, PagerDuty, webhook), **3 par type d'événement** ; « Mute until the last retry » contre le bruit.

## Les quatre niveaux de gestion d'erreur

| Niveau | Outil | Exemple d'erreur traitée |
|---|---|---|
| Ligne de données | **Expectations** (warn, drop, fail) dans SDP ; contraintes `CHECK` / `NOT NULL` ; quarantaine | Montant négatif, clé nulle |
| Code (notebook, script) | `try/except` sur des classes d'erreur, retry applicatif, `raise` | Table source absente, API qui répond 429 |
| Tâche et job | Retries, timeout, Run if, If/else, repair, notifications | Erreur transitoire de cluster, tâche bloquée |
| Pipeline SDP | Retries automatiques flow puis update, notifications email du pipeline | Échec de démarrage de cluster, credential expiré |
| Orchestrateur externe (ADF) | Retry de l'activité, chemins Upon Failure / Upon Completion, alertes Azure Monitor sur la fabrique | Job Databricks en échec vu depuis ADF |

## Erreurs dans un notebook
### Capturer une erreur précise, relancer le reste
```python
from pyspark.errors import PySparkException

try:
    df = spark.read.table("main.sales.orders_raw")
    df.filter("amount > 0").write.mode("append").saveAsTable("main.sales.orders_clean")
except PySparkException as e:
    if e.getErrorClass() == "TABLE_OR_VIEW_NOT_FOUND":
        print("Source absente :", e.getMessageParameters())
        raise                     # on veut quand même que la tâche échoue
    raise                         # erreur non prévue : ne jamais l'avaler
```
- `PySparkException` est la classe de base des erreurs PySpark ; `getErrorClass()` renvoie une classe stable (`TABLE_OR_VIEW_NOT_FOUND`…), `getMessageParameters()` le contexte.
- Règle : on **ne masque pas** une erreur inattendue. Un `except Exception: pass` donne une tâche verte et des données fausses.

### Faire échouer une tâche : `raise`, pas `exit`
```python
bad = spark.table("main.sales.orders_clean").where("customer_id IS NULL").count()
if bad > 0:
    raise ValueError(f"{bad} commandes sans client : arrêt du pipeline")   # tâche Failed
dbutils.notebook.exit(json.dumps({"status": "OK", "rows_checked": n}))     # tâche Succeeded
```
- `dbutils.notebook.exit("FAILED: ...")` **ne fait pas échouer** la tâche : le notebook se termine normalement, la chaîne apparaît seulement dans la sortie du run (et dans `notebook_output.result` de l'API). Le module Microsoft Learn montre un `exit("FAILED: ...")` dans un `except` : il sert à **transmettre** un résultat, pas à signaler un échec au job.
- `exit` lève en interne une exception de contrôle : un `except Exception` trop large placé autour l'intercepte. On appelle `exit` **hors** des blocs `try`.
- Pour qu'une tâche aval réagisse à une **valeur** (pas à un statut), utiliser une **task value** et un If/else, pas la chaîne d'`exit`.

### Retry applicatif avec backoff exponentiel
```python
import time
def run_with_retry(operation, max_retries=3, base_delay=10):
    for attempt in range(max_retries + 1):
        try:
            return operation()
        except Exception as e:
            if attempt == max_retries:
                raise
            delay = base_delay * (2 ** attempt)      # 10 s, 20 s, 40 s
            print(f"Tentative {attempt + 1} en échec, nouvel essai dans {delay}s : {e}")
            time.sleep(delay)
```
- Utile pour un appel d'API ou une lecture JDBC fragile **à l'intérieur** d'une tâche. Pour relancer toute une tâche, préférer le **retry du job** (visible dans l'UI, compté dans l'historique).
- `dbutils.notebook.run()` lève une `WorkflowException` : on peut l'entourer du même schéma de retry.

## Erreurs au niveau du job
Rappels (détail dans [DE Associate — Contrôle de flux](../../../01-databricks-de-associate/topics/04-lakeflow-jobs/04-controle-de-flux.md)) :
- **Retries** par tâche : nombre et intervalle en **millisecondes**, mesuré entre le **début** du run en échec et le retry. Par défaut, **aucun retry** dans la plupart des configurations.
- **Serverless** : auto-optimisation des retries activée par défaut ; à désactiver pour une tâche **non idempotente**.
- **Timeout** : arrête la tâche (*Timed Out*) et s'applique **à chaque tentative** ; un *Timed Out* consomme un retry s'il en reste.
- **Run if** : `At least one failed` pour une tâche de remédiation, `All done` pour le nettoyage.
- **Repair run** après correction : relance les tâches en échec et leur aval ([DE Pro — Repair run](../../../02-databricks-de-professional/topics/08-debugging-deploying/03-repair-run.md)).

Recommandations Microsoft pour la production : **1 à 3 retries**, intervalle de **30 s à 5 min**, jamais de retry illimité, et des opérations **idempotentes** pour que le retry soit sans danger.

### Rendre une étape rejouable (idempotence)
Un retry, un repair ou un redémarrage relance la tâche **depuis le début**. Si l'écriture n'est pas idempotente, chaque relance ajoute des doublons.

| Écriture | Rejouable ? | Version idempotente |
|---|---|---|
| `df.write.mode("append")` d'un lot | Non : doublons à chaque relance | `MERGE INTO` sur une clé métier |
| `INSERT INTO ... SELECT` d'un jour | Non | `INSERT OVERWRITE` / `replaceWhere` sur la partition du jour |
| Chargement de fichiers | Oui avec suivi | `COPY INTO` (fichiers déjà chargés ignorés) ou Auto Loader (checkpoint) |
| Écriture Delta dans `foreachBatch` | Non par défaut | Options `txnAppId` et `txnVersion` (écritures idempotentes Delta) |
| Appel d'API externe qui crée un objet | Non | Clé d'idempotence côté API, ou table de suivi des appels déjà faits |
| Envoi d'email ou de fichier à un partenaire | Non | Tâche séparée en fin de DAG, sans retry, ou marqueur « déjà envoyé » |

- Une tâche **non idempotente** sur serverless : désactiver l'auto-optimisation (elle peut ajouter des retries) et ne pas configurer de retry.
- Le **repair** ne relance que les tâches en échec et leur aval : c'est une raison de plus de découper le DAG en tâches courtes et rejouables.

### Quarantaine plutôt qu'échec
Quand une partie des lignes est invalide mais que le reste doit passer :
- SDP : expectation `ON VIOLATION DROP ROW` sur la table propre, et une seconde table qui garde les lignes **inverses** de la règle (quarantaine) ; détail dans [DE Pro — Expectations](../../../02-databricks-de-professional/topics/03-data-manipulation/06-expectations.md).
- Notebook : séparer `df.filter(règle)` et `df.filter(~règle)`, écrire la quarantaine avec la raison et la date, puis un **If/else** sur le nombre de lignes en quarantaine (task value) pour alerter au-delà d'un seuil.

## Redémarrages automatiques
### Job continu
- Un seul run actif ; à la fin d'un run, le suivant démarre (délai < 60 s).
- **Pas de retry policy** ni de dépendances de tâches : le job **entier** est relancé selon un **backoff exponentiel** (délai qui croît jusqu'à un plafond système, nombre de relances **illimité**, séquence remise à zéro après un run réussi ou assez long).
- **Task retry mode** : `On failure` (défaut en continu) relance les tâches en échec **dans** le run, avec un délai croissant, jusqu'à **3** fois pour un job à une tâche ; ensuite le run est annulé et un nouveau run démarre. `Never` : relance seulement au niveau du job.
- Le panneau *Job details* affiche l'état de backoff (échecs consécutifs, délai avant le prochain essai) ; **Restart run** ou `run-now` relance immédiatement.
- Sur serverless, seuls les triggers Structured Streaming **bornés** (`AvailableNow`) sont permis ; pour la faible latence, un **pipeline continu**.

### Pipeline Lakeflow (SDP)

| Comment l'update est lancé | Comportement | Retries |
|---|---|---|
| UI (**Run now**, éditeur) sur un pipeline non continu | « Fast-start » orienté debug : cluster réutilisé (2 h par défaut, `pipelines.clusterShutdown.delay`) | **Désactivés** |
| Par un **job**, par l'**API**, ou pipeline **continu** (même depuis l'éditeur) | « Automatic retry and restart » : redémarre le cluster sur erreurs récupérables (fuite mémoire, credential périmé), cluster arrêté à la fin | **Activés** |

| Propriété (`configuration` du pipeline) | Défaut | Effet |
|---|---|---|
| `pipelines.maxFlowRetryAttempts` | **2** retries (3 tentatives en tout) | Retries d'**un flow** sur erreur récupérable avant d'échouer l'update |
| `pipelines.numUpdateRetryAttempts` | **5** (triggered) ; **illimité** (continu) | Retries de l'**update entier** (relancé en full update) ; sans effet sur un run ad hoc de l'éditeur ou un dry run |

- Ordre des retries d'un pipeline : d'abord la **tâche Spark**, puis le **flow**, puis le **pipeline**.
- Une expectation `ON VIOLATION FAIL UPDATE` arrête **le flow concerné** ; les autres flows parallèles continuent. Il faut une intervention avant de retraiter.
- Après un échec : **Refresh failed tables** relance seulement les tables en échec et leur aval.
- Le champ `development` (défaut `false`) existe toujours dans la spécification ; un bundle en `mode: development` le passe à `true`.

## Alertes et notifications
### Événements et destinations

| Événement (UI) | Clé API (`email_notifications`, `webhook_notifications`) |
|---|---|
| Start | `on_start` |
| Success | `on_success` |
| Failure | `on_failure` |
| Duration warning | `on_duration_warning_threshold_exceeded` |
| Streaming backlog (moyenne sur 10 min au-dessus du seuil) | `on_streaming_backlog_exceeded` |

- Destinations : **email**, ou **destinations système** créées par un **admin du workspace** (*Admin Settings* → *Notifications*) : **Microsoft Teams**, Slack, PagerDuty, **webhook HTTP**. Au plus **3 destinations système par type d'événement**.
- Notification **de job** : une par run, **pas à chaque retry** de tâche. Notification **de tâche** : à chaque tentative, sauf si *Mute notifications until the last retry*.
- *Mute notifications for skipped runs* / *for canceled runs* : niveau job seulement ; à répéter sur chaque tâche si on a des notifications de tâche.
- *Succeeded with failures* compte comme un **succès** : un `on_failure` du job ne part pas ; il faut des notifications de tâche.
- Webhook : charge JSON avec `event_type` (ex. `jobs.on_failure`), `workspace_id`, `run.run_id`, `job.job_id`, `job.name`. Utile pour un format imposé (ITSM interne, Logic App).
- Backlog streaming : non supporté pour les tâches **Pipeline**.

### Notifications d'un pipeline
- Champ `notifications` de la spécification : **email** seulement, sur quatre événements : update réussi, échec récupérable, échec non récupérable, échec d'un flow (`on-update-success`, `on-update-failure`, `on-update-fatal-failure`, `on-flow-failure`).
- Pour Teams, PagerDuty ou un webhook : lancer le pipeline depuis un **job** et poser les notifications sur le job ou la tâche Pipeline.

### Alertes quand ADF orchestre
- ADF a sa propre supervision (*Monitor*) et des **règles d'alerte Azure Monitor** sur les métriques de la fabrique (runs de pipeline en échec, runs d'activités), avec des **action groups** (email, SMS…).
- Approche en couches recommandée par Microsoft : notifications Databricks pour les événements du job, alertes ADF pour l'orchestration. Le streaming des logs Databricks vers Log Analytics et les alertes Azure Monitor sont traités au topic 06.

## Tableaux de comparaison / de décision

| Besoin | Réglage |
|---|---|
| Erreur réseau passagère sur une tâche | Retries de tâche (1 à 3, intervalle 30 s à 5 min) |
| Tâche parfois bloquée | Timeout de tâche (+ retry si idempotente) |
| Être prévenu qu'un run est lent sans l'arrêter | Duration warning + notification |
| Prévenir l'astreinte une seule fois après tous les retries | Notification de tâche + *Mute until the last retry* |
| Message dans un canal Teams | Destination système Teams (créée par un admin) |
| Tâche serverless qui ne doit jamais tourner deux fois | Désactiver l'auto-optimisation serverless |
| Stream toujours actif, relance automatique sans fin | Job **continu** (backoff exponentiel) |
| Pipeline qui doit se relancer seul en production | Le lancer par un **job** ou l'API (pas *Run now* dans l'éditeur) |
| Limiter les relances d'un pipeline triggered | `pipelines.numUpdateRetryAttempts` |
| Faire échouer la tâche si un contrôle échoue | `raise` dans le notebook, ou expectation `FAIL UPDATE` |

## Pièges d'examen
- `dbutils.notebook.exit("FAILED")` pour faire échouer un job : la tâche reste **Succeeded**. Il faut lever une exception.
- `except Exception: pass` autour du traitement : la tâche est verte, les données sont fausses.
- Croire que les tâches sont relancées 3 fois par défaut : la doc dit **aucun retry** dans la plupart des configurations (exceptions : serverless auto-optimisé, job continu). Le module Microsoft Learn contient la phrase inverse : suivre la doc produit.
- Configurer une retry policy sur un job continu : impossible, c'est le backoff exponentiel (et le *Task retry mode*).
- Attendre des retries automatiques d'un pipeline lancé par *Run now* dans l'éditeur : les retries y sont **désactivés**.
- Confondre timeout (arrête) et duration warning (prévient).
- Mettre 5 destinations Teams sur l'événement Failure : maximum **3** destinations système par type d'événement.
- Chercher les notifications Teams dans les réglages du pipeline : un pipeline n'envoie que des **emails** ; passer par un job.
- Activer des retries sur une tâche qui fait un simple `append` : chaque nouvelle tentative peut dupliquer des lignes ; rendre l'étape idempotente (`MERGE`, `replaceWhere`) avant d'ajouter des retries.
- Compter sur `on_failure` du job quand une tâche non-feuille échoue mais que les feuilles réussissent : le run est *Succeeded with failures*, donc un succès.

## Questions flash
1. Quelle est la différence entre `raise` et `dbutils.notebook.exit()` dans une tâche de job ?
<details><summary>Réponse</summary>

`raise` fait échouer la tâche ; `exit` termine le notebook normalement (tâche Succeeded) en renvoyant une chaîne.
</details>

2. Combien de retries une tâche classique a-t-elle par défaut ?
<details><summary>Réponse</summary>

Aucun dans la plupart des configurations. Exceptions : serverless (retries auto-optimisés) et jobs continus (backoff exponentiel).
</details>

3. Le timeout s'applique-t-il au total des tentatives ou à chaque tentative ?
<details><summary>Réponse</summary>

À chaque tentative.
</details>

4. Comment un job continu gère-t-il des échecs répétés ?
<details><summary>Réponse</summary>

Il relance le job entier avec un délai croissant (backoff exponentiel) jusqu'à un plafond, sans limite de nombre ; la séquence repart de zéro après un run sain.
</details>

5. Que fait le Task retry mode `On failure` d'un job continu à une seule tâche ?
<details><summary>Réponse</summary>

Il relance la tâche en échec dans le run, avec un délai croissant, jusqu'à 3 fois ; ensuite le run est annulé et un nouveau run démarre.
</details>

6. Un pipeline lancé par *Run now* dans l'éditeur échoue sur une erreur récupérable : est-il relancé ?
<details><summary>Réponse</summary>

Non : les runs ad hoc d'un pipeline non continu désactivent les retries. Lancé par un job ou l'API, il serait relancé.
</details>

7. Valeurs par défaut de `pipelines.numUpdateRetryAttempts` ?
<details><summary>Réponse</summary>

5 pour un pipeline triggered, illimité pour un pipeline continu.
</details>

8. Comment éviter un email à chaque retry d'une tâche ?
<details><summary>Réponse</summary>

Cocher *Mute notifications until the last retry* sur la notification de tâche (ou n'utiliser que la notification de job).
</details>

9. Qui crée une destination Microsoft Teams, et combien peut-on en mettre par événement ?
<details><summary>Réponse</summary>

Un admin du workspace (*Admin Settings* → *Notifications*) ; au plus 3 destinations système par type d'événement.
</details>

10. Quels canaux de notification un pipeline Lakeflow propose-t-il nativement ?
<details><summary>Réponse</summary>

L'email seulement (update réussi, échec récupérable, échec fatal, échec d'un flow) ; pour Teams ou un webhook, passer par un job.
</details>

## Points non confirmés
- La phrase « appeler `dbutils.notebook.exit` dans un job termine le notebook avec succès ; pour échouer, lever une exception » ne figure plus dans la version anglaise actuelle de la page *notebook-workflows*. Le comportement est confirmé par les forums Databricks et cohérent avec la doc (à vérifier en lab).
- Les noms exacts des alertes de pipeline (`on-update-success`, `on-update-failure`, `on-update-fatal-failure`, `on-flow-failure`) viennent d'exemples de la CLI et des forums ; la page de propriétés ne cite que les quatre événements (à vérifier dans la référence API Pipelines).
- Le module Microsoft Learn affirme que « par défaut, Azure Databricks retente trois fois les tâches en échec » et que « par défaut, les jobs autorisent plusieurs runs concurrents » : la doc produit dit l'inverse (aucun retry ; `max_concurrent_runs` = 1). Suivre la doc produit.

## Sources
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-pipelines/5-design-error-handling-pipelines — niveaux d'erreur, `PySparkException`, retry applicatif, `exit`, notifications, bonnes pratiques
- https://learn.microsoft.com/en-us/training/modules/implement-lakeflow-jobs/5-configure-job-alerts — événements, destinations système, 3 par événement, mute, webhook, alertes ADF
- https://learn.microsoft.com/en-us/training/modules/implement-lakeflow-jobs/6-configure-job-automatic-restarts — retries, job continu, task retry mode, timeouts, recommandations 1 à 3 retries
- https://learn.microsoft.com/en-us/azure/databricks/jobs/configure-task — défaut des retries, serverless, intervalle en ms, timeout par retry
- https://learn.microsoft.com/en-us/azure/databricks/jobs/continuous — backoff exponentiel, task retry mode, 3 retries, restrictions
- https://learn.microsoft.com/en-us/azure/databricks/jobs/advanced — `max_concurrent_runs` = 1 par défaut, queue 48 h, thresholds
- https://learn.microsoft.com/en-us/azure/databricks/ldp/updates — fast-start vs automatic retry and restart, refresh failed tables
- https://learn.microsoft.com/en-us/azure/databricks/ldp/properties — `pipelines.maxFlowRetryAttempts`, `pipelines.numUpdateRetryAttempts`, `notifications`, `development`
- https://learn.microsoft.com/en-us/azure/databricks/notebooks/notebook-workflows — `WorkflowException`, retry autour de `dbutils.notebook.run()`
- https://learn.microsoft.com/en-us/azure/data-factory/tutorial-pipeline-failure-error-handling — gestion d'erreurs ADF (Try-Catch, Do-If-Else)
