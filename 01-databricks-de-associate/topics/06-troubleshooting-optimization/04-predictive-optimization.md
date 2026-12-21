# Predictive Optimization — Databricks DE Associate
> Fiche détaillée du sujet « Predictive Optimization » de la mind map de [06 — Troubleshooting et optimisation](../06-troubleshooting-optimization.md). Section(s) du guide officiel : **6.4** *Understand the features of Liquid Clustering and predictive optimization*.

## L'essentiel en 5 lignes
- **Principe** : Databricks fait la maintenance des tables managées UC à votre place, quand le gain estimé dépasse le coût.
- Opérations : **`OPTIMIZE`** (compaction et clustering incrémental, **jamais `ZORDER`**), **`VACUUM`**, **`ANALYZE`**, **`REFRESH INDEX`**.
- **Tables managées Unity Catalog uniquement** (Delta et Iceberg). **Jamais** les tables externes ni les tables reçues par partage.
- Héritage **compte → catalog → schema → table** (`ENABLE | DISABLE | INHERIT`). **Activée par défaut** sur les comptes créés depuis novembre 2024.
- Tourne sur du **serverless jobs** (SKU serverless jobs) ; historique dans **`system.storage.predictive_optimization_operations_history`**.

## Ce que PO exécute

| Opération | Ce qu'elle fait | Nom dans la system table |
|---|---|---|
| **`OPTIMIZE`** | Compaction (taille de fichiers) et **clustering incrémental** des tables liquid | `COMPACTION`, `CLUSTERING` |
| **`VACUUM`** | Supprime les fichiers de données qui ne sont plus référencés (au-delà de la rétention). Sur une table avec lecture Iceberg activée, nettoie aussi les métadonnées Iceberg anciennes | `VACUUM` |
| **`ANALYZE`** | Scanne la table et collecte les **statistiques** (data skipping, optimiseur) | `ANALYZE` |
| **`REFRESH INDEX`** | Tient à jour les index de *search optimization* et de *vector optimization* | `REFRESH_INDEX` |
| Sélection des clés `CLUSTER BY AUTO` | Choisit ou change les clés de clustering automatique | `AUTO_CLUSTERING_COLUMN_SELECTION` |
| Sélection des colonnes de data skipping | Choisit les colonnes sur lesquelles garder des stats | `DATA_SKIPPING_COLUMN_SELECTION` |

- Quand PO est active, elle collecte aussi des statistiques **au moment de l'écriture** dans une table managée.
- `OPTIMIZE` de PO **ne lance pas `ZORDER`** et **ignore** les fichiers Z-ordonnés.
- Les statistiques collectées par `ANALYZE` peuvent être supprimées avec `ANALYZE TABLE … DROP STATISTICS`.
- Autres types visibles dans la table : `COMPATIBILITY_MODE_REFRESH`, `DELETE`, `PURGE` (liés à d'autres fonctions, par exemple l'auto time-to-live).

## Tables éligibles

| Table | PO ? |
|---|---|
| Table **managée UC** Delta | ✅ |
| Table **managée UC** Iceberg | ✅ |
| Materialized views / streaming tables (UC) | ✅ (rétention VACUUM d'au moins 7 jours) |
| Table managée écrite par un moteur externe (Iceberg REST catalog, Unity REST API) | ✅, évaluée même sans compute Databricks |
| Table **externe** | ❌ |
| Table reçue par partage (destinataire OpenSharing / Delta Sharing) | ❌ |
| Table du Hive metastore legacy | ❌ (pas UC) |
| Metastore dans une région non supportée | ❌ |

## Prérequis
- Plan **Premium** ou supérieur, dans une **région supportée**.
- SQL warehouses ou **DBR 12.2 LTS+**.
- Tables **managées UC**.
- Une table doit recevoir un **commit depuis un compute Databricks** après l'activation pour être évaluée. Pour une table sans nouveau commit, on lance une fois `VACUUM` dessus ; elle est ensuite évaluée **chaque jour**.

## Activation et héritage
**Niveaux** : compte, catalog, schema, table. Chaque objet hérite de son parent tant qu'on ne surcharge pas.

| Niveau | Qui | Comment |
|---|---|---|
| Compte | **Account admin** | Accounts console → **Settings** → **Feature enablement** |
| Catalog / schema / table | **Propriétaire** de l'objet, ou utilisateur avec **`MANAGE`** | SQL ci-dessous |

```sql
ALTER CATALOG main ENABLE PREDICTIVE OPTIMIZATION;
ALTER SCHEMA main.sandbox DISABLE PREDICTIVE OPTIMIZATION;       -- SCHEMA ou DATABASE
ALTER TABLE main.sandbox.tmp_scores INHERIT PREDICTIVE OPTIMIZATION;

-- Vérifier l'état et son origine
DESCRIBE CATALOG EXTENDED main;
DESCRIBE SCHEMA EXTENDED main.sandbox;    -- champ « Predictive Optimization » : valeur, et si elle est héritée du parent
DESCRIBE TABLE EXTENDED main.sandbox.tmp_scores;
```

**Règles d'héritage** :
- `INHERIT` = reprendre la valeur du parent (catalog → schema → table ; compte en haut).
- Désactiver au niveau **compte** n'affecte pas les objets qui ont **explicitement** activé PO.
- Un objet **explicitement désactivé** reste bloqué même si le compte active PO plus tard.

**Activation par défaut** :
- Activée par défaut pour les comptes créés **à partir du 11 novembre 2024** (release notes de novembre 2024).
- Pour les comptes plus anciens, l'activation par défaut est déployée progressivement par Databricks (voir « Points non confirmés »).

**Pourquoi l'état effectif ?** À partir du DBR 18 LTS, `DESCRIBE TABLE EXTENDED … AS JSON` renvoie un champ `predictive_optimization_evaluations` avec le dernier résultat par type d'opération : `COMPACTION`, `CLUSTERING`, `AUTO_CLUSTERING_COLUMN_SELECTION`, `VACUUM` (pas les raisons de saut d'`ANALYZE`).

## Compute et facturation
- Les opérations tournent sur du **serverless compute for jobs**, géré par Databricks : aucun cluster à configurer.
- Facturation au **SKU serverless jobs**. Dans `system.billing.usage`, on isole PO avec `billing_origin_product = 'PREDICTIVE_OPTIMIZATION'`.
- La system table de PO donne une **estimation** par opération (`usage_unit = 'ESTIMATED_DBU'`). Quand plusieurs opérations partagent un cluster, la répartition est approximative ; le total est exact.

```sql
-- Coût PO réel, par jour
SELECT usage_date, SUM(usage_quantity) AS dbus
FROM system.billing.usage
WHERE billing_origin_product = 'PREDICTIVE_OPTIMIZATION'
GROUP BY usage_date ORDER BY usage_date DESC;
```

## Observabilité : `system.storage.predictive_optimization_operations_history`
Colonnes : `account_id`, `workspace_id`, `start_time`, `end_time`, `metastore_name`, `metastore_id`, `catalog_name`, `schema_name`, `table_name`, `table_id`, `operation_type`, `operation_id`, `operation_status`, `operation_metrics` (map), `usage_unit` (`ESTIMATED_DBU`), `usage_quantity`.

| `operation_status` | Sens |
|---|---|
| `SUCCESSFUL` | OK |
| `FAILED: TRANSACTION_CONFLICT_ERROR` | Conflit avec une écriture concurrente ; PO réessaiera |
| `FAILED: PRIVATE_LINK_SETUP_ERROR` | Le stockage refuse le serverless (Private Link, pare-feu) |
| `FAILED: INTERNAL_ERROR` | Erreur interne |
| Autres (`AUTO_TTL_…`, `CANNOT_MODIFY_APPEND_ONLY_ERROR`, `DATATYPE_MISMATCH_ERROR`) | Liés à l'auto time-to-live |

`operation_metrics` par type :
- `COMPACTION` : `number_of_compacted_files`, `amount_of_data_compacted_bytes`, `number_of_output_files`, `amount_of_output_data_bytes`.
- `VACUUM` : `number_of_deleted_files`, `amount_of_data_deleted_bytes`.
- `ANALYZE` : `amount_of_scanned_bytes`, `number_of_scanned_files`, `staleness_percentage_reduced`.
- `CLUSTERING` : `number_of_removed_files`, `number_of_clustered_files`, `amount_of_data_removed_bytes`, `amount_of_clustered_data_bytes`.
- `AUTO_CLUSTERING_COLUMN_SELECTION` : `old_clustering_columns`, `new_clustering_columns`, `has_column_selection_changed`, `additional_reason`.

Accès et latence :
- Account admins : toutes les lignes. Autres utilisateurs : les lignes des tables sur lesquelles ils ont `SELECT` (+ `USE CATALOG`, `USE SCHEMA`).
- Lignes disponibles en général sous **12 heures**. Une absence de ligne juste après une opération ne veut pas dire échec.

```sql
-- DBUs estimés sur 30 jours, tables les plus coûteuses
SELECT catalog_name, schema_name, table_name, SUM(usage_quantity) AS est_dbus
FROM system.storage.predictive_optimization_operations_history
WHERE usage_unit = 'ESTIMATED_DBU' AND start_time > current_timestamp() - INTERVAL 30 DAYS
GROUP BY ALL ORDER BY est_dbus DESC LIMIT 20;

-- Taux de succès par type d'opération
SELECT operation_type,
       COUNT(DISTINCT CASE WHEN operation_status = 'SUCCESSFUL' THEN operation_id END)
         / COUNT(DISTINCT operation_id) AS success_rate
FROM system.storage.predictive_optimization_operations_history
GROUP BY operation_type;

-- Octets compactés par table
SELECT table_name,
       SUM(CAST(operation_metrics['amount_of_data_compacted_bytes'] AS BIGINT)) AS compacted_bytes
FROM system.storage.predictive_optimization_operations_history
WHERE operation_type = 'COMPACTION'
GROUP BY table_name ORDER BY compacted_bytes DESC;
```

Autres points de contrôle :
- Catalog Explorer → table → onglet **History** : opérations automatiques (filtre **Automatic runs**), avec *Not applied* pour les opérations sautées. Délai d'affichage jusqu'à **24 h**.
- `DESCRIBE HISTORY` de la table : les `OPTIMIZE` et `VACUUM` de PO y apparaissent comme des commits.

## VACUUM et rétention
- La fenêtre de rétention est `delta.deletedFileRetentionDuration`, **7 jours par défaut**.
- Pour garder plus longtemps (time travel plus long), on fixe la propriété **avant** d'activer PO :
```sql
ALTER TABLE main.silver.events SET TBLPROPERTIES ('delta.deletedFileRetentionDuration' = '30 days');
```
- Des valeurs inférieures à 7 jours sont acceptées, mais les materialized views et streaming tables gardent leurs fichiers au moins 7 jours.
- Après un `VACUUM`, on ne peut plus faire de time travel vers une version dont les fichiers ont été supprimés.

## PO et liquid clustering
- Sur une table `CLUSTER BY (clés)`, l'`OPTIMIZE` de PO fait le **clustering incrémental** : plus besoin de job `OPTIMIZE` planifié.
- `CLUSTER BY AUTO` **exige** PO : c'est PO qui choisit les clés (`AUTO_CLUSTERING_COLUMN_SELECTION`), puis clusterise. Il peut choisir de nouvelles clés **avant** de clusteriser.
- Insight `MANUAL_DATA_LAYOUT` du query profile : suggère de passer en table managée, d'activer PO et `CLUSTER BY AUTO`.
- `OPTIMIZE t EXTENDED` (**Beta**, à activer par un admin dans *Previews*) : sur une table en clustering automatique, lance sélection des clés et clustering à la demande (par défaut sur le dernier jour d'historique de requêtes) ; sur une autre table, renvoie une **recommandation** de clustering.

## Conflits de transaction (approfondissement)
- Échec `FAILED: TRANSACTION_CONFLICT_ERROR` : PO réessaie plus tard.
- Pour les réduire : **deletion vectors** activés (la row-level concurrency demande aussi une table **non partitionnée**) ; sur les tables liquid, garder deletion vectors **et** row tracking ; Iceberg managé : passer en v3.
- Les changements de métadonnées (`ALTER TABLE`) peuvent encore provoquer des conflits.

## Ce qu'on fait encore à la main

| Cas | Action manuelle |
|---|---|
| Tables **externes** | `OPTIMIZE`, `VACUUM`, `ANALYZE` planifiés (ou convertir en table managée) |
| Tables Hive metastore | Maintenance manuelle (ou migrer vers UC) |
| Changement de clés de clustering sur une grosse table | `OPTIMIZE … FULL` lancé à la main pour reclusteriser l'historique (la doc PO ne décrit que l'`OPTIMIZE` incrémental) |
| Rétention de time travel plus longue | Régler `delta.deletedFileRetentionDuration` **avant** l'activation |
| Exclure une table ou un schéma | `ALTER … DISABLE PREDICTIVE OPTIMIZATION` |
| Tables Z-ordonnées héritées | Migrer vers le liquid clustering (PO ne fait pas de ZORDER) |
| Supprimer les doublons de maintenance | Retirer les jobs `OPTIMIZE` / `VACUUM` / `ANALYZE` planifiés sur les tables couvertes |

## Tableaux de comparaison / de décision

| | Maintenance manuelle | **Predictive Optimization** |
|---|---|---|
| Déclenchement | Planning fixe (job) | Selon l'estimation gain/coût |
| Tables | Toutes (managées, externes) | **Managées UC** seulement |
| Opérations | Celles qu'on code (y compris `ZORDER`) | `OPTIMIZE`, `VACUUM`, `ANALYZE`, `REFRESH INDEX` |
| Compute | Celui du job | **Serverless jobs** |
| Risque | Oublis, `OPTIMIZE` inutiles qui coûtent | Délai (asynchrone), pas de ZORDER |
| Suivi | Historique du job | `system.storage.predictive_optimization_operations_history` |

| Question | Réponse |
|---|---|
| Une table externe reste fragmentée malgré PO activée sur le catalog | Normal : PO ignore les tables externes |
| Un schéma de bac à sable ne doit pas être optimisé | `ALTER SCHEMA … DISABLE PREDICTIVE OPTIMIZATION` |
| Une table doit revenir au réglage du schéma | `ALTER TABLE … INHERIT PREDICTIVE OPTIMIZATION` |
| Combien coûte PO ? | `system.billing.usage` (`PREDICTIVE_OPTIMIZATION`) ou `usage_quantity` de la table PO |
| PO a-t-elle compacté ma table ? | Table PO (`COMPACTION`), History de Catalog Explorer |

## Pièges d'examen
- Attendre de PO qu'elle traite une **table externe**.
- Attendre de PO un **`ZORDER`**.
- Croire qu'il faut activer PO **table par table** : l'héritage compte → catalog → schema suffit.
- Croire que PO tourne sur **votre** cluster : elle utilise du serverless jobs, facturé au SKU serverless jobs.
- Oublier que `CLUSTER BY AUTO` exige PO.
- Garder ses jobs `OPTIMIZE` / `VACUUM` planifiés sur des tables déjà couvertes par PO.
- Croire qu'un compte qui désactive PO annule un `ENABLE` explicite posé sur un catalog : non.
- Confondre la rétention `VACUUM` (7 jours par défaut) avec la rétention des system tables.
- Chercher l'historique PO dans `system.lakeflow` : c'est `system.storage.predictive_optimization_operations_history`.

## Questions flash
1. Quelles opérations PO lance-t-elle ?
<details><summary>Réponse</summary>

`OPTIMIZE` (compaction + clustering incrémental), `VACUUM`, `ANALYZE`, `REFRESH INDEX`.
</details>

2. Sur quelles tables ?
<details><summary>Réponse</summary>

Tables managées Unity Catalog (Delta et Iceberg) uniquement.
</details>

3. Syntaxe pour désactiver PO sur un schéma ?
<details><summary>Réponse</summary>

`ALTER SCHEMA nom DISABLE PREDICTIVE OPTIMIZATION;`
</details>

4. Que fait `INHERIT` ?
<details><summary>Réponse</summary>

L'objet reprend le réglage de son parent (catalog → schema → table, compte en haut).
</details>

5. Qui peut activer PO sur un catalog ?
<details><summary>Réponse</summary>

Son propriétaire ou un utilisateur avec `MANAGE` ; au niveau compte, un account admin.
</details>

6. Sur quel compute tourne PO, et comment est-elle facturée ?
<details><summary>Réponse</summary>

Serverless compute for jobs, SKU serverless jobs (`billing_origin_product = 'PREDICTIVE_OPTIMIZATION'`).
</details>

7. Nom de la system table de PO ?
<details><summary>Réponse</summary>

`system.storage.predictive_optimization_operations_history`.
</details>

8. Quelle propriété contrôle la rétention du `VACUUM` de PO, et sa valeur par défaut ?
<details><summary>Réponse</summary>

`delta.deletedFileRetentionDuration`, 7 jours.
</details>

9. Comment voir si un schéma hérite de PO ?
<details><summary>Réponse</summary>

`DESCRIBE SCHEMA EXTENDED` (champ *Predictive Optimization*, avec l'origine de l'héritage).
</details>

10. Pourquoi une table managée tout juste activée n'a-t-elle encore rien reçu ?
<details><summary>Réponse</summary>

PO est asynchrone : une table doit recevoir un commit depuis un compute Databricks pour être évaluée (sinon un `VACUUM` manuel), puis l'évaluation est quotidienne ; les lignes de la system table arrivent sous ~12 h.
</details>

## Points non confirmés
- Libellé exact du champ *Predictive Optimization* renvoyé par `DESCRIBE … EXTENDED` (la doc indique seulement qu'il montre la valeur et si elle est héritée d'un parent ; forme supposée : « ENABLE (inherited from … ) »).
- Calendrier de l'activation par défaut pour les comptes créés avant le 11 novembre 2024 : la page Predictive Optimization dit seulement « enabled by default », sans date par cloud.

## Sources
- https://docs.databricks.com/aws/en/optimizations/predictive-optimization — opérations, prérequis, activation, héritage, VACUUM, conflits, limites
- https://docs.databricks.com/aws/en/admin/system-tables/predictive-optimization — system table, colonnes, statuts, métriques
- https://docs.databricks.com/aws/en/admin/system-tables/serverless-billing — PO dans `system.billing.usage` (`PREDICTIVE_OPTIMIZATION`)
- https://docs.databricks.com/aws/en/admin/system-tables/billing — valeurs de `billing_origin_product`
- https://docs.databricks.com/aws/en/release-notes/product/2024/november — activation par défaut des nouveaux comptes (11 novembre 2024)
- https://docs.databricks.com/aws/en/tables/automatic-liquid-clustering — `CLUSTER BY AUTO` et PO
- https://docs.databricks.com/aws/en/tables/clustering — clustering incrémental, recommandation de supprimer les jobs OPTIMIZE
