# ACL des ressources du workspace — Databricks DE Professional
> Fiche détaillée du sujet « ACL workspace » de la mind map de [06 — Security & Compliance](../06-security-compliance.md). Section(s) du guide officiel : **Section 6 — Ensuring Data Security and Compliance**, objectif « Apply least-privilege access control lists (ACLs) to secure Unity Catalog securable objects and workspace resources » (partie *workspace resources*).

## L'essentiel en 5 lignes
- **Principe : les ressources du workspace ont leurs propres ACL, distinctes des grants UC ; donner le plus petit niveau suffisant.**
- Job : CAN VIEW, CAN MANAGE RUN (lancer, annuler), CAN EDIT (Beta), CAN MANAGE, IS OWNER. Jamais un groupe en IS OWNER.
- SQL warehouse : CAN USE (démarrer, requêter) ; CAN MONITOR (+ requêtes des autres, monitoring) ; CAN MANAGE pour arrêter, éditer, supprimer.
- Secret scope : READ (lire et lister tous les secrets du scope) < WRITE < MANAGE (+ ACL) ; le créateur reçoit MANAGE.
- Run as en prod : un SP. Le choisir exige CAN MANAGE ou IS OWNER sur le job, plus le rôle « Service principal: User ».

## Vue d'ensemble des ACL (doc déc. 2026)

| Ressource | Niveaux | À retenir |
|---|---|---|
| **Job** | CAN VIEW · CAN MANAGE RUN · CAN EDIT (Beta) · IS OWNER · CAN MANAGE | CAN EDIT seulement pour les jobs rangés dans des dossiers du workspace (préversion *Jobs & Pipelines in folders*) |
| **Pipeline** Lakeflow | CAN VIEW · CAN RUN · CAN EDIT (Beta) · CAN MANAGE · IS OWNER | CAN RUN = démarrer/arrêter une mise à jour |
| **Compute** (cluster) | CAN VIEW · CAN ATTACH TO · CAN RESTART · CAN MANAGE | Driver logs, edit, resize, librairies, droits = CAN MANAGE seulement |
| **Compute policy** | CAN USE | Les non-admins doivent recevoir un droit explicite sur la policy |
| **SQL warehouse** | CAN VIEW · CAN MONITOR · CAN USE · IS OWNER · CAN MANAGE | Créer un warehouse : admin ou *unrestricted cluster creation* |
| **Notebook / fichier / dossier** | CAN VIEW (API : CAN READ) · CAN RUN · CAN EDIT · CAN MANAGE | Le contenu d'un dossier **hérite** de ses droits |
| **Git folder** | CAN READ · CAN RUN · CAN EDIT · CAN MANAGE | Créer/changer de branche, pull/push = CAN MANAGE |
| **Secret scope** | READ · WRITE · MANAGE | ACL sur le scope entier |
| **Personal access tokens** | NO PERMISSIONS · CAN USE · CAN MANAGE | CAN MANAGE réservé aux admins du workspace |
| **Dashboard (AI/BI)** | CAN VIEW · CAN RUN · CAN EDIT · CAN MANAGE | Publier = CAN EDIT, supprimer = CAN MANAGE |
| **Alert** | CAN RUN · CAN MANAGE | |
| **Query** | CAN VIEW · CAN RUN · CAN EDIT · CAN MANAGE | |

- Les **admins du workspace** ont CAN MANAGE sur tous les objets ; un utilisateur a CAN MANAGE sur les objets qu'il crée.
- Les ACL du workspace s'accordent à des utilisateurs, groupes ou service principals ; même règle que pour UC : **accorder à des groupes**.

### Compute et compute policies

| Capacité | CAN VIEW | CAN ATTACH TO | CAN RESTART | CAN MANAGE |
|---|---|---|---|---|
| Spark UI, métriques | Oui | Oui | Oui | Oui |
| Attacher un notebook | | Oui | Oui | Oui |
| Démarrer / redémarrer / terminer | | | Oui | Oui |
| Driver logs | | | | Oui |
| Éditer, redimensionner, installer une librairie, gérer les droits | | | | Oui |

- Driver logs visibles par défaut seulement par CAN MANAGE (modifiable via `spark.databricks.acl.needAdminPermissionToViewLogs`).
- Compute legacy *No isolation shared* : CAN VIEW / CAN ATTACH TO peuvent voir des clés de compte de service dans les logs → à proscrire.
- **Compute policies** : elles limitent la configuration (types d'instances, access mode, DBR, tags), le **coût** (max DBU/heure) et le nombre de computes par utilisateur ; elles peuvent imposer des librairies.
- Les utilisateurs avec *unrestricted cluster creation* ont en plus la policy **Unrestricted**.
- Moindre privilège = retirer *unrestricted cluster creation* et donner CAN USE sur une policy adaptée (ex. *Job Compute*). Voir [01 — Compute](../01-code-python-sql/07-compute.md).

### Notebooks, dossiers, Git folders, tokens
- **Dossiers** : les objets d'un dossier héritent de ses droits ; ranger les notebooks de prod dans un dossier en CAN VIEW / CAN RUN pour les équipes. Un utilisateur qui a accès à un objet voit le nom du dossier parent.
- **Git folders** : CAN EDIT = modifier les fichiers ; opérations Git (branche, pull, push) = **CAN MANAGE**. Git folder de prod : le SP de la CI qui le met à jour a CAN MANAGE, les utilisateurs CAN RUN. Détails dans [08 — Git folders](../08-debugging-deploying/05-git-folders.md).
- **Tokens** : NO PERMISSIONS empêche de créer/utiliser un PAT ; CAN USE l'autorise ; CAN MANAGE (admins seulement, non retirable du groupe `admins`) gère les tokens de tous. Révoquer CAN USE rend les tokens existants inutilisables. Pour l'automatisation, préférer un **service principal** avec OAuth machine-to-machine.

## Jobs et pipelines : qui lance, qui modifie
### Matrice des droits d'un job

| Capacité | CAN VIEW | CAN MANAGE RUN | CAN EDIT (Beta) | IS OWNER | CAN MANAGE |
|---|---|---|---|---|---|
| Voir détails, réglages, résultats de runs | Oui | Oui | Oui | Oui | Oui |
| Voir Spark UI et logs de run | | Oui | Oui | Oui | Oui |
| Lancer un run (y compris avec d'autres paramètres) | | Oui | Oui | Oui | Oui |
| Annuler un run | | Oui | Oui | Oui | Oui |
| Modifier réglages et tâches | | | Oui | Oui | Oui |
| Changer le run-as | | | **Non** | Oui | Oui |
| Supprimer le job | | | | Oui | Oui |
| Voir / modifier les permissions | | | | Oui | Oui |
| Mettre en pause / reprendre un planning | | | | Oui | Oui |

- **CAN MANAGE RUN** est la réponse type pour une **équipe d'astreinte** : relancer, annuler, réparer (*Repair run*, voir [08 — Repair run](../08-debugging-deploying/03-repair-run.md)), consulter les logs, sans toucher à la définition.
- **CAN EDIT** (Beta) : « Can edit job settings and tasks, but can't change the run-as identity, delete the job, or manage permissions. » Pour un développeur qui fait évoluer les tâches sans pouvoir s'octroyer l'identité du SP.
- **IS OWNER** : un seul owner par job, **utilisateur ou service principal, jamais un groupe** ; seul un admin du workspace peut changer l'owner. Le créateur est owner par défaut.
- Les mêmes niveaux s'appliquent dans un bundle (`permissions:` avec `level: CAN_MANAGE_RUN`, `group_name: oncall`) ; voir [01 — Bundles](../01-code-python-sql/01-bundles.md).

```yaml
resources:
  jobs:
    daily_etl:
      name: daily_etl
      permissions:
        - level: CAN_VIEW
          group_name: analysts
        - level: CAN_MANAGE_RUN
          group_name: oncall
        - level: CAN_MANAGE
          group_name: data_eng_leads
```

### Pipelines Lakeflow

| Capacité | CAN VIEW | CAN RUN | CAN EDIT (Beta) | CAN MANAGE / IS OWNER |
|---|---|---|---|---|
| Voir détails, Spark UI, driver logs | Oui | Oui | Oui | Oui |
| Démarrer / arrêter une mise à jour | | Oui | Oui | Oui |
| Modifier les réglages | | | Oui | Oui |
| Supprimer, purger, gérer les droits | | | | Oui |

- Équivalent d'astreinte pour un pipeline : **CAN RUN**.
- Le **run-as** d'un pipeline est son owner, sauf identité explicite ; par défaut **seul le run-as peut lire** les datasets du pipeline → il faut accorder `SELECT` aux consommateurs.

## SQL warehouses : utiliser, surveiller, administrer

| Capacité | CAN VIEW | CAN USE | CAN MONITOR | CAN MANAGE / IS OWNER |
|---|---|---|---|---|
| Voir les détails du warehouse | Oui | Oui | Oui | Oui |
| Démarrer le warehouse | | Oui | Oui | Oui |
| Lancer des requêtes | | Oui | Oui | Oui |
| Voir l'historique des requêtes (de tous) | Oui | | Oui | Oui |
| Voir l'onglet monitoring | Oui | | Oui | Oui |
| Arrêter, éditer, supprimer | | | | Oui |
| Gérer les permissions | | | | Oui |

- **CAN USE** : l'analyste lambda (démarrer + requêter).
- **CAN MONITOR** : le *power user* / lead qui doit optimiser les requêtes des autres (historique, profils, monitoring) **et** requêter, sans administrer. Voir [05 — Query profile](../05-cost-performance/06-query-profile.md).
- **CAN VIEW** : observer (historique, monitoring) **sans** lancer de requête.
- **CAN MANAGE** : dimensionnement, limites de dépense, arrêt, édition, suppression, droits.
- Le warehouse n'est qu'un moteur : les données lisibles restent déterminées par les **grants UC** de l'utilisateur (ou du propriétaire, pour une requête planifiée / un dashboard publié avec identifiants intégrés).

## Secrets : scopes du workspace et secrets Unity Catalog
### Deux types de secrets

| | Secret scope du workspace | Secret Unity Catalog |
|---|---|---|
| Contrôle d'accès | ACL **par scope** (READ / WRITE / MANAGE) | Privilèges UC par secret, schéma ou catalogue (`READ SECRET`, `WRITE SECRET`, `CREATE SECRET`, `MANAGE`) |
| Granularité | Qui lit un secret lit **tous** ceux du scope | Par secret |
| Lecture | `dbutils.secrets.get(scope, key)`, `secret()` SQL, `{{secrets/scope/key}}` en Spark config / variables d'env | `dbutils.secrets.get(catalog=..., schema=..., key=...)` (serverless env. 4+ ou DBR 17.3+) |
| Usage dans config Spark / env vars | Oui | Non |

### ACL d'un scope

| Niveau | Permet |
|---|---|
| **READ** | Lire les secrets du scope et les lister |
| **WRITE** | READ + écrire/supprimer des secrets |
| **MANAGE** | WRITE + gérer les ACL du scope |

- Le **créateur** du scope reçoit MANAGE. Accorder des ACL exige le plan **Premium** (ou supérieur).
- Principals : email d'utilisateur, **applicationId** d'un SP, nom de groupe. Un `put-acl` sur un principal existant **écrase** son niveau.
- Les **admins du workspace** peuvent lire les secrets. Pour qu'une identité *utilise* un secret sans en voir la valeur, ou pour un contrôle par secret : **secrets UC**.
- Recommandation : aligner les scopes sur des **rôles ou applications** (ex. `pii-keys` pour le pipeline PII), pas sur des personnes.
- Noms de scope : uniques dans le workspace, ≤ 128 caractères, insensibles à la casse, **lisibles par tous**.

```bash
databricks secrets create-scope pii-keys
databricks secrets put-secret pii-keys hash_salt           # saisie interactive de la valeur
databricks secrets put-secret --json '{"scope": "pii-keys", "key": "aes_key", "string_value": "<32 octets>"}'
databricks secrets put-acl pii-keys a1b2c3d4-sp-etl-appid READ
databricks secrets put-acl pii-keys privacy_team MANAGE
databricks secrets list-acls pii-keys
databricks secrets get-acl pii-keys a1b2c3d4-sp-etl-appid
databricks secrets delete-acl pii-keys alice@corp.com
```

### Lire un secret
```python
salt = dbutils.secrets.get(scope="pii-keys", key="hash_salt")
print(salt)            # affiche [REDACTED]
```
```sql
SELECT sha2(concat(secret('pii-keys', 'hash_salt'), email), 256) AS email_key
FROM prod.bronze_pii.customers;
SELECT try_secret('pii-keys', 'missing');   -- NULL au lieu de INVALID_SECRET_LOOKUP
```
- `secret(scope, key)` : Databricks SQL et DBR 11.3 LTS+ ; erreur `INVALID_SECRET_LOOKUP` si le secret est introuvable ou non autorisé ; `try_secret` renvoie `NULL`.
- **Redaction** : *best effort*, valeurs **littérales** seulement ; une valeur transformée (ex. caractère par caractère) n'est pas masquée. L'API REST et le CLI renvoient la valeur **en clair**.
- En SQL, l'analyseur bloque le DML qui écrirait un secret **non chiffré** dans une table ; un secret passé dans `sha2()` ou `aes_encrypt()` est accepté.
- Jamais de clé, sel ou mot de passe **en dur** dans un notebook, un bundle ou un dépôt Git.

## Run as : exécuter un job sous un service principal
### Règles
- Par défaut, le **Run as** d'un job = son **créateur** (owner). Doc : « Databricks recommends changing the Run as user to a service principal » pour la prod.
- Changer le run-as : **CAN MANAGE ou IS OWNER** sur le job **et** le rôle **« Service principal: User »** sur le SP choisi (on ne peut choisir que soi-même ou un SP sur lequel on a ce rôle). Doc : « You can set the Run as setting to yourself or any service principal in the workspace on which you have the Service Principal User entitlement. »
- Ce rôle s'attribue dans l'onglet *Permissions* du service principal (UI : « Service principal: User » ; API : `roles/servicePrincipal.user`), par un détenteur du rôle « Service principal: Manager ». **Ce n'est pas une permission `CAN_USE`** : `CAN USE` est un niveau d'ACL des compute policies, des SQL warehouses et des tokens, pas d'un service principal.
- Par défaut, les admins du workspace peuvent changer l'owner ou le run-as de n'importe quel job ; un admin de compte peut le restreindre avec le paramètre **`RestrictWorkspaceAdmins`**.
- « Jobs run as the identity of the user in the Run as setting » : chaque tâche est vérifiée contre les grants **UC**, les ACL de compute, de notebooks/requêtes et de **secrets** de cette identité. Un *Run now* par un membre de l'astreinte s'exécute **avec les droits du SP**.

| Rôle sur un service principal | Permet |
|---|---|
| **Service principal: User** (`roles/servicePrincipal.user`) | Exécuter des jobs **en tant que** ce SP ; permet aussi à un admin du workspace de créer des tokens pour ce SP |
| **Service principal: Manager** | Gérer les rôles du SP ; attribué au créateur ; **n'inclut pas** le rôle User |

### Pourquoi un SP en prod
- Le job ne casse pas quand l'utilisateur quitte l'entreprise ou change de groupe.
- Le périmètre de données du job = les grants du SP (minimaux, voir [01 — Moindre privilège UC](01-moindre-privilege-uc.md)), pas ceux, souvent larges, d'un ingénieur.
- Audit clair : les écritures en prod sont attribuées au SP.

```yaml
# Bundle : job de prod exécuté sous un SP
targets:
  prod:
    mode: production
    run_as:
      service_principal_name: a1b2c3d4-sp-etl-appid
```
- Dans les bundles (Declarative Automation Bundles, ex-Databricks Asset Bundles), `run_as` accepte `user_name` ou `service_principal_name` ; `group_name` n'est accepté que pour les ressources job/pipeline. Détails de déploiement : [08 — Bundles](../08-debugging-deploying/04-bundles.md).

### Chaîne complète d'un job de prod au moindre privilège

| Couche | Droit | Bénéficiaire |
|---|---|---|
| Job | CAN MANAGE | `data_eng_leads` |
| Job | CAN MANAGE RUN | `oncall` |
| Job | CAN VIEW | `analysts` |
| Run as | Rôle « Service principal: User » | `data_eng_leads` (pour pouvoir le choisir) |
| UC | `USE`, `SELECT` bronze, `SELECT` + `MODIFY` silver | SP du job |
| Secret scope | READ | SP du job |
| Compute policy | CAN USE | SP du job (si compute classique) |

## Tableaux de comparaison / de décision

| Besoin (scénario d'examen) | Réponse moindre privilège |
|---|---|
| L'astreinte relance et annule les jobs sans les modifier | **CAN MANAGE RUN** (job), **CAN RUN** (pipeline) |
| Un développeur modifie les tâches mais ne doit pas changer l'identité | **CAN EDIT** (Beta) |
| Un analyste lance des requêtes | **CAN USE** sur le warehouse |
| Un lead voit les requêtes des autres et requête, sans administrer | **CAN MONITOR** |
| Un auditeur observe l'historique sans requêter | **CAN VIEW** sur le warehouse |
| Le job lit une clé de hachage | **READ** sur le scope pour le **SP du job** |
| Une équipe gère les secrets d'une application | **MANAGE** sur le scope pour le groupe |
| Un utilisateur doit utiliser un cluster partagé sans le redémarrer | **CAN ATTACH TO** |
| L'astreinte doit pouvoir redémarrer un cluster | **CAN RESTART** |
| Limiter la taille et le coût des clusters des développeurs | **Compute policy** + CAN USE, sans *unrestricted cluster creation* |
| Le job doit survivre au départ de son créateur | Run as **service principal** |

| Confusion fréquente | Correction |
|---|---|
| CAN MANAGE RUN permet d'éditer | Non : lancer/annuler/voir seulement |
| CAN USE permet de voir les requêtes des autres | Non : CAN MONITOR (ou CAN VIEW sans requêter) |
| CAN USE permet d'arrêter le warehouse | Non : CAN MANAGE / IS OWNER |
| READ sur un scope = un seul secret | Non : tous les secrets du scope |
| Le job lit avec les droits de celui qui clique | Non : avec ceux du run-as |

## Pièges d'examen
- **CAN MANAGE pour l'astreinte** : trop large (édition, droits, suppression) → CAN MANAGE RUN.
- **Groupe en IS OWNER d'un job** : impossible ; owner = utilisateur ou SP, et un seul.
- **CAN USE pour un lead qui doit analyser les requêtes des autres** : il faut CAN MONITOR.
- **CAN VIEW sur un warehouse pour requêter** : CAN VIEW ne lance pas de requête.
- **Donner `SELECT` à l'utilisateur qui clique *Run now*** pour réparer un job en échec de droits : c'est le **run-as** qui doit avoir le grant.
- **Changer le run-as avec CAN EDIT** : interdit ; il faut CAN MANAGE / IS OWNER + le rôle « Service principal: User ».
- **« CAN_USE sur le service principal »** pour pouvoir le choisir en run-as : ce niveau n'existe pas pour un SP ; c'est le rôle « Service principal: User ».
- **Un scope par équipe contenant tous les secrets de toutes les applis** : READ sur le scope ouvre tous les secrets ; découper par application, ou secrets UC.
- **Clé ou sel en dur dans le code**, ou lu via l'API REST et affiché : la redaction ne couvre ni l'API ni les valeurs transformées.
- **PAT d'un utilisateur dans un outil CI/CD** : préférer un SP avec OAuth M2M.

## Questions flash
1. Quel niveau permet de lancer et d'annuler les runs d'un job sans le modifier ?
<details><summary>Réponse</summary>

**CAN MANAGE RUN**.
</details>

2. Que ne peut pas faire un utilisateur en CAN EDIT (Beta) sur un job ?
<details><summary>Réponse</summary>

Changer le run-as, supprimer le job, gérer les permissions.
</details>

3. Un groupe peut-il être IS OWNER d'un job ?
<details><summary>Réponse</summary>

**Non** : un seul owner, utilisateur ou service principal.
</details>

4. Différence entre CAN USE et CAN MONITOR sur un SQL warehouse ?
<details><summary>Réponse</summary>

CAN USE démarre et requête ; CAN MONITOR ajoute l'historique des requêtes (de tous) et l'onglet monitoring. Aucun des deux n'arrête ni n'édite le warehouse.
</details>

5. Quel niveau de cluster permet de voir les driver logs ?
<details><summary>Réponse</summary>

**CAN MANAGE** seulement (par défaut).
</details>

6. Quels sont les niveaux d'ACL d'un secret scope et que donne READ ?
<details><summary>Réponse</summary>

READ, WRITE, MANAGE. READ = lire et lister les secrets du scope (tous).
</details>

7. Qui a MANAGE sur un scope qu'on vient de créer ?
<details><summary>Réponse</summary>

Son **créateur**.
</details>

8. Que faut-il pour définir un SP comme run-as d'un job ?
<details><summary>Réponse</summary>

CAN MANAGE ou IS OWNER sur le job **et** le rôle **« Service principal: User »** sur le SP (pas une permission CAN_USE).
</details>

9. Avec quels droits UC s'exécute un *Run now* déclenché par l'astreinte ?
<details><summary>Réponse</summary>

Ceux du **run-as** du job, pas ceux de la personne qui clique.
</details>

10. Que renvoie `print(dbutils.secrets.get("pii-keys", "hash_salt"))` dans un notebook ?
<details><summary>Réponse</summary>

`[REDACTED]` (redaction *best effort* des valeurs littérales).
</details>

## Sources
- https://docs.databricks.com/aws/en/security/auth/access-control/ — matrices d'ACL : jobs, pipelines, compute, SQL warehouses, notebooks, dossiers, Git folders, secrets, dashboards, alerts, queries
- https://docs.databricks.com/aws/en/jobs/privileges — run-as par défaut, Service Principal User, owner unique non-groupe, CAN EDIT (Beta), `RestrictWorkspaceAdmins`
- https://docs.databricks.com/aws/en/compute/sql-warehouse/create — rôle de chaque niveau de warehouse
- https://docs.databricks.com/aws/en/admin/clusters/policies — compute policies, accès des non-admins, max compute par utilisateur
- https://docs.databricks.com/aws/en/security/auth/api-access-permissions — NO PERMISSIONS / CAN USE / CAN MANAGE des tokens
- https://docs.databricks.com/aws/en/admin/users-groups/service-principals — rôles service principal user / manager, le manager n'hérite pas du rôle user
- https://docs.databricks.com/aws/en/security/auth/access-control/service-principal-acl — rôles « Service principal: User / Manager », `roles/servicePrincipal.user` dans l'API
- https://docs.databricks.com/aws/en/security/secrets/ — scopes du workspace vs secrets UC
- https://docs.databricks.com/aws/en/security/secrets/workspace-secret-scopes — CLI, ACL, MANAGE du créateur, Premium, redaction
- https://docs.databricks.com/aws/en/security/secrets/unity-catalog-secrets — privilèges `READ SECRET`/`WRITE SECRET`/`CREATE SECRET`, DBR 17.3+
- https://docs.databricks.com/aws/en/sql/language-manual/functions/secret — `secret()`, `try_secret`, DBR 11.3+
- https://docs.databricks.com/aws/en/ldp/unity-catalog — run-as d'un pipeline, accès aux datasets
