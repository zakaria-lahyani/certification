# 4. Réseau virtuel — 15–20 %
> AZ-104 · [Programme](../README.md) · [Suivi](../suivi.md)

*Fiche vérifiée le 20/12/2026 sur Microsoft Learn. Guide d'étude : compétences au **17 avril 2026** (toujours en vigueur ; page mise à jour le 30/11/2026, aucun changement sur ce domaine).*

## Fiches détaillées par sujet
- [VNet et sous-réseaux](04-reseau/01-vnet-sous-reseaux.md) — IP réservées, calcul CIDR, sous-réseaux imposés, délégation, sous-réseaux privés 2026, IP privées et publiques
- [Peering](04-reseau/02-peering.md) — liens et états, réglages, gateway transit, non-transitivité, spoke vers spoke via NVA, AVNM
- [Routage UDR](04-reseau/03-routage-udr.md) — routes système, route tables, next hops, sélection des routes, propagation BGP, IP forwarding, forced tunneling
- [NSG et ASG](04-reseau/04-nsg-asg.md) — règles et priorités, règles par défaut, ordre sous-réseau / NIC, walk-through, règles effectives, ASG
- [Accès privé](04-reseau/05-acces-prive.md) — Bastion et ses SKU, service endpoints et policies, private endpoints, zones privatelink
- [DNS](04-reseau/06-dns.md) — zones publiques, délégation, alias records, zones privées et autoregistration, DNS du VNet, Private Resolver
- [Load Balancer](04-reseau/07-load-balancer.md) — SKU Standard, composants, sondes, HA ports, outbound rules, checklist de dépannage
- [Network Watcher](04-reseau/08-network-watcher.md) — IP flow verify, NSG diagnostics, next hop, connection troubleshoot et monitor, packet capture, flow logs

## Ce qu'il faut maîtriser

### Réseaux virtuels et sous-réseaux

- Un VNet = un espace d'adresses (CIDR privé) **dans une seule région** (il couvre les zones de disponibilité) et un abonnement ; découpé en sous-réseaux qui ne se chevauchent pas.
- **5 adresses réservées par sous-réseau** : `.0` (réseau), `.1` (passerelle par défaut), `.2` et `.3` (DNS Azure), dernière (broadcast). Le plus petit sous-réseau IPv4 est **/29**, le plus grand /2 ; un sous-réseau IPv6 fait exactement /64.
- La **première IP attribuable** à une VM est donc `.4`.
- Sous-réseaux au nom imposé : `GatewaySubnet` (VPN/ExpressRoute), `AzureBastionSubnet` (/26 min), `AzureFirewallSubnet`.
- **Délégation de sous-réseau** : réserve un sous-réseau à un service PaaS injecté (ex. Azure Container Instances, App Service VNet integration, SQL MI, Databricks). Le service y pose ses *Network Intent Policies*. Un sous-réseau délégué **ne peut pas héberger de private endpoint** ; il faut retirer la délégation avant de supprimer le sous-réseau.
- On ne peut **pas déplacer** un VNet qui a un peering (supprimer le peering d'abord).
- **IP privée d'une NIC** : **Dynamic** (défaut, prochaine adresse libre, pas forcément la suivante) ou **Static** (adresse choisie dans le sous-réseau). Une IP privée dynamique **n'est pas libérée** par un arrêt/désallocation : seulement si la NIC est supprimée, change de sous-réseau, ou passe en statique avec une autre adresse. Passer en Static garde par défaut l'adresse actuelle. Ne jamais configurer l'IP **dans l'OS** : on la fixe sur la NIC Azure (DHCP côté OS).
```bash
az network nic ip-config update -g rg --nic-name nic-vm1 -n ipconfig1 --private-ip-address 10.0.1.10   # devient Static
```

**Planification CIDR : combien d'IP utilisables ?** (formule : 2^(32 − préfixe) − 5)

| Préfixe | Adresses | Utilisables Azure | Usage typique |
|---|---|---|---|
| /16 | 65 536 | 65 531 | Espace d'adresses d'un VNet |
| /24 | 256 | **251** | Sous-réseau applicatif |
| /25 | 128 | 123 | |
| /26 | 64 | **59** | `AzureBastionSubnet` minimum |
| /27 | 32 | **27** | `GatewaySubnet` minimum (sauf SKU VPN Basic : /29) |
| /28 | 16 | 11 | |
| /29 | 8 | **3** | Plus petit sous-réseau possible |

> Méthode d'examen : « J'ai besoin de 50 VM + 10 % de marge » → 55 IP → /26 (59) suffit, /27 (27) non.

**Accès sortant par défaut (*default outbound access*) : changement 2026**
- Historiquement, une VM sans méthode sortante explicite recevait une **IP publique sortante implicite** (appartenant à Microsoft, pouvant changer).
- **Pour les versions d'API publiées après le 31 mars 2026**, les sous-réseaux des **nouveaux VNets** ont `defaultOutboundAccess = false` par défaut : ce sont des **sous-réseaux privés**. Le portail le faisait déjà. Les déploiements avec une ancienne version d'API gardent l'ancien comportement.
- **Les VNets existants ne changent pas** (VM existantes et nouvelles y gardent l'accès par défaut, sauf si on rend le sous-réseau privé).
- Méthodes sortantes **explicites** : **NAT gateway** (recommandée), **Standard Load Balancer avec outbound rules**, **IP publique Standard sur la NIC**, **NVA/Azure Firewall via UDR**.
- Pièges : changer un sous-réseau privé ↔ non privé exige un **stop/deallocate** des VM ; une UDR de next hop `Internet` ne fonctionne pas dans un sous-réseau privé ; Windows Update/activation ont besoin d'une sortie explicite ; le Storage de la **même région** reste joignable.
```bash
az network vnet subnet update -g rg --vnet-name vnet1 -n app --default-outbound false   # rendre privé
```

**Peering**

| Paramètre (de chaque côté) | Flag CLI | Effet |
|---|---|---|
| *Allow access to remote VNet* | `--allow-vnet-access` | Autorise le trafic entre les deux VNets |
| *Allow forwarded traffic* | `--allow-forwarded-traffic` | Accepte le trafic qui **ne vient pas** du VNet pair (relayé par une NVA). À cocher **côté VNet qui reçoit** le trafic relayé |
| *Allow gateway transit* | `--allow-gateway-transit` | Le hub partage sa passerelle VPN/ER (ou Route Server) |
| *Use remote gateways* | `--use-remote-gateways` | Le spoke utilise la passerelle du hub (il ne peut pas avoir sa propre passerelle) |

- Peering **régional** ou **global** (entre régions), entre abonnements et même entre **tenants Entra** différents. Les deux supportent le **gateway transit**.
- Il faut **deux liens** (un dans chaque VNet). Un seul lien = statut **Initiated** ; un lien supprimé = **Disconnected** (supprimer et recréer les deux).
- **Espaces d'adresses qui se chevauchent = peering impossible.** On peut redimensionner l'espace d'un VNet appairé sans coupure, puis **synchroniser** le peering.
- *Use remote gateways* n'est activable que sur **un seul** peering d'un VNet.
- Global peering : impossible de joindre le **frontend d'un Basic Load Balancer** (retiré) ; aucun souci avec Standard.
- Pas de limite de bande passante propre au peering ; trafic sur le backbone Microsoft ; **création gratuite, données entrantes/sortantes facturées**.
- *Subnet peering* (nouveau) : appairer seulement certains sous-réseaux au lieu de tout l'espace d'adresses.

**Hub-and-spoke : le cas qui tombe à l'examen**

```
        spoke1 10.1.0.0/16 ──peering── hub 10.0.0.0/16 ──peering── spoke2 10.2.0.0/16
                                      (NVA 10.0.1.4 / Azure Firewall / VPN gateway)
```

- **Non transitif** : hub↔spoke1 et hub↔spoke2 ne donnent **pas** spoke1↔spoke2. Dans spoke1, la destination 10.2.x tombe sur la route système `10.0.0.0/8 → None` : paquet **jeté**.

| Solution spoke1 ↔ spoke2 | Ce qu'il faut configurer |
|---|---|
| Peering direct spoke1↔spoke2 | 2 liens supplémentaires ; ingérable à 50 spokes (maillage) |
| **NVA ou Azure Firewall dans le hub** | UDR dans spoke1 (`10.2.0.0/16 → VirtualAppliance 10.0.1.4`) et spoke2 (`10.1.0.0/16 → 10.0.1.4`) + **IP forwarding** (NIC + OS) + *Allow forwarded traffic* sur les peerings |
| **Azure Virtual Network Manager** | *Connectivity configuration* hub-and-spoke avec connectivité directe entre spokes, ou *mesh* (jusqu'à 1 000 spokes / 3 000 VNets en mesh) |
| Virtual WAN | Hub managé, routage transitif intégré |

**Adresses IP publiques**
- **Basic retiré le 30 septembre 2025** : il ne reste en pratique que **Standard** (v1, ou v2 réservée à la NAT gateway v2).
- Standard : allocation **statique uniquement**, **fermée par défaut** à l'entrée (un **NSG** doit autoriser), zonale ou **zone-redundant** (les IP Standard « sans zone » sont désormais zone-redundant dans les régions à zones). La zone ne peut pas être changée après création.
- Dynamique (Basic seulement) = IP libérée à l'arrêt/désallocation ; statique = conservée jusqu'à suppression (on ne choisit pas l'adresse).
- Associables à : NIC de VM, VMSS (via *public IP prefix*), load balancer public, VPN/ER gateway, NAT gateway, Application Gateway, Azure Firewall, Bastion, Route Server, API Management.
- *Public IP prefix* : bloc d'adresses publiques contiguës. *DNS name label* : `label.region.cloudapp.azure.com`. Le SKU de l'IP doit correspondre à celui du load balancer.

**Routes définies par l'utilisateur (UDR)**
- Azure crée des **routes système** pour chaque sous-réseau : espace du VNet → `Virtual network`, `0.0.0.0/0 → Internet`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `100.64.0.0/10` → `None`. Plus des routes optionnelles : `VNet peering`, `Virtual network gateway` (BGP/local network gateway), `VirtualNetworkServiceEndpoint`.
- Une *route table* s'associe à **zéro, un ou plusieurs sous-réseaux** (jamais à une NIC). **Une seule table par sous-réseau.** Même région et même abonnement que la route table. 400 routes par table par défaut.
- Choix : **préfixe le plus long** d'abord ; à préfixe égal : **UDR > BGP > système**. Exception : les routes système VNet / peering / service endpoint restent préférées même face à une route BGP plus précise, et une route `VirtualNetworkServiceEndpoint` **ne peut pas** être remplacée.
- Option de la route table *Propagate gateway routes* = **No** (`--disable-bgp-route-propagation`) : les routes VPN/ER n'arrivent plus dans le sous-réseau. Ne jamais la désactiver sur `GatewaySubnet`.
- NVA : activer **IP forwarding** sur la NIC Azure **et** dans l'OS. Mettre la NVA dans **un autre sous-réseau** que les VM qu'elle filtre (sinon boucle).
- **Forced tunneling** : `0.0.0.0/0 → VirtualAppliance` (ou passerelle VPN). Tout le trafic, même vers les IP publiques des services Azure, passe par la NVA, sauf les préfixes des service endpoints (plus longs). Les VM ne sont plus joignables directement depuis Internet. Ne pas mettre de `0.0.0.0/0` dans une route table associée au `GatewaySubnet`.
- **Service tag** possible comme préfixe d'UDR (`--address-prefix Storage`), 25 routes à service tag max par table.

| Next hop (portail) | Valeur CLI | Usage | Piège |
|---|---|---|---|
| Virtual appliance | `VirtualAppliance` | NVA / Azure Firewall / ILB devant des NVA | Exige `--next-hop-ip-address` ; IP joignable directement (VNet ou VNet appairé) |
| Virtual network gateway | `VirtualNetworkGateway` | Forcer vers la passerelle | Supporté **seulement pour une VPN gateway** (pas ExpressRoute) |
| Virtual network | `VnetLocal` | Rester dans le VNet (surcharger une route plus large) | |
| Internet | `Internet` | Sortie Internet explicite, ou garder les IP Azure sur le backbone | Cassé dans un sous-réseau privé sans sortie explicite |
| None | `None` | **Jeter** le trafic | |
| *(impossible en UDR)* | `VNetPeering`, `VirtualNetworkServiceEndpoint` | Créées par Azure uniquement | |

Exemple : table effective du sous-réseau de spoke1 (VNet 10.1.0.0/16, appairé au hub 10.0.0.0/16) :

| Source | Préfixe | Next hop | État |
|---|---|---|---|
| Default | 10.1.0.0/16 | Virtual network | Active |
| Default | 10.0.0.0/16 | VNet peering | Active |
| User | 10.2.0.0/16 | Virtual appliance 10.0.1.4 | Active |
| Default | 0.0.0.0/0 | Internet | Invalid (remplacée par la UDR ci-dessous) |
| User | 0.0.0.0/0 | Virtual appliance 10.0.1.4 | Active |

→ 10.0.5.9 : peering (/16 plus précis que /0) · 10.2.1.4 : NVA (UDR /16) · 8.8.8.8 : NVA (seule la /0 correspond, la UDR bat la route système). Note : quand une UDR `0.0.0.0/0` est ajoutée, Azure retire les routes système `None` (10.0.0.0/8, 192.168.0.0/16, 100.64.0.0/10) de ce sous-réseau (exemple officiel du doc UDR).

```bash
az network route-table create -g rg -n rt-spoke1 --disable-bgp-route-propagation true
az network route-table route create -g rg --route-table-name rt-spoke1 -n to-spoke2 \
  --address-prefix 10.2.0.0/16 --next-hop-type VirtualAppliance --next-hop-ip-address 10.0.1.4
az network vnet subnet update -g rg --vnet-name vnet-spoke1 -n app --route-table rt-spoke1
az network nic update -g rg -n nic-nva --ip-forwarding true
az network nic show-effective-route-table -g rg -n nic-s1 -o table
```

**Dépanner la connectivité (Network Watcher, activé automatiquement dans la région à la création d'un VNet)**

| Question | Outil |
|---|---|
| « Ce paquet est-il autorisé, et **par quelle règle** ? » (VM, IP:port) | **IP flow verify** (`az network watcher test-ip-flow`) |
| Même chose pour VMSS / App Gateway, avec IP, préfixe ou service tag | **NSG diagnostics** |
| « Où part ce paquet ? » (type de next hop + route table) | **Next hop** (`az network watcher show-next-hop`) |
| « Quelles règles NSG s'appliquent à cette NIC (sous-réseau + NIC + agrégat) ? » | **Effective security rules** (`az network nic list-effective-nsg`) |
| « Quelles routes sont appliquées ? » | **Effective routes** de la NIC |
| « Puis-je joindre cette IP/FQDN:port maintenant ? » (test ponctuel) | **Connection troubleshoot** |
| Surveillance continue, Azure + hybride | **Connection monitor** |
| Capturer le trafic d'une VM | **Packet capture** |
| Passerelle VPN en panne | **VPN troubleshoot** |
| Journaliser les flux | **VNet flow logs** (les **NSG flow logs** ne peuvent plus être créés, retrait le **30 septembre 2027**) + Traffic analytics |

### Accès sécurisé

**NSG (Network Security Group)**
- Règle = nom + **priorité** + source + port source + destination + port destination + protocole (TCP, UDP, ICMP, ESP, AH, Any) + sens + **Allow/Deny**. Priorité **100 à 4096** : **le plus petit numéro gagne**, l'évaluation **s'arrête** à la première règle qui correspond. Deux règles ne peuvent pas avoir la même priorité dans le même sens.
- **Stateful** : la réponse d'un flux autorisé repasse automatiquement. Modifier/supprimer une règle n'affecte que les **nouvelles** connexions.
- Règles par défaut (non supprimables, contournables par une règle de numéro plus petit) :

| Sens | 65000 | 65001 | 65500 |
|---|---|---|---|
| Entrant | **AllowVNetInBound** (VirtualNetwork → VirtualNetwork) | **AllowAzureLoadBalancerInBound** (AzureLoadBalancer → tout) | **DenyAllInbound** |
| Sortant | **AllowVnetOutBound** (VirtualNetwork → VirtualNetwork) | **AllowInternetOutBound** (tout → Internet) | **DenyAllOutBound** |

- Le tag `VirtualNetwork` inclut l'espace du VNet, les **VNets appairés** et les réseaux on-prem connectés : par défaut, tout le trafic privé est autorisé.
- Associé à un **sous-réseau** et/ou une **NIC** (même NSG réutilisable). **Entrant** : NSG du sous-réseau **puis** NSG de la NIC. **Sortant** : NIC **puis** sous-réseau. Même ordre pour le trafic **intra-sous-réseau**. Si les deux niveaux ont un NSG, le flux doit être autorisé **par les deux** ; si un niveau n'a pas de NSG, seul l'autre filtre.
- Entrant : le NSG voit l'**IP privée** (après traduction de l'IP publique). Sortant : avant la traduction.
- Sources/destinations : Any, IP, CIDR, **service tag** (`Internet`, `VirtualNetwork`, `AzureLoadBalancer`, `Storage`, `Storage.WestEurope`, `Sql`…), **ASG**.
- **Augmented rules** : plusieurs IP/plages et plusieurs ports dans une règle (mais **un seul** service tag ou ASG par champ).
- Les IP plateforme `168.63.129.16` et `169.254.169.254` (DHCP, DNS, IMDS, sonde) ne sont **pas** filtrées par défaut par les NSG.
- *Security admin rules* (Azure Virtual Network Manager) : évaluées **avant** les NSG ; *Always allow* et *Deny* court-circuitent les NSG.
- **ASG (Application Security Group)** : regroupe des NIC par rôle (web, db) pour écrire `asg-web → asg-db:1433` sans IP. Toutes les NIC d'un ASG doivent être dans le **même VNet** ; une règle « ASG source → ASG destination » exige les deux ASG dans le même VNet. Une NIC peut appartenir à plusieurs ASG.
```bash
az network nsg create -g rg -n nsg-web
az network asg create -g rg -n asg-web
az network nsg rule create -g rg --nsg-name nsg-web -n allow-https --priority 100 \
  --direction Inbound --access Allow --protocol Tcp --destination-port-ranges 443 \
  --source-address-prefixes Internet --destination-asgs asg-web
az network vnet subnet update -g rg --vnet-name vnet1 -n web --nsg nsg-web
az network nic ip-config update -g rg --nic-name nic-web1 -n ipconfig1 --asgs asg-web
```

**Évaluer les règles effectives : walk-through complet**

VM-web (10.0.1.4) dans `snet-web`. NSG-SUBNET associé au sous-réseau, NSG-NIC associé à la NIC.

| NSG | Sens | Prio | Nom | Source | Port dest. | Proto | Action |
|---|---|---|---|---|---|---|---|
| NSG-SUBNET | In | 100 | allow-https | Internet | 443 | TCP | Allow |
| NSG-SUBNET | In | 200 | allow-ssh-admin | 10.0.9.0/24 | 22 | TCP | Allow |
| NSG-NIC | In | 100 | deny-ssh-jump | 10.0.9.10 | 22 | TCP | Deny |
| NSG-NIC | In | 110 | allow-ssh-vnet | VirtualNetwork | 22 | TCP | Allow |
| NSG-NIC | In | 120 | allow-https | Internet | 443 | TCP | Allow |
| NSG-NIC | Out | 100 | deny-smtp | *(VM)* → Internet | 25 | TCP | Deny |
| *(les deux)* | | 65000+ | règles par défaut | | | | |

| Flux testé | 1er NSG évalué | 2e NSG évalué | Verdict |
|---|---|---|---|
| A. 203.0.113.5 → 10.0.1.4:443 (entrant) | SUBNET : 100 allow-https → OK | NIC : 120 allow-https → OK | **Autorisé** |
| B. 10.0.9.10 → 10.0.1.4:22 (entrant) | SUBNET : 200 allow-ssh-admin → OK | NIC : **100 deny-ssh-jump** | **Refusé** (par la NIC) |
| C. 203.0.113.5 → 10.0.1.4:80 (entrant) | SUBNET : aucune règle custom, ni 65000 ni 65001 → **65500 DenyAllInbound** | jamais évalué | **Refusé** (par le sous-réseau) |
| D. 10.0.1.4 → 198.51.100.7:25 (sortant) | **NIC d'abord** : 100 deny-smtp | jamais évalué | **Refusé** (par la NIC) |

Variante : 10.0.9.20 → :22 passe SUBNET 200 puis NIC 110 (VirtualNetwork) → **autorisé**. IP flow verify sur le flux B renvoie `Access: Deny` + `ruleName: …/deny-ssh-jump`.

**Azure Bastion**
- RDP/SSH **depuis le portail (HTML5, TLS 443)** vers l'IP **privée** des VM : pas d'IP publique sur les VM, pas de 3389/22 exposé sur Internet (le NSG des VM doit autoriser 3389/22 **depuis Bastion**).
- SKU dédiés (Basic, Standard, Premium) : sous-réseau **`AzureBastionSubnet` /26 ou plus**, dans le même VNet et le même RG, sans autre ressource ; IP publique **Standard, statique** (sauf Premium *private-only*).

| SKU | À retenir |
|---|---|
| **Developer** | **Gratuit**, ressource **partagée**, **1 VM à la fois**, **pas de peering**, ni sous-réseau dédié ni IP publique, régions limitées (dont France Central, West/North Europe). Dev/test seulement |
| **Basic** | Dédié, **2 instances fixes** (40 RDP / 80 SSH), VNets appairés OK |
| **Standard** | + **native client** (`az network bastion ssh/rdp/tunnel`), **IP-based connection**, ports personnalisés, **shareable link**, upload/download de fichiers, RDP vers Linux / SSH vers Windows, désactiver copier/coller, **host scaling 2–50** instances. SKU par défaut du portail et de la CLI |
| **Premium** | Standard + **session recording** + déploiement **private-only** (sans IP publique) |

- Kerberos et Key Vault (clés SSH) : tous les SKU. On peut **monter** de SKU (~10 min), **pas descendre** (supprimer et recréer).
```bash
az network bastion create -g rg -n bas-dev --sku Developer --vnet-name vnet1
az network bastion create -g rg -n bas-std --sku Standard --vnet-name vnet1 --public-ip-address pip-bas --enable-tunneling
```

**Service endpoint vs private endpoint**

| | Service endpoint | Private endpoint (Private Link) |
|---|---|---|
| Ce que c'est | Option **du sous-réseau** vers un service (`Microsoft.Storage`, `Microsoft.Sql`, `Microsoft.KeyVault`…) | **NIC avec IP privée** de ton VNet pour **une ressource précise** (et un sous-ressource : `blob`, `file`, `dfs`…) |
| Chemin du trafic | Backbone Azure, route `VirtualNetworkServiceEndpoint`, la **source** devient l'IP privée de la VM | Vers l'IP privée du PE, puis Private Link |
| IP du service | Reste **publique** | **Privée** (dans ton VNet) |
| DNS | Rien ne change (le nom résout l'IP publique) | Zone **`privatelink.*`** obligatoire (ex. `privatelink.blob.core.windows.net`), liée aux VNets qui résolvent |
| Depuis on-prem (VPN/ER) | **Non** (il faudrait autoriser les IP publiques NAT dans le pare-feu du service) | **Oui** (+ forwarder DNS / Azure DNS Private Resolver) |
| Depuis un VNet appairé | Seulement si le service endpoint est activé **sur ses propres sous-réseaux** | **Oui** (peering régional et global) |
| Côté service | *Virtual network rule* dans le pare-feu du service | Peut **désactiver l'accès public** |
| Exfiltration | Tous les comptes du service, sauf **service endpoint policy** (Storage uniquement) | Limité à **la** ressource |
| Région | Storage : toute région ; **SQL : même région** | PE dans la région/abonnement du VNet ; ressource dans n'importe quelle région |
| Coût | **Gratuit** | Payant (heure + Go traités) |

- Activer un service endpoint coupe les connexions TCP ouvertes vers le service (bascule d'IP source) et casse les règles de pare-feu basées sur l'IP publique.
- **Service endpoint policy** : liste blanche de comptes Storage (compte, RG ou abonnement) appliquée au sous-réseau ; tout le reste est refusé ; même région et abonnement que le VNet.
- Private endpoint : approbation **automatique** (droits RBAC sur la ressource) ou **manuelle** (*Pending* → le propriétaire approuve) ; un PE par sous-ressource (blob et file = 2 PE) ; NSG/UDR sur un PE seulement si les *network policies* du sous-réseau sont activées ; pas de PE dans un sous-réseau délégué.
- Résolution : `monstockage.blob.core.windows.net` → CNAME `monstockage.privatelink.blob.core.windows.net` → A 10.0.2.4 **si** la VM utilise un DNS qui voit la zone privée ; sinon → IP publique.
```bash
az network vnet subnet update -g rg --vnet-name vnet1 -n app --service-endpoints Microsoft.Storage
az network private-endpoint create -g rg -n pe-blob --vnet-name vnet-hub --subnet snet-pe \
  --private-connection-resource-id $SA_ID --group-id blob --connection-name pe-blob-conn
az network private-dns zone create -g rg -n privatelink.blob.core.windows.net
az network private-dns link vnet create -g rg -z privatelink.blob.core.windows.net -n link-hub \
  --virtual-network vnet-hub --registration-enabled false
az network private-endpoint dns-zone-group create -g rg --endpoint-name pe-blob -n default \
  --private-dns-zone privatelink.blob.core.windows.net --zone-name blob
```

### Noms et répartition de charge

**Azure DNS**
- **Zone publique** : héberge un domaine (Azure DNS **ne vend pas** de domaines). **Délégation** : copier les **4 serveurs NS** attribués à la zone dans le registrar. Une sous-zone (`app.contoso.com`) se délègue par un **enregistrement NS** dans la zone parente.
- Types : A, AAAA, CAA, CNAME, MX, NS, PTR, SOA, SRV, TXT (SPF = TXT). Les NS et SOA de l'apex sont créés automatiquement. **Pas de CNAME à l'apex** ni de CNAME à côté d'un autre enregistrement du même nom. TTL au niveau du *record set*.
- **Alias record** (types **A, AAAA, CNAME**) : pointe vers une **ressource Azure** et suit ses changements : **IP publique Standard**, **Traffic Manager**, **Azure CDN**, **Front Door**, ou **un autre record set de la même zone**. Permet de viser l'**apex** ; si la ressource est supprimée, le record devient vide (pas de *dangling DNS*).
- **Zone privée** : résolution dans les VNets **liés** (*virtual network link*). **Autoregistration** : crée un A pour la **NIC principale de chaque VM** (VM uniquement, pas d'ILB), supprimé quand la VM est supprimée ; un VNet ne peut avoir l'autoregistration que vers **une seule** zone privée (mais peut être lié sans autoregistration à d'autres, et une zone peut être liée à plusieurs VNets) ; **pas de PTR**.
- Un VNet **non lié** à la zone privée ne la résout pas, même s'il est appairé. On-prem : **Azure DNS Private Resolver** (ou forwarder) vers `168.63.129.16`.
```bash
az network dns zone create -g rg -n contoso.com                  # puis lire les NS
az network dns record-set a add-record -g rg -z contoso.com -n www -a 20.1.2.3
az network private-dns zone create -g rg -n contoso.internal
az network private-dns link vnet create -g rg -z contoso.internal -n lien-hub \
  --virtual-network vnet-hub --registration-enabled true
```

**Serveurs DNS du VNet et résolution fournie par Azure**

| Option (VNet > *DNS servers*) | Ce qu'elle résout | À retenir |
|---|---|---|
| **Default (Azure-provided)** — défaut | Noms d'hôte des VM **du même VNet** (suffixe `internal.cloudapp.net`, sans FQDN) + noms publics | Aucune config ; portée **un seul VNet** (pas les VNets appairés) ; pas d'enregistrements manuels ; IP `168.63.129.16` |
| **Custom** (IP de serveurs DNS) | Ce que résolvent tes serveurs (AD DS, forwarder…) | Au moins une IP, sinon Azure garde le DNS par défaut ; un serveur custom doit **transférer** vers `168.63.129.16` pour résoudre les noms Azure et les zones privées |

- DNS défini sur la **NIC** > DNS défini sur le **VNet** (priorité à la NIC).
- Après un changement de serveurs DNS : **renouveler le bail DHCP** des VM (`ipconfig /renew`, ou redémarrage) ; ne jamais coder les serveurs DNS dans l'OS.
- Résoudre les VM d'**un autre VNet** : zone DNS privée liée aux deux VNets (préféré), Azure DNS Private Resolver ou DNS custom.
```bash
az network vnet update -g rg -n vnet1 --dns-servers 10.0.0.4 10.0.0.5
```

**Azure Load Balancer (couche 4, TCP/UDP)**
- **Public** (frontend IP publique) ou **interne / ILB** (frontend IP privée ; jamais exposé à Internet, joignable depuis le VNet, les VNets appairés et l'on-prem).
- **Basic retiré le 30 septembre 2025** → **Standard** : fermé par défaut à l'entrée (NSG requis ; le trafic interne vers un ILB est autorisé), zone-redundant/zonal, backend IP ou NIC (jusqu'à toute VM/VMSS d'**un seul VNet**), sondes TCP/HTTP/**HTTPS**, outbound rules, HA ports, métriques multidimensionnelles, SLA 99,99 %, joignable via global peering. Le SKU **Gateway** sert aux NVA tierces.
- Composants :

| Composant | Rôle |
|---|---|
| Frontend IP configuration | IP publique (Standard) ou privée ; plusieurs frontends possibles |
| Backend pool | VM/VMSS par NIC ou par IP, **même VNet** ; pas de private endpoint |
| Health probe | TCP, HTTP, HTTPS ; source `168.63.129.16` (tag `AzureLoadBalancer`). Instance en échec = plus de **nouvelles** connexions |
| Load-balancing rule | Frontend:port → **tout** le pool:port (entrant uniquement) |
| **HA ports** | Règle `protocol All`, `port 0` : tous les ports TCP/UDP ; **ILB Standard uniquement** ; cas typique : NVA en haute dispo |
| Inbound NAT rule | Frontend:port → **une VM précise** (ex. 50001 → VM1:22) |
| Outbound rule | SNAT sortant du pool ; **LB public Standard** uniquement |

- Persistance de session : **None** (hash 5-tuple, défaut), **Client IP** (2-tuple), **Client IP and protocol** (3-tuple).
- Limites : une règle ne traverse pas deux VNets ; une VM du pool **ne peut pas** joindre le frontend de son propre ILB ; ICMP non équilibré (sauf ILB + HA ports).
- Besoin couche 7 (URL, TLS, WAF, cookie affinity) → **Application Gateway** ; global HTTP → Front Door ; DNS → Traffic Manager.
```bash
az network lb create -g rg -n ilb-web --sku Standard --vnet-name vnet1 --subnet app \
  --frontend-ip-name fe --private-ip-address 10.0.1.100 --backend-pool-name bepool
az network lb probe create -g rg --lb-name ilb-web -n hp80 --protocol Http --port 80 --path /
az network lb rule create -g rg --lb-name ilb-web -n r80 --protocol Tcp --frontend-port 80 \
  --backend-port 80 --frontend-ip-name fe --backend-pool-name bepool --probe-name hp80
```

**Dépanner un load balancer : checklist**
1. **Health probe** : l'application écoute-t-elle vraiment sur le port (et le chemin HTTP qui renvoie 200) de la sonde ? Métrique **Health Probe Status** ; Standard garde les connexions TCP établies même si toutes les sondes tombent.
2. **NSG** (sous-réseau **et** NIC) : autoriser le port applicatif depuis la source cliente **et** ne pas bloquer le tag **`AzureLoadBalancer`** (une règle custom « Deny Any » à 4000 passe **avant** 65001 et tue la sonde).
3. **Backend** : VM dans le pool, démarrée, même VNet ; pare-feu de l'OS (iptables, Windows Firewall) ; bon port backend dans la règle.
4. **Chemin** : client dans le pool qui appelle son ILB (non supporté) ; UDR qui renvoie le retour via une NVA asymétrique ; LB public Standard sans NSG autorisant (fermé par défaut).
5. **Métriques et outils** : **Data Path Availability**, Health Probe Status, Connection troubleshoot, IP flow verify depuis la VM backend.

### Commandes à reconnaître (lecture, pas récitation)

| Commande | Ce qu'elle fait |
|---|---|
| `az network vnet create --address-prefixes 10.0.0.0/16 --subnet-name app --subnet-prefixes 10.0.1.0/24` | VNet + premier sous-réseau |
| `az network vnet peering create --vnet-name A --remote-vnet B --allow-vnet-access --allow-forwarded-traffic` | **Un** lien de peering (à refaire dans l'autre sens) |
| `az network nsg rule create --priority 100 --direction Inbound --access Deny …` | Règle NSG |
| `az network route-table route create --next-hop-type VirtualAppliance --next-hop-ip-address …` | UDR vers NVA |
| `az network private-endpoint create --group-id blob …` | Private endpoint vers le blob d'un compte |
| `az network private-dns link vnet create --registration-enabled true` | Lier une zone privée (+ autoregistration) |
| `az network lb create --sku Standard --private-ip-address …` | ILB (avec `--public-ip-address` → LB public) |
| `az network watcher test-ip-flow --direction Inbound --local 10.0.1.4:22 --remote 10.0.9.10:* --protocol TCP --vm vm1` | IP flow verify |
| `az network watcher show-next-hop --vm vm1 --source-ip 10.1.1.4 --dest-ip 10.2.1.4` | Next hop |

## Mind map
```mermaid
mindmap
  root((Réseau Azure))
    VNet et sous-réseaux
      Cinq IP réservées
      Plus petit 29
      Sous-réseaux privés 2026
    Peering
      Non transitif
      Deux liens requis
      Gateway transit
      Spoke vers spoke via NVA
    Routage UDR
      Préfixe le plus long
      UDR puis BGP puis système
      IP forwarding NIC et OS
    NSG et ASG
      Petit numéro gagne
      Entrée sous-réseau puis NIC
      Défaut 65000 65001 65500
      ASG même VNet
    Accès privé
      Bastion
        AzureBastionSubnet 26
        Developer gratuit une VM
        Native client Standard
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
      IP flow verify
      Next hop
```

## Cheat codes
- **« Ami de mon ami n'est pas mon ami »** → peering non transitif : peering direct, NVA/Firewall + UDR dans le hub, ou Virtual Network Manager.
- **« Petit numéro, grand chef »** → priorité NSG 100 gagne sur 200 ; la première correspondance arrête l'évaluation.
- **« Entrée : immeuble puis appartement ; sortie : appartement puis immeuble »** → entrant sous-réseau puis NIC, sortant NIC puis sous-réseau.
- **« 0-1-2-3 + dernière »** → les 5 adresses réservées ; **« −5 »** pour tout calcul d'IP utilisables.
- **« Le plus précis gagne, puis U-B-S »** → préfixe le plus long, puis UDR > BGP > Système.
- **« Forwarded = côté qui reçoit »** → *Allow forwarded traffic* se coche sur le peering du VNet qui reçoit le trafic relayé par la NVA.
- **« Service endpoint = autoroute vers une IP publique ; Private endpoint = le service emménage chez toi »** → on-prem ou VNet appairé = private endpoint.
- **« Private endpoint sans DNS = 0 »** → toujours la zone `privatelink.*` liée au VNet qui résout.
- **« Couche 7, URL ou WAF → Application Gateway ; TCP/UDP → Load Balancer »**.
- **« Sonde morte = backend mort »** → vérifier d'abord la health probe et le tag `AzureLoadBalancer` dans le NSG.
- **« Bastion : /26, Developer 1 VM sans peering, Standard client natif, Premium enregistre »**.
- **« Basic est mort (30/09/2025) »** → IP publique et Load Balancer : toujours Standard.
- **« Nouveau VNet 2026 = pas d'Internet implicite »** → NAT gateway.
- **« DNS changé ? Renouvelle le bail »** → `ipconfig /renew` ou redémarrage ; DNS de la NIC prioritaire sur celui du VNet.

## Pièges d'examen
- Croire que spoke1 joint spoke2 via le hub parce que les deux sont appairés au hub : non, il faut NVA/Firewall + UDR (+ IP forwarding + *Allow forwarded traffic*) ou un peering direct.
- Activer *Use remote gateways* alors que le spoke a déjà sa propre passerelle, ou sur deux peerings : refusé.
- Associer une route table à une **NIC** : impossible, c'est au sous-réseau ; une seule table par sous-réseau.
- UDR `Virtual network gateway` pour forcer vers **ExpressRoute** : non supporté (VPN gateway seulement).
- Penser qu'une règle **Deny à 200** bloque le trafic autorisé par une **Allow à 100** : non, la 100 est évaluée d'abord.
- Oublier que l'entrant traverse **les deux** NSG (sous-réseau puis NIC) et que le sortant commence par la **NIC**.
- Croire que la résolution DNS fournie par Azure résout les noms des VM d'un **VNet appairé** : non, portée d'un seul VNet → zone DNS privée liée aux deux VNets.
- Configurer l'IP privée ou les serveurs DNS **dans l'OS** de la VM : non, sur la NIC/le VNet Azure (sinon perte lors d'un service heal).
- Mettre dans un même ASG des NIC de deux VNets différents : impossible.
- Choisir un **service endpoint** pour un accès depuis on-prem via VPN/ExpressRoute : il faut un **private endpoint**.
- Créer un private endpoint sans lier la zone **`privatelink`** au VNet du client : le nom résout encore vers l'IP publique (et l'accès échoue si l'accès public est désactivé).
- Croire qu'un seul private endpoint couvre blob **et** file d'un compte : un PE par sous-ressource.
- Choisir Bastion **Basic** pour le client natif (`az network bastion ssh`) ou **Developer** pour un VNet appairé : il faut Standard ou Premium / Basic+.
- Créer un CNAME à l'**apex** du domaine : interdit, utiliser un **alias record**.
- Activer l'autoregistration d'un VNet vers une **deuxième** zone privée : refusé (une seule).
- Oublier que les **IP publiques et Load Balancers Basic** sont retirés : toute réponse « Basic » est suspecte.
- Croire qu'une VM d'un **nouveau** VNet (API après le 31/03/2026) sans IP publique sort sur Internet : non, sous-réseau privé → NAT gateway.
- Tester l'ILB **depuis une VM de son propre backend pool** : non supporté, le test échoue.

## Lab guidé

**Objectif** : en 90–120 min dans **Azure Cloud Shell (Bash)**, construire hub + 2 spokes, prouver la non-transitivité, la corriger par une NVA simulée, filtrer avec NSG + ASG, accéder à un Storage par private endpoint et load-balancer deux VM.
**Coût estimé** : < 1 € si tout est supprimé dans les 2 h (4 VM `Standard_B2ats_v2` ou `Standard_B1s` ≈ 0,01 €/h chacune, ILB Standard ≈ 0,03 €/h, private endpoint ≈ 0,01 €/h, zone DNS privée et stockage : centimes ; Bastion **Developer** gratuit). Prix à vérifier sur la calculatrice Azure pour ta région.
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
- Bastion quickstart (Developer) : https://learn.microsoft.com/en-us/azure/bastion/quickstart-host-portal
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
