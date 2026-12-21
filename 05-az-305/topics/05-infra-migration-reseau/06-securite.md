# Sécurité réseau : NSG, Azure Firewall, WAF, accès privé, DDoS — AZ-305
> Fiche détaillée du sujet « Sécurité » de la mind map de [05 — Infrastructure : migrations et réseau](../05-infra-migration-reseau.md). Domaine officiel : **Design infrastructure solutions (30–35 %)** → *Design network solutions* → « Recommend a solution to optimize network security ».

## L'essentiel en 5 lignes
- **NSG** = filtrage **L3/L4** stateful (5-tuple, allow/deny) sur sous-réseau ou NIC, regroupé par rôle avec des **ASG** ; **pas de FQDN**, pas d'inspection. Règles imposées et non contournables à grande échelle → **security admin rules** d'**Azure Virtual Network Manager**.
- **Azure Firewall** : pare-feu managé stateful L3–L7. **Basic** ≤ 250 Mbit/s (threat intelligence en *alerte* seulement), **Standard** ≤ 30 Gbit/s (FQDN tous ports, **web categories**, threat intelligence, **DNS proxy**), **Premium** ≤ 100 Gbit/s (**inspection TLS sortante**, **IDPS**, **filtrage d'URL complet**). Politique centralisée : **Firewall Manager**.
- **WAF** = couche 7 (OWASP : SQLi, XSS, bots) sur **Front Door** (global ; règles managées et bot protection en **Premium**) ou **Application Gateway WAF v2** (régional) ; le **TLS entrant** se termine sur Application Gateway, pas sur Azure Firewall.
- **Private endpoint** = IP **privée** du PaaS dans le VNet, joignable depuis peering, VPN et ExpressRoute, accès public désactivable ; **service endpoint** = chemin optimisé vers l'IP **publique** depuis des sous-réseaux, gratuit, **pas depuis l'on-prem** ; **Network Security Perimeter** = périmètre autour de PaaS hors VNet contre l'**exfiltration**.
- **DDoS** : infrastructure protection gratuite pour tous ; **DDoS Network Protection** (par 100 IP, VNet entier, **Rapid Response**, **cost protection**, remise WAF) vs **DDoS IP Protection** (par IP, sans ces trois avantages).

## NSG L4
### Rappels de conception
- **Stateful** : une réponse à un flux autorisé est autorisée automatiquement.
- Associé à un **sous-réseau** et/ou une **NIC** (les deux s'appliquent : entrée = NSG du sous-réseau puis de la NIC).
- Règles par **priorité** (plus petit nombre d'abord) ; règles par défaut : autoriser le trafic intra-VNet et la sonde du Load Balancer, refuser le reste en entrée.
- **Service tags** (ex. `Storage.WestEurope`, `AzureCloud`, `Internet`) et **ASG** (regrouper les VMs par rôle : `asg-web`, `asg-db`) évitent de gérer des IP.
- Non supporté sur le **GatewaySubnet**.
- Prérequis : [NSG et ASG (AZ-104)](../../../04-az-104/topics/04-reseau/04-nsg-asg.md).

### Quand le NSG ne suffit pas
| Exigence | NSG ? | Bonne réponse |
|---|---|---|
| Filtrer par **FQDN** (`*.windowsupdate.com`) | Non | **Azure Firewall** |
| Inspecter le contenu, IDPS, TLS | Non | **Azure Firewall Premium** |
| Bloquer SQLi / XSS | Non | **WAF** |
| Règles centrales que les équipes applicatives ne peuvent pas surcharger | Non (un propriétaire peut modifier son NSG) | **Virtual Network Manager security admin rules** (évaluées avant les NSG ; Allow, Deny, Always Allow) |
| Micro-segmentation entre tiers d'une app | **Oui** | NSG + ASG |

## Firewall Premium TLS IDPS
### Comparaison des SKU
| Fonction | Basic | Standard | Premium |
|---|---|---|---|
| FQDN applicatif (SNI) HTTP/S et SQL | Oui | Oui | Oui |
| FQDN réseau, **tous ports et protocoles** | — | Oui | Oui |
| Stateful 5-tuple, SNAT + DNAT | Oui | Oui | Oui |
| Zones de disponibilité, HA intégrée | Oui | Oui | Oui |
| Débit (autoscale) | **250 Mbit/s** | **30 Gbit/s** | **100 Gbit/s** |
| Fat flow | — | 1 Gbit/s | 10 Gbit/s |
| Threat intelligence | **Alerte seulement** | Oui (alerte et refus) | Oui |
| **Web categories** | — | Oui | Oui |
| **DNS proxy** + DNS personnalisé | — | Oui | Oui |
| **TLS sortant** (forward proxy) | — | — | **Oui** |
| **IDPS** managé | — | — | **Oui** |
| **Filtrage d'URL complet** (chemin, avec terminaison TLS) | — | — | **Oui** |
| TLS **entrant** (reverse proxy) | — | — | Via **Application Gateway** |

- Coût : charge fixe de déploiement par heure + traitement par Go ; Basic < Standard < Premium. Règle Microsoft : **le SKU le plus bas qui remplit l'exigence** (mais jamais en dessous : « inspection TLS » impose Premium même si l'on veut minimiser les coûts).
- **AI Security add-on** (preview) disponible sur Premium.

### Placement et routage
- **Hub-and-spoke** : firewall dans le hub, **UDR 0.0.0.0/0** des spokes vers son IP privée ; trafic spoke-to-spoke également forcé par le firewall (le peering n'est pas transitif).
- **Virtual WAN** : **secured virtual hub** + **routing intent** (trafic Internet et/ou privé).
- **Firewall Manager** : **Firewall Policy** partagée (politiques parent/enfant), gestion de plusieurs firewalls et hubs sécurisés.
- **DNS proxy** : nécessaire pour filtrer par FQDN dans les règles **réseau** ; peut aussi servir de forwarder pour les private endpoints.
- Associer une **NAT Gateway** au sous-réseau du firewall pour multiplier les ports SNAT sortants.

```bash
# Politique Premium avec IDPS en mode refus, puis firewall Premium dans le hub
az network firewall policy create -g rg-hub -n fwpol-prod --sku Premium \
  --idps-mode Deny
az network firewall create -g rg-hub -n fw-hub --sku AZFW_VNet --tier Premium \
  --firewall-policy fwpol-prod
# Rattachement au sous-réseau AzureFirewallSubnet du hub avec une IP publique Standard
az network firewall ip-config create -g rg-hub -f fw-hub -n ipcfg-fw \
  --public-ip-address pip-fw --vnet-name vnet-hub
```
(L'inspection TLS exige en plus un **certificat d'autorité intermédiaire** stocké dans Key Vault et référencé par la politique.)

### Autres briques du chemin de données
| Besoin | Service |
|---|---|
| NVA tierces (pare-feu, IDS) insérées de façon **transparente** devant un LB Standard public ou l'IP d'une VM, flux symétriques, VXLAN | **Gateway Load Balancer** |
| NVA (SD-WAN, pare-feu tiers) qui échange des routes **BGP** avec le VNet, sans maintenir d'UDR | **Azure Route Server** (route reflector, **hors du chemin de données**, **16 pairs BGP**, 4 000 routes par pair, branch-to-branch ER/VPN) |
| RDP/SSH sans IP publique sur les VMs | **Azure Bastion** |

## WAF L7
| | **WAF sur Front Door** | **WAF sur Application Gateway (WAF v2)** |
|---|---|---|
| Portée | **Global**, en bordure (edge) | **Régional**, dans le VNet |
| Règles personnalisées (IP, géo, rate limiting) | Standard et Premium | Oui |
| **Règles managées Microsoft** (OWASP) | **Premium** seulement | Oui |
| **Bot protection** | **Premium** seulement | Oui |
| Origines privées | **Private Link** vers l'origine (**Premium**) | Backend dans le VNet |
| Cas | App multi-région, utilisateurs mondiaux | App régionale, routage interne, TLS de bout en bout |

- Modes **Detection** (journaliser) puis **Prevention** (bloquer) : démarrer en Detection pour éviter les faux positifs.
- Combinaison classique : **Front Door Premium** (WAF global, DDoS en bordure) → **Application Gateway** (WAF régional, routage interne) → VMs/AKS ; verrouiller l'origine pour n'accepter que Front Door (Private Link ou en-tête/ID de Front Door).
- **Front Door (classic)** : plus de création depuis le 31/03/2025, retrait le **31/03/2027**. **Application Gateway v1** : retirée le **28/04/2026**.
- Le WAF protège le trafic web **entrant** ; il ne filtre pas le trafic sortant des VNets (→ Azure Firewall).
- Détails des services de load balancing : [07 — Load balancing](07-load-balancing.md).

## Private endpoint IP privée
### Private endpoint, service endpoint, Private Link service
| | **Private endpoint** | **Service endpoint** | **Private Link service** |
|---|---|---|---|
| Ce que c'est | NIC avec **IP privée** du PaaS dans votre VNet | Route optimisée du sous-réseau vers l'IP **publique** du service | **Votre** service (derrière un LB Standard) exposé en privé à d'autres VNets / clients |
| Depuis l'on-prem (VPN/ER) | **Oui** | **Non** | Oui (via leur private endpoint) |
| Accès public du PaaS | Peut être **désactivé** | Reste public, restreint par le firewall du service | — |
| DNS | Zone **privatelink.*** requise | Aucun changement | — |
| Exfiltration | Ne donne accès qu'à **la ressource** ciblée | Tout le service → ajouter des **service endpoint policies** (Storage) | — |
| Coût | Facturé (heure + données) | **Gratuit** | Facturé |

- DNS : une zone `privatelink.*` par type de service, dans le hub, liée à tous les VNets clients ; on-prem → **DNS Private Resolver** + forwarder vers la **zone publique** (détail dans [05 — Connectivité](05-connectivite.md#dns-hybride-et-private-endpoints)).
- Prérequis AZ-104 : [accès privé](../../../04-az-104/topics/04-reseau/05-acces-prive.md).

```bash
# Private endpoint pour le service blob d'un compte, avec intégration DNS
az network private-endpoint create -g rg-hub -n pe-stdata-blob \
  --vnet-name vnet-hub --subnet snet-pe \
  --private-connection-resource-id "$STORAGE_ID" --group-id blob \
  --connection-name pe-stdata-blob-conn
az network private-dns zone create -g rg-hub -n privatelink.blob.core.windows.net
az network private-dns link vnet create -g rg-hub -n link-hub \
  --zone-name privatelink.blob.core.windows.net --virtual-network vnet-hub \
  --registration-enabled false
az network private-endpoint dns-zone-group create -g rg-hub \
  --endpoint-name pe-stdata-blob -n default \
  --private-dns-zone privatelink.blob.core.windows.net --zone-name blob
```

### Service endpoint policies
- Filtrent le trafic **sortant** d'un sous-réseau vers **Azure Storage** via service endpoint : seuls les comptes listés (compte, groupe de ressources ou abonnement) sont joignables → **anti-exfiltration**.
- **Storage uniquement**, GA dans toutes les régions, **sans surcoût** ; politiques *allow* (tout le reste est refusé).
- Ne s'appliquent **pas** au trafic **on-prem** ; ne supportent pas les comptes classiques ni la plupart des services managés déployés dans le VNet (sauf SQL MI).

### Network Security Perimeter
- Crée une **frontière logique** autour de PaaS **déployés hors des VNets** : par défaut, en mode **enforced**, tout accès public est refusé sauf trafic **intra-périmètre** et règles explicites.
- Règles **entrantes** : IP, **abonnements**, service tags ; règles **sortantes** : **FQDN**. **Logs d'accès** pour l'audit. Le trafic des private endpoints est autorisé sans règle.
- Modes : **Transition** (ex-*Learning*, par défaut, pour observer) → **Enforced**.
- **GA** dans toutes les régions publiques. Ressources GA : Storage, Key Vault, Event Hubs, Service Bus, Azure Monitor (Log Analytics, App Insights), AI Search, Microsoft Foundry. **Preview** : SQL Database, Cosmos DB, App Configuration, Azure OpenAI, Event Grid.
- Limites : pas pour un workspace Log Analytics avec Sentinel ; pas de compte de stockage sauvegardé par Azure Backup.

## DDoS Network Protection
| Fonction | **DDoS IP Protection** | **DDoS Network Protection** |
|---|---|---|
| Détection permanente, atténuation L3/L4 automatique | Oui | Oui |
| Politiques ajustées à l'application, métriques, alertes, rapports, flow logs | Oui | Oui |
| Intégration Firewall Manager, Sentinel | Oui | Oui |
| Protection des IP publiques **Basic** | Non | Oui |
| **DDoS Rapid Response** (équipe d'experts) | Non | **Oui** |
| **Cost protection** (crédit pour la montée en charge pendant une attaque) | Non | **Oui** |
| **Remise WAF** | Non | **Oui** |
| Tarification | **Par IP protégée** | **Par 100 IP protégées** (plan appliqué aux VNets) |

- **Infrastructure protection** : gratuite et automatique pour tout service Azure à IP publique, sans réglage ni télémétrie dédiée.
- Non supportés : PaaS multitenant (dont Virtual WAN, App Service Environment for Power Apps), IP d'une **NAT Gateway Standard** (StandardV2 en preview).
- Choix : **peu d'IP publiques, budget serré** → IP Protection ; **nombreuses IP, besoin d'experts et de garanties financières** → Network Protection.
- DDoS (L3/L4) **et** WAF (L7) sont complémentaires.

## Tableaux de comparaison / de décision
| Menace / exigence | Service |
|---|---|
| Filtrage L3/L4 sur sous-réseau ou NIC | **NSG** (+ ASG) |
| Pare-feu central, FQDN tous ports, web categories, threat intelligence | **Azure Firewall Standard** |
| Inspection TLS sortante, IDPS, URL complète | **Azure Firewall Premium** |
| Petit site ≤ 250 Mbit/s, coût minimal | **Azure Firewall Basic** |
| Politique commune à plusieurs firewalls | **Firewall Manager** |
| OWASP, SQLi, XSS, bots | **WAF** (Front Door Premium ou App Gateway WAF v2) |
| DDoS sur tout un VNet + Rapid Response + cost protection | **DDoS Network Protection** |
| DDoS sur quelques IP, coût réduit | **DDoS IP Protection** |
| PaaS par IP privée, depuis l'on-prem, accès public coupé | **Private endpoint** + DNS |
| Restreindre un PaaS à des sous-réseaux, gratuitement | **Service endpoint** |
| N'autoriser que certains comptes Storage depuis un sous-réseau | **Service endpoint policy** |
| Empêcher l'exfiltration entre PaaS hors VNet | **Network Security Perimeter** |
| Exposer son propre service en privé à des clients | **Private Link service** |
| Règles réseau imposées à toute l'organisation | **Virtual Network Manager** (security admin rules) |
| NVA tierce transparente devant une IP publique | **Gateway Load Balancer** |
| NVA qui échange des routes BGP | **Azure Route Server** |
| Forcer la sortie Internet par le firewall | **UDR 0.0.0.0/0** → IP privée du firewall |

## Pièges d'examen
- **NSG pour filtrer par FQDN** : impossible → Azure Firewall.
- **Firewall Standard pour l'inspection TLS / IDPS** : non → Premium (même si « minimiser les coûts »).
- **Firewall Premium pour terminer le TLS entrant** : non → Application Gateway.
- **WAF managé ou bot protection sur Front Door Standard** : non → Premium.
- **WAF pour filtrer le trafic sortant** : non → Azure Firewall.
- **Service endpoint depuis l'on-prem** : ne fonctionne pas → private endpoint.
- **NSG ou service endpoint contre l'exfiltration entre PaaS** : non → Network Security Perimeter (ou service endpoint policy pour Storage depuis un sous-réseau).
- **Route Server dans le chemin des données** : non, il n'échange que des routes.
- **DDoS IP Protection avec Rapid Response ou cost protection** : non, réservés à Network Protection.
- Croire que l'**infrastructure protection** gratuite fournit télémétrie et alertes dédiées : non, c'est le rôle des tiers payants.

## Questions flash
1. Quel SKU d'Azure Firewall pour l'inspection TLS sortante et l'IDPS ?
<details><summary>Réponse</summary>

**Premium** (jusqu'à 100 Gbit/s).
</details>

2. Débit maximal d'Azure Firewall Basic, et que fait sa threat intelligence ?
<details><summary>Réponse</summary>

**250 Mbit/s** ; threat intelligence en mode **alerte** seulement.
</details>

3. Où se termine le TLS entrant d'une application web ?
<details><summary>Réponse</summary>

Sur **Application Gateway** (ou Front Door en bordure), pas sur Azure Firewall.
</details>

4. Quels tiers Front Door offrent les règles WAF managées et la bot protection ?
<details><summary>Réponse</summary>

**Premium** uniquement (Standard = règles personnalisées).
</details>

5. Pourquoi un service endpoint ne convient-il pas à un accès depuis l'on-prem ?
<details><summary>Réponse</summary>

Il ne s'applique qu'au trafic issu des **sous-réseaux Azure** configurés et garde l'IP publique du service ; l'on-prem a besoin d'un **private endpoint** (+ DNS).
</details>

6. Quel service empêche l'exfiltration entre un Key Vault et un compte Storage hors VNet ?
<details><summary>Réponse</summary>

**Network Security Perimeter** en mode enforced.
</details>

7. Que limite une service endpoint policy ?
<details><summary>Réponse</summary>

Les **comptes Azure Storage** joignables depuis un sous-réseau via service endpoint.
</details>

8. Trois avantages de DDoS Network Protection absents d'IP Protection ?
<details><summary>Réponse</summary>

**DDoS Rapid Response**, **cost protection**, **remise WAF** (et protection des IP Basic).
</details>

9. Combien de pairs BGP pour Azure Route Server ?
<details><summary>Réponse</summary>

**16**.
</details>

10. Quel outil impose des règles réseau que les équipes ne peuvent pas surcharger dans leurs NSG ?
<details><summary>Réponse</summary>

Les **security admin rules** d'**Azure Virtual Network Manager**.
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/firewall/choose-firewall-sku — comparaison Basic / Standard / Premium, débits, TLS entrant via Application Gateway
- https://learn.microsoft.com/en-us/azure/ddos-protection/ddos-protection-sku-comparison — IP Protection vs Network Protection, limites
- https://learn.microsoft.com/en-us/azure/private-link/network-security-perimeter-concepts — NSP : GA, modes, ressources GA et preview, limites
- https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-service-endpoint-policies-overview — service endpoint policies (Storage, gratuit, pas d'on-prem)
- https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-dns-integration — DNS des private endpoints, zone group
- https://learn.microsoft.com/en-us/azure/route-server/overview — Route Server, 16 pairs BGP, limites
- https://learn.microsoft.com/en-us/azure/load-balancer/gateway-overview — Gateway Load Balancer
- https://learn.microsoft.com/en-us/azure/frontdoor/front-door-cdn-comparison — WAF par tier Front Door, Private Link, retraits
- https://learn.microsoft.com/en-us/azure/application-gateway/v1-retirement — retrait d'Application Gateway v1 le 28/04/2026
