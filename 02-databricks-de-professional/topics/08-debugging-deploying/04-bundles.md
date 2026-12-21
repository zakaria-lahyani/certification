# Déployer avec les Declarative Automation Bundles — Databricks DE Professional
> Fiche détaillée du sujet « Bundles » de la mind map de [08 — Debugging and Deploying](../08-debugging-deploying.md). Section(s) du guide officiel : **Section 8 — Debugging and Deploying**, objectif 3 (*Deploy Databricks resources using Declarative Automation Bundles (formerly Databricks Asset Bundles)*).

## L'essentiel en 5 lignes
- Nom actuel : **Declarative Automation Bundles** (*formerly Databricks Asset Bundles*). Cycle : `validate` → `plan` → `deploy` → `run` → (`destroy`), toujours avec `-t <target>`.
- `deploy` **construit** les artefacts (wheel), **uploade** fichiers et artefacts, puis crée / met à jour / supprime les ressources en les reconnaissant par leurs **IDs suivis dans l'état de déploiement**, jamais par leur nom → un job créé à la main se reprend par **`generate` → `bind` → `plan` → `deploy`**.
- `mode: development` : préfixe `[dev <short_name>]`, **schedules et triggers en pause**, runs concurrents, **lock désactivé**, `--cluster-id` permis. `mode: production` : contrôle de la **branche Git**, pipelines `development: false`, **aucun override de cluster**, `run_as` SP recommandé.
- Moteur : **`direct`** seul depuis le **CLI 1.20.0** (Terraform retiré) ; auto-migration au deploy depuis 1.14 ; migration explicite `databricks bundle deployment migrate` puis `deploy`.
- CI : identité de **déploiement** = SP authentifié par **fédération OIDC** (recommandé, aucun secret) ou **OAuth M2M** ; identité d'**exécution** = `run_as` ; `--auto-approve` pour les changements destructifs sans prompt.

## Rappel : structure et configuration (autre angle)
Le fichier unique `databricks.yml`, `include`, `variables`, `resources`, `targets`, `permissions` et la structure d'un projet Python modulaire sont traités dans [../01-code-python-sql/01-bundles.md](../01-code-python-sql/01-bundles.md). Ici : **déployer, exécuter, détruire, diagnostiquer un déploiement** et l'automatiser en CI/CD.

## Cycle de vie : validate, plan, deploy, run, destroy
| Commande | Effet | Flags utiles |
|---|---|---|
| `databricks bundle validate -t prod` | Vérifie la **syntaxe** de la config, **avertit** sur les propriétés hors schéma, affiche l'identité du bundle (*Validation OK!*). Ne construit rien, ne déploie rien | `-o json` (config résolue) |
| `databricks bundle plan -t prod` | Affiche les actions `create` / `update` / `delete` (et recréations) **sans rien changer** | `-o json` (diffs par champ, moteur direct), `--select` (direct) |
| `databricks bundle deploy -t prod` | Build des artefacts, upload, création / mise à jour / **suppression** des ressources retirées de la config. La validation est faite automatiquement | `--auto-approve`, `--fail-on-active-runs`, `--force`, `--force-lock`, `-c/--cluster-id`, `--plan plan.json` (direct), `--select` (direct) |
| `databricks bundle run -t prod <clé>` | Lance un job, pipeline, app ou script **déjà déployé** | `--params k=v`, `--only`, `--restart`, `--no-wait`, `--full-refresh`, `--refresh-all`, `--validate-only` |
| `databricks bundle destroy -t prod` | Supprime ressources **et artefacts** déployés ; **irréversible** | `--auto-approve`, `--force-lock` |
| `databricks bundle summary -t prod` | Identité et ressources du bundle avec **liens** vers le workspace | `--force-pull` (relit l'état distant) |
| `databricks bundle open <clé>` | Ouvre la ressource dans le navigateur | `--force-pull` |
| `databricks bundle sync` | Synchro **unidirectionnelle** local → workspace (fichiers seulement) | `--watch`, `--dry-run`, `--full` |

```bash
databricks bundle validate -t staging
databricks bundle plan     -t staging -o json > plan.json     # revue
databricks bundle deploy   -t staging --plan plan.json         # rejoue le plan approuvé (moteur direct)
databricks bundle run      -t staging sales_job --params run_date=2027-03-01
databricks bundle run      -t staging sales_job --only +transform   # transform et son amont
databricks bundle run      -t staging sales_pipeline --full-refresh silver_orders
```

Points d'examen :
- `bundle run` ne **déploie pas** : il lance la version **déjà déployée**. Changer le YAML puis `run` sans `deploy` = ancienne version.
- `--params` est la manière recommandée de passer des **job parameters** ; `--notebook-params`, `--python-params`… sont des paramètres de tâche hérités.
- `--restart` **annule** un run actif puis relance.
- `destroy` **échoue** si le nom du bundle, le target ou le workspace ont changé depuis le deploy. Il supprime aussi les **schémas et volumes** déclarés : une ressource avec un réglage `lifecycle` peut être protégée de la suppression (clé `prevent_destroy` d'après la communauté — à vérifier).
- `bundle deploy --select` (moteur direct) déploie seulement certaines ressources et leurs dépendances amont ; **déconseillé en production**.

## Modes development et production
| | `mode: development` | `mode: production` |
|---|---|---|
| Noms | Préfixe `[dev ${workspace.current_user.short_name}]` (sauf fichiers et notebooks) ; tag `dev` sur jobs et pipelines | Inchangés |
| Pipelines | `development: true` | Vérifie `development: false` |
| Schedules / triggers | **En pause** (sauf `pause_status: UNPAUSED` explicite sur la ressource) | Actifs |
| Runs concurrents | Autorisés sur tous les jobs (`max_concurrent_runs: 1` pour en exclure un) | Réglage du job |
| Cluster | `--cluster-id` / `cluster_id` **remplace toutes** les définitions de cluster | **Interdit** |
| Deployment lock | **Désactivé** (`bundle.deployment.lock.enabled: true` pour le remettre) | Actif |
| Git | — | Branche courante = `git.branch` du target (`--force` pour passer outre) |
| Identité | — | **SP recommandé** en `run_as`. Sans SP : `run_as` **et** `permissions` obligatoires, et `root_path` / `file_path` / `artifact_path` / `state_path` ne pointent **pas** vers un dossier utilisateur |

**Presets** (surchargent le comportement du mode ; une valeur posée **sur la ressource** gagne sur le preset) :
| Preset | Effet |
|---|---|
| `name_prefix` | Préfixe des noms |
| `trigger_pause_status` | `PAUSED` / `UNPAUSED` (toujours `PAUSED` en development) |
| `jobs_max_concurrent_runs` | Runs concurrents max |
| `pipelines_development` | Pipelines en mode développement |
| `tags` | Tags sur les ressources qui en supportent (pas sur `schema`) |
| `artifacts_dynamic_version` | Version de wheel patchée à chaque deploy (CLI 0.256.0+) |
| `source_linked_deployment` | **Déprécié** → `workspace.sync_mode` |

```yaml
targets:
  prod:
    mode: production
    git: { branch: main }
    workspace:
      host: https://prod-workspace.cloud.databricks.com
      root_path: /Workspace/Shared/.bundle/${bundle.name}/${bundle.target}
    run_as: { service_principal_name: "<application-id>" }
    presets:
      artifacts_dynamic_version: true
```
- `workspace.sync_mode` : `overwrite` (défaut), `in-place` (bundles déployés **depuis le workspace**, les ressources pointent directement sur les sources), `immutable` (**Public Preview** : snapshot **en lecture seule**, moteur direct requis, limites **10 MB** et **1 000 fichiers** ; un snapshot modifié de l'extérieur impose `deploy --force`). La doc conseille un dossier immuable en prod pour que les non-admins ne modifient pas les assets et qu'un deploy n'affecte pas les runs en cours.

## État de déploiement et lock
- Le bundle mémorise l'association **clé YAML ↔ ID de ressource** dans son **état**, stocké dans le workspace sous `workspace.state_path` (défaut `${workspace.root_path}/state`), avec un cache local dans `.databricks/` (à ne pas commiter).
- `deploy` reconnaît les ressources par **IDs suivis**, pas par nom. Conséquences :
  - job existant créé à la main avec le même nom → **doublon** sans `bind` ;
  - ressource **retirée** du YAML → **supprimée** au deploy suivant (si elle avait été déployée) ;
  - changer `bundle.name`, le target ou le `root_path` → nouvel état, donc **nouvelles** ressources (et anciennes orphelines).
- **Deployment lock** : empêche deux deploys concurrents du même bundle/target. Après un deploy **interrompu** ou **planté**, le lock reste : `--force-lock` (deploy, destroy, bind, unbind) **uniquement** dans ce cas.
- `bundle.deployment.fail_on_active_runs` (ou `deploy --fail-on-active-runs`) : refuse le deploy si un job ou pipeline du bundle tourne.
- `bundle summary --force-pull` relit l'état depuis le workspace au lieu du cache local (utile sur un poste ou un runner CI différent).

## Moteur de déploiement : migration vers `direct`
| Version du CLI | Comportement |
|---|---|
| 0.279.0+ | Les deux moteurs (Terraform historique, `direct`) |
| 1.3.0+ | Nouveaux bundles en `direct` par défaut |
| 1.8+ | `bundle.engine: direct` pour migrer explicitement |
| 1.14+ | **Auto-migration** des bundles Terraform au `deploy` |
| **1.20.0** (oct. 2026) | **Terraform retiré** : seul `direct` ; si l'auto-migration échoue, le deploy est **abandonné** ; `engine: terraform` → **erreur** |

- Pour rester temporairement sur Terraform : épingler le CLI **1.19** via `bundle.databricks_cli_version`.
- `bundle.engine` (`direct` / `terraform` avant 1.20.0) ou variable `DATABRICKS_BUNDLE_ENGINE` ; la config gagne sur la variable.
- Migration manuelle :
```bash
databricks bundle deployment migrate -t prod    # écrit l'état direct localement
databricks bundle plan -t prod                  # doit montrer des updates, pas des create
databricks bundle deploy -t prod                # termine la migration
```
- Apports du direct : deploys **jusqu'à 40 % plus rapides**, `plan -o json` avec diffs par champ, `deploy --plan`, plus de soucis de proxy / registry Terraform, SDK Go au lieu de Terraform. Direct est **GA** (juin 2026 d'après les release notes).
- Différence de comportement à connaître : **retirer un champ** du YAML le **remet à sa valeur par défaut** au deploy suivant avec `direct` (Terraform laissait la valeur en place). Un champ à conserver doit être écrit explicitement.

## Wheel : artifacts et build
```yaml
artifacts:
  sales_wheel:
    type: whl                    # whl | jar | tgz
    build: uv build --wheel      # défaut pour whl : python setup.py bdist_wheel
    path: .                      # relatif au fichier de config ; défaut : racine du bundle
    dynamic_version: true        # CLI 0.245.0+ : patche la version (timestamp)
```
- Le **build est lancé par `deploy`** (en local ou sur le runner CI), **pas** par `validate`. Le runner CI doit donc avoir l'outil de build (`uv`, `pip`, `setuptools`).
- Upload sous `workspace.artifact_path` (défaut `${workspace.root_path}/artifacts`, **pas de DBFS**).
- **Wheel pas mis à jour** alors que le code a changé : la version du wheel n'a pas bougé et le compute garde l'ancien en cache → `dynamic_version: true` ou preset `artifacts_dynamic_version`.
- Référence dans la tâche, chemin **relatif au fichier YAML** de la ressource : `../dist/*.whl`. Compute classique : `libraries: - whl: ../dist/*.whl`.

## Environments serverless
```yaml
resources:
  jobs:
    sales_job:
      environments:
        - environment_key: default
          spec:
            environment_version: "2"
            dependencies:
              - ../dist/*.whl          # le wheel construit par artifacts
              - requests==2.32.3       # PyPI épinglé
      tasks:
        - task_key: transform
          environment_key: default     # obligatoire pour une tâche wheel / script sur serverless
          python_wheel_task:
            package_name: sales_etl
            entry_point: transform
            parameters: ["--run_date", "{{job.parameters.run_date}}"]
```
- Sans `environment_key` sur la tâche, le wheel n'est pas installé : le deploy réussit mais le **run échoue**.
- Diagnostic des échecs d'installation (`LIBRARY_INSTALLATION_ERROR`, conflits) : [../01-code-python-sql/02-dependances.md](../01-code-python-sql/02-dependances.md).

## Generate puis bind (reprendre l'existant)
**Ordre G-B-P-D**
```bash
# 1. Generate : YAML dans resources/, code téléchargé dans src/
databricks bundle generate job --existing-job-id 7788 --key nightly -t prod
#    variantes : generate pipeline --existing-pipeline-id <uuid>
#                generate dashboard --existing-id <id> | --existing-path <path>
#                generate app --existing-app-name <name>
#    --bind : lie dans la foulée
# 2. Bind
databricks bundle deployment bind nightly 7788 -t prod
# 3. Plan : doit afficher update, PAS create
databricks bundle plan -t prod
# 4. Deploy : le même job ID est mis à jour, historique des runs conservé
databricks bundle deploy -t prod
```
- Formats de `RESOURCE_ID` pour `bind` : **numérique** (job), **UUID** (pipeline), **nom complet** pour schéma (`catalog.schema`), volume (`catalog.schema.volume`), registered model, quality monitor.
- `bind` demande une **confirmation** (`--auto-approve` en CI). Les données ne sont **pas recréées**.
- Même job dans deux workspaces : `bind my_job <dev_id> -t dev` puis `bind my_job <prod_id> -t prod`.
- `deployment unbind <clé>` retire le lien ; le plan suivant afficherait `create`.
- Alternative UI : *Edit as YAML* (job) ou *View settings YAML* (pipeline), puis copier dans `resources/`.
- La référence CLI indique que `generate job` ne supporte que les jobs à **tâches notebook** (à vérifier, la page de migration ne le précise pas).
- ⚠️ **Deploy avant bind = doublon** (« *duplicate jobs are created* »). Avec un état désynchronisé (deploy partiel puis `--force-lock`), le remède est aussi de **re-binder** les ressources.

## run_as vs identité de déploiement
| | Identité de **déploiement** | Identité d'**exécution** |
|---|---|---|
| Qui | Celui qui lance le CLI (en CI : un **SP**) | `run_as` : `user_name`, `service_principal_name` (application ID), `group_name` (seulement sur une ressource **job ou pipeline**) |
| Droits nécessaires | Créer / modifier les ressources dans le workspace, écrire sous `root_path` | Données UC lues et écrites par les jobs (`USE CATALOG`, `USE SCHEMA`, `SELECT`, `MODIFY`…) |

- Identités différentes : **seuls jobs et pipelines** sont supportés ; `run_as` **non supporté** pour les model serving endpoints (erreur s'il y en a dans le bundle).
- Un **non-admin** ne peut mettre que **son propre email** en `user_name`.
- `service_principal_name` : le bundle doit être déployé par **ce même SP** ou par quelqu'un qui a **CAN_USE** sur le SP.
- Bonne pratique : un `run_as` **SP par target** staging/prod ; le SP d'exécution peut avoir **moins** de droits que l'identité qui déploie.
- `PERMISSION_DENIED` à l'exécution d'un job déployé → GRANT à l'identité `run_as` (voir [02-erreurs.md](02-erreurs.md)).

## CI/CD : OAuth M2M et fédération OIDC
**Authentification du SP de déploiement**
| Méthode | Variables | Remarque |
|---|---|---|
| **Workload identity federation** (recommandée) | `DATABRICKS_AUTH_TYPE: github-oidc`, `DATABRICKS_HOST`, `DATABRICKS_CLIENT_ID` + `permissions: id-token: write` | **Aucun secret stocké**. Le SP a une **federation policy** dont le *subject* correspond **exactement** au token |
| **OAuth M2M** | `DATABRICKS_HOST`, `DATABRICKS_CLIENT_ID`, `DATABRICKS_CLIENT_SECRET` | Secret OAuth du SP stocké dans les secrets de la CI |

- Subject GitHub : repos créés / renommés / transférés **avant le 15 juillet 2026** : `repo:<org>/<repo>:environment:prod` ; **à partir du 15 juillet 2026** : subject avec les **IDs numériques** d'organisation et de repo.
- Recommandation Databricks : **service principals plutôt qu'utilisateurs** en CI/CD, et fédération pour éliminer les secrets.

```yaml
# .github/workflows/deploy-prod.yml
name: deploy-prod
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: prod
    permissions:
      id-token: write          # requis pour la fédération
      contents: read
    env:
      DATABRICKS_AUTH_TYPE: github-oidc
      DATABRICKS_HOST: https://prod-workspace.cloud.databricks.com
      DATABRICKS_CLIENT_ID: ${{ vars.DATABRICKS_CLIENT_ID }}
    steps:
      - uses: actions/checkout@v4
      - uses: databricks/setup-cli@main
      - run: databricks bundle validate -t prod
      - run: databricks bundle deploy -t prod --auto-approve
      - run: databricks bundle run -t prod smoke_test_job
```
- Flux type : PR → `validate` + tests unitaires (pytest) → merge → `deploy -t staging` + tests d'intégration → `deploy -t prod`. Outils cités par la doc : GitHub Actions, Azure DevOps, Jenkins.
- `DATABRICKS_BUNDLE_TARGET` peut remplacer `-t`.
- Épingler la version du CLI (`setup-cli@<version>`, `bundle.databricks_cli_version`) pour éviter un changement de moteur ou de comportement surprise en CI.

## Erreurs de déploiement : symptôme → correctif
| Symptôme | Cause | Correctif |
|---|---|---|
| *deploy lock* déjà acquis | Deploy concurrent, ou deploy précédent planté | Attendre ; `--force-lock` **seulement** après un crash |
| Refus en `mode: production` : branche Git différente | Branche courante ≠ `git.branch` | Déployer depuis la bonne branche ; `--force` en dernier recours |
| Refus d'override de cluster en production | `--cluster-id` interdit en production | Retirer l'override |
| Prompt bloquant en CI (suppression / recréation) | Changement destructif | Vérifier avec `plan`, puis `--auto-approve` |
| Deploy refusé, run actif | `--fail-on-active-runs` / `fail_on_active_runs` | Attendre ou annuler le run |
| Job **en double** après deploy | Ressource existante non liée | `unbind` / supprimer le doublon, puis `bind` + `plan` |
| `run_as` refusé | Email d'un autre utilisateur par un non-admin, ou pas de CAN_USE sur le SP | Déployer avec le SP, donner CAN_USE |
| `engine: terraform` en erreur | CLI ≥ 1.20.0 | `bundle deployment migrate` puis `deploy`, ou CLI 1.19 épinglé |
| Ancien code du wheel exécuté | Version du wheel inchangée, cache | `dynamic_version` / `artifacts_dynamic_version` |
| Run serverless qui échoue avant la tâche wheel | `environment_key` manquant | Ajouter `environment_key` |
| Dashboard modifié dans le workspace / snapshot immuable modifié | Divergence avec la config | `deploy --force` (écrase) |
| `destroy` en échec | Nom, target ou workspace changés depuis le deploy | Revenir à la config d'origine pour détruire |
| Champ « disparu » après passage au moteur direct | Champ retiré du YAML remis au défaut | Écrire le champ explicitement |

## Tableaux de comparaison / de décision
| Besoin | Commande |
|---|---|
| Vérifier la syntaxe dans une PR | `bundle validate` |
| Voir ce qu'un deploy changerait | `bundle plan` |
| Faire approuver puis appliquer exactement ce plan | `plan -o json > plan.json` puis `deploy --plan plan.json` (direct) |
| Reprendre un job créé dans l'UI | `generate` → `bind` → `plan` → `deploy` |
| Lancer avec un autre paramètre | `bundle run <clé> --params k=v` |
| Relancer seulement une tâche et son aval | `bundle run <clé> --only task+` |
| Débloquer après un deploy interrompu | `deploy --force-lock` |
| Tout supprimer d'un target | `bundle destroy -t <target> --auto-approve` |
| Passer de Terraform à direct | `bundle deployment migrate` + `plan` + `deploy` |

## Pièges d'examen
- Penser que `bundle validate` **construit le wheel** ou crée des ressources : c'est `deploy`.
- Penser que `bundle run` redéploie : il lance la version **déjà déployée**.
- `bundle deploy` **avant** `deployment bind` sur un job créé dans l'UI : **doublon**.
- Croire que le deploy associe les ressources **par nom** : par **IDs suivis** dans l'état.
- Utiliser `--force-lock` comme réflexe : seulement après un deploy planté.
- Utiliser `--force` pour lier une ressource : il contourne le contrôle de **branche Git** (et écrase les dashboards modifiés), il ne lie rien.
- Chercher `--cluster-id` en **production** : interdit.
- Oublier que `mode: development` **met en pause** les schedules : un job déployé en dev ne se déclenche pas.
- Mettre `engine: terraform` avec un CLI ≥ 1.20.0 : erreur.
- Stocker un secret client dans `databricks.yml` : variables de la CI, ou mieux la **fédération OIDC**.
- Confondre identité de déploiement (SP de la CI) et identité d'exécution (`run_as`).

## Questions flash
1. Quelle commande construit le wheel déclaré dans `artifacts` ?
<details><summary>Réponse</summary>

`databricks bundle deploy` (le build est lancé avant l'upload). `validate` ne construit rien.
</details>

2. Comment le deploy sait-il quel job mettre à jour ?
<details><summary>Réponse</summary>

Par l'**ID suivi** dans l'**état de déploiement** (clé YAML ↔ ID), stocké sous `workspace.state_path`, pas par le nom.
</details>

3. Ordre pour reprendre un job créé dans l'UI sans doublon ?
<details><summary>Réponse</summary>

`bundle generate job --existing-job-id <id>` → `bundle deployment bind <clé> <id>` → `bundle plan` (doit montrer `update`) → `bundle deploy`.
</details>

4. Que fait `mode: development` sur les schedules et le lock ?
<details><summary>Réponse</summary>

Schedules et triggers **en pause** ; deployment lock **désactivé** ; runs concurrents autorisés ; préfixe `[dev <short_name>]`.
</details>

5. Que vérifie `mode: production` ?
<details><summary>Réponse</summary>

Branche Git = `git.branch` du target (sauf `--force`), pipelines `development: false`, pas d'override de cluster ; sans SP en `run_as` : `run_as` et `permissions` définis, chemins non liés à un utilisateur.
</details>

6. Que se passe-t-il avec `engine: terraform` et le CLI 1.20.0 ?
<details><summary>Réponse</summary>

Erreur : le moteur Terraform est retiré. Migrer avec `databricks bundle deployment migrate` puis `deploy` (ou épingler le CLI 1.19 temporairement).
</details>

7. Quand utiliser `--force-lock` ?
<details><summary>Réponse</summary>

Uniquement quand un deploy précédent a **planté ou été interrompu** et a laissé le lock.
</details>

8. Quelles variables pour la fédération OIDC GitHub ?
<details><summary>Réponse</summary>

`DATABRICKS_AUTH_TYPE: github-oidc`, `DATABRICKS_HOST`, `DATABRICKS_CLIENT_ID`, et `permissions: id-token: write` dans le workflow.
</details>

9. Qui peut mettre un SP en `run_as` ?
<details><summary>Réponse</summary>

Le bundle doit être déployé par ce SP ou par quelqu'un qui a **CAN_USE** sur ce SP. Un non-admin ne peut mettre que son propre email en `user_name`.
</details>

10. Le code du wheel a changé mais le job exécute l'ancienne version. Pourquoi ?
<details><summary>Réponse</summary>

La **version** du wheel n'a pas changé et le compute garde l'ancien en cache : `dynamic_version: true` ou preset `artifacts_dynamic_version`.
</details>

## Sources
- https://docs.databricks.com/aws/en/dev-tools/bundles/ — nom actuel « Declarative Automation Bundles (formerly Databricks Asset Bundles) », cycle de vie
- https://docs.databricks.com/aws/en/dev-tools/cli/bundle-commands — `validate`, `plan`, `deploy` (flags, IDs suivis), `run`, `destroy`, `summary`, `generate`, `deployment bind/unbind/migrate`
- https://docs.databricks.com/aws/en/dev-tools/bundles/deployment-modes — modes development / production, presets et priorité
- https://docs.databricks.com/aws/en/dev-tools/bundles/reference — `bundle.deployment`, presets, `workspace` (`state_path`, `sync_mode`), `artifacts`, `bundle.engine`
- https://docs.databricks.com/aws/en/dev-tools/bundles/direct — moteur direct, versions du CLI (1.3, 1.8, 1.14, 1.20.0), migration, différences de comportement
- https://docs.databricks.com/aws/en/release-notes/dev-tools/bundles — moteur direct GA, renommage
- https://docs.databricks.com/aws/en/dev-tools/bundles/migrate-resources — `generate`, `bind`, doublons sans bind, plusieurs workspaces
- https://docs.databricks.com/aws/en/dev-tools/bundles/run-as — `run_as`, identités différentes (jobs et pipelines), CAN_USE sur le SP, non-admins
- https://docs.databricks.com/aws/en/dev-tools/bundles/library-dependencies — `artifacts` whl, `libraries`
- https://docs.databricks.com/aws/en/dev-tools/bundles/examples — environnement serverless, `environment_key` pour les wheels
- https://docs.databricks.com/aws/en/dev-tools/ci-cd/github — `databricks/setup-cli`, `github-oidc`, `id-token: write`, subject de la federation policy (15 juillet 2026)
- https://docs.databricks.com/aws/en/dev-tools/bundles/ci-cd — flux CI/CD, service principals, fédération, outils
