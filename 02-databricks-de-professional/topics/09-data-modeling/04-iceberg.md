# Iceberg — Databricks DE Professional
> Fiche détaillée du sujet « Iceberg » de la mind map de [09 — Data Modeling](../09-data-modeling.md). Section(s) du guide officiel : **Section 9 — Data Modeling** (objectif 1 : « Design scalable **Delta/Iceberg** table layouts for large data assets… »).

## L'essentiel en 5 lignes
- **Table Iceberg managée UC** : `CREATE TABLE ... USING ICEBERG`, **DBR 16.4 LTS+**, serverless requis pour la maintenance des métadonnées ; lecture **et écriture** par moteurs externes via l'**Iceberg REST Catalog** (credential vending).
- Layout : **Liquid Clustering seulement** ; `PARTITIONED BY (col)` est **interprété comme des clés de clustering** ; transformations `years()`, `months()`, `days()`, `hours()`, `bucket()` **non supportées** ; évolution de partition **seulement par un moteur externe**.
- Versions de spec **v1, v2, v3** ; création en Databricks SQL = **v2 par défaut** (`'format-version' = 3` pour v3), pipelines Lakeflow = **v3 par défaut**. v3 (DBR **18 LTS+**) : **deletion vectors**, row tracking, row-level concurrency, `VARIANT`, `CLUSTER BY AUTO`.
- **Iceberg reads (UniForm)** : une table **Delta** génère aussi des métadonnées Iceberg ; les clients Iceberg la **lisent seulement** ; incompatible avec les deletion vectors en IcebergCompatV2.
- **Table Iceberg étrangère** (Glue, HMS, Snowflake Horizon…) via Lakehouse Federation : **lecture seule** dans Databricks ; pipelines Lakeflow `USING ICEBERG` (**Beta**) : pas de partition, pas d'`AUTO CDC`.

## Les 4 visages d'Iceberg sur Databricks
| Type | Format physique | Écrit par Databricks | Écrit par moteurs externes | Lu par clients Iceberg |
|---|---|---|---|---|
| **Table Iceberg managée UC** | Iceberg (Parquet) | Oui | **Oui** (Iceberg REST Catalog) | Oui |
| **Iceberg reads / UniForm** | Delta + métadonnées Iceberg | Oui (Delta) | Non | **Oui, lecture seule** |
| **Table Iceberg étrangère** | Iceberg, catalog externe | **Non** (lecture seule) | Oui (dans leur catalog) | Oui |
| **Dataset Iceberg de pipeline** (Beta) | Iceberg managé | Oui (pipeline) | Non pour les MV | Oui |

- Format de fichiers : **Parquet uniquement** ; compression **Zstd** par défaut (non modifiable sur Iceberg managé).
- Client Iceberg **1.9.2+** recommandé pour lire/écrire dans Unity Catalog.
- Prérequis général : workspace **Unity Catalog**, **DBR 16.4 LTS+** ; pour les tables managées, **serverless** avec accès réseau au stockage, et une région supportant Predictive Optimization.

## Managed USING ICEBERG
### Création
```sql
-- Table Iceberg managée UC (v2 par défaut en Databricks SQL)
CREATE TABLE prod.gold.events_ice (
  event_id   BIGINT,
  event_date DATE,
  country    STRING,
  amount     DECIMAL(18,2)
)
USING ICEBERG
CLUSTER BY (event_date, country);

-- Table v3 explicite
CREATE OR REPLACE TABLE prod.gold.events_ice_v3 (c1 INT)
USING ICEBERG
TBLPROPERTIES ('format-version' = 3);

DESCRIBE DETAIL prod.gold.events_ice;
```
- Sans `USING ICEBERG`, `CREATE TABLE` crée une table **Delta** (format par défaut).
- Création possible depuis DBR / Databricks SQL, depuis un **pipeline Lakeflow**, ou par un **moteur externe** via l'Iceberg REST Catalog.
- Catalog Explorer affiche *Type* « Managed » et *Data source* « Iceberg ».

### Supporté sur les tables Iceberg managées
| Fonctionnalité | Détail |
|---|---|
| Liquid Clustering | Seul layout supporté |
| Predictive Optimization | Activé par défaut ; lance `OPTIMIZE` (compaction + clustering) et optimise les métadonnées |
| `OPTIMIZE` / `OPTIMIZE FULL` | `FULL` : DBR 16.4 LTS+ ; `FULL WHERE` : DBR 18.1+ |
| Materialized views incrémentales, streaming tables | MV Iceberg managées en **Public Preview** |
| Transactions multi-instructions | Oui |
| `DEEP CLONE` | Oui ; **pas de shallow clone** |
| Évolution de partition (`ADD/DROP/REPLACE PARTITION FIELD`) | **Uniquement** via un moteur Iceberg externe |

### Non supporté
- Iceberg v2 : *position deletes* et *equality deletes*.
- Branches et tags (seule la branche `main` en lecture de table étrangère).
- **Sort orders** : les écritures ne suivent pas l'ordre de tri Iceberg ; utiliser Liquid Clustering.
- Types : `UUID`, `Fixed(L)`, `TIME`, `STRUCT` imbriqué avec champs obligatoires ; `BINARY` comme partition.
- Changer le codec de compression, colonnes générées Delta, **contraintes**, collation ; certaines propriétés sont gérées par UC.
- Accès **par chemin** (contourne UC) ; `ZORDER`.
- v3 : clients externes ne peuvent pas committer d'*equality delete files* ; `DELETE`/`UPDATE`/`MERGE` externes en **copy-on-write** ou en **deletion vectors**.

### Accès externe
- **Iceberg REST Catalog** de Unity Catalog : lecture, écriture et création par Spark, Flink, Trino, Kafka…
- **Credential vending** : UC délivre des identifiants de stockage **temporaires et limités** ; non supporté sur les workspaces utilisant le *default storage*.
- Les moteurs externes peuvent aussi interroger des **vues UC** sur des tables Iceberg.

## Liquid seulement
- Seul **Liquid Clustering** organise une table Iceberg managée.
- `PARTITIONED BY (c1)` (depuis Databricks ou un moteur externe) : les colonnes deviennent des **clés de clustering**. Aucune conversion nécessaire.
- Transformations d'expression **non supportées** : `years()`, `months()`, `days()`, `hours()`, `bucket()`. Une transformation `bucket` posée par un moteur externe est **abandonnée** et sa colonne sert de clé.
- Depuis un moteur externe :
```sql
-- Exécuté par un moteur Iceberg externe (Spark OSS, Trino...)
ALTER TABLE main.schema.icebergTable ADD PARTITION FIELD c2;    -- ajoute c2 comme clé de clustering
ALTER TABLE main.schema.icebergTable DROP PARTITION FIELD c2;   -- retire la clé
```
- Clustering sur une table **v2 existante** : désactiver d'abord **deletion vectors** et **row tracking** (non supportés en v2) ; en **v3**, inutile.
- `CLUSTER BY AUTO` : Iceberg managé **v3** seulement, DBR 18 LTS+ (pas v2).
- Pour le détail des clés (4 max, filtres et FK, `OPTIMIZE FULL`), voir [02 — Liquid Clustering](02-liquid-clustering.md).

## v3 deletion vectors
### Ce qu'apporte la v3
| Fonctionnalité v3 | Intérêt |
|---|---|
| **Deletion vectors** | Suppressions ligne à ligne sans réécrire les fichiers (activés par défaut sur une nouvelle table v3) |
| **Row lineage / row tracking** | Suivi incrémental des changements (MV incrémentales, CDF automatique) |
| **Row-level concurrency** | Moins de conflits entre écritures et clustering |
| `VARIANT` | Semi-structuré |
| `GEOMETRY`, `GEOGRAPHY` | Géospatial |
| *Write defaults* (`DEFAULT 'active'`) | Valeur par défaut à l'insertion (pas d'*initial defaults*) |

- Prérequis : **DBR 18 LTS+**.
- Non supportés en v3 : *initial defaults*, type *unknown*, timestamps à la nanoseconde, transformations multi-arguments.

### Monter et descendre de version
```sql
-- Upgrade d'une table Iceberg existante (exécuté depuis Databricks)
ALTER TABLE prod.gold.events_ice SET TBLPROPERTIES ('format-version' = 3);
-- Activer les DV ou ajouter une colonne VARIANT/GEOMETRY/GEOGRAPHY upgrade aussi vers v3
-- (propriété montrée par la doc en CREATE ; forme ALTER à vérifier)
ALTER TABLE prod.gold.events_ice SET TBLPROPERTIES ('iceberg.enableDeletionVectors' = 'true');
```
- L'upgrade doit être fait **depuis Databricks** : un moteur externe peut **créer** une table v3 mais pas upgrader une table existante.
- Downgrade v3 → v2 : seulement par `RESTORE TABLE ... TO VERSION AS OF` vers une version antérieure, avec `spark.databricks.delta.restore.protocolDowngradeAllowed = true` temporairement. En pipeline, le downgrade n'est **pas supporté**.
- Predictive Optimization et liquid : passer en **v3** réduit les conflits (DV + row tracking).

### Pipelines Lakeflow (Beta)
```sql
CREATE OR REFRESH STREAMING TABLE orders_raw
USING ICEBERG
CLUSTER BY (order_date)
AS SELECT * FROM STREAM read_files('/Volumes/prod/raw/orders/');

CREATE OR REFRESH MATERIALIZED VIEW orders_daily
USING ICEBERG
AS SELECT order_date, SUM(amount) AS revenue FROM orders_raw GROUP BY order_date;
```
```python
from pyspark import pipelines as dp

@dp.table(name="orders_raw", format="iceberg", cluster_by=["order_date"])
def orders_raw():
    return spark.readStream.table("prod.bronze.orders")
```
| Règle | Détail |
|---|---|
| Statut | Tables Iceberg managées en pipeline : **Beta** ; MV Iceberg managées : **Public Preview** |
| Publication | Pipeline publiant dans **Unity Catalog** |
| Version par défaut | **v3** ; `'delta.enableRowTracking' = 'false'` crée une v2 ; `'format-version' = '2'` sans désactiver le row tracking **échoue** |
| Interdit | **Colonnes de partition** (utiliser `CLUSTER BY`), flows **`AUTO CDC`**, `REPLACE WHERE`, `REPLACE USING`, CDF legacy (CDF automatique en v3) |
| Format | Fixé à la création : garder `USING ICEBERG` / `format="iceberg"` dans les définitions suivantes |
| MV Iceberg | Lecture seule pour les clients externes ; `REPAIR TABLE <mv> SYNC METADATA` (ou PO) pour synchroniser les métadonnées |
| Recommandé | Predictive Optimization (sinon les performances se dégradent) |

## UniForm lecture
### Iceberg reads
- Nom actuel dans la doc : **Iceberg reads** (fondé sur **Universal Format / UniForm**). DBR **14.3 LTS+**.
- Une table **Delta** génère **en plus** des métadonnées Iceberg : une seule copie des fichiers Parquet sert les deux formats.
- Les clients Iceberg **lisent seulement** ; toutes les écritures passent par Delta.

```sql
-- Nouvelle table
CREATE TABLE prod.gold.sales_uniform (c1 INT) TBLPROPERTIES (
  'delta.columnMapping.mode'             = 'id',
  'delta.enableIcebergCompatV2'          = 'true',
  'delta.universalFormat.enabledFormats' = 'iceberg'
);

-- Table existante avec deletion vectors : REORG
REORG TABLE prod.gold.sales APPLY (UPGRADE UNIFORM(ICEBERG_COMPAT_VERSION=2));

-- Variante v3 (supporte les deletion vectors)
CREATE OR REPLACE TABLE prod.gold.sales_v3 (c1 INT) TBLPROPERTIES (
  'delta.universalFormat.enabledFormats' = 'iceberg',
  'delta.enableIcebergCompatV3'          = 'true'
);
```

### Règles
| Point | Règle |
|---|---|
| Tables | Enregistrées dans **UC**, managées ou externes, accès **par nom** (pas par chemin) |
| Prérequis | **Column mapping** activé (`name` sur une table existante, DBR 15.4 LTS+), reader ≥ 2, writer ≥ 7, écritures en DBR 14.3 LTS+ |
| Deletion vectors | **Incompatibles** avec IcebergCompatV2 (REORG pour les purger) ; supportés en **IcebergCompatV3** |
| Génération | **Asynchrone** après le commit Delta, sur le même compute ; une seule à la fois ; commits fréquents regroupés |
| Versions | Numéros et timestamps Delta et Iceberg **non alignés** ; champs `converted_delta_version`, `converted_delta_timestamp` |
| Réparation | `MSCK REPAIR TABLE <t> SYNC METADATA` (synchrone) |
| Vérifier | `DESCRIBE EXTENDED` (section « Delta Uniform Iceberg ») ou `SHOW TBLPROPERTIES` |
| Désactiver | `ALTER TABLE t UNSET TBLPROPERTIES ('delta.universalFormat.enabledFormats')` ; column mapping et IcebergCompatV2 restent |
| MV / streaming tables | Pas d'IcebergCompatV2 ; **IcebergCompatV3** pour l'accès Iceberg aux datasets de pipeline |
| CDF | Le CDF legacy fonctionne pour Delta, pas pour Iceberg |
| VACUUM | Nettoie aussi les vieilles métadonnées Iceberg (`VACUUM t FULL`, DBR 17.2+) ; PO le fait automatiquement |

- Accès client : UC comme **catalog Iceberg** (REST) ; clients par chemin (ex. BigQuery) : fichier `<table-path>/metadata/<version>-<uuid>.metadata.json`, rafraîchissements manuels.
- Les destinataires **OpenSharing** peuvent lire ces tables comme Iceberg via l'API Iceberg REST Catalog.

### L'angle « formats et partage » (topic 02)
Le topic 02 traite les formats ouverts et le partage (OpenSharing, fédération de catalogs) : voir [02 — Formats](../02-ingestion-acquisition/01-formats.md), [02 — OpenSharing](../02-ingestion-acquisition/05-opensharing.md) et [02 — Fédération](../02-ingestion-acquisition/07-federation.md).

## Tables étrangères
- Catalogs externes (AWS Glue, Hive metastore, Snowflake Horizon…) exposés par **Lakehouse Federation**.
- **Lecture seule** dans Databricks, support limité de la plateforme.
- Time travel : seulement sur des snapshots **déjà lus** par Databricks ; pas d'évolution de partition ; une transformation `bucket` peut ralentir les filtres conditionnels.
- Sources de MV : lisibles, mais **pas de refresh incrémental** depuis une table Iceberg étrangère.

## Tableaux de comparaison / de décision
| Besoin | Choix |
|---|---|
| Un moteur externe (Trino, Flink) doit **écrire** dans la table, gouvernée par UC | **Table Iceberg managée UC** |
| Les clients Iceberg doivent seulement **lire** une table Delta existante | **Iceberg reads (UniForm)** |
| Lire une table Iceberg d'un catalog Glue sans la copier | **Table étrangère** (fédération), lecture seule |
| Pipeline Lakeflow dont la sortie doit être Iceberg | `USING ICEBERG` (Beta), sans partition ni `AUTO CDC` |
| Besoin de deletion vectors côté Iceberg | **v3** (DBR 18 LTS+) ou IcebergCompatV3 |
| Pruning temporel sur Iceberg managé | `CLUSTER BY (event_date)`, pas `days(ts)` |

| | Delta managée | Iceberg managée |
|---|---|---|
| Layout | Liquid (ou partition, déconseillé) | **Liquid seulement** |
| ZORDER | Oui (hors liquid) | Non |
| Contraintes | `NOT NULL`, `CHECK`, PK/FK informatives | **Non supportées** |
| Shallow clone | Oui | Non (deep clone seulement) |
| Écriture externe | Unity REST API (catalog commits) | **Iceberg REST Catalog** |
| Version par défaut | — | v2 (SQL) / v3 (pipeline) |

## Pièges d'examen
- **`PARTITIONED BY (days(event_ts))` ou `bucket()`** sur Iceberg managé : non supporté ; Liquid Clustering sur la colonne.
- **Évolution de partition en Databricks SQL** : seulement par un moteur Iceberg externe.
- **Écrire dans une table UniForm depuis Trino** : Iceberg reads est **lecture seule** côté Iceberg.
- **Écrire dans une table Iceberg étrangère** depuis Databricks : lecture seule.
- **UniForm (IcebergCompatV2) sur une table avec deletion vectors** sans `REORG` : incompatible.
- **Activer le clustering sur une Iceberg v2 existante** sans désactiver DV et row tracking : échec.
- **`AUTO CDC` vers une streaming table Iceberg** en pipeline : non supporté.
- **Supposer qu'une table créée en SQL est v3** : v2 par défaut, `'format-version' = 3` pour v3.
- **`ZORDER BY`** sur Iceberg : non supporté.
- **Contrainte `CHECK` ou PK** sur une table Iceberg managée : non supporté.

## Questions flash
1. Quel layout est supporté sur une table Iceberg managée UC ?
<details><summary>Réponse</summary>

**Liquid Clustering uniquement** ; `PARTITIONED BY (col)` est interprété comme clés de clustering.
</details>

2. Runtime minimal pour les tables Iceberg managées ? pour la v3 ?
<details><summary>Réponse</summary>

**DBR 16.4 LTS+** ; v3 (deletion vectors, row tracking) : **DBR 18 LTS+**.
</details>

3. Version Iceberg par défaut d'une table créée en Databricks SQL ? en pipeline ?
<details><summary>Réponse</summary>

**v2** en SQL (`'format-version' = 3` pour v3) ; **v3** en pipeline Lakeflow.
</details>

4. Comment un moteur externe écrit-il dans une table Iceberg managée ?
<details><summary>Réponse</summary>

Via l'**Iceberg REST Catalog** de Unity Catalog, avec **credential vending** (identifiants temporaires).
</details>

5. Iceberg reads (UniForm) : qui écrit, qui lit ?
<details><summary>Réponse</summary>

Databricks écrit en **Delta** ; les clients Iceberg **lisent seulement** les métadonnées Iceberg générées de façon asynchrone.
</details>

6. Pourquoi UniForm échoue-t-il sur une table avec deletion vectors ?
<details><summary>Réponse</summary>

IcebergCompatV2 ne supporte pas les DV : `REORG TABLE ... APPLY (UPGRADE UNIFORM(ICEBERG_COMPAT_VERSION=2))` les purge, ou passer en IcebergCompatV3.
</details>

7. Deux limites d'une streaming table `USING ICEBERG` en pipeline ?
<details><summary>Réponse</summary>

Pas de **colonnes de partition** (utiliser `CLUSTER BY`) et pas de flow **`AUTO CDC`** (ni `REPLACE WHERE`).
</details>

8. Une table Iceberg Glue fédérée peut-elle être modifiée par un `MERGE` Databricks ?
<details><summary>Réponse</summary>

Non : les tables Iceberg **étrangères** sont en **lecture seule** dans Databricks.
</details>

9. Que faire avant d'activer le clustering sur une table Iceberg v2 existante ?
<details><summary>Réponse</summary>

Désactiver **deletion vectors** et **row tracking** (ou passer en v3, qui les supporte).
</details>

10. Qui peut upgrader une table Iceberg managée en v3 ?
<details><summary>Réponse</summary>

**Databricks** uniquement (propriété `format-version` ou activation d'une fonctionnalité v3) ; un moteur externe peut créer une v3 mais pas upgrader.
</details>

## Sources
- https://docs.databricks.com/aws/en/iceberg/ — types de tables, versions v1-v3, supporté / non supporté, REST Catalog, credential vending
- https://docs.databricks.com/aws/en/tables/managed — `USING iceberg`, v2 par défaut, v3 en pipeline, deep clone seulement
- https://docs.databricks.com/aws/en/iceberg/iceberg-v3 — fonctionnalités v3, DBR 18 LTS+, upgrade / downgrade
- https://docs.databricks.com/aws/en/ldp/managed-iceberg — pipelines `USING ICEBERG` (Beta), limites, versions
- https://docs.databricks.com/aws/en/delta/uniform — Iceberg reads, propriétés, REORG, limites, IcebergCompatV3
- https://docs.databricks.com/aws/en/delta/clustering — clés de clustering depuis les partitions Iceberg, v2/v3, ADD/DROP PARTITION FIELD
- https://docs.databricks.com/aws/en/tables/automatic-liquid-clustering — `CLUSTER BY AUTO` Iceberg v3 seulement
- https://docs.databricks.com/aws/en/optimizations/incremental-refresh — sources Iceberg managées v2/v3 pour MV incrémentales, tables étrangères non incrémentales
