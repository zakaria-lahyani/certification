# Concurrence, permissions et suivi des jobs — Databricks DE Associate
> Fiche détaillée du sujet « Concurrence » de la mind map de [04 — Lakeflow Jobs](../04-lakeflow-jobs.md). Section(s) du guide officiel : **Section 4 — Working with Lakeflow Jobs** (planification et exécution des jobs), **Section 6 — Troubleshooting, Monitoring, and Optimization** (suivi des runs, tables système) et **Section 7 — Governance and Security** (permissions, identité d'exécution).

## L'essentiel en 5 lignes
- **Max concurrent runs** (`max_concurrent_runs`) = nombre de **runs simultanés du job** : **1 par défaut**, **1 000 max**, `0` = tous les nouveaux runs sautés.
- Limite atteinte : avec la **file d'attente** (`queue.enabled`, défaut des jobs créés dans l'UI depuis le 15 avril 2024) le run attend jusqu'à **48 h** ; sans file, il est **Skipped**.
- Permissions cumulatives : **CAN VIEW** (voir) < **CAN MANAGE RUN** (lancer, annuler) < CAN EDIT (Beta) < **CAN MANAGE** (modifier, gérer les droits, pause) < **IS OWNER** (un seul, jamais un groupe).
- **Run as** = l'identité dont les droits s'appliquent au run ; par défaut le **créateur** ; en prod, un **service principal** (il faut CAN MANAGE / IS OWNER + le rôle *Service Principal User*).
- Suivi : UI (60 jours d'historique), **tags** de job (25 max, propagés aux job clusters), tables **`system.lakeflow`** (395 jours, régionales, latence ~1 h) jointes à `system.billing.usage` pour les coûts.

## Max concurrent runs
| Valeur | Effet |
|---|---|
| `1` (défaut) | Jamais deux runs du job en même temps |
| `N` (jusqu'à 1 000) | Jusqu'à N runs simultanés (attention aux écritures concurrentes sur les mêmes tables) |
| `0` | Tout nouveau run est sauté |

- UI : **Job details → Advanced settings → Edit concurrent runs**.
- Ce réglage ne limite **pas** le parallélisme des **tâches** à l'intérieur d'un run (géré par le DAG) ni les itérations d'un For each (`concurrency`).
- Plafonds automatiques : job contenant une **tâche pipeline** → **1** run concurrent (un pipeline = une mise à jour à la fois) ; job **continu** → **1**.
- Augmenter la concurrence a du sens pour des runs **indépendants** (ex. un run par fichier ou par paramètre `country`), pas pour un job qui réécrit les mêmes tables.

## File d'attente (queue)
- Activée → un run qui ne peut pas démarrer passe en **Queued** et attend **jusqu'à 48 h** ; il démarre dès qu'une place se libère.
- Un run est mis en file quand il atteint : la limite de **runs actifs concurrents du workspace**, la limite de **runs de tâches Run Job concurrents**, ou le **`max_concurrent_runs` du job**.
- Désactivée → le run est **Skipped** (code de terminaison `MAX_CONCURRENT_RUNS_EXCEEDED` dans les tables système). Exception : les triggers **job completion** conservent les complétions prêtes jusqu'à ce qu'un run puisse partir.
- Réglage **de niveau job** : *Job details → Advanced settings → Queue*. Défaut **activé** pour les jobs créés dans l'UI après le **15 avril 2024** ; dans l'API ou un bundle, l'écrire explicitement.
- Option de notification : *Mute notifications for skipped runs* (`no_alert_for_skipped_runs`).

```yaml
resources:
  jobs:
    hourly_load:
      name: hourly-load
      max_concurrent_runs: 1
      queue: { enabled: true }      # le run suivant attend au lieu d'être Skipped
```

| Situation | Résultat |
|---|---|
| Run horaire de 75 min, max = 1, queue **off** | Run suivant **Skipped** |
| Même chose, queue **on** | Run suivant **Queued**, démarre à la fin du précédent |
| Même chose, max = 2 | Deux runs **se chevauchent** |

Autres limites : Databricks Free Edition limite à **5 tâches de job concurrentes** par compte ; les quotas de runs actifs par workspace figurent sur la page *Resource limits* (valeurs à vérifier, hors périmètre).

## Permissions des jobs
| Niveau (cumulatif) | Permet |
|---|---|
| **CAN VIEW** | Voir résultats, détails, historique et statut des runs |
| **CAN MANAGE RUN** | + **lancer** (y compris avec d'autres paramètres) et **annuler** des runs |
| CAN EDIT (**Beta**) | + modifier réglages et tâches ; **pas** changer le *Run as*, supprimer le job ni gérer les droits. Seulement pour les jobs rangés dans des dossiers workspace |
| **CAN MANAGE** | + modifier la définition, **voir et modifier les permissions**, mettre en **pause / reprendre** le planning, gérer les triggers et notifications |
| **IS OWNER** | Propriétaire ; identité **Run as par défaut** |

- **Owner** : le créateur par défaut ; **un seul** owner par job ; un **utilisateur ou un service principal**, **jamais un groupe** ; seul un **admin workspace** change l'owner.
- **Admins workspace** : CAN MANAGE sur tous les jobs par défaut ; peuvent changer owner et *Run as* (restreignable par l'account admin via `RestrictWorkspaceAdmins`).
- UI : job → **Permissions** (ou *Edit permissions*) → ajouter utilisateur / groupe / SP et niveau.
- Le contrôle d'accès couvre les jobs de l'UI et leurs runs ; pas les workflows de notebooks (`dbutils.notebook.run`) ni les runs soumis par API (`runs/submit`), sauf `access_control_list` explicite.
- Sortie d'une tâche notebook dans l'UI : visible seulement par ceux qui ont accès au notebook ; via l'API, visible par l'appelant.
- Logs du driver Spark : **CAN MANAGE** seulement par défaut.
- Jobs déployés par **bundle** : en lecture seule dans l'UI (`edit_mode: UI_LOCKED`) ; on peut les déconnecter de la source pour les éditer, mais les changements ne remontent pas au bundle.

```yaml
resources:
  jobs:
    daily_sales:
      permissions:
        - { level: CAN_VIEW, group_name: analysts }
        - { level: CAN_MANAGE_RUN, group_name: data-ops }
        - { level: CAN_MANAGE, group_name: data-engineers }
```

Bonnes pratiques (moindre privilège) : **CAN VIEW** pour ceux qui surveillent, **CAN MANAGE RUN** pour ceux qui lancent/arrêtent, CAN EDIT / CAN MANAGE / IS OWNER seulement aux personnes de confiance, car elles peuvent de fait **exécuter du code sous l'identité Run as**.

## Run as
- L'identité dont les **droits UC**, l'accès aux **secrets** et aux **computes** s'appliquent pendant le run. Par défaut : le **créateur** du job.
- **Run now** s'exécute sous le *Run as*, pas sous l'utilisateur qui clique.
- Qui peut le changer : **CAN MANAGE** ou **IS OWNER** sur le job ; on peut choisir **soi-même** ou un **service principal** sur lequel on a le rôle **Service Principal User** (`servicePrincipal/user`). Les admins workspace peuvent choisir n'importe quel utilisateur ou SP.
- **Groupe** possible s'il s'agit d'un **groupe de compte** assigné au workspace (pas un groupe local, ni `admins`, `users`, `account users`) ; il faut en être **membre** (ou avoir la permission *Assume*) ; le groupe lui-même doit avoir accès aux notebooks et fichiers du job.
- Exception : une tâche sur un cluster en **dedicated access mode** assigné à un autre principal s'exécute sous ce principal.
- Certains droits ne sont vérifiés **qu'au runtime** : retirer un privilège en cours de run peut le faire échouer.
- Pourquoi un SP en prod : un job sous un utilisateur **casse** quand l'utilisateur quitte l'entreprise ou change de droits ; un SP est stable et auditable.

```yaml
resources:
  jobs:
    daily_sales:
      run_as:
        service_principal_name: "6f2b1c9e-0000-4000-8000-000000000000"   # application ID du SP
        # ou user_name: someone@example.com (un non-admin ne peut mettre que son propre e-mail)
        # ou group_name: <groupe de compte assigné au workspace>
```

Droits que le *Run as* doit posséder selon le contexte :

| Contexte | Droits du Run as |
|---|---|
| Lire / écrire des tables | `USE CATALOG`, `USE SCHEMA`, `SELECT` / `MODIFY`… |
| Trigger **table update** | `SELECT` sur chaque table + `USE CATALOG` + `USE SCHEMA` |
| Tâche **SQL / dbt / Dashboard** | **CAN USE** sur le warehouse |
| Trigger **job completion** (Beta) | CAN VIEW sur les jobs amont |
| Compute policy / serverless rate-limited | Permission d'utiliser la policy |

## Tags de job
- Étiquettes **clé seule** ou **clé-valeur** (*Job details → Tags*) ; **25 tags max** par job.
- Servent à **filtrer la liste des jobs** et sont **propagés aux job clusters** créés pendant les runs → visibles dans `custom_tags` de `system.billing.usage` pour l'attribution des coûts.
- Pour le **serverless**, l'attribution passe par une **usage policy** (ex-budget policy) qui applique des tags personnalisés.
- Jamais de données sensibles (PII, mots de passe) dans les tags.

```yaml
tags:
  team: finance
  cost_center: "cc-1234"
  env: prod
```

## Suivre les jobs
### Dans l'UI
- **Jobs & Pipelines** : résultat des **5 derniers runs** par job ; onglet **Runs** (vues matrice, liste, timeline, graphe), graphique *Finished runs* sur **48 h**, *Top 5 error types*.
- Historique des runs conservé **60 jours** : exporter au-delà (HTML de notebook, `cluster_log_conf` pour les logs) ou s'appuyer sur les tables système.

### Tables système `system.lakeflow`
| Table | Type | Contenu | Rétention |
|---|---|---|---|
| `jobs` | SCD2 | Définitions de jobs (nom, tags, `run_as`, triggers…) | 395 j |
| `job_tasks` | SCD2 | Définitions de tâches | 395 j |
| `job_run_timeline` | Immuable | Runs de jobs (`run_id`, `result_state`, `termination_code`, `trigger_type`, `run_type`, `compute_ids`…) | 395 j |
| `job_task_run_timeline` | Immuable | Runs de tâches | 395 j |
| `pipelines` | SCD2 | Définitions de pipelines | Indéfinie |
| `pipeline_update_timeline` | Immuable | Mises à jour de pipelines | 395 j |

- Ancien nom du schéma : `system.workflow` (même contenu). Tables **régionales** (tous les workspaces du compte dans la région) ; latence typique **< 1 h**.
- Accès : les account admins voient tout ; les autres via les vues `system.lakeflow_by_principal` (lignes des jobs où ils ont au moins CAN VIEW).
- **SCD2** : une nouvelle ligne à chaque modification ; suppression = ligne avec `delete_time` ; état courant = dernière ligne par `change_time`, **puis** filtrer les supprimés.
- `job_id` n'est unique **que dans un workspace** : joindre sur (`workspace_id`, `job_id`).
- Timeline : un run de plus d'une heure produit **plusieurs lignes horaires** ; `result_state` et `termination_code` ne sont remplis que sur la **dernière tranche**.
- `result_state` : `SUCCEEDED`, `FAILED`, `SKIPPED`, `CANCELLED`, `TIMED_OUT`, `ERROR`, `BLOCKED`. `trigger_type` : `CRON`, `PERIODIC`, `FILE_ARRIVAL`, `TABLE`, `CONTINUOUS`, `ONETIME`, `ONETIME_RETRY`, `RUN_JOB_TASK`, `MODEL`, `MULTIPLE`. `run_type` : `JOB_RUN`, `SUBMIT_RUN`, `WORKFLOW_RUN`.

```sql
-- Runs en échec sur 7 jours
SELECT workspace_id, job_id, run_id, result_state, termination_code, period_end_time
FROM system.lakeflow.job_run_timeline
WHERE period_start_time >= current_timestamp() - INTERVAL 7 DAYS
  AND result_state IN ('FAILED', 'ERROR', 'TIMED_OUT');

-- Version courante des jobs (dernière ligne, puis exclusion des supprimés)
SELECT * FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY workspace_id, job_id ORDER BY change_time DESC) AS rn
  FROM system.lakeflow.jobs
) WHERE rn = 1 AND delete_time IS NULL;

-- DBU consommés par job sur 30 jours
SELECT usage_metadata.job_id, SUM(usage_quantity) AS dbus
FROM system.billing.usage
WHERE billing_origin_product = 'JOBS' AND usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY usage_metadata.job_id
ORDER BY dbus DESC;
```
- Coût en dollars : joindre `system.billing.list_prices` (SKU + fenêtre de prix). `usage_metadata.job_id` n'est rempli que pour le **job compute** et le **serverless** ; sur all-purpose, le coût est approximatif.
- Runs skippés pour concurrence : `termination_code = 'MAX_CONCURRENT_RUNS_EXCEEDED'`.

## Tableaux de comparaison / de décision
| Besoin | Réglage |
|---|---|
| Run en retard doit attendre au lieu d'être perdu | **Queue** activée, max = 1 |
| Plusieurs runs indépendants en parallèle | `max_concurrent_runs` > 1 |
| Arrêter temporairement tout nouveau run | **Pause** du trigger (ou `max_concurrent_runs: 0`) |
| Équipe qui lance et annule seulement | **CAN MANAGE RUN** |
| Équipe qui surveille | **CAN VIEW** |
| Équipe qui modifie le job et ses droits | **CAN MANAGE** |
| Job de prod robuste aux départs | *Run as* = **service principal** |
| Refacturer les coûts par équipe | **Tags** (job clusters) / **usage policy** (serverless) + `system.billing.usage` |
| Historique au-delà de 60 jours | Tables `system.lakeflow` (395 jours) |

| Niveau | Voir | Lancer / annuler | Modifier tâches | Droits / pause | Changer Run as |
|---|---|---|---|---|---|
| CAN VIEW | ✔ | | | | |
| CAN MANAGE RUN | ✔ | ✔ | | | |
| CAN EDIT (Beta) | ✔ | ✔ | ✔ | | |
| CAN MANAGE | ✔ | ✔ | ✔ | ✔ | ✔ (soi ou SP avec rôle SP User) |
| IS OWNER | ✔ | ✔ | ✔ | ✔ | ✔ |

## Pièges d'examen
- Voir des runs **Skipped** et augmenter le timeout : la cause est la concurrence sans file d'attente.
- Passer `max_concurrent_runs` à 2 pour « rattraper » un run long : chevauchement et conflits d'écriture ; activer la **queue**.
- Croire que `max_concurrent_runs` parallélise les tâches d'un run.
- Croire qu'un job avec tâche pipeline peut avoir plusieurs runs concurrents.
- Donner **CAN MANAGE** à qui doit seulement lancer : **CAN MANAGE RUN**.
- Rendre un **groupe** owner : impossible.
- Croire qu'un *Run now* s'exécute avec les droits de l'utilisateur qui clique : c'est le **Run as**.
- Choisir un SP en *Run as* sans le rôle **Service Principal User** : refusé.
- Mettre des secrets ou des PII dans les tags.
- Chercher un run de plus de 60 jours dans l'UI : passer par `system.lakeflow`.
- Joindre les tables système sur `job_id` seul : il faut aussi `workspace_id`.

## Questions flash
1. Valeur par défaut et maximum de `max_concurrent_runs` ?
<details><summary>Réponse</summary>

**1** par défaut, **1 000** maximum (`0` = tout nouveau run sauté).
</details>

2. Durée maximale d'attente d'un run en file ?
<details><summary>Réponse</summary>

**48 heures**.
</details>

3. Quel statut pour un run qui arrive pendant un run actif, max = 1, queue désactivée ?
<details><summary>Réponse</summary>

**Skipped**.
</details>

4. Niveau minimal pour lancer et annuler des runs ?
<details><summary>Réponse</summary>

**CAN MANAGE RUN**.
</details>

5. Un groupe peut-il être owner d'un job ? *Run as* ?
<details><summary>Réponse</summary>

Owner : **non**. *Run as* : oui s'il s'agit d'un groupe de compte assigné au workspace dont on est membre.
</details>

6. Que faut-il pour mettre un service principal en *Run as* ?
<details><summary>Réponse</summary>

**CAN MANAGE** ou **IS OWNER** sur le job et le rôle **Service Principal User** sur le SP.
</details>

7. Combien de tags par job, et où sont-ils propagés ?
<details><summary>Réponse</summary>

**25** max ; propagés aux **job clusters** (donc aux données de facturation).
</details>

8. Rétention des tables `system.lakeflow.job_run_timeline` ?
<details><summary>Réponse</summary>

**395 jours** (contre 60 jours d'historique dans l'UI).
</details>

9. Comment repérer les runs sautés pour concurrence dans les tables système ?
<details><summary>Réponse</summary>

`termination_code = 'MAX_CONCURRENT_RUNS_EXCEEDED'` (`result_state = 'SKIPPED'`).
</details>

## Sources
- https://docs.databricks.com/aws/en/jobs/configure-job — max concurrent runs, queue 48 h, tags
- https://docs.databricks.com/aws/en/jobs/triggers — concurrence et runs sautés
- https://docs.databricks.com/aws/en/jobs/privileges — niveaux, owner, Run as, admins
- https://docs.databricks.com/aws/en/jobs/pipeline — 1 run concurrent avec une tâche pipeline
- https://docs.databricks.com/aws/en/jobs/continuous — 1 run pour un job continu
- https://docs.databricks.com/aws/en/jobs/monitor — vues, 60 jours, jobs déployés par bundle
- https://docs.databricks.com/aws/en/admin/system-tables/jobs — tables `system.lakeflow`, requêtes, coûts
- https://docs.databricks.com/aws/en/jobs/run-serverless-jobs — usage policies
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations — 5 tâches concurrentes
- https://docs.databricks.com/api/jobs/v2/create-job — `max_concurrent_runs` (≤ 1 000), `tags` (25), `queue`, `run_as`
