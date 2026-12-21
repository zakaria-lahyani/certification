# Liquid Clustering — Databricks DE Associate
> Fiche détaillée du sujet « Liquid Clustering » de la mind map de [06 — Troubleshooting et optimisation](../06-troubleshooting-optimization.md). Section(s) du guide officiel : **6.4** *Understand the features of Liquid Clustering and predictive optimization*.

## L'essentiel en 5 lignes
- **Principe** : ranger physiquement les données selon des clés modifiables, pour que les requêtes sautent les fichiers inutiles. Remplace le partitionnement et `ZORDER`.
- `CLUSTER BY (c1, …)` : **4 clés maximum**, ordre indifférent, **incompatible** avec `PARTITIONED BY` et `ZORDER`.
- Changer les clés **ne réécrit rien** ; **`OPTIMIZE … FULL`** (DBR 16.0+) reclusterise l'historique. `OPTIMIZE` simple est **incrémental**.
- **`CLUSTER BY AUTO`** : clés choisies d'après l'historique des requêtes. Conditions : table **managée UC**, **DBR 15.4 LTS+**, **Predictive Optimization** activée.
- Recommandé pour **toutes les nouvelles tables**, y compris streaming tables et materialized views. Avec Predictive Optimization, `OPTIMIZE` tourne tout seul.

## Le problème que résout le liquid clustering

| Technique | Limite |
|---|---|
| Partitionnement (`PARTITIONED BY`) | Clé figée (changer = réécrire la table) ; forte cardinalité = petits fichiers ; partitions déséquilibrées |
| `ZORDER BY` | Pas incrémental : chaque `OPTIMIZE ZORDER` réécrit les données concernées ; colonnes à repréciser à chaque fois ; perd en efficacité avec beaucoup de colonnes |
| **Liquid clustering** | Clés modifiables sans réécriture, clustering incrémental, adapté à la forte cardinalité et au skew, écritures concurrentes facilitées |

**Principe** : les données sont regroupées physiquement selon les clés de clustering. Les **statistiques min/max par fichier** permettent au moteur de **sauter les fichiers** (data skipping) qui ne peuvent pas contenir les valeurs filtrées. On le vérifie dans le query profile : l'icône de filtre du scan indique le pourcentage de fichiers élagués.

## Prérequis et versions

| Fonction | Version minimale |
|---|---|
| GA pour les tables Delta | DBR **15.4 LTS** |
| GA pour les tables Iceberg managées | DBR 16.4 LTS |
| **Écrire** dans une table clusterisée | DBR **13.3 LTS** |
| Lancer le clustering par `OPTIMIZE` | DBR 13.3 LTS (17.3 LTS recommandé pour les grosses tables) |
| **`OPTIMIZE … FULL`** | DBR **16.0** |
| `OPTIMIZE … FULL WHERE <prédicat>` | DBR 18.1 |
| API DataFrame / DeltaTable (`clusterBy`) | DBR 14.3 LTS (DataFrameWriterV2 : 14.2) |
| Créer une table clusterisée par une écriture Structured Streaming | DBR 16.4 LTS |
| Convertir une table partitionnée (`REPLACE PARTITIONED BY WITH CLUSTER BY`) | DBR 18.1 |
| `CLUSTER BY AUTO` (Delta managée UC) | DBR **15.4 LTS** |
| Hierarchical clustering | DBR 17.1 |

- Une table clusterisée utilise **writer version 7 / reader version 3**. Le protocole ne peut pas être rétrogradé : un client qui ne supporte pas ces versions ne peut pas lire la table.
- Toute **lecture** est possible par un client Delta qui supporte les **deletion vectors**.
- Les tables créées avec clustering à partir du DBR 14.1 utilisent le **checkpoint V2** par défaut.
- Le liquid clustering marche sur les tables **managées et externes** ; c'est `CLUSTER BY AUTO` (et Predictive Optimization) qui exige une table **managée UC**.

## Syntaxe SQL
```sql
-- Table vide
CREATE TABLE main.silver.events (event_id BIGINT, customer_id INT, event_date DATE, event_type STRING)
CLUSTER BY (customer_id, event_date);

-- CTAS : CLUSTER BY se place après le nom de la table, pas dans le SELECT
CREATE TABLE main.silver.events_2026 CLUSTER BY (customer_id)
AS SELECT * FROM main.bronze.events WHERE year(event_date) = 2026;

-- Copier la structure (clés comprises)
CREATE TABLE main.silver.events_copy LIKE main.silver.events;

-- Activer ou changer les clés sur une table existante (non partitionnée)
ALTER TABLE main.silver.events CLUSTER BY (event_type, event_date);

-- Désactiver : ne réécrit rien, les OPTIMIZE suivants n'utilisent plus de clés
ALTER TABLE main.silver.events CLUSTER BY NONE;

-- Automatique
CREATE OR REPLACE TABLE main.gold.kpis (day DATE, region STRING, revenue DOUBLE) CLUSTER BY AUTO;
ALTER TABLE main.gold.kpis CLUSTER BY AUTO;

-- Voir les clés
DESCRIBE DETAIL main.silver.events;      -- colonne clusteringColumns
DESCRIBE TABLE main.silver.events;       -- section « Clustering Information »
SHOW TBLPROPERTIES main.gold.kpis;       -- clusterByAuto = true
```

## Syntaxe Python
```python
# DataFrameWriter (DBR 14.3 LTS+)
df.write.clusterBy("customer_id", "event_date").saveAsTable("main.silver.events")

# DataFrameWriterV2
df.writeTo("main.silver.events").using("delta").clusterBy("customer_id").create()

# DeltaTable builder
from delta.tables import DeltaTable
(DeltaTable.create(spark).tableName("main.silver.events")
   .addColumn("customer_id", "INT").addColumn("event_date", "DATE")
   .clusterBy("customer_id").execute())

# Structured Streaming (création de la table : DBR 16.4 LTS+)
(stream_df.writeStream.clusterBy("customer_id")
   .option("checkpointLocation", "/Volumes/main/silver/chk/events")
   .toTable("main.silver.events"))

# Automatique (API Python : DBR 16.4 LTS+)
df.write.option("clusterByAuto", "true").saveAsTable("main.gold.kpis")
```

## Choisir les clés
- **Jusqu'à 4 clés.** Sur une table de moins de 10 To, trop de clés peut dégrader les filtres sur une seule colonne.
- L'**ordre** des clés n'a **pas d'importance** (contrairement à un index composite).
- Deux colonnes très **corrélées** (ex. `order_date` et `order_ts`) : une seule suffit.
- Les clés doivent avoir des **statistiques** : par défaut, les **32 premières colonnes** de la table. Une clé placée au-delà doit être ajoutée aux colonnes indexées (propriétés Delta `delta.dataSkippingNumIndexedCols` ou `delta.dataSkippingStatsColumns`).
- **Types acceptés** : `DATE`, `TIMESTAMP`, `TIMESTAMP_NTZ` (DBR 14.3 LTS+), `STRING`, entiers (`INT`, `BIGINT`, `SMALLINT`, `TINYINT`), `FLOAT`, `DOUBLE`, `DECIMAL`. Un **champ de struct** est accepté (notation pointée).
- **Refusés** : `STRUCT` entier, `MAP`, `ARRAY` et leurs éléments.
- Ne pas créer de colonne générée pour réduire la cardinalité (ex. `year(ts)`) : garder la colonne d'origine.
- **Migration** : les colonnes de partition deviennent des clés ; les colonnes `ZORDER` deviennent des clés ; si les deux étaient utilisés, on prend les deux.

**Bons candidats** (liste de la doc *clustering*) :
- colonnes très utilisées dans les **filtres** (`WHERE`, jointures) ;
- colonnes à **forte cardinalité** ;
- données très **déséquilibrées** (skew) ;
- tables qui **grossissent vite** et demandent de la maintenance ;
- **écritures concurrentes** ;
- schémas d'accès qui **changent** dans le temps ;
- partitions actuelles qui donnent trop ou trop peu de données.

## Clustering on write
- Opérations qui clusterisent à l'écriture : `INSERT INTO`, **CTAS / RTAS**, `COPY INTO` (depuis Parquet), `spark.write.mode("append")`.
- Il ne se déclenche que si la transaction dépasse un **seuil = 16 × la taille de fichier cible** :

| Table | Taille de fichier cible | Seuil |
|---|---|---|
| Managée UC, < 640 Go | 64 Mo | 1 Go |
| Autre table Delta, < 2,56 To | 256 Mo | 4 Go |
| ≥ 10 To | 1 Go | 16 Go |

- Sous le seuil, les données sont écrites sans clustering ; c'est `OPTIMIZE` qui les clusterise ensuite.
- Structured Streaming : il faut `spark.databricks.delta.liquid.eagerClustering.streaming.enabled = true`, et au moins un des 5 derniers micro-batchs doit dépasser le seuil.
- DBR 15.1 et moins : pas de clustering on write si la requête source contient filtres, jointures ou agrégations.
- Changer les clés pendant un **append** n'est pas supporté : `saveAsTable()` avec `overwriteSchema = true`, `replace()` / `createOrReplace()`, ou `ALTER TABLE`. Passer d'autres clés sans remplacer le schéma : erreur **`DELTA_CLUSTERING_COLUMNS_MISMATCH`**.

## OPTIMIZE et OPTIMIZE FULL
```sql
OPTIMIZE main.silver.events;                                   -- incrémental
OPTIMIZE main.silver.events FULL;                              -- tout l'existant (DBR 16.0+)
OPTIMIZE main.silver.events FULL WHERE event_date >= '2026-01-01';  -- DBR 18.1+
DESCRIBE HISTORY main.silver.events;                           -- ligne OPTIMIZE, operationMetrics
```
- **`OPTIMIZE` simple** : incrémental. Il ne réécrit que ce qu'il faut pour clusteriser les **nouvelles** données et ignore les fichiers dont les clés ne correspondent pas. C'est ce qui le distingue de `ZORDER`.
- **Avec Predictive Optimization** : `OPTIMIZE` tourne automatiquement ; Databricks recommande de **supprimer** les jobs `OPTIMIZE` planifiés.
- **Sans PO** : un job `OPTIMIZE` **toutes les 1 à 2 heures** pour les tables très mises à jour.
- **`OPTIMIZE FULL`** : reclusterise **toutes** les données existantes si besoin. Recommandé lors de la **première activation** du clustering ou d'un **changement de clés**. Peut durer **des heures** sur une grosse table. Il saute les fichiers déjà clusterisés avec les clés actuelles.
- `OPTIMIZE FULL WHERE` inclut un fichier si une partie de sa plage recoupe le prédicat.
- `OPTIMIZE … ZORDER BY` sur une table liquid : **erreur**.

## Changer, désactiver, convertir

| Action | Commande | Réécriture immédiate ? |
|---|---|---|
| Activer sur une table non partitionnée | `ALTER TABLE t CLUSTER BY (a)` | Non (puis `OPTIMIZE FULL`) |
| Changer les clés | `ALTER TABLE t CLUSTER BY (b, c)` | Non |
| Reclusteriser l'historique | `OPTIMIZE t FULL` | Oui |
| Désactiver | `ALTER TABLE t CLUSTER BY NONE` | Non |
| Passer en automatique | `ALTER TABLE t CLUSTER BY AUTO` | Non |
| Convertir une table partitionnée (DBR 18.1+) | `ALTER TABLE t REPLACE PARTITIONED BY WITH CLUSTER BY (p1, c1)` | — |
| Convertir (méthode classique) | `CREATE OR REPLACE TABLE t2 CLUSTER BY (...) AS SELECT * FROM t` | Oui (CTAS) |

## CLUSTER BY AUTO (automatic liquid clustering)
**Conditions** :
- table **managée Unity Catalog** (Delta : DBR 15.4 LTS+ ; Iceberg v3 : DBR 18 LTS+) ;
- **Predictive Optimization activée**. Pas disponible pour les tables Iceberg managées v2.

**Fonctionnement** :
- Tourne de façon **asynchrone** via Predictive Optimization.
- Analyse l'**historique des requêtes** de la table pour trouver les colonnes candidates.
- S'adapte quand les requêtes ou la distribution des données changent.
- **Cost-aware** : ne change les clés que si le gain de data skipping estimé dépasse le coût du clustering.
- Peut ne choisir **aucune** clé si la table est trop petite, déjà bien clusterisée (clés manuelles ou ordre d'insertion), rarement interrogée, ou lue avec un DBR < 15.4 LTS.

**Comportements à connaître** :
```sql
-- Donner des clés initiales, puis passer en automatique
ALTER TABLE t CLUSTER BY (col1, col2);
ALTER TABLE t CLUSTER BY AUTO;

-- Revenir au manuel avec des clés imposées
ALTER TABLE t CLUSTER BY (col1, col2);
```
- ⚠️ `CREATE OR REPLACE TABLE t …` **sans** `CLUSTER BY AUTO` **désactive** le clustering automatique et ne garde pas les clés. Idem pour un overwrite `saveAsTable()` avec `overwriteSchema = true` sans `clusterByAuto` ni `.clusterBy()`.
- Un append ne change pas le réglage automatique.
- Vérification : `SHOW TBLPROPERTIES` / `DESCRIBE TABLE` → `clusterByAuto = true` ; `clusteringColumns` montre les clés actuelles (auto ou manuelles).
- Catalog Explorer → onglet **History** : ligne `AUTO LIQUID` avec *Not applied* et la raison si la sélection a été sautée.
- Les changements de clés apparaissent dans `system.storage.predictive_optimization_operations_history` (`operation_type = 'AUTO_CLUSTERING_COLUMN_SELECTION'`).
- Disponible sur les **materialized views** et **streaming tables** (pipelines Lakeflow) : `CLUSTER BY AUTO` dans la définition.
- `OPTIMIZE t EXTENDED` (**Beta**, à activer par un admin dans *Previews*) : sélection des clés et clustering à la demande.

## Concurrence et fonctions liées (approfondissement)
- Les tables liquid bénéficient de la **row-level concurrency** (moins de conflits entre écritures concurrentes), qui repose sur les **deletion vectors** et le **row tracking**.
- Désactiver les deletion vectors désactive la row-level concurrency (DELETE, MERGE, UPDATE plus lents, plus de conflits). Désactiver le row tracking rend les conflits plus probables.
- Ces surcharges de propriétés doivent être posées **avant** d'activer le clustering sur une table existante.

## Clustering hiérarchique (approfondissement)
- DBR 17.1+, propriété `delta.liquid.hierarchicalClusteringColumns`. Chaque colonne listée doit aussi être une clé ; la première a la priorité.
- Pour des colonnes à **faible** cardinalité, de la plus faible à la plus forte. Les colonnes à forte cardinalité restent des clés standard.

## Tableaux de comparaison / de décision

| | Partitionnement | ZORDER | **Liquid clustering** |
|---|---|---|---|
| Changer les clés | Réécriture complète | À repréciser à chaque `OPTIMIZE` | `ALTER TABLE … CLUSTER BY`, sans réécriture |
| Forte cardinalité | ❌ petits fichiers | ✅ | ✅ |
| Incrémental | — | ❌ | ✅ |
| Combinable | Avec ZORDER | Avec des partitions | ❌ ni partition ni ZORDER |
| Nombre de colonnes | Peu (idéalement 1–2, faible cardinalité) | Plusieurs (efficacité décroissante) | **4 max** |
| Choix auto des clés | ❌ | ❌ | ✅ `CLUSTER BY AUTO` |
| Fait par Predictive Optimization | — | ❌ jamais | ✅ (`OPTIMIZE` incrémental) |

| Situation | Choix |
|---|---|
| Nouvelle table, filtres connus et stables | `CLUSTER BY (clés)` |
| Nouvelle table managée UC, filtres qui évoluent, PO activée | `CLUSTER BY AUTO` |
| Table externe | `CLUSTER BY (clés)` + `OPTIMIZE` manuel (pas d'AUTO, pas de PO) |
| On vient de changer les clés | `OPTIMIZE … FULL` |
| Beaucoup de petits appends | `OPTIMIZE` incrémental (ou PO) |
| Table partitionnée + ZORDER à moderniser | Recréer en CTAS avec `CLUSTER BY` (ou `REPLACE PARTITIONED BY WITH CLUSTER BY` en DBR 18.1+) |

## Pièges d'examen
- Mettre **5 clés** ou plus : maximum 4.
- Combiner `CLUSTER BY` avec `PARTITIONED BY` ou `OPTIMIZE … ZORDER BY` : erreur.
- Croire que `ALTER TABLE … CLUSTER BY` réécrit la table : il faut `OPTIMIZE FULL` pour l'historique.
- Croire que `CLUSTER BY NONE` « déclusterise » les données : il ne réécrit rien.
- Mettre `CLUSTER BY` dans le `SELECT` d'un CTAS : il va après le nom de la table.
- Choisir une colonne `MAP`, `ARRAY` ou un `STRUCT` entier comme clé.
- Placer une clé au-delà des 32 premières colonnes sans statistiques.
- `CLUSTER BY AUTO` sur une table **externe**, avec PO désactivée, ou en DBR < 15.4 LTS.
- Faire un `CREATE OR REPLACE` sans `CLUSTER BY AUTO` et perdre le clustering automatique.
- Croire que l'ordre des clés compte.
- Garder des jobs `OPTIMIZE` planifiés alors que PO est active.

## Questions flash
1. Combien de clés de clustering au maximum ?
<details><summary>Réponse</summary>

4.
</details>

2. On change les clés d'une table de 20 To. Que se passe-t-il pour les données existantes ?
<details><summary>Réponse</summary>

Rien immédiatement : les écritures et `OPTIMIZE` suivants utilisent les nouvelles clés ; `OPTIMIZE … FULL` reclusterise l'existant (peut durer des heures).
</details>

3. Quelle version de DBR pour `OPTIMIZE FULL` ?
<details><summary>Réponse</summary>

DBR 16.0+.
</details>

4. Trois conditions de `CLUSTER BY AUTO` ?
<details><summary>Réponse</summary>

Table managée UC, DBR 15.4 LTS+, Predictive Optimization activée.
</details>

5. Quelles opérations clusterisent à l'écriture ?
<details><summary>Réponse</summary>

`INSERT INTO`, CTAS/RTAS, `COPY INTO` depuis Parquet, append DataFrame — au-dessus d'un seuil (1 Go pour une table managée UC < 640 Go).
</details>

6. Pourquoi `OPTIMIZE` est-il moins coûteux sur une table liquid qu'un `OPTIMIZE ZORDER` ?
<details><summary>Réponse</summary>

Il est incrémental : il ne réécrit que les données à clusteriser, au lieu de réordonner tout le périmètre.
</details>

7. Comment vérifier les clés d'une table ?
<details><summary>Réponse</summary>

`DESCRIBE DETAIL` (colonne `clusteringColumns`) ou `DESCRIBE TABLE` ; `SHOW TBLPROPERTIES` pour `clusterByAuto`.
</details>

8. Quel piège avec `CREATE OR REPLACE TABLE` sur une table en `CLUSTER BY AUTO` ?
<details><summary>Réponse</summary>

Sans `CLUSTER BY AUTO` dans la nouvelle définition, le clustering automatique est désactivé et les clés perdues.
</details>

9. Où place-t-on `CLUSTER BY` dans un CTAS ?
<details><summary>Réponse</summary>

Après le nom de la table, avant `AS SELECT`.
</details>

10. Quelle fréquence d'`OPTIMIZE` sans Predictive Optimization ?
<details><summary>Réponse</summary>

Toutes les 1 à 2 heures pour les tables très mises à jour.
</details>

## Sources
- https://docs.databricks.com/aws/en/tables/clustering — liquid clustering : versions, syntaxe, clés, clustering on write, OPTIMIZE FULL, limites
- https://docs.databricks.com/aws/en/tables/automatic-liquid-clustering — `CLUSTER BY AUTO`
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-cluster-by — syntaxe `CLUSTER BY`
- https://docs.databricks.com/aws/en/optimizations/predictive-optimization — interaction avec PO, OPTIMIZE EXTENDED
- https://docs.databricks.com/aws/en/admin/system-tables/predictive-optimization — `AUTO_CLUSTERING_COLUMN_SELECTION`
