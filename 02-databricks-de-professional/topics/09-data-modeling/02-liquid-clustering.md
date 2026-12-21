# Liquid Clustering — Databricks DE Professional
> Fiche détaillée du sujet « Liquid Clustering » de la mind map de [09 — Data Modeling](../09-data-modeling.md). Section(s) du guide officiel : **Section 9 — Data Modeling** (objectif 1 : « …aligning clustering to relationship access patterns… »).

## L'essentiel en 5 lignes
- Liquid Clustering (GA sur Delta en **DBR 15.4 LTS+**, Iceberg managé en **DBR 16.4 LTS+**) remplace partitionnement et `ZORDER` : clés modifiables sans réécrire, clustering **incrémental**, recommandé pour **toutes les nouvelles tables**.
- Clés = colonnes de **filtre** les plus fréquentes puis **clés étrangères** de jointure ; **4 clés maximum** ; deux colonnes très corrélées → une seule ; les clés doivent avoir des **statistiques** (32 premières colonnes par défaut).
- `CLUSTER BY AUTO` : sur table **managée UC** avec **Predictive Optimization**, Databricks choisit et fait évoluer les clés d'après l'historique des requêtes (DBR 15.4 LTS+ recommandé).
- `ALTER TABLE t CLUSTER BY (...)` **ne réécrit rien** ; `OPTIMIZE t FULL` (**DBR 16.0+**) reclusterise l'existant ; `OPTIMIZE t` simple est **incrémental** ; `CLUSTER BY NONE` désactive.
- Le clustering à l'écriture ne se déclenche qu'au-delà de **16 × la taille cible de fichier** (ex. 4 Go pour une cible de 256 Mo) : il faut un `OPTIMIZE` régulier (ou Predictive Optimization).

## Principe et versions
### Ce que change Liquid Clustering
- Les données sont regroupées physiquement selon les clés (courbe de remplissage d'espace multi-dimensionnelle) : les fichiers ont des plages min/max étroites sur les clés, d'où un **data skipping** efficace.
- Contrairement aux partitions : pas de répertoires, pas de seuil de cardinalité, pas de petits fichiers par valeur, et les clés se **changent** sans réécriture immédiate.
- Contrairement au Z-order : **incrémental** (seules les données non clusterisées sont réécrites), et maintenu automatiquement par Predictive Optimization.

### Versions à retenir
| Capacité | Version |
|---|---|
| Liquid Clustering GA (Delta) | DBR **15.4 LTS+** |
| Tables Iceberg managées clusterisées | DBR **16.4 LTS+** |
| Iceberg v3 : deletion vectors, row tracking, row-level concurrency, `CLUSTER BY AUTO` | DBR **18 LTS+** |
| Déclencher `OPTIMIZE` de clustering | DBR 13.3 LTS+ (17.3 LTS+ recommandé pour les grosses tables) |
| `OPTIMIZE ... FULL` | DBR **16.0+** |
| `OPTIMIZE ... FULL WHERE` | DBR **18.1+** |
| Clustering hiérarchique | DBR **17.1+** |
| `REPLACE PARTITIONED BY WITH CLUSTER BY` | DBR **18.1+** |
| Création de tables clusterisées par Structured Streaming | DBR **16.4 LTS+** |
| `clusterBy` DataFrame / DeltaTable API | DBR 14.3 LTS+ (`DataFrameWriterV2` : 14.2+) |
| `OPTIMIZE ... EXTENDED` | **Beta** (DBR 19+, à activer par un admin dans *Previews*) |

### Protocole
- Une table Delta clusterisée utilise **writer version 7** et **reader version 3** ; pas de downgrade possible.
- Lecture possible par tout client Delta qui supporte les **deletion vectors** ; les tables Iceberg se lisent par l'**Iceberg REST Catalog**.
- Tables créées en DBR 14.1+ : **checkpoint V2** par défaut (lecture/écriture DBR 13.3 LTS+).
- Deletion vectors et row tracking activés par défaut : ils donnent la **row-level concurrency** (moins de conflits entre écritures et clustering). Les désactiver est possible mais augmente les conflits.

## Filtres et clés étrangères
### Choisir les clés : l'ordre de priorité
1. Les colonnes les plus utilisées dans les **filtres** (`WHERE sale_date BETWEEN ...`, `WHERE region = ...`).
2. Les **clés étrangères** de la table de faits utilisées en **jointure** avec les dimensions (`customer_sk`, `product_sk`).
3. Une colonne alignée sur l'ordre d'ingestion si la table subit beaucoup de `MERGE`/`UPDATE` (remplace l'ingestion time clustering perdu).

### Pourquoi les clés étrangères ?
« Aligning clustering to relationship access patterns » : dans une étoile, l'utilisateur filtre la **dimension** (`WHERE c.region = 'EU'`), pas la table de faits. Le moteur propage ce filtre à la table de faits par **dynamic file pruning** : il calcule les `customer_sk` qualifiés côté dimension et ne lit que les fichiers de faits dont la plage min/max de `customer_sk` les contient. Ce pruning n'est efficace que si la table de faits est **clusterisée sur la clé étrangère**.
```sql
CREATE TABLE prod.gold.fact_sales (
  sale_id     BIGINT,
  order_id    BIGINT,
  sale_date   DATE,
  customer_sk BIGINT,
  product_sk  BIGINT,
  amount      DECIMAL(18,2)
)
CLUSTER BY (sale_date, customer_sk)
COMMENT 'Grain = 1 ligne de commande';

-- Le filtre sur la dimension élague les fichiers de faits via customer_sk
SELECT c.region, SUM(f.amount)
FROM prod.gold.fact_sales f
JOIN prod.gold.dim_customer c ON f.customer_sk = c.customer_sk
WHERE c.region = 'EU' AND f.sale_date >= '2026-01-01'
GROUP BY c.region;
```
- Conséquence sur le design des clés de substitution : une clé **ordonnée et déterministe** se clusterise bien ; une clé **hash** (`sha2(natural_key)`) disperse les valeurs et nuit au clustering (voir [05 — Étoile](05-etoile.md)).
- Les dimensions, petites, sont souvent **broadcastées** : les clusteriser compte moins (sauf grosse dimension filtrée par attribut).

### Types supportés comme clés
| Supporté | Non supporté |
|---|---|
| `DATE`, `TIMESTAMP`, `TIMESTAMP_NTZ` (DBR 14.3 LTS+), `STRING`, entiers, `FLOAT`/`DOUBLE`/`DECIMAL` | Types complexes (`STRUCT`, `MAP`, `ARRAY`) en tant que tels |
| **Champs de struct** par notation pointée, à toute profondeur : `CLUSTER BY (struct_col.nested.field)` | Éléments de map ou d'array |

## Max 4 clés
- **4 clés au maximum** par table.
- Sous **10 To**, plus de clés **ralentit les filtres sur une seule colonne** : la doc cite 4 clés moins performantes que 2. L'écart devient négligeable quand la table grossit.
- Deux colonnes **très corrélées** (`order_date` et `ship_date`, `city` et `zip_code`) : n'en garder **qu'une**.
- Chaque clé doit avoir des **statistiques** collectées : par défaut les **32 premières colonnes**. Une clé placée en 40e position exige d'ajuster `delta.dataSkippingNumIndexedCols` ou `delta.dataSkippingStatsColumns` (nom des propriétés à vérifier dans ton runtime).
- L'ordre des clés dans `CLUSTER BY` n'est pas une priorité (contrairement au clustering hiérarchique ci-dessous) (à vérifier).

### Clustering hiérarchique (DBR 17.1+)
- Propriété `delta.liquid.hierarchicalClusteringColumns` : liste ordonnée de clés **de faible cardinalité** qui priment (comportement proche d'une partition, sans répertoires).
- Chaque colonne listée doit aussi être une clé de clustering ; ordonner de la plus faible à la plus forte cardinalité ; garder les colonnes à forte cardinalité comme clés standard.
- Une conversion `REPLACE PARTITIONED BY WITH CLUSTER BY` transforme automatiquement les colonnes de partition conservées en clés hiérarchiques.
```sql
ALTER TABLE events SET TBLPROPERTIES ('delta.liquid.hierarchicalClusteringColumns' = 'region');
ALTER TABLE events UNSET TBLPROPERTIES ('delta.liquid.hierarchicalClusteringColumns');
```

## CLUSTER BY AUTO
### Syntaxe
```sql
CREATE OR REPLACE TABLE prod.gold.fact_sales (...) CLUSTER BY AUTO;
ALTER TABLE prod.gold.fact_sales CLUSTER BY AUTO;

-- Donner des clés initiales comme indices, puis passer en automatique
ALTER TABLE prod.gold.fact_sales CLUSTER BY (sale_date, customer_sk);
ALTER TABLE prod.gold.fact_sales CLUSTER BY AUTO;

-- Désactiver
ALTER TABLE prod.gold.fact_sales CLUSTER BY NONE;
```
```python
(df.write
   .option("clusterByAuto", "true")          # DBR 16.4 LTS+, aussi en writeStream
   .saveAsTable("prod.gold.fact_sales"))
```

### Conditions et comportement
| Point | Règle |
|---|---|
| Tables | **Managées UC** Delta (DBR 15.4 LTS+) ; Iceberg managé **v3** (DBR 18 LTS+) ; **pas** Iceberg v2 ; pas les tables externes |
| Prérequis | **Predictive Optimization activé** |
| Choix des clés | Analyse de l'**historique des requêtes** sur la table ; clés changées seulement si le gain de data skipping prévu **dépasse le coût** du reclustering |
| Pas de clé choisie | Petites tables, tables déjà bien clusterisées, tables rarement requêtées, ou runtime < 15.4 LTS |
| Aussi pour | Materialized views et streaming tables (pipelines) |
| Vérifier | `DESCRIBE TABLE` / `SHOW TBLPROPERTIES` : `clusterByAuto = true`, `clusteringColumns` = clés courantes ; onglet *History* de Catalog Explorer, ligne `AUTO LIQUID` « Not applied » pour la raison d'un saut |
| Piège | `CREATE OR REPLACE TABLE` **sans** `CLUSTER BY AUTO` désactive le mode automatique et **perd** les clés : le répéter dans le `REPLACE` |

- La doc table managée indique que les nouvelles tables avec Predictive Optimization reçoivent le clustering automatique par **mises à niveau automatiques** (périmètre exact à vérifier).
- Conversion d'une table partitionnée managée : `ALTER TABLE t REPLACE PARTITIONED BY WITH CLUSTER BY AUTO` (DBR 18.1+).

## OPTIMIZE FULL après changement
### Changer ou retirer les clés
```sql
ALTER TABLE prod.gold.fact_sales CLUSTER BY (customer_sk, product_sk);  -- métadonnées seulement
OPTIMIZE prod.gold.fact_sales FULL;                                      -- DBR 16.0+, reclusterise l'historique
OPTIMIZE prod.gold.fact_sales FULL WHERE sale_date >= '2026-01-01';     -- DBR 18.1+, sous-ensemble
ALTER TABLE prod.gold.fact_sales CLUSTER BY NONE;                        -- futurs OPTIMIZE sans clustering
```
- `ALTER TABLE ... CLUSTER BY` : les **données existantes ne sont pas réécrites** ; seules les nouvelles écritures et les futurs `OPTIMIZE` utilisent les nouvelles clés.
- `OPTIMIZE` (simple) : **incrémental**, ne réécrit que ce qui a besoin d'être clusterisé et **laisse tranquilles** les fichiers clusterisés avec d'anciennes clés.
- `OPTIMIZE FULL` : reclusterise tout ce qui ne l'est pas avec les clés **actuelles** ; peut durer **des heures** sur une grosse table ; saute les fichiers déjà clusterisés avec les clés courantes. Sert aussi après activation du clustering sur une table existante ou changement de `delta.parquet.compression.codec`.
- `FULL WHERE` : prédicat de plage simple sur **une seule** colonne de clustering ; un fichier est inclus si sa plage chevauche le prédicat.
- `CLUSTER BY NONE` : les données déjà clusterisées ne sont pas réécrites.

### Changer les clés depuis l'API DataFrame
- Impossible de changer les clés pendant un **append**. Avec `DataFrameWriter` : `saveAsTable()` en overwrite + `overwriteSchema = true`. Avec `DataFrameWriterV2` : `replace()` ou `createOrReplace()`.
- Passer d'autres clés sur une table clusterisée manuellement sans remplacement de schéma : erreur `DELTA_CLUSTERING_COLUMNS_MISMATCH`.

### Clustering à l'écriture et OPTIMIZE régulier
Opérations qui clusterisent à l'écriture : `INSERT INTO`, `CTAS` / `RTAS`, `COPY INTO` depuis Parquet, `write.mode("append")`. Seulement si le volume de la transaction dépasse **16 × la taille cible de fichier** :
| Table | Taille cible | Seuil de clustering à l'écriture |
|---|---|---|
| Managée UC < 640 Go | 64 Mo | 1 Go |
| Autre table Delta < 2,56 To | 256 Mo | 4 Go |
| Table ≥ 10 To | 1 Go | 16 Go |

- Streaming : clustering à l'écriture seulement si `spark.databricks.delta.liquid.eagerClustering.streaming.enabled = true`, et si une des 5 dernières mises à jour dépasse le seuil.
- `MERGE` n'est pas dans la liste : les données mergées attendent le prochain `OPTIMIZE`.
- Sans Predictive Optimization, la doc suggère un `OPTIMIZE` toutes les **1 à 2 heures** sur les tables très mises à jour ; avec PO, **désactiver** les jobs `OPTIMIZE` planifiés.
- Le tableau de clustering à l'écriture donne 64 Mo pour une table managée UC < 640 Go alors que la page de taille de fichier donne 256 Mo sous 2,56 To : la cible des tables managées est gérée par Databricks (voir [03 — Compaction](03-compaction.md)).

### Autres créations
```sql
CREATE TABLE t2 CLUSTER BY (col0) AS SELECT * FROM t1;   -- CLUSTER BY après le nom en CTAS
CREATE TABLE t3 LIKE t1;                                 -- copie aussi les clés
ALTER TABLE existing_unpartitioned CLUSTER BY (col1);    -- activer sur une table existante
```
- Activer le clustering sur une table existante ne reclusterise **pas** l'historique : `OPTIMIZE FULL`.
- Iceberg v2 existante : désactiver d'abord deletion vectors et row tracking ; inutile en v3 (voir [04 — Iceberg](04-iceberg.md)).

### L'angle « coût et performance » (topic 05)
Le topic 05 couvre le data skipping, les deletion vectors, Predictive Optimization et la lecture du query profile (fichiers élagués) : voir [05 — Layout](../05-cost-performance/02-layout.md).

## Tableaux de comparaison / de décision
| Besoin | Action |
|---|---|
| Nouvelle table managée UC, accès mal connus | `CLUSTER BY AUTO` |
| Accès connus : filtres date + jointure client | `CLUSTER BY (sale_date, customer_sk)` |
| Nouveaux patterns d'accès | `ALTER TABLE ... CLUSTER BY (...)` puis `OPTIMIZE FULL` |
| Table externe, beaucoup d'écritures | Clés manuelles + `OPTIMIZE` planifié (1 à 2 h) |
| Faible cardinalité qui doit primer (région) | Clustering hiérarchique (DBR 17.1+) |
| Table partitionnée existante | `REPLACE PARTITIONED BY WITH CLUSTER BY` (DBR 18.1+) |
| Remise à plat d'une seule période | `OPTIMIZE ... FULL WHERE` (DBR 18.1+) |

| | `OPTIMIZE t` | `OPTIMIZE t FULL` | `ALTER ... CLUSTER BY` |
|---|---|---|---|
| Réécrit des données | Oui, incrémental | Oui, tout ce qui n'est pas aux clés courantes | Non |
| Durée | Courte | Longue (heures possibles) | Instantanée |
| Usage | Maintenance régulière | Après changement de clés / activation | Définir les clés |

## Pièges d'examen
- **Changer les clés et attendre que l'historique soit réorganisé** : il faut `OPTIMIZE FULL`.
- **`OPTIMIZE ... ZORDER BY`** sur une table liquid : non supporté.
- **Plus de 4 clés** : refusé ; et sous 10 To, même 4 clés dégradent les filtres mono-colonne.
- **Clé sans statistiques** (au-delà des 32 premières colonnes) : clustering inefficace.
- **`CLUSTER BY AUTO` sur une table externe** ou sans Predictive Optimization : non supporté.
- **`CREATE OR REPLACE TABLE` sans `CLUSTER BY AUTO`** : le mode automatique est perdu.
- **Clusteriser seulement sur la date** alors que les requêtes filtrent les dimensions : ajouter la clé étrangère pour le dynamic file pruning.
- **Clé de substitution hash** : non ordonnée, elle disperse les lignes.
- **Croire que tout INSERT clusterise** : seulement au-delà du seuil de 16 × la taille cible ; `MERGE` ne clusterise pas à l'écriture.
- **Garder un job `OPTIMIZE` planifié avec Predictive Optimization** : doublon inutile.

## Questions flash
1. Combien de clés de clustering au maximum ?
<details><summary>Réponse</summary>

**4**. Sous 10 To, en mettre moins (2 font mieux que 4 sur les filtres mono-colonne).
</details>

2. Que fait `ALTER TABLE t CLUSTER BY (a, b)` sur les données existantes ?
<details><summary>Réponse</summary>

**Rien** : seules les nouvelles écritures et les futurs `OPTIMIZE` utilisent les nouvelles clés. `OPTIMIZE t FULL` reclusterise l'historique.
</details>

3. Depuis quel runtime `OPTIMIZE FULL` est-il disponible ?
<details><summary>Réponse</summary>

**DBR 16.0+** (`FULL WHERE` : DBR 18.1+).
</details>

4. Conditions de `CLUSTER BY AUTO` ?
<details><summary>Réponse</summary>

Table **managée UC** (Delta, ou Iceberg v3 en DBR 18 LTS+) avec **Predictive Optimization** activé ; DBR 15.4 LTS+ recommandé pour la sélection des clés.
</details>

5. Pourquoi clusteriser une table de faits sur ses clés étrangères ?
<details><summary>Réponse</summary>

Pour que le filtre posé sur la dimension se propage par **dynamic file pruning** et élague les fichiers de faits.
</details>

6. Quelles statistiques sont nécessaires sur les clés ?
<details><summary>Réponse</summary>

Des statistiques min/max collectées ; par défaut seulement sur les **32 premières colonnes**.
</details>

7. Quand un `INSERT` clusterise-t-il à l'écriture ?
<details><summary>Réponse</summary>

Quand la transaction dépasse **16 × la taille cible** de fichier (ex. 4 Go pour 256 Mo) ; sinon, le prochain `OPTIMIZE` s'en charge.
</details>

8. `OPTIMIZE` simple sur une table liquid : complet ou incrémental ?
<details><summary>Réponse</summary>

**Incrémental** : il ne reclusterise que ce qui en a besoin.
</details>

9. Deux colonnes très corrélées candidates : que faire ?
<details><summary>Réponse</summary>

N'en garder **qu'une** comme clé.
</details>

10. Quel piège avec `CREATE OR REPLACE TABLE` sur une table en `CLUSTER BY AUTO` ?
<details><summary>Réponse</summary>

Sans répéter `CLUSTER BY AUTO`, le mode automatique est désactivé et les clés choisies sont perdues.
</details>

## Sources
- https://docs.databricks.com/aws/en/delta/clustering — versions, 4 clés, 10 To, stats, `OPTIMIZE FULL`, seuils de clustering à l'écriture, clustering hiérarchique, conversion, protocole
- https://docs.databricks.com/aws/en/tables/automatic-liquid-clustering — `CLUSTER BY AUTO`, prérequis, sélection des clés, piège `CREATE OR REPLACE`
- https://docs.databricks.com/aws/en/sql/language-manual/delta-optimize — syntaxe `OPTIMIZE`, `FULL`, `FULL WHERE`, `EXTENDED` (Beta), ZORDER incompatible
- https://docs.databricks.com/aws/en/optimizations/predictive-optimization — OPTIMIZE automatique, choix des clés auto, conflits
- https://docs.databricks.com/aws/en/tables/managed — clustering automatique des tables managées
- https://docs.databricks.com/aws/en/ldp/best-practices/dimensional-modeling — clés hash déconseillées pour le clustering
