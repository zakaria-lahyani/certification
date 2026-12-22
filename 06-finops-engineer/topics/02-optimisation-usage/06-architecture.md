# Architecture — FinOps Certified Engineer
> Fiche détaillée du sujet « Architecture » de la mind map de [02 — Optimiser l'usage](../02-optimisation-usage.md). Domaine officiel : **Optimizations** (thème du cours FCE, côté usage) ; capability **Architecting & Workload Placement** et, pour les licences, **Licensing & SaaS** (domaine *Optimize Usage & Cost* du Framework).

## L'essentiel en 5 lignes
- **Principe** : le modèle de facturation doit épouser le profil de charge ; irrégulier → serverless, stable → provisionné engagé, interruptible → spot.
- **Point de bascule** = coût fixe mensuel du provisionné ÷ coût variable unitaire du serverless ; en dessous serverless, au-dessus provisionné.
- **FaaS** : facturé en requêtes + durée × mémoire (Go-seconde) ; la mémoire fixe aussi le CPU ; la concurrence préchauffée se paie sans trafic.
- **ARM / génération récente** : Graviton jusqu'à 20 % de coût en moins que l'x86 comparable ; recompiler, tester, vérifier les engagements resource-based.
- **Spot** : jusqu'à 90 % de remise ; préavis 2 min AWS, 30 s Azure, 0 s ou 120 s puis arrêt sous 30 s Google.

## Architecting & Workload Placement : la capability vue par l'ingénieur
Rappel des bases (définition, Crawl/Walk/Run, personas) : fiche FOCP [Architecting & Workload Placement](../../../03-finops-practitioner/topics/05-optimize-usage-cost/01-architecting-placement.md). Ici, ce que l'ingénieur doit **faire**.

### Ce que couvre la capability
- Nouvelle demande **et** workloads existants : modernisation, re-platforming, relocalisation, remplacement, consolidation, **retrait**.
- Options de placement citées par le Framework : *virtual machines, container environments, serverless options, data center infrastructure, fully-managed SaaS applications*.
- Coûts à modéliser : infrastructure, **support et exploitation** (*run cost*), coût de **migration / transition**.

### Responsabilités Engineering (page Framework)

| Responsabilité | Traduction concrète |
|---|---|
| Évaluer les options de conception et de placement face aux exigences opérationnelles et métier | Comparer 2 à 3 architectures chiffrées dans le design doc |
| Modéliser les arbitrages **coût, valeur, souveraineté, résilience, durabilité** ; choisir des services et patterns **approuvés** | Utiliser le catalogue de patterns de la plateforme, sinon justifier |
| Améliorer modernisation, re-platforming et placement pour la valeur et le coût, sans dégrader fiabilité, scalabilité, performance | Plan de migration ARM, serverless, managé |
| Implémenter et exploiter les fondations et services partagés, avec automatisation | IaC, policy as code ([fiche 05](../05-automatisation-gouvernance/03-policy-as-code.md)) |
| Respecter les standards de gouvernance : **métadonnées d'allocation**, sécurité, observabilité | Tags obligatoires dès le premier déploiement |
| Coordonner la mise en œuvre pour minimiser le risque | Bascule progressive, rollback |

### Maturité

| Niveau | Signe |
|---|---|
| **Crawl** | Décisions au cas par cas, règles empiriques, **aucun modèle d'arbitrage documenté**, revues déclenchées par un besoin ponctuel |
| **Walk** | Processus structuré ; modèle documenté coût / valeur / souveraineté / résilience / durabilité ; revues régulières ou déclenchées par des signaux de dépense, d'usage ou de valeur |
| **Run** | Approche continue, droits de décision clairs ; **construit vs modélisé** suivi avec écart reporté ; IaC et policy as code massifs ; leçons des revues post-changement injectées dans les standards |

KPIs « mesures de succès » cités : tendance du **coût unitaire**, réalisation des bénéfices vs business case, écart de prévision, taux de validation post-changement (sans formule). Les deux KPIs chiffrés de la page sont SaaS : **Redundant Application Coverage Percent** = dépense des outils redondants ÷ dépense SaaS totale ; **SaaS Optimization ROI** = économies des actions SaaS ÷ coût de mise en œuvre.

### Principes Well-Architected (pilier Cost Optimization, Azure)
- *« A cost-optimized workload isn't necessarily a low-cost workload »*.
- **Cost model** et **cost baseline** incluant la croissance projetée ; ne pas concevoir au-delà de la croissance planifiée (ROI plus faible).
- **Cost guardrails** dans l'architecture (limites hautes et basses de ressources).
- **Traiter différemment chaque environnement** du cycle de vie : le hors prod n'a pas à simuler la prod (SKU, nombre d'instances, logs), environnements de préproduction **à la demande**.
- *« Use consumption-based pricing when it's more cost effective »* ; tarif fixe quand l'utilisation est **haute et prévisible**.
- Régions moins chères pour la préproduction si les exigences le permettent ; services qui augmentent la **densité**.
- Préférer l'**actif-actif** à l'actif-passif quand les ressources sont de toute façon payées.

## Serverless pour la charge irrégulière
### Les modèles de coût

| Modèle | Unités facturées | Coût caché / piège |
|---|---|---|
| **Functions (FaaS)** | **Requêtes** + **durée × mémoire allouée** (Go-seconde) | Mémoire = CPU : trop petite = plus lente, pas forcément moins chère ; *provisioned concurrency* / instances préchauffées payées sans trafic |
| **Conteneurs serverless** (Fargate, Cloud Run, Container Apps) | vCPU-seconde + Go-seconde **demandés** (± requêtes) | Payé sur ce qui est demandé, pas consommé ; un minimum d'instances > 0 = coût fixe |
| **Bases serverless** (ex. Azure SQL Database serverless) | Calcul à la seconde selon les vCores utilisés + stockage | L'auto-pause n'arrête que le calcul ; le stockage reste facturé |
| **PaaS managé provisionné** | Instance / plan à l'heure | Prix unitaire parfois plus haut, mais patching, HA, sauvegardes inclus → regarder le **TCO** |
| **VM provisionnée** | Heure de VM + disques + licences | Payée à 0 % comme à 100 % d'utilisation |

### AWS Lambda : la grille de référence (page de prix, décembre 2026)

| Élément | Valeur |
|---|---|
| Requêtes | **0,20 $ par million** |
| Durée (x86, premier palier) | **0,0000166667 $ par Go-seconde** |
| Mémoire configurable | **128 Mo à 10 240 Mo**, par pas de 1 Mo |
| Free tier mensuel | **1 million de requêtes** et **400 000 Go-s** |
| Provisioned Concurrency | **0,0000041667 $ par Go-seconde** de concurrence configurée ; durée d'exécution alors à **0,0000097222 $ par Go-seconde** |

### Calcul pas à pas : coût d'une requête FaaS
Fonction de **512 Mo** (0,5 Go), **200 ms** par appel, hors free tier :
1. Requête : 0,20 ÷ 1 000 000 = **0,0000002 $**.
2. Durée : 0,5 Go × 0,2 s = 0,1 Go-s ; 0,1 × 0,0000166667 = **0,00000166667 $**.
3. Total : ≈ **0,0000018667 $** par appel, soit **≈ 1,87 $ par million d'appels**.

### Point de bascule serverless / provisionné
**Bascule = coût fixe mensuel du provisionné ÷ coût variable par unité du serverless.**
- Exemple de référence : 1 500 $/mois provisionné contre 200 $ par million de requêtes → 1 500 ÷ 200 = **7,5 M requêtes/mois**.
- Exemple Lambda ci-dessus face à un conteneur provisionné à **150 $/mois** (prix fictif) : 150 ÷ 0,0000018667 ≈ **80 M appels/mois**, soit environ **31 appels/s en moyenne** (80 M ÷ 2 628 000 s dans 730 h).
- En dessous : serverless ; au-dessus : provisionné, puis **engagement** sur la base stable ([fiche 03](../03-optimisation-tarif/01-leviers.md)).
- Toujours ajouter la **trajectoire de croissance** et le **coût humain** d'exploitation (patching, astreinte) au calcul : c'est le TCO qui décide, pas le seul prix unitaire.

### Mémoire, CPU et durée : le réglage fin
La mémoire allouée détermine aussi la puissance CPU d'une fonction. Exemple :

| Mémoire | Durée mesurée | Go-s par appel | Coût durée / million d'appels |
|---|---|---|---|
| 512 Mo | 400 ms | 0,5 × 0,4 = 0,2 | 0,2 × 0,0000166667 × 10⁶ ≈ **3,33 $** |
| 1 024 Mo | 200 ms | 1 × 0,2 = 0,2 | ≈ **3,33 $** (même coût, latence divisée par 2) |
| 2 048 Mo | 180 ms | 2 × 0,18 = 0,36 | ≈ **6,00 $** (le CPU n'est plus le goulot) |

Règle : mesurer la durée à plusieurs tailles et prendre le **minimum de Go-s**, pas la plus petite mémoire.

### Le coût du « toujours chaud »
- Provisioned concurrency : 10 environnements de 1 Go gardés 730 h = 10 × 1 × 2 628 000 s × 0,0000041667 ≈ **109,50 $/mois** avant toute requête ; la durée d'exécution s'ajoute, à **0,0000097222 $ par Go-seconde** quand la concurrence provisionnée est active (us-east-1, x86).
- Équivalents : minimum d'instances > 0 (Cloud Run, Container Apps `minReplicas`), plans *premium* de Functions. À réserver aux chemins où le **cold start** viole un SLO mesuré.

### Quand le serverless perd
- Utilisation **forte et constante** 24/7 : le provisionné bien dimensionné et engagé coûte moins cher (cas de la question Q5 de la fiche de topic).
- Traitements longs (plafonds de durée), gros besoins mémoire ou GPU, latence p99 très stricte.
- Beaucoup de petites fonctions qui s'appellent entre elles : on paie chaque appel et chaque attente.

## Conteneurs, PaaS et densité
- **Conteneurs** (Kubernetes, Container Apps) : rentables quand plusieurs services se **densifient** sur les mêmes nœuds (bin packing) ; coût d'exploitation du cluster et capacité inactive à surveiller. Détail : [07 — Kubernetes](07-kubernetes.md).
- **PaaS / managé** : le prix unitaire plus haut achète du travail humain évité (patching, HA, sauvegardes). Le comparer au TCO de l'IaaS, pas au prix de la VM seule.
- **Bases de données** : serverless avec auto-pause pour le dev ou l'intermittent, pool élastique pour plusieurs petites bases aux pics décalés, read replicas dimensionnées sur leur propre charge, optimisation des requêtes **avant** d'augmenter la taille.

## ARM et génération récente
### Ce que disent les fournisseurs (chiffres « up to »)

| Processeur | Revendication actuelle | Source |
|---|---|---|
| **AWS Graviton** | *« up to 20% less than comparable x86-based Amazon EC2 instances »* ; *« up to 60% less energy than comparable EC2 instances for the same performance »* | Page Graviton AWS |
| **Azure Cobalt 100** (Dpsv6, Epsv6…) | *« up to 50% better price performance than our previous generation Arm-based VMs »* | Annonce GA Microsoft |
| **Google Axion**, **Ampere** | Gains prix-performance annoncés par les fournisseurs ; aucun chiffre à retenir pour l'examen | — |

Le chiffre « jusqu'à 40 % de meilleur prix-performance » date de l'annonce de Graviton2 ; la page Graviton actuelle ne le reprend plus et annonce jusqu'à 20 % de coût en moins. À l'examen, retenir l'idée : **meilleur prix-performance et performance par watt**, chiffres fournisseurs à valider par un benchmark.

### Prérequis techniques
- Code **portable** : Linux, langages managés (Java, Python, Node.js, Go, .NET), conteneurs **multi-architecture** (`linux/amd64` et `linux/arm64`).
- Recompiler les binaires natifs, vérifier les dépendances (agents, bibliothèques, images de base), tester performance **et** exactitude.
- Graviton exécute des systèmes **Linux** (pas Windows Server) ; pour tout logiciel propriétaire, confirmer qu'une version **arm64** existe avant de planifier la migration.

### Génération récente (même architecture)
- Une génération plus récente donne souvent **plus de performance pour un prix égal ou inférieur** : on peut réduire la taille ou le nombre d'instances.
- Piège : un **engagement resource-based** (réservation d'une famille précise) peut ne plus s'appliquer après migration ; le coordonner avec le portefeuille d'engagements ([fiche 03](../03-optimisation-tarif/04-portefeuille.md)).

### Calcul pas à pas : migrer un parc vers ARM
Parc x86 : 20 instances à 0,20 €/h (prix fictifs). Instance ARM équivalente : 0,16 €/h et **10 % de débit en plus** au benchmark.
1. Coût actuel : 20 × 0,20 × 730 = **2 920 €/mois**.
2. Instances nécessaires : 20 ÷ 1,10 = 18,2 → **19 instances** (on arrondit au-dessus).
3. Nouveau coût : 19 × 0,16 × 730 = **2 219,20 €/mois**.
4. Économie : 2 920 − 2 219,20 = **700,80 €/mois** (≈ 24 %).
5. Effort : 15 jours × 600 € = 9 000 € → **payback** = 9 000 ÷ 700,80 ≈ **12,8 mois**. Selon le value threshold (ex. payback ≤ 6 mois), c'est un **big bet** à planifier, pas un quick win ([09 — Priorisation](09-priorisation.md)).

## Spot pour ce qui est interruptible
### Les règles par fournisseur

| | AWS (Spot Instances) | Azure (Spot VMs) | Google Cloud (Spot VMs) |
|---|---|---|---|
| Remise | *« up to 90% off »* le prix on-demand | Variable selon région et SKU (la page ne chiffre pas de plafond) | *« up to 91% off »* le prix on-demand |
| Préavis | **2 minutes** (événement EventBridge et métadonnées d'instance ; vérifier toutes les 5 s) | **30 secondes** (Scheduled Events, *best effort*) | Préavis **0 s par défaut**, **120 s recommandées** ; puis arrêt *best effort* **jusqu'à 30 s** |
| À l'éviction | Stop, terminate ou hibernate | **Deallocate** (défaut, disques toujours facturés) ou **Delete** | **STOP** (défaut) ou **DELETE** |
| SLA | Aucun | Aucun | Aucun |
| Particularités | Rebalance recommendations, stratégies d'allocation | Prix max `-1` = pas d'éviction pour le prix (jamais au-dessus du prix standard) ; pas de B-series ; flag Spot **à la création seulement** | Pas de durée min ni max |

Azure fournit l'historique : taux d'éviction **par heure** (sur les 7 derniers jours dans le portail), et via Azure Resource Graph (table `SpotResources`) l'historique de prix sur **90 jours** et les taux d'éviction sur **28 jours**.

### Concevoir pour l'interruption
- Workloads candidats : batch, CI/CD, rendu, ETL relançable, entraînement ML avec **checkpointing**, nœuds Kubernetes sans état.
- **Checkpoint** régulier : la perte maximale = travail depuis le dernier checkpoint.
- **Diversifier** tailles, familles et zones (moins d'évictions simultanées) ; garder un **repli on-demand** pour la partie critique.
- Traiter le préavis : drainer, sauvegarder l'état, rendre la tâche à la file.
- **Jamais** pour une base de données stateful critique ni un service sans redondance.

### Calcul pas à pas : spot avec retravail
Batch ETL on-demand : 2 000 €/mois. Spot à −70 %, mais les interruptions imposent **10 %** de calcul refait.
1. Coût spot brut : 2 000 × 0,30 = 600 €.
2. Avec retravail : 600 × 1,10 = **660 €/mois**.
3. Économie réelle : 2 000 − 660 = **1 340 €/mois** (67 %, pas 70 %).
4. Si le job a une deadline (6 h), prévoir un repli on-demand en fin de fenêtre : l'économie se calcule sur le **mix** réel.

### Spot : usage ou tarif ?
Le spot est un **tarif** (remise sur capacité excédentaire) obtenu par une **décision d'architecture** (rendre le workload interruptible). Le Framework le traite côté Rate Optimization ; certaines organisations le comptent en usage. Règle : le compter **une seule fois** (pas de double comptabilisation). Détail des leviers de tarif : [fiche 03](../03-optimisation-tarif/01-leviers.md).

### Burstable (B-series)
- Crédits CPU : la VM **accumule** sous sa **performance de base** et **consomme** au-dessus ; crédits épuisés = **bridée à la base**.
- Formule Azure : crédits gagnés par minute = ((base × nb vCPU) − (% CPU × nb vCPU)) ÷ 100.
- Exemple doc : Standard_B2ts_v2 (base 20 %, 2 vCPU) à 10 % de CPU → ((20 × 2) − (10 × 2)) ÷ 100 = **+0,2 crédit/min** ; Standard_B32as_v2 (base 40 %) à 60 % → **−6,4 crédits/min**.
- Bon choix pour une **moyenne basse avec pics courts** (petites API internes, jump hosts) ; mauvais pour une charge soutenue au-dessus de la base. Surveiller *CPU Credits Remaining*.

## Placement des données et egress
- **Co-localiser** calcul et données dans la même région ; si le fournisseur facture le trafic inter-zones, en tenir compte dans le placement.
- **Filtrer et agréger à la source**, compresser, formats colonnes : moins de Go qui voyagent.
- **CDN / cache** pour la diffusion vers les utilisateurs Internet (moins d'egress depuis l'origine) ; inutile pour des lectures analytiques inter-régions.
- **Connectivité privée** : endpoints *gateway* (S3, DynamoDB sur AWS) et *service endpoints* Azure sans surcoût, contrairement à NAT Gateway, Private Endpoint ou Firewall (heure + Go traité).
- Réplication inter-région seulement si le SLA / DR l'exige ; partage cross-région = egress → **répliquer une fois** plutôt que relire en continu.
- **Ingress** en général gratuit ; egress Internet dégressif par paliers.

Calcul : un cluster Spark relit 50 To/mois dans une autre région à 0,02 €/Go (prix fictif) → 50 000 × 0,02 = **1 000 €/mois**. Répliquer une fois le sous-ensemble utile (5 To/mois de delta) → 100 €/mois : économie **900 €/mois**, plus le stockage de la copie à ajouter.

### Coût de l'observabilité (décision d'architecture)
Logs, métriques et traces forment souvent l'un des postes partagés qui croissent le plus vite, et l'un des moins optimisés.

| Driver | Levier |
|---|---|
| Volume ingéré (au Go) | Pas de logs *debug* en prod, filtrer à la source, **échantillonner** les traces, dédupliquer |
| Classe de log | Pour les logs verbeux ou d'audit peu requêtés : Azure Monitor *Basic* / *Auxiliary* vs *Analytics* ; CloudWatch Logs *Infrequent Access* (seule l'ingestion diffère ; classe non modifiable après création du log group) |
| Rétention | Courte en chaud, puis archive ou export vers du stockage objet ; durée fixée par politique (conformité) |
| Cardinalité des métriques | Chaque combinaison de labels = une série facturée : pas de labels à valeurs illimitées (user id, request id) |
| Allocation | Coût partagé réparti par **proxy** (Go ingérés par équipe ou par namespace), voir [01 — Allocation](../01-comprendre-couts-allocation/05-allocation.md) |

La rétention et le tiering des données sont détaillés dans [05 — Stockage](05-stockage.md).

## Licensing-aware architecture
Le modèle de licence (par cœur, par vCPU, par hôte, par utilisateur) est un **critère de placement**. Bases : fiche FOCP [Licensing & SaaS](../../../03-finops-practitioner/topics/05-optimize-usage-cost/04-licensing-saas.md).
- **BYOL / Azure Hybrid Benefit** : réutiliser des licences Windows Server ou SQL Server (avec Software Assurance ou abonnement) au lieu d'images *license included* ; aussi pour RHEL / SLES.
- **vCPU contraints** (tailles Azure du type E32-8s) ou *Optimize CPUs* (AWS) : garder la mémoire et l'IO d'une grande taille avec moins de cœurs actifs à licencier.
- **Éditions** : Enterprise seulement si ses fonctions servent.
- **Hôtes dédiés** : exigés par certaines licences. Exemple : une licence Windows Server apportée en BYOL sur AWS (sans License Mobility) impose une infrastructure dédiée (Dedicated Hosts), pas la tenancy partagée.
- **PaaS / SaaS licence incluse** : à comparer à IaaS + licence dans le cost model.

### Calcul : licence par cœur
Base de données : besoin de 256 Go de RAM et 8 cœurs. Licence fictive : 150 €/cœur/mois.

| Option | Cœurs à licencier | Licence / mois |
|---|---|---|
| Taille généraliste 256 Go à 64 vCPU | 64 | 64 × 150 = **9 600 €** |
| Taille mémoire à **vCPU contraints** (8 actifs) | 8 | 8 × 150 = **1 200 €** |

Économie de licence : **8 400 €/mois**, avant même le prix de la VM. Avec BYOL éligible, la part licence de l'image disparaît.

### Licensing & SaaS côté ingénieur (Framework)

| Responsabilité Engineering | Concrètement |
|---|---|
| Comparer licences existantes / BYOL et SaaS dès la conception | IaaS + licence vs PaaS / SaaS licence incluse |
| **Taguer** les ressources éligibles BYOL | Ex. tag `license=byol` |
| **Prévenir** FinOps et SAM quand une licence ou un SaaS n'est plus nécessaire | Avant le renouvellement automatique |
| Signaler les changements qui modifient les volumes | Migration, ajout de cœurs, nouveau tenant |
| Finir revues et optimisations **avant** le renouvellement | Contrats en **true-up** sans *true-down* |

- Deux risques opposés : le **sur-déploiement** (non-conformité, pénalités d'audit) et le **sous-déploiement** (*shelfware*, licences payées non utilisées).
- Contrats souvent pluriannuels ; l'éditeur accepte le **true-up** (hausse en cours de contrat) mais rarement le **true-down** ; surveiller aussi les compteurs secondaires (appels d'API, données stockées, dépassements de palier).
- SaaS : récupérer les sièges inactifs (Active-to-Provisioned ratio, ci-dessous) ; bases dans la fiche FOCP.

| Maturité (Licensing & SaaS) | Signe |
|---|---|
| **Crawl** | Termes revus **au renouvellement** seulement |
| **Walk** | Données SaaS et marketplace **en FOCUS** ; checklist avant signature (prix, engagement, marketplace, BYOL) ; suivi des seuils contractuels |
| **Run** | Coûts SaaS dans le showback / chargeback ; **récupération automatique** des sièges selon des seuils d'usage ; optimisation terminée avant le renouvellement |

KPIs : **Active-to-Provisioned User Ratio** = actifs ÷ provisionnés × 100 ; **License Utilization Rate** = assignées ÷ achetées × 100 ; **SaaS Unit Cost** = coût SaaS ÷ unités consommées ; **SaaS Optimization ROI** = économies ÷ coût de mise en œuvre. Piège marketplace : acheter à la demande ce qu'on détient déjà en BYOL = **paiement en double**.

## Tableaux de comparaison / de décision

| Profil de charge | Choix | Pourquoi |
|---|---|---|
| Quelques centaines de requêtes/jour, très irrégulier | Serverless, scale-to-zero | On ne paie que l'exécution |
| Trafic constant et élevé 24/7 | Provisionné rightsizé + engagement | Sous le point de bascule, le fixe gagne |
| Plusieurs microservices de taille moyenne | Conteneurs (Kubernetes ou Container Apps) | Densité, bin packing |
| Batch relançable, deadline souple | Spot + checkpoint, repli on-demand | Remise jusqu'à ~90 % |
| Petite API interne, moyenne basse, pics courts | Burstable | Crédits accumulés au repos |
| Code portable sur Linux, parc stable | ARM / génération récente | Prix-performance et énergie |
| Logiciel licencié par cœur, besoin mémoire | vCPU contraints + BYOL | Moins de cœurs licenciés |
| Gros volumes lus dans une autre région | Co-localiser ou répliquer une fois | Supprimer l'egress récurrent |
| Équipe réduite, besoin HA | PaaS managé | TCO : moins de travail humain |

| Option | Coût fixe | Coût variable | Risque principal |
|---|---|---|---|
| Serverless | ~0 (sauf préchauffage) | Élevé par unité | Facture qui suit le trafic ; cold start |
| Provisionné | Élevé | ~0 | Capacité inactive |
| Provisionné + engagement | Plus bas | ~0 | Engagement inutilisé si l'archi change |
| Spot | ~0 | Très bas | Interruption |

## Pièges d'examen
- « Serverless est toujours moins cher » → faux : au-dessus du point de bascule, le provisionné engagé gagne.
- Réduire la mémoire d'une fonction pour économiser : la durée peut augmenter autant (le CPU suit la mémoire) ; on minimise les **Go-s**.
- Spot pour une base de données stateful critique ou un service sans redondance → faux.
- Croire que le préavis spot est le même partout : 2 min AWS, 30 s Azure, configurable (0 s par défaut, 120 s recommandées) puis ≤ 30 s d'arrêt sur Google Cloud.
- Spot Azure en *Deallocate* : les **disques** restent facturés et la VM compte dans le quota.
- Migrer vers ARM sans vérifier les **réservations resource-based** existantes : économie annulée par un engagement orphelin.
- Mettre un CDN devant un stockage lu par un cluster analytique d'une autre région → faux : co-localiser.
- Comparer serverless et VM sur le prix unitaire seul, sans coût humain ni croissance (TCO).
- Payer la licence de 64 cœurs pour une base qui en utilise 8.
- Compter le spot à la fois en économie d'usage et en économie de tarif (double comptabilisation).

## Questions flash
1. Formule du point de bascule serverless / provisionné ?
<details><summary>Réponse</summary>

Coût fixe mensuel du provisionné ÷ coût variable par unité du serverless. Ex. 1 500 $ ÷ 200 $ par million = **7,5 M requêtes/mois**.
</details>

2. Coût d'un million d'appels Lambda à 512 Mo et 200 ms (hors free tier) ?
<details><summary>Réponse</summary>

0,20 $ (requêtes) + 1 000 000 × 0,1 Go-s × 0,0000166667 $ ≈ 1,67 $ (durée) = **≈ 1,87 $**.
</details>

3. Pourquoi doubler la mémoire d'une fonction peut ne rien coûter de plus ?
<details><summary>Réponse</summary>

Le CPU est proportionnel à la mémoire : si la durée est divisée par deux, les Go-s (mémoire × durée) restent identiques, et la latence baisse.
</details>

4. Préavis d'interruption spot chez AWS, Azure et Google Cloud ?
<details><summary>Réponse</summary>

AWS **2 minutes** ; Azure **30 s** (Scheduled Events) ; Google Cloud préavis **0 s par défaut ou 120 s** (recommandé), puis arrêt *best effort* jusqu'à **30 s**.
</details>

5. Batch à 2 000 €/mois, spot à −70 %, 10 % de travail refait : économie réelle ?
<details><summary>Réponse</summary>

2 000 × 0,30 × 1,10 = 660 € ; économie **1 340 €/mois**.
</details>

6. Quels critères le modèle de placement Walk doit-il peser selon le Framework ?
<details><summary>Réponse</summary>

**Coût, valeur, souveraineté, résilience et durabilité**, avec les effets de second ordre (dépendances, intégration, déplacement de données, outillage, compétences).
</details>

7. Que revendique la page Graviton actuelle ?
<details><summary>Réponse</summary>

Jusqu'à **20 % moins cher** que l'x86 comparable et jusqu'à **60 % d'énergie en moins** à performance égale (chiffres « up to » du fournisseur).
</details>

8. Une B-series à 2 vCPU, base 20 %, tourne à 10 % : crédits par minute ?
<details><summary>Réponse</summary>

((20 × 2) − (10 × 2)) ÷ 100 = **+0,2 crédit/min** (accumulation).
</details>

9. Logiciel licencié par cœur, besoin de 256 Go et 8 cœurs : quelle architecture ?
<details><summary>Réponse</summary>

Taille mémoire à **vCPU contraints** (8 cœurs actifs) et BYOL / Hybrid Benefit si éligible ; pas une taille généraliste à 64 vCPU.
</details>

10. Spot Azure : que permet un prix maximum à `-1` ?
<details><summary>Réponse</summary>

Pas d'éviction **pour raison de prix** (seulement pour capacité) ; on paie le prix spot courant, jamais plus que le prix standard.
</details>

## Sources
- https://www.finops.org/framework/capabilities/architecting-workload-placement/ — définition, maturité, responsabilités Engineering, KPIs SaaS
- https://www.finops.org/framework/capabilities/licensing-saas/ — responsabilités Engineering, KPIs licences et SaaS
- https://learn.microsoft.com/en-us/azure/well-architected/cost-optimization/principles — cost model, baseline, guardrails, environnements, consommation vs fixe
- https://aws.amazon.com/lambda/pricing/ — 0,20 $/M requêtes, 0,0000166667 $/Go-s, free tier, provisioned concurrency (0,0000041667 $/Go-s, durée 0,0000097222 $/Go-s)
- https://docs.aws.amazon.com/prescriptive-guidance/latest/optimize-costs-microsoft-workloads/byol-ded-hosts.html — BYOL Windows Server sur AWS : pas de tenancy partagée, infrastructure dédiée
- https://aws.amazon.com/ec2/graviton/ — « up to 20% less », « up to 60% less energy »
- https://azure.microsoft.com/en-us/blog/azure-cobalt-100-based-virtual-machines-are-now-generally-available/ — Cobalt 100, « up to 50% better price performance »
- https://aws.amazon.com/ec2/spot/ — « up to 90% off »
- https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/spot-instance-termination-notices.html — préavis de 2 minutes, EventBridge, métadonnées
- https://learn.microsoft.com/en-us/azure/virtual-machines/spot-vms — 30 s, Deallocate / Delete, prix max -1, limites, historique d'éviction
- https://docs.cloud.google.com/compute/docs/instances/spot — up to 91 %, préavis 0 / 120 s, arrêt ≤ 30 s, STOP / DELETE
- https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/b-series-cpu-credit-model — modèle de crédits B-series et formule
- Fiche de topic [02 — Optimiser l'usage](../02-optimisation-usage.md) et fiche FOCP [Architecting & Workload Placement](../../../03-finops-practitioner/topics/05-optimize-usage-cost/01-architecting-placement.md)
