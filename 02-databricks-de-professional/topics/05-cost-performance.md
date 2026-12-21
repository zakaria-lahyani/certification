# 5. Cost & Performance Optimization — 15 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md)

Environ 9 questions. C'est la section où les examens blancs d'avant oct. 2026 induisent le plus en erreur (ZORDER, partitionnement, `OPTIMIZE` manuel, `CACHE SELECT`).

## Fiches détaillées par sujet
- [Ce que la plateforme fait à ta place](05-cost-performance/01-plateforme.md) — tables managées UC, `SET MANAGED`, Predictive Optimization (opérations, héritage, exclusions, table système), `CLUSTER BY AUTO`
- [Layout et data skipping](05-cost-performance/02-layout.md) — liquid clustering vu côté requêtes, seuils de partitionnement, stats sur 32 colonnes, taille de fichiers et auto compaction
- [Écritures : deletion vectors et row-level concurrency](05-cost-performance/03-ecritures.md) — DV et petits `MERGE`, versions DBR, `REORG ... APPLY (PURGE)` puis `VACUUM`, conflits et isolation
- [Traitement incrémental : CDF et skipChangeCommits](05-cost-performance/04-incremental.md) — activation, `table_changes`, preimage/postimage, stream CDF + `MERGE`, `skipChangeCommits`, CDF automatique
- [Caches](05-cost-performance/05-cache.md) — disk cache (ex-Delta cache), cache Spark et cache serverless, caches de résultats des SQL warehouses, `CACHE SELECT` ignoré
- [Query profile](05-cost-performance/06-query-profile.md) — accès et droits, pruning du scan, broadcast vs sort-merge, AQE, shuffle, spill, skew, performance insights
- [Leviers de coût](05-cost-performance/07-couts.md) — serverless standard vs performance optimized, job compute, auto-termination, spot, pools, policies, SQL warehouses, `system.billing.usage`

## Ce qu'il faut maîtriser

### 1. Ce que la plateforme fait à ta place (objectif 1)
| Fonction | Maintenance supprimée | Conditions |
|---|---|---|
| **Tables managées UC** | Chemins, stockage, cycle de vie des fichiers ; taille de fichiers réglée automatiquement ; **metadata caching** (moins d'appels au log cloud) ; fichiers supprimés après `DROP` (récupérables 7 jours par défaut avec `UNDROP TABLE`) | Format Delta par défaut, Iceberg possible. Prérequis de PO et de `CLUSTER BY AUTO` |
| **Predictive Optimization (PO)** | Planifier `OPTIMIZE`, `VACUUM`, `ANALYZE`, `REFRESH INDEX` ; collecte des stats à l'écriture | **Activée par défaut**. Tables managées UC (Delta et Iceberg) uniquement. Plan **Premium**, région supportée |
| **Liquid Clustering** | Choisir partitions et ZORDER ; réécrire la table pour changer de clé | Clés modifiables sans réécriture ; `OPTIMIZE` incrémental |
| **`CLUSTER BY AUTO`** | Choisir **et faire évoluer** les clés | Table managée UC, **PO activée**, DBR **15.4 LTS+** |
| **Background auto compaction** | Compacter les petits fichiers | Tables managées UC ; ne demande **pas** PO |

**Predictive Optimization en détail**
- Son `OPTIMIZE` fait le clustering incrémental des tables liquid. Il ne fait **jamais de `ZORDER`**.
- Elle tourne sur du **serverless jobs** (SKU serverless jobs), de façon **asynchrone**. C'est PO qui décide quand une opération vaut le coût.
- Héritage **compte → catalog → schema → table**. Chaque niveau vaut `ENABLE`, `DISABLE` ou `INHERIT` :
```sql
ALTER CATALOG main ENABLE PREDICTIVE OPTIMIZATION;
ALTER SCHEMA main.sandbox DISABLE PREDICTIVE OPTIMIZATION;
ALTER TABLE main.sandbox.t INHERIT PREDICTIVE OPTIMIZATION;   -- reprend la valeur du schéma : DISABLE
DESCRIBE SCHEMA EXTENDED main.sandbox;    -- champ Predictive Optimization (+ "inherited from")
SELECT * FROM system.storage.predictive_optimization_operations_history;
```
- Désactiver PO au niveau du compte n'affecte pas les catalogs ou schémas où elle est explicitement `ENABLE`.
- Le `VACUUM` de PO respecte `delta.deletedFileRetentionDuration` (**7 jours** par défaut). PO ne change **jamais** la rétention.
- Après activation, il faut un commit sur la table depuis Databricks pour que PO la prenne en charge.
- Exclusions : tables **externes**, tables reçues par **OpenSharing** (Delta Sharing).
- Quand PO est active, on **supprime** les jobs planifiés `OPTIMIZE` / `VACUUM` / `ANALYZE`.

**Convertir une table externe en managée** (pour profiter de tout ce qui précède) :
```sql
ALTER TABLE main.raw.clicks_ext SET MANAGED;   -- DBR 17.3 LTS+ ou serverless ; retour arrière : UNSET MANAGED
```

### 2. Choisir la technique selon le profil d'accès (objectif 2)
| Profil d'accès / contrainte | Technique | Pourquoi |
|---|---|---|
| Nombreux petits `MERGE` / `UPDATE` / `DELETE` sur une grosse table | **Deletion vectors** | Pas de réécriture du fichier entier (moins de write amplification) |
| Filtres connus et stables sur 1 à 4 colonnes, forte cardinalité, skew | **Liquid Clustering** `CLUSTER BY (a, b)` | Data skipping ciblé, clés modifiables |
| Requêtes qui évoluent ou mal connues, table managée UC + PO | **`CLUSTER BY AUTO`** | Clés choisies d'après l'historique des requêtes |
| Écritures concurrentes (plusieurs `MERGE` en parallèle) | Table **non partitionnée** + DV (row-level concurrency), liquid | Conflits seulement si la **même ligne** est modifiée |
| Table < 1 To | **Pas de partitionnement** | Règle chiffrée de la doc |
| Table ≥ 100 To avec une colonne de date évidente et des partitions ≥ 1 Go | Partitionnement **peut** aider | Mais essayer le liquid d'abord |
| `MERGE` sur une table partitionnée qui réécrit trop de fichiers | **Convertir en liquid** | Sur table partitionnée, `MERGE` peut réécrire les fichiers au lieu d'écrire des DV |
| Table externe ou lue par un client Delta ancien | Prudence avec DV et liquid | Upgrade du protocole : les clients non compatibles ne lisent plus |
| Exposer les changements à l'aval | **Change Data Feed** (pas une technique de layout) | Voir §5 |

### 3. Deletion vectors (DV)
- **Merge-on-read** : un `DELETE`, `UPDATE` ou `MERGE` marque les lignes modifiées dans un fichier de DV, au lieu de réécrire tout le Parquet. Les nouvelles versions des lignes mises à jour sont écrites dans de nouveaux fichiers. La lecture applique les DV.
- Activation : `delta.enableDeletionVectors = true`. Un **réglage de workspace** active les DV sur les nouvelles tables (SQL warehouse ou DBR 14.3 LTS+) ; la valeur par défaut varie selon la région. Les tables Iceberg v3 ont les DV par défaut.
- Photon **n'est pas obligatoire** pour écrire des DV. Avec Photon : `DELETE`, `UPDATE` et `MERGE` dès DBR 12.2 LTS. Sans Photon : `DELETE` 12.2 LTS, `UPDATE` 14.1, `MERGE` 14.3 LTS. Toutes les optimisations : DBR 14.3 LTS+. Lecture : DBR 12.2 LTS+.
- Les lignes ne sont supprimées physiquement que par une réécriture : `OPTIMIZE`, `REORG TABLE ... APPLY (PURGE)`, ou une auto compaction qui réécrit le fichier. La compaction ne garantit pas que **tous** les DV soient appliqués.
- **Suppression physique** (RGPD, coût de stockage) :
```sql
DELETE FROM main.silver.customers WHERE customer_id = 42;   -- soft delete via DV
REORG TABLE main.silver.customers APPLY (PURGE);            -- réécrit les fichiers qui portent des DV
VACUUM main.silver.customers;                                -- après la rétention : supprime les anciens fichiers
```
- Activer les DV **upgrade le protocole** de la table. On peut retirer la fonctionnalité (`DROP FEATURE`) en DBR 16.4 LTS+.
- **Row-level concurrency** : DBR 14.3 LTS+, table **non partitionnée**, DV activés. Elle est alors automatique. Avec le **row tracking** en plus, elle résout aussi les conflits entre écritures et `OPTIMIZE` (liquid). Désactiver les DV désactive la row-level concurrency.
- Sur une table **partitionnée**, `MERGE` peut réécrire les fichiers touchés au lieu d'écrire des DV. Sur une table non partitionnée (liquid compris), il écrit des DV.

### 4. Liquid Clustering vs partitionnement / ZORDER (objectif 6)
```sql
CREATE TABLE main.silver.events (...) CLUSTER BY (customer_id, event_date);
ALTER TABLE main.silver.events CLUSTER BY (event_type);   -- nouvelles clés, l'existant n'est pas réécrit
ALTER TABLE main.silver.events CLUSTER BY AUTO;           -- automatic liquid clustering
ALTER TABLE main.silver.events CLUSTER BY NONE;           -- désactive, ne réécrit rien
OPTIMIZE main.silver.events;          -- incrémental : ne clusterise que ce qui doit l'être
OPTIMIZE main.silver.events FULL;     -- reclusterise tout l'existant (DBR 16.0+), après changement de clés
ALTER TABLE main.silver.events_part REPLACE PARTITIONED BY WITH CLUSTER BY (event_date, device_id); -- DBR 18.1+
DESCRIBE DETAIL main.silver.events;   -- clusteringColumns
```

| Critère | Partitionnement | ZORDER | **Liquid Clustering** |
|---|---|---|---|
| Changer les clés | Réécriture complète | À refaire à chaque `OPTIMIZE` | `ALTER TABLE ... CLUSTER BY`, sans réécriture |
| Forte cardinalité | ❌ (petits fichiers) | ✅ | ✅ |
| Petites tables (< 1 To) | ❌ | ✅ mais manuel | ✅ |
| Incrémental | — | Pas idempotent, vise l'incrémental | ✅ |
| Combinable | Avec ZORDER (pas sur la colonne de partition) | Avec partitions | ❌ **ni partition ni ZORDER** |
| Clés automatiques | ❌ | ❌ | ✅ `CLUSTER BY AUTO` |
| Concurrence | Conflits par fichier | Conflits avec `OPTIMIZE ZORDER` | Row-level concurrency |
| Maintenance par PO | Compaction seulement | **Jamais** (PO ne fait pas de ZORDER) | ✅ clustering incrémental |

**Règles chiffrées de la doc**
| Taille de table | Recommandation |
|---|---|
| < 1 To | **Ne pas partitionner** |
| 1 To à 100 To | **Liquid Clustering** plutôt que partitionnement |
| ≥ 100 To | Partitionner *peut* aider ; tester le liquid d'abord |
| Toute partition | **≥ 1 Go** de données |

- **4 clés maximum**. L'ordre n'a pas d'importance. Si deux colonnes sont très corrélées, n'en garder qu'une.
- Sur les tables **< 10 To**, trop de clés dégrade les filtres sur **une seule** colonne.
- Les clés doivent avoir des **statistiques** (32 premières colonnes par défaut). Types : date, timestamp, string, numériques. Pas de types complexes.
- **Clustering on write** : `INSERT INTO`, CTAS/RTAS, `COPY INTO` (Parquet), append. Seulement si la transaction dépasse **16 × la taille de fichier cible**. Streaming : seulement avec un réglage dédié. Conclusion : `OPTIMIZE` régulier (ou PO).
- Le liquid est **GA** pour Delta en DBR 15.4 LTS+ ; écrire dans une table clusterisée demande DBR 13.3 LTS+.
- **`CLUSTER BY AUTO`** : les clés ne changent que si le gain estimé du data skipping dépasse le coût du clustering. Pas de clés sur les petites tables ou peu requêtées. Vérification : `clusterByAuto = true` dans `SHOW TBLPROPERTIES`. Fonctionne aussi sur les materialized views et streaming tables.
- ⚠️ Un `CREATE OR REPLACE` **sans** `CLUSTER BY AUTO` désactive le clustering automatique.
- **ZORDER** : efficacité qui baisse avec chaque colonne ajoutée ; inutile sur une colonne sans stats ; fichiers équilibrés en nombre de lignes, pas en taille.
- Une table non partitionnée bénéficie déjà de l'**ingestion time clustering**.

### 5. Data skipping et taille des fichiers
- Stats par fichier (min, max, nulls, nombre de lignes) collectées à l'écriture sur les **32 premières colonnes** du schéma.
- `delta.dataSkippingNumIndexedCols` : nombre de colonnes (dépend de l'ordre des colonnes).
- `delta.dataSkippingStatsColumns` (DBR 13.3 LTS+) : liste explicite, **prioritaire** sur `NumIndexedCols`.
- Changer ces propriétés ne recalcule **pas** les stats existantes → `ANALYZE TABLE t COMPUTE DELTA STATISTICS` (DBR 14.3 LTS+).
- Sur tables managées UC, PO peut collecter des stats sur des colonnes très filtrées au-delà des 32 premières.
- Les longues chaînes sont tronquées dans les stats : exclure les colonnes texte longues et rarement filtrées.
- Le data skipping ne fonctionne pas pour les recherches de sous-chaîne (`LIKE '%x%'`).

| Réglage | Effet | À savoir |
|---|---|---|
| **Auto compaction** `delta.autoOptimize.autoCompact` | Compacte après l'écriture, sur le cluster qui écrit (synchrone) | `auto` recommandé, `true` = 128 Mo fixe |
| **Optimized writes** `delta.autoOptimize.optimizeWrite` | Meilleure taille de fichier à l'écriture | Surtout utile sur tables partitionnées ; par défaut pour `MERGE` et `UPDATE`/`DELETE` avec sous-requête |
| `delta.targetFileSize` | Taille cible pour `OPTIMIZE`, liquid, compaction | Sur table managée UC, seul `OPTIMIZE` la respecte |
| Autotuning par taille | < 2,56 To : 256 Mo ; 2,56 à 10 To : 256 Mo → 1 Go ; > 10 To : 1 Go | Sans `targetFileSize` |

- Sur tables managées UC : taille de fichiers réglée **automatiquement**. Les réglages manuels ne s'appliquent pas, garder les valeurs par défaut.
- Ne pas faire `coalesce(n)` / `repartition(n)` juste avant une écriture avec optimized writes.

### 6. Cache disque (« Delta cache ») vs cache Spark (objectif 3)
Le cache disque s'appelait **Delta cache** (et DBIO cache). L'examen emploie encore ce nom.

| | **Cache disque** | Cache Spark `.cache()` / `persist()` / `CACHE TABLE` |
|---|---|---|
| Stockage | Fichiers locaux (**SSD**) des workers, format intermédiaire rapide | Blocs en mémoire (selon le storage level) |
| S'applique à | Fichiers **Parquet / Delta** lus depuis S3, ADLS, GCS… | N'importe quel DataFrame ou RDD |
| Déclenchement | **Automatique** à la première lecture | **Manuel**, dans le code |
| Disponibilité | Par défaut sur les types d'instance compatibles (SSD), flag `spark.databricks.io.cache.enabled` | Toujours |
| Éviction | LRU, **tout changement de fichier**, redémarrage du cluster | LRU ou `unpersist()` |
| Cohérence | Détecte création, modification, suppression : entrées obsolètes invalidées | Ne voit pas les écritures faites ensuite par d'autres |
| Idéal pour | **Lectures répétées des mêmes tables** | Réutiliser un résultat calculé coûteux dans la même session |

- Le cache utilise au plus la **moitié** du SSD local. Réglages à la création du cluster : `spark.databricks.io.cache.maxDiskUsage`, `maxMetaDataCache`, `compression.enabled`.
- Choisir un type d'instance **cache-accelerated** (SSD) : il est préconfiguré.
- ⚠️ **`CACHE SELECT` est ignoré** sur les SQL warehouses et en DBR 14.2+ : un algorithme de cache amélioré le remplace.
- Avec l'autoscaling, un worker retiré perd son cache.
- **SQL warehouses** : cache disque automatique (même cycle de vie que le cache local de résultats), **plus** les caches de résultats :
  - cache local (par cluster, perdu au redémarrage) ;
  - **remote result cache** (serverless uniquement, 24 h, partagé entre warehouses du workspace, ODBC/JDBC et Statement API) ;
  - invalidés dès que les tables sous-jacentes changent. Désactiver pour un benchmark : `SET use_cached_result = false`.
- Serverless (notebooks, jobs) : le cache n'est pas configurable ; `df.cache()` ne se comporte pas comme le cache Spark classique (à vérifier : la doc ne détaille pas la présence du cache disque sur le compute serverless).

### 7. Change Data Feed (objectif 4)
```sql
ALTER TABLE main.silver.customers SET TBLPROPERTIES (delta.enableChangeDataFeed = true);
SELECT * FROM table_changes('main.silver.customers', 12);           -- de la version 12 à la dernière
SELECT * FROM table_changes('main.silver.customers', 12, 15);       -- intervalle inclusif
SELECT * FROM table_changes('main.silver.customers', '2027-03-01 00:00:00');
```
```python
(spark.readStream
      .option("readChangeFeed", "true")
      .option("startingVersion", 12)          # ou startingTimestamp ; endingVersion en batch
      .table("main.silver.customers"))
```
- Colonnes ajoutées : `_change_type`, `_commit_version` (version Delta), `_commit_timestamp`.
- Valeurs de `_change_type` : `insert`, `update_preimage` (avant), `update_postimage` (après), `delete`. Un `UPDATE` produit **2 lignes**.
- En **batch**, la version de départ est obligatoire. En **streaming** sans point de départ, le premier run renvoie le snapshot courant en `insert`, puis les changements.
- Lisible seulement **à partir de l'activation**, et dans la limite de la rétention : `VACUUM` supprime les fichiers de changements (`_change_data`), le reste suit la rétention du log. Le CDF n'est **pas** un historique permanent : pour archiver, écrire le flux dans une table.
- Pas de lecture CDF sur un intervalle contenant un changement de schéma **non additif** (rename, drop, changement de type) : découper l'intervalle.
- CDF **automatique** : pas de lecture sur une table avec **row filter / column mask** (ABAC compris), sauf pour les principaux exemptés (limite documentée pour le CDF automatique uniquement).
- Coût : léger surcoût de stockage (fichiers de changements). Les insert-only et les suppressions de partitions entières n'écrivent pas de fichiers : le CDF est calculé depuis le log.
- Nouveauté : un **CDF automatique** (DBR 19+, tables UC avec row tracking) calcule les changements à la lecture, sans propriété par table. Le guide d'examen parle du CDF classique : réponse attendue = `delta.enableChangeDataFeed`.

| Besoin aval | Outil |
|---|---|
| Lire les inserts **seulement** d'une table Delta en streaming | `readStream.table()` (la source doit être append-only) |
| Source qui reçoit des `UPDATE`/`MERGE`, et l'aval ignore ces changements | `skipChangeCommits = true` (`ignoreChanges` est déprécié) |
| **Propager updates et deletes** en aval (silver → gold, sync externe) | **CDF** (`readChangeFeed`) |
| Appliquer un flux CDC en SCD 1 / 2 dans un pipeline | **AUTO CDC** (souvent alimenté par le CDF) |
| Optimiser l'**écriture** des petits MERGE | **Deletion vectors** (rien à voir avec le CDF) |

### 8. Query profile : lire les goulots (objectif 5)
**Où l'ouvrir**
- **Query History** → requête → *See query profile*.
- Notebook sur SQL warehouse ou serverless : *See performance* sous la cellule → requête.
- Job serverless : run → **Timeline** → tâche → clic sur une requête. Pipeline : onglet *Query History*.
- Droits : propriétaire de la requête, ou **CAN MONITOR** sur le warehouse. Partage par URL (CAN MANAGE) ou export **JSON** puis *Import query profile*.
- Une requête servie par le **cache de résultats** n'a pas de profil.
- Compute classique : la Spark UI (onglet SQL / DataFrame) donne la même lecture du plan.

**Ce qu'on y lit**
- Panneau de résumé : wall-clock duration, **aggregated task time**, I/O (lu, écrit).
- Graphe d'opérateurs avec métriques au choix : **Time spent**, **Memory peak**, **Rows**. *Top operators* = les plus longs. Mode **verbose** pour voir les opérateurs cachés.
- Nœud **Scan** : fichiers et octets lus, avec une icône de filtre qui donne le **pourcentage élagué** (pruning).
- Opérateurs : Scan, Filter, Join, **Shuffle / Exchange** (déplacement de données entre executors, coûteux), Hash / Sort (agrégations), Union.
- **Performance insights** (classés par impact), bouton *Optimize* (Genie Code).

**Stratégies de jointure**
| Stratégie | Quand | Signe dans le plan |
|---|---|---|
| **Broadcast hash join** | Un côté petit (seuil statique 10 Mo, AQE 30 Mo) ou hint `BROADCAST` | Pas de shuffle du gros côté |
| **Sort-merge join** | Deux gros côtés, défaut Spark | Exchange **+ Sort** des deux côtés |
| **Shuffle hash join** | Gros côtés, hash côté build ; Photon remplace les sort-merge par des hash joins | Exchange des deux côtés, pas de Sort |
| Nested loop | Condition non équi | Coûteux, à éviter |

- Hints : `BROADCAST` (alias `BROADCASTJOIN`, `MAPJOIN`), `MERGE` (`SHUFFLE_MERGE`), `SHUFFLE_HASH`, `SHUFFLE_REPLICATE_NL`. Priorité : `BROADCAST` > `MERGE` > `SHUFFLE_HASH` > `SHUFFLE_REPLICATE_NL`. Le moteur n'est pas obligé de suivre un hint.
- AQE convertit un sort-merge en broadcast à l'exécution si un côté est assez petit. L'insight `HISTORY_BASED_JOIN_STRATEGY` signale un broadcast choisi d'après des requêtes passées.

**Symptôme → fix**
| Symptôme dans le profil / insight | Diagnostic | Remède |
|---|---|---|
| Scan : fichiers lus ≈ fichiers totaux, pruning ≈ 0 % | Data skipping inefficace | Liquid Clustering (ou `AUTO`) sur les colonnes filtrées, puis `OPTIMIZE` ; filtrer sur la colonne brute |
| `COVERAGE_STATS_DELTA` (stats Partial / Unavailable) | Colonne filtrée sans stats (au-delà de 32) | `dataSkippingStatsColumns` + `ANALYZE ... COMPUTE DELTA STATISTICS`, ou PO |
| `COVERAGE_FILTER_KEYS_CLUSTERING` / `..._PARTITIONING` | Filtres qui n'utilisent pas les clés | Filtrer sur les clés, ou changer les clés |
| `DATA_FILE_SIZE` : milliers de petits fichiers | Petits fichiers, sur-partitionnement | PO, `OPTIMIZE`, partitionné → liquid |
| `MANUAL_DATA_LAYOUT` | Layout entretenu à la main | Table managée + PO + `CLUSTER BY AUTO` |
| Sort-merge avec un côté petit, gros Exchange | Mauvaise stratégie de jointure | Hint `BROADCAST`, stats à jour (`ANALYZE ... COMPUTE STATISTICS`) |
| Join qui sort bien plus de lignes qu'il n'en lit (`EXPLODING_JOIN`) | Condition de jointure fausse, clé non unique | Corriger la condition, dédoublonner |
| `SELECTIVE_JOIN` | Jointure qui élimine presque tout | Filtrer avant la jointure |
| Gros volume en Shuffle, `DATA_SPILL` | Mémoire insuffisante, partitions trop grosses | Projeter et filtrer tôt, warehouse plus grand, `shuffle.partitions=auto` |
| `DATA_SKEW`, une tâche bien plus longue | Skew | AQE skew join (jointures), salting / pré-agrégation, broadcast |
| `COVERAGE_PHOTON` | Opérateur hors Photon (Python UDF, RDD) | Fonction native ou SQL |
| `WIDE_PROJECTION` | `SELECT *` | Ne lire que les colonnes utiles |
| `EXCESSIVE_QUEUE_TIME` | File d'attente du warehouse | Augmenter le **max clusters** (concurrence) |
| `CONCURRENT_WRITE` | Conflits d'écriture | DV + table non partitionnée, revoir le planning |

### 9. Photon, serverless et leviers de coût (léger)
- **Photon** : moteur vectorisé C++. Activé sur serverless, SQL warehouses et pipelines serverless. Accélère scans, jointures (hash), agrégations, écritures Delta/Parquet, `MERGE`/`UPDATE`/`DELETE`. Requis pour le *predictive I/O* et le *dynamic file pruning* dans `MERGE`/`UPDATE`/`DELETE`.
  - Pas de support des UDF, des API RDD et Dataset : retour au moteur Spark pour ces opérateurs.
  - Peu de gain sur les requêtes de moins de 2 s. Taux de DBU différent sur le compute classique.
- **Serverless jobs et pipelines** : mode **performance optimized** (défaut, démarrage en moins d'une minute) ou **standard** (4 à 6 min de démarrage, **moins de DBU**). Même runtime, mêmes résultats. Champ `performance_target: STANDARD | PERFORMANCE_OPTIMIZED` (bundles, API). Ne s'applique ni aux notebooks interactifs, ni au compute classique, ni aux SQL warehouses.
- **Compute classique** :
  - **Job compute** (moins cher en DBU) plutôt qu'all-purpose pour la production ;
  - **auto-termination** sur l'all-purpose ;
  - **spot** pour les workers (le driver en on-demand), instances **fleet**, **pools** pour démarrer plus vite ;
  - **compute policies** pour plafonner tailles et types.
- **SQL warehouses** : serverless (démarrage rapide, pas de coût à l'arrêt), **auto stop**, taille (= performance d'une requête) vs **max clusters** (= concurrence).

## Mind map
```mermaid
mindmap
  root((Cost et Perf))
    Plateforme
      Tables managees UC
      Predictive Optimization
        OPTIMIZE VACUUM ANALYZE
        Heritage compte catalog schema
        Jamais externe jamais ZORDER
      CLUSTER BY AUTO
    Layout
      Liquid Clustering
        4 cles max
        OPTIMIZE FULL apres changement
        Ni partition ni ZORDER
      Partition si 100 To
      Stats 32 colonnes
      Fichiers auto compaction
    Ecritures
      Deletion vectors
        Petits MERGE
        REORG PURGE puis VACUUM
      Row level concurrency
    Incremental
      Change Data Feed
        table_changes
        preimage postimage
      skipChangeCommits
    Cache
      Disk cache SSD auto
      Cache Spark manuel
      Result cache warehouse
    Query profile
      Pruning du scan
      Broadcast vs sort merge
      Shuffle et spill
      Performance insights
    Couts
      Serverless standard mode
      Job compute auto termination
```

## Cheat codes
- **« Petits MERGE → DV »** : deletion vectors contre la write amplification.
- **« DV = soft delete ; PURGE + VACUUM = hard delete »** : pour le RGPD, `REORG ... APPLY (PURGE)`, puis `VACUUM` après la rétention.
- **« Je sais filtrer → CLUSTER BY cols. Je ne sais pas → CLUSTER BY AUTO »**.
- **« AUTO = UC managé + PO + 15.4 »**.
- **« L-4 »** : liquid = 4 clés max, ni partition ni ZORDER.
- **« FULL après changement »** : nouvelles clés → `OPTIMIZE ... FULL` pour l'historique.
- **« 1 / 100 / 1 »** : moins de 1 To on ne partitionne pas, partition seulement vers 100 To, chaque partition ≥ 1 Go.
- **« PO = OVA(R), managé seulement, jamais ZORDER »** : OPTIMIZE, VACUUM, ANALYZE, REFRESH INDEX.
- **« PO fait le ménage, pas la rétention »** : 7 jours par défaut, inchangés.
- **« INHERIT = regarde le parent »** : compte → catalog → schema → table.
- **« DV écrit, CDF raconte »** : DV = stockage des changements. CDF = publication des changements.
- **« Pré / Post = 2 lignes par UPDATE »** : en aval, ignorer `update_preimage`.
- **« Stream cassé par un MERGE → CDF ou skipChangeCommits »**.
- **« 32 colonnes de stats »** : au-delà, `dataSkippingStatsColumns` + `ANALYZE ... COMPUTE DELTA STATISTICS`.
- **« Fichiers lus = fichiers totaux → skipping raté »**.
- **« Petite table dans un sort-merge → broadcast »**.
- **« Exchange = shuffle »**.
- **« Relire souvent les mêmes fichiers → cache disque, SSD, automatique »** ; `CACHE SELECT` est ignoré aujourd'hui.
- **« Taille = vitesse, clusters = concurrence »** pour un SQL warehouse.
- **« Standard = moins cher, plus lent à démarrer »** (serverless jobs).

## Pièges d'examen
- **`ZORDER BY` comme réponse par défaut** : courant dans les anciens examens blancs. Le liquid est la réponse attendue, et il est incompatible avec ZORDER.
- **Partitionner par clé primaire** ou par colonne à forte cardinalité : des millions de petits fichiers.
- **Partitionner une table de 300 Go** : moins de 1 To, on ne partitionne pas.
- **`VACUUM ... RETAIN 0 HOURS` après chaque MERGE** : casse le time travel et les lecteurs en cours, et ne réduit pas la write amplification.
- **Désactiver Predictive Optimization pour « éviter des réécritures »** : elle réduit justement la maintenance.
- **Predictive Optimization sur une table externe** : tables managées UC uniquement. Convertir avec `SET MANAGED`.
- **Attendre de PO qu'elle fasse du ZORDER** ou qu'elle raccourcisse la rétention : jamais.
- **Croire qu'un `DELETE` avec DV efface physiquement la donnée** : il faut `REORG ... APPLY (PURGE)`, puis `VACUUM`.
- **Croire que les DV exigent Photon** : non, le support des écritures dépend de la version du DBR.
- **Confondre CDF et deletion vectors** : le CDF ne réduit pas le coût des MERGE, les DV n'exposent pas les changements.
- **Lire le CDF d'avant l'activation**, ou au-delà de la rétention : impossible.
- **Agréger `update_preimage` et `update_postimage`** : double comptage.
- **Streamer une table qui reçoit des `MERGE`** sans CDF ni `skipChangeCommits` : le stream échoue.
- **Changer les clés de clustering et attendre une réorganisation immédiate** : seulement les nouvelles écritures, ou `OPTIMIZE FULL`.
- **`CREATE OR REPLACE` sans `CLUSTER BY AUTO`** : le clustering automatique est perdu.
- **`CLUSTER BY AUTO` sur une table externe ou avec PO désactivée** : il en dépend.
- **Plus de 4 clés de clustering**, ou une colonne `MAP`/`ARRAY` comme clé.
- **`.cache()` pour accélérer des dashboards SQL** : c'est le cache disque (automatique) et les caches de résultats.
- **`CACHE SELECT` pour préchauffer** : ignoré sur SQL warehouses et en DBR 14.2+.
- **Monter le max clusters d'un warehouse pour une requête lente qui spille** : c'est la **taille** qui compte ; le max clusters gère la concurrence.
- **Chercher la Spark UI sur serverless** : il faut le query profile.

## Lab guidé
**Durée** : 75–90 min. **Environnement** : Databricks **Free Edition** (serverless uniquement, catalog `workspace`). Limites :
- Pas de compute classique → **pas de démonstration contrôlée du cache disque** (partie F, à faire sur un workspace d'essai Azure/AWS).
- PO et `system.storage.*` peuvent être indisponibles ou vides en Free Edition (à vérifier). PO agit de façon asynchrone.
- Les volumes sont modestes : les écarts de pruning sont nets, les écarts de temps beaucoup moins.

### A. Préparer les données (10 min)
1. Créer le schéma et un volume pour les checkpoints :
```sql
CREATE SCHEMA IF NOT EXISTS workspace.lab05;
CREATE VOLUME IF NOT EXISTS workspace.lab05.chk;
```
2. Générer 20 M de lignes (ordre aléatoire, pour ne pas profiter de l'ingestion time clustering) :
```python
from pyspark.sql import functions as F
src = (spark.range(20_000_000)
  .withColumn("customer_id", (F.rand(1) * 200_000).cast("int"))
  .withColumn("event_date", F.expr("date_add('2026-01-01', cast(rand(2) * 365 as int))"))
  .withColumn("device_id", (F.rand(3) * 5_000).cast("int"))
  .withColumn("amount", F.round(F.rand(4) * 100, 2))
  .withColumn("payload", F.md5(F.col("id").cast("string")))
  .orderBy(F.rand(5)))
src.write.mode("overwrite").saveAsTable("workspace.lab05.src")
```

### B. Partitionné vs ZORDER vs liquid dans le query profile (25 min)
3. Créer trois copies, avec la même taille cible de fichiers pour comparer :
```sql
CREATE OR REPLACE TABLE workspace.lab05.ev_part PARTITIONED BY (event_date)
  TBLPROPERTIES ('delta.targetFileSize' = '16mb') AS SELECT * FROM workspace.lab05.src;

CREATE OR REPLACE TABLE workspace.lab05.ev_z
  TBLPROPERTIES ('delta.targetFileSize' = '16mb') AS SELECT * FROM workspace.lab05.src;
OPTIMIZE workspace.lab05.ev_z ZORDER BY (customer_id);

CREATE OR REPLACE TABLE workspace.lab05.ev_lc CLUSTER BY (customer_id)
  TBLPROPERTIES ('delta.targetFileSize' = '16mb') AS SELECT * FROM workspace.lab05.src;
OPTIMIZE workspace.lab05.ev_lc;
```
4. Comparer la structure :
```sql
DESCRIBE DETAIL workspace.lab05.ev_part;  -- numFiles, partitionColumns
DESCRIBE DETAIL workspace.lab05.ev_z;
DESCRIBE DETAIL workspace.lab05.ev_lc;    -- clusteringColumns = ["customer_id"]
```
   👉 **Attendu** : `ev_part` a au moins 365 fichiers d'environ 2–3 Mo (une partition par jour, bien en dessous de 1 Go par partition). `ev_z` et `ev_lc` ont moins de fichiers, plus gros.
5. Lancer la même requête filtrée sur `customer_id` sur chaque table (changer la valeur à chaque fois pour éviter tout cache de résultats) :
```sql
SELECT count(*), sum(amount) FROM workspace.lab05.ev_part WHERE customer_id = 4242;
SELECT count(*), sum(amount) FROM workspace.lab05.ev_z    WHERE customer_id = 4243;
SELECT count(*), sum(amount) FROM workspace.lab05.ev_lc   WHERE customer_id = 4244;
```
6. Pour chaque cellule : *See performance* → requête → *See query profile* → nœud **Scan** → fichiers lus / élagués, octets lus.
   👉 **Attendu** : `ev_part` lit presque **tous** les fichiers (pruning ≈ 0 %, la partition ne sert à rien pour ce filtre). `ev_z` et `ev_lc` élaguent la grande majorité des fichiers.
7. Refaire avec un filtre sur la date (`WHERE event_date = '2026-03-01'`).
   👉 **Attendu** : `ev_part` élague par partition (1 seule lue). `ev_z` et `ev_lc` lisent presque tout. C'est le cas d'usage du changement de clés.
8. Changer les clés du liquid sans réécrire, puis reclusteriser :
```sql
ALTER TABLE workspace.lab05.ev_lc CLUSTER BY (customer_id, event_date);
SELECT count(*) FROM workspace.lab05.ev_lc WHERE event_date = '2026-03-02';  -- profil : peu de pruning
OPTIMIZE workspace.lab05.ev_lc FULL;
SELECT count(*) FROM workspace.lab05.ev_lc WHERE event_date = '2026-03-03';  -- profil : pruning en hausse
DESCRIBE HISTORY workspace.lab05.ev_lc;  -- CLUSTER BY, puis OPTIMIZE avec ses métriques
```
   👉 **Attendu** : avant `FULL`, les données existantes gardent l'ancien layout (peu de pruning sur la date). Après, le filtre sur la date élague nettement plus, mais moins qu'avec une seule clé : deux clés se partagent le layout (sur une table < 10 To, plus de clés = filtres mono-colonne moins efficaces).
9. Vérifier les incompatibilités (une **erreur** attendue à chaque commande) :
```sql
OPTIMIZE workspace.lab05.ev_lc ZORDER BY (device_id);
CREATE TABLE workspace.lab05.bad (a INT, d DATE) PARTITIONED BY (d) CLUSTER BY (a);
```
10. Optionnel (DBR 18.1+ ; disponibilité en serverless Free Edition à vérifier) : convertir la table partitionnée.
```sql
ALTER TABLE workspace.lab05.ev_part REPLACE PARTITIONED BY WITH CLUSTER BY (event_date, customer_id);
```

### C. Deletion vectors avec MERGE (15 min)
11. Deux tables identiques, avec et sans DV :
```sql
CREATE OR REPLACE TABLE workspace.lab05.cust_dv  TBLPROPERTIES ('delta.enableDeletionVectors' = true)
  AS SELECT customer_id, max(amount) AS amount FROM workspace.lab05.src GROUP BY customer_id;
CREATE OR REPLACE TABLE workspace.lab05.cust_nodv TBLPROPERTIES ('delta.enableDeletionVectors' = false)
  AS SELECT * FROM workspace.lab05.cust_dv;
```
12. Appliquer un petit MERGE (environ 100 lignes touchées) sur chacune :
```sql
CREATE OR REPLACE TEMP VIEW upd AS
SELECT customer_id, amount + 1 AS amount FROM workspace.lab05.cust_dv WHERE customer_id % 2000 = 0;

MERGE INTO workspace.lab05.cust_dv t USING upd s ON t.customer_id = s.customer_id
WHEN MATCHED THEN UPDATE SET t.amount = s.amount;
MERGE INTO workspace.lab05.cust_nodv t USING upd s ON t.customer_id = s.customer_id
WHEN MATCHED THEN UPDATE SET t.amount = s.amount;
```
13. Comparer les métriques :
```sql
DESCRIBE HISTORY workspace.lab05.cust_dv LIMIT 1;     -- colonne operationMetrics
DESCRIBE HISTORY workspace.lab05.cust_nodv LIMIT 1;
```
   👉 **Attendu** : sur `cust_dv`, des deletion vectors ajoutés (`numTargetDeletionVectorsAdded` > 0) et `numTargetRowsCopied` proche de 0. Sur `cust_nodv`, `numTargetRowsCopied` élevé : les lignes non modifiées des fichiers touchés sont **recopiées**. (Les noms exacts des métriques peuvent varier selon la version.)
14. Supprimer puis purger :
```sql
DELETE FROM workspace.lab05.cust_dv WHERE customer_id = 42;
REORG TABLE workspace.lab05.cust_dv APPLY (PURGE);
DESCRIBE HISTORY workspace.lab05.cust_dv;   -- opération REORG
VACUUM workspace.lab05.cust_dv;             -- rien ne part avant 7 jours : la rétention s'applique
SELECT * FROM workspace.lab05.cust_dv VERSION AS OF 1 WHERE customer_id = 42;  -- encore visible (time travel)
```
   👉 **Attendu** : après `PURGE`, la version courante n'a plus de DV, mais les anciens fichiers restent tant que la rétention n'est pas écoulée : le time travel montre encore la ligne.

### D. Change Data Feed (15 min)
15. Activer le CDF et noter la version :
```sql
ALTER TABLE workspace.lab05.cust_dv SET TBLPROPERTIES (delta.enableChangeDataFeed = true);
DESCRIBE HISTORY workspace.lab05.cust_dv LIMIT 1;   -- noter la version v0 (SET TBLPROPERTIES)
```
16. Lancer un stream **direct** sur la table, une première fois (il lit le snapshot courant) :
```python
def plain_copy():
    (spark.readStream.table("workspace.lab05.cust_dv")
       .writeStream.option("checkpointLocation", "/Volumes/workspace/lab05/chk/plain")
       .trigger(availableNow=True).toTable("workspace.lab05.cust_copy")
       .awaitTermination())
plain_copy()   # OK : snapshot initial
```
17. Modifier la table :
```sql
INSERT INTO workspace.lab05.cust_dv VALUES (999999, 10.0);
UPDATE workspace.lab05.cust_dv SET amount = 20.0 WHERE customer_id = 999999;
DELETE FROM workspace.lab05.cust_dv WHERE customer_id = 999999;
```
18. Lire les changements (remplacer `<v0>`) :
```sql
SELECT customer_id, amount, _change_type, _commit_version, _commit_timestamp
FROM table_changes('workspace.lab05.cust_dv', <v0>) ORDER BY _commit_version;
```
   👉 **Attendu** : 4 lignes : `insert`, `update_preimage` (10.0), `update_postimage` (20.0), `delete`, chacune avec sa `_commit_version`.
19. Lire avant `<v0>` : `SELECT * FROM table_changes('workspace.lab05.cust_dv', 0)`. 👉 **Attendu** : erreur, le CDF n'était pas actif à ces versions.
20. Relancer `plain_copy()`. 👉 **Attendu** : **erreur**, car la source contient maintenant des commits `UPDATE` / `DELETE` (une source de streaming Delta n'accepte que les ajouts). Avec `.option("skipChangeCommits", "true")`, le stream repartirait, mais en **ignorant** l'update et le delete.
21. Remplacer par un stream sur le CDF :
```python
V0 = 3   # remplacer par la version notée à l'étape 15
(spark.readStream.option("readChangeFeed", "true").option("startingVersion", V0)
   .table("workspace.lab05.cust_dv")
   .filter("_change_type != 'update_preimage'")
   .writeStream.option("checkpointLocation", "/Volumes/workspace/lab05/chk/cdf")
   .trigger(availableNow=True).toTable("workspace.lab05.cust_changes")
   .awaitTermination())
display(spark.table("workspace.lab05.cust_changes"))
```
   👉 **Attendu** : `insert`, `update_postimage`, `delete`. En production, on applique ces lignes au gold avec un `MERGE` dans `foreachBatch`, ou avec AUTO CDC.

### E. Jointures et shuffle dans le query profile (10 min)
22. Petite dimension et jointure :
```sql
CREATE OR REPLACE TABLE workspace.lab05.dim_device AS
SELECT id AS device_id, concat('model_', id % 50) AS model FROM range(5000);

SELECT d.model, sum(e.amount) FROM workspace.lab05.src e
JOIN workspace.lab05.dim_device d ON e.device_id = d.device_id GROUP BY d.model;
```
   👉 **Attendu** : jointure **broadcast** (pas de shuffle du côté `src`). Shuffle seulement pour l'agrégation.
23. Forcer une jointure par shuffle et comparer :
```sql
SELECT /*+ SHUFFLE_HASH(d) */ d.model, sum(e.amount) FROM workspace.lab05.src e
JOIN workspace.lab05.dim_device d ON e.device_id = d.device_id GROUP BY d.model;
```
   👉 **Attendu** : un **Shuffle/Exchange** sur les deux côtés, plus d'octets échangés et un temps plus long (le moteur peut ignorer le hint). Sous Photon, on voit des *hash joins* plutôt que des sort-merge.

### F. Cache disque (hors Free Edition, 10 min, optionnel)
24. Sur un cluster classique avec des workers à **SSD local** (type d'instance *cache-accelerated*, par exemple les séries Azure `*ds_v5` ou AWS `i3`), vérifier : `spark.conf.get("spark.databricks.io.cache.enabled")` → `true`.
25. Lancer deux fois `SELECT sum(amount) FROM <table> WHERE customer_id = 4242` sur une table Delta de quelques Go. Spark UI → onglet **Storage** (état du cache disque par executor) et métriques du scan. 👉 **Attendu** : la 2ᵉ exécution lit depuis le cache local (presque pas de lecture distante) et va plus vite.
26. `spark.conf.set("spark.databricks.io.cache.enabled", "false")`, puis relancer. 👉 **Attendu** : retour à une lecture distante complète. Mettre à jour une ligne de la table, réactiver le cache et relancer : les fichiers modifiés sont relus (invalidation automatique).

### G. Predictive Optimization et nettoyage (5 min)
27. Vérifier PO :
```sql
DESCRIBE SCHEMA EXTENDED workspace.lab05;   -- Predictive Optimization : ENABLE (inherited from ...)
ALTER TABLE workspace.lab05.ev_lc CLUSTER BY AUTO;
SHOW TBLPROPERTIES workspace.lab05.ev_lc;   -- clusterByAuto = true
SELECT operation_type, operation_status, start_time
FROM system.storage.predictive_optimization_operations_history
WHERE schema_name = 'lab05' ORDER BY start_time DESC;
```
   👉 **Attendu** : `clusterByAuto = true`. Des lignes PO n'apparaissent qu'après plusieurs heures, et seulement si PO est disponible sur le compte.
28. Nettoyage : `DROP SCHEMA workspace.lab05 CASCADE;`

## Questions d'entraînement

**Q1.** *(Objective: UC managed tables, Predictive Optimization — maintenance overhead)* A team owns 400 external Delta tables registered in Unity Catalog. They maintain nightly jobs running `OPTIMIZE` and weekly jobs running `VACUUM` and `ANALYZE`, and tune file sizes per table. They want to remove this operational work with minimal risk. What should they do?
- A. Enable predictive optimization at the account level; it will start maintaining the external tables
- B. Replace the nightly jobs with `OPTIMIZE ... ZORDER BY` on every table, scheduled by predictive optimization
- C. Convert the tables to Unity Catalog managed tables (for example with `ALTER TABLE ... SET MANAGED`), keep predictive optimization enabled, and decommission the maintenance jobs
- D. Set `delta.autoOptimize.autoCompact = true` on every table and drop `VACUUM`, since compaction deletes old files
<details><summary>Réponse</summary>

**C.** PO ne s'applique qu'aux tables **managées** UC. Une fois converties, elles bénéficient de PO (`OPTIMIZE`, `VACUUM`, `ANALYZE`), du réglage automatique de la taille des fichiers et du metadata caching. Les jobs manuels deviennent inutiles.
- A : PO ignore les tables externes, même activée au niveau du compte.
- B : PO ne fait jamais de ZORDER, et on garderait une maintenance manuelle.
- D : l'auto compaction ne supprime pas les anciens fichiers ; seul `VACUUM` le fait. Sans lui, le stockage grossit.
</details>

**Q2.** *(Objective: Predictive Optimization — inheritance)* Predictive optimization is enabled at the account level. An admin runs `ALTER CATALOG sales DISABLE PREDICTIVE OPTIMIZATION`, then `ALTER SCHEMA sales.gold ENABLE PREDICTIVE OPTIMIZATION`. Table `sales.silver.orders` has never been altered. Table `sales.gold.kpis` was set with `ALTER TABLE ... INHERIT PREDICTIVE OPTIMIZATION`. Both are managed tables. What is the effective state?
- A. Both tables are enabled, because the account-level setting always wins
- B. `sales.silver.orders` is disabled (inherits from the catalog) and `sales.gold.kpis` is enabled (inherits from the schema)
- C. Both tables are disabled, because the catalog setting overrides lower levels
- D. `sales.silver.orders` is enabled and `sales.gold.kpis` is disabled
<details><summary>Réponse</summary>

**B.** Chaque objet hérite du parent **le plus proche** qui a une valeur explicite. `silver` n'a rien de défini, donc il prend la valeur du catalog (`DISABLE`). `gold` est en `ENABLE`, et `kpis` en `INHERIT` reprend cette valeur. Vérification : `DESCRIBE TABLE EXTENDED`.
- A : le compte n'est que la valeur par défaut ; un niveau inférieur explicite l'emporte.
- C : un schéma peut surcharger son catalog.
- D : c'est l'inverse de la règle d'héritage.
</details>

**Q3.** *(Objective: choose Delta optimization technique)* A managed Unity Catalog table receives hourly appends of web events (about 3 TB today, growing quickly). Analysts and new dashboards filter on columns that change every quarter: first `country`, now `campaign_id` and `device_type`. Predictive optimization is enabled and the team does not want to track query patterns manually. Which layout should they choose?
- A. Partition by `country` and Z-order by `campaign_id`
- B. Enable deletion vectors only; they speed up selective reads
- C. `CLUSTER BY (country, campaign_id, device_type, event_date, user_id)` to cover every possible filter
- D. `CLUSTER BY AUTO`, letting Databricks select and evolve clustering keys from the query history
<details><summary>Réponse</summary>

**D.** L'automatic liquid clustering choisit les clés à partir de l'historique des requêtes et ne les change que si le gain dépasse le coût. Les conditions sont remplies : table managée UC, PO activée.
- A : le partitionnement et le ZORDER sont figés et demandent une maintenance manuelle ; ils ne suivent pas l'évolution des filtres.
- B : les DV accélèrent les écritures (`MERGE`, `UPDATE`, `DELETE`), pas le data skipping.
- C : 5 clés dépassent le maximum de 4, et trop de clés dégrade les filtres sur une seule colonne.
</details>

**Q4.** *(Objective: choose Delta optimization technique — deletion vectors)* A table has deletion vectors enabled. To honor a GDPR erasure request, an engineer runs `DELETE FROM customers WHERE customer_id = 42`. An auditor shows the row's values are still present in the table's Parquet files in cloud storage. What sequence physically removes them while respecting table retention?
- A. Run `REORG TABLE customers APPLY (PURGE)`, then run `VACUUM` after the retention period has passed
- B. Run `VACUUM customers RETAIN 0 HOURS` immediately after the `DELETE`
- C. Disable deletion vectors; existing soft-deleted rows are then rewritten automatically
- D. Run `OPTIMIZE customers ZORDER BY (customer_id)`; Z-ordering rewrites every file
<details><summary>Réponse</summary>

**A.** Avec les DV, un `DELETE` est un *soft delete* : la ligne reste dans le fichier, marquée dans un DV. `REORG ... APPLY (PURGE)` réécrit les fichiers qui portent des DV. Les anciens fichiers restent référencés par l'historique : un `VACUUM` après la rétention les supprime.
- B : sans `PURGE`, le fichier qui contient la ligne est toujours actif, donc `VACUUM` ne le supprime pas. Et une rétention à 0 h casse le time travel et les lecteurs en cours.
- C : désactiver la fonctionnalité ne réécrit pas les fichiers existants.
- D : ZORDER n'a pas pour but de purger et ne garantit pas d'appliquer tous les DV ; c'est aussi une maintenance manuelle dépassée.
</details>

**Q5.** *(Objective: choose Delta optimization technique / Liquid vs partitioning)* A 2 TB Delta table partitioned by `region` (8 values) receives hundreds of small `MERGE` operations per hour, each touching a few rows across many files. Deletion vectors are enabled, yet `DESCRIBE HISTORY` shows many files rewritten per `MERGE`, and concurrent merges often fail with conflicts. What is the best change?
- A. Add `ZORDER BY (customer_id)` within each partition
- B. Increase `delta.deletedFileRetentionDuration` to 30 days
- C. Convert the table to liquid clustering without partitioning (for example `CLUSTER BY (region, customer_id)`), keeping deletion vectors enabled
- D. Partition by `customer_id` so each merge touches a single partition
<details><summary>Réponse</summary>

**C.** Sur une table partitionnée, `MERGE` peut réécrire les fichiers touchés au lieu d'écrire des DV, et la row-level concurrency n'existe pas. Une table liquid non partitionnée écrit des DV, et la row-level concurrency (DBR 14.3 LTS+, DV activés) limite les conflits aux mêmes lignes. Avec 2 To, la doc recommande déjà le liquid plutôt que le partitionnement.
- A : ZORDER ne change rien à la write amplification et provoque lui-même des conflits avec les écritures.
- B : la rétention concerne `VACUUM` et le time travel, pas le coût des MERGE.
- D : partitionner par une clé à forte cardinalité crée des millions de petits fichiers.
</details>

**Q6.** *(Objective: caching)* On a classic all-purpose cluster, data scientists repeatedly run different aggregations over the same three Delta tables (about 300 GB) during the day. Each query re-reads data from cloud storage. Tables are updated twice a day by a separate job. Which approach best improves repeated read performance with the least code and no stale results?
- A. Call `df.cache()` on each table at the start of every notebook
- B. Use worker instance types with local SSDs so the disk cache is enabled automatically
- C. Run `CACHE SELECT * FROM` each table every morning
- D. Copy the tables to the driver's local disk with `dbutils.fs.cp`
<details><summary>Réponse</summary>

**B.** Le cache disque (ex-« Delta cache ») copie automatiquement les fichiers Parquet/Delta lus sur les SSD locaux, et invalide les entrées quand les fichiers changent : pas de résultat obsolète après les mises à jour. Il est activé par défaut sur les instances compatibles.
- A : `.cache()` est manuel, consomme la mémoire des executors et ne voit pas les mises à jour faites par l'autre job.
- C : `CACHE SELECT` est ignoré en DBR 14.2+ et sur les SQL warehouses.
- D : le driver n'est pas distribué ; cela ne profite pas aux executors et les copies deviennent obsolètes.
</details>

**Q7.** *(Objective: Change Data Feed)* A streaming job reads `silver.customers` with `spark.readStream.table(...)` to maintain `gold.customer_summary`. Since the silver table started receiving `MERGE` upserts and GDPR deletes, the stream fails. The gold table must reflect updates and deletes incrementally. What should the engineer do?
- A. Enable Change Data Feed on `silver.customers` and read it with `readChangeFeed = true` from a starting version, handling each `_change_type` downstream
- B. Set `skipChangeCommits = true` on the stream
- C. Set `ignoreChanges = true` on the stream
- D. Replace the stream with a nightly full overwrite of the gold table
<details><summary>Réponse</summary>

**A.** Un stream direct sur une table Delta n'accepte que les ajouts. Le CDF expose chaque changement de ligne (`insert`, `update_preimage`/`update_postimage`, `delete`), avec `_commit_version`, pour un traitement incrémental en aval.
- B : `skipChangeCommits` fait repartir le stream, mais **ignore** les updates et deletes : le gold serait faux.
- C : `ignoreChanges` est déprécié, réémet des lignes inchangées (doublons) et ne propage pas les deletes.
- D : une réécriture complète fonctionne, mais elle n'est pas incrémentale et coûte cher.
</details>

**Q8.** *(Objective: Change Data Feed — semantics)* A gold job computes the total `credit_limit` change per day from `table_changes('silver.accounts', 120)`. Over a day with 1,000 updates and no inserts or deletes, the job reports roughly twice the expected number of changed rows and wrong totals. What is the most likely cause?
- A. The CDF retention expired, so the function returned duplicate files
- B. `table_changes` must be called with a timestamp, not a version
- C. Deletion vectors duplicate rows in the change feed
- D. Each update emits both an `update_preimage` and an `update_postimage` row, and the job did not filter or pair them
<details><summary>Réponse</summary>

**D.** Un `UPDATE` produit **deux** lignes dans le CDF : l'image avant et l'image après. Pour connaître le nouvel état, garder `update_postimage` ; pour un delta, faire postimage − preimage.
- A : une rétention expirée provoque une erreur, pas des doublons.
- B : `table_changes` accepte une version ou un timestamp.
- C : les DV n'ont aucun effet sur le contenu du CDF ; ils ne concernent que le stockage.
</details>

**Q9.** *(Objective: query profile — data skipping)* A table has 60 columns. Queries filter on `order_status`, the 45th column. Liquid clustering is not possible yet because the table is read by an older external client. The query profile shows the scan reading nearly all files, and a `COVERAGE_STATS_DELTA` insight reports statistics as Unavailable for the filtered column. What fixes data skipping on this column?
- A. Increase the SQL warehouse size
- B. Run `OPTIMIZE` with the default settings
- C. Set `delta.dataSkippingStatsColumns` to include `order_status`, then run `ANALYZE TABLE ... COMPUTE DELTA STATISTICS` to recompute stats for existing files
- D. Enable the disk cache on the warehouse
<details><summary>Réponse</summary>

**C.** Par défaut, les stats ne couvrent que les **32 premières colonnes** : sans min/max sur `order_status`, aucun fichier ne peut être ignoré. `dataSkippingStatsColumns` ajoute la colonne pour les écritures futures, et `ANALYZE ... COMPUTE DELTA STATISTICS` (DBR 14.3 LTS+) recalcule les stats des fichiers existants.
- A : un warehouse plus grand lit plus vite, mais lit toujours tout.
- B : `OPTIMIZE` compacte les fichiers sans ajouter de stats sur cette colonne.
- D : le cache accélère les relectures, pas l'élagage des fichiers.
</details>

**Q10.** *(Objective: query profile — join strategy)* A nightly query joins a 4 TB fact table to a 25 MB `dim_store` table. The query profile shows the join with a large Shuffle (Exchange) on both inputs, and most of the time spent in the shuffle of the fact side. Task durations are balanced. `dim_store` was recently recreated and has no table statistics. What should the engineer do first?
- A. Salt the join key on both tables
- B. Add a `BROADCAST(dim_store)` hint (or compute statistics so the optimizer can choose a broadcast join)
- C. Increase `spark.sql.shuffle.partitions` to 10,000
- D. Partition the fact table by `store_id`
<details><summary>Réponse</summary>

**B.** Une dimension de 25 Mo tient en broadcast : chaque executor la reçoit, et le shuffle de la table de faits disparaît. Sans stats, l'optimiseur ne sait pas que la table est petite ; `ANALYZE TABLE ... COMPUTE STATISTICS` ou le hint corrige le choix.
- A : le salting traite un skew ; ici les tâches sont équilibrées.
- C : plus de partitions ne supprime pas le shuffle de 4 To.
- D : partitionner par `store_id` ne change pas la stratégie de jointure et crée des petits fichiers.
</details>

**Q11.** *(Objective: query profile — shuffle and spill)* A query on a Medium serverless SQL warehouse aggregates 1.5 billion rows with `SELECT *` from a wide table before grouping. The profile shows high Memory peak on the aggregation, a `DATA_SPILL` insight, a `WIDE_PROJECTION` insight, and no queue time. Which combination is most appropriate?
- A. Select only the needed columns before aggregating, and use a larger warehouse size if spill remains
- B. Increase the warehouse maximum number of clusters
- C. Run `OPTIMIZE ... FULL` on the source table
- D. Disable Photon to reduce memory usage
<details><summary>Réponse</summary>

**A.** Le spill vient d'un manque de mémoire par requête. Lire moins de colonnes réduit le volume en mémoire et dans le shuffle ; si le spill persiste, il faut un warehouse plus **grand** (taille = ressources par requête).
- B : le max clusters gère la **concurrence** (file d'attente), absente ici.
- C : reclusteriser n'enlève pas le `SELECT *` ni le volume agrégé.
- D : Photon accélère les agrégations ; le désactiver ralentit sans régler la mémoire.
</details>

**Q12.** *(Objective: Liquid Clustering vs partitioning/ZORDER)* A 600 GB table is partitioned by `event_date` (about 1,100 partitions of roughly 550 MB) and Z-ordered by `device_id` in a nightly job. Queries filter on `event_date` ranges and on `device_id`. The team wants fewer files, less maintenance and the ability to change keys later. What should they recommend?
- A. Keep date partitioning but switch the nightly job to `OPTIMIZE` without ZORDER
- B. Partition by `device_id` and Z-order by `event_date`
- C. Add `CLUSTER BY (event_date, device_id)` on top of the existing partitioning
- D. Replace partitioning and ZORDER with liquid clustering on `(event_date, device_id)`, and let predictive optimization run incremental clustering
<details><summary>Réponse</summary>

**D.** À moins de 1 To, la doc dit de ne pas partitionner, et ces partitions sont sous le seuil de 1 Go. Le liquid couvre les deux filtres, s'entretient de façon incrémentale (par PO sur une table managée), et les clés restent modifiables. Conversion : `REPLACE PARTITIONED BY WITH CLUSTER BY` (DBR 18.1+) ou recréation de la table.
- A : garde des partitions trop petites et perd le skipping sur `device_id`.
- B : partitionner par une colonne à forte cardinalité multiplie les petits fichiers.
- C : le liquid est incompatible avec le partitionnement sur la même table.
</details>

## Auto-test
1. A large Delta table gets frequent small MERGEs touching a few rows each. What reduces write amplification, and what is the trade-off on reads?
<details><summary>Réponse</summary>Activer les <b>deletion vectors</b> : les lignes modifiées ou supprimées sont marquées sans réécrire tout le fichier (merge-on-read). Contrepartie : la lecture doit appliquer les DV, jusqu'à ce qu'un <code>OPTIMIZE</code>, une auto compaction ou un <code>REORG ... APPLY (PURGE)</code> réécrive les fichiers. Préférer une table non partitionnée (liquid) pour que <code>MERGE</code> écrive bien des DV.</details>

2. A 400 GB table is partitioned by date and Z-ordered by customer_id. Queries filter on customer_id and region. What should you recommend?
<details><summary>Réponse</summary>Passer en Liquid Clustering (ex. <code>CLUSTER BY (customer_id, region)</code>), sans partitionnement ni ZORDER : moins de 1 To ne se partitionne pas, les clés restent modifiables et PO entretient le clustering. Sur une table managée avec PO et des filtres changeants : <code>CLUSTER BY AUTO</code>.</details>

3. Downstream gold tables must process only rows updated or deleted in silver. Which feature, and which rows do you keep for an upsert?
<details><summary>Réponse</summary>Change Data Feed sur la table silver (<code>delta.enableChangeDataFeed = true</code>), lu avec <code>readChangeFeed</code> ou <code>table_changes()</code>. Pour un upsert, garder <code>insert</code>, <code>update_postimage</code> et <code>delete</code>, et ignorer <code>update_preimage</code>. Le CDF n'est lisible qu'à partir de son activation et dans la limite de la rétention.</details>

4. The query profile shows almost no files pruned on a filter by event_date. Name two possible causes and their fixes.
<details><summary>Réponse</summary>1) Les données ne sont pas organisées sur event_date : clusteriser dessus (liquid ou <code>CLUSTER BY AUTO</code>), puis <code>OPTIMIZE</code> (<code>FULL</code> si les clés viennent de changer). 2) Pas de stats sur la colonne (au-delà des 32 premières, insight <code>COVERAGE_STATS_DELTA</code>) : <code>delta.dataSkippingStatsColumns</code> puis <code>ANALYZE TABLE ... COMPUTE DELTA STATISTICS</code>. Vérifier aussi que le filtre porte sur la colonne brute.</details>

5. What does Predictive Optimization run, on which tables, and with which requirements?
<details><summary>Réponse</summary><code>OPTIMIZE</code> (clustering liquid incrémental, jamais de ZORDER), <code>VACUUM</code> (avec la rétention de la table, 7 jours par défaut), <code>ANALYZE</code> et <code>REFRESH INDEX</code>. Uniquement sur les tables <b>managées</b> Unity Catalog (Delta et Iceberg), jamais les tables externes ni celles reçues par OpenSharing. Plan Premium, région supportée, exécution sur serverless jobs. Activée par défaut, héritage compte → catalog → schema → table.</details>

## Sources
- https://docs.databricks.com/aws/en/tables/managed — avantages des tables managées UC, metadata caching, `UNDROP`
- https://docs.databricks.com/aws/en/tables/convert-external-managed — `ALTER TABLE ... SET MANAGED` (DBR 17.3 LTS+ ou serverless)
- https://docs.databricks.com/aws/en/optimizations/predictive-optimization — opérations, héritage, Premium, history table, rétention
- https://docs.databricks.com/aws/en/tables/clustering — liquid clustering : clés, `OPTIMIZE FULL`, clustering on write, `REPLACE PARTITIONED BY`
- https://docs.databricks.com/aws/en/tables/automatic-liquid-clustering — `CLUSTER BY AUTO`
- https://docs.databricks.com/aws/en/tables/partitions — seuils 1 To / 100 To / 1 Go, ingestion time clustering
- https://docs.databricks.com/aws/en/delta/deletion-vectors — DV, versions par opération, `REORG ... APPLY (PURGE)`, VACUUM
- https://docs.databricks.com/aws/en/optimizations/isolation/row-level-concurrency — conditions de la row-level concurrency
- https://docs.databricks.com/aws/en/delta/data-skipping — stats sur 32 colonnes, `dataSkippingStatsColumns`, ZORDER
- https://docs.databricks.com/aws/en/delta/tune-file-size — auto compaction, optimized writes, `targetFileSize`, autotuning
- https://docs.databricks.com/aws/en/optimizations/disk-cache — cache disque vs cache Spark, `CACHE SELECT` ignoré
- https://docs.databricks.com/aws/en/sql/user/queries/query-caching — caches des SQL warehouses
- https://docs.databricks.com/aws/en/delta/delta-change-data-feed — CDF : activation, colonnes, `table_changes`, rétention, limites
- https://docs.databricks.com/aws/en/structured-streaming/delta-lake — stream Delta, `skipChangeCommits`, `ignoreChanges` déprécié
- https://docs.databricks.com/aws/en/sql/user/queries/query-profile — accès et lecture du query profile
- https://docs.databricks.com/aws/en/sql/user/queries/performance-insights — liste des performance insights
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-hints — hints de jointure et priorité
- https://docs.databricks.com/aws/en/compute/photon — Photon : périmètre, limites
- https://docs.databricks.com/aws/en/compute/serverless/performance-modes — mode performance vs standard
- https://docs.databricks.com/aws/en/jobs/run-serverless-jobs — query profile des jobs serverless, mode par défaut
