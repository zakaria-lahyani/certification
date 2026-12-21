# Unit economics côté ingénierie — FinOps Certified Engineer
> Fiche détaillée du sujet « Unit economics » de la mind map de [04 — Valeur, estimation et prévision](../04-valeur-prevision.md). Domaine officiel : **Data-Driven Decision Making** (thème du cours FCE) ; capability *Unit Economics* du domaine Framework *Quantify Business Value*.

## L'essentiel en 5 lignes
- **Unit metric = coût (numérateur) ÷ unité d'usage ou de valeur (dénominateur)**, sur la **même période** et le **même périmètre** ; glossaire : *unit cost* = coût alloué à une unité **incrémentale** mesurable, aussi appelé **coût marginal**.
- **Deux familles** : *resource efficiency unit metrics* (coût par Go, par vCPU, par token, par DBU : maîtrise directe de l'ingénierie) et *business unit metrics* (coût par client, par transaction, *cost to serve*) ; la vue la plus actionnable est la **tendance dans un même FinOps Scope**.
- **Numérateur = `EffectiveCost`** (FOCUS : amorti, remises incluses), jamais `BilledCost` (pics d'achat d'engagement) ; en Walk/Run, coût **fully loaded** (coûts partagés selon des règles fixées par la Finance).
- **Bon dénominateur (CIMCT)** : Corrélé au coût, Influençable par l'équipe, Mesuré automatiquement au même grain, Compris par le métier, difficile à Truquer ; on divise par ce qui a produit de la valeur (**runs réussis, To traités**), pas par ce qui a été lancé.
- **Jointure coût × télémétrie** : clé commune (tag, `ResourceId`, `job_id`), même grain temporel et même fuseau (UTC), même périmètre, périodes **closes** ; le Framework (Crawl) recommande d'**émettre le compteur d'usage dès le développement**.

## Coût sur unité

### Définitions officielles
- Capability *Unit Economics* : relier ce que l'organisation dépense en technologie à la **valeur** que cette dépense crée, par des métriques par client, par transaction, par Go, par token, etc.
- Glossaire **Unit Cost** : *« The cost allocated to a defined and measurable incremental unit of a product or service »*, aussi appelé **marginal cost**.
- La page souligne que les coûts unitaires montrent *« why rising costs are not always negative if proportionally more business value is being delivered »*.
- Bases Practitioner (3 blocs d'activités, entrées et sorties) : [fiche FOCP Unit Economics](../../../03-finops-practitioner/topics/04-quantify-business-value/05-unit-economics.md).

### Les deux familles
| Famille (Framework) | Exemples officiels | Exemples data platform | Pour qui |
|---|---|---|---|
| **Resource efficiency** | Coût par Go stocké ou transféré, par vCPU, par siège utilisé, par token | Coût par DBU, par To scanné, par heure de cluster | Ingénierie (maîtrise directe) |
| **Business unit metric** | Coût par tenant, par transaction, *cost to serve*, coût par dossier résolu | Coût par client servi, par rapport livré, par modèle entraîné | Produit, Leadership (signe de maturité) |

- « Coût par vCPU » ou « coût par token » sont des métriques **d'efficacité de ressource**, pas de valeur.
- L'ingénierie (persona Engineering) **définit les leviers contrôlables** derrière les métriques d'efficacité et explique leur effet sur les métriques business.

### Formules du Framework à reconnaître
| Métrique | Formule | Exemple chiffré |
|---|---|---|
| Cost per API Call | `Total API Costs / Number of API Calls` | 1 200 $ ÷ 240 000 = **0,005 $** par appel |
| Cost per GB Stored | `Cloud Storage Costs / Number of GB stored` | Ventilable par colonnes FOCUS (`RegionId`, `SubAccountId`, `ServiceCategory`, `SkuId`) |
| Data Value Density | `Total Business Revenue or Value Index / Total Data Platform TCO` | 1,2 M€ ÷ 0,8 M€ = **1,5** ; ≤ 1,0 = la plateforme coûte plus qu'elle ne rapporte |
| ROI (initiative IA) | `(Financial Benefits – Costs) / Costs × 100` | (50 000 − 20 000) ÷ 20 000 × 100 = **150 %** |
| Time to Breakeven (days) | `Total Cost of AI Service / daily Cost of Alternative solution` | Prévu 1 mois, réel 5 mois : suivre l'écart (coût du retard) |
| CPI | `Earned Value / Effective Cost` ; `Earned Value = Budgeted Cost × % Complete` ; `% Complete = Expected Unit Economic / Actual Unit Economic × 100` | Voir calcul ci-dessous |
| Anomaly-Detected Cost Avoidance | Coût de la dépense imprévue et corrigible × nombre de jours projetés si on n'avait rien fait | 250 €/jour × 20 jours = **5 000 €** |

**CPI pas à pas** : budget 10 000 € pour un pipeline ; coût unitaire attendu 30 €/To, réel 40 €/To.
1. % Complete = 30 ÷ 40 × 100 = **75 %**.
2. Earned Value = 10 000 × 0,75 = **7 500 €**.
3. Coût effectif de la période = 10 000 € → CPI = 7 500 ÷ 10 000 = **0,75** (< 1 : moins bien que le plan).

### Coût moyen vs coût marginal
- Une partie des coûts est **fixe** (cluster toujours allumé, licences, réseau) : le coût **moyen** baisse avec le volume même sans optimisation.
- Exemple : part fixe 2 000 €/mois + 20 €/To variable.
  - 100 To → 4 000 € → coût moyen **40 €/To**.
  - 200 To → 6 000 € → coût moyen **30 €/To** (−25 % sans aucune optimisation).
  - Coût **marginal** = 20 €/To dans les deux cas.
- Ajouter un client qui apporte 10 To/mois coûte **200 €** (marginal), pas 400 € (moyen × volume) : pour décider d'un nouveau flux ou client, raisonner en **marginal** ; pour piloter l'efficacité dans le temps, suivre le coût moyen **et** sa décomposition fixe/variable.

## Bon dénominateur

### Critères (CIMCT)
| Critère | Question à se poser | Contre-exemple |
|---|---|---|
| **Corrélé** | Si le dénominateur double, le coût devrait-il bouger ? | Nombre de tables d'un entrepôt |
| **Influençable** | L'équipe qui reçoit la métrique peut-elle agir dessus ? | Nombre d'employés de l'entreprise |
| **Mesuré automatiquement** | Existe-t-il au même grain que le coût, sans saisie manuelle ? | Estimation trimestrielle sur tableur |
| **Compris** | Le métier sait-il ce qu'il représente ? | « Unités de calcul normalisées internes » |
| **Difficile à truquer** | Peut-on le gonfler sans produire de valeur ? | Nombre de runs (on découpe les runs) |

### Exemples par contexte
| Contexte | Bon dénominateur | Mauvais dénominateur | Pourquoi |
|---|---|---|---|
| Pipeline d'ingestion | To traités (ou lignes valides) | Nombre de runs | Un run peut traiter 1 Go ou 1 To : le coût par run monte mécaniquement si on regroupe les runs |
| Orchestration de jobs | Runs **réussis** | Runs lancés | Compter les échecs flatte le coût unitaire et cache le gaspillage |
| API / microservice | Requêtes servies, transactions | Nombre de pods | Le pod est une ressource (numérateur), pas une unité de valeur |
| SaaS B2B | Client ou tenant **actif** | Clients inscrits | Les inactifs diluent le coût |
| Entrepôt BI | Requêtes ou utilisateurs actifs | Nombre de tables | Pas corrélé à la consommation |
| Plateforme entière | Business driver (commandes, transactions) | Nombre d'employés | Hors du contrôle de l'ingénierie, pas corrélé à l'usage |
| IA générative | Coût par inférence, puis par **résultat** (cas résolu) | Coût par GPU | Partir du token vers le résultat (Framework) |

### Piège du dénominateur qui ne suit pas le coût
`bronze_ingest`, septembre → novembre (données du lab du topic) : coût par To 31,58 → 28,13 €/To (**baisse**), mais coût par run réussi 5,26 → 5,90 € (**hausse**). Chaque run traite plus de données (95 ÷ 570 ≈ 0,17 To/run → 128 ÷ 610 ≈ 0,21 To/run). Le coût par run n'est pas le bon dénominateur pour ce job : il signale une fausse dérive alors que l'efficacité progresse.

### IA : du token au résultat
- *AI FinOps Overview* : `Cost per successful outcome = Total cost of all runs / Runs that meet the quality bar` (exemple officiel : 1 200 $ ÷ 8 000 = **0,15 $**). Les échecs restent au **numérateur** ; reporter en **distribution** car le coût varie d'un run à l'autre.
- *Total Cost of AI (TCA)* : consommation directe (tokens, engagements, sièges) + infrastructure partagée + travail des équipes plateforme + capacités partagées + **gaspillage idle et engagé**, rapportés à la valeur (coût par résultat, ROI). Conseils : commencer par **un produit**, mesurer là où la valeur est revendiquée, sécuriser tôt les métadonnées d'allocation (logs de passerelle, clé d'API par produit), inclure le travail humain.
- Leviers techniques (cache, routage de modèles) : [IA et GenAI](../02-optimisation-usage/08-ia-genai.md).

## Jointure coût et télémétrie

### D'où viennent les deux côtés
| Côté | Source | Exemple |
|---|---|---|
| Numérateur (coût) | Export de facturation FOCUS, export Cost Management, `system.billing.usage` × `list_prices` | `EffectiveCost` par `ResourceId` et par jour |
| Dénominateur (usage, valeur) | Télémétrie opérationnelle : logs de jobs, métriques applicatives, tables d'audit | To traités par `job_id` et par jour |

### Exigences de la jointure
| Exigence | Concrètement |
|---|---|
| **Clé commune** | Tag (`team`, `app`, `pipeline`), `ResourceId`, `job_id`, cluster id. Sans tag ni ID, pas de jointure : l'[allocation](../01-comprendre-couts-allocation/05-allocation.md) est un **prérequis** |
| **Même grain temporel** | Agréger les deux côtés au jour ou au mois |
| **Même fuseau** | FOCUS exige des dates en **UTC** (format ISO 8601 terminé par `Z`, ex. `ChargePeriodStart = 2026-11-01T00:00:00Z`) ; convertir la télémétrie en UTC avant d'agréger |
| **Même périmètre** | Mêmes environnements (prod seule ou tout), mêmes coûts partagés inclus |
| **Périodes closes** | Azure : données disponibles en général sous **8 à 24 h** (EA, MCA), jusqu'à **72 h** en pay-as-you-go ; mois clôturé jusqu'à 72 h après la fin de période. AWS Budgets : mise à jour jusqu'à **3 fois par jour**. La télémétrie est quasi temps réel : comparer des journées closes |
| **Compteur dès le dev** | Crawl : taguer les ressources et émettre un **compteur d'usage (le dénominateur) pendant le développement** pour que la donnée existe plus tard ; le Framework le qualifie de geste le moins cher et le plus rentable |

### Exemple de jointure (SQL, grain mois)
```sql
-- Coût effectif FOCUS joint à la télémétrie des jobs (même clé, même mois UTC)
WITH cost AS (
  SELECT Tags['pipeline']                        AS pipeline,
         date_trunc('month', ChargePeriodStart)  AS month_utc,
         SUM(EffectiveCost)                      AS effective_cost
  FROM focus_export
  WHERE ChargePeriodStart >= TIMESTAMP '2026-10-01 00:00:00'
    AND ChargePeriodStart <  TIMESTAMP '2026-11-01 00:00:00'   -- mois clos
  GROUP BY 1, 2
), usage AS (
  SELECT pipeline,
         date_trunc('month', run_end_utc)        AS month_utc,
         SUM(tb_processed)                       AS tb,
         COUNT(*) FILTER (WHERE status = 'SUCCEEDED') AS runs_ok
  FROM job_telemetry
  GROUP BY 1, 2
)
SELECT c.pipeline, c.month_utc,
       c.effective_cost / u.tb      AS cost_per_tb,
       c.effective_cost / u.runs_ok AS cost_per_successful_run
FROM cost c JOIN usage u USING (pipeline, month_utc);
```
Variante Databricks : coût = `system.billing.usage` (`usage_metadata.job_id`, `usage_quantity`, `sku_name`) joint à `system.billing.list_prices` sur `sku_name`, `cloud` **et la fenêtre de prix** (`price_start_time`, `price_end_time`) ; `pricing.default` = **prix catalogue** (pas les remises) ; statut des runs = `system.lakeflow.job_run_timeline` (`result_state`, compter `DISTINCT run_id`). Détails : [tables système (DE Pro)](../../../02-databricks-de-professional/topics/04-monitoring-alerting/01-tables-systeme.md) et [tables système (FCE)](../06-azure-databricks-finops/05-tables-systeme.md).

### Mini-exemple chiffré (un mois)
Pipeline `orders_silver`, octobre : coût effectif **4 200 €** (DBU + VM + stockage alloués via le tag `pipeline=orders_silver`) ; télémétrie : 700 runs dont 650 réussis, 140 To traités.
1. Coût par To = 4 200 ÷ 140 = **30 €/To**.
2. Coût par run réussi = 4 200 ÷ 650 ≈ **6,46 €**.
3. Les 50 runs échoués ont coûté 300 € → *Pipeline Jobs Waste* = 300 ÷ 4 200 ≈ **7,1 %** ([KPIs](02-kpis-ingenierie.md)).
4. Prévision driver-based de novembre : le métier annonce 160 To → 160 × 30 = **4 800 €** (hors économies d'échelle ; voir [Prévision](04-prevision.md)).

## Coût effectif amorti

### Quelle colonne FOCUS au numérateur
| Colonne | Contenu | Usage pour les unit economics |
|---|---|---|
| `EffectiveCost` | Coût amorti, remises appliquées (achat d'engagement réparti sur la période d'usage) | **Oui** : reflète la consommation réelle, sans pics |
| `BilledCost` | Montant facturé (achat initial le mois du paiement) | Non : rapprochement de facture |
| `ListCost` | Prix public sans remise | Non : sert à mesurer les remises |
| `ContractedCost` | Prix négociés, sans amortissement des engagements | Non |

Bases FOCUS : [FOCUS (FCE)](../01-comprendre-couts-allocation/04-focus.md), [FOCUS (FOCP)](../../../03-finops-practitioner/topics/03-understand-usage-cost/02-focus.md).

### Calcul : l'effet d'un achat d'engagement
Engagement 3 ans payé d'avance **36 000 €** pour le compute d'un pipeline (soit 1 000 €/mois), autres coûts 2 000 €/mois, 100 To/mois.
| Mois | `BilledCost` | Coût par To (billed) | `EffectiveCost` | Coût par To (effectif) |
|---|---|---|---|---|
| M1 (achat) | 36 000 + 2 000 = 38 000 | **380 €/To** | 1 000 + 2 000 = 3 000 | **30 €/To** |
| M2 | 2 000 (usage couvert facturé 0) | **20 €/To** | 3 000 | **30 €/To** |

Avec `BilledCost`, le coût unitaire saute de 380 à 20 €/To : bruit pur. Avec `EffectiveCost`, il est stable et comparable. En FOCUS, seule la ligne d'**achat** d'engagement a un `EffectiveCost` nul ; l'usage couvert porte la part amortie.

### Fully loaded
- Crawl : coût **variable direct** d'une seule catégorie (souvent le cloud public).
- Walk/Run : **fully loaded** = coûts directs + quote-part des coûts partagés (réseau, plateforme, support, licences) selon des **règles d'allocation fixées par la Finance**, et vues **TCO**.
- Exemple : `orders_silver` direct 4 200 € + 10 % d'un socle partagé de 15 000 € = 5 700 € → 5 700 ÷ 140 = **40,71 €/To** (contre 30 €/To en direct). Documenter la règle : sans elle, deux équipes ne sont pas comparables.

## Tendance par scope

### Lecture des tendances (dans un même scope)
| Coût total | Coût unitaire | Lecture |
|---|---|---|
| ↑ | ↓ | **Croissance saine** (économies d'échelle, gains de productivité) |
| ↑ | ↑ | **Dérive** (*runaway cost driver*) à investiguer |
| Stable | ↑ | Perte d'efficacité, même sans dépassement de budget |
| ↓ | ↑ | Volume qui baisse plus vite que les coûts : coûts fixes à revoir |

Exemples :
- 12 000 $ pour 300 To, puis 13 500 $ pour 375 To : 40 → 36 $/To = **−10 %** (le total monte de 12,5 %, le volume de 25 %).
- Plateforme : 40 k€ pour 200 To, puis 50 k€ pour 400 To : 200 → 125 €/To = **−37,5 %** : bonne nouvelle.

### L'agrégat masque la dérive (lab du topic)
| Mois | Job | Coût total | €/To | €/run réussi | Waste % |
|---|---|---|---|---|---|
| 09 | bronze_ingest | 3 000 | 31,58 | 5,26 | 5,00 |
| 10 | bronze_ingest | 3 400 | 28,33 | 5,67 | 2,94 |
| 11 | bronze_ingest | 3 600 | 28,13 | 5,90 | 2,22 |
| 09 | gold_aggregates | 2 000 | 50,00 | 6,67 | 5,00 |
| 10 | gold_aggregates | 2 400 | 57,14 | 8,00 | 10,42 |
| 11 | gold_aggregates | 3 200 | 74,42 | 10,67 | 12,50 |

- Plateforme : 5 000 ÷ 135 = 37,04 → 5 800 ÷ 162 = 35,80 → 6 800 ÷ 171 = **39,77 €/To** : +7 % seulement sur 3 mois.
- `gold_aggregates` : volume +7,5 % (40 → 43 To) mais coût +60 %, coût par To **+49 %**, waste 5 → 12,5 % : *runaway cost driver* (retries, config de cluster changée, petits fichiers, jointure qui explose).
- Leçon : l'ingénieur a besoin du **grain job** ; l'agrégat dilue la dérive d'un job dans la croissance saine d'un autre.

### Maturité
| Niveau | Unit economics |
|---|---|
| **Crawl** | Surtout culturel ; métriques techniques (coût par Go, par vCPU, par token), coût variable direct d'**une** catégorie ; question en revue de conception « combien par Go, pour 1 000 requêtes, par token ? » ; instrumentation plantée pendant le build |
| **Walk** | Produit, Engineering, Leadership construisent leurs métriques avec le Practitioner ; autres catégories ; business metrics (cost to serve) plus fiables ; fully loaded et TCO ; gouvernance des définitions |
| **Run** | Chaque scope opérationnel a ses unit metrics, cohérentes entre catégories et granularités ; fully loaded ; propriétaire ; utilisées tôt pour build vs buy, architecture, placement, migration, sourcing, prix |

Sortie officielle de la capability : des **cibles** d'unit economics (fourchettes, seuils) par scope ; la même métrique peut avoir des cibles différentes selon le scope. Utilisation des seuils pour décider : [Décider](06-decider.md).

## Tableaux de comparaison / de décision
| Situation | Métrique à privilégier |
|---|---|
| Efficacité d'un pipeline à volumes très variables | Coût par To traité avec succès |
| Fiabilité d'une orchestration | Coût par run réussi + *Pipeline Jobs Waste* |
| Décider d'onboarder un client ou un flux | Coût **marginal** par unité |
| Comparer deux équipes | Coût unitaire **fully loaded**, même règle d'allocation, tendance |
| Mois avec achat d'engagement | Numérateur `EffectiveCost` |
| Produit IA | Coût par résultat réussi (échecs au numérateur), en distribution |
| Valeur globale d'une plateforme data | Data Value Density (> 1 souhaité) |

| Question | Réponse rapide |
|---|---|
| Coût total en hausse : problème ? | Regarder le coût unitaire et la valeur d'abord |
| Pas de tag ni d'ID commun ? | Pas de jointure : corriger l'allocation avant tout |
| Journée d'hier dans le calcul ? | Exclure tant que la facturation n'est pas close |
| Coût par run qui monte ? | Vérifier que le dénominateur suit le coût (taille des runs) |

## Pièges d'examen
- Un coût total en hausse n'est pas un problème en soi : regarder le coût unitaire et la valeur.
- Le **coût par run** peut monter alors que l'efficacité s'améliore (runs plus gros) : vérifier que le dénominateur suit vraiment le coût.
- Diviser par les runs **lancés** au lieu des runs **réussis** cache le gaspillage.
- `BilledCost` au numérateur → pics d'achats d'engagement ; prendre l'`EffectiveCost` amorti.
- Joindre un coût en UTC à une télémétrie en heure locale, ou inclure une journée de facturation non close → coût unitaire faux.
- « Coût par vCPU » ou « par token » est une resource efficiency metric, pas une business unit metric.
- Un agrégat plateforme stable peut masquer un pipeline qui dérive : descendre au grain job.
- Coût moyen ≠ coût marginal : avec des coûts fixes, le moyen baisse sans optimisation.
- IA : une moyenne seule cache la variabilité entre runs ; reporter une distribution.

## Questions flash
1. Formule et exemple officiel du *Cost per API Call* ?
<details><summary>Réponse</summary>

`Total API Costs / Number of API Calls` ; 1 200 $ ÷ 240 000 = 0,005 $ par appel.
</details>

2. Pourquoi « par run réussi » plutôt que « par run lancé » ?
<details><summary>Réponse</summary>

Les runs échoués consomment sans produire de valeur ; les compter au dénominateur fait baisser artificiellement le coût unitaire et cache le gaspillage.
</details>

3. Quelle colonne FOCUS au numérateur, et pourquoi ?
<details><summary>Réponse</summary>

`EffectiveCost` : amorti et remises incluses ; `BilledCost` crée des pics le mois d'achat d'un engagement.
</details>

4. Que recommande le Framework en Crawl pour que le dénominateur existe plus tard ?
<details><summary>Réponse</summary>

Taguer les ressources et émettre un compteur d'usage pendant le développement (instrumentation plantée pendant le build).
</details>

5. Cinq critères d'un bon dénominateur ?
<details><summary>Réponse</summary>

Corrélé au coût, influençable par l'équipe, mesuré automatiquement au même grain, compris par le métier, difficile à truquer.
</details>

6. Coût fixe 2 000 €/mois, variable 20 €/To. Coût moyen à 100 To et à 200 To ? Coût marginal ?
<details><summary>Réponse</summary>

40 €/To puis 30 €/To ; marginal 20 €/To dans les deux cas.
</details>

7. Coût total ↑ et coût unitaire ↑ dans le même scope : lecture ?
<details><summary>Réponse</summary>

Dérive (*runaway cost driver*) à investiguer.
</details>

8. Budget 10 000 €, coût unitaire attendu 30 €/To, réel 40 €/To, coût effectif 10 000 €. CPI ?
<details><summary>Réponse</summary>

% Complete = 75 % ; Earned Value = 7 500 € ; CPI = 0,75 (moins bien que le plan).
</details>

9. Data Value Density de 0,9 : signification ?
<details><summary>Réponse</summary>

Valeur ÷ TCO ≤ 1,0 : la plateforme coûte plus qu'elle ne rapporte.
</details>

10. Différence entre Crawl et Run pour le numérateur ?
<details><summary>Réponse</summary>

Crawl : coût variable direct d'une catégorie ; Run : coût fully loaded, cohérent entre catégories, avec propriétaire et règles d'allocation de la Finance.
</details>

## Sources
- https://www.finops.org/framework/capabilities/unit-economics/ — définition, familles, formules (API call, GB stored, Data Value Density, ROI, breakeven, CPI, anomaly-detected avoidance), maturité, compteur d'usage en Crawl, « 1 000 requêtes »
- https://www.finops.org/assets/terminology/ — *Unit Cost* (coût marginal)
- https://www.finops.org/wg/finops-for-ai-overview/ — cost per successful outcome, distributions
- https://www.finops.org/wg/total-cost-of-ai-tca/ — Total Cost of AI
- https://focus.finops.org/focus-specification/ — FOCUS 1.5, colonnes de coût
- https://focus.finops.org/docs/specification/v1-4/attributes/datetime-format/ — dates en UTC, format ISO 8601 avec `Z`
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/understand-cost-mgt-data — délai 8-24 h / 72 h, clôture du mois
- https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html — mise à jour jusqu'à 3 fois par jour
- https://learn.microsoft.com/en-us/azure/well-architected/cost-optimization/cost-model — associer les coûts aux métriques business (coût par client)

Contenu paraphrasé du FinOps Framework (FinOps Foundation, CC BY 4.0).
