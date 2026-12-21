# FinOps appliqué à Azure et Databricks
> FinOps Certified Engineer · [Programme](../README.md) · [Suivi](../suivi.md) · **fiche d'application, hors programme officiel** (transposable)

L'examen FCE est neutre et multi-cloud : aucune question ne portera sur un nom Azure ou Databricks. Cette fiche applique chaque thème officiel du cours à ta stack (AZ-104, AZ-305, Databricks Pro) pour que tu pratiques les concepts sur du concret. Optimisation Delta, Photon et query profile : voir la fiche Pro [05 — Cost & Performance](../../02-databricks-de-professional/topics/05-cost-performance.md), non répétée ici. État des docs au 20/12/2026.

## Fiches détaillées par sujet
- [Cost Management](06-azure-databricks-finops/01-cost-management.md) — scopes EA / MCA, exports FOCUS en Parquet, budgets, anomalies, allocation et tag inheritance, Advisor.
- [Engagements Azure](06-azure-databricks-finops/02-engagements-azure.md) — reservations d'abord, savings plan horaire, DBCU pour les seules DBU, Hybrid Benefit, PTU.
- [Gouvernance](06-azure-databricks-finops/03-gouvernance.md) — Azure Policy (deny, modify), compute policies, serverless usage policies, budgets Databricks et tags.
- [Durabilité](06-azure-databricks-finops/04-durabilite.md) — Carbon optimization, données mensuelles au 19, API, retrait de l'EID en mars 2027, méthodologie.
- [Tables système](06-azure-databricks-finops/05-tables-systeme.md) — `usage`, `list_prices`, `cost` et `attributed_cost` (Beta), corrections par SUM, requêtes FinOps.
- [Modèle de coût](06-azure-databricks-finops/06-modele-de-cout.md) — classic DBU + VM, serverless tout inclus, multiplicateurs, warehouses, Photon.
- [Leviers](06-azure-databricks-finops/07-leviers.md) — job compute, spot (driver on-demand), auto-termination, Predictive Optimization, mesure du gain.
- [Outils](06-azure-databricks-finops/08-outils.md) — FinOps toolkit et hubs, usage dashboards, SQL alerts, pricing calculator.

## Ce qu'il faut maîtriser

### 0. Correspondance thème FCE → Azure / Databricks → exercice

| Thème officiel FCE | Ce que tu pratiques sur Azure / Databricks | Exercice (voir Lab) |
|---|---|---|
| **Cloud Journey for Organizations** | Hiérarchie MG → subscriptions → RG ; scopes de facturation EA / MCA ; compte Databricks → workspaces ; managed resource group des VM classic | Dessiner où apparaît chaque coût Databricks : DBU (meter Azure Databricks) et VM (managed RG) |
| **Data** | Exports Cost Management, `system.billing.*`, `system.compute.*`, `system.lakeflow.*` | §9 : requêtes 1 à 8 |
| **FOCUS** | Export *Cost and usage details (FOCUS)*, FinOps hubs, colonnes `x_` (extensions Microsoft) | Lab A : export FOCUS, comparer BilledCost et EffectiveCost |
| **Sustainability** | Carbon optimization (portail), Emissions Impact Dashboard (retiré le 31/03/2027), auto-stop, choix de région | Relever les émissions d'un RG Databricks sur 2 mois |
| **Partnerships** | Finance et achats (budgets, chargeback), équipe compte Microsoft (EA / MCA), équipe compte Databricks (pré-achat DBCU) | Normaliser 12 mois d'usage en DBCU pour préparer une négociation |
| **The Iron Triangle** | Photon (vitesse contre DBU), serverless *performance optimized* contre *standard*, taille de warehouse contre auto-stop, spot (coût contre fiabilité) | Calculer le coût par run avec et sans Photon |
| **Optimizations** | Advisor, reservations, savings plans, Hybrid Benefit, job compute, spot, auto-termination, Predictive Optimization | §9 requête 7 (jobs sur all-purpose), plan de migration |
| **Automation** | Azure Policy (*deny*, *modify*), compute policies, serverless usage policies, budgets avec action groups, SQL alerts, IaC | Lab E, F, G |
| **Data-Driven Decision Making** | Cost analysis, usage dashboards, AI/BI dashboard, métriques unitaires, détection d'anomalies | Lab G et H : coût par run réussi |
| **FinOps for AI** (catégorie technologique, fiche 02 § 14) | Azure OpenAI / Foundry : déploiements *standard* (au token), *batch* (token remisé, asynchrone), **provisioned throughput** facturé **par PTU et par heure quel que soit le nombre de tokens**, remisé par **Azure reservation 1 mois ou 1 an** (qui ne garantit pas la capacité : déployer d'abord, réserver ensuite) ; **spillover** du provisionné saturé vers un déploiement standard (= débit réservé sur la base + pics au token) ; Databricks : model serving et foundation model APIs (`billing_origin_product = 'MODEL_SERVING'`, `usage_type = 'TOKEN'`), AI Gateway (limites de débit, suivi d'usage, à vérifier selon l'édition) | Requête : DBU de model serving par `endpoint_name` et par tag ; comparer coût PTU mensuel vs tokens consommés au tarif standard |

### 1. Azure Cost Management + Billing

**Scopes** (où l'on regarde et où l'on configure) :
| Famille | Scopes |
|---|---|
| RBAC | Management group, subscription, resource group |
| EA | Billing account (enrollment), department, enrollment account |
| MCA | Billing account, billing profile, invoice section (+ customer pour les partenaires) |

**Cost analysis** : *smart views* (Resources, Resource groups, Services, Subscriptions, Reservations) avec les **Insights** (anomalies) ; vues personnalisables (Accumulated costs, Daily costs, Cost by service, Invoice details) ; group by tag, meter, resource ; actual contre amortized.

**Exports** (outil d'ingestion) :
- Datasets : Cost and usage details **actual**, **amortized**, **FOCUS** (combine actual et amortized), price sheet, reservation details / recommendations / transactions. *Usage only* : plus proposé pour les nouveaux exports.
- Version FOCUS la plus récente dans le schéma : **1.2-preview** (EA et MCA). Le dataset *cost and usage* en est à `2026-10-01`, avec les nouvelles colonnes `priceFactors` et `supplementalChargeDetails`.
- Fréquences : quotidienne (month-to-date), mensuelle (mois précédent ou mois de facturation précédent), ponctuelle. Destination : compte de stockage blob ou fichiers, en **CSV** (None/Gzip) ou **Parquet** (None/Snappy).
- **Partitionnement** toujours actif (chaque fichier fait moins de 1 Go non compressé) : lire `manifest.json`, sans deviner les noms. **Overwrite** activé par défaut. Chemin : `container/dir/ExportName/[YYYYMMDD-YYYYMMDD]/[RunID]/`.
- Historique : **13 mois** depuis le portail (*Export selected dates*, mois par mois) ; jusqu'à **7 ans** par l'API pour actual / amortized / FOCUS.
- Les 5 premiers jours du mois, un 2ᵉ run réécrit le mois précédent : des frais tardifs peuvent arriver jusqu'à 72 h après la clôture.
- FOCUS **non supporté** au scope management group ni pour les abonnements **MOSA (pay-as-you-go)**. Les exports au scope MG ne fonctionnent qu'en EA, en usage seulement (ni achats ni amortized).
- Stockage derrière un pare-feu : *Allow trusted Azure services* ; une managed identity reçoit Storage Blob Data Contributor.

**Allocation** :
- **Tag inheritance** (EA, MCA, MPA) : applique les tags de la subscription et du RG (et du billing profile en MCA) aux **lignes d'usage**, pas aux ressources. Effet sur le mois en cours, sous 8 à 24 h.
- **Cost allocation rules** (EA et MCA seulement ; Enterprise Administrator ou billing account owner) : réaffectent le coût de sources (subscriptions, RG, tags) vers des cibles. Répartition : égale, au prorata du coût total, compute, storage ou network, ou en % personnalisé. Achats exclus (reservations, savings plans). Prise en compte sous 24 h. Visible dans cost analysis, budgets, prévisions et exports (colonne `costAllocationRuleName`). **Aucun effet sur la facture.**

**Budgets Azure** : scopes MG / subscription / RG et scopes de facturation. Reset mensuel, trimestriel ou annuel. Jusqu'à **5 seuils** en % du montant, de type *Actual* ou *Forecasted*. Évaluation toutes les **24 h**, email en général dans l'heure qui suit. Évaluation sur le coût **actual** (pas l'amortized). Les **action groups** (Logic App, Function, runbook) ne marchent qu'aux scopes **subscription et RG**. Un budget **ne stoppe jamais** les ressources : c'est l'action group qui peut agir.

**Anomalies** : modèle WaveNet univarié entraîné sur **60 jours**, lancé **36 h** après la fin de la journée UTC, **par subscription**. Alertes d'anomalie : scope subscription uniquement, **5 règles max** par subscription, rôle Cost Management Contributor (ou plus), un seul email par détection. Pour automatiser : boîte surveillée par Logic Apps / Power Automate, ou l'API Scheduled Actions (`InsightAlert`).

### 2. Azure Advisor (catégorie Cost)
- **Shutdown** : P95 du CPU max < 3 %, P100 du CPU moyen sur 3 jours ≤ 2 %, réseau sortant < 2 %.
- **Resize** : CPU, mémoire et réseau sortant. Cibles : charges *user-facing* P95 CPU ≤ 40 % et P99 mémoire ≤ 60 % ; charges non user-facing 80 % / 80 %. Peut proposer une autre série ou génération, ou des **B-series** (burstable).
- Lookback configurable : **7, 14, 21, 30, 60 ou 90 jours** (prise en compte sous 48 h). Le filtre de CPU moyen par subscription filtre les recommandations sans changer leur calcul.
- Limites : économies calculées au **prix public**, sans tenir compte des reservations ni des savings plans existants. Un resize vers une autre série peut **faire perdre** une reservation.
- Recommandations d'achat de reservations et de savings plans, ressources inactives, Advisor score.

### 3. Engagements tarifaires Azure + Databricks

| | Reservation | Savings plan (compute / databases) | **Databricks pre-purchase (DBCU)** |
|---|---|---|---|
| Engagement | Produit, région, taille (flexibilité de taille dans un groupe de séries) | Montant par heure, 1 ou 3 ans | Pool de **DBCU** prépayé, 1 ou 3 ans |
| Couvre | La ressource réservée | Compute : VM, App Service, Functions Premium, ACI, Container Apps… (pas logiciel, réseau ni stockage) | **Seulement les DBU**, tous workloads et tiers ; ni VM, ni stockage, ni réseau |
| Application | **En premier** | Après les reservations, en commençant par l'usage le plus remisé ; l'engagement horaire non utilisé est perdu | Décompte au ratio du prix catalogue du workload ; le plan qui expire en premier est consommé d'abord ; pas d'expiration horaire |
| Annulation | Remboursement plafonné à **50 000 USD** sur 12 mois glissants | **Impossible** | **Impossible** (« all purchases are final ») |
| Échange | Achats après le **1er février 2027** non échangeables si le service est couvert par les savings plans. Achats antérieurs : un dernier échange | Non. Trade-in reservation → savings plan possible | Non |
| Scope | RG, subscription, MG, shared | Idem | Idem |

- Exemple de décompte DBCU (doc) : 1 DBU All-purpose Premium consomme 0,55 DBCU ; 1 DBU Jobs Premium consomme 0,30 DBCU. **Photon augmente le nombre de DBU.**
- Quand le DBCU s'applique, la charge on-demand apparaît **à 0** dans l'usage actual.
- Les reservations et savings plans de VM couvrent-ils les VM du classic compute (managed RG) ? Logique, puisque ce sont des VM Azure, mais **(à vérifier)** : aucune page officielle ne le dit explicitement.
- **Azure Hybrid Benefit** : `licenseType = Windows_Server` sur la VM, sans redémarrage, au moins 8 cœurs de licence par VM. Sans objet pour les VM Linux de Databricks.

### 4. Gouvernance Azure des tags (Azure Policy)
| Besoin | Définition intégrée | Effet |
|---|---|---|
| Bloquer une ressource sans tag | *Require a tag on resources* / *Require a tag and its value on resources* (ne s'applique pas aux RG) | `deny` |
| Bloquer un RG sans tag | *Require a tag on resource groups* | `deny` |
| Recopier le tag du RG / de la subscription | *Inherit a tag from the resource group (if missing)* / *from the subscription (if missing)* | `modify` + **remediation task** pour l'existant |
| Ajouter un tag fixe | *Add a tag to resources* / *Add or replace a tag on resources* | `modify` |

`append` est l'ancienne génération : elle ne remédie pas l'existant. Ne pas confondre l'effet `modify` d'Azure Policy (il écrit sur la ressource) et la *tag inheritance* de Cost Management (elle n'écrit que dans les lignes de coût). Effet d'un `deny` de tags sur les ressources que Databricks crée dans le managed RG : **(à vérifier)** ; tester avant d'assigner au niveau de la subscription.

### 5. Durabilité
- **Carbon optimization** (portail Azure, gratuit) : émissions par subscription, RG, ressource, type et région ; vue billing account ; export CSV et REST API ; recommandations (SKU plus efficace, arrêt des ressources inactives) avec gain carbone **et** coût.
- Données **mensuelles** : le mois M est disponible au plus tard le **19 de M+1**. Rétention de **12 mois** : exporter régulièrement pour garder l'historique.
- Rôles : Owner, Contributor, Reader ou **Carbon optimization Reader**.
- **Emissions Impact Dashboard** (Power BI) : **retiré le 31 mars 2027**, donc avant ton examen. Exporter son historique avant.

### 6. FinOps toolkit et estimation
- **FinOps toolkit** (open source, versions mensuelles ; numéro de la dernière version **à vérifier** sur GitHub) : **FinOps hubs**, **Power BI reports** (5 rapports : variantes storage, KQL et demo), **workbooks** (optimization, governance), **Azure Optimization Engine**, module PowerShell, modules Bicep, open data (pricing units, regions, services → catégories de service FOCUS).
- **FinOps hubs** : exports Cost Management → Data Lake Gen2 → Data Factory → **Azure Data Explorer** ou **Microsoft Fabric Real-Time Intelligence**. Les versions **0.2+ exigent des exports FOCUS** (donc pas de MOSA). Environ 120 $/mois avec ADX (300 $ en Fabric F2) + 10 $ par million de dollars suivi. Serveur MCP pour les agents IA.
- Alternative légère : export FOCUS chargé directement dans un workspace Fabric.
- **Azure pricing calculator** : estimation avant déploiement (shift-left). Il chiffre les DBU Databricks à part des VM : additionner les deux.

### 7. Databricks : le modèle de coût

| Mode | Ce qu'on paie | Où ça apparaît |
|---|---|---|
| **Classic** (all-purpose, jobs, pipelines, warehouses classic / pro) | **DBU** + **VM, disques, réseau** (Azure, dans le managed RG) | DBU dans `system.billing.usage` ; VM sur la facture Azure, avec les tags propagés |
| **Serverless** (notebooks, jobs, pipelines, SQL serverless, model serving) | DBU qui **incluent** le compute | `system.billing.usage` (`product_features.is_serverless = true`, `sku_name LIKE '%SERVERLESS%'`) |

- **Le tarif DBU dépend du SKU** : all-purpose > jobs. Exemples réels de noms : `STANDARD_ALL_PURPOSE_COMPUTE`, `%JOBS_SERVERLESS_COMPUTE%`. Pour la liste exacte sur ton compte : `SELECT DISTINCT sku_name FROM system.billing.list_prices WHERE cloud = 'AZURE'`.
- **SKU Automated Serverless** (multiplicateurs) : serverless jobs et pipelines 1×, **Predictive Optimization 1×**, Data Quality Monitoring 2×, Data Classification 3×. Les DBU affichés incluent déjà le multiplicateur.
- **SQL Serverless (DBU/h)** : 2X-Small 4 · X-Small 6 · Small 12 · Medium 24 · Large 40 · X-Large 80 · 2X-Large 144 · 3X-Large 272 · 4X-Large 528.
- **SQL warehouse** : taille par défaut **X-Large** (à réduire). **Auto stop** : serverless 10 min par défaut, 5 min minimum dans l'UI, **1 min par l'API** ; pro et classic 45 min par défaut, 10 min minimum. Prévoir **1 cluster pour 10 requêtes concurrentes**. Taille = vitesse d'une requête ; max clusters = concurrence.
- **Pools** : démarrage rapide. Les instances inactives ne consomment **pas de DBU**, mais **la VM reste facturée**.
- **Predictive Optimization** : facturée sur le SKU serverless jobs (`billing_origin_product = 'PREDICTIVE_OPTIMIZATION'`, `run_as` = principal de service Databricks). Détails : fiche Pro §1.
- **Serverless jobs** : mode `STANDARD` (moins de DBU, démarrage en 4 à 6 min) contre `PERFORMANCE_OPTIMIZED`. Colonne `product_features.performance_target`.

### 8. Tables système de facturation (et compagnes)

| Table | Statut | Contenu clé | Rétention |
|---|---|---|---|
| `system.billing.usage` | GA | Usage en DBU, DSU, etc., par heure ; métadonnées | Illimitée, globale |
| `system.billing.list_prices` | GA | Historique des **prix catalogue** par SKU | Illimitée |
| `system.billing.cost` | **Beta** (preview de compte *Cost System Table*) | Coût **pré-calculé en USD** + add-ons (ESC…) ; `list_cost`, `effective_cost`, `applicable_discounts`, `charge_type` (`USAGE` / `ADD_ON`) ; jointure `related_usage_record_id = usage.record_id` | Illimitée (données depuis le 01/01/2026) |
| `system.billing.attributed_cost` | **Beta** | Part estimée de chaque **requête** dans le coût d'un SQL warehouse (`active_usage_quantity`, `active_usage_list_cost`, `granular_tags.query_tags`, `identity_metadata.executed_by`) | 395 j |
| `system.billing.account_prices` | **(à vérifier)** | Requise par le *Usage Dashboard v2.0 (Preview)*, absente de la liste officielle des tables | — |

**`system.billing.usage`** : `record_id`, `account_id`, `workspace_id`, `sku_name`, `cloud`, `usage_start_time`, `usage_end_time`, `usage_date`, `custom_tags` (map), `usage_unit`, `usage_quantity`, `record_type`, `ingestion_date`, `billing_origin_product` (`JOBS`, `DLT`, `SQL`, `ALL_PURPOSE`, `INTERACTIVE`, `MODEL_SERVING`, `PREDICTIVE_OPTIMIZATION`, `NETWORKING`, `APPS`…), `usage_type` (`COMPUTE_TIME`, `STORAGE_SPACE`, `NETWORK_BYTE`, `TOKEN`…) et les structs :
- `usage_metadata` : `cluster_id`, `job_id`, `job_run_id`, `job_name` (serverless), `warehouse_id`, `instance_pool_id`, `node_type`, `dlt_pipeline_id`, `notebook_id`, `notebook_path`, `endpoint_name`, **`usage_policy_id`** (`budget_policy_id` est **déprécié**)…
- `identity_metadata` : `run_as`, `owned_by` (warehouses et all-purpose), `created_by`.
- `product_features` : `is_serverless`, `is_photon`, `jobs_tier`, `sql_tier`, `dlt_tier`, `performance_target`, `networking.connectivity_type`…

Règles :
- Corrections = lignes `RETRACTION` (quantité négative) + `RESTATEMENT` → **toujours `SUM(usage_quantity)`**. Disponibilité en général sous 12 h.
- **`job_id` et `job_run_id` sont NULL pour les jobs lancés sur un cluster all-purpose** : seuls job compute et serverless permettent une attribution précise.
- `is_serverless` vaut NULL quand on n'a pas le choix serverless / classic.
- Les tables `billing` sont **globales** ; `lakeflow` et `compute` sont **régionales** (lancer les jointures depuis un workspace de la même région).
- Accès : account admin par défaut ; les autres utilisateurs passent par `GRANT USE CATALOG / USE SCHEMA / SELECT`. Vues filtrées `system.billing_by_principal.usage` (lignes visibles par un workspace admin, DBR 19+).
- **Limites** : `list_prices` = **prix catalogue**. Sur Azure, `system.billing.cost` affiche aussi le **list cost seulement** (`effective_cost` NULL). Aucun des deux n'inclut les **VM Azure** du classic, le DBCU, les crédits ni les taxes. La source de vérité reste la **facture Azure**.

### 9. Requêtes prêtes à l'emploi

Vue de base (catalog à adapter ; `effective_list` = prix catalogue + promotions) :
```sql
CREATE SCHEMA IF NOT EXISTS main.finops_lab;
CREATE OR REPLACE VIEW main.finops_lab.usage_priced AS
SELECT u.*,
       lp.pricing.effective_list.default                    AS unit_list_price,
       u.usage_quantity * lp.pricing.effective_list.default AS list_cost
FROM system.billing.usage u
LEFT JOIN system.billing.list_prices lp
  ON  lp.cloud = u.cloud AND lp.sku_name = u.sku_name
  AND u.usage_start_time >= lp.price_start_time
  AND (lp.price_end_time IS NULL OR u.usage_end_time <= lp.price_end_time);
```

**1. Coût par job sur 30 jours (prix catalogue), avec le nom et le coût par run**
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
Rappel : la part classic sous-estime le coût réel, puisque les VM sont facturées par Azure.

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
Pour aller plus loin : `system.billing.attributed_cost` donne le coût par requête, par utilisateur (`executed_by`) ou par query tag. Une faible part d'usage « actif » signale un auto-stop trop long.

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

**6. Tendance quotidienne avec drapeau d'anomalie** (moyenne et écart-type sur 28 jours glissants, hors jour courant incomplet)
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

**7. Jobs qui tournent sur du all-purpose** (requête officielle : `job_id` étant NULL dans `usage`, on passe par les timelines)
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
Variante sans jointure de prix (Beta) : joindre `system.billing.cost` à `system.billing.usage` (`related_usage_record_id = record_id`) et sommer `list_cost`.

### 10. Tags et attribution

| Source du tag | Arrive dans `system.billing.usage` ? | Arrive sur les ressources Azure (cost analysis) ? |
|---|---|---|
| Tags par défaut (`Vendor`, `ClusterId`, `ClusterName`, `Creator`, + `RunName`, `JobId` sur job compute ; `SqlEndpointId` sur warehouse) | — | ✔ (VM, disques) |
| Tags du workspace (portail Azure) | ✔ | ✔ (agrégés sur les VM) |
| Custom tags d'un cluster / job cluster / warehouse | ✔ | ✔, **sauf** cluster lancé depuis un **pool** : seuls les tags du workspace et du pool vont sur les VM |
| Tags d'une **serverless usage policy** | ✔ (`custom_tags`) | ✔ (dans les lignes de facturation de cost analysis) |
| **Query tags** (SQL) | ✗ → `system.billing.attributed_cost.granular_tags` | ✗ |

- **Serverless usage policies** (anciennement *serverless budget policies*, **Public Preview**) : objet de compte créé par un workspace admin (Settings → Compute → *Serverless usage policies*). Rôles **User** et **Manager**. Une seule policy assignée = appliquée automatiquement. Plusieurs = l'utilisateur choisit, sinon la 1re dans l'ordre alphabétique. S'appliquent aux notebooks, jobs, pipelines, serving endpoints et apps serverless. **Rien sur le classic**, ni rétroactif. Un pipeline déclenché par un job n'hérite pas de la policy du job.
- Conflit avec un tag par défaut : le custom tag est préfixé `x_`. Mais un tag en conflit **imposé par une compute policy** fait échouer la création.
- Limites Azure : **50 tags** par ressource ; caractères autorisés : lettres, chiffres, espace et `+ - = . _ : / @`. Un changement de tag s'applique au **redémarrage** du cluster.
- Tags **jamais rétroactifs** (ni Databricks, ni Azure) → taguer dès le départ ; la *tag inheritance* Azure ne recalcule que le mois en cours.

### 11. Compute policy : tags, auto-termination, max workers, spot avec repli

Les attributs de type limitant (`allowlist`, `range`, `regex`, `unlimited`) deviennent **obligatoires** sauf `isOptional: true`. `fixed` + `hidden` impose la valeur et masque le champ.
```json
{
  "cluster_type":                     { "type": "fixed", "value": "all-purpose" },
  "autotermination_minutes":          { "type": "range", "minValue": 10, "maxValue": 60, "defaultValue": 30 },
  "autoscale.min_workers":            { "type": "fixed", "value": 1, "hidden": true },
  "autoscale.max_workers":            { "type": "range", "maxValue": 8, "defaultValue": 4 },
  "node_type_id":                     { "type": "allowlist", "values": ["Standard_D4ds_v5", "Standard_D8ds_v5", "Standard_E8ds_v5"], "defaultValue": "Standard_D4ds_v5" },
  "driver_node_type_id":              { "type": "fixed", "value": "Standard_D4ds_v5", "hidden": true },
  "azure_attributes.availability":    { "type": "fixed", "value": "SPOT_WITH_FALLBACK_AZURE", "hidden": true },
  "azure_attributes.first_on_demand": { "type": "fixed", "value": 1, "hidden": true },
  "runtime_engine":                   { "type": "allowlist", "values": ["STANDARD", "PHOTON"], "defaultValue": "STANDARD" },
  "dbus_per_hour":                    { "type": "range", "maxValue": 20 },
  "spark_version":                    { "type": "unlimited", "defaultValue": "auto:latest-lts" },
  "instance_pool_id":                 { "type": "forbidden", "hidden": true },
  "custom_tags.team":                 { "type": "allowlist", "values": ["data-eng", "analytics", "ml"] },
  "custom_tags.cost_center":          { "type": "regex", "pattern": "^CC-[0-9]{4}$" },
  "custom_tags.env":                  { "type": "fixed", "value": "dev" }
}
```
- `first_on_demand = 1` : le 1er nœud (le **driver**) est on-demand, les workers sont en spot. `SPOT_WITH_FALLBACK_AZURE` : on-demand si le spot est indisponible (repli seulement pour des spots déjà acquis ; un spot qui échoue au démarrage n'est pas remplacé). Autres valeurs : `SPOT_AZURE`, `ON_DEMAND_AZURE`. `spot_bid_max_price` existe (sémantique de `-1` **à vérifier**).
- Pools interdits ici parce qu'ils empêchent la propagation des tags du cluster vers les VM.
- Valeurs des types de nœuds à confirmer dans `system.compute.node_types`.
- Les valeurs par défaut ne s'appliquent par l'API qu'avec `apply_policy_default_values: true`.
- Pour les jobs, utiliser une 2ᵉ policy avec `cluster_type` fixé à `job`, et pour les pipelines une policy à `dlt`.

### 12. Budgets et tableaux de bord Databricks
- **Budgets** (account console → Usage → Budgets ; account admin, ou workspace admin via Governance Hub pour ses workspaces) : filtres workspaces, type de ressource, **custom tags**. Jusqu'à **4 seuils mensuels** partagés, email et webhook (Beta). Calcul en **USD au prix catalogue** (add-ons inclus, **sans** remises ni DBCU). Délai de **24 h** possible. Max 1 000 budgets.
- **Block usage** : uniquement pour les budgets **Unity Gateway** (et Genie). Un budget « All » n'arrête jamais le compute.
- **Usage dashboards** : account console → Usage → *Setup dashboard*, version **2.0 (Preview)** (prévisions, détail par objet). Compte entier ou un seul workspace ; import dans un workspace UC. Les utilisateurs ont besoin de `SELECT` sur `system.billing.usage` et `list_prices`.
- **SQL alerts** (nouvelle version : états `OK` / `TRIGGERED` / `ERROR`, chaque alerte possède sa requête) sur les requêtes 6 ou 1 → notification ou tâche de job.

### 13. Leviers d'optimisation Databricks (doc *cost optimization best practices*)

| Levier | Règle |
|---|---|
| **Job vs all-purpose** | Tout ce qui n'est pas interactif sur **job compute** ou serverless jobs (DBU moins chers, attribution précise). Un job cluster partagé entre les tâches d'un même job |
| **Serverless** | Démarrage en secondes, arrêt rapide → charges intermittentes et BI. Pour les jobs non urgents : mode `STANDARD` |
| **SQL warehouse** | Serverless recommandé ; réduire la taille X-Large par défaut ; auto-stop court ; max clusters selon la concurrence |
| **Auto-termination** | Obligatoire sur tout compute interactif (imposée par policy). Auto stop d'un warehouse ≠ auto-termination d'un cluster |
| **Autoscaling** | Ajuste les workers par phase. Streaming : autoscaling amélioré des pipelines Lakeflow |
| **Photon** | Activé par défaut sur DBR 9.1+ ; **plus de DBU** → mesurer le **coût par run**, pas seulement la durée |
| **Spot** | Workers en spot, driver on-demand ; acceptable si la charge tolère des délais |
| **Streaming** | Fraîcheur de quelques heures suffisante → trigger `AvailableNow` planifié |
| **Delta + PO** | Tables managées UC + Predictive Optimization (fiche Pro) |
| **GPU** | Seulement pour des bibliothèques accélérées GPU ; restreindre par policy |
| **Tags + budgets + policies** | Tags dès le départ, budgets avec alertes, usage policies pour le serverless, revue mensuelle des coûts |

**Décision serverless vs classic**
| Critère | Serverless | Classic |
|---|---|---|
| Charge intermittente / interactive / BI | ✔ | |
| Charge longue, stable, à forte utilisation | | ✔ (+ spot, + engagements de VM à vérifier, + DBCU) |
| Contraintes réseau, instances spécifiques (GPU, images, capacity reservation) | selon support | ✔ |
| Zéro administration de clusters | ✔ | |

## Mind map
```mermaid
mindmap
  root((Azure et Databricks FinOps))
    Cost Management
      Scopes EA MCA
      Export FOCUS Parquet
      Budgets et anomalies
      Allocation et tag inheritance
    Engagements Azure
      Reservation en premier
      Savings plan horaire
      DBCU pour DBU seulement
      Hybrid Benefit
    Gouvernance
      Azure Policy deny modify
      Compute policies
      Usage policies serverless
      Budgets Databricks
    Durabilite
      Carbon optimization
      Donnees mensuelles J19
      EID retire mars 2027
    Tables systeme
      billing usage
      list prices
      cost Beta
      attributed cost Beta
      SUM des retractions
    Modele de cout
      Classic DBU plus VM
      Serverless tout inclus
      Warehouse taille et auto stop
      Photon plus de DBU
    Leviers
      Job compute
      Spot driver on demand
      Auto termination
      Predictive Optimization
    Outils
      FinOps hubs
      Usage dashboards
      Pricing calculator
```

## Cheat codes
- **« Classic = DBU + VM, Serverless = DBU tout compris »**.
- **« Job pour le batch, all-purpose pour l'humain »**, et un job sur all-purpose n'a **pas de `job_id`** dans `usage`.
- **« Photon : moins cher, pas juste plus vite »** : plus de DBU par heure, donc calculer le coût par run.
- **« Spot en bas, driver au chaud »** : `SPOT_WITH_FALLBACK_AZURE` + `first_on_demand = 1`.
- **« SUM, jamais COUNT »** : les retractions négatives s'annulent dans une somme.
- **« list_prices = catalogue »**, et `system.billing.cost` aussi sur Azure : ni remise, ni DBCU, ni VM.
- **« 60 jours, 36 heures, 5 alertes, subscription »** : anomalies Azure.
- **« 5 seuils, 24 h, action group sur sub/RG »** : budgets Azure. **« 4 seuils mensuels, list price »** : budgets Databricks.
- **« Manifest d'abord »** : un export partitionné se lit via `manifest.json`.
- **« FOCUS ni MG ni PAYG »** : pas d'export FOCUS au scope management group ni en MOSA.
- **« Reservation d'abord, savings plan ensuite, DBCU à part »**.
- **« DBCU = DBU seulement, achat définitif »**.
- **« 1er février 2027 »** : fin des échanges de reservations pour les services couverts par les savings plans.
- **« Pool = VM payée, 0 DBU, tags du cluster perdus sur la VM »**.
- **« Usage policy = tags du serverless »**, **« compute policy = garde-fous du classic »**.
- **« Carbone : mensuel, J+19, 12 mois »** ; EID retiré le 31/03/2027.
- **« Warehouse : X-Large par défaut, à réduire »** ; auto stop serverless 5 min (UI) / 1 min (API).

## Pièges d'examen
Ici : **pièges de transposition**. Une réponse juste sur Azure peut être fausse à l'examen FCE neutre.

**Ce qui serait une mauvaise réponse au FCE (vocabulaire ou logique propre à un fournisseur)**
- Répondre avec un nom de produit (« Azure Advisor », « cluster policy », « savings plan ») là où l'examen attend le concept : *rightsizing recommendations*, *policy-as-code / guardrail*, *commitment-based discount* (spend-based contre resource-based).
- « DBU », « DBCU », « meter » : au FCE, on parle de *pricing unit / usage unit* et de *prepaid commitment with a vendor*.
- « Actual cost » et « amortized cost » : en FOCUS, ce sont **BilledCost** et **EffectiveCost**. **ListCost** et **ContractedCost** sont d'autres colonnes.
- Les colonnes `x_...` d'un export Azure sont des **extensions du fournisseur**, pas des colonnes FOCUS standard.
- « Management group / subscription / RG » : concepts neutres = *hiérarchie de comptes* et *allocation par métadonnées* (tags, labels).
- Retenir 60 j / 36 h / 5 seuils comme des vérités générales : ce sont des **paramètres Azure**. Le concept FCE : seuils, prévision, détection d'anomalie, délai de disponibilité des données.
- « Hybrid Benefit » → concept neutre : *license optimization / BYOL*.
- « Le budget ne coupe rien » vaut pour Azure et pour le compute Databricks. Le concept neutre : un budget **alerte**, une **automatisation** agit (action group, webhook). Et certains services bloquent bien (budget Unity Gateway / Genie).
- Prendre le coût catalogue de `system.billing.usage` pour le coût complet : au FCE, le **coût complet** = plateforme + infrastructure + remises + amortissement des engagements.

**Faits Azure / Databricks faciles à rater**
- Alertes d'anomalie Azure : **scope subscription uniquement**.
- Export FOCUS impossible au scope MG et en pay-as-you-go (MOSA).
- Cost allocation rules : EA / MCA seulement, achats exclus, **aucun effet sur la facture**.
- Tag inheritance (Cost Management) ≠ Azure Policy `modify` : la première ne tague pas la ressource.
- Un job planifié sur un cluster all-purpose : plus cher, **et** non attribuable (`job_id` NULL).
- Pool + custom tags du cluster : les tags ne vont pas sur les VM.
- Serverless usage policies : pas de tags sur le classic, pas de rétroactivité.
- `budget_policy_id` est déprécié : utiliser `usage_policy_id`.
- DBCU : non remboursable, non échangeable, sans effet sur les VM.
- Spot sur le driver = risque de perdre tout le job à la première éviction.
- Advisor ignore les reservations existantes : un resize de série peut **augmenter** le coût.

## Lab guidé
**Durée** : 90 min. **Coût** : quelques euros (stockage, warehouse serverless 2X-Small à 4 DBU/h avec auto-stop court, petit job serverless).

**Prérequis** : subscription **EA ou MCA** (FOCUS n'existe pas en pay-as-you-go ; sinon faire la partie A avec *Cost and usage details (amortized)*). Workspace Azure Databricks **Premium** avec Unity Catalog. Être **account admin** (tables système, budgets) et workspace admin (policies). Les tables système doivent être activées.

### A. Export FOCUS vers le stockage (15 min)
1. Créer un compte de stockage (Standard LRS, *hierarchical namespace* activé) et un conteneur `finops`.
2. Portail → **Cost Management** → scope = ta subscription (ou ton billing profile MCA) → **Exports** → **+ Create** → *Create your own export* → **+ Add export** :
   - Type of data : **Cost and usage details (FOCUS)** ; dataset version : la plus récente proposée (1.2-preview).
   - Frequency : **Daily export of month-to-date costs**.
3. Destination : ton compte, conteneur `finops`, répertoire `focus` ; Format **Parquet**, Compression **Snappy**. Partitionnement et overwrite sont déjà actifs.
4. **Review + create**, puis sur l'export : **Run now**. Ensuite *Export selected dates* pour le mois précédent.
5. 👉 **Attendu** (jusqu'à 24 h) : `focus/<export>/[YYYYMMDD-YYYYMMDD]/<RunID>/part_*.parquet` + `manifest.json` (`blobCount`, `dataRowCount`). Dans les données : les lignes Azure Databricks (DBU) d'un côté, les VM du managed RG de l'autre.

### B. Budget et alerte d'anomalie Azure (10 min)
6. Subscription → **Budgets** → **Add** : mensuel, montant = environ 120 % du dernier mois. Alertes : *Actual* 80 %, *Forecasted* 100 %. Action group avec ton email.
7. Cost Management → **Cost alerts** → **+ Add** → Alert type **Anomaly** → ton email.
8. 👉 **Attendu** : le budget apparaît dans cost analysis. L'insight d'anomalie (smart view Resources) montre les dates évaluées, ou *No anomalies detected*.

### C. Préparer Databricks (5 min)
9. Créer un **SQL warehouse serverless 2X-Small**, Scaling 1-1, Auto stop **5 min** (1 min possible par l'API), tag `team = finops-lab`.
10. Exécuter la création de la vue `main.finops_lab.usage_priced` (§9) et vérifier les accès : `SELECT COUNT(*) FROM system.billing.usage WHERE usage_date >= current_date() - 7`.

### D. Requêtes sur les tables système (20 min)
11. Lancer les requêtes **1 à 7** du §9.
12. 👉 **Attendu** :
   - Requête 2 : une ligne `(non taggé)`, ton premier chiffre de **dette d'allocation**.
   - Requête 3 : `PREDICTIVE_OPTIMIZATION` ou `SQL` côté serverless, même si tu n'as lancé aucun job.
   - Requête 7 : la liste des jobs à migrer vers job compute ou serverless.
   - `SELECT DISTINCT sku_name FROM system.billing.list_prices WHERE cloud = 'AZURE'` : les vrais noms de SKU.
13. Comparer le total du mois de la requête 2 au montant « Azure Databricks » de cost analysis. 👉 **Attendu** : écart dû aux remises, au DBCU et aux VM, qui ne sont que dans Azure.

### E. Compute policy (10 min)
14. Workspace → **Compute** → **Policies** → **Create policy** → *Edit definition as JSON* → coller le JSON du §11 (adapter les types de nœuds) → nom `finops-lab-small`.
15. Créer un compute avec cette policy **sans** choisir `team`. 👉 **Attendu** : création refusée tant que `team` et `cost_center` sont invalides. Le champ spot est masqué. L'auto-termination est bornée de 10 à 60 min.
16. Optionnel : démarrer 10 min avec `team = data-eng`, puis l'arrêter. Le lendemain : `custom_tags['team']` dans `usage` et le tag sur la VM dans cost analysis (group by tag).

### F. Serverless usage policy (5 min)
17. Settings → **Compute** → *Serverless usage policies* → **Manage** → **Create** : nom `finops-lab`, tag `team = finops-lab`. Onglet Permissions : t'ajouter en **User**.
18. Ouvrir un notebook serverless, choisir la policy (compute → More… ou panneau Environment), exécuter `spark.range(10_000_000).count()`.
19. 👉 **Attendu** (sous environ 12 h) : lignes `INTERACTIVE` avec `custom_tags['team'] = 'finops-lab'` et `usage_metadata.usage_policy_id` renseigné.

### G. Dashboard AI/BI ou alerte SQL (15 min)
20. **Dashboard** : New → Dashboard. Datasets = requêtes 2, 3 et 6. Widgets : barres (coût par équipe), camembert (serverless / classic), courbe (coût quotidien coloré par `flag`). Publier.
21. **Alerte** : SQL → **Alerts** → Create. Requête = la 6 filtrée sur `usage_date = current_date() - 1`. Condition : `flag` = `ANOMALY`. Planification quotidienne vers **12:00 UTC** (latence d'environ 12 h des données). Notification par email.
22. Optionnel : account console → Usage → **Setup dashboard** (v2.0 Preview, scope workspace) et comparer au tien.

### H. Métrique unitaire : coût par run (5 min, résultat le lendemain)
23. Créer un job serverless (une tâche notebook avec la cellule de l'étape 18, tag ou policy `finops-lab`), le lancer 3 fois, et faire échouer un run (`raise Exception()`).
24. Le lendemain, requête 8. 👉 **Attendu** : `ok_runs = 3`, `cost_per_successful_run` en dollars (catalogue) et `wasted_cost` > 0 pour le run en échec. Le KPI se lit : « coût par exécution réussie », à suivre par semaine.

### I. Nettoyage (5 min)
25. Supprimer : le job, le warehouse (ou le laisser arrêté), la compute policy, la serverless usage policy, le dashboard et l'alerte, `DROP SCHEMA main.finops_lab CASCADE`.
26. Azure : supprimer l'export (sinon il continue chaque jour), le budget, la règle d'anomalie, le conteneur, et le compte de stockage si tu ne le gardes pas pour FinOps hubs.

## Questions d'entraînement

**Q1.** *(FCE topic: Data / allocation)* A data platform bills its own usage units through usage tables, while the virtual machines that run classic clusters appear on the cloud invoice in a separate, provider-managed resource group. Leadership asks for the full cost of each data pipeline. What should the FinOps engineer do?
- A. Report the platform usage units multiplied by list price; the VM costs are negligible
- B. Combine platform usage data and cloud infrastructure cost data into one normalized dataset, link them through shared metadata such as pipeline or cluster tags, and apply discounts and commitments
- C. Split the VM costs evenly across all pipelines at month end
- D. Ask each team to estimate its share of the infrastructure costs
<details><summary>Réponse</summary>

**B.** Sur Databricks classic, le coût complet d'un pipeline = DBU (tables système) + VM, disques et réseau (facture Azure). Le lien se fait par les tags propagés (`JobId`, `ClusterId`, custom tags), dans un modèle normalisé (FOCUS), avec les remises et l'amortissement des engagements.
- A : le prix catalogue des seules DBU sous-estime le coût (VM absentes, remises ignorées).
- C : une répartition égale ignore la consommation réelle, alors que les tags permettent une allocation directe.
- D : une estimation déclarative n'est pas pilotée par la donnée.
</details>

**Q2.** *(FCE topic: Optimizations / rate)* A team runs a steady 24/7 batch workload on a data platform. It pays both platform usage units and the underlying VMs. Usage analysis shows oversized clusters running on interactive compute. Finance wants a commitment purchased this week. What is the best sequence?
- A. Buy a 3-year commitment sized to current peak usage for both units and VMs
- B. Move all workers and drivers to spot capacity, then buy commitments for the remainder
- C. First optimize usage (job compute, right-sizing, autoscaling), then cover the stable baseline with a platform-unit commitment and an infrastructure commitment sized to that baseline
- D. Buy a commitment only for the VMs, because platform units cannot be committed
<details><summary>Réponse</summary>

**C.** On optimise l'usage **avant** de s'engager, puis on couvre la **base stable**. Sur Azure : DBCU pour les DBU, reservation ou savings plan pour les VM (applicabilité aux VM Databricks à vérifier).
- A : s'engager sur le pic d'un parc surdimensionné fige le gaspillage. Un DBCU n'est ni remboursable ni échangeable.
- B : un driver en spot fait échouer le job à la première éviction. Le spot vise les charges tolérantes, pas le driver.
- D : les unités de plateforme s'engagent aussi (pré-achat DBCU).
</details>

**Q3.** *(FCE topic: FOCUS)* A team consumes credits that were prepaid at the start of the year to a data platform vendor. In the cost data, daily usage rows for that platform show a billed amount of 0. Product owners want to see what their workloads really consume each month. Which FOCUS column should the showback report use?
- A. BilledCost
- B. EffectiveCost
- C. ListCost
- D. ContractedCost
<details><summary>Réponse</summary>

**B.** EffectiveCost amortit les achats anticipés sur l'usage qu'ils couvrent. C'est la vue « coût réellement consommé ». Sur Azure, le DBCU met la charge à 0 dans l'actual, alors que l'amortized / EffectiveCost la répartit.
- A : BilledCost reflète la facture. L'achat y apparaît en une fois et l'usage couvert à 0.
- C : ListCost = prix public, sans remise ni engagement.
- D : ContractedCost applique le tarif négocié mais pas l'amortissement de l'engagement.
</details>

**Q4.** *(FCE topic: The Iron Triangle)* Engineers enable a vectorized query engine on a nightly job. Runtime drops by 40%, but the platform charges twice as many usage units per hour with the engine on. The job has no business deadline issue. What is the correct conclusion?
- A. Keep the engine on; faster always means cheaper
- B. The job now costs about 20% more per run; keep the engine only if the speed creates business value, and decide on cost per run
- C. The cost is unchanged, because time and rate cancel out
- D. Disable autoscaling to compensate
<details><summary>Réponse</summary>

**B.** Coût = taux × durée = 2 × 0,6 = **1,2**, soit +20 % par run. C'est le triangle coût / vitesse / qualité. Photon augmente les DBU par heure : il ne vaut que s'il réduit le coût par run, ou si la vitesse a de la valeur (SLA, fraîcheur).
- A : « plus rapide » ne veut pas dire « moins cher » quand le tarif horaire augmente.
- C : 2 × 0,6 ≠ 1.
- D : sans rapport. L'autoscaling ajuste le nombre de nœuds, pas le tarif du moteur.
</details>

**Q5.** *(FCE topic: Automation)* Interactive development clusters regularly stay up all weekend, and many have no owner tag. The organization wants a control that prevents the problem rather than reports it. What fits best?
- A. A monthly cost report per team
- B. A budget alert at 80% of the monthly amount
- C. Policy-as-code applied at resource creation that enforces an idle auto-shutdown limit and mandatory owner and cost center tags
- D. A weekly manual review of running clusters
<details><summary>Réponse</summary>

**C.** C'est un garde-fou **préventif** et automatisé : sur Databricks, une compute policy (`autotermination_minutes` borné, `custom_tags.*` obligatoires) ; sur Azure, une Azure Policy `deny` ou `modify`.
- A : un rapport est **détectif** et arrive après la dépense.
- B : un budget alerte mais ne stoppe rien, et trop tard.
- D : manuel, coûteux et faillible.
</details>

**Q6.** *(FCE topic: Data-Driven Decision Making)* Data volume processed by the platform tripled this year, and total platform cost rose by 80%. The CFO asks whether engineering became more or less efficient. Which metric answers best?
- A. Total monthly platform cost
- B. Commitment coverage percentage
- C. Cost per unit of business output, such as cost per successful pipeline run or per TB processed, tracked over time
- D. Number of clusters running
<details><summary>Réponse</summary>

**C.** Une métrique unitaire normalise le coût par la valeur produite. Ici : +80 % de coût pour ×3 de volume, soit un coût par To d'environ 0,6× : plus efficace. Sur Databricks : requête 8 (coût par run réussi) ou coût par To traité.
- A : le coût total augmente avec l'activité, sans rien dire de l'efficacité.
- B : la couverture mesure l'optimisation du tarif, pas l'efficacité de l'usage.
- D : compter les ressources ne relie pas le coût à la valeur.
</details>

**Q7.** *(Azure)* You must deliver FOCUS-formatted cost data for 40 subscriptions grouped under a management group, on an Enterprise Agreement. What should you configure?
- A. A Cost and usage details (FOCUS) export at the management group scope
- B. A Cost and usage details (FOCUS) export at the EA billing account (enrollment) scope, or one export per subscription
- C. An amortized cost export at the management group scope, then rename the columns to FOCUS
- D. A tag inheritance rule, which produces FOCUS files automatically
<details><summary>Réponse</summary>

**B.** Le dataset FOCUS n'est **pas supporté au scope management group**. Il l'est aux scopes enrollment, department, enrollment account, subscription et RG.
- A : scope non supporté pour FOCUS.
- C : au scope MG, les exports ne gèrent que le type usage, sans amortized ; renommer les colonnes ne produit pas un vrai FOCUS.
- D : la tag inheritance enrichit les lignes de coût, elle ne produit aucun export.
</details>

**Q8.** *(Databricks)* Analysts use serverless notebooks and serverless jobs. The `team` custom tag is enforced through compute policies, yet serverless usage in `system.billing.usage` has no `team` tag. What should the admin do?
- A. Add `custom_tags.team` as a fixed value in every compute policy
- B. Create serverless usage policies containing the `team` tag, grant users the User role, and set the policy on existing jobs and notebooks
- C. Enable tag inheritance in Azure Cost Management
- D. Rerun the past jobs so that the tags are written retroactively
<details><summary>Réponse</summary>

**B.** Les compute policies ne gouvernent que le compute classic. Le serverless s'attribue avec les **serverless usage policies** (Public Preview), dont les tags arrivent dans `custom_tags` et dans les lignes de facturation Azure. Les assets existants doivent être mis à jour à la main.
- A : sans effet sur le serverless.
- C : la tag inheritance Azure porte sur les tags de subscription / RG des lignes Azure, pas sur les tags Databricks dans `system.billing.usage`.
- D : les tags ne sont jamais rétroactifs ; relancer double la dépense.
</details>

**Q9.** *(Databricks)* A FinOps engineer queries `system.billing.usage` for rows where `usage_metadata.job_id IS NOT NULL AND sku_name LIKE '%ALL_PURPOSE%'` to find production jobs running on all-purpose clusters. The query returns nothing, but such jobs exist. Why, and what works?
- A. The SKU name is wrong; use `LIKE '%INTERACTIVE%'`
- B. `job_id` is not populated for jobs on all-purpose compute; explode `compute_ids` from `system.lakeflow.job_task_run_timeline` and join `system.compute.clusters` where `cluster_source` is `UI` or `API`
- C. Billing records for all-purpose compute are only in the Azure invoice
- D. The retention of the usage table is 30 days
<details><summary>Réponse</summary>

**B.** Dans `usage`, `job_id` et `job_run_id` ne sont renseignés que pour job compute et serverless. Les tâches d'un job gardent les IDs de compute dans `job_task_run_timeline.compute_ids`. Un cluster créé par l'UI ou l'API est un all-purpose. C'est la requête officielle (§9, n° 7).
- A : `INTERACTIVE` est un `billing_origin_product` du serverless interactif, pas un filtre pour l'all-purpose classic.
- C : les DBU all-purpose sont bien dans `usage` (`billing_origin_product = 'ALL_PURPOSE'`), simplement sans `job_id`.
- D : `system.billing.usage` a une rétention illimitée.
</details>

**Q10.** *(Azure + Databricks)* A team plans to buy a 3-year Azure Databricks pre-purchase sized to 100% of last year's DBU consumption, expecting it to also cover the cluster VMs and to be able to exchange it if they migrate workloads to serverless. What is correct?
- A. The plan covers DBUs and VMs, and can be exchanged within 12 months
- B. The plan covers DBUs only (all workloads and tiers, serverless included), and it cannot be cancelled or exchanged; size it to the expected stable baseline after optimization
- C. The plan covers VMs only; DBUs need a savings plan
- D. The plan expires hourly like a VM reservation, so it should be sized to the minimum hourly usage
<details><summary>Réponse</summary>

**B.** Le DBCU est un pool de DBU prépayées, décompté au ratio du prix catalogue de chaque workload et tier. Il ne couvre ni compute, ni stockage, ni réseau, et **« all purchases are final »**. Comme il couvre tous les tiers, passer au serverless reste couvert, mais il faut le dimensionner sur la base stable **après** optimisation.
- A : les VM ne sont pas couvertes, et aucun échange n'est possible.
- C : c'est l'inverse. Les savings plans ne couvrent pas les DBU.
- D : contrairement aux VM, les DBCU n'expirent pas à l'heure ; ils restent utilisables pendant toute la durée.
</details>

## Auto-test
1. Pourquoi le coût d'un job classic calculé avec `system.billing.usage` × `list_prices` est-il sous-estimé, ou en tout cas différent de la facture ?
<details><summary>Réponse</summary>Il ne compte que les DBU au prix catalogue. Les VM, disques et réseau Azure sont facturés à part, et les remises négociées, le DBCU et les crédits ne sont pas pris en compte. Même `system.billing.cost` (Beta) n'affiche que le list cost sur Azure.</details>

2. Quel champ indique si une ligne d'usage est serverless, et quand vaut-il NULL ?
<details><summary>Réponse</summary><code>product_features.is_serverless</code>. Il vaut NULL quand le produit n'offre pas le choix entre serverless et classic. Alternative : <code>sku_name LIKE '%SERVERLESS%'</code>.</details>

3. Un notebook d'exploration reste allumé tout le week-end. Quel contrôle préventif ?
<details><summary>Réponse</summary>Une compute policy avec <code>autotermination_minutes</code> borné (par exemple <code>range</code> de 10 à 60, ou <code>fixed</code> + <code>hidden</code>), associée à des custom tags obligatoires. Sur du serverless, le problème ne se pose pas de la même façon : l'arrêt est automatique.</details>

4. Quel dataset d'export Azure combine coûts réels et amortis dans un format multi-cloud, et où ne peut-on pas le créer ?
<details><summary>Réponse</summary><b>Cost and usage details (FOCUS)</b> (version 1.2-preview la plus récente). Impossible au scope management group et pour les abonnements MOSA (pay-as-you-go).</details>

5. Un pipeline streaming tourne 24/7 alors que le métier lit les données une fois par jour. Levier ?
<details><summary>Réponse</summary>Passer à un trigger <code>AvailableNow</code> planifié (batch incrémental) sur job compute ou serverless jobs (mode <code>STANDARD</code> si le délai de démarrage est acceptable), et arrêter le cluster permanent.</details>

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/ — liste des tables système, statuts, rétention, accès
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/billing — schéma de `system.billing.usage`, `usage_policy_id`, `budget_policy_id` déprécié, `job_id` absent sur all-purpose
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/pricing — `system.billing.list_prices`
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/cost — `system.billing.cost` (Beta), list cost seulement sur Azure
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/attributed-cost — `system.billing.attributed_cost` (Beta)
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/jobs-cost — requêtes officielles de coût des jobs
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/jobs — `compute_ids`, jobs sur all-purpose
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/serverless-billing — suivi du coût serverless, alertes
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/warehouses — `system.compute.warehouses`
- https://learn.microsoft.com/en-us/azure/databricks/admin/usage/budget-policies — serverless usage policies
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/budgets — budgets Databricks
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/usage — usage dashboards (v2.0 Preview, `account_prices`)
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/usage-detail-tags — tags par défaut, propagation, pools, limites
- https://learn.microsoft.com/en-us/azure/databricks/admin/clusters/policy-definition — attributs et types des compute policies
- https://learn.microsoft.com/en-us/azure/databricks/compute/configure — spot, Photon par défaut, autoscaling, auto-termination
- https://learn.microsoft.com/en-us/azure/databricks/compute/sql-warehouse/create — taille par défaut, auto stop
- https://learn.microsoft.com/en-us/azure/databricks/resources/pricing — SKU serverless, DBU/h des warehouses, multiplicateurs
- https://learn.microsoft.com/en-us/azure/databricks/lakehouse-architecture/cost-optimization/best-practices — bonnes pratiques de coût
- https://learn.microsoft.com/en-us/azure/databricks/sql/user/alerts/ — SQL alerts
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-improved-exports — exports, FOCUS, partitionnement, historique
- https://learn.microsoft.com/en-us/azure/cost-management-billing/dataset-schema/schema-index — version FOCUS 1.2-preview, datasets 2026-10-01
- https://learn.microsoft.com/en-us/azure/cost-management-billing/understand/analyze-unexpected-charges — détection d'anomalies et alertes
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/allocate-costs — cost allocation rules
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/enable-tag-inheritance — tag inheritance
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets — budgets Azure
- https://learn.microsoft.com/en-us/azure/advisor/advisor-cost-recommendations — règles de rightsizing d'Advisor
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/exchange-and-refund-azure-reservations — échanges (1er février 2027) et remboursements
- https://learn.microsoft.com/en-us/azure/cost-management-billing/savings-plan/savings-plan-compute-overview — savings plans compute et databases
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepay-databricks-reserved-capacity — pré-achat DBCU
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/reservation-discount-databricks — application de la remise DBCU
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-policies — Azure Policy intégrées pour les tags
- https://learn.microsoft.com/en-us/azure/carbon-optimization/overview — Carbon optimization, retrait de l'EID
- https://learn.microsoft.com/en-us/cloud-computing/finops/toolkit/finops-toolkit-overview — composants du FinOps toolkit
- https://learn.microsoft.com/en-us/cloud-computing/finops/toolkit/hubs/finops-hubs-overview — FinOps hubs
- https://learn.microsoft.com/en-us/azure/well-architected/service-guides/azure-databricks — WAF Azure Databricks (DBCU)
- https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/provisioned-throughput — provisioned throughput (PTU/heure, reservations 1 mois ou 1 an, spillover)
