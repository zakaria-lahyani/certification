# Modèle en étoile — Databricks DE Professional
> Fiche détaillée du sujet « Etoile » de la mind map de [09 — Data Modeling](../09-data-modeling.md). Section(s) du guide officiel : **Section 9 — Data Modeling** (objectif 2 : « Design dimensional models for analytical workloads… »).

## L'essentiel en 5 lignes
- **Table de faits** : mesures numériques au **grain le plus fin**, **étroite** (clés + mesures) ; en pipeline : **streaming table** alimentée depuis silver ; clusterisée sur date + clés étrangères.
- **Dimensions** : attributs descriptifs ; en pipeline : **materialized view**, ou **streaming table SCD type 2** via `AUTO CDC ... STORED AS SCD TYPE 2` (colonnes `__START_AT` / `__END_AT`, ligne courante = `__END_AT IS NULL`).
- **Clé naturelle** si stable ; sinon clé de **substitution déterministe et ordonnée** ; `IDENTITY` = **BIGINT**, unique mais **non consécutive**, seulement si l'amont est en ajout seul et **jamais rafraîchi entièrement** ; **jamais** dans une MV ; éviter `sha2()`.
- **PK / FK informatives**, jamais appliquées (seuls `NOT NULL` et `CHECK` le sont) ; avec **`RELY`**, l'optimiseur supprime un `DISTINCT` et **élimine un `LEFT JOIN`** inutile (SQL warehouse **pro / serverless** ou compute serverless).
- Place dans le médaillon : silver conforme (3NF, Data Vault) → **gold en étoile** ; étoile plutôt que flocon pour la BI ; le **grain** s'écrit dans le commentaire de la table.

## L'étoile dans le Lakehouse
### Médaillon et modélisation
| Couche | Contenu | Modélisation typique |
|---|---|---|
| Bronze | Brut, tel que reçu | Aucune (copie de la source, métadonnées d'ingestion) |
| Silver | Nettoyé, dédupliqué, conforme | 3NF ou Data Vault, entités intégrées |
| **Gold** | Prêt pour la consommation | **Étoile** (faits + dimensions), agrégats, métriques |

- **Étoile** : une table de faits entourée de dimensions **dénormalisées**, une seule jointure par dimension.
- **Flocon** : dimensions normalisées en sous-dimensions (produit → catégorie → département) ; plus de jointures, moins adapté à la BI. Les metric views savent toutefois modéliser un flocon par `joins` imbriqués (voir [07 — Metric views](07-metric-views.md)).
- Avantages sur Databricks : petites dimensions **broadcastées**, filtres de dimension propagés aux faits par **dynamic file pruning** (si les faits sont clusterisés sur les FK), Entity Relationship Diagram dans Catalog Explorer grâce aux PK/FK.

### Le grain
- Le **grain** = ce que représente **une ligne** de la table de faits (« 1 ligne par ligne de commande »). C'est la première décision de design, avant les dimensions et les mesures.
- Le documenter dans le **commentaire** de la table (`COMMENT 'Grain = 1 ligne de commande'`) : visible dans Catalog Explorer, utilisé par la recherche et par les assistants IA.
- Mélanger deux grains dans une table (lignes de commande et totaux de commande) → double comptage.

## Faits étroits au grain fin
### Règles de conception
- **Étroite** : uniquement des **clés** (vers les dimensions) et des **mesures** numériques. Les attributs descriptifs restent dans les dimensions.
- **Grain le plus fin** disponible : on peut toujours agréger, jamais désagréger.
- Mesures **additives** de préférence (montant, quantité) ; les ratios (panier moyen, taux) ne se stockent pas, ils se **définissent** en mesure de metric view.
- Types : `DECIMAL` pour les montants (un `SUM` sur `FLOAT`/`DOUBLE` empêche en plus le refresh incrémental d'une MV en aval).

### Implémentation
```sql
CREATE TABLE prod.gold.fact_sales (
  sale_id     BIGINT NOT NULL,
  order_id    BIGINT,
  sale_date   DATE,
  customer_sk BIGINT,
  product_sk  BIGINT,
  quantity    INT,
  amount      DECIMAL(18,2)
)
CLUSTER BY (sale_date, customer_sk)
COMMENT 'Faits de vente. Grain = 1 ligne de commande';
```
En pipeline Lakeflow (recommandation du guide de modélisation dimensionnelle) :
```sql
CREATE OR REFRESH STREAMING TABLE fact_orders
COMMENT 'One row per order line, keyed to dimensions'
CLUSTER BY (order_date, customer_id)
AS SELECT order_line_id, order_id, order_date, customer_id, product_id, quantity, amount
FROM STREAM(orders_silver);
```
```python
from pyspark import pipelines as dp

@dp.table(name="fact_orders", comment="One row per order line, keyed to dimensions")
def fact_orders():
    return spark.readStream.table("orders_silver").select(
        "order_line_id", "order_id", "order_date", "customer_id", "product_id", "quantity", "amount")
```
- Faits = **streaming tables** (incrémental, quasi temps réel) ; pour retraiter une **fenêtre** de faits (données tardives, corrections), un flow **`REPLACE WHERE`**.
- Un agrégat gold qui doit refléter les corrections de l'historique n'est **pas** une streaming table mais une **materialized view** (voir [06 — Materialized views](06-materialized-views.md)).
- Layout des faits : voir [02 — Liquid Clustering](02-liquid-clustering.md).

## Dimensions SCD2 avec AUTO CDC
### Choisir l'objet de la dimension
| Besoin | Objet (pipeline) |
|---|---|
| Dimension sans historique, recalculable | **Materialized view** |
| Dernière valeur seulement, depuis un flux de changements | Streaming table + `AUTO CDC ... STORED AS SCD TYPE 1` |
| **Historique** des versions (adresse, segment à la date de la vente) | Streaming table + `AUTO CDC ... STORED AS SCD TYPE 2` |
| Dimension date | **MV** générée par `sequence()` + `explode()` |

### SCD type 2 : syntaxe
```sql
CREATE OR REFRESH STREAMING TABLE dim_customer_hist;

CREATE FLOW customer_scd2 AS AUTO CDC INTO dim_customer_hist
FROM STREAM(prod.silver.customers_cdc)
KEYS (customer_id)
APPLY AS DELETE WHEN operation = 'DELETE'
SEQUENCE BY sequence_num
COLUMNS * EXCEPT (operation, sequence_num)
STORED AS SCD TYPE 2
TRACK HISTORY ON * EXCEPT (last_login_ts);
```
```python
from pyspark import pipelines as dp
from pyspark.sql.functions import expr

dp.create_streaming_table("dim_customer_hist")
dp.create_auto_cdc_flow(
    target="dim_customer_hist",
    source="customers_cdc",
    keys=["customer_id"],
    sequence_by="sequence_num",
    apply_as_deletes=expr("operation = 'DELETE'"),
    except_column_list=["operation", "sequence_num"],
    stored_as_scd_type="2",
    track_history_except_column_list=["last_login_ts"],
)
```
| Élément | Règle |
|---|---|
| Cible | Une **streaming table** créée d'abord, alimentée par le flow |
| `KEYS` | Clé métier de la dimension |
| `SEQUENCE BY` | Ordre des **événements** (pas d'arrivée) ; plusieurs colonnes via `STRUCT(ts, id)` |
| Colonnes ajoutées (type 2) | `__START_AT`, `__END_AT` : valeur de séquence de début et de fin de la version |
| Version courante | `__END_AT IS NULL` |
| `TRACK HISTORY ON * EXCEPT (...)` | Les colonnes exclues mettent à jour la ligne courante **sans** nouvelle version |
| Type 1 | Écrase ; pas de `__START_AT` / `__END_AT` |
| Données désordonnées | Placées selon `SEQUENCE BY` ; en type 2, chaque version est conservée dans l'ordre |
| Édition | Serverless, ou Lakeflow **Pro / Advanced** |

### Jointure fait ↔ dimension SCD2
```sql
-- Version de la dimension valide à la date de la vente (as-of join)
SELECT f.sale_id, f.amount, d.segment
FROM prod.gold.fact_sales f
JOIN prod.gold.dim_customer_hist d
  ON f.customer_id = d.customer_id
 AND f.sale_ts >= d.__START_AT
 AND (f.sale_ts < d.__END_AT OR d.__END_AT IS NULL);
```
- Ce join suppose que `SEQUENCE BY` est un timestamp comparable à la date de l'événement de fait (sinon, matérialiser une clé de version dans les faits).
- Détails CDC (sources, `APPLY AS TRUNCATE`, snapshots) : voir [02 — CDC pipelines](../02-ingestion-acquisition/03-cdc-pipelines.md).

### Dimension date
```sql
CREATE OR REFRESH MATERIALIZED VIEW dim_date AS
SELECT d AS date_key,
       year(d) AS year, quarter(d) AS quarter, month(d) AS month,
       date_format(d, 'EEEE') AS day_name,
       dayofweek(d) IN (1, 7) AS is_weekend
FROM (SELECT explode(sequence(DATE'2020-01-01', DATE'2030-12-31', INTERVAL 1 DAY)) AS d);
```
- Données de référence **statiques**, générées, pas lues depuis une source.

## IDENTITY BIGINT et clés de substitution
### Naturelle ou substitution ?
- **Naturelle** si l'identifiant source est **stable** et utilisable (guide Lakeflow).
- **Substitution** seulement si la source **réutilise** ou **change** ses identifiants, ou pour fusionner plusieurs sources.
- Une clé de substitution doit être **déterministe** (la même entité reçoit la même clé à chaque reconstruction) et **ordonnée** (bonne pour le clustering).

### Colonnes d'identité
```sql
CREATE TABLE prod.gold.dim_customer (
  customer_sk BIGINT NOT NULL GENERATED ALWAYS AS IDENTITY (START WITH 1 INCREMENT BY 1),
  customer_id STRING NOT NULL,
  name        STRING,
  region      STRING
) COMMENT 'Dimension client. Grain = 1 client';

INSERT INTO prod.gold.dim_customer (customer_id, name, region)
SELECT customer_id, name, region FROM prod.silver.customers;

ALTER TABLE prod.gold.dim_customer ALTER COLUMN customer_sk SYNC IDENTITY;
```
| Règle | Détail |
|---|---|
| Type | **BIGINT uniquement** ; échec d'écriture si dépassement |
| Valeurs | **Uniques**, dans le sens du pas, **pas forcément consécutives** |
| `ALWAYS` / `BY DEFAULT` | `ALWAYS` interdit les valeurs manuelles ; `BY DEFAULT` les autorise |
| `START WITH` / `INCREMENT BY` | Défaut 1 / 1 ; pas négatif possible, **jamais 0** |
| Concurrence | Désactive par défaut les **transactions concurrentes** ; Beta « concurrent identity columns » en DBR 19+ (tables managées avec catalog commits) |
| Modifications | Pas d'`ALTER TABLE` pour ajouter/changer une identité ; valeur d'une ligne non modifiable |
| CTAS | Non supporté : créer la table puis `INSERT` |
| Partition | Impossible de partitionner par une colonne d'identité |
| Resynchroniser | `ALTER TABLE ... ALTER COLUMN ... SYNC IDENTITY` |
| API Scala/Python | DBR 16.0+ |
| **Materialized views** | **Pas de colonnes d'identité ni de clés de substitution** |

### Ce qu'il ne faut pas faire
| Approche | Problème |
|---|---|
| `IDENTITY` sur une table **reconstruite** (full refresh) | Renumérotation → jointures fait-dimension cassées |
| `monotonically_increasing_id()` | Change à chaque exécution, pas stable |
| `sha2(natural_key, 256)` | Déterministe mais **non ordonnée** : disperse les lignes, nuit au clustering / Z-order |
| `row_number()` sans ordre stable | Non déterministe |

## PK FK RELY
### Contraintes sur Databricks
| Contrainte | Appliquée ? | Remarques |
|---|---|---|
| `NOT NULL` | **Oui** | Vérifiée sur l'existant à l'ajout |
| `CHECK` | **Oui** | Ajout refusé si des lignes existantes violent l'expression ; pas d'UDF, d'agrégat ni de fenêtre |
| `PRIMARY KEY` | **Non** (informative) | Tables UC Delta ; GA en DBR 15.2+ |
| `FOREIGN KEY` | **Non** (informative) | Référence une PK ou une contrainte unique |
| `UNIQUE` | **Non** (informative) | **Public Preview**, DBR 18.2+ ; NULL autorisés et distincts |

```sql
ALTER TABLE prod.gold.dim_customer
  ADD CONSTRAINT dim_customer_pk PRIMARY KEY (customer_sk) RELY;
ALTER TABLE prod.gold.fact_sales
  ADD CONSTRAINT fk_customer FOREIGN KEY (customer_sk) REFERENCES prod.gold.dim_customer;
ALTER TABLE prod.gold.fact_sales
  ADD CONSTRAINT amount_positive CHECK (amount >= 0);

DESCRIBE TABLE EXTENDED prod.gold.fact_sales;
SELECT * FROM prod.information_schema.table_constraints WHERE table_schema = 'gold';
```
- Déclarer les colonnes de PK `NOT NULL`.
- Ajouter la **PK avant** la FK qui la référence ; colonnes de FK mappées **par position** (types et nombre identiques).
- **CTAS** n'accepte pas de clause de contrainte : `ALTER TABLE ... ADD CONSTRAINT` après.
- Ajouter une contrainte peut **upgrader le protocole writer** (compatibilité des clients Delta externes).
- Iceberg managé : contraintes **non supportées**.

### Ce que permet RELY
- **Suppression du `DISTINCT`** sur une colonne PK/unique.
- **Élimination de jointure** : un `LEFT OUTER JOIN` vers une dimension sur sa PK, sans aucune colonne de la dimension lue, est supprimé (chaque fait trouve au plus une ligne).
- Compute : SQL warehouse **pro ou serverless**, ou **compute serverless** ; pas de warehouse classic.
- Risque : une contrainte `RELY` **fausse** (doublons) donne des **résultats faux**. Valider l'unicité dans le pipeline (expectations, voir [03 — Expectations](../03-data-manipulation/06-expectations.md)).
```sql
EXPLAIN
SELECT f.sale_date, SUM(f.amount)
FROM prod.gold.fact_sales f
LEFT JOIN prod.gold.dim_customer c ON f.customer_sk = c.customer_sk
GROUP BY f.sale_date;      -- aucune jointure dans le plan avec la PK RELY
```

## Tableaux de comparaison / de décision
| Question | Réponse |
|---|---|
| Faits : objet de pipeline ? | Streaming table (depuis silver) |
| Dimension sans historique ? | Materialized view |
| Dimension avec historique ? | Streaming table SCD 2 via `AUTO CDC` |
| Clé de dimension, source stable ? | Clé naturelle |
| Clé de dimension, source qui réutilise ses ID, table reconstruite ? | Clé déterministe ordonnée dérivée de la clé naturelle |
| Clé de dimension, table en ajout seul jamais reconstruite ? | `IDENTITY` possible |
| Supprimer des jointures inutiles des dashboards ? | PK `RELY` + warehouse pro/serverless |
| Empêcher les doublons de clé ? | Dédupliquer dans le pipeline ; la PK ne bloque rien |

## Pièges d'examen
- **Compter sur la PK pour rejeter les doublons** : PK/FK jamais appliquées.
- **`RELY` sur une clé non unique** : résultats faux.
- **Élimination de jointure sur un warehouse classic** : non supportée.
- **`IDENTITY` dans une materialized view** : non supporté.
- **`IDENTITY` déclarée dans un CTAS** ou ajoutée par `ALTER TABLE` : impossible.
- **Croire que les valeurs `IDENTITY` sont consécutives** : uniques mais avec trous.
- **`sha2()` ou `monotonically_increasing_id()`** comme clé : non ordonnée / instable.
- **Dimension à historique en MV** : la MV recalcule l'état courant, pas l'historique ; SCD 2 via `AUTO CDC`.
- **Stocker un ratio dans les faits** puis le moyenner : faux ; mesure de metric view.
- **Flocon pour la BI** : plus de jointures ; préférer l'étoile en gold.

## Questions flash
1. Qu'est-ce qu'une table de faits « étroite » ?
<details><summary>Réponse</summary>

Une table qui ne contient que des **clés** vers les dimensions et des **mesures** numériques, au grain le plus fin.
</details>

2. Objets de pipeline recommandés pour faits et dimensions ?
<details><summary>Réponse</summary>

Faits : **streaming tables** ; dimensions : **materialized views**, ou streaming tables **SCD 2** si historique.
</details>

3. Colonnes ajoutées par `STORED AS SCD TYPE 2` ?
<details><summary>Réponse</summary>

`__START_AT` et `__END_AT` ; la version courante a `__END_AT` à NULL.
</details>

4. Type et garanties d'une colonne `IDENTITY` ?
<details><summary>Réponse</summary>

**BIGINT** ; valeurs **uniques** dans le sens du pas, **pas forcément consécutives**, non modifiables.
</details>

5. Quand une colonne `IDENTITY` est-elle acceptable pour une dimension en pipeline ?
<details><summary>Réponse</summary>

Seulement si l'amont est **en ajout seul** et **jamais rafraîchi entièrement** ; sinon une reconstruction renumérote.
</details>

6. Pourquoi éviter `sha2(natural_key)` comme clé de substitution ?
<details><summary>Réponse</summary>

Non **ordonnée** : elle disperse les lignes et nuit au Liquid Clustering / Z-order.
</details>

7. Quelles contraintes sont appliquées par Databricks ?
<details><summary>Réponse</summary>

**`NOT NULL`** et **`CHECK`** ; PK, FK et UNIQUE sont informatives.
</details>

8. Deux optimisations permises par `RELY` ?
<details><summary>Réponse</summary>

Suppression d'un **`DISTINCT`** sur la clé et **élimination d'un `LEFT JOIN`** dont aucune colonne n'est lue.
</details>

9. Sur quel compute ces optimisations fonctionnent-elles ?
<details><summary>Réponse</summary>

SQL warehouse **pro ou serverless**, ou compute serverless (pas classic).
</details>

10. Comment générer une dimension date ?
<details><summary>Réponse</summary>

En MV, avec `explode(sequence(date_debut, date_fin, INTERVAL 1 DAY))`, sans source externe.
</details>

## Sources
- https://docs.databricks.com/aws/en/ldp/best-practices/dimensional-modeling — faits en streaming tables, dimensions en MV / SCD 2, clés naturelles, IDENTITY, hash déconseillé, dimension date, REPLACE WHERE
- https://docs.databricks.com/aws/en/ldp/cdc — `AUTO CDC`, SCD 1/2, `__START_AT` / `__END_AT`, `TRACK HISTORY`, `SEQUENCE BY`
- https://docs.databricks.com/aws/en/delta/generated-columns — colonnes d'identité : BIGINT, non consécutives, concurrence, CTAS, `SYNC IDENTITY`
- https://docs.databricks.com/aws/en/tables/constraints — `NOT NULL`, `CHECK`, PK/FK/UNIQUE informatives, versions
- https://docs.databricks.com/aws/en/sql/user/queries/query-optimization-constraints — `RELY`, DISTINCT et jointure éliminés, compute requis, risque
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-materialized-view — MV sans identité ni clés de substitution
- https://docs.databricks.com/aws/en/iceberg/ — contraintes non supportées sur Iceberg
