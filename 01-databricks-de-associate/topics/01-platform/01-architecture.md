# Architecture — Databricks DE Associate
> Fiche détaillée du sujet « Architecture » de la mind map de [01 — Platform](../01-platform.md). Section(s) du guide officiel : Section 1 « Databricks Intelligence Platform » (6 %), objectif « composants clés : architecture, Delta Lake, Unity Catalog ».

## L'essentiel en 5 lignes
- **Principe** : Databricks sépare qui pilote (control plane, chez Databricks), qui calcule (compute plane) et où dorment les données (ton stockage).
- **Account** ⊃ workspaces ; chaque workspace est rattaché à **un** metastore UC, et il n'y a qu'**un metastore par région**.
- **Compute classique** = VMs dans **ton** compte cloud ; **serverless** = dans le **compte Databricks**, même région que le workspace.
- Les **données** restent dans ton stockage objet ou, pour un workspace serverless, dans le **default storage** géré par Databricks.
- **Médaillon** : Bronze brut et rejouable → Silver validé et dédoublonné → Gold agrégé pour la BI. Bonne pratique, pas obligation.

## Vocabulaire et anciens noms
L'examen (guide d'août 2026) parle de *Databricks Intelligence Platform* ; la doc (page *Product name changes*) emploie désormais **Data + AI Platform**. Les deux désignent la même chose.

| Ancien nom (peut apparaître dans les questions) | Nom actuel |
|---|---|
| Data Intelligence Platform | **Data + AI Platform** |
| Interactive cluster | **All-purpose compute** |
| Automated cluster / job cluster | **Job compute** |
| SQL endpoint | **SQL warehouse** |
| Delta Live Tables (DLT) / Lakeflow Declarative Pipelines (nom encore utilisé par l'examen) | **Lakeflow pipeline** |
| Workflows / Jobs | **Lakeflow Jobs** |
| Serverless budget policy | **Serverless usage policy** |
| Delta Sharing | **OpenSharing** |
| Delta Engine | **Photon** |
| Shared / Single user (access modes) | **Standard / Dedicated** |

> Règle d'examen : un ancien nom dans une option ne rend pas l'option fausse.

**Lakehouse** = stockage objet ouvert et bon marché + **Delta Lake** (transactions ACID, versions) + **Unity Catalog** (gouvernance) + moteurs de calcul (Spark, Photon, Databricks SQL). Une seule copie des données sert le BI, l'ETL, le streaming et le ML.

## Account et workspaces
### Account
- Construction **la plus haute** pour gérer Databricks dans une organisation.
- Gère : **identités et accès** (utilisateurs, groupes, service principals), **création des workspaces** (dans plusieurs régions), **gestion des metastores UC**, **usage** (facturation, conformité, policies).
- Interface : **account console** (account admins). Les system tables de facturation (`system.billing.usage`) sont **globales** au compte.
- Un account contient **plusieurs workspaces** et **plusieurs metastores** (un par région utilisée).

### Workspace
- Environnement où l'on **exécute** les charges : ingestion, exploration interactive, jobs planifiés, entraînement ML.
- Contient les objets de travail : notebooks, fichiers de workspace, Git folders (ex-Repos), requêtes et dashboards SQL, alertes, jobs, pipelines, définitions de compute.
- Rattaché à **un seul metastore** (celui de sa région). Les données (tables, volumes) ne sont **pas** des objets du workspace : elles appartiennent au metastore UC.
- Deux familles de données internes (doc *high-level architecture*) :

| Type | Exemples |
|---|---|
| **Workspace file system data** | Notebooks, requêtes et dashboards SQL, alertes, Repos, librairies, petits fichiers (Python, YAML) |
| **System data** | Résultats et cache de requêtes SQL, résultats de runs de jobs, révisions de notebooks, plans de requêtes, logs de clusters |

Les deux sont séparées de vos **objets de données** (tables et volumes UC).

### Workspace storage (workspace classique)
- Un **bucket S3** (ou compte de stockage Azure / bucket GCS) avec préfixe, **dans ton compte cloud**, fourni à la création du workspace.
- Contient : les **system data** du workspace, le **workspace catalog** UC par défaut (si UC auto-activé), le **DBFS root** et les mounts (legacy, désactivables).
- ⚠️ « Ne pas supprimer ni modifier le workspace storage » : supprimé, **le workspace est irrécupérable**.

### Default storage (workspace serverless)
- Les **workspaces serverless** utilisent un **default storage** : un emplacement de stockage **entièrement géré par Databricks** pour les system data du workspace **et** les données UC (tables, volumes).
- On peut quand même connecter son propre stockage cloud pour des catalogs/tables.
- Usage facturé : le produit `DEFAULT_STORAGE` apparaît dans `system.billing.usage.billing_origin_product`.

## Le metastore : un par région
- Le **metastore** est le conteneur de gouvernance de plus haut niveau d'Unity Catalog, au **niveau du compte**, **scopé à une région cloud**.
- Namespace à 3 niveaux : `<catalog>.<schema>.<objet>`.
- **Un seul metastore par région** ; un metastore peut être lié à **plusieurs workspaces de la même région** → les droits (`GRANT`) s'appliquent dans tous ces workspaces : même vue des données partout.
- « Les metastores fournissent une isolation **régionale** mais ne sont pas l'unité d'isolation des données par défaut » : l'unité d'isolation recommandée est le **catalog** (avec binding si besoin).
- Partage **entre régions** (ou entre metastores) : **OpenSharing Databricks-to-Databricks**, pas de metastore multi-région.
- **Activation automatique d'UC** : les workspaces créés après le **8 novembre 2023** sont activés UC automatiquement ; un **workspace catalog** est créé avec sa managed location ; il porte en général le **nom du workspace** (`workspace` sur Free Edition).
- Dans ce cas, le metastore n'a **pas** de managed location au niveau metastore.
- **Metastore admin** : rôle optionnel, à attribuer de préférence à un **groupe**.
- **Workspace binding** d'un catalog → isolation dev / prod :
  - par défaut un catalog est `OPEN` : accessible depuis tous les workspaces du metastore ;
  - en mode `ISOLATED`, seuls les workspaces assignés y accèdent, même pour un utilisateur qui a les `GRANT` ; binding possible en **lecture seule** (`BINDING_TYPE_READ_ONLY`) ;
  - le workspace catalog créé automatiquement est bindé **à son seul workspace** ;
  - les external locations, storage credentials et service credentials peuvent aussi être bindés.
- Le **`hive_metastore`** (metastore Hive par workspace) est **legacy** ; il apparaît comme un catalog dans les workspaces qui l'ont encore. Hors UC : pas de lignage ni de gouvernance centralisée.

## Control plane : les services de Databricks
- Contient les **services backend gérés par Databricks**, situé **dans le compte Databricks, pas dans ton compte cloud**.
- On y trouve : la **web application** (UI), les API REST, le **scheduler** de Lakeflow Jobs, la gestion des clusters, les services Unity Catalog (métadonnées, droits, lignage), le stockage des notebooks et des configurations (selon le cloud).
- Parcourir le **Catalog Explorer** (métadonnées) ne demande **aucun compute** : c'est servi par le control plane.
- Le control plane ne stocke **pas** vos données de tables : elles sont dans le stockage objet (votre compte, ou default storage).

## Compute plane classique : dans ton compte cloud
- Les ressources de calcul tournent **dans ton compte cloud** (AWS / Azure / GCP), dans le **réseau virtuel du workspace** (VPC AWS, VNet Azure).
- Y tournent : **all-purpose compute**, **job compute**, **pipelines classiques**, **SQL warehouses classic et pro**.
- Isolation « naturelle » : chaque client a son propre compte cloud.
- **Facturation** : DBU (Databricks) **+** VMs, disques, réseau (fournisseur cloud).
- **Réseau** : nœuds sans IP publique, réseau privé possible → détail dans [Réseau du compute](#réseau-du-compute-approfondissement).
- Quand l'énoncé parle d'**accès réseau privé à des bases internes**, d'**instance précise**, d'**init script** → compute classique (ou SQL warehouse **pro** pour du SQL).

## Compute plane serverless : dans le compte Databricks
- Les ressources tournent **dans une couche du compte Databricks**, **dans la même région** que le workspace (région choisie à la création du workspace).
- Y tournent : **serverless notebooks**, **serverless jobs**, **serverless Lakeflow pipelines**, **SQL warehouses serverless** (et model serving, fonctions IA…).
- Sécurité : **frontière réseau par workspace**, isolation entre clients ; connexion à tes ressources par **NCC** (voir [Réseau du compute](#réseau-du-compute-approfondissement)).
- **Facturation** : DBU seulement — le prix du DBU serverless **inclut l'infrastructure** (pas de facture VM).
- Prérequis : workspace **Unity Catalog** ; le serverless est disponible par défaut dans la plupart des workspaces (pas d'activation nécessaire), sous réserve de la région.
- **Versionless** : Databricks met à jour le runtime serverless automatiquement.

## Réseau du compute (approfondissement)
### Compute classique
- **Secure cluster connectivity (SCC)** : activée **par défaut** pour tous les nouveaux workspaces. Les nœuds n'ont **pas d'IP publique** et aucun port entrant n'est ouvert.
- Les clusters ouvrent un tunnel **sortant** chiffré HTTPS (port 443) vers un **relay SCC** du control plane.
- **Customer-managed VPC** (« bring your own VPC ») : choisi **uniquement à la création** du workspace. Sinon Databricks crée et gère le VPC.
- Durcissement possible : AWS **PrivateLink** (Azure Private Link) entre control plane et compute classique.

### Compute serverless
- Le serverless tourne dans une **frontière réseau par workspace**, avec plusieurs couches d'isolation **entre clients** et des contrôles réseau **entre clusters d'un même client**.
- Pas d'IP publique non plus, mais il n'utilise pas le relay SCC.
- **Network Connectivity Configurations (NCC)** : objets **account-level, régionaux**, attachables à **plusieurs workspaces de la même région**. Ils gèrent les **private endpoints** (connectivité privée vers tes ressources) et le pare-feu serverless.
- Le contrôle de sortie (egress) se fait via des **network policies**.

## Où sont les données ? DBFS, volumes, workspace files

| Emplacement | Statut | Usage |
|---|---|---|
| Stockage objet client (S3 / ADLS / GCS) via external locations | Recommandé | Managed storage UC, tables external, volumes external |
| Default storage | Workspaces serverless | Géré par Databricks |
| **Volumes UC** `/Volumes/<cat>/<schema>/<vol>/…` | **Recommandé** pour les fichiers | CSV, JSON, images, PDF, checkpoints, librairies |
| **Workspace files** | Recommandé | Code, petits fichiers de config, librairies de projet |
| **DBFS root** `dbfs:/…` et **mounts** `/mnt/…` | **Legacy, déconseillés** | Contournent la gouvernance UC |

## Architecture médaillon : bronze, silver, gold
Bonne pratique recommandée (pas une exigence) pour organiser les tables en couches de qualité croissante.

### Bronze (raw)
- **But** : ingestion brute ; conserve l'état d'origine de la source ; **source de vérité** pour rejouer.
- **Utilisateurs** : data engineers, data ops, équipes conformité/audit (pas les analystes).
- **Types** : la doc recommande de stocker la plupart des champs en **`STRING`, `VARIANT` ou binaire** pour se protéger des changements de schéma ; ajouter des **colonnes de métadonnées** (provenance, ex. `_metadata.file_name`, date d'ingestion).
- **Validation minimale**. Données **ajoutées en append incrémental**, tout l'historique est conservé (rejeu, audit).
- **Ingestion recommandée** : streaming (streaming tables, Auto Loader / Structured Streaming). Continu = plus cher et faible latence ; déclenché (triggered) = moins cher ; batch = le moins cher mais latence maximale et architecture amont plus lourde.

### Silver (validated)
- **But** : nettoyage, validation, **dédoublonnage**, normalisation, enrichissement (jointures), gestion des nulls, des données tardives / désordonnées, cast de types, **schema enforcement et evolution**, contrôles qualité (expectations).
- **Utilisateurs** : data engineers, analystes qui ont besoin du détail, data scientists.
- Règle : garder **au moins une représentation validée et non agrégée** de chaque enregistrement.
- Recommandation : **ne pas écrire dans silver directement depuis l'ingestion** ; lire bronze en **streaming** quand la source est append-only ; le batch convient aux petites tables (dimensions).
- Les semi-structurés peuvent rester en `VARIANT`, structs, maps, arrays — ou être aplatis / normalisés en plusieurs tables.

### Gold (enriched)
- **But** : jeux de données **agrégés, orientés métier**, pour dashboards, BI, ML, applications ; souvent filtrés par période ou région.
- **Utilisateurs** : analystes métier, développeurs BI, data scientists, décideurs, équipes opérationnelles.
- **Modélisation** : modèle **dimensionnel** (faits / dimensions, mesures) ; parfois plusieurs gold par domaine (RH, finance…).
- Recommandation : **materialized views** pour les pré-agrégations ; optimiser (requêtes fréquentes). Le gros historique reste en silver.

```sql
-- Exemple d'enchaînement minimal (Lakeflow pipeline SQL)
CREATE OR REFRESH STREAMING TABLE bronze_orders AS
SELECT *, _metadata.file_name AS source_file, current_timestamp() AS ingested_at
FROM STREAM read_files('/Volumes/main/raw/landing/orders/', format => 'json');

CREATE OR REFRESH STREAMING TABLE silver_orders (
  CONSTRAINT valid_id EXPECT (order_id IS NOT NULL) ON VIOLATION DROP ROW
) AS SELECT order_id, customer_id, CAST(amount AS DECIMAL(10,2)) AS amount, order_ts
FROM STREAM bronze_orders;

CREATE OR REFRESH MATERIALIZED VIEW gold_daily_revenue AS
SELECT date(order_ts) AS order_date, sum(amount) AS revenue
FROM silver_orders GROUP BY ALL;
```
> L'exemple illustre le rôle des couches (le dédoublonnage silver se ferait par exemple avec AUTO CDC ou un `dropDuplicates` avec watermark). Détail des pipelines → [fiche 03](../03-transformation-modeling.md).

## Databricks Free Edition, l'environnement des labs (approfondissement)
- **Serverless uniquement** : pas de compute classique custom, pas de GPU ; **1 SQL warehouse 2X-Small** ; **5 tâches de job simultanées** ; **1 pipeline actif par type**.
- **1 workspace + 1 metastore**, pas d'account console ; pas de **R ni Scala** ; pas de connecteurs CDC Lakeflow Connect ; pas de stockage custom ; accès internet sortant limité.
- *Fair usage* : quota dépassé → compute mis en pause jusqu'au lendemain. Usage non commercial, sans SLA.
- Conséquence pour réviser : les parties « compute classique » (access modes, pools, init scripts) ne se pratiquent qu'avec un workspace payant ou d'essai.

## Tableaux de comparaison et de décision
### Account vs workspace vs metastore

| Question | Account | Workspace | Metastore UC |
|---|---|---|---|
| Où crée-t-on les identités ? | ✅ (synchronisées vers les workspaces) | Affectation aux workspaces | — |
| Où crée-t-on un workspace ? | ✅ | — | — |
| Où vivent notebooks et jobs ? | — | ✅ | — |
| Où sont gouvernées tables et volumes ? | — | — | ✅ |
| Cardinalité | 1 par organisation (en général) | N par account | **1 par région**, N workspaces par metastore |

### Classique vs serverless

| Critère | Compute plane classique | Compute plane serverless |
|---|---|---|
| Où tournent les VMs | **Ton** compte cloud (VPC/VNet du workspace) | **Compte Databricks**, même région |
| Qui gère l'infra | Toi (taille, type d'instance, runtime, policies) | Databricks |
| Démarrage | Minutes (moins avec pools) | Secondes (sauf jobs en mode *standard* : 4–6 min) |
| Facture | DBU + VMs cloud | DBU (infra incluse) |
| Réseau vers tes bases | Natif (ton VPC), SCC, PrivateLink | NCC, private endpoints, firewall serverless |
| Personnalisation | Init scripts, Maven, instance, Spark conf | Très limitée |
| Exemples | All-purpose, job compute, warehouse pro/classic | Notebooks, jobs, pipelines, warehouse serverless |

### Couches médaillon

| | Bronze | Silver | Gold |
|---|---|---|---|
| Contenu | Brut, tel que la source | Validé, nettoyé, dédoublonné | Agrégé, métier |
| Validation | Minimale | Expectations, typage, dédoublonnage | Règles métier |
| Écriture | Append incrémental | Streaming depuis bronze (ou MERGE) | Materialized views, agrégats |
| Consommateurs | Data engineers, audit | DE, analystes, data scientists | BI, décideurs, ML |
| Rejouable ? | C'est la base du rejeu | Reconstructible depuis bronze | Reconstructible depuis silver |

## Pièges d'examen
- « Les données sont stockées dans le control plane » → **faux** : stockage objet du client (ou default storage géré).
- « Le serverless tourne dans le compte cloud du client » → **faux** : compte Databricks (même région).
- « Un metastore par workspace » → **faux** : un metastore **par région**, partagé.
- « Pour partager entre deux régions, on attache les deux workspaces au même metastore » → **impossible** ; OpenSharing D2D.
- « Le metastore est l'unité d'isolation dev/prod » → la doc recommande le **catalog** (+ workspace binding).
- Confondre **workspace storage** (bucket système du workspace classique, à ne jamais supprimer) et **managed storage** UC (où vont les tables managées).
- Choisir **DBFS root / mounts** pour stocker de nouveaux fichiers → legacy ; la bonne réponse est **volume UC**.
- « Bronze doit déjà être nettoyé et dédoublonné » → non, c'est silver. « Gold contient le détail ligne à ligne » → non, agrégé/métier.
- « Écrire directement de la source vers silver » → anti-pattern ; garder bronze pour rejouer.
- Anciens noms (*DLT*, *SQL endpoint*, *interactive cluster*, *Data Intelligence Platform*) dans une option : ne pas l'éliminer pour ça.

## Questions flash
1. Quels éléments gère l'account plutôt que le workspace ?
<details><summary>Réponse</summary>

Identités et accès, création des workspaces, metastores UC, usage/facturation (et policies de compte).
</details>

2. Combien de metastores dans une région ? Combien de workspaces par metastore ?
<details><summary>Réponse</summary>

Un seul metastore par région ; il peut être attaché à plusieurs workspaces de cette région.
</details>

3. Où tourne un SQL warehouse **pro** ? Et un SQL warehouse **serverless** ?
<details><summary>Réponse</summary>

Pro : compute plane classique (compte cloud du client). Serverless : compute plane serverless (compte Databricks, même région).
</details>

4. Que contient le workspace storage d'un workspace classique, et pourquoi ne jamais le supprimer ?
<details><summary>Réponse</summary>

System data du workspace, workspace catalog UC par défaut, DBFS root/mounts legacy. Supprimé, le workspace est irrécupérable.
</details>

5. Comment un cluster classique joint-il le control plane avec la secure cluster connectivity ?
<details><summary>Réponse</summary>

Par un tunnel sortant HTTPS (443) vers un relay SCC ; les nœuds n'ont pas d'IP publique et aucun port entrant n'est ouvert.
</details>

6. Quel objet configure la connectivité privée du serverless vers les ressources du client ?
<details><summary>Réponse</summary>

Une Network Connectivity Configuration (NCC), objet account-level et régional, attaché aux workspaces de la région (private endpoints, firewall).
</details>

7. Un catalog doit être invisible depuis le workspace de dev. Que faire ?
<details><summary>Réponse</summary>

Passer le catalog en mode `ISOLATED` (workspace binding) et ne l'assigner qu'au workspace de prod.
</details>

8. Dans quelle couche garde-t-on les champs en `STRING`/`VARIANT` avec la provenance du fichier ?
<details><summary>Réponse</summary>

Bronze : validation minimale, protection contre les changements de schéma, rejouabilité.
</details>

9. Quelle couche pour un dashboard de chiffre d'affaires quotidien, et quel objet recommandé ?
<details><summary>Réponse</summary>

Gold, avec une materialized view qui pré-agrège.
</details>

10. Un workspace créé en 2026 a-t-il UC ? Où vont ses tables managées par défaut ?
<details><summary>Réponse</summary>

Oui, UC est activé automatiquement (workspaces créés après le 8 nov. 2023) ; les tables vont dans la managed location du workspace catalog (schéma `default`), pas au niveau metastore.
</details>

## Sources
- https://docs.databricks.com/aws/en/getting-started/high-level-architecture — account, workspace, metastore, control plane, compute planes, workspace storage, default storage
- https://docs.databricks.com/aws/en/resources/product-name-changes — renommages (Data + AI Platform, Lakeflow pipeline, OpenSharing, usage policy, access modes)
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/best-practices — un metastore par région, catalog = unité d'isolation, metastore admin
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/ — activation automatique d'UC (8 nov. 2023), workspace catalog
- https://docs.databricks.com/aws/en/catalogs/ — workspace catalog créé par défaut, porte en général le nom du workspace
- https://docs.databricks.com/aws/en/catalogs/binding — workspace binding OPEN / ISOLATED, read-only, workspace catalog
- https://docs.databricks.com/aws/en/security/network/classic/secure-cluster-connectivity — SCC, relay, customer-managed VPC
- https://docs.databricks.com/aws/en/security/network/serverless-network-security/ — NCC, private endpoints, network policies
- https://docs.databricks.com/aws/en/compute/serverless/ — serverless : prérequis UC, versionless, géré par Databricks
- https://docs.databricks.com/aws/en/lakehouse/medallion — bronze / silver / gold, types, recommandations
- https://docs.databricks.com/aws/en/admin/system-tables/billing — `DEFAULT_STORAGE` dans `billing_origin_product`
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations — limites Free Edition
