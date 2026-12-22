# Git dans Azure Databricks : bonnes pratiques, branches, pull requests et conflits avec Azure DevOps — DP-750
> Fiche détaillée du sujet « Git » de [05 — Pipelines, Lakeflow Jobs et cycle de vie](../05-pipelines-jobs-cicd.md). Objectif(s) officiel(s) : **Apply version control best practices using Git**, **Manage branching, pull requests, and conflict resolution**.

## L'essentiel en 5 lignes
- Un Git folder par développeur, une branche par sujet ; la **pull request** se crée et se fusionne **chez le provider** (Azure DevOps Repos, GitHub…), jamais dans Databricks.
- Azure DevOps dans le même tenant : Databricks utilise **ton jeton Microsoft Entra ID** par défaut, sans PAT ; autre tenant : **PAT Azure DevOps** obligatoire.
- Conflit : *Keep all current*, *Take all incoming* ou édition des marqueurs, puis **Mark As Resolved** et **Continue Merge / Rebase** ; **Abort** pour annuler.
- Limites : branche de travail **1 Go**, moins de **20 000** assets conseillés, HTTPS seulement, pas de GPG, pas de submodules (sauf Git CLI).
- Production : bundles recommandés ; sinon Git folder de prod mis à jour par la CI (`PATCH /api/2.0/repos/{id}`), ou job à **source Git**.

## Ce qui est déjà vu ailleurs
Les opérations de base (créer un Git folder, Commit & Push, Pull, Merge, Rebase, Reset, credentials, sparse checkout) sont dans [DE Associate — Git folders](../../../01-databricks-de-associate/topics/05-cicd/01-git-folders.md). Les trois flux User / Merge / Admin, le Git folder de prod et les jobs à source Git sont dans [DE Pro — Git folders](../../../02-databricks-de-professional/topics/08-debugging-deploying/05-git-folders.md). Cette fiche ajoute l'angle **Azure DevOps et Entra ID** et la méthode Microsoft pour les branches et les conflits.

## Brancher Azure DevOps Repos sur Azure Databricks
### Authentification

| Situation | Credential utilisé | À faire |
|---|---|---|
| Azure DevOps et le workspace dans le **même tenant Entra ID** | **Jeton Microsoft Entra ID** de l'utilisateur, automatiquement | Rien : ne pas saisir de token |
| Azure DevOps dans un **autre tenant** | **PAT Azure DevOps** | Settings → Linked accounts → Add Git credential → Azure DevOps Services + PAT |
| Erreur `Unable to parse credentials from Azure Active Directory account` | Signe d'un tenant différent | Passer au PAT |
| Clone refusé alors que l'auth Entra est configurée | Une **conditional access policy** (Azure DevOps + Entra) bloque | Exclure les IP ou utilisateurs Azure Databricks de la CAP |
| Mot de passe Azure changé | La validation de la connexion peut prendre jusqu'à **24 h** | Se ré-authentifier dans Databricks |
| Job ou CI qui tire le code au nom d'un **service principal** | Credential Git du SP (Entra ID pour Azure DevOps) | Voir « Authorize a Microsoft Entra service principal to access Git folders » |

- Chaque utilisateur peut stocker jusqu'à **10** credentials Git, avec **un credential par défaut par provider** ; c'est lui qu'utilisent les jobs et l'API Repos.
- Un job qui a besoin d'un credential **non par défaut** doit tourner avec un **service principal**.
- **Allowlist d'URL Git** : avec l'auth Entra ID vers Azure DevOps, la liste par défaut limite les URL à `dev.azure.com` et `visualstudio.com` ; un CNAME personnalisé doit y être ajouté. Les changements prennent jusqu'à 15 min.
- Les credentials Git peuvent être chiffrés par une **clé gérée par le client** dans **Azure Key Vault** (CMK) ; le contenu des Git folders, lui, est chiffré par une clé par défaut.

### Créer le Git folder
1. **Workspace** → dossier cible → **Create** → **Git folder**.
2. URL `https://dev.azure.com/<org>/<projet>/_git/<repo>` ; provider **Azure DevOps Services** ; nom du dossier.
3. **Create Git folder**. Le dépôt est cloné dans le workspace (contenu stocké dans le plan de contrôle).

## Bonnes pratiques de version control
- **Un Git folder par personne**, connecté au dépôt partagé. Deux personnes dans le même Git folder : un changement de branche de l'une change la branche de l'autre.
- **Pull souvent**, surtout avant de commencer : les petits merges fréquents donnent des conflits petits.
- **Pull et notebook** : un pull qui modifie le source d'un notebook **réinitialise son état** (sorties, commentaires, historique de versions, widgets). Commit, push et création de branche ne le touchent pas.
- **`.gitignore`** pour les sorties temporaires, les fichiers d'environnement, tout ce qui ressemble à un secret. Il ne s'applique qu'aux fichiers **non suivis** : un fichier déjà commité doit être retiré explicitement, et il reste dans l'historique.
- **Format des notebooks** : en format source (`.py`, `.sql`, `.scala`, `.r`), les sorties ne sont **pas** commitées ; en `.ipynb`, on peut versionner les sorties (attention aux données sensibles).
- **Code réutilisable dans des fichiers `.py`** importés, pas dans des notebooks : testable par pytest, lisible en revue.
- **Supprimer les branches fusionnées** chez le provider. Une branche locale peut rester jusqu'à **30 jours** dans le Git folder après la suppression de la branche distante.
- **Détection de secrets** : Git folders scanne le code avant commit (par exemple les clés commençant par `AKIA`) et avertit. Ce n'est pas une raison pour mettre un secret dans le code : **secret scope** adossé à Key Vault.

### Limites à connaître

| Limite | Valeur |
|---|---|
| Taille d'une branche de travail | **1 Go** |
| Assets et fichiers dans le workspace | moins de **20 000** recommandés |
| Fichier affichable dans l'UI | **10 Mo** |
| Mémoire et écriture disque par opération Git | **2 Go** et **4 Go** |
| Credentials Git par utilisateur | **10** |
| Protocole | **HTTPS** seulement (pas SSH) |
| Signature GPG des commits | Non supportée |
| Submodules | Seulement avec l'accès **Git CLI** |
| Suppression d'une branche | Chez le provider |

Grand dépôt ou monorepo : **sparse checkout**, ou découper le dépôt.

## Branches et pull requests
### Conventions de nommage
- `feature/<sujet>` pour une fonctionnalité, `bugfix/<ticket-description>` pour un correctif, `users/<nom>/<sujet>` pour un travail personnel.
- `main` est **protégée** chez le provider (Azure DevOps : *branch policies*) : pas de push direct, PR obligatoire avec relecteurs et build de validation.

### Flux de travail type
1. Cloner le dépôt dans **son** Git folder.
2. **Create Branch** depuis `main`.
3. Modifier notebooks et fichiers, les tester sur un schéma de dev.
4. **Commit & Push** avec un message qui dit quoi et pourquoi (le dialogue Git montre un diff visuel).
5. Créer la **pull request** dans Azure DevOps (ou GitHub…).
6. Revue, corrections poussées sur la même branche, build de validation (tests, `databricks bundle validate`).
7. **Merge** de la PR dans `main` chez le provider, puis **Pull** dans son Git folder.

- Changer de branche **emporte les modifications non commitées** si elles ne sont pas en conflit ; les jeter avant si on ne veut pas les emporter.
- Changer de branche peut **faire disparaître** des notebooks absents de la branche cible : vérifier avant de basculer un notebook partagé ou mis en favori.
- Pas le droit de pousser sur `main` : créer une branche de feature, puis une PR.

### Stratégies de branches

| Stratégie | Principe | Quand |
|---|---|---|
| **Feature branches** + `main` protégée | Une branche courte par sujet, PR vers `main` | Défaut recommandé, équipe data typique |
| Trunk-based | Branches très courtes, merges quotidiens, flags | Équipe mature, CI solide |
| Branche de release (`release`) | `main` intégrée, `release` déployée en prod | Exemple de la doc Azure DevOps : build déclenché par un merge sur `release` |

L'examen ne demande pas de nommer un modèle (GitFlow…) : il attend « branche par développeur ou par fonctionnalité, PR chez le provider, pas de travail direct sur `main` ».

## Résoudre un conflit dans un Git folder
Un conflit survient quand deux personnes modifient **les mêmes lignes** ; il peut apparaître pendant un **pull**, un **merge** ou un **rebase**.

1. Le dialogue Git liste les fichiers en conflit.
2. Pour chaque fichier, choisir :
   - **Keep all current changes** (garder ta version) ;
   - **Take all incoming changes** (prendre la version entrante) ;
   - ou éditer le fichier et supprimer les marqueurs :
```text
<<<<<<< HEAD
ta version
=======
version entrante
>>>>>>> feature/orders
```
3. **Mark As Resolved** pour chaque fichier.
4. **Continue Merge** (ou **Continue Rebase**).
5. En cas de mauvaise manipulation : **Abort** revient à l'état d'avant l'opération.

- Rappel : **Merge** pousse aussitôt ; **Rebase** et **Reset** font un **force push** (détail dans la fiche DE Associate).
- Prévenir plutôt que guérir : petits commits, pull fréquents, un notebook par responsabilité (moins de lignes partagées).

## Git et mise en production

| Approche | Ce qui est versionné | Quand |
|---|---|---|
| **Declarative Automation Bundles** (recommandé) | Code **et** définition des jobs, pipelines, droits | Tout projet multi-environnement |
| Git folder de prod mis à jour par la CI | Code seulement | Pas d'outil de CI/CD externe complet, orchestrateur externe |
| Job à **source Git** (`git_source`) | Code seulement ; snapshot d'un commit au début du run | Peu de tâches, pas de multi-workspace |

- Mise à jour d'un Git folder de prod depuis Azure Pipelines : `databricks repos update <id ou chemin> --branch main`, ou l'API `PATCH /api/2.0/repos/{id}` avec **exactement un** de `branch` ou `tag` (un tag met le dossier en *detached HEAD*).
- Les utilisateurs n'ont que **CAN RUN** sur le Git folder de prod ; seul le SP de la CI le met à jour.

### Job à source Git sur Azure DevOps
```yaml
resources:
  jobs:
    sales_from_git:
      name: sales_from_git
      git_source:
        git_url: https://dev.azure.com/contoso/data/_git/sales-pipeline
        git_provider: azureDevOpsServices
        git_branch: main
      tasks:
        - task_key: ingest
          notebook_task:
            notebook_path: notebooks/ingest      # chemin relatif à la racine du dépôt
            source: GIT
```
- Au début du run, Databricks prend un **snapshot du commit** et toutes les tâches l'utilisent.
- Le credential Git utilisé est celui de l'identité **run as** (credential par défaut pour Azure DevOps) ; un job qui tourne avec un SP a besoin d'un credential Git pour ce SP.
- Seule la **source du code** est versionnée : planning, compute et enchaînement des tâches restent dans la définition du job. Pour versionner le tout : bundle.

### Qui fait quoi

| Acteur | Identité | Droits |
|---|---|---|
| Développeur | Son compte Entra ID | Son Git folder (CAN MANAGE), branches de feature, PR |
| Relecteur | Son compte Entra ID | Approuve la PR dans Azure DevOps (branch policy) |
| Pipeline de CI/CD | **Service principal** Entra ID ajouté au workspace | Déploie le bundle ou met à jour le Git folder de prod |
| Jobs de production | **Run as** = service principal | Droits UC minimaux sur les tables lues et écrites |
| Utilisateurs de la prod | Comptes ou groupes | **CAN RUN** sur le Git folder de prod, **CAN VIEW** ou **CAN MANAGE RUN** sur les jobs |
- Un job qui lit des notebooks dans un Git folder **pendant** une opération Git peut mélanger deux commits (`%run` d'une ancienne version) : préférer la **source Git** du job, qui fige un commit pour tout le run.
- La doc Azure Databricks le dit sans détour : Git folders pour le **développement interactif** ; pour la CI/CD et la prod, **bundles** + artefacts versionnés + **workload identity federation**.

## Tableaux de comparaison / de décision

| L'énoncé dit… | Réponse |
|---|---|
| « Deux développeurs se marchent dessus dans le même dossier » | Un Git folder par développeur, une branche chacun |
| « Où créer la pull request ? » | Chez le provider (Azure DevOps Repos, GitHub…) |
| « Le dépôt Azure DevOps est dans le même tenant ; faut-il un PAT ? » | Non, le jeton Entra ID est utilisé par défaut |
| « Erreur de parsing des credentials Azure AD » | Tenant différent : PAT Azure DevOps |
| « Clone refusé malgré l'auth Entra » | Exclure Databricks de la conditional access policy |
| « Garder uniquement la version distante pour un fichier en conflit » | Take all incoming changes, Mark As Resolved, Continue Merge |
| « Un fichier sensible a été commité, `.gitignore` ne l'efface pas » | Normal : le retirer du suivi et réécrire l'historique (`git filter-repo`, BFG) |
| « Dépôt de 5 Go qui échoue au clonage » | Sparse checkout ou découpage (limite par opération) |
| « La CI doit mettre le dossier de prod sur le dernier `main` » | `databricks repos update ... --branch main` ou `PATCH /api/2.0/repos/{id}` |

## Pièges d'examen
- Chercher un bouton « Create pull request » ou « Merge PR » dans Databricks : la PR se fait chez le provider.
- Partager un seul Git folder entre plusieurs développeurs : conflits et changements de branche subis.
- Saisir un PAT pour Azure DevOps dans le même tenant : inutile, le jeton Entra suffit ; le PAT sert au **cross-tenant**.
- Croire que `.gitignore` retire un fichier déjà commité ou réduit la taille du dépôt.
- Oublier qu'un **pull** réinitialise l'état des notebooks modifiés (sorties, commentaires, historique).
- Proposer SSH ou la signature GPG : non supportés.
- Faire un **Reset** ou un **Rebase** sur une branche partagée sans savoir qu'ils forcent le push.
- Mettre en production en faisant pointer un job sur le Git folder personnel d'un développeur.
- Utiliser le Git folder de prod pour déployer jobs et pipelines : il ne versionne que le **code** ; les définitions passent par les bundles.

## Questions flash
1. Quel credential Databricks utilise-t-il pour Azure DevOps si aucun token n'est saisi ?
<details><summary>Réponse</summary>

Le jeton Microsoft Entra ID de l'utilisateur (même tenant).
</details>

2. Quand faut-il un PAT Azure DevOps ?
<details><summary>Réponse</summary>

Quand le projet Azure DevOps est dans un autre tenant Entra ID que le workspace (ou pour imposer un credential précis).
</details>

3. Où crée-t-on et fusionne-t-on une pull request ?
<details><summary>Réponse</summary>

Chez le provider Git (Azure DevOps, GitHub, GitLab, Bitbucket).
</details>

4. Quelles sont les étapes de résolution d'un conflit dans un Git folder ?
<details><summary>Réponse</summary>

Choisir Keep all current / Take all incoming ou éditer les marqueurs, Mark As Resolved, puis Continue Merge (ou Continue Rebase) ; Abort pour annuler.
</details>

5. Quelle est la taille maximale d'une branche de travail ?
<details><summary>Réponse</summary>

1 Go.
</details>

6. Combien d'assets Databricks recommande-t-il au maximum dans un Git folder ?
<details><summary>Réponse</summary>

Moins de 20 000.
</details>

7. Que perd un notebook quand un pull modifie son source ?
<details><summary>Réponse</summary>

Son état : sorties des cellules, commentaires, historique de versions, widgets.
</details>

8. Combien de temps une branche locale peut-elle rester après la suppression de la branche distante ?
<details><summary>Réponse</summary>

Jusqu'à 30 jours.
</details>

9. Quels domaines contient l'allowlist Git par défaut avec l'auth Entra vers Azure DevOps ?
<details><summary>Réponse</summary>

`dev.azure.com` et `visualstudio.com`.
</details>

10. Quel appel REST met un Git folder de prod sur une branche ?
<details><summary>Réponse</summary>

`PATCH /api/2.0/repos/{id}` avec `branch` (ou `tag`, mais pas les deux).
</details>

## Points non confirmés
Aucun.

## Sources
- https://learn.microsoft.com/en-us/training/modules/implement-development-lifecycle-processes-in-azure-databricks/2-apply-version-control-git — Git folder par personne, clone, pull, `.gitignore`, 1 Go, 20 000 assets, 30 jours
- https://learn.microsoft.com/en-us/training/modules/implement-development-lifecycle-processes-in-azure-databricks/3-manage-branching-pull-requests-conflicts — nommage des branches, PR chez le provider, résolution de conflits
- https://learn.microsoft.com/en-us/azure/databricks/repos/repos-setup — Azure DevOps et jeton Entra ID, 24 h, 10 credentials, allowlist, CMK, détection de secrets
- https://learn.microsoft.com/en-us/azure/databricks/repos/limits — limites, HTTPS, GPG, submodules, CAP, cross-tenant, état des notebooks, jobs pendant une opération Git
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/ci-cd/ — bundles recommandés, Git folder de prod, Git avec les jobs
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/ci-cd/azure-devops — exemple Azure DevOps, branche `release`
- https://docs.databricks.com/api/workspace/repos/update — `PATCH /api/2.0/repos/{id}`, `branch` ou `tag`, detached HEAD
