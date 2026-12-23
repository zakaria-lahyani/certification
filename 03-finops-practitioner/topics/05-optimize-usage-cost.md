# Domaine 3 : Optimize Usage & Cost
> FinOps Certified Practitioner · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-05)

## Le principe
- **En une phrase :** Coût = quantité × taux : Engineering réduit la quantité, l'équipe FinOps centrale baisse le taux, sans engager ce qui va disparaître.
- **L'image à retenir :** Une flotte de voitures de société. On rend d'abord celles qui dorment au garage (usage), puis on prend un forfait annuel pour celles qui roulent tous les jours (rate). Le forfait se paie même si la voiture reste au garage.
- **La question à se poser à l'examen :** « Cette action change-t-elle la quantité consommée ou le prix unitaire, et donc qui doit agir ? »

### Arbre de décision
- Si ressource sans valeur (disque orphelin, sandbox oubliée) → **suppression** (waste reduction) (aucune valeur, donc on supprime).
- Si hors production allumée 24/7 → **scheduling** (on ne paie que les heures utiles).
- Si usage cyclique sur ressource scalable → **autoscaling** (la capacité suit la demande).
- Si ressource non scalable, durablement sous-utilisée → **rightsizing** (taille fixe trop grande).
- Si batch relançable, sans état → **spot** (interruption acceptable, remise très forte).
- Si base stable 24/7, architecture figée → **engagement resource-based** (rigide, donc le plus remisé).
- Si base stable mais familles ou régions qui vont changer → **spend-based** (flexible, un peu moins remisé).
- Si gros volume pluriannuel chez un fournisseur → **remise négociée, menée par Procurement** (contrat, avec les données FinOps).
- Si workload nouveau, imprévisible ou court → **on-demand** (aucun engagement à perdre).
- Si gain minime, effort et risque élevés → **ne rien faire** (sous le value threshold).
- Si licences payées mais inutilisées → **récupérer, renégocier au renouvellement** (pas de true-down en cours).
- Si double run pendant une migration → **transition states** (coût de bascule à planifier).
- Si l'on veut réduire coût **et** émissions → **efficacité d'usage** (même travail que le gaspillage).
- Si ressource surdimensionnée gardée « car réservée » → **rendre visible l'arbitrage coût contre carbone**.

## Fiches détaillées par sujet
- [Architecting & Workload Placement](05-optimize-usage-cost/01-architecting-placement.md) — 7 activités, trade-off model, transition states (double run chiffré), design variance, shift left, maturité, KPIs
- [Usage Optimization](05-optimize-usage-cost/02-usage-optimization.md) — rightsizing, scheduling, autoscaling, waste, value thresholds, COIN pas à pas, Auto-scaling Efficiency Rate, PUE / WUE
- [Rate Optimization](05-optimize-usage-cost/03-rate-optimization.md) — resource-based vs spend-based, vocabulaire des engagements, spot, coverage vs utilization, optimal coverage point, ESR, break-even, portefeuille central et repères 80 / 9 / 10
- [Licensing & SaaS](05-optimize-usage-cost/04-licensing-saas.md) — shelfware, true-up sans true-down, BYOL vs license-included, ITAM/SAM, KPIs licences et SaaS chiffrés
- [Sustainability](05-optimize-usage-cost/05-sustainability.md) — Scopes 1-2-3, location vs market-based, embodied carbon, levier d'efficacité d'usage, conflit engagement vs carbone, KPIs carbone

## Ce qu'il faut maîtriser

**Le domaine** (optimiser l'usage et le coût) : créer de la valeur en optimisant l'usage de la technologie dans tout **FinOps Scope**, en **concevant et construisant efficacement**, en **réduisant le gaspillage et l'usage inutile** au fil du temps et en **optimisant les taux** payés. L'efficacité se mesure en coût monétaire, en carbone ou en indicateurs IT classiques.
5 capabilities : **Architecting & Workload Placement · Usage Optimization · Rate Optimization · Licensing & SaaS · Sustainability**.
Questions auxquelles répond le domaine : *les équipes Engineering et Product prennent-elles l'initiative d'être responsables de leur usage ? L'usage colle-t-il à la demande nécessaire aux objectifs ?*

### Ancien nom → nom actuel (la banque de questions peut utiliser les deux)

| Ancien nom | Nom actuel (framework 2026) | Ce qui a changé |
|---|---|---|
| Domaines **Cloud Usage Optimization** + **Cloud Rate Optimization** → **Optimize Cloud Usage & Cost** | **Optimize Usage & Cost** | Fusion des 2 domaines (mise à jour 2024), puis retrait du mot « Cloud » (2025) |
| **Resource Utilization & Efficiency** + **Workload Management & Automation** → **Workload Optimization** | **Usage Optimization** | Les 2 anciennes capabilities sont archivées (« previous capabilities ») et renvoient vers Usage Optimization ; renommée en 2026 pour couvrir tous les scopes |
| **Managing Commitment Based Discounts** | **Rate Optimization** | Élargie à tous les leviers de taux (remises négociées, spot, etc.) |
| **Architecting for Cloud** (créée en 2024) | **Architecting & Workload Placement** | 2026 : ajout du placement entre catégories technologiques |
| **Cloud Sustainability** | **Sustainability** | 2026 : au-delà du cloud public (on-prem, SaaS, colocation, postes de travail) |
| Licensing & SaaS (créée en 2024) | Licensing & SaaS | Inchangée |
| *Onboarding Workloads* (domaine Manage) | Capability **retirée** | La notion d'*onboarding* reste dans Architecting & Workload Placement (exécuter la décision de placement), sans fusion annoncée |

→ « **Rightsizing** » n'a **jamais été une capability** : c'est une pratique de Usage Optimization. « Managing Shared Cost » relève du domaine *Understand Usage & Cost* (Allocation), pas de celui-ci.

### Usage vs Rate : la distinction centrale
> Coût = **quantité utilisée × taux**. Usage Optimization agit sur la quantité, Rate Optimization sur le taux.

| | **Usage Optimization** | **Rate Optimization** |
|---|---|---|
| Idée | **Consommer moins** (ou mieux) pour le résultat requis | **Payer moins cher** ce dont on a besoin |
| Leviers | Rightsizing, suppression du gaspillage, scheduling, autoscaling, modernisation, déplacement temporel ou géographique | Engagements (resource-based, spend-based), remises négociées, spot, programmes spéciaux, marketplace, BYOL |
| Qui fait le travail | **Engineering** (décentralisé), guidé par une stratégie définie avec FinOps et Product | **Le FinOps central (l'équipe FinOps) mène, avec Procurement et Leadership** ; Finance modélise prépaiement et approbations |
| Principe lié | 3 : *Everyone takes ownership for their technology usage* (décisions d'architecture et d'usage **décentralisées**) | 5 : *FinOps should be enabled centrally* (« rate, commitment and discount optimization are best centralized » : économies d'échelle, et les ingénieurs restent concentrés sur l'usage) |

**Séquencement** : idéalement l'usage d'abord, **mais attendre une optimisation complète coûte en général plus cher qu'une approche équilibrée**. On engage donc la **base stable** qui survivra aux optimisations connues, et on itère.
**Conflits à gérer** : un rightsizing peut rendre un engagement inutile (ressource disparue sous sa forme d'origine) et les économies peuvent être **comptées deux fois**. N'engager que le niveau réellement nécessaire.
**Spot** peut être compté comme rate **ou** usage optimization (le framework le dit explicitement).

### Architecting & Workload Placement
- **Définition** : *« Designing and modernizing solutions with cost awareness and efficiency to maximize business value »* ; plus **évaluer et orienter l'endroit où tournent les workloads** entre catégories (public cloud, private cloud, data center…), avec visibilité sur coût, usage et impact.
- **7 activités officielles**, de la stratégie à la revue continue : stratégie → candidats à revoir → designs (dont les **effets de second ordre**) → dossier de décision → plan (dont les **transition states**) → exécution → revue et modernisation continue ([détail](05-optimize-usage-cost/01-architecting-placement.md#les-7-activités-officielles)).
- Couvre la **nouvelle demande et le changement de l'existant** : modernisation, re-platforming, relocalisation, remplacement, consolidation, retrait.
- Concepts clés : **trade-off model** documenté (coût, valeur, **souveraineté**, **résilience**, **durabilité**) ; **shift left** (le modèle suit le workload jusqu'au build) ; **onboarding** (exécuter la décision de placement) ; **transition states** (double run, déploiements progressifs, décommissionnement → coûts et carbone **imprévus**) ; **design variance** (Run : construit comparé au modélisé).
- Maturité : **Crawl** cas par cas, patterns par défaut, gouvernance informelle → **Walk** modèle documenté, revues à cadence régulière → **Run** droits de décision clairs, IaC et **policy as code**, évaluation post-changement systématique.
- Personas : **Engineering** modélise et exécute ; **FinOps** apporte l'aide à la décision ; **Product** fixe résultats et priorités ; **Finance** évalue la viabilité ; **Leadership** **approuve les arbitrages** et le réinvestissement des économies ; Allied (Security, ITAM, ITFM, Sustainability) apportent les contraintes.
- KPIs : tendance du **coût unitaire**, **bénéfices réalisés vs business case**, écart de prévision des workloads modifiés, **durée et coût incrémental des transition states**, adoption des patterns et design variance.

### Usage Optimization
- **Définition** : ressources **bien choisies, bien dimensionnées et allumées seulement quand c'est nécessaire** (*properly selected, correctly sized, only run when needed*), au **coût et à l'impact environnemental les plus bas**. Le travail est fait surtout par **Engineering**.
- **3 blocs d'activités** : créer une **stratégie** d'usage (seuils valeur/risque, cibles) · **gérer** les optimisations (recommandations actionnables, priorisation, délais et propriétaires avec Engineering) · comprendre **où les opportunités ont de la valeur** (ROI face à l'effort et au risque).
- **Sorties officielles** : guidance pour **Procurement** (contrats, engagements), entrées pour la prévision, **mini business case** par optimisation, données durabilité.
- Leviers :

| Levier | Quand | Exemple |
|---|---|---|
| **Waste reduction** | Ressource sans valeur (*Waste* = « tout usage ou coût sans valeur pour l'organisation ») | Stockage orphelin, snapshots en trop, sandboxes oubliées, licences redondantes, droits SaaS inactifs |
| **Workload management / scheduling** | Ne tourne pas besoin 24/7 ; cible n° 1 : **hors production** | Arrêt-démarrage planifié, auto-termination ; pour le serverless et les tokens IA, limiter les déclenchements peu utiles |
| **Scaling** (autoscaling) | Usage **cyclique** | Scaling dynamique sur les pics |
| **Rightsizing** | Ressource **non scalable**, utilisation **durablement basse** | Réduire taille, scale ou tier ; souvent disruptif → coordonner avec Engineering |
| **Temporal / geographic shifting** | Workload flexible, si conformité, souveraineté et performance le permettent | Batch la nuit, région moins chère ou bas carbone |
| **Storage housekeeping** | Inefficacité latente | Compression, tiering, déduplication |
| **Modernization** | Nouvelle génération, service managé, meilleur tier | Migrer vers une famille plus récente |
| **License & SaaS** | Droits assignés vs consommés | Récupérer les sièges inactifs |

- **Value thresholds** : seuils d'action pour ne pas perdre de temps sur des gains triviaux ; comparer le gain au coût de main-d'œuvre, de perturbation et de risque.
- **Shift left** : contrôles de consommation définis **à la conception** (Crawl : revue manuelle · Walk : contrôles fixés à l'approbation du type de ressource · Run : contrôles appliqués **au moment de la consommation**).
- Maturité : **Crawl** revues manuelles périodiques, recommandations informelles → **Walk** gain/effort estimé, suivi réel vs estimé, automatisation basique → **Run** automatisation large, tri automatique, benchmarking.
- Personas : **FinOps** porte la stratégie, trie et suit ; **Engineering** applique rightsizing et élasticité ; **Finance** chiffre le coût de l'inaction ; **Procurement** aligne contrats et engagements ; **Product** fixe les limites de performance ; **Leadership** sponsorise.
- KPIs : **COIN** = **[1 − (Total Savings Opportunity ÷ Total Cost)] × 100** (0–100, « inverse du gaspillage » ; ex. officiel : 500 $ de coût, 61,67 $ d'opportunité → ≈ 87,7) ; **Optimization ROI** = (Cost Savings + Performance Gains) ÷ Implementation Cost ; **Auto-scaling Efficiency Rate** = coût à capacité maximale ÷ coût autoscalé pour la même demande (plus haut = mieux).

### Rate Optimization
- **Définition** : gérer les **taux payés** pour les ressources de chaque catégorie technologique : remises négociées, engagements, remises d'usage et programmes spéciaux, ressources interruptibles (spot).
- **Qui mène** : **le FinOps central (l'équipe FinOps) mène, avec Procurement et Leadership**. L'équipe centrale coordonne et **suit tous les engagements**, même ceux achetés par d'autres équipes, au niveau du **portefeuille** ; Procurement négocie les remises contractuelles ; Leadership soutient l'achat central.
- **4 blocs d'activités** : stratégie d'engagements (avec Engineering) · soutien aux **remises négociées** (avec Procurement) · gestion des engagements (bénéfice, **vacancy**, couverture) · autres mécanismes (spot, marketplace, promotions).
- **Engagements** = des **« coupons »** qui *peuvent couvrir* certaines ressources en cours d'exécution ; ce ne sont pas des ressources. **Si rien ne tourne pour les consommer, on paie quand même.**

| Type | Exemples (indicatifs) | Engagement sur | Remise | Flexibilité |
|---|---|---|---|---|
| **Resource-based** | Reserved Instances, Committed Use Discounts, réservations | Une **quantité d'usage** d'une ressource précise (type, région, taille) | Plus forte | Faible : risque de sous-utilisation si l'archi change |
| **Spend-based** | Savings Plans, Flex CUDs | Un **montant de dépense** sur 1 ou 3 ans | Un peu moindre | Forte (plusieurs familles, régions) ; risque de sur-engagement |
| **Negotiated discount** | Accord d'entreprise (EDP, MACC… noms fournisseurs) | Objectifs de dépense ou d'usage contractuels | Variable, souvent confidentielle (NDA) | Géré par **Procurement**, données d'usage fournies par FinOps |
| **Spot / preemptible** | Spot VMs | Aucun | Très forte | Capacité **récupérable** par le fournisseur → changement d'architecture, consulter Engineering |
| **On-demand** | Tarif par défaut | Aucun | 0 | Totale : workloads nouveaux, imprévisibles, courts |

- **Règle du framework : plus c'est restrictif, plus c'est remisé** : 3 ans > 1 an ; resource-based > spend-based ; **standard > convertible** ; portée zonale > régionale.
- **Paiement d'avance (AURI / PURI / NURI = All / Partial / No Upfront)** : chez **AWS**, plus on paie d'avance, plus la remise est forte ; **Azure** ne donne pas de remise de plus pour l'avance ; **GCP** facture au mois. L'upfront s'**amortit** sur la durée (EffectiveCost).
- **Instance size flexibility** : la remise suit automatiquement les autres tailles de la même famille → réduit la vacancy après un rightsizing. **Capacity reservation** : garantit de la capacité, ce n'est pas un levier de remise en soi. **Queueing purchase** : planifier le remplacement d'un engagement qui expire.
- Le reste du vocabulaire (discount scope, renewal, volume discounts, tenancy) : [Rate Optimization, vocabulaire](05-optimize-usage-cost/03-rate-optimization.md).
- **Shift left** : comparer prix et options d'engagement **avant** l'achat. **FOCUS** inclut un jeu de données dédié aux engagements contractuels (suivi multi-fournisseurs).

#### Formules à connaître (calculs d'examen)

| Métrique | Formule | Lecture |
|---|---|---|
| **Coverage** | Usage éligible couvert ÷ usage éligible total | « % des workloads éligibles couverts par des engagements actifs » ; trop bas = on paie l'on-demand |
| **Utilization** (*Commitment Utilization Score*) | (Used Commitment ÷ Total Commitment) × 100 | Proche de 100 % = idéal ; bas = engagement payé mais inutilisé : la **vacancy** (la page KPI emploie aussi le mot « shelfware », réservé ailleurs aux licences) |
| **Commitment discount waste %** | Coût de l'engagement inutilisé ÷ coût total de l'engagement × 100 | Terme officiel de la partie inutilisée : **Vacancy** |
| **ESR** (*Effective Savings Rate*) | **1 − (dépense réelle avec remises ÷ dépense équivalente à l'on-demand)** ; en colonnes FOCUS : (ContractedCost − EffectiveCost) ÷ ContractedCost. Base **ContractedCost** = effet des **engagements seuls** (prix déjà négocié) ; base **ListCost** = effet de **toutes les remises** (négociées + engagements) | La seule formule à retenir ; presque toujours **inférieure** à la remise affichée |
| **Break-even point** | Coût total de l'engagement ÷ valeur on-demand mensuelle consommée ≈ **durée × (1 − remise) ÷ utilisation** | « Temps estimé pour rembourser tout le coût d'un engagement » |

- Les variantes de l'ESR (option 1 avec les coûts d'obtention, modèle mental U × C × D, version FOCUS détaillée) sont en **approfondissement** dans la [fiche détaillée](05-optimize-usage-cost/03-rate-optimization.md#variantes-de-lesr-approfondissement).
- Exemple officiel de break-even (engagement 12 mois, 1,50 $/h on-demand vs 1,00 $/h engagé, soit 33 % de remise) : **8 mois** à 100 % d'utilisation, **≈ 8,9 mois** à 90 %, **10 mois** à 80 %. Plus l'utilisation baisse, plus le break-even recule.
- **Couverture trop haute = ESR qui baisse** : au-delà de l'**optimal coverage point**, le gaspillage de la couverture inutilisée dépasse les économies supplémentaires. Stratégie prudente : couvrir **les creux** (la base) de l'usage.
- La sous-utilisation **et** un usage non couvert important font **toutes deux** baisser l'ESR. Un **ESR négatif** = engagements et usage mal alignés.
- **Repères officiels de la page Rate Optimization** : voir le tableau [Chiffres à connaître](#chiffres-à-connaître) (80 %, 9 mois, 10 %, 90 %, résolution journalière, achats étalés sur l'année).
- Maturité : **Crawl** on-demand par défaut, équipes qui achètent **seules et ad hoc**, Procurement sans FinOps → **Walk** options comparées (prix, engagement, marketplace, **BYOL**) à une demande validée, achats centralisés réguliers, **alertes de baisse d'utilisation** → **Run** stratégie automatisée, portefeuille **rééquilibré en continu**, remises allouées automatiquement.
- Personas : **FinOps Practitioner** mène la stratégie et les achats centraux ; **Engineering** partage ses plans d'usage ; **Finance** modélise prépaiement, approbations et allocation des remises ; **Procurement** compare et **négocie** ; **Product** identifie les services critiques (spot) ; **Leadership** fixe la politique et soutient l'achat central ; **ITAM** (allied) pour les licences.

### Licensing & SaaS
- **Définition** : *« Understanding and optimizing the impact of software licenses and SaaS investments on an organization's cost structure and value »* ; planifier l'usage pour éviter le **sur-déploiement** (risque de **conformité**, pénalités d'audit) et le **sous-déploiement** (**shelfware**, gaspillage).
- Notions : licences **perpétuelles vs as-a-service** ; contrats souvent **pluriannuels** ; **true-up** (augmenter) sans **true-down** (réduire) ; **BYOL** (*Bring Your Own License*, ex. Azure Hybrid Benefit) ; **marketplace** (on arrête de payer quand on n'a plus besoin) ; **audits** ; **compteurs secondaires** (API, accès, données stockées).
- **3 blocs d'activités** : prix et achat (accords, BYOL, marketplace) · usage dans le cloud (tagger, allouer, données en **FOCUS**) · gestion de l'usage (IaaS vs PaaS / SaaS, timing des engagements longs, coordination avec **ITAM/SAM**).
- **Shift left** : tester les conditions commerciales et la **flexibilité de sortie avant signature** ; la récupération des droits inutilisés est une étape prévue du cycle de vie.
- Maturité : **Crawl** termes revus **au renouvellement**, une fois l'engagement pris → **Walk** données en FOCUS, FinOps consulté aux renouvellements, **checklist pré-signature** → **Run** **récupération automatique** sous seuil d'usage, outils partagés FinOps + SAM.
- Personas : **ITAM/SAM** (allied) : positions de licences, droits, renouvellements ; **Procurement** compare et valide la flexibilité ; **Engineering** considère le BYOL dès l'architecture ; **Leadership** impose une revue pour **éviter les achats en double**.
- KPIs : **License Utilization Rate** = licences assignées ÷ achetées × 100 ; **Active-to-Provisioned User Ratio** = utilisateurs actifs ÷ provisionnés × 100 ; **SaaS Unit Cost** = coût SaaS total ÷ unités consommées ; **SaaS Optimization ROI**.

### Sustainability
- **Définition** : les décisions d'usage technologique qui **pèsent l'impact environnemental** et les objectifs de durabilité **aux côtés de la valeur financière** (cloud, data center, data platforms, IA…).
- **6 activités** : mesurer l'empreinte (estimations si besoin) · aligner la stratégie sur l'optimisation · prioriser (là où durabilité et finance convergent ou s'opposent) · intégrer le carbone au reporting FinOps · travailler avec les disciplines voisines · documenter pour la conformité.
- **L'efficacité d'usage est le levier principal** pour réduire **à la fois** coût et carbone (rightsizing, licences SaaS inutilisées, renouvellement matériel au bon moment).
- Notions : émissions **Scope 1, 2, 3** (GHG Protocol) ; **location-based vs market-based** ; **embodied carbon** (cycle de vie complet) vs carbone opérationnel ; IA sur GPU (catégorie distincte) ; **eau et déchets** ; données imparfaites mais **directionnellement justes**, hypothèses documentées.
- **Arbitrages** à rendre visibles : un **engagement peut décourager la réduction de taille** ; serveurs peu chargés pour la disponibilité ; région moins chère mais plus carbonée.
- Maturité : **Crawl** évaluation **après** déploiement, optimisation = élasticité et extinction → **Walk** ré-architecture coût + carbone, arbitrages parfois avant build → **Run** placement avec données carbone **avant** déploiement, « carbon ledger », carbone dans allocation, chargeback et unit economics.
- Termes : **CO2e** · **Carbon Intensity** = carbone **par unité d'énergie** · **PUE** = énergie totale du site ÷ énergie IT, **1,0 = idéal** · **Grid Emission Factor** = CO2e moyen par MWh du réseau.
- KPIs : **Carbon Waste** = carbone actuel − carbone optimisé ; **Carbon Efficiency** (KPI de la page) = carbone optimisé ÷ carbone actuel (la **terminologie** la définit aussi comme la valeur économique par unité de carbone) ; carbone par unité de SKU ou de dépense ; précision des prévisions carbone ; % de carbone conforme au tagging.

### Qui décide quoi (scénarios)

| Décision | Porte la décision / l'action | Contribue |
|---|---|---|
| Rightsizing, scheduling, autoscaling, nettoyage | **Engineering** | FinOps (stratégie, tri, suivi), Product (limites de performance) |
| Achat et portefeuille d'engagements | **Le FinOps central (l'équipe FinOps) mène, avec Procurement et Leadership** | Finance (prépaiement, approbations, allocation), Engineering (plans d'usage) |
| Remises négociées / accord d'entreprise | **Procurement** | FinOps (historique et prévision d'usage), Finance, Leadership |
| Adoption du spot | **Engineering** (architecture tolérante) | Product (impacts), FinOps (recommandations) |
| Placement et modernisation | **Engineering** modélise, **Leadership** approuve les arbitrages | FinOps (aide à la décision), Finance (business case) |
| Renouvellement licences et SaaS | **ITAM/SAM + Procurement** | FinOps consulté (Walk), Engineering (BYOL) |
| Objectifs carbone | **Leadership** | FinOps (KPIs, allocation carbone), Engineering (mise en œuvre) |

## Mind map
```mermaid
mindmap
  root((Optimize Usage and Cost))
    Architecting and Placement
      Trade off model
      Transition states
      Design variance
      Shift left
    Usage Optimization
      Use less
      Rightsizing
      Scheduling non prod
      Autoscaling
      Remove waste
      COIN score
    Rate Optimization
      Pay less per unit
      Commitment types
        Resource based
        Spend based
      Spot needs architecture
      Coverage vs Utilization
      ESR and break even
      Centralized portfolio
    Licensing and SaaS
      Shelfware
      True up no true down
      BYOL
      ITAM and SAM
    Sustainability
      Scopes 1 2 3 GHG
      Embodied carbon
      Usage efficiency lever
      Commitment vs carbon
```

## Cheat codes
- **« Coût = Quantité × Taux »**
  Usage réduit la quantité (Engineering), Rate réduit le taux (FinOps central).
- **« Engineering gère l'usage, le central gère les taux »**
  Principe 3 pour l'usage, principe 5 pour les taux ; Procurement négocie les contrats.
- **« Coverage regarde l'usage, Utilization regarde l'engagement »**
  Couverture basse = on paie l'on-demand ; utilisation basse = on paie du vide (*vacancy*).
- **« Un engagement est un coupon, pas une ressource »**
  S'il n'y a rien à couvrir, le coupon est payé quand même.
- **« Plus c'est rigide, plus c'est remisé »**
  Resource-based 3 ans > spend-based 1 an ; standard > convertible ; la flexibilité se paie.
- **« Couvre les creux, pas les pics »**
  Au-delà de la base stable, la vacancy mange l'ESR.
- **« Spot = soldes avec préavis d'expulsion »**
  Très remisé mais récupérable à tout moment : batch tolérant aux pannes, sans état.
- **« Shelfware = étagère pleine ; true-up oui, true-down non »**
  Des licences payées dorment sur l'étagère, et le contrat ne laisse que monter le volume.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| **~80 %** | Utilisation cible des engagements resource-based sur usage stable (*upper waterline*) | 100 % en permanence n'est pas réaliste |
| **< 9 mois** | Break-even maximum recommandé pour un engagement | « 80 / 9 / 10 » |
| **> 10 %** | ROI minimum d'un engagement | « 80 / 9 / 10 » |
| **≥ 90 %** | Économies par dollar engagé visées pour le spend-based, face à un seuil de pic d'usage variable (*« purchasing commitments with at least 90% savings per dollar of commitment »*) | Le repère propre au spend-based |
| **Au jour près** | Résolution de détection des engagements inutilisés | |
| **Toute l'année** | Étaler les achats pour que certains engagements expirent toujours | L'échelle d'achats (laddering) |
| **1 ou 3 ans** | Durée habituelle d'un engagement | Plus long = plus remisé |
| **8 / 8,9 / 10 mois** | Break-even de l'exemple officiel (12 mois, 33 % de remise) à 100 / 90 / 80 % d'utilisation | Durée × (1 − remise) ÷ utilisation |
| **0 % / 23 % / 46 %** | ESR médian, 75e et 98e percentile du playbook ESR (données AWS d'un éditeur) | Ordre de grandeur, pas une cible |
| **≥ 50 %** | Avance minimale d'un Partial Upfront AWS (approfondissement : propre à AWS, peu probable à l'examen) | |
| **60 à 90 jours** | Données d'usage à analyser avant un renouvellement (revue mensuelle de l'utilisation) | |
| **0 à 100** | Échelle du COIN (plus haut = mieux) ; exemple officiel ≈ 87,7 | COIN 85 = 15 % de gaspillage |
| **1,0** | PUE idéal : toute l'énergie du site va aux équipements IT | Plus bas = mieux |
| **5 axes** | Trade-off model : coût, valeur, souveraineté, résilience, durabilité | |
| **7 / 3 / 4 / 3 / 6** | Activités officielles : Architecting, Usage (blocs), Rate (blocs), Licensing (blocs), Sustainability | Dans l'ordre des 5 capabilities |
| **2024 / 2026** | Fusion des domaines Usage + Rate et création d'Architecting et Licensing / renommages actuels | |

## Pièges d'examen
- « Chaque équipe achète ses propres réservations » → caractéristique **Crawl** ; la cible est un achat **centralisé** en portefeuille.
- « Viser 100 % de couverture » → risqué : sans usage réel derrière, l'utilisation chute et l'ESR baisse. Couvrir la base stable.
- « Attendre la fin de tout le rightsizing avant d'acheter le moindre engagement » → **faux** : attendre coûte plus cher qu'une approche équilibrée (« usage d'abord, mais n'attends pas »).
- « Tout acheter en une fois, au même mois » → à éviter : **étaler les achats sur l'année** pour qu'il y ait toujours des expirations à réévaluer.
- « Le spot convient à tous les workloads » → **faux** : récupérable à tout moment, architecture adaptée requise.
- « Coverage et utilization, c'est pareil » → **faux**.
- « Une utilisation de 80 % est un échec » → **faux** : c'est le repère cité pour le resource-based stable ; 100 % n'est pas réaliste en permanence.
- « Le spend-based donne la plus forte remise » → **faux** : il est plus **flexible**, mais en général moins remisé que le resource-based.
- « Le FinOps négocie seul l'accord d'entreprise » → **faux** : c'est **Procurement**, avec les données d'usage du FinOps.
- « Engineering décide seul des achats d'engagements » → **faux** : Engineering partage ses plans ; l'achat est central.
- « Optimiser = couper » → **faux** : on arbitre coût, performance, qualité, durabilité, avec des **value thresholds**.
- « Les licences se gèrent au renouvellement » → **Crawl** ; cible : FinOps impliqué **avant** la signature.
- « Remises et durabilité vont toujours dans le même sens » → **faux** : un engagement peut freiner la réduction de taille.
- « Rightsizing est une capability » → **non**, c'est une pratique de **Usage Optimization** (ancien nom de la capability : Workload Optimization).
- « Un RI convertible donne la plus forte remise » → **faux** : la flexibilité se paie, le **standard** est plus remisé.
- « Payer d'avance donne toujours plus de remise » → vrai **chez AWS** (All Upfront > Partial > No Upfront) ; **pas chez Azure** (aucune remise en plus pour l'avance) ; **GCP** facture au mois. Plus d'avance = plus de trésorerie immobilisée.
- « Le paiement *all upfront* fausse durablement le coût de l'équipe » → pas si l'on alloue en **amorti** : l'upfront est étalé sur la durée.
- « Carbon intensity = carbone par euro dépensé » → **faux** : c'est le carbone **par unité d'énergie** ; le carbone par unité de dépense est un autre KPI.
- « Un PUE plus élevé est meilleur » → **faux** : **1,0 = idéal**.
- Calcul : ne pas confondre **ESR** (économies ÷ coût on-demand) et **taux de remise** de l'engagement : l'ESR est presque toujours **inférieur** à la remise affichée.
- Calcul : break-even avec le **taux payé** (12 × 0,60 = 7,2 mois pour 40 % de remise), pas avec la remise (12 × 0,40).

## Exercice pratique
**Durée : 45 min.** Données fictives, montants en € « équivalent on-demand » (ODE) par mois.

**Partie A — Engagement (25 min)**
La flotte de calcul éligible (VMs + clusters Databricks) coûte **20 000 €/mois** à l'on-demand : une base **stable 24/7 de 16 000 €** et des pics variables de 4 000 €. Le FinOps achète un engagement **1 an**, remise **35 %**, dimensionné pour couvrir **16 000 € ODE/mois**.
1. Coût mensuel et annuel de l'engagement ?
2. Coverage et utilization ?
3. Dépense mensuelle réelle et ESR ? Vérifier avec le « modèle mental » U × C × D (variante d'approfondissement, voir la fiche détaillée).
4. Break-even (mois) ? Respecte-t-il le repère du framework ?
5. À partir du mois 5, Engineering fait du rightsizing et du scheduling : l'usage éligible baisse de **30 %** et devient plat à **14 000 € ODE/mois** (simplification). Recalculer utilization, coverage, waste mensuel et waste %, ESR, break-even à cette utilisation, waste total sur les mois 5 à 12. L'engagement reste-t-il rentable ?
6. Quelle leçon pour le séquencement usage / rate ? Quel engagement aurait été optimal ?

**Partie B — Actions d'usage (20 min)** : pour chaque ressource, choisir le levier (rightsizing, scheduling, autoscaling, suppression, spot, modernisation, tiering, récupération de licences, ne rien faire) et le persona qui agit.

| # | Ressource | Constat |
|---|---|---|
| 1 | VM de dev, 0,50 €/h, allumée 24/7 (730 h/mois) | Utilisée 10 h/jour, 5 jours/semaine |
| 2 | VM base de données prod, non scalable | CPU p95 12 %, mémoire 20 % depuis 3 mois ; couverte par une réservation |
| 3 | 2 To de disques managés non attachés | Depuis 4 mois |
| 4 | Front web | Trafic ×4 chaque jour entre 12 h et 14 h |
| 5 | ETL nocturne Spark | Idempotent, relançable, sans état |
| 6 | Cluster Databricks all-purpose | Pas d'auto-termination, idle la nuit et le week-end |
| 7 | VMs d'ancienne génération | Une génération plus récente coûte 15 % de moins à performance égale |
| 8 | Logs de 3 ans en stockage chaud | Lus moins d'une fois par an |
| 9 | Gain de 15 €/mois identifié | Demande 2 jours d'ingénierie et un changement risqué |
| 10 | Outil SaaS, 200 sièges | 120 utilisateurs actifs ; contrat avec true-up sans true-down |

<details><summary>Solution détaillée</summary>

**Partie A**
1. Coût = 16 000 × (1 − 0,35) = **10 400 €/mois**, soit **124 800 €/an**.
2. Coverage = 16 000 ÷ 20 000 = **80 %**. Utilization = **100 %** (la base stable de 16 000 € consomme tout l'engagement à chaque heure).
3. Dépense = 10 400 (engagement) + 4 000 (pics à l'on-demand) = **14 400 €**. ESR = 1 − 14 400 ÷ 20 000 = **28 %**. Modèle mental : 100 % × 80 % × 35 % = 28 % ✓ (identique car utilisation = 100 %).
4. Break-even = 124 800 ÷ 16 000 = **7,8 mois** (= 12 × 0,65 ÷ 1,00). < 9 mois → **conforme** au repère.
5. Après la baisse :
   - Utilization = 14 000 ÷ 16 000 = **87,5 %** ; Coverage = 14 000 ÷ 14 000 = **100 %**.
   - Engagement inutilisé = 2 000 € ODE → waste = 2 000 × 0,65 = **1 300 €/mois** ; waste % = 1 300 ÷ 10 400 = **12,5 %**.
   - Dépense = 10 400 € (plus aucun on-demand) ; ESR = 1 − 10 400 ÷ 14 000 = **25,7 %** (baisse alors que la coverage est à 100 % : le vide coûte). Le modèle mental donnerait 87,5 % × 100 % × 35 % = 30,6 % → il **surestime** quand l'utilisation < 100 %.
   - Break-even à 87,5 % = 12 × 0,65 ÷ 0,875 = **8,9 mois** : à la limite des 9 mois.
   - Waste total mois 5–12 = 8 × 1 300 = **10 400 €**.
   - Toujours rentable : sans engagement on paierait 14 000 €/mois, avec 10 400 € → **3 600 €/mois** économisés. Mais 12,5 % du coût de l'engagement est perdu (vacancy) et l'utilisation (87,5 %) reste au-dessus du repère ~80 %.
6. Leçon : coordonner usage et rate. Le rightsizing était prévisible → engager seulement la base **post-optimisation**. Engagement de 14 000 € ODE → coût 9 100 €/mois, utilization 100 %, ESR = 1 − 9 100 ÷ 14 000 = **35 %**, zéro waste. Mais ne pas attendre 4 mois sans rien acheter : on aurait pu engager ~14 000 € dès le mois 1 (base sûre), puis ajuster. Étaler les achats aide à réajuster.

**Partie B**

| # | Levier | Persona | Détail |
|---|---|---|---|
| 1 | **Scheduling** | Engineering | 50 h/sem × 4,33 ≈ 217 h → 108 € au lieu de 365 € : **≈ 257 €/mois** (−70 %) |
| 2 | **Rightsizing** (taille inférieure) | Engineering + FinOps | Disruptif → fenêtre planifiée ; FinOps vérifie l'impact sur la réservation (échange, réaffectation) pour éviter la double comptabilisation |
| 3 | **Suppression** (waste) | Engineering | Snapshot si rétention requise, puis supprimer ; prévenir par nettoyage automatisé |
| 4 | **Autoscaling** | Engineering | Usage cyclique → scaling dynamique plutôt qu'un dimensionnement au pic |
| 5 | **Spot** | Engineering (+ Product) | Tolérant aux interruptions ; compte comme rate ou usage optimization |
| 6 | **Scheduling / idle** : auto-termination, cluster policies, job clusters | Engineering, FinOps pour la policy | Contrôle « au moment de la consommation » = Run |
| 7 | **Modernization** | Engineering | Vérifier les engagements resource-based liés à l'ancienne famille |
| 8 | **Storage tiering** / lifecycle | Engineering | Tier froid ou archive, selon la rétention légale |
| 9 | **Ne rien faire** | FinOps | Sous le **value threshold** : coût et risque > gain |
| 10 | **Récupérer les licences** (Licensing & SaaS) | ITAM/SAM + Procurement | Active-to-Provisioned = 60 % ; réaffecter les 80 sièges, négocier une baisse au renouvellement (pas de true-down en cours de contrat) |

</details>

## Questions d'entraînement

**Q1.** *(Rate Optimization — calcul)* Eligible compute usage is worth $50,000/month at on-demand rates. Active commitments cover $35,000 of it. What is the commitment coverage?
A. 30 %
B. 70 %
C. 143 %
D. It cannot be calculated without the utilization rate
<details><summary>Réponse</summary>

**B.** Coverage = usage couvert ÷ usage éligible = 35 000 ÷ 50 000 = 70 %.
A : c'est la part **non couverte** (payée à l'on-demand). C : ratio inversé. D : coverage et utilization sont indépendantes ; l'utilisation n'est pas nécessaire ici.
</details>

**Q2.** *(Rate Optimization — calcul)* A team holds a commitment of $10,000/month. Only $8,500 of it was applied to running resources last month. What are the commitment utilization and the commitment discount waste percentage?
A. Utilization 85 %, waste 15 %
B. Utilization 85 %, waste 0 % because the discount still applied
C. Utilization 118 %, waste 18 %
D. Utilization 15 %, waste 85 %
<details><summary>Réponse</summary>

**A.** Utilization = 8 500 ÷ 10 000 = 85 % ; waste = 1 500 ÷ 10 000 = 15 % (la *vacancy* est payée quand même).
B : l'engagement inutilisé est payé, c'est du gaspillage. C : ratio inversé. D : valeurs inversées.
</details>

**Q3.** *(Rate Optimization — calcul)* Last month the organization's compute would have cost $100,000 at on-demand rates. With all commitment discounts applied, it actually paid $78,000. What is the Effective Savings Rate?
A. 78 %
B. 28 %
C. 22 %
D. Equal to the average discount rate of the commitments
<details><summary>Réponse</summary>

**C.** ESR = 1 − (78 000 ÷ 100 000) = 22 %.
A : c'est le ratio payé ÷ on-demand, pas l'économie. B : 22 000 ÷ 78 000 (mauvais dénominateur ; on divise par la dépense ODE). D : l'ESR intègre coverage et utilization, il est en général **inférieur** à la remise affichée.
</details>

**Q4.** *(Rate Optimization — calcul)* A 1-year commitment gives a 40 % discount and is expected to run at 100 % utilization. Approximately when does it break even, and does it meet the framework's risk guidance?
A. 4.8 months; yes
B. 7.2 months; yes, it is under 9 months
C. 7.2 months; no, break-even should be under 6 months
D. 12 months; commitments only break even at term end
<details><summary>Réponse</summary>

**B.** Break-even ≈ 12 × (1 − 0,40) ÷ 1,00 = 7,2 mois ; le framework recommande un break-even **sous 9 mois**.
A : 12 × 0,40, on a multiplié par la remise au lieu du taux payé. C : bon calcul, mauvais repère. D : faux, l'engagement est « remboursé » dès que la valeur on-demand consommée égale son coût total.
</details>

**Q5.** *(Usage Optimization — calcul)* A team's monthly cost is $40,000. Identified savings opportunities total $6,000. What is its Cost Optimization Index (COIN) score?
A. 15
B. 85
C. 115
D. 6.7
<details><summary>Réponse</summary>

**B.** COIN = [1 − (6 000 ÷ 40 000)] × 100 = 85.
A : c'est le % de gaspillage, pas le COIN (qui est l'inverse). C : signe inversé. D : ratio inversé (40 000 ÷ 6 000).
</details>

**Q6.** *(Usage + Rate Optimization)* Engineering plans a 6-month rightsizing program. Finance proposes buying no commitments at all until it is finished. What does the FinOps Framework suggest?
A. Agree: usage optimization must always be fully complete before any rate optimization
B. Buy commitments for 100 % of current usage now to lock in savings
C. Take a balanced approach: commit to the stable baseline expected to remain after optimization, and keep iterating
D. Skip commitments and rely only on spot instances
<details><summary>Réponse</summary>

**C.** Le framework : idéalement l'usage d'abord, mais **attendre une optimisation complète coûte en général plus cher** qu'une approche équilibrée.
A : trop rigide, on paie l'on-demand pendant 6 mois. B : sur-engagement, l'utilisation chutera après le rightsizing. D : le spot ne convient pas à tous les workloads et exige une architecture adaptée.
</details>

**Q7.** *(Rate Optimization)* Which workload is the best candidate for spot or preemptible capacity?
A. A stateful production database with strict uptime requirements
B. A fault-tolerant, restartable nightly batch processing job
C. A licensed application bound to a specific host for compliance
D. The steady 24/7 baseline of the main customer-facing API
<details><summary>Réponse</summary>

**B.** Le spot peut être **récupéré** par le fournisseur : il convient aux workloads interruptibles et relançables.
A : une interruption casserait la disponibilité. C : contraintes de licence et d'hôte incompatibles avec une capacité récupérable. D : une base stable 24/7 se couvre plutôt avec un engagement.
</details>

**Q8.** *(Rate Optimization)* All else equal, which option typically gives the deepest discount?
A. A 1-year spend-based commitment covering many compute families and regions
B. A 3-year resource-based commitment for a specific instance size in one region
C. On-demand pricing with a monthly invoice
D. A 1-year spend-based commitment with no upfront payment
<details><summary>Réponse</summary>

**B.** Le framework : la remise augmente avec la **restriction** (durée longue, ressource précise, une région).
A et D : le spend-based est plus flexible donc en général moins remisé ; 1 an < 3 ans. C : l'on-demand n'a pas de remise.
</details>

**Q9.** *(Licensing & SaaS)* A company already owns software licenses with portability rights and wants to apply them to VMs in a public cloud instead of paying for license-included images. Which concept is this?
A. True-up
B. Bring Your Own License (BYOL)
C. Shelfware
D. Negotiated discount
<details><summary>Réponse</summary>

**B.** Le BYOL réutilise des licences existantes dans le cloud, selon les règles de l'éditeur (ex. Azure Hybrid Benefit).
A : le true-up augmente le nombre de licences d'un contrat. C : le shelfware, ce sont des licences payées et inutilisées. D : une remise négociée est un accord contractuel avec un fournisseur sur des objectifs de dépense.
</details>

**Q10.** *(Sustainability)* A team keeps an oversized resource because it is covered by a 3-year reservation, even though a smaller size would meet demand. From a FinOps Sustainability perspective, what is the best response?
A. Nothing: the reservation makes the resource cost-efficient, so it is also carbon-efficient
B. Make the cost vs carbon trade-off visible, and in future buy commitments only for the level actually required
C. Cancel all commitments, since sustainability always overrides cost
D. Move the workload to the cheapest region regardless of its carbon intensity
<details><summary>Réponse</summary>

**B.** Le framework cite ce cas : une remise peut **décourager la réduction de taille**, au détriment du carbone ; il faut rendre l'arbitrage visible et n'engager que le nécessaire.
A : « remisé » ne veut pas dire « efficace » : la ressource surdimensionnée génère du *carbon waste*. C : le FinOps arbitre, il n'impose pas une dimension à tout prix. D : la région la moins chère peut être plus carbonée, c'est un autre arbitrage.
</details>

**Q11.** *(Rate Optimization — personas)* Several business units each buy their own reservations when their spend spikes. Who should coordinate the commitment portfolio, and why?
A. Each engineering team, because principle 3 makes them own their usage
B. The central FinOps team, because rate and commitment optimization are best centralized for economies of scale, letting engineers focus on usage
C. Procurement alone, because it negotiates all vendor contracts
D. Finance alone, because commitments are prepaid
<details><summary>Réponse</summary>

**B.** Principe 5 : rate, commitment and discount optimization are best centralized ; le central suit **tous** les engagements en portefeuille. Le scénario décrit un niveau **Crawl**.
A : le principe 3 concerne l'**usage**, pas l'achat des taux. C : Procurement négocie les remises contractuelles, avec les données FinOps, mais ne gère pas seul le portefeuille. D : Finance modélise prépaiement et approbations, mais ne pilote pas seule.
</details>

**Q12.** *(Architecting & Workload Placement)* During a data-center-to-cloud migration, both environments run in parallel for six months and costs exceed the business case. Which concept and KPI best fit?
A. Shelfware; License Utilization Rate
B. Transition states; transition-state duration and incremental cost
C. Commitment vacancy; Commitment Utilization Score
D. Anomaly; Cost Optimization Index
<details><summary>Réponse</summary>

**B.** Double run, déploiements progressifs et décommissionnement sont des **transition states** qui créent des coûts imprévus ; le framework suit leur durée et leur coût incrémental.
A : concerne les licences inutilisées. C : concerne les engagements inutilisés. D : une anomalie est un écart imprévu (domaine Understand) ; le COIN mesure les opportunités de Usage Optimization, pas un double run planifié.
</details>

**Q13.** *(Rate Optimization — terminologie)* Which commitment payment option typically yields the highest discount, and how should its cost be shown to the consuming team?
A. No Upfront; billed monthly as incurred
B. All Upfront; amortized over the commitment term
C. Partial Upfront; charged entirely to the central FinOps budget
D. All Upfront; charged in full to the team in the purchase month
<details><summary>Réponse</summary>

**B.** AURI / PURI / NURI = All, Partial, No Upfront. Chez AWS, plus on paie d'avance, plus la remise est forte (pas chez Azure) ; la terminologie précise que l'upfront peut être **amorti** sur la durée, ce qui évite de fausser le coût de l'équipe.
A : moins remisé. C : la répartition se décide en Allocation, pas par option de paiement. D : en coût facturé, tout tombe le mois d'achat et la vision de l'équipe est faussée.
</details>

**Q14.** *(Rate Optimization — flexibilité)* An engineering team plans to rightsize many instances to smaller sizes in the same family next quarter. Which commitment feature most reduces the risk of unused commitments?
A. Standard reserved instances with zonal scope
B. Instance size flexibility
C. Capacity reservation
D. Longer commitment length
<details><summary>Réponse</summary>

**B.** Avec l'*instance size flexibility*, la remise s'applique automatiquement aux autres tailles de la même famille : le rightsizing ne crée pas de vacancy. Cela illustre le lien rightsizing ↔ engagements.
A : la portée zonale et le standard réduisent la flexibilité. C : sert à garantir de la capacité, pas à suivre un changement de taille. D : allonger la durée augmente le risque.
</details>

## Auto-test
1. Différence entre coverage et utilization ?
<details><summary>Réponse</summary>Coverage = part de l'usage éligible couverte par des engagements actifs. Utilization = part de l'engagement acheté réellement consommée. Couverture basse = on paie l'on-demand ; utilisation basse = on paie du vide (vacancy).</details>

2. Qui porte principalement l'usage optimization, et qui la rate optimization ?
<details><summary>Réponse</summary>Usage : Engineering (principe 3), guidé par la stratégie FinOps. Rate : le FinOps central (l'équipe FinOps) mène, avec Procurement et Leadership (principe 5) ; Procurement négocie les remises contractuelles, Finance modélise le prépaiement.</details>

3. Savings Plans : spend-based ou resource-based ? Lequel est le plus remisé ?
<details><summary>Réponse</summary>Spend-based (engagement sur un montant). Les Reserved Instances et Committed Use Discounts sont resource-based, plus restrictifs donc en général plus remisés.</details>

4. Qu'est-ce qu'un true-up dans un contrat de licence ?
<details><summary>Réponse</summary>L'augmentation du nombre de licences en cours de contrat, en général sans « true-down » possible (pas de réduction).</details>

5. Quels sont les trois repères chiffrés de Rate Optimization, et quel levier réduit à la fois coût et émissions ?
<details><summary>Réponse</summary>Utilisation ~80 % pour les engagements resource-based stables, break-even sous 9 mois, ROI > 10 %. Le levier commun coût + carbone : l'efficacité d'usage (usage efficiency).</details>

## Sources
- Domaine : https://www.finops.org/framework/domains/optimize-usage-cost/
- Architecting & Workload Placement : https://www.finops.org/framework/capabilities/architecting-workload-placement/
- Usage Optimization : https://www.finops.org/framework/capabilities/usage-optimization/
- Rate Optimization : https://www.finops.org/framework/capabilities/rate-optimization/
- Licensing & SaaS : https://www.finops.org/framework/capabilities/licensing-saas/
- Sustainability : https://www.finops.org/framework/capabilities/sustainability/
- Principes : https://www.finops.org/framework/principles/
- Terminologie (coverage, commitment utilization, break-even point, vacancy, waste, negotiated discount, AURI/PURI/NURI, convertible/standard, instance size flexibility, discount scope, capacity reservation, PUE, carbon intensity, carbon efficiency) : https://www.finops.org/assets/terminology/
- Playbook ESR : https://www.finops.org/wg/how-to-calculate-effective-savings-rate-esr/
- Commitment Discounts Overview (break-even, couverture, central vs décentralisé) : https://www.finops.org/wg/commitment-based-discounts-overview/
- FOCUS, cas d'usage ESR : https://focus.finops.org/docs/use-cases/v1-5/determine-effective-savings-rate
- Changements 2026 (renommages) : https://www.finops.org/insights/2026-finops-framework/
- Changements 2024 (fusion des domaines Usage et Rate) : https://www.finops.org/insights/2024-finops-framework/

Contenu paraphrasé du FinOps Framework (FinOps Foundation, licence CC BY 4.0).
