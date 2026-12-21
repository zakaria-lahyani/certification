# Définition, principes, scopes et personas
> FinOps Certified Practitioner · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [Définition officielle du FinOps](01-principes-scopes-personas/01-definition.md) — texte actuel (2026), découpage, valeur plutôt qu'économies, historique 2021 → 2026
- [Les six FinOps Principles](01-principes-scopes-personas/02-six-principes.md) — chaque principe mot pour mot avec toutes ses puces, symptômes de violation, renommages 2025, calculs
- [FinOps Scopes](01-principes-scopes-personas/03-scopes.md) — définition 2026, decision context, Five whys, exemple de scope IA, chevauchement et cycle de vie
- [Technology Categories](01-principes-scopes-personas/04-technology-categories.md) — les 7 catégories, les 5 pages dédiées, considérations et KPIs chiffrés, FOCUS et virtual currencies
- [Core Personas](01-principes-scopes-personas/05-core-personas.md) — les 6 personas : primary goal, responsabilités, objectifs, challenges, KPIs, bénéfices, exécutifs
- [Allied Personas](01-principes-scopes-personas/06-allied-personas.md) — ITAM, ITFM, ITSM, Security, Sustainability et la capability Intersecting Disciplines
- [Modèles d'équipe FinOps](01-principes-scopes-personas/07-team-models.md) — Centralized, Distributed, Hub and spoke, rôles, rattachement, sponsor, FinOps Champions

## Ce qu'il faut maîtriser

### Définition officielle (version actuelle)
- *"FinOps is an operational framework and cultural practice which maximizes the business value of technology, enables timely data-driven decision making, and creates financial accountability through collaboration between engineering, finance, and business teams."*
- Découpage pour la mémoire :
  - **quoi** : un *operational framework* + une *cultural practice* ;
  - **but** : maximiser la **business value** de la technologie ;
  - **comment** : décisions **timely** et **data-driven** ;
  - **résultat** : **financial accountability** ;
  - **moyen** : **collaboration** engineering + finance + business.
- Mots-clés à repérer dans une bonne réponse : **business value**, **collaboration**, **accountability**, **timely**. « Réduire les coûts » n'apparaît pas dans la définition.

### Les 6 principes (Principles), mot pour mot
> Le framework précise que les principes ne sont **pas classés** : ils forment un tout. Le numéro ci-dessous suit simplement l'ordre d'affichage.

| # | Principe (EN officiel) | Idée clé (paraphrase) | Phrases du framework à reconnaître |
|---|---|---|---|
| 1 | **Teams need to collaborate** | Finance, tech, produit et dirigeants gèrent ensemble chaque catégorie technologique, au rythme et au niveau de détail qu'elle demande | *"Teams work together to continuously improve for efficiency and innovation"* |
| 2 | **Business value drives technology decisions** | Les unit economics et les métriques de valeur montrent mieux l'impact que la dépense agrégée | *"Make conscious trade-off decisions among cost, quality, and speed"* · *"Differentiate with FinOps Scopes…"* |
| 3 | **Everyone takes ownership for their technology usage** | La responsabilité de l'usage et du coût descend vers les équipes (*to the edge*) ; les ingénieurs possèdent le coût de la conception à l'exploitation ; les équipes gèrent leur mix techno dans des budgets qu'elles aident à fixer | *"Decentralize the decision-making around cost-effective architecture, resource usage, and optimization"* · *"cost as a first-class metric from the beginning of the software development lifecycle"* |
| 4 | **FinOps data should be accessible, timely, and accurate** | Données partagées dès qu'elles existent ; visibilité temps réel ; FOCUS pour normaliser entre catégories | *"Fast feedback loops result in more efficient behavior"* · *"Internal team benchmarking drives best practices and celebrates wins"* · *"Trending and variance analysis…"* |
| 5 | **FinOps should be enabled centrally** | Une fonction centrale facilite la communication avec la direction et centralise rate, commitment et discount optimization (économies d'échelle) | *"A centralized FinOps function encourages, evangelizes, and enables best practices in a shared accountability model"* |
| 6 | **Take advantage of the variable cost model of the cloud** | Chaque catégorie (cloud, data center, SaaS, licences, data platforms…) a son modèle de coût et ses compromis ; de plus en plus de catégories deviennent variables | *"just-in-time prediction, planning, and purchasing of capacity"* · *"Agile iterative planning is preferred over static long-term planning"* · *"continuous adjustments over infrequent reactive cleanups"* |

> Tension clé : **principe 3** (usage décentralisé) **+ principe 5** (enablement centralisé). Le central gère les *taux* (rates, commitments, remises), les équipes gèrent leur *usage*.

### Appliquer les principes : « quel principe est violé quand… »

| Symptôme dans l'énoncé | Principe violé |
|---|---|
| Finance découvre la facture en fin de mois, sans parler aux ingénieurs ; chaque équipe travaille en silo | 1 · Teams need to collaborate |
| On choisit l'option la moins chère alors que la latence dégrade l'expérience client ; on pilote uniquement la dépense totale, sans unit economics | 2 · Business value drives technology decisions |
| « Le coût, c'est le problème de l'équipe FinOps » ; les ingénieurs ne regardent le coût qu'après la mise en production | 3 · Everyone takes ownership for their technology usage |
| Les rapports arrivent avec 6 semaines de retard ; seule la direction y a accès ; les chiffres ne concordent pas entre outils | 4 · FinOps data should be accessible, timely, and accurate |
| Chaque équipe achète ses propres réservations sans coordination ; pas de fonction centrale pour diffuser les bonnes pratiques | 5 · FinOps should be enabled centrally |
| Capacité cloud achetée pour le pic annuel et figée 12 mois ; budget annuel statique jamais révisé ; grands « nettoyages » ponctuels au lieu d'ajustements continus | 6 · Take advantage of the variable cost model |

### FinOps Scopes
- **Définition** : *"a defined segment of spending across technology categories, aligned to business constructs"*.
- Un scope fixe le **contexte de décision** : quelles **personas** sont engagées (ou exclues), quelles **capabilities** s'appliquent (et comment on les priorise), quels **domains** définissent le succès.
- Un scope peut couvrir plusieurs catégories technologiques et *"is rarely about the technology itself"* : il reflète le contexte de décision, pas les frontières de l'infrastructure.
- Il peut couvrir **plusieurs produits, cost centers ou environnements**.
- La page d'accueil du framework illustre les scopes par trois types : **Custom**, **Product**, **Cost Center**.
- Exemples officiels : portefeuille produit clé ; initiative d'innovation ; nouvelle appli pour un nouveau marché ; conformité SOC 2 ou FedRAMP ; Kubernetes hybride (public cloud + data center) ; dépense IA agentique pour la productivité des développeurs.
- Les scopes ne sont **pas forcément exclusifs** : un même usage peut appartenir à plusieurs scopes. On choisit alors soit de l'exclure d'un scope, soit de le garder en documentant son effet sur la variance du forecast.
- Bonnes pratiques :
  - partir d'une **question de la direction** (« combien dépense-t-on en IA ? ») et creuser la décision derrière (*Five whys*) ;
  - créer un scope **avec parcimonie** (*few, simple, and purposeful*) : chaque scope ajoute de la charge ;
  - même socle de capabilities partout, mais **inputs, KPIs et cibles de maturité adaptés** à chaque scope ;
  - les scopes sont **situationnels** : leur durée et leur intensité varient ; on les simplifie ou on les ferme quand l'objectif est atteint.

### Technology Categories (catégories technologiques)
- *"types of technology through which organizations consume and spend on IT resources"* ; chacune a ses propres *procurement models, pricing, cost visibility, operational dynamics*.
- La page d'accueil du framework en liste **7** (plus un « + » : la liste est ouverte).

| Famille (moyen mnémo) | Catégories | Particularité (page officielle) |
|---|---|---|
| Infra | **Public Cloud**, **Private Cloud**, **Data Center** | Public Cloud : efficacité, scalabilité, vitesse de livraison · Data Center : aligner capacité et consommation sur la demande business |
| Logiciel | **SaaS**, **Licenses** | SaaS : visibilité et accountability sur des achats décentralisés |
| Data / IA | **Data Platform** (page : *Data Cloud Platforms*), **AI** | Data : télémétrie de workloads (requêtes, jobs, pipelines) · AI : coûts complexes, évolution rapide, dépense imprévisible |

- La page « Technology Categories » ne détaille que 5 pages dédiées (AI, SaaS, Data Cloud Platforms, Data Center, Public Cloud) ; Private Cloud et Licenses sont listées sur l'accueil sans page propre.
- **Scope ≠ catégorie** : la catégorie décrit *la technologie* ; le scope décrit *la décision business* et peut traverser plusieurs catégories.

### Personas
- **Groupes de parties prenantes qui doivent collaborer**, pas des individus. Une persona couvre plusieurs rôles ; dans une petite organisation, une personne peut endosser plusieurs personas.
- Le FinOps **n'est pas fait que par l'équipe FinOps** : toutes les personas y participent.
- **Core Personas** : *"will always be involved in the practice of FinOps"*. **Allied Personas** : rôles *"not directly involved in the practice of FinOps"*, issus de disciplines voisines qui *"may need to coordinate with FinOps Practitioners"*.

#### Core personas : objectif, motivations, besoins

| Persona | Primary goal (officiel) | Responsabilités clés | KPIs typiques | Ce que le FinOps lui apporte |
|---|---|---|---|---|
| **FinOps Practitioner** | *"Drive a culture of accountability and data-backed decision making… through best practices, education, and value realization"* | Fait le pont business / engineering / finance ; met en place la pratique ; anime les fonctions centrales ; éduque ; améliore la transparence | Lien clair valeur ↔ dépense ; forecasts précis, faible variance budgétaire ; données cohérentes entre catégories | Vue centrale du coût et de l'usage ; confiance dans les données |
| **Engineering** | *"Deliver technology solutions that balance cost, speed, and quality"* | Choisir l'emplacement des ressources ; rightsizing ; n'allumer que si besoin ; supprimer l'inutilisé ; surveiller les anomalies ; concevoir efficace | Revenu par unité de coût d'infra ; coût par service déployé ; taux d'utilisation | Données normalisées quasi temps réel ; lien coût ↔ valeur ; achats et remises **gérés au central** |
| **Finance** | *"Accurately budget, forecast, and report technology costs"* | Budget, forecast, plan financier ; showback/chargeback ; participe aux achats d'engagements et à la gestion des factures ; fait l'ITFM s'il n'existe pas | Marges produit ; COGS et unit costs ; précision budget/forecast ; conformité | Catégorisation cohérente ; identification de l'**unallocated spend** ; meilleure précision des forecasts |
| **Product** | *"Quickly bring new products and features to market with a predictable price point"* | Décisions techno avec Engineering ; fournit le **côté valeur des unit economics** (coût par client, transaction, vente) | Revenu ; marges ; COGS ; coût par client ou par feature | Visibilité rapide des coûts → décisions go/no-go plus tôt ; forecast de l'impact infra sur le prix |
| **Procurement** | *"Effective management of technology procurement creating value from partner and vendor interactions"* | Négociation et gestion des contrats ; relations fournisseurs ; programmes de remises et engagements de volume ; suivi des licences | Respect des engagements et des contrats ; coût par licence ; utilisation des licences ; dépense par fournisseur | Usage actuel **et prévu** par catégorie ; coût par licence et par contrat |
| **Leadership** | *"Ensure technology investments are aligned with business objectives to maximize business value"* | Fixe les objectifs ; autorité de priorisation ; tient les équipes responsables de leurs budgets ; **sponsor** et finance l'équipe FinOps | Croissance du revenu ; marges ; COGS ; efficacité des investissements | Lien décisions d'ingénierie ↔ résultats business ; prévision de la dépense ; gestion des risques |

- Leadership regroupe CEO, CFO, CTO/CIO, mais aussi les directeurs et managers techniques qui traduisent les objectifs en actions.
- Frustrations à reconnaître :
  - **Engineering** : incitations contradictoires (livrer vite vs optimiser), mauvaise visibilité des coûts, propriété des services floue ;
  - **Finance** : dépense à la consommation moins prévisible, modèles CapEx/OpEx hérités, perte de contrôle quand achats et usage sont distribués ;
  - **Procurement** : perçu comme un frein à l'innovation, pas de processus centralisé d'achat techno ;
  - **Product** : pas de coût granulaire par feature ou par service ;
  - **Practitioner** : accès et cohérence des données, adoption culturelle à l'échelle.

#### Allied personas

| Persona | Rôle avec le FinOps |
|---|---|
| **ITAM** (IT Asset Management) | Inventaire et découverte des actifs, audit et conformité, **gestion des licences** ; équilibre les achats avec FinOps, Finance et Procurement |
| **ITFM** (IT Financial Management) | Quand elle est distincte de la Finance : *"collect, categorize, and report upon"* la dépense IT et la relier à une valeur mesurable (TCO, ROI) |
| **ITSM / ITIL** (IT Service Management) | Standardiser les opérations de service IT ; équilibrer **niveaux de service (SLA) et coût** ; change management |
| **Security** | Surveillance et investigation des **anomalies**, IAM, politiques ; optimiser la dépense sécurité et la posture |
| **Sustainability** | Optimiser l'**impact environnemental**, réduire le gaspillage, objectifs de durabilité |

### Qui possède quoi ? (table de décision pour les scénarios)

| Situation | Persona responsable (R) | Contribuent / consultés |
|---|---|---|
| Rightsizing, extinction des ressources inutilisées, choix d'architecture | **Engineering** | FinOps Practitioner (recommandations) |
| Achat centralisé de réservations / savings plans (rate optimization) | **FinOps Practitioner** (fonction centrale) | Finance (budget, amortissement), Procurement (contrat), Engineering (prévision d'usage) |
| Négociation d'un accord d'entreprise ou d'un contrat SaaS | **Procurement** | FinOps (données d'usage prévu), Finance |
| Budget, forecast, rapprochement des factures, CapEx/OpEx | **Finance** | FinOps Practitioner |
| Définir la métrique de valeur d'un unit cost (par client, par commande) | **Product** | Engineering (coût), Finance |
| Fixer les objectifs, arbitrer les priorités, financer l'équipe FinOps | **Leadership** | FinOps Practitioner (données, recommandations) |
| Définir la politique de tagging, les rapports, la formation | **FinOps Practitioner** | Engineering applique les tags |
| Investiguer une anomalie de coût | **Engineering** (propriétaire de l'environnement) | FinOps détecte ; Security si suspicion de compromission |
| Audit de conformité des licences, inventaire d'actifs | **ITAM** | Procurement, FinOps |
| Arbitrer SLA vs coût d'un service IT | **ITSM** | Engineering, Product |
| Mesurer les émissions carbone du cloud | **Sustainability** | FinOps, Engineering |

> Réflexe : **« qui consomme ? » → Engineering** · **« qui achète ? » → Procurement** (contrat) ou **central FinOps** (engagements) · **« qui prévoit et compte ? » → Finance** · **« qui définit la valeur ? » → Product** · **« qui décide et finance ? » → Leadership** · **« qui fait le lien et éduque ? » → Practitioner**.

### Équipe FinOps : modèles et culture
- Officiellement, l'équipe peut être une équipe centrale unique, un **comité virtuel** (souvent Finance + Engineering) ou un modèle **hub and spoke**. Elle peut s'appeler *Cloud Center of Excellence (CCoE)*, *Cloud/Technology Business Office* ou *Platform Engineering*.

| Modèle | Définition | Atouts | Limites | Quand ? |
|---|---|---|---|---|
| **Centralized** | Toute l'équipe dans une seule fonction | Gouvernance forte, processus et reporting standards | Plus lent à créer des relations avec les équipes | Démarrage d'une pratique ; besoin de gouvernance |
| **Distributed** (décentralisé) | Practitioners intégrés dans finance, produit, engineering, et rattachés à ces équipes | Décisions rapides, expertise locale | Visibilité consolidée difficile, outils dupliqués | Grandes organisations déjà responsabilisées |
| **Hub and spoke** | Équipe centrale + membres intégrés avec une **ligne pointillée** vers le hub | Standards + vitesse locale | Frontières hub/spokes à clarifier | Organisations moyennes à grandes, maturité moyenne à élevée |

- State of FinOps 2026 (cité par la FinOps Foundation) : **60 %** des pratiques ont une *centralized enablement team*, **21 %** un hub and spoke.
- **Rattachement** : à l'exécutif responsable de l'**investissement technologique**. 78 % sont rattachées au CTO/CIO, 8 % au CFO. Quel que soit le rattachement, l'équipe doit entretenir des relations fortes avec toutes les personas.
- **Sponsor exécutif** indispensable : Leadership fixe les objectifs, finance l'équipe et revoit son efficacité. Un sponsor désengagé donne de mauvais résultats.
- **FinOps Champions** : relais à temps partiel dans les équipes (ligne pointillée vers le FinOps), choisis formellement. Ils diffusent la culture, accompagnent la résistance au changement et défendent les ingénieurs quand une recommandation heurte une contrainte technique. C'est un « spoke » informel pour une équipe centralisée.
- **Rôles dans l'équipe** : FinOps Lead, Analyst, Engineer/Architect (automatisation), Data Analyst, Financial Analyst, Educator.
- **Culture** :
  - *accountability* partagée, pas de chasse aux coupables ;
  - données ouvertes à tous ;
  - benchmarking interne qui **célèbre les réussites** ;
  - éducation continue ;
  - le coût est une métrique d'ingénierie comme la performance.
- **Maturité de l'équipe** (capability *FinOps Practice Operations*) :
  - **Crawl** : un lead identifié, appui virtuel ;
  - **Walk** : équipe établie, modèle de décision formel ;
  - **Run** : équipe large, financement régulier, le FinOps est le modèle opérationnel de toute l'organisation.

### Ancien terme → terme actuel (l'examen peut utiliser les deux)

| Ancien terme | Terme actuel | Quand / statut |
|---|---|---|
| *"…cloud financial management discipline…"* (définition 2021) puis *"…maximizes the business value of **cloud**…"* (déc. 2023) puis ajout de *"and technology"* (2025) | *"…maximizes the business value of **technology**…"* | 2026 (Framework 2026, mars 2026) |
| Reports should be accessible and timely | FinOps data should be accessible and timely → **FinOps data should be accessible, timely, and accurate** | 1re forme : livre *Cloud FinOps* 1re éd. (source secondaire) ; « accurate » ajouté en 2025 |
| A centralized team drives FinOps | **FinOps should be enabled centrally** | 2025 |
| Decisions are driven by business value of cloud | **Business value drives technology decisions** | 2025 |
| Everyone takes ownership for their cloud usage | **Everyone takes ownership for their technology usage** | 2025 |
| Teams need to collaborate · Take advantage of the variable cost model of the cloud | inchangés | — |
| Executive(s) | **Leadership** | 2024 |
| Engineering & Operations | **Engineering** | 2024 |
| Business/Product Owner(s) | **Product** | 2024 |
| Finance, Procurement, FinOps Practitioner | inchangés | 2024 |
| (pas d'allied ITSM, ITFM, Security) | Allied : **ITSM, ITFM, Security** ajoutées ; ITAM et Sustainability déjà présentes (à vérifier) | 2024 |
| Scopes 2025 = **Public Cloud, SaaS, Data Center** (« segment of technology-related spending ») | Ce sont désormais des **Technology Categories** ; un scope = un segment aligné sur une **construction business** | 2025 → restructuration 2025-2026 |
| Understand **Cloud** Usage & Cost · Optimize **Cloud** Usage & Cost | **Understand Usage & Cost** · **Optimize Usage & Cost** | 2025 |
| Organizational Alignment | **Manage the FinOps Practice** | 2024 |
| Cloud Policy & Governance → Policy & Governance | **Governance, Policy & Risk** | 2025 → actuel (nom affiché sur l'accueil) |
| Decision & Accountability Structure ; Establish FinOps Culture | Intégrés dans **FinOps Practice Operations** / **FinOps Education & Enablement** (à vérifier) | 2024 |
| Cloud Center of Excellence, Cloud Business Office | toujours employés comme noms d'équipe FinOps | — |

## Mind map
```mermaid
mindmap
  root((FinOps Fondations))
    Definition
      Maximize business value
      Timely data driven decisions
      Financial accountability
    Six Principles
      Teams collaborate
      Business value drives
      Everyone takes ownership
      Data accessible timely accurate
      Enabled centrally
      Variable cost model
    Scopes
      Business construct segment
      Few simple purposeful
      Can overlap or retire
    Technology Categories
      Public Private Cloud
      Data Center
      SaaS and Licenses
      AI and Data Platform
    Core Personas
      FinOps Practitioner bridges
      Engineering owns usage
      Finance forecasts budgets
      Product defines value
      Procurement buys contracts
      Leadership sets goals
    Allied Personas
      ITAM ITFM ITSM
      Security anomalies
      Sustainability carbon
    Team Models
      Centralized enablement
      Distributed
      Hub and spoke
      FinOps Champions
```

## Cheat codes
- **« Ces Bons Outils Donnent Ces Valeurs »** → **C**ollaborate · **B**usiness value · **O**wnership · **D**ata accessible · **C**entrally enabled · **V**ariable cost model.
  Les 6 principes dans l'ordre d'affichage (pas de hiérarchie officielle).
- **Définition = « O-C-V-T-A-C »** → **O**perational framework, **C**ultural practice, **V**alue, **T**imely decisions, **A**ccountability, **C**ollaboration.
- **« 3P qui FÊLent »** → **P**ractitioner, **P**roduct, **P**rocurement + **F**inance, **E**ngineering, **L**eadership.
  Les 6 core personas.
- **« 3 IT + 2 S »** → ITAM, ITFM, ITSM + Security, Sustainability.
  Les 5 allied personas : tout ce qui commence par « IT » ou « S » est *allied*.
- **« Central = taux, local = usage »** → le centre achète les engagements et diffuse les bonnes pratiques ; les équipes possèdent leur consommation.
  Réconcilie les principes 3 et 5.
- **« Infra 3 · Logiciel 2 · Data-IA 2 »** → Public/Private Cloud + Data Center · SaaS + Licenses · Data Platform + AI.
  Les 7 catégories technologiques.
- **« Scope = question business, pas techno »** → si la réponse découpe par fournisseur, compte ou abonnement, elle est suspecte.
- **« C-D-H »** → Centralized (démarrer, gouverner) · Distributed (vitesse, orgs déjà responsables) · Hub and spoke (les deux, ligne pointillée).
- **« Le cloud de 2025 a perdu son nuage »** → dans les principes et les domaines, « cloud » est devenu « technology » ou a disparu, sauf dans le principe 6.
- Si la question dit…
  - **« qui fait le pont entre finance et ingénierie ? »** → **FinOps Practitioner** ;
  - **« coût vs qualité vs vitesse »** → principe 2, **Business value drives technology decisions** ;
  - **« données en temps réel, boucle de feedback »** ou **« benchmark interne entre équipes »** → principe 4 ;
  - **« first-class metric, SDLC »** ou **« décentraliser les décisions »** → principe 3 ;
  - **« just-in-time, planification agile »** → principe 6 ;
  - **« économies d'échelle sur les remises »** → principe 5 ;
  - **« côté valeur des unit economics »** → Product ;
  - **« audit de licences »** → ITAM.

## Pièges d'examen
- « Le but du FinOps est de réduire la facture cloud » → **faux** : le but est de **maximiser la valeur business**. Réduire est un moyen parmi d'autres.
- « L'équipe FinOps est responsable des coûts de chaque équipe » → **faux** : *everyone takes ownership* ; le central **enable**, il ne possède pas l'usage.
- « Enabled centrally = toutes les décisions sont prises par l'équipe centrale » → **faux** : seules les fonctions à économies d'échelle (rate, commitments, remises) sont centralisées ; les décisions d'architecture et d'usage sont **décentralisées**.
- « Le FinOps ne concerne que le public cloud » → **faux** : SaaS, AI, Data Platform, licences, private cloud et data center sont couverts.
- « Un scope = un compte, un abonnement ou un fournisseur » → **faux** : un scope suit un **besoin de décision business** et peut traverser plusieurs catégories.
- « Les scopes sont mutuellement exclusifs » → **faux** : un usage peut appartenir à plusieurs scopes.
- Vieille question : « les FinOps Scopes sont Public Cloud, SaaS et Data Center » → c'était la version **2025**. Aujourd'hui, ce sont des **technology categories**. Choisis la réponse la plus cohérente avec le reste des options.
- « Security / ITAM sont des core personas » → **faux** : ce sont des **allied personas**. Procurement et Product, eux, sont **core**.
- « Une persona = un poste précis » → **faux** : c'est un groupe de parties prenantes ; une personne peut cumuler plusieurs personas.
- « Les principes sont classés par ordre d'importance » → **faux** : ils se lisent comme un tout.
- Principe 6 « variable cost model » ≠ « tout passer en à la demande » : il s'agit de **décider en fonction du modèle de coût** (just-in-time, planification agile, ajustements continus). Acheter des engagements reste compatible.
- « Le FinOps doit être rattaché au CFO » → **pas de règle** : il est rattaché à l'exécutif responsable de l'investissement technologique, le plus souvent CTO/CIO.
- « Best first step » : avant d'acheter un outil ou de lancer des optimisations, il faut souvent **un sponsor exécutif**, **comprendre la question business** ou **donner de la visibilité**. Les réponses « couper immédiatement » sont rarement justes.

## Exercice pratique
**Durée : 30–45 min.** Lis le scénario, réponds aux 4 questions par écrit, puis compare avec la solution.

**Scénario — « ShopNova »**, e-commerce de 1 200 salariés, 35 équipes produit, dépense : Azure 70 %, SaaS 15 %, Databricks 10 %, un petit data center 5 %.
1. La Finance reçoit la facture Azure au mois M+1 et envoie un PDF au CFO. Les ingénieurs n'ont accès à aucun tableau de bord de coût.
2. Les équipes Data achètent chacune leurs propres réservations, avec des engagements qui se chevauchent et une couverture de 30 % inutilisée.
3. Un lead dev déclare : « le coût, c'est le problème de la Finance ; nous, on livre ».
4. Pour réduire la facture, le CTO a imposé la plus petite taille de VM partout : le temps de réponse du checkout a doublé et la conversion baisse.
5. Le budget cloud est fixé une fois par an et jamais révisé, alors que le trafic triple pendant le Black Friday.
6. Le CEO demande : « combien dépense-t-on en IA ? ». Une analyste crée aussitôt un rapport par abonnement Azure.
7. Le renouvellement du contrat Salesforce est signé sans données d'utilisation des licences : 25 % des sièges ne sont jamais utilisés.
8. Personne n'est désigné pour piloter le FinOps. Le CTO est intéressé mais n'a jamais formellement soutenu le sujet.

**Questions**
- **Q1** · Pour chaque symptôme 1 à 7, quel principe est violé ?
- **Q2** · Quelles personas impliquer pour les symptômes 2, 4, 6 et 7, et qui est responsable ?
- **Q3** · Quel modèle d'équipe proposer à 6 mois, puis à 18 mois ?
- **Q4** · Quel est le meilleur premier pas, et quel scope créer pour la question du CEO ?

<details><summary>Solution commentée</summary>

**Q1 — Principes violés**

| # | Principe | Pourquoi |
|---|---|---|
| 1 | **4** FinOps data should be accessible, timely, and accurate (et **1** collaborate) | Données tardives, accessibles à la seule Finance |
| 2 | **5** FinOps should be enabled centrally | Les engagements doivent être centralisés pour les économies d'échelle |
| 3 | **3** Everyone takes ownership for their technology usage | L'ingénieur doit posséder son coût, *first-class metric* |
| 4 | **2** Business value drives technology decisions | Le coût est optimisé contre la qualité et le revenu ; aucun arbitrage coût / qualité / vitesse |
| 5 | **6** Take advantage of the variable cost model | Planification statique au lieu de just-in-time et agile |
| 6 | **2** (scope mal défini) | Découpage par infra au lieu du contexte business |
| 7 | **1** collaborate (et **4** data) | Procurement a agi sans les données d'usage du FinOps ni d'ITAM |

**Q2 — Personas**
- **Symptôme 2** : FinOps Practitioner (R, achat centralisé), Finance (budget, amortissement), Engineering Data (prévision d'usage), Procurement (contrat).
- **Symptôme 4** : Leadership (CTO, arbitrage), Product (valeur : conversion), Engineering (R, rightsizing raisonné), FinOps Practitioner (données, unit cost par commande).
- **Symptôme 6** : Leadership (pose la question), FinOps Practitioner (R, définit le scope), Product et Engineering IA, Finance.
- **Symptôme 7** : Procurement (R, contrat), **ITAM** (allied, inventaire et usage des licences), FinOps Practitioner (données SaaS), Finance.

**Q3 — Modèle d'équipe**
- **À 6 mois** : équipe **centralized enablement** (lead + 1–2 analystes, appui virtuel Finance et Engineering), rattachée au **CTO**, plus un **programme FinOps Champions** (1 champion pour 2–3 équipes produit). C'est le modèle conseillé pour démarrer et installer la gouvernance.
- **À 18 mois** : passage au **hub and spoke** (practitioners intégrés dans le domaine Data et le domaine e-commerce, ligne pointillée vers le hub) quand la maturité monte.

**Q4 — Premier pas et scope**
- **Premier pas** : obtenir un **sponsor exécutif** formel (CTO) et nommer un **FinOps lead** (symptôme 8). Sans sponsor ni responsable, aucune autre action ne tient. Ensuite seulement : visibilité partagée (symptôme 1).
- **Scope** : appliquer les *Five whys* à la question du CEO. Exemple : « on veut savoir si l'investissement dans l'assistant IA du support réduit le coût par ticket ».
  - Créer un scope « **IA service client** » traversant Azure OpenAI, Databricks et le SaaS de support.
  - KPI : coût par ticket résolu ; tolérance de variance plus large (expérimentation).
  - Décider si cet usage IA reste dans le scope cloud global, en documentant son effet sur la variance du forecast.
</details>

## Questions d'entraînement

**Q1.** *(Principles · which principle)* An engineering team only looks at cost after their service is in production, when Finance forwards the invoice. Which FinOps Principle best addresses this?
- A. FinOps should be enabled centrally
- B. Everyone takes ownership for their technology usage
- C. Take advantage of the variable cost model of the cloud
- D. FinOps data should be accessible, timely, and accurate

<details><summary>Réponse</summary>

**B.** Ce principe demande de traiter le coût comme une *first-class metric* dès le début du SDLC et de décentraliser les décisions d'architecture et d'usage.
- A : la fonction centrale facilite, mais ne rend pas les ingénieurs propriétaires de leur coût.
- C : concerne les décisions selon le modèle de coût (just-in-time), pas le moment où l'on regarde les coûts.
- D : des données rapides aident, mais l'énoncé porte sur le **moment du cycle de vie** et la **responsabilité**.
</details>

**Q2.** *(Personas · which persona)* Which persona is primarily responsible for negotiating an enterprise agreement and managing the vendor relationship with a cloud provider?
- A. Finance
- B. FinOps Practitioner
- C. Procurement
- D. Leadership

<details><summary>Réponse</summary>

**C.** Procurement gère la négociation des contrats, les programmes de remises et engagements de volume, et la relation fournisseur.
- A : Finance budgète, prévoit et rapproche les factures ; elle ne négocie pas le contrat.
- B : le Practitioner fournit les données d'usage prévu, mais ne possède pas la relation fournisseur.
- D : Leadership valide la stratégie, mais ne gère pas la négociation.
</details>

**Q3.** *(Scopes · best first step)* The CEO asks the FinOps team: "What are we spending on AI?" What is the best first step before defining a new FinOps Scope?
- A. Build a report grouping all spend by cloud subscription
- B. Use techniques such as the Five Whys to uncover the business decision behind the question
- C. Create a separate Scope for every AI vendor
- D. Tag every AI resource with the CEO's cost center

<details><summary>Réponse</summary>

**B.** Le framework recommande de partir de la question de la direction et de creuser la décision visée (*Five whys*) : un scope reflète un contexte de décision business.
- A : découpage par infrastructure, que le framework déconseille.
- C : les scopes doivent rester *few, simple, and purposeful* ; un scope par fournisseur crée de la charge sans valeur.
- D : le tagging est une technique d'allocation ; ça ne définit pas un scope et le cost center est arbitraire.
</details>

**Q4.** *(Personas · core vs allied)* Which of the following is NOT a Core Persona in the FinOps Framework?
- A. Product
- B. Procurement
- C. Security
- D. Leadership

<details><summary>Réponse</summary>

**C.** Security est une **allied persona**, comme ITAM, ITFM, ITSM et Sustainability.
- A, B, D : Product, Procurement et Leadership sont des core personas (« 3P qui FÊLent »).
</details>

**Q5.** *(Principles · central enablement)* Which principle most directly supports having one central function purchase commitment-based discounts for the whole organization?
- A. Teams need to collaborate
- B. Business value drives technology decisions
- C. FinOps should be enabled centrally
- D. Everyone takes ownership for their technology usage

<details><summary>Réponse</summary>

**C.** Le principe 5 cite explicitement la centralisation de rate, commitment et discount optimization pour profiter des économies d'échelle, pendant que les ingénieurs se concentrent sur leur usage.
- A : la collaboration est nécessaire, mais ne justifie pas la centralisation.
- B : concerne les arbitrages de valeur, pas qui achète.
- D : pousse au contraire la responsabilité de l'**usage** vers les équipes.
</details>

**Q6.** *(Team models)* An organization has a central FinOps team plus practitioners embedded in engineering domains who keep a dotted-line relationship to the central team. Which model is this?
- A. Centralized
- B. Distributed
- C. Hub and spoke
- D. Virtual committee

<details><summary>Réponse</summary>

**C.** Le hub and spoke combine un hub central et des spokes intégrés, avec une ligne pointillée vers le hub.
- A : en centralisé, toute l'équipe est dans une seule fonction.
- B : en distribué, les practitioners rapportent aux équipes hôtes, sans hub central.
- D : un comité virtuel est une équipe à temps partiel tirée de plusieurs personas ; il n'y a pas de spokes intégrés.
</details>

**Q7.** *(Personas · unit economics)* When building unit economics such as "cost per order", which persona is expected to supply the business-value side of the metric?
- A. Engineering
- B. Product
- C. Finance
- D. ITFM

<details><summary>Réponse</summary>

**B.** Le framework attribue à Product la fourniture du côté valeur des unit economics, pour relier le coût technologique aux clients, transactions ou ventes.
- A : Engineering fournit surtout le côté coût et usage.
- C : Finance contribue aux marges et au COGS, mais ne définit pas l'unité de valeur produit.
- D : ITFM catégorise la dépense IT ; ce n'est pas l'unité de valeur d'un produit.
</details>

**Q8.** *(Definition)* According to the FinOps Foundation, what does FinOps primarily maximize?
- A. Cloud cost savings
- B. The business value of technology
- C. Commitment discount coverage
- D. Engineering velocity

<details><summary>Réponse</summary>

**B.** La définition : *"maximizes the business value of technology"* (*of cloud* dans la version 2023, ce qui reste juste dans une vieille question).
- A : les économies sont un moyen, pas le but.
- C : la couverture des engagements est un KPI de rate optimization.
- D : la vitesse est un élément d'arbitrage (coût / qualité / vitesse), pas la finalité.
</details>

**Q9.** *(Principles · which principle is violated)* Cost reports are produced once a month, six weeks after the period ends, and only the CFO receives them. Which principle is most clearly violated?
- A. FinOps data should be accessible, timely, and accurate
- B. Take advantage of the variable cost model of the cloud
- C. Business value drives technology decisions
- D. FinOps should be enabled centrally

<details><summary>Réponse</summary>

**A.** Données tardives (pas *timely*) et réservées à une personne (pas *accessible*, pas de *consistent visibility to all levels*).
- B : rien dans l'énoncé ne concerne le modèle de coût ou la planification.
- C : il n'y a pas d'arbitrage de valeur en jeu.
- D : une équipe centrale pourrait produire ces rapports ; le défaut porte sur la rapidité et l'accès aux données.
</details>

**Q10.** *(Allied personas)* Before renewing a large SaaS contract, the organization needs an inventory of deployed licenses and a compliance check against entitlements. Which allied persona is the most natural partner?
- A. ITSM
- B. Sustainability
- C. ITAM
- D. Security

<details><summary>Réponse</summary>

**C.** ITAM gère la découverte et l'inventaire des actifs, l'audit de conformité et la gestion des licences, en lien avec Procurement et FinOps.
- A : ITSM gère la qualité des services IT et l'arbitrage SLA / coût.
- B : Sustainability vise l'impact environnemental.
- D : Security traite les anomalies, l'IAM et la posture de sécurité.
</details>

**Q11.** *(Principles · trade-offs)* To cut costs, every service was moved to the smallest instance size; checkout latency doubled and revenue dropped. Which principle was ignored?
- A. Everyone takes ownership for their technology usage
- B. Business value drives technology decisions
- C. Teams need to collaborate
- D. FinOps data should be accessible, timely, and accurate

<details><summary>Réponse</summary>

**B.** Le principe 2 exige des *conscious trade-off decisions among cost, quality, and speed* ; ici, le coût a été optimisé au détriment de la valeur.
- A : l'énoncé ne parle pas de la propriété de l'usage.
- C : un manque de collaboration a pu contribuer, mais le défaut central est l'arbitrage contre la valeur.
- D : le problème ne vient pas des données.
</details>

**Q12.** *(Culture · best first step)* A small central FinOps team must drive adoption across 40 development teams that see FinOps as "Finance's problem". What is the best next step?
- A. Mandate that the central team approve every resource deployment
- B. Launch a FinOps Champions program with embedded advocates in development teams
- C. Charge back all costs immediately with penalties for overruns
- D. Move the FinOps team under the CFO

<details><summary>Réponse</summary>

**B.** Un programme de Champions étend la portée d'une petite équipe centrale (spokes informels), diffuse la culture et aide à surmonter la résistance.
- A : crée un goulot d'étranglement et contredit la décentralisation des décisions (principe 3).
- C : un chargeback punitif sans adoption culturelle braque les équipes ; on commence par la visibilité et le showback.
- D : changer le rattachement ne règle pas l'adoption ; le framework recommande plutôt l'exécutif responsable de l'investissement technologique.
</details>

## Auto-test
1. Quel principe justifie que l'achat des engagements (commitments) soit centralisé ?
<details><summary>Réponse</summary>Principe 5 : <b>FinOps should be enabled centrally</b>. Centraliser rate, commitment et discount optimization permet des économies d'échelle et laisse les ingénieurs se concentrer sur l'usage.</details>

2. Citez les 6 core personas.
<details><summary>Réponse</summary>FinOps Practitioner, Engineering, Finance, Product, Procurement, Leadership (« 3P qui FÊLent »).</details>

3. Un FinOps Scope est-il défini par la technologie ?
<details><summary>Réponse</summary>Non. C'est un segment de dépense aligné sur une construction business, qui peut traverser plusieurs catégories technologiques (ex. : une initiative IA, un objectif SOC 2). Attention : en 2025, « Public Cloud, SaaS, Data Center » étaient appelés scopes ; ce sont aujourd'hui des technology categories.</details>

4. Quel principe dit que le coût doit être une « first-class metric » dès le début du cycle de développement ?
<details><summary>Réponse</summary>Principe 3 : <b>Everyone takes ownership for their technology usage</b>.</details>

5. ITFM est-elle une core ou une allied persona, et quand intervient-elle ?
<details><summary>Réponse</summary>Allied. Elle intervient quand elle est distincte de la Finance, pour collecter, catégoriser et rapporter la dépense IT et la relier à une valeur mesurable (TCO, ROI). Sinon, c'est la Finance qui assure ce travail.</details>

## Sources
- https://www.finops.org/framework/ (définition, listes officielles)
- https://www.finops.org/framework/principles/
- https://www.finops.org/framework/scopes/
- https://www.finops.org/framework/technology-categories/
- https://www.finops.org/framework/personas/
- https://www.finops.org/framework/persona/finops-practitioner/
- https://www.finops.org/framework/persona/engineering/
- https://www.finops.org/framework/persona/finance/
- https://www.finops.org/framework/persona/product/
- https://www.finops.org/framework/persona/procurement/
- https://www.finops.org/framework/persona/leadership/
- https://www.finops.org/framework/capabilities/finops-practice-operations/
- https://www.finops.org/wg/building-finops-teams-roles-structures-career-paths/
- https://www.finops.org/wg/what-is-a-finops-champions-program/
- https://www.finops.org/assets/terminology/
- https://www.finops.org/insights/2025-finops-framework/ (changements 2025 : principes, scopes, domaines)
- https://www.finops.org/insights/2024-finops-framework/ (changements 2024 : personas, domaines)
- https://www.finops.org/insights/changes-to-finops-definition/ (définitions 2021 et 2023)
- https://techcommunity.microsoft.com/discussions/finops/key-2024-changes-to-the-finops-framework/4093916 (ajout des allied ITSM, ITFM, Security)
- Livre *Cloud FinOps*, 1re éd. (O'Reilly, ch. 6) via résultats de recherche : ancienne forme « Reports should be accessible and timely » (source secondaire)
- Contenu FinOps Foundation sous licence CC BY 4.0, paraphrasé.
