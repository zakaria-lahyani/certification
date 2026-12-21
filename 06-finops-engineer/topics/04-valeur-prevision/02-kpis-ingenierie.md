# KPIs d'ingénierie — FinOps Certified Engineer
> Fiche détaillée du sujet « KPIs ingénierie » de la mind map de [04 — Valeur, estimation et prévision](../04-valeur-prevision.md). Domaine officiel : **Data-Driven Decision Making** (thème du cours FCE) ; capability *KPIs & Benchmarking* et FinOps KPI Library.

## L'essentiel en 5 lignes
- La **FinOps KPI Library** donne pour chaque KPI une définition, une **formule**, des sources de données et les capabilities liées, mais **presque jamais de cible chiffrée** : la cible est fixée par l'organisation et durcit avec la maturité.
- **Allocation** : `% coûts conformes à la politique de tags = coût effectif des ressources conformes ÷ coût effectif total × 100` (exige une politique de tags établie) ; son miroir, le % non tagué ou non alloué, doit baisser.
- **Gaspillage data** : *Computational Waste Percentage* = (unités des jobs en échec + idle + *technical spillage*) ÷ unités totales × 100 ; *Pipeline Jobs Waste* = coût des jobs Failed / Error / Cancelled / Timed out ÷ coût total des jobs.
- **Tarif** : couverture des engagements (KPI Library : compute hors Spot, mois précédent), *Effective Savings Rate* = `1 − (dépense réelle remisée ÷ équivalent on-demand)` ; **COIN** = `[1 − (opportunités d'économies ÷ coût total)] × 100`, score 0-100.
- Un bon KPI ingénieur est **actionnable par l'équipe qui le reçoit**, au bon grain (ressource, job), avec une **tendance** et un **propriétaire**.

## Ce qu'est un KPI d'ingénierie
| Qualité | Concrètement | Anti-pattern |
|---|---|---|
| Actionnable | L'équipe contrôle le levier (taille de cluster, auto-termination, retries) | KPI de dépense totale de la BU |
| Bon grain | Ressource, job, cluster, environnement | Total mensuel par centre de coût |
| Tendance | Comparé à la semaine ou au mois précédent | Valeur instantanée sans historique |
| Propriétaire | Une équipe nommée répond du KPI | « Tout le monde » |
| Cible | Fixée par l'organisation, revue avec la maturité | Cible copiée d'un blog |

- Capability *KPIs & Benchmarking* : l'Engineering crée des systèmes qui **émettent automatiquement une télémétrie de benchmarking exacte**, contribue des données d'utilisation, de performance, d'efficacité et de durabilité, signale les problèmes de qualité de données.
- Bases Practitioner : [fiche FOCP KPIs & Benchmarking](../../../03-finops-practitioner/topics/04-quantify-business-value/04-kpis-benchmarking.md). Mesure de l'automatisation elle-même : [Mesure](../05-automatisation-gouvernance/08-mesure.md).

## Pourcentage conforme tags

### Formules
| KPI (KPI Library) | Formule | Sens |
|---|---|---|
| *Percentage of CSP Cloud Costs that are Tagging Policy Compliant* | `(Total Effective Costs Associated with Tagging Policy Compliant CSP Cloud Resources / Total CSP Cloud Effective Costs) × 100`, sur une période | ↑ |
| % coûts non tagués (playbook FinOps) | `(Coûts des ressources non taguées / Coût total) × 100` ; certaines organisations divisent par le coût **taggable** | ↓ |
| % coûts partagés non alloués | `Coût effectif partagé non alloué / Coût effectif total` | ↓ |

- Prérequis : une **politique de tags établie** (quels tags, quelles valeurs autorisées) ; sans elle, « conforme » n'a pas de sens.
- Capability liée : **Allocation** ([Allocation](../01-comprendre-couts-allocation/05-allocation.md)). Pas de tag, pas de jointure, pas d'unit economics ([Unit economics](01-unit-economics.md)).

### Calcul pas à pas
Mois de novembre, coût effectif total **100 000 €** dont 3 000 € non taggables (frais de support, certaines lignes Marketplace).
1. Ressources conformes (tous les tags obligatoires avec des valeurs valides) : 82 000 € → conformité = 82 000 ÷ 100 000 × 100 = **82 %**.
2. Ressources sans aucun tag : 15 000 € → % non tagué = **15 %** sur le total, ou 15 000 ÷ 97 000 = **15,46 %** sur le taggable.
3. Le reste (100 000 − 82 000 − 15 000 − 3 000 = 0 €) : ici aucune ressource partiellement taguée ; sinon elle compte comme **non conforme**.
- Cible typique qui durcit : 80 % en Crawl, 90 % en Walk, 95 % et plus en Run (ordres de grandeur de pratique, non officiels).
- Sur Azure, les tags ne sont pas hérités du groupe de ressources dans les données de coût, sauf activation de l'**héritage de tags** ; un tag n'apparaît que sur les données postérieures à sa pose.

## Waste et idle

### Computational Waste Percentage (KPI Library)
- Formule : `((Unit Consumed by Failed Jobs + Idle Time + Technical Spillage) / Total Compute Units Consumed) × 100`.
- Objet : quantifier la dette technique et l'inefficacité opérationnelle des **plateformes data** ; *technical spillage* = consommation due au surprovisionnement ; *idle* = ressources qui tournent à vide avant l'auto-suspension (la page ne donne pas de définition plus précise).
- Capabilities liées : *Anomaly Management*, *Reporting & Analytics*, *Usage Optimization*.

Calcul : un workspace consomme **10 000 DBU** sur le mois.
| Composante | DBU |
|---|---|
| Jobs en échec | 600 |
| Idle avant auto-termination | 900 |
| Spillage (clusters surdimensionnés, estimé par l'écart à la taille utile) | 500 |
| **Total gaspillé** | **2 000** |

Waste = 2 000 ÷ 10 000 × 100 = **20 %**.

### Cost of idle (pratique, pas dans la KPI Library)
Coût des heures où la ressource est allouée mais sous un seuil d'utilisation.
- Cluster interactif à **6 €/h**, 10 sessions par jour, 20 jours ouvrés = 200 sessions par mois.
- Auto-termination à 120 min : 200 × 2 h = 400 h idle → **2 400 €/mois**.
- Auto-termination à 10 min : 200 × 1/6 h ≈ 33,3 h → **200 €/mois**.
- Écart : **2 200 €/mois** en changeant un paramètre : *run rate reduction* si le cluster tournait déjà à 120 min, *cost avoidance* si le bon réglage est posé avant la mise en service (voir [Décider](06-decider.md)).
- Leviers : auto-termination, scale-to-zero, arrêt planifié ([Allumer si utile](../02-optimisation-usage/03-allumer-si-utile.md)).

### % Resource Utilization
- `Ressource utilisée ÷ ressource provisionnée` (CPU p95, mémoire) ; trop bas = surdimensionné ([Rightsizing](../02-optimisation-usage/02-rightsizing.md)).
- Exemple : 16 vCPU provisionnés, p95 = 4 vCPU → **25 %** : candidat à une taille inférieure, sous réserve des pics et de la mémoire.

## Pipeline Jobs Waste

### Définition
- Formule (KPI Library) : `Pipeline Jobs Waste = (Failed || Error || Cancelled || Timed_out) Job Cost / Total Job Cost`.
- Intention : **baisser le pourcentage en production** ; pas de cible chiffrée.
- Sources : coût des jobs (facturation ou outils de cost management du fournisseur) + **statut** de chaque job.
- Capabilities liées : *Usage Optimization*, *Rate Optimization*.
- Un job en échec est un **coût irrécupérable** : il a consommé, il faudra le relancer.

### Calcul pas à pas
Coût total des jobs de prod en novembre : **12 000 €**.
| Statut | Coût |
|---|---|
| Succeeded | 11 400 € |
| Failed | 300 € |
| Error | 0 € |
| Cancelled | 100 € |
| Timed out | 200 € |

Pipeline Jobs Waste = (300 + 0 + 100 + 200) ÷ 12 000 = 600 ÷ 12 000 = **5 %**.

### Calcul côté Databricks (esquisse)
```sql
-- Coût par statut de run (prix catalogue), mois dernier
WITH run_cost AS (
  SELECT u.usage_metadata.job_id, u.usage_metadata.job_run_id AS run_id,
         SUM(u.usage_quantity * p.pricing.default) AS cost
  FROM system.billing.usage u
  JOIN system.billing.list_prices p
    ON u.sku_name = p.sku_name AND u.cloud = p.cloud
   AND u.usage_start_time >= p.price_start_time
   AND (p.price_end_time IS NULL OR u.usage_start_time < p.price_end_time)
  WHERE u.usage_metadata.job_id IS NOT NULL
    AND u.usage_date >= date_trunc('month', add_months(current_date(), -1))
    AND u.usage_date <  date_trunc('month', current_date())
  GROUP BY ALL
), run_state AS (
  SELECT job_id, run_id, max_by(result_state, period_end_time) AS result_state
  FROM system.lakeflow.job_run_timeline
  WHERE result_state IS NOT NULL
  GROUP BY ALL
)
SELECT ROUND(100 * SUM(CASE WHEN s.result_state IN ('FAILED','ERROR','CANCELLED','TIMED_OUT')
                            THEN c.cost ELSE 0 END) / SUM(c.cost), 2) AS pipeline_jobs_waste_pct
FROM run_cost c JOIN run_state s USING (job_id, run_id);
```
- `pricing.default` = prix catalogue : le ratio reste juste si les remises sont uniformes. Colonnes et pièges des tables système : [tables système](../06-azure-databricks-finops/05-tables-systeme.md).

## Couverture engagements

### Couverture, utilisation, ESR
| KPI | Formule | Lecture |
|---|---|---|
| *Percent of Compute Spend Covered by Commitment Discounts* (KPI Library) | `Compute Cost after Commitment Discount / On-Demand Compute Cost`, compute **hors Spot**, **mois précédent**, données CSP (formule telle que publiée) | La définition usuelle : dépense éligible couverte ÷ dépense éligible |
| Utilisation des engagements | Engagement consommé ÷ engagement acheté | Sous-utilisation = argent perdu |
| *Effective Savings Rate* (KPI Library) | Option 1 : `(CB Discount Savings − Cost to achieve CB Discount Savings) / Compute On-Demand Equivalent Spend` ; Option 2 : `1 − (Actual Spend with Discounts / Equivalent Spend at On Demand Rate)` | ↑ ; mesure le **résultat réel** des remises |

### Calcul
Compute du mois (hors Spot) : équivalent on-demand **100 000 €**.
1. Usage couvert par des engagements : 70 000 € en équivalent on-demand → couverture usuelle = **70 %**.
2. Engagement horaire acheté 50 €/h, consommé en moyenne 46 €/h → utilisation = **92 %**.
3. Dépense réelle avec remises : 72 000 € → ESR = 1 − 72 000 ÷ 100 000 = **28 %**.
4. Vérification option 1 : remises obtenues 30 000 €, coût pour les obtenir (engagement inutilisé) 2 000 € → (30 000 − 2 000) ÷ 100 000 = **28 %**.
- Règle : **couverture et utilisation s'équilibrent** ; viser 100 % de couverture fait chuter l'utilisation quand l'usage baisse. On optimise l'usage **avant** d'engager la base stable, sans attendre une optimisation parfaite.
- Détails des métriques tarifaires : [Métriques tarif](../03-optimisation-tarif/03-metriques.md).

## COIN

### Définition et exemple officiel
- *Cost Optimization Index* : `COIN Score = [1 − (Total Savings Opportunity / Total Cost)] × 100`, score de **0 à 100** (↑), présenté comme un repère objectif d'efficacité ; pas de cible officielle.
- Exemple officiel (*Team Rocket*) : coût total 500 $ ; opportunités : stockage legacy 20 $, CPU sous-utilisé (p95 à 25 %) 16,67 $, réseau 25 $ → total **61,67 $**.
- COIN = (1 − 61,67 ÷ 500) × 100 = (1 − 0,1233) × 100 ≈ **87,66** (valeur de la page) : environ **12 %** de gaspillage identifié.
- Capabilities liées : *Usage Optimization*, *Rate Optimization*.

### Usage côté ingénierie
- Agréger les recommandations (rightsizing, orphelins, tiers de stockage) par équipe : COIN par équipe = score comparable entre équipes de tailles différentes (c'est un ratio).
- Limite : dépend de la **qualité des recommandations** ; un outil qui en détecte moins donne un meilleur score.

## Les autres KPIs du topic
| KPI | Formule | Lecture / repère |
|---|---|---|
| **Tendance du coût unitaire** | (Coût unitaire M − M-1) ÷ M-1 | ↓ ou stable à volume croissant ; bronze : 28,33 → 28,13 €/To = **−0,7 %** |
| **Cost per deployment** (pratique) | Coût CI/CD + environnements éphémères ÷ nombre de déploiements | (1 800 + 2 700) ÷ 300 = **15 €** par déploiement |
| **Cost Visibility Delay** (KPI Library) | `Time of Displaying Cost − Time of Cost Generation` | Crawl : environ **un mois** ; Run : aussi vite que le CSP fournit une donnée exacte (exemple de la page : AWS = 2 jours) |
| **Forecast Accuracy Rate** (Spend, Usage, Carbon) | `(Forecast − Actual) ÷ Forecast` | Seuil défini par l'organisation ([Prévision](04-prevision.md)) |
| **% Variance Budget vs Actual** | `(Budget − Actual) ÷ Budget` | Négatif = défavorable ([Budgets](05-budgets-dashboards.md)) |
| **Délai de remédiation** (pratique) | Date d'action − date de détection d'une recommandation | ↓ ; suivre la médiane |
| **SaaS Unit Cost** (*Licensing & SaaS*) | Coût SaaS total ÷ unités consommées | 24 000 € ÷ 400 sièges actifs = **60 €** |

Exemple *Cost Visibility Delay* : coût généré le 3 nov. à 10 h UTC, visible dans le dashboard de l'équipe le 4 nov. à 18 h UTC → **32 h**.

### KPIs IA (paper *FinOps for AI Overview*, exemples illustratifs)
| KPI | Formule | Exemple officiel |
|---|---|---|
| Cost per inference | `Total inference cost / Number of inference requests` | 5 000 $ ÷ 100 000 = **0,05 $** |
| Cost per million tokens | `Total token cost / (Tokens used / 1 000 000)` | 2 500 $ ÷ 500 = **5 $** |
| Cost per successful outcome | `Total cost of all runs / Runs that meet the quality bar` | 1 200 $ ÷ 8 000 = **0,15 $** |
| Cache hit rate | `Cache reads / (Cache reads + Cache writes + Uncached input)` | 6M ÷ (6M + 1M + 3M) = **60 %** |
| Model fit | `Requests on overqualified models / Total requests` | 12 000 ÷ 60 000 = **20 %** (↓) |

Le paper demande de reporter ces KPIs en **distributions** car le coût varie d'un run à l'autre (médiane et p95 sont un choix de pratique). Leviers : [IA et GenAI](../02-optimisation-usage/08-ia-genai.md).

## Tableaux de comparaison / de décision
| Symptôme | KPI à regarder en premier |
|---|---|
| Impossible de calculer un coût par équipe | % conforme tags, % non alloué |
| Beaucoup de relances de jobs | Pipeline Jobs Waste |
| Clusters qui tournent la nuit | Cost of idle, Computational Waste |
| Engagements achetés mais facture peu changée | Utilisation, ESR |
| Direction veut un score unique d'efficacité par équipe | COIN |
| Alertes qui arrivent trop tard | Cost Visibility Delay |
| Produit IA cher et variable | Cost per successful outcome, model fit, cache hit rate |

| KPI | Sens souhaité | Cible officielle ? |
|---|---|---|
| % conforme tags | ↑ | Non |
| Computational Waste % | ↓ | Non |
| Pipeline Jobs Waste | ↓ en prod | Non |
| Couverture | Équilibre avec l'utilisation | Non |
| ESR | ↑ | Non |
| COIN | ↑ (0-100) | Non |
| Cost Visibility Delay | ↓ | Non (repères Crawl / Run seulement) |

## Pièges d'examen
- Chercher la « cible officielle » d'un KPI : la KPI Library n'en fixe presque jamais ; c'est l'organisation qui la fixe.
- Le % conforme tags se calcule sur l'**EffectiveCost**, pas sur le nombre de ressources.
- Une ressource partiellement taguée n'est pas conforme.
- *Pipeline Jobs Waste* inclut **Cancelled** et **Timed out**, pas seulement Failed.
- *Computational Waste* additionne trois composantes (échecs, idle, spillage), pas seulement les échecs.
- Maximiser la couverture sans regarder l'utilisation = engagements perdus.
- COIN 87,66 ne veut pas dire « 87,66 % d'économies » : il reste ~12 % d'opportunités identifiées.
- Un KPI au niveau de la BU n'est pas un KPI ingénieur : pas actionnable par l'équipe.
- IA : le coût par token mesure l'efficacité de ressource ; la valeur se lit au coût par résultat réussi.

## Questions flash
1. Formule du % de coûts conformes à la politique de tags ?
<details><summary>Réponse</summary>

Coût effectif des ressources conformes ÷ coût effectif total × 100, sur une période ; exige une politique de tags établie.
</details>

2. Statuts comptés dans *Pipeline Jobs Waste* ?
<details><summary>Réponse</summary>

Failed, Error, Cancelled, Timed out ; divisés par le coût total des jobs.
</details>

3. Trois composantes du *Computational Waste Percentage* ?
<details><summary>Réponse</summary>

Unités consommées par les jobs en échec, temps idle, *technical spillage* (surprovisionnement).
</details>

4. Coût total 500 $, opportunités 61,67 $ : COIN ?
<details><summary>Réponse</summary>

(1 − 61,67 ÷ 500) × 100 ≈ 87,66.
</details>

5. Équivalent on-demand 100 000 €, dépense réelle 72 000 € : ESR ?
<details><summary>Réponse</summary>

1 − 0,72 = 28 %.
</details>

6. Périmètre du KPI de couverture compute de la KPI Library ?
<details><summary>Réponse</summary>

Compute hors Spot, mois précédent, données de facturation du CSP.
</details>

7. Formule du *Cost Visibility Delay* et repère Crawl ?
<details><summary>Réponse</summary>

Heure d'affichage du coût − heure de génération du coût ; environ un mois en Crawl.
</details>

8. Cache reads 6M, writes 1M, entrées non cachées 3M : cache hit rate ?
<details><summary>Réponse</summary>

6 ÷ (6 + 1 + 3) = 60 %.
</details>

9. Coût de jobs 12 000 €, dont 300 € failed, 100 € cancelled, 200 € timed out : Pipeline Jobs Waste ?
<details><summary>Réponse</summary>

600 ÷ 12 000 = 5 %.
</details>

10. Quatre qualités d'un bon KPI ingénieur ?
<details><summary>Réponse</summary>

Actionnable par l'équipe, au bon grain, avec une tendance, avec un propriétaire.
</details>

## Sources
- https://www.finops.org/wg/finops-kpis/ — FinOps KPI Library
- https://www.finops.org/kpi/percentage-of-csp-cloud-costs-that-are-tagging-policy-compliant/ — formule, capability Allocation
- https://www.finops.org/wg/percentage-of-costs-associated-with-untagged-csp-cloud-resources/ — % non tagué, dénominateur taggable
- https://www.finops.org/kpi/computational-waste-percentage/ — formule, capabilities liées
- https://www.finops.org/kpi/pipeline-jobs-waste/ — formule, intention en production
- https://www.finops.org/kpi/percent-of-compute-spend-covered-by-commitment-based-discounts/ — formule, hors Spot, mois précédent
- https://www.finops.org/kpi/effective-savings-rate-percentage/ — deux formules de l'ESR
- https://www.finops.org/kpi/cost-optimization-index-coin/ — formule, exemple Team Rocket
- https://www.finops.org/kpi/cost-visibility-delay/ — formule, repères Crawl et Run
- https://www.finops.org/framework/capabilities/kpis-benchmarking/ — responsabilités Engineering
- https://www.finops.org/wg/finops-for-ai-overview/ — KPIs IA et exemples
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/understand-cost-mgt-data — tags dans les données de coût

Contenu paraphrasé du FinOps Framework (FinOps Foundation, CC BY 4.0).
