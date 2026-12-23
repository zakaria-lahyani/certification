# Fiche de synthèse — FinOps Certified Practitioner (à relire à J-2)

> Le condensé des 6 [fiches topics](README.md#fiches-par-topic), à relire avec ta fiche d'erreurs ([suivi.md](suivi.md)).
> L'examen est **en anglais** : les termes officiels sont laissés en anglais.
> Règle d'or : choisis la réponse **la plus conforme au framework**, pas la plus « terrain ». Le FinOps maximise la **valeur**, il ne « coupe » pas.

## Les principes en une page

| Topic | Le principe | L'image |
|---|---|---|
| [01 · Principes, scopes, personas](topics/01-principes-scopes-personas.md) | Le FinOps maximise la valeur de la technologie : chaque équipe possède son usage, une fonction centrale outille et pilote l'achat des engagements (Procurement négocie les contrats), tous décident ensemble. | Une **copropriété** : chaque locataire règle son chauffage (usage), le syndic achète le gaz en gros pour l'immeuble (taux), l'assemblée vote les travaux selon ce qu'ils rapportent (valeur). |
| [02 · Phases et maturité](topics/02-phases-maturite.md) | On boucle Inform (voir), Optimize (choisir), Operate (faire) sur chaque capability, et on ne la fait mûrir que si la valeur business le justifie. | Un **potager** : on regarde, on choisit quoi tailler, on taille, on regarde à nouveau ; pas d'arrosage automatique (Run) là où tout pousse déjà. |
| [03 · Understand Usage & Cost](topics/03-understand-usage-cost.md) | Avant d'optimiser, il faut voir : collecter et normaliser les coûts, les rattacher à un propriétaire, les rendre lisibles, repérer l'inattendu. | Les **comptes d'une colocation** : relevés de toutes les banques (ingestion), même format (FOCUS), chaque dépense à un colocataire (allocation), tableau sur le frigo (reporting), alarme si l'électricité triple (anomalie). |
| [04 · Quantify Business Value](topics/04-quantify-business-value.md) | Montrer que chaque euro technologique produit la valeur attendue : on estime, prévoit et budgète la dépense, puis on la rapporte à la valeur. | Un **voyage en voiture** : comparer les itinéraires (estimation), calculer l'essence (prévision), l'argent confié avec une roue de secours (budget, holdback), la consommation aux 100 km (coût unitaire). |
| [05 · Optimize Usage & Cost](topics/05-optimize-usage-cost.md) | Coût = quantité × taux : Engineering réduit la quantité, l'équipe FinOps centrale baisse le taux, sans engager ce qui va disparaître. | Une **flotte de voitures de société** : rendre celles qui dorment au garage (usage), forfait annuel pour celles qui roulent tous les jours (rate) ; le forfait se paie même si la voiture reste au garage. |
| [06 · Manage the FinOps Practice](topics/06-manage-finops-practice.md) | Le domaine organise la pratique : un sponsor fixe le cap, une petite équipe forme et outille, des règles proportionnées au risque guident, la Finance impute, et chaque équipe reste propriétaire de son usage. | Un **club sportif** : la direction fixe l'ambition, l'entraîneur forme sans jouer à la place des joueurs, le règlement protège le jeu, le trésorier répartit les cotisations, le bilan de saison = l'assessment. |

Les questions à se poser : « Qui consomme, qui achète, qui décide ? » · « Le verbe, c'est voir, choisir ou faire ? » · « Payer la facture (BilledCost) ou responsabiliser une équipe (EffectiveCost) ? » · « Options pas encore choisies, travail prévu, financement ou valeur par euro ? » · « Quantité ou prix unitaire ? » · « Cette réponse aide-t-elle chaque équipe à décider elle-même, progressivement ? »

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

**Central = taux, local = usage** : le FinOps central mène les achats d'engagements (avec Procurement et Leadership) et diffuse les bonnes pratiques (principe 5), les équipes possèdent leur consommation (principe 3).

**Les 4 domaines et 22 capabilities (4-5-5-8)**
| Domaine | Capabilities |
|---|---|
| **Understand Usage & Cost** (4) | Data Ingestion · Allocation · Reporting & Analytics · Anomaly Management |
| **Quantify Business Value** (5) | Planning & Estimating · Forecasting · Budgeting · KPIs & Benchmarking · Unit Economics |
| **Optimize Usage & Cost** (5) | Architecting & Workload Placement · Usage Optimization · Rate Optimization · Licensing & SaaS · Sustainability |
| **Manage the FinOps Practice** (8) | Executive Strategy Alignment · FinOps Practice Operations · Governance, Policy & Risk · FinOps Education & Enablement · Invoicing & Chargeback · FinOps Assessment · Automation, Tools & Services · Intersecting Disciplines |

*Onboarding Workloads* n'en fait plus partie : capability **retirée** (voir [Retraits et renommages](#retraits-et-renommages)).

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

**Modèles d'équipe** (tableau officiel, *"guidance rather than a prescriptive model"*) :
| | Centralized | Distributed | Hub and Spoke |
|---|---|---|---|
| Taille d'organisation | Any | Large | Medium to large |
| Maturité | Any | Any | Medium to high |
| Complexité | Any | Complex | Complex or growing |

Il n'existe **aucune progression officielle** « virtuel = Crawl, central = Walk, hub = Run » : le modèle se choisit selon le contexte. Détail : [07-team-models](topics/01-principes-scopes-personas/07-team-models.md).

**FinOps Champion** (définition formelle) : une personne qui occupe un **rôle voisin** du FinOps (Finance, Engineering, ITAM ou autre équipe) et qui a été **sélectionnée** pour participer à un **programme formel** de champions FinOps. Ce n'est ni un practitioner à temps plein ni un simple volontaire ([07-team-models](topics/01-principes-scopes-personas/07-team-models.md#les-finops-champions)).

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

Les seuils chiffrés (allocation, couverture, écarts) sont dans la [carte des chiffres](#carte-des-chiffres).

- La maturité s'évalue **par capability**, pour un target group. **La valeur décide du niveau** : Run partout n'est pas un objectif.
- Lenses de l'assessment : **K-P-M-A-O** = Knowledge, Process, Metrics, Automation, Outcomes (l'ancienne liste avait Adoption). Référence : [07-assessment](topics/02-phases-maturite/07-assessment.md).
- Fréquence de l'assessment **« 1 · 2-4 · 4 »** : 1 fois par an en Crawl, 2 à 4 en Walk, 4 en Run.

## 3. Les réflexes « si la question dit X → réponds Y »

### Principes et personas
| La question dit… | Réponse attendue |
|---|---|
| Finance découvre la facture seule, équipes en silo | Principe 1 · collaborate |
| On choisit le moins cher malgré une dégradation client ; pilotage à la dépense totale | Principe 2 · business value |
| « Le coût, c'est l'affaire de l'équipe FinOps » | Principe 3 · ownership |
| Rapports en retard de 6 semaines, chiffres divergents | Principe 4 · data accessible, timely, accurate |
| Chaque équipe achète ses réservations sans coordination | Principe 5 · enabled centrally : le FinOps central mène, avec Procurement et Leadership |
| Capacité figée 12 mois pour le pic, budget statique | Principe 6 · variable cost model |
| Qui fait le pont finance ↔ ingénierie ? | **FinOps Practitioner** |
| Qui négocie l'accord d'entreprise ? | **Procurement**, avec les données d'usage du FinOps |
| Qui fournit la métrique de valeur d'un unit cost ? | **Product** |
| Audit de licences | **ITAM** (allied) |
| Meilleure première étape d'une pratique | **Sponsor exécutif** + petite équipe transverse (appui virtuel), puis **visibilité** (pas l'achat d'un outil) |
| À qui rattacher l'équipe FinOps ? | À l'exécutif qui rend la technologie utile : CTO/CIO le plus souvent, CFO si l'accent est le contrôle financier |
| Petite équipe centrale, des dizaines d'équipes réticentes | Programme **FinOps Champions** |
| Démarrage avec besoin de gouvernance / standards + vitesse locale | **Centralized** (toute taille, toute maturité) / **Hub and spoke** (maturité *medium to high*) |

### Understand Usage & Cost
| La question dit… | Réponse attendue |
|---|---|
| Normaliser les données de plusieurs fournisseurs | **Data Ingestion** + **FOCUS** (une spécification ouverte, pas un outil) |
| Rapprocher avec la facture | **BilledCost** |
| Allouer aux équipes, prévoir | Coût **amorti** (EffectiveCost) ; un achat upfront fausse la vision billed |
| Ligne d'achat d'engagement vs usage couvert | Purchase : EffectiveCost = 0 · usage couvert : BilledCost = 0 |
| Montrer les coûts sans écriture comptable | **Showback** (toujours requis) — référence : [04-showback-chargeback](topics/03-understand-usage-cost/04-showback-chargeback.md) |
| Imputer formellement au P&L des équipes | **Chargeback**, capability **Invoicing & Chargeback** (domaine Manage). Il dépend de la politique comptable et n'est **pas plus mature** que le showback |
| Coût partagé (support, plateforme) | « Le gâteau partagé » : even split · proportional · fixed · proxy · ou financement central explicite (*informed ignore*) |
| Tags manquants à la création | **Shift left** : métadonnées obligatoires au provisioning ; Run = création **bloquée** sans tags (Walk : champs obligatoires dans le template, sans blocage) |
| Seulement des alertes budget comme détection | Anomaly Management **Crawl** |
| Anomalie due à un lancement légitime | **Ajuster le coût attendu** : toute anomalie ne se corrige pas dans l'environnement |
| Les 3 blocs d'Anomaly Management | **Detect · Enable · Manage** |
| Qui fixe les seuils low / medium / high / critical ? | Idéalement les **utilisateurs métier** ; le framework ne fixe pas de montants |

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
| Moins de prix unitaire (engagements, remises, spot) | **Rate Optimization** : le FinOps central (l'équipe FinOps) mène, avec Procurement et Leadership |
| Rightsizing | Une pratique de Usage Optimization, pas une capability |
| Viser 100 % de couverture | Risqué : couvrir la base stable, « les creux, pas les pics » |
| Utilisation basse | On paie du vide (*vacancy*) : un engagement est un coupon, pas une ressource |
| Repères Rate Optimization | **« 80 / 9 / 10 »** (voir la carte des chiffres) |
| Batch sans état, tolérant aux interruptions | **Spot** |
| Licences revues seulement au renouvellement | Licensing & SaaS **Crawl** |
| Double run pendant une migration | **Transition states** (Architecting & Workload Placement) |
| Exécuter la décision de placement (tags, baselines, reporting dès le départ) | **Onboarding**, notion d'Architecting & Workload Placement (l'ancienne capability *Onboarding Workloads* est retirée) |
| AURI / PURI / NURI · Standard vs Convertible | All / Partial / No Upfront (plus d'avance = plus de remise, upfront amorti) · Convertible = plus flexible, moins remisé |
| Blended vs unblended rate | Blended = taux moyen lissé sur un groupe · Unblended = coût réellement facturé à la ressource |
| Usage d'abord ou taux d'abord ? | Usage d'abord idéalement, mais **n'attends pas** : approche équilibrée et itérative |

### Manage the FinOps Practice
| La question dit… | Réponse attendue |
|---|---|
| Sponsor, droits de décision, arbitrage d'investissement | **Executive Strategy Alignment** (nouvelle en 2026) |
| Culture, structure d'équipe, champions, modèle de décision | **FinOps Practice Operations** (remplace *Establishing FinOps Culture* et *Decision & Accountability Structure*) |
| Build or buy d'un outil FinOps | **Automation, Tools & Services** (critères : functionality, integration, cost, scalability, sustainability, open standards) |
| Rapprochement facture, GL, clôture | **Invoicing & Chargeback** (facture après la fin du mois → estimer puis *true-up*) |
| Une BU conteste sa part de coûts partagés | Règle **FinOps + Finance** documentée, révisée pour toutes les BU — référence : [litige de chargeback](topics/06-manage-finops-practice/03-rules-and-money.md#cas-de-référence--litige-de-chargeback) |
| Contexte variable | **Guideline** ; décision à faible valeur → **guardrail** ; automatisation qui croît avec la maturité |
| Travailler avec ITAM, ITSM, ITFM | **Intersecting Disciplines** : coordonner, ne pas commander |
| Formation requise pour toutes les personas | **FinOps Education & Enablement**, niveau Run |
| Question citant *Onboarding Workloads* | Capability retirée : répondre sur le fond (estimer, taguer dès le départ, budgéter le double coût) — [01-lead](topics/06-manage-finops-practice/01-lead.md#ancienne-capability--onboarding-workloads) |

## 4. Les formules à faire de tête

| Indicateur | Formule | Exemple |
|---|---|---|
| Coverage | usage couvert ÷ usage éligible | 16 k€ couverts sur 20 k€ → 80 % |
| Utilization | engagement utilisé ÷ engagement acheté | 14 k€ utilisés sur 16 k€ → 87,5 % |
| ESR (formule d'examen) | 1 − (dépense réelle ÷ équivalent on-demand) | 14,4 k€ payés pour 20 k€ → 28 % |
| Break-even (mois) | durée × (1 − remise) ÷ utilisation | 12 × 0,65 ÷ 1 → 7,8 mois ; à 87,5 % → 8,9 mois |
| Forecast accuracy | (Forecast − Actual) ÷ Forecast | on divise par la **référence** |
| Budget variance | (Budget − Actual) ÷ Budget | 500 k$ prévus, 570 k$ réels → −14 % → Walk |
| Unit cost | coût ÷ unités de valeur | 80 k$ ÷ 400 k commandes = 0,20 $ |
| % alloué | coût alloué ÷ coût total, de préférence en **amorti** | |

- L'ESR est presque toujours **inférieur** à la remise affichée. Les autres écritures de l'ESR (FOCUS, playbook, modèle mental) sont en approfondissement dans [03-rate-optimization](topics/05-optimize-usage-cost/03-rate-optimization.md#variantes-de-lesr-approfondissement).

## Carte des chiffres

| Chiffre | Ce que c'est | Topic |
|---|---|---|
| **Examen** | | |
| 50 Q · 60 min · 75 % | Format de l'examen (≈ 1 min 10 par question, 38/50 pour réussir) | README |
| **Framework, principes, personas** | | |
| 6 | Principes, sans ordre d'importance (« Ces Bons Outils Donnent Ces Valeurs ») | 01 |
| 2019 → 2025 | Création des principes → première reformulation (4 principes sur 6 ; 1 et 6 inchangés) | 01 |
| 2021 · déc. 2023 · 2025 · mars 2026 | Versions de la définition : *discipline* → *value of cloud* → *and technology* → *value of technology* | 01 |
| 4 · 22 (4-5-5-8) | Domaines et capabilities du Framework | 01, 06 |
| 6 · 5 | Core personas (« 3P qui FÊLent ») · allied personas (« 3 IT + 2 S ») | 01 |
| 2024 | Renommage des personas (Executive → Leadership…) et regroupement Core / Allied | 01 |
| 7 (+) · 5 | Technology categories de la page d'accueil (liste ouverte) · catégories avec page dédiée (pas Private Cloud ni Licenses) | 01 |
| 3 (+) | Exemples de scopes de la page d'accueil : Custom, Product, Cost Center | 01 |
| 3 | Structures d'équipe : Centralized, Distributed, Hub and spoke (aucune progression imposée) | 01, 06 |
| Any / Large / Medium to large | Taille d'organisation du tableau officiel : Centralized / Distributed / Hub and Spoke | 01 |
| Any / Any / Medium to high | Maturité du tableau officiel : Centralized / Distributed / Hub and Spoke | 01, 06 |
| 60 % · 21 % | Centralized enablement · hub and spoke (State of FinOps 2026) | 01 |
| 78 % · 8 % | Pratiques rattachées au CTO/CIO · au CFO | 01 |
| 8 à 10 | Practitioners en moyenne pour 100 M$ ou plus de dépense gérée (+ 3 à 10 prestataires) | 01 |
| 2 | Certifications par persona : Engineer pour Engineering, Practitioner pour les autres | 06 |
| **Phases, maturité, assessment** | | |
| 3 · 3 | Phases (Inform, Optimize, Operate) · niveaux (Crawl, Walk, Run ; pas de « Fly ») | 02 |
| ≥ 70 / ≥ 85 / > 90 % | Coûts alloués à un propriétaire, Crawl / Walk / Run (Maturity Model) | 02 |
| ≈ 60 / > 75 / > 80 % | Couverture des engagements, Crawl / Walk / Run | 02 |
| < 20 / < 10 / < 5 % | Écart **prévision**/réel, Crawl / Walk / Run (page Maturity Model, exemple illustratif) | 02, 04 |
| 20 / 15 / 12 % | Écart **budget**/réel, Crawl / Walk / Run (page Budgeting) ; l'ancienne page Forecasting les donnait pour la prévision. Règle : Maturity Model ou 10 % dans les options → 20/10/5 ; ancienne page Forecasting ou Budgeting → 20/15/12 | 02, 04 |
| Aucun | Seuil d'écart sur la page Forecasting actuelle : chaque organisation fixe le sien | 04 |
| ≥ 80 % → ≥ 90 % | Ancien repère d'allocation Crawl → Run (ancienne page Forecasting) | 02, 04 |
| 5 % | Ancienne page Budget Management : en Run, on reste dans les 5 % du budget | 04 |
| 3 · 4 | Activités de FinOps Assessment (Goals, Baseline, Continuous) · étapes du guide (Define, Measure, Analyze, Act) | 02 |
| 5 × 0-4 = 20 | Lenses K-P-M-A-O et score max d'une capability ; on priorise l'écart à la cible | 02, 06 |
| 1 / 2 à 4 / 4 par an | Cadence d'assessment Crawl / Walk / Run (« 1 · 2-4 · 4 ») | 02, 06 |
| **Données, allocation, anomalies** | | |
| 4 | Capabilities de Understand Usage & Cost | 03 |
| 3 + 1 | Stratégies d'Allocation (allocation, tagging, coûts partagés) + *Validate allocation compliance* | 03 |
| 5 | Façons de traiter un coût partagé (« le gâteau partagé ») : even split, proportional, fixed, proxy, informed ignore | 03 |
| 1 / jour | Livraison minimale des données fournisseurs | 03 |
| 1 et 3 jours ouvrés | Incident de données analysé sous 1, résolu sous 3 ; changement de source repéré sous 1, intégré sous 3 | 03 |
| ≈ 1 mois | Cost Visibility Delay en Crawl (la donnée arrive avec la facture) | 03 |
| > 90 % | Overall Tagging Compliance (pas 100 %) | 03 |
| 100 % | Validation de la répartition : coûts partagés répartis ÷ coûts partagés totaux | 03 |
| × 100 | Allocation Accuracy Index = coûts attribués directement ÷ coût total × 100 | 03 |
| 4 | Colonnes de coût FOCUS : List, Contracted, Billed, Effective | 03 |
| 5 · 1 | Valeurs de ChargeCategory (Usage, Purchase, Tax, Credit, Adjustment) · valeur de ChargeClass (Correction, sinon null) | 03 |
| 1.5 | Version FOCUS publiée actuelle (ratifiée le 3 déc. 2026, annoncée le 10 déc. 2026) | 03 |
| 1.4 | Version FOCUS ratifiée le 4 juin 2026 (annoncée le 10 juin) : datasets Billing Period et Invoice Detail | 03 |
| 1.3 | ServiceProviderName remplace ProviderName | 03 |
| 4 | Niveaux de sévérité d'une anomalie : low, medium, high, critical | 03 |
| > 1 semaine | Délai de réaction aux anomalies, marqueur Crawl | 02, 03 |
| < 2 / 2–7 / > 7 % | Anomaly Detection Rate (dépense IA) = coût des pics anormaux ÷ dépense IA totale : vert, jaune, rouge | 03 |
| **Valeur business** | | |
| 5 × 3 | Capabilities de Quantify Business Value, chacune avec 3 blocs d'activités | 04 |
| 5 | Étapes de l'escalade d'un dépassement (alerte → optimisation → holdback → niveau supérieur ou Finance → Leadership) | 04 |
| 5 | Exigences d'une avoidance crédible (baseline, demande, preuve, horizon, validation) | 04 |
| 1 à 3 jours | Durée d'un trial run | 04 |
| CPI > 1 | Mieux que le plan (= 1 conforme, < 1 en retard) | 04 |
| ≤ 1,0 | Data Value Density : la maintenance coûte plus que le bénéfice | 04 |
| 0,005 $ | Cost per API Call officiel : 1 200 $ ÷ 240 000 appels | 04 |
| 150 % | AI Initiative ROI officiel : (50 000 − 20 000) ÷ 20 000 × 100 | 04 |
| **Optimisation** | | |
| ~80 % · < 9 mois · > 10 % | « 80 / 9 / 10 » : utilisation cible resource-based stable, break-even max, ROI min d'un engagement | 05 |
| ≥ 90 % | Économies par dollar engagé visées pour le spend-based (repère finops.org) | 05 |
| 8 / 8,9 / 10 mois | Break-even de l'exemple officiel (12 mois, 33 % de remise) à 100 / 90 / 80 % d'utilisation | 05 |
| 1 ou 3 ans | Durée habituelle d'un engagement (plus long = plus remisé) | 05 |
| Au jour près · toute l'année | Détection des engagements inutilisés · achats étalés (laddering) | 05 |
| 0 / 23 / 46 % | ESR médian, 75e et 98e percentile du playbook ESR (ordre de grandeur, pas une cible) | 05 |
| ≥ 50 % | Avance minimale d'un Partial Upfront AWS | 05 |
| 60 à 90 jours | Données d'usage à analyser avant un renouvellement de licences | 05 |
| 0 à 100 | Échelle du COIN (plus haut = mieux ; exemple officiel ≈ 87,7) | 05 |
| 1,0 | PUE idéal (plus bas = mieux) | 05 |
| 5 axes | Trade-off model : coût, valeur, souveraineté, résilience, durabilité | 05 |
| 7 / 3 / 4 / 3 / 6 | Activités officielles : Architecting, Usage (blocs), Rate (blocs), Licensing (blocs), Sustainability | 05 |
| **Pratique** | | |
| 8 | Capabilities de Manage the FinOps Practice (4 paires : diriger, équipe, règles et argent, outils et voisins) | 06 |
| 4 | Principes soutenus par le domaine (collaborer, posséder son usage, données à temps, enabled centrally) | 06 |
| 4 | Volets d'Executive Strategy Alignment | 06 |
| 3 · 4 | Étapes d'adoption (Plan, Socialize, Prepare) · étapes du working group Adopting FinOps (Research, Propose, Prepare, Launch) | 06 |
| 3 | Décisions types du modèle de décision : prépaiement, dépassement de budget, anomalie | 06 |
| 3 | Mécanismes de gouvernance : guidelines, guardrails, automation | 06 |
| 11 | Catégories de risque de Governance, Policy & Risk | 06 |
| 3 à 12 jours | Arrivée de la facture après la fin du mois (d'où estimation puis true-up) | 06 |

## Retraits et renommages

> La banque de questions peut dater. Ce tableau est la référence unique pour toute la certification : traduis l'ancien nom, puis réponds sur le fond.

| Ancien | Actuel | Quand |
|---|---|---|
| Définition : *cloud financial management discipline* → *business value of cloud* → *and technology* | *maximizes the business value of **technology*** | 2021 → déc. 2023 → 2025 → mars 2026 |
| Executive · Engineering & Operations · Business/Product Owner | **Leadership** · **Engineering** · **Product** (+ regroupement **Core / Allied**) | 2024 |
| A centralized team drives FinOps | FinOps should be **enabled centrally** | 2025 |
| Decisions are driven by business value of cloud | Business value drives **technology** decisions | 2025 |
| Everyone takes ownership for their cloud usage | … for their **technology** usage | 2025 |
| Reports / FinOps data should be accessible and timely | … accessible, timely, **and accurate** | 2025 |
| FinOps Lifecycle | FinOps **Phases** | — |
| Scopes 2025 = Public Cloud, SaaS, Data Center | aujourd'hui des **technology categories** ; un scope suit une construction business | 2026 |
| Organizational Alignment | **Manage the FinOps Practice** | 2024 |
| Performance Tracking & Benchmarking + Real-Time Decision Making | **Quantify Business Value** | 2024 |
| Cloud Usage Optimization + Cloud Rate Optimization → Optimize Cloud Usage & Cost | **Optimize Usage & Cost** | 2024 → 2025 |
| Understand **Cloud** Usage & Cost | **Understand Usage & Cost** | 2025 |
| Data Ingestion & Normalization | **Data Ingestion** | — |
| Cost Allocation (Metadata & Hierarchy) + Managing Shared Cost | **Allocation** | — |
| Data Analysis and Showback | **Reporting & Analytics** | — |
| Managing Anomalies | **Anomaly Management** | — |
| Budget Management · Measuring Unit Costs | **Budgeting** · **Unit Economics** | 2024 |
| Benchmarking | **KPIs & Benchmarking** | 2026 |
| Managing Commitment Based Discounts | **Rate Optimization** (tous les leviers de taux) | — |
| Resource Utilization & Efficiency + Workload Management & Automation → **Workload Optimization** | **Usage Optimization** | 2026 |
| Architecting for Cloud | **Architecting & Workload Placement** | 2026 |
| Cloud Sustainability | **Sustainability** | 2026 |
| Establishing FinOps Culture + Establishing a FinOps Decision & Accountability Structure | remplacées par **FinOps Practice Operations** | Framework actuel |
| Chargeback & Finance Integration | **Invoicing & Chargeback** (domaine Manage) | — |
| Cloud Policy & Governance → Policy & Governance | **Governance, Policy & Risk** | 2024 → 2025 → 2026 |
| FinOps Tools & Services | **Automation, Tools & Services** | 2026 |
| FinOps & Intersecting Frameworks | **Intersecting Disciplines** | — |
| *Onboarding Workloads* (domaine Manage) | **Retirée** : absente du Framework, sans fusion annoncée. La notion d'*onboarding* (exécuter la décision de placement) est citée dans **Architecting & Workload Placement**. Détail : [01-lead](topics/06-manage-finops-practice/01-lead.md#ancienne-capability--onboarding-workloads) | Framework actuel |
| — | **Executive Strategy Alignment** : nouvelle capability | 2026 |
| Lens d'assessment *Adoption* | Lens **Outcomes** | guide actuel |
| Écart de prévision 20/15/12 % · allocation 80 → 90 % (ancienne page Forecasting) | Écart budget 20/15/12 % · écart prévision 20/10/5 % · allocation 70/85/> 90 % | pages actuelles |
| FOCUS `ProviderName` | `ServiceProviderName` | FOCUS 1.3 |

## 5. Les pièges qui reviennent

- **« Coupez tout »** : presque toujours faux, car le framework vise la valeur.
- **« L'équipe FinOps est responsable des coûts des équipes »** : faux. Elle *enable*, chacun possède son usage.
- **« Rate Optimization = Procurement seul »** : faux. Le FinOps central mène, avec Procurement et Leadership.
- **« Chargeback = étape de maturité après le showback »** : faux. Le showback est toujours requis et aucun des deux n'est plus mature.
- **« Il faut être Run partout »** : faux. La cible se fixe sur le **besoin business**, pas sur « score actuel + 1 ».
- **« Optimize = appliquer les optimisations »** : faux. Optimize identifie les options, Operate exécute.
- **« Commencer par acheter l'outil le plus complet »** : faux. Il faut d'abord un sponsor, des objectifs et de la visibilité.
- **« Grande équipe centrale dès le départ »** : faux. En Crawl de FinOps Practice Operations, la grille cite un soutien virtuel ; ce n'est pas un modèle d'équipe imposé.
- **« Virtuel = Crawl, central = Walk, hub = Run »** : faux. Aucune progression officielle ; Centralized convient à toute maturité.
- **« Onboarding Workloads est une capability actuelle »** : faux, elle est retirée (le domaine Manage compte 8 capabilities).
- **Confondre coverage et utilization**, ou ESR et taux de remise.
- **Confondre 20/10/5** (écart de prévision) et **20/15/12** (écart budget ; ancienne page Forecasting). Règle : Maturity Model ou 10 % dans les options → 20/10/5 ; ancienne page Forecasting ou Budgeting → 20/15/12.
- **« Les scopes sont des comptes ou des fournisseurs »** : faux. Un scope suit une décision business.
- **« Security et ITAM sont core »** : faux, ce sont des allied personas. Procurement et Product sont core.

## 6. Le jour J
- 50 questions en 60 min, soit **~1 min 10 par question**. Marque les questions longues et reviens-y.
- Si un ancien nom apparaît, traduis-le avec [Retraits et renommages](#retraits-et-renommages), puis réponds sur le fond.
- Entre deux réponses plausibles, prends celle qui contient **collaboration, valeur, visibilité d'abord, itératif**.
