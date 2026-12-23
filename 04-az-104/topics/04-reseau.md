# 4. Réseau virtuel — 15–20 %
> AZ-104 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-04)

*Fiche vérifiée le 21/12/2026 sur Microsoft Learn. Guide d'étude : compétences au **17 avril 2026** (toujours en vigueur ; page mise à jour le 30/11/2026, aucun changement sur ce domaine). Quand deux pages Microsoft se contredisent, la fiche détaillée le signale dans « Points non confirmés ».*

## Le principe
- **En une phrase :** chaque paquet suit trois décisions : le **DNS** choisit l'IP, la **route** choisit le chemin, le **NSG** autorise ou refuse le passage.
- **L'image à retenir :** le VNet est une ville privée. Les sous-réseaux sont ses quartiers, les UDR des déviations, les NSG des vigiles : en entrant, celui du quartier (sous-réseau) puis celui de l'appartement (NIC) ; en sortant, l'inverse. Le peering est un pont vers la ville d'en face, jamais plus loin (pas de transit).
- **La question à se poser à l'examen :** la panne ou le besoin porte-t-il sur le **nom** (DNS, zone liée), le **chemin** (route, peering non transitif) ou le **filtrage** (NSG, sonde) ? Ensuite, choisir l'option la plus simple et la moins chère qui répond exactement à l'énoncé.

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| « Spoke1 et spoke2, appairés au hub, ne se joignent pas » | NVA ou Azure Firewall dans le hub + UDR + IP forwarding, ou peering direct (le peering n'est pas transitif) |
| « Les spokes doivent joindre l'on-prem par la passerelle du hub » | *Allow gateway transit* côté hub + *Use remote gateways* côté spoke |
| « Accès à un PaaS depuis l'on-prem » ou « accès public désactivé » | **Private endpoint** + zone `privatelink.*` liée (IP privée, joignable par VPN/ER) |
| « Sécuriser gratuitement un compte Storage pour un sous-réseau » | **Service endpoint** + virtual network rule (le service garde son IP publique) |
| « RDP/SSH sans IP publique sur les VM » | Bastion : Developer (gratuit, 1 VM), Basic (peering), Standard (client natif), Premium (enregistrement) |
| « Quelle règle NSG bloque ce flux ? » | **IP flow verify** ; pour un VMSS ou de l'ICMP : NSG diagnostics |
| « Où part ce paquet ? » | **Next hop** + routes effectives de la NIC (routage, pas filtrage) |
| « Nouvelle VM d'un VNet déployé avec une version d'API postérieure au 31/03/2026, sans accès Internet » | **NAT gateway** sur le sous-réseau (sous-réseau privé par défaut ; c'est la version d'API qui compte, pas l'année du VNet) |
| « Routage par URL, TLS, WAF » | Application Gateway ; TCP/UDP régional : Load Balancer Standard |
| « Deux NVA en haute dispo, tous les ports » | ILB Standard + règle **HA ports**, UDR vers l'IP frontale |
| « `contoso.com` (apex) vers Front Door ou une IP publique » | **Alias record** (un CNAME est interdit à l'apex) |
| « Les VM de deux VNets doivent se résoudre par nom » | Zone DNS privée **liée aux deux VNets** (le DNS Azure ne traverse pas le peering) |
| « Tous les backends du LB sont unhealthy » | Port et chemin de la sonde, puis NSG qui doit laisser passer `AzureLoadBalancer` |
| « Sondes du LB saines, mais les clients n'arrivent pas jusqu'aux VM » | **NSG** : autoriser le port applicatif depuis la source des clients (`Internet` ou plage on-prem) ; la règle 65001 ne laisse passer que la sonde |
| « L'on-prem doit résoudre une zone DNS privée Azure » | **Azure DNS Private Resolver** (inbound endpoint) + **conditional forwarder** sur le DNS on-prem vers son IP |

## Fiches détaillées par sujet
- [VNet et sous-réseaux](04-reseau/01-vnet-sous-reseaux.md) — IP réservées, calcul CIDR, sous-réseaux imposés, délégation, sous-réseaux privés 2026, IP privées et publiques
- [Peering](04-reseau/02-peering.md) — liens et états, réglages, gateway transit, non-transitivité, spoke vers spoke via NVA, AVNM
- [Routage UDR](04-reseau/03-routage-udr.md) — routes système, route tables, next hops, sélection des routes, propagation BGP, IP forwarding, forced tunneling
- [NSG et ASG](04-reseau/04-nsg-asg.md) — règles et priorités, règles par défaut, ordre sous-réseau / NIC, exemple complet de quatre flux, règles effectives, ASG
- [Accès privé](04-reseau/05-acces-prive.md) — Bastion et ses SKU, service endpoints et policies, private endpoints, zones privatelink
- [DNS](04-reseau/06-dns.md) — zones publiques, délégation, alias records, zones privées et autoregistration, DNS du VNet, Private Resolver
- [Load Balancer](04-reseau/07-load-balancer.md) — SKU Standard, composants, sondes, HA ports, outbound rules, checklist de dépannage
- [Network Watcher](04-reseau/08-network-watcher.md) — IP flow verify, NSG diagnostics, next hop, connection troubleshoot et monitor, packet capture, flow logs

## Ce qu'il faut maîtriser

### Réseaux virtuels, sous-réseaux et adresses IP
- Un VNet = un espace CIDR privé dans **une seule région** (il couvre toutes ses zones) et un abonnement, découpé en sous-réseaux qui ne se chevauchent pas. Un VNet appairé ne se déplace pas : supprimer d'abord le peering.
- **5 adresses réservées** par sous-réseau (`.0` réseau, `.1` passerelle, `.2` et `.3` DNS Azure, dernière = broadcast) : utilisables = 2^(32 − préfixe) − 5, première IP attribuable `.4`. IPv4 de **/29** à /2 ; IPv6 exactement /64.
- Sous-réseaux imposés : `GatewaySubnet` **/27** (/29 pour le SKU VPN Basic), `AzureBastionSubnet` **/26**, `AzureFirewallSubnet` **/26**. Un sous-réseau **délégué** à un PaaS n'accepte pas de private endpoint ; retirer la délégation avant de le supprimer.
- IP privée de NIC **Dynamic** (défaut) ou **Static**, fixée sur la NIC Azure, jamais dans l'OS ; elle survit au stop/deallocate. IP publique : **Standard** seulement (Basic retiré le 30/09/2025), statique, **fermée par défaut**.
- **Sous-réseaux privés** : avec une API publiée après le **31/03/2026**, les sous-réseaux des nouveaux VNets n'ont plus d'accès sortant implicite. Sortie explicite : **NAT gateway** (recommandée), outbound rules d'un LB public, IP publique sur la NIC, NVA ou Azure Firewall via UDR. Les VNets existants ne changent pas.

| Préfixe | IP utilisables | À retenir |
|---|---|---|
| /24 | 251 | Sous-réseau applicatif |
| /26 | **59** | `AzureBastionSubnet`, `AzureFirewallSubnet` |
| /27 | **27** | `GatewaySubnet` |
| /28 | 11 | Endpoint DNS Private Resolver (minimum) |
| /29 | **3** | Plus petit sous-réseau |

> Méthode d'examen : « 50 VM + 10 % de marge » → 55 IP → /26 (59) suffit, /27 (27) non. Détail, exemples et commandes : [01 — VNet et sous-réseaux](04-reseau/01-vnet-sous-reseaux.md).

### Peering
- **Deux liens** (un par VNet) : un seul lien = *Initiated*, les deux = *Connected*, un lien supprimé = *Disconnected* (supprimer et recréer les deux). Régional ou global, entre abonnements et entre tenants ; espaces qui se chevauchent = impossible ; création gratuite, transfert facturé.
- Réglages de chaque lien : *Allow access* (coché par défaut), *Allow forwarded traffic* (côté VNet qui **reçoit** le trafic relayé), *Allow gateway transit* (hub), *Use remote gateways* (spoke : un seul peering, pas de passerelle propre).
- **Non transitif** : de spoke1, la destination spoke2 tombe sur la route système `10.0.0.0/8 → None`. Solutions : peering direct, NVA ou Azure Firewall + UDR + IP forwarding, **Azure Virtual Network Manager** (hub-and-spoke jusqu'à 1 000 spokes, mesh de 250 VNets par défaut), Virtual WAN. Détail : [02 — Peering](04-reseau/02-peering.md).

### Routage et UDR
- Routes système : espace du VNet → `Virtual network`, `0.0.0.0/0` → `Internet`, plages privées non utilisées → `None` ; routes optionnelles *VNet peering*, *Virtual network gateway*, `VirtualNetworkServiceEndpoint`.
- Sélection : **préfixe le plus long**, puis à préfixe égal **UDR > BGP > système**. Les routes système VNet, peering et service endpoint restent préférées face à BGP ; une route de service endpoint ne se surcharge pas.
- Une route table s'associe à **des sous-réseaux** (même région, même abonnement), jamais à une NIC, une seule par sous-réseau. Next hop `VirtualNetworkGateway` = **VPN gateway seulement**.
- NVA : **IP forwarding sur la NIC et dans l'OS**, dans un autre sous-réseau que les VM filtrées. Forced tunneling = `0.0.0.0/0 → VirtualAppliance` ; jamais de 0/0 ni de propagation BGP désactivée sur `GatewaySubnet`. Exemple de table effective et commandes : [03 — Routage UDR](04-reseau/03-routage-udr.md).

### NSG et ASG
- Règle = priorité **100 à 4096**, 5-tuple, Allow/Deny : **le plus petit numéro gagne** et l'évaluation s'arrête. **Stateful** : la réponse repasse ; un changement ne touche que les nouvelles connexions.

| Sens | 65000 | 65001 | 65500 |
|---|---|---|---|
| Entrant | AllowVNetInBound | AllowAzureLoadBalancerInBound | DenyAllInbound |
| Sortant | AllowVnetOutBound | AllowInternetOutBound | DenyAllOutBound |

- Ordre : **entrant = NSG du sous-réseau puis NSG de la NIC** ; **sortant = NIC puis sous-réseau** ; si les deux niveaux ont un NSG, les deux doivent autoriser. Le tag `VirtualNetwork` inclut les VNets appairés et l'on-prem connecté.
- Lire un cas : un flux autorisé par le sous-réseau peut encore être refusé par la NIC ; un flux sortant est jugé d'abord par la NIC ; sans règle custom, l'entrant Internet finit sur 65500. L'exemple complet (quatre flux évalués pas à pas) est dans [04 — NSG et ASG](04-reseau/04-nsg-asg.md).
- **ASG** : groupe de NIC d'un **même VNet**, utilisé comme source ou destination (jusqu'à 10 ASG par règle). Les *security admin rules* d'AVNM sont évaluées **avant** les NSG.

### Accès privé : Bastion, service endpoints, private endpoints

| SKU Bastion | À retenir |
|---|---|
| **Developer** | Gratuit, partagé, une VM à la fois, **pas de peering**, ni sous-réseau dédié ni IP publique |
| **Basic** | Dédié, 2 instances fixes, VNets appairés |
| **Standard** | + client natif (`az network bastion ssh`), IP-based connection, shareable link, 2 à 50 instances |
| **Premium** | + enregistrement de session, déploiement private-only |

- SKU dédiés : `AzureBastionSubnet` **/26** + IP publique Standard statique. SKU par défaut (*Deploy Bastion* du portail et CLI) : **Standard**. On monte de SKU, on ne descend pas.
- **Service endpoint** : option gratuite du sous-réseau ; le service garde son IP publique et son DNS, mais voit l'IP privée de la VM (virtual network rule). Pas depuis l'on-prem ; SQL même région ; filtrer les comptes Storage avec une *service endpoint policy*.
- **Private endpoint** : NIC à IP privée pour **une** ressource et **une** sous-ressource (blob et file = 2 PE) ; joignable depuis les VNets appairés et l'on-prem ; payant ; ne coupe pas l'accès public.
- Sans zone **`privatelink.*`** liée au VNet qui résout, le nom renvoie l'IP publique. Détail, tableau comparatif et commandes : [05 — Accès privé](04-reseau/05-acces-prive.md).

### DNS
- **Zone publique** : Azure DNS héberge, ne vend pas. Délégation = recopier les **4 NS** de la zone chez le registrar ; sous-zone = record NS dans la zone parente. Pas de CNAME à l'apex.
- **Alias record** (A, AAAA, CNAME) vers IP publique Standard, Traffic Manager, CDN, Front Door ou autre record set : suit la ressource, vise l'apex, évite le *dangling DNS*.
- **Zone privée** : résolue par les VNets **liés** (même non appairés). Autoregistration : A de la NIC principale des **VM**, vers **une seule** zone par VNet, sans PTR, supprimé quand la VM est supprimée ou arrêtée.
- DNS fourni par Azure (`168.63.129.16`) : un seul VNet. DNS custom : transférer vers 168.63.129.16 ; DNS de la NIC prioritaire ; renouveler le bail DHCP après changement. Hybride : **DNS Private Resolver**. Détail : [06 — DNS](04-reseau/06-dns.md).

### Load Balancer
- Couche 4, **public** ou **interne (ILB)** ; **Standard** seul (fermé par défaut, NSG requis, zones, SLA 99,99 %). Couche 7 → Application Gateway.
- Composants : frontend, backend pool (un seul VNet), **sonde** (TCP, HTTP/HTTPS 200, source `168.63.129.16`), règle de répartition (tout le pool), inbound NAT rule (une VM), outbound rule (SNAT, LB public). Persistance par défaut : None (5-tuple).
- **HA ports** (`protocol All`, port 0) : ILB Standard uniquement, NVA en haute dispo. Une VM du pool ne peut pas joindre son propre ILB.
- Dépannage : sonde d'abord, puis NSG (ne jamais bloquer `AzureLoadBalancer` avant 65001), backend, chemin. Checklist : [07 — Load Balancer](04-reseau/07-load-balancer.md).

### Dépanner avec Network Watcher
- Activé automatiquement par région avec le premier VNet (`NetworkWatcherRG`). Une question, un outil : **IP flow verify** (quelle règle), **NSG diagnostics** (VMSS, ICMP), **Next hop** (quelle route), **Effective security rules** (toutes les règles d'une NIC), **Connection troubleshoot** (test ponctuel), **Connection monitor** (continu, hybride), **Packet capture**, **VPN troubleshoot**.
- Journaliser : **VNet flow logs** + Traffic analytics (NSG flow logs : plus de création, retrait le 30/09/2027). Détail : [08 — Network Watcher](04-reseau/08-network-watcher.md).

## Mind map
```mermaid
mindmap
  root((Réseau Azure))
    VNet et sous-réseaux
      Cinq IP réservées
      Plus petit /29
      Sous-réseaux privés 2026
      IP publique Standard statique
    Peering
      Deux liens requis
      Non transitif
      Gateway transit hub et spoke
    Routage UDR
      Préfixe le plus long
      UDR puis BGP puis système
      IP forwarding NIC et OS
    NSG et ASG
      Petit numéro gagne
      Entrée sous-réseau puis NIC
      Défaut VNet, LB, Deny all
      ASG même VNet
    Accès privé
      Bastion
        AzureBastionSubnet /26
        Developer gratuit une VM
        Standard client natif
      Service endpoint gratuit
      Private endpoint IP privée
      Zone privatelink liée
    DNS
      Délégation quatre NS
      Alias record apex
      Autoregistration une zone
    Load Balancer
      Standard seul SKU
      Sonde et AzureLoadBalancer
      HA ports interne
    Network Watcher
      IP flow verify quelle règle
      Next hop quelle route
      Troubleshoot ponctuel, Monitor continu
```

## Cheat codes
- **« L'ami de mon ami n'est pas mon ami »**
  Le peering n'est pas transitif : deux spokes appairés au hub ne se voient pas sans NVA + UDR ou peering direct.
- **« Petit numéro, grand chef »**
  La règle NSG 100 passe avant la 200, quelle que soit sa largeur ; la première correspondance arrête tout.
- **« Entrée : porte de l'immeuble puis de l'appartement ; sortie : l'inverse »**
  Entrant : NSG du sous-réseau puis de la NIC ; sortant : NIC puis sous-réseau.
- **« Le plus précis gagne, puis U-B-S »**
  Préfixe le plus long d'abord ; à préfixe égal, UDR > BGP > Système (dans l'ordre des lettres).
- **« Service endpoint = autoroute vers une adresse publique ; private endpoint = le service emménage chez toi »**
  Le service endpoint garde l'IP publique du service ; le private endpoint lui donne une IP de ton VNet, joignable de l'on-prem.
- **« Private endpoint sans zone privatelink = boîte aux lettres sans adresse »**
  Sans zone `privatelink.*` liée au VNet qui résout, le nom renvoie l'IP publique et l'accès échoue.
- **« Developer découvre, Basic relie, Standard pilote, Premium filme »**
  Developer : 1 VM gratuite ; Basic : VNets appairés ; Standard : client natif ; Premium : enregistrement de session.
- **« Sonde morte, backend mort »**
  Un backend dont la sonde échoue ne reçoit plus de nouvelles connexions : vérifier la sonde et le tag `AzureLoadBalancer` en premier.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 5 | Adresses réservées par sous-réseau (`.0`, `.1`, `.2`, `.3`, dernière) | « −5 » dans tout calcul |
| `.4` | Première IP attribuable à une VM | Juste après les 4 premières réservées |
| /29 et /2 | Plus petit et plus grand sous-réseau IPv4 (/29 = 3 IP) | |
| /64 | Taille exacte d'un sous-réseau IPv6 | |
| /26 | Minimum `AzureBastionSubnet` et taille `AzureFirewallSubnet` (59 IP) | |
| /27 | Minimum `GatewaySubnet` (/29 pour le SKU VPN Basic) | |
| /28 à /24 | Sous-réseau d'un endpoint DNS Private Resolver | |
| 31/03/2026 | Sous-réseaux privés par défaut (nouveaux VNets, nouvelles API) | |
| 30/09/2025 | Retrait des IP publiques et Load Balancers Basic | « Basic est mort » |
| 30/09/2027 | Retrait des NSG flow logs (plus de création) | |
| 100 à 4096 | Priorités des règles NSG custom | |
| 65000 / 65001 / 65500 | Règles par défaut : VNet / AzureLoadBalancer ou Internet / Deny all | |
| 2 000 | Règles par NSG | |
| 10 / 20 | ASG par règle NSG / ASG par configuration IP de NIC | |
| 650 | Peerings par VNet | |
| 1 000 / 250 | AVNM : spokes en hub-and-spoke / VNets par connected group mesh (3 000 en high-scale) | |
| 400 | UDR par route table (1 000 avec AVNM) | |
| 25 | Routes à service tag par route table | |
| `168.63.129.16` | DNS Azure, DHCP, sonde LB (tag `AzureLoadBalancer`) | Non filtré par défaut par les NSG |
| `169.254.169.254` | IMDS | |
| 4 | Serveurs NS à recopier chez le registrar | |
| 1 | Zone privée avec autoregistration par VNet | |
| 20 | Serveurs DNS custom par VNet | |
| 2 / 2 à 50 | Instances Bastion Basic (fixes) / Standard et Premium | 20 RDP + 40 SSH par instance |
| 400 / 200 | Virtual network rules / private endpoints par compte Storage | |
| 99,99 % | SLA du Load Balancer Standard | |
| 5 s / 15 s | Intervalle de sonde par défaut : portail / CLI-ARM-PowerShell | |
| 200 | Seul code HTTP qui rend une sonde saine | |
| 64 000 | Ports SNAT par IP frontale | |
| 25 / 587 | Port SMTP sortant bloqué (PAYG, MSDN, CSP…) / relais authentifié | |
| 10 ou 60 min | Intervalle de Traffic analytics (60 par défaut) | |
| 1 | Instance Network Watcher par région et abonnement | |

## Pièges d'examen
- Croire que spoke1 joint spoke2 via le hub parce que les deux sont appairés au hub : non, il faut NVA/Firewall + UDR (+ IP forwarding + *Allow forwarded traffic*) ou un peering direct.
- Cocher *Allow forwarded traffic* sur le mauvais lien : il se coche côté VNet qui **reçoit** le trafic relayé par la NVA, et ne crée à lui seul aucune route.
- Activer *Use remote gateways* alors que le spoke a déjà sa propre passerelle, ou sur deux peerings : refusé.
- Associer une route table à une **NIC** : impossible, c'est au sous-réseau ; une seule table par sous-réseau.
- UDR `Virtual network gateway` pour forcer vers **ExpressRoute** : non supporté (VPN gateway seulement).
- Penser qu'une règle **Deny à 200** bloque le trafic autorisé par une **Allow à 100** : non, la 100 est évaluée d'abord.
- Oublier que l'entrant traverse **les deux** NSG (sous-réseau puis NIC) et que le sortant commence par la **NIC**.
- Croire que la résolution DNS fournie par Azure résout les noms des VM d'un **VNet appairé** : non, portée d'un seul VNet → zone DNS privée liée aux deux VNets.
- Configurer l'IP privée ou les serveurs DNS **dans l'OS** de la VM : non, sur la NIC/le VNet Azure (sinon perte lors d'un service heal).
- Changer les serveurs DNS du VNet sans **renouveler le bail DHCP** des VM (`ipconfig /renew` ou redémarrage) : elles gardent l'ancien DNS.
- Mettre dans un même ASG des NIC de deux VNets différents : impossible.
- Choisir un **service endpoint** pour un accès depuis on-prem via VPN/ExpressRoute : il faut un **private endpoint**.
- Créer un private endpoint sans lier la zone **`privatelink`** au VNet du client : le nom résout encore vers l'IP publique (et l'accès échoue si l'accès public est désactivé).
- Croire qu'un seul private endpoint couvre blob **et** file d'un compte : un PE par sous-ressource.
- Choisir Bastion **Basic** pour le client natif (`az network bastion ssh`) ou **Developer** pour un VNet appairé : il faut Standard ou Premium / Basic+.
- Créer un CNAME à l'**apex** du domaine : interdit, utiliser un **alias record**.
- Activer l'autoregistration d'un VNet vers une **deuxième** zone privée : refusé (une seule).
- Oublier que les **IP publiques et Load Balancers Basic** sont retirés : toute réponse « Basic » est suspecte.
- Croire qu'une VM d'un **nouveau** VNet (API après le 31/03/2026) sans IP publique sort sur Internet : non, sous-réseau privé → NAT gateway ; une UDR `0.0.0.0/0 → Internet` ne suffit pas.
- Tester l'ILB **depuis une VM de son propre backend pool** : non supporté, le test échoue.
- Utiliser **Next hop** pour trouver la règle NSG fautive : c'est un outil de routage, il faut **IP flow verify**.

## Lab guidé

**Objectif** : en 90–120 min dans **Azure Cloud Shell (Bash)**, construire hub + 2 spokes, prouver la non-transitivité, la corriger par une NVA simulée, filtrer avec NSG + ASG, accéder à un Storage par private endpoint et load-balancer deux VM.
**Coût estimé** : < 1 € si tout est supprimé dans les 2 h (4 VM `Standard_B2ats_v2` ou `Standard_B1s` ≈ 0,01 €/h chacune, ILB Standard ≈ 0,03 €/h, private endpoint ≈ 0,01 €/h, zone DNS privée et stockage : centimes ; Bastion **Developer** gratuit). Contrôler les prix de ta région sur la calculatrice Azure avant de lancer le lab.
**Remarque** : les sous-réseaux sont rendus **privés** (comportement 2026) : les VM n'ont pas Internet, ce n'est pas nécessaire (serveur web = `python3` déjà installé sur Ubuntu). Les tests se font avec `az vm run-command invoke` (passe par l'agent de la VM, pas par le réseau ; si une commande échoue, se connecter via Bastion Developer, étape 10).

**Étape 0 — Variables (2 min)**
```bash
RG=rg-az104-net-lab; LOC=francecentral; SIZE=Standard_B2ats_v2   # sinon Standard_B1s
PW="Az104-Lab-$RANDOM!x"; echo "Mot de passe VM : $PW"
az group create -n $RG -l $LOC -o table
```
Résultat attendu : RG `Succeeded`. Si la taille est indisponible : `az vm list-skus -l $LOC --size Standard_B -o table`.

**Étape 1 — Trois VNets, sous-réseaux privés (5 min)**
```bash
az network vnet create -g $RG -n vnet-hub    --address-prefixes 10.0.0.0/16 --subnet-name snet-nva --subnet-prefixes 10.0.1.0/24
az network vnet subnet create -g $RG --vnet-name vnet-hub -n snet-pe --address-prefixes 10.0.2.0/24
az network vnet create -g $RG -n vnet-spoke1 --address-prefixes 10.1.0.0/16 --subnet-name snet-app --subnet-prefixes 10.1.1.0/24
az network vnet create -g $RG -n vnet-spoke2 --address-prefixes 10.2.0.0/16 --subnet-name snet-app --subnet-prefixes 10.2.1.0/24
for v in "vnet-hub snet-nva" "vnet-hub snet-pe" "vnet-spoke1 snet-app" "vnet-spoke2 snet-app"; do
  set -- $v; az network vnet subnet update -g $RG --vnet-name $1 -n $2 --default-outbound false -o none; done
az network vnet list -g $RG --query "[].{vnet:name, prefix:addressSpace.addressPrefixes[0]}" -o table
```
Résultat attendu : 3 VNets 10.0/10.1/10.2.0.0/16. Question : combien d'IP utilisables dans chaque /24 ? (251).

**Étape 2 — NICs à IP fixe et 4 VM sans IP publique (10 min, en parallèle)**
```bash
az network nic create -g $RG -n nic-nva --vnet-name vnet-hub    --subnet snet-nva --private-ip-address 10.0.1.4 --ip-forwarding true
az network nic create -g $RG -n nic-s1  --vnet-name vnet-spoke1 --subnet snet-app --private-ip-address 10.1.1.4
az network nic create -g $RG -n nic-s2  --vnet-name vnet-spoke2 --subnet snet-app --private-ip-address 10.2.1.4
az network nic create -g $RG -n nic-s2b --vnet-name vnet-spoke2 --subnet snet-app --private-ip-address 10.2.1.5
for vm in nva s1 s2 s2b; do
  az vm create -g $RG -n vm-$vm --nics nic-$vm --image Ubuntu2204 --size $SIZE --storage-sku StandardSSD_LRS \
    --admin-username azureuser --admin-password "$PW" --authentication-type password --no-wait; done
az vm wait -g $RG -n vm-s2b --created; az vm list -g $RG -d --query "[].{vm:name, ip:privateIps, state:powerState}" -o table
```
Résultat attendu : 4 VM `VM running`, IP .4/.5 (première IP utilisable = .4 car .0–.3 réservées).

**Étape 3 — Peerings hub ↔ spokes (5 min)**
```bash
for s in spoke1 spoke2; do
  az network vnet peering create -g $RG -n hub-to-$s --vnet-name vnet-hub --remote-vnet vnet-$s --allow-vnet-access --allow-forwarded-traffic -o none
  az network vnet peering list -g $RG --vnet-name vnet-hub --query "[].{name:name, state:peeringState}" -o table
  az network vnet peering create -g $RG -n $s-to-hub --vnet-name vnet-$s --remote-vnet vnet-hub --allow-vnet-access --allow-forwarded-traffic -o none
done
az network vnet peering list -g $RG --vnet-name vnet-hub --query "[].{name:name, state:peeringState}" -o table
```
Résultat attendu : après le premier lien seul → `Initiated` ; après les deux → `Connected`.

**Étape 4 — Prouver la non-transitivité (10 min)**
```bash
run() { az vm run-command invoke -g $RG -n $1 --command-id RunShellScript --scripts "$2" --query "value[0].message" -o tsv; }
run vm-s1 "ping -c 2 -W 2 10.0.1.4"     # spoke1 -> hub
run vm-s1 "ping -c 2 -W 2 10.2.1.4"     # spoke1 -> spoke2
az network watcher show-next-hop -g $RG --vm vm-s1 --source-ip 10.1.1.4 --dest-ip 10.2.1.4 -o table
az network nic show-effective-route-table -g $RG -n nic-s1 -o table
```
Résultat attendu : hub joignable (0 % loss) ; spoke2 **100 % loss** ; next hop **`None`** ; routes effectives : `10.0.0.0/16 VNetPeering`, mais **aucune** route vers 10.2.0.0/16, seulement `10.0.0.0/8 None`.

**Étape 5 — UDR vers la NVA simulée + IP forwarding (15 min)**
```bash
run vm-nva "sysctl -w net.ipv4.ip_forward=1"            # forwarding dans l'OS (la NIC l'a déjà)
az network route-table create -g $RG -n rt-spoke1 -o none
az network route-table route create -g $RG --route-table-name rt-spoke1 -n to-spoke2 --address-prefix 10.2.0.0/16 --next-hop-type VirtualAppliance --next-hop-ip-address 10.0.1.4 -o none
az network route-table create -g $RG -n rt-spoke2 -o none
az network route-table route create -g $RG --route-table-name rt-spoke2 -n to-spoke1 --address-prefix 10.1.0.0/16 --next-hop-type VirtualAppliance --next-hop-ip-address 10.0.1.4 -o none
az network vnet subnet update -g $RG --vnet-name vnet-spoke1 -n snet-app --route-table rt-spoke1 -o none
az network vnet subnet update -g $RG --vnet-name vnet-spoke2 -n snet-app --route-table rt-spoke2 -o none
az network watcher show-next-hop -g $RG --vm vm-s1 --source-ip 10.1.1.4 --dest-ip 10.2.1.4 -o table
run vm-s1 "ping -c 2 -W 2 10.2.1.4; tracepath -n 10.2.1.4 | head -3"
```
Résultat attendu : next hop **`VirtualAppliance` 10.0.1.4** ; ping OK ; tracepath montre 10.0.1.4 comme saut intermédiaire. Routes effectives de `nic-s1` : nouvelle ligne `User 10.2.0.0/16 VirtualAppliance`. Contre-test : `run vm-nva "sysctl -w net.ipv4.ip_forward=0"` → le ping recasse ; remettre à 1.

**Étape 6 — NSG + ASG sur spoke2 et IP flow verify (15 min)**
```bash
az network asg create -g $RG -n asg-web -o none
for n in s2 s2b; do az network nic ip-config update -g $RG --nic-name nic-$n -n ipconfig1 --asgs asg-web -o none; done
az network nsg create -g $RG -n nsg-spoke2 -o none
az network nsg rule create -g $RG --nsg-name nsg-spoke2 -n allow-http-spoke1 --priority 100 --direction Inbound --access Allow \
  --protocol Tcp --source-address-prefixes 10.1.0.0/16 --destination-asgs asg-web --destination-port-ranges 80 -o none
az network nsg rule create -g $RG --nsg-name nsg-spoke2 -n deny-ssh-spoke1 --priority 110 --direction Inbound --access Deny \
  --protocol Tcp --source-address-prefixes 10.1.0.0/16 --destination-asgs asg-web --destination-port-ranges 22 -o none
az network vnet subnet update -g $RG --vnet-name vnet-spoke2 -n snet-app --nsg nsg-spoke2 -o none
az network watcher test-ip-flow -g $RG --vm vm-s2 --direction Inbound --protocol TCP --local 10.2.1.4:80 --remote 10.1.1.4:50000 -o table
az network watcher test-ip-flow -g $RG --vm vm-s2 --direction Inbound --protocol TCP --local 10.2.1.4:22 --remote 10.1.1.4:50000 -o table
az network watcher test-ip-flow -g $RG --vm vm-s2 --direction Inbound --protocol TCP --local 10.2.1.4:22 --remote 10.0.1.4:50000 -o table
az network nic list-effective-nsg -g $RG -n nic-s2 --query "value[0].effectiveSecurityRules[].{name:name, prio:priority, access:access}" -o table
```
Résultat attendu : port 80 depuis spoke1 → **Allow** (`allow-http-spoke1`) ; 22 depuis spoke1 → **Deny** (`deny-ssh-spoke1`) ; 22 depuis le hub → **Allow** (`AllowVnetInBound`, car le tag VirtualNetwork inclut les VNets appairés). Effective rules : tes 2 règles + les 6 règles par défaut.

**Étape 7 — Private endpoint Storage + zone DNS privée + nslookup (20 min)**
```bash
SA=staz104net$RANDOM
az storage account create -g $RG -n $SA -l $LOC --sku Standard_LRS --kind StorageV2 --public-network-access Disabled -o none
SA_ID=$(az storage account show -g $RG -n $SA --query id -o tsv)
az network private-endpoint create -g $RG -n pe-blob --vnet-name vnet-hub --subnet snet-pe \
  --private-connection-resource-id $SA_ID --group-id blob --connection-name pe-blob-conn -o none
az network private-dns zone create -g $RG -n privatelink.blob.core.windows.net -o none
az network private-dns link vnet create -g $RG -z privatelink.blob.core.windows.net -n link-hub --virtual-network vnet-hub --registration-enabled false -o none
az network private-endpoint dns-zone-group create -g $RG --endpoint-name pe-blob -n default \
  --private-dns-zone privatelink.blob.core.windows.net --zone-name blob -o none
run vm-nva "getent hosts $SA.blob.core.windows.net; nslookup $SA.blob.core.windows.net || true"   # VM du hub (VNet lié)
run vm-s1  "getent hosts $SA.blob.core.windows.net"                                                # spoke1 (pas encore lié)
az network private-dns link vnet create -g $RG -z privatelink.blob.core.windows.net -n link-spoke1 --virtual-network vnet-spoke1 --registration-enabled false -o none
run vm-s1  "getent hosts $SA.blob.core.windows.net"
```
Résultat attendu : depuis le hub → **10.0.2.4** (CNAME `…privatelink.blob.core.windows.net`) ; depuis spoke1 avant le lien → **IP publique** (appairé ≠ lié !) ; après le lien → **10.0.2.4**. Portail : *Private endpoint → DNS configuration* montre l'enregistrement A.

**Étape 8 — ILB Standard + 2 VM + sonde (20 min)**
```bash
for n in s2 s2b; do run vm-$n "mkdir -p /srv/www && hostname > /srv/www/index.html && systemd-run --unit web /usr/bin/python3 -m http.server 80 --directory /srv/www"; done
az network lb create -g $RG -n ilb-web --sku Standard --vnet-name vnet-spoke2 --subnet snet-app \
  --frontend-ip-name fe --private-ip-address 10.2.1.100 --backend-pool-name bepool -o none
az network lb probe create -g $RG --lb-name ilb-web -n hp80 --protocol Http --port 80 --path / -o none
az network lb rule create -g $RG --lb-name ilb-web -n r80 --protocol Tcp --frontend-port 80 --backend-port 80 \
  --frontend-ip-name fe --backend-pool-name bepool --probe-name hp80 -o none
for n in s2 s2b; do az network nic ip-config address-pool add -g $RG --nic-name nic-$n --ip-config-name ipconfig1 --lb-name ilb-web --address-pool bepool -o none; done
sleep 60; run vm-s1 "for i in 1 2 3 4 5 6; do curl -s --max-time 3 http://10.2.1.100; done"
```
Résultat attendu : réponses alternant `vm-s2` / `vm-s2b` (5-tuple : chaque `curl` a un port source différent). Le client est dans spoke1 (hors pool) et passe par la NVA.

**Étape 9 — Panne de sonde volontaire (10 min)**
```bash
az network nsg rule create -g $RG --nsg-name nsg-spoke2 -n deny-probe --priority 105 --direction Inbound --access Deny \
  --protocol '*' --source-address-prefixes AzureLoadBalancer --destination-address-prefixes '*' --destination-port-ranges '*' -o none
sleep 90; run vm-s1 "curl -s --max-time 3 http://10.2.1.100 || echo TIMEOUT"
az network nsg rule delete -g $RG --nsg-name nsg-spoke2 -n deny-probe
```
Résultat attendu : **TIMEOUT** (toutes les instances « unhealthy » → plus de nouvelles connexions). Portail : *ilb-web → Metrics → Health Probe Status* tombe à 0. Après suppression de la règle (~1 min) : ça répond de nouveau. Leçon : ne jamais bloquer `AzureLoadBalancer` avant 65001.

**Étape 10 (optionnelle) — Bastion Developer (5 min)**
```bash
az network bastion create -g $RG -n bas-dev --sku Developer --vnet-name vnet-spoke1
```
Portail : *vm-s1 → Connect → Bastion* → SSH `azureuser` / `$PW`. Constat : impossible d'atteindre vm-s2 par ce Bastion (pas de peering en Developer, 1 VM à la fois).

**Nettoyage (obligatoire, 2 min)**
```bash
az group delete -n $RG --yes --no-wait
az group list --query "[?starts_with(name,'rg-az104')].{name:name, state:properties.provisioningState}" -o table
```
Résultat attendu : le RG passe à `Deleting` puis disparaît (5–10 min). Le RG `NetworkWatcherRG` peut rester (gratuit). Vérifier le lendemain dans *Cost Management* qu'aucun coût ne continue.

## Questions d'entraînement

**Q1.** *(Create and configure virtual networks and subnets)* You must create a subnet that will host 50 VMs plus 10% growth. You want the smallest possible subnet. Which prefix should you use?
A. /27 B. /26 C. /25 D. /24
<details><summary>Réponse</summary>

**B. /26.** Besoin : 55 IP. Un /26 = 64 − 5 réservées = **59** utilisables. A (/27) = 27 utilisables, insuffisant. C (/25 = 123) et D (/24 = 251) fonctionnent mais ne sont pas les plus petits. Piège : oublier les 5 IP réservées (64 − 5, pas 64 − 2 comme on-prem).
</details>

**Q2.** *(Implement Azure Bastion)* Administrators must connect to VMs in a hub and in three peered spokes by using the native SSH client from their workstations (`az network bastion ssh`). You need to minimize cost. Which Bastion SKU should you deploy?
A. Developer B. Basic C. Standard D. Premium
<details><summary>Réponse</summary>

**C. Standard.** Le **native client** exige Standard ou Premium. A : Developer ne supporte ni le peering ni le client natif. B : Basic gère le peering mais pas le client natif. D : Premium fonctionne mais coûte plus cher (session recording, private-only non demandés).
</details>

**Q3.** *(Create and configure virtual network peering)* VNet-Hub is peered with VNet-Spoke1 and VNet-Spoke2. VMs in Spoke1 cannot reach VMs in Spoke2. Which two actions can each, independently, provide connectivity? (Choose two.)
A. Enable *Allow gateway transit* on the hub peerings.
B. Create a peering between Spoke1 and Spoke2 in both directions.
C. Enable *Allow forwarded traffic* on all peerings and do nothing else.
D. Deploy Azure Firewall in the hub and associate route tables to the spoke subnets that point to the firewall private IP.
E. Link both spokes to the same private DNS zone.
<details><summary>Réponse</summary>

**B et D.** B : un peering direct (deux liens) contourne la non-transitivité. D : le hub devient routeur ; les UDR envoient le trafic spoke→spoke au firewall (avec *Allow forwarded traffic* côté spokes). A : le gateway transit partage une passerelle VPN/ER vers l'on-prem, il ne route pas spoke↔spoke. C : *Allow forwarded traffic* seul ne crée aucune route ; sans UDR ni appliance, rien ne relaie. E : le DNS résout des noms, il ne crée pas de chemin réseau.
</details>

**Q4.** *(Evaluate effective security rules in NSGs)* VM1 (10.0.1.4) is in Subnet1 of VNet1 (10.0.0.0/16). VNet1 is peered with VNet2 (10.5.0.0/16). NSG1 is associated with Subnet1 only and has these inbound rules (plus default rules):

| Priority | Source | Dest. port | Protocol | Action |
|---|---|---|---|---|
| 100 | 10.5.0.0/24 | 3389 | TCP | Allow |
| 150 | VirtualNetwork | 3389 | TCP | Deny |
| 200 | Internet | 80 | TCP | Allow |

For each statement, select Yes or No.
1. A VM at 10.5.0.10 in VNet2 can connect to VM1 over RDP.
2. A VM at 10.0.2.20 in VNet1 can connect to VM1 over RDP.
3. A client on the internet can connect to VM1 on TCP 443.
<details><summary>Réponse</summary>

**1. Oui** : 10.5.0.10 correspond à la règle 100 (Allow), évaluée avant la 150. **2. Non** : 10.0.2.20 ne correspond pas à la 100, mais correspond à la 150 (VirtualNetwork inclut tout le VNet) → Deny. **3. Non** : aucune règle n'autorise 443 depuis Internet (la 200 ne couvre que 80) → **DenyAllInbound 65500**. Piège : penser que la règle Deny 150 « l'emporte » sur 100 parce qu'elle est plus large ; seul le numéro compte.
</details>

**Q5.** *(Configure Azure DNS)* You bought contoso.com from a third-party registrar and want Azure DNS to host it. Put the actions in the correct order.
- a. Verify resolution with `nslookup -type=SOA contoso.com`.
- b. Create a public DNS zone named contoso.com in Azure DNS.
- c. Update the name server (NS) records at the registrar.
- d. Copy the four Azure DNS name servers assigned to the zone.
<details><summary>Réponse</summary>

**b → d → c → a.** La zone doit exister pour qu'Azure lui attribue ses 4 serveurs NS ; on les recopie chez le registrar (c'est la **délégation**) ; on vérifie ensuite que le SOA renvoyé vient d'Azure DNS. Ordre inverse impossible : on ne connaît pas les NS avant de créer la zone. Azure DNS ne vend pas de domaine, d'où le registrar tiers.
</details>

**Q6.** *(Configure private endpoints for Azure PaaS)* An on-premises application connected through ExpressRoute private peering must access a storage account. Public network access to the account must be disabled. What should you configure?
A. A service endpoint for Microsoft.Storage on the GatewaySubnet
B. A service endpoint policy that allows the storage account
C. A private endpoint for the blob subresource and a private DNS zone privatelink.blob.core.windows.net, with on-premises DNS forwarding
D. A storage firewall rule that allows the on-premises public NAT IP addresses
<details><summary>Réponse</summary>

**C.** Le private endpoint donne une IP privée joignable depuis l'on-prem via ExpressRoute ; la zone `privatelink` (et un forwarder / DNS Private Resolver) fait résoudre le nom vers cette IP ; l'accès public peut être coupé. A : les service endpoints ne s'appliquent pas au trafic venant de l'on-prem. B : une service endpoint policy filtre des comptes Storage pour un sous-réseau, elle ne crée pas de chemin depuis l'on-prem. D : exigerait l'accès **public**, interdit ici.
</details>

**Q7.** *(Configure user-defined routes)* Subnet1 has these effective routes: `10.0.0.0/16 Virtual network (Default)`, `10.20.0.0/16 Virtual network gateway (BGP)`, `10.20.5.0/24 Virtual appliance 10.0.9.4 (User)`, `0.0.0.0/0 Internet (Default)`. Where does a packet to 10.20.5.10 go?
A. Virtual network gateway B. Virtual appliance 10.0.9.4 C. Internet D. Dropped
<details><summary>Réponse</summary>

**B.** Le **préfixe le plus long** l'emporte : 10.20.5.0/24 (UDR) est plus précis que 10.20.0.0/16 (BGP). L'ordre UDR > BGP > système ne sert qu'à départager des préfixes **identiques**. A : /16 moins précis. C : 0.0.0.0/0 est le moins précis. D : aucune route `None` ne correspond.
</details>

**Q8.** *(Troubleshoot network connectivity)* Users report that VM2 cannot receive SSH connections from VM1. You need to identify which NSG rule blocks the traffic, with the least administrative effort. Which Network Watcher feature should you use?
A. Next hop B. IP flow verify C. Connection monitor D. Packet capture
<details><summary>Réponse</summary>

**B. IP flow verify** : on donne sens, protocole, IP:port locale/distante, il renvoie Allow/Deny **et le nom de la règle**. A : Next hop diagnostique le **routage**, pas le filtrage. C : surveillance continue, trop lourd pour un diagnostic ponctuel et ne nomme pas la règle. D : la capture montre les paquets, pas la règle NSG responsable.
</details>

**Q9.** *(Troubleshoot load balancing)* A Standard public load balancer has two backend VMs running a web app on TCP 8080. The health probe is HTTP on port 80, path `/health`. Both backends show as unhealthy. The NSG on the backend subnet contains a rule priority 4000 *Deny Any from Any*. Which two actions should you perform? (Choose two.)
A. Change the probe to port 8080 (or make the app answer on 80/health).
B. Add an NSG rule with priority lower than 4000 that allows the AzureLoadBalancer service tag.
C. Upgrade the load balancer to the Basic SKU.
D. Enable session persistence (Client IP).
E. Add an outbound rule to the load balancer.
<details><summary>Réponse</summary>

**A et B.** A : la sonde doit viser un port/chemin où l'application répond vraiment. B : la règle Deny 4000 passe **avant** la règle par défaut 65001 *AllowAzureLoadBalancerInBound* et bloque la sonde (168.63.129.16) ; il faut une règle Allow AzureLoadBalancer avec un numéro < 4000. C : Basic est retiré (et n'aiderait pas). D : la persistance change la répartition, pas la santé. E : une outbound rule gère le SNAT sortant, sans rapport avec la sonde.
</details>

**Q10.** *(Configure Azure DNS)* VNet1 is linked to private zone contoso.internal with autoregistration enabled. You also need VMs in VNet1 to be automatically registered in private zone fabrikam.internal. What should you do?
A. Create a second virtual network link from VNet1 to fabrikam.internal with autoregistration enabled.
B. You can't: a virtual network can have autoregistration enabled for only one private DNS zone. Link VNet1 to fabrikam.internal without autoregistration and create records manually (or automate).
C. Enable autoregistration on the VMs' NICs.
D. Peer VNet1 with a VNet that is linked to fabrikam.internal.
<details><summary>Réponse</summary>

**B.** Un VNet ne peut avoir l'autoregistration activée que vers **une seule** zone privée ; il peut en revanche être lié à d'autres zones **en résolution seule**. A : refusé pour cette raison. C : ce réglage n'existe pas sur la NIC. D : le peering ne transmet ni la résolution ni l'enregistrement d'une zone privée ; seul un *virtual network link* le fait.
</details>

**Q11.** *(Configure public IP addresses / virtual networks)* In June 2026 you deploy a new VNet and a Linux VM with the current Azure Resource Manager API. The VM has no public IP and is not behind a load balancer. `apt update` fails with a timeout. You need outbound internet access with a stable, Microsoft-recommended solution. What should you do?
A. Assign a Basic SKU public IP with dynamic allocation to the NIC.
B. Associate a NAT gateway with the VM's subnet.
C. Add a UDR 0.0.0.0/0 with next hop type Internet.
D. Enable a service endpoint for Microsoft.Storage.
<details><summary>Réponse</summary>

**B.** Avec une API publiée après le 31 mars 2026, les sous-réseaux des nouveaux VNets sont **privés** par défaut (pas d'accès sortant implicite) ; la **NAT gateway** est la méthode explicite recommandée. A : les IP Basic sont retirées depuis le 30/09/2025. C : une UDR `Internet` ne fonctionne justement pas dans un sous-réseau privé sans méthode sortante explicite. D : un service endpoint ne concerne que le service Azure ciblé, pas les dépôts Ubuntu sur Internet.
</details>

**Q12.** *(Configure an internal or public load balancer)* You deploy two firewall NVAs in a hub VNet and must load-balance all TCP and UDP traffic on all ports to them, for traffic coming from spokes through UDRs. What should you configure?
A. A Standard public load balancer with one rule per port
B. A Standard internal load balancer with an HA ports rule, and UDRs pointing to its frontend IP
C. An Application Gateway with a WAF policy
D. A Standard internal load balancer with an inbound NAT rule per NVA
<details><summary>Réponse</summary>

**B.** Une règle **HA ports** (`protocol All`, `port 0`) répartit tous les flux TCP/UDP sur tous les ports ; elle n'existe que sur un **ILB Standard** ; les UDR des spokes visent l'IP frontale de l'ILB (next hop `VirtualAppliance`). A : HA ports non supporté sur LB public, et une règle par port est ingérable. C : couche 7 HTTP(S) seulement. D : une NAT rule envoie un port vers **une** VM, ce n'est pas de la répartition.
</details>

## Auto-test
1. NSG entrant : priorité 100 Deny TCP 3389 depuis Internet, priorité 200 Allow TCP 3389 depuis 203.0.113.10. L'IP 203.0.113.10 peut-elle faire du RDP ?
<details><summary>Réponse</summary>Non. 203.0.113.10 fait partie du tag Internet : la règle 100 (Deny) correspond en premier et l'évaluation s'arrête.</details>

2. VNet-A ↔ VNet-B et VNet-B ↔ VNet-C sont appairés. Les VM de A joignent-elles C ? Deux solutions ?
<details><summary>Réponse</summary>Non (non transitif). Créer un peering A↔C, ou faire de B un hub avec NVA/Azure Firewall + UDR dans A et C (+ IP forwarding + <em>Allow forwarded traffic</em>). Alternative à grande échelle : Azure Virtual Network Manager.</details>

3. Un compte de stockage doit être joignable depuis le datacenter on-prem via ExpressRoute, sans exposition publique. Quoi déployer ?
<details><summary>Réponse</summary>Un <strong>private endpoint</strong> (sous-ressource blob) + zone DNS privée <code>privatelink.blob.core.windows.net</code> liée au VNet, un forwarder DNS on-prem vers Azure DNS Private Resolver, puis désactiver l'accès public.</details>

4. Quel outil Network Watcher indique quelle règle NSG bloque un flux précis ?
<details><summary>Réponse</summary><strong>IP flow verify</strong> (il renvoie Allow/Deny et le nom de la règle ; NSG diagnostics fait de même pour VMSS/App Gateway). <em>Effective security rules</em> liste toutes les règles appliquées, sans tester un flux.</details>

5. Combien d'adresses utilisables dans un sous-réseau /27 ?
<details><summary>Réponse</summary>32 − 5 réservées = <strong>27</strong>.</details>

## Sources
- Guide d'étude AZ-104 (compétences au 17 avril 2026) : https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104
- Azure Virtual Network FAQ (IP réservées, /29, peering) : https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-faq
- Default outbound access : https://learn.microsoft.com/en-us/azure/virtual-network/ip-services/default-outbound-access
- Subnet delegation : https://learn.microsoft.com/en-us/azure/virtual-network/subnet-delegation-overview
- Private IP addresses (dynamic/static) : https://learn.microsoft.com/en-us/azure/virtual-network/ip-services/private-ip-addresses
- Name resolution for VMs (Azure-provided DNS, custom DNS servers) : https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-name-resolution-for-vms-and-role-instances
- Virtual network peering : https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-peering-overview
- Public IP addresses : https://learn.microsoft.com/en-us/azure/virtual-network/ip-services/public-ip-addresses
- Traffic routing / UDR : https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-udr-overview
- NSG overview : https://learn.microsoft.com/en-us/azure/virtual-network/network-security-groups-overview
- How NSGs filter traffic : https://learn.microsoft.com/en-us/azure/virtual-network/network-security-group-how-it-works
- Application security groups : https://learn.microsoft.com/en-us/azure/virtual-network/application-security-groups
- Network Watcher overview : https://learn.microsoft.com/en-us/azure/network-watcher/network-watcher-overview
- Bastion SKU comparison : https://learn.microsoft.com/en-us/azure/bastion/bastion-sku-comparison
- Bastion configuration settings : https://learn.microsoft.com/en-us/azure/bastion/configuration-settings
- Bastion quickstart (*Deploy Bastion* par défaut = Standard, Developer) : https://learn.microsoft.com/en-us/azure/bastion/quickstart-host-portal
- Azure Virtual Network Manager, limites (1 000 spokes, connected group 250 / 3 000 VNets) : https://learn.microsoft.com/en-us/azure/virtual-network-manager/concept-limitations
- Azure Firewall FAQ (`AzureFirewallSubnet` /26) : https://learn.microsoft.com/en-us/azure/firewall/firewall-faq
- Azure Storage, règles réseau (400 virtual network rules par compte) : https://learn.microsoft.com/en-us/azure/storage/common/storage-network-security
- Limites d'abonnement réseau (NSG, ASG, peerings, route tables, Network Watcher) : https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits
- Service endpoints : https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-service-endpoints-overview
- Service endpoint policies : https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-service-endpoint-policies-overview
- Private endpoint : https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-overview
- Private endpoint DNS : https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-dns
- DNS zones and records : https://learn.microsoft.com/en-us/azure/dns/dns-zones-records
- Alias records : https://learn.microsoft.com/en-us/azure/dns/dns-alias
- Private DNS autoregistration : https://learn.microsoft.com/en-us/azure/dns/private-dns-autoregistration
- Load Balancer SKUs : https://learn.microsoft.com/en-us/azure/load-balancer/skus
- Load Balancer components : https://learn.microsoft.com/en-us/azure/load-balancer/components
- Load Balancer distribution modes : https://learn.microsoft.com/en-us/azure/load-balancer/distribution-mode-concepts
- Load Balancer troubleshooting : https://learn.microsoft.com/en-us/troubleshoot/azure/load-balancer/troubleshoot-common-problems/load-balancer-troubleshoot
- CLI : https://learn.microsoft.com/en-us/cli/azure/network/watcher · https://learn.microsoft.com/en-us/cli/azure/network/bastion · https://learn.microsoft.com/en-us/cli/azure/network/private-endpoint
