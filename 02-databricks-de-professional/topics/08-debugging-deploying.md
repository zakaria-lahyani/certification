# 8. Debugging and Deploying — 10 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-08)

~6 questions. Deux réflexes : **le bon outil de diagnostic pour le bon symptôme**, et **les bundles pour déployer**.
- Les bases (Spark UI, statuts de run, codes d'erreur cluster, anatomie d'un bundle, variables, modes, CLI, Git folders) sont dans les fiches Associate : [05 — CI/CD](../../01-databricks-de-associate/topics/05-cicd.md) et [06 — Troubleshooting](../../01-databricks-de-associate/topics/06-troubleshooting-optimization.md).
- Cette fiche va **plus loin** : scénarios d'erreur, repair en profondeur, bundles Python avec wheel, `generate` / `bind`, Git folder de prod.

## Le principe
- **En une phrase :** diagnostiquer avec l'outil adapté au compute et à la période, réparer seulement ce qui a cassé, déployer jobs et code par un bundle.
- **L'image à retenir :** un garage. Le carnet d'entretien (tables système) raconte des mois ; la valise de diagnostic (Spark UI ou query profile) lit la panne du jour. Le garagiste ne change que la pièce cassée et ce qui en dépend (repair). Les voitures neuves sortent de l'usine selon un plan (bundle), jamais bricolées à la main.
- **La question à se poser à l'examen :** un run ou des mois ? compute classique ou serverless ? qui exécute (`run_as`) ? faut-il livrer seulement du code, ou aussi les jobs ?

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Job **serverless** lent, temps par opérateur, pruning | **Query profile** (pas de Spark UI en serverless) |
| Une tâche Spark 30× plus longue que les autres (classique) | Spark UI → Stages → *Summary Metrics* : **skew** |
| Tendance d'échecs sur 3 à 6 mois, 300 jobs | `system.lakeflow.job_task_run_timeline` (395 jours) |
| Cluster qui ne démarre pas, init script suspect | **Event log** + logs d'init livrés (log delivery configurée **avant**) |
| OOM du driver après `collect()` / `toPandas()` | Rester distribué (pas plus de workers) |
| `PERMISSION_DENIED` en job, pas en interactif | `GRANT` à l'identité **`run_as`** (souvent un SP) |
| `ModuleNotFoundError` en job, pas en interactif | Déclarer et épingler la librairie de la **tâche** (`libraries`) ou dans l'**environment** serverless (`environment_key` + `dependencies`) |
| Clés de `groupBy` d'un stream modifiées | **Nouveau checkpoint** + backfill |
| `ConcurrentAppendException` sur deux `MERGE` | Prédicat de partition **disjoint** |
| Dernière tâche en échec à cause d'un paramètre | **Repair run** + surcharge du job parameter |
| Job d'une seule tâche, ou graphe modifié | **Run now** (pas de repair) |
| 2e appel `runs/repair` sur le même run | Ajouter **`latest_repair_id`** |
| Job créé dans l'UI, à passer en bundle | `generate` → `bind` → `plan` → `deploy` |
| Seulement pousser des notebooks en prod | Git folder de prod en **Can Run**, `repos update` par la CI |
| Jobs + pipelines + code sur dev / staging / prod | **Bundle** avec un target par workspace |
| Job déployé par bundle qui ne se déclenche jamais à l'heure | Target en `mode: development` (schedules en pause) : déployer en **`mode: production`** |

## Fiches détaillées par sujet
- [Diagnostic](08-debugging-deploying/01-diagnostic.md) — quel outil pour quel symptôme : Spark UI (skew, spill, executors), driver logs, event log du compute, log delivery, query profile, tables système, event log du pipeline
- [Erreurs](08-debugging-deploying/02-erreurs.md) — OOM driver / executor, permissions et `run_as`, schema mismatch, checkpoint incompatible, conflits d'écriture Delta, idempotence
- [Repair run](08-debugging-deploying/03-repair-run.md) — tâches relancées, surcharge des job parameters, contraintes, API `runs/repair` et `latest_repair_id`, CLI `repair-run`, alternatives (Run now, retries)
- [Bundles](08-debugging-deploying/04-bundles.md) — validate / plan / deploy / run / destroy, modes development / production, état et lock, ressources UC, `generate` + `bind`, `run_as`, CI OIDC / M2M, erreurs de déploiement
- [Git folders](08-debugging-deploying/05-git-folders.md) — flux admin / user / merge, Git folder de prod en Can Run, `repos update` branche / tag, jobs à source Git, bundles recommandés

## Ce qu'il faut maîtriser

**Objectifs officiels :**
1. Trouver l'info de diagnostic pertinente : **Spark UI, logs de cluster, tables système, query profile**.
2. Analyser l'erreur et réparer le run : **repair run** + **surcharge de paramètres**.
3. Déployer avec les **Declarative Automation Bundles** (ex-Databricks Asset Bundles).
4. CI/CD Git avec les **Git folders** (ex-Repos) pour déployer notebooks et code.

### 1. Sources de diagnostic : laquelle pour quelle question ?

| Source | Ce qu'elle montre | Compute | Rétention |
|---|---|---|---|
| **Task run details** | Message d'erreur, paramètres résolus, liens vers logs et Spark UI | Tous | Page du run (UI des runs : 60 jours) |
| **Spark UI** | Un run : stage le plus long, skew (Max ≥ 1,5 × p75), spill, GC, executors perdus | **Classique** | Vie du compute (perdue au restart) |
| **Driver logs** (stdout, stderr, log4j) | `print`, stack traces, `OutOfMemoryError` | Classique | Vie du compute |
| **Event log du compute** | Création, resize, perte de spot, **raison de terminaison** | Classique | **60 jours** |
| **Cluster log delivery** | Logs driver, workers, events et **init scripts** persistés, toutes les **5 min** | Classique | Stockage cible (**Volume UC** recommandé) |
| **Metrics** / `system.compute.node_timeline` | CPU, mémoire, réseau par nœud, chaque minute | Classique | Onglet / table système |
| **Query profile** | Opérateurs, fichiers élagués, spill, insights `DATA_SKEW`… | **Warehouse, serverless** | Export JSON pour le garder |
| `system.query.history` | Requêtes en échec, durée, `query_source.job_info.job_id` | Warehouse, serverless, pipelines | Table système |
| `system.lakeflow.*` | Tendances : `result_state`, `termination_code` | Tous | **395 jours** |
| **Event log du pipeline** | Erreurs, expectations, lineage (`event_log()`) | Pipelines | Table d'event log |

- Démarche : **Task run details** → Spark UI (classique) ou query profile (serverless / SQL) → event log + logs d'init si le compute ne démarre pas → tables système si c'est récurrent.
- ⚠️ Les logs d'init script d'un cluster qui n'a jamais démarré n'existent que si la **log delivery était configurée avant l'échec**.
- ⚠️ Volume comme destination de logs : compute UC *Standard*, ou *Dedicated* assigné à un **user** (pas à un groupe), avec `READ VOLUME` + `WRITE VOLUME`.
- `statement_text` de `system.query.history` est `<REDACTED>` sauf pour les account admins et le groupe `databricks_pii_access`.
- Requêtes SQL types (taux d'échec, tâches les plus en échec) et détails : [01-diagnostic](08-debugging-deploying/01-diagnostic.md).

### 2. Erreurs classiques : symptôme → où regarder → correctif

| Symptôme / message | Où regarder | Cause | Correctif |
|---|---|---|---|
| *The spark driver has stopped unexpectedly*, `OutOfMemoryError` (log4j du driver) | Driver logs, event log | `collect()`, `toPandas()`, gros broadcast | Rester distribué, driver plus gros. **Pas plus de workers** |
| `ExecutorLostFailure`, *Container killed… exceeding memory limits* | Spark UI → Executors, Stages | Partitions trop grosses, skew, UDF, état streaming | `shuffle.partitions=auto`, AQE / salting, plus de mémoire **par cœur** |
| 1 tâche à 20 min, médiane à 20 s | Stage → Summary Metrics | **Skew** | Join : AQE skew join, broadcast. `groupBy` : salting |
| `PERMISSION_DENIED`, *User does not have USE SCHEMA…* | Identité **Run as** du job | Le `run_as` (souvent un SP) n'a pas les droits UC | `GRANT` au SP, pas au développeur |
| `DELTA_METADATA_MISMATCH` (*schema mismatch*) | Message | Colonne ajoutée à la source | `mergeSchema` / évolution de schéma |
| `DELTA_FAILED_TO_MERGE_FIELDS` | Message | **Type** incompatible | `CAST`, ou corriger la source |
| Stream qui ne redémarre pas après un changement de code | Driver logs | Changement **interdit** avec le même checkpoint (voir sous le tableau) | **Nouveau checkpoint** + backfill |
| `ConcurrentAppendException` | Message, `DESCRIBE HISTORY` | Une autre écriture a ajouté des fichiers que l'opération a lus | Conditions **disjointes** (prédicat de partition dans le `MERGE`) |
| `ConcurrentTransactionException` | Config des streams | **Deux streams partagent un checkpoint** | Un checkpoint par requête |
| Doublons après une relance | Données | Tâche non idempotente rejouée depuis le début | `MERGE`, `replaceWhere`, `txnAppId` / `txnVersion` |
| Cluster *Terminated* au démarrage | Event log → code | Quota, capacité, init script, réseau | Codes : [fiche Associate 06](../../01-databricks-de-associate/topics/06-troubleshooting-optimization.md) |

- **Checkpoint** : interdit de changer les clés de `groupBy`, les clés de dédup, le type de jointure stream-stream, le schéma d'état, la source ou le sink. Autorisé : ajouter un filtre, changer le trigger ou un rate limit. Le nouveau checkpoint fait repartir le stream de zéro.
- **Row-level concurrency** : automatique si **DBR 14.3 LTS+**, table **non partitionnée** (Liquid Clustering compatible) et **deletion vectors**. Les conflits se jugent alors à la ligne.
- Autres cas (`ModuleNotFoundError`, `ConcurrentDeleteReadException`, `MetadataChangedException`), sous-cas et exemples : [02-erreurs](08-debugging-deploying/02-erreurs.md).

### 3. Repair run en profondeur
**Règles**
- Le repair relance les tâches **non réussies et leurs dépendantes**, dans le **même run**, avec les **réglages actuels** du job : on corrige, puis on répare. Chaque tâche repart **du début**.
- Les job parameters saisis dans la boîte **remplacent** ceux du run d'origine, pour la réparation seulement. Un **job parameter gagne** sur un task parameter de même clé ; les tâches à paramètres en liste (wheel) le lisent via `{{job.parameters.run_date}}`.
- Pas de repair pour : job d'**une seule tâche**, tâche **encore en cours**, **graphe modifié** (tâche ajoutée, retirée, dépendance changée), **itération isolée** d'un For each.
- Une tâche désactivée n'est relancée que si on la met dans `rerun_tasks`. La réparation d'un run terminé crée une nouvelle instance de job cluster.

**API `POST /api/2.2/jobs/runs/repair`** (réponse : `repair_id`)
- `rerun_tasks` (liste de `task_key`) **ou** `rerun_all_failed_tasks: true` : **exclusifs**.
- `rerun_dependent_tasks: true` : relance aussi les dépendantes des tâches de `rerun_tasks`, **même réussies**. La référence API le déclare aussi combinable avec `rerun_all_failed_tasks`.
- `latest_repair_id` : inutile à la 1re réparation, **obligatoire ensuite**.
- `job_parameters`, `pipeline_params` (`full_refresh`, `full_refresh_selection`…), `performance_target`.

**CLI** : `databricks jobs repair-run RUN_ID` a des flags pour `--rerun-all-failed-tasks`, `--rerun-dependent-tasks`, `--latest-repair-id`. Pas de flag pour `rerun_tasks` ni pour les paramètres : `--json @repair.json`, avec `run_id` **dans le JSON**.

| Situation | Action |
|---|---|
| Tâche en échec dans un job multi-tâches, cause corrigée | **Repair run** (+ surcharge si mauvais paramètre) |
| Job à une seule tâche, ou graphe modifié | **Run now** |
| Tâche **réussie** aux données fausses, à relancer avec l'aval | API `rerun_tasks` + `rerun_dependent_tasks: true` |
| Une partie du DAG, sans échec | **Run now** avec `only` / `bundle run --only task+` |
| Erreurs transitoires fréquentes | **Retries** sur la tâche |

Champs, exemples JSON, job cluster, durée affichée, jobs continus : [03-repair-run](08-debugging-deploying/03-repair-run.md).

### 4. Declarative Automation Bundles au niveau Pro
Rappels (fiche Associate) : `bundle` / `include` / `variables` / `resources` / `targets`, priorité `--var` > `BUNDLE_VAR_` > `variable-overrides.json` > target > `default`, cycle validate → deploy → run.

**Projet Python avec wheel** (exemple complet dans le lab, étapes 2 à 5)
- `artifacts` (`type: whl`, `build: uv build --wheel`) : c'est **`deploy`** qui lance le build, puis l'upload sous `artifacts/.internal/`. `validate` ne construit rien.
- Serverless : le wheel est une dépendance de l'**environment** du job, et la tâche doit porter **`environment_key`**. Classique : `libraries: - whl: ../dist/*.whl`.
- Ancien wheel exécuté malgré un nouveau code : `dynamic_version: true` ou preset `artifacts_dynamic_version`.
- Un bundle déploie aussi **schémas, volumes, pipelines**, dashboards, apps… `bundle destroy` supprime les schémas et volumes déclarés, sauf `lifecycle.prevent_destroy: true`.

**Deux identités**
- **Déploiement** : celle qui lance le CLI (en CI : un SP, par fédération OIDC ou OAuth M2M).
- **Exécution** : `run_as` (`user_name`, `service_principal_name`). Un non-admin ne met que **son propre email** en `user_name`.
- Mettre un SP en `run_as` : déployer avec ce SP, ou avoir le rôle **« Service principal: User »** sur ce SP. Le rôle *Manager* ne suffit pas ; **CAN_USE** concerne les policies, warehouses et tokens.

| `mode: development` | `mode: production` |
|---|---|
| Préfixe `[dev <short_name>]` + tag `dev` | Noms inchangés, pipelines `development: false` vérifié |
| **Schedules et triggers en pause** | Branche Git = `git.branch` du target (`--force` pour passer outre) |
| Runs concurrents autorisés, **lock désactivé** | Lock actif (`--force-lock` seulement après un deploy planté) |
| `--cluster-id` autorisé | **Aucun override de cluster** ; SP recommandé en `run_as` |

**Commandes avancées**
- `bundle plan -t prod` : affiche `create` / `update` / `delete` **sans rien changer**.
- `bundle deploy --auto-approve` (CI, changements destructifs) ; `--fail-on-active-runs` (refus si un run tourne).
- `bundle run <clé> --params k=v` lance la version **déjà déployée** ; `--only` pour un sous-ensemble ; `--restart` annule et relance.
- `bundle generate job --existing-job-id <id>` : YAML + code d'un job existant (tâches notebook seulement) ; `--bind` pour lier dans la foulée.
- `bundle deployment bind <clé> <id>` : inscrit dans l'**état** du bundle que la clé YAML = cette ressource existante. Le deploy suivant la **met à jour** (même ID, historique gardé, données non recréées). ID : numérique (job), UUID (pipeline), `catalog.schema` (schéma).
- ⚠️ **Deploy avant bind = job en double** : le deploy reconnaît les ressources par l'ID de l'état, jamais par le nom.
- Même job dans deux workspaces : `bind my_job <dev_id> -t dev` puis `bind my_job <prod_id> -t prod`.

**Déployer depuis la CI** : fédération OIDC recommandée (`DATABRICKS_AUTH_TYPE: github-oidc`, `id-token: write`, aucun secret stocké) ou OAuth M2M (`DATABRICKS_CLIENT_SECRET`). Workflow complet : [04-bundles](08-debugging-deploying/04-bundles.md) et [fiche Associate 05](../../01-databricks-de-associate/topics/05-cicd.md).

### 5. CI/CD avec les Git folders (ex-Repos)

| Flux | Qui | Quoi |
|---|---|---|
| **User** | Chaque dev | Clone dans `/Workspace/Users/<email>/`, **sa** branche de feature, Commit & Push |
| **Merge** | Dev + relecteurs | PR **chez le provider Git**, merge dans la branche de déploiement |
| **Admin** | Admin | **Git folder de prod** hors des dossiers utilisateurs (ex. `/Workspace/Production/sales_etl`), avec un **SP** qui a un Git credential |

- Git folder de prod : **Can Run** pour les utilisateurs (et un SP qui ne fait qu'exécuter), *Can View* optionnel. Le **SP de la CI** qui lance `repos update` a **Can Manage** (pull et changement de branche = CAN MANAGE). Seuls admins et SP le modifient.
- Mise à jour **par automatisation** : `databricks repos update /Workspace/Production/sales_etl --branch main` (ou `--tag v1.4.0`) depuis la CI, ou job SDK `w.repos.update(repo_id, branch="main")`.
- **Job à source Git** (`git_source` + **un seul** de branche / tag / commit) : snapshot au début du run, **même commit pour toutes les tâches**.
- **Recommandation Databricks** : **bundles** pour la CI/CD. Le Git folder de prod suffit pour **seulement pousser du code**.

| Besoin | Bundle | Git folder de prod | Job à source Git |
|---|---|---|---|
| Déployer jobs, pipelines, permissions, schedules | ✅ | ❌ (code seulement) | ❌ (code seulement) |
| Plusieurs workspaces dev / staging / prod | ✅ targets | Un Git folder par workspace | Une config par job |
| Version exacte du code par run | ✅ (fichiers déployés) | Dernier `update` | ✅ commit par run |
| Revue des changements d'infra | ✅ YAML dans la PR | ❌ | ❌ |

## Mind map
```mermaid
mindmap
  root((Debug et Deploy))
    Diagnostic
      Spark UI classique skew spill
      Logs driver livrés en Volume
      Event log compute 60 jours
      Query profile serverless
      Tables système 395 jours
      Event log pipeline
    Erreurs
      OOM driver collect
      OOM executor partitions
      Permission run as SP
      Schéma incompatible
      Checkpoint à refaire
      Écritures disjointes
    Repair run
      Non réussies et aval
      Surcharge job parameters
      Au moins deux tâches
      Pas d'itération For each
      latest repair id
      CLI repair run json
    Bundles
      Wheel construit au deploy
      Environment key serverless
      Generate puis bind
      Plan avant deploy
      Run as contre déployeur
      CI OAuth M2M OIDC
    Git folders
      Branche par dev
      PR chez le provider
      Prod folder Can Run
      repos update branche tag
      Bundles recommandés
```

## Cheat codes
- **« Une run → Spark UI ; des mois → tables système ; serverless → query profile »**
  On choisit l'échelle et le type de compute avant l'outil.
- **« Collect = Crash du driver »**
  Les deux C : tout remonte au driver, et des workers en plus n'y changent rien.
- **« Le Run as tient le volant : c'est à lui qu'on donne les clés »**
  Le `GRANT` va au SP qui exécute, pas au développeur qui a écrit le code.
- **« Nouvelles clés, nouveau trousseau »**
  Clés de `groupBy` ou de dédup changées : nouveau checkpoint et backfill. Filtre ou trigger : même trousseau.
- **« Concurrent ? Rends-les Disjoints »**
  Un prédicat de partition dans chaque `MERGE` sépare les fichiers lus.
- **« Le garagiste ne change que la pièce cassée… et ce qui en dépend »**
  Repair = tâches non réussies + aval, avec les réglages d'aujourd'hui. Une voiture à une seule pièce (job mono-tâche) : Run now.
- **« Re: Re: »**
  Comme une réponse d'email qui cite la précédente : chaque nouvelle réparation cite `latest_repair_id`.
- **« Bind avant Deploy, sinon Doublon »**
  generate → bind → plan (doit dire `update`) → deploy.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 60 jours | Rétention de l'event log du compute et de l'UI des runs | Deux mois de mémoire courte |
| 395 jours | Rétention de `system.lakeflow.*` | Un an et un mois |
| < 1 heure | Latence typique des tables système ; une ligne de timeline couvre au plus 1 h | |
| Max ≥ 1,5 × p75 | Seuil de skew dans *Summary Metrics* | Max dépasse le 75e percentile de 50 % |
| 2 tâches | Minimum pour un repair | Sinon Run now |
| 2e réparation | `latest_repair_id` devient obligatoire | « Re: Re: » |

#### Autres chiffres (approfondissement)

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 10 000 lignes | Export CSV / Excel de l'event log | |
| 30 jours | Compute terminé supprimé après sa terminaison (sauf épinglé, **100** max) | |
| 5 minutes | Fréquence de la cluster log delivery (archivage horaire) | |
| 1 minute | Collecte des Metrics du compute | |
| DBR 14.3 LTS | Minimum pour la row-level concurrency | |
| 20 min | Timeout par défaut de `jobs repair-run` / `run-now` | |
| CLI 1.20.0 | Moteur Terraform des bundles retiré (épingler 1.19 pour le garder) | |
| 1 GB / 2 GB / 4 GB | Branche de travail Git folder / mémoire / écritures disque par opération Git | |
| 10 MB / 20 000 | Fichier non affichable au-delà / assets conseillés au plus par Git folder | |

## Pièges d'examen
- **Chercher la Spark UI d'un job serverless** : elle n'existe pas → query profile, `system.query.history`.
- **Chercher 6 mois d'échecs dans l'UI des runs** (60 jours) ou dans l'event log du compute (60 jours) → `system.lakeflow.*` (395 jours).
- **Croire la log delivery rétroactive** : sans elle configurée avant l'échec, pas de logs d'init script.
- **Ajouter des workers pour un OOM du driver.**
- **Donner le GRANT au développeur** alors que le job tourne en `run_as` SP.
- **Supprimer quelques fichiers du checkpoint** pour faire passer un changement de clé de `groupBy` : on démarre un **nouveau** checkpoint en connaissance de cause (backfill).
- **Partager un checkpoint entre deux streams** → `ConcurrentTransactionException`.
- **Mettre le retry sur l'`INSERT`** après un `ConcurrentAppendException` : c'est l'opération qui **lit** (`MERGE`/`UPDATE`/`DELETE`) qui échoue et qu'on relance.
- **Relancer tout le job** après l'échec de la dernière tâche : **Repair run**.
- **Repair d'un job à une seule tâche** : non supporté → Run now.
- **Ajouter une tâche puis réparer** : ne pas modifier le graphe avant un repair.
- **Réparer une seule itération d'un For each** : impossible.
- **Deuxième appel `runs/repair` sans `latest_repair_id`** : requis à partir de la 2e réparation.
- **`rerun_tasks` + `rerun_all_failed_tasks` ensemble** : exclusifs.
- **Inventer `databricks jobs repair-run --rerun-tasks` ou `--job-parameters`** : ces flags n'existent pas, on passe par `--json`.
- **Croire qu'un task parameter gagne sur un job parameter de même clé** : c'est le job parameter.
- **Croire que le repair rend une tâche idempotente** : elle repart du début, un `append` crée des doublons.
- **`bundle deploy` avant `deployment bind`** sur un job créé dans l'UI : doublon.
- **Wheel sur serverless sans `environment_key`** dans la tâche.
- **Penser que `bundle validate` construit le wheel** : c'est `deploy` qui lance le `build`.
- **Confondre l'identité qui déploie** (SP de la CI) et l'identité qui exécute (`run_as`).
- **Répondre CAN_USE pour exécuter un job en tant que SP** : il faut le rôle **Service principal: User** sur le SP.
- **Créer la PR dans Databricks** : elle se fait chez le provider Git.
- **Laisser les utilisateurs éditer le Git folder de prod** : Can Run seulement, mise à jour par automation.
- **Choisir le Git folder de prod pour déployer des jobs et pipelines** : il ne déploie que du code → bundles.
- **Stocker un secret client dans `databricks.yml`** : variables d'environnement de la CI, ou mieux la fédération OIDC.

## Lab guidé
**Durée : ~80 min.** Objectif : un bundle Python avec wheel et job à 3 tâches, un échec corrigé par repair avec surcharge, un job UI repris par `generate` + `bind`, un Git folder de prod mis à jour par le CLI.

| Élément | Free Edition | Workspace payant |
|---|---|---|
| Bundle, wheel, job serverless, repair UI et CLI | Oui (serverless uniquement) | Oui |
| Spark UI, driver logs, log delivery | **Non** (pas de compute classique) | Oui |
| `system.lakeflow.*`, `system.query.history` | Étape 8.3 optionnelle, à faire sur un workspace payant | Oui (Premium, tables système activées) |
| `generate` + `bind`, Git folder + PAT, `repos update` | Oui | Oui |
| SP avec fédération GitHub (OIDC) | **Non** : pas d'accès à la console de compte ni aux API de compte | Oui |

Prérequis : CLI installé et authentifié (`databricks auth login`, voir fiche Associate 05), `uv` installé, schéma `workspace.lab08` créé (`CREATE SCHEMA IF NOT EXISTS workspace.lab08;`).

**Étape 1 — Squelette (5 min)**
```powershell
mkdir sales_etl; cd sales_etl
mkdir src/sales_etl, resources -Force
New-Item src/sales_etl/__init__.py
```

**Étape 2 — `pyproject.toml` (5 min)**
```toml
[project]
name = "sales_etl"
version = "0.1.0"
requires-python = ">=3.10"

[project.scripts]
ingest = "sales_etl.main:ingest"
transform = "sales_etl.main:transform"
publish = "sales_etl.main:publish"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

**Étape 3 — `src/sales_etl/main.py` (5 min)**
```python
import argparse
from datetime import date
from pyspark.sql import SparkSession, functions as F

def _args():
    p = argparse.ArgumentParser()
    p.add_argument("--catalog", default="workspace")
    p.add_argument("--schema", default="lab08")
    p.add_argument("--run_date", default=None)
    return p.parse_args()

def ingest():
    a = _args(); spark = SparkSession.builder.getOrCreate()
    (spark.read.table("samples.nyctaxi.trips").limit(1000)
          .write.mode("overwrite").saveAsTable(f"{a.catalog}.{a.schema}.raw_trips"))

def transform():
    a = _args(); spark = SparkSession.builder.getOrCreate()
    d = date.fromisoformat(a.run_date)          # ValueError si "15/01/2027"
    (spark.read.table(f"{a.catalog}.{a.schema}.raw_trips")
          .groupBy("pickup_zip").count().withColumn("run_date", F.lit(str(d)))
          .write.mode("overwrite").saveAsTable(f"{a.catalog}.{a.schema}.trips_by_zip"))   # idempotent

def publish():
    a = _args(); spark = SparkSession.builder.getOrCreate()
    print(spark.read.table(f"{a.catalog}.{a.schema}.trips_by_zip").count())
```

**Étape 4 — `databricks.yml` (5 min)**
```yaml
bundle:
  name: sales_etl
include:
  - resources/*.yml
artifacts:
  sales_wheel:
    type: whl
    build: uv build --wheel
    path: .
targets:
  dev:
    mode: development
    default: true
    workspace:
      host: https://<ton-workspace>.cloud.databricks.com
```

**Étape 5 — `resources/sales.job.yml` (5 min)**
```yaml
resources:
  jobs:
    sales_job:
      name: sales-job-${bundle.target}
      parameters:
        - { name: run_date, default: "2027-01-15" }
      environments:
        - environment_key: default
          spec:
            environment_version: "2"
            dependencies:
              - ../dist/*.whl
      tasks:
        - task_key: ingest
          environment_key: default
          python_wheel_task: { package_name: sales_etl, entry_point: ingest }
        - task_key: transform
          depends_on: [{ task_key: ingest }]
          environment_key: default
          python_wheel_task:
            package_name: sales_etl
            entry_point: transform
            parameters: ["--run_date", "{{job.parameters.run_date}}"]
        - task_key: publish
          depends_on: [{ task_key: transform }]
          environment_key: default
          python_wheel_task: { package_name: sales_etl, entry_point: publish }
```

**Étape 6 — Valider, prévisualiser, déployer (5 min)**
```powershell
databricks bundle validate
databricks bundle plan          # attendu : create jobs.sales_job
databricks bundle deploy
```
👉 Attendu : `dist/sales_etl-0.1.0-py3-none-any.whl` créé localement. Dans le workspace, le wheel est sous `.bundle/sales_etl/dev/artifacts/.internal/`. Job `[dev <short_name>] sales-job-dev`.

**Étape 7 — Provoquer l'échec (5 min)**
```powershell
databricks bundle run sales_job --params run_date=15/01/2027
```
👉 Attendu : `ingest` = Succeeded, `transform` = **Failed** (`ValueError: Invalid isoformat string`), `publish` = **Upstream failed**, run = Failed. Note le **run ID** affiché.

**Étape 8 — Diagnostiquer (5 min)**
1. Ouvre le run → `transform` → *Task run details* : lis la stack trace et les **paramètres résolus** (`--run_date 15/01/2027`).
2. `databricks jobs get-run <RUN_ID>` : regarde `state` de chaque tâche.
3. Optionnel (workspace payant) : la requête « tâches qui échouent le plus » sur `job_task_run_timeline` de la [fiche Diagnostic](08-debugging-deploying/01-diagnostic.md), quelques heures plus tard.

**Étape 9 — Repair dans l'UI avec surcharge (5 min)**
1. Sur le run → **Repair run**. 👉 Attendu : `transform` et `publish` cochées, `ingest` non.
2. Dans *Job parameters*, mets `run_date = 2027-01-15` → **Repair run**.
3. 👉 Attendu : `ingest` n'est pas relancée, `transform` et `publish` réussissent. La durée du run couvre du 1er run à la fin du repair.

**Étape 10 — Repair par le CLI (10 min)**
1. Relance un run en échec : `databricks bundle run sales_job --params run_date=bad`.
2. Première réparation, **sans** corriger : `databricks jobs repair-run <RUN_ID> --rerun-all-failed-tasks`. 👉 Attendu : `transform` échoue encore. Récupère le `repair_id` : `databricks jobs get-run <RUN_ID> --include-history` → `repair_history`.
3. Crée `repair.json` :
```json
{ "run_id": <RUN_ID>, "latest_repair_id": <REPAIR_ID>,
  "rerun_tasks": ["transform", "publish"],
  "job_parameters": { "run_date": "2027-02-01" } }
```
4. `databricks jobs repair-run --json "@repair.json"`. 👉 Attendu : succès, `trips_by_zip.run_date = 2027-02-01`. Essaie sans `latest_repair_id` : 👉 l'API refuse la requête.

**Étape 11 — `generate` + `bind` d'un job UI (15 min)**
1. Dans l'UI, crée un job `ui_job` avec une tâche notebook (n'importe quel notebook simple, serverless). Note son **job ID**.
2. ```powershell
   databricks bundle generate job --existing-job-id <JOB_ID> --key ui_job
   ```
   👉 Attendu : `resources/ui_job.job.yml` (ou nom proche) et le notebook téléchargé dans `src/`.
3. ```powershell
   databricks bundle deployment bind ui_job <JOB_ID>
   databricks bundle plan          # attendu : update jobs.ui_job (PAS create)
   databricks bundle deploy
   ```
   👉 Attendu : **le même job ID** est mis à jour et renommé `[dev <short_name>] …` (mode development), son historique de runs est conservé. Aucun doublon.
4. Contre-épreuve : `databricks bundle deployment unbind ui_job`, puis `bundle plan` → `create`. Ne déploie pas, re-bind.

**Étape 12 — Git folder de prod par le CLI (10 min)**
1. Pousse le dossier `sales_etl` sur un repo GitHub (`.databricks/` et `dist/` dans `.gitignore`). Git credential (PAT) configuré dans *Settings > Linked accounts*.
2. ```powershell
   databricks repos create https://github.com/<toi>/sales_etl gitHub --path /Workspace/Shared/prod/sales_etl
   ```
3. Sur GitHub, modifie `main.py` sur `main` et crée un tag `v1.0.0`.
4. ```powershell
   databricks repos update /Workspace/Shared/prod/sales_etl --branch main
   databricks repos get /Workspace/Shared/prod/sales_etl      # head_commit_id mis à jour
   databricks repos update /Workspace/Shared/prod/sales_etl --tag v1.0.0
   ```
   👉 Attendu : le Git folder suit la branche puis le tag (HEAD détachée). Dans la vraie vie, c'est le SP de la CI (**Can Manage** sur le dossier) qui lance `repos update` après le merge, et les utilisateurs ont **Can Run**.

**Étape 13 — Nettoyage (2 min)**
```powershell
databricks bundle destroy --auto-approve       # supprime sales_job ET ui_job (lié)
```
Puis `DROP SCHEMA workspace.lab08 CASCADE;` et suppression du Git folder.

## Questions d'entraînement

**Q1.** *(Obj. 1 — diagnostic)* A task running on serverless compute for jobs has become 4× slower after a source table doubled in size. The engineer wants to see which operator dominates the runtime and whether files were pruned. Where should they look?
- A. The Spark UI Stages tab of the job cluster
- B. The query profile of the task's statements, opened from the query history
- C. The compute event log
- D. The driver log4j file downloaded from the cluster log delivery location

<details><summary>Réponse</summary>

**B.** Sur serverless, il n'y a ni Spark UI ni logs de cluster. Le query profile montre le temps par opérateur, les fichiers lus et élagués, le spill, et les performance insights.
- A : pas de Spark UI ni de job cluster en serverless.
- C : l'event log décrit le cycle de vie d'un compute classique, pas l'exécution d'une requête.
- D : la log delivery n'existe que pour le compute classique, et un log4j ne montre pas le pruning par opérateur.
</details>

**Q2.** *(Obj. 1 — logs)* A job on a classic cluster fails. The driver log4j shows:
```
java.lang.OutOfMemoryError: Java heap space
  at ... org.apache.spark.sql.Dataset.collectToPython
```
The failing line is `pdf = spark.table("silver.events").toPandas()` (≈400 M rows). The Executors tab shows no failed tasks. What is the best fix?
- A. Double the number of workers
- B. Increase `spark.sql.shuffle.partitions`
- C. Keep the processing distributed (aggregate or write to a table in Spark) instead of pulling all rows to the driver
- D. Enable AQE skew join handling

<details><summary>Réponse</summary>

**C.** `toPandas()` (`collectToPython`) rapatrie toutes les lignes dans la JVM puis le Python du **driver** : OOM du driver. La correction est de rester distribué.
- A : les workers n'ajoutent pas de mémoire au driver.
- B : les partitions de shuffle concernent les executors, qui sont sains.
- D : ni jointure ni skew en cause.
</details>

**Q3.** *(Obj. 1 — tables système)* A platform team runs 300 jobs. They must find, for the last 4 months, which tasks fail most often and the termination reason for each, in a single query. Which source fits?
- A. The Runs tab of each job, list view
- B. `system.lakeflow.job_task_run_timeline`, grouping failed rows by `job_id`, `task_key` and `termination_code`
- C. The compute event log of each job cluster
- D. The pipeline event log via `event_log()`

<details><summary>Réponse</summary>

**B.** Les tables `system.lakeflow.*` gardent 395 jours, couvrent tous les jobs et exposent `result_state` et `termination_code` par tâche.
- A : l'UI garde 60 jours, et il faudrait ouvrir 300 jobs un par un.
- C : 60 jours, une seule ressource de compute à la fois, et rien sur les tâches.
- D : il ne concerne que les pipelines, pas les jobs.
</details>

**Q4.** *(Obj. 2 — erreurs)* Two jobs run concurrently. Each runs a `MERGE` into `sales.orders`, which is partitioned by `country`. Job A processes only France, job B only Germany, but the `ON` clause is `t.order_id = s.order_id`. Job B often fails with `ConcurrentAppendException`. What is the best fix?
- A. Add `t.country = 'DE'` (respectively `'FR'`) to each MERGE condition so each job reads disjoint partitions
- B. Retry the job A INSERTs on failure
- C. Run `VACUUM` before each MERGE
- D. Set `spark.sql.shuffle.partitions` to a higher value

<details><summary>Réponse</summary>

**A.** Sans prédicat de partition, chaque `MERGE` lit toute la table : il entre en conflit avec les fichiers ajoutés par l'autre. Un prédicat explicite sur `country` rend les ensembles de fichiers **disjoints**.
- B : c'est l'opération qui lit (le `MERGE`) qui échoue, et relancer ne supprime pas le conflit.
- C : `VACUUM` supprime d'anciens fichiers, il n'agit pas sur les conflits de transaction.
- D : réglage de performance sans lien avec la concurrence Delta.
</details>

**Q5.** *(Obj. 2 — repair + surcharge)* A 5-task job (`extract → clean → enrich → aggregate → export`) failed at `aggregate` because the job parameter `region` was `"EU-W"` instead of `"EUW"`. `export` shows Upstream failed. What is the cheapest correct remediation?
- A. Edit the job default for `region`, then click Run now
- B. Click Repair run, override the job parameter `region = EUW` in the dialog; only `aggregate` and `export` rerun
- C. Click Repair run with no change; Databricks will retry with corrected values automatically
- D. Delete `export`, then repair `aggregate`

<details><summary>Réponse</summary>

**B.** Le repair relance les tâches non réussies et leurs dépendantes, et la valeur saisie dans la boîte remplace celle du run. `extract`, `clean` et `enrich` ne sont pas rejouées.
- A : Run now relance les 5 tâches, donc plus cher et plus long.
- C : sans surcharge, la même mauvaise valeur est réutilisée.
- D : il ne faut ni ajouter ni retirer de tâches avant un repair.
</details>

**Q6.** *(Obj. 2 — API)* A script already repaired run `555` once (repair ID `9001`). It now sends:
```json
POST /api/2.2/jobs/runs/repair
{ "run_id": 555, "rerun_tasks": ["load"], "rerun_all_failed_tasks": true }
```
The request is rejected. What should be changed?
- A. Replace `run_id` with `job_id`
- B. Keep only one of `rerun_tasks` / `rerun_all_failed_tasks` and add `"latest_repair_id": 9001`
- C. Add `"include_history": true`
- D. Call `jobs/run-now` with `"repair": true`

<details><summary>Réponse</summary>

**B.** `rerun_tasks` et `rerun_all_failed_tasks` sont exclusifs, et `latest_repair_id` est obligatoire à partir de la 2e réparation d'un même run.
- A : le repair porte sur un `run_id`.
- C : `include_history` est un paramètre de `runs/get`, pas de `runs/repair`.
- D : ce champ n'existe pas. `run-now` crée un nouveau run.
</details>

**Q7.** *(Obj. 1/2 — streaming)* A streaming query aggregates by `customer_id`. The team changes it to aggregate by `(customer_id, region)` and restarts with the same checkpoint. The restart fails. What should they do?
- A. Delete the `state/` folder inside the checkpoint and restart
- B. Point the query to a new checkpoint location and plan the reprocessing / backfill of the target
- C. Share the checkpoint with a second query that uses the old keys
- D. Add `.option("mergeSchema", "true")` on the sink

<details><summary>Réponse</summary>

**B.** Changer les clés d'une agrégation streaming n'est pas autorisé avec le même checkpoint. On démarre un **nouveau** checkpoint, ce qui fait repartir le stream de zéro : il faut prévoir le backfill.
- A : bricoler le checkpoint le corrompt (offsets et état incohérents).
- C : un checkpoint ne se partage jamais (`ConcurrentTransactionException`).
- D : `mergeSchema` concerne le schéma de la table cible, pas l'état du stream.
</details>

**Q8.** *(Obj. 3 — bundles, wheel)* Given:
```yaml
artifacts:
  pkg:
    type: whl
    build: uv build --wheel
resources:
  jobs:
    etl:
      environments:
        - environment_key: default
          spec: { environment_version: "2", dependencies: ["../dist/*.whl"] }
      tasks:
        - task_key: main
          python_wheel_task: { package_name: pkg, entry_point: run }
```
`databricks bundle deploy` succeeds, but the run fails on serverless before starting the task. What is missing?
- A. `environment_key: default` on the task
- B. A `libraries: - pypi:` entry for `uv`
- C. `mode: production` on the target
- D. Running `databricks bundle validate` after deploy

<details><summary>Réponse</summary>

**A.** Sur serverless, une tâche wheel doit référencer un environnement via `environment_key` : c'est là que le wheel est déclaré comme dépendance.
- B : `uv` sert au build **local**, il n'est pas installé sur le compute.
- C : le mode change le nommage et les contrôles, pas l'installation des dépendances.
- D : `validate` ne fait que vérifier la config et ne change rien au run.
</details>

**Q9.** *(Obj. 3 — generate / bind)* A production job created in the UI (ID `7788`) must be managed by a bundle without losing its run history. The engineer ran `bundle generate job --existing-job-id 7788 --key nightly`. Before deploying, `databricks bundle plan -t prod` shows `create jobs.nightly`. What should they do next?
- A. Deploy now; the CLI will match the existing job by name
- B. Run `databricks bundle deployment bind nightly 7788 -t prod`, check that `plan` now shows an update, then deploy
- C. Delete job `7788`, then deploy
- D. Deploy with `--force` to overwrite the existing job

<details><summary>Réponse</summary>

**B.** `create` veut dire que la clé n'est liée à aucune ressource : un deploy créerait un **doublon**. Le `bind` lie la clé à l'ID existant, et `plan` doit alors afficher `update`.
- A : le nom ne sert jamais de clé de liaison.
- C : on perd l'ID et l'historique des runs.
- D : `--force` contourne le contrôle de branche Git, il ne lie rien.
</details>

**Q10.** *(Obj. 4 — Git folders)* A team deploys notebooks only (no job definitions in source) through a production Git folder `/Workspace/Production/etl`. After each merge to `main`, the folder must reflect the new code, and users must not edit it. Which setup follows Databricks guidance?
- A. Each user pulls `main` into the production folder after merging
- B. A CI pipeline authenticated as a service principal runs `databricks repos update /Workspace/Production/etl --branch main`; users get Can Run on the folder
- C. Users get Can Manage on the folder so they can fix issues quickly
- D. Copy notebooks into the folder with `databricks workspace import` from developers' laptops

<details><summary>Réponse</summary>

**B.** Le Git folder de prod est mis à jour **uniquement par l'automatisation** (CI ou job SDK `w.repos.update`) avec un SP qui a un Git credential et **Can Manage** sur le dossier (pull = CAN MANAGE). Les utilisateurs ont Can Run.
- A : une mise à jour manuelle par les utilisateurs est justement ce qu'il faut éviter.
- C : Can Manage permet des modifications manuelles en prod.
- D : un import depuis des postes perso n'est pas reproductible et contourne Git.
</details>

## Auto-test
1. The last task of a 6-task job failed because of a wrong date parameter. How do you fix it cheaply?
<details><summary>Réponse</summary>Repair run de la tâche en échec avec une surcharge du job parameter de date dans la boîte de réparation : les tâches réussies ne sont pas rejouées. Par l'API : <code>runs/repair</code> avec <code>rerun_tasks</code> et <code>job_parameters</code> (plus <code>latest_repair_id</code> si ce n'est pas la première réparation).</details>

2. The same job and pipeline must be deployed identically to dev, staging and prod with environment overrides. How?
<details><summary>Réponse</summary>Un bundle <code>databricks.yml</code> avec une cible par environnement (workspace, variables, <code>run_as</code>) et des surcharges, déployé par <code>databricks bundle deploy -t &lt;target&gt;</code> depuis la CI avec un service principal.</details>

3. One Spark task runs 40 minutes while others take 30 seconds. What is it and where do you see it?
<details><summary>Réponse</summary>Du skew (partition déséquilibrée), visible dans la Spark UI, page Stages, Summary Metrics : Max ≫ 75e percentile. Sur serverless : insight <code>DATA_SKEW</code> du query profile.</details>

4. What does mode: development change on deployed jobs?
<details><summary>Réponse</summary>Préfixe <code>[dev &lt;short_name&gt;]</code> et tag dev, schedules et triggers en pause, runs concurrents autorisés, pipelines en mode développement, <code>--cluster-id</code> autorisé, deployment lock désactivé.</details>

5. A job fails intermittently over the last month. Where do you analyze the failure trend across runs?
<details><summary>Réponse</summary>Dans les tables système <code>system.lakeflow.job_run_timeline</code> / <code>job_task_run_timeline</code> (<code>result_state</code>, <code>termination_code</code>), pas dans la Spark UI d'un seul run.</details>

## Sources
- https://docs.databricks.com/aws/en/jobs/repair-job-failures — repair : tâches relancées, réglages actuels, surcharge et effacement des paramètres, contraintes (2 tâches, tâches en cours, For each, graphe), job cluster, repair_history
- https://docs.databricks.com/api/jobs/v2/repair.md — `runs/repair` : `rerun_tasks`, `rerun_all_failed_tasks`, `rerun_dependent_tasks` (« Can be also used in combination with `rerun_all_failed_tasks` »), `latest_repair_id`, `job_parameters`, `pipeline_params`, `repair_id`
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/jobs-commands — `databricks jobs repair-run` et ses flags, `run-now`
- https://docs.databricks.com/aws/en/jobs/run-now — Run now with different settings, sous-ensemble de tâches `+task`
- https://docs.databricks.com/aws/en/jobs/job-parameters — job parameter > task parameter, pushdown, surcharge au repair
- https://docs.databricks.com/aws/en/compute/clusters-manage — event log (60 jours, export), driver logs, Spark UI, metrics
- https://docs.databricks.com/aws/en/compute/configure — compute log delivery (Volume, 5 min, prérequis)
- https://docs.databricks.com/aws/en/admin/system-tables/query-history — `system.query.history`, colonnes et compute couverts
- https://docs.databricks.com/aws/en/optimizations/isolation/row-level-concurrency — exceptions de conflit, row-level concurrency, conditions disjointes
- https://docs.databricks.com/aws/en/structured-streaming/checkpoints — changements autorisés / interdits avec un checkpoint
- https://docs.databricks.com/aws/en/dev-tools/cli/bundle-commands — `plan`, `deploy` flags, `generate`, `deployment bind/unbind/migrate`, `run --only`
- https://docs.databricks.com/aws/en/dev-tools/bundles/reference — presets, `sync`, `artifacts` (`dynamic_version`), `run_as`, permissions
- https://docs.databricks.com/aws/en/dev-tools/bundles/deployment-modes — modes development / production, presets
- https://docs.databricks.com/aws/en/dev-tools/bundles/library-dependencies — `artifacts` whl, `libraries` whl
- https://docs.databricks.com/aws/en/dev-tools/bundles/python-wheel — tutoriel wheel, `python_wheel_task`, emplacement du wheel
- https://docs.databricks.com/aws/en/dev-tools/bundles/examples — environnement serverless, `environment_key` requis pour les wheels
- https://docs.databricks.com/aws/en/dev-tools/bundles/run-as — identité de déploiement vs exécution, limites
- https://docs.databricks.com/aws/en/security/auth/access-control/service-principal-acl — rôles Service principal: Manager / User ; User = exécuter des jobs en tant que SP
- https://docs.databricks.com/aws/en/dev-tools/bundles/resources — `lifecycle.prevent_destroy`, ressources schémas / volumes / pipelines, `permissions`
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations — Free Edition : pas de console de compte ni d'API de compte
- https://github.com/databricks/cli/blob/main/cmd/workspace/jobs/jobs.go — `repair-run --json` : `run_id` dans le JSON, aucun argument positionnel
- https://docs.databricks.com/aws/en/dev-tools/bundles/migrate-resources — `generate`, `bind`, doublons si deploy avant bind, deux workspaces
- https://docs.databricks.com/aws/en/repos/ci-cd — flux admin / user / merge, Git folder de prod, Can Run, recommandation bundles
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/repos-commands — `databricks repos create/update` (`--branch`, `--tag`, ID ou chemin)
- https://docs.databricks.com/aws/en/dev-tools/ci-cd/github — GitHub Actions, fédération OIDC (`github-oidc`), `repos update` en CI
- https://docs.databricks.com/aws/en/jobs/git — jobs à source Git : branche/tag/commit, même commit pour tout le run, cache
