# Examen blanc — FinOps Certified Practitioner
> 50 questions · 60 minutes · conditions réelles. Barre de réussite : 75 % (38/50). Visé : ≥ 85 %.
> Répartition estimée (les pondérations officielles ne sont pas publiées en accès libre) : Principes, définition et culture 8 · Personas et collaboration 6 · Phases, maturité et scopes 6 · Understand Usage & Cost 9 · Quantify Business Value 7 · Optimize Usage & Cost 8 · Manage the FinOps Practice 6.
> Questions en anglais, comme le vrai examen. Toutes les bonnes réponses ont été vérifiées sur le FinOps Framework officiel (finops.org, CC BY 4.0) et focus.finops.org, version consultée en décembre 2026. Les anciens noms des capabilities (avant 2025) sont précisés quand c'est utile.
> Reporter le score par domaine dans [suivi.md](suivi.md).

## Questions

### Q1
A new CFO asks how the FinOps Foundation defines FinOps. Which statement matches the official definition?
- A. A finance-led program whose primary objective is to reduce cloud spending as much as possible.
- B. An operational framework and cultural practice which maximizes the business value of technology, enables timely data-driven decision making, and creates financial accountability through collaboration between engineering, finance, and business teams.
- C. A set of native cost management tools provided by cloud service providers to track and cap spending.
- D. A centralized procurement function that negotiates discounts and approves every technology purchase.

### Q2
During a meeting about combining billing data from a public cloud provider, a SaaS vendor, and a data platform, colleagues keep mentioning "FOCUS". What is FOCUS?
- A. A FinOps Foundation assessment that scores each capability as Crawl, Walk, or Run.
- B. A KPI that measures the share of eligible spend covered by commitment discounts.
- C. A proprietary cost management tool sold by one cloud provider to analyze multi-cloud spend.
- D. The FinOps Open Cost & Usage Specification, an open specification that normalizes billing datasets across cloud, SaaS, data center, and other technology vendors.

### Q3
FinOps reports show many oversized virtual machines and non-production environments running 24/7. According to the FinOps Framework, which persona primarily performs the usage optimization work (rightsizing, scheduling, removing idle resources)?
- A. Engineering
- B. Finance
- C. Procurement
- D. Leadership

### Q4
Which statement about the FinOps lifecycle phases (Inform, Optimize, Operate) is consistent with the FinOps Framework?
- A. An organization must complete the Inform phase for all of its spending before any team can start the Optimize phase.
- B. The phases are executed once per fiscal year, aligned with the annual budgeting cycle.
- C. Teams cycle through the phases iteratively, and different members of a FinOps team can work on different phases at the same time.
- D. Operate is the final phase; once an organization reaches it, the FinOps practice is considered complete.

### Q5
Last quarter, an organization's compute usage would have cost $200,000 at on-demand rates. Thanks to commitment discounts and negotiated rates, it actually paid $150,000. What is its Effective Savings Rate (ESR)?
- A. 33%
- B. 25%
- C. 75%
- D. 50%

### Q6
A product team is considering migrating an application next year. Before any decision is made, it wants to explore the potential cost and value of three alternative architectures. Which FinOps capability does this activity belong to?
- A. Planning & Estimating
- B. Forecasting
- C. Budgeting
- D. Invoicing & Chargeback

### Q7
A company keeps a small central FinOps team but places FinOps team members across the organization, mostly embedded in engineering teams. Which FinOps team operating model does this describe?
- A. A fully virtual committee with no dedicated FinOps members
- B. A fully decentralized model in which each business unit runs its own independent practice with no central team
- C. A Cloud Center of Excellence that executes every optimization itself on behalf of the engineering teams
- D. A hub and spoke model

### Q8
A CIO proposes that the central FinOps team take over all optimization actions in every account, so that engineering teams never have to think about cost. Which FinOps principle does this proposal most directly contradict?
- A. FinOps should be enabled centrally
- B. FinOps data should be accessible, timely, and accurate
- C. Everyone takes ownership for their technology usage
- D. Take advantage of the variable cost model of the cloud

### Q9
Enterprise support fees of $12,000 per month are shared by three teams. Their direct monthly spend is: Team A $50,000, Team B $30,000, Team C $20,000. Using a proportional split based on direct spend, how much of the support fee should be allocated to Team B?
- A. $3,600
- B. $4,000
- C. $6,000
- D. $2,400

### Q10
Which FinOps persona is primarily responsible for procuring technology, selecting vendors, negotiating contracts, and managing discounts with technology providers?
- A. FinOps Practitioner
- B. Procurement
- C. Finance
- D. ITAM

### Q11
A review shows that 30% of the seats in an enterprise SaaS subscription have not been used for six months. How does the Licensing & SaaS capability describe this situation?
- A. Over-deployment, which creates a compliance risk
- B. A cost anomaly that can only be handled by the Anomaly Management capability
- C. A rate optimization opportunity that requires buying additional commitments
- D. Under-deployment (shelfware), which represents waste

### Q12
An online service reports the following figures. Month 1: cloud cost $80,000 for 1,000,000 orders. Month 2: cloud cost $100,000 for 1,600,000 orders. What is the best interpretation from a unit economics perspective?
- A. Efficiency worsened: total cost rose by 25%, so the team should be asked to cut spending.
- B. Efficiency is unchanged, because cost and orders both increased.
- C. Efficiency improved: the cost per order fell from $0.080 to $0.0625, even though total cost increased.
- D. Unit economics cannot be computed without the chargeback amounts for each team.

### Q13
An organization's review shows that about 75% of cost can be allocated to a known owner, commitment discount coverage is about 65%, and forecast-to-actual variance is about 15%. Based on the example metrics of the FinOps Maturity Model, which maturity level best describes these results?
- A. Walk
- B. Crawl
- C. Run
- D. It cannot be determined, because maturity is measured only by the tooling in place.

### Q14
An anomaly alert fires for a 60% cost increase in a product account. The owning engineering team investigates and confirms that the increase was caused by a planned product launch that had not been reflected in expected costs. According to the Anomaly Management capability, what is the most appropriate resolution?
- A. Disable anomaly detection for this account to avoid future false alarms.
- B. Immediately shut down the new resources until the next budget cycle.
- C. Acknowledge the anomaly, document why it occurred, and update the expected cost for the affected scope.
- D. Charge the extra cost back to the team as a penalty for unplanned spending.

### Q15
Engineering teams complain that they only see their cloud costs in a monthly report produced several weeks after the invoice closes, which is too late to change their behavior. Which FinOps principle is not being met?
- A. FinOps data should be accessible, timely, and accurate
- B. Business value drives technology decisions
- C. Teams need to collaborate
- D. FinOps should be enabled centrally

### Q16
A regulated company wants to define authoritative policies, approval workflows for spending above set thresholds, and controls that prevent resources from being deployed in non-approved regions, in order to reduce financial and compliance risk across all FinOps Scopes. Which capability covers this work (formerly "Cloud Policy & Governance")?
- A. Allocation
- B. Governance, Policy & Risk
- C. Usage Optimization
- D. FinOps Assessment

### Q17
A FinOps team knows that significant rightsizing work remains and may take a year to complete. Leadership asks whether all commitment discount purchases should be postponed until usage is fully optimized. What does the FinOps Framework recommend?
- A. Yes: never purchase commitments until every workload has been fully rightsized.
- B. No: immediately buy commitments covering 100% of current usage, since rate savings are guaranteed.
- C. Ideally, usage optimization comes before rate optimization, but teams should avoid waiting for usage to be fully optimized before considering rate optimization, and should coordinate both to avoid conflicts.
- D. Rate optimization belongs to Procurement alone, so the FinOps team should not be involved in the timing.

### Q18
Which statement correctly distinguishes Forecasting from Budgeting in the FinOps Framework?
- A. Forecasting and Budgeting are the same capability; the terms are interchangeable.
- B. A budget is a statistical model of expected spend, while a forecast is the funding limit approved by Finance.
- C. Forecasts are produced only once a year, after budgets have been approved.
- D. A forecast is a model of the anticipated future cost and value; a budget is the organization's commitment to fund a scope at a certain level, typically using forecasts as an input.

### Q19
In a 60-person startup, the CTO reviews the cloud bill, approves vendor contracts, and decides on architecture. How does the FinOps Framework treat this situation?
- A. The startup cannot practice FinOps until it hires a dedicated FinOps Practitioner.
- B. The CTO must be mapped to exactly one persona, and the others remain unassigned.
- C. Personas represent stakeholder groups, not individuals; in small organizations one person may fill several personas.
- D. Only the Leadership persona applies; the other personas are relevant only to large enterprises.

### Q20
In January, a team buys a one-year commitment and pays $12,000 entirely upfront. The commitment is fully used throughout the year. How does this purchase appear in an amortized cost view compared with an invoiced (billed) cost view?
- A. Both views show $12,000 in January and $0 for the rest of the year.
- B. The amortized view shows $12,000 in December, when the commitment expires.
- C. The billed view spreads $1,000 per month, while the amortized view shows $12,000 in January.
- D. The billed view shows $12,000 in January, while the amortized view spreads the cost over the term (about $1,000 per month), attributed to the usage it covers.

### Q21
An engineering team sizes all of its cloud environments for the annual peak and leaves them running at that size all year, as it used to do in its data center. Which FinOps principle encourages a different approach?
- A. Teams need to collaborate
- B. Take advantage of the variable cost model of the cloud
- C. FinOps should be enabled centrally
- D. FinOps data should be accessible, timely, and accurate

### Q22
During which FinOps phase do teams examine technology cost, usage, and efficiency data (ingesting data, allocating costs, and building reports) so that stakeholders have visibility?
- A. Inform
- B. Optimize
- C. Operate
- D. Assess

### Q23
Over one month, a workload ran 1,000 eligible instance-hours. The organization holds commitments worth 800 instance-hours for that month; 600 of those hours were applied to the workload and the remaining 200 went unused. What are the commitment coverage and the commitment utilization?
- A. Coverage 60%, utilization 75%
- B. Coverage 75%, utilization 60%
- C. Coverage 80%, utilization 60%
- D. Coverage 60%, utilization 80%

### Q24
A finance director argues that the FinOps practice will only be mature once showback has been replaced by chargeback. What does the Invoicing & Chargeback capability (formerly "Chargeback & Finance Integration") say?
- A. This is correct: chargeback is the Run-level evolution of showback, and showback is retired at that point.
- B. Showback is optional, while chargeback is mandatory in every FinOps practice.
- C. Showback is always required in a FinOps practice, chargeback depends on the organization's accounting policies, and neither is inherently more mature.
- D. Showback and chargeback are identical; the only difference is the reporting tool used.

### Q25
An engineering team claims that it "avoided" $50,000 of cost by choosing a new architecture. According to the KPIs & Benchmarking capability at Walk maturity, what should be in place before this avoided cost is credited?
- A. Approval of the claim by the Procurement persona
- B. A documented baseline and counterfactual, established before the intervention
- C. A chargeback entry posted to the team's general ledger
- D. An external benchmark against peer companies' pricing

### Q26
Total monthly cloud spend has stayed flat, so the anomaly detection tool raised no alert. Later, the team discovers that one service in one account grew by 300% while another service's costs fell by a similar amount. What does the Anomaly Management capability recommend to catch this kind of issue?
- A. Rely on monthly budget alerts, which are the preferred detection method at every maturity level.
- B. Examine not only aggregate usage but also usage within subcategories, with alerts routed to the responsible owners.
- C. Stop monitoring aggregate spend and review invoices manually each quarter instead.
- D. Raise the aggregate alert threshold so that only very large spikes are reported.

### Q27
A sudden cost spike is traced to compromised credentials that were used to launch unauthorized compute resources. Which allied persona should the FinOps Practitioner primarily work with to investigate the event and strengthen governance?
- A. ITAM
- B. ITFM
- C. Sustainability
- D. Security

### Q28
A product team chooses a more expensive managed service because it lets them launch a revenue-generating feature three months earlier. The FinOps Practitioner supports the decision after reviewing the expected revenue per customer. Which principle does this best illustrate?
- A. Everyone takes ownership for their technology usage
- B. FinOps should be enabled centrally
- C. Take advantage of the variable cost model of the cloud
- D. Business value drives technology decisions

### Q29
A company is deciding whether a new analytics workload should run in public cloud, in a private cloud, or in its existing data center, weighing cost, performance, resilience, sustainability, and data sovereignty. Which capability primarily covers this decision?
- A. Usage Optimization
- B. Rate Optimization
- C. Architecting & Workload Placement
- D. Licensing & SaaS

### Q30
Which statement best describes a FinOps Scope?
- A. The technical boundary of a single cloud account, subscription, or project
- B. The list of FinOps capabilities that a team has decided to implement this year
- C. The maturity target (Crawl, Walk, or Run) set for each capability
- D. A defined segment of technology spending, across technology categories, aligned to business constructs such as a product, cost center, or environment, that guides how FinOps is applied

### Q31
Which description best matches showback?
- A. An allocation strategy that reports the actual consumption of IT services to the responsible teams, without formally charging their budgets
- B. An allocation strategy that posts each team's consumption as charges against its budget in the accounting system
- C. The reconciliation of provider invoices against usage data
- D. A rate optimization technique that returns unused commitments to the provider

### Q32
Which of the following is a business unit metric rather than a resource-efficiency (technical) unit metric?
- A. Cost per tenant served
- B. Cost per GB stored
- C. Cost per virtual CPU
- D. Cost per GB transferred

### Q33
A FinOps team must decide whether to rely on native cloud provider cost tools, buy a third-party FinOps platform, or build an internal solution. Which capability provides the criteria and methodology, including a build/buy/automate analysis, for this decision?
- A. Automation, Tools & Services
- B. Data Ingestion
- C. Rate Optimization
- D. Intersecting Disciplines

### Q34
According to the principle "FinOps should be enabled centrally", what is the role of the centralized FinOps function?
- A. Approving every resource deployment before engineers can provision it
- B. Owning all technology budgets and making all spending decisions on behalf of the teams
- C. Encouraging, evangelizing, and enabling best practices in a shared accountability model
- D. Replacing Finance in the IT budgeting and accounting process

### Q35
Which capability (formerly "Workload Management & Automation" and "Resource Utilization & Efficiency") ensures that resources are properly selected, correctly sized, and only run when needed, for example through rightsizing, scheduling, and removing idle resources?
- A. Rate Optimization
- B. Usage Optimization
- C. Architecting & Workload Placement
- D. Anomaly Management

### Q36
A company receives billing data from two public cloud providers, a data platform vendor, and several SaaS vendors, each in a different format. It wants consistent, consolidated reporting. What does the Understand Usage & Cost domain recommend?
- A. Report each provider separately in its own native console, since normalization is only a Run-level concern.
- B. Wait until all vendors adopt the same pricing model before consolidating the data.
- C. Ingest the data and normalize it across sources, using FOCUS datasets as a priority.
- D. Ask Finance to rebuild the data manually from PDF invoices every month.

### Q37
Which of the following is an allied persona rather than a core persona in the FinOps Framework?
- A. ITAM (IT Asset Management)
- B. Procurement
- C. Product
- D. Leadership

### Q38
An organization has reached Walk maturity in Allocation and Crawl maturity in Sustainability. Leadership wants every capability to reach Run within a year. What is the guidance of the FinOps Maturity Model?
- A. Agree: Run maturity in every capability is the goal of every FinOps practice.
- B. First reach Run in every capability of the Manage the FinOps Practice domain, then move on to the others.
- C. Maturity levels apply to the organization as a whole, not to individual capabilities.
- D. Run in every capability should not be the goal; prioritize maturing the capabilities that provide the highest business value.

### Q39
A company's cloud forecasts are built only by extrapolating the last 12 months of spend, and they repeatedly miss when major product launches occur. According to the Forecasting capability, which improvement reflects higher maturity?
- A. Replace forecasts with fixed annual budgets, so that variance no longer matters.
- B. Combine rolling, trend-based models with driver-based forecasting tied to business drivers such as planned launches.
- C. Remove commitment discounts from forecasts to keep them simple.
- D. Produce forecasts only at the business-unit level to reduce noise.

### Q40
Finance, engineering, and product teams keep misunderstanding each other: "cost" means invoiced cost to one team and amortized cost to another, and terms such as "coverage" are used inconsistently. Which capability most directly addresses this problem, and how?
- A. Reporting & Analytics, by building a single dashboard that hides the differences
- B. Invoicing & Chargeback, by moving every team to chargeback
- C. FinOps Assessment, by scoring each team's maturity once a year
- D. FinOps Education & Enablement, by building a common understanding of FinOps concepts, for example through a shared terminology repository available to all personas

### Q41
Which of the following is NOT one of the FinOps principles?
- A. Cost reduction is the primary objective of every FinOps decision
- B. Teams need to collaborate
- C. Everyone takes ownership for their technology usage
- D. FinOps data should be accessible, timely, and accurate

### Q42
In an organization, ownership and metadata (tag) fields are required in provisioning templates, and compliance is checked periodically rather than blocking resource creation. Shared costs are split using defined distribution models. Which maturity level of the Allocation capability (formerly "Cost Allocation") does this describe?
- A. Crawl
- B. Walk
- C. Run
- D. None, because Allocation maturity is measured only by the percentage of spend that is tagged

### Q43
Several engineering teams buy commitment discounts independently whenever they notice a spend spike, which leads to overlapping purchases and low utilization. What does the Rate Optimization capability (formerly "Managing Commitment Based Discounts") recommend?
- A. Let each team keep buying independently, since everyone takes ownership for their technology usage.
- B. Stop using commitment discounts and rely only on on-demand pricing.
- C. Delegate all commitment decisions to Finance, without FinOps involvement.
- D. Make the central FinOps team the primary driver coordinating commitment purchases, tracking all purchases even when some are made by individual teams.

### Q44
The FinOps team has identified rightsizing opportunities, ranked them against business goals, and placed the rest in a backlog. Engineering teams now implement the selected changes, and the organization works on maturing its processes and a culture of shared accountability. Which phase is this?
- A. Inform
- B. Optimize
- C. Operate
- D. Budget

### Q45
Two initiatives compete for funding: a modernization project aimed at reducing cost and a new market launch. Which persona is responsible for setting overall business objectives, deciding priorities, and owning success criteria in this situation?
- A. FinOps Practitioner
- B. Leadership
- C. Engineering
- D. ITFM

### Q46
The FinOps team built a single, highly detailed cost dashboard for the whole company. Executives find it too detailed, and engineers say it lacks resource-level data. What does the framework recommend?
- A. Keep a single dashboard so that everyone sees the same numbers, and train people to use it.
- B. Send the monthly PDF invoices to all teams instead.
- C. Restrict cost data to Finance and the FinOps team to avoid confusion.
- D. Create reporting that serves the needs of each persona group, and distribute contextually relevant data to personas where they operate.

### Q47
The FinOps team wants to compare unit costs and commitment coverage across its five business units in order to identify best practices and laggards. Which capability does this activity primarily belong to?
- A. Unit Economics, since unit costs are involved
- B. Allocation
- C. KPIs & Benchmarking (internal benchmarking)
- D. FinOps Assessment

### Q48
Which statement about Sustainability in the FinOps Framework is most accurate?
- A. Usage efficiency is the primary lever for reducing both cost and carbon, although some rate optimization decisions can run counter to sustainability goals, so trade-offs must be evaluated.
- B. Sustainability is a separate discipline unrelated to FinOps and should not appear in FinOps reporting.
- C. Any action that lowers cost automatically lowers carbon emissions in the same proportion.
- D. Sustainability is a capability of the Manage the FinOps Practice domain, owned exclusively by the Sustainability allied persona.

### Q49
The FinOps team produces good reports, but its input arrives too late in major investment decisions and its recommendations are rarely prioritized. Which capability connects technology spend, usage, and adoption to the organization's business strategy and priorities, and typically starts by identifying an executive sponsor?
- A. FinOps Education & Enablement
- B. Intersecting Disciplines
- C. Executive Strategy Alignment
- D. Reporting & Analytics

### Q50
A company sets up a monthly forum in which finance, engineering, product, and leadership review technology spending together and agree on improvements for efficiency and innovation. Which principle does this most directly embody?
- A. FinOps should be enabled centrally
- B. Teams need to collaborate
- C. Business value drives technology decisions
- D. Take advantage of the variable cost model of the cloud

---

## Corrigé

| Q | Réponse | Thème | Concept (court) |
|---|---|---|---|
| 1 | B | Principes & culture | Définition officielle du FinOps |
| 2 | D | Understand Usage & Cost | FOCUS = spécification ouverte de données de facturation |
| 3 | A | Personas | Usage Optimization faite surtout par Engineering |
| 4 | C | Phases, maturité, scopes | Cycle itératif, phases en parallèle |
| 5 | B | Optimize Usage & Cost | Calcul ESR = 1 − payé / on-demand |
| 6 | A | Quantify Business Value | Planning & Estimating = exploration avant décision |
| 7 | D | Manage the FinOps Practice | Modèle hub and spoke |
| 8 | C | Principes & culture | Ownership poussé « to the edge » |
| 9 | A | Understand Usage & Cost | Répartition proportionnelle des coûts partagés |
| 10 | B | Personas | Procurement : contrats, fournisseurs, remises |
| 11 | D | Optimize Usage & Cost | Shelfware = under-deployment = gaspillage |
| 12 | C | Quantify Business Value | Coût unitaire en baisse malgré coût total en hausse |
| 13 | B | Phases, maturité, scopes | Métriques exemples Crawl (70 % / 60 % / 20 %) |
| 14 | C | Understand Usage & Cost | Résolution d'anomalie : documenter, mettre à jour l'attendu |
| 15 | A | Principes & culture | Données accessibles, rapides, exactes |
| 16 | B | Manage the FinOps Practice | Governance, Policy & Risk : politiques, garde-fous |
| 17 | C | Optimize Usage & Cost | Usage avant rate « idéalement », sans attendre |
| 18 | D | Quantify Business Value | Forecast = modèle ; budget = engagement de financement |
| 19 | C | Personas | Persona = groupe, pas individu |
| 20 | D | Understand Usage & Cost | Coût amorti vs facturé |
| 21 | B | Principes & culture | Modèle de coût variable |
| 22 | A | Phases, maturité, scopes | Phase Inform |
| 23 | A | Optimize Usage & Cost | Coverage vs utilization (calcul) |
| 24 | C | Manage the FinOps Practice | Showback toujours requis, chargeback selon la compta |
| 25 | B | Quantify Business Value | Coût évité : baseline + contrefactuel |
| 26 | B | Understand Usage & Cost | Détection par sous-catégories, pas seulement l'agrégat |
| 27 | D | Personas | Allied persona Security |
| 28 | D | Principes & culture | Business value drives technology decisions |
| 29 | C | Optimize Usage & Cost | Architecting & Workload Placement |
| 30 | D | Phases, maturité, scopes | Définition d'un FinOps Scope |
| 31 | A | Understand Usage & Cost | Définition du showback |
| 32 | A | Quantify Business Value | Business unit metric vs métrique technique |
| 33 | A | Manage the FinOps Practice | Automation, Tools & Services : build/buy/automate |
| 34 | C | Principes & culture | Rôle de la fonction centrale |
| 35 | B | Optimize Usage & Cost | Usage Optimization (anciens noms) |
| 36 | C | Understand Usage & Cost | Normaliser, FOCUS en priorité |
| 37 | A | Personas | ITAM = allied persona |
| 38 | D | Phases, maturité, scopes | Pas besoin de « Run » partout |
| 39 | B | Quantify Business Value | Forecast rolling + trend + driver-based |
| 40 | D | Manage the FinOps Practice | Education & Enablement : vocabulaire commun |
| 41 | A | Principes & culture | Les 6 principes (piège « réduire les coûts ») |
| 42 | B | Understand Usage & Cost | Maturité Allocation Walk |
| 43 | D | Optimize Usage & Cost | Achats d'engagements coordonnés centralement |
| 44 | C | Phases, maturité, scopes | Phase Operate |
| 45 | B | Personas | Leadership : priorités et critères de succès |
| 46 | D | Understand Usage & Cost | Reporting par persona |
| 47 | C | Quantify Business Value | Benchmarking interne |
| 48 | A | Optimize Usage & Cost | Sustainability : efficacité d'usage = levier principal |
| 49 | C | Manage the FinOps Practice | Executive Strategy Alignment |
| 50 | B | Principes & culture | Teams need to collaborate |

Répartition des bonnes réponses : A = 12 · B = 13 · C = 13 · D = 12.

---

## Explications

### Q1 — B
C'est la définition officielle : *operational framework and cultural practice* qui **maximise la valeur business** de la technologie, permet des décisions rapides fondées sur les données et crée une responsabilité financière par la collaboration engineering / finance / business. A est le piège classique : le FinOps vise la valeur, pas la baisse des coûts à tout prix. C décrit des outils, D une fonction achats, pas le FinOps.
https://www.finops.org/framework/

### Q2 — D
FOCUS = *FinOps Open Cost & Usage Specification*, une spécification ouverte qui normalise les jeux de données de facturation des fournisseurs (cloud, SaaS, data center, IA…). Ce n'est ni un outil propriétaire (C), ni une évaluation de maturité (A), ni un KPI de couverture (B).
https://focus.finops.org/

### Q3 — A
La page Usage Optimization précise : *« This work is primarily done by Engineering »*, avec l'appui du FinOps, du Product et des autres personas. Finance, Procurement et Leadership ne redimensionnent pas les ressources ; Procurement intervient plutôt sur les tarifs (Rate Optimization).
https://www.finops.org/framework/capabilities/usage-optimization/

### Q4 — C
Les équipes « cycle through the Inform, Optimize, and Operate phases rapidly », et différents membres de l'équipe peuvent travailler sur des phases différentes, à des rythmes différents. A est faux (pas de séquence bloquante), B aussi (pas de cycle annuel imposé). D est faux : Operate reboucle vers Inform.
https://www.finops.org/framework/phases/

### Q5 — B
ESR = 1 − (dépense réelle avec remises / dépense équivalente au tarif on-demand) = 1 − 150 000 / 200 000 = **25 %**. A (33 %) divise l'économie par le montant payé au lieu du montant on-demand. C (75 %) est le ratio payé / on-demand. D n'a aucune base.
https://www.finops.org/framework/capabilities/rate-optimization/

### Q6 — A
Planning & Estimating = *« estimation and exploration of potential cost and value »*, une démarche exploratoire avant une migration, une nouvelle construction ou une modernisation. Forecasting (B) est un modèle détaillé, maintenu dans le temps, de ce qu'une équipe s'engage à livrer. Budgeting (C) fixe le financement. D concerne la refacturation.
https://www.finops.org/framework/capabilities/planning-estimating/

### Q7 — D
FinOps Practice Operations décrit le modèle **hub and spoke** : une équipe centrale dont des membres sont répartis dans l'organisation, souvent intégrés aux équipes engineering. A (comité virtuel) et B (pas d'équipe centrale) ne correspondent pas. Aucun modèle d'équipe n'est un niveau de maturité : le tableau officiel donne une maturité *Medium to high* pour le hub and spoke, *Any* pour le centralisé et le distribué, sans progression imposée. C contredit l'ownership décentralisé : l'équipe centrale outille et accompagne, elle n'exécute pas tout.
https://www.finops.org/framework/capabilities/finops-practice-operations/

### Q8 — C
« Everyone takes ownership for their technology usage » : la responsabilité de l'usage et du coût est *« pushed to the edge »*, et le coût doit être une métrique de premier plan pour les équipes techniques. A est le piège : centraliser le FinOps, c'est **outiller** l'organisation, pas confisquer la responsabilité.
https://www.finops.org/framework/principles/

### Q9 — A
Total direct = 100 000 $. Part de B = 30 000 / 100 000 = 30 %, donc 30 % × 12 000 = **3 600 $**. B (4 000 $) correspond à une répartition égale (*even split*), C (6 000 $) à la part de A, D (2 400 $) à celle de C. Le framework cite trois modèles de répartition : proportionnel, fixe et égal.
https://www.finops.org/framework/capabilities/allocation/

### Q10 — B
Procurement est *« responsible for procuring technology across technology categories »* : sélection des fournisseurs, négociation des contrats, gestion des remises. Le FinOps Practitioner fournit les données d'usage, Finance porte la politique financière et les budgets, et ITAM (allied persona) gère les actifs et les licences.
https://www.finops.org/framework/personas/

### Q11 — D
Licensing & SaaS vise à éviter l'*over-deployment* (risque de conformité) et l'*under-deployment* (**shelfware / waste**). Des sièges payés mais non utilisés relèvent de l'under-deployment. A est l'inverse. B et C ne répondent pas au problème : acheter plus d'engagements aggraverait le gaspillage.
https://www.finops.org/framework/capabilities/licensing-saas/

### Q12 — C
80 000 / 1 000 000 = 0,080 $ par commande, puis 100 000 / 1 600 000 = 0,0625 $, soit environ −22 % par unité. Le coût total monte de 25 % mais l'efficacité s'améliore : c'est tout l'intérêt de la Unit Economics, qui relie la dépense à la valeur produite. A raisonne sur l'agrégat (le piège), B est faux, D est faux car la refacturation n'est pas nécessaire.
https://www.finops.org/framework/capabilities/unit-economics/

### Q13 — B
Métriques exemples du Maturity Model. **Crawl** : au moins 70 % alloué, couverture d'engagements d'environ 60 %, écart forecast/réel inférieur à 20 %. **Walk** : au moins 85 %, plus de 75 %, moins de 10 %. **Run** : plus de 90 %, plus de 80 %, moins de 5 %. Avec 75 % / 65 % / 15 %, l'organisation remplit Crawl mais aucun critère Walk. D est faux : la maturité ne se résume pas à l'outillage.
https://www.finops.org/framework/maturity-model/

### Q14 — C
Résolution selon Anomaly Management : ajuster l'environnement **ou** mettre à jour le coût attendu du scope concerné, **ou** reconnaître l'anomalie et documenter sa cause. Le framework note qu'un lancement prévu peut déclencher une alerte. A supprime la détection, B casse un lancement légitime, D est punitif et sans rapport avec le framework.
https://www.finops.org/framework/capabilities/anomaly-management/

### Q15 — A
« FinOps data should be accessible, timely, and accurate » : *« Process and share cost data as soon as it becomes available »*. Un rapport mensuel livré plusieurs semaines après la clôture viole ce principe. Les autres principes ne parlent pas de délai ni d'accès aux données.
https://www.finops.org/framework/principles/

### Q16 — B
Governance, Policy & Risk (anciennement *Cloud Policy & Governance*, puis *Policy & Governance* en 2025) : politiques, contrôles et mécanismes de gouvernance pour aligner l'usage sur les objectifs, respecter la réglementation et réduire les risques financiers et opérationnels, avec des **guardrails** (workflows d'approbation, blocage des déploiements non conformes). Allocation (A) porte la stratégie de métadonnées. C et D sont hors sujet.
https://www.finops.org/framework/capabilities/governance-policy-risk/

### Q17 — C
Rate Optimization : *« In an ideal world, all usage optimization would be done prior to rate optimization »*, mais il faut *« avoid waiting for technology use to be fully optimized prior to considering rate optimizations »*. Il faut aussi coordonner rightsizing et engagements, sinon on compte deux fois les économies ou on paie des engagements pour des ressources supprimées. A et B sont extrêmes. D est faux : le FinOps central mène les achats d'engagements, avec Procurement et Leadership.
https://www.finops.org/framework/capabilities/rate-optimization/

### Q18 — D
Forecasting = *« model of the anticipated future cost and value »*, qui sert d'entrée au Budgeting. Budgeting = *« the organization's commitment… to fund them at a certain level »*. Ce sont deux capabilities distinctes (A est faux), B inverse les définitions, C invente une contrainte.
https://www.finops.org/framework/capabilities/budgeting/

### Q19 — C
La page Personas l'indique : les personas sont des **groupes de parties prenantes**, pas des individus. Dans une petite organisation, une même personne peut tenir plusieurs personas. A, B et D imposent des contraintes que le framework ne pose pas.
https://www.finops.org/framework/personas/

### Q20 — D
Le coût amorti étale un paiement initial sur sa durée de bénéfice et attribue le coût proratisé à chaque heure d'usage couverte, soit environ 1 000 $ par mois. La vue facturée (*billed*, base trésorerie) montre les 12 000 $ en janvier. A ignore l'amortissement, B est absurde, C inverse les deux vues.
https://www.finops.org/assets/terminology/

### Q21 — B
« Take advantage of the variable cost model of the cloud » : prendre des décisions techniques en tenant compte aussi du **modèle de coût**, donc dimensionner selon le besoin réel et adapter la capacité dans le temps au lieu de provisionner pour le pic comme en data center. Les autres principes ne traitent pas de ce sujet.
https://www.finops.org/framework/principles/

### Q22 — A
*« In the Inform phase, examine technology cost, usage and efficiency data »* : ingestion, allocation, reporting, forecasting, unit economics. Optimize identifie les opportunités, Operate les met en œuvre. « Assess » n'est pas une phase.
https://www.finops.org/framework/phases/

### Q23 — A
**Coverage** = part de l'usage éligible couverte par des engagements = 600 / 1 000 = **60 %**. **Utilization** = part des engagements effectivement utilisée = 600 / 800 = **75 %**. B inverse les deux notions (le piège classique). C et D mélangent les dénominateurs. Les 200 heures inutilisées sont payées quand même : un engagement n'est pas une ressource.
https://www.finops.org/assets/terminology/

### Q24 — C
Invoicing & Chargeback : *« Showback is always required in any FinOps practice, but chargeback is dependent on organizational accounting policies »*, et aucun des deux n'est intrinsèquement plus mature. La différence tient à la **formalité** de l'imputation dans les budgets comptables, pas à l'outil (D). A et B sont faux.
https://www.finops.org/framework/capabilities/invoicing-chargeback/

### Q25 — B
KPIs & Benchmarking, niveau Walk : *« A baseline and counterfactual are documented before an intervention is credited with avoided cost »*. Au niveau Crawl, les économies évitées sont affirmées sans baseline. A, C et D ne valident pas un coût évité.
https://www.finops.org/framework/capabilities/kpis-benchmarking/

### Q26 — B
*« Detection tools should examine not only aggregate usage but usage within subcategories »*, avec des alertes routées vers les propriétaires grâce aux métadonnées d'allocation. A décrit le niveau Crawl (alertes budgétaires plutôt qu'une vraie détection d'anomalies). C et D réduisent la détection au lieu de l'affiner.
https://www.finops.org/framework/capabilities/anomaly-management/

### Q27 — D
L'allied persona **Security** a dans ses responsabilités *anomaly monitoring and investigation*, la conformité aux politiques et la gestion des identités et des accès. ITAM gère les actifs et les licences, ITFM la gestion financière IT, Sustainability l'impact environnemental.
https://www.finops.org/framework/personas/

### Q28 — D
« Business value drives technology decisions » : les métriques de valeur et la unit economics montrent l'impact business mieux que l'agrégat, et il faut faire des arbitrages conscients entre **coût, qualité et vitesse**. Ici on paie plus pour aller plus vite, avec un bénéfice chiffré. A, B et C ne décrivent pas cet arbitrage.
https://www.finops.org/framework/principles/

### Q29 — C
Architecting & Workload Placement : concevoir des solutions en tenant compte des coûts et décider où placer les workloads, au sein des catégories technologiques et entre elles (public cloud, private cloud, data center), selon un modèle d'arbitrage (coût, performance, résilience, durabilité, souveraineté). Usage et Rate Optimization optimisent l'existant, Licensing & SaaS les licences.
https://www.finops.org/framework/capabilities/architecting-workload-placement/

### Q30 — D
*« A FinOps Scope is a defined segment of spending across technology categories »*, aligné sur des constructions business (produit, centre de coûts, environnement). Les scopes reflètent un **contexte de décision, pas des frontières d'infrastructure**, donc A est le piège. B et C confondent avec les capabilities et la maturité.
https://www.finops.org/framework/scopes/

### Q31 — A
Showback = *« an allocation strategy that creates reporting for the actual consumption of IT services »*, sans imputation formelle. B décrit le chargeback, C la réconciliation des factures (Invoicing & Chargeback), D n'existe pas.
https://www.finops.org/assets/terminology/

### Q32 — A
Unit Economics distingue les **resource efficiency unit metrics** (coût par GB stocké, par GB transféré, par vCPU), qui sont des signaux techniques pour Engineering, des **business unit metrics** (coût par tenant, par transaction, coût de service), utilisées par Leadership et Product.
https://www.finops.org/framework/capabilities/unit-economics/

### Q33 — A
Automation, Tools & Services : critères et méthodes pour évaluer et intégrer les outils, l'automatisation et les services ; cas d'usage *build / buy / automate* ; comparaison des outils natifs avec les solutions tierces. Data Ingestion collecte les données, Rate Optimization gère les tarifs, Intersecting Disciplines gère les interactions avec ITAM, ITSM, etc.
https://www.finops.org/framework/capabilities/automation-tools-services/

### Q34 — C
Texte du principe : *« A centralized FinOps function encourages, evangelizes, and enables best practices in a shared accountability model »*. A, B et D font de l'équipe centrale un goulot ou un propriétaire des dépenses, ce qui contredit l'ownership décentralisé.
https://www.finops.org/framework/principles/

### Q35 — B
Usage Optimization (anciennement *Workload Optimization*, elle-même issue de *Workload Management & Automation* et *Resource Utilization & Efficiency*) garantit que les ressources sont bien choisies, bien dimensionnées et allumées seulement quand c'est nécessaire : rightsizing, scheduling, nettoyage des ressources inactives. Rate Optimization agit sur le **prix**, pas sur la quantité consommée.
https://www.finops.org/framework/capabilities/usage-optimization/

### Q36 — C
Le domaine Understand Usage & Cost demande d'identifier et d'ingérer toutes les données de coût et d'usage, puis de *« Normalize data as necessary across sources, using FOCUS datasets as a priority »*. La normalisation entre sources est déjà attendue au niveau **Walk** de Data Ingestion (anciennement *Data Ingestion & Normalization*), donc A est faux. B et D sont irréalistes.
https://www.finops.org/framework/domains/understand-usage-cost/

### Q37 — A
Personas **core** : FinOps Practitioner, Engineering, Finance, Product, Procurement, Leadership. Personas **allied** : ITAM, ITFM, ITSM, Security, Sustainability. Procurement est bien une persona core.
https://www.finops.org/framework/personas/

### Q38 — D
Maturity Model : *« an organization's goal should never be simply to achieve a "Run" maturity in every Capability »*. Il faut prioriser les capabilities qui apportent le plus de valeur business. C est faux : la maturité s'évalue par capability. B n'existe pas dans le framework.
https://www.finops.org/framework/maturity-model/

### Q39 — B
Forecasting : au niveau Crawl, la prévision repose surtout sur l'historique ; au niveau Walk, sur des modèles *rolling and trend-based* ; au niveau Run, sur une combinaison *rolling, trend-based and driver-based* liée aux facteurs business. C va à l'inverse : l'intégration des remises d'engagement est un critère Walk. A et D dégradent la prévision.
https://www.finops.org/framework/capabilities/forecasting/

### Q40 — D
FinOps Education & Enablement développe *« a common understanding of FinOps concepts »*. Au niveau Walk, un **référentiel de terminologie commun** est accessible à toutes les personas. A masque le problème, B ne règle pas la question du vocabulaire, C mesure la maturité sans former personne.
https://www.finops.org/framework/capabilities/finops-education-enablement/

### Q41 — A
Les 6 principes : Teams need to collaborate · Business value drives technology decisions · Everyone takes ownership for their technology usage · FinOps data should be accessible, timely, and accurate · FinOps should be enabled centrally · Take advantage of the variable cost model of the cloud. « Réduire les coûts » n'en fait pas partie : l'objectif est la **valeur**.
https://www.finops.org/framework/principles/

### Q42 — B
Allocation, niveau **Walk** : *« Ownership and metadata fields are required in the provisioning template »*, conformité vérifiée périodiquement sans bloquer la création, coûts partagés répartis selon des modèles définis. Crawl : métadonnées saisies à la main, de façon incohérente, après déploiement. Run : champs imposés comme **précondition** au provisioning.
https://www.finops.org/framework/capabilities/allocation/

### Q43 — D
Rate Optimization : *« central FinOps team should be the primary driver coordinating purchases »* des engagements. L'équipe centrale ne fait pas forcément tous les achats, mais elle les suit tous. Les achats non coordonnés, déclenchés par des pics, sont typiques du niveau Crawl. Procurement (contrats) et Leadership (arbitrage, financement) y participent, mais c'est le FinOps central qui mène. A détourne le principe d'ownership, B renonce à la valeur, C exclut à tort le FinOps.
https://www.finops.org/framework/capabilities/rate-optimization/

### Q44 — C
Operate : *« implementing changes identified in the Optimize phase »*, faire mûrir les capabilities et construire une culture de responsabilité partagée. L'identification des opportunités et leur priorisation, avec un backlog, relèvent d'Optimize (B, le piège). D n'est pas une phase.
https://www.finops.org/framework/phases/

### Q45 — B
Leadership *« sets and promotes overall business and technical objectives »* : fixer les objectifs stratégiques, décider et prioriser, porter les critères de succès. Le FinOps Practitioner apporte l'analyse sans arbitrer la stratégie, Engineering exécute, ITFM est une allied persona.
https://www.finops.org/framework/personas/

### Q46 — D
Reporting & Analytics sert *« the needs of the organization's various persona groups »*, et le domaine demande de *« distribute contextually relevant reporting data to personas where they operate »*. C viole le principe d'accessibilité des données, A et B ignorent les besoins propres à chaque persona.
https://www.finops.org/framework/capabilities/reporting-analytics/

### Q47 — C
KPIs & Benchmarking couvre le **benchmarking interne** entre segments de l'organisation, en plus du benchmarking externe, à faire avec prudence pour protéger les données sensibles. A est un piège : Unit Economics définit les métriques unitaires, mais la comparaison entre BU relève du benchmarking. FinOps Assessment mesure la maturité du FinOps lui-même.
https://www.finops.org/framework/capabilities/kpis-benchmarking/

### Q48 — A
Sustainability : *« Treat usage efficiency as the primary lever for both cost and carbon reduction »*, en notant que certains choix de Rate Optimization peuvent aller à l'encontre de la durabilité et demandent un arbitrage. La capability appartient au domaine **Optimize Usage & Cost** (D est faux) et implique toutes les personas. B et C sont faux.
https://www.finops.org/framework/capabilities/sustainability/

### Q49 — C
Executive Strategy Alignment relie la dépense, l'usage et l'adoption technologiques à la stratégie et aux priorités business. Au niveau Crawl, on identifie un **sponsor exécutif**, et l'apport du FinOps arrive encore tard dans les décisions. Les autres capabilities ne traitent pas l'alignement stratégique.
https://www.finops.org/framework/capabilities/executive-strategy-alignment/

### Q50 — B
« Teams need to collaborate » : *« Finance, technology, product, and leaders work together… »* et *« continuously improve for efficiency and innovation »*. A est un piège : un forum transverse n'est pas en soi la fonction centrale, même si celle-ci peut l'animer.
https://www.finops.org/framework/principles/

---

## Barème par thème

| Thème | Questions | Nb | Score |
|---|---|---|---|
| Principes, définition & culture | 1, 8, 15, 21, 28, 34, 41, 50 | 8 | __ / 8 |
| Personas & collaboration | 3, 10, 19, 27, 37, 45 | 6 | __ / 6 |
| Phases, maturité & scopes | 4, 13, 22, 30, 38, 44 | 6 | __ / 6 |
| Understand Usage & Cost | 2, 9, 14, 20, 26, 31, 36, 42, 46 | 9 | __ / 9 |
| Quantify Business Value | 6, 12, 18, 25, 32, 39, 47 | 7 | __ / 7 |
| Optimize Usage & Cost | 5, 11, 17, 23, 29, 35, 43, 48 | 8 | __ / 8 |
| Manage the FinOps Practice | 7, 16, 24, 33, 40, 49 | 6 | __ / 6 |
| **Total** | | **50** | **__ / 50** |

Lecture du score :
- **≥ 43/50 (85 %)** : prêt, réserve ou confirme la date.
- **38–42 (75–84 %)** : réussite probable mais juste ; retravaille les 2 thèmes les plus faibles (règle 70/30).
- **< 38** : relis les fiches des thèmes sous 70 %, puis refais l'examen 5 à 7 jours plus tard, sans revoir ce corrigé entre-temps.
