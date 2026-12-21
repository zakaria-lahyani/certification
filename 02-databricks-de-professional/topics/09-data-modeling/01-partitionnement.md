# Partitionnement — Databricks DE Professional
> Fiche détaillée du sujet « Partitionnement » de la mind map de [09 — Data Modeling](../09-data-modeling.md). Section(s) du guide officiel : **Section 9 — Data Modeling** (objectif 1 : « Design scalable Delta/Iceberg table layouts for large data assets by mapping partitioning to data grain… »).

## L'essentiel en 5 lignes
- Partitionner = découper physiquement la table en répertoires par valeur d'une colonne ; seulement sur une colonne à **cardinalité faible ou connue** qui suit le **grain** de chargement ou de purge (typiquement une date).
- Seuils de la doc : **< 1 To → ne pas partitionner** ; **1 à 100 To → Liquid Clustering** plutôt ; **≥ 100 To → peut aider**, mais essayer Liquid Clustering d'abord et mesurer.
- Chaque partition doit contenir **au moins 1 Go** ; moins de partitions, plus grosses, battent beaucoup de petites partitions.
- **Liquid Clustering et partitionnement sont incompatibles** sur une même table ; `ZORDER` ne s'applique pas aux colonnes de partition et ne réorganise qu'à l'intérieur d'une partition.
- Sans partition, une table Delta bénéficie automatiquement de l'**ingestion time clustering** ; migrer une table partitionnée : `ALTER TABLE ... REPLACE PARTITIONED BY WITH CLUSTER BY (...)` (**DBR 18.1+**).

## Le partitionnement sur Databricks : rappel des mécanismes
### Ce que fait physiquement une partition
- Une table partitionnée range ses fichiers Parquet dans des sous-répertoires de style Hive (`sale_date=2026-01-01/`). Le filtre `WHERE sale_date = ...` permet le **partition pruning** : seuls les répertoires concernés sont lus.
- Sur Delta, la **liste des fichiers vient du transaction log**, pas du listing des répertoires. Le layout Hive n'est **pas** dans le protocole Delta : aucune charge de travail ne doit dépendre de la structure des dossiers.
- Avec **column mapping**, les répertoires de partition reçoivent des **préfixes aléatoires** au lieu du nom de colonne : nouvelle raison de ne jamais lire une table Delta « par chemin de dossier ».
- Les **statistiques par fichier** (min/max des 32 premières colonnes par défaut) permettent déjà le **data skipping** sans partition : c'est pourquoi le partitionnement apporte peu sur les tables moyennes.

### Ce que le partitionnement n'apporte plus (par rapport aux data lakes classiques)
| Idée héritée de Hive | Réalité sur Delta / Databricks |
|---|---|
| « Il faut partitionner pour que les écritures soient atomiques » | Les transactions ne sont **pas bornées par les partitions** : l'ACID vient du transaction log |
| « Il faut partitionner pour la localité des données » | Le compute n'est pas lié à la localité physique : stockage objet + statistiques de fichiers |
| « Plus de partitions = plus de parallélisme » | Trop de partitions = **petits fichiers**, métadonnées énormes, listing coûteux |
| « Partitionner par client pour isoler les clients » | Forte cardinalité : désastre ; utiliser le clustering (et des row filters pour l'isolation) |

### Syntaxe
```sql
-- Table Delta partitionnée (cas rare et justifié : très grosse table, purge par jour)
CREATE TABLE prod.bronze.raw_events (
  event_id   BIGINT,
  event_ts   TIMESTAMP,
  event_date DATE,
  payload    STRING
)
PARTITIONED BY (event_date);

-- Colonne générée pour dériver la partition d'un timestamp
CREATE TABLE prod.bronze.raw_events_gen (
  event_id   BIGINT,
  event_ts   TIMESTAMP,
  event_date DATE GENERATED ALWAYS AS (CAST(event_ts AS DATE))
)
PARTITIONED BY (event_date);
```
```python
(df.write
   .format("delta")
   .partitionBy("event_date")
   .saveAsTable("prod.bronze.raw_events"))
```
- Avec une **colonne générée** comme colonne de partition, Delta **dérive automatiquement le filtre de partition** à partir d'un filtre sur la colonne de base (`WHERE event_ts >= ...` élague `event_date`). Expressions supportées : `CAST(col AS DATE)`, `YEAR`, `MONTH`, `DAY`, `HOUR`, `SUBSTRING`, `DATE_FORMAT` (selon des motifs précis). La doc recommande toutefois Liquid Clustering pour les nouvelles tables.
- `DESCRIBE DETAIL t` : champ `partitionColumns` (vide si non partitionnée), à comparer avec `clusteringColumns`.

## Grain et faible cardinalité
### Aligner la partition sur le grain
« Mapping partitioning to data grain » (formulation du guide) : la colonne de partition doit correspondre à l'unité naturelle à laquelle les données **arrivent**, sont **retraitées** ou **purgées**.
| Grain de la donnée | Partition éventuelle | Pourquoi |
|---|---|---|
| Lot quotidien, purge par jour (rétention 400 jours) | `event_date` | Suppression d'une journée = fichiers d'une partition ; réécriture d'une journée ciblée |
| Données par pays/région, peu de valeurs, volumes réguliers | `region` (si la table est énorme) | Cardinalité connue et faible |
| Événements à la milliseconde | **Jamais** `event_ts` | Cardinalité quasi infinie |
| Clé client, commande, produit | **Jamais** | Millions de valeurs : clustering à la place |

### Faible ou connue
- **Faible** : quelques dizaines à quelques milliers de valeurs au total (dates sur quelques années, pays).
- **Connue** : le nombre de valeurs ne dérive pas (un `country_code` borné, pas un `session_id`).
- Doc : le partitionnement convient aux champs de cardinalité faible ou connue (dates, localisations) ; le **Z-order** (et désormais Liquid Clustering) convient aux champs à **forte cardinalité** (timestamps, IDs client).

### Types de colonnes
| Supporté comme colonne de partition | Non supporté |
|---|---|
| `DATE`, `TIMESTAMP`, `TIMESTAMP_NTZ`, `INTERVAL`, `STRING`, `BINARY`, `BOOLEAN`, entiers (`BYTE`, `SHORT`, `INT`, `LONG`), flottants, `DECIMAL` | Types complexes : `STRUCT`, `MAP`, `ARRAY`, `VARIANT` |
| | Champ de struct (`struct_col.field`), traité comme une expression (Liquid Clustering, lui, accepte les champs de struct) |
| | **Colonne d'identité** (`GENERATED ... AS IDENTITY`) |

### Opérations alignées sur le grain
Le seul vrai bénéfice restant d'une partition bien choisie : les opérations qui travaillent **par tranche de grain**.
```sql
-- Réécrire une journée (idempotent) : REPLACE WHERE
INSERT INTO prod.bronze.raw_events
REPLACE WHERE event_date = '2026-12-20'
SELECT * FROM staging.raw_events_20261220;

-- Purger une tranche ancienne
DELETE FROM prod.bronze.raw_events WHERE event_date < '2025-11-01';
```
- `REPLACE WHERE` fonctionne aussi sans partition (le prédicat est vérifié sur les données) ; avec une partition alignée, la suppression des anciennes données touche des fichiers entiers.
- Lakeflow : pour retraiter une fenêtre de faits (données tardives), la doc recommande un **flow `REPLACE WHERE`** ; non supporté sur les tables Iceberg managées en pipeline (voir [04 — Iceberg](04-iceberg.md)).

## Pas sous 1 To
### Les seuils officiels
| Taille de la table | Recommandation de la doc |
|---|---|
| **< 1 To** | **Ne pas partitionner** |
| **1 à 100 To** | **Liquid Clustering** au lieu du partitionnement : le partitionnement « nuit plus souvent qu'il n'aide » |
| **≥ 100 To** | Le partitionnement **peut** aider ; **essayer Liquid Clustering d'abord** et vérifier les résultats |
| Toutes tailles | « Databricks recommande Liquid Clustering pour toutes les tables managées » ; la plupart des tables < 100 To n'ont pas besoin de partitions |

### Pourquoi un mauvais partitionnement coûte cher
- Une stratégie de partition inefficace **dégrade les requêtes** et peut exiger une **réécriture complète** des données pour être corrigée, très coûteuse sur une grosse table.
- Sur une table de 600 Go partitionnée par date sur 3 ans : ~1 100 partitions de ~550 Mo, sous le seuil de 1 Go, chacune découpée en petits fichiers par les écritures quotidiennes.
- Le data skipping par statistiques + clustering obtient le même élagage sans figer le layout.

### Ingestion time clustering
- Toute table Delta **non partitionnée** bénéficie automatiquement de l'**ingestion time clustering** : les données restent groupées dans l'ordre d'arrivée, ce qui donne des performances proches d'un partitionnement par date d'ingestion, **sans réglage**.
- Limite : les `UPDATE` / `MERGE` fréquents détruisent cet ordre. Pour ces tables, la doc recommande **Liquid Clustering sur une colonne alignée sur l'ordre d'ingestion** (timestamp d'événement, date de création).
- Version DBR d'introduction : non précisée sur la page actuelle (historiquement DBR 11.2, à vérifier).

## 1 Go par partition
- Règle : **≥ 1 Go de données par partition**. Moins de partitions, plus grosses, surpassent beaucoup de petites partitions.
- Calcul rapide avant de partitionner : `taille totale / nombre de valeurs distinctes de la colonne`. Si < 1 Go → ne pas partitionner sur cette colonne (ou choisir un grain plus grossier, ex. mois au lieu de jour, mais alors le clustering est presque toujours meilleur).
- Les petites partitions entraînent des **petits fichiers** : chaque écriture produit au moins un fichier par partition touchée. La compaction (`OPTIMIZE`, auto compaction) ne fusionne **qu'à l'intérieur d'une partition** : elle ne peut pas corriger un sur-partitionnement (voir [03 — Compaction](03-compaction.md)).
- Optimized writes est activé par défaut sur les tables **partitionnées** pour `MERGE`, `UPDATE` et `DELETE` avec sous-requêtes : un palliatif, pas une solution.

```sql
-- Vérifier la taille moyenne par partition (table partitionnée par event_date)
DESCRIBE DETAIL prod.bronze.raw_events;            -- sizeInBytes, numFiles, partitionColumns
SELECT COUNT(DISTINCT event_date) AS nb_partitions FROM prod.bronze.raw_events;
-- taille moyenne ≈ sizeInBytes / nb_partitions ; viser ≥ 1 Go
```

## Incompatible avec Liquid Clustering
### Règles
- Une table ne peut pas avoir à la fois `PARTITIONED BY` et `CLUSTER BY` : la création échoue.
- `ALTER TABLE t CLUSTER BY (...)` n'est possible que sur une table **non partitionnée** ; pour une table partitionnée, il faut une conversion.
- **ZORDER** : impossible sur une colonne de partition ; il ne réorganise les fichiers **qu'à l'intérieur de chaque partition** (sur une table non partitionnée, il peut combiner des fichiers sur toute la table). ZORDER est incompatible avec Liquid Clustering et avec les tables Iceberg.
- Materialized views : `CLUSTER BY` et `PARTITIONED BY` ne se combinent pas non plus ; la doc conseille `CLUSTER BY`.

```sql
CREATE TABLE bad_layout (a INT, d DATE) PARTITIONED BY (d) CLUSTER BY (a);
-- Erreur : clustering et partitionnement incompatibles
```

### Migrer une table partitionnée vers Liquid Clustering
| Méthode | Version | Remarques |
|---|---|---|
| `ALTER TABLE t REPLACE PARTITIONED BY WITH CLUSTER BY (p1, c1, c2)` | **DBR 18.1+** | Tables managées **et externes** ; minimise l'indisponibilité ; les colonnes de partition conservées comme clés deviennent des **clés de clustering hiérarchiques** (pas besoin de poser `delta.liquid.hierarchicalClusteringColumns`) |
| `ALTER TABLE t REPLACE PARTITIONED BY WITH CLUSTER BY AUTO` | DBR 18.1+ | Tables **managées UC** (Predictive Optimization) ; part des colonnes de partition actuelles |
| `CREATE OR REPLACE TABLE t CLUSTER BY (...) AS SELECT * FROM t_old` | Toutes versions supportant liquid | Réécriture complète ; à planifier |

```sql
-- DBR 18.1+ : conversion en place
ALTER TABLE prod.silver.events
REPLACE PARTITIONED BY WITH CLUSTER BY (event_date, customer_id);

-- Puis reclusteriser l'historique selon les nouvelles clés
OPTIMIZE prod.silver.events FULL;
```
- Correspondance recommandée par la doc lors d'une migration : colonnes de partition → clés de clustering ; colonnes de `ZORDER BY` → clés ; colonne générée de faible cardinalité (ex. `event_date` dérivée de `event_ts`) → remplacée par la **colonne d'origine**.
- Tables Iceberg managées : pas de conversion nécessaire, leurs définitions de partition servent déjà de clés de clustering.
- `CONVERT TO DELTA` d'une table Parquet partitionnée ne réécrit pas les données : la table garde son partitionnement initial (certaines optimisations l'exploitent).

### L'angle « layout et performance » (topic 05)
Le topic 05 traite le layout sous l'angle coût/performance : data skipping, deletion vectors, Predictive Optimization, lecture du query profile. Résumé : le partitionnement n'est presque jamais la bonne réponse de performance ; voir [05 — Layout](../05-cost-performance/02-layout.md).

## Tableaux de comparaison / de décision
### Partition, Liquid Clustering, Z-order
| Critère | Partitionnement | Liquid Clustering | Z-order |
|---|---|---|---|
| Cardinalité adaptée | Faible / connue | Faible à forte | Forte |
| Changer d'avis | Réécriture complète | `ALTER TABLE ... CLUSTER BY` + `OPTIMIZE FULL` | Relancer `OPTIMIZE ZORDER BY` |
| Petits fichiers | Risque élevé | Géré (clustering incrémental) | Dépend des partitions |
| Recommandation actuelle | Rare, tables ≥ 100 To | **Par défaut** pour les nouvelles tables | Héritage, remplacé par liquid |
| Combinable | Avec ZORDER (hors colonne de partition) | Ni partition ni ZORDER | Avec partition |
| Iceberg managé | Interprété comme clés de clustering | Oui | Non |

### Arbre de décision
| Question | Si oui | Si non |
|---|---|---|
| La table fait-elle ≥ 100 To ? | Envisager une partition alignée sur le grain, **après** avoir testé liquid | Ne pas partitionner |
| La colonne candidate a-t-elle une cardinalité faible et stable ? | Candidate possible | Clustering |
| Chaque partition ferait-elle ≥ 1 Go ? | Candidate possible | Grain plus grossier ou clustering |
| Purge/retraitement par tranche de grain indispensable ? | Argument en faveur | Aucun argument restant |
| Table managée UC ? | `CLUSTER BY AUTO` d'abord | `CLUSTER BY (...)` manuel + compaction |

## Pièges d'examen
- **Partitionner une table de quelques centaines de Go** : sous 1 To, la doc dit de ne pas partitionner.
- **Partitionner par `customer_id`, `order_id` ou un timestamp** : cardinalité trop forte → millions de petites partitions ; on clusterise sur ces colonnes.
- **Combiner `PARTITIONED BY` et `CLUSTER BY`** : erreur à la création.
- **`ZORDER BY` sur la colonne de partition** : impossible ; et ZORDER ne travaille qu'à l'intérieur d'une partition.
- **Croire que `OPTIMIZE` corrigera un sur-partitionnement** : la compaction ne fusionne pas les fichiers de partitions différentes.
- **Partitionner « pour l'atomicité des lots »** : l'ACID vient du transaction log, pas des partitions.
- **Partitionner par une colonne d'identité ou un type complexe** : non supporté.
- **`ALTER TABLE ... CLUSTER BY` sur une table partitionnée** : il faut `REPLACE PARTITIONED BY WITH CLUSTER BY` (DBR 18.1+) ou recréer la table.
- **Lire les répertoires `col=valeur` d'une table Delta depuis un outil externe** : le layout Hive n'est pas garanti (column mapping → préfixes aléatoires).

## Questions flash
1. En dessous de quelle taille la doc déconseille-t-elle tout partitionnement ?
<details><summary>Réponse</summary>

**1 To**. Entre 1 et 100 To : Liquid Clustering ; à partir de 100 To, le partitionnement peut aider, après test de liquid.
</details>

2. Quelle quantité minimale de données par partition ?
<details><summary>Réponse</summary>

**1 Go** par partition.
</details>

3. Quel type de colonne choisir pour partitionner ?
<details><summary>Réponse</summary>

Une colonne à **cardinalité faible ou connue** qui correspond au **grain** de chargement ou de purge (souvent une date), jamais un identifiant ou un timestamp.
</details>

4. Que se passe-t-il si on déclare `PARTITIONED BY (d) CLUSTER BY (a)` ?
<details><summary>Réponse</summary>

**Erreur** : partitionnement et Liquid Clustering sont incompatibles sur une même table.
</details>

5. Quel mécanisme groupe automatiquement les données d'une table non partitionnée ?
<details><summary>Réponse</summary>

L'**ingestion time clustering** : les données restent groupées par ordre d'arrivée, avec un effet proche d'une partition par date.
</details>

6. Comment convertir en place une table partitionnée vers Liquid Clustering, et à partir de quel runtime ?
<details><summary>Réponse</summary>

`ALTER TABLE t REPLACE PARTITIONED BY WITH CLUSTER BY (...)`, **DBR 18.1+** ; les colonnes de partition conservées deviennent des clés hiérarchiques. Puis `OPTIMIZE t FULL`.
</details>

7. Pourquoi ZORDER est-il moins efficace sur une table partitionnée ?
<details><summary>Réponse</summary>

Il ne réorganise les fichiers **qu'à l'intérieur de chaque partition**, et ne peut pas porter sur une colonne de partition.
</details>

8. Quels types de colonnes ne peuvent pas servir de partition ?
<details><summary>Réponse</summary>

Les types complexes (`STRUCT`, `MAP`, `ARRAY`, `VARIANT`), les champs de struct, et les colonnes d'**identité**.
</details>

9. Quel est l'intérêt d'une colonne générée `CAST(event_ts AS DATE)` comme partition ?
<details><summary>Réponse</summary>

Delta **dérive le filtre de partition** à partir d'un filtre sur `event_ts` : le pruning fonctionne même si la requête ne filtre pas sur `event_date`.
</details>

10. Une table de 50 To est filtrée par date et jointe sur `customer_sk`. Partition ?
<details><summary>Réponse</summary>

Non : entre 1 et 100 To, **Liquid Clustering** sur `(sale_date, customer_sk)` (ou `CLUSTER BY AUTO` si managée).
</details>

## Sources
- https://docs.databricks.com/aws/en/tables/partitions — seuils 1 To / 100 To, 1 Go par partition, types supportés, ingestion time clustering, Z-order et partitions
- https://docs.databricks.com/aws/en/delta/clustering — incompatibilité, `REPLACE PARTITIONED BY WITH CLUSTER BY` (DBR 18.1+), clés hiérarchiques, mapping de migration
- https://docs.databricks.com/aws/en/tables/automatic-liquid-clustering — `CLUSTER BY AUTO`
- https://docs.databricks.com/aws/en/delta/generated-columns — colonnes générées pour la partition, colonne d'identité non partitionnable
- https://docs.databricks.com/aws/en/delta/tune-file-size — optimized writes par défaut sur tables partitionnées
- https://docs.databricks.com/aws/en/sql/language-manual/delta-optimize — ZORDER, `OPTIMIZE ... WHERE` sur colonnes de partition / clustering
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-materialized-view — `CLUSTER BY` vs `PARTITIONED BY` sur une MV
- https://docs.databricks.com/aws/en/ldp/best-practices/dimensional-modeling — flows `REPLACE WHERE` pour retraiter une fenêtre de faits
