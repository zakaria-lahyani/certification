# Unity Catalog — Databricks DE Associate
> Fiche détaillée du sujet « Unity Catalog » de la mind map de [01 — Platform](../01-platform.md). Section(s) du guide officiel : Section 1 « Databricks Intelligence Platform » (6 %), objectif « composants clés : architecture, Delta Lake, Unity Catalog » (la sécurité fine — GRANT, row filters, masks — est en Section 7, voir [fiche 07](../07-governance-security.md)).

## L'essentiel en 5 lignes
- **Principe** : UC gouverne toutes les données du compte en un seul endroit : un metastore par région, des noms à 3 niveaux `catalog.schema.objet`.
- Table **managée** (défaut, recommandé) : UC gère les fichiers ; `DROP` les supprime après **7 jours**, récupérables par `UNDROP`.
- Table **external** : `LOCATION` dans une external location ; `DROP` supprime seulement les métadonnées, les fichiers restent.
- **Managed storage location** : le niveau le plus bas l'emporte, schema > catalog > metastore ; Databricks recommande le niveau catalog.
- **Volumes** gouvernent les fichiers (`/Volumes/cat/sch/vol/…`) ; lignage, audit et system tables sont fournis automatiquement.

## Le namespace catalog.schema.objet
### Hiérarchie des securables
```
Metastore (1 par région, niveau compte)
├── Catalog                         ← 1er niveau du namespace, unité d'isolation recommandée
│   └── Schema (= database)         ← 2e niveau, souvent 1 par équipe / domaine
│       ├── Table (managed / external / foreign), View, Materialized view,
│       │   Streaming table, Metric view
│       ├── Volume (managed / external)
│       └── Function (UDF, procédure), Model (MLflow)
└── Objets non-données directement sous le metastore :
    Storage credential · External location · Service credential · Connection ·
    Share · Recipient · Provider · Clean room · External metadata
```

| Objet | Rôle |
|---|---|
| **Storage credential** | Authentification vers le stockage cloud (rôle IAM AWS, managed identity Azure, service account GCP) |
| **External location** | **Storage credential + chemin cloud** ; contrôle et audite l'accès à ce chemin |
| **Service credential** | Authentification vers un **service** cloud (pas le stockage) |
| **Connection** | Endpoint + identifiants d'un système externe (Lakehouse Federation, ingestion managée) |
| **Share / Recipient / Provider** | OpenSharing (ex-Delta Sharing) |
| **Clean room** | Collaboration multi-organisations sans exposer les données |
| **Metric view** | Objet lecture seule qui définit des métriques réutilisables, requêté comme une vue |

### Catalogs que l'on voit couramment

| Catalog | Contenu |
|---|---|
| Workspace catalog (`workspace` sur Free Edition) | Créé automatiquement pour un workspace auto-activé UC, schéma `default`, bindé à ce workspace |
| `system` | System tables (lecture seule), géré par Databricks |
| `hive_metastore` | Metastore Hive **legacy** du workspace, hors gouvernance UC |

### Syntaxe de base
```sql
CREATE CATALOG IF NOT EXISTS sales COMMENT 'Données ventes';
CREATE SCHEMA IF NOT EXISTS sales.silver;
USE CATALOG sales;           -- contexte courant
USE SCHEMA silver;           -- ou USE sales.silver
SELECT current_catalog(), current_schema();
SHOW CATALOGS; SHOW SCHEMAS IN sales; SHOW TABLES IN sales.silver;
SELECT * FROM sales.information_schema.tables WHERE table_schema = 'silver';   -- métadonnées SQL standard par catalog
```
```python
spark.sql("USE CATALOG sales")
spark.table("sales.silver.orders")                 # nom à 3 niveaux recommandé dans le code
spark.catalog.setCurrentCatalog("sales")
```
- Un nom à 1 ou 2 niveaux est résolu avec le **catalog / schema courant** ; dans le code de production, toujours qualifier (`catalog.schema.table`).
- `DESCRIBE CATALOG`, `DESCRIBE SCHEMA EXTENDED`, `DESCRIBE TABLE EXTENDED` donnent propriétaire, emplacement, propriétés.

### Privilèges (vue d'ensemble — détail en fiche 07)
- Modèle **hérité vers le bas** : un `GRANT` sur un catalog vaut pour ses schémas et objets, actuels et futurs.
- Pour lire une table il faut **les trois** : `USE CATALOG` sur le catalog, `USE SCHEMA` sur le schéma, `SELECT` sur la table.
- Privilèges fréquents :
  - sur les objets : `SELECT`, `MODIFY` (INSERT/UPDATE/DELETE/MERGE, RESTORE), `CREATE TABLE`, `CREATE SCHEMA`, `CREATE VOLUME`, `READ VOLUME`, `WRITE VOLUME` ;
  - transverses : `BROWSE` (voir les métadonnées et le lignage), `MANAGE`, `ALL PRIVILEGES` ;
  - sur les external locations : `CREATE EXTERNAL TABLE`, `CREATE EXTERNAL VOLUME`, `CREATE MANAGED STORAGE`, `READ FILES`, `WRITE FILES`.
- Le **propriétaire** (owner), les metastore admins et les détenteurs de `MANAGE` peuvent accorder des droits sur un objet.
```sql
GRANT USE CATALOG ON CATALOG sales TO `analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA sales.gold TO `analysts`;   -- SELECT hérité par toutes les tables du schéma
```

## Tables managées : le choix par défaut
- **Définition** : UC gère lecture, écriture, **stockage** et **optimisation** ; les fichiers vivent dans la **managed storage location** du schéma ou du catalog (sous-dossiers hachés `__unitystorage/...`).
- **Type par défaut et recommandé** pour toutes les nouvelles tables ; un `CREATE TABLE` **sans `LOCATION`** crée une table managée.
- **Formats** : **Delta** (défaut) ou **Iceberg** (`USING iceberg`, format v2 par défaut).
- **Création** : nécessite `USE CATALOG`, `USE SCHEMA` et `CREATE TABLE` ; via `CREATE TABLE`, CTAS, `saveAsTable()`, `CREATE TABLE LIKE`, upload de fichier.
- **Fonctionnalités réservées aux managées** : **Predictive Optimization** (activé par défaut sur les comptes récents), **liquid clustering automatique**, cache de métadonnées, catalog commits, transactions multi-instructions, search optimization, suppression automatique des fichiers après `DROP`.
- **Accès par chemin non supporté** (il contournerait UC et peut corrompre la table) : toujours `catalog.schema.table`. Pour une lecture par chemin par un outil tiers : *Compatibility Mode* (copie en lecture seule).

### DROP et UNDROP
- `DROP TABLE` (exige owner ou `MANAGE` + `USE SCHEMA` + `USE CATALOG`) : la table disparaît, ses fichiers sont supprimés par un processus asynchrone **après la période de récupération** (défaut **7 jours**).
- Période réglable : `ALTER CATALOG | ALTER SCHEMA ... RETAIN DROPPED TO ...`, ou `RETAIN DROPPED FOR` à la création ; valeurs **0 heure** (désactive) ou **7 à 30 jours** ; le schéma l'emporte sur le catalog ; ne vaut que pour les tables supprimées après le réglage.
```sql
SHOW TABLES DROPPED IN sales.silver;          -- liste les tables supprimées avec leur ID
UNDROP TABLE sales.silver.orders;             -- récupère la plus récemment supprimée de ce nom
UNDROP TABLE WITH ID '6d6a…-uuid';            -- en cas d'homonymes
UNDROP VOLUME sales.raw.landing;              -- pour un volume
```
- `UNDROP` : DBR **12.2 LTS+** ; marche sur tables **managées et external**, materialized views et streaming tables UC (si leur pipeline existe encore), pas sur les tables temporaires.
- Il récupère privilèges, colonnes et propriétés, mais **pas** les contraintes PK/FK. Si une table du même nom existe, la renommer d'abord.

## Tables external : les fichiers restent
- **Définition** : les fichiers sont dans **ton** stockage cloud, à un chemin choisi (`LOCATION`) **inclus dans une external location** UC. UC gère les **métadonnées** et les droits, pas le cycle de vie, l'emplacement ni l'optimisation des fichiers.
- **Formats** : `DELTA`, `CSV`, `JSON`, `AVRO`, `PARQUET`, `ORC`, `TEXT`.
- **Privilèges** : `CREATE EXTERNAL TABLE` sur l'external location qui couvre le chemin, + `USE CATALOG`, `USE SCHEMA`, `CREATE TABLE`.
```sql
CREATE TABLE sales.bronze.legacy_orders (order_id BIGINT, amount DOUBLE)
LOCATION 's3://corp-landing/legacy/orders';

CREATE TABLE sales.bronze.events USING JSON
LOCATION 's3://corp-landing/events/';
```
```python
(df.write.option("path", "s3://corp-landing/legacy/orders")
   .saveAsTable("sales.bronze.legacy_orders"))      # 'path' => table external
```
- **`DROP TABLE`** : supprime **uniquement les métadonnées** ; les fichiers restent dans le stockage (à supprimer soi-même si besoin). Exige owner ou `MANAGE`.
- **Quand l'utiliser** : format non supporté en managé (CSV, JSON, Avro, Parquet brut), outils non-Databricks qui doivent accéder **directement** aux fichiers, migration depuis Hive metastore, besoins de DR spécifiques. Sinon, managé.
- **Limites** : les droits UC ne s'appliquent pas quand un système externe lit directement les fichiers ; une table = un répertoire unique ; les changements de métadonnées faits hors UC ne sont pas synchronisés → `MSCK REPAIR TABLE <t> SYNC METADATA`.
- Bonne pratique : ne **jamais** créer une table ou un volume external **à la racine** d'une external location (conflits de chemins) ; ne pas donner `READ FILES` / `WRITE FILES` aux utilisateurs finaux.
- Conversion external → managed : `ALTER TABLE cat.sch.t SET MANAGED` (DBR **17.3 LTS+** ou serverless), méthode recommandée par Databricks plutôt qu'un CTAS.

### Storage credential et external location
```sql
-- Créés en général par un admin (UI « automated setup » recommandé)
CREATE EXTERNAL LOCATION corp_landing
  URL 's3://corp-landing/'
  WITH (STORAGE CREDENTIAL corp_s3_role);
GRANT CREATE EXTERNAL TABLE, READ FILES ON EXTERNAL LOCATION corp_landing TO `data_engineers`;
```
- External location = **storage credential + chemin**. Toute managed location de catalog/schéma et toute table/volume external doit se trouver **dans** une external location.
- Databricks recommande les external locations UC plutôt que les **instance profiles** pour accéder à S3 depuis le compute.

## Managed storage : le niveau le plus bas l'emporte

| Niveau | Obligatoire ? | Remarques |
|---|---|---|
| **Metastore** | Non (était requis au début d'UC) | Absent sur les workspaces auto-activés ; bucket dédié, pas celui du DBFS root ; ne doit pas chevaucher une external location |
| **Catalog** | Non | **Recommandé** (isolation logique des données) |
| **Schema** | Non | Surcharge le catalog |

- **Précédence** : pour une table ou un volume managé, UC prend la location du **schéma**, sinon celle du **catalog**, sinon celle du **metastore**.
```sql
CREATE CATALOG finance MANAGED LOCATION 's3://fin';                    -- doit être dans une external location
CREATE SCHEMA finance.payroll MANAGED LOCATION 's3://fin-payroll';
ALTER SCHEMA finance.payroll SET MANAGED LOCATION 's3://fin-payroll-v2'; -- DBR 18.1+ ; n'affecte que les NOUVEAUX objets
```
- Privilège : **`CREATE MANAGED STORAGE`** sur l'external location cible (ajouter une location au niveau metastore = account admin).
- Changer la location **ne déplace pas** les objets existants. Chaîne de location ≤ 150 caractères.
- UC crée sous la racine des sous-dossiers hachés : `__unitystorage/catalogs/<id>` ou `__unitystorage/schemas/<id>`.
- Workspace serverless : les managed tables peuvent aller dans le **default storage** géré par Databricks.

## Volumes : gouverner les fichiers
- **Définition** : objet UC (niveau schéma) qui gouverne l'accès à des **fichiers non tabulaires** ou bruts (CSV, JSON, Parquet, images, PDF, audio, JAR/wheel, checkpoints, logs).
- **Chemin** : `/Volumes/<catalog>/<schema>/<volume>/<chemin>/<fichier>` (préfixe `dbfs:/Volumes/...` accepté par Spark).
- **Types** :

| | Managed volume | External volume |
|---|---|---|
| Stockage | Managed storage du schéma | Chemin existant dans une external location |
| Création | `CREATE VOLUME cat.sch.vol` | `CREATE EXTERNAL VOLUME cat.sch.vol LOCATION 's3://…'` |
| Privilège de création | `CREATE VOLUME` sur le schéma | + `CREATE EXTERNAL VOLUME` sur l'external location |
| `DROP VOLUME` | Fichiers supprimés (récupération 7 j par défaut, `UNDROP VOLUME`) | **Fichiers conservés** |
| Accès d'outils externes | Non | Oui, directement sur le stockage |
| Cas d'usage | Espace de fichiers Databricks-only | Zone de dépôt (landing) alimentée par d'autres systèmes |

- **Droits** : `READ VOLUME` (lire/lister), `WRITE VOLUME` (écrire/supprimer des fichiers), + `USE CATALOG` / `USE SCHEMA`.
```sql
CREATE VOLUME IF NOT EXISTS sales.raw.landing COMMENT 'Fichiers déposés';
GRANT READ VOLUME, WRITE VOLUME ON VOLUME sales.raw.landing TO `data_engineers`;
LIST '/Volumes/sales/raw/landing/';
SELECT * FROM read_files('/Volumes/sales/raw/landing/orders/', format => 'csv', header => true);
COPY INTO sales.bronze.orders FROM '/Volumes/sales/raw/landing/orders/' FILEFORMAT = CSV
  FORMAT_OPTIONS ('header' = 'true');
```
```python
dbutils.fs.ls("/Volumes/sales/raw/landing/")
dbutils.fs.put("/Volumes/sales/raw/landing/test.csv", "id,v\n1,a\n", True)
df = spark.read.format("json").load("/Volumes/sales/raw/landing/events/")
(spark.readStream.format("cloudFiles").option("cloudFiles.format", "json")
   .option("cloudFiles.schemaLocation", "/Volumes/sales/raw/checkpoints/events_schema")
   .load("/Volumes/sales/raw/landing/events/"))
```
- **Limites** :
  - on ne **requête pas** un volume comme une table (`SELECT * FROM volume` n'existe pas) ;
  - on ne peut **pas enregistrer des fichiers d'un volume comme table UC** ;
  - compute UC requis (SQL warehouse ou DBR **13.3 LTS+**) ;
  - impossible de lister `/Volumes/<catalog>` ou `/Volumes/<catalog>/<schema>` : il faut le nom du volume ;
  - `dbutils.fs` ne s'exécute pas sur les executors ; `%sh mv` entre volumes ne marche pas (utiliser `dbutils.fs.mv`).
- Remplacent **DBFS root et mounts** (legacy) pour tout stockage de fichiers.

## Lignage, audit et system tables
### Lignage (lineage)
- **Capturé automatiquement** pour les requêtes exécutées sur Databricks (DataFrame Spark, SQL), **agrégé sur tous les workspaces** du metastore, au niveau **table et colonne**.
- Relie aussi notebooks, jobs, pipelines, dashboards, modèles, chemins de fichiers, UDF.
- **Consultation** : Catalog Explorer → table → onglet **Lineage** → *See Lineage Graph* ; ou system tables `system.access.table_lineage` et `system.access.column_lineage` (395 jours glissants).
- **Droits** : `BROWSE` (ou `SELECT`) pour explorer ; sinon les nœuds apparaissent masqués.
- **Non capturé** : objets **renommés**, **RDD**, global temp views, tables `information_schema`, données antérieures au 1ᵉʳ sept. 2024.
- Pas de lignage colonne pour les références par chemin dans Catalog Explorer ni pour les UDF ; jobs lancés par `runs submit` / `spark submit` non reliés au run.
- Prérequis : tables enregistrées dans UC (DBR 11.3 LTS+ pour le streaming entre tables Delta).

### Audit
- `system.access.audit` (Public Preview) : événements d'audit des workspaces de la région (+ événements de compte) — qui a fait quoi, quand, sur quel objet (`GRANT`, accès aux tables, connexions…). Rétention **395 jours**.
```sql
SELECT event_time, user_identity.email, service_name, action_name, request_params
FROM system.access.audit
WHERE action_name IN ('getTable', 'updatePermissions') AND event_date >= current_date() - 7;
```
Les valeurs de `action_name` dépendent du service : les chercher dans la référence des événements d'audit.

### System tables

| Table | Contenu | Rétention |
|---|---|---|
| `system.access.audit` | Journaux d'audit | 395 j |
| `system.access.table_lineage` / `column_lineage` | Lignage | 395 j |
| `system.billing.usage` | Consommation facturable (DBU…) | Indéfinie |
| `system.billing.list_prices` | Historique des prix catalogue par SKU | Indéfinie |
| `system.lakeflow.jobs`, `job_run_timeline`, `job_task_run_timeline` | Jobs et runs | 395 j |
| `system.lakeflow.pipelines`, `pipeline_events` | Lakeflow pipelines | Indéfinie / 395 j |
| `system.compute.clusters`, `warehouses`, `warehouse_events`, `node_timeline` | Compute | Indéfinie / 395 j |
| `system.query.history` | Requêtes sur SQL warehouses et serverless | 395 j |
| `system.storage.predictive_optimization_operations_history` | Opérations de Predictive Optimization | — |

- Lecture seule, dans le catalog **`system`** ; couvrent **tout le compte** mais se lisent depuis un workspace UC.
- **Accès** : les account admins par défaut ; ils accordent `USE CATALOG`, `USE SCHEMA`, `SELECT` aux autres. Les vues `*_by_principal` (ex. `system.billing_by_principal.usage`) sont ouvertes à tous et filtrent les lignes.
- **Gratuit** à la consultation (on paie le compute de la requête) ; rétention gratuite 395 jours, réglable de 30 à 3 650 jours par un account admin.
- Tables **régionales** (workspaces de la région du metastore) vs **globales** (billing : tout le compte).

## Tableaux de comparaison et de décision
### Managed vs external

| | **Managed** (défaut) | **External** |
|---|---|---|
| Emplacement | Managed location (schema > catalog > metastore) | `LOCATION` dans une external location |
| Formats | Delta, Iceberg | Delta, CSV, JSON, Avro, Parquet, ORC, Text |
| `DROP TABLE` | Fichiers supprimés après 7 j (UNDROP possible) | Métadonnées seules, fichiers gardés |
| Predictive Optimization, auto liquid clustering | Oui | Non |
| Accès par chemin | Non | Oui (déconseillé pour les changements de métadonnées) |
| Recommandé pour | Toutes les nouvelles tables | Formats non Delta/Iceberg, accès direct d'outils tiers, migration |

### Table vs volume vs vue

| Besoin | Objet |
|---|---|
| Données tabulaires requêtables en SQL | Table |
| Fichiers bruts, images, PDF, librairies, checkpoints | Volume |
| Fichiers déposés par un système externe dans ton bucket | External volume |
| Exposer un sous-ensemble filtré sans copier | Vue (ou dynamic view) |
| Pré-agrégat rafraîchi automatiquement | Materialized view |

### Où un objet managé atterrit-il ?

| Location schema | Location catalog | Location metastore | Résultat |
|---|---|---|---|
| ✅ | ✅ | ✅ | Schema |
| — | ✅ | ✅ | Catalog |
| — | — | ✅ | Metastore |
| — | — | — | Workspace serverless : default storage géré par Databricks |

## Pièges d'examen
- « `DROP TABLE` sur une external supprime les données » → **faux**, métadonnées seulement.
- « `DROP TABLE` sur une managée supprime les fichiers immédiatement et définitivement » → non : après **7 jours**, `UNDROP` possible avant.
- « La location du catalog l'emporte sur celle du schéma » → non : **le plus bas gagne** (schema).
- « Le niveau metastore est obligatoire » → plus maintenant (absent des workspaces auto-activés).
- `SELECT * FROM` un volume → impossible ; `read_files`, `spark.read`, `COPY INTO`, Auto Loader.
- Stocker de nouveaux fichiers dans le **DBFS root** ou un **mount** → legacy ; volume UC.
- Accéder à une table managée **par chemin** → non supporté.
- Avoir `SELECT` sur la table mais pas `USE SCHEMA` / `USE CATALOG` → la lecture échoue.
- « Le lignage se configure à la main » → automatique ; il ne suit pas les objets renommés ni les RDD.
- « Les system tables sont visibles par tous » → account admins par défaut, accès à accorder (sauf vues `*_by_principal`).
- « Le metastore est l'unité d'isolation » → c'est le **catalog** (avec workspace binding).

## Questions flash
1. Trois privilèges minimum pour lire `sales.gold.kpi` ?
<details><summary>Réponse</summary>

`USE CATALOG` sur `sales`, `USE SCHEMA` sur `sales.gold`, `SELECT` sur la table (ou sur un parent, hérité).
</details>

2. Que crée `CREATE TABLE t (id INT)` sans `LOCATION`, dans quel format ?
<details><summary>Réponse</summary>

Une table managée Delta, dans la managed location du schéma / catalog / metastore.
</details>

3. Une table managée supprimée par erreur il y a 3 jours : que faire ?
<details><summary>Réponse</summary>

`UNDROP TABLE cat.sch.t` (ou `UNDROP TABLE WITH ID` après `SHOW TABLES DROPPED`) ; période de récupération de 7 jours par défaut.
</details>

4. Quel privilège faut-il sur l'external location pour créer un catalog avec `MANAGED LOCATION` ?
<details><summary>Réponse</summary>

`CREATE MANAGED STORAGE`.
</details>

5. On change la managed location d'un schéma : les tables existantes bougent-elles ?
<details><summary>Réponse</summary>

Non, seuls les nouveaux objets managés utilisent la nouvelle location.
</details>

6. Différence de `DROP VOLUME` entre volume managé et external ?
<details><summary>Réponse</summary>

Managé : fichiers supprimés (récupérables 7 jours) ; external : fichiers conservés dans le stockage.
</details>

7. Quels privilèges pour lire et écrire des fichiers dans un volume ?
<details><summary>Réponse</summary>

`READ VOLUME` et `WRITE VOLUME` (plus `USE CATALOG` / `USE SCHEMA`).
</details>

8. Où voir quelles tables alimentent `gold.revenue` et quels dashboards la lisent ?
<details><summary>Réponse</summary>

Onglet Lineage du Catalog Explorer (ou `system.access.table_lineage`).
</details>

9. Quelle system table pour savoir qui a modifié les droits d'une table ?
<details><summary>Réponse</summary>

`system.access.audit`.
</details>

10. Un outil BI externe doit lire directement des fichiers Parquet déjà présents dans S3 : managed ou external ?
<details><summary>Réponse</summary>

External (format Parquet et accès direct aux fichiers par un outil non-Databricks).
</details>

## Points non confirmés
- Créer un objet managé alors qu'aucune managed location n'existe (ni schema, ni catalog, ni metastore) sur un workspace classique devrait échouer : la page *managed storage* ne décrit pas ce cas.
- Un catalog `samples` (jeux de données d'exemple) apparaît dans beaucoup de workspaces ; sa présence n'est pas documentée sur la page *catalogs*.

## Sources
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/ — UC, metastore, activation automatique
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/securable-objects — hiérarchie et rôle des securables
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/best-practices — catalog = unité d'isolation, managed recommandé, external locations, volumes
- https://docs.databricks.com/aws/en/tables/managed — tables managées, DROP 7 jours, RETAIN DROPPED, fonctionnalités exclusives, accès par chemin
- https://docs.databricks.com/aws/en/tables/external — tables external, formats, privilèges, DROP, MSCK REPAIR
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-undrop-table — UNDROP, SHOW TABLES DROPPED, privilèges, DBR 12.2
- https://docs.databricks.com/aws/en/tables/convert-external-managed — `ALTER TABLE ... SET MANAGED`, DBR 17.3 LTS+ ou serverless
- https://docs.databricks.com/aws/en/connect/unity-catalog/cloud-storage/managed-storage — managed locations, précédence, CREATE MANAGED STORAGE, ALTER ... SET MANAGED LOCATION
- https://docs.databricks.com/aws/en/volumes/ — volumes managés / external, chemin, limites, DROP
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-lineage — lignage, droits, limites
- https://docs.databricks.com/aws/en/admin/system-tables/ — liste des system tables, accès, rétention, coût
- https://docs.databricks.com/aws/en/catalogs/binding — workspace binding des catalogs
