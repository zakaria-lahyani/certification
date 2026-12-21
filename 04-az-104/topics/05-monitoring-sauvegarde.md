# 5. Monitoring et sauvegarde — 10–15 %
> AZ-104 · [Programme](../README.md) · [Suivi](../suivi.md)

> Guide d'étude vérifié le 20/12/2026 : compétences **au 17 avril 2026** (page mise à jour le 30/11/2026, pas de nouvelle version). Le domaine 5 compte 6 + 7 puces, détaillées ci-dessous.

## Fiches détaillées par sujet
- [Azure Monitor : métriques, logs et Log Analytics](05-monitoring-sauvegarde/01-azure-monitor.md) — métriques et agrégations, diagnostic settings, Activity log, AMA/DCR, workspace, rétention, plans de table, KQL, rôles
- [Alertes, action groups et alert processing rules](05-monitoring-sauvegarde/02-alertes.md) — metric, log search et activity log alerts, stateful/stateless, action groups, suppression et ajout d'action groups
- [Insights (VM, stockage, réseau) et Network Watcher](05-monitoring-sauvegarde/03-insights-reseau.md) — VM/Storage/Network insights, outils Network Watcher (IP flow verify, next hop…), Connection monitor
- [Coffres de sauvegarde et stratégies](05-monitoring-sauvegarde/04-coffres.md) — Recovery Services vault vs Backup vault, redondance et CRR, stratégies Standard/Enhanced, soft delete, immutabilité, MUA, rôles
- [Restauration avec Azure Backup](05-monitoring-sauvegarde/05-restauration.md) — nouvelle VM, restore disks, replace existing, File Recovery, Cross Region / Subscription / Zonal Restore, Azure Files
- [Azure Site Recovery](05-monitoring-sauvegarde/06-site-recovery.md) — réplication Azure vers Azure, politique, test failover, failover, commit, re-protect, recovery plans
- [Rapports et alertes de sauvegarde](05-monitoring-sauvegarde/07-rapports-alertes-backup.md) — Resiliency, alertes intégrées Azure Monitor, processing rules, Backup Reports via Log Analytics

## Ce qu'il faut maîtriser

### Surveiller les ressources avec Azure Monitor

**Métriques vs logs**

| | Métriques | Logs |
|---|---|---|
| Nature | Valeurs numériques horodatées, quasi temps réel (collecte à la minute) | Événements et enregistrements riches |
| Stockage | Base de séries temporelles (plateforme) | **Log Analytics workspace** (tables) |
| Rétention | Métriques de plateforme et custom : **93 jours** ; un graphique de Metrics explorer couvre **30 jours max** (on fait défiler pour le reste) | **30 jours** par défaut (**90 j** gratuits pour `AzureActivity`, `Usage`, tables App Insights) ; *analytics retention* jusqu'à **2 ans**, *total retention* (avec long-term) jusqu'à **12 ans** |
| Outil | **Metrics explorer** (agrégation, filtres et *splitting* par dimension) | **Log Analytics** (KQL) |
| Collecte | Automatique et gratuite pour les métriques de plateforme | **Diagnostic settings** (ressources) ou **Azure Monitor Agent** + DCR (VM) |

**Lire un graphique de Metrics explorer**
- *Time range* (période affichée, 24 h par défaut) ≠ *time granularity* (intervalle d'agrégation, **1 min** minimum, choisie automatiquement sinon) : 24 h en granularité 30 min = 48 points.
- 5 agrégations : **Sum** (total sur l'intervalle), **Count** (**nombre de mesures**, pas leur valeur), **Average** (= Sum / Count, recalculée à chaque granularité), **Min**, **Max**. Le portail présélectionne l'agrégation par défaut de la métrique et masque celles qui n'ont pas de sens.
- Une granularité plus grande **lisse** les pics (Min/Max les révèlent encore, Average/Sum les masquent) : dans une alerte, une fenêtre plus large réduit les fausses alertes.
- Une donnée manquante = **NULL** (pointillés sur un graphique en courbes), pas zéro : l'Average est alors calculé sur moins de points.
- **Filtrer** (garder certaines valeurs d'une dimension) et **scinder** (*apply splitting* : une courbe par valeur, ex. par VM ou par API) ; plusieurs ressources du même type et de la même région sur un graphique.

**Sources de logs**
- **Activity log** : opérations du **plan de contrôle** (création, modification, suppression ; pas les lectures), conservé **90 jours** gratuitement. Pour aller au-delà ou le requêter en KQL : diagnostic setting **au niveau abonnement** → table `AzureActivity` (pas de frais d'ingestion). C'est le seul endroit où l'on trouve le **créateur** d'une ressource.
- **Resource logs** : plan de données (lectures de blobs, accès aux secrets Key Vault…) → **jamais collectés sans diagnostic setting**.
- **Logs invités de VM** (perfs OS, Event Log, Syslog, fichiers texte, IIS) → **Azure Monitor Agent (AMA)** + **Data Collection Rule (DCR)** qui dit *quoi* collecter, *comment* transformer, *où* envoyer. L'agent Log Analytics (MMA/OMS) est **retiré depuis août 2024**.

**Diagnostic settings**
- Par ressource : catégories de logs (ou *category groups* `allLogs` / `audit`) + `AllMetrics` → destinations **Log Analytics workspace**, **Storage account** (archivage), **Event Hubs** (SIEM tiers), **partner solutions**.
- **5 diagnostic settings max** par ressource ; **une destination de chaque type** par setting (2 workspaces = 2 settings).
- Storage account et Event Hubs de destination : **même région** que la ressource surveillée (pas de compte Premium). Le workspace peut être ailleurs (autre région, autre abonnement si RBAC).
- Mode de collecte vers Log Analytics : **resource-specific** (une table par catégorie, ex. `StorageBlobLogs`, recommandé) vs **Azure diagnostics** (tout dans `AzureDiagnostics`, legacy).
- Les métriques exportées par diagnostic setting perdent leurs **dimensions** (aplaties).

**Plans de table du workspace Log Analytics** (par table, pour maîtriser les coûts)

| | **Analytics** (défaut) | **Basic** | **Auxiliary** |
|---|---|---|---|
| Pour | Supervision continue, alertes, Insights | Dépannage ponctuel | Logs verbeux, audit, conformité |
| Coût d'ingestion | Standard | Réduit | Minimal |
| Requêtes | KQL complet, incluses | KQL complet, **facturées** à la requête | KQL complet, lentes, facturées |
| Alertes | Toutes | **Simple log alerts** seulement | **Non** |
| Insights | Oui | Non | Non |
| Rétention | 30 j (jusqu'à 2 ans en analytics), 12 ans au total | 12 ans au total | 12 ans au total |

- Rôles : **Monitoring Reader** = tout voir (métriques, alertes, diagnostic settings, requêtes sur le workspace et l'activity log) sans rien modifier ; **Monitoring Contributor** = + créer alertes, diagnostic settings, recherches enregistrées, lister les clés du workspace. Un diagnostic setting vers Storage/Event Hubs exige en plus **ListKeys** sur la destination. Aucun des deux ne lit les logs stockés dans un compte de stockage ou un event hub.

**Alertes**

| Brique | Rôle |
|---|---|
| **Alert rule** | Portée + **condition** (signal) + action groups (**5 max** par règle) + sévérité **Sev0 (critique) à Sev4 (verbose)** |
| **Action group** | *Qui prévenir* : e-mail (adresse à valider par code OTP), SMS, push Azure app, voix, e-mail à un **rôle ARM** (Owner, Contributor, Reader, Monitoring Contributor/Reader) ; *quoi lancer* : Automation runbook, Azure Function, Logic App, webhook, secure webhook, ITSM, Event Hub. Réutilisable entre règles |
| **Alert processing rule** (ex-*action rule*) | Agit sur les alertes **déjà déclenchées** : **Suppression** (retire tous les action groups ; l'alerte reste visible) ou **Apply action groups** (en ajoute). Portée = ressources, RG ou abonnement **du même abonnement** ; filtres (sévérité, type de ressource, nom de règle…) ; planning *always*, *one-time* ou *recurring* |

| Type d'alerte | Signal | État |
|---|---|---|
| **Metric** | Métriques (plateforme, custom), seuil statique ou **dynamique** (ML), multi-ressources d'un même type et d'une même région | **Stateful** par défaut (résolue après 3 vérifications OK) |
| **Log search** | Requête KQL à fréquence fixe (nombre de lignes ou valeur calculée), seuil dynamique possible | Stateful ou stateless (au choix) |
| **Simple log search** | Évalue chaque ligne individuellement | — |
| **Activity log** | Événement du plan de contrôle, **Service Health**, **Resource Health** | **Stateless** (reste *Fired*) |
| **Smart detection** | Anomalies App Insights (taux d'échec) | Automatique |
| **Prometheus** | PromQL sur Azure Monitor workspace | — |

- Les instances d'alerte sont conservées **30 jours** ; *User response* = New / Acknowledged / Closed.
- Les alert processing rules n'affectent **pas** les alertes **Service Health**. Effet sous **30 min** après création.

**Insights** (classeurs et vues prêts à l'emploi)
- **VM monitoring / VM insights** : perfs invitées via AMA + DCR (portail : « enhanced monitoring », métriques OpenTelemetry recommandées ou métriques basées sur les logs, l'expérience classique). La fonction **Map** et le **Dependency agent** sont dépréciés (plus d'onboarding portail depuis le 30/09/2025, retrait le **30/06/2028**).
- **Storage insights** (capacité, transactions, latence, disponibilité de plusieurs comptes), **Network insights** (santé et métriques des ressources réseau, topologie), **Container insights** (AKS).

**Network Watcher et Connection Monitor**
- Service **régional** : **activé automatiquement** dans la région quand on crée ou modifie un VNet (instance `NetworkWatcher_<region>` dans `NetworkWatcherRG`, sans coût). Opt-out possible en CLI/PowerShell, **définitif** (retour = support). **1 instance par région et par abonnement**.
- **Monitoring** : Topology, Connection monitor. **Diagnostic** (7 outils) : **IP flow verify** (quelle règle NSG autorise/bloque un paquet), **NSG diagnostics**, **Next hop** (routage, UDR), **Effective security rules**, **Connection troubleshoot** (test ponctuel), **Packet capture**, **VPN troubleshoot**. **Trafic** : flow logs, Traffic Analytics.
- **NSG flow logs** : plus de nouvelles créations, retrait le **30 septembre 2027** → **VNet flow logs**.
- **Connection Monitor** : surveillance **continue** (TCP, HTTP, ICMP). *Test group* = sources + destinations + *test configurations* ; chaque combinaison = un *test* (% checks failed, round-trip time). Sources Azure = VM/VMSS avec **extension Network Watcher** ; on-prem = **Azure Arc + AMA**. Données dans Log Analytics, alertes métriques (`ChecksFailedPercent`, `RoundTripTimeMs`). Connection monitor **(classic)** n'existe plus.

### Sauvegarde et reprise

**Recovery Services vault vs Backup vault**

| Recovery Services vault (RSV) | Backup vault |
|---|---|
| **Azure VMs** | **Azure Disks** (disques managés) |
| SQL Server dans une VM Azure | **Azure Blobs** (operational + vaulted) |
| SAP HANA (et SAP ASE) dans une VM Azure | **Azure Database for PostgreSQL** (flexible server) |
| **Azure Files** | **AKS** |
| Agent **MARS** (fichiers, dossiers, system state) | Azure Data Lake Storage, MySQL flexible (preview), Cosmos DB (preview) |
| **MABS / DPM** | |
| **Azure Site Recovery** | |

**Règles du coffre**
- Sauvegarde de VM : coffre dans la **même région** que la VM. **Site Recovery** : coffre dans **n'importe quelle région sauf la région source** (en pratique la région cible).
- Redondance : **GRS par défaut**, LRS ou ZRS ; **verrouillée dès la première sauvegarde configurée** (passer de GRS à LRS ensuite = procédure lourde : arrêter la protection, nouveau coffre).
- **Cross Region Restore (CRR)** : coffre GRS + option CRR → restauration dans la **région pairée** à tout moment, sans attendre que Microsoft déclare une panne. Sans CRR, le secondaire n'est accessible qu'après déclaration de sinistre.
- **Soft delete** : **activé d'office et non désactivable** (régions publiques, RSV et Backup vault), **14 jours** gratuits, extensible de 14 à **180 jours** (payant au-delà de 14). S'applique aussi aux **coffres** : supprimer un coffre qui ne contient plus que des éléments soft-deleted le met lui-même en soft delete.
- **Immutable vault** (empêche de réduire la rétention ou de supprimer des points ; état verrouillé irréversible), **Multi-user authorization** (Resource Guard), CMK.
- Supprimer un RSV : arrêter les sauvegardes et soft-delete les éléments, retirer serveurs et comptes de stockage associés, **désactiver la réplication ASR**, supprimer les private endpoints.

**Politiques de sauvegarde des VM**

| | Standard | Enhanced |
|---|---|---|
| Fréquence | **1 fois par jour** (ou hebdo) | Toutes les **4, 6, 8, 12 ou 24 h** (*Hourly*), ou quotidienne/hebdo |
| Snapshots *instant restore* | **1–5 jours** (défaut 2 ; fixé à 5 en hebdo) | **1–30 jours** (défaut 7 ; max réduit si fréquence élevée) |
| Trusted Launch, Premium SSD v2, Ultra Disk | Ultra / Premium SSD v2 : **non** ; Trusted Launch : via CLI/PS/API récents seulement | **Oui** (+ snapshots ZRS, crash-consistent multi-disques) |
| Retour arrière | Migration Standard → Enhanced possible (preview) | **Impossible** de repasser en Standard |

- Rétention : quotidienne, hebdomadaire, mensuelle, annuelle (défaut Enhanced : 180 j / 12 sem / 60 mois / 10 ans). *DefaultPolicy* : 1 sauvegarde/jour, 30 jours.
- **Backup now** (à la demande) : point avec sa propre date d'expiration (`--retain-until`).
- Un point « Snapshot » est restaurable avant même la fin du transfert vers le coffre (« Snapshot and vault » ensuite).

**Restaurer une VM**

| Option | Quand / contraintes |
|---|---|
| **Create new VM** | VM basique rapidement, **même région** que la source |
| **Restore disks** | Récupérer les disques managés + **template ARM** pour personnaliser (taille, réseau, extensions) ou attacher à une VM |
| **Replace existing** | Remplace les disques de la VM **qui doit encore exister** ; snapshot préalable conservé ; pas pour VM généralisée ou non managée |
| **Cross Region Restore** | Région pairée, depuis le **tier vault** uniquement, *Create VM* ou *Restore disks* (pas Replace) ; compte de **staging dans la région secondaire** ; RPO secondaire jusqu'à **36 h** |
| **Cross Subscription / Cross Zonal Restore** | Autre abonnement du même tenant / autre zone (coffre ZRS ou CRR) |
| **File Recovery** | Quelques fichiers : script qui monte le point de restauration comme lecteurs (iSCSI) |

**Sauvegarder Azure Files** (Recovery Services vault de la **même région**, compte de stockage enregistré dans le coffre)

| | Snapshot tier | Vault-Standard tier (vaulted) |
|---|---|---|
| Où sont les données | **Snapshots du partage**, dans le compte de stockage (seul l'URL est dans le coffre) | Snapshot + transfert incrémental **dans le coffre** (hors compte) |
| Protège contre la perte du compte/ransomware | Non | **Oui** (+ Cross Region Restore) |
| Fréquence | Quotidienne ou plusieurs fois par jour : **24 snapshots planifiés/jour** max | Seul le dernier snapshot du jour part au coffre |
| Rétention | **200 points** max par partage (quotidien 200 j, annuel 10 ans) | Jusqu'à 99 ans ; snapshots 30 j max |
| Restauration | Partage complet **ou fichiers/dossiers** (99 max par restore), emplacement d'origine ou autre | Partage complet seulement, emplacement d'origine ou autre |

- Azure Backup active le **soft delete des partages** (14 j) et pose un **lease** sur ses snapshots (suppression protégée). *Allow storage account key access* doit rester **activé** sur le compte source.

**Agent MARS (fichiers, dossiers, system state ; Windows uniquement)**
1. RSV → *Backup* → *Where is your workload running?* = **On-premises** (même pour une VM Azure) → *Files and folders* (et/ou *System State*).
2. Télécharger l'**agent** et les **vault credentials** ; installer (admin local, dossier cache ≥ 5 % des données).
3. *Register Server Wizard* : fichier de credentials + **passphrase** de chiffrement (à conserver : Microsoft ne peut pas la récupérer ; Key Vault recommandé).
4. Planifier la sauvegarde dans la console MARS ; sortie HTTPS 443 (service tags `AzureBackup`, `Storage`, `AzureActiveDirectory`).

**Rôles Azure Backup**

| Rôle | Peut | Ne peut pas |
|---|---|---|
| **Backup Contributor** | Tout gérer : créer le coffre, politiques, stop backup (avec suppression) | Supprimer le coffre, donner des accès |
| **Backup Operator** | Activer la sauvegarde, backup à la demande, restaurer, enregistrer un serveur | Opérations destructrices (stop + delete data, désenregistrer), gérer les **politiques** |
| **Backup Reader** | Voir les opérations de sauvegarde | Rien modifier |

- Activer la sauvegarde d'une VM = **Backup Operator** (sur le coffre) + **Virtual Machine Contributor** (sur la VM). Restaurer une VM = Backup Operator + **Contributor** sur le RG cible (+ Storage Account Contributor sur le compte de staging).

**Azure Site Recovery (ASR) : VM Azure vers une région secondaire**
1. **Recovery Services vault** hors région source → *Enable Site Recovery* → *Enable replication* (région source, VM, cible).
2. ASR crée les ressources cibles (RG, VNet, sous-réseau suffixés `asr`, disques `-ASRReplica`), installe l'**extension Mobility** et utilise un **compte de stockage de cache dans la région source**.
3. **Replication policy** : rétention des points de récupération (défaut **1 jour**) ; snapshots **app-consistent** (défaut **désactivés**) ; points **crash-consistent toutes les 5 min** (non modifiable). *Replication group* = cohérence multi-VM.
4. **Test failover** vers un **VNet isolé** (réplication intacte) → vérifier → **Cleanup test failover**.
5. **Failover** (point : *Latest* = RPO min, *Latest processed* = RTO min, *Latest app-consistent*, *Custom* (une VM, hors recovery plan)) → option arrêter la VM source → vérifier (*Change recovery point* possible) → **Commit** (supprime les points de récupération, irréversible).
6. **Re-protect** (réplication secondaire → primaire) → **Failover** vers la région d'origine (*failback*) → Commit → **Re-protect** à nouveau.
- **Recovery plan** : ordonne le basculement de plusieurs VM en **groupes**, avec **scripts** (Automation) et **actions manuelles**.

**Rapports et alertes de sauvegarde**
- Hub : **Backup center → Azure Business Continuity Center → « Resiliency »** (nom actuel dans le portail ; mêmes fonctions : éléments protégés/protégeables, jobs, alertes, rapports, gouvernance par Azure Policy).
- **Backup reports** : diagnostic settings des coffres (RSV et Backup vault) → **Log Analytics workspace** (mode resource-specific, tables `AddonAzureBackup*` ; policy intégrée pour le faire à l'échelle) → classeurs *Backup Reports* (Summary, Backup Items, Usage, Jobs, Policies, Optimize, Policy adherence). Données visibles après ~24 h, jour en cours exclu.
- **Alertes intégrées Azure Monitor** : *Security* (Sev0 : suppression de données, MUA désactivé… toujours actives) et *Job failure* (Sev1 : échec de backup/restore, actives par défaut, désactivables). Ces alertes n'ont pas de règle : les notifications passent par **alert processing rule + action group**. Alertes métriques possibles (*Backup Health Events*, *Restore Health Events*). Les **alertes classiques** de sauvegarde sont **dépréciées depuis le 31 mars 2026**.

### KQL pour un data engineer (SQL → KQL)

| SQL | KQL |
|---|---|
| `SELECT * FROM T WHERE ...` | `T \| where ...` |
| `SELECT a, b` | `project a, b` (`project-away` pour retirer) |
| `SELECT *, x*2 AS y` | `extend y = x * 2` |
| `GROUP BY a` + `COUNT(*)`, `AVG(x)` | `summarize count(), avg(x) by a` |
| `COUNT(DISTINCT a)` | `dcount(a)` |
| `DATE_TRUNC('minute', t)` par 5 min | `bin(TimeGenerated, 5m)` |
| `WHERE t > NOW() - INTERVAL '1 hour'` | `where TimeGenerated > ago(1h)` |
| `ORDER BY x DESC LIMIT 10` | `top 10 by x desc` (ou `order by` + `take`) |
| `LIMIT 10` | `take 10` (échantillon non trié) |
| `JOIN ... ON` | `join kind=inner (T2) on Key` |
| `UNION ALL` | `union T1, T2` |
| `LIKE '%x%'` / `=` insensible à la casse | `contains "x"` / `=~` |
| `HAVING` | un second `where` après `summarize` |
| graphique | `render timechart` / `barchart` / `piechart` |

**8 requêtes admin typiques**
```kusto
// 1. VM qui ne répondent plus (agent AMA)
Heartbeat
| summarize LastSeen = max(TimeGenerated) by Computer
| where LastSeen < ago(15m)

// 2. CPU moyen > 80 % par tranche de 5 min
Perf
| where TimeGenerated > ago(1h)
| where ObjectName == "Processor" and CounterName == "% Processor Time"
| summarize AvgCPU = avg(CounterValue) by Computer, bin(TimeGenerated, 5m)
| where AvgCPU > 80
| render timechart

// 3. Qui a supprimé quoi (activity log exporté)
AzureActivity
| where OperationNameValue endswith "/DELETE" and ActivityStatusValue =~ "Success"
| project TimeGenerated, Caller, ResourceGroup, _ResourceId, OperationNameValue
| order by TimeGenerated desc

// 4. Refus 403 sur un compte de stockage (diagnostic setting blob, mode resource-specific)
StorageBlobLogs
| where TimeGenerated > ago(1d) and StatusCode == 403
| summarize Requests = count() by CallerIpAddress, OperationName, AuthenticationType

// 5. Échecs de connexion Entra (diagnostic setting Entra ID → workspace)
SigninLogs
| where ResultType != "0"
| summarize Failures = count() by UserPrincipalName, ResultDescription
| top 10 by Failures desc

// 6. Erreurs Windows les plus fréquentes
Event
| where EventLevelName == "Error" and TimeGenerated > ago(24h)
| summarize count() by Computer, Source
| top 10 by count_ desc

// 7. Jobs de sauvegarde en échec (vault → workspace, resource-specific)
AddonAzureBackupJobs
| where JobOperation == "Backup" and JobStatus == "Failed"
| project TimeGenerated, BackupItemUniqueId, JobFailureCode

// 8. Volume ingéré par table (coûts Log Analytics)
Usage
| where TimeGenerated > ago(30d) and IsBillable == true
| summarize GB = sum(Quantity) / 1024 by DataType
| order by GB desc
```
Tables à connaître : `Heartbeat`, `Perf`, `InsightsMetrics`, `Event` (Windows), `Syslog` (Linux), `AzureActivity`, `AzureDiagnostics`, `AzureMetrics`, `StorageBlobLogs`, `SigninLogs`, `Usage`.

### Tableaux de décision

**Quel type d'alerte ?**

| Besoin | Réponse |
|---|---|
| CPU > 80 %, disque plein, transactions de stockage | **Metric alert** (seuil statique ou dynamique) |
| Erreur dans un log, condition sur plusieurs tables, absence de logs custom | **Log search alert** (KQL) |
| Quelqu'un supprime une VM, attribue un rôle, modifie un NSG | **Activity log alert** (Administrative) |
| Incident Azure dans ma région / maintenance planifiée | **Service Health alert** (action group en région *Global*) |
| Ma VM est devenue indisponible côté plateforme | **Resource Health alert** |
| Taux d'échec anormal d'une app web | **Smart detection** (App Insights) |
| Pas de notifications pendant la maintenance | **Alert processing rule** (Suppression) |
| Prévenir l'astreinte pour toutes les Sev0 de l'abonnement | **Alert processing rule** (Apply action groups, filtre sévérité) |

**Quelle destination pour les diagnostic logs ?**

| Besoin | Destination |
|---|---|
| Requêter en KQL, corréler, alerter, classeurs | **Log Analytics workspace** |
| Archivage longue durée au moindre coût, audit, immuabilité | **Storage account** (même région) |
| Streaming vers un SIEM tiers (Splunk…) ou un pipeline | **Event Hubs** (même région) |
| Outil d'observabilité partenaire intégré (Datadog, Elastic…) | **Partner solution** |

**Backup vs Site Recovery**

| | Azure Backup | Azure Site Recovery |
|---|---|---|
| Question | « Revenir **en arrière** » (suppression, corruption, ransomware) | « Continuer **ailleurs** » (panne régionale) |
| RPO / RTO | Heures (1/jour, 4 h en Enhanced) / restauration en minutes-heures | Minutes (crash-consistent toutes les 5 min) / basculement en minutes |
| Historique | Jours à années | 1 jour par défaut (jusqu'à 15 j) |
| Coffre | RSV ou Backup vault, même région que la source | RSV hors région source |

**Quelle option de restauration ?**

| Scénario | Option |
|---|---|
| Un utilisateur a supprimé deux fichiers | **File Recovery** |
| VM corrompue, garder la même VM (IP, extensions) | **Replace existing** |
| VM supprimée, la recréer vite | **Create new VM** |
| Recréer avec une autre taille ou un autre réseau, ou attacher un disque | **Restore disks** (+ template) |
| Région primaire indisponible ou exercice d'audit | **Cross Region Restore** (GRS + CRR) |

### Commandes à reconnaître
```bash
# Diagnostic setting (ressource) vers un workspace, tables resource-specific
az monitor diagnostic-settings create --name to-law --resource <resource-id> \
  --workspace <workspace-id> --logs '[{"categoryGroup":"allLogs","enabled":true}]' \
  --metrics '[{"category":"AllMetrics","enabled":true}]' --export-to-resource-specific true
# Activity log : setting au niveau abonnement
az monitor diagnostic-settings subscription create ...

# Action group avec e-mail
az monitor action-group create -g rg -n ag-ops --short-name ops --action email alice alice@contoso.com
# Alerte métrique CPU
az monitor metrics alert create -n cpu80 -g rg --scopes <vm-id> \
  --condition "avg Percentage CPU > 80" --window-size 5m --evaluation-frequency 1m \
  --severity 2 --action ag-ops
# Alert processing rule de suppression récurrente (extension alertsmanagement)
az monitor alert-processing-rule create -n maint -g rg --rule-type RemoveAllActionGroups \
  --scopes <rg-id> --schedule-recurrence-type Weekly --schedule-recurrence Saturday \
  --schedule-recurrence-start-time "22:00:00" --schedule-recurrence-end-time "23:59:00"

# Network Watcher
az network watcher configure -g NetworkWatcherRG -l westeurope --enabled true
az network watcher test-ip-flow -g rg --vm vm1 --direction Inbound --protocol TCP \
  --local 10.0.0.4:22 --remote 203.0.113.10:5000
az network watcher show-next-hop -g rg --vm vm1 --source-ip 10.0.0.4 --dest-ip 10.1.0.4
az network watcher test-connectivity -g rg --source-resource vm1 --dest-address www.bing.com --dest-port 443

# Sauvegarde de VM
az backup vault create -g rg -n rsv-prod -l westeurope
az backup vault backup-properties set -g rg -n rsv-prod --backup-storage-redundancy LocallyRedundant
az backup protection enable-for-vm -g rg --vault-name rsv-prod --vm vm1 --policy-name DefaultPolicy
az backup protection backup-now -g rg --vault-name rsv-prod --container-name vm1 --item-name vm1 \
  --backup-management-type AzureIaasVM --retain-until 30-12-2026
az backup restore restore-disks -g rg --vault-name rsv-prod --container-name vm1 --item-name vm1 \
  --rp-name <rp> --storage-account <staging-sa> --target-resource-group rg-restore
# Ajouter --use-secondary-region pour Cross Region Restore
```

## Mind map
```mermaid
mindmap
  root((Monitor et Backup))
    Azure Monitor
      Métriques 93 jours
      Diagnostic settings
        Log Analytics Storage Event Hubs
      Activity log 90 jours
      AMA et DCR
      KQL Log Analytics
    Alertes
      Metric stateful
      Log search KQL
      Activity log stateless
      Action group qui et quoi
      Processing rule supprimer ajouter
    Insights et réseau
      VM Storage Network insights
      Network Watcher auto par région
      IP flow et next hop
      Connection Monitor continu
    Coffres
      Recovery Services
        VM SQL HANA Files MARS
        Site Recovery
      Backup vault
        Disks Blobs PostgreSQL AKS
      Soft delete 14 à 180 jours
    Restauration
      Nouvelle VM ou disques
      Replace existing
      File Recovery script
      Cross Region Restore GRS
    Site Recovery
      Test failover VNet isolé
      Failover Commit Reprotect
      Recovery plan ordonné
    Rapports et alertes backup
      Resiliency ex BCC
      Alertes Azure Monitor
```

## Cheat codes
- **« 93 / 90 / 30 »** → métriques 93 j, activity log 90 j, Log Analytics 30 j par défaut (les alertes déclenchées sont aussi gardées 30 j).
- **« 2 ans chaud, 12 ans total »** → analytics retention max 2 ans, total retention max 12 ans.
- **« Pas de diagnostic setting, pas de resource log »** → jamais collectés d'office.
- **« 5 settings, 1 destination de chaque, même région pour Storage et Event Hubs »**.
- **« Rule = QUAND, Action group = QUI et QUOI, Processing rule = SAUF / EN PLUS »**.
- **« Metric = stateful, Activity log = stateless »**.
- **« Supprimé par qui ? Activity log »** → alerte activity log ou `AzureActivity`.
- **« IP flow = NSG, Next hop = route, Connection troubleshoot = maintenant, Connection Monitor = toujours »**.
- **« Les historiques dans Recovery Services, les nouveaux dans Backup vault »** → VM, SQL, HANA, Files, MARS, DPM/MABS, ASR = RSV ; Disks, Blobs, PostgreSQL, AKS = Backup vault.
- **« Backup = même région ; ASR = coffre hors région source »**.
- **« GRS se choisit avant la première sauvegarde »** ; **« CRR = GRS + case cochée, staging dans le secondaire »**.
- **« Soft delete 14 j gratuit, jusqu'à 180, impossible à couper »**.
- **« Enhanced = 4 h, 30 jours de snapshots, Trusted Launch, sans retour »**.
- **« Test failover → Cleanup ; Failover → Commit → Re-protect → Failback → Re-protect »**.
- **« Latest = RPO, Latest processed = RTO »**.
- **« Backup center → BCC → Resiliency »** ; alertes classiques de sauvegarde = mortes.
- **« Count compte, Sum additionne »** → Count = nombre de mesures, jamais la valeur.
- **« Operator restaure, Contributor décide »** → Backup Operator sans politiques ni suppression.

## Pièges d'examen
- Mettre des **Azure Blobs**, des **disques managés** ou **PostgreSQL flexible** dans un Recovery Services vault : ce sont des charges du **Backup vault**. À l'inverse, **Azure Files** va dans un **RSV**.
- Créer le coffre ASR dans la **région source** : interdit.
- Vouloir passer un coffre de GRS à LRS après avoir protégé des VM : bloqué.
- Croire que CRR permet *Replace existing* ou restaure depuis un snapshot : seulement le tier vault, *Create VM* ou *Restore disks*.
- Chercher des logs de lecture de blobs sans **diagnostic setting** : ils n'existent pas.
- Envoyer les logs d'une ressource en West Europe vers un **Storage account** en North Europe : la destination doit être dans la même région.
- Utiliser une **alert processing rule** pour définir une condition : elle n'agit qu'après déclenchement. Une alerte supprimée reste **visible** dans le portail.
- Attendre qu'une **activity log alert** passe en *Resolved* : elle est stateless, on la ferme à la main.
- Penser qu'un action group se « branche » sur les alertes intégrées de sauvegarde : il faut une **alert processing rule** (Apply action groups).
- Récupérer **un seul fichier** en restaurant toute la VM : utiliser **File Recovery**.
- Choisir *Replace existing* pour une VM **supprimée** : impossible, prendre *Create new VM* ou *Restore disks*.
- Proposer les **NSG flow logs** pour un nouveau déploiement : création bloquée, utiliser les **VNet flow logs**.
- Confondre **Connection Monitor** (continu) et **Connection troubleshoot** (ponctuel) ; oublier l'extension Network Watcher sur la VM source.
- Croire qu'il faut « installer » Network Watcher : il s'active seul à la création du VNet (sauf opt-out).
- Proposer l'agent **Log Analytics (MMA)**, la **Map de VM insights** ou **Connection monitor (classic)** dans une nouvelle architecture : retirés ou dépréciés.
- Après un failover ASR, oublier le **Commit** puis le **Re-protect** avant de pouvoir faire le failback.
- Vouloir supprimer un coffre tout de suite après « Stop backup + delete data » : les éléments passent en **soft delete** (14 j minimum).
- Lire l'agrégation **Count** comme une valeur (octets, %) : c'est le **nombre de mesures** ; prendre Sum, Average ou Max.
- Mettre une table en plan **Auxiliary** puis vouloir une alerte dessus : impossible (Basic : simple log alerts seulement).
- Donner **Backup Operator** à quelqu'un qui doit créer ou modifier des **politiques** de sauvegarde : il faut **Backup Contributor**.
- Compter sur le **snapshot tier** d'Azure Files pour survivre à la suppression du compte : les snapshots vivent dans le compte → **vaulted** (Vault-Standard).
- Oublier la **passphrase** MARS : les sauvegardes deviennent irrécupérables.

## Lab guidé
> 90 min, Azure CLI dans **Cloud Shell (Bash)**, région `westeurope`. **Coût estimé : < 1 €** si tout est supprimé dans la journée (VM B1s ~0,01 €/h, IP publique ~0,005 €/h, instance protégée Azure Backup facturée au prorata (~0,15 €/jour), Log Analytics < 0,1 Go ingéré) : ordres de grandeur **(à vérifier sur la calculatrice de prix)**. Les données de sauvegarde soft-deleted sont gratuites 14 jours.

**0. Variables (2 min)**
```bash
RG=rg-az104-lab5; LOC=westeurope; SUFFIX=$RANDOM
SA=salab5$SUFFIX; LAW=law-lab5; VAULT=rsv-lab5; EMAIL=<ton-email>
az group create -n $RG -l $LOC -o table
```
Résultat attendu : RG `Succeeded`.

**1. VM de test (8 min)**
```bash
az vm create -g $RG -n vm1 --image Ubuntu2204 --size Standard_B1s \
  --admin-username azureuser --generate-ssh-keys --security-type Standard -o table
az network watcher list -o table
```
Résultat attendu : VM créée avec IP publique et NSG `vm1NSG` (SSH 22 autorisé). La liste montre `NetworkWatcher_westeurope` dans `NetworkWatcherRG`, créé **automatiquement** par la création du VNet. Si `--security-type Standard` est refusé, retirer l'option (VM Trusted Launch) et créer une politique Enhanced à l'étape 6.

**2. Workspace + diagnostic setting sur un compte de stockage (10 min)**
```bash
LAW_ID=$(az monitor log-analytics workspace create -g $RG -n $LAW --retention-time 30 --query id -o tsv)
LAW_GUID=$(az monitor log-analytics workspace show -g $RG -n $LAW --query customerId -o tsv)
SA_ID=$(az storage account create -g $RG -n $SA --sku Standard_LRS --query id -o tsv)
az monitor diagnostic-settings create --name blob-to-law --resource "$SA_ID/blobServices/default" \
  --workspace $LAW_ID --logs '[{"categoryGroup":"allLogs","enabled":true}]'
# Générer du trafic : succès avec la clé, puis 403 via Entra ID (Owner n'a pas de rôle data)
KEY=$(az storage account keys list -g $RG -n $SA --query [0].value -o tsv)
az storage container create -n demo --account-name $SA --account-key $KEY
echo hello > hello.txt && az storage blob upload -c demo -f hello.txt -n hello.txt --account-name $SA --account-key $KEY
az storage blob list -c demo --account-name $SA --auth-mode login   # attendu : erreur 403
```
Résultat attendu : setting créé sur le **sous-service blob** ; la dernière commande échoue en `AuthorizationPermissionMismatch` (403). Les logs arrivent dans `StorageBlobLogs` en 5–15 min (jusqu'à 90 min la première fois).

**3. Trois requêtes KQL (10 min, après un café)**
```bash
az monitor log-analytics query -w $LAW_GUID --analytics-query \
 "StorageBlobLogs | summarize count() by OperationName, StatusCode" -o table
az monitor log-analytics query -w $LAW_GUID --analytics-query \
 "StorageBlobLogs | where StatusCode == 403 | project TimeGenerated, OperationName, AuthenticationType, CallerIpAddress" -o table
az monitor log-analytics query -w $LAW_GUID --analytics-query \
 "StorageBlobLogs | summarize Requests = count() by bin(TimeGenerated, 5m) | order by TimeGenerated asc" -o table
```
Résultat attendu : des lignes `PutBlob` 201, `ListBlobs` 403 (`AuthenticationType` = OAuth). Si vide, attendre et relancer.

**4. Action group + alerte métrique + processing rule (15 min)**
```bash
VM_ID=$(az vm show -g $RG -n vm1 --query id -o tsv)
AG_ID=$(az monitor action-group create -g $RG -n ag-lab5 --short-name lab5 \
  --action email moi $EMAIL --query id -o tsv)
az monitor metrics alert create -n cpu-high -g $RG --scopes $VM_ID \
  --condition "avg Percentage CPU > 50" --window-size 5m --evaluation-frequency 1m \
  --severity 3 --action $AG_ID
az vm run-command invoke -g $RG -n vm1 --command-id RunShellScript \
  --scripts "nohup timeout 900 yes > /dev/null 2>&1 &"
```
Résultat attendu : e-mail d'ajout à l'action group avec **code OTP à valider sous 30 min** ; après ~5–10 min, alerte `Fired` + e-mail ; puis `Resolved` une fois la charge terminée (stateful).
```bash
RG_ID=$(az group show -n $RG --query id -o tsv)
az monitor alert-processing-rule create -n suppress-lab5 -g $RG \
  --rule-type RemoveAllActionGroups --scopes $RG_ID --description "Maintenance lab"
az vm run-command invoke -g $RG -n vm1 --command-id RunShellScript \
  --scripts "nohup timeout 900 yes > /dev/null 2>&1 &"
az monitor alert-processing-rule list -g $RG -o table
```
Résultat attendu (attendre jusqu'à 30 min de propagation) : nouvelle alerte visible dans **Monitor > Alerts** mais **aucun e-mail**.

**5. Network Watcher (10 min)**
```bash
IP=$(az vm show -g $RG -n vm1 -d --query privateIps -o tsv)
az network watcher test-ip-flow -g $RG --vm vm1 --direction Inbound --protocol TCP \
  --local $IP:22 --remote 203.0.113.10:5000 -o table
az network watcher test-ip-flow -g $RG --vm vm1 --direction Inbound --protocol TCP \
  --local $IP:3389 --remote 203.0.113.10:5000 -o table
az vm extension set -g $RG --vm-name vm1 --name NetworkWatcherAgentLinux \
  --publisher Microsoft.Azure.NetworkWatcher
az network watcher test-connectivity -g $RG --source-resource vm1 \
  --dest-address www.bing.com --dest-port 443 -o table
```
Résultat attendu : port 22 `Allow` (règle `default-allow-ssh`), port 3389 `Deny` (règle `DenyAllInBound`) ; test-connectivity `Reachable` avec latence et sauts.

**6. Recovery Services vault + sauvegarde à la demande (15 min + attente)**
```bash
az backup vault create -g $RG -n $VAULT -l $LOC -o table
az backup vault backup-properties set -g $RG -n $VAULT --backup-storage-redundancy LocallyRedundant
az backup protection enable-for-vm -g $RG --vault-name $VAULT --vm vm1 --policy-name DefaultPolicy
az backup protection backup-now -g $RG --vault-name $VAULT --container-name vm1 --item-name vm1 \
  --backup-management-type AzureIaasVM --retain-until $(date -d '+7 days' +%d-%m-%Y)
az backup job list -g $RG --vault-name $VAULT -o table
```
Résultat attendu : LRS appliqué **avant** la protection (après, ce serait bloqué) ; job `ConfigureBackup` Completed puis `Backup` InProgress. Le point de type **Snapshot** apparaît après ~10–20 min, bien avant la fin du transfert vers le coffre.

**7. Restaurer les disques (15 min)**
```bash
RP=$(az backup recoverypoint list -g $RG --vault-name $VAULT --container-name vm1 --item-name vm1 \
  --backup-management-type AzureIaasVM --query [0].name -o tsv)
az backup restore restore-disks -g $RG --vault-name $VAULT --container-name vm1 --item-name vm1 \
  --rp-name $RP --storage-account $SA --target-resource-group $RG
az backup job list -g $RG --vault-name $VAULT -o table
az disk list -g $RG -o table
```
Résultat attendu : job `Restore` Completed ; un nouveau disque managé apparaît, le template ARM est dans le compte de staging. Optionnel (portail) : *File Recovery* → télécharger le script, l'exécuter sur une VM Linux pour monter les volumes.

**8. Lecture optionnelle : test failover ASR (non exécuté, coût ~20–25 €/mois par VM + disques répliqués)**
Portail : RSV dans `northeurope` → *Enable Site Recovery* → *Enable replication* (source `westeurope`, vm1) → attendre *Protected* → *Test failover* (point *Latest processed*, VNet `-asr` isolé) → vérifier la VM → *Cleanup test failover* → *Disable replication* avant de supprimer le coffre.

**9. Nettoyage obligatoire (10 min)**
```bash
az monitor alert-processing-rule delete -g $RG -n suppress-lab5 --yes
az backup protection disable -g $RG --vault-name $VAULT --container-name vm1 --item-name vm1 \
  --backup-management-type AzureIaasVM --delete-backup-data true --yes
az backup item list -g $RG --vault-name $VAULT -o table   # l'élément est en soft delete (14 j, gratuit)
az backup vault delete -g $RG -n $VAULT --yes              # coffre ne contenant que du soft-deleted → coffre soft-deleted
az group delete -n $RG --yes --no-wait
```
Vérifier une heure plus tard `az group exists -n $RG` → `false`. Si la suppression du coffre ou du RG est refusée (élément encore *Protected*, job en cours), attendre la fin du job et relancer ; un coffre soft-deleted se voit dans **Resiliency** **(à vérifier : interaction RG / coffre soft-deleted)**. `NetworkWatcherRG` peut rester (gratuit).

## Questions d'entraînement

**Q1.** *(Create an Azure Backup vault)* You must back up Azure managed disks and the blobs of a storage account by using Azure Backup. What should you create first?
A. A Recovery Services vault  B. A Backup vault  C. A Log Analytics workspace  D. A Site Recovery replication policy
<details><summary>Réponse</summary><strong>B.</strong> Disques managés et blobs sont des charges du <strong>Backup vault</strong>. A : le RSV sert aux VM, SQL/HANA en VM, Azure Files, MARS, DPM/MABS et ASR. C : sert aux rapports, pas à la sauvegarde. D : ASR réplique des VM, ce n'est pas de la sauvegarde.</details>

**Q2.** *(Configure log settings in Azure Monitor)* Which destinations can a diagnostic setting send resource logs to? Select **all** that apply.
A. Log Analytics workspace  B. Azure Service Bus queue  C. Standard storage account in the same region  D. Azure Event Hubs  E. Azure SQL Database  F. Azure Monitor partner solution
<details><summary>Réponse</summary><strong>A, C, D, F.</strong> Les quatre destinations officielles. B et E n'existent pas comme destinations (on passerait par Event Hubs ou Logic Apps). C : le compte doit être Standard et dans la même région que la ressource régionale.</details>

**Q3.** *(Set up alert processing rules)* For each statement, answer Yes or No.
1. An alert processing rule can send notifications for Azure Backup built-in alerts, which have no alert rule.
2. Alerts suppressed by an alert processing rule no longer appear in the Alerts page.
3. An alert processing rule in subscription A can target resources in subscription B.
<details><summary>Réponse</summary><strong>1 Oui, 2 Non, 3 Non.</strong> 1 : « Apply action groups » couvre les alertes sans règle (Backup, VM guest health). 2 : la suppression retire seulement les action groups ; les alertes restent listées. 3 : la portée doit être dans le même abonnement que la règle.</details>

**Q4.** *(Perform a failover to a secondary region by using Site Recovery)* Order the steps to fail over an Azure VM to the secondary region and later return to the primary region.
Steps: Re-protect · Enable replication · Commit · Failover (to secondary) · Test failover and cleanup · Failover (back to primary)
<details><summary>Réponse</summary><strong>Enable replication → Test failover and cleanup → Failover (to secondary) → Commit → Re-protect → Failover (back to primary).</strong> Le test valide sans toucher la réplication. Commit fige le point choisi (supprime les autres). Re-protect inverse la réplication : sans lui, pas de failback possible. Ensuite on refait Commit et Re-protect côté primaire.</details>

**Q5.** *(Query and analyze logs in Azure Monitor)* Complete the query so it returns computers whose average CPU exceeded 80 % in any 5-minute interval during the last hour.
```kusto
Perf
| where TimeGenerated > [1]
| where ObjectName == "Processor" and CounterName == "% Processor Time"
| summarize AvgCPU = avg(CounterValue) by Computer, [2]
| [3] AvgCPU > 80
```
[1]: `now(-1d)` / `ago(1h)` / `datetime(1h)` · [2]: `bin(TimeGenerated, 5m)` / `top(5m)` / `TimeGenerated % 5` · [3]: `where` / `having` / `filter`
<details><summary>Réponse</summary><strong>[1] ago(1h), [2] bin(TimeGenerated, 5m), [3] where.</strong> <code>ago()</code> soustrait une durée à l'instant présent (<code>now(-1d)</code> = un jour). <code>bin()</code> équivaut à un <code>DATE_TRUNC</code> par tranches. KQL n'a pas de <code>HAVING</code> : on enchaîne un second <code>where</code> après <code>summarize</code>.</details>

**Q6.** *(Set up alert rules)* The security team wants an e-mail every time someone deletes a VM in the Prod resource group. The solution must use the least effort. What should you configure?
A. A metric alert on Percentage CPU  B. An activity log alert on Delete Virtual Machine with an action group  C. A log search alert on the Heartbeat table  D. An alert processing rule
<details><summary>Réponse</summary><strong>B.</strong> La suppression est une opération du plan de contrôle → activity log, sans workspace. A et C détectent indirectement (et C exige Log Analytics : plus d'effort, faux positifs). D ne crée aucune alerte.</details>

**Q7.** *(Perform backup and restore operations)* A user accidentally deleted a folder on VM1, which is protected by Azure Backup. You must restore the folder without affecting the running VM. What should you use?
A. Replace existing  B. Create new VM  C. File Recovery  D. Cross Region Restore
<details><summary>Réponse</summary><strong>C.</strong> File Recovery monte le point de restauration via un script et permet de copier les fichiers. A écrase les disques de la VM en cours. B et D créent une VM entière : inutilement lourd.</details>

**Q8.** *(Create a Recovery Services vault)* You need to restore Azure VMs in the paired region during a DR drill, while the primary region is healthy. Which two settings are required? Select **two**.
A. Vault storage redundancy set to GRS  B. Cross Region Restore enabled on the vault  C. Vault storage redundancy set to ZRS  D. Enhanced backup policy  E. Soft delete disabled
<details><summary>Réponse</summary><strong>A et B.</strong> CRR exige un coffre GRS avec l'option activée ; sinon le secondaire n'est accessible qu'après déclaration de panne par Microsoft. C : ZRS reste dans la région. D : sans rapport. E : le soft delete n'est plus désactivable et n'a rien à voir.</details>

**Q9.** *(Use Azure Network Watcher and Connection monitor)* Users cannot reach VM1 on TCP 443. You suspect an NSG rule, then a user-defined route. Which two tools identify each cause? Select **two**.
A. IP flow verify  B. Next hop  C. Packet capture  D. Traffic Analytics  E. VPN troubleshoot
<details><summary>Réponse</summary><strong>A et B.</strong> IP flow verify indique Allow/Deny et la règle NSG responsable ; Next hop montre le type de saut et la table de routage effective (UDR). C capture le trafic mais n'explique pas la règle. D analyse l'historique des flow logs. E ne concerne que les passerelles VPN.</details>

**Q10.** *(Create and configure a backup policy)* You must back up a Trusted Launch VM every 4 hours and keep instant-restore snapshots for 14 days. What should you use?
A. Standard policy with daily schedule  B. Enhanced policy with hourly schedule  C. Standard policy with weekly schedule  D. A Backup vault policy for Azure Disks
<details><summary>Réponse</summary><strong>B.</strong> Seule la politique Enhanced permet 4/6/8/12/24 h et 1–30 jours de snapshots (14 j est possible à 4 h, max ~17 j). A et C : une sauvegarde par jour max et 1–5 jours de snapshots. D : sauvegarde de disques, pas de la VM avec cohérence applicative.</details>

**Q11.** *(Configure log settings / Interpret metrics)* Auditors need to query, with KQL, who created or deleted resources over the last 12 months. What should you do?
A. Nothing, the activity log keeps 12 months  B. Create a subscription diagnostic setting sending the activity log to a Log Analytics workspace and set `AzureActivity` retention to at least 365 days  C. Export platform metrics to a storage account  D. Enable VM insights
<details><summary>Réponse</summary><strong>B.</strong> L'activity log ne garde que 90 jours ; l'export vers un workspace (sans frais d'ingestion) et une rétention ≥ 365 j permettent le KQL. A : faux (90 j). C : les métriques ne contiennent pas l'auteur des opérations. D : perfs invitées, sans rapport.</details>

**Q12.** *(Configure and interpret reports and alerts for backups)* You need a monthly view of backup storage consumption and job success across 20 Recovery Services vaults in several regions. What should you configure first?
A. Classic backup alerts  B. Diagnostic settings on each vault sending data to a Log Analytics workspace  C. An alert processing rule  D. Cross Region Restore
<details><summary>Réponse</summary><strong>B.</strong> Backup Reports (dans Resiliency) lisent les tables <code>AddonAzureBackup*</code> d'un workspace alimenté par les diagnostic settings des coffres (policy intégrée pour l'échelle). A : dépréciées depuis mars 2026 et sans historique. C : route des notifications, pas des rapports. D : restauration, pas reporting.</details>

## Auto-test
1. Il faut être averti dès qu'une VM de production est supprimée. Quel type d'alerte ?
<details><summary>Réponse</summary>Une <strong>activity log alert</strong> sur l'opération <code>Microsoft.Compute/virtualMachines/delete</code>, avec un action group. Elle est stateless : elle reste « Fired », on la ferme à la main.</details>

2. Pendant une maintenance planifiée chaque samedi 22 h–02 h, aucune notification ne doit partir, mais les alertes doivent rester enregistrées. Quoi configurer ?
<details><summary>Réponse</summary>Une <strong>alert processing rule</strong> de type suppression avec un planning récurrent hebdomadaire sur la portée concernée. Les alertes restent visibles dans le portail.</details>

3. Dans quel coffre sauvegarder des disques managés et des blobs ? Et une VM avec SQL Server ?
<details><summary>Réponse</summary>Disques et blobs → <strong>Backup vault</strong>. VM et SQL dans une VM Azure → <strong>Recovery Services vault</strong>.</details>

4. Que fait cette requête : <code>Heartbeat | summarize LastSeen = max(TimeGenerated) by Computer | where LastSeen &lt; ago(15m)</code> ?
<details><summary>Réponse</summary>Elle liste les machines dont le dernier heartbeat (envoyé par l'agent AMA) date de plus de 15 minutes, donc probablement arrêtées, injoignables ou avec un agent en panne.</details>

5. Comment valider un plan de reprise ASR sans impacter la production ni la réplication ?
<details><summary>Réponse</summary>Lancer un <strong>test failover</strong> (VM ou recovery plan) vers un VNet isolé, vérifier les VM, puis <em>Cleanup test failover</em>.</details>

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104
- https://learn.microsoft.com/en-us/azure/azure-monitor/metrics/data-platform-metrics
- https://learn.microsoft.com/en-us/azure/azure-monitor/metrics/metrics-aggregation-explained
- https://learn.microsoft.com/en-us/azure/azure-monitor/logs/data-platform-logs
- https://learn.microsoft.com/en-us/azure/azure-monitor/fundamentals/roles-permissions-security
- https://learn.microsoft.com/en-us/azure/azure-monitor/logs/data-retention-configure
- https://learn.microsoft.com/en-us/azure/azure-monitor/fundamentals/activity-log
- https://learn.microsoft.com/en-us/azure/azure-monitor/data-collection/diagnostic-settings
- https://learn.microsoft.com/en-us/azure/azure-monitor/logs/resource-logs
- https://learn.microsoft.com/en-us/azure/azure-monitor/agents/azure-monitor-agent-overview
- https://learn.microsoft.com/en-us/azure/azure-monitor/vm/monitor-vm
- https://learn.microsoft.com/en-us/azure/azure-monitor/vm/vminsights-maps-retirement
- https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-overview
- https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-types
- https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/action-groups
- https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-processing-rules
- https://learn.microsoft.com/en-us/azure/network-watcher/network-watcher-overview
- https://learn.microsoft.com/en-us/azure/network-watcher/network-watcher-create
- https://learn.microsoft.com/en-us/azure/network-watcher/connection-monitor-overview
- https://learn.microsoft.com/en-us/azure/backup/backup-overview
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-backup-faq
- https://learn.microsoft.com/en-us/azure/backup/backup-vault-overview
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-recovery-services-vault-overview
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-vms-enhanced-policy
- https://learn.microsoft.com/en-us/azure/backup/backup-instant-restore-capability
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-arm-restore-vms
- https://learn.microsoft.com/en-us/azure/backup/azure-file-share-backup-overview
- https://learn.microsoft.com/en-us/azure/backup/azure-file-share-support-matrix
- https://learn.microsoft.com/en-us/azure/backup/install-mars-agent
- https://learn.microsoft.com/en-us/azure/backup/backup-rbac-rs-vault
- https://learn.microsoft.com/en-us/azure/backup/secure-by-default
- https://learn.microsoft.com/en-us/azure/backup/monitoring-and-alerts-overview
- https://learn.microsoft.com/en-us/azure/backup/configure-reports
- https://learn.microsoft.com/en-us/azure/backup/quick-backup-vm-cli
- https://learn.microsoft.com/en-us/azure/backup/tutorial-restore-disk
- https://learn.microsoft.com/en-us/azure/resiliency/resiliency-overview
- https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-tutorial-enable-replication
- https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-architecture
- https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-tutorial-failover-failback
- https://learn.microsoft.com/en-us/cli/azure/monitor/metrics/alert
- https://learn.microsoft.com/en-us/cli/azure/monitor/action-group
- https://learn.microsoft.com/en-us/cli/azure/monitor/alert-processing-rule
- https://learn.microsoft.com/en-us/cli/azure/network/watcher
