# Planning & Estimating — FinOps Certified Practitioner
> Fiche détaillée du sujet « Planning and Estimating » de la mind map de [04 — Quantify Business Value](../04-quantify-business-value.md). Domaine officiel : **Quantify Business Value** (domaine 2 du FinOps Framework ; capability *Planning & Estimating*).

## L'essentiel en 5 lignes
- **Principe** : avant de décider, on estime le coût **et** la valeur de plusieurs scénarios *what-if* ; c'est exploratoire, la prévision vient ensuite.
- **3 blocs** : explorer les scénarios · estimer leur valeur business · plan de mise en œuvre (PoC, ajustement des modèles de prévision).
- **Engineering mène** ; le Practitioner fixe les exigences et mesure l'exactitude ; le Leadership fixe les seuils d'écart et tranche entre scénarios.
- **Maturité** : Crawl = estimation ponctuelle et grossière ; Walk = modèle commun par gate ; Run = registre entre gates, avec **fourchette et niveau de confiance**.
- **KPIs** : **CPI** = Earned Value ÷ Effective Cost (> 1 = mieux que le plan) ; **Time to Breakeven** = coût du service IA ÷ coût journalier de l'alternative.

## Où se place la capability
### Le triangle Estimer → Prévoir → Budgéter

| | **Planning & Estimating** | Forecasting | Budgeting |
|---|---|---|---|
| Question | « Combien coûterait (et rapporterait) **ce scénario** ? » | « Combien allons-nous dépenser pour le travail **prévu** ? » | « Combien **s'engage-t-on à financer** ? » |
| Nature | **Exploratoire**, plusieurs *what-if* | Modèle statistique entretenu | Engagement de financement |
| Porteur | **Engineering** (avec le FinOps) | Practitioner, Finance, Product | Finance |
| Sortie | Estimations par scénario, recommandation | Attentes de dépense pour le budget | Budgets, holdback, allocations |

- La page Budgeting cite la pratique d'un **« Capability Triangle »** Planning & Estimating · Forecasting · Budgeting qui soutient l'automatisation *Shift Left*.
- Suite de la chaîne : [Forecasting](02-forecasting.md) puis [Budgeting](03-budgeting.md).

## Historique du nom (approfondissement)
- Capability **absente des listes d'avant 2024**, présente dans les frameworks 2025 et 2026 (domaine Quantify Business Value). Sa date d'ajout exacte est dans « Points non confirmés ».
- Elle n'a pas été renommée en 2026 (la page des changements 2026 ne la cite pas).

## Explorer des scénarios what-if
### Définition et périmètre
- **Définition officielle** : *« Estimation and exploration of potential cost and value »* d'un workload, dans un ou plusieurs modèles technologiques, s'il était mis en place. C'est de l'**idéation exploratoire** qui alimente le Forecasting et l'optimisation, distincte du modèle détaillé et entretenu du Forecasting.
- On estime le coût **et** la valeur d'un workload **qui n'existe pas encore** (ou d'un changement : migration, refonte, nouvelle région, nouveau modèle d'IA), dans une ou plusieurs **catégories technologiques** (Public Cloud, SaaS, Data Center, AI…).
- La page inclut les opportunités d'**automatisation**, de **durabilité** et d'**optimisation**.
- Le résultat est une **idéation** : on compare des options, on ne s'engage pas encore (c'est le rôle du budget).

### Bloc 1 — Explore scenario(s) in a technology category
- Définir le **périmètre** et le **niveau de détail** requis de l'estimation.
- Modéliser les **paramètres de l'état futur** (volumes, architecture cible, région, modèle tarifaire).

### Bloc 2 — Estimate business value for defined scenario(s)
- Utiliser des **calculateurs** et outils, comparer avec des **systèmes similaires**, **extrapoler** coûts et demande passés.
- Documenter l'**impact attendu** (valeur business, pas seulement le coût).
- Faire des **essais** en hors production.
- Inclure : **prix** (on-demand, remises négociées, niveau d'engagement), **politiques**, **objectifs carbone**, **services partagés**, coûts de **support**.

### Bloc 3 — Implementation plan
- Planifier un **Proof of Concept** (PoC).
- **Recommander des ajustements aux modèles de prévision** : c'est ici que l'estimation devient une entrée du [Forecasting](02-forecasting.md).

### Les techniques d'estimation

| Technique | Principe | Forces / limites |
|---|---|---|
| **Cost calculators** | Calculateurs de prix des fournisseurs | Bons pour **substituer un service** simple ; **pas** pour un environnement entier nouveau |
| **Carbon calculators** | Estimation de l'empreinte | Alimente les objectifs ESG |
| **Similar-application comparison** | Comparer avec une appli existante comparable | Rapide si un analogue existe |
| **Extrapolation from past costs** | Prolonger les coûts et la demande passés | Suppose un comportement stable |
| **Phased implementation planning** | Lancer les environnements par étapes | Évite de supposer que **tout démarre en même temps** |
| **Trial run** | Créer l'environnement en **IaC**, le faire tourner brièvement (« 1-3 days, perhaps »), puis le **supprimer** | Mesure réelle ; coût à financer par la **R&D** ou un **budget existant** |

### Exemple de calcul — comparer trois scénarios
Une équipe veut estimer une nouvelle plateforme d'analytique (coûts mensuels, coût amorti et ajusté des remises, chiffres fictifs).

| Poste | A. VM + stockage objet | B. Service managé | C. SaaS analytique |
|---|---|---|---|
| Compute / abonnement | 18 000 € | 24 000 € | 30 000 € |
| Stockage | 4 000 € | 4 000 € | inclus |
| Support fournisseur (10 % du compute) | 1 800 € | 2 400 € | inclus |
| Quote-part de services partagés (réseau, sécurité) | 2 500 € | 2 500 € | 1 000 € |
| Effort d'exploitation interne | 9 000 € | 3 000 € | 1 000 € |
| **Total mensuel** | **35 300 €** | **35 900 €** | **32 000 €** |

Pas à pas pour A : 18 000 + 4 000 + (10 % × 18 000 = 1 800) + 2 500 + 9 000 = **35 300 €**.

Ensuite, on ajoute la **valeur** : si B livre en 2 mois et A en 5 mois, et que chaque mois de mise en service apporte 50 000 € de valeur, B gagne 3 × 50 000 = 150 000 € de valeur par rapport à A, ce qui écrase l'écart de 600 €/mois. La recommandation se fait sur **coût + valeur + délai + risque**, pas sur le coût seul.

### Avec un trial run
- Trial run du scénario B pendant 2 jours : 1 650 € mesurés, soit 1 650 ÷ 2 = 825 €/jour, ×30 = **24 750 €/mois** de compute, contre 24 000 € au calculateur → écart de (24 750 − 24 000) ÷ 24 000 = **+3,1 %**. L'essai **corrige** l'estimation avant décision.
- Le coût de l'essai (1 650 €) est financé par la R&D ou un budget existant ; la Finance peut le financer si cela améliore l'exactitude.

## Qui fait quoi : Engineering mène
### Personas de la capability
- **Engineering** :
  - **Mène** l'estimation dans son domaine
  - Surveille les **déclencheurs** (prévision > budget, optimisation, onboarding, architecture)
  - Estime l'impact de coût des changements de **code et de configuration**
  - Fait approuver les changements qui touchent la dépense
  - Met à jour les modèles de prévision qu'il possède
  - Conçoit avec coût, optimisation et carbone en tête
- **FinOps Practitioner** :
  - Fixe les **exigences et paramètres** d'estimation
  - Produit des estimations fines
  - Aide à définir les KPIs
  - Fournit les données de coût aux modèles de prévision
  - Intègre prix, politiques et coûts partagés
  - Rapporte la dépense estimée et les **tendances d'exactitude**
  - **Compare l'évitement projeté aux résultats observés en séparant avoidance, savings et cost reduction**
- **Product** :
  - Suit des KPIs produit d'efficacité
  - Travaille avec Sustainability sur des KPIs **carbone unitaires (MTCO2e)**
  - Estime **coût et valeur sur le cycle de vie**
  - Priorise la demande dans les limites d'**affordability** et de valeur
- **Finance** :
  - Définit l'**exactitude** et le niveau de détail attendus
  - Compare prix, engagements, marketplace et **BYOL**
  - Rapporte budget vs réel vs prévision vs estimation
  - **Finance les essais** quand ils améliorent l'exactitude
- **Leadership** :
  - Soutient Engineering
  - Fixe les **seuils d'écart** des estimations
  - Arbitre les priorités concurrentes et **tranche entre scénarios**
- **Sustainability** (allied) :
  - Fournit les **données carbone** réelles et estimées pour les modèles ESG
  - Fixe les objectifs avec l'équipe ESG

- Gouvernance : Engineering travaille avec le FinOps pour vérifier la conformité aux **politiques**, les hypothèses de **prix** (on-demand, remisé, niveau d'engagement) et les coûts partagés ou de support. La Finance peut ouvrir un **budget de PoC**.

### Entrées et sorties officielles

| Entrées | Sorties |
|---|---|
| Déclencheurs venant d'**Usage Optimization**, de **Rate Optimization**, de **Reporting & Analytics**, de l'**onboarding** des workloads (**Architecting & Workload Placement**) et des besoins du **Forecasting** | **Estimations par scénario** : coût, **carbone**, délai de livraison |
| Détails du système ou du workload actuel | **Recommandation** entre scénarios concurrents |
| Exigences fonctionnelles et non fonctionnelles de la cible | **Risques** probables et **niveaux de confiance** |
| Scénarios à modéliser, état futur souhaité | **Data quality scorecard** (KPIs, fréquence de revue) |
| Lignes directrices d'architecture (**Architecting & Workload Placement**) | |
| Paramètres d'estimation (**horizon**, niveau d'exactitude) | |
| Connaissance des réglementations ESG ; données validées | |

- Noms actuels du framework 2026. La page cite encore les anciens : *Workload Optimization*, *Onboarding Workloads*, *Architecting for Cloud*.

## Fourchette, niveau de confiance et maturité
### La maturité de l'estimation
- **Crawl** :
  - Modèles de build simples
  - Attentes d'exactitude et de granularité **lâches**
  - **Un seul propriétaire**, estimation **ponctuelle et grossière** (*single-point*), sans méthode ni registre partagés
  - Documentation manuelle
  - **Extrapolation de tendance**
  - Peu de coûts partagés
  - Peu de suivi estimation vs réel
  - Outils fournisseur pour l'empreinte carbone
- **Walk** :
  - Plus de modèles et de techniques
  - Estimations au **niveau service**
  - **Modèle commun dans chaque gate**, mais **pas de registre entre gates** (l'estimation est refaite à chaque gate)
  - Inclut **rate optimization, commitment discounts et objectifs carbone**
  - Cadence régulière, non automatisée
  - Personas alliées ont accès
  - Le FinOps revoie l'exactitude régulièrement
- **Run** :
  - Estimation à grande échelle
  - **Méthode commune + registre léger** qui porte **une même estimation** à travers les gates **prioritization, commercial et architecture**, avec **fourchette et niveau de confiance explicites**
  - Très granulaire
  - Coûts partagés, plateforme, support, durabilité et politiques inclus
  - Prix **ajustés des remises et amortis**
  - Soutient le forecasting rolling, trend et driver-based
  - Aligné sur l'allocation
  - Visibilité temps réel, intégration ESG et comptable

### Shift Left appliqué à l'estimation
- Crawl : estimations **isolées et ponctuelles**.
- Walk : **méthode partagée** et registre utilisés à travers les gates.
- Run : l'estimation est **reportée** d'une gate à l'autre avec un **contrefactuel documenté**, pour être **validée et recalibrée** ensuite.
- La page Forecasting complète : traiter les estimations pré-décision comme des prévisions avec **leur propre historique d'exactitude** ; Walk ajoute un **point de revisite** (ex. mise en production) pour comparer l'estimation aux premiers réels ; Run renvoie cet écart vers la méthode d'estimation de la **gate de priorisation suivante**.

### Exprimer une fourchette
- Estimation ponctuelle (Crawl) : « 35 000 €/mois ».
- Estimation Run : « **31 500 – 42 000 €/mois**, valeur centrale 35 000 €, **confiance moyenne** ; principaux risques : volume de requêtes (±20 %), taux d'engagement non encore négocié ».
- Calcul de la fourchette : valeur centrale 35 000 € ; hypothèse basse −10 % → 35 000 × 0,90 = 31 500 € ; hypothèse haute +20 % → 35 000 × 1,20 = 42 000 €. L'asymétrie reflète un risque de hausse plus fort que de baisse.

### Mesurer l'exactitude d'une estimation
- Écart estimation vs réel = (Estimation − Réel) ÷ Estimation (même logique que le Forecast Accuracy Rate).
- Exemple : estimation 35 000 €, réel au 3e mois 38 500 € → (35 000 − 38 500) ÷ 35 000 = **−10 %**. Si le seuil fixé par le Leadership est ±15 %, l'estimation est **dans le seuil** ; l'écart alimente la méthode des estimations suivantes (Run).
- La page ne donne **aucun seuil chiffré** pour l'estimation : *estimate-versus-actual variance stays within an agreed threshold*.

### Mesures de succès (page officielle)
- Modèles fondés sur des données d'usage **ajustées des remises et amorties**.
- Écart estimation vs réel **dans un seuil convenu**.
- Estimations **rapides** et liées aux objectifs business.
- Coûts partagés, bonnes métriques de prix et impacts carbone inclus.
- KPIs de coût unitaire et d'usage propres à l'entreprise, tenant compte des accords (**PPA**, **EDP**…).
- Suivi de l'**investissement redirigé ou évité** ; écart du business case et du coût unitaire ; exactitude des projections et **complétude des preuves**.

### Séparer avoidance, savings et cost reduction
- Le Practitioner **compare l'évitement projeté aux résultats observés**, en distinguant avoidance, savings et cost reduction.
- Choisir dès l'estimation un scénario moins cher qu'une alternative **produit de l'avoidance** (la dépense évitée n'a jamais existé), pas des savings : voir [Savings vs Avoidance](06-savings-vs-avoidance.md).
- Exemple : scénario retenu C à 32 000 € au lieu de B à 35 900 € → avoidance **projetée** de 3 900 €/mois, à valider après mise en service (contrefactuel = B).

## Les KPIs : CPI et Time to Breakeven
### CPI — Cost Performance Indicator
- Issu de l'**Earned Value Management** ; la page indique qu'il s'applique à **toutes** les capabilities du domaine Quantify Business Value.
- **CPI = Earned Value ÷ Effective Cost** (pour une période).
- **Earned Value** = coût budgété de la période × **% Complete**.
- **% Complete** = unit economic **attendue** ÷ unit economic **réelle** × 100.
- Lecture : **CPI > 1** = résultats au-delà du plan pour le coût engagé ; **= 1** conforme ; **< 1** en dessous.
- Entrées : coût budgété, unit economics attendue et réelle, coût effectif, **sur les mêmes périodes**. Sources : données de facturation du fournisseur, métriques financières internes.
- Remarque de lecture : avec une unit metric de **coût par unité** (plus bas = mieux), attendu ÷ réel > 100 % signifie qu'on fait mieux que prévu ; la page ne donne pas d'exemple chiffré.

**Exemple pas à pas** (mois de mars) :
1. Coût budgété du mois = 100 000 €.
2. Unit economic attendue = 0,050 € par transaction ; réelle = 0,040 €.
3. % Complete = 0,050 ÷ 0,040 × 100 = **125 %**.
4. Earned Value = 100 000 × 1,25 = **125 000 €**.
5. Effective Cost du mois = 110 000 €.
6. CPI = 125 000 ÷ 110 000 = **1,14** → au-delà du plan : la dépense a dépassé le budget de 10 %, mais la valeur livrée (via le coût unitaire) a progressé davantage.

Contre-exemple : unit economic réelle 0,060 € → % Complete = 0,050 ÷ 0,060 = 83,3 % → EV = 83 333 € → CPI = 83 333 ÷ 110 000 = **0,76** < 1.

### Time to Breakeven for AI Initiatives
- Mesure le temps nécessaire pour qu'une initiative d'IA coûte, au total, moins que l'alternative (par exemple du **travail humain**). Comparer le breakeven **prévu** et **réel** montre l'écart de bénéfice et le coût de chaque mois de retard.
- **Formule** : Time to Breakeven (jours) = **coût total du service IA ÷ coût journalier de la solution alternative**.
- Sources : rapports d'usage d'API, dashboards et logs de la plateforme IA, facturation cloud.
- **Exemples officiels** : démarrage le 1er janvier 2024, déploiement le 1er avril 2024 → **3 mois** pour déployer ; breakeven prévu en **1 mois** avec 100 000 $/mois de bénéfice, atteint en réalité en **5 mois** avec 50 000 $/mois → suivre ces 5 mois et chercher à les réduire.

**Exemple pas à pas** :
1. Coût total du service IA (build + 3 mois de run) = 90 000 €.
2. Alternative : 3 agents à 500 €/jour chacun = 1 500 €/jour.
3. Time to Breakeven = 90 000 ÷ 1 500 = **60 jours**.
4. Si le coût réel atteint 120 000 € : 120 000 ÷ 1 500 = 80 jours → **20 jours de retard** sur le plan, à expliquer (dérive du coût par token, adoption plus lente).

### Autres mesures liées
- **AI Initiative ROI** = (bénéfices − coûts) ÷ coûts × 100, ex. officiel (50 000 − 20 000) ÷ 20 000 × 100 = **150 %** → détaillé dans [Unit Economics](05-unit-economics.md).
- Écart estimation vs réel : seuil fixé par l'organisation (Leadership).

## Tableaux de comparaison / de décision

| Situation dans l'énoncé | Capability |
|---|---|
| Comparer **trois architectures candidates** avant décision | **Planning & Estimating** |
| Monter un environnement en IaC 2 jours pour mesurer, puis le détruire | **Planning & Estimating** (trial run) |
| Projeter la dépense des 12 prochains mois du travail **déjà décidé** | [Forecasting](02-forecasting.md) |
| Fixer l'enveloppe de financement d'une équipe | [Budgeting](03-budgeting.md) |
| Choisir où placer un workload (cloud, région, on-premises) | Architecting & Workload Placement ([fiche](../05-optimize-usage-cost/01-architecting-placement.md)), alimenté par l'estimation |

| Technique | À choisir quand… |
|---|---|
| Calculateur de coût | On remplace **un** service par un autre |
| Comparaison avec une appli similaire | Un analogue existe en interne |
| Extrapolation des coûts passés | Workload existant, demande stable |
| Plan de lancement par phases | Plusieurs environnements à monter dans le temps |
| Trial run | Forte incertitude, environnement nouveau, budget R&D disponible |

| Critère | Crawl | Walk | Run |
|---|---|---|---|
| Forme | Point unique grossier | Modèle commun par gate | Fourchette + confiance, registre entre gates |
| Granularité | Faible | Service | Très fine, coûts partagés et support inclus |
| Remises / carbone | Non | **Oui** | Oui, prix amortis et ajustés |
| Suivi estimation vs réel | Limité | Revue régulière par le FinOps | Validation et recalibrage systématiques |

## Pièges d'examen
- « Planning & Estimating et Forecasting, c'est pareil » → **faux** : l'estimation **explore** des scénarios *what-if* avant décision ; la prévision **modélise** le coût du travail prévu.
- « C'est le FinOps Practitioner qui mène l'estimation » → **faux** : **Engineering** mène dans son domaine, le Practitioner fixe exigences et mesure l'exactitude.
- « Il faut une estimation précise dès le départ » → **faux** : en Crawl, une estimation **grossière** suffit ; la maturité apporte fourchette et confiance.
- « Le calculateur de prix suffit pour estimer une application entière » → **faux** : il est adapté à la **substitution d'un service**, pas à un environnement entier.
- « Le coût d'un trial run sort de nulle part » → **faux** : il est financé par la **R&D** ou un budget existant (la Finance peut financer).
- « L'estimation ne porte que sur le coût » → **faux** : coût **et valeur**, plus le **carbone** et le délai.
- « Choisir un scénario moins cher, ce sont des savings » → **faux** : c'est de l'**avoidance** (projetée), à valider après coup.
- « CPI < 1 = mieux que le plan » → **faux** : **> 1** = mieux que le plan.
- « Time to Breakeven = coût total ÷ bénéfice mensuel » → **piège de formule** : la formule officielle divise par le **coût journalier de l'alternative** et donne des **jours**.

## Questions flash
1. Définition officielle de Planning & Estimating ?
<details><summary>Réponse</summary>

*Estimation and exploration of potential cost and value* d'un workload, dans un ou plusieurs modèles technologiques, s'il était mis en place ; idéation exploratoire qui alimente le forecasting.
</details>

2. Quels sont les 3 blocs d'activités ?
<details><summary>Réponse</summary>

**Explore scenario(s) in a technology category**, **Estimate business value for defined scenario(s)**, **Implementation plan** (PoC, ajustement des modèles de prévision).
</details>

3. Quelle persona mène l'estimation ?
<details><summary>Réponse</summary>

**Engineering**, avec le soutien du FinOps Practitioner (exigences, exactitude) ; le Leadership tranche entre scénarios.
</details>

4. Pour quel usage un calculateur de coût est-il adapté ?
<details><summary>Réponse</summary>

Pour une **substitution simple de service**, pas pour un environnement entier nouveau.
</details>

5. Qu'est-ce qu'un trial run et qui le finance ?
<details><summary>Réponse</summary>

Monter l'environnement en IaC, le faire tourner brièvement (« 1-3 days, perhaps ») puis le supprimer ; financé par la **R&D** ou un **budget existant**.
</details>

6. Qu'ajoute le niveau Run par rapport au Walk ?
<details><summary>Réponse</summary>

Un **registre** léger qui porte une même estimation à travers les gates (priorisation, commercial, architecture) avec **fourchette et niveau de confiance explicites**, coûts partagés et support inclus, prix amortis et ajustés des remises.
</details>

7. Formule du CPI et lecture ?
<details><summary>Réponse</summary>

CPI = Earned Value ÷ Effective Cost, avec EV = coût budgété × % Complete (attendue ÷ réelle de l'unit economic). **> 1** mieux que le plan, **= 1** conforme, **< 1** en dessous.
</details>

8. Coût total du service IA 72 000 €, alternative 1 200 €/jour : Time to Breakeven ?
<details><summary>Réponse</summary>

72 000 ÷ 1 200 = **60 jours**.
</details>

9. Citez trois sorties officielles de la capability.
<details><summary>Réponse</summary>

Estimations par scénario (coût, carbone, délai), **recommandation** entre scénarios, **risques et niveaux de confiance**, data quality scorecard.
</details>

10. Un seuil chiffré officiel d'écart estimation vs réel existe-t-il ?
<details><summary>Réponse</summary>

**Non** : l'écart doit rester dans un **seuil convenu** par l'organisation (fixé par le Leadership).
</details>

## Points non confirmés
- Planning & Estimating ferait partie des **7 capabilities ajoutées en 2024** : la page des changements 2024 ne nomme en clair que Licensing & SaaS et Architecting for Cloud ; la liste complète n'est publiée que sous forme d'image.

## Sources
- https://www.finops.org/framework/capabilities/planning-estimating/ — définition, 3 blocs, techniques (trial run 1-3 jours), maturité, personas, KPIs CPI et Time to Breakeven, entrées / sorties
- https://www.finops.org/kpi/time-to-achieve-business-value/ — KPI Time to Breakeven for AI Initiatives
- https://www.finops.org/framework/capabilities/forecasting/ — Shift Left : estimations pré-décision traitées comme des prévisions
- https://www.finops.org/framework/capabilities/budgeting/ — « Capability Triangle » Planning & Estimating · Forecasting · Budgeting
- https://www.finops.org/framework/capabilities/unit-economics/ — AI Initiative ROI (exemple 150 %)
- https://www.finops.org/framework/domains/quantify-business-value/ — les 5 capabilities du domaine
- https://www.finops.org/insights/2024-finops-framework/ — changements 2024 (nouvelles capabilities)
- https://www.finops.org/insights/2026-finops-framework/ — renommages 2026 (Workload Optimization → Usage Optimization, Architecting for Cloud → Architecting & Workload Placement)
- https://www.finops.org/framework/capabilities/architecting-workload-placement/ — l'onboarding des workloads est décrit dans cette capability
