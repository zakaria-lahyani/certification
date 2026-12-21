# UDF : SQL, Python, Pandas et fonctions Unity Catalog — Databricks DE Professional
> Fiche détaillée du sujet « UDF » de la mind map de [01 — Code Python & SQL](../01-code-python-sql.md). Section(s) du guide officiel : **Section 1 — Developing Code for Data Processing using Python and SQL**, objectif « Develop User-Defined Functions (UDFs) using Pandas, Python, and SQL, including Unity Catalog functions for the given constraints ».

## L'essentiel en 5 lignes
- Ordre de préférence : **fonction native Spark > SQL UDF > Pandas UDF > Python UDF ligne à ligne**. La doc : fonctions natives et SQL UDF = options les plus efficaces ; Pandas UDF **jusqu'à 100x** plus rapides qu'une Python UDF.
- **Session UDF** (`@udf`, `@pandas_udf`, `spark.udf.register`) : vit dans la SparkSession, non gouvernée, invisible depuis un SQL warehouse. **Fonction UC** (`CREATE FUNCTION catalog.schema.f`) : gouvernée (`EXECUTE`), découvrable, appelable depuis un SQL warehouse **pro / serverless**.
- UC Python UDF : `LANGUAGE PYTHON`, sandbox isolée, dépendances via **`ENVIRONMENT (dependencies = '[...]', environment_version = '...')`** ; batch (`PARAMETER STYLE PANDAS` + `HANDLER`) GA, DBR ≥ 16.3 sur classic.
- Serverless : les PySpark UDF tournent dans des sandboxes de **1 GiB** de mémoire, **non configurable** ; pas de broadcast variables dans les UDF (serverless et standard access mode).
- Les UDF doivent gérer **NULL elles-mêmes** : Spark ne garantit pas l'ordre d'évaluation, un `WHERE x IS NOT NULL` ou un `CASE WHEN` ne protège pas l'UDF.

## natif puis SQL UDF
### Toujours chercher le natif d'abord
- Les fonctions natives s'exécutent dans la JVM / Photon, sans sérialisation vers Python, et sont optimisées par Catalyst (pushdown, codegen).
- Exemples de « fausses UDF » : `log1p`, `regexp_extract`, `split`, `transform` / `filter` / `aggregate` (fonctions d'ordre supérieur sur tableaux), `from_json`, `try_cast`, `date_trunc`, `sha2`, `ai_query`.
- La doc : utiliser des UDF pour une logique **difficile à exprimer** avec les fonctions natives ; UDF adaptées à l'ad hoc, au nettoyage manuel et à l'exploration sur petit / moyen volume ; pour l'ETL régulier, massif ou le streaming, **méthodes Spark natives**.

### SQL UDF
```sql
-- Scalaire, inlinée par l'optimiseur (aussi efficace que le natif)
CREATE OR REPLACE FUNCTION main.utils.mask_email(e STRING)
RETURNS STRING
COMMENT 'Masque la partie locale'
RETURN CASE WHEN e IS NULL THEN NULL ELSE concat('***@', split(e, '@')[1]) END;

-- Table function SQL (SQL UDTF)
CREATE OR REPLACE FUNCTION main.utils.orders_of(cid INT)
RETURNS TABLE (order_id INT, amount DOUBLE)
RETURN SELECT order_id, amount FROM main.sales.orders WHERE customer_id = cid;

SELECT main.utils.mask_email(email) FROM main.crm.customers;
SELECT * FROM main.utils.orders_of(42);
```
- Créée dans un schéma UC = **fonction UC** (gouvernée) ; `CREATE TEMPORARY FUNCTION` = portée session.
- Usage typique : logique SQL réutilisable, **fonctions de row filter / column mask** (voir [06 — ABAC](../06-security-compliance/03-abac.md)), standardisation d'une règle métier.
- Fonctionne **partout**, y compris SQL warehouses classiques.

## Pandas UDF vectorisee
### Principe
- Données transférées par **Apache Arrow** en lots, traitées avec pandas / numpy : coût de sérialisation amorti.
- Taille de lot : `spark.sql.execution.arrow.maxRecordsPerBatch`, défaut **10 000** lignes ; **sans effet en serverless** (géré par la plateforme) et sur standard access mode DBR 13.3 LTS à 14.2.
- Scalar Python UDF et Pandas UDF : supportées **DBR 13.3 LTS+ pour tous les access modes**.

### Les quatre formes (type hints)
| Forme | Signature | Usage |
|---|---|---|
| Series → Series | `pd.Series, ... -> pd.Series` | Transformation vectorisée dans `select` / `withColumn` |
| Iterator of Series → Iterator of Series | `Iterator[pd.Series] -> Iterator[pd.Series]` | **Initialisation coûteuse une seule fois** (chargement de modèle) |
| Iterator of multiple Series → Iterator of Series | `Iterator[Tuple[pd.Series, ...]] -> Iterator[pd.Series]` | Idem avec plusieurs colonnes |
| Series → scalaire | `pd.Series, ... -> float` (ou autre scalaire) | Agrégat dans `groupBy().agg()` ou `Window` ; **pas d'agrégation partielle**, chaque groupe chargé en mémoire |

```python
import pandas as pd
from typing import Iterator, Tuple
from pyspark.sql import functions as F
from pyspark.sql.functions import pandas_udf

@pandas_udf("double")
def to_eur(usd: pd.Series, rate: pd.Series) -> pd.Series:
    return usd * rate

@pandas_udf("double")
def score(batches: Iterator[Tuple[pd.Series, pd.Series]]) -> Iterator[pd.Series]:
    model = load_model()                     # une fois par worker Python
    for a, b in batches:
        yield pd.Series(model.predict(pd.concat([a, b], axis=1)))

@pandas_udf("double")
def median_amount(v: pd.Series) -> float:    # agrégat
    return float(v.median())

df.select(to_eur("amount", F.lit(0.92)).alias("eur"))
df.groupBy("store").agg(median_amount("amount").alias("med"))
```

### API pandas sur DataFrame (sans `@pandas_udf`)
| API | Rôle |
|---|---|
| `df.groupBy(k).applyInPandas(f, schema)` | Un DataFrame pandas **par groupe** → DataFrame pandas (tout le groupe en mémoire) |
| `df.mapInPandas(f, schema)` | Itérateur de DataFrames pandas → itérateur de DataFrames pandas (lignes en sortie libres) |
| `df.groupBy(k).cogroup(df2.groupBy(k)).applyInPandas(f, schema)` | Deux groupes co-localisés |
- Risque principal : **OOM** sur un groupe trop gros (skew). En serverless, la sandbox est limitée à 1 GiB.

### Python UDF ligne à ligne
```python
from pyspark.sql.functions import udf
from pyspark.sql.types import LongType

@udf("long")
def squared(x):
    return None if x is None else x * x       # gérer NULL soi-même

spark.udf.register("squared_sql", lambda x: x * x if x is not None else None, LongType())
df.select(squared("id"))
spark.sql("SELECT squared_sql(id) FROM range(10)")
```
- `spark.udf.register` : type de retour par défaut **`StringType`** si non précisé.
- **Arrow-optimized Python UDF** : `@udf("long", useArrow=True)` (Spark ≥ 3.5) ou conf `spark.sql.execution.pythonUDF.arrow.enabled` : réduit la sérialisation, reste ligne à ligne côté Python.
- Limites standard access mode / serverless : **pas de broadcast variables**, pas d'instance profiles dans les UDF ; sur shared ≤ 14.2 pas d'accès Git folders / workspace files / volumes.

## UC Python ENVIRONMENT
### Fonction Python gouvernée
```sql
CREATE OR REPLACE FUNCTION main.utils.norm_phone(p STRING)
RETURNS STRING
LANGUAGE PYTHON
DETERMINISTIC
COMMENT 'Normalise un numéro au format E.164'
ENVIRONMENT (
  dependencies = '["phonenumbers==8.13.40"]',
  environment_version = '6'
)
AS $$
import phonenumbers
if p is None:
    return None
return phonenumbers.format_number(
    phonenumbers.parse(p, "FR"), phonenumbers.PhoneNumberFormat.E164)
$$;

GRANT EXECUTE ON FUNCTION main.utils.norm_phone TO `analysts`;
SELECT main.utils.norm_phone(phone) FROM main.crm.customers;
```
```python
# Appel depuis PySpark : via une expression SQL
from pyspark.sql.functions import expr
df.withColumn("phone_e164", expr("main.utils.norm_phone(phone)"))
```

### Clause `ENVIRONMENT`
| Élément | Règle |
|---|---|
| `dependencies` | Chaîne contenant une **liste** au format pip : PyPI, fichiers de **volumes UC** (`/Volumes/...`), URL publiques (autorisées par les règles réseau) |
| `environment_version` | **Obligatoire** dès que la clause est présente ; `3` ou plus, ou `'None'` |
| Compute pour dépendances custom | Notebooks / jobs serverless, SQL warehouses **pro ou serverless**, classic **DBR 16.2+** |
| Classic DBR 16.2 à 18.1 | `environment_version = 'None'` obligatoire ; autre valeur → DBR 18.2+ |
| Libs natives | Variantes `aarch64` **et** `x86_64` |
| Internet depuis serverless SQL warehouse | Requiert la fonctionnalité *isolated-workload networking* (Public Preview) |

### Exigences et sécurité
| Point | Règle |
|---|---|
| Compute | SQL warehouse **serverless ou pro** (les classic SQL warehouses échouent), cluster **DBR 13.3 LTS+**, serverless |
| Créer | `USE CATALOG` + `USE SCHEMA` + `CREATE FUNCTION` sur le schéma ; `READ VOLUME` sur les volumes de dépendances |
| Appeler | `EXECUTE` sur la fonction + `USE CATALOG` / `USE SCHEMA` ; avec `environment_version` ≥ 6, pas besoin de `READ VOLUME` |
| Isolation | Sandbox **sans accès au système de fichiers ni aux services internes** ; UDF d'un même propriétaire et d'une même session partagent un environnement par défaut (DBR 18.1+ selon la page UC, 17.1+ selon la page batch : à vérifier), `STRICT ISOLATION` pour `eval`/`exec`, fichiers locaux, état global |
| Réseau | TCP/UDP ports **80, 443, 53** en serverless ou standard access mode |
| Secrets / credentials | Clause `SECRETS` (env. version ≥ 6), clause `CREDENTIALS` (service credentials, `databricks.service_credentials.getServiceCredentialsProvider()`) |
| `DETERMINISTIC` | À déclarer si même entrée = même sortie, sans effet de bord ; permet le cache de résultats sur SQL warehouse. UDF non déterministe dans un agrégat → `AGGREGATE_FUNCTION_WITH_NONDETERMINISTIC_EXPRESSION` |
| NULL | Scalaire : reçoit `None`. `RETURNS NULL ON NULL INPUT` **non supporté** |
| Plus de 5 UDF dans une requête | Classic : DBR 18.1+ |

### Batch UC Python UDF (vectorisée, GA)
```sql
CREATE OR REPLACE FUNCTION main.utils.bmi(weight_kg DOUBLE, height_m DOUBLE)
RETURNS DOUBLE
LANGUAGE PYTHON
PARAMETER STYLE PANDAS
HANDLER 'handler'
AS $$
import pandas as pd
from typing import Iterator, Tuple

def handler(batches: Iterator[Tuple[pd.Series, pd.Series]]) -> Iterator[pd.Series]:
    for w, h in batches:
        yield w / (h * h)
$$;
```
- Handler : itérateur de `pd.Series` (tuples si plusieurs paramètres) → générateur de `pd.Series`.
- **Même nombre de lignes** en sortie qu'en entrée, lot par lot.
- Classic DBR **16.3+** ; serverless, SQL warehouses pro / serverless.
- Non déterministe par défaut ; valeurs manquantes reçues comme `None`, `NaN`, `NaT` ou `pd.NA`.
- Initialisation coûteuse au niveau du module (une fois par environnement).

### Autres fonctions UC
| Type | Note |
|---|---|
| UC Python UDTF | Une ligne → plusieurs lignes / colonnes ; DBR **17.1+** |
| UC Scala/Java UDF | Scala 2.13.16, JDK 17, environment version 4 |
| UDAF | Scala (dedicated access mode, DBR 14.2 LTS+) ou Series → scalaire pandas ; **session uniquement** |

## Tableaux de comparaison / de décision
| Type | Exécution | Gouvernance | SQL warehouse | Cas d'usage |
|---|---|---|---|---|
| Fonction native | JVM / Photon | — | Oui | Toujours en premier |
| SQL UDF (UC) | Inlinée | UC | Oui (tous types) | Règle SQL réutilisable, masques, filtres |
| Pandas UDF | Arrow + pandas, par lots | Session | Non | Calcul Python lourd en job / pipeline |
| Python UDF `@udf` | Ligne par ligne | Session | Non | Dernier recours, ad hoc |
| UC Python UDF scalaire | Sandbox, ligne par ligne | UC (`EXECUTE`) | Pro / serverless | Python partagé entre équipes, appelable en SQL |
| UC Python UDF batch | Sandbox, lots pandas | UC | Pro / serverless | Idem, vectorisé |

| Contrainte de l'énoncé | Réponse |
|---|---|
| « Analystes sur serverless SQL warehouse + lib PyPI + grants » | UC Python UDF + `ENVIRONMENT` + `GRANT EXECUTE` |
| « 2 milliards de lignes, la logique existe en fonction native » | Fonction native |
| « Inférence d'un modèle chargé une fois » | Pandas UDF Iterator → Iterator |
| « Fonction de masquage pour column mask » | SQL UDF UC |
| « Découvrable dans Catalog Explorer » | Fonction UC |
| « Prototype rapide dans un notebook » | Session UDF |
| « OOM dans une UDF serverless » | Sandbox 1 GiB non configurable → réduire la mémoire par lot / natif / classic |

## Pièges d'examen
- Choisir une Pandas UDF quand une fonction native existe : le natif gagne toujours.
- Enregistrer une UDF de session pour des analystes sur SQL warehouse : invisible et non gouvernée.
- Compter sur `WHERE col IS NOT NULL` pour protéger une UDF : ordre d'évaluation non garanti.
- Oublier `environment_version` dans la clause `ENVIRONMENT` : obligatoire.
- Croire qu'on peut augmenter la mémoire des UDF serverless : 1 GiB fixe.
- Utiliser une broadcast variable dans une UDF serverless / standard access mode : non supporté.
- UC Python UDF sur classic SQL warehouse : échec, il faut pro ou serverless.
- Batch UDF qui filtre des lignes : interdit, même nombre de lignes en sortie.
- Agrégat Series → scalaire sur groupes énormes : pas d'agrégation partielle, risque d'OOM.
- Changer la logique d'une UDF utilisée par une materialized view sans full refresh : résultats incohérents (responsabilité de l'utilisateur).

## Questions flash
1. Quelle est la taille de lot Arrow par défaut des Pandas UDF ?
<details><summary>Réponse</summary>

10 000 lignes (`spark.sql.execution.arrow.maxRecordsPerBatch`), sans effet en serverless.
</details>

2. Quelle forme de Pandas UDF pour charger un modèle une seule fois ?
<details><summary>Réponse</summary>

Iterator of Series → Iterator of Series (ou Iterator of multiple Series) : l'initialisation se fait avant la boucle sur les lots.
</details>

3. Quelle limite mémoire pour les PySpark UDF en serverless ?
<details><summary>Réponse</summary>

1 GiB (1024 MiB) par sandbox, non configurable.
</details>

4. Quels privilèges pour appeler une fonction UC ?
<details><summary>Réponse</summary>

`EXECUTE` sur la fonction, plus `USE CATALOG` et `USE SCHEMA`. Avec `environment_version` ≥ 6, pas besoin de `READ VOLUME` sur les volumes de dépendances.
</details>

5. Quels compute pour appeler une UC Python UDF ?
<details><summary>Réponse</summary>

Serverless, SQL warehouse pro ou serverless, cluster DBR 13.3 LTS+. Pas les classic SQL warehouses.
</details>

6. Quelle règle impose une batch UC Python UDF sur le nombre de lignes ?
<details><summary>Réponse</summary>

Chaque `pd.Series` produite doit avoir la même longueur que le lot d'entrée.
</details>

7. Pourquoi une Python UDF reçoit-elle des NULL malgré un `WHERE x IS NOT NULL` ?
<details><summary>Réponse</summary>

Spark SQL ne garantit pas l'ordre d'évaluation des sous-expressions. Il faut tester `None` dans l'UDF.
</details>

8. Quel est le type de retour par défaut de `spark.udf.register` sans type ?
<details><summary>Réponse</summary>

`StringType`.
</details>

9. Quel gain la doc annonce-t-elle pour une Pandas UDF par rapport à une Python UDF ?
<details><summary>Réponse</summary>

Jusqu'à 100x plus rapide, grâce à Arrow qui réduit le coût de sérialisation.
</details>

10. Que se passe-t-il si on agrège une UC UDF non déclarée `DETERMINISTIC` ?
<details><summary>Réponse</summary>

Erreur `AGGREGATE_FUNCTION_WITH_NONDETERMINISTIC_EXPRESSION`. Déclarer `DETERMINISTIC` si c'est vrai, ou passer par une sous-requête.
</details>

## Sources
- https://docs.databricks.com/aws/en/udf/ — comparatif des types d'UDF, recommandations, « up to 100x »
- https://docs.databricks.com/aws/en/udf/unity-catalog — UC Python UDF : compute, `ENVIRONMENT`, privilèges, isolation, réseau, NULL, `DETERMINISTIC`
- https://docs.databricks.com/aws/en/udf/python-batch-udf — batch UC Python UDF : GA, DBR 16.3, handler, même nombre de lignes
- https://docs.databricks.com/aws/en/udf/pandas — formes de Pandas UDF, `maxRecordsPerBatch` 10 000
- https://docs.databricks.com/aws/en/udf/python — `spark.udf.register`, ordre d'évaluation, limites standard access mode / serverless
- https://docs.databricks.com/aws/en/compute/serverless/limitations — sandbox 1 GiB
- https://spark.apache.org/docs/latest/api/python/reference/api/pyspark.sql.functions.udf.html — paramètre `useArrow` (Spark 3.5+)
