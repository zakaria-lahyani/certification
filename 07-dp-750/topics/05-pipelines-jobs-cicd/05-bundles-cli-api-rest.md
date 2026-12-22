# Déployer des Declarative Automation Bundles : CLI, Azure DevOps et API REST — DP-750
> Fiche détaillée du sujet « Bundles » de [05 — Pipelines, Lakeflow Jobs et cycle de vie](../05-pipelines-jobs-cicd.md). Objectif(s) officiel(s) : **Configure and package Declarative Automation Bundles**, **Deploy a bundle by using the Databricks CLI**, **Deploy a bundle by using REST APIs**.

## L'essentiel en 5 lignes
- Bundle = infrastructure as code : `databricks.yml` à la racine, `resources`, `variables`, `targets` ; le CLI fait `validate` → `plan` → `deploy -t` → `run`.
- En CI : `--auto-approve` ; verrou bloqué : `--force-lock` ; ne pas casser un run en cours : `--fail-on-active-runs`.
- Azure DevOps : service connection **Azure Resource Manager** en **workload identity federation**, CLI lancé dans `AzureCLI@2` (`useGlobalConfig: true`) ; le SP doit être ajouté au workspace.
- Il n'existe pas d'endpoint REST documenté « déployer un bundle ». Le CLI appelle les API REST (Workspace, Jobs 2.2, Pipelines) ; chaque clé YAML d'une ressource = un champ de la requête `create`.
- Appel REST direct : jeton Entra ID pour la ressource `2ff814a6-3304-4ab8-85cb-cd0e6f879c1d`, puis `workspace/import`, `jobs/create` ou `jobs/reset`, `jobs/run-now`.

## Ce qui est déjà vu ailleurs
- Structure, `include`, `resources`, `run_as`, `permissions`, `artifacts` : [DE Associate — Bundles](../../../01-databricks-de-associate/topics/05-cicd/02-bundles.md).
- Targets, modes development / production, presets : [DE Associate — Targets](../../../01-databricks-de-associate/topics/05-cicd/03-targets.md).
- Variables, `lookup`, priorité `--var` > `BUNDLE_VAR_` : [DE Associate — Variables](../../../01-databricks-de-associate/topics/05-cicd/04-variables.md).
- Commandes `bundle` (`generate`, `bind`, `summary`, `destroy`) et auth OAuth U2M : [DE Associate — CLI](../../../01-databricks-de-associate/topics/05-cicd/05-cli.md).
- OAuth M2M, fédération GitHub, exemple Azure DevOps avec secret OAuth, `BUNDLE_VAR_` et secret scopes : [DE Associate — Sécurité CI](../../../01-databricks-de-associate/topics/05-cicd/06-securite-ci.md).
- État, lock, moteur direct, erreurs de déploiement : [DE Pro — Bundles](../../../02-databricks-de-professional/topics/08-debugging-deploying/04-bundles.md).

Cette fiche ajoute : le packaging tel que Microsoft le présente, les options du `deploy` en CI, l'**authentification Azure DevOps** par service connection, le déploiement depuis le **workspace**, et le déploiement par **API REST**.

## Configurer et packager un bundle (vue Microsoft)
```yaml
bundle:
  name: sales-pipeline

include:
  - resources/*.yml

variables:
  catalog:
    description: Catalogue cible
    default: dev

artifacts:
  sales_lib:
    type: whl
    path: ./src

resources:
  jobs:
    sales_daily:
      name: sales_daily
      tasks:
        - task_key: ingest
          notebook_task:
            notebook_path: ./notebooks/ingest.py
            base_parameters: { catalog: "${var.catalog}" }
        - task_key: transform
          depends_on: [{ task_key: ingest }]
          notebook_task: { notebook_path: ./notebooks/transform.py }

targets:
  dev:
    default: true
    mode: development
    workspace:
      host: https://adb-1111111111111111.1.azuredatabricks.net
  staging:
    presets:
      name_prefix: staging_
      trigger_pause_status: PAUSED
      tags: { environment: staging }
    variables: { catalog: staging }
  prod:
    mode: production
    workspace:
      host: https://adb-2222222222222222.2.azuredatabricks.net
    variables: { catalog: prod }
```
- `databricks.yml` est **obligatoire à la racine** ; le reste se découpe en fichiers inclus.
- Chemins des tâches **relatifs au fichier YAML** qui les déclare ; le CLI les résout au déploiement.
- Un target = un environnement, souvent un **workspace Azure Databricks différent** (`workspace.host`).
- `mode: development` : préfixe `[dev <user>]`, schedules en pause, runs concurrents. `mode: production` : contrôle de la branche Git (`git` mapping) et SP recommandé. `presets` : réglages fins pour un staging.
- La configuration peut aussi s'écrire en **Python** au lieu du YAML.
- `artifacts` : construit le **wheel** au `deploy` ; c'est le « package » du code.

## Déployer avec le Databricks CLI
```bash
databricks bundle validate -t staging            # syntaxe, références, variables
databricks bundle plan -t staging                # create / update / delete prévus, sans rien changer
databricks bundle deploy -t staging --auto-approve
databricks bundle summary -t staging             # ressources déployées et URL
databricks bundle run -t staging sales_daily     # lance la version déjà déployée
databricks bundle open sales_daily               # ouvre la ressource dans le navigateur
```

| Option ou fait | À retenir |
|---|---|
| `-t <target>` | Sans `-t`, c'est le target `default: true` |
| `--auto-approve` | Pas de confirmation interactive : obligatoire dans un agent de CI |
| `--force-lock` | Lever un verrou laissé par un deploy interrompu, **seulement** si aucun deploy ne tourne |
| `--fail-on-active-runs` | Faire échouer le deploy si des jobs ou pipelines du bundle tournent |
| État de déploiement | Stocké dans le workspace : ressource ajoutée = créée, modifiée = mise à jour, **retirée du YAML = supprimée** |
| Identité d'un déploiement | Nom du bundle + target + **identité qui déploie** : deux personnes qui déploient le même target créent des conflits, d'où un SP unique en partagé |
| Moteur | Moteur **direct** GA depuis le CLI 1.3.0 (juin 2026) ; moteur Terraform **retiré** dans le CLI 1.20.0 (oct. 2026) |
| Historique | *Deployment history* (Beta, CLI 1.23.0+) : qui a déployé, quand, quoi |
| Erreur d'authentification | `databricks auth login --host <url>` (poste de dev) ou vérifier la service connection (CI) |

## Authentifier Azure DevOps sur Azure Databricks
Prérequis : le **service principal** (Entra ID) existe **et a été ajouté au workspace** avec les bons droits ; sinon l'auth échoue même si le pipeline est bien écrit.

| Méthode (service connection Azure Resource Manager) | Principe | Quand |
|---|---|---|
| **Workload identity federation** (recommandée) | OIDC : Azure DevOps obtient un jeton sans secret | Par défaut |
| Service principal avec **client secret** | Secret Entra exposé par `addSpnToEnvironment`, réexporté en `ARM_CLIENT_ID` / `ARM_CLIENT_SECRET` / `ARM_TENANT_ID` | Partager l'auth entre tâches, réduire la latence |
| **Managed identity** | Identité de la VM de l'agent ; rôle **Contributor** sur le workspace | Agents **auto-hébergés** seulement |
| OAuth M2M Databricks | `DATABRICKS_HOST`, `DATABRICKS_CLIENT_ID`, `DATABRICKS_CLIENT_SECRET` (secret OAuth Databricks du SP) | Exemple « release pipeline » de la doc ; secret à stocker |

```yaml
# azure-pipelines.yml : déploiement en prod avec workload identity federation
trigger:
  branches: { include: [main] }
pool:
  vmImage: ubuntu-latest
steps:
  - checkout: self
  - script: curl -fsSL https://raw.githubusercontent.com/databricks/setup-cli/main/install.sh | sh
    displayName: Install Databricks CLI
  - task: AzureCLI@2
    displayName: Validate and deploy bundle
    inputs:
      azureSubscription: sc-databricks-prod      # service connection ARM (WIF)
      useGlobalConfig: true                      # les sous-processus du CLI voient la session az
      scriptType: bash
      scriptLocation: inlineScript
      inlineScript: |
        export DATABRICKS_HOST=https://adb-2222222222222222.2.azuredatabricks.net
        databricks bundle validate -t prod
        databricks bundle deploy -t prod --auto-approve
```
- Dans `AzureCLI@2`, le CLI Databricks s'authentifie **par Azure CLI** ; chaque tâche s'authentifie de nouveau (un peu de latence, aucun secret).
- Deux identités : celle de la CI **déploie** ; `run_as` du bundle fixe celle qui **exécute** les jobs.
- Approbation humaine avant la prod : un *environment* Azure DevOps avec approbation, ou une étape manuelle.

## Déployer depuis le workspace (sans CLI)
- Ouvrir `databricks.yml` dans le workspace (souvent dans un Git folder), icône **Deployments**, choisir un target, **Deploy** : validation, dialogue de confirmation, puis liste des ressources.
- Le déploiement et les runs s'exécutent **en tant qu'utilisateur courant**.
- Un bundle a une identité unique dans le workspace : déployé depuis le poste ou depuis le workspace, ses ressources **ne sont pas dupliquées**.
- En développement, déploiement **source-linked** par défaut : les ressources pointent vers les fichiers du workspace, sans copie (désactivable avec `workspace.sync_mode: overwrite`).
- Limite : l'UI ne déploie pas **vers un autre workspace**. Pour la prod sur un autre workspace : CLI dans une CI.
- Microsoft : le CLI reste l'approche **recommandée pour la CI/CD** ; le workspace sert à la collaboration ponctuelle.

## Déployer par API REST
### Ce que dit la doc
- Aucune page de référence ne décrit un endpoint REST qui prend un bundle et le déploie (relevé du 22 décembre 2026). Le service `bundle_deployments` du SDK gère seulement les **métadonnées** de déploiement (versions, verrou, historique).
- La doc des ressources de bundle : chaque ressource **correspond à un objet de l'API REST**, et les champs de la requête `create` de cet objet, écrits en YAML, sont les clés supportées. Le YAML d'un job est donc le corps de `POST /api/2.2/jobs/create`.
- `databricks bundle deploy` est un client de ces API : import des fichiers dans le workspace, création ou mise à jour des jobs et pipelines, mémorisation des ID dans l'état.

### Les appels utiles

| Étape | Endpoint |
|---|---|
| Obtenir un jeton Entra ID | `az account get-access-token --resource 2ff814a6-3304-4ab8-85cb-cd0e6f879c1d` (ou client credentials sur `login.microsoftonline.com`, scope `2ff814a6-.../.default`) |
| Créer un dossier | `POST /api/2.0/workspace/mkdirs` |
| Importer un notebook ou un fichier | `POST /api/2.0/workspace/import` (`path`, `format` : `SOURCE`, `AUTO`, `JUPYTER`…, `language`, `content` en base64, `overwrite`) ; 10 Mo maximum |
| Créer un job | `POST /api/2.2/jobs/create` → `job_id` |
| Remplacer toute la définition d'un job | `POST /api/2.2/jobs/reset` (`job_id`, `new_settings`) |
| Modifier une partie d'un job | `POST /api/2.2/jobs/update` |
| Retrouver un job par nom | `GET /api/2.2/jobs/list?name=...` |
| Créer / modifier un pipeline | `POST /api/2.0/pipelines` / `PUT /api/2.0/pipelines/{pipeline_id}` |
| Lancer un job / un update de pipeline | `POST /api/2.2/jobs/run-now` / `POST /api/2.0/pipelines/{id}/updates` |
| Suivre un run | `GET /api/2.2/jobs/runs/get?run_id=...` |
| Mettre à jour un Git folder | `PATCH /api/2.0/repos/{id}` (`branch` ou `tag`) |

```bash
HOST=https://adb-2222222222222222.2.azuredatabricks.net
TOKEN=$(az account get-access-token --resource 2ff814a6-3304-4ab8-85cb-cd0e6f879c1d --query accessToken -o tsv)
H=(-H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json")

curl -s "${H[@]}" -X POST $HOST/api/2.0/workspace/mkdirs -d '{"path":"/Shared/sales"}'
curl -s "${H[@]}" -X POST $HOST/api/2.0/workspace/import -d "{
  \"path\":\"/Shared/sales/ingest\", \"format\":\"SOURCE\", \"language\":\"PYTHON\",
  \"overwrite\":true, \"content\":\"$(base64 -w0 notebooks/ingest.py)\"}"

JOB_ID=$(curl -s "${H[@]}" "$HOST/api/2.2/jobs/list?name=sales_daily" | jq -r '.jobs[0].job_id // empty')
if [ -z "$JOB_ID" ]; then
  JOB_ID=$(curl -s "${H[@]}" -X POST $HOST/api/2.2/jobs/create -d @job.json | jq -r .job_id)
else
  curl -s "${H[@]}" -X POST $HOST/api/2.2/jobs/reset \
       -d "{\"job_id\": $JOB_ID, \"new_settings\": $(cat job.json)}"
fi
curl -s "${H[@]}" -X POST $HOST/api/2.2/jobs/run-now -d "{\"job_id\": $JOB_ID}"
```
- Le jeton Entra ID manuel expire en **environ une heure** ; Databricks déconseille sa gestion manuelle et préfère l'auth unifiée (CLI, SDK). Pour un SP non encore présent dans le workspace mais **Contributor** sur la ressource Azure, ajouter les en-têtes `X-Databricks-Azure-SP-Management-Token` et `X-Databricks-Azure-Workspace-Resource-Id`.
- `jobs/reset` **remplace tout** (un champ absent est supprimé) ; `jobs/update` ne change que les champs fournis.
- Obtenir la définition d'un job existant : l'UI du job affiche sa définition JSON pour les endpoints `get`, `create` et `reset`, ou son YAML (*Switch to code version (YAML)*) ; en ligne de commande, `databricks jobs get <id> -o json`.

### Ce que l'on perd sans le CLI

| Fonction du bundle | Avec l'API seule |
|---|---|
| État : savoir quelles ressources supprimer | À coder (sinon des jobs orphelins restent) |
| Variables, targets, presets, `mode` | À coder (templating, un fichier par environnement) |
| Build du wheel (`artifacts`) | À faire avant, puis upload |
| Verrou contre deux déploiements simultanés | Absent |
| `bundle destroy`, `bind`, `generate` | Absents |

Conclusion d'examen : l'API REST sert à automatiser **sans** installer le CLI (outil maison, Logic App, contrainte d'agent), ou à piloter une ressource précise ; pour un projet complet, la réponse recommandée reste le bundle déployé par le CLI.

## Tableaux de comparaison / de décision

| L'énoncé dit… | Réponse |
|---|---|
| « Vérifier la configuration avant tout déploiement » | `databricks bundle validate` |
| « Voir ce qui sera créé ou supprimé sans rien changer » | `databricks bundle plan -t <target>` |
| « Le deploy échoue sur un verrou après un agent tué » | `--force-lock` (si aucun autre deploy ne tourne) |
| « Le deploy demande une confirmation et bloque la CI » | `--auto-approve` |
| « Ne pas interrompre un job en cours pendant le déploiement » | `--fail-on-active-runs` |
| « Azure DevOps sans secret à stocker » | Service connection ARM en workload identity federation + `AzureCLI@2` |
| « Agent auto-hébergé avec identité Azure » | Managed identity, Contributor sur le workspace |
| « Pas de CLI possible, il faut créer le job par HTTP » | Jeton Entra ID + `workspace/import` + `jobs/create` (ou `reset`) |
| « Mettre à jour toute la définition d'un job existant par API » | `jobs/reset` |
| « Déployer depuis le workspace vers un autre workspace » | Impossible depuis l'UI : CLI en CI |

## Pièges d'examen
- Chercher un `POST /api/2.x/bundles/deploy` : non documenté ; on combine les API des ressources (ou on lance le CLI).
- Oublier d'**ajouter le SP au workspace** : la service connection fonctionne côté Azure, mais Databricks refuse l'accès.
- Lancer `databricks bundle deploy` hors d'`AzureCLI@2` (ou sans `useGlobalConfig`) avec l'auth Azure CLI : pas de session.
- Utiliser `jobs/update` pour aligner un job sur un fichier complet : les champs supprimés du fichier restent ; c'est `jobs/reset`.
- Stocker un PAT ou un secret OAuth dans le dépôt : variables secrètes de la CI, Key Vault ou fédération.
- Croire que `bundle run` redéploie : il lance la version **déjà déployée**.
- Utiliser `--force-lock` par réflexe : deux déploiements concurrents peuvent corrompre l'état.
- Supposer qu'un job retiré du YAML reste en place : le prochain `deploy` le **supprime**.
- Proposer le moteur Terraform pour un nouveau bundle : il est retiré depuis le CLI 1.20.0.

## Questions flash
1. Quel fichier doit se trouver à la racine d'un bundle ?
<details><summary>Réponse</summary>

`databricks.yml`.
</details>

2. Quelle commande prévisualise un déploiement sans rien modifier ?
<details><summary>Réponse</summary>

`databricks bundle plan` (avec `-t` pour un target non par défaut).
</details>

3. Quelle option évite la confirmation interactive en CI ?
<details><summary>Réponse</summary>

`--auto-approve`.
</details>

4. Qu'est-ce qui identifie un déploiement de bundle ?
<details><summary>Réponse</summary>

Le nom du bundle, le target et l'identité qui déploie.
</details>

5. Quelle méthode d'authentification Azure DevOps Databricks recommande-t-il ?
<details><summary>Réponse</summary>

Une service connection Azure Resource Manager en workload identity federation, avec le CLI lancé dans `AzureCLI@2`.
</details>

6. Quel est l'identifiant de ressource Azure Databricks pour demander un jeton Entra ID ?
<details><summary>Réponse</summary>

`2ff814a6-3304-4ab8-85cb-cd0e6f879c1d`.
</details>

7. Quelle différence entre `jobs/reset` et `jobs/update` ?
<details><summary>Réponse</summary>

`reset` remplace toute la définition du job ; `update` ne modifie que les champs fournis.
</details>

8. Quelle est la taille maximale du contenu d'un `workspace/import` ?
<details><summary>Réponse</summary>

10 Mo (contenu encodé en base64).
</details>

9. Pourquoi les clés YAML d'un job de bundle ressemblent-elles au JSON de l'API Jobs ?
<details><summary>Réponse</summary>

Parce que chaque ressource de bundle correspond à un objet de l'API REST : les champs de la requête `create` sont les clés supportées.
</details>

10. Peut-on déployer un bundle vers un autre workspace depuis l'UI du workspace ?
<details><summary>Réponse</summary>

Non : le déploiement depuis l'UI ne vise que le workspace courant ; pour un autre workspace, CLI en CI.
</details>

## Points non confirmés
- L'objectif « Deploy a bundle by using REST APIs » n'a pas de page dédiée dans la doc Azure Databricks ni dans le module Microsoft Learn (qui ne traite que le CLI). L'interprétation retenue (API des ressources : Workspace, Jobs, Pipelines, Repos ; le CLI comme client REST) est à vérifier sur l'examen blanc officiel.
- Le service SDK `bundle_deployments` (métadonnées, verrou, versions) est-il exposé comme API REST publique et stable ? À vérifier.

## Sources
- https://learn.microsoft.com/en-us/training/modules/implement-development-lifecycle-processes-in-azure-databricks/5-configure-package-databricks-asset-bundles — structure, variables, ressources, targets, presets, config Python
- https://learn.microsoft.com/en-us/training/modules/implement-development-lifecycle-processes-in-azure-databricks/6-deploy-bundle-databricks-cli — validate, plan, deploy, summary, open, `--auto-approve`, `--force-lock`, `--fail-on-active-runs`, identité de déploiement
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/auth/auth-with-azure-devops — service connections, WIF, `AzureCLI@2`, `useGlobalConfig`, client secret, managed identity
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/ci-cd/azure-devops — exemple build et release, OAuth M2M, `DATABRICKS_BUNDLE_ROOT`
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/bundles/workspace-deploy — déploiement depuis le workspace, utilisateur courant, source-linked, pas de cross-workspace
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/bundles/resources — ressources = objets de l'API REST, champs de `create`
- https://docs.databricks.com/aws/en/release-notes/dev-tools/bundles — moteur direct GA (CLI 1.3.0), Terraform retiré (CLI 1.20.0), deployment history (CLI 1.23.0)
- https://databricks-sdk-py.readthedocs.io/en/latest/workspace/bundledeployments/bundle_deployments.html — service de métadonnées de déploiement
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/auth/aad-token-manual — jeton Entra ID, ressource `2ff814a6-...`, en-têtes de management, expiration
- https://docs.databricks.com/api/workspace/workspace/import — `workspace/import`, formats, 10 Mo
- https://docs.databricks.com/api/workspace/jobs/reset — `jobs/reset` et `jobs/update` (API 2.2)
- https://learn.microsoft.com/en-us/azure/databricks/jobs/advanced — JSON des jobs pour `get`, `create`, `reset`
