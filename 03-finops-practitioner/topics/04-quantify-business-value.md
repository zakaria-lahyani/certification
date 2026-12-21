# Domaine 2 : Quantify Business Value
> FinOps Certified Practitioner · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [Planning & Estimating](04-quantify-business-value/01-planning-estimating.md) — scénarios what-if, techniques (trial run), Engineering mène, fourchette et confiance, CPI et Time to Breakeven
- [Forecasting](04-quantify-business-value/02-forecasting.md) — modèle statistique, méthodes trend / driver / rolling, maturité, Forecast Accuracy et Drift Rate, seuils selon la source
- [Budgeting](04-quantify-business-value/03-budgeting.md) — budget vs prévision, holdback, escalade, cycle annuel → trimestriel glissant, seuils temps réel, BvA / BvF / burn rate, 20/15/12
- [KPIs & Benchmarking](04-quantify-business-value/04-kpis-benchmarking.md) — benchmark interne et externe, 3 blocs, KPI Library, maturité, avoidance et baseline
- [Unit Economics](04-quantify-business-value/05-unit-economics.md) — coût ÷ unité, resource efficiency vs business metrics, analyse marginale, tendance, TCO et fully loaded
- [Savings vs Avoidance](04-quantify-business-value/06-savings-vs-avoidance.md) — run rate reduction vs dépense future évitée, 5 exigences, ESR, FOCUS, anomalies, doubles comptes

## Ce qu'il faut maîtriser

**Le domaine** (quantifier la valeur business) : relier l'usage et le coût technologiques à la **valeur délivrée** aux parties prenantes. On rattache les métriques d'usage et de coût aux **budgets**, on **prévoit** à partir de l'historique et des plans futurs, on fixe et mesure des **KPIs**, on se **compare** (benchmark) entre équipes et avec d'autres organisations. Objectif : montrer que la valeur créée par l'usage reste **dans les attentes**.
- Coût et valeur se mesurent en **argent**, en **durabilité** (carbone) et via des métriques de **performance** IT ou organisationnelle (disponibilité, fiabilité, satisfaction client), sur des **mesures objectives**.
- Le framework recommande **FOCUS** pour standardiser les données des unit economics et des KPIs.
- 5 capabilities : **Planning & Estimating · Forecasting · Budgeting · KPIs & Benchmarking · Unit Economics**.

### Ancien nom → nom actuel (la banque de questions peut mélanger les versions)

| Ancien nom | Nom actuel | Quand | Statut |
|---|---|---|---|
| Domaines *Performance Tracking & Benchmarking* + *Real-Time Decision Making* | **Quantify Business Value** (fusion) | 2024 | Confirmé (finops.org, changements 2024) |
| Forecasting | **Forecasting** (inchangé) | 2024 | Confirmé |
| Budget Management | **Budgeting** | 2024 | Confirmé (lien « former Budget Management page ») |
| Measuring Unit Costs | **Unit Economics** | 2024 | Confirmé (lien « measure-unit-costs ») |
| *(nouvelle)* | **Planning & Estimating** | 2024 | (à vérifier) : absente des anciennes listes, présente en 2025 ; la liste exacte des 7 nouvelles capabilities 2024 n'est que dans une image |
| Benchmarking | **KPIs & Benchmarking** (« KPI & Benchmarking ») | 2026 | Confirmé (changements 2026) |

> Les anciennes pages donnaient des **seuils chiffrés différents** (voir « Seuils chiffrés » plus bas). Si une question cite un ancien nom, réponds avec la logique de la capability correspondante.

### La chaîne Estimer → Prévoir → Budgéter

| | **Planning & Estimating** | **Forecasting** | **Budgeting** |
|---|---|---|---|
| Question | « Combien coûterait (et rapporterait) **ce scénario** ? » | « Combien allons-nous dépenser pour le **travail prévu** ? » | « Combien **s'engage-t-on à financer**, dans quelles limites ? » |
| Nature | **Exploratoire**, plusieurs scénarios *what-if* | **Modèle statistique** (historique + changements prévus + métriques) | **Engagement** de financement, limites, suivi, ajustements |
| Porteur | **Engineering** (avec le soutien du FinOps) | FinOps Practitioner, Finance, Product | **Finance** (compile les budgets), avec le FinOps sur la stratégie |
| Alimente | Les prévisions et l'optimisation | Les budgets | Les limites des équipes, la responsabilité financière |

**Flux officiels d'entrées / sorties** (pages capabilities) :
- **Planning & Estimating** est déclenché par Usage / Rate Optimization, Reporting & Analytics, l'onboarding ou Forecasting → produit des estimations de coût, de **carbone** et de délai par scénario, une **recommandation** entre scénarios concurrents, les **risques et niveaux de confiance**, et une fiche de qualité des données.
- **Forecasting** reçoit les données de coût et d'usage de **Reporting & Analytics** et les estimations de **Planning & Estimating** → transmet ses attentes au **Budgeting**.
- **Budgeting** reçoit les modèles de prévision des parties prenantes, la stratégie budgétaire de **Leadership et Finance** et la stratégie P&L / cost centers de l'**Allocation** → produit la stratégie budget et holdback, les budgets par propriétaire, un **processus d'ajustement hors cycle** et les allocations par cost center pour **Invoicing & Chargeback**.
- **KPIs & Benchmarking** reçoit les orientations de **Unit Economics**, les dashboards de Reporting & Analytics et les données normalisées (FOCUS) → nourrit le **Forecasting** (tendances de KPIs) et donne les **priorités** à Usage et Rate Optimization.
- **Unit Economics** reçoit coût, usage, données de valeur et de demande (FOCUS conseillé) → produit des **cibles par scope** (fourchettes, seuils).

Règle officielle : le **budget** = l'engagement de l'organisation à financer les propriétaires à un certain niveau ; la **prévision** = la promesse des propriétaires de délivrer de la valeur pour cette dépense. Une fois une prévision acceptée, le propriétaire doit la tenir **ou** chercher un financement complémentaire (*variance funding*).

### Planning & Estimating (planification et estimation)
- **Définition** : *estimation and exploration of potential cost and value* d'un workload dans un ou plusieurs modèles technologiques, s'il était mis en place. Idéation exploratoire qui alimente le forecasting et l'optimisation.
- **Activités officielles (3 blocs)** : **Explore scenario(s) in a technology category** (périmètre et niveau de détail de l'estimation, paramètres de l'état futur) · **Estimate business value for defined scenario(s)** · **Implementation plan** (planifier un **proof of concept**, recommander des ajustements aux modèles de prévision).
- **Méthodes** : calculateurs de coût (bons pour substituer un service, moins pour une appli entière) · calculateurs carbone · comparaison avec des **applications similaires** · **extrapolation des coûts passés** · plans futurs (lancement progressif des environnements) · **trial run** (créer puis supprimer un environnement en IaC, ~1–3 jours, financé par la R&D ou un budget existant).
- Inclure : remises (rate optimization, commitment discounts), coûts partagés, support, objectifs carbone, politiques.
- Le Practitioner **sépare avoidance, savings et cost reduction**, et compare l'évitement projeté aux résultats observés.
- **Maturité** (qualitative, pas de chiffre) :
  - Crawl : un seul propriétaire, estimation **ponctuelle et grossière** pour sa propre décision ; pas de méthode ni de registre partagés.
  - Walk : **modèle commun** par étape de décision (*gate*), estimations au niveau service, remises et carbone inclus, revue régulière de l'exactitude.
  - Run : méthode commune + **registre** léger qui suit une estimation à travers les gates (priorisation, commercial, architecture) ; **fourchette et niveau de confiance explicites**, coûts partagés et support inclus.
- **Personas** : Engineering mène ; Practitioner fixe les exigences et rapporte l'exactitude ; Product estime coût et valeur sur le cycle de vie ; Finance fixe l'exactitude attendue, peut financer les essais ; Leadership fixe les seuils d'écart et arbitre ; Sustainability fournit les données carbone.
- **KPIs** :
  - **CPI** (*Cost Performance Indicator*) = Earned Value ÷ Effective Cost ; Earned Value = coût budgété de la période × % d'avancement (% mesuré via une **unit economic** attendue vs réelle). **CPI > 1** = mieux que le plan, = 1 conforme, < 1 en retard.
  - **Time to Breakeven for AI Initiatives** = coût total du service IA ÷ coût journalier de la solution alternative.
  - Écart estimation vs réel dans un **seuil défini par l'organisation** ; modèles sur données **amorties et ajustées des remises**.

### Forecasting (prévision)
- **Définition** : *creating a model of the anticipated future cost and value of IT systems* à l'aide de **méthodes statistiques**, des tendances historiques, des **changements prévus** et des métriques associées.
- **Activités officielles (3 blocs)** : **Manage the forecasting strategy** (critères, **horizon de temps**, seuils d'écart liés aux objectifs) · **Create forecast models** (technique selon le niveau de l'organisation, paramètres de calendrier et de prix) · **Track & Manage forecasts** (affiner les modèles, décider comment la prévision alimente le budget, traiter les anomalies).
- Alimente le **Budgeting** ; l'**Estimating** fournit les entrées. Mise à jour lors de nouvelles fonctionnalités, de modernisations, d'optimisations, ou via des **prévisions intermédiaires** liées aux *business drivers*.

| Méthode | Principe | Quand l'utiliser |
|---|---|---|
| **Historical / trend-based** | Prolonger la tendance passée (idéalement avec la saisonnalité) | Workloads **stables** |
| **Driver-based** | Relier le coût à un **indicateur métier** (comptes actifs, transactions, impressions publicitaires) | Croissance pilotée par l'activité, lancement produit |
| **Rolling** | Re-prévoir régulièrement le mois / trimestre / année suivants | Environnements dynamiques |
| *Static* (ancienne page) | Une prévision pour l'exercice fiscal, sans ajustement | Peu mature, à éviter pour le cloud |

- **Maturité** :
  - Crawl : modèles **manuels / ad hoc**, basés surtout sur l'**historique** ; analyse d'écart manuelle ; visibilité agrégée (BU ou centre de coût) ; Engineering pas impliqué.
  - Walk : prévision suivie face au réel et utilisée pour fixer les budgets ; inclut **rate optimization et commitment discounts** ; modèles **rolling et trend-based** ; mises à jour régulières mais pas automatisées ; accès des parties prenantes aux données.
  - Run : combinaison **rolling + trend-based + driver-based** ; inclut les opportunités d'**usage optimization** ; données **amorties et ajustées des remises** ; politique globale de métadonnées d'allocation ; visibilité fine (équipe, produit, service) ; flux automatisé vers la comptabilité.
- **Personas** : Practitioner (stratégie, prévisions fines, reporting budget vs réel vs prévision) ; Finance (calendrier et fréquence des prévisions, KPIs) ; Product et Leadership (**fixent les seuils d'écart**) ; Engineering (surveille, fait approuver les changements qui dégradent la prévision) ; Procurement (prévisions qui dépassent le budget).
- **KPIs (KPI Library)** :
  - **Forecast Accuracy Rate (Spend)** = (Forecast − Actual) ÷ Forecast. Variantes *Usage* et *Carbon Emissions*.
  - **Forecast Drift Rate** = (Nouvelle prévision − Prévision précédente) ÷ Prévision précédente → stabilité du modèle.
  - Le **pourcentage** est l'indicateur principal (le montant en € complète). **Chaque organisation définit son écart acceptable.**
  - Alertes aux parties prenantes quand le seuil d'écart est dépassé ou qu'un dépassement de budget menace.

### Budgeting (budgétisation)
- **Définition** : *strategic and ongoing process for setting limits, monitoring, and managing technology spending*, aligné sur les objectifs business. Fixe le financement approuvé du travail prévu, suit dépense **et valeur** face à ce financement, ajuste en transparence, rend chaque centre de coût **responsable**. Porté surtout par la **Finance**.
- **Activités officielles (3 blocs)** : **Create technology budgeting strategy** (niveaux et % de **holdback**, durée du cycle budgétaire) · **Set Budgets** (budgets qui encadrent les équipes, lien avec la prévision) · **Track and manage budgets** (seuils d'écart **budget/prévision** et **budget/réel**, traitement des changements **hors cycle**).
- **Budget vs Actual (BvA)** (terminologie) : rapport qui compare budget ou prévision et réel pour suivre les tendances et la précision des prévisions.
- **Favorable to budget** = moins de dépense que prévu. Un fort favorable n'est **pas idéal non plus** (budget mal estimé, argent immobilisé) ; un défavorable (*unfavorable*) exige une action immédiate.
- **Holdback** : financement accordé au propriétaire **au-delà** du périmètre documenté, réservé aux changements, dépassements, erreurs de prévision et petites corrections. Il **diminue** quand les workloads se stabilisent ; plus gros pour les usages très dynamiques ; à **récupérer et réaffecter** une fois les risques compris.
- **Escalade d'un dépassement** : 1) alerte de seuil (Engineering) → 2) analyse et optimisation (Engineering, Product) → 3) demande de holdback au propriétaire du budget → 4) escalade vers un propriétaire de niveau supérieur ou la Finance → 5) **Leadership** approuve un ajustement (et son impact sur les attentes) ou refuse et fait corriger.
- **Incremental budgeting** : financement par paliers, utile pour les **investissements IA**.
- **Shift left** : le budget devient une **donnée d'entrée de la conception**, pas seulement une ligne de suivi.
- **Maturité** :
  - Crawl : tableurs ; budgets manuels à partir des prévisions ; holdback **centralisé à la Finance** ; cycle **annuel**, rapproché du réel **après coup** ; Engineering absent.
  - Walk : outils structurés ; cycle **hybride** annuel + plus court pour les systèmes dynamiques ; holdback chez quelques propriétaires de BU ; vérification de l'**affordability** à la gate de priorisation.
  - Run : cycle **trimestriel glissant**, collecte des prévisions automatisée ; budgets alignés sur **chargeback et allocation** ; holdback distribué ; **seuils d'exécution en temps réel** (alerte, gate d'approbation, *throttle*) **avant** le dépassement, avec marge pour le délai des données de facturation, un propriétaire et un délai de réponse par seuil ; source unique de vérité.
- **Personas** : Finance (exigences de prévision, compile les budgets, quotas et seuils) ; Leadership (gère budgets et seuils d'écart, arbitre) ; Practitioner (stratégie, KPIs, reporting, exceptions) ; Product (priorise selon l'affordability et la valeur) ; Engineering (surveille, optimise) ; Procurement (dépassements qui touchent les engagements fournisseurs).
- **KPIs** :
  - **CSP Cloud Budget Burn Rate** = dépense réelle ÷ période → aligner le rythme de consommation sur le budget.
  - **% Variance Budgeted vs Actual** = (Budget − Actual) ÷ Budget.
  - **% Variance Budgeted vs Forecasted** = (Budget − Forecast) ÷ Budget.
  - **CSP Cloud Carbon Budget Burn Rate** = émissions allouées ÷ période.
  - Écart budget/réel maximal : **20 % (Crawl) / 15 % (Walk) / 12 % (Run)**.

### Seuils chiffrés (à connaître par cœur, avec leur source)

| Source | Crawl | Walk | Run |
|---|---|---|---|
| **Budgeting** actuel : écart max budget vs réel | 20 % | 15 % | 12 % |
| **Forecasting** actuel | — aucun chiffre : « chaque organisation définit son écart acceptable » | | |
| Page **Maturity Model** (exemple illustratif) : écart prévision vs réel | < 20 % | < 10 % | < 5 % |
| Ancienne page **Forecasting** : écart max prévision vs réel | 20 % | 15 % | 12 % |
| Ancienne page **Budget Management** | — | — | dans les **5 %** du budget |

### KPIs & Benchmarking
- **Définition** : *using KPIs to evaluate optimization, performance, and business value across diverse technology categories*, à tous les scopes et face aux pairs. Le benchmark compare des KPIs ; **pas de donnée parfaite** : affiner en continu.
- **Activités officielles (3 blocs)** : **Determine Organizational Benchmarks** (KPIs utiles, benchmarks internes entre équipes et scopes, benchmarks externes) · **Align KPIs and Benchmarks with Organizational Strategy** (avec Leadership et Finance, revus dans le temps, présentés en termes exécutifs) · **Drive Continuous Improvement Through Benchmarking Insights** (transformer les écarts en actions priorisées, cibles avec responsables, suivi de la maturité face aux pairs).
- 2026 : un benchmark n'a de sens qu'avec des **KPIs alignés sur les catégories technologiques** et le contexte business de chaque **FinOps Scope**, pas des valeurs par défaut propres au cloud.

| | **Benchmarking interne** | **Benchmarking externe** |
|---|---|---|
| Compare | Équipes, produits, scopes | Organisations pairs, pratiques du secteur |
| Conditions | KPIs clairement définis, objectifs transparents, données exactes, leadership qui soutient ; **gamification** / incitations possibles | **Protéger** prix, usage et infos commerciales sensibles ; données agrégées ; canaux appropriés avec gouvernance |
| Sources | Données internes, self-service | Communauté FinOps Foundation, **State of FinOps** (data.finops.org), analystes, intégrateurs, fournisseurs ; Working Groups (Run) |

- **Cost avoidance vs cost savings** :
  - **Savings / run rate reduction** : baisse de la dépense **existante** (le *run rate*) suite à une action directe : rightsizing, arrêt de ressources, décommissionnement, achat de remises. Le glossaire précise que « savings » devrait désigner la dépense **inférieure au budget** fixé par la Finance.
  - **Cost avoidance** : dépense **future évitée**, *not a reduction from the existing run rate* (ex. : mettre à jour un logiciel vieillissant pour éviter les frais de support étendu, corriger une anomalie avant qu'elle ne coûte).
  - Une revendication d'avoidance crédible exige : **baseline contrefactuelle documentée**, hypothèses de demande stables, preuve de l'intervention, **horizon de temps**, **validation après coup**.
- **Maturité** :
  - Crawl : KPIs larges ou très techniques, pas documentés de façon cohérente ; comparaisons informelles ; avoidance **affirmée sans baseline**.
  - Walk : KPIs couvrant **coût, performance, efficacité, durabilité**, standardisés ; self-service ; baseline et contrefactuel documentés **avant** de créditer une avoidance.
  - Run : KPIs curés et comparés aux niveaux équipe, produit, organisation et secteur ; reporting automatisé intégré à la planification exécutive ; réseaux de pairs de confiance ; baselines **validées** face aux résultats.
- **Personas** : Practitioner (traduit la stratégie en KPIs, capture baseline et preuves) ; Leadership (KPIs stratégiques, sponsor) ; Finance (contexte financier, unit economics, benchmarks pour budget et négociations) ; Product (KPIs produit) ; Engineering (télémétrie exacte).
- Référence : la **FinOps KPI Library** (définition, formule, exemple, sources de données par KPI).

### Unit Economics
- **Définition** : rapprocher ce que l'organisation **dépense** en technologie et la **valeur** que cette dépense crée, pour juger si la dépense est appropriée. Les unit costs sont « plus que des KPIs » : levier culturel de responsabilité partagée.
- **Activités officielles (3 blocs)** : **Define Unit Metrics which support Organizational Goals** · **Ensure Unit Economic data is available** (collecter coût et valeur, documenter sources et calculs) · **Validate Impact of Unit Metrics** (vérifier qu'elles changent les décisions ; cadence pour les adopter, modifier ou retirer).
- **Mesure de succès** : l'amélioration des **décisions**, pas l'existence de dashboards ; % d'équipes qui utilisent les unit metrics pour décider ; métriques assez stables pour **clore les débats de définition**.
- **Unit metric** = **coût (numérateur) ÷ unité d'usage ou de valeur (dénominateur)**. **Unit cost** (glossaire) = coût alloué à une unité incrémentale mesurable d'un produit ou service, souvent appelé **coût marginal**.

| Type | Exemples | Contrôle / usage |
|---|---|---|
| **Resource efficiency unit metrics** | Coût par Go stocké ou transféré, par vCPU, par siège utilisé, par token | Directement maîtrisés par Engineering |
| **Business unit metrics** | Coût par tenant, par client, par transaction, **cost to serve**, coût par dossier résolu | Arbitrages coût / vitesse / qualité / risque par Leadership et Product ; signe de **maturité** |

- **Analyse marginale** : coût marginal vs revenu marginal → **seuil de rentabilité** et marge de contribution ; si le revenu est difficile à attribuer, utiliser des proxys (demande, débit, expérience client, réduction de risque, niveaux de service).
- **Interpréter la tendance** (dans un même scope, plus utile qu'entre scopes) : la variation reflète des **économies d'échelle**, des gains de productivité ou une **dérive** (*runaway cost driver*).
  - Facture ↑ + coût unitaire ↓ → croissance saine. *« Rising costs are not always negative if proportionally more business value is being delivered. »*
  - Facture ↑ + coût unitaire ↑ → dérive à investiguer.
- **IA générative** : commencer par le coût par token, puis aller vers des résultats (coût par assistance, par action d'agent, par cas évité).
- **KPIs (exemples)** : Cost per API Call (1 200 $ ÷ 240 000 appels = 0,005 $) · Cost per GB Stored · **Data Value Density** = valeur ou revenu ÷ TCO de la data platform (≤ 1,0 = la maintenance coûte plus que le bénéfice) · **AI Initiative ROI** = (bénéfices − coûts) ÷ coûts × 100 · Time to Breakeven · CPI.
- **TCO** (glossaire) : évaluation complète des coûts IT à travers l'entreprise **dans le temps** : acquisition, gestion, support, communications, main-d'œuvre, indisponibilité, formation. En Walk, les unit economics incluent les **fully loaded costs** et le TCO.
- **Maturité** :
  - Crawl : vues techniques, coûts variables d'**une seule catégorie** (souvent le cloud public) ; « combien pour 1 000 requêtes ? » en revue de conception ; coût par token en dev.
  - Walk : métriques construites par Product, Engineering ou Leadership avec le Practitioner ; extension à d'autres catégories (SaaS, data center) ; fully loaded costs et TCO ; premières business unit metrics stables.
  - Run : **chaque scope opérationnel** a ses unit metrics, cohérentes entre catégories, à plusieurs granularités, avec **propriétaire et gouvernance** ; elles orientent tôt build vs buy, architecture, placement, migration, sourcing, pricing.
- **Personas** : Leadership choisit les unit metrics qui comptent ; Product fixe les cibles de cost to serve ; Finance aligne sur budget et prévision, règles d'allocation des fully loaded costs ; Engineering utilise les métriques d'efficacité ; Procurement s'en sert pour les renouvellements ; Practitioner documente définitions et gouvernance.
- **Sorties** : des **cibles** (fourchettes, seuils) par scope ; les définitions restent cohérentes entre scopes, les cibles diffèrent.

### Termes finance et coûts (terminologie officielle)

| Terme | Définition (paraphrase de la terminologie) | Piège d'examen |
|---|---|---|
| **Cost to Produce** | Coût total des workloads **hors production** (dev, test), comparé entre équipes et à d'autres métriques business | ≠ cost to serve |
| **Cost to Serve** | Coût des workloads **de production**, à partir de la mise en production ; sert à l'analyse de marge et d'efficacité | Business unit metric |
| **Direct cost** | Coût, fixe ou variable, attribuable à une ressource ou à un groupe de ressources précis | — |
| **Indirect cost** | Quote-part d'une dépense générale, nécessaire au fonctionnement mais non attribuable directement | Se traite comme un coût partagé |
| **Fixed / Variable cost** | Ne change pas avec le volume d'activité / varie avec le volume d'activité | Principe 6 : de plus en plus de catégories deviennent variables |
| **Contribution margin** | En général : revenu − coûts variables (par unité ou au total) | Lien avec l'analyse marginale |
| **Demand driver** | Facteur qui influence fortement l'usage des ressources (utilisateurs, commandes…) | Base de la prévision **driver-based** |
| **Activity Based Costing** | Établir les coûts directs de tâches précises, puis les attribuer aux produits et services | — |
| **CapEx** | Dépense **capitalisée** : crée un actif, amorti ou déprécié dans le temps | Achat de serveurs en data center |
| **OpEx** | Dépense d'exploitation, rattachée à la période où elle est engagée | Facture cloud à la consommation |
| **COGS** | Coûts directement liés au revenu de la période ; la facture cloud d'un produit vendu en fait souvent partie | KPI de Finance, Product et Leadership |
| **Forecast Risk Prevention** | Quand une forte hausse est prévue, le FinOps donne du feedback aux architectes **dès la conception** | Shift left |

### Formules express

| Mesure | Formule officielle | Lecture |
|---|---|---|
| Forecast Accuracy Rate | (Forecast − Actual) ÷ Forecast | Négatif = réel **au-dessus** de la prévision. Convention inverse fréquente : (Actual − Forecast) ÷ Forecast. Seule la **valeur absolue** se compare au seuil |
| Forecast Drift Rate | (Nouvelle − Ancienne prévision) ÷ Ancienne | Stabilité du modèle |
| Budget vs Actual | (Budget − Actual) ÷ Budget | Négatif = **défavorable** (dépassement) |
| Budget vs Forecast | (Budget − Forecast) ÷ Budget | Anticipe un dépassement |
| Burn rate | Dépense réelle ÷ période | Comparer au budget par période |
| Unit cost | Coût ÷ unités du business driver | Suivre la tendance |
| ROI | (Bénéfices − Coûts) ÷ Coûts × 100 | |
| CPI | Earned Value ÷ Effective Cost | > 1 = mieux que le plan |

## Mind map
```mermaid
mindmap
  root((Quantify Business Value))
    Planning and Estimating
      What if scenarios
      Engineering leads
      Range and confidence
      CPI and breakeven
    Forecasting
      Statistical model
      Trend driver rolling
      Run combines all three
      Accuracy and drift rate
    Budgeting
      Finance commitment
      Holdback reserve
      Annual to rolling quarterly
      Live thresholds before overage
      Variance 20 15 12
    KPIs and Benchmarking
      Internal teams compared
      External protect data
      KPI Library
      Avoidance needs baseline
    Unit Economics
      Cost over unit
      Resource efficiency metrics
      Business unit metrics
      Unit cost down is healthy
      TCO and fully loaded
    Savings vs Avoidance
      Savings cut run rate
      Avoidance prevents future spend
```

## Cheat codes
- **« Estimer → Prévoir → Budgéter »** (E-F-B) → l'estimation explore, la prévision modélise le prévu, le budget engage le financement.
- **« What-if = Estimating »** → scénarios alternatifs **avant** décision = Planning & Estimating ; « travail déjà prévu » = Forecasting.
- **« Histo → Rolling + Trend → + Driver »** → méthodes de prévision en Crawl, Walk, Run.
- **« Driver = indicateur métier »** → si la question cite utilisateurs actifs, commandes ou transactions comme base de la prévision, c'est driver-based.
- **« Budget 20-15-12 »** → écart max budget/réel en Crawl / Walk / Run (page Budgeting). Forecasting actuel : **pas de chiffre**, chaque organisation fixe le sien.
- **« Forecast en haut, réel en bas… non : (F − A) ÷ F »** → on divise toujours par la **référence** (prévision ou budget), jamais par le réel.
- **« Holdback = la roue de secours »** → au-delà du périmètre documenté, pour dépassements et erreurs ; se réduit quand ça se stabilise.
- **« Run = on freine avant le mur »** → seuils temps réel (alerte, approbation, throttle) **avant** le dépassement.
- **« Coût en haut, valeur en bas »** → unit metric = coût ÷ unité de valeur.
- **« Facture ↑ + unitaire ↓ = croissance saine ; facture ↑ + unitaire ↑ = dérive »**.
- **« Savings = run rate qui baisse ; Avoidance = facture future qui n'arrive pas »** → l'avoidance exige baseline contrefactuelle + validation.
- **« Interne = gamifier ; Externe = protéger »**.
- **« Produce = pré-prod, Serve = prod »** → cost to produce (hors production) vs cost to serve (production).
- **« CapEx = actif, OpEx = période »** → le cloud à la consommation est surtout de l'OpEx.
- **« Flux E-F-B : Estimating → Forecasting → Budgeting → Invoicing & Chargeback »** → chaque capability passe sa sortie à la suivante.
- **« Ancien → nouveau : Budget Management → Budgeting ; Measuring Unit Costs → Unit Economics ; Benchmarking → KPIs & Benchmarking »**.

## Pièges d'examen
- « Le budget et la prévision, c'est pareil » → **faux** : la prévision est la promesse des propriétaires ; le budget est l'engagement de financement, construit à partir des prévisions.
- « Un écart favorable au budget est toujours une bonne nouvelle » → **faux** : un fort favorable signale un budget mal estimé et des fonds immobilisés.
- « Une hausse de la facture est toujours un problème » → **faux** : regarder le coût unitaire.
- « Le budget annuel fixe est la cible » → **faux** : Run = **trimestriel glissant** ; Walk = hybride.
- « En Run, on rapproche budget et réel en fin de mois » → **faux** : on agit **avant** le dépassement avec des seuils temps réel.
- « Compter l'évitement comme des économies » → **faux** : avoidance ≠ réduction du run rate ; exige une baseline documentée.
- « Le Forecasting impose 20/15/12 % » → **piège de version** : c'était l'**ancienne** page Forecasting ; aujourd'hui, 20/15/12 est sur la page **Budgeting** (budget vs réel) et Forecasting laisse chaque organisation fixer son seuil. Si la question cite ces chiffres pour la prévision, c'est l'ancienne version : la réponse attendue reste 20/15/12.
- « Le benchmarking externe suffit pour juger la valeur » → **faux** : un input parmi d'autres, avec données sensibles protégées.
- « Attendre des données parfaites avant de définir des KPIs » → **faux** : affiner en continu.
- « Prévoir sur le coût facturé brut » → à éviter : données **amorties et ajustées des remises**.
- « Le Planning & Estimating doit être très précis dès le départ » → **faux** : en Crawl, une estimation grossière suffit ; la maturité ajoute **fourchette et niveau de confiance**.
- « Coût par vCPU = business unit metric » → **faux** : c'est une resource efficiency metric ; business = cost to serve, coût par client ou par transaction.
- « Le cost to serve inclut les environnements de dev et de test » → **faux** : c'est le **cost to produce** ; le cost to serve commence à la mise en production.
- « Un coût indirect se rattache directement à une ressource » → **faux** : c'est la définition du **direct cost** ; l'indirect est une quote-part de dépense générale.
- « Le cost to serve sert à comparer des scopes différents » → prudence : la **tendance dans un même scope** est plus exploitable.

## Exercice pratique
**Durée : 45 min.** Scope « Plateforme de paiement » (data platform Databricks + Azure). Données fictives, coût amorti et ajusté des remises.

| Mois | Dépense (k€) | Transactions (millions) | Prévision (k€) | Budget (k€) |
|---|---|---|---|---|
| Janv. | 100 | 2,00 | 98 | 110 |
| Févr. | 108 | 2,25 | 105 | 110 |
| Mars | 115 | 2,50 | 112 | 115 |
| Avr. | 124 | 2,90 | 120 | 115 |
| Mai | 132 | 3,20 | 126 | 120 |
| Juin | 140 | 3,50 | 130 | 120 |

**Questions**
1. Calculez le coût unitaire (€ pour 1 000 transactions) de chaque mois, puis l'évolution janv. → juin de la dépense, du volume et du coût unitaire.
2. Le CFO dit : « La facture a augmenté de 40 % en six mois, c'est inacceptable. » Que répondez-vous, avec le vocabulaire du framework ?
3. Calculez pour juin : Forecast Accuracy Rate (formule officielle), Budget vs Actual, Budget vs Forecast. Quel niveau de maturité l'écart budget/réel de juin respecte-t-il ?
4. Calculez la variance budgétaire cumulée sur le semestre et le burn rate mensuel moyen.
5. Classez chaque action en **savings** (réduction du run rate) ou **cost avoidance** :
   - a) Rightsizing d'un cluster Databricks existant : 20 k€ → 14 k€ par mois.
   - b) Avant le lancement d'un nouveau projet, choix d'un tier de stockage froid : estimation 10 k€ → 6 k€ par mois.
   - c) Achat d'un commitment discount (réservation) sur un usage stable existant : −8 k€ par mois.
   - d) Anomalie détectée et corrigée en 2 jours ; elle aurait coûté 15 k€ d'ici la fin du mois.
6. Quelle méthode de prévision pour : (i) l'entrepôt de reporting interne, stable depuis 2 ans ; (ii) la plateforme de paiement, dont le marketing prévoit +60 % de transactions au S2 ; (iii) l'ensemble du portefeuille, re-prévu chaque mois sur 12 mois glissants ?

<details><summary>Solution détaillée</summary>

**1. Coût unitaire** = dépense ÷ (transactions ÷ 1 000)

| Mois | Calcul | € / 1 000 tx |
|---|---|---|
| Janv. | 100 000 ÷ 2 000 | 50,00 |
| Févr. | 108 000 ÷ 2 250 | 48,00 |
| Mars | 115 000 ÷ 2 500 | 46,00 |
| Avr. | 124 000 ÷ 2 900 | 42,76 |
| Mai | 132 000 ÷ 3 200 | 41,25 |
| Juin | 140 000 ÷ 3 500 | 40,00 |

Dépense : +40 % (100 → 140). Volume : +75 % (2,0 → 3,5). Coût unitaire : **−20 %** (50 → 40).

**2. Réponse au CFO** : la dépense totale seule ne dit rien de la valeur (Unit Economics). Le volume croît plus vite que la dépense : le coût par 1 000 transactions baisse de 20 % → **économies d'échelle**, croissance saine. *Rising costs are not always negative if proportionally more business value is being delivered.* Il y aurait dérive (*runaway cost driver*) si le coût unitaire montait aussi. Proposition : faire de ce coût unitaire un KPI suivi avec une cible par scope.

**3. Juin**
- Forecast Accuracy Rate = (130 − 140) ÷ 130 = **−7,7 %** (réel au-dessus de la prévision de 7,7 % ; avec la convention (A − F) ÷ F : +7,7 %).
- Budget vs Actual = (120 − 140) ÷ 120 = **−16,7 %** (défavorable).
- Budget vs Forecast = (120 − 130) ÷ 120 = **−8,3 %** : la prévision annonçait déjà un dépassement → il fallait alerter et lancer l'escalade (holdback) **avant** la fin du mois.
- 16,7 % > 15 % (Walk) et > 12 % (Run), mais ≤ 20 % → seulement **Crawl**.

**4. Semestre**
- Dépense cumulée = 100 + 108 + 115 + 124 + 132 + 140 = **719 k€** ; budget cumulé = 110 + 110 + 115 + 115 + 120 + 120 = **690 k€**.
- Budget vs Actual = (690 − 719) ÷ 690 = **−4,2 %** : dans le seuil Run sur le semestre ; le problème est la **tendance** des derniers mois.
- Burn rate moyen = 719 ÷ 6 = **119,8 k€/mois**, contre 115 k€/mois de budget moyen.

**5. Classement**
- a) **Savings** : baisse du run rate existant (6 k€/mois) par une action directe (usage optimization).
- b) **Cost avoidance** : dépense future qui n'a jamais existé ; à documenter avec la baseline « 10 k€ estimés » (Planning & Estimating).
- c) **Savings** : rate optimization sur une dépense existante (8 k€/mois).
- d) **Cost avoidance** : dépense future évitée (KPI *Anomaly-Detected Cost Avoidance*) ; contrefactuel = 15 k€ projetés.

**6. Méthodes**
- (i) **Trend-based** (historique stable).
- (ii) **Driver-based** : le coût suit le business driver « transactions » ; avec 40 €/1 000 tx et 3,5 M × 1,6 = 5,6 M tx/mois → ≈ 224 k€/mois, à corriger des économies d'échelle attendues.
- (iii) **Rolling forecast**. En Run, on combine les trois.
</details>

## Questions d'entraînement

**Q1** *(Planning & Estimating)* — Before approving a new analytics platform, engineering wants to compare the cost and value of three candidate architectures, including a short trial deployment in a sandbox. Which FinOps capability does this activity represent?
- A. Forecasting
- B. Planning & Estimating
- C. Budgeting
- D. Unit Economics

<details><summary>Réponse</summary>**B.** Explorer plusieurs scénarios *what-if* avant décision, y compris par un trial run, c'est Planning & Estimating. A : la prévision modélise le coût du travail **déjà prévu**, pas des options alternatives. C : le budget engage un financement, il ne compare pas des architectures. D : les unit metrics peuvent nourrir l'estimation, mais l'activité décrite est une estimation de scénarios.</details>

**Q2** *(Forecasting)* — Which forecasting approach characterizes an organization at the Run maturity level?
- A. Forecasts based primarily on historical spending, updated manually
- B. A static annual forecast reconciled at year end
- C. A combination of rolling, trend-based, and driver-based models using discount-adjusted, amortized data
- D. Forecasts produced only by Finance without Engineering input

<details><summary>Réponse</summary>**C.** La page Forecasting décrit le Run comme une combinaison rolling + trend-based + driver-based, sur des données amorties et ajustées des remises. A : c'est le Crawl. B : une prévision statique est le contraire d'un modèle rolling. D : l'absence d'Engineering est un indicateur Crawl.</details>

**Q3** *(Forecasting, calcul)* — A team forecast $200,000 of cloud spend for the quarter. Actual spend was $230,000. Using the Forecast Accuracy Rate (Spend) formula, what is the variance?
- A. −15 %
- B. −13 %
- C. +13 %
- D. −30 %

<details><summary>Réponse</summary>**A.** (Forecast − Actual) ÷ Forecast = (200 000 − 230 000) ÷ 200 000 = −15 % : le réel dépasse la prévision de 15 %. B et C : on a divisé par le réel (30 000 ÷ 230 000 ≈ 13 %), or on divise par la **prévision**. D : confusion entre l'écart en dollars (30 000) et le pourcentage.</details>

**Q4** *(Unit Economics, calcul)* — Monthly spend for an e-commerce service grew from $80,000 to $100,000 while orders grew from 400,000 to 625,000. What is the best interpretation?
- A. Spend is up 25 %, so the team must cut costs immediately
- B. Cost per order fell from $0.20 to $0.16, a 20 % improvement indicating economies of scale
- C. Cost per order rose from $0.16 to $0.20, indicating a runaway cost driver
- D. Unit cost cannot be assessed without external benchmarks

<details><summary>Réponse</summary>**B.** 80 000 ÷ 400 000 = 0,20 $ ; 100 000 ÷ 625 000 = 0,16 $ → −20 %. La dépense monte mais le coût unitaire baisse : croissance saine. A : réaction « coupez tout » contraire au principe de valeur business. C : calcul inversé. D : la tendance dans un même scope suffit ; elle est même plus exploitable qu'une comparaison externe.</details>

**Q5** *(Budgeting)* — According to the FinOps Framework, what best distinguishes a budget from a forecast?
- A. A budget is the organization's commitment to fund owners at a set level; a forecast is the owners' model and promise of the cost and value of planned work
- B. A budget is calculated by Engineering; a forecast is set by Leadership
- C. They are the same artifact at different maturity levels
- D. A forecast is fixed for the fiscal year; a budget is updated monthly

<details><summary>Réponse</summary>**A.** La page Budgeting oppose l'engagement de financement (budget) et la promesse des propriétaires de délivrer de la valeur pour cette dépense (forecast) ; le budget se construit à partir des prévisions. B : c'est la Finance qui compile les budgets. C : ce sont deux capabilities distinctes. D : c'est l'inverse : la prévision est mise à jour (rolling), et le budget va de l'annuel vers le trimestriel glissant.</details>

**Q6** *(Budgeting)* — A product team expects to exceed its quarterly budget because of an unplanned load test. After investigating and optimizing, what is the next step in the framework's escalation process?
- A. Immediately ask Leadership for a new annual budget
- B. Request holdback funding from the budget owner
- C. Stop all workloads until the next budget cycle
- D. Reclassify the overage as cost avoidance

<details><summary>Réponse</summary>**B.** Escalade : alerte de seuil → analyse et optimisation → **demande de holdback au propriétaire du budget** → propriétaire supérieur ou Finance → Leadership. A : on saute des étapes ; Leadership intervient en dernier. C : couper sans analyse est contraire à la recherche de valeur. D : un dépassement n'est pas de l'avoidance, et ce serait masquer l'écart.</details>

**Q7** *(KPIs & Benchmarking)* — An engineering lead claims $50,000 in "cost avoidance" from redesigning a pipeline. At Walk maturity, what must exist before this claim is credited?
- A. A vendor invoice showing a lower bill than last month
- B. A documented baseline and counterfactual defined before the intervention
- C. Approval from Procurement
- D. An external benchmark from a peer company

<details><summary>Réponse</summary>**B.** En Walk, baseline et contrefactuel sont documentés **avant** de créditer une avoidance (en Run, ils sont aussi validés après coup). A : une facture en baisse traduit une réduction du run rate (savings) ; l'avoidance porte sur une dépense future qui n'apparaît pas sur la facture. C : Procurement n'est pas le garant de la mesure. D : un benchmark externe ne prouve pas l'effet d'une intervention interne.</details>

**Q8** *(KPIs & Benchmarking)* — A FinOps team wants to compare its cost-per-customer KPI with other companies in its industry. What is the most important consideration?
- A. Share detailed pricing and discount data so the comparison is precise
- B. Only internal benchmarking is allowed by the FinOps Framework
- C. Protect pricing, usage, and other commercially sensitive information, using aggregated data through appropriate channels
- D. Wait until perfect data is available before benchmarking

<details><summary>Réponse</summary>**C.** Le benchmarking externe doit protéger les données sensibles, avec des données agrégées et des canaux encadrés (communauté FinOps Foundation, State of FinOps, analystes). A : c'est précisément ce qu'il faut protéger. B : le framework encourage aussi le benchmarking externe. D : le framework dit de ne pas attendre une information parfaite et d'affiner en continu.</details>

**Q9** *(KPIs & Benchmarking / Unit Economics)* — Which action is an example of cost avoidance rather than cost savings?
- A. Rightsizing over-provisioned VMs, reducing daily spend from $100 to $40
- B. Purchasing a commitment discount for existing steady-state usage
- C. Upgrading aging software to prevent future extended-support fees
- D. Decommissioning an unused development environment

<details><summary>Réponse</summary>**C.** Le glossaire FinOps prend exactement cet exemple : agir pour éviter une dépense future. A, B, D : réductions du **run rate** existant par une action directe (rightsizing, achat de remises, décommissionnement), donc des savings / run rate reductions.</details>

**Q10** *(Budgeting, calcul)* — A business unit had a quarterly budget of $500,000 and actual spend of $570,000. Using the Budgeting capability's maximum variance by maturity level (Crawl 20 %, Walk 15 %, Run 12 %), which level does this result satisfy at best?
- A. Run
- B. Walk
- C. Crawl only
- D. None of them

<details><summary>Réponse</summary>**B.** (500 000 − 570 000) ÷ 500 000 = −14 % → |14 %| ≤ 15 % (Walk) mais > 12 % (Run). A : 14 % dépasse 12 %. C : Crawl est respecté, mais Walk aussi ; la question demande le meilleur niveau. D : faux, 14 % < 20 %. (Diviser par le réel, 70 000 ÷ 570 000 ≈ 12,3 %, donnerait aussi Walk, mais la formule officielle divise par le **budget**.)</details>

**Q11** *(Unit Economics, terminologie)* — A team tracks the total monthly cost of its development and test environments and compares it across teams. Which FinOps term describes this measure?
- A. Cost to serve
- B. Cost to produce
- C. Contribution margin
- D. Cost of goods sold

<details><summary>Réponse</summary>**B.** La terminologie FinOps définit le *cost to produce* comme le coût total des workloads **hors production**, comparé entre équipes. A : le *cost to serve* commence à la mise en production. C : revenu − coûts variables. D : coûts directement liés au revenu de la période, donc surtout la production.</details>

**Q12** *(Termes finance)* — A company moves a workload from purchased data-center servers to on-demand public cloud. How does the accounting nature of the spend typically change?
- A. From OpEx to CapEx
- B. From CapEx to OpEx
- C. From fixed to indirect cost
- D. It does not change

<details><summary>Réponse</summary>**B.** L'achat de serveurs est capitalisé (**CapEx** : un actif amorti dans le temps) ; la consommation cloud est une dépense de la période (**OpEx**). A : c'est l'inverse. C : fixe/variable et direct/indirect sont deux axes différents. D : faux, d'où les frustrations de la Finance avec les « modèles CapEx/OpEx hérités ».</details>

## Auto-test
1. Quelle capability compare plusieurs scénarios « what-if » avant une décision d'architecture ?
<details><summary>Réponse</summary>Planning & Estimating (menée par Engineering avec le soutien du FinOps). En Run, chaque estimation porte une fourchette et un niveau de confiance explicites.</details>

2. Qu'est-ce qu'un holdback ?
<details><summary>Réponse</summary>Un financement accordé au propriétaire du budget au-delà du périmètre documenté, réservé aux changements, dépassements, erreurs de prévision et petites corrections. Il se réduit quand les workloads se stabilisent, et on le récupère pour un usage productif une fois les risques compris.</details>

3. Quelle méthode de prévision est caractéristique du niveau Run ?
<details><summary>Réponse</summary>La combinaison rolling + trend-based + driver-based, qui inclut les opportunités d'usage optimization, sur des données amorties et ajustées des remises, avec flux automatisé vers la comptabilité.</details>

4. Donnez un exemple de resource efficiency metric et un exemple de business unit metric.
<details><summary>Réponse</summary>Resource efficiency : coût par Go stocké, par vCPU, par siège utilisé ou par token. Business unit : cost to serve, coût par client, par transaction ou par dossier résolu.</details>

5. Quelle précaution pour le benchmarking externe ?
<details><summary>Réponse</summary>Protéger les prix, l'usage et les autres informations commerciales sensibles ; préférer des données agrégées et des canaux encadrés (communauté FinOps Foundation, State of FinOps, analystes).</details>

## Sources
- https://www.finops.org/framework/domains/quantify-business-value/
- https://www.finops.org/framework/capabilities/planning-estimating/
- https://www.finops.org/framework/capabilities/forecasting/
- https://www.finops.org/framework/previous-capabilities/forecasting/ (ancienne version : seuils 20/15/12 et tableau des méthodes)
- https://www.finops.org/framework/capabilities/budgeting/
- https://www.finops.org/framework/previous-capabilities/budget-management/ (ancienne version : Run dans les 5 %)
- https://www.finops.org/framework/capabilities/kpis-benchmarking/
- https://www.finops.org/framework/capabilities/unit-economics/
- https://www.finops.org/assets/terminology/ (cost to produce / cost to serve, direct / indirect cost, CapEx / OpEx, COGS, demand driver, BvA)
- https://www.finops.org/wg/finops-kpis/ (FinOps KPI Library)
- https://www.finops.org/kpi/percentage-variance-of-budgeted-vs-actual-csp-cloud-spend/
- https://www.finops.org/insights/2024-finops-framework/
- https://www.finops.org/insights/2026-finops-framework/

Contenu paraphrasé du FinOps Framework (FinOps Foundation, CC BY 4.0).
