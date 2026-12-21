# Azure DNS — AZ-104
> Fiche détaillée du sujet « DNS » de la mind map de [04 — Réseau virtuel](../04-reseau.md). Domaine officiel : **Implement and manage virtual networking (15–20 %)** — *Configure name resolution and load balancing* (Configure Azure DNS).

## L'essentiel en 5 lignes
- **Zone publique** Azure DNS : héberge un domaine (Azure DNS **ne vend pas** de domaines) ; la **délégation** consiste à recopier les **4 serveurs NS** de la zone chez le registrar (ou dans la zone parente pour une sous-zone).
- **Alias record** (A, AAAA, CNAME) : pointe vers une **ressource Azure** (IP publique, Traffic Manager, CDN, Front Door, autre record set) et suit ses changements ; seul moyen de viser une ressource Azure à l'**apex** (pas de CNAME à l'apex).
- **Zone privée** : résolution dans les VNets **liés** (*virtual network link*), même non appairés ; **autoregistration** des VM vers **une seule** zone par VNet, sans PTR.
- **DNS fourni par Azure** (`168.63.129.16`) : noms d'hôte des VM **du même VNet** seulement ; un DNS custom doit **transférer** vers `168.63.129.16` ; DNS de la **NIC** prioritaire sur celui du VNet ; renouveler le bail DHCP après changement.
- Hybride : **Azure DNS Private Resolver** (inbound endpoint pour l'on-prem → Azure, outbound endpoint + ruleset pour Azure → on-prem).

## Zones publiques et enregistrements
### Zone publique
- Une zone porte le nom du domaine (`contoso.com`) ; nom **unique dans un groupe de ressources** ; deux zones de même nom (dans des RG différents) reçoivent des **jeux de NS différents**.
- On n'a pas besoin de **posséder** le domaine pour créer la zone, mais elle ne répond sur Internet qu'après délégation.
- Azure DNS est **autoritaire**, pas récursif ; il n'achète pas de domaine (App Service domains ou registrar tiers).
- À la création : enregistrements **SOA** et **NS** de l'apex créés automatiquement ; on ne peut pas retirer les NS Azure (on peut en ajouter) ; le champ `host` du SOA n'est pas modifiable.
- Limites par défaut : **250 zones publiques** par abonnement, **10 000 record sets** par zone, **20 records** par record set.

### Types d'enregistrements
| Type | Usage | Remarque |
|---|---|---|
| A / AAAA | Nom → IPv4 / IPv6 | |
| CNAME | Alias vers un autre nom | **Pas à l'apex** ; **un seul** record ; pas de coexistence avec un autre type de même nom |
| MX | Serveurs de messagerie | |
| NS | Délégation | Wildcard interdit |
| SOA | Autorité de zone | Unique, créé automatiquement |
| SRV | Services (`_sip._tcp`) | |
| TXT | Texte, **SPF**, vérification de domaine | Jusqu'à 4 096 caractères par record set |
| PTR | Résolution inverse | Zones `in-addr.arpa` |
| CAA | Autorités de certification autorisées | |
| DS, TLSA | Avec **DNSSEC** | |

- **Record set** = ensemble des enregistrements de **même nom et même type** ; le **TTL** se règle au niveau du record set (1 à 2 147 483 647 s).
- **Wildcard** (`*.contoso.com`) autorisé pour tous les types sauf NS et SOA.
- Tags sur la zone, *metadata* sur les record sets ; **etags** pour éviter les écrasements concurrents.

```bash
az network dns zone create -g rg-dns -n contoso.com
az network dns zone show -g rg-dns -n contoso.com --query nameServers
az network dns record-set a add-record -g rg-dns -z contoso.com -n www -a 20.1.2.3
az network dns record-set cname set-record -g rg-dns -z contoso.com -n blog -c contoso.azurewebsites.net
az network dns record-set txt add-record -g rg-dns -z contoso.com -n "@" -v "v=spf1 include:spf.protection.outlook.com -all"
```
```powershell
New-AzDnsZone -Name contoso.com -ResourceGroupName rg-dns
New-AzDnsRecordSet -Name www -RecordType A -ZoneName contoso.com -ResourceGroupName rg-dns -Ttl 3600 `
  -DnsRecords (New-AzDnsRecordConfig -IPv4Address 20.1.2.3)
```
- Rôle intégré dédié : **DNS Zone Contributor** (gérer les zones publiques sans droits réseau plus larges) ; pour les zones privées : **Private DNS Zone Contributor** ([01 — Azure RBAC](../01-identites-gouvernance/02-azure-rbac.md)).

## Délégation quatre NS
### Domaine acheté chez un registrar tiers
1. Créer la zone publique `contoso.com` dans Azure DNS.
2. Lire les **4 serveurs NS** attribués (`ns1-0x.azure-dns.com`, `ns2-0x.azure-dns.net`, `ns3-0x.azure-dns.org`, `ns4-0x.azure-dns.info`).
3. Remplacer les NS du domaine **chez le registrar** par ces 4 serveurs.
4. Vérifier : `nslookup -type=SOA contoso.com` renvoie un SOA Azure DNS.
- Ordre impossible à inverser : on ne connaît pas les NS avant d'avoir créé la zone.

### Sous-zone (délégation enfant)
- Créer la zone `app.contoso.com`, puis dans la zone **parente** `contoso.com` ajouter un **record set NS** nommé `app` contenant les 4 NS de la zone enfant.
```bash
az network dns zone create -g rg-dns -n app.contoso.com
az network dns record-set ns add-record -g rg-dns -z contoso.com -n app -d ns1-03.azure-dns.com
nslookup -type=SOA app.contoso.com
```
- Variante : `az network dns zone create --parent-name contoso.com` crée la délégation automatiquement si la zone parente est dans Azure DNS (à vérifier).

## Alias record apex
### Principe
- Propriété d'un record set **A, AAAA ou CNAME** qui référence une **ressource Azure** au lieu d'une valeur fixe ; le record se **met à jour** si l'IP de la ressource change.
- Cibles possibles :
  - **IP publique Standard** (A / AAAA) ;
  - **Traffic Manager profile** (A / AAAA / CNAME ; la doc recommande désormais les *Traffic Manager Linked Records* pour l'apex) ;
  - **Azure CDN** endpoint (pas Akamai à l'apex) ;
  - **Azure Front Door** ;
  - **un autre record set de la même zone**.
- Résout le problème de l'**apex** : `contoso.com` ne peut pas être un CNAME, mais peut être un **alias A** vers un Traffic Manager ou un Front Door.
- Évite le **dangling DNS** : si la ressource est supprimée, le record devient **vide** au lieu de pointer vers une IP réattribuée.
- Limite : **50 alias** par ressource cible ; fournisseur `Microsoft.Network` enregistré.
```bash
PIP_ID=$(az network public-ip show -g rg-web -n pip-web --query id -o tsv)
az network dns record-set a create -g rg-dns -z contoso.com -n "@" --target-resource $PIP_ID
```

## Zones DNS privées
### Fonctionnement
- Zone (ex. `contoso.internal`) **globale** (pas liée à une région), résolue uniquement depuis les VNets **liés** par un *virtual network link*.
- Résolution entre VNets **liés**, même **non appairés** ; un VNet **appairé mais non lié** ne résout **pas** la zone.
- **Split-horizon** : une zone privée et une zone publique peuvent porter le même nom ; les VNets liés voient la privée.
- Noms interdits : `.local` non supporté.
- Reverse DNS (PTR) limité au VNet.
- Limites : 1 000 zones privées par abonnement, 25 000 record sets par zone, **1 000 liens VNet** par zone, **100 liens avec autoregistration** par zone, un VNet lié à **1 000 zones** au plus.

### Autoregistration une zone
- Sur un lien avec `--registration-enabled true`, Azure crée un enregistrement **A** pour la **NIC principale** (IP primaire) de chaque **VM** du VNet.
- **VM uniquement** (pas d'ILB, pas de private endpoint, pas d'autres ressources).
- Enregistrement **supprimé** quand la VM est **supprimée** (la doc indique aussi à l'arrêt de la VM).
- Un VNet ne peut avoir l'autoregistration que vers **une seule** zone privée ; il peut être lié **en résolution seule** à d'autres zones ; une zone peut avoir l'autoregistration depuis plusieurs VNets (100 max).
- **Pas de PTR** créé par l'autoregistration.
```bash
az network private-dns zone create -g rg-dns -n contoso.internal
az network private-dns link vnet create -g rg-dns -z contoso.internal -n lien-hub \
  --virtual-network vnet-hub --registration-enabled true
az network private-dns link vnet create -g rg-dns -z contoso.internal -n lien-spoke1 \
  --virtual-network vnet-spoke1 --registration-enabled false
az network private-dns record-set a add-record -g rg-dns -z contoso.internal -n sql01 -a 10.1.2.10
```

## Serveurs DNS du VNet et résolution fournie par Azure
| Option (VNet > *DNS servers*) | Ce qu'elle résout | À retenir |
|---|---|---|
| **Default (Azure-provided)** | Noms d'hôte des VM **du même VNet** (suffixe `internal.cloudapp.net`) + noms publics + zones privées liées | Aucune config ; portée **un seul VNet** ; pas d'enregistrements manuels ; pas de WINS/NetBIOS ; suffixe non modifiable ; IP `168.63.129.16` |
| **Custom** (IP de serveurs DNS) | Ce que résolvent tes serveurs (AD DS, forwarder…) | Au moins une IP ; le serveur custom doit **transférer** vers `168.63.129.16` pour les noms Azure et les zones privées |

- Jusqu'à **20 serveurs DNS** par VNet.
- **DNS de la NIC prioritaire** sur celui du VNet.
- Après un changement : **renouveler le bail DHCP** (`ipconfig /renew` sous Windows, redémarrage) ; ne jamais coder les serveurs DNS **dans l'OS**.
- Avec un DNS custom, le trafic DNS (port 53) vers ces serveurs n'est pas filtré par les NSG du sous-réseau et de la NIC (comportement documenté de la page *Name resolution*).
- Avec une VPN gateway point-to-site et un DNS custom, ajouter `168.63.129.16` à la liste pour la résolution des zones privées.
- `168.63.129.16` ne fonctionne que depuis Azure : l'on-prem ne peut pas l'interroger directement.
```bash
az network vnet update -g rg-net -n vnet-hub --dns-servers 10.0.0.4 10.0.0.5
az network nic update -g rg-net -n nic-vm1 --dns-servers 10.0.0.4
```

### Résoudre entre VNets et avec l'on-prem
| Scénario | Solution recommandée |
|---|---|
| VM ↔ VM dans le même VNet | DNS fourni par Azure |
| VM de VNets différents (appairés ou non) | **Zone DNS privée** liée aux deux VNets (ou Private Resolver, ou DNS custom) |
| On-prem → noms Azure (zones privées, private endpoints) | **DNS Private Resolver inbound endpoint** + forwarder conditionnel on-prem |
| Azure → noms on-prem (`corp.contoso.com`) | **DNS Private Resolver outbound endpoint** + **ruleset** lié au VNet |
| Reverse DNS des VM | PTR `vmname.internal.cloudapp.net` (DNS Azure) |

## Azure DNS Private Resolver
- Service managé (pas de VM DNS à gérer), préféré aux forwarders sur VM.
- **Inbound endpoint** : IP privée interrogeable depuis l'on-prem ou d'autres VNets, qui résout via Azure DNS (zones privées liées).
- **Outbound endpoint** + **DNS forwarding ruleset** : règles « domaine → IP de DNS cible » appliquées aux VNets liés au ruleset.
- Sous-réseaux **dédiés**, délégués à `Microsoft.Network/dnsResolvers`, de **/28 à /24** ; même région que le VNet ; un resolver par VNet.
- Limites : 15 resolvers par abonnement, 5 inbound et 5 outbound endpoints par resolver, 1 000 règles par ruleset, 500 liens VNet par ruleset, 10 000 requêtes/s par endpoint.
- Ordre de résolution dans un VNet : DNS custom du VNet → zones privées liées → règles du ruleset → résolution récursive Azure.

## Commandes à reconnaître
| Commande | Ce qu'elle fait |
|---|---|
| `az network dns zone create -n contoso.com` | Zone **publique** (lire ensuite `nameServers`) |
| `az network dns record-set a add-record -z contoso.com -n www -a 20.1.2.3` | Enregistrement A dans une zone publique |
| `az network dns record-set ns add-record -z contoso.com -n app -d ns1-…` | Délégation d'une sous-zone |
| `az network dns record-set a create -n "@" --target-resource <id>` | **Alias** à l'apex |
| `az network private-dns zone create -n contoso.internal` | Zone **privée** |
| `az network private-dns link vnet create --registration-enabled true` | Lien VNet **avec autoregistration** |
| `az network vnet update --dns-servers 10.0.0.4` | Serveurs DNS **custom** du VNet |
| `az network nic update --dns-servers 10.0.0.4` | Serveurs DNS de la **NIC** (prioritaires) |
| `nslookup -type=SOA contoso.com` | Vérifier que la délégation pointe vers Azure DNS |

## Tableaux de comparaison / de décision
| Besoin | Réponse |
|---|---|
| Héberger `contoso.com` acheté ailleurs | Zone publique + **délégation** des 4 NS chez le registrar |
| Déléguer `app.contoso.com` à une autre équipe | Zone enfant + record **NS** dans la zone parente |
| `contoso.com` (apex) vers Front Door / Traffic Manager / IP publique | **Alias record** A |
| Noms des VM de deux VNets, sans DNS à gérer | **Zone privée** liée aux deux VNets (autoregistration sur un) |
| Datacenter qui doit résoudre un private endpoint | **Private Resolver** inbound + forwarder conditionnel |
| VM Azure qui doivent résoudre `corp.local` on-prem | **Private Resolver** outbound + ruleset (ou DNS custom) |
| Enregistrer automatiquement les VM dans deux zones | Impossible : autoregistration vers **une** zone, liens de résolution pour les autres |

| | Zone publique | Zone privée |
|---|---|---|
| Visibilité | Internet | VNets liés |
| Portée | Globale | Globale |
| Délégation | NS chez le registrar | Aucune |
| Autoregistration | Non | Oui (VM, une zone par VNet) |
| Limite de zones | 250 par abonnement | 1 000 par abonnement |

## Pièges d'examen
- Créer un **CNAME à l'apex** : interdit, utiliser un **alias record**.
- Chercher à acheter un domaine dans Azure DNS : il ne vend pas de domaines.
- Inverser l'ordre de délégation : la zone d'abord, puis les NS chez le registrar.
- Activer l'autoregistration d'un VNet vers une **deuxième** zone : refusé.
- Croire que le DNS fourni par Azure résout les VM d'un **VNet appairé** : non.
- Croire qu'un VNet **appairé** résout une zone privée liée seulement au hub : il faut un lien.
- Attendre un **PTR** de l'autoregistration : non créé.
- Configurer un DNS custom sans transfert vers `168.63.129.16` : les zones privées et noms Azure ne résolvent plus.
- Modifier les serveurs DNS sans **renouveler le bail** des VM : elles gardent l'ancien DNS.
- Interroger `168.63.129.16` depuis l'on-prem : impossible, passer par un Private Resolver inbound.

## Questions flash
1. Combien de serveurs NS faut-il recopier chez le registrar ?
<details><summary>Réponse</summary>

**Quatre** (ceux attribués à la zone).
</details>

2. Comment déléguer `app.contoso.com` quand `contoso.com` est dans Azure DNS ?
<details><summary>Réponse</summary>

Créer la zone `app.contoso.com`, puis un record set **NS** `app` dans `contoso.com` avec ses 4 NS.
</details>

3. Quels types de records peuvent être des alias ?
<details><summary>Réponse</summary>

**A, AAAA, CNAME**.
</details>

4. Que devient un alias record si l'IP publique cible est supprimée ?
<details><summary>Réponse</summary>

Il devient **vide** (pas de dangling DNS).
</details>

5. Vers combien de zones privées un VNet peut-il avoir l'autoregistration ?
<details><summary>Réponse</summary>

**Une seule** (mais il peut être lié en résolution à d'autres).
</details>

6. L'autoregistration crée-t-elle des enregistrements pour un ILB ?
<details><summary>Réponse</summary>

**Non** : VM uniquement (NIC principale).
</details>

7. Quelle IP un serveur DNS custom dans Azure doit-il utiliser comme forwarder ?
<details><summary>Réponse</summary>

**168.63.129.16**.
</details>

8. DNS défini sur la NIC et sur le VNet : lequel s'applique ?
<details><summary>Réponse</summary>

Celui de la **NIC**.
</details>

9. Quel composant du Private Resolver permet à l'on-prem de résoudre une zone privée ?
<details><summary>Réponse</summary>

L'**inbound endpoint** (cible d'un forwarder conditionnel on-prem).
</details>

10. Quelle taille pour le sous-réseau d'un endpoint de Private Resolver ?
<details><summary>Réponse</summary>

De **/28 à /24**, délégué à `Microsoft.Network/dnsResolvers`.
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/dns/dns-zones-records — types, record sets, TTL, wildcard, CNAME, SOA/NS, limites
- https://learn.microsoft.com/en-us/azure/dns/dns-alias — alias records, cibles, apex, dangling DNS
- https://learn.microsoft.com/en-us/azure/dns/dns-domain-delegation — délégation, NS, autoritaire
- https://learn.microsoft.com/en-us/azure/dns/delegate-subdomain — délégation d'une sous-zone
- https://learn.microsoft.com/en-us/azure/dns/private-dns-overview — zones privées, liens, split-horizon, résolution entre VNets liés
- https://learn.microsoft.com/en-us/azure/dns/private-dns-autoregistration — autoregistration, VM seulement, une zone par VNet, pas de PTR
- https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-name-resolution-for-vms-and-role-instances — DNS Azure, DNS custom, 168.63.129.16, NIC vs VNet, renouvellement du bail
- https://learn.microsoft.com/en-us/azure/dns/dns-private-resolver-overview — inbound / outbound endpoints, rulesets, sous-réseaux /28–/24, limites, ordre de résolution
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits — limites DNS publiques et privées
- https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles — DNS Zone Contributor, Private DNS Zone Contributor
