# 4. Working with Lakeflow Jobs — 16 %
> Databricks DE Associate · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [Les tâches](04-lakeflow-jobs/01-taches.md) — chaque type de tâche, ses champs, son compute, les paramètres et toutes les références dynamiques
- [Le compute des jobs](04-lakeflow-jobs/02-compute-des-jobs.md) — serverless (modes, environnements), job cluster partagé, all-purpose, warehouses, librairies
- [Le DAG et les dépendances](04-lakeflow-jobs/03-dag-et-dependances.md) — Run if, Excluded vs Upstream failed, tâches désactivées, statuts, feuilles, repair run
- [Le contrôle de flux](04-lakeflow-jobs/04-controle-de-flux.md) — retries, timeout, warning, notifications, If/else, For each, task values
- [Les déclencheurs](04-lakeflow-jobs/05-declencheurs.md) — Quartz, file arrival, table update, continuous, multiple triggers, choix horaire vs données
- [Concurrence, permissions et suivi](04-lakeflow-jobs/06-concurrence.md) — max concurrent runs, file d'attente, permissions, Run as, tags, tables `system.lakeflow`

## Ce qu'il faut maîtriser

### Vocabulaire
- **Lakeflow Jobs** (ex-*Databricks Workflows* / *Jobs*) = l'orchestrateur natif. Un **job** = un **DAG de tâches**.
- **Tâche** = une unité de travail : un type, un compute, des dépendances (`depends_on`), une condition **Run if**, des retries, un timeout, des notifications.
- **Run** = une exécution du job ; chaque tâche a son **task run**. Historique conservé **60 jours**.
- **Repair run** = relance des tâches **non réussies** (échouées, annulées, ou sautées à cause d'un échec amont) et de leurs dépendantes, depuis le début de chaque tâche, avec les réglages **actuels** (détails en fiche 06).
- **Trigger** = ce qui lance un run : manuel/API, **schedule**, **file arrival**, **table update**, **continuous**. Sans trigger, le job ne part que par *Run now* ou l'API.

### Types de tâches
| Type (UI) | Champ API / bundle | Exécute | À retenir |
|---|---|---|---|
| **Notebook** | `notebook_task` | Un notebook du workspace ou d'un repo Git (`source: GIT`) | Paramètres = widgets (`dbutils.widgets.get`) ; `base_parameters` |
| **Python script** | `spark_python_task` | Un fichier `.py` | Paramètres = arguments de ligne de commande |
| **Python wheel** | `python_wheel_task` | `package_name` + `entry_point` | Sur serverless, `environment_key` obligatoire (idem script et dbt) |
| **SQL** | `sql_task` | **Query** (requête enregistrée), **File** (`.sql` workspace ou Git), **Alert** ; dashboard *legacy* | Exige un **SQL warehouse serverless ou pro** |
| **SQL Alert** | `alert_task` | Évalue une alerte et notifie | Public Preview |
| **Dashboard** | `dashboard_task` | Rafraîchit un **dashboard AI/BI publié** et envoie un e-mail (PDF de pages, données de widgets) aux abonnés | Warehouse serverless ou pro ; max 15 pages, 5 widgets |
| **Pipeline** | `pipeline_task` | Une mise à jour d'un **Lakeflow Declarative Pipeline** (option `full_refresh`) | Le pipeline garde **son propre compute**. Job planifié = une mise à jour puis stop ; job continu = pipeline continu |
| **dbt** | `dbt_task` | Jusqu'à 10 commandes `dbt …` | Exige un SQL warehouse serverless ou pro |
| **JAR / Spark Submit** | `spark_jar_task` / `spark_submit_task` | Code JVM | Spark Submit = legacy |
| **Run Job** | `run_job_task` | Un **autre job** du workspace | Les job parameters sont transmis ; pas de cycle, **max 3 niveaux** d'imbrication |
| **If/else condition** | `condition_task` | Évalue une expression booléenne | **Sans compute**, sans retries ni notifications |
| **For each** | `for_each_task` | Boucle une tâche imbriquée sur un tableau | Voir plus bas |

> Les autres types (Power BI, Clean Room, AI Function, Genie Code…) existent mais sortent du périmètre de l'Associate.

### Compute des tâches
| Option | Quand | À retenir |
|---|---|---|
| **Serverless jobs** | Défaut recommandé quand c'est possible | Rien à configurer, démarrage rapide ; mode **performance optimized** (défaut) ou **standard** (moins cher, démarre en quelques minutes) ; retries auto-optimisés |
| **Jobs compute** (job cluster) | Contrôle fin (type de VM, Spark conf, init scripts) | Créé pour le run, détruit à la fin, DBU moins cher. Un **job cluster partagé** (`job_cluster_key`) peut servir plusieurs tâches du même job ; les librairies se déclarent alors **dans chaque tâche** |
| **All-purpose** (`existing_cluster_id`) | Dev / debug uniquement | Plus cher, partagé avec des humains : à éviter en prod |
| **SQL warehouse** | Tâches SQL, dashboard, dbt, alertes | Serverless ou pro |

### Dépendances et DAG
- `depends_on: [{task_key: …}]`. Les tâches sans dépendance entre elles tournent **en parallèle**.
- Condition **Run if** (`run_if`) sur la tâche aval :

| Run if (UI) | Valeur API | La tâche s'exécute si… | Sinon |
|---|---|---|---|
| **All succeeded** (défaut) | `ALL_SUCCESS` | toutes les dépendances ont tourné et réussi | **Upstream failed** |
| At least one succeeded | `AT_LEAST_ONE_SUCCESS` | au moins une a réussi | Upstream failed |
| None failed | `NONE_FAILED` | aucune n'a échoué **et** au moins une a tourné | Upstream failed |
| **All done** | `ALL_DONE` | toutes sont terminées, quel que soit le résultat | — (tourne toujours) |
| At least one failed | `AT_LEAST_ONE_FAILED` | au moins une a échoué | **Excluded** |
| All failed | `ALL_FAILED` | toutes ont échoué | **Excluded** |

Règles d'évaluation :
- Une tâche **Excluded** est sautée et compte comme **réussie** pour les tâches aval.
- *Upstream failed* et *Upstream canceled* comptent comme des **échecs**.
- Si **toutes** les dépendances sont Excluded, la tâche est Excluded aussi, quel que soit son Run if (cascade A → B → C).
- Annuler un run se propage en aval, mais les tâches de gestion d'échec (`All done`, `At least one failed`…) tournent quand même, pour faire le ménage.
- Une tâche **désactivée** (`disabled: true`) est sautée en gardant sa config et son historique. Un If/else ou un For each dont la tâche source des valeurs est désactivée **échoue**.

Statut du **run** (dérivé des tâches **feuilles**, celles sans aval) :
| Statut | Signification |
|---|---|
| Succeeded | toutes les tâches ont réussi |
| **Succeeded with failures** | des tâches ont échoué mais **toutes les feuilles** ont réussi (compte comme un succès pour les notifications) |
| Failed | au moins une feuille a échoué |
| **Skipped** | le run n'a pas démarré (max concurrent runs atteint, file d'attente désactivée) |
| Timed Out / Canceled | timeout dépassé / annulation |

Patrons classiques :
- tâche de **nettoyage** ou d'audit en `All done` ;
- tâche d'**alerte / rollback** en `At least one failed` ;
- **fan-in** tolérant (consolider ce qui a marché) en `At least one succeeded` ou `None failed`.

### Retries, timeouts et seuils
| Réglage (UI) | Champ | Défaut | À retenir |
|---|---|---|---|
| Retries | `max_retries` | 0 (pas de retry) | `-1` = à l'infini ; un échec = `FAILED` ou `INTERNAL_ERROR` |
| Intervalle entre retries | `min_retry_interval_millis` | retry immédiat | En **millisecondes**, mesuré depuis le **début** du run échoué |
| Retry on timeout | `retry_on_timeout` | `false` | Par défaut un *Timed Out* n'est **pas** relancé |
| **Timeout** (seuil de durée) | `timeout_seconds` | `0` = aucun | Dépassé → **Timed Out**. S'applique à **chaque** tentative |
| **Duration warning** | `health.rules` : `RUN_DURATION_SECONDS` `GREATER_THAN` | aucun | **Notifie sans tuer** (`on_duration_warning_threshold_exceeded`) |
| Streaming backlog | `STREAMING_BACKLOG_BYTES / RECORDS / SECONDS / FILES` | aucun | Public Preview ; pas pour les tâches pipeline |

- Les mêmes timeout, warning et notifications existent **au niveau job** (le timeout job s'applique au run entier).
- Serverless : retries **auto-optimisés** par défaut. Continuous : backoff exponentiel.

### Notifications
- Événements : **Start**, **Success**, **Failure**, **Duration warning**, **Streaming backlog** (plus maintenance pour les jobs continus).
- Destinations : **e-mail** ou **system destinations** (Slack, Teams, PagerDuty, webhook) créées par un **admin** ; max **3 system destinations** par type d'événement.
- Niveau **job** ou **tâche**. ⚠️ Les notifications **job** ne partent **pas** à chaque retry de tâche : pour être alerté à chaque échec de tâche, mets une notification **sur la tâche**.
- Options de silence : job → *skipped runs*, *canceled runs* ; tâche → **Mute until the last retry** (`alert_on_last_attempt`).

### Paramètres et valeurs dynamiques
| | Job parameters | Task parameters | Task values |
|---|---|---|---|
| Défini où | Au niveau job (`parameters: [{name, default}]`) | Sur une tâche | **Dans le code** d'une tâche, au runtime |
| Portée | **Poussés** à toutes les tâches clé-valeur (notebook → widgets) ; référence `{{job.parameters.<nom>}}` ailleurs | La tâche seule | Tâches **aval** |
| Surcharge | *Run now with different parameters*, API, Run Job | Uniquement en modifiant la tâche (si statique) | — |
| Conflit de clé | **Le job parameter l'emporte** sur le task parameter | | |

- Tâches à paramètres en **tableau JSON** (Python script…) : les job parameters ne sont **pas** poussés, il faut `{{job.parameters.x}}`.
- Un paramètre par défaut n'est **pas** une sécurité : `CAN MANAGE RUN` suffit pour le surcharger.

**Task values** (les valeurs doivent être sérialisables en JSON, **48 KiB max**) :
```python
# tâche "check"
dbutils.jobs.taskValues.set(key="row_count", value=n)
dbutils.jobs.taskValues.set(key="countries", value=["FR", "DE", "ES"])

# tâche aval, en Python
n = dbutils.jobs.taskValues.get(taskKey="check", key="row_count", debugValue=0)
# debugValue = valeur renvoyée quand le notebook tourne hors job (interactif)
```

**Références dynamiques** utiles (`{{…}}`, identifiants alphanumériques + `_`, sinon backticks) :
| Référence | Valeur |
|---|---|
| `{{tasks.<tâche>.values.<clé>}}` | Task value (pour un For each : utiliser la clé de la tâche **imbriquée** → liste ordonnée par itération) |
| `{{job.parameters.<nom>}}` | Job parameter |
| `{{input}}` / `{{input.<clé>}}` | Élément courant d'un **For each** |
| `{{job.id}}`, `{{job.run_id}}`, `{{job.repair_count}}` | Identifiants du job et du run |
| `{{job.start_time.iso_date}}`, `{{job.trigger.time.iso_date}}` | Dates (UTC) |
| `{{job.trigger.type}}` | `periodic`, `one_time`, `file_arrival`, `table`, `continuous`, `run_job_task`… |
| `{{job.trigger.file_arrival.location}}` | Emplacement surveillé par le file arrival |
| `{{job.trigger.table_update.updated_tables}}` | Tables mises à jour depuis le dernier run |
| `{{task.name}}`, `{{task.run_id}}`, `{{task.execution_count}}` | Tâche courante (le compteur inclut retries et repairs) |
| `{{tasks.<tâche>.result_state}}` | `success`, `failed`, `excluded`, `timedout`, `upstream_failed`… |
| `{{tasks.<tâche>.output.rows}}` | Lignes renvoyées par une tâche SQL (1 000 lignes / 48 KB max) |

Anciennes syntaxes **dépréciées** : `{{job_id}}`, `{{run_id}}`, `{{task_key}}`, `{{start_date}}`, `{{parent_run_id}}`, `{{task_retry_count}}`.

### If/else condition
- `condition_task` : `left`, `op`, `right`. Opérateurs : `==` `!=` `>` `>=` `<` `<=` (`EQUAL_TO`, `NOT_EQUAL`, `GREATER_THAN`, `GREATER_THAN_OR_EQUAL`, `LESS_THAN`, `LESS_THAN_OR_EQUAL`).
- ⚠️ `==` et `!=` comparent des **chaînes** (`12.0 == 12` → **faux**) ; `>`, `>=`, `<`, `<=` comparent des **nombres** (`12.0 >= 12` → vrai).
- Opérandes : constantes ou références dynamiques. Task values autorisées : nombre, chaîne ou booléen (un booléen devient `"true"` / `"false"`).
- Les tâches aval choisissent la branche : `depends_on: [{task_key: has_rows, outcome: "true"}]` (défaut `true` dans l'UI) ou `"false"`.
- La branche non prise ne s'exécute pas ; ses tâches apparaissent **Excluded** (statut `excluded`, à constater en lab). Le résultat de l'évaluation est visible dans le détail du run.
- Pas de compute, donc pas de coût, mais **pas de retries ni de notifications** sur cette tâche.

### For each
- `for_each_task` : `inputs` (tableau JSON statique, task value ou job parameter), `concurrency` (défaut **1**), `task` (la tâche imbriquée).
- Dans la tâche imbriquée : `{{input}}` (élément) ou `{{input.<clé>}}` (tableau d'objets).
- Limites : 5 000 caractères dans le champ Inputs ; **48 KB** pour une valeur résolue via task value ; 10 000 caractères pour un job parameter. Au-delà : passer le chemin d'un fichier de config.
- La tâche imbriquée est un type standard (notebook, SQL, Run Job…) avec ses retries et notifications ; **pas de For each dans un For each**.
- L'aval dépend de la tâche **For each**, jamais directement de la tâche imbriquée ; il lit les task values des itérations comme **une liste** ordonnée (`null` si une itération n'a rien posé).
- Historique : un tableau des itérations. ⚠️ On ne peut **pas** réparer une itération isolée.

### Exemple (YAML de bundle, champs vérifiés dans le schéma Jobs)
```yaml
resources:
  jobs:
    daily_sales:
      name: daily-sales
      max_concurrent_runs: 1
      queue: { enabled: true }
      parameters:
        - { name: env, default: dev }
      trigger:
        pause_status: UNPAUSED
        file_arrival:
          url: /Volumes/main/raw/landing/sales/
          min_time_between_triggers_seconds: 300   # >= 60
          wait_after_last_change_seconds: 120      # >= 60
      tasks:
        - task_key: ingest
          notebook_task: { notebook_path: ../src/ingest.ipynb }
          max_retries: 2
          min_retry_interval_millis: 60000
          retry_on_timeout: false
          timeout_seconds: 5400
          health:
            rules: [{ metric: RUN_DURATION_SECONDS, op: GREATER_THAN, value: 3600 }]
        - task_key: has_rows
          depends_on: [{ task_key: ingest }]
          condition_task: { op: GREATER_THAN, left: "{{tasks.ingest.values.row_count}}", right: "0" }
        - task_key: per_country
          depends_on: [{ task_key: has_rows, outcome: "true" }]
          for_each_task:
            inputs: "{{tasks.ingest.values.countries}}"
            concurrency: 4
            task:
              task_key: per_country_iteration
              notebook_task:
                notebook_path: ../src/country.ipynb
                base_parameters: { country: "{{input}}" }
        - task_key: refresh_pipeline
          depends_on: [{ task_key: per_country }]
          pipeline_task: { pipeline_id: "${resources.pipelines.sales_pipeline.id}" }
        - task_key: audit
          depends_on: [{ task_key: refresh_pipeline }]
          run_if: ALL_DONE
          notebook_task: { notebook_path: ../src/audit.ipynb }
```
Variantes de `trigger` (une seule par job avec ces champs classiques ; la préversion *Multiple triggers* autorise jusqu'à 5 triggers via le tableau `triggers`, jamais avec Continuous) :
```yaml
trigger: { table_update: { table_names: [main.silver.orders, main.silver.customers], condition: ALL_UPDATED } }
schedule: { quartz_cron_expression: "0 0 6 ? * MON-FRI", timezone_id: Europe/Paris, pause_status: UNPAUSED }
trigger: { periodic: { interval: 4, unit: HOURS } }   # MINUTES, HOURS, DAYS, WEEKS
continuous: { pause_status: UNPAUSED }                # exclusif avec schedule
```

### Déclencheurs
| Déclencheur | Lance un run quand… | À retenir |
|---|---|---|
| **Scheduled** | Une heure donnée : *simple* (intervalle) ou *advanced* (**Quartz cron** + **fuseau**) | Minimum **10 s** entre deux runs. Fuseau avec heure d'été : des runs horaires peuvent sauter ou glisser (choisir **UTC** pour un rythme absolu). Peut avoir quelques minutes de retard : pas fait pour la faible latence. **Pause** possible |
| **File arrival** | De **nouveaux fichiers** arrivent dans une **external location** ou un **volume** UC (racine ou sous-dossier, **récursif**) | Vérification *best effort* environ **chaque minute** ; aucun coût Databricks (seulement le listing cloud). **Pas de wildcards**. Seuls les **nouveaux** fichiers comptent (un fichier écrasé sous le même nom ne déclenche pas). Sans **file events** : 10 000 fichiers max par emplacement et **50 jobs** max par workspace ; avec file events : pas de limite de fichiers |
| **Table update** | Une ou plusieurs tables sont modifiées (update, merge, delete) : **Any** (`ANY_UPDATED`) ou **All** (`ALL_UPDATED`) | Tables UC Delta/Iceberg managées, externes Delta, **MV**, **ST**, vues et metric views (comptées par table source), tables partagées, system tables. **25 tables max**, **10 sans file events**. Le *Run as* doit avoir `SELECT` + `USE CATALOG` + `USE SCHEMA`, sinon le trigger échoue silencieusement : ajouter une notification d'échec |
| **Continuous** | Toujours un run actif ; un nouveau démarre **< 60 s** après la fin du précédent | **Un seul** run à la fois ; pas de retry policy au niveau job (backoff exponentiel), retries au niveau tâche possibles ; compute permanent. Un pipeline lancé par un job continu tourne en continu |
| Manuel / API | `Run now`, `databricks jobs run-now`, tâche **Run Job** | |

Réglages avancés de **file arrival** et **table update** (chacun ≥ **60 s**) :
- **Minimum time between triggers** (`min_time_between_triggers_seconds`) : délai de refroidissement, au plus un run par intervalle ; les changements entre-temps sont gardés pour le run suivant.
- **Wait after last change** (`wait_after_last_change_seconds`) : minuterie relancée à chaque nouveau fichier ou commit ; on attend la **fin de la rafale** pour un seul run.
- Si les deux sont réglés : le minimum d'abord, puis l'attente après le dernier changement.
- Permissions file arrival : `READ` sur l'emplacement + **CAN MANAGE** sur le job.

### Concurrence et file d'attente
- **Max concurrent runs** (`max_concurrent_runs`) : **1 par défaut**, max 1 000 ; `0` = tous les nouveaux runs sautés.
- Limite atteinte et **queue désactivée** → le nouveau run est **Skipped**.
- **Queue activée** (défaut des jobs créés dans l'UI depuis avril 2024) → le run attend jusqu'à **48 h**. La file s'applique aussi aux limites de concurrence du workspace.
- Un job qui contient une **tâche pipeline** est limité à **1 run concurrent** (un pipeline = une mise à jour à la fois).
- Free Edition : **5 tâches de job concurrentes** par compte.

### Permissions du job et identité *Run as*
| Niveau (cumulatif) | Permet |
|---|---|
| **CAN VIEW** | Voir résultats, détails, historique et statut des runs |
| **CAN MANAGE RUN** | + **lancer** (*Run now*, avec d'autres paramètres) et **annuler** des runs |
| CAN EDIT (Beta) | + modifier réglages et tâches, sans changer le *Run as*, supprimer le job ni gérer les droits |
| **CAN MANAGE** | + modifier la définition, gérer les permissions, mettre en pause / reprendre le planning |
| **IS OWNER** | Propriétaire ; **identité *Run as* par défaut**. **Un groupe ne peut pas être owner** |
- ***Run as*** = l'identité sous laquelle le job s'exécute : ses droits UC, secrets et ACL de compute s'appliquent. Par défaut = le **créateur** (aussi owner).
- Production : mettre un **service principal** en *Run as*. Pour le choisir, il faut **CAN MANAGE** ou **IS OWNER** sur le job **et** le rôle **Service Principal User** sur ce SP (un admin workspace peut tout changer).
- Un **groupe de compte** peut être *Run as* si tu en es membre (ou as la permission *Assume*).

### Horaire ou piloté par les données ?
| Situation | Déclencheur |
|---|---|
| Fichiers à intervalles **imprévisibles**, pas de compute au repos, pas de runs à vide | **File arrival** |
| Fichiers par **rafales** | File arrival + **Wait after last change** |
| Job aval à lancer quand une table amont (autre équipe, autre job, pipeline) est à jour | **Table update** (`All` si plusieurs tables doivent être prêtes) |
| Rapport attendu à 7 h quoi qu'il arrive, source chargée à heure fixe connue | **Scheduled** |
| Latence de quelques secondes exigée en permanence | **Continuous** (ou pipeline continu) |
| Étapes du même flux | Dépendances **dans un seul job**, ou tâche **Run Job** |

Règle : **time-based** quand l'heure est le contrat (SLA, calendrier métier) ; **data-driven** quand c'est la **disponibilité de la donnée** qui compte, ou quand la dépendance est sur une table ou des fichiers produits ailleurs.

## Mind map
```mermaid
mindmap
  root((Lakeflow Jobs))
    Taches
      Notebook et script
      SQL sur warehouse pro
      Dashboard AI BI
      Pipeline compute propre
      Run Job max 3 niveaux
    Compute
      Serverless par defaut
      Job cluster partage
      All purpose dev seulement
    DAG
      Run if
        All succeeded par defaut
        All done pour menage
        Failed donne Excluded
      Upstream failed
      Feuilles fixent le statut
      Repair run
    Controle
      Retries en millisecondes
      Timeout tue Timed Out
      Warning notifie seulement
      If else compare chaines
      For each sans imbrication
      Task values 48 KiB
    Declencheurs
      Scheduled cron Quartz
      File arrival volume
      Table update any all
      Continuous un seul run
      Min 60 secondes
    Concurrence
      Max runs defaut 1
      Queue 48 heures
      Sinon Skipped
```

## Cheat codes
- **« Imprévisible → File arrival ».**
  Arrivées irrégulières, pas de compute au repos, pas de run à vide : jamais un cron toutes les 5 min.
- **« Rafale → Wait after last change ».** La minuterie repart à chaque fichier ; un seul run par lot.
- **« Table amont prête → Table update ; toutes prêtes → All ».**
- **« Heure fixe → Schedule ; Quartz = seconde en premier, `?` en jour du mois ou en jour de semaine ».** `0 0 6 ? * MON-FRI` = 6 h du lundi au vendredi.
- **« Timed Out → Timeout de la tâche ».**
  Jamais l'auto-termination du cluster ni les max concurrent runs. Et un Timed Out n'est pas relancé sans `retry_on_timeout`.
- **« Warning prévient, Timeout punit ».** Duration warning = notification ; timeout = tâche tuée.
- **« ADS » = All succeeded par Défaut ; All Done = Ménage.**
  Une tâche de nettoyage qui doit toujours tourner = `All done`.
- **« Condition ratée : Succès → Upstream failed ; Échec → Excluded ».**
  Les Run if orientés succès donnent *Upstream failed*, les orientés échec donnent *Excluded* (et Excluded compte comme réussi).
- **« Les feuilles décident ».** Une feuille rouge = Failed ; feuilles vertes mais des tâches rouges = *Succeeded with failures*.
- **« Repair = Relancer les Rouges ».** Tâches non réussies + leurs dépendantes, jamais une itération de For each seule.
- **« Égal = chaîne, plus grand = nombre ».** `==` compare des chaînes dans un If/else.
- **For each → `{{input}}` ; task values → `{{tasks.<t>.values.<k>}}` ; job param → `{{job.parameters.<p>}}`.**
- **« Le job gagne ».** Même clé en job parameter et en task parameter : le job parameter l'emporte.
- **« 1 – 48 – 1000 ».** Max concurrent runs = 1 par défaut, file d'attente 48 h, plafond 1 000.
- **« View voit, Manage Run lance, Manage gère, Owner exécute ».** Owner = *Run as* par défaut ; en prod, *Run as* = service principal.
- **« 25 / 10 / 50 / 10 000 / 60 ».** Table update : 25 tables (10 sans file events). File arrival sans file events : 50 jobs, 10 000 fichiers. Réglages de déclencheur : 60 s minimum.

## Pièges d'examen
- Planifier un cron « toutes les 5 min » pour des fichiers imprévisibles : coût et runs vides ; la bonne réponse est **file arrival**.
- Choisir **continuous** pour des arrivées rares : le compute tourne en permanence.
- Régler l'**auto-termination** du compute pour corriger un *Timed Out* : c'est le **timeout de la tâche** qu'il faut augmenter, avec de la marge.
- Confondre **duration warning** (notifie) et **timeout** (tue).
- Croire qu'un retry relance automatiquement une tâche en *Timed Out* : il faut `retry_on_timeout`.
- Croire qu'une tâche aval s'exécute après un échec amont avec la condition par défaut : elle passe en **Upstream failed**.
- Croire que `max_concurrent_runs` limite le parallélisme **des tâches** d'un run : il limite les **runs simultanés du job**. Pour paralléliser une boucle, c'est la **concurrency du For each**.
- Écrire `{{job.parameters.seuil}} == 10` avec une valeur `10.0` : c'est faux (comparaison de chaînes) ; utiliser `>=` / `<=` pour du numérique.
- Faire dépendre une tâche aval de la tâche **imbriquée** d'un For each : impossible, on dépend du For each.
- Relancer tout le job après l'échec d'une seule tâche au lieu de faire un **repair run**.
- Croire que le file arrival surveille n'importe quel chemin : il faut une **external location** ou un **volume** UC, sans wildcards.
- Attendre qu'un fichier **écrasé** sous le même nom relance le job : seuls les nouveaux fichiers déclenchent.
- Oublier les droits du *Run as* sur un trigger table update : sans `SELECT`, le trigger échoue et rien ne tourne.
- Voir des runs **Skipped** et augmenter le timeout : la cause est `max_concurrent_runs` atteint sans file d'attente.
- Mettre une notification d'échec **au niveau job** et s'étonner de ne rien recevoir pendant les retries : utiliser une notification de **tâche**.
- Donner **CAN MANAGE** à une équipe qui doit seulement lancer et annuler des runs : **CAN MANAGE RUN** suffit (moindre privilège).
- Rendre un **groupe** propriétaire du job : impossible ; un groupe peut au plus être *Run as*.
- Laisser un job de prod tourner sous l'utilisateur créateur : s'il quitte l'entreprise, le job casse → *Run as* = **service principal**.

## Lab guidé
**Durée : 45–60 min.** Faisable dans **Databricks Free Edition** (serverless, catalogue `workspace`, warehouse 2X-Small), sauf mention contraire.
Objectif : construire un job `jobs_lab_orders` : ingest → If/else → For each → SQL, avec retries et timeout ; puis le déclencher par file arrival, et lancer un second job par table update.

### Partie A — Préparer les données (5 min)
1. Crée un dossier workspace `jobs_lab` et un notebook `00_setup` (Python, serverless) :
```python
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.jobs_lab")
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.jobs_lab.landing")
dbutils.fs.mkdirs("/Volumes/workspace/jobs_lab/landing/orders/")
dbutils.fs.mkdirs("/Volumes/workspace/jobs_lab/landing/empty/")

import random, datetime
rows = ["order_id,country,amount"] + [
    f"{i},{random.choice(['FR','DE','ES','IT'])},{round(random.uniform(5, 500), 2)}"
    for i in range(1, 201)]
path = f"/Volumes/workspace/jobs_lab/landing/orders/orders_{datetime.datetime.now():%H%M%S}.csv"
with open(path, "w") as f:
    f.write("\n".join(rows))
print(path)
```
   ➜ *Observation : un fichier CSV de 200 lignes dans le volume (Catalog Explorer → workspace → jobs_lab → landing).*

### Partie B — Le code des tâches (10 min)
2. Notebook `01_ingest` :
```python
import time
dbutils.widgets.text("source_dir", "/Volumes/workspace/jobs_lab/landing/orders/")
dbutils.widgets.text("fail_first", "false")
dbutils.widgets.text("attempt", "1")
dbutils.widgets.text("sleep_seconds", "0")

if dbutils.widgets.get("fail_first") == "true" and int(dbutils.widgets.get("attempt")) == 1:
    raise Exception("Échec simulé sur la 1re tentative")
time.sleep(int(dbutils.widgets.get("sleep_seconds")))

src = dbutils.widgets.get("source_dir")
files = [f.path for f in dbutils.fs.ls(src) if f.path.endswith(".csv")]
if files:
    df = (spark.read.option("header", True)
          .schema("order_id INT, country STRING, amount DOUBLE").csv(files))
    df.write.mode("overwrite").saveAsTable("workspace.jobs_lab.bronze_orders")
    n = df.count()
    countries = sorted(r.country for r in df.select("country").distinct().collect())
else:
    n, countries = 0, []

dbutils.jobs.taskValues.set(key="row_count", value=n)
dbutils.jobs.taskValues.set(key="countries", value=countries)
print(n, countries)
```
3. Notebook `02_country` (tâche imbriquée du For each) :
```python
dbutils.widgets.text("country", "FR")
dbutils.widgets.text("bad_country", "none")
c = dbutils.widgets.get("country")
if c == dbutils.widgets.get("bad_country"):
    raise Exception(f"Échec simulé pour {c}")

spark.sql("""CREATE TABLE IF NOT EXISTS workspace.jobs_lab.silver_country_stats
             (country STRING, orders BIGINT, revenue DOUBLE)""")
spark.sql("DELETE FROM workspace.jobs_lab.silver_country_stats WHERE country = :c", args={"c": c})
spark.sql("""INSERT INTO workspace.jobs_lab.silver_country_stats
             SELECT country, count(*), round(sum(amount), 2)
             FROM workspace.jobs_lab.bronze_orders WHERE country = :c GROUP BY country""",
          args={"c": c})
```
4. Fichier SQL `03_summary.sql` (New → File) :
```sql
CREATE OR REPLACE TABLE workspace.jobs_lab.gold_country_summary AS
SELECT country, orders, revenue, current_timestamp() AS refreshed_at
FROM workspace.jobs_lab.silver_country_stats;
```
5. Notebook `04_no_data` : `print("Aucune ligne : rien à traiter")`.

### Partie C — Construire le job (15 min)
6. **Jobs & Pipelines → Create → Job**, nom `jobs_lab_orders`. Dans **Job details → Parameters**, ajoute les job parameters `source_dir` = `/Volumes/workspace/jobs_lab/landing/orders/`, `fail_first` = `false`, `bad_country` = `none`, `sleep_seconds` = `0`.
7. Tâche `ingest` : type **Notebook**, `01_ingest`, compute **Serverless**. Paramètre de tâche `attempt` = `{{task.execution_count}}`. Dans les réglages avancés : **Retries** = 2, intervalle 1 min, *retry on timeout* décoché ; **Timeout** = 120 s ; **Duration warning** = 60 s.
8. Tâche `has_rows` : type **If/else condition**, dépend de `ingest` : `{{tasks.ingest.values.row_count}}` `>` `0`.
9. Tâche `per_country` : type **For each**, dépend de `has_rows (true)`. Inputs : `{{tasks.ingest.values.countries}}`, Concurrency = 2. *Add a task to loop over* → Notebook `02_country`, serverless, paramètre `country` = `{{input}}`.
10. Tâche `summary` : type **SQL** → **File** → `03_summary.sql`, warehouse **Serverless Starter Warehouse**, dépend de `per_country`.
11. Tâche `no_data` : Notebook `04_no_data`, dépend de `has_rows (false)`.
12. **Run now**.
   ➜ *Observation : `ingest` vert, `has_rows` affiche l'évaluation (200 > 0 = true), `per_country` montre 4 itérations (FR, DE, ES, IT) dont 2 à la fois, `summary` vert, `no_data` en **Excluded**. Statut du run : Succeeded. Vérifie `SELECT * FROM workspace.jobs_lab.gold_country_summary`.*

### Partie D — Contrôle de flux et pannes (10 min)
13. **Branche false** : *Run now with different parameters* → `source_dir` = `/Volumes/workspace/jobs_lab/landing/empty/`.
   ➜ *`row_count` = 0, `no_data` tourne, `per_country` et `summary` passent en **Excluded**. Relève le statut du run (feuilles Excluded = comptées comme réussies).*
14. **Retry** : relance avec `fail_first` = `true`.
   ➜ *Tentative 1 en échec, attente ~1 min (« waiting for retry »), tentative 2 réussie (`attempt` = 2). Le run finit Succeeded.*
15. **Timeout** : relance avec `sleep_seconds` = `150`.
   ➜ *Warning à 60 s (événement de durée), puis `ingest` en **Timed Out** à 120 s, **sans retry** (retry on timeout décoché). Les tâches aval passent en **Upstream failed**.*
16. **Repair** : relance avec `bad_country` = `DE`.
   ➜ *L'itération DE échoue, donc `per_country` échoue et `summary` passe en Upstream failed ; run Failed.* Clique **Repair run**, mets `bad_country` = `none` dans la boîte de dialogue.
   ➜ *Seuls `per_country` (**toutes** ses itérations, pas seulement DE) et `summary` sont relancés ; `ingest` n'est pas refait.*
17. (Optionnel) Ajoute une tâche `audit` (notebook `print("audit")`) qui dépend de `summary` et `no_data` avec **Run if = All done**, et refais l'étape 16 : elle tourne même en cas d'échec.

### Partie E — Déclencheurs (15 min)
18. **File arrival** : *Schedules & Triggers → Add trigger → File arrival*, emplacement `/Volumes/workspace/jobs_lab/landing/orders/`, *Test connection*, réglages avancés : **Wait after last change** = 60 s, **Minimum time between triggers** = 60 s. Sauvegarde.
19. Relance la cellule de `00_setup` deux fois, à quelques secondes d'intervalle (2 nouveaux fichiers).
   ➜ *Après ~1–3 min, **un seul** run démarre (déclencheur `file_arrival`), qui lit les 3 fichiers. Réécrire un fichier existant sous le même nom ne déclencherait rien.*
   ⚠️ Disponibilité des triggers sur un volume managé du stockage par défaut de Free Edition : **à vérifier**. Si l'enregistrement échoue, refais cette partie dans un workspace Premium avec un volume externe.
20. **Table update** : crée un second job `jobs_lab_report` avec une tâche notebook `05_report` :
```python
dbutils.widgets.text("updated", "")
dbutils.widgets.text("version", "")
print("Tables mises à jour :", dbutils.widgets.get("updated"), "version :", dbutils.widgets.get("version"))
```
   Paramètres de tâche : `updated` = `{{job.trigger.table_update.updated_tables}}`, `version` = `{{job.trigger.table_update.version}}` (une seule table surveillée, donc sans nom de table). Trigger **Table update** sur `workspace.jobs_lab.gold_country_summary`, *Any table is updated*.
21. Lance `jobs_lab_orders` (manuellement ou en déposant un fichier).
   ➜ *Quand `summary` réécrit la table gold, `jobs_lab_report` démarre tout seul et affiche la table et la nouvelle version Delta.*
22. Remarque : sans la préversion *Multiple triggers*, un job n'a **qu'un** trigger. Pour passer `jobs_lab_orders` en planifié, remplace le file arrival par un *Scheduled* (`0 0 6 ? * MON-FRI`, Europe/Paris) et observe le prochain run prévu.

### Partie F — Lien avec la CI/CD et nettoyage (5 min)
23. Dans le menu ⋮ du job, ouvre l'affichage du job en code YAML (intitulé exact du menu à vérifier). Retrouve `condition_task`, `outcome: "true"`, `for_each_task.inputs`, `max_retries`, `min_retry_interval_millis`, `timeout_seconds`, `health`, `trigger.file_arrival.url`. En CLI : `databricks bundle generate job --existing-job-id <id>`.
24. **Pause** les triggers des deux jobs (ou supprime-les), puis `DROP SCHEMA workspace.jobs_lab CASCADE`.

## Questions d'entraînement

**Q1.** *(Contrôle de flux — retries)* A notebook task calls a partner REST API that occasionally returns transient 503 errors. The data engineer wants the task to be retried up to 3 times, waiting 5 minutes between attempts, while a run that exceeds the task's 30-minute timeout must not be retried. Which configuration meets these requirements?
- A. `max_retries: 3`, `min_retry_interval_millis: 300000`, leave `retry_on_timeout` at its default
- B. `max_concurrent_runs: 3` on the job and a job-level timeout of 30 minutes
- C. `max_retries: 3`, `min_retry_interval_millis: 300`, `retry_on_timeout: true`
- D. A downstream copy of the task with Run if set to `At least one failed`, repeated three times

<details><summary>Réponse</summary>

**A.** `max_retries` fixe le nombre de tentatives, l'intervalle est en **millisecondes** (5 min = 300 000), et `retry_on_timeout` vaut `false` par défaut : un Timed Out n'est pas relancé.
- B : `max_concurrent_runs` limite les runs simultanés du job, ce n'est pas un retry.
- C : 300 ms au lieu de 5 min, et `retry_on_timeout: true` relancerait les timeouts.
- D : bricolage fragile qui duplique la tâche ; le retry natif existe.
</details>

**Q2.** *(Contrôle de flux — branchement)* A `validate` notebook task computes the number of invalid records and stores it with `dbutils.jobs.taskValues.set(key="bad_records", value=n)`. A `quarantine` task must run only when invalid records exist; otherwise a `publish` task must run. What is the recommended design?
- A. Add an If/else condition task `{{tasks.validate.values.bad_records}} > 0`; make `quarantine` depend on its `true` outcome and `publish` on its `false` outcome
- B. Set Run if = `At least one failed` on `quarantine` and Run if = `All succeeded` on `publish`
- C. Split the job in two and chain them with a table update trigger on the quarantine table
- D. Use a For each task over `{{tasks.validate.values.bad_records}}`

<details><summary>Réponse</summary>

**A.** If/else compare une task value à un seuil ; les tâches aval choisissent la branche via `outcome` (`true` / `false`). L'opérateur `>` fait une comparaison numérique.
- B : Run if réagit au **succès/échec** des tâches, pas à une valeur métier ; `validate` réussit même s'il trouve des erreurs.
- C : complexité inutile, et la table de quarantaine n'est pas mise à jour quand il n'y a rien à mettre en quarantaine.
- D : For each attend un **tableau** à itérer, pas un nombre.
</details>

**Q3.** *(Contrôle de flux — If/else)* An If/else condition is configured as `{{job.parameters.min_version}} == 3`. A run is started with `min_version` set to `3.0`, and the `false` branch runs. Why?
- A. Job parameters cannot be used as If/else operands
- B. `==` performs a string comparison, so `"3.0"` is not equal to `"3"`
- C. The If/else task needs a task value, which must be set with `dbutils.jobs.taskValues.set`
- D. The If/else task evaluates before job parameters are resolved

<details><summary>Réponse</summary>

**B.** Dans une condition If/else, `==` et `!=` comparent des **chaînes** ; `>`, `>=`, `<`, `<=` comparent des nombres. Pour un test numérique, `>= 3` et `<= 3` (ou normaliser la valeur).
- A : les job parameters sont des opérandes valides (`{{job.parameters.<nom>}}`).
- C : constantes, job parameters, task parameters et task values sont tous acceptés.
- D : les références dynamiques sont résolues avant l'évaluation.
</details>

**Q4.** *(Contrôle de flux — boucle)* A `list_tables` task returns a list of 40 table names as a task value `tables`. Each table must be processed by the same notebook, at most 8 at a time, and a `report` task must start only after all tables are processed. What should the engineer configure?
- A. A For each task with inputs `{{tasks.list_tables.values.tables}}`, concurrency 8, a nested notebook task with parameter `table = {{input}}`, and `report` depending on the For each task
- B. Set `max_concurrent_runs` to 8 and call `run-now` 40 times from `list_tables`, with `report` depending on `list_tables`
- C. A For each task whose nested task is another For each task with concurrency 8
- D. A For each task with concurrency 8, and `report` depending directly on the nested notebook task

<details><summary>Réponse</summary>

**A.** For each itère sur la task value, `concurrency` limite le parallélisme des itérations, `{{input}}` passe l'élément courant, et l'aval attend la fin du For each.
- B : `max_concurrent_runs` concerne les runs du **job** ; `report` n'attendrait pas la fin des 40 runs.
- C : on ne peut pas imbriquer un For each dans un For each.
- D : une tâche aval ne peut pas dépendre directement de la tâche imbriquée.
</details>

**Q5.** *(DAG — Run if)* A job has `ingest_a` and `ingest_b` running in parallel. `merge` depends on both with Run if = `All succeeded`. `alert` depends on both with Run if = `At least one failed`. `cleanup` depends on `merge` and `alert` with Run if = `All done`. `ingest_b` fails after its retries. What is the outcome?
- A. `merge` is Upstream failed, `alert` runs, `cleanup` runs
- B. `merge` is Excluded, `alert` runs, `cleanup` is Upstream failed
- C. `merge` runs with the data from `ingest_a`, `alert` is Excluded, `cleanup` runs
- D. The whole run stops immediately; `merge`, `alert` and `cleanup` are all Canceled

<details><summary>Réponse</summary>

**A.** `All succeeded` non rempli → *Upstream failed* ; `At least one failed` rempli → `alert` tourne ; `All done` tourne dès que ses dépendances sont terminées, quel que soit leur résultat.
- B : *Excluded* concerne les conditions orientées échec non remplies ; et `All done` ne donne jamais Upstream failed.
- C : `All succeeded` exige le succès de **toutes** les dépendances.
- D : un échec de tâche n'annule pas le run ; les branches indépendantes continuent.
</details>

**Q6.** *(Types de tâches)* After a Lakeflow Declarative Pipeline refreshes the gold tables every morning, an AI/BI dashboard must be refreshed and a PDF snapshot emailed to executives. The team wants the simplest supported orchestration. What should they do?
- A. Add a pipeline task followed by a dashboard task with the executives as subscribers
- B. Add a notebook task that calls the dashboard REST API and sends the email with `smtplib`
- C. Add a SQL task of type Alert that targets the dashboard
- D. Schedule the dashboard independently at 08:00 and hope the pipeline has finished

<details><summary>Réponse</summary>

**A.** La tâche **Dashboard** rafraîchit un dashboard AI/BI publié et envoie un e-mail (PDF des pages choisies) aux abonnés ; la dépendance garantit l'ordre après la tâche **Pipeline**.
- B : fonctionne peut-être mais réinvente une fonction native, à maintenir.
- C : une alerte SQL évalue une condition sur une requête, elle ne rafraîchit pas un dashboard.
- D : un horaire découplé ne garantit pas que les données sont prêtes.
</details>

**Q7.** *(Déclencheurs — file arrival)* A partner drops CSV files into a Unity Catalog volume between 0 and 6 times per day at unpredictable times. Each delivery is a burst of about 30 files written within 2 minutes. The job must run once per delivery and must not consume compute between deliveries. Which trigger configuration is best?
- A. File arrival trigger on the volume path with Wait after last change set to 180 seconds
- B. Scheduled trigger with the Quartz expression `0 */5 * * * ?`
- C. Continuous job running Auto Loader
- D. File arrival trigger on `/Volumes/partner/raw/landing/*.csv`

<details><summary>Réponse</summary>

**A.** File arrival démarre un run seulement quand de nouveaux fichiers arrivent ; *Wait after last change* attend la fin de la rafale pour n'en faire qu'**un** run.
- B : runs toutes les 5 min, la plupart à vide, et une rafale peut être coupée en deux.
- C : compute permanent pour quelques livraisons par jour.
- D : les wildcards sont interdits dans le chemin d'un file arrival ; et sans *wait after last change*, une rafale peut lancer plusieurs runs.
</details>

**Q8.** *(Déclencheurs — table update)* A reporting job must run only after both `sales.silver.orders` and `sales.silver.customers` have been refreshed. These tables are maintained by other teams' pipelines whose completion times vary by several hours. What should the engineer configure?
- A. A table update trigger on both tables with the condition "All tables are updated"
- B. A table update trigger on both tables with the condition "Any table is updated"
- C. A scheduled trigger at the latest observed completion time plus one hour
- D. A file arrival trigger on the storage location of the two tables

<details><summary>Réponse</summary>

**A.** Table update avec *All* attend que **toutes** les tables surveillées aient été mises à jour ; c'est un déclencheur piloté par la donnée, adapté aux dépendances inter-équipes. Le *Run as* doit avoir `SELECT`, `USE SCHEMA`, `USE CATALOG`.
- B : partirait dès la première table, avec des données incohérentes.
- C : retard inutile les bons jours, données incomplètes les mauvais jours.
- D : un file arrival ne doit pas pointer sur l'emplacement de tables, et il ne comprend pas les commits Delta.
</details>

**Q9.** *(Choix du déclencheur — horaire)* A regulatory report must be produced at 06:00 Paris time every business day. Its source is loaded by a nightly batch that reliably finishes before 04:00. Which configuration is most appropriate?
- A. Scheduled trigger `0 0 6 ? * MON-FRI` with time zone `Europe/Paris`
- B. File arrival trigger on the nightly batch's landing folder
- C. Scheduled trigger `0 0 6 ? * MON-FRI` in UTC
- D. Continuous trigger with a condition that checks the clock

<details><summary>Réponse</summary>

**A.** L'heure est le contrat et la donnée est prête bien avant : un déclencheur **time-based** suffit. Le cron Quartz (secondes en premier, `?` pour le jour du mois) avec le fuseau `Europe/Paris` gère l'heure d'été.
- B : lancerait le rapport vers 4 h, pas à l'heure exigée.
- C : 6 h UTC = 7 h ou 8 h à Paris selon la saison.
- D : compute permanent pour un traitement quotidien.
</details>

**Q10.** *(Planification — concurrence)* An hourly scheduled job occasionally takes 75 minutes. On those days, the next scheduled run appears as **Skipped**. The team wants that run to start automatically as soon as the current one finishes, without overlapping runs. What should they change?
- A. Enable queueing on the job and keep maximum concurrent runs at 1
- B. Set maximum concurrent runs to 2
- C. Set the job timeout to 60 minutes
- D. Switch the job to a continuous trigger

<details><summary>Réponse</summary>

**A.** Avec `max_concurrent_runs` = 1 et la file d'attente désactivée, un run qui arrive pendant un run actif est **Skipped**. Avec la **queue**, il attend (jusqu'à 48 h) puis démarre dès que le run en cours se termine.
- B : autorise le chevauchement que l'équipe veut éviter (risque de conflits d'écriture).
- C : tuerait le run long (*Timed Out*) au lieu de le laisser finir.
- D : change la sémantique (runs enchaînés en permanence), plus de rythme horaire.
</details>

## Auto-test
1. Une tâche est en *Timed Out* après 45 min alors qu'elle a besoin de 60 min. Que modifier ?
<details><summary>Réponse</summary>

Le **timeout de la tâche** (`timeout_seconds`) : le passer au-dessus de 60 min avec de la marge, par exemple 90 min. Si tu veux juste être prévenu d'une lenteur, ajoute un **duration warning**.
</details>

2. Une tâche d'envoi de rapport d'erreur ne doit tourner que si une tâche amont échoue. Quelle condition Run if ?
<details><summary>Réponse</summary>

`At least one failed` (ou `All failed`). Si la condition n'est pas remplie, la tâche passe en *Excluded*, ce qui compte comme réussi pour l'aval.
</details>

3. Comment traiter une liste de 30 pays avec la même logique, 5 à la fois ?
<details><summary>Réponse</summary>

Une tâche **For each** avec la liste en input (statique, task value ou job parameter), `concurrency` = 5, et `{{input}}` comme paramètre de la tâche imbriquée. L'aval dépend du For each, pas de la tâche imbriquée.
</details>

4. Un job doit démarrer dès que la table `main.silver.orders`, alimentée par une autre équipe, est mise à jour. Quel déclencheur ?
<details><summary>Réponse</summary>

**Table update** sur cette table. Le principal *Run as* doit avoir `SELECT`, `USE SCHEMA` et `USE CATALOG`, sinon le trigger échoue sans lancer de run.
</details>

5. Des fichiers arrivent par rafales de 20 en quelques secondes. Comment ne lancer qu'un seul run par rafale ?
<details><summary>Réponse</summary>

Un déclencheur **file arrival** avec **Wait after last change** (60 s minimum, par exemple 120 s), et éventuellement **Minimum time between triggers**.
</details>

## Sources
- https://docs.databricks.com/aws/en/jobs/configure-task — types de tâches, retries, timeout, warning, tâches désactivées
- https://docs.databricks.com/aws/en/jobs/run-if — conditions Run if, Upstream failed, Excluded
- https://docs.databricks.com/aws/en/jobs/privileges — niveaux CAN VIEW / CAN MANAGE RUN / CAN EDIT / CAN MANAGE / IS OWNER, Run as, Service Principal User
- https://docs.databricks.com/aws/en/jobs/conditional-tasks — vue d'ensemble du contrôle de flux
- https://docs.databricks.com/aws/en/jobs/if-else — opérateurs, comparaison chaîne/nombre, outcomes
- https://learn.microsoft.com/en-us/azure/databricks/jobs/for-each — For each : inputs, concurrence, limites, imbrication
- https://docs.databricks.com/aws/en/jobs/task-values — `taskValues.set/get`, 48 KiB, valeurs des itérations
- https://docs.databricks.com/aws/en/jobs/dynamic-value-references — références dynamiques, syntaxes dépréciées
- https://docs.databricks.com/aws/en/jobs/parameters — job vs task parameters
- https://docs.databricks.com/aws/en/jobs/job-parameters — priorité du job parameter, pushdown
- https://docs.databricks.com/aws/en/jobs/configure-job — max concurrent runs, queue 48 h, performance mode serverless
- https://docs.databricks.com/aws/en/jobs/scheduled — schedule simple/advanced, Quartz, fuseau, 10 s minimum
- https://docs.databricks.com/aws/en/jobs/file-arrival-triggers — file arrival : emplacements, limites, réglages, permissions
- https://docs.databricks.com/aws/en/jobs/trigger-table-update — table update : objets, 25/10 tables, Any/All, permissions
- https://docs.databricks.com/aws/en/jobs/continuous — jobs continus
- https://docs.databricks.com/aws/en/jobs/sql — tâche SQL (query, alert, file), warehouse serverless ou pro
- https://docs.databricks.com/aws/en/jobs/dashboard — tâche dashboard AI/BI
- https://docs.databricks.com/aws/en/jobs/pipeline — tâche pipeline, concurrence
- https://docs.databricks.com/aws/en/jobs/run-job — tâche Run Job, 3 niveaux max
- https://docs.databricks.com/aws/en/jobs/notifications — notifications, system destinations, mute
- https://docs.databricks.com/aws/en/jobs/monitor — statuts de run, rétention 60 jours
- https://docs.databricks.com/aws/en/jobs/repair-job-failures — repair run, pas d'itération isolée
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations — limites Free Edition (5 tâches concurrentes, serverless)
- https://github.com/databricks/cli/blob/main/bundle/schema/jsonschema.json — schéma bundle/Jobs : noms de champs et enums vérifiés
