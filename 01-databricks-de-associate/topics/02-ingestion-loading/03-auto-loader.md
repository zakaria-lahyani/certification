# Auto Loader — Databricks DE Associate
> Fiche détaillée du sujet « Auto Loader » de la mind map de [02 — Ingestion](../02-ingestion-loading.md). Section(s) du guide officiel : **Section 2 — Data Ingestion and Loading (21 %)**, objectif « Auto Loader : application et évolution du schéma ; directory listing vs file notification ».

## L'essentiel en 5 lignes
- **Principe** : Auto Loader (`cloudFiles`) est un stream qui repère les nouveaux fichiers et note chacun dans le checkpoint : exactly-once et reprise après panne.
- Hors pipeline : `cloudFiles.format` est obligatoire, `cloudFiles.schemaLocation` sert à inférer. Dans un Lakeflow pipeline, schéma et checkpoint sont gérés pour toi.
- JSON, CSV et XML sont inférés en STRING, sauf avec `cloudFiles.inferColumnTypes = true`. Échantillon d'inférence : 50 Go ou 1 000 fichiers.
- Évolution du schéma : `addNewColumns` échoue puis repart, `rescue` range dans `_rescued_data`, `failOnNewColumns` bloque, `none` ignore.
- Détection : directory listing par défaut, file events recommandés. Le batch, c'est le trigger `availableNow`, indépendant du mode de détection.

## Fonctionnement et exactly-once
- Sources : Amazon S3, ADLS (ABFS), GCS, Azure Blob Storage, **volumes UC** (le driver WASB legacy est déprécié).
- Formats `cloudFiles.format` : `json`, `csv`, `xml`, `parquet`, `avro`, `orc`, `text`, `binaryFile` (+ fichiers pré-compressés de ces formats).
- Les métadonnées des fichiers découverts sont « *persisted in a scalable key-value store (RocksDB) in the checkpoint location* » → chaque fichier est traité **une seule fois**, reprise exacte après panne.
- Échelle : « *billions of files* » pour un backfill, « *millions of files per hour* » en quasi temps réel.
- Pas de garantie d'**ordre** de découverte ou de traitement, quel que soit le mode.
- Chaque source (chemin) chargée dans une même table a besoin de **son propre checkpoint**.
- Recommandation : Auto Loader **dans un Lakeflow pipeline** pour la production ; sinon Structured Streaming planifié par Lakeflow Jobs.

```python
(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "json")                                  # obligatoire
   .option("cloudFiles.schemaLocation", "/Volumes/main/meta/al/orders")  # inférence + historique du schéma
   .option("cloudFiles.inferColumnTypes", "true")
   .option("cloudFiles.schemaHints", "amount DECIMAL(10,2), payload VARIANT")
   .load("/Volumes/main/raw/landing/orders/")
   .select("*", "_metadata.file_path")                                   # provenance
 .writeStream
   .option("checkpointLocation", "/Volumes/main/meta/al/orders")         # peut être le même dossier que schemaLocation
   .option("mergeSchema", "true")                                        # la table Delta cible suit les nouvelles colonnes
   .trigger(availableNow=True)
   .toTable("main.bronze.orders"))
```
```python
# Dans un Lakeflow pipeline (Python) : ni schemaLocation ni checkpoint à fournir
from pyspark import pipelines as dp          # remplace l'ancien module `dlt`

@dp.table(name="orders_bronze")
def orders_bronze():
    return (spark.readStream.format("cloudFiles")
              .option("cloudFiles.format", "json")
              .load("/Volumes/main/raw/landing/orders/"))
```

## Options principales (`cloudFiles.*`)

| Option | Défaut | À retenir |
|---|---|---|
| `cloudFiles.format` | aucun (**obligatoire**) | `avro`, `binaryFile`, `csv`, `json`, `orc`, `parquet`, `text`, `xml` |
| `cloudFiles.schemaLocation` | aucun (obligatoire pour inférer) | Stocke le schéma inféré dans un sous-dossier `_schemas` |
| `cloudFiles.inferColumnTypes` | `false` | `true` = inférence de types façon DataFrameReader (JSON, CSV, XML) |
| `cloudFiles.schemaHints` | aucun | Types imposés pour certaines colonnes |
| `cloudFiles.schemaEvolutionMode` | `addNewColumns` sans schéma, sinon `none` | Voir ARFN |
| `cloudFiles.includeExistingFiles` | `true` | `false` = ignorer les fichiers présents au **premier** démarrage (évalué une seule fois) |
| `cloudFiles.maxFilesPerTrigger` | `1000` | Plafond strict de fichiers par micro-batch |
| `cloudFiles.maxBytesPerTrigger` | aucun | Plafond souple (ex. `10g`) |
| `cloudFiles.allowOverwrites` | `false` | Retraiter un fichier réécrit (audit logs) |
| `cloudFiles.cleanSource` | `OFF` | `DELETE` ou `MOVE` des fichiers traités |
| `cloudFiles.cleanSource.retentionDuration` | `30 days` | Délai avant nettoyage |
| `cloudFiles.maxFileAge` | aucun | Durée de rétention des événements de fichiers ; minimum `14 days`, valeur prudente conseillée `90 days` |
| `cloudFiles.partitionColumns` | aucun | Colonnes de partition Hive à extraire (`event,date,hour`) |
| `cloudFiles.backfillInterval` | aucun | Listing complet périodique en mode notification classique (ex. `1 day`) |
| `cloudFiles.useStrictGlobber` | `false` | Globbing strict (comportement Spark par défaut) |
| `cloudFiles.validateOptions` | `true` | Valide les options au démarrage |
| `cloudFiles.useManagedFileEvents` | `false` | File events de l'external location |
| `cloudFiles.useNotifications` | `false` | Notifications classiques (file créée par stream) |
| `cloudFiles.useIncrementalListing` | `auto` | **Déprécié** → file events |

Options génériques de format souvent utiles : `rescuedDataColumn` (nom de la colonne de secours), `singleVariantColumn`, `ignoreCorruptFiles` (`false`), `ignoreMissingFiles` (`false` pour Auto Loader), `modifiedAfter`, `pathGlobFilter`, `recursiveFileLookup` (`false`), `header` (CSV, `false`), `multiLine` (`false`), `mode` (`PERMISSIVE`), `badRecordsPath`, `rowTag` (XML, obligatoire).

## Inférence du schéma

| Format | Types inférés par défaut |
|---|---|
| JSON, CSV, XML | **STRING** partout (y compris les champs imbriqués JSON) |
| Avro, Parquet | Types encodés dans le fichier ; Parquet : fusion des schémas échantillonnés, **type le plus large** en cas de conflit |
| ORC | Inférence **non supportée** (fournir un schéma) |
| text, binaryFile | Schéma **fixe** (`value` ; `path`, `modificationTime`, `length`, `content`) |

- Disponibilité de l'inférence : JSON et CSV toutes versions, Avro DBR 10.4 LTS+, Parquet 11.3 LTS+, XML 14.3 LTS+.
- Échantillon : **50 Go ou 1 000 fichiers**, la première limite atteinte. Réglable par `spark.databricks.cloudFiles.schemaInference.sampleSize.numBytes` / `.numFiles`. Une colonne présente seulement hors échantillon peut être manquée (elle sera traitée par l'évolution).
- CSV : l'inférence suppose un **header** ; pour des fichiers sans header, `.option("header", "false")`.
- Le schéma inféré et ses versions successives sont écrits dans `<schemaLocation>/_schemas`. Relancer le stream réutilise ce schéma (pas de ré-inférence).
- **Casse** : par défaut `abc`, `Abc`, `ABC` = même colonne, Auto Loader choisit une casse de l'échantillon. Avec la colonne de secours active, un champ dans une autre casse que celle du schéma part dans `_rescued_data` ; `readerCaseSensitive = false` pour lire sans tenir compte de la casse.

### Schema hints
```python
.option("cloudFiles.schemaHints",
        "date DATE, user_info.dob DATE, purchase_options MAP<STRING,STRING>, time TIMESTAMP")
# tableaux et maps : products ARRAY<INT>, locations.element STRING, users.element.id INT,
#                    ids MAP<STRING,INT>, names.key INT, prices.value INT
```
- Syntaxe SQL de schéma, appliquée **par-dessus** l'inférence ; peut **ajouter** des colonnes absentes au démarrage.
- Champs imbriqués par chemin pointé (`user_info.dob`), éléments de tableau `.element`, clés/valeurs de map `.key` / `.value` (DBR 9.1 LTS+).
- Fonctionne que `inferColumnTypes` soit activé ou non. **Ignoré si un schéma complet est fourni** (`.schema(...)`).
- Une valeur qui ne respecte pas le hint est **rescued**.
- Astuce officielle : `addNewColumns` est interdit avec un schéma fourni, mais fonctionne si on passe ce schéma **sous forme de hints**.

## Évolution du schéma (`cloudFiles.schemaEvolutionMode`)

| Mode | Nouvelle colonne détectée | Le stream… | Le schéma… |
|---|---|---|---|
| **`addNewColumns`** (défaut **sans** schéma) | Ajoutée **en fin** de schéma | **Échoue** (`UnknownFieldException`), puis repart avec le nouveau schéma au redémarrage | Évolue (les types existants ne changent pas) |
| `addNewColumnsWithTypeWidening` | Idem + élargit les types (`int`→`long`, `float`→`double`) sans réécriture | Idem | Évolue ; changement non supporté (`int`→`string`) → rescued. **Public Preview, DBR 16.4+** |
| **`rescue`** | Va dans `_rescued_data` | **N'échoue jamais** | **N'évolue jamais** |
| **`failOnNewColumns`** | — | Échoue et **ne repart pas** tant que le schéma fourni n'est pas mis à jour ou le fichier fautif retiré | Pas de mise à jour auto |
| **`none`** (défaut **avec** schéma) | **Ignorée** | N'échoue pas | N'évolue pas ; pas de rescue sauf si `rescuedDataColumn` est défini |

- Avant d'échouer en `addNewColumns`, Auto Loader infère le schéma du dernier micro-batch et fusionne les nouvelles colonnes dans `schemaLocation`. L'échec est **voulu** : Databricks recommande de lancer le stream dans **Lakeflow Jobs** (retries) pour qu'il redémarre seul ; un Lakeflow pipeline le gère aussi.
- Côté écriture, `.option("mergeSchema", "true")` sur le `writeStream` laisse la table Delta accepter les nouvelles colonnes.
- Les **colonnes de partition** ne participent pas à l'évolution ; pour en capter de nouvelles, déclarer `cloudFiles.partitionColumns`.

## Colonne de données sauvées (`_rescued_data`)
- Ajoutée **automatiquement** quand le schéma est inféré ; renommable, ou activable avec un schéma fourni, via l'option `rescuedDataColumn`.
- Contient un **blob JSON** avec les valeurs non parsées et le **chemin du fichier source**. Causes : colonne absente du schéma, **type incompatible**, **casse différente**.
- Exemple : `{"amount":"N/A","_file_path":"/Volumes/.../2026-12-04.json"}` quand `amount` est typé DOUBLE.
- Le chemin peut être retiré avec `spark.databricks.sql.rescuedDataColumn.filePath.enabled = false`.
- Avec une colonne de secours, les incompatibilités de type ne font plus **dropper** de lignes en `DROPMALFORMED` ni échouer en `FAILFAST` : seuls les enregistrements **corrompus** (JSON/CSV mal formé) sont concernés. `badRecordsPath` ne stocke que les enregistrements incomplets ou mal formés.
- Structs entièrement vides (JSON, Avro) → rescued (Parquet interdit les structs vides).
- Incompatible avec `singleVariantColumn` (pas de `rescuedDataColumn` en mode VARIANT).

## Détection des fichiers

| Mode | Activation | Fonctionnement | Exigences / limites |
|---|---|---|---|
| **Directory listing** (défaut) | rien | Liste le répertoire à chaque micro-batch ; détecte un ordre lexical des noms (DBR 9.1+) pour réduire les appels d'API | Aucune permission supplémentaire. Coûteux sur gros répertoires, surtout en continu |
| **File events** (recommandé) | `cloudFiles.useManagedFileEvents = true` | Cache d'événements géré par Databricks, alimenté par l'**external location avec file events activés** | UC, DBR **14.3 LTS+**, external location + storage credential. Lancer le stream **au moins tous les 7 jours**. Voir les puces sous le tableau |
| **Notifications classiques** | `cloudFiles.useNotifications = true` | Auto Loader crée **une file + un service de notification par stream** | Droits cloud élevés ; limites de concurrence par bucket/compte ; prévoir `backfillInterval` ; ressources à supprimer soi-même (`tearDownNotificationServices`) |

Précisions sur les file events :
- Sans run pendant plus de 7 jours, le stream retombe sur un listing complet.
- Backfill automatique ; pas disponible avec Azure Blob Storage.
- Incompatible avec `useNotifications`, `fetchParallelism`, `backfillInterval`, `pathRewrites`, `resourceTag`.

Ressources créées par le mode classique :

| Cloud | Services | Préfixe | Limite |
|---|---|---|---|
| AWS S3 | SNS + SQS | `databricks-auto-ingest` | 100 par bucket S3 |
| ADLS / Blob | Event Grid + Queue Storage | `databricks` | 500 par compte de stockage |
| GCS | Pub/Sub | `databricks-auto-ingest` | 100 par bucket GCS |

- Permissions du mode classique : S3 → politique IAM (notifications S3, SNS, SQS) ; Azure → *Contributor* + *Storage Queue Data Contributor* sur le compte + *EventGrid EventSubscription Contributor* sur le resource group ; GCS → *Pub/Sub Publisher* pour le compte de service GCS.
- Options classiques : `cloudFiles.queueUrl` (consommer une file SQS existante), `cloudFiles.region`, `cloudFiles.subscriptionId`, `cloudFiles.resourceGroup`, `cloudFiles.fetchParallelism` (défaut 1).
- Disponibilité : sur un **volume UC**, directory listing (DBR 13.3 LTS+) ou file events (14.3 LTS+), mais **pas** de notifications classiques.
- On peut **changer de mode** entre deux redémarrages sans perdre l'exactly-once.
- Backfills périodiques (`backfillInterval`) : « *does not cause duplicates* » ; choisir l'intervalle le plus long compatible avec le SLA de complétude.

## Triggers et coût

| Trigger | Comportement | Usage |
|---|---|---|
| `availableNow=True` | Traite les fichiers arrivés **avant** le démarrage, en batches (`maxFilesPerTrigger` / `maxBytesPerTrigger`), puis s'arrête | Job planifié ou trigger *file arrival* ; le moins cher ; trigger recommandé en serverless (`once` accepté mais déprécié, `processingTime` et `continuous` refusés) |
| `processingTime` / défaut | Tourne en continu | Faible latence sur compute classique. « *especially expensive in directory listing mode* » |
| `once=True` | Un batch | Déprécié |

## Exploitation en production
- **Monitoring** : `SELECT * FROM cloud_files_state('<checkpoint>');` (DBR 11.3 LTS+) liste les fichiers découverts ; métriques `numFilesOutstanding` et `numBytesOutstanding` (backlog) dans le StreamingQueryListener / onglet *Raw Data* du tableau de progression.
- **Checkpoint** : chemin **sans lifecycle policy** ; sinon état corrompu et redémarrage from scratch.
- **`cleanSource`** : supprime ou déplace les fichiers source traités. En `DELETE`, activer le versioning du bucket ; avec `foreachBatch`, un fichier devient éligible dès le retour de la fonction.
- **`maxFileAge`** : ne pas le régler trop agressivement (perte de données) ; s'il est défini au premier run, les fichiers plus anciens ne sont pas ingérés.
- **Audit logs** : JSON livrés en < 15 min, mais une livraison ultérieure peut **écraser** un fichier → `cloudFiles.allowOverwrites = true`.

## Tableaux de comparaison / de décision
**Quel mode d'évolution ?**

| Besoin énoncé | Mode |
|---|---|
| Nouvelles colonnes ajoutées automatiquement, sans intervention | `addNewColumns` + job avec retries (ou pipeline) |
| Schéma figé, ne jamais échouer, ne rien perdre | `rescue` |
| Schéma figé, toute nouveauté doit être **revue** avant de continuer | `failOnNewColumns` |
| Schéma fourni, ignorer silencieusement le reste | `none` (défaut avec schéma) |
| Élargir aussi les types numériques | `addNewColumnsWithTypeWidening` (Preview) |
| Ne jamais casser sur le schéma, champs très variables | `singleVariantColumn` (tout en VARIANT) |

**Quel mode de détection ?**

| Énoncé | Réponse |
|---|---|
| « démarrage simple », petit répertoire | Directory listing (défaut) |
| « millions de fichiers », « sans permissions cloud dans le stream », « recommandé » | File events (`useManagedFileEvents`) |
| « file SQS existante », latence minimale, pas d'UC | Notifications classiques (`useNotifications`, `queueUrl`) |
| « listing incrémental » | Déprécié → file events |

## Pièges d'examen
- Prendre l'arrêt `UnknownFieldException` en `addNewColumns` pour une panne : il suffit de redémarrer.
- Confondre `addNewColumns` (redémarre seul) et `failOnNewColumns` (intervention manuelle).
- Choisir `rescue` pour faire évoluer le schéma : il ne l'évolue **jamais**.
- Croire qu'avec un schéma fourni, les nouvelles colonnes sont sauvées : en `none`, elles sont **ignorées** (sauf `rescuedDataColumn`).
- Croire que les schema hints figent le schéma : ce sont des indices, ignorés si un schéma complet est fourni.
- Oublier `schemaLocation` hors pipeline : pas d'inférence persistée.
- Oublier que JSON/CSV/XML sont en STRING sans `inferColumnTypes` (alors que `read_files` infère par défaut).
- Partager un checkpoint entre deux sources ou deux streams.
- Choisir `useNotifications` quand l'énoncé dit « sans permissions supplémentaires » : c'est **file events**.
- Proposer `useIncrementalListing` : déprécié.
- Croire que `maxFilesPerTrigger` réduit le coût de découverte : il dimensionne seulement les batches.
- Penser que « batch Auto Loader » = directory listing : le batch, c'est le **trigger**.
- Attendre un ordre de traitement des fichiers : aucun mode ne le garantit.
- Oublier `allowOverwrites` pour des fichiers réécrits (audit logs) : la nouvelle version serait ignorée.

## Questions flash
1. Quelles sont les deux options indispensables d'un Auto Loader hors pipeline qui infère le schéma ?
<details><summary>Réponse</summary>

`cloudFiles.format` et `cloudFiles.schemaLocation` (plus `checkpointLocation` côté écriture).
</details>

2. Où Auto Loader mémorise-t-il les fichiers déjà traités ?
<details><summary>Réponse</summary>

Dans un RocksDB à l'intérieur du checkpoint, ce qui garantit l'exactly-once.
</details>

3. Taille de l'échantillon d'inférence par défaut ?
<details><summary>Réponse</summary>

50 Go ou 1 000 fichiers, la première limite atteinte.
</details>

4. Mode d'évolution par défaut sans schéma, et avec schéma ?
<details><summary>Réponse</summary>

`addNewColumns` sans schéma ; `none` avec schéma fourni.
</details>

5. Que contient `_rescued_data` ?
<details><summary>Réponse</summary>

Un blob JSON des valeurs non parsées (colonne inconnue, type incompatible, casse différente) et le chemin du fichier source.
</details>

6. Quel mode de détection est recommandé, et à partir de quel DBR ?
<details><summary>Réponse</summary>

File events (`cloudFiles.useManagedFileEvents = true`) sur une external location avec file events activés, DBR 14.3 LTS+.
</details>

7. Quelle contrainte de fréquence pour les file events ?
<details><summary>Réponse</summary>

Lancer le stream au moins une fois tous les 7 jours, sinon retombée sur un listing complet.
</details>

8. Combien de streams en notifications classiques par bucket S3 ?
<details><summary>Réponse</summary>

100 (500 par compte de stockage Azure, 100 par bucket GCS).
</details>

9. Comment surveiller les fichiers découverts et le backlog ?
<details><summary>Réponse</summary>

`cloud_files_state('<checkpoint>')` et les métriques `numFilesOutstanding` / `numBytesOutstanding`.
</details>

10. Quelle option pour des fichiers réécrits au même chemin ?
<details><summary>Réponse</summary>

`cloudFiles.allowOverwrites = true` (défaut `false`).
</details>

## Sources
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/ — fonctionnement, RocksDB, exactly-once, sources, formats, échelle
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/options — options et défauts, `useIncrementalListing` déprécié
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema — inférence, hints, modes d'évolution, `_rescued_data`, casse, partitions
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/file-detection-modes — listing vs notification, matrice de disponibilité, ordre non garanti
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/file-notification-mode — file events, mode classique, ressources, permissions, limites
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/production — `availableNow`, coûts, `cloud_files_state`, `maxFileAge`, `cleanSource`, backfills
- https://docs.databricks.com/aws/en/query/formats/xml — XML avec Auto Loader, rescued data, chemin du fichier
- https://docs.databricks.com/aws/en/ingestion/variant — `singleVariantColumn`, pas de `rescuedDataColumn`
- https://docs.databricks.com/aws/en/ldp/developer/python-ref — module `pyspark.pipelines` (ex-`dlt`)
