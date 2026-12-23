# Diriger : Executive Strategy Alignment et FinOps Assessment — FinOps Certified Practitioner
> Fiche détaillée du sujet « Lead » de la mind map de [06 — Manage the FinOps Practice](../06-manage-finops-practice.md). Domaine officiel : **Manage the FinOps Practice** (capabilities **Executive Strategy Alignment** et **FinOps Assessment**).

## L'essentiel en 5 lignes
- **Principe** : la direction fixe le cap et les droits de décision (ESA) ; l'évaluation mesure régulièrement où en est la pratique (Assessment).
- **Executive Strategy Alignment** (nouvelle en 2026) relie dépense et usage à la stratégie pour arbitrer selon la valeur ; public VP, SVP, EVP.
- ESA : **Crawl**, sponsor identifié mais FinOps sollicité **tard** ; **Walk**, cadence de gouvernance ; **Run**, FinOps **input obligatoire** des investissements.
- **FinOps Assessment** : mesure répétable de la maturité, sur un **Target Group** et **peu de capabilities**, en commençant par **l'auto-évaluation** de l'équipe FinOps.
- Cycle **Goals → Baseline → Continuous** ; évaluation annuelle (Crawl), semestrielle ou trimestrielle (Walk), trimestrielle (Run) ; lenses détaillées dans la fiche de référence.

## Vue d'ensemble : la paire « Diriger »
Le domaine **Manage the FinOps Practice** *« enables continuous improvement to change and align the entire organization »*. Il compte **8 capabilities**, à retenir en 4 paires :

| Paire | Capabilities | Fiche |
|---|---|---|
| **Diriger** (Lead) | Executive Strategy Alignment · FinOps Assessment | cette fiche |
| **Équipe** (Team) | FinOps Practice Operations · FinOps Education & Enablement | [02-team](02-team.md) |
| **Règles et argent** | Governance, Policy & Risk · Invoicing & Chargeback | [03-rules-and-money](03-rules-and-money.md) |
| **Outils et voisins** | Automation, Tools & Services · Intersecting Disciplines | [04-tools-and-neighbors](04-tools-and-neighbors.md) |

- Moyen mnémotechnique **« 4-5-5-8 = 22 »** : Understand Usage & Cost (4) · Quantify Business Value (5) · Optimize Usage & Cost (5) · Manage the FinOps Practice (8).
- Les deux capabilities « Diriger » répondent à deux questions de direction : **où va-t-on et qui décide ?** (ESA) et **où en est-on ?** (Assessment).
- Objectifs officiels du domaine qu'elles portent : *définir des critères d'évaluation des capabilities et des jalons de maturité* (Assessment) ; aligner la pratique sur la stratégie et les Scopes (ESA, via les objectifs « équipe adaptée à la maturité » et « outils alignés sur les Scopes »).
- Principes soutenus par le domaine : *Teams need to collaborate*, *Everyone takes ownership for their technology usage*, *FinOps data should be accessible, timely, and accurate*, *FinOps should be enabled centrally*. ESA ajoute explicitement *Business value drives technology decisions*.

### Anciens noms utiles

| Ce que dit une question ancienne | Lecture 2026 |
|---|---|
| Domaine *Organizational Alignment* | Domaine **Manage the FinOps Practice** (renommé en 2024) |
| Rôle « Executive » dans un vieux support | Persona **Leadership** |
| Pas d'équivalent | **Executive Strategy Alignment** : **nouvelle** capability 2026 |
| *FinOps Assessment* | Inchangé |
| *Onboarding Workloads* (2024) | Capability **retirée** du Framework (voir [plus bas](#ancienne-capability--onboarding-workloads)) |

## Executive Strategy Alignment

### Définition et périmètre
- **Définition (paraphrase officielle)** : relier la dépense, l'usage et l'adoption technologiques à la stratégie et aux priorités business, pour que la direction puisse **comparer les options, gérer les arbitrages et gouverner l'investissement selon la valeur**.
- Elle met en œuvre le principe **Business value drives technology decisions** (voir [02-six-principes](../01-principes-scopes-personas/02-six-principes.md)).
- Elle va au-delà de « éclairer les décisions » : elle **traduit l'intention de la direction en attentes, mesures et comportements partagés** dans toute l'organisation.
- Public : *« executive leaders, typically one level below C-level (VP, SVP, or EVP) »* et les équipes FinOps qui travaillent avec eux.
- Mécanisme : l'alignement se fait par des **FinOps Scopes** couvrant une ou plusieurs **Technology Categories** (Public Cloud, SaaS, Data Platform, AI, Private Cloud, Licenses, Data Center). Voir [03-scopes](../01-principes-scopes-personas/03-scopes.md).
- Unités de valeur citées : coût par transaction, *cost to serve*, et pour l'IA **coût par token** et **coût par inférence** (voir [05-unit-economics](../04-quantify-business-value/05-unit-economics.md)).

### Les 4 volets officiels

Contenu principal :

- **Executive Priority Alignment** :
  - Relier la dépense (cloud, SaaS, IA, licences, data center) aux initiatives stratégiques
  - Relier la modernisation interne (outils dev, CI/CD, observabilité) à la vitesse, la fiabilité et le TCO, y compris le **coût de ne pas moderniser**
  - Renforcer prévision et unit economics
  - Ancrer la responsabilité chez les propriétaires produit et ingénierie (**modèle fédéré, FinOps qui outille, ne fait pas la police**)
  - Vues lisibles par la direction sans connaître le FinOps
  - Créer une **« Value Pull »**
- **Multi-Year Investment Strategy** :
  - Intégrer le FinOps au budget, au P&L et au reporting (avec l'ITFM s'il existe)
  - Gouverner les **engagements pluriannuels** (remises cloud, SaaS, plateformes IA, renouvellement data center, licences) pour éviter chevauchements et fenêtres manquées
  - Analyses de coût sur le cycle de vie et projections **avant approbation**
  - Anticiper la croissance de la dépense IA quand les workloads passent du **PoC à la production**
- **Facilitate Product Prioritization Strategy** :
  - TCO et visibilité coût/usage au niveau du **portefeuille**
  - Arbitrages **coût / vitesse / qualité** comparables entre initiatives avec des critères constants
  - FinOps dans la conception, l'*intake* et l'architecture
  - Suivre les initiatives IA qui montent en charge, stagnent ou doivent être retirées
  - Éclairer le **build vs buy** sans sacrifier l'adéquation stratégique
- **Enable Strategic Decision Support** :
  - Définir le **modèle opérationnel** FinOps et ses intersections (ITFM, ITAM/SAM, ITSM…)
  - Choisir la position de rattachement et de sponsoring
  - Clarifier **droits de décision et garde-fous** (y compris si la gouvernance cloud convient à l'IA)
  - Formation par rôle et **langage commun (FOCUS, FinOps Framework)**
  - Soutenir **M&A**, réorganisations et changements de dirigeants (baselines de *run-rate*, exposition aux engagements, scénarios de prévision)

- Rattachement : la page note que les pratiques FinOps rattachées au **CTO ou au CIO** affichent des taux nettement plus élevés d'alignement stratégique complet. Le détail du rattachement est dans [02-team](02-team.md).
- FOCUS comme langage commun : voir [02-focus](../03-understand-usage-cost/02-focus.md).

### Le sponsor exécutif
- Le **sponsor exécutif** est le premier marqueur du **Crawl** : *« An executive sponsor is identified »*, avec une gouvernance encore légère et inégale selon les catégories de dépense.
- Rôle de la persona **Leadership** dans ESA :
  - **Sponsoriser** la pratique : fixer les façons de travailler, la gouvernance et les mesures qui relient la dépense à la stratégie ;
  - **Approuver les droits de décision et les garde-fous** (qui peut engager de la dépense, qui accepte un arbitrage) ;
  - prioriser les investissements avec des mesures de résultat, les **unit economics** et des scénarios de prévision ;
  - doter le FinOps du bon modèle opérationnel et des bons partenariats entre disciplines ;
  - garder des routines de décision constantes pendant les transformations, M&A et nouvelles dépenses (IA).
- Pourquoi c'est la **meilleure première étape** d'une pratique : sans sponsor, pas de droits de décision, pas de financement, pas d'accès aux routines de direction. C'est aussi le premier critère Crawl de [FinOps Practice Operations](02-team.md) (responsables identifiés, soutien virtuel).
- Réflexe d'examen : « l'organisation démarre de zéro » → **sponsor exécutif + petite équipe virtuelle transverse**, pas l'achat d'un outil.

### Droits de décision et garde-fous
- **Droits de décision** : qui décide, qui est consulté, qui peut engager de la dépense ou accepter un compromis coût/vitesse/qualité. Ils sont **approuvés par Leadership** et rendus opérationnels par le FinOps.
- **Garde-fous de dépense** : budgets, quotas, politiques de scaling (mis en œuvre par Engineering), seuils d'approbation des engagements. Le détail des mécanismes (guidelines, guardrails, automation) est dans [03-rules-and-money](03-rules-and-money.md).
- En **Crawl**, *« decision rights and spend guardrails are not consistently defined »* ; en **Run**, ils sont définis avec des **résultats mesurables**.
- KPI associé : **clarté des droits de décision**, mesurée par **moins d'escalades** et moins de décisions sans propriétaire clair.
- Lien avec le **modèle de décision** de Practice Operations : ESA fixe **qui a autorité** au niveau direction ; Practice Operations documente **comment** sont traitées les décisions urgentes ou transverses (prépaiement de réservations, dépassement de budget, anomalie).

### En Run : FinOps devient un input obligatoire
- Critère **Run** officiel : *« FinOps is a required input for strategic technology investments and executive-level tradeoffs »*.
- Concrètement en Run :
  - un modèle opérationnel établi, avec des intersections claires (ITFM, ITAM…) ;
  - les **Scopes** sont la lentille standard qui relie stratégie, financement, adoption et responsabilité ;
  - les analyses FinOps sont **intégrées aux routines de direction** (gouvernance de portefeuille, séquencement de la modernisation, engagements) ;
  - la direction compare coût, vitesse, qualité et risque entre initiatives ;
  - l'alignement **résiste aux réorganisations, aux M&A et aux changements de dirigeants**.
- Le contraire (Crawl) : FinOps **appelé tard**, quand la décision est presque prise ; il ne peut alors que constater.

### Maturité d'ESA

Critères officiels (paraphrase) :

- **Crawl** :
  - Sponsor exécutif identifié, gouvernance légère et inégale
  - Au moins **un Scope** (souvent public cloud) aux limites et priorités **informelles**
  - Lien dépense ↔ initiatives limité et ad hoc
  - Définitions partagées pour le public cloud seulement (FinOps, ITFM, Procurement, ITAM), autres catégories fragmentées
  - FinOps sollicité **tard**, droits de décision et garde-fous non définis de façon constante
- **Walk** :
  - Scopes **multi-catégories** explicitement alignés sur les priorités
  - **Cadence de gouvernance régulière** qui apporte l'aide à la décision plus tôt (investissement, architecture, placement des workloads)
  - Des **Scopes pilotes** créent la confiance et un **executive pull**
  - Définitions de coût et d'usage cohérentes, reliées aux processus finance et à l'ITFM
  - Unit economics et prévision améliorées et reliées aux signaux de demande
  - Ces signaux nourrissent la planification pluriannuelle des engagements
- **Run** :
  - Modèle opérationnel établi
  - Scopes = lentille standard
  - FinOps **input obligatoire** des investissements stratégiques, avec droits de décision, garde-fous et résultats mesurables
  - FinOps intégré aux routines de direction
  - Comparaison coût/vitesse/qualité/risque
  - Alignement qui tient pendant réorganisations, M&A et transitions

### Activités par persona pour ESA

| Persona | Activités clés |
|---|---|
| **FinOps Practitioner** | Définir des Scopes alignés sur les priorités ; vues coût/usage/allocation fiables ; construire les unit measures avec Leadership et Product ; comparaisons d'options, scénarios, synthèses de décision ; routines qui gardent tout le monde dans les garde-fous ; formation |
| **Engineering** | Posséder les inducteurs de coût de ses services ; tags et propriétaires ; unit measures dans la conception ; décrire les impacts performance/résilience/delivery ; mettre en œuvre budgets, quotas, scaling ; répondre aux anomalies |
| **Finance** | Aligner le reporting ITFM sur les vues FinOps ; scénarios, TCO, unit economics pour le financement ; règles de coûts partagés ; traduire les priorités en structures budgétaires |
| **Procurement** | Planifier renouvellements, engagements et calendrier de négociation à partir des prévisions ; évaluer flexibilité et risque des engagements ; suivre conditions et remises ; alimenter le build vs buy |
| **Product** | Relier plans produit et demande aux unit measures et au *cost to serve* ; arbitrer coût/vitesse/qualité ; définir des mesures de **valeur livrée** (pas de fonctionnalités livrées) ; participer aux revues avant engagement |
| **Leadership** | Sponsoriser ; approuver droits de décision et garde-fous ; prioriser avec unit economics et scénarios ; garantir modèle opérationnel et partenariats ; constance pendant M&A et IA |

- La persona **Product** fournit le dénominateur des unit economics (la demande, les unités de valeur) : voir [05-core-personas](../01-principes-scopes-personas/05-core-personas.md).

### KPIs d'ESA
La page ne donne **pas de formules** ; elle décrit des mesures, avec des cibles exprimées en « pourcentage défini ».

| Niveau | KPI | Mesure |
|---|---|---|
| Entreprise | *Decision cadence coverage* | Part des décisions technologiques majeures passées par une routine convenue |
| Entreprise | *Decision rights clarity* | Moins d'escalades, moins de décisions sans propriétaire |
| Entreprise | *Operating model and intersections* | Moins de reprises, transferts plus clairs |
| Entreprise | *Consistency of technology value reporting* | Mesures business stables (gabarits, échantillonnage) |
| Entreprise | *FinOps awareness* | Les personas partagent un langage (dont FOCUS) |
| Entreprise | *Engineering productivity per tech spend* | Ratio de valeur convenu (ex. production livrée par dollar) |
| Entreprise | *Change event readiness* | Baselines prêtes pour une M&A ou une transformation dans un délai convenu |
| Scope | *Priority Scope adoption* | Le Scope est utilisé dans les routines (journal de décisions) |
| Scope | *Decision readiness* | Part des décisions prioritaires avec comparaison d'options (coût, risque, délai, qualité, résultat) |
| Scope | *Unit economics decision use* | Les décisions citent des unit measures, pas seulement la dépense totale |
| Scope | *Guardrails and ownership* | Les décisions nomment garde-fous et propriétaires |
| Scope | *Action follow-through* | Part des actions réalisées à l'échéance (registre d'actions) |

**Exemple de calcul (illustratif)** : sur un trimestre, 24 décisions technologiques majeures ; 18 sont passées par la revue d'investissement mensuelle → *decision cadence coverage* = 18 / 24 = **75 %**. Sur 40 actions décidées, 30 réalisées à l'échéance → *action follow-through* = 30 / 40 = **75 %**. Sur 18 décisions revues, 12 citent un coût unitaire → *unit economics decision use* = 12 / 18 ≈ **67 %**.

### Entrées et sorties d'ESA (approfondissement)
- **Entrées** : stratégie et priorités business ; stratégie, portefeuille et feuille de route technologiques ; stratégie budgétaire et propriétaires ; modèles et hypothèses de prévision ; données de dépense et d'usage ; nouveaux inducteurs de coût (coût par token…) ; structure d'allocation et de centres de coût ; données d'engagements et de contrats ; droits de décision et garde-fous.
- **Sorties** : l'impact de la stratégie sur la pratique FinOps (oriente **Practice Operations**, **Governance, Policy & Risk** et la définition des Scopes) ; l'impact de la stratégie sur les résultats FinOps attendus (niveaux de visibilité, d'unit economics et d'optimisation dans chaque Scope).

## FinOps Assessment
- **En bref** : mesure répétable de la maturité, sur un **Target Group** et **peu de capabilities**, en commençant par l'**auto-évaluation de l'équipe FinOps** ; cycle **Define Assessment Goals → Set Assessment Baseline → Continuous Assessment** ; cadence annuelle (Crawl), semestrielle ou trimestrielle (Walk), trimestrielle (Run).
- **Fiche de référence** : [07-assessment](../02-phases-maturite/07-assessment.md) (définition et objectifs, cycle du guide, 5 lenses notées 0 à 4, cible fixée avant la notation, cadence, personas, KPIs, exemples chiffrés, écueils). Modèle Crawl/Walk/Run : [05-maturity-model](../02-phases-maturite/05-maturity-model.md).

## Ancienne capability : Onboarding Workloads
- **Statut** : capability **retirée** du Framework. Elle n'apparaît plus parmi les 8 capabilities du domaine et son ancienne page n'existe plus. Les articles Framework 2025 et 2026 n'annoncent aucune fusion ni aucun renommage.
- **Idée de l'ancienne capability** (domaine Manage en 2024) : un **processus formel et évolutif** pour amener de nouveaux workloads (migration, nouveau produit) sous la gouvernance FinOps :
  - estimation et budget **avant** la migration ;
  - politiques appliquées dès le départ (**tagging**) ;
  - suivi des phases de transition (**parallel runs** = double coût temporaire) ;
  - visibilité pour le showback et le chargeback.
- **Où la notion survit** : la page **Architecting & Workload Placement** (domaine Optimize) définit l'onboarding comme l'exécution de la décision de placement, cite les *parallel runs*, et le practitioner y apporte l'aide à la décision *« during design, intake, and onboarding »*. Voir [01-architecting-placement](../05-optimize-usage-cost/01-architecting-placement.md).
- **À l'examen** : si une question cite *Onboarding Workloads*, réponds sur le fond (estimer, taguer dès le départ, budgéter le double coût, rendre visible).

## Mise en pratique

### ESA : préparer une décision de direction (exemple chiffré)
Contexte (fictif) : un assistant IA interne passe du **PoC à la production**. Le PoC a traité 200 000 requêtes pour 3 000 € de dépense d'inférence.
1. **Unit economics** : coût par inférence = 3 000 / 200 000 = **0,015 €**.
2. **Demande** (fournie par Product) : 6 M de requêtes par mois prévues en production.
3. **Projection** : 6 000 000 × 0,015 = **90 000 €/mois**, soit ≈ 1,08 M€/an, hors coûts de plateforme et de support.
4. **Options comparées** (volet *Facilitate Product Prioritization Strategy*) :

| Option | Coût mensuel estimé | Vitesse | Qualité | Risque |
|---|---|---|---|---|
| A. Modèle actuel, paiement à l'usage | 90 k€ | Immédiate | Élevée | Exposition au volume |
| B. Modèle plus petit + cache des réponses fréquentes | 40 k€ | +6 semaines | Un peu moindre | Projet d'ingénierie |
| C. Engagement de capacité sur 1 an | 65 k€ | +2 semaines | Élevée | Risque contractuel si l'usage baisse |

5. **Synthèse de décision** : option, garde-fou (budget mensuel 70 k€, alerte à 80 %), propriétaire, date de revue ; c'est l'**option comparison** qui compte pour le KPI *Decision readiness*.
6. **Droits de décision** : l'engagement (option C) dépasse le seuil d'approbation → décision du sponsor avec Finance et Procurement (volet *Multi-Year Investment Strategy*).

Lecture maturité : si FinOps n'est appelé qu'après la signature du contrat, on est en **Crawl** ; si cette analyse est exigée avant tout passage en production, on approche du **Run**.

### Liens avec les autres capabilities

| Capability | Ce que la paire « Diriger » lui apporte ou en reçoit |
|---|---|
| FinOps Practice Operations | ESA oriente le modèle opérationnel ; l'Assessment mesure la maturité de l'équipe ([02-team](02-team.md)) |
| Governance, Policy & Risk | ESA fixe droits de décision et garde-fous de haut niveau ; la gouvernance les décline ([03-rules-and-money](03-rules-and-money.md)) |
| Unit Economics, Forecasting | Sources des mesures utilisées par la direction ([02-forecasting](../04-quantify-business-value/02-forecasting.md)) |
| KPIs & Benchmarking | KPIs revus pendant l'évaluation, benchmark State of FinOps |
| Intersecting Disciplines | ESA définit les intersections ITFM, ITAM, ITSM du modèle opérationnel ([04-tools-and-neighbors](04-tools-and-neighbors.md)) |

## Tableaux de comparaison / de décision

| Indice dans la question | Capability |
|---|---|
| Sponsor, droits de décision, arbitrage d'investissement, engagement pluriannuel, M&A | **Executive Strategy Alignment** |
| Coût par token, passage IA PoC → production, build vs buy au niveau portefeuille | **ESA** (volets Multi-Year / Product Prioritization) |
| Mesurer la maturité, Target Group, lenses, banque de questions, évaluateurs | **FinOps Assessment** |
| Structure d'équipe, culture, champions, modèle de décision opérationnel | FinOps Practice Operations ([02-team](02-team.md)) |
| Seuils de risque, guardrails, policy-as-code | Governance, Policy & Risk ([03-rules-and-money](03-rules-and-money.md)) |

| Situation | Meilleure réponse |
|---|---|
| Aucune pratique FinOps | Identifier un **sponsor exécutif**, former une petite équipe **virtuelle** transverse |
| FinOps consulté après la signature des gros contrats | Signe de **Crawl** ESA ; viser une cadence de gouvernance qui l'implique plus tôt (Walk) |
| Première évaluation de maturité | **Auto-évaluation** de l'équipe FinOps, quelques capabilities prioritaires |
| Score faible mais cible faible | Pas prioritaire : on traite les **plus grands écarts** à la cible |
| Résultats incomparables d'une évaluation à l'autre | Format constant, même Boundary et même Group (Walk/Run) |
| Fusion-acquisition annoncée | ESA : baselines de *run-rate*, exposition aux engagements, scénarios |

### Reconnaître le niveau de maturité dans un énoncé

| Phrase de l'énoncé | Capability | Niveau |
|---|---|---|
| « An executive sponsor has been identified » | ESA | Crawl |
| « FinOps is brought in late to decisions » | ESA | Crawl |
| « Pilot Scopes create executive pull » | ESA | Walk |
| « Regular governance cadence provides earlier decision support » | ESA | Walk |
| « FinOps is a required input for strategic investments » | ESA | Run |
| « Alignment holds through M&A and leadership changes » | ESA | Run |
| « Annual assessment of the core FinOps team » | Assessment | Crawl |
| « Designated assessor with a documented question bank » | Assessment | Walk |
| « BU assessed by dedicated FinOps Champions, central repository » | Assessment | Run |

### Cheat codes de la paire
- **« Sponsor d'abord, outil après »** : la première étape d'une pratique est un sponsor exécutif.
- **« Tard → cadence → obligatoire »** : place du FinOps dans les décisions, de Crawl à Run.
- **« Assessment : moi d'abord, peu de capabilities, puis les autres »**.
- **« 1 · 2-4 · 4 »** : évaluations par an en Crawl, Walk, Run.
- **« K-P-M-A-O, 0 à 4, 20 max, l'écart compte »** : lenses et priorisation.

## Pièges d'examen
- « La meilleure première étape est d'acheter un outil complet » → **faux** : sponsor exécutif et objectifs d'abord.
- « ESA est une capability historique du framework » → **faux** : elle est **nouvelle en 2026** ; une vieille question ne la citera pas.
- « En Crawl ESA, FinOps est un input obligatoire » → **faux** : c'est **Run** ; en Crawl, FinOps est sollicité **tard**.
- « Le FinOps fait la police des coûts auprès des équipes » → **faux** : modèle **fédéré**, FinOps *enables*, les propriétaires produit et ingénierie portent la responsabilité.
- « Il faut évaluer les 22 capabilities avec toute l'organisation dès la première fois » → **faux** : Target Group, sous-ensemble, auto-évaluation d'abord.
- « Il faut attendre d'être mature pour s'évaluer » → **faux** : l'évaluation se fait **à tout stade**, annuellement dès le Crawl.
- « Prioriser les capabilities qui ont le score le plus bas » → **faux** : on priorise l'**écart à la cible** fixée selon le besoin business.
- « Le but est d'atteindre Run partout » → **faux** : la cible dépend de la valeur ; Run n'est pas un objectif en soi.
- Confondre les lenses actuelles (Knowledge, Process, Metrics, Automation, **Outcomes**) et anciennes (**Adoption**).
- Confondre le cycle de la capability (**Goals → Baseline → Continuous**) avec les phases **Inform → Optimize → Operate** du cycle de vie.

## Questions flash
1. Quel principe FinOps la capability Executive Strategy Alignment met-elle en œuvre ?
<details><summary>Réponse</summary>

*Business value drives technology decisions*.
</details>

2. Quels sont les 4 volets d'ESA ?
<details><summary>Réponse</summary>

Executive Priority Alignment, Multi-Year Investment Strategy, Facilitate Product Prioritization Strategy, Enable Strategic Decision Support.
</details>

3. À quel public ESA s'adresse-t-elle en priorité ?
<details><summary>Réponse</summary>

Aux dirigeants un niveau sous le C-level (VP, SVP, EVP), et aux équipes FinOps qui travaillent avec eux.
</details>

4. Quel critère distingue le Crawl du Run en ESA sur le moment où FinOps intervient ?
<details><summary>Réponse</summary>

Crawl : FinOps est sollicité **tard**. Run : FinOps est un **input obligatoire** des investissements stratégiques et des arbitrages de direction.
</details>

5. Qui approuve les droits de décision et les garde-fous ?
<details><summary>Réponse</summary>

La persona **Leadership** (sponsor), qui précise qui peut engager de la dépense et accepter un arbitrage.
</details>

6. Quelles sont les 3 étapes du cycle de FinOps Assessment sur la page de la capability ?
<details><summary>Réponse</summary>

Define Assessment Goals → Set Assessment Baseline → Continuous Assessment.
</details>

7. Qui l'équipe FinOps doit-elle évaluer en premier ?
<details><summary>Réponse</summary>

**Elle-même** (auto-évaluation), sur un sous-ensemble de capabilities, avant d'élargir à d'autres Target Groups.
</details>

8. Cadence d'évaluation en Crawl, Walk et Run ?
<details><summary>Réponse</summary>

Annuelle ; semestrielle ou trimestrielle ; trimestrielle.
</details>

9. Score maximal d'une capability dans le guide d'évaluation, et comment prioriser ?
<details><summary>Réponse</summary>

**20 points** (5 lenses notées de 0 à 4) ; on priorise selon l'**écart entre score actuel et score cible**.
</details>

10. Qui mène les évaluations des BU en Run ?
<details><summary>Réponse</summary>

Des **FinOps Champions** dédiés, formés comme évaluateurs, avec un référentiel central des évaluations passées.
</details>

## Sources
Contenu FinOps Foundation sous licence CC BY 4.0, paraphrasé.
- https://www.finops.org/framework/domains/manage-finops-practice/ — définition du domaine, objectifs, principes, liste des 8 capabilities
- https://www.finops.org/framework/capabilities/executive-strategy-alignment/ — définition, public VP/SVP/EVP, 4 volets, « Value Pull », maturité, personas, KPIs, entrées/sorties, lien CTO/CIO
- https://www.finops.org/framework/capabilities/finops-assessment/ — Target Group, auto-évaluation, cycle Goals/Baseline/Continuous, maturité, personas, KPIs
- https://www.finops.org/wg/finops-assessment/ — guide : Define/Measure/Analyze/Act, 5 lenses notées 0 à 4, Target Score, cadence et déclencheurs
- https://www.finops.org/insights/2026-finops-framework/ — ESA nouvelle capability 2026 ; aucune capability retirée annoncée
- https://www.finops.org/framework/capabilities/architecting-workload-placement/ — onboarding comme exécution du placement, parallel runs
