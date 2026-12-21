# CI/CD avec les Git folders (ex-Repos) — Databricks DE Professional
> Fiche détaillée du sujet « Git folders » de la mind map de [08 — Debugging and Deploying](../08-debugging-deploying.md). Section(s) du guide officiel : **Section 8 — Debugging and Deploying**, objectif 4 (*Configure Git-based CI/CD workflows using Databricks Git folders (formerly Repos) to deploy notebooks and code*).

## L'essentiel en 5 lignes
- Trois flux officiels : **Admin** (crée les Git folders de prod hors des dossiers utilisateurs, avec un **SP** qui a un Git credential), **User** (clone dans `/Workspace/Users/<email>/`, **une branche de feature par dev**, Commit & Push), **Merge** (**PR chez le provider Git**, puis l'automatisation met à jour le Git folder de prod).
- Droits sur le Git folder de prod : **Can Run** pour les utilisateurs du projet et le SP d'automatisation, **Can View** optionnel pour tous ; seuls **admins et SP** modifient.
- Mise à jour du dossier de prod **uniquement par automatisation** : `databricks repos update <chemin|id> --branch main` (ou `--tag v1.4.0`) depuis la CI, ou job planifié avec `w.repos.update(...)` du SDK.
- Databricks **recommande les bundles** pour la CI/CD ; le Git folder de prod suffit si l'on veut **seulement pousser du code** dans le workspace. Jobs à **source Git** : snapshot du commit au début du run, **même commit pour toutes les tâches**.
- Limites : **1 GB** par branche de travail, **2 GB** de mémoire et **4 GB** d'écritures disque par opération Git, fichiers > **10 MB** non affichables, < **20 000** assets conseillés ; **HTTPS** seulement (pas SSH), pas de signature GPG, pas de submodules (hors Git CLI).

## Git folders : rappels et opérations
- « *A visual Git client and API that integrates Git repositories within your workspace.* » Ancien nom : **Repos** (chemins historiques `/Repos/...`).
- Chaque utilisateur configure son **Git credential** (PAT ou OAuth du provider) ; cloner exige **CAN MANAGE** sur le dossier parent.
- Providers (valeurs du CLI) : `gitHub`, `gitHubEnterprise`, `gitLab`, `gitLabEnterpriseEdition`, `bitbucketCloud`, `bitbucketServer`, `azureDevOpsServices`, `awsCodeCommit`. Serveurs privés non exposés à Internet : **Git server proxy** ou **Serverless Private Git**.

| Opération UI | Ce qu'elle fait | À retenir |
|---|---|---|
| Clone | Crée le Git folder depuis une URL | **Sparse checkout** optionnel (patterns *cone*) ; **impossible à désactiver** ensuite ; pas d'exclusion `!` |
| Create branch / Switch | Nouvelle branche depuis une base / changement de branche | Les modifications non commitées **suivent** sur la nouvelle branche (sauf conflit) |
| Commit & Push | Commit avec message **obligatoire** puis push | Sorties des notebooks **non incluses** par défaut en format source |
| Pull | Met à jour depuis le remote | **Efface l'état du notebook** (sorties, commentaires, historique de version, widgets) |
| Merge | `git merge` | Recommandé plutôt que rebase pour les débutants |
| Rebase | Réécrit l'historique puis `push --force` | Risqué pour les collaborateurs |
| Reset | `git reset --hard` + `push --force` | Perd les changements commités **et** non commités, local **et** remote |
| Résolution de conflits | Manuelle, tout courant / tout entrant, ou abort | — |

- **Pas de création de PR** dans Databricks : on crée la branche, on pousse, puis la PR se fait **dans l'interface du provider**.
- **Suppression de branche** : chez le provider ; une branche supprimée au remote peut rester localement jusqu'à **30 jours**.
- **Git CLI** (Public Preview) : commandes Git standard depuis le web terminal, un notebook ou Genie Code sur serverless (`git stash`, `git rebase -i`…) ; repos limités à **10 000 fichiers** pendant la preview ; allowlists d'URL Git non appliquées aux commandes brutes.

## Branche par développeur (flux User)
```text
/Workspace/Users/alice@corp.com/sales_etl      -> branche feature/alice-dedup
/Workspace/Users/bob@corp.com/sales_etl        -> branche feature/bob-new-source
/Workspace/Production/sales_etl                -> branche main (lecture/exécution seulement)
```
- Chaque dev clone le repo dans **son** dossier utilisateur, crée une **branche de feature** depuis `main`, édite, **Commit & Push**.
- « *Only one user performs Git operations on each Git folder.* » Un Git folder **partagé** entre plusieurs personnes pose problème : changer de branche le change **pour tout le monde** qui utilise ce dossier.
- Changer de branche peut **supprimer** des assets absents de la nouvelle branche ; les restaurer crée de **nouveaux IDs et URLs** (liens de jobs cassés).
- Les librairies Python d'un Git folder ont **priorité** sur les librairies de même nom installées sur le compute.

## Pull request chez le provider (flux Merge)
1. Le dev pousse sa branche depuis le Git folder.
2. Il ouvre la **PR dans GitHub / GitLab / Azure DevOps…** ; revue de code, CI (tests unitaires, `bundle validate`).
3. Merge dans la **branche de déploiement** (`main` ou `release`).
4. L'automatisation met à jour le **Git folder de prod** (ou déploie le bundle).

## Git folder de prod et Can Run (flux Admin)
**Création par un admin**
1. Choisir le repo et la **branche de déploiement**.
2. Créer ou réutiliser un **service principal** et lui configurer un **Git credential** pour ce repo.
3. Créer le Git folder **hors des dossiers utilisateurs**, dans un dossier de premier niveau nommé par usage (projet, équipe, stage), ex. `/Workspace/Production/sales_etl`.
4. **Share** → permissions.
5. Le garder synchronisé par automatisation.

**Permissions**
| Qui | Droit |
|---|---|
| Utilisateurs du projet qui lancent les workflows | **Can Run** |
| SP qui exécute l'automatisation sur le dossier | **Can Run** (et droits de mise à jour) |
| Tous les utilisateurs du workspace (découverte) | **Can View** (optionnel) |
| Édition | **Admins et SP seulement** |

**Git credential d'un SP**
```bash
# Authentifier le CLI en tant que SP (OAuth M2M)
export DATABRICKS_HOST=https://prod-workspace.cloud.databricks.com
export DATABRICKS_CLIENT_ID=<application-id>
export DATABRICKS_CLIENT_SECRET=<oauth-secret>
# Ajouter le Git credential du SP (PAT du provider + username/email)
databricks git-credentials create gitHub --personal-access-token <github-pat> --git-username ci-bot
```
- Syntaxe : `databricks git-credentials create GIT_PROVIDER` avec `--personal-access-token`, `--git-username` ou `--git-email`, `--json`.
- Dans l'UI : *Settings > Identity and access > Service principals* → *Git integration* → *Add Git credential*.

## Mettre à jour le dossier de prod : `repos update` (branche ou tag)
```bash
# Créer un Git folder par le CLI (provider en argument positionnel)
databricks repos create https://github.com/org/sales_etl.git gitHub --path /Workspace/Production/sales_etl

# Après le merge : suivre la tête de main
databricks repos update /Workspace/Production/sales_etl --branch main

# Release figée sur un tag (HEAD détachée)
databricks repos update /Workspace/Production/sales_etl --tag v1.4.0

# Vérifier le commit courant
databricks repos get /Workspace/Production/sales_etl
```
- Syntaxe : `databricks repos update REPO_ID_OR_PATH [--branch string | --tag string | --json JSON]` ; accepte un **ID** ou un **chemin**.
- Autres commandes : `repos get`, `repos list --path-prefix`, `repos delete`.

**Depuis GitHub Actions** (exemple de la doc) :
```yaml
- uses: databricks/setup-cli@main
- run: databricks repos update /Workspace/Production/sales_etl --branch main
  env:
    DATABRICKS_AUTH_TYPE: github-oidc
    DATABRICKS_HOST: ${{ vars.DATABRICKS_HOST }}
    DATABRICKS_CLIENT_ID: ${{ vars.DATABRICKS_CLIENT_ID }}
```

**Sans CI externe** : notebook planifié dans un job qui appelle le SDK.
```python
from databricks.sdk import WorkspaceClient
w = WorkspaceClient()
repo_id = w.workspace.get_status("/Workspace/Production/sales_etl").object_id
w.repos.update(repo_id=repo_id, branch="main")
```

⚠️ Des jobs qui tournent **pendant** une opération Git peuvent voir un **mélange** d'anciens et de nouveaux notebooks. Pour l'éviter, configurer les tâches avec le **provider Git comme source** (job à source Git) ou déployer par bundle.

## Jobs à source Git (`git_source`)
```json
"git_source": {
  "git_url": "https://github.com/org/sales_etl",
  "git_provider": "gitHub",
  "git_branch": "release"
}
```
- Une seule référence : **branche**, **tag** ou **commit**.
- Au **début du run**, Databricks prend un **snapshot** du commit : **toutes les tâches** du run utilisent le **même commit** (SHA visible dans *Task run details*).
- Types de tâches : notebooks, scripts Python, fichiers SQL, projets dbt.
- Limites : une tâche à source distante **ne peut pas écrire dans les workspace files** (données temporaires sur le disque du driver, persistantes dans un volume ou une table).
- **Sparse checkout** (`git_source.sparse_checkout.patterns`) : cache par workspace + URL + **commit exact** + pattern, valable **1 semaine** ; utile pour les gros repos (> **2 500** fichiers) sur des branches **peu mises à jour** ; éviter `main` (chaque commit invalide le cache) → branche de release mise à jour à intervalle fixe ; au-delà de **300 000 fichiers/heure** les jobs ne finissent plus de façon fiable.
- Position de la doc des jobs : **Git folders pour l'itération de développement**, **dépôt distant** (source Git) pour **staging et production**.
- **Avec un bundle**, ne pas utiliser `git_source` ni `source: GIT` : les tâches prennent le **workspace** comme source (fichiers déployés par le bundle).
- Crédentials : la tâche clone avec le Git credential de l'identité d'exécution ; sans credential configuré, le clone échoue.

## Bundles recommandés
- « *Databricks recommends Declarative Automation Bundles to package and deploy CI/CD workflows.* » Le Git folder de prod est une alternative quand on veut **seulement déployer du code** dans le workspace.
- Combinaison conseillée : définir jobs et pipelines **en source** avec un bundle, et les éditer / déployer depuis un **Git folder** (bundle dans le workspace : un `databricks.yml` à la racine du Git folder, déploiement par l'UI en tant qu'utilisateur courant, pas vers un autre workspace).
- Détail du déploiement par bundle : [04-bundles.md](04-bundles.md) ; structure du projet : [../01-code-python-sql/01-bundles.md](../01-code-python-sql/01-bundles.md).

## Limites, sécurité et effets de bord
| Point | Valeur / règle |
|---|---|
| Taille du repo | Pas de limite imposée par Databricks ; **monorepos déconseillés** |
| Branche de travail | **1 GB** max |
| Opération Git | **2 GB** de mémoire, **4 GB** d'écritures disque (par opération : un clone de 5 GB échoue, un clone de 3 GB puis +2 GB passe) |
| Affichage d'un fichier | Fichiers > **10 MB** non visibles dans l'UI |
| Nombre d'assets | Rester sous **20 000** assets et fichiers |
| Protocole | **HTTPS** uniquement (pas de SSH) |
| Signature de commits | **GPG non supporté** |
| Submodules | Non supportés en Git folder standard (seulement avec Git CLI) |
| Stockage | Contenu cloné temporairement sur disque dans le **control plane** ; fichiers non-notebook conservés jusqu'à **30 jours** |
| Tokens Git | Stockés dans le control plane ; création et suppression journalisées, pas l'usage |
| `.gitignore` | Ne s'applique qu'aux fichiers **non suivis** |
| Dashboards de notebooks | Perdus en format source : utiliser `.ipynb` (et commiter les sorties pour garder les visualisations) |

Effets de bord à connaître :
- **MLflow** : impossible de créer une expérience *workspace* dans un Git folder ; changer de branche peut faire perdre une expérience de notebook (perte définitive après 30 jours). Dans un job à source Git, appeler `mlflow.set_experiment()` avec un chemin **hors** Git folder.
- Un `pull` qui modifie un notebook en **efface l'état** ; commit, push et création de branche le conservent.

## Scénario CI/CD complet (Git folders seuls)
1. Alice clone `sales_etl` dans `/Workspace/Users/alice@corp.com/`, crée `feature/dedup`, développe, **Commit & Push**.
2. Elle ouvre une **PR sur GitHub** ; la CI lance les tests unitaires.
3. Après revue, merge dans `main`.
4. Le workflow GitHub Actions, authentifié en **SP par fédération OIDC**, lance `databricks repos update /Workspace/Production/sales_etl --branch main`.
5. Les jobs de prod pointent vers les notebooks de `/Workspace/Production/sales_etl` ; les utilisateurs n'ont que **Can Run**.
6. Release : tag `v1.5.0` sur GitHub puis `repos update --tag v1.5.0`. Rollback : `repos update --tag v1.4.0`.

Limite du scénario : les **définitions de jobs** (schedules, clusters, permissions) ne sont pas versionnées → c'est ce que corrige un bundle.

## Tableaux de comparaison / de décision
| Besoin | Bundle | Git folder de prod | Job à source Git |
|---|---|---|---|
| Déployer jobs, pipelines, permissions, schedules | Oui | Non (code seulement) | Non (code seulement) |
| Plusieurs workspaces dev / staging / prod | Oui (targets) | Un Git folder par workspace | Une config par job |
| Version exacte du code par run | Oui (fichiers déployés) | Dernier `repos update` | Oui (commit snapshoté par run) |
| Revue des changements d'infra dans la PR | Oui (YAML) | Non | Non |
| Pas de mélange ancien/nouveau code pendant une mise à jour | Oui | **Non** (risque pendant l'opération Git) | Oui |
| Mise en place minimale pour « pousser des notebooks » | Moyen | **Simple** | Simple |

| Situation | Bonne réponse |
|---|---|
| Où créer la PR ? | Chez le **provider Git** |
| Qui met à jour le dossier de prod ? | La **CI** ou un **job SDK**, en SP |
| Droits des utilisateurs sur le dossier de prod ? | **Can Run** |
| Figer une release | `repos update --tag vX.Y.Z` |
| Deux devs sur le même Git folder | Non : un Git folder par dev, une branche par dev |
| Déployer jobs + pipelines + code entre workspaces | **Bundle** |

## Pièges d'examen
- **Créer la PR dans Databricks** : elle se fait chez le provider.
- **Laisser les utilisateurs éditer** le Git folder de prod (Can Manage / Can Edit) : Can Run seulement, mise à jour par automatisation.
- **Mettre à jour la prod à la main** (pull par un utilisateur) : c'est le rôle de la CI ou d'un job SDK.
- **Partager un Git folder** entre plusieurs développeurs : changer de branche les affecte tous.
- Choisir le Git folder de prod pour **déployer des jobs et pipelines** : il ne déploie que du **code** → bundles.
- Croire qu'un `git pull` garde les **sorties** des notebooks : il efface l'état du notebook.
- Utiliser **SSH** : seul **HTTPS** est supporté.
- Mélanger `git_source` et bundle : avec un bundle, la source des tâches est le workspace.
- Croire que `.gitignore` retire des fichiers déjà commités : il ne s'applique qu'aux fichiers non suivis.

## Questions flash
1. Quels sont les trois flux CI/CD décrits par Databricks pour les Git folders ?
<details><summary>Réponse</summary>

**Admin** (Git folders de prod + SP), **User** (clone perso, branche de feature, Commit & Push), **Merge** (PR chez le provider, puis automatisation qui met à jour la prod).
</details>

2. Où se trouve le Git folder de prod et qui le crée ?
<details><summary>Réponse</summary>

**Hors des dossiers utilisateurs**, dans un dossier de premier niveau (ex. `/Workspace/Production/...`), créé par un **admin** avec un SP qui a un Git credential.
</details>

3. Quel droit donner aux utilisateurs sur le dossier de prod ?
<details><summary>Réponse</summary>

**Can Run** (Can View optionnel pour tous) ; l'édition est réservée aux admins et SP.
</details>

4. Commande CLI pour aligner le dossier de prod sur `main` ?
<details><summary>Réponse</summary>

`databricks repos update /Workspace/Production/<repo> --branch main` (ou `--tag <tag>` pour une release figée).
</details>

5. Sans CI externe, comment automatiser la mise à jour ?
<details><summary>Réponse</summary>

Un **job planifié** dont le notebook appelle le SDK : `w.repos.update(repo_id, branch="main")`.
</details>

6. Que garantit un job à source Git sur les versions de code ?
<details><summary>Réponse</summary>

Un **snapshot** au début du run : toutes les tâches utilisent **le même commit**, visible dans les détails du run.
</details>

7. Que perd-on lors d'un `pull` dans un Git folder ?
<details><summary>Réponse</summary>

L'**état des notebooks** modifiés : sorties, commentaires, historique de version, widgets.
</details>

8. Quelle taille maximale pour une branche de travail ?
<details><summary>Réponse</summary>

**1 GB** ; et chaque opération Git est limitée à 2 GB de mémoire et 4 GB d'écritures disque.
</details>

9. Pourquoi Databricks recommande-t-il les bundles plutôt que le Git folder de prod ?
<details><summary>Réponse</summary>

Le bundle déploie **code et ressources** (jobs, pipelines, permissions, schedules) de façon reproductible sur plusieurs targets ; le Git folder ne pousse que du **code**.
</details>

10. Un job lancé pendant un `repos update` voit un mélange d'anciennes et de nouvelles versions de notebooks. Solution ?
<details><summary>Réponse</summary>

Utiliser le **provider Git comme source** des tâches (job à source Git, snapshot par run) ou déployer par **bundle**.
</details>

## Sources
- https://docs.databricks.com/aws/en/repos/ci-cd — flux admin / user / merge, Git folder de prod, Can Run / Can View, SP + Git credential, `w.repos.update`, recommandation bundles
- https://docs.databricks.com/aws/en/repos/git-operations-with-repos — clone, branches, Commit & Push, pull, merge, rebase, reset, sparse checkout, Git CLI (Public Preview), un utilisateur par Git folder
- https://docs.databricks.com/aws/en/repos/limits — limites (1 GB, 2 GB / 4 GB, 10 MB, 20 000 assets), HTTPS seulement, GPG, submodules, pull qui efface l'état, mélange de versions pendant une opération Git
- https://docs.databricks.com/aws/en/repos/ — définition des Git folders
- https://docs.databricks.com/aws/en/repos/automate-with-sp — Git credential d'un service principal (UI et `databricks git-credentials create`)
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/git-credentials-commands — `git-credentials create` et ses flags
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/repos-commands — `repos create/update/get/list/delete`, providers, `--branch`, `--tag`
- https://docs.databricks.com/aws/en/dev-tools/ci-cd/github — `repos update` depuis GitHub Actions, fédération OIDC
- https://docs.databricks.com/aws/en/jobs/git — jobs à source Git : snapshot, même commit, sparse checkout et cache, Git folders pour le dev / remote pour la prod, pas de `git_source` avec les bundles
