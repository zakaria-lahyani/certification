# Domaine 4 : Manage the FinOps Practice
> FinOps Certified Practitioner · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [Diriger : Executive Strategy Alignment et FinOps Assessment](06-manage-finops-practice/01-lead.md) — sponsor, 4 volets d'ESA, droits de décision, FinOps input obligatoire ; Target Group, auto-évaluation, cycle, lenses et cadence
- [Équipe : Practice Operations et Education & Enablement](06-manage-finops-practice/02-team.md) — formes d'équipe, rattachement, étapes d'adoption, modèle de décision ; vocabulaire commun, champions, certifications par persona
- [Règles et argent : Governance, Policy & Risk et Invoicing & Chargeback](06-manage-finops-practice/03-rules-and-money.md) — guidelines/guardrails/automation, catégories et seuils de risque ; factures, estimations et true-up, showback vs chargeback, coûts partagés
- [Outils et voisins : Automation, Tools & Services et Intersecting Disciplines](06-manage-finops-practice/04-tools-and-neighbors.md) — build/buy/natif, critères, shift left ; coordination avec ITFM, ITAM, ITSM et les autres disciplines

## Ce qu'il faut maîtriser

**Le domaine** (gérer la pratique FinOps) : *« enables continuous improvement to change and align the entire organization »*. Il aligne personnes, processus et technologie pour que l'organisation adopte le FinOps et utilise la technologie de façon à créer de la valeur. On y construit et pilote l'équipe et la culture FinOps (**formation, outils, évaluations, gouvernance**) et on diffuse la responsabilité dans toute l'organisation, en particulier avec la **Finance** et les disciplines connexes.

**Objectifs officiels du domaine** :
- monter, gérer et faire évoluer une équipe FinOps adaptée à la maturité de l'usage technologique ;
- mettre en place processus, politiques et workflows pour que les personas intègrent les capabilities à leur travail quotidien ;
- définir des critères d'évaluation des capabilities et des jalons de maturité ;
- former les personas pour qu'elles collaborent ;
- identifier les besoins en outils et services.

**Principes soutenus** : *Teams need to collaborate* · *Everyone takes ownership for their technology usage* · *FinOps data should be accessible, timely, and accurate* · *FinOps should be enabled centrally*.

8 capabilities, à regrouper en **4 paires** pour les retenir :

| Paire | Capabilities |
|---|---|
| **Diriger** | Executive Strategy Alignment · FinOps Assessment |
| **Équipe** | FinOps Practice Operations · FinOps Education & Enablement |
| **Règles et argent** | Governance, Policy & Risk · Invoicing & Chargeback |
| **Outils et voisins** | Automation, Tools & Services · Intersecting Disciplines |

### Anciens noms → noms actuels (la banque de questions peut dater)

| Ancien nom | Nom actuel (framework 2026) | Statut |
|---|---|---|
| Domaine *Organizational Alignment* | Domaine **Manage the FinOps Practice** (renommé en 2024) | Confirmé |
| *Establishing FinOps Culture* | **FinOps Practice Operations** (fusion) | Confirmé (lien « former page ») |
| *Establishing a FinOps Decision & Accountability Structure* | **FinOps Practice Operations** (fusion) | Confirmé (lien « former page ») |
| *Chargeback & Finance Integration* | **Invoicing & Chargeback** | Confirmé (lien « former page ») |
| *Cloud Policy & Governance* (2024) → *Policy & Governance* (2025) | **Governance, Policy & Risk** (2026) | Confirmé |
| *FinOps Tools & Services* (2024–2025) | **Automation, Tools & Services** (2026) | Confirmé ; variante « FinOps Tooling & Services » (à vérifier) |
| *FinOps & Intersecting Frameworks* | **Intersecting Disciplines** | Confirmé (lien « former page ») |
| *Onboarding Workloads* (dans ce domaine en 2024) | Plus de page dédiée ; l'onboarding des workloads est traité dans **Architecting & Workload Placement** (domaine Optimize) | (à vérifier : date et forme exactes du retrait) |
| — | **Executive Strategy Alignment** : **nouvelle** capability en 2026 | Confirmé |

> Si une question cite un ancien nom, traduis-le avec ce tableau puis réponds sur le fond. Le fond (sponsor, culture, showback/chargeback, garde-fous) n'a pas changé.

### Executive Strategy Alignment (alignement sur la stratégie de la direction) · NOUVEAU 2026
- **Définition** : relier la dépense, l'usage et l'adoption technologiques à la **stratégie et aux priorités business**, pour aider la direction à comparer les options, arbitrer et gouverner l'investissement selon la valeur. Met en œuvre le principe *Business value drives technology decisions*.
- Va au-delà de l'éclairage des décisions : les traduire en **attentes, mesures et comportements alignés** dans toute l'organisation. Passe par les **Scopes** et les **unit economics**.
- Public visé : dirigeants **juste sous le C-level** (VP, SVP, EVP) et les équipes FinOps qui travaillent avec eux.
- **4 volets** : *Executive Priority Alignment* (relier la dépense aux résultats stratégiques, créer une « **Value Pull** ») · *Multi-Year Investment Strategy* (engagements longs cloud, SaaS, IA, data center, licences ; trajectoire de dépense IA) · *Facilitate Product Prioritization Strategy* (arbitrages coût/vitesse/qualité, passage IA PoC → production, build vs buy) · *Enable Strategic Decision Support* (modèle opérationnel, place du reporting FinOps, **droits de décision et garde-fous**, langage commun dont **FOCUS**, M&A, changements de direction).
- **Leadership** : **sponsor** de la capability, approuve droits de décision et garde-fous, priorise avec les unit economics.
- Maturité : **Crawl** = un sponsor exécutif existe, gouvernance légère et irrégulière, un premier Scope (souvent public cloud) aux limites informelles, FinOps sollicité **tard** · **Walk** = Scopes multi-catégories alignés sur les priorités, cadence de gouvernance régulière, les pilotes créent une **demande** (« executive pull ») · **Run** = FinOps est un **input obligatoire** des gros investissements et arbitrages, intégré aux routines de direction, l'alignement résiste aux réorganisations et M&A.
- KPIs : couverture des décisions par une cadence convenue, clarté des droits de décision (moins d'escalades), usage des unit metrics dans les décisions, % d'actions convenues réalisées à temps.

### FinOps Practice Operations (opérations de la pratique FinOps)
- **Définition** : l'ensemble des activités pour **construire et faire fonctionner** une pratique FinOps ; *« Driving a culture of accountability by running an effective FinOps team »*.
- **4 volets** : *Build a FinOps team* (positionner, staffer, financer, compétences) · *Manage the FinOps practice* (plan de mise en œuvre, maturation) · *Collaborate and make decisions* (relations, **modèle de décision**) · *Drive stakeholder adoption*.
- **Adoption en étapes** : Stage 1 *Plan for FinOps* → Stage 2 *Socialize FinOps* → Stage 3 *Prepare the organization* → ancrer la culture. Le cycle **recommence** avec de nouvelles équipes, technologies ou dirigeants.
- **Formes d'équipe** (« FinOps team » est un terme inclusif) : équipe centrale · équipe **entièrement virtuelle** (comité, souvent Finance + Engineering) · **hub-and-spoke** (équipe centrale + membres intégrés aux équipes d'ingénierie) · autre. Autres appellations : *Technology Business Office*, fonction logée dans Platform Engineering ou un **Cloud Center of Excellence** (CCoE, parfois appelé *Cloud Business Office*).
- **Rattachement** : au dirigeant *« responsible for making technology selections and use successful »* → souvent **CTO / CIO** (orientation transformation numérique), ou **CFO** (orientation contrôle financier). Relation forte avec tous les leaders de personas.
- **Modèle de décision** : documenter qui décide et qui conseille pour les décisions **urgentes ou transverses** (prépaiement de réservations, dépassement de budget, anomalies).
- Maturité : **Crawl** = responsables identifiés, plan de staffing initial, **soutien virtuel** plutôt que recrutements, KPIs génériques · **Walk** = équipe établie, stratégie FinOps explicite, planification transverse régulière mais peu fréquente (fréquente en Run), modèle de décision formel · **Run** = toute l'organisation a adopté le FinOps, financement **régulier**, **FinOps champions**, modèle de décision complet et documenté.
- KPIs : économies et coûts évités générés par l'équipe, notoriété de l'équipe et adoption de la culture, accès à tous les niveaux, **usage des dashboards** (usage faible → demander du feedback), modèle de décision défini.
- Inputs : sponsorship exécutif (Leadership), **RH** (fiches de poste, recrutement, compétences), Education & Enablement, Tools & Services.

### Governance, Policy & Risk (gouvernance, politiques et risques)
- **Définition** : établir et faire évoluer politiques, contrôles et mécanismes de gouvernance pour que l'usage technologique **s'aligne sur les objectifs business**, **respecte les exigences réglementaires** et **limite les risques** financiers et opérationnels. S'applique à **tous les Scopes** (cloud, SaaS, on-prem, IA/ML, hybride).

| Mécanisme | Nature | Quand l'utiliser |
|---|---|---|
| **Guidelines** | Recommandations (*advisory*), non obligatoires | Quand la bonne approche **dépend du contexte** |
| **Guardrails** | **Chemins obligatoires** : workflows d'approbation, contrôles d'accès, blocage automatique | Pour les décisions **à faible valeur** : *« reduce the need for human judgment »* |
| **Automation** | **Policy-as-code**, gestion de configuration, plateformes qui détectent, alertent, corrigent, rapportent | Sa part doit **croître avec la maturité** |

- **3 volets** : *Establish Technology Policy* (services préférés, requis ou interdits ; cycle de vie et rétention des données ; modernisation et décommissionnement ; garde-fous sur les engagements) · *Establish Technology Governance* (outils, responsabilités, **escalade**, cadences et reporting) · *Identify and Manage Technology Risk* (risques documentés avec propriétaire, **seuils** fixés avec Finance et Leadership, surveillance continue).
- Catégories de risque : financier, prévision, contrôle, conformité, contractuel/fournisseur, alignement business, opérationnel, sécurité, culturel, réputation, transparence des décisions.
- **Shift left** : Product applique les politiques dès la planification et la conception.
- Maturité : **Crawl** = politiques documentées mais **réactives et manuelles**, centrées sur les dépassements de coûts, conformité vérifiée à la main en revue de conception · **Walk** = politiques standardisées entre catégories, revues régulières, formation aux politiques dans l'onboarding, contrôle encore manuel (checklist) · **Run** = gouvernance intégrée à la stratégie et aux **registres de risques** de l'entreprise, monitoring automatisé avec analyse de tendance, politique appliquée **dans les outils de build et de déploiement**, exceptions réinjectées dans le cycle suivant.
- KPIs : *Policy Adherence Rate*, *Guardrail Effectiveness*, *Governance Automation Coverage*, *Violations Prevented*, *Time to Policy Response*, *Breach Rate*, *False Positive Rate*, *Risk Register Currency*…

### FinOps Education & Enablement (formation et accompagnement)
- **Définition** : formation, développement des compétences et activités pratiques qui permettent aux équipes **de toute l'organisation** d'adopter et de mener la pratique FinOps ; crée un **vocabulaire commun** et soutient la culture de responsabilité.
- **2 volets** : *Ensure organizational alignment* (besoins par persona et par équipe, coordination avec les **RH**, fiches de poste) · *Enable training programs* (programmes internes et externes).
- **Entrées / sorties officielles** : formations ciblées, données **RH** sur les besoins et les certifications → **dépôt de connaissances partagé**, stratégie de communication, forums d'apprentissage réguliers, **canal central** pour les questions et le feedback des personas.
- Moyens : sessions *brown-bag / lunch-and-learn*, base de connaissances centrale (docs, terminologie), stratégie de communication des succès, forum de questions et de feedback, certifications.
- Certifications recommandées par persona : **FinOps Practitioner** (ou équivalent) pour Finance, Product, Procurement, Leadership ; **FinOps Engineer** pour Engineering.
- Maturité : **Crawl** = formation dans chaque équipe selon ses besoins, bases seulement, vocabulaire mal compris entre silos, formation suivie par ceux qui en voient le besoin · **Walk** = formation proposée **proactivement** aux parties prenantes clés, sujets élargis (prévision, coûts partagés, budget, impact environnemental), **programme de champions**, référentiel de terminologie · **Run** = formation **requise pour toutes les personas**, FinOps intégré aux **fiches de poste et à l'onboarding**, référentiel utilisé par tous.
- KPIs : % de personas formées ou certifiées vs cible, nombre de formations proposées, taux de participation (invités vs présents : monte puis se stabilise), ratio de consultation du wiki.

### Invoicing & Chargeback (facturation et refacturation)
- **Définition** : construire le reporting, les **workflows de rapprochement des factures** des fournisseurs et les **modèles de chargeback**, en collaboration directe avec la **Finance** (avec l'avis de Product et Engineering), pour aligner données de coût et exigences **budgétaires et comptables**.
- **2 volets officiels** : **Manage invoicing financial interactions** (bons de commande (PO), formats de facture des fournisseurs, procédures et politique de rapprochement) · **Manage chargeback financial interactions** (coordination finance et comptabilité, rapports aux propriétaires de budget, **clôture comptable**, corrections dans les systèmes comptables).
- **Sorties officielles** : écritures passées dans les systèmes financiers, source de vérité centrale, **fichier de chargeback dans la devise prédéterminée, aligné sur le grand livre (GL)**, documentation de clôture et de traitement des factures. Entrées : standards de tagging, données d'allocation et modèle de coûts partagés, politiques financières, hiérarchie des cost centers, **conditions de paiement** du fournisseur, exigences du GL.
- Difficultés : factures reçues **3 à 12 jours** après la fin du mois alors que l'usage arrive en continu → **estimations** puis écritures de **true-up** ; factures **agrégées** (niveau sous-compte) ; remises d'engagement parfois **absentes de la facture** ; nombreuses factures (prépaiements, usage, marketplace, avoirs).
- **Showback vs chargeback** : la différence est la **formalité**. Showback = rendre visible la consommation, **hors système financier** ; chargeback = imputation formelle aux budgets/P&L dans le système financier. *« Showback is always required »* ; le chargeback **dépend de la politique comptable** ; *« Neither type… more mature than the other »*.
- **Coûts partagés** (support entreprise, remises d'engagement) : gardés au central ou répartis selon la consommation, décidé **conjointement par FinOps et Finance** (règles définies dans Allocation).
- Inputs Finance : politiques (seuils d'approbation, amortissement et dépréciation, capitalisation), hiérarchie des centres de coût, exigences du **grand livre** (plan de comptes, codes BU).
- Maturité : **Crawl** = chargeback sur **estimations** avec écart important, pas de true-up, **tableurs et écritures manuelles**, coûts partagés gardés au central, paiement et chargeback à des **jours ou semaines** d'écart · **Walk** = outillage central mais fichier retouché à la main, stratégie initiale sur les coûts partagés, majorité des engagements répartis à la consommation, **conversion de devises** ajoutée au processus mensuel · **Run** = chaque équipe voit coûts directs + part de coûts partagés **à la consommation réelle**, chargeback intégré **automatiquement** aux outils financiers, rapprochement et chargeback **simultanés**, Finance **autonome**, conversion de devises automatisée et **distincte** (pour isoler l'effet change de l'effet usage).
- KPIs : *Chargeback Processing Time*, % de factures payées à temps, *General Ledger Recharge Rate* (dépense passée en écriture au GL / dépense totale du mois), % d'exactitude, % d'écart estimations vs réel.

### FinOps Assessment (évaluation de la maturité)
- **Définition** : analyse **répétable, mesurable et réfléchie** de la maturité d'une pratique FinOps, dans le contexte du framework, pour identifier forces et axes d'amélioration.
- **Target Group** : sous-ensemble représentatif de personas. Plus efficace sur **un sous-ensemble de capabilities et un petit groupe**. L'équipe FinOps **s'auto-évalue d'abord** avant d'aller vers d'autres groupes.
- Cycle : **Define Assessment Goals → Set Assessment Baseline → Continuous Assessment**.
- Outils : *FinOps Assessment Guide and Tool* ; benchmark avec les données *State of FinOps* (data.finops.org) ; KPIs dans la *FinOps KPI Library*.
- Maturité : **Crawl** = évaluation **annuelle** de l'équipe FinOps centrale, documentée librement · **Walk** = **semestrielle ou trimestrielle**, format constant, un évaluateur désigné avec **banque de questions**, BU évaluées sans cadence régulière · **Run** = **trimestrielle**, plusieurs évaluateurs formés (y compris chez les champions), référentiel central des évaluations passées, BU évaluées régulièrement par leurs **FinOps Champions**.
- KPIs : nombre d'évaluations par an, % de BU évaluées, % du framework évalué, nombre de personnes formées à l'évaluation.

### Automation, Tools & Services (automatisation, outils et services)
- **Définition** : définir critères et méthodes pour **évaluer et intégrer** outils logiciels, automatisations et services professionnels, alignés sur les capabilities et opérationnalisés dans les Scopes.
- Définitions : **FinOps Tool** = logiciel qui active une ou plusieurs capabilities · **FinOps Automation Solution** = scripts, workflows, API pour automatiser des activités répétables · **FinOps Professional Service** = prestation tierce livrant des résultats FinOps · **Shift-Left FinOps** = l'outil montre un signal de coût ou **bloque une action avant** que le coût soit engagé.
- **3 volets** : *Develop a Strategy* (inventaire, **cartographie outils ↔ capabilities** pour trouver les manques, cas d'usage build / buy / automate) · *Evaluation and Selection* (critères, comparer **natif fournisseur vs tiers commercial vs interne**) · *Implement and Operationalize* (onboarding des personas, formation, mesure de l'adoption, **garder le savoir** des prestataires).
- **Critères** : *functionality, integration complexity, cost, scalability, sustainability*, alignement sur les capabilities, **interopérabilité et standards ouverts** (ex. FOCUS). **Lock-in** : Procurement négocie des clauses de **sortie** et d'accès aux données.
- Référence : le *FinOps Landscape* (finops.org/landscape) pour les options fournisseurs.
- Maturité : **Crawl** = décisions réactives, pas d'analyse build/buy, **script manuel** qui repère le gaspillage après coup · **Walk** = analyse build/buy et ROI de base pour les gros investissements, check **planifié** (ex. chaque nuit) hors CI/CD · **Run** = analyse détaillée et **justification documentée**, ROI réel comparé au projeté, évaluation continue face au marché, **contrôle en temps réel** (throttling, arrêts planifiés).
- KPIs : coût inactif évité, dépense évitée ou redirigée, *time to value*, taux d'adoption par persona, satisfaction/NPS, % d'activités manuelles automatisées.

### Intersecting Disciplines (disciplines connexes)
- **Définition** : coordonner les activités FinOps avec les **disciplines interconnectées** (ITAM, ITFM, Sustainability, Security…), autrement dit avec les **Allied Personas**.
- Disciplines listées : **ITFM** (catégorisation des coûts IT) · **ITAM/SAM** (valeur et risque contractuels des actifs) · **ITSM** (delivery de services) · **IT Security** · **Enterprise Architecture** · **Platform Engineering** · **DevOps/SRE** · **Portfolio Management**. Sustainability est citée dans la définition (et dispose de sa propre capability dans Optimize).
- **2 volets officiels** : **Collaborate with appropriate Allied Personas** (objectifs partagés, rôles définis, résultats confirmés avec la direction) · **Information and Data Coordination** (données, **terminologie commune comme FOCUS**, métadonnées, accès, formats, fréquence de rafraîchissement, circuits de décision).
- **Entrées échangées** : FinOps apporte consommation, plans d'engagements, grilles tarifaires, budgets, standards de tagging · les allied apportent contrats et droits (*entitlements*), inventaires d'actifs et d'audit, données de services et de portefeuille · la Finance apporte **plan de comptes**, modèle d'allocation, grand livre, immobilisations · l'organisation apporte structure, données RH (ETP), benchmarks.
- Repères ITFM (terminologie) : **TBM** (*Technology Business Management*) = modèle d'ITFM avec une **taxonomie standard** des coûts IT (*towers*, *cost pools*) ; **CMDB** = référentiel central des éléments de l'environnement IT, utile pour enrichir l'allocation.
- Le framework **ne définit pas** comment exécuter ces disciplines et **n'incite pas** à les adopter : il outille la coordination **là où elles existent déjà**.
- Maturité : **Crawl** = lignes de reporting séparées, coordination au besoin, propriétaire des renouvellements/sorties **indéfini jusqu'à l'échéance** · **Walk** = structure de reporting partagée, vue commune usage/coût/prévision/chargeback, responsabilités renouvellement/sortie/consommation attribuées **à la signature** · **Run** = équipes intégrées, **source de données commune** pour TCO et ROI, renouvellements suivis en continu, renégociation avant l'anniversaire du contrat.
- KPIs : reporting cohérent (mêmes sources), consultation avant changement de politique ou d'outil, conformité et optimisation des licences, conformité du tagging.

### Ancien : Onboarding Workloads (au cas où la question le cite)
- Idée : un **processus formel et évolutif** pour amener de nouveaux workloads (migration, nouveau produit) sous la gouvernance FinOps : estimation et budget avant migration, respect des politiques (**tagging** dès le départ), suivi des phases de transition (**parallel runs** = double coût temporaire), visibilité pour le chargeback.
- Aujourd'hui dans **Architecting & Workload Placement** (Optimize) : FinOps apporte l'aide à la décision *« during design, intake, and onboarding »*.

### Concepts transverses : réflexes de scénario
> Les tableaux ci-dessous synthétisent le framework. Les lignes marquées « pratique courante » viennent de l'usage terrain (livre *Cloud FinOps*), pas d'une page officielle.

**« Quelle est la meilleure première étape ? »**

| Situation | Réponse type | Pourquoi |
|---|---|---|
| L'organisation démarre de zéro | **Obtenir un sponsor exécutif** + nommer un responsable, petite équipe **virtuelle** | Crawl d'ESA et de Practice Operations |
| Pas de visibilité sur les coûts | **Inform d'abord** : allocation, tagging, **showback** | On ne peut pas optimiser ce qu'on ne voit pas |
| Les ingénieurs ignorent les rapports | Former, simplifier, **demander du feedback**, relier aux unit metrics | KPI usage des dashboards |
| Choix d'un outil | **Cartographier** besoins ↔ capabilities, puis analyse build / buy / natif | Automation, Tools & Services |
| Première évaluation de maturité | L'équipe FinOps **s'auto-évalue** sur quelques capabilities prioritaires | FinOps Assessment |
| Finance veut refacturer | Vérifier la **politique comptable** ; le showback reste requis ; règles de coûts partagés FinOps + Finance | Invoicing & Chargeback |
| Nouvelle politique | Commencer par une **guideline**, passer à **guardrail/automation** pour les cas répétitifs à faible valeur | Governance, Policy & Risk |

**Équipe centrale vs champions intégrés vs virtuel**

| Modèle | Atouts | Limites | Typique de |
|---|---|---|---|
| **Virtuel** (comité Finance + Engineering) | Démarrage rapide, peu coûteux | Temps partiel, faible capacité | **Crawl** |
| **Central** | Expertise, cohérence, outillage commun | Risque de « police des coûts » éloignée des équipes | Walk |
| **Hub-and-spoke / champions** | Central = enablement, champions = relais dans les équipes | Demande un programme de champions | **Run** |

**Build vs buy vs natif**

| Option | Quand | Attention |
|---|---|---|
| **Natif** (outils du fournisseur) | Mono-fournisseur, démarrage, coût nul | Vue limitée en multi-cloud / SaaS |
| **Buy** (tiers commercial) | Multi-fournisseurs, besoin rapide, fonctions avancées | Coût, **lock-in** → clauses de sortie, standards ouverts |
| **Build** (interne) | Besoin très spécifique, compétences data internes | Coût de maintenance, *time to value* |
| Dans tous les cas | Décision **documentée**, ROI projeté puis réel | — |

**Policy : guardrail vs gate** (pratique courante) — préférer des garde-fous et de l'automatisation qui **ne freinent pas l'innovation** (tagging appliqué au déploiement, alertes, arrêts planifiés) plutôt que des approbations manuelles systématiques. Les blocages durs sont réservés aux risques majeurs ou aux décisions à faible valeur.

**Showback puis chargeback** — le showback est **toujours** là (et nécessite une allocation fiable) ; le chargeback vient **ensuite seulement si** la politique comptable l'exige. Ce n'est **pas** un niveau de maturité supérieur.

**Motiver les ingénieurs** (pratique courante) : responsabilité via showback par équipe, **unit metrics** plutôt que dépense brute, reconnaissance des gains, gamification (classements, *FinOps days*), champions, intégrer le coût dans les rituels existants (sprint review). Éviter le blâme : le FinOps maximise la **valeur**, il ne coupe pas tout.

**Cadence (operating rhythm)** : revue mensuelle des coûts avec les propriétaires de budget, alignée sur la **clôture financière** · revues régulières des politiques (Walk) · évaluation de maturité annuelle → trimestrielle · routines de direction où FinOps est un input (ESA Run).

**Ressources FinOps Foundation utiles** : **FOCUS** (format ouvert des données de facturation, langage commun cité dans ESA) · *FinOps Landscape* · *State of FinOps* · *FinOps KPI Library* · *Assessment Guide and Tool* · certifications (Practitioner, Engineer…) · FinOps X (conférence annuelle, peu probable à l'examen).

### Personas : qui fait quoi (vue transverse)

| Persona | Rôle typique dans ce domaine |
|---|---|
| **FinOps Practitioner** | Pilote la pratique, définit les politiques, mène les évaluations et les choix d'outils, forme, route et valide les factures |
| **Leadership** | **Sponsor**, fixe objectifs et droits de décision, finance l'équipe, arbitre en dernier ressort |
| **Finance** | Rapprochement des factures, écritures de chargeback et true-up, politique comptable, TCO/ROI |
| **Engineering** | Applique tagging et garde-fous, valide ses coûts alloués, construit les intégrations |
| **Product** | Shift left des politiques, unit economics, revue mensuelle des coûts |
| **Procurement** | PO, conditions contractuelles, clauses de sortie, timing des renouvellements |
| **Allied Personas** | ITAM, ITFM, ITSM, Security, Sustainability : partagent contexte et données |

## Mind map
```mermaid
mindmap
  root((Manage the FinOps Practice))
    Lead
      Executive Strategy Alignment
        Executive sponsor
        Decision rights guardrails
        FinOps required input
      FinOps Assessment
        Self assess first
        Goals baseline continuous
        Annual to quarterly
    Team
      Practice Operations
        Virtual central hub spoke
        Report to CTO CIO CFO
        Decision model
      Education and Enablement
        Shared vocabulary
        Champions program
        Required for all personas
    Rules and Money
      Governance Policy and Risk
        Guidelines guardrails automation
        Risk thresholds
      Invoicing and Chargeback
        Invoice 3 to 12 days
        Estimates then true up
        Showback always required
    Tools and Neighbors
      Automation Tools and Services
        Build buy native
        Shift left
      Intersecting Disciplines
        Coordinate not prescribe
        ITAM ITSM ITFM
```

## Cheat codes
- **« 4 paires : Diriger · Équipe · Règles et argent · Outils et voisins »** → les 8 capabilities du domaine.
- **« 4-5-5-8 = 22 »** → nombre de capabilities par domaine (Understand · Quantify · Optimize · Manage).
- **« Sponsor d'abord, outil après »** → la meilleure première étape d'une pratique, c'est un sponsor exécutif et une petite équipe virtuelle, pas l'achat d'un outil.
- **« Virtuel → Central → Hub-and-spoke »** → progression typique de l'équipe (Crawl → Run, avec champions).
- **« Rattaché à qui rend la techno utile »** → CTO/CIO (transformation) ou CFO (contrôle financier).
- **« Plan, Socialize, Prepare »** → les 3 étapes d'adoption avant d'ancrer la culture.
- **« Guide, Garde-fou, Code »** → guidelines (conseil, selon le contexte) → guardrails (obligatoire, faible valeur) → automation (codé, croît avec la maturité).
- **« Show toujours, Charge si la compta le veut »** → showback requis, chargeback optionnel, aucun plus mature.
- **« Facture en retard → estimer puis true-up »** → la facture arrive 3 à 12 jours après la fin du mois.
- **« Coûts partagés = FinOps + Finance ensemble »** → central ou à la consommation, décidé conjointement.
- **« Assessment : moi d'abord, peu de capabilities, puis les autres »** → auto-évaluation, Target Group, Goals → Baseline → Continu.
- **« 1-2-4 »** → évaluation 1 fois/an (Crawl), 2 à 4 fois (Walk), 4 fois (Run).
- **« Run = requis pour tous »** → formation requise pour toutes les personas ; FinOps input obligatoire des investissements.
- **« FFIC-SS »** → critères outils : Functionality, Fit (integration), Investment (cost), Capacity (scalability), Sustainability, Standards ouverts.
- **« Intersecting = coordonner, pas commander »** → on travaille avec ITAM, ITSM, ITFM là où ils existent.
- Si la question dit **« build or buy d'un outil FinOps »** → **Automation, Tools & Services**.
- Si la question dit **« rapprochement facture, GL, clôture »** → **Invoicing & Chargeback**.
- Si la question dit **« sponsor, droits de décision, arbitrage d'investissement »** → **Executive Strategy Alignment**.
- Si la question dit **« culture, structure d'équipe, champions »** → **FinOps Practice Operations**.
- Si la question dit **« TBM, towers, cost pools »** → **ITFM** (allied), coordonnée via **Intersecting Disciplines**.

## Pièges d'examen
- « Il faut une grande équipe FinOps centrale dès le départ » → **faux** : en Crawl, soutien **virtuel** ; plusieurs formes d'équipe sont valides.
- « Commencer par acheter l'outil FinOps le plus complet » → **faux** : sponsor, objectifs et cartographie des besoins d'abord ; l'outil sert les capabilities.
- « Le chargeback est l'étape de maturité après le showback » → **faux** : aucun des deux n'est plus mature ; le showback est toujours requis.
- « L'équipe FinOps est responsable de réduire la dépense de chaque équipe » → **faux** : FinOps est *enabled centrally*, mais **chaque équipe possède son usage**.
- « Évaluer toutes les capabilities, chaque mois, avec toute l'organisation » → **faux** : Target Group, sous-ensemble de capabilities, fréquence adaptée (annuelle en Crawl).
- « Le FinOps doit imposer ses processus à ITAM, ITSM… » ou « adopter ITAM s'il n'existe pas » → **faux** : coordonner là où la discipline existe.
- « Toujours construire son propre outil » (ou « toujours acheter ») → **faux** : décision build/buy/natif **documentée** selon des critères.
- « Attendre la facture définitive pour faire le chargeback » → pas forcément : estimations puis **true-up** une fois les données finales.
- « La formation FinOps concerne seulement l'équipe FinOps » → **faux** : en Run, elle est requise pour **toutes les personas**, avec les RH.
- « Tout doit être un guardrail bloquant » → **faux** : guidelines quand le contexte varie ; guardrails pour les décisions à faible valeur ; trop de blocages freinent l'innovation.
- « Les coûts partagés sont toujours gardés au central » → c'est un signe de **Crawl** ; la répartition est décidée **FinOps + Finance**.
- Ancien nom dans la question (*Establishing FinOps Culture*, *Chargeback & Finance Integration*…) → traduis avec le tableau, ne te laisse pas dérouter.

## Exercice pratique
**Durée : 45 min.** Écris tes réponses avant d'ouvrir le corrigé.

**Partie A (30 min) : concevoir une pratique FinOps.** *Velora Group* (fictive) : 2 000 salariés, distribution B2B, 3 BU. Dépense technologique annuelle : 18 M€ (Azure 9 M€, AWS 2 M€ issus d'un rachat, SaaS 4 M€, Databricks 3 M€). Aucune pratique FinOps, tagging à 35 %, factures payées par la comptabilité sans analyse, la DSI découvre les dépassements à la clôture. Le CFO se plaint ; le CIO veut « un outil ».

Propose :
1. la structure d'équipe et le sponsor ;
2. la cadence (operating rhythm) ;
3. les 3 premières politiques (en précisant guideline, guardrail ou automation) ;
4. le plan de formation ;
5. 5 KPIs ;
6. la roadmap sur 6 mois ;
7. ta position sur la demande d'outil du CIO.

**Partie B (15 min) : litige de chargeback.** Au mois 9, Velora a basculé en chargeback (politique comptable du groupe). La BU « Logistique » conteste sa facture interne de 210 k€ : elle reçoit 30 % du support entreprise Azure et des économies de réservations qu'elle « n'a pas demandées », et son montant de juillet a changé après coup (+18 k€). Le directeur de la BU escalade au CFO. Que fais-tu ?

<details><summary>Corrigé type</summary>

**A1. Équipe et sponsor**
- **Sponsor exécutif** : le **CIO** (qui possède les choix technologiques), avec le **CFO** comme co-parrain côté finance. Leur rôle : fixer les objectifs, approuver les **droits de décision** et les garde-fous, financer.
- Mois 1–6 : un **FinOps lead** à temps plein + **comité virtuel** (1 contrôleur de gestion, 1 architecte cloud, 1 acheteur, 1 représentant par BU). Pas de grosse équipe : on est en **Crawl**.
- Cible 12–18 mois : **hub-and-spoke**, avec 1 **FinOps champion** par BU et par équipe plateforme (dont Databricks).
- Rattachement au CIO, avec une ligne directe vers le CFO. Modèle de décision documenté : qui décide d'un engagement (réservation), d'un dépassement de budget, d'une anomalie.

**A2. Cadence**
- Hebdomadaire : revue des anomalies par le comité.
- Mensuelle : revue des coûts par BU, alignée sur la **clôture financière** (showback, écarts au budget, actions).
- Trimestrielle : revue avec la direction (sponsor) : KPIs, engagements, roadmap.
- Annuelle : **FinOps Assessment** (Crawl), en commençant par l'auto-évaluation de l'équipe.

**A3. Trois premières politiques**
1. **Tagging obligatoire** (`bu`, `cost-center`, `env`, `owner`) : **guideline** au mois 1, puis **guardrail** (Azure Policy « deny » sur les nouvelles ressources) au mois 4, une fois les équipes formées.
2. **Arrêt hors heures des environnements dev/test** : guideline, puis **automation** (planification).
3. **Achats d'engagements et nouveaux SaaS** : **guardrail** sous forme de workflow d'approbation FinOps + Procurement + Finance au-delà d'un seuil.

**A4. Formation**
- Mois 1 : kick-off des dirigeants et des BU (pourquoi, principes, vocabulaire commun).
- Mois 2–3 : *lunch-and-learn* par persona ; **FinOps Practitioner** pour le lead, les contrôleurs et les acheteurs ; **FinOps Engineer** pour les architectes et la plateforme.
- Mois 4+ : wiki central (glossaire, FOCUS, procédure de tagging) et lancement du programme de champions. Avec les RH : module FinOps dans l'onboarding des ingénieurs (cible Run).

**A5. KPIs**
- % de dépense allouée (taggée), cible 35 % → 80 %.
- % d'écart entre prévision et réel par BU.
- Économies et coûts évités générés.
- Usage des dashboards (utilisateurs actifs par mois).
- % de personas clés formées vs cible.
- Bonus : *Policy Adherence Rate*.

**A6. Roadmap 6 mois**

| Mois | Livrables |
|---|---|
| 1 | Sponsor et charte, comité virtuel, objectifs, auto-évaluation baseline, inventaire des factures et des contrats |
| 2 | Export des données de facturation (FOCUS si disponible), dictionnaire de tags, premier **showback** mensuel natif |
| 3 | Rapprochement mensuel des factures avec la Finance, règles de coûts partagés **FinOps + Finance**, formations |
| 4 | Guardrail tagging, automatisation des arrêts dev/test, premières recommandations de rightsizing |
| 5 | Analyse **build / buy / natif** (cartographie besoins ↔ capabilities, multi-cloud + SaaS + Databricks) et ROI projeté |
| 6 | Revue avec le sponsor, KPIs vs baseline, décision outil, plan des champions, décision chargeback selon la politique comptable |

**A7. Demande d'outil du CIO**
- Pas d'achat au jour 1. On commence par les outils **natifs** pour obtenir de la visibilité rapide.
- Au mois 5, on mène une analyse **documentée** : fonctionnalités, intégration, coût, scalabilité, sustainability, standards ouverts et clauses de sortie.
- Le multi-cloud plus SaaS plaide probablement pour un outil **tiers**, mais c'est l'analyse qui tranche (Automation, Tools & Services).

**B. Litige de chargeback**
1. **Écouter et isoler les causes**. Il y en a trois :
   - (a) la répartition des **coûts partagés** (support) ;
   - (b) les **remises d'engagement** redistribuées ;
   - (c) le **true-up** de juillet.
2. **(a) et (b)** :
   - Les règles de répartition ont été décidées **conjointement par FinOps et Finance** et doivent être **documentées et publiées**. On montre à la BU sa clé de répartition (consommation réelle) et le détail ligne à ligne.
   - Recevoir sa part des remises à la consommation est **à son avantage** : elle paie le taux effectif réellement obtenu.
   - Si la clé est jugée injuste, on la révise **via le modèle de décision**, pour toutes les BU et pour le prochain cycle, sans exception ad hoc.
3. **(c)** : expliquer le processus. La facture arrive 3 à 12 jours après la fin du mois, on impute donc une **estimation** puis on passe une écriture de **true-up**. Action : réduire l'écart (KPI *% Variance estimates vs actuals*) et annoncer les true-ups à l'avance.
4. **Escalade** : le CFO et le sponsor tranchent selon les droits de décision existants ; FinOps facilite sans arbitrer seul.
5. **Prévenir la suite** : FAQ de chargeback, showback détaillé **avant** la clôture, objectif « Finance autonome pour répondre » (Run).

Mauvaises réponses : annuler la charge pour la BU, garder tout au central « pour la paix », laisser chaque BU choisir sa clé, ou arrêter le showback.
</details>

## Questions d'entraînement

**Q1.** *[Executive Strategy Alignment / Practice Operations]* A 3,000-employee company with no FinOps practice wants to start one. What is the BEST first step?
- A. Purchase a third-party FinOps platform to gain immediate visibility
- B. Identify an executive sponsor and form a small cross-functional team
- C. Implement chargeback to all business units next month
- D. Hire a 10-person central FinOps team before defining goals

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : en Crawl, un **sponsor exécutif** est identifié et l'équipe s'appuie sur un **soutien virtuel** transverse.
- **A** : l'outil vient après les objectifs et une analyse build/buy.
- **C** : le chargeback dépend de la politique comptable et suppose une allocation fiable ; il n'est pas la première étape.
- **D** : en Crawl, on évite les recrutements massifs avant d'avoir une stratégie.
</details>

**Q2.** *[FinOps Practice Operations]* An organization wants a central group that sets standards and provides tooling, plus FinOps-skilled people working inside each engineering team. Which model is this?
- A. Fully virtual committee
- B. Hub-and-spoke
- C. Decentralized with no central team
- D. Outsourced professional service

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : le **hub-and-spoke** associe une équipe centrale et des membres intégrés aux équipes d'ingénierie.
- **A** : un comité virtuel n'a pas d'équipe centrale dédiée.
- **C** : contredit le principe *FinOps should be enabled centrally*.
- **D** : un service professionnel peut aider, mais ce n'est pas un modèle d'équipe.
</details>

**Q3.** *[Invoicing & Chargeback]* Which statement about showback and chargeback is aligned with the FinOps Framework?
- A. Chargeback is a more mature practice than showback
- B. Showback is optional once chargeback is implemented
- C. Showback is always required; chargeback depends on organizational accounting policies
- D. Chargeback must be implemented before reaching Walk maturity

<details><summary>Réponse</summary>

**C.**
- **Pourquoi C** : c'est la formulation officielle.
- **A** : le framework dit explicitement qu'aucun des deux n'est plus mature.
- **B** : le showback est requis dans **toute** pratique.
- **D** : aucun lien de ce type avec la maturité.
</details>

**Q4.** *[Invoicing & Chargeback]* Finance must close the books on business day 3, but the cloud provider invoice typically arrives 3 to 12 days after month end. What should the FinOps team recommend?
- A. Delay the financial close until the invoice arrives
- B. Book estimated costs, then post true-up entries when final billing data is available
- C. Skip chargeback for that month
- D. Charge every team an equal share of last month's invoice

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : **estimations puis true-up**, c'est le mécanisme décrit par le framework.
- **A** : retarder la clôture n'est pas acceptable pour la Finance.
- **C** : sauter le mois casse la responsabilisation.
- **D** : une part égale ignore la consommation réelle.
</details>

**Q5.** *[Governance, Policy & Risk]* Development teams work in very different contexts, and the right way to size non-production environments varies by team. Which governance mechanism fits BEST?
- A. Guideline
- B. Guardrail with automated blocking
- C. Mandatory executive approval for every deployment
- D. No policy at all

<details><summary>Réponse</summary>

**A.**
- **Pourquoi A** : les **guidelines** (recommandations) conviennent quand la bonne approche dépend du contexte.
- **B** : les guardrails servent aux décisions répétitives à faible valeur.
- **C** : trop lourd, freine l'innovation.
- **D** : une gouvernance reste nécessaire.
</details>

**Q6.** *[FinOps Assessment]* A FinOps team is preparing its first maturity assessment. What does the Framework recommend?
- A. Assess all 22 capabilities across the entire company at once
- B. Self-assess the FinOps team first on a subset of capabilities, then expand to other target groups
- C. Wait until the practice reaches Run maturity before assessing
- D. Ask an external auditor to assess only Engineering

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : auto-évaluation d'abord, sous-ensemble de capabilities, petit **Target Group**.
- **A** : trop large, et donc moins efficace.
- **C** : l'évaluation sert justement à progresser, dès le Crawl (annuelle).
- **D** : le Target Group doit mêler des personas représentatives.
</details>

**Q7.** *[Automation, Tools & Services]* Which characteristic indicates **Run** maturity for this capability?
- A. A manually run script flags waste after the fact
- B. Tool decisions are made reactively with limited information
- C. Build/buy/automate analyses have documented rationale, and actual ROI is compared against projections
- D. A nightly check runs but is not integrated into CI/CD

<details><summary>Réponse</summary>

**C.**
- **Pourquoi C** : critères **Run** (justification documentée, ROI réel vs projeté).
- **A** : c'est du **Crawl**.
- **B** : c'est du **Crawl**.
- **D** : c'est du **Walk**.
</details>

**Q8.** *[Intersecting Disciplines]* The IT Asset Management team already manages software license entitlements. How should FinOps engage?
- A. Take over license management since it involves spend
- B. Coordinate, share data and align reporting, while ITAM keeps its responsibilities
- C. Recommend that the company eliminate ITAM to avoid duplication
- D. Ignore ITAM because FinOps focuses on cloud only

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : la capability **coordonne** là où la discipline existe, sans prescrire comment la mener.
- **A** et **C** : contredisent cette posture.
- **D** : faux, le FinOps couvre plusieurs catégories technologiques (SaaS, licences…) via les Scopes.
</details>

**Q9.** *[FinOps Education & Enablement]* Which indicates **Run** maturity for this capability?
- A. Training is sought only by people who recognize the need
- B. Enablement is required for all personas and FinOps awareness is built into job requirements and onboarding
- C. Each team trains itself on basic principles
- D. Only the central FinOps team holds certifications

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : définition du **Run**, en lien avec les RH.
- **A** : c'est du **Crawl**.
- **C** : c'est du **Crawl**.
- **D** : contraire au but, qui est de former **toutes** les personas.
</details>

**Q10.** *[Executive Strategy Alignment]* Which statement BEST describes **Run** maturity for Executive Strategy Alignment?
- A. An executive sponsor has been identified and FinOps is consulted late in decisions
- B. FinOps is a required input for strategic technology investments and executive-level trade-offs
- C. A single public cloud Scope exists with informal boundaries
- D. Leadership reviews cloud invoices once a year

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : c'est le critère **Run** officiel.
- **A** : c'est du **Crawl** (FinOps sollicité tard).
- **C** : c'est du **Crawl** (Scope unique, limites informelles).
- **D** : pas une routine de direction intégrée.
</details>

**Q11.** *[Invoicing & Chargeback]* A business unit disputes its share of enterprise support costs in the chargeback file. What is the MOST appropriate response?
- A. Remove the shared cost from that BU's charge to avoid conflict
- B. Explain the documented allocation method agreed by FinOps and Finance and, if needed, revise it through the decision model for all BUs
- C. Let each BU choose its own allocation method
- D. Stop chargeback and hold all shared costs centrally permanently

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : le traitement des coûts partagés se décide **conjointement FinOps + Finance**, il doit être transparent, et toute révision s'applique à toutes les BU.
- **A** : crée une exception et ronge la confiance.
- **C** : chaque BU avec sa clé rend la répartition incohérente.
- **D** : tout garder au central est un signe de Crawl, et revenir en arrière ne règle pas le fond.
</details>

**Q12.** *[FinOps Practice Operations, anciens noms]* Earlier Framework versions had the capabilities "Establishing FinOps Culture" and "Establishing a FinOps Decision & Accountability Structure". Which current capability covers them?
- A. FinOps Education & Enablement
- B. Executive Strategy Alignment
- C. FinOps Practice Operations
- D. Governance, Policy & Risk

<details><summary>Réponse</summary>

**C.**
- **Pourquoi C** : la page **FinOps Practice Operations** renvoie vers ces deux anciennes pages. Elle couvre la culture de responsabilité et le modèle de décision.
- **A** : couvre la formation (même nom qu'avant).
- **B** : nouvelle capability en 2026.
- **D** : ancien nom *Cloud Policy & Governance / Policy & Governance*.
</details>

## Auto-test
1. Citez les formes possibles d'une équipe FinOps.
<details><summary>Réponse</summary>Équipe centrale ; équipe entièrement virtuelle (comité, souvent Finance + Engineering) ; hub-and-spoke (équipe centrale + membres intégrés aux équipes d'ingénierie) ; autres formes, parfois sous un autre nom (Technology Business Office, Platform Engineering, Cloud Center of Excellence).</details>

2. Quelle est la différence entre guidelines, guardrails et automation ?
<details><summary>Réponse</summary>Guidelines : recommandations non obligatoires, utiles quand le contexte varie. Guardrails : chemins obligatoires (approbations, contrôles d'accès, blocages) qui réduisent le besoin de jugement humain sur les décisions à faible valeur. Automation : policy-as-code qui détecte, alerte et corrige ; sa part croît avec la maturité.</details>

3. Pourquoi des estimations et des true-ups dans Invoicing & Chargeback ?
<details><summary>Réponse</summary>Parce que les factures arrivent 3 à 12 jours après la fin du mois alors que la clôture et le chargeback ont besoin de chiffres : on estime, puis on corrige avec des écritures de true-up.</details>

4. Quelles sont les 3 étapes du cycle de FinOps Assessment ?
<details><summary>Réponse</summary>Define Assessment Goals, Set Assessment Baseline, Continuous Assessment.</details>

5. À qui l'équipe FinOps est-elle généralement rattachée ?
<details><summary>Réponse</summary>Au dirigeant responsable des choix technologiques et de leur réussite : souvent le CTO ou le CIO (organisations orientées transformation numérique), ou le CFO (organisations orientées contrôle financier).</details>

## Sources
Contenu FinOps Foundation sous licence CC BY 4.0, paraphrasé.
- https://www.finops.org/framework/domains/manage-finops-practice/
- https://www.finops.org/framework/capabilities/executive-strategy-alignment/
- https://www.finops.org/framework/capabilities/finops-practice-operations/
- https://www.finops.org/framework/capabilities/policy-governance/
- https://www.finops.org/framework/capabilities/finops-education-enablement/
- https://www.finops.org/framework/capabilities/invoicing-chargeback/
- https://www.finops.org/framework/capabilities/finops-assessment/
- https://www.finops.org/framework/capabilities/automation-tools-services/
- https://www.finops.org/framework/capabilities/intersecting-disciplines/
- https://www.finops.org/framework/capabilities/architecting-workload-placement/ (onboarding des workloads)
- https://www.finops.org/assets/terminology/ (showback, chargeback, CCoE, TBM, CMDB)
- https://www.finops.org/insights/2026-finops-framework/ (nouveautés et renommages 2026)
- https://www.finops.org/insights/2024-finops-framework/ (renommage du domaine, capabilities inchangées en 2024)
