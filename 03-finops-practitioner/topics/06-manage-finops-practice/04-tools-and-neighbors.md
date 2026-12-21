# Outils et voisins : Automation, Tools & Services et Intersecting Disciplines — FinOps Certified Practitioner
> Fiche détaillée du sujet « Tools and Neighbors » de la mind map de [06 — Manage the FinOps Practice](../06-manage-finops-practice.md). Domaine officiel : **Manage the FinOps Practice** (capabilities **Automation, Tools & Services** et **Intersecting Disciplines**).

## L'essentiel en 5 lignes
- **Automation, Tools & Services** (ex-*FinOps Tools & Services*, renommée en 2026) : définir **critères et méthodes** pour évaluer et intégrer **outils logiciels, automatisations et services professionnels**, alignés sur les capabilities et opérationnalisés dans les **Scopes**.
- 3 volets : **Develop a Strategy** (inventaire, cartographie outils ↔ capabilities, cas build/buy/automate) · **Evaluation and Selection** (critères : *functionality, integration complexity, cost, scalability, sustainability* ; comparer **natif fournisseur, tiers commercial, interne**) · **Implement and Operationalize** (onboarding, formation, adoption, **capitaliser le savoir** des prestataires).
- **Shift-Left** dans cette capability : l'outil montre un signal de coût ou **bloque une action avant** que le coût soit engagé ; Crawl = script manuel après coup, Run = contrôle **en temps réel** (throttling, arrêts planifiés).
- **Intersecting Disciplines** (ex-*FinOps & Intersecting Frameworks*) : coordonner le FinOps avec les **disciplines connexes** (Allied Personas) : **ITFM, ITAM/SAM, ITSM, IT Security, Enterprise Architecture, Platform Engineering, DevOps/SRE, Portfolio Management**, et Sustainability.
- Le framework **ne dit pas comment** exécuter ces disciplines et **n'incite pas** à les adopter : il outille la **coordination là où elles existent** ; 2 volets : *Collaborate with appropriate Allied Personas* et *Information and Data Coordination* (terminologie commune comme **FOCUS**).

## Vue d'ensemble : la paire « Outils et voisins »
| | Automation, Tools & Services | Intersecting Disciplines |
|---|---|---|
| Question | Avec quels outils, automatisations et prestataires ? | Avec quelles autres équipes, et comment partager les données ? |
| Objectif officiel du domaine porté | Identifier les **outils et services** nécessaires, alignés sur les Scopes | Diffuser la responsabilité avec la **Finance et les disciplines** qui ont besoin des données FinOps |
| Principe le plus lié | *FinOps data should be accessible, timely, and accurate* | *Teams need to collaborate* |
| Marqueur Run | ROI réel comparé au projeté, évaluation continue | Équipes intégrées, **source de données commune** pour TCO et ROI |

| Ancien nom | Nom actuel | Statut |
|---|---|---|
| *FinOps Tools & Services* (2024–2025) | **Automation, Tools & Services** (2026) | Confirmé (article Framework 2026) ; variante « FinOps Tooling & Services » (à vérifier) |
| *FinOps & Intersecting Frameworks* | **Intersecting Disciplines** | Confirmé (lien « former page ») |

## Automation, Tools & Services

### Définition et termes officiels
- **Définition (paraphrase)** : développer des critères et méthodes pour évaluer et intégrer outils logiciels, solutions d'automatisation et services professionnels, alignés sur les capabilities du framework et opérationnalisés dans les Scopes. Elle couvre la revue des besoins, la sélection, l'engagement de services et l'adoption.

| Terme | Définition (paraphrase) |
|---|---|
| **FinOps Tool** | Logiciel qui active **une ou plusieurs capabilities** pour des personas ; de la plateforme large à l'outil spécialisé sur une seule capability |
| **FinOps Automation Solution** | Scripts, workflows, API ou autres approches programmatiques qui automatisent des activités FinOps **répétables** : moins d'effort manuel, plus de cohérence, passage à l'échelle |
| **FinOps Professional Service** | Prestation **tierce** qui livre des résultats FinOps : formation, conseil, **services managés**, externalisation d'une partie de la pratique |
| **Shift-Left FinOps** | *« the tooling surfaces a cost signal or blocks an action before the cost is incurred, not after »* |

- Avant d'évaluer des options, comprendre : priorités, **politiques** en vigueur, outils et relations fournisseurs existants, catégories technologiques utilisées, **appétit pour build ou buy**. Sinon on perd du temps sur des options inutilisables, en conflit avec l'existant ou hors stratégie.
- Mises en garde officielles :
  - l'onboarding et l'intégration des outils demandent **plus d'effort que prévu** ;
  - trop dépendre des **services professionnels** crée une **dépendance** et freine la maturité interne : équilibrer avec la montée en compétence des personas via [Education & Enablement](02-team.md).
- **Interopérabilité et standards ouverts** sont des critères clés (ex. **FOCUS** pour les données de facturation, voir [02-focus](../03-understand-usage-cost/02-focus.md)).

### Les 3 volets officiels
| Volet | Activités |
|---|---|
| **Develop a Strategy** | **Inventaire** des automatisations, outils et prestations actuels ; résultats prioritaires issus des objectifs ; **cartographier** solutions existantes et potentielles **sur les capabilities** pour trouver les manques ; politiques et critères de gouvernance pour évaluer, choisir et utiliser (y compris quand recourir à un service ou à l'automatisation) ; définir les cas d'usage **build, buy ou automate** |
| **Evaluation and Selection** | Critères de sélection alignés sur capabilities et priorités ; évaluer les automatisations selon **functionality, integration complexity, cost, scalability, sustainability** ; comparer **outils natifs du fournisseur, solutions commerciales tierces, automatisation interne** et **documenter** la recommandation et sa justification |
| **Implement and Operationalize** | Configurer, intégrer, **onboarder les personas** selon la politique ; formation et support pour toutes les personas ; déployer par unité et par Scope en **mesurant adoption et impact** ; cadrer les services (périmètre, livrables, critères de succès), suivre les résultats et **capter le savoir** pour que la valeur survive à la mission |

### Build, buy, native (choisir)
| Option | Quand | Attention |
|---|---|---|
| **Natif** (outils du fournisseur cloud ou SaaS) | Mono-fournisseur, démarrage, pas de coût de licence | Vue limitée en multi-cloud, SaaS, data platform |
| **Buy** (tiers commercial) | Multi-fournisseurs, besoin rapide, fonctions avancées | Coût, **lock-in** → clauses de **sortie** et d'**accès aux données**, standards ouverts |
| **Build / automate** (interne) | Besoin très spécifique, compétences data internes | Coût de maintenance, *time to value* |
| **Service professionnel** | Démarrage, expertise manquante, externalisation partielle | Dépendance ; capitaliser le savoir |
| Dans tous les cas | Décision **documentée**, ROI projeté puis comparé au réel (Run) | — |

Le tableau « Quand / Attention » vient de la pratique courante ; la comparaison des trois options et la documentation de la décision sont officielles.

- **Critères** (cheat code **« FFIC-SS »**) : **F**unctionality, **F**it (integration complexity), **I**nvestment (cost), **C**apacity (scalability), **S**ustainability, **S**tandards ouverts et interopérabilité ; plus l'alignement sur les capabilities.
- **Procurement** mène la collecte des besoins auprès des fournisseurs et veille à ce que les contrats couvrent **accès aux données, interopérabilité, standards ouverts et stratégies de sortie** pour réduire le **vendor lock-in**.
- **Finance** modélise le **TCO complet** (*fully burdened*) des options build, buy, automate.
- **FinOps Landscape** (finops.org/landscape) : vue des fournisseurs d'outils et de services ; le Practitioner l'utilise pour suivre les solutions émergentes.

**Exemple de grille pondérée (illustratif)** : notes de 1 à 5, pondération en %.
| Critère | Poids | Natif | Tiers | Interne |
|---|---|---|---|---|
| Functionality (multi-cloud + SaaS) | 30 % | 2 | 5 | 3 |
| Integration complexity (5 = simple) | 20 % | 5 | 3 | 2 |
| Cost (5 = moins cher) | 20 % | 5 | 2 | 3 |
| Scalability | 15 % | 3 | 4 | 3 |
| Sustainability / standards ouverts (FOCUS) | 15 % | 3 | 4 | 4 |
| **Score** | 100 % | **3,5** | **3,7** | **2,95** |

Calcul natif : 0,3×2 + 0,2×5 + 0,2×5 + 0,15×3 + 0,15×3 = 0,6 + 1 + 1 + 0,45 + 0,45 = **3,5** ; tiers : 1,5 + 0,6 + 0,4 + 0,6 + 0,6 = **3,7** ; interne : 0,9 + 0,4 + 0,6 + 0,45 + 0,6 = **2,95**. Le tiers l'emporte de peu : on **documente** la justification et le ROI attendu, puis on compare au réel. Changer les poids (ex. coût à 35 % et functionality à 15 % : natif 3,95, tiers 3,25) peut inverser le résultat : les poids se fixent **avant** la notation, avec les personas.

**Exemple de ROI** : outil à 120 k€/an + 30 k€ d'intégration la première année = 150 k€ ; économies et coûts évités attribuables = 420 k€ → ROI = (420 − 150) / 150 = **180 %**. En Run, on compare ce ROI **projeté** au ROI **réel** à 12 mois.

### Shift left (agir avant que le coût soit engagé)
| Niveau | Forme du shift left (paragraphe Shift-Left de la page) |
|---|---|
| **Crawl** | **Script lancé à la main** qui signale les ressources surdimensionnées |
| **Walk** | Contrôles de coût dans la **CI/CD** : les pull requests affichent le **delta de coût** |
| **Run** | **Application en direct** au moment de la consommation : throttling, chemins de repli (*fallback*), **arrêts planifiés** |

- Nuance : les **critères de maturité** de la même page placent en Walk un **script planifié (ex. chaque nuit) pas encore intégré à la CI/CD** ni aux pull requests. Retenir la progression : **manuel après coup → planifié → dans le pipeline → temps réel**.
- Le shift left existe aussi dans d'autres capabilities : politique appliquée au plus tôt ([03-rules-and-money](03-rules-and-money.md)), responsabilités fixées à la signature du contrat (Intersecting Disciplines, plus bas). Terminologie FinOps : le shift left consiste à intégrer coût, valeur, conception, ownership et mesures de succès **avant** la signature, l'approbation ou le déploiement.

### Maturité Automation, Tools & Services
| Niveau | Critères officiels (paraphrase) |
|---|---|
| **Crawl** | Peu de recueil formel des besoins, décisions **réactives** ; critères d'automatisation flous ; peu d'étude de marché ; peu de personas impliquées ; **pas d'analyse build/buy/automate** ; peu de planification et d'intégration ; peu ou pas de formation ; pas d'évaluation continue ; **script ou dashboard manuel** qui signale le gaspillage **après coup** |
| **Walk** | Processus de besoins **défini et répétable** pour Practitioner, Finance, Engineering, étendu aux autres personas ; étude de marché raisonnable ; **analyse build/buy/automate de base** pour les gros investissements ; **méthode de ROI de base** ; planification plus structurée ; formation de base dans l'onboarding ; évaluation post-implémentation **périodique** ; script **planifié** (ex. chaque nuit) hors CI/CD |
| **Run** | Recueil **continu** des besoins pour toutes les personas ; étude de marché complète, options émergentes comprises ; analyse **détaillée** avec **justification documentée** pour tout investissement important ; méthode de ROI mature, **ROI réel comparé au projeté** ; résultats rapportés aux personas et à Leadership ; formation complète et rafraîchie ; évaluation **continue** face au marché |

### Activités par persona (Automation, Tools & Services)
| Persona | Activités clés |
|---|---|
| **FinOps Practitioner** | Faire contribuer toutes les personas aux besoins ; accompagner implémentation, formation, exploitation ; tenir les critères build/buy/automate et la **méthode de ROI** ; revues post-implémentation ; consigner dérogations, exceptions, impacts ; suivre le **FinOps Landscape** |
| **Engineering** | Exigences techniques, sécurité, conformité ; **estimer l'impact coût** des changements de code et de configuration ; intégrations sûres et interopérables ; données de performance ; faisabilité |
| **Finance** | Contexte et contraintes financières ; budget des outils ; suivi du ROI, signaler les sous-performants ; **TCO complet** des options |
| **Procurement** | **Mène le recueil des besoins fournisseurs** ; négociations et renouvellements ; gestion des fournisseurs ; clauses **données, interopérabilité, standards ouverts, sortie** |
| **Product** | Contexte produit ; feedback sur l'adéquation des outils ; KPIs produit que les outils doivent servir |
| **Leadership** | **Sponsoriser l'adoption** et tenir les personas responsables de l'usage ; aligner la stratégie ; fixer critères de succès, KPIs, attentes de ROI ; prioriser les ressources |

### KPIs et entrées/sorties (Automation, Tools & Services)
- Mesure principale : les solutions tiennent les promesses du **business case** avec un **ROI démontrable** et des critères de succès fixés **au départ**.
- Exemples de KPIs officiels (sans formule) :
  - économies ou coûts évités sur une période vs investissement total ;
  - **coût inactif évité** et actifs récupérés ;
  - dépense **évitée ou redirigée** ;
  - part des personas qui utilisent activement les outils (tendance à la hausse) ;
  - expérience utilisateur (**NPS**, satisfaction) ;
  - résultats des évaluations post-implémentation vs besoins exprimés ;
  - **% des activités manuelles répétables automatisées** ;
  - ***time to value*** des nouveaux outils, en **baisse** avec la maturité.
- Exemple : 40 tâches manuelles répétables recensées, 14 automatisées → **35 %** ; l'objectif est que ce taux augmente.
- **Entrées** : politiques, risques et gouvernance ; exigences de sécurité et conformité ; processus d'achat ; **manques identifiés par les autres capabilities** ; données de [Reporting & Analytics](../03-understand-usage-cost/05-reporting-analytics.md) et de [Data Ingestion](../03-understand-usage-cost/01-data-ingestion.md) ; budgets et attentes de ROI.
- **Sorties** : programmes de formation (vers Education & Enablement) ; **inventaire** des outils et services (vers Practice Operations) ; résultats de ROI ; outils opérationnels dans les Scopes ; **stratégie documentée** et affinée en continu.
- Lien Governance : les **cibles d'automatisation** viennent de Governance, Policy & Risk ([03-rules-and-money](03-rules-and-money.md)).

### La demande « il nous faut un outil »
1. Pas d'achat au jour 1 : sponsor, objectifs et visibilité rapide avec les outils **natifs**.
2. **Inventaire** et **cartographie besoins ↔ capabilities** (Allocation, Reporting & Analytics, Anomaly Management, Rate Optimization…).
3. Grille de critères, comparaison **natif / tiers / interne**, clauses de sortie.
4. Décision **documentée** et ROI projeté ; mesure de l'adoption par persona ; ROI réel à 12 mois.
- Cheat code : **« Sponsor d'abord, outil après »**.

## Intersecting Disciplines

### Coordinate, not prescribe (coordonner, pas commander)
- **Définition (paraphrase)** : permettre l'interaction entre le FinOps et les autres disciplines, frameworks ou équipes IT ; fournir *« a common set of activities to allow FinOps to coordinate »* avec elles.
- La capability **ne dit pas** comment exercer ces disciplines.
- **Toutes les organisations n'ont pas toutes ces disciplines** : parfois le FinOps fait lui-même la **gestion des actifs logiciels**, ou la Finance gère seule l'IT financial management. La capability **n'incite pas** à adopter de nouvelles disciplines ; elle prépare le FinOps à travailler avec celles **qui existent**.
- Pour décider en temps réel sur tout le parc technologique, le FinOps doit comprendre les **objectifs, actions et données détaillées** de chaque discipline : principe *Teams need to collaborate*.
- Les disciplines correspondent aux **Allied Personas** (voir [06-allied-personas](../01-principes-scopes-personas/06-allied-personas.md)).
- Cheat code : **« Intersecting = coordonner, pas commander »**.

### ITAM, ITSM, ITFM et les autres disciplines
| Discipline | Rôle selon la page | Point de contact typique avec le FinOps |
|---|---|---|
| **ITFM** (*IT Financial Management*) | Catégorisation **réflexive** des coûts IT | Taxonomie des coûts, TCO, budget IT |
| **ITAM / SAM** (*IT / Software Asset Management*) | **Valeur et risque contractuels** des actifs logiciels et matériels sur leur cycle de vie | Licences, droits (*entitlements*), **BYOL**, renouvellements |
| **ITSM** (*IT Service Management*) | Délivrer les services IT, exploiter certains systèmes | Catalogue de services, **CMDB**, tickets |
| **IT Security** | Posture de sécurité interne et externe | Exigences, risques de sécurité |
| **Enterprise Architecture** | Standards et stratégie technologique de l'organisation | Services préférés, modernisation |
| **Platform Engineering** | Infrastructure clé délivrant de la valeur de façon constante | Plateformes partagées, coûts partagés |
| **DevOps / SRE** | Implémentation, livraison et exploitation des services | Fiabilité vs coût, automatisation |
| **Portfolio Management** | Regrouper les applications en portefeuilles business | Allocation par portefeuille, priorisation |
| **Sustainability** | Citée dans la définition | Capability dédiée dans Optimize ([05-sustainability](../05-optimize-usage-cost/05-sustainability.md)) |

Repères de terminologie (glossaire FinOps) :
- **ITFM** : *« the oversight of expenditures that drives IT decision making required to deliver IT products and services »*.
- **TBM** (*Technology Business Management*) : version **de marque** de l'ITFM, avec une **taxonomie** des coûts en **Towers, Sub-Towers, Cost Pools** et autres catégories.
- **CMDB** (*Configuration Management Database*) : **référentiel central** des informations sur l'environnement IT ; utile pour enrichir l'allocation (propriétaires, services).
- Licences et SaaS côté optimisation : voir [04-licensing-saas](../05-optimize-usage-cost/04-licensing-saas.md).

### Les 2 volets officiels
| Volet | Activités |
|---|---|
| **Collaborate with appropriate Allied Personas** | Compréhension partagée des objectifs de l'organisation ; aligner les objectifs entre disciplines ; définir responsabilités, enablement et interactions, avec des **objectifs partagés** ; **confirmer avec la direction** responsabilités et résultats attendus |
| **Information and Data Coordination** | Définir les données, ressources et **terminologie partagées (ex. FOCUS)** ; métadonnées clés, accès aux données, résolution, **formats d'échange**, **fréquence de rafraîchissement** ; circuits de décision, canaux de communication et notifications communs |

### Ce que chacun apporte (entrées officielles)
| Source | Entrées |
|---|---|
| **FinOps** | Données de consommation (jeux de données **FOCUS** cost and usage) ; plans et consommation des **engagements** (jeux FOCUS de contrats d'engagement) ; grilles tarifaires ; budgets, monitoring, alertes ; avantages contractuels et licences (ex. **Azure Hybrid Benefit**) ; **standards de tagging** |
| **Allied Personas** | Engagements contractuels et **droits** (*entitlements*) ; rapports d'audit et **inventaires d'actifs** ; référentiel du portefeuille applicatif (propriétaires, demande) ; données ITSM (**catalogue de services, CMDB**, tickets) ; données ITAM (serveurs physiques, cloud, virtuels, hyperviseurs) ; gestion des fournisseurs ; monitoring CPU, RAM, stockage |
| **Finance** | **Plan de comptes**, centres de coût, codes BU, codes d'investissement, codes de site ; modèle d'allocation vers les catégories technologiques ; **grand livre** et fournisseurs ; variables d'analyse (taux d'actualisation ou **WACC**, *hurdle rate*, horizon, taux de main-d'œuvre) ; budgets par compte et période ; **registre des immobilisations** ; politiques (seuils, amortissement, capitalisation) |
| **Organisation** | Structure et données **RH** (taux internes et externes, **ETP**, taux chargés) ; **benchmarks** sectoriels |

### Shift left : la responsabilité fixée à la signature
- Dans cette capability, le shift left consiste à **décider à la signature du contrat** qui possédera plus tard les décisions de **renouvellement, de sortie et de responsabilité de consommation**. Sinon, c'est **celui qui hérite du contrat** qui décide par défaut.
- La page indique que cette capability est le **foyer prévu** du thème *Shift-Left FinOps* dans le framework.

### Maturité Intersecting Disciplines
| Niveau | Critères officiels (paraphrase) |
|---|---|
| **Crawl** | **Lignes de reporting séparées** ; chacun connaît l'autre mais garde sa compréhension et ses responsabilités ; formation et coordination **au besoin** ; propriétaire des renouvellements et sorties **indéfini jusqu'à l'échéance** ; chaque discipline maîtrise ses propres frameworks et données |
| **Walk** | **Structure de reporting partagée** ; vue commune de l'usage et du coût (prévision, budget, reporting, chargeback) ; Allied Personas **consultées régulièrement** (ex. **SAM** impliqué quand le FinOps propose du **BYOL**, qui touche les contrats éditeurs) ; compréhension partagée des données ; renouvellement, sortie et consommation **attribués à la signature** avec Procurement et Finance ; chacun comprend les processus de l'autre |
| **Run** | Disciplines **intégrées** ou dans une même organisation ; **référentiel de données commun** (coût, usage, contexte) pour **TCO et ROI** ; Engineering pèse coût, performance, sécurité, fiabilité… ; outils et processus qui passent à l'échelle ; **outillage commun** ; renouvellements suivis **en continu** contre l'usage et les droits, renégociation ou sortie **avant l'anniversaire du contrat** ; procédures standardisées |

- Règle générale de la page : intégrer le FinOps à **chaque discipline existante**, par consolidation d'équipes, direction commune ou coordination formelle ou informelle ; revoir régulièrement ces interactions, dont l'importance varie dans le temps et selon les Scopes.

### Activités par persona (Intersecting Disciplines)
| Persona | Activités clés |
|---|---|
| **FinOps Practitioner** | Communication et coordination ; relier la dépense aux **autres taxonomies** et au TCO ; **donner accès aux données** aux équipes alliées ; aligner outils, rapports et sources ; valider demande, droits et flexibilité des contrats ; signaler l'usage qui touche d'autres disciplines (licences) |
| **Product** | Combiner les informations pour concevoir ; **TCO** des décisions ; appliquer la gouvernance dans sa BU |
| **Finance** | Intégrer ces informations au budget et à la prévision ; identifier les coûts dans le système comptable ; vérifier les modèles de coût ; TCO et ROI |
| **Procurement** | Choisir le mode d'achat ; enregistrer les contrats ; obtenir l'accès des Allied Personas aux données de coût ; **définir renouvellement, sortie, responsabilité de consommation** ; projeter l'usage par type de licence |
| **Engineering** | Tenir compte des licences et plateformes disponibles ; **taguer** correctement ; TCO avec FinOps et alliés ; allouer aux applications, produits, capacités |
| **Leadership** | Organiser les disciplines pour qu'elles collaborent ; direction stratégique ; **autorité d'escalade finale** ; responsable des prévisions, budgets, TCO et ROI |
| **Allied Personas** | Apporter contexte ; gérer la **position de licences** avec les données FinOps ; TCO cloud (coûts directs, main-d'œuvre indirecte, outils, SaaS, licences) ; aligner outils et rapports |

### KPIs Intersecting Disciplines
- **Indicateurs universels** : **reporting cohérent** (mêmes sources, mêmes résultats) ; **politique coordonnée** (consultation mutuelle avant de changer une politique, une gouvernance ou un outil) ; **contexte business** (KPIs, OKR, seuils d'écart).
- **Mesures propres aux disciplines** : **conformité des licences**, **optimisation des licences** (moins de licences sous-utilisées ou inutilisées), sécurité et risque.
- **Exemples de KPIs** : % ou nombre de licences disponibles par catégorie ; % d'applications migrées ; baisse des coûts de support des licences on-prem ; **% de ressources taguées** ; % des coûts conformes à la politique de tagging ; % des coûts sur des ressources **non allouées** ou **non taguées**.
- Exemple : 1,8 M€ de dépense mensuelle, 1,35 M€ conforme à la politique de tagging → **75 %** ; 0,27 M€ non tagués → **15 %**.

## Mise en pratique

### Automatisations FinOps typiques (pratique courante)
| Automatisation | Capability servie | Shift left ? |
|---|---|---|
| Arrêt planifié des environnements dev/test hors heures | Usage Optimization | Oui (Run : au moment de la consommation) |
| Contrôle de tags au déploiement (policy-as-code) | Allocation, Governance | Oui |
| Delta de coût affiché dans la pull request | Planning & Estimating | Oui (Walk) |
| Alerte d'anomalie envoyée au propriétaire | Anomaly Management | Non (détection après coup, mais rapide) |
| Chargement mensuel du fichier de chargeback | Invoicing & Chargeback | Non |
| Rapport nocturne des ressources inutilisées | Usage Optimization | Non (Walk : planifié, hors CI/CD) |

### Cadrer un service professionnel
- Avant : **périmètre, livrables, critères de succès** écrits (volet *Implement and Operationalize*).
- Pendant : binôme interne, documentation, ateliers de transfert.
- Après : **capture du savoir** (playbooks, scripts, procédures) pour que la valeur survive à la mission ; formation des personas pour éviter la dépendance.

### Coordination FinOps × ITAM : le cas BYOL
Contexte (fictif) : le FinOps propose d'utiliser des licences Windows Server existantes sur des VM cloud (**BYOL**, avantage du type *Azure Hybrid Benefit*) pour réduire le coût de 200 VM.
1. **Consulter le SAM/ITAM** avant de décider (critère Walk) : les droits (*entitlements*) disponibles, les conditions de l'éditeur, l'impact sur les contrats existants.
2. **Partager les données** : FinOps fournit l'inventaire des VM et leur consommation ; ITAM fournit la position de licences.
3. **Terminologie commune** : mêmes identifiants de ressources et de contrats, même fréquence de rafraîchissement (volet *Information and Data Coordination*).
4. **Décision** selon le circuit commun ; ITAM met à jour la position de licences, FinOps suit l'économie réalisée.
5. **Responsabilité** : qui suit la conformité dans le temps et qui décide au renouvellement, fixé **dès maintenant** (shift left).
- Ce qu'il ne faut pas faire : activer le BYOL sans ITAM (risque de **non-conformité de licences**, catégorie *Compliance* de Governance, Policy & Risk).

### Coordination FinOps × ITFM
- L'ITFM classe les coûts selon sa taxonomie (ex. towers TBM) ; le FinOps alloue selon les tags et les Scopes.
- Il faut une **table de correspondance** entre catégories FinOps et taxonomie ITFM, et une source de données commune ; sinon deux rapports donnent deux chiffres différents (KPI *consistent reporting*).
- Invoicing & Chargeback renvoie vers Intersecting Disciplines la manière dont les extraits financiers IT doivent allouer ou catégoriser les coûts.

## Tableaux de comparaison / de décision
| Indice dans la question | Capability |
|---|---|
| Build or buy d'un outil FinOps, critères de sélection, ROI d'un outil, prestataire | **Automation, Tools & Services** |
| Script, CI/CD, delta de coût dans la pull request, throttling | **Automation, Tools & Services** (shift left) |
| ITAM, SAM, licences, BYOL, CMDB, ITSM | **Intersecting Disciplines** |
| TBM, towers, cost pools, ITFM | **ITFM** (allied), coordonnée via **Intersecting Disciplines** |
| Clause de sortie, accès aux données dans un contrat d'outil | **Procurement** dans Automation, Tools & Services |
| Politique qui définit ce qu'on automatise | Governance, Policy & Risk ([03-rules-and-money](03-rules-and-money.md)) |

| Situation | Réponse type |
|---|---|
| Mono-cloud, démarrage | Outils **natifs** d'abord |
| Multi-cloud + SaaS + data platform | Probablement un **tiers**, mais l'analyse documentée tranche |
| L'équipe dépend entièrement d'un cabinet | Capitaliser le savoir, former les personas |
| ITAM gère déjà les droits de licence | **Coordonner**, partager les données, ITAM garde son rôle |
| Pas d'équipe ITAM | Le FinOps peut couvrir le SAM ; ne pas imposer de créer la discipline |
| Contrat qui arrive à échéance sans propriétaire | Signe de **Crawl** ; viser l'attribution **à la signature** (Walk) |

### Reconnaître le niveau de maturité dans un énoncé
| Phrase de l'énoncé | Capability | Niveau |
|---|---|---|
| « Tool decisions are made reactively with limited information » | Automation, Tools & Services | Crawl |
| « A manually run script flags waste after the fact » | Automation, Tools & Services | Crawl |
| « Basic build/buy/automate analysis for significant investments » | Automation, Tools & Services | Walk |
| « A nightly check runs but is not integrated into CI/CD » | Automation, Tools & Services | Walk |
| « Actual ROI is compared against projections » | Automation, Tools & Services | Run |
| « Renewal and exit ownership undefined until the contract nears expiry » | Intersecting Disciplines | Crawl |
| « SAM is consulted when FinOps proposes BYOL » | Intersecting Disciplines | Walk |
| « Accountability assigned at contract signature » | Intersecting Disciplines | Walk |
| « Common data repository supports TCO and ROI analysis » | Intersecting Disciplines | Run |
| « Renegotiation or exit triggered before the contract anniversary » | Intersecting Disciplines | Run |

### Cheat codes de la paire
- **« FFIC-SS »** : Functionality, Fit (intégration), Investment (coût), Capacity (scalabilité), Sustainability, Standards ouverts.
- **« Natif, Tiers, Interne : on documente »** : jamais de choix par défaut.
- **« Après coup → planifié → pipeline → temps réel »** : progression du shift left outillé.
- **« Intersecting = coordonner, pas commander »**.
- **« Signature = qui renouvelle, qui sort »** : le shift left des contrats.

## Pièges d'examen
- « Commencer par acheter l'outil le plus complet » → **faux** : objectifs, inventaire, cartographie des besoins d'abord.
- « Toujours construire son propre outil » (ou « toujours acheter ») → **faux** : décision **documentée** selon des critères.
- « Un service professionnel peut remplacer durablement l'équipe » → **faux** : risque de dépendance, il faut capter le savoir.
- « Le shift left consiste à analyser les coûts après le déploiement » → **faux** : signal ou blocage **avant** que le coût soit engagé.
- « Le FinOps doit imposer ses processus à ITAM, ITSM » → **faux** : il **coordonne**.
- « Il faut créer une équipe ITAM si elle n'existe pas » → **faux** : la capability n'incite pas à adopter de nouvelles disciplines.
- « Le FinOps ne concerne que le cloud, donc pas les licences » → **faux** : les Scopes couvrent SaaS, licences, data center.
- « TBM est une capability FinOps » → **faux** : c'est une version de marque de l'**ITFM**, discipline alliée.
- « En Run, chaque discipline garde ses propres données » → **faux** : **référentiel commun** pour TCO et ROI.
- Ancien nom *FinOps Tools & Services* ou *FinOps & Intersecting Frameworks* → traduire avec le tableau.

## Questions flash
1. Quelle est la différence entre FinOps Tool et FinOps Automation Solution ?
<details><summary>Réponse</summary>

Un Tool est un logiciel qui active une ou plusieurs capabilities ; une Automation Solution est un script, workflow ou appel d'API qui automatise une activité répétable.
</details>

2. Quels sont les 3 volets d'Automation, Tools & Services ?
<details><summary>Réponse</summary>

Develop a Strategy, Evaluation and Selection, Implement and Operationalize.
</details>

3. Quels critères d'évaluation la page cite-t-elle ?
<details><summary>Réponse</summary>

Functionality, integration complexity, cost, scalability, sustainability ; plus l'alignement sur les capabilities, l'interopérabilité et les standards ouverts.
</details>

4. Quelles options compare-t-on lors de la sélection ?
<details><summary>Réponse</summary>

Outils natifs du fournisseur, solutions commerciales tierces et automatisation interne, avec une recommandation documentée.
</details>

5. Comment Procurement limite-t-il le vendor lock-in ?
<details><summary>Réponse</summary>

En faisant figurer dans les contrats l'accès aux données, l'interopérabilité, les standards ouverts et des stratégies de sortie.
</details>

6. Quel marqueur distingue le Run d'Automation, Tools & Services ?
<details><summary>Réponse</summary>

Analyse build/buy/automate détaillée avec justification documentée, ROI réel comparé au projeté, évaluation continue face au marché.
</details>

7. Citez 5 disciplines connexes listées par Intersecting Disciplines.
<details><summary>Réponse</summary>

Parmi : ITFM, ITAM/SAM, ITSM, IT Security, Enterprise Architecture, Platform Engineering, DevOps/SRE, Portfolio Management (et Sustainability).
</details>

8. Quels sont les 2 volets d'Intersecting Disciplines ?
<details><summary>Réponse</summary>

Collaborate with appropriate Allied Personas ; Information and Data Coordination.
</details>

9. Qu'est-ce que le shift left dans Intersecting Disciplines ?
<details><summary>Réponse</summary>

Décider **à la signature** du contrat qui possédera les décisions de renouvellement, de sortie et de responsabilité de consommation.
</details>

10. Qu'apporte la Finance à la coordination entre disciplines ?
<details><summary>Réponse</summary>

Plan de comptes et codes, modèle d'allocation, grand livre, variables financières (WACC, hurdle rate), budgets, registre des immobilisations, politiques financières.
</details>

## Sources
Contenu FinOps Foundation sous licence CC BY 4.0, paraphrasé.
- https://www.finops.org/framework/capabilities/automation-tools-services/ — définitions (Tool, Automation Solution, Professional Service, Shift-Left), 3 volets, critères, mises en garde, maturité, personas, KPIs, entrées/sorties, FinOps Landscape
- https://www.finops.org/framework/capabilities/intersecting-disciplines/ — définition, liste des disciplines, posture de coordination, 2 volets, shift left à la signature, maturité, personas, KPIs, entrées, ancien nom
- https://www.finops.org/insights/2026-finops-framework/ — renommage FinOps Tools & Services → Automation, Tools & Services
- https://www.finops.org/assets/terminology/ — ITFM, TBM (Towers, Sub-Towers, Cost Pools), CMDB, Shift Left
- https://www.finops.org/framework/domains/manage-finops-practice/ — objectifs du domaine (outils et services alignés sur les Scopes)
