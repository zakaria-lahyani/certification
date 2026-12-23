# 4. Working with Lakeflow Jobs — 16 %
> Databricks DE Associate · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-04)

## Le principe
- **En une phrase :** un job est un DAG de tâches : la tâche dit quoi exécuter et où, le DAG dans quel ordre, le trigger quand démarrer.
- **L'image à retenir :** une chaîne de montage. Les postes sont les tâches, le tapis qui les relie est le DAG (Run if), la sonnette qui lance la chaîne est le trigger (horloge, livraison de colis, table prête), et le chef d'atelier gère les pannes (retries, timeout, alertes).
- **La question à se poser à l'examen :** qu'est-ce qui doit faire partir ce traitement : l'heure, l'arrivée de la donnée, ou l'issue de la tâche d'avant ? Et en cas de souci, faut-il relancer, prévenir ou arrêter ?

### Arbre de décision
Choisir le déclencheur, dans cet ordre :
1. Si **l'heure est le contrat** (rapport à 6 h, calendrier métier) → **Scheduled** avec le fuseau métier (l'heure prime sur la donnée).
2. Si un rythme **absolu** sans effet heure d'été est demandé → Scheduled en **UTC** (pas de saut au changement d'heure).
3. Si une latence de **quelques secondes en permanence** est exigée → **Continuous** (un run toujours actif, compute permanent).
4. Si des **fichiers** arrivent à des heures **imprévisibles** → **File arrival** (pas de run à vide, pas de compute au repos).
5. Si ces fichiers arrivent **en rafale** → ajouter **Wait after last change** (un seul run par lot).
6. Si on veut **au plus un run par intervalle** → ajouter **Minimum time between triggers** (refroidissement).
7. Si on attend qu'une **table UC** (autre équipe, pipeline) soit mise à jour → **Table update** (la donnée prête déclenche).
8. Si **plusieurs tables** doivent **toutes** être prêtes → Table update en **All** (Any partirait trop tôt).
9. Si ce sont des **étapes du même flux** → dépendances dans **un seul job**, ou tâche **Run Job** (pas de trigger).
10. Si le lancement se fait **à la demande** → aucun trigger : **Run now**, API, CLI (le job attend).

Détail et tableaux de comparaison : [Les déclencheurs](04-lakeflow-jobs/05-declencheurs.md#tableaux-de-comparaison--de-décision).

Choisir le contrôle de flux, une fois le job lancé :

| L'énoncé dit… | Réponse |
|---|---|
| Échec transitoire (réseau, API), relancer quelques fois en espaçant | **Retries** : `max_retries` (défaut 0, `-1` infini) + `min_retry_interval_millis` (en **ms**) |
| Une tâche bloquée ne doit pas tourner indéfiniment | **`timeout_seconds`** (défaut 0 = aucun) → *Timed Out* ; relancé seulement avec **`retry_on_timeout: true`** |
| Être prévenu d'une lenteur **sans arrêter** la tâche | **Duration warning** (seuil de durée attendue + notification) |
| Choisir une branche selon un résultat calculé en amont | **If/else** sur une **task value** (`{{tasks.<tâche>.values.<clé>}}`) |
| Répéter la même tâche sur une liste (pays, fichiers, tables) | **For each** + **`concurrency`** (défaut 1, 100 max) pour les itérations en parallèle |
| Ménage qui doit tourner quelle que soit l'issue | Run if **All done** |
| Alerte ou rollback seulement en cas d'échec | Run if **At least one failed** |
| Relancer seulement ce qui a échoué, sans refaire ce qui a réussi | **Repair run** (tâches non réussies et leurs dépendantes) |

Détail : [Le contrôle de flux](04-lakeflow-jobs/04-controle-de-flux.md) et [Le DAG et les dépendances](04-lakeflow-jobs/03-dag-et-dependances.md).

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
- **Repair run** = relance des tâches **non réussies** (échouées, annulées, ou sautées à cause d'un échec amont) et de leurs dépendantes, depuis le début de chaque tâche, avec les réglages **actuels** ([fiche 03](04-lakeflow-jobs/03-dag-et-dependances.md#repair-run)).
- **Trigger** = ce qui lance un run : **schedule**, **file arrival**, **table update**, **continuous**. Sans trigger, le job ne part que par *Run now*, l'API ou une tâche Run Job.

### Les tâches : quoi exécuter ([fiche 01](04-lakeflow-jobs/01-taches.md))

| Type (champ API) | À retenir |
|---|---|
| **Notebook** (`notebook_task`) | Paramètres = widgets (`dbutils.widgets.get`) ; notebook du workspace ou d'un dépôt Git |
| **Python script / wheel** (`spark_python_task`, `python_wheel_task`) | Paramètres en arguments ; sur serverless, `environment_key` obligatoire |
| **SQL** (`sql_task`) : query, file, alert | Exige un warehouse **serverless ou pro** |
| **Dashboard** (`dashboard_task`) | Rafraîchit un dashboard AI/BI **publié** et l'envoie par e-mail (PDF de 15 pages max, données de 5 widgets max) |
| **Pipeline** (`pipeline_task`) | Garde **son propre compute** ; job planifié = une mise à jour puis arrêt, job continu = pipeline continu |
| **Run Job** (`run_job_task`) | Lance un autre job, job parameters transmis ; pas de cycle, **3 niveaux** max |
| **dbt**, **JAR**, Spark Submit | dbt : warehouse serverless ou pro, 10 commandes max ; Spark Submit = legacy |
| **If/else**, **For each** | Contrôle de flux (plus bas) ; If/else n'a pas de compute |

Les autres types (Power BI, Clean Room, AI Function, Genie Code…) sortent du périmètre de l'Associate.

### Le compute : où exécuter ([fiche 02](04-lakeflow-jobs/02-compute-des-jobs.md))
- **Serverless jobs** = défaut recommandé : rien à configurer ; mode **performance optimized** (défaut) ou **standard** (moins cher, démarre en quelques minutes) ; retries auto-optimisés.
- **Job cluster** (jobs compute) quand il faut du contrôle (type de VM, Spark conf, init scripts) : créé pour le run, détruit à la fin, DBU moins cher. **Partagé** entre tâches du même run via `job_cluster_key`, avec les librairies déclarées **dans chaque tâche**.
- **All-purpose** (`existing_cluster_id`) : dev et debug seulement (plus cher, partagé avec des humains). **SQL warehouse** serverless ou pro : tâches SQL, Dashboard, dbt, alertes.

### Le DAG : dans quel ordre ([fiche 03](04-lakeflow-jobs/03-dag-et-dependances.md))
`depends_on: [{task_key: …}]` ; les tâches sans dépendance entre elles tournent **en parallèle**. La condition **Run if** se règle sur la tâche **aval** :

| Run if (UI) | Valeur API | La tâche s'exécute si… | Sinon |
|---|---|---|---|
| **All succeeded** (défaut) | `ALL_SUCCESS` | toutes les dépendances ont tourné et réussi | **Upstream failed** |
| At least one succeeded | `AT_LEAST_ONE_SUCCESS` | au moins une a réussi | Upstream failed |
| None failed | `NONE_FAILED` | aucune n'a échoué **et** au moins une a tourné | Upstream failed |
| **All done** | `ALL_DONE` | toutes sont terminées, quel que soit le résultat | — (tourne toujours) |
| At least one failed | `AT_LEAST_ONE_FAILED` | au moins une a échoué | **Excluded** |
| All failed | `ALL_FAILED` | toutes ont échoué | **Excluded** |

- **Excluded** compte comme **réussi** pour l'aval ; *Upstream failed* et *Upstream canceled* comptent comme des **échecs**. Si **toutes** les dépendances sont Excluded, la tâche l'est aussi (cascade).
- Annuler un run se propage en aval, mais les tâches de gestion d'échec (`All done`, `At least one failed`…) tournent quand même. Une tâche **désactivée** est sautée en gardant sa config ; un If/else ou un For each dont la tâche source est désactivée **échoue**.
- Le statut du **run** vient des **feuilles** : une feuille en échec → **Failed** ; feuilles vertes mais d'autres tâches rouges → **Succeeded with failures** (un succès pour les notifications) ; **Skipped** = run jamais démarré (concurrence) ; sinon Timed Out ou Canceled.
- Patrons : nettoyage ou audit en `All done` ; alerte ou rollback en `At least one failed` ; fan-in tolérant en `At least one succeeded` ou `None failed`.

### Le contrôle de flux : quand ça casse ([fiche 04](04-lakeflow-jobs/04-controle-de-flux.md))

| Besoin | Réglage | À retenir |
|---|---|---|
| Erreur passagère | `max_retries` (0 par défaut, `-1` = infini) + `min_retry_interval_millis` | Intervalle en **millisecondes**, mesuré depuis le **début** de la tentative échouée |
| Tâche bloquée | `timeout_seconds` (`0` = aucun) → **Timed Out** | S'applique à **chaque** tentative ; pas de retry sans `retry_on_timeout: true` |
| Être prévenu d'une lenteur | **Duration warning** (`health.rules`, `RUN_DURATION_SECONDS`) | **Notifie sans tuer** |
| Alerte à chaque échec de tâche | Notification **de tâche** (option *Mute until the last retry*) | Une notification **job** ne part pas à chaque retry |

- Timeout, warning et notifications existent aussi **au niveau job** (le timeout job couvre le run entier). Seuils *streaming backlog* : Public Preview, pas pour les tâches pipeline.
- Notifications : Start, Success, Failure, Duration warning, Streaming backlog ; par e-mail ou via des **system destinations** (Slack, Teams, PagerDuty, webhook) créées par un **admin**, 3 max par type d'événement. Silences du job : *skipped runs*, *canceled runs*.
- Serverless : retries **auto-optimisés** par défaut. Job continu : backoff exponentiel du job entier.

### Paramètres et valeurs : quoi transmettre ([fiches 01](04-lakeflow-jobs/01-taches.md#paramètres--job-tâche-override) et [04](04-lakeflow-jobs/04-controle-de-flux.md#task-values))

| Valeur à transmettre | Mécanisme | Comment la lire |
|---|---|---|
| Configuration connue avant le run | **Job parameter** (l'emporte sur un task parameter de même clé) | Poussé aux tâches clé-valeur (widgets) ; ailleurs `{{job.parameters.<nom>}}` |
| Réglage propre à une tâche | Task parameter | Widget, argument |
| Résultat calculé par une tâche amont | **Task value** : `dbutils.jobs.taskValues.set(key=…, value=…)` (JSON, **48 KiB** max) | `{{tasks.<tâche>.values.<clé>}}` ou `taskValues.get(taskKey=…, key=…, debugValue=…)` |
| Métadonnée du run | Référence dynamique | `{{job.run_id}}`, `{{job.trigger.type}}`, `{{task.execution_count}}`… |

- Tâches à paramètres en **tableau JSON** (Python script…) : les job parameters ne sont **pas** poussés, il faut `{{job.parameters.x}}`.
- Un paramètre par défaut n'est **pas** une sécurité : `CAN MANAGE RUN` suffit pour le surcharger.
- Autres références utiles : `{{input}}` (For each), `{{tasks.<t>.output.rows}}` (lignes SQL, 1 000 lignes et 48 KB max), `{{job.trigger.file_arrival.location}}`, `{{job.trigger.table_update.updated_tables}}`. Heures en UTC.
- Syntaxes **dépréciées** : `{{job_id}}`, `{{run_id}}`, `{{task_key}}`, `{{start_date}}`, `{{parent_run_id}}`, `{{task_retry_count}}`.

### If/else et For each : aiguiller et boucler ([fiche 04](04-lakeflow-jobs/04-controle-de-flux.md#ifelse-condition))
- **If/else** (`condition_task` : `left`, `op`, `right`) : sans compute, sans retries ni notifications. ⚠️ `==` et `!=` comparent des **chaînes** (`12.0 == 12` → faux) ; `>`, `>=`, `<`, `<=` comparent des **nombres**.
- L'aval choisit sa branche : `depends_on: [{task_key: has_rows, outcome: "true"}]` ; la branche non prise passe en **Excluded**.
- **For each** (`for_each_task`) : `inputs` (tableau statique, task value ou job parameter), `concurrency` (défaut **1**), une tâche imbriquée qui lit `{{input}}` ou `{{input.<clé>}}`.
- Pas de For each dans un For each ; l'aval dépend du **For each**, jamais de la tâche imbriquée, et lit les task values des itérations comme **une liste** ordonnée. ⚠️ Pas de repair d'une itération isolée.
- Limites des inputs : 5 000 caractères en statique, 48 KB par task value, 10 000 caractères par job parameter ; au-delà, passer le chemin d'un fichier de config.

### Les déclencheurs : quand démarrer ([fiche 05](04-lakeflow-jobs/05-declencheurs.md))

| Déclencheur | Lance un run quand… | À retenir |
|---|---|---|
| **Scheduled** | une heure arrive : intervalle *simple* ou cron **Quartz** + **fuseau** | 10 s minimum entre deux runs ; quelques minutes de retard possibles ; **Pause** possible |
| **File arrival** | de **nouveaux fichiers** arrivent dans un **volume** ou une **external location** UC | Récursif, **sans wildcard**, vérifié environ chaque minute, sans coût Databricks ; un fichier réécrit ne compte pas |
| **Table update** | des tables UC sont modifiées : **Any** (`ANY_UPDATED`) ou **All** (`ALL_UPDATED`) | Tables Delta/Iceberg, MV, ST, vues ; le *Run as* a besoin de `SELECT` + `USE CATALOG` + `USE SCHEMA`, sinon échec silencieux |
| **Continuous** | le run précédent se termine (relance en moins de 60 s) | **Un seul** run à la fois, backoff exponentiel, compute permanent |

- Limites : file arrival sans **file events** = 10 000 fichiers par emplacement et 50 jobs par workspace ; table update = 25 tables par trigger, 10 sans file events.
- Réglages avancés de file arrival et table update, chacun **≥ 60 s** : **Minimum time between triggers** (refroidissement) et **Wait after last change** (attendre la fin de la rafale). Les deux réglés : le minimum d'abord, puis l'attente.
- Permissions file arrival : `READ` sur l'emplacement + **CAN MANAGE** sur le job.
- **Un trigger par job** ; la préversion *Multiple triggers* en autorise 5, jamais avec Continuous.

### Concurrence et permissions ([fiche 06](04-lakeflow-jobs/06-concurrence.md))
- **Max concurrent runs** : **1 par défaut** (1 000 max, `0` = tout nouveau run sauté). Limite atteinte : **queue** désactivée → run **Skipped** ; queue activée (défaut des jobs créés dans l'UI depuis avril 2024) → le run attend jusqu'à **48 h**.
- Un job qui contient une **tâche pipeline** est limité à **1 run concurrent**. Free Edition : 5 tâches de job concurrentes par compte.
- Permissions **cumulatives** : **CAN VIEW** (voir) < **CAN MANAGE RUN** (+ lancer, annuler) < CAN EDIT, Beta (+ modifier les tâches, sans *Run as* ni droits) < **CAN MANAGE** (+ définition, permissions, pause) < **IS OWNER** (*Run as* par défaut ; **jamais un groupe**).
- ***Run as*** = l'identité dont les droits UC, secrets et computes s'appliquent ; par défaut le créateur. En production, un **service principal** : il faut **CAN MANAGE** ou **IS OWNER** sur le job **et** le rôle **Service Principal User** sur le SP. Un groupe de compte peut être *Run as* si tu en es membre.

## Mind map
```mermaid
mindmap
  root((Lakeflow Jobs))
    Taches
      Notebook lit les widgets
      SQL sur warehouse pro ou serverless
      Dashboard envoye en PDF
      Pipeline garde son compute
      Run Job sur trois niveaux max
    Compute
      Serverless par defaut
      Mode standard moins cher
      Job cluster partage dans un run
      All purpose pour le dev
      Warehouse pour SQL et dbt
    DAG
      Run if defaut All succeeded
      All done pour le menage
      Condition d echec ratee Excluded
      Feuilles fixent le statut
      Repair relance les rouges
    Controle
      Retries en millisecondes
      Timeout tue la tache
      Warning previent seulement
      If else egal compare des chaines
      For each jamais imbrique
      Task values limitees a 48 KiB
    Declencheurs
      Scheduled cron Quartz et fuseau
      File arrival sans wildcard
      Table update Any ou All
      Continuous un seul run actif
      Attente mini 60 secondes
    Concurrence
      Max runs un par defaut
      Queue attend 48 heures
      Sans queue run Skipped
      Run as service principal
      Owner jamais un groupe
```

## Cheat codes
- **« L'horloge, la boîte aux lettres, la sonnette, le moteur ».**
  Scheduled = horloge (l'heure), File arrival = boîte aux lettres (un colis arrive), Table update = sonnette de la table (une table change), Continuous = moteur qui ne s'arrête jamais (compute permanent).
- **« La boîte aux lettres attend que le facteur ait fini ».**
  Fichiers en rafale → *Wait after last change* : la minuterie repart à chaque fichier, un seul run quand la tournée est finie.
- **« Warning prévient, Timeout punit ».**
  Duration warning = notification, la tâche continue ; timeout = tâche tuée en *Timed Out*, non relancée sans `retry_on_timeout`.
- **« Raté côté succès : Upstream failed ; raté côté échec : Excluded ».**
  Une condition Run if orientée succès non remplie donne *Upstream failed* (un échec) ; orientée échec, elle donne *Excluded* (compté comme réussi).
- **« Les feuilles décident ».**
  Une feuille rouge = run *Failed* ; feuilles vertes mais tâches rouges ailleurs = *Succeeded with failures*.
- **« Repair Relance les Rouges ».**
  Le repair reprend les tâches non réussies et leurs dépendantes, du début, avec les réglages actuels ; jamais une itération de For each seule.
- **« Égal compare des mots, plus grand compare des nombres ».**
  Dans un If/else, `==` et `!=` comparent des chaînes (`12.0 == 12` est faux) ; `>`, `>=`, `<`, `<=` comparent des nombres.
- **« View voit, Manage Run lance, Manage gère, Owner exécute ».**
  Chaque niveau ajoute un pouvoir ; l'owner est le *Run as* par défaut, et en prod le *Run as* est un service principal.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| **60 jours** | Historique des runs dans l'UI | Au-delà : tables `system.lakeflow`, **395 jours** |
| **3 niveaux** | Imbrication max de tâches Run Job | Pas de cycle non plus |
| **15 pages / 5 widgets** | PDF et données joints par une tâche Dashboard | |
| **10** | Commandes max d'une tâche dbt | |
| **0 / -1** | `max_retries` : défaut (pas de retry) / infini | |
| **300 000** | 5 min dans `min_retry_interval_millis` | Le champ est en **millisecondes** |
| **0** | `timeout_seconds` par défaut = aucun timeout | |
| **3** | System destinations max par type d'événement | |
| **48 KiB** | Taille max d'une task value (JSON) | Même ordre que la sortie SQL : 1 000 lignes, 48 KB |
| **1 / 100** | `concurrency` d'un For each : défaut / max API | |
| **5 000 / 10 000** | Caractères max des inputs For each : statique / job parameter | |
| **1 / 1 000 / 0** | `max_concurrent_runs` : défaut / max / tout nouveau run sauté | |
| **48 h** | Attente max d'un run dans la file d'attente | Défaut des jobs UI depuis avril 2024 |
| **10 s** | Intervalle minimal entre deux runs planifiés | |
| **≈ 1 min** | Fréquence de vérification du file arrival | |
| **10 000 / 50** | File arrival sans file events : fichiers par emplacement / jobs par workspace | |
| **25 / 10** | Tables par trigger table update : max / sans file events | |
| **≥ 60 s** | *Minimum time between triggers* et *Wait after last change* | Une minute, comme la vérification du file arrival |
| **< 60 s** | Délai de relance d'un job continu | |
| **5** | Triggers max par job (préversion *Multiple triggers*) | Jamais avec Continuous |
| **25** | Tags max par job | |
| **5** | Tâches de job concurrentes en Free Edition | |
| **4 à 6 min** | Démarrage typique du serverless en mode standard | |

## Pièges d'examen
- Planifier un cron « toutes les 5 min » pour des fichiers imprévisibles : coût et runs vides ; la bonne réponse est **file arrival**.
- Choisir **continuous** pour des arrivées rares : le compute tourne en permanence.
- Écrire un cron Unix à 5 champs (`0 6 * * 1-5`) : le cron **Quartz** commence par les **secondes** et exige `?` en jour du mois ou en jour de semaine (`0 0 6 ? * MON-FRI`).
- Régler l'**auto-termination** du compute pour corriger un *Timed Out* : c'est le **timeout de la tâche** qu'il faut augmenter, avec de la marge.
- Confondre **duration warning** (notifie) et **timeout** (tue).
- Croire qu'un retry relance automatiquement une tâche en *Timed Out* : il faut `retry_on_timeout`.
- Croire qu'une tâche aval s'exécute après un échec amont avec la condition par défaut : elle passe en **Upstream failed**. Une tâche de nettoyage qui doit toujours tourner se met en **All done**.
- Croire que `max_concurrent_runs` limite le parallélisme **des tâches** d'un run : il limite les **runs simultanés du job**. Pour paralléliser une boucle, c'est la **concurrency du For each**.
- Écrire `{{job.parameters.seuil}} == 10` avec une valeur `10.0` : c'est faux (comparaison de chaînes) ; utiliser `>=` / `<=` pour du numérique.
- Faire dépendre une tâche aval de la tâche **imbriquée** d'un For each : impossible, on dépend du For each.
- Croire qu'un task parameter l'emporte sur un job parameter de même clé : c'est le **job parameter** qui gagne.
- Relancer tout le job après l'échec d'une seule tâche au lieu de faire un **repair run**.
- Croire que le file arrival surveille n'importe quel chemin : il faut une **external location** ou un **volume** UC, sans wildcards.
- Attendre qu'un fichier **écrasé** sous le même nom relance le job : seuls les nouveaux fichiers déclenchent.
- Régler *Wait after last change* à 30 s : le minimum est **60 s**.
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
   ⚠️ La page des limites de Free Edition ne documente pas les triggers. Si l'enregistrement du trigger échoue sur le volume du stockage par défaut, refais cette partie dans un workspace Premium avec un volume externe.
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
23. Dans le menu ⋮ à gauche de **Run now**, clique **Switch to code version (YAML)**. Retrouve `condition_task`, `outcome: "true"`, `for_each_task.inputs`, `max_retries`, `min_retry_interval_millis`, `timeout_seconds`, `health`, `trigger.file_arrival.url`. En CLI : `databricks bundle generate job --existing-job-id <id>`.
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
- https://docs.databricks.com/aws/en/jobs/configure-job — max concurrent runs, queue 48 h, performance mode serverless, *Switch to code version (YAML)*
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
- https://github.com/databricks/cli/blob/main/bundle/schema/jsonschema.json — schéma bundle/Jobs : noms de champs, enums, minimum de 60 s des réglages de trigger
