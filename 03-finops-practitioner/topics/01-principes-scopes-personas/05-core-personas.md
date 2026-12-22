# Core Personas — FinOps Certified Practitioner
> Fiche détaillée du sujet « Core Personas » de la mind map de [01 — Définition, principes, scopes et personas](../01-principes-scopes-personas.md). Domaine officiel : **Personas** (programme du [README](../../README.md) ; l'examen blanc l'estime à environ 6 questions sur 50 sous « Personas et collaboration », car la FinOps Foundation ne publie pas de pondération officielle).

## L'essentiel en 5 lignes
- Principe : une persona est un **groupe de parties prenantes**, pas un poste ; une personne peut en cumuler plusieurs.
- 6 core personas, toujours engagées : **FinOps Practitioner, Engineering, Finance, Product, Procurement, Leadership** (« 3P qui FÊLent »).
- Le FinOps n'est pas réservé à l'équipe FinOps : *"not only the FinOps team"* ; toutes les personas le pratiquent.
- Primary goals : Practitioner, accountability ; Engineering, coût-vitesse-qualité ; Finance, budget et forecast ; Product, prix prévisible ; Procurement, fournisseurs ; Leadership, alignement.
- Product fournit le **côté valeur** des unit economics ; le FinOps central mène les engagements, avec Procurement et Leadership.

## Généralités sur les personas

### Définitions officielles
- *"Implementing FinOps requires many stakeholders, or Personas, in an organization to work collaboratively with the FinOps team."*
- *"Personas represent broad stakeholder groups that must collaborate, not individual people."* *"In very small organizations, a single person may perform the duties of multiple FinOps Personas."*
- *"It is not only the FinOps team who perform FinOps activities."* Page d'accueil : *"Core Personas are always engaged in a FinOps practice."*
- **Core Personas** : *"Personas who will always be involved in the practice of FinOps"* ; elles apportent *"all of the organizational disciplines to successfully use cloud effectively"*.
- Chacune a ses *perspectives, challenges, metrics and outcomes*, parfois différents des autres.
- Chaque page persona suit la même structure : **Primary Goal**, description, **Objectives**, **Challenges**, **Key Metrics**, **FinOps Benefits**, rôles typiques.

### Historique des noms (Framework 2024)

| Ancien nom | Nom actuel | Raison officielle |
|---|---|---|
| Executive(s) | **Leadership** | L'alignement de **tous** les niveaux de direction est nécessaire |
| Engineering & Operations | **Engineering** | Nommer un domaine d'activité, pas un titre de poste |
| Business/Product Owner | **Product** | Idem |
| FinOps Practitioner, Finance, Procurement | inchangés | — |

- 2024 : regroupement en **Core** et **Allied** ; les rôles des core personas *"have remained unchanged"*.

## FinOps Practitioner : faire le pont

### Primary Goal et description
- ***"Drive a culture of accountability and data-backed decision making in the organization through best practices, education, and value realization."***
- Il **fait le pont** entre business, engineering et finance, et permet des décisions fondées sur des preuves *"at the speed each technology category requires"*.
- Il établit la culture FinOps, partage les principes et capabilities, aide à créer des modèles d'action prescriptifs, et **exécute les fonctions FinOps centrales**.
- Il peut être **dédié** ou exercer le FinOps **en plus d'un autre rôle**.
- Titres typiques : FinOps Team Lead, FinOps Analyst, FinOps Practitioner, Director/Manager/VP of FinOps, ou Director of Infrastructure.

### Fiche persona

| Rubrique | Contenu officiel |
|---|---|
| **Responsabilités FinOps** | Broad Technical Proficiency · Analytical Skills · Cost Management and Optimization · Collaboration and Communication · FinOps Practice Continuous Improvement · Problem-Solving · Change Management · FinOps Team Leadership and Centralized FinOps Functions |
| **Objectives** | Culture d'accountability sur toutes les catégories · exprimer la valeur à tous les niveaux · encourager la collaboration · diffuser les bonnes pratiques · créer des **benchmarks** · visibilité et transparence · créer ou alimenter **budgets et forecasts** |
| **Challenges** | Paysage technologique divers et changeant · **accès et cohérence des données** · responsabilité distribuée · **adoption culturelle à l'échelle** · relier tous les coûts à la stratégie |
| **Key Metrics** | Lien clair valeur ↔ dépense · forecasts précis · **faible variance budgétaire** · cohérence des données entre catégories · efficacité des coûts · fonctions centrales efficaces · décisions à la bonne cadence par catégorie |
| **FinOps Benefits** | Vue centrale du coût et de l'usage · accountability alignée · **confiance dans les données**, budgets et forecasts · communication transparente |

- Rôles d'origine fréquents : Data Engineer / BI Analyst, Systems Administrator, Technology Finance Analyst, Software/DevOps Engineer, Project/Program Manager, Data Analyst/Scientist, Enterprise/Solution Architect, **Technology Procurement Analyst** (SaaS et licences), IT Manager/Director.

## Engineering : posséder l'usage

### Primary Goal et description
- ***"Deliver technology solutions that balance cost, speed, and quality to achieve organizational objectives."***
- Engineering *"architects, builds, runs, and supports"* les services technologiques.
- Le FinOps lui fournit des **données normalisées de coût et d'usage**, utilisées comme les autres métriques de performance (résilience, disponibilité).
- Activités d'usage citées : *"selecting appropriate resource locations, rightsizing usage…, workload management to only run resources when needed, removing unused resources, and monitoring for spending anomalies"*.
- Persona très large : architectes, leads, développeurs, SRE, DevOps, platform engineering, infrastructure et opérations…
- ***"anyone who is developing and delivering technology solutions is considered in the Engineering persona"*** : un non-technicien qui construit une application IA endosse cette persona.

### Fiche persona

| Rubrique | Contenu officiel |
|---|---|
| **Responsabilités FinOps** | Architecture and Design · Cloud Infrastructure and Platform Management · Application and Services Development and Deployment · Cost Management and Resource Optimization · Monitoring and Alerting · Security and Compliance · Automation and Tooling Implementation · Sustainability Considerations |
| **Objectives** | Solutions performantes et efficientes au bon endroit · décisions **cost-aware le plus tôt possible** · patterns standardisés · répondre aux **anomalies** de son périmètre · travailler avec FinOps, Product, Leadership · usage qui facilite l'allocation et réduit le gaspillage |
| **Challenges** | Paysage changeant · **incitations contradictoires** (vite, features, optimiser) · manque de visibilité du coût, surtout cloud et IA · **propriété des services difficile à identifier** · coûts des nouvelles features difficiles à prévoir |
| **Key Metrics** | **Revenue per unit of infrastructure costs** · **Cost per deployed service** · **Service utilization rates** · Showback & Chargeback of IT costs to the business |
| **FinOps Benefits** | Visibilité du coût **plus proche du temps réel** · lien avec le **value component of unit economics** · ***"Centralized FinOps function shares responsibility for purchasing and discounting components of cost"*** · incitation à une bonne architecture |

### Exemple chiffré : un KPI Engineering
Revenue per unit of infrastructure costs : revenu mensuel 2 000 000 $, coût d'infrastructure 250 000 $.
1. 2 000 000 / 250 000 = **8 $ de revenu par dollar d'infrastructure**.
2. Le mois suivant : revenu 2 400 000 $, coût 280 000 $ → 2 400 000 / 280 000 ≈ **8,57 $**.
3. Le coût a augmenté de 12 %, mais le ratio s'améliore : l'investissement crée de la valeur.

## Finance : budgéter et prévoir

### Primary Goal et description
- ***"Accurately budget, forecast, and report technology costs."***
- Finance travaille avec les practitioners pour comprendre les données et soutenir *"accurate forecasting models, financial plans and budgets"*.
- Elle participe aussi au **reporting, showback, chargeback, commitment purchasing et invoice management** avec les fournisseurs.
- Rôles : Corporate Finance, Strategic Planners, FP&A, Budget Analysts, General Ledger, Accounting ; rattachés en général au **CFO**.
- **ITFM** : Finance peut assurer les tâches ITFM si elle est la principale persona finance face à Engineering ; dans les grandes organisations, une persona **ITFM** distincte rapporte au CIO ou CTO ([06 — Allied Personas](06-allied-personas.md)).

### Fiche persona

| Rubrique | Contenu officiel |
|---|---|
| **Responsabilités FinOps** | Financial Expertise and Organizational Finance Policy · Budgeting and Forecasting Support · Cost Allocation Analysis · Financial Reporting · Compliance and Governance · Invoice Reconciliation and Accounting Compliance |
| **Objectives** | Valeur chiffrée de la dépense · gestion budgétaire efficace · forecasts précis · **catégorisation claire des coûts** · prévisibilité · reporting cohérent entre catégories |
| **Challenges** | Part croissante de dépense **à la consommation**, moins prévisible · incohérence de reporting et d'allocation entre catégories · **modèles hérités CAPEX vs OPEX** · **perte de contrôle** quand achats et usage sont distribués |
| **Key Metrics** | Revenue Performance · **Product Margins** · **COGS** · **Unit Cost Economics** · transparence et précision budget/forecast · conformité |
| **FinOps Benefits** | Catégorisation cohérente et identification de l'***unallocated spend*** · showback/chargeback pour l'accountability · précision budget/forecast · bons arbitrages entre catégories |

Voir [Budgeting](../04-quantify-business-value/03-budgeting.md) et [Forecasting](../04-quantify-business-value/02-forecasting.md).

## Product : définir la valeur

### Primary Goal et description
- ***"Quickly bring new products and features to market with an predictable price point."***
- Product gère le business ou les produits, en se concentrant sur la valeur créée pour les clients ; il travaille avec Engineering pour livrer cette valeur.
- ***"Product teams will also provide the value component of unit economic metrics"*** : relier le coût technologique aux clients, transactions, ventes ou autres résultats business.
- Il fournit des inputs pour **prioriser l'optimisation** vers les zones les plus utiles.
- Rôles : Product Analyst, Associate Product Manager, Product Manager, Product Owner.

### Fiche persona

| Rubrique | Contenu officiel |
|---|---|
| **Responsabilités FinOps** | Strategic Product and Portfolio Alignment · Stakeholder Engagement · Requirement Definition · Value Delivery · Change Management |
| **Objectives** | Accélérer la croissance · maintenir ou augmenter les marges · réduire le *time to market* · solutions innovantes et efficientes |
| **Challenges** | Paysage imprévisible · **pas de coût granulaire par feature ou service** · coûts imprévisibles au passage à l'échelle |
| **Key Metrics** | Revenue · Product Margins · COGS · **Cost per customer / Cost per product/feature** |
| **FinOps Benefits** | Gérer le risque · **visibilité rapide du coût → arbitrages et go/no-go plus tôt** · relier décisions produit et résultats · **prévoir la part de l'infra dans le prix** d'une feature ou d'un produit |

### Exemple chiffré : le dénominateur vient de Product
Coût technologique d'un produit : 45 000 $ par mois.
1. Engineering et Finance fournissent le **numérateur** (coût alloué) : 45 000 $.
2. Product fournit le **dénominateur** (unité de valeur) : 15 000 clients actifs.
3. Coût par client = 45 000 / 15 000 = **3 $**.
4. Si le prix d'abonnement est de 20 $, la part technologique est de 3 / 20 = **15 %** du prix : Product peut décider d'une nouvelle feature en connaissant son impact.

Voir [Unit Economics](../04-quantify-business-value/05-unit-economics.md).

## Procurement : négocier les contrats

### Primary Goal et description
- ***"Effective management of technology procurement creating value from partner and vendor interactions."***
- Procurement s'appuie sur les **données du FinOps** pour cibler et exécuter des achats stratégiques *"in the right timeframe"*.
- Il vérifie avec FinOps que **prix et conditions négociés sont respectés**, par le fournisseur **et** par l'organisation.
- Le **forecast** de dépense par catégorie (cloud, data cloud platforms) l'aide à suivre un marché qui change vite.
- **Engagement proactif** avant les échéances de contrat.
- Rôles : Procurement/Sourcing Specialist, Buyer, Contract Administrator/Manager, Procurement Analyst, **Vendor Manager**.

### Fiche persona

| Rubrique | Contenu officiel |
|---|---|
| **Responsabilités FinOps** | Vendor Risk Management · Vendor Contract Management and Negotiation · Strategic Vendor Relationship Management · Vendor Selection Support · Vendor Negotiation and Discount Management · Collaboration with IT and Operations · **License Monitoring and Evaluation** · Compliance and Governance |
| **Objectives** | Négocier des contrats utiles à la stratégie · expliquer les arbitrages entre fournisseurs et catégories · ajuster le paysage fournisseurs · ***"Enact and support enterprise discount / volume commitment programs"*** · gérer les relations fournisseurs |
| **Challenges** | **Pas de visibilité sur l'usage actuel ou futur** · cas d'usage qui changent vite · ***"traditionally seen as a blocker to innovation rather than a partner"*** · **pas de processus centralisé** d'achat technologique |
| **Key Metrics** | Achats stratégiques, respect des engagements et conformité contractuelle · valeur des licences · **coût par licence/produit/métrique** · **utilisation des licences/entitlements** · dépense par fournisseur |
| **FinOps Benefits** | Usage **actuel et prévu** par catégorie · traduire la facturation en *activity based costing* · visibilité du coût par licence et par contrat |

## Leadership : fixer les objectifs

### Primary Goal et description
- ***"Ensure technology investments are aligned with business objectives to maximize business value."***
- *"Leaders set the strategic objectives of an organization, drive accountability, and ensure teams are sticking to budgets and driving value."*
- ***"FinOps teams in most organizations report to a CIO or CTO"***, mais doivent servir la direction à tous les niveaux.
- Les **Executives** forment un groupe particulier : à l'adoption du FinOps ou lors d'un gros investissement (public cloud, IA), il faut obtenir leur **approbation, adhésion et implication**.
- Leadership inclut aussi les non-exécutifs qui fixent les objectifs : *FinOps Enabled Technology Executive* (un ou deux niveaux sous les exécutifs ; C-1 = VP, SVP, EVP selon la FAQ 2026), VP/CPO, VP Procurement, VP Finance, CTO, **Technology Directors / Managers**.

### Fiche persona (niveau persona)

| Rubrique | Contenu officiel |
|---|---|
| **Responsabilités FinOps** | Strategic Business and Technology Objective Setting · **Decision-Making and Prioritization Authority** · Stakeholder Engagement and Alignment · Revenue Growth or other Organizational Success Criteria Owner · Compliance and Governance |
| **Rôle envers l'équipe FinOps** (capability FinOps Practice Operations) | Donner des inputs sur ses objectifs · soutenir ses actions · **revoir régulièrement son efficacité** (effectifs, périmètre, taille, structure) · **lui fournir financement et ressources** |

### Les exécutifs, un par un

| Exécutif | Primary goal / objectifs | Challenges | Key Metrics |
|---|---|---|---|
| **CEO** | Croissance annuelle, avantage concurrentiel, time-to-market, innovation efficiente | Valeur difficile à relier aux initiatives d'ingénierie ; ROI incertain | Revenue Growth · Product Margins · COGS · **Investment Efficiency** |
| **CFO** | *"Manage the value achieved through technology (and all other) spending and ensuring that money is wisely spent"* | Dépense imprévisible ; cycles budgétaires décalés ; **perte des points de contrôle d'approbation** | Revenue Growth · Product Margins · COGS · **Unit Cost Stability** · **Predictability** |
| **CTO / CIO** | *"Leverage technology to create value in support of organizational objectives"* | Dépense en hausse dans toutes les catégories ; perte du contrôle des achats en modèle décentralisé ; fiabilité à l'échelle | Impact sur le revenu · marge · COGS · efficacité · time to market · **productivité de l'ingénierie** · **R&D vs Production** · tenir le budget |

FinOps Benefits pour le CEO : gérer les risques business, financiers, contractuels et techniques ; relier décisions d'ingénierie et résultats ; prévoir la croissance de la dépense avec celle du business.

## Qui fait quoi : la collaboration des core personas

### Rôle de chaque persona dans les décisions (FinOps Practice Operations)

| Persona | Exemple officiel de décision où elle apporte son expertise |
|---|---|
| Finance | Prépaiement de réservations, dépassements de budget |
| Product | Dépassements de budget |
| Procurement | Prépaiement de réservations |
| Engineering | Gestion des **anomalies** |
| Leadership | Prépaiement de réservations, dépassements de budget ; + financement de l'équipe FinOps |

### Table de décision

| Situation | Responsable | Contribuent |
|---|---|---|
| Rightsizing, extinction, choix d'architecture | **Engineering** | Practitioner (recommandations) |
| Achat central de réservations ou savings plans (rate optimization) | **Le FinOps central (l'équipe FinOps) mène, avec Procurement et Leadership** | Finance (prépaiement), Engineering (prévision d'usage) |
| Négociation d'un accord d'entreprise | **Procurement** | Practitioner (usage prévu), Finance |
| Budget, forecast, rapprochement de factures | **Finance** | Practitioner |
| Métrique de valeur d'un unit cost | **Product** | Engineering, Finance |
| Objectifs, arbitrages, financement de l'équipe | **Leadership** | Practitioner |
| Investigation d'une anomalie | **Engineering** | Practitioner détecte |

> Réflexe : **qui consomme ? → Engineering** · **qui achète ? → Procurement** (contrat) ou **le FinOps central, avec Procurement et Leadership** (engagements) · **qui prévoit et compte ? → Finance** · **qui définit la valeur ? → Product** · **qui décide et finance ? → Leadership** · **qui fait le lien et éduque ? → Practitioner**.

## Tableaux de comparaison / de décision

### KPIs : à quelle persona appartient-il ?

| KPI cité | Persona |
|---|---|
| Revenue per unit of infrastructure costs, cost per deployed service, utilization rates | Engineering |
| Product margins, COGS, unit cost economics, budget accuracy | Finance |
| Cost per customer / per feature | Product |
| Cost per license, license utilization, spend per vendor | Procurement |
| Low budget variances, consistency of data across categories | FinOps Practitioner |
| Investment efficiency (CEO), predictability (CFO), engineering productivity (CTO/CIO) | Leadership |

### Frustrations : à quelle persona appartient-elle ?

| Frustration | Persona |
|---|---|
| Incitations contradictoires, propriété des services floue | Engineering |
| CAPEX vs OPEX hérités, perte de contrôle | Finance |
| Perçu comme un frein à l'innovation | Procurement |
| Pas de coût par feature | Product |
| Adoption culturelle à l'échelle, cohérence des données | FinOps Practitioner |
| Retour sur investissement technologique incertain | Leadership (CEO, CFO) |

## Pièges d'examen
- « Security / ITAM sont des core personas » : faux, ce sont des **allied**. Procurement et Product sont **core**.
- « Une persona = un poste » : faux ; c'est un groupe, et une personne peut cumuler plusieurs personas.
- « Le FinOps est fait par l'équipe FinOps » : faux ; *"not only the FinOps team"*.
- « Finance négocie les contrats cloud » : non, c'est **Procurement** ; Finance budgète, prévoit, rapproche les factures et participe aux achats d'engagements.
- « Engineering fournit le dénominateur des unit economics » : non, c'est **Product** (côté valeur).
- « Engineering achète ses propres remises » : non ; la fonction centrale *"shares responsibility for purchasing and discounting components of cost"*. Le FinOps central mène les achats d'engagements, avec Procurement et Leadership (capability Rate Optimization).
- « Executive » dans une vieille question = **Leadership** ; « Business/Product Owner » = **Product** ; « Engineering & Operations » = **Engineering**.
- « Les équipes FinOps doivent rapporter au CFO » : faux ; le plus souvent au **CIO ou CTO**.
- Un non-développeur qui crée une app IA « n'est pas Engineering » : faux, il en endosse les responsabilités.

## Questions flash
1. Citez les 6 core personas.
<details><summary>Réponse</summary>

FinOps Practitioner, Engineering, Finance, Product, Procurement, Leadership.
</details>

2. Primary goal d'Engineering ?
<details><summary>Réponse</summary>

*"Deliver technology solutions that balance cost, speed, and quality to achieve organizational objectives."*
</details>

3. Quelle persona fournit le côté valeur des unit economics ?
<details><summary>Réponse</summary>

**Product**.
</details>

4. Quel ancien nom correspond à Leadership ?
<details><summary>Réponse</summary>

**Executive** (Framework 2024).
</details>

5. Citez deux key metrics de Procurement.
<details><summary>Réponse</summary>

Au choix : coût par licence/produit/métrique, utilisation des licences/entitlements, dépense par fournisseur, respect des engagements.
</details>

6. Quelle persona cite « perte de contrôle quand l'achat est distribué » et « CAPEX vs OPEX » ?
<details><summary>Réponse</summary>

**Finance**.
</details>

7. Quel bénéfice FinOps Engineering tire-t-il de la fonction centrale ?
<details><summary>Réponse</summary>

Elle *"shares responsibility for purchasing and discounting components of cost"*.
</details>

8. Coût 45 000 $, 15 000 clients, abonnement 20 $ : coût par client et part du prix ?
<details><summary>Réponse</summary>

3 $ par client, soit 15 % du prix.
</details>

9. À qui rapportent la plupart des équipes FinOps ?
<details><summary>Réponse</summary>

Au **CIO ou CTO**.
</details>

10. Primary goal du FinOps Practitioner ?
<details><summary>Réponse</summary>

*"Drive a culture of accountability and data-backed decision making in the organization through best practices, education, and value realization."*
</details>

## Sources
- https://www.finops.org/framework/personas/ — définitions générales, core personas, responsabilités FinOps de chaque persona
- https://www.finops.org/framework/persona/finops-practitioner/ — primary goal, objectives, challenges, key metrics, benefits, rôles
- https://www.finops.org/framework/persona/engineering/ — idem, non-techniciens dans la persona Engineering
- https://www.finops.org/framework/persona/finance/ — idem, ITFM
- https://www.finops.org/framework/persona/product/ — idem, *value component of unit economic metrics*
- https://www.finops.org/framework/persona/procurement/ — idem
- https://www.finops.org/framework/persona/leadership/ — idem, CEO / CFO / CTO-CIO, rattachement au CIO ou CTO, rôles non exécutifs
- https://www.finops.org/framework/capabilities/rate-optimization/ — le FinOps central pilote les achats de remises, Procurement gère les programmes négociés, Leadership soutient l'achat central
- https://www.finops.org/framework/capabilities/finops-practice-operations/ — functional activities par persona, rôle de Leadership envers l'équipe
- https://www.finops.org/insights/2024-finops-framework/ — renommages Executive → Leadership, Engineering & Operations → Engineering, Business/Product Owner → Product
- https://www.finops.org/insights/2026-finops-framework/ — FinOps Enabled Executive au niveau C-1
- Contenu FinOps Foundation sous licence CC BY 4.0, cité et paraphrasé.
