# Compaction — Databricks DE Professional
> Fiche détaillée du sujet « Compaction » de la mind map de [09 — Data Modeling](../09-data-modeling.md). Section(s) du guide officiel : **Section 9 — Data Modeling** (objectif 1 : « …maintaining balanced file sizes through compaction »).

## L'essentiel en 5 lignes
- Principe : viser des fichiers de **taille équilibrée** ; trop de petits fichiers ralentit les lectures, des fichiers inégaux créent du **skew**.
- **Auto compaction** : après chaque écriture réussie, sur le cluster qui écrit ; valeur **`auto`** recommandée, `true` fixe **128 Mo**.
- **Optimized writes** regroupe les données **avant** l'écriture ; actif par défaut en SQL warehouse et sur certains `MERGE`/`UPDATE`/`DELETE` partitionnés.
- **Predictive Optimization** lance `OPTIMIZE`, `VACUUM`, `ANALYZE` en serverless, **tables managées UC seulement** ; table externe : auto compaction + `OPTIMIZE` planifié.
- Autotuning de la cible : **256 Mo** sous 2,56 To, jusqu'à **1 Go** au-delà de 10 To ; `delta.targetFileSize` impose une cible.

## Pourquoi compacter

| Symptôme | Cause | Effet |
|---|---|---|
| Millions de fichiers de quelques Ko | Micro-batches streaming, petits `INSERT`, sur-partitionnement | Listing et ouverture de fichiers dominent le temps de lecture ; transaction log et checkpoints gonflés |
| Fichiers de 5 Mo à 3 Go dans la même table | Écritures hétérogènes | **Skew** : quelques tâches font tout le travail |
| Data skipping inefficace | Petits fichiers aux plages min/max larges | Plus de fichiers lus |
| Deletion vectors accumulés | `MERGE`/`DELETE` fréquents | Lecture alourdie tant que les fichiers ne sont pas réécrits |

- Le bon niveau : peu de fichiers, chacun proche de la **taille cible**, organisés selon les clés de clustering.
- La compaction ne fusionne **pas** des fichiers de partitions différentes : elle ne répare pas un sur-partitionnement (voir [01 — Partitionnement](01-partitionnement.md)).

## Auto compaction (mode auto)
### Fonctionnement
- Combine les **petits fichiers** à l'intérieur des partitions, **après** une écriture réussie, **de façon synchrone** sur le cluster qui a écrit (l'écriture « dure » un peu plus longtemps).
- Ne compacte que les fichiers **pas encore compactés**.
- Apparaît dans l'historique comme une opération **`OPTIMIZE`** avec `operationParameters.auto = true`.
- Certains `MERGE`, `UPDATE` et `DELETE` compactent des fichiers **quels que soient** ces réglages.

### Réglages

| Valeur de `delta.autoOptimize.autoCompact` | Effet |
|---|---|
| **`auto`** (recommandé) | Taille cible **ajustée** automatiquement |
| `true` | Cible **128 Mo**, sans dimensionnement dynamique |
| `legacy` | Alias de `true` |
| `false` | Désactivé |

| Configuration de session | Rôle |
|---|---|
| `spark.databricks.delta.autoCompact.enabled` | Active pour la session |
| `spark.databricks.delta.autoCompact.maxFileSize` | Taille des fichiers produits |
| `spark.databricks.delta.autoCompact.minNumFiles` | Nombre minimal de petits fichiers pour déclencher |

```sql
ALTER TABLE prod.bronze.events SET TBLPROPERTIES (
  'delta.autoOptimize.autoCompact'   = 'auto',
  'delta.autoOptimize.optimizeWrite' = 'true'
);
DESCRIBE HISTORY prod.bronze.events;   -- lignes OPTIMIZE avec auto = true
```
- **Tables managées UC** : une compaction automatique **en arrière-plan** se déclenche une fois les anciens réglages retirés ; sur SQL warehouse ou DBR 11.3 LTS+, Databricks règle automatiquement la plupart des configurations.

## Optimized writes : regrouper avant d'écrire
- Regroupe (shuffle adaptatif) les données **avant** l'écriture pour produire **moins de fichiers, plus gros**.
- Propriété `delta.autoOptimize.optimizeWrite` (`true` : cible 128 Mo ; `false`) ; session : `spark.databricks.delta.optimizeWrite.enabled`.

| Contexte | Optimized writes par défaut ? |
|---|---|
| Tables **partitionnées** : `MERGE`, `UPDATE` avec sous-requête, `DELETE` avec sous-requête | **Oui** (si propriété et session non définies) |
| `UPDATE` / `DELETE` sur table non partitionnée, hors SQL warehouse | Non |
| `UPDATE` / `DELETE` en SQL warehouse | Seulement si la propriété vaut `true` |
| `CTAS` et `INSERT` en **SQL warehouse** | **Oui** |
| Tables UC, DBR 13.3 LTS+ : `CTAS` et `INSERT` sur tables partitionnées | **Oui** |

- Ne **pas** faire `coalesce(n)` ou `repartition(n)` juste avant une écriture avec optimized writes : double shuffle, et le réglage manuel contredit l'adaptatif.
- Arbitrage : optimized writes ajoute un **shuffle** à l'écriture (latence) mais évite la compaction ultérieure ; idéal pour les écritures **partitionnées** et les `MERGE`.

## OPTIMIZE manuel ou planifié
```sql
OPTIMIZE prod.silver.events;                                   -- bin-packing (non clusterisée) ou clustering incrémental (liquid)
OPTIMIZE prod.silver.events WHERE event_date >= '2026-12-01';  -- prédicat sur colonnes de partition (ou clustering)
OPTIMIZE prod.silver.events FULL;                              -- DBR 16.0+, réécrit selon le layout courant
```
- Taille cible du bin-packing : `spark.databricks.delta.optimize.maxFileSize`, défaut **1 073 741 824 octets (1 Go)** côté runtime ; `delta.targetFileSize` sur la table prime pour `OPTIMIZE`.
- **Bin-packing idempotent** : relancé sur des données inchangées, il ne fait rien ; il équilibre la **taille sur disque**.
- **Z-order** : non idempotent mais incrémental ; équilibre le **nombre de lignes** ; incompatible avec Liquid Clustering et Iceberg.
- `OPTIMIZE ... WHERE` : seulement sur des attributs de **partition / clustering** ; sur une table liquid, utiliser `OPTIMIZE ... FULL WHERE` (DBR 18.1+).
- Recommandation de la doc : au-delà de **1 To**, planifier `OPTIMIZE` (quand Predictive Optimization ne s'en charge pas).
- `OPTIMIZE` laisse les anciens fichiers en place (time travel) : c'est `VACUUM` qui les supprime après la rétention.

## Predictive Optimization sur les tables managées
### Ce qu'il fait

| Opération | Rôle |
|---|---|
| `OPTIMIZE` | Compaction + **clustering incrémental** ; choisit les clés pour `CLUSTER BY AUTO` ; **pas de ZORDER** (ignore les fichiers z-ordonnés) |
| `VACUUM` | Supprime les fichiers non référencés selon `delta.deletedFileRetentionDuration` (défaut **7 jours**) |
| `ANALYZE` | Statistiques pour l'optimiseur |
| `REFRESH INDEX` | Index de search optimization et vector search |

### Périmètre
- **Tables managées UC** Delta et Iceberg (y compris Iceberg écrites par des moteurs externes via l'Iceberg REST Catalog, et Delta avec catalog commits écrites via l'Unity REST API).
- **Pas** de tables **externes**, ni de tables reçues en **OpenSharing**.
- Materialized views et streaming tables : maintenance automatique (`OPTIMIZE` / `VACUUM` manuels interdits sur une MV) ; leurs fichiers sont gardés **au moins 7 jours** même si la rétention configurée est plus basse.
- Prérequis : plan **Premium**, région supportée, SQL warehouse ou **DBR 12.2 LTS+** ; la table doit avoir reçu un commit depuis du compute Databricks.

### Activation et suivi
```sql
ALTER CATALOG prod ENABLE PREDICTIVE OPTIMIZATION;
ALTER SCHEMA prod.bronze INHERIT PREDICTIVE OPTIMIZATION;
ALTER TABLE prod.bronze.raw_events DISABLE PREDICTIVE OPTIMIZATION;
DESCRIBE TABLE EXTENDED prod.bronze.raw_events;   -- réglage effectif

SELECT operation_type, operation_status, start_time, usage_quantity
FROM system.storage.predictive_optimization_operations_history
WHERE table_name = 'raw_events'
ORDER BY start_time DESC;
```
- **Activé par défaut** ; héritage compte → catalog → schema → table ; `INHERIT` revient au parent.
- Droits : compte = account admin ; catalog/schema/table = **propriétaire** ou **`MANAGE`**.
- Compute : **serverless jobs**, facturé en SKU serverless jobs.
- Résultats dans la table système avec jusqu'à **24 h** de délai ; raisons de saut visibles via `DESCRIBE TABLE EXTENDED ... AS JSON` (DBR 18 LTS+) ou l'onglet *History*.
- Conflits (`FAILED: TRANSACTION_CONFLICT_ERROR`, relancés plus tard) : garder **deletion vectors** et **row tracking** ; Iceberg : passer en **v3**.
- Avec PO : **supprimer** les jobs `OPTIMIZE`/`VACUUM` planifiés (doublon).
- Rétention : elle se règle par la propriété de table `delta.deletedFileRetentionDuration` (défaut 7 jours), à fixer **avant** d'activer PO si on veut plus.

### L'angle « coût » (topic 05)
Coût de PO, lecture de `system.storage.predictive_optimization_operations_history`, deletion vectors et écritures : voir [05 — Layout](../05-cost-performance/02-layout.md) et [05 — Écritures](../05-cost-performance/03-ecritures.md).

## Taille cible des fichiers : de 64 Mo à 1 Go
### Tableau unique des tailles cibles
Lire de haut en bas : la première ligne qui s'applique l'emporte.

| Cas | Taille cible des fichiers |
|---|---|
| `delta.targetFileSize` défini | **La valeur fixée**, prioritaire (best effort ; sur une table managée UC, seul `OPTIMIZE` la respecte) |
| `delta.autoOptimize.autoCompact = true` ou `legacy` | **128 Mo** fixes, sans dimensionnement dynamique (pour l'auto compaction) |
| Table **managée UC** < **640 Go** | **64 Mo** (cible gérée par Databricks ; seuil du clustering à l'écriture 1 Go) |
| Autre table < **2,56 To** | **256 Mo** (autotuning) |
| 2,56 à **10 To** | Croît **linéairement** de 256 Mo à **1 Go** |
| ≥ 10 To | **1 Go** |

- Résumé : managée UC **64 Mo → 256 Mo → 1 Go** à mesure que la table grossit ; `true`/`legacy` = 128 Mo ; `delta.targetFileSize` passe avant tout. La doc ne détaille pas la cible d'une table managée entre 640 Go et 2,56 To.
- Quand la cible augmente (la table grossit), `OPTIMIZE` **ne réécrit pas** les fichiers existants en plus gros.

### `delta.targetFileSize`
```sql
ALTER TABLE prod.silver.events SET TBLPROPERTIES ('delta.targetFileSize' = '128mb');
```
- Valeur en octets ou unité (`104857600`, `100mb`), **pas de défaut** (autotuning).
- Cible **best effort** pour `OPTIMIZE`, Liquid Clustering, auto compaction et optimized writes.
- **Tables managées UC** sur SQL warehouse ou DBR 11.3 LTS+ : **seul `OPTIMIZE`** respecte `delta.targetFileSize`.
- `spark.sql.files.maxRecordsPerFile` (ou l'option `maxRecordsPerFile`) limite les lignes par fichier ; seulement pour éviter des erreurs Parquet sur des données très étroites.

### Choisir une taille

| Profil | Tendance |
|---|---|
| Grosses lectures analytiques (scans) | Fichiers plus gros (vers 1 Go) |
| Beaucoup de `MERGE` / `UPDATE` ciblés | Fichiers plus petits : moins de données réécrites par fichier touché |
| Table moyenne managée | Laisser l'autotuning |

## Tableaux de comparaison / de décision

| Mécanisme | Quand | Où ça tourne | Réglage |
|---|---|---|---|
| Optimized writes | **Avant** l'écriture | Cluster qui écrit | `delta.autoOptimize.optimizeWrite` |
| Auto compaction | **Après** l'écriture réussie, synchrone | Cluster qui écrit | `delta.autoOptimize.autoCompact = auto` |
| `OPTIMIZE` | À la demande / job planifié | Compute du job | Manuel |
| Predictive Optimization | Arrière-plan | **Serverless** | `ENABLE PREDICTIVE OPTIMIZATION` (défaut) |

| Situation | Réponse |
|---|---|
| Table **managée UC**, petits fichiers | Predictive Optimization (déjà actif par défaut) |
| Table **externe** alimentée par micro-batches | Auto compaction `auto` + optimized writes + `OPTIMIZE` planifié |
| Table externe > 1 To | `OPTIMIZE` planifié (la doc le recommande au-delà de 1 To) |
| Fichiers bien trop petits malgré tout | Vérifier un sur-partitionnement ; retirer `repartition(n)` avant écriture |
| Besoin de fichiers de 128 Mo | `delta.targetFileSize = '128mb'` |

## Pièges d'examen
- **Activer Predictive Optimization sur une table externe** : non supporté.
- **`autoCompact = true`** pour une taille adaptative : `true` = 128 Mo fixes ; c'est `auto` qui adapte.
- **Augmenter `spark.sql.shuffle.partitions`** contre les petits fichiers : produit plutôt plus de fichiers.
- **`repartition(1000)` avant une écriture avec optimized writes** : contre-productif.
- **Croire que la compaction fusionne des partitions** : elle travaille à l'intérieur de chaque partition.
- **`OPTIMIZE` / `VACUUM` manuels sur une materialized view** : non supportés, la maintenance est automatique.
- **Attendre que la cible passe à 1 Go réécrive les fichiers de 256 Mo** : `OPTIMIZE` ne regrossit pas l'existant.
- **Penser que `delta.targetFileSize` pilote tout sur une table managée** : seul `OPTIMIZE` le respecte.
- **Garder un job `OPTIMIZE` nocturne avec PO actif** : coût doublé, conflits possibles.
- **Utiliser `RETAIN 0 HOURS`** pour « nettoyer » : dangereux pour les lecteurs et le time travel ; `RETAIN` ne fait plus partie de la syntaxe documentée (`VACUUM t { {FULL | LITE} | DRY RUN }`), la rétention se règle par la propriété `delta.deletedFileRetentionDuration`.

## Questions flash
1. Valeur recommandée de `delta.autoOptimize.autoCompact` ?
<details><summary>Réponse</summary>

**`auto`** : taille cible ajustée automatiquement (`true`/`legacy` = 128 Mo fixes).
</details>

2. Quand et où tourne l'auto compaction ?
<details><summary>Réponse</summary>

**Après** une écriture réussie, **de façon synchrone**, sur le cluster qui a écrit ; elle ne compacte que les fichiers pas encore compactés.
</details>

3. Différence entre optimized writes et auto compaction ?
<details><summary>Réponse</summary>

Optimized writes regroupe **avant** d'écrire (moins de fichiers produits) ; auto compaction fusionne **après** l'écriture les petits fichiers déjà écrits.
</details>

4. Quelles opérations Predictive Optimization lance-t-il ?
<details><summary>Réponse</summary>

`OPTIMIZE` (compaction + clustering), `VACUUM`, `ANALYZE`, et `REFRESH INDEX`.
</details>

5. Sur quelles tables Predictive Optimization fonctionne-t-il ?
<details><summary>Réponse</summary>

Les **tables managées UC** (Delta et Iceberg) ; pas les tables externes ni les tables reçues en OpenSharing.
</details>

6. Taille cible autotunée pour une table de 1 To ? de 20 To ?
<details><summary>Réponse</summary>

**256 Mo** (< 2,56 To) ; **1 Go** (> 10 To).
</details>

7. Que se passe-t-il si `delta.targetFileSize` est défini ?
<details><summary>Réponse</summary>

L'autotuning est désactivé ; c'est une cible best effort, et sur une table managée UC seul `OPTIMIZE` la respecte.
</details>

8. Comment reconnaître une auto compaction dans l'historique ?
<details><summary>Réponse</summary>

Une opération `OPTIMIZE` avec `operationParameters.auto = true`.
</details>

9. Table externe alimentée par streaming, millions de petits fichiers : que faire ?
<details><summary>Réponse</summary>

Auto compaction `auto` + optimized writes, et `OPTIMIZE` planifié ; pas de Predictive Optimization (table externe).
</details>

10. Sur quel compute et quel SKU tourne Predictive Optimization ?
<details><summary>Réponse</summary>

**Serverless jobs**, facturé en SKU serverless jobs ; suivi dans `system.storage.predictive_optimization_operations_history`.
</details>

## Sources
- https://docs.databricks.com/aws/en/delta/tune-file-size — auto compaction, optimized writes, `delta.targetFileSize`, autotuning 256 Mo / 1 Go, OPTIMIZE planifié au-delà de 1 To
- https://docs.databricks.com/aws/en/optimizations/predictive-optimization — opérations, périmètre, activation, privilèges, serverless, table système, conflits
- https://docs.databricks.com/aws/en/sql/language-manual/delta-optimize — syntaxe, `maxFileSize` 1 Go, idempotence, ZORDER
- https://docs.databricks.com/aws/en/delta/clustering — cibles 64 Mo / 256 Mo / 1 Go et seuils de clustering à l'écriture
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-materialized-view — pas d'`OPTIMIZE`/`VACUUM` sur les MV
- https://docs.databricks.com/aws/en/tables/partitions — compaction et Z-order limités à la partition
