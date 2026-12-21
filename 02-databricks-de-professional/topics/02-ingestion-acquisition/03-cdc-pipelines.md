# Pipelines CDC incrémentaux (cible Delta ou Iceberg) — Databricks DE Professional
> Fiche détaillée du sujet « CDC pipelines » de la mind map de [02 — Data Ingestion & Acquisition](../02-ingestion-acquisition.md). Section(s) du guide officiel : **Section 2 — Data Ingestion & Acquisition** (« *Configure incremental CDC pipelines using Lakeflow Pipelines with Delta or Iceberg as the target table format* »).

## L'essentiel en 5 lignes
- **AUTO CDC** (ex-`APPLY CHANGES`, même syntaxe, encore accepté mais plus recommandé) applique un flux de changements dans une **streaming table** : `KEYS` + `SEQUENCE BY` obligatoires, **SCD type 1 par défaut**, SCD 2 (`__START_AT`, `__END_AT`) ou `BITEMPORAL` ; pipeline **serverless** ou édition **Pro / Advanced**.
- **AUTO CDC FROM SNAPSHOT** (SQL **et** Python) dérive les changements en comparant des snapshots complets ; `WITH VERSION` pour enchaîner les versions, `ONCE` pour un backfill unique ; pas de `SEQUENCE BY`.
- **Désordre** : `SEQUENCE BY` (ou `STRUCT(col1, col2)` pour départager) remet les événements dans l'ordre ; valeurs de séquence `NULL` **non supportées**.
- **Cible Iceberg de pipeline** (`USING ICEBERG` / `format="iceberg"`) : streaming tables en **Beta**, MV en **Public Preview** ; **pas d'AUTO CDC**, pas de `REPLACE WHERE`/`REPLACE USING`, **pas de colonnes de partition** (liquid clustering), v3 par défaut, format figé à la création.
- **CDC + consommateurs Iceberg** : AUTO CDC vers une streaming table **Delta**, exposée en **Iceberg reads `IcebergCompatV3`** (`pipelines.externalMetadata.enabled = true`, DBR **17.3+**, clients Iceberg **v3**, **lecture seule**).

## AUTO CDC Delta
### Syntaxe SQL complète
```sql
CREATE OR REFRESH STREAMING TABLE customers_scd2;          -- cible Delta (défaut)

CREATE FLOW customers_cdc AS AUTO CDC INTO customers_scd2
FROM STREAM(customers_changes)
KEYS (customer_id)
IGNORE NULL UPDATES                                      -- optionnel : NULL entrant = garder l'existant
APPLY AS DELETE WHEN op = 'd'
APPLY AS TRUNCATE WHEN op = 't'                          -- SCD 1 seulement
SEQUENCE BY STRUCT(event_ts, lsn)                         -- départage par le 2e champ
COLUMNS * EXCEPT (op, event_ts, lsn)
STORED AS SCD TYPE 2
TRACK HISTORY ON * EXCEPT (last_login);                   -- SCD 2 : ne versionne pas sur ce champ
```
| Clause | Obligatoire | Défaut / règle |
|---|---|---|
| `KEYS (...)` | Oui | Clé (composite possible) qui identifie la ligne |
| `SEQUENCE BY` | Oui | Colonne triable, ou `STRUCT` (ordre par 1er champ, puis 2e…) ; `NULL` non supporté |
| `IGNORE NULL UPDATES [ON (cols) / ON * EXCEPT (cols)]` | Non | Par défaut, un `NULL` entrant **écrase** la valeur |
| `APPLY AS DELETE WHEN` | Non | SCD 2 : ligne fermée ; tombstones gérées par `pipelines.cdc.tombstoneGCThresholdInSeconds` |
| `APPLY AS TRUNCATE WHEN` | Non | Vide la cible ; **SCD type 1 uniquement** |
| `COLUMNS` | Non | Toutes les colonnes par défaut |
| `STORED AS` | Non | **`SCD TYPE 1`** par défaut ; `SCD TYPE 2` ; `BITEMPORAL` (exige `SYSTEM SEQUENCE BY`) |
| `TRACK HISTORY ON` | Non | Toutes les colonnes de sortie par défaut |
| `COLUMNS TO UPDATE col` | Non | Colonne `array<string>` des colonnes à mettre à jour par ligne (NULL explicites possibles) ; incompatible avec `IGNORE NULL UPDATES` |

### API Python
```python
from pyspark import pipelines as dp
from pyspark.sql.functions import col, expr, struct

dp.create_streaming_table("customers_scd2")
dp.create_auto_cdc_flow(
    target="customers_scd2",
    source="customers_changes",
    keys=["customer_id"],
    sequence_by=struct("event_ts", "lsn"),
    apply_as_deletes=expr("op = 'd'"),
    apply_as_truncates=expr("op = 't'"),          # SCD 1 seulement
    except_column_list=["op", "event_ts", "lsn"],
    stored_as_scd_type=2,                         # 1 par défaut
    track_history_except_column_list=["last_login"])
```
- Ancienne API `dlt.apply_changes` / `APPLY CHANGES INTO` : même signature, encore fonctionnelle. Sur l'examen, chercher **AUTO CDC** / `dp.create_auto_cdc_flow`.
- Angle « structure du code de pipeline » (décorateurs `@dp.table`, `@dp.temporary_view`, sinks, organisation des fichiers) : voir [01 — Pipelines](../01-code-python-sql/04-pipelines.md). Ici, l'angle est l'**ingestion CDC** et le **format de la cible**.

### Ce que produit la cible
- **SCD 1** : une ligne par clé, état le plus récent ; un événement plus ancien qui arrive en retard est **ignoré** s'il a une séquence inférieure à celle déjà appliquée.
- **SCD 2** : une ligne par version avec `__START_AT` / `__END_AT` (type de la colonne de séquence) ; version courante = `__END_AT IS NULL`. Nouvelle version **dès qu'une colonne change** (sauf colonnes exclues par `TRACK HISTORY`). Un événement en retard est **inséré à sa place** dans l'historique.
- **BITEMPORAL** : temps métier (`SEQUENCE BY`) + temps système (`SYSTEM SEQUENCE BY`). Pas de FROM SNAPSHOT, pas de flows combinés, pas de `TRACK HISTORY ON`, pas de `COLUMNS TO UPDATE`, pas d'`IGNORE NULL UPDATES`, pas de TRUNCATE ; **un seul** flow AUTO CDC par cible bitemporelle.
- Colonnes `NOT NULL` déclarées : deviennent nullables sauf si elles font partie d'une `PRIMARY KEY`. Les **expectations** s'évaluent sur la **ligne cible résultante**, pas sur l'événement entrant (voir [03 — Expectations](../03-data-manipulation/06-expectations.md)).
- Lire la cible en aval : lire son **change feed** (une cible AUTO CDC n'est pas append only).

### Prérequis et sources typiques
- Pipeline **serverless** ou édition **Pro** / **Advanced** (pas Core).
- La source doit être un **flux** (`STREAM(...)`, `spark.readStream`) : topic Kafka Debezium, **CDF** d'une table Delta ([01 — Formats](01-formats.md)), fichiers CDC déposés par un outil tiers (Auto Loader), tables produites par Lakeflow Connect.
- Plusieurs flows AUTO CDC peuvent écrire dans **la même** cible (sauf bitemporelle), avec des noms uniques et les **mêmes clés dans le même ordre**.

```sql
-- Debezium sur Kafka : extraire before/after/op
CREATE OR REFRESH STREAMING TABLE customers_changes AS
SELECT payload:after.customer_id::bigint AS customer_id,
       payload:after.name::string        AS name,
       payload:op::string                AS op,
       payload:ts_ms::bigint             AS event_ts
FROM (SELECT parse_json(CAST(value AS STRING)) AS payload
      FROM STREAM read_kafka(bootstrapServers => 'b1:9092', subscribe => 'dbz.public.customers',
                             startingOffsets => 'earliest'));
```
- Avec Debezium, un delete porte la clé dans `before` (pas `after`) : extraire la clé avec `coalesce(payload:after.customer_id, payload:before.customer_id)` (structure Debezium standard, à adapter au connecteur).

## FROM SNAPSHOT
### Quand l'utiliser
- La source ne fournit **que des snapshots complets** (export quotidien, table de référence sans CDC, lecture JDBC). AUTO CDC FROM SNAPSHOT « *compares snapshots to determine changes and then processes them* ».
- Sources possibles : une table Delta, des fichiers en stockage cloud, ou **JDBC directement**.

### Syntaxe
```sql
CREATE OR REFRESH STREAMING TABLE products;

CREATE FLOW products_snap AS AUTO CDC INTO products
FROM SNAPSHOT (SELECT * FROM main.landing.products_export)
KEYS (product_id)
STORED AS SCD TYPE 2;
```
```sql
-- Grammaire complète (référence SQL)
-- FLOW AUTO CDC [ ONCE ]
--   FROM SNAPSHOT ( snapshot_query )
--   [ WITH VERSION ( version_query ) ]
--   KEYS ( key [, ...] )
--   [ STORED AS { SCD TYPE 1 | SCD TYPE 2 } ]
--   [ TRACK HISTORY ON { ( columnList ) | * EXCEPT ( exceptColumnList ) } ]
```
```python
from typing import Optional, Tuple
from pyspark.sql import DataFrame

def next_snapshot(latest_version: Optional[int]) -> Optional[Tuple[DataFrame, int]]:
    v = 1 if latest_version is None else latest_version + 1
    path = f"/Volumes/main/landing/products/v={v}"
    if not exists(path):                # helper à écrire
        return None                     # aucun snapshot : fin de l'update
    return spark.read.parquet(path), v

dp.create_streaming_table("products")
dp.create_auto_cdc_from_snapshot_flow(
    target="products", source=next_snapshot,   # une table OU une fonction
    keys=["product_id"], stored_as_scd_type=2)
```
- Python : `source` = nom de table (snapshot relu à chaque update) **ou** fonction qui renvoie `(DataFrame, version)` ; renvoyer `None` termine l'update. Les versions sont stockées dans `__START_AT` / `__END_AT`.
- **`ONCE`** / `once=True` : backfill unique ; un flow `ONCE` terminé est sauté ensuite (rejoué en full refresh).
- **Sans `WITH VERSION`** : la requête snapshot ne sert qu'au chargement initial ; une update ultérieure non-`ONCE` sur une cible non vide échoue avec `AUTO_CDC_FROM_SNAPSHOT_NON_EMPTY_TARGET_WITHOUT_VERSION`.
- Pas de `WHERE` ni de `SEQUENCE BY` dans la forme snapshot.

### Combiner snapshot + flux (cible SCD 1)
- **Un** flow AUTO CDC FROM SNAPSHOT (backfill historique) + **un ou plusieurs** flows AUTO CDC (flux de changements), même cible **SCD type 1**, pipeline en mode **triggered**.
- Même clés dans le même ordre, version du snapshot et colonne de séquence **du même type exact** ; le flow snapshot ne définit pas d'expectations ; les flows AUTO CDC n'utilisent pas `IGNORE NULL UPDATES`.

## Iceberg sans AUTO CDC
### Créer des objets de pipeline en Iceberg
```sql
CREATE OR REFRESH STREAMING TABLE events_ice
USING ICEBERG
CLUSTER BY (event_date)                         -- jamais PARTITIONED BY
AS SELECT * FROM STREAM(events_bronze);

CREATE OR REFRESH MATERIALIZED VIEW daily_kpi_ice
USING ICEBERG
AS SELECT event_date, count(*) AS n FROM events_ice GROUP BY event_date;
```
```python
@dp.table(format="iceberg", cluster_by=["event_date"])   # "delta" ou "iceberg", insensible à la casse
def events_ice():
    return spark.readStream.table("events_bronze")
```

| Objet | Statut | Clients externes |
|---|---|---|
| **Streaming table Iceberg managée** | **Beta** | Lecture **et écriture** via Iceberg REST (« *External Iceberg clients can also read and write it* » ; mêmes règles que les autres tables managées de pipeline) |
| **MV Iceberg managée** | **Public Preview** | **Lecture seule** ; clients Iceberg **v3** via l'API REST ; `REPAIR TABLE <mv> SYNC METADATA` |

### Limites (citées par la doc)
- « *Managed Iceberg tables in pipelines don't support AUTO CDC, REPLACE WHERE, or REPLACE USING flows* ».
- « *Managed Iceberg tables in pipelines don't support partition columns. Use liquid clustering instead.* » Un client externe ne doit pas ajouter de partition spec : sinon les **full refresh échouent**.
- **v3 par défaut** ; v2 en mettant `'delta.enableRowTracking' = 'false'`. `'format-version' = '2'` sans désactiver le row tracking échoue ; row tracking désactivé + fonctionnalités v3 (deletion vectors, VARIANT) échoue ; **pas de downgrade** v3 → v2.
- **Pas de CDF legacy** : CDF **automatique**, qui exige Iceberg v3.
- Format **fixé à la création** : garder `USING ICEBERG` / `format="iceberg"` dans la définition.
- Prérequis : pipeline qui publie dans **Unity Catalog**, workspace conforme aux prérequis Iceberg managé ; **predictive optimization** recommandée (sinon dégradation des performances).

### Que faire si on veut du CDC **et** de l'Iceberg ?
1. AUTO CDC dans une streaming table **Delta** (défaut).
2. Exposer cette table aux moteurs Iceberg via **Iceberg reads V3** (section suivante).
3. Si un besoin Iceberg natif est imposé (écritures externes), garder les objets Iceberg en **append** (streaming table) ou en **MV**, et faire le CDC ailleurs.

## Iceberg reads V3
### Activer la lecture externe d'un objet de pipeline
```sql
CREATE OR REFRESH STREAMING TABLE customers_scd2
TBLPROPERTIES (
  'pipelines.externalMetadata.enabled'   = 'true',      -- toujours requis
  'delta.columnMapping.mode'             = 'name',
  'delta.enableRowTracking'              = 'true',
  'delta.universalFormat.enabledFormats' = 'iceberg',
  'delta.enableIcebergCompatV3'          = 'true');
```
- `pipelines.externalMetadata.enabled` peut aussi être une **configuration de pipeline** ; la propriété de table l'emporte. Les autres propriétés servent aux clients Iceberg modernes.
- Effet après un run (triggered) ou un redémarrage (continuous).
- **DBR 17.3+**, **default publishing mode** uniquement (le mode legacy doit être migré).
- Clients : Delta via les API UC (**Delta 4.0.0+**, deletion vectors) ; Iceberg via l'API **Iceberg REST** (spec **v3**).
- Privilèges du lecteur : **`EXTERNAL USE SCHEMA`** sur le schéma + `SELECT` sur la table.
- « *External writes to pipeline datasets are not supported* » : **lecture seule**.
- Limites : pas d'accès par chemin, pas de row filters / column masks, pas de time travel, pas de lectures Microsoft Fabric ; *catalog commits* à désactiver d'abord.
- Métadonnées périmées : `REPAIR TABLE <cat>.<sch>.<t> SYNC METADATA` (privilège `MODIFY`, DBR 17.3+) ; reset « soft » en DBR 18 LTS+ (`spark.databricks.dlt.externalMetadata.retryWithResnapshot.enabled`), reset « hard » via `pipelines.externalMetadata.postFlow.truncate.tableNames`.
- La doc ne mentionne pas explicitement la combinaison AUTO CDC + Iceberg reads V3 sur la même streaming table (à vérifier) ; c'est néanmoins le schéma de réponse attendu puisque la cible AUTO CDC est une streaming table Delta.

### V2 ou V3 ?
| | `IcebergCompatV2` (Iceberg reads classiques) | `IcebergCompatV3` |
|---|---|---|
| Tables Delta « normales » | Oui (DBR 14.3 LTS+ en écriture) | Oui |
| Streaming tables / MV | **Non** (« *can't be enabled on materialized views or streaming tables* ») | **Oui** (avec `pipelines.externalMetadata.enabled`) |
| Deletion vectors | **Incompatibles** | Supportés (Iceberg v3) |
| Clients | Iceberg v2 | Iceberg **v3** |

## Tableaux de comparaison / de décision
| Énoncé | Réponse |
|---|---|
| Flux Debezium, historique complet | AUTO CDC `STORED AS SCD TYPE 2` vers streaming table Delta |
| Événements en désordre, égalités de timestamp | `SEQUENCE BY STRUCT(ts, lsn)` |
| Mises à jour partielles (colonnes absentes = NULL) | `IGNORE NULL UPDATES` (ou `COLUMNS TO UPDATE` si NULL explicites voulus) |
| Ne pas créer de version SCD 2 quand seul `last_login` change | `TRACK HISTORY ON * EXCEPT (last_login)` |
| Export complet quotidien sans CDC | AUTO CDC FROM SNAPSHOT (+ `WITH VERSION` / fonction Python) |
| Backfill historique puis flux continu | FROM SNAPSHOT `ONCE` + AUTO CDC, cible SCD 1, mode triggered |
| Trino doit lire la table SCD 2 en Iceberg | Delta + Iceberg reads **V3** + `EXTERNAL USE SCHEMA` |
| Table de pipeline en Iceberg natif écrite par Spark OSS | Streaming table `USING ICEBERG` (append, Beta), pas d'AUTO CDC |
| Agrégats Iceberg pour des clients externes | MV `USING ICEBERG` (Public Preview, lecture seule) |

| | Streaming table Delta | Streaming table Iceberg | Delta + Iceberg reads V3 |
|---|---|---|---|
| AUTO CDC | **Oui** | **Non** | Oui (cible Delta) |
| Partitions | Oui (liquid clustering recommandé) | **Non** | Comme Delta |
| Clients Iceberg externes | Non | Lecture + écriture | **Lecture seule** |
| Statut | GA | Beta | DBR 17.3+ |

## Pièges d'examen
- **`STORED AS SCD TYPE 2` sans `SEQUENCE BY`** : `SEQUENCE BY` est obligatoire pour AUTO CDC (seule la forme FROM SNAPSHOT s'en passe).
- **`APPLY AS TRUNCATE WHEN` avec SCD 2** : TRUNCATE n'existe qu'en SCD 1.
- **Croire qu'AUTO CDC FROM SNAPSHOT est Python only** : SQL **et** Python.
- **AUTO CDC vers une streaming table `USING ICEBERG`** : non supporté.
- **`PARTITIONED BY` sur une table Iceberg de pipeline** : refusé, utiliser `CLUSTER BY`.
- **Iceberg reads `IcebergCompatV2` sur une streaming table ou une MV** : refusé, il faut `IcebergCompatV3` + `pipelines.externalMetadata.enabled`.
- **Client externe qui écrit dans un dataset de pipeline exposé par Iceberg reads** : non supporté (lecture seule). À ne pas confondre avec une streaming table Iceberg **managée**, que les clients externes peuvent écrire.
- **Pipeline Core** pour AUTO CDC : il faut serverless, Pro ou Advanced.
- **Séquence NULL** dans les événements : non supportée, filtrer ou dériver une séquence.
- **Lire une cible AUTO CDC en streaming comme une table append only** : lire son change feed.

## Questions flash
1. Quelles clauses sont obligatoires dans un flow AUTO CDC ?
<details><summary>Réponse</summary>

`KEYS` et `SEQUENCE BY` (plus la source `FROM STREAM(...)` et la cible).
</details>

2. Type SCD par défaut d'AUTO CDC ?
<details><summary>Réponse</summary>

**SCD type 1**.
</details>

3. Comment départager deux événements de même timestamp ?
<details><summary>Réponse</summary>

`SEQUENCE BY STRUCT(timestamp_col, id_col)` : tri par le premier champ, puis le second en cas d'égalité.
</details>

4. Que fait `TRACK HISTORY ON * EXCEPT (col)` ?
<details><summary>Réponse</summary>

En SCD 2, un changement limité à `col` ne crée pas de nouvelle version historique.
</details>

5. Quand utiliser AUTO CDC FROM SNAPSHOT, et que se passe-t-il sans `WITH VERSION` ?
<details><summary>Réponse</summary>

Quand la source ne livre que des snapshots complets. Sans `WITH VERSION`, la requête ne sert qu'au chargement initial ; une update ultérieure sur une cible non vide (hors `ONCE`) échoue (`AUTO_CDC_FROM_SNAPSHOT_NON_EMPTY_TARGET_WITHOUT_VERSION`).
</details>

6. Statut des streaming tables et des MV Iceberg managées dans les pipelines ?
<details><summary>Réponse</summary>

Streaming tables : **Beta**. MV : **Public Preview**.
</details>

7. Trois flows interdits sur une table Iceberg de pipeline ?
<details><summary>Réponse</summary>

`AUTO CDC`, `REPLACE WHERE`, `REPLACE USING`.
</details>

8. Propriété toujours requise pour rendre une streaming table lisible par des clients externes ?
<details><summary>Réponse</summary>

`pipelines.externalMetadata.enabled = true` (+ `IcebergCompatV3`, column mapping `name`, row tracking, `universalFormat.enabledFormats = iceberg` pour les clients Iceberg), DBR 17.3+.
</details>

9. Version Iceberg par défaut d'une nouvelle table Iceberg de pipeline, et comment obtenir une v2 ?
<details><summary>Réponse</summary>

**v3** ; v2 avec `'delta.enableRowTracking' = 'false'`. Pas de downgrade v3 → v2 ensuite.
</details>

10. Prérequis d'édition pour AUTO CDC ?
<details><summary>Réponse</summary>

Pipeline **serverless**, ou édition **Pro** / **Advanced**.
</details>

## Sources
- https://docs.databricks.com/aws/en/ldp/cdc — AUTO CDC, remplacement d'APPLY CHANGES, FROM SNAPSHOT (SQL + Python), bitemporal, flows combinés, séquence STRUCT, NULL non supporté, prérequis
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-streaming-table-auto-cdc — grammaire complète, `IGNORE NULL UPDATES`, TRUNCATE SCD 1 only, `COLUMNS TO UPDATE`, `ONCE`, `WITH VERSION`, défauts
- https://docs.databricks.com/aws/en/ldp/managed-iceberg — streaming tables Iceberg (Beta), MV (Public Preview), pas d'AUTO CDC ni de partitions, v3 par défaut, accès externe
- https://docs.databricks.com/aws/en/external-access/external-for-pipelines — Iceberg reads sur ST/MV, propriétés, DBR 17.3+, `EXTERNAL USE SCHEMA`, lecture seule, `REPAIR TABLE ... SYNC METADATA`
- https://docs.databricks.com/aws/en/delta/iceberg-reads — `IcebergCompatV2` interdit sur ST/MV, incompatibilité deletion vectors
- https://docs.databricks.com/aws/en/iceberg/ — tables Iceberg managées, REST catalog
