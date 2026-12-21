# Azure Site Recovery : réplication et basculement entre régions — AZ-104

> Fiche détaillée du sujet « Site Recovery » de la mind map de [05 — Monitoring et sauvegarde](../05-monitoring-sauvegarde.md). Domaine officiel : **Monitor and maintain Azure resources (10–15 %)**, sous-partie *Implement backup and recovery* : « Configure Azure Site Recovery for Azure resources », « Perform a failover to a secondary region by using Site Recovery ».

## L'essentiel en 5 lignes

- **Azure Site Recovery (ASR)** réplique en continu les disques de VM Azure vers une **région cible** ; on bascule (**failover**) dessus en cas de sinistre. C'est de la **reprise d'activité (DR)**, pas de la sauvegarde.
- Le **Recovery Services vault** d'ASR se crée **dans une région différente** de la région source (en général la région cible) ; l'extension **Mobility service** s'installe automatiquement sur les VM.
- Politique de réplication par défaut : rétention des points de restauration **1 jour** (maximum **15 jours** en managed disks), points **crash-consistent toutes les 5 minutes**, points **app-consistent** désactivés par défaut (fréquence minimale 1 heure).
- Cycle : **Test failover** (vers un **VNet isolé**, puis *Cleanup*) → **Failover** (choix du point) → **Commit** → **Re-protect** (réplication inverse) → **Failback**.
- Les **recovery plans** ordonnent le basculement : jusqu'à **7 groupes** démarrés l'un après l'autre (VM d'un même groupe en parallèle), avec scripts **Azure Automation** et actions manuelles ; jusqu'à 100 instances protégées par plan.

## Mise en place de la réplication Azure vers Azure

### Prérequis

| Élément | Exigence |
|---|---|
| Coffre | Recovery Services vault dans **n'importe quelle région sauf la région source** |
| Droits | Créer le coffre (Owner ou administrateur de l'abonnement) ; **Site Recovery Contributor** pour gérer la réplication ; **Virtual Machine Contributor** dans la région/le groupe cible |
| Réseau sortant des VM | HTTPS **443** vers les service tags **Storage**, **AzureActiveDirectory**, **EventHub**, **AzureSiteRecovery**, **GuestAndHybridManagement** ; aucun flux entrant requis |
| Cache | Compte de stockage de **cache** dans la **région source** (créé automatiquement) |
| Agent | **Mobility service** installé automatiquement comme extension |

### Activer la réplication (portail)

1. Coffre > **Site Recovery** > **Enable replication** (ou depuis la VM : *Disaster recovery*).
2. **Source** : région, abonnement, groupe de ressources, modèle de déploiement.
3. **Virtual machines** : jusqu'à **10 VM** par opération d'activation dans le portail.
4. **Replication settings** : région et abonnement cibles (par défaut le même abonnement, n'importe quel abonnement du même tenant possible), groupe de ressources, VNet et sous-réseau cibles, availability set ou zone, stockage.
5. **Replication policy** et éventuellement **replication group** (multi-VM consistency).
6. Lancer : la **réplication initiale** copie tous les disques, puis la réplication devient continue.

| Ressource créée par défaut côté cible | Nom |
|---|---|
| Groupe de ressources, VNet, availability set | Nom source + suffixe **`asr`** |
| Disques répliqués | Nom source + **`-ASRReplica`** |

### Politique de réplication

| Paramètre | Défaut | Plage / remarque |
|---|---|---|
| Rétention des points de restauration | **1 jour** | Jusqu'à **15 jours** en managed disks (3 jours en non managés) |
| Points **crash-consistent** | Toutes les **5 minutes** | Non modifiable |
| Points **app-consistent** | **0** (désactivés) | Fréquence minimale **1 heure** ; utilise VSS (Windows) ou scripts (Linux) |

Élagage des points dans le temps : 0 jour → seul le dernier point ; jusqu'à 2 h tous les points ; 1 jour → un point par heure au-delà de 2 h ; 2 à 7 jours → un point toutes les 2 h ; 8 à 15 jours → un point toutes les 2 h pendant 7 jours puis toutes les 4 h.

### Multi-VM consistency

- **Replication group** : VM qui partagent des points de restauration crash- et app-consistent communs (application multi-tiers).
- Jusqu'à **16 VM** par groupe ; communication entre VM sur le port **20004** ; pas de failover d'une VM isolée du groupe.

### Coût et SLA

- Les **31 premiers jours** de protection d'une instance sont gratuits ; ensuite facturation par instance protégée + stockage et réseau.
- SLA ASR : RTO d'**1 heure** pour la reprise (à vérifier selon le type de scénario).
- La capacité dans la région cible est en **best effort**, sauf **Capacity Reservation**.

```powershell
# Vue d'ensemble des étapes PowerShell (Azure vers Azure)
$v = New-AzRecoveryServicesVault -Name rsv-dr-ne -ResourceGroupName rg-dr -Location northeurope
Set-AzRecoveryServicesAsrVaultContext -Vault $v

$pol = New-AzRecoveryServicesAsrPolicy -AzureToAzure -Name pol-a2a `
  -RecoveryPointRetentionInHours 24 -ApplicationConsistentSnapshotFrequencyInHours 4
# Puis : fabrics source et cible, protection containers, container mapping,
# network mapping, et New-AzRecoveryServicesAsrReplicationProtectedItem -AzureToAzure
```

## Réseau côté cible

- **Network mapping** : associe le VNet source au VNet cible (créé automatiquement avec le suffixe `asr` si on ne choisit rien).
- L'**IP privée statique** est conservée si elle est libre dans le sous-réseau cible ; une **IP publique** n'est pas conservée (en attacher une nouvelle, via script de recovery plan par exemple).
- Les **extensions** de la VM ne sont pas répliquées : les réinstaller après failover.
- Prévoir NSG, load balancer, DNS et connectivité hybride dans la région cible (voir [VNet et sous-réseaux](../04-reseau/01-vnet-sous-reseaux.md) et [DNS](../04-reseau/06-dns.md)).

### Ce qui suit la VM au failover

| Élément | Comportement |
|---|---|
| Disques (managed) | Répliqués en continu (disques `-ASRReplica`) |
| IP privée statique | Conservée si disponible dans le sous-réseau cible |
| IP publique | Non conservée : à réattacher (script de recovery plan) |
| Extensions de VM | Non répliquées : à réinstaller |
| Capacité de calcul cible | Best effort, sauf Capacity Reservation |
| Abonnement cible | Le même par défaut, ou un autre du même tenant |

### Superviser la réplication

- Coffre > **Replicated items** : santé de réplication et RPO de chaque VM ; coffre > **Site Recovery jobs** pour les opérations.
- Rapports **ASR Job History** et **ASR Replication History** via diagnostic settings vers Log Analytics (voir [Rapports et alertes backup](07-rapports-alertes-backup.md)).

## Test failover vers un VNet isolé

- Valide le plan de DR **sans interrompre** la réplication ni la production.
- Choisir un **point de restauration** et un **VNet de test isolé** (pas le VNet de production cible, pour éviter les conflits d'IP et de noms).
- Les VM de test démarrent dans la région cible ; on vérifie applications, DNS, accès.
- Terminer par **Cleanup test failover** : supprime les VM de test ; on peut noter les observations.
- Microsoft recommande un test (DR drill) régulier, par exemple **trimestriel**.

```powershell
$rpi = Get-AzRecoveryServicesAsrReplicationProtectedItem -ProtectionContainer $pc -FriendlyName vm-web01
$job = Start-AzRecoveryServicesAsrTestFailoverJob -ReplicationProtectedItem $rpi `
  -Direction PrimaryToRecovery -AzureVMNetworkId $testVnet.Id
# ... vérifications ...
Start-AzRecoveryServicesAsrTestFailoverCleanupJob -ReplicationProtectedItem $rpi -Comment "Test OK"
```

## Failover, Commit, Re-protect

### Choisir le point de restauration

| Option | RPO | RTO | Remarque |
|---|---|---|---|
| **Latest** | Le plus faible | Plus élevé | Traite d'abord toutes les données reçues par le service |
| **Latest processed** | Faible | **Le plus faible** | Dernier point déjà traité |
| **Latest app-consistent** | Selon la fréquence app-consistent | Faible | Cohérence applicative |
| **Custom** | Au choix | — | VM unique seulement, pas dans un recovery plan |

- Option **Shut down machine before beginning failover** : arrête les VM source si possible pour limiter la perte de données (le failover continue si l'arrêt échoue).
- Le failover **n'est pas automatique** : c'est une décision humaine (ou un script).

### Après le failover

| Étape | Effet |
|---|---|
| **Change recovery point** | Essayer un autre point avant de valider |
| **Commit** | Valide le failover et **supprime tous les points de restauration** ; on ne peut plus changer de point |
| **Re-protect** | Disponible quand l'état est *Failover committed* ; réplique la VM de la région cible vers la région d'origine ; si la VM source existe encore, seuls les **deltas** sont envoyés (peut prendre des heures) |
| **Failback** | Nouveau failover vers la région d'origine, puis re-protect pour revenir au sens initial |

```powershell
$job = Start-AzRecoveryServicesAsrUnplannedFailoverJob -ReplicationProtectedItem $rpi `
  -Direction PrimaryToRecovery
Start-AzRecoveryServicesAsrCommitFailoverJob -ReplicationProtectedItem $rpi
# Re-protect : Update-AzRecoveryServicesAsrProtectionDirection -AzureToAzure ...
```

## Recovery plan ordonné

- Regroupe des VM protégées pour un **basculement coordonné** (test failover, failover, failback).
- Jusqu'à **100 instances protégées** par plan.
- Jusqu'à **7 groupes** : les groupes démarrent **séquentiellement** (groupe 1, puis 2…), les VM d'un même groupe **en parallèle**.
- Exemple : groupe 1 = contrôleurs de domaine et base de données, groupe 2 = serveurs d'application, groupe 3 = front-ends web.
- **Pre-actions / post-actions** par groupe : **scripts Azure Automation** (runbooks : attacher une IP publique, mettre à jour un DNS, ajouter au load balancer) ou **actions manuelles** (pause avec instruction).
- Un recovery plan permet aussi le **test failover** de toute l'application.

| Type de basculement d'un plan | Usage |
|---|---|
| Test failover | Exercice sans impact |
| Failover | Sinistre réel ou migration |
| Failover dans l'autre sens | Failback après re-protect |

## Tableaux de comparaison / de décision

### Azure Backup ou Site Recovery ?

| Critère | Azure Backup | Azure Site Recovery |
|---|---|---|
| Objectif | Protéger les **données** (restaurer un état passé) | Assurer la **continuité** (basculer l'application) |
| RPO typique | Heures à 1 jour (Enhanced : toutes les 4 h minimum) | Minutes (crash-consistent toutes les 5 min) |
| Rétention | Jours à années | Heures à 15 jours |
| Coffre | Même région que la VM | **Autre région** que la source |
| Corruption / suppression accidentelle | Oui | Non (la corruption est répliquée) |
| Panne régionale | Cross Region Restore (lent) | Failover (RTO faible) |

### Quelle opération ?

| Besoin | Opération |
|---|---|
| Valider le plan de DR sans impact | Test failover vers VNet isolé + Cleanup |
| Sinistre réel dans la région source | Failover (Latest processed pour le RTO minimal) |
| Choisir un point plus ancien après failover | Change recovery point (avant Commit) |
| Valider définitivement | Commit |
| Revenir dans la région d'origine | Re-protect puis failover inverse (failback) |
| Démarrer la base avant les serveurs web | Recovery plan avec groupes |
| Garder la cohérence entre plusieurs VM d'une appli | Replication group (multi-VM consistency) |

## Pièges d'examen

- Le coffre ASR doit être dans une région **différente** de la région source ; le coffre Azure Backup, lui, est dans la **même** région que la VM.
- Le **test failover** se fait dans un **VNet isolé** et se termine par **Cleanup** ; il n'interrompt pas la réplication.
- **Commit** supprime tous les points de restauration : faire *Change recovery point* avant.
- **Re-protect** n'est possible qu'après *Commit* (état *Failover committed*).
- Les **IP publiques** et les **extensions** ne suivent pas la VM : scripts de recovery plan.
- Rétention par défaut **1 jour**, maximum **15 jours** ; crash-consistent toutes les **5 minutes** ; app-consistent désactivé par défaut.
- Recovery plan : **7 groupes** maximum, séquentiels entre eux, parallèles à l'intérieur.
- Le failover n'est **jamais automatique**.
- **Custom** recovery point : une VM seule, pas pour un recovery plan.

## Questions flash

1. Où créer le Recovery Services vault pour répliquer des VM de West Europe vers North Europe ?
<details><summary>Réponse</summary>

Dans une région autre que West Europe, en pratique North Europe (la région cible).
</details>

2. Comment tester le plan de reprise sans impacter la production ?
<details><summary>Réponse</summary>

Test failover vers un VNet isolé, vérifications, puis Cleanup test failover.
</details>

3. Quelle option de point de restauration donne le RTO le plus faible ?
<details><summary>Réponse</summary>

Latest processed.
</details>

4. Après le failover, vous voulez essayer un point plus ancien. Est-ce encore possible après Commit ?
<details><summary>Réponse</summary>

Non : Commit supprime les points de restauration ; il faut utiliser Change recovery point avant de valider.
</details>

5. Quelle est la rétention par défaut des points de restauration et le maximum ?
<details><summary>Réponse</summary>

1 jour par défaut, jusqu'à 15 jours avec des managed disks.
</details>

6. À quelle fréquence sont créés les points crash-consistent ?
<details><summary>Réponse</summary>

Toutes les 5 minutes, sans possibilité de modifier.
</details>

7. Comment démarrer la base de données avant les serveurs web lors du failover ?
<details><summary>Réponse</summary>

Recovery plan : base de données dans le groupe 1, serveurs web dans un groupe suivant.
</details>

8. Après un failover, comment repartir vers la région d'origine ?
<details><summary>Réponse</summary>

Re-protect (réplication de la cible vers l'origine), puis failover dans l'autre sens (failback), puis re-protect à nouveau.
</details>

9. Quels flux réseau sortants une VM répliquée doit-elle autoriser ?
<details><summary>Réponse</summary>

HTTPS 443 vers les service tags Storage, AzureActiveDirectory, EventHub, AzureSiteRecovery et GuestAndHybridManagement.
</details>

10. Trois VM d'une application doivent avoir des points de restauration cohérents entre elles. Que configurer ?
<details><summary>Réponse</summary>

Un replication group (multi-VM consistency), jusqu'à 16 VM, port 20004 entre les VM.
</details>

## Sources

- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences Site Recovery
- https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-tutorial-enable-replication — prérequis, rôles, service tags, activation, noms `asr`
- https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-common-questions — politique, rétention 1 à 15 jours, élagage, multi-VM, coût, SLA, capacité
- https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-architecture — cache, Mobility service, crash- et app-consistent
- https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-tutorial-dr-drill — test failover vers VNet isolé et cleanup
- https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-tutorial-failover-failback — failover, options de point, commit, re-protect, failback
- https://learn.microsoft.com/en-us/azure/site-recovery/recovery-plan-overview — recovery plans, 7 groupes, 100 instances, scripts et actions manuelles
- https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-powershell — cmdlets PowerShell Azure vers Azure
