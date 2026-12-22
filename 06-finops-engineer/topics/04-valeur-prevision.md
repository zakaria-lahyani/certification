# Valeur, estimation et prévision
> FinOps Certified Engineer · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-04)

## Le principe
- **En une phrase :** rapporter chaque euro à ce qu'il produit, le chiffrer avant de construire, et donner à l'ingénieur un signal sur lequel il peut agir.
- **L'image à retenir :** une voiture. Le coût total est le plein payé, le coût unitaire la consommation aux 100 km : rouler plus n'est pas grave si la consommation baisse. La prévision est le GPS qui annonce l'arrivée, le budget le plein autorisé.
- **La question à se poser à l'examen :** « Par quelle unité de valeur divise-t-on, et l'équipe peut-elle agir sur ce chiffre **avant** qu'il soit facturé ? »

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Coût total ↑, volume ↑ plus vite | Bonne nouvelle : coût unitaire ↓ (économies d'échelle) |
| Runs de tailles très variables | Coût par To traité avec succès, pas par run (le run n'est pas corrélé) |
| Mois avec achat d'engagement payé d'avance | Numérateur `EffectiveCost` amorti, pas `BilledCost` (pas de pic) |
| Estimer un workload qui n'existe pas encore | Planning & Estimating : calculateur, application similaire, trial run |
| Changement isolé dans un gros système existant | Extrapolation des coûts passés |
| Voir l'impact coût d'un changement IaC au plus tôt | Diff de coût commenté dans la PR, avant le merge |
| Volumes pilotés par le métier (To, commandes) | Prévision driver-based (Run), combinée à rolling et trend |
| Calculer la précision d'une prévision | (Prévision − Réel) ÷ Prévision ; seuil fixé par l'organisation |
| Être prévenu **avant** de dépasser l'enveloppe | Alerte de budget *Forecasted*, avec marge pour le délai des données |
| « Le budget doit arrêter les ressources » | Non : le budget signale ; l'arrêt = automatisation explicite |
| Choisir entre plusieurs configs testées | La moins chère qui respecte le SLA (valeur, pas baisse brute) |
| Design corrigé en PR avant le merge | Cost avoidance avec baseline documentée, pas savings |
| Classer les équipes entre elles | Unit metrics normalisées et tendances, pas les totaux |
| Dashboard destiné aux ingénieurs | Grain ressource, quotidien, propriétaire, action et impact € |

## Fiches détaillées par sujet
- [Unit economics](04-valeur-prevision/01-unit-economics.md) — coût sur unité, formules du Framework, bon dénominateur, jointure coût × télémétrie, `EffectiveCost` amorti, tendance par scope
- [KPIs d'ingénierie](04-valeur-prevision/02-kpis-ingenierie.md) — % conforme tags, Computational Waste, Pipeline Jobs Waste, idle, couverture et ESR, COIN, Cost Visibility Delay, KPIs IA, calculs pas à pas
- [Shift left](04-valeur-prevision/03-shift-left.md) — Planning & Estimating, techniques et calculateurs, cost model WAF, diff de coût IaC en PR (Infracost), trial run, estimé vs réel
- [Prévision](04-valeur-prevision/04-prevision.md) — historique, rolling et trend, driver-based, changements prévus, saisonnalité, Forecast Accuracy et Drift, décomposition volume / coût unitaire
- [Budgets et dashboards](04-valeur-prevision/05-budgets-dashboards.md) — **fiche de référence de la certification pour les budgets** : Azure Cost Management, AWS, Databricks, Google Cloud, alertes réel et prévu, budget en Bicep, propriétaire et marge, dashboard quotidien, showback actionnable
- [Décider](04-valeur-prevision/06-decider.md) — seuils de valeur, analyse marginale, expériences coût/perf, run rate reduction vs savings vs avoidance, benchmark normalisé, decision record

## Ce qu'il faut maîtriser

**Topic officiel du cours FCE : *Data-Driven Decision Making*.** Capabilities du Framework mobilisées (domaine *Quantify Business Value*) : **Unit Economics**, **Planning & Estimating**, **Forecasting**, **Budgeting**, **KPIs & Benchmarking**.
Le fil rouge : relier chaque euro dépensé à de la **valeur**, chiffrer **avant** de construire, et donner à l'ingénieur un signal **qu'il peut actionner**.
Les définitions de base (chaîne Estimer → Prévoir → Budgéter, holdback, escalade, seuils 20/15/12) sont dans la fiche FOCP [Quantify Business Value](../../03-finops-practitioner/topics/04-quantify-business-value.md) : ici, la vue **technique** de l'ingénieur.

### 1. Unit economics côté ingénierie
- **Unit metric = coût (numérateur) ÷ unité d'usage ou de valeur (dénominateur)**, même période, même périmètre. Deux familles : *resource efficiency* (coût par Go, par vCPU, par token, par DBU : levier ingénierie) et *business unit metrics* (coût par client, par transaction, *cost to serve*).
- **Numérateur** : `EffectiveCost` amorti, remises incluses ; **fully loaded** (coûts partagés selon des règles de la Finance) en Walk et Run.
- **Dénominateur** : corrélé au coût, influençable par l'équipe, mesuré automatiquement au même grain, compris par le métier, difficile à truquer. On divise par ce qui a produit de la valeur : runs **réussis**, To **traités**.
- **Jointure coût × télémétrie** : clé commune (tag, `ResourceId`, `job_id` : l'allocation est un prérequis), même grain, même fuseau UTC, même périmètre, périodes **closes** ; émettre le compteur d'usage dès le développement (Crawl).
- **Tendance dans un même scope** : total ↑ et unitaire ↓ = croissance saine ; total ↑ et unitaire ↑ = dérive ; total stable et unitaire ↑ = perte d'efficacité ; un agrégat plateforme peut masquer un job qui dérive.
- **Coût moyen vs marginal** : le glossaire définit le *unit cost* comme un coût **marginal** ; décider d'ajouter un client ou un flux = raisonner en marginal.
- IA : la métrique de valeur est le **coût par résultat réussi** (échecs au numérateur, en distribution) ; *Total Cost of AI* = coût complet rapporté à la valeur.
- Formules à reconnaître (Cost per API Call, Data Value Density, ROI, Time to Breakeven, CPI), exemples chiffrés, maturité : [fiche Unit economics](04-valeur-prevision/01-unit-economics.md).

### 2. KPIs d'ingénierie
La KPI Library ne fixe **presque jamais de cible chiffrée** : la cible vient de l'organisation et durcit avec la maturité. Un bon KPI ingénieur est **actionnable par l'équipe**, au bon grain (ressource, job), avec une **tendance** et un **propriétaire**.

| KPI | Formule | Sens |
|---|---|---|
| % coûts conformes à la politique de tags | Coût effectif conforme ÷ coût effectif total × 100 | ↑ |
| Computational Waste Percentage | (Unités des jobs en échec + idle + *technical spillage*) ÷ unités totales × 100 | ↓ |
| Pipeline Jobs Waste | Coût des jobs Failed / Error / Cancelled / Timed out ÷ coût total des jobs | ↓ en prod |
| COIN | `[1 − (Total Savings Opportunity / Total Cost)] × 100` | ↑ (0-100) |
| Effective Savings Rate | `1 − (Actual Spend with Discounts / Equivalent Spend at On Demand Rate)` | ↑ |
| Cost Visibility Delay | Heure d'affichage du coût − heure de génération | ↓ |
| Forecast Accuracy Rate | `(Forecast − Actual) ÷ Forecast` | Seuil de l'organisation |
| Cost per successful outcome (IA) | Coût de **tous** les runs ÷ runs au niveau de qualité | ↓ |

Couverture des engagements, cost of idle, % Resource Utilization, cost per deployment, délai de remédiation, cache hit rate, model fit, SaaS Unit Cost et calculs pas à pas : [fiche KPIs d'ingénierie](04-valeur-prevision/02-kpis-ingenierie.md).

### 3. Estimer avant de déployer (shift-left)
- **Planning & Estimating** = estimer le coût **et la valeur** d'un workload **avant** qu'il n'existe ; portée surtout par **Engineering**, soutenue par le FinOps. *Shift-Left FinOps* n'est pas une capability : c'est un pattern qui applique plus tôt les capabilities existantes.
- Techniques du Framework : calculateurs (substituer un service), calculateurs carbone, application similaire, extrapolation (changement isolé dans un gros système), phasage, **trial run** (environnement IaC lancé brièvement puis détruit).
- Contrôles le long du SDLC : estimation en fourchette à l'idéation, **cost model** en revue d'architecture (WAF CO:02), trial run, IDE, **diff de coût dans la PR**, budget créé avec la ressource, estimé vs réel au feedback.
- Limites de l'estimation IaC : elle voit les ressources déclarées, pas l'**usage** ; prix publics par défaut ; rien sur ce qui n'est pas en IaC ni sur la valeur. Ce n'est pas une prévision.
- Maturité : Crawl = estimation ponctuelle ; Walk = modèle commun refait à chaque gate ; Run = **une** estimation, avec fourchette et confiance, suit la décision.
- Détail (tableau SDLC, calculateurs Azure et AWS, Infracost, calculs) : [fiche Shift left](04-valeur-prevision/03-shift-left.md).

### 4. Prévoir à partir des drivers d'usage
La prévision = modèle de la dépense future d'un scope, à partir des estimations, de l'historique et des **changements prévus** ; elle sert de **base au budget**.

| Méthode | Principe | Maturité (Framework) |
|---|---|---|
| **Historique** | Prolonger la dépense passée, manuellement | Crawl |
| **Trend-based** | Régression, moyenne mobile (+ saisonnalité si elle existe) | Walk |
| **Rolling** | Re-prévision à cadence régulière sur une fenêtre glissante | Walk |
| **Driver-based** | `Coût = volume du driver prévu × coût unitaire attendu` (+ part fixe) | Run, **combiné** avec rolling et trend |

- **Driver-based = unit economics à l'envers** ; en Run, prévision suivie sur l'usage **amorti et remisé**, avec les opportunités d'optimisation d'usage.
- **Forecast Accuracy Rate** = `(Forecast − Actual) ÷ Forecast` (Spend, Usage, Carbon) ; négatif = réel au-dessus ; **chaque organisation définit son écart acceptable**. **Forecast Drift Rate** = écart entre deux prévisions successives.
- Outils natifs (Azure, AWS), saisonnalité, expiration d'engagement, décomposition volume / coût unitaire : [fiche Prévision](04-valeur-prevision/04-prevision.md).

### 5. Budgets et alertes comme boucle de feedback ingénieur
- Le budget fixe l'**enveloppe** ; la prévision dit si on va la tenir. Alerte sur le **réel** (déjà dépensé) et sur le **prévu** (on va dépasser) ; Azure : `thresholdType` = `Actual` ou `Forecasted`.
- Un budget par équipe, environnement et scope, créé **en IaC avec la ressource**, routé vers l'équipe propriétaire ; chaque seuil a un **propriétaire**, un **délai de réponse** et une **marge** pour le retard des données (Azure : 8 à 24 h, évaluation toutes les 24 h).
- Un budget **ne coupe rien** seul : Azure → action group ; AWS → Budgets actions ; Databricks → blocage seulement pour Unity Gateway et Genie.
- Variance : `(Budget − Actual) ÷ Budget` ; seuils max 20/15/12 % (Crawl/Walk/Run).
- Tout le détail, y compris Azure Cost Management (scopes, 5 seuils, coût non amorti, droits, Bicep), AWS, Databricks et Google Cloud : [fiche Budgets et dashboards](04-valeur-prevision/05-budgets-dashboards.md), **référence de la certification**.

### 6. Dashboards et showback pour ingénieurs
- Le dashboard utile à l'ingénieur : **grain fin** (ressource, job), **quotidien**, **actionnable** (propriétaire, recommandation, impact €/mois), coût unitaire **à côté** des métriques de perf, **dans ses outils** (PR, chat, ticket), avec tendance et anomalies.
- **Showback** (montrer sans facturer) d'abord pour bâtir la confiance ; **chargeback** (imputer au budget) ensuite. KPI associé : **Cost Visibility Delay**.
- Exemple de tuile et showback classé par impact et effort : [fiche Budgets et dashboards](04-valeur-prevision/05-budgets-dashboards.md).

### 7. Décider avec les données
- **Seuil de valeur** par scope (ex. coût par To ≤ 35 €) ; au-delà, revue puis arbitrage. Tant que le revenu marginal > coût marginal, croître est rentable.
- **Expériences coût vs performance** : une seule variable à la fois, mesurer coût par unité **et** métrique de service, choisir la config **la moins chère qui respecte le SLA/SLO** (*Iron Triangle*). Une feature plus chère qui rapporte plus peut être la bonne décision.
- Calculs (seuil relatif au revenu, taille de cluster, A/B) : [fiche Décider](04-valeur-prevision/06-decider.md).

### 8. Reporter : run rate reduction, savings, avoidance
La règle de reporting (savings = baisse visible de la facture, avoidance = dépense future évitée, reportée à part) vit dans [02 — Optimisation de l'usage, § 12 Prioriser et mesurer](02-optimisation-usage.md) ; le sens strict du glossaire (savings = sous le budget), la crédibilité d'une avoidance (baseline **avant** l'action en Walk, validée après coup en Run) et un rapport chiffré sont dans la [fiche Décider](04-valeur-prevision/06-decider.md).

### 9. Benchmarker les équipes
- Comparer des **unit metrics normalisées** et des **tendances**, pas des totaux. Gamification ou incitations possibles, avec KPIs clairement définis, données exactes, objectifs transparents, leadership qui soutient.
- Externe : protéger prix et usage. Scorecard et risques (Goodhart) : [fiche Décider](04-valeur-prevision/06-decider.md).

### 10. Decision record avec le coût
Garder la trace de **pourquoi** une option a été choisie : options avec fourchette et confiance, coût unitaire, hypothèses, avoidance et sa baseline, métriques de suivi, date de revue. Modèle DR-042 et ses calculs : [fiche Décider](04-valeur-prevision/06-decider.md).

## Mind map
```mermaid
mindmap
  root((Data-Driven Decision Making))
    Unit economics
      Coût sur unité
      Bon dénominateur
      Jointure coût télémétrie
      Coût effectif amorti
      Tendance par scope
    KPIs ingénierie
      Conformité des tags
      Waste et idle
      Pipeline Jobs Waste
      Couverture engagements
      COIN
    Shift left
      Calculateurs
      Revue architecture
      Diff IaC en PR
      Trial run mesuré
      Estimé contre réel
    Prévision
      Historique en Crawl
      Rolling et trend en Walk
      Driver based en Run
      Saisonnalité
      Accuracy et drift
    Budgets et dashboards
      Alertes réel et prévu
      Propriétaire et délai
      Vue ressource quotidienne
      Showback actionnable
    Décider
      Seuil de valeur
      Expériences coût perf
      Savings contre avoidance
      Benchmark normalisé
      Decision record
```

## Cheat codes
- **« Total monte, unitaire baisse = on gagne »**
  Contraste à réciter : total ↑ et unitaire ↓ = croissance saine ; total ↑ et unitaire ↑ = dérive.
- **« Runs réussis, To traités »**
  On divise par ce qui a produit de la valeur, pas par ce qui a été lancé.
- **« Pas de tag, pas de jointure »**
  Sans clé commune, le coût ne se joint pas à la télémétrie : l'allocation précède les unit metrics.
- **« Estimer = explorer, prévoir = s'engager »**
  Planning & Estimating explore un workload qui n'existe pas ; Forecasting tient un modèle de dépense qui sert de base au budget.
- **« Le diff de coût vit dans la PR »**
  Shift-left = chiffrer avant le merge, pas lire la facture après coup.
- **« PR évitée = avoidance ; facture qui baisse = run rate »**
  Ce qui n'a jamais été facturé ne baisse pas la facture : on le reporte à part, avec sa baseline.
- **« Moins cher qui tient le SLA »**
  Règle des expériences coût/perf : la moins chère qui respecte l'exigence, pas la plus rapide ni la moins chère tout court.
- **« Le budget sonne, il ne coupe pas »**
  Un budget est une alarme ; couper demande une automatisation explicite (action group, Budgets actions).

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| (Prévision − Réel) ÷ Prévision | Forecast Accuracy Rate ; négatif = réel au-dessus | On divise par la référence |
| (Budget − Réel) ÷ Budget | Variance budget vs réel ; négatif = défavorable | Même règle : la référence au dénominateur |
| 20 / 15 / 12 % | Variance max budget vs réel en Crawl / Walk / Run | Budgeting, pas Forecasting |
| Volume × coût unitaire (+ fixe) | Prévision driver-based | Unit economics à l'envers |
| 5 | Notifications max par budget Azure (et 5 e-mails) | |
| 0,01 % à 1 000 % | Plage de seuil d'un budget Azure | |
| 8 à 24 h / 24 h / ~1 h | Azure : délai des données / évaluation des budgets / e-mail | Marge à prévoir sous 100 % |
| 72 h | Délai possible des données Azure en pay-as-you-go | |
| 3 fois par jour | Mises à jour d'AWS Budgets (8 à 12 h d'écart) | Budgets IA : quelques minutes |
| 4 seuils, 1 000 budgets | Budgets Databricks : seuils mensuels partagés, max par compte | Prix catalogue USD |
| 90 jours | Historique recommandé par Azure pour une prévision annuelle ; lookback max | |
| 1 an | Horizon max de la prévision Azure Cost Analysis | |
| 80 % | Intervalle de prédiction d'AWS Cost Explorer | |
| 3 mois (1 mois en MG) | Plage max en granularité quotidienne dans Cost Analysis | |
| 1 à 3 jours | Trial run (exemple du Framework) | |
| 5 gratuits puis 2 $ | Bill estimates AWS par mois ; workload estimates gratuits | |
| ~5 $/mois | Valeur par défaut Infracost par coût d'usage | |
| 87,66 | COIN de l'exemple officiel : ~12 % d'opportunités | 100 = rien à optimiser |
| Proche de 1 ou moins | Data Value Density : la plateforme coûte autant ou plus qu'elle ne rapporte | |
| CPI > 1 | Mieux que le plan | |
| ~1 mois / 2 jours | Cost Visibility Delay en Crawl / exemple Run (AWS) | |

## Pièges d'examen
- Un coût total en hausse n'est pas un problème en soi : regarder le coût unitaire et la valeur.
- Le **coût par run** peut monter alors que l'efficacité s'améliore (runs plus gros) : vérifier que le dénominateur suit vraiment le coût.
- Diviser par les runs **lancés** au lieu des runs **réussis** cache le gaspillage.
- Utiliser le coût **facturé** (BilledCost) pour les unit economics → pics d'achats d'engagement ; prendre l'**EffectiveCost** amorti, fully loaded en Walk/Run.
- Joindre un coût en UTC à une télémétrie en heure locale, ou une journée de facturation non close → coût unitaire faux.
- La prévision doit intégrer optimisations, expirations d'engagements et lancements, pas seulement la tendance.
- Driver-based apparaît en **Run**, combiné avec rolling et trend ; historique = Crawl.
- La page Forecasting actuelle ne fixe pas de pourcentage d'écart : c'est l'organisation qui le définit (20/15/12 = Budgeting).
- Forecast accuracy et budget variance se divisent par la **référence** (prévision, budget), jamais par le réel.
- Shift-left = chiffrer **pendant la conception et la PR**, pas analyser la facture après coup.
- Une estimation Infracost n'est pas une prévision : elle ignore l'usage réel et les remises négociées.
- Un budget n'est pas un garde-fou bloquant (sauf automatisation explicite) : c'est un signal.
- Seuil réel à 100 % : avec le délai des données, l'alerte arrive après le dépassement.
- Un dashboard mensuel par BU n'aide pas l'ingénieur : il faut grain ressource, fraîcheur, propriétaire, action.
- Créditer une avoidance sans baseline documentée **avant** l'action = Crawl.
- Additionner run rate reduction et avoidance dans un seul chiffre d'« économies ».
- Leaderboard sur la dépense totale = mauvaise idée ; comparer des unit metrics et des tendances.
- « Coût par vCPU » est une resource efficiency metric, pas une business unit metric.
- IA : le « coût par token » est une métrique d'efficacité de ressource ; la métrique de valeur est le **coût par résultat réussi** (échecs inclus au numérateur), et une moyenne seule cache la variabilité entre runs.

## Lab guidé

**Durée : 60 min · Coût : ~0 €** (aucune ressource déployée ; compte Infracost gratuit ; DuckDB local).

### (a) Infracost : estimer puis comparer un changement de SKU (30 min)

Infracost **ne lit pas Bicep/ARM** (formats listés : Terraform, Terragrunt, CloudFormation, AWS CDK, plan JSON Terraform) → on utilise un mini projet Terraform `azurerm`. Aucune ressource n'est créée : Infracost parse le HCL, **sans identifiants cloud**.

1. **Installer** : `choco install infracost` (ou binaire depuis GitHub Releases), puis `infracost version`.
2. **S'authentifier** (clé gratuite) : `infracost auth login` (ou l'assistant `infracost setup`).
3. **Créer** `lab-infracost/main.tf` :

```hcl
terraform {
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.0" }
  }
}
provider "azurerm" {
  features {}
}

resource "azurerm_resource_group" "rg" {
  name     = "rg-finops-lab"
  location = "westeurope"
}

resource "azurerm_service_plan" "api" {
  name                = "asp-finops-lab"
  resource_group_name = azurerm_resource_group.rg.name
  location            = azurerm_resource_group.rg.location
  os_type             = "Linux"
  sku_name            = "P1v3"
}

resource "azurerm_managed_disk" "data" {
  name                 = "disk-finops-lab"
  resource_group_name  = azurerm_resource_group.rg.name
  location             = azurerm_resource_group.rg.location
  storage_account_type = "Premium_LRS"
  create_option        = "Empty"
  disk_size_gb         = 256
}
```

4. **Estimation initiale** : dans `lab-infracost`, `infracost scan --currency EUR --json > ../avant.json` puis `infracost inspect --summary` (requête sur le dernier scan). Noter le coût mensuel par ressource et le total.
5. **Changer le SKU** : `sku_name = "B1"` et `storage_account_type = "StandardSSD_LRS"`, puis `infracost scan --currency EUR --json > ../apres.json` et de nouveau `infracost inspect --summary`.
6. **Calculer le diff** : total après − total avant, en €/mois et en %. Dans une PR, l'intégration CI (`infracost ci setup`, GitHub Actions, GitLab CI, Azure DevOps) poste ce delta en commentaire.
7. **Variante CLI historique (0.10)**, encore présente dans beaucoup de tutoriels et de pipelines :
   `infracost breakdown --path . --format json --out-file infracost-base.json` (sur la branche principale) puis `infracost diff --path . --compare-to infracost-base.json` (sur la branche de travail).
8. **Interpréter** : le diff est une **cost avoidance potentielle** si le changement est fait avant le déploiement ; vérifier que B1 tient la charge (pas de slots, moins de vCPU/mémoire) : la décision dépend du SLA, pas du seul prix.

> La CLI a été refondue (Infracost 2.0 : `scan`, `inspect`, `price`) et ses options évoluent vite : consulter `infracost scan --help`. Bicep n'est pas dans les formats supportés (doc Infracost, décembre 2026).

### (b) Requête de coût unitaire : coût par To et par run sur 3 mois (30 min)

Dans DuckDB (`duckdb` en CLI ou `pip install duckdb`) ou un notebook Databricks SQL :

```sql
CREATE TABLE cost AS SELECT * FROM (VALUES
  ('2026-09', 'bronze_ingest',  'SUCCEEDED', 2850.0),
  ('2026-09', 'bronze_ingest',  'FAILED',     150.0),
  ('2026-09', 'gold_aggregates','SUCCEEDED', 1900.0),
  ('2026-09', 'gold_aggregates','FAILED',     100.0),
  ('2026-10', 'bronze_ingest',  'SUCCEEDED', 3300.0),
  ('2026-10', 'bronze_ingest',  'FAILED',     100.0),
  ('2026-10', 'gold_aggregates','SUCCEEDED', 2150.0),
  ('2026-10', 'gold_aggregates','FAILED',     250.0),
  ('2026-11', 'bronze_ingest',  'SUCCEEDED', 3520.0),
  ('2026-11', 'bronze_ingest',  'FAILED',      80.0),
  ('2026-11', 'gold_aggregates','SUCCEEDED', 2800.0),
  ('2026-11', 'gold_aggregates','FAILED',     400.0)
) t(usage_month, job_name, run_status, effective_cost_eur);

CREATE TABLE job_metrics AS SELECT * FROM (VALUES
  ('2026-09', 'bronze_ingest',   570, 30,  95.0),
  ('2026-09', 'gold_aggregates', 300, 10,  40.0),
  ('2026-10', 'bronze_ingest',   600, 20, 120.0),
  ('2026-10', 'gold_aggregates', 300, 25,  42.0),
  ('2026-11', 'bronze_ingest',   610, 16, 128.0),
  ('2026-11', 'gold_aggregates', 300, 40,  43.0)
) t(usage_month, job_name, runs_succeeded, runs_failed, tb_processed);

WITH c AS (
  SELECT usage_month, job_name,
         SUM(effective_cost_eur) AS total_cost,
         SUM(CASE WHEN run_status <> 'SUCCEEDED' THEN effective_cost_eur ELSE 0 END) AS failed_cost
  FROM cost GROUP BY usage_month, job_name
), u AS (
  SELECT c.*, m.runs_succeeded, m.tb_processed,
         ROUND(c.total_cost / m.tb_processed, 2)   AS cost_per_tb,
         ROUND(c.total_cost / m.runs_succeeded, 2) AS cost_per_successful_run,
         ROUND(100 * c.failed_cost / c.total_cost, 2) AS pipeline_jobs_waste_pct
  FROM c JOIN job_metrics m USING (usage_month, job_name)
)
SELECT *,
       ROUND(100 * (cost_per_tb / LAG(cost_per_tb) OVER (PARTITION BY job_name ORDER BY usage_month) - 1), 1)
         AS cost_per_tb_mom_pct
FROM u ORDER BY job_name, usage_month;
```

Puis le même calcul au niveau plateforme : `SELECT usage_month, SUM(total_cost) / SUM(tb_processed) ...` sur les deux jobs.

**Questions** : (1) Quel job dérive ? (2) Pourquoi le coût par run de `bronze_ingest` monte-t-il alors que son coût par To baisse ? (3) Que montre l'agrégat plateforme ? (4) Quelle action et quelle prévision pour décembre si `bronze_ingest` traite 140 To ?

<details><summary>Résultats attendus et interprétation</summary>

| Mois | Job | Coût total | €/To | €/run réussi | Waste % |
|---|---|---|---|---|---|
| 09 | bronze_ingest | 3 000 | 31,58 | 5,26 | 5,00 |
| 10 | bronze_ingest | 3 400 | 28,33 | 5,67 | 2,94 |
| 11 | bronze_ingest | 3 600 | 28,13 | 5,90 | 2,22 |
| 09 | gold_aggregates | 2 000 | 50,00 | 6,67 | 5,00 |
| 10 | gold_aggregates | 2 400 | 57,14 | 8,00 | 10,42 |
| 11 | gold_aggregates | 3 200 | 74,42 | 10,67 | 12,50 |

Colonne `cost_per_tb_mom_pct` : bronze −10,3 % puis −0,7 % ; gold +14,3 % puis +30,2 %. (Requête testée sous DuckDB.)

Plateforme : 09 = 5 000 ÷ 135 = 37,04 €/To ; 10 = 5 800 ÷ 162 = 35,80 €/To ; 11 = 6 800 ÷ 171 = 39,77 €/To.

1. **gold_aggregates dérive** : volume quasi stable (+7,5 %) mais coût +60 %, coût par To +49 %, waste 5 % → 12,5 % : *runaway cost driver* (retries, cluster changé, petits fichiers, jointure qui explose).
2. Chaque run de `bronze_ingest` traite plus de données (0,17 → 0,21 To/run) : le **coût par run** n'est pas le bon dénominateur pour ce job, le **coût par To** l'est (et il baisse : économies d'échelle).
3. L'agrégat ne monte que de ~7 % sur 3 mois : il **masque** la dérive de gold. D'où l'intérêt du grain job pour l'ingénieur.
4. Action : analyser les échecs de gold (Pipeline Jobs Waste), comparer la config avant/après septembre, fixer un seuil (ex. ≤ 55 €/To). Prévision driver-based bronze : 140 × ~28 €/To ≈ **3 940 €**.

**Version Databricks** (esquisse) : coût = `system.billing.usage` (`usage_metadata.job_id`, `usage_quantity`, `sku_name`) joint à `system.billing.list_prices` sur `sku_name`, `cloud` et la fenêtre de prix (`pricing.default`, **prix catalogue**, pas les remises) ; statut des runs = `system.lakeflow.job_run_timeline` (`result_state`) ; requête complète dans la [fiche KPIs](04-valeur-prevision/02-kpis-ingenierie.md) ; To traités = table d'audit du pipeline ou métriques Delta (`DESCRIBE HISTORY` → `operationMetrics`).
</details>

## Questions d'entraînement

**Q1** *(Data-Driven Decision Making)* — A platform team runs a shared data ingestion service. Some batches are tiny, others are several terabytes. Which unit metric best reflects the team's efficiency over time?
- A. Cost per pipeline run started
- B. Cost per terabyte successfully processed
- C. Total monthly cost of the platform
- D. Cost per employee of the data department

<details><summary>Réponse</summary>**B.** Le coût par To traité avec succès est corrélé au coût, influençable par l'équipe et mesurable automatiquement. A : la taille des runs varie énormément, le coût par run bouge sans lien avec l'efficacité, et les runs lancés incluent les échecs. C : un total ne dit rien de l'efficacité ni de la valeur. D : dénominateur hors du contrôle de l'équipe et non corrélé à l'usage.</details>

**Q2** *(Data-Driven Decision Making, calcul)* — A pipeline cost $12,000 in March for 300 TB processed, and $13,500 in April for 375 TB. What happened to the cost per TB?
- A. It increased by 12.5 %
- B. It decreased by 10 %
- C. It decreased by 25 %
- D. It stayed flat

<details><summary>Réponse</summary>**B.** 12 000 ÷ 300 = 40 $/To ; 13 500 ÷ 375 = 36 $/To → (36 − 40) ÷ 40 = −10 %. A : +12,5 % est la hausse du coût total, pas du coût unitaire. C : +25 % est la hausse du volume. D : faux, l'unitaire baisse : croissance efficace.</details>

**Q3** *(Automation)* — An organization wants engineers to see the cost impact of infrastructure changes as early as possible in the delivery workflow. Where should an IaC cost estimate be produced to have the most influence?
- A. In the monthly showback report after the invoice is received
- B. In the pull request, as an automated comment showing the cost difference before merge
- C. In the quarterly budget review with Finance
- D. In an anomaly detection alert after deployment

<details><summary>Réponse</summary>**B.** Le diff de coût dans la PR intervient avant le merge, quand changer coûte le moins : c'est le shift-left. A : après la facture, la dépense a déjà eu lieu. C : trop tard et trop agrégé pour l'ingénieur. D : la détection d'anomalies est utile mais réactive ; elle arrive après le déploiement.</details>

**Q4** *(Data)* — An engineer wants to compute daily cost per API request by joining billing export data with application request logs. Which issue is most likely to produce incorrect unit costs?
- A. Using a consistent resource tag present in both datasets
- B. Joining billing data in UTC with request logs in local time, including a billing day that is not yet complete
- C. Aggregating both datasets at the same daily grain
- D. Limiting both datasets to the production environment

<details><summary>Réponse</summary>**B.** Fuseaux différents et journée de facturation non close (la donnée de coût arrive en retard) décalent numérateur et dénominateur. A, C, D : ce sont justement les bonnes pratiques de jointure (clé commune, même grain, même périmètre).</details>

**Q5** *(FOCUS)* — Which FOCUS cost column is the most appropriate numerator for unit economics when the organization uses commitment discounts with upfront payments?
- A. BilledCost
- B. ListCost
- C. EffectiveCost
- D. ContractedCost

<details><summary>Réponse</summary>**C.** EffectiveCost amortit les paiements initiaux et intègre les remises : le coût unitaire reflète la consommation réelle sans pics. A : BilledCost montre l'achat initial le mois du paiement, d'où des pics artificiels. B : ListCost est le prix public sans remise. D : ContractedCost applique les prix négociés mais n'amortit pas les engagements.</details>

**Q6** *(Data-Driven Decision Making)* — During code review, an automated comment shows a change would add $2,000 per month. The engineer switches to a cheaper storage tier and the final change adds $500 per month before it is merged. How should the $1,500 per month be reported?
- A. As cost savings, because the monthly bill went down
- B. As cost avoidance, documented against the $2,000 baseline from the review
- C. As a run rate reduction
- D. It should not be reported because nothing was deployed

<details><summary>Réponse</summary>**B.** La dépense évitée n'a jamais existé : c'est de l'avoidance, crédible car la baseline (2 000 $) est documentée avant l'action. A et C : la facture existante n'a pas baissé, il n'y a pas de réduction du run rate. D : l'avoidance se reporte, séparément des savings, avec sa baseline et une validation après coup.</details>

**Q7** *(Data-Driven Decision Making, calcul)* — A driver-based forecast assumed 500 TB at $30 per TB. Actual spend was $16,500. Using the FinOps Forecast Accuracy Rate formula, what is the result?
- A. −10 %
- B. −9.1 %
- C. +10 %
- D. +9.1 %

<details><summary>Réponse</summary>**A.** Prévision = 500 × 30 = 15 000 $ ; (15 000 − 16 500) ÷ 15 000 = −10 % (réel au-dessus de la prévision). B : on a divisé par le réel (1 500 ÷ 16 500). C : signe inversé (convention réel − prévu, pas la formule de la KPI Library). D : division par le réel et signe inversé.</details>

**Q8** *(The Iron Triangle)* — A nightly job must finish within 90 minutes. Tests give: Config X runs 120 min for $40, Config Y runs 60 min for $50, Config Z runs 30 min for $90. Which configuration should the team choose?
- A. Config X, because it is the cheapest
- B. Config Y, because it is the cheapest option that meets the requirement
- C. Config Z, because it is the fastest
- D. Run X and Z alternately to average cost and speed

<details><summary>Réponse</summary>**B.** On choisit la config la moins chère qui respecte l'exigence (90 min). A : X viole l'exigence ; économiser en dégradant le service n'est pas de la valeur. C : Z paie une vitesse que personne n'a demandée (+40 $ par run). D : alterner violerait l'exigence une nuit sur deux.</details>

**Q9** *(Data-Driven Decision Making)* — Which dashboard design best supports engineers in acting on cloud cost?
- A. A monthly PDF of total spend by business unit sent by Finance
- B. Daily, resource-level cost with owner, trend, unit cost next to performance metrics, and actionable recommendations
- C. A real-time view of the organization's total cloud bill only
- D. An annual benchmark of the company against industry peers

<details><summary>Réponse</summary>**B.** L'ingénieur a besoin du grain ressource, d'une donnée fraîche, d'un propriétaire, du contexte (coût unitaire, perf) et d'une action. A : trop tardif et trop agrégé. C : temps réel mais sans grain ni action. D : utile au Leadership, pas actionnable par une équipe au quotidien.</details>

**Q10** *(Data-Driven Decision Making)* — Leadership wants a leaderboard to encourage teams to optimize. Which approach aligns best with FinOps benchmarking guidance?
- A. Rank teams by total monthly spend, lowest first
- B. Rank teams on clearly defined, normalized KPIs such as unit cost trend and waste percentage, with supportive leadership and accurate data
- C. Publish each team's raw invoice lines company-wide
- D. Avoid any internal comparison until data is perfect

<details><summary>Réponse</summary>**B.** Le benchmarking interne exige des KPIs clairement définis, des données exactes et un leadership qui soutient ; la gamification est encouragée sur des métriques normalisées. A : une équipe qui sert plus de clients dépense plus ; classer sur le total pénalise la croissance. C : pas normalisé ni actionnable. D : le Framework dit de ne pas attendre des données parfaites.</details>

## Auto-test
1. Le coût de la plateforme data passe de 40 k€ à 50 k€/mois, le volume traité de 200 To à 400 To. Bonne ou mauvaise nouvelle ?
<details><summary>Réponse</summary>Bonne : le coût par To passe de 200 € à 125 € (−37,5 %). Croissance efficace (économies d'échelle).</details>

2. Quelle méthode de prévision relie le coût aux volumes métier attendus, et à quel niveau de maturité apparaît-elle ?
<details><summary>Réponse</summary>Driver-based (volume prévu × coût unitaire attendu) : niveau Run, combinée avec rolling et trend-based.</details>

3. Prévision 100 k€, réel 92 k€. Forecast accuracy rate selon la formule du Framework ?
<details><summary>Réponse</summary>(100 − 92) ÷ 100 = +8 % : le réel est **en dessous** de la prévision de 8 %. On compare |8 %| au seuil fixé par l'organisation.</details>

4. Trois techniques d'estimation avant déploiement citées par le Framework ?
<details><summary>Réponse</summary>Calculateurs, comparaison avec une application similaire, extrapolation des coûts passés (aussi : calculateurs carbone, phasage des environnements, trial run d'un environnement temporaire en IaC).</details>

5. Pourquoi inclure les coûts partagés dans un coût par client ?
<details><summary>Réponse</summary>Pour obtenir un coût fully loaded réaliste ; sinon le coût unitaire est sous-estimé et fausse les décisions de prix, de build vs buy ou d'architecture.</details>

## Sources
- https://www.finops.org/framework/capabilities/unit-economics/
- https://www.finops.org/framework/capabilities/planning-estimating/
- https://www.finops.org/framework/capabilities/forecasting/
- https://www.finops.org/framework/capabilities/budgeting/
- https://www.finops.org/framework/capabilities/kpis-benchmarking/
- https://www.finops.org/assets/terminology/ (unit cost, savings, run rate reduction, avoidance, showback)
- https://www.finops.org/topic/shift-left-finops/
- https://www.finops.org/wg/finops-kpis/ (FinOps KPI Library)
- https://www.finops.org/kpi/computational-waste-percentage/
- https://www.finops.org/kpi/pipeline-jobs-waste/
- https://www.finops.org/kpi/cost-optimization-index-coin/
- https://www.finops.org/kpi/effective-savings-rate-percentage/
- https://www.finops.org/kpi/percentage-of-csp-cloud-costs-that-are-tagging-policy-compliant/
- https://www.finops.org/kpi/percent-of-compute-spend-covered-by-commitment-based-discounts/
- https://www.infracost.io/docs/
- https://www.infracost.io/docs/features/cli_commands/
- https://github.com/infracost/infracost (Infracost 2.0, formats IaC supportés)
- https://www.infracost.io/blog/infracost-diff (workflow historique `breakdown` / `diff --compare-to`)
- https://learn.microsoft.com/en-us/azure/well-architected/cost-optimization/checklist
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/quick-acm-cost-analysis
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/budgets
- https://docs.aws.amazon.com/cost-management/latest/userguide/pc-concepts.html
- https://aws.amazon.com/about-aws/whats-new/2025/05/aws-pricing-calculator-discounts-purchase-commitments
- https://www.finops.org/wg/finops-for-ai-overview/ (KPIs IA : cost per successful outcome, cache hit rate, model fit)
- https://www.finops.org/wg/total-cost-of-ai-tca/ (Total Cost of AI)
- https://www.finops.org/framework/capabilities/licensing-saas/ (SaaS Unit Cost)
- Fiche FOCP : [Quantify Business Value](../../03-finops-practitioner/topics/04-quantify-business-value.md) (glossaire savings / avoidance, budgeting)

Contenu paraphrasé du FinOps Framework (FinOps Foundation, CC BY 4.0).
