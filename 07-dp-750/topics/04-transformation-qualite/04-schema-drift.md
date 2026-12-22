# Schema enforcement et schema drift, de bout en bout — DP-750
> Fiche détaillée du sujet « Schema drift » de [04 — Nettoyage, transformation et qualité](../04-transformation-qualite.md). Objectif(s) officiel(s) : **Implement schema enforcement and manage schema drift** (texte anglais du programme).

## L'essentiel en 5 lignes
- **Enforcement** : une table Delta refuse une écriture dont une colonne n'existe pas ou dont le type n'est pas castable sans risque. **Drift** : la source change de forme sans prévenir.
- Chaque maillon gère le drift **séparément** : connecteur (Auto Loader), parseur (`from_json`), moteur (Structured Streaming), dataset (table, ST, MV, vue). Il faut les régler un par un.
- Stratégie type : bronze **tolérant** (`addNewColumns`, `_rescued_data`, `VARIANT`), silver **strict** (colonnes choisies, types fixés, enforcement), évolution **explicite**.
- Outils Delta : `mergeSchema`, `WITH SCHEMA EVOLUTION` (MERGE : DBR 15.4 LTS+ ; INSERT : DBR 18.1+), column mapping, type widening, `overwriteSchema`.
- Toute mise à jour de schéma d'une table **arrête les streams** qui la lisent et entre en conflit avec les écritures concurrentes.

## Vocabulaire : enforcement, evolution, drift
| Terme | Définition | Qui le dit |
|---|---|---|
| Schema enforcement | Validation du schéma **à l'écriture** : on rejette ce qui ne correspond pas | Databricks (« schema on write ») |
| Schema evolution | Modification **voulue** du schéma de la cible (ajout, renommage, élargissement) | Databricks |
| Schema drift | Changement **subi** des métadonnées de la source : colonnes ajoutées, supprimées, types modifiés | Azure Data Factory (mapping data flows), repris par le programme DP-750 |

- Gérer le drift, c'est décider pour **chaque type de changement** : l'accepter (évolution), le mettre de côté (rescue), ou bloquer (enforcement, `failOnNewColumns`).

## Ce que l'enforcement refuse
Règles officielles pour les tables Delta (elles ne s'appliquent **pas** aux fichiers CSV ou JSON bruts) :

| Opération | Règle | Erreur typique |
|---|---|---|
| `INSERT` | Toute colonne insérée doit exister dans la cible | `UNRESOLVED_COLUMN.WITH_SUGGESTION` (SQLSTATE 42703) |
| `INSERT` | Le type doit correspondre ou être castable sans risque (`42` vers `BIGINT` : accepté) | Erreur de cast |
| `MERGE` | Les colonnes cibles d'un `UPDATE` / `INSERT` doivent exister | `DELTA_MERGE_UNRESOLVED_EXPRESSION` |
| `MERGE` avec `INSERT *` / `UPDATE SET *` | La source doit contenir **toutes** les colonnes de la cible ; ses colonnes en trop sont **ignorées** | Erreur si une colonne cible manque |
| Toute écriture | `NOT NULL` et `CHECK` | Violation de contrainte |

- Table **externe** modifiée par un client extérieur ou par chemin : UC ne synchronise pas le schéma ; `MSCK REPAIR TABLE <t> SYNC METADATA` le resynchronise.

## Les quatre maillons du drift
| Maillon | Exemples | Colonne ajoutée | Colonne renommée ou supprimée | Élargissement de type | Autre changement de type |
|---|---|---|---|---|---|
| Connecteur fichiers | Auto Loader | Selon `schemaEvolutionMode` : échec puis reprise avec le nouveau schéma | Renommée = nouvelle colonne ; supprimée = `NULL` (soft delete) | `addNewColumnsWithTypeWidening` (Public Preview, DBR 16.4+) | Non : `_rescued_data` en mode `rescue` |
| Connecteur Delta | Stream qui lit une table Delta | Supporté ; avec `mergeSchema` côté écriture, ajout automatique | Avec column mapping + `schemaTrackingLocation` + `allowSourceColumnRename` / `allowSourceColumnDrop` | DBR 16.4 LTS+, avec `mergeSchema` et type widening sur la cible | Non |
| Connecteurs SaaS et CDC | Lakeflow Connect | Redémarrage automatique | Renommée = nouvelle colonne ; supprimée = soft delete | **Full refresh** | **Full refresh** |
| Bus de messages | Kafka, Event Hubs (endpoint Kafka), Kinesis | Rien : le connecteur renvoie un blob binaire, c'est le **parseur** qui gère | idem | idem | idem |
| Parseur | `from_json` | Pas d'évolution, sauf dans un pipeline avec `schemaLocationKey` + `schemaEvolutionMode` | idem | idem | idem |
| Parseur | `from_avro` / `from_protobuf` + Schema Registry | Mode `restart` : échec, puis reprise avec le nouveau schéma | idem | idem | idem |
| Moteur | Structured Streaming | Le schéma est figé au démarrage : la requête **échoue**, il faut la **redémarrer** | idem | idem | idem |

- Exemple officiel : Auto Loader vers une table Delta, ce sont **deux schémas** persistés (celui de `schemaLocation` et celui de la table). Si Auto Loader évolue, la table doit évoluer aussi (`mergeSchema`, DDL) ou être réécrite, sinon la requête échoue.
- Les modes d'Auto Loader (`addNewColumns`, `rescue`, `failOnNewColumns`, `none`) sont détaillés dans [Auto Loader](../../../01-databricks-de-associate/topics/02-ingestion-loading/03-auto-loader.md) (DE Associate). Databricks recommande de lancer le stream dans un **job avec retries** pour qu'il redémarre seul après l'échec voulu de `addNewColumns`.

## Les datasets : ce que chaque cible accepte
| Cible | Colonne ajoutée | Renommage, suppression | Élargissement de type | Autre changement de type |
|---|---|---|---|---|
| Table Delta | Avec `mergeSchema` / `WITH SCHEMA EVOLUTION` ; sinon l'écriture échoue | `ALTER TABLE ... RENAME / DROP COLUMN` avec **column mapping**, sans réécriture | Type widening activé + évolution (ou `ALTER COLUMN ... TYPE`) | Réécriture complète avec `overwriteSchema` |
| Streaming table (pipeline) | Évolution par fusion **par défaut**, redémarrage automatique | Renommée = nouvelle colonne ; supprimée = soft delete ; `ALTER TABLE` possible (Beta) | `pipelines.enableTypeWidening` ou `delta.enableTypeWidening` | **Full refresh** (ou migration de colonne) |
| Materialized view | **Recalcul complet** | Recalcul complet | Recalcul complet | Recalcul complet |
| Vue UC | Selon le mode de liaison (`WITH SCHEMA ...`) | idem | idem | idem |

### Tables Delta
```sql
-- Ajout explicite
ALTER TABLE main.silver.orders ADD COLUMNS (channel STRING COMMENT 'web, app, store' AFTER status);

-- Évolution pendant l'écriture
MERGE WITH SCHEMA EVOLUTION INTO main.silver.orders t           -- DBR 15.4 LTS+
USING staging s ON t.order_id = s.order_id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
INSERT WITH SCHEMA EVOLUTION INTO main.silver.orders SELECT * FROM staging;   -- DBR 18.1+

-- Renommer / supprimer sans réécrire : column mapping
ALTER TABLE main.silver.orders SET TBLPROPERTIES ('delta.columnMapping.mode' = 'name');
ALTER TABLE main.silver.orders RENAME COLUMN cust_id TO customer_id;
ALTER TABLE main.silver.orders DROP COLUMN legacy_flag;          -- métadonnées ; REORG + VACUUM pour purger
```
```python
# DataFrame et streaming : option par écriture
df.write.mode("append").option("mergeSchema", "true").saveAsTable("main.silver.orders")
(stream.writeStream.option("mergeSchema", "true")
   .option("checkpointLocation", "/Volumes/main/ops/chk/orders").toTable("main.silver.orders"))
```
- Databricks recommande l'évolution **par opération** (`WITH SCHEMA EVOLUTION`, `mergeSchema`) plutôt que `spark.databricks.delta.schema.autoMerge.enabled` (legacy, toute la session). L'option par opération est prioritaire.
- Nouvelles colonnes : ajoutées **en fin** de schéma (ou en fin de struct), casse préservée, `NULL` pour les lignes existantes.
- `MERGE` avec évolution : une colonne présente seulement dans la source est ajoutée si elle est assignée par nom ou via `*` ; une colonne présente seulement dans la cible reste inchangée en `UPDATE SET *` et passe à `NULL` en `INSERT *`. Avec évolution, `INSERT * EXCEPT (c)` exclut `c` de l'évolution.
- En DBR 18.0 et avant, pas de `INSERT WITH SCHEMA EVOLUTION` : utiliser `mergeSchema` en DataFrame.

### Streaming tables et materialized views d'un pipeline
- **Streaming table** : évolution par fusion par défaut, sans redémarrage manuel. Un changement de type non élargissable impose un **full refresh**, ou une **migration de colonne** sans full refresh : ajouter une colonne au nouveau type, la remplir par `UPDATE`, supprimer l'ancienne, renommer la nouvelle.
- `ALTER TABLE` sur une streaming table (add, drop, rename, widen) est en **Beta** : métadonnées seulement, sans full refresh ni reset de checkpoint ; il faut un pipeline publié dans UC, les métadonnées externes (`pipelines.externalMetadata.enabled`, sauf tables managées de pipeline), le column mapping `name` pour drop et rename, le type widening pour `ALTER COLUMN ... TYPE`. Un **full refresh** efface ces changements s'ils ne sont pas aussi dans le code.
- Source qui renomme ou supprime une colonne : le stream s'arrête ; on acquitte avec `spark.databricks.delta.streaming.allowSourceColumnRename` / `allowSourceColumnDrop` (`always` ou une version).
- **Materialized view** : tout changement de schéma ou de requête déclenche un **recalcul complet**.

### Streams qui lisent une table Delta modifiée
```python
chk = "/Volumes/main/ops/chk/orders_to_gold"
(spark.readStream
   .option("schemaTrackingLocation", chk)          # même chemin que le checkpoint
   .option("allowSourceColumnTypeChange", "always")
   .table("main.silver.orders")
 .writeStream.option("checkpointLocation", chk).option("mergeSchema", "true")
   .toTable("main.gold.orders_enriched"))
```
- `schemaTrackingLocation` suit les changements **non additifs** (renommage, suppression, type) ; obligatoire pour les changements de type en DBR 18.0 et avant, optionnel en 18.1+. Il ne se règle pas en SQL. Le stream évolue son schéma suivi, **s'arrête**, puis reprend une fois le changement acquitté.

### Vues : le mode de liaison au schéma
```sql
CREATE OR REPLACE VIEW main.gold.v_orders WITH SCHEMA EVOLUTION AS SELECT * FROM main.silver.orders;
```
| Mode (DBR 15.3+) | Colonne ajoutée à la table | Type élargi | Colonne supprimée |
|---|---|---|---|
| `SCHEMA BINDING` | Ignorée (avec `*`) | Erreur si le cast implicite ne suffit pas | Vue invalide |
| `SCHEMA COMPENSATION` (**défaut**) | Ignorée (avec `*`) | Toléré si un cast ANSI explicite suffit ; la signature de la vue reste fixe | Vue invalide |
| `SCHEMA TYPE EVOLUTION` | Ignorée | La vue adopte le nouveau type | Vue invalide |
| `SCHEMA EVOLUTION` | **Ajoutée** (sans liste de colonnes) | Adopté | **Retirée** |

## Une stratégie par couche
| Couche | Objectif | Réglages |
|---|---|---|
| Bronze | Ne **rien perdre**, ne pas casser | Auto Loader `addNewColumns` (ou `rescue`), `_rescued_data`, ou une colonne `VARIANT` ; métadonnées `_metadata.file_path` |
| Silver | Contrat **stable et typé** | `SELECT` explicite des colonnes (pas de `*` aveugle), types fixés, `NOT NULL` / `CHECK`, expectation `_rescued_data IS NULL` (warn) pour mesurer le drift |
| Gold | Stabilité pour les consommateurs | Vues `SCHEMA COMPENSATION` (défaut) ou explicites ; changement de contrat versionné |
| Contrat strict avec un fournisseur | Bloquer tout changement non annoncé | Auto Loader `failOnNewColumns`, schéma fourni, alerte |

```sql
-- Mesurer le drift capturé en bronze, à poser dans une alerte SQL
SELECT date_trunc('DAY', ingest_ts) AS day,
       count_if(_rescued_data IS NOT NULL) AS rows_with_drift,
       count(*) AS n
FROM main.bronze.orders GROUP BY ALL ORDER BY day DESC;
```
- Une évolution automatique jusqu'en gold propage le drift aux tableaux de bord : l'automatisme s'arrête en général au **bronze** ; le silver évolue par décision (DDL, revue de code).

## Diagnostiquer un incident de drift
| Symptôme | Cause probable | Remède |
|---|---|---|
| Stream Auto Loader en échec juste après l'arrivée d'un fichier | Mode `addNewColumns` : échec **voulu**, schéma déjà mis à jour dans `schemaLocation` | Redémarrer (job avec retries) ; vérifier `mergeSchema` côté écriture |
| `UNRESOLVED_COLUMN` sur un `INSERT` | Colonne absente de la cible | `ALTER TABLE ADD COLUMNS` ou évolution par opération |
| `MERGE` qui échoue après un changement de la source | Une colonne **cible** manque dans la source (`UPDATE SET *`) | `WITH SCHEMA EVOLUTION` (la colonne cible reste inchangée) ou liste de colonnes explicite |
| Stream aval arrêté après un `ALTER TABLE` en amont | Toute mise à jour de schéma arrête les lecteurs ; non additif : `schemaTrackingLocation` | Redémarrer ; acquitter renommage, suppression ou type |
| Pipeline en échec après un changement de type en source | Changement non élargissable sur une streaming table | Full refresh, ou migration de colonne |
| Colonnes vides en silver alors que la source les envoie | Mode `none` ou `rescue` : champ ignoré ou rangé dans `_rescued_data` | Lire `_rescued_data`, ajuster le schéma ou les hints |
| Vue qui renvoie une erreur après un `DROP COLUMN` | Mode de liaison `COMPENSATION` ou `BINDING` | Recréer la vue, ou `WITH SCHEMA EVOLUTION` |

- `DESCRIBE HISTORY <table>` montre les opérations de schéma (ajout, renommage, changement de type) avec l'auteur et la version : c'est le point de départ pour dater le drift côté cible.

## L'angle Azure Data Factory
| ADF (mapping data flow) | Effet | Équivalent Databricks |
|---|---|---|
| **Allow schema drift** (source) | Lit les colonnes absentes de la projection ; elles arrivent en **string** par défaut | Auto Loader `addNewColumns` ; JSON/CSV en `STRING` sans inférence de types |
| **Infer drifted column types** | Déduit le type des colonnes dérivées | `cloudFiles.inferColumnTypes`, schema hints |
| **Allow schema drift** (sink) + **Auto-mapping** | Écrit les colonnes en plus dans la cible | `mergeSchema` / `WITH SCHEMA EVOLUTION` |
| `byName()`, `byPosition()`, column patterns, rule-based mapping | Traiter des colonnes inconnues à la conception | `VARIANT`, `SELECT * EXCEPT`, boucle sur `df.columns` |
| Option de validation du schéma de la source | Échoue si le schéma ne correspond pas | `failOnNewColumns`, schema enforcement |

- ADF parle de **late binding** : en acceptant le drift, on perd la liaison précoce des colonnes dans le flux. Même compromis côté Databricks : plus on tolère, moins le schéma silver est garanti.
- Scénario fréquent : ADF **copie** les fichiers dans ADLS Gen2 (volume ou external location), Databricks **ingère et gère le drift** avec Auto Loader. On ne double pas la gestion du drift dans les deux outils.

## Tableaux de comparaison / de décision
| L'énoncé dit… | Réponse |
|---|---|
| Une nouvelle colonne apparaît dans les fichiers ; l'ingestion doit continuer et l'ajouter | Auto Loader `addNewColumns` + `mergeSchema` sur l'écriture + job avec retries |
| Ne jamais échouer, garder les champs inconnus pour plus tard | Auto Loader `rescue` (`_rescued_data`) |
| Le fournisseur ne doit pas changer le format sans accord | `failOnNewColumns` |
| `MERGE` d'une source qui a une colonne en plus, à ajouter à la cible | `MERGE WITH SCHEMA EVOLUTION` |
| Même besoin en `INSERT` SQL sur DBR 16.4 LTS | `mergeSchema` en DataFrame (`INSERT WITH SCHEMA EVOLUTION` : DBR 18.1+) |
| Renommer une colonne sans réécrire la table | Column mapping `name` + `RENAME COLUMN` |
| `INT` qui doit devenir `BIGINT` | Type widening |
| `STRING` qui doit devenir `INT` dans une streaming table | Full refresh, ou migration de colonne (add, `UPDATE`, drop, rename) |
| Une MV dont la source a changé de schéma | Recalcul complet automatique au prochain refresh |
| Une vue doit suivre les colonnes ajoutées | `WITH SCHEMA EVOLUTION` |
| Un stream aval s'arrête après un renommage en amont | `schemaTrackingLocation` + `allowSourceColumnRename` |

## Pièges d'examen
- Croire que l'enforcement s'applique aux fichiers CSV/JSON d'un volume : seulement aux tables Delta.
- Croire qu'une colonne en trop dans la source fait échouer un `MERGE ... INSERT *` : elle est **ignorée** ; c'est une colonne **cible manquante** dans la source qui fait échouer.
- Activer `autoMerge` pour toute la session en production : legacy, déconseillé ; évolution par opération.
- Écrire `INSERT WITH SCHEMA EVOLUTION` sur un runtime antérieur à 18.1 : non supporté.
- Renommer ou supprimer une colonne sans column mapping : impossible sans réécriture.
- Oublier qu'un changement de schéma **arrête les streams** lecteurs : prévoir le redémarrage (job avec retries).
- Croire qu'un connecteur Kafka ou Event Hubs gère le drift : il renvoie un binaire, c'est le parseur (`from_json`, `from_avro`) qui le gère.
- Croire qu'un `ALTER TABLE` sur une streaming table survit à un full refresh : il faut reporter le changement dans le code.
- Laisser l'évolution automatique se propager jusqu'au gold : les consommateurs voient des colonnes apparaître sans contrat.
- Confondre schema drift (subi, côté source) et schema evolution (voulue, côté cible).

## Questions flash
1. Quelles sont les deux règles de schema enforcement pour un `INSERT` ?
<details><summary>Réponse</summary>

Toute colonne insérée doit exister dans la cible ; chaque type doit correspondre ou être castable sans risque.
</details>

2. Un `MERGE ... WHEN NOT MATCHED THEN INSERT *` dont la source a une colonne en plus : que se passe-t-il sans évolution ?
<details><summary>Réponse</summary>

La colonne en trop est ignorée ; l'opération réussit si la source contient toutes les colonnes de la cible.
</details>

3. Depuis quel runtime `INSERT WITH SCHEMA EVOLUTION` ? Et `MERGE WITH SCHEMA EVOLUTION` ?
<details><summary>Réponse</summary>

INSERT : DBR 18.1+. MERGE en SQL : DBR 15.4 LTS+ (`.withSchemaEvolution()` en Python : DBR 16.0+).
</details>

4. Que faut-il pour renommer une colonne Delta sans réécrire les données ?
<details><summary>Réponse</summary>

Le column mapping (`delta.columnMapping.mode = 'name'`), puis `ALTER TABLE ... RENAME COLUMN`.
</details>

5. Comment une materialized view réagit-elle à un changement de schéma de sa source ?
<details><summary>Réponse</summary>

Par un recalcul complet.
</details>

6. Quel est le mode de liaison par défaut d'une vue ?
<details><summary>Réponse</summary>

`SCHEMA COMPENSATION` : colonnes ajoutées ignorées (avec `*`), types tolérés si un cast ANSI explicite suffit, signature fixe.
</details>

7. Qui gère le drift d'un flux Event Hubs lu via l'endpoint Kafka ?
<details><summary>Réponse</summary>

Le parseur (`from_json`, `from_avro` avec Schema Registry) : le connecteur ne renvoie qu'un binaire.
</details>

8. En ADF, de quel type arrivent par défaut les colonnes dérivées (drifted) ?
<details><summary>Réponse</summary>

`string`, sauf si *Infer drifted column types* est coché.
</details>

9. Que fait `schemaTrackingLocation` sur un stream Delta ?
<details><summary>Réponse</summary>

Il suit les changements non additifs de la source ; le stream évolue son schéma suivi, s'arrête, puis reprend une fois le changement acquitté (`allowSourceColumnRename`, `allowSourceColumnDrop`, `allowSourceColumnTypeChange`).
</details>

10. Comment changer `STRING` en `INT` dans une streaming table sans full refresh ?
<details><summary>Réponse</summary>

Migration de colonne : ajouter une colonne `INT`, la remplir par `UPDATE`, supprimer l'ancienne, renommer la nouvelle (column mapping requis, fonction `ALTER TABLE` sur ST en Beta), puis mettre à jour le code.
</details>

## Points non confirmés
- Le nom exact de l'option ADF qui valide le schéma de la source (« Validate schema ») n'apparaît que dans le script d'exemple (`validateSchema`) des pages consultées ; son libellé dans l'UI est à vérifier.

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/tables/schema-enforcement — règles INSERT et MERGE, erreurs, cast sûr, `INSERT WITH SCHEMA EVOLUTION` DBR 18.1+, `MSCK REPAIR TABLE ... SYNC METADATA`
- https://learn.microsoft.com/en-us/azure/databricks/tables/update-schema — évolution manuelle et automatique, column mapping, `overwriteSchema`, MERGE avec évolution (DBR 15.4 LTS / 16.0), `EXCEPT`, autoMerge legacy, arrêt des streams
- https://learn.microsoft.com/en-us/azure/databricks/data-engineering/schema-evolution — connecteurs, parseurs, moteur, datasets ; comportement des ST, MV, tables Delta et vues
- https://learn.microsoft.com/en-us/azure/databricks/ldp/streaming-table-schema-evolution — `ALTER TABLE` sur streaming table (Beta), exigences, migration de colonne, acquittement des renommages et suppressions
- https://learn.microsoft.com/en-us/azure/databricks/tables/features/type-widening — `schemaTrackingLocation`, `allowSourceColumnTypeChange`, type widening dans les pipelines
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-syntax-ddl-create-view — `WITH SCHEMA BINDING / COMPENSATION / TYPE EVOLUTION / EVOLUTION`, DBR 15.3+, défaut
- https://learn.microsoft.com/en-us/azure/data-factory/concepts-data-flow-schema-drift — définition du schema drift, Allow schema drift, Infer drifted column types, auto-mapping, `byName()`, late binding
