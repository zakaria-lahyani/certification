# Technology Categories — FinOps Certified Practitioner
> Fiche détaillée du sujet « Technology Categories » de la mind map de [01 — Définition, principes, scopes et personas](../01-principes-scopes-personas.md). Domaine officiel : **Scopes et catégories technologiques** (programme du [README](../../README.md) ; l'examen blanc l'estime dans « Phases, maturité et scopes », environ 6 questions sur 50, car la FinOps Foundation ne publie pas de pondération officielle).

## L'essentiel en 5 lignes
- Principe : une technology category décrit **ce qu'on consomme** (le *what*) ; chacune a ses modèles d'achat, de prix, de visibilité et d'exploitation.
- **7** catégories sur la page d'accueil, liste ouverte : AI, Public Cloud, SaaS, Data Platform, Private Cloud, Licenses, Data Center.
- **5** ont une page dédiée (AI, SaaS, Data Cloud Platforms, Data Center, Public Cloud) ; Private Cloud et Licenses n'en ont pas.
- Chaque page suit le même plan : Considerations, Personas, Domains & Capabilities, Measures of Success & KPIs, **FOCUS Alignment**.
- Public Cloud reste la catégorie **principale** ; l'IA **traverse** les catégories et fait de non-techniciens des « Engineers ».

## Vue d'ensemble

Définition officielle : les technology categories sont *"types of technology through which organizations consume and spend on IT resources and services"*, chacune avec ses ***procurement models, pricing constructs, cost visibility characteristics, and operational dynamics***. Un scope peut traverser plusieurs catégories ([03 — Scopes](03-scopes.md)).

| Famille (mnémo) | Catégorie (page d'accueil) | Page dédiée | Modèle de coût dominant |
|---|---|---|---|
| Infra | **Public Cloud** | *FinOps for Public Cloud* | Consommation, engagements, ou les deux |
| Infra | **Private Cloud** | Non | Non détaillé par le Framework (pas de page dédiée) |
| Infra | **Data Center** | *FinOps for Data Center* | Investissements (CAPEX) et coûts d'exploitation, refacturation interne |
| Logiciel | **SaaS** | *FinOps for SaaS* | Par utilisateur/appareil, à la consommation, ou hybride |
| Logiciel | **Licenses** | Non | Contrats et droits d'usage (*entitlements*) |
| Data / IA | **Data Platform** (page : *Data Cloud Platforms*) | *FinOps for Data Cloud Platforms* | Activité : requêtes, données scannées, crédits, DBU, slots |
| Data / IA | **AI** | *FinOps for AI* | Tokens, appels API, GPU, multi-catégories |

- Moyen mnémotechnique : **« là où ça tourne, ce qu'on loue, ce qui calcule »** → Infra (3) · Logiciel (2) · Data-IA (2).
- La page *Technology Categories* précise que chaque page explique comment définir des scopes, comment les capabilities soutiennent les activités clés, comment les personas sont impliquées, quels KPIs mesurer et comment unifier les données avec **FOCUS**.
- FAQ 2026 : le Framework **ne définit pas toutes les catégories possibles** ; les pages couvrent les plus courantes.

### Lien avec le principe 6
*"Each technology category — public cloud, data center, SaaS, Licenses, Data Cloud Platforms, etc. — entails cost models that have pros and cons for any business."* Le praticien doit connaître le modèle de coût de chaque catégorie pour décider ([02 — Six principes](02-six-principes.md)).

## Public Cloud et Private Cloud

### Public Cloud : définition officielle
- Page de synthèse : *"Managing and optimizing cloud-based consumption in support of business outcomes such as cost efficiency, scalability, and delivery velocity."*
- Page dédiée : focus sur les données de facturation des fournisseurs, la télémétrie des ressources et l'activité des services **IaaS et PaaS** (la page dédiée cite *agility* au lieu de *scalability*).
- Facturation *"based on consumption, commitment, or a combination of both"*.
- Public Cloud reste *"a primary Technology Category of FinOps"* : le FinOps est né de son modèle de coût variable, et c'est la catégorie où l'adoption de **FOCUS** est la plus complète.

### Points d'attention officiels (Public Cloud)

| Considération | Ce qu'il faut retenir |
|---|---|
| **Commitment Discount Management** | Reserved instances, savings plans, committed use discounts : équilibrer couverture, flexibilité et utilisation |
| **Tagging and Allocation at Scale** | Tags + hiérarchie de comptes ; standards cohérents et applicables = défi de gouvernance permanent |
| **Multi-Cloud Complexity** | Normaliser les données entre fournisseurs ; **FOCUS** réduit l'effort |
| **Pace of Service Evolution** | Nouveaux services, prix et options d'achat en continu |
| **Native Tooling and Third-Party Ecosystem** | Outils natifs matures + outils tiers ; les choisir sur des critères de résultat |
| **Anomaly Detection and Spend Governance** | L'élasticité fait monter la dépense vite : détection et garde-fous automatisés |
| **Shared Responsibility for Cost** | Le coût dépend de FinOps, Engineering, Product, Finance, Procurement |
| **Workload Placement and Architecture** | Le choix des services et de l'emplacement a un impact matériel |
| **Sustainability and Carbon Visibility** | Données carbone par région et par service |
| **Unit Economics at Cloud Scale** | La granularité des données permet des unit costs détaillés |

### KPI exemple : COIN (Cost Optimization Index)
Formule officielle : **COIN Score = [1 − (Total Savings Opportunity / Total Cost)] × 100**. *"Think of it as the inverse of waste."*

Calcul : une équipe dépense 200 000 $ ; les recommandations identifient 30 000 $ d'économies possibles.
1. 30 000 / 200 000 = 0,15.
2. 1 − 0,15 = 0,85.
3. COIN = **85**. Plus le score est proche de 100, moins il reste de gaspillage.

Détails : [Usage Optimization](../05-optimize-usage-cost/02-usage-optimization.md).

### Private Cloud
- Listée sur la page d'accueil, **sans page dédiée**.
- La Foundation la cite dans l'élargissement du FinOps : le community *"is increasingly managing on-premises private clouds"*, qui présentent les mêmes défis que le public cloud (gros volumes de données, consommation variable constatée après coup).

## Data Center

### Définition officielle
*"Improving visibility and decision-making for on-premises infrastructure investments. FinOps Capabilities are applied to data center usage and costs to support planning, allocation, and optimization decisions that align capacity, consumption, and business demand."*

### Deux éléments clés

| Élément | Description officielle (paraphrase) |
|---|---|
| **Asset Cost** | Connaître les actifs et coûts sous-jacents assez finement pour **tarifer et refacturer** les services du data center |
| **Service Chargeback** | Définir comment les services du data center sont **offerts, tarifés et consommés** par les équipes engineering et produit |

- Les organisations veulent comprendre le coût des charges on-premises *"with the same accuracy and transparency they expect from public cloud"*.
- La planification de capacité classique est **complétée par un modèle de coût et d'usage à la consommation**.
- Lien avec la guidance **FEED** (*FinOps-Enabled Executive Decisions*) : prix internes clairs, unit economics, données alignées sur FOCUS → modélisation de scénarios et décisions de placement.

### Considérations officielles (extrait)
- **Time Horizons** : court terme (mois), moyen terme (années), long terme (cinq ans ou plus).
- **Layered Approach** : compute, stockage, réseau, chacun avec ses propriétaires.
- **Procurement vs. Provisioning** : décalage entre cycles d'achat et besoins temps réel.
- **Capital Commitments vs. Elastic Acquisition**, **CAPEX vs. OPEX**.
- **Facility** : énergie, refroidissement, bâtiment.
- **Total Cost of Ownership**, **Hybrid Solutions**, **Waste**, **Billing or Chargeback Model**.

### KPI exemple : PUE
Formule officielle : **Power Usage Effectiveness (PUE) = Total Facility Power / IT Equipment Power**.

Calcul : le site consomme 1 500 kW au total, dont 1 000 kW pour les équipements IT.
1. PUE = 1 500 / 1 000 = **1,5**.
2. Lecture : pour 1 kW utile à l'IT, 0,5 kW part en refroidissement, distribution électrique, etc. Plus le PUE est proche de 1, plus le site est efficace.

## SaaS et licences

### SaaS : définition officielle
*"Governing and optimizing managed software spending to support organizational value creation. FinOps Capabilities are applied to SaaS usage data to improve visibility, strengthen accountability, and enable data-driven decisions across decentralized purchasing models."*

- Défi propre : achats **décentralisés**, y compris par **carte bancaire d'entreprise**.

### Considérations officielles (SaaS)

| Considération | Ce qu'il faut retenir |
|---|---|
| **SaaS Pricing Models** | *License-Based* (par utilisateur/appareil), *Consumption-Based*, ou hybride |
| **SaaS Taxonomy** | Horizontal vs Vertical ; **Core vs Long-Tail** : gestion rapprochée des plus gros postes |
| **Procurement Channels** | Éditeur direct, VAR, MSP, marketplaces cloud |
| **Discovery & Inventory** | Détecter le *Shadow SaaS* : données financières, logs SSO, CASB |
| **Cost Allocation & Accountability** | Showback ou chargeback pour imputer **100 %** de la dépense SaaS |
| **Continuous Optimization** | Rightsizing de licences (tier inférieur), récupération des sièges inactifs, rationalisation des doublons |
| **Contract Management** | Dates de renouvellement, préavis, reconduction tacite, garanties de prix, *true-up*, entitlements |
| **Build vs. Buy** | Comparer construire et acheter sur le TCO |
| **Intersecting Disciplines** | ITAM, **SAM**, Procurement, Legal, Security |

### KPIs SaaS avec formule
- **License Utilization Rate = (Assigned Licenses / Purchased Licenses) × 100**.
- **SaaS Unit Cost = Total SaaS Cost / Total Units of Consumption** (utilisateur actif, transaction, appel API, volume de données).

Calcul : 1 000 sièges achetés, 750 attribués ; coût annuel 360 000 $ ; 600 utilisateurs réellement actifs.
1. License Utilization Rate = 750 / 1 000 × 100 = **75 %** → 250 sièges à récupérer ou à ne pas renouveler.
2. SaaS Unit Cost par utilisateur actif = 360 000 / 600 = **600 $** par an, contre 360 $ si l'on divisait par les 1 000 sièges achetés.
3. Lecture : diviser par les licences achetées masque la sous-utilisation ; la Foundation recommande une unité de **consommation**.

### Licenses
- Listée sur la page d'accueil, **sans page dédiée** ; traitée par la capability **Licensing & SaaS** (domaine Optimize Usage & Cost) et en lien avec l'allied persona **ITAM**. Voir [Licensing & SaaS](../05-optimize-usage-cost/04-licensing-saas.md) et [06 — Allied Personas](06-allied-personas.md).

## Data platforms et IA

### Data Cloud Platforms : définition officielle
*"Governing and optimizing consumption based data and analytics spend… FinOps Capabilities are applied to workload telemetry (queries, jobs, pipelines, and platform metadata)…"* en reliant les exports de facturation aux unités consommées (**credits, DBUs, slots**). Exemples cités par le Framework 2026 : **Snowflake, Databricks, BigQuery**.

| Considération officielle | Idée |
|---|---|
| **Virtual currency management** | Crédits, DBU, slots : unités propres à la plateforme |
| **Decoupled storage and compute** | Comportements de coût distincts |
| **Network and data movement costs** | Transferts, réplication, accès inter-régions |
| **Shared resource attribution** | Warehouses ou clusters mutualisés entre équipes |
| **Query-level granularity** | Optimiser requête par requête, job par job |
| **Consumption volatility** | Automatisation, data science, traitements saisonniers |
| **Commitment-based contracts** | Capacité prépayée, conditions de report (*rollover*) |
| **AI/ML cost modeling** | Entraînement, fine-tuning, serving |

### FOCUS et les virtual currencies
- *"FOCUS 1.2 unifies SaaS and PaaS billing data into the same schema as core cloud spend. This includes Virtual Currencies."*
- Une *virtual currency* est *"a provider-defined unit of account—such as a 'credit,' 'token,' or 'DBU'"*.
- Exemple officiel (Snowflake) : `ConsumedQuantity` = 25, `ConsumedUnit` = Credit, `PricingCurrency` = USD, `PricingCurrencyListUnitPrice` = 3, `PricingCurrencyContractedUnitPrice` = 2.7.
- Calcul : `PricingCurrencyEffectiveCost` = 25 × 2,70 = **67,50 USD** ; au prix catalogue, 25 × 3 = 75 USD ; remise négociée = 7,50 USD (10 %).
- La dernière version publiée sur focus.finops.org est **FOCUS v1.5**. Détails : [FOCUS](../03-understand-usage-cost/02-focus.md).

### AI : définition officielle
*"Addressing the cost complexity, faster development cycle, spend unpredictability, and the need for a greater degree of policy and governance to support innovation through allocation, forecasting, and optimization decisions that align consumption, investment, and business value."*

### Pourquoi l'IA est différente (page officielle)
- Elle **traverse les catégories** : data center, contrats d'entreprise avec des sociétés d'IA, SaaS, petits fournisseurs de modèles, *neo-clouds* IA, hyperscalers.
- Questions venant d'un **public plus senior** ; attentes différentes (insights plus rapides, innovation avant gouvernance en phase d'expérimentation).
- Moins de modèles d'architecture éprouvés, plus d'**expérimentation**, plus d'**anomalies**, plus de fournisseurs, canaux d'achat variés.
- **Des non-techniciens deviennent « Engineers »** en créant des applications IA : ils endossent la persona Engineering ([05](05-core-personas.md)).
- Capabilities à surveiller : Allocation plus complexe ; Forecasting plus variable (fenêtres plus courtes) ; Unit Economics pour comparer les projets ; Rate Optimization délicate (usage en rafales vs pénurie de ressources) ; Practice Operations et Education ; **Policy & Governance** à faire mûrir, pas à abandonner.
- Tous les coûts d'IA n'ont pas à entrer dans un nouveau scope : on crée une **loupe** sur la partie à traiter différemment.

### KPIs IA avec formule

| KPI | Formule officielle |
|---|---|
| Cost per Inference | Total Inference Costs / Number of Inference Requests |
| Cost per Token | Total Cost / Number of Tokens Used |
| Resource Utilization Efficiency | Actual Resource Utilization / Provisioned Capacity |
| Anomaly Cost % | Total Cost of Anomaly Spikes / Total AI Spend |
| Time to Breakeven (days) | Total Cost of AI Service / daily Cost of Alternative solution |

Calcul : un assistant IA coûte 90 000 $ ; faire la même tâche à la main coûte 1 500 $ par jour.
1. Time to Breakeven = 90 000 / 1 500 = **60 jours**.
2. Si le forecast prévoyait 30 jours, l'écart de 30 jours mesure le retard de bénéfice.

### FOCUS et l'IA
- Pas de colonne spécifique IA : on utilise les **SKU IDs** des tokens, `ConsumedUnit` (tokens) et `ConsumedQuantity`.
- Les données IA s'**ajoutent** aux données cloud et data center, en plus fin et en plus volumineux.

## Tableaux de comparaison / de décision

### Quelle catégorie, quel défi principal ?

| Catégorie | Défi FinOps typique | Capability phare |
|---|---|---|
| Public Cloud | Engagements, tagging à l'échelle, multi-cloud | Rate Optimization, Allocation |
| Private Cloud / Data Center | Coût des actifs, refacturation interne, horizons longs | Allocation, Invoicing & Chargeback |
| SaaS | Achats décentralisés, Shadow SaaS, sièges inutilisés | Licensing & SaaS |
| Licenses | Conformité, entitlements, true-up | Licensing & SaaS, Intersecting Disciplines (ITAM) |
| Data Platform | Monnaies virtuelles, compute mutualisé | Allocation, Usage Optimization |
| AI | Imprévisibilité, multi-catégories, non-techniciens | Forecasting, Unit Economics, Governance |

### Catégorie ou scope ?

| Énoncé | Réponse |
|---|---|
| « Toute la dépense SaaS de l'entreprise » | Une **catégorie** |
| « La dépense liée au lancement du produit X, sur cloud + SaaS » | Un **scope** |
| « Public Cloud, SaaS, Data Center » dans une question récente | Des **technology categories** |
| Les mêmes dans une question datée de 2025 | Les premiers **scopes** de 2025 |

## Pièges d'examen
- « Le FinOps ne concerne que le public cloud » : faux ; 7 catégories sur la page d'accueil, et la liste est ouverte.
- « Il y a 7 pages dédiées » : faux ; **5** pages dédiées, Private Cloud et Licenses n'en ont pas.
- « Data Platform » et « Data Cloud Platforms » sont deux catégories : faux ; c'est la même (libellé court sur l'accueil, long sur la page).
- Confondre catégorie et scope : la catégorie décrit la **technologie**, le scope la **décision business**.
- Croire que FOCUS ne couvre que le cloud : FOCUS 1.2 couvre SaaS, PaaS et les virtual currencies.
- Croire que l'IA est une simple sous-partie du public cloud : elle **traverse** plusieurs catégories.
- Utiliser les licences achetées comme dénominateur d'un SaaS unit cost : la Foundation préfère une **unité de consommation**.
- « Public Cloud n'est plus la catégorie principale » : faux, elle reste *primary*.

## Questions flash
1. Combien de technology categories sur la page d'accueil, et lesquelles ?
<details><summary>Réponse</summary>

**7** (plus « + ») : AI, Public Cloud, SaaS, Data Platform, Private Cloud, Licenses, Data Center.
</details>

2. Quelles catégories ont une page dédiée ?
<details><summary>Réponse</summary>

**5** : AI, SaaS, Data Cloud Platforms, Data Center, Public Cloud.
</details>

3. Quelles quatre caractéristiques distinguent une catégorie ?
<details><summary>Réponse</summary>

***Procurement models, pricing constructs, cost visibility characteristics, operational dynamics***.
</details>

4. Formule du License Utilization Rate ?
<details><summary>Réponse</summary>

(Assigned Licenses / Purchased Licenses) × 100.
</details>

5. Total Savings Opportunity 30 000 $, Total Cost 200 000 $. COIN ?
<details><summary>Réponse</summary>

[1 − 30 000 / 200 000] × 100 = **85**.
</details>

6. Qu'est-ce qu'une virtual currency selon FOCUS ?
<details><summary>Réponse</summary>

Une unité de compte définie par le fournisseur (crédit, token, DBU) pour mesurer et tarifer la consommation ; FOCUS 1.2 l'intègre.
</details>

7. Deux éléments clés pour intégrer le data center ?
<details><summary>Réponse</summary>

**Asset Cost** et **Service Chargeback**.
</details>

8. Pourquoi l'IA élargit-elle la persona Engineering ?
<details><summary>Réponse</summary>

Des non-techniciens créent des applications IA : ils endossent les responsabilités d'Engineering.
</details>

9. PUE d'un site à 1 500 kW total dont 1 000 kW IT ?
<details><summary>Réponse</summary>

**1,5**.
</details>

10. Le Framework définit-il toutes les catégories possibles ?
<details><summary>Réponse</summary>

Non : les pages couvrent les plus courantes ; on applique le Framework à toute catégorie pertinente.
</details>

## Sources
- https://www.finops.org/framework/technology-categories/ — définition, 5 pages dédiées et leurs résumés
- https://www.finops.org/framework/ — les 7 catégories et le « + » de la page d'accueil
- https://www.finops.org/framework/technology-categories/public-cloud/ — considérations, COIN, adoption FOCUS
- https://www.finops.org/framework/technology-categories/saas/ — considérations, License Utilization Rate, SaaS Unit Cost, FOCUS 1.2
- https://www.finops.org/framework/technology-categories/data-center/ — Asset Cost, Service Chargeback, considérations, PUE, FEED
- https://www.finops.org/framework/technology-categories/data-cloud-platforms/ — virtual currencies, exemple Snowflake en colonnes FOCUS
- https://www.finops.org/framework/technology-categories/ai/ — spécificités de l'IA, KPIs (cost per inference, per token, time to breakeven), FOCUS et tokens
- https://www.finops.org/insights/2026-finops-framework/ — pages de catégories ajoutées en 2026, Public Cloud *primary*, liste non exhaustive
- https://www.finops.org/insights/changes-to-finops-definition/ — private clouds on-premises dans le périmètre du FinOps
- https://focus.finops.org/focus-specification/ — FOCUS v1.5 indiquée comme *latest*
- Contenu FinOps Foundation sous licence CC BY 4.0, cité et paraphrasé.
