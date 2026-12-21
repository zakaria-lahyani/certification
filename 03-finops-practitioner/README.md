# FinOps Certified Practitioner (FOCP)

**Examen cible : vendredi 14 mai 2027** · Préparation : 3 semaines (26 avr. → 14 mai) · ~15–18 h

## Fiche examen

| | |
|---|---|
| Questions | 50 QCM |
| Durée | 60 min |
| Score de réussite | 75 % |
| Tentatives | 3, dans les 12 mois suivant l'achat |
| Prix | ~300–325 USD l'examen seul ; plus cher avec le cours (à vérifier au moment de l'achat) |
| Passage | En ligne sur learn.finops.org |
| Langues | EN, JA |
| Prérequis | Aucun |
| Validité | 2 ans (recertification à prix réduit) |

⚠️ Ces chiffres viennent de sources secondaires : learn.finops.org refuse les accès automatisés. **Première tâche : copier ici la page officielle de l'examen** (objectifs, format, prix).

## Programme — ce que je dois préparer

> Basé sur le **FinOps Framework officiel** (finops.org/framework, version 2026). L'examen teste la maîtrise de ce vocabulaire. À recouper avec la liste d'objectifs officielle une fois copiée.

### Définition et principes
- [ ] Définition : *« un cadre opérationnel et une pratique culturelle qui maximise la valeur business de la technologie »*
- [ ] Les **6 principes**, mot pour mot :
  1. Teams need to collaborate
  2. Business value drives technology decisions
  3. Everyone takes ownership for their technology usage
  4. FinOps data should be accessible, timely, and accurate
  5. FinOps should be enabled centrally
  6. Take advantage of the variable cost model of the cloud

### Scopes et catégories technologiques
- [ ] Ce qu'est un **FinOps Scope** : un segment de dépenses à travers des catégories technologiques, aligné sur des structures business
- [ ] Catégories : Public Cloud, SaaS, Data Platform, AI, Private Cloud, Licenses, Data Center

### Personas
- [ ] **Core** : FinOps Practitioner, Engineering, Finance, Leadership, Procurement, Product
- [ ] **Allied** : ITAM, ITFM, ITSM, Security, Sustainability
- [ ] Pour chaque persona : ce qu'il attend du FinOps et ce qu'il y apporte

### Phases
- [ ] **Inform → Optimize → Operate** : objectif et activités typiques de chaque phase ; le cycle est itératif

### Modèle de maturité
- [ ] **Crawl / Walk / Run** : critères de chaque niveau ; pourquoi il n'est pas nécessaire d'être « Run » partout

### Les 4 domaines et 22 capabilities
- [ ] **Understand Usage & Cost** : Data Ingestion · Allocation · Reporting & Analytics · Anomaly Management
- [ ] **Quantify Business Value** : Planning & Estimating · Forecasting · Budgeting · KPIs & Benchmarking · Unit Economics
- [ ] **Optimize Usage & Cost** : Architecting & Workload Placement · Usage Optimization · Rate Optimization · Licensing & SaaS · Sustainability
- [ ] **Manage the FinOps Practice** : Executive Strategy Alignment · FinOps Practice Operations · Governance, Policy & Risk · FinOps Education & Enablement · Invoicing & Chargeback · FinOps Assessment · Automation, Tools & Services · Intersecting Disciplines

### Concepts transverses à maîtriser
- [ ] **Showback vs chargeback**
- [ ] Coûts partagés et répartition (proportionnelle, fixe, égale)
- [ ] Tagging, hiérarchie de comptes et d'abonnements, coûts non allouables
- [ ] Engagements : réservations, savings plans, spot ; taux de couverture et d'utilisation
- [ ] Unit economics : coût par unité de valeur (par client, par transaction…)
- [ ] Coût amorti vs coût facturé (*amortized* vs *billed*)
- [ ] **FOCUS** : le format ouvert et commun des données de facturation (focus.finops.org)

## Ce que tu peux sauter
- Tout lab technique : cet examen porte sur le vocabulaire et le framework.
- Les détails propres à un fournisseur cloud : l'examen est agnostique.

## Pièges
- Les réponses « justes en pratique » mais formulées hors framework sont souvent fausses : **réponds avec le vocabulaire du framework**.
- Le FinOps ne vise pas à réduire les coûts à tout prix, mais à **maximiser la valeur**. Méfie-toi des réponses « coupez tout ».
- Le FinOps est **centralisé (enablement)**, mais la responsabilité de l'usage est **décentralisée** (chacun est responsable de sa consommation).
- La banque de questions peut utiliser les **noms d'avant 2024–2026** (Executive, Cost Allocation, Managing Commitment Based Discounts, Chargeback & Finance Integration…). La correspondance est dans la section 5 de la [fiche de synthèse](fiche-synthese.md).
- Le chargeback n'est **pas** plus mature que le showback, qui est toujours requis.

## Ressources
- Framework : https://www.finops.org/framework/ (pages domaines, capabilities, personas, phases, maturité)
- Certification et cours : https://learn.finops.org
- FOCUS : https://focus.finops.org
- Livre *Cloud FinOps* (J.R. Storment & Mike Fuller, O'Reilly), en lecture ciblée seulement

## Fiches par topic
> Chaque fiche a été validée contre le framework officiel (finops.org, déc. 2026). Elle contient : ce qu'il faut maîtriser, une table « ancien nom → nom actuel », une mind map, des cheat codes, les pièges, un **exercice pratique** corrigé (calculs ou scénario), 10 à 12 QCM en anglais avec explications, un auto-test et les sources.

**Fiches détaillées par sujet** : chaque branche de mind map a sa propre fiche, dans le sous-dossier du même nom (ex. `topics/03-understand-usage-cost/02-focus.md`). Elle contient l'essentiel en 5 lignes, une section détaillée par sous-nœud (définitions officielles, KPIs avec formule, calculs chiffrés pas à pas, niveaux Crawl/Walk/Run), des tableaux de décision, les pièges, 9 à 10 questions flash et les sources. 35 fiches au total. Les liens sont en tête de chaque fiche de topic, section « Fiches détaillées par sujet ». Usage conseillé : lire la fiche de topic, puis la fiche détaillée de chaque sujet raté au diagnostic ou à l'examen blanc.

| Topic | Fiches détaillées |
|---|---|
| [01 · Définition, principes, scopes et personas](topics/01-principes-scopes-personas.md) | 7 : définition, 6 principes, scopes, technology categories, core personas, allied personas, team models |
| [02 · Phases et modèle de maturité](topics/02-phases-maturite.md) | 7 : Inform, Optimize, Operate, lifecycle, maturity model, target maturity, assessment |
| [03 · Understand Usage & Cost](topics/03-understand-usage-cost.md) | 6 : data ingestion, FOCUS, allocation, showback/chargeback, reporting, anomalies |
| [04 · Quantify Business Value](topics/04-quantify-business-value.md) | 6 : planning, forecasting, budgeting, KPIs/benchmarking, unit economics, savings vs avoidance |
| [05 · Optimize Usage & Cost](topics/05-optimize-usage-cost.md) | 5 : architecting/placement, usage, rate, licensing/SaaS, sustainability |
| [06 · Manage the FinOps Practice](topics/06-manage-finops-practice.md) | 4 : lead, team, rules and money, tools and neighbors |

## Révision et entraînement
- [Examen blanc](examen-blanc.md) : 50 questions en anglais selon une répartition estimée, avec corrigé et explications sourcées (finops.org)
- [Fiche de synthèse](fiche-synthese.md) : les réflexes, les chiffres, les formules, les anciens noms et les pièges, à relire à J-2
- [Glossaire](glossaire.md) : les termes officiels du framework et de FOCUS
