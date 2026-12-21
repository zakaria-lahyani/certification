# 9. Data Modeling — 5 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md)

~3 questions. Deux thèmes : **organisation physique des tables** (layout) et **modèle dimensionnel** avec materialized views et **Metric Views**. Vérifié sur docs.databricks.com en décembre 2026. Le détail de Liquid Clustering, Predictive Optimization et deletion vectors est dans la fiche 05.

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
| **Partitionnement** | Seulement sur une colonne à cardinalité **faible ou connue** qui correspond au **grain** de chargement ou de purge (ex. date), et seulement pour les très grosses tables | « mapping partitioning to data grain » |
| **Clustering** (Liquid) | Sur les colonnes les plus filtrées et sur les clés de relation (`customer_sk`, `product_sk`, date), **1 à 4 clés** | « aligning clustering to relationship access patterns » |
| **Compaction** | Fichiers de taille équilibrée : `OPTIMIZE`, auto compaction, optimized writes, Predictive Optimization | « balanced file sizes through compaction » |

#### Partitionner ou pas (seuils de la doc)
| Taille de la table | Recommandation |
|---|---|
| **< 1 To** | **Ne pas partitionner** |
| 1 à 100 To | **Liquid Clustering** plutôt que partitions (le partitionnement nuit plus souvent qu'il n'aide) |
| ≥ 100 To | Le partitionnement *peut* aider ; essayer Liquid Clustering d'abord et mesurer |
| Toujours | **≥ 1 Go par partition** ; jamais une colonne à forte cardinalité (timestamp, `customer_id`) ; pas de colonne d'identité ni de type complexe |

- Table non partitionnée : **ingestion time clustering** automatique (effet « partition par date d'arrivée » sans rien faire).
- Liquid Clustering et partitionnement (ou `ZORDER`) sont **incompatibles** sur une même table. ZORDER ne s'applique pas aux colonnes de partition et ne travaille qu'à l'intérieur d'une partition.
- « Databricks recommande Liquid Clustering pour toutes les tables managées. »

#### Liquid Clustering aligné sur les accès
- Clés = colonnes de **filtre** les plus fréquentes, puis **clés étrangères** de la table de faits utilisées en jointure (le filtre sur la dimension se propage à la table de faits par pruning dynamique des fichiers).
- **Max 4 clés** ; deux colonnes très corrélées → une seule suffit. Sous 10 To, trop de clés dégrade les filtres sur une seule colonne.
- Les clés doivent avoir des **statistiques** (32 premières colonnes par défaut).
- `CLUSTER BY AUTO` : Predictive Optimization choisit et fait évoluer les clés selon les requêtes (table managée UC).
- Changer les clés : `ALTER TABLE t CLUSTER BY (...)` → **les données existantes ne sont pas réécrites**. `OPTIMIZE FULL` (DBR 16.0+) reclusterise l'existant. `CLUSTER BY NONE` désactive.
- `OPTIMIZE` est **incrémental** sur une table liquid : il ne reclusterise que ce qui en a besoin.
- Migrer une table partitionnée : `ALTER TABLE ... REPLACE PARTITIONED BY WITH CLUSTER BY (...)` (DBR 18.1+).

#### Compaction : des fichiers de taille équilibrée
| Mécanisme | Ce qu'il fait | Réglage |
|---|---|---|
| **Auto compaction** | Après une écriture réussie, compacte les petits fichiers non encore compactés, sur le cluster qui écrit | `delta.autoOptimize.autoCompact` = `auto` (recommandé, taille adaptative) ; `true`/`legacy` = 128 Mo fixe |
| **Optimized writes** | Regroupe les données avant écriture pour moins de fichiers | `delta.autoOptimize.optimizeWrite` ; actif par défaut sur certains MERGE/UPDATE/DELETE, et sur CTAS/INSERT en SQL warehouse |
| **`OPTIMIZE`** | Compaction (et clustering incrémental) | Manuel ou planifié |
| **Predictive Optimization** | Lance `OPTIMIZE`, `VACUUM`, `ANALYZE` en arrière-plan (serverless) | **Tables managées UC seulement**, activé par défaut |
| `delta.targetFileSize` | Taille cible imposée | Sans valeur : autotuning |

- **Autotuning selon la taille de la table** : < 2,56 To → 256 Mo ; 2,56 à 10 To → de 256 Mo à 1 Go ; > 10 To → 1 Go.
- Petits fichiers = trop d'ouvertures et de métadonnées. Fichiers déséquilibrés = skew et mauvais parallélisme.
- Table **externe** : pas de Predictive Optimization → auto compaction + `OPTIMIZE` planifié (la doc recommande un `OPTIMIZE` planifié au-delà de 1 To sans PO).

#### Iceberg
| Cas | Règles |
|---|---|
| **Table Iceberg managée UC** | `CREATE TABLE ... USING ICEBERG CLUSTER BY (...)`, DBR 16.4 LTS+. **Seul Liquid Clustering** est supporté : `PARTITIONED BY` est interprété comme des clés de clustering. Pas de transformations `years()`, `bucket()`… Évolution de partition seulement via un moteur Iceberg externe. Predictive Optimization lance `OPTIMIZE` |
| Versions Iceberg | v1, v2, v3. En **v3** : deletion vectors et row tracking. En v2 : désactiver DV et row tracking avant d'activer le clustering sur une table existante |
| **Pipeline Lakeflow** (Beta) | `CREATE OR REFRESH STREAMING TABLE ... USING ICEBERG` : **pas de colonnes de partition** (utiliser `CLUSTER BY`), pas d'AUTO CDC |
| **Iceberg reads (UniForm)** | Table **Delta** qui génère aussi des métadonnées Iceberg : les clients Iceberg la **lisent** (pas d'écriture) |
| **Table Iceberg étrangère** (Glue, Snowflake…) | Lecture seule dans Databricks |
| Accès externe | Iceberg REST Catalog de UC, avec credential vending |

```sql
CREATE TABLE prod.gold.fact_sales (
  sale_id BIGINT, order_id BIGINT, sale_date DATE,
  customer_sk BIGINT, product_sk BIGINT, amount DECIMAL(18,2)
) CLUSTER BY (sale_date, customer_sk)
COMMENT 'Grain = 1 ligne par ligne de commande';
```

### 2. Modèle dimensionnel (étoile)
| Élément | Contenu | Sur Databricks |
|---|---|---|
| **Table de faits** | Mesures numériques au grain le plus fin (1 ligne = 1 ligne de vente). Étroite : clés + mesures | Grosse table, clusterisée sur date + clés étrangères fréquentes. En pipeline : souvent **streaming table** alimentée depuis silver |
| **Dimension** | Attributs descriptifs (client, produit, date) | En pipeline : **MV**, ou **streaming table SCD 2** si historique. Petite : souvent **broadcastée** en jointure |
| **Clé** | Naturelle si stable ; **substitution** si la source réutilise ou change ses ID | `GENERATED ALWAYS AS IDENTITY` (tables Delta), ou clé déterministe dérivée de la clé naturelle |
| **Dimension à historique** | Versions d'un client dans le temps | **SCD type 2** via AUTO CDC (`STORED AS SCD TYPE 2`, colonnes `__START_AT` / `__END_AT`) |
| **Dimension date** | Calendrier | Générée (`sequence()` + `explode()`), pas lue depuis une source |
| **Contraintes** | PK / FK **informatives**, non appliquées | `PRIMARY KEY ... RELY` : l'optimiseur peut s'en servir |

#### Clés de substitution : les règles
- `GENERATED ALWAYS AS IDENTITY` (insertion manuelle interdite) ou `BY DEFAULT` (autorisée). `START WITH`, `INCREMENT BY` (≠ 0).
- **BIGINT uniquement**, valeurs **uniques mais pas forcément consécutives**, non modifiables.
- Une colonne d'identité **désactive par défaut les transactions concurrentes** sur la table.
- Impossible de partitionner par une colonne d'identité ; impossible de l'ajouter par `ALTER TABLE`, ou de la déclarer dans un CTAS (créer la table, puis `INSERT`).
- **Les materialized views ne supportent pas les colonnes d'identité ni les clés de substitution.**
- Guide Lakeflow : IDENTITY seulement si la table amont est en ajout seul et **jamais rafraîchie entièrement** (une reconstruction renumérote et casse les jointures fait-dimension). Éviter les clés **hash** (`sha2(cle)`) : non ordonnées, elles dispersent les lignes et nuisent au clustering. Préférer une clé déterministe et ordonnée.

#### PK / FK et `RELY`
```sql
ALTER TABLE prod.gold.dim_customer ADD CONSTRAINT dim_customer_pk PRIMARY KEY (customer_sk) RELY;
ALTER TABLE prod.gold.fact_sales ADD CONSTRAINT fk_customer FOREIGN KEY (customer_sk) REFERENCES prod.gold.dim_customer;
```
- PK et FK : **jamais vérifiées** (un doublon s'insère sans erreur). Seuls `NOT NULL` et `CHECK` sont appliqués.
- Colonnes de PK à déclarer `NOT NULL`.
- Avec **`RELY`**, l'optimiseur peut **supprimer un `DISTINCT`** sur la clé et **éliminer une jointure** inutile (ex. `LEFT JOIN` vers une dimension sur sa PK quand aucune colonne de la dimension n'est lue).
- Compute : SQL warehouse **pro ou serverless**, ou compute serverless (pas de warehouse classic).
- Risque : si la clé n'est pas vraiment unique, `RELY` donne des **résultats faux**. À valider dans le pipeline (expectations).

#### Où placer l'étoile
- Médaillon : bronze (brut) → silver (nettoyé, conforme, souvent 3NF ou Data Vault) → **gold (étoile, agrégats, métriques)**.
- Étoile plutôt que flocon pour la BI : moins de jointures.
- Le grain s'écrit dans le **commentaire** de la table.

### 3. Materialized views pour le pré-calcul
```sql
CREATE OR REPLACE MATERIALIZED VIEW prod.gold.sales_daily
CLUSTER BY (sale_date)
SCHEDULE EVERY 1 HOUR
AS SELECT f.sale_date, c.region, SUM(f.amount) AS revenue, COUNT(DISTINCT f.order_id) AS orders
FROM prod.gold.fact_sales f JOIN prod.gold.dim_customer c ON f.customer_sk = c.customer_sk
GROUP BY ALL;
```
| Point | Règle |
|---|---|
| Rôle | Résultat **stocké** et rafraîchi : les dashboards lisent un agrégat prêt |
| Fraîcheur | Reflète updates et deletes de la source au refresh (contrairement à une streaming table) |
| Création | SQL warehouse **pro ou serverless**, ou pipeline. Une MV autonome crée **son propre pipeline serverless** |
| Refresh | `REFRESH MATERIALIZED VIEW` (synchrone, `ASYNC` possible), `SCHEDULE EVERY n HOUR(S)/DAY(S)/WEEK(S)` ou `CRON`, `TRIGGER ON UPDATE` (dès que la source change, ≤ 10 sources, au plus une fois par minute) |
| Incrémental | **Serverless obligatoire**. Sources Delta avec **row tracking** (deletion vectors recommandés), ou Iceberg managé, MV, streaming tables |
| Casse l'incrémental | `current_timestamp()` / `current_date()` hors `WHERE` (dans le `SELECT`, une jointure ou un agrégat), CTE récursive, `SUM`/`AVG` sur `FLOAT`/`DOUBLE` (caster en `DECIMAL`), sources volumes ou catalogs étrangers |
| `REFRESH POLICY` | `AUTO` (défaut, modèle de coût), `INCREMENTAL` (échoue à la création si la requête n'est pas éligible ; au refresh, repli en complet si l'incrémental est indisponible), `INCREMENTAL STRICT` (échoue s'il ne peut pas être incrémental), `FULL` |
| Vérifier | `EXPLAIN CREATE MATERIALIZED VIEW` avant ; event log `planning_information` après (`ROW_BASED`… ou full recompute) |
| Layout | `CLUSTER BY` ou `CLUSTER BY AUTO` (pas avec `PARTITIONED BY`) ; PK/FK informatives possibles |
| Droits | Créer : `CREATE MATERIALIZED VIEW` sur le schema + `SELECT` sur les sources. Rafraîchir : propriétaire, ou `SELECT` + `REFRESH` |
| Limites | Pas de colonne d'identité, pas de time travel |

### 4. Metric Views Unity Catalog
- Objet UC qui définit **une fois** les **dimensions** (fields) et les **mesures** métier. Le même chiffre partout : SQL, notebooks, dashboards, Genie, alertes, outils BI (Power BI, Tableau…).
- Gouverné comme une vue : grants, commentaires, tags (lineage et certification : à vérifier, la doc AWS et la doc Azure divergent sur le lineage).
- Différence avec une vue classique : une vue **fige** les regroupements à la création ; une metric view laisse grouper **à la requête** par n'importe quel field, et recalcule correctement les **ratios non additifs** à chaque grain.

```sql
CREATE OR REPLACE VIEW prod.gold.sales_metrics
WITH METRICS LANGUAGE YAML AS $$
version: 1.1
comment: Métriques de ventes certifiées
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
  - name: Order Count
    expr: COUNT(DISTINCT order_id)
  - name: Avg Order Value
    expr: SUM(amount) / COUNT(DISTINCT order_id)
$$;
```
```sql
SELECT `Sale Month`, `Region`, MEASURE(`Net Revenue`), MEASURE(`Avg Order Value`)
FROM prod.gold.sales_metrics
GROUP BY ALL;
```
| Clé YAML | Règle |
|---|---|
| `version` | **Obligatoire** : version de la spec (`1.1`), pas un numéro de révision |
| `source` | **Obligatoire** : table à 3 niveaux, requête SQL ou autre metric view |
| `fields` / `measures` | Au moins un des deux. `dimensions` = synonyme de `fields`. Chaque entrée : `expr`, `name`, options `comment`, `display_name`, `format`, `synonyms` |
| `measures.expr` | Doit être une **fonction d'agrégation** |
| `filter` | Expression booléenne appliquée à toutes les requêtes |
| `joins` | `name`, `source`, `on` ou `using` ; `cardinality` (défaut `many_to_one`) ; `joins` imbriqués pour un flocon. `source.col` = colonne de la source, `customer.col` = colonne jointe |
| `materialization` | Pré-agrégation (voir plus bas) |

- Requête : chaque mesure passe par **`MEASURE()`**, avec `GROUP BY` sur les fields choisis. **`SELECT *` n'est pas supporté** (erreur `SELECT_STAR_NOT_SUPPORTED`). `SUM(MEASURE(...))` n'est pas supporté non plus.
- Noms avec espaces : backticks dans la requête.
- Créer : DBR 16.4+ (17.3+ pour les exemples récents), `SELECT` sur la source, `CREATE TABLE` + `USE SCHEMA` sur le schema cible, `USE CATALOG`.

**Bloc `materialization`** (statut non précisé sur la page, à vérifier) :
- Des MV définies dans le YAML, orchestrées par des **pipelines Lakeflow** (serverless requis), rafraîchies selon `schedule`.
- `mode: relaxed` obligatoire ; types `aggregated` (fields + mesures choisis) ou `unaggregated` (le modèle complet, une seule par metric view).
- Les requêtes sur la metric view sont **réécrites automatiquement** vers la meilleure MV (exacte, rollup, non agrégée, sinon sources), avec les données du **dernier refresh**.
- Impossible si la vue ou une source a un **row filter, un masque ou une policy ABAC**, si elle a des paramètres, ou avec `current_user()` / `is_member()`.

### 5. MV vs Metric View vs vue classique
| Besoin | Objet |
|---|---|
| Accélérer : résultat pré-calculé lu souvent | **Materialized view** |
| Cohérence : une seule définition gouvernée d'une métrique, réutilisable selon n'importe quelles dimensions | **Metric view** |
| Les deux (cas de la question officielle) | Metric view pour la définition **+** materialized views pour les agrégats (séparées ou via le bloc `materialization`) |
| Ratio correct à tous les grains (panier moyen, taux) | **Metric view** : ne jamais moyenner un ratio pré-calculé |
| Simple alias logique, sans stockage | Vue classique |
| Données en ajout seul, faible latence | Streaming table (pas un agrégat corrigeable) |

## Mind map
```mermaid
mindmap
  root((Data Modeling))
    Partitionnement
      grain faible cardinalite
      pas sous 1 To
      1 Go par partition
      incompatible liquid
    Liquid Clustering
      filtres et cles FK
      max 4 cles
      CLUSTER BY AUTO
      OPTIMIZE FULL apres changement
    Compaction
      auto compaction auto
      optimized writes
      Predictive Optimization managees
      256 Mo a 1 Go
    Iceberg
      managed USING ICEBERG
      liquid seulement
      v3 deletion vectors
      UniForm lecture
    Etoile
      faits etroits grain fin
      dimensions SCD2 AUTO CDC
      IDENTITY BIGINT
      PK FK RELY
    Materialized views
      pre calcul stocke
      incremental serverless
      row tracking sources
      REFRESH POLICY
    Metric views
      YAML version source
      fields et measures
      MEASURE a la requete
      pas de SELECT etoile
      materialization relaxed
```

## Cheat codes
- **« Partition = grain, Cluster = accès, Compaction = équilibre »** : les trois leviers, dans l'ordre de l'objectif.
- **« 1 To, 1 Go, 100 To »** : sous 1 To pas de partition ; ≥ 1 Go par partition ; partition envisageable seulement vers 100 To.
- **« Liquid et partition ne dansent pas ensemble »** (ni avec ZORDER).
- **« 4 clés max, et FULL après un changement »** : `ALTER ... CLUSTER BY` ne réécrit rien ; `OPTIMIZE FULL` reclusterise.
- **« Externe = pas de PO »** : auto compaction + `OPTIMIZE` planifié.
- **« Iceberg managé = liquid only »** : `PARTITIONED BY` devient des clés de clustering.
- **« IDENTITY = BIGINT, unique, avec trous »** ; pas dans une MV.
- **« Hash = chaos »** : une clé hash disperse les lignes et casse le clustering.
- **« PK n'empêche rien, RELY fait confiance »** : non appliquée ; avec `RELY`, `DISTINCT` et jointures inutiles disparaissent.
- **« MV = vite, Metric View = juste »** : souvent les deux ensemble.
- **« Mesure = MEASURE() »** : jamais `SELECT *`, jamais `SUM(MEASURE())`.
- **« Version + source = obligatoires »** dans le YAML.
- **« Incrémental = serverless + row tracking + pas d'horloge dans le SELECT »**.
- **« STRICT échoue plutôt que tout recalculer »**.
- **« Ratio pré-calculé = ratio faux »** : on ne moyenne pas un panier moyen journalier ; on le définit en mesure.
- **« Dimension qui change → SCD 2 via AUTO CDC »**.
- **« Gold = étoile »** : silver conforme, gold dimensionnel.

## Pièges d'examen
- **Commentaire sur chaque dashboard expliquant le calcul** pour unifier une métrique : ne garantit rien, la réponse est une metric view.
- **Python UDF copiée dans chaque notebook** pour une métrique : non gouvernée, divergente, lente.
- **Metric view seule pour résoudre la lenteur** : sans `materialization`, elle ne pré-calcule rien → MV.
- **Partitionner la table de faits par `customer_id`** : cardinalité trop forte. On clusterise sur cette colonne.
- **Partitionner une table de quelques centaines de Go** : sous 1 To, ne pas partitionner.
- **Partition + `CLUSTER BY`** sur la même table : impossible.
- **Changer les clés de clustering et s'attendre à ce que l'historique soit réorganisé** : il faut `OPTIMIZE FULL`.
- **Activer Predictive Optimization sur une table externe** : non supporté.
- **`days(ts)` ou `bucket()` sur une table Iceberg managée** : non supporté ; Liquid Clustering.
- **Streaming table pour un agrégat gold qui doit refléter des corrections** : c'est une materialized view.
- **Colonne `IDENTITY` dans une MV** : non supporté.
- **`monotonically_increasing_id()` ou `sha2()` comme clé de substitution** : non stable entre exécutions pour l'un, non ordonnée pour l'autre.
- **Compter sur la PK pour rejeter les doublons** : elle n'est pas appliquée ; dédupliquer dans le pipeline.
- **`RELY` sur une clé non unique** : résultats faux.
- **`current_timestamp() AS refreshed_at` dans le `SELECT` d'une MV** : force un recalcul complet.
- **`SELECT *` sur une metric view** ou **lire une mesure sans `MEASURE()`** : erreur.
- **Moyenne de ratios journaliers** pour obtenir un ratio mensuel : faux, utiliser une mesure de metric view.
- **Matérialiser une metric view dont la source a un masque ABAC** : non supporté.

## Lab guidé
**Durée : 55 min.** Free Edition (SQL warehouse serverless) ou workspace payant. Free Edition : un seul pipeline actif par type, et chaque MV crée un pipeline serverless : rafraîchis les MV une par une. Le bloc `materialization` et l'étape Iceberg sont optionnels (à vérifier selon ton workspace).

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
```
✅ Attendu : `clusteringColumns = [sale_date, customer_sk]`, `partitionColumns` vide.
```sql
CREATE TABLE bad_layout (a INT, d DATE) PARTITIONED BY (d) CLUSTER BY (a);
```
✅ Attendu : erreur, clustering et partitionnement sont incompatibles.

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

**9. Nettoyage (2 min)**
```sql
DROP CATALOG lab_dm CASCADE;
```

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
- D. A metric view queried with `` SUM(MEASURE(`Avg Order Value`)) `` by month

<details><summary>Réponse</summary>

**B.** Une moyenne de ratios n'est pas le ratio. La mesure de la metric view est recalculée au grain demandé (mois, région…), avec une définition unique et gouvernée.
- A : reproduit l'erreur (moyenne de moyennes) et duplique la définition.
- C : `SELECT *` n'est pas supporté sur une metric view.
- D : `SUM(MEASURE(...))` n'est pas supporté, et sommer un ratio n'a pas de sens.
</details>

## Auto-test
1. Each dashboard computes net revenue with slightly different SQL, and dashboards are slow. What do you implement?
<details><summary>Réponse</summary>Une metric view UC qui définit une fois « net revenue » (définition gouvernée et réutilisable), plus des materialized views pour les agrégats pré-calculés lus par les dashboards (séparées, ou via le bloc <code>materialization</code> de la metric view).</details>

2. How do you query a measure from a metric view?
<details><summary>Réponse</summary>Avec <code>MEASURE(`Nom de la mesure`)</code> et un <code>GROUP BY</code> sur les fields choisis. <code>SELECT *</code> et <code>SUM(MEASURE(...))</code> ne sont pas supportés.</details>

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
