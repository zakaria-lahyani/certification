# 9. Data Modeling — 5 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-09)

~3 questions. Deux thèmes : **organisation physique des tables** (layout) et **modèle dimensionnel** avec materialized views et **Metric Views**. Vérifié sur docs.databricks.com en décembre 2026 ; les rares points que la doc ne tranche pas sont regroupés dans « Points non confirmés » en fin de fiche détaillée. Le détail de Liquid Clustering et de Predictive Optimization est dans les fiches [02 — Liquid Clustering](09-data-modeling/02-liquid-clustering.md) et [03 — Compaction](09-data-modeling/03-compaction.md) de ce topic ; l'angle coût et performance (data skipping, deletion vectors) est dans [05 — Layout](05-cost-performance/02-layout.md) et [05 — Écritures](05-cost-performance/03-ecritures.md).

## Le principe
- **En une phrase :** ranger chaque table selon son accès (clustering ; partition seulement au grain grossier sur une très grosse table) et la compacter, puis servir l'analyse par une étoile gold, des materialized views pour le pré-calcul et des metric views pour définir chaque métrique une seule fois.
- **L'image à retenir :** une cuisine de restaurant. Le garde-manger rangé par usage (clustering) évite de fouiller, le plat préparé d'avance (materialized view) part vite, la recette officielle (metric view) donne le même plat à toutes les tables.
- **La question à se poser à l'examen :** « Le besoin est-il d'aller **plus vite** (layout, MV) ou d'avoir **le même chiffre partout** (metric view) ? Et la table dépasse-t-elle vraiment 1 To ? »

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Table < 1 To, quelqu'un propose de partitionner | Ne pas partitionner : Liquid Clustering (partition inutile sous 1 To) |
| Table ≥ 100 To, presque toujours filtrée sur une date | Partition par date (grain grossier, ≥ 1 Go par partition) envisageable, après avoir testé Liquid Clustering |
| Filtre sur un ID ou un timestamp à forte cardinalité | Clé de clustering, jamais une partition |
| Accès mal connus, table managée UC | `CLUSTER BY AUTO` (Predictive Optimization choisit les clés) |
| Clés changées, l'historique reste lent | `OPTIMIZE ... FULL` (ALTER ne réécrit rien) |
| Table externe pleine de petits fichiers | Auto compaction `auto` + `OPTIMIZE` planifié (pas de PO) |
| Iceberg managé avec `days()` ou `bucket()` | Liquid Clustering sur la colonne (transformations refusées) |
| Moteur externe doit écrire, gouverné par UC | Table Iceberg managée (REST Catalog) |
| Dimension dont il faut l'historique | Streaming table SCD 2 via `AUTO CDC` |
| Clé de substitution stable après reconstruction | Clé **déterministe et ordonnée**, calculée depuis la clé naturelle, ex. `system_id * 1000000000 + customer_id` : même client = même clé à chaque rebuild (ni IDENTITY reconstruite, ni `sha2()` qui disperse) |
| Dimension en ajout seul, jamais recréée | `GENERATED ALWAYS AS IDENTITY` convient |
| Supprimer une jointure inutile des dashboards | PK `RELY` + warehouse pro ou serverless |
| Agrégat gold qui doit refléter les corrections | Materialized view (pas streaming table) |
| Même métrique calculée différemment partout | Metric view (+ MV si c'est aussi lent) |
| Ratio juste à tout grain (panier moyen) | Mesure de metric view, jamais une moyenne de ratios |

## Fiches détaillées par sujet
- [Partitionnement](09-data-modeling/01-partitionnement.md) — grain et faible cardinalité, seuils 1 To / 100 To, 1 Go par partition, incompatibilité liquid, migration `REPLACE PARTITIONED BY`
- [Liquid Clustering](09-data-modeling/02-liquid-clustering.md) — clés de filtre et FK, 4 clés max, `CLUSTER BY AUTO`, `OPTIMIZE FULL`, clustering à l'écriture, versions DBR
- [Compaction](09-data-modeling/03-compaction.md) — auto compaction `auto`, optimized writes, Predictive Optimization (tables managées), autotuning 256 Mo à 1 Go
- [Iceberg](09-data-modeling/04-iceberg.md) — tables Iceberg managées `USING ICEBERG`, liquid seulement, v2/v3 et deletion vectors, Iceberg reads (UniForm), tables étrangères, pipelines
- [Modèle en étoile](09-data-modeling/05-etoile.md) — faits étroits au grain fin, dimensions MV / SCD 2 via AUTO CDC, `IDENTITY` BIGINT, PK/FK informatives et `RELY`
- [Materialized views](09-data-modeling/06-materialized-views.md) — pré-calcul stocké, refresh incrémental serverless, row tracking, `REFRESH POLICY`, planification, limites
- [Metric views](09-data-modeling/07-metric-views.md) — YAML (`version`, `source`, joins), fields et measures, `MEASURE()`, pas de `SELECT *`, bloc `materialization` relaxed

## Ce qu'il faut maîtriser

### 1. Layout des tables Delta / Iceberg : les 3 leviers

| Levier | Règle | Lien avec l'objectif |
|---|---|---|
| **Partitionnement** | Seulement sur une colonne à cardinalité **faible ou connue** qui suit le **grain** de chargement ou de purge (ex. date), et seulement pour les très grosses tables | « mapping partitioning to data grain » |
| **Clustering** (Liquid) | Sur les colonnes les plus filtrées et sur les clés de relation (`customer_sk`, date), **1 à 4 clés** | « aligning clustering to relationship access patterns » |
| **Compaction** | Fichiers de taille équilibrée : `OPTIMIZE`, auto compaction, optimized writes, Predictive Optimization | « balanced file sizes through compaction » |

**Partitionner ou pas** ([détail](09-data-modeling/01-partitionnement.md)) : < 1 To → jamais ; 1 à 100 To → Liquid Clustering ; ≥ 100 To → peut aider, après test de liquid. Toujours ≥ 1 Go par partition, jamais une colonne à forte cardinalité, d'identité ou de type complexe. Sans partition, l'**ingestion time clustering** groupe déjà les données par ordre d'arrivée. Partition et Liquid Clustering (ou `ZORDER`) sont **incompatibles**.

**Liquid Clustering** ([détail](09-data-modeling/02-liquid-clustering.md)) :
- Clés = filtres fréquents puis **clés étrangères** de jointure : le filtre posé sur la dimension élague les fichiers de faits (dynamic file pruning).
- **4 clés max**, chacune avec statistiques (32 premières colonnes) ; `CLUSTER BY AUTO` sur table managée UC.
- `ALTER TABLE ... CLUSTER BY` ne réécrit rien → `OPTIMIZE FULL` (DBR 16.0+) ; `OPTIMIZE` simple est incrémental.
- Migrer une table partitionnée : `ALTER TABLE ... REPLACE PARTITIONED BY WITH CLUSTER BY (...)` (DBR 18.1+).

**Compaction** ([détail](09-data-modeling/03-compaction.md)) : auto compaction `delta.autoOptimize.autoCompact = auto` (après l'écriture), optimized writes (avant l'écriture), Predictive Optimization (`OPTIMIZE`, `VACUUM`, `ANALYZE` en serverless, **tables managées UC seulement**, actif par défaut). Autotuning de la cible : 256 Mo sous 2,56 To, 1 Go au-delà de 10 To. Table externe : auto compaction + `OPTIMIZE` planifié.

**Iceberg** ([détail](09-data-modeling/04-iceberg.md)) :
- Table Iceberg **managée UC** : `CREATE TABLE ... USING ICEBERG CLUSTER BY (...)`, DBR 16.4 LTS+, **Liquid Clustering seulement** (`PARTITIONED BY` devient des clés ; `years()`, `bucket()`… refusés).
- v2 par défaut en SQL, v3 en pipeline ; v3 = deletion vectors et row tracking.
- **Iceberg reads (UniForm)** : table Delta lue (pas écrite) par les clients Iceberg. **Table étrangère** (Glue, Snowflake…) : lecture seule. Pipeline `USING ICEBERG` (Beta) : pas de partition, pas d'`AUTO CDC`.

```sql
CREATE TABLE prod.gold.fact_sales (
  sale_id BIGINT, order_id BIGINT, sale_date DATE,
  customer_sk BIGINT, product_sk BIGINT, amount DECIMAL(18,2)
) CLUSTER BY (sale_date, customer_sk)
COMMENT 'Grain = 1 ligne par ligne de commande';
```

### 2. Modèle dimensionnel (étoile)
Médaillon : silver conforme (3NF ou Data Vault) → **gold en étoile**. Étoile plutôt que flocon pour la BI (moins de jointures). Le grain s'écrit dans le commentaire de la table. [Détail](09-data-modeling/05-etoile.md).

| Élément | Contenu | Sur Databricks |
|---|---|---|
| **Table de faits** | Mesures au grain le plus fin, étroite (clés + mesures) | Streaming table depuis silver, clusterisée sur date + FK |
| **Dimension** | Attributs descriptifs | **MV**, ou **streaming table SCD 2** si historique ; souvent broadcastée |
| **Clé** | Naturelle si stable ; **substitution** si la source réutilise ou change ses ID | Clé déterministe et ordonnée, ou `GENERATED ALWAYS AS IDENTITY` |
| **Historique** | Versions d'un client dans le temps | `AUTO CDC ... STORED AS SCD TYPE 2` (`__START_AT` / `__END_AT`) |
| **Dimension date** | Calendrier | Générée (`sequence()` + `explode()`) |
| **Contraintes** | PK / FK **informatives**, non appliquées | `PRIMARY KEY ... RELY` : l'optimiseur s'en sert |

- `IDENTITY` : **BIGINT**, unique mais **pas consécutive** ; interdite dans une MV, dans un CTAS, par `ALTER TABLE` ; à éviter si la table est reconstruite (renumérotation). Clé `sha2()` : déterministe mais non ordonnée, elle nuit au clustering.
- PK et FK ne bloquent **rien** ; seuls `NOT NULL` et `CHECK` sont appliqués.
- Avec **`RELY`**, l'optimiseur supprime un `DISTINCT` et **élimine un `LEFT JOIN`** dont aucune colonne n'est lue (warehouse pro ou serverless, ou compute serverless). Clé non unique + `RELY` = résultats faux.

### 3. Materialized views pour le pré-calcul
Une MV **stocke** le résultat et le rafraîchit en reflétant updates et deletes de la source : c'est l'objet des agrégats gold. [Détail](09-data-modeling/06-materialized-views.md).
- Création : SQL warehouse pro ou serverless, ou pipeline ; une MV autonome crée **son propre pipeline serverless**.
- Refresh : `REFRESH MATERIALIZED VIEW` (`ASYNC` possible), `SCHEDULE EVERY` / `CRON`, `TRIGGER ON UPDATE` (≤ 10 sources, au plus une fois par minute).
- **Incrémental** : serverless + sources Delta avec **row tracking** (ou Iceberg managé, MV, streaming table). Cassé par `current_timestamp()` hors `WHERE`, CTE récursive, `SUM`/`AVG` sur `FLOAT`/`DOUBLE`.
- `REFRESH POLICY` : `AUTO` (défaut), `INCREMENTAL` (repli en complet au refresh), `INCREMENTAL STRICT` (échoue plutôt que tout recalculer), `FULL`. Vérifier : `EXPLAIN CREATE MATERIALIZED VIEW`, event log `planning_information`.
- Limites : pas de colonne d'identité, pas de time travel, pas d'`OPTIMIZE`/`VACUUM` manuels ; `CLUSTER BY` mais pas avec `PARTITIONED BY`.

### 4. Metric Views Unity Catalog
Objet UC qui définit **une fois** les **fields** (dimensions) et les **mesures** ; on choisit le grain **à la requête** et les ratios non additifs sont recalculés correctement. Consommé par SQL, notebooks, dashboards, Genie, alertes, outils BI. Gouverné comme une vue : grants, commentaires, lineage. [Détail](09-data-modeling/07-metric-views.md).

```sql
CREATE OR REPLACE VIEW prod.gold.sales_metrics
WITH METRICS LANGUAGE YAML AS $$
version: 1.1
source: prod.gold.fact_sales
filter: sale_date >= '2024-01-01'
joins:
  - name: customer
    source: prod.gold.dim_customer
    on: source.customer_sk = customer.customer_sk
fields:
  - name: Sale Month
    expr: DATE_TRUNC('MONTH', sale_date)
  - name: Region
    expr: customer.region
measures:
  - name: Net Revenue
    expr: SUM(amount) - SUM(discount)
  - name: Avg Order Value
    expr: SUM(amount) / COUNT(DISTINCT order_id)
$$;

SELECT `Sale Month`, `Region`, MEASURE(`Net Revenue`), MEASURE(`Avg Order Value`)
FROM prod.gold.sales_metrics
GROUP BY ALL;
```
- YAML : **`version`** (version de la spec, `1.1`, pas une révision) et **`source`** obligatoires ; au moins un de `fields` / `measures` ; `measures.expr` = **fonction d'agrégation** ; `joins` en `many_to_one` par défaut.
- Requête : chaque mesure dans **`MEASURE()`** + `GROUP BY` ; **`SELECT *` refusé** (`SELECT_STAR_NOT_SUPPORTED`) ; noms avec espaces entre backticks.
- Versions : metric views dès **DBR 16.4** ; les exemples YAML 1.1 de la doc et le bloc `materialization` demandent **DBR 17.3+**. Créer : `SELECT` sur la source, `CREATE TABLE` + `USE SCHEMA` sur le schema, `USE CATALOG`.
- **`materialization`** (DBR 17.3+, serverless) : `mode: relaxed` obligatoire, MV `aggregated` ou une `unaggregated`, gérées par un pipeline Lakeflow ; les requêtes sont réécrites vers la meilleure MV (données du dernier refresh). Interdit avec row filter, masque, policy ABAC, paramètres ou `current_user()` / `is_member()`.

### 5. MV vs Metric View vs vue classique

| Besoin | Objet |
|---|---|
| Accélérer : résultat pré-calculé lu souvent | **Materialized view** |
| Cohérence : une définition gouvernée, réutilisable à tout grain | **Metric view** |
| Les deux (cas de la question officielle) | Metric view **+** MV (séparées ou via `materialization`) |
| Ratio correct à tous les grains | **Metric view** : ne jamais moyenner un ratio pré-calculé |
| Simple alias logique, sans stockage | Vue classique |
| Données en ajout seul, faible latence | Streaming table (pas un agrégat corrigeable) |

## Mind map
```mermaid
mindmap
  root((Data Modeling))
    Partitionnement
      Colonne du grain, peu de valeurs
      Jamais sous 1 To
      Au moins 1 Go par partition
      Incompatible avec liquid
    Liquid Clustering
      Clés de filtre puis FK
      Quatre clés maximum
      Clés auto si table managée
      OPTIMIZE FULL après changement
    Compaction
      Auto compaction mode auto
      Optimized writes avant écriture
      Predictive Optimization managées
      Cible de 256 Mo à 1 Go
    Iceberg
      Table managée USING ICEBERG
      Liquid seulement
      v3 avec deletion vectors
      UniForm en lecture seule
    Étoile
      Faits étroits au grain fin
      Dimensions SCD 2 via AUTO CDC
      IDENTITY en BIGINT avec trous
      PK informative et RELY
    Materialized views
      Agrégat stocké et rafraîchi
      Incrémental en serverless
      Row tracking sur les sources
      Politique STRICT échoue
    Metric views
      YAML version et source
      Fields et mesures
      Lecture par MEASURE
      Pas de SELECT étoile
      Materialization relaxed
```

## Cheat codes
- **« Partition = grain, Cluster = accès, Compaction = équilibre »**
  Les trois leviers de l'objectif, chacun avec son critère, dans l'ordre du guide.
- **« Liquid et partition ne dansent pas ensemble »**
  Une table a l'un ou l'autre, jamais les deux ; ZORDER ne danse pas non plus avec liquid.
- **« ALTER change l'étiquette, FULL déménage les cartons »**
  `ALTER TABLE ... CLUSTER BY` ne touche que les métadonnées ; `OPTIMIZE FULL` réécrit l'historique.
- **« Table externe : pas de PO, auto compaction au boulot »**
  Predictive Optimization ne gère que les tables managées UC ; ailleurs, auto compaction + `OPTIMIZE` planifié.
- **« Hash = chaos »**
  Une clé `sha2()` disperse les lignes et ruine le clustering ; préférer une clé déterministe et ordonnée.
- **« La PK n'empêche rien, RELY fait confiance »**
  Rien n'est vérifié ; avec `RELY`, l'optimiseur supprime `DISTINCT` et jointures inutiles, à vos risques.
- **« MV = vite, Metric View = juste »**
  La MV pré-calcule, la metric view garantit la définition ; la question officielle veut souvent les deux.
- **« On ne moyenne pas une moyenne »**
  Un panier moyen mensuel ne vaut pas la moyenne des paniers journaliers : on le définit en mesure.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| < 1 To / 1 à 100 To / ≥ 100 To | Pas de partition / Liquid Clustering / partition envisageable après test de liquid | « 1 To, 1 Go, 100 To » |
| ≥ 1 Go | Données minimales par partition | |
| 4 | Clés de clustering au maximum | |
| < 10 To | Taille sous laquelle plus de clés dégrade les filtres mono-colonne (2 clés font mieux que 4) | |
| 32 | Premières colonnes avec statistiques par défaut | |
| 16 × la cible | Volume d'une transaction pour clusteriser à l'écriture (ex. 4 Go pour 256 Mo) | |
| 64 Mo / 256 Mo / 1 Go | Cible des fichiers : managée UC < 640 Go / autre table < 2,56 To / ≥ 10 To (linéaire entre 2,56 et 10 To) | « 64, 256, 1 024 » |
| 128 Mo | Cible fixe de `autoCompact = true` / `legacy` | |
| `delta.targetFileSize` | Prioritaire sur l'autotuning (table managée UC : seul `OPTIMIZE` la respecte) | |
| 7 jours | Rétention par défaut de `VACUUM` (`delta.deletedFileRetentionDuration`) | |
| DBR 15.4 LTS | Liquid Clustering GA sur Delta | |
| DBR 16.0 | `OPTIMIZE ... FULL` | |
| DBR 16.4 LTS | Tables Iceberg managées ; metric views | |
| DBR 17.3 | `REFRESH POLICY` des MV ; `materialization` et exemples YAML 1.1 des metric views | |
| DBR 18 LTS | Iceberg v3 (deletion vectors, row tracking) | |
| DBR 18.1 | `REPLACE PARTITIONED BY WITH CLUSTER BY` ; `OPTIMIZE ... FULL WHERE` | |
| 1.1 | Version de la spec YAML des metric views (pas une révision) | |
| 10 sources, 1 min | Limites de `TRIGGER ON UPDATE` d'une MV | |
| 72 h, 31 jours, 8 semaines | Bornes de `SCHEDULE EVERY` | |

## Pièges d'examen
- **Commentaire sur chaque dashboard** ou **UDF Python copiée dans chaque notebook** pour unifier une métrique : rien de gouverné, les copies divergent ; la réponse est une metric view.
- **Metric view seule pour résoudre la lenteur** : sans `materialization`, elle ne pré-calcule rien → MV.
- **Partitionner la table de faits par `customer_id`** : cardinalité trop forte. On clusterise sur cette colonne.
- **Partitionner une table de quelques centaines de Go** : sous 1 To, ne pas partitionner.
- **Partition + `CLUSTER BY`** sur la même table : impossible.
- **Plus de 4 clés de clustering**, ou deux clés très corrélées : refusé pour l'un, inutile pour l'autre.
- **Changer les clés de clustering et s'attendre à ce que l'historique soit réorganisé** : il faut `OPTIMIZE FULL`.
- **Activer Predictive Optimization sur une table externe** : non supporté.
- **`days(ts)` ou `bucket()` sur une table Iceberg managée** : non supporté ; Liquid Clustering.
- **Streaming table pour un agrégat gold qui doit refléter des corrections** : c'est une materialized view.
- **Dimension à historique en MV** : la MV recalcule l'état courant ; l'historique passe par SCD 2 via `AUTO CDC`.
- **`monotonically_increasing_id()` ou `sha2()` comme clé de substitution** : non stable entre exécutions pour l'un, non ordonnée pour l'autre.
- **Compter sur la PK pour rejeter les doublons** : elle n'est pas appliquée ; dédupliquer dans le pipeline, sinon `RELY` donne des résultats faux.
- **Refresh incrémental attendu sur compute classique** : serverless obligatoire, et row tracking sur les sources.
- **`current_timestamp() AS refreshed_at` dans le `SELECT` d'une MV** : force un recalcul complet.
- **`INCREMENTAL` confondu avec `INCREMENTAL STRICT`** : seul STRICT fait échouer le refresh au lieu de tout recalculer.
- **`version` du YAML pris pour un numéro de révision**, ou `source` oubliée : les deux clés sont obligatoires, `version` = spec.
- **`SELECT *` sur une metric view** ou **lire une mesure sans `MEASURE()`** : erreur.
- **Moyenne de ratios journaliers** pour obtenir un ratio mensuel : faux, utiliser une mesure de metric view.
- **Matérialiser une metric view dont la source a un masque ABAC** : non supporté.

## Lab guidé
**Durée : 55 min.** Free Edition (SQL warehouse serverless) ou workspace payant. Free Edition : un seul pipeline actif par type, et chaque MV crée un pipeline serverless : rafraîchis les MV une par une. Le bloc `materialization` (serverless, DBR 17.3+) et l'étape Iceberg sont optionnels : fais-les si ton workspace les propose.

**1. Mise en place (2 min)**
```sql
CREATE CATALOG IF NOT EXISTS lab_dm;       -- sinon : ton catalog workspace
CREATE SCHEMA IF NOT EXISTS lab_dm.gold;
USE CATALOG lab_dm; USE SCHEMA gold;
```

**2. Dimensions avec IDENTITY (6 min)**
```sql
CREATE OR REPLACE TABLE dim_customer (
  customer_sk BIGINT NOT NULL GENERATED ALWAYS AS IDENTITY (START WITH 1 INCREMENT BY 1),
  customer_id STRING NOT NULL, name STRING, region STRING
) COMMENT 'Dimension client, grain = 1 client';
INSERT INTO dim_customer (customer_id, name, region)
SELECT concat('C', id), concat('Client ', id), element_at(array('EU','US','APAC'), CAST(id % 3 AS INT) + 1)
FROM range(50);

CREATE OR REPLACE TABLE dim_product (
  product_sk BIGINT NOT NULL GENERATED ALWAYS AS IDENTITY,
  product_id STRING NOT NULL, category STRING
);
INSERT INTO dim_product (product_id, category)
SELECT concat('P', id), element_at(array('Books','Games','Music','Toys'), CAST(id % 4 AS INT) + 1)
FROM range(20);

SELECT * FROM dim_customer ORDER BY customer_sk LIMIT 5;
INSERT INTO dim_customer (customer_sk, customer_id) VALUES (999, 'X');   -- doit échouer
```
✅ Attendu : `customer_sk` généré (uniques, pas forcément consécutifs). L'insertion manuelle dans une colonne `GENERATED ALWAYS` est refusée.

**3. Table de faits clusterisée (6 min)**
```sql
CREATE OR REPLACE TABLE fact_sales (
  sale_id BIGINT NOT NULL, order_id BIGINT, sale_date DATE,
  customer_sk BIGINT, product_sk BIGINT, amount DECIMAL(18,2)
) CLUSTER BY (sale_date, customer_sk)
COMMENT 'Faits de vente, grain = 1 ligne de commande';

INSERT INTO fact_sales
SELECT r.id, r.id DIV 3, date_add('2026-01-01', CAST(r.id % 365 AS INT)),
       c.customer_sk, p.product_sk, CAST(5 + (r.id % 97) AS DECIMAL(18,2))
FROM range(200000) r
JOIN dim_customer c ON c.customer_id = concat('C', r.id % 50)
JOIN dim_product  p ON p.product_id  = concat('P', r.id % 20);

DESCRIBE DETAIL fact_sales;
CREATE TABLE bad_layout (a INT, d DATE) PARTITIONED BY (d) CLUSTER BY (a);   -- doit échouer
```
✅ Attendu : `clusteringColumns = [sale_date, customer_sk]`, `partitionColumns` vide. `bad_layout` échoue : clustering et partitionnement sont incompatibles.

**4. Clés informatives et RELY (8 min)**
```sql
ALTER TABLE dim_customer ADD CONSTRAINT dim_customer_pk PRIMARY KEY (customer_sk) RELY;
ALTER TABLE dim_product  ADD CONSTRAINT dim_product_pk  PRIMARY KEY (product_sk) RELY;
ALTER TABLE fact_sales ADD CONSTRAINT fk_customer FOREIGN KEY (customer_sk) REFERENCES dim_customer;
ALTER TABLE fact_sales ADD CONSTRAINT fk_product  FOREIGN KEY (product_sk)  REFERENCES dim_product;
DESCRIBE TABLE EXTENDED fact_sales;

EXPLAIN
SELECT f.sale_date, SUM(f.amount)
FROM fact_sales f LEFT JOIN dim_customer c ON f.customer_sk = c.customer_sk
GROUP BY f.sale_date;
```
✅ Attendu : les contraintes apparaissent dans `DESCRIBE`. Le plan ne contient **aucune jointure** : aucune colonne de `dim_customer` n'est lue et la PK est `RELY`.
```sql
INSERT INTO fact_sales VALUES (1, 0, '2026-01-01', 123456, 1, 10.00);   -- FK inexistante
SELECT count(*) FROM fact_sales WHERE sale_id = 1;
DELETE FROM fact_sales WHERE customer_sk = 123456;
```
✅ Attendu : l'insertion **réussit** (FK et PK non appliquées) ; 2 lignes avec `sale_id = 1`. On nettoie.

**5. Changer les clés de clustering (5 min)**
```sql
ALTER TABLE fact_sales CLUSTER BY (customer_sk, product_sk);
OPTIMIZE fact_sales FULL;
DESCRIBE HISTORY fact_sales;
```
✅ Attendu : `CLUSTER BY` est une opération de métadonnées ; `OPTIMIZE FULL` réécrit l'existant selon les nouvelles clés (visible dans `operationMetrics`). Remets ensuite `CLUSTER BY (sale_date, customer_sk)`.

**6. Materialized view d'agrégat (10 min)**
```sql
ALTER TABLE fact_sales SET TBLPROPERTIES ('delta.enableRowTracking' = 'true', 'delta.enableDeletionVectors' = 'true');

CREATE OR REPLACE MATERIALIZED VIEW mv_sales_daily_region
CLUSTER BY (sale_date)
AS SELECT f.sale_date, c.region, SUM(f.amount) AS revenue, COUNT(DISTINCT f.order_id) AS orders
FROM fact_sales f JOIN dim_customer c ON f.customer_sk = c.customer_sk
GROUP BY ALL;

INSERT INTO fact_sales VALUES (900000, 300000, '2026-12-31', 1, 1, 42.00);
REFRESH MATERIALIZED VIEW mv_sales_daily_region;

SELECT timestamp, message
FROM event_log(TABLE(lab_dm.gold.mv_sales_daily_region))
WHERE event_type = 'planning_information'
ORDER BY timestamp DESC;
```
✅ Attendu : le second refresh est **incrémental** (technique affichée dans le message) et la ligne du 31/12 apparaît dans la MV. Bonus : recrée la MV avec `current_timestamp() AS refreshed_at` dans le `SELECT`, refais un insert + refresh : l'event log indique un recalcul complet.

**7. Metric view (12 min)**
```sql
CREATE OR REPLACE VIEW lab_dm.gold.sales_metrics
WITH METRICS LANGUAGE YAML AS $$
version: 1.1
source: lab_dm.gold.fact_sales
joins:
  - name: customer
    source: lab_dm.gold.dim_customer
    on: source.customer_sk = customer.customer_sk
  - name: product
    source: lab_dm.gold.dim_product
    on: source.product_sk = product.product_sk
fields:
  - name: Sale Date
    expr: sale_date
  - name: Sale Month
    expr: DATE_TRUNC('MONTH', sale_date)
  - name: Region
    expr: customer.region
  - name: Category
    expr: product.category
measures:
  - name: Revenue
    expr: SUM(amount)
  - name: Orders
    expr: COUNT(DISTINCT order_id)
  - name: Avg Order Value
    expr: SUM(amount) / COUNT(DISTINCT order_id)
$$;

SELECT `Sale Month`, `Region`, MEASURE(`Revenue`), MEASURE(`Avg Order Value`)
FROM sales_metrics GROUP BY ALL ORDER BY 1, 2;

SELECT `Category`, MEASURE(`Avg Order Value`) FROM sales_metrics GROUP BY ALL;
SELECT * FROM sales_metrics;
```
✅ Attendu : la même mesure se regroupe par mois et région, puis par catégorie, sans nouvelle définition. `SELECT *` échoue (`SELECT_STAR_NOT_SUPPORTED`).
Compare le panier moyen mensuel de la metric view avec la **moyenne des paniers journaliers** calculée depuis `Sale Date` : les chiffres diffèrent ; la metric view a raison.

**8. Optionnel : materialization et Iceberg (4 min, si disponible)**
- Ajoute au YAML un bloc `materialization` (`schedule: every 6 hours`, `mode: relaxed`, une MV `aggregated` sur `Sale Month` + `Revenue`), puis observe le pipeline créé dans *Jobs & Pipelines*.
- `CREATE TABLE lab_dm.gold.events_ice (id BIGINT, d DATE) USING ICEBERG CLUSTER BY (d);` puis `DESCRIBE DETAIL`.

**9. Nettoyage (2 min)** : `DROP CATALOG lab_dm CASCADE;`

## Questions d'entraînement

**Q1.** *(Objectif : scalable table layouts)*
A 600 GB Delta table (Unity Catalog managed) is queried mostly with filters on `event_date` and joins on `customer_id`, which has 20 million distinct values. A colleague proposes partitioning by `event_date`. What should the data engineer do?
- A. Partition by `event_date` and Z-order by `customer_id`
- B. Partition by `customer_id` to colocate each customer's rows
- C. Leave the table unpartitioned and use liquid clustering on `event_date` and `customer_id` (or `CLUSTER BY AUTO`)
- D. Partition by `event_timestamp` truncated to the hour

<details><summary>Réponse</summary>

**C.** Sous 1 To, la doc recommande de ne pas partitionner. Liquid Clustering sur les colonnes de filtre et de jointure, ou `CLUSTER BY AUTO` sur une table managée.
- A : partitionner sous 1 To nuit plus qu'il n'aide, et ZORDER est remplacé par Liquid Clustering.
- B : 20 millions de partitions minuscules : catastrophe de petits fichiers.
- D : cardinalité élevée, partitions bien sous 1 Go.
</details>

**Q2.** *(Objectif : scalable table layouts)*
A team changed the clustering keys of a large liquid-clustered fact table from `(order_date)` to `(customer_sk, order_date)` with `ALTER TABLE ... CLUSTER BY`. Queries filtering on `customer_sk` are fast on new data but still slow on historical data. What should they do?
- A. Run `OPTIMIZE ... FULL` to recluster existing data with the new keys
- B. Run `VACUUM` with a 0-hour retention
- C. Run `OPTIMIZE ... ZORDER BY (customer_sk)`
- D. Recreate the table partitioned by `customer_sk`

<details><summary>Réponse</summary>

**A.** `ALTER TABLE ... CLUSTER BY` ne réécrit pas les données existantes. `OPTIMIZE FULL` reclusterise ce qui ne l'est pas avec les clés actuelles.
- B : `VACUUM` supprime des fichiers non référencés, sans réorganiser ; et 0 h est dangereux.
- C : ZORDER est incompatible avec Liquid Clustering.
- D : forte cardinalité, et partition incompatible avec le clustering.
</details>

**Q3.** *(Objectif : scalable table layouts)*
An external Delta table fed by frequent small streaming micro-batches has accumulated millions of small files, and reads are slow. Which approach addresses file sizes?
- A. Enable predictive optimization on the table
- B. Set `delta.autoOptimize.autoCompact = 'auto'` (and optimized writes) and schedule `OPTIMIZE`
- C. Partition the table by `ingest_timestamp`
- D. Increase `spark.sql.shuffle.partitions`

<details><summary>Réponse</summary>

**B.** Auto compaction regroupe les petits fichiers après chaque écriture ; un `OPTIMIZE` planifié compacte le reste. C'est la réponse pour une table externe.
- A : Predictive Optimization ne supporte que les tables **managées** UC.
- C : forte cardinalité → encore plus de petits fichiers.
- D : plus de partitions de shuffle produit plutôt plus de fichiers.
</details>

**Q4.** *(Objectif : scalable table layouts — Iceberg)*
A data engineer creates a Unity Catalog managed Iceberg table that external engines will read. They plan to use `PARTITIONED BY (days(event_ts))` for time-based pruning. What should they know?
- A. Expression transforms such as `days()` are not supported on managed Iceberg tables; use liquid clustering (`CLUSTER BY`) on the time column
- B. It works as in open-source Iceberg, and partition evolution is done with Databricks SQL
- C. Managed Iceberg tables support neither partitioning nor clustering
- D. They must convert the table to Delta first, then partition it

<details><summary>Réponse</summary>

**A.** Les tables Iceberg managées UC ne supportent que Liquid Clustering ; les transformations `years()`, `bucket()`… ne sont pas supportées, et des colonnes simples en `PARTITIONED BY` sont interprétées comme des clés de clustering.
- B : l'évolution de partition ne se fait que par un moteur Iceberg externe, pas en Databricks SQL.
- C : le clustering est supporté.
- D : inutile, et le besoin est une table Iceberg.
</details>

**Q5.** *(Objectif : dimensional models)*
In a Lakeflow pipeline, `dim_product` is a materialized view that is fully recomputed when its logic changes. Facts must join to it on a surrogate key that stays stable across rebuilds and clusters well. Which key design fits?
- A. An `IDENTITY` column declared in the materialized view
- B. `monotonically_increasing_id()` computed at each refresh
- C. `sha2(product_id, 256)` as the key
- D. The natural `product_id` if stable, otherwise a deterministic, order-preserving key derived from it

<details><summary>Réponse</summary>

**D.** Le guide Lakeflow : clé naturelle si stable, sinon une clé déterministe et ordonnée, qui survit à une reconstruction et reste bonne pour le clustering.
- A : les MV ne supportent pas les colonnes d'identité ; et une identité renumérote après reconstruction.
- B : les valeurs changent à chaque exécution : les jointures cassent.
- C : déterministe mais non ordonnée : la doc la déconseille car elle nuit au clustering.
</details>

**Q6.** *(Objectif : dimensional models)*
Dashboards run `fact_sales LEFT JOIN dim_customer ON customer_sk` but often select only fact columns. `customer_sk` is unique in `dim_customer`, validated by the pipeline. How can the engineer let the optimizer skip the unnecessary join?
- A. Add a `CHECK` constraint on `dim_customer.customer_sk`
- B. Declare `customer_sk` as the primary key of `dim_customer` with `RELY`, and query from a pro or serverless SQL warehouse
- C. Declare an enforced foreign key on `fact_sales` so invalid rows are rejected
- D. Add a `BROADCAST` hint on `dim_customer`

<details><summary>Réponse</summary>

**B.** Avec une PK `RELY`, l'optimiseur sait que chaque ligne de faits trouve au plus une ligne de dimension et peut supprimer le `LEFT JOIN` quand aucune colonne de la dimension n'est lue. Il faut un warehouse pro ou serverless (ou du compute serverless).
- A : un `CHECK` valide des valeurs ligne par ligne, il ne dit rien de l'unicité.
- C : les FK ne sont jamais appliquées sur Databricks.
- D : le broadcast rend la jointure moins chère mais ne la supprime pas.
</details>

**Q7.** *(Objectif : dimensional models — materialized views)*
A gold materialized view on serverless is defined as `SELECT sale_date, region, SUM(amount) AS revenue, current_timestamp() AS refreshed_at FROM ... GROUP BY ...`. The event log shows a full recompute on every refresh, although sources have row tracking enabled. What is the most likely cause?
- A. Materialized views cannot aggregate incrementally
- B. `current_timestamp()` in the `SELECT` list forces a full recompute; remove it (time functions are only allowed in a `WHERE` on one input)
- C. Deletion vectors must be disabled on the sources
- D. The view must be converted to a streaming table to be incremental

<details><summary>Réponse</summary>

**B.** Les fonctions de temps dans le `SELECT`, une jointure ou un agrégat empêchent l'incrémental. `EXPLAIN CREATE MATERIALIZED VIEW` ou `REFRESH POLICY INCREMENTAL STRICT` l'auraient signalé.
- A : `GROUP BY` est supporté en incrémental.
- C : la doc recommande au contraire les deletion vectors sur les sources.
- D : une streaming table ne recalcule pas un agrégat corrigé ; la MV est le bon objet.
</details>

**Q8.** *(Objectif : dimensional models — metric views)*
A materialized view stores daily average order value (AOV). Analysts compute monthly AOV by averaging the daily values, and the numbers disagree with finance. The team wants one governed AOV definition that is correct at any grain. What should they implement?
- A. A second materialized view that averages the daily AOV per month
- B. A metric view with the measure `SUM(amount) / COUNT(DISTINCT order_id)`, queried as `` MEASURE(`Avg Order Value`) `` grouped by the chosen fields
- C. A metric view queried with `SELECT *` so every field and measure is returned
- D. A metric view whose measure is defined as `expr: amount / order_id`, queried by month

<details><summary>Réponse</summary>

**B.** Une moyenne de ratios n'est pas le ratio. La mesure de la metric view est recalculée au grain demandé (mois, région…), avec une définition unique et gouvernée.
- A : reproduit l'erreur (moyenne de moyennes) et duplique la définition.
- C : `SELECT *` n'est pas supporté sur une metric view.
- D : une mesure doit être une **fonction d'agrégation** ; `amount / order_id` n'agrège rien et ne donne pas un panier moyen.
</details>

## Auto-test
1. Each dashboard computes net revenue with slightly different SQL, and dashboards are slow. What do you implement?
<details><summary>Réponse</summary>Une metric view UC qui définit une fois « net revenue » (définition gouvernée et réutilisable), plus des materialized views pour les agrégats pré-calculés lus par les dashboards (séparées, ou via le bloc <code>materialization</code> de la metric view).</details>

2. How do you query a measure from a metric view?
<details><summary>Réponse</summary>Avec <code>MEASURE(`Nom de la mesure`)</code> et un <code>GROUP BY</code> sur les fields choisis. <code>SELECT *</code> n'est pas supporté (<code>SELECT_STAR_NOT_SUPPORTED</code>).</details>

3. A 50 TB fact table is filtered by date and joined on customer_sk. How do you lay it out?
<details><summary>Réponse</summary>Liquid Clustering sur <code>(sale_date, customer_sk)</code> (ou <code>CLUSTER BY AUTO</code>), compaction gérée par Predictive Optimization si la table est managée. Entre 1 et 100 To, la doc recommande le clustering plutôt que le partitionnement ; jamais de partition sur <code>customer_sk</code>.</details>

4. Customer attributes change over time and analysts need history. Which pattern?
<details><summary>Réponse</summary>Dimension SCD type 2 alimentée par AUTO CDC (<code>STORED AS SCD TYPE 2</code>), avec <code>__START_AT</code> / <code>__END_AT</code>.</details>

5. Why compact files regularly, and what does it on a managed vs an external table?
<details><summary>Réponse</summary>Pour des fichiers de taille équilibrée : moins de petits fichiers à ouvrir, meilleur data skipping et parallélisme. Table managée UC : Predictive Optimization (activé par défaut). Table externe : auto compaction + optimized writes + <code>OPTIMIZE</code> planifié.</details>

## Sources
- https://docs.databricks.com/aws/en/tables/partitions
- https://docs.databricks.com/aws/en/delta/clustering
- https://docs.databricks.com/aws/en/delta/tune-file-size
- https://docs.databricks.com/aws/en/optimizations/predictive-optimization
- https://docs.databricks.com/aws/en/iceberg/
- https://docs.databricks.com/aws/en/ldp/managed-iceberg
- https://docs.databricks.com/aws/en/delta/uniform
- https://docs.databricks.com/aws/en/delta/generated-columns
- https://docs.databricks.com/aws/en/tables/constraints
- https://docs.databricks.com/aws/en/sql/user/queries/query-optimization-constraints
- https://docs.databricks.com/aws/en/ldp/best-practices/dimensional-modeling
- https://docs.databricks.com/aws/en/cheat-sheet/bi-serving-data-prep
- https://docs.databricks.com/aws/en/views/materialized
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-materialized-view
- https://docs.databricks.com/aws/en/optimizations/incremental-refresh
- https://docs.databricks.com/aws/en/metric-views/
- https://docs.databricks.com/aws/en/metric-views/data-modeling/syntax
- https://docs.databricks.com/aws/en/metric-views/create/sql
- https://docs.databricks.com/aws/en/uc-semantics/metric-views/query
- https://docs.databricks.com/aws/en/metric-views/materialization
- https://docs.databricks.com/aws/en/error-messages/unsupported-metric-view-usage-error-class
