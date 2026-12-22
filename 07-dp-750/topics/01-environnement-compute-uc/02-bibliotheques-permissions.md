# Bibliothèques et permissions d'un compute — DP-750
> Fiche détaillée du sujet « Bibliothèques et accès » de [01 — Environnement Azure Databricks](../01-environnement-compute-uc.md). Objectif(s) officiel(s) : **Install libraries for a compute resource** ; **Configure access permissions to a compute resource**.

## L'essentiel en 5 lignes
- Principe : une bibliothèque se déclare au plus près du code (environnement serverless, `%pip`, bibliothèque de tâche) ; la bibliothèque de cluster est le dernier recours.
- Sources recommandées : **volume UC**, **workspace files**, dépôt de paquets (PyPI, Maven, CRAN). DBFS est déprécié et désactivé par défaut depuis DBR 15.1.
- Mode Standard : JAR, coordonnées Maven et init scripts doivent figurer dans l'**allowlist** du metastore (privilège `MANAGE ALLOWLIST`) ; R/CRAN n'y est pas supporté.
- ACL d'un compute : CAN VIEW < CAN ATTACH TO < CAN RESTART < **CAN MANAGE** (éditer, redimensionner, installer une bibliothèque, gérer les droits).
- Créer un compute exige l'entitlement *Unrestricted cluster creation* ou une **policy** (CAN USE) ; un warehouse se partage avec CAN USE.

## Où installer une bibliothèque
### Les portées

| Portée | Comment | Qui la voit | Quand l'utiliser |
|---|---|---|---|
| **Environnement serverless** | Panneau *Environment* du notebook, `environment_key` d'une tâche, YAML d'environnement de base | Le notebook ou la tâche | Tout code qui tourne en serverless |
| **Notebook-scoped** | `%pip install pkg==x.y` puis `dbutils.library.restartPython()` | La session du notebook seulement | Dépendance propre à un notebook ; non persistante |
| **Bibliothèque de tâche** | `libraries` d'une tâche de job (`pypi`, `whl`, `jar`, `maven`) | Le run de la tâche | Job sur compute classique |
| **Compute-scoped** | Onglet *Libraries* du compute, API Libraries, CLI, Terraform | Tous les notebooks et jobs du compute | Compute partagé qui a besoin d'une même bibliothèque |
| **Policy** | Bibliothèques définies dans la compute policy | Tout compute créé avec la policy | Imposer une bibliothèque à une population (admins) |
| **Init script** | Script au démarrage | Le compute | Déconseillé (legacy) : conflits, comportement imprévisible |

- La doc d'Azure Databricks recommande même d'**éviter les bibliothèques de compute** : elles créent une dérive d'environnement entre jobs et compliquent le passage au serverless.
- Les JAR ne s'installent **pas** au niveau notebook.
- Les *workspace libraries* (ancien objet) sont dépréciées ; une bibliothèque **stockée comme workspace file** reste pleinement supportée.

### Installer une bibliothèque de compute dans l'interface
1. *Compute* → nom du compute → onglet **Libraries**.
2. **Install new**, puis choisir la *Library Source* :

| Source | Contenu |
|---|---|
| **Workspace** | Wheel, wheelhouse zippé (`*.wheelhouse.zip`), JAR, ZIP, tar ou `requirements.txt` stocké en workspace file |
| **Volumes** | Wheel, JAR ou `requirements.txt` dans un volume UC |
| **File Path/ADLS** | URI complète : `/Workspace/...`, `/Volumes/...` ou `abfss://<conteneur>@<compte>.dfs.core.windows.net/...` |
| **PyPI** | Nom du paquet ; champ *Index URL* pour un miroir privé |
| **Maven** | Coordonnée `groupId:artifactId:version` |
| **CRAN** | Nom du paquet R |
| **DBFS** | Déconseillé : n'importe quel utilisateur peut modifier les fichiers |

3. **Install**. Un notebook déjà attaché ne voit la bibliothèque qu'après une **nouvelle session** (détacher/rattacher ou redémarrer Python).

- Une installation qui dépasse **2 heures** est marquée en échec.
- **Désinstaller** : statut *Uninstall pending restart*, la bibliothèque ne part qu'au **redémarrage** du compute. Mettre à jour = désinstaller l'ancienne version, installer la nouvelle (sauf `requirements.txt`, qu'il suffit de réinstaller).
- Avec une policy qui impose des bibliothèques, on ne peut ni en ajouter ni en retirer sur le compute.
- Une wheel installée en bibliothèque de compute ne peut pas dépendre d'un autre fichier de volume ou de workspace (`mydep @ file:///Volumes/...` échoue) : publier la dépendance dans un dépôt.

### Par CLI ou API

```bash
# Installer une wheel d'un volume et un paquet PyPI sur un compute existant
databricks libraries install --json '{
  "cluster_id": "0123-456789-abcde",
  "libraries": [
    {"whl": "/Volumes/prod/shared/libs/etl_utils-1.4.0-py3-none-any.whl"},
    {"pypi": {"package": "great-expectations==1.3.0"}}
  ]
}'
databricks libraries cluster-status 0123-456789-abcde
```

```yaml
# Bundle : bibliothèques déclarées sur la tâche, pas sur le cluster partagé
tasks:
  - task_key: transform
    job_cluster_key: etl_cluster
    notebook_task: {notebook_path: ../src/transform.py}
    libraries:
      - whl: /Volumes/prod/shared/libs/etl_utils-1.4.0-py3-none-any.whl
```

## Compatibilité par mode d'accès
### Python (wheel)

| Source | Standard | Dedicated |
|---|---|---|
| PyPI | DBR 13.3 LTS+ | Tous les runtimes supportés |
| Workspace files | 13.3 LTS+ | 13.3 LTS+ |
| Volumes | 13.3 LTS+ | 13.3 LTS+ |
| Stockage cloud (ADLS) | 13.3 LTS+ | Tous |
| DBFS | Non supporté | 14.3 et moins |

### JAR, Maven, R

| Source | Standard | Dedicated |
|---|---|---|
| Maven | 13.3 LTS+ (allowlist) | Tous |
| Workspace files (JAR) | Non supporté | Non supporté |
| Volumes (JAR) | 13.3 LTS+ (allowlist) | 13.3 LTS+ |
| CRAN | **Non supporté** | Tous |

- `requirements.txt` : DBR 15.0+, depuis n'importe quelle source supportée.
- Recommandation pour DBR 13.3 LTS+ avec UC : bibliothèques dans un **volume**, compute en mode **Standard**, `READ VOLUME` sur le volume (plus `USE CATALOG` et `USE SCHEMA`) pour les utilisateurs.
- Identité qui lit le fichier : en **Standard**, l'utilisateur qui installe ; en **Dedicated**, le principal assigné.

### L'allowlist du mode Standard
- Depuis DBR 13.3 LTS, l'**allowlist** UC (au niveau du **metastore**) contrôle les **init scripts**, les **JAR** et les **coordonnées Maven** utilisables sur un compute Standard. Elle est **vide par défaut** et ne se désactive pas.
- La modifier exige le privilège **`MANAGE ALLOWLIST`** : *Catalog* → engrenage → metastore → **Allowed JARs/Init Scripts** → *Add* (ou API `artifact-allowlists`).
- Chemins : correspondance par **préfixe** ; un `/` final limite au contenu du dossier. Être sur l'allowlist n'accorde pas l'accès : le principal doit aussi avoir `READ VOLUME`.
- Maven : `groupId:artifactId:version`, `groupId:artifactId` (toutes versions) ou `groupId` (tout le groupe). Il faut CAN ATTACH TO et CAN MANAGE sur le compute.
- Bonnes pratiques : `MANAGE ALLOWLIST` aux metastore admins seulement, chemins précis, stockage des artefacts en **lecture seule**, revue régulière.
- Un JDBC driver ou une source Spark personnalisée sur un compute Standard exige en plus `ANY FILE`.

### Miroir PyPI privé sur Azure (Azure Artifacts, Nexus, Artifactory)

| Où | Comment | Secrets |
|---|---|---|
| Notebook | `%pip install --index-url https://<miroir>/simple pkg` | Oui, via `dbutils.secrets.get` |
| Environnement serverless | `--index-url` dans le YAML d'environnement | Oui |
| Bibliothèque de compute | Source PyPI + champ *Index URL* | **Non** : pour un miroir authentifié, le déclarer comme **default package repository** du workspace |
| Bibliothèque de job (API) | Non supporté pour un miroir privé | — |

- ADLS : `%pip` n'accepte pas `abfss://` (il faut une URL pré-signée) ; la source **File Path/ADLS** d'une bibliothèque de compute, elle, l'accepte.

## Permissions d'accès à un compute
### ACL d'un compute classique

| Action | CAN VIEW | CAN ATTACH TO | CAN RESTART | CAN MANAGE |
|---|---|---|---|---|
| Voir la Spark UI et les métriques | Oui | Oui | Oui | Oui |
| Attacher un notebook | | Oui | Oui | Oui |
| Démarrer, redémarrer, arrêter | | | Oui | Oui |
| Lire les logs du driver | | | | Oui (par défaut) |
| Éditer, redimensionner | | | | Oui |
| Installer une bibliothèque | | | | Oui |
| Modifier les permissions | | | | Oui |

- Cinq niveaux en tout, avec **NO PERMISSIONS**. Le créateur a CAN MANAGE ; les workspace admins ont CAN MANAGE sur tout.
- Configurer : *Compute* → menu ⋮ → **Edit permissions** (ou API Permissions, Terraform). Il faut CAN MANAGE.
- **Logs du driver** : les secrets n'y sont pas masqués, d'où la lecture réservée à CAN MANAGE par défaut. Pour l'ouvrir à CAN ATTACH TO et CAN RESTART : `spark.databricks.acl.needAdminPermissionToViewLogs false`.
- **Dedicated** avec contrôle de l'identité assignée : CAN MANAGE ne suffit plus pour installer une bibliothèque ; il faut être l'identité assignée (ou membre du groupe, ou avoir le rôle *Service Principal User* sur le SP). Les workspace admins ne sont pas exemptés sur un compute assigné à un utilisateur ou un groupe.
- Le **mode d'accès** décide qui peut **utiliser** le compute (Dedicated : un utilisateur, un SP ou un groupe) ; les **ACL** décident qui peut l'attacher, le redémarrer ou le modifier ; les **grants UC** décident quelles **données** on lit. Trois couches distinctes.

### Créer du compute : entitlements et policies
- **Unrestricted cluster creation** : créer n'importe quel compute. Sans lui, on ne crée qu'avec une **policy** sur laquelle on a **CAN USE**.
- **Personal Compute** est ouverte à tous par défaut (désactivable au niveau du compte) ; Shared Compute, Power User Compute et Job Compute sont réservées aux admins tant qu'on ne les partage pas.
- **Allow pool creation** : créer un pool (admins par défaut). ACL d'un pool : NO PERMISSIONS, **CAN ATTACH TO** (y attacher un cluster), **CAN MANAGE** (éditer, supprimer, droits).

### ACL d'un SQL warehouse

| Action | CAN VIEW | CAN MONITOR | CAN USE | IS OWNER / CAN MANAGE |
|---|---|---|---|---|
| Voir les détails | Oui | Oui | Oui | Oui |
| Démarrer, exécuter des requêtes | | Oui | Oui | Oui |
| Voir les requêtes et l'onglet Monitoring | Oui | Oui | | Oui |
| Arrêter, éditer, supprimer, gérer les droits | | | | Oui |

- Créer un warehouse : workspace admin ou *Unrestricted cluster creation*.
- Lire une table via un warehouse exige **CAN USE** sur le warehouse **et** les grants UC (`USE CATALOG`, `USE SCHEMA`, `SELECT`).

## Tableaux de comparaison / de décision

| Scénario | Réponse |
|---|---|
| Une wheel interne pour tous les notebooks d'un compute Standard partagé | Wheel dans un **volume**, bibliothèque de compute, `READ VOLUME` aux utilisateurs |
| Un connecteur JAR (Maven) sur un compute Standard | Ajouter la coordonnée à l'**allowlist** (`MANAGE ALLOWLIST`), puis installer |
| Un paquet R sur CRAN | Compute **Dedicated** (CRAN non supporté en Standard) |
| Un analyste doit lancer ses notebooks sans pouvoir modifier le compute | **CAN ATTACH TO** |
| L'équipe d'astreinte doit pouvoir redémarrer le compute sans le reconfigurer | **CAN RESTART** |
| Des utilisateurs sans droit de création doivent créer du compute normalisé | **Policy** + **CAN USE** sur la policy |
| Un auditeur doit voir l'historique des requêtes d'un warehouse sans l'administrer | **CAN MONITOR** (ou CAN VIEW s'il ne doit rien exécuter) |
| Une équipe BI doit seulement requêter un warehouse | **CAN USE** |

## Pièges d'examen
- Installer une bibliothèque depuis **DBFS** sur un runtime récent : déprécié, désactivé par défaut depuis DBR 15.1, non supporté en Standard.
- Croire qu'une bibliothèque de compute se désinstalle sans redémarrage : *Uninstall pending restart*.
- Donner **CAN RESTART** pour qu'un utilisateur installe une bibliothèque : il faut **CAN MANAGE**.
- Oublier l'**allowlist** pour un JAR ou une coordonnée Maven sur un compute Standard, ou croire qu'elle suffit sans `READ VOLUME`.
- Proposer un paquet CRAN sur un compute Standard.
- Saisir un miroir PyPI authentifié dans *Index URL* d'une bibliothèque de compute en espérant un secret : non supporté, passer par un *default package repository*.
- Confondre les ACL du compute (attacher, redémarrer) avec les grants UC (lire les données).
- Croire qu'un workspace admin peut toujours installer une bibliothèque sur un compute dedicated assigné à un groupe.
- Mettre une bibliothèque dans la définition d'un job cluster partagé plutôt que sur la tâche qui en a besoin.

## Questions flash
1. Quelles sources de bibliothèque la doc recommande-t-elle sur DBR 13.3 LTS+ avec Unity Catalog ?
<details><summary>Réponse</summary>

Les volumes UC (compute en mode Standard, `READ VOLUME` aux utilisateurs), les workspace files et les dépôts de paquets.
</details>

2. Depuis quelle version DBFS est-il désactivé par défaut pour les bibliothèques ?
<details><summary>Réponse</summary>

Databricks Runtime 15.1.
</details>

3. Quel privilège faut-il pour modifier l'allowlist, et à quel niveau ?
<details><summary>Réponse</summary>

`MANAGE ALLOWLIST`, au niveau du metastore.
</details>

4. Que couvre l'allowlist ?
<details><summary>Réponse</summary>

Les init scripts, les JAR et les coordonnées Maven sur un compute en mode Standard.
</details>

5. Quel niveau d'ACL permet d'attacher un notebook sans pouvoir redémarrer le compute ?
<details><summary>Réponse</summary>

CAN ATTACH TO.
</details>

6. Qui lit les logs du driver par défaut ?
<details><summary>Réponse</summary>

Les utilisateurs CAN MANAGE ; `spark.databricks.acl.needAdminPermissionToViewLogs false` l'ouvre à CAN ATTACH TO et CAN RESTART.
</details>

7. Quand une bibliothèque désinstallée disparaît-elle vraiment ?
<details><summary>Réponse</summary>

Au redémarrage du compute (statut *Uninstall pending restart* d'ici là).
</details>

8. Un utilisateur sans *Unrestricted cluster creation* veut créer un compute : de quoi a-t-il besoin ?
<details><summary>Réponse</summary>

De CAN USE sur une compute policy (Personal Compute est ouverte à tous par défaut).
</details>

9. Quelle permission de warehouse permet d'exécuter des requêtes mais pas de voir celles des autres ?
<details><summary>Réponse</summary>

CAN USE.
</details>

10. Au bout de combien de temps une installation de bibliothèque est-elle marquée en échec ?
<details><summary>Réponse</summary>

Deux heures.
</details>

## Points non confirmés
- Les versions de paquet (`great-expectations==1.3.0`) et l'identifiant de cluster sont des exemples.
- La commande `databricks libraries install --json` suit la forme générique du CLI (corps de l'API Libraries) : à vérifier avec `databricks libraries install -h`.

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/libraries/ — portées, sources, recommandations, tableaux de compatibilité Python / JAR / R, identité de l'installateur, miroirs PyPI, précédence
- https://learn.microsoft.com/en-us/azure/databricks/libraries/cluster-libraries — onglet Libraries, sources de l'interface, 2 heures, désinstallation au redémarrage, compute dedicated, policies
- https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/manage-privileges/allowlist — allowlist, `MANAGE ALLOWLIST`, préfixes, Maven, bonnes pratiques
- https://learn.microsoft.com/en-us/azure/databricks/compute/clusters-manage — permissions du compute, logs du driver
- https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ — ACL compute, pool, SQL warehouse
- https://learn.microsoft.com/en-us/azure/databricks/compute/configure — compute policy, Unrestricted cluster creation, Personal Compute
- https://learn.microsoft.com/en-us/azure/databricks/compute/cluster-config-best-practices — éviter init scripts et bibliothèques de compute
- https://learn.microsoft.com/en-us/azure/databricks/admin/clusters/policy-families — accès par défaut aux policies
