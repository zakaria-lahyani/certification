# Query profile : lire les goulots — Databricks DE Professional
> Fiche détaillée du sujet « Query profile » de la mind map de [05 — Cost & Performance Optimization](../05-cost-performance.md). Section(s) du guide officiel : **Section 5 — Cost & Performance Optimization** (objectif 5 : utiliser le query profile pour identifier les goulots — inefficacité du data skipping, stratégies de jointure, shuffles).

Angle de cette fiche : **performance** d'une requête qui réussit. Le diagnostic d'**erreurs** (Spark UI, logs de cluster, tables système, repair run) est dans [../08-debugging-deploying/01-diagnostic.md](../08-debugging-deploying/01-diagnostic.md).

## L'essentiel en 5 lignes
- Principe : le profil montre **où part le temps** ; on corrige l'opérateur le plus coûteux (Scan, Join, Exchange), pas le compute à l'aveugle.
- Ouverture : Query History, *See performance* d'un notebook, ou **Timeline** d'un job serverless ; sur serverless, **pas de Spark UI**. Droit : **CAN MONITOR**.
- Nœud **Scan** : fichiers lus ≈ fichiers totaux, pruning proche de 0 % = **data skipping raté** → layout ou statistiques.
- Jointures : **broadcast** si un côté est petit (10 Mo statique, **30 Mo** AQE) ; sinon **sort-merge** (Exchange + Sort) ou shuffle hash.
- AQE découpe le **skew** des jointures par shuffle, jamais d'un **FULL OUTER** ; **spill** → warehouse plus grand ; **file d'attente** → plus de clusters.

## Ouvrir et lire le profil

### Où l'ouvrir

| Contexte | Chemin |
|---|---|
| SQL warehouse | **Query History** → requête → **See query profile** ; éditeur SQL : lien du temps écoulé → *See query profile* |
| Notebook sur SQL warehouse ou serverless | **See performance** sous la cellule → instruction |
| Job serverless (ou tâche SQL) | Run → **Timeline** → tâche → clic sur une instruction |
| Pipeline Lakeflow | Onglet **Query History** du pipeline |
| Automatisation | Query History API (métriques) |
| Compute classique | **Spark UI** (onglets SQL/DataFrame, Stages) : même lecture du plan |

- Droits : propriétaire de la requête, ou **CAN MONITOR** sur le warehouse. Partager l'URL du profil demande **CAN MANAGE** sur la requête ; sinon, export **JSON** puis *Import query profile*.
- Sur serverless (notebooks, jobs, pipelines), il n'y a **pas de Spark UI** : le query profile est le seul outil.
- Une requête servie par le **cache de résultats** n'a pas de profil : modifier trivialement la requête (ex. la `LIMIT`).
- Import JSON : chargé dans la session du navigateur seulement, non sauvegardé dans le workspace.
- Pour une requête Databricks SQL, le menu kebab permet aussi d'ouvrir la Spark UI.

### Panneau de résumé

| Métrique | Sens |
|---|---|
| **Wall-clock duration** | Du début de la planification à la fin ; décomposée en scheduling, optimisation et **file pruning**, exécution |
| **Aggregated task time** | Somme du temps sur tous les cœurs ; ≫ wall-clock = bon parallélisme ; proche = peu de parallélisme |
| I/O | Octets lus et écrits |
| Lignes, fichiers lus/élagués, % pruning | Efficacité du layout |
| Bytes spilled to disk | Mémoire insuffisante (voir plus bas) |
| % du temps en Photon | Part exécutée par Photon (opérateurs Photon en violet, autres en gris) |

### Graphe et opérateurs
- Métriques affichables sur le DAG : **Time spent**, **Memory peak**, **Rows** ; onglet **Top operators** (les plus coûteux) ; recherche d'opérateurs ou de colonnes ; mode **verbose** (menu kebab) pour voir les opérateurs cachés.
- Opérateurs : **Scan**, **Filter**, **Join**, **Union**, **Shuffle** (Exchange), **Hash / Sort** (agrégations).
- Certaines opérations non Photon s'exécutent en groupe et partagent les métriques de l'opérateur parent.

## Élagage des fichiers au scan (pruning)

### Lire le nœud Scan
- Fichiers lus / fichiers élagués, octets lus, lignes sorties, % élagué (icône de filtre dans les métriques).
- Fichiers lus ≈ fichiers totaux sur une requête filtrée → le filtre ne sert pas au skipping.
- Lignes lues ≫ lignes sorties du Filter → le filtrage se fait **dans** les fichiers au lieu de les éviter.
- Beaucoup de petits fichiers lus → insight `DATA_FILE_SIZE`.

### Causes et remèdes

| Cause | Signe | Remède |
|---|---|---|
| Données non organisées sur la colonne filtrée | Pruning ≈ 0 % | Liquid (`CLUSTER BY` ou `AUTO`) puis `OPTIMIZE` (`FULL` si clés changées) |
| Colonne sans stats (au-delà de la 32e) | `COVERAGE_STATS_DELTA` (Partial / Unavailable) | `dataSkippingStatsColumns` + `ANALYZE ... COMPUTE DELTA STATISTICS`, ou PO |
| Filtre qui n'utilise pas les clés | `COVERAGE_FILTER_KEYS_CLUSTERING` / `..._PARTITIONING` | Filtrer sur les clés, ou changer les clés |
| Fonction appliquée à la colonne filtrée | Pruning faible malgré un layout correct | Filtrer sur la colonne brute |
| Recherche de sous-chaîne | `LIKE '%x%'` | Search optimization |
| Layout entretenu à la main | `MANUAL_DATA_LAYOUT` | Table managée + PO + `CLUSTER BY AUTO` |
| Petits fichiers | `DATA_FILE_SIZE` | PO, `OPTIMIZE`, partitionné → liquid |
| `SELECT *` sur table large | `WIDE_PROJECTION` | Ne lire que les colonnes utiles (Parquet est colonnaire) |

- Bonne nouvelle affichée : `AUTO_LIQUID_CLUSTERING` = le clustering automatique a permis de sauter des fichiers.
- Détails du layout : [02 — Layout](02-layout.md).

## Stratégies de jointure : broadcast ou sort-merge

### Les quatre stratégies

| Stratégie | Quand | Signe dans le plan |
|---|---|---|
| **Broadcast hash join** | Un côté petit (seuil statique `spark.sql.autoBroadcastJoinThreshold` = 10 Mo, défaut Apache Spark ; à l'exécution AQE `spark.databricks.adaptive.autoBroadcastJoinThreshold` = **30 Mo**) ou hint `BROADCAST` | Petit côté diffusé (BroadcastExchange), **pas de shuffle** du gros côté |
| **Sort-merge join** | Deux gros côtés, stratégie par défaut de Spark | **Exchange + Sort** des deux côtés |
| **Shuffle hash join** | Gros côtés, table de hachage côté build ; Photon privilégie les hash joins | Exchange des deux côtés, **pas de Sort** |
| Broadcast nested loop / cartesian | Condition **non équi** (`<`, `BETWEEN`, `OR`) | Très coûteux |

### Hints de jointure
```sql
SELECT /*+ BROADCAST(d) */ f.*, d.store_name
FROM main.gold.fact_sales f JOIN main.gold.dim_store d ON f.store_id = d.store_id;

SELECT /*+ SHUFFLE_HASH(c) */ * FROM orders o JOIN customers c ON o.customer_id = c.customer_id;
SELECT /*+ MERGE(o) */ * FROM orders o JOIN shipments s ON o.order_id = s.order_id;
```
```python
from pyspark.sql.functions import broadcast
fact.join(broadcast(dim_store), "store_id")
```
- Noms et alias : `BROADCAST` (`BROADCASTJOIN`, `MAPJOIN`), `MERGE` (`SHUFFLE_MERGE`, `MERGEJOIN`), `SHUFFLE_HASH`, `SHUFFLE_REPLICATE_NL`.
- Priorité si les deux côtés ont des hints différents : `BROADCAST` > `MERGE` > `SHUFFLE_HASH` > `SHUFFLE_REPLICATE_NL`.
- Le moteur **n'est pas obligé** de suivre un hint ; vérifier avec `EXPLAIN EXTENDED` ou le profil.
- Hints de partitionnement : `COALESCE`, `REPARTITION`, `REPARTITION_BY_RANGE`, `REBALANCE` (ignoré sans AQE) ; si plusieurs, le plus à gauche gagne.

### Statistiques et AQE
- Sans stats de table (table recréée, jamais analysée), l'optimiseur ne sait pas qu'une dimension est petite → sort-merge. Remède : `ANALYZE TABLE t COMPUTE STATISTICS` (insight `COVERAGE_STATS_OPTIMIZER`) ou hint.
- **AQE** (activé par défaut) : convertit à l'exécution un sort-merge en broadcast si un côté s'avère < 30 Mo ; fusionne les petites partitions après shuffle (taille conseillée **64 Mo**) ; découpe les partitions **skewées** ; propage les relations vides.
- Un broadcast planifié dès le départ est en général plus efficace qu'un broadcast décidé par AQE à l'exécution.
- Insight `HISTORY_BASED_JOIN_STRATEGY` : broadcast choisi d'après des requêtes passées similaires (aucune action).
- Plan : nœud `AdaptiveSparkPlan` (`isFinalPlan`), `CustomShuffleReader` *Coalesced*, `SortMergeJoin` avec `isSkew = true`. `EXPLAIN` SQL montre seulement le plan initial.

### Insights de jointure

| Insight | Sens | Remède |
|---|---|---|
| `EXPLODING_JOIN` | La jointure sort bien plus de lignes qu'elle n'en lit | Condition fausse, clé non unique : corriger, dédoublonner |
| `SELECTIVE_JOIN` | La jointure élimine presque tout | Filtrer **avant** la jointure |
| `REDUNDANT_JOIN` | Outer join qui ne change rien et dont aucune colonne n'est utilisée | Supprimer, ou déclarer PK/unique |

## Shuffle, spill et skew

### Shuffle (Exchange)
- Redistribue les lignes par clé entre executors (jointure, `GROUP BY`, `DISTINCT`, fenêtre, `repartition`) : écriture locale + transfert réseau + relecture.
- Réduire le volume shufflé : **projeter et filtrer tôt**, broadcast des petites tables, pré-agréger.
- `spark.sql.shuffle.partitions` = **200** par défaut ; `auto` = auto-optimized shuffle (nombre choisi selon le plan et le volume).

### Spill
- Données qui ne tiennent pas en mémoire écrites sur disque (`DATA_SPILL`, *Bytes spilled to disk*, **Memory peak** élevé sur un Hash/Sort).
- SQL warehouse : **augmenter la taille** (plus de ressources par requête), réduire lignes et colonnes, éviter les grosses valeurs.
- Compute classique : instances avec plus de mémoire par cœur, plus de partitions de shuffle.
- `EXCESSIVE_QUEUE_TIME` (file d'attente) n'est **pas** un problème de taille : augmenter le **max clusters**.

### Skew
- Symptôme : une tâche bien plus longue que les autres sur la même étape (insight `DATA_SKEW`).
- AQE skew join (`spark.sql.adaptive.skewJoin.enabled`, `true` par défaut) : une partition est skewée si elle dépasse **5 ×** la taille médiane (`skewedPartitionFactor`) **et** **256 Mo** (`skewedPartitionThresholdInBytes`).
- AQE ne traite le skew que dans les jointures **par shuffle** (sort-merge, shuffle hash), **jamais** dans un broadcast join.
- AQE découpe la partition skewée d'un côté et **réplique** la partition correspondante de l'autre côté. Le type de jointure décide du côté découpable :

| Type de jointure | Côté que AQE peut découper |
|---|---|
| `INNER`, `CROSS` | Les deux côtés |
| `LEFT OUTER`, `LEFT SEMI`, `LEFT ANTI` | Gauche seulement |
| `RIGHT OUTER` | Droite seulement |
| **`FULL OUTER`** | **Aucun** |

- Pourquoi : découper un côté oblige à dupliquer l'autre. Si l'autre côté doit être conservé en entier (côté *outer*), ses lignes sans correspondance sortiraient en double. Dans un `FULL OUTER`, les deux côtés sont conservés : rien n'est découpable.
- Skew sur un `FULL OUTER JOIN` (souvent une clé chaude comme `'UNKNOWN'` ou `NULL`) : traiter la clé chaude **à part** (filtrer, joindre séparément, puis `UNION ALL`), ou **saler** la clé.
- Autres remèdes : pré-agrégation, broadcast du petit côté, hint `SKEW`. Databricks recommande le skew join automatique d'AQE plutôt que le hint quand il s'applique.

### Autres insights compute

| Insight | Remède |
|---|---|
| `COVERAGE_PHOTON` | Opérateur hors Photon (Python UDF, RDD) : fonction native ou SQL |
| `COMPUTE_SIZE` | Serverless job/pipeline à la limite de son compute : objet plus grand ou quota |
| `IO_THROTTLING` | Requêtes de stockage limitées par le cloud : demander des limites plus hautes |
| `CONCURRENT_WRITE` | Conflits d'écriture : DV, table non partitionnée, planning |

## Performance insights : les diagnostics automatiques

### Où et comment
- Dans **Query History** et dans le query profile ; résumé dans le panneau de détails (classés par effet estimé sur le **temps de tâche total**), détail dans l'onglet **Performance insights**.
- Bouton **Optimize** → **Genie Code** : réécrit la requête (après ton approbation) ou donne des recommandations en langage clair pour la table ou le compute.

### Les familles

| Famille | Insights |
|---|---|
| Optimisation de requête | `COVERAGE_FILTER_KEYS_CLUSTERING`, `COVERAGE_FILTER_KEYS_PARTITIONING`, `COVERAGE_PHOTON`, `EXPLODING_JOIN`, `FLOW_FULL_RECOMPUTE`, `REDUNDANT_AGGREGATION`, `REDUNDANT_JOIN`, `SELECTIVE_JOIN`, `WIDE_PROJECTION` |
| Layout des données | `CONCURRENT_WRITE`, `COVERAGE_STATS_DELTA`, `COVERAGE_STATS_OPTIMIZER`, `DATA_FILE_SIZE`, `DATA_SKEW`, `MANUAL_DATA_LAYOUT` |
| Compute et ressources | `COMPUTE_SIZE`, `DATA_SPILL`, `EXCESSIVE_QUEUE_TIME`, `IO_THROTTLING` |
| Accélérations déjà appliquées | `AUTO_LIQUID_CLUSTERING`, `HISTORY_BASED_JOIN_STRATEGY`, `METRIC_VIEW_MATERIALIZATION_MATCH`, `SHORT_QUERY_PRIORITIZATION` |

- `FLOW_FULL_RECOMPUTE` : un flow de pipeline recalculé en entier → réécrire pour permettre l'incrémental.

### Méthode de lecture en 6 étapes
1. **Statut et résumé** : wall-clock vs aggregated task time ; temps de file d'attente et de planification (dont file pruning) avant même l'exécution.
2. **Insights** en tête du panneau : traiter d'abord le plus impactant.
3. **Top operators** : l'opérateur le plus long dit où chercher (Scan, Join, Exchange, Hash/Sort).
4. **Scan** : fichiers lus/élagués, octets, lignes → layout et stats.
5. **Join / Exchange** : stratégie choisie, volume shufflé, lignes en entrée vs sortie.
6. **Mémoire et tâches** : Memory peak, spill, skew ; puis décider requête, table ou compute.

## Tableaux de comparaison / de décision

| Symptôme dans le profil | Diagnostic | Remède |
|---|---|---|
| Scan : fichiers lus ≈ fichiers totaux | Skipping inefficace | Liquid / `AUTO` + `OPTIMIZE` ; filtre sur la colonne brute |
| `COVERAGE_STATS_DELTA` | Pas de stats sur la colonne filtrée | `dataSkippingStatsColumns` + `ANALYZE ... COMPUTE DELTA STATISTICS` |
| Sort-merge avec une dimension de 25 Mo, gros Exchange côté faits | Mauvaise stratégie | `BROADCAST` ou `ANALYZE ... COMPUTE STATISTICS` |
| Une tâche 20 × plus longue | Skew | AQE skew join, salting, pré-agrégation |
| Skew sur un `FULL OUTER JOIN` malgré AQE | AQE ne découpe aucun côté d'un `FULL OUTER` | Traiter la clé chaude à part puis `UNION ALL`, ou saler |
| `DATA_SPILL`, Memory peak élevé | Mémoire par requête insuffisante | Moins de colonnes/lignes, warehouse plus **grand** |
| `EXCESSIVE_QUEUE_TIME` | Concurrence | Plus de **max clusters** |
| `EXPLODING_JOIN` | Clé non unique | Corriger la condition, dédoublonner |
| `COVERAGE_PHOTON` | Python UDF / RDD | Fonctions natives |
| Aggregated task time ≈ wall-clock | Peu de parallélisme | Moins de petits fichiers, plus de partitions, compute plus large |

## Pièges d'examen
- Chercher la Spark UI sur serverless : il faut le query profile.
- Augmenter le max clusters d'un warehouse pour une requête lente qui spille : c'est la **taille** qui compte.
- Augmenter `spark.sql.shuffle.partitions` pour supprimer un shuffle de 4 To : le broadcast de la petite table le supprime, pas plus de partitions.
- Saler les clés alors que les tâches sont équilibrées : le salting ne traite que le skew.
- Compter sur AQE pour le skew d'un `FULL OUTER JOIN` ou d'un broadcast join : il ne fait rien dans ces deux cas.
- Partitionner la table de faits pour changer la stratégie de jointure : sans effet, et petits fichiers.
- Croire qu'un hint est toujours appliqué.
- Désactiver Photon pour « réduire la mémoire » : on ralentit sans régler le spill.
- Chercher le profil d'une requête servie par le cache de résultats.
- Confondre stats Delta (skipping) et stats de l'optimiseur (choix de jointure).

## Questions flash
1. Où trouver le query profile d'une requête lancée par un job serverless ?
<details><summary>Réponse</summary>

Run du job → **Timeline** → tâche → clic sur l'instruction.
</details>

2. Quel droit permet de voir le profil d'une requête d'un autre utilisateur ?
<details><summary>Réponse</summary>

**CAN MONITOR** sur le SQL warehouse (ou être propriétaire de la requête).
</details>

3. Quel signe du nœud Scan indique un data skipping inefficace ?
<details><summary>Réponse</summary>

Fichiers lus ≈ fichiers totaux (pruning proche de 0 %) malgré un filtre sélectif.
</details>

4. Seuil de conversion en broadcast par AQE ?
<details><summary>Réponse</summary>

**30 Mo** (`spark.databricks.adaptive.autoBroadcastJoinThreshold`).
</details>

5. Comment reconnaître un sort-merge join dans le plan ?
<details><summary>Réponse</summary>

Un **Exchange** (shuffle) **et** un **Sort** de chaque côté avant la jointure.
</details>

6. Ordre de priorité des hints de jointure ?
<details><summary>Réponse</summary>

`BROADCAST` > `MERGE` > `SHUFFLE_HASH` > `SHUFFLE_REPLICATE_NL`.
</details>

7. `DATA_SPILL` sans file d'attente : taille ou nombre de clusters ?
<details><summary>Réponse</summary>

**Taille** du warehouse (et réduire colonnes/lignes) ; le max clusters gère la concurrence.
</details>

8. Quand AQE considère-t-il une partition comme skewée ?
<details><summary>Réponse</summary>

Si elle dépasse **5 ×** la taille médiane **et** **256 Mo**.
</details>

9. AQE peut-il découper une partition skewée dans un `FULL OUTER JOIN` ?
<details><summary>Réponse</summary>

Non, d'aucun côté (`INNER` : les deux ; `LEFT` : gauche ; `RIGHT` : droite). Traiter la clé chaude à part, ou saler.
</details>

10. Que signale `EXPLODING_JOIN` ?
<details><summary>Réponse</summary>

Une jointure qui produit bien plus de lignes qu'elle n'en lit (condition trop large, clé non unique).
</details>

11. Que fait le bouton *Optimize* du profil ?
<details><summary>Réponse</summary>

Il ouvre **Genie Code**, qui propose une réécriture de la requête (à approuver) ou des recommandations sur la table ou le compute.
</details>

## Sources
- https://docs.databricks.com/aws/en/sql/user/queries/query-profile — accès, droits, résumé, métriques du DAG, opérateurs, verbose, partage, import JSON, cache de résultats sans profil
- https://docs.databricks.com/aws/en/sql/user/queries/performance-insights — liste et familles des insights, classement, Optimize
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-hints — hints, alias, priorité, hints non garantis
- https://docs.databricks.com/aws/en/optimizations/aqe — AQE : 30 Mo, 200 partitions / `auto`, 64 Mo, skew 5 × / 256 Mo, côtés découpables par type de jointure (aucun en `FULL OUTER`), jamais de skew en broadcast, nœuds du plan
- https://spark.apache.org/docs/latest/sql-performance-tuning.html — `spark.sql.autoBroadcastJoinThreshold` 10 Mo (défaut Apache Spark)
- https://docs.databricks.com/aws/en/compute/photon — couleurs des opérateurs Photon, % du temps en Photon, limites
- https://docs.databricks.com/aws/en/compute/serverless/limitations — pas de Spark UI sur serverless
- https://docs.databricks.com/aws/en/jobs/run-serverless-jobs — Timeline → query profile
- https://docs.databricks.com/aws/en/sql/admin/warehouse-behavior — spill → taille, file d'attente → clusters
