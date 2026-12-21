# Targets, modes de déploiement et presets — Databricks DE Associate
> Fiche détaillée du sujet « Targets » de la mind map de [05 — CI/CD](../05-cicd.md). Section du guide officiel : **Section 5 — Implementing CI/CD**, objectifs 2 et 3 (overrides de targets, déploiement et promotion dev / test / prod).

## L'essentiel en 5 lignes
1. Un **target** = un environnement (dev, test, prod) sous `targets:`. Il peut surcharger presque tous les mappings top-level.
2. **Un seul** target peut avoir **`default: true`** : c'est lui qui est utilisé quand on ne passe pas **`-t`**.
3. **`mode: development`** : noms préfixés **`[dev ${workspace.current_user.short_name}]`**, tag `dev`, **schedules et triggers en pause**, runs concurrents permis, pipelines en `development: true`, override de cluster permis, lock désactivé.
4. **`mode: production`** : vérifie la **branche Git** (`git.branch`), les pipelines en `development: false`, interdit l'override de cluster, et exige un **SP en `run_as`** ou à défaut `run_as` + `permissions` + chemins non personnels.
5. **`presets`** personnalisent ces comportements ; ordre : **réglage de la ressource > presets > défauts du mode**.

## Le mapping `targets`
### Clés autorisées sous un target
`default`, `mode`, `presets`, `workspace`, `variables`, `resources`, `artifacts`, `sync`, `permissions`, `run_as`, `git`, `bundle`.

- `bundle.cluster_id` (ou l'ancien `cluster_id` de target) : réutiliser un cluster existant, **en dev seulement**.
- Vieux nom : `environments:` → **`targets:`** ; `${bundle.environment}` → **`${bundle.target}`**.
- Le nom du target est disponible dans `${bundle.target}` (pratique pour suffixer les noms, schémas, chemins).

```yaml
targets:
  dev:
    mode: development
    default: true
    workspace:
      host: https://dbc-dev.cloud.databricks.com
  test:
    workspace:
      host: https://dbc-test.cloud.databricks.com
    variables:
      catalog: test_catalog
  prod:
    mode: production
    git:
      branch: main
    workspace:
      host: https://dbc-prod.cloud.databricks.com
      root_path: /Workspace/Shared/.bundle/${bundle.name}/${bundle.target}
    variables:
      catalog: prod_catalog
    run_as:
      service_principal_name: "<application-id>"
```

### `default: true` et l'option `-t`
- **Un et un seul** target peut porter `default: true`.
- `databricks bundle deploy` **sans `-t`** → target par défaut (souvent dev). D'où le piège : oublier `-t prod` en CI déploie en dev.
- Sélection explicite : `-t <nom>` / `--target <nom>` sur `validate`, `plan`, `deploy`, `run`, `summary`, `destroy`…
- Alternative sans flag : la variable d'environnement **`DATABRICKS_BUNDLE_TARGET`** (utilisée dans les exemples GitHub Actions de la doc).
- Le target ne choisit **pas** l'authentification : le workspace vient de `workspace.host` (+ profil correspondant) ou des variables `DATABRICKS_*`.

## Overrides de targets : comment la fusion marche
- Un target peut redéfinir n'importe quel morceau d'une ressource : schedule, taille du cluster, notifications, paramètres, permissions…
- La définition du target est **fusionnée** avec la définition top-level : ce qui n'est défini qu'à un endroit est **conservé**, ce qui est défini aux deux endroits prend la **valeur du target**.
- Les listes s'alignent par **clé** :
  - tâches de job : par **`task_key`** ;
  - job clusters : par **`job_cluster_key`** ;
  - clusters de pipeline : par **`label`**.
- Ce qui n'est pas redéfini dans le target **retombe** sur la définition top-level (ex. `notebook_task` gardé si on ne surcharge que le cluster).

```yaml
resources:
  jobs:
    sales_job:
      name: sales-job-${bundle.target}
      job_clusters:
        - job_cluster_key: main
          new_cluster:
            spark_version: 15.4.x-scala2.12
            node_type_id: i3.xlarge
            num_workers: 1
      tasks:
        - task_key: ingest
          job_cluster_key: main
          notebook_task:
            notebook_path: ../src/ingest.py

targets:
  prod:
    resources:
      jobs:
        sales_job:
          job_clusters:
            - job_cluster_key: main        # même clé → fusion
              new_cluster:
                num_workers: 8             # le target gagne
          schedule:
            quartz_cron_expression: "0 0 6 * * ?"
            timezone_id: Europe/Paris
          email_notifications:
            on_failure:
              - oncall@example.com
```

Résultat en prod : `spark_version` et `node_type_id` hérités, `num_workers: 8`, schedule et notifications ajoutés ; `tasks` inchangées.

- Vérifier le résultat : `databricks bundle validate -t prod -o json`.
- Les `variables` d'un target, son `run_as`, ses `permissions`, son `workspace` suivent la même logique de surcharge (permissions : combinées vers le niveau le plus haut).

## `mode: development`
| Comportement | Détail | Comment l'annuler pour une ressource |
|---|---|---|
| **Préfixe de nom** | `[dev ${workspace.current_user.short_name}]` sur les ressources (sauf fichiers et notebooks) | Preset `name_prefix` |
| **Tag `dev`** | Sur les jobs et pipelines | — |
| **Schedules et triggers en pause** | Schedule, file arrival, continuous… déployés en `PAUSED` | `pause_status: UNPAUSED` sur la ressource (ex. `schedule.pause_status`) |
| **Runs concurrents** | Activés sur les jobs déployés | `max_concurrent_runs: 1` sur le job |
| **Pipelines en dev** | `development: true` | — |
| **Override de cluster** | `--cluster-id` / `-c` ou `bundle.cluster_id` autorisés | — |
| **Deployment lock désactivé** | Plusieurs déploiements simultanés possibles | `bundle.deployment.lock.enabled: true` |

- **Isolation par utilisateur** : avec le `root_path` par défaut (dossier de l'utilisateur) et le préfixe `[dev short_name]`, deux développeurs déploient le **même** bundle dans le **même** workspace sans se marcher dessus.
- `${workspace.current_user.short_name}` est dérivé de l'identité courante (en gros la partie locale de l'email, ex. `alice` pour `alice@example.com`).
- Le mode **ne change pas de workspace** et ne crée rien : il modifie nommage, schedules, concurrence et lock.

```yaml
targets:
  dev:
    mode: development
    default: true
    resources:
      jobs:
        sales_job:
          schedule:
            pause_status: UNPAUSED   # on veut quand même que le schedule tourne en dev
```

## `mode: production`
| Contrôle | Détail |
|---|---|
| **Pipelines** | Vérifie que les pipelines déployés ont `development: false` |
| **Branche Git** | Vérifie que la branche courante = `git.branch` du target ; **`--force`** pour passer outre (déconseillé) |
| **Service principal** | Recommandé via `run_as.service_principal_name` |
| Sans SP | `run_as` **et** `permissions` doivent être définis ; `root_path`, `file_path`, `artifact_path`, `state_path` ne doivent **pas** pointer vers un utilisateur |
| **Cluster** | Override interdit (`--cluster-id` comme `cluster_id`) |
| **Noms et schedules** | Valeurs du YAML, **pas de préfixe**, schedules actifs |
| **Lock** | Deployment lock actif (`--force-lock` seulement après un deploy interrompu) |

- Conseil de la doc : déployer la prod dans un **dossier immuable, en lecture seule** (`/Workspace/Shared/...` avec permissions restreintes, ou dossier du SP) pour que les non-admins ne modifient pas les assets déployés. Les ressources d'un target production ne sont pas éditables depuis l'UI des bundles dans le workspace.

```yaml
targets:
  prod:
    mode: production
    git:
      branch: main
    workspace:
      host: https://dbc-prod.cloud.databricks.com
      root_path: /Workspace/Shared/.bundle/${bundle.name}/${bundle.target}
    run_as:
      user_name: deployer@example.com     # pas de SP → permissions obligatoires
    permissions:
      - group_name: data-engineers
        level: CAN_MANAGE
      - group_name: analysts
        level: CAN_VIEW
```

- Un target **sans `mode`** (ex. `test`) n'applique ni les transformations du dev ni les contrôles de la prod : les valeurs du YAML sont déployées telles quelles.

## `presets`
| Preset | Valeurs | Effet |
|---|---|---|
| `name_prefix` | chaîne | Préfixe ajouté au nom des ressources |
| `trigger_pause_status` | `PAUSED` / `UNPAUSED` | Statut de tous les schedules et triggers (toujours `PAUSED` en `mode: development`) |
| `jobs_max_concurrent_runs` | entier | `max_concurrent_runs` de tous les jobs |
| `pipelines_development` | `true` / `false` | Pipelines déployés en mode développement |
| `tags` | map | Tags sur les ressources qui en supportent (jobs, expériences ; pas les schémas) |
| `artifacts_dynamic_version` | `true` / `false` | Version dynamique des wheels à chaque déploiement |
| `source_linked_deployment` | — | **Déprécié** → `workspace.sync_mode` |

```yaml
targets:
  staging:
    presets:
      name_prefix: "staging_"
      trigger_pause_status: PAUSED
      jobs_max_concurrent_runs: 10
      pipelines_development: true
      tags:
        department: finance
```

**Priorité** : **réglage de la ressource > presets > défauts du mode**.
- Un job avec `max_concurrent_runs: 10` et le preset `jobs_max_concurrent_runs: 20` → **10**.
- Un schedule explicitement `UNPAUSED` reste actif même avec `trigger_pause_status: PAUSED`.
- Usage typique : un target `staging` qui se comporte « à moitié » comme le dev (préfixe propre, schedules en pause) sans le préfixe `[dev user]`.

## Promotion dev → test → prod
1. **Dev** (local ou dans le Git folder) : `databricks bundle deploy` → target par défaut, `mode: development`, ressources `[dev alice] …`, schedules en pause.
2. **PR** : la CI lance `bundle validate`, `bundle deploy -t test`, `bundle run -t test <job_tests>`.
3. **Merge sur `main`** : la CI lance `bundle deploy -t prod` avec le **service principal** ; le contrôle `git.branch: main` passe.
4. C'est le **même commit** redéployé vers un **autre target** : on ne copie jamais de notebooks à la main.

Détail de la CI dans [06 — Sécurité et CI](06-securite-ci.md).

## Tableaux de comparaison / de décision
| | `mode: development` | `mode: production` | Pas de mode |
|---|---|---|---|
| Préfixe de nom | `[dev short_name]` | Aucun | Aucun |
| Schedules / triggers | En pause | Actifs | Valeur du YAML |
| Runs concurrents | Autorisés | Valeur du YAML | Valeur du YAML |
| Pipelines | `development: true` | Vérifie `development: false` | Valeur du YAML |
| `--cluster-id` | Autorisé | Interdit | — |
| Deployment lock | Désactivé | Actif | Actif |
| Branche Git | Non vérifiée | Vérifiée si `git.branch` | Non vérifiée |
| `run_as` / `permissions` | Libre | SP recommandé, sinon obligatoires | Libre |

| Je veux… | Je mets… |
|---|---|
| Déployer sans `-t` vers dev | `default: true` sur dev |
| Plus de workers en prod seulement | Override de `job_clusters` (même `job_cluster_key`) dans `targets.prod.resources` |
| Un schedule actif en dev | `pause_status: UNPAUSED` sur la ressource |
| Interdire le deploy prod depuis une feature branch | `mode: production` + `git.branch: main` |
| Un préfixe custom en staging | `presets.name_prefix` |
| Un catalog différent par environnement | `targets.<t>.variables.catalog` |

## Pièges d'examen
- Oublier `-t` : c'est le target `default: true` qui est déployé.
- Mettre `default: true` sur deux targets : invalide, un seul.
- Croire que `mode: development` pointe vers un autre workspace : il ne change que nommage, schedules, concurrence, pipelines et lock.
- S'étonner qu'un job déployé en dev ne tourne jamais : son schedule est **en pause** par le mode.
- Deploy prod en échec depuis `feature/x` : c'est le contrôle `git.branch` ; `--force` passe outre, à éviter.
- Deploy prod en échec faute de `run_as` / `permissions` sans SP, ou avec un `root_path` dans `/Workspace/Users/...` : contrôles du mode production.
- Utiliser `--cluster-id` en prod : interdit.
- Croire qu'un override de target remplace toute la ressource : il **fusionne** (par `task_key`, `job_cluster_key`, `label`).
- Croire que les presets passent avant la config de la ressource : c'est l'inverse.
- Confondre `--force` (contrôles comme la branche Git) et `--force-lock` (verrou de déploiement).

## Questions flash
1. Combien de targets peuvent avoir `default: true` ?
<details><summary>Réponse</summary>

Un seul.
</details>

2. Quel préfixe applique `mode: development` ?
<details><summary>Réponse</summary>

`[dev ${workspace.current_user.short_name}]`, plus un tag `dev` sur jobs et pipelines.
</details>

3. Comment garder un schedule actif dans un target de développement ?
<details><summary>Réponse</summary>

Mettre `pause_status: UNPAUSED` sur le schedule (ou trigger) de la ressource.
</details>

4. Que vérifie `mode: production` côté Git ?
<details><summary>Réponse</summary>

Que la branche courante correspond à `git.branch` du target ; `--force` permet de passer outre.
</details>

5. Sans service principal en prod, que faut-il obligatoirement ?
<details><summary>Réponse</summary>

`run_as` et `permissions` définis, et des chemins (`root_path`, `state_path`…) qui ne pointent pas vers un utilisateur.
</details>

6. Sur quelle clé se fusionnent les job clusters entre top-level et target ?
<details><summary>Réponse</summary>

`job_cluster_key` (tâches : `task_key` ; clusters de pipeline : `label`). La valeur du target gagne.
</details>

7. Quel ordre de priorité entre ressource, presets et mode ?
<details><summary>Réponse</summary>

Réglage de la ressource > presets > défauts du mode.
</details>

8. Le deployment lock est-il actif en dev ?
<details><summary>Réponse</summary>

Non, il est désactivé en `mode: development` (réactivable avec `bundle.deployment.lock.enabled: true`).
</details>

9. Comment choisir un target sans `-t` en CI ?
<details><summary>Réponse</summary>

Avec la variable d'environnement `DATABRICKS_BUNDLE_TARGET` (ou en s'appuyant sur `default: true`, risqué).
</details>

10. Peut-on utiliser `--cluster-id` avec un target production ?
<details><summary>Réponse</summary>

Non, l'override de cluster est interdit en `mode: production`.
</details>

## Sources
- https://docs.databricks.com/aws/en/dev-tools/bundles/deployment-modes — comportements des modes development et production, presets, priorité
- https://docs.databricks.com/aws/en/dev-tools/bundles/settings — clés d'un target, un seul `default: true`, repli sur le top-level
- https://docs.databricks.com/aws/en/dev-tools/bundles/reference — liste des presets, `bundle.cluster_id`, `deployment.lock`
- https://docs.databricks.com/aws/en/dev-tools/bundles/job-task-override — fusion par `task_key` et `job_cluster_key`
- https://docs.databricks.com/aws/en/dev-tools/bundles/cluster-override — fusion des clusters de pipeline par `label`, le target gagne
- https://docs.databricks.com/aws/en/dev-tools/bundles/workspace-deploy — ressources non éditables en production
- https://docs.databricks.com/aws/en/dev-tools/cli/bundle-commands — `-t`, `--force`, `--force-lock`, `--cluster-id`
- https://docs.databricks.com/aws/en/dev-tools/ci-cd/github — `DATABRICKS_BUNDLE_TARGET`
