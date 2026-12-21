# Optimiser l'usage
> FinOps Certified Engineer · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [The Iron Triangle](02-optimisation-usage/01-iron-triangle.md) — arbitrage coût, vitesse, qualité (principe 2), « pick two » documenté et revu, value thresholds et coût unitaire
- [Rightsizing](02-optimisation-usage/02-rightsizing.md) — p95 CPU / p99 mémoire plutôt que la moyenne, agent pour la mémoire, lookback sur un cycle complet, Advisor / Compute Optimizer, rightsizer avant de réserver
- [N'allumer que quand c'est utile](02-optimisation-usage/03-allumer-si-utile.md) — scheduling du hors prod (60 h sur 168), Stop ≠ Deallocate, autoscaling et Auto-scaling Efficiency Rate, scale-to-zero
- [Gaspillage](02-optimisation-usage/04-gaspillage.md) — disques non attachés, IP publiques libres, snapshots anciens, autres inactifs, requêtes de détection et cycle de nettoyage
- [Stockage](02-optimisation-usage/05-stockage.md) — tiers et lifecycle (30 / 90 / 180 j, Archive, smart tier), Parquet et Delta, rétention, suppression et redondance
- [Architecture](02-optimisation-usage/06-architecture.md) — serverless si irrégulier, ARM et génération récente, spot si interruptible, point de bascule, egress et observabilité
- [Kubernetes](02-optimisation-usage/07-kubernetes.md) — requests justes, bin packing, cluster autoscaler et Karpenter, coût idle et frais de control plane
- [IA et GenAI](02-optimisation-usage/08-ia-genai.md) — tokens d'entrée et de sortie, plus petit modèle suffisant, débit provisionné seulement si stable, KPIs par résultat réussi
- [Priorisation](02-optimisation-usage/09-priorisation.md) — quick wins, matrice gain × effort, payback, savings vs cost avoidance, usage avant tarif
- [Sustainability](02-optimisation-usage/10-sustainability.md) — scopes 1, 2, 3, carbon-aware computing (time et region shifting), SCI par unité fonctionnelle, outils carbone

## Ce qu'il faut maîtriser

Topics officiels du cours couverts : **The Iron Triangle**, **Optimizations** (côté usage ; le côté tarif est dans la fiche 03) et **Sustainability**.
Capabilities du Framework : **Usage Optimization**, **Architecting & Workload Placement**, **Licensing & SaaS** et **Sustainability** (domaine *Optimize Usage & Cost*), plus la catégorie technologique **AI** (§ 14). Le travail est porté par l'**ingénierie**, de façon décentralisée, avec une stratégie définie avec FinOps et Product. Les bases (leviers, COIN, personas, maturité) sont dans la fiche FOCP [05](../../03-finops-practitioner/topics/05-optimize-usage-cost.md) : ici on va dans le **technique**.

### 1. The Iron Triangle : coût, vitesse, qualité

- Principe FinOps n° 2 (*Business value drives technology decisions*) : **« Make conscious trade-off decisions among cost, quality, and speed. »**
- Triangle de projet (« good, fast, cheap : pick two ») : en général on peut optimiser **deux coins**, le troisième en pâtit. Le FinOps ne cherche pas le coût minimal. Il rend l'arbitrage **explicite**, **documenté** et **revu** après livraison.
- **Quality** = performance, fiabilité, sécurité, résilience · **Speed** = time-to-market, vitesse de livraison · **Cost** = dépense et efficacité de consommation.
- La page Usage Optimization élargit le triangle : arbitrer entre **cost, quality, performance et environmental impact** ; une utilisation plus haute ou plus basse que l'optimum peut être justifiée par la valeur métier.
- **Value thresholds** : seuils d'action « so that time is not wasted on trivial improvements ». On fixe des seuils **valeur / risque par workload** et des cibles de coût, de performance et de durabilité.
- Mesurer l'arbitrage par la **valeur** : un coût qui monte n'est pas un problème si le **coût unitaire** baisse (coût par transaction, par To traité).

| Exigence métier | Coins prioritaires | Compromis acceptable | Choix techniques typiques |
|---|---|---|---|
| Lancement dans 2 semaines pour un événement | Speed + Quality | **Coût** élevé temporairement, à revoir après | Services managés, on-demand, marge de capacité, rightsizing planifié après l'événement |
| Paiement en prod, SLA 99,99 % | Quality (+ Speed de reprise) | **Coût** : redondance, réplicas | Multi-zone, réplicas, autoscaling avec marge ; engagement sur la base stable |
| Batch analytique nocturne, deadline 6 h | Cost + Quality (résultat exact) | **Vitesse** : le job peut être plus lent | Spot avec checkpoint, ARM, scale-to-zero, décalage horaire |
| PoC ou sandbox | Speed + Cost | **Qualité** : pas de HA, interruptions acceptées | Spot, burstable, une seule zone, TTL / suppression auto |
| Archive réglementaire, lue sur demande d'audit | Cost + Quality (intégrité, rétention) | **Vitesse** de restitution (heures) | Tier Archive, lifecycle, LRS si le RPO l'autorise |
| Produit en hypercroissance | Speed | **Coût unitaire** élevé au début, sous surveillance | On-demand, serverless ; optimiser quand la demande se stabilise |

### 2. Quel levier pour quel symptôme

| Symptôme observé | Levier | Remarque |
|---|---|---|
| Ressource sans aucun usage ni propriétaire | **Waste reduction** (suppression) | Notifier le propriétaire, snapshot de sécurité si besoin |
| Hors prod allumé 24/7, utilisé en heures ouvrées | **Scheduling** (workload management) | Cible n° 1 : environnements hors production |
| Charge cyclique (pics jour/nuit, fin de mois) | **Autoscaling** | Dimensionner au pic = payer le pic 24/7 |
| Usage intermittent, longues périodes à zéro | **Scale-to-zero** / serverless | Attention au cold start |
| Non scalable, utilisation durablement basse | **Rightsizing** | Disruptif (redémarrage) → coordonner |
| CPU bas mais mémoire haute | **Changement de famille** (memory-optimized) | Ne pas réduire en regardant le CPU seul |
| Ancienne génération de VM | **Modernisation** (génération récente, ARM) | Vérifier les engagements resource-based liés |
| Batch tolérant aux pannes, relançable | **Spot** | Compté en rate **ou** en usage optimization |
| Données froides en stockage chaud | **Tiering + lifecycle** | Durées minimales et coûts de lecture |
| Lectures massives cross-région | **Co-localisation** compute / données | L'egress inter-région est facturé |
| Pods qui réservent bien plus qu'ils n'utilisent | **Requests rightsizing** + bin packing | L'autoscaler peut alors retirer des nœuds |
| Licences payées par cœur sur des VMs larges | **Licensing** : BYOL / Hybrid Benefit, vCPU contraints | Dimensionner aussi selon le modèle de licence |
| Traitement flexible dans le temps ou le lieu | **Temporal / geographic shifting** | Moins cher et/ou moins carboné, si conformité et latence OK |

### 3. Rightsizing : données et méthode

| Donnée | Pourquoi | Piège |
|---|---|---|
| **CPU** p95 (pas la moyenne) | Dimensionner sur les pics réels | Une moyenne de 30 % peut cacher un p95 à 90 % |
| **Mémoire** p95/p99 | Souvent le vrai facteur limitant | L'hyperviseur ne voit pas l'usage mémoire de l'OS invité : en général un **agent** est nécessaire (CloudWatch agent, Azure Monitor Agent / VM insights, Ops Agent). Azure expose aussi des métriques de plateforme *Available Memory Bytes* et *Available Memory Percentage* (sans agent) ; Google Cloud surveille la mémoire par défaut |
| **Réseau**, IOPS, débit disque | Une taille plus petite a des plafonds réseau et disque plus bas | Accelerated Networking, Premium Storage |
| **Fenêtre de lookback** | Couvrir un cycle métier complet (fin de mois, batch hebdo) | 7 jours ratent la clôture mensuelle |
| Contexte : prod / non-prod, user-facing ou non | Cibles d'utilisation différentes | Une VM de DR ou en préchauffe est sous-utilisée **par conception** |

**Repères Azure Advisor** (doc Microsoft) :
- Lookback **7 jours par défaut**, configurable : **7, 14, 21, 30, 60 ou 90 jours** (jusqu'à 48 h pour recalculer).
- **Shutdown** : CPU (P95 du max) **< 3 %**, réseau sortant < 2 % ; la mémoire n'est **pas** prise en compte pour l'arrêt.
- **Resize** : CPU, **mémoire** et réseau sortant. Cible sur la nouvelle taille :
  - user-facing : CPU et réseau **P95 ≤ 40 %**, mémoire **P99 ≤ 60 %** ;
  - non user-facing : P95 ≤ 80 %, mémoire P99 ≤ 80 %.
- Propose une taille inférieure, une **génération plus récente** ou une **autre famille** ; sur VMSS, il privilégie la **baisse du nombre d'instances**.
- Recommandation **burstable** (B-series) si la moyenne est basse avec des pics.
- ⚠️ Économies estimées aux **tarifs publics**, **sans tenir compte des réservations ni des savings plans** : le gain réel peut être plus faible, voire négatif si un engagement ne couvre plus la nouvelle famille.
- Équivalents ailleurs : AWS Compute Optimizer (14 jours par défaut, 32 jours gratuits, 93 jours avec les *enhanced infrastructure metrics* payantes), recommandations de type de machine sur Google Cloud (8 jours de métriques).

**Méthode** : taille inférieure dans la famille → famille plus adaptée → génération plus récente / ARM → PaaS ou serverless. Planifier l'interruption avec l'équipe, mesurer après, et **rightsizer avant de réserver**.

### 4. N'allumer que quand c'est utile

Calcul à connaître : dev allumé 12 h × 5 j = **60 h / 168 h** → environ **64 % d'économie** sur le compute (et ≈ 217 h facturées par mois au lieu de 730 pour 10 h × 5 j).

| Mécanisme | Quand | Outils (Azure / générique) |
|---|---|---|
| **Scheduling** | Charges prévisibles hors prod | Auto-shutdown VM, Start/Stop VMs v2, runbooks Automation, Logic Apps |
| **Horizontal scaling** (scale out/in) | Charge variable, application sans état | VMSS autoscale, App Service, HPA Kubernetes, autoscaling Databricks |
| **Vertical scaling** (scale up/down) | Application difficile à distribuer | Changement de taille, souvent avec redémarrage ; VPA en Kubernetes |
| **Scale-to-zero** | Charge intermittente | Functions consumption, Container Apps `minReplicas = 0`, KEDA, SQL Database serverless auto-pause, SQL warehouse auto-stop |

- **Stop ≠ Deallocate** : sur Azure, seul *Stopped (deallocated)* arrête la facture compute. Les disques et les IP publiques statiques restent facturés dans tous les cas.
- KPI du Framework : **Auto-scaling efficiency rate** = coût au provisionnement maximal pour tenir la demande ÷ coût avec autoscaling pour la même demande (plus haut = mieux).
- Autoscaling bien réglé : métrique pertinente (CPU, longueur de file, requêtes), **cooldown**, min/max réalistes. Un minimum trop haut annule le gain.

### 5. Ressources orphelines et inactives

| Ressource | Signal de détection | Coût qui continue |
|---|---|---|
| Disque managé non attaché | `diskState = Unattached` | Capacité provisionnée (taille du disque, pas l'usage) |
| Snapshot ancien | `timeCreated` > rétention définie | Go stockés (incrémental = delta) |
| IP publique non associée | Pas d'`ipConfiguration` ni de NAT Gateway | Facture horaire (SKU Standard) |
| Load balancer / Application Gateway inactif | Backend pool vide, 0 trafic | Heures + règles |
| NAT / VPN gateway inactive | 0 Go traité | Heures fixes |
| App Service plan vide | `numberOfSites = 0` | Le plan, pas les apps |
| VM arrêtée non désallouée | `PowerState/stopped` | Compute complet |
| NIC orpheline | Ni VM ni private endpoint | Gratuit, mais bruit et risque |

Cycle sûr : **détecter → notifier le propriétaire (tag Owner) → délai → supprimer** (snapshot de sécurité si besoin), puis **prévenir** par politique (tags obligatoires, TTL, suppression des disques avec la VM). Requêtes KQL dans le lab.

### 6. Stockage : tiers, cycle de vie, formats, rétention

| Tier Blob (Azure) | Durée minimale | En ligne ? | Usage |
|---|---|---|---|
| **Hot** | — | Oui (ms) | Accès fréquent |
| **Cool** | 30 jours | Oui (ms) | Accès occasionnel |
| **Cold** | 90 jours | Oui (ms) | Accès rare, lecture immédiate encore requise |
| **Archive** | 180 jours | **Non** | Réhydratation **jusqu'à 15 h** (priorité standard ou high) |
| **Smart tier** | — | Oui | Déplace automatiquement entre hot, cool et cold selon l'usage |

- Plus c'est froid : stockage moins cher, **lecture, transactions et récupération plus chères**. Frais de **suppression anticipée** au prorata si on supprime, réécrit ou change de tier avant la durée minimale (durées valables pour les comptes GPv2).
- Archive : **LRS, GRS, RA-GRS uniquement** (pas ZRS ni GZRS). La lifecycle policy **ne réhydrate pas** une donnée archivée.
- Équivalents : S3 Standard-IA / Glacier / Intelligent-Tiering, classes Nearline / Coldline / Archive de Google Cloud.

| Profil d'accès | Choix |
|---|---|
| Lu tous les jours | Hot |
| Lu quelques fois par mois, conservé > 30 j | Cool |
| Lu quelques fois par an, lecture immédiate exigée | Cold |
| Lu exceptionnellement, délai de plusieurs heures accepté, conservé > 180 j | Archive |
| Profil inconnu ou variable | Smart tier / Intelligent-Tiering |
| Sans valeur après N jours | **Delete** via lifecycle (la donnée la moins chère est celle qu'on ne garde pas) |

Côté data engineering :
- **Formats colonnes compressés** (Parquet, Delta) : moins de Go stockés **et** moins de données scannées, donc moins de compute.
- **Delta** : `OPTIMIZE` / liquid clustering (moins de petits fichiers, data skipping). `VACUUM` purge les anciennes versions : la time travel a un coût de stockage.
- **Déduplication** et **rétention** définies par politique (logs, sauvegardes, snapshots, versions de blobs, soft delete).
- **Redondance** : LRS < ZRS < GRS en coût ; ne payer la géo-redondance que si le RPO l'exige.
- Disques : bon type (Standard HDD/SSD, Premium, Premium SSD v2 avec IOPS réglables) ; un disque provisionné se paie à sa taille.

### 7. Bases de données

| Situation | Levier |
|---|---|
| Base de dev ou intermittente | **Serverless avec auto-pause** (ex. Azure SQL Database serverless, General Purpose) |
| Lectures lourdes, écritures modestes | **Read replicas** dimensionnées sur leur propre charge, pas copies de la primaire |
| Plusieurs petites bases aux pics décalés | **Pool élastique** (partager la capacité) |
| Stockage qui gonfle | Purge, archivage des données froides, compression, index inutiles |
| Requêtes coûteuses | Optimiser requêtes et index **avant** d'augmenter la taille |
| Charge stable et forte | Provisionné + engagement (fiche 03) |

### 8. Choix d'architecture compute

| Option | Favorise le coût quand… | Attention |
|---|---|---|
| **Serverless / consommation** | Charge irrégulière, faible utilisation, pics imprévisibles | À forte utilisation constante, plus cher que le provisionné |
| **Containers** (Kubernetes, Container Apps) | Plusieurs services à densifier, bin packing | Coût d'exploitation du cluster, capacité inactive |
| **VMs provisionnées (+ engagement)** | Charge stable et forte, utilisation élevée | Rightsizer avant d'engager |
| **PaaS / managé** | Le coût humain compte (patching, HA, sauvegardes inclus) → regarder le **TCO** | Prix unitaire parfois plus haut |
| **ARM** (Graviton, Cobalt, Axion, Ampere) | Code portable (Linux, langages managés, conteneurs multi-arch) | Recompiler et tester ; AWS annonce aujourd'hui jusqu'à 20 % de coût en moins que l'x86 comparable (le « 40 % de prix-performance » était l'annonce Graviton2) et jusqu'à 60 % d'énergie en moins (chiffres fournisseur « up to ») |
| **Spot / preemptible** | Batch interruptible, sans état, rejouable, CI, rendu | Préavis court (~30 s sur Azure ; Google Cloud : 0 s par défaut ou 120 s configurables, puis arrêt ≤ 30 s ; 2 min sur AWS) ; remise jusqu'à ~90 % ; checkpointing, diversité de tailles |
| **Burstable** (B-series) | Moyenne basse avec pics courts | Crédits CPU épuisables |

Principes *Cost Optimization* (Well-Architected) : une **baseline de coût** dès la conception, des **garde-fous**, **chaque environnement traité différemment** (le dev ne copie pas la prod). Placement (Architecting & Workload Placement) : comparer coût, valeur, souveraineté, résilience et durabilité, avec les **effets de second ordre** (egress, licences, compétences).

#### Modèles de coût serverless et conteneurs (ce qui fait la facture)

| Modèle | Unités facturées | Coût caché / piège |
|---|---|---|
| **Functions (FaaS)** | Nombre de **requêtes** + **durée × mémoire allouée** (Go-seconde) | La mémoire allouée fixe aussi le CPU : trop petite = plus lente, pas forcément moins chère. *Provisioned concurrency* / instances préchauffées (contre le cold start) = payées même sans trafic |
| **Conteneurs serverless** (Fargate, Cloud Run, Container Apps) | vCPU-seconde + Go-seconde demandés (± requêtes) | Payé sur ce qui est **demandé**, pas consommé ; minimum d'instances > 0 = coût fixe |
| **Kubernetes managé** | **Nœuds** (VM) + **frais de control plane** par cluster | EKS 0,10 $/cluster/h (0,60 $/h en *extended support* d'une ancienne version K8s) ; GKE 0,10 $/cluster/h (crédit gratuit couvrant un cluster zonal ou Autopilot par billing account) ; AKS : tier Free sans SLA, tier Standard payant (≈ 0,10 $/cluster/h, à vérifier). Beaucoup de petits clusters = beaucoup de frais fixes et d'idle |
| **Kubernetes « autopilot »** (GKE Autopilot, EKS Auto Mode…) | Ressources des **pods** demandées (ou nœuds gérés + frais) | Les requests deviennent directement la facture |

**Point de bascule serverless / provisionné** = coût fixe mensuel du provisionné ÷ coût variable par unité du serverless. Ex. : 1 500 $/mois provisionné vs 0,20 $ pour 1 000 requêtes (200 $ par million) → bascule à **7,5 M requêtes/mois**. En dessous, serverless ; au-dessus, provisionné (+ engagement). Toujours intégrer la **trajectoire de croissance** et le coût humain d'exploitation (TCO).

#### Licensing-aware architecture
Le modèle de licence d'un logiciel (par cœur, par vCPU, par hôte, par utilisateur) fait partie des critères de placement : il peut favoriser des tailles à **vCPU contraints**, des **hôtes dédiés** (certaines licences l'exigent, à vérifier selon l'éditeur) ou un service **PaaS/SaaS** où la licence est incluse. Voir § 11.

### 9. Kubernetes

| Levier | Idée | Outil type |
|---|---|---|
| **Rightsizing des requests** | Le scheduler réserve selon les **requests** ; l'allocation de coût se fait souvent sur max(request, usage) | Recommandations VPA, métriques Prometheus |
| **Limits** | Plafonner pour protéger les voisins ; mémoire sans limite = risque d'OOM | Policies de namespace (LimitRange, ResourceQuota) |
| **Bin packing** | Remplir les nœuds avant d'en ajouter | Requests justes + profils de scheduling |
| **Cluster autoscaler** | Ajoute des nœuds si des pods sont *pending*, retire les nœuds sous-utilisés | Cluster Autoscaler |
| **Provisioning juste-à-temps** | Choisit la taille de nœud adaptée et **consolide** | Karpenter ; AKS Node Auto Provisioning (basé sur Karpenter) |
| **Pod autoscaling** | HPA sur la charge, KEDA sur les événements, jusqu'à zéro | HPA, KEDA |
| **Node pools spot** | Workloads tolérants sur des nœuds spot | Taints / tolerations |
| **Namespaces inactifs** | Dev/test réduits à zéro hors heures | Scale planifié, TTL sur les environnements éphémères |

Coût **idle** d'un cluster = capacité des nœuds − ce qui est demandé (requests). Des requests gonflées bloquent le bin packing : les nœuds sont « pleins » sur le papier mais peu utilisés en réalité.

### 10. Transfert de données et egress

- Compute et données dans la **même région** (et, si le fournisseur facture le trafic inter-zones, réfléchir au placement par zone).
- **Filtrer et agréger à la source**, compresser, formats colonnes : moins de Go qui voyagent.
- **CDN / cache** pour la diffusion vers Internet : moins d'egress depuis l'origine, latence plus faible.
- **Connectivité privée** : endpoints de type *gateway* (S3, DynamoDB sur AWS) et *service endpoints* Azure sans surcoût, à l'inverse de NAT Gateway, Private Endpoint ou Firewall (heure + Go traité).
- Réplication inter-région seulement si le SLA / DR l'exige ; partage cross-région (Delta Sharing) = egress → répliquer une fois plutôt que relire en continu.
- L'**ingress** est en général gratuit ; l'egress Internet est dégressif par paliers.

#### Coût de l'observabilité (logs, métriques, traces)
Souvent un des postes partagés qui croît le plus vite, rarement optimisé.

| Driver | Levier |
|---|---|
| **Volume ingéré** (facturé au Go) | Ne pas envoyer les logs *debug* en prod, filtrer à la source, **échantillonner** les traces, dédupliquer |
| **Classe / plan de stockage du log** | Classes à ingestion moins chère et fonctions réduites pour les logs verbeux ou d'audit peu requêtés : Azure Monitor *Basic* / *Auxiliary* (vs *Analytics*), CloudWatch Logs *Infrequent Access* (seule l'ingestion diffère ; classe non modifiable après création du log group) |
| **Rétention** | Rétention courte en « chaud », puis archive ou export vers du stockage objet ; durée fixée par politique (conformité) |
| **Cardinalité des métriques** | Chaque combinaison de labels = une série facturée : éviter les labels à valeurs illimitées (user id, request id) |
| **Allocation** | Coût partagé réparti par **proxy** (Go ingérés par équipe ou par namespace), voir fiche 01 |

### 11. Licences

- **BYOL / Azure Hybrid Benefit** : réutiliser des licences Windows Server ou SQL Server (avec Software Assurance ou abonnement) au lieu de payer des images « license included ». Fonctionne aussi pour RHEL / SLES.
- Licences **par cœur** : le nombre de vCPU fait le coût. **vCPU contraints** (ex. tailles Azure du type E32-8s) ou *Optimize CPUs* (AWS) : garder mémoire et IO d'une grande taille avec moins de cœurs actifs à licencier.
- Éditions : ne payer Enterprise que si ses fonctions servent (ex. SQL Standard vs Enterprise).
- SaaS : récupérer les sièges inactifs (Active-to-Provisioned ratio), voir fiche FOCP.

**Licensing & SaaS côté ingénieur** (capability du Framework) : éviter le **sur-déploiement** (risque de conformité, pénalités d'audit) et le **sous-déploiement** (*shelfware*). Contrats souvent pluriannuels, **true-up** accepté par l'éditeur mais rarement de *true-down* ; compteurs secondaires (API, données stockées, dépassements de palier).

| Responsabilité Engineering (Framework) | Concrètement |
|---|---|
| Comparer licences existantes / **BYOL** et SaaS dès la conception | IaaS + licence vs PaaS / SaaS licence incluse, dans le cost model |
| **Taguer** les ressources éligibles BYOL | Retrouver ce qui consomme des droits (tag `license=byol`) |
| **Prévenir** FinOps et SAM quand une licence ou un contrat SaaS n'est plus nécessaire | Avant le renouvellement automatique |
| Signaler les changements de workload qui modifient les volumes de licences ou de SaaS | Migration, ajout de cœurs, nouveau tenant |
| Finir revues et optimisations **avant** le renouvellement | Négocier sur un volume nettoyé |

| KPI (Framework) | Formule |
|---|---|
| **Active-to-Provisioned User Ratio** | utilisateurs actifs ÷ provisionnés × 100 |
| **License Utilization Rate** | licences assignées ÷ achetées × 100 |
| **SaaS Unit Cost** | coût SaaS total ÷ unités consommées (utilisateur actif, transaction, appel d'API, Go) |
| **SaaS Optimization ROI** | économies des actions SaaS ÷ coût de mise en œuvre |

- Maturité : Crawl = termes revus **au renouvellement** ; Walk = données SaaS et marketplace **en FOCUS**, checklist avant signature (prix, engagement, marketplace, BYOL), suivi des seuils contractuels ; Run = coûts SaaS dans le showback/chargeback, **récupération automatique** des sièges selon des seuils d'usage, optimisation terminée avant renouvellement.
- Piège marketplace : acheter « à la demande » sur la marketplace alors qu'on détient déjà des droits BYOL = **paiement en double**.

### 12. Prioriser et mesurer

**Matrice de priorisation** (économie × effort, pondérée par le risque) :

| | Effort faible | Effort élevé |
|---|---|---|
| **Gain élevé** | **Quick wins** → à faire maintenant (orphelins, scheduling, lifecycle) | **Big bets** → roadmap, business case (ré-architecture, ARM, K8s) |
| **Gain faible** | **Fill-ins** → automatiser en masse (IP libres, policies) | **Money pits** → ne pas faire (sous le value threshold) |

- Score simple : **économie mensuelle × facteur de risque ÷ effort (jours)** ; **payback** = coût de mise en œuvre ÷ économie mensuelle.
- **Backlog** d'optimisation tenu dans l'outil des équipes (tickets), avec un **propriétaire ingénieur**, une estimation et un suivi **réel vs estimé**.
- **Usage avant tarif, avec nuance** : on ne réserve pas une ressource surdimensionnée, mais attendre la fin de toute l'optimisation coûte plus cher. On engage la **base stable** post-optimisation et on itère.
- **Savings vs cost avoidance** :
  - *savings* = baisse visible de la facture par rapport à une baseline (ex. rightsizing de 10 k$ à 6 k$ = 4 k$/mois) ;
  - *cost avoidance* = coût qui aurait eu lieu mais a été évité (ex. une politique bloque un déploiement surdimensionné) : réel, mais **invisible sur la facture**. À reporter séparément.
- Calculer les économies sur le **coût effectif** (après remises), pas sur le prix public. Éviter la **double comptabilisation** usage + tarif.

### 13. Sustainability (GreenOps)

**Capability Sustainability** : intégrer des critères et métriques environnementaux aux activités FinOps, en pesant l'impact environnemental **aux côtés de la valeur financière** (cloud, data centers, data platforms, IA, postes de travail). Le terme **GreenOps** (usage courant, pas un terme de la page du Framework) désigne la même idée : réduire l'empreinte carbone par l'usage efficace des ressources, avec les mêmes gestes que le FinOps.

- **Scopes (GHG Protocol)** :
  - **Scope 1** : émissions directes (groupes électrogènes, fuites de réfrigérants) ;
  - **Scope 2** : électricité achetée ;
  - **Scope 3** : chaîne de valeur (fabrication du matériel, bâtiments, transport…).
  - Pour le **client** cloud, les scopes 1 et 2 du fournisseur relèvent de **son propre scope 3** (biens et services achetés).
- **Location-based** (mix moyen du réseau local) vs **market-based** (intègre les achats d'énergie renouvelable du fournisseur).
- **Carbone opérationnel** (énergie consommée) vs **embodied carbon** (fabrication et fin de vie du matériel).
- Données imparfaites mais **directionnellement justes**, hypothèses documentées.

| Outil fournisseur | Ce qu'il donne | État fin 2026 |
|---|---|---|
| **AWS Customer Carbon Footprint Tool** (CCFT) | Émissions par service et région ; scope 3 ajouté en octobre 2025 | **Déprécié le 30 juin 2026**, remplacé par l'**AWS Sustainability console** (lancée le 31 mars 2026 : API, exports CSV, scopes 1 à 3) |
| **Azure Emissions Impact Dashboard** (Power BI) | Reporting d'entreprise, scopes 1 à 3 | **Retrait annoncé le 31 mars 2027** |
| **Azure Carbon optimization** (portail) | Émissions par ressource, groupe de ressources, abonnement ; recommandations ; REST API et CSV ; données mensuelles (≈ J+19), 12 mois de rétention ; rôle *Carbon optimization Reader* | Outil recommandé |
| **Google Cloud Carbon Footprint** | Scopes 1, 2 (location- et market-based), 3 ; par projet, produit, région ; mensuel | Actif |

Les banques de questions peuvent encore citer les anciens noms (CCFT, Emissions Impact Dashboard).

**Carbon-aware computing** : l'intensité carbone du réseau (gCO2e/kWh) varie selon **la région et l'heure**.
- **Time shifting** : lancer un job flexible aux heures où l'électricité est la moins carbonée.
- **Region shifting** : exécuter dans une région au mix plus bas carbone, si souveraineté, latence et coût le permettent.
- **Demand shaping** : dégrader la qualité de service (résolution, fréquence) quand le carbone est haut.
- Données : Electricity Maps, WattTime, Carbon Aware SDK de la Green Software Foundation.

| Levier | Effet coût | Effet carbone | Remarque |
|---|---|---|---|
| Supprimer l'inactif / les orphelins | ↓↓ | ↓↓ | Gain double, sans arbitrage : **premier levier** |
| Rightsizing, scheduling, autoscaling | ↓ | ↓ | « L'efficacité d'usage est le levier principal » |
| Génération récente / ARM | ↓ | ↓ | Meilleure performance par watt |
| Managé / serverless (mutualisé) | ± | ↓ | Utilisation plus haute du matériel partagé |
| Tiering, rétention, compression, colonnes | ↓ | ↓ | Moins de disques et de calcul |
| Time shifting | ≈ | ↓ | Exige un workload flexible |
| Region shifting vers un réseau bas carbone | ± (parfois ↑) | ↓↓ | Souveraineté, latence, egress |
| Engagement (réservation) | ↓ | 0, voire ↑ | Peut **décourager la réduction de taille** |
| Multi-région actif pour la résilience | ↑ | ↑ | Arbitrage qualité vs coût vs carbone |
| Compensation carbone (offsets) | ↑ | 0 en opérationnel | Compense, ne **réduit** pas |

- **Arbitrages cités par le Framework** : une remise peut décourager la réduction de taille ; des politiques de disponibilité (ex. serveurs à ~30 % de CPU max) vont contre l'efficacité ; une co-location à faible latence peut être moins efficace ; une région moins chère peut être plus carbonée (ou l'inverse).
- **KPIs du Framework** :
  - **Carbon Waste** = carbone de la ressource actuelle − carbone de la ressource optimisée ;
  - **Carbon Efficiency** = carbone optimisé ÷ carbone actuel ;
  - carbone par unité de SKU ; carbone par unité de dépense ; précision des prévisions carbone ; % du carbone conforme à la politique de tags.
- **SCI** (*Software Carbon Intensity*, Green Software Foundation, devenu **ISO/IEC 21031:2024**) : **SCI = ((E × I) + M) par R**. E = énergie (kWh), I = intensité carbone, M = embodied, R = unité fonctionnelle (par utilisateur, par appel d'API, par entraînement). C'est un **taux** : il baisse avec l'efficacité, pas avec la compensation.
- Green Software Foundation : 3 actions, **energy efficiency, hardware efficiency, carbon awareness**.
- AWS Well-Architected, pilier Sustainability :
  - **responsabilité partagée** : le fournisseur gère la durabilité *du* cloud, le client la durabilité *dans* le cloud ;
  - principes : comprendre son impact, fixer des objectifs, **maximiser l'utilisation**, adopter le matériel et le logiciel plus efficaces, utiliser des services managés, réduire l'impact aval.

### 14. FinOps pour l'IA (GenAI, tokens, GPU)

Source principale : paper *AI FinOps Overview* (FinOps Foundation). Le contenu exact du cours FCE sur l'IA n'a pas pu être vérifié (à vérifier).

**Drivers de coût**
- **Tokens** (API de modèles) : facturés en **entrée** (*input*) et en **sortie** (*output*), en général à des prix différents (la sortie coûte plus cher). Les tokens facturés dépassent ce que tape l'utilisateur : l'application ajoute **system prompt, historique de conversation et contenu récupéré** (RAG).
- **Training vs inference** : l'entraînement et le fine-tuning consomment surtout des **heures GPU** ; l'inférence est facturée au token, à l'appel ou à l'heure. Taguer séparément training / inference / production / expérimentation.
- **GPU et infrastructure** (modèles auto-hébergés) : heures GPU, stockage, réseau ; GPU rares et chers → l'idle GPU est le gaspillage le plus coûteux.

**Modèles de tarification**

| Modèle | Principe | Risque |
|---|---|---|
| **On-demand / pay-as-you-go** | Au token, à l'appel ou à l'heure | Usage qui s'emballe sans limites ni monitoring |
| **Provisioned throughput** (débit réservé, type PTU) | Bloc fixe de débit, **payé utilisé ou non** | Plus cher **par token** que l'on-demand si l'utilisation est faible |
| **Engagements / réservations** | Remise contre engagement d'usage ou de dépense ; réservations de capacité GPU pour charges prévisibles | Engagement sous-utilisé si le workload change (les modèles évoluent vite) |
| **Spot, preemptible, batch** | Remisé mais interruptible ou différé | Checkpointing nécessaire (training) ; batch seulement pour le non urgent |

**Leviers d'optimisation**
- **Choix du modèle** : *« the least expensive one that meets the quality bar for the task »* ; **router** les requêtes simples vers des modèles plus petits.
- **Prompt caching** pour les préfixes de prompt stables (la structure du prompt décide si le cache rapporte).
- **Batch** pour le travail non sensible au délai.
- **Moins de tokens** : récupérer seulement le contenu pertinent, raccourcir le system prompt, limiter la longueur de sortie, gérer l'historique.
- **Efficacité GPU** : autoscaling, arrêt des instances inactives, rightsizing, spot avec checkpointing.
- Provisioned throughput seulement pour un débit **stable et élevé** ; sinon pay-as-you-go (même logique que « couvrir le plancher », fiche 03).

**Unit metrics et KPIs (paper AI FinOps Overview)**

| KPI | Formule / sens |
|---|---|
| **Cost per inference**, **cost per million tokens** | Efficacité de ressource |
| **Cost per successful outcome** (métrique de tête) | Coût total de **tous** les runs ÷ runs qui atteignent le niveau de qualité |
| **Cache hit rate** | lectures du cache ÷ total des entrées (lectures cache + écritures cache + entrées non cachées) |
| **Resource utilization efficiency** | capacité utilisée ÷ capacité provisionnée (GPU, débit réservé) |
| **Model fit** | Part des requêtes envoyées à un modèle plus puissant que nécessaire |

Les coûts IA varient d'un run à l'autre : reporter les coûts unitaires en **distributions** (médiane, p95), pas en moyenne seule.

**Allocation** : les nouveaux SKU et les factures directes des fournisseurs de modèles n'ont souvent **pas de tags** → instrumentation côté ingénierie : **une clé d'API par équipe / application / centre de coût**, passerelle (*AI gateway*, proxy) qui journalise l'appelant, showback avant chargeback pour les modèles partagés. FOCUS 1.5 aide : `PrincipalId`, `CredentialId` (ex. clé d'API), et dans `SkuPriceDetails` les propriétés `ModelId`, `ModelFamily`, `TokenDirection`, `TokenCacheAction` (fiche 01).

**Total Cost of AI (TCA)** (paper FinOps Foundation) : coût complet d'un produit enrichi par l'IA = consommation directe (tokens, engagements, sièges) + infrastructure partagée (passerelles, pipelines, observabilité) + **travail des équipes plateforme** + capacités partagées (fine-tuning, données) + **gaspillage idle et engagé** (engagements inutilisés, débit réservé inactif, sièges inactifs), mesuré **séparément** avant d'entrer dans un taux. Le travail humain est « la part la plus grosse et la moins visible ».

## Mind map
```mermaid
mindmap
  root((Optimiser usage))
    Iron Triangle
      Cost Speed Quality
      Pick two
      Value thresholds
    Rightsizing
      p95 pas moyenne
      Agent pour mémoire
      Lookback cycle complet
    Allumer si utile
      Scheduling hors prod
      Autoscaling
      Scale to zero
    Gaspillage
      Disques non attachés
      IP publiques libres
      Snapshots anciens
    Stockage
      Tiers et lifecycle
      Parquet et Delta
      Rétention et suppression
    Architecture
      Serverless si irrégulier
      ARM et génération récente
      Spot si interruptible
    Kubernetes
      Requests justes
      Bin packing
      Autoscaler et Karpenter
    IA et GenAI
      Tokens entrée et sortie
      Plus petit modèle suffisant
      Débit provisionné si stable
    Priorisation
      Quick wins
      Savings vs avoidance
    Sustainability
      Scope 1 2 3
      Carbon aware
      SCI par unité
```

## Cheat codes
- **« Deux coins sur trois »** : cost, speed, quality ; l'arbitrage doit être **conscient** et documenté (principe 2).
- **« 60 sur 168 »** : dev allumé en heures ouvrées = ~64 % de compute économisé.
- **« Stop ≠ Deallocate »** : seul *Stopped (deallocated)* arrête la facture compute.
- **« Taille avant tarif »** : on rightsize avant d'acheter un engagement.
- **« p95 CPU, p99 mémoire »** : jamais la moyenne ; la mémoire demande en général un agent.
- **« 40 / 60 »** : cibles Advisor user-facing (CPU p95 ≤ 40 %, mémoire p99 ≤ 60 % sur la nouvelle taille).
- **« Plus c'est froid, plus c'est cher à relire »** : durées minimales 30 / 90 / 180 ; Archive hors ligne, jusqu'à 15 h.
- **« Irrégulier → serverless, stable → provisionné + engagé, interruptible → spot »**.
- **« Les requests font la facture du cluster »** : requests gonflées = nœuds vides payés.
- **« La donnée ne voyage pas, le calcul vient à elle »** : contre l'egress.
- **« Détecter, prévenir, attendre, supprimer »** : cycle de nettoyage des orphelins.
- **« Savings sur la facture, avoidance hors facture »**.
- **« Le kWh le plus propre est celui qu'on ne consomme pas »** : supprimer l'inactif avant de déplacer la charge.
- **« Leur scope 1+2 = ton scope 3 »**.
- **« SCI par R »** : un taux par unité fonctionnelle ; les offsets ne le font pas baisser.
- **« Le plus petit modèle qui tient la qualité »** : router, cacher, batcher, raccourcir les prompts.
- **« Débit réservé = payé plein ou vide »** : provisioned throughput seulement pour un débit stable et élevé.
- **« Coût par résultat réussi »** : tous les runs au numérateur, seulement les réussis au dénominateur.
- **« Fixe ÷ variable = bascule »** : serverless sous le seuil, provisionné au-dessus.
- **« Logs : moins ingérer, moins garder, moins de labels »**.
- **« True-up oui, true-down non »** : optimiser **avant** le renouvellement.

## Pièges d'examen
- La moins chère n'est pas forcément la bonne réponse : il faut **respecter les exigences** (SLA, performance, conformité) au moindre coût.
- « Rightsizer sur la moyenne CPU » → faux : p95/p99, mémoire comprise, sur un cycle métier complet.
- « Pas de métrique mémoire, donc on réduit selon le CPU » → risqué : installer l'agent ou garder une marge.
- Supprimer une ressource « orpheline » sans contacter le propriétaire = mauvaise pratique ; notifier d'abord.
- Archive n'est pas lisible en ligne : réhydratation jusqu'à 15 h et payante ; pas d'Archive sur ZRS / GZRS.
- Changer de tier ou supprimer avant la durée minimale → frais de suppression anticipée.
- Le rightsizing est mené par **l'ingénierie** ; le FinOps fournit données, priorités et suivi.
- Serverless n'est pas toujours moins cher : à forte utilisation constante, le provisionné engagé gagne.
- Spot pour une base de données stateful critique → faux.
- CDN pour réduire l'egress d'un cluster analytique qui lit cross-région → faux : le CDN sert la diffusion vers les utilisateurs ; il faut **co-localiser**.
- Les économies Advisor ignorent les réservations : un rightsizing peut « orpheliner » un engagement.
- Reporter le cost avoidance comme une baisse de facture → faux, à reporter séparément.
- « Acheter des crédits carbone » n'est pas une optimisation : on **réduit** d'abord (usage), on compense éventuellement ensuite.
- Le geographic shifting est conditionné par la souveraineté des données, la latence et l'egress.
- Un engagement peut aller **contre** la durabilité s'il décourage la réduction de taille.
- « Le provisioned throughput est toujours moins cher par token » → **faux** : payé même inutilisé ; plus cher que l'on-demand à faible utilisation.
- Le coût de tokens d'une application ≠ la longueur des questions des utilisateurs : system prompt, historique et contexte RAG sont facturés.
- « Prendre le modèle le plus puissant partout pour la qualité » → mauvaise réponse ; le modèle le moins cher qui atteint le niveau de qualité, avec routage.
- Coût par inférence sans tenir compte des échecs → flatteur ; la métrique de tête est le **coût par résultat réussi**.
- Kubernetes : multiplier les petits clusters multiplie les **frais de control plane** et l'idle.
- Le coût de l'observabilité est un coût **partagé** à allouer par proxy (Go ingérés), pas un forfait invisible.

## Lab guidé

**Durée : 60–90 min · Coût : < 0,50 € si on supprime tout à la fin** (VM B1s, disque 4 Go, IP Standard et compte de stockage pendant ~1 h). Environnement : Azure Cloud Shell (Bash). Leçon vendor-neutral : **mesurer → détecter → corriger → prévenir → prioriser**.

### Partie 0 — Préparation (5 min)
```bash
RG=rg-fce-lab; LOC=francecentral
az group create -n $RG -l $LOC --tags Owner=moi Env=lab
az extension add --name resource-graph --upgrade
```

### Partie 1 — Identifier un candidat au rightsizing (15 min)
Avec un abonnement actif depuis plus de 7 jours :
```bash
az advisor recommendation list --category Cost -o table
VM_ID=$(az vm list --query "[0].id" -o tsv)   # une VM existante
az monitor metrics list --resource $VM_ID --metric "Percentage CPU" \
  --aggregation Average Maximum --interval PT1H --offset 7d -o table
```
Sinon, utiliser ce tableau (30 jours de lookback, prix **fictifs**) :

| VM | Taille (vCPU / Go) | €/h | CPU moy | CPU p95 | Mém p99 | Réseau | Profil |
|---|---|---|---|---|---|---|---|
| vm-api-01 | D8s_v5 (8 / 32) | 0,40 | 7 % | 18 % | 25 % | faible | user-facing |
| vm-etl-02 | E16s_v5 (16 / 128) | 1,05 | 30 % | 92 % | 55 % | moyen | batch nocturne 2 h–5 h |
| vm-bi-03 | D8s_v5 (8 / 32) | 0,40 | 4 % | 10 % | 70 % | faible | interne |
| vm-test-04 | D4s_v5 (4 / 16) | 0,20 | 1 % | 2 % | 10 % | ~0 | test |

Prix de référence fictifs : D4s_v5 0,20 €/h · E4s_v5 (4 / 32) 0,26 €/h. Décider pour chaque VM avec les cibles Advisor (§3).

<details><summary>Solution</summary>

- **vm-api-01** → D4s_v5 : CPU p95 18 % × 2 = 36 % (≤ 40 %) ; mémoire 8 Go sur 16 = 50 % (≤ 60 %). Gain (0,40 − 0,20) × 730 = **146 €/mois**.
- **vm-etl-02** → **pas de rightsizing** : la moyenne (30 %) cache un p95 à 92 %. Le bon levier est le **scheduling** (ne tourner que pendant la fenêtre batch), le **spot** si le job est relançable, ou un compute de type job qui s'éteint seul.
- **vm-bi-03** → **changement de famille** E4s_v5 : CPU p95 10 % × 2 = 20 %, mémoire inchangée (32 Go, 70 % ≤ 80 % non user-facing). Une D4s_v5 (16 Go) saturerait la mémoire (140 %). Gain (0,40 − 0,26) × 730 = **102,20 €/mois**.
- **vm-test-04** → **arrêt / suppression** après accord du propriétaire (critères shutdown : CPU < 3 %, réseau ~0). Gain 0,20 × 730 = **146 €/mois**.
- Total ≈ **394 €/mois**, à recalculer au **coût effectif** si des réservations existent.
</details>

### Partie 2 — Créer puis détecter des orphelins avec Azure Resource Graph (20 min)
```bash
az disk create -g $RG -n disk-orphan --size-gb 4 --sku Standard_LRS
az network public-ip create -g $RG -n pip-orphan --sku Standard
az snapshot create -g $RG -n snap-old --source disk-orphan
```
Attendre 1–2 min (indexation Resource Graph), puis lancer les requêtes avec `az graph query -q "<requête>" -o table` ou dans le portail (*Resource Graph Explorer*).

```kusto
// 1. Disques managés non attachés
Resources
| where type =~ 'microsoft.compute/disks'
| where properties.diskState =~ 'Unattached'
| project name, resourceGroup, location, sku = tostring(sku.name),
          sizeGb = toint(properties.diskSizeGB), owner = tostring(tags.Owner),
          created = todatetime(properties.timeCreated)
```

```kusto
// 2. IP publiques non associées (ni NIC/LB, ni NAT Gateway)
Resources
| where type =~ 'microsoft.network/publicipaddresses'
| where isempty(tostring(properties.ipConfiguration))
    and isempty(tostring(properties.natGateway))
| project name, resourceGroup, location, sku = tostring(sku.name),
          ip = tostring(properties.ipAddress)
```

```kusto
// 3. Snapshots plus vieux que la rétention (90 j ; en lab, remplacer par ago(5m))
Resources
| where type =~ 'microsoft.compute/snapshots'
| extend created = todatetime(properties.timeCreated)
| where created < ago(90d)
| project name, resourceGroup, created, sizeGb = toint(properties.diskSizeGB),
          incremental = tobool(properties.incremental)
```

```kusto
// 4. VMs arrêtées mais non désallouées (compute toujours facturé)
Resources
| where type =~ 'microsoft.compute/virtualmachines'
| extend power = tostring(properties.extended.instanceView.powerState.code)
| where power =~ 'PowerState/stopped'
| project name, resourceGroup, power
```

À retenir : en production, ces requêtes alimentent un **rapport hebdomadaire par tag Owner**, puis une remédiation automatisée après un délai (fiche 05).

### Partie 3 — Auto-shutdown et désallocation (15 min)
```bash
az vm create -g $RG -n vm-lab --image Ubuntu2204 --size Standard_B1s \
  --admin-username azureuser --generate-ssh-keys --public-ip-address "" --nsg ""
az vm auto-shutdown -g $RG -n vm-lab --time 1900      # heure en UTC
az vm stop -g $RG -n vm-lab                           # arrêtée, NON désallouée
az vm get-instance-view -g $RG -n vm-lab \
  --query "instanceView.statuses[1].displayStatus" -o tsv   # "VM stopped"
# relancer la requête 4 : la VM apparaît
az vm deallocate -g $RG -n vm-lab
az vm get-instance-view -g $RG -n vm-lab \
  --query "instanceView.statuses[1].displayStatus" -o tsv   # "VM deallocated"
```
L'auto-shutdown **désalloue** la VM. Pour un parc entier : Start/Stop VMs v2 ou une policy qui impose un tag de planning.

### Partie 4 — Lifecycle policy de stockage (10 min)
```bash
SA=stfcelab$RANDOM
az storage account create -g $RG -n $SA -l $LOC --sku Standard_LRS --kind StorageV2
az storage container create --account-name $SA -n logs --auth-mode login
cat > policy.json <<'EOF'
{
  "rules": [
    {
      "enabled": true,
      "name": "logs-tiering",
      "type": "Lifecycle",
      "definition": {
        "filters": { "blobTypes": ["blockBlob"], "prefixMatch": ["logs/"] },
        "actions": {
          "baseBlob": {
            "tierToCool":    { "daysAfterModificationGreaterThan": 30 },
            "tierToCold":    { "daysAfterModificationGreaterThan": 90 },
            "tierToArchive": { "daysAfterModificationGreaterThan": 180 },
            "delete":        { "daysAfterModificationGreaterThan": 2555 }
          },
          "snapshot": { "delete": { "daysAfterCreationGreaterThan": 90 } }
        }
      }
    }
  ]
}
EOF
az storage account management-policy create -g $RG --account-name $SA --policy @policy.json
az storage account management-policy show -g $RG --account-name $SA -o jsonc
```
- `prefixMatch` commence par le **nom du conteneur** (`logs/`).
- 2 555 jours ≈ 7 ans de rétention légale.
- La policy s'exécute environ une fois par jour : rien ne bouge pendant le lab.
- Les frais de suppression anticipée sont respectés (30 → 90 → 180 jours).
- Le compte est en LRS, ce qui permet l'Archive.

### Partie 5 — Exercice papier : prioriser 10 opportunités (20 min)
Coût de main-d'œuvre : 600 €/jour. Facteur de risque : faible 1 · moyen 0,7 · élevé 0,4. **Score = économie mensuelle × facteur ÷ jours.** Value threshold : payback ≤ 6 mois.

| # | Opportunité | Calcul de l'économie | Jours | Risque |
|---|---|---|---|---|
| 1 | 12 VMs de dev à 0,20 €/h, 24/7 → heures ouvrées 12 h × 5 j | ? | 2 | faible |
| 2 | 40 disques non attachés (600 €/mois), garder des snapshots (60 €/mois) | ? | 1 | faible |
| 3 | VM SQL prod 1 200 €/mois, p95 CPU 15 %, mémoire p99 35 % → demi-taille | ? | 3 | moyen |
| 4 | 100 To de logs en hot à 0,020 €/Go ; 80 % lus < 1×/an → cold à 0,004 €/Go | ? | 1 | faible |
| 5 | AKS 20 nœuds à 0,40 €/h, requests 3× l'usage → 12 nœuds après rightsizing | ? | 10 | moyen |
| 6 | Batch ETL 2 000 €/mois on-demand → spot à −70 % | ? | 8 | moyen |
| 7 | Ré-architecture d'un monolithe en serverless : −900 €/mois | 900 | 40 | élevé |
| 8 | 25 IP publiques libres à 3,60 €/mois | ? | 0,5 | faible |
| 9 | Egress : 50 To/mois cross-région à 0,02 €/Go → co-localiser | ? | 5 | moyen |
| 10 | Réécrire un job Python : −20 €/mois | 20 | 3 | faible |

<details><summary>Solution</summary>

| # | Économie €/mois | Score | Payback | Décision |
|---|---|---|---|---|
| 4 | 80 000 Go × 0,016 = **1 280** | 1 280 | 0,5 mois | Quick win n° 1 (vérifier les coûts de lecture) |
| 1 | 12 × 0,20 × 730 = 1 752 ; × (1 − 60/168) = **1 126** | 563 | 1,1 mois | Quick win |
| 2 | 600 − 60 = **540** | 540 | 1,1 mois | Quick win, après notification |
| 8 | 25 × 3,60 = **90** | 180 | 3,3 mois | Fill-in : automatiser |
| 5 | 8 × 0,40 × 730 = **2 336** | 163,5 | 2,6 mois | Big bet rentable : planifier |
| 3 | 1 200 − 600 = **600** | 140 | 3 mois | Faire, mais vérifier la réservation (double comptabilisation) |
| 9 | 50 000 Go × 0,02 = **1 000** | 140 | 3 mois | Faire (migration de données) |
| 6 | 2 000 × 0,70 = **1 400** | 122,5 | 3,4 mois | Faire après checkpointing ; compté en rate ou usage |
| 7 | **900** | 9 | 24 000 ÷ 900 ≈ 26,7 mois | Hors seuil : ne pas lancer pour le coût seul (sauf autre valeur) |
| 10 | **20** | 6,7 | 1 800 ÷ 20 = 90 mois | Money pit : ne pas faire |

- Quick wins (4, 1, 2, 8) : **3 036 €/mois** pour 4,5 jours.
- Total retenu (tout sauf 7 et 10) : 1 126 + 540 + 600 + 1 280 + 2 336 + 1 400 + 90 + 1 000 = **8 372 €/mois** (≈ 100 k€/an).
- Reporter en **savings** (baisse de facture vs baseline) ; recalculer au coût effectif si des engagements couvrent les ressources 3, 5 et 6.
</details>

### Partie 6 — Nettoyage (5 min)
```bash
az group delete -n $RG --yes --no-wait
# vérifier ensuite qu'aucun orphelin ne reste (requêtes 1 à 3), puis Cost Management le lendemain
```

## Questions d'entraînement

**Q1.** *(The Iron Triangle)* A product team must launch a highly available feature in two weeks for a major marketing event. Which trade-off is the most appropriate from a FinOps perspective?
A. Delay the launch until the architecture is fully cost-optimized
B. Accept a temporarily higher cost to secure speed and quality, document the decision, and schedule an optimization review after the event
C. Run the feature on spot capacity to minimize cost
D. Remove redundancy to stay within the original budget
<details><summary>Réponse</summary>

**B.** Speed et quality sont prioritaires, donc le coût est le coin sacrifié. Le principe FinOps demande un arbitrage **conscient** et documenté, puis revu.
A : sacrifie la vitesse alors que la date est fixe. C : le spot peut être récupéré, ce qui est incompatible avec la haute disponibilité. D : sacrifie la qualité exigée.
</details>

**Q2.** *(Optimizations)* Which dataset is the most appropriate basis for rightsizing a production VM?
A. Average CPU over the last 7 days
B. The single highest CPU spike ever recorded
C. p95 CPU and p95/p99 memory over a lookback window that covers a full business cycle, including month-end
D. CPU only, because memory cannot be measured in the cloud
<details><summary>Réponse</summary>

**C.** On dimensionne sur les percentiles hauts, mémoire comprise, sur un cycle métier complet.
A : la moyenne cache les pics, et 7 jours ratent la fin de mois. B : un pic isolé conduit au surdimensionnement. D : la mémoire se mesure, en général avec un agent dans l'OS invité.
</details>

**Q3.** *(Optimizations — calcul)* 20 development VMs cost $0.25/hour each and run 24/7 (730 hours/month). They will be scheduled to run 10 hours/day on weekdays only (about 217 hours/month). What is the approximate monthly saving?
A. $1,085
B. $1,825
C. $2,565
D. $3,650
<details><summary>Réponse</summary>

**C.** Avant : 20 × 0,25 × 730 = 3 650 $. Après : 20 × 0,25 × 217 = 1 085 $. Économie = **2 565 $** (≈ 70 %).
A : c'est le nouveau coût, pas l'économie. B : simple hypothèse de 50 %. D : c'est le coût initial.
</details>

**Q4.** *(Optimizations)* A Kubernetes cluster shows nodes at 30 % actual CPU utilization, yet new pods stay pending and the cluster autoscaler keeps adding nodes. What should the engineering team do first?
A. Buy commitments for all current nodes
B. Rightsize pod resource requests based on observed usage so the scheduler can bin-pack, letting the autoscaler remove nodes
C. Raise all pod limits to avoid throttling
D. Add a larger node pool
<details><summary>Réponse</summary>

**B.** Le scheduler place les pods selon leurs **requests**. Des requests gonflées rendent les nœuds « pleins » sur le papier. Les ajuster permet le bin packing et la réduction du nombre de nœuds.
A : engager une capacité surdimensionnée verrouille le gaspillage. C : les limits ne changent pas le placement. D : ajoute encore de la capacité inutilisée.
</details>

**Q5.** *(Optimizations)* An internal API runs on a pay-per-invocation serverless platform. Traffic is now constant, 24/7, with high and predictable utilization, and the monthly bill keeps growing. Which option is most likely to lower cost without hurting the service?
A. Keep serverless and enable a CDN
B. Move to provisioned containers or VMs sized to the steady load, then consider a commitment for the baseline
C. Move to spot instances
D. Switch to the archive storage tier
<details><summary>Réponse</summary>

**B.** À utilisation forte et constante, le provisionné bien dimensionné, puis engagé sur la base stable, coûte en général moins cher que le paiement à l'invocation.
A : un CDN aide la diffusion de contenu, pas le coût d'exécution d'une API interne. C : une API permanente ne tolère pas les interruptions. D : sans rapport avec le compute.
</details>

**Q6.** *(Optimizations)* Audit records must be kept for 7 years, are almost never read, and auditors accept a 48-hour retrieval delay. What is the most cost-effective approach?
A. Keep them in the hot tier with compression
B. A lifecycle policy that moves them to an archive tier after the minimum durations, with deletion at the end of retention
C. Move them to the cool tier permanently
D. Delete them after 1 year to save cost
<details><summary>Réponse</summary>

**B.** Accès quasi nul et délai de récupération tolérant : c'est le profil de l'archive, automatisé par une lifecycle policy (avec suppression à 7 ans).
A : le hot a le stockage le plus cher. C : le cool reste bien plus cher que l'archive pour 7 ans de rétention. D : viole l'obligation de conservation.
</details>

**Q7.** *(Optimizations)* A Spark cluster in Region A reads 40 TB per month from object storage in Region B, and data transfer charges are significant. What is the best fix?
A. Put a CDN in front of the storage account
B. Co-locate compute and data in the same region, or replicate the needed subset once instead of re-reading it
C. Increase the cluster size so jobs finish faster
D. Buy a commitment for the cluster
<details><summary>Réponse</summary>

**B.** L'egress inter-région se supprime en rapprochant le calcul de la donnée, ou en répliquant une fois le sous-ensemble utile.
A : le CDN sert la diffusion vers des utilisateurs, pas des lectures analytiques massives. C : ne change pas le volume transféré. D : réduit le taux du compute, pas les frais de transfert.
</details>

**Q8.** *(Data-Driven Decision Making)* A team rightsized a database from $10,000 to $6,000 per month. Separately, a policy blocked a planned oversized deployment that would have added $3,000 per month. How should the results be reported?
A. $7,000 of savings
B. $4,000 of savings and $3,000 of cost avoidance
C. $3,000 of savings and $4,000 of cost avoidance
D. $0, because the bill did not reach zero
<details><summary>Réponse</summary>

**B.** Le rightsizing fait baisser la facture par rapport à la baseline : ce sont des **savings** (4 000 $). Le déploiement bloqué n'a jamais été facturé : c'est du **cost avoidance** (3 000 $), à reporter séparément.
A : mélange les deux, ce qui gonfle les économies visibles. C : catégories inversées. D : absurde, les économies se mesurent par rapport à une baseline.
</details>

**Q9.** *(Sustainability)* An organization wants to reduce both cloud cost and carbon emissions quickly. Which action should come first?
A. Purchase carbon offsets for all cloud usage
B. Remove idle resources and rightsize over-provisioned workloads
C. Buy 3-year commitments for all workloads
D. Move every workload to the cheapest region
<details><summary>Réponse</summary>

**B.** Le Framework présente l'efficacité d'usage comme le levier principal pour réduire **à la fois** coût et carbone, sans arbitrage.
A : la compensation ne réduit pas les émissions réelles et coûte plus. C : réduit le taux, pas la consommation, et peut freiner la réduction de taille. D : la région la moins chère peut être plus carbonée, avec des contraintes de souveraineté et de latence.
</details>

**Q10.** *(Sustainability)* A nightly ML training job has a flexible 24-hour completion window and no data residency constraints. Which approach is carbon-aware?
A. Run it immediately at submission time, whatever the grid conditions
B. Schedule it when and where grid carbon intensity is lowest (time and region shifting), within the deadline
C. Run it on larger instances so it finishes faster regardless of energy use
D. Duplicate it across three regions for resilience
<details><summary>Réponse</summary>

**B.** Le carbon-aware computing décale les workloads flexibles dans le temps et/ou l'espace vers une électricité moins carbonée.
A : ignore l'intensité carbone. C : plus rapide n'est pas forcément moins d'énergie, et ce n'est pas carbon-aware. D : triple la consommation.
</details>

**Q11.** *(Sustainability — calcul)* A resource currently emits 500 kgCO2e per month. After rightsizing, the optimized resource would emit 350 kgCO2e per month. Using the FinOps Framework KPIs, what are Carbon Waste and Carbon Efficiency?
A. Carbon Waste 150 kgCO2e; Carbon Efficiency 0.70
B. Carbon Waste 350 kgCO2e; Carbon Efficiency 0.30
C. Carbon Waste 150 kgCO2e; Carbon Efficiency 1.43
D. Carbon Waste 0.30; Carbon Efficiency 150 kgCO2e
<details><summary>Réponse</summary>

**A.** Carbon Waste = actuel − optimisé = 500 − 350 = **150 kgCO2e**. Carbon Efficiency = optimisé ÷ actuel = 350 ÷ 500 = **0,70**.
B : confond waste et carbone optimisé, et donne l'inverse de l'efficiency (1 − 0,70). C : ratio inversé (500 ÷ 350). D : unités et formules mélangées.
</details>

**Q12.** *(Optimizations)* A database server needs 256 GB of RAM but only 8 cores of CPU. The database engine is licensed per core. Which option best reduces total cost?
A. Choose the general-purpose size with 256 GB, even though it brings 64 vCPUs
B. Choose a memory-optimized size with constrained (reduced) vCPUs, and apply existing licenses via BYOL / Hybrid Benefit if eligible
C. Run the database on spot instances
D. Split the database across eight small VMs with license-included images
<details><summary>Réponse</summary>

**B.** Avec une licence par cœur, les vCPU inutiles coûtent cher. Une taille mémoire avec vCPU contraints garde la RAM et réduit les cœurs à licencier ; le BYOL évite de repayer la licence.
A : on paie la licence de 64 cœurs pour en utiliser 8. C : une base de données stateful ne tolère pas les interruptions. D : multiplie licences et complexité sans réduire les cœurs.
</details>

**Q13.** *(Optimizations — FinOps for AI)* A customer-support assistant calls a large language model through a pay-per-token API. Spend has tripled. Analysis shows most requests are simple FAQ lookups, every call resends the same long system prompt, and the full conversation history is sent each turn. Which TWO actions reduce cost while keeping quality? (Choose two.)
A. Route simple requests to a smaller model that meets the quality bar, keeping the larger model for complex cases
B. Buy a provisioned throughput block sized to the current peak
C. Use prompt caching for the stable system-prompt prefix and trim the conversation history and retrieved context sent with each call
D. Switch every request to the most capable model to reduce the number of retries
E. Remove the per-team API keys to simplify billing
<details><summary>Réponse</summary>

**A et C.** Le paper *AI FinOps Overview* : le bon modèle est le moins cher qui atteint le niveau de qualité (routage) ; le prompt caching pour les préfixes stables et la réduction des tokens envoyés (historique, contexte) baissent le coût sans dégrader la qualité.
B : un débit réservé au pic est payé même vide ; il ne réduit pas le nombre de tokens. D : augmente le coût par token. E : supprime la clé d'allocation (une clé par équipe / application est la pratique recommandée).
</details>

**Q14.** *(Data-Driven Decision Making — FinOps for AI)* An AI document-extraction service ran 10,000 jobs last month for a total cost of $4,000. Only 8,000 jobs produced output that met the quality bar. What is the cost per successful outcome?
A. $0.40
B. $0.50
C. $0.32
D. $0.08
<details><summary>Réponse</summary>

**B.** Coût par résultat réussi = coût total de **tous** les runs ÷ runs qui atteignent le niveau de qualité = 4 000 ÷ 8 000 = **0,50 $**.
A : coût par run lancé (cache le coût des échecs). C : 0,40 × 0,8, formule inversée. D : coût des échecs seuls réparti à tort.
</details>

**Q15.** *(Optimizations — Licensing & SaaS)* A SaaS analytics tool has 500 provisioned seats; 300 users were active in the last 90 days. The contract allows true-ups but not true-downs and renews in four months. What should the engineering and FinOps teams do?
A. Nothing until the renewal date, then decide
B. Compute the Active-to-Provisioned User Ratio (60 %), reclaim and reassign dormant seats now, and complete the optimization with SAM and Procurement before renewal to negotiate on the cleaned-up volume
C. Cancel the contract immediately
D. Buy 100 more seats in advance to get a volume discount
<details><summary>Réponse</summary>

**B.** Active-to-Provisioned = 300 ÷ 500 = 60 % : 200 sièges dormants. Sans true-down en cours de contrat, on récupère et réaffecte maintenant, puis on renégocie au renouvellement après optimisation (critère Run de Licensing & SaaS).
A : revue seulement au renouvellement = Crawl. C : rupture sans analyse de la valeur ni des clauses. D : augmente le shelfware.
</details>

## Auto-test
1. Une VM de test est arrêtée depuis l'OS chaque soir. La facture compute ne baisse pas. Pourquoi ?
<details><summary>Réponse</summary>Elle est *Stopped* mais pas *deallocated* : la capacité reste réservée et facturée. Utiliser l'auto-shutdown ou `az vm deallocate`. Disques et IP restent facturés de toute façon.</details>

2. Quel tier pour des logs bruts lus une fois par an, conservés 3 ans ?
<details><summary>Réponse</summary>Archive (après un passage éventuel en Cool/Cold), via une lifecycle policy avec suppression à 3 ans. Accepter jusqu'à 15 h de réhydratation et le coût de lecture. Le compte doit être en LRS / GRS / RA-GRS (pas ZRS).</details>

3. Une API reçoit 200 requêtes par jour, très irrégulières. Quel modèle ?
<details><summary>Réponse</summary>Serverless / consommation avec scale-to-zero (Functions consumption, Container Apps min 0) : on ne paie que l'exécution, au prix d'un éventuel cold start.</details>

4. Pourquoi rightsizer avant d'acheter une réservation ?
<details><summary>Réponse</summary>Sinon on s'engage 1 ou 3 ans sur une taille trop grande : le gaspillage est verrouillé au tarif réduit, et un rightsizing ultérieur peut laisser l'engagement inutilisé. Mais on n'attend pas la fin de toute l'optimisation : on engage la base stable.</details>

5. Deux options pour réduire un coût d'egress entre un job Databricks en West Europe et un stockage en North Europe ?
<details><summary>Réponse</summary>Co-localiser compute et données dans la même région ; filtrer/agréger avant transfert ou répliquer une fois la donnée utile au lieu de la relire à chaque job.</details>

## Sources
- FinOps Framework, Usage Optimization : https://www.finops.org/framework/capabilities/usage-optimization/
- FinOps Framework, Sustainability : https://www.finops.org/framework/capabilities/sustainability/
- FinOps Principles (trade-offs cost, quality, speed) : https://www.finops.org/framework/principles/
- FinOps Sustainability Working Group : https://www.finops.org/wg/sustainability/
- Fiche FOCP 05 (Architecting & Workload Placement, Licensing & SaaS, Rate) et ses sources finops.org
- Azure Advisor, recommandations VM / VMSS : https://learn.microsoft.com/en-us/azure/advisor/advisor-cost-recommendations
- Azure Blob access tiers : https://learn.microsoft.com/en-us/azure/storage/blobs/access-tiers-overview
- Azure VM metrics (Available Memory Bytes) : https://learn.microsoft.com/en-us/azure/azure-monitor/reference/supported-metrics/microsoft-compute-virtualmachines-metrics
- Azure Carbon optimization : https://learn.microsoft.com/en-us/azure/carbon-optimization/overview
- AKS Node Auto Provisioning : https://learn.microsoft.com/azure/aks/node-auto-provisioning
- AWS Sustainability console (remplace CCFT) : https://aws.amazon.com/about-aws/whats-new/2026/03/aws-launches-sustainability-console
- AWS CCFT, scope 3 : https://aws.amazon.com/about-aws/whats-new/2025/10/aws-customer-carbon-footprint-tool-scope-3-emissions-data
- AWS Graviton (prix-performance, énergie) : https://aws.amazon.com/ec2/graviton/
- AWS Well-Architected, Sustainability Pillar : https://docs.aws.amazon.com/wellarchitected/latest/sustainability-pillar/sustainability-pillar.html
- Google Cloud Carbon Footprint, méthodologie : https://docs.cloud.google.com/carbon-footprint/docs/methodology
- SCI (Green Software Foundation) : https://sci-guide.greensoftware.foundation/ · ISO/IEC 21031:2024 : https://www.iso.org/standard/86612.html
- FinOps Framework, Licensing & SaaS : https://www.finops.org/framework/capabilities/licensing-saas/
- FinOps Foundation, AI FinOps Overview : https://www.finops.org/wg/finops-for-ai-overview/
- FinOps Foundation, Total Cost of AI (TCA) : https://www.finops.org/wg/total-cost-of-ai-tca/
- FinOps Foundation, sujet FinOps for AI : https://www.finops.org/topic/finops-for-ai/
- Amazon EKS pricing (control plane, extended support) : https://aws.amazon.com/eks/pricing/
- GKE pricing (cluster management fee, free tier) : https://cloud.google.com/kubernetes-engine/pricing
- AKS pricing tiers Free / Standard / Premium : https://learn.microsoft.com/azure/aks/free-standard-pricing-tiers
- Azure Monitor Logs table plans : https://learn.microsoft.com/azure/azure-monitor/logs/logs-table-plans
- CloudWatch Logs log classes : https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CloudWatch_Logs_Log_Classes.html

Contenu paraphrasé du FinOps Framework (FinOps Foundation, licence CC BY 4.0).
