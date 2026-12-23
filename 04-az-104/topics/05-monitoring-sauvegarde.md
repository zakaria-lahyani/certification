# 5. Monitoring et sauvegarde — 10–15 %
> AZ-104 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-05)

> Guide d'étude vérifié le 20/12/2026 : compétences **au 17 avril 2026** (page mise à jour le 30/11/2026, pas de nouvelle version). Le domaine 5 compte 6 + 7 puces, détaillées ci-dessous.

## Le principe
- **En une phrase :** surveiller, c'est savoir et être prévenu (métriques, logs, alertes) ; protéger, c'est pouvoir revenir en arrière (Backup) ou continuer ailleurs (Site Recovery).
- **L'image à retenir :** Azure Monitor est le tableau de bord et l'alarme de la voiture ; Azure Backup est l'assurance qui répare la voiture abîmée ; Site Recovery est la voiture de remplacement garée dans une autre ville.
- **La question à se poser à l'examen :** « Faut-il **savoir**, être **prévenu**, **revenir en arrière** ou **continuer ailleurs** ? », puis « quel signal ou quelle charge l'énoncé cite-t-il ? ».

### Arbre de décision

| L'énoncé dit… | Réponse (pourquoi) |
|---|---|
| Un seuil chiffré : CPU > 80 %, disque presque plein | **Metric alert** (rapide, se résout seule) |
| « Qui a supprimé, créé ou modifié la ressource ? » | **Activity log** : alerte activity log ou table `AzureActivity` |
| Une erreur dans un log, une condition sur plusieurs tables | **Log search alert** (requête KQL) |
| Lectures de blobs, accès aux secrets, logs de la ressource | **Diagnostic setting** (rien n'est collecté sans lui) |
| Événements Windows, Syslog, perfs de l'OS invité | **AMA + DCR** (l'agent lit l'intérieur de la VM) |
| Aucune notification pendant une maintenance | **Alert processing rule** de suppression (l'alerte reste visible) |
| Recevoir par email les alertes de sauvegarde | **Processing rule** *Apply action groups* (ces alertes n'ont pas de règle) |
| Latence ou échecs entre deux points, suivis dans le temps | **Connection monitor** (continu, avec alertes) |
| Disques managés, blobs, PostgreSQL, AKS | **Backup vault** (charges récentes) |
| VM, SQL dans une VM, Azure Files, MARS, ASR | **Recovery Services vault** (charges historiques) |
| Sauvegarde toutes les 4 h, Premium SSD v2, Ultra Disk | Politique **Enhanced** (Standard = une fois par jour) |
| Quelques fichiers effacés sur une VM sauvegardée | **File Recovery** (inutile de restaurer la VM) |
| Restaurer dans la région appairée sans attendre Microsoft | **GRS + Cross Region Restore** |
| Restaurer une VM managée dans une autre zone de la même région | **Cross Zonal Restore** (coffre en **ZRS**) |
| Valider le plan de reprise sans toucher la production | **Test failover** ASR vers un VNet isolé, puis *Cleanup test failover* |
| Panne régionale, reprise en minutes | **Site Recovery** : failover vers la région cible |

## Fiches détaillées par sujet
- [Azure Monitor : métriques, logs et Log Analytics](05-monitoring-sauvegarde/01-azure-monitor.md) — métriques et agrégations, diagnostic settings, Activity log, AMA/DCR, workspace, rétention, plans de table, KQL, rôles
- [Alertes, action groups et alert processing rules](05-monitoring-sauvegarde/02-alertes.md) — metric, log search et activity log alerts, stateful/stateless, action groups, suppression et ajout d'action groups
- [Insights (VM, stockage, réseau), Connection monitor et flow logs](05-monitoring-sauvegarde/03-insights-reseau.md) — VM/Storage/Network insights, Connection monitor, VNet flow logs et Traffic analytics ; les outils Network Watcher sont dans la fiche réseau 04 (sujet Network Watcher)
- [Coffres de sauvegarde et stratégies](05-monitoring-sauvegarde/04-coffres.md) — Recovery Services vault vs Backup vault, redondance et CRR, stratégies Standard/Enhanced, soft delete, immutabilité, MUA, rôles
- [Restauration avec Azure Backup](05-monitoring-sauvegarde/05-restauration.md) — nouvelle VM, restore disks, replace existing, File Recovery, Cross Region / Subscription / Zonal Restore, Azure Files
- [Azure Site Recovery](05-monitoring-sauvegarde/06-site-recovery.md) — réplication Azure vers Azure, politique, test failover, failover, commit, re-protect, recovery plans
- [Rapports et alertes de sauvegarde](05-monitoring-sauvegarde/07-rapports-alertes-backup.md) — Resiliency, alertes intégrées Azure Monitor, processing rules, Backup Reports via Log Analytics

## Ce qu'il faut maîtriser

### Surveiller les ressources avec Azure Monitor

| | Métriques | Logs |
|---|---|---|
| Nature | Valeurs numériques horodatées, quasi temps réel | Événements et enregistrements riches |
| Stockage | Base de séries temporelles de la plateforme | **Log Analytics workspace** (tables) |
| Rétention | **93 jours** (un graphique en affiche 30) | **30 jours** par défaut, **2 ans** en analytics, **12 ans** au total |
| Outil | **Metrics explorer** (agrégation, filtre, *splitting*) | **Log Analytics** (KQL) |
| Collecte | Automatique et gratuite (plateforme) | **Diagnostic setting** (ressources) ou **AMA + DCR** (VM) |

- **Lire une métrique** : **Count** = nombre de mesures (jamais leur valeur) ; une granularité large **lisse** les pics (Max les montre encore) ; une donnée manquante est **NULL**, pas zéro. Détail : [Azure Monitor](05-monitoring-sauvegarde/01-azure-monitor.md).
- **Trois sources de logs** : l'**Activity log** (plan de contrôle, 90 jours gratuits, seul à connaître le créateur) ; les **resource logs** (plan de données, jamais collectés sans diagnostic setting) ; l'**OS invité** (AMA + DCR, l'agent MMA est retiré depuis août 2024).
- **Diagnostic setting** : 5 par ressource, une destination de chaque type (workspace, Storage, Event Hubs, partenaire) ; Storage et Event Hubs dans la **même région** que la ressource ; mode **resource-specific** recommandé.
- **Plans de table** : Analytics (tout), Basic (requêtes facturées, *simple log alerts* seulement), Auxiliary (audit, aucune alerte).
- **Rôles** : Monitoring Reader voit tout sans rien modifier ; Monitoring Contributor crée alertes et diagnostic settings (+ **ListKeys** sur une destination Storage ou Event Hubs).

### Alertes

- Une **alert rule** (portée + signal + condition + sévérité Sev0 à Sev4) déclenche jusqu'à **5 action groups** ; l'**action group** dit qui prévenir (email validé par code OTP, SMS, voix, push, rôle ARM) et quoi lancer (runbook, Function, Logic App, webhook, ITSM, Event Hubs).
- **Metric** = stateful (résolue après 3 évaluations OK) ; **log search** = KQL à fréquence fixe, stateless ou **stateful** (option *Automatically resolve alerts*) ; **activity log** (dont Service Health, Resource Health) = **stateless**.
- L'**alert processing rule** agit après le déclenchement : **suppression** (l'alerte reste visible) ou **ajout** d'action groups ; portée dans un seul abonnement ; sans effet sur Service Health ; effective sous 30 minutes.
- Détail, seuil Heartbeat et commandes : [Alertes](05-monitoring-sauvegarde/02-alertes.md).

### Insights et supervision réseau

- **VM insights** exige AMA + DCR ; **Storage insights** et **Network insights** marchent sans configuration ; la Map de VM insights est dépréciée (retrait 30/06/2028).
- **Connection monitor** surveille en continu (TCP, HTTP, ICMP) avec alertes sur `ChecksFailedPercent` et `RoundTripTimeMs` ; source Azure = extension Network Watcher Agent, source on-premises = Arc + AMA.
- Flux : **VNet flow logs** + Traffic analytics (les NSG flow logs sont retirés le 30/09/2027).
- Outils de diagnostic Network Watcher (IP flow verify, Next hop, Connection troubleshoot…) : fiche propriétaire [Network Watcher](04-reseau/08-network-watcher.md). Supervision : [Insights et réseau](05-monitoring-sauvegarde/03-insights-reseau.md).

### Sauvegarde : coffres et stratégies

- **Recovery Services vault** : VM, SQL et SAP HANA dans une VM, Azure Files, MARS, MABS/DPM, Site Recovery. **Backup vault** : disques managés, blobs, PostgreSQL flexible, AKS.
- Coffre de sauvegarde dans la **même région** que la source ; coffre ASR dans **n'importe quelle région sauf la source**.
- Redondance **GRS** par défaut, **figée à la première sauvegarde** ; **Cross Region Restore** = GRS + option activée, restauration dans la région appairée à tout moment.
- **Soft delete** imposé (non désactivable, 14 jours gratuits, jusqu'à 180) sur les données vaultées, les snapshots de VM (instant restore) et les operational backups de disques, **pas** sur les operational backups de blobs ni d'Azure Files ; **immutable vault** (verrouillage irréversible), **MUA** via Resource Guard.

| Politique de VM | Standard | Enhanced |
|---|---|---|
| Fréquence | 1 fois par jour (ou hebdo) | Toutes les 4, 6, 8, 12 ou 24 h |
| Snapshots instant restore | 1 à 5 jours (2 par défaut) | 1 à 30 jours (7 par défaut) |
| Premium SSD v2, Ultra Disk | Non | **Oui** (obligatoire) |
| Trusted Launch | Seulement en CLI, PowerShell ou API récents | Oui, portail compris |
| Retour arrière | Migration vers Enhanced possible (préversion) | **Impossible** de repasser en Standard |

- **Azure Files** (RSV de la même région) : tier **snapshot** (snapshots dans le compte, restauration de fichiers) ou **vaulted** (copie dans le coffre, survit à la perte du compte, partage complet seulement).
- **MARS** : fichiers, dossiers et system state Windows ; choisir *On-premises* même pour une VM Azure ; garder la **passphrase**.
- **Rôles** : Backup Contributor gère tout sauf supprimer le coffre ; **Backup Operator** sauvegarde et restaure, sans politiques ni suppression ; Backup Reader lit. Détail : [Coffres](05-monitoring-sauvegarde/04-coffres.md).

### Restauration, Site Recovery, rapports

- Restaurer une VM : **Create new VM**, **Restore disks** (+ template ARM), **Replace existing** (la VM doit exister), **File Recovery** (script iSCSI) ; CRR en *Create VM* ou *Restore disks*, tier vault, RPO secondaire jusqu'à 36 h. Détail : [Restauration](05-monitoring-sauvegarde/05-restauration.md).
- **Site Recovery** : *Enable replication* → **Test failover** (VNet isolé, Cleanup) → **Failover** → **Commit** → **Re-protect** → failback ; **recovery plan** = groupes ordonnés + scripts. Détail : [Site Recovery](05-monitoring-sauvegarde/06-site-recovery.md).
- **Rapports et alertes** : hub **Resiliency** ; alertes intégrées Sev0 (sécurité) et Sev1 (échec de job) routées par processing rule ; **Backup Reports** = diagnostic settings des coffres vers Log Analytics. Détail : [Rapports et alertes backup](05-monitoring-sauvegarde/07-rapports-alertes-backup.md).

### Anciens noms → noms actuels

| Ancien nom | Nom actuel |
|---|---|
| Backup center, puis Azure Business Continuity Center | **Resiliency** |
| Action rule | **Alert processing rule** |
| Log Analytics agent (MMA/OMS) | **Azure Monitor Agent (AMA)** + DCR |
| NSG flow logs | **VNet flow logs** |
| Connection monitor (classic), Network Performance Monitor | **Connection monitor** |
| Alertes classiques de sauvegarde | **Alertes intégrées Azure Monitor** |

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

```kusto
// VM qui ne répondent plus : AMA envoie un heartbeat par minute, 15 min laissent une marge d'ingestion
Heartbeat
| summarize LastSeen = max(TimeGenerated) by Computer
| where LastSeen < ago(15m)
```
Autres requêtes admin (CPU, `AzureActivity`, `StorageBlobLogs`, `SigninLogs`, `Event`, `Usage`) et tables à connaître : [Azure Monitor](05-monitoring-sauvegarde/01-azure-monitor.md) ; jobs de sauvegarde : [Rapports et alertes backup](05-monitoring-sauvegarde/07-rapports-alertes-backup.md).

### Tableaux de décision

**Quel type d'alerte ?**

| Besoin | Réponse |
|---|---|
| CPU > 80 %, disque plein, transactions de stockage | **Metric alert** (seuil statique ou dynamique) |
| Erreur dans un log, condition sur plusieurs tables | **Log search alert** (KQL) |
| Quelqu'un supprime une VM, attribue un rôle, modifie un NSG | **Activity log alert** (Administrative) |
| Incident Azure dans ma région, maintenance planifiée | **Service Health alert** (action group en région *Global*) |
| Ma VM est devenue indisponible côté plateforme | **Resource Health alert** |
| Taux d'échec anormal d'une app web | **Smart detection** (App Insights) |
| Pas de notifications pendant la maintenance | **Alert processing rule** (Suppression) |
| Prévenir l'astreinte pour toutes les Sev0 de l'abonnement | **Alert processing rule** (Apply action groups, filtre sévérité) |

**Backup ou Site Recovery ?**

| | Azure Backup | Azure Site Recovery |
|---|---|---|
| Question | « Revenir **en arrière** » (suppression, corruption, ransomware) | « Continuer **ailleurs** » (panne régionale) |
| RPO / RTO | Heures (1 par jour, 4 h en Enhanced) / restauration en minutes ou heures | Minutes (points toutes les 5 min) / SLA de RTO 1 h |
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

Commandes CLI à reconnaître (diagnostic settings, alertes, processing rules, sauvegarde, restauration) : dans chaque fiche détaillée.

## Mind map
```mermaid
mindmap
  root((Monitor et Backup))
    Azure Monitor
      Métriques 93 jours
      Logs en KQL
      Diagnostic settings
        Workspace Storage Event Hubs
      Activity log 90 jours
      AMA et DCR
    Alertes
      Metric stateful
      Log search KQL
      Activity log stateless
      Action group qui et quoi
      Processing rule sauf ou en plus
    Insights et réseau
      VM insights avec AMA
      Storage et Network sans config
      Connection monitor continu
      VNet flow logs
    Coffres
      Recovery Services
        VM SQL Files MARS ASR
      Backup vault
        Disques Blobs PostgreSQL AKS
      Standard ou Enhanced
      Soft delete toujours actif
    Restauration
      File Recovery fichiers
      Replace existing même VM
      Nouvelle VM ou disques
      Cross Region Restore GRS
    Site Recovery
      Coffre hors région source
      Test failover VNet isolé
      Failover Commit Reprotect
      Recovery plan par groupes
    Rapports et alertes backup
      Resiliency vue unique
      Alertes intégrées routées
      Backup Reports Log Analytics
```

## Cheat codes
- **« Règle = QUAND, action group = QUI et QUOI, processing rule = SAUF ou EN PLUS »**
  Trois briques, trois questions : la règle détecte, l'action group prévient ou agit, la processing rule retire ou ajoute des notifications après coup.
- **« La metric alert est un thermomètre, l'activity log alert une sonnette »**
  Le thermomètre redescend : l'alerte métrique passe seule en *Resolved* (stateful). La sonnette a sonné, c'est fini : l'alerte activity log reste *Fired*, on la ferme à la main.
- **« Pas de diagnostic setting, pas de resource log »**
  Les logs du plan de données (lectures de blobs, accès Key Vault) n'existent nulle part tant qu'un diagnostic setting ne les envoie pas.
- **« Les Anciens au Recovery Services, les Nouveaux au Backup vault »**
  Charges historiques (VM, SQL, Files, MARS, ASR) → RSV ; charges récentes (disques, blobs, PostgreSQL, AKS) → Backup vault.
- **« Backup remonte le temps, Site Recovery change de lieu »**
  Suppression, corruption, ransomware → Backup ; panne de région, RTO court → Site Recovery.
- **« Backup dort chez soi, ASR dort chez le voisin »**
  Le coffre de sauvegarde est dans la région de la VM ; le coffre ASR est hors de la région source.
- **« Troubleshoot = photo, Connection monitor = caméra de surveillance »**
  Un test ponctuel maintenant, contre une mesure continue avec historique et alertes.
- **« Latest = le plus de données, Latest processed = le plus pressé »**
  *Latest* traite tout ce qui est reçu (RPO minimal, plus lent) ; *Latest processed* bascule sur le dernier point déjà prêt (RTO minimal).

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 93 jours | Rétention des métriques de plateforme | Les métriques gardent un peu plus que l'Activity log |
| 30 jours | Durée maximale affichée par un graphique Metrics explorer | On fait défiler pour le reste |
| 1 minute | Granularité minimale d'une métrique ; fréquence du heartbeat AMA | |
| 90 jours | Activity log gratuit ; `AzureActivity` et `Usage` gratuites dans le workspace | |
| 30 jours | Rétention par défaut d'un workspace ; conservation des alertes déclenchées ; requêtes directes en plan Basic | |
| 2 ans / 12 ans | Analytics retention maximale / rétention totale maximale | « 2 ans chaud, 12 ans au total » |
| 5 | Diagnostic settings par ressource ; action groups par règle d'alerte | |
| 1 | Destination de chaque type par diagnostic setting ; instance Network Watcher par région et abonnement | |
| Sev0 → Sev4 | Critique → verbose | Zéro = le plus grave |
| 3 | Évaluations OK pour résoudre une metric alert | |
| 30 minutes | Prise d'effet d'une processing rule ; validation OTP d'un email d'action group | |
| 12 caractères | Nom court d'un action group | |
| 15 minutes | Seuil de silence Heartbeat retenu dans ces fiches | Heartbeat par minute + marge d'ingestion |
| 30/09/2027 | Retrait des NSG flow logs | |
| 30/06/2028 | Retrait de la Map de VM insights | |
| 31/03/2026 | Fin des alertes classiques de sauvegarde | |
| 14 → 180 jours | Soft delete : 14 gratuits, extensible jusqu'à 180 | |
| 4, 6, 8, 12, 24 h | Fréquences Enhanced (Standard : 1 par jour) | |
| 1-5 j / 1-30 j | Snapshots instant restore Standard (2 par défaut) / Enhanced (7 par défaut, 17 max à 4 h) | |
| 36 heures | RPO secondaire maximal en Cross Region Restore | 24 h de sauvegarde + 12 h de réplication |
| 12 heures | Validité du script File Recovery | |
| 99 | Fichiers ou dossiers par restauration Azure Files | |
| 200 / 24 | Snapshots par partage Azure Files / snapshots planifiés par jour | |
| 5 minutes | Points crash-consistent ASR (non modifiable) | |
| 1 jour / 15 jours | Rétention ASR par défaut / maximale | |
| 1 heure | Fréquence minimale app-consistent ASR ; SLA de RTO ASR | |
| 7 | Groupes maximum dans un recovery plan | |
| 16 | VM maximum dans un replication group ASR | |
| 31 jours | Gratuité ASR par instance protégée | |
| 1 000 | VM Azure par Recovery Services vault | |
| 24 h / 2 jours | Première remontée des Backup Reports / délai conseillé avant de les lire | |

## Pièges d'examen
- Mettre des **Azure Blobs**, des **disques managés** ou **PostgreSQL flexible** dans un Recovery Services vault : ce sont des charges du **Backup vault**. À l'inverse, **Azure Files** va dans un **RSV**.
- Créer le coffre ASR dans la **région source** : interdit.
- Vouloir passer un coffre de GRS à LRS après avoir protégé des VM : bloqué (la redondance se choisit avant la première sauvegarde).
- Croire que CRR permet *Replace existing* ou restaure depuis un snapshot : seulement le tier vault, *Create VM* ou *Restore disks*.
- Chercher des logs de lecture de blobs sans **diagnostic setting** : ils n'existent pas.
- Envoyer les logs d'une ressource en West Europe vers un **Storage account** en North Europe : la destination doit être dans la même région.
- Utiliser une **alert processing rule** pour définir une condition : elle n'agit qu'après déclenchement. Une alerte supprimée reste **visible** dans le portail.
- Attendre qu'une **activity log alert** passe en *Resolved* : elle est stateless, on la ferme à la main.
- Penser qu'un action group se « branche » sur les alertes intégrées de sauvegarde : il faut une **alert processing rule** (Apply action groups).
- Détecter une VM muette avec une log search alert dont la **fenêtre** est plus courte que le seuil de silence : la machine sort des résultats et rien ne se déclenche (Microsoft recommande une metric alert sur Heartbeat).
- Récupérer **un seul fichier** en restaurant toute la VM : utiliser **File Recovery**.
- Choisir *Replace existing* pour une VM **supprimée** : impossible, prendre *Create new VM* ou *Restore disks*.
- Proposer les **NSG flow logs** pour un nouveau déploiement : création bloquée, utiliser les **VNet flow logs**.
- Confondre **Connection monitor** (continu) et **Connection troubleshoot** (ponctuel) ; oublier l'extension Network Watcher Agent sur la VM source du Connection monitor.
- Proposer l'agent **Log Analytics (MMA)**, la **Map de VM insights** ou **Connection monitor (classic)** dans une nouvelle architecture : retirés ou dépréciés.
- Après un failover ASR, oublier le **Commit** puis le **Re-protect** avant de pouvoir faire le failback ; vouloir changer de point après Commit (il les supprime).
- Choisir *Latest* quand l'énoncé demande le **RTO** le plus court : c'est *Latest processed*.
- Vouloir supprimer un coffre tout de suite après « Stop backup + delete data » : les éléments passent en **soft delete** (14 j minimum).
- Lire l'agrégation **Count** comme une valeur (octets, %) : c'est le **nombre de mesures** ; prendre Sum, Average ou Max.
- Mettre une table en plan **Auxiliary** puis vouloir une alerte dessus : impossible (Basic : simple log alerts seulement).
- Donner **Backup Operator** à quelqu'un qui doit créer ou modifier des **politiques** de sauvegarde : il faut **Backup Contributor**.
- Proposer une politique **Standard** pour une VM avec **Premium SSD v2** ou **Ultra Disk** : seule Enhanced les protège.
- Compter sur le **snapshot tier** d'Azure Files pour survivre à la suppression du compte : les snapshots vivent dans le compte → **vaulted** (Vault-Standard).
- Oublier la **passphrase** MARS : les sauvegardes deviennent irrécupérables.

## Lab guidé
> 90 min, Azure CLI dans **Cloud Shell (Bash)**, région `westeurope`. **Coût estimé : < 1 €** si tout est supprimé dans la journée (VM B1s ~0,01 €/h, IP publique ~0,005 €/h, instance protégée Azure Backup facturée au prorata (~0,15 €/jour), Log Analytics < 0,1 Go ingéré) : ordres de grandeur indicatifs, à recalculer avec la calculatrice de prix Azure pour sa région. Les données de sauvegarde soft-deleted sont gratuites 14 jours.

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
Résultat attendu : VM créée avec IP publique et NSG `vm1NSG` (SSH 22 autorisé). La liste montre `NetworkWatcher_westeurope` dans `NetworkWatcherRG`, créé **automatiquement** par la création du VNet. Si `--security-type Standard` est refusé, retirer l'option : la VM sera Trusted Launch, que la *DefaultPolicy* (Standard) protège quand même avec la CLI de Cloud Shell (version 2.73 ou plus) ; sinon créer une politique Enhanced à l'étape 6.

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

**5. Network Watcher : activation automatique et tests ponctuels (10 min)** (outils détaillés dans la [fiche réseau](04-reseau/08-network-watcher.md))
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
Vérifier une heure plus tard `az group exists -n $RG` → `false`. Si la suppression du coffre ou du RG est refusée (élément encore *Protected*, job en cours), attendre la fin du job et relancer. `NetworkWatcherRG` peut rester (gratuit).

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

**Q9.** *(Use Azure Network Watcher and Connection monitor)* You must be alerted when the latency between VM1 (Azure) and Server1 (on-premises) exceeds 100 ms. Which two actions should you perform? Select **two**.
A. Create a Connection monitor with a test group from Server1 to VM1  B. Run Connection troubleshoot from VM1  C. Onboard Server1 to Azure Arc and install Azure Monitor Agent  D. Run IP flow verify on VM1  E. Start a packet capture on VM1
<details><summary>Réponse</summary><strong>A et C.</strong> Connection monitor mesure en continu la latence (<code>RoundTripTimeMs</code>) et permet une alerte métrique ; une source on-premises doit être enrôlée dans Azure Arc avec AMA. B : test ponctuel, sans historique ni alerte. D : verdict d'une règle NSG, pas de latence. E : capture de paquets, pas de surveillance.</details>

**Q10.** *(Create and configure a backup policy)* You must back up a Trusted Launch VM every 4 hours and keep instant-restore snapshots for 14 days. What should you use?
A. Standard policy with daily schedule  B. Enhanced policy with hourly schedule  C. Standard policy with weekly schedule  D. A Backup vault policy for Azure Disks
<details><summary>Réponse</summary><strong>B.</strong> Seule la politique Enhanced permet 4/6/8/12/24 h et 1–30 jours de snapshots (14 j est possible : à 4 h, le maximum est 17 j). A et C : une sauvegarde par jour max et 1–5 jours de snapshots. D : sauvegarde de disques, pas de la VM avec cohérence applicative.</details>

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
<details><summary>Réponse</summary>Elle liste les machines dont le dernier heartbeat (envoyé chaque minute par l'agent AMA) date de plus de 15 minutes, donc probablement arrêtées, injoignables ou avec un agent en panne. Les 15 minutes laissent une marge pour la latence d'ingestion.</details>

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
- https://learn.microsoft.com/en-us/azure/azure-monitor/vm/monitor-virtual-machine-alerts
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
- https://learn.microsoft.com/en-us/azure/backup/backup-support-matrix-iaas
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
- https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-common-questions
- https://learn.microsoft.com/en-us/cli/azure/monitor/metrics/alert
- https://learn.microsoft.com/en-us/cli/azure/monitor/action-group
- https://learn.microsoft.com/en-us/cli/azure/monitor/alert-processing-rule
- https://learn.microsoft.com/en-us/cli/azure/network/watcher
