# Infrastructure : migrations et réseau — partie du domaine 30–35 %
> AZ-305 · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [Cloud Adoption Framework et stratégies de migration](05-infra-migration-reseau/01-caf.md) — domaines de la fondation CAF, scénarios, rationalisation (Retire/Retain/Replace/Migrate), Rehost/Replatform/Refactor, Well-Architected Framework
- [Azure Migrate (Azure Catalyst)](05-infra-migration-reseau/02-azure-migrate.md) — appliance et découverte, dependency analysis agentless, business case, assessments, migration vers IaaS, App Service ou AVS
- [Migration des bases de données](05-infra-migration-reseau/03-bases.md) — choix de la cible, online/offline, MI link, DMS, LRS, réplication transactionnelle, objets à scripter, PostgreSQL
- [Migration des données non structurées](05-infra-migration-reseau/04-fichiers.md) — Storage Mover, AzCopy, Data Box, File Sync, calcul du temps de transfert
- [Connectivité : Internet, on-premises et performance](05-infra-migration-reseau/05-connectivite.md) — NAT Gateway, VPN Gateway, ExpressRoute, Virtual WAN, topologies, DNS hybride, performance réseau
- [Sécurité réseau](05-infra-migration-reseau/06-securite.md) — NSG/ASG, Azure Firewall Basic/Standard/Premium, WAF, private endpoint vs service endpoint, Network Security Perimeter, DDoS
- [Load balancing](05-infra-migration-reseau/07-load-balancing.md) — Front Door, Application Gateway, Load Balancer (Global, Gateway), Traffic Manager, arbre de décision et combinaisons

## Ce qu'il faut maîtriser

> Guide d'étude vérifié le 20/12/2026 : compétences **au 17 avril 2026**, inchangées. « Design migrations » = 5 objectifs (CAF, évaluation, IaaS/PaaS, bases, données non structurées). « Design network solutions » = 5 objectifs (Internet, on-prem, performance, sécurité, load balancing).

### Cloud Adoption Framework (CAF) — structure 2026
Le CAF a été réorganisé : il n'y a plus de méthodologie « Adopt ». Il se compose désormais de :
- une **fondation** commune (6 domaines) : **Strategy** → **Planning** → **Architecture (Ready)** (= **Azure landing zone**), et en continu **Governance**, **Security**, **Management** ;
- des **scénarios** bâtis sur cette fondation : **Migration**, **Modernization**, Cloud-native, AI, Agents, Azure VMware Solution, Sovereignty, Unified data platform.

L'examen (compétences d'avril 2026) peut encore employer les anciens termes (Adopt → Migrate / Innovate). Retiens la correspondance : *Adopt-Migrate* = scénario **Migration**, *Adopt-Innovate* = scénarios **Modernization / Cloud-native**.

| Activité citée dans la question | Domaine CAF |
|---|---|
| Motivations, résultats métier attendus, justification financière | **Strategy** |
| Inventaire du parc, rationalisation (les « R »), plan de compétences, vagues | **Planning** |
| Landing zone : management groups, réseau hub, identité, policies de base | **Architecture (Ready)** |
| Policies, contrôle des coûts, conformité, tags | **Governance** |
| Zero Trust, Defender for Cloud, protection des données | **Security** |
| Monitoring, sauvegarde, patching, opérations au quotidien | **Management** |
| Découverte, évaluation, réplication, cutover des charges | Scénario **Migration** |
| Passer d'IaaS à PaaS, réécrire, microservices | Scénario **Modernization** |

**Rationalisation puis stratégie** (page CAF « Migration strategies ») :
1. *Disposition* de chaque charge : **Retire** (décommissionner), **Retain** (garder on-prem, gérer avec **Azure Arc**), **Replace** (SaaS), ou **Migrate**.
2. Pour les charges à migrer, 5 stratégies, de la moins à la plus transformante :

| Stratégie | Ce qui change | Quand la choisir | Exemple de cible |
|---|---|---|---|
| **Rehost** | Seulement l'hébergement | Charge stable, échéance serrée, équipe peu expérimentée sur Azure | VMs Azure via Azure Migrate |
| **Replatform** | La plateforme, petits changements de code | Réduire patching et infra sans réécrire | SQL Managed Instance, App Service |
| **Refactor** | Le code, **même architecture** | Dette technique, coûts de maintenance élevés | Code optimisé cloud, SDK Azure |
| **Rearchitect** | Architecture **et** code | Le design actuel bloque l'échelle ou la livraison | AKS, Container Apps, Cosmos DB |
| **Rebuild** | Toute la solution | Système obsolète, modernisation impossible | PaaS / serverless / IA |

Réflexes : « le plus rapide, sans toucher au code » → **Rehost** ; « réduire l'administration avec un minimum de changement » → **Replatform** ; « obligation réglementaire de rester on-prem » → **Retain** + Azure Arc.

**Well-Architected Framework (WAF)** : le profil d'audience de l'examen demande des designs alignés sur le **WAF** (la charge de travail) **et** le **CAF** (l'adoption à l'échelle de l'organisation).

| Pilier | Préoccupation | Principe clé |
|---|---|---|
| **Reliability** | Résilience, disponibilité, reprise | Concevoir selon les exigences métier, la résilience et la reprise, en restant simple |
| **Security** | Protection des données, détection des menaces | Confidentialité, intégrité, disponibilité (Zero Trust) |
| **Cost Optimization** | Modélisation des coûts, budgets, gaspillage | Optimiser l'usage et le tarif (réservations, savings plan, AHB) |
| **Operational Excellence** | Observabilité, DevOps | Standards, monitoring complet, déploiements sûrs (IaC) |
| **Performance Efficiency** | Scalabilité, tests de charge | Scale horizontal, tester tôt et souvent, surveiller la santé |

- Chaque pilier a ses **tradeoffs** (ex. plus de fiabilité = plus de coût) : la question d'examen tranche avec la contrainte prioritaire.
- Outils : **Azure Well-Architected Review** (auto-évaluation), **Azure Advisor** (recommandations classées par pilier, **Advisor score**), **service guides** WAF par service, architectures de référence de l'Architecture Center.

### Évaluer serveurs, données et applications : Azure Migrate
> **Azure Migrate a été renommé Azure Catalyst en novembre 2026** (mêmes fonctions, projets existants inchangés). L'examen d'avril 2026 dit « Azure Migrate » : garde ce nom en tête.

- **Discovery** : **appliance** légère **sans agent** (VMware, Hyper-V, physiques/autres clouds) qui envoie en continu configuration + performances ; alternatives : **import CSV / RVTools**, **Collector** pour les réseaux isolés, découverte via **Azure Arc** pour les serveurs déjà Arc-enabled.
- **Business case** : TCO on-prem vs Azure, flux de trésorerie, économies (Azure Hybrid Benefit, ESU, savings plan).
- **Assessments** : préparation, **dimensionnement** (basé sur l'usage réel ou « as on-premises ») et coût pour **Azure VM**, **Azure SQL** (SQL Database, Managed Instance, SQL Server on VM), **web apps** (App Service, AKS), **Azure VMware Solution**.
- **Dependency analysis** : **agentless** (via l'appliance, VMware/Hyper-V/physique) ou **agent-based** → regrouper les serveurs qui doivent migrer **dans la même vague**.
- **SQL Server activé par Azure Arc** : évaluation de migration et recommandation de SKU directement dans le portail.
- **Data Migration Assistant (DMA)** est **retiré depuis le 16 juillet 2025** → évaluation via Azure Migrate ou Azure Arc.

### Migrer vers IaaS ou PaaS

| Source | Outil / cible | Mécanisme |
|---|---|---|
| VMs **VMware** | Azure Migrate — Migration and modernization | **Agentless** (même appliance que la découverte) ou agent-based |
| VMs **Hyper-V** | Azure Migrate | Agents *provider* sur l'hôte Hyper-V |
| **Physiques**, autres clouds (AWS, GCP) | Azure Migrate | **Agent-based** + replication appliance |
| VMware à garder tel quel (vCenter, pas de re-IP, sortie rapide d'un datacenter) | **Azure VMware Solution** | HCX |
| Apps web **ASP.NET/IIS** à grande échelle | Azure Migrate → **App Service** | Découverte agentless + migration en masse |
| Une app web isolée | **App Service Migration Assistant** (ou ses scripts PowerShell) | Outil standalone |
| App .NET très dépendante de Windows (registre, GAC) | **Managed Instance on Azure App Service** ou conteneurs Windows | Assessment puis déploiement |
| Apps conteneurisables | AKS / Container Apps | Assessment AKS |

### Migration des bases de données

**Online vs offline**
- **Offline** : écritures arrêtées pendant toute la copie → downtime = durée de la migration.
- **Online** (« minimal downtime ») : copie initiale + **synchronisation continue**, puis **cutover** court.

Outils en décembre 2026 :
- **Azure Database Migration Service (DMS)** : portail, PowerShell, CLI. **DMS (classic)** pour SQL Server est retiré (**15 mars 2026**).
- **Azure Data Studio** et son extension Azure SQL Migration sont **retirés (28 février 2026)**. Remplaçants : **SQL Server migration in Azure Arc** (évaluation + migration vers MI), **DMS portail**, **composant de migration de SSMS** (vers SQL VM), PowerShell/CLI.

| Source → cible | Méthode recommandée | Mode | À retenir |
|---|---|---|---|
| SQL Server → **SQL Managed Instance** | **Managed Instance link** (distributed AG) | **Online**, le plus faible downtime | SQL 2016 SP3+ ; **retour arrière (failback) seulement avec SQL 2022/2025** ; seule méthode vraiment online vers **Business Critical** ; exige VPN/ExpressRoute |
| SQL Server → SQL MI | **Log Replay Service (LRS)** | Online (sauvegardes sur Blob) | Basé sur les sauvegardes ; mode autocomplete ou continu |
| SQL Server → SQL MI | **DMS** (portail / Arc) | Online ou offline | Sauvegardes sur partage SMB (via self-hosted IR) ou Blob |
| SQL Server → SQL MI | **Backup / RESTORE FROM URL** natif | Offline | Simple, downtime = backup + upload + restore |
| SQL Server → **SQL Server on Azure VM** | DMS, backup/restore, Always On AG, ou Azure Migrate (rehost de la VM) | Online ou offline | Contrôle total de l'OS |
| SQL Server → **Azure SQL Database** | **DMS** (schéma + données) | **Offline uniquement** | Online : **réplication transactionnelle** ou **Striim** (partenaire cité par Microsoft) |
| PostgreSQL → Azure Database for PostgreSQL | **Migration service** de Flexible Server | Online ou offline | — |
| MySQL, Oracle, MongoDB… | Outils natifs / partenaires (à vérifier par couple source/cible) | — | Peu probable à l'examen |

Objets d'instance : **logins, SQL Agent jobs, opérateurs, triggers serveur** ne sont **pas** migrés avec la base (ni par DMS, ni par MI link) → les scripter et les recréer. **SQL Agent existe sur MI et SQL VM, pas sur SQL Database** (→ elastic jobs).

Choisir la cible : « fonctions d'instance » (SQL Agent, cross-database queries, CLR, Service Broker, linked servers) + minimum d'admin → **MI** ; accès OS ou fonctions non supportées en PaaS → **SQL VM** ; nouvelle app ou base seule sans dépendances d'instance → **SQL Database**.

### Migration de données non structurées

| Besoin | Outil |
|---|---|
| Migration managée de partages **SMB/NFS** (> 1 To, millions de fichiers), one-shot ou synchro continue, aussi S3 → Blob | **Azure Storage Mover** |
| Copie scriptée, ponctuelle ou incrémentale, petit à moyen volume (souvent < 1 To par job), service à service dans Azure | **AzCopy** |
| Garder un serveur de fichiers Windows on-prem comme **cache**, cloud tiering, synchro multi-sites | **Azure File Sync** |
| Ingestion continue vers Blob avec cache local (appliance virtuelle) | **Azure Data Box Gateway** |
| Dizaines/centaines de To, **bande passante insuffisante** pour le délai → transfert **hors ligne** | **Azure Data Box** (puis delta par Storage Mover / AzCopy / File Sync) |
| Copie intégrée à un pipeline de données planifié | **Data Factory** |
| Copie ponctuelle avec interface graphique | Azure Storage Explorer |

**Famille Data Box (décembre 2026)**

| Appareil | Capacité utile | Remarques |
|---|---|---|
| **Data Box Disk** | 8 To/disque (~7 utiles), **jusqu'à 5 disques = ~35 To/commande** | USB/SATA, **import uniquement** |
| **Data Box (next-gen)** | **120 To** ou **525 To** | Interfaces jusqu'à 100 GbE, import et export ; usage typique > 40 To |
| Data Box 80 To (ancienne génération) | 80 To | Remplacée progressivement par la next-gen |
| **Data Box Heavy** | — | **Retirée**, plus commandable |

**Calcul de temps de transfert** : `temps (s) = volume (bits) ÷ débit utile (bit/s)`, avec 1 To = 8 × 10¹² bits.
- Raccourci : **1 To ≈ 22 h à 100 Mbit/s** (≈ 1 jour) ; **1 To ≈ 2,2 h à 1 Gbit/s**.
- Appliquer un **taux d'utilisation** réaliste (souvent 70–80 %, le lien sert aussi à la production).
- Exemple : 50 To sur 300 Mbit/s utilisés à 80 % → 50 × 8×10¹² ÷ (240×10⁶) ≈ 1,67×10⁶ s ≈ **19 jours**. Délai imposé : 10 jours → **Data Box 120 To** puis synchro du delta par le réseau.

### Connectivité Internet

| Besoin | Service |
|---|---|
| Sortie Internet sortante stable et scalable (SNAT), IP statiques, pour un sous-réseau privé | **NAT Gateway** (méthode recommandée par Microsoft) |
| Sortie filtrée par FQDN/catégories, journalisée, centralisée | **Azure Firewall** + UDR 0.0.0.0/0 |
| Entrée HTTP(S) globale, WAF, CDN, accélération | **Front Door** |
| Entrée HTTP(S) régionale avec WAF | **Application Gateway** (WAF v2) |
| Entrée TCP/UDP régionale | **Load Balancer Standard** public |
| RDP/SSH sans IP publique sur les VMs | **Azure Bastion** |

- **IP publiques Basic** et **Load Balancer Basic** : retirés le **30 septembre 2025** → SKU **Standard** (sécurisé par défaut, zone-redundant).
- **Default outbound access** : pour les versions d'API publiées **après le 31 mars 2026**, les **nouveaux VNets** ont des **sous-réseaux privés par défaut** (`defaultOutboundAccess = false`) ; les VNets existants ne changent pas. Prévoir une sortie explicite : **NAT Gateway** (recommandé), LB Standard avec outbound rules, IP publique Standard sur la NIC, ou Firewall/NVA via UDR. Sans elle : pas de Windows Update ni d'activation Windows.

### Connectivité on-premises

| Critère | **VPN Gateway S2S** | **ExpressRoute** | **Virtual WAN** |
|---|---|---|---|
| Chemin | Internet public, tunnel **IPsec/IKE chiffré** | **Circuit privé** via un fournisseur (ou Direct), pas d'Internet | Hub **managé par Microsoft** regroupant VPN, ER, P2S, transit |
| Débit | Jusqu'à **10 Gbit/s agrégés** (VpnGw5AZ), variable | Circuits **50 Mbit/s → 10 Gbit/s** ; **Direct 10/100/400 Gbit/s** | Selon les gateways du hub (scale units) |
| Latence | Variable (Internet) | **Prévisible**, faible | Celle des liens sous-jacents |
| SLA | Sur la gateway seulement (pas le chemin Internet) | Sur le circuit (valeur selon resiliency standard / Metro / multi-site, à vérifier) | Sur le hub |
| Chiffrement | Natif | **Pas par défaut** → **MACsec** (Direct) ou **IPsec sur ER** | IPsec sur ER possible |
| Coût / délai | Faible / heures | Élevé / semaines (fournisseur) | Variable, simplifie le grand nombre de sites |
| Cas typique | Peu de trafic, budget serré, secours d'ER | Charges critiques, gros volumes, conformité « pas d'Internet » | Beaucoup de branches, SD-WAN, transit any-to-any, multi-régions |

**VPN Gateway**
- SKUs recommandés : **VpnGw1AZ à VpnGw5AZ** (zone-redundant) ; les SKUs non-AZ sont en cours de migration vers les AZ. **Basic** = dev/test (100 Mbit/s, pas de BGP, pas d'active-active, pas de coexistence ER).
- **Active-active** (2 instances, 2 tunnels) + deux équipements on-prem → pas de point unique de défaillance.
- Plus de **100 tunnels S2S** → **Virtual WAN**.
- **Point-to-Site** : utilisateurs individuels (OpenVPN/IKEv2, authentification **Entra ID**, certificats ou RADIUS).

**ExpressRoute — options à reconnaître**
- **Private peering** (VNets) vs **Microsoft peering** (Microsoft 365, services PaaS publics).
- **Resiliency** : *standard* (1 circuit, 1 peering location — non recommandé en production), **Metro** (*high resiliency* : 1 circuit réparti sur **2 peering locations de la même ville**, même prix), *maximum* (**2 circuits dans 2 peering locations**).
- **VPN S2S de secours** (coexistence) → résilience à moindre coût ; **déconseillé** pour les charges critiques, sensibles à la latence ou au débit → ER multi-site.
- **Global Reach** → relier **deux sites on-prem** entre eux via le backbone Microsoft.
- **FastPath** → le trafic **contourne la gateway ER** vers les VMs ; exige **Ultra Performance / ErGw3AZ / ErGwScale ≥ 10 unités** ; peering vers spokes, UDR et private endpoints via FastPath = **Direct seulement**.
- **ExpressRoute Direct** → ports dédiés 10/100/400 Gbit/s, isolation physique, **MACsec**.
- **Premium add-on** → accès aux régions **hors de la zone géopolitique**, plus de routes (4 000 → 10 000) et de liens VNet.
- **Local SKU** → transfert de données inclus vers la ou les régions proches de la peering location.
- Gateways ER : **ErGw1AZ/2AZ/3AZ** ou **ErGwScale**, déployées **zone-redundant**.

**Topologies**
- **VNet peering** : faible latence, **non transitif**.
- **Hub-and-spoke** classique : gateway + Firewall/NVA dans le hub, **gateway transit** pour les spokes, UDR. Contrôle fin, plus d'admin.
- **Virtual WAN** : **Basic** = **VPN S2S uniquement** ; **Standard** = ER, P2S, transit VNet-to-VNet et inter-hubs, **Azure Firewall** (secured hub), NVA. On peut passer de Basic à Standard, **pas l'inverse**.
- **Azure Virtual Network Manager** : connectivité (hub-spoke, mesh) et **security admin rules** imposées sur de nombreux VNets, aussi pour rattacher des VNets à un hub vWAN.
- DNS hybride → **Azure DNS Private Resolver** + **Private DNS zones**.

**DNS des private endpoints (piège fréquent)**
- Le FQDN public du service (ex. `monserveur.database.windows.net`) doit résoudre l'IP privée via une **Private DNS zone `privatelink.*`** (ex. `privatelink.database.windows.net`, `privatelink.blob.core.windows.net`) avec un enregistrement A.
- Hub-and-spoke : **une seule zone par nom**, créée **une fois dans le hub** (abonnement Connectivity) et **liée à tous les VNets** (hub et spokes) qui ont des clients ; le **private DNS zone group** du private endpoint crée/supprime les enregistrements automatiquement (dans les landing zones, souvent une Policy DINE).
- **On-prem** : forwarder conditionnel on-prem vers l'**inbound endpoint** du **DNS Private Resolver** (ou un forwarder DNS / Azure Firewall DNS proxy) dans un VNet lié à la zone, qui interroge **168.63.129.16**. Le forwarder conditionnel vise la **zone publique** (`database.windows.net`), **pas** `privatelink.database.windows.net`.
- Ne pas créer plusieurs zones du même nom par VNet (fusion manuelle des enregistrements) ; une zone par type de service.

### Performance réseau

| Besoin | Solution |
|---|---|
| Latence et jitter réduits, plus de débit sur une VM | **Accelerated networking** (SR-IOV) |
| Latence minimale entre VMs d'une même charge | **Proximity placement group** (colocalisation physique) |
| Utilisateurs mondiaux, contenu statique et dynamique | **Front Door** (CDN, split TCP, anycast, cache en edge) |
| Diriger vers la région la plus proche, tout protocole | **Traffic Manager** routage **Performance** (DNS) ou **cross-region Load Balancer** (anycast L4) |
| Débit on-prem élevé et constant | **ExpressRoute** (+ **FastPath**, Direct) |
| Diagnostiquer latence et pertes | **Network Watcher** / Connection Monitor |

### Sécurité réseau

| Menace / exigence | Service |
|---|---|
| Filtrage L3/L4 allow/deny sur sous-réseau ou NIC | **NSG** (+ **ASG** pour grouper les VMs par rôle) |
| Pare-feu central stateful, FQDN tous ports, **web categories**, threat intelligence, DNS proxy | **Azure Firewall Standard** (≤ 30 Gbit/s) |
| Inspection **TLS sortante**, **IDPS**, filtrage **URL complet** (chemin) | **Azure Firewall Premium** (≤ 100 Gbit/s) |
| Petit environnement, ≤ 250 Mbit/s, threat intelligence en mode *alerte* seulement | **Azure Firewall Basic** |
| Politique commune à plusieurs firewalls, secured virtual hubs | **Azure Firewall Manager** (Firewall Policy) |
| Attaques web OWASP (SQLi, XSS), bots, couche 7 | **WAF** sur **Front Door** (global) ou **Application Gateway** (régional) |
| DDoS volumétrique sur tout un VNet, **DDoS Rapid Response**, **protection des coûts**, remise WAF | **DDoS Network Protection** (prix par 100 IP) |
| DDoS sur quelques IP publiques, coût réduit | **DDoS IP Protection** (prix par IP, pas de Rapid Response ni de cost protection) |
| Accès PaaS par **IP privée**, joignable depuis on-prem, accès public désactivé | **Private endpoint** + Private DNS zone |
| Restreindre un PaaS à des sous-réseaux, sans IP privée, gratuit | **Service endpoint** (+ firewall du service) |
| Exposer **son propre** service (derrière un LB Standard) à d'autres VNets/clients en privé | **Private Link service** |
| Forcer le trafic sortant ou inter-spokes à passer par le firewall | **UDR** (0.0.0.0/0 → Firewall) |
| Règles imposées à grande échelle que les équipes ne peuvent pas contourner | **Virtual Network Manager** (security admin rules) |
| Chaîner des NVA tierces de façon transparente devant un LB / une IP publique | **Gateway Load Balancer** |
| Périmètre logique autour de **PaaS hors VNet** (Storage, Key Vault, Event Hubs, Service Bus, Log Analytics…) : bloquer l'accès public, **empêcher l'exfiltration** entre PaaS, règles entrantes (IP, abonnement) et sortantes (FQDN), logs d'accès | **Network Security Perimeter** (GA ; mode **transition** puis **enforced** ; SQL DB, Cosmos DB, App Configuration encore en preview) |
| Depuis un sous-réseau, n'autoriser que **certains comptes Storage** (anti-exfiltration) via service endpoint | **Service endpoint policies** (Storage uniquement, gratuit, pas pour le trafic on-prem) |
| NVA (SD-WAN, pare-feu tiers) qui doit **échanger des routes en BGP** avec le VNet, sans maintenir d'UDR | **Azure Route Server** (route reflector BGP, hors du chemin de données, 16 pairs BGP, transit branch-to-branch ER/VPN) |

Note : le **TLS entrant** (reverse proxy) se fait sur **Application Gateway**, pas sur Azure Firewall Premium.

### Répartition de charge et routage

| Service | Portée | Couche | Trafic | Points clés |
|---|---|---|---|---|
| **Load Balancer** | Régional | **L4** | TCP/UDP | Zone-redundant, interne ou public, très faible latence, outbound rules |
| **Cross-region Load Balancer** | **Global** | **L4** | TCP/UDP | IP **anycast** devant des LB régionaux, failover rapide |
| **Gateway Load Balancer** | Régional | L3 | Transparent | Insère des NVA (pare-feu tiers) dans le chemin |
| **Application Gateway** | Régional | **L7** (+ proxy L4 TCP/TLS) | HTTP(S) | WAF, routage URL/hôte, terminaison TLS, affinité de session |
| **Front Door** | **Global** | **L7** | HTTP(S) | WAF, CDN, accélération, failover entre régions, Private Link vers l'origine (Premium) |
| **Traffic Manager** | **Global** | **DNS** | Tous | Priorité, pondéré, performance, géographique ; **pas de proxy** ; failover plus lent (TTL) |
| API Management | Régional / global | L7 | APIs HTTP | Équilibrage optionnel, pas un load balancer généraliste |

**Arbre de décision (Azure Architecture Center)**

| | **HTTP(S)** (routage L7, WAF, TLS) | **Non-HTTP(S)** (TCP/UDP) |
|---|---|---|
| **Global / multi-région** | **Front Door** (+ App Gateway derrière si traitement L7 par requête dans le VNet ; + LB pour des VMs IaaS ; + AGIC pour AKS) | **Cross-region Load Balancer** ou **Traffic Manager** |
| **Régional** | **Application Gateway** (+ LB interne pour IaaS) | **Load Balancer** |

- Application interne (pas exposée à Internet), HTTP ou non → **Load Balancer** interne ou App Gateway privé.
- Combinaisons classiques : Front Door → Application Gateway (WAF régional + routage interne) → VMs/AKS ; Traffic Manager → Load Balancers régionaux pour du non-HTTP.
- **Front Door Standard** : WAF à règles personnalisées seulement. **Premium** : **règles managées Microsoft**, **bot protection**, **Private Link** vers l'origine.
- **Front Door (classic)** : plus de création depuis le 31/03/2025, **retrait le 31/03/2027**. **CDN Standard from Microsoft (classic)** : **retrait le 30/09/2027** → migrer vers Front Door Standard/Premium.

### Mot-clé de contrainte → réponse (migrations + réseau)

| Mot-clé dans la question | Réponse probable |
|---|---|
| « sans modifier le code », « le plus vite possible » | **Rehost** via Azure Migrate |
| « réduire l'administration », « minimal code changes » | **Replatform** (MI, App Service) |
| « identifier les serveurs à migrer ensemble », « sans agent » | **Dependency analysis agentless** (appliance Azure Migrate) |
| « estimer les économies », « TCO » | **Business case** Azure Migrate |
| « SQL Agent », « cross-database », « compatibilité d'instance » | **SQL Managed Instance** |
| « minimal downtime » vers MI | **Managed Instance link** (ou LRS / DMS online) |
| « minimal downtime » vers SQL Database | **Réplication transactionnelle** (DMS = offline seulement) |
| « bande passante limitée », « dizaines de To », « délai court » | **Data Box** |
| « garder le serveur de fichiers local », « cloud tiering » | **Azure File Sync** |
| « migration managée de partages NAS SMB/NFS » | **Storage Mover** |
| « IP sortante statique », « épuisement SNAT » | **NAT Gateway** |
| « ne passe pas par Internet », « latence prévisible » | **ExpressRoute** |
| « chiffrement » + ExpressRoute | **MACsec** (Direct) ou **IPsec sur ER** |
| « résilience maximale » ExpressRoute | **2 circuits / 2 peering locations** (Metro = high, pas maximum) |
| « relier deux datacenters via Microsoft » | **ExpressRoute Global Reach** |
| « des dizaines de branches », « any-to-any », « SD-WAN » | **Virtual WAN Standard** |
| « coût minimal », « connexion de secours » | **VPN S2S** |
| « inspection TLS », « IDPS » | **Azure Firewall Premium** |
| « filtrer par FQDN » | **Azure Firewall** (pas NSG) |
| « OWASP », « SQL injection » | **WAF** (Front Door ou App Gateway) |
| « IP privée pour un PaaS », « depuis on-prem » | **Private endpoint** + DNS Private Resolver |
| « HTTP » + « plusieurs régions » + « latence la plus faible » | **Front Door** |
| « HTTP » + « une région » + « routage par URL » | **Application Gateway** |
| « TCP/UDP » + « une région » | **Load Balancer** |
| « TCP/UDP » + « global » | **Cross-region LB** / **Traffic Manager** |
| « latence minimale entre VMs » | **Proximity placement group** + accelerated networking |
| « empêcher l'exfiltration entre services PaaS », « périmètre » | **Network Security Perimeter** |
| « seulement certains comptes de stockage depuis ce sous-réseau » | **Service endpoint policy** |
| « NVA », « BGP », « sans maintenir de routes manuelles » | **Azure Route Server** |
| « aligner le design sur les bonnes pratiques », « tradeoffs » | **Well-Architected Framework** (5 piliers) + Advisor |

## Mind map
```mermaid
mindmap
  root((Migration et réseau))
    CAF
      Fondation six domaines
      Scénarios Migration Modernisation
      Retire Retain Replace
      Rehost sans code
      Replatform vers PaaS
    Azure Migrate
      Appliance sans agent
      Dépendances agentless
      Business case TCO
      Renommé Azure Catalyst
    Bases
      MI link quasi zéro arrêt
      DMS online vers MI
      SQL DB offline seulement
      Agent jobs à scripter
    Fichiers
      Storage Mover NAS
      Data Box hors ligne
      File Sync cache local
      Un To un jour
    Connectivité
      NAT Gateway sortie
      VPN chiffré Internet
      ExpressRoute privé
      Virtual WAN Standard transit
    Sécurité
      NSG L4
      Firewall Premium TLS IDPS
      WAF L7
      Private endpoint IP privée
      DDoS Network Protection
    Load balancing
      Front Door global L7
      App Gateway régional L7
      Load Balancer régional L4
      Traffic Manager DNS
```

## Cheat codes
- **« Rehost = Rapide, Replatform = Retouche, Refactor = Réécrit le code, Rearchitect = Repense, Rebuild = Recommence. »**
- **« Retire, Retain, Replace = on ne migre pas ; les 5 autres R = on migre. »**
- **« Vers SQL DB, DMS est hors ligne ; vers MI, DMS est en ligne ; MI link est le plus rapide au cutover. »**
- **« Les jobs et les logins ne voyagent pas avec la base. »**
- **« Un To, un jour à 100 Mbit/s. »** → au-delà du délai = **Data Box**.
- **« Pas de tuyau → camion. »**
- **« File Sync garde le serveur, Storage Mover le vide. »** → hybride continu vs migration.
- **« VPN = Internet chiffré, ExpressRoute = privé non chiffré par défaut. »**
- **« Metro = 2 sites, 1 circuit ; Maximum = 2 circuits. »**
- **« Global Reach relie mes sites, FastPath accélère mes VNets. »**
- **« Virtual WAN Basic = VPN seul ; tout le reste = Standard. »**
- **« FAT-L »** → **F**ront Door global L7, **A**pp Gateway régional L7, **T**raffic Manager DNS global, **L**oad Balancer régional L4.
- **« Private endpoint = IP privée ; service endpoint = chemin privé vers une IP publique. »**
- **« TLS inspection ou IDPS → Firewall Premium ; web categories → Standard suffit. »**
- **« RSCOP »** → piliers WAF : **R**eliability, **S**ecurity, **C**ost, **O**perational excellence, **P**erformance.
- **« Le forwarder vise la zone publique, la zone privatelink vit dans le hub. »**

## Pièges d'examen
- **Traffic Manager pour du HTTP avec WAF ou cache** : il ne fait que du DNS → Front Door.
- **App Gateway pour du multi-région** : il est régional → Front Door (éventuellement devant des App Gateways).
- **WAF managé sur Front Door Standard** : les règles managées et la bot protection exigent **Premium**.
- **ExpressRoute « chiffré »** : faux par défaut → MACsec (Direct) ou IPsec sur ER.
- **ExpressRoute Metro = résilience maximale** : non, c'est *high resiliency* ; maximum = deux circuits dans deux peering locations.
- **VPN de secours pour une charge critique sensible à la latence** : Microsoft le déconseille → second circuit ER.
- **FastPath avec n'importe quelle gateway** : non → Ultra Performance / ErGw3AZ / ErGwScale ≥ 10 unités.
- **VNet peering transitif** : non ; spoke-to-spoke → firewall/NVA dans le hub, Virtual WAN ou Virtual Network Manager.
- **Service endpoint pour un accès depuis on-prem** : ne marche pas → private endpoint (+ résolution DNS hybride).
- **DMS online vers Azure SQL Database** : non supporté.
- **MI link avec retour arrière depuis SQL Server 2016/2019** : la réplication est à sens unique ; le failback exige SQL 2022/2025.
- **« DMS migre aussi les SQL Agent jobs »** : non, à scripter ; et SQL Database n'a pas de SQL Agent.
- **Azure Data Studio ou DMS (classic) comme réponse 2026** : tous deux retirés → DMS (portail/CLI), Azure Arc, SSMS.
- **Data Box Heavy** : retirée → Data Box next-gen 525 To. **Data Box Disk pour 80 To** : max ~35 To par commande.
- **Virtual WAN Basic** avec ExpressRoute, P2S ou Azure Firewall : il faut **Standard**.
- **NSG pour filtrer par FQDN** : impossible → Azure Firewall.
- **Firewall Premium pour du TLS entrant** : c'est Application Gateway qui termine le TLS entrant.
- **Forwarder conditionnel vers `privatelink.…`** : faux, il vise la zone publique (`database.windows.net`) ; et une zone privatelink **par spoke** = mauvaise pratique (une zone dans le hub, liée à tous les VNets).
- **NSG ou service endpoint pour bloquer l'exfiltration entre deux PaaS** : non → Network Security Perimeter (ou service endpoint policy pour Storage depuis un sous-réseau).
- **Route Server dans le chemin des données** : non, il n'échange que des routes BGP.
- **Oublier la sortie Internet** dans un nouveau VNet (sous-réseaux privés par défaut depuis l'API post-31/03/2026) → NAT Gateway.

## Exercice d'architecture

**Durée : 45–60 min. Lis tout le contexte, puis prends les 8 décisions avant d'ouvrir la solution.**

### Contexte : Northwind Freight (entreprise fictive)
Transporteur européen, siège à Lyon, quitte son datacenter dans **9 mois** (fin du bail). Exigences de la direction : **minimiser l'effort d'administration**, **ne pas modifier le code** des applications métier dans cette phase, maîtriser les coûts.

**Parc actuel**
- **300 VMs** : 220 sur **VMware vSphere 7**, 50 sur **Hyper-V**, 30 **serveurs physiques**. Personne ne sait précisément quels serveurs communiquent entre eux.
- **6 instances SQL Server 2016 SP3** (Enterprise), dont l'ERP (**base principale de 2 To**). Les bases utilisent des **SQL Agent jobs**, des **requêtes cross-database** et des assemblies **CLR**. L'ERP tolère **au plus 15 minutes d'arrêt** au moment de la bascule.
- **80 To** de partages de fichiers SMB sur un NAS. Le datacenter est relié à Internet par un lien de **200 Mbit/s**, déjà utilisé à ~30 % par la production. Les partages doivent être dans Azure **au plus tard 4 semaines** après le début du projet de fichiers.
- **25 agences** en Europe, chacune avec un boîtier SD-WAN partenaire de Virtual WAN. Les agences doivent joindre Azure **et** communiquer entre elles. Dix agences gardent un petit serveur de fichiers local et veulent un **accès rapide local** aux fichiers les plus utilisés.
- Le siège exige une connexion vers Azure **privée (pas d'Internet)**, **1 Gbit/s**, **latence prévisible**, couverte par un **SLA**, et **résiliente à la perte d'un site de peering**.
- Un portail client web (**App Service**, déployé dans **2 régions** : West Europe et East US) sert des clients en Europe, Amérique et Asie. Exigences : **latence la plus faible** pour tous, **WAF avec règles managées**, protection contre les **bots**, origines **non exposées publiquement**.
- La sécurité (audit PCI à venir) exige : inspection **TLS sortante** et **IDPS** pour tout le trafic Internet sortant des VNets ; les VNets de production sont créés avec les derniers outils (sous-réseaux privés par défaut).

### Décisions à prendre
1. **D1** — Outil et méthode de découverte, d'évaluation et de regroupement en vagues.
2. **D2** — Migration des 300 VMs (par type de source).
3. **D3** — Cible des bases SQL Server et méthode de migration de l'ERP.
4. **D4** — Migration des 80 To de partages (**calcule le temps de transfert réseau**) et accès local en agence.
5. **D5** — Connectivité siège ↔ Azure.
6. **D6** — Connectivité des 25 agences.
7. **D7** — Point d'entrée du portail client.
8. **D8** — Sécurité et sortie Internet des VNets.

<details><summary>Solution commentée</summary>

**D1 — Azure Migrate : appliance + dependency analysis agentless + business case**
- Déployer l'**appliance Azure Migrate** (une pour VMware, une pour Hyper-V, une pour les physiques) : découverte **sans agent** de la configuration et des performances.
- **Dependency analysis agentless** → grouper les serveurs qui communiquent dans la **même vague** (l'ERP et ses serveurs applicatifs ensemble).
- **Assessments** Azure VM (dimensionnement *performance-based*), **Azure SQL** et **business case** pour la direction.
- *Pourquoi pas les alternatives* : DMA est retiré ; l'import CSV ne donne ni performances ni dépendances ; l'analyse agent-based demande d'installer des agents sur 300 serveurs (contraire au « minimum d'administration »).

**D2 — Rehost via Azure Migrate (Migration and modernization)**
- VMware → réplication **agentless** (même appliance) ; Hyper-V → agents *provider* sur les hôtes ; physiques → **agent-based** + replication appliance.
- Stratégie CAF : **Rehost** (échéance de 9 mois, pas de changement de code).
- *Pourquoi pas Azure VMware Solution* : pertinent si l'on veut garder vCenter/HCX ou éviter toute re-IP, mais il ne couvre pas Hyper-V et les physiques, et il garde la gestion d'un hyperviseur ; ici la direction veut **réduire l'administration**. *Pourquoi pas Site Recovery* : c'est un outil de DR ; pour la migration, Azure Migrate est l'outil intégré.

**D3 — SQL Managed Instance + Managed Instance link pour l'ERP**
- **SQL Agent jobs, cross-database, CLR** + « minimiser l'administration » → **Azure SQL Managed Instance** (Replatform). SQL Database exclu (pas de SQL Agent, cross-database limité) ; SQL Server sur VM possible mais plus d'administration (OS, patching, HA).
- ERP, ≤ 15 min d'arrêt → **Managed Instance link** : SQL Server 2016 **SP3** + **Azure Connect pack** est supporté ; réplication continue, cutover en quelques minutes. Exige une connectivité privée (D5).
- Ordre de grandeur du seeding initial des 2 To : ~4,4 h sur 1 Gbit/s (ExpressRoute) contre ~32 h sur 140 Mbit/s utiles du lien Internet.
- Autres instances moins critiques : **DMS online/offline** ou **LRS**.
- **Logins et SQL Agent jobs** : à scripter et recréer sur MI (non migrés).
- Attention : avec SQL 2016, MI link est **à sens unique** (pas de failback vers SQL Server) → prévoir un plan de retour arrière basé sur la sauvegarde si exigé.
- *Pourquoi pas DMS offline / backup-restore* : downtime = durée de copie de 2 To, bien plus de 15 min.

**D4 — Data Box 120 To + delta en ligne, Azure File Sync en agence**
- Calcul : 80 To = 80 × 8×10¹² = 6,4×10¹⁴ bits. Débit utile ≈ 70 % de 200 Mbit/s = 140 Mbit/s.
  - 6,4×10¹⁴ ÷ 1,4×10⁸ ≈ 4,6×10⁶ s ≈ **53 jours** (37 jours même à 100 % du lien).
  - Délai imposé : 4 semaines → le réseau ne suffit pas.
- → **Azure Data Box next-gen 120 To** (une seule unité ; Data Box Disk plafonne à ~35 To par commande ; Data Box Heavy est retirée).
- Ensuite **delta** des fichiers modifiés pendant l'expédition par **Azure Storage Mover** (ou AzCopy) ; ex. 2 % de changement ≈ 1,6 To ≈ 25 h à 140 Mbit/s.
- Cible : **Azure Files** (partages SMB), accès privé par **private endpoint**.
- 10 agences avec serveur local + accès rapide → **Azure File Sync** avec **cloud tiering** (cache des fichiers chauds).
- *Pourquoi pas AzCopy seul* : 53 jours. *Pourquoi pas File Sync pour la migration initiale du NAS* : il exige Windows Server comme source (ici un NAS) et passe aussi par le lien lent.

**D5 — ExpressRoute 1 Gbit/s, Metro ou deux circuits, gateway zone-redundant**
- Privé, latence prévisible, SLA → **ExpressRoute** (circuit 1 Gbit/s, private peering).
- « Résiliente à la perte d'un site de peering » → **ExpressRoute Metro** (un circuit réparti sur deux peering locations de la même ville). Pour une résilience **maximale** (perte d'une ville entière), deux circuits dans deux peering locations distinctes.
- Gateway ER **ErGw1AZ** ou **ErGwScale** zone-redundant (1 Gbit/s ; FastPath non requis).
- *Pourquoi pas VPN S2S* : passe par Internet, latence variable, SLA limité à la gateway. Un VPN de secours reste possible pour les charges non critiques, mais Microsoft déconseille ce secours pour des charges critiques sensibles à la latence.

**D6 — Virtual WAN Standard**
- 25 agences SD-WAN partenaires, transit **branch-to-branch** et vers Azure, ExpressRoute du siège dans le même hub → **Virtual WAN Standard** (Basic = VPN S2S seulement, ni ER ni transit VNet).
- Le circuit ER du siège se connecte au hub ; les agences en VPN/SD-WAN joignent le siège via le hub (transit VPN ↔ ER).
- *Pourquoi pas hub-spoke maison avec VPN Gateway* : plus d'administration, routage et transit à construire soi-même ; 25 sites SD-WAN = cas d'école Virtual WAN.

**D7 — Azure Front Door Premium**
- Global, HTTP(S), latence la plus faible (edge, split TCP, cache) → **Front Door**.
- **Règles WAF managées** + **bot protection** + origines privées (**Private Link** vers App Service) → tier **Premium** (Standard n'a que des règles WAF personnalisées et pas de Private Link).
- *Pourquoi pas Traffic Manager* : DNS seul, pas de WAF ni de cache, failover plus lent. *Pourquoi pas Application Gateway* : régional, devient un point unique et ajoute de la latence pour l'Asie. *Pourquoi pas Front Door (classic)* : plus de création possible, retrait le 31/03/2027.

**D8 — Secured virtual hub avec Azure Firewall Premium**
- Inspection **TLS sortante** + **IDPS** → **Azure Firewall Premium**, déployé dans le hub Virtual WAN (**secured virtual hub**), politique gérée par **Firewall Manager** ; routing intent / routes par défaut pour forcer le trafic Internet des VNets vers le firewall.
- Sous-réseaux privés par défaut → le firewall **est** la méthode de sortie explicite ; sans lui il faudrait une NAT Gateway.
- **Private endpoints** pour Azure Files/Storage et **DNS Private Resolver** pour la résolution depuis le siège et les agences ; NSG/ASG pour la micro-segmentation ; **DDoS Network Protection** sur les VNets avec IP publiques si l'exigence apparaît.
- *Pourquoi pas Firewall Standard* : threat intelligence et web categories, mais **ni inspection TLS ni IDPS**. *Pourquoi pas NSG* : L3/L4 seulement, pas de FQDN ni d'inspection. *Pourquoi pas NAT Gateway seule* : elle fournit la sortie (SNAT) mais n'inspecte rien.

</details>

## Questions d'entraînement

**Q1** — *Skill : Evaluate a migration solution that leverages the Cloud Adoption Framework*
Your company runs a line-of-business web app on Windows Server VMs with IIS. Management wants to reduce OS patching and infrastructure management. Developers can make only minor configuration changes; no rewrite is allowed. Which migration strategy should you recommend?
A. Rehost
B. Replatform
C. Refactor
D. Rearchitect

<details><summary>Réponse</summary>

**B. Replatform.** Le CAF définit Replatform comme un changement de plateforme (ex. VM → **App Service**) avec des changements de code minimes, pour réduire patching et gestion de l'infra.
- A : Rehost déplace les VMs telles quelles → le patching de l'OS reste à faire.
- C : Refactor modifie le code (dette technique), ce qui est exclu ici.
- D : Rearchitect change l'architecture et le code : trop long, trop coûteux.

</details>

**Q2** — *Skill : Evaluate on-premises servers, data, and applications for migration*
You are planning the migration of 400 VMware VMs. You need to identify which servers communicate with each other so that they can be migrated in the same wave. The solution must not require installing software on the VMs. What should you use?
A. Azure Migrate agent-based dependency analysis
B. Azure Migrate appliance with agentless dependency analysis
C. Network Watcher Connection Monitor
D. Azure Migrate business case

<details><summary>Réponse</summary>

**B.** L'appliance Azure Migrate fait la découverte **et** la **dependency analysis agentless** pour VMware : rien à installer sur les VMs.
- A : l'analyse agent-based exige justement des agents sur chaque serveur.
- C : Connection Monitor surveille la connectivité entre des points précis ; il ne cartographie pas un parc on-prem en vue d'une migration (et il repose sur des agents).
- D : le business case estime coûts et économies (TCO), pas les dépendances.

</details>

**Q3** — *Skill : Recommend a solution for migrating databases* (multi-select)
You plan to migrate a 3-TB SQL Server 2019 database to Azure SQL Managed Instance. Downtime during cutover must be minimal. The on-premises network is connected to Azure through ExpressRoute. Which **two** methods meet the requirement? Each correct answer presents a complete solution.
A. Managed Instance link
B. Native backup and RESTORE FROM URL
C. Log Replay Service (LRS) in continuous mode
D. Export and import a BACPAC file
E. Azure Database Migration Service in offline mode

<details><summary>Réponse</summary>

**A et C.**
- A : **MI link** réplique en quasi temps réel via un distributed availability group ; cutover de quelques minutes (la méthode au plus faible downtime).
- C : **LRS** restaure en continu les sauvegardes complètes, différentielles et de logs déposées sur Blob ; le cutover ne rejoue que le dernier log.
- B : backup/restore natif est **offline** : downtime = sauvegarde + upload + restauration de 3 To.
- D : BACPAC est offline et très lent pour 3 To.
- E : le mode **offline** de DMS implique un arrêt pendant toute la migration (le mode **online** de DMS aurait convenu).

</details>

**Q4** — *Skill : Recommend a solution for migrating databases*
You need to migrate an on-premises SQL Server database to Azure SQL Database. The application must remain available for writes during the migration, with only a brief cutover. What should you recommend?
A. Azure Database Migration Service in online mode
B. Transactional replication with the Azure SQL database as a subscriber
C. Log Replay Service
D. Managed Instance link

<details><summary>Réponse</summary>

**B. Réplication transactionnelle.** Vers **Azure SQL Database**, DMS ne fait que de l'**offline** ; pour un minimum d'arrêt, Microsoft propose la réplication transactionnelle (SQL Database comme abonné push) ou le partenaire Striim.
- A : le mode online de DMS n'existe pas vers SQL Database (seulement vers MI et SQL VM).
- C et D : LRS et MI link ciblent uniquement **SQL Managed Instance**.

</details>

**Q5** — *Skill : Recommend a solution for migrating unstructured data* (série oui/non, 3 questions)
You must move 60 TB of files from an on-premises NAS to Azure Blob Storage within **10 days**. The datacenter has a 100-Mbps internet link.

**Q5a** — Solution: You use AzCopy over the internet link. Does this meet the goal?
**Q5b** — Solution: You order an Azure Data Box (120 TB) and copy the data to it. Does this meet the goal?
**Q5c** — Solution: You deploy Azure File Sync on a Windows server in front of the NAS. Does this meet the goal?

<details><summary>Réponse</summary>

- **Q5a : Non.** 60 To × 8×10¹² ÷ 10⁸ bit/s ≈ 4,8×10⁶ s ≈ **56 jours** à 100 % du lien : impossible en 10 jours.
- **Q5b : Oui.** Une Data Box de 120 To absorbe les 60 To ; le transfert est hors ligne (expédition), indépendant du lien.
- **Q5c : Non.** File Sync synchronise par le **même lien de 100 Mbit/s** ; c'est un outil hybride (cache, tiering), pas un accélérateur de transfert initial.

</details>

**Q6** — *Skill : Recommend a solution for migrating unstructured data* (calcul)
You need to copy 40 TB to Azure over a dedicated 500-Mbps link. Only 70 percent of the bandwidth can be used. Approximately how long will the transfer take?
A. 3 days
B. 7.4 days
C. 10.6 days
D. 25 days

<details><summary>Réponse</summary>

**C. ≈ 10,6 jours.**
- Volume : 40 × 8×10¹² = 3,2×10¹⁴ bits.
- Débit utile : 0,7 × 500×10⁶ = 3,5×10⁸ bit/s.
- 3,2×10¹⁴ ÷ 3,5×10⁸ ≈ 914 000 s ≈ **10,6 jours**.

Distracteurs :
- B (7,4 jours) correspond à 100 % du lien : le taux de 70 % a été oublié.
- A sous-estime d'un facteur 3 (erreur octets/bits ou unités).
- D est un calcul fait sur environ 200 Mbit/s.

Raccourci : 1 To ≈ 22 h à 100 Mbit/s → 40 To à 350 Mbit/s ≈ 40 × 22 ÷ 3,5 ≈ 251 h ≈ 10,5 jours.

</details>

**Q7** — *Skill : Recommend a load-balancing and routing solution* (association)
Match each requirement to the most appropriate service. Each service can be used once, more than once, or not at all.
Services: **Azure Front Door**, **Application Gateway**, **Azure Load Balancer**, **Traffic Manager**, **Cross-region Load Balancer**.
1. Path-based routing and WAF for a web app hosted in a single region.
2. Global HTTP(S) entry point with caching and instant failover between regions.
3. Distribute UDP game traffic across VMs in one region, with zone redundancy.
4. Single static anycast IP in front of regional TCP load balancers in three regions.
5. DNS-based routing of non-HTTP traffic to the closest of several on-premises and Azure endpoints.

<details><summary>Réponse</summary>

1. **Application Gateway** : régional, L7, routage par chemin, WAF.
2. **Azure Front Door** : global, L7, CDN/cache, failover rapide entre régions.
3. **Azure Load Balancer** : régional, L4 TCP/UDP, zone-redundant.
4. **Cross-region Load Balancer** : global, L4, IP anycast statique devant des LB régionaux.
5. **Traffic Manager** : DNS, tout protocole, endpoints Azure **et externes**, routage *Performance*.

Pièges : Traffic Manager pour le n°2 (ni cache ni WAF, failover plus lent à cause du TTL DNS) ; Front Door pour le n°3 (HTTP(S) seulement) ; Application Gateway pour le n°2 (régional).

</details>

**Q8** — *Skill : Recommend a connectivity solution that connects Azure resources to on-premises networks*
A bank needs 40 Gbps of private connectivity from its datacenter to Azure. Traffic must not traverse the internet and must be encrypted at Layer 2 on the physical link. The bank wants physical isolation from other customers. What should you recommend?
A. Site-to-site VPN with VpnGw5AZ gateways in active-active mode
B. ExpressRoute provider circuit with the Premium add-on
C. ExpressRoute Direct (100 Gbps) with MACsec
D. Virtual WAN Standard with IPsec over ExpressRoute

<details><summary>Réponse</summary>

**C.** **ExpressRoute Direct** fournit des ports dédiés (10/100/400 Gbit/s), l'isolation physique et le chiffrement **MACsec** (couche 2) ; il faut un port 100 Gbit/s pour 40 Gbit/s.
- A : le VPN passe par Internet et plafonne à environ 10 Gbit/s agrégés.
- B : un circuit via fournisseur plafonne à 10 Gbit/s, sans MACsec ni isolation physique ; Premium sert à l'accès hors zone géopolitique.
- D : l'IPsec sur ER chiffre en couche 3, pas en couche 2, et ne fournit pas les 40 Gbit/s dédiés.

</details>

**Q9** — *Skill : Recommend a solution to optimize network security* (multi-select)
Azure VMs and on-premises servers (connected through ExpressRoute private peering) must access an Azure Storage account **only through private IP addresses**. Public network access to the storage account must be disabled. Which **two** actions should you perform? Each correct answer presents part of the solution.
A. Create a private endpoint for the storage account in the hub VNet
B. Enable a service endpoint for Microsoft.Storage on the VM subnets
C. Deploy Azure DNS Private Resolver and forward the privatelink zone from on-premises DNS
D. Configure ExpressRoute Microsoft peering
E. Deploy a NAT gateway on the VM subnets

<details><summary>Réponse</summary>

**A et C.**
- A : le **private endpoint** donne au compte une IP privée dans le VNet, joignable depuis l'on-prem via le private peering.
- C : sans résolution DNS hybride, l'on-prem résoudrait l'IP publique → **DNS Private Resolver** (inbound endpoint) + Private DNS zone `privatelink.blob.core.windows.net`.
- B : le service endpoint garde l'IP publique du service et ne fonctionne pas depuis l'on-prem.
- D : Microsoft peering atteint les **IP publiques** des services, contraire à l'exigence.
- E : NAT Gateway gère la sortie Internet, sans rapport avec un accès privé.

</details>

**Q10** — *Skill : Recommend a solution to optimize network security*
All outbound internet traffic from your spoke VNets must be inspected for malware inside TLS sessions, and intrusion detection and prevention must be applied. You need to minimize costs. What should you deploy?
A. Azure Firewall Basic
B. Azure Firewall Standard
C. Azure Firewall Premium
D. Application Gateway with WAF v2

<details><summary>Réponse</summary>

**C. Azure Firewall Premium** : seul tier avec **TLS inspection sortante** et **IDPS** ; « minimiser les coûts » ne peut pas faire descendre en dessous du tier qui remplit l'exigence.
- A : Basic (≤ 250 Mbit/s) n'a ni TLS inspection ni IDPS ; sa threat intelligence ne fait qu'alerter.
- B : Standard apporte threat intelligence, web categories et DNS proxy, mais ni TLS inspection ni IDPS.
- D : le WAF protège le trafic web **entrant**, pas le trafic sortant.

</details>

**Q11** — *Skill : Recommend a connectivity solution that connects Azure resources to the internet*
You deploy new VMs in a VNet created with the latest API version. The VMs cannot reach Windows Update. The VMs must use a small, fixed set of public IP addresses for outbound connections, must scale to many concurrent connections, and must not be reachable from the internet. Administrative effort must be minimized. What should you configure?
A. A Standard public IP address on each VM
B. A NAT gateway associated with the subnet
C. A public Load Balancer with inbound NAT rules
D. Re-enable default outbound access on the subnet

<details><summary>Réponse</summary>

**B. NAT Gateway** : méthode de sortie explicite recommandée par Microsoft, IP ou préfixe statiques, SNAT à grande échelle, **sortie uniquement**.
- A : une IP publique par VM expose chaque VM et multiplie les IP à gérer.
- C : les inbound NAT rules servent au trafic **entrant** ; c'est au mieux avec des outbound rules qu'un LB fournit la sortie, avec plus de configuration.
- D : l'IP par défaut n'est ni stable ni contrôlée par le client ; Microsoft recommande de la remplacer par une méthode explicite.

Contexte : avec les API publiées après le 31/03/2026, les sous-réseaux des nouveaux VNets sont privés par défaut.

</details>

**Q12** — *Skill : Recommend a solution to optimize network performance* (multi-select)
A high-frequency trading app runs on two tiers of VMs in the same region. You need to minimize network latency between the tiers. Which **two** actions should you take? Each correct answer presents part of the solution.
A. Deploy both tiers in a proximity placement group
B. Enable accelerated networking on the VM NICs
C. Put Azure Front Door in front of the application tier
D. Enable ExpressRoute FastPath
E. Configure Traffic Manager with the Performance routing method

<details><summary>Réponse</summary>

**A et B.**
- A : le **proximity placement group** rapproche physiquement les VMs (même datacenter) pour réduire la latence entre elles.
- B : l'**accelerated networking** (SR-IOV) contourne le commutateur virtuel de l'hôte : latence et jitter plus faibles, débit plus élevé.
- C : Front Door accélère les **utilisateurs Internet** vers l'app, pas le trafic entre VMs.
- D : FastPath optimise le trafic **on-prem ↔ VNet** via ExpressRoute.
- E : Traffic Manager choisit une région par DNS ; il n'agit pas sur le trafic interne.

</details>

## Auto-test
1. Une app web est déployée dans 3 régions ; il faut un point d'entrée unique, un WAF avec règles managées, le failover automatique et un cache en edge.
<details><summary>Réponse</summary><b>Azure Front Door Premium</b> (règles WAF managées, bot protection et Private Link vers l'origine sont réservés au Premium ; Standard = règles WAF personnalisées seulement).</details>

2. 300 To doivent être migrés en 3 semaines avec une liaison de 100 Mbit/s.
<details><summary>Réponse</summary><b>Azure Data Box</b> next-gen (une unité 525 To ou trois 120 To) — par le réseau il faudrait environ 280 jours (1 To ≈ 22 h à 100 Mbit/s). Data Box Heavy est retirée.</details>

3. Connexion on-prem → Azure avec latence prévisible et 10 Gbit/s, plus un lien de secours économique pour des charges non critiques.
<details><summary>Réponse</summary><b>ExpressRoute</b> (circuit 10 Gbit/s, gateway ErGw3AZ ou ErGwScale) + <b>VPN S2S</b> en secours (coexistence). Pour des charges critiques sensibles à la latence : second circuit ER dans une autre peering location plutôt qu'un VPN.</details>

4. SQL Server 2019 on-prem → Managed Instance avec un temps d'arrêt de quelques minutes.
<details><summary>Réponse</summary><b>Managed Instance link</b> (downtime le plus faible), ou <b>DMS en mode online</b> / <b>LRS</b>. Penser à recréer logins et SQL Agent jobs.</details>

5. Des VMs doivent accéder à un compte Storage uniquement par IP privée, y compris depuis l'on-prem via ExpressRoute.
<details><summary>Réponse</summary><b>Private endpoint</b> + Private DNS zone (+ DNS Private Resolver pour l'on-prem), accès public désactivé.</details>

## Sources
- Guide d'étude AZ-305 (compétences au 17 avril 2026) : https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305
- CAF, vue d'ensemble (fondation + scénarios) : https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/overview
- CAF, stratégies de migration : https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/migration/rationalization-strategies
- Azure Catalyst (ex-Azure Migrate), vue d'ensemble : https://learn.microsoft.com/en-us/azure/migrate/migrate-services-overview
- Azure Catalyst, nouveautés (renommage de novembre 2026) : https://learn.microsoft.com/en-us/azure/migrate/whats-new
- Migration .NET vers App Service : https://learn.microsoft.com/en-us/azure/app-service/app-service-asp-net-migration
- Azure Database Migration Service : https://learn.microsoft.com/en-us/azure/dms/dms-overview
- Extension Azure SQL Migration (retrait et alternatives) : https://learn.microsoft.com/en-us/azure-data-studio/extensions/azure-sql-migration-extension
- Guide SQL Server → SQL Managed Instance : https://learn.microsoft.com/en-us/data-migration/sql-server/managed-instance/guide
- Managed Instance link : https://learn.microsoft.com/en-us/azure/azure-sql/managed-instance/managed-instance-link-feature-overview
- Guide de migration du stockage (choix d'outils) : https://learn.microsoft.com/en-us/azure/storage/common/storage-migration-overview
- Azure Data Box : https://learn.microsoft.com/en-us/azure/databox/data-box-overview
- Azure Data Box Disk : https://learn.microsoft.com/en-us/azure/databox/data-box-disk-overview
- Default outbound access : https://learn.microsoft.com/en-us/azure/virtual-network/ip-services/default-outbound-access
- Connecter un réseau on-prem à Azure (Architecture Center) : https://learn.microsoft.com/en-us/azure/architecture/reference-architectures/hybrid-networking/hybrid-connectivity-options
- VPN Gateway SKUs : https://learn.microsoft.com/en-us/azure/vpn-gateway/about-gateway-skus
- ExpressRoute, vue d'ensemble : https://learn.microsoft.com/en-us/azure/expressroute/expressroute-introduction
- ExpressRoute, résilience : https://learn.microsoft.com/en-us/azure/expressroute/design-architecture-for-resiliency
- ExpressRoute Metro : https://learn.microsoft.com/en-us/azure/expressroute/metro
- ExpressRoute FastPath : https://learn.microsoft.com/en-us/azure/expressroute/about-fastpath
- Gateways ExpressRoute : https://learn.microsoft.com/en-us/azure/expressroute/expressroute-about-virtual-network-gateways
- Virtual WAN : https://learn.microsoft.com/en-us/azure/virtual-wan/virtual-wan-about
- Azure Firewall, choix du SKU : https://learn.microsoft.com/en-us/azure/firewall/choose-firewall-sku
- DDoS Protection, comparaison des tiers : https://learn.microsoft.com/en-us/azure/ddos-protection/ddos-protection-sku-comparison
- Front Door, vue d'ensemble : https://learn.microsoft.com/en-us/azure/frontdoor/front-door-overview
- Front Door vs CDN (tiers et retraits) : https://learn.microsoft.com/en-us/azure/frontdoor/front-door-cdn-comparison
- Options de load balancing (Architecture Center) : https://learn.microsoft.com/en-us/azure/architecture/guide/technology-choices/load-balancing-overview
- Well-Architected Framework, piliers : https://learn.microsoft.com/en-us/azure/well-architected/pillars
- DNS des private endpoints : https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-dns-integration
- Network Security Perimeter : https://learn.microsoft.com/en-us/azure/private-link/network-security-perimeter-concepts
- Service endpoint policies : https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-service-endpoint-policies-overview
- Azure Route Server : https://learn.microsoft.com/en-us/azure/route-server/overview
- Retrait des IP publiques Basic : https://learn.microsoft.com/en-us/azure/virtual-network/ip-services/public-ip-basic-upgrade-guidance
