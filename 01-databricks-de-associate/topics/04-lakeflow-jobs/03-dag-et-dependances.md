# Le DAG et les dépendances — Databricks DE Associate
> Fiche détaillée du sujet « DAG » de la mind map de [04 — Lakeflow Jobs](../04-lakeflow-jobs.md). Section(s) du guide officiel : **Section 4 — Working with Lakeflow Jobs** (dépendances entre tâches dans le DAG, contrôle de flux) et **Section 6 — Troubleshooting, Monitoring, and Optimization** (diagnostic et reprise des runs).

## L'essentiel en 5 lignes
- Un job = un **DAG** (graphe orienté **sans cycle**) : chaque tâche déclare ses parents dans `depends_on` ; les tâches sans lien entre elles tournent **en parallèle**.
- **Run if** (`run_if`) décide si une tâche tourne selon l'issue de ses parents ; défaut **All succeeded**. Conditions orientées succès non remplies → **Upstream failed** ; orientées échec → **Excluded** (compte comme réussi).
- Les **tâches feuilles** (sans aval) fixent le statut du run : une feuille en échec → **Failed** ; feuilles vertes mais d'autres tâches rouges → **Succeeded with failures**.
- **Skipped** = le run n'a même pas démarré (limite de concurrence atteinte sans file d'attente) ; ne pas confondre avec *Excluded* (tâche) ni *Disabled*.
- **Repair run** relance les tâches **non réussies** et leurs dépendantes, depuis le début, avec les réglages **actuels** ; jamais une itération de For each seule, et seulement pour les jobs d'au moins 2 tâches.

## Déclarer les dépendances
- UI : dans la tâche, champ **Depends on** (plusieurs parents possibles) ; le graphe se met à jour. Depuis le graphe, on peut aussi ajouter une tâche en aval d'une autre.
- API / bundle : `depends_on: [{task_key: <parent>}]` ; pour une branche d'If/else : `{task_key: <if_else>, outcome: "true"}` ou `"false"`.
- Contraintes : pas de cycle ; on dépend d'une tâche **For each**, jamais de sa tâche imbriquée ; la structure du graphe ne doit pas changer entre un run et son repair.
- Un job peut compter jusqu'à **1 000 tâches** (API).

```yaml
tasks:
  - task_key: ingest_a
    notebook_task: { notebook_path: ../src/ingest_a.ipynb }
  - task_key: ingest_b                       # parallèle à ingest_a
    notebook_task: { notebook_path: ../src/ingest_b.ipynb }
  - task_key: merge                          # fan-in, défaut ALL_SUCCESS
    depends_on: [{ task_key: ingest_a }, { task_key: ingest_b }]
    notebook_task: { notebook_path: ../src/merge.ipynb }
  - task_key: alert
    depends_on: [{ task_key: ingest_a }, { task_key: ingest_b }]
    run_if: AT_LEAST_ONE_FAILED
    notebook_task: { notebook_path: ../src/alert.ipynb }
  - task_key: cleanup
    depends_on: [{ task_key: merge }, { task_key: alert }]
    run_if: ALL_DONE
    notebook_task: { notebook_path: ../src/cleanup.ipynb }
```

## Les conditions Run if
| Run if (UI) | Valeur API | La tâche s'exécute si… | Sinon |
|---|---|---|---|
| **All succeeded** (défaut) | `ALL_SUCCESS` | toutes les dépendances ont tourné **et** réussi | **Upstream failed** |
| At least one succeeded | `AT_LEAST_ONE_SUCCESS` | au moins une a réussi | Upstream failed |
| None failed | `NONE_FAILED` | aucune n'a échoué **et** au moins une a tourné | Upstream failed |
| **All done** | `ALL_DONE` | toutes sont terminées, quelle que soit l'issue | — (tourne toujours) |
| At least one failed | `AT_LEAST_ONE_FAILED` | au moins une a échoué | **Excluded** |
| All failed | `ALL_FAILED` | toutes ont échoué | **Excluded** |

- Le Run if se règle sur la tâche **aval**, pas sur le parent ; il n'a de sens qu'avec au moins une dépendance.
- Il réagit au **succès / échec technique** des tâches, pas à une valeur métier : pour aiguiller selon une valeur, utiliser **If/else** (fiche 04).

### Règles d'évaluation
- **Excluded** compte comme **réussi** pour l'évaluation des tâches aval.
- **Upstream failed** et **Upstream canceled** comptent comme des **échecs** (pas comme des sauts).
- Si **toutes** les dépendances d'une tâche sont Excluded, elle est Excluded aussi, **quel que soit son Run if** ; l'exclusion se propage en cascade (A → B → C).
- **Annulation** : annuler une tâche propage l'annulation vers l'aval, mais les tâches à condition de gestion d'échec (`All done`, `At least one failed`…) tournent quand même, pour garantir le ménage.
- Les branches **indépendantes** d'une tâche en échec continuent : un échec n'arrête pas tout le run.

### Tâches désactivées
`disabled: true` (ou icône dans l'UI) : la tâche est sautée, sa config et son historique restent. Pour un seul run, utiliser *Run a job with different settings*. Effet sur l'aval :

| Run if de l'aval | Parent désactivé… |
|---|---|
| All succeeded | ne satisfait **pas** l'exigence de succès |
| At least one succeeded | l'aval tourne seulement si un **autre** parent a réussi |
| None failed | l'aval tourne si au moins un parent a fini sans échec ; si **tous** les parents sont désactivés, il ne tourne pas |
| All done | le parent désactivé est considéré **terminé** |
| At least one failed / All failed | le parent désactivé **n'est pas** un échec |

- Un aval dont la condition ne peut plus être remplie est marqué **Disabled** pour ce run.
- Un **If/else** ou un **For each** dont la tâche source de la valeur est désactivée **échoue**.
- Le repair choisit les tâches selon leur **état de run**, pas leur état désactivé : pour forcer une tâche désactivée, l'ajouter à `rerun_tasks`.

## Statuts des tâches
| Statut de tâche | Signification | `result_state` (référence dynamique) |
|---|---|---|
| Pending / Queued / Running | En attente, en file, en cours | — |
| Waiting for retry | Échec, retry programmé (jaune dans la matrice) | — |
| **Succeeded** | Réussie | `success` |
| **Failed** | Échec après retries | `failed` |
| **Timed Out** | Timeout dépassé | `timedout` |
| **Canceled** | Annulée | `canceled` |
| **Upstream failed** | Condition orientée succès non remplie | `upstream_failed` |
| Upstream canceled | Parent annulé | `upstream_canceled` |
| **Excluded** | Condition orientée échec non remplie, ou branche If/else non prise | `excluded` |
| **Disabled** | Désactivée (explicitement ou par un parent désactivé) | `disabled` |
| Evicted / Upstream evicted | Éviction (rare) | `evicted`, `upstream_evicted` |

Couleurs de la vue matricielle : vert = réussi, rouge = échoué, **rose = sauté**, jaune = attente de retry, gris = pending, annulé, timed out.

## Statut du run : les feuilles décident
| Statut du run | Signification |
|---|---|
| Queued / Pending / Running / Canceling | En file, en préparation, en cours, en annulation |
| **Succeeded** | Toutes les tâches ont réussi |
| **Succeeded with failures** | Des tâches ont échoué, mais **toutes les feuilles** ont réussi ; compte comme un **succès** pour les notifications (cocher *Success* pour être prévenu) |
| **Failed** | Au moins une **feuille** a échoué |
| **Skipped** | Le run n'a pas démarré : limite de runs concurrents du job ou du workspace atteinte, file d'attente désactivée |
| **Timed Out** | Timeout du job dépassé |
| **Canceled** | Run annulé |

- Conséquence de design : une tâche `cleanup` en **All done** placée en feuille réussit même si `merge` échoue → le run peut afficher *Succeeded with failures* au lieu de *Failed*. Si l'échec doit rester visible, laisser une feuille qui échoue, ou notifier sur la tâche qui échoue.
- Historique des runs conservé **60 jours** (exporter au-delà, ou utiliser les tables système, rétention 395 jours, voir [06](06-concurrence.md)).

## Patrons de DAG
| Patron | Construction | Exemple |
|---|---|---|
| Séquence | A → B → C, défaut All succeeded | bronze → silver → gold |
| **Fan-out** | A → (B, C, D) en parallèle | une ingestion, plusieurs agrégats |
| **Fan-in** strict | (B, C, D) → E en All succeeded | consolider seulement si tout est bon |
| Fan-in tolérant | (B, C, D) → E en At least one succeeded / None failed | publier ce qui a marché |
| **Ménage** | … → cleanup en **All done** | supprimer des fichiers temporaires, écrire un audit |
| **Alerte / rollback** | … → alert en **At least one failed** | notifier, restaurer une table (`RESTORE`) |
| Aiguillage | If/else → branche true / false | traiter ou ignorer selon un nombre de lignes |
| Boucle | For each → tâche imbriquée | un traitement par pays |

### Exemple commenté (YAML du début de la fiche)
`ingest_b` échoue après ses retries, `ingest_a` réussit :
1. `merge` (All succeeded) → **Upstream failed** (compte comme échec pour l'aval).
2. `alert` (At least one failed) → **tourne**.
3. `cleanup` (All done) → **tourne** dès que `merge` et `alert` sont terminées.
4. Feuille unique `cleanup` réussie → run **Succeeded with failures** (et non *Failed*).
5. Si rien n'avait échoué : `alert` serait **Excluded**, `cleanup` tournerait quand même, run **Succeeded**.

## Repair run
### Ce qui est relancé
- Les tâches **non réussies** (échouées, annulées, sautées à cause d'un échec amont) **et toutes leurs dépendantes** ; les tâches réussies ne sont pas refaites.
- Chaque tâche repart **du début** : sans idempotence (`MERGE`, `overwrite`, `INSERT OVERWRITE`), risque de doublons.
- Avec les réglages **actuels** du job et des tâches (chemin de notebook corrigé, cluster modifié…) : on corrige le code, puis on répare.
- Les **paramètres** peuvent être surchargés dans la boîte de dialogue ; lors d'un repair suivant, vider clé et valeur pour revenir à l'original.
- Possible sur des tâches terminées alors que d'autres tournent encore ; une tâche en cours doit d'abord finir ou être complètement annulée.

### Limites
- Le **graphe** doit être identique à celui du run d'origine (pas d'ajout/suppression de tâche ni de dépendance).
- **Pas de repair d'une itération isolée** d'un For each : toute la tâche For each est relancée (toutes ses itérations).
- Jobs à **une seule tâche** : pas de repair, utiliser **Run now**.

### Comment
1. **Jobs & Pipelines → job → onglet Runs** ; ouvrir le run (colonne *Start time* ou vue matricielle).
2. **Repair run** ; vérifier la liste des tâches, ajuster les paramètres ; **Repair run**.
3. Suivre dans la matrice. Chaque repair a un **repair ID** ; la *Duration* couvre du premier run à la fin du dernier repair ; `{{job.repair_count}}` compte les repairs.

```bash
# API : POST /api/2.2/jobs/runs/repair
databricks jobs repair-run 987654 --json '{"rerun_all_failed_tasks": true, "job_parameters": {"bad_country": "none"}}'
# variantes : "rerun_tasks": ["per_country"], "rerun_dependent_tasks": true,
# "latest_repair_id": <id du dernier repair>   (champs à vérifier dans la référence API)
```

## Run, retry, repair : ne pas confondre
| | Retry | Repair run | Run now |
|---|---|---|---|
| Déclenché par | Automatique, sur la tâche | Un humain / l'API, après le run | Un humain / l'API / un trigger |
| Portée | La tâche en échec | Tâches non réussies + aval | Tout le job (ou un sous-ensemble choisi) |
| Réglages | Ceux du run en cours | Réglages **actuels** | Réglages actuels |
| Même run ? | Oui (même task run, `execution_count` +1) | Oui (même `run_id`, nouveau repair ID) | **Non**, nouveau run |

## Surveiller le DAG
- **Graph view** : DAG cliquable (détails, code, cluster, logs, métriques de chaque tâche).
- **Matrix view** : statut de chaque tâche sur les derniers runs ; survol = début, durée, cluster, statut.
- **Timeline view** : tâches longues et chevauchements ; pour le serverless, requêtes et query profiles.
- **List view** : statut, type, ressource, durée, dépendances, filtres.
- Bouton **Diagnose Error** (Genie Code) sur un run en échec ; panneau *Top 5 error types*.
- Avec UC : nombre de tables amont/aval (lignage) dans les détails du job et du run.

## Tableaux de comparaison / de décision
| Besoin | Réglage |
|---|---|
| Tâche qui doit toujours tourner (ménage, audit) | `ALL_DONE` |
| Tâche seulement en cas d'échec | `AT_LEAST_ONE_FAILED` (ou `ALL_FAILED`) |
| Consolider ce qui a réussi parmi N branches | `AT_LEAST_ONE_SUCCESS` ou `NONE_FAILED` |
| Ne rien faire si un parent a échoué | Défaut `ALL_SUCCESS` |
| Choisir une branche selon une valeur | If/else + `outcome` |
| Sauter une tâche sans la supprimer | `disabled: true` |
| Corriger et relancer après un échec | Repair run |

| Statut observé | Niveau | Cause typique |
|---|---|---|
| Upstream failed | Tâche | Parent en échec, Run if orienté succès |
| Excluded | Tâche | Run if orienté échec non rempli, branche If/else non prise |
| Disabled | Tâche | Désactivée, ou parent désactivé rendant la condition impossible |
| Skipped | **Run** | Max concurrent runs atteint, queue désactivée |
| Succeeded with failures | Run | Échecs internes, feuilles vertes |

## Pièges d'examen
- Croire qu'un échec amont arrête tout le run : les branches indépendantes continuent.
- Croire qu'une tâche aval en défaut tourne après un échec : **Upstream failed**.
- Confondre **Excluded** (tâche, compte comme réussi) et **Skipped** (run jamais démarré).
- Mettre `All done` sur une tâche de **publication** : elle publierait des données partielles.
- Penser que Run if peut tester une valeur métier : c'est le rôle d'If/else.
- S'étonner d'un run *Succeeded with failures* : une feuille `All done` a réussi.
- Relancer tout le job au lieu d'un **repair** ; ou espérer réparer une seule itération de For each.
- Croire que le repair reprend la tâche là où elle s'était arrêtée : elle repart **du début**.
- Croire que le repair utilise l'ancienne version du code : il prend les réglages **actuels**.
- Ajouter une tâche puis tenter de réparer un ancien run : le graphe doit être identique.

## Questions flash
1. Quelle est la condition Run if par défaut ?
<details><summary>Réponse</summary>

**All succeeded** (`ALL_SUCCESS`).
</details>

2. Une tâche en `At least one failed` dont aucun parent n'a échoué prend quel statut ?
<details><summary>Réponse</summary>

**Excluded**, qui compte comme réussi pour l'aval.
</details>

3. `None failed` vs `All done` ?
<details><summary>Réponse</summary>

`None failed` exige qu'aucun parent n'ait échoué et qu'au moins un ait tourné ; `All done` tourne dès que tous sont terminés, quelle que soit l'issue.
</details>

4. Quand un run est-il *Succeeded with failures* ?
<details><summary>Réponse</summary>

Quand des tâches ont échoué mais que **toutes les tâches feuilles** ont réussi.
</details>

5. Un parent est *Upstream canceled* : succès ou échec pour l'aval ?
<details><summary>Réponse</summary>

**Échec**.
</details>

6. Que relance un repair run ?
<details><summary>Réponse</summary>

Les tâches non réussies et leurs dépendantes, depuis le début, avec les réglages actuels.
</details>

7. Peut-on réparer un job à une seule tâche ?
<details><summary>Réponse</summary>

Non : il faut **Run now**.
</details>

8. Un parent désactivé, aval en `All done` : l'aval tourne-t-il ?
<details><summary>Réponse</summary>

Oui : un parent désactivé est considéré comme **terminé**.
</details>

9. Pendant combien de temps l'historique des runs est-il visible dans l'UI ?
<details><summary>Réponse</summary>

**60 jours**.
</details>

## Sources
- https://docs.databricks.com/aws/en/jobs/run-if
- https://docs.databricks.com/aws/en/jobs/disabled-tasks
- https://docs.databricks.com/aws/en/jobs/configure-task — désactiver, cloner, supprimer une tâche
- https://docs.databricks.com/aws/en/jobs/monitor — statuts de run, feuilles, vues, 60 jours
- https://docs.databricks.com/aws/en/jobs/repair-job-failures
- https://docs.databricks.com/aws/en/jobs/dynamic-value-references — valeurs de `result_state`
- https://docs.databricks.com/aws/en/jobs/control-flow
- https://docs.databricks.com/api/jobs/v2/create-job — `depends_on`, `run_if`, 1 000 tâches
