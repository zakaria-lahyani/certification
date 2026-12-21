# Network Watcher et dépannage de la connectivité — AZ-104
> Fiche détaillée du sujet « Network Watcher » de la mind map de [04 — Réseau virtuel](../04-reseau.md). Domaine officiel : **Implement and manage virtual networking (15–20 %)** — *Configure and manage virtual networks in Azure* (Troubleshoot network connectivity) ; recoupe **Monitor and maintain Azure resources (10–15 %)** — *Use Azure Network Watcher and Connection monitor*.

## L'essentiel en 5 lignes
- Network Watcher = boîte à outils de diagnostic réseau ; chaque outil répond à **une** question : quelle règle, quelle route, quelle connectivité, quels flux.
- Activé **automatiquement** et gratuitement par région avec le premier VNet : `NetworkWatcher_<région>` dans `NetworkWatcherRG`, une instance par région et abonnement.
- **IP flow verify** : ce flux d'une VM passe-t-il, **et par quelle règle** (TCP/UDP) ; pour un VMSS ou de l'ICMP → **NSG diagnostics**.
- **Next hop** : type de next hop et route table ; **Connection troubleshoot** : test ponctuel sans agent ; **Connection monitor** : continu, hybride.
- Journalisation : **VNet flow logs** + **Traffic analytics** ; les NSG flow logs ne peuvent plus être créés, retrait le **30 septembre 2027**.

## L'instance Network Watcher
- Activé **automatiquement** quand on crée ou met à jour un VNet dans une région ; aucun coût pour l'instance elle-même (les outils comme flow logs, connection monitor, packet capture sont facturés selon l'usage).
- Portail : instance `NetworkWatcher_<region>` dans le groupe de ressources **`NetworkWatcherRG`**.
- Limites : **1 instance** par région et par abonnement ; 100 connection monitors par région et abonnement (20 test groups, 20 test configurations, 100 sources et destinations chacun) ; 10 000 sessions de packet capture par région ; **1** opération VPN troubleshoot à la fois par abonnement.
- Supprimer l'instance supprime aussi les flow logs, connection monitors et packet captures de la région.
- Opt-out permanent de l'activation automatique : `az feature register --name DisableNetworkWatcherAutocreation --namespace Microsoft.Network` (on ne revient pas en arrière simplement).
```bash
az network watcher configure -g NetworkWatcherRG -l francecentral --enabled true
az network watcher list -o table
```
```powershell
New-AzNetworkWatcher -Name NetworkWatcher_francecentral -ResourceGroupName NetworkWatcherRG -Location francecentral
```
- Rôle : **Network Contributor** couvre les outils ; un rôle custom liste des actions comme `Microsoft.Network/networkWatchers/ipFlowVerify/action`, `.../nextHop/action`, `.../packetCaptures/*` ([01 — Azure RBAC](../01-identites-gouvernance/02-azure-rbac.md)).

## Les outils et la question de chacun

| Catégorie | Outil | Question à laquelle il répond |
|---|---|---|
| Monitoring | **Topology** | Quelles ressources, et comment sont-elles reliées (vue graphique multi-abonnements) ? |
| Monitoring | **Connection monitor** | La connectivité et la latence entre points A et B restent-elles bonnes dans le temps ? |
| Diagnostic | **IP flow verify** | Ce flux est-il autorisé pour cette VM, et **par quelle règle** ? |
| Diagnostic | **NSG diagnostics** | Même chose pour VM, **VMSS**, **App Gateway**, avec IP, préfixe ou **service tag** ; ICMP possible |
| Diagnostic | **Next hop** | Où part ce paquet (type de next hop, route table) ? |
| Diagnostic | **Effective security rules** | Quelles règles NSG s'appliquent à cette NIC (sous-réseau + NIC + agrégat) ? |
| Diagnostic | **Connection troubleshoot** | Puis-je joindre cette VM / IP / FQDN:port **maintenant**, et sinon pourquoi ? |
| Diagnostic | **Packet capture** | Que contient réellement le trafic de cette VM ? |
| Diagnostic | **VPN troubleshoot** | Pourquoi ma passerelle ou ma connexion VPN est-elle en panne ? |
| Trafic | **Flow logs** (VNet) | Quels flux IP ont traversé, autorisés ou refusés ? |
| Trafic | **Traffic analytics** | Vue agrégée et analysée des flow logs (Log Analytics) |
| — | **Usage + quotas** | Consommation réseau vs limites |
- **Effective routes** (routes appliquées à une NIC) se consultent sur la NIC (*Effective routes*) ou via `az network nic show-effective-route-table`.

## IP flow verify
- Teste un flux pour la NIC d'une **VM** : sens (**Inbound / Outbound**), protocole (**TCP / UDP**), IP et port **locaux** (la VM) et **distants**.
- Évalue les **NSG** (sous-réseau et NIC) et les **security admin rules** d'AVNM.
- Résultat : **Access allowed / denied** et **nom de la règle** (avec lien vers le NSG ; pas de lien pour une règle par défaut).
- Ne gère pas l'**ICMP** ni les **VMSS** : utiliser **NSG diagnostics**.
- Prérequis : instance Network Watcher dans la région de la VM, VM démarrée, permissions.
```bash
az network watcher test-ip-flow -g rg-net --vm vm-web --direction Inbound --protocol TCP \
  --local 10.0.1.4:22 --remote 10.0.9.10:50000
# Résultat : {"access": "Deny", "ruleName": "securityRules/deny-ssh-jump"}
```
```powershell
$vm = Get-AzVM -Name vm-web -ResourceGroupName rg-net
$nw = Get-AzNetworkWatcher -Location francecentral
Test-AzNetworkWatcherIPFlow -NetworkWatcher $nw -TargetVirtualMachineId $vm.Id -Direction Inbound `
  -Protocol TCP -LocalIPAddress 10.0.1.4 -LocalPort 22 -RemoteIPAddress 10.0.9.10 -RemotePort 50000
```
- Exemple d'usage : flux B du walk-through NSG (10.0.9.10 → 10.0.1.4:22) → `Deny` par `deny-ssh-jump` sur la NIC ([04 — NSG et ASG](04-nsg-asg.md)).

### NSG diagnostics
- Cible : VM, **VMSS**, **Application Gateway** ; source/destination : IP, préfixe CIDR ou **service tag** ; protocoles TCP, UDP, **ICMP**, Any.
- Renvoie l'évaluation de chaque NSG traversé et peut **proposer d'ajouter une règle** pour autoriser le flux.
```bash
az network watcher run-configuration-diagnostic --resource $VMSS_ID \
  --direction Inbound --protocol TCP --source 10.1.1.4 --destination 10.2.1.4 --port 443
```

### Effective security rules
- Liste toutes les règles appliquées à une NIC (NSG du sous-réseau + NIC, service tags développés en préfixes) ; ne teste pas un flux.
```bash
az network nic list-effective-nsg -g rg-net -n nic-web1 -o table
az network watcher show-security-group-view -g rg-net --vm vm-web
```

## Next hop
- Entrées : VM (et NIC si plusieurs), **IP source**, **IP destination**.
- Sortie : **type de next hop** (`Internet`, `VirtualAppliance`, `VirtualNetworkGateway`, `VnetLocal`, `HyperNetGateway`, `None`, `VNetPeering`…), **IP** du next hop et **ID de la route table** (ou *System Route*).
- Cas typique : spoke1 → spoke2 sans UDR → `None` (non-transitivité du peering) ; après l'UDR → `VirtualAppliance 10.0.1.4` ([02 — Peering](02-peering.md), [03 — Routage UDR](03-routage-udr.md)).
```bash
az network watcher show-next-hop -g rg-net --vm vm-s1 --source-ip 10.1.1.4 --dest-ip 10.2.1.4 -o table
az network nic show-effective-route-table -g rg-net -n nic-s1 -o table
```
```powershell
Get-AzNetworkWatcherNextHop -NetworkWatcher $nw -TargetVirtualMachineId $vm.Id `
  -SourceIPAddress 10.1.1.4 -DestinationIPAddress 10.2.1.4
```

## Connection troubleshoot
- Test **ponctuel** de bout en bout, **sans agent** désormais (plus besoin de l'extension sur la VM source pour les cas courants).
- Sources : **VM, VMSS, Bastion, Application Gateway v2** ; destinations : **VM, FQDN, URI, IP**.
- Protocoles : TCP (port) ou ICMP ; jusqu'à 100 sondes par test.
- Détecte : CPU / mémoire élevés, **pare-feu de l'OS**, **DNS**, **routes** (UDR, `UDRLoop`), **NSG** (`VnetAccessNotAllowed`), **IP forwarding** absent (`IPForwardingNotEnabled`), socket, aucun listener.
- Résultat : **Reachable / Unreachable**, latences min/moy/max, sondes envoyées / échouées, **liste des sauts** avec les problèmes par saut. Résumé IA en preview.
```bash
az network watcher test-connectivity -g rg-net --source-resource vm-s1 \
  --dest-address 10.2.1.100 --dest-port 80 --protocol Tcp
```
- `az network watcher test-connectivity` est marqué **preview** dans la CLI.

## Connection monitor
- **Surveillance continue** (tests périodiques) : latence, perte de paquets, topologie, alertes Azure Monitor.
- Sources : VM et VMSS Azure (extension Network Watcher Agent), **machines on-prem** (agent Azure Monitor + Arc) ; destinations : VM, URL, FQDN, IP, Microsoft 365.
- Organisation : **test groups** (sources, destinations, **test configurations** : protocole TCP/HTTP/ICMP, fréquence, seuils).
- Remplace l'ancien Network Performance Monitor et l'ancien Connection monitor classic.
- Détails côté supervision (objets, états Pass/Warning/Fail, métriques et alertes) et Network insights : [03 — Insights réseau](../05-monitoring-sauvegarde/03-insights-reseau.md).

## Packet capture
- Capture le trafic d'une **VM** ou d'un **VMSS** ; exige l'extension **AzureNetworkWatcherExtension** (Network Watcher Agent).
- Destination : **fichier local** sur la VM et/ou **blob** d'un compte de stockage (accès par clé ou SAS).
- Filtres 5-tuple (protocole, IP et ports locaux / distants) ; limite de temps par défaut **18 000 s (5 h)** ; limite de taille par paquet et par session.
- Capture continue (rotation de fichiers) : 1 jour par défaut, jusqu'à 7 jours.
- Peut être déclenchée par une **alerte** (automatisation).
```bash
az vm extension set -g rg-net --vm-name vm-web --name NetworkWatcherAgentLinux --publisher Microsoft.Azure.NetworkWatcher
az network watcher packet-capture create -g rg-net --vm vm-web -n cap1 --storage-account stdiag01 --time-limit 600
az network watcher packet-capture show-status -l francecentral -n cap1
az network watcher packet-capture stop -l francecentral -n cap1
```

## VPN troubleshoot
- Diagnostique une **VPN gateway** ou une **connexion** site-à-site ; résultats (logs détaillés) écrits dans un compte de stockage.
- Une seule opération à la fois par abonnement ; durée de quelques minutes.
```bash
az network watcher troubleshooting start -g rg-net --resource vpngw-hub --resource-type vnetGateway \
  --storage-account stdiag01 --storage-path https://stdiag01.blob.core.windows.net/vpn
az network watcher troubleshooting show -g rg-net --resource vpngw-hub --resource-type vnetGateway
```

## Flow logs et Traffic analytics
### VNet flow logs (remplacent les NSG flow logs)
- Activés au niveau **VNet, sous-réseau ou NIC** (le plus précis l'emporte : NIC > sous-réseau > VNet).
- Couche 4 (IP, ports, protocole, sens, autorisé/refusé, octets/paquets), collecte toutes les minutes, format JSON.
- Avantages vs NSG flow logs : couvrent aussi les **security admin rules** AVNM, l'état de **chiffrement** du VNet, les passerelles ; pas besoin de NSG.
- Compte de stockage : **même région**, **Standard** (pas Premium), même tenant ; rétention configurable.
- 5 Go/mois gratuits, puis facturé au Go collecté.
- Non pris en charge pour certains services managés : Azure Container Instances, Container Apps, Logic Apps, Functions, App Service, DNS Private Resolver, MySQL, PostgreSQL, SQL Managed Instance, Azure NetApp Files.
- Désactiver les NSG flow logs existants avant d'activer des VNet flow logs sur la même cible (doublons).
- Fournisseur **Microsoft.Insights** enregistré.

### NSG flow logs
- **Plus de création possible** ; retrait le **30 septembre 2027** : migrer vers les VNet flow logs.

### Traffic analytics
- Analyse les flow logs dans un **Log Analytics workspace** : top talkers, flux refusés, IP malveillantes, topologie.
- Intervalle de traitement : **10 min** ou **60 min** (défaut 60).
```bash
az network watcher flow-log create -l francecentral -g rg-net -n fl-vnet-hub --vnet vnet-hub \
  --storage-account stflow01 --traffic-analytics true --workspace law-net --interval 10
az network watcher flow-log list -l francecentral -o table
```

## Tableaux de comparaison / de décision

| Question | Outil |
|---|---|
| « Quelle règle NSG bloque SSH de VM1 vers VM2 ? » | **IP flow verify** |
| Même question pour un **VMSS** ou en **ICMP** | **NSG diagnostics** |
| « Pourquoi spoke1 ne joint pas spoke2 ? » (routage) | **Next hop** + effective routes |
| « Toutes les règles NSG de cette NIC ? » | **Effective security rules** |
| « La VM joint-elle `sql.contoso.com:1433` maintenant ? » | **Connection troubleshoot** |
| Alerte si la latence vers l'on-prem dépasse 100 ms | **Connection monitor** |
| Analyser les paquets d'une application | **Packet capture** |
| Tunnel S2S en panne | **VPN troubleshoot** |
| Qui parle à qui, flux refusés sur 30 jours | **VNet flow logs + Traffic analytics** |
| Carte des ressources réseau | **Topology** |

| | Connection troubleshoot | Connection monitor |
|---|---|---|
| Mode | Ponctuel | Continu |
| Agent | Non (sans agent) | Oui (Network Watcher Agent / AMA) |
| Hybride on-prem | Non | Oui |
| Alertes | Non | Oui (Azure Monitor) |

## Pièges d'examen
- Utiliser **Next hop** pour trouver la règle NSG fautive : c'est un outil de **routage**.
- Utiliser **IP flow verify** pour de l'**ICMP** ou un **VMSS** : NSG diagnostics.
- Choisir **Connection monitor** pour un diagnostic ponctuel « avec le moins d'effort » : Connection troubleshoot ou IP flow verify.
- Choisir **Packet capture** pour identifier la règle NSG : la capture montre les paquets, pas la règle.
- Créer de nouveaux **NSG flow logs** : impossible, utiliser les VNet flow logs.
- Écrire des flow logs dans un compte **Premium** ou d'une autre région : refusé.
- Oublier l'**extension** Network Watcher Agent pour packet capture.
- Croire qu'il faut déployer Network Watcher manuellement dans chaque région : il est activé automatiquement avec le premier VNet.
- Penser qu'*Effective security rules* teste un flux : il liste les règles, sans verdict sur un flux précis.

## Questions flash
1. Quel outil renvoie Allow/Deny et le nom de la règle pour un flux d'une VM ?
<details><summary>Réponse</summary>

**IP flow verify**.
</details>

2. Quels protocoles IP flow verify accepte-t-il ?
<details><summary>Réponse</summary>

**TCP et UDP** (ICMP : NSG diagnostics).
</details>

3. Que renvoie Next hop ?
<details><summary>Réponse</summary>

Le **type de next hop**, son **IP** et l'**ID de la route table** (ou route système).
</details>

4. Différence entre Connection troubleshoot et Connection monitor ?
<details><summary>Réponse</summary>

Troubleshoot : test **ponctuel** sans agent ; Monitor : surveillance **continue** avec alertes, y compris hybride.
</details>

5. Où se trouve l'instance Network Watcher créée automatiquement ?
<details><summary>Réponse</summary>

Dans le RG **NetworkWatcherRG**, nommée `NetworkWatcher_<region>`.
</details>

6. Quelle date de retrait pour les NSG flow logs ?
<details><summary>Réponse</summary>

**30 septembre 2027** (plus de création possible).
</details>

7. Quel prérequis sur la VM pour une packet capture ?
<details><summary>Réponse</summary>

L'extension **Network Watcher Agent** (AzureNetworkWatcherExtension).
</details>

8. À quels niveaux active-t-on un VNet flow log ?
<details><summary>Réponse</summary>

**VNet, sous-réseau ou NIC**.
</details>

9. Quel outil pour diagnostiquer un tunnel VPN site-à-site en panne ?
<details><summary>Réponse</summary>

**VPN troubleshoot**.
</details>

10. Intervalles possibles de Traffic analytics ?
<details><summary>Réponse</summary>

**10 min** ou **60 min** (défaut 60).
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/network-watcher/network-watcher-overview — activation automatique, liste des outils, retrait des NSG flow logs
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits — limites Network Watcher (instance, connection monitors, packet capture, VPN troubleshoot)
- https://learn.microsoft.com/en-us/azure/network-watcher/ip-flow-verify-overview — IP flow verify, TCP/UDP, admin rules, nom de la règle
- https://learn.microsoft.com/en-us/azure/network-watcher/network-watcher-network-configuration-diagnostics-overview — NSG diagnostics (VM, VMSS, App Gateway, service tags)
- https://learn.microsoft.com/en-us/azure/network-watcher/network-watcher-next-hop-overview — next hop
- https://learn.microsoft.com/en-us/azure/network-watcher/connection-troubleshoot-overview — sans agent, sources/destinations, types de problèmes
- https://learn.microsoft.com/en-us/azure/network-watcher/connection-monitor-overview — Connection monitor
- https://learn.microsoft.com/en-us/azure/network-watcher/packet-capture-overview — extension, stockage, limites de temps
- https://learn.microsoft.com/en-us/azure/network-watcher/vnet-flow-logs-overview — VNet flow logs, niveaux, stockage, services non supportés
- https://learn.microsoft.com/en-us/azure/network-watcher/vnet-flow-logs-manage — commande `az network watcher flow-log create`
- https://learn.microsoft.com/en-us/azure/network-watcher/traffic-analytics — Traffic analytics, intervalles
- https://learn.microsoft.com/en-us/azure/network-watcher/network-watcher-create — NetworkWatcherRG, configure, opt-out
- https://learn.microsoft.com/en-us/cli/azure/network/watcher — syntaxe CLI (test-ip-flow, show-next-hop, test-connectivity preview, packet-capture, troubleshooting)
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — « Troubleshoot network connectivity » et « Use Azure Network Watcher and Connection monitor »
