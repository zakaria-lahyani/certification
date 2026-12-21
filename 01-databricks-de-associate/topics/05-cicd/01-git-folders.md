# Databricks Git folders — Databricks DE Associate
> Fiche détaillée du sujet « Git folders » de la mind map de [05 — CI/CD](../05-cicd.md). Section du guide officiel : **Section 5 — Implementing CI/CD**, objectif 1 (workflow de code dans l'UI : branches, commit & push, pull requests avec les Databricks Git folders).

## L'essentiel en 5 lignes
1. Un **Git folder** (ex-*Repos*) est un **clone d'un dépôt Git distant** dans le workspace : **Workspace > Create > Git folder**.
2. Pour un repo privé ou pour pousser, il faut un **Git credential** (PAT du provider, ou OAuth / Databricks GitHub App) : **Settings > Linked accounts > Add Git credential**.
3. Le flux dans l'UI : **Create Branch** depuis `main` → modifier → **Commit & Push** (message obligatoire) → **pull request créée et fusionnée chez le provider** (GitHub, Azure DevOps…).
4. **Merge** est poussé tout de suite ; **Rebase** et **Reset** font un **force push** (Reset = `git reset --hard` + `git push --force`).
5. **Un Git folder = un utilisateur.** Le Git folder de **production** est créé par un admin et mis à jour **seulement par l'automatisation**, mais Databricks recommande les **bundles** pour la CI/CD.

## Ce qu'est un Git folder (et ce qu'il n'est pas)
- Nom actuel : **Databricks Git folders**. Ancien nom : **Repos** (on le retrouve encore dans l'API `Repos`, la commande CLI `databricks repos` et le SDK `w.repos`).
- Un Git folder est un dossier du workspace lié à un dépôt distant et à **une branche courante**. Il contient notebooks, fichiers Python/SQL, YAML, etc. (workspace files).
- Il **reflète uniquement la branche courante** : il ne contient pas « toutes les branches à la fois ».
- Ce n'est **pas** l'historique de révisions d'un notebook (*Revision history*). Cet historique est local au notebook. Il ne fait ni branche, ni revue, ni versioning de l'orchestration.
- Ce n'est **pas** un outil de déploiement de jobs : un Git folder synchronise du **code**. Les jobs et pipelines se déploient avec les **bundles** (voir [02 — Bundles](02-bundles.md)).

## Providers et credentials

### Providers supportés
| Type | Providers |
|---|---|
| Cloud | **GitHub**, **GitLab**, **Azure DevOps**, **Bitbucket**, **AWS CodeCommit** |
| Auto-hébergés | GitHub Enterprise, Bitbucket Server, Azure DevOps Server, GitLab Self-managed (s'ils sont joignables depuis Internet ; sinon connectivité Git privée) |

- Protocole : **HTTPS uniquement**. SSH n'est pas supporté.
- Un **repo public** se clone sans identifiant. Un **repo privé** et **toute écriture** (commit & push) exigent un Git credential.
- Serveur Git privé : configuration de connectivité privée (Git proxy, ou pour le serverless une **NCC** avec des règles de private endpoint). Serveur exposé derrière une IP allowlist : ajouter l'IP NAT Databricks de la région.

### Types de credentials
| Credential | Détail |
|---|---|
| **PAT du provider** | Token personnel créé chez GitHub / GitLab / Azure DevOps… Saisi avec l'email Git (**Git provider email**) et le **Token**. |
| **OAuth** | Liaison de compte proposée par certains providers. |
| **Databricks GitHub App** | Liaison OAuth GitHub : configure automatiquement l'email et l'identité Git. Un seul credential lié de ce type. |
| Azure DevOps | **PAT Azure DevOps** requis côté credential Git ; les tokens Microsoft Entra ID ne sont pas acceptés à cet endroit. |

### Ajouter un credential (utilisateur)
1. Clic sur ton nom en haut à droite → **Settings**.
2. **Linked accounts** → **Add Git credential**.
3. Choisir le provider, puis OAuth **ou** email + PAT.
4. **Save**.

Règles :
- **10 credentials maximum par utilisateur**.
- **Un credential par défaut par provider** : le premier créé pour ce provider. Il sert aux **jobs**, à l'**API Repos** et aux opérations sur les Git folders quand aucun credential précis n'est choisi. Changer : menu ⋮ du credential → **Set as default**.
- Chaque Git folder peut pointer sur un credential précis (onglet de réglages Git du dossier).
- Un **job** qui a besoin d'un credential **non par défaut** pour un provider doit tourner avec un **service principal**.

### Credentials d'un service principal et d'un groupe
- **Service principal** (recommandé pour CI/CD, jobs planifiés, Git folder de prod) : **Settings > Identity and access > Service principals > Manage** → choisir le SP → onglet **Git integration** → **Add Git credential**. Équivalent CLI (authentifié en tant que SP) :

```bash
databricks git-credentials create gitHub \
  --personal-access-token "$GIT_PAT" \
  --git-email bot@example.com
```

- **Groupe** : **Settings > Identity and access > Groups** → groupe → onglet **Git integration** (permission **Manage** sur le groupe, 10 credentials max par groupe et par workspace). Databricks conseille un **token en lecture seule** pour un credential partagé, et de commiter avec sa propre identité.

### Réglages admin
- **Git URL allow list** (**Settings > Development**) : désactivée, restreindre clone/commit/push, ou restreindre seulement commit et push, à une liste de préfixes d'URL (séparés par des virgules, sans wildcard ; prise en compte jusqu'à 15 min).
- Les Git folders sont **activés par défaut** ; un admin peut les désactiver.

## Créer un Git folder (clone)
- **Workspace > Create > Git folder**. Champs : **Git repository URL**, **Git provider**, **Git folder name**, **Sparse checkout mode**. Bouton **Create Git folder**.
- Droit requis : **CAN MANAGE** sur le dossier parent, et un credential configuré si le repo est privé.
- Emplacement conseillé pour le dev : **`/Workspace/Users/<email>/`**, un Git folder **par développeur**.
- Partage d'une config de clone : **Share** → **Copy link to create Git folder** ; le collègue ouvre le lien et clique **Create Git folder** pour avoir **son propre** clone.
- Variante : `git clone <url>` dans le **web terminal**, sous `/Workspace`, donne un Git folder avec **accès Git CLI** (ces dossiers ne sont pas renvoyés par l'API List Repos, et l'allow list d'URL ne s'applique pas aux commandes CLI directes).
- Supprimer : clic droit → **Move to Trash**.

## La boîte de dialogue Git
On l'ouvre avec le **bouton de branche** en haut d'un notebook, ou le bouton **Git** à côté du nom du dossier. Elle montre la branche courante, les fichiers modifiés et leur diff.

### Créer une branche
- **Create Branch** → nom (ex. `feature/limit-200`) → **branche de base** (`main` à jour) → **Create**.
- Bonne pratique : **une branche par feature**, jamais de travail direct sur `main`.

### Changer de branche
- Liste déroulante des branches.
- Les **changements non commités suivent** vers la nouvelle branche s'ils n'entrent pas en conflit. Sinon, les annuler avant ou après.
- **Effet de bord majeur** : les assets **absents de la branche cible sont supprimés** du workspace. En revenant, ils sont **recréés avec de nouveaux IDs et URLs**, et c'est **irréversible**. Un job, un lien ou un favori qui pointait sur l'ancien ID casse.

### Commit & Push
- Les fichiers modifiés sont listés ; on sélectionne ceux à inclure.
- **Message de commit obligatoire**.
- Un **seul bouton** fait le commit **et** le push : **Commit & Push**.
- Sans droit d'écriture sur la branche par défaut : créer une branche et passer par une PR.

### Pull
- **Pull** récupère les changements distants de la branche courante.
- Les opérations Git qui modifient la source d'un notebook (pull…) **effacent l'état du notebook** : variables en mémoire, sorties de cellules, commentaires, historique de versions, widgets.

### Merge, Rebase, Reset (menu ⋮)
| Opération | Commande Git équivalente | Effet sur le distant | Quand |
|---|---|---|---|
| **Merge** | `git merge` | Si pas de conflit, **poussé** (`git push`) | Intégrer `main` dans sa branche ; recommandé aux débutants |
| **Rebase** | `git rebase` puis `git commit` + **`git push --force`** | **Réécrit l'historique** | Historique linéaire, **jamais** sur une branche partagée |
| **Reset** | **`git reset --hard`** + **`git push --force`** | Perd les changements **commités et non commités**, en local **et** sur le distant | Revenir à l'état d'une branche ; destructif |

- Reset : menu ⋮ → **Reset** → choisir la branche → **Run Git Reset**.
- Les **branches se suppriment chez le provider**, pas dans le Git folder. Une branche locale peut rester **jusqu'à 30 jours** après la suppression de la branche distante.

### Résoudre un conflit
Pendant un merge ou un rebase en conflit, la boîte de dialogue liste les fichiers en conflit :
1. Éditer le fichier à la main (marqueurs de conflit), **ou** choisir **Keep all current changes** / **Take all incoming changes**.
2. **Mark As Resolved** pour chaque fichier.
3. **Continue Merge** / **Continue Rebase** une fois tout résolu.
4. Ou **Abort** pour annuler toute l'opération.

## Pull requests
- La doc actuelle : les PR **ne sont pas une fonction de l'UI Git folders**. On les **crée et on les fusionne dans l'interface du provider** (GitHub, GitLab, Azure DevOps…).
- L'objectif d'examen dit « creating pull requests using Databricks Git integration » : la bonne réponse est **branche + commit & push dans Databricks**, puis **PR, revue et merge chez le provider**.
- Après le merge : revenir sur `main` dans son Git folder et **Pull**. La CI (déclenchée par le merge) valide et déploie le bundle.

```text
main ──┬────────────────────────────── merge PR ──► CI : validate → deploy -t prod
       └─ feature/x  (Create Branch)
            └─ Commit & Push ─► PR chez le provider ─► revue
```

## Collaboration : un Git folder par personne
- **Un seul utilisateur** doit faire les opérations Git sur un Git folder donné. Si deux personnes partagent le même, l'une peut changer la branche **pour tout le monde**.
- Chaque membre a **son** Git folder (dans son dossier utilisateur) et **sa** branche de dev.
- Pour collaborer : partager le **lien de création** du Git folder, pas le dossier lui-même.

## Git folder de production (automatisation)
Pattern documenté quand on veut juste « pousser du code » dans un workspace :

1. Un **admin** crée un Git folder de prod **hors des dossiers utilisateurs** (ex. `/Workspace/Production/<projet>`), sur la **branche de déploiement**.
2. Il utilise un **service principal** avec son propre Git credential.
3. Permissions via **Share** : **Can Run** pour les utilisateurs du projet et pour le SP qui exécute, **Can View** éventuellement pour tous. Seuls admins et SP peuvent modifier.
4. Le dossier est **mis à jour uniquement par l'automatisation** après le merge d'une PR dans la branche de déploiement.

Mise à jour par la CI (GitHub Actions, exemple documenté `sync_git_folder.yml`) :

```bash
databricks repos update /Workspace/Production/sales-etl --branch main
```

Sans CI externe, un **job planifié** peut le faire avec le SDK Python :

```python
from databricks.sdk import WorkspaceClient

w = WorkspaceClient()
w.repos.update(
    w.workspace.get_status(path="/Workspace/Production/sales-etl").object_id,
    branch="main",
)
```

- **Recommandation Databricks** : pour la CI/CD, utiliser les **Declarative Automation Bundles** (ex-*Databricks Asset Bundles*). Le Git folder de prod n'est une alternative que si on a seulement besoin de déployer du **code**.
- Autre option côté jobs : configurer la tâche pour lire le code **depuis le provider Git** (source *Git provider*, `git_source` dans l'API Jobs) plutôt que depuis un Git folder, ce qui évite d'exécuter un mélange de commits pendant une opération Git.

## Git folders et bundles
- Un Git folder avec un **`databricks.yml` à la racine** est reconnu comme **bundle** dans le workspace.
- On peut alors **choisir un target, déployer et lancer** depuis l'UI (panneau **Deployments**, bouton **Deploy**), sans CLI local. Prérequis : workspace files et **serverless** activés.
- Le déploiement depuis l'UI s'exécute **avec l'identité de l'utilisateur courant** et **seulement dans le workspace courant**. Vers un autre workspace : commit dans le Git folder, puis **CI/CD avec le CLI**.
- Le bundle hérite des **permissions du Git folder** parent : partager le Git folder = partager le bundle.

## Limites à connaître
| Limite | Valeur |
|---|---|
| Taille de la **branche de travail** | **1 Go** |
| Affichage d'un fichier dans l'UI | Pas au-delà de **10 Mo** |
| Mémoire / écritures disque par opération Git | **2 Go** / **4 Go** |
| Nombre d'assets et fichiers | **Recommandation : moins de 20 000** |
| Taille du dépôt | Pas de limite imposée, mais clone qui peut échouer ou expirer si trop gros |
| Credentials | 10 par utilisateur ; 10 par groupe et par workspace |
| Branche locale après suppression distante | Jusqu'à 30 jours |

Autres comportements :
- **Submodules** non supportés dans un Git folder standard (OK avec l'accès Git CLI).
- **Signature GPG** des commits non supportée.
- `.gitignore` n'agit que sur les fichiers **non suivis** ; il ne réduit pas un repo déjà trop gros (il faut réécrire l'historique : `git filter-repo`, BFG, puis force push).
- Databricks **déconseille les monorepos** dans un Git folder.
- Notebooks au **format source** : pas d'info de dashboard. Utiliser **`.ipynb`** (et commiter les sorties) pour garder visualisations et dashboards.
- **Expériences MLflow** : expériences *workspace* impossibles dans un Git folder ; expériences de *notebook* possibles (DBR 15+).
- Fichiers temporaires : écrire dans `$TEMPDIR`, pas dans le Git folder (limite de taille de branche).
- Les tokens Git sont chiffrés ; la création / suppression de token est auditée, pas son usage.

## Sparse checkout
- Pour cloner **seulement une partie** du repo (gros repo, monorepo).
- S'active **à la création** (case **Sparse checkout mode**) avec des **cone patterns**, un par ligne.
- Sans pattern : seuls les **fichiers de la racine** sont pris.
- Pattern `parent/child/grandchild` : tout le contenu de `grandchild` (récursif) + les fichiers directement dans `parent/`, `parent/child/` et la racine.
- **Exclusions `!` non supportées**.
- **Ne se désactive pas** une fois activé. Les patterns se modifient dans **Settings > Advanced > Cone patterns** (retirer un dossier le supprime localement s'il n'a pas de changements non commités ; en ajouter un le récupère sans pull).
- On peut éditer et pousser les fichiers existants ; un **nouveau dossier hors du cone** provoque une erreur au commit.
- Ne fonctionne pas pour les repos **Azure DevOps de plus de 4 Go**.

## Tableaux de comparaison / de décision

| Besoin | Outil |
|---|---|
| Versionner le code, branches, revue | **Git folder** + PR chez le provider |
| Déployer jobs, pipelines, dashboards en dev/test/prod | **Bundle** + CLI en CI |
| Juste garder un dossier de code à jour en prod | Git folder de prod mis à jour par la CI (`repos update`) |
| Un job qui lit toujours le dernier commit d'une branche | Tâche avec source **Git provider** |
| Revenir en arrière sur une modif locale d'un notebook | *Revision history* du notebook (pas Git) |

| Opération | Pousse sur le distant ? | Réécrit l'historique ? | Risque |
|---|---|---|---|
| Commit & Push | Oui | Non | Faible |
| Pull | Non (récupère) | Non | Efface l'état du notebook |
| Merge | Oui | Non | Faible |
| Rebase | Oui (**force**) | **Oui** | Élevé sur branche partagée |
| Reset | Oui (**force**) | **Oui** | Perte définitive de changements |

## Pièges d'examen
- « Créer la PR dans Databricks » : non, la PR se crée et se fusionne **chez le provider**.
- Croire que **Commit** et **Push** sont deux boutons : c'est un seul, **Commit & Push**, avec message obligatoire.
- Croire que **Reset** est sans risque : `git reset --hard` + `git push --force`, perte des changements locaux **et** distants.
- Faire un **Rebase** sur une branche partagée : force push, l'historique des collègues diverge.
- Changer de branche et s'étonner qu'un job casse : les notebooks absents de la branche ont été supprimés puis recréés avec un **nouvel ID**.
- Partager un même Git folder entre plusieurs développeurs : non supporté, chacun le sien.
- Utiliser le PAT personnel d'un développeur pour l'automatisation : utiliser un **service principal** avec son propre credential.
- Laisser les utilisateurs modifier le Git folder de prod : ils ont au plus **Can Run**, seule la CI le met à jour.
- Utiliser l'historique de révisions d'un notebook comme stratégie de versioning : pas de branches, pas de revue, pas d'orchestration.
- Penser que SSH est possible : **HTTPS uniquement**.
- Croire qu'on peut désactiver le sparse checkout ou exclure avec `!` : non.
- Croire que `.gitignore` allège un repo déjà commité : non.

## Questions flash
1. Quel est l'ancien nom des Git folders ?
<details><summary>Réponse</summary>

**Repos** (on le retrouve dans l'API Repos, `databricks repos` et `w.repos`).
</details>

2. Où ajoute-t-on un PAT GitHub pour son utilisateur ?
<details><summary>Réponse</summary>

**Settings > Linked accounts > Add Git credential** → GitHub → email + token (ou liaison via la Databricks GitHub App).
</details>

3. Combien de Git credentials par utilisateur, et lequel est utilisé par les jobs ?
<details><summary>Réponse</summary>

10 au maximum ; les jobs et l'API utilisent le credential **par défaut** du provider (le premier créé, modifiable avec **Set as default**).
</details>

4. Que fait Reset dans un Git folder ?
<details><summary>Réponse</summary>

`git reset --hard` + `git push --force` : les changements commités et non commités sont perdus, en local et sur le distant.
</details>

5. Un merge sans conflit est-il poussé automatiquement ?
<details><summary>Réponse</summary>

Oui, le merge est suivi d'un `git push`.
</details>

6. Quelles sont les étapes de résolution d'un conflit ?
<details><summary>Réponse</summary>

Éditer ou choisir **Keep all current changes** / **Take all incoming changes** → **Mark As Resolved** → **Continue Merge/Rebase** (ou **Abort**).
</details>

7. Que devient un notebook absent de la branche vers laquelle on bascule ?
<details><summary>Réponse</summary>

Il est supprimé du workspace ; au retour sur l'ancienne branche, il est recréé avec un **nouvel ID et une nouvelle URL**.
</details>

8. Qui met à jour le Git folder de production, et avec quoi ?
<details><summary>Réponse</summary>

L'automatisation uniquement (CI après merge ou job planifié), avec un service principal : `databricks repos update …` ou `w.repos.update(...)`.
</details>

9. Quelle est la taille max d'une branche de travail ?
<details><summary>Réponse</summary>

**1 Go** (et recommandation de moins de 20 000 assets et fichiers).
</details>

10. Peut-on déployer un bundle vers un **autre** workspace depuis l'UI d'un Git folder ?
<details><summary>Réponse</summary>

Non. Depuis l'UI, seulement vers le workspace courant ; pour un autre workspace, il faut une CI avec le CLI.
</details>

## Sources
- https://docs.databricks.com/aws/en/repos/git-operations-with-repos — clone, Create Branch, Commit & Push, Pull, Merge/Rebase/Reset, conflits, sparse checkout, PR chez le provider, un utilisateur par Git folder
- https://docs.databricks.com/aws/en/repos/repos-setup — providers, types de credentials, 10 credentials, credential par défaut, credentials de groupe, Git URL allow list
- https://docs.databricks.com/aws/en/repos/automate-with-sp — credential Git d'un service principal (UI et `databricks git-credentials create`)
- https://docs.databricks.com/aws/en/repos/ci-cd — Git folder de production, permissions, `w.repos.update`, recommandation bundles
- https://docs.databricks.com/aws/en/repos/limits — limites (1 Go, 10 Mo, 2 Go / 4 Go, 20 000 assets), HTTPS seulement, submodules, GPG, monorepos
- https://docs.databricks.com/aws/en/repos/manage-assets — format `.ipynb`, expériences MLflow
- https://docs.databricks.com/aws/en/dev-tools/bundles/workspace — bundles dans un Git folder, prérequis, pas de déploiement vers un autre workspace
- https://docs.databricks.com/aws/en/dev-tools/bundles/workspace-deploy — panneau Deployments, identité de l'utilisateur courant
- https://docs.databricks.com/aws/en/dev-tools/ci-cd/github — workflow `sync_git_folder.yml` avec `databricks repos update`
