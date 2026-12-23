# VNet et sous-réseaux — AZ-104
> Fiche détaillée du sujet « VNet et sous-réseaux » de la mind map de [04 — Réseau virtuel](../04-reseau.md). Domaine officiel : **Implement and manage virtual networking (15–20 %)** — *Configure and manage virtual networks in Azure* (Create and configure virtual networks and subnets ; Configure public IP addresses).

## L'essentiel en 5 lignes
- Un **VNet** est ton réseau privé dans **une seule région** : tu le découpes en sous-réseaux, et Azure réserve 5 adresses dans chacun.
- Utilisables = 2^(32 − préfixe) − 5 ; première IP `.4` ; IPv4 de **/29** (3 IP) à /2 ; IPv6 exactement /64.
- Depuis le 31/03/2026 (nouvelles versions d'API), les sous-réseaux des **nouveaux** VNets sont **privés** : sortie explicite requise, **NAT gateway** recommandée.
- IP privée de NIC **Dynamic** (défaut) ou **Static**, toujours fixée sur la **NIC Azure**, jamais dans l'OS ; conservée au stop/deallocate.
- IP publique : **Standard** seulement (Basic retiré le 30/09/2025), toujours **statique**, **fermée par défaut** à l'entrée (un NSG doit autoriser).

## VNet : les fondamentaux
### Ce qu'est un VNet
- Isolation logique du cloud Azure dédiée à ton abonnement ; les ressources d'un même VNet communiquent directement (routes système `Virtual network`, aucune table de routage à créer).
- **Une seule région**, mais couvre toutes les zones de disponibilité de la région. Relier deux régions = **peering global** ([02 — Peering](02-peering.md)).
- Plages recommandées (RFC 1918) : `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` ; aussi `100.64.0.0/10` (RFC 6598, traité comme privé).
- Plages **interdites** : `224.0.0.0/4` (multicast), `255.255.255.255/32` (broadcast), `127.0.0.0/8` (loopback), `169.254.0.0/16` (link-local), `168.63.129.16/32` (DNS interne Azure).
- Un VNet peut contenir des plages publiques, mais elles ne sont pas joignables directement depuis Internet.
- **Pas de multicast ni de broadcast** ; GRE et IP-in-IP bloqués ; le **default gateway Azure ne répond pas au ping**.
- On peut **ajouter, retirer, modifier** les blocs CIDR d'un VNet après création (y compris appairé, puis *sync* du peering).
- Limites par défaut (par région et abonnement) : **1 000 VNets**, **3 000 sous-réseaux par VNet**, **20 serveurs DNS par VNet**, 65 536 IP privées par VNet.

### Créer un VNet et un sous-réseau
```bash
az network vnet create -g rg-net -n vnet-hub -l francecentral \
  --address-prefixes 10.0.0.0/16 --subnet-name snet-app --subnet-prefixes 10.0.1.0/24
az network vnet subnet create -g rg-net --vnet-name vnet-hub -n snet-data --address-prefixes 10.0.2.0/24
az network vnet update -g rg-net -n vnet-hub --address-prefixes 10.0.0.0/16 10.10.0.0/16   # ajouter un bloc
```
```powershell
$snet = New-AzVirtualNetworkSubnetConfig -Name snet-app -AddressPrefix 10.0.1.0/24
New-AzVirtualNetwork -Name vnet-hub -ResourceGroupName rg-net -Location francecentral `
  -AddressPrefix 10.0.0.0/16 -Subnet $snet
```
```bicep
resource vnet 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: 'vnet-hub'
  location: resourceGroup().location
  properties: {
    addressSpace: { addressPrefixes: [ '10.0.0.0/16' ] }
    subnets: [
      {
        name: 'snet-app'
        properties: {
          addressPrefix: '10.0.1.0/24'
          defaultOutboundAccess: false   // sous-réseau privé explicite
        }
      }
    ]
  }
}
```
- Rôle RBAC pour gérer VNets, sous-réseaux, peerings, route tables : **Network Contributor** (détails RBAC : [01 — Azure RBAC](../01-identites-gouvernance/02-azure-rbac.md)).

### Modifier, déplacer, supprimer
- Un sous-réseau peut être **ajouté** à tout moment s'il ne chevauche aucun autre et s'il reste de la place dans l'espace d'adresses.
- Un sous-réseau ne peut être **agrandi ou réduit** que s'il ne contient **aucune VM ni service**.
- On ne peut **pas déplacer** un VNet qui a un peering : supprimer le peering, déplacer, recréer.
- On ne déplace pas une ressource « dans » ou « hors » d'un VNet : il faut la supprimer et la redéployer. En revanche une VM peut changer de **sous-réseau dans le même VNet**.
- Adresse MAC : non configurable, conservée pendant la désallocation, libérée à la suppression de la NIC.

## Les cinq adresses réservées par sous-réseau

| Adresse (sous-réseau 192.168.1.0/24) | Rôle |
|---|---|
| `192.168.1.0` | Adresse réseau |
| `192.168.1.1` | Passerelle par défaut Azure |
| `192.168.1.2` et `192.168.1.3` | Mappage des IP du DNS Azure dans l'espace du VNet |
| `192.168.1.255` | Adresse de broadcast réseau |

- Formule d'examen : **IP utilisables = 2^(32 − préfixe) − 5** (et non − 2 comme en on-prem).
- La première adresse attribuable à une VM est **`.4`** ; dans un /16 (`10.0.0.0/16`) les réservées sont `10.0.0.0`–`10.0.0.3` et `10.0.255.255`.
- Toutes les autres adresses ne peuvent être attribuées qu'à **une seule** ressource à la fois.

### Planifier un sous-réseau : tableau de calcul

| Préfixe | Adresses | Utilisables Azure | Usage typique |
|---|---|---|---|
| /16 | 65 536 | 65 531 | Espace d'adresses d'un VNet |
| /24 | 256 | **251** | Sous-réseau applicatif |
| /25 | 128 | 123 | |
| /26 | 64 | **59** | `AzureBastionSubnet` minimum |
| /27 | 32 | **27** | `GatewaySubnet` minimum (sauf SKU VPN Basic) |
| /28 | 16 | 11 | Sous-réseau d'endpoint Azure DNS Private Resolver (minimum) |
| /29 | 8 | **3** | Plus petit sous-réseau possible |

### Exemples de calcul pas à pas
1. *« 50 VM + 10 % de marge »* → 55 IP. /27 = 32 − 5 = 27 : trop petit. /26 = 64 − 5 = **59** : suffit. Réponse **/26**.
2. *« 120 instances VMSS »* → /25 = 128 − 5 = 123 : suffit de justesse ; si on prévoit de la croissance, /24 (251).
3. *« Combien de VM dans 10.1.4.0/28 ? »* → 16 − 5 = **11**.
4. *« Le VNet 10.0.0.0/22 peut-il contenir quatre /24 ? »* → /22 = 1 024 adresses = 4 × 256 : oui, mais il ne reste rien pour un `GatewaySubnet` ; prévoir un espace plus large.

## Taille des sous-réseaux et sous-réseaux imposés
- IPv4 : **/29 minimum** (8 adresses, 3 utilisables), **/2 maximum**.
- IPv6 : **exactement /64** (VNet dual stack IPv4 + IPv6 possible ; IPv6 seul non supporté pour les VM : chaque NIC doit avoir au moins une configuration IPv4).
- Le /29 sert surtout aux petits sous-réseaux techniques ; la plupart des services injectés exigent plus (voir tableau ci-dessous).

### Sous-réseaux au nom ou à la taille imposés

| Sous-réseau | Nom exact | Taille | Contraintes |
|---|---|---|---|
| Passerelle VPN / ExpressRoute | `GatewaySubnet` | **/27 ou plus** (/29 possible seulement pour le SKU VPN Basic) | Rien d'autre dedans ; **pas de NSG** ; pas d'UDR `0.0.0.0/0` ; ne pas désactiver la propagation des routes BGP |
| Azure Bastion (Basic, Standard, Premium) | `AzureBastionSubnet` | **/26 ou plus** | Même VNet et même RG que le Bastion ; aucune autre ressource ([05 — Accès privé](05-acces-prive.md)) |
| Azure Firewall | `AzureFirewallSubnet` | **/26** (suffit pour toute la montée en charge) | Réservé au pare-feu ; pare-feu et VNet dans le même RG ; pas de NSG de sous-réseau |
| Azure DNS Private Resolver | Libre | **/28 à /24** | Délégué à `Microsoft.Network/dnsResolvers`, un endpoint par sous-réseau ([06 — DNS](06-dns.md)) |

### Délégation de sous-réseau
- Désigne un sous-réseau pour un **service PaaS injecté** (exemples : Azure Container Instances, intégration VNet d'App Service, SQL Managed Instance, Azure Databricks, DNS Private Resolver).
- Le service peut poser des **Network Intent Policies** (règles de sécurité et routes nécessaires) et imposer : sous-réseau partagé ou dédié, nombre minimal d'IP, plages privées uniquement, entrée DNS Azure dans le DNS custom.
- Conséquences à retenir :
  - **Retirer la délégation avant** de supprimer le sous-réseau ou le VNet.
  - **Pas de private endpoint** dans un sous-réseau délégué.
  - Le propriétaire du VNet garde la main : NSG, UDR et service endpoints restent possibles si le service les accepte.
- Qui délègue : le **propriétaire du VNet** (droits d'écriture sur le VNet).

## Sous-réseaux privés et accès sortant (2026)
### Le changement
- **Default outbound access** : historiquement, une VM sans méthode sortante explicite recevait une **IP publique sortante implicite**, propriété de Microsoft, **qui peut changer sans préavis**.
- **Pour les versions d'API publiées après le 31 mars 2026**, les sous-réseaux des **nouveaux VNets** ont `defaultOutboundAccess = false` par défaut : ce sont des **sous-réseaux privés**. Vrai pour ARM, Bicep, PowerShell et CLI ; le **portail le faisait déjà**.
- Les déploiements avec une **ancienne version d'API** (ou un outil comme Terraform qui fixe une ancienne version) gardent `null` = accès implicite autorisé.
- **Les VNets existants ne changent pas** : VM existantes et nouvelles y reçoivent encore une IP sortante par défaut, sauf si on rend le sous-réseau privé.
- On peut toujours créer un sous-réseau **non privé** volontairement (compatibilité).

### Pourquoi Microsoft pousse les sous-réseaux privés
- Sécurité (Zero Trust), clarté (explicite plutôt qu'implicite), stabilité (l'IP par défaut n'appartient pas au client).
- Limites de l'accès par défaut : pas de paquets fragmentés, **pas de ping ICMP**, IP sortantes incohérentes avec plusieurs NIC ou un VMSS.
- Les **VMSS en orchestration Flexible** sont déjà « secure by default » : pas d'IP sortante par défaut.

### Méthodes sortantes explicites

| Méthode | Quand | Remarque |
|---|---|---|
| **NAT gateway** associée au sous-réseau | Cas général | **Recommandée** par Microsoft ; évite l'épuisement SNAT |
| **Standard Load Balancer** public avec **outbound rules** | VM déjà derrière un LB | [07 — Load Balancer](07-load-balancer.md) |
| **IP publique Standard** sur la NIC | VM isolée qui doit être joignable | Ouvre aussi l'entrée (à filtrer par NSG) |
| **Azure Firewall / NVA** via UDR `0.0.0.0/0` | Inspection centralisée | [03 — Routage UDR](03-routage-udr.md) |

### NAT gateway : la méthode sortante recommandée
- **Ressource** autonome (`Microsoft.Network/natGateways`), créée dans la région du VNet, à laquelle on attache des **IP publiques statiques** ou un **public IP prefix** : jusqu'à **16 IPv4** (Standard ; StandardV2 : 16 IPv4 + 16 IPv6). Chaque IP publique apporte **64 512 ports SNAT**, partagés à la demande par toutes les instances des sous-réseaux associés.
- **Association au sous-réseau**, pas à la VM : la NAT gateway devient le next hop Internet du sous-réseau, **sans route à créer**. Toutes les VM du sous-réseau sortent avec ses IP publiques.
  - Plusieurs sous-réseaux du **même VNet** peuvent partager une NAT gateway ; **une seule** NAT gateway par sous-réseau ; **jamais** de sous-réseaux de VNets différents.
  - Interdite dans `GatewaySubnet` et dans un sous-réseau de SQL Managed Instance ; incompatible avec les ressources **Basic** (LB Basic, IP Basic).
- **Sortant seulement** : aucune connexion entrante non sollicitée ; seules les réponses à un flux sortant reviennent.
- **SKU** : **Standard** = zonale (une zone ou *No zone*, zone figée après création), IP Standard ; **StandardV2** = redondante interzone, IPv6, 100 Gbps, IP **StandardV2** obligatoires, pas de mise à niveau depuis Standard (il faut recréer).
- **Délai d'inactivité TCP** : 4 min par défaut, réglable jusqu'à 120 min (UDP : 4 min, fixe).

```bash
az network public-ip create -g rg-net -n pip-natgw --sku Standard --allocation-method Static
az network nat gateway create -g rg-net -n natgw-hub --public-ip-addresses pip-natgw --idle-timeout 4
az network vnet subnet update -g rg-net --vnet-name vnet-hub -n snet-app --nat-gateway natgw-hub
```
```powershell
$pip = Get-AzPublicIpAddress -ResourceGroupName rg-net -Name pip-natgw
$nat = New-AzNatGateway -ResourceGroupName rg-net -Name natgw-hub -Location francecentral `
  -Sku Standard -PublicIpAddress $pip -IdleTimeoutInMinutes 4
$vnet = Get-AzVirtualNetwork -ResourceGroupName rg-net -Name vnet-hub
Set-AzVirtualNetworkSubnetConfig -VirtualNetwork $vnet -Name snet-app -AddressPrefix 10.0.1.0/24 -NatGateway $nat
$vnet | Set-AzVirtualNetwork
```

**Priorité des méthodes sortantes** (de la plus forte à la plus faible) : UDR `0.0.0.0/0` vers une **NVA ou une passerelle** (VPN, ExpressRoute) > **NAT gateway** > **IP publique de la NIC** > **outbound rules** du Load Balancer > route système Internet (accès par défaut). La NAT gateway l'emporte donc sur l'IP de NIC et sur les outbound rules pour **toute nouvelle connexion** ; les connexions déjà ouvertes par une autre méthode ne sont pas coupées. Une IP publique sur la NIC continue de servir à l'**entrée**.

### Rendre un sous-réseau privé
```bash
az network vnet subnet update -g rg-net --vnet-name vnet-hub -n snet-app --default-outbound false
az network vnet subnet show -g rg-net --vnet-name vnet-hub -n snet-app --query defaultOutboundAccess
```
```powershell
$vnet = Get-AzVirtualNetwork -ResourceGroupName rg-net -Name vnet-hub
foreach ($s in $vnet.Subnets) { $s.DefaultOutboundAccess = $false }
Set-AzVirtualNetwork -VirtualNetwork $vnet
```
- Portail : *VNet → Subnets → sous-réseau → **Default outbound access** = Disabled*.

### Pièges du sous-réseau privé
- Le changement privé ↔ non privé ne s'applique aux VM existantes qu'après **stop/deallocate**.
- Une UDR de next hop **`Internet`** (par exemple pour contourner une NVA vers un service tag) **ne fonctionne pas** dans un sous-réseau privé sans méthode sortante explicite. Les **service endpoints** (next hop `VirtualNetworkServiceEndpoint`) ne sont pas concernés.
- **Windows Update et l'activation Windows** ont besoin d'une sortie explicite.
- Les comptes **Storage de la même région** restent joignables sans méthode sortante.
- Les sous-réseaux **délégués / managés** (PaaS) ne sont pas concernés : la sortie est gérée par le service.
- Une VM d'un sous-réseau non privé peut garder une IP par défaut même avec une NAT gateway : elle ne l'utilise pas tant que la méthode explicite existe. Pour la supprimer : sous-réseau privé + stop/deallocate. Azure Advisor signale ces NIC (*Add explicit outbound method to disable default outbound*).

## Adresses IP privées

| | Dynamic (défaut) | Static |
|---|---|---|
| Attribution | Prochaine adresse libre (pas forcément la suivante) | Adresse choisie dans le sous-réseau |
| Libérée quand | NIC **supprimée**, NIC **déplacée vers un autre sous-réseau**, passage en Static **avec une autre adresse** | NIC **supprimée** |
| Stop/deallocate de la VM | **Conservée** | Conservée |

- Passer de Dynamic à Static garde **par défaut l'adresse actuelle**.
- Pour changer de sous-réseau une NIC statique : repasser en Dynamic, déplacer, puis refixer une adresse du nouveau sous-réseau.
- On ne peut **pas réserver** une IP pour une VM future.
- Configurer l'IP **sur la NIC Azure**, pas dans l'OS (DHCP côté OS) : si l'IP Azure change et pas celle de l'OS, la VM perd la connectivité.
- Une NIC a une configuration IP **primaire** et zéro ou plusieurs **secondaires** (blocs /28 sur une config secondaire : preview).
- Le nom d'hôte de la VM est mappé sur l'IP primaire de la NIC principale (DNS Azure, voir [06 — DNS](06-dns.md)).
```bash
az network nic ip-config update -g rg-net --nic-name nic-vm1 -n ipconfig1 --private-ip-address 10.0.1.10   # devient Static
az network nic create -g rg-net -n nic-vm2 --vnet-name vnet-hub --subnet snet-app --private-ip-address 10.0.1.11
```
- Détails NIC, tailles et nombre de NIC par VM : [03 — VM](../03-compute/02-vm.md).

## Adresses IP publiques
### SKU et allocation

| | **Standard** (v1 ou v2) | Basic (**retiré le 30/09/2025**) |
|---|---|---|
| Allocation | **Statique** uniquement | Dynamique ou statique (IPv4) |
| Sécurité | **Fermée par défaut** à l'entrée : un **NSG** doit autoriser | Ouverte par défaut |
| Zones | Zonale ou **zone-redundant** (v2 : zone-redundant uniquement) | Aucune |
| Routing preference Internet, tier Global | Standard v1 : oui ; v2 : non | Non |
| Idle timeout entrant | 4 à 30 min (défaut 4) | Idem |

- **Standard v2** : utilisable **uniquement avec la NAT gateway Standard v2**.
- Les IP Standard « sans zone » sont désormais **zone-redundant** dans les régions à zones ; une IP **ne peut pas changer de zone** après création ; zone-redundant exige une région à 3 zones.
- **Statique** : adresse attribuée à la création, conservée jusqu'à la suppression ; **on ne choisit pas** l'adresse. **Dynamique** (Basic) : attribuée à l'association, libérée au stop/deallocate.
- Une IP publique supprimée **ne se récupère pas**.
- IPv4 facturée (nominal), IPv6 gratuite.

### Ressources associables
NIC de VM, VMSS (via **public IP prefix**), Load Balancer public, VPN/ExpressRoute gateway, NAT gateway, Application Gateway, Azure Firewall, Bastion, Route Server, API Management.

### DNS name label et prefix
- *DNS name label* : `<label>.<region>.cloudapp.azure.com`, unique dans la région (ex. `contoso.westus.cloudapp.azure.com`).
- *Domain name label scope* (preview) : insère un hash (TenantReuse, SubscriptionReuse, ResourceGroupReuse, NoReuse) pour éviter le *dangling DNS* ; fixé à la création.
- *Public IP prefix* : bloc contigu d'IP publiques (allowlists simples, VMSS, outbound rules).
- Le SKU de l'IP doit correspondre à celui du Load Balancer (Standard ↔ Standard).
```bash
az network public-ip create -g rg-net -n pip-web --sku Standard --zone 1 2 3 --dns-name contoso-web
az network nic ip-config update -g rg-net --nic-name nic-vm1 -n ipconfig1 --public-ip-address pip-web
```

## Tableaux de comparaison / de décision

| Besoin | Réponse |
|---|---|
| VM d'un VNet créé avec une version d'API postérieure au 31/03/2026 (sous-réseau privé), sans IP publique, doit sortir sur Internet | **NAT gateway** sur le sous-réseau |
| Adresse privée fixe pour un serveur DNS ou un DC | NIC en **Static** (pas dans l'OS) |
| Adresse publique stable pour une allowlist partenaire | IP publique **Standard** (statique) ou public IP prefix |
| Réseau dans deux régions | Deux VNets + **peering global** |
| Héberger un service PaaS injecté | Sous-réseau **délégué** |
| Passerelle VPN | `GatewaySubnet` **/27** ou plus |
| Bastion dédié | `AzureBastionSubnet` **/26** ou plus |

| IP | Libérée au stop/deallocate ? | Libérée à la suppression ? |
|---|---|---|
| Privée dynamique | Non | Oui (suppression de la NIC) |
| Privée statique | Non | Oui (suppression de la NIC) |
| Publique Standard (statique) | Non | Oui (suppression de la ressource IP) |
| Publique Basic dynamique (retirée) | **Oui** | Oui |

## Pièges d'examen
- Calculer les IP utilisables en retirant 2 au lieu de **5**.
- Proposer un /30 ou un /31 : le minimum Azure est **/29**.
- Croire qu'un VNet peut s'étendre sur deux régions : non, **une région**, mais toutes ses zones.
- Penser qu'une IP privée dynamique change après un **stop/deallocate** : non (seulement suppression de NIC, changement de sous-réseau, ou passage en statique sur une autre adresse).
- Fixer l'IP ou le DNS **dans l'OS** : on configure la NIC Azure.
- Croire que tous les VNets ont perdu l'accès Internet implicite en 2026 : seulement les **nouveaux VNets** déployés avec une API publiée après le **31/03/2026** (et le portail).
- Ajouter une UDR `0.0.0.0/0 → Internet` pour « rendre Internet » à un sous-réseau privé : ça ne marche pas, il faut une **méthode sortante explicite**.
- Choisir une IP publique **Basic** ou une allocation **dynamique** en Standard : Basic est retiré, Standard est toujours statique.
- Placer un private endpoint dans un sous-réseau **délégué** : interdit.
- Déplacer un VNet **appairé** vers un autre RG : supprimer d'abord le peering.

## Questions flash
1. Combien d'adresses utilisables dans un /26 ?
<details><summary>Réponse</summary>

64 − 5 = **59**.
</details>

2. Quelles sont les cinq adresses réservées d'un sous-réseau ?
<details><summary>Réponse</summary>

`.0` (réseau), `.1` (passerelle par défaut), `.2` et `.3` (DNS Azure), la dernière (broadcast).
</details>

3. Plus petit et plus grand sous-réseau IPv4 ? Taille d'un sous-réseau IPv6 ?
<details><summary>Réponse</summary>

**/29** et **/2** ; IPv6 **exactement /64**.
</details>

4. Une VM créée en juin 2026 dans un nouveau VNet (API actuelle), sans IP publique, n'atteint pas Internet. Pourquoi et que faire ?
<details><summary>Réponse</summary>

Le sous-réseau est **privé** (`defaultOutboundAccess = false`). Ajouter une méthode explicite, de préférence une **NAT gateway**.
</details>

5. Que faut-il faire pour qu'un passage privé ↔ non privé s'applique à une VM existante ?
<details><summary>Réponse</summary>

Un **stop/deallocate** de la VM.
</details>

6. Quand une IP privée dynamique est-elle libérée ?
<details><summary>Réponse</summary>

À la **suppression de la NIC**, au **déplacement vers un autre sous-réseau**, ou au passage en Static avec une **autre** adresse. Pas au stop/deallocate.
</details>

7. Taille minimale de `GatewaySubnet` et de `AzureBastionSubnet` ?
<details><summary>Réponse</summary>

`GatewaySubnet` : **/27** (sauf SKU VPN Basic : /29). `AzureBastionSubnet` : **/26**.
</details>

8. Que faut-il faire avant de supprimer un sous-réseau délégué ?
<details><summary>Réponse</summary>

**Retirer la délégation**.
</details>

9. Quelles allocations possibles pour une IP publique Standard ?
<details><summary>Réponse</summary>

**Statique uniquement** ; elle est fermée par défaut à l'entrée (NSG requis).
</details>

10. Peut-on agrandir un sous-réseau qui contient des VM ?
<details><summary>Réponse</summary>

Non : redimensionnement possible seulement si **aucune VM ni service** n'y est déployé. On peut en revanche ajouter un bloc au VNet et créer un nouveau sous-réseau.
</details>

11. Une VM a une IP publique sur sa NIC et son sous-réseau reçoit une NAT gateway. Par quelle IP sortent ses nouvelles connexions ? Et l'entrée ?
<details><summary>Réponse</summary>

Par l'IP de la **NAT gateway** : elle a priorité sur l'IP publique de la NIC et sur les outbound rules d'un Load Balancer. L'IP de la NIC sert toujours à l'**entrée**.
</details>

12. Deux sous-réseaux de deux VNets différents doivent sortir avec la même IP publique. Une seule NAT gateway suffit-elle ?
<details><summary>Réponse</summary>

Non : une NAT gateway ne s'associe qu'à des sous-réseaux d'**un seul VNet**. Solutions : une NAT gateway par VNet avec des IP d'un même public IP prefix, ou centraliser la sortie dans un hub (NAT gateway sur le sous-réseau d'Azure Firewall, spokes routés vers le pare-feu).
</details>

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences au 17/04/2026, intitulés du domaine
- https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-faq — plages autorisées et interdites, 5 IP réservées, /29–/2, /64, une région, multicast, modification de sous-réseau, déplacement de VNet appairé
- https://learn.microsoft.com/en-us/azure/virtual-network/ip-services/default-outbound-access — sous-réseaux privés, API après le 31/03/2026, méthodes explicites, stop/deallocate, limites
- https://learn.microsoft.com/en-us/azure/nat-gateway/nat-overview — NAT gateway : SKU Standard et StandardV2, association aux sous-réseaux d'un seul VNet, sortant seulement, priorité sur IP de NIC et outbound rules
- https://learn.microsoft.com/en-us/azure/nat-gateway/nat-gateway-resource — 16 IP publiques, 64 512 ports SNAT par IP, limites de sous-réseau, idle timeout 4 à 120 min
- https://learn.microsoft.com/en-us/azure/virtual-network/subnet-delegation-overview — délégation, Network Intent Policies, pas de private endpoint
- https://learn.microsoft.com/en-us/azure/virtual-network/ip-services/private-ip-addresses — Dynamic/Static, libération des IP
- https://learn.microsoft.com/en-us/azure/virtual-network/ip-services/public-ip-addresses — SKU Standard v1/v2, Basic retiré, zones, DNS label, ressources associables
- https://learn.microsoft.com/en-us/azure/vpn-gateway/vpn-gateway-about-vpn-gateway-settings — `GatewaySubnet` /27 (Basic /29), pas de NSG ni d'UDR 0.0.0.0/0
- https://learn.microsoft.com/en-us/azure/bastion/configuration-settings — `AzureBastionSubnet` /26
- https://learn.microsoft.com/en-us/azure/firewall/firewall-faq — `AzureFirewallSubnet` /26, même RG que le VNet, NSG de sous-réseau désactivé
- https://learn.microsoft.com/en-us/azure/dns/dns-private-resolver-overview — sous-réseau /28 à /24 délégué
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits — limites réseau (VNets, sous-réseaux, DNS servers)
