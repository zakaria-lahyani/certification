# Les déclencheurs — Databricks DE Associate
> Fiche détaillée du sujet « Déclencheurs » de la mind map de [04 — Lakeflow Jobs](../04-lakeflow-jobs.md). Section(s) du guide officiel : **Section 4 — Working with Lakeflow Jobs** (déclencheurs planifié, file arrival, table update ; choisir entre déclencheur horaire et déclencheur sur arrivée de données).

## L'essentiel en 5 lignes
- **Time-based** quand l'heure est le contrat ; **data-driven** (file arrival, table update) quand c'est la disponibilité de la donnée qui compte.
- **Scheduled** : cron **Quartz** (seconde en premier, `?`) et **fuseau** ; 10 s minimum entre deux runs ; pas fait pour la faible latence.
- **File arrival** : nouveaux fichiers dans un **volume** ou une **external location** UC, sans wildcard, vérifiés environ chaque minute, sans coût Databricks.
- **Table update** : **Any** ou **All** ; **25 tables** max (**10** sans file events) ; le *Run as* doit pouvoir lire chaque table.
- **Continuous** : un seul run, toujours actif, compute permanent. Réglages anti-rafale de file arrival et table update : **≥ 60 s** chacun.

## Vue d'ensemble

| Déclencheur | Lance un run quand… | Statut |
|---|---|---|
| **Scheduled** | une heure / un intervalle est atteint | GA |
| **File arrival** | de nouveaux fichiers arrivent | GA |
| **Table update** | des tables sources sont mises à jour | GA |
| **Continuous** | le run précédent se termine (ou échoue) | GA |
| Job completion | un ou plusieurs jobs amont se terminent avec le résultat attendu | **Beta** |
| Model update | un modèle UC change (version prête, alias…) | **Beta** |
| Aucun (manuel) | *Run now*, API, CLI, tâche Run Job, orchestrateur externe | — |

- UI : **Jobs & Pipelines → job → Job details → Schedules & Triggers → Add trigger** ; choisir *Trigger type* ; **Save**. Actions : *Edit trigger*, **Pause**, **Resume**, *Delete* (ou bascule *Active / Paused* dans la boîte de dialogue).
- **Pause** : les runs actifs finissent, aucun nouveau run ne démarre ; *Resume* reprend le planning prévu. Mettre en pause / reprendre un planning exige **CAN MANAGE**.
- **Un trigger par job** avec les champs classiques (`schedule`, `trigger`, `continuous`). La préversion **Multiple triggers** (à activer par un admin dans *Previews*) permet jusqu'à **5 triggers** par job (même type ou types différents, chacun pausable) via le tableau `triggers` ; **Continuous ne se combine avec aucun autre**, et `triggers` ne se mélange pas avec les champs classiques.
- Limite workspace : **12 000 triggers actifs** (les triggers en pause ne comptent pas).
- **Overrides de paramètres par trigger** : chaque trigger automatique (sauf Continuous) peut surcharger des **job parameters** (littéral ou référence dynamique) ; un override vide passe une chaîne vide.
- **Conditions SQL** (Beta) sur scheduled, file arrival, table update, model update et job completion : le run ne part que si une requête confirme que les données sont prêtes.

## Scheduled : l'heure comme contrat
### Mode simple ou avancé

| Mode | Réglage | Particularités |
|---|---|---|
| **Simple** | Unité + intervalle (ex. toutes les 12 h) | On ne choisit pas l'heure du premier run |
| **Advanced** | Période, heure de début, **fuseau** ; *Show Cron Syntax* pour éditer en **Quartz** | Contrôle complet |

```yaml
# Advanced (cron Quartz)
schedule:
  quartz_cron_expression: "0 0 6 ? * MON-FRI"
  timezone_id: Europe/Paris          # ID de fuseau Java
  pause_status: UNPAUSED
# Intervalle (trigger périodique)
trigger:
  periodic: { interval: 4, unit: HOURS }   # MINUTES, HOURS, DAYS, WEEKS
```

### Syntaxe Quartz
Champs : `secondes minutes heures jour-du-mois mois jour-de-semaine [année]`.
- **Seconde en premier** (différence avec le cron Unix à 5 champs).
- `?` = « pas de valeur » : obligatoire dans **jour-du-mois ou jour-de-semaine** (l'un des deux).
- `*` toutes les valeurs ; `0/15` toutes les 15 à partir de 0 ; `MON-FRI` plage ; `L` dernier ; jours de semaine `1-7` = `SUN-SAT`.

| Expression | Signification |
|---|---|
| `0 0 6 ? * MON-FRI` | 6 h 00, du lundi au vendredi |
| `0 30 2 * * ?` | 2 h 30 tous les jours |
| `0 0/15 * * * ?` | Toutes les 15 minutes |
| `0 0 8 1 * ?` | 8 h le 1er de chaque mois |
| `0 0 22 ? * 6L` | 22 h le dernier vendredi du mois |

### Comportements du planificateur
- **Minimum 10 s** entre deux runs planifiés d'un même job, quelle que soit l'expression.
- Fuseau avec **heure d'été** : un job horaire peut être **sauté** ou paraître décalé d'1 à 2 h aux changements d'heure ; choisir **UTC** pour un rythme absolu. Inversement, `Europe/Paris` garde « 6 h heure de Paris » toute l'année.
- Retards possibles de **plusieurs minutes** (réseau, cloud) ; les runs retardés partent dès que possible. Le scheduler **n'est pas fait pour la faible latence**.
- Si un run planifié tombe alors qu'un run tourne déjà : file d'attente ou **Skipped** selon la concurrence ([06](06-concurrence.md)).
- `{{job.trigger.time.<format>}}` = heure prévue du déclenchement (arrondie à la minute pour un cron), pratique pour traiter « la date du jour » même si le run démarre en retard.
- On peut aussi planifier un notebook depuis l'UI du notebook (*Schedule*), ce qui crée un job.

## File arrival : réagir à de nouveaux fichiers
### Emplacements et détection
- Racine ou sous-chemin d'une **external location** UC (S3, ADLS, GCS) ou d'un **volume** UC ; Unity Catalog requis.
- Surveillance **récursive** des sous-dossiers ; **pas de wildcards** (`*`, `?`) ; le chemin ne doit pas contenir de tables externes ni les emplacements managés de catalogues/schémas.
- Vérification *best effort* environ **chaque minute** ; **aucun coût Databricks**, seulement le listing côté cloud.
- **Seuls les nouveaux fichiers** déclenchent : réécrire un fichier sous le même nom ne déclenche pas (sauf avec file events, si les métadonnées du fichier sont sorties de la période de rétention).
- Chemin inexistant (S3, GCS) : pas d'erreur, aucun run jusqu'à ce que des fichiers apparaissent.

### Limites avec et sans file events

| | Sans file events | Avec **file events** (recommandé) |
|---|---|---|
| Fichiers dans l'emplacement | **10 000** max (pour un sous-chemin, la limite porte sur le sous-chemin) | Pas de limite |
| Jobs à trigger file arrival | **50** max par workspace (sur ces emplacements) | — |
| Réactivité | ~1 min | Triggers existants accélérés en minutes, nouveaux en secondes |

- Activer les file events sur une external location : en être **owner** ou avoir **MANAGE**. Trop de modifications parasites (y compris hors du sous-chemin) peuvent faire expirer l'évaluation.

### Réglages avancés du file arrival

| Réglage | Champ | Rôle |
|---|---|---|
| **Minimum time between triggers** | `min_time_between_triggers_seconds` | Refroidissement : au plus un run par intervalle (ex. `900` = un run max toutes les 15 min) |
| **Wait after last change** | `wait_after_last_change_seconds` | Anti-rafale : minuterie relancée à chaque nouveau fichier ; un seul run à la fin du lot |

- Chacun **≥ 60 s** : c'est la valeur minimale imposée par le schéma Jobs (bundle et API) ; utilisables seuls ou ensemble.
- **Permissions** : `READ` sur l'emplacement **et** **CAN MANAGE** sur le job. En privilèges Unity Catalog, ce `READ` est `READ FILES` sur une external location et `READ VOLUME` sur un volume.
- UI : *Add trigger → File arrival → Storage location → Advanced → **Test connection** → Save*.
- Référence : `{{job.trigger.file_arrival.location}}`.
- Si l'évaluation échoue (droits, emplacement), aucun run ne part : configurer une **notification d'échec** pour le savoir.

```yaml
trigger:
  pause_status: UNPAUSED
  file_arrival:
    url: /Volumes/main/raw/landing/sales/
    min_time_between_triggers_seconds: 300
    wait_after_last_change_seconds: 120
```

### Avec quoi lire les fichiers ?
Le trigger dit **quand** lancer, pas **quoi** lire. Pour traiter exactement une fois les nouveaux fichiers : **Auto Loader** (`cloudFiles`) avec `trigger(availableNow=True)`, `cloudFiles.useManagedFileEvents = true` et un checkpoint dédié (`foreachBatch` personnalisé = au moins une fois seulement).

## Table update : réagir à une table mise à jour
### Objets surveillables
- Tables UC **Delta et Iceberg managées**, tables **externes Delta**, **materialized views**, **streaming tables**.
- **Vues** et **metric views** UC si elles ne dépendent que de tables supportées (pas `read_files`, pas de tables hors UC ou fédérées : le trigger se crée mais ne se déclenche jamais) ; une vue est « mise à jour » dès qu'une table source change, même hors de son filtre.
- Objets **OpenSharing** (ex-Delta Sharing) et **tables système**.
- Détecte les changements de données (update, merge, delete…) via les métadonnées et l'historique des commits.

### Conditions et limites du table update

| Élément | Valeur |
|---|---|
| Condition | **Any** (`ANY_UPDATED`) : une table suffit ; **All** (`ALL_UPDATED`) : toutes doivent avoir été mises à jour |
| Tables par trigger | **25** max ; au-delà de **10**, file events requis sur **toutes** les tables |
| Comptage | Table, MV, ST = 1 ; vue / metric view = **son nombre de tables sources** (une vue sur 26 tables est impossible) |
| Jobs sans file events | 1 000 max |
| Triggers sur OpenSharing / tables système | 1 000 max par workspace |

### Permissions du Run as et échecs silencieux
- Le **Run as** doit avoir `SELECT` sur chaque objet, `USE CATALOG` et `USE SCHEMA` ; pour une vue, `SELECT` sur ses tables sources.
- Sans ces droits, le trigger **échoue à s'évaluer** et le job **ne tourne pas**, sans run visible : ajouter une **notification d'échec** au job.

### Réglages avancés du table update
- **Minimum time between triggers** : attendre ce délai après la fin d'un run avant d'en relancer un, même si les tables changent.
- **Wait after last change** : attendre ce délai après une mise à jour, minuterie relancée à chaque nouvelle mise à jour.
- Les deux : d'abord le minimum, puis l'attente après le dernier changement. Exemple doc : 120 s et 60 s, mises à jour à 5 s et 115 s → run à **175 s**.

```yaml
trigger:
  pause_status: UNPAUSED
  table_update:
    table_names: [main.silver.orders, main.silver.customers]
    condition: ALL_UPDATED
    wait_after_last_change_seconds: 300
```
Références : `{{job.trigger.table_update.updated_tables}}` (liste JSON), ``{{job.trigger.table_update.`main.silver.orders`.version}}``, ``…commit_timestamp.iso_datetime`` (sans le nom de table si une seule table est surveillée).

## Continuous : un run toujours actif
- Un run est **toujours** actif ; le suivant démarre **moins de 60 s** après la fin du précédent ; `max_concurrent_runs` = **1** de fait.
- Remplace l'ancien bricolage « retries infinis + 1 run concurrent ». Recommandé pour le **streaming permanent**.
- **Pas de dépendances de tâches** (Run if) ni de **retry policy** classique dans un job continu : en cas d'échec, tout le job est relancé avec un **backoff exponentiel** (délai croissant jusqu'à un plafond système, nombre de relances illimité ; la séquence se remet à zéro après un run réussi ou assez long).
- **Task retry mode** : *On failure*, le défaut dans l'UI (retries de tâche à délais croissants ; job mono-tâche : 3 retries, puis le run est annulé et un nouveau run démarre) ou *Never* (retry au niveau job seulement).
- **Serverless** : uniquement des triggers Structured Streaming bornés (`AvailableNow`, ou `Once` déprécié), relancés par le scheduler, le checkpoint évitant le retraitement. Basse latence : **pipeline** dans un job continu.
- Pipelines : fenêtre de **maintenance** optionnelle (*Advanced*) pour les mises à jour qui redémarrent le pipeline.
- **Pause** = arrêt ; *Resume* = reprise ; *Run now* sur un job continu en pause lance un run ; **Restart run** applique une nouvelle config (annule le run actif, remet le backoff à zéro).
- Pas d'override de paramètres par trigger.

```yaml
continuous:
  pause_status: UNPAUSED
  task_retry_mode: ON_FAILURE      # ou NEVER
```

## Déclencheurs Job completion et Model update, en Beta (approfondissement)
- **Job completion** : surveille **1 à 10** jobs amont (même dans d'autres workspaces du même metastore) avec un filtre commun : *Succeeded* (`SUCCESS`, inclut *Succeeded with failures*), *Failed* (`FAILED`), *Completed* (`DONE`). Plusieurs jobs amont = run quand **tous** ont une nouvelle complétion. CAN MANAGE sur le job aval, CAN VIEW du *Run as* sur les jobs amont. Les complétions prêtes sont gardées si la concurrence est saturée.
- **Model update** : run quand un modèle UC est créé, qu'une version est prête ou qu'un alias est posé.

## Lancement manuel et par API

| Moyen | Exemple |
|---|---|
| UI | **Run now** ; **Run now with different parameters** (paramètres, sous-ensemble de tâches) |
| CLI | `databricks jobs run-now <job_id> --json '{"job_parameters": {"env": "prod"}}'` |
| REST | `POST /api/2.2/jobs/run-now` |
| Bundle | `databricks bundle run <clé_du_job> -t prod` |
| Autre job | Tâche **Run Job** (`{{job.trigger.type}}` = `run_job_task`) |
| Run ponctuel | `POST /api/2.2/jobs/runs/submit` : run **sans job enregistré** (introuvable par nom de job) |

- Un run manuel s'exécute sous l'identité **Run as** du job, pas sous celle de la personne qui clique.

## Les durées à ne pas confondre

| Chiffre | Où |
|---|---|
| **≥ 60 s** | `min_time_between_triggers_seconds` et `wait_after_last_change_seconds` (file arrival, table update) |
| **< 60 s** | Délai de relance d'un job continu |
| **≈ 1 min** | Fréquence de vérification du file arrival |
| **10 s** | Intervalle minimal entre deux runs planifiés |

## Tableaux de comparaison / de décision

| Situation | Déclencheur |
|---|---|
| Fichiers à heures **imprévisibles**, pas de compute au repos | **File arrival** |
| Fichiers par **rafales** | File arrival + **Wait after last change** |
| Limiter la fréquence (au plus 1 run / 15 min) | File arrival + **Minimum time between triggers** = 900 |
| Table amont d'une autre équipe prête | **Table update** |
| Plusieurs tables doivent **toutes** être prêtes | Table update **All** |
| Rapport exigé à 6 h, source prête à 4 h | **Scheduled** (fuseau métier) |
| Rythme horaire absolu, sans effet heure d'été | Scheduled en **UTC** |
| Latence de quelques secondes en permanence | **Continuous** (ou pipeline continu) |
| Job B après la fin du job A, même équipe | Tâche **Run Job** ou dépendance dans un seul job ; job completion (Beta) |

Règle : **time-based** quand l'**heure** est le contrat (SLA, calendrier) ; **data-driven** quand c'est la **disponibilité de la donnée** qui compte.

| | Scheduled | File arrival | Table update | Continuous |
|---|---|---|---|---|
| Runs à vide | Possibles | Non | Non | Possibles |
| Compute au repos | Non | Non | Non | **Oui** |
| Latence | Celle du planning | ~1 min + attente | Variable (non chiffrée par la doc) | Secondes |
| Coût du déclencheur | Nul | Listing cloud | Listing et lecture des mises à jour (cloud) | Compute permanent |

## Pièges d'examen
- Cron « toutes les 5 min » pour des fichiers imprévisibles : runs vides et coût ; réponse = **file arrival**.
- **Continuous** pour quelques arrivées par jour : compute permanent.
- Wildcard dans le chemin d'un file arrival : interdit.
- Attendre un run après **réécriture** d'un fichier existant.
- Pointer un file arrival sur l'emplacement de **tables** : c'est le rôle du **table update**.
- Table update en **Any** alors que deux tables doivent être prêtes.
- Oublier `SELECT` / `USE SCHEMA` du *Run as* : le trigger échoue **silencieusement**.
- Cron Unix à 5 champs (`0 6 * * 1-5`) : Quartz commence par les **secondes** et exige `?`.
- Planifier en UTC un rapport attendu à « 6 h heure de Paris ».
- Mettre `wait_after_last_change_seconds: 30` : minimum **60**.
- Croire qu'on peut combiner Continuous avec un autre trigger.

## Questions flash
1. Intervalle minimal entre deux runs planifiés ?
<details><summary>Réponse</summary>

**10 secondes**.
</details>

2. `0 0 6 ? * MON-FRI` signifie ?
<details><summary>Réponse</summary>

6 h 00 du lundi au vendredi (seconde 0, minute 0, heure 6, `?` en jour du mois).
</details>

3. Limites du file arrival sans file events ?
<details><summary>Réponse</summary>

**10 000 fichiers** par emplacement et **50 jobs** par workspace.
</details>

4. Combien de tables un trigger table update peut-il surveiller ?
<details><summary>Réponse</summary>

**25**, dont plus de **10** seulement avec file events sur toutes les tables.
</details>

5. Valeur minimale de *Wait after last change* ?
<details><summary>Réponse</summary>

**60 secondes**.
</details>

6. Combien de runs simultanés pour un job continu ?
<details><summary>Réponse</summary>

**Un seul**.
</details>

7. Que se passe-t-il si le *Run as* n'a pas `SELECT` sur une table surveillée ?
<details><summary>Réponse</summary>

Le trigger échoue à s'évaluer et le job ne tourne pas ; seule une notification d'échec le signale.
</details>

8. Quel droit sur le job pour créer un file arrival ?
<details><summary>Réponse</summary>

**CAN MANAGE** (plus `READ` sur l'emplacement).
</details>

9. Combien de triggers par job avec la préversion Multiple triggers ?
<details><summary>Réponse</summary>

Jusqu'à **5** ; Continuous ne se combine avec aucun autre.
</details>

## Sources
- https://docs.databricks.com/aws/en/jobs/triggers — types, multiple triggers, overrides, 12 000 triggers
- https://docs.databricks.com/aws/en/jobs/scheduled
- https://docs.databricks.com/aws/en/jobs/file-arrival-triggers
- https://docs.databricks.com/aws/en/jobs/trigger-table-update
- https://docs.databricks.com/aws/en/jobs/continuous
- https://docs.databricks.com/aws/en/jobs/job-completion-triggers
- https://docs.databricks.com/aws/en/jobs/dynamic-value-references — références de trigger
- https://docs.databricks.com/aws/en/jobs/privileges — CAN MANAGE pour pause/reprise
- https://docs.databricks.com/api/jobs/v2/create-job — `schedule`, `trigger.periodic`, `file_arrival`, `table_update`, `continuous.task_retry_mode`
- https://github.com/databricks/cli/blob/main/bundle/schema/jsonschema.json — `min_time_between_triggers_seconds` et `wait_after_last_change_seconds` : « The minimum allowed value is 60 seconds » (file arrival et table update)
