# Traitement incrémental : Change Data Feed et skipChangeCommits — Databricks DE Professional
> Fiche détaillée du sujet « Incremental » de la mind map de [05 — Cost & Performance Optimization](../05-cost-performance.md). Section(s) du guide officiel : **Section 5 — Cost & Performance Optimization** (objectif 4 : appliquer le Change Data Feed pour exposer les changements de lignes — updates/deletes — à un traitement aval incrémental et efficace).

## L'essentiel en 5 lignes
- **Change Data Feed (CDF)** = journal des changements **ligne par ligne** d'une table Delta, activé par `delta.enableChangeDataFeed = true`, lisible **seulement à partir de l'activation** et dans la limite de la **rétention**.
- Lecture batch : `table_changes('t', start [, end])` (versions ou timestamps, **bornes incluses**) ou `.option("readChangeFeed", "true")` ; en batch la **version de départ est obligatoire**.
- Colonnes ajoutées : `_change_type` (`insert`, `update_preimage`, `update_postimage`, `delete`), `_commit_version`, `_commit_timestamp` ; un `UPDATE` produit **2 lignes**.
- Un stream direct sur une table Delta n'accepte que les **ajouts** : à la première `UPDATE`/`DELETE`/`MERGE` amont il échoue ; `skipChangeCommits = true` le fait repartir en **ignorant** ces commits (`ignoreChanges` est déprécié).
- Pour **propager** updates et deletes : streamer le CDF (`readChangeFeed`) et appliquer avec `MERGE` dans `foreachBatch` ou **AUTO CDC** ; le CDF **automatique** (DBR 19+, row tracking) existe mais l'examen attend `delta.enableChangeDataFeed`.

## Change Data Feed

### Activer
```sql
CREATE TABLE main.silver.customers (customer_id BIGINT, email STRING, credit_limit DOUBLE)
TBLPROPERTIES (delta.enableChangeDataFeed = true);

ALTER TABLE main.silver.customers SET TBLPROPERTIES (delta.enableChangeDataFeed = true);
DESCRIBE HISTORY main.silver.customers LIMIT 1;   -- noter la version de l'activation (SET TBLPROPERTIES)
```
- Les changements ne sont enregistrés **qu'après** l'activation ; demander une version antérieure lève une erreur.
- Stockage : les opérations `UPDATE`/`DELETE`/`MERGE` écrivent des **fichiers de changements** à côté des données (léger surcoût) ; les opérations **insert-only** et les **suppressions de partitions entières** n'en écrivent pas : le CDF est recalculé depuis le log.
- Les fichiers de changements suivent la **rétention de la table** : `VACUUM` les supprime ; les entrées du log suivent la rétention des checkpoints. Le CDF **n'est pas** un historique permanent : pour archiver, écrire le flux dans une table.
- Ne pas lire les fichiers de changements directement : passer par les API Delta.

### Cas d'usage
| Cas | Pourquoi le CDF |
|---|---|
| Silver → gold incrémental avec updates/deletes | Ne traiter que les lignes changées depuis le dernier run |
| Synchroniser un système externe (cache, index, base opérationnelle) | Rejouer inserts, updates **et** deletes |
| Piste d'audit | Version et timestamp de chaque changement |
| Alimenter un pipeline AUTO CDC (SCD 1/2) | Le CDF fournit la séquence (`_commit_version`) |

## table_changes

### Syntaxe SQL
```sql
SELECT * FROM table_changes('main.silver.customers', 12);                    -- version 12 → dernière
SELECT * FROM table_changes('main.silver.customers', 12, 15);                -- 12 à 15 incluses
SELECT * FROM table_changes('main.silver.customers', '2027-03-01 00:00:00'); -- depuis un timestamp
SELECT * FROM table_changes('main.silver.customers', '2027-03-01', '2027-03-02')
ORDER BY _commit_version;
```
- Signature : `table_changes(table_str, start [, end])` ; `start`/`end` = `BIGINT` (version) ou `TIMESTAMP` ; sans `end`, jusqu'à la version courante.
- Droits : `SELECT` sur la table (ou propriétaire / admin).
- Erreur si `start` est antérieur à la plus ancienne version disponible ou postérieur à la dernière ; DBR 11.3 LTS+ : `spark.databricks.delta.changeDataFeed.timestampOutOfRange.enabled = true` renvoie un résultat vide (départ trop tard) ou s'arrête à la dernière version (fin trop tard).

### API DataFrame (batch et streaming)
```python
# Batch : version de départ obligatoire
changes = (spark.read
  .option("readChangeFeed", "true")
  .option("startingVersion", 12)            # ou startingTimestamp
  .option("endingVersion", 15)              # optionnel (ou endingTimestamp)
  .table("main.silver.customers"))

# Streaming
stream = (spark.readStream
  .option("readChangeFeed", "true")
  .option("startingVersion", 12)            # sans point de départ : snapshot courant en insert, puis changements
  .option("maxFilesPerTrigger", 500)        # défaut 1 000 fichiers par micro-batch si rien n'est fixé
  .table("main.silver.customers"))
```
- Timestamps au format `yyyy-MM-dd[ HH:mm:ss[.SSS]]`.
- En streaming, les limites de débit s'appliquent par **commit entier** (un `INSERT OVERWRITE` peut être découpé).
- Schéma : une plage qui contient un changement **non additif** (rename, drop, changement de type ou de nullabilité) n'est pas lisible → découper la plage. En batch, le schéma utilisé est celui de la **version de fin**.

## preimage / postimage

### Sémantique de `_change_type`
| Opération source | Lignes émises dans le CDF |
|---|---|
| `INSERT` | 1 ligne `insert` |
| `UPDATE` d'une ligne | **2** lignes : `update_preimage` (avant) + `update_postimage` (après) |
| `DELETE` d'une ligne | 1 ligne `delete` (valeurs de la ligne supprimée) |
| `MERGE` | Combinaison des trois selon les clauses |

| Colonne | Type | Contenu |
|---|---|---|
| `_change_type` | STRING | `insert`, `update_preimage`, `update_postimage`, `delete` |
| `_commit_version` | BIGINT | Version Delta du commit |
| `_commit_timestamp` | TIMESTAMP | Heure du commit |

- Une table qui a déjà des colonnes portant ces noms ne peut pas utiliser le CDF avant de les renommer.

### Consommer correctement
```python
from pyspark.sql import functions as F, Window

def upsert_gold(batch_df, batch_id):
    # Ne garder que l'état le plus récent par clé dans le micro-batch
    w = Window.partitionBy("customer_id").orderBy(F.col("_commit_version").desc())
    latest = (batch_df.filter("_change_type != 'update_preimage'")
              .withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn"))
    latest.createOrReplaceTempView("latest")
    batch_df.sparkSession.sql("""
      MERGE INTO main.gold.customers t USING latest s ON t.customer_id = s.customer_id
      WHEN MATCHED AND s._change_type = 'delete' THEN DELETE
      WHEN MATCHED THEN UPDATE SET t.email = s.email, t.credit_limit = s.credit_limit
      WHEN NOT MATCHED AND s._change_type != 'delete' THEN
        INSERT (customer_id, email, credit_limit) VALUES (s.customer_id, s.email, s.credit_limit)
    """)

(spark.readStream.option("readChangeFeed", "true").option("startingVersion", 12)
   .table("main.silver.customers")
   .writeStream.foreachBatch(upsert_gold)
   .option("checkpointLocation", "/Volumes/main/gold/chk/customers")
   .trigger(availableNow=True).start())
```
- **Agréger** pre et post ensemble = double comptage. Pour l'état courant : garder `update_postimage` ; pour un **delta** : postimage − preimage.
- Plusieurs changements d'une même clé dans un micro-batch : dédoublonner par `_commit_version` avant le `MERGE`, sinon erreur de `MERGE` (plusieurs lignes source pour une cible).
- `trigger(availableNow=True)` = incrémental **planifié** sans compute permanent (voir [07 — Coûts](07-couts.md)).
### Patterns de production
| Pattern | Mise en œuvre | Point d'attention |
|---|---|---|
| Gold incrémental planifié | Stream CDF + `foreachBatch` + `availableNow`, job quotidien ou horaire | Le job doit tourner **dans la rétention** (sinon fichiers de changements purgés) |
| Batch « depuis la dernière version traitée » | Stocker la dernière `_commit_version` traitée dans une table de contrôle, puis `table_changes(t, last + 1)` | Gérer soi-même l'idempotence (le checkpoint le fait en streaming) |
| Delta d'un agrégat | Joindre `update_preimage` et `update_postimage` par clé et `_commit_version`, calculer post − pre | Ne jamais sommer les deux |
| Suppressions RGPD propagées | Les `delete` du CDF déclenchent un `DELETE` aval | Le CDF lui-même garde la donnée jusqu'au `VACUUM` : voir [../06-security-compliance/06-purge-rgpd.md](../06-security-compliance/06-purge-rgpd.md) |
| Source partagée en OpenSharing | Le destinataire peut lire le CDF partagé (DBR 14.2+ si la table a des DV) | Le fournisseur doit partager l'historique |

- Le checkpoint du stream CDF mémorise la dernière version lue : relancer le job reprend là où il s'était arrêté, sans retraitement.
- Ne jamais partager un checkpoint entre deux streams (`ConcurrentTransactionException`).

- En pipeline Lakeflow, la même logique s'écrit avec **AUTO CDC** (`stored_as_scd_type` 1 ou 2) : [../01-code-python-sql/04-pipelines.md](../01-code-python-sql/04-pipelines.md) et [../02-ingestion-acquisition/03-cdc-pipelines.md](../02-ingestion-acquisition/03-cdc-pipelines.md).

## skipChangeCommits

### Stream direct sur une table Delta
- Structured Streaming n'accepte que des **ajouts** : un `UPDATE`, `DELETE`, `MERGE INTO` ou `OVERWRITE` sur la source fait **échouer** le stream.
- Le stream doit tourner au moins une fois dans la rétention de la source (fichiers : 7 jours via `VACUUM` ; log : 30 jours), sinon `DELTA_FILE_NOT_FOUND_DETAILED`. Ne pas contourner avec `spark.sql.files.ignoreMissingFiles` (résultats faux en silence).
- Point de départ : dernière version par défaut ; `startingVersion` ou `startingTimestamp` (pas les deux), ignorés une fois le checkpoint écrit.

### Les options
| Option | Effet | Statut |
|---|---|---|
| `skipChangeCommits = true` | Ignore **entièrement** les commits qui modifient/suppriment des lignes ; ne traite que les ajouts | **Recommandée** si l'aval n'a pas besoin des changements |
| `ignoreChanges` | Réémet les fichiers réécrits → **doublons**, deletes non propagés | **Dépréciée** |
| `ignoreDeletes` | Ne tolère que les suppressions de **partitions entières** | Legacy |
| `readChangeFeed = true` | Lit les changements (CDF requis) | Pour **propager** updates/deletes |

```python
(spark.readStream
   .option("skipChangeCommits", "true")          # la source reçoit des MERGE de correction
   .table("main.silver.events")
   .writeStream.option("checkpointLocation", "/Volumes/main/gold/chk/events_append")
   .trigger(availableNow=True).toTable("main.gold.events_append"))
```
- Avec `skipChangeCommits`, les modifications doivent être propagées **par une autre logique** si elles comptent.
- La doc recommande de streamer depuis le CDF « plutôt que directement depuis la table » dès que la source reçoit des updates/deletes.

### CDF automatique (nouveauté)
- **DBR 19+**, table UC : Delta managée avec **row tracking**, Iceberg v3 managée, ou Delta externe avec row tracking. Aucune propriété par table : les changements sont **calculés à la lecture** (écritures `MERGE`/`UPDATE` plus rapides, moins de stockage).
- Migration : `ALTER TABLE t UNSET TBLPROPERTIES ('delta.enableChangeDataFeed')` ; les deux modes ne coexistent pas.
- Limites : lisible seulement par Databricks (pas dans la spec Iceberg) ; non supporté pour les transactions multi-instructions si la source change pendant la transaction ; échoue sur les tables avec **row filters / column masks** (ABAC compris) avec `DELTA_READ_TIME_CDC_NOT_SUPPORTED_FOR_TABLES_WITH_ACCESS_POLICIES`, sauf pour un principal exempté de toutes les politiques via `EXCEPT`.
- Pour l'examen (guide d'oct. 2026) : la réponse attendue reste `delta.enableChangeDataFeed = true`.

## Tableaux de comparaison / de décision
| Besoin aval | Outil |
|---|---|
| Lire en streaming les **inserts** d'une table append-only | `readStream.table()` |
| Source corrigée par des `MERGE`, aval qui ne veut que les nouvelles lignes | `skipChangeCommits = true` |
| **Propager** updates et deletes (silver → gold, sync externe) | **CDF** + `MERGE` dans `foreachBatch` |
| SCD 1 / SCD 2 dans un pipeline | **AUTO CDC** (souvent alimenté par le CDF) |
| Comparer deux versions ponctuellement | `table_changes(t, v1, v2)` ou time travel |
| Réduire le coût des petits `MERGE` | **Deletion vectors** (pas le CDF) : [03 — Écritures](03-ecritures.md) |
| Agrégat qui doit refléter les corrections tardives | Materialized view (refresh incrémental) : [../09-data-modeling/06-materialized-views.md](../09-data-modeling/06-materialized-views.md) |

| | CDF | Time travel | DV |
|---|---|---|---|
| Donne | Les **changements** ligne par ligne | Un **état** complet à une version | Rien à l'aval (stockage interne) |
| Coût | Fichiers de changements | Anciens fichiers gardés jusqu'au `VACUUM` | Lecture applique les DV |
| Limite | Depuis l'activation, dans la rétention | Dans la rétention | — |

## Pièges d'examen
- Lire le CDF d'avant l'activation, ou au-delà de la rétention : impossible.
- Additionner `update_preimage` et `update_postimage` : double comptage.
- Streamer une table qui reçoit des `MERGE` sans CDF ni `skipChangeCommits` : le stream échoue.
- Choisir `skipChangeCommits` alors que l'aval doit refléter les updates/deletes : résultat faux en silence.
- Choisir `ignoreChanges` : déprécié, doublons, deletes perdus.
- Croire que le CDF réduit le coût des `MERGE` : c'est le rôle des DV.
- Croire que le CDF est un historique permanent : `VACUUM` supprime les fichiers de changements.
- Lire une plage contenant un rename ou un drop de colonne : découper la plage.
- Oublier `startingVersion` en batch : obligatoire.
- Croire que `startingVersion` peut être changé sur un stream existant : ignoré une fois le checkpoint écrit (nouveau checkpoint nécessaire).
- Laisser un job CDF arrêté plus longtemps que la rétention : les changements sont perdus, retour à un rechargement complet.

## Questions flash
1. Quelle propriété active le CDF ?
<details><summary>Réponse</summary>

`delta.enableChangeDataFeed = true`.
</details>

2. Combien de lignes CDF pour un `UPDATE` d'une ligne ?
<details><summary>Réponse</summary>

**Deux** : `update_preimage` et `update_postimage`.
</details>

3. Quelles sont les quatre valeurs de `_change_type` ?
<details><summary>Réponse</summary>

`insert`, `update_preimage`, `update_postimage`, `delete`.
</details>

4. `table_changes('t', 5, 8)` renvoie-t-il les changements de la version 8 ?
<details><summary>Réponse</summary>

Oui : les bornes sont **incluses**.
</details>

5. Que renvoie un stream CDF lancé sans `startingVersion` ?
<details><summary>Réponse</summary>

Le snapshot courant sous forme de lignes `insert`, puis les changements suivants.
</details>

6. Quelles opérations n'écrivent pas de fichiers de changements ?
<details><summary>Réponse</summary>

Les opérations **insert-only** et les suppressions de **partitions entières** : le CDF est calculé depuis le log.
</details>

7. Différence entre `skipChangeCommits` et `ignoreChanges` ?
<details><summary>Réponse</summary>

`skipChangeCommits` ignore entièrement les commits de modification ; `ignoreChanges` (déprécié) réémet les fichiers réécrits, d'où des doublons, et ne propage pas les deletes.
</details>

8. Pourquoi un stream direct sur une table Delta échoue-t-il après un `MERGE` amont ?
<details><summary>Réponse</summary>

Une source Delta en streaming n'accepte que des ajouts ; un commit qui modifie ou supprime des lignes lève une exception.
</details>

9. Quelles conditions pour le CDF automatique ?
<details><summary>Réponse</summary>

DBR 19+ et une table UC avec row tracking (Delta managée ou externe) ou Iceberg v3 managée ; aucune propriété à poser.
</details>

10. Comment obtenir l'état courant à partir d'un micro-batch CDF ?
<details><summary>Réponse</summary>

Écarter `update_preimage`, garder la ligne de plus grande `_commit_version` par clé, puis `MERGE` (supprimer sur `delete`, mettre à jour ou insérer sinon).
</details>

## Sources
- https://docs.databricks.com/aws/en/delta/delta-change-data-feed — activation, options batch/stream, bornes incluses, colonnes, stockage, rétention, schéma non additif, CDF automatique (DBR 19+) et ses limites
- https://docs.databricks.com/aws/en/sql/language-manual/functions/table_changes — signature, types, erreurs, droits
- https://docs.databricks.com/aws/en/structured-streaming/delta-lake — source append-only, `skipChangeCommits`, `ignoreChanges` déprécié, `ignoreDeletes`, rétention, `maxFilesPerTrigger` 1 000
