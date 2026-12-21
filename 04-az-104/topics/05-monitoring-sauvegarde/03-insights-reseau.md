# Insights (VM, stockage, réseau) et Network Watcher — AZ-104

> Fiche détaillée du sujet « Insights et réseau » de la mind map de [05 — Monitoring et sauvegarde](../05-monitoring-sauvegarde.md). Domaine officiel : **Monitor and maintain Azure resources (10–15 %)**, sous-partie *Monitor resources in Azure* : « Configure and interpret monitoring of virtual machines, storage accounts, and networks by using Azure Monitor Insights », « Use Azure Network Watcher and Connection monitor ».

## L'essentiel en 5 lignes

- Les **Insights** sont des vues prêtes à l'emploi (workbooks) d'Azure Monitor : **VM insights** demande l'**Azure Monitor Agent** + une DCR ; **Storage insights** et **Network insights** fonctionnent **sans configuration** à partir des métriques de plateforme.
- **Network Watcher** est un service **régional**, **activé automatiquement** dans une région dès qu'on y crée ou modifie un VNet (instance `NetworkWatcher_<région>` dans le groupe **NetworkWatcherRG**), sans coût pour l'instance elle-même.
- Outils de diagnostic ponctuel : **IP flow verify** (quelle règle NSG autorise ou bloque), **Next hop** (quelle route), **Effective security rules**, **NSG diagnostics**, **Connection troubleshoot**, **Packet capture**, **VPN troubleshoot**.
- **Connection monitor** surveille **en continu** la connectivité (TCP, HTTP, ICMP) entre sources (VM avec extension Network Watcher, machines Arc avec AMA) et destinations (VM, URL, FQDN, IP), avec latence, % d'échecs et alertes.
- **Flow logs** : les **NSG flow logs** ne peuvent plus être créés et seront retirés le **30 septembre 2027** ; on utilise les **VNet flow logs**, éventuellement analysés par **Traffic analytics**.

## VM insights

### Activer la surveillance d'une VM

- **Métriques hôte** (CPU, disque, réseau vus par l'hyperviseur) : automatiques et gratuites, visibles dans l'onglet *Monitoring* de la VM.
- **Enable enhanced monitoring** (*Monitoring > Insights*) : installe l'**AMA**, crée une **DCR** et propose des **recommended alert rules**.
- Choix du format des métriques guest :

| Option | Description |
|---|---|
| **OpenTelemetry metrics** (recommandé pour les nouveaux déploiements) | Métriques guest dans Azure Monitor Metrics, nouvelle expérience |
| **Logs-based metrics** (classique) | Compteurs stockés dans un Log Analytics workspace (`InsightsMetrics`) |

- Les **VM Scale Sets** ne supportent pas la nouvelle expérience de métriques (à la date de la page source).
- Logs du guest collectables par DCR : Windows events, Syslog, IIS, fichiers texte et JSON, SNMP traps, journaux du pare-feu Windows.
- Diagnostic approfondi : **Performance Diagnostics** (extension qui analyse les goulets d'étranglement).

### Map et Dependency Agent : en voie de retrait

| Jalon | Date |
|---|---|
| Annonce de la dépréciation | 2 juillet 2025 |
| Plus de nouveaux OS ni de nouvelles régions | après le 30 juin 2025 |
| Onboarding via le portail bloqué | 30 septembre 2025 |
| Retrait de la fonctionnalité Map | 30 juin 2028 |

- Les tables `VMComputer`, `VMProcess`, `VMConnection`, `VMBoundPort` restent disponibles jusqu'au retrait ; la partie **performance** de VM insights n'est pas affectée.

### Activer à l'échelle

- Initiatives **Azure Policy** intégrées pour installer AMA et associer une DCR VM insights sur toutes les VM d'une portée (voir [Gouvernance](../01-identites-gouvernance/03-gouvernance.md)).
- Machines hors Azure : **Azure Arc** puis même mécanisme.

```bash
# Installer AMA sur une VM Linux puis l'associer à une DCR existante
az vm extension set -g rg-app --vm-name vm-lnx01 \
  --name AzureMonitorLinuxAgent --publisher Microsoft.Azure.Monitor \
  --enable-auto-upgrade true
az monitor data-collection rule association create --name vmi-lnx01 \
  --rule-id $DCRID --resource $(az vm show -g rg-app -n vm-lnx01 --query id -o tsv)
```

```kusto
// Mémoire disponible des VM (VM insights, logs-based metrics)
InsightsMetrics
| where Namespace == "Memory" and Name == "AvailableMB"
| summarize AvgAvailableMB = avg(Val) by Computer, bin(TimeGenerated, 15m)
```

## Storage insights

- **Aucune configuration** : s'appuie sur les métriques de plateforme collectées par défaut ; pas de coût supplémentaire.
- Accès : **Monitor > Insights > Storage Accounts** (vue multi-comptes) ou page du compte > **Insights** (vue d'un compte).
- Vue multi-comptes : jusqu'à **200 comptes** et **10 abonnements** ; 5 comptes présélectionnés ; plage par défaut **4 heures**.

| Classeur (workbook) | Ce qu'il montre |
|---|---|
| **Overview** | Transactions, disponibilité, latence E2E et serveur, capacité utilisée |
| **Capacity** | Capacité par service (blob, file, queue, table) |
| **Failures** | Erreurs par type de réponse et par API |
| **Performance** | Latence **E2E** (côté client, réseau inclus) vs latence **serveur** |
| **Availability** | Disponibilité avec seuils de couleur : avertissement sous **99 %**, critique sous **90 %** |

- Lecture : une latence E2E élevée avec une latence serveur faible pointe vers le **réseau ou le client**, pas vers le stockage.
- Les classeurs se **personnalisent** et s'enregistrent comme nouveau workbook (*Edit* puis *Save as*).
- Les **resource logs** du stockage (lectures, écritures, suppressions, avec l'appelant) demandent en revanche un **diagnostic setting** sur chaque service (blob, file, queue, table) : voir [Azure Monitor](01-azure-monitor.md) et [Compte de stockage](../02-stockage/02-compte.md).

## Network insights

- **Aucune configuration** : vue d'ensemble de la santé et des métriques des ressources réseau déployées.
- Accès : **Monitor > Insights > Networks** ou **Network Watcher**.

| Onglet | Contenu |
|---|---|
| **Topology** | Carte des VNet, sous-réseaux, NIC, NSG, passerelles, avec drill-down |
| **Network health and metrics** | État de santé (Resource Health) et métriques clés par type de ressource |
| **Connectivity** | Résultats des tests **Connection monitor** |
| **Traffic** | Flow logs et **Traffic analytics** |
| **Diagnostic Toolkit** | Accès direct aux outils Network Watcher (IP flow verify, next hop, packet capture, etc.) |

- La page source liste les types de ressources pris en charge (*onboarded resources*) : notamment Application Gateway, Load Balancer, Azure Firewall et passerelles VPN / ExpressRoute.

## Network Watcher : activé automatiquement par région

### Instance et activation

- Une instance **par région et par abonnement** (limite 1).
- Création automatique quand on crée ou met à jour un VNet dans la région : nom **`NetworkWatcher_<région>`**, groupe **`NetworkWatcherRG`**.
- Création manuelle en CLI : `az network watcher configure` (l'instance prend alors un nom de forme `<région>-watcher`).
- Désactiver l'activation automatique : enregistrer la fonctionnalité `DisableNetworkWatcherAutocreation` ; c'est **définitif** (retour arrière uniquement via le support).
- Supprimer l'instance d'une région supprime aussi ses **flow logs**, **connection monitors** et **packet captures** en cours.
- L'instance est gratuite ; les outils (tests de diagnostic, flow logs, connection monitor) ont leur propre tarification.

```bash
az network watcher configure -g NetworkWatcherRG --locations westeurope --enabled true
az network watcher list -o table
```

### Les outils

| Famille | Outil | Question à laquelle il répond |
|---|---|---|
| Monitoring | **Topology** | À quoi ressemble le réseau ? |
| Monitoring | **Connection monitor** | La connectivité est-elle stable dans le temps ? |
| Diagnostic | **IP flow verify** | Un paquet donné est-il autorisé ou refusé, et par quelle règle NSG ? |
| Diagnostic | **NSG diagnostics** | Quelles règles NSG s'appliquent à un flux (plusieurs NSG, sous-réseau + NIC) ? |
| Diagnostic | **Next hop** | Par où sort le trafic vers une IP (type de saut et route utilisée) ? |
| Diagnostic | **Effective security rules** | Règles NSG effectives agrégées sur une NIC |
| Diagnostic | **Connection troubleshoot** | Test ponctuel de bout en bout (latence, sauts, cause d'échec) |
| Diagnostic | **Packet capture** | Capture de paquets sur une VM (fichier .cap vers storage ou disque local) |
| Diagnostic | **VPN troubleshoot** | Diagnostic d'une passerelle VPN ou d'une connexion |
| Traffic | **Flow logs** | Journal des flux IP (VNet flow logs) |
| Traffic | **Traffic analytics** | Analyse des flow logs dans Log Analytics |
| Autre | **Usage + quotas** | Consommation des quotas réseau |

Limites utiles : 100 connection monitors par région et abonnement ; 10 000 sessions de packet capture par région et abonnement ; une seule opération VPN troubleshoot à la fois.

Détail réseau (NSG, UDR, flow logs côté conception) : [Network Watcher côté réseau](../04-reseau/08-network-watcher.md), [NSG et ASG](../04-reseau/04-nsg-asg.md), [Routage et UDR](../04-reseau/03-routage-udr.md).

## IP flow verify et Next hop

### IP flow verify

- Entrées : VM et NIC, **direction** (Inbound/Outbound), **protocole** (TCP/UDP), IP et port **locaux**, IP et port **distants**.
- Sortie : **Access allowed** ou **Access denied** + **nom de la règle NSG** responsable (y compris les règles par défaut comme `DenyAllInBound`).
- Teste uniquement les **NSG** (pas un pare-feu dans le guest OS, ni Azure Firewall, ni une NVA).

```bash
az network watcher test-ip-flow -g rg-app --vm vm-web01 \
  --direction Inbound --protocol TCP \
  --local 10.0.1.4:22 --remote 203.0.113.10:50000
```

### Next hop

- Entrées : VM, IP source (de la NIC), IP de destination.
- Sortie : **type de saut** (Internet, VirtualAppliance, VirtualNetworkGateway, VnetLocal, VNetPeering, None…), **IP du saut** et **route** utilisée (ID de la table de routes si c'est une **UDR**, sinon *System Route*).
- Type **None** : le trafic est abandonné (par exemple une UDR vers `None`).

```bash
az network watcher show-next-hop -g rg-app --vm vm-web01 \
  --source-ip 10.0.1.4 --dest-ip 10.20.0.5
```

### Compléments

```bash
# Règles NSG effectives et routes effectives d'une NIC
az network nic list-effective-nsg -g rg-app -n vm-web01-nic
az network nic show-effective-route-table -g rg-app -n vm-web01-nic -o table

# Test ponctuel de connectivité vers une URL
az network watcher test-connectivity -g rg-app --source-resource vm-web01 \
  --dest-address www.microsoft.com --dest-port 443

# Capture de paquets vers un compte de stockage
az network watcher packet-capture create -g rg-app --vm vm-web01 \
  -n cap-web01 --storage-account stdiag01 --time-limit 300
```

```powershell
$nw = Get-AzNetworkWatcher -Location westeurope
$vm = Get-AzVM -ResourceGroupName rg-app -Name vm-web01
Test-AzNetworkWatcherIPFlow -NetworkWatcher $nw -TargetVirtualMachineId $vm.Id `
  -Direction Inbound -Protocol TCP -LocalIPAddress 10.0.1.4 -LocalPort 22 `
  -RemoteIPAddress 203.0.113.10 -RemotePort 50000
Get-AzNetworkWatcherNextHop -NetworkWatcher $nw -TargetVirtualMachineId $vm.Id `
  -SourceIPAddress 10.0.1.4 -DestinationIPAddress 10.20.0.5
```

## Connection monitor : surveillance continue

### Prérequis

| Élément | Exigence |
|---|---|
| Source VM ou VMSS Azure | Extension **Network Watcher Agent** (`NetworkWatcherAgentWindows` / `NetworkWatcherAgentLinux`) |
| Source on-premises ou autre cloud | **Azure Arc** + **Azure Monitor Agent** (le Log Analytics agent n'est plus supporté) |
| Destination | VM, VMSS, machine Arc, **URL**, **FQDN**, **IP** (pas d'extension requise côté destination externe) |
| Stockage des résultats | Log Analytics workspace |
| Ancienne version | **Connection monitor (classic)** déprécié et plus disponible |

### Les objets

- **Connection monitor** : ressource **régionale** (`Microsoft.Network/networkWatchers/connectionMonitors`).
- **Endpoint** : source ou destination.
- **Test configuration** : protocole (**TCP**, **HTTP**, **ICMP**), port, fréquence, seuils de succès.
- **Test group** : sources + destinations + configurations.
- **Test** : chaque combinaison source × destination × configuration (3 sources × 2 destinations × 2 configurations = **12 tests**).

Limites : 20 test groups, 100 sources et destinations, 20 configurations par connection monitor.

### Lire les résultats

| État | Signification |
|---|---|
| **Pass** | Seuils respectés |
| **Warning** | Seuils automatiques dépassés (RTT > 750 ms ou plus de 10 % d'échecs) quand aucun seuil n'est fixé |
| **Fail** | Seuils dépassés |
| **Indeterminate** | Pas assez de données |
| **Not Running** | Test arrêté |

- Métriques exposées : **ChecksFailedPercent**, **RoundTripTimeMs**, **TestResult** (0 Indeterminate, 1 Pass, 2 Warning, 3 Fail) ; on peut poser des **metric alerts** dessus.
- Données mises à jour **chaque minute** ; vue Connectivity dans Network insights.

```bash
# Installer l'extension Network Watcher sur la VM source
az vm extension set -g rg-app --vm-name vm-web01 \
  --name NetworkWatcherAgentLinux --publisher Microsoft.Azure.NetworkWatcher

# Surveiller TCP 443 de la VM vers un site externe
az network watcher connection-monitor create --name cm-web-to-api \
  --location westeurope \
  --endpoint-source-name vm-web01 --endpoint-source-resource-id $VMID \
  --endpoint-dest-name api --endpoint-dest-address api.contoso.com \
  --test-config-name tcp443 --protocol Tcp --tcp-port 443
```

## Tableaux de comparaison / de décision

### Quel insight ?

| Besoin | Outil | Configuration |
|---|---|---|
| CPU, mémoire, disque du guest de 100 VM | VM insights | AMA + DCR |
| Disponibilité et latence de 50 comptes de stockage | Storage insights | Aucune |
| Vue de santé de tous les load balancers et passerelles | Network insights | Aucune |
| Qui a lu un blob | Resource logs du stockage | Diagnostic setting |

### Quel outil Network Watcher ?

| Symptôme | Outil |
|---|---|
| « RDP vers ma VM refusé, quelle règle bloque ? » | IP flow verify |
| « Plusieurs NSG (sous-réseau + NIC), lequel l'emporte ? » | NSG diagnostics / Effective security rules |
| « Le trafic vers 10.20.0.5 passe-t-il par le pare-feu ? » | Next hop |
| « La VM joint-elle ce site maintenant ? » | Connection troubleshoot |
| « Alerter si la latence vers l'API dépasse 200 ms » | Connection monitor + metric alert |
| « Analyser le contenu des paquets » | Packet capture |
| « Le tunnel site à site est tombé » | VPN troubleshoot |
| « Quels flux ont traversé le VNet hier ? » | VNet flow logs + Traffic analytics |

### Ponctuel ou continu ?

| Outil | Mode | Résultat |
|---|---|---|
| Connection troubleshoot | Ponctuel | Un test à l'instant T |
| Connection monitor | Continu | Historique, tendances, alertes |
| IP flow verify | Ponctuel | Allow/Deny + règle |
| Flow logs | Continu | Journal des flux |

## Pièges d'examen

- Storage insights et Network insights ne demandent **aucune configuration** ; VM insights demande **AMA**.
- Network Watcher est **régional** : un test sur une VM de France Central utilise l'instance de France Central.
- **IP flow verify** ne regarde que les **NSG**, pas le pare-feu du système invité.
- **Next hop** montre la route effective (UDR ou système) ; type **None** = trafic abandonné.
- Connection monitor exige l'**extension Network Watcher Agent** sur les VM sources ; les sources hors Azure passent par **Arc + AMA**.
- **Connection monitor (classic)** n'existe plus ; le *Log Analytics agent* n'est plus supporté comme source.
- Désactiver l'activation automatique de Network Watcher est **irréversible** sans le support.
- Supprimer l'instance Network Watcher d'une région supprime ses flow logs et connection monitors.
- On ne crée plus de **NSG flow logs** : utiliser les **VNet flow logs**.

## Questions flash

1. Un utilisateur ne peut plus se connecter en SSH à une VM. Quel outil indique la règle NSG qui bloque ?
<details><summary>Réponse</summary>

IP flow verify (direction Inbound, TCP, port 22 local, IP distante de l'utilisateur) : il renvoie Access denied et le nom de la règle.
</details>

2. Comment vérifier que le trafic d'une VM vers un réseau on-premises passe bien par l'appliance virtuelle ?
<details><summary>Réponse</summary>

Next hop : il doit renvoyer le type VirtualAppliance, l'IP de l'appliance et l'ID de la table de routes (UDR).
</details>

3. Que faut-il installer pour qu'une VM Azure soit source d'un Connection monitor ?
<details><summary>Réponse</summary>

L'extension Network Watcher Agent (Windows ou Linux).
</details>

4. Un connection monitor a 2 sources, 3 destinations et 2 configurations de test. Combien de tests ?
<details><summary>Réponse</summary>

2 × 3 × 2 = 12 tests.
</details>

5. Faut-il configurer quelque chose pour utiliser Storage insights ?
<details><summary>Réponse</summary>

Non : il exploite les métriques de plateforme collectées par défaut, sans coût supplémentaire.
</details>

6. Où trouve-t-on l'instance Network Watcher créée automatiquement ?
<details><summary>Réponse</summary>

Dans le groupe de ressources NetworkWatcherRG, sous le nom NetworkWatcher_<région>.
</details>

7. La latence E2E d'un compte de stockage est élevée mais la latence serveur est basse. Conclusion ?
<details><summary>Réponse</summary>

Le problème vient du client ou du réseau, pas du service de stockage.
</details>

8. Quel outil choisir pour être alerté quand la latence entre deux VM dépasse un seuil ?
<details><summary>Réponse</summary>

Connection monitor, avec une metric alert sur RoundTripTimeMs ou ChecksFailedPercent.
</details>

9. Que se passe-t-il pour la fonctionnalité Map de VM insights ?
<details><summary>Réponse</summary>

Elle est dépréciée avec le Dependency Agent : onboarding portail bloqué depuis le 30 septembre 2025, retrait le 30 juin 2028 ; la partie performance reste.
</details>

10. Vous voulez une VM insights sur toutes les VM d'un abonnement, y compris les futures. Comment ?
<details><summary>Réponse</summary>

Affecter l'initiative Azure Policy intégrée qui déploie AMA et associe la DCR VM insights (effet DeployIfNotExists, avec tâche de remédiation pour l'existant).
</details>

## Sources

- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences Insights, Network Watcher et Connection monitor
- https://learn.microsoft.com/en-us/azure/azure-monitor/vm/monitor-virtual-machine — enhanced monitoring, AMA, OpenTelemetry vs logs-based metrics
- https://learn.microsoft.com/en-us/azure/azure-monitor/vm/vminsights-maps-retirement — dépréciation Map et Dependency Agent, dates
- https://learn.microsoft.com/en-us/azure/storage/common/storage-insights-overview — Storage insights, workbooks, 200 comptes, seuils de disponibilité
- https://learn.microsoft.com/en-us/azure/network-watcher/network-insights-overview — Network insights, onglets
- https://learn.microsoft.com/en-us/azure/network-watcher/network-watcher-overview — outils, activation automatique, limites
- https://learn.microsoft.com/en-us/azure/network-watcher/network-watcher-create — NetworkWatcherRG, opt-out, suppression de l'instance
- https://learn.microsoft.com/en-us/azure/network-watcher/ip-flow-verify-overview — IP flow verify
- https://learn.microsoft.com/en-us/azure/network-watcher/next-hop-overview — Next hop, types de saut
- https://learn.microsoft.com/en-us/azure/network-watcher/connection-monitor-overview — Connection monitor, extension, Arc + AMA, états, métriques
- https://learn.microsoft.com/en-us/azure/network-watcher/nsg-flow-logs-overview — retrait des NSG flow logs (30 septembre 2027)
