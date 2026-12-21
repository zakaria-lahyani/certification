# Coûts — Databricks DE Associate
> Fiche détaillée du sujet « Coûts » de la mind map de [01 — Platform](../01-platform.md). Section(s) du guide officiel : Section 1 « Databricks Intelligence Platform » (6 %), objectif « offres de compute : caractéristiques, limites, **modèle de coût**, quel choix pour quel cas ».

## L'essentiel en 5 lignes
- **Principe** : on paie le calcul en DBU à la seconde ; en classique on paie en plus les VMs au cloud, en serverless non.
- Le **prix d'un DBU dépend du SKU** (type de compute, plan, cloud, région) ; ordre à retenir : Jobs < SQL < Interactive.
- **Classique** = 2 factures (DBU + VMs) ; **serverless** = 1 facture, DBU plus cher mais infra incluse, sans idle ni démarrage payés.
- Un compute **allumé et inactif coûte** : auto-termination (all-purpose), auto stop (SQL warehouse), job compute détruit en fin de run.
- Suivi : `system.billing.usage`, `list_prices`, tags, usage policies, budgets ; le **stockage** reste facturé à part par le cloud.

## Le DBU, facturé à la seconde
- **Définition** (page pricing) : « unité normalisée de puissance de traitement » utilisée pour mesurer et facturer.
- **Pay-as-you-go**, sans engagement initial, **granularité à la seconde** (engagements / remises possibles par contrat, hors programme).
- **Coût d'un workload ≈ DBU consommés × prix du DBU du SKU** (+ VMs en classique).
- Les DBU consommés par heure dépendent du **type et du nombre d'instances** (et de Photon) ; le **prix** par DBU dépend du **produit** :

| Produit (prix catalogue « à partir de », US, indicatif) | $/DBU |
|---|---|
| **Jobs** (Lakeflow Jobs, data engineering) | ~0,15 |
| **SQL** (data warehousing, classic et serverless) | ~0,22 |
| **Interactive** (all-purpose, data science) | ~0,40 |

> Ces montants varient selon le cloud, le plan (Premium / Enterprise), la région et le type exact (pro, serverless…) : retenir l'**ordre** Jobs < SQL < Interactive, pas les chiffres.
- **Photon** sur le classique : les instances consomment des DBU à un **taux différent** (plus élevé) ; la durée plus courte compense souvent.
- Exemples de **SKU** visibles dans `sku_name` : `STANDARD_ALL_PURPOSE_COMPUTE` (exemple de la doc), `JOBS_SERVERLESS_COMPUTE`, SKUs contenant `SERVERLESS`… (la liste exacte dépend du cloud et du plan).

## Compute classique : DBU plus VMs

| Poste | Qui facture | Remarque |
|---|---|---|
| DBU du compute | Databricks (sur Azure : facture Microsoft unique) | Selon le SKU (all-purpose, jobs, SQL pro/classic, pipelines) |
| **VMs** (driver + workers), disques (EBS…), IP | **Fournisseur cloud** | Ton compte cloud |
| Réseau (NAT, transfert inter-zones/régions) | Fournisseur cloud | |
| Stockage objet (tables, volumes, workspace storage) | Fournisseur cloud | Toujours, quel que soit le compute |

- Les **instances idle d'un pool** : **pas de DBU**, mais **VMs facturées** par le cloud.
- **Spot** (classique) : VMs moins chères mais révocables ; le driver reste on-demand.
- **Démarrage** : pendant les minutes de démarrage d'un cluster classique, les VMs tournent déjà dans ton compte cloud.

## Serverless : l'infrastructure incluse dans le DBU
- Le compute tourne dans le **compte Databricks** : **pas de facture VM** dans ton compte cloud ; le prix du DBU serverless **inclut** les ressources de calcul.
- Avantages coût : démarrage en secondes (pas de minutes payées à attendre), **scale-to-zero** / pas d'idle, pas de surdimensionnement manuel.
- **Serverless jobs** : mode **standard** = **moins de DBU** (démarrage 4–6 min) ; **performance-optimized** = plus cher, démarrage rapide.
- Produits facturés au **SKU serverless jobs** même sans job explicite : **Predictive Optimization**, **Lakeflow Connect** (connecteurs managés), **data quality monitoring**.
- **Default storage** (workspaces serverless) : facturé par Databricks (`billing_origin_product = 'DEFAULT_STORAGE'`).
- Les system tables se lisent gratuitement (on paie le compute de la requête) ; rétention au-delà de 395 jours facturée en **DSU** (stockage Databricks).

### Exemple de raisonnement (chiffres fictifs)
Un job classique de 30 min sur 1 driver + 4 workers consommant au total 10 DBU/h, prix Jobs 0,15 $/DBU, VMs à 0,50 $/h chacune :
- DBU : 10 DBU/h × 0,5 h × 0,15 $ = **0,75 $** (Databricks) ;
- VMs : 5 × 0,50 $ × 0,5 h = **1,25 $** (cloud) + minutes de démarrage ;
- Sur un **all-purpose** (prix interactive ~0,40 $/DBU) laissé allumé 2 h de plus en idle : prix par DBU ≈ × 2,7, plus 2 h de DBU et de VMs payées pour rien.
- En **serverless**, une seule ligne DBU (tarif plus élevé), sans VMs ni idle.

## Auto stop et auto-termination contre l'idle

| Compute | Mécanisme | Valeurs |
|---|---|---|
| **All-purpose** | **Auto-termination** après N min d'inactivité | 10 à 43 200 min, désactivable (à éviter) |
| **SQL warehouse serverless** | **Auto stop** | Défaut 10 min, min 5 min (UI) / 1 min (API) |
| **SQL warehouse pro / classic** | **Auto stop** | Défaut 45 min, min 10 min |
| **Job compute** | Terminé **à la fin du run** | Pas d'idle entre runs |
| **Serverless notebooks** | Géré par Databricks ; **timeout d'exécution** 2,5 h par défaut | Réglable par l'admin / `spark.databricks.execution.timeout` |
| **Serverless jobs** | Géré par Databricks | Run max 7 jours |
| **Pools** | Instances idle (pas de DBU, VMs payées) | *Idle instance auto termination* au-delà du *minimum idle* (les instances du minimum ne sont jamais terminées) |

- Un **all-purpose sans auto-termination** ou un **warehouse sans auto stop** facture en continu (DBU + VMs pour le classique).
- Ne pas confondre avec le **timeout d'une tâche** de job (durée max d'exécution) ou le `statement_timeout` d'un warehouse.

## Leviers d'optimisation des coûts

| Levier | Effet |
|---|---|
| **Job compute** (ou serverless jobs) au lieu d'all-purpose pour la prod | Tarif DBU plus bas, pas d'idle |
| **Serverless jobs mode standard** | Moins de DBU quand le SLA le permet |
| **Auto-termination / auto stop courts** | Supprime l'idle |
| **Autoscaling** (min bas) | Ne paie que la capacité utilisée |
| **SQL warehouse** : bien régler **taille** (latence) et **max clusters** (concurrence) | Évite le surdimensionnement |
| **Compute policies** | Limitent types/tailles d'instances, imposent auto-termination et tags |
| **Tags** sur compute + **serverless usage policies** | Attribution des coûts par équipe / projet |
| **Budgets** (account console / Governance Hub) | **Alertes** (e-mail, webhook) sur les dépenses par compte, workspace, tag ; ne coupent pas le compute (blocage possible seulement pour les budgets Unity Gateway) |
| **Serverless autoscaling limits** (Beta) | Plafonnent l'autoscaling des executors d'un job/pipeline (pas un plafond de coût total) |
| **Photon** | Plus cher par DBU mais souvent moins de DBU total sur les grosses requêtes SQL |
| **Spot** (classique, workers) | VMs moins chères |
| **Predictive Optimization / OPTIMIZE / VACUUM** | Moins de fichiers lus, moins de stockage |
| **Liquid clustering, data skipping** | Moins de données scannées |

## Suivre les coûts avec les system tables (approfondissement)
### `system.billing.usage` (globale, rétention indéfinie)

| Colonne | Contenu |
|---|---|
| `usage_date`, `usage_start_time`, `usage_end_time` | Période (UTC) |
| `workspace_id`, `account_id`, `cloud` | Périmètre |
| `sku_name` | SKU facturé |
| `usage_quantity`, `usage_unit` | Quantité (ex. DBU) |
| `billing_origin_product` | Produit : `JOBS`, `INTERACTIVE`, `ALL_PURPOSE`, `SQL`, `DLT`, `PREDICTIVE_OPTIMIZATION`, `LAKEFLOW_CONNECT`, `DEFAULT_STORAGE`, `MODEL_SERVING`… |
| `usage_metadata` | IDs : `cluster_id`, `warehouse_id`, `job_id`, `job_run_id`, `notebook_id`, `dlt_pipeline_id`… |
| `identity_metadata` | `run_as`, `owned_by`, `created_by` |
| `custom_tags` | Tags (compute, usage policies) |
| `product_features` | Ex. `is_serverless`, `performance_target` (`PERFORMANCE_OPTIMIZED` / `STANDARD`), Photon… |
| `record_type` | `ORIGINAL`, `RETRACTION`, `RESTATEMENT` (corrections) |
| `usage_type` | `COMPUTE_TIME`, `STORAGE_SPACE`, `NETWORK_BYTE`… |

- Records `ORIGINAL` disponibles en général sous **12 h** ; les corrections arrivent en `RETRACTION` (quantité négative) + `RESTATEMENT` → toujours **sommer** `usage_quantity`.
- `budget_policy_id` est **déprécié** → `usage_policy_id`.
- Accès : account admins ; vue filtrée `system.billing_by_principal.usage` pour les autres (DBR 19+).

### `system.billing.list_prices`
- Colonnes : `price_start_time`, `price_end_time`, `sku_name`, `cloud`, `currency_code`, `usage_unit`, `pricing`.
- `pricing` est une struct : **`default`** = prix catalogue unique pour les estimations (utilisé par les exemples officiels), `promotional` = prix promotionnel temporaire, `effective_list` = prix catalogue effectif, promotions comprises.
- `system.billing.cost` (Beta) fournit directement des coûts pré-calculés.

```sql
-- DBU par produit sur 30 jours
SELECT billing_origin_product, sku_name, sum(usage_quantity) AS dbu
FROM system.billing.usage
WHERE usage_date >= current_date() - 30 AND usage_unit = 'DBU'
GROUP BY ALL ORDER BY dbu DESC;

-- Coût catalogue estimé (jointure sur la période de validité du prix)
SELECT u.usage_date, u.billing_origin_product,
       sum(u.usage_quantity * p.pricing.default) AS list_cost_usd
FROM system.billing.usage u
JOIN system.billing.list_prices p
  ON u.sku_name = p.sku_name AND u.cloud = p.cloud
 AND u.usage_end_time >= p.price_start_time
 AND (p.price_end_time IS NULL OR u.usage_end_time < p.price_end_time)
WHERE u.usage_date >= current_date() - 30
GROUP BY ALL ORDER BY u.usage_date DESC;

-- Serverless : DBU par job et par mode de performance
SELECT usage_metadata.job_id, product_features.performance_target, sum(usage_quantity) AS dbu
FROM system.billing.usage
WHERE product_features.is_serverless AND billing_origin_product = 'JOBS'
  AND usage_date >= current_date() - 30
GROUP BY ALL ORDER BY dbu DESC;

-- Coûts par équipe via un tag
SELECT custom_tags['team'] AS team, sum(usage_quantity) AS dbu
FROM system.billing.usage
WHERE usage_date >= current_date() - 30
GROUP BY ALL;
```
> Les requêtes d'exemple de la doc (alertes de dépense serverless) utilisent `pricing.default`. Pour des coûts déjà calculés sans jointure : `system.billing.cost` (Beta).

### Autres outils
- **Usage dashboards** (cost management AI/BI) importables par un account admin dans un workspace UC.
- **Governance Hub → Cost** (Beta) : vue consolidée des dépenses.
- `system.compute.clusters`, `system.compute.warehouses`, `system.lakeflow.job_run_timeline` : relier la consommation aux objets.

## Tableaux de comparaison et de décision
### Qui facture quoi ?

| Élément | Classique | Serverless |
|---|---|---|
| DBU | Databricks | Databricks (tarif incluant l'infra) |
| VMs, disques | Fournisseur cloud | Inclus dans le DBU |
| Idle | Payé (DBU + VM) jusqu'à auto-termination/auto stop | Minimal (scale-to-zero) |
| Démarrage | Minutes payées en VM | Secondes |
| Stockage des données | Fournisseur cloud | Fournisseur cloud (ou default storage Databricks) |

### Scénario → option la moins chère adaptée

| Scénario | Option |
|---|---|
| Batch nocturne, 20 min, fenêtre de 5 h | Serverless jobs **mode standard** |
| Batch avec SLA serré | Serverless jobs performance-optimized |
| Batch exigeant init script / instance précise | **Job compute** classique (pas all-purpose) |
| Analystes SQL de 9 h à 18 h | Warehouse serverless + auto stop court + max clusters adapté |
| Cluster de dev oublié allumé le week-end | Auto-termination (policy qui l'impose) |
| Démarrages classiques trop lents | Pools (VMs idle payées) ou mieux **serverless** |
| Refacturer les coûts par équipe | Tags + usage policies + `system.billing.usage.custom_tags` |

## Pièges d'examen
- « Le serverless génère aussi une facture VM chez le cloud » → non, le DBU inclut l'infra.
- « Le classique est facturé uniquement en DBU » → non, DBU **+** VMs.
- « Photon change qui facture » → non, il change le **taux de DBU**.
- « Les pools facturent des DBU pour les instances idle » → l'inverse : pas de DBU, mais VMs facturées.
- « Un warehouse arrêté coûte » → non ; c'est l'**idle allumé** qui coûte (auto stop).
- « Faire tourner la prod sur un all-purpose est plus économique (réutilisation) » → non, tarif interactif plus élevé + idle.
- « Budget = plafond qui coupe le compute » → les budgets envoient des **alertes** (seuls les budgets Unity Gateway peuvent bloquer) ; ce sont les **compute policies** qui limitent les configurations.
- « Le stockage est inclus dans le DBU » → non, facturé à part.
- Confondre **auto stop** (warehouse), **auto-termination** (all-purpose) et **timeout** (tâche, notebook serverless 2,5 h).
- Additionner les lignes `RETRACTION` comme de la consommation positive → elles sont négatives ; sommer tout.

## Questions flash
1. Qu'est-ce qu'un DBU et à quelle granularité est-il facturé ?
<details><summary>Réponse</summary>

Unité normalisée de puissance de calcul, facturée à la seconde ; son prix dépend du SKU.
</details>

2. Classer par prix par DBU : SQL, Jobs, Interactive.
<details><summary>Réponse</summary>

Jobs < SQL < Interactive (all-purpose).
</details>

3. Pourquoi une facture VM apparaît-elle pour certains workloads seulement ?
<details><summary>Réponse</summary>

Le classique tourne dans le compte cloud du client (VMs facturées par le cloud) ; le serverless inclut l'infra dans le DBU.
</details>

4. Quel mode de serverless job pour réduire le coût d'un batch non urgent ?
<details><summary>Réponse</summary>

Le mode standard (moins de DBU, démarrage 4–6 min).
</details>

5. Auto stop par défaut d'un warehouse pro ?
<details><summary>Réponse</summary>

45 minutes (minimum 10).
</details>

6. Quelle system table pour la consommation, et laquelle pour les prix ?
<details><summary>Réponse</summary>

`system.billing.usage` et `system.billing.list_prices` (ou `system.billing.cost` en Beta pour des coûts calculés).
</details>

7. Où retrouver les tags d'une serverless usage policy ?
<details><summary>Réponse</summary>

Dans la colonne `custom_tags` de `system.billing.usage`.
</details>

8. Comment isoler la consommation serverless dans `system.billing.usage` ?
<details><summary>Réponse</summary>

`product_features.is_serverless = true` (ou `sku_name LIKE '%SERVERLESS%'`).
</details>

9. Sous quel SKU est facturée Predictive Optimization ?
<details><summary>Réponse</summary>

SKU serverless jobs (`billing_origin_product = 'PREDICTIVE_OPTIMIZATION'`).
</details>

10. Un all-purpose idle tout le week-end sans auto-termination : que paie-t-on ?
<details><summary>Réponse</summary>

Les DBU all-purpose et les VMs cloud pendant tout le week-end.
</details>

## Points non confirmés
- Facturation des DBU pendant les minutes de démarrage d'un cluster classique : non précisée par les pages consultées.

## Sources
- https://www.databricks.com/product/pricing — définition du DBU, facturation à la seconde, prix « à partir de »
- https://docs.databricks.com/aws/en/getting-started/high-level-architecture — classique dans le compte client, serverless dans le compte Databricks
- https://docs.databricks.com/aws/en/admin/usage/ — outils de suivi des coûts, budgets, tags, usage policies, limites d'autoscaling serverless, timeout notebook
- https://docs.databricks.com/aws/en/admin/system-tables/billing — colonnes de `system.billing.usage`, `billing_origin_product`, `record_type`
- https://docs.databricks.com/aws/en/admin/system-tables/pricing — colonnes de `system.billing.list_prices`, struct `pricing` (default, promotional, effective_list)
- https://docs.databricks.com/aws/en/admin/system-tables/serverless-billing — usage serverless, `is_serverless`, `performance_target`, `custom_tags`, requêtes d'exemple avec `pricing.default`
- https://docs.databricks.com/aws/en/admin/system-tables/ — coût des system tables, rétention, DSU
- https://docs.databricks.com/aws/en/jobs/run-serverless-jobs — mode standard vs performance-optimized
- https://docs.databricks.com/aws/en/compute/pool-index — pas de DBU pour les instances idle
- https://docs.databricks.com/aws/en/compute/pools — minimum idle, idle instance auto termination
- https://docs.databricks.com/aws/en/admin/account-settings/budgets — budgets : alertes, filtres, blocage Unity Gateway uniquement
- https://docs.databricks.com/aws/en/compute/photon — taux de DBU Photon
- https://docs.databricks.com/aws/en/compute/sql-warehouse/create — auto stop des warehouses
- https://docs.databricks.com/aws/en/compute/clusters-manage — auto-termination
- https://docs.databricks.com/aws/en/optimizations/predictive-optimization — facturation SKU serverless jobs
