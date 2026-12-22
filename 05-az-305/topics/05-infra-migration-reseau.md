# Infrastructure : migrations et réseau — partie du domaine 30–35 %
> AZ-305 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-05)

> Guide d'étude vérifié le 20/12/2026 : compétences **au 17 avril 2026**, inchangées. « Design migrations » = 5 objectifs (CAF, évaluation, IaaS/PaaS, bases, données non structurées). « Design network solutions » = 5 objectifs (Internet, on-prem, performance, sécurité, load balancing).

## Le principe
- **En une phrase :** migrer avec le moins de changement qui tient l'échéance, puis choisir le bon chemin réseau : public ou privé, régional ou mondial, HTTP ou non.
- **L'image à retenir :** un déménagement d'entreprise. On trie les cartons (garder, jeter, remplacer), on fait l'inventaire, on choisit camion ou tuyau (Data Box ou réseau), puis on pose routes, portes et gardiens du nouveau site.
- **La question à se poser à l'examen :** « Quelle contrainte domine : l'échéance, le code intouchable, l'arrêt toléré, la bande passante, l'accès privé, la portée régionale ou mondiale, le protocole ? »

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| « Le plus vite possible, sans toucher au code » | **Rehost** via Azure Migrate (rien ne change sauf l'hébergement) |
| « Réduire le patching, changements mineurs seulement » | **Replatform** vers App Service ou SQL MI (le PaaS gère l'OS) |
| « Quels serveurs migrer ensemble ? », « sans agent » | **Dependency analysis agentless** de l'appliance (vagues cohérentes) |
| SQL Agent, cross-database, quelques minutes d'arrêt | **SQL MI** + **Managed Instance link** (compatibilité d'instance, cutover court) |
| Vers SQL Database sans arrêt des écritures | **Réplication transactionnelle** (DMS y est offline seulement) |
| Des dizaines de To, lien lent, délai court | **Data Box**, puis delta en ligne (le calcul réseau dépasse le délai) |
| Privé, latence prévisible, pas d'Internet | **ExpressRoute** (circuit dédié, non chiffré par défaut) |
| Dizaines d'agences SD-WAN, transit any-to-any | **Virtual WAN Standard** (hub managé, transit intégré) |
| Latence minimale entre deux tiers de VMs | **PPG + accelerated networking** (proches et sans commutateur logiciel) |
| PaaS joignable par IP privée, y compris depuis l'on-prem | **Private endpoint** + DNS Private Resolver (forwarder vers la zone publique) |
| Inspection TLS sortante, IDPS | **Azure Firewall Premium** (seul tier qui inspecte) |
| HTTP(S) mondial, WAF managé, cache | **Front Door Premium** (edge global, règles managées) |
| TCP/UDP dans plusieurs régions, IP fixe | **Global load balancer** (anycast L4, ex-cross-region) |

## Fiches détaillées par sujet
- [Cloud Adoption Framework et stratégies de migration](05-infra-migration-reseau/01-caf.md) — domaines de la fondation CAF, scénarios, rationalisation (Retire/Retain/Replace/Migrate), Rehost/Replatform/Refactor, Well-Architected Framework
- [Azure Migrate (Azure Catalyst)](05-infra-migration-reseau/02-azure-migrate.md) — appliance et découverte, dependency analysis agentless, business case, assessments, migration vers IaaS, App Service ou AVS
- [Migration des bases de données](05-infra-migration-reseau/03-bases.md) — choix de la cible, online/offline, MI link, DMS, LRS, réplication transactionnelle, objets à scripter, PostgreSQL
- [Migration des données non structurées](05-infra-migration-reseau/04-fichiers.md) — Storage Mover, AzCopy, Data Box, File Sync, calcul du temps de transfert
- [Connectivité : Internet, on-premises et performance](05-infra-migration-reseau/05-connectivite.md) — NAT Gateway, VPN Gateway, ExpressRoute, Virtual WAN, topologies, DNS hybride, optimisation des performances réseau
- [Sécurité réseau](05-infra-migration-reseau/06-securite.md) — NSG/ASG, Azure Firewall Basic/Standard/Premium, WAF, private endpoint vs service endpoint, Network Security Perimeter, DDoS
- [Load balancing](05-infra-migration-reseau/07-load-balancing.md) — Front Door, Application Gateway, Load Balancer (Global, Gateway), Traffic Manager, arbre de décision et combinaisons

## Ce qu'il faut maîtriser

### Cloud Adoption Framework et Well-Architected Framework
- **CAF 2026** = une **fondation** en 6 domaines (**Strategy**, **Planning**, **Architecture (Ready)** = Azure landing zone, puis en continu **Governance**, **Security**, **Management**) + des **scénarios** (Migration, Modernization, Cloud-native, AI…). Plus de méthodologie « Adopt » : *Adopt-Migrate* = scénario **Migration**, *Adopt-Innovate* = **Modernization / Cloud-native**.
- Deux décisions : la **rationalisation** (**Retire**, **Retain** + Azure Arc, **Replace** par un SaaS, **Migrate**), puis la **stratégie** (Rehost → Replatform → Refactor → Rearchitect → Rebuild, de la moins à la plus transformante).
- **WAF** (5 piliers : Reliability, Security, Cost Optimization, Operational Excellence, Performance Efficiency) juge **une charge** ; le **CAF** organise **l'adoption**. Outils : Well-Architected Review, Azure Advisor.
- Détail : [CAF et stratégies](05-infra-migration-reseau/01-caf.md).

### Évaluer et migrer avec Azure Migrate (Azure Catalyst)
- **Nom** : Azure Migrate a été renommé **Azure Catalyst** en **novembre 2026** ; la page produit dit « **Azure Catalyst (formerly Azure Migrate)** ». L'examen (compétences d'avril 2026) dit « Azure Migrate » : reconnaître les deux noms.
- **Appliance sans agent** (découverte continue configuration + performances) ; sinon Collector (réseau isolé), import CSV/RVTools, Azure Arc. **Business case** = TCO ; **assessments** = readiness, dimensionnement, coût ; **dependency analysis agentless** = vagues.
- Migration : VMware **agentless**, Hyper-V par **provider agents** sur l'hôte, physiques/AWS/GCP par **replication appliance** ; vSphere conservé tel quel → **Azure VMware Solution** ; ASP.NET en masse → **App Service**. DMA est retiré (16/07/2025).
- Détail : [Azure Migrate (Azure Catalyst)](05-infra-migration-reseau/02-azure-migrate.md).

### Migrer les bases de données
- **Cible d'abord** : fonctions d'instance (SQL Agent, cross-database, CLR) + peu d'administration → **SQL MI** ; accès à l'OS → **SQL Server sur VM** ; base isolée → **SQL Database**. **Mode ensuite** : offline (arrêt = durée de la copie) ou online (synchro continue + cutover court).
- Vers MI : **MI link** (plus faible downtime ; SQL 2016 SP3+ ; failback seulement depuis 2022/2025), LRS, DMS online/offline, RESTORE FROM URL. Vers SQL Database : **DMS offline seulement** ; online → **réplication transactionnelle** (ou Striim).
- **Logins, jobs SQL Agent, opérateurs, triggers serveur** : à scripter. Retirés : DMA, Azure Data Studio (28/02/2026), DMS (classic) (15/03/2026).
- Détail : [Migration des bases](05-infra-migration-reseau/03-bases.md).

### Migrer les données non structurées
- **Storage Mover** (NAS SMB/NFS, S3, managé, > 1 To) ; **AzCopy** (scripté, < 1 To par job) ; **File Sync** (garder un Windows Server comme cache) ; **Data Box** (hors ligne, 120 ou 525 To ; Disk ≈ 35 To, import seul ; Heavy retirée).
- `temps = volume (bits) ÷ débit utile` ; **1 To ≈ 22 h à 100 Mbit/s** ; utiliser 70–80 % du lien. Délai dépassé → **Data Box** puis **delta** en ligne.
- Détail et calculs : [Données non structurées](05-infra-migration-reseau/04-fichiers.md).

### Connectivité Internet et on-premises
- Sortie : **NAT Gateway** (recommandée). Nouveaux VNets (API publiée après le 31/03/2026) : sous-réseaux **privés par défaut** → sortie explicite obligatoire. IP publiques et LB **Basic** retirés le 30/09/2025.

| Critère | **VPN Gateway S2S** | **ExpressRoute** | **Virtual WAN** |
|---|---|---|---|
| Chemin | Internet, tunnel **IPsec chiffré** | **Circuit privé** (fournisseur ou Direct) | Hub **managé** : VPN, ER, P2S, transit |
| Débit | ≤ **10 Gbit/s** agrégés (VpnGw5AZ) | **50 Mbit/s → 10 Gbit/s** ; Direct **10/100/400 Gbit/s** | Selon les gateways du hub |
| SLA | Gateway seulement | Circuit (pas la gateway ni l'on-prem) | Hub |
| Chiffrement | Natif | **Pas par défaut** → MACsec (Direct) ou IPsec sur ER | IPsec sur ER possible |
| Cas | Budget serré, secours | Critique, « pas d'Internet », latence prévisible | Nombreuses branches, SD-WAN, any-to-any |

- Résilience ER : standard < **Metro** (high, 2 sites de la même ville) < **maximum** (2 circuits, 2 peering locations) ; VPN de secours déconseillé pour les charges critiques.
- **DNS des private endpoints** : une zone `privatelink.*` par service, créée **une fois dans le hub** et liée à tous les VNets ; depuis l'on-prem, forwarder conditionnel vers la **zone publique** (`database.windows.net`), qui cible l'**inbound endpoint** du **DNS Private Resolver**.
- Détail (SKU, Global Reach, FastPath, topologies) : [Connectivité](05-infra-migration-reseau/05-connectivite.md).

### Optimiser les performances réseau
- **Règle :** rapprocher (PPG, même zone, région proche des utilisateurs), court-circuiter (accelerated networking, FastPath), rester sur le backbone Microsoft (ExpressRoute, Front Door, Global load balancer) ; une région lointaine coûte 85 à 230 ms aller-retour. Détail : [Optimiser les performances réseau](05-infra-migration-reseau/05-connectivite.md#optimiser-les-performances-réseau).

### Sécurité réseau
- **NSG** (L3/L4, + ASG) ; **Azure Firewall** Basic / Standard (FQDN, web categories) / **Premium** (TLS sortant, IDPS) ; **WAF** L7 sur Front Door (règles managées = Premium) ou Application Gateway ; le **TLS entrant** se termine sur Application Gateway.
- **Private endpoint** (IP privée, joignable depuis l'on-prem) vs **service endpoint** (IP publique, pas depuis l'on-prem) ; **Network Security Perimeter** contre l'exfiltration entre PaaS ; **service endpoint policy** pour Storage ; **Route Server** pour le BGP avec des NVA.
- **DDoS Network Protection** (VNet, Rapid Response, cost protection) vs **DDoS IP Protection** (par IP, moins cher).
- Détail : [Sécurité réseau](05-infra-migration-reseau/06-securite.md).

### Répartition de charge et routage

| | **HTTP(S)** (L7) | **Non-HTTP(S)** (TCP/UDP) |
|---|---|---|
| **Global / multi-région** | **Front Door** (+ Application Gateway derrière si traitement L7 régional) | **Global load balancer** (ex-cross-region, anycast) ou **Traffic Manager** (DNS) |
| **Régional** | **Application Gateway** | **Load Balancer** |

- **Front Door Premium** = règles WAF managées, bot protection, Private Link vers l'origine. Retraits : Front Door (classic) le 31/03/2027, CDN Standard from Microsoft (classic) le 30/09/2027, Application Gateway v1 le 28/04/2026.
- Détail et combinaisons : [Load balancing](05-infra-migration-reseau/07-load-balancing.md).

### Autres mots-clés → réponse

| Mot-clé dans la question | Réponse probable |
|---|---|
| « estimer les économies », « TCO » | **Business case** Azure Migrate |
| « IP sortante statique », « épuisement SNAT » | **NAT Gateway** |
| « relier deux datacenters via Microsoft » | **ExpressRoute Global Reach** |
| « coût minimal », « connexion de secours » | **VPN S2S** |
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
      Un To par jour à 100 Mbit/s
    Connectivité
      NAT Gateway sortie
      VPN chiffré Internet
      ExpressRoute privé
      Virtual WAN Standard transit
      Performance PPG et SR-IOV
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
      Global LB anycast L4
      Traffic Manager DNS
```

## Cheat codes
- **« Rehost = Rapide, Replatform = Retouche, Refactor = Réécrit, Rearchitect = Repense, Rebuild = Recommence. »**
  Les 5 R dans l'ordre réel, du moins au plus transformant : le verbe dit ce qui change.
- **« Un To, un jour ; pas de tuyau, un camion. »**
  1 To ≈ 22 h à 100 Mbit/s ; si le réseau ne tient pas le délai, on expédie une Data Box.
- **« File Sync garde le serveur, Storage Mover le vide. »**
  File Sync = hybride durable avec cache local ; Storage Mover = migration puis abandon de la source.
- **« VPN = Internet chiffré, ExpressRoute = privé mais en clair. »**
  ExpressRoute ne chiffre pas par défaut : MACsec (Direct) ou IPsec par-dessus.
- **« Global Reach relie mes sites, FastPath accélère mes VNets. »**
  Global Reach = on-prem ↔ on-prem via Microsoft ; FastPath = contourner la gateway vers les VMs.
- **« Front Door ouvre la porte du monde, Application Gateway garde l'immeuble, Load Balancer aiguille les wagons, Traffic Manager tient l'annuaire. »**
  Global L7, régional L7, régional L4, DNS global : l'image donne la portée et la couche.
- **« Private endpoint = IP privée ; service endpoint = chemin privé vers une IP publique. »**
  Seul le private endpoint est joignable depuis l'on-prem et permet de couper l'accès public.
- **« Le forwarder vise la zone publique, la zone privatelink vit dans le hub. »**
  On-prem : forwarder conditionnel `database.windows.net` → inbound endpoint du DNS Private Resolver.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 6 domaines, 8 scénarios | Fondation CAF et scénarios (dont Migration) | Strategy → Planning → Ready, puis Govern, Secure, Manage |
| 4 dispositions, 5 stratégies | Retire/Retain/Replace/Migrate, puis les 5 R de migration | 3 R « on ne bouge pas » + Migrate |
| 5 piliers | Well-Architected Framework | Fiabilité, sécurité, coût, exploitation, performance |
| Novembre 2026 | Azure Migrate renommé Azure Catalyst | « formerly Azure Migrate » |
| 10 000 serveurs, 10 vCenter | Limite d'une appliance VMware | Au-delà : plusieurs appliances |
| 5 min | Relevé des connexions TCP (dépendances agentless) | |
| 16/07/2025 | Retrait de DMA | |
| 28/02/2026 | Retrait d'Azure Data Studio et de l'extension SQL Migration | |
| 15/03/2026 | Retrait de DMS (classic) pour SQL Server | |
| SQL 2016 SP3 | Version minimale pour MI link | Failback seulement 2022/2025 |
| 30 jours, SQL 2008 | Durée max d'un job LRS, source minimale LRS | |
| 1 To ≈ 22 h | Transfert à 100 Mbit/s (≈ 2,2 h à 1 Gbit/s) | « Un To, un jour » |
| 70–80 % | Taux d'utilisation réaliste d'un lien partagé | |
| 120 / 525 To | Data Box next-gen (import et export) | > 40 To |
| ~35 To | Data Box Disk : 5 disques de 8 To, import seulement | |
| 31/03/2026 | API après laquelle les nouveaux VNets ont des sous-réseaux privés | |
| 30/09/2025 | Retrait des IP publiques et du Load Balancer Basic | |
| 10 Gbit/s | Débit VPN agrégé max (VpnGw5AZ) | |
| 100 tunnels | Au-delà : Virtual WAN | |
| 50 Mbit/s → 10 Gbit/s | Circuits ExpressRoute via fournisseur | Direct : 10/100/400 Gbit/s |
| 4 000 → 10 000 | Routes private peering avec le Premium add-on | |
| ErGw3AZ / ErGwScale ≥ 10 | Gateways ER compatibles FastPath (ou Ultra Performance) | |
| < ~2 ms | Latence aller-retour visée entre zones d'une région | |
| 85 ms | P50 aller-retour West Europe → East US | 17 ms vers North Europe |
| 250 Mbit/s / 30 / 100 Gbit/s | Azure Firewall Basic / Standard / Premium | |
| 16 pairs BGP | Azure Route Server | |
| 28/04/2026 | Retrait d'Application Gateway v1 | |
| 31/03/2027 | Retrait de Front Door (classic) | |
| 30/09/2027 | Retrait d'Azure CDN Standard from Microsoft (classic) | |

## Pièges d'examen
- **Compter Retire, Retain et Replace parmi les stratégies de migration** : ce sont des dispositions de non-migration ; les stratégies de migration sont 5.
- **Traffic Manager pour du HTTP avec WAF ou cache** : il ne fait que du DNS → Front Door.
- **App Gateway pour du multi-région** : il est régional → Front Door (éventuellement devant des App Gateways).
- **WAF managé sur Front Door Standard** : les règles managées et la bot protection exigent **Premium**.
- **« Cross-region Load Balancer » vs « Global load balancer »** : même produit (Global tier du Load Balancer Standard) ; il n'accepte que des LB régionaux **publics** en backend.
- **ExpressRoute « chiffré »** : faux par défaut → MACsec (Direct) ou IPsec sur ER.
- **ExpressRoute Metro = résilience maximale** : non, c'est *high resiliency* ; maximum = deux circuits dans deux peering locations.
- **VPN de secours pour une charge critique sensible à la latence** : Microsoft le déconseille → second circuit ER.
- **FastPath avec n'importe quelle gateway** : non → Ultra Performance / ErGw3AZ / ErGwScale ≥ 10 unités.
- **VNet peering transitif** : non ; spoke-to-spoke → firewall/NVA dans le hub, Virtual WAN ou Virtual Network Manager.
- **Service endpoint pour un accès depuis l'on-prem** : ne marche pas → private endpoint (+ résolution DNS hybride).
- **PPG sur plusieurs zones** : impossible ; latence d'abord = PPG dans une zone, résilience d'abord = plusieurs zones.
- **Accelerated networking sur une seule VM** : le gain ne vaut que pour la VM qui l'active → l'activer aux deux extrémités.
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

**D1 — Azure Migrate (Azure Catalyst) : appliance + dependency analysis agentless + business case**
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

**B.** L'appliance Azure Migrate (Azure Catalyst depuis novembre 2026) fait la découverte **et** la **dependency analysis agentless** pour VMware : rien à installer sur les VMs.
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
Services: **Azure Front Door**, **Application Gateway**, **Azure Load Balancer**, **Traffic Manager**, **Global Load Balancer** (formerly cross-region Load Balancer).
1. Path-based routing and WAF for a web app hosted in a single region.
2. Global HTTP(S) entry point with caching and instant failover between regions.
3. Distribute UDP game traffic across VMs in one region, with zone redundancy.
4. Single static anycast IP in front of regional TCP load balancers in three regions.
5. DNS-based routing of non-HTTP traffic to the closest of several on-premises and Azure endpoints.

<details><summary>Réponse</summary>

1. **Application Gateway** : régional, L7, routage par chemin, WAF.
2. **Azure Front Door** : global, L7, CDN/cache, failover rapide entre régions.
3. **Azure Load Balancer** : régional, L4 TCP/UDP, zone-redundant.
4. **Global load balancer** (Global tier du Load Balancer Standard, ex-cross-region) : global, L4, IP anycast statique devant des LB régionaux publics.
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
C. Deploy Azure DNS Private Resolver with an inbound endpoint, and configure an on-premises conditional forwarder for blob.core.windows.net that targets the inbound endpoint
D. Configure ExpressRoute Microsoft peering
E. Deploy a NAT gateway on the VM subnets

<details><summary>Réponse</summary>

**A et C.**
- A : le **private endpoint** donne au compte une IP privée dans le VNet, joignable depuis l'on-prem via le private peering.
- C : sans résolution DNS hybride, l'on-prem résoudrait l'IP publique. Le **forwarder conditionnel** on-prem vise la **zone publique** `blob.core.windows.net` (pas `privatelink.blob.core.windows.net`) et pointe vers l'**inbound endpoint** du **DNS Private Resolver** ; celui-ci, dans un VNet lié à la Private DNS zone `privatelink.blob.core.windows.net`, interroge 168.63.129.16 et renvoie l'IP privée.
- Piège : « forwarder la zone privatelink » est la mauvaise réponse classique ; Microsoft exige le forwarder sur la zone publique.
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
<details><summary>Réponse</summary><b>Private endpoint</b> + Private DNS zone <code>privatelink.blob.core.windows.net</code> dans le hub, accès public désactivé ; pour l'on-prem, forwarder conditionnel vers la zone publique <code>blob.core.windows.net</code>, qui cible l'inbound endpoint du DNS Private Resolver.</details>

6. Une application multi-tiers sur VMs dans une seule région exige la latence la plus faible possible entre ses tiers. Que recommander, et à quel prix ?
<details><summary>Réponse</summary><b>Proximity placement group</b> + <b>accelerated networking</b> sur toutes les VMs. Prix : un PPG ne s'étend pas sur plusieurs zones, donc moins de résilience aux pannes de zone (et risque d'échec d'allocation).</details>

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
- Accelerated networking : https://learn.microsoft.com/en-us/azure/virtual-network/accelerated-networking-overview
- Proximity placement groups : https://learn.microsoft.com/en-us/azure/virtual-machines/co-location
- Latence entre régions (P50) : https://learn.microsoft.com/en-us/azure/networking/azure-network-latency
- Global load balancer (ex-cross-region) : https://learn.microsoft.com/en-us/azure/load-balancer/cross-region-overview
