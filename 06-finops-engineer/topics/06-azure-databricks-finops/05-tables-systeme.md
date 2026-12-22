# Tables système — FinOps Certified Engineer
> Fiche détaillée du sujet « Tables système » de la mind map de [06 — FinOps appliqué à Azure et Databricks](../06-azure-databricks-finops.md). Domaine officiel : **hors programme officiel** (fiche d'application) ; thèmes FCE transposés : **Data**, **Data-Driven Decision Making**.

## L'essentiel en 5 lignes
- **Principe** : les tables système donnent le **grain d'ingénierie** (job, run, warehouse) au **prix catalogue** ; la facture Azure reste la vérité financière.
- `system.billing.usage` : usage horaire en DBU, table **globale**, rétention **illimitée**, lignes disponibles en général sous **12 h**.
- Toujours **`SUM(usage_quantity)`** : une correction ajoute une ligne `RETRACTION` négative, puis une ligne `RESTATEMENT`.
- `job_id` est **NULL** pour un job lancé sur un cluster all-purpose : seuls job compute et serverless s'attribuent par job.
- `cost` et `attributed_cost` sont en **Beta** ; sur Azure, `cost` n'a que le list cost ; aucune table n'inclut VM, DBCU, crédits ou taxes.

## La table d'usage `system.billing.usage`
Une ligne par usage horaire, en DBU ou dans une autre unité (DSU, octets, tokens…), avec `sku_name`, `custom_tags` et trois structs de métadonnées.

### Colonnes principales

| Colonne | Contenu |
|---|---|
| `record_id`, `account_id`, `workspace_id` | Identifiants (`workspace_id` NULL pour les endpoints privés serverless) |
| `sku_name` | Ex. `STANDARD_ALL_PURPOSE_COMPUTE`, `%JOBS_SERVERLESS_COMPUTE%` |
| `cloud` | `AWS`, `AZURE`, `GCP` |
| `usage_start_time`, `usage_end_time`, `usage_date` | Fenêtre (UTC) et date pour agréger vite |
| `custom_tags` | `map` des tags (compute, workspace, usage policy) |
| `usage_unit`, `usage_quantity` | Unité (`DBU`…) et quantité (décimale, négative pour une retraction) |
| `record_type` | `ORIGINAL`, `RETRACTION`, `RESTATEMENT` |
| `ingestion_date` | Date d'ingestion |
| `billing_origin_product` | `JOBS`, `DLT`, `SQL`, `ALL_PURPOSE`, `INTERACTIVE`, `MODEL_SERVING`, `PREDICTIVE_OPTIMIZATION`, `NETWORKING`, `APPS`, `AI_GATEWAY`, `DEFAULT_STORAGE`, `DATA_QUALITY_MONITORING`… |
| `usage_type` | `COMPUTE_TIME`, `STORAGE_SPACE`, `NETWORK_BYTE`, `NETWORK_HOUR`, `API_OPERATION`, `TOKEN`, `GPU_TIME`, `ANSWER` |

### Structs à connaître

| Struct | Champs utiles | Renseigné pour |
|---|---|---|
| `usage_metadata` | `cluster_id` | Compute non serverless |
| | `job_id`, `job_run_id` | **Serverless jobs et job compute** ; **pas** les jobs sur all-purpose |
| | `job_name`, `notebook_id`, `notebook_path` | Serverless |
| | `warehouse_id`, `instance_pool_id`, `node_type`, `dlt_pipeline_id`, `endpoint_name`, `app_id` | Selon le produit |
| | **`usage_policy_id`** | Serverless avec usage policy ; **`budget_policy_id` est déprécié** |
| `identity_metadata` | `run_as` | Qui a exécuté (job : identité *run as* ; notebook serverless : l'utilisateur de la session ; Predictive Optimization : principal de service Databricks) |
| | `owned_by` | SQL warehouses et all-purpose classic |
| | `created_by` | All-purpose classic (tag `Creator`), Apps, agents |
| `product_features` | `is_serverless` | `true` / `false` quand on a le choix, **NULL** sinon |
| | `is_photon`, `jobs_tier`, `sql_tier`, `dlt_tier` | Options et tiers |
| | `performance_target` | `PERFORMANCE_OPTIMIZED` ou `STANDARD` (serverless jobs et pipelines), NULL ailleurs |
| | `serving_type`, `networking.connectivity_type` | Serving, réseau (`PUBLIC_IP`, `PRIVATE_IP`) |

- Pour l'all-purpose classic, `run_as`, `created_by` et `owned_by` ne sont renseignés de cette façon que pour l'usage **depuis septembre 2026** ; avant : joindre `system.compute.clusters` (dernière `change_time`).
- `node_type` ne distingue pas driver et workers : deux lignes si les types diffèrent ; le rôle se lit dans `system.compute.node_timeline` (`driver`).
- Plusieurs produits partagent un SKU : serverless jobs, Predictive Optimization et Data Quality Monitoring sont tous facturés sur le SKU **serverless jobs** ; `billing_origin_product` les distingue.

### Accès et périmètre

| Point | Règle |
|---|---|
| Prérequis | Au moins un workspace **Unity Catalog** |
| Accès par défaut | **Account admins** (toutes les lignes) |
| Donner l'accès | Account admin + metastore admin (ou `MANAGE`) : `GRANT USE CATALOG` sur `system`, `USE SCHEMA` sur `system.billing`, `SELECT` sur la table |
| Vues filtrées | `system.billing_by_principal.usage` : lignes visibles si l'on est **workspace admin** ; DBR **19+** |
| Global / régional | `billing.*` **globales** ; `lakeflow.*`, `compute.*`, `query.history` **régionales** : joindre depuis un workspace de la même région |
| Rétention | `usage`, `list_prices`, `cost` : illimitée ; la plupart des autres : **395 jours** gratuits, configurable de **30 à 3 650 jours** (stockage facturé au-delà de 395) |
| Prix | Tables gratuites, seul le compute de requête est payé |
| Streaming | `skipChangeCommits = true` ; `Trigger.AvailableNow` sur DBR 18.0+ |

```sql
GRANT USE CATALOG ON CATALOG system TO `finops-analysts`;
GRANT USE SCHEMA ON SCHEMA system.billing TO `finops-analysts`;
GRANT SELECT ON TABLE system.billing.usage TO `finops-analysts`;
GRANT SELECT ON TABLE system.billing.list_prices TO `finops-analysts`;
```
Détails d'administration (activation, autres schémas, lineage, query history) : [DE Professional — Tables système](../../../02-databricks-de-professional/topics/04-monitoring-alerting/01-tables-systeme.md).

## Les prix catalogue `system.billing.list_prices`

### Schéma

| Colonne | Contenu |
|---|---|
| `price_start_time`, `price_end_time` | Période de validité (UTC) ; `price_end_time` NULL = prix courant |
| `sku_name`, `cloud`, `currency_code`, `usage_unit` | SKU, cloud, devise (`USD`), unité |
| `pricing` | **`default`** (un prix catalogue unique, pour les estimations simples), `promotional` (promo temporaire pour tous), `effective_list` (catalogue et promo résolus) |

- Une ligne n'est ajoutée qu'au **changement de prix** : pour un prix à une date, prendre le dernier `price_start_time` ≤ date.
- Convention de ces fiches : **`pricing.default`**, le champ des exemples de la doc. `pricing.effective_list.default` donne le prix catalogue promotions comprises ; c'est la base de `active_usage_list_cost` dans `attributed_cost`.

### Vue de base de la fiche parente
Toutes les requêtes de la fiche parente partent de cette vue (catalog à adapter).
```sql
CREATE SCHEMA IF NOT EXISTS main.finops_lab;
CREATE OR REPLACE VIEW main.finops_lab.usage_priced AS
SELECT u.*,
       lp.pricing.default                    AS unit_list_price,
       u.usage_quantity * lp.pricing.default AS list_cost
FROM system.billing.usage u
LEFT JOIN system.billing.list_prices lp
  ON  lp.cloud = u.cloud AND lp.sku_name = u.sku_name
  AND u.usage_start_time >= lp.price_start_time
  AND (lp.price_end_time IS NULL OR u.usage_end_time <= lp.price_end_time);
```
Noms exacts des SKU du compte : `SELECT DISTINCT sku_name FROM system.billing.list_prices WHERE cloud = 'AZURE'`.

### Ce que le coût catalogue ne dit pas

| Composant du coût complet | Dans `usage × list_prices` ? | Où le trouver |
|---|---|---|
| DBU au prix catalogue | Oui | Tables système |
| Remises négociées, **DBCU** | Non | Facture Azure (amortized / EffectiveCost) |
| **VM, disques, IP** du classic | Non | Facture Azure, managed RG |
| Stockage ADLS, egress Azure | Non | Facture Azure |
| Crédits, taxes, support | Non | Facture |

Au FCE : le **coût complet** = plateforme + infrastructure + remises + amortissement des engagements, dans un jeu normalisé (FOCUS), relié par des métadonnées communes (tags `ClusterId`, `JobId`, custom tags). La source de vérité reste la **facture Azure**.

## Le coût pré-calculé `system.billing.cost` (Beta)

| Élément | Valeur |
|---|---|
| Statut | **Beta** ; activer la preview de compte **Cost System Table** (account console → Previews) |
| Contenu | Une ligne de coût par usage (`charge_type = USAGE`) + une ligne par **add-on** (`ADD_ON` : enhanced security and compliance, Mission Critical) |
| Colonnes | `record_id`, `related_usage_record_id`, `workspace_id`, `charge_type`, `record_type`, `billing_origin_product`, `sku_name`, `currency_code` (USD), **`list_cost`**, `applicable_discounts` (`Promotional`, `Contractual`), **`effective_cost`** |
| Azure | **List cost seulement** : `effective_cost` et `applicable_discounts` **NULL** ; utiliser `list_cost` |
| Données | Depuis le **1er janvier 2026** ; rétention illimitée ; globale |
| Exclus | Crédits, support, **amortissement des engagements**, taxes, ajustements de facture, SAP Databricks, clouds gouvernementaux |
| Corrections | `RETRACTION` + `RESTATEMENT`, y compris des corrections **de contrat** (prix) sans correction d'usage : sommer toutes les lignes |
| Métadonnées | Aucune (ni tags ni job) : joindre `usage` sur `related_usage_record_id` |

```sql
-- Coût catalogue par job sur 30 jours, sans jointure de prix (Beta)
SELECT u.workspace_id, u.usage_metadata.job_id, ROUND(SUM(c.list_cost), 2) AS list_cost
FROM system.billing.cost c
JOIN system.billing.usage u ON c.related_usage_record_id = u.record_id
WHERE u.usage_metadata.job_id IS NOT NULL
  AND c.usage_start_time >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL ORDER BY list_cost DESC;
```

## Le coût par requête `system.billing.attributed_cost` (Beta)
- Statut **Beta** ; **395 jours** ; globale ; disponible sous **24 h** ; une ligne par **requête** de SQL warehouse ayant consommé du compute (les requêtes servies par le cache de résultats n'ont pas de ligne).
- Colonnes : `usage_metadata.sql` (`statement_id`, `warehouse_id`, `client_application`, `query_source` : job, dashboard, alerte, Genie…), `identity_metadata.executed_by`, `active_usage_quantity`, **`active_usage_list_cost`** (prix `effective_list`, sans remises), `granular_tags.query_tags`, `usage_record_ids` (tableau), `custom_tags` du warehouse.
- Calcul : chaque période facturée du warehouse est répartie entre les requêtes au prorata du **temps d'exécution des tâches** ; part plafonnée à un cluster pendant la durée de la requête ; le **temps inactif** (*unattributed time*) reste non attribué. Donc Σ `active_usage_quantity` ≤ `usage_quantity` du warehouse.
- Vue filtrée : `system.billing_by_principal.attributed_cost` (workspace admin).

```sql
-- Part d'usage active d'hier par warehouse : une faible part signale un auto stop trop long
WITH billed AS (
  SELECT usage_metadata.warehouse_id AS warehouse_id, SUM(usage_quantity) AS billed_dbus
  FROM system.billing.usage
  WHERE usage_date = current_date() - 1 AND billing_origin_product = 'SQL'
    AND usage_metadata.warehouse_id IS NOT NULL
  GROUP BY 1),
attributed AS (
  SELECT usage_metadata.sql.warehouse_id AS warehouse_id, SUM(active_usage_quantity) AS active_dbus
  FROM system.billing.attributed_cost WHERE usage_date = current_date() - 1 GROUP BY 1)
SELECT b.warehouse_id, b.billed_dbus, COALESCE(a.active_dbus, 0) AS active_dbus,
       ROUND(COALESCE(a.active_dbus, 0) / b.billed_dbus, 2) AS active_share
FROM billed b LEFT JOIN attributed a USING (warehouse_id)
ORDER BY b.billed_dbus - COALESCE(a.active_dbus, 0) DESC;
```
Pour un chargeback **complet** : répartir le total facturé du warehouse au prorata de l'usage actif de chaque équipe (query tag), de préférence par jour ou par heure.

### `system.billing.account_prices`
Le **Usage Dashboard v2.0 (Preview)** exige `SELECT` sur cette table, mais elle est **absente** de la liste officielle des tables système (*System tables reference*) : contenu non documenté, ne pas s'en servir comme source de prix.

## Corrections : toujours sommer
- Une correction ajoute une ligne `RETRACTION` (mêmes champs, `usage_quantity` **négative**) puis une ligne `RESTATEMENT` (valeurs corrigées) ; parfois une retraction seule si la ligne d'origine n'aurait pas dû exister.
- Le délai habituel (12 h) ne vaut que pour les lignes `ORIGINAL`.
- Règle : **`SUM(usage_quantity)`**, jamais `COUNT(*)` ni un filtre `record_type = 'ORIGINAL'`.

Exemple : ORIGINAL 259,4356 DBU, RETRACTION −259,4356, RESTATEMENT 250,0000. Somme = **250 DBU** (juste). `COUNT(*)` = 3 lignes ; un filtre `ORIGINAL` = 259,4356 (faux).

```sql
SELECT usage_metadata.job_id, usage_start_time, usage_end_time,
       SUM(usage_quantity) AS usage_quantity
FROM system.billing.usage
GROUP BY ALL
HAVING usage_quantity != 0;
```

## Requêtes prêtes à l'emploi (approfondissement)
Les huit requêtes de la fiche parente, sur la vue `main.finops_lab.usage_priced` (coût catalogue, `pricing.default`). Le lab de la fiche parente les lance dans cet ordre.

**1. Coût par job sur 30 jours, avec le nom et le coût par run**
```sql
WITH jobs_latest AS (
  SELECT workspace_id, job_id, name
  FROM system.lakeflow.jobs
  QUALIFY ROW_NUMBER() OVER (PARTITION BY workspace_id, job_id ORDER BY change_time DESC) = 1
)
SELECT u.workspace_id, u.usage_metadata.job_id AS job_id, j.name,
       COUNT(DISTINCT u.usage_metadata.job_run_id)            AS runs,
       ROUND(SUM(u.list_cost), 2)                             AS list_cost_usd,
       ROUND(SUM(u.list_cost) / NULLIF(COUNT(DISTINCT u.usage_metadata.job_run_id), 0), 3) AS cost_per_run
FROM main.finops_lab.usage_priced u
LEFT JOIN jobs_latest j ON j.workspace_id = u.workspace_id AND j.job_id = u.usage_metadata.job_id
WHERE u.billing_origin_product = 'JOBS'
  AND u.usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL
ORDER BY list_cost_usd DESC
LIMIT 50;
```

**2. Coût par équipe (tag), avec la part non taggée**
```sql
SELECT coalesce(custom_tags['team'], '(non taggé)')                AS team,
       ROUND(SUM(list_cost), 2)                                     AS list_cost_usd,
       ROUND(100 * SUM(list_cost) / SUM(SUM(list_cost)) OVER (), 1) AS pct
FROM main.finops_lab.usage_priced
WHERE usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL
ORDER BY list_cost_usd DESC;
```

**3. Part serverless contre classic**
```sql
SELECT CASE WHEN product_features.is_serverless THEN 'serverless'
            WHEN NOT product_features.is_serverless THEN 'classic'
            ELSE 'sans choix (NULL)' END                              AS compute_model,
       billing_origin_product,
       ROUND(SUM(list_cost), 2)                                       AS list_cost_usd,
       ROUND(100 * SUM(list_cost) / SUM(SUM(list_cost)) OVER (), 1)   AS pct
FROM main.finops_lab.usage_priced
WHERE usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL
ORDER BY list_cost_usd DESC;
```
La part classic **sous-estime** le coût réel : les VM sont facturées par Azure.

**4. Top 10 des SQL warehouses les plus chers, avec leurs réglages**
```sql
WITH wh AS (
  SELECT workspace_id, warehouse_id, warehouse_name, warehouse_type, warehouse_size,
         auto_stop_minutes, max_clusters
  FROM system.compute.warehouses
  QUALIFY ROW_NUMBER() OVER (PARTITION BY workspace_id, warehouse_id ORDER BY change_time DESC) = 1
)
SELECT u.workspace_id, u.usage_metadata.warehouse_id AS warehouse_id, wh.warehouse_name,
       wh.warehouse_type, wh.warehouse_size, wh.auto_stop_minutes, wh.max_clusters,
       ROUND(SUM(u.usage_quantity), 1) AS dbu,
       ROUND(SUM(u.list_cost), 2)      AS list_cost_usd
FROM main.finops_lab.usage_priced u
LEFT JOIN wh ON wh.workspace_id = u.workspace_id AND wh.warehouse_id = u.usage_metadata.warehouse_id
WHERE u.usage_metadata.warehouse_id IS NOT NULL
  AND u.usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL
ORDER BY list_cost_usd DESC
LIMIT 10;
```
Pour aller plus loin : `system.billing.attributed_cost` donne le coût par requête, par utilisateur (`executed_by`) ou par query tag ; une faible part d'usage actif signale un auto stop trop long (requête de la section précédente).

**5. % du coût non taggé, par mois (KPI d'allocation)**
```sql
SELECT date_trunc('MONTH', usage_date)                                         AS month,
       ROUND(SUM(list_cost), 2)                                                AS total_usd,
       ROUND(100 * SUM(CASE WHEN custom_tags['team'] IS NULL THEN list_cost ELSE 0 END)
             / NULLIF(SUM(list_cost), 0), 1)                                   AS pct_cost_untagged
FROM main.finops_lab.usage_priced
WHERE usage_date >= add_months(date_trunc('MONTH', current_date()), -6)
GROUP BY ALL
ORDER BY month;
```

**6. Tendance quotidienne avec drapeau d'anomalie** (moyenne et écart-type sur 28 jours glissants, jour courant incomplet exclu ; `ANOMALY` si au moins 14 jours d'historique et coût > moyenne + 3 σ ou > 1,5 × moyenne)
```sql
WITH daily AS (
  SELECT usage_date, SUM(list_cost) AS cost
  FROM main.finops_lab.usage_priced
  WHERE usage_date >= current_date() - INTERVAL 120 DAYS
    AND usage_date <  current_date()
  GROUP BY usage_date
),
stats AS (
  SELECT usage_date, cost,
         AVG(cost)    OVER w AS avg_28d,
         STDDEV(cost) OVER w AS sd_28d,
         COUNT(*)     OVER w AS n_days
  FROM daily
  WINDOW w AS (ORDER BY usage_date ROWS BETWEEN 28 PRECEDING AND 1 PRECEDING)
)
SELECT usage_date, ROUND(cost, 2) AS cost, ROUND(avg_28d, 2) AS avg_28d,
       CASE WHEN n_days >= 14 AND (cost > avg_28d + 3 * sd_28d OR cost > 1.5 * avg_28d)
            THEN 'ANOMALY' ELSE 'ok' END AS flag
FROM stats
ORDER BY usage_date DESC;
```

**7. Jobs qui tournent sur du all-purpose** (requête officielle : `job_id` étant NULL dans `usage`, on explose `compute_ids` de `system.lakeflow.job_task_run_timeline` et on joint `system.compute.clusters` où `cluster_source` vaut `UI` ou `API`)
```sql
WITH clusters AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY workspace_id, cluster_id ORDER BY change_time DESC) AS rn
  FROM system.compute.clusters
  WHERE cluster_source = 'UI' OR cluster_source = 'API'
  QUALIFY rn = 1
),
job_tasks_exploded AS (
  SELECT workspace_id, job_id, EXPLODE(compute_ids) AS cluster_id
  FROM system.lakeflow.job_task_run_timeline
  WHERE period_start_time >= current_date() - INTERVAL 30 DAY
  GROUP BY ALL
)
SELECT t1.*, t2.cluster_name, t2.owned_by, t2.dbr_version
FROM job_tasks_exploded t1
JOIN clusters t2 USING (workspace_id, cluster_id);
```

**8. Métrique unitaire : coût par run réussi et coût des échecs**
```sql
WITH run_cost AS (
  SELECT workspace_id, usage_metadata.job_id AS job_id, usage_metadata.job_run_id AS run_id,
         SUM(list_cost) AS cost
  FROM main.finops_lab.usage_priced
  WHERE billing_origin_product = 'JOBS' AND usage_date >= current_date() - INTERVAL 30 DAYS
  GROUP BY ALL
),
run_state AS (
  SELECT workspace_id, job_id, run_id, max_by(result_state, period_end_time) AS result_state
  FROM system.lakeflow.job_run_timeline
  WHERE period_start_time >= current_date() - INTERVAL 31 DAYS
  GROUP BY ALL
)
SELECT c.workspace_id, c.job_id,
       COUNT(*)                                                       AS runs,
       COUNT_IF(s.result_state = 'SUCCEEDED')                         AS ok_runs,
       ROUND(SUM(c.cost), 2)                                          AS total_cost,
       ROUND(SUM(c.cost) / NULLIF(COUNT_IF(s.result_state = 'SUCCEEDED'), 0), 3) AS cost_per_successful_run,
       ROUND(SUM(CASE WHEN s.result_state <> 'SUCCEEDED' THEN c.cost ELSE 0 END), 2) AS wasted_cost
FROM run_cost c
LEFT JOIN run_state s USING (workspace_id, job_id, run_id)
GROUP BY ALL
ORDER BY total_cost DESC;
```
Variante sans jointure de prix (Beta) : joindre `system.billing.cost` à `system.billing.usage` (`related_usage_record_id = record_id`) et sommer `list_cost`. Méthode des métriques unitaires : [FCE — Unit economics](../04-valeur-prevision/01-unit-economics.md).

### Labs C, D et H de la fiche parente
- **C** : warehouse serverless **2X-Small** (4 DBU/h), scaling 1-1, auto stop 5 min, tag `team = finops-lab` ; créer la vue, vérifier `SELECT COUNT(*) FROM system.billing.usage WHERE usage_date >= current_date() - 7`.
- **D** : requêtes 1 à 7. Attendu : une ligne `(non taggé)` (dette d'allocation) ; `PREDICTIVE_OPTIMIZATION` ou `SQL` côté serverless même sans job ; la liste des jobs à migrer ; puis comparer le total du mois au montant *Azure Databricks* de cost analysis (écart : remises, DBCU, VM).
- **H** : job serverless lancé 3 fois + un run en échec ; le lendemain, requête 8 : `ok_runs = 3`, `wasted_cost > 0`.

## Tableaux de comparaison / de décision

| Table | Statut | Contenu clé | Rétention | Portée |
|---|---|---|---|---|
| `system.billing.usage` | GA | Usage horaire, métadonnées | Illimitée | Globale |
| `system.billing.list_prices` | GA | Prix catalogue historiques | Illimitée | Globale |
| `system.billing.cost` | **Beta** | Coût USD pré-calculé, add-ons | Illimitée (données depuis le 01/01/2026) | Globale |
| `system.billing.attributed_cost` | **Beta** | Coût estimé par requête SQL | 395 jours | Globale |
| `system.lakeflow.job_run_timeline`, `job_task_run_timeline` | GA | Runs, états, `compute_ids` | 395 jours | Régionale |
| `system.compute.clusters`, `warehouses` | GA | Configurations (SCD) | Illimitée / 395 jours | Régionale |

| Question | Table |
|---|---|
| Combien de DBU par job, par tag, par produit ? | `usage` |
| Combien en dollars catalogue ? | `usage` × `list_prices`, ou `cost` (Beta) |
| Quel utilisateur ou dashboard coûte sur un warehouse partagé ? | `attributed_cost` |
| Le coût facturé réel, avec DBCU et VM ? | **Facture Azure** (export FOCUS) |

## Pièges d'examen
- `COUNT(*)` ou filtre `ORIGINAL` : les retractions faussent le total ; toujours `SUM`.
- Chercher les jobs sur all-purpose avec `job_id IS NOT NULL` : `job_id` y est NULL.
- Prendre `usage × list_prices` pour la facture : ni VM, ni remises, ni DBCU.
- Croire que `system.billing.cost` donne l'`effective_cost` sur Azure : NULL, list cost seulement.
- Sommer `active_usage_quantity` pour refacturer tout un warehouse : le temps inactif manque.
- Joindre `lakeflow` ou `compute` depuis un workspace d'une autre région : tables régionales.
- Filtrer le serverless avec `is_serverless = false` sans gérer les NULL.
- Utiliser `budget_policy_id` : déprécié, prendre `usage_policy_id`.
- Au FCE : « DBU » se dit *usage unit / pricing unit* ; la table d'usage est une *source de données* à normaliser avec le reste.

## Questions flash
1. Pourquoi faut-il sommer `usage_quantity` ?
<details><summary>Réponse</summary>

Les corrections ajoutent une retraction négative et une restatement : la somme annule l'erreur et garde la valeur corrigée.
</details>

2. Quand `product_features.is_serverless` vaut-il NULL ?
<details><summary>Réponse</summary>

Quand le produit n'offre pas le choix entre serverless et classic ; alternative : `sku_name LIKE '%SERVERLESS%'`.
</details>

3. Pour quels computes `usage_metadata.job_id` est-il renseigné ?
<details><summary>Réponse</summary>

Serverless jobs et job compute ; pas les jobs lancés sur all-purpose.
</details>

4. Quel champ de prix utilisent les requêtes de ces fiches, et que change `pricing.effective_list` ?
<details><summary>Réponse</summary>

`pricing.default`, le prix catalogue des exemples de la doc. `effective_list` résout catalogue et promotions temporaires.
</details>

5. Comment joindre `system.billing.cost` à l'usage ?
<details><summary>Réponse</summary>

`cost.related_usage_record_id = usage.record_id`.
</details>

6. Pourquoi `effective_cost` est-il NULL sur Azure ?
<details><summary>Réponse</summary>

La table montre le list cost seulement pour Azure Databricks ; les remises et le DBCU sont sur la facture Azure.
</details>

7. Que n'attribue pas `attributed_cost` ?
<details><summary>Réponse</summary>

Le temps où le warehouse tourne sans requête (unattributed time), ni les requêtes servies par le cache.
</details>

8. Qui peut lire `system.billing.usage` par défaut ?
<details><summary>Réponse</summary>

Les account admins ; les autres via `USE CATALOG`, `USE SCHEMA`, `SELECT`, ou la vue `billing_by_principal.usage` s'ils sont workspace admins.
</details>

9. Pourquoi le coût d'un job classic calculé dans les tables système diffère-t-il de la facture ?
<details><summary>Réponse</summary>

Il ne compte que les DBU au prix catalogue : VM, disques et réseau Azure sont facturés à part, et remises, DBCU et crédits sont ignorés.
</details>

10. Quel est le délai habituel des lignes d'usage ?
<details><summary>Réponse</summary>

Environ 12 h pour les lignes `ORIGINAL` (plus long pour un nouveau workspace).
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/ — liste, statuts, rétention, global / régional, accès, rétention configurable
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/billing — schéma de `usage`, structs, record types, `budget_policy_id` déprécié
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/pricing — `list_prices`, `pricing` (`default` dans les exemples officiels)
- https://docs.databricks.com/aws/en/admin/system-tables/ — liste officielle des tables `system.billing` (sans `account_prices`)
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/cost — `system.billing.cost`, list cost seulement sur Azure, limites
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/attributed-cost — calcul, colonnes, requêtes de chargeback
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/jobs-cost — requêtes officielles de coût des jobs
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/usage — `account_prices` requise par le dashboard v2.0
