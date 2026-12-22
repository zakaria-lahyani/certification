# Run, stop, repair, restart : agir sur les jobs et le compute — DP-750
> Fiche détaillée du sujet « Dépannage des runs » de [06 — Supervision, dépannage et optimisation](../06-supervision-optimisation.md). Objectif(s) officiel(s) : **Troubleshoot and repair issues in Lakeflow Jobs, including repair, restart, stop, and run functions** et **Troubleshoot and repair issues in Apache Spark jobs and notebooks, including performance tuning, resolving resource bottlenecks, and cluster restart**.

## L'essentiel en 5 lignes
- Principe : on lit d'abord la cause (matrix view, *Task run details*, event log du compute), puis on choisit le geste le plus petit qui la corrige.
- **Run now** relance tout ; **Repair run** ne relance que les tâches non réussies et leurs dépendantes ; **Cancel** arrête ; **Restart run** relance un job continu.
- **Restart** d'un compute : même `cluster_id`, librairies réinstallées, notebooks rattachés, état Spark et cache perdus, image mise à jour.
- Côté Azure, ADF relance son pipeline (**Rerun from failed activity**) sans connaître le repair Databricks : chaque outil répare son propre niveau.
- Goulot de ressources : on redimensionne ou on corrige le code selon le symptôme ; un restart ne règle qu'un état corrompu ou une configuration à appliquer.

## Lire la cause avant d'agir
1. **Jobs & Pipelines** → le job → onglet **Runs**. La **matrix view** montre chaque tâche de chaque run. Une tâche peut être en échec ou **skipped** à cause d'une dépendance.
2. Survoler la tâche (dates, statut, durée, détails du cluster, parfois l'erreur), puis cliquer : la page **Task run details** affiche la sortie, l'erreur et les métadonnées.
3. Selon la cause :
   - **configuration de la tâche** : **Edit task**, corriger, **Save task** ;
   - **ressources** (instances insuffisantes) : **Configure** le compute du job (workers, type de VM), **Swap** vers un autre compute, ou demander une hausse de **quota** Azure ;
   - **concurrence max atteinte** : attendre, ou **Edit concurrent runs** ;
   - **source externe indisponible** : attendre son retour, puis réparer.
4. Pour une erreur de compute (démarrage, nœuds perdus), ouvrir l'**Event log** du compute (60 jours) et les **Driver logs** (stdout, stderr, log4j).
5. **Genie Code** propose **Diagnose Error** sur un job en échec.

- Par défaut, seuls les utilisateurs **CAN MANAGE** lisent les driver logs d'un compute (les secrets n'y sont pas masqués). Pour les ouvrir aux CAN ATTACH TO et CAN RESTART : `spark.databricks.acl.needAdminPermissionToViewLogs false`.

## Les quatre gestes sur un job

| Geste | Ce qu'il fait | UI | CLI | API (Jobs 2.2) |
|---|---|---|---|---|
| **Run** | Nouveau run complet du job, avec les paramètres par défaut ou surchargés | **Run now**, **Run now with different parameters** | `databricks jobs run-now JOB_ID` | `POST /api/2.2/jobs/run-now` |
| **Stop** | Annule un run (ou un run de tâche), de façon **asynchrone** | **Cancel** sur le run | `databricks jobs cancel-run RUN_ID` | `POST /api/2.2/jobs/runs/cancel` |
| **Stop tout** | Annule tous les runs actifs d'un job ; `--all-queued-runs` vide aussi la file. N'empêche pas de nouveaux runs | **Cancel runs** | `databricks jobs cancel-all-runs --job-id N` | `POST /api/2.2/jobs/runs/cancel-all` |
| **Repair** | Relance les tâches non réussies (et leurs dépendantes) **dans le run d'origine** | **Repair run** | `databricks jobs repair-run RUN_ID --rerun-all-failed-tasks` | `POST /api/2.2/jobs/runs/repair` |
| **Restart** (job continu) | Annule le run actif, remet à zéro la période de retry, démarre un nouveau run | **Restart run** (panneau *Job details*) | — | — |

- Les commandes CLI `run-now`, `cancel-run` et `repair-run` **attendent** l'état `TERMINATED` ou `SKIPPED` (timeout par défaut **20 min**) ; `--no-wait` rend la main tout de suite.
- `run-now --idempotency-token` évite un double run si l'appel est rejoué (orchestrateur qui réessaie).
- `jobs submit` lance un run **one-time** : pas enregistré comme job, invisible dans la liste des jobs, **pas de retry**. Pour la production, `jobs create` puis `run-now`.
- Audit : ces gestes laissent des événements `runNow`, `cancel`, `cancelAllRuns`, `repairRun` (service `jobs`) dans `system.access.audit` et dans la table Log Analytics `DatabricksJobs` (voir [Log Analytics](04-log-analytics.md)).

### Repair run en bref
Le détail (paramètres, `latest_repair_id`, For each) est dans la fiche DE Pro [Repair run et surcharge de paramètres](../../../02-databricks-de-professional/topics/08-debugging-deploying/03-repair-run.md). À retenir pour la DP-750 :
- Job d'**au moins deux tâches** ; pour un job mono-tâche, **Run now**.
- Tâches relancées avec les réglages **actuels** du job : on corrige le notebook ou le cluster, **puis** on répare.
- Graphe inchangé : ne pas ajouter ni retirer de tâches, ni changer les dépendances. Pas de repair d'une itération de `For each`.
- On peut réparer les tâches **terminées** pendant que d'autres tournent encore ; une tâche en cours doit finir ou être annulée.
- Chaque tâche repart **du début** : si elle a écrit à moitié, un `append` duplique. Il faut des écritures idempotentes (`MERGE`, overwrite).
- La durée affichée couvre du premier départ à la fin de la dernière réparation.

### Job continu en échec
- Après plusieurs échecs consécutifs, Lakeflow Jobs applique un **exponential backoff**. Le panneau *Job details* affiche le nombre d'échecs, la période sans erreur exigée et l'heure du prochain retry.
- **Restart run** casse l'attente : il annule le run actif, réinitialise la période et relance.
- Les retries automatiques et leur configuration sont l'objet de l'objectif *Configure automatic restarts* (topic 05).

## Redémarrer, arrêter, supprimer un compute

| Action | Effet | Qui | CLI |
|---|---|---|---|
| **Restart** (compute en marche) | Recrée le compute avec le même `cluster_id`, réinstalle les librairies, rattache les notebooks, prend les **dernières images** | CAN RESTART ou CAN MANAGE | `databricks clusters restart CLUSTER_ID` |
| **Start** (compute arrêté) | Comme restart, depuis l'état `TERMINATED` ; un compute autoscalé démarre au **minimum** de workers | CAN RESTART ou CAN MANAGE | `databricks clusters start CLUSTER_ID` |
| **Terminate** | Arrête les VM, garde la configuration (**30 jours**, sauf si épinglé) | CAN RESTART ou CAN MANAGE | `databricks clusters delete CLUSTER_ID` |
| **Delete** | Arrête et supprime la configuration, sans retour possible | CAN MANAGE | `databricks clusters permanent-delete CLUSTER_ID` |
| **Edit** d'un compute en marche | Tout changement autre que la taille ou les permissions **exige un restart** | CAN MANAGE | `databricks clusters edit ...` |
| **Resize** | Change le nombre de workers d'un compute **en marche**, sans restart | CAN MANAGE | `databricks clusters resize CLUSTER_ID --num-workers N` |

- Attention aux noms : en CLI et API, `clusters delete` **termine** le compute ; c'est `permanent-delete` qui le supprime.
- Un compute créé par un job (**job compute**) ne se redémarre pas et ne s'édite pas : il s'arrête à la fin du run. Un job planifié sur un **all-purpose** arrêté le **démarre** automatiquement (autostart).
- Après un restart, la Spark UI ne montre que le nouveau compute : l'historique du précédent est perdu, il faut avoir capturé l'information avant.
- Admins : jusqu'à **100** computes épinglés. Une suppression automatique 30 jours après l'arrêt n'apparaît pas dans les audit logs.

### Quand un restart est la bonne réponse

| Situation | Restart ? | Pourquoi |
|---|---|---|
| Compute long (streaming) qui tourne depuis des semaines | **Oui, planifié** | C'est au client de redémarrer régulièrement pour prendre les images à jour. Avec le *compliance security profile*, un redémarrage automatique a lieu dans une fenêtre de maintenance |
| Configuration Spark, variables d'environnement, tags ou init script modifiés | **Oui** | Ces réglages ne s'appliquent qu'au démarrage |
| Données périmées lues après un `VACUUM` alors que le disk cache était actif | **Oui** | Le restart vide le cache disque, qui peut encore servir des fichiers supprimés |
| Librairie de compute réinstallée, version Python incohérente dans un notebook | Restart du **Python** d'abord | `dbutils.library.restartPython()` suffit pour les librairies notebook-scoped |
| Driver en OOM (`collect()`, `toPandas()`) | **Non** (le driver redémarre seul) | Corriger le code, ou prendre un driver plus gros |
| Stage lent par skew ou spill | **Non** | Corriger les partitions, la jointure ou la mémoire par cœur ; un restart ne change rien |
| Compute qui ne démarre pas (quota, capacité) | **Non** | Lire le code de terminaison : autre type ou autre zone, hausse de quota |

- Un restart **interrompt** les utilisateurs et peut faire échouer les jobs en cours sur un all-purpose : prévoir une fenêtre et prévenir. Databricks fournit un notebook d'admin qui repère les computes qui tournent depuis plus de N jours et peut les redémarrer.

## Qui peut faire quoi : permissions sur les jobs et le compute
Une question fréquente : « donner à l'équipe d'exploitation le droit de relancer, sans pouvoir modifier ». La réponse se lit dans les ACL.

**Job** :

| Capacité | CAN VIEW | CAN MANAGE RUN | CAN EDIT (Beta) | IS OWNER | CAN MANAGE |
|---|---|---|---|---|---|
| Voir les détails, réglages et résultats | oui | oui | oui | oui | oui |
| Voir la Spark UI et les logs d'un run | non | oui | oui | oui | oui |
| Run now (avec ou sans autres paramètres) | non | oui | oui | oui | oui |
| Cancel run | non | oui | oui | oui | oui |
| Éditer les réglages du job | non | non | oui | oui | oui |
| Supprimer le job | non | non | non | oui | oui |
| Voir et modifier les permissions | non | non | non | oui | oui |

- Le créateur est **IS OWNER** ; un job n'a **qu'un** owner, et un **groupe** ne peut pas l'être.
- **Run now** s'exécute avec les permissions du **owner** du job, pas de celui qui clique.
- CAN EDIT est en Beta, seulement pour les jobs rangés dans des dossiers du workspace.
- La table des ACL ne cite pas explicitement le **Repair run** (à vérifier) ; en pratique, il suit le droit de lancer un run.

**Compute** :

| Capacité | CAN VIEW | CAN ATTACH TO | CAN RESTART | CAN MANAGE |
|---|---|---|---|---|
| Attacher un notebook | non | oui | oui | oui |
| Voir la Spark UI et les métriques | oui | oui | oui | oui |
| Terminate, start, restart | non | non | oui | oui |
| Lire les driver logs | non | non | non | oui (par défaut) |
| Éditer, redimensionner, attacher une librairie, gérer les permissions | non | non | non | oui |

- Réflexe d'examen : « relancer sans modifier » = **CAN MANAGE RUN** sur un job, **CAN RESTART** sur un compute.
- Un pipeline Lakeflow a son propre jeu : **CAN RUN** démarre et arrête une mise à jour du pipeline, CAN MANAGE ou IS OWNER pour le reste.

## Goulots de ressources dans Spark : symptôme, cause, remède
Le diagnostic détaillé (Spark UI, Summary Metrics, query profile) est dans les fiches DE Associate et DE Pro listées dans la fiche de topic. Le réflexe DP-750 : relier le symptôme au **bon levier** (code, taille, type de VM, configuration).

| Symptôme | Où le voir | Cause probable | Levier |
|---|---|---|---|
| CPU saturé partout, aucune tâche aberrante | Onglet Metrics, Spark UI → Stages | Compute trop petit | Plus de workers, ou VM plus grosses ; Photon |
| Un seul nœud chargé, Max ≫ médiane dans les Summary Metrics | Metrics *By node*, Spark UI | **Skew** | AQE skew join, broadcast, salting d'un `groupBy` |
| Colonnes *Spill (Memory / Disk)* dans le stage | Spark UI → Stages ; query profile | Partitions trop grosses pour la mémoire | Plus de partitions (`spark.sql.shuffle.partitions = auto`), VM à plus de mémoire par cœur, filtrer tôt |
| `ExecutorLostFailure`, nœuds perdus | Event log du compute | OOM d'executor ou **éviction spot** | Traiter le skew, plus de mémoire ; vérifier `NODES_LOST` ou les spots dans l'event log |
| *The spark driver has stopped unexpectedly and is restarting* | Notebook, driver logs | OOM du **driver** | Retirer `collect()` / `toPandas()`, driver plus gros ; ajouter des workers ne sert à rien |
| Gros volume en *Shuffle read / write* | Metrics Spark, onglet SQL / DataFrame | Jointure sort-merge, `repartition` inutile | Broadcast de la petite table, filtrer avant la jointure |
| GC time en rouge (> 10 %) | Spark UI → Executors | Pression mémoire | VM à plus de mémoire, moins de cache inutile |
| *Waiting for resources* long, démarrage lent | Survol de *Duration* du run | Capacité Azure, quota, pas de pool | Pool, serverless, autre type de VM, hausse de quota |
| *Free filesystem space* qui chute | Onglet Metrics | Shuffle et spill sur disque | L'autoscaling local storage ajoute des disques (5 To par VM) ; corriger le spill |

- **Serverless** : pas de Spark UI ni d'onglet Metrics. On ouvre le **query profile** (*See performance*) et ses insights. On ne choisit pas les VM : on agit sur le code, le layout des tables et le mode de performance.
- Ne pas confondre **spill** (ralentit) et **OOM** (fait échouer).

## Vu d'Azure Data Factory
Les scénarios DP-750 mettent souvent ADF devant Databricks. Chaque outil répare son propre niveau.

| Besoin | Dans ADF | Dans Databricks |
|---|---|---|
| Lancer un job existant | Activité **Job** (`DatabricksJob`, `jobId`, `jobParameters`) ; tourne en **serverless** | Run now |
| Lancer un notebook | Activité **Notebook** (`DatabricksNotebook`, `notebookPath`, `baseParameters`) | Tâche notebook d'un job |
| Récupérer une valeur | `dbutils.notebook.exit("...")` → `@activity('nom').output.runOutput` (**2 Mo** max) | `runs/get-output` (5 premiers Mo) |
| Relancer après un échec | **Rerun from failed activity** (ou **Rerun from activity**, **Rerun**) | **Repair run** |
| Garder l'historique des runs | ADF garde **45 jours** : diagnostic settings vers Log Analytics | UI et API : 60 jours ; tables système : 395 jours |
| Être prévenu d'un échec | Alerte Azure Monitor sur la métrique *Failed pipeline runs* | Notifications du job, alerte SQL |

- *Rerun from failed activity* relance l'activité ADF, donc un **nouveau run** Databricks complet. Pour ne relancer que la tâche en échec d'un job multi-tâches, on fait un **Repair run** dans Databricks.
- Un *Rerun* avec **New parameters** compte comme un nouveau run de pipeline, hors du groupe de reruns.

## Tableaux de comparaison / de décision

| L'énoncé dit… | Réponse |
|---|---|
| « Une tâche sur cinq a échoué, les quatre autres sont longues et ont réussi » | **Repair run** (tâche en échec + dépendantes) |
| « Job mono-tâche en échec » | **Run now** (pas de repair) |
| « Corriger le notebook puis relancer la tâche en échec » | Éditer, puis Repair run : il utilise les réglages **actuels** |
| « Arrêter tout de suite tous les runs d'un job, file d'attente comprise » | `cancel-all-runs --job-id N --all-queued-runs` |
| « Le job continu est en backoff, relancer immédiatement » | **Restart run** |
| « Appliquer une nouvelle conf Spark à un all-purpose » | Edit, puis restart (automatique si le compute tourne) |
| « Compute de streaming lancé il y a 3 mois » | Restart planifié pour prendre les images à jour |
| « Ajouter 4 workers sans interrompre les utilisateurs » | **Resize** |
| « Pipeline ADF en échec à l'étape Databricks, données sources réparées » | Rerun from failed activity dans ADF (ou Repair run côté Databricks pour un job multi-tâches) |
| « Driver OOM après `toPandas()` » | Corriger le code ou driver plus gros, pas plus de workers |

## Pièges d'examen
- Utiliser **Repair run** sur un job mono-tâche : il faut au moins deux tâches.
- Croire que Repair run reprend une tâche **là où elle s'est arrêtée** : elle repart du début. Avec un `append`, risque de doublons.
- Modifier le graphe (ajouter une tâche) avant un repair : refusé.
- Croire que `clusters delete` supprime le compute : il le **termine**. Supprimer, c'est `permanent-delete`.
- Croire que **Resize** ou un changement de taille exige un restart : non. Tout autre changement de configuration, oui.
- Redémarrer un compute pour corriger un **skew** ou un **spill** : aucun effet durable.
- Ajouter des workers pour un **OOM du driver**.
- Croire qu'un **Cancel** est instantané : il est asynchrone, le run peut encore tourner à la réponse.
- Croire que *Rerun from failed activity* dans ADF ne relance que la tâche Databricks en échec : il relance l'activité, donc le job entier.
- Chercher l'historique de la Spark UI d'un compute après son redémarrage : il est perdu.

## Questions flash
1. Quelle différence entre Run now et Repair run ?
<details><summary>Réponse</summary>

Run now crée un nouveau run complet. Repair run relance, dans le run d'origine, les tâches non réussies et leurs dépendantes, avec les réglages actuels du job.
</details>

2. Que fait `databricks jobs cancel-all-runs --job-id 42 --all-queued-runs` ?
<details><summary>Réponse</summary>

Il annule de façon asynchrone tous les runs actifs du job 42 et vide sa file d'attente ; il n'empêche pas de futurs runs.
</details>

3. Que fait **Restart run** sur un job continu ?
<details><summary>Réponse</summary>

Il annule le run actif, réinitialise la période de retry (exponential backoff) et démarre un nouveau run.
</details>

4. Que se passe-t-il au redémarrage d'un all-purpose ?
<details><summary>Réponse</summary>

Il est recréé avec le même `cluster_id`, prend les dernières images, réinstalle ses librairies et rattache les notebooks. L'état Spark, le cache et l'historique de la Spark UI sont perdus.
</details>

5. Quelle commande CLI change le nombre de workers sans restart ?
<details><summary>Réponse</summary>

`databricks clusters resize CLUSTER_ID --num-workers N` (compute en marche).
</details>

6. Combien de temps la configuration d'un compute arrêté est-elle gardée ?
<details><summary>Réponse</summary>

30 jours, sauf s'il est épinglé par un admin (100 computes épinglés au plus).
</details>

7. Pourquoi redémarrer régulièrement un compute de streaming ?
<details><summary>Réponse</summary>

Pour qu'il prenne les dernières images (conteneurs et hôtes). C'est la responsabilité du client, sauf avec le compliance security profile, qui redémarre dans une fenêtre de maintenance.
</details>

8. Par défaut, qui peut lire les driver logs d'un compute ?
<details><summary>Réponse</summary>

Les utilisateurs CAN MANAGE ; `spark.databricks.acl.needAdminPermissionToViewLogs false` l'ouvre aux CAN ATTACH TO et CAN RESTART.
</details>

9. Comment ADF récupère-t-il une valeur renvoyée par un notebook ?
<details><summary>Réponse</summary>

Le notebook appelle `dbutils.notebook.exit(valeur)` ; ADF lit `@activity('nom').output.runOutput`, limité à 2 Mo.
</details>

10. Un driver tombe en OOM après `collect()` : faut-il ajouter des workers ?
<details><summary>Réponse</summary>

Non. On garde le calcul distribué (agréger, écrire en table) ou on prend un driver plus gros.
</details>

## Points non confirmés
- Le libellé exact du bouton d'annulation de tous les runs dans l'UI (« Cancel runs ») n'a pas été revérifié (à vérifier).
- La permission minimale exacte pour un **Repair run** n'apparaît pas dans la table des ACL de jobs (à vérifier).
- Les chemins d'API indiqués supposent la Jobs API 2.2 ; les verbes `run-now`, `runs/cancel`, `runs/cancel-all`, `runs/repair` sont stables, la version peut évoluer.

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/jobs/repair-job-failures — diagnostic d'un échec, Repair run, idempotence, job continu et Restart run, Diagnose Error
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/cli/reference/jobs-commands — `run-now`, `cancel-run`, `cancel-all-runs`, `repair-run`, `submit`, timeout de 20 min
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/cli/reference/clusters-commands — `restart`, `start`, `delete` (termine), `permanent-delete`, `resize`, `edit`
- https://learn.microsoft.com/en-us/azure/databricks/compute/clusters-manage — restart et images à jour, 30 jours, pin (100), autostart, driver logs et CAN MANAGE, event log 60 jours
- https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ — ACL des jobs (CAN MANAGE RUN, IS OWNER), du compute (CAN RESTART) et des pipelines
- https://learn.microsoft.com/en-us/azure/databricks/tables/operations/vacuum — disk cache et fichiers supprimés par VACUUM, vidé par un restart
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/audit-logs — événements `runNow`, `cancel`, `repairRun`, `restart`
- https://learn.microsoft.com/en-us/azure/data-factory/transform-data-databricks-job — activité Job (`DatabricksJob`), serverless
- https://learn.microsoft.com/en-us/azure/data-factory/transform-data-databricks-notebook — activité Notebook, `runOutput` (2 Mo)
- https://learn.microsoft.com/en-us/azure/data-factory/monitor-visually — Rerun, Rerun from activity, Rerun from failed activity
- https://learn.microsoft.com/en-us/azure/data-factory/monitor-data-factory — 45 jours d'historique, métrique *Failed pipeline runs*
