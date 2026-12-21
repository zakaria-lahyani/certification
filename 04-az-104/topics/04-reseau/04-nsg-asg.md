# NSG et ASG — AZ-104
> Fiche détaillée du sujet « NSG et ASG » de la mind map de [04 — Réseau virtuel](../04-reseau.md). Domaine officiel : **Implement and manage virtual networking (15–20 %)** — *Configure secure access to virtual networks* (Create and configure network security groups (NSGs) and application security groups (ASGs) ; Evaluate effective security rules in NSGs).

## L'essentiel en 5 lignes
- Un **NSG** filtre en L3/L4 par règles Allow/Deny : **le plus petit numéro gagne** (100 à 4096) et l'évaluation **s'arrête** à la première correspondance.
- **Stateful** : la réponse d'un flux autorisé repasse seule ; modifier une règle ne touche que les **nouvelles** connexions.
- Associable au **sous-réseau** et/ou à la **NIC** : entrant = sous-réseau puis NIC, sortant = NIC puis sous-réseau ; les deux doivent autoriser.
- Six règles par défaut non supprimables : **65000** VNet, **65001** AzureLoadBalancer entrant / Internet sortant, **65500** Deny all ; contournables par un numéro plus petit.
- Un **ASG** regroupe des NIC par rôle pour écrire des règles sans IP ; toutes ses NIC sont dans le **même VNet**.

## Anatomie d'une règle NSG

| Champ | Valeurs |
|---|---|
| Nom | Unique dans le NSG (jusqu'à 80 caractères) |
| **Priorité** | **100 à 4096** ; deux règles ne peuvent pas avoir la même priorité **dans le même sens** |
| Source / destination | Any, IP, CIDR, plage, **service tag**, **ASG** |
| Ports | Port, plage (`1024-65535`), liste, `*` |
| Protocole | **TCP, UDP, ICMP, ESP, AH, Any** (ESP et AH : pas au portail, via ARM/CLI) |
| Sens | Inbound / Outbound |
| Action | **Allow / Deny** |

### Règles augmentées (augmented security rules)
- Une règle peut contenir **plusieurs IP, plages et ports** (moins de règles à gérer).
- **Service tag** : **un seul** par champ source ou destination. **ASG** : jusqu'à **10 ASG** référencés en source ou destination d'une règle (page des limites).
- Limites (page des limites d'abonnement) : **5 000 NSG** par région et abonnement, **2 000 règles par NSG**, **6 000** IP ou plages par source ou destination.

### Service tags utiles

| Tag | Représente |
|---|---|
| `VirtualNetwork` | Espace du VNet, **VNets appairés**, réseaux on-prem connectés (VPN/ER), préfixes des passerelles virtuelles |
| `Internet` | Espace IP public hors VNet (y compris les IP publiques Azure) |
| `AzureLoadBalancer` | Sonde de santé du LB (`168.63.129.16`), **pas** le trafic client |
| `Storage`, `Storage.WestEurope` | Plages du service Storage (global ou régional) |
| `Sql`, `AzureKeyVault`, `AzureMonitor`, `AzureCloud` | Services Azure |
| `GatewayManager` | Gestion de Bastion, App Gateway, VPN gateway |

## Priorités : le plus petit numéro gagne
- Les règles sont évaluées par **priorité croissante** ; à la première qui correspond (5-tuple), l'action s'applique et l'évaluation **s'arrête**.
- Une **Deny à 200** ne bloque pas un flux déjà autorisé par une **Allow à 100**.
- La largeur de la règle n'a aucune importance, seul le numéro compte.
- **Stateful** : un flux autorisé en entrée n'a pas besoin de règle sortante pour la réponse (et inversement). Les flux existants ne sont pas coupés par une nouvelle règle Deny : seulement les nouvelles connexions (*flow records*).

```bash
az network nsg create -g rg-net -n nsg-web
az network nsg rule create -g rg-net --nsg-name nsg-web -n allow-https --priority 100 \
  --direction Inbound --access Allow --protocol Tcp --destination-port-ranges 443 \
  --source-address-prefixes Internet
az network nsg rule create -g rg-net --nsg-name nsg-web -n deny-ssh-internet --priority 110 \
  --direction Inbound --access Deny --protocol Tcp --destination-port-ranges 22 --source-address-prefixes Internet
az network vnet subnet update -g rg-net --vnet-name vnet-hub -n snet-web --nsg nsg-web
az network nic update -g rg-net -n nic-web1 --network-security-group nsg-web   # au niveau NIC
```
```powershell
$r1 = New-AzNetworkSecurityRuleConfig -Name allow-https -Priority 100 -Direction Inbound -Access Allow `
  -Protocol Tcp -SourceAddressPrefix Internet -SourcePortRange * -DestinationAddressPrefix * -DestinationPortRange 443
$nsg = New-AzNetworkSecurityGroup -Name nsg-web -ResourceGroupName rg-net -Location francecentral -SecurityRules $r1
```
```bicep
resource nsg 'Microsoft.Network/networkSecurityGroups@2024-05-01' = {
  name: 'nsg-web'
  location: resourceGroup().location
  properties: {
    securityRules: [
      {
        name: 'allow-https'
        properties: {
          priority: 100
          direction: 'Inbound'
          access: 'Allow'
          protocol: 'Tcp'
          sourceAddressPrefix: 'Internet'
          sourcePortRange: '*'
          destinationAddressPrefix: '*'
          destinationPortRange: '443'
        }
      }
    ]
  }
}
```

## Les règles par défaut (65000, 65001, 65500)

| Sens | 65000 | 65001 | 65500 |
|---|---|---|---|
| Entrant | **AllowVNetInBound** (VirtualNetwork → VirtualNetwork) | **AllowAzureLoadBalancerInBound** (AzureLoadBalancer → 0.0.0.0/0) | **DenyAllInbound** |
| Sortant | **AllowVnetOutBound** (VirtualNetwork → VirtualNetwork) | **AllowInternetOutBound** (0.0.0.0/0 → Internet) | **DenyAllOutBound** |

- **Non supprimables**, mais on peut les **contourner** avec une règle de numéro plus petit.
- Conséquence : par défaut, tout le trafic privé (VNet, VNets appairés, on-prem) est autorisé, l'entrant Internet est refusé et le sortant Internet autorisé.
- Une règle custom « Deny Any » à 4000 passe **avant** 65001 et bloque la **sonde du Load Balancer** ([07 — Load Balancer](07-load-balancer.md)).

### Trafic plateforme non filtré
- `168.63.129.16` (DNS Azure, DHCP, sonde LB, heartbeat de l'agent) et `169.254.169.254` (IMDS) ne sont **pas** soumis aux règles NSG par défaut. Pour les filtrer explicitement : tags `AzurePlatformDNS`, `AzurePlatformIMDS`, `AzurePlatformLKM`.
- Activation Windows : KMS sur le port 1688 (cassé par une route 0/0 vers une NVA sans chemin vers KMS).
- **Port 25 sortant** : bloqué pour les abonnements PAYG, MSDN, Free Trial, CSP (créés après le 15/11/2017) ; **non bloqué** en Enterprise Agreement ; utiliser un relais SMTP authentifié sur **587**.

### Security admin rules (AVNM)
- Règles d'**Azure Virtual Network Manager**, évaluées **avant** les NSG.
- *Allow* : le trafic continue vers les NSG. *Always allow* : autorisé, NSG ignorés. *Deny* : refusé, NSG ignorés.

## Ordre d'évaluation : sous-réseau puis NIC à l'entrée
### Tableau de l'ordre d'évaluation

| Sens | 1er NSG évalué | 2e NSG évalué |
|---|---|---|
| **Entrant** | NSG du **sous-réseau** | NSG de la **NIC** |
| **Sortant** | NSG de la **NIC** | NSG du **sous-réseau** |

- Même ordre pour le trafic **entre VMs du même sous-réseau**.
- Si un niveau n'a **pas** de NSG, seul l'autre filtre ; si aucun niveau n'a de NSG, tout passe (sauf l'entrant Internet sur une IP publique **Standard**, fermée par défaut).
- Entrant : le NSG voit l'**IP privée** de destination (après traduction de l'IP publique). Sortant : évalué **avant** la traduction (source = IP privée).
- Recommandation Microsoft : associer le NSG **au sous-réseau ou à la NIC**, pas aux deux, sauf besoin précis (sinon diagnostic difficile).
- Un même NSG peut être associé à plusieurs sous-réseaux et NIC de la **même région**.

### Exemple complet : évaluer quatre flux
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

- Variante : 10.0.9.20 → :22 passe SUBNET 200 puis NIC 110 (VirtualNetwork) → **autorisé**.
- **IP flow verify** sur le flux B renvoie `Access: Deny` + `ruleName: …/deny-ssh-jump` ([08 — Network Watcher](08-network-watcher.md)).

### Évaluer les règles effectives
- **Effective security rules** (portail : *VM → Networking* ou *NIC → Effective security rules*) : agrège les règles du sous-réseau et de la NIC, développe les service tags en préfixes.
- Ne teste pas un flux précis : pour ça, **IP flow verify** (VM) ou **NSG diagnostics** (VM, VMSS, App Gateway).
- Le *network verifier* d'AVNM peut aussi analyser l'accessibilité.
```bash
az network nic list-effective-nsg -g rg-net -n nic-web1 -o table
az network watcher test-ip-flow -g rg-net --vm vm-web --direction Inbound --protocol TCP \
  --local 10.0.1.4:22 --remote 10.0.9.10:50000
```

## ASG : des groupes de NIC dans un même VNet
### Principe
- Un **ASG** est un objet logique ; on y **joint des configurations IP de NIC** (web, logique, base).
- Les règles NSG utilisent l'ASG comme **source** ou **destination** : plus besoin de maintenir des listes d'IP quand on ajoute ou retire des VM.
- Une NIC peut appartenir à **plusieurs ASG** (20 ASG max par configuration IP).

### Contraintes
- Toutes les NIC d'un ASG doivent être dans le **même VNet** (celui de la première NIC ajoutée).
- Une règle « ASG source → ASG destination » exige que les deux ASG soient dans le **même VNet**.
- L'ASG est créé dans une région et ne peut contenir que des NIC de cette région.
- Limites : **3 000 ASG** par abonnement, **20 ASG** par configuration IP, **4 000** configurations IP par ASG, **100 ASG** au total dans les règles d'un NSG ; **50 membres max** par ASG quand il est appliqué à un private endpoint.

### Exemple officiel (trois tiers)

| Priorité | Nom | Source | Destination | Port | Action |
|---|---|---|---|---|---|
| 100 | Allow-HTTP-Inbound-Internet | Internet | **AsgWeb** | 80 | Allow |
| 110 | Allow-Database-BusinessLogic | **AsgLogic** | **AsgDb** | 1433 TCP | Allow |
| 120 | Deny-Database-All | * | **AsgDb** | 1433 | Deny |

- La règle 120 bloque l'accès SQL pour tout le reste (y compris le VNet, autorisé sinon par 65000).
```bash
az network asg create -g rg-net -n asg-web
az network asg create -g rg-net -n asg-db
az network nic ip-config update -g rg-net --nic-name nic-web1 -n ipconfig1 --asgs asg-web
az network nsg rule create -g rg-net --nsg-name nsg-app -n allow-web-to-db --priority 110 \
  --direction Inbound --access Allow --protocol Tcp --source-asgs asg-web \
  --destination-asgs asg-db --destination-port-ranges 1433
```

## Tableaux de comparaison / de décision

| Besoin | Outil |
|---|---|
| Filtrer par rôle applicatif sans IP | **ASG** dans les règles NSG |
| Filtrer vers un service Azure sans maintenir ses IP | **Service tag** (`Storage.WestEurope`, `Sql`) |
| Règle imposée par l'équipe centrale, non contournable par les équipes | **Security admin rule** AVNM (Deny / Always allow) |
| Filtrage L7, FQDN, threat intelligence | **Azure Firewall** (pas un NSG) |
| Savoir quelle règle bloque un flux d'une VM | **IP flow verify** |
| Voir toutes les règles appliquées à une NIC | **Effective security rules** |
| Même diagnostic pour un VMSS | **NSG diagnostics** |

| | NSG | ASG | Azure Firewall |
|---|---|---|---|
| Nature | Liste de règles L3/L4 | Groupe logique de NIC | Pare-feu managé L3–L7 |
| Associé à | Sous-réseau, NIC | NIC (configuration IP) | Sous-réseau `AzureFirewallSubnet` + UDR |
| Coût | Gratuit | Gratuit | Payant |

## Pièges d'examen
- Croire qu'une **Deny à 200** bloque un flux autorisé par une **Allow à 100** : non.
- Oublier que l'entrant traverse **les deux** NSG (sous-réseau puis NIC) et que le sortant commence par la **NIC**.
- Supposer que `VirtualNetwork` ne couvre que le VNet local : il inclut les **VNets appairés** et l'on-prem connecté.
- Ajouter une règle sortante pour laisser passer la **réponse** d'un flux entrant autorisé : inutile, NSG stateful.
- Bloquer `AzureLoadBalancer` (ou Deny Any à 4000) : la sonde tombe, le LB arrête d'envoyer.
- Mettre dans un même ASG des NIC de **deux VNets** : impossible.
- Penser qu'une nouvelle règle Deny coupe les connexions **établies** : seules les nouvelles sont concernées.
- Utiliser une priorité **50** ou **5000** pour une règle custom : la plage est 100–4096.
- Croire qu'une VM avec IP publique Standard et **aucun NSG** est ouverte : l'IP Standard est fermée par défaut.
- Envoyer des mails sur le **port 25** depuis un abonnement PAYG : bloqué, utiliser un relais sur 587.

## Questions flash
1. Plage de priorité des règles custom ?
<details><summary>Réponse</summary>

**100 à 4096** ; le plus petit numéro est évalué en premier.
</details>

2. Ordre d'évaluation pour un flux sortant d'une VM ?
<details><summary>Réponse</summary>

NSG de la **NIC** puis NSG du **sous-réseau**.
</details>

3. Quelles sont les trois règles par défaut entrantes ?
<details><summary>Réponse</summary>

**AllowVNetInBound** (65000), **AllowAzureLoadBalancerInBound** (65001), **DenyAllInbound** (65500).
</details>

4. Peut-on supprimer une règle par défaut ?
<details><summary>Réponse</summary>

**Non** ; on la contourne par une règle de numéro plus petit.
</details>

5. Faut-il une règle sortante pour la réponse à une requête HTTPS entrante autorisée ?
<details><summary>Réponse</summary>

**Non** : les NSG sont **stateful**.
</details>

6. Le tag `VirtualNetwork` inclut-il un VNet appairé ?
<details><summary>Réponse</summary>

**Oui** (ainsi que l'on-prem connecté par VPN/ER).
</details>

7. Une NIC de VNet1 et une NIC de VNet2 peuvent-elles être dans le même ASG ?
<details><summary>Réponse</summary>

**Non** : toutes les NIC d'un ASG sont dans le même VNet.
</details>

8. Quel outil renvoie Allow/Deny **et le nom de la règle** pour un flux d'une VM ?
<details><summary>Réponse</summary>

**IP flow verify** (Network Watcher).
</details>

9. Une règle Deny ajoutée coupe-t-elle une session SSH déjà ouverte ?
<details><summary>Réponse</summary>

**Non** : elle ne s'applique qu'aux **nouvelles** connexions.
</details>

10. Qu'évalue-t-on avant les NSG quand AVNM est déployé ?
<details><summary>Réponse</summary>

Les **security admin rules** ; *Always allow* et *Deny* court-circuitent les NSG.
</details>

## Points non confirmés
- Nombre d'ASG par règle : la page *NSG overview* dit encore qu'on ne peut pas mettre plusieurs ASG dans une règle, alors que la page des limites (plus précise, chiffrée) autorise **10 ASG par règle** en source ou destination. La fiche retient 10.

## Sources
- https://learn.microsoft.com/en-us/azure/virtual-network/network-security-groups-overview — champs de règle, priorités 100–4096, protocoles, stateful, règles par défaut, augmented rules, admin rules, trafic plateforme, port 25
- https://learn.microsoft.com/en-us/azure/virtual-network/network-security-group-how-it-works — ordre sous-réseau / NIC, intra-sous-réseau, recommandation d'un seul niveau, IP flow verify
- https://learn.microsoft.com/en-us/azure/virtual-network/application-security-groups — ASG, exemple trois tiers, même VNet
- https://learn.microsoft.com/en-us/azure/virtual-network/service-tags-overview — service tags
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits — limites NSG et ASG (2 000 règles, 6 000 IP par champ, 10 ASG par règle, 100 ASG par NSG, 20 ASG par configuration IP)
- https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-overview — 50 membres max par ASG avec un private endpoint
- https://learn.microsoft.com/en-us/azure/network-watcher/ip-flow-verify-overview — IP flow verify
