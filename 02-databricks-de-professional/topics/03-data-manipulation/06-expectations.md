# Les expectations : warn, drop, fail et quarantaine — Databricks DE Professional
> Fiche détaillée du sujet « Expectations » de la mind map de [03 — Data Manipulation](../03-data-manipulation.md). Section(s) du guide officiel : **Section 3 — Data Manipulation** (« Implement data quality expectations in Lakeflow Pipelines to quarantine, drop, or fail on bad records ») ; recoupe **Section 4** (« Use Pipeline event logs to monitor pipeline health and data quality »).

## L'essentiel en 5 lignes
- Trois actions : **warn** (défaut, ligne écrite), **drop** (`ON VIOLATION DROP ROW` / `expect_or_drop`, ligne supprimée avant écriture), **fail** (`ON VIOLATION FAIL UPDATE` / `expect_or_fail`, update arrêté, **rollback atomique**).
- Métriques (passed / failed / dropped) pour **warn et drop** seulement ; **fail n'enregistre aucune métrique** (l'update échoue).
- Supportées sur **streaming tables, materialized views, temporary views** (et MV / ST standalone Databricks SQL) ; **pas** sur les sinks, ni avec `AUTO CDC FROM SNAPSHOT`, ni sur une cible de flows `REPLACE WHERE`.
- Expression = SQL booléen **par ligne** : pas d'UDF Python custom, pas d'appel externe, pas de sous-requête vers d'autres tables. Contrôles inter-lignes → **MV de validation** (qui **ne bloque pas** l'aval du même pipeline).
- **Quarantaine** = une table avec `expect_all(rules)` (warn) + flag `is_quarantined = NOT(règles)` + deux vues ; métriques lues dans l'event log (`flow_progress`, `details:flow_progress.data_quality`).

## warn drop fail
### Syntaxe
```sql
CREATE OR REFRESH STREAMING TABLE silver_orders (
  CONSTRAINT valid_id     EXPECT (order_id IS NOT NULL) ON VIOLATION FAIL UPDATE,
  CONSTRAINT valid_amount EXPECT (amount IS NOT NULL AND amount > 0) ON VIOLATION DROP ROW,
  CONSTRAINT has_email    EXPECT (email IS NOT NULL)                          -- warn
) AS SELECT * FROM STREAM(bronze_orders);
```
```python
from pyspark import pipelines as dp

@dp.table
@dp.expect("has_email", "email IS NOT NULL")                               # warn
@dp.expect_or_drop("valid_amount", "amount IS NOT NULL AND amount > 0")    # drop
@dp.expect_or_fail("valid_id", "order_id IS NOT NULL")                     # fail
def silver_orders():
    return spark.readStream.table("bronze_orders")
```
| Action | SQL | Python | Ligne invalide | Métriques |
|---|---|---|---|---|
| **Warn** (défaut) | `EXPECT (cond)` | `@dp.expect` | Écrite dans la cible | Oui (passed / failed) |
| **Drop** | `... ON VIOLATION DROP ROW` | `@dp.expect_or_drop` | Supprimée avant écriture | Oui (+ `dropped_records`) |
| **Fail** | `... ON VIOLATION FAIL UPDATE` | `@dp.expect_or_fail` | Arrête l'update, rollback atomique de la table | **Non** |
| Groupé | plusieurs `CONSTRAINT` séparées par des virgules | `@dp.expect_all({...})`, `expect_all_or_drop`, `expect_all_or_fail` | Même action pour toutes | Par règle |

- Les décorateurs `expect_all*` prennent un **dict** `{nom: condition}` réutilisable entre datasets ; ils n'existent **qu'en Python**.
- Noms : **uniques par dataset**, réutilisables entre datasets ; choisis des noms qui disent la règle (ils deviennent les noms de métriques).
- Module actuel : `from pyspark import pipelines as dp` (ancien `import dlt` ; `@dlt.view` → `@dp.temporary_view`). Détails du code de pipeline : [04 — Pipelines](../01-code-python-sql/04-pipelines.md).

### Ce qui est autorisé dans l'expression
| Autorisé | Interdit |
|---|---|
| Toute expression SQL booléenne sur les colonnes de la ligne (`CASE`, `rlike`, `size(items) > 0`, `payload IS NOT NULL`) | UDF Python custom |
| Fonctions SQL intégrées | Appel à un service externe |
| Colonnes calculées dans la requête (ex. bornes jointes en amont) | Sous-requête vers une autre table |

- Contrôle « dépendant d'une autre table » : faire la jointure **dans la requête** du dataset (ex. bornes statistiques jointes en `crossJoin`, puis `expect_or_drop("in_range", "amount BETWEEN lower AND upper")`) ; pattern documenté.
- Écrire des règles **NULL-safe** : `amount > 0` vaut `NULL` si `amount` est `NULL` ; la doc ne dit pas comment une règle `NULL` est comptée → `amount IS NOT NULL AND amount > 0`, ou `coalesce(cond, false)`.

### Comportement de fail
| Mode du pipeline | Effet d'un `expect_or_fail` violé |
|---|---|
| **Triggered** | Le flow fautif échoue et est annulé ; les **autres flows parallèles continuent** |
| **Continuous** | Le flow fautif **et tous ses dépendants** s'arrêtent ; message expliquant la cause |
- Reprise : **corriger le code ou la donnée** puis relancer (intervention manuelle). Le message d'erreur indique l'expectation violée, la donnée d'entrée, l'enregistrement de sortie et si des données d'entrée manquaient.
- Usage : invariants dont la violation rend la table inutilisable (clé primaire nulle, schéma cassé), pas les contrôles de qualité « tolérables ».

## fail sans metriques
- Doc : « metrics are available for warn and drop » ; avec fail, l'update échoue, **rien n'est enregistré** pour cette règle.
- Conséquence d'examen : « On veut connaître le taux de violation » → warn ou drop, jamais fail.
- Autres cas **sans** métriques : aucune expectation définie, flow ou opérateur non supporté, run sans mise à jour de la cible, réglage requis absent (ex. `pipelines.metrics.flowTimeReporter.enabled`). Un flow `COMPLETED` peut ne pas porter de métriques : elles sont alors dans des événements `flow_progress` par micro-batch au statut `RUNNING`.
- Vues : calculées seulement quand elles sont lues → métriques parfois absentes, ou **plusieurs jeux** si plusieurs datasets aval lisent la vue.
- Pipeline **standalone** Databricks SQL (MV / ST créées hors pipeline) : pas de métriques dans l'UI du pipeline, interroger l'event log.

### Contrôles inter-lignes : MV de validation
```python
@dp.materialized_view(name="report_pk_tests", comment="Unicité de la PK")
@dp.expect_or_fail("unique_pk", "num_entries = 1")
def validate_pk():
    return spark.read.table("report").groupBy("pk").count().withColumnRenamed("count", "num_entries")

@dp.materialized_view(name="count_verification")
@dp.expect_or_fail("no_rows_dropped", "a_count == b_count")
def validate_counts():
    return spark.sql("SELECT * FROM (SELECT COUNT(*) AS a_count FROM table_a), (SELECT COUNT(*) AS b_count FROM table_b)")
```
- Autres patterns documentés : détection de lignes manquantes (`left_outer` + `expect_or_fail("no_missing_records", "r_key IS NOT NULL")`), évolution de schéma (`unionByName(..., allowMissingColumns=True)` + `expect_all_or_fail`).
- **Attention** : lire une table de validation ne fait **pas attendre** les datasets aval ; un échec de validation **n'arrête pas** les autres tables du pipeline. Pour bloquer l'aval : validation et aval dans **deux pipelines**, orchestrés par un **job** avec dépendance de tâche. « Expectations enforce quality, not orchestration. »

### Règles stockées dans une table
```python
def get_rules(tag):
    df = spark.read.table("ops.dq_rules").filter(F.col("tag") == tag).collect()
    return {row["name"]: row["constraint"] for row in df}

@dp.table
@dp.expect_all_or_drop(get_rules("validity"))
def raw_farmers_market():
    return spark.read.format("csv").option("header", "true").load("/Volumes/...")
```
- Table `rules(name, constraint, tag)` ou module Python `rules_module.py` ; **Python uniquement** (pas de chargement dynamique de règles en SQL).
- `get_rules()` s'exécute quand le code Python du pipeline est évalué (au démarrage de l'update) : une modification de la table de règles s'applique à l'update suivant (à vérifier).

## quarantaine flag deux vues
### Pattern documenté (une lecture de la source)
```python
from pyspark import pipelines as dp
from pyspark.sql.functions import expr

rules = {"valid_id": "order_id IS NOT NULL",
         "valid_amount": "amount IS NOT NULL AND amount > 0"}
quarantine_rules = "NOT({0})".format(" AND ".join(rules.values()))

@dp.table(private=True, partition_cols=["is_quarantined"])
@dp.expect_all(rules)                                     # warn : tout est gardé, chaque règle est mesurée
def orders_quarantine():
    return spark.readStream.table("bronze_orders").withColumn("is_quarantined", expr(quarantine_rules))

@dp.temporary_view
def valid_orders():
    return spark.read.table("orders_quarantine").filter("is_quarantined = false")

@dp.temporary_view
def invalid_orders():
    return spark.read.table("orders_quarantine").filter("is_quarantined = true")
```
```sql
CREATE OR REFRESH PRIVATE STREAMING TABLE orders_quarantine (
  CONSTRAINT valid_id     EXPECT (order_id IS NOT NULL),
  CONSTRAINT valid_amount EXPECT (amount IS NOT NULL AND amount > 0)
)
PARTITIONED BY (is_quarantined)
AS SELECT *, NOT (order_id IS NOT NULL AND amount IS NOT NULL AND amount > 0) AS is_quarantined
   FROM STREAM(bronze_orders);

CREATE TEMPORARY VIEW valid_orders   AS SELECT * FROM orders_quarantine WHERE is_quarantined = FALSE;
CREATE TEMPORARY VIEW invalid_orders AS SELECT * FROM orders_quarantine WHERE is_quarantined = TRUE;
```
- **1 table, 1 flag, 2 vues** : l'action est **warn** (`expect_all`), donc rien n'est perdu ; le flag sépare les chemins aval ; la source est lue **une fois**.
- `private=True` / `PRIVATE` : table interne au pipeline, non publiée dans le catalogue. Le partitionnement par le flag permet de lire un seul côté.
- En SQL, on peut fusionner les règles en **une** expectation (un seul nom dans l'event log) ou les garder séparées (une métrique par règle).
- Piège du flag : si une règle vaut `NULL`, `NOT(... AND NULL ...)` peut valoir `NULL` → la ligne n'est **ni** dans la vue valide **ni** dans la vue invalide. D'où les règles NULL-safe (ou `coalesce(NOT(...), true)`).
- Les vues aval peuvent être remplacées par des MV / streaming tables publiées si les consommateurs sont hors pipeline.

### Variante à deux tables
```python
@dp.table
@dp.expect_all_or_drop(rules)
def silver_orders():
    return spark.readStream.table("bronze_orders")

@dp.table
def quarantine_orders():
    return spark.readStream.table("bronze_orders").where(quarantine_rules)
```
- Plus simple à lire, mais **deux lectures** de la source et deux checkpoints ; les métriques par règle sont sur la silver (drop).

## event log flow_progress
### Lire les métriques
```sql
SELECT e.dataset, e.name AS expectation,
       SUM(e.passed_records) AS passed, SUM(e.failed_records) AS failed
FROM (SELECT explode(from_json(details:flow_progress:data_quality:expectations,
        'array<struct<name:string, dataset:string, passed_records:int, failed_records:int>>')) AS e
      FROM event_log('<pipeline-id>')
      WHERE event_type = 'flow_progress')
GROUP BY ALL;

SELECT timestamp, origin.flow_name, details:flow_progress.data_quality.dropped_records
FROM event_log('<pipeline-id>')
WHERE event_type = 'flow_progress' AND details:flow_progress.data_quality IS NOT NULL;
```
- Structure : `details:flow_progress.data_quality.expectations` = tableau de `{name, dataset, passed_records, failed_records}` ; `dropped_records` est **un niveau au-dessus** (lignes rejetées par au moins une expectation drop).
- Filtrer la dernière update : sous-requête sur `event_type = 'create_update'` (`origin.update_id`).
- Accès : `event_log(pipeline_id)` (par défaut le **run-as** du pipeline) ; ou **publier l'event log dans UC** via le réglage `event_log` (`catalog`, `schema`, `name`) du pipeline pour le partager et l'alerter. Table cachée par défaut `event_log_<pipeline_id>` : ne pas la supprimer.
- UI : *Jobs & Pipelines* → pipeline → onglet **Tables** → *View data quality* (taux écrits / supprimés, échecs par expectation).
- Monitoring et alertes sur ces métriques (alertes SQL, tables système) : [03 — Event log](../04-monitoring-alerting/03-event-log.md).

## Expectations vs contraintes Delta
| | Expectation (pipeline) | `CHECK` / `NOT NULL` Delta | `PRIMARY KEY` / `FOREIGN KEY` (UC) |
|---|---|---|---|
| Portée | Datasets Lakeflow | **Toute écriture** sur la table, quel que soit l'outil | Informative |
| Ligne invalide | Warn / drop / fail | **Toute la transaction échoue** | Rien, jamais appliquée |
| Métriques | Event log | Non | — |
| Existant | — | `ADD CONSTRAINT` **vérifie** les lignes existantes avant d'ajouter | Non vérifié |
| Expression | SQL par ligne | Pas d'UDF, d'agrégat, de fenêtre | — |
| Bonus | Quarantaine possible | — | `RELY` : l'optimiseur peut supprimer un `DISTINCT` ou une jointure inutile (warehouse **Pro / Serverless** ou serverless compute) ; **résultats faux** si la donnée viole la clé |

```sql
ALTER TABLE main.silver.orders ADD CONSTRAINT positive_amount CHECK (amount > 0);
ALTER TABLE main.silver.orders ALTER COLUMN order_id SET NOT NULL;
ALTER TABLE main.gold.dim_customer ADD CONSTRAINT pk_cust PRIMARY KEY (customer_sk) RELY;
```
- PK / FK : DBR 11.3 LTS+, **GA en DBR 15.2+** ; contraintes `UNIQUE` en Public Preview (DBR 18.2+).

## Tableaux de comparaison / de décision
| Exigence | Choix |
|---|---|
| Mesurer sans rien bloquer | Warn (`expect`) |
| Exclure les lignes invalides, pertes acceptées | Drop |
| Exclure **et conserver** pour analyse, source lue une fois | Quarantaine (`expect_all` + flag + 2 vues) |
| Arrêter si un invariant est violé | Fail (sans métriques) |
| Unicité de PK, nombre de lignes, complétude | MV de validation + `expect_or_fail` |
| Bloquer l'aval si la validation échoue | Pipelines séparés + dépendance de tâche dans un job |
| Règles gérées par l'équipe qualité sans toucher au code | Table de règles + `get_rules()` (Python) |
| Rejet de toute écriture invalide, hors pipeline | `CHECK` Delta |
| JSON invalide après `try_parse_json` | `expect_or_drop("parsable", "payload IS NOT NULL")` ou quarantaine |

## Pièges d'examen
- `DROP ROW` quand il faut **conserver** les lignes invalides → quarantaine.
- `FAIL UPDATE` pour un contrôle non bloquant → warn ; chercher les métriques d'une règle fail : il n'y en a pas.
- Croire qu'une MV de validation en échec bloque les autres tables du même pipeline.
- Expectation avec sous-requête vers une autre table ou UDF Python : interdit.
- `CHECK` Delta en espérant rejeter seulement la ligne fautive : toute la transaction échoue.
- Expectation sur un **sink**, avec `AUTO CDC FROM SNAPSHOT` ou sur la cible d'un flow `REPLACE WHERE` : non supporté.
- Supposer qu'en mode continuous un fail ne touche que son flow : il arrête aussi les flows dépendants.
- `expect_all_or_drop` en SQL : n'existe pas (Python seulement) ; en SQL, plusieurs `CONSTRAINT`.
- Règle non NULL-safe dans un flag de quarantaine : lignes « perdues » entre les deux vues.

## Questions flash
1. Action par défaut d'une expectation ?
<details><summary>Réponse</summary>

Warn : la ligne invalide est écrite et la violation comptée.
</details>

2. Quelle action n'enregistre aucune métrique, et pourquoi ?
<details><summary>Réponse</summary>

Fail (`ON VIOLATION FAIL UPDATE` / `expect_or_fail`) : l'update échoue et la table est restaurée atomiquement.
</details>

3. Effet d'un fail en mode triggered sur les autres flows ?
<details><summary>Réponse</summary>

Les autres flows parallèles continuent ; seul le flow fautif échoue.
</details>

4. Sur quels objets les expectations sont-elles supportées ?
<details><summary>Réponse</summary>

Streaming tables, materialized views et temporary views (pas les sinks).
</details>

5. Trois éléments du pattern de quarantaine documenté ?
<details><summary>Réponse</summary>

Une table avec `expect_all(rules)` (warn), une colonne `is_quarantined = NOT(règles)`, deux vues filtrées sur ce flag.
</details>

6. Où se trouvent les compteurs par règle dans l'event log ?
<details><summary>Réponse</summary>

`details:flow_progress.data_quality.expectations` des événements `flow_progress`.
</details>

7. Et le nombre de lignes supprimées ?
<details><summary>Réponse</summary>

`details:flow_progress.data_quality.dropped_records`.
</details>

8. Comment contrôler l'unicité d'une clé primaire dans un pipeline ?
<details><summary>Réponse</summary>

Une MV `GROUP BY pk` avec `count` et `expect_or_fail("unique_pk", "num_entries = 1")`.
</details>

9. Les règles stockées dans une table sont-elles utilisables en SQL ?
<details><summary>Réponse</summary>

Non, le chargement dynamique (`get_rules`) est Python uniquement.
</details>

10. Différence entre une violation de `CHECK` Delta et un `expect_or_drop` ?
<details><summary>Réponse</summary>

`CHECK` fait échouer toute la transaction ; `expect_or_drop` retire seulement la ligne fautive et la compte.
</details>

## Sources
- https://docs.databricks.com/aws/en/ldp/expectations — actions, syntaxe, restrictions d'expression, triggered vs continuous, métriques, objets supportés et exclus
- https://docs.databricks.com/aws/en/ldp/expectation-patterns — quarantaine (Python et SQL), MV de validation, règles en table, avertissements d'orchestration
- https://docs.databricks.com/aws/en/ldp/monitor-event-logs — requête des métriques, `dropped_records`, `event_log()`, publication UC
- https://docs.databricks.com/aws/en/ldp/developer/python-ref — module `dp`, `temporary_view`, correspondance `dlt` → `dp`
- https://docs.databricks.com/aws/en/tables/constraints — `CHECK` / `NOT NULL` (transaction en échec, vérification de l'existant), PK / FK, `UNIQUE`
- https://docs.databricks.com/aws/en/sql/user/queries/query-optimization-constraints — `RELY`, compute requis, risque de résultats faux
