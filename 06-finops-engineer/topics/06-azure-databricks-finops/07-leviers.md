# Leviers — FinOps Certified Engineer
> Fiche détaillée du sujet « Leviers » de la mind map de [06 — FinOps appliqué à Azure et Databricks](../06-azure-databricks-finops.md). Domaine officiel : **hors programme officiel** (fiche d'application) ; thèmes FCE transposés : **Optimizations** (usage), **The Iron Triangle**.

## L'essentiel en 5 lignes
- **Principe** : mesurer, supprimer l'inactif et le mauvais type de compute, dimensionner, **puis** engager la base stable ; juger chaque gain au coût par run.
- **Job compute** pour tout ce qui n'est pas interactif : DBU moins chers que l'all-purpose, et `job_id` renseigné pour l'attribution.
- **Spot** sur les workers seulement, **driver on-demand** (`first_on_demand = 1`) ; réservé aux charges qui tolèrent des délais.
- **Auto-termination** obligatoire sur le compute interactif, imposée par compute policy ; ne pas la confondre avec l'auto stop d'un warehouse.
- **Predictive Optimization** maintient les tables managées UC, facturée en DBU serverless jobs, et remplace les jobs OPTIMIZE / VACUUM manuels.

## Job compute : le premier levier

### All-purpose, job compute ou serverless jobs

| | All-purpose (interactif) | Job compute | Serverless jobs |
|---|---|---|---|
| Usage prévu | Humain : notebooks, exploration | Jobs planifiés ou déclenchés | Jobs sans gestion de cluster |
| Prix du DBU | Le plus élevé | Nettement plus bas | Tarif serverless (VM incluses) |
| Cycle de vie | Reste allumé jusqu'à l'auto-termination | Créé pour le run, détruit à la fin | Démarré et arrêté par Databricks |
| `job_id` dans `usage` | **NULL** | Renseigné | Renseigné |
| Isolation | Partagé entre utilisateurs | Un cluster par job (ou partagé entre ses tâches) | Par run |

- Un job planifié sur un cluster all-purpose est **plus cher** et **non attribuable** : double perte.
- Multitâche : un **job cluster partagé** entre les tâches évite un démarrage par tâche (le démarrage n'a lieu qu'une fois par job).
- Empêcher le contournement : compute policy `workload_type.clients.jobs` = `false` sur les policies all-purpose, et une policy dédiée `cluster_type` = `job` (voir [03 — Gouvernance](03-gouvernance.md)).

### Trouver et migrer les jobs sur all-purpose
1. Requête officielle (n° 7 de [05 — Tables système](05-tables-systeme.md)) : exploser `compute_ids` de `system.lakeflow.job_task_run_timeline`, joindre `system.compute.clusters` où `cluster_source` est `UI` ou `API`.
2. Classer par DBU consommés et par fréquence.
3. Pour chaque job : remplacer le cluster existant par un **job cluster** (ou serverless jobs), même runtime, policy `job`.
4. Mesurer le coût par run avant et après (requête 1) ; ajouter le gain au registre des **savings** (réduction d'un coût existant, à distinguer de la cost avoidance).

Gain type : 100 000 DBU par an basculés d'all-purpose Premium vers jobs Premium = 100 000 × (0,55 − 0,30) = **25 000 DBCU** de moins (à prix DBCU donné), sans toucher au code.

### Serverless ou classic ?

| Critère | Serverless | Classic |
|---|---|---|
| Charge intermittente, interactive, BI | Oui | |
| Charge longue, stable, à forte utilisation | | Oui (+ spot, + reservations ou savings plans de VM, + DBCU) |
| Contraintes réseau, instances spécifiques (GPU, images, capacity reservation) | Selon support | Oui |
| Zéro administration de clusters | Oui | |
| Jobs non urgents | Mode **standard** (moins de DBU, démarrage 4 à 6 min) | |

## Spot : workers en spot, driver on-demand

### Mécanique Azure Databricks
- Case **Spot instances** dans le formulaire : le **premier nœud (driver) est toujours on-demand**, les suivants en spot.
- Éviction pour indisponibilité : Databricks tente de racheter du spot ; à défaut, il déploie de l'**on-demand**. Ce repli ne vaut que pour des spots **déjà acquis et en marche** ; un spot qui échoue au démarrage n'est pas remplacé.
- Nouveaux nœuds ajoutés par autoscaling : Databricks tente d'abord du spot.

| Attribut (`azure_attributes`) | Valeurs / rôle |
|---|---|
| `availability` | `SPOT_AZURE`, `ON_DEMAND_AZURE`, `SPOT_WITH_FALLBACK_AZURE` |
| `first_on_demand` | Nombre de nœuds on-demand en partant du driver (`1` = driver ; `2` = driver + 1 worker) |
| `spot_bid_max_price` | Prix max du spot ; `-1` (défaut) = jamais évincé pour le prix, seulement pour la capacité ; sinon une valeur > 0, jamais au-dessus du prix on-demand |
| `capacity_reservation_group` | Capacité garantie Azure, **on-demand seulement**, workspace en VNet injection |

```json
{
  "azure_attributes.availability":    { "type": "fixed", "value": "SPOT_WITH_FALLBACK_AZURE", "hidden": true },
  "azure_attributes.first_on_demand": { "type": "fixed", "value": 1, "hidden": true }
}
```

### Quand l'utiliser

| Charge | Spot ? |
|---|---|
| Batch nocturne avec marge de temps, idempotent | Oui (workers) |
| Exploration interactive non critique | Possible |
| Streaming à SLA serré, job critique à heure fixe | Non, ou peu de workers spot |
| Driver | **Jamais** : une éviction tue tout le job |
| Capacité réservée (`capacity_reservation_group`) | Incompatible |

Concept FCE : le spot est un levier de **tarif** sans engagement, qui exige une **architecture tolérante aux interruptions** (voir [FCE — Leviers de tarif](../03-optimisation-tarif/01-leviers.md)).

## Auto-termination des clusters interactifs

### Règles
- Compute all-purpose : arrêt après N minutes **sans commande** (`autotermination_minutes`, de **10 à 43 200 min**, `0` = jamais). Pendant l'inactivité, DBU **et** VM continuent d'être facturés. La doc recommande une valeur raisonnable, par exemple **1 heure**, et l'auto-termination sur **tout** compute interactif.
- Job compute : détruit à la fin du run, pas d'auto-termination à régler.
- Imposer par compute policy : `range` (10 à 60) ou `fixed` + `hidden`.
- Besoin aux heures de bureau seulement : auto-termination + un job planifié qui redémarre (et préchauffe le cache avec `CACHE SELECT`) le matin.
- Démarrages trop longs : **pools** (0 DBU à l'inactivité, mais VM payées, et tags du cluster perdus sur la VM).

| | Auto-termination (cluster) | Auto stop (SQL warehouse) |
|---|---|---|
| Où | Compute all-purpose | SQL warehouse |
| Défaut | Valeur saisie à la création, ou `defaultValue` de la policy : à fixer soi-même | Serverless **10 min** ; pro et classic **45 min** |
| Minimum | **10 min** (UI et API), plage resserrée par la policy (`range`) | Serverless 5 min (UI) / **1 min** (API) ; pro et classic 10 min |
| Ce qui est payé pendant l'inactivité | DBU + VM | DBU (+ VM en classic / pro) |

### Exemple chiffré
Cluster all-purpose de 5 nœuds à 2 DBU/h par nœud (10 DBU/h), oublié le vendredi à 18 h jusqu'au lundi 9 h : 63 h × 10 = **630 DBU** + 315 heures de VM. Avec une auto-termination à 30 min : 5 DBU et 2,5 heures de VM. Une seule policy évite ce gaspillage chaque week-end.

## Predictive Optimization
- Exécute automatiquement `OPTIMIZE` (compaction, clustering liquide incrémental, sans `ZORDER`), `VACUUM`, `ANALYZE` et `REFRESH INDEX` sur les **tables managées Unity Catalog** (Delta et Iceberg) quand c'est utile ; jamais sur les tables **externes** ni les tables reçues par OpenSharing.
- **Activé par défaut** ; prérequis : plan **Premium**, région supportée, SQL warehouses ou DBR **12.2 LTS+**. Héritage compte → catalog → schema → table :

```sql
ALTER CATALOG main ENABLE PREDICTIVE OPTIMIZATION;
ALTER SCHEMA main.sandbox DISABLE PREDICTIVE OPTIMIZATION;   -- tables jetables
ALTER TABLE main.gold.sales INHERIT PREDICTIVE OPTIMIZATION;
DESCRIBE SCHEMA EXTENDED main.sandbox;                       -- champ Predictive Optimization
```
- `VACUUM` suit `delta.deletedFileRetentionDuration` (7 jours par défaut) : régler la rétention **avant** d'activer si l'on veut plus de time travel.
- Facturation : SKU **serverless jobs**, multiplicateur **1×**, `billing_origin_product = 'PREDICTIVE_OPTIMIZATION'`, `run_as` = principal de service Databricks ; historique des opérations et de leur coût dans `system.storage.predictive_optimization_operations_history`.
- Levier : supprimer les jobs OPTIMIZE / VACUUM planifiés « à l'aveugle » sur des clusters dédiés, et éviter de maintenir des tables jamais lues ; meilleures performances de lecture → moins de compute en aval.
- À surveiller : sa part dans les DBU serverless (requête 3 de [05 — Tables système](05-tables-systeme.md)).
- Détails Delta (liquid clustering, VACUUM, data skipping) : [DE Professional — Plateforme](../../../02-databricks-de-professional/topics/05-cost-performance/01-plateforme.md) et [DE Professional — Coûts](../../../02-databricks-de-professional/topics/05-cost-performance/07-couts.md).

## Autres leviers de la doc *cost optimization best practices*

| Levier | Règle |
|---|---|
| **Serverless** | Démarrage en secondes, arrêt rapide → charges intermittentes et BI ; jobs non urgents en mode `STANDARD` |
| **SQL warehouse** | Serverless recommandé ; réduire la taille X-Large par défaut ; auto stop court ; max clusters selon la concurrence ; commencer en Small ou Medium |
| **Autoscaling** | Ajuste les workers par phase ; autoscaling optimisé (Premium) : réduction après **40 s** de sous-utilisation sur job compute, **150 s** sur all-purpose ; streaming : **enhanced autoscaling** des pipelines Lakeflow |
| **Photon** | Activé par défaut sur DBR 9.1 LTS+ ; plus de DBU par heure → mesurer le **coût par run** (règle dans [06 — Modèle de coût](06-modele-de-cout.md)) |
| **Streaming** | Fraîcheur de quelques heures suffisante → trigger **`AvailableNow`** planifié au lieu d'un cluster 24/7 |
| **Delta + PO** | Tables managées UC + Predictive Optimization |
| **GPU** | Seulement pour des bibliothèques accélérées GPU ; restreindre par policy |
| **Type d'instance** | Mémoire pour ML et gros shuffles ; calcul pour streaming et maintenance ; stockage pour l'analyse ad hoc avec cache ; génération récente |
| **Runtimes récents** | Gains de performance entre versions → moins de compute |
| **Dimensionnement de départ** | Dev / test : single node ou 2 à 4 workers ; batch ETL : 8 à 16 ; streaming : 4 à 8 (repères doc) |
| **Tags + budgets + policies** | Tags dès le départ, budgets avec alertes, usage policies pour le serverless, revue mensuelle des coûts |

### Exemple chiffré : streaming 24/7 contre `AvailableNow`
Pipeline sur 4 nœuds à 2 DBU/h (8 DBU/h) allumé en continu : 8 × 24 × 30 = **5 760 DBU/mois** (+ 2 880 heures de VM). Le métier lit les données une fois par jour : un job `AvailableNow` de 45 min par jour sur le même cluster en job compute → 8 × 0,75 × 30 = **180 DBU/mois** au tarif jobs, et 90 heures de VM. Gain > 95 % sur le volume, avant même l'écart de prix entre SKU.

## Prioriser les leviers

| Levier | Effort | Gain typique | Risque |
|---|---|---|---|
| Auto-termination / auto stop | Faible (policy) | Élevé sur l'interactif | Faible |
| Jobs all-purpose → job compute | Faible à moyen | Élevé (prix + attribution) | Faible |
| Taille des warehouses | Faible | Élevé | Latence à contrôler |
| Streaming → `AvailableNow` | Moyen | Très élevé si la fraîcheur le permet | Fraîcheur |
| Spot sur workers | Faible | Moyen (VM) | Délais, échecs si mal configuré |
| Photon au cas par cas | Moyen (mesures) | Variable, parfois négatif | Coût par run |
| Engagements (DBCU, VM) | Moyen | Moyen à élevé | Verrouillage : **après** les leviers d'usage |

Méthode : [FCE — Priorisation](../02-optimisation-usage/09-priorisation.md) ; rightsizing générique : [FCE — Rightsizing](../02-optimisation-usage/02-rightsizing.md) ; allumer si utile : [FCE — Allumer si utile](../02-optimisation-usage/03-allumer-si-utile.md).

## Mesurer le gain d'un levier
Un levier n'est « fait » que si le gain est **mesuré** et attribué. Méthode : figer une période de référence, appliquer le changement à une date connue, comparer le **coût par run** (ou par unité métier), pas le total mensuel qui bouge avec le volume.

```sql
-- Coût catalogue moyen par run d'un job, 14 jours avant / après le changement
WITH runs AS (
  SELECT u.usage_metadata.job_run_id AS run_id,
         CASE WHEN u.usage_date < DATE'2026-12-01' THEN 'avant' ELSE 'après' END AS periode,
         SUM(u.usage_quantity * p.pricing.default) AS run_cost
  FROM system.billing.usage u
  JOIN system.billing.list_prices p
    ON u.sku_name = p.sku_name AND u.cloud = p.cloud
   AND u.usage_start_time >= p.price_start_time
   AND (p.price_end_time IS NULL OR u.usage_end_time <= p.price_end_time)
  WHERE u.usage_metadata.job_id = '<job_id>'
    AND u.usage_date BETWEEN DATE'2026-11-17' AND DATE'2026-12-14'
  GROUP BY ALL
)
SELECT periode, COUNT(*) AS nb_runs, ROUND(AVG(run_cost), 2) AS cout_moyen_par_run
FROM runs GROUP BY periode;
```

- Le passage all-purpose → job compute ne se mesure pas ainsi (pas de `job_id` avant) : comparer le coût du cluster interactif avant et la somme des runs après.
- Classic : ajouter le coût des VM (export FOCUS, tags `JobId` ou `ClusterId` sur les VM).
- Vocabulaire : une baisse d'une dépense existante est une **économie** (*savings*) ; un coût évité sur un nouveau projet (taille de warehouse choisie d'emblée en Small) est de l'**évitement** (*cost avoidance*) : voir [FOCP — Savings vs avoidance](../../../03-finops-practitioner/topics/04-quantify-business-value/06-savings-vs-avoidance.md).

## Tableaux de comparaison / de décision

| Symptôme (tables système) | Levier |
|---|---|
| Lignes `ALL_PURPOSE` la nuit, `job_id` NULL | Job compute ou serverless jobs |
| All-purpose allumé le week-end | Auto-termination par policy |
| Warehouse à faible part d'usage actif | Auto stop plus court, taille plus petite |
| Pipeline streaming 24/7 lu une fois par jour | `AvailableNow` planifié |
| Job nocturne serverless en performance-optimized | Mode `STANDARD` |
| Photon activé partout | Mesurer le coût par run, désactiver où il coûte plus |
| Gros jobs batch tolérants | Workers spot, driver on-demand |
| Jobs OPTIMIZE / VACUUM manuels | Predictive Optimization |
| Base stable de DBU après tout ça | DBCU dimensionné sur la base |

## Pièges d'examen
- Laisser un job planifié sur all-purpose « parce qu'il marche » : plus cher et non attribuable.
- Mettre le driver en spot (`first_on_demand = 0`) : éviction = job perdu.
- Croire que `SPOT_WITH_FALLBACK_AZURE` remplace un spot qui échoue **au démarrage** : non, seulement des spots déjà acquis.
- Combiner spot et capacity reservation group : incompatible (on-demand seulement).
- Confondre auto-termination (cluster) et auto stop (warehouse).
- Activer Photon partout sans mesurer le coût par run.
- Garder un streaming 24/7 pour une lecture quotidienne.
- S'engager (DBCU) avant d'avoir migré les jobs et coupé l'inactif.
- Au FCE : les leviers s'appellent *workload scheduling*, *rightsizing*, *spot / interruptible capacity*, *policy-driven guardrails*.

## Questions flash
1. Pourquoi un job planifié sur all-purpose est-il une double perte ?
<details><summary>Réponse</summary>

DBU plus chers que le job compute, et `job_id` NULL dans `system.billing.usage`, donc pas d'attribution précise.
</details>

2. Quel réglage garde le driver on-demand ?
<details><summary>Réponse</summary>

`azure_attributes.first_on_demand = 1` (le premier nœud, le driver, est on-demand).
</details>

3. Que fait `SPOT_WITH_FALLBACK_AZURE` ?
<details><summary>Réponse</summary>

Remplace par de l'on-demand des spots évincés quand il n'y a plus de spot ; pas les spots qui échouent au démarrage.
</details>

4. Quel trigger pour un streaming dont la fraîcheur requise est quotidienne ?
<details><summary>Réponse</summary>

`AvailableNow` planifié, sur job compute ou serverless jobs (mode `STANDARD` si le démarrage est acceptable).
</details>

5. Comment facture-t-on Predictive Optimization ?
<details><summary>Réponse</summary>

En DBU sur le SKU serverless jobs (1×), `billing_origin_product = 'PREDICTIVE_OPTIMIZATION'`.
</details>

6. Après combien de secondes de sous-utilisation l'autoscaling optimisé réduit-il un job compute ?
<details><summary>Réponse</summary>

40 s (150 s sur un all-purpose).
</details>

7. Quel contrôle préventif pour un notebook d'exploration resté allumé le week-end ?
<details><summary>Réponse</summary>

Une compute policy avec `autotermination_minutes` borné (`range` ou `fixed` + `hidden`) et des custom tags obligatoires.
</details>

8. Quand faut-il acheter un DBCU par rapport aux leviers d'usage ?
<details><summary>Réponse</summary>

Après : on optimise l'usage, puis on couvre la base stable restante.
</details>

9. Quelle recommandation doc pour les GPU ?
<details><summary>Réponse</summary>

Seulement pour des charges avec des bibliothèques accélérées GPU ; les restreindre par policy.
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/lakehouse-architecture/cost-optimization/best-practices — job compute, serverless, warehouse, Photon, autoscaling, auto-termination, pools, spot, `AvailableNow`, GPU, tags
- https://learn.microsoft.com/en-us/azure/databricks/compute/configure — spot (driver on-demand, repli), autoscaling optimisé 40 s / 150 s, capacity reservation
- https://learn.microsoft.com/en-us/azure/databricks/compute/clusters-manage — auto-termination de 10 à 43 200 min, `0` = désactivée, DBU et VM facturés pendant l'inactivité
- https://databricks.github.io/sdk-js/api/interfaces/_databricks_sdk-jobs.v2.AzureAttributes.html — `spot_bid_max_price` : `-1` (défaut) = pas d'éviction pour le prix, valeur > 0 ou -1
- https://learn.microsoft.com/en-us/azure/databricks/admin/clusters/policy-definition — `azure_attributes`, `workload_type`, `cluster_type`
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/jobs-cost — requête des jobs sur all-purpose
- https://learn.microsoft.com/en-us/azure/databricks/resources/pricing — Predictive Optimization 1× sur le SKU serverless
- https://learn.microsoft.com/en-us/azure/databricks/optimizations/predictive-optimization — opérations, activation par défaut, prérequis, `ALTER ... PREDICTIVE OPTIMIZATION`, historique des opérations
- https://learn.microsoft.com/en-us/azure/databricks/compute/serverless/performance-modes — mode standard pour le batch
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepay-databricks-reserved-capacity — ratios 0,55 / 0,30
