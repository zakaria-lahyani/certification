# 1. Databricks Intelligence Platform — 6 %
> Databricks DE Associate · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-01)

## Le principe
- **En une phrase :** les données restent dans ton stockage en Delta, Unity Catalog les gouverne, et tu loues le compute adapté à chaque usage.
- **L'image à retenir :** une bibliothèque. Les livres (fichiers Delta) restent sur tes étagères, le catalogue et le bibliothécaire (Unity Catalog) décident qui lit quoi, et tu loues une salle de lecture (compute) à la seconde : salle meublée prête tout de suite (serverless) ou salle à aménager toi-même (classique).
- **La question à se poser à l'examen :** « L'énoncé exige-t-il une chose que le serverless refuse : R, RDD ou `sparkContext`, init script, type d'instance précis, Spark Submit, accès réseau privé non configuré ? » Non → serverless (SQL warehouse si c'est du SQL). Oui → classique. Et pour une table : managée, sauf raison explicite.

### Arbre de décision

| L'énoncé dit… | Réponse (pourquoi) |
|---|---|
| SQL ad hoc, BI, dashboards, beaucoup d'utilisateurs simultanés | **SQL warehouse serverless**, augmenter **max clusters** (clusters = concurrence) |
| Une seule requête lourde est lente, spill sur disque | **Augmenter la taille** du warehouse (taille = latence) |
| SQL, mais pas de serverless dans la région ou réseau privé vers des bases internes | **SQL warehouse pro** (tourne dans ton compte cloud) |
| Job planifié, aucune contrainte d'infra, fenêtre large | **Serverless jobs, mode standard** (moins de DBU) |
| Job avec init script, type d'instance précis, GPU, Spark Submit | **Job compute classique** (le serverless ne le permet pas) |
| R, RDD, `sparkContext`, runtime ML | **Classique Dedicated** (Standard et serverless les refusent) |
| Plusieurs développeurs Python/SQL ensemble | **Serverless notebooks** ou all-purpose **Standard** |
| Job de production sur un all-purpose | **À éviter** (DBU plus cher, idle, non isolé) |
| Annuler un mauvais ingest en gardant une trace | **`RESTORE TABLE … TO VERSION AS OF n`** (nouveau commit visible) |
| Time travel impossible après un nettoyage | **`VACUUM`** a supprimé les fichiers retirés de la table depuis plus de 7 jours |
| La source a ajouté une colonne, pour cette écriture seulement | **`.option("mergeSchema", "true")`** |
| Supprimer la table sans perdre les fichiers, ou un outil tiers lit les fichiers | **Table external** (`DROP` = métadonnées seules) |
| Stocker des CSV, images, PDF de façon gouvernée | **Volume UC** (pas DBFS root ni mounts) |
| Une facture VM chez le cloud en plus des DBU | **Compute classique** (le serverless inclut l'infra) |

## Fiches détaillées par sujet
- [Architecture](01-platform/01-architecture.md) — account / workspace / metastore régional, control plane vs compute planes classique et serverless, médaillon, Free Edition
- [Delta Lake](01-platform/02-delta-lake.md) — delta log, ACID et isolation, time travel / RESTORE, VACUUM 7 jours, OPTIMIZE, schema enforcement et evolution
- [Unity Catalog](01-platform/03-unity-catalog.md) — `catalog.schema.objet`, managed vs external, managed locations, volumes, lignage, audit, system tables
- [Compute](01-platform/04-compute.md) — all-purpose, job compute, serverless et ses limites, SQL warehouses, access modes, Photon, pools
- [Coûts](01-platform/05-couts.md) — DBU à la seconde, classique = DBU + VM, serverless tout compris, auto stop, `system.billing.usage`

## Ce qu'il faut maîtriser

### 1.1 Account, workspace, metastore

| Objet | Rôle | À retenir |
|---|---|---|
| **Account** | Niveau le plus haut | Identités, création des workspaces, **metastores UC**, facturation. Contient plusieurs workspaces et metastores |
| **Workspace** | Environnement de travail | Notebooks, jobs, pipelines, compute, SQL editor. Rattaché à **un** metastore |
| **Metastore UC** | Conteneur de gouvernance | **Un seul par région**, partagé par tous les workspaces de cette région → même vue des données |

- UC est activé automatiquement pour les workspaces créés **après le 8 nov. 2023**, avec un **workspace catalog** et son managed storage.
- Entre régions : **OpenSharing** (ex-Delta Sharing) Databricks-to-Databricks, jamais un metastore multi-région. Isolation dev/prod : **catalog bindé** à des workspaces.
- Détail → [Architecture](01-platform/01-architecture.md).

### 1.2 Control plane, compute planes, données

| Plan | Où | Contient |
|---|---|---|
| **Control plane** | Compte **Databricks** | Services backend, web app, scheduler Lakeflow Jobs, services UC |
| **Compute plane classique** | **Ton** compte cloud (VPC AWS / VNet Azure) | All-purpose, job compute, pipelines classiques, SQL warehouses **classic** et **pro** |
| **Compute plane serverless** | Compte **Databricks**, même région que le workspace | Serverless notebooks / jobs / pipelines, SQL warehouse **serverless** |
| **Données** | Ton stockage cloud (S3 / ADLS / GCS), ou *default storage* | Fichiers Parquet + `_delta_log`, volumes |

- **Workspace storage** (workspace classique, dans ton compte cloud) : ne jamais le supprimer, le workspace serait irrécupérable. **DBFS root et mounts = legacy** → volumes UC et workspace files.
- **Lakehouse** = stockage objet ouvert + **Delta Lake** (fiabilité) + **Unity Catalog** (gouvernance) + moteurs (Spark, Photon, Databricks SQL).
- **Médaillon** : Bronze (brut, rejouable) → Silver (validé, nettoyé, dédoublonné) → Gold (agrégé, métier, BI/ML).

### 1.3 Delta Lake
- **Format par défaut** de toute table Databricks : fichiers **Parquet** + journal **`_delta_log`**. Chaque écriture = **un commit atomique = une version** (ACID, lecture sur snapshot).
- **Time travel** et **rollback** :
```sql
DESCRIBE HISTORY main.silver.orders;                    -- versions, opération, user (plus récent en haut)
SELECT * FROM main.silver.orders VERSION AS OF 12;      -- ou main.silver.orders@v12, ou TIMESTAMP AS OF '2027-01-10'
RESTORE TABLE main.silver.orders TO VERSION AS OF 12;   -- nouveau commit, exige MODIFY
```
- **Rétention** : log **30 jours** (`delta.logRetentionDuration`), fichiers retirés **7 jours** (`delta.deletedFileRetentionDuration`). **`VACUUM`** supprime les fichiers de données non référencés plus vieux que ce seuil → plus de time travel vers ces versions ; il ne touche jamais au log.
- **`OPTIMIZE`** : compaction des petits fichiers, **idempotent**, ne change pas les données. **Liquid clustering** recommandé plutôt que `ZORDER BY` ([fiche 06](06-troubleshooting-optimization.md)).
- **Predictive Optimization** : lance seul `OPTIMIZE`, `VACUUM`, `ANALYZE` et `REFRESH INDEX` sur les **tables managées UC uniquement** ; activée par défaut (comptes créés depuis le 11 nov. 2024) ; facturée en SKU **serverless jobs**.
- **Schéma** : une écriture incompatible est **rejetée** (enforcement) ; l'évolution est explicite : `mergeSchema` (ajoute des colonnes pour une écriture), `MERGE WITH SCHEMA EVOLUTION`, `ALTER TABLE ADD COLUMNS`, `overwriteSchema` (remplace le schéma, avec un overwrite).
- Détail (isolation, deletion vectors, options VACUUM, tableau complet d'évolution) → [Delta Lake](01-platform/02-delta-lake.md).

### 1.4 Unity Catalog (UC)
- Gouvernance centralisée **au niveau du compte** ; namespace à 3 niveaux **`catalog.schema.objet`** ; privilèges **hérités vers le bas** (détail sécurité → [fiche 07](07-governance-security.md)).
- Fournit sans configuration : contrôle d'accès (`GRANT`), **lignage**, **audit**, découverte, **system tables** (`system.access.audit`, `system.billing.usage`…).
- **External location** = storage credential + chemin cloud. **Volume** = accès gouverné à des **fichiers** (`/Volumes/<catalog>/<schema>/<volume>/…`), qu'on lit avec `read_files`, jamais par `SELECT * FROM` volume.

| | **Managed** (défaut, recommandé) | **External** |
|---|---|---|
| Stockage | Managed storage location UC | `LOCATION` dans une external location |
| Format | Delta (défaut) ou Iceberg | Delta, Parquet, CSV, JSON… |
| `DROP TABLE` | Fichiers supprimés **après 7 jours**, `UNDROP TABLE` possible avant | Métadonnées supprimées, **fichiers conservés** |
| Optimisations auto | Predictive Optimization, liquid clustering auto | Non |

- **Managed storage location** : niveau **schema > catalog > metastore**, **le plus bas l'emporte** ; Databricks recommande le niveau **catalog** ; le niveau metastore est optionnel.
- Détail → [Unity Catalog](01-platform/03-unity-catalog.md).

### 1.5 Les offres de compute

| Compute | Pour quoi | À retenir |
|---|---|---|
| **All-purpose (classique)** | Dev interactif, notebooks partagés | DBU le plus cher ; **auto-termination** ; redémarrable |
| **Job compute (classique)** | Prod planifiée qui exige du classique | Créé par le run puis détruit, **non redémarrable** ; DBU moins cher |
| **Serverless notebooks** | Dev interactif Python/SQL | Démarrage en secondes ; défaut d'un nouveau notebook |
| **Serverless jobs** | Jobs sans contrainte d'infra | *Performance-optimized* (défaut, rapide) ou *standard* (4–6 min, moins de DBU) |
| **Serverless pipelines** | Lakeflow pipelines | Recommandé pour les nouveaux pipelines |
| **SQL warehouse** | SQL, BI, dashboards, tâches SQL/dbt | **Taille = latence**, **max clusters = concurrence** ; **auto stop** |

| SQL warehouse | Où | Démarrage | Predictive I/O | Auto stop défaut / min |
|---|---|---|---|---|
| **Serverless** | Compte Databricks | **2–6 s** | Oui | 10 min / 5 min (UI), 1 min (API) |
| **Pro** | Ton compte cloud | ~4 min | Oui | 45 min / 10 min |
| **Classic** | Ton compte cloud | ~4 min | Non | 45 min / 10 min |

- **Limites du serverless** → si l'énoncé en exige une, la réponse est **classique** : pas de Scala ni R dans les notebooks, pas d'API RDD, pas de Spark UI (→ query profile), pas d'init scripts, de pools, de compute policies ni de choix d'instance, streaming en `AvailableNow` (recommandé) ou `Once` (déprécié) seulement, run de 7 jours au plus.
- **Access modes** (classique UC) : **Standard** (ex-*Shared*, multi-utilisateurs isolés par Lakeguard, recommandé) ; **Dedicated** (ex-*Single user*, un utilisateur ou un groupe, pour R, RDD, GPU, ML runtime). *No isolation shared* = legacy, incompatible UC.
- **Photon** : moteur vectorisé C++, activé partout par défaut ; accélère scans, joins, agrégations, écritures Delta ; **pas** les UDF, RDD ni requêtes de moins de 2 s.
- **Pools** : VMs pré-allouées, démarrage plus rapide ; **pas de DBU en idle mais VMs facturées** par le cloud. **Runtime LTS** pour la production.
- Détail (options de configuration, tableaux complets, arbre de décision) → [Compute](01-platform/04-compute.md).

### 1.6 Modèle de coût
- **DBU** = unité normalisée de calcul, facturée **à la seconde** ; prix par DBU selon le SKU : **Jobs < SQL < Interactive**.
- **Classique** = DBU **+ VMs** facturées par ton cloud. **Serverless** = DBU qui **inclut l'infra** (plus cher par DBU, mais ni idle ni démarrage payés). Le **stockage** est toujours facturé à part.
- Un compute allumé et inactif **coûte** → auto-termination (all-purpose), auto stop (warehouse).
- Suivi : `system.billing.usage` (+ `list_prices`), tags et **serverless usage policies** dans `custom_tags`. Détail → [Coûts](01-platform/05-couts.md).

### 1.7 Anciens noms → noms actuels
L'examen dit *Databricks Intelligence Platform* ; la doc dit désormais **Data + AI Platform**. Un ancien nom dans une option ne la rend pas fausse.

| Ancien nom | Nom actuel |
|---|---|
| Interactive cluster / Automated cluster | **All-purpose compute** / **Job compute** |
| SQL endpoint | **SQL warehouse** |
| Delta Live Tables (DLT), Lakeflow Declarative Pipelines (nom encore utilisé par l'examen) | **Lakeflow pipeline** |
| Workflows | **Lakeflow Jobs** |
| Shared / Single user (access modes) | **Standard** / **Dedicated** |
| Serverless budget policy | **Serverless usage policy** |
| Delta Sharing | **OpenSharing** |
| Delta Engine | **Photon** |

**Free Edition** (labs) : serverless uniquement, 1 SQL warehouse 2X-Small, pas de R ni Scala, pas d'account console → détail dans [Architecture](01-platform/01-architecture.md).

## Mind map
```mermaid
mindmap
  root((Platform))
    Architecture
      Account et workspaces
      Metastore un par region
      Control plane Databricks
      Compute classique chez le client
      Serverless chez Databricks
      Medaillon bronze silver gold
    Delta Lake
      Parquet plus delta log
      Commit egal version
      Time travel et RESTORE
      VACUUM seuil 7 jours
      OPTIMIZE compaction idempotente
      Enforcement puis mergeSchema
    Unity Catalog
      Catalog schema objet
      Managed par defaut
      External garde les fichiers
      Location la plus basse gagne
      Volumes pour fichiers
      Lignage audit system tables
    Compute
      All purpose interactif cher
      Job compute prod moins cher
      Serverless sans infra
      SQL warehouse taille et clusters
      Standard ou Dedicated
      Photon SQL pas UDF
    Couts
      DBU a la seconde
      Classique DBU plus VM
      Serverless DBU inclut infra
      Auto stop contre idle
      Pools VM payees sans DBU
```

## Cheat codes
- **« Taille = latence, clusters = concurrence. »**
  Une grosse requête veut un warehouse plus grand ; beaucoup d'utilisateurs veulent plus de clusters.
- **« Serverless = Sans. »** Sans infra à gérer… mais aussi sans init script, sans Scala ni R, sans RDD, sans Spark UI.
  Si l'énoncé exige un réglage bas niveau, ce n'est pas du serverless.
- **« Pro = Privé. »** Réseau privé vers tes bases, ou pas de serverless dans la région → SQL warehouse pro.
  Le classic, sans Predictive I/O, ne sert qu'à l'exploration basique.
- **« Le log se souvient 30 jours, les fichiers survivent 7 jours. »**
  `logRetentionDuration` = 30 j ; `VACUUM` efface les fichiers retirés depuis plus de 7 j, et avec eux le time travel.
- **« Managed = Mort complète, External = Enveloppe seule. »**
  `DROP` d'une managée supprime aussi les fichiers (après 7 j) ; `DROP` d'une external ne supprime que les métadonnées.
- **« L'adresse la plus précise gagne. »** Schema > catalog > metastore pour la managed location.
  Comme une adresse postale : la rue l'emporte sur la ville.
- **« Standard = salle commune, Dedicated = bureau privé. »**
  R, RDD, GPU, ML runtime ne rentrent que dans le bureau privé.
- **« Classique = 2 factures, Serverless = 1 facture. »**
  DBU + VMs du cloud d'un côté ; DBU tout compris de l'autre.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 1 | Metastore UC par région | Un bibliothécaire par ville |
| 3 | Niveaux du namespace `catalog.schema.objet` | |
| 8 nov. 2023 | UC activé automatiquement pour les workspaces créés après | |
| 30 jours | `delta.logRetentionDuration` (historique du log) | Le log se souvient 30 j |
| 7 jours | `delta.deletedFileRetentionDuration`, seuil de `VACUUM` et du safety check | Une semaine |
| 7 jours | Récupération d'une table managée supprimée (`UNDROP`) ; réglable 0 h ou 7 à 30 j | Même semaine |
| ~1 Go | Taille cible des fichiers après `OPTIMIZE` | |
| 10 à 43 200 min | Plage de l'auto-termination d'un all-purpose | 43 200 min = 30 jours |
| 30 jours | Conservation d'un compute terminé (sauf pin, 100 max) | |
| 40 s / 150 s | Scale-down : job compute / all-purpose | |
| 2,5 h | Timeout d'exécution par défaut d'un notebook serverless | |
| 4–6 min | Démarrage d'un serverless job en mode standard | |
| 7 jours | Durée max d'un run serverless | |
| 2–6 s / ~4 min | Démarrage SQL warehouse serverless / pro et classic | |
| 10 min, min 5 (1 via API) | Auto stop d'un warehouse serverless | |
| 45 min, min 10 | Auto stop d'un warehouse pro ou classic | |
| 1 cluster / 10 requêtes | Règle de concurrence d'un SQL warehouse | |
| 2X-Small → 4X-Large | Tailles de SQL warehouse | |
| < 2 s | Requêtes que Photon n'accélère pas vraiment | |
| DBR 9.1 LTS | Photon coché par défaut sur le classique | |
| DBR 14.3 | Mode Auto → Dedicated si DBR plus ancien | |
| ~0,15 / ~0,22 / ~0,40 $ | Prix catalogue « à partir de » par DBU : Jobs / SQL / Interactive | Retenir l'ordre, pas les montants |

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
- Croire que **Photon** accélère une UDF Python ou du code RDD : ces étapes retombent sur Spark.
- Utiliser *No isolation shared* avec UC : mode legacy incompatible.
- Options « CSV + copies manuelles », « DBFS root » ou « DataFrames en mémoire » pour l'audit ou le rollback : toujours fausses. Rollback et historique → Delta ; droits et lignage → UC.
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
12. Coûts (les system tables sont réservées par défaut aux account admins : si la requête est refusée, passe cette étape) :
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
A nightly batch Python notebook must finish before 6 AM; it usually completes in 20 minutes and starts at 1 AM. The team wants no infrastructure to manage and the lowest cost. Which option fits best?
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
Chaque fiche détaillée liste ses propres sources ; voici les pages principales.
- https://docs.databricks.com/aws/en/getting-started/high-level-architecture — control plane, compute planes classique/serverless, account vs workspace, workspace storage
- https://docs.databricks.com/aws/en/resources/product-name-changes — renommages 2026 (Lakeflow pipeline, access modes, usage policy, OpenSharing, Data + AI Platform)
- https://docs.databricks.com/aws/en/delta/history — DESCRIBE HISTORY, time travel, rétentions 30 j / 7 j, RESTORE
- https://docs.databricks.com/aws/en/delta/vacuum — VACUUM, seuil 7 jours, Predictive Optimization
- https://docs.databricks.com/aws/en/optimizations/predictive-optimization — OPTIMIZE, VACUUM, ANALYZE, REFRESH INDEX ; tables managées uniquement ; SKU serverless jobs
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/ — UC, securables, activation auto après le 8 nov. 2023
- https://docs.databricks.com/aws/en/connect/unity-catalog/cloud-storage/managed-storage — managed locations metastore/catalog/schema, précédence
- https://docs.databricks.com/aws/en/tables/managed — tables managées, DROP / UNDROP 7 jours, external
- https://docs.databricks.com/aws/en/compute/ — panorama des offres de compute
- https://docs.databricks.com/aws/en/compute/serverless/limitations — limites du serverless
- https://docs.databricks.com/aws/en/jobs/run-serverless-jobs — performance-optimized vs standard, task types, usage policies
- https://docs.databricks.com/aws/en/compute/sql-warehouse/warehouse-types — serverless / pro / classic
- https://docs.databricks.com/aws/en/compute/sql-warehouse/create — taille, scaling, auto stop
- https://docs.databricks.com/aws/en/compute/photon — Photon, activation, limites
- https://docs.databricks.com/aws/en/admin/system-tables/serverless-billing — system.billing.usage, usage policies
- https://www.databricks.com/product/pricing — définition du DBU, facturation à la seconde, prix « à partir de »
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations — limites Free Edition
