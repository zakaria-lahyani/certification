# Routage et routes définies par l'utilisateur (UDR) — AZ-104
> Fiche détaillée du sujet « Routage UDR » de la mind map de [04 — Réseau virtuel](../04-reseau.md). Domaine officiel : **Implement and manage virtual networking (15–20 %)** — *Configure and manage virtual networks in Azure* (Configure user-defined network routes ; Troubleshoot network connectivity).

## L'essentiel en 5 lignes
- Azure choisit le **préfixe le plus long**, puis à préfixe égal **UDR > BGP > système** ; une UDR détourne ou bloque un chemin.
- Routes système de chaque sous-réseau : espace du VNet → `Virtual network`, `0.0.0.0/0` → `Internet`, plages privées non utilisées → `None`.
- Une route table s'associe à 0, 1 ou plusieurs **sous-réseaux** (même région, même abonnement), **jamais à une NIC** ; une table maximum par sous-réseau.
- Next hops UDR : `VirtualAppliance` (IP obligatoire), `VirtualNetworkGateway` (**VPN seulement**), `VnetLocal`, `Internet`, `None` ; jamais `VNetPeering` ni `VirtualNetworkServiceEndpoint`.
- Une NVA exige l'**IP forwarding sur la NIC Azure et dans l'OS**, et un sous-réseau **différent** de celui des VM qu'elle filtre.

## Routes système
### Routes par défaut de chaque sous-réseau

| Source | Préfixe | Next hop |
|---|---|---|
| Default | Espace(s) d'adresses du VNet | **Virtual network** |
| Default | `0.0.0.0/0` | **Internet** |
| Default | `10.0.0.0/8` | **None** |
| Default | `172.16.0.0/12` | **None** |
| Default | `192.168.0.0/16` | **None** |
| Default | `100.64.0.0/10` | **None** |
| Default | `127.0.0.0/8`, `157.59.0.0/16`, `104.147.0.0/16`, `104.146.0.0/17` | **None** (plages réservées, listées par la doc actuelle) |

- Les plages privées non utilisées par le VNet sont jetées (`None`). Si une de ces plages est attribuée au VNet, la route correspondante devient `Virtual network`.
- `0.0.0.0/0 → Internet` : tout ce qui n'est pas couvert sort vers Internet, **sauf** les IP publiques des services Azure, qui restent sur le backbone Microsoft.
- Quand on ajoute une UDR `0.0.0.0/0` (vers NVA ou passerelle), Azure **retire** les routes système `None` des plages privées pour ce sous-réseau (exemple officiel de la doc UDR) ; le trafic vers ces plages suit alors la nouvelle route par défaut.

### Routes système optionnelles

| Type | Créée quand | Next hop |
|---|---|---|
| **VNet peering** | Un peering est établi ([02 — Peering](02-peering.md)) | `VNetPeering` (portail : *VNet peering*) |
| **Virtual network gateway** | Une passerelle apprend des routes (BGP ou *local network gateway*) | `Virtual network gateway` |
| **VirtualNetworkServiceEndpoint** | Un service endpoint est activé sur le sous-réseau ([05 — Accès privé](05-acces-prive.md)) | Préfixes publics du service, **seulement** pour ce sous-réseau |

- Ces types **ne peuvent pas** être choisis comme next hop dans une UDR : ils sont créés par Azure uniquement.

## Route tables et UDR
### Règles d'association
- Une route table s'associe à **zéro, un ou plusieurs sous-réseaux** ; un sous-réseau a **0 ou 1** table.
- Les sous-réseaux associés doivent être dans **la même région et le même abonnement que la route table** (ils peuvent appartenir à des VNets différents).
- **Jamais à une NIC**.
- Impossible de **supprimer** une table encore associée à un sous-réseau : la dissocier d'abord.
- Un préfixe ne peut apparaître **qu'une fois** dans une table ; un préfixe peut en revanche être **inclus** dans un autre (10.0.0.0/16 et 10.0.1.0/24).
- Limites : **400 UDR par table** par défaut, **1 000** avec les *routing configurations* d'AVNM (doc UDR) ; **600 tables** par région et abonnement (page des limites).

### Créer, associer, vérifier
```bash
az network route-table create -g rg-net -n rt-spoke1 --disable-bgp-route-propagation true
az network route-table route create -g rg-net --route-table-name rt-spoke1 -n to-spoke2 \
  --address-prefix 10.2.0.0/16 --next-hop-type VirtualAppliance --next-hop-ip-address 10.0.1.4
az network vnet subnet update -g rg-net --vnet-name vnet-spoke1 -n snet-app --route-table rt-spoke1
az network nic show-effective-route-table -g rg-net -n nic-s1 -o table
```
```powershell
$rt = New-AzRouteTable -Name rt-spoke1 -ResourceGroupName rg-net -Location francecentral -DisableBgpRoutePropagation
Add-AzRouteConfig -RouteTable $rt -Name to-spoke2 -AddressPrefix 10.2.0.0/16 `
  -NextHopType VirtualAppliance -NextHopIpAddress 10.0.1.4 | Set-AzRouteTable
$vnet = Get-AzVirtualNetwork -Name vnet-spoke1 -ResourceGroupName rg-net
Set-AzVirtualNetworkSubnetConfig -VirtualNetwork $vnet -Name snet-app -AddressPrefix 10.1.1.0/24 -RouteTable $rt | Set-AzVirtualNetwork
Get-AzEffectiveRouteTable -NetworkInterfaceName nic-s1 -ResourceGroupName rg-net | Format-Table
```
```bicep
resource rt 'Microsoft.Network/routeTables@2024-05-01' = {
  name: 'rt-spoke1'
  location: resourceGroup().location
  properties: {
    disableBgpRoutePropagation: true
    routes: [
      {
        name: 'to-spoke2'
        properties: {
          addressPrefix: '10.2.0.0/16'
          nextHopType: 'VirtualAppliance'
          nextHopIpAddress: '10.0.1.4'
        }
      }
    ]
  }
}
```

### Permissions (approfondissement)
- Rôle **Network Contributor**, ou rôle custom avec : `Microsoft.Network/routeTables/read|write|delete`, `Microsoft.Network/routeTables/join/action` (associer à un sous-réseau), `Microsoft.Network/routeTables/routes/read|write|delete`, `Microsoft.Network/networkInterfaces/effectiveRouteTable/action` (routes effectives), `Microsoft.Network/networkWatchers/nextHop/action` (next hop).

## Types de next hop

| Next hop (portail) | Valeur CLI | Usage | Piège |
|---|---|---|---|
| Virtual appliance | `VirtualAppliance` | NVA, Azure Firewall, **ILB** devant des NVA | `--next-hop-ip-address` obligatoire ; IP joignable **directement** (même VNet ou VNet appairé), pas via une passerelle ExpressRoute ni un hub Virtual WAN |
| Virtual network gateway | `VirtualNetworkGateway` | Forcer vers la passerelle | Seulement une **VPN gateway** (pas ExpressRoute, Route Server ni hub Virtual WAN) |
| Virtual network | `VnetLocal` | Rester dans le VNet (surcharger une route plus large) | |
| Internet | `Internet` | Sortie Internet explicite, ou garder un préfixe Azure sur le backbone | **Cassé dans un sous-réseau privé** sans méthode sortante explicite |
| None | `None` | **Jeter** le trafic (blackhole) | |
| *(impossible en UDR)* | `VNetPeering`, `VirtualNetworkServiceEndpoint` | Créées par Azure | |

### ECMP vers plusieurs appliances, preview (approfondissement)
- Next hop `VirtualApplianceEcmp` : **public preview**, 2 à 16 IP de NVA dans une seule route, avec inscription de la feature `Microsoft.Network/AllowEcmpInRoute`.
- Alternative GA : un **ILB Standard HA ports** devant les NVA ([07 — Load Balancer](07-load-balancer.md)).

### Service tags comme préfixe
- Le préfixe d'une UDR peut être un **service tag** (`--address-prefix Storage`, `AzureMonitor`…) : Azure maintient les plages à jour.
- **25 routes à service tag** max par table.
- À préfixe identique, ordre de préférence : préfixe IP explicite > tag régional (ex. `Storage.WestEurope`) > tag global > `AzureCloud.<region>` > `AzureCloud`.

## Règle 1 : le préfixe le plus long gagne
- Azure compare l'IP de destination à toutes les routes de la table effective et retient le **préfixe le plus long** (le plus précis), quelle que soit l'origine de la route.
- Exemple : destination `10.0.0.5`, routes `10.0.0.0/16` et `10.0.0.0/24` : la **/24** gagne.
- `0.0.0.0/0` est le moins précis : il ne s'applique que si rien d'autre ne correspond.

## Règle 2 : à préfixe égal, UDR puis BGP puis système
- À préfixe **identique**, la source décide : **User (UDR) > Virtual network gateway (BGP) > Default (système)**.
- Exceptions importantes :
  - Les routes système **Virtual network**, **VNet peering** et **VirtualNetworkServiceEndpoint** restent préférées même si BGP annonce un préfixe **plus précis** (on ne détourne pas le trafic interne par BGP).
  - Une route `VirtualNetworkServiceEndpoint` **ne peut pas être surchargée**, même par une UDR `0.0.0.0/0` (préfixes plus longs).
- La route perdante reste visible dans la table effective avec l'état **Invalid**.

### Exemple : table effective du sous-réseau de spoke1
VNet spoke1 `10.1.0.0/16`, appairé au hub `10.0.0.0/16`, NVA du hub `10.0.1.4`.

| Source | Préfixe | Next hop | État |
|---|---|---|---|
| Default | 10.1.0.0/16 | Virtual network | Active |
| Default | 10.0.0.0/16 | VNet peering | Active |
| User | 10.2.0.0/16 | Virtual appliance 10.0.1.4 | Active |
| Default | 0.0.0.0/0 | Internet | **Invalid** (remplacée par l'UDR) |
| User | 0.0.0.0/0 | Virtual appliance 10.0.1.4 | Active |

| Destination | Route retenue | Raison |
|---|---|---|
| 10.0.5.9 | VNet peering | /16 plus précis que /0 |
| 10.2.1.4 | NVA (UDR /16) | Seule route précise |
| 8.8.8.8 | NVA (UDR /0) | Seule la /0 correspond ; l'UDR bat la route système de même préfixe |

### Exemple de piège : BGP plus large, UDR plus précise
Routes : `10.0.0.0/16 Virtual network`, `10.20.0.0/16 Virtual network gateway (BGP)`, `10.20.5.0/24 Virtual appliance 10.0.9.4 (User)`, `0.0.0.0/0 Internet`.
- Paquet vers `10.20.5.10` → **NVA** (/24 plus long que /16).
- Paquet vers `10.20.9.1` → **passerelle** (/16 BGP).

## Propagation des routes de passerelle
- Option de la route table *Propagate gateway routes* (portail : *Virtual network gateway route propagation*) = **No / Disabled** ; CLI `--disable-bgp-route-propagation true` ; PowerShell `-DisableBgpRoutePropagation`.
- Effet : les routes apprises par la passerelle VPN/ER (BGP **et** routes statiques des *local network gateways*) ne sont plus injectées dans les sous-réseaux associés. Typique avec un forced tunneling vers Azure Firewall.
- **Ne jamais désactiver la propagation sur le `GatewaySubnet`** : la passerelle cesse de fonctionner.
- Variante preview : *disable peering route propagation* (`disablePeeringRoute`) pour les routes de peering ([02 — Peering](02-peering.md)).

## IP forwarding : sur la NIC et dans l'OS
- Par défaut, Azure **jette** tout paquet reçu par une NIC si l'IP de destination n'est pas celle de la NIC (anti-spoofing).
- Une NVA (pare-feu, routeur) doit :
  1. Avoir **IP forwarding activé sur la NIC Azure** (`az network nic update --ip-forwarding true` ; portail : *NIC → IP configurations → IP forwarding*).
  2. Avoir le **routage activé dans l'OS** (Linux `sysctl -w net.ipv4.ip_forward=1` ; Windows RRAS). Azure Firewall le gère seul.
- Placer la NVA dans **un autre sous-réseau** que les VM qu'elle filtre : sinon l'UDR du sous-réseau s'applique aussi à la NVA et crée une **boucle**.
- Diagnostic : Connection troubleshoot signale `IPForwardingNotEnabled` ou `UDRLoop` ([08 — Network Watcher](08-network-watcher.md)).
```bash
az network nic update -g rg-net -n nic-nva --ip-forwarding true
az network nic show -g rg-net -n nic-nva --query enableIPForwarding
```

## Forced tunneling (0.0.0.0/0 vers une NVA ou une passerelle)
- UDR `0.0.0.0/0 → VirtualAppliance <IP du firewall>` (ou `VirtualNetworkGateway` vers une VPN gateway) : tout le trafic Internet du sous-réseau passe par l'appliance, **y compris** vers les IP publiques des services Azure, **sauf** les préfixes des service endpoints (plus longs et non surchargeables).
- Conséquences :
  - Les VM ne sont plus joignables **directement** depuis Internet (le retour asymétrique passe par la NVA) : il faut que la NVA ait une IP publique, fasse du DNAT/SNAT, ou publier via un LB / App Gateway placé ailleurs.
  - L'activation Windows (KMS) passe par la NVA : prévoir une route vers les IP KMS en `Internet` si nécessaire.
- Ne **pas** mettre de `0.0.0.0/0` dans une table associée au `GatewaySubnet`.

## Tableaux de comparaison / de décision

| Besoin | Configuration |
|---|---|
| Forcer spoke → spoke via le firewall du hub | UDR dans chaque spoke vers l'IP du firewall + *Allow forwarded traffic* |
| Inspecter tout l'Internet sortant | UDR `0.0.0.0/0 → VirtualAppliance` + propagation BGP désactivée si l'on-prem annonce aussi une 0/0 |
| Bloquer un préfixe | UDR next hop `None` |
| Garder le trafic Storage sur le backbone malgré la 0/0 | Service endpoint (route non surchargeable) ou UDR tag `Storage` → `Internet` (sous-réseau non privé) |
| Envoyer vers on-prem par la VPN gateway | UDR `VirtualNetworkGateway` (VPN seulement) |
| Envoyer vers on-prem par ExpressRoute | Routes BGP de la passerelle ER (pas d'UDR `VirtualNetworkGateway`) |
| Haute dispo de deux NVA | ILB Standard HA ports, UDR vers l'IP frontale |

| Outil de diagnostic | Ce qu'il montre |
|---|---|
| **Effective routes** de la NIC | Toutes les routes appliquées, avec source et état Active / Invalid |
| **Next hop** (Network Watcher) | Pour une IP source / destination : type de next hop, IP et ID de la route table |
| **Connection troubleshoot** | Problèmes de bout en bout (UDRLoop, IP forwarding absent, NSG…) |

## Pièges d'examen
- Associer une route table à une **NIC** : impossible, c'est au **sous-réseau**.
- Associer deux tables au même sous-réseau : une seule.
- Associer la table à un sous-réseau d'une **autre région** ou d'un autre abonnement : refusé.
- Croire que UDR > BGP s'applique toujours : seulement à **préfixe égal** ; le préfixe le plus long passe d'abord.
- UDR `VirtualNetworkGateway` pour forcer vers **ExpressRoute** : non supporté.
- Oublier l'IP forwarding **dans l'OS** (ou sur la NIC) : la NVA jette les paquets.
- Mettre la NVA dans le sous-réseau qu'elle filtre : boucle de routage.
- Désactiver la propagation des routes BGP sur le `GatewaySubnet`, ou y mettre une `0.0.0.0/0` : la passerelle casse.
- Utiliser `VNetPeering` ou `VirtualNetworkServiceEndpoint` comme next hop d'UDR : impossible.
- Compter sur `0.0.0.0/0 → Internet` dans un **sous-réseau privé** : ne fonctionne pas sans méthode sortante explicite ([01 — VNet et sous-réseaux](01-vnet-sous-reseaux.md)).

## Questions flash
1. À quoi s'associe une route table ?
<details><summary>Réponse</summary>

À **zéro, un ou plusieurs sous-réseaux** de la même région et du même abonnement que la table ; jamais à une NIC ; un sous-réseau a au plus une table.
</details>

2. Destination 10.20.5.10 ; routes 10.20.0.0/16 (BGP) et 10.20.5.0/24 (UDR vers NVA). Quel next hop ?
<details><summary>Réponse</summary>

La **NVA** : le /24 est plus précis. L'ordre UDR > BGP > système ne départage que des préfixes identiques.
</details>

3. Quels next hops peut-on choisir dans une UDR ?
<details><summary>Réponse</summary>

`VirtualAppliance`, `VirtualNetworkGateway` (VPN seulement), `VnetLocal`, `Internet`, `None` (plus `VirtualApplianceEcmp` en preview).
</details>

4. Quelles sont les deux conditions pour qu'une VM Linux relaie du trafic comme une NVA ?
<details><summary>Réponse</summary>

**IP forwarding** activé sur la **NIC Azure** et routage activé **dans l'OS** (`net.ipv4.ip_forward=1`).
</details>

5. Que se passe-t-il pour les routes système `None` quand on ajoute une UDR `0.0.0.0/0` vers une NVA ?
<details><summary>Réponse</summary>

Azure les **retire** du sous-réseau ; le trafic vers ces plages suit la nouvelle route 0/0.
</details>

6. Peut-on désactiver la propagation des routes de passerelle sur le `GatewaySubnet` ?
<details><summary>Réponse</summary>

**Non** (ne jamais le faire) : la passerelle cesserait de fonctionner.
</details>

7. Une UDR `0.0.0.0/0` vers une NVA capte-t-elle le trafic vers un compte Storage pour lequel un service endpoint est activé ?
<details><summary>Réponse</summary>

**Non** : la route `VirtualNetworkServiceEndpoint` est plus précise et ne peut pas être surchargée.
</details>

8. Combien de routes à service tag par route table ?
<details><summary>Réponse</summary>

**25**.
</details>

9. Quel outil donne le type de next hop et l'ID de la route table pour un couple source / destination ?
<details><summary>Réponse</summary>

**Next hop** de Network Watcher (`az network watcher show-next-hop`).
</details>

10. Dans la table effective, que signifie l'état *Invalid* d'une route ?
<details><summary>Réponse</summary>

Qu'elle est **remplacée** par une autre route de même préfixe et de priorité supérieure (par exemple une UDR qui remplace la route système 0/0).
</details>

## Points non confirmés
- Nombre de routes par table : la page des limites d'abonnement affiche **1 000 UDR par table** sans condition, alors que la doc UDR donne **400 par défaut** et 1 000 seulement avec AVNM. Pour l'examen, retenir 400 par défaut.

## Sources
- https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-udr-overview — routes système et optionnelles, plages None, next hops, ECMP (preview), service tags, sélection des routes, 0.0.0.0/0, propagation, exemple officiel
- https://learn.microsoft.com/en-us/azure/virtual-network/manage-route-table — même région et même abonnement que la table, suppression d'une table associée, commandes, permissions
- https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-network-interface — activation de l'IP forwarding sur la NIC
- https://learn.microsoft.com/en-us/azure/vpn-gateway/vpn-gateway-about-vpn-gateway-settings — pas d'UDR 0.0.0.0/0 ni de propagation désactivée sur le GatewaySubnet
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits — 600 tables, 1 000 routes par table (sans mention d'AVNM), 25 routes à service tag
- https://learn.microsoft.com/en-us/azure/network-watcher/network-watcher-next-hop-overview — next hop
- https://learn.microsoft.com/en-us/azure/network-watcher/connection-troubleshoot-overview — issue types UDRLoop, IPForwardingNotEnabled
