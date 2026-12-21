# 1. Databricks Intelligence Platform — 6 %
> Databricks DE Associate · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [Architecture](01-platform/01-architecture.md) — account / workspace / metastore régional, control plane vs compute planes classique et serverless, médaillon, Free Edition
- [Delta Lake](01-platform/02-delta-lake.md) — delta log, ACID et isolation, time travel / RESTORE, VACUUM 7 jours, OPTIMIZE, schema enforcement et evolution
- [Unity Catalog](01-platform/03-unity-catalog.md) — `catalog.schema.objet`, managed vs external, managed locations, volumes, lignage, audit, system tables
- [Compute](01-platform/04-compute.md) — all-purpose, job compute, serverless et ses limites, SQL warehouses, access modes, Photon, pools
- [Coûts](01-platform/05-couts.md) — DBU à la seconde, classique = DBU + VM, serverless tout compris, auto stop, `system.billing.usage`

## Ce qu'il faut maîtriser

> Vocabulaire : l'examen dit *Databricks Intelligence Platform* ; la doc (page *Product name changes*, déc. 2026) dit désormais **Data + AI Platform**. Autres renommages utiles ici : *Interactive cluster* → **All-purpose compute**, *Automated cluster* → **Job compute**, *SQL endpoint* → **SQL warehouse**, *DLT / Lakeflow Declarative Pipelines* → **Lakeflow pipeline**, *Serverless budget policy* → **Serverless usage policy**, *Delta Sharing* → **OpenSharing**, *Delta Engine* → **Photon**.

### 1.1 Account, workspace, metastore
| Objet | Rôle | À retenir |
|---|---|---|
| **Account** | Niveau le plus haut | Identités, création des workspaces, **metastores UC**, facturation. Contient plusieurs workspaces et metastores |
| **Workspace** | Environnement de travail | Notebooks, jobs, pipelines, compute, SQL editor. Rattaché à **un** metastore |
| **Metastore UC** | Conteneur de gouvernance | **Un seul par région**, partagé par tous les workspaces de cette région → même vue des données |

- UC est activé automatiquement pour les workspaces créés **après le 8 nov. 2023** ; un **workspace catalog** est alors créé (avec son managed storage).
- Partage entre régions : OpenSharing (ex-Delta Sharing) Databricks-to-Databricks, pas un metastore multi-région.
- Un catalog peut être **bindé** à un ou plusieurs workspaces (isolation dev/prod).

### 1.2 Architecture : control plane vs compute plane
| Plan | Où | Contient |
|---|---|---|
| **Control plane** | Compte **Databricks** | Services backend, web app, scheduler Lakeflow Jobs, services UC |
| **Compute plane classique** | **Ton** compte cloud (VPC AWS / VNet Azure) | All-purpose, job compute, pipelines classiques, SQL warehouses **classic** et **pro** |
| **Compute plane serverless** | Compte **Databricks**, même région que le workspace | Serverless notebooks / jobs / pipelines, SQL warehouse **serverless** |
| **Données** | Ton stockage cloud (S3 / ADLS / GCS), ou *default storage* | Fichiers Parquet + `_delta_log`, volumes |

- **Workspace storage** : workspace classique = un bucket/compte de stockage **dans ton compte cloud** (données système, workspace catalog, DBFS legacy) — ne jamais le supprimer, le workspace serait irrécupérable. Workspace serverless = **default storage** entièrement géré par Databricks.
- Isolation : le classique est isolé « naturellement » (ton compte cloud) ; le serverless tourne dans une frontière réseau par workspace, avec isolation entre clients et entre clusters.
- **DBFS root et mounts = legacy, déconseillés** → utiliser **volumes UC** et workspace files.
- Lakehouse = stockage objet ouvert + **Delta Lake** (fiabilité) + **Unity Catalog** (gouvernance) + moteurs (Spark, Photon, Databricks SQL).
- **Médaillon** : Bronze (brut, peu validé, source de vérité pour rejouer) → Silver (validé, nettoyé, dédoublonné, normalisé) → Gold (agrégé, orienté métier, BI/ML).

### 1.3 Delta Lake
- **Format par défaut** de toutes les tables Databricks. Open source, protocole ouvert.
- Fichiers **Parquet** + journal de transactions **`_delta_log`** (commits JSON + checkpoints Parquet). Chaque écriture = **une nouvelle version**.
- **ACID** : commits atomiques, isolation des lecteurs (snapshot), pas de lecture de fichiers à moitié écrits.
- **Schema enforcement** (validation à l'écriture) : une écriture au schéma incompatible est **rejetée**.
- **Schema evolution** (opt-in) :

| Besoin | Syntaxe |
|---|---|
| Ajouter une colonne à la main | `ALTER TABLE t ADD COLUMNS (c STRING)` (nullable) |
| Ajouter les nouvelles colonnes **pour cette écriture** (DataFrame) | `.option("mergeSchema", "true")` |
| MERGE qui ajoute les colonnes source | `MERGE WITH SCHEMA EVOLUTION INTO ...` (`UPDATE SET *` / `INSERT *`) |
| INSERT SQL avec évolution | `INSERT WITH SCHEMA EVOLUTION INTO ...` (DBR 18.1+) |
| Remplacer tout le schéma | `.option("overwriteSchema", "true")` avec un overwrite |
| Renommer / supprimer une colonne sans réécrire | activer le **column mapping** |
| Global session (legacy) | `spark.databricks.delta.schema.autoMerge.enabled` — déconseillé en prod |

- **Time travel et rollback** :
```sql
DESCRIBE HISTORY main.silver.orders;                       -- versions, opération, user, timestamp (ordre antichronologique)
SELECT * FROM main.silver.orders VERSION AS OF 12;
SELECT * FROM main.silver.orders@v12;                      -- syntaxe courte
SELECT * FROM main.silver.orders TIMESTAMP AS OF '2027-01-10';
RESTORE TABLE main.silver.orders TO VERSION AS OF 12;      -- annule un mauvais ingest
```
  - `RESTORE` crée un **nouveau commit** (visible dans l'historique), exige `MODIFY`, et c'est une opération **data-changing** → un stream aval peut retraiter des données (doublons possibles).
- **Rétention** :

| Propriété | Défaut | Rôle |
|---|---|---|
| `delta.logRetentionDuration` | **30 jours** | Durée de l'historique du log |
| `delta.deletedFileRetentionDuration` | **7 jours** | Seuil sous lequel `VACUUM` ne supprime pas les fichiers non référencés |

- **`VACUUM`** supprime les fichiers de données non référencés plus vieux que le seuil → plus de time travel vers ces versions. `VACUUM t DRY RUN` liste sans supprimer ; modes `LITE` (via le log) et `FULL` (défaut, scan du répertoire). La rétention se règle par la propriété de table ; un seuil < 7 jours est bloqué par un safety check. DBR 18.0+ : le time travel au-delà de `deletedFileRetentionDuration` est bloqué.
- **`OPTIMIZE`** : compaction (bin-packing) des petits fichiers, **idempotent**, ne change pas les données. `ZORDER BY` = legacy ; **Liquid Clustering recommandé** pour les nouvelles tables (détail → [fiche 06](06-troubleshooting-optimization.md)).
- **Predictive Optimization** : lance automatiquement `OPTIMIZE`, `VACUUM`, `ANALYZE` sur les **tables managées UC uniquement** ; activé par défaut ; facturé en **serverless jobs SKU**.
- DML complet : `MERGE INTO`, `UPDATE`, `DELETE`.

### 1.4 Unity Catalog (UC)
- Gouvernance centralisée **au niveau du compte** ; namespace à 3 niveaux `catalog.schema.objet`.
```
Metastore (1 par région)
├── Catalog ── Schema ── Table (managed / external / foreign), View, Materialized view,
│                        Streaming table, Metric view, Volume, Function, Model
├── Storage credential · External location · Service credential · Connection
└── Share · Recipient · Provider · Clean room
```
- Privilèges **hérités vers le bas** (catalog → schema → objets). Détail sécurité → [fiche 07](07-governance-security.md).
- Fournit : contrôle d'accès (`GRANT`), **lignage** automatique, **audit**, découverte (tags, commentaires), **system tables** (`system.access.audit`, `system.billing.usage`, `system.billing.list_prices`…).
- **External location** = storage credential + chemin cloud.
- **Volumes** = accès gouverné à des **fichiers** (CSV, JSON, images, PDF…) : `/Volumes/<catalog>/<schema>/<volume>/chemin`. Pas de requête SQL directe sur un volume (on lit les fichiers, ex. `read_files`). Managed ou external.

### 1.5 Managed vs external, managed storage
| | **Managed** (défaut, recommandé) | **External** |
|---|---|---|
| Stockage | Managed storage location UC | Chemin choisi (`LOCATION`), dans une external location |
| Format | Delta (défaut) ou Iceberg | Delta, Parquet, CSV, JSON… |
| `DROP TABLE` | Fichiers supprimés **après 7 jours** ; `UNDROP TABLE` possible pendant ce délai | Métadonnées supprimées, **fichiers conservés** |
| Optimisations auto | Predictive Optimization, liquid clustering auto | Non |
| Accès par chemin | Non supporté (contourne UC) | Possible |

- **Managed storage location** définissable au niveau **metastore**, **catalog** ou **schema** ; **le plus bas l'emporte** : schema > catalog > metastore. Databricks recommande le niveau **catalog**. Le niveau metastore est optionnel (absent sur les workspaces auto-activés).
```sql
CREATE CATALOG sales MANAGED LOCATION 's3://bucket/sales';            -- doit être dans une external location
CREATE SCHEMA sales.raw MANAGED LOCATION 's3://bucket/sales/raw';
```

### 1.6 Les offres de compute
| Compute | Pour quoi | Démarrage | Coût / remarques |
|---|---|---|---|
| **All-purpose (classique)** | Dev interactif, notebooks partagés | Minutes (pools possibles) | Tarif DBU « interactive » le plus élevé ; **auto-termination** (10 à 43 200 min) ; redémarrable |
| **Job compute (classique)** | Production planifiée qui exige du classique | Créé par le run, **non redémarrable** après | Tarif DBU plus bas ; partageable entre tâches **d'un même run** ; scale-down après 40 s (all-purpose 150 s) |
| **Serverless notebooks** | Dev interactif Python/SQL sans infra | Secondes | Défaut pour un nouveau notebook ; timeout d'exécution par défaut **2,5 h** |
| **Serverless jobs** | Jobs (notebook, Python script, wheel, JAR, dbt) | Secondes en *performance-optimized* (défaut) ; **4–6 min en *standard*** | *Standard mode* = moins de DBU ; défaut des tâches compatibles si UC |
| **Serverless pipelines** | Lakeflow pipelines | Secondes | Recommandé pour les nouveaux pipelines ; pas besoin de droit de création de compute |
| **SQL warehouse** | SQL, BI, dashboards, tâches SQL/dbt | Voir tableau ci-dessous | Scaling en **nombre de clusters** (concurrence) ; **auto stop** |

**SQL warehouses**
| Type | Où | Démarrage | Photon | Predictive IO | Intelligent Workload Mgmt | Auto stop défaut / min |
|---|---|---|---|---|---|---|
| **Serverless** | Compte Databricks | **2–6 s** | Oui | Oui | Oui | 10 min / 5 min (UI), 1 min (API) |
| **Pro** | Ton compte cloud | ~4 min | Oui | Oui | Non | 45 min / 10 min |
| **Classic** | Ton compte cloud | ~4 min | Oui | Non | Non | 45 min / 10 min |

- Pro = quand le serverless n'est pas dispo dans la région ou qu'il faut un **réseau custom** (accès à tes bases). Classic = exploration basique, performance « entry-level ».
- Défaut : **serverless dans l'UI** (si dispo), **classic via l'API** (sauf `enable_serverless_compute=true` + `warehouse_type=pro`).
- Taille = T-shirt (2X-Small → 4X-Large) → **latence** d'une requête. Scaling min/max clusters → **concurrence** (≈ 1 cluster pour 10 requêtes simultanées).

**Limites du serverless (notebooks / jobs)** — si la question en exige une, la réponse est **classique** :
- Pas de **Scala ni R** dans les notebooks ; pas d'**API RDD** (Spark Connect seulement).
- Pas de **Spark UI** (→ query profile) ni logs Spark ; pas d'**init scripts**, de **compute policies**, de **pools**, de librairies compute-scoped ni de coordonnées Maven.
- La plupart des confs Spark non modifiables (exceptions : `spark.sql.session.timeZone`, `spark.databricks.execution.timeout`…).
- Pas de `CACHE TABLE` / `cacheTable()` ; pas de **global temp views** ; DBFS limité ; **UC obligatoire**.
- Streaming : seulement `Trigger.AvailableNow()` (et `Once`, déprécié), pas de `ProcessingTime` ni `Continuous`.
- Durée max d'un run : **7 jours**. UDF PySpark limitées à 1 GiB de mémoire.

**Access modes (compute classique UC)**
| Mode | Utilisateurs | Langages | Limites / cas |
|---|---|---|---|
| **Standard** (ex-*Shared*) — recommandé | Multi-utilisateurs isolés par **Lakeguard** | Python, SQL, Scala (DBR 13.3+) | Pas de R, RDD, `sparkContext`, ML runtime, GPU |
| **Dedicated** (ex-*Single user*) | **1 utilisateur ou 1 groupe** (groupe : Public Preview) | Python, SQL, Scala, **R** | Pour RDD, GPU, ML runtime, accès machine privilégié. Lire une table avec row filter/mask demande DBR 15.4+ et le serverless activé |
| *No isolation shared*, *credential passthrough* | Legacy | — | **Non compatibles UC** |

- Mode **Auto** dans l'UI : Standard, sauf ML runtime, GPU ou DBR < 14.3 → Dedicated.

**Autres notions**
- **Photon** : moteur natif **vectorisé en C++** (remplace l'exécution JVM, Catalyst planifie toujours), compatible API Spark, fallback automatique vers Spark. Activé sur serverless, SQL warehouses ; par défaut sur le classique DBR 9.1+ (case *Use Photon Acceleration* ; via API `runtime_engine = PHOTON`). Gain surtout sur requêtes longues / gros volumes (scans, joins, agrégations, écritures Delta). **N'accélère pas** : UDF, RDD, Dataset API, streaming stateful, requêtes < 2 s. Tarif DBU différent (plus élevé) sur le classique. Requis pour Predictive I/O.
- **Instance pools** : VMs pré-allouées → démarrage plus rapide. **Pas de DBU sur les instances idle**, mais le cloud facture les VMs. Driver jamais en spot. Databricks recommande désormais le **serverless** plutôt que les pools.
- **Autoscaling** (min/max workers) vs taille fixe ; **single node** (driver seul, pas convertible en multi-node) = petits volumes.
- **Compute policies** : limitent les options de création (coût, types d'instance) ; tout le monde a la policy *Personal Compute* par défaut. Côté serverless : **serverless usage policies** (tags de facturation).
- **Runtime** : prendre une version **LTS** pour les jobs de production.
- Compute terminé conservé **30 jours** (sauf **pin** par un admin) ; *terminate* garde la config, *delete* la supprime.

### 1.7 Modèle de coût
- **DBU** (Databricks Unit) = unité normalisée de puissance de calcul, facturée **à la seconde** ; le prix par DBU dépend du **type de compute / SKU** (prix catalogue « à partir de » : Jobs ~0,15 $ < SQL ~0,22 $ < Interactive ~0,40 $ ; varie selon cloud, plan, région).
- **Classique** = DBU (Databricks) **+ VMs facturées par ton cloud**. **Serverless** = DBU qui **inclut l'infra compute** (pas de facture VM), tarif DBU plus élevé mais pas d'idle ni de démarrage à payer. Le **stockage** reste toujours facturé par le cloud.
- Un compute idle (all-purpose, warehouse non arrêté) **continue de coûter** → auto-termination / auto stop.
- Suivi : `system.billing.usage` (+ `system.billing.list_prices`) ; les tags des usage policies apparaissent dans `custom_tags`. Predictive Optimization, Lakeflow Connect, data quality monitoring sont facturés en SKU serverless jobs.

### 1.8 Choisir le compute — arbre de décision
| Scénario | Choix |
|---|---|
| Analystes, SQL ad hoc toute la journée, concurrence, démarrage rapide, coût maîtrisé | **SQL warehouse serverless** + autoscaling (max clusters) |
| Région sans serverless ou réseau custom vers des bases internes, besoin de Photon + Predictive IO | **SQL warehouse pro** |
| ETL planifié, aucune contrainte d'infra | **Serverless jobs** (mode *standard* si la fenêtre de fin le permet) |
| ETL planifié avec init script, instance précise, GPU, Spark Submit | **Job compute classique** (Spark Submit = classique uniquement) |
| Tâche SQL / dbt dans un job | **SQL warehouse** (serverless ou pro) |
| Data engineers qui développent ensemble | **Serverless notebooks** ou all-purpose **Standard** |
| Besoin de R, RDD, ML runtime, GPU | All-purpose **Dedicated** |
| Lakeflow pipeline | **Serverless pipeline** (classique si instance/policy/init script) |
| Petit test, 1 personne, petits volumes | Serverless notebook ou single node |
| Job de prod sur un all-purpose | ❌ Déconseillé (plus cher, partagé, non isolé) |

### 1.9 Databricks Free Edition (pour les labs)
- **Serverless uniquement** (pas de compute custom, pas de GPU) ; **1 SQL warehouse 2X-Small** ; **5 tâches de job simultanées** ; **1 pipeline actif par type**.
- 1 workspace + 1 metastore ; pas d'account console ; pas de **R ni Scala** ; pas de connecteurs CDC Lakeflow Connect ; pas de stockage custom ; internet sortant limité.
- Fair usage : quota dépassé → compute en pause jusqu'au lendemain. Usage non commercial, sans SLA.

## Mind map
```mermaid
mindmap
  root((Platform))
    Architecture
      Account et workspaces
      Metastore par region
      Control plane Databricks
      Compute plane classique client
      Compute plane serverless Databricks
      Medaillon bronze silver gold
    Delta Lake
      Parquet plus delta log
      ACID et versions
      Time travel et RESTORE
      VACUUM seuil 7 jours
      OPTIMIZE compaction idempotente
      Enforcement puis mergeSchema
    Unity Catalog
      Catalog schema objet
      Managed par defaut
      External garde les fichiers
      Location schema sur catalog
      Volumes pour fichiers
      Lignage audit system tables
    Compute
      All purpose interactif
      Job compute prod
      Serverless sans infra
      SQL warehouse BI concurrente
      Standard ou Dedicated
      Photon vectorise C plus plus
      Pools sans DBU idle
    Couts
      DBU a la seconde
      Classique DBU plus VM
      Serverless DBU inclut infra
      Auto stop contre idle
```

## Cheat codes
- **« D-U-C » = Delta, Unity, Compute** : les 3 briques à citer pour toute question d'architecture.
  Delta = fiabilité, Unity = gouvernance, Compute = moteur adapté.
- **« Rollback + audit » → Delta. « Accès + lignage » → UC.** Les deux ensemble = la bonne réponse.
  Les options « CSV + copies manuelles », « DBFS » ou « DataFrames en mémoire » sont toujours fausses.
- **« SQL + analystes + simultanés » → SQL warehouse serverless.**
  Mots-clés : *ad hoc*, *BI*, *dashboards*, *concurrence*, *fast startup*. Taille = latence, nombre de clusters = concurrence.
- **« Planifié » → Job (serverless ou job compute). « Interactif » → All-purpose / serverless notebook.**
  Le job compute coûte moins cher et meurt à la fin du run.
- **Serverless = « S » comme Simple, Seconds, Sans infra** — mais **Sans init script, Sans Scala/R, Sans RDD, Sans Spark UI**.
  Si la question exige une config bas niveau, ce n'est pas serverless.
- **Pro = « P » comme Pas de serverless dans la région / Private network.**
- **3 niveaux = C.S.O. : Catalog.Schema.Objet.** Managed location : **le plus proche gagne** (S > C > M).
- **« 30 / 7 »** : log gardé **30** jours, fichiers supprimés par VACUUM après **7** jours, DROP managed récupérable **7** jours.
- **« Managed = Mort complète, External = Enveloppe seule »** : DROP managed supprime les fichiers (après 7 j), DROP external ne supprime que les métadonnées.
- **Standard = partagé, Dedicated = perso (ou groupe).** Anciens noms : *Shared* / *Single user*. R, RDD, GPU, ML → Dedicated.
- **Photon accélère le « gros SQL », pas le « code maison »** (UDF, RDD).
- **Classique = 2 factures (DBU + VM), Serverless = 1 facture (DBU tout compris).**

## Pièges d'examen
- Choisir un **all-purpose** à taille fixe pour des analystes SQL : coûteux et non conçu pour la concurrence BI.
- Choisir un **job cluster** pour du travail interactif : il n'existe que pendant le run et ne redémarre pas.
- Lancer un **job de production sur un all-purpose** : tarif DBU plus élevé, déconseillé par Databricks.
- Confondre **auto-termination** (all-purpose inactif) / **auto stop** (warehouse) et **timeout de tâche** (job).
- Augmenter la **taille** d'un warehouse pour gérer plus d'utilisateurs : c'est le **max clusters** qui gère la concurrence.
- Croire que les données vivent dans le control plane : elles restent dans **ton** stockage cloud (ou le default storage).
- Croire que `VACUUM` est sans conséquence : il réduit la fenêtre de time travel. Et que `VACUUM` supprime le log : non, il supprime des **fichiers de données**.
- Croire que `RESTORE` efface l'historique : il ajoute un **nouveau commit** ; les versions postérieures restent visibles.
- Penser que `OPTIMIZE` modifie les données : il ne fait que réécrire la disposition des fichiers.
- Confondre `mergeSchema` (ajoute des colonnes) et `overwriteSchema` (remplace le schéma, avec un overwrite).
- Confondre **workspace** (environnement de travail) et **metastore UC** (gouvernance, un par région, niveau compte).
- Croire que Predictive Optimization agit sur les tables **external** : managées uniquement.
- Choisir le serverless alors que l'énoncé demande R, Scala notebook, RDD, init script, instance spécifique, GPU ou Spark UI.
- Croire que les pools sont gratuits : pas de DBU idle, mais **les VMs sont facturées par le cloud**.
- Utiliser *No isolation shared* avec UC : mode legacy incompatible.
- Anciens noms dans les distracteurs : *Delta Live Tables*, *Workflows*, *SQL endpoint*, *interactive cluster* = même chose que les noms actuels, ne pas en déduire qu'une option est fausse.

## Lab guidé
**Durée** : ~45 min · **Environnement** : Databricks Free Edition (serverless) pour les parties A à C ; workspace **Premium / Azure Databricks** requis pour la partie D.
Le catalogue par défaut de Free Edition est normalement `workspace` ; si le tien a un autre nom, remplace-le partout.

### A. Repérer l'architecture (5 min)
1. Ouvre **Catalog** (Catalog Explorer) : repère le metastore, le catalog `workspace`, le schema `default`, le catalog `system`.
   *Observation* : la hiérarchie `catalog.schema.objet` ; aucun compute n'est nécessaire pour parcourir les métadonnées (control plane).
2. Ouvre **Compute** : onglets *SQL warehouses* et compute.
   *Observation* : un seul warehouse serverless 2X-Small, pas de création de cluster classique (Free Edition = serverless uniquement).

### B. Delta Lake de bout en bout (25 min) — notebook attaché à **Serverless**
3. Crée le schéma et une table managée :
```sql
CREATE SCHEMA IF NOT EXISTS workspace.lab_platform;
USE workspace.lab_platform;
CREATE OR REPLACE TABLE orders (order_id BIGINT, customer STRING, amount DOUBLE, status STRING);
DESCRIBE DETAIL orders;
DESCRIBE TABLE EXTENDED orders;
```
   *Observation* : `format = delta` sans l'avoir demandé ; `Type = MANAGED` ; pas de `LOCATION` fourni → managed storage.
4. Crée plusieurs versions :
```sql
INSERT INTO orders VALUES (1,'alice',120.0,'NEW'), (2,'bob',80.0,'NEW');   -- v1
INSERT INTO orders VALUES (3,'carol',300.0,'NEW');                         -- v2
UPDATE orders SET status = 'SHIPPED' WHERE order_id = 1;                   -- v3
DELETE FROM orders WHERE order_id = 2;                                     -- v4
DESCRIBE HISTORY orders;
```
   *Observation* : versions 0 à 4, plus récente en haut, colonnes `operation` (CREATE OR REPLACE TABLE, WRITE, UPDATE, DELETE), `userName`, `timestamp`, `operationMetrics`.
5. Time travel :
```sql
SELECT * FROM orders VERSION AS OF 1;        -- alice + bob, statut NEW
SELECT * FROM orders@v2;                     -- 3 lignes
SELECT count(*) FROM orders;                 -- 2 lignes (version courante)
```
6. Simule un mauvais ingest puis annule-le :
```sql
UPDATE orders SET amount = amount * 100;     -- v5 : erreur !
SELECT * FROM orders;                        -- montants x100
RESTORE TABLE orders TO VERSION AS OF 4;     -- v6
SELECT * FROM orders;                        -- montants corrects
DESCRIBE HISTORY orders LIMIT 2;
```
   *Observation* : `RESTORE` apparaît comme **version 6** ; la version 5 reste dans l'historique (on peut encore la lire).
7. Schema enforcement puis evolution (cellule Python) :
```python
from pyspark.sql import Row
df = spark.createDataFrame([Row(order_id=4, customer="dan", amount=50.0, status="NEW", currency="EUR")])
try:
    df.write.mode("append").saveAsTable("workspace.lab_platform.orders")
except Exception as e:
    print(type(e).__name__, str(e)[:300])
```
   *Observation* : erreur de **schema mismatch** (colonne `currency` inconnue) → aucune donnée écrite.
```python
df.write.mode("append").option("mergeSchema", "true").saveAsTable("workspace.lab_platform.orders")
display(spark.sql("DESCRIBE workspace.lab_platform.orders"))
display(spark.table("workspace.lab_platform.orders"))
```
   *Observation* : `currency` ajoutée en fin de schéma ; `NULL` pour les anciennes lignes.
8. Maintenance :
```sql
DESCRIBE DETAIL orders;          -- note numFiles
OPTIMIZE orders;                 -- metrics : numFilesRemoved / numFilesAdded
DESCRIBE DETAIL orders;          -- numFiles plus petit
OPTIMIZE orders;                 -- 2e passage : rien à faire (idempotent)
VACUUM orders DRY RUN;           -- aucun fichier listé : tous ont moins de 7 jours
SHOW TBLPROPERTIES orders;
```
   *Observation* : `VACUUM` ne supprime rien car le seuil par défaut est 7 jours ; le time travel vers v1 marche toujours. Sur une table managée, Predictive Optimization ferait ce travail automatiquement.

### C. Volumes, compute et coûts (10 min)
9. Volume et fichiers :
```sql
CREATE VOLUME IF NOT EXISTS workspace.lab_platform.raw;
```
```python
dbutils.fs.put("/Volumes/workspace/lab_platform/raw/orders.csv",
               "order_id,customer,amount\n10,eve,42.0\n11,frank,13.5\n", True)
```
```sql
LIST '/Volumes/workspace/lab_platform/raw/';
SELECT * FROM read_files('/Volumes/workspace/lab_platform/raw/orders.csv', format => 'csv', header => true);
```
   *Observation* : le fichier est gouverné par UC (droits sur le volume) ; on ne fait pas `SELECT * FROM` un volume, on lit ses fichiers.
10. Limites du serverless (Python) :
```python
try:
    spark.sparkContext
except Exception as e:
    print(type(e).__name__, str(e)[:200])
```
   *Observation* : erreur → pas d'API RDD / `sparkContext` (Spark Connect). Une cellule `%scala` ou `%r` est refusée. → ces besoins imposent un compute classique Dedicated.
11. Même requête sur le **SQL warehouse** (SQL editor) :
```sql
SELECT customer, sum(amount) AS total FROM workspace.lab_platform.orders GROUP BY customer;
```
   Ouvre **Query history** → la requête → **Query profile**. *Observation* : démarrage en secondes, opérateurs Photon dans le profil (Photon activé par défaut sur les warehouses).
12. Coûts (si les system tables sont accessibles dans ton workspace — à vérifier sur Free Edition) :
```sql
SELECT usage_date, billing_origin_product, sku_name, sum(usage_quantity) AS dbu
FROM system.billing.usage
WHERE usage_date >= current_date() - 7
GROUP BY ALL ORDER BY usage_date DESC;
```
   *Observation* : consommation en DBU par produit (INTERACTIVE, SQL, JOBS…) ; pas de ligne VM puisque tout est serverless.
13. Nettoyage : `DROP SCHEMA workspace.lab_platform CASCADE;` (une table managée supprimée reste récupérable 7 jours avec `UNDROP TABLE`).

### D. Compute classique (Premium / Azure Databricks requis, 10 min, optionnel)
14. *Compute → Create compute* : laisse *Access mode = Auto* et une version **LTS** → le mode résolu est **Standard**. Choisis un runtime **ML** → passe en **Dedicated**.
15. Vérifie *Use Photon Acceleration* (coché par défaut), règle *Terminate after* à 20 min, active l'autoscaling 1–2 workers, puis lance une commande `spark.sparkContext.parallelize(range(10)).count()` : marche en Dedicated, échoue en Standard.
16. Crée un job avec la même tâche notebook, une fois sur **serverless** (mode standard puis performance-optimized), une fois sur **job compute** ; compare durées de démarrage et `system.billing.usage` le lendemain.

## Questions d'entraînement

**Q1** — *Objectif : compute services (limites, choix)*
A data scientist must run an existing notebook written in R that uses legacy RDD-based code against Unity Catalog tables. The workspace has serverless compute enabled. Which compute should be used?
- A. Serverless compute for notebooks
- B. An all-purpose cluster with standard access mode
- C. An all-purpose cluster with dedicated access mode
- D. A serverless SQL warehouse

<details><summary>Réponse</summary>

**C.** Le mode **Dedicated** supporte R et les API RDD tout en restant compatible UC.
- A : le serverless ne supporte ni R dans les notebooks ni les RDD (Spark Connect uniquement).
- B : le mode Standard ne supporte pas R ni les RDD.
- D : un SQL warehouse n'exécute que du SQL.
</details>

**Q2** — *Objectif : core components (Delta Lake)*
A MERGE job wrote incorrect amounts into a Delta table at version 57. Downstream consumers need the table back to its exact state before that commit, and auditors need a record of the correction. What should the data engineer do?
- A. Run `VACUUM` on the table to remove the files written by version 57
- B. Run `RESTORE TABLE sales TO VERSION AS OF 56`
- C. Run `DESCRIBE HISTORY sales` and manually delete the rows inserted at version 57
- D. Drop the table and recreate it from the previous night's CSV export

<details><summary>Réponse</summary>

**B.** `RESTORE` remet la table à la version 56 en un **nouveau commit** visible dans `DESCRIBE HISTORY` (trace d'audit), sans perdre l'historique.
- A : `VACUUM` supprime des fichiers non référencés plus vieux que le seuil ; il n'annule pas un commit.
- C : `DESCRIBE HISTORY` ne fait que lire ; une suppression manuelle ne corrige pas les lignes mises à jour par le MERGE.
- D : perte d'historique et de gouvernance, et l'export n'a pas forcément l'état exact de la v56.
</details>

**Q3** — *Objectif : core components (Delta Lake)*
A team ran `VACUUM` on a Delta table with default settings. A query using `VERSION AS OF` for a version written 12 days ago now fails, while a version from 3 days ago still works. What explains this?
- A. `VACUUM` deleted the transaction log entries older than 7 days
- B. Data files no longer referenced by the current version and older than the default 7-day retention threshold were deleted
- C. Time travel is only supported for external tables
- D. The default `delta.logRetentionDuration` is 7 days, so older versions are no longer listed

<details><summary>Réponse</summary>

**B.** `VACUUM` supprime les **fichiers de données** non référencés plus vieux que `delta.deletedFileRetentionDuration` (7 jours par défaut) ; la version de 12 jours n'a plus ses fichiers.
- A : `VACUUM` ne supprime pas le log ; c'est `logRetentionDuration` qui gère l'historique.
- C : le time travel marche sur toutes les tables Delta, managées comprises.
- D : le défaut de `logRetentionDuration` est 30 jours, pas 7.
</details>

**Q4** — *Objectif : core components (Delta Lake, schema)*
A daily PySpark append to a Delta table now fails with a schema mismatch because the source added a nullable column `channel`. The engineer wants this write to add the new column, without changing the session configuration for other writes or dropping existing columns. What should they do?
- A. Add `.option("overwriteSchema", "true")` to the append
- B. Set `spark.databricks.delta.schema.autoMerge.enabled = true` for the cluster
- C. Add `.option("mergeSchema", "true")` to the append
- D. Disable schema enforcement with a table property

<details><summary>Réponse</summary>

**C.** `mergeSchema` sur l'écriture ajoute les nouvelles colonnes **pour cette écriture seulement**.
- A : `overwriteSchema` sert à remplacer le schéma avec un overwrite, pas à faire un append.
- B : fonctionne mais s'applique à toute la session ; Databricks le déconseille en production.
- D : on ne désactive pas l'enforcement Delta ; on fait évoluer le schéma explicitement.
</details>

**Q5** — *Objectif : core components (Unity Catalog)*
The metastore has a managed storage location at `s3://corp-root`, catalog `finance` has `s3://fin`, and schema `finance.payroll` has `s3://fin-payroll`. Where are the files of a new managed table `finance.payroll.salaries` stored?
- A. `s3://corp-root`
- B. `s3://fin`
- C. `s3://fin-payroll`
- D. In the workspace storage bucket under DBFS root

<details><summary>Réponse</summary>

**C.** Le managed location **le plus bas** dans la hiérarchie l'emporte : schema > catalog > metastore.
- A : le niveau metastore ne sert que si ni le schema ni le catalog n'ont de location.
- B : le catalog est surchargé par le schema.
- D : le DBFS root est legacy et n'est pas un managed location UC.
</details>

**Q6** — *Objectif : compute services (coût)*
A nightly batch notebook must finish before 6 AM; it usually completes in 20 minutes and starts at 1 AM. The team wants no infrastructure to manage and the lowest cost. Which option fits best?
- A. Serverless compute for jobs with performance-optimized mode
- B. Serverless compute for jobs with standard performance mode
- C. A long-running all-purpose cluster shared with the development team
- D. A serverless SQL warehouse running the notebook

<details><summary>Réponse</summary>

**B.** Le mode **standard** du serverless jobs consomme moins de DBU ; son démarrage plus long (4–6 min) est sans importance avec une fenêtre de 5 h.
- A : performance-optimized démarre vite mais coûte plus ; utile pour des jobs urgents.
- C : all-purpose = tarif plus élevé, idle facturé, déconseillé pour la production.
- D : un SQL warehouse exécute du SQL, pas un notebook Python.
</details>

**Q7** — *Objectif : compute services (limites)*
A scheduled job needs an init script that installs an OS-level package and must run on a specific memory-optimized instance type. Which compute should the job use?
- A. Serverless compute for jobs with a pinned environment version
- B. Classic jobs compute configured in the job definition
- C. A serverless SQL warehouse
- D. Serverless compute for notebooks with `%pip install`

<details><summary>Réponse</summary>

**B.** Seul le compute **classique** permet init scripts et choix du type d'instance ; le job compute est le bon choix pour la production planifiée.
- A : le serverless ne supporte ni init scripts ni choix d'instance ; l'environnement ne gère que les librairies Python.
- C : SQL uniquement, pas d'init script.
- D : `%pip` n'installe pas de paquets système et ne choisit pas l'instance ; en plus c'est du compute interactif.
</details>

**Q8** — *Objectif : compute services (SQL warehouses)*
A BI team needs a SQL warehouse with Photon and Predictive I/O. Serverless is not available in their region, and the warehouse must reach an internal database through the company's custom network configuration. Which warehouse type should they choose?
- A. Classic SQL warehouse
- B. Pro SQL warehouse
- C. Serverless SQL warehouse
- D. All-purpose cluster with Photon enabled

<details><summary>Réponse</summary>

**B.** Le **Pro** tourne dans le compte cloud du client (réseau custom possible), avec Photon et Predictive I/O.
- A : le Classic n'a pas Predictive I/O (performance « entry-level »).
- C : indisponible dans la région, et il tourne dans le compte Databricks.
- D : ce n'est pas un SQL warehouse ; moins adapté à la concurrence BI.
</details>

**Q9** — *Objectif : compute services (modèle de coût)*
Finance notices that some Databricks workloads generate both a Databricks DBU charge and separate virtual machine charges from the cloud provider, while others generate only DBU charges. Which statement explains this?
- A. Photon workloads are billed by the cloud provider, non-Photon workloads by Databricks
- B. Classic compute runs VMs in the customer's cloud account (billed by the provider) plus DBUs; serverless DBU rates include the compute infrastructure
- C. SQL warehouses are always billed by the cloud provider only
- D. Instance pools add a DBU charge for idle instances, which replaces VM charges

<details><summary>Réponse</summary>

**B.** Classique = DBU + VMs dans ton compte cloud ; serverless = compute dans le compte Databricks, inclus dans le prix DBU.
- A : Photon change le tarif DBU, pas qui facture.
- C : tout SQL warehouse consomme des DBU ; seuls pro/classic ajoutent des VMs facturées par le cloud.
- D : l'inverse : pas de DBU pour les instances idle d'un pool, mais les VMs sont facturées par le cloud.
</details>

**Q10** — *Objectif : core components / compute (Photon)*
A job on Photon-enabled classic compute shows a large speed-up for its SQL joins and aggregations, but one step that applies a Python UDF row by row is not faster. Why?
- A. Photon is disabled automatically on job compute
- B. Photon does not accelerate UDFs; that step falls back to the standard Spark engine
- C. Photon only accelerates queries that run in under two seconds
- D. Photon requires a serverless SQL warehouse to accelerate Python

<details><summary>Réponse</summary>

**B.** Photon accélère SQL/DataFrame (scans, joins, agrégations) mais pas les **UDF**, RDD ni Dataset API : ces opérations retombent sur Spark, les résultats restent corrects.
- A : Photon est activé par défaut sur le classique (DBR 9.1+), y compris job compute.
- C : c'est l'inverse : peu de gain sous 2 s, gain maximal sur les requêtes longues.
- D : Photon existe aussi sur le compute classique et serverless ; un warehouse n'exécute pas de Python.
</details>

## Auto-test
1. Une équipe veut annuler un ingest corrompu d'hier sur une table Delta. Quelle commande ?
<details><summary>Réponse</summary>

`RESTORE TABLE ... TO VERSION AS OF <n>` (ou `TIMESTAMP AS OF`), après avoir trouvé la version avec `DESCRIBE HISTORY`. Le restore crée un nouveau commit et nécessite `MODIFY`.
</details>

2. 30 analystes lancent des requêtes SQL ad hoc toute la journée ; il faut un démarrage rapide et un coût maîtrisé. Quel compute ?
<details><summary>Réponse</summary>

Un **SQL warehouse serverless** avec autoscaling (max clusters pour la concurrence) et un auto stop court.
</details>

3. Où s'exécute le compute classique, et où s'exécute le serverless ?
<details><summary>Réponse</summary>

Le classique s'exécute dans le compte cloud du client, le serverless dans le compte Databricks (même région). Dans les deux cas, les données restent dans le stockage du client (ou le default storage géré pour un workspace serverless).
</details>

4. Pourquoi un job planifié devrait-il utiliser un job compute (ou le serverless jobs) plutôt qu'un all-purpose ?
<details><summary>Réponse</summary>

Son tarif DBU est plus bas, il est créé pour le run puis détruit (pas d'idle), et il isole la production. Databricks déconseille l'all-purpose pour les jobs de production.
</details>

5. Quelle est la différence entre les access modes Standard et Dedicated ?
<details><summary>Réponse</summary>

Standard (ex-Shared) : plusieurs utilisateurs isolés par Lakeguard, Python/SQL/Scala, pas de R, RDD, ML runtime ni GPU. Dedicated (ex-Single user) : un utilisateur ou un groupe, tous langages, RDD, GPU, ML runtime.
</details>

## Sources
- https://docs.databricks.com/aws/en/getting-started/high-level-architecture — control plane, compute planes classique/serverless, account vs workspace, workspace storage
- https://docs.databricks.com/aws/en/resources/product-name-changes — renommages 2026 (Lakeflow pipeline, access modes, usage policy, OpenSharing, Data + AI Platform)
- https://docs.databricks.com/aws/en/lakehouse/medallion — bronze / silver / gold
- https://docs.databricks.com/aws/en/delta/ — Delta format par défaut, Parquet + transaction log, ACID, schema validation
- https://docs.databricks.com/aws/en/delta/history — DESCRIBE HISTORY, time travel, rétentions 30 j / 7 j, RESTORE
- https://docs.databricks.com/aws/en/delta/vacuum — VACUUM, seuil 7 jours, Predictive Optimization
- https://docs.databricks.com/aws/en/sql/language-manual/delta-vacuum — syntaxe VACUUM (DRY RUN, LITE, FULL), safety check
- https://docs.databricks.com/aws/en/sql/language-manual/delta-optimize — OPTIMIZE, bin-packing idempotent, ZORDER vs liquid clustering
- https://docs.databricks.com/aws/en/delta/update-schema — schema evolution (mergeSchema, WITH SCHEMA EVOLUTION, overwriteSchema, column mapping)
- https://docs.databricks.com/aws/en/optimizations/predictive-optimization — tables managées uniquement, SKU serverless jobs
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/ — UC, securables, activation auto après le 8 nov. 2023
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/securable-objects — hiérarchie des objets UC
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/best-practices — un metastore par région, binding, managed recommandé
- https://docs.databricks.com/aws/en/connect/unity-catalog/cloud-storage/managed-storage — managed locations metastore/catalog/schema, précédence
- https://docs.databricks.com/aws/en/tables/managed — tables managées, DROP / UNDROP 7 jours, external
- https://docs.databricks.com/aws/en/compute/ — panorama des offres de compute
- https://docs.databricks.com/aws/en/compute/configure — access modes, mode Auto, autoscaling, policies, LTS, job vs all-purpose
- https://docs.databricks.com/aws/en/compute/clusters-manage — auto-termination, job compute non redémarrable, rétention 30 jours, pin
- https://docs.databricks.com/aws/en/compute/standard-overview — Standard access mode, Lakeguard, langages
- https://docs.databricks.com/aws/en/compute/dedicated-overview — Dedicated access mode, groupe, cas d'usage
- https://docs.databricks.com/aws/en/compute/access-mode-limitations — limites du mode Standard
- https://docs.databricks.com/aws/en/compute/serverless/ — serverless notebooks/jobs/pipelines, prérequis UC
- https://docs.databricks.com/aws/en/compute/serverless/limitations — limites du serverless
- https://docs.databricks.com/aws/en/compute/serverless/notebooks — timeout 2,5 h, compute par défaut
- https://docs.databricks.com/aws/en/jobs/run-serverless-jobs — performance-optimized vs standard, task types, usage policies
- https://docs.databricks.com/aws/en/jobs/compute — compute des jobs, shared job cluster, recommandations
- https://docs.databricks.com/aws/en/ldp/configure-compute — compute des Lakeflow pipelines
- https://docs.databricks.com/aws/en/compute/sql-warehouse/warehouse-types — serverless / pro / classic
- https://docs.databricks.com/aws/en/compute/sql-warehouse/create — taille, scaling, auto stop
- https://docs.databricks.com/aws/en/compute/photon — Photon, activation, limites
- https://docs.databricks.com/aws/en/compute/pool-index — pools, facturation idle
- https://docs.databricks.com/aws/en/admin/system-tables/serverless-billing — system.billing.usage, usage policies
- https://www.databricks.com/product/pricing — définition du DBU, facturation à la seconde, prix « à partir de »
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations — limites Free Edition
