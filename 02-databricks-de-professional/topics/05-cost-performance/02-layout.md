# Layout et data skipping — Databricks DE Professional
> Fiche détaillée du sujet « Layout » de la mind map de [05 — Cost & Performance Optimization](../05-cost-performance.md). Section(s) du guide officiel : **Section 5 — Cost & Performance Optimization** (objectif 2 : choisir la technique Delta selon le profil d'accès ; objectif 6 : comparer Liquid Clustering et partitionnement/ZORDER selon la taille de table et les requêtes ; objectif 5 pour le data skipping vu dans le query profile).

Angle de cette fiche : **choisir un layout pour que les requêtes lisent moins de fichiers** (data skipping, statistiques, taille de fichiers). La modélisation physique détaillée (grain, choix fin des clés, conversion, compaction) est dans [../09-data-modeling/01-partitionnement.md](../09-data-modeling/01-partitionnement.md), [../09-data-modeling/02-liquid-clustering.md](../09-data-modeling/02-liquid-clustering.md) et [../09-data-modeling/03-compaction.md](../09-data-modeling/03-compaction.md).

## L'essentiel en 5 lignes
- Principe : une requête lit moins quand les valeurs filtrées sont **regroupées** dans peu de fichiers, et que ces fichiers ont des **statistiques** min/max.
- **Liquid Clustering** = layout recommandé : **4 clés max**, clés modifiables sans réécriture, `OPTIMIZE` incrémental, incompatible avec partitionnement et ZORDER.
- Après un changement de clés, seules les nouvelles écritures suivent : `OPTIMIZE FULL` (DBR 16.0+) reclusterise l'existant.
- Partitionnement : **< 1 To** jamais ; **1–100 To** liquid ; **≥ 100 To** possible ; chaque partition **≥ 1 Go**.
- Stats sur les **32 premières colonnes** ; au-delà, `dataSkippingStatsColumns` puis `ANALYZE ... COMPUTE DELTA STATISTICS` ; tailles de fichiers automatiques sur table managée.

## Liquid Clustering

### Pourquoi le clustering accélère les requêtes
- `OPTIMIZE` regroupe les lignes de valeurs proches sur les clés dans les mêmes fichiers → les plages min/max des fichiers se chevauchent peu → un filtre sur une clé élimine la plupart des fichiers.
- Dans le query profile, nœud **Scan** : fichiers lus vs élagués, octets lus ; insight `AUTO_LIQUID_CLUSTERING` quand le clustering automatique a permis de sauter des fichiers. Voir [06 — Query profile](06-query-profile.md).

```sql
CREATE TABLE main.silver.events (event_id BIGINT, customer_id BIGINT, event_date DATE, event_type STRING, payload STRING)
CLUSTER BY (customer_id, event_date);
DESCRIBE DETAIL main.silver.events;          -- clusteringColumns
OPTIMIZE main.silver.events;                 -- incrémental
```
```python
(df.write.clusterBy("customer_id", "event_date")   # DataFrame / DeltaTable API : DBR 14.3 LTS+
   .mode("overwrite").saveAsTable("main.silver.events"))
```

### Choisir les clés : quatre au maximum
- **Jusqu'à 4 clés**, dans n'importe quel ordre (l'ordre n'a pas d'effet, contrairement à un index composite).
- Sur une table **< 10 To**, plus de clés dégrade les filtres sur **une seule** colonne (4 clés font moins bien que 2) ; l'écart devient négligeable sur les grosses tables.
- Deux colonnes très corrélées (ex. `event_ts` et `event_date`) : n'en garder **qu'une**.
- Types : Date, Timestamp, TimestampNTZ (DBR 14.3 LTS+), String, entiers, Float, Double, Decimal ; champs de struct en notation pointée. **Pas** de `MAP`, `ARRAY`, `STRUCT` entier.
- Une clé **doit avoir des stats** (donc être dans les 32 premières colonnes ou listée dans `dataSkippingStatsColumns`).
- Migration : les colonnes de partition et de ZORDER deviennent les clés ; utiliser la **colonne d'origine** plutôt qu'une colonne générée de faible cardinalité (ex. `event_ts` plutôt que `year(event_ts)`).

### Changer de clés : OPTIMIZE FULL et clustering à l'écriture
```sql
ALTER TABLE main.silver.events CLUSTER BY (event_type);   -- nouvelles clés : seules les écritures futures en profitent
OPTIMIZE main.silver.events FULL;                          -- DBR 16.0+ : reclusterise l'existant
OPTIMIZE main.silver.events FULL WHERE event_date >= '2026-01-01';   -- DBR 18.1+ : sous-ensemble
ALTER TABLE main.silver.events CLUSTER BY NONE;            -- plus de clés pour les futurs OPTIMIZE ; rien n'est réécrit
```

| Commande | Effet sur l'existant | Coût |
|---|---|---|
| `OPTIMIZE` | Ne réécrit que ce qui doit l'être ; ignore les fichiers clusterisés avec d'anciennes clés | Faible, idéal en routine (ou PO) |
| `OPTIMIZE FULL` | Reclusterise tout ce qui n'est pas clusterisé avec les clés **actuelles** | Élevé, ponctuel |
| `OPTIMIZE FULL WHERE` | Idem sur les fichiers dont la plage chevauche le prédicat | Ciblé |

- **Clustering on write** : `INSERT INTO`, CTAS/RTAS, `COPY INTO` (Parquet), `write.mode("append")`, seulement si la transaction dépasse **16 × la taille cible** :

| Table | Taille cible | Seuil de clustering on write |
|---|---|---|
| Managée UC < 640 Go | 64 Mo | 1 Go |
| Autre table Delta < 2,56 To | 256 Mo | 4 Go |
| ≥ 10 To | 1 Go | 16 Go |

- Streaming : seulement avec `spark.databricks.delta.liquid.eagerClustering.streaming.enabled = true` (et si un des 5 derniers micro-batches dépasse le seuil). Conclusion : les petits ajouts ne sont **pas** clusterisés à l'écriture → `OPTIMIZE` régulier ou PO.
- DBR 17.3 LTS+ recommandé pour un `OPTIMIZE` plus rapide sur les grosses tables.
- Clustering hiérarchique (DBR 17.1+) : `delta.liquid.hierarchicalClusteringColumns`, la 1re colonne est prioritaire (détails dans la fiche 09).

### Incompatible avec le partitionnement et ZORDER
```sql
OPTIMIZE main.silver.events ZORDER BY (device_id);                       -- erreur sur une table liquid
CREATE TABLE t (a INT, d DATE) PARTITIONED BY (d) CLUSTER BY (a);        -- erreur
ALTER TABLE main.silver.events_part
  REPLACE PARTITIONED BY WITH CLUSTER BY (event_date, device_id);        -- DBR 18.1+ : conversion
```
- Liquid : protocole **writer 7 / reader 3** ; les clients qui ne le supportent pas ne lisent plus ; pas de downgrade de protocole.
- GA pour Delta en **DBR 15.4 LTS+**, Iceberg managé en DBR 16.4 LTS+ ; déclencher le clustering demande DBR 13.3 LTS+.

## Partitionnement : réservé aux très grosses tables

### Les seuils de la doc

| Taille de table | Recommandation de la doc |
|---|---|
| < 1 To | **Ne pas partitionner** |
| 1 To à 100 To | **Liquid Clustering** plutôt que partitionnement |
| ≥ 100 To | Partitionner *peut* améliorer les performances ; tester le liquid d'abord |
| Toute partition | **≥ 1 Go** de données |

- Partitionner seulement sur une colonne de **faible cardinalité connue** (date, pays) ; jamais sur un timestamp, un ID, une clé primaire.
- Partition = élagage **par répertoire** très efficace si le filtre porte sur la colonne de partition, **inutile** sinon : une table partitionnée par date élague presque 0 % des fichiers sur un filtre `customer_id` (voir le lab de la fiche de topic).
- Sur-partitionnement : des milliers de fichiers de quelques Mo → listing, ouverture de fichiers, insight `DATA_FILE_SIZE`.
- ZORDER ne peut agir **qu'à l'intérieur** d'une partition, et pas sur la colonne de partition.
- Une table **non partitionnée** bénéficie déjà de l'**ingestion time clustering** (données rangées par ordre d'arrivée) ; beaucoup de `MERGE`/`UPDATE` cassent cet ordre → liquid sur une colonne alignée sur l'ordre d'ingestion.
- Tables Iceberg managées : seul le liquid existe. **Hors pipeline**, `PARTITIONED BY` y est interprété comme des clés de clustering liquid (la conversion `REPLACE PARTITIONED BY WITH CLUSTER BY` y est donc inutile et échoue). **Dans un pipeline** (streaming table ou MV `USING ICEBERG`), `PARTITIONED BY` est **refusé** : utiliser `CLUSTER BY`. Les pages `CREATE TABLE` recommandent `CLUSTER BY` dans tous les cas : c'est la réponse sûre.
- Le partitionnement Hive n'est pas dans le protocole Delta : ne pas construire de logique qui en dépend.

Détails (grain, `replaceWhere`, dynamic partition overwrite) : [../09-data-modeling/01-partitionnement.md](../09-data-modeling/01-partitionnement.md).

## Statistiques de fichiers et data skipping

### Ce qui est collecté
- Par fichier : **minimum, maximum, nombre de nulls, nombre total de lignes**, à chaque écriture (Delta et Iceberg managé).
- Tables externes : **32 premières colonnes** du schéma. Tables managées avec PO : une colonne au-delà de la 32e est indexée **seulement si PO l'a sélectionnée** (`DATA_SKIPPING_COLUMN_SELECTION`).
- Les **longues chaînes** sont tronquées dans les stats : les exclure si elles ne servent pas aux filtres (elles coûtent à l'écriture).
- Le data skipping ne marche pas pour les recherches de **mot ou sous-chaîne** (`LIKE '%x%'`) : utiliser la *search optimization* sur table managée.

### Régler les colonnes indexées

| Propriété | Effet | Version |
|---|---|---|
| `delta.dataSkippingNumIndexedCols` | Nombre de colonnes (dépend de l'**ordre** du schéma) | Toutes |
| `delta.dataSkippingStatsColumns` | **Liste explicite**, prioritaire sur `NumIndexedCols` | DBR 13.3 LTS+ |
| `iceberg.` + même nom | Équivalent Iceberg | — |

```sql
ALTER TABLE main.silver.orders SET TBLPROPERTIES (
  'delta.dataSkippingStatsColumns' = 'order_date,customer_id,order_status');
ANALYZE TABLE main.silver.orders COMPUTE DELTA STATISTICS;   -- DBR 14.3 LTS+ : recalcule les stats des fichiers existants
ANALYZE TABLE main.silver.orders COMPUTE STATISTICS FOR ALL COLUMNS;  -- stats de l'optimiseur (CBO), pas du data skipping
```
- Changer ces propriétés **ne recalcule pas** les stats existantes ; une colonne absente de la liste courante n'est plus utilisée pour le skipping.
- Deux familles de stats : **Delta stats** (fichier, data skipping, insight `COVERAGE_STATS_DELTA`) et **stats de l'optimiseur** (table/colonne, choix de jointure, insight `COVERAGE_STATS_OPTIMIZER`).

### Écrire des filtres qui profitent du skipping
- Filtrer sur la **colonne brute** : `WHERE event_date >= '2026-03-01'` plutôt que `WHERE year(event_date) = 2026` ou un cast sur la colonne : une fonction appliquée à la colonne peut empêcher le data skipping.
- Les égalités et plages sur des clés clusterisées sont idéales ; un filtre sur une colonne non clusterisée ne profite que du hasard des min/max.
- ZORDER (ancien) : efficacité qui **baisse avec chaque colonne** ajoutée, inutile sur une colonne sans stats, fichiers équilibrés en **nombre de lignes** (pas en taille), pas idempotent.

## Taille des fichiers et compaction automatique

### Taille cible des fichiers

| Mécanisme | Réglage | À savoir |
|---|---|---|
| **Autotuning** par taille de table | Aucun (`delta.targetFileSize` non défini) | < 2,56 To : **256 Mo** ; 2,56–10 To : linéaire 256 Mo → 1 Go ; > 10 To : **1 Go** ; les fichiers existants ne sont pas réécrits quand la cible grandit |
| `delta.targetFileSize` | `'100mb'` ou en octets | Pour `OPTIMIZE`, liquid, auto compaction, optimized writes ; sur **table managée UC**, seul `OPTIMIZE` la respecte |
| **Auto compaction** | `delta.autoOptimize.autoCompact` = `auto` (recommandé), `true`/`legacy` (128 Mo fixe), `false` | **Synchrone**, après l'écriture, sur le cluster qui écrit ; ne compacte que des fichiers jamais compactés ; apparaît comme `OPTIMIZE` avec `auto = true` dans l'historique |
| **Optimized writes** | `delta.autoOptimize.optimizeWrite` | Surtout utile sur tables **partitionnées** ; par défaut pour `MERGE` et `UPDATE`/`DELETE` avec sous-requête sur tables partitionnées ; en DBR 13.3 LTS+ pour CTAS/`INSERT` sur tables UC partitionnées |
| **Background auto compaction** | Rien (tables managées UC) | Asynchrone, sans PO ; retirer `spark.databricks.delta.autoCompact.enabled` et `UNSET TBLPROPERTIES (delta.autoOptimize.autoCompact)` |
| `maxRecordsPerFile` | `spark.sql.files.maxRecordsPerFile` | À éviter sauf erreur de limite de lignes Parquet |

- Exemples doc : 10 Go → ~40 fichiers de 256 Mo ; 100 To → ~114 437 fichiers de 1 Go.
- Pas de `coalesce(n)` / `repartition(n)` juste avant une écriture avec optimized writes.
- Trop gros fichiers = moins de parallélisme et moins de skipping fin ; trop petits = surcoût d'ouverture et de métadonnées. Les défauts sont bons : **ne pas les surcharger sur une table managée**.

Compaction en détail (`OPTIMIZE` bin-packing, planification, coûts) : [../09-data-modeling/03-compaction.md](../09-data-modeling/03-compaction.md).

### Diagnostiquer le layout d'une table
```sql
DESCRIBE DETAIL main.silver.events;
-- numFiles, sizeInBytes            -> taille moyenne = sizeInBytes / numFiles
-- partitionColumns, clusteringColumns
-- properties                        -> delta.targetFileSize, dataSkippingStatsColumns, autoCompact...
DESCRIBE HISTORY main.silver.events;
-- operation = OPTIMIZE, operationParameters (auto = true pour l'auto compaction, zOrderBy, clusterBy)
-- operationMetrics : numAddedFiles, numRemovedFiles, minFileSize, maxFileSize, numTargetBytesAdded...
SHOW TBLPROPERTIES main.silver.events;   -- clusterByAuto, delta.enableDeletionVectors...
```

| Observation | Interprétation | Action |
|---|---|---|
| `numFiles` élevé, taille moyenne de quelques Mo | Petits fichiers (streaming, sur-partitionnement, petits batchs) | PO / `OPTIMIZE`, auto compaction `auto`, partitionné → liquid |
| `partitionColumns` sur une colonne à forte cardinalité | Sur-partitionnement | `REPLACE PARTITIONED BY WITH CLUSTER BY` (DBR 18.1+) |
| `clusteringColumns` vide sur une grosse table filtrée | Pas de layout | `CLUSTER BY (...)` ou `AUTO`, puis `OPTIMIZE` |
| Historique avec `zOrderBy` à chaque nuit | Maintenance manuelle | Migrer vers liquid ; insight `MANUAL_DATA_LAYOUT` |
| Scan : fichiers lus ≈ fichiers totaux sur un filtre de clé | Données pas encore clusterisées (nouvelles clés, appends) | `OPTIMIZE` / `OPTIMIZE FULL` |

### Exemple chiffré
Une table de 2 To, 8 000 fichiers de 256 Mo, filtrée à 90 % sur `customer_id` :
- Sans layout (ordre d'ingestion) : chaque fichier contient des `customer_id` de toute la plage → min/max couvrent presque tout → le filtre `customer_id = 4242` lit ~8 000 fichiers.
- Avec `CLUSTER BY (customer_id)` après `OPTIMIZE` : chaque fichier couvre une petite plage → quelques fichiers lus seulement.
- Partitionner par `customer_id` (200 000 valeurs) donnerait 200 000 répertoires de ~10 Mo : pire que les deux.
- Partitionner par `event_date` (365 valeurs de ~5,5 Go) n'aiderait pas ce filtre : le pruning ne porte que sur la colonne de partition.

## Tableaux de comparaison / de décision

| Critère | Partitionnement | ZORDER | **Liquid Clustering** | `CLUSTER BY AUTO` |
|---|---|---|---|---|
| Changer les clés | Réécriture complète | À refaire à chaque `OPTIMIZE` | `ALTER TABLE`, sans réécriture | Automatique |
| Forte cardinalité | Non (petits fichiers) | Oui | Oui | Oui |
| Table < 1 To | Non | Oui, mais manuel | Oui | Oui |
| Incrémental | — | Non idempotent | Oui | Oui |
| Combinable | Avec ZORDER (hors colonne de partition) | Avec partitions | **Ni partition ni ZORDER** | Idem liquid |
| Maintenance par PO | Compaction seulement | **Jamais** | Clustering incrémental | Sélection + clustering |
| Concurrence | Conflits par fichier, pas de row-level concurrency | Conflits avec `OPTIMIZE ZORDER` | Row-level concurrency | Idem liquid |

| Profil de requêtes / table | Layout |
|---|---|
| 300 Go, filtres sur `customer_id` et `region` | Liquid `(customer_id, region)`, pas de partition |
| 5 To, filtres sur `event_date` et parfois `device_id` | Liquid `(event_date, device_id)` |
| 400 To, filtres quasi toujours par jour, partitions ≥ 1 Go | Partition par date possible, liquid à tester d'abord |
| Table managée, filtres mal connus ou changeants | `CLUSTER BY AUTO` |
| Filtre sur la 45e colonne, pas de skipping | `dataSkippingStatsColumns` + `ANALYZE ... COMPUTE DELTA STATISTICS` |
| Recherche plein texte `LIKE '%x%'` | Search optimization (le data skipping n'aide pas) |
| Table lue par un client Delta ancien | Attention au protocole liquid (writer 7 / reader 3) |

## Pièges d'examen
- `ZORDER BY` comme réponse par défaut : réflexe des anciens examens blancs ; aujourd'hui liquid (et ZORDER est incompatible avec lui).
- Partitionner une table de quelques centaines de Go, ou par une colonne à forte cardinalité.
- Plus de 4 clés de clustering, ou une colonne `MAP`/`ARRAY` comme clé.
- Changer les clés et attendre une réorganisation immédiate : il faut `OPTIMIZE FULL` (ou attendre que les nouvelles écritures arrivent).
- Croire que chaque `INSERT` clusterise : seulement au-delà de 16 × la taille cible.
- Changer `dataSkippingStatsColumns` sans `ANALYZE ... COMPUTE DELTA STATISTICS` : les anciens fichiers restent sans stats.
- Confondre `COMPUTE DELTA STATISTICS` (data skipping) et `COMPUTE STATISTICS` (optimiseur).
- Régler `delta.targetFileSize` ou `autoCompact` sur une table managée UC en attendant un effet hors `OPTIMIZE`.
- Clusteriser sur une colonne dérivée de faible cardinalité au lieu de la colonne d'origine.

## Questions flash
1. Quelles stats Delta collecte-t-il par fichier, et sur combien de colonnes par défaut ?
<details><summary>Réponse</summary>

Min, max, nombre de nulls et nombre de lignes, sur les **32 premières colonnes** (au-delà, seulement si PO sélectionne la colonne sur une table managée).
</details>

2. Quelle propriété l'emporte entre `dataSkippingNumIndexedCols` et `dataSkippingStatsColumns` ?
<details><summary>Réponse</summary>

`delta.dataSkippingStatsColumns` (DBR 13.3 LTS+).
</details>

3. Commande pour recalculer les stats de data skipping des fichiers existants ?
<details><summary>Réponse</summary>

`ANALYZE TABLE t COMPUTE DELTA STATISTICS` (DBR 14.3 LTS+).
</details>

4. Nombre maximal de clés de liquid clustering ?
<details><summary>Réponse</summary>

**4**.
</details>

5. Que fait `OPTIMIZE t FULL`, et à partir de quel runtime ?
<details><summary>Réponse</summary>

Il reclusterise toutes les données qui ne sont pas clusterisées avec les clés actuelles (après un changement de clés) ; DBR **16.0+**.
</details>

6. Seuils de partitionnement de la doc ?
<details><summary>Réponse</summary>

< 1 To : ne pas partitionner ; 1–100 To : liquid ; ≥ 100 To : partitionner peut aider ; chaque partition ≥ 1 Go.
</details>

7. Au-delà de quel volume une écriture déclenche-t-elle le clustering on write ?
<details><summary>Réponse</summary>

**16 × la taille de fichier cible** (ex. 4 Go pour une cible de 256 Mo).
</details>

8. Taille de fichier autotunée pour une table de 1 To et pour une table de 20 To ?
<details><summary>Réponse</summary>

**256 Mo** (< 2,56 To) et **1 Go** (> 10 To).
</details>

9. Valeur recommandée de `delta.autoOptimize.autoCompact`, et où s'exécute la compaction ?
<details><summary>Réponse</summary>

`auto` ; de façon **synchrone** après l'écriture, sur le cluster qui écrit (les tables managées UC ont en plus une background auto compaction asynchrone).
</details>

10. Le data skipping aide-t-il un filtre `LIKE '%erreur%'` ?
<details><summary>Réponse</summary>

Non : les min/max ne permettent pas d'éliminer des fichiers pour une sous-chaîne ; utiliser la search optimization sur table managée.
</details>

## Sources
- https://docs.databricks.com/aws/en/tables/clustering — 4 clés, types, < 10 To, clustering on write (16 ×, 64 Mo / 256 Mo / 1 Go), `OPTIMIZE FULL` (16.0+, `WHERE` 18.1+), `CLUSTER BY NONE`, `REPLACE PARTITIONED BY` (18.1+), protocole, incompatibilités
- https://docs.databricks.com/aws/en/tables/partitions — seuils 1 To / 100 To / 1 Go, cardinalité, ingestion time clustering, ZORDER dans une partition
- https://docs.databricks.com/aws/en/delta/data-skipping — stats par fichier, 32 colonnes, `dataSkippingStatsColumns`, `ANALYZE ... COMPUTE DELTA STATISTICS`, chaînes tronquées, ZORDER, sous-chaînes
- https://docs.databricks.com/aws/en/delta/tune-file-size — auto compaction, optimized writes, `targetFileSize`, autotuning, tables managées, background auto compaction
- https://docs.databricks.com/aws/en/sql/user/queries/performance-insights — `COVERAGE_STATS_DELTA`, `COVERAGE_STATS_OPTIMIZER`, `DATA_FILE_SIZE`, `AUTO_LIQUID_CLUSTERING`
