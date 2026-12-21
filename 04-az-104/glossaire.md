# Glossaire — AZ-104 Microsoft Azure Administrator

Les termes de l'examen, avec leur nom officiel en anglais. Le numéro renvoie à la [fiche topic](README.md#fiches-par-topic) qui traite le terme. Les réflexes et les chiffres sont dans la [fiche de synthèse](fiche-synthese.md) ; les dates de retrait et les anciens noms, dans sa table [Retraits et renommages](fiche-synthese.md#retraits-et-renommages).

## Identités et gouvernance

| Terme | Définition courte | Fiche |
|---|---|---|
| **Microsoft Entra ID** (ex-Azure AD) | Annuaire d'identités cloud : utilisateurs, groupes, applications, rôles Entra | 01 |
| **Entra ID Free / P1 / P2 / ID Governance** | Éditions de licence : P1 pour les groupes dynamiques et l'accès conditionnel, P2 pour PIM et Identity Protection | 01 |
| **Group-based licensing** | Licence attribuée à un groupe ; ne suit pas les groupes imbriqués | 01 |
| **Usage location** | Pays de l'utilisateur, requis pour une licence directe | 01 |
| **Dynamic group** | Groupe dont les membres sont calculés par une règle (`user.department -eq "Sales"`) ; licence P1 | 01 |
| **Role-assignable group** | Groupe auquel on peut attribuer un rôle Entra ; défini à la création, *Assigned* seulement, jamais dynamique ni imbriqué | 01 |
| **B2B collaboration** | Invitation d'utilisateurs externes (guests) dans le tenant | 01 |
| **SSPR** | Self-service password reset ; méthodes gérées dans l'Authentication methods policy (voir [Retraits](fiche-synthese.md#retraits-et-renommages)) | 01 |
| **Password writeback** | Réécriture du mot de passe réinitialisé vers AD DS on-prem (Entra Connect ou Cloud Sync) | 01 |
| **Rôle Entra** | Droits sur l'annuaire (User Administrator, Global Administrator…) | 01 |
| **Rôle Azure (RBAC)** | Droits sur les ressources Azure (Owner, Contributor, Reader, UAA…) | 01 |
| **Scope** | Portée d'une attribution : management group, abonnement, RG, ressource ; l'héritage descend | 01 |
| **Actions / NotActions / DataActions** | Opérations du plan de contrôle accordées / retirées / opérations du plan de données | 01 |
| **Deny assignment** | Refus explicite évalué avant les rôles (créé par Azure, par ex. via les deployment stacks) | 01 |
| **Elevate access** | Bascule qui donne à un Global Administrator le rôle UAA à la racine | 01 |
| **Azure Policy** | Règles de conformité appliquées aux ressources (définition, initiative, affectation) | 01 |
| **Effect** | Comportement d'une policy : Deny, Audit, Modify, Append, DeployIfNotExists, AuditIfNotExists, Disabled… | 01 |
| **Remediation task** | Tâche qui applique Modify ou DINE aux ressources existantes, via une managed identity | 01 |
| **Exclusion / Exemption** | Retrait d'une portée de l'affectation / dérogation tracée (Waiver ou Mitigated) | 01 |
| **Resource lock** | Verrou CanNotDelete ou ReadOnly sur le plan de contrôle | 01 |
| **Management group** | Conteneur d'abonnements pour appliquer RBAC et Policy à grande échelle | 01 |
| **Change directory / Transfer billing ownership** | Rattacher un abonnement à un autre tenant (RBAC, rôles custom, identités managées à refaire) / changer le compte qui paie (le tenant reste) | 01 |
| **Quota** | Limite de ressources (vCPU par région…) relevée par une demande d'augmentation | 01 |
| **Budget** | Seuil de coût avec alertes (réelles ou prévues) ; n'arrête rien seul | 01 |
| **Azure Advisor** | Recommandations de coût, sécurité, fiabilité, performance, excellence opérationnelle | 01 |

## Stockage

| Terme | Définition courte | Fiche |
|---|---|---|
| **LRS / ZRS / GRS / GZRS** | 3 copies dans un datacenter / sur 3 zones / + 3 copies dans la région appairée / zones + région appairée | 02 |
| **RA-GRS / RA-GZRS** | Variantes avec lecture permanente du secondaire | 02 |
| **Customer-managed failover** | Bascule vers le secondaire : non planifié (le compte devient LRS) ou planifié (géo conservé) | 02 |
| **Access tier** | Hot, Cool (30 j), Cold (90 j), Archive (180 j, hors ligne) | 02 |
| **Rehydration** | Sortie d'Archive vers un niveau en ligne : Standard jusqu'à 15 h, High < 1 h | 02 |
| **Lifecycle management** | Règles JSON qui changent de niveau ou suppriment des blobs selon leur âge | 02 |
| **SAS** | Shared access signature : URL signée et limitée dans le temps | 02 |
| **Account / Service / User delegation SAS** | Signé par la clé, plusieurs services / signé par la clé, un service / signé avec Entra, 7 j max, pour Blob/ADLS, Queue, Table et Files (ces trois derniers avec une version de signature ≥ 2025-07-05) | 02 |
| **Stored access policy** | Politique côté conteneur qui permet de révoquer un service SAS (5 max) | 02 |
| **Shared Key** | Accès par clé de compte ; désactivable (`allowSharedKeyAccess=false`) | 02 |
| **Object replication** | Copie asynchrone de blobs entre comptes (versioning + change feed requis) | 02 |
| **Soft delete** | Rétention des blobs, conteneurs ou partages supprimés (1 à 365 j) | 02 |
| **Versioning** | Conservation automatique des versions précédentes d'un blob | 02 |
| **Snapshot** | Copie en lecture seule à un instant donné (blob ou partage) | 02 |
| **Encryption scope** | Clé de chiffrement propre à un conteneur ou un blob | 02 |
| **Infrastructure encryption** | Second chiffrement au niveau de l'infrastructure, activable seulement à la création | 02 |
| **CMK** | Customer-managed key, stockée dans Key Vault | 02 |
| **Azure Files** | Partages SMB/NFS managés ; identité via AD DS, Entra Domain Services ou Entra Kerberos | 02 |
| **AzCopy** | Outil en ligne de commande de copie (`copy`, `sync`) | 02 |
| **Storage Explorer** | Application de bureau pour parcourir et gérer le stockage | 02 |
| **Virtual network rule** | Règle du pare-feu de stockage qui autorise un sous-réseau doté d'un service endpoint (400 par compte) | 02 |
| **Trusted Microsoft services** | Exception du pare-feu de stockage pour certains services Azure | 02 |
| **Resource instance rule** | Exception du pare-feu pour une instance précise d'un service Azure | 02 |

## Compute

| Terme | Définition courte | Fiche |
|---|---|---|
| **ARM template** | Fichier JSON déclaratif de déploiement (parameters, variables, resources, outputs) | 03 |
| **Bicep** | Langage déclaratif compilé en ARM ; `decompile` pour convertir un template ARM | 03 |
| **Incremental / Complete mode** | Ajoute ou met à jour / supprime aussi ce qui n'est pas dans le template | 03 |
| **Deployment stack** | Groupe de ressources gérées ensemble, qui remplace le mode Complete | 03 |
| **Availability set** | Répartition des VM sur des fault domains et update domains (99,95 %) | 03 |
| **Fault domain / Update domain** | Rack physique commun / groupe redémarré ensemble lors d'une maintenance | 03 |
| **Availability zone** | Datacenter physiquement séparé dans une région (99,99 %) | 03 |
| **VMSS** | Virtual Machine Scale Set, en orchestration Uniform ou Flexible | 03 |
| **Encryption at host** | Chiffrement des disques temporaires et des caches sur l'hôte | 03 |
| **ADE** | Azure Disk Encryption (BitLocker/dm-crypt dans la VM), en fin de vie (voir [Retraits](fiche-synthese.md#retraits-et-renommages)) | 03 |
| **Trusted Launch** | Type de sécurité par défaut des VM Gen2 (Secure Boot, vTPM) ; sauvegarde en politique Enhanced, ou Standard seulement via CLI, PowerShell ou REST récents | 03 |
| **Managed disk types** | Standard HDD, Standard SSD, Premium SSD, Premium SSD v2, Ultra Disk | 03 |
| **Azure Resource Mover** | Déplacement de ressources entre régions | 03 |
| **Spot VM** | VM à prix réduit sur capacité inutilisée, évincée avec 30 s de préavis, sans SLA | 03 |
| **Host caching** | Cache du disque sur l'hôte : ReadWrite (OS), ReadOnly (données), None | 03 |
| **Shared disk** | Disque managé attaché à plusieurs VM d'un cluster (`maxShares`) | 03 |
| **ACR** | Azure Container Registry (Basic, Standard, Premium) ; rôles AcrPull et AcrPush | 03 |
| **ACI** | Azure Container Instances : conteneurs à la demande en container groups ; restart policy | 03 |
| **Container Apps** | Conteneurs serverless avec révisions et règles de scale KEDA, scale to zero (pas avec les règles CPU ou mémoire) | 03 |
| **App Service plan** | Ressources de calcul d'une ou plusieurs web apps (Free, Shared, Basic, Standard, Premium, Isolated) | 03 |
| **Scale up / Scale out** | Changer de niveau / ajouter des instances | 03 |
| **Deployment slot** | Environnement live de l'app (staging) qu'on échange avec la production (swap) | 03 |
| **Slot setting (sticky)** | App setting qui reste attaché au slot lors d'un swap | 03 |
| **App Service backup** | Sauvegarde automatique (toutes les heures, non configurable) ou custom vers un compte de stockage : 2 h minimum entre deux, au plus 12 par jour, tous niveaux | 03 |
| **App Service Managed Certificate** | Certificat TLS gratuit géré par Azure pour un domaine personnalisé | 03 |
| **VNet integration** | Accès **sortant** d'une app vers un VNet | 03 |
| **Access restrictions** | Règles d'autorisation ou de refus du trafic entrant d'une app | 03 |

## Réseau

| Terme | Définition courte | Fiche |
|---|---|---|
| **VNet / subnet** | Réseau privé et ses sous-réseaux (5 adresses réservées par sous-réseau) | 04 |
| **Subnet delegation** | Réservation d'un sous-réseau pour un service PaaS | 04 |
| **VNet peering** | Connexion entre deux VNets (régionale ou globale), non transitive | 04 |
| **Gateway transit** | Partage de la passerelle VPN/ExpressRoute du hub avec les spokes | 04 |
| **Allow forwarded traffic** | Accepter le trafic relayé par une NVA du VNet distant | 04 |
| **Public IP (Standard)** | IP publique statique, zone-redundant par défaut dans les régions à zones, fermée par défaut à l'entrée ; Basic retiré | 04 |
| **System route / UDR** | Route créée par Azure / route définie par l'utilisateur dans une route table | 04 |
| **Next hop type** | Virtual appliance, Virtual network gateway, VirtualNetwork, Internet, None | 04 |
| **NVA** | Network virtual appliance : VM pare-feu ou routeur (IP forwarding activé) | 04 |
| **NSG** | Network security group : règles de filtrage L4 avec priorités | 04 |
| **ASG** | Application security group : regroupement logique de NIC (du même VNet) utilisé dans les règles NSG ; jusqu'à 10 ASG en source ou en destination d'une règle | 04 |
| **Service tag** | Groupe d'IP d'un service Azure (Internet, VirtualNetwork, AzureLoadBalancer, Storage…) | 04 |
| **Azure Bastion** | Accès RDP/SSH par le navigateur sans IP publique (Developer, Basic, Standard, Premium) ; SKU par défaut : Standard | 04 |
| **Service endpoint** | Route optimisée du sous-réseau vers l'IP publique d'un PaaS ; Storage : `Microsoft.Storage` (même région) ou `Microsoft.Storage.Global` (toutes régions) | 04 |
| **Service endpoint policy** | Filtre les comptes de stockage joignables via service endpoint | 04 |
| **Private endpoint** | NIC avec une IP privée qui représente un service PaaS dans le VNet | 04 |
| **Private DNS zone** | Zone DNS privée (`privatelink.*` ou interne) liée à des VNets ; autoregistration sur une seule zone par VNet, enregistrement supprimé quand la VM est supprimée ou arrêtée | 04 |
| **DNS Private Resolver** | Résolution DNS hybride (on-prem ↔ zones privées) par endpoints entrants et sortants | 04 |
| **Alias record** | Enregistrement DNS qui pointe vers une ressource Azure ; possible à l'apex | 04 |
| **Load Balancer (Standard)** | Répartiteur L4 public ou interne : frontend, backend pool, health probe, rules | 04 |
| **Inbound NAT rule / Outbound rule** | Redirection d'un port vers une VM / SNAT sortant via le LB | 04 |
| **HA ports** | Règle d'équilibrage sur tous les ports (LB interne Standard) | 04 |
| **NAT gateway** | Sortie Internet explicite recommandée pour les sous-réseaux privés | 04 |
| **Default outbound access** | Accès Internet implicite, désactivé par défaut pour les nouveaux VNets (voir [Retraits](fiche-synthese.md#retraits-et-renommages)) | 04 |
| **Virtual Network Manager** | Gestion centralisée de la connectivité et des security admin rules | 04 |
| **Network Watcher** | Outils de diagnostic réseau : IP flow verify, NSG diagnostics, Next hop, Connection troubleshoot, Connection monitor, packet capture, VNet flow logs | 04 |
| **IP flow verify / Next hop** | Ce flux passe-t-il, et par quelle règle NSG ? / Où part ce paquet, par quelle route ? | 04 |
| **VNet flow logs** | Journal des flux d'un VNet (remplace les NSG flow logs), analysé par Traffic analytics | 04 |

## Monitoring et sauvegarde

| Terme | Définition courte | Fiche |
|---|---|---|
| **Platform metrics** | Métriques collectées automatiquement, gardées 93 j | 05 |
| **Activity log** | Journal des opérations du plan de contrôle (90 j) | 05 |
| **Resource logs** | Logs du plan de données d'une ressource ; nécessitent un diagnostic setting | 05 |
| **Diagnostic setting** | Envoi des logs et métriques vers Log Analytics, Storage, Event Hubs ou un partenaire | 05 |
| **Log Analytics workspace** | Stockage des logs interrogeable en KQL | 05 |
| **AMA / DCR** | Azure Monitor Agent / Data collection rule qui définit quoi collecter | 05 |
| **KQL** | Kusto Query Language : `where`, `summarize`, `bin`, `project`, `extend`, `join`, `render` | 05 |
| **Alert rule** | Condition (metric, log search, activity log) qui déclenche une alerte | 05 |
| **Heartbeat** | Signal envoyé chaque minute par AMA ; VM muette = pas de heartbeat depuis 15 min (fenêtre d'évaluation plus longue que ce seuil) | 05 |
| **Action group** | Qui prévenir et quoi lancer : e-mail, SMS, webhook, Logic App, Function, runbook, ITSM | 05 |
| **Alert processing rule** | Supprimer ou enrichir les alertes déclenchées (maintenance, ajout d'action groups) | 05 |
| **Insights** | Vues prêtes à l'emploi : VM, Storage, Network, Container insights | 05 |
| **Connection Monitor** | Surveillance continue de la connectivité entre points, avec alertes (outil Network Watcher : fiche 04) | 05 |
| **Recovery Services vault** | Coffre pour VM, SQL/SAP HANA en VM, Azure Files, MARS, ASR | 05 |
| **Backup vault** | Coffre pour disques, blobs, PostgreSQL flexible, AKS, ADLS | 05 |
| **Backup policy (Standard / Enhanced)** | Fréquence et rétention ; Enhanced : toutes les 4 à 24 h, obligatoire pour Premium SSD v2 et Ultra Disk, Trusted Launch depuis le portail | 05 |
| **Instant restore** | Restauration depuis les snapshots locaux (tier snapshot) | 05 |
| **Cross Region Restore** | Restauration dans la région secondaire d'un coffre GRS | 05 |
| **Staging storage account** | Compte qui reçoit le template ARM et les VHD d'un *Restore disks* (région secondaire pour CRR ; ZRS accepté) | 05 |
| **Immutable vault / MUA** | Coffre dont les points ne peuvent pas être supprimés avant expiration / autorisation multi-utilisateur via Resource Guard | 05 |
| **File Recovery** | Montage d'un point de récupération pour restaurer des fichiers isolés | 05 |
| **Azure Site Recovery** | Réplication de VM vers une autre région, avec test failover, failover, commit, re-protect ; SLA de RTO d'1 h | 05 |
| **MARS agent** | Agent Windows qui sauvegarde fichiers, dossiers et system state vers un Recovery Services vault | 05 |
| **Table plan** | Plan d'une table Log Analytics : Analytics, Basic ou Auxiliary | 05 |
| **Recovery plan** | Ordre de basculement de plusieurs VM, avec scripts et actions manuelles | 05 |
| **Resiliency** (ex-Backup center, ex-Business Continuity Center) | Hub de supervision des sauvegardes et de la réplication | 05 |
