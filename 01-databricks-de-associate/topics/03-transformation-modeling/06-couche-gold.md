# Couche Gold : view, materialized view, streaming table, table — Databricks DE Associate
> Fiche détaillée du sujet « Gold » de la mind map de [03 — Transformation](../03-transformation-modeling.md). Section(s) du guide officiel : **3. Data Transformation and Modeling** — « Understand the difference between, and how to build, Gold layer objects such as materialized views, views, streaming tables, and tables for BI and analytics teams in Unity Catalog ».

## L'essentiel en 5 lignes
- Choisir un objet Gold, c'est choisir **quand** le calcul a lieu : à chaque lecture, au refresh, ou quand ton code tourne.
- **View** : seul le texte est stocké, recalcul à chaque lecture. **Temp view** : non enregistrée dans UC, portée session ou requête.
- **Materialized view (MV)** : résultat stocké, rafraîchi (manuel, `SCHEDULE`, `TRIGGER ON UPDATE`), incrémental si possible ; reflète updates et deletes.
- **Streaming table (ST)** : append, chaque ligne source traitée une fois ; changer la requête ne retraite pas l'existant (`FULL` refresh).
- **Table Delta** : écrite par ton code (`MERGE`). MV et ST tournent sur un pipeline serverless ; MV standalone sur warehouse Pro/Serverless.

## Arbre de décision : quel objet Gold ?
Pose les questions dans l'ordre, la première réponse « oui » donne l'objet :

1. Le résultat ne sert que dans ce notebook, cette requête ou cette étape de pipeline ? → **Temp view** (rien dans UC).
2. Logique légère (renommer, filtrer, sécuriser) qui doit être toujours à jour ? → **View**.
3. Source **append-only** (fichiers, événements) à traiter de façon incrémentale, chaque ligne une fois ? → **Streaming table**.
4. Agrégat ou jointure **coûteux**, lu souvent, sur une source qui reçoit updates et deletes ? → **Materialized view** (`SCHEDULE` ou `TRIGGER ON UPDATE`).
5. Upserts maison, colonnes identity, `OPTIMIZE`, contrôle total du code ? → **Table Delta** écrite par un job.

## 1. View (vue standard Unity Catalog)
```sql
CREATE OR REPLACE VIEW main.gold.v_orders_fr
COMMENT 'Commandes françaises pour la BI'
AS SELECT order_id, order_date, amount AS montant_ttc FROM main.silver.orders WHERE country = 'FR';

ALTER VIEW main.gold.v_orders_fr AS SELECT ...;        -- redéfinir
DROP VIEW IF EXISTS main.gold.v_orders_fr;
SHOW CREATE TABLE main.gold.v_orders_fr;               -- texte de la vue
```
```python
spark.read.table("main.gold.v_orders_fr")              # se lit comme une table
```
- « Creating a view does not process or write any data » : la requête s'exécute **à chaque lecture**.
- Usages Gold : renommer pour la BI, exposer un sous-ensemble, logique légère, **sécurité** (vues dynamiques : `session_user()` (ex-`current_user()`, alias déprécié), `is_account_group_member()` pour filtrer lignes/colonnes).
- Lecture : `SELECT` sur la vue + `USE CATALOG` + `USE SCHEMA` ; les droits du **propriétaire** sur les tables sous-jacentes sont vérifiés (SQL warehouses, standard compute, dedicated DBR 15.4 LTS+). Création : `CREATE TABLE` sur le schéma (les vues sont créées avec ce privilège) + `SELECT` sur les sources.

## 2. Temporary views
```python
df.createOrReplaceTempView("tmp_orders")                    # portée : SparkSession (notebook)
spark.sql("SELECT count(*) FROM tmp_orders")
df.createOrReplaceGlobalTempView("g_orders")                # legacy : global_temp.g_orders ; non supporté en serverless
```
```sql
CREATE OR REPLACE TEMPORARY VIEW tmp_orders AS SELECT * FROM main.silver.orders WHERE amount > 0;
```
- **Non enregistrée** dans Unity Catalog (pas de nom à 3 niveaux, pas de GRANT).
- Notebooks / jobs : portée du notebook / de la session, disparaît au détachement. Databricks SQL : portée d'**une requête** (un autre onglet ou dashboard ne la voit pas).
- Global temp views (`global_temp`) : **legacy**, déconseillées, **non supportées en serverless**.
- Dans un pipeline : `CREATE TEMPORARY VIEW` / `@dp.temporary_view` = étape intermédiaire non publiée.

## 3. Materialized view
### 3.1 Créer et rafraîchir
```sql
CREATE OR REPLACE MATERIALIZED VIEW main.gold.daily_revenue
  (CONSTRAINT revenue_pos EXPECT (revenue >= 0) ON VIOLATION DROP ROW)
CLUSTER BY (order_date)
COMMENT 'CA quotidien par pays'
SCHEDULE EVERY 1 HOUR                                    -- ou SCHEDULE CRON '0 0 6 * * ?' AT TIME ZONE 'Europe/Paris'
AS SELECT order_date, country, SUM(amount) AS revenue, COUNT(*) AS n_orders
   FROM main.silver.orders GROUP BY order_date, country;

REFRESH MATERIALIZED VIEW main.gold.daily_revenue;          -- synchrone par défaut
REFRESH MATERIALIZED VIEW main.gold.daily_revenue ASYNC;    -- rend la main, refresh en arrière-plan
REFRESH MATERIALIZED VIEW main.gold.daily_revenue FULL;     -- recalcul complet forcé
ALTER MATERIALIZED VIEW main.gold.daily_revenue ALTER SCHEDULE EVERY 2 HOURS;
DESCRIBE EXTENDED main.gold.daily_revenue;                  -- statut du dernier refresh
```
```sql
-- Refresh déclenché par les mises à jour des sources
CREATE OR REPLACE MATERIALIZED VIEW main.gold.kpi
TRIGGER ON UPDATE AT MOST EVERY INTERVAL 5 MINUTES     -- au plus un refresh toutes les 5 minutes
AS SELECT ...;
```
- **Prérequis** : workspace Unity Catalog avec **serverless**. Création sur un **SQL warehouse Pro ou Serverless** (pas Classic), dans un **pipeline**, ou depuis un notebook sur **serverless general compute en DBR 18.1+** (page *Compute requirements* MV/ST). Un **pipeline serverless** est créé automatiquement pour chaque MV standalone ; le créateur en est propriétaire.
- **Planification** : `SCHEDULE EVERY n HOURS|DAYS|WEEKS` (1–72 h, 1–31 j, 1–8 sem.), `SCHEDULE CRON` (quartz à 6 champs, fuseau requis via `AT TIME ZONE` ou fuseau de session), `TRIGGER ON UPDATE [AT MOST EVERY INTERVAL n MINUTES]`. Standalone = mode **triggered** uniquement.
- **`TRIGGER ON UPDATE`** : `AT MOST EVERY` vaut 1 minute par défaut et ne peut pas descendre sous 1 minute ; au plus 10 sources amont par MV ; au plus 1 000 pipelines avec `TRIGGER ON UPDATE` par workspace.
- **Incrémental** : sources Delta avec **row tracking** (deletion vectors recommandés) ; un **cost model** choisit incrémental ou complet ; `EXPLAIN CREATE MATERIALIZED VIEW ...` indique si la requête est incrémentalisable ; `REFRESH POLICY` force le choix.
- `CREATE` est **synchrone** : il bloque jusqu'au premier chargement.

### 3.2 Droits et limites

| Action | Droits |
|---|---|
| Créer | `CREATE MATERIALIZED VIEW` sur le schéma + `USE CATALOG/SCHEMA` + `SELECT` sur les sources |
| Rafraîchir | Propriétaire, ou `SELECT` **+** `REFRESH` sur la MV (le propriétaire doit garder `SELECT` sur les sources) |
| Lire | `SELECT` + `USE CATALOG/SCHEMA` |
| Supprimer | Propriétaire ou `MANAGE` |

- Limites : **pas de time travel** (« Time travel queries are not supported on materialized views »), pas d'`OPTIMIZE` / `VACUUM` manuels (maintenance automatique), pas de colonne **identity** ni de surrogate key, pas de `CLONE`, les expressions non-colonnes doivent avoir un **alias**, `sum` d'une colonne devenue entièrement NULL renvoie **0** (pas NULL), le change data feed doit être activé explicitement.
- Row filters / column masks : à déclarer **dans** le `CREATE`.

## 4. Streaming table
```sql
-- Ingestion de fichiers (Auto Loader)
CREATE OR REFRESH STREAMING TABLE main.bronze.sales
SCHEDULE EVERY 1 HOUR
AS SELECT *, _metadata.file_path AS src_file
   FROM STREAM read_files('/Volumes/main/raw/sales', format => 'json');

-- Lecture incrémentale d'une table Delta append-only
CREATE OR REFRESH STREAMING TABLE main.silver.sales_clean
AS SELECT * FROM STREAM(main.bronze.sales) WHERE amount IS NOT NULL;

REFRESH STREAMING TABLE main.silver.sales_clean;          -- traite les nouvelles lignes
REFRESH STREAMING TABLE main.silver.sales_clean FULL;     -- tronque et relit TOUTE la source
```
- « Each record is processed exactly one time, assuming an append-only source » : une ligne déjà traitée n'est **jamais** recalculée, même si la requête change.
- Source modifiée (update/delete) : la lecture en streaming **échoue** par défaut (sauf options `skipChangeCommits` en Python, ou lecture du change data feed) → pour un agrégat qui doit refléter les modifications, une **MV**.
- `FULL` refresh : dangereux si la source a une rétention courte (Kafka, fichiers purgés) → données perdues.
- Créer : **tout SQL warehouse UC, y compris Classic** (contrairement à la MV), un pipeline, ou un notebook sur serverless general compute en DBR 18.1+ ; privilège `CREATE TABLE` sur le schéma. Rafraîchir : propriétaire ou `SELECT` + `MANAGE` (sur serverless general compute, seul le propriétaire peut rafraîchir).
- Planification : mêmes clauses que la MV (`SCHEDULE`, `TRIGGER ON UPDATE`, au plus 10 sources amont).
- **Time travel** : possible sur une ST ; la doc conseille de rafraîchir la ST avant une requête de time travel.
- Commandes refusées sur une ST : `ALTER TABLE` (utiliser `ALTER STREAMING TABLE`), `CLONE`, `COPY INTO`, `RESTORE`, `TRUNCATE`, `CREATE OR REPLACE TABLE`, renommage, changement de propriétaire.

## 5. Table Delta « classique »
```sql
CREATE OR REPLACE TABLE main.gold.customer_ltv AS
SELECT customer_id, SUM(amount) AS ltv, MAX(order_date) AS last_order
FROM main.silver.orders GROUP BY customer_id;

MERGE INTO main.gold.dim_customer t USING main.silver.customers_changes s ON ...;   -- SCD maison
```
```python
gold_df.write.mode("overwrite").saveAsTable("main.gold.customer_ltv")
```
- Calcul **quand ton code tourne** (job planifié) ; aucune logique de refresh automatique.
- Tout est permis : `MERGE`, identity columns, time travel, `OPTIMIZE`, liquid clustering, contraintes `CHECK`, CDF.
- Coût : à toi de gérer l'incrémental (watermarks maison, `MERGE`), l'ordonnancement (Lakeflow Jobs) et la cohérence.

## 6. Dans un pipeline Lakeflow Spark Declarative Pipelines
### 6.1 Les datasets

| Dataset | SQL | Python (`from pyspark import pipelines as dp`) | Traitement |
|---|---|---|---|
| Streaming table | `CREATE OR REFRESH STREAMING TABLE x AS SELECT ... FROM STREAM(src)` | `@dp.table` renvoyant un DataFrame **streaming** | Incrémental, chaque ligne une fois |
| Materialized view | `CREATE OR REFRESH MATERIALIZED VIEW x AS SELECT ...` | `@dp.materialized_view` (DataFrame batch) | Recalcul de l'état courant, incrémental si possible (serverless) |
| View (publiée dans UC) | `CREATE VIEW x AS SELECT ...` | — | Non matérialisée ; pipeline UC en mode de publication par défaut ; pas d'expectations, pas de streaming |
| Temporary view | `CREATE TEMPORARY VIEW x AS ...` | `@dp.temporary_view` | Non publiée, visible **dans le pipeline** seulement |
| Sink | — | `dp.create_sink(...)` + `@dp.append_flow` | Écrit vers Kafka, Event Hubs, table Delta externe |

```python
from pyspark import pipelines as dp           # 'import dlt' fonctionne encore ; pipelines recommandé
from pyspark.sql import functions as F

@dp.table(comment="Silver incrémental")
@dp.expect_or_drop("valid_id", "order_id IS NOT NULL")
def silver_orders():
    return spark.readStream.table("bronze_orders")

@dp.materialized_view
def gold_daily_revenue():
    return (spark.read.table("silver_orders")
            .groupBy("order_date").agg(F.sum("amount").alias("revenue")))

@dp.temporary_view
def orders_fr():
    return spark.read.table("silver_orders").where("country = 'FR'")
```
- MV et ST d'un pipeline sont des **tables managées Unity Catalog** ; les temporary views ne servent qu'à l'intérieur du pipeline.
- Flows : **append flow** (plusieurs sources vers une ST), **AUTO CDC** (ex-`APPLY CHANGES INTO`, Python `dp.create_auto_cdc_flow`) avec `KEYS`, `SEQUENCE BY`, `STORED AS SCD TYPE 1 | 2` pour les dimensions Gold historisées.
- Modes d'update : **triggered** (traite ce qui est disponible puis s'arrête) ou **continuous** (garde les tables fraîches en continu).
- Une MV standalone (Databricks SQL) n'est qu'un pipeline serverless à un seul dataset, visible dans **Jobs & Pipelines** (filtre **MV/ST**).

## 7. Autres objets utiles en Gold (approfondissement)
- **Metric views** : mesures et dimensions métier définies en **YAML**, interrogées en SQL (couche sémantique).
- **Dynamic views** : contrôle d'accès ligne/colonne et masquage dans une vue.
- **Row filters / column masks** : fonctions attachées à une table (ou MV/ST) pour le même besoin, sans vue.

## Tableaux de comparaison / de décision

| | View | Materialized view | Streaming table | Table Delta |
|---|---|---|---|---|
| Stockage | Aucun (texte) | Résultat stocké (Delta) | Delta | Delta |
| Calcul | À chaque lecture | Au refresh | Au refresh / en continu | Quand ton code écrit |
| Fraîcheur | Toujours à jour | Celle du dernier refresh | Celle du dernier refresh | Celle du dernier job |
| Updates/deletes de la source | Reflétés | **Reflétés** au refresh | **Non** (append) ; erreur par défaut | Selon ton code |
| Incrémental | Sans objet | Oui si possible (cost model) | Oui, natif | À coder |
| Coût de lecture | Élevé si requête lourde | Faible | Faible | Faible |
| Time travel | — | Non | Oui (rafraîchir avant) | Oui |
| Création hors pipeline | Toute compute UC | Warehouse Pro/Serverless, notebook serverless DBR 18.1+ | Tout warehouse UC (même Classic), notebook serverless DBR 18.1+ | Toute compute UC |
| Privilège schéma | `CREATE TABLE` | `CREATE MATERIALIZED VIEW` | `CREATE TABLE` | `CREATE TABLE` |

| Besoin | Objet |
|---|---|
| Renommer / filtrer pour la BI, toujours à jour, requête légère | View |
| Masquer des colonnes selon le groupe de l'utilisateur | Dynamic view (ou column mask) |
| Agrégat coûteux lu par des dizaines de dashboards, source avec updates | **Materialized view** |
| Rafraîchir dès que la source change, sans planning fixe | MV avec `TRIGGER ON UPDATE` |
| Ingestion continue de fichiers / événements append-only, faible latence | **Streaming table** |
| Dimension SCD type 2 dans un pipeline | Streaming table cible d'**AUTO CDC** |
| Logique d'upsert complexe, identity columns, contrôle total | Table Delta + job |
| Étape intermédiaire d'un pipeline, non exposée | Temporary view |
| Résultat de requête partagé entre deux cellules d'un notebook | Temp view |

## Pièges d'examen
- View pour un agrégat lourd lu en permanence : recalculé à chaque lecture.
- Streaming table pour un agrégat sur une source avec updates/deletes : ST = append ; il faut une MV.
- MV créée sur un SQL warehouse **Classic** : impossible. Une **ST**, elle, peut être créée depuis un warehouse Classic.
- Changer la requête d'une ST et attendre un retraitement : seulement les nouvelles lignes → `FULL`.
- `REFRESH ... FULL` sur une ST lisant Kafka à rétention courte : perte des données anciennes.
- Croire qu'une MV supporte le time travel, `OPTIMIZE` ou une colonne identity : non. Le time travel reste possible sur une ST.
- Temp view visible depuis un autre notebook / une autre requête DBSQL : non.
- Global temp view en serverless : non supportée.
- Refresh d'une MV par un utilisateur avec seulement `SELECT` : il faut aussi `REFRESH` (ou être propriétaire).
- `@dp.table` qui renvoie un DataFrame **batch** : c'est `@dp.materialized_view` qu'il faut (le mapping documenté d'un `@dlt.table` batch est `@dp.materialized_view`).
- `CREATE VIEW` dans un pipeline avec `CONSTRAINT ... EXPECT` : non supporté (expectations sur ST, MV, temporary views).

## Questions flash
1. Quel objet ne stocke aucune donnée ?
<details><summary>Réponse</summary>

La view (standard ou temporaire) : seul le texte de la requête est enregistré.
</details>

2. Quel type de SQL warehouse faut-il pour créer une MV ?
<details><summary>Réponse</summary>

Pro ou Serverless (pas Classic).
</details>

3. Quelles sont les trois façons de rafraîchir automatiquement une MV standalone ?
<details><summary>Réponse</summary>

`SCHEDULE EVERY ...`, `SCHEDULE CRON ...`, `TRIGGER ON UPDATE` (plus le `REFRESH` manuel ou une tâche de job).
</details>

4. Quel privilège sur le schéma pour créer une MV ?
<details><summary>Réponse</summary>

`CREATE MATERIALIZED VIEW` (avec `USE CATALOG`, `USE SCHEMA`, `SELECT` sur les sources).
</details>

5. Après modification de la requête d'une ST, que deviennent les lignes déjà chargées ?
<details><summary>Réponse</summary>

Inchangées ; seules les nouvelles lignes suivent la nouvelle définition. `REFRESH STREAMING TABLE ... FULL` pour tout retraiter.
</details>

6. Quelle est la portée d'une temporary view en Databricks SQL ?
<details><summary>Réponse</summary>

Une seule requête.
</details>

7. Quel décorateur Python crée une materialized view dans un pipeline ?
<details><summary>Réponse</summary>

`@dp.materialized_view` (`from pyspark import pipelines as dp`).
</details>

8. Quelle condition côté source favorise le refresh incrémental d'une MV ?
<details><summary>Réponse</summary>

Sources Delta avec **row tracking** (deletion vectors recommandés) ; le cost model choisit ensuite.
</details>

9. Que renvoie `SUM(col)` dans une MV quand toutes les valeurs restantes sont NULL ?
<details><summary>Réponse</summary>

0 (et non NULL), limite documentée des MV.
</details>

10. Qui peut rafraîchir une MV ?
<details><summary>Réponse</summary>

Le propriétaire, ou un utilisateur ayant `SELECT` et `REFRESH` sur la MV ; le refresh tourne avec les droits du propriétaire.
</details>

## Sources
- https://docs.databricks.com/aws/en/views/ — types de vues, temporary views, global temp views legacy, droits propriétaire
- https://docs.databricks.com/aws/en/ldp/dbsql/materialized — MV en Databricks SQL, pipeline auto-créé, refresh SYNC/ASYNC, row tracking, limites (pas de time travel)
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-materialized-view — syntaxe, `SCHEDULE`, `TRIGGER ON UPDATE`, privilèges, limites
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-refresh-full — `REFRESH ... FULL | SYNC | ASYNC`
- https://docs.databricks.com/aws/en/ldp/dbsql/streaming — ST en Databricks SQL, `FULL` refresh, refresh avant time travel
- https://docs.databricks.com/aws/en/sql/mv-st/compute — prérequis compute (MV : warehouse Pro/Serverless ; ST : tout warehouse UC dont Classic ; notebook serverless DBR 18.1+) et privilèges MV/ST
- https://docs.databricks.com/aws/en/ldp/dbsql/schedule-refreshes — `TRIGGER ON UPDATE AT MOST EVERY INTERVAL 5 MINUTES`, minimum 1 minute, limites
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-streaming-table — `TRIGGER ON UPDATE` sur ST, commandes non supportées, refresh par le propriétaire sur serverless
- https://docs.databricks.com/aws/en/ldp/concepts — datasets, flows, triggered/continuous, MV/ST = tables managées UC
- https://docs.databricks.com/aws/en/ldp/developer/python-ref — `pyspark.pipelines`, décorateurs, `dlt` remplacé
- https://docs.databricks.com/aws/en/ldp/developer/ldp-sql-ref-create-view — `CREATE VIEW` dans un pipeline : UC, pas d'expectations ni de streaming
- https://docs.databricks.com/aws/en/compute/serverless/limitations — global temp views non supportées en serverless
- https://docs.databricks.com/aws/en/ldp/expectations — datasets supportant les expectations
