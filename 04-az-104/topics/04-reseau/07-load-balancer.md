# Azure Load Balancer — AZ-104
> Fiche détaillée du sujet « Load Balancer » de la mind map de [04 — Réseau virtuel](../04-reseau.md). Domaine officiel : **Implement and manage virtual networking (15–20 %)** — *Configure name resolution and load balancing* (Configure an internal or public load balancer ; Troubleshoot load balancing).

## L'essentiel en 5 lignes
- Load Balancer = répartiteur **couche 4** (TCP/UDP) : un frontend, un pool, une sonde ; seules les instances saines reçoivent les **nouvelles** connexions.
- **Public** (frontend IP publique) ou **interne / ILB** (IP privée) ; **Standard** est le seul SKU à déployer (Basic retiré le 30/09/2025), fermé par défaut.
- Sonde TCP, HTTP ou HTTPS depuis `168.63.129.16` (tag `AzureLoadBalancer`) : ne jamais la bloquer par une règle NSG plus prioritaire que 65001.
- **HA ports** (`protocol All`, port 0) : tous les ports TCP/UDP, **ILB Standard uniquement**, pour des NVA en haute disponibilité.
- Règle de répartition = tout le pool ; **inbound NAT rule** = une VM précise ; **outbound rule** = SNAT sortant, LB public Standard uniquement.

## SKU : Standard, le seul à déployer
### Comparatif des SKU

| | **Standard** | Basic (**retiré le 30/09/2025**) | Gateway |
|---|---|---|---|
| Usage | Cas général, public ou interne | Ne plus utiliser | Insérer de façon transparente des NVA tierces (chaînage) |
| Backend | NIC ou IP, VM/VMSS d'**un seul VNet** (jusqu'à 5 000 instances) | Availability set ou VMSS uniquement | NVA |
| Sondes | TCP, HTTP, **HTTPS** | TCP, HTTP | |
| Sécurité | **Fermé par défaut** à l'entrée (NSG requis) ; le trafic interne vers un ILB est autorisé | Ouvert par défaut | |
| Zones | Zone-redundant ou zonal | Non | |
| Outbound rules, HA ports | Oui | Non | |
| SLA | **99,99 %** | Aucun | |

- Standard : opérations de configuration en moins de 30 s, métriques multidimensionnelles (Azure Monitor), **TCP reset** sur idle, plusieurs frontends, joignable via **peering global** (ILB), compatible NAT gateway et Private Link.
- **Global tier** : load balancer **cross-region** (frontend anycast) devant des LB régionaux Standard.
- Le SKU de l'**IP publique** doit correspondre à celui du LB (Standard ↔ Standard).
- Déplacement entre **groupes de ressources** supporté ; **pas entre abonnements**.

### Public ou interne

| | LB public | LB interne (ILB) |
|---|---|---|
| Frontend | IP publique Standard | IP privée d'un sous-réseau |
| Clients | Internet | VNet, VNets appairés (régional et global), on-prem via VPN/ER |
| Cas typique | Site web, SNAT sortant via outbound rules | Tier applicatif ou base, NVA (HA ports) |
| Sortie Internet | Outbound rules | L'ILB ne fournit **aucune** sortie : la VM sort par une méthode explicite (NAT gateway de préférence) ou, si son sous-réseau n'est pas privé, par l'accès sortant par défaut |

### Créer un ILB Standard
```bash
az network lb create -g rg-app -n ilb-web --sku Standard --vnet-name vnet-app --subnet snet-app \
  --frontend-ip-name fe --private-ip-address 10.0.1.100 --backend-pool-name bepool
az network lb probe create -g rg-app --lb-name ilb-web -n hp80 --protocol Http --port 80 --path /
az network lb rule create -g rg-app --lb-name ilb-web -n r80 --protocol Tcp --frontend-port 80 \
  --backend-port 80 --frontend-ip-name fe --backend-pool-name bepool --probe-name hp80
az network nic ip-config address-pool add -g rg-app --nic-name nic-web1 --ip-config-name ipconfig1 \
  --lb-name ilb-web --address-pool bepool
```
```bash
# LB public : frontend sur une IP publique Standard
az network public-ip create -g rg-app -n pip-lb --sku Standard --zone 1 2 3
az network lb create -g rg-app -n lb-pub --sku Standard --public-ip-address pip-lb \
  --frontend-ip-name fe --backend-pool-name bepool
```
```powershell
$fe = New-AzLoadBalancerFrontendIpConfig -Name fe -PrivateIpAddress 10.0.1.100 -SubnetId $subnet.Id
$be = New-AzLoadBalancerBackendAddressPoolConfig -Name bepool
$hp = New-AzLoadBalancerProbeConfig -Name hp80 -Protocol Http -Port 80 -RequestPath / -IntervalInSeconds 15 -ProbeCount 2
$rule = New-AzLoadBalancerRuleConfig -Name r80 -FrontendIpConfiguration $fe -BackendAddressPool $be `
  -Probe $hp -Protocol Tcp -FrontendPort 80 -BackendPort 80
New-AzLoadBalancer -Name ilb-web -ResourceGroupName rg-app -Location francecentral -Sku Standard `
  -FrontendIpConfiguration $fe -BackendAddressPool $be -Probe $hp -LoadBalancingRule $rule
```
- Limites Standard (par région et abonnement) : 1 000 LB, 600 frontends, 1 500 règles, 600 outbound rules, 5 000 instances par backend pool.

## Les composants d'un load balancer

| Composant | Rôle | À retenir |
|---|---|---|
| **Frontend IP configuration** | IP publique (Standard) ou privée | Plusieurs frontends possibles |
| **Backend pool** | VM/VMSS par **NIC** ou par **IP** | **Même VNet** ; une VM arrêtée peut y rester (pas sondée) ; plusieurs pools ; **pas de private endpoint** |
| **Health probe** | Vérifie la santé de chaque instance | Instance en échec = plus de **nouvelles** connexions |
| **Load-balancing rule** | Frontend:port → **tout** le pool:port | Entrant ; associe une sonde |
| **HA ports** | Règle `protocol All`, port `0` | ILB Standard seulement |
| **Inbound NAT rule** | Frontend:port → **une VM précise** (ex. 50001 → VM1:22) | Pas de sonde requise |
| **Outbound rule** | SNAT sortant du pool | **LB public Standard** uniquement |

### Persistance de session (distribution mode)

| Portail | Valeur ARM / CLI | Hash | Effet |
|---|---|---|---|
| **None** (défaut) | `Default` | 5-tuple (IP/port source, IP/port destination, protocole) | Chaque nouvelle connexion peut aller sur une autre instance |
| **Client IP** | `SourceIP` | 2-tuple (IP source, IP destination) | Un client reste sur la même instance |
| **Client IP and protocol** | `SourceIPProtocol` | 3-tuple (+ protocole) | Idem, par protocole |
- Modifiable **sans interruption**.
```bash
az network lb rule update -g rg-app --lb-name ilb-web -n r80 --load-distribution SourceIP
```

### Limites de fonctionnement
- **Pas d'ICMP** équilibré (sauf HA ports sur ILB).
- Une règle ne traverse pas **deux VNets** (backend d'un seul VNet).
- Une VM du backend **ne peut pas** joindre le frontend de **son propre ILB** (le flux échoue).
- Pas de **fragments** IP.
- Au plus un LB public et un ILB (basés NIC) par availability set.

## Sondes de santé et tag AzureLoadBalancer
### Health probes

| Paramètre | Valeur |
|---|---|
| Protocoles | **TCP** (connexion acceptée), **HTTP** et **HTTPS** (réponse **200** exigée) |
| Intervalle | **5 s** par défaut au portail ; **15 s** par défaut en ARM, CLI, PowerShell (minimum 5 s) |
| Timeout HTTP(S) | 30 s |
| Seuil (*probe threshold*) | Nombre d'échecs consécutifs avant de marquer l'instance en panne (s'applique aux timeouts) |
| Source | **`168.63.129.16`** (tag **`AzureLoadBalancer`**) ; IPv6 `fe80::1234:5678:9abc` |
| Ports HTTP interdits | 19, 21, 25, 70, 110, 119, 143, 220, 993 |

- Instance en échec : plus de **nouvelles** connexions ; les connexions TCP **établies** continuent (Standard) même si **toutes** les sondes tombent, à condition que le pool compte **plus d'une instance**. Les flux **UDP** basculent vers une instance saine ; si toutes sont en échec, l'UDP s'arrête.
- La règle NSG par défaut **AllowAzureLoadBalancerInBound (65001)** laisse passer la sonde ; une règle custom Deny plus prioritaire la bloque ([04 — NSG et ASG](04-nsg-asg.md)). Bloquer la sonde est « non supporté ».
- Une **VM arrêtée** n'est pas sondée.

## HA ports : tous les ports sur un ILB
- Règle de répartition avec **`protocol All`**, **frontend port 0**, **backend port 0** : tous les flux TCP et UDP, sur **tous les ports**, sont répartis.
- **ILB Standard uniquement** ; supporte aussi l'ICMP.
- Cas d'usage : **NVA / pare-feu en haute disponibilité** dans le hub ; les UDR des spokes visent l'**IP frontale de l'ILB** comme next hop `VirtualAppliance` ([03 — Routage UDR](03-routage-udr.md)).
```bash
az network lb rule create -g rg-hub --lb-name ilb-nva -n ha-ports --protocol All \
  --frontend-port 0 --backend-port 0 --frontend-ip-name fe --backend-pool-name nvapool --probe-name hp-nva
```

## Trafic sortant et outbound rules
- **LB public Standard** : *outbound rules* pour le SNAT du pool (choix des IP frontales, ports alloués).
- Ports SNAT : **64 000 par IP frontale** ; chaque port utilisé par une règle de répartition ou une NAT rule consomme un bloc de 8 ports SNAT.
- Allocation **par défaut** (déconseillée en production), par IP frontale et plafonnée à 1 024 : 1–50 instances → **1 024** ports, 51–100 → 512, 101–200 → 256, 201–400 → 128, 401–800 → 64, 801–1 000 → 32.
- Allocation manuelle recommandée : ports par instance = nombre d'IP frontales × 64 000 / nombre d'instances.
- **Idle timeout** de 4 à 120 min (défaut 4) ; `enableTcpReset`.
- Sur la règle de répartition, `disableOutboundSnat` pour éviter le SNAT implicite.
- **NAT gateway** recommandée pour la sortie à grande échelle (prend le pas sur le LB pour la sortie).
- **ILB Standard** : il ne fournit **aucune** sortie Internet. Les VM du pool sortent par une méthode explicite (NAT gateway sur le sous-réseau, recommandée) ou, si leur sous-réseau n'est pas privé, par l'**accès sortant par défaut** ; dans un sous-réseau privé (nouveaux VNets, API après le 31/03/2026), sans méthode explicite, pas de sortie ([01 — VNet et sous-réseaux](01-vnet-sous-reseaux.md)).
```bash
az network lb outbound-rule create -g rg-app --lb-name lb-pub -n out --frontend-ip-configs fe \
  --protocol All --idle-timeout 15 --outbound-ports 10000 --address-pool bepool
```

## Dépanner un load balancer : checklist
1. **Health probe** : l'application écoute-t-elle sur le port (et le chemin HTTP qui renvoie 200) de la sonde ? Métrique **Health Probe Status** (*DipAvailability*).
2. **NSG** (sous-réseau **et** NIC) : autoriser le port applicatif depuis la source cliente **et** ne pas bloquer le tag **`AzureLoadBalancer`** (une règle custom « Deny Any » à 4000 passe **avant** 65001 et tue la sonde).
3. **Backend** : VM dans le pool, démarrée, même VNet ; pare-feu de l'OS (iptables, Windows Firewall) ; bon port backend dans la règle.
4. **Chemin** : client dans le pool qui appelle son ILB (non supporté) ; UDR qui renvoie le retour via une NVA asymétrique ; LB public Standard sans NSG autorisant (fermé par défaut).
5. **Métriques et outils** : **Data Path Availability** (*VipAvailability*), Health Probe Status, **Connection troubleshoot**, **IP flow verify** depuis la VM backend ([08 — Network Watcher](08-network-watcher.md)).
- Insights réseau et métriques du LB : [03 — Insights réseau](../05-monitoring-sauvegarde/03-insights-reseau.md).

### Exemple : backends « unhealthy »
- Application sur TCP 8080, sonde HTTP sur 80 `/health`, NSG backend avec une règle 4000 *Deny Any*.
- Corrections : sonde sur le bon port (8080) ou faire répondre l'application sur 80/health ; règle **Allow AzureLoadBalancer** avec une priorité < 4000.

## Commandes à reconnaître

| Commande | Ce qu'elle fait |
|---|---|
| `az network lb create --sku Standard --private-ip-address 10.0.1.100 --vnet-name … --subnet …` | **ILB** Standard |
| `az network lb create --sku Standard --public-ip-address pip-lb` | LB **public** Standard |
| `az network lb probe create --protocol Http --port 80 --path /` | Sonde HTTP (réponse 200 attendue) |
| `az network lb rule create --protocol Tcp --frontend-port 80 --backend-port 80 --probe-name …` | Règle de répartition |
| `az network lb rule create --protocol All --frontend-port 0 --backend-port 0` | Règle **HA ports** (ILB) |
| `az network lb inbound-nat-rule create --frontend-port 50001 --backend-port 22` | NAT vers **une** VM |
| `az network lb outbound-rule create --outbound-ports …` | SNAT sortant (LB public) |
| `az network nic ip-config address-pool add --lb-name … --address-pool …` | Ajouter une NIC au backend pool |
| `az network lb rule update --load-distribution SourceIP` | Persistance **Client IP** |

## Tableaux de comparaison / de décision

| Besoin | Service |
|---|---|
| TCP/UDP régional, public ou interne | **Load Balancer Standard** |
| HTTP(S) régional : URL, TLS offload, WAF, cookie affinity | **Application Gateway** |
| HTTP(S) global, CDN, WAF | **Front Door** |
| Répartition DNS globale (non-HTTP) | **Traffic Manager** |
| TCP/UDP multi-région | LB **Global tier** (cross-region) |
| NVA en haute dispo | **ILB Standard + HA ports** |
| SSH vers une VM précise derrière un LB public | **Inbound NAT rule** (ou Bastion) |
| Sortie Internet du pool | **Outbound rule** ou, mieux, **NAT gateway** |

| Symptôme | Cause probable |
|---|---|
| Toutes les instances unhealthy | Sonde sur le mauvais port/chemin, ou NSG bloquant `AzureLoadBalancer` |
| LB public injoignable, sonde OK | NSG n'autorise pas le port depuis Internet (Standard fermé par défaut) |
| Test depuis une VM du pool vers l'ILB échoue | Scénario non supporté |
| Un client « colle » toujours au même backend | Persistance Client IP |
| Ping vers le frontend sans réponse | ICMP non équilibré (sauf HA ports) |

## Pièges d'examen
- Choisir **Basic** : retiré, toute réponse « Basic » est suspecte.
- Utiliser HA ports sur un **LB public** : ILB Standard uniquement.
- Bloquer la sonde avec une règle Deny plus prioritaire que 65001.
- Tester l'ILB **depuis une VM de son propre pool** : échec, non supporté.
- Confondre **inbound NAT rule** (une VM) et **load-balancing rule** (tout le pool).
- Croire que la persistance par défaut est Client IP : c'est **None** (5-tuple).
- Attendre des **outbound rules** sur un ILB : LB public Standard uniquement.
- Mettre des VM de **deux VNets** dans le même backend pool : impossible.
- Croire qu'une sonde HTTP accepte un 302 : seul **200** est sain.
- Penser que Load Balancer fait du routage par URL : couche 4, c'est **Application Gateway**.

## Questions flash
1. Quels SKU de Load Balancer peut-on encore déployer ?
<details><summary>Réponse</summary>

**Standard** (et **Gateway** pour les NVA tierces ; tier Global pour le cross-region). Basic est retiré depuis le 30/09/2025.
</details>

2. Quelle IP source utilisent les sondes de santé ?
<details><summary>Réponse</summary>

**168.63.129.16**, représentée par le tag **AzureLoadBalancer**.
</details>

3. Où peut-on configurer une règle HA ports ?
<details><summary>Réponse</summary>

Sur un **ILB Standard** uniquement (`protocol All`, port 0).
</details>

4. Mode de distribution par défaut ?
<details><summary>Réponse</summary>

**None** (`Default`) : hash **5-tuple**.
</details>

5. Différence entre inbound NAT rule et load-balancing rule ?
<details><summary>Réponse</summary>

NAT rule : frontend:port → **une VM précise** ; LB rule : frontend:port → **tout le pool**.
</details>

6. Que se passe-t-il pour les connexions TCP établies si toutes les sondes échouent (Standard) ?
<details><summary>Réponse</summary>

Elles **continuent** ; seules les nouvelles connexions ne sont plus envoyées.
</details>

7. Intervalle par défaut d'une sonde créée en CLI ?
<details><summary>Réponse</summary>

**15 s** (5 s au portail ; minimum 5 s).
</details>

8. Un LB Standard public sans NSG sur les backends laisse-t-il passer le trafic Internet ?
<details><summary>Réponse</summary>

**Non** : Standard est fermé par défaut ; un NSG doit autoriser le port.
</details>

9. Quel composant fournit le SNAT sortant explicite d'un pool ?
<details><summary>Réponse</summary>

Une **outbound rule** sur un **LB public Standard** (ou une NAT gateway, recommandée).
</details>

10. Quel service choisir pour un routage par chemin d'URL avec WAF ?
<details><summary>Réponse</summary>

**Application Gateway** (couche 7).
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/load-balancer/skus — Standard vs Basic retiré, Gateway, fonctions, sécurité par défaut, SLA, déplacement
- https://learn.microsoft.com/en-us/azure/load-balancer/components — frontend, backend pool, règles, HA ports, inbound NAT, outbound, limites de fonctionnement
- https://learn.microsoft.com/en-us/azure/load-balancer/load-balancer-custom-probe-overview — sondes, intervalles, 168.63.129.16, ports interdits, comportement en échec
- https://learn.microsoft.com/en-us/azure/load-balancer/distribution-mode-concepts — None / Client IP / Client IP and protocol
- https://learn.microsoft.com/en-us/azure/load-balancer/outbound-rules — outbound rules, ports SNAT, idle timeout, ILB sans sortie
- https://learn.microsoft.com/en-us/azure/load-balancer/load-balancer-outbound-connections — 64 000 ports SNAT par IP frontale, blocs de 8, table d'allocation par défaut, ordre des méthodes sortantes
- https://learn.microsoft.com/en-us/azure/load-balancer/load-balancer-ha-ports-overview — HA ports sur ILB Standard
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits — limites Load Balancer Standard
- https://learn.microsoft.com/en-us/troubleshoot/azure/load-balancer/troubleshoot-common-problems/load-balancer-troubleshoot — index de dépannage
