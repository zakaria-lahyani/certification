# Domaine 3 : Optimize Usage & Cost
> FinOps Certified Practitioner · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [Architecting & Workload Placement](05-optimize-usage-cost/01-architecting-placement.md) — 7 activités, trade-off model, transition states (double run chiffré), design variance, shift left, maturité, KPIs
- [Usage Optimization](05-optimize-usage-cost/02-usage-optimization.md) — rightsizing, scheduling, autoscaling, waste, value thresholds, COIN pas à pas, Auto-scaling Efficiency Rate, PUE / WUE
- [Rate Optimization](05-optimize-usage-cost/03-rate-optimization.md) — resource-based vs spend-based, spot, coverage vs utilization, optimal coverage point, ESR (dont FOCUS), break-even, portefeuille central et repères 80 / 9 / 10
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
| **Resource Utilization & Efficiency** + **Workload Management & Automation** → **Workload Optimization** | **Usage Optimization** | Fusion des 2 anciennes capabilities (date exacte : à vérifier, ~2024) ; renommée en 2026 pour couvrir tous les scopes |
| **Managing Commitment Based Discounts** | **Rate Optimization** | Élargie à tous les leviers de taux (remises négociées, spot, etc.) |
| **Architecting for Cloud** (créée en 2024) | **Architecting & Workload Placement** | 2026 : ajout du placement entre catégories technologiques |
| **Cloud Sustainability** | **Sustainability** | 2026 : au-delà du cloud public (on-prem, SaaS, colocation, postes de travail) |
| Licensing & SaaS (créée en 2024) | Licensing & SaaS | Inchangée |
| *Onboarding Workloads* (domaine Manage) | partiellement dans Architecting & Workload Placement ? | **(à vérifier)** : la page actuelle définit l'*onboarding* comme l'exécution de la décision de placement, sans annoncer de fusion |

→ « **Rightsizing** » n'a **jamais été une capability** : c'est une pratique de Usage Optimization. « Managing Shared Cost » relève du domaine *Understand Usage & Cost* (Allocation), pas de celui-ci.

### Usage vs Rate : la distinction centrale
> Coût = **quantité utilisée × taux**. Usage Optimization agit sur la quantité, Rate Optimization sur le taux.

| | **Usage Optimization** | **Rate Optimization** |
|---|---|---|
| Idée | **Consommer moins** (ou mieux) pour le résultat requis | **Payer moins cher** ce dont on a besoin |
| Leviers | Rightsizing, suppression du gaspillage, scheduling, autoscaling, modernisation, déplacement temporel ou géographique | Engagements (resource-based, spend-based), remises négociées, spot, programmes spéciaux, marketplace, BYOL |
| Qui fait le travail | **Engineering** (décentralisé), guidé par une stratégie définie avec FinOps et Product | **FinOps Practitioner, en central**, avec Procurement, Finance, Leadership |
| Principe lié | 3 : *Everyone takes ownership for their technology usage* (décisions d'architecture et d'usage **décentralisées**) | 5 : *FinOps should be enabled centrally* (« rate, commitment and discount optimization are best centralized » : économies d'échelle, et les ingénieurs restent concentrés sur l'usage) |

**Séquencement** : idéalement l'usage d'abord, **mais attendre une optimisation complète coûte en général plus cher qu'une approche équilibrée**. On engage donc la **base stable** qui survivra aux optimisations connues, et on itère.
**Conflits à gérer** : un rightsizing peut rendre un engagement inutile (ressource disparue sous sa forme d'origine) et les économies peuvent être **comptées deux fois**. N'engager que le niveau réellement nécessaire.
**Spot** peut être compté comme rate **ou** usage optimization (le framework le dit explicitement).

### Architecting & Workload Placement
- **Définition** : *« Designing and modernizing solutions with cost awareness and efficiency to maximize business value »* ; plus **évaluer et orienter l'endroit où tournent les workloads** entre catégories (public cloud, private cloud, data center…), avec visibilité sur coût, usage et impact.
- **Activités officielles (7)** : *Manage architecting and workload placement strategy* (rôles, cadence de revue, critères) · *Evaluate workloads for attention* (candidats repérés par la demande et les signaux de coût, usage, valeur) · *Understand cost-effective designs and usage patterns* (y compris les **effets de second ordre**) · *Build the decision case* (business case, comparaison des options, mesures de succès) · *Plan implementation and change* (séquencement, critères d'acceptation, **transition states**) · *Coordinate execution* (transparence coût/usage pendant le déploiement) · *Establish an effective review cadence and continuously modernize* (revues répétables, leçons réinjectées dans les standards).
- Couvre la **nouvelle demande et le changement de l'existant** : modernisation, re-platforming, relocalisation, remplacement, consolidation, retrait.
- Concepts clés :
  - **Trade-off model** documenté : coût, valeur, **souveraineté**, **résilience**, **durabilité** ;
  - **Shift left** : le modèle d'arbitrage de la conception **suit le workload jusqu'au build** ;
  - **Onboarding** : exécuter la décision de placement choisie ;
  - **Transition states** : double run, déploiements progressifs, décommissionnement → impacts financiers et carbone **imprévus** ;
  - **Design variance** (Run) : ce qui est construit est comparé à ce qui était modélisé, l'écart nourrit les patterns.
- Maturité : **Crawl** cas par cas, patterns par défaut et règles empiriques, pas de modèle documenté, gouvernance informelle → **Walk** processus structuré, modèle documenté, revues à cadence régulière → **Run** approche continue, droits de décision clairs, IaC et **policy as code**, évaluation post-changement systématique.
- Personas : **Engineering** modélise les arbitrages et exécute ; **FinOps** relie les options aux objectifs et apporte l'aide à la décision ; **Product** définit résultats et priorités ; **Finance** évalue la viabilité et suit les bénéfices ; **Leadership** fixe les garde-fous et **approuve les arbitrages** et le réinvestissement des économies ; Allied (Security, ITAM, ITFM, Sustainability) apportent les contraintes.
- KPIs : tendance du **coût unitaire**, **bénéfices réalisés vs business case**, écart de prévision des workloads modifiés, **durée et coût incrémental des transition states**, adoption des patterns et design variance.

### Usage Optimization
- **Définition** : s'assurer que les ressources sont **bien choisies, bien dimensionnées et ne tournent que quand c'est nécessaire** (*properly selected, correctly sized, only run when needed*), pour répondre aux exigences au **coût et à l'impact environnemental les plus bas**. Le travail est fait surtout par **Engineering**.
- **Activités officielles (3 blocs)** : **Creating a Usage Optimization Strategy** (évaluer les workloads cloud, SaaS et on-prem ; seuils valeur/risque ; cibles coût, performance, durabilité) · **Managing Usage Optimizations** (recommandations actionnables, priorisation prod / hors prod, délais et propriétaires convenus avec Engineering) · **Understanding Where Opportunities Have Value** (bénéfice et ROI face à l'effort, au risque et à la perturbation, classement cohérent).
- **Sorties officielles** : guidance pour **Procurement** sur les changements d'usage qui touchent contrats et engagements, entrées pour la planification et la prévision, **mini business case** par optimisation, données de reporting durabilité.
- **Stratégie d'usage** : types de ressources prioritaires, **seuils valeur/risque** par workload, KPIs cibles, règles d'arbitrage coût / qualité / performance / environnement.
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
- Maturité : **Crawl** stratégie de base, revues manuelles périodiques, recommandations informelles → **Walk** stratégie différenciée, estimation gain/effort, suivi réel vs estimé, automatisation basique → **Run** KPIs financiers, opérationnels et durabilité, automatisation large (idle, rightsizing), tri automatique, suivi de bout en bout, benchmarking.
- Personas : **FinOps** porte la stratégie, trie les opportunités, récupère la capacité inutilisée, suit les recommandations ; **Engineering** applique rightsizing et élasticité, fixe rétention et expiration ; **Finance** chiffre le coût de la sous-utilisation, intègre les économies aux budgets ; **Procurement** aligne contrats et engagements sur les changements d'usage prévus ; **Product** fixe les limites de performance et la demande ; **Leadership** sponsorise.
- KPIs :
  - **COIN** (*Cost Optimization Index*) = **[1 − (Total Savings Opportunity ÷ Total Cost)] × 100** (0–100, « inverse du gaspillage » ; ex. officiel : 500 $ de coût, 61,67 $ d'opportunité → ≈ 87,7) ;
  - **Optimization ROI** = (Cost Savings + Performance Gains) ÷ Implementation Cost ;
  - **Auto-scaling Efficiency Rate** = coût d'un provisionnement à capacité maximale ÷ coût de l'autoscaling pour la même demande (plus haut = mieux) ;
  - taux et délai de résolution des recommandations, couverture de l'automatisation.

### Rate Optimization
- **Définition** : gérer les **taux payés** pour les ressources de chaque catégorie technologique : remises négociées, engagements, remises d'usage et programmes spéciaux, ressources interruptibles (spot).
- **Activités officielles (4 blocs)** : **Create a commitment discount strategy** (avec Engineering : besoins et flexibilité ; remise cible par catégorie technologique) · **Support negotiated discounts** (avec Procurement : consommation passée et prévue, drivers de coût) · **Manage Commitment Discounts** (choisir les types, calculer bénéfice, impact et **vacancy**, rapporter la couverture) · **Use other mechanisms to optimize rate** (spot, marketplace, offres promotionnelles, autre catégorie ou autre lieu).
- **Engagements** = des **« coupons »** qui *peuvent couvrir* certaines ressources en cours d'exécution ; ce ne sont pas des ressources. **Si rien ne tourne pour les consommer, on paie quand même.**

| Type | Exemples (indicatifs) | Engagement sur | Remise | Flexibilité |
|---|---|---|---|---|
| **Resource-based** | Reserved Instances, Committed Use Discounts, réservations | Une **quantité d'usage** d'une ressource précise (type, région, taille) | Plus forte | Faible : risque de sous-utilisation si l'archi change |
| **Spend-based** | Savings Plans, Flex CUDs | Un **montant de dépense** sur 1 ou 3 ans | Un peu moindre | Forte (plusieurs familles, régions) ; risque de sur-engagement |
| **Negotiated discount** | Accord d'entreprise (EDP, MACC… noms fournisseurs) | Objectifs de dépense ou d'usage contractuels | Variable, souvent confidentielle (NDA) | Géré par **Procurement**, données d'usage fournies par FinOps |
| **Spot / preemptible** | Spot VMs | Aucun | Très forte | Capacité **récupérable** par le fournisseur → changement d'architecture, consulter Engineering |
| **On-demand** | Tarif par défaut | Aucun | 0 | Totale : workloads nouveaux, imprévisibles, courts |

- **Vocabulaire des engagements** (terminologie officielle) :

| Terme | Sens | À retenir |
|---|---|---|
| **Commitment Length** | Durée de l'engagement, en général **1 ou 3 ans** | Plus long = plus remisé |
| **Payment Option** : **AURI / PURI / NURI** | *All Upfront*, *Partial Upfront*, *No Upfront* Reserved Instance | Chez AWS, plus on paie d'avance, plus la remise est forte ; Azure ne donne pas de remise de plus pour l'avance, GCP facture au mois ; l'**upfront** s'amortit sur la durée (EffectiveCost) |
| **Standard vs Convertible** (RI AWS) | Standard : ni conversion ni changement pendant toute la durée · Convertible : on peut changer les caractéristiques | Convertible = plus flexible, **moins remisé** |
| **Instance Size Flexibility** | La remise s'applique automatiquement à d'autres **tailles** de la même famille | Réduit le risque après un rightsizing |
| **Zone Flexibility** / **Commitment Scope** | Portée régionale ou zonale de l'engagement | Régional = plus flexible |
| **Discount Scope** | Contexte de facturation où la remise s'applique (compte de facturation, projet, abonnement) | Partage entre comptes ou non |
| **Capacity Reservation** | **Garantir de la capacité** dans une région ou une zone | Garantit la capacité ; ce n'est pas d'abord un levier de remise *(à vérifier selon le fournisseur)* |
| **Queueing Purchase** | Planifier à l'avance l'achat d'un engagement (date, type) | Pour remplacer un engagement qui expire sans trou de couverture |
| **Commitment Renewal Mechanism** | Renouvellement manuel, automatique ou planifié | Lien avec « prévenir des expirations » |
| **Commitment Volume Discounts** | Remise supplémentaire pour un gros portefeuille d'engagements | Argument de plus pour l'achat central |
| **Tenancy** | Matériel dédié à une organisation ou partagé | Le dédié coûte en général plus cher (à vérifier) |

- Règle du framework : **plus c'est restrictif, plus c'est remisé** (3 ans, taille précise, une région > 1 an spend-based multi-familles multi-régions).
- **Achat centralisé** : l'équipe FinOps centrale coordonne et **suit tous les engagements**, même ceux achetés par d'autres équipes ; analyse au niveau du **portefeuille**, pas par sous-compte. (Le décentralisé a un avantage : l'équipe qui porte le gaspillage valide mieux ses prévisions ; mais le framework privilégie le central.)
- **Shift left** : comparer prix et options d'engagement **avant** l'achat. **FOCUS** inclut un jeu de données dédié aux engagements contractuels (suivi multi-fournisseurs).

#### Formules à connaître (calculs d'examen)

| Métrique | Formule | Lecture |
|---|---|---|
| **Coverage** | Usage éligible couvert ÷ usage éligible total | « % des workloads éligibles couverts par des engagements actifs » ; trop bas = on paie l'on-demand |
| **Utilization** (*Commitment Utilization Score*) | (Used Commitment ÷ Total Commitment) × 100 | Proche de 100 % = idéal ; bas = *shelfware* |
| **Commitment discount waste %** | Coût de l'engagement inutilisé ÷ coût total de l'engagement × 100 | Terme officiel de la partie inutilisée : **Vacancy** |
| **ESR** option 2 | **1 − (Dépense réelle avec remises ÷ Dépense équivalente à l'on-demand)** | La plus simple pour un calcul |
| **ESR** option 1 | (Économies des remises − coût pour les obtenir) ÷ dépense ODE | Inclut outils, temps, prestations |
| ESR (FOCUS) | (ContractedCost − EffectiveCost) ÷ ContractedCost | Version colonnes FOCUS |
| ESR « modèle mental » | Utilization × Coverage × Discount | Ex. playbook : 90 % × 100 % × 50 % = 45 % ; **approximation** qui ignore le coût du vide → préférer l'option 2 |
| **Break-even point** | Coût total de l'engagement ÷ valeur on-demand mensuelle consommée ≈ **durée × (1 − remise) ÷ utilisation** | « Temps estimé pour rembourser tout le coût d'un engagement » |

- Exemple officiel de break-even (engagement 12 mois, 1,50 $/h on-demand vs 1,00 $/h engagé, soit 33 % de remise) : **8 mois** à 100 % d'utilisation, **≈ 8,9 mois** à 90 %, **10 mois** à 80 %. Plus l'utilisation baisse, plus le break-even recule.
- **Couverture trop haute = ESR qui baisse** : au-delà d'un point, le gaspillage de la couverture inutilisée dépasse les économies supplémentaires. Stratégie prudente : couvrir **les creux** (la base) de l'usage.
- La sous-utilisation **et** un usage non couvert important font **toutes deux** baisser l'ESR. Un **ESR négatif** = engagements et usage mal alignés.
- **Repères chiffrés du framework (vérifiés sur la page Rate Optimization)** : utilisation des engagements resource-based autour de **80 %** (« upper waterline ») pour l'usage stable ; **break-even sous 9 mois** ; ROI des engagements **> 10 %** ; engagements inutilisés détectés **au jour près** ; prévenir des expirations assez tôt ; **étaler les achats sur l'année** pour que certains expirent toujours (réévaluation régulière).
- Benchmark du playbook ESR (données AWS d'un éditeur) : médiane **0 %**, 75e percentile 23 %, 98e percentile 46 %. À retenir comme ordre de grandeur, pas par cœur.
- Maturité : **Crawl** on-demand par défaut sans comparaison, équipes qui achètent **seules et ad hoc** (souvent quand la dépense grimpe), couverture et remise effective très basses, Procurement sans FinOps → **Walk** options comparées (prix, engagement, marketplace, **BYOL**) à une demande validée, achats centralisés à cadence régulière, **alertes de baisse d'utilisation**, recommandations spot → **Run** stratégie automatisée avec seuils et KPIs, portefeuille **rééquilibré en continu** (true-up ou échange automatiques), remises allouées automatiquement, lien bidirectionnel avec rightsizing.
- Personas : **FinOps Practitioner** crée la stratégie et supervise les achats centraux ; **Engineering** partage les plans et signale les gros changements d'usage ; **Finance** modélise prépaiement, niveaux d'achat, approbations et allocation des remises ; **Procurement** compare les options et **négocie** ; **Product** identifie les services critiques, coordonne les impacts spot ; **Leadership** fixe stratégie et politique, soutient l'achat central ; **ITAM** (allied) pour les impacts licences.

### Licensing & SaaS
- **Définition** : *« Understanding and optimizing the impact of software licenses and SaaS investments on an organization's cost structure and value »* ; planifier l'usage pour éviter le **sur-déploiement** (risque de **conformité**, pénalités d'audit) et le **sous-déploiement** (**shelfware**, gaspillage).
- Notions : licences **perpétuelles vs as-a-service** ; contrats souvent **pluriannuels** ; accords d'entreprise (nombre d'utilisateurs ou de cœurs) ; **true-up** (augmenter) sans **true-down** (réduire) ; **BYOL** (*Bring Your Own License*, ex. Azure Hybrid Benefit) ; **marketplace** (expérience « à la demande », on arrête de payer quand on n'a plus besoin) ; **audits** (l'éditeur n'a pas la visibilité temps réel) ; **compteurs secondaires** (API, accès, données stockées).
- **Activités officielles (3 blocs)** : **Understanding Licensing & SaaS Pricing and Purchasing** (accords d'entreprise, droits BYOL, perpétuel vs as-a-service, marketplace) · **Understanding Licenses & SaaS Use in Cloud** (tagger et allouer les coûts de licences et SaaS, données d'usage idéalement en **FOCUS**, serveurs de licences) · **Managing use of Licenses & SaaS** (IaaS vs PaaS / SaaS / licencié, timing des engagements longs, coordination avec **ITAM/SAM**).
- **Shift left** : tester les conditions commerciales et la **flexibilité de sortie avant signature** ; la récupération des droits inutilisés est une étape prévue du cycle de vie.
- Maturité : **Crawl** termes revus **au renouvellement**, une fois l'engagement déjà pris → **Walk** données en **FOCUS** (marketplace inclus), FinOps consulté aux renouvellements, **checklist pré-signature** (prix, engagement, marketplace, BYOL vs demande validée) → **Run** coûts dans showback/chargeback, **récupération automatique** sous seuil d'usage, optimisation **avant** de prévoir les futurs contrats, outils partagés FinOps + SAM.
- Personas : **ITAM/SAM** (allied) : positions de licences, droits, renouvellements ; **Procurement** compare les options et valide la flexibilité ; **Engineering** considère le BYOL dès l'architecture ; **Leadership** impose une revue pour **éviter les achats en double** ; Legal aide à comprendre les contrats (cité, mais pas persona du framework).
- KPIs : **License Utilization Rate** = licences assignées ÷ achetées × 100 ; **Active-to-Provisioned User Ratio** = utilisateurs actifs ÷ provisionnés × 100 ; **SaaS Unit Cost** = coût SaaS total ÷ unités consommées ; **SaaS Optimization ROI**.

### Sustainability
- **Définition** : les décisions d'usage technologique qui **pèsent l'impact environnemental** et les objectifs de durabilité **aux côtés de la valeur financière** (cloud, data center, data platforms, IA…).
- **Activités officielles (6)** : *Assess technology carbon footprint* (toutes catégories, estimations si les données manquent) · *Align sustainability strategy with optimization* · *Identify and prioritize improvements* (là où durabilité et finance convergent ou s'opposent) · *Integrate sustainability data into FinOps reporting* (carbone à côté du coût dans allocation, prévision, unit economics) · *Engage intersecting disciplines* · *Support compliance and transparency* (documenter hypothèses, méthodes, limites).
- **L'efficacité d'usage est le levier principal** pour réduire **à la fois** coût et carbone (rightsizing, licences SaaS inutilisées, renouvellement matériel efficace).
- Notions : émissions **Scope 1, 2, 3** (GHG Protocol ; demander aux fournisseurs des données plus fines et auditables) ; **location-based vs market-based** ; **embodied carbon** (cycle de vie complet : fabrication, exploitation, fin de vie) vs carbone opérationnel ; IA sur GPU très énergivore (catégorie distincte) ; **eau et déchets** ; utiliser des données imparfaites mais **directionnellement justes**, en documentant les hypothèses.
- **Arbitrages** à rendre visibles : un **engagement peut décourager la réduction de taille** (conflit coût vs carbone) ; serveurs peu chargés pour la disponibilité ; datacenter proche mais moins efficace pour la latence ; région moins chère mais plus carbonée.
- Maturité : **Crawl** évaluation **après** déploiement, rapports manuels, optimisation = élasticité et extinction → **Walk** ré-architecture coût + carbone, données plus fines, arbitrages parfois considérés avant build → **Run** critère standard de toute décision, placement avec données carbone **avant** déploiement, « carbon ledger » normalisé, métriques dans allocation, chargeback et unit economics.
- Autres termes (terminologie) : **CO2e** (émissions exprimées en équivalent CO2 selon le potentiel de réchauffement) · **Carbon Intensity** = carbone émis **par unité d'énergie** consommée · **PUE** (*Power Usage Effectiveness*) = énergie totale du site ÷ énergie des équipements IT, **1,0 = idéal** · **Grid Emission Factor** = CO2e moyen par MWh du réseau.
- KPIs : **Carbon Waste** = carbone de la ressource actuelle − carbone de la ressource optimisée ; **Carbon Efficiency** (KPI de la page) = carbone optimisé ÷ carbone actuel ; la **terminologie** définit aussi la *carbon efficiency* comme le **bénéfice économique produit par unité d'émission** (deux angles : ratio d'optimisation vs valeur par carbone) ; carbone par unité de SKU ; carbone par unité de dépense ; précision des prévisions carbone ; % de carbone conforme à la politique de tagging.

### Qui décide quoi (scénarios)

| Décision | Porte la décision / l'action | Contribue |
|---|---|---|
| Rightsizing, scheduling, autoscaling, nettoyage | **Engineering** | FinOps (stratégie, tri, suivi), Product (limites de performance) |
| Achat et portefeuille d'engagements | **FinOps Practitioner (central)** | Finance (prépaiement, approbations, allocation), Leadership (politique), Engineering (plans d'usage) |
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
      Scope 1 2 3
      Embodied carbon
      Usage efficiency lever
      Commitment vs carbon
```

## Cheat codes
- **« Coût = Quantité × Taux »** → Usage réduit la quantité, Rate réduit le taux.
- **« Engineering gère l'usage, le central gère les taux »** → principes 3 et 5.
- **« Coverage regarde l'usage, Utilization regarde l'engagement »** → couverture basse = on paie l'on-demand ; utilisation basse = **on paie du vide** (*vacancy*).
- **« Un engagement est un coupon, pas une ressource »** → s'il n'y a rien à couvrir, on paie quand même.
- **« Plus c'est rigide, plus c'est remisé »** → resource-based 3 ans > spend-based 1 an.
- **« 80 / 9 / 10 »** → utilisation resource-based ~**80 %**, break-even **< 9 mois**, ROI **> 10 %**.
- **« ESR = 1 − payé ÷ on-demand »** → le seul calcul d'ESR à faire de tête.
- **« Break-even = durée × (1 − remise) ÷ utilisation »** → 12 mois à 35 % de remise et 100 % d'utilisation : 7,8 mois.
- **« Couvre les creux, pas les pics »** → au-delà, le gaspillage mange l'ESR.
- **« Échelonne comme une échelle »** → étaler les achats pour qu'il y ait toujours des expirations à réévaluer.
- **« Usage d'abord, mais n'attends pas »** → approche équilibrée et itérative.
- **« Spot = soldes avec préavis d'expulsion »** → batch tolérant aux pannes, sans état.
- **« Shelfware = étagère pleine ; true-up oui, true-down non »**.
- **« A-U-R-L-S »** → **A**rchitecting, **U**sage, **R**ate, **L**icensing, **S**ustainability.
- Question avec **« moins de gaspillage ET moins d'émissions »** → **usage efficiency**.
- Question avec **« double run pendant une migration »** → **transition states**.
- Question avec **« revu seulement au renouvellement »** → Licensing & SaaS **Crawl**.
- **« A-P-N : tout, partie, rien d'avance »** → AURI, PURI, NURI ; plus d'avance = plus de remise chez AWS (pas chez Azure), plus de trésorerie immobilisée.
- **« Convertible = conversion possible, remise moindre »** → même logique que « plus c'est rigide, plus c'est remisé ».
- **« PUE 1,0 = parfait »** → toute l'énergie du site va aux équipements IT.

## Pièges d'examen
- « Chaque équipe achète ses propres réservations » → caractéristique **Crawl** ; la cible est un achat **centralisé** en portefeuille.
- « Viser 100 % de couverture » → risqué : sans usage réel derrière, l'utilisation chute et l'ESR baisse. Couvrir la base stable.
- « Attendre la fin de tout le rightsizing avant d'acheter le moindre engagement » → **faux** : attendre coûte plus cher qu'une approche équilibrée.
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
- « Le paiement *all upfront* fausse durablement le coût de l'équipe » → pas si l'on alloue en **amorti** : l'upfront est étalé sur la durée.
- « Carbon intensity = carbone par euro dépensé » → **faux** : c'est le carbone **par unité d'énergie** ; le carbone par unité de dépense est un autre KPI.
- Calcul : ne pas confondre **ESR** (économies ÷ coût on-demand) et **taux de remise** de l'engagement : l'ESR est presque toujours **inférieur** à la remise affichée.

## Exercice pratique
**Durée : 45 min.** Données fictives, montants en € « équivalent on-demand » (ODE) par mois.

**Partie A — Engagement (25 min)**
La flotte de calcul éligible (VMs + clusters Databricks) coûte **20 000 €/mois** à l'on-demand : une base **stable 24/7 de 16 000 €** et des pics variables de 4 000 €. Le FinOps achète un engagement **1 an**, remise **35 %**, dimensionné pour couvrir **16 000 € ODE/mois**.
1. Coût mensuel et annuel de l'engagement ?
2. Coverage et utilization ?
3. Dépense mensuelle réelle et ESR ? Vérifier avec le « modèle mental » U × C × D.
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
<details><summary>Réponse</summary>Usage : Engineering (principe 3), guidé par la stratégie FinOps. Rate : le FinOps Practitioner en central (principe 5), avec Procurement (négociation), Finance et Leadership.</details>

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
