# Qualité des données : expectations, contraintes, quarantaine, monitoring — Databricks DE Associate
> Fiche détaillée du sujet « Qualité » de la mind map de [03 — Transformation](../03-transformation-modeling.md). Section(s) du guide officiel : **3. Data Transformation and Modeling** — « Apply data quality checks and validation rules to ensure reliable Silver and Gold datasets ».

## L'essentiel en 5 lignes
- Deux familles : les règles qui **agissent à l'écriture** (expectations, `CHECK`) et le monitoring qui **observe après coup**, sans jamais bloquer.
- Expectation : **warn** par défaut (ligne écrite, comptée), `DROP ROW` (supprimée, comptée), `FAIL UPDATE` (échec, rollback, **sans métriques**).
- Python : `@dp.expect`, `expect_or_drop`, `expect_or_fail` ; même action pour un groupe avec un dict `expect_all*` (**Python uniquement**).
- `CHECK` / `NOT NULL` Delta : une ligne invalide fait échouer **toute** la transaction ; PK/FK informatives. La quarantaine est un pattern à coder.
- Monitoring : **anomaly detection** (schéma : fraîcheur, complétude) et **data profiling** (ex-Lakehouse Monitoring, table : profils, dérive).

## 1. Expectations
### 1.1 Syntaxe
```sql
CREATE OR REFRESH STREAMING TABLE silver_orders (
  CONSTRAINT valid_id     EXPECT (order_id IS NOT NULL)          ON VIOLATION DROP ROW,
  CONSTRAINT valid_amount EXPECT (amount >= 0),                                  -- warn (défaut)
  CONSTRAINT valid_ts     EXPECT (order_ts IS NOT NULL)          ON VIOLATION FAIL UPDATE,
  CONSTRAINT known_status EXPECT (status IN ('O', 'F', 'P'))     ON VIOLATION DROP ROW
)
COMMENT 'Commandes validées'
AS SELECT * FROM STREAM(bronze_orders);
```
```python
from pyspark import pipelines as dp

@dp.table
@dp.expect("valid_amount", "amount >= 0")                         # warn
@dp.expect_or_drop("valid_id", "order_id IS NOT NULL")            # drop
@dp.expect_or_fail("valid_ts", "order_ts IS NOT NULL")            # fail
def silver_orders():
    return spark.readStream.table("bronze_orders")

rules = {"valid_id": "order_id IS NOT NULL", "valid_country": "country IS NOT NULL"}

@dp.materialized_view
@dp.expect_all_or_drop(rules)                                     # même action pour tout le groupe
def gold_orders():
    return spark.read.table("silver_orders")
```
- SQL : plusieurs expectations séparées par des **virgules** dans la liste entre parenthèses ; chacune a sa propre action ; **pas** de forme groupée.
- Python : un décorateur par expectation, ou `expect_all*` avec un dict `{nom: condition}` réutilisable entre datasets.
- Le **nom** doit être **unique par dataset** (réutilisable sur d'autres datasets).

### 1.2 Les trois actions

| Action | SQL | Python | Ligne invalide | Métriques | Effet sur l'update |
|---|---|---|---|---|---|
| **warn** (défaut) | `EXPECT (c)` | `expect`, `expect_all` | **Écrite** | Oui | Continue |
| **drop** | `ON VIOLATION DROP ROW` | `expect_or_drop`, `expect_all_or_drop` | **Supprimée** avant écriture | Oui (compteur de drops) | Continue |
| **fail** | `ON VIOLATION FAIL UPDATE` | `expect_or_fail`, `expect_all_or_fail` | Fait échouer l'update | **Non** | Échec + **rollback atomique** de la table |

- **Fail** en pipeline **triggered** : seul le flow fautif échoue, les flows parallèles continuent. En **continuous** : le flow **et ses dépendants** s'arrêtent, avec un message explicatif.

### 1.3 Ce que l'expression peut contenir
- Une expression SQL **booléenne** évaluée **ligne par ligne** : colonnes, littéraux, fonctions SQL (`IS NOT NULL`, `IN`, `rlike`, `length`, `CASE WHEN`...).
- **Interdit** : fonctions Python personnalisées (UDF), appels de services externes, sous-requêtes vers d'autres tables. Pas de contrôle « multi-lignes » (unicité, nombre de lignes) dans une expectation simple.
- Contrôles multi-lignes → **MV de validation** + `expect_or_fail` (section 3.2).
- NULL : la doc demande une condition qui s'évalue à **vrai ou faux** pour chaque ligne. Une règle comme `amount >= 0` vaut NULL si `amount` est NULL → écrire explicitement `amount IS NOT NULL AND amount >= 0` (NULL interdit) ou `amount IS NULL OR amount >= 0` (NULL toléré).

### 1.4 Où s'appliquent-elles ?
- Datasets supportés : **streaming tables**, **materialized views**, **temporary views** d'un pipeline (« Only streaming tables, materialized views, and temporary views support expectations »).
- Aussi sur les **MV / ST standalone** créées en Databricks SQL (clause `CONSTRAINT ... EXPECT` du `CREATE`).
- **Non supportées** : `CREATE VIEW` publiée par un pipeline, **sinks**, `AUTO CDC FROM SNAPSHOT`, tables cibles de flows `REPLACE WHERE`.

### 1.5 Voir les métriques
- UI du pipeline : onglet **Tables** → colonne *Expectations* → **View data quality** (pourcentage écrit/supprimé, action, taux et nombre d'échecs par expectation).
- **Event log** (toutes situations, seule option pour les MV/ST standalone) :
```sql
SELECT row_exp.dataset, row_exp.name,
       SUM(row_exp.passed_records) AS passed, SUM(row_exp.failed_records) AS failed
FROM (
  SELECT explode(from_json(details:flow_progress.data_quality.expectations,
         'array<struct<name: string, dataset: string, passed_records: int, failed_records: int>>')) AS row_exp
  FROM event_log('<pipeline_id>')
  WHERE event_type = 'flow_progress')
GROUP BY ALL;
```
- Les lignes supprimées sont aussi dans `details:flow_progress.data_quality.dropped_records`.
- Pas de métriques si : aucune expectation, opérateur non supporté, pas de mise à jour, ou action `FAIL`.

## 2. Contraintes Delta (`CHECK`, `NOT NULL`)
```sql
CREATE TABLE main.silver.payments (
  payment_id BIGINT NOT NULL,                      -- NOT NULL déclarable à la création
  amount     DECIMAL(12,2),
  status     STRING
);
ALTER TABLE main.silver.payments ADD CONSTRAINT amount_pos CHECK (amount >= 0);
ALTER TABLE main.silver.payments ADD CONSTRAINT status_ok CHECK (status IN ('PAID', 'REFUNDED'));
ALTER TABLE main.silver.payments ALTER COLUMN status SET NOT NULL;
ALTER TABLE main.silver.payments ALTER COLUMN status DROP NOT NULL;
ALTER TABLE main.silver.payments DROP CONSTRAINT amount_pos;
SHOW TBLPROPERTIES main.silver.payments;             -- les CHECK y apparaissent (aussi DESCRIBE DETAIL)
```
- Une écriture (`INSERT`, `MERGE`, `UPDATE`, `saveAsTable`, stream) contenant **une seule** ligne invalide → **la transaction entière échoue**, rien n'est écrit. C'est du « tout ou rien », contrairement à `DROP ROW`.
- `ADD CONSTRAINT` / `SET NOT NULL` **vérifient d'abord toutes les lignes existantes** et échouent si l'une viole la règle → nettoyer avant.
- Ajouter une contrainte peut **monter la version du protocole writer** (≥ 3) : les clients Delta externes anciens ne peuvent plus écrire. DBR 15.4 LTS+ : `DROP FEATURE` pour retirer les check constraints et rétrograder.
- **PRIMARY KEY / FOREIGN KEY / UNIQUE** : **informatives**, **non appliquées** (n'empêchent pas les doublons) ; utiles pour la documentation, les outils BI et certaines optimisations. PK/FK GA en DBR 15.2+ ; une FK référence une PK ou une contrainte unique ; CTAS n'accepte pas la clause de contraintes.
- Toutes les contraintes exigent **Delta Lake**.

| | Expectation | Contrainte Delta |
|---|---|---|
| Où | Pipeline Lakeflow, MV/ST standalone | Toute table Delta |
| Ligne invalide | Gardée (warn), supprimée (drop), ou échec (fail) | **Échec de toute la transaction** |
| Métriques | Oui (warn, drop) | Non (erreur) |
| Données existantes | ST : lignes déjà traitées non revérifiées (sauf `FULL` refresh) ; MV : recalculées au refresh | Vérifiées à l'ajout |
| Syntaxe | `CONSTRAINT c EXPECT (...)` / `@dp.expect*` | `ALTER TABLE ... ADD CONSTRAINT c CHECK (...)` |

## 3. Patterns de validation
### 3.1 Quarantaine (garder les lignes invalides à part)
```python
from pyspark import pipelines as dp
from pyspark.sql.functions import expr

rules = {"valid_pickup_zip": "(pickup_zip IS NOT NULL)", "valid_dropoff_zip": "(dropoff_zip IS NOT NULL)"}
quarantine_rules = "NOT({0})".format(" AND ".join(rules.values()))

@dp.table(private=True, partition_cols=["is_quarantined"])
@dp.expect_all(rules)                                   # warn : métriques gardées, rien n'est perdu
def trips_quarantine():
    return spark.readStream.table("raw_trips").withColumn("is_quarantined", expr(quarantine_rules))

@dp.temporary_view
def valid_trips():
    return spark.read.table("trips_quarantine").filter("is_quarantined = false")

@dp.temporary_view
def invalid_trips():
    return spark.read.table("trips_quarantine").filter("is_quarantined = true")
```
```sql
-- Hors pipeline : même idée avec une table + deux vues
CREATE OR REPLACE TABLE main.silver.orders_flagged AS
SELECT *, NOT (order_id IS NOT NULL AND amount IS NOT NULL AND amount >= 0) AS is_quarantined
FROM main.bronze.orders;
CREATE OR REPLACE VIEW main.silver.orders_valid   AS SELECT * FROM main.silver.orders_flagged WHERE NOT is_quarantined;
CREATE OR REPLACE VIEW main.silver.orders_invalid AS SELECT * FROM main.silver.orders_flagged WHERE is_quarantined;
```
- Avantages : métriques conservées (warn), lignes invalides **inspectables** et **rejouables** après correction, aucun échec de pipeline.
- La quarantaine n'est **jamais automatique** : c'est un pattern à coder.
- Attention aux NULL dans les règles : `NOT (cond)` vaut NULL si `cond` est NULL → écrire des règles qui renvoient toujours vrai/faux (`IS NOT NULL AND ...`, `coalesce(cond, false)`).

### 3.2 Unicité et nombre de lignes : MV de validation
```python
@dp.materialized_view(name="report_pk_tests")
@dp.expect_or_fail("unique_pk", "num_entries = 1")
def validate_pk_uniqueness():
    return spark.read.table("report").groupBy("pk").count().withColumnRenamed("count", "num_entries")

@dp.materialized_view(name="count_verification")
@dp.expect_or_fail("no_rows_dropped", "a_count == b_count")
def validate_row_counts():
    return spark.sql("SELECT * FROM (SELECT COUNT(*) AS a_count FROM table_a), (SELECT COUNT(*) AS b_count FROM table_b)")
```
- Une table de validation **ne bloque pas** les datasets en aval du même pipeline. Pour empêcher l'aval de tourner en cas d'échec : deux pipelines (ou tâches) avec une **dépendance** dans un job Lakeflow.

### 3.3 Règles portables (stockées dans une table)
```python
from pyspark.sql import functions as F

def get_rules(tag):
    rows = spark.read.table("main.ops.dq_rules").filter(F.col("tag") == tag).collect()
    return {r["name"]: r["constraint"] for r in rows}

@dp.table
@dp.expect_all_or_drop(get_rules("validity"))
def raw_farmers_market():
    return spark.readStream.table("bronze_farmers_market")
```
- Table de règles avec colonnes `name`, `constraint`, `tag` (ou un module Python). Le chargement dynamique des règles n'est **pas possible en SQL**.

### 3.4 Hors pipeline (jobs, notebooks)
```python
bad = spark.table("main.silver.orders").filter("amount < 0 OR order_id IS NULL").count()
assert bad == 0, f"{bad} lignes invalides"        # fait échouer la tâche du job → retries / alertes
dups = spark.table("main.silver.orders").groupBy("order_id").count().filter("count > 1").count()
```
- Une tâche de job en échec déclenche les retries, notifications et arrête les tâches dépendantes ([fiche 04 — Jobs](../04-lakeflow-jobs.md)).

## 4. Data quality monitoring
### 4.1 Anomaly detection
- Activation **par schéma** (Catalog Explorer → schéma → *Details* → **Data Quality Monitoring** → *Enable*), ou jusqu'à **50 schémas** d'un coup depuis l'onglet *Details* du catalog.
- Contrôles automatiques sur **toutes les tables** du schéma, en priorisant les plus importantes :
  - **Freshness** : modèle par table appris sur l'**historique des commits** ; un commit anormalement en retard → table *stale*.
  - **Completeness** : plage attendue du nombre de lignes écrites sur **24 h**, apprise sur l'historique ; en dessous → table *incomplete*.
  - Bêta : pourcentage de NULL par colonne, découpage de la complétude par colonnes.
- Résultats : indicateurs de santé dans Catalog Explorer, UI de résultats, table système **`system.data_quality_monitoring.table_results`** ; alertes configurables ; vue d'ensemble (pourcentage de tables saines) pour les admins.
- Droits : `MANAGE` sur le schéma ou le catalog pour activer ; `SELECT` sur la table pour les détails.
- Limites : **pas de vues ni de tables étrangères** ; un scan peut mettre jusqu'à 2 semaines à couvrir une table peu prioritaire.

### 4.2 Data profiling (ex-Lakehouse Monitoring)
- Activation **par table** (Delta ou Iceberg managée UC) ; droits `MANAGE` + `SELECT` + `USE CATALOG/SCHEMA`.
- Types de profil : **Snapshot** (toute la table à chaque refresh, max 4 To), **Time series** (fenêtres sur une colonne timestamp), **Inference** (tables d'inférence de modèles : entrées, prédictions, labels).
- Produit deux **tables de métriques** Delta (profil : statistiques ; **drift** : évolution dans le temps), un **dashboard** auto-généré, des **alertes** sur les métriques ; *slices* pour calculer les métriques par sous-ensemble ; métriques personnalisées.
- Calcul en serverless (jobs), facturé dans le produit **`DATA_QUALITY_MONITORING`** comme l'anomaly detection ; ne modifie **pas** la table surveillée.

| | Expectations / `CHECK` | Anomaly detection | Data profiling |
|---|---|---|---|
| Moment | **À l'écriture** | Après coup, en continu | Après coup, planifié |
| Niveau | Dataset / table | **Schéma** | **Table** |
| Effet | Garder / supprimer / échouer | Signaler (stale, incomplete) | Statistiques, dérive, alertes |
| Configuration | Règles écrites par toi | Aucune règle (appris sur l'historique) | Type de profil, slices |

## Tableaux de comparaison / de décision

| Besoin | Solution |
|---|---|
| Suivre un taux de lignes douteuses sans rien bloquer | Expectation **warn** |
| Écarter les lignes sans clé, le pipeline continue | `ON VIOLATION DROP ROW` / `expect_or_drop` |
| Arrêter tout si une règle critique est violée | `ON VIOLATION FAIL UPDATE` / `expect_or_fail` |
| Même règles sur 20 tables | `expect_all*` + dict (ou table de règles) |
| Garder les lignes invalides pour analyse | Pattern **quarantaine** |
| Garantir l'unicité d'une PK dans un pipeline | MV de validation `GROUP BY pk` + `expect_or_fail` |
| Interdire des montants négatifs dans une table Delta hors pipeline | `CHECK (amount >= 0)` |
| Colonne obligatoire | `NOT NULL` |
| Détecter une table qui n'est plus alimentée | **Anomaly detection** (freshness) |
| Détecter une dérive de distribution d'une colonne | **Data profiling** (drift metrics) |

## Pièges d'examen
- Expectation sans `ON VIOLATION` : la ligne est **gardée** (warn), pas supprimée.
- Chercher les métriques d'une expectation `FAIL UPDATE` : il n'y en a pas.
- `expect_all` en SQL : n'existe pas ; plusieurs `CONSTRAINT` séparées par des virgules.
- Unicité ou nombre de lignes dans une expectation simple : impossible (pas d'agrégat/sous-requête) → MV de validation.
- `CHECK` rejette **toute** la transaction, pas seulement la ligne fautive.
- `ADD CONSTRAINT` sur une table contenant déjà des lignes invalides : échec.
- `PRIMARY KEY` empêche les doublons : faux, informative.
- Quarantaine « automatique » : n'existe pas, c'est un pattern.
- Expectation sur une `CREATE VIEW` de pipeline ou un sink : non supportée.
- Fail en mode continuous : le flow **et ses dépendants** s'arrêtent (triggered : seulement le flow fautif).
- Confondre anomaly detection (schéma, fraîcheur/complétude, sans règles) et data profiling (table, statistiques/dérive).
- Croire que le monitoring bloque une écriture : il observe seulement.

## Questions flash
1. Action par défaut d'une expectation ?
<details><summary>Réponse</summary>

**warn** : la ligne invalide est écrite et la violation comptée.
</details>

2. Équivalent Python de `ON VIOLATION DROP ROW` ?
<details><summary>Réponse</summary>

`@dp.expect_or_drop("nom", "condition")`.
</details>

3. Que se passe-t-il pour la table cible quand une expectation `FAIL UPDATE` est violée ?
<details><summary>Réponse</summary>

L'update échoue et la transaction est annulée atomiquement (la table reste dans son état précédent) ; pas de métriques.
</details>

4. Comment appliquer un même dict de règles avec action drop ?
<details><summary>Réponse</summary>

`@dp.expect_all_or_drop(rules)` (Python uniquement).
</details>

5. Quels datasets supportent les expectations ?
<details><summary>Réponse</summary>

Streaming tables, materialized views et temporary views (dans un pipeline, ou MV/ST standalone).
</details>

6. Un `INSERT` de 1 000 lignes dont une viole un `CHECK` : combien de lignes écrites ?
<details><summary>Réponse</summary>

0 : toute la transaction échoue.
</details>

7. Comment vérifier l'unicité d'une clé dans un pipeline ?
<details><summary>Réponse</summary>

MV de validation `groupBy("pk").count()` + `@dp.expect_or_fail("unique_pk", "num_entries = 1")`.
</details>

8. Que vérifie l'anomaly detection, et à quel niveau s'active-t-elle ?
<details><summary>Réponse</summary>

Fraîcheur (commits en retard) et complétude (lignes des dernières 24 h) ; par schéma (jusqu'à 50 schémas à la fois depuis le catalog).
</details>

9. Dans quel produit de facturation tombe le data quality monitoring ?
<details><summary>Réponse</summary>

`DATA_QUALITY_MONITORING` (DBU serverless).
</details>

10. Où trouver les métriques d'expectation d'une MV standalone créée en Databricks SQL ?
<details><summary>Réponse</summary>

Dans l'event log du pipeline (`event_log(...)`, événements `flow_progress`) ; pas dans l'UI.
</details>

## Points non confirmés
- Sort d'une ligne dont la condition d'expectation s'évalue à NULL (comptée comme violation ou comme succès) : la page *Expectations* ne le précise pas. D'où la règle ci-dessus : ne jamais laisser une condition renvoyer NULL.

## Sources
- https://docs.databricks.com/aws/en/ldp/expectations — syntaxe, actions, datasets supportés, métriques, triggered vs continuous, limites
- https://docs.databricks.com/aws/en/ldp/expectation-patterns — quarantaine, MV de validation PK / nombre de lignes, règles portables
- https://docs.databricks.com/aws/en/ldp/monitor-event-logs — requête `event_log`, `flow_progress`, `data_quality.expectations`
- https://docs.databricks.com/aws/en/ldp/developer/ldp-sql-ref-create-view — pas d'expectations sur `CREATE VIEW` de pipeline
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-materialized-view — expectations sur MV standalone
- https://docs.databricks.com/aws/en/tables/constraints — `CHECK`, `NOT NULL`, vérification des données existantes, protocole, PK/FK/UNIQUE informatives
- https://docs.databricks.com/aws/en/data-quality-monitoring — anomaly detection + data profiling, serverless, `DATA_QUALITY_MONITORING`
- https://docs.databricks.com/aws/en/data-quality-monitoring/anomaly-detection/ — activation par schéma, freshness/completeness, table système, limites
- https://docs.databricks.com/aws/en/data-quality-monitoring/data-profiling/ — types de profil, tables de métriques, dashboard, droits
