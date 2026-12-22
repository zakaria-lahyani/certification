# Tests unitaires et d'intégration — Databricks DE Professional
> Fiche détaillée du sujet « Tests » de la mind map de [01 — Code Python & SQL](../01-code-python-sql.md). Section(s) du guide officiel : **Section 1 — Developing Code for Data Processing using Python and SQL**, objectif « Develop unit and integration tests using assertDataFrameEqual, assertSchemaEqual, DataFrame.transform, and testing frameworks to ensure code correctness ».

## L'essentiel en 5 lignes
- Principe : isoler la logique dans des fonctions pures `DataFrame -> DataFrame`, testées sur quelques lignes avant tout déploiement.
- `assertDataFrameEqual` : **ordre des lignes ignoré** par défaut, tolérances `rtol=1e-5`, `atol=1e-8` ; accepte aussi pandas et listes de `Row`.
- `assertSchemaEqual` compare deux **`StructType`** (`df.schema`), pas des DataFrames ; `ignoreNullable=True` par défaut.
- `df.transform(f, *args)` chaîne les fonctions pures : chaque étape se teste sans I/O ni notebook.
- Chaîne CI : pytest → `bundle validate` → déploiement **staging** → tests d'intégration → promotion en production.

## Comparer des DataFrames avec assertDataFrameEqual
- Import : `from pyspark.testing import assertDataFrameEqual, assertSchemaEqual` (Spark ≥ 3.5) ; messages de diff lisibles.

### Signature (Spark 4.x)

| Paramètre | Défaut | Effet |
|---|---|---|
| `actual`, `expected` | — | DataFrame Spark ou Spark Connect, pandas, pandas-on-Spark, liste de `Row` |
| `checkRowOrder` | `False` | `True` = l'ordre compte (à réserver aux sorties triées par contrat) |
| `rtol` / `atol` | `1e-5` / `1e-8` | Tolérances relative / absolue sur les flottants |
| `ignoreNullable` | `True` | Ignore la nullabilité dans la comparaison de schéma |
| `ignoreColumnOrder` | `False` | `True` = colonnes comparées par nom |
| `ignoreColumnName` | `False` | `True` = compare par position seulement |
| `ignoreColumnType` | `False` | `True` = ignore les types |
| `maxErrors` | — | Nombre max de lignes différentes affichées |
| `showOnlyDiff` | `False` | N'afficher que les lignes en écart |
| `includeDiffRows` | `False` | Attache les lignes en écart à l'exception |
- `ignore*`, `maxErrors`, `showOnlyDiff`, `includeDiffRows` : ajoutés en **Spark 4.0**, donc disponibles à partir de **Databricks Runtime 17.0** (DBR 17.0 = Apache Spark 4.0.0).
- Le **schéma** n'est vérifié que si `expected` est un DataFrame (pas avec une liste de `Row`).
- Échec : `PySparkAssertionError` (`DIFFERENT_ROWS`, ou `DIFFERENT_SCHEMA`) avec un diff lignes attendues / obtenues.
- DataFrame **streaming** en entrée : `PySparkAssertionError` `UNSUPPORTED_OPERATION` → tester la logique sur un DataFrame batch (d'où l'intérêt des fonctions pures).
- Les deux fonctions existent depuis **Spark 3.5.0**.

```python
from pyspark.sql import Row
from pyspark.testing import assertDataFrameEqual

actual = spark.createDataFrame([(2, 0.1 + 0.2), (1, 1.0)], "id int, v double")
expected = spark.createDataFrame([(1, 1.0), (2, 0.3)], "id int, v double")

assertDataFrameEqual(actual, expected)                       # passe : ordre ignoré, tolérance
assertDataFrameEqual(actual, [Row(id=1, v=1.0), Row(id=2, v=0.3)])  # liste de Row : pas de check de schéma
assertDataFrameEqual(actual.orderBy("id"), expected, checkRowOrder=True)  # passe : trié
```

### Bonnes pratiques
- Construire `expected` **avec un schéma DDL explicite** (`"id int, v double"`) : évite les surprises d'inférence (`long` vs `int`).
- Tester les **cas limites** : NULL, chaînes vides, doublons, dates en bordure de fuseau (session serverless en `Etc/UTC`).
- Ne comparer avec `checkRowOrder=True` que si le contrat de la fonction garantit l'ordre.

## Comparer des schémas avec assertSchemaEqual

| Paramètre | Défaut |
|---|---|
| `actual`, `expected` | **`StructType`** |
| `ignoreNullable` | `True` (paramètre ajouté en Spark 4.0) |
| `ignoreColumnOrder` | `False` (Spark 4.0) |
| `ignoreColumnName` | `False` (Spark 4.0) |

```python
from pyspark.sql.types import StructType, StructField, IntegerType, DoubleType
from pyspark.testing import assertSchemaEqual

expected_schema = StructType([
    StructField("id", IntegerType(), True),
    StructField("ttc", DoubleType(), True),
])
assertSchemaEqual(out.schema, expected_schema)      # OK
# assertSchemaEqual(out, expected_df)               # FAUX : il faut des StructType
```
- Usage typique : **contrat de schéma** d'une table silver / gold (colonnes, types) indépendamment des données ; détecter qu'une modification a changé un type (`int` → `long`) qui casserait un consommateur ou une contrainte.

## Rendre le code testable avec DataFrame.transform
### Écrire du code testable
```python
# src/sales_etl/transforms.py
from pyspark.sql import DataFrame, functions as F

def clean_orders(df: DataFrame) -> DataFrame:
    return (df.where(F.col("amount") > 0)
              .dropDuplicates(["order_id"]))

def add_vat(df: DataFrame, rate: float = 0.2) -> DataFrame:
    return df.withColumn("ttc", F.round(F.col("ht") * (1 + rate), 2))

def with_ingest_meta(df: DataFrame, source: str) -> DataFrame:
    return df.withColumn("source", F.lit(source))

# Orchestration (job / pipeline) : I/O aux extrémités seulement
def run(spark, catalog: str) -> None:
    (spark.read.table(f"{catalog}.bronze.orders")
          .transform(clean_orders)
          .transform(add_vat, 0.055)            # arguments positionnels
          .transform(with_ingest_meta, source="erp")  # kwargs (Spark >= 3.3)
          .write.mode("overwrite").saveAsTable(f"{catalog}.silver.orders"))
```
- `df.transform(f, *args, **kwargs)` : appelle `f(df, *args, **kwargs)` et renvoie un DataFrame → chaînage lisible, chaque étape testable séparément.
- Règle : **pas de lecture / écriture de table** dans les fonctions de transformation ; les I/O restent dans `main` / la définition de pipeline.
- Dans un pipeline : `@dp.table def silver(): return spark.readStream.table("bronze").transform(clean_orders)` → la même fonction est testée en batch avec pytest.

### Test unitaire
```python
# tests/test_transforms.py
from pyspark.testing import assertDataFrameEqual
from sales_etl.transforms import clean_orders, add_vat

def test_clean_orders_drops_negative_and_duplicates(spark):
    src = spark.createDataFrame(
        [(1, 10.0), (1, 10.0), (2, -5.0), (3, None)], "order_id int, amount double")
    expected = spark.createDataFrame([(1, 10.0)], "order_id int, amount double")
    assertDataFrameEqual(src.transform(clean_orders), expected)

def test_add_vat_reduced_rate(spark):
    src = spark.createDataFrame([(100.0,)], "ht double")
    expected = spark.createDataFrame([(100.0, 105.5)], "ht double, ttc double")
    assertDataFrameEqual(src.transform(add_vat, 0.055), expected)
```

## Frameworks et exécution
### Fixture `spark` (pytest)
```python
# tests/conftest.py
import pytest

@pytest.fixture(scope="session")
def spark():
    try:
        from databricks.connect import DatabricksSession       # Databricks Connect
        return DatabricksSession.builder.getOrCreate()         # compute pris dans le profil
    except ImportError:
        from pyspark.sql import SparkSession                    # Spark local
        return (SparkSession.builder.master("local[1]")
                .config("spark.sql.shuffle.partitions", "1")
                .getOrCreate())
```

| Option | Avantages | Limites |
|---|---|---|
| Spark local (`pyspark`) | Rapide, hors ligne, gratuit en CI | Pas de fonctionnalités Databricks (UC, Delta managé, fonctions propriétaires) |
| **Databricks Connect** (`DatabricksSession`) | Exécute sur un cluster ou du serverless réel, UC disponible | Réseau + authentification ; DBR 13.3 LTS+ ; **mutuellement exclusif avec `pyspark`** dans le même environnement |
| pytest dans un notebook | Aucun outillage local | Moins adapté à la CI |
- `pytest` en ligne de commande avec Databricks Connect utilise le profil **`DEFAULT`** (`~/.databrickscfg`) qui doit préciser le compute (cluster ou serverless).

### pytest depuis un notebook Databricks
```python
%pip install pytest
import pytest, sys
sys.dont_write_bytecode = True                 # pas de .pyc sur un FS en lecture seule
retcode = pytest.main([".", "-v", "-p", "no:cacheprovider"])
assert retcode == 0, "The pytest invocation failed. See the log for details."
```
- pytest découvre les fichiers `test_*.py` ou `*_test.py`.
- Doc : stocker fonctions et tests **hors des notebooks** pour Python ; ne **pas** tester contre des données de production (données factices ou vues).

## Tests d'intégration

| Niveau | Ce qu'on vérifie | Où |
|---|---|---|
| Unitaire | Une transformation sur quelques lignes | CI, Spark local / Connect |
| Contrat | Schéma d'une table (`assertSchemaEqual`) | CI ou staging |
| Intégration | Job / pipeline complet sur données de test, tables produites | Workspace **staging** via bundle |
| Qualité en production | Expectations, alertes | Pipeline prod (voir [03 — Expectations](../03-data-manipulation/06-expectations.md)) |

```bash
# CI : du commit à la prod
uv run pytest tests/unit -q
databricks bundle validate -t staging
databricks bundle deploy -t staging --var="catalog=staging"
databricks bundle run sales_etl_job -t staging          # bloquant, code retour != 0 si échec
uv run pytest tests/integration -q                       # requêtes sur staging.silver.* via Databricks Connect
databricks bundle deploy -t prod
```
- Une tâche de test peut aussi faire partie du job (`run_if: ALL_SUCCESS` après le chargement) et lever une exception si une vérification échoue (comptes, unicité de clé, absence de NULL).
- Pipelines : `Validate` (dry run, Public Preview) vérifie la résolution du graphe **sans** matérialiser ; ne remplace pas un test sur données.
- Isolation : catalogue / schéma de test par target (`${var.catalog}`) et données de fixtures versionnées.

## Tableaux de comparaison / de décision

| Besoin | Outil |
|---|---|
| Comparer deux DataFrames quel que soit l'ordre | `assertDataFrameEqual` (défaut) |
| L'ordre fait partie du contrat | `checkRowOrder=True` |
| Flottants calculés | Tolérances `rtol` / `atol` par défaut |
| Vérifier seulement les colonnes et types | `assertSchemaEqual(df.schema, expected)` |
| Colonnes dans un ordre différent | `ignoreColumnOrder=True` (Spark 4.0) |
| Rendre une étape testable | Fonction pure + `df.transform` |
| Tester avec UC et le runtime réel | Databricks Connect |
| Tester le job complet | Bundle déployé sur staging + `bundle run` |

## Pièges d'examen
- `assertSchemaEqual(df1, df2)` : il faut `df1.schema, df2.schema`.
- Croire que `assertDataFrameEqual` échoue sur un ordre différent par défaut : non.
- Croire que `0.1 + 0.2` vs `0.3` échoue : tolérances par défaut.
- Passer une liste de `Row` et s'attendre à un contrôle de schéma : non vérifié.
- Fonctions de transformation qui lisent et écrivent des tables : non testables unitairement.
- Installer `pyspark` et `databricks-connect` ensemble : conflit.
- Tester sur les tables de production : à proscrire.
- Utiliser `Validate` d'un pipeline comme test d'intégration : il ne traite aucune donnée.
- Passer un DataFrame streaming à `assertDataFrameEqual` : non supporté.
- `df.collect() == expected.collect()` comme assertion : sensible à l'ordre et aux flottants, diff illisible.

## Questions flash
1. Quels sont les défauts de `checkRowOrder`, `rtol` et `atol` ?
<details><summary>Réponse</summary>

`checkRowOrder=False`, `rtol=1e-5`, `atol=1e-8`.
</details>

2. Quels types d'entrée accepte `assertDataFrameEqual` ?
<details><summary>Réponse</summary>

DataFrame Spark ou Spark Connect, DataFrame pandas, pandas-on-Spark, liste de `Row`.
</details>

3. Que prend `assertSchemaEqual` en arguments ?
<details><summary>Réponse</summary>

Deux `StructType` (par ex. `df.schema`), pas des DataFrames.
</details>

4. Quel est le défaut d'`ignoreNullable` ?
<details><summary>Réponse</summary>

`True`, pour les deux fonctions.
</details>

5. Dans quelle version de Spark sont apparus `ignoreColumnOrder`, `showOnlyDiff`, `includeDiffRows` ?
<details><summary>Réponse</summary>

Spark 4.0.
</details>

6. Que fait `df.transform(add_vat, 0.055)` ?
<details><summary>Réponse</summary>

Il appelle `add_vat(df, 0.055)` et renvoie le DataFrame résultat, ce qui permet de chaîner des fonctions pures testables.
</details>

7. Quel profil de configuration utilise `pytest` lancé en terminal avec Databricks Connect ?
<details><summary>Réponse</summary>

Le profil `DEFAULT`, qui doit indiquer le compute (cluster ou serverless).
</details>

8. Pourquoi `-p no:cacheprovider` et `sys.dont_write_bytecode = True` quand on lance pytest dans un notebook ?
<details><summary>Réponse</summary>

Pour éviter d'écrire le cache pytest et les `.pyc` dans un système de fichiers en lecture seule.
</details>

9. Où exécuter les tests d'intégration d'un bundle ?
<details><summary>Réponse</summary>

Sur une cible `staging` : `bundle deploy -t staging`, `bundle run` sur des données de test, vérification des tables produites, puis promotion en prod.
</details>

10. Le schéma est-il vérifié si `expected` est une liste de `Row` ?
<details><summary>Réponse</summary>

Non, seulement si `expected` est un DataFrame.
</details>

## Points non confirmés
- Choisir le serverless dans le code (`DatabricksSession.builder.serverless()` ou variable `DATABRICKS_SERVERLESS_COMPUTE_ID=auto`) : absent de la page de test Databricks Connect, qui passe par le profil.

## Sources
- https://docs.databricks.com/aws/en/release-notes/runtime/17.0 — DBR 17.0 = Apache Spark 4.0.0
- https://raw.githubusercontent.com/apache/spark/master/python/pyspark/testing/utils.py — signatures et défauts de `assertDataFrameEqual` / `assertSchemaEqual`
- https://spark.apache.org/docs/latest/api/python/reference/api/pyspark.sql.DataFrame.transform.html — `DataFrame.transform(func, *args, **kwargs)`
- https://docs.databricks.com/aws/en/notebooks/testing — tests hors notebooks, pytest dans un notebook, pas de données de production
- https://docs.databricks.com/aws/en/dev-tools/databricks-connect/python/testing — pytest avec Databricks Connect, profil DEFAULT, exclusivité avec PySpark
- https://docs.databricks.com/aws/en/ldp/updates — Validate (dry run)
- https://docs.databricks.com/aws/en/dev-tools/bundles/ — déploiement par target pour l'intégration
