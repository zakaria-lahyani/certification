# Connectivité : Internet, on-premises et performance réseau — AZ-305
> Fiche détaillée du sujet « Connectivité » de la mind map de [05 — Infrastructure : migrations et réseau](../05-infra-migration-reseau.md). Domaine officiel : **Design infrastructure solutions (30–35 %)** → *Design network solutions* → « Recommend a connectivity solution that connects Azure resources to the internet », « … to on-premises networks » et « Recommend a solution to optimize network performance ».

## L'essentiel en 5 lignes
- Choisir le chemin selon l'exigence : sortie Internet explicite (NAT Gateway), Internet chiffré (VPN), privé et prévisible (ExpressRoute), nombreuses branches (Virtual WAN).
- Nouveaux VNets (API postérieure au 31/03/2026) : sous-réseaux privés par défaut ; prévoir une sortie explicite, idéalement NAT Gateway, sinon pas de Windows Update.
- VPN S2S : tunnel IPsec sur Internet, jusqu'à 10 Gbit/s agrégés (VpnGw5AZ), SLA sur la gateway seulement ; au-delà de 100 tunnels → Virtual WAN.
- ExpressRoute : circuit privé, latence prévisible, non chiffré par défaut ; résilience standard < Metro < maximum (deux circuits, deux peering locations).
- Performance : rapprocher (PPG, zone), court-circuiter (accelerated networking, FastPath) et rester sur le backbone Microsoft (Front Door, Global load balancer).

## Sortie Internet : NAT Gateway et alternatives
### Les méthodes de sortie et leur priorité

| Méthode | Usage | Remarque |
|---|---|---|
| **NAT Gateway** | Sortie de tout un sous-réseau, IP statiques, SNAT à grande échelle | **Recommandée** ; aucune route à configurer |
| Load Balancer Standard + **outbound rules** | Sortie des VMs d'un pool backend | Allocation SNAT manuelle, risque d'épuisement |
| **IP publique Standard** sur la NIC | VM qui doit aussi être joignable | Expose la VM, multiplie les IP |
| **Azure Firewall / NVA** via UDR 0.0.0.0/0 | Sortie **filtrée** et journalisée | Inspection (voir [06 — Sécurité](06-securite.md)) ; on peut associer une NAT Gateway au sous-réseau du firewall |
| Default outbound access | Implicite, IP Microsoft qui peut changer | À **remplacer** ; désactivé par défaut sur les nouveaux VNets |

- **Sous-réseaux privés par défaut** : avec les versions d'API publiées **après le 31/03/2026**, les **nouveaux VNets** ont `defaultOutboundAccess = false` ; les VNets existants ne changent pas. Sans méthode de sortie explicite, les VMs n'ont **ni Windows Update ni activation Windows**.

Ordre de précédence pour les nouvelles connexions : **UDR vers NVA / gateway** > **NAT Gateway** > IP publique d'instance > outbound rules du LB > route système vers Internet.

### NAT Gateway : chiffres et limites

| | **Standard** | **StandardV2** |
|---|---|---|
| Zones | **Zonale** (une zone, ou « No zone ») | **Zone-redundant** |
| Débit | 50 Gbit/s | 100 Gbit/s |
| IP | 16 IPv4 | 16 IPv4 + 16 IPv6 |
| IP publiques compatibles | Standard | StandardV2 uniquement |
| Extras | — | Flow logs, NAT64, pas de cooldown des ports |

- Sortie **uniquement** : aucune connexion entrante non sollicitée. TCP, UDP, ICMP echo.
- Idle timeout TCP par défaut **4 min**, jusqu'à **120 min** ; UDP fixe à 4 min.
- **Une seule NAT Gateway par sous-réseau** ; une NAT Gateway ne couvre **qu'un VNet** (hub-and-spoke : la placer sur le sous-réseau du firewall du hub).
- Incompatible avec les ressources **Basic** (IP publiques et LB Basic, retirés le **30/09/2025**) ; interdite dans le GatewaySubnet et le sous-réseau d'une SQL MI.
- Pas d'upgrade Standard → StandardV2 : recréer. Même prix pour les deux SKU.

### Entrée depuis Internet

| Besoin | Service |
|---|---|
| HTTP(S) global, WAF, cache, accélération | **Front Door** |
| HTTP(S) régional, WAF, routage par URL | **Application Gateway** WAF v2 (v1 retirée le 28/04/2026) |
| TCP/UDP régional | **Load Balancer Standard** public |
| RDP/SSH sans IP publique sur les VMs | **Azure Bastion** |

Détail et arbre de décision : [07 — Load balancing](07-load-balancing.md).

## VPN Gateway : tunnel chiffré sur Internet
### Choisir le SKU

| SKU (recommandés : AZ) | Tunnels S2S | P2S IKEv2/OpenVPN | Débit agrégé | BGP |
|---|---|---|---|---|
| **Basic** | 10 | IKEv2 seulement (pas OpenVPN) | 100 Mbit/s | Non |
| VpnGw1AZ (Gen1) | 30 | 250 | 650 Mbit/s | Oui |
| VpnGw2AZ (Gen2) | 30 | 500 | 1,25 Gbit/s | Oui |
| VpnGw3AZ (Gen2) | 30 | 1 000 | 2,5 Gbit/s | Oui |
| VpnGw4AZ (Gen2) | 100 | 5 000 | 5 Gbit/s | Oui |
| **VpnGw5AZ** (Gen2) | 100 | 10 000 | **10 Gbit/s** | Oui |

- Les SKU non-AZ (VpnGw1–5) **migrent vers les SKU AZ** et ne doivent plus servir aux nouvelles gateways ; une nouvelle gateway exige une **IP publique Standard**.
- **Basic** : dev/test uniquement, pas de BGP, pas d'active-active, pas de coexistence ExpressRoute, pas de RADIUS ni d'IPv6, configurable seulement en PowerShell/CLI.
- Le débit **par tunnel** est bien inférieur à l'agrégat (ex. ~2,3 Gbit/s max par tunnel en GCMAES256).
- **Plus de 100 tunnels S2S** → **Virtual WAN**.

### Concevoir pour la disponibilité
- **Active-active** : 2 instances, 2 tunnels ; avec **deux équipements on-prem** → plus de point unique de défaillance (recommandation Architecture Center).
- **Zone-redundant** (SKU AZ) : survit à la perte d'une zone.
- SLA : **99,9 %** au minimum (plus selon le SKU), **sur la gateway seulement**, pas sur le chemin Internet.
- **Point-to-Site** : utilisateurs isolés (OpenVPN, IKEv2, SSTP), authentification **Microsoft Entra ID**, certificats ou RADIUS.

## ExpressRoute : circuit privé
### Modèles et options

| Élément | À retenir |
|---|---|
| Modèles de connexion | CloudExchange co-location, Ethernet point à point, **any-to-any (IP VPN)**, **ExpressRoute Direct** |
| Couche | **Layer 3**, routage **BGP**, deux connexions vers deux MSEE (redondance intégrée) |
| Débits (fournisseur) | 50, 100, 200, 500 Mbit/s, 1, 2, 5, **10 Gbit/s** ; augmentation sans couper |
| **ExpressRoute Direct** | Ports doubles **10, 100 ou 400 Gbit/s**, **isolation physique**, **MACsec** |
| **Private peering** | Vers les VNets (IP privées) |
| **Microsoft peering** | Vers Microsoft 365 et les **endpoints publics** des PaaS |
| Portée **Standard** | Toutes les régions de la **zone géopolitique** |
| **Premium add-on** | Toutes les régions du monde (hors clouds nationaux), routes private peering **4 000 → 10 000**, plus de liens VNet (10 → davantage) |
| **Local SKU** | Transfert de données **inclus** dans le prix du port, vers la ou les régions proches de la peering location |
| Facturation | **Unlimited** (tout inclus) ou **Metered** (sortant facturé au Go) |
| **Global Reach** | Relier **deux sites on-prem** entre eux via leurs circuits et le backbone Microsoft |
| **FastPath** | Le trafic **contourne la gateway** vers les VMs |

### Chiffrement
- Private peering **non chiffré** par défaut.
- **MACsec** (couche 2) sur **ExpressRoute Direct** ; **IPsec sur ExpressRoute** (couche 3, ex. dans Virtual WAN) pour un chiffrement de bout en bout.

### Résilience

| Modèle | Architecture | Usage |
|---|---|---|
| **Standard resiliency** | 1 circuit, 2 connexions sur **1 peering location** (*single-homed*) | Non recommandé pour les charges métier ; plus déployable dans certains emplacements où le fournisseur propose Metro |
| **High resiliency = ExpressRoute Metro** | 1 circuit réparti sur **2 sites de la même métropole** | Critique **dans une région** ; même coût que standard |
| **Maximum resiliency** | **2 circuits dans 2 peering locations** distinctes | Recommandé par le WAF pour le *mission-critical* |

- Gateways **zone-redundant** (ErGw1AZ/2AZ/3AZ, ErGwScale) recommandées ; migration guidée depuis les SKU non-AZ.
- **BFD** pour détecter plus vite les pannes de lien ; connexions du circuit en **active-active**.
- **VPN S2S de secours** (coexistence) possible, mais **déconseillé** pour les charges sensibles à la latence, critiques ou gourmandes en bande passante → ER multi-site.
- DR régional : circuits dans plusieurs peering locations **et** régions, gateway dans la région de secours.

### Gateways ExpressRoute

| SKU | Débit | Circuits max | FastPath |
|---|---|---|---|
| Standard / **ErGw1AZ** | 1 Gbit/s | 4 | Non |
| HighPerformance / **ErGw2AZ** | 2 Gbit/s | 8 | Non |
| UltraPerformance / **ErGw3AZ** | 10 Gbit/s | 16 | **Oui** |
| **ErGwScale** | 1 Gbit/s par unité (1 à 40 unités) | 4 / 8 / 16 selon les unités | Oui dès **10 unités** |

- **GatewaySubnet** : **/27 ou plus** (/26 pour 16 circuits) ; ni NSG, ni UDR 0.0.0.0/0 dessus.
- 4 circuits max depuis la **même** peering location vers un même VNet.
- Le débit réel = min(circuit, gateway, équipements on-prem).

### FastPath
- Prérequis : **Ultra Performance**, **ErGw3AZ** ou **ErGwScale ≥ 10 unités** (ou gateway Virtual WAN ≥ 5 unités, activé par défaut pour Direct).
- Circuits fournisseur : FastPath vers le **hub** (IPv4). **ExpressRoute Direct uniquement** : peering vers les spokes (même région), **UDR**, IPv6, **private endpoints / Private Link** (GA limitée sur inscription).
- Non supporté : ILB et PaaS dans les spokes, Azure Firewall ou DNS Private Resolver dans un spoke (le trafic repasse par la gateway).

### VPN, ExpressRoute ou SD-WAN partenaire ?

| Critère | **VPN S2S** | **ExpressRoute** | **SD-WAN / IPsec partenaire (NVA)** |
|---|---|---|---|
| Chemin | Internet, IPsec | Circuit privé | Overlay sur Internet ou privé |
| Débit | ≤ 10 Gbit/s agrégés | ≤ 10 Gbit/s (fournisseur), 400 Gbit/s (Direct) | Selon l'appliance |
| Latence | Variable | **Prévisible** | Variable |
| SLA | Gateway seulement | **Circuit** (pas la gateway ni l'on-prem) | Celui du fournisseur ; la plateforme ne couvre pas l'NVA |
| Mise en place | Heures | Semaines (fournisseur) | Intégration complexe |
| Cas | Trafic léger, budget, secours | Critique, gros volumes, « pas d'Internet » | Garder une pile réseau existante |

## Virtual WAN et topologies

| Type | Configurations disponibles |
|---|---|
| **Basic** | **Site-to-site VPN only** (pas de scale units ajustables) |
| **Standard** | ExpressRoute, **User VPN (P2S)**, VPN S2S, **transit inter-hubs et VNet-to-VNet** via le hub, **Azure Firewall**, **NVA** dans le hub |

- Hub = **VNet managé par Microsoft** ; les VNets n'ont plus besoin de leur propre gateway ; un VNet ne se connecte qu'à **un** hub.
- Hubs d'un même Virtual WAN Standard en **full mesh** → transit **any-to-any** sur le backbone.
- **Router** de hub : jusqu'à **50 Gbit/s** agrégés ; 2 000 VMs par défaut (ajustable par *hub infrastructure units*).
- Transit **VPN ↔ ExpressRoute** (branche ↔ siège) avec le flag *branch-to-branch*.
- Partenaires **SD-WAN** : automatisation de la connexion des branches ; VPN jusqu'à 20 Gbit/s agrégés par hub.
- **Secured virtual hub** : Azure Firewall géré par **Firewall Manager** ; *routing intent* pour forcer Internet et le trafic privé par le firewall.
- **IPsec sur ExpressRoute** pour chiffrer le trafic ER dans le hub.
- Intégration avec **Azure Virtual Network Manager** pour rattacher de nombreux VNets à un hub.

### Topologies

| Topologie | Points forts | Limites |
|---|---|---|
| **VNet peering** | Faible latence, backbone Microsoft, pas de gateway | **Non transitif** |
| **Hub-and-spoke** classique | Contrôle fin (gateway, firewall, NVA dans le hub, **gateway transit**, UDR) | Plus d'administration, transit à construire |
| **Virtual WAN** | Transit managé, nombreuses branches, multi-régions | Moins de contrôle fin du hub |
| **Azure Virtual Network Manager** | Topologies hub-spoke ou **mesh** et security admin rules à grande échelle | Outil de gestion, pas un chemin de données |

- Prérequis AZ-104 : [peering](../../../04-az-104/topics/04-reseau/02-peering.md), [routage UDR](../../../04-az-104/topics/04-reseau/03-routage-udr.md).
- NVA qui doit échanger des routes en **BGP** avec le VNet → **Azure Route Server** (voir [06 — Sécurité](06-securite.md)).

## DNS hybride et private endpoints
- Résolution depuis l'on-prem : **Azure DNS Private Resolver** (*inbound endpoint*) dans un VNet lié aux **Private DNS zones**, qui interroge **168.63.129.16**.
- Le **forwarder conditionnel** on-prem vise la **zone publique** du service (ex. `database.windows.net`), **pas** `privatelink.database.windows.net`.
- Hub-and-spoke : **une seule zone par nom** (`privatelink.blob.core.windows.net`…), créée une fois dans le hub (dans une landing zone : l'abonnement **Connectivity**) et **liée à tous les VNets** qui ont des clients ; plusieurs zones du même nom = fusion manuelle des enregistrements.
- Le **private DNS zone group** du private endpoint crée et supprime les enregistrements A automatiquement (jusqu'à 5 zones par groupe) ; dans les Azure landing zones, une **Azure Policy DINE** (*DeployIfNotExists*) l'ajoute à chaque private endpoint.
- Alternative sans resolver : forwarder DNS sur VM ou **DNS proxy d'Azure Firewall**.
- Prérequis : [DNS](../../../04-az-104/topics/04-reseau/06-dns.md) et [accès privé](../../../04-az-104/topics/04-reseau/05-acces-prive.md).

## Optimiser les performances réseau
**Principe** : la latence vient de la **distance** et du nombre d'**intermédiaires**. On la réduit en **rapprochant** les ressources (placement, région), en **court-circuitant** les équipements logiciels (accelerated networking, FastPath) et en restant sur le **backbone Microsoft** plutôt que sur Internet (ExpressRoute, Front Door, Global load balancer).

### Entre VMs : accelerated networking
- Active le **SR-IOV** : le trafic arrive directement dans la VM, sans passer par l'hôte ni son commutateur virtuel ; la carte réseau applique **en matériel** les mêmes politiques (NSG, ACL, isolation).
- Gains : **latence plus faible**, plus de paquets par seconde, **moins de jitter**, **moins de CPU** consommé par le réseau.
- Tailles : la plupart des VMs **généralistes** et **optimisées calcul** à **2 vCPU ou plus** (4 vCPU ou plus si hyperthreading) ; Windows Server 2016 et suivants, distributions Linux approuvées.
- Le gain ne vaut que pour la VM qui l'active : l'activer sur **les VMs aux deux extrémités**, idéalement dans le **même VNet** (effet minime entre VNets ou vers l'on-prem).
- Activation sur une VM existante seulement quand elle est **arrêtée (désallouée)**.

### Placement : proximity placement group et zones
- **Proximity placement group (PPG)** : regroupement logique qui **colocalise** VMs, availability sets et scale sets dans le **même datacenter** ; il peut réunir plusieurs tiers (ex. back-end série M et front-end série D).
- Une **zone** peut couvrir plusieurs datacenters : la même zone rapproche, le PPG rapproche davantage. Pour la latence la plus basse : **PPG + accelerated networking**.
- Entre zones d'une région : objectif Microsoft d'un aller-retour **< ~2 ms**, transfert **gratuit** entre zones.
- **Compromis** : un PPG **ne s'étend pas sur plusieurs zones**. Latence prioritaire → PPG dans **une** zone ; résilience prioritaire → VMs réparties sur **plusieurs zones**.
- Risque d'**échec d'allocation** (*OverconstrainedAllocationRequest*) : déclarer les tailles prévues avec le paramètre **intent** (et éventuellement une zone), ou déployer toutes les tailles dans un même modèle.

### On-premises ↔ Azure : VPN, ExpressRoute ou FastPath ?

| Situation | Choix | Pourquoi |
|---|---|---|
| Débit modeste, budget serré | **VPN S2S** | Internet : latence variable ; ≤ 10 Gbit/s agrégés, bien moins par tunnel |
| Latence prévisible, débit élevé et constant | **ExpressRoute** | Circuit privé ; débit réel = min(circuit, gateway, équipements on-prem) |
| La gateway ER devient le goulot vers les VMs | **FastPath** | Le trafic contourne la gateway ; exige Ultra Performance, ErGw3AZ ou ErGwScale ≥ 10 unités |
| Plus de 10 Gbit/s, isolation physique | **ExpressRoute Direct** | Ports 10, 100 ou 400 Gbit/s |
| Trafic entre VNets Azure | **VNet peering** | Chemin le plus direct, sans gateway ni transit par le circuit ER |

- FastPath sur circuit fournisseur : vers le **hub** seulement ; peering vers les spokes, UDR et private endpoints via FastPath = **ExpressRoute Direct**. Les ILB et PaaS des spokes repassent par la gateway.

### Utilisateurs Internet : Front Door et CDN
- **Front Door** : IP **anycast**, connexion au **point de présence le plus proche**, **split TCP**, **cache** des contenus statiques (CDN intégré), compression, puis **backbone Microsoft** vers l'origine ; routage vers l'origine à la plus faible latence.
- Le CDN de Microsoft est désormais **Front Door Standard/Premium** : **Azure CDN Standard from Microsoft (classic)** est retiré le **30/09/2027**.
- HTTP(S) uniquement ; il n'accélère pas le trafic entre VMs.

### Plusieurs régions : Global load balancer et Traffic Manager
- **Global load balancer** (Global tier du Load Balancer Standard, ex-*cross-region*) : IP **anycast** statique ; le flux entre dans la **région participante la plus proche**, traverse le backbone vers le LB régional le plus proche (**géo-proximité**), failover sans DNS (sonde toutes les 5 s). L4, TCP/UDP.
- **Traffic Manager Performance** : DNS ; renvoie l'endpoint à la plus faible latence mesurée depuis le **résolveur DNS** du client ; failover dépendant du TTL.
- Détail : [07 — Load balancing](07-load-balancing.md).

### Latence inter-région : ordres de grandeur
Valeurs P50 aller-retour publiées par Microsoft (jeu de données du 30/07/2026, valeurs directionnelles) :

| Trajet | Latence P50 aller-retour |
|---|---|
| Entre zones d'une même région | < ~2 ms (objectif) |
| France Central → West Europe | 13 ms |
| West Europe → North Europe | 17 ms |
| West Europe → East US | 85 ms |
| West Europe → Southeast Asia | 169 ms |
| West Europe → Japan East | 233 ms |

- Déployer **près des utilisateurs**, ou servir les utilisateurs lointains par Front Door (edge).
- Garder les tiers « bavards » (application ↔ base) **dans la même région** : quelques dizaines de ms par appel, multipliées par des centaines d'appels, ruinent le temps de réponse.
- Réplication **synchrone** entre zones (≈ 2 ms) ; **asynchrone** entre régions (dizaines à centaines de ms).

### Mesurer et diagnostiquer
- **Network Watcher** et **Connection Monitor** : latence, pertes, chemin ; test de latence VM à VM dans son abonnement. Voir [08 — Network Watcher](../../../04-az-104/topics/04-reseau/08-network-watcher.md).

### Décision : besoin de performance → solution

| Besoin | Solution | Pourquoi |
|---|---|---|
| Latence et jitter réduits, plus de débit et moins de CPU sur une VM | **Accelerated networking** (SR-IOV) | Contourne le commutateur virtuel de l'hôte |
| Latence minimale **entre VMs** d'une même charge | **Proximity placement group** + accelerated networking | Colocalisation physique |
| Utilisateurs mondiaux, contenu statique et dynamique | **Front Door** | Edge, cache, split TCP, anycast |
| Diriger vers la région la plus proche, TCP/UDP | **Global load balancer** (anycast L4) ou **Traffic Manager** Performance (DNS) | Backbone ou résolution DNS |
| Débit on-prem élevé et constant | **ExpressRoute** (+ **FastPath**, Direct) | Circuit dédié, contournement de la gateway |
| Communication entre VNets | **VNet peering** | Chemin le plus direct |
| Diagnostiquer latence et pertes | **Network Watcher**, Connection Monitor | Mesure de bout en bout |

## Mise en œuvre en ligne de commande (approfondissement)
### Sortie explicite par NAT Gateway
```bash
# Sortie explicite d'un sous-réseau privé par NAT Gateway
az network public-ip create -g rg-app -n pip-natgw --sku Standard
az network nat gateway create -g rg-app -n natgw-app \
  --public-ip-addresses pip-natgw --idle-timeout 10
az network vnet subnet update -g rg-app --vnet-name vnet-app -n snet-web \
  --nat-gateway natgw-app --default-outbound false
```

### VPN Gateway zone-redundant en active-active
```bash
# Gateway VPN zone-redundant en active-active (deux IP publiques Standard)
az network vnet-gateway create -g rg-conn -n vpngw-hub --vnet vnet-hub \
  --gateway-type Vpn --vpn-type RouteBased --sku VpnGw2AZ \
  --vpn-gateway-generation Generation2 --public-ip-addresses pip-vpn1 pip-vpn2
```

### Circuit et gateway ExpressRoute
```bash
# Circuit 1 Gbit/s et gateway ER zone-redundante
az network express-route create -g rg-conn -n er-paris --bandwidth 1000 \
  --peering-location "Paris" --provider "Equinix" \
  --sku-family MeteredData --sku-tier Standard
az network vnet-gateway create -g rg-conn -n ergw-hub --vnet vnet-hub \
  --gateway-type ExpressRoute --sku ErGw1AZ
```

## Tableaux de comparaison / de décision

| Exigence | Réponse |
|---|---|
| IP sortante statique, épuisement SNAT | **NAT Gateway** |
| Nouveau VNet, VMs sans accès à Windows Update | Ajouter une sortie explicite (**NAT Gateway**) |
| Connexion chiffrée bon marché, quelques sites | **VPN S2S** (SKU AZ, active-active) |
| Privé, latence prévisible, SLA | **ExpressRoute** |
| 40 Gbit/s, isolation physique, chiffrement couche 2 | **ExpressRoute Direct 100 Gbit/s + MACsec** |
| Résister à la perte d'un site de peering | **ExpressRoute Metro** |
| Résilience **maximale** | **2 circuits dans 2 peering locations** |
| Atteindre des régions hors zone géopolitique | **Premium add-on** |
| Relier deux datacenters via Microsoft | **Global Reach** |
| Contourner la gateway ER vers les VMs | **FastPath** (ErGw3AZ / ErGwScale ≥ 10) |
| Dizaines de branches SD-WAN, transit any-to-any | **Virtual WAN Standard** |
| > 100 tunnels S2S | **Virtual WAN** |
| Résoudre un private endpoint depuis l'on-prem | **DNS Private Resolver** + forwarder vers la zone publique |
| Latence minimale entre deux tiers de VMs | **PPG** + **accelerated networking** |

## Pièges d'examen
- **ExpressRoute chiffré par défaut** : faux → MACsec (Direct) ou IPsec sur ER.
- **Metro = maximum resiliency** : non, c'est *high resiliency* ; maximum = deux circuits dans deux peering locations.
- **VPN de secours** pour une charge critique sensible à la latence : déconseillé → second circuit ER.
- **FastPath avec ErGw1AZ** : non → Ultra Performance / ErGw3AZ / ErGwScale ≥ 10 unités.
- **Virtual WAN Basic** avec ExpressRoute, P2S ou Firewall : il faut **Standard** ; pas de retour Standard → Basic.
- **VNet peering transitif** : non → hub avec firewall/NVA, Virtual WAN ou Virtual Network Manager.
- **Microsoft peering** pour joindre des IP privées : non, il vise les endpoints **publics** ; VNets = private peering.
- **NAT Gateway Standard zone-redundant** : non, elle est zonale ; zone-redundant = StandardV2.
- Forwarder conditionnel vers `privatelink.*` : faux, il vise la zone publique.
- **Accelerated networking sur une seule VM** : le gain ne vaut que pour la VM qui l'active → l'activer aux deux extrémités.
- **PPG réparti sur plusieurs zones** : impossible ; latence d'abord = PPG dans une zone, résilience d'abord = plusieurs zones.
- **Front Door ou FastPath pour accélérer le trafic entre VMs d'un VNet** : non → PPG + accelerated networking.
- Oublier la sortie Internet d'un nouveau VNet créé après le 31/03/2026 (API récente).

## Questions flash
1. Quelle est la méthode de sortie Internet recommandée par Microsoft ?
<details><summary>Réponse</summary>

**NAT Gateway** associée au sous-réseau.
</details>

2. Que change l'API publiée après le 31/03/2026 pour les nouveaux VNets ?
<details><summary>Réponse</summary>

Sous-réseaux **privés par défaut** (`defaultOutboundAccess = false`) : il faut une méthode de sortie explicite ; les VNets existants ne changent pas.
</details>

3. Débit agrégé maximal d'une VPN Gateway ?
<details><summary>Réponse</summary>

**10 Gbit/s** (VpnGw5AZ).
</details>

4. Que couvre le SLA d'une VPN Gateway ?
<details><summary>Réponse</summary>

La **gateway** seulement, pas le chemin Internet.
</details>

5. Différence entre private peering et Microsoft peering ?
<details><summary>Réponse</summary>

Private peering → **VNets** (IP privées) ; Microsoft peering → **Microsoft 365** et endpoints **publics** des services PaaS.
</details>

6. Que fait ExpressRoute Global Reach ?
<details><summary>Réponse</summary>

Il relie **deux sites on-prem** entre eux par leurs circuits ExpressRoute via le backbone Microsoft.
</details>

7. Que donne le Premium add-on ?
<details><summary>Réponse</summary>

Accès à toutes les régions hors zone géopolitique, routes private peering **4 000 → 10 000**, plus de liens VNet.
</details>

8. Quelles gateways permettent FastPath ?
<details><summary>Réponse</summary>

**Ultra Performance**, **ErGw3AZ**, **ErGwScale ≥ 10 unités** (et gateway Virtual WAN ≥ 5 unités).
</details>

9. Que permet Virtual WAN Basic ?
<details><summary>Réponse</summary>

**Uniquement du VPN site-to-site**.
</details>

10. Vers quelle zone pointe le forwarder conditionnel on-prem pour un private endpoint SQL ?
<details><summary>Réponse</summary>

La zone **publique** `database.windows.net`, vers l'inbound endpoint du DNS Private Resolver.
</details>

11. Deux tiers de VMs d'une application de trading doivent communiquer avec la latence la plus faible. Quelles deux mesures ?
<details><summary>Réponse</summary>

**Proximity placement group** (même datacenter) + **accelerated networking** (SR-IOV) sur les VMs des deux tiers.
</details>

12. Ordre de grandeur de la latence aller-retour West Europe → East US, et entre deux zones d'une région ?
<details><summary>Réponse</summary>

Environ **85 ms** (P50 publié par Microsoft) ; **< ~2 ms** entre zones d'une même région.
</details>

## Points non confirmés
- Valeurs chiffrées du SLA ExpressRoute selon le niveau de résilience (standard, Metro, maximum) : annoncées par Azure Updates en juin 2024, non relues sur la page SLA officielle. Le corps de la fiche s'en tient à la règle sûre : le SLA porte sur le **circuit**.

## Sources
- https://learn.microsoft.com/en-us/azure/virtual-network/ip-services/default-outbound-access — sous-réseaux privés par défaut après le 31/03/2026, méthodes explicites
- https://learn.microsoft.com/en-us/azure/nat-gateway/nat-overview — SKU Standard / StandardV2, précédence, limites
- https://learn.microsoft.com/en-us/azure/vpn-gateway/about-gateway-skus — SKU VPN, tunnels, débits, Basic
- https://learn.microsoft.com/en-us/azure/architecture/reference-architectures/hybrid-networking/hybrid-connectivity-options — VPN vs ExpressRoute vs SD-WAN, SLA, active-active
- https://learn.microsoft.com/en-us/azure/expressroute/expressroute-introduction — modèles, débits, Direct, Premium, Local, Global Reach
- https://learn.microsoft.com/en-us/azure/expressroute/design-architecture-for-resiliency — standard / Metro / maximum, VPN de secours
- https://learn.microsoft.com/en-us/azure/expressroute/expressroute-about-virtual-network-gateways — SKU de gateways ER, GatewaySubnet
- https://learn.microsoft.com/en-us/azure/expressroute/about-fastpath — FastPath, prérequis, limites
- https://learn.microsoft.com/en-us/azure/virtual-wan/virtual-wan-about — Basic vs Standard, router 50 Gbit/s, transit
- https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-dns-integration — DNS des private endpoints, forwarder vers la zone publique
- https://learn.microsoft.com/en-us/azure/virtual-network/ip-services/public-ip-basic-upgrade-guidance — retrait des IP publiques Basic (30/09/2025)
- https://learn.microsoft.com/en-us/azure/virtual-network/accelerated-networking-overview — accelerated networking : SR-IOV, gains, tailles, VM désallouée, deux extrémités
- https://learn.microsoft.com/en-us/azure/virtual-machines/co-location — proximity placement groups : colocalisation, intent, pas de multi-zones, PPG + accelerated networking
- https://learn.microsoft.com/en-us/azure/reliability/availability-zones-overview — latence inter-zones < ~2 ms, transfert inter-zones gratuit
- https://learn.microsoft.com/en-us/azure/networking/azure-network-latency — latences P50 aller-retour entre régions (données du 30/07/2026)
- https://learn.microsoft.com/en-us/azure/load-balancer/cross-region-overview — Global load balancer (ex-cross-region) : anycast, géo-proximité, sonde 5 s
