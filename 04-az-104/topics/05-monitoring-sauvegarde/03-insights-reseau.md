# Insights (VM, stockage, réseau), Connection monitor et flow logs — AZ-104

> Fiche détaillée du sujet « Insights et réseau » de la mind map de [05 — Monitoring et sauvegarde](../05-monitoring-sauvegarde.md). Domaine officiel : **Monitor and maintain Azure resources (10–15 %)**, sous-partie *Monitor resources in Azure* : « Configure and interpret monitoring of virtual machines, storage accounts, and networks by using Azure Monitor Insights », « Use Azure Network Watcher and Connection monitor ».

## L'essentiel en 5 lignes

- **Principe :** les Insights sont des tableaux de bord prêts à l'emploi ; seul **VM insights** exige un agent (**AMA** + DCR).
- **Storage insights** et **Network insights** lisent les métriques de plateforme : aucune configuration, aucun coût supplémentaire.
- **Connection monitor** surveille **en continu** (TCP, HTTP, ICMP) latence et % d'échecs, avec alertes ; Connection troubleshoot ne teste qu'une fois.
- Sources de Connection monitor : VM Azure avec l'**extension Network Watcher Agent**, machines hors Azure via **Arc + AMA** ; résultats dans Log Analytics.
- Flux réseau : **VNet flow logs** + **Traffic analytics** ; les outils de diagnostic Network Watcher sont détaillés dans la [fiche réseau](../04-reseau/08-network-watcher.md).

## VM insights

### Activer la surveillance d'une VM

- **Métriques hôte** (CPU, disque, réseau vus par l'hyperviseur) : automatiques et gratuites, visibles dans l'onglet *Monitoring* de la VM.
- **Enable enhanced monitoring** (*Monitoring > Insights*) : installe l'**AMA**, crée une **DCR** et propose des **recommended alert rules**.
- Choix du format des métriques guest :

| Option | Description |
|---|---|
| **OpenTelemetry metrics** (recommandé pour les nouveaux déploiements) | Métriques guest dans Azure Monitor Metrics, nouvelle expérience |
| **Logs-based metrics** (classique) | Compteurs stockés dans un Log Analytics workspace (`InsightsMetrics`) |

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

- Ressources prises en charge (*onboarded resources*) : notamment Application Gateway, Load Balancer, Azure Firewall et passerelles VPN / ExpressRoute.
- Même famille de vues : **Container insights** pour les clusters AKS.

## Network Watcher : ce qu'il faut savoir côté supervision

La fiche propriétaire de Network Watcher est [Network Watcher et dépannage de la connectivité](../04-reseau/08-network-watcher.md) : instance régionale créée automatiquement (`NetworkWatcher_<région>` dans `NetworkWatcherRG`), outils de diagnostic ponctuel (IP flow verify, NSG diagnostics, Next hop, Effective security rules, Connection troubleshoot, Packet capture, VPN troubleshoot) et leurs commandes.

Ici, seul l'angle **supervision** compte :

| Besoin de supervision | Outil | Où le voir |
|---|---|---|
| Surveiller la connectivité et la latence **dans le temps**, avec alertes | **Connection monitor** (section suivante) | Network insights > Connectivity, Log Analytics |
| Savoir quels flux ont traversé un VNet, lesquels ont été refusés | **VNet flow logs** + **Traffic analytics** | Network insights > Traffic, Log Analytics |
| Lancer un diagnostic ponctuel depuis la vue de supervision | Outils Network Watcher | Network insights > Diagnostic Toolkit, puis la fiche réseau |

- Supprimer l'instance Network Watcher d'une région supprime aussi ses **connection monitors** et **flow logs** : la supervision réseau de la région disparaît avec elle.
- Les **NSG flow logs** ne peuvent plus être créés et sont retirés le **30 septembre 2027** : pour toute nouvelle supervision des flux, **VNet flow logs**.
- **Traffic analytics** traite les flow logs dans un **Log Analytics workspace** toutes les **10 ou 60 minutes** (60 par défaut) : top talkers, flux refusés, IP malveillantes.
- Rappels sur les outils, détaillés dans la fiche réseau : **IP flow verify** ne juge que les règles NSG (pas le pare-feu de l'OS invité, ni Azure Firewall ou une NVA) ; **Next hop** de type **None** = trafic abandonné ; `az network watcher configure` crée une instance à la main.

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

### Quel outil de supervision réseau ?

| Symptôme | Outil |
|---|---|
| « Alerter si la latence vers l'API dépasse 200 ms » | Connection monitor + metric alert sur `RoundTripTimeMs` |
| « Alerter si plus de 10 % des tests échouent » | Connection monitor + metric alert sur `ChecksFailedPercent` |
| « Quels flux ont traversé le VNet hier, lesquels ont été refusés ? » | VNet flow logs + Traffic analytics |
| « Vue d'ensemble de la santé des passerelles et load balancers » | Network insights |
| « Quelle règle NSG bloque, par où passe le trafic, test ponctuel » | Outils Network Watcher : [fiche réseau](../04-reseau/08-network-watcher.md) |

### Ponctuel ou continu ?

| Outil | Mode | Résultat |
|---|---|---|
| Connection troubleshoot | Ponctuel | Un test à l'instant T |
| Connection monitor | Continu | Historique, tendances, alertes |
| IP flow verify | Ponctuel | Allow/Deny + règle |
| Flow logs | Continu | Journal des flux |

## Pièges d'examen

- Storage insights et Network insights ne demandent **aucune configuration** ; VM insights demande **AMA**.
- Choisir **Connection troubleshoot** pour une surveillance continue avec alertes : c'est un test ponctuel ; il faut **Connection monitor**.
- Connection monitor exige l'**extension Network Watcher Agent** sur les VM sources ; les sources hors Azure passent par **Arc + AMA**.
- **Connection monitor (classic)** n'existe plus ; le *Log Analytics agent* n'est plus supporté comme source.
- Supprimer l'instance Network Watcher d'une région supprime ses flow logs et connection monitors.
- On ne crée plus de **NSG flow logs** : utiliser les **VNet flow logs** (analyse par Traffic analytics).
- Pièges sur IP flow verify, Next hop et l'activation automatique de Network Watcher : voir la [fiche réseau](../04-reseau/08-network-watcher.md).

## Questions flash

1. Dans quel onglet de Network insights voit-on les résultats des connection monitors ?
<details><summary>Réponse</summary>

L'onglet **Connectivity** (les flow logs et Traffic analytics sont dans l'onglet Traffic).
</details>

2. Un serveur on-premises doit être source d'un Connection monitor. Que faut-il ?
<details><summary>Réponse</summary>

L'enrôler dans **Azure Arc** puis installer l'**Azure Monitor Agent** (le Log Analytics agent n'est plus supporté).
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

6. Vous devez analyser les flux refusés d'un VNet sur 30 jours, avec top talkers. Que configurer ?
<details><summary>Réponse</summary>

Des **VNet flow logs** avec **Traffic analytics** vers un Log Analytics workspace (intervalle 10 ou 60 minutes).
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

## Points non confirmés

- Les **VM Scale Sets** ne prendraient pas encore en charge la nouvelle expérience de métriques OpenTelemetry de VM insights : limitation signalée par la page *Monitor virtual machines*, susceptible d'évoluer.

## Sources

- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences Insights et Connection monitor
- https://learn.microsoft.com/en-us/azure/azure-monitor/vm/monitor-virtual-machine — enhanced monitoring, AMA, OpenTelemetry vs logs-based metrics
- https://learn.microsoft.com/en-us/azure/azure-monitor/vm/vminsights-maps-retirement — dépréciation Map et Dependency Agent, dates
- https://learn.microsoft.com/en-us/azure/storage/common/storage-insights-overview — Storage insights, workbooks, 200 comptes, seuils de disponibilité
- https://learn.microsoft.com/en-us/azure/network-watcher/network-insights-overview — Network insights, onglets
- https://learn.microsoft.com/en-us/azure/network-watcher/network-watcher-overview — outils, activation automatique, limites
- https://learn.microsoft.com/en-us/azure/network-watcher/network-watcher-create — NetworkWatcherRG, opt-out, suppression de l'instance
- https://learn.microsoft.com/en-us/azure/network-watcher/connection-monitor-overview — Connection monitor, extension, Arc + AMA, états, métriques
- https://learn.microsoft.com/en-us/azure/network-watcher/nsg-flow-logs-overview — retrait des NSG flow logs (30 septembre 2027)
- https://learn.microsoft.com/en-us/azure/network-watcher/traffic-analytics — Traffic analytics, intervalles 10 ou 60 minutes
