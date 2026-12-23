# Définition, principes, scopes et personas
> FinOps Certified Practitioner · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-01)

## Le principe
- **En une phrase :** le FinOps maximise la valeur de la technologie : chaque équipe possède son usage, une fonction centrale outille et pilote l'achat des engagements (Procurement négocie les contrats), tous décident ensemble.
- **L'image à retenir :** une copropriété. Chaque locataire règle son chauffage (l'usage), le syndic achète le gaz en gros pour tout l'immeuble (les taux), l'assemblée vote les travaux selon ce qu'ils rapportent (la valeur).
- **La question à se poser à l'examen :** « Qui consomme, qui achète, qui décide ? » puis « Cette réponse vise-t-elle la valeur, ou seulement une facture plus basse ? »

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| « Le but est de réduire la facture » | Faux : **maximiser la valeur business** (la définition ne parle pas de coût) |
| Les ingénieurs ne voient le coût qu'après la mise en production | Principe 3 **Everyone takes ownership** (coût = *first-class metric*) |
| Rapports à M+6 semaines, réservés au CFO, chiffres discordants | Principe 4 **Data accessible, timely, accurate** |
| Chaque équipe achète ses réservations, économies d'échelle perdues | Principe 5 **Enabled centrally** : le FinOps central mène, avec Procurement et Leadership |
| VM la moins chère partout, latence et conversion dégradées | Principe 2 **Business value** (arbitrage coût, qualité, vitesse) |
| Capacité figée sur le pic, budget annuel jamais révisé | Principe 6 **Variable cost model** (just-in-time, planification agile) |
| Finance et ingénieurs en silos | Principe 1 **Teams need to collaborate** |
| « Combien dépense-t-on en IA ? » | **Five whys** d'abord, puis éventuellement un scope (la décision avant le rapport) |
| Découpage par compte, abonnement ou fournisseur | Pas un scope : un scope suit une **décision business** |
| Rightsizing, extinction, anomalie à investiguer | **Engineering** (propriétaire de l'usage) |
| Négocier un contrat ; auditer des licences | **Procurement** (contrat) ; **ITAM** (inventaire, conformité) |
| Fournir le côté valeur des unit economics | **Product** |
| Petite équipe centrale, des dizaines d'équipes réticentes | Programme **FinOps Champions** (spokes informels) |
| Démarrage avec besoin de gouvernance forte | **Centralized** (toute taille, toute maturité) |
| Standards communs + vitesse locale des équipes | **Hub and spoke** (maturité *medium to high*) |

## Fiches détaillées par sujet
- [Définition officielle du FinOps](01-principes-scopes-personas/01-definition.md) — texte actuel (2026), ce que le cloud a changé dans l'IT, valeur plutôt qu'économies, historique 2021 → 2026
- [Les six FinOps Principles](01-principes-scopes-personas/02-six-principes.md) — chaque principe mot pour mot avec toutes ses puces, symptômes de violation, renommages 2025, calculs
- [FinOps Scopes](01-principes-scopes-personas/03-scopes.md) — définition 2026, decision context, Five whys, exemple de scope IA, chevauchement et cycle de vie
- [Technology Categories](01-principes-scopes-personas/04-technology-categories.md) — les 7 catégories, les 5 pages dédiées, considérations et KPIs chiffrés, FOCUS et virtual currencies
- [Core Personas](01-principes-scopes-personas/05-core-personas.md) — les 6 personas : primary goal, responsabilités, objectifs, challenges, KPIs, bénéfices, exécutifs
- [Allied Personas](01-principes-scopes-personas/06-allied-personas.md) — ITAM, ITFM, ITSM, Security, Sustainability et la capability Intersecting Disciplines
- [Modèles d'équipe FinOps](01-principes-scopes-personas/07-team-models.md) — Centralized, Distributed, Hub and spoke, rôles, rattachement, sponsor, FinOps Champions

## Ce qu'il faut maîtriser

### Définition officielle (version actuelle)
- *"FinOps is an operational framework and cultural practice which maximizes the business value of technology, enables timely data-driven decision making, and creates financial accountability through collaboration between engineering, finance, and business teams."*
- Découpage : **quoi** = *operational framework* + *cultural practice* · **but** = la **business value** · **comment** = décisions **timely** et **data-driven** · **résultat** = **financial accountability** · **moyen** = **collaboration** engineering + finance + business.
- « Réduire les coûts » n'apparaît pas : une bonne réponse parle de **valeur**, de **collaboration**, d'**accountability**.
- Pourquoi le FinOps existe : **le cloud a changé l'IT**. Les achats se sont **décentralisés** (un ingénieur lance une ressource sans passer par Procurement), le coût est devenu **variable** et constaté après coup, tout va **plus vite**, et les **ingénieurs** engagent désormais l'argent de l'entreprise. Détail : [Définition](01-principes-scopes-personas/01-definition.md).

### Les 6 principes (Principles)
Les principes ne sont **pas classés** (*in no particular order*) : le numéro suit l'ordre d'affichage. Texte intégral, puces officielles et calculs : [Six principes](01-principes-scopes-personas/02-six-principes.md).

| # | Principe (EN officiel) | Idée clé | Indice dans l'énoncé (violation) |
|---|---|---|---|
| 1 | **Teams need to collaborate** | Finance, tech, produit et dirigeants gèrent ensemble chaque catégorie, à son rythme | Silos ; Finance découvre la facture sans parler aux ingénieurs |
| 2 | **Business value drives technology decisions** | Unit economics plutôt que dépense agrégée ; arbitrage coût / qualité / vitesse ; scopes | « Plus petite VM partout » et la conversion baisse ; pilotage de la seule dépense totale |
| 3 | **Everyone takes ownership for their technology usage** | Responsabilité *pushed to the edge* ; coût = *first-class metric* dès le SDLC | « Le coût, c'est le problème de la Finance » ; coût vu après la mise en production |
| 4 | **FinOps data should be accessible, timely, and accurate** | Données partagées dès qu'elles existent, feedback rapide, FOCUS, benchmark qui *celebrates wins* | Rapports tardifs, réservés à la direction, chiffres discordants |
| 5 | **FinOps should be enabled centrally** | Une fonction centrale diffuse les bonnes pratiques, parle à la direction et centralise rate, commitment et discount optimization | Chacun achète ses réservations ; personne ne diffuse les bonnes pratiques |
| 6 | **Take advantage of the variable cost model of the cloud** | Décider selon le modèle de coût de chaque catégorie : just-in-time, planification agile, ajustements continus | Capacité figée pour le pic ; budget statique ; grands nettoyages ponctuels |

> Tension clé : **principe 3** (usage décentralisé) **+ principe 5** (enablement centralisé). Le central gère les *taux* (rates, commitments, remises), les équipes gèrent leur *usage*.

### FinOps Scopes et Technology Categories
- **Scope** : *"a defined segment of spending across technology categories, aligned to business constructs"* (produit, cost center, environnement). Il fixe le **contexte de décision** : quelles **personas**, quelles **capabilities**, quels **domains** définissent le succès.
- Un scope naît d'une **question de Leadership** creusée avec les ***Five whys***. Il reste ***few, simple, and purposeful***, il est **situationnel** (il s'éteint quand l'objectif est atteint) et **pas forcément exclusif** : un usage partagé est exclu d'un scope, ou gardé en documentant son effet sur la variance du forecast. Détail : [Scopes](01-principes-scopes-personas/03-scopes.md).
- **Technology categories** : *"types of technology through which organizations consume and spend on IT resources"*. La page d'accueil en affiche **7** (liste ouverte) : Public Cloud, Private Cloud, Data Center, SaaS, Licenses, Data Platform (page dédiée : *Data Cloud Platforms*), AI ; **5** ont une page dédiée (pas Private Cloud ni Licenses). Détail : [Technology Categories](01-principes-scopes-personas/04-technology-categories.md).
- **Scope ≠ catégorie** : la catégorie est le *what* (la technologie), le scope le *why* (la décision business). Public Cloud, SaaS et Data Center étaient les premiers « scopes » en 2025 ; ce sont aujourd'hui des catégories.

### Personas
- Une persona est un **groupe de parties prenantes**, pas un poste ; une personne peut en cumuler plusieurs. Toutes pratiquent le FinOps, pas seulement l'équipe FinOps.
- **Core** (*"always be involved"*) : les 6 ci-dessous. Détail (objectifs, challenges, KPIs, exécutifs) : [Core Personas](01-principes-scopes-personas/05-core-personas.md).

| Persona | Primary goal (résumé) | Signe distinctif à l'examen |
|---|---|---|
| **FinOps Practitioner** | Culture d'accountability et décisions fondées sur les données | Fait le pont, éduque, mène les fonctions centrales |
| **Engineering** | Équilibrer coût, vitesse et qualité | Possède l'usage : rightsizing, extinction, anomalies |
| **Finance** | Budgéter, prévoir et rapporter avec précision | Budget, forecast, showback/chargeback, factures, *unallocated spend* |
| **Product** | Mettre vite sur le marché à un prix prévisible | Côté **valeur** des unit economics ; go/no-go |
| **Procurement** | Créer de la valeur dans les relations fournisseurs | Contrats, programmes de remises et de volume, suivi des licences |
| **Leadership** | Aligner les investissements technologiques sur les objectifs | Fixe les objectifs, arbitre, sponsorise et finance l'équipe FinOps |

- **Allied** (*"not directly involved"*, présentes seulement si la discipline existe, coordonnées par la capability **Intersecting Disciplines**) : **ITAM** (inventaire, licences), **ITFM** (catégoriser la dépense IT, TCO, ROI ; sinon la Finance le fait), **ITSM/ITIL** (SLA vs coût), **Security** (anomalies, IAM), **Sustainability** (impact environnemental). Détail : [Allied Personas](01-principes-scopes-personas/06-allied-personas.md).

### Qui possède quoi ? (table de décision pour les scénarios)

| Situation | Persona responsable (R) | Contribuent / consultés |
|---|---|---|
| Rightsizing, extinction des ressources inutilisées, choix d'architecture | **Engineering** | FinOps Practitioner (recommandations) |
| Achat centralisé de réservations / savings plans (rate optimization) | **Le FinOps central (l'équipe FinOps) mène, avec Procurement et Leadership** | Finance (prépaiement, budget, amortissement), Engineering (prévision d'usage) |
| Négociation d'un accord d'entreprise ou d'un contrat SaaS | **Procurement** | FinOps (données d'usage prévu), Finance |
| Budget, forecast, rapprochement des factures, CapEx/OpEx | **Finance** | FinOps Practitioner |
| Définir la métrique de valeur d'un unit cost (par client, par commande) | **Product** | Engineering (coût), Finance |
| Fixer les objectifs, arbitrer les priorités, financer l'équipe FinOps | **Leadership** | FinOps Practitioner (données, recommandations) |
| Définir la politique de tagging, les rapports, la formation | **FinOps Practitioner** | Engineering applique les tags |
| Investiguer une anomalie de coût | **Engineering** (propriétaire de l'environnement) | FinOps détecte ; Security si suspicion de compromission |
| Audit de conformité des licences, inventaire d'actifs | **ITAM** | Procurement, FinOps |
| Arbitrer SLA vs coût d'un service IT | **ITSM** | Engineering, Product |
| Mesurer les émissions carbone du cloud | **Sustainability** | FinOps, Engineering |

> Réflexe : **« qui consomme ? » → Engineering** · **« qui achète ? »** → un **contrat** à négocier → **Procurement** ; des **engagements** (réservations, savings plans) → **le FinOps central**, avec Procurement et Leadership · **« qui prévoit et compte ? » → Finance** · **« qui définit la valeur ? » → Product** · **« qui décide et finance ? » → Leadership** · **« qui fait le lien et éduque ? » → Practitioner**.

### Équipe FinOps : modèles, champions, culture
- « FinOps team » est un terme **inclusif** : équipe centrale unique, équipe **entièrement virtuelle** (comité souvent Finance + Engineering), **hub and spoke**, ou équipe nommée *Cloud Center of Excellence*, *Technology Business Office*, *Platform Engineering*.
- Tableau officiel (*Building FinOps Teams*), présenté comme une *guidance*, pas un modèle prescriptif :

| Modèle | Où sont les practitioners ? | Taille | Maturité | Complexité | *Best for* |
|---|---|---|---|---|---|
| **Centralized** | Toute l'équipe dans une seule fonction | Any | Any | Any | Construire une pratique, gouvernance forte |
| **Distributed** | Intégrés dans finance, produit, engineering, et rattachés à ces équipes | Large | Any | Complex | Décisions rapides, processus flexibles |
| **Hub and spoke** | Hub central + practitioners intégrés, en **ligne pointillée** vers le hub | Medium to large | Medium to high | Complex or growing | Équilibrer contrôle central et vitesse locale |

- Le Framework ne décrit **aucune progression officielle** entre ces modèles (pas de « virtuel = Crawl, central = Walk, hub = Run ») : on choisit selon la taille, la maturité et la complexité.
- State of FinOps 2026 : **60 %** de *centralized enablement teams*, **21 %** de hub and spoke ; **78 %** des pratiques rattachées au CTO/CIO, **8 %** au CFO. Règle : rattacher à l'exécutif responsable de l'**investissement technologique**, avec un **sponsor exécutif** engagé.
- **FinOps Champions** (définition formelle, finops.org) : des personnes de l'organisation qui occupent des **rôles voisins du FinOps** (Finance, Engineering, ITAM ou autres équipes) et qui ont été **sélectionnées pour participer à un programme formel** de champions. Le rôle s'ajoute à leur poste (extension logique, pas un temps plein) ; ils étendent la portée d'une équipe centrale comme **spokes informels** et sont utiles **à toute maturité**.
- Culture : accountability partagée sans chasse aux coupables, données ouvertes, benchmark interne qui célèbre les réussites, éducation continue. Rôles, maturité de *FinOps Practice Operations* et exemples réels : [Modèles d'équipe](01-principes-scopes-personas/07-team-models.md).

### Ancien terme → terme actuel (l'examen peut utiliser les deux)

| Ancien terme | Terme actuel | Quand / statut |
|---|---|---|
| *"…cloud financial management discipline…"* (2021) puis *"…business value of **cloud**…"* (déc. 2023) puis ajout de *"and technology"* (2025) | *"…maximizes the business value of **technology**…"* | 2026 (Framework 2026, mars 2026) |
| Reports should be accessible and timely | FinOps data should be accessible and timely → **FinOps data should be accessible, timely, and accurate** | 1re forme : livre *Cloud FinOps* 1re éd. (source secondaire) ; « accurate » ajouté en 2025 |
| A centralized team drives FinOps | **FinOps should be enabled centrally** | 2025 |
| Decisions are driven by business value of cloud | **Business value drives technology decisions** | 2025 |
| Everyone takes ownership for their cloud usage | **Everyone takes ownership for their technology usage** | 2025 |
| Teams need to collaborate · Take advantage of the variable cost model of the cloud | inchangés | — |
| Executive(s) | **Leadership** | 2024 |
| Engineering & Operations | **Engineering** | 2024 |
| Business/Product Owner(s) | **Product** | 2024 |
| Finance, Procurement, FinOps Practitioner | inchangés | 2024 |
| (personas sans regroupement) | **Core** et **Allied** ; Allied = Sustainability, ITAM, Security, ITFM/TBM, ITSM/ITIL | 2024 |
| Scopes 2025 = **Public Cloud, SaaS, Data Center** (« segment of technology-related spending ») | Ce sont désormais des **Technology Categories** ; un scope = un segment aligné sur une **construction business** | 2025 → restructuration 2026 |
| Understand **Cloud** Usage & Cost · Optimize **Cloud** Usage & Cost | **Understand Usage & Cost** · **Optimize Usage & Cost** | 2025 |
| Organizational Alignment | **Manage the FinOps Practice** | 2024 |
| Cloud Policy & Governance → Policy & Governance | **Governance, Policy & Risk** | 2025 → 2026 |
| Establishing a FinOps Decision & Accountability Structure ; Establishing FinOps Culture | Remplacées par **FinOps Practice Operations** (la page actuelle renvoie aux deux anciennes pages) | Framework actuel |
| Cloud Center of Excellence, Cloud Business Office | toujours employés comme noms d'équipe FinOps | — |

## Mind map
```mermaid
mindmap
  root((FinOps Fondations))
    Definition
      Maximize business value
      Timely data driven decisions
      Financial accountability
      Cloud changed IT
    Six Principles
      Teams collaborate
      Business value drives
      Everyone takes ownership
      Data accessible timely accurate
      Enabled centrally
      Variable cost model
    Scopes
      Business decision not infra
      Five whys first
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
      Procurement negotiates contracts
      Leadership sets goals
    Allied Personas
      ITAM licenses
      ITFM IT spend categories
      ITSM service levels
      Security anomalies
      Sustainability carbon
    Team Models
      Centralized any size
      Distributed large complex
      Hub and spoke medium to high
      Champions formal program
```

## Cheat codes
- **« Ces Bons Outils Donnent Ces Valeurs »** → **C**ollaborate · **B**usiness value · **O**wnership · **D**ata accessible · **C**entrally enabled · **V**ariable cost model.
  Les 6 principes dans l'ordre d'affichage (pas de hiérarchie officielle).
- **« 3P qui FÊLent »** → **P**ractitioner, **P**roduct, **P**rocurement + **F**inance, **E**ngineering, **L**eadership.
  Les 6 core personas.
- **« 3 IT + 2 S »** → ITAM, ITFM, ITSM + Security, Sustainability.
  Les 5 allied personas : tout ce qui commence par « IT » ou « S » est *allied*.
- **« Le syndic achète le gaz en gros, chaque locataire règle son chauffage »** → central = taux (achat des engagements), local = usage ; Procurement négocie les contrats.
  Réconcilie les principes 3 (ownership) et 5 (enabled centrally).
- **« La catégorie dit quoi, le scope dit pourquoi »** → si la réponse découpe par fournisseur, compte ou abonnement, ce n'est pas un scope.
  Un scope suit une décision business et peut traverser plusieurs catégories.
- **« Là où ça tourne, ce qu'on loue, ce qui calcule »** → Public Cloud, Private Cloud, Data Center · SaaS, Licenses · Data Platform, AI.
  Les 7 catégories technologiques en trois familles.
- **« Le château, les colons, la roue de vélo »** → Centralized (tout sous un toit) · Distributed (chacun chez son hôte, sans hub) · Hub and spoke (un moyeu et des rayons en pointillé).
  Les trois structures d'équipe ; les champions sont des rayons « informels » ajoutés au château.
- **« Le cloud de 2025 a perdu son nuage »** → dans les principes et les domaines, « cloud » est devenu « technology » ou a disparu, sauf dans le principe 6.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 6 | Principes, sans ordre d'importance | « Ces Bons Outils Donnent Ces Valeurs » |
| 2019 → 2025 | Création des principes → première reformulation (4 principes sur 6) | Les principes 1 et 6 n'ont jamais changé |
| 2021 · déc. 2023 · 2025 · mars 2026 | Versions de la définition : *discipline* → *value of cloud* → *and technology* → *value of technology* | Le nuage disparaît pas à pas |
| 6 | Core personas | « 3P qui FÊLent » |
| 5 | Allied personas | « 3 IT + 2 S » |
| 2024 | Renommage des personas (Executive → Leadership…) et regroupement Core / Allied | — |
| 7 (+) | Technology categories de la page d'accueil, liste ouverte | Trois familles 3 + 2 + 2 |
| 5 | Catégories avec une page dédiée (pas Private Cloud ni Licenses) | — |
| 3 (+) | Exemples de scopes de la page d'accueil : Custom, Product, Cost Center | — |
| 4 · 22 | Domaines et capabilities du Framework | — |
| 60 % · 21 % | *Centralized enablement teams* · hub and spoke (State of FinOps 2026) | Le centralisé domine |
| 78 % · 8 % | Pratiques rattachées au CTO/CIO · au CFO | Rattacher à l'investissement technologique |
| 8 à 10 | Practitioners en moyenne pour 100 M$ ou plus de dépense gérée (+ 3 à 10 prestataires) | — |
| 3 | Structures d'équipe : Centralized, Distributed, Hub and spoke | Château, colons, roue de vélo |

## Pièges d'examen
- « Le but du FinOps est de réduire la facture cloud » → **faux** : le but est de **maximiser la valeur business**. Réduire est un moyen parmi d'autres.
- « L'équipe FinOps est responsable des coûts de chaque équipe » → **faux** : *everyone takes ownership* ; le central **enable**, il ne possède pas l'usage.
- « Enabled centrally = toutes les décisions sont prises par l'équipe centrale » → **faux** : seules les fonctions à économies d'échelle (rate, commitments, remises) sont centralisées, et le FinOps central les mène avec Procurement et Leadership ; les décisions d'architecture et d'usage sont **décentralisées**.
- « Le cloud a simplifié le contrôle des achats » → **faux** : il les a **décentralisés** (un ingénieur dépense sans bon de commande), d'où le besoin d'accountability.
- « Le FinOps ne concerne que le public cloud » → **faux** : SaaS, AI, Data Platform, licences, private cloud et data center sont couverts.
- « Un scope = un compte, un abonnement ou un fournisseur » → **faux** : un scope suit un **besoin de décision business** et peut traverser plusieurs catégories.
- « Les scopes sont mutuellement exclusifs » → **faux** : un usage peut appartenir à plusieurs scopes.
- Vieille question : « les FinOps Scopes sont Public Cloud, SaaS et Data Center » → c'était la version **2025**. Aujourd'hui, ce sont des **technology categories**. Choisis la réponse la plus cohérente avec le reste des options.
- « Security / ITAM sont des core personas » → **faux** : ce sont des **allied personas**. Procurement et Product, eux, sont **core**.
- « Une persona = un poste précis » → **faux** : c'est un groupe de parties prenantes ; une personne peut cumuler plusieurs personas.
- « Les principes sont classés par ordre d'importance » → **faux** : ils se lisent comme un tout.
- Principe 6 « variable cost model » ≠ « tout passer en à la demande » : il s'agit de **décider en fonction du modèle de coût** (just-in-time, planification agile, ajustements continus). Acheter des engagements reste compatible.
- « Le FinOps doit être rattaché au CFO » → **pas de règle** : il est rattaché à l'exécutif responsable de l'investissement technologique, le plus souvent CTO/CIO.
- « Une équipe virtuelle, c'est le niveau Crawl ; le hub and spoke, le niveau Run » → **faux** : aucune progression officielle. Le tableau officiel donne Centralized pour **toute** maturité et Hub and spoke pour une maturité **medium to high**.
- « Les champions sont des volontaires informels » → **faux** : ils sont **sélectionnés** dans un **programme formel**, en plus de leur poste.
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
- **Symptôme 2** : le FinOps central (l'équipe FinOps) mène l'achat centralisé, avec Procurement (contrat) et Leadership (soutien à l'achat central) ; Finance (prépaiement, amortissement) et Engineering Data (prévision d'usage) contribuent.
- **Symptôme 4** : Leadership (CTO, arbitrage), Product (valeur : conversion), Engineering (R, rightsizing raisonné), FinOps Practitioner (données, unit cost par commande).
- **Symptôme 6** : Leadership (pose la question), FinOps Practitioner (R, définit le scope), Product et Engineering IA, Finance.
- **Symptôme 7** : Procurement (R, contrat), **ITAM** (allied, inventaire et usage des licences), FinOps Practitioner (données SaaS), Finance.

**Q3 — Modèle d'équipe**
- **À 6 mois** : équipe **centralized enablement** (lead + 1–2 analystes, appui virtuel Finance et Engineering), rattachée au **CTO**, plus un **programme FinOps Champions** (1 champion pour 2–3 équipes produit, choix de l'organisation). Le tableau officiel le donne pour toute taille et toute maturité, et *best for* les organisations qui construisent une pratique ou ont besoin de gouvernance.
- **À 18 mois** : **hub and spoke** (practitioners intégrés dans le domaine Data et le domaine e-commerce, ligne pointillée vers le hub) **si** la maturité atteint le niveau *medium to high* et que la complexité grandit. Ce n'est pas une étape obligée : rester centralisé avec des champions reste valable.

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
- https://www.finops.org/framework/capabilities/finops-practice-operations/ (liens vers les anciennes pages *Decision & Accountability Structure* et *FinOps Culture*)
- https://www.finops.org/framework/capabilities/rate-optimization/ (le FinOps central pilote les achats de remises ; Procurement gère les programmes négociés ; Leadership soutient l'achat central)
- https://www.finops.org/community/finops-book/ et https://www.finops.org/wg/forecasting-cloud-costs/ (ce que le cloud a changé : achats par les ingénieurs, dépense variable)
- https://www.finops.org/wg/building-finops-teams-roles-structures-career-paths/
- https://www.finops.org/wg/what-is-a-finops-champions-program/
- https://www.finops.org/assets/terminology/
- https://www.finops.org/insights/2025-finops-framework/ (changements 2025 : principes, scopes, domaines)
- https://www.finops.org/insights/2024-finops-framework/ (changements 2024 : personas, domaines)
- https://www.finops.org/insights/changes-to-finops-definition/ (définitions 2021 et 2023)
- https://techcommunity.microsoft.com/discussions/finops/key-2024-changes-to-the-finops-framework/4093916 (source secondaire sur les allied personas 2024 : voir « Points non confirmés » de la fiche [Allied Personas](01-principes-scopes-personas/06-allied-personas.md))
- Livre *Cloud FinOps*, 1re éd. (O'Reilly, ch. 6) via résultats de recherche : ancienne forme « Reports should be accessible and timely » (source secondaire)
- Contenu FinOps Foundation sous licence CC BY 4.0, paraphrasé.
