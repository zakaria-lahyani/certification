# Azure Site Recovery : concevoir la reprise des VMs — AZ-305

> Fiche détaillée du sujet « Site Recovery » de la mind map de [03 — Continuité d'activité](../03-continuite.md). Domaine officiel : **Design business continuity solutions (15–20 %)**, compétences « Recommend a recovery solution for Azure and hybrid workloads that meets recovery objectives » et « Recommend a backup and recovery solution for compute ».

## L'essentiel en 5 lignes

- **Principe** : ASR **réplique en continu** des machines vers une autre région (ou vers Azure) et orchestre la bascule. C'est le DR du compute IaaS.
- **Azure vers Azure** : points crash-consistent toutes les **5 minutes**, cache dans la région source, coffre dans la **région cible**.
- **VMware et serveurs physiques** : appliance de réplication **modernisée** + Mobility service ; le configuration server classique n'est plus pris en charge depuis mars 2026.
- **Recovery plans** : groupes basculés **dans l'ordre**, avec scripts, runbooks et pauses manuelles ; le même plan sert au test, à la bascule et au retour.
- **Test failover** dans un VNet isolé, sans toucher la production. **SLA de RTO : 1 heure**, hors scripts et actions manuelles ; aucun RPO garanti.

## Réplication Azure vers Azure (A2A)

### Architecture de réplication

| Élément | Rôle | Point de conception |
|---|---|---|
| Recovery Services vault | Orchestration, politiques, points de récupération | À créer dans la **région cible** ; sa redondance de stockage n'est **pas** utilisée par ASR |
| Mobility service (extension) | Capture les écritures disque | Installé automatiquement ; activer la **mise à jour automatique**, sinon un agent de plus de 4 versions de retard désactive la réplication |
| Compte de stockage cache | Tampon des écritures dans la région **source** | Utiliser un compte **ZRS** (jamais GRS) |
| Ressources cibles | Groupe de ressources, VNet, disques répliqués | Créés par défaut avec le suffixe `asr` ; disques nommés `-ASRReplica` |
| Politique de réplication | Rétention et fréquence app-consistent | Par défaut : rétention 1 jour, snapshots app-consistent **désactivés** |

Flux réseau : **sortant uniquement** (HTTPS 443) depuis les VMs sources vers les endpoints ASR et le stockage. Aucune ouverture entrante n'est nécessaire.

### Points de récupération

- **Crash-consistent** : générés toutes les **5 minutes**, fréquence **non modifiable**. Équivalent d'une coupure de courant : les données disque sont là, la mémoire non.
- **App-consistent** : snapshots VSS (copy-only, n'interfère pas avec les sauvegardes SQL) à une fréquence configurable en heures, **1 heure au minimum**, désactivés par défaut. Ils sont nécessaires pour SQL Server ou Exchange sans procédure de récupération applicative.
- **Rétention** : 1 jour par défaut, **15 jours au maximum** avec des disques managés (3 jours avec des disques non managés). Au-delà de 2 heures, ASR élague les points (1 par heure, puis 1 toutes les 2 ou 4 heures selon la rétention).
- **Cohérence multi-VM** : une **replication group** (jusqu'à **16 VMs**) fournit des points communs à plusieurs VMs (application distribuée), via le port **20004** entre les VMs. Impact de performance : à réserver aux applications qui l'exigent ; une VM d'un groupe ne peut pas basculer seule.
- **Coût** : aucun compute n'est payé dans la région cible avant la bascule (stockage des réplicas et licence par instance seulement), d'où un profil warm ou pilot light économique.

### Choix du point au moment de la bascule

| Point | RPO | RTO | Usage |
|---|---|---|---|
| Latest | Le plus faible (traite toutes les données reçues) | Le plus long | Perte de données minimale |
| Latest processed | Faible | Faible | Choix par défaut pour un RTO court |
| Latest app-consistent | Plus élevé | Faible | Applications transactionnelles |
| Latest multi-VM processed / app-consistent | Selon le type | Faible | VMs d'une replication group |
| Custom | Au choix | Faible | Revenir avant une corruption |

### Matrice de prise en charge (points de conception)

- DR **entre deux régions quelconques**, éventuellement restreinte à un cluster géographique. Le multi-abonnement est possible dans le **même tenant Entra ID**.
- **Azure CLI non pris en charge** pour A2A : portail, PowerShell ou REST.
- Disques : Premium SSD v2 et Ultra Disk pris en charge (avec High Churn ; réplique en Premium_LRS par défaut). Disques **ZRS** source pris en charge pour la DR régionale, mais pas en zone-to-zone. Disques OS **éphémères non pris en charge**.
- Débit : churn normal jusqu'à **54 Mo/s par VM** ; **High Churn** jusqu'à 100 Mo/s, et jusqu'à 500 Mo/s par VM (250 Mo/s par disque) pour les configurations éligibles.
- **Confidential VMs non prises en charge** ; Trusted Launch prise en charge avec restrictions.
- Disques partagés et clusters WSFC pris en charge (cas des clusters SQL ou de fichiers).

### Bonnes pratiques de conception

- **Capacity reservation** dans la région cible pour garantir la capacité de bascule. Le SLA ASR ne verse de crédit que si la capacité secondaire est disponible.
- **Network mapping** cohérent entre VNets source et cible ; prévoir DNS et adresses IP (conservation possible si le plan d'adressage cible le permet).
- Pour les bases, préférer la réplication native (SQL Always On, failover groups) et réserver ASR aux tiers applicatifs. ASR s'intègre avec SQL Always On et Traffic Manager.
- Exercices de DR **trimestriels ou semestriels**.

### Zone vers zone

ASR peut répliquer d'une availability zone à une autre **dans la même région** (Ultra Disk inclus, disques ZRS exclus). Usage : contraintes de résidence qui interdisent une autre région, ou VM non conçue pour la HA multi-zone. Cette option **ne protège pas** d'une panne régionale. Si l'application peut s'exécuter en plusieurs instances, préférer une vraie HA multi-zones (voir [06 — HA](06-ha.md)).

## Protéger VMware, Hyper-V et serveurs physiques

### Composants de l'architecture modernisée (VMware et physique)

| Composant | Rôle |
|---|---|
| Appliance de réplication Azure Site Recovery (VM on-premises) | Regroupe proxy, process server (cache, compression, chiffrement), serveur de re-protection, découverte |
| Mobility service | Agent sur **chaque** VM VMware ou serveur physique protégé, capture les écritures |
| Recovery Services vault | Coffre **dédié** : utiliser un **nouveau** coffre pour l'architecture modernisée |
| Disques managés cibles | Reçoivent les données répliquées dans Azure |

### Caractéristiques

- Rétention maximale des points de récupération : **15 jours**.
- Snapshots app-consistent : toutes les **1 à 12 heures**.
- Transport : internet ou ExpressRoute (peering Microsoft). Un VPN site à site n'est utilisable qu'avec des **private endpoints**.
- **Classique retiré** : l'architecture classique (configuration server) n'est plus prise en charge depuis **mars 2026**, et l'activation de nouvelles réplications y est bloquée depuis le 31 janvier 2026. À l'examen, toute réponse fondée sur le configuration server est obsolète.

### Hyper-V et serveurs physiques

- **Hyper-V vers Azure** : avec ou sans System Center VMM, via le Microsoft Azure Site Recovery Provider et l'agent Recovery Services sur les hôtes. Fréquence de réplication jusqu'à **30 secondes**.
- **Serveurs physiques** : même principe que VMware (Mobility service). Le retour se fait vers une **VM VMware**, pas vers un serveur physique.
- ASR protège aussi des VMs **AWS Windows** et Azure Stack Hub (cas rares à l'examen).

### Bascule et retour (failback) on-premises

1. **Failover** vers Azure : les VMs Azure sont créées à partir du point choisi.
2. **Commit** une fois les VMs validées.
3. **Re-protect** : réplication inverse d'Azure vers on-premises (serveur de re-protection de l'appliance).
4. **Planned failover** vers on-premises : **aucune perte de données** (synchronisation avant bascule).
5. **Re-enable replication** vers Azure.

## Orchestrer la bascule avec les recovery plans

### Contenu d'un plan

- Jusqu'à **100 instances protégées** par plan.
- **Groupes** ordonnés (jusqu'à 7) : le groupe 1 bascule avant le groupe 2 ; à l'intérieur d'un groupe, les machines basculent **en parallèle**.
- **Actions** avant ou après chaque groupe : scripts, **runbooks Azure Automation** (modifier le DNS, attacher une IP publique, reconfigurer un load balancer) et **pauses manuelles** (validation humaine).
- Un même plan sert au **test failover**, au **failover** et au **failback**.

### Exemple d'ordonnancement (trois tiers)

| Groupe | Contenu | Action post-groupe |
|---|---|---|
| 1 | Contrôleurs de domaine / DNS | Runbook : vérifier la résolution |
| 2 | VMs SQL Server (si non couvertes par Always On) | Pause manuelle : contrôle de l'intégrité des bases |
| 3 | Serveurs applicatifs | Runbook : mise à jour des chaînes de connexion |
| 4 | Serveurs web | Runbook : bascule Traffic Manager ou Front Door |

Cet ordre suit la règle du WAF : **bases avant applications**, dépendances avant consommateurs.

### Rôles RBAC

| Rôle | Peut |
|---|---|
| Site Recovery Contributor | Gérer la réplication et les bascules, sans créer ni supprimer le coffre ni attribuer d'accès |
| Site Recovery Operator | Lancer et gérer bascules et failback, sans configurer la réplication |
| Site Recovery Reader | Consulter l'état |

Pour activer la réplication A2A, il faut aussi des droits sur les ressources cibles (par exemple Virtual Machine Contributor sur le groupe de ressources cible et des droits réseau sur le VNet cible).

## Tester le DR sans impact : le test failover

### Principe

- Crée les VMs dans un **VNet de test isolé** (sans connectivité vers la production), à partir d'un point de récupération choisi.
- La **réplication continue** pendant le test : RPO et protection inchangés.
- Ensuite, **cleanup** (nettoyage) : les VMs de test sont supprimées et une note de test est enregistrée.
- La durée du job de test failover donne le RTO réel d'un recovery plan.

### Ce qu'un test valide

| Objet | Vérifié par le test failover ? |
|---|---|
| Démarrage des VMs et cohérence des données | Oui |
| Ordre du recovery plan, scripts et runbooks | Oui |
| RTO technique de la bascule | Oui, approximativement |
| Capacité réelle de la région cible à pleine charge | Non (sauf capacity reservation) |
| Bascule DNS et trafic utilisateur réel | Non, le VNet est isolé |
| Failback | Non, à tester séparément |

### Fréquence

La documentation recommande un test **au moins chaque trimestre** (exercices trimestriels ou semestriels selon la page de fiabilité). Un test est aussi pertinent après chaque changement d'architecture.

## SLA et positionnement face aux autres outils

### SLA d'ASR

- **Disponibilité du service** ASR (capacité à lancer la bascule ; nouvelle tentative possible toutes les 30 minutes).
- **RTO** : **1 heure** (« Site Recovery has an RTO SLA of one hour », FAQ Azure-to-Azure), mesuré du déclenchement à la VM démarrée ; la plupart des bascules prennent quelques minutes. Les actions manuelles et scripts sont **exclus**, et un crédit n'est dû que si la capacité de la région cible était disponible.
- La capacité de bascule est fournie au mieux (*best effort*, adossée à ce SLA d'1 h) : pour la **garantir**, réserver la capacité (capacity reservation).
- Aucun **RPO** garanti par le SLA.

### ASR, Azure Backup ou migration ?

| Critère | Azure Site Recovery | Azure Backup | Azure Catalyst (ex-Azure Migrate) |
|---|---|---|---|
| Objectif | DR : reprendre ailleurs rapidement | Restaurer dans le temps | Déplacer définitivement |
| RPO | Secondes à minutes | 4 h (Enhanced) à 24 h (Standard) | Non applicable |
| RTO | Minutes (SLA : 1 h) | Heures | Non applicable |
| Rétention | Jours (1 jour par défaut, 15 jours max) | Jusqu'à 99 ans | Non applicable |
| Protège contre ransomware / suppression | Partiellement (points anciens courts) | Oui (soft delete, immuable, MUA) | Non |
| Région cible | Autre région ou autre zone | Même région (CRR vers la région appairée en lecture) | Azure |

Les deux sont **complémentaires** : ASR pour la reprise régionale, Azure Backup pour la rétention et la cyber-résilience. Pour une migration ponctuelle, voir [02 — Azure Migrate](../05-infra-migration-reseau/02-azure-migrate.md). Azure Migrate s'appelle **Azure Catalyst** depuis **novembre 2026** ; les projets existants continuent de fonctionner.

## Commandes de mise en œuvre (approfondissement)

A2A s'automatise en PowerShell, REST ou portail (pas en Azure CLI). Le coffre, lui, se crée avec `az backup vault create`.

```bash
# Un Recovery Services vault se crée avec le groupe de commandes az backup (région cible)
az backup vault create \
  --resource-group rg-dr \
  --name rsv-dr-northeurope \
  --location northeurope
```

```powershell
# Contexte du coffre (A2A : PowerShell ou portail, pas Azure CLI)
$vault = Get-AzRecoveryServicesVault -Name "rsv-dr-northeurope" -ResourceGroupName "rg-dr"
Set-AzRecoveryServicesAsrVaultContext -Vault $vault
$rp = Get-AzRecoveryServicesAsrRecoveryPlan -Name "rp-orderplatform"

# Exercice : test failover dans un VNet isolé, puis nettoyage
$testVnetId = "/subscriptions/<sub>/resourceGroups/rg-dr/providers/Microsoft.Network/virtualNetworks/vnet-dr-test"
Start-AzRecoveryServicesAsrTestFailoverJob -RecoveryPlan $rp -Direction PrimaryToRecovery -AzureVMNetworkId $testVnetId
Start-AzRecoveryServicesAsrTestFailoverCleanupJob -RecoveryPlan $rp -Comment "Exercice DR T1 validé"

# Bascule réelle (panne de la région primaire)
$job = Start-AzRecoveryServicesAsrUnplannedFailoverJob -RecoveryPlan $rp -Direction PrimaryToRecovery

# Après validation : valider la bascule puis re-protéger dans l'autre sens
Start-AzRecoveryServicesAsrCommitFailoverJob -RecoveryPlan $rp
Update-AzRecoveryServicesAsrProtectionDirection -RecoveryPlan $rp -Direction RecoveryToPrimary
```

## Tableaux de comparaison / de décision

### Quel scénario ASR ?

| Source | Cible | Architecture | Remarque |
|---|---|---|---|
| VM Azure | Autre région Azure | A2A | Cas principal de l'examen |
| VM Azure | Autre zone, même région | Zone-to-zone | Résidence stricte ; ne couvre pas la panne régionale |
| VM VMware | Azure | Appliance modernisée + Mobility service | Retour vers VMware |
| Serveur physique | Azure | Appliance modernisée + Mobility service | Retour vers une VM VMware seulement |
| VM Hyper-V | Azure | Provider + agent Recovery Services (avec ou sans VMM) | Réplication jusqu'à 30 s |
| Confidential VM | Autre région | Non pris en charge | Redéploiement + sauvegarde |

### Arbre de décision : compute IaaS

1. La charge est-elle **stateless** et redéployable par IaC ? → Multi-zones (HA) + redéploiement ou active-active multi-région ; ASR inutile.
2. VM **stateful** ou application héritée, RTO de quelques heures, autre région ? → **ASR A2A** + recovery plan.
3. Contrainte de résidence **dans une seule région** ? → ASR **zone-to-zone**.
4. Exigence de **rétention** ou de protection ransomware ? → Ajouter **Azure Backup** (voir [03 — Azure Backup](03-azure-backup.md)).
5. Base de données dans la VM ? → Préférer la réplication native (Always On) et réserver ASR aux tiers applicatifs.

## Pièges d'examen

- Proposer Azure Backup pour un RTO d'une heure dans une autre région : c'est ASR. Azure Backup restaure dans le temps, et CRR ne vise que la région appairée.
- Placer le Recovery Services vault dans la **région source** : il doit être dans la **région cible** pour rester disponible pendant la panne.
- Utiliser un compte cache **GRS** : la recommandation est ZRS, la géo-redondance du cache n'apporte rien.
- Croire que la fréquence des points crash-consistent (5 min) est modifiable : elle ne l'est pas. Seule la fréquence app-consistent l'est.
- Recommander le **configuration server** classique pour VMware : obsolète depuis mars 2026, il faut l'appliance modernisée.
- Penser que le test failover interrompt la réplication ou touche la production : non, VNet isolé et réplication continue.
- Oublier que le SLA ASR exclut les scripts et actions manuelles du recovery plan.
- Choisir ASR pour des **Confidential VMs** : non pris en charge.
- Automatiser A2A avec **Azure CLI** : non pris en charge, utiliser PowerShell, REST ou le portail.
- Failback d'un serveur **physique** vers du physique : impossible, le retour se fait vers une VM VMware.

## Questions flash

1. Où placer le Recovery Services vault pour protéger des VMs de West Europe vers North Europe ?
<details><summary>Réponse</summary>

En North Europe, la région cible, pour qu'il reste accessible si West Europe tombe.
</details>

2. À quelle fréquence ASR A2A crée-t-il des points crash-consistent, et peut-on la modifier ?
<details><summary>Réponse</summary>

Toutes les 5 minutes, et non, ce n'est pas modifiable.
</details>

3. Quel point de récupération choisir pour minimiser le RTO ?
<details><summary>Réponse</summary>

Latest processed : il est déjà traité, donc la bascule est rapide. Latest minimise le RPO mais allonge le RTO.
</details>

4. Comment obtenir des points cohérents entre une VM applicative et sa VM de base de données ?
<details><summary>Réponse</summary>

Les placer dans une même replication group (cohérence multi-VM, port 20004), en acceptant l'impact de performance.
</details>

5. Combien d'instances protégées un recovery plan peut-il contenir, et comment s'enchaînent les groupes ?
<details><summary>Réponse</summary>

Jusqu'à 100. Les groupes basculent dans l'ordre et les machines d'un même groupe en parallèle.
</details>

6. Que fait un test failover sur la réplication en cours ?
<details><summary>Réponse</summary>

Rien : la réplication continue. Les VMs de test sont créées dans un VNet isolé puis supprimées au cleanup.
</details>

7. Quelle architecture ASR utiliser pour protéger des VMs VMware en 2026 ?
<details><summary>Réponse</summary>

L'appliance de réplication modernisée avec le Mobility service sur chaque VM, dans un nouveau coffre. L'architecture classique n'est plus prise en charge depuis mars 2026.
</details>

8. Quelle est la rétention maximale des points de récupération en architecture modernisée VMware ?
<details><summary>Réponse</summary>

15 jours.
</details>

9. Que garantit le SLA ASR et qu'exclut-il ?
<details><summary>Réponse</summary>

Un RTO d'1 heure, mesuré du déclenchement de la bascule à la VM démarrée. Il exclut les actions manuelles et les scripts, et ne verse rien si la capacité cible n'était pas disponible. Aucun RPO n'est garanti.
</details>

10. Une entreprise doit rester dans une seule région pour des raisons réglementaires, avec une VM héritée non clusterisable. Quelle option ASR ?
<details><summary>Réponse</summary>

La réplication zone-to-zone, qui protège contre la perte d'une zone mais pas d'une région.
</details>

## Points non confirmés

- Le SLA de RTO d'1 heure est cité par la FAQ Azure-to-Azure. Le document SLA lui-même n'a pas pu être consulté pour confirmer que la même valeur s'applique au scénario on-premises → Azure.
- Le jour exact de fin de l'architecture classique varie selon les passages de la page de migration (15 ou 30 mars 2026) ; le mois, lui, est constant.

## Sources

- https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-common-questions — SLA de RTO d'1 heure, rétention 15 jours, app-consistent toutes les heures au minimum, replication group de 16 VMs, 7 groupes par recovery plan, capacity reservation
- https://learn.microsoft.com/en-us/azure/migrate/whats-new — « Azure Migrate is now Azure Catalyst » (mise à jour de novembre 2026)
- https://learn.microsoft.com/en-us/azure/site-recovery/site-recovery-overview — scénarios pris en charge, High Churn, Hyper-V 30 s, planned failover sans perte, recovery plans, intégrations
- https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-architecture — cache storage, ressources cibles suffixées, politique par défaut, points crash-consistent 5 min, cohérence multi-VM port 20004
- https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-support-matrix — régions, tenant, CLI non pris en charge, disques, churn, Confidential VMs
- https://learn.microsoft.com/en-us/azure/site-recovery/vmware-azure-architecture-modernized — appliance de réplication, rétention 15 jours, app-consistent 1 à 12 h, failback
- https://learn.microsoft.com/en-us/azure/site-recovery/move-from-classic-to-modernized-vmware-disaster-recovery — fin de prise en charge de l'architecture classique (mars 2026)
- https://learn.microsoft.com/en-us/azure/site-recovery/recovery-plan-overview — 100 instances, groupes, scripts, runbooks, pauses manuelles, fréquence de test
- https://learn.microsoft.com/en-us/azure/reliability/reliability-site-recovery — coffre en région cible, cache ZRS, capacity reservation, mise à jour de l'agent, périmètre du SLA
- https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-how-to-enable-zone-to-zone-disaster-recovery — réplication entre zones d'une même région
- https://azure.microsoft.com/en-us/products/catalyst — nouveau nom d'Azure Migrate
