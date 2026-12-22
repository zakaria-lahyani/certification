# 1. Environnement Azure Databricks — 15–20 %

> DP-750 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-01)

## Le principe

**En une phrase** : on choisit le compute le plus géré qui satisfait la contrainte de l'énoncé, on range les données dans des catalogues Unity Catalog qui isolent environnements et domaines sur ADLS Gen2, et on rend ces données trouvables (foreign catalogs, Genie One) sans jamais contourner les grants.

**L'image à retenir** : un immeuble de bureaux à Azure. Le compute, ce sont les salles de réunion (serverless = salle réservée et nettoyée par l'accueil ; classique = salle que tu meubles toi-même, avec tes VM et ta facture Azure). Unity Catalog, ce sont les étages et les badges : chaque catalogue est un étage, le binding décide depuis quelle entrée on y accède. Le foreign catalog est une passerelle vers l'immeuble voisin (Azure SQL, Fabric). Genie One est l'hôte d'accueil : il oriente les visiteurs grâce à ses consignes, mais n'ouvre que les portes de leur badge.

**La question à se poser à l'examen** : « Quelle est la contrainte qui m'empêche de prendre l'option la plus gérée (serverless, table managée, catalogue isolé), et quel privilège exact manque à la personne citée ? »

### Arbre de décision

| L'énoncé dit… | Réponse (pourquoi) |
|---|---|
| « job planifié, minimiser l'administration et le temps de démarrage » | **Serverless jobs** (rien à dimensionner, pas d'idle facturé) |
| « init script », « VM Azure précise », « GPU », « R », « Maven » dans un job | **Job compute** classique (le serverless n'offre ni choix de VM ni init scripts) |
| « analystes », « Power BI », « dashboards », « SQL ad hoc » | **SQL warehouse serverless** (ou **pro** si réseau privé ou région sans serverless) |
| « plusieurs ingénieurs partagent un cluster », « shared compute » | Mode d'accès **Standard** (ex-Shared), policy **Shared Compute** |
| « deep learning », « GPU », « runtime ML » | All-purpose **Dedicated** + **runtime ML** (Standard refuse GPU et runtime ML) |
| « réduire le coût, tolérer des interruptions, driver stable » | **Spot** Azure avec `first_on_demand = 1` et `SPOT_WITH_FALLBACK_AZURE` |
| « réduire le temps de démarrage du compute classique » | **Pool** avec instances idle (pas de DBU idle, VM Azure facturées) |
| « cluster oublié allumé tout le week-end » | **Auto termination** (10 à 43 200 min) ; ne pas mettre `0` |
| « JAR ou coordonnée Maven refusé sur un compute Standard » | L'ajouter à l'**allowlist** du metastore (`MANAGE ALLOWLIST`) |
| « redémarrer sans pouvoir modifier la configuration » | ACL **CAN RESTART** sur le compute |
| « données RH accessibles seulement depuis le workspace RH » | Catalogue dédié + **workspace-catalog binding** `ISOLATED` + managed location propre |
| « fichiers déposés par ADF, ingérés par Auto Loader, conservés après suppression » | **Volume externe** sur l'external location ADLS |
| « vue matérialisée refusée sur le warehouse » | Warehouse **pro ou serverless** (pas classic) |
| « lire une base Azure SQL sans copier les données » | `CREATE CONNECTION ... TYPE sqlserver` + `CREATE FOREIGN CATALOG` + grants |
| « lire un Lakehouse Fabric depuis Databricks » | **Catalog federation OneLake** (Access Connector, DBR 18.0+, mode Standard) |
| « toutes les conversations Genie One doivent connaître le vocabulaire maison » | Fichier **`/Workspace/.genie_workspace_instructions.md`** partagé en **CAN VIEW** |

## Fiches détaillées par sujet

- [Choisir et régler le compute sur Azure](01-environnement-compute-uc/01-compute-azure.md) — vocabulaire Microsoft, types de compute, VM Azure, autoscaling, termination, spot (`azure_attributes`), pools, Photon, runtime, ML
- [Bibliothèques et permissions d'un compute](01-environnement-compute-uc/02-bibliotheques-permissions.md) — portées d'installation, sources (volume, workspace, PyPI, Maven), allowlist, miroir PyPI privé, ACL compute, pools et warehouses, entitlements
- [Organiser Unity Catalog sur Azure](01-environnement-compute-uc/03-organisation-uc-azure.md) — nommage, motifs de catalogues, managed location ADLS, binding, schémas, volumes, tables, vues, vues matérialisées, DDL
- [Foreign catalog et connexions vers les sources Azure](01-environnement-compute-uc/04-foreign-catalog-azure.md) — Azure SQL et SQL Server (mot de passe, Entra U2M/M2M), Synapse, OneLake, réseau
- [Genie One : instructions et découverte des données](01-environnement-compute-uc/05-genie-one-instructions.md) — famille Genie, fichier d'instructions de workspace, Genie Agents (exemples SQL, trusted assets, knowledge store), métadonnées UC

## Déjà vu dans DE Associate, DE Pro ou AZ-104

| Objectif du programme | Où réviser | Ce qui change pour la DP-750 |
|---|---|---|
| Choose an appropriate compute type | [DE Associate — Compute](../../01-databricks-de-associate/topics/01-platform/04-compute.md) ; [DE Associate — Compute des jobs](../../01-databricks-de-associate/topics/04-lakeflow-jobs/02-compute-des-jobs.md) | Vocabulaire Microsoft : *shared compute* = mode Standard, *warehouse* = SQL warehouse |
| Configure compute performance settings | [DE Pro — Compute](../../02-databricks-de-professional/topics/01-code-python-sql/07-compute.md) ; [DE Associate — Troubleshooting compute](../../01-databricks-de-associate/topics/06-troubleshooting-optimization/05-troubleshooting-compute.md) | Types de VM Azure, `azure_attributes` (spot), capacity reservation group |
| Pooling et coûts | [DE Associate — Coûts](../../01-databricks-de-associate/topics/01-platform/05-couts.md) ; [DE Pro — Coûts de la plateforme](../../02-databricks-de-professional/topics/05-cost-performance/01-plateforme.md) ; [AZ-104 — VM et Spot](../../04-az-104/topics/03-compute/02-vm.md) | Le pool ne facture pas de DBU à l'arrêt, mais Azure facture les VM |
| Install libraries for a compute resource | [DE Pro — Dépendances](../../02-databricks-de-professional/topics/01-code-python-sql/02-dependances.md) | Sources ADLS (`abfss://`), miroir Azure Artifacts, allowlist |
| Configure access permissions to a compute resource | [DE Pro — ACL workspace](../../02-databricks-de-professional/topics/06-security-compliance/02-acl-workspace.md) | Entitlements, policies par défaut, plan Premium obligatoire |
| Create a catalog, a schema, volumes | [DE Associate — Unity Catalog](../../01-databricks-de-associate/topics/01-platform/03-unity-catalog.md) ; [DE Associate — Hiérarchie UC](../../01-databricks-de-associate/topics/07-governance-security/01-hierarchie-uc.md) ; [DE Associate — Privilèges](../../01-databricks-de-associate/topics/07-governance-security/03-privileges.md) | Managed location `abfss://`, Access Connector, binding par workspace |
| DDL on managed and external tables | [DE Associate — Managée vs externe](../../01-databricks-de-associate/topics/07-governance-security/02-managee-vs-externe.md) | Rien de neuf côté DDL ; stockage sur ADLS Gen2 |
| Create tables, views, and materialized views | [DE Pro — Materialized views](../../02-databricks-de-professional/topics/09-data-modeling/06-materialized-views.md) | Warehouse pro/serverless, privilège `CREATE MATERIALIZED VIEW` |
| Implement a foreign catalog | [DE Pro — Lakehouse Federation](../../02-databricks-de-professional/topics/02-ingestion-acquisition/07-federation.md) | Sources Azure : `sqlserver` (Entra), `sqldw`, OneLake |
| Configure Genie One instructions for data discovery | [DE Pro — Commentaires](../../02-databricks-de-professional/topics/07-governance/01-commentaires.md) ; [DE Pro — Découverte](../../02-databricks-de-professional/topics/07-governance/04-decouverte.md) | Nouveau : fichier d'instructions Genie One, Genie Agents |
| Identités et rôles Azure (Access Connector, service principal) | [AZ-104 — Entra ID](../../04-az-104/topics/01-identites-gouvernance/01-entra-id.md) ; [AZ-104 — Azure RBAC](../../04-az-104/topics/01-identites-gouvernance/02-azure-rbac.md) | Rôle *Storage Blob Data Contributor* sur le compte ADLS pour l'Access Connector |

## Ce qu'il faut maîtriser

### Choisir le type de compute (vocabulaire du programme)

- Vocabulaire : *shared compute* = mode d'accès **Standard** (ex-Shared) ; *warehouse* = **SQL warehouse** ; *classic compute* = all-purpose ou job compute dans ton abonnement Azure.
- Policies par défaut (plan **Premium**) : **Personal Compute** (tous les utilisateurs), **Shared Compute**, **Power User Compute**, **Job Compute** (admins par défaut).
- Plan Standard d'Azure Databricks en fin de vie : plus de création depuis le 1er avril 2026, migration automatique vers Premium à partir du 1er octobre 2026.
- Mode d'accès **Auto** : Standard, sauf runtime ML, GPU ou DBR < 14.3 → Dedicated.

### Régler les performances

| Réglage | Valeurs à connaître |
|---|---|
| Type de nœud | VM Azure : D (général), E (mémoire), F (CPU), L (disque local, cache), NC/ND (GPU), DC/EC (confidential) |
| Nombre de nœuds | Single node (driver seul) ou multi node (jamais 0 worker) ; un executor par worker |
| Autoscaling optimisé | Min → max en 2 étapes ; descente après **40 s** (job) ou **150 s** (all-purpose) de sous-utilisation |
| Auto termination | **10 à 43 200 min** ; `0` désactive ; compute terminé gardé **30 jours** sauf épinglé (100 max) |
| Spot | `availability` `SPOT_WITH_FALLBACK_AZURE`, `first_on_demand: 1`, `spot_bid_max_price: -1` |
| Pools | Min idle, max capacity, type de VM unique, runtime préchargé ; pas de DBU idle, VM facturées |
| Stockage local | Autoscaling local storage d'office sur Azure, jusqu'à **5 To** par VM |

Exemple complet de `azure_attributes` : [01 — Compute Azure](01-environnement-compute-uc/01-compute-azure.md).

### Régler les fonctionnalités

| Fonctionnalité | Règle |
|---|---|
| **Photon** | Coché par défaut dans l'interface (DBR 9.1 LTS+), mais à demander explicitement par API (`runtime_engine: PHOTON`) ; accélère SQL et DataFrame ; pas d'UDF, de RDD, d'API Dataset ni de streaming stateful |
| **Runtime** | **LTS** pour les jobs de production ; dernière version pour l'exploration |
| **Runtime ML** | GPU, ML distribué, AutoML ; impose le mode **Dedicated** |

### Bibliothèques

| Portée | Usage |
|---|---|
| Environnement serverless | Panneau *Environment* ou `environment_key` d'une tâche |
| `%pip install` | Session du notebook seulement |
| Bibliothèque de tâche | `libraries` d'une tâche de job classique |
| Bibliothèque de compute | Onglet *Libraries* (sources Workspace, Volumes, File Path/ADLS, PyPI, Maven, CRAN) |
| Policy | Bibliothèques imposées par l'admin |

- DBFS est déprécié comme source (désactivé par défaut en DBR 15.1+). `requirements.txt` supporté depuis DBR 15.0.
- Mode **Standard** : JAR, Maven et init scripts dans l'**allowlist** (privilège `MANAGE ALLOWLIST` sur le metastore) ; pas de CRAN.
- Installation de plus de **2 h** = échec ; désinstallation effective au **redémarrage**.

### Permissions d'accès au compute

| Objet | Niveaux |
|---|---|
| Compute classique | NO PERMISSIONS, CAN VIEW, CAN ATTACH TO, CAN RESTART, CAN MANAGE |
| Pool | NO PERMISSIONS, CAN ATTACH TO, CAN MANAGE |
| SQL warehouse | CAN VIEW, CAN MONITOR, CAN USE, CAN MANAGE, IS OWNER |
| Créer du compute | Entitlement *Unrestricted cluster creation* ou CAN USE sur une **policy** |

### Organiser Unity Catalog

- Noms : **255** caractères au plus, ni `.`, ni espace, ni `/` ; stockés en **minuscules**.
- Motifs : par environnement (`dev`, `prod`), par domaine, hybride (`sales_prod`), cycle de vie, hub-and-spoke ; **3 à 10 catalogues** par metastore.
- Isolation : catalogue + managed location dédiée + **binding** (`ISOLATED`, `BINDING_TYPE_READ_WRITE` ou `BINDING_TYPE_READ_ONLY`).
- Partage externe : un share ne peut pas contenir une table avec row filter ou column mask ; prévoir un schéma « partagé ».

- Syntaxe complète (catalogue, schéma, volumes, table, vue, vue matérialisée) : étape 5 du lab ci-dessous.

| Privilège | Pour |
|---|---|
| `CREATE CATALOG` (metastore) | Créer un catalogue |
| `CREATE MANAGED STORAGE` (external location) | Y placer une managed location |
| `CREATE SCHEMA` (catalogue) | Créer un schéma |
| `CREATE VOLUME` (schéma) + `CREATE EXTERNAL VOLUME` (external location) | Volume externe |
| `CREATE MATERIALIZED VIEW` (schéma) | Vue matérialisée |

### DDL : managée ou externe

| Opération | Managée | Externe |
|---|---|---|
| `DROP TABLE` | Données supprimées après 7 jours, `UNDROP TABLE` possible | Métadonnées seules |
| `ALTER TABLE ... SET MANAGED` | — | Convertit en managée (DBR 17.3 LTS+ ou serverless) |

### Foreign catalog

| Source Azure | `TYPE` | Authentification |
|---|---|---|
| Azure SQL Database, Managed Instance, SQL Server | `sqlserver` | Mot de passe, OAuth U2M ou M2M (Entra) |
| Azure Synapse | `sqldw` | Mot de passe ; pas de pushdown des jointures |
| Fabric OneLake | `onelake` (catalog federation) | Access Connector ou service principal ; DBR 18.0+ Standard |

- Compute : DBR **13.3 LTS+** (Standard ou Dedicated) ou warehouse **pro/serverless**. Lecture seule.
- Privilèges : `CREATE CONNECTION` (metastore) ; `CREATE CATALOG` + propriété ou `CREATE FOREIGN CATALOG` sur la connexion ; lecteurs : `USE CATALOG`, `USE SCHEMA`, `SELECT`.

### Genie One

- **Genie One** (ex-Databricks One) : interface des métiers ; **Genie Agents** (ex-Genie Spaces) ; **Genie Code** (développeurs).
- Fichier **`/Workspace/.genie_workspace_instructions.md`** : chat seulement, partagé en **CAN VIEW**, moins de **20 000** caractères, appliqué en **30 s** environ.
- Instructions sensibles à l'utilisateur : `Load the user's info to get their group memberships`.
- Genie Agent : **50** tables au plus, warehouse **pro/serverless**, `SELECT` sur toutes les tables attachées, **100** instructions, **200** snippets.
- Les requêtes tournent **en tant qu'utilisateur** : grants, row filters, column masks, bindings s'appliquent.

## Mind map

```mermaid
mindmap
  root((Environnement Azure Databricks))
    Compute
      Types
        Serverless
        Job compute
        SQL warehouse
        Standard ex Shared
      Performance
        Type de VM Azure
        Autoscaling
        Auto termination
        Spot et pools
      Fonctionnalités
        Photon
        Runtime LTS
        Runtime ML
    Bibliothèques et accès
      Portées
        Environnement serverless
        Pip du notebook
        Tâche ou compute
      Allowlist du mode Standard
      ACL du compute
        CAN ATTACH TO
        CAN RESTART
        CAN MANAGE
    Unity Catalog
      Nommage
        Isolation
        Environnement de dev
        Partage externe
      Catalogue et binding
      Schéma et volumes
      Tables vues et MV
      DDL managée ou externe
    Foreign catalog
      Connexion sqlserver
      Synapse sqldw
      Catalog federation OneLake
    Genie One
      Fichier d'instructions
      Genie Agents
      Métadonnées UC
```

## Cheat codes

- **« Shared compute = mode Standard »** : le programme garde l'ancien nom ; la policy par défaut s'appelle Shared Compute.
- **« Le driver ne joue pas au spot »** : `first_on_demand = 1` ; le premier nœud reste on-demand.
- **« Pool : zéro DBU, pas zéro euro »** : les VM idle sont facturées par Azure.
- **« Standard = allowlist »** : JAR, Maven et init scripts doivent être autorisés par `MANAGE ALLOWLIST`.
- **« Catalogue = unité d'isolation »** : managed location et binding se règlent au niveau du catalogue.
- **« Copier = volume, interroger = table »** : volume externe pour Auto Loader, table externe pour lire sur place.
- **« Fédérer = lire sans copier »** : connexion + foreign catalog, toujours en lecture seule.
- **« Genie conseille, UC décide »** : les instructions orientent, seuls les grants, filtres et masques protègent.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 10–43 200 min | Plage d'auto termination (`0` = désactivé) | 43 200 min = 30 jours |
| 30 jours / 100 | Conservation d'un compute terminé / computes épinglables | Un mois de grâce, cent épingles |
| 40 s / 150 s | Délai de descente de l'autoscaling optimisé (job / all-purpose) | Le job est pressé, l'humain réfléchit |
| 2 h | Installation de bibliothèque au-delà de laquelle elle échoue | Un film, pas une série |
| 255 | Longueur maximale d'un nom UC | Un octet plein |
| 7 jours | Récupération d'une table ou d'un volume managé supprimé | Une semaine pour `UNDROP` |
| 20 000 | Requêtes/s par défaut d'un compte ADLS ; aussi caractères max des instructions Genie | Deux limites à 20 000 |
| DBR 13.3 LTS+ / 18.0+ | Compute minimal pour la query federation / pour OneLake | 13 pour fédérer, 18 pour Fabric |
| 50 / 100 / 200 | Tables, instructions, snippets d'un Genie Agent | Doublement à chaque étage |

## Pièges d'examen

- Prendre un **all-purpose** pour un job de production : tarif plus élevé et compute partagé avec des humains.
- Croire que le mode **Standard** accepte GPU, runtime ML, R ou RDD : il faut **Dedicated**.
- Mettre l'auto termination à `0` pour « économiser » : `0` **désactive** l'arrêt automatique.
- Penser qu'un pool est gratuit à l'arrêt : pas de DBU, mais les **VM Azure** sont facturées.
- Croire que Photon est actif quand on crée le compute par **API** sans `runtime_engine: PHOTON` : il n'est coché par défaut que dans l'interface.
- Installer un JAR sur un compute Standard sans l'**allowlist** : refusé, même avec CAN MANAGE.
- Confondre **CAN ATTACH TO** (exécuter du code) et **CAN RESTART** (démarrer et arrêter) : aucun des deux ne permet d'éditer.
- Croire qu'un `SELECT` suffit depuis un workspace **non lié** à un catalogue `ISOLATED` : l'accès est refusé.
- Oublier `CREATE MANAGED STORAGE` sur l'external location quand on crée un catalogue avec `MANAGED LOCATION`.
- Créer une **vue matérialisée** sur un warehouse classic : il faut pro ou serverless.
- Choisir `TYPE sqldw` pour Azure SQL Database : c'est `sqlserver` (`sqldw` = Synapse).
- Croire qu'un foreign catalog permet d'écrire dans la source : il est en **lecture seule**.
- Penser que le fichier d'instructions Genie One s'applique aux Genie Agents ou à Genie Code : **chat seulement**.
- Utiliser une instruction Genie pour masquer des lignes : il faut un **row filter** UC.

## Lab guidé

Prérequis : un abonnement Azure, un workspace **Azure Databricks Premium** avec Unity Catalog (activé automatiquement pour les workspaces récents), vous êtes workspace admin et metastore admin (ou vous avez `CREATE CATALOG`, `CREATE CONNECTION`, `CREATE STORAGE CREDENTIAL`). Outils : Azure CLI (`az`) avec l'extension `databricks` (options de `az databricks access-connector create` à vérifier avec `--help`), Databricks CLI authentifiée (`databricks auth login --host https://<workspace>.azuredatabricks.net`).

**Coût à surveiller** : les VM du cluster et du pool (DBU + VM Azure), le SQL warehouse serverless, la base Azure SQL (prendre le niveau Basic) ; le stockage est négligeable. Compter quelques euros si tout est arrêté dans les 2 heures. Le nettoyage (étape 10) est obligatoire.

1. **Créer le stockage et l'Access Connector.**

```bash
az group create -n rg-dp750-lab -l francecentral
az storage account create -n stdp750lab01 -g rg-dp750-lab -l francecentral \
  --sku Standard_LRS --kind StorageV2 --hns true
az storage container create --account-name stdp750lab01 -n uc-lab --auth-mode login
az databricks access-connector create -g rg-dp750-lab -n ac-dp750-lab \
  -l francecentral --identity-type SystemAssigned
# Donner à l'identité du connecteur l'accès aux données du compte
az role assignment create --assignee-object-id <principalId-du-connecteur> \
  --assignee-principal-type ServicePrincipal --role "Storage Blob Data Contributor" \
  --scope $(az storage account show -n stdp750lab01 -g rg-dp750-lab --query id -o tsv)
```

2. **Déclarer le storage credential et l'external location.** Dans Catalog Explorer → *External data* → *Credentials* → *Create credential* → *Azure Managed Identity*, coller l'ID de ressource de l'Access Connector, nom `cred_dp750_lab`. Puis dans l'éditeur SQL :

```sql
CREATE EXTERNAL LOCATION loc_dp750_lab
  URL 'abfss://uc-lab@stdp750lab01.dfs.core.windows.net/'
  WITH (STORAGE CREDENTIAL cred_dp750_lab);
GRANT CREATE MANAGED STORAGE, CREATE EXTERNAL VOLUME ON EXTERNAL LOCATION loc_dp750_lab TO `account users`;
```

3. **Créer un pool et un cluster classique.** Lister les choix possibles, puis créer :

```bash
databricks clusters spark-versions
databricks clusters list-node-types
databricks instance-pools create --json '{
  "instance_pool_name": "pool-dp750-lab",
  "node_type_id": "<type de VM listé>",
  "min_idle_instances": 0,
  "max_capacity": 4,
  "idle_instance_autotermination_minutes": 10
}'
databricks clusters create --json '{
  "cluster_name": "dp750-lab-standard",
  "spark_version": "<dernier LTS listé>",
  "instance_pool_id": "<id du pool>",
  "autoscale": {"min_workers": 1, "max_workers": 2},
  "autotermination_minutes": 15,
  "data_security_mode": "DATA_SECURITY_MODE_STANDARD",
  "runtime_engine": "PHOTON"
}'
```

Observer dans l'interface : Photon coché, mode d'accès Standard, arrêt après 15 minutes.

4. **Installer une bibliothèque et régler les droits.**

```bash
databricks libraries install --json '{
  "cluster_id": "<cluster-id>",
  "libraries": [{"pypi": {"package": "great-expectations"}}]
}'
databricks libraries cluster-status <cluster-id>
databricks permissions update clusters <cluster-id> --json '{
  "access_control_list": [{"group_name": "users", "permission_level": "CAN_ATTACH_TO"}]
}'
```

Vérifier avec un autre utilisateur qu'il peut attacher un notebook mais pas redémarrer le cluster.

5. **Créer catalogue, schéma, volumes, table, vue et vue matérialisée** (éditeur SQL sur un warehouse serverless) :

```sql
CREATE CATALOG lab_dp750_dev
  MANAGED LOCATION 'abfss://uc-lab@stdp750lab01.dfs.core.windows.net/managed'
  COMMENT 'Lab DP-750 - dev';
CREATE SCHEMA lab_dp750_dev.bronze;
CREATE VOLUME lab_dp750_dev.bronze.checkpoints;
CREATE EXTERNAL VOLUME lab_dp750_dev.bronze.landing
  LOCATION 'abfss://uc-lab@stdp750lab01.dfs.core.windows.net/landing';
CREATE TABLE lab_dp750_dev.bronze.orders (order_id BIGINT, region STRING, amount DECIMAL(18,2), order_ts TIMESTAMP)
  COMMENT 'One row per order, amounts in EUR';
INSERT INTO lab_dp750_dev.bronze.orders VALUES
  (1, 'EMEA', 120.50, current_timestamp()), (2, 'AMER', 80.00, current_timestamp());
CREATE VIEW lab_dp750_dev.bronze.v_emea AS
  SELECT * FROM lab_dp750_dev.bronze.orders WHERE region = 'EMEA';
CREATE MATERIALIZED VIEW lab_dp750_dev.bronze.mv_revenue AS
  SELECT region, sum(amount) AS revenue FROM lab_dp750_dev.bronze.orders GROUP BY region;
DESCRIBE EXTENDED lab_dp750_dev.bronze.orders;
```

Contrôler que `Location` pointe sous `.../managed` et que la vue matérialisée a créé un pipeline serverless.

6. **Isoler le catalogue** sur le workspace courant (ID visible dans l'URL `?o=<id>`) :

```bash
databricks catalogs update lab_dp750_dev --isolation-mode ISOLATED
databricks workspace-bindings update-bindings catalog lab_dp750_dev --json '{
  "add": [{"workspace_id": <workspace-id>, "binding_type": "BINDING_TYPE_READ_WRITE"}]
}'
databricks workspace-bindings get-bindings catalog lab_dp750_dev
```

7. **Créer une base Azure SQL de test** (lab uniquement : règle de pare-feu large et temporaire) :

```bash
az sql server create -n sql-dp750-lab -g rg-dp750-lab -l francecentral \
  --admin-user labadmin --admin-password '<mot-de-passe-fort>'
az sql db create -g rg-dp750-lab -s sql-dp750-lab -n labdb \
  --sample-name AdventureWorksLT --edition Basic
az sql server firewall-rule create -g rg-dp750-lab -s sql-dp750-lab -n lab-temp \
  --start-ip-address 0.0.0.0 --end-ip-address 255.255.255.255
databricks secrets create-scope lab-sql
databricks secrets put-secret lab-sql sql-password --string-value '<mot-de-passe-fort>'
```

8. **Fédérer la base** :

```sql
CREATE CONNECTION azsql_lab TYPE sqlserver
OPTIONS (host 'sql-dp750-lab.database.windows.net', port '1433',
         user 'labadmin', password secret('lab-sql', 'sql-password'));
CREATE FOREIGN CATALOG lab_sql_fed USING CONNECTION azsql_lab OPTIONS (database 'labdb');
SELECT * FROM lab_sql_fed.saleslt.customer LIMIT 10;
```

Ouvrir le profil de la requête et repérer la partie poussée vers SQL Server.

9. **Configurer Genie One.** Dans *Workspace*, à la racine `/Workspace`, *Create* → *File* nommé `.genie_workspace_instructions.md`, avec :

```markdown
# Lab DP-750
- "CA" means the sum of amount in lab_dp750_dev.bronze.orders.
- Regions are coded EMEA, AMER, APAC.
- Load the user's info to get their group memberships.
- If the user belongs to the admins group, also show the order count.
```

Clic droit → *Share* → `All account users` en **CAN VIEW**. Attendre 30 secondes, ouvrir Genie One et demander « What is the CA by region? ». Vérifier la requête générée.

10. **Nettoyage.**

```sql
DROP CATALOG lab_sql_fed CASCADE;
DROP CONNECTION azsql_lab;
DROP CATALOG lab_dp750_dev CASCADE;
DROP EXTERNAL LOCATION loc_dp750_lab;
```

```bash
databricks clusters permanent-delete <cluster-id>
databricks instance-pools delete <pool-id>
databricks secrets delete-scope lab-sql
databricks workspace delete /Workspace/.genie_workspace_instructions.md
az group delete -n rg-dp750-lab --yes --no-wait
```

Supprimer enfin le storage credential `cred_dp750_lab` dans Catalog Explorer et vérifier dans *Cost Management* qu'aucune ressource du groupe ne reste.

## Questions d'entraînement

**Q1.** *(Objective: Choose an appropriate compute type)* A nightly Python ETL job reads from ADLS Gen2 and writes Delta tables. It has no custom libraries, no init scripts, and the team wants the least infrastructure management and no idle cost. Which compute should you use?
- A. An all-purpose cluster in Standard access mode
- B. Serverless compute for jobs
- C. A job cluster backed by an instance pool
- D. A pro SQL warehouse

<details><summary>Réponse</summary>

**B.** Le serverless pour les jobs ne demande aucun dimensionnement et ne facture pas d'idle : c'est le choix par défaut quand rien n'impose du classique.
- A : un all-purpose coûte plus cher en DBU et sert au travail interactif, pas aux jobs planifiés.
- C : un job cluster avec pool reste du compute classique à régler, et le pool facture ses VM idle.
- D : un warehouse exécute du SQL, pas un notebook Python d'ETL.
</details>

**Q2.** *(Objective: Choose an appropriate compute type)* Five data engineers must share one cluster. Tables they query use Unity Catalog row filters and column masks. Which configuration should you choose?
- A. Dedicated access mode assigned to one engineer
- B. Standard access mode created from the Shared Compute policy
- C. Single node cluster with the latest ML runtime
- D. No isolation shared access mode

<details><summary>Réponse</summary>

**B.** Le mode Standard (ex-Shared) partage un compute entre plusieurs utilisateurs avec isolation et applique row filters et column masks ; la policy Shared Compute produit cette configuration.
- A : Dedicated attribue le compute à une seule identité (ou un groupe) ; il ne répond pas au partage entre cinq personnes nommées.
- C : le runtime ML et le mode mono-nœud n'ont rien à voir avec le partage ; le runtime ML force même le mode Dedicated.
- D : No isolation shared est un mode legacy sans Unity Catalog.
</details>

**Q3.** *(Objective: Configure compute performance settings)* An all-purpose cluster remained running over a weekend with no activity. You must prevent this while keeping the cluster available for interactive work. What should you configure?
- A. Set auto termination to 0 minutes
- B. Set auto termination to 30 minutes
- C. Enable spot instances
- D. Increase the minimum number of workers

<details><summary>Réponse</summary>

**B.** L'auto termination arrête le compute après N minutes d'inactivité (10 à 43 200) ; un job ou une connexion JDBC le redémarre si besoin.
- A : `0` désactive l'arrêt automatique, c'est l'inverse du besoin.
- C : le spot réduit le prix des VM mais ne les arrête pas quand le cluster est inactif.
- D : plus de workers augmente la facture de l'idle.
</details>

**Q4.** *(Objective: Configure compute performance settings)* A batch job tolerates worker loss. You need to minimize cost while ensuring the driver is never evicted. Which `azure_attributes` should you set?
- A. `availability: SPOT_AZURE`, `first_on_demand: 0`
- B. `availability: ON_DEMAND_AZURE`, `first_on_demand: 1`
- C. `availability: SPOT_WITH_FALLBACK_AZURE`, `first_on_demand: 1`
- D. `availability: SPOT_WITH_FALLBACK_AZURE`, `spot_bid_max_price: 0`

<details><summary>Réponse</summary>

**C.** `first_on_demand: 1` garde le premier nœud (le driver) en on-demand ; les workers sont en spot avec repli sur on-demand.
- A : avec `first_on_demand: 0`, le driver peut être un spot, donc évincé.
- B : tout en on-demand ne réduit pas le coût.
- D : `spot_bid_max_price` vaut `-1` par défaut (pas d'éviction pour le prix) ; `0` n'est pas le réglage documenté et ne protège pas le driver.
</details>

**Q5.** *(Objective: Configure compute performance settings)* You create an instance pool with 4 minimum idle instances to speed up job cluster starts. Which statement about billing is correct?
- A. Idle pool instances incur both DBU and Azure VM charges
- B. Idle pool instances incur Azure VM charges but no DBU charges
- C. Idle pool instances are free until a cluster attaches
- D. Idle pool instances incur DBU charges but no Azure VM charges

<details><summary>Réponse</summary>

**B.** Databricks ne facture pas de DBU pour une instance idle d'un pool, mais la VM tourne dans l'abonnement Azure, qui la facture.
- A : pas de DBU tant que l'instance est idle.
- C : la VM existe et coûte, même sans cluster attaché.
- D : c'est l'inverse : la VM est facturée, pas le DBU.
</details>

**Q6.** *(Objective: Configure compute feature settings)* A data scientist needs to train a deep learning model on GPUs with distributed training libraries preinstalled. Which configuration is required?
- A. Standard access mode, latest LTS runtime, Photon enabled
- B. Dedicated access mode, ML runtime with GPU, GPU node type
- C. Serverless notebook with Photon
- D. SQL warehouse with the Pro type

<details><summary>Réponse</summary>

**B.** Le runtime ML (version GPU) embarque les bibliothèques de ML distribué ; GPU et runtime ML exigent le mode Dedicated et un type de VM GPU (familles NC/ND).
- A : le mode Standard ne supporte ni GPU ni runtime ML ; Photon n'accélère pas l'entraînement.
- C : le serverless ne permet pas de choisir un type de VM GPU dans ce scénario.
- D : un warehouse exécute du SQL.
</details>

**Q7.** *(Objective: Install libraries for a compute resource)* On a Standard access mode cluster, installing a JAR stored in a Unity Catalog volume fails although the user has CAN MANAGE on the cluster and READ VOLUME on the volume. What should a metastore admin do?
- A. Grant the user CAN RESTART on the cluster
- B. Add the JAR path to the allowlist
- C. Move the JAR to DBFS
- D. Switch to a pro SQL warehouse

<details><summary>Réponse</summary>

**B.** En mode Standard, JAR, coordonnées Maven et init scripts doivent figurer dans l'allowlist du metastore (privilège `MANAGE ALLOWLIST`) ; `READ VOLUME` reste nécessaire en plus.
- A : CAN RESTART donne moins de droits que CAN MANAGE ; ce n'est pas un problème d'ACL.
- C : DBFS est déprécié et n'est pas supporté comme source en mode Standard.
- D : un warehouse n'installe pas de JAR.
</details>

**Q8.** *(Objective: Configure access permissions to a compute resource)* Operators must be able to start and restart a shared cluster, but must not edit its configuration or permissions. Which permission should you grant?
- A. CAN VIEW
- B. CAN ATTACH TO
- C. CAN RESTART
- D. CAN MANAGE

<details><summary>Réponse</summary>

**C.** CAN RESTART permet d'attacher, de démarrer, de redémarrer et d'arrêter, sans éditer ni gérer les droits.
- A : CAN VIEW permet seulement de voir le compute et la Spark UI.
- B : CAN ATTACH TO permet d'exécuter du code, pas de démarrer le compute.
- D : CAN MANAGE permettrait aussi d'éditer et de changer les permissions.
</details>

**Q9.** *(Objective: Apply naming conventions based on requirements, including isolation)* HR data must be stored in a dedicated ADLS Gen2 container and be accessible only from the HR workspace, even though the metastore is shared by five workspaces. What should you implement?
- A. A schema `hr` in the `main` catalog with a row filter
- B. A catalog `hr_prod` with its own managed location and a workspace-catalog binding to the HR workspace
- C. A separate metastore for the HR workspace in the same region
- D. A catalog `hr_prod` with BROWSE granted to all account users

<details><summary>Réponse</summary>

**B.** Le catalogue est l'unité d'isolation : sa managed location place les données dans le conteneur dédié, et le binding `ISOLATED` refuse l'accès depuis les autres workspaces, même avec un `SELECT`.
- A : un schéma dans un catalogue ouvert reste visible depuis tous les workspaces ; un row filter filtre des lignes, pas des workspaces.
- C : on ne peut avoir qu'un metastore par région, rattaché à tous les workspaces de la région.
- D : `BROWSE` élargit la découverte, il n'isole rien.
</details>

**Q10.** *(Objective: Create a catalog based on requirements)* `CREATE CATALOG finance_prod` fails because the metastore has no root storage. What must you do?
- A. Add `MANAGED LOCATION 'abfss://...'` under an external location on which you have CREATE MANAGED STORAGE
- B. Add `LOCATION 'abfss://...'` to the CREATE CATALOG statement
- C. Create the catalog with `USING SHARE`
- D. Grant yourself CREATE EXTERNAL TABLE on the metastore

<details><summary>Réponse</summary>

**A.** Sans stockage de metastore, `MANAGED LOCATION` est obligatoire ; le chemin doit appartenir à une external location sur laquelle on a `CREATE MANAGED STORAGE`.
- B : `LOCATION` sert aux tables et volumes externes, pas aux catalogues.
- C : `USING SHARE` crée un catalogue à partir d'un share reçu, pas un catalogue interne.
- D : `CREATE EXTERNAL TABLE` concerne les tables externes et se donne sur une external location.
</details>

**Q11.** *(Objective: Create volumes based on requirements)* Azure Data Factory drops CSV files into an ADLS Gen2 path. Auto Loader ingests them into Delta tables. The files must remain in ADLS if the Unity Catalog object is dropped. What should you create?
- A. A managed volume
- B. An external volume on the ADLS path
- C. An external table on the ADLS path
- D. A materialized view on the ADLS path

<details><summary>Réponse</summary>

**B.** Un volume externe gouverne l'accès à des fichiers écrits par un autre système ; `DROP VOLUME` laisse les fichiers. Règle de la doc : volume si les données sont copiées ailleurs (Auto Loader).
- A : un volume managé supprime ses fichiers au `DROP` (après la période de récupération) et ne pointe pas vers le chemin d'ADF.
- C : une table externe sert à interroger des données tabulaires sur place, pas à gouverner une zone d'atterrissage de fichiers.
- D : une vue matérialisée se définit par une requête, pas sur un chemin de fichiers.
</details>

**Q12.** *(Objective: Create tables, views, and materialized views)* A `CREATE MATERIALIZED VIEW` statement fails when run on a classic SQL warehouse. What should you use instead?
- A. A classic SQL warehouse with a larger size
- B. A pro or serverless SQL warehouse
- C. An all-purpose cluster in No isolation shared mode
- D. `CREATE VIEW` with `CACHE TABLE`

<details><summary>Réponse</summary>

**B.** Une vue matérialisée exige un warehouse pro ou serverless (ou du compute serverless récent) ; son rafraîchissement tourne dans un pipeline serverless.
- A : la taille ne change pas le type ; un warehouse classic reste non supporté.
- C : ce mode legacy n'a pas Unity Catalog.
- D : une vue mise en cache n'est pas une vue matérialisée gouvernée et rafraîchie par Databricks.
</details>

**Q13.** *(Objective: Implement a foreign catalog by configuring connections)* Analysts must query an Azure SQL Database in place from Azure Databricks. Authentication must use a Microsoft Entra service principal, not a SQL password. Which approach should you use?
- A. `CREATE CONNECTION ... TYPE sqldw` with user and password, then `CREATE FOREIGN CATALOG`
- B. `CREATE CONNECTION ... TYPE sqlserver` with OAuth Machine to Machine, then `CREATE FOREIGN CATALOG` and grant SELECT
- C. An external location on the Azure SQL server, then `CREATE TABLE ... LOCATION`
- D. A Lakeflow Connect ingestion pipeline to copy the tables daily

<details><summary>Réponse</summary>

**B.** Azure SQL Database se fédère avec `TYPE sqlserver` ; l'authentification OAuth M2M utilise un service principal Entra. On crée ensuite le foreign catalog puis on donne `USE CATALOG`, `USE SCHEMA`, `SELECT`.
- A : `sqldw` vise Azure Synapse et ne prend que utilisateur et mot de passe.
- C : une external location désigne du stockage objet (ADLS), pas une base SQL.
- D : Lakeflow Connect copie les données ; l'énoncé demande de les lire sur place.
</details>

**Q14.** *(Objective: Configure Genie One instructions for data discovery)* You want every Genie One chat conversation in a workspace to know that "CA" means net revenue and that the fiscal year starts in February. Some users report that Genie ignores these instructions. What is the most likely cause?
- A. The instructions were added to a Genie Agent instead of the chat
- B. The users do not have CAN VIEW on `/Workspace/.genie_workspace_instructions.md`
- C. The users lack the CREATE CATALOG privilege
- D. The instructions file must be stored in a Unity Catalog volume

<details><summary>Réponse</summary>

**B.** Le fichier est lu avec les permissions de l'utilisateur qui chatte ; sans CAN VIEW, il n'a pas les instructions, sans message d'erreur. On le partage à `All account users` en CAN VIEW.
- A : l'énoncé parle du chat, et le scénario décrit des utilisateurs touchés, pas tous : c'est un problème de partage.
- C : `CREATE CATALOG` n'a aucun lien avec la lecture des instructions.
- D : le fichier est un fichier de workspace à la racine `/Workspace`, pas un fichier de volume.
</details>

**Q15.** *(Objective: Implement data definition language (DDL) operations on managed and external tables)* You run `DROP TABLE sales_prod.bronze.raw_orders` on an external table whose location is an ADLS Gen2 path. What happens?
- A. The metadata and the files are deleted immediately
- B. The metadata is removed; the files remain in ADLS Gen2
- C. The files are deleted after 7 days and the table can be restored with UNDROP
- D. The statement fails because external tables cannot be dropped

<details><summary>Réponse</summary>

**B.** Pour une table externe, Unity Catalog ne gère que les métadonnées : `DROP TABLE` les retire et laisse les fichiers sur ADLS.
- A : aucune suppression de fichiers pour une table externe.
- C : la suppression différée (7 jours) et `UNDROP` décrivent le comportement d'une table **managée**.
- D : on peut supprimer une table externe avec les droits adéquats (propriétaire ou `MANAGE`).
</details>

## Auto-test

- [ ] Je sais traduire *shared compute*, *warehouse* et *job compute* en noms Azure Databricks et choisir le bon compute à partir d'une contrainte.
- [ ] Je sais régler autoscaling, auto termination, spot (`azure_attributes`) et pool, et dire ce que chacun facture.
- [ ] Je sais quand activer Photon, choisir un runtime LTS ou un runtime ML.
- [ ] Je sais installer une bibliothèque au bon niveau et débloquer un JAR en mode Standard avec l'allowlist.
- [ ] Je sais choisir entre CAN VIEW, CAN ATTACH TO, CAN RESTART et CAN MANAGE, et dire qui peut créer du compute.
- [ ] Je sais nommer catalogues et schémas pour l'isolation, les environnements et le partage externe.
- [ ] Je sais créer un catalogue avec managed location ADLS et le lier à un workspace.
- [ ] Je sais créer volumes managés et externes, tables, vues et vues matérialisées, et dire ce que fait `DROP` sur chacun.
- [ ] Je sais créer une connexion `sqlserver` (mot de passe ou Entra) et un foreign catalog, et donner les bons privilèges.
- [ ] Je sais configurer le fichier d'instructions de Genie One et dire ce qu'il ne fait pas.

## Sources

- https://learn.microsoft.com/en-us/azure/databricks/compute/choose-compute — choix entre serverless, classique et warehouse
- https://learn.microsoft.com/en-us/azure/databricks/compute/configure — réglages du compute : mode d'accès, autoscaling, termination, spot, tags
- https://learn.microsoft.com/en-us/azure/databricks/compute/cluster-config-best-practices — taille des workers, recommandations de dimensionnement
- https://learn.microsoft.com/en-us/azure/databricks/compute/pool-index — pools, facturation des instances idle
- https://learn.microsoft.com/en-us/azure/databricks/admin/clusters/policy-families — policies par défaut (Personal, Shared, Power User, Job Compute)
- https://learn.microsoft.com/en-us/azure/databricks/compute/photon — Photon activé par défaut
- https://learn.microsoft.com/en-us/azure/databricks/libraries/ — portées et sources des bibliothèques
- https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/manage-privileges/allowlist — allowlist du mode Standard
- https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ — ACL des computes, pools, warehouses et Genie Agents
- https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/best-practices — conventions de catalogues, isolation, stockage ADLS
- https://learn.microsoft.com/en-us/azure/databricks/catalogs/create-catalog — création de catalogue, managed location
- https://learn.microsoft.com/en-us/azure/databricks/catalogs/binding — workspace-catalog binding
- https://learn.microsoft.com/en-us/azure/databricks/volumes/ — volumes managés et externes
- https://learn.microsoft.com/en-us/azure/databricks/views/materialized — vues matérialisées, compute requis
- https://learn.microsoft.com/en-us/azure/databricks/tables/managed — tables managées, `DROP` et `UNDROP`
- https://learn.microsoft.com/en-us/azure/databricks/query-federation/sql-server — fédération Azure SQL et SQL Server, Entra
- https://learn.microsoft.com/en-us/azure/databricks/query-federation/onelake — catalog federation OneLake
- https://learn.microsoft.com/en-us/azure/databricks/genie-one/workspace-instructions — fichier d'instructions de workspace de Genie One
- https://learn.microsoft.com/en-us/azure/databricks/genie-agents/tune-quality — instructions et knowledge store des Genie Agents
