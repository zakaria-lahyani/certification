# OPTIMIZE et VACUUM : performance et coût du stockage ADLS — DP-750
> Fiche détaillée du sujet « Maintenance Delta » de [06 — Supervision, dépannage et optimisation](../06-supervision-optimisation.md). Objectif(s) officiel(s) : **Optimize Delta tables for performance and cost, including OPTIMIZE and VACUUM commands**.

## L'essentiel en 5 lignes
- Principe : `OPTIMIZE` améliore la **lecture** (fichiers moins nombreux et mieux rangés) ; `VACUUM` réduit la **facture de stockage** ADLS (fichiers orphelins supprimés).
- Tables **managées UC** : Predictive Optimization lance `OPTIMIZE`, `VACUUM` et `ANALYZE` seule. Tables **externes** sur ADLS : c'est à vous de les planifier.
- `OPTIMIZE` : compaction idempotente vers ~**1 Go** par fichier, `ZORDER BY` incompatible avec le liquid clustering, `FULL` pour reclusteriser (DBR 16.0+).
- `VACUUM` : rétention `delta.deletedFileRetentionDuration` (**7 jours**), `DRY RUN` pour prévisualiser, `LITE` pour éviter de lister le dossier.
- Côté Azure : le **soft delete** du compte de stockage facture les fichiers supprimés pendant sa rétention ; une règle de **lifecycle** ne doit jamais toucher les fichiers d'une table Delta.

## Ce que chaque commande fait au coût
| Commande | Effet sur les lectures | Effet sur la facture | Coût de l'opération |
|---|---|---|---|
| `OPTIMIZE t` | Moins de fichiers à ouvrir, meilleur data skipping | Moins de transactions de lecture ADLS ; le stockage **augmente** jusqu'au `VACUUM` (anciens fichiers gardés pour le time travel) | CPU important (décodage et encodage Parquet) |
| `VACUUM t` | Aucun | Supprime les fichiers non référencés plus vieux que la rétention : capacité ADLS en baisse | Listing du dossier (workers) puis suppressions (**driver**) |
| `REORG TABLE t APPLY (PURGE)` | Supprime les marques des deletion vectors | Réécrit les fichiers ; l'ancien contenu reste jusqu'au `VACUUM` | Réécriture |
| `ANALYZE TABLE t COMPUTE STATISTICS` | Meilleurs plans (jointures) | — | Scan |

- Rythme : la doc conseille de commencer par un `OPTIMIZE` **quotidien**, puis d'ajuster (plus souvent = requêtes plus rapides mais plus de compute). `VACUUM` doit tourner **régulièrement** sur toutes les tables.
- Une table managée UC avec Predictive Optimization active n'a besoin d'aucun job de maintenance planifié.

## OPTIMIZE : syntaxe et règles
```sql
OPTIMIZE main.sales.orders;                                  -- bin-packing (ou clustering si liquid)
OPTIMIZE main.sales.orders WHERE order_date >= '2026-12-01';  -- partitions seulement (table partitionnée)
OPTIMIZE main.sales.orders ZORDER BY (customer_id);          -- table SANS liquid clustering
OPTIMIZE main.sales.events FULL;                             -- reclusterise tout (DBR 16.0+)
OPTIMIZE main.sales.events FULL WHERE event_date >= '2026-01-01'; -- liquid, sous-ensemble (DBR 18.1+)
```
```python
from delta.tables import DeltaTable
DeltaTable.forName(spark, "main.sales.orders").optimize().where("order_date >= '2026-12-01'").executeCompaction()
```
- Taille cible : `spark.databricks.delta.optimize.maxFileSize`, défaut `1073741824` (**1 Go**).
- Le **bin-packing** est **idempotent** : un second passage sur les mêmes données ne fait rien. Le **Z-ordering** ne l'est pas, mais il est incrémental.
- `WHERE` n'accepte que des colonnes de **partition** ou de **clustering**. Sur une table liquid, on écrit `FULL WHERE`.
- `ZORDER BY` est interdit sur une table **liquid clustering** (et sur Iceberg). Databricks recommande le liquid clustering pour toute nouvelle table.
- Lecteurs non bloqués : isolation par snapshot. `OPTIMIZE` ne change pas les données, et un stream qui lit la table n'est pas affecté.
- Résultat : statistiques des fichiers retirés et ajoutés (min, max, total), nombre de lots et de partitions optimisés.
- Compute conseillé : **compute optimized**, avec SSD attachés.
- `OPTIMIZE t EXTENDED` (Beta, DBR 19+) : sélection de clés et clustering à la demande, sur une table où Predictive Optimization est activée. Il utilise le compute de PO (facturé).
- Predictive Optimization ne lance **jamais** de `ZORDER` et ignore les fichiers déjà z-ordonnés.

## VACUUM : syntaxe et règles
```sql
VACUUM main.sales.orders DRY RUN;   -- liste les fichiers qui seraient supprimés
VACUUM main.sales.orders;           -- mode FULL par défaut
VACUUM main.sales.orders LITE;      -- s'appuie sur le journal, sans lister le dossier
ALTER TABLE main.sales.orders SET TBLPROPERTIES ('delta.deletedFileRetentionDuration' = '30 days');
```
- Rétention : `delta.deletedFileRetentionDuration`, **7 jours** par défaut (DBR 18.0+, et DBR 12.2 LTS+ pour les tables managées UC). La syntaxe documentée n'a plus de clause `RETAIN n HOURS`.
- Après `VACUUM`, plus de time travel vers les versions dont les fichiers ont disparu. Les fichiers du **journal** (`_delta_log`, 30 jours par défaut) ne sont pas gérés par `VACUUM` : ils sont supprimés après les checkpoints.
- `VACUUM` supprime aussi les fichiers des dossiers non gérés par Delta, sauf ceux qui commencent par `_` ou `.` : un checkpoint de stream dans le dossier d'une table doit s'appeler `_checkpoints`. Les données du Change Data Feed (`_change_data`) sont nettoyées.
- Il peut laisser des dossiers vides, supprimés au passage suivant.
- **Garde-fou** : une rétention plus courte que 7 jours exige `spark.databricks.delta.retentionDurationCheck.enabled = false`. C'est déconseillé : un job long peut avoir écrit des fichiers pas encore commités.
- **Disk cache** : un compute peut encore servir des données de fichiers supprimés par `VACUUM`. Un **restart** vide ce cache.
- Audit : `VACUUM` écrit dans le journal de la table (`DESCRIBE HISTORY`), activé par défaut pour les tables managées UC et les tables externes (`spark.databricks.delta.vacuum.logging.enabled`).

### FULL ou LITE
| Mode | Comment il trouve les fichiers | Quand | Limite |
|---|---|---|---|
| `FULL` (défaut) | Liste **tout** le dossier de la table et compare au journal | Nettoyage complet, y compris les fichiers de transactions avortées | Listing long et coûteux sur une grosse table ADLS |
| `LITE` (Public Preview, DBR 16.4 LTS+) | Lit le **journal** pour trouver les fichiers sortis de la rétention | Grosses tables nettoyées souvent | Exige un `VACUUM` réussi dans la rétention du journal (30 jours) ; ignore les fichiers absents du journal |

- Si le prérequis manque : erreur `VACUUM <tableName> LITE cannot delete all eligible files as some files are not referenced by the log. Please run VACUUM FULL.`

### Dimensionner le compute d'un VACUUM
1. Phase 1 : tous les executors listent les fichiers en parallèle (le driver attend).
2. Phase 2 : le **driver seul** envoie les suppressions (les workers attendent).
- Recommandation : autoscaling de **1 à 4 workers** de **8 cœurs**, driver de **8 à 32 cœurs** (plus gros en cas d'OOM).
- Au-delà de **10 000 fichiers** supprimés ou de **30 minutes** : lenteur au listing → plus de workers ; lenteur aux suppressions → driver plus gros.

## Tables managées ou externes : qui fait la maintenance ?
| | Table managée UC | Table externe (ADLS, external location) |
|---|---|---|
| `OPTIMIZE` / `VACUUM` / `ANALYZE` automatiques | **Oui**, Predictive Optimization (Premium, serverless jobs) | **Non** : job planifié à écrire |
| Activée par défaut | Oui pour les comptes créés depuis le 11 nov. 2024 ; héritage compte → catalog → schema → table | — |
| Où suivre | `system.storage.predictive_optimization_operations_history`, onglet **History** de Catalog Explorer (*Auto*, *Not applied*) | `DESCRIBE HISTORY` de la table, runs du job |
| Rétention `VACUUM` | `delta.deletedFileRetentionDuration`, à régler **avant** d'activer PO | Même propriété |
| Stockage derrière un pare-feu | PO tourne en serverless : il faut la **connectivité privée serverless**, sinon `FAILED: PRIVATE_LINK_SETUP_ERROR` | Le job utilise votre compute |

- Une table managée qui n'a pas reçu de commit depuis l'activation n'est pas encore suivie par PO : un `VACUUM` manuel unique la fait entrer dans le cycle.
- Les conflits `FAILED: TRANSACTION_CONFLICT_ERROR` sont réessayés plus tard. Pour les réduire : deletion vectors et row-level concurrency (table non partitionnée).
- Détail de PO : fiche DE Associate [Predictive Optimization](../../../01-databricks-de-associate/topics/06-troubleshooting-optimization/04-predictive-optimization.md).

## Éviter les petits fichiers à l'écriture
`OPTIMIZE` répare après coup. Deux réglages Delta limitent les petits fichiers dès l'écriture :

| Propriété de table | Effet | Coût |
|---|---|---|
| `delta.autoOptimize.optimizeWrite = true` (*optimized writes*) | Regroupe les données avant écriture pour produire moins de fichiers, plus gros | Un shuffle de plus à l'écriture |
| `delta.autoOptimize.autoCompact = true` (*auto compaction*) | Après une écriture réussie, compacte les petits fichiers de la table sur le même compute | Temps ajouté à la fin de l'écriture |

```sql
ALTER TABLE ext.sales.orders SET TBLPROPERTIES (
  'delta.autoOptimize.optimizeWrite' = 'true',
  'delta.autoOptimize.autoCompact'   = 'true'
);
```
- Ces réglages **ne remplacent pas** `VACUUM` : ils créent eux aussi des fichiers orphelins.
- Les valeurs par défaut selon le type de table et la version du runtime n'ont pas été revérifiées ici (à vérifier).

## Job de maintenance pour les tables externes
Sans Predictive Optimization, on écrit un job planifié (par exemple chaque nuit) sur un compute dimensionné pour `VACUUM`.
```python
tables = spark.sql("""
  SELECT table_catalog, table_schema, table_name
  FROM ext.information_schema.tables
  WHERE table_type = 'EXTERNAL' AND data_source_format = 'DELTA'
""").collect()

for t in tables:
    name = f"{t.table_catalog}.{t.table_schema}.{t.table_name}"
    spark.sql(f"OPTIMIZE {name}")
    spark.sql(f"VACUUM {name}")
```
- Un échec sur une table ne doit pas arrêter les autres : entourer chaque table d'un `try/except` et lever une erreur à la fin si une table a échoué, pour que le run soit en échec et déclenche l'alerte.
- Séparer les deux commandes en deux tâches du job permet un **Repair run** ciblé.
- Sur une grosse table **partitionnée**, limiter l'`OPTIMIZE` quotidien aux partitions récentes avec `WHERE` réduit le compute consommé.
- Lancer `VACUUM ... DRY RUN` au premier passage sur une table jamais nettoyée, pour estimer le volume à supprimer.
- Les runs du job laissent des traces dans `system.lakeflow.job_run_timeline` et `DatabricksJobs` ; le coût se lit par `job_id` dans `system.billing.usage`.

## Le compte ADLS Gen2 : ce qui peut ruiner l'effet du VACUUM

### Soft delete des blobs
- Avec le **soft delete** activé, un fichier supprimé par `VACUUM` passe en état *soft-deleted* et reste **facturé au même tarif** que les données actives pendant la rétention (1 à 365 jours ; Microsoft recommande au moins 7 jours).
- Sur un compte à **namespace hiérarchique** (ADLS Gen2), le soft delete protège contre les suppressions, pas contre les écrasements.
- Conséquence : un gain de capacité attendu après `VACUUM` n'apparaît qu'après la rétention du soft delete. Pour mesurer les données soft-deleted : un **blob inventory** avec `includeDeleted`, car la métrique *BlobCapacity* ne les distingue pas.
- Arbitrage : le soft delete protège contre une suppression accidentelle (par exemple un `DROP` de table externe suivi d'un nettoyage manuel), mais il double temporairement le coût des fichiers churnés (`OPTIMIZE`, `MERGE` fréquents).

### Lifecycle management
- Une règle de lifecycle qui **supprime** ou passe en tier **Archive** des fichiers d'un dossier de table Delta casse la table : un fichier référencé par le journal doit rester lisible (à vérifier dans la doc ; c'est la conséquence du fonctionnement du journal Delta). La rétention des fichiers d'une table se pilote avec `VACUUM` et ses propriétés, pas avec le lifecycle Azure.
- Les suppressions faites par une règle de lifecycle passent elles aussi par le soft delete.
- Le lifecycle reste utile pour les **logs exportés** dans un compte de stockage par les diagnostic settings : c'est la méthode recommandée pour leur rétention.

## Diagnostiquer avant d'optimiser
```sql
DESCRIBE DETAIL main.sales.orders;    -- numFiles, sizeInBytes, clusteringColumns, partitionColumns
DESCRIBE HISTORY main.sales.orders;   -- OPTIMIZE / VACUUM passés, opérations automatiques
SELECT operation_type, operation_status, usage_quantity, start_time
FROM system.storage.predictive_optimization_operations_history
WHERE table_name = 'orders'
ORDER BY start_time DESC;
```
- Beaucoup de petits fichiers (`numFiles` élevé pour `sizeInBytes` modeste), query profile avec beaucoup de fichiers lus et un faible pruning → `OPTIMIZE`, liquid clustering, auto compaction.
- Capacité ADLS qui grossit alors que la table ne grossit pas → `VACUUM` absent, rétention trop longue, ou soft delete.
- Les colonnes exactes de la table système PO et la requête complète sont dans la fiche DE Associate.

## Tableaux de comparaison / de décision
| L'énoncé dit… | Réponse |
|---|---|
| « Requêtes lentes, des milliers de petits fichiers » | `OPTIMIZE` (ou Predictive Optimization / auto compaction) |
| « Facture de stockage qui grossit, table stable » | `VACUUM` régulier ; vérifier le soft delete du compte |
| « Tables externes sur ADLS, aucune maintenance » | Job planifié `OPTIMIZE` + `VACUUM` (PO ne les couvre pas) |
| « Tables managées UC, retirer les jobs de maintenance » | Activer Predictive Optimization |
| « Garder 30 jours de time travel » | `delta.deletedFileRetentionDuration = '30 days'` (avant PO), au prix d'un stockage plus élevé |
| « Voir ce que `VACUUM` supprimerait » | `VACUUM t DRY RUN` |
| « `VACUUM` très long sur une table énorme nettoyée chaque jour » | `VACUUM t LITE` |
| « `VACUUM` lent pendant les suppressions » | Driver plus gros |
| « `ZORDER BY` refusé » | Table en liquid clustering : `OPTIMIZE` ou `OPTIMIZE FULL` |
| « Changement des clés de clustering, réécrire l'existant » | `OPTIMIZE t FULL` |
| « PO en échec `PRIVATE_LINK_SETUP_ERROR` » | Configurer la connectivité privée serverless vers le stockage |
| « Moins de petits fichiers dès l'écriture, sans job OPTIMIZE dédié » | Optimized writes et auto compaction (`delta.autoOptimize.*`) |
| « Suppression RGPD avec deletion vectors » | `REORG TABLE ... APPLY (PURGE)` puis `VACUUM` après la rétention |

## Pièges d'examen
- Croire que `OPTIMIZE` réduit la facture de stockage : il ajoute des fichiers ; c'est `VACUUM` qui libère la place.
- Attendre que Predictive Optimization maintienne une table **externe** : elle ne couvre que les tables managées UC.
- Utiliser `ZORDER BY` sur une table liquid clustering, ou attendre un z-order de PO.
- Utiliser `OPTIMIZE ... WHERE` sur une colonne qui n'est ni de partition ni de clustering.
- Écrire `VACUUM t RETAIN 0 HOURS` pour gagner de la place : désactiver le garde-fou casse les lecteurs longs et le time travel.
- Croire que `VACUUM` supprime le journal : le `_delta_log` est nettoyé après les checkpoints, pas par `VACUUM`.
- Ranger un checkpoint de stream dans `/table/checkpoints` : `VACUUM` le supprime ; il faut `_checkpoints`.
- Lancer `VACUUM LITE` sans `VACUUM` réussi dans les 30 derniers jours : erreur, il faut `FULL`.
- Oublier le soft delete ADLS : la capacité ne baisse qu'après sa rétention.
- Gérer la rétention d'une table Delta par une règle de lifecycle Azure.

## Questions flash
1. Quelle commande réduit la capacité utilisée sur ADLS ?
<details><summary>Réponse</summary>

`VACUUM`, qui supprime les fichiers non référencés plus vieux que la rétention (7 jours par défaut). `OPTIMIZE` ajoute des fichiers réécrits.
</details>

2. Quelle est la taille cible par défaut des fichiers produits par `OPTIMIZE` ?
<details><summary>Réponse</summary>

1 Go (`spark.databricks.delta.optimize.maxFileSize = 1073741824`).
</details>

3. Le bin-packing est-il idempotent ? Et le Z-ordering ?
<details><summary>Réponse</summary>

Le bin-packing oui. Le Z-ordering non, mais il est incrémental.
</details>

4. Que fait `VACUUM t LITE` et quel est son prérequis ?
<details><summary>Réponse</summary>

Il identifie les fichiers à supprimer via le journal, sans lister le dossier. Il exige un `VACUUM` réussi dans la rétention du journal (30 jours par défaut).
</details>

5. Pourquoi un `VACUUM` lent au moment des suppressions demande-t-il un plus gros driver ?
<details><summary>Réponse</summary>

Les suppressions sont émises par le driver seul ; le listing, lui, est parallélisé sur les workers.
</details>

6. Quelle configuration de compute la doc recommande-t-elle pour `VACUUM` ?
<details><summary>Réponse</summary>

Autoscaling de 1 à 4 workers de 8 cœurs, driver de 8 à 32 cœurs.
</details>

7. Pourquoi la capacité ADLS ne baisse-t-elle pas juste après un `VACUUM` ?
<details><summary>Réponse</summary>

Le soft delete des blobs garde les fichiers supprimés, facturés au même tarif, pendant sa rétention.
</details>

8. Quelles tables Predictive Optimization ne maintient-elle pas ?
<details><summary>Réponse</summary>

Les tables externes et les tables reçues par partage ; seulement les tables managées UC.
</details>

9. Où ranger le checkpoint d'un stream à l'intérieur du dossier d'une table ?
<details><summary>Réponse</summary>

Dans un dossier qui commence par `_` (par exemple `_checkpoints`), que `VACUUM` ignore.
</details>

10. Que signifie `FAILED: PRIVATE_LINK_SETUP_ERROR` dans l'historique de PO ?
<details><summary>Réponse</summary>

La connectivité privée serverless vers le compte de stockage n'est pas configurée : PO tourne en serverless et n'atteint pas le stockage derrière son pare-feu.
</details>

## Points non confirmés
- L'effet d'une règle de lifecycle (suppression ou tier Archive) sur les fichiers d'une table Delta n'est pas décrit sur les pages consultées : c'est une déduction du fonctionnement du journal Delta (à vérifier).
- Valeurs par défaut d'optimized writes et d'auto compaction selon le type de table et le runtime (à vérifier).

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/delta/tune-file-size — optimized writes, auto compaction, propriétés `delta.autoOptimize.*`
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/delta-optimize — syntaxe `OPTIMIZE` (`FULL`, `WHERE`, `ZORDER BY`, `EXTENDED`), idempotence, 1 Go
- https://learn.microsoft.com/en-us/azure/databricks/tables/operations/optimize — fréquence quotidienne, instances compute optimized, isolation par snapshot, statistiques renvoyées
- https://learn.microsoft.com/en-us/azure/databricks/tables/operations/vacuum — rétention, FULL / LITE, dimensionnement, garde-fou, disk cache, `_checkpoints`, audit
- https://learn.microsoft.com/en-us/azure/databricks/optimizations/predictive-optimization — opérations, tables managées seulement, pas de ZORDER, PRIVATE_LINK_SETUP_ERROR, rétention avant activation
- https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-blob-overview — rétention 1 à 365 jours, facturation des données soft-deleted, namespace hiérarchique, lifecycle et soft delete
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/audit-log-delivery — lifecycle management pour la rétention des logs archivés dans un compte de stockage
