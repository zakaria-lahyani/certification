# KPIs & Benchmarking — FinOps Certified Practitioner
> Fiche détaillée du sujet « KPIs and Benchmarking » de la mind map de [04 — Quantify Business Value](../04-quantify-business-value.md). Domaine officiel : **Quantify Business Value** (domaine 2 du FinOps Framework ; capability *KPIs & Benchmarking*, ex-*Benchmarking*).

## L'essentiel en 5 lignes
- **Définition** : *using KPIs to evaluate optimization, performance, and business value across diverse technology categories* (Cloud, SaaS, Data Cloud Platforms, on-premises), tous les **FinOps Scopes** et face aux **pairs** ; des **KPIs bien définis** sont la base de tout benchmark.
- **Interne** = comparer équipes, produits, scopes (KPIs clairs, objectifs transparents, données exactes, leadership qui soutient, **gamification** possible) ; **externe** = comparer avec des organisations pairs en **protégeant** prix, usage et infos commerciales sensibles.
- **3 blocs** : *Determine Organizational Benchmarks* · *Align KPIs and Benchmarks with Organizational Strategy* · *Drive Continuous Improvement Through Benchmarking Insights* ; **pas de donnée parfaite** : affiner en continu.
- **Avoidance** = dépense **future** évitée, *not a reduction from the existing run rate* ; une revendication crédible exige **baseline contrefactuelle documentée**, hypothèses de demande stables, preuve de l'intervention, horizon de temps, **validation après coup**.
- **2026** : renommée de *Benchmarking* en **KPI & Benchmarking** : un benchmark n'a de sens qu'avec des **KPIs alignés sur les catégories technologiques** et le contexte business de chaque **scope** ; formules dans la **FinOps KPI Library**.

## Définition et place dans le framework
- Le benchmarking compare des **KPIs** de valeur et d'optimisation technologiques, **en interne** (équipes, scopes) et **en externe** (organisations qui utilisent la technologie de façon comparable).
- Le Practitioner travaille avec **Leadership, Product et Engineering** pour définir les KPIs sur tous les scopes et catégories.
- Le benchmarking est **une composante** de l'évaluation de la valeur technologique, **pas le seul** mécanisme.
- L'**information parfaite** est rarement disponible : affiner les benchmarks en continu et **décider avec les données disponibles**.
- Changement **2026** : *« Updated to reflect that meaningful benchmarking requires the definition of KPI metrics aligned to specific technology categories »* ; les KPIs sont rattachés au contexte business de chaque **scope** ([fiche Scopes](../01-principes-scopes-personas/03-scopes.md)), pas à des valeurs par défaut propres au cloud.

### Les 3 blocs d'activités
| Bloc | Activités |
|---|---|
| **Determine Organizational Benchmarks** | Identifier, définir et **documenter** des KPIs couvrant **coût, performance, efficacité, durabilité**, actionnables ; établir des benchmarks **internes** (équipes, produits, scopes) ; identifier et suivre des benchmarks **externes** (pairs, bonnes pratiques) |
| **Align KPIs and Benchmarks with Organizational Strategy** | Avec **Leadership et Finance**, relier les KPIs à la stratégie et aux attentes exécutives ; **gouvernance** de revue et de mise à jour régulière ; restituer en **récits de niveau exécutif** |
| **Drive Continuous Improvement Through Benchmarking Insights** | Transformer les écarts en **recommandations priorisées** ; fixer avec Leadership et Finance des **cibles d'amélioration** et des responsabilités ; suivre et rapporter la progression (**trajectoire de maturité**, position face aux pairs) |

### Entrées et sorties officielles
| Entrées | Sorties |
|---|---|
| **Unit Economics** : quels KPIs donnent le benchmark le plus parlant ([fiche](05-unit-economics.md)) | **Forecasting** : tendances de KPIs et benchmarks pour les projections ([fiche](02-forecasting.md)) |
| **Reporting & Analytics** : dashboards et rapports ([fiche](../03-understand-usage-cost/05-reporting-analytics.md)) | **Usage** et **Rate Optimization** : opportunités mises en avant pour **prioriser** |
| **Données externes** : pairs, analystes, communauté FinOps Foundation | **Rapports** Leadership et Finance : preuves d'efficacité pour l'investissement |
| **Data Ingestion** : coût, utilisation, performance, carbone **normalisés** (ex. **FOCUS**) | **Documentation méthodologique** des KPIs, affinée en continu |
| Domaine **Understand Usage & Cost** : visibilité, allocation, reporting → **baselines** | |
| **Leadership et Finance** : stratégie, objectifs, priorités financières | |

- Le domaine recommande : *« Leverage FOCUS to standardize unit economics and KPIs »* ([fiche FOCUS](../03-understand-usage-cost/02-focus.md)).

## Internal teams compared (benchmarking interne)
### Conditions d'efficacité (page officielle)
- **Définitions de KPIs claires**.
- **Objectifs transparents**.
- **Collecte et reporting de données exacts**.
- **Leadership qui soutient**.
- Bonus : **gamification** ou programmes d'**incitation** qui récompensent les bons comportements des personas.

### Exemple de calcul — comparer trois équipes
Un KPI brut (dépense totale) ne se compare pas entre équipes de tailles différentes : il faut **normaliser** par une unité.

| Équipe | Dépense mensuelle | Unité de valeur | KPI = coût ÷ unité |
|---|---|---|---|
| Paiements | 140 000 € | 3 500 000 transactions | 140 000 ÷ 3 500 = **40 €** / 1 000 tx |
| Recherche | 90 000 € | 1 500 000 requêtes | 90 000 ÷ 1 500 = **60 €** / 1 000 req. |
| Catalogue | 45 000 € | 1 800 000 pages vues | 45 000 ÷ 1 800 = **25 €** / 1 000 pages |

- Ces trois KPIs ont des **unités différentes** : on ne les classe pas entre eux. Le benchmark interne pertinent compare des **équipes qui partagent un KPI** (deux équipes « Recherche » de deux BU) ou la **tendance** de chaque équipe.
- KPI commun à toutes les équipes, par exemple un **taux de couverture par engagement** ou un **% de coût alloué** : là, le classement interne a du sens.

| Équipe | Dépense éligible | Couverte par engagement | Couverture |
|---|---|---|---|
| Paiements | 100 k€ | 82 k€ | 82 ÷ 100 = **82 %** |
| Recherche | 60 k€ | 39 k€ | 39 ÷ 60 = **65 %** |
| Catalogue | 30 k€ | 27 k€ | 27 ÷ 30 = **90 %** |

- Lecture : Recherche est en retard → recommandation priorisée vers **Rate Optimization** ([fiche](../05-optimize-usage-cost/03-rate-optimization.md)) ; un tableau de classement mensuel (gamification) incite à rattraper.

### Maturité (page officielle)
| Niveau | Indicateurs |
|---|---|
| **Crawl** | KPIs **larges** (organisation) ou **très techniques**, pas définis de façon cohérente ni alignés sur le business ; comparaisons **informelles** entre équipes ; activités **manuelles, ad hoc, périodiques** ; peu de visibilité hors des personas FinOps cœur ; benchmarking externe **émergent**, sans processus ; **avoidance affirmée sans baseline** ni contrefactuel |
| **Walk** | Jeu de KPIs plus large, **documenté** : **coût, performance, efficacité, durabilité** ; mécanismes de comparaison interne entre scopes et catégories, KPIs **standardisés** ; **self-service** pour se comparer aux pairs ; échange **sélectif** de benchmarks externes par canaux de confiance ; **baseline et contrefactuel documentés avant** de créditer une avoidance |
| **Run** | Jeu de KPIs **curé**, activement géré, benchmarké au niveau **équipe, produit, organisation et secteur** ; reporting interne **automatisé**, self-service, avec **programmes d'incitation** ; **réseaux de pairs** de confiance ; contribution aux **Working Groups** de la FinOps Foundation ; benchmarking intégré au **reporting exécutif** et à la planification stratégique ; méthodes affinées ; **baselines validées face aux résultats** après action, l'écart nourrissant les standards d'estimation |

## External protect data (benchmarking externe)
- À faire **avec précaution** pour **protéger les prix, l'usage et les autres informations commercialement sensibles**.
- Difficulté : beaucoup d'organisations **refusent de partager** des données détaillées publiquement → un benchmark externe approfondi est difficile.
- **Sources** officielles :
  - partage **informel** entre pairs dans la **communauté FinOps Foundation** ;
  - données **State of FinOps** (**data.finops.org**) sur les pratiques et la performance d'autres pratiques FinOps ;
  - **analystes**, grands **intégrateurs**, **fournisseurs** de services, qui peuvent partager des informations **agrégées** ou résumées.
- Usage par la **Finance** : avec le Practitioner et **Procurement**, utiliser les benchmarks externes dans les **négociations** fournisseurs et décisions commerciales.

### Interne vs externe
| | **Interne** | **Externe** |
|---|---|---|
| Compare | Équipes, produits, scopes | Organisations pairs, secteur |
| Conditions | KPIs clairs, objectifs transparents, données exactes, leadership | **Protéger** prix, usage, infos sensibles ; données **agrégées** ; canaux de confiance |
| Leviers | **Gamification**, incitations | Communauté, State of FinOps, analystes, Working Groups (Run) |
| Maturité | Crawl : informel → Run : automatisé, self-service | Crawl : émergent → Walk : sélectif → Run : réseaux de pairs, contribution |

### Exemple de lecture prudente d'un benchmark externe
Une enquête de pairs donne une **couverture médiane par engagement** de 70 % dans le secteur ; l'organisation est à (82 + 39 + 27) ÷ (100 + 60 + 30) = 148 ÷ 190 = **77,9 %**.
- Conclusion correcte : « nous sommes **au-dessus de la médiane** de cet échantillon, à confirmer selon le mix de workloads » ; ce n'est **pas** une cible absolue.
- Conclusion fausse : « nous devons viser 100 % » (un engagement sur de l'usage variable crée du **gaspillage**).

## KPI Library (les KPIs)
- La **FinOps KPI Library** (catalogue) donne pour chaque KPI : **définition**, **formule**, parfois un **exemple**, **sources de données**, **capabilities liées**. La page capability elle-même ne donne **aucune formule** et renvoie au catalogue.
- Un bon KPI : **actionnable**, aligné sur un objectif, avec **propriétaire**, **cible** et **cadence** de revue.

### KPIs du domaine à connaître
| KPI | Formule | Capability |
|---|---|---|
| Forecast Accuracy Rate (Spend) | (Forecast − Actual) ÷ Forecast | Forecasting |
| Forecast Drift Rate | (Nouvelle − Ancienne) ÷ Ancienne | Forecasting |
| % Variance Budgeted vs Actual | (Budget − Actual) ÷ Budget | Budgeting |
| % Variance Budgeted vs Forecasted | (Budget − Forecast) ÷ Budget | Budgeting |
| CSP Cloud Budget Burn Rate | Dépense réelle ÷ période | Budgeting |
| Cost per API Call | Coût API ÷ nombre d'appels | Unit Economics |
| Cost per GB Stored | Coût stockage ÷ Go stockés | Unit Economics |
| Data Value Density | Valeur ou revenu ÷ TCO de la data platform | Unit Economics |
| AI Initiative ROI | (Bénéfices − Coûts) ÷ Coûts × 100 | Unit Economics |
| CPI | Earned Value ÷ Effective Cost | Tout le domaine |
| Anomaly-Detected Cost Avoidance | Coût de la dépense imprévue corrigeable × jours projetés | Anomaly Management |
| Effective Savings Rate | 1 − (dépense avec remises ÷ dépense équivalente au tarif on-demand) | Rate Optimization |

Détails et exemples : [Forecasting](02-forecasting.md), [Budgeting](03-budgeting.md), [Unit Economics](05-unit-economics.md), [Savings vs Avoidance](06-savings-vs-avoidance.md).

### Fiche KPI type (sur le modèle de la KPI Library)
| Champ | Exemple : coût par 1 000 requêtes de recherche |
|---|---|
| **Définition** | Coût cloud alloué au service de recherche, ramené au volume de requêtes servies |
| **Formule** | EffectiveCost alloué au scope ÷ (requêtes ÷ 1 000) |
| **Sources de données** | Facturation au format FOCUS (EffectiveCost, tags d'allocation) ; télémétrie applicative (requêtes) |
| **Propriétaire** | Product owner « Recherche » ; Engineering pour la télémétrie |
| **Cible** | 50 € dans 2 trimestres (fixée avec Leadership et Finance) |
| **Cadence de revue** | Mensuelle en revue d'exploitation ; trimestrielle avec le Leadership |
| **Capabilities liées** | Unit Economics, Usage Optimization, Rate Optimization |

### Exemple — benchmark interne dans le temps
Deux équipes « Recherche » (BU France et BU Espagne) partagent le même KPI.

| Trimestre | France (€ / 1 000 req.) | Espagne (€ / 1 000 req.) |
|---|---|---|
| T1 | 60 | 48 |
| T2 | 56 | 47 |
| Évolution | (56 − 60) ÷ 60 = **−6,7 %** | (47 − 48) ÷ 48 = **−2,1 %** |

- Espagne reste **moins chère en niveau**, France **progresse plus vite** : un benchmark utile regarde **les deux** (niveau et tendance) et cherche la pratique qui explique l'écart (cache, modèle d'instance), plutôt que de désigner un « perdant ».

### Exemple — transformer un écart en action (bloc 3)
KPI « coût par 1 000 requêtes » de l'équipe Recherche : 60 € ; cible fixée avec Leadership et Finance : 50 € dans 2 trimestres.
1. Écart = (60 − 50) ÷ 60 = **16,7 %** à gagner.
2. Volume 1,5 M requêtes/mois → dépense cible = 1 500 × 50 = **75 000 €** à volume constant, soit 15 000 €/mois de moins.
3. Recommandations priorisées : rightsizing (Usage Optimization), couverture d'engagement de 65 % → 80 % (Rate Optimization).
4. Suivi trimestriel du KPI face à la cible, avec un **propriétaire** nommé.

### Personas
| Persona | Rôle |
|---|---|
| **FinOps Practitioner** | Traduit stratégie et priorités en **KPIs benchmarkables** ; gère les programmes internes ; **capture baseline, intervention et preuves de résultat**, en séparant avoidance, savings et cost reduction ; benchmark externe via communauté, pairs, analystes ; restitue aux personas |
| **Leadership** | Définit et **défend** un jeu de KPIs curé ; **sponsorise** les programmes ; relations avec pairs et communauté ; intègre le benchmark à la gouvernance ; reconnaît les équipes qui progressent |
| **Finance** | Donne le **contexte financier** ; aligne KPIs sur budget et investissements ; modélise les **unit economics** ; intègre le benchmark au budget, à la prévision et à l'analyse d'écart ; utilise les benchmarks externes en **négociation** avec Procurement |
| **Product** | KPIs de ses produits (usage réel, efficacité, valeur) ; les intègre à la **roadmap** ; traduit l'efficacité en **récit de valeur** pour le Leadership |
| **Engineering** | Conçoit des systèmes qui **émettent automatiquement** une télémétrie exacte (utilisation, performance, efficacité, durabilité) ; fournit des données comparables ; corrige la qualité des données |

### Mesures de succès
- Jeu de KPIs **curé et documenté** sur tous les scopes et catégories ; toutes les équipes participent ; comparaison externe par canaux gouvernés.
- KPIs reliés aux objectifs ; benchmarks qui **influencent les investissements** ; couverture et qualité des données en hausse.
- Restitution **self-service** ; amélioration **mesurable** face aux cibles et aux pairs ; incitations qui **changent réellement** les comportements.

## Avoidance needs baseline (résumé)
- **Cost avoidance** : dépense **future** évitée ; **pas** une baisse du *run rate* existant (ça, ce sont des **savings**).
- **Shift Left** : définir la **baseline contrefactuelle avant** l'intervention, au lieu de justifier un chiffre après coup.
- 5 exigences d'une revendication crédible : **baseline contrefactuelle documentée** · hypothèses de **demande et de service** cohérentes · **preuve de l'intervention** · **horizon de temps** défini · **validation après action**.
- Maturité : Crawl = avoidance **sans baseline** ; Walk = baseline **avant** de créditer ; Run = baseline **validée** face aux résultats.
- Développement complet, calculs et classements : [Savings vs Avoidance](06-savings-vs-avoidance.md).

## Tableaux de comparaison / de décision
| Énoncé | Réponse |
|---|---|
| « Comparer notre coût par client avec d'autres entreprises du secteur » | Benchmark **externe**, données **agrégées**, infos sensibles protégées |
| « Classer les équipes sur leur couverture d'engagement, avec un trophée » | Benchmark **interne**, **gamification** |
| « Les données ne sont pas parfaites, attendons » | **Non** : décider avec les données disponibles, affiner |
| « Où trouver la formule d'un KPI ? » | **FinOps KPI Library** |
| « Comparer deux produits aux unités différentes » | Comparer les **tendances** dans chaque scope |
| « Avoidance de 50 k$ annoncée sans référence » | **Crawl** ; exiger une baseline (Walk) |

## Pièges d'examen
- « Le benchmark externe suffit pour juger la valeur » → **faux** : une composante parmi d'autres.
- « Partager prix et remises détaillés pour un benchmark précis » → **faux** : c'est ce qu'il faut **protéger**.
- « Le framework n'autorise que le benchmark interne » → **faux** : interne **et** externe.
- « Attendre des données parfaites » → **faux** : affiner en continu.
- « Benchmarker sur des valeurs par défaut propres au cloud » → **faux depuis 2026** : KPIs alignés sur la **catégorie technologique** et le scope.
- « Comparer des dépenses totales entre équipes » → **faux** : normaliser par une unité de valeur.
- « Créditer une avoidance sans baseline en Walk » → **faux** : baseline documentée **avant**.
- « La page capability donne les formules des KPIs » → **faux** : elles sont dans la **KPI Library**.
- « Benchmarking » dans une question ancienne → la capability s'appelle aujourd'hui **KPIs & Benchmarking**.

## Questions flash
1. Définition de KPIs & Benchmarking ?
<details><summary>Réponse</summary>

Utiliser des KPIs pour évaluer optimisation, performance et valeur business à travers les catégories technologiques, tous les scopes et face aux pairs.
</details>

2. Quatre conditions d'un benchmark interne efficace ?
<details><summary>Réponse</summary>

KPIs clairement définis, objectifs transparents, données exactes, leadership qui soutient (plus gamification / incitations possibles).
</details>

3. Précaution n°1 du benchmark externe ?
<details><summary>Réponse</summary>

**Protéger** prix, usage et informations commercialement sensibles (données agrégées, canaux appropriés).
</details>

4. Trois sources de benchmark externe citées ?
<details><summary>Réponse</summary>

Communauté FinOps Foundation, **State of FinOps** (data.finops.org), analystes / intégrateurs / fournisseurs (données agrégées).
</details>

5. Quels sont les 3 blocs d'activités ?
<details><summary>Réponse</summary>

Determine Organizational Benchmarks · Align KPIs and Benchmarks with Organizational Strategy · Drive Continuous Improvement Through Benchmarking Insights.
</details>

6. Quel changement 2026 a touché cette capability ?
<details><summary>Réponse</summary>

Renommée de *Benchmarking* en **KPI & Benchmarking** : KPIs alignés sur les catégories technologiques et le contexte de chaque scope.
</details>

7. Quelles capabilities reçoivent les sorties de KPIs & Benchmarking ?
<details><summary>Réponse</summary>

**Forecasting** (tendances de KPIs), **Usage** et **Rate Optimization** (priorités), plus des rapports Leadership / Finance.
</details>

8. Quelles 4 familles de KPIs le niveau Walk couvre-t-il ?
<details><summary>Réponse</summary>

**Coût, performance, efficacité, durabilité**.
</details>

9. Les 5 exigences d'une avoidance crédible ?
<details><summary>Réponse</summary>

Baseline contrefactuelle documentée, hypothèses de demande et de service cohérentes, preuve de l'intervention, horizon de temps, validation après action.
</details>

10. Dépense éligible 190 k€, dont 148 k€ couverts : couverture ?
<details><summary>Réponse</summary>

148 ÷ 190 = **77,9 %**.
</details>

## Sources
- https://www.finops.org/framework/capabilities/kpis-benchmarking/ — définition, interne / externe, sources, 3 blocs, maturité, personas, avoidance et ses 5 exigences, entrées / sorties
- https://www.finops.org/insights/2026-finops-framework/ — renommage en KPI & Benchmarking
- https://www.finops.org/framework/domains/quantify-business-value/ — « Leverage FOCUS to standardize unit economics and KPIs »
- https://www.finops.org/wg/finops-kpis/ — FinOps KPI Library
- https://www.finops.org/kpi/effective-savings-rate-percentage/ — Effective Savings Rate
- https://www.finops.org/kpi/anomaly-detected-cost-avoidance/ — Anomaly-Detected Cost Avoidance
- https://data.finops.org/ — State of FinOps
