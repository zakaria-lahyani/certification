# Peering de réseaux virtuels — AZ-104
> Fiche détaillée du sujet « Peering » de la mind map de [04 — Réseau virtuel](../04-reseau.md). Domaine officiel : **Implement and manage virtual networking (15–20 %)** — *Configure and manage virtual networks in Azure* (Create and configure virtual network peering).

## L'essentiel en 5 lignes
- Le **peering** relie deux VNets sur le backbone Microsoft comme un seul réseau privé, mais **sans transitivité** : A↔B et B↔C ne donnent pas A↔C.
- **Régional** ou **global**, entre abonnements et même entre tenants Entra ; espaces d'adresses **qui se chevauchent** = peering impossible.
- **Deux liens** requis : un seul = **Initiated**, les deux = **Connected**, un lien supprimé = **Disconnected** (supprimer et recréer les deux).
- **Gateway transit** : le hub coche *Allow gateway transit*, le spoke *Use remote gateways* (un seul peering, spoke sans passerelle propre).
- Spoke ↔ spoke : peering direct, **NVA ou Azure Firewall + UDR** dans le hub, AVNM ou Virtual WAN ; création gratuite, transfert facturé.

## Fonctionnement du peering
### Ce que fait le peering
- Les VMs des deux VNets se joignent par **IP privée**, comme si elles étaient dans le même réseau ; la latence est celle du même VNet en régional.
- Trafic **entièrement privé** sur le backbone Microsoft, sans Internet public, sans chiffrement applicatif ajouté ; le trafic entre datacenters Microsoft est chiffré au niveau physique (MACsec).
- **Pas de limite de bande passante** propre au peering (seules les limites de la VM s'appliquent).
- Aucune coupure lors de la création du peering.
- Des **routes système `VNetPeering`** (type portail : *VNet peering*) sont ajoutées dans chaque sous-réseau pour l'espace d'adresses du VNet distant ([03 — Routage UDR](03-routage-udr.md)).
- Le tag NSG `VirtualNetwork` inclut l'espace d'adresses des VNets appairés : avec les règles par défaut, tout le trafic appairé est autorisé ([04 — NSG et ASG](04-nsg-asg.md)).

### Régional ou global

| | Peering régional | Peering global |
|---|---|---|
| Régions | Même région Azure | Régions différentes (cloud public ; pas entre clouds souverains) |
| Gateway transit | Oui | Oui |
| Load Balancer | Frontend ILB Standard joignable | Frontend ILB **Standard** joignable ; frontend **Basic LB non joignable** (Basic retiré) |
| Coût du transfert | Tarif régional | Tarif plus élevé, selon les zones de facturation |

### Prérequis et limites
- **Pas de chevauchement** des espaces d'adresses (ni au moment de la création, ni lors d'un ajout de préfixe ensuite).
- **650 peerings par VNet** (page des limites) ; au-delà, les *connected groups* d'AVNM relient plus de VNets sans peering individuel.
- On ne peut **pas déplacer** un VNet appairé (vers un autre RG ou abonnement) : supprimer le peering, déplacer, recréer.
- On ne déclare **pas** les peerings dans le `PUT` d'un VNet (template ARM / Bicep) : ce sont des ressources enfants `virtualNetworkPeerings` séparées.
- La **résolution DNS fournie par Azure** (noms d'hôte `internal.cloudapp.net`) **ne traverse pas** le peering : utiliser une zone DNS privée liée aux deux VNets ([06 — DNS](06-dns.md)).

## Deux liens et états du peering
### États du peering

| État | Signification | Action |
|---|---|---|
| **Initiated** | Un seul lien créé (de A vers B) | Créer le lien de B vers A |
| **Connected** | Les deux liens existent | Le trafic passe |
| **Disconnected** | Un des liens a été supprimé | Supprimer le lien restant et recréer **les deux** |

- Le trafic ne passe que lorsque les deux liens sont **Connected**.
- Au portail, la création depuis un VNet propose de créer **les deux liens d'un coup** (*Remote virtual network summary* + *Local virtual network summary*) ; la **suppression** au portail supprime aussi le lien distant.
- En CLI ou PowerShell, chaque commande ne crée qu'**un** lien.

### Créer un peering
```bash
# Lien hub -> spoke1
az network vnet peering create -g rg-net -n hub-to-spoke1 --vnet-name vnet-hub \
  --remote-vnet vnet-spoke1 --allow-vnet-access --allow-forwarded-traffic --allow-gateway-transit
# Lien spoke1 -> hub (VNet distant dans un autre abonnement : passer l'ID complet)
az network vnet peering create -g rg-spoke -n spoke1-to-hub --vnet-name vnet-spoke1 \
  --remote-vnet /subscriptions/<subId>/resourceGroups/rg-net/providers/Microsoft.Network/virtualNetworks/vnet-hub \
  --allow-vnet-access --allow-forwarded-traffic --use-remote-gateways
az network vnet peering list -g rg-net --vnet-name vnet-hub --query "[].{name:name, state:peeringState}" -o table
```
```powershell
$hub    = Get-AzVirtualNetwork -Name vnet-hub -ResourceGroupName rg-net
$spoke1 = Get-AzVirtualNetwork -Name vnet-spoke1 -ResourceGroupName rg-spoke
Add-AzVirtualNetworkPeering -Name hub-to-spoke1 -VirtualNetwork $hub -RemoteVirtualNetworkId $spoke1.Id -AllowGatewayTransit
Add-AzVirtualNetworkPeering -Name spoke1-to-hub -VirtualNetwork $spoke1 -RemoteVirtualNetworkId $hub.Id -UseRemoteGateways
```
```bicep
resource peer 'Microsoft.Network/virtualNetworks/virtualNetworkPeerings@2024-05-01' = {
  parent: hubVnet
  name: 'hub-to-spoke1'
  properties: {
    remoteVirtualNetwork: { id: spoke1Vnet.id }
    allowVirtualNetworkAccess: true
    allowForwardedTraffic: true
    allowGatewayTransit: true
    useRemoteGateways: false
  }
}
```

### Permissions
- Rôle intégré : **Network Contributor** sur les deux VNets (ou un rôle custom avec `Microsoft.Network/virtualNetworks/virtualNetworkPeerings/write`, `/read`, `/delete` et `Microsoft.Network/virtualNetworks/peer/action` sur le VNet distant).
- Cross-abonnement : chaque utilisateur doit avoir les droits sur le VNet de **son** côté ; cross-tenant : l'utilisateur est invité (guest) dans l'autre tenant avec les droits, puis on passe l'ID de ressource complet.
- Rôles et portée : [01 — Azure RBAC](../01-identites-gouvernance/02-azure-rbac.md).

## Les réglages d'un lien de peering

| Réglage au portail (formulation actuelle) | Flag CLI | Défaut | Effet |
|---|---|---|---|
| *Allow the peered virtual network to access 'vnet-1'* (Allow access to remote VNet) | `--allow-vnet-access` | **Coché** | Autorise le trafic entre les deux espaces d'adresses |
| *Allow 'vnet-1' to receive forwarded traffic from the peered virtual network* (Allow forwarded traffic) | `--allow-forwarded-traffic` | Décoché | Accepte le trafic **qui ne vient pas** du VNet pair (relayé par une NVA ou une passerelle). Se coche **côté VNet qui reçoit** |
| *Allow gateway or route server in 'vnet-1' to forward traffic to the peered virtual network* (Allow gateway transit) | `--allow-gateway-transit` | Décoché | Le hub **partage** sa passerelle VPN/ER (ou Route Server) |
| *Enable 'vnet-1' to use the peered virtual network's remote gateway or route server* (Use remote gateways) | `--use-remote-gateways` | Décoché | Le spoke **utilise** la passerelle du hub |

- Désactiver *Allow access* sans supprimer le peering : coupe le trafic tout en gardant la configuration (utile en incident).
```bash
az network vnet peering update -g rg-net --vnet-name vnet-hub -n hub-to-spoke1 --set allowVirtualNetworkAccess=false
```
```powershell
$p = Get-AzVirtualNetworkPeering -VirtualNetworkName vnet-hub -ResourceGroupName rg-net -Name hub-to-spoke1
$p.AllowVirtualNetworkAccess = $false
Set-AzVirtualNetworkPeering -VirtualNetworkPeering $p
```

## Gateway transit
### Principe
- Le **hub** possède une **VPN gateway** ou une **ExpressRoute gateway** (ou un **Azure Route Server**) ; les spokes l'utilisent pour joindre l'on-prem, sans déployer leur propre passerelle.
- Supporté en peering **régional et global**.
- Côté hub : *Allow gateway transit*. Côté spoke : *Use remote gateways*.
- Les routes de l'on-prem (BGP ou local network gateway) apparaissent dans les tables effectives des spokes avec le next hop `Virtual network gateway`.

### Règles strictes
- *Use remote gateways* n'est activable que sur **un seul** peering d'un VNet.
- Un VNet qui utilise une passerelle distante **ne peut pas avoir sa propre passerelle** (et inversement : impossible d'activer *Use remote gateways* si le spoke a déjà une passerelle).
- La passerelle du hub doit **exister** avant d'activer *Use remote gateways* (sinon erreur).
- Le spoke paie le transfert du peering vers la passerelle ; la passerelle facture son propre trafic.
- Après l'ajout d'un peering, les clients **VPN point-to-site** doivent **retélécharger** leur package de configuration pour recevoir les nouvelles routes.
- Si un peering et une passerelle VNet-to-VNet relient les mêmes VNets, le trafic passe par le **peering**.
- `summarizedGatewayPrefixes` : propriété qui permet d'annoncer à la passerelle des préfixes résumés du spoke (moins de routes côté on-prem).
- Préparer le `GatewaySubnet` du hub (**/27** minimum, sauf SKU VPN Basic /29) : [01 — VNet et sous-réseaux](01-vnet-sous-reseaux.md).

## Non-transitivité : le cas hub-and-spoke
```
        spoke1 10.1.0.0/16 ──peering── hub 10.0.0.0/16 ──peering── spoke2 10.2.0.0/16
                                      (NVA 10.0.1.4 / Azure Firewall / VPN gateway)
```
- hub↔spoke1 et hub↔spoke2 ne donnent **pas** spoke1↔spoke2.
- Dans spoke1, la destination 10.2.x ne correspond à aucune route `VNetPeering` ; elle tombe sur la route système **`10.0.0.0/8 → None`** : paquet **jeté**.
- Diagnostic : *Next hop* (Network Watcher) renvoie `None` ; les **routes effectives** de la NIC montrent `10.0.0.0/16 VNetPeering` mais aucune route vers 10.2.0.0/16 ([08 — Network Watcher](08-network-watcher.md)).
- Le **gateway transit** ne rend pas le peering transitif entre spokes : il partage seulement l'accès à l'on-prem.
- *Allow forwarded traffic* **seul** ne crée aucune route : il autorise le trafic relayé, encore faut-il un relais (NVA) et des UDR.

## Relier deux spokes via une NVA dans le hub
### Configuration complète

| Où | Quoi |
|---|---|
| Hub | NVA ou Azure Firewall (IP privée 10.0.1.4) dans un sous-réseau dédié |
| NIC de la NVA | **IP forwarding** activé sur la NIC Azure (`--ip-forwarding true`) |
| OS de la NVA | Routage activé (Linux `net.ipv4.ip_forward=1`, Windows RRAS) ; Azure Firewall le fait nativement |
| Spoke1 | Route table : `10.2.0.0/16 → VirtualAppliance 10.0.1.4`, associée au sous-réseau |
| Spoke2 | Route table : `10.1.0.0/16 → VirtualAppliance 10.0.1.4` |
| Peerings | *Allow forwarded traffic* sur les liens **spoke → hub** (côté spoke qui reçoit le trafic relayé par la NVA) ; le coche sur tous les liens est l'option simple |

```bash
az network nic update -g rg-net -n nic-nva --ip-forwarding true
az network route-table create -g rg-spoke -n rt-spoke1
az network route-table route create -g rg-spoke --route-table-name rt-spoke1 -n to-spoke2 \
  --address-prefix 10.2.0.0/16 --next-hop-type VirtualAppliance --next-hop-ip-address 10.0.1.4
az network vnet subnet update -g rg-spoke --vnet-name vnet-spoke1 -n snet-app --route-table rt-spoke1
az network vnet peering update -g rg-spoke --vnet-name vnet-spoke1 -n spoke1-to-hub --set allowForwardedTraffic=true
```
- **Service chaining** : une UDR peut viser une NVA ou une **VPN gateway** située dans un VNet appairé ; elle ne peut **pas** viser une **ExpressRoute gateway**.
- Haute disponibilité : deux NVA derrière un **ILB Standard avec HA ports**, et les UDR visent l'IP frontale de l'ILB ([07 — Load Balancer](07-load-balancer.md)).

### Toutes les solutions spoke ↔ spoke

| Solution | Ce qu'il faut configurer | Quand |
|---|---|---|
| Peering direct spoke1↔spoke2 | 2 liens supplémentaires | Peu de spokes ; ingérable à 50 spokes (maillage n×(n−1)/2) |
| **NVA ou Azure Firewall dans le hub** | UDR dans chaque spoke + IP forwarding (NIC + OS) + *Allow forwarded traffic* | Inspection centralisée ; réponse type de l'examen |
| **Azure Virtual Network Manager** | *Connectivity configuration* hub-and-spoke avec **direct connectivity** entre spokes, ou **mesh** | Grand nombre de VNets : hub-and-spoke jusqu'à **1 000 spokes** ; mesh : **250 VNets** par connected group par défaut, 3 000 en mode *high-scale* (inscription) |
| **Virtual WAN** | Hub virtuel managé, routage transitif intégré | Topologie globale managée |

### Azure Virtual Network Manager (AVNM)
- Service de gestion centralisée des VNets : *network groups* (statiques ou dynamiques via Azure Policy), *connectivity configurations* (hub-and-spoke, mesh), *security admin rules*, *routing configurations*.
- Une configuration doit être **déployée** (commit) dans les régions ciblées pour s'appliquer.
- Les **security admin rules** sont évaluées **avant** les NSG ([04 — NSG et ASG](04-nsg-asg.md)).

## Évolutions récentes : GA et preview (approfondissement)

| Fonction | Statut | À retenir |
|---|---|---|
| **Redimensionner l'espace d'adresses** d'un VNet appairé | GA | Sans coupure ; ensuite **synchroniser** le peering (`az network vnet peering sync`), aussi en cross-tenant |
| **Subnet peering** | Derrière un flag d'abonnement (formulaire d'inscription) ; pas de portail : CLI, PowerShell, API, ARM, Terraform | Appairer seulement certains sous-réseaux (`--peer-complete-vnet false --local-subnet-names --remote-subnet-names`) ; 200 sous-réseaux par côté et par lien, 1 000 au total par VNet ; un seul lien entre deux VNets ; type de lien non modifiable |
| Peering **IPv6 uniquement** (`--enable-only-ipv6`) | Public preview | Avec le subnet peering |
| **Disable peering route propagation** (`disablePeeringRoute` sur la route table) | Public preview | Empêche les routes `VNetPeering` dans un sous-réseau ; la NVA doit être dans le même VNet pendant la preview |

```bash
az network vnet update -g rg-net -n vnet-hub --address-prefixes 10.0.0.0/16 10.100.0.0/16
az network vnet peering sync -g rg-spoke --vnet-name vnet-spoke1 -n spoke1-to-hub
```

## Tableaux de comparaison / de décision

| Besoin | Réponse |
|---|---|
| Relier deux VNets de régions différentes | **Peering global** |
| Relier deux VNets de tenants différents | Peering (droits dans les deux tenants, ID de ressource complet) |
| Spokes qui doivent joindre l'on-prem via la VPN gateway du hub | *Allow gateway transit* (hub) + *Use remote gateways* (spokes) |
| Spoke1 ↔ spoke2 avec inspection | NVA / Azure Firewall + UDR + IP forwarding + *Allow forwarded traffic* |
| 200 VNets à relier en maillage | **AVNM** (mesh) |
| Couper temporairement le trafic appairé sans perdre la config | Décocher *Allow access to remote VNet* |
| Espaces 10.0.0.0/16 des deux côtés | Peering impossible : renuméroter un VNet |

| Peering vs passerelle VNet-to-VNet | Peering | VPN gateway VNet-to-VNet |
|---|---|---|
| Chiffrement | Pas d'IPsec (MACsec physique entre datacenters) | IPsec/IKE |
| Bande passante | Limitée par la VM | Limitée par le SKU de passerelle |
| Latence | Backbone, minimale | Plus élevée |
| Coût | Transfert de données | Heures de passerelle + sortie |
| Délai de mise en place | Immédiat | Passerelle : 45 min ou plus |

## Pièges d'examen
- Croire que spoke1 joint spoke2 parce que les deux sont appairés au hub : **non transitif**.
- Cocher *Allow gateway transit* pour faire communiquer deux spokes : ça partage la passerelle vers l'on-prem, ça ne route pas spoke↔spoke.
- Penser qu'*Allow forwarded traffic* suffit : il faut aussi une NVA (IP forwarding NIC + OS) et des UDR.
- Activer *Use remote gateways* sur un spoke qui a déjà sa passerelle, ou sur deux peerings : refusé.
- Oublier le second lien : l'état reste **Initiated**, aucun trafic.
- Lien supprimé d'un côté : l'autre est **Disconnected**, il faut supprimer et recréer les deux.
- Appairer deux VNets aux espaces qui se chevauchent : impossible.
- Croire que le DNS fourni par Azure résout les VM du VNet appairé : non, zone DNS privée liée aux deux VNets.
- Vouloir déplacer un VNet appairé vers un autre RG : supprimer d'abord le peering.
- UDR vers une **ExpressRoute gateway** d'un VNet appairé (service chaining) : non supporté ; seulement NVA ou VPN gateway.

## Questions flash
1. Quel est l'état d'un peering dont un seul lien a été créé ?
<details><summary>Réponse</summary>

**Initiated** ; il passe **Connected** quand le second lien existe.
</details>

2. Quel réglage cocher sur le hub, et lequel sur le spoke, pour le gateway transit ?
<details><summary>Réponse</summary>

Hub : **Allow gateway transit**. Spoke : **Use remote gateways**.
</details>

3. Combien de peerings d'un VNet peuvent avoir *Use remote gateways* ?
<details><summary>Réponse</summary>

**Un seul**, et le VNet ne doit pas avoir sa propre passerelle.
</details>

4. Spoke1 et spoke2 sont appairés au hub. Où part un paquet de spoke1 vers spoke2 sans UDR ?
<details><summary>Réponse</summary>

Il est **jeté** : il correspond à la route système `10.0.0.0/8 → None` (pas de route de peering vers spoke2).
</details>

5. Sur quel lien cocher *Allow forwarded traffic* dans un scénario NVA dans le hub ?
<details><summary>Réponse</summary>

Côté **VNet qui reçoit** le trafic relayé, donc sur les liens spoke → hub (au moins).
</details>

6. Le peering global supporte-t-il le gateway transit ?
<details><summary>Réponse</summary>

**Oui**, régional et global.
</details>

7. Que faire après avoir ajouté un préfixe à l'espace d'adresses d'un VNet appairé ?
<details><summary>Réponse</summary>

**Synchroniser** le peering (`az network vnet peering sync`) ; aucune coupure.
</details>

8. Quel service permet de relier 200 VNets en maillage sans gérer chaque peering ?
<details><summary>Réponse</summary>

**Azure Virtual Network Manager** : connectivity configuration **mesh** (connected group de 250 VNets par défaut, 3 000 en mode high-scale).
</details>

9. Le peering est-il gratuit ?
<details><summary>Réponse</summary>

La **création** est gratuite ; le **transfert de données** entrant et sortant est facturé (plus cher en global).
</details>

10. Peut-on déclarer le peering dans le même `PUT` que le VNet ?
<details><summary>Réponse</summary>

Non : c'est une ressource enfant `virtualNetworkPeerings` séparée.
</details>

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétence « Create and configure virtual network peering »
- https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-peering-overview — régional/global, cross-tenant, gateway transit, service chaining, non-transitivité, AVNM, subnet peering, redimensionnement
- https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-manage-peering — réglages du portail et défauts, états, permissions, commandes CLI/PowerShell, sync, P2S à retélécharger
- https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-faq — Initiated/Connected/Disconnected, Use Remote Gateway sur un peering, déplacement, MACsec, bande passante, Basic LB en global, coût
- https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-udr-overview — routes VNetPeering, route None 10.0.0.0/8, disable peering route propagation (preview)
- https://learn.microsoft.com/en-us/azure/virtual-network-manager/overview — AVNM, configurations de connectivité
- https://learn.microsoft.com/en-us/azure/virtual-network-manager/concept-limitations — 1 000 spokes en hub-and-spoke, connected group 250 VNets par défaut, 3 000 en high-scale
- https://learn.microsoft.com/en-us/azure/virtual-network/how-to-configure-subnet-peering — subnet peering : inscription, outils, 200 sous-réseaux par côté, 1 000 par VNet
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits — 650 peerings par VNet
- https://learn.microsoft.com/en-us/azure/vpn-gateway/vpn-gateway-about-vpn-gateway-settings — GatewaySubnet, délai de création d'une passerelle
