# Modèle de coût — FinOps Certified Engineer
> Fiche détaillée du sujet « Modèle de coût » de la mind map de [06 — FinOps appliqué à Azure et Databricks](../06-azure-databricks-finops.md). Domaine officiel : **hors programme officiel** (fiche d'application) ; thèmes FCE transposés : **Cloud Journey for Organizations** (cost drivers), **The Iron Triangle**.

## L'essentiel en 5 lignes
- **Principe** : coût d'un workload = **taux** (DBU par heure selon SKU, taille, Photon) × **durée**, plus les VM Azure en classic.
- **Classic** = DBU (Databricks) + VM, disques, réseau (Azure, managed RG) ; **serverless** = des DBU qui **incluent** le compute.
- Le tarif d'un DBU dépend du **SKU** (all-purpose > jobs) ; les DBU affichés incluent déjà les **multiplicateurs** (Data Quality Monitoring 2×).
- SQL warehouse : **X-Large** (80 DBU/h) par défaut, à réduire ; la **taille** règle la vitesse d'une requête, **max clusters** la concurrence.
- **Photon** consomme plus de DBU par heure, mais coûte moins au total si le job finit assez vite : décider au **coût par run**.

## Classic : DBU plus VM Azure

### Les deux factures d'un cluster classic

| Composant | Facturé par | Où le voir | Couvert par |
|---|---|---|---|
| **DBU** (unité de traitement Databricks) | Meter *Azure Databricks* sur la facture Azure | `system.billing.usage`, cost analysis (meter Databricks) | **DBCU** |
| **VM** (driver + workers) | Azure | Managed RG du workspace, tags `ClusterId`, `JobId`… | Reservation ou savings plan compute (usage `Microsoft.Compute`), spot (jamais réservé) |
| **Disques managés** (dont autoscaling local storage jusqu'à 5 To par VM) | Azure | Managed RG | — |
| **IP publiques, NAT, egress** | Azure | Managed RG ou VNet injecté | — |
| **Stockage** des données (ADLS) | Azure | Compte de stockage | Reservations de stockage |

Coût d'un job classic = Σ DBU × prix du SKU **+** Σ heures de VM × prix de la VM **+** disques et réseau. Les tables système ne voient que le premier terme (voir [05 — Tables système](05-tables-systeme.md)).

### Exemple chiffré
Job de 2 h sur 1 driver + 4 workers *Standard_D8ds_v5*. Hypothèses d'illustration (prix à relever dans l'Azure pricing calculator) : 2 DBU/h par nœud, 0,30 $/DBU *Jobs Premium*, VM à 0,45 $/h.
- DBU : 5 nœuds × 2 DBU/h × 2 h = 20 DBU → 20 × 0,30 = **6,00 $** (visible dans `usage`).
- VM : 5 × 0,45 × 2 = **4,50 $** (visible seulement dans la facture Azure).
- Coût complet ≈ **10,50 $** : la vue Databricks seule en montre 57 %.
- Même charge sur **all-purpose** (0,55 $/DBU) : 20 × 0,55 = 11,00 $ de DBU, soit +5 $ par run, **et** pas de `job_id` dans `usage`.

### SKU et tiers
- Noms réels : `STANDARD_ALL_PURPOSE_COMPUTE`, `PREMIUM_JOBS_COMPUTE`, `%JOBS_SERVERLESS_COMPUTE%`, `%SERVERLESS_SQL_COMPUTE%` ; liste du compte : `SELECT DISTINCT sku_name FROM system.billing.list_prices WHERE cloud = 'AZURE'`.
- Champs de tier : `jobs_tier` (`LIGHT`, `CLASSIC`), `sql_tier` (`CLASSIC`, `PRO`), `dlt_tier` (`CORE`, `PRO`, `ADVANCED`).
- Ratio du prix catalogue entre workloads = ratio de décompte du DBCU (1 DBU all-purpose Premium = 0,55 DBCU ; 1 DBU jobs Premium = 0,30) : voir [02 — Engagements Azure](02-engagements-azure.md).

### Pools
- Un **pool** garde des instances inactives prêtes : démarrage et autoscaling plus rapides.
- Instances inactives dans le pool : **aucun DBU**, mais **la VM reste facturée** par Azure.
- Les tags d'un cluster lancé depuis un pool ne vont **pas** sur les VM (seuls workspace et pool) : mauvais pour le chargeback (voir [03 — Gouvernance](03-gouvernance.md)).
- Ne pas mettre le **driver** dans un pool de spots.

## Serverless : le compute inclus dans le DBU

### Ce que couvre le DBU serverless
- Le DBU serverless **inclut** les VM : rien dans le managed RG, tout dans `system.billing.usage` (`product_features.is_serverless = true`, `sku_name LIKE '%SERVERLESS%'`).
- Pas d'inactivité facturée entre deux runs : démarrage en secondes, arrêt rapide.
- Le compute serverless tourne dans le **plan de calcul géré par Databricks** : pas de VM dans ta subscription, donc pas de reservation Azure possible dessus ; le DBCU s'applique.
- Attribution par **serverless usage policies** (tags), pas par compute policies.

### Multiplicateurs (SKU Automated Serverless et autres)

| SKU | Produit | Multiplicateur DBU |
|---|---|---|
| Automated Serverless | Serverless Jobs, Serverless Declarative Pipelines, **Predictive Optimization**, Fine-Grained Access Control, MV et streaming tables de Databricks SQL | **1×** |
| Automated Serverless | **Data Quality Monitoring** | **2×** |
| Automated Serverless | **Data Classification** | **3×** |
| Interactive Serverless | Serverless Notebook | 1× |
| Interactive Serverless | Databricks Apps Medium / Large | 0,5× / 1× par heure |
| Model Training | Model Forecasting | 4× |

- Les DBU affichés sur la facture **et** dans les tables système incluent **déjà** le multiplicateur (5 DBU de job de monitoring → 10 DBU facturés).

### Modes de performance (serverless jobs et pipelines)

| | Performance-optimized (**défaut**) | Standard |
|---|---|---|
| Démarrage | En général **< 1 min** (pool chaud) | En général **4 à 6 min** (pas un maximum) |
| DBU | Plus de DBU pour la même charge | **Moins de DBU**, même SKU, même prix par DBU |
| Pour | Interactif, dev, déclencheurs file arrival / table update, jobs toutes les quelques minutes, SLA serrés | Batch nocturne, backfills, chargements ponctuels, pipelines planifiés |
| Réglage | `performance_target: PERFORMANCE_OPTIMIZED` | `performance_target: STANDARD` (UI : décocher *Performance optimized*) |

- Réglage **par job** (pas de défaut workspace), CAN MANAGE requis ; s'applique au run suivant. Les refreshs planifiés de MV et streaming tables sont en **standard** par défaut. Ne s'applique pas aux notebooks interactifs, au classic ni aux SQL warehouses.
- Mesure : `product_features.performance_target` dans `system.billing.usage` (DBU par run avant et après).

### Predictive Optimization
- Maintenance automatique des tables managées UC (OPTIMIZE, VACUUM, ANALYZE), facturée sur le SKU **serverless jobs** : `billing_origin_product = 'PREDICTIVE_OPTIMIZATION'`, `run_as` = principal de service Databricks.
- Apparaît dans la part serverless même sans aucun job serverless (lab D de la fiche parente). Détails techniques : [DE Professional — Plateforme](../../../02-databricks-de-professional/topics/05-cost-performance/01-plateforme.md).

### IA : model serving et foundation models

| Offre Databricks | Facturation | Dans `usage` |
|---|---|---|
| CPU model serving | 1 requête concurrente / h = **1 DBU/h** | `MODEL_SERVING` |
| GPU model serving | Small (T4) 10,48 DBU/h … 4XLarge (4 × A100 80 Go) 314,40 DBU/h | `MODEL_SERVING` |
| Foundation Model APIs **pay-per-token** | DBU par million de tokens d'entrée / sortie | `usage_type = 'TOKEN'` |
| Foundation Model APIs **provisioned throughput** | DBU par heure | `MODEL_SERVING` |
| AI Gateway inference tables / usage tracking | 7,143 / 1,429 DBU par Go de payload | `AI_GATEWAY` |

Côté Azure (Foundry) : standard et batch au token, **provisioned** par PTU et par heure quel que soit le volume, remisé par reservation 1 mois ou 1 an (voir [02 — Engagements Azure](02-engagements-azure.md)). Requête de la fiche parente : DBU de model serving par `endpoint_name` et par tag, puis comparer le coût PTU mensuel au coût des tokens consommés au tarif standard.

```sql
SELECT usage_metadata.endpoint_name, custom_tags['team'] AS team,
       usage_type, ROUND(SUM(usage_quantity), 1) AS dbu
FROM system.billing.usage
WHERE billing_origin_product = 'MODEL_SERVING'
  AND usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL ORDER BY dbu DESC;
```

## SQL warehouses : taille et auto stop

### SQL Serverless (DBU/h)

| Taille | 2X-Small | X-Small | Small | Medium | Large | X-Large | 2X-Large | 3X-Large | 4X-Large |
|---|---|---|---|---|---|---|---|---|---|
| DBU/h | 4 | 6 | 12 | 24 | 40 | 80 | 144 | 272 | 528 |

### Réglages et leur effet sur le coût

| Réglage | Défaut | Effet |
|---|---|---|
| **Cluster size** | **X-Large** | Vitesse d'**une** requête (latence) ; à réduire d'abord |
| **Auto stop** | Serverless **10 min** (UI ≥ 5, **API ≥ 1**) ; pro et classic **45 min** (≥ 10) | Un warehouse inactif accumule DBU (et VM en classic) jusqu'à l'arrêt |
| **Scaling** (min / max clusters) | 1 / 1 | **Concurrence** : 1 cluster pour **10 requêtes concurrentes** |
| **Type** | Serverless si activé sur le compte | Serverless recommandé ; pro et classic démarrent en minutes |

- Recyclage des clusters de plus de **24 h** : le nombre de clusters peut dépasser brièvement le maximum.
- Créer un warehouse : workspace admin ou droit de création de cluster non restreint ; tags dans *Advanced options*. Photon est inclus sur tous les warehouses.
- Coût par requête et part d'usage actif : `system.billing.attributed_cost` ([05 — Tables système](05-tables-systeme.md)).

### Exemple chiffré : réduire la taille par défaut
Warehouse serverless laissé en X-Large (80 DBU/h), actif 6 h par jour ouvré plus 10 min d'auto stop après chaque session (3 sessions par jour) : (6 + 0,5) × 80 = **520 DBU/jour**. En Small (12 DBU/h), si les requêtes tiennent leur SLA en 8 h au lieu de 6 : (8 + 0,5) × 12 = **102 DBU/jour**, soit −80 %. Si les requêtes deviennent trop lentes, monter d'un cran (Medium, 24 DBU/h), et ajouter des clusters seulement si la **concurrence** sature.

## Photon : plus de DBU par heure, coût par run à mesurer

### Règle de décision (Iron Triangle)
**Règle de référence** : Photon consomme **plus de DBU par heure**, mais il peut **coûter moins au total** si le job finit assez vite. On compare le **coût par run** (taux × durée), jamais le taux seul ni la durée seule.
- Photon accélère SQL et DataFrame sans changement de code ; il est activé par défaut sur le compute classic (DBR 9.1 LTS et plus) et inclus sur le serverless et les SQL warehouses.
- La doc Databricks : les types d'instance Photon consomment les DBU **à un autre taux** ; l'accélération « peut entraîner des économies importantes » ; évaluer les jobs réguliers pour voir s'ils sont **non seulement plus rapides mais aussi moins chers**.
- On garde Photon s'il baisse le coût par run, ou si la vitesse sert le métier (SLA, fraîcheur).
- Photon augmente aussi la consommation du **DBCU** (plus de DBU décomptés).

### Exemple chiffré (Q4 de la fiche parente)

| | Sans Photon | Avec Photon |
|---|---|---|
| Taux | 1 (référence) | **2×** les unités par heure |
| Durée | 1 | **0,6** (−40 %) |
| Coût par run | 1 | 2 × 0,6 = **1,2** (+20 %) |

Point mort : Photon est neutre si la durée tombe à 1 / 2 = **50 %** avec un taux doublé ; il faut plus de −50 % de durée pour qu'il soit moins cher. Mesure : `product_features.is_photon` et coût par run avant / après (requête 1 de [05 — Tables système](05-tables-systeme.md)).

### Les trois sommets du triangle sur Databricks

| Arbitrage | Coût | Vitesse | Qualité / fiabilité |
|---|---|---|---|
| Photon | Plus de DBU/h | Plus rapide | — |
| Serverless performance-optimized vs standard | Plus de DBU | Démarrage < 1 min | — |
| Taille de warehouse | DBU/h plus élevés | Latence plus basse | — |
| Spot | VM moins chères | Délais si éviction | Risque d'échec (driver jamais en spot) |
| Auto stop court | Moins d'inactif | Démarrage à froid plus fréquent | — |

Voir [FCE — Iron Triangle](../02-optimisation-usage/01-iron-triangle.md) et [FCE — Cost drivers](../01-comprendre-couts-allocation/02-cost-drivers.md).

## Lire le modèle dans les données (approfondissement)

### Répartition par type de compute (30 derniers jours)
Première requête d'un diagnostic : quelle part des DBU va à l'interactif (all-purpose), aux jobs, au SQL, au serverless. Elle se lit avec la réserve habituelle : prix catalogue, VM du classic absentes.

```sql
SELECT CASE
         WHEN u.product_features.is_serverless THEN 'serverless'
         WHEN u.sku_name LIKE '%ALL_PURPOSE%'  THEN 'classic all-purpose'
         WHEN u.sku_name LIKE '%JOBS%'         THEN 'classic jobs'
         WHEN u.sku_name LIKE '%SQL%'          THEN 'classic / pro SQL'
         ELSE 'autre'
       END AS compute_family,
       u.billing_origin_product,
       ROUND(SUM(u.usage_quantity * p.pricing.default), 2) AS list_cost
FROM system.billing.usage u
JOIN system.billing.list_prices p
  ON u.sku_name = p.sku_name AND u.cloud = p.cloud
 AND u.usage_start_time >= p.price_start_time
 AND (p.price_end_time IS NULL OR u.usage_end_time <= p.price_end_time)
WHERE u.usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL ORDER BY list_cost DESC;
```

- Une forte part **classic all-purpose** signale des jobs lancés sur des clusters interactifs (premier levier de [07 — Leviers](07-leviers.md)).
- Une part **serverless** inattendue se lit par `billing_origin_product` (Predictive Optimization, monitoring, MV).
- Pour le coût complet du classic, joindre l'export FOCUS du **managed RG** (voir [01 — Cost Management](01-cost-management.md)).

## Tableaux de comparaison / de décision

| | Classic | Serverless |
|---|---|---|
| Ce qu'on paie | DBU + VM + disques + réseau | DBU (compute inclus) |
| Où | `usage` + facture Azure (managed RG) | `usage` (et ligne Databricks de la facture) |
| Inactivité | Payée jusqu'à l'auto-termination (DBU + VM) | Quasi nulle (arrêt rapide) |
| Engagements | DBCU (DBU) + reservations ou savings plans de VM + spot | DBCU |
| Attribution | Tags de cluster (+ propagation VM), compute policies | Usage policies |
| Contrôle fin (types d'instance, GPU, réseau) | Oui | Selon le support |

| Question de coût | Réponse |
|---|---|
| Pourquoi la vue Databricks est-elle inférieure à la facture ? | VM, disques, réseau du classic sur Azure ; remises et DBCU hors tables |
| Pourquoi un warehouse coûte-t-il cher la nuit ? | Auto stop trop long, ou requêtes planifiées qui le réveillent |
| Pourquoi la part serverless n'est-elle pas nulle sans job serverless ? | Predictive Optimization, monitoring, MV : SKU serverless jobs |
| Photon est-il rentable ? | Comparer le coût par run, pas la durée |

## Pièges d'examen
- Calculer le coût d'un cluster classic avec les seules DBU.
- Croire qu'un pool est gratuit à l'arrêt : 0 DBU, mais VM payées.
- Laisser un warehouse en **X-Large** par défaut.
- Confondre **taille** (vitesse d'une requête) et **max clusters** (concurrence).
- Confondre l'auto stop d'un warehouse et l'auto-termination d'un cluster (minimums et défauts différents).
- Dire « Photon = moins cher » ou « Photon = plus cher » : il consomme plus de DBU par heure ; le verdict vient du coût par run.
- Oublier que les DBU affichés incluent déjà les multiplicateurs.
- Penser que le mode standard a un prix par DBU plus bas : même prix, moins de DBU.
- Supposer que le serverless crée des VM dans le managed RG.
- Au FCE : le concept est *pricing unit* et *cost per unit of work*, pas « DBU ».

## Questions flash
1. Que paie-t-on sur un cluster classic ?
<details><summary>Réponse</summary>

Les DBU (Databricks) plus les VM, disques et réseau (Azure, managed RG).
</details>

2. Combien de DBU/h pour un SQL warehouse serverless 2X-Small ? X-Large ?
<details><summary>Réponse</summary>

4 et 80 DBU/h.
</details>

3. Taille par défaut d'un SQL warehouse ?
<details><summary>Réponse</summary>

X-Large.
</details>

4. Auto stop minimal d'un warehouse serverless ?
<details><summary>Réponse</summary>

5 min dans l'UI, 1 min par l'API (défaut 10 min) ; pro et classic : 10 min minimum, 45 par défaut.
</details>

5. Combien de requêtes concurrentes par cluster de warehouse (recommandation) ?
<details><summary>Réponse</summary>

10.
</details>

6. Multiplicateur DBU de Data Quality Monitoring ? de Data Classification ?
<details><summary>Réponse</summary>

2× et 3× (Predictive Optimization : 1×).
</details>

7. Photon double le taux horaire et réduit la durée de 40 % : effet sur le coût par run ?
<details><summary>Réponse</summary>

+20 % (2 × 0,6 = 1,2).
</details>

8. Le mode serverless standard a-t-il un prix par DBU plus bas ?
<details><summary>Réponse</summary>

Non : même SKU, même prix ; il consomme moins de DBU, avec un démarrage de 4 à 6 min.
</details>

9. Un pool coûte-t-il quelque chose quand ses instances sont inactives ?
<details><summary>Réponse</summary>

Pas de DBU, mais les VM restent facturées par Azure.
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/resources/pricing — multiplicateurs, SQL Serverless DBU/h, model serving, foundation models
- https://learn.microsoft.com/en-us/azure/databricks/compute/sql-warehouse/create — taille X-Large, auto stop, 10 requêtes par cluster, recyclage 24 h
- https://learn.microsoft.com/en-us/azure/databricks/compute/serverless/performance-modes — standard vs performance-optimized, 4 à 6 min, `performance_target`
- https://learn.microsoft.com/en-us/azure/databricks/compute/configure — Photon par défaut DBR 9.1 LTS+, autoscaling local storage, pools et tags
- https://docs.databricks.com/aws/en/compute/photon — taux de DBU propre aux instances Photon, Photon inclus sur serverless et warehouses
- https://docs.databricks.com/aws/en/lakehouse-architecture/cost-optimization/best-practices — « not only faster but also cheaper with Photon »
- https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/understand-vm-reservation-charges — remise de reservation sur tout usage de VM `Microsoft.Compute`, pas de reservation pour les Spot VMs
- https://learn.microsoft.com/en-us/azure/databricks/lakehouse-architecture/cost-optimization/best-practices — pools sans DBU, Photon à évaluer, DBU + VM, serverless inclut la VM
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/billing — `billing_origin_product`, `product_features`, SKU partagé
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepay-databricks-reserved-capacity — ratios de prix catalogue, Photon augmente les DBU
