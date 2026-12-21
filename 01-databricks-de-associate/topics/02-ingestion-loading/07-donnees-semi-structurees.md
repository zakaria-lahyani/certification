# Données semi-structurées et non structurées — Databricks DE Associate
> Fiche détaillée du sujet « Semi-structuré » de la mind map de [02 — Ingestion](../02-ingestion-loading.md). Section(s) du guide officiel : **Section 2 — Data Ingestion and Loading (21 %)**, objectif « ingérer des données semi-structurées (JSON imbriqué) dans des tables Delta » ; recoupe la Section 3 (`explode`, aplatissement).

## L'essentiel en 5 lignes
- JSON stocké en **STRING** : syntaxe **`:`** (`raw:a.b[0]`, `raw:items[*].sku`) qui renvoie des **STRING**, cast avec `::` ; `from_json(col, schéma)` pour obtenir des **STRUCT/ARRAY typés**, `schema_of_json` pour générer le DDL.
- `explode` = **une ligne par élément** d'un tableau (lignes avec tableau NULL/vide perdues) ; `explode_outer` les garde ; `posexplode` ajoute la position.
- **VARIANT** (ingestion DBR 15.3+, type 15.4 LTS+) : `parse_json` (erreur si invalide) / `try_parse_json` (NULL), `variant_get`, `:` sensible à la casse, 16 Mo max par enregistrement, pas de clé de clustering/partition/Z-order.
- Ingestion en VARIANT : `singleVariantColumn` (Auto Loader, `COPY INTO`, `read_files`) ou `schemaHints 'col VARIANT'` ; pas de `rescuedDataColumn`, un enregistrement mal formé ne peut pas être encodé.
- Non structuré : **`binaryFile`** → une ligne par fichier (`path`, `modificationTime`, `length`, `content`) ; XML natif (DBR 14.3+) avec `rowTag` obligatoire.

## Lire du JSON : options du reader
| Option | Défaut | Effet |
|---|---|---|
| `multiLine` | `false` | `true` si un objet s'étend sur plusieurs lignes ou si le fichier est un **tableau JSON** ; sinon on attend du **JSON Lines** (un objet par ligne) |
| `mode` | `PERMISSIVE` | `PERMISSIVE` (lignes corrompues → NULL + colonne de corruption), `DROPMALFORMED`, `FAILFAST` |
| `columnNameOfCorruptRecord` | `_corrupt_record` | Colonne qui reçoit la ligne brute corrompue (mode PERMISSIVE) |
| `badRecordsPath` | aucun | Dossier où écrire les enregistrements mal formés |
| `rescuedDataColumn` | aucun (auto avec Auto Loader inféré / `read_files`) | Valeurs non conformes au schéma |
| `singleVariantColumn` | aucun | Tout l'enregistrement dans une colonne VARIANT |

- Avec `spark.read.json` / `read_files`, les types sont inférés ; avec **Auto Loader** sans `inferColumnTypes`, tout est STRING (structs imbriqués compris).
- Les structs imbriqués inférés deviennent des `STRUCT<…>` et les tableaux des `ARRAY<…>`.

## Requêter du JSON stocké en STRING : la syntaxe `:`
```sql
SELECT raw:customer.address.city           AS city,       -- STRING
       raw:customer['address']['zip']      AS zip,        -- crochets : sensible à la casse
       raw:`zip code`                      AS zip2,       -- backticks pour espaces / caractères spéciaux
       raw:items[0].sku                    AS first_sku,  -- index à partir de 0
       raw:items[*].qty                    AS all_qty,    -- tous les éléments (renvoie un tableau JSON en STRING)
       raw:amount::double                  AS amount,     -- cast vers un type simple
       from_json(raw:items, 'array<struct<sku:string,qty:int>>') AS items_typed
FROM main.bronze.events;
```
| Règle | Détail vérifié |
|---|---|
| Résultat | Toujours des **STRING** (sauf cast `::` ou `from_json`) |
| Casse | Notation pointée et backticks : **insensible** à la casse ; **entre crochets** : sensible (`raw:OWNER` trouve `owner`, `raw:['OWNER']` → NULL) |
| Ambiguïté | Un même enregistrement avec `"foo"` et `"Foo"` + chemin insensible → **erreur** |
| Tableaux | Index base 0 ; `[*]` extrait un sous-champ de tous les éléments ; `[*]` **non supporté** sur une colonne `ARRAY` native ni sur VARIANT (`INVALID_USAGE_OF_STAR_OR_REGEX`) |
| NULL | Un `null` JSON donne un vrai **NULL SQL** (pas la chaîne `'null'`) |
| Performance | La doc recommande d'**extraire les colonnes imbriquées avec les bons types** pour la performance en lecture |

## `from_json`, `schema_of_json`, `to_json` et compagnie
```sql
SELECT schema_of_json('{"id":1,"items":[{"sku":"A","qty":2}]}');
-- STRUCT<id: BIGINT, items: ARRAY<STRUCT<qty: BIGINT, sku: STRING>>>

SELECT from_json(raw, 'id INT, items ARRAY<STRUCT<sku STRING, qty INT>>') AS p FROM main.bronze.events;
SELECT from_json(raw, schema_of_json('{"id":1,"items":[{"sku":"A","qty":2}]}')) AS p FROM main.bronze.events;
SELECT to_json(named_struct('id', 1, 'tags', array('a','b')));   -- STRUCT/ARRAY/MAP → STRING JSON
SELECT get_json_object(raw, '$.customer.address.city') FROM main.bronze.events;   -- JSONPath, legacy
```
```python
from pyspark.sql import functions as F
schema = "id INT, customer STRUCT<name STRING, address STRUCT<city STRING>>, items ARRAY<STRUCT<sku STRING, qty INT>>"
parsed = (spark.table("main.bronze.events")
            .withColumn("p", F.from_json("raw", schema))         # schéma DDL ou StructType
            .select("p.*"))                                      # aplatit le 1er niveau
silver = (parsed
            .select("id", F.col("customer.address.city").alias("city"),
                    F.explode_outer("items").alias("item"))
            .select("id", "city", "item.sku", "item.qty"))

ddl = spark.range(1).select(F.schema_of_json(F.lit('{"a":1}'))).first()[0]   # schema_of_json attend une chaîne littérale
```
- `from_json` : une chaîne non conforme donne des champs **NULL** (mode PERMISSIVE par défaut) ; options possibles (ex. `map('mode','FAILFAST')`).
- `schema_of_json` prend un **exemple littéral**, pas une colonne entière : il sert à générer le DDL, pas à parser les données.
- Accès aux structs : `col.champ`, `col.*` pour éclater tous les champs, `col["champ"]` en PySpark.

## Tableaux imbriqués : `explode` et variantes
| Fonction | Résultat | Tableau NULL ou vide |
|---|---|---|
| `explode(arr)` | Une ligne par élément | Ligne **supprimée** |
| `explode_outer(arr)` | Une ligne par élément | Ligne gardée avec NULL |
| `posexplode(arr)` | Une ligne par élément + colonne `pos` (base 0) | Supprimée |
| `explode(map)` | Une ligne par entrée (`key`, `value`) | Supprimée |
| `inline(array<struct>)` | Une ligne par élément, **une colonne par champ** du struct | Supprimée |
| `flatten(array<array>)` | **Un seul tableau** (aucune ligne créée) | — |

```sql
-- Forme moderne (fonction table dans FROM, corrélée latéralement)
SELECT e.id, item.sku, item.qty
FROM main.silver.events_parsed e, LATERAL explode(e.items) AS t(item);

-- Forme Hive classique, toujours supportée
SELECT id, item.sku, item.qty
FROM main.silver.events_parsed LATERAL VIEW explode(items) t AS item;

-- inline : array<struct> → colonnes directement
SELECT id, sku, qty FROM main.silver.events_parsed LATERAL VIEW inline(items) t AS sku, qty;
```
- Deux `explode` dans le même `SELECT` : interdit ; enchaîner des `LATERAL VIEW` (produit cartésien des éléments).
- `explode` multiplie les lignes : agréger ou dédoublonner ensuite selon le grain voulu.

## VARIANT
### Créer et ingérer
```sql
CREATE TABLE main.bronze.events_v (id BIGINT, data VARIANT);

INSERT INTO main.bronze.events_v
SELECT raw:id::bigint, parse_json(raw) FROM main.bronze.events;        -- erreur si JSON invalide

SELECT try_parse_json('{bad json');                                      -- NULL au lieu d'une erreur (DBR 15.3+)
SELECT from_xml(xml_string, 'variant') FROM src;                         -- XML → VARIANT
SELECT from_csv(csv_string, 'v variant', map('singleVariantColumn','v')).v FROM src;   -- CSV → VARIANT
```
```python
# Auto Loader : tout l'enregistrement dans une colonne VARIANT
(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "json")
   .option("singleVariantColumn", "data")
   .load("/Volumes/main/raw/landing/events/")
 .writeStream.option("checkpointLocation", "/Volumes/main/meta/al/events_v")
   .trigger(availableNow=True).toTable("main.bronze.events_v"))

# Ou seulement certaines colonnes en VARIANT
#   .option("cloudFiles.schemaHints", "payload VARIANT")   /   .schema("name STRING, address VARIANT")

# Kafka : value → VARIANT, robuste aux changements de schéma
from pyspark.sql.functions import col, parse_json
(spark.readStream.format("kafka").option("kafka.bootstrap.servers", "b1:9092").option("subscribe", "events").load()
   .select(col("key").cast("string"), parse_json(col("value").cast("string")).alias("v")))
```
| Format | VARIANT à l'ingestion |
|---|---|
| JSON | DBR **15.3+** |
| XML, CSV | DBR **16.4+** |

- Le type `VARIANT` est documenté pour **DBR 15.4 LTS+** ; Databricks recommande VARIANT plutôt que des chaînes JSON pour le semi-structuré.
- `singleVariantColumn` : **pas d'évolution de schéma** pendant l'ingestion et **pas de `rescuedDataColumn`** ; un enregistrement **mal formé** ne peut pas être encodé ; trop gros (> **16 Mo**) → capté dans la colonne de corruption en mode PERMISSIVE.
- `COPY INTO … FORMAT_OPTIONS ('singleVariantColumn' = 'data')` existe, mais la doc recommande Auto Loader quand c'est possible.

### Requêter
```sql
SELECT data:customer.address.city::string              AS city,       -- : sur VARIANT, sensible à la casse
       data:items[0].sku::string                       AS first_sku,
       variant_get(data, '$.amount', 'decimal(10,2)')  AS amount,     -- erreur si cast impossible
       try_variant_get(data, '$.amount', 'int')        AS amount_i,   -- NULL si cast impossible
       schema_of_variant(data)                         AS sch,
       is_variant_null(data:discount)                  AS discount_is_json_null
FROM main.bronze.events_v;

SELECT schema_of_variant_agg(data) FROM main.bronze.events_v;          -- schéma fusionné de toutes les lignes

SELECT id, e.pos, e.key, e.value
FROM main.bronze.events_v, LATERAL variant_explode(data:items) AS e;   -- tableaux et objets → lignes
```
| Règle | Détail vérifié |
|---|---|
| Casse | Noms de champs **toujours sensibles à la casse** (≠ syntaxe `:` sur STRING) |
| Échappement | `['champ']` échappe tout caractère spécial ; backticks pour espaces/deux-points, pas pour points ni crochets |
| Chemin absent | NULL de type VARIANT |
| NULL | `is_variant_null` distingue un `null` JSON explicite d'un NULL SQL |
| Conflits de types | `schema_of_variant(_agg)` retombe sur `VARIANT` (pas STRING) |
| `variant_explode` | Fonction table, dans le `FROM` avec `LATERAL` |
| Limites | Pas de clé de clustering, partition ou Z-order ; pas de comparaison, `GROUP BY`, `ORDER BY`, opérations ensemblistes → extraire les champs fréquents en colonnes typées |

## XML
```python
df = (spark.read.format("xml").option("rowTag", "book").load("/Volumes/main/raw/landing/books/"))
```
```sql
SELECT * FROM read_files('/Volumes/main/raw/landing/books/', format => 'xml', rowTag => 'book');
SELECT from_xml(xml_col, schema_of_xml('<book id="1"><title>T</title></book>')) FROM src;
```
- Natif depuis **DBR 14.3**, sans JAR externe ; fonctionne avec Auto Loader, `read_files`, `COPY INTO`.
- **`rowTag` obligatoire** (élément qui devient une ligne). Les attributs sont préfixés par `_` (ex. `_id`) et le texte d'un élément qui a aussi des attributs va dans `_VALUE` (valeurs par défaut de `attributePrefix` et `valueTag`, visibles dans les exemples de la doc).
- `rowValidationXSDPath` : valide chaque ligne contre un XSD (lignes invalides = corrompues), sans changer le schéma.
- Auto Loader : XML inféré en STRING sauf `cloudFiles.inferColumnTypes = true` ; nouvelles colonnes → `UnknownFieldException` comme pour JSON.

## CSV
| Option | Défaut | Effet |
|---|---|---|
| `header` | `false` | Première ligne = noms (sinon `_c0`, `_c1`…) |
| `sep` / `delimiter` | `,` | Séparateur |
| `inferSchema` | `false` (Spark) | Types inférés (sinon STRING) |
| `multiLine` | `false` | Champs entre guillemets contenant des retours à la ligne |
| `quote`, `escape` | `"`, `\` (Spark) | Guillemets et échappement |
| `mode`, `badRecordsPath`, `columnNameOfCorruptRecord` | `PERMISSIVE`, aucun, `_corrupt_record` | Gestion des lignes corrompues |

- `read_files` / Auto Loader en CSV sans schéma supposent un header ; `COPY INTO … BY POSITION` n'existe que pour le CSV sans header.

## Non structuré : `binaryFile`
```python
pdfs = (spark.read.format("binaryFile")
          .option("pathGlobFilter", "*.pdf")          # filtre sur le nom en gardant la découverte de partitions
          .option("recursiveFileLookup", "true")      # descend dans tous les sous-dossiers, ignore les partitions
          .load("/Volumes/main/raw/landing/contracts/"))
pdfs.select("path", "modificationTime", "length").display()
pdfs.write.saveAsTable("main.bronze.contracts_bin")   # la doc recommande d'enregistrer en Delta pour relire plus vite
```
```sql
SELECT path, length FROM read_files('/Volumes/main/raw/landing/contracts/', format => 'binaryFile');
COPY INTO main.bronze.contracts_bin FROM '/Volumes/main/raw/landing/contracts/' FILEFORMAT = BINARYFILE;
```
- Schéma fixe : `path` (STRING), `modificationTime` (TIMESTAMP), `length` (LONG), `content` (BINARY), + colonnes de partition.
- Aperçu d'images automatique si tous les fichiers ont une extension image (`bmp`, `gif`, `jpeg`, `png`), ou forcé par `mimeType = "image/*"`.
- Auto Loader : `cloudFiles.format = "binaryFile"` ; connecteurs managés SharePoint / Google Drive = même résultat (une ligne par fichier) avec la synchro gérée.
- Étape suivante typique (RAG) : `ai_parse_document(content)` pour extraire le texte.

## Tableaux de comparaison / de décision
**STRING JSON vs STRUCT vs VARIANT**

| Critère | STRING + `:` | STRUCT/ARRAY (`from_json`) | VARIANT |
|---|---|---|---|
| Schéma | Aucun | Fixe, à déclarer | Auto-descriptif |
| Évolution de la source | Tolérée | Nouveau champ ignoré (hors schéma) | Tolérée |
| Typage des valeurs | STRING (cast `::`) | Typé | Typé à l'extraction (`::`, `variant_get`) |
| Performance | Re-parse à chaque requête | Meilleure (colonnes typées) | Bonne (binaire), moins qu'une colonne typée |
| Casse des champs | Insensible (sauf crochets) | Selon le schéma | **Sensible** |
| `[*]` | Oui | Non (`ARRAY`) | Non (`variant_explode`) |
| Usage | Exploration, bronze legacy | **Silver** | Bronze robuste aux changements |

**Quelle fonction ?**

| Besoin | Fonction |
|---|---|
| Une ligne par élément d'un tableau | `explode` (`explode_outer` pour garder les vides) |
| Position de l'élément | `posexplode` |
| Tableau de structs → colonnes | `inline` |
| Tableau de tableaux → un tableau | `flatten` |
| DDL à partir d'un exemple JSON | `schema_of_json` |
| STRING → STRUCT typé | `from_json` |
| STRING → VARIANT | `parse_json` / `try_parse_json` |
| Champ de VARIANT typé sans erreur | `try_variant_get` |
| Struct → JSON | `to_json` |

## Pièges d'examen
- Croire que `raw:a.b` renvoie un type natif : c'est une **STRING** (caster avec `::`).
- Utiliser `raw:items.sku` pour obtenir une ligne par élément : il faut `from_json` + `explode`.
- Croire que `schema_of_json(raw)` parse les données : il renvoie seulement un DDL, à partir d'un littéral.
- Confondre `explode` (lignes) et `flatten` (tableau de tableaux → tableau).
- Utiliser `explode` et perdre les lignes au tableau vide : `explode_outer`.
- Oublier `multiLine = true` pour un fichier contenant un tableau JSON.
- Supposer que `:` sur VARIANT est insensible à la casse comme sur STRING.
- Clustering ou `GROUP BY` sur une colonne VARIANT : interdit ; extraire en colonne typée.
- Attendre une `_rescued_data` avec `singleVariantColumn` : elle n'existe pas dans ce mode.
- `parse_json` sur des données sales : erreur ; `try_parse_json` renvoie NULL.
- Oublier `rowTag` en XML.
- Utiliser `[*]` sur une colonne `ARRAY` ou VARIANT.

## Questions flash
1. Quel type renvoie `raw:customer.city` sur une colonne STRING ?
<details><summary>Réponse</summary>

STRING ; caster avec `::` ou utiliser `from_json` pour un type complexe.
</details>

2. La syntaxe `:` est-elle sensible à la casse ?
<details><summary>Réponse</summary>

Sur STRING : non en notation pointée, oui entre crochets. Sur VARIANT : toujours sensible.
</details>

3. Différence entre `explode` et `explode_outer` ?
<details><summary>Réponse</summary>

`explode` supprime les lignes dont le tableau est NULL ou vide ; `explode_outer` les garde avec NULL.
</details>

4. Que renvoie `schema_of_json('{"a":1}')` ?
<details><summary>Réponse</summary>

Le DDL inféré (`STRUCT<a: BIGINT>`), utilisable comme schéma de `from_json`.
</details>

5. Différence entre `parse_json` et `try_parse_json` ?
<details><summary>Réponse</summary>

`parse_json` échoue sur un JSON invalide ; `try_parse_json` renvoie NULL.
</details>

6. Taille maximale d'un enregistrement VARIANT à l'ingestion ?
<details><summary>Réponse</summary>

16 Mo.
</details>

7. Peut-on utiliser une colonne VARIANT comme clé de liquid clustering ?
<details><summary>Réponse</summary>

Non (ni partition, ni Z-order, ni comparaison, `GROUP BY`, `ORDER BY`).
</details>

8. Schéma produit par `binaryFile` ?
<details><summary>Réponse</summary>

`path`, `modificationTime`, `length`, `content` (+ colonnes de partition).
</details>

9. Option obligatoire pour lire du XML ?
<details><summary>Réponse</summary>

`rowTag` (DBR 14.3+ pour le support natif).
</details>

10. Comment ingérer tout un JSON en VARIANT avec Auto Loader ?
<details><summary>Réponse</summary>

`.option("singleVariantColumn", "data")` (JSON DBR 15.3+), sans `rescuedDataColumn`.
</details>

## Sources
- https://docs.databricks.com/aws/en/semi-structured/json — syntaxe `:`, casse, `[*]`, `::`, `from_json`, NULL
- https://docs.databricks.com/aws/en/semi-structured/variant — requêtes VARIANT, `variant_get`, `schema_of_variant(_agg)`, `variant_explode`, `is_variant_null`, limites
- https://docs.databricks.com/aws/en/ingestion/variant — ingestion en VARIANT (versions, `singleVariantColumn`, 16 Mo, Kafka, `COPY INTO`)
- https://docs.databricks.com/aws/en/sql/language-manual/functions/try_parse_json — `try_parse_json` vs `parse_json`
- https://docs.databricks.com/aws/en/query/formats/xml — XML natif, `rowTag`, `from_xml`, `schema_of_xml`, XSD
- https://docs.databricks.com/aws/en/query/formats/binary — `binaryFile`, schéma, `pathGlobFilter`, `recursiveFileLookup`, images
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/options — options JSON/CSV/XML et défauts
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema — inférence en STRING, rescued data
