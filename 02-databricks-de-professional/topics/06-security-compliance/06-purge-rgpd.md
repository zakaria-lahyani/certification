# Purge RGPD (droit à l'effacement) et rétention — Databricks DE Professional
> Fiche détaillée du sujet « Purge RGPD » de la mind map de [06 — Security & Compliance](../06-security-compliance.md). Section(s) du guide officiel : **Section 6 — Ensuring Data Security and Compliance**, objectif « Implement a data purging strategy that satisfies data retention and deletion policies (e.g., GDPR right-to-erasure, GDPR right-to-be-forgotten deletion) using Delta Lake and Unity Catalog features ».

## L'essentiel en 5 lignes
- Effacer est un **processus en deux temps** : `DELETE` / `MERGE ... WHEN MATCHED THEN DELETE` crée une **nouvelle version** ; la donnée reste dans les anciens fichiers (time travel), les **deletion vectors** et le **CDF** jusqu'au **`VACUUM`**.
- Tables avec deletion vectors : `REORG TABLE t APPLY (PURGE)` **puis** `VACUUM` ; `VACUUM` ne supprime que les fichiers retirés depuis plus de `delta.deletedFileRetentionDuration` (**7 jours** par défaut). Historique du log : `delta.logRetentionDuration` = **30 jours** (≥ rétention des fichiers en **DBR 18+**). `UNDROP` : **7 jours**.
- Doc : supprimer **d'abord en bronze**, via un **job planifié** qui lit une **table de demandes** ; pour beaucoup de demandes, **un seul `MERGE`**. Puis propager à silver/gold, MV, streaming tables, vault de tokens, et aux **sources hors Databricks**.
- Un `DELETE` dans une source **casse un stream append-only** → `.option("skipChangeCommits", "true")` **et** suppression explicite dans la cible ; ou lire le **CDF** et appliquer les suppressions. MV : gèrent les suppressions au **refresh** ; ST : `DELETE` dans la ST + `skipChangeCommits`.
- **Predictive Optimization** lance `VACUUM` sur les tables managées ; **Auto time-to-live** (DBR 17.3+, tables managées, PO requise) : `ALTER TABLE t DELETE ROWS 365 DAYS AFTER event_ts` (suppression physique jusqu'à **6 jours + rétention**). **Jamais** de `VACUUM` à 0 heure.

> Les mécanismes Delta (deletion vectors, compaction, VACUUM côté performance) sont aussi traités sous l'angle coût/performance dans [05 — Écritures](../05-cost-performance/03-ecritures.md) et [09 — Compaction](../09-data-modeling/03-compaction.md) ; le CDF côté ingestion dans [02 — CDC pipelines](../02-ingestion-acquisition/03-cdc-pipelines.md). Ici : **prouver l'effacement**.

## Où la donnée survit après un DELETE
| Endroit | Effacé par | Délai par défaut |
|---|---|---|
| Anciens fichiers Parquet (time travel) | `VACUUM` | `delta.deletedFileRetentionDuration` = **7 jours** |
| Lignes soft-deleted (deletion vectors) | `REORG TABLE ... APPLY (PURGE)` **puis** `VACUUM` | idem |
| Change Data Feed (fichiers de changements) | `VACUUM` (« The VACUUM command deletes change data files ») | idem |
| Historique du log (métadonnées) | Nettoyage automatique après checkpoint | `delta.logRetentionDuration` = **30 jours** |
| Table supprimée (`DROP`) | Fin de la fenêtre `UNDROP` | **7 jours** (réglable au niveau catalogue/schéma) |
| Tables aval, MV, streaming tables, clones profonds, exports, index AI Search | Purge propre à chacun | — |
| Vault de tokens, clés de chiffrement | Suppression de l'entrée / de la clé | — |
| Sources hors Delta (Kafka, fichiers bruts, bases sources) | Hors Databricks | — |

- Doc : « Deleting a record is a two-part process ». Tant que le `VACUUM` n'est pas passé, `SELECT ... VERSION AS OF` relit la ligne.
- DBR **18.0+** (et tables managées UC dès 12.2 LTS) : le time travel est **bloqué** au-delà de `deletedFileRetentionDuration`, mais les fichiers existent encore tant que `VACUUM` n'a pas tourné.
- « Don't use table history as a long-term backup solution » : la rétention est un filet, pas une archive.

## DELETE ou MERGE
### Table de contrôle et job
```sql
CREATE TABLE IF NOT EXISTS ops.gdpr.deletion_requests (
  request_id   STRING,
  subject_key  BIGINT,          -- customer_id, ou token / hash selon la couche
  requested_at TIMESTAMP,
  status       STRING,          -- PENDING, DELETED, VACUUMED, DONE
  deleted_version BIGINT,
  vacuumed_at  TIMESTAMP);
```
- Job **planifié**, run-as **service principal** avec `SELECT` + `MODIFY` sur les tables concernées ([01 — Moindre privilège UC](01-moindre-privilege-uc.md)) ; la table de contrôle elle-même contient des identifiants → schéma restreint.

### Supprimer en bronze, puis propager
```sql
-- 0. Clés dérivées à résoudre AVANT bronze (l'email n'existe plus ensuite) :
--    entrée du vault de tokens ; le token résiduel devient non rattachable
DELETE FROM prod.pii_vault.email_tokens
WHERE email IN (SELECT lower(trim(c.email))
                FROM prod.bronze_pii.customers c
                JOIN ops.gdpr.deletion_requests r ON c.customer_id = r.subject_key
                WHERE r.status = 'PENDING');

-- 1. Bronze : un seul MERGE pour toutes les demandes en attente (recommandé pour les gros volumes)
MERGE INTO prod.bronze_pii.customers t
USING (SELECT subject_key FROM ops.gdpr.deletion_requests WHERE status = 'PENDING') r
ON t.customer_id = r.subject_key
WHEN MATCHED THEN DELETE;

-- 2. Couches aval : même clé, ou clé pseudonymisée
DELETE FROM prod.silver.customers
WHERE customer_id IN (SELECT subject_key FROM ops.gdpr.deletion_requests WHERE status = 'PENDING');
```
- Doc : « Databricks recommends that you delete data in the bronze layer first, driven by a scheduled job that queries a table of deletion requests » et « When you delete a large number of records at one time, Databricks recommends using the MERGE command ».
- **N `DELETE` = N commits, N réécritures** ; un `MERGE` = un commit.
- Performance : un `DELETE`/`MERGE` sur la clé de la personne profite du **data skipping** ; une table **liquid clustered** (ou Z-orderée) sur l'identifiant réduit les fichiers réécrits ([09 — Liquid clustering](../09-data-modeling/02-liquid-clustering.md)).
- Tables pseudonymisées en silver/gold : il faut pouvoir retrouver la clé (hash recalculé avec le sel, ou token via le vault) **avant** de supprimer l'entrée du vault.
- **Exporter** si nécessaire (portabilité) **avant** de supprimer.
- Retenir aussi la donnée côté **sources** (Kafka, fichiers, bases) : Databricks ne les purge pas.

## REORG APPLY PURGE
### Pourquoi
- Avec **deletion vectors**, « a DELETE marks records as removed without immediately rewriting the underlying data files ». Les lignes restent physiquement dans les fichiers Parquet **actuels** (marquées supprimées).
- `VACUUM` seul ne suffit pas : il ne supprime que les fichiers **retirés** de l'état de la table, or ces fichiers sont toujours référencés.

```sql
REORG TABLE prod.bronze_pii.customers APPLY (PURGE);
-- Limiter la réécriture à certaines partitions (filtres sur colonnes de partition uniquement)
REORG TABLE prod.bronze_pii.events WHERE event_date >= '2026-01-01' APPLY (PURGE);
```
| Point | Règle |
|---|---|
| Effet | Réécrit les fichiers contenant des données **soft-deleted** (deletion vectors, colonnes supprimées par `DROP COLUMN`) |
| Disponibilité | DBSQL, **DBR 11.3 LTS+** ; `TABLE` optionnel en DBR 15.4+ |
| `WHERE` | Seulement pour `APPLY (PURGE)`, et seulement sur des **colonnes de partition** |
| Idempotence | Relancer sur les mêmes données est sans effet |
| Après | Les anciens fichiers existent encore → **`VACUUM`** après la rétention |
| Historique | Apparaît dans `DESCRIBE HISTORY` comme une opération de réorganisation |

- Variante : `ALTER TABLE ... DROP COLUMN` (colonne PII entière) laisse aussi la donnée dans les fichiers → `REORG ... APPLY (PURGE)` puis `VACUUM`.

## VACUUM après 7 jours
### Syntaxe actuelle
```sql
VACUUM prod.bronze_pii.customers;            -- FULL par défaut
VACUUM prod.bronze_pii.customers LITE;       -- via le log, DBR 16.1+
VACUUM prod.bronze_pii.customers DRY RUN;    -- liste (jusqu'à 1000) fichiers à supprimer

ALTER TABLE prod.bronze_pii.customers
SET TBLPROPERTIES ('delta.deletedFileRetentionDuration' = '7 days',
                   'delta.logRetentionDuration'       = '30 days');
```
| Mode | Fonctionnement |
|---|---|
| `FULL` (défaut) | Supprime les fichiers hors rétention **et** tous les fichiers non référencés du répertoire |
| `LITE` (DBR 16.1+) | Utilise le log au lieu de lister le répertoire ; `DELTA_CANNOT_VACUUM_LITE` si le log a été élagué |
| `DRY RUN` | Aperçu, ne supprime rien |

- La page de syntaxe actuelle **n'affiche plus** la clause `RETAIN n HOURS` : la durée se règle par la **propriété de table** `delta.deletedFileRetentionDuration`.
- La rétention se compte depuis le **retrait logique** du fichier dans le log, pas depuis sa date de modification.
- `VACUUM` ignore les répertoires commençant par `_` (dont `_delta_log`).
- Délai d'effacement physique ≈ **date du DELETE (+ REORG) + rétention** + prochain `VACUUM`.

### Réduire la rétention ?
- Réduire `delta.deletedFileRetentionDuration` raccourcit le délai d'effacement **et** le time travel ; Databricks recommande **≥ 7 jours** (lecteurs concurrents, jobs longs, streams).
- `spark.databricks.delta.retentionDurationCheck.enabled = false` désactive le garde-fou : **à proscrire** pour « aller plus vite » (corrompt les lecteurs et écrivains en cours).
- DBR 18+ : `logRetentionDuration` doit être **≥** `deletedFileRetentionDuration`.
- Augmenter la rétention augmente le **coût de stockage**.

### Qui lance VACUUM
| Contexte | Maintenance |
|---|---|
| Table managée UC avec **Predictive Optimization** | `VACUUM` lancé automatiquement (recommandé) ; historique dans `system.storage.predictive_optimization_operations_history` |
| Tables d'un pipeline Lakeflow sans PO | Maintenance automatique **dans les 24 h** suivant les mises à jour |
| Autres tables Delta | `VACUUM` manuel planifié (job) |

## CDF et streams aval
### Change Data Feed
- Le `DELETE` est **enregistré** dans le CDF (`_change_type = 'delete'`, avec les valeurs de la ligne) : le CDF garde une **copie** de la donnée supprimée.
- Les fichiers de changements suivent la rétention de la table et sont supprimés par `VACUUM` ; les changements dérivés du log suivent la rétention du log.
- Utiliser le CDF **pour propager** l'effacement : un stream aval lit les `delete` et les applique.
- **Automatic CDF** (DBR 19+, calculé à la lecture depuis le row tracking) : non compatible avec une table à filtres/masques, sauf principal exempté par ABAC.

```python
# Propager les suppressions vers gold à partir du CDF de silver
from delta.tables import DeltaTable

def apply_changes(batch_df, batch_id):
    deletes = batch_df.filter("_change_type = 'delete'").select("customer_id").distinct()
    (DeltaTable.forName(spark, "prod.gold.customer_360").alias("t")
       .merge(deletes.alias("d"), "t.customer_id = d.customer_id")
       .whenMatchedDelete()
       .execute())

(spark.readStream
   .option("readChangeFeed", "true")
   .table("prod.silver.customers")
   .writeStream
   .foreachBatch(apply_changes)
   .option("checkpointLocation", "/Volumes/prod/ops/chk/gold_customer_360_deletes")
   .trigger(availableNow=True)
   .start())
```
- Doc : « Databricks recommends streaming from the CDC feed of a Delta Lake table rather than directly from the table » pour gérer tous les types de changements.

### Pipelines Lakeflow
| Objet | Après un DELETE en source |
|---|---|
| **Materialized view** | « Materialized views automatically handle deletions in sources » au **refresh** ; puis maintenance (PO, ou auto ≤ 24 h) pour l'effacement physique |
| **Streaming table** | Append-only : 1) supprimer dans la source, 2) **supprimer dans la ST** (`DELETE FROM` la ST), 3) `skipChangeCommits` sur la lecture streaming |
| ST : full refresh | Vide l'état et retraite tout ; **perte** des données sorties de la rétention de la source → seulement si l'historique complet est disponible |

```sql
-- Lakeflow SQL : lecture de la source en ignorant les commits de suppression
CREATE OR REFRESH STREAMING TABLE prod.silver.events
AS SELECT * FROM STREAM prod.bronze_pii.events WITH (SKIPCHANGECOMMITS = TRUE);  -- options de lecture SQL : DBR 17.3+

DELETE FROM prod.silver.events WHERE user_id IN (SELECT subject_key FROM ops.gdpr.deletion_requests WHERE status = 'PENDING');
```

## skipChangeCommits
```python
(spark.readStream
   .option("skipChangeCommits", "true")
   .table("prod.silver.customers")
   .writeStream
   .option("checkpointLocation", "/Volumes/prod/ops/chk/gold_events")
   .toTable("prod.gold.customer_events"))
```
- Sans option : « Structured Streaming only accepts append inputs and throws an exception if any modifications occur on the source Delta Lake table ».
- Avec : « ignore transactions that delete or modify existing records, and to process only appends ». Le filtrage est **par transaction** : un commit qui modifie des lignes est ignoré **en entier**.
- « Deletes in the source table aren't propagated downstream, so delete the data from downstream tables separately. »
- `ignoreChanges` est **déprécié** (remplacé par `skipChangeCommits`) ; `ignoreDeletes` (legacy) ne gère que les suppressions de **partitions entières**.
- **Auto time-to-live** : toute lecture streaming d'une table avec Auto-TTL doit poser `skipChangeCommits = true` **avant** l'activation, sinon le stream échoue à la première suppression.

## Rétention métier : Auto time-to-live
```sql
ALTER TABLE prod.silver.web_logs DELETE ROWS 365 DAYS AFTER event_ts;   -- activer
CREATE TABLE prod.silver.sessions (id BIGINT, started_at TIMESTAMP)
  DELETE ROWS 90 DAYS AFTER started_at;                                 -- à la création
ALTER TABLE prod.silver.web_logs DROP ROW DELETION;                      -- désactiver
SHOW TBLPROPERTIES prod.silver.web_logs;   -- autottl.expireInDays, autottl.timestampColumn
```
| Point | Règle |
|---|---|
| Tables | UC **managées** Delta, Iceberg, streaming tables de pipeline (`CREATE STREAMING TABLE ... DELETE ROWS` ou `@dp.table(auto_ttl=...)`) ; **pas** les MV ni les shallow clones |
| Prérequis | **Predictive Optimization** activée, `MODIFY`, **DBR 17.3+** pour configurer |
| Colonne | `DATE`, `TIMESTAMP`, `TIMESTAMP_NTZ` (champ imbriqué possible) ; non renommable ensuite |
| Délai | Jusqu'à 3 jours pour le `DELETE` + 3 jours pour le `VACUUM`, **+ rétention** ; non garanti |
| Calcul | `expiration_days = cible - 6 - rétention` (cible 30 j, rétention 7 j → **17**) |

## Prouver l'effacement
```sql
DESCRIBE HISTORY prod.bronze_pii.customers;      -- version du MERGE/DELETE, REORG, VACUUM START/END
SELECT count(*) FROM prod.bronze_pii.customers WHERE customer_id = 42;   -- 0
UPDATE ops.gdpr.deletion_requests SET status = 'DONE', vacuumed_at = current_timestamp()
WHERE status = 'VACUUMED';
```
- Conserver : identifiant de demande, version Delta du `DELETE`, date du `VACUUM`, liste des tables traitées (lineage pour n'en oublier aucune).

## Tableaux de comparaison / de décision
| Situation | Action |
|---|---|
| Des milliers de demandes par jour | Un seul **`MERGE ... WHEN MATCHED THEN DELETE`** piloté par la table de demandes |
| Table avec deletion vectors | `REORG ... APPLY (PURGE)` puis `VACUUM` |
| Ligne encore lisible en `VERSION AS OF` | Attendre la rétention, `VACUUM` (ou PO) |
| Stream aval en échec après un DELETE | `skipChangeCommits` + suppression dans la cible, ou propagation via CDF |
| MV en aval | Refresh |
| Streaming table en aval | `DELETE` dans la ST + `skipChangeCommits` (full refresh seulement si l'historique source est complet) |
| Conserver les logs 1 an puis les effacer | **Auto-TTL** (`DELETE ROWS 365 DAYS AFTER ...`) |
| Effacer plus vite que 7 jours | Réduire `deletedFileRetentionDuration` en connaissance de cause (time travel raccourci), jamais désactiver le garde-fou |
| Donnée tokenisée | Supprimer aussi l'entrée du vault |

| Option de lecture streaming | Statut | Comportement |
|---|---|---|
| (aucune) | — | Échec sur update/delete en source |
| `skipChangeCommits` | Recommandé | Ignore les commits qui modifient/suppriment |
| `ignoreChanges` | **Déprécié** | Remplacé par `skipChangeCommits` |
| `ignoreDeletes` | Legacy | Seulement suppressions de partitions entières |
| `readChangeFeed` | — | Lit inserts, updates (pre/post image) et deletes |

## Pièges d'examen
- **Croire que `DELETE` suffit** : la donnée reste dans les anciennes versions, les deletion vectors et le CDF jusqu'au `VACUUM`.
- **Oublier `REORG ... APPLY (PURGE)`** sur une table avec deletion vectors.
- **`VACUUM` à 0 heure** en désactivant `retentionDurationCheck` : casse lecteurs et jobs longs, déconseillé.
- **Désactiver le CDF pour effacer** : n'efface ni l'historique ni les fichiers existants.
- **`RESTORE`** pour « annuler » un problème : ramène la donnée supprimée.
- **Oublier les streams aval** : échec sans `skipChangeCommits`, et la ligne reste dans la cible si on ne la supprime pas.
- **Full refresh systématique d'une streaming table** pour purger : perte des données sorties de la rétention source.
- **N `DELETE` dans une boucle** : préférer un `MERGE`.
- **Purger silver/gold mais pas bronze, le vault ou la source** (Kafka, fichiers) : effacement incomplet.
- **Auto-TTL activé sans `skipChangeCommits`** sur les lecteurs streaming : échec du stream.

## Questions flash
1. Pourquoi une ligne supprimée reste-t-elle lisible avec `VERSION AS OF` ?
<details><summary>Réponse</summary>

Le `DELETE` crée une nouvelle version ; les anciens fichiers restent jusqu'au `VACUUM` après la rétention.
</details>

2. Rétentions par défaut des fichiers supprimés et du log ?
<details><summary>Réponse</summary>

`delta.deletedFileRetentionDuration` = **7 jours** ; `delta.logRetentionDuration` = **30 jours**.
</details>

3. Que fait `REORG TABLE t APPLY (PURGE)` ?
<details><summary>Réponse</summary>

Réécrit les fichiers contenant des données soft-deleted (deletion vectors, colonnes supprimées) ; il faut ensuite `VACUUM`.
</details>

4. Quelle commande pour traiter des milliers de demandes d'effacement d'un coup ?
<details><summary>Réponse</summary>

Un **`MERGE ... WHEN MATCHED THEN DELETE`** à partir de la table de demandes.
</details>

5. Dans quelle couche supprimer en premier ?
<details><summary>Réponse</summary>

**Bronze**, puis propager vers silver et gold.
</details>

6. Que fait `skipChangeCommits` ?
<details><summary>Réponse</summary>

Ignore les transactions qui modifient ou suppriment des lignes existantes ; les suppressions ne sont pas propagées, il faut supprimer dans la cible.
</details>

7. Comment une MV traite-t-elle une suppression en source ?
<details><summary>Réponse</summary>

Automatiquement au **refresh** ; la maintenance (PO ou automatique sous 24 h) efface ensuite physiquement.
</details>

8. Le `VACUUM` supprime-t-il les fichiers du CDF ?
<details><summary>Réponse</summary>

**Oui**, selon la rétention de la table.
</details>

9. Syntaxe d'Auto-TTL et prérequis ?
<details><summary>Réponse</summary>

`ALTER TABLE t DELETE ROWS <n> DAYS AFTER <colonne>` ; table UC managée, Predictive Optimization, DBR 17.3+, `MODIFY`.
</details>

10. Combien de temps `UNDROP` peut-il récupérer une table ?
<details><summary>Réponse</summary>

**7 jours** par défaut (réglable au niveau catalogue ou schéma).
</details>

## Sources
- https://docs.databricks.com/aws/en/security/privacy/gdpr-delta — processus en deux temps, bronze d'abord, `MERGE`, `REORG ... APPLY (PURGE)` + `VACUUM`, MV/ST, full refresh, Auto-TTL, suppression complète la plus sûre
- https://docs.databricks.com/aws/en/sql/language-manual/delta-reorg-table — syntaxe, `WHERE` sur partitions, idempotence, `VACUUM` après
- https://docs.databricks.com/aws/en/sql/language-manual/delta-vacuum — `FULL`/`LITE`/`DRY RUN`, rétention 7 jours, garde-fou, PO
- https://docs.databricks.com/aws/en/delta/history — `logRetentionDuration` 30 jours, règle DBR 18+, time travel bloqué
- https://docs.databricks.com/aws/en/delta/delta-change-data-feed — `VACUUM` supprime les fichiers de changements, `table_changes`, automatic CDF
- https://docs.databricks.com/aws/en/structured-streaming/delta-lake — `skipChangeCommits`, `ignoreChanges` déprécié, `ignoreDeletes`
- https://docs.databricks.com/aws/en/tables/operations/auto-ttl — syntaxe, prérequis, délais, `skipChangeCommits`
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-undrop-table — `UNDROP`, 7 jours, `SHOW TABLES DROPPED`
