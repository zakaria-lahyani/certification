# Domaine 4 : Manage the FinOps Practice
> FinOps Certified Practitioner · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-06)

## Le principe
- **En une phrase :** le domaine organise la pratique : un sponsor fixe le cap, une petite équipe forme et outille, des règles proportionnées au risque guident, la Finance impute, et chaque équipe reste propriétaire de son usage.
- **L'image à retenir :** un club sportif. La direction (sponsor) fixe l'ambition et finance ; l'entraîneur (équipe FinOps) forme et outille sans jouer à la place des joueurs ; le règlement (guidelines, guardrails) protège le jeu ; le trésorier (Finance) répartit les cotisations entre les sections ; le bilan de fin de saison, c'est l'assessment.
- **La question à se poser à l'examen :** « Cette réponse aide-t-elle chaque équipe à décider elle-même, de façon progressive et documentée ? » Les réponses qui centralisent les décisions d'usage, imposent d'emblée, achètent trop tôt ou créent une exception sont fausses.

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| L'organisation démarre de zéro | **Sponsor exécutif** + petite équipe transverse (soutien virtuel, pas de recrutement massif) |
| « Il nous faut un outil » | Cartographier besoins ↔ capabilities, puis comparer **natif, tiers, interne** (décision documentée) |
| Première évaluation de maturité | **Auto-évaluation** de l'équipe FinOps sur peu de capabilities (Target Group) |
| La bonne approche varie selon les équipes | **Guideline** (conseil, le contexte décide) |
| Décision répétitive à faible valeur | **Guardrail**, puis **automation** (moins de jugement humain) |
| La facture arrive après la clôture | **Estimation puis true-up** (facture 3 à 12 jours après) |
| Finance veut refacturer | Vérifier la **politique comptable** ; le showback reste requis |
| Une BU conteste sa part de coûts partagés | Règle **FinOps + Finance** documentée, révisée pour toutes les BU |
| Sponsor, droits de décision, arbitrage d'investissement | **Executive Strategy Alignment** |
| Structure d'équipe, culture, qui décide d'un prépaiement | **FinOps Practice Operations** |
| Formation, certification, glossaire, onboarding RH | **FinOps Education & Enablement** |
| Équipe centrale + relais intégrés dans chaque équipe | **Hub-and-spoke** (maturité moyenne à élevée) |
| Grande organisation, practitioners rattachés aux équipes hôtes, sans hub central | **Distributed** (grande taille, organisation complexe, toute maturité) |
| ITAM, licences, TBM, CMDB | **Intersecting Disciplines** : coordonner, pas commander |
| Ancien nom de capability | Traduire avec le tableau des anciens noms, puis répondre sur le fond |

## Fiches détaillées par sujet
- [Diriger : Executive Strategy Alignment et FinOps Assessment](06-manage-finops-practice/01-lead.md) — sponsor, 4 volets d'ESA, droits de décision, FinOps input obligatoire ; résumé d'Assessment ; ancienne capability Onboarding Workloads
- [Équipe : Practice Operations et Education & Enablement](06-manage-finops-practice/02-team.md) — formes et structures d'équipe, rattachement, étapes d'adoption, modèle de décision ; champions, certifications par persona ; motivations des personas et langage commun
- [Règles et argent : Governance, Policy & Risk et Invoicing & Chargeback](06-manage-finops-practice/03-rules-and-money.md) — guidelines/guardrails/automation, catégories et seuils de risque ; factures, estimations et true-up, coûts partagés, cas de référence du litige de chargeback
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

| Ancien nom | Nom actuel (framework 2026) | Source |
|---|---|---|
| Domaine *Organizational Alignment* | Domaine **Manage the FinOps Practice** (renommé en 2024) | Article Framework 2024 |
| *Establishing FinOps Culture* | **FinOps Practice Operations** (remplacée) | La page actuelle renvoie vers l'ancienne (« former page ») |
| *Establishing a FinOps Decision & Accountability Structure* | **FinOps Practice Operations** (remplacée) | La page actuelle renvoie vers l'ancienne (« former page ») |
| *Chargeback & Finance Integration* | **Invoicing & Chargeback** | Lien « former page » |
| *Cloud Policy & Governance* (2024) → *Policy & Governance* (2025) | **Governance, Policy & Risk** (2026) | Articles Framework 2025 et 2026 |
| *FinOps Tools & Services* (2024–2025) | **Automation, Tools & Services** (2026) | Article Framework 2026 |
| *FinOps & Intersecting Frameworks* | **Intersecting Disciplines** | Lien « former page » |
| *Onboarding Workloads* (dans ce domaine en 2024) | Capability **retirée** du Framework ; la notion d'onboarding survit dans **Architecting & Workload Placement** (Optimize). Détail : [01-lead](06-manage-finops-practice/01-lead.md#ancienne-capability--onboarding-workloads) | Absente de la liste actuelle, ancienne page supprimée |
| — | **Executive Strategy Alignment** : **nouvelle** capability en 2026 | Article Framework 2026 |

> Si une question cite un ancien nom, traduis-le avec ce tableau puis réponds sur le fond. Le fond (sponsor, culture, showback/chargeback, garde-fous) n'a pas changé.

### Les 8 capabilities en résumé

**Executive Strategy Alignment** (nouvelle en 2026) : relier dépense, usage et adoption technologiques à la **stratégie business** pour comparer les options et arbitrer selon la valeur (principe *Business value drives technology decisions*). Public : dirigeants juste sous le C-level (VP, SVP, EVP). Leadership est le **sponsor** et approuve droits de décision et garde-fous. Maturité : **Crawl** = sponsor identifié, FinOps sollicité **tard** · **Walk** = cadence de gouvernance, *executive pull* · **Run** = FinOps **input obligatoire** des gros investissements. → [01-lead](06-manage-finops-practice/01-lead.md)

**FinOps Assessment** : mesure **répétable** de la maturité, sur un **Target Group** et un sous-ensemble de capabilities ; l'équipe FinOps **s'auto-évalue d'abord**. Cycle **Define Assessment Goals → Set Assessment Baseline → Continuous Assessment** ; cadence annuelle (Crawl), semestrielle ou trimestrielle (Walk), trimestrielle (Run). → fiche de référence [07-assessment](02-phases-maturite/07-assessment.md)

**FinOps Practice Operations** : construire et faire fonctionner la pratique (*« driving a culture of accountability »*). Équipe de forme libre (centrale, virtuelle, hub-and-spoke, CCoE…), rattachée au dirigeant *« responsible for making technology selections and use successful »* : souvent **CTO/CIO**, parfois **CFO**. Un **modèle de décision** documente qui décide et qui conseille (prépaiement, dépassement de budget, anomalie). Adoption : **Plan → Socialize → Prepare**, puis ancrer la culture ; le cycle recommence à chaque réorganisation. → [02-team](06-manage-finops-practice/02-team.md)

**FinOps Education & Enablement** : formation et accompagnement de **toute** l'organisation pour créer un **vocabulaire commun**, avec les **RH**. Certifications : **Practitioner** pour Finance, Product, Procurement, Leadership ; **Engineer** pour Engineering. Maturité : Crawl = chaque équipe se forme selon ses besoins · Walk = formation **proactive**, champions, référentiel de termes · Run = formation **requise pour toutes les personas**, dans les fiches de poste et l'onboarding. → [02-team](06-manage-finops-practice/02-team.md)

**Governance, Policy & Risk** : politiques et contrôles pour aligner l'usage sur les objectifs, la réglementation et les tolérances de risque, sur **tous les Scopes**. Trois mécanismes : **guidelines** (conseil, contexte variable) → **guardrails** (obligatoires, décisions à faible valeur) → **automation** (policy-as-code, croît avec la maturité). Seuils de risque fixés avec Finance et Leadership ; **shift left** par Product. → [03-rules-and-money](06-manage-finops-practice/03-rules-and-money.md)

**Invoicing & Chargeback** : rapprocher les factures et produire le chargeback avec **Finance et Accounting**. La facture arrive **3 à 12 jours** après la fin du mois : **estimation puis true-up**. Coûts partagés au central ou à la consommation, décidé **FinOps + Finance**. Run = rapprochement et chargeback **simultanés**, Finance autonome, effet change isolé. → [03-rules-and-money](06-manage-finops-practice/03-rules-and-money.md)

**Automation, Tools & Services** : critères pour évaluer et intégrer outils, automatisations et services professionnels. On **cartographie** les besoins sur les capabilities, puis on compare **natif, tiers, interne** selon *functionality, integration complexity, cost, scalability, sustainability* et les standards ouverts (FOCUS) ; Procurement négocie sortie et accès aux données. Run = **ROI réel comparé au projeté**. → [04-tools-and-neighbors](06-manage-finops-practice/04-tools-and-neighbors.md)

**Intersecting Disciplines** : coordonner le FinOps avec ITFM, ITAM/SAM, ITSM, IT Security, Enterprise Architecture, Platform Engineering, DevOps/SRE, Portfolio Management (Allied Personas). Le framework **ne prescrit pas** ces disciplines et n'incite pas à les créer ; il partage données et terminologie (**FOCUS**) là où elles existent. Run = **source de données commune** pour TCO et ROI. → [04-tools-and-neighbors](06-manage-finops-practice/04-tools-and-neighbors.md)

### Réflexes transverses
- **Structures d'équipe** : le tableau officiel (paper *Building FinOps Teams*) donne **Centralized** pour toute taille et **toute maturité** (*Any*), **Distributed** pour les grandes organisations (pas de hub), **Hub and Spoke** pour une maturité **moyenne à élevée** (*Medium to high*). Il n'existe **pas** de progression officielle « virtuel → central → hub » ; rester centralisé avec des champions reste valable, et la maturité de Practice Operations ne définit pas de modèle d'équipe. Référence : [07-team-models](01-principes-scopes-personas/07-team-models.md).
- **Champions** : personnes de l'organisation qui occupent un rôle voisin du FinOps (Finance, Engineering, ITAM ou autre équipe), **sélectionnées** pour participer à un **programme formel** de champions ; utiles à toute maturité.
- **Showback et chargeback** : showback **toujours requis**, chargeback seulement si la **politique comptable** l'exige, aucun plus mature. Référence : [04-showback-chargeback](03-understand-usage-cost/04-showback-chargeback.md).
- **Garde-fous plutôt que barrières** (pratique courante) : tagging appliqué au déploiement, alertes, arrêts planifiés plutôt qu'approbations manuelles systématiques.
- **Motiver et parler la même langue** : unit metrics plutôt que dépense brute, reconnaissance, champions, pas de blâme ; glossaire partagé et FOCUS. Voir [02-team](06-manage-finops-practice/02-team.md#motivations-et-langage-commun).
- **Cadence** : revue mensuelle des coûts alignée sur la **clôture financière**, revue trimestrielle avec le sponsor, évaluation de maturité annuelle → trimestrielle.
- **Ressources FinOps Foundation** : FOCUS · *FinOps Landscape* · *State of FinOps* · *FinOps KPI Library* · *Assessment Guide and Tool* · certifications · FinOps X (conférence annuelle, peu probable à l'examen).
- **Qui fait quoi** : Leadership sponsorise et finance, le FinOps Practitioner pilote et forme, Finance rapproche et passe les écritures, Engineering applique tagging et garde-fous, Product applique le shift left, Procurement négocie. Tableau complet : [02-team](06-manage-finops-practice/02-team.md).

## Mind map
```mermaid
mindmap
  root((Manage the FinOps Practice))
    Lead
      Executive Strategy Alignment
        Sponsor exécutif dès le Crawl
        Droits de décision approuvés
        Run FinOps input obligatoire
      FinOps Assessment
        Auto-évaluation de l'équipe d'abord
        Cycle Goals Baseline Continuous
        Annuel en Crawl trimestriel en Run
    Team
      Practice Operations
        Formes centrale virtuelle hub
        Rattachement CTO CIO ou CFO
        Modèle de décision documenté
      Education and Enablement
        Langage commun et FOCUS
        Champions sélectionnés
        Formation requise pour tous en Run
    Rules and Money
      Governance Policy and Risk
        Guideline puis guardrail puis code
        Seuils de risque avec la Finance
      Invoicing and Chargeback
        Facture 3 à 12 jours après le mois
        Estimation puis true up
        Showback toujours requis
    Tools and Neighbors
      Automation Tools and Services
        Natif tiers ou interne documenté
        Shift left avant la dépense
      Intersecting Disciplines
        Coordonner sans commander
        ITFM ITAM ITSM existants
```

## Cheat codes
- **« Sponsor d'abord, outil après »**
  La meilleure première étape d'une pratique est un sponsor exécutif et une petite équipe transverse, jamais l'achat d'un outil.
- **« Tard → cadence → obligatoire »**
  La place du FinOps dans les décisions de direction (ESA) : sollicité tard en Crawl, cadence régulière en Walk, input obligatoire en Run.
- **« Rattaché à qui rend la techno utile »**
  L'équipe rend compte au dirigeant des choix technologiques : CTO/CIO (transformation), parfois CFO (contrôle financier).
- **« Moi d'abord, peu de capabilities, puis les autres »**
  Assessment : l'équipe FinOps s'auto-évalue sur quelques capabilities avant d'élargir à d'autres Target Groups.
- **« Guide, Garde-fou, Code »**
  Dans l'ordre de maturité : guideline (conseil), guardrail (obligatoire), automation (policy-as-code).
- **« Show toujours, Charge si la compta le veut »**
  Showback requis partout, chargeback selon la politique comptable ; aucun n'est plus mature.
- **« Facture en retard, on estime puis on régularise »**
  La facture arrive 3 à 12 jours après la fin du mois : estimation à la clôture, true-up ensuite.
- **« Intersecting = coordonner, pas commander »**
  On travaille avec ITAM, ITSM, ITFM là où ils existent, sans leur imposer de processus ni les créer.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 8 | Capabilities du domaine | 4 paires : Diriger, Équipe, Règles et argent, Outils et voisins |
| 22 | Capabilities du framework : Understand 4, Quantify 5, Optimize 5, Manage 8 | 4 + 5 + 5 + 8 |
| 4 | Principes soutenus par le domaine | Collaborer, posséder son usage, données à temps, enabled centrally |
| 4 | Volets d'ESA | Priorités, investissement pluriannuel, priorisation produit, aide à la décision |
| 3 | Étapes d'adoption avant d'ancrer la culture : Plan, Socialize, Prepare | Comme un lancement : préparer, en parler, s'organiser |
| 4 | Étapes du working group Adopting FinOps : Research, Propose, Prepare, Launch | Règle : la question cite Plan/Socialize ou la capability Practice Operations → les 3 étapes ; elle cite Research/Propose/Launch ou le working group → les 4. Même fond |
| 3 | Décisions types du modèle de décision : prépaiement, dépassement de budget, anomalie | — |
| 3 | Mécanismes de gouvernance : guidelines, guardrails, automation | « Guide, Garde-fou, Code » |
| 11 | Catégories de risque (financier, prévision, contrôle, conformité…) | — |
| 3 à 12 jours | Arrivée de la facture après la fin du mois | D'où estimation puis true-up |
| 1, 2 à 4, 4 | Évaluations par an en Crawl, Walk, Run | « 1 · 2-4 · 4 » |
| 5 × 0-4 = 20 | Lenses du guide d'évaluation (K-P-M-A-O) et score max par capability | On priorise l'écart à la cible |
| Any / Medium to high | Maturité du tableau officiel : Centralized / Hub and Spoke | Aucune progression imposée |
| 2 | Certifications par persona : Engineer pour Engineering, Practitioner pour les autres | — |

## Pièges d'examen
- « Il faut une grande équipe FinOps centrale dès le départ » → **faux** : en Crawl de la capability Practice Operations, la grille cite un soutien **virtuel** ; ce n'est pas un modèle d'équipe imposé, plusieurs formes d'équipe sont valides.
- « Virtuel = Crawl, central = Walk, hub-and-spoke = Run » → **faux** : aucune progression officielle ; Centralized convient à **toute** maturité, Hub and Spoke à une maturité **moyenne à élevée**.
- « Les champions sont des volontaires informels » → **faux** : ils sont **sélectionnés** dans un **programme formel**, utile à toute maturité.
- « Commencer par acheter l'outil FinOps le plus complet » → **faux** : sponsor, objectifs et cartographie des besoins d'abord ; l'outil sert les capabilities.
- « Le chargeback est l'étape de maturité après le showback » → **faux** : aucun des deux n'est plus mature ; le showback est toujours requis.
- « L'équipe FinOps est responsable de réduire la dépense de chaque équipe » → **faux** : FinOps est *enabled centrally*, mais **chaque équipe possède son usage**.
- « Évaluer toutes les capabilities, chaque mois, avec toute l'organisation » → **faux** : Target Group, sous-ensemble de capabilities, fréquence adaptée (annuelle en Crawl).
- « Le FinOps doit imposer ses processus à ITAM, ITSM… » ou « adopter ITAM s'il n'existe pas » → **faux** : coordonner là où la discipline existe.
- « Toujours construire son propre outil » (ou « toujours acheter ») → **faux** : décision build/buy/natif **documentée** selon des critères.
- « Attendre la facture définitive pour faire le chargeback » → **faux** : estimations puis **true-up** une fois les données finales.
- « La formation FinOps concerne seulement l'équipe FinOps » → **faux** : en Run, elle est requise pour **toutes les personas**, avec les RH.
- « Tout doit être un guardrail bloquant » → **faux** : guidelines quand le contexte varie ; guardrails pour les décisions à faible valeur ; trop de blocages freinent l'innovation.
- « Les coûts partagés sont gardés au central **par défaut, sans décision** » → signe de **Crawl** ; la répartition est décidée **FinOps + Finance**. Un **informed ignore** explicite (financement central décidé et documenté) reste légitime.
- « Une BU qui conteste obtient une exception » → **faux** : on révise la règle pour toutes les BU via le modèle de décision.
- « Onboarding Workloads est une capability actuelle du domaine » → **faux** : elle a été **retirée** ; le domaine compte 8 capabilities.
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

**Partie B (15 min) : litige de chargeback.** Au mois 9, Velora bascule en chargeback ; la BU Logistique conteste sa facture interne (part du support entreprise, remises de réservations « non demandées », true-up de juillet) et escalade au CFO. Que fais-tu ?
- **Règle** : isoler les causes, montrer la règle **documentée FinOps + Finance**, expliquer estimation puis true-up, réviser la clé **pour toutes les BU** via le modèle de décision ; jamais d'exception.
- Énoncé complet et corrigé : [cas de référence du litige de chargeback](06-manage-finops-practice/03-rules-and-money.md#cas-de-référence--litige-de-chargeback).

<details><summary>Corrigé type (partie A)</summary>

**A1. Équipe et sponsor**
- **Sponsor exécutif** : le **CIO** (qui possède les choix technologiques), avec le **CFO** comme co-parrain côté finance. Leur rôle : fixer les objectifs, approuver les **droits de décision** et les garde-fous, financer.
- Mois 1–6 : un **FinOps lead** à temps plein + **comité virtuel** (1 contrôleur de gestion, 1 architecte cloud, 1 acheteur, 1 représentant par BU). Pas de grosse équipe : on est en **Crawl** (soutien virtuel plutôt que recrutements).
- Cible 12–18 mois : équipe centrale avec 1 **FinOps champion** par BU et par équipe plateforme (dont Databricks), ou **hub-and-spoke** si la maturité devient moyenne à élevée. C'est un choix de l'organisation, pas une étape imposée par le framework.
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
- **C** : décrit le modèle **Distributed** (practitioners intégrés aux équipes hôtes et rattachés à elles, **sans** équipe centrale). C'est un modèle officiel, mais l'énoncé décrit un groupe central qui fixe les standards.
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

6. Le hub-and-spoke est-il le modèle d'équipe obligatoire en Run ?
<details><summary>Réponse</summary>Non. Il n'existe pas de progression officielle virtuel → central → hub. Le tableau officiel donne Centralized pour toute maturité (Any) et Hub and Spoke pour une maturité moyenne à élevée ; une équipe centrale avec des champions reste valable.</details>

## Sources
Contenu FinOps Foundation sous licence CC BY 4.0, paraphrasé.
- https://www.finops.org/framework/domains/manage-finops-practice/
- https://www.finops.org/framework/capabilities/executive-strategy-alignment/
- https://www.finops.org/framework/capabilities/finops-practice-operations/
- https://www.finops.org/framework/capabilities/governance-policy-risk/
- https://www.finops.org/framework/capabilities/finops-education-enablement/
- https://www.finops.org/framework/capabilities/invoicing-chargeback/
- https://www.finops.org/framework/capabilities/finops-assessment/
- https://www.finops.org/framework/capabilities/automation-tools-services/
- https://www.finops.org/framework/capabilities/intersecting-disciplines/
- https://www.finops.org/framework/capabilities/architecting-workload-placement/ (notion d'onboarding, ancienne capability Onboarding Workloads retirée)
- https://www.finops.org/wg/building-finops-teams-roles-structures-career-paths/ (tableau officiel des structures d'équipe)
- https://www.finops.org/wg/what-is-a-finops-champions-program/ (définition formelle des champions)
- https://www.finops.org/assets/terminology/ (showback, chargeback, CCoE, TBM, CMDB)
- https://www.finops.org/insights/2026-finops-framework/ (nouveautés et renommages 2026 ; aucun retrait annoncé)
- https://www.finops.org/insights/2024-finops-framework/ (renommage du domaine, capabilities inchangées en 2024)
