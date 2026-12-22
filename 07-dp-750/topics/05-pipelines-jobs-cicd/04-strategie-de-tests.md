# Stratégie de test : unitaires, intégration, bout en bout et UAT — DP-750
> Fiche détaillée du sujet « Tests » de [05 — Pipelines, Lakeflow Jobs et cycle de vie](../05-pipelines-jobs-cicd.md). Objectif(s) officiel(s) : **Implement a testing strategy, including unit tests, integration tests, end-to-end tests, and user acceptance testing (UAT)**.

## L'essentiel en 5 lignes
- Pyramide des tests : beaucoup de **tests unitaires** rapides, moins de tests d'**intégration**, quelques tests **de bout en bout** et des scénarios **UAT**.
- Unitaire : une fonction pure sur des données **synthétiques**, avec **pytest** ; le code vit dans des fichiers `.py`, pas dans des notebooks.
- Intégration : plusieurs composants sur de **vraies ressources** Databricks, dans un catalogue ou schéma **de test**, jamais sur la production.
- Bout en bout : le pipeline complet sur un jeu d'entrée connu, en **staging**, dans la chaîne de déploiement plutôt qu'à chaque commit.
- UAT : les **métiers** valident les critères d'acceptation, définis **avant** le développement, dans un staging qui ressemble à la prod.

## La pyramide des tests

| Type | Vérifie | Périmètre | Durée | Qui l'écrit / le lance | Quand dans la CI/CD |
|---|---|---|---|---|---|
| **Unitaire** | Une fonction fait ce qu'elle doit | Une fonction ou une classe | Millisecondes | Développeur, automatique | À chaque commit et à chaque PR |
| **Intégration** | Les composants fonctionnent ensemble (lecture, transformation, écriture, schéma) | Plusieurs composants | Secondes | Développeur, automatique | Après déploiement sur l'environnement de test |
| **Bout en bout** (E2E) | Le workflow complet produit le résultat attendu | Pipeline entier | Minutes | Équipe data, automatique | Dans le pipeline de déploiement, avant la prod ; ou planifié en heures creuses |
| **UAT** | La solution répond au **besoin métier** | Scénarios métier | Variable | **Parties prenantes métier** | En staging, avant la mise en production |

Pourquoi une pyramide : plus on monte, plus le test est lent, coûteux et fragile, et plus il est difficile de trouver la cause d'un échec. Les bugs de logique doivent être attrapés en bas.

## Tests unitaires
### Rendre le code testable
- Mettre la logique dans des **fonctions** de fichiers `.py` (dans le Git folder ou un package) ; les notebooks deviennent une fine couche d'orchestration.
- Fonctions **pures** : entrée DataFrame, sortie DataFrame, pas d'I/O dedans. Une sortie de type stable : toujours un DataFrame, même vide (pas « un DataFrame ou `False` »).
- Données de test **synthétiques** créées par des fixtures, qui imitent la structure de la prod sans données sensibles.

```python
# src/transforms.py
def filter_country(df, country="USA"):
    return df.filter(df.iso_code == country)
```
```python
# tests/unit/test_transforms.py
import pytest
from pyspark.sql import SparkSession
from pyspark.testing import assertDataFrameEqual
from transforms import filter_country

@pytest.fixture(scope="session")
def spark():
    return SparkSession.builder.getOrCreate()

def test_filter_country_default(spark):
    src = spark.createDataFrame([("USA", 100), ("CAN", 150), ("USA", 200)], ["iso_code", "value"])
    expected = spark.createDataFrame([("USA", 100), ("USA", 200)], ["iso_code", "value"])
    assertDataFrameEqual(filter_country(src), expected)
```
- Conventions pytest : fichiers `test_*.py` ou `*_test.py`, fonctions `test_*`, fixtures `@pytest.fixture` réutilisables.
- `assertDataFrameEqual` (ordre des lignes ignoré par défaut) et `assertSchemaEqual` : détail dans [DE Pro — Tests](../../../02-databricks-de-professional/topics/01-code-python-sql/08-tests.md).

### Lancer pytest dans Databricks
```python
# notebooks/run_tests.py (notebook lancé par un job de test)
%pip install pytest
import sys, pytest
sys.dont_write_bytecode = True                 # système de fichiers en lecture seule
retcode = pytest.main(["tests/unit", "-v", "-p", "no:cacheprovider"])
assert retcode == 0, "Tests en échec : voir la sortie ci-dessus"
```
- `-p no:cacheprovider` et `sys.dont_write_bytecode = True` : éviter les écritures de cache dans le workspace.
- L'`assert` final fait **échouer la tâche** si un test échoue : c'est ce qui bloque le pipeline de déploiement.
- L'exemple Azure DevOps de la doc écrit aussi un rapport **JUnit XML** (`--junit-xml=...`), que la CI peut publier.

### Organiser les tests et isoler les dépendances
- Arborescence type d'un dépôt : `src/` (code), `tests/unit/`, `tests/integration/`, `resources/` (jobs et pipelines du bundle), `databricks.yml` à la racine.
- Fixtures partagées (la session Spark, les petits DataFrames d'exemple) dans un fichier `conftest.py` : pytest les trouve sans import.
- Un test unitaire ne doit dépendre ni du réseau ni d'une API externe : on **remplace** l'appel externe par un faux objet (`unittest.mock`, fixture qui renvoie une réponse figée).

```python
from unittest.mock import patch
from transforms import enrich_with_rates

def test_enrich_with_rates(spark):
    with patch("transforms.fetch_rates", return_value={"EUR": 1.1}):   # pas d'appel HTTP réel
        out = enrich_with_rates(spark.createDataFrame([("EUR", 10.0)], ["ccy", "amt"]))
    assert out.first().amt_usd == 11.0
```
- Les tests unitaires s'exécutent aussi **en local** ou sur l'agent de CI, sans cluster, si une session Spark locale (`pyspark`) suffit ; Databricks Connect permet de viser un compute distant depuis l'IDE.

## Tests d'intégration
- Ils lisent et écrivent de **vraies tables**, dans un catalogue ou un schéma **dédié aux tests** (`test_catalog.test_schema`), alimenté d'un échantillon représentatif et **non sensible**.
- Ce qu'on vérifie : le schéma de sortie (colonnes, types, nullabilité), les volumes, les clés uniques, la compatibilité avec la table cible.

```python
def test_pipeline_integration(spark):
    out = transform_pipeline(spark.table("test_catalog.test_schema.raw_orders"))
    assert out.columns == ["id", "processed_date", "category", "amount"]
    assert out.schema["amount"].dataType.simpleString() == "decimal(10,2)"
    assert out.groupBy("id").count().where("count > 1").count() == 0   # pas de doublon de clé
```
- **Jamais** sur les tables de production. Avec Unity Catalog, un **catalogue par environnement** (`dev`, `test`, `prod`) rend l'isolement simple, et une variable de bundle choisit le catalogue.
- Exécution : la CI déploie le bundle sur le target `test`, puis lance le job de tests (`databricks bundle run -t test integration_tests`).

## Tests de bout en bout
- On prépare des **entrées connues** (fichiers déposés dans un volume de test, lignes insérées), on lance le **workflow complet** (le job ou le pipeline réel), puis on vérifie la **sortie finale** : nombre de lignes, totaux, absence de doublons, fraîcheur.
- On **nettoie** les données de test à la fin, pour que le test soit rejouable.
- Ils sont lents : à lancer dans la **chaîne de déploiement** (après le déploiement en staging) ou planifiés en heures creuses, **pas** à chaque commit.

```python
def test_daily_pipeline_e2e(spark):
    setup_test_input_files("2027-07-15")                        # dépôt de fichiers de test
    w.jobs.run_now_and_wait(job_id=STAGING_JOB_ID,
                            job_parameters={"process_date": "2027-07-15"})
    row = spark.sql("""SELECT COUNT(*) AS n, SUM(amount) AS total
                       FROM staging.sales.daily_summary
                       WHERE process_date = '2027-07-15'""").first()
    assert row.n == 1000 and abs(row.total - 50000.00) < 0.01
    cleanup_test_data("2027-07-15")
```
(`w` est un `WorkspaceClient` du SDK Python ; `run_now_and_wait` lance le job et attend la fin.)

## User acceptance testing (UAT)
Les tests précédents prouvent que le code est **techniquement** correct ; l'UAT prouve qu'il apporte la **valeur métier** attendue.

Préparer l'UAT :
1. **Définir les critères d'acceptation** avec les parties prenantes **avant** le développement (« le CA mensuel doit égaler celui de la finance à 1 % près »).
2. Créer un environnement de **staging** qui reproduit la production (mêmes définitions de jobs, données réalistes et autorisées).
3. Écrire des **scénarios** tirés de cas réels, avec le **résultat attendu** documenté pour chacun.
4. Mettre en place un **processus de retour** (tickets, statut accepté / refusé).
5. Obtenir l'**approbation** formelle avant la mise en production (par exemple une approbation manuelle sur l'environnement de prod du pipeline Azure DevOps).

```python
# Scénario UAT : rapprochement du chiffre d'affaires de janvier avec la finance
finance_total = 1_250_000.00
total = spark.sql("""SELECT SUM(revenue) AS t FROM staging.reporting.monthly_revenue
                     WHERE month = '2027-01'""").first().t
variance = abs(total - finance_total) / finance_total
print("UAT OK" if variance < 0.01 else f"UAT KO : écart de {variance:.2%}")
```
- On peut fournir aux métiers des **notebooks de scénario** ou des **dashboards** sur le staging : ils exécutent, comparent, valident.

## Où placer chaque test dans la chaîne

| Étape Azure DevOps / GitHub Actions | Tests | Commande type |
|---|---|---|
| PR ouverte (build de validation) | Unitaires + `bundle validate` | `pytest tests/unit` ; `databricks bundle validate -t test` |
| PR ouverte, après déploiement de test | Intégration | `databricks bundle deploy -t test` puis `bundle run -t test integration_tests` |
| Merge sur `main` | Déploiement staging + bout en bout | `bundle deploy -t staging` puis `bundle run -t staging e2e_tests` |
| Avant prod | UAT et approbation | Validation métier, approbation manuelle |
| Prod | Contrôles continus de qualité | Expectations, contraintes, alertes SQL, data quality monitoring |

### Environnements et isolement des données de test

| Environnement | Workspace | Catalogue UC | Données | Qui déploie |
|---|---|---|---|---|
| dev | Workspace de dev | `dev` (ou un schéma par développeur) | Échantillons, synthétiques | Chaque développeur (`bundle deploy -t dev`, `mode: development`) |
| test | Workspace de dev ou de test | `test` | Jeux de test versionnés, réinitialisés à chaque run | SP de la CI, sur chaque PR |
| staging | Workspace proche de la prod | `staging` | Copie réaliste et autorisée (anonymisée si besoin) | SP de la CI, après merge |
| prod | Workspace de prod | `prod` | Réelles | SP de la CI, après approbation |

- Le code ne contient **aucun nom de catalogue en dur** : variable de bundle (`${var.catalog}`) passée en paramètre de job, lue par `dbutils.widgets.get`.
- Les droits UC suivent les environnements : les développeurs n'ont pas `MODIFY` sur `prod` ; le SP de la CI de test n'a rien sur `prod`.

### Tester un pipeline Lakeflow
- La **logique** réutilisable (fonctions Python appelées par les définitions de tables) se teste en unitaire comme le reste.
- Le **pipeline** se teste en intégration : déployé sur le target `test` (catalogue de test), lancé sur un petit jeu d'entrée, puis contrôlé par des requêtes sur les tables produites.
- Les **expectations** servent d'assertions sur les données pendant le run de test : une expectation `FAIL UPDATE` sur une règle critique fait échouer le test.
- Le **dry run** (Public Preview) vérifie noms de tables et de colonnes sans écrire de données : utile tôt dans la chaîne.

- Tests de **données** en production : ce ne sont pas des tests de code. Ils passent par les **expectations** des pipelines, les contraintes `CHECK`, le monitoring de qualité (topics 04 et 06).

## Tableaux de comparaison / de décision

| L'énoncé dit… | Type de test |
|---|---|
| « Vérifier qu'une fonction de nettoyage remplace les nulls par 0 » | Unitaire |
| « Vérifier que la lecture d'une table bronze puis l'écriture silver produisent le bon schéma » | Intégration |
| « Déposer 1 000 fichiers de test et vérifier le total final du rapport » | Bout en bout |
| « Le contrôleur de gestion confirme que le rapport correspond aux chiffres de la finance » | UAT |
| « Tester sans exposer de données personnelles » | Données synthétiques (fixtures) pour l'unitaire ; échantillon anonymisé pour l'intégration |
| « Les tests de bout en bout ralentissent chaque PR » | Les déplacer dans le pipeline de déploiement ou en heures creuses |
| « Bloquer la prod si un test échoue » | Job de tests qui échoue (`assert retcode == 0`) avant l'étape de déploiement prod |
| « Les critères métier ont été découverts à la fin du projet » | Erreur de planification UAT : définir l'acceptation avant le développement |

## Pièges d'examen
- Inverser la pyramide : beaucoup de tests de bout en bout et peu d'unitaires donne une CI lente et des échecs difficiles à diagnostiquer.
- Lancer les tests d'intégration sur les tables de **production**.
- Tester une fonction écrite **dans un notebook** : on ne peut pas l'importer proprement ; la mettre dans un fichier `.py`.
- Confondre **UAT** et test de bout en bout : l'E2E est automatisé et technique ; l'UAT est fait par les métiers sur des critères métier.
- Lancer pytest dans un notebook sans `assert retcode == 0` : la tâche reste verte même si des tests échouent.
- Utiliser des données de production réelles comme fixtures unitaires (fuite de données, tests lents).
- Mettre les tests E2E à chaque commit : ils sont lents ; leur place est dans le pipeline de déploiement.
- Croire qu'une expectation de pipeline remplace les tests unitaires : elle contrôle les **données** à l'exécution, pas la **logique** du code.

## Questions flash
1. Quel type de test doit être le plus nombreux ?
<details><summary>Réponse</summary>

Les tests unitaires (base de la pyramide).
</details>

2. Où Databricks recommande-t-il de placer les fonctions et leurs tests unitaires ?
<details><summary>Réponse</summary>

Hors des notebooks, dans des fichiers `.py` (Git folder ou package), importés par les notebooks.
</details>

3. Comment nommer un fichier de test pour que pytest le trouve ?
<details><summary>Réponse</summary>

`test_*.py` ou `*_test.py`.
</details>

4. À quoi sert `-p no:cacheprovider` dans `pytest.main` sur Databricks ?
<details><summary>Réponse</summary>

À désactiver le cache de pytest, qui tenterait d'écrire dans un système de fichiers en lecture seule.
</details>

5. Comment faire échouer la tâche de job si un test échoue ?
<details><summary>Réponse</summary>

`assert retcode == 0` après `pytest.main(...)` (une exception fait échouer la tâche).
</details>

6. Sur quelles données tourne un test d'intégration ?
<details><summary>Réponse</summary>

Sur de vraies ressources Databricks, dans un catalogue ou schéma de test alimenté d'un échantillon représentatif et non sensible.
</details>

7. Quand exécuter les tests de bout en bout ?
<details><summary>Réponse</summary>

Dans le pipeline de déploiement (après le déploiement en staging) ou planifiés en heures creuses, pas à chaque changement de code.
</details>

8. Qui réalise l'UAT et sur quoi porte-t-elle ?
<details><summary>Réponse</summary>

Les parties prenantes métier ; elle vérifie que la solution répond aux exigences métier.
</details>

9. Quand définir les critères d'acceptation ?
<details><summary>Réponse</summary>

Avant le début du développement, avec les parties prenantes.
</details>

10. Dans quel environnement se déroule l'UAT ?
<details><summary>Réponse</summary>

Un environnement de staging qui reproduit la production, avec des données réalistes.
</details>

## Points non confirmés
- `w.jobs.run_now_and_wait()` : méthode du SDK Python Databricks utilisée ici pour l'exemple E2E ; vérifier son nom exact dans la version du SDK utilisée (à vérifier).

## Sources
- https://learn.microsoft.com/en-us/training/modules/implement-development-lifecycle-processes-in-azure-databricks/4-implement-testing-strategy — pyramide, tableau des quatre types, pytest, intégration, E2E, UAT, arborescence de tests
- https://learn.microsoft.com/en-us/training/modules/implement-development-lifecycle-processes-in-azure-databricks/8-knowledge-check — la base de la pyramide = tests unitaires
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/ci-cd/ — étapes Version, Code, Build, Deploy, Test, Run, Monitor ; pytest pour les intégrations
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/ci-cd/azure-devops — notebook `run_unit_tests.py`, `--junit-xml`, `sys.dont_write_bytecode`, `bundle run` des tests
