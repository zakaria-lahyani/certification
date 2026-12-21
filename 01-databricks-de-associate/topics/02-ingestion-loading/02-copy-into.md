# COPY INTO — Databricks DE Associate
> Fiche détaillée du sujet « COPY INTO » de la mind map de [02 — Ingestion](../02-ingestion-loading.md). Section(s) du guide officiel : **Section 2 — Data Ingestion and Loading (21 %)**, objectif « utiliser `COPY INTO` pour charger de façon incrémentale des fichiers depuis ADLS / S3 / GCS vers une table gouvernée par Unity Catalog ».

## L'essentiel en 5 lignes
- **Principe** : `COPY INTO` charge en SQL les nouveaux fichiers d'un dossier et se souvient de ceux déjà chargés, même s'ils ont été modifiés depuis.
- `COPY_OPTIONS` agit sur la cible : `force` recharge, `mergeSchema` fait évoluer la table. `FORMAT_OPTIONS` parle au reader des fichiers source.
- `FILES = (...)` (1 000 fichiers max) ou `PATTERN = 'glob'`, jamais les deux. `VALIDATE` contrôle les données sans rien écrire.
- Échelle visée : des milliers de fichiers dans le temps. Pour des millions de fichiers, la doc oriente vers Auto Loader.
- Pour les utilisateurs SQL, Databricks recommande aujourd'hui une streaming table avec `STREAM read_files` à la place de `COPY INTO`.

## Syntaxe complète
```sql
COPY INTO target_table [ BY POSITION | ( col_name [ , col_name ... ] ) ]
  FROM { source_clause | ( SELECT expression_list FROM source_clause ) }
  FILEFORMAT = data_source
  [ VALIDATE [ ALL | num_rows ROWS ] ]
  [ FILES = ( file_name [, ...] ) | PATTERN = glob_pattern ]
  [ FORMAT_OPTIONS ( { data_source_reader_option = value } [, ...] ) ]
  [ COPY_OPTIONS ( { copy_option = value } [, ...] ) ]

source_clause:
  source [ WITH ( [ CREDENTIAL { credential_name | (temporary_credential_options) } ]
                  [ ENCRYPTION (encryption_options) ] ) ]
```

| Clause | Rôle | Détails |
|---|---|---|
| `target_table` | Table Delta cible (existante) | Ne peut pas porter de spécification temporelle (`@v`, `TIMESTAMP AS OF`) ni d'options |
| `BY POSITION` / `(col, …)` | Associe les colonnes source aux colonnes cible par position | **Uniquement CSV sans header** (`header = false`, valeur par défaut) |
| `FROM '<chemin>'` | Répertoire source | `s3://`, `abfss://`, `gs://`, `/Volumes/…`. Chemin racine → slash final (`s3://my-bucket/`) |
| `FROM (SELECT … FROM '<chemin>')` | Projection, cast, renommage, constantes | Agrégats globaux seulement : **pas de `GROUP BY`** |
| `FILEFORMAT` | Format des fichiers | `CSV`, `JSON`, `AVRO`, `ORC`, `PARQUET`, `TEXT`, `BINARYFILE` ; **`XML`** aussi (support natif XML, DBR 14.3+, avec `rowTag`) |
| `VALIDATE [ALL \| n ROWS]` | Valide sans écrire | DBR 10.4 LTS+ ; défaut `ALL` ; vérifie parsing, schéma (ou évolution), nullabilité et contraintes `CHECK` |
| `FILES = (…)` | Liste explicite de fichiers | **1 000 max** ; exclusif avec `PATTERN` |
| `PATTERN = '…'` | Filtre glob | Exclusif avec `FILES` |
| `FORMAT_OPTIONS (…)` | Options du reader Spark | `header`, `inferSchema`, `mergeSchema`, `multiLine`, `delimiter`, `ignoreCorruptFiles`, `rowTag`, `singleVariantColumn`… |
| `COPY_OPTIONS (…)` | Options de chargement | `force` (défaut `false`), `mergeSchema` (défaut `false`) |
| `WITH (CREDENTIAL …)` | Credential pour accéder au chemin | Seulement si le chemin **n'est pas** couvert par une external location ; temporaire possible : `AWS_ACCESS_KEY`, `AWS_SECRET_KEY`, `AWS_SESSION_TOKEN`, `AZURE_SAS_TOKEN` |
| `ENCRYPTION (…)` | Chiffrement S3 | `TYPE = 'AWS_SSE_C'`, `MASTER_KEY` |

### Glob (`PATTERN`)

| Motif | Correspond à |
|---|---|
| `?` | Un caractère |
| `*` | Zéro ou plusieurs caractères |
| `[abc]`, `[a-z]` | Un caractère de l'ensemble / de la plage |
| `[^a]` | Un caractère hors ensemble (`^` juste après `[`) |
| `{ab,cd}` | Une des chaînes ; `{ab,c{de,fh}}` → ab, cde, cfh |

## Idempotence : comment `COPY INTO` « se souvient »
- « *COPY INTO is retriable and idempotent — files in the source location that have already been loaded are skipped on subsequent runs.* »
- Ça vaut « *even if the files have been modified since they were loaded* » : la clé est le **fichier**, pas son contenu. Un fichier corrigé ré-uploadé sous le même nom **n'est pas rechargé**.
- On peut donc **planifier** la même commande à l'infini : chaque run charge seulement les nouveaux fichiers.
- La doc ne détaille pas le mécanisme de suivi ; retenir que l'état est lié à la **table cible** (une nouvelle table cible = tout se recharge). `VACUUM` peut nettoyer les fichiers de métadonnées non référencés créés par `COPY INTO` (DBR 15.2+).
- Avec `FILES = (...)` aussi : « *If any data was already loaded from one of the files, the data isn't reloaded for that file.* »
- **Fichiers corrompus** ignorés avec `ignoreCorruptFiles = true` (DBR 11.3 LTS+) : ils ne sont **pas suivis**, donc rechargeables au run suivant une fois corrigés. Compteur : colonne `num_skipped_corrupt_files` du résultat et `numSkippedCorruptFiles` dans `DESCRIBE HISTORY`.

### `force = true`
```sql
COPY INTO main.bronze.sales
FROM 'abfss://raw@monstockage.dfs.core.windows.net/sales/'
FILEFORMAT = CSV
FILES = ('sales_2026_12_01.csv')                 -- cibler le fichier corrigé
FORMAT_OPTIONS ('header' = 'true')
COPY_OPTIONS ('force' = 'true');                 -- recharge malgré l'historique
```
- Désactive l'idempotence pour **cette** exécution : les fichiers sont chargés « *regardless of whether they've been loaded before* ».
- Conséquence : **doublons** possibles. Il faut nettoyer l'ancienne version (DELETE ciblé, `MERGE` en aval, colonne `_metadata.file_path` pour tracer l'origine).
- Toujours le combiner avec `FILES` ou `PATTERN` pour limiter la portée.

## Schéma : table sans schéma, `mergeSchema`, inférence
```sql
-- 1. Table vide sans colonnes (DBR 11.3 LTS+), réservée à COPY INTO jusqu'au premier chargement
CREATE TABLE IF NOT EXISTS main.bronze.orders;

-- 2. Chargement avec inférence et évolution
COPY INTO main.bronze.orders
FROM '/Volumes/main/raw/landing/orders/'
FILEFORMAT = JSON
FORMAT_OPTIONS ('mergeSchema' = 'true')   -- fusionne les schémas des fichiers SOURCE entre eux
COPY_OPTIONS  ('mergeSchema' = 'true');   -- fait évoluer le schéma de la table CIBLE
```

| Option | Où | Effet | Défaut |
|---|---|---|---|
| `mergeSchema` | `FORMAT_OPTIONS` | Le reader fusionne les schémas de **tous les fichiers** source (sinon il peut se baser sur un échantillon) | `false` |
| `mergeSchema` | `COPY_OPTIONS` | « *Whether to evolve the schema of the target Delta table based on the input schema* » : ajoute les nouvelles colonnes à la cible | `false` |
| `inferSchema` | `FORMAT_OPTIONS` (CSV) | Infère les types au lieu de tout lire en STRING | `false` (Spark) |
| `header` | `FORMAT_OPTIONS` (CSV) | Première ligne = noms de colonnes | `false` |

- Table sans schéma : tant que `COPY INTO` n'y a rien chargé, elle n'est pas utilisable ailleurs ; `INSERT INTO` et `MERGE INTO` n'y sont **pas supportés**.
- Sans `mergeSchema` dans `COPY_OPTIONS`, le schéma de la cible ne change pas : l'évolution de la cible ne se fait **que** via `COPY_OPTIONS`.
- Deletion vectors : si elles sont activées au niveau workspace, `COPY INTO` les active sur la cible (SQL warehouse ou DBR 14.0+) ; ces tables ne sont plus lisibles en DBR ≤ 11.3 LTS.

## Exemples de patterns courants
```sql
-- CSV sans header : cast et renommage des colonnes positionnelles _c0, _c1…
COPY INTO main.bronze.kv
FROM (SELECT _c0::bigint AS key, _c1::int AS index, _c2 AS text_data,
             'source_A' AS origin                                -- constante
      FROM '/Volumes/main/raw/landing/kv/')
FILEFORMAT = CSV
PATTERN = 'folder1/file_[a-g].csv';

-- CSV avec header, délimiteur pipe, inférence
COPY INTO main.bronze.pipe_data
FROM '/Volumes/main/raw/landing/pipe/'
FILEFORMAT = CSV
FORMAT_OPTIONS ('header' = 'true', 'delimiter' = '|', 'inferSchema' = 'true', 'mergeSchema' = 'true')
COPY_OPTIONS ('mergeSchema' = 'true');

-- Contrôle préalable sans écriture
COPY INTO main.bronze.pipe_data
FROM '/Volumes/main/raw/landing/pipe/'
FILEFORMAT = CSV
VALIDATE 15 ROWS
FORMAT_OPTIONS ('header' = 'true', 'delimiter' = '|');

-- Tout l'enregistrement JSON dans une colonne VARIANT
CREATE TABLE IF NOT EXISTS main.bronze.events_v (data VARIANT);
COPY INTO main.bronze.events_v
FROM '/Volumes/main/raw/landing/events/'
FILEFORMAT = JSON
FORMAT_OPTIONS ('singleVariantColumn' = 'data');

-- Ajout de la provenance
COPY INTO main.bronze.orders
FROM (SELECT *, _metadata.file_path AS src_file, _metadata.file_modification_time AS src_mtime
      FROM '/Volumes/main/raw/landing/orders/')
FILEFORMAT = JSON;
```
```python
# Depuis PySpark : COPY INTO reste du SQL
spark.sql("""
  COPY INTO main.bronze.orders
  FROM '/Volumes/main/raw/landing/orders/'
  FILEFORMAT = JSON
  COPY_OPTIONS ('mergeSchema' = 'true')
""").display()   # renvoie num_affected_rows, num_inserted_rows, num_skipped_corrupt_files…
```

## Accès et gouvernance (Unity Catalog)

| Besoin | Privilège |
|---|---|
| Lire la source (chemin cloud) | `READ FILES` sur l'**external location** (ou sur un storage credential nommé) |
| Lire la source (volume) | `READ VOLUME` sur le volume (+ `USE CATALOG` / `USE SCHEMA`) |
| Écrire si la cible est un chemin | `WRITE FILES` sur l'external location |
| Créer la table cible | `CREATE TABLE` sur le schéma (+ `USE CATALOG`, `USE SCHEMA`) |
| Écrire dans une table existante | `MODIFY` sur la table (règle générale UC) |

- Aucun credential inline nécessaire si le chemin est couvert par une external location sur laquelle on a les droits : c'est la pratique recommandée.
- Préalable : un admin configure l'accès aux données (storage credential + external location ou volume).

## Concurrence et performance
- Plusieurs `COPY INTO` concurrents sur la **même table** passent s'ils portent sur des **ensembles de fichiers distincts** ; sinon conflit de transaction possible.
- La concurrence n'est **pas** recommandée pour la performance : **une** commande sur plusieurs fichiers est plus efficace.
- Répertoires très volumineux : la doc renvoie vers Auto Loader. La découverte de `COPY INTO` liste le répertoire à chaque exécution.
- Seuil de la doc : fichiers « *in the order of thousands over time* » → `COPY INTO` ; « *millions or more over time* » → Auto Loader, qui demande moins d'opérations de découverte, découpe le travail en batches et gère mieux l'évolution du schéma. `COPY INTO` reste plus simple pour **recharger un sous-ensemble** de fichiers.

## Streaming tables : l'alternative recommandée
```sql
CREATE OR REFRESH STREAMING TABLE main.bronze.orders_st
SCHEDULE EVERY 1 HOUR
AS SELECT * FROM STREAM read_files('/Volumes/main/raw/landing/orders/', format => 'json');
```
- La doc `COPY INTO` recommande les streaming tables aux utilisateurs SQL pour « *a more scalable and robust file ingestion experience* ».
- `COPY INTO` est **interdit** sur une streaming table (commande non supportée).
- Détails dans la [fiche 04](04-ingestion-sql-read-files.md).

## Tableaux de comparaison / de décision
**`COPY INTO` vs Auto Loader vs streaming table**

| Critère | `COPY INTO` | Auto Loader (`cloudFiles`) | Streaming table + `STREAM read_files` |
|---|---|---|---|
| Langage | SQL (ou `spark.sql`) | Python / Scala (SQL dans les pipelines) | SQL |
| Volume visé | **Milliers** de fichiers dans le temps | **Millions / milliards** | Millions (Auto Loader dessous) |
| Découverte | Liste le répertoire à chaque run | Listing incrémental ou file events / notifications | Idem Auto Loader |
| État | Lié à la table cible | Checkpoint (RocksDB) | Géré par le pipeline |
| Évolution du schéma | `mergeSchema` (manuel) | Modes `addNewColumns`, `rescue`, `failOnNewColumns`, `none` | Modes Auto Loader |
| `_rescued_data` | Non par défaut | Oui (schéma inféré) | Oui par défaut |
| Recharger un fichier précis | **Facile** (`FILES` + `force`) | Difficile (nouveau checkpoint ou `allowOverwrites`) | `REFRESH … FULL` (tout) |
| Exécution | N'importe quel compute SQL/Spark | Stream (`availableNow` ou continu) | Pipeline serverless géré |

**`FORMAT_OPTIONS` vs `COPY_OPTIONS`**

| Je veux… | Clause |
|---|---|
| Lire un header CSV, inférer les types, gérer le multi-ligne, un délimiteur | `FORMAT_OPTIONS` |
| Fusionner les schémas de fichiers source hétérogènes | `FORMAT_OPTIONS ('mergeSchema'='true')` |
| Ajouter les nouvelles colonnes à la table cible | `COPY_OPTIONS ('mergeSchema'='true')` |
| Recharger des fichiers déjà chargés | `COPY_OPTIONS ('force'='true')` |
| Ignorer les fichiers corrompus | `FORMAT_OPTIONS ('ignoreCorruptFiles'='true')` |

## Pièges d'examen
- Croire que `COPY INTO` recharge tout à chaque run : il est **idempotent**.
- Croire qu'un fichier **modifié** est rechargé : non, il faut `force = true`.
- Mettre `mergeSchema` uniquement dans `FORMAT_OPTIONS` pour faire évoluer la table : c'est `COPY_OPTIONS`.
- Mettre `force` dans `FORMAT_OPTIONS` : c'est une option de `COPY_OPTIONS`.
- Combiner `FILES` et `PATTERN`, ou lister plus de 1 000 fichiers dans `FILES`.
- Utiliser `GROUP BY` dans le `SELECT` de la clause `FROM`.
- Croire que `VALIDATE` charge les lignes valides : il **n'écrit rien**.
- Utiliser `BY POSITION` sur du JSON ou un CSV avec header.
- Pointer `COPY INTO` vers une URL d'API REST : il lit des **chemins de stockage**.
- Choisir `COPY INTO` pour des millions de fichiers avec un schéma qui évolue souvent : Auto Loader.
- `INSERT INTO` dans une table vide sans schéma créée pour `COPY INTO` : non supporté.
- Croire que `REFRESH TABLE` réinitialise l'état de chargement : il invalide seulement un cache.

## Questions flash
1. Un fichier déjà chargé est ré-uploadé corrigé, même nom. Que fait le `COPY INTO` suivant ?
<details><summary>Réponse</summary>

Rien : il est ignoré, même modifié. Il faut `FILES = ('…')` + `COPY_OPTIONS ('force' = 'true')`.
</details>

2. Quelle clause fait évoluer le schéma de la table cible ?
<details><summary>Réponse</summary>

`COPY_OPTIONS ('mergeSchema' = 'true')`. Dans `FORMAT_OPTIONS`, `mergeSchema` fusionne seulement les schémas des fichiers source.
</details>

3. Combien de fichiers au maximum dans `FILES` ?
<details><summary>Réponse</summary>

1 000, et `FILES` est exclusif avec `PATTERN`.
</details>

4. Que fait `VALIDATE 10 ROWS` ?
<details><summary>Réponse</summary>

Valide parsing, schéma et contraintes sur 10 lignes sans rien écrire (DBR 10.4 LTS+).
</details>

5. Depuis quelle version peut-on créer une table cible sans colonnes ?
<details><summary>Réponse</summary>

DBR 11.3 LTS : `CREATE TABLE IF NOT EXISTS t;` puis `COPY INTO` avec `mergeSchema`.
</details>

6. Quel privilège UC faut-il sur l'external location source ?
<details><summary>Réponse</summary>

`READ FILES` (ou `READ VOLUME` si la source est un volume), plus `CREATE TABLE` sur le schéma cible.
</details>

7. Milliers ou millions de fichiers : quel outil ?
<details><summary>Réponse</summary>

Milliers → `COPY INTO` ; millions → Auto Loader.
</details>

8. Quelle alternative Databricks recommande-t-elle pour les utilisateurs SQL ?
<details><summary>Réponse</summary>

Une streaming table avec `STREAM read_files`.
</details>

9. `BY POSITION` est supporté pour quel format ?
<details><summary>Réponse</summary>

Seulement le CSV sans header.
</details>

10. Un fichier corrompu ignoré via `ignoreCorruptFiles` sera-t-il rechargé plus tard ?
<details><summary>Réponse</summary>

Oui s'il est corrigé : les fichiers corrompus ne sont pas suivis par `COPY INTO`.
</details>

## Points non confirmés
- Le sort exact d'une colonne présente dans les fichiers source mais absente de la table cible, sans `mergeSchema` (erreur ou colonne ignorée), n'est pas décrit sur la page de référence `COPY INTO`. Seule règle ferme : sans `COPY_OPTIONS ('mergeSchema' = 'true')`, le schéma de la cible n'évolue pas.

## Sources
- https://docs.databricks.com/aws/en/sql/language-manual/delta-copy-into — syntaxe, clauses, `force`, `mergeSchema`, `FILES` (1 000), `VALIDATE`, glob, accès, concurrence
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/copy-into/ — idempotence, table sans schéma (DBR 11.3), recommandation streaming tables, deletion vectors, `VACUUM`
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/copy-into/examples — patterns (`FILES`, `PATTERN`, `SELECT`, CSV, `ignoreCorruptFiles`)
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/ — milliers (`COPY INTO`) vs millions (Auto Loader)
- https://docs.databricks.com/aws/en/query/formats/xml — `COPY INTO … FILEFORMAT = XML` avec `rowTag`
- https://docs.databricks.com/aws/en/ingestion/variant — `COPY INTO` avec `singleVariantColumn`
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-streaming-table — `COPY INTO` non supporté sur une streaming table
