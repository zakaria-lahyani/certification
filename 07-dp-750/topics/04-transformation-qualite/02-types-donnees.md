# Choisir les types de colonnes et contrôler les types — DP-750
> Fiche détaillée du sujet « Types de données » de [04 — Nettoyage, transformation et qualité](../04-transformation-qualite.md). Objectif(s) officiel(s) : **Choose appropriate column data types** ; **Implement data type checks** (texte anglais du programme).

## L'essentiel en 5 lignes
- Un type se choisit pour le sens et les calculs, pas pour l'affichage : montants en `DECIMAL(p,s)`, codes à zéros initiaux en `STRING`, instants en `TIMESTAMP`.
- `DECIMAL` : précision 1 à 38, défaut `DECIMAL(10,0)`. `FLOAT`/`DOUBLE` sont binaires et approchés : jamais pour de l'argent.
- `TIMESTAMP` dépend du fuseau de session ; `TIMESTAMP_NTZ` ignore tout fuseau ; `TIME` est en Beta (DBR 18 LTS+).
- Contrôle de type : `try_cast(c AS T) IS NULL AND c IS NOT NULL` repère les valeurs non convertibles ; `typeof()` et `DESCRIBE` montrent le type réel.
- Changer un type : **type widening** (`delta.enableTypeWidening`, DBR 15.4 LTS+) pour élargir sans réécrire ; sinon réécriture avec `overwriteSchema`.

## Le catalogue des types Azure Databricks
| Classe | Types | Points à retenir |
|---|---|---|
| Entiers | `TINYINT` (1 octet, −128 à 127), `SMALLINT` (2), `INT` (4), `BIGINT` (8) | `INT` plafonne à 2 147 483 647 : un compteur ou un identifiant de gros volume part en `BIGINT` |
| Décimal exact | `DECIMAL(p,s)` = `DEC` = `NUMERIC` | `p` de 1 à 38 (défaut 10), `s` de 0 à `p` (défaut 0). `DECIMAL(5,2)` va de −999,99 à 999,99 |
| Flottants binaires | `FLOAT` (4 octets), `DOUBLE` (8 octets) | Approchés : mesures physiques, scores, statistiques |
| Flottant décimal | `DECFLOAT(p)` | **Beta** : 16 ou 34 chiffres significatifs, pas d'échelle fixe |
| Texte et binaire | `STRING`, `BINARY` | `STRING` en UTF-8, collation `UTF8_BINARY` par défaut |
| Booléen | `BOOLEAN` | Pas de `'Y'/'N'` ni de `0/1` en silver |
| Date et heure | `DATE`, `TIMESTAMP`, `TIMESTAMP_NTZ`, `TIME`, `INTERVAL` | Voir la section dédiée |
| Complexes | `ARRAY<T>`, `MAP<K,V>`, `STRUCT<...>`, `VARIANT`, `OBJECT` | `OBJECT` décrit une structure **dans** un `VARIANT` |
| Géospatial | `GEOGRAPHY(srid)`, `GEOMETRY(srid)` | Coordonnées géographiques (degrés) ou cartésiennes |
| Autres | `FILE` (référence à un fichier non structuré dans UC), `VOID` (NULL non typé) | Delta ne supporte `VOID` qu'à partir de DBR 18.2 |

```sql
SELECT typeof(6.45);                          -- DECIMAL(3,2) : un littéral décimal est exact
SELECT CAST(5.345 AS DECIMAL(3,2));           -- 5.35 : arrondi à l'échelle
SELECT typeof(CAST(5.345 AS DECIMAL));        -- DECIMAL(10,0) : défaut
SELECT typeof(1.5e0);                         -- DOUBLE : notation scientifique
```

## Choisir le type selon l'exigence
| L'exigence dit… | Type | Pourquoi |
|---|---|---|
| Montant, prix, taux de TVA, solde | `DECIMAL(18,2)` (ou l'échelle métier) | Exact en base 10 ; `DOUBLE` donne `0.1 + 0.2 ≠ 0.3` |
| Quantité, compteur | `INT` ou `BIGINT` selon le maximum attendu | Entier exact ; `BIGINT` si le volume peut dépasser 2,1 milliards |
| Clé de substitution, `IDENTITY` | `BIGINT` | Une colonne `IDENTITY` est `BIGINT` |
| Code postal, téléphone, SIREN, IBAN, code produit « 00123 » | `STRING` | On ne calcule pas dessus ; un type numérique perd les zéros initiaux |
| Indicateur oui/non | `BOOLEAN` | Filtrage simple, pas de valeurs parasites |
| Jour sans heure (date de naissance, date comptable) | `DATE` | Pas de fuseau, pas d'heure fictive à minuit |
| Instant d'un événement venant de plusieurs fuseaux | `TIMESTAMP` | Représente un instant, affiché dans le fuseau de session |
| Heure « murale » sans fuseau (horaire d'ouverture, heure locale saisie) | `TIMESTAMP_NTZ` | Aucune conversion de fuseau |
| Heure du jour seule | `TIME` (Beta, DBR 18 LTS+) | Sinon `STRING` ou `TIMESTAMP_NTZ` |
| Payload JSON qui évolue souvent | `VARIANT` | Schéma souple et lecture rapide, voir [VARIANT](../../../02-databricks-de-professional/topics/03-data-manipulation/04-variant.md) (DE Pro) |
| Sous-structure fixe (adresse) | `STRUCT<rue: STRING, ville: STRING, cp: STRING>` | Schéma explicite et typé |
| Liste ordonnée (lignes de commande) | `ARRAY<STRUCT<...>>` | Dénormalisation imbriquée, voir [05 — Dénormaliser, pivoter](05-denormalisation-pivot.md) |
| Attributs clé-valeur dynamiques | `MAP<STRING,STRING>` | Clés inconnues à l'avance, même type de valeur |
| Comparaison insensible à la casse (codes pays, e-mails) | `STRING COLLATE UTF8_LCASE` | DBR 16.1+ ; évite des `lower()` partout |

- Choisir le **plus petit type sûr**, pas le plus petit possible : un `INT` trop juste coûte un changement de type plus tard. Le type widening permet d'élargir, jamais de rétrécir.
- Un `STRING` partout « pour être tranquille » repousse les erreurs : pas de tri numérique, comparaisons lexicales (`'10' < '9'`), pas de contrôle à l'écriture. Le bronze peut tout garder en `STRING` ou `VARIANT` ; le **silver** porte les vrais types.

## Dates, heures et fuseaux
| | `DATE` | `TIMESTAMP` | `TIMESTAMP_NTZ` | `TIME` |
|---|---|---|---|---|
| Contenu | Année, mois, jour | Date + heure, **avec le fuseau de session** | Date + heure, **sans fuseau** | Heure du jour |
| Conversion de fuseau | Non | Oui, à l'affichage et au parsing | Jamais | Jamais |
| Statut | GA | GA | GA | **Beta**, DBR 18 LTS+ |
| Usage | Date comptable | Horodatage d'événement | Heure locale saisie | Créneau horaire |

- Fuseau de session : `spark.sql.session.timeZone` (`Etc/UTC` par défaut en serverless, voir [Bronze vers Silver](../../../01-databricks-de-associate/topics/03-transformation-modeling/01-bronze-vers-silver.md)).
- `TIME(p)` : `p` de 0 à 6 (défaut 6, microsecondes), de `00:00:00` à `23:59:59.999999`. Pour ajouter une colonne `TIME` à une table Delta existante, activer d'abord `delta.feature.timeType = 'supported'`. Pas de Z-Ordering ni de colonne générée sur `TIME`.

## Les collations : comparer des chaînes autrement
```sql
CREATE TABLE main.silver.customers (
  customer_id BIGINT NOT NULL,
  email       STRING COLLATE UTF8_LCASE,     -- 'A@x.com' = 'a@x.com'
  last_name   STRING COLLATE UNICODE_CI_AI   -- 'Hélène' = 'helene'
);
SELECT collation(email) FROM main.silver.customers LIMIT 1;   -- UTF8_LCASE
```
- Disponibles en **DBR 16.1+** et Databricks SQL. Défaut : `UTF8_BINARY` (comparaison octet par octet, la plus rapide).
- `UTF8_LCASE` : insensible à la casse, sensible aux accents, léger, supporte `LIKE` et `RLIKE`.
- `UNICODE_CI` / `UNICODE_CI_AI` : règles Unicode (ICU), insensibles à la casse, et aux accents avec `AI` ; plus coûteuses, **pas de `LIKE`, `ILIKE`, `RLIKE` ni `regexp_*`** (utiliser `contains`, `startswith`, `endswith`).
- Une collation par défaut peut être posée au niveau du schéma ou de la table (`DEFAULT COLLATION`) ; les requêtes DML utilisent la collation de session (`SET COLLATION`).

## Contrôler les types (data type checks)
### Vérifier le type déclaré
```sql
DESCRIBE TABLE main.silver.orders;                     -- types des colonnes
SELECT typeof(amount), typeof(order_ts), typeof(payload) FROM main.silver.orders LIMIT 1;
```
```python
df = spark.read.table("main.silver.orders")
df.printSchema()                                       # arbre du schéma
print(df.dtypes)                                       # [('order_id', 'bigint'), ('amount', 'decimal(18,2)'), ...]

from pyspark.testing import assertSchemaEqual          # Spark 3.5+ : test unitaire du contrat de schéma
from pyspark.sql.types import StructType, StructField, LongType, DecimalType
expected = StructType([StructField("order_id", LongType(), False),
                       StructField("amount", DecimalType(18, 2), True)])
assertSchemaEqual(df.select("order_id", "amount").schema, expected)
```

### Repérer les valeurs qui ne respectent pas le type cible
```sql
-- Valeurs présentes mais non convertibles (la vraie anomalie de type)
SELECT order_id, amount_raw, order_ts_raw
FROM main.bronze.orders
WHERE (amount_raw   IS NOT NULL AND try_cast(amount_raw AS DECIMAL(18,2)) IS NULL)
   OR (order_ts_raw IS NOT NULL AND try_to_timestamp(order_ts_raw, 'yyyy-MM-dd HH:mm:ss') IS NULL);

-- Taux d'invalidité par colonne
SELECT count_if(amount_raw IS NOT NULL AND try_cast(amount_raw AS DECIMAL(18,2)) IS NULL) AS bad_amount,
       count_if(qty_raw    IS NOT NULL AND try_cast(qty_raw AS INT) IS NULL)              AS bad_qty
FROM main.bronze.orders;

-- Nombre formaté : NULL si le format ne correspond pas
SELECT try_to_number('1,234.50', '9,999.99');          -- 1234.50
```
- Le test `c IS NOT NULL AND try_cast(...) IS NULL` distingue la valeur **absente** (NULL d'origine, problème de complétude) de la valeur **invalide** (problème de type).
- `cast` lève une erreur `CAST_INVALID_INPUT` quand ANSI est actif (serverless, SQL warehouses, DBR 17.0+) ; `try_cast` renvoie NULL. Rappel complet dans [Bronze vers Silver](../../../01-databricks-de-associate/topics/03-transformation-modeling/01-bronze-vers-silver.md).
- Format attendu d'une chaîne (code, e-mail, IBAN) : `rlike` dans un `CHECK` ou une expectation, avec une collation `UTF8_BINARY` ou `UTF8_LCASE`.

### Faire respecter le type dans le flux
| Où | Mécanisme | Effet sur une valeur invalide |
|---|---|---|
| Ingestion fichiers (Auto Loader, `read_files`) | `schemaHints`, schéma fourni, colonne `_rescued_data` | Valeur non conforme rangée dans `_rescued_data`, la ligne continue |
| Pipeline Lakeflow | Expectation `EXPECT (c_raw IS NULL OR try_cast(c_raw AS DECIMAL(18,2)) IS NOT NULL)` | warn, drop ou fail selon l'action |
| Écriture dans une table Delta | Schema enforcement | Type incompatible et non castable sans risque : écriture refusée |
| Notebook ou job | `try_cast` + flag `is_quarantined` + `assert` | Quarantaine, ou échec de la tâche |
| Test CI | `assertSchemaEqual` | Le test échoue si le contrat change |

- Ingestion et `_rescued_data` : [Auto Loader](../../../01-databricks-de-associate/topics/02-ingestion-loading/03-auto-loader.md) (DE Associate). Une expectation peut tester `_rescued_data IS NULL` pour mesurer les lignes dont un champ n'a pas pu être typé.

## Changer un type : type widening ou réécriture
```sql
ALTER TABLE main.silver.orders SET TBLPROPERTIES ('delta.enableTypeWidening' = 'true');
ALTER TABLE main.silver.orders ALTER COLUMN qty TYPE BIGINT;        -- métadonnées seulement
INSERT WITH SCHEMA EVOLUTION INTO main.silver.orders SELECT * FROM staging;  -- élargit si la source est plus large (DBR 18.1+)
```

| Type source | Élargissements supportés |
|---|---|
| `BYTE` (`TINYINT`) | `SHORT`, `INT`, `BIGINT`, `DECIMAL`, `DOUBLE` |
| `SHORT` (`SMALLINT`) | `INT`, `BIGINT`, `DECIMAL`, `DOUBLE` |
| `INT` | `BIGINT`, `DECIMAL`, `DOUBLE` |
| `BIGINT` | `DECIMAL` |
| `FLOAT` | `DOUBLE` |
| `DECIMAL` | `DECIMAL` de précision et d'échelle supérieures |
| `DATE` | `TIMESTAMP_NTZ` |
| `VOID` | Tout type (DBR 18.2+, sans activer la fonction) |

- Disponible sur les tables Delta en **DBR 15.4 LTS+** ; la table n'est ensuite lisible qu'en DBR 15.4 LTS+. L'activation **monte les protocoles** lecteur et écrivain (clients Delta externes).
- Vers `DECIMAL` : la précision ne doit pas baisser ; cible minimale `DECIMAL(10,0)` depuis `INT`, `DECIMAL(20,0)` depuis `BIGINT`. Ajouter deux décimales à un `DECIMAL(10,1)` donne au minimum `DECIMAL(12,3)`.
- Automatique pendant une écriture seulement si les **quatre** conditions sont réunies : schema evolution active, type widening actif sur la cible, type source plus large, changement supporté.
- `delta.enableTypeWidening = false` bloque les futurs changements sans annuler les anciens ; `ALTER TABLE ... DROP FEATURE 'typeWidening'` retire la fonction (réécriture des fichiers non conformes).
- Iceberg : entier vers `DECIMAL`/`DOUBLE`, hausse d'échelle et `DATE` vers `TIMESTAMP_NTZ` ne sont pas supportés quand les lectures Iceberg sont activées.
- Fonctions sensibles au type : `hash(1::INT)` ≠ `hash(1::BIGINT)` ; caster explicitement si une clé de hachage dépend d'une colonne élargie.
- Tout autre changement (`STRING` vers `INT`, rétrécissement) : réécriture avec `.option("overwriteSchema", "true")`, voir [Delta Lake](../../../01-databricks-de-associate/topics/01-platform/02-delta-lake.md).

## Tableaux de comparaison / de décision
| Situation | Bon choix | Mauvais choix |
|---|---|---|
| Somme de montants qui doit tomber juste | `DECIMAL(18,2)` | `DOUBLE`, `FLOAT` |
| Identifiant numérique avec zéros initiaux | `STRING` | `INT` (perte des zéros) |
| Colonne `INT` qui va déborder | Type widening `INT` → `BIGINT` | Réécrire toute la table |
| `STRING` → `INT` sur une table existante | Réécriture (`overwriteSchema`) ou nouvelle colonne puis migration | Type widening (non supporté) |
| Valeur invalide à isoler sans casser le job | `try_cast` + quarantaine | `cast` en ANSI (échec) |
| Détecter un changement de schéma en CI | `assertSchemaEqual` | Relire le schéma à la main |
| Recherche insensible à la casse et aux accents | `COLLATE UNICODE_CI_AI` | `lower()` dans chaque requête |
| Même chose avec des `LIKE` | `COLLATE UTF8_LCASE` (casse seulement) | `UNICODE_CI_AI` (pas de `LIKE`) |

| Fonction | Usage |
|---|---|
| `typeof(expr)` | Type DDL d'une expression |
| `try_cast(expr AS type)` | Conversion qui renvoie NULL en cas d'échec |
| `try_to_number(expr, fmt)` | Chaîne formatée vers `DECIMAL`, NULL si le format ne correspond pas |
| `try_to_date` / `try_to_timestamp` | Parsing de dates avec format, NULL si échec |
| `schema_of_json(json)` / `schema_of_variant(v)` | Schéma déduit d'un échantillon semi-structuré |
| `collation(str)` | Collation d'une chaîne |

## Pièges d'examen
- Stocker un montant en `DOUBLE` : erreurs d'arrondi cumulées ; la réponse est `DECIMAL(p,s)`.
- Oublier que `DECIMAL` sans paramètre vaut `DECIMAL(10,0)` : les décimales disparaissent.
- Typer un code postal ou un téléphone en entier : zéros initiaux perdus.
- Utiliser `TIMESTAMP` pour une heure locale saisie : elle bouge avec le fuseau de session ; `TIMESTAMP_NTZ` ne bouge pas.
- Croire que le type widening sait passer de `STRING` à `INT` ou rétrécir un type : il ne fait qu'élargir, selon une liste fermée.
- Oublier que le type widening rend la table illisible avant DBR 15.4 LTS et monte les protocoles.
- Compter les NULL d'origine comme des erreurs de type : filtrer `c IS NOT NULL` avant de tester `try_cast(...) IS NULL`.
- Utiliser `RLIKE` sur une colonne en `UNICODE_CI_AI` : erreur, seules `UTF8_BINARY` et `UTF8_LCASE` le supportent.
- Créer une colonne par `SELECT NULL AS c` : son type est `VOID`, non supporté par Delta avant DBR 18.2 ; écrire `CAST(NULL AS STRING)`.
- Présenter `TIME` ou `DECFLOAT` comme GA : ils sont en Beta.

## Questions flash
1. Quelle est la précision maximale d'un `DECIMAL`, et son défaut ?
<details><summary>Réponse</summary>

38 chiffres au maximum ; défaut `DECIMAL(10,0)`.
</details>

2. Que renvoie `CAST(5.345 AS DECIMAL(3,2))` ?
<details><summary>Réponse</summary>

`5.35` : la valeur est arrondie à l'échelle 2.
</details>

3. Quel type pour une heure de rendez-vous saisie en heure locale, sans conversion ?
<details><summary>Réponse</summary>

`TIMESTAMP_NTZ` (ou `TIME`, en Beta, si seule l'heure compte).
</details>

4. Comment repérer les valeurs présentes mais non convertibles en `INT` ?
<details><summary>Réponse</summary>

`WHERE c IS NOT NULL AND try_cast(c AS INT) IS NULL`.
</details>

5. Quelle propriété active le type widening, et depuis quel runtime ?
<details><summary>Réponse</summary>

`delta.enableTypeWidening = 'true'`, DBR 15.4 LTS+.
</details>

6. Le type widening permet-il `BIGINT` → `INT` ?
<details><summary>Réponse</summary>

Non : il élargit seulement (`BIGINT` → `DECIMAL`). Un rétrécissement demande une réécriture.
</details>

7. Quelles conditions pour qu'une écriture élargisse automatiquement un type ?
<details><summary>Réponse</summary>

Schema evolution active sur l'écriture, type widening actif sur la cible, type source plus large, changement supporté.
</details>

8. Quelle collation pour comparer sans tenir compte de la casse tout en gardant `LIKE` ?
<details><summary>Réponse</summary>

`UTF8_LCASE` (DBR 16.1+).
</details>

9. Pourquoi `hash()` peut-il changer après un type widening ?
<details><summary>Réponse</summary>

Le résultat dépend du type de l'argument : `hash(1::INT)` ≠ `hash(1::BIGINT)`. Caster explicitement.
</details>

10. Quelle fonction PySpark compare un schéma à un contrat dans un test ?
<details><summary>Réponse</summary>

`pyspark.testing.assertSchemaEqual` (Spark 3.5+).
</details>

## Points non confirmés
- Aucun.

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-datatypes — liste des types, classes, `DECFLOAT` Beta, `FILE`, `OBJECT`, `VOID` et Delta avant DBR 18.2
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/data-types/decimal-type — précision 1 à 38, défauts, plages, exemples `typeof` et `CAST`
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/data-types/time-type — `TIME` Beta, DBR 18 LTS+, précision, `delta.feature.timeType`, limites
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-collation — collations, DBR 16.1+, `UTF8_LCASE`, `UNICODE_CI_AI`, limites `LIKE`/`RLIKE`, collation par défaut
- https://learn.microsoft.com/en-us/azure/databricks/tables/features/type-widening — type widening : DBR 15.4 LTS+, tableau des élargissements, conditions, décimales, Iceberg, `hash`, `DROP FEATURE`
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-functions-builtin — `typeof`, `try_to_number`, `try_to_date`, `try_to_timestamp`, `schema_of_json`, `schema_of_variant`
- https://learn.microsoft.com/en-us/azure/databricks/tables/schema-enforcement — cast sûr à l'insertion, `INSERT WITH SCHEMA EVOLUTION` en DBR 18.1+
