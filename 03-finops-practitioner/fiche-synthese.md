# Fiche de synthèse — FinOps Certified Practitioner (à relire à J-2)

> Le condensé des 6 [fiches topics](README.md#fiches-par-topic), à relire avec ta fiche d'erreurs ([suivi.md](suivi.md)).
> L'examen est **en anglais** : les termes officiels sont laissés en anglais.
> Règle d'or : choisis la réponse **la plus conforme au framework**, pas la plus « terrain ». Le FinOps maximise la **valeur**, il ne « coupe » pas.

## 1. Le socle à réciter

**Définition** : *"FinOps is an operational framework and cultural practice which maximizes the business value of technology, enables timely data-driven decision making, and creates financial accountability through collaboration between engineering, finance, and business teams."*
Les mots-clés d'une bonne réponse sont **business value**, **timely**, **accountability** et **collaboration**. « Réduire les coûts » n'apparaît pas dans la définition.

**Les 6 principes** (aucun ordre d'importance) — « Ces Bons Outils Donnent Ces Valeurs » :
1. Teams need to **collaborate**
2. **Business value** drives technology decisions
3. Everyone takes **ownership** for their technology usage
4. FinOps **data** should be accessible, timely, and accurate
5. FinOps should be enabled **centrally**
6. Take advantage of the **variable cost** model of the cloud

**Central = taux, local = usage** : le central achète les engagements et diffuse les bonnes pratiques (principe 5), les équipes possèdent leur consommation (principe 3).

**Les 4 domaines et 22 capabilities (4-5-5-8)**
| Domaine | Capabilities |
|---|---|
| **Understand Usage & Cost** (4) | Data Ingestion · Allocation · Reporting & Analytics · Anomaly Management |
| **Quantify Business Value** (5) | Planning & Estimating · Forecasting · Budgeting · KPIs & Benchmarking · Unit Economics |
| **Optimize Usage & Cost** (5) | Architecting & Workload Placement · Usage Optimization · Rate Optimization · Licensing & SaaS · Sustainability |
| **Manage the FinOps Practice** (8) | Executive Strategy Alignment · FinOps Practice Operations · Governance, Policy & Risk · FinOps Education & Enablement · Invoicing & Chargeback · FinOps Assessment · Automation, Tools & Services · Intersecting Disciplines |

**Personas** : « 3P qui FÊLent » pour les 6 core, « 3 IT + 2 S » pour les 5 allied.
| Core persona | Réflexe |
|---|---|
| FinOps Practitioner | fait le lien, éduque, anime les fonctions centrales (engagements, tagging, reporting) |
| Engineering | **consomme** : rightsizing, extinction, architecture, investigation des anomalies |
| Finance | **prévoit et compte** : budget, forecast, factures, showback/chargeback |
| Product | **définit la valeur** : côté valeur (le **dénominateur**) des unit economics |
| Procurement | **achète** : contrats, négociation, accords d'entreprise, licences |
| Leadership | **décide et finance** : objectifs, arbitrage, sponsor de l'équipe FinOps |

Allied : **ITAM** (licences, inventaire) · **ITFM** (finance IT, TCO) · **ITSM** (SLA vs coût) · **Security** (anomalies, IAM) · **Sustainability** (carbone).

**Scope ≠ catégorie** : un scope est *"a defined segment of spending across technology categories, aligned to business constructs"*. Il suit une question business, peut traverser plusieurs catégories et chevaucher d'autres scopes. Les 7 catégories : Public Cloud, Private Cloud, Data Center · SaaS, Licenses · Data Platform, AI.

## 2. Phases et maturité

| Phase | Sous-titre | Verbe | Exemples |
|---|---|---|---|
| **Inform** | Visibility & Allocation | **voir** | ingestion, allocation, showback, détection d'anomalie, forecast |
| **Optimize** | Rates & Usage | **choisir** (identifier et documenter des options) | repérer le rightsizing, modéliser un achat d'engagement |
| **Operate** | Continuous Improvement & Usage | **faire** | mettre en œuvre, automatiser, faire mûrir les capabilities, culture |

Le cycle est **itératif**. Plusieurs équipes peuvent être dans des phases différentes en même temps, et rien n'oblige à finir Inform avant d'optimiser.

| | Crawl | Walk | Run |
|---|---|---|---|
| Caractère | low hanging fruit, KPIs basiques | compris par la plupart des équipes, **informed ignoring** des cas limites | toutes les équipes, **l'automatisation est l'approche préférée** |
| % de dépense allouable | ≥ 70 % | ≥ 85 % | > 90 % |
| Couverture des engagements | ≈ 60 % | > 75 % | > 80 % |
| Écart prévision/réel (page Maturity Model) | < 20 % | < 10 % | < 5 % |
| Écart budget/réel (page Budgeting) | 20 % | 15 % | 12 % |

- La maturité s'évalue **par capability**, pour un target group. **La valeur décide du niveau** : Run partout n'est pas un objectif.
- Lenses de l'assessment : **K-P-M-A-O** = Knowledge, Process, Metrics, Automation, Outcomes (l'ancienne liste avait Adoption).
- Fréquence de l'assessment **« 1-2-4 »** : 1 fois par an en Crawl, 2 à 4 en Walk, 4 en Run.

## 3. Les réflexes « si la question dit X → réponds Y »

### Principes et personas
| La question dit… | Réponse attendue |
|---|---|
| Finance découvre la facture seule, équipes en silo | Principe 1 · collaborate |
| On choisit le moins cher malgré une dégradation client ; pilotage à la dépense totale | Principe 2 · business value |
| « Le coût, c'est l'affaire de l'équipe FinOps » | Principe 3 · ownership |
| Rapports en retard de 6 semaines, chiffres divergents | Principe 4 · data accessible, timely, accurate |
| Chaque équipe achète ses réservations sans coordination | Principe 5 · enabled centrally |
| Capacité figée 12 mois pour le pic, budget statique | Principe 6 · variable cost model |
| Qui fait le pont finance ↔ ingénierie ? | **FinOps Practitioner** |
| Qui négocie l'accord d'entreprise ? | **Procurement**, avec les données d'usage du FinOps |
| Qui fournit la métrique de valeur d'un unit cost ? | **Product** |
| Audit de licences | **ITAM** (allied) |
| Meilleure première étape d'une pratique | **Sponsor exécutif** + petite équipe virtuelle, puis **visibilité** (pas l'achat d'un outil) |
| À qui rattacher l'équipe FinOps ? | À l'exécutif qui rend la technologie utile : CTO/CIO le plus souvent (78 %), CFO si l'accent est le contrôle financier |

### Understand Usage & Cost
| La question dit… | Réponse attendue |
|---|---|
| Normaliser les données de plusieurs fournisseurs | **Data Ingestion** + **FOCUS** (une spécification ouverte, pas un outil) |
| Rapprocher avec la facture | **BilledCost** |
| Allouer aux équipes, prévoir | Coût **amorti** (EffectiveCost) ; un achat upfront fausse la vision billed |
| Ligne d'achat d'engagement vs usage couvert | Purchase : EffectiveCost = 0 · usage couvert : BilledCost = 0 |
| Montrer les coûts sans écriture comptable | **Showback** (toujours requis) |
| Imputer formellement au P&L des équipes | **Chargeback**, capability **Invoicing & Chargeback** (domaine Manage). Il dépend de la politique comptable et n'est **pas plus mature** que le showback |
| Coût partagé (support, plateforme) | Proportional · Even split · Fixed, ou financement central explicite (*informed ignore*) |
| Tags manquants à la création | **Shift left** : métadonnées obligatoires au provisioning (Run) |
| Seulement des alertes budget comme détection | Anomaly Management **Crawl** |
| Anomalie due à un lancement légitime | **Ajuster le coût attendu** : toute anomalie ne se corrige pas dans l'environnement |
| Les 3 blocs d'Anomaly Management | **Detect · Enable · Manage** |

### Quantify Business Value
| La question dit… | Réponse attendue |
|---|---|
| Scénarios « et si » avant une décision | **Planning & Estimating** |
| Travail déjà prévu, modèle de dépense future | **Forecasting** (trend → rolling → driver-based avec la maturité) |
| Prévision basée sur les commandes ou les utilisateurs actifs | **Driver-based** |
| Facture ↑ et coût unitaire ↓ | Croissance **saine** (économies d'échelle) |
| Facture ↑ et coût unitaire ↑ | **Dérive** à investiguer |
| Coût par vCPU | Resource efficiency metric, pas une business metric |
| Écart favorable très fort | Pas idéal non plus : budget mal estimé, fonds immobilisés |
| Run en budgeting | Trimestriel glissant + seuils temps réel **avant** le dépassement |
| Dépense future évitée | **Cost avoidance** : ce n'est pas une baisse du run rate ; il faut une baseline et une validation |
| Coût des environnements hors production | **Cost to produce** ; la production = **cost to serve** |

### Optimize Usage & Cost
| La question dit… | Réponse attendue |
|---|---|
| Moins de quantité (taille, horaires, suppression) | **Usage Optimization** (Engineering) |
| Moins de prix unitaire (engagements, remises, spot) | **Rate Optimization** (centralisée) |
| Rightsizing | Une pratique de Usage Optimization, pas une capability |
| Viser 100 % de couverture | Risqué : couvrir la base stable, « les creux, pas les pics » |
| Utilisation basse | On paie du vide (*vacancy*) : un engagement est un coupon, pas une ressource |
| Repères Rate Optimization | **80 / 9 / 10** : ~80 % d'utilisation (resource-based stable), break-even < 9 mois, ROI > 10 % |
| Batch sans état, tolérant aux interruptions | **Spot** |
| Licences revues seulement au renouvellement | Licensing & SaaS **Crawl** |
| Double run pendant une migration | **Transition states** (Architecting & Workload Placement) |
| AURI / PURI / NURI · Standard vs Convertible | All / Partial / No Upfront (plus d'avance = plus de remise, upfront amorti) · Convertible = plus flexible, moins remisé |
| Blended vs unblended rate | Blended = taux moyen lissé sur un groupe · Unblended = coût réellement facturé à la ressource |
| Usage d'abord ou taux d'abord ? | Usage d'abord idéalement, mais **n'attends pas** : approche équilibrée et itérative |

### Manage the FinOps Practice
| La question dit… | Réponse attendue |
|---|---|
| Sponsor, droits de décision, arbitrage d'investissement | **Executive Strategy Alignment** (nouvelle en 2026) |
| Culture, structure d'équipe, champions | **FinOps Practice Operations** |
| Build or buy d'un outil FinOps | **Automation, Tools & Services** (critères : functionality, integration, cost, scalability, sustainability, open standards) |
| Rapprochement facture, GL, clôture | **Invoicing & Chargeback** (facture 3 à 12 jours après la fin du mois → estimer puis *true-up*) |
| Contexte variable | **Guideline** ; décision à faible valeur → **guardrail** ; automatisation qui croît avec la maturité |
| Travailler avec ITAM, ITSM, ITFM | **Intersecting Disciplines** : coordonner, ne pas commander |
| Formation requise pour toutes les personas | **FinOps Education & Enablement**, niveau Run |

## 4. Les formules à faire de tête

| Indicateur | Formule | Exemple |
|---|---|---|
| Coverage | usage couvert ÷ usage éligible | 16 k€ couverts sur 20 k€ → 80 % |
| Utilization | engagement utilisé ÷ engagement acheté | 14 k€ utilisés sur 16 k€ → 87,5 % |
| ESR | 1 − (payé ÷ équivalent on-demand) | 14,4 k€ payés pour 20 k€ → 28 % |
| Break-even (mois) | durée × (1 − remise) ÷ utilisation | 12 × 0,65 ÷ 1 → 7,8 mois ; à 87,5 % → 8,9 mois |
| Forecast accuracy | (Forecast − Actual) ÷ Forecast | on divise par la **référence** |
| Budget variance | (Budget − Actual) ÷ Budget | 500 k$ prévus, 570 k$ réels → −14 % → Walk |
| Unit cost | coût ÷ unités de valeur | 80 k$ ÷ 400 k commandes = 0,20 $ |
| % alloué | coût alloué ÷ coût total, de préférence en **amorti** | |

- L'ESR est presque toujours **inférieur** à la remise affichée.
- Le raccourci « utilisation × couverture × remise » **surestime** l'ESR dès que l'utilisation est sous 100 %.

## 5. Les anciens noms (la banque de questions peut dater)

| Ancien | Actuel |
|---|---|
| Executive · Engineering & Operations · Business/Product Owner | **Leadership** · **Engineering** · **Product** |
| A centralized team drives FinOps | FinOps should be **enabled centrally** |
| Decisions are driven by business value of cloud | Business value drives **technology** decisions |
| Reports / FinOps data should be accessible and timely | … accessible, timely, **and accurate** |
| FinOps Lifecycle | FinOps **Phases** |
| Understand / Optimize **Cloud** Usage & Cost · Organizational Alignment | Understand / Optimize Usage & Cost · **Manage the FinOps Practice** |
| Cost Allocation + Managing Shared Cost | **Allocation** |
| Data Analysis and Showback | **Reporting & Analytics** |
| Managing Anomalies | **Anomaly Management** |
| Data Ingestion & Normalization | **Data Ingestion** |
| Budget Management · Measuring Unit Costs · Benchmarking | **Budgeting** · **Unit Economics** · **KPIs & Benchmarking** |
| Managing Commitment Based Discounts | **Rate Optimization** |
| Resource Utilization & Efficiency + Workload Management & Automation → Workload Optimization | **Usage Optimization** |
| Architecting for Cloud · Cloud Sustainability | **Architecting & Workload Placement** · **Sustainability** |
| Establishing FinOps Culture + Decision & Accountability Structure | **FinOps Practice Operations** |
| Chargeback & Finance Integration | **Invoicing & Chargeback** |
| Cloud Policy & Governance | **Governance, Policy & Risk** |
| FinOps Tools & Services | **Automation, Tools & Services** |
| FinOps & Intersecting Frameworks | **Intersecting Disciplines** |
| Scopes 2025 = Public Cloud, SaaS, Data Center | aujourd'hui des **technology categories** |

## 6. Les pièges qui reviennent

- **« Coupez tout »** : presque toujours faux, car le framework vise la valeur.
- **« L'équipe FinOps est responsable des coûts des équipes »** : faux. Elle *enable*, chacun possède son usage.
- **« Chargeback = étape de maturité après le showback »** : faux. Le showback est toujours requis et aucun des deux n'est plus mature.
- **« Il faut être Run partout »** : faux. La cible se fixe sur le **besoin business**, pas sur « score actuel + 1 ».
- **« Optimize = appliquer les optimisations »** : faux. Optimize identifie les options, Operate exécute.
- **« Commencer par acheter l'outil le plus complet »** : faux. Il faut d'abord un sponsor, des objectifs et de la visibilité.
- **« Grande équipe centrale dès le départ »** : faux. En Crawl, une équipe virtuelle suffit.
- **Confondre coverage et utilization**, ou ESR et taux de remise.
- **Confondre 20/10/5** (écart de prévision) et **20/15/12** (écart budget ; ancienne page Forecasting).
- **« Les scopes sont des comptes ou des fournisseurs »** : faux. Un scope suit une décision business.
- **« Security et ITAM sont core »** : faux, ce sont des allied personas. Procurement et Product sont core.

## 7. Le jour J
- 50 questions en 60 min, soit **~1 min 10 par question**. Marque les questions longues et reviens-y.
- Si un ancien nom apparaît, traduis-le avec la section 5, puis réponds sur le fond.
- Entre deux réponses plausibles, prends celle qui contient **collaboration, valeur, visibilité d'abord, itératif**.
