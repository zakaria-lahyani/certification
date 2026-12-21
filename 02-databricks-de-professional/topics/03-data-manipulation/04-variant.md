# Le type VARIANT (données semi-structurées) — Databricks DE Professional
> Fiche détaillée du sujet « VARIANT » de la mind map de [03 — Data Manipulation](../03-data-manipulation.md). Section(s) du guide officiel : **Section 3 — Data Manipulation** (« Develop a model and query semi-structured data using the VARIANT data type and related functions (e.g., parse_json, variant_get) »).

## L'essentiel en 5 lignes
- `VARIANT` = JSON stocké en **binaire encodé**, sans schéma déclaré ; type et fonctions SQL en DBR **15.3+**, tables Delta avec variant en DBR **15.4 LTS+** (table feature `variantType`, upgrade de protocole) ; Iceberg **v3** seulement.
- Créer : `parse_json` (lève `MALFORMED_RECORD_IN_PARSING`) ou **`try_parse_json`** (renvoie `NULL`) ; Auto Loader `singleVariantColumn` (JSON 15.3+, CSV/XML 16.4+).
- Lire : `payload:a.b[0]::type`, `variant_get(v, '$.a.b', 'type')` ; chemins **sensibles à la casse** ; chemin absent → `NULL`, mauvais type → **`INVALID_VARIANT_CAST`** (sauf `try_variant_get` / `try_cast`).
- Interdits sur un `VARIANT` : **`GROUP BY`, `ORDER BY`, `DISTINCT`, `UNION`/`INTERSECT`/`EXCEPT`, partition, clé de clustering / Z-order, colonne générée** ; pas de stats min/max ; `[*]` non supporté. Valeur max **128 Mio** (16 Mio en DBR ≤ 17.1).
- **Shredding** (DBR **17.3+**) : champs fréquents stockés en colonnes Parquet ; auto sur `CREATE TABLE` (pas `CREATE OR REPLACE` ni `ALTER`) ; existant via `REORG TABLE t APPLY (SHRED VARIANT)` ; stats / data skipping : DBR **18.1+** recommandé.

## Pourquoi VARIANT
| Option | Stockage | Schéma | Lecture d'un champ | Quand |
|---|---|---|---|---|
| `STRING` + `:` / `from_json` / regex | Texte | Re-parsé à chaque requête | Lente | Archivage brut uniquement |
| `STRUCT` déclaré | Colonnaire | Figé, à faire évoluer | Rapide, stats min/max | Schéma stable et connu |
| **`VARIANT`** | Binaire encodé (+ shredding) | **Flexible**, aucune déclaration | Rapide | Formes changeantes, JSON imbriqué, bronze / silver |

- Recommandation Databricks : **`VARIANT` plutôt que des chaînes JSON** pour le semi-structuré. C'est la réponse de la question officielle d'exemple (JSON de formes variables, stockage efficace, extraction rapide, pas de schéma fixe → `parse_json` + `variant_get` / `:`).
- Contient objets, tableaux et scalaires. `STRUCT` / `MAP` → objet variant via `to_variant_object(...)` (clés de `MAP` en `STRING`) ; `CAST(123.456 AS VARIANT)` pour un scalaire.
- Modèle cible typique : **bronze** `id, ingest_ts, payload VARIANT` ; **silver** = colonnes typées pour les champs filtrés / joints + `VARIANT` résiduel pour le reste ; **gold** sans variant.

```sql
CREATE TABLE main.bronze.events (id BIGINT, ingest_ts TIMESTAMP, payload VARIANT);   -- active variantType
ALTER TABLE main.bronze.legacy SET TBLPROPERTIES ('delta.feature.variantType' = 'supported');  -- table existante
```
- L'activation **upgrade le protocole d'écriture** de la table : des clients Delta externes anciens peuvent ne plus la lire / écrire.

## try_parse_json
### parse_json vs try_parse_json
```sql
SELECT parse_json('{"key": 123, "data": [4, 5, "str"]}');   -- {"data":[4,5,"str"],"key":123}
SELECT parse_json('{ bad }');                               -- erreur MALFORMED_RECORD_IN_PARSING
SELECT try_parse_json('{ bad }');                           -- NULL

CREATE TABLE main.bronze.events_v AS
SELECT id, try_parse_json(raw) AS payload FROM main.bronze.raw_events;
```
- `parse_json` échoue aussi sur une valeur **au-delà de la limite de taille** ; `try_parse_json` renvoie `NULL` dans tous ces cas.
- En pipeline : `try_parse_json` + expectation `payload IS NOT NULL` (drop ou quarantaine) au lieu d'un `parse_json` qui ferait échouer tout le batch sur une seule ligne sale (voir [06 — Expectations](06-expectations.md)). Pour garder la ligne brute fautive : conserver aussi la colonne `raw`.
- PySpark (Spark 4 / DBR récents) : `F.parse_json("raw")`, `F.try_parse_json("raw")`.

### Ingestion directe (angle ingestion résumé)
Le détail des formats et d'Auto Loader est dans [01 — Formats](../02-ingestion-acquisition/01-formats.md). L'essentiel pour la manipulation :
```python
(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "json")
   .option("singleVariantColumn", "payload")              # tout l'enregistrement dans une colonne VARIANT
   .load("/Volumes/main/raw/events")
   .writeStream.option("checkpointLocation", ckpt).toTable("main.bronze.events_raw"))

# Variante : un seul champ en VARIANT, le reste inféré
.option("cloudFiles.schemaHints", "address VARIANT")
```
```sql
COPY INTO main.bronze.events_raw FROM '/Volumes/main/raw/events'
FILEFORMAT = JSON FORMAT_OPTIONS ('singleVariantColumn' = 'payload');
```
| Règle `singleVariantColumn` | Valeur |
|---|---|
| Formats / versions | JSON DBR 15.3+ ; CSV et XML DBR 16.4+ |
| Table cible | Doit exister avec la colonne `VARIANT` (exemples de la doc) |
| Évolution de schéma | Aucune (une seule colonne) |
| `rescuedDataColumn` | **Non supporté** |
| Enregistrement malformé ou > 16 Mo | Traité comme corrompu → `corruptRecordColumn` en mode `PERMISSIVE` |
| Recommandation | Auto Loader plutôt que `COPY INTO` |
- Kafka : `parse_json(CAST(value AS STRING))`. CSV / XML vers une colonne existante : `from_csv`, `from_xml`.

## chemin sensible casse
### Syntaxe des chemins
| Syntaxe | Rôle |
|---|---|
| `payload:user` | Champ de premier niveau (`:`) |
| `payload:user.id` ou `payload:user['id']` | Sous-champ |
| `payload:items[0]` | Élément de tableau, **base 0** (hors bornes → `NULL`) |
| `payload:['zip code']`, `payload:['a.b']` | Nom avec espace, point, `:` ou crochets (forme recommandée) |
| `` payload:`zip code` `` | Backticks : gèrent espaces et `:`, **pas** les points ni crochets (→ `NULL`) |
| `payload:user.id::bigint` | Cast (`::` = `CAST`) ; vers `STRUCT` / `ARRAY` aussi |
| `variant_get(payload, '$.user.id', 'bigint')` | Chemin JSONPath + type (littéraux `STRING`) |

### Règles de casse et de NULL
| | Colonne JSON `STRING` | Colonne `VARIANT` |
|---|---|---|
| `col:Owner` vs `col:owner` | **Insensible** à la casse | **Sensible** à la casse |
| `col:['OWNER']` (crochets) | Sensible | Sensible |
| `[*]` | Supporté (`raw:store.book[*].isbn`) | **Non supporté** |
| Type du résultat de `:` | `STRING` | `VARIANT` |
| Valeur JSON `null` | `NULL` SQL | `null` **variant** : `IS NULL` = `false` |
| Chemin absent | `NULL` | `NULL` |

```sql
-- payload = {"customer": {"Id": 42, "coupon": null}}
SELECT payload:customer.Id::int        AS ok,          -- 42
       payload:customer.id::int        AS wrong_case,  -- NULL silencieux
       payload:Customer.Id::int        AS wrong_case2, -- NULL
       payload:customer.coupon IS NULL AS sql_null,    -- false
       is_variant_null(payload:customer.coupon) AS json_null,   -- true
       payload:customer.coupon::string AS coupon_str   -- NULL SQL après cast
FROM t;
```
- Une faute de casse ne lève **aucune erreur** : c'est un `NULL` silencieux, d'où l'intérêt d'une expectation sur les champs obligatoires extraits.
- `is_variant_null(v)` (DBR 15.3+) est vrai **seulement** pour un `null` JSON encodé ; pour un `NULL` SQL, utiliser `IS NULL`.
- Remplacer `[*]` : `variant_explode` (section suivante) ou cast du tableau : `CAST(payload:items AS ARRAY<STRUCT<sku STRING, qty INT>>)` puis `transform(...)`.

## try_variant_get
### Extraction et cast
| Fonction | Chemin absent | Valeur présente mais non convertible |
|---|---|---|
| `payload:a::int` / `CAST` | `NULL` | Erreur `INVALID_VARIANT_CAST` |
| `variant_get(payload, '$.a', 'int')` | `NULL` | Erreur `INVALID_VARIANT_CAST` |
| `try_variant_get(payload, '$.a', 'int')` | `NULL` | **`NULL`** |
| `try_cast(payload:a AS INT)` | `NULL` | **`NULL`** |

```sql
SELECT variant_get(parse_json('{"key": 123, "data": [4, {"a": "hello"}, "str"]}'), '$.data[1].a', 'string');  -- hello
SELECT variant_get(parse_json('{"key": 123}'), '$.missing', 'int');           -- NULL
SELECT variant_get(parse_json('{"key": 123}'), '$.key', 'array<int>');        -- INVALID_VARIANT_CAST
SELECT try_variant_get(parse_json('{"key": 123}'), '$.key', 'array<int>');    -- NULL
```
```python
from pyspark.sql import functions as F
df.select(F.variant_get("payload", "$.user.id", "bigint").alias("user_id"),
          F.try_variant_get("payload", "$.amount", "decimal(10,2)").alias("amount"),
          F.variant_get("payload", "$['zip.code']", "string").alias("zip"))
```
- Choix en production : `variant_get` / `::` quand une valeur mal typée doit **arrêter** le traitement ; `try_*` + expectation (`amount IS NOT NULL`) quand elle doit être **mesurée et isolée**.
- `try_variant_get` masque aussi les vraies erreurs de données : compter les `NULL` produits (expectation warn) pour ne pas perdre l'information.

### Découvrir le schéma
```sql
SELECT schema_of_variant(payload) FROM bronze.events LIMIT 1;    -- schéma d'une valeur
SELECT schema_of_variant_agg(payload) FROM bronze.events;        -- union sur toutes les lignes
-- ex. OBJECT<amount: DECIMAL(4,2), items: ARRAY<OBJECT<qty: BIGINT, sku: STRING>>, type: STRING, user: OBJECT<...>>
```
- Types conflictuels sans type commun → `VARIANT` (et non `STRING` comme pour l'inférence JSON classique). Utile pour **écrire le `CAST` vers `STRUCT`** d'une table silver.

## variant_explode LATERAL
```sql
SELECT e.id, x.pos, x.key, x.value:sku::string AS sku, x.value:qty::int AS qty
FROM bronze.events e,
     LATERAL variant_explode(e.payload:items) AS x;        -- tableau : key = NULL

SELECT e.id, x.key AS attr, x.value::string AS val
FROM bronze.events e,
     LATERAL variant_explode_outer(e.payload:attributes) AS x;   -- objet : key = nom du champ
```
- `variant_explode(input)` (DBR 15.3+) est une **fonction table** (TVF) : elle va dans le `FROM`, avec `LATERAL` pour référencer une colonne d'une table précédente.
- Colonnes : `pos INT`, `key STRING` (**toujours `NULL` pour un tableau**), `value VARIANT`.
- Entrée `NULL`, scalaire, tableau ou objet **vide** → **aucune ligne** (la ligne parent disparaît de la jointure latérale) ; `variant_explode_outer` renvoie alors **une ligne de `NULL`**.
- Explosions imbriquées : enchaîner deux `LATERAL variant_explode(...)`.
- PySpark : `spark.tvf.variant_explode(...)`, et jointure latérale avec `.outer()` pour un champ imbriqué.

## pas de GROUP BY
### Restrictions
| Interdit sur une colonne `VARIANT` | Contournement |
|---|---|
| `GROUP BY`, `ORDER BY`, `DISTINCT` | Caster : `GROUP BY payload:country::string` |
| `UNION`, `INTERSECT`, `EXCEPT` (y compris `UNION` dédoublonnant) | Caster ou `UNION ALL` de colonnes typées |
| Comparaisons (`=`, `<`) entre variants | Comparer des valeurs castées |
| `PARTITIONED BY`, `CLUSTER BY`, `ZORDER BY` sur la colonne | Colonne typée extraite en silver |
| Colonne générée de type `VARIANT` | — |
| Stats `minValues` / `maxValues` | Shredding + DBR 18.1+, ou colonne typée |

```sql
SELECT payload:device.os, count(*) FROM silver.events GROUP BY payload:device.os;          -- erreur
SELECT payload:device.os::string AS os, count(*) FROM silver.events GROUP BY ALL;          -- OK
```
- Pour clusteriser / partitionner sur un champ du variant : l'**extraire** en colonne typée dans la silver (`device_os STRING`) puis `CLUSTER BY (device_os)` (voir [02 — Liquid Clustering](../09-data-modeling/02-liquid-clustering.md)).
- Collecter un `VARIANT` côté driver en PySpark n'est pas possible directement : `to_json(v)` en SQL puis `json.loads` (cas documenté pour `ai_parse_document`) ; en Python, `VariantVal.toPython()` / `toJson()`.

### Limites de taille
| Contexte | Limite |
|---|---|
| Valeur variant (table) | **128 Mio** ; **16 Mio** en DBR ≤ 17.1 |
| Ingestion `singleVariantColumn` (doc d'ingestion) | 16 Mo, au-delà → enregistrement corrompu |

## shredding DBR 17.3
### Principe
- Le **variant shredding** stocke les champs fréquents d'un `VARIANT` comme des **colonnes Parquet séparées** : moins d'I/O pour lire un champ, meilleure compression ; le reste reste encodé en binaire.
- Lecture / écriture de tables shreddées : DBR **17.3+** ; collecte de stats et **data skipping** sur variant : DBR **18.1+** recommandé.

### Activation
| Cas | Shredding |
|---|---|
| `CREATE TABLE` avec ≥ 1 colonne `VARIANT` (DBR 17.3+) | **Automatique** |
| `CREATE OR REPLACE TABLE` | Non automatique |
| `ALTER TABLE ... ADD COLUMN v VARIANT` | Non automatique |
| Manuel | `ALTER TABLE t SET TBLPROPERTIES ('delta.enableVariantShredding' = 'true')` (Iceberg : `iceberg.enableVariantShredding`) |

```sql
REORG TABLE main.silver.events APPLY (SHRED VARIANT);          -- réécrit l'existant au format shreddé
ALTER TABLE main.silver.events SET TBLPROPERTIES ('delta.enableVariantShredding' = 'false');  -- stoppe pour les futures écritures
ALTER TABLE main.silver.events DROP FEATURE "variantShredding";  -- dé-shredde l'existant et passe la propriété à false
SHOW TBLPROPERTIES main.silver.events;                         -- vérifier delta.enableVariantShredding = true
```
- Activer la propriété ne touche que les **nouvelles écritures** ; l'historique demande `REORG ... APPLY (SHRED VARIANT)`.
- Limites : léger **surcoût à l'écriture** ; seuls les `VARIANT` de premier niveau et les `VARIANT` dans des **structs** sont shreddés, **pas ceux dans des tableaux ou des maps**.
- Le shredding **ne lève aucune restriction de type** (`GROUP BY` toujours interdit) : c'est une optimisation physique.
- Bonne pratique documentée : extraire en colonnes typées les champs très **filtrés / joints**, garder le `VARIANT` pour le reste ; le shredding améliore le reste sans le figer.

## Tableaux de comparaison / de décision
| Situation | Réponse |
|---|---|
| JSON de forme variable, extraction rapide sans schéma | `VARIANT` (`parse_json` / `try_parse_json`) |
| Source sale avec JSON invalide dans un pipeline | `try_parse_json` + expectation `IS NOT NULL` |
| Champ mal typé à tolérer | `try_variant_get` / `try_cast` |
| Champ mal typé qui doit bloquer | `variant_get` / `::` |
| Un élément de tableau | `payload:items[0]` |
| Tous les éléments | `LATERAL variant_explode(...)` ou cast `ARRAY<STRUCT>` + `transform` |
| Garder les lignes à tableau vide | `variant_explode_outer` |
| Grouper / trier / clusteriser sur un champ | Cast ou colonne typée en silver |
| Distinguer `"x": null` d'un champ absent | `is_variant_null(v:x)` vs `v:x IS NULL` |
| Accélérer les lectures d'une grosse table variant | Shredding (DBR 17.3+), `REORG` pour l'existant |
| Partage avec des clients Delta externes anciens | Attention à l'upgrade de protocole `variantType` |

## Pièges d'examen
- Garder le JSON en `STRING` + `regexp_extract`, ou figer un `STRUCT` pour des formes changeantes : la réponse attendue est `VARIANT`.
- `payload:UserId` pour un champ `userId` : `NULL` silencieux (casse) ; sur une colonne `STRING`, la même requête aurait marché.
- `payload:items[*].sku` sur un `VARIANT` : non supporté.
- `payload:coupon IS NULL` pour tester un `null` JSON : `false` → `is_variant_null`.
- `GROUP BY payload:country`, `DISTINCT payload`, `CLUSTER BY (payload)` : interdits → cast / colonne typée.
- `parse_json` dans un pipeline sur des données sales : une seule ligne invalide fait échouer le batch.
- Croire que `variant_get` renvoie `NULL` sur un mauvais type : il lève `INVALID_VARIANT_CAST` (seul `try_variant_get` renvoie `NULL`).
- Croire que le shredding réécrit l'existant ou qu'il s'active sur `CREATE OR REPLACE` : non.
- `singleVariantColumn` avec `rescuedDataColumn` ou évolution de schéma : non supportés.
- Oublier que `variant_explode` supprime la ligne parent quand le tableau est vide.

## Questions flash
1. Différence entre `parse_json` et `try_parse_json` sur un JSON invalide ?
<details><summary>Réponse</summary>

`parse_json` lève `MALFORMED_RECORD_IN_PARSING` ; `try_parse_json` renvoie `NULL`.
</details>

2. `payload:customer.id` quand le JSON contient `"Id"` ?
<details><summary>Réponse</summary>

`NULL` : les chemins `VARIANT` sont sensibles à la casse.
</details>

3. `variant_get(v, '$.a', 'int')` quand `a` vaut `"abc"` ? Et `try_variant_get` ?
<details><summary>Réponse</summary>

Erreur `INVALID_VARIANT_CAST` ; `NULL` avec `try_variant_get`.
</details>

4. Colonnes produites par `variant_explode` et valeur de `key` pour un tableau ?
<details><summary>Réponse</summary>

`pos`, `key`, `value` ; `key` est toujours `NULL` pour un tableau.
</details>

5. Que renvoie `variant_explode` sur un tableau vide, et comment garder la ligne ?
<details><summary>Réponse</summary>

Aucune ligne ; `variant_explode_outer` renvoie une ligne de `NULL`.
</details>

6. Comment grouper par un champ d'un `VARIANT` ?
<details><summary>Réponse</summary>

Caster l'expression (`payload:country::string`) puis grouper dessus ; le `VARIANT` lui-même n'est pas groupable.
</details>

7. Taille maximale d'une valeur variant ?
<details><summary>Réponse</summary>

128 Mio (16 Mio en DBR 17.1 et inférieur).
</details>

8. Dans quels cas le shredding s'active-t-il automatiquement ?
<details><summary>Réponse</summary>

Sur une nouvelle table créée par `CREATE TABLE` avec une colonne `VARIANT`, en DBR 17.3+ ; pas avec `CREATE OR REPLACE` ni `ALTER TABLE`.
</details>

9. Commande pour shredder les données existantes ?
<details><summary>Réponse</summary>

`REORG TABLE t APPLY (SHRED VARIANT)`.
</details>

10. Fonction qui donne le schéma unifié d'une colonne variant sur toutes les lignes ?
<details><summary>Réponse</summary>

`schema_of_variant_agg(payload)` (types conflictuels → `VARIANT`).
</details>

## Sources
- https://docs.databricks.com/aws/en/semi-structured/variant — création, chemins, casse, `variant_get` / `try_variant_get`, `variant_explode` (`LATERAL`, PySpark), limites
- https://docs.databricks.com/aws/en/semi-structured/variant-json-diff — casse, `[*]`, `NULL`, erreurs de parsing (VARIANT vs JSON string)
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-json-path-expression — opérateur `:`, casse, `[*]`, null variant, backticks vs crochets
- https://docs.databricks.com/aws/en/sql/language-manual/data-types/variant-type — DBR 15.3+, `to_variant_object`, Iceberg v3
- https://docs.databricks.com/aws/en/tables/features/variant — DBR 15.4 LTS+, `delta.feature.variantType`, protocole, 128 Mio / 16 Mio, restrictions
- https://docs.databricks.com/aws/en/tables/features/variant-shredding — DBR 17.3 / 18.1, activation, `REORG`, `DROP FEATURE`, limites
- https://docs.databricks.com/aws/en/ingestion/variant — `singleVariantColumn`, `schemaHints`, `COPY INTO`, 16 Mo, pas de `rescuedDataColumn`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/parse_json — `MALFORMED_RECORD_IN_PARSING`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/variant_get — chemin absent `NULL`, `INVALID_VARIANT_CAST`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/variant_explode — colonnes, cas vides, `_outer`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/is_variant_null — null variant vs `IS NULL`
