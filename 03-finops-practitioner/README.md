# FinOps Certified Practitioner (FOCP)

**Examen cible : vendredi 19 février 2027** · Préparation : 3 semaines (1er → 19 févr.) · ~23 h (~8 h par semaine)

2e certification du plan : juste après Databricks DE Associate (examen le 29 janv.), avant AZ-104 (démarrage le lun. 22 févr.). Renouvellement : ~févr. 2029.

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

⚠️ Ces chiffres viennent de sources secondaires : learn.finops.org refuse les accès automatisés. **Première tâche : vérifier sur la page officielle de l'examen** (objectifs, format, prix) et corriger ce tableau si besoin.

### Les 13 modules du cours FOCP (liste reconstituée)

> **Liste reconstituée**, à vérifier une fois connecté : learn.finops.org et la page de certification de finops.org n'étaient pas accessibles (déc. 2026). Titres repris du plan du cours officiel publié par un revendeur (Global Knowledge, réf. FOCP-EL) ; ils recoupent les titres que les moteurs de recherche indexent pour learn.finops.org (*Personas & Motivations*, *Anatomy of the Cloud Bill*, *Data in the Path*, *Adopting & Maturing FinOps*). Des versions plus anciennes du cours utilisaient *Cloud Changes IT* et *Motivations & Common Language*.

| # | Module | Où le travailler |
|---|---|---|
| 1 | Introduction | [Topic 01](topics/01-principes-scopes-personas.md) |
| 2 | What is FinOps? (ancien *Cloud Changes IT*) | [01-definition](topics/01-principes-scopes-personas/01-definition.md), [02-six-principes](topics/01-principes-scopes-personas/02-six-principes.md) |
| 3 | FinOps Framework | Topics [01](topics/01-principes-scopes-personas.md) et [02](topics/02-phases-maturite.md) |
| 4 | FinOps Teams & Culture | [07-team-models](topics/01-principes-scopes-personas/07-team-models.md), [02-team](topics/06-manage-finops-practice/02-team.md) |
| 5 | Personas & Motivations (ancien *Motivations & Common Language*) | [05-core-personas](topics/01-principes-scopes-personas/05-core-personas.md), [06-allied-personas](topics/01-principes-scopes-personas/06-allied-personas.md), [Motivations et langage commun](topics/06-manage-finops-practice/02-team.md#motivations-et-langage-commun) |
| 6 | FinOps Domains & Capabilities | Topics [03](topics/03-understand-usage-cost.md) à [06](topics/06-manage-finops-practice.md) |
| 7 | Anatomy of the Cloud Bill | [Anatomie d'une facture cloud](topics/03-understand-usage-cost.md#anatomie-dune-facture-cloud) |
| 8 | Data in the Path | [01-data-ingestion](topics/03-understand-usage-cost/01-data-ingestion.md), [02-focus](topics/03-understand-usage-cost/02-focus.md) |
| 9 | Inform Phase | [01-inform](topics/02-phases-maturite/01-inform.md), topics [03](topics/03-understand-usage-cost.md) et [04](topics/04-quantify-business-value.md) |
| 10 | Optimize Phase | [02-optimize](topics/02-phases-maturite/02-optimize.md), [topic 05](topics/05-optimize-usage-cost.md) |
| 11 | Operate Phase | [03-operate](topics/02-phases-maturite/03-operate.md), [topic 06](topics/06-manage-finops-practice.md) |
| 12 | Adopting & Maturing FinOps | [05-maturity-model](topics/02-phases-maturite/05-maturity-model.md), [06-target-maturity](topics/02-phases-maturite/06-target-maturity.md), [07-assessment](topics/02-phases-maturite/07-assessment.md) |
| 13 | Resources & Review | [Fiche de synthèse](fiche-synthese.md), [examen blanc](examen-blanc.md) |

Le plan se termine par l'examen de certification (hors modules).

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
- [ ] Capabilities **retirées** ou renommées (ex. *Onboarding Workloads*, retirée) : table [Retraits et renommages](fiche-synthese.md#retraits-et-renommages)

### Concepts transverses à maîtriser
- [ ] **Showback vs chargeback**
- [ ] Coûts partagés et répartition (égale, proportionnelle, fixe, par proxy) ou financement central explicite (*informed ignore*)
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
- La banque de questions peut utiliser les **noms d'avant 2024–2026** (Executive, Cost Allocation, Managing Commitment Based Discounts, Chargeback & Finance Integration…). La correspondance est dans la table [Retraits et renommages](fiche-synthese.md#retraits-et-renommages) de la fiche de synthèse.
- Le chargeback n'est **pas** plus mature que le showback, qui est toujours requis.
- Aucun modèle d'équipe (centralisé, distribué, hub and spoke) ne correspond officiellement à Crawl, Walk ou Run.
- Rate Optimization : le FinOps central mène, avec Procurement et Leadership (pas Procurement seul).

## Ressources
- Framework : https://www.finops.org/framework/ (pages domaines, capabilities, personas, phases, maturité)
- Certification et cours : https://learn.finops.org
- FOCUS : https://focus.finops.org
- Livre *Cloud FinOps* (J.R. Storment & Mike Fuller, O'Reilly), en lecture ciblée seulement

## Fiches par topic
> Chaque fiche a été validée contre le framework officiel (finops.org, déc. 2026). Elle contient : ce qu'il faut maîtriser, une table « ancien nom → nom actuel », une mind map, des cheat codes, les pièges, un **exercice pratique** corrigé (calculs ou scénario), 10 à 12 QCM en anglais avec explications, un auto-test et les sources.

**Organisation des fiches** : chaque topic commence par **« Le principe »** (une phrase, une image, la question à se poser et un arbre de décision), puis donne ses **« Chiffres à connaître »** dans un tableau. Les sections marquées **« (approfondissement) »** sont à sauter en révision de dernière minute.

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
- [Fiche de synthèse](fiche-synthese.md) : les principes en une page, les réflexes, les formules, la carte des chiffres, la table des retraits et renommages et les pièges, à relire à J-2
- [Glossaire](glossaire.md) : les termes officiels du framework et de FOCUS
- [Révision express J-1](revision-express.md) : une page à relire la veille
- [Stickers](stickers.md) : un post-it par topic, ce qu'il faut apprendre et ne pas oublier
