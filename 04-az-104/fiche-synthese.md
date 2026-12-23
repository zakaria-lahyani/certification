# Fiche de synthèse — AZ-104 Microsoft Azure Administrator (à relire à J-2)

> Le condensé des 5 [fiches topics](README.md#fiches-par-topic). Compétences évaluées au 17 avril 2026, toujours valables d'après le guide vérifié le 20 déc. 2026.
> À relire avec ta fiche d'erreurs ([suivi.md](suivi.md)). L'examen est **en anglais** : les noms officiels, les libellés du portail et les commandes sont laissés en anglais.
> En cas de doute sur un chiffre, la fiche topic fait foi (section « Chiffres à connaître »).

## Les principes en une page

| Topic | Le principe | L'image à retenir |
|---|---|---|
| [1. Identités et gouvernance](topics/01-identites-gouvernance.md) | Entra ID dit qui est qui, RBAC qui peut faire quoi et où, Policy et locks ce qui est permis, budgets ce que ça coûte. | Un immeuble de bureaux : Entra ID est l'accueil qui délivre les badges, RBAC les droits par étage (ils descendent), Policy le règlement intérieur, le lock un scellé sur le mobilier (CanNotDelete = modifier mais pas jeter, ReadOnly = ne rien toucher) que même le directeur doit retirer, le plan de données continuant, le budget un compteur qui sonne mais ne coupe jamais le courant. |
| [2. Stockage](topics/02-stockage.md) | Un compte de stockage se règle sur trois axes : qui entre (réseau, identité, SAS), combien de copies (redondance), combien de temps garder (niveaux, protection). | Un immeuble de coffres : le pare-feu est le portier (il regarde l'adresse, pas le badge), la clé du compte le passe-partout, le SAS un badge visiteur daté ; les copies sont rangées dans la même pièce (LRS), dans trois bâtiments du quartier (ZRS) ou dans une autre ville (GRS). |
| [3. Compute](topics/03-compute.md) | Prendre le service le moins cher qui coche toutes les exigences, et savoir ce qui se modifie après création ou impose de recréer. | Un hôtel : ARM/Bicep est le bon de réservation, la VM une maison qu'on entretient soi-même, le VMSS un lotissement, ACI une chambre louée telle quelle à la seconde, Container Apps des chambres qui ouvrent quand des clients arrivent, App Service une suite dont la gamme fixe les services inclus, ACR la bagagerie. |
| [4. Réseau virtuel](topics/04-reseau.md) | Chaque paquet suit trois décisions : le **DNS** choisit l'IP, la **route** choisit le chemin, le **NSG** autorise ou refuse le passage. | Le VNet est une ville privée : les sous-réseaux sont ses quartiers, les UDR des déviations, les NSG des vigiles (en entrant, quartier puis appartement ; en sortant, l'inverse), le peering un pont jamais plus loin que la ville d'en face. |
| [5. Monitoring et sauvegarde](topics/05-monitoring-sauvegarde.md) | Surveiller, c'est savoir et être prévenu (métriques, logs, alertes) ; protéger, c'est revenir en arrière (Backup) ou continuer ailleurs (Site Recovery). | Azure Monitor est le tableau de bord et l'alarme de la voiture, Azure Backup l'assurance qui la répare, Site Recovery la voiture de remplacement garée dans une autre ville. |

## Les réflexes « si la question dit X → réponds Y »

### Identités et gouvernance (20–25 %)
| La question dit… | Réponse attendue |
|---|---|
| Réinitialiser des mots de passe, attribuer des licences, gérer des groupes | **Rôle Entra** (User Administrator, License Administrator…), pas un rôle Azure |
| Gérer des VM, du stockage, un RG | **Rôle Azure (RBAC)** |
| Tout faire sauf donner des droits | **Contributor** |
| Donner des droits sans gérer les ressources | **User Access Administrator** ; limité à certains rôles → **RBAC Administrator avec condition** |
| Poser un lock | **Owner** ou **User Access Administrator** : Contributor ne suffit pas |
| Un Global Administrator ne voit aucun abonnement | Il doit **élever son accès** (*Access management for Azure resources*), ce qui lui donne UAA à la racine |
| Attribution sur le RG : qu'est-ce qui est couvert ? | Le RG et **ses ressources**, jamais l'abonnement (l'héritage descend) |
| Rôle custom : retirer une action d'un rôle | `NotActions` (soustrait, ne bloque pas un autre rôle) ; `DataActions` pour le plan de données |
| Groupe dynamique de devices | **Security** group (pas Microsoft 365), licence **P1** |
| Licence à un groupe parent avec groupes imbriqués | Les membres imbriqués **ne reçoivent rien** |
| Licence directe refusée | Il manque l'**usage location** (en group-based, celle du tenant s'applique) |
| SSPR pour deux groupes | **Un seul groupe** : créer un groupe qui imbrique les deux |
| SSPR avec writeback | P1/P2 ou Business Premium + **Entra Connect ou Cloud Sync** |
| Imposer un tag à la création | Policy **Deny** |
| Propager le tag du RG aux ressources, existantes comprises | Policy **Modify** + **remediation task** (managed identity) |
| Déployer un agent ou une extension s'il manque | **DeployIfNotExists** + remediation |
| Signaler une ressource liée manquante | **AuditIfNotExists** (Audit = propriété de la ressource elle-même) |
| Ordre d'évaluation des effets | **D-AM-D-A** : Disabled → Append/Modify → Deny → Audit, puis AINE/DINE après la réponse du resource provider |
| Empêcher la suppression d'une ressource critique | Lock **CanNotDelete** (bloque aussi la suppression du RG) |
| ReadOnly sur un compte de stockage | Bloque **listKeys** (donc l'accès par clé) et toute modification du compte ; **pas** l'écriture de blobs avec Entra |
| ReadOnly sur un RG | S'applique à toutes ses ressources : bloque aussi start/restart des VM, scale, move (les POST du plan de contrôle) |
| Déplacer une ressource vers un autre RG ou abonnement | Nouvel **ID**, même **région**, attributions de rôle **perdues** ; même tenant uniquement |
| Être prévenu d'un dépassement de coût | **Budget** + alertes, avec un action group pour automatiser ; un budget n'arrête rien seul |
| Lock ou tag sur un management group | **Impossible** |

### Stockage (15–20 %)
| La question dit… | Réponse attendue |
|---|---|
| Survivre à la perte d'une zone | **ZRS** |
| Survivre à la perte d'une région | **GRS** ; avec la perte d'une zone en plus → **GZRS** |
| Lire dans la région secondaire **sans failover** | **RA-GRS / RA-GZRS** (Azure Files n'a jamais de RA) |
| Passer de LRS à ZRS | **Conversion** (ou migration manuelle), pas un simple changement de SKU ; ajouter le géo est immédiat |
| Après un failover non planifié | Le compte est **LRS** dans la nouvelle région (un failover planifié garde la géo-redondance) |
| Archiver sur un compte ZRS/GZRS | **Impossible** : Archive seulement sur LRS, GRS, RA-GRS ; jamais comme niveau par défaut |
| Réhydrater vite | Priorité **High** ; une règle lifecycle ne réhydrate pas ; *Copy Blob* évite les frais de suppression anticipée |
| SAS recommandé, signé avec Entra | **User delegation SAS** : 7 jours max, `skoid` dans l'URL, survit à Shared Key désactivé ; Blob/ADLS, et aussi Queue, Table, Files avec une version de signature **≥ 2025-07-05** |
| Révoquer un SAS sans tourner la clé | **Stored access policy** (service SAS seulement) |
| Révoquer un account SAS | **Régénérer la clé** qui l'a signé |
| Révoquer un user delegation SAS | `revoke-delegation-keys` ou retrait du rôle |
| Restaurer un conteneur supprimé | **Soft delete des conteneurs** (celui des blobs ne suffit pas) |
| Restaurer une version précédente d'un blob | **Versioning** |
| Object replication | Versioning (source et destination) + change feed (source) ; pas de HNS, pas d'Archive |
| Copier en masse entre comptes | **AzCopy** (`copy`, ou `sync` pour le différentiel, qui peut supprimer à la destination) ; `azcopy login` demande un rôle **Storage Blob Data …** |
| VM du même VNet ou de la même région, accès au compte | **VNet rule** (service endpoint `Microsoft.Storage` même région, `Microsoft.Storage.Global` toutes régions) ou **private endpoint** : les IP rules ne voient pas les IP privées |
| Azure Files avec identité | RBAC au niveau du **partage** + NTFS au niveau des **fichiers** ; Entra Kerberos pour hybride et cloud-only, pas pour Linux |
| Double chiffrement | **Infrastructure encryption**, seulement **à la création** |
| Monter un partage Azure Files depuis l'on-prem | Port **445** + SMB 3.x ; **jamais avec un SAS** |

### Compute (20–25 %)
| La question dit… | Réponse attendue |
|---|---|
| Protection contre une panne de rack | **Availability set** → 99,95 % |
| Protection contre la perte d'un datacenter | **Availability zones** → 99,99 % |
| Ajouter une VM existante à un availability set | **Impossible** : la recréer (VMSS Flexible accepte d'attacher une VM) |
| Redimensionner | La VM **redémarre** ; **désallouer** si la taille n'est pas listée (dans un availability set : toutes les VM du set) |
| Déplacer une VM vers une autre région | **Azure Resource Mover** (ou ASR), pas *Move* |
| Chiffrer disque temporaire et cache | **Encryption at host** (feature à enregistrer, VM désallouée, impossible après ADE, qui est en fin de vie : voir [Retraits](#retraits-et-renommages)) |
| Premium SSD v2 ou Ultra | Disques de **données** seulement, sans cache ; un disque ne se réduit jamais |
| Cache des disques | OS **ReadWrite**, données **ReadOnly**, journaux **None** ; changer le cache de l'OS redémarre la VM |
| VM Spot | Choisi à la création, aucun SLA, éviction 30 s, Deallocate (défaut) ou Delete |
| ARM → Bicep | `az bicep decompile` (`az bicep build` fait l'inverse) |
| Supprimer ce qui n'est pas dans le template | Mode **Complete** (jamais à la portée abonnement ; déconseillé au profit des deployment stacks) |
| Capturer des changements manuels | **Export du RG** (état actuel), pas l'historique de déploiement |
| Conteneur ponctuel sans autoscale | **ACI** (`OnFailure` pour un batch à relancer ; `Always` par défaut) |
| Microservices qui scalent à zéro sur événements | **Container Apps** (règles KEDA ; les règles CPU et mémoire ne descendent pas à 0) |
| Geo-replication ou private endpoint ACR | ACR **Premium** ; en production, **AcrPull** via managed identity, pas le compte admin |
| Slots ou autoscale App Service | **Standard** minimum |
| TLS, VNet integration, private endpoint, backup App Service | **Basic** suffit (sauvegarde custom : 2 h minimum entre deux, 12 par jour, tous niveaux) |
| App joignable en privé | **Private endpoint** (la VNet integration est **sortante**) |
| Domaine personnalisé | CNAME pour `www`, **A** pour l'apex, TXT `asuid` pour prouver ; pas en Free |
| Swap de slots | Le code et les settings non cochés partent ; domaine, liaisons TLS, scale, identités managées, VNet integration et settings *sticky* restent |

### Réseau (15–20 %)
| La question dit… | Réponse attendue |
|---|---|
| Spoke1 ↔ Spoke2, tous deux appairés au hub | **Pas de transit** : peering direct, ou NVA/Firewall + UDR + IP forwarding + *Allow forwarded traffic*, ou Virtual Network Manager |
| Les spokes utilisent la passerelle VPN du hub | *Allow gateway transit* (hub) + *Use remote gateways* (spokes) |
| IP utilisables dans un sous-réseau | **Taille − 5** : /24 → 251, /26 → 59, /27 → 27, /29 → 3 |
| Deux règles NSG en conflit | **Plus petit numéro** gagne ; la première correspondance arrête l'évaluation |
| Ordre des NSG | Entrant : **sous-réseau puis NIC** ; sortant : **NIC puis sous-réseau** ; il faut un Allow aux deux niveaux |
| Grouper des VM dans une règle NSG | **ASG** (toutes les NIC dans le même VNet) ; jusqu'à **10 ASG** en source ou en destination d'une règle |
| Choix de la route | **Préfixe le plus long**, puis UDR > BGP > système |
| Route table | Associée au **sous-réseau**, jamais à la NIC ; une seule par sous-réseau |
| Forcer le trafic vers une NVA | UDR, next hop **Virtual appliance** + IP forwarding sur la NIC de la NVA **et** dans son OS |
| Accès depuis on-prem ou un VNet appairé vers un PaaS | **Private endpoint** + zone `privatelink.*` liée au VNet qui résout |
| Le nom résout encore vers l'IP publique | Zone DNS privée **non liée** au VNet |
| Serveurs DNS du VNet changés, VM pas à jour | **Renouveler le bail DHCP** (ou redémarrer) ; DNS Azure par défaut = un seul VNet |
| Autoregistration | **Une** zone d'enregistrement par VNet ; l'enregistrement disparaît quand la VM est supprimée **ou arrêtée** |
| Bastion | Sous-réseau **AzureBastionSubnet /26** ; SKU par défaut (*Deploy Bastion* du portail, CLI sans `--sku`) : **Standard** ; Developer = gratuit, 1 VM, sans peering ; client natif = **Standard** ou Premium ; on monte de SKU, on ne descend pas |
| Apex du domaine vers une ressource Azure | **Alias record** (un CNAME à l'apex est interdit) |
| Délégation d'une zone publique | Recopier les **NS** d'Azure DNS chez le registrar |
| Couche 7, URL, WAF | **Application Gateway** ; TCP/UDP → **Load Balancer** |
| Backend du LB « unhealthy » | **Health probe** + NSG qui autorise le tag **AzureLoadBalancer** |
| Backends sains mais clients bloqués (LB Standard) | NSG : autoriser le port depuis **Internet** (Standard est fermé par défaut) |
| SKU Basic (IP publique, LB) | **Retiré** : toujours Standard |
| VM d'un nouveau VNet sans IP publique qui ne sort pas | Sous-réseau **privé par défaut** → **NAT gateway** |
| Le paquet passe-t-il le NSG ? | **IP flow verify** (VMSS ou ICMP : NSG diagnostics) ; quelle route ? **Next hop** ; test ponctuel : **Connection troubleshoot** ; test continu : **Connection Monitor** (fiche propriétaire : [Network Watcher](topics/04-reseau/08-network-watcher.md)) |

### Monitoring et maintenance (10–15 %)
| La question dit… | Réponse attendue |
|---|---|
| Qui a supprimé la ressource ? | **Activity log** (alerte activity log ou table `AzureActivity`) |
| Logs de lecture des blobs | **Diagnostic setting** obligatoire : rien n'est collecté d'office |
| Destination Storage ou Event Hubs | Dans la **même région** que la ressource |
| Alerte qui se résout seule | **Metric alert** (stateful), ou log search alert avec *Automatically resolve alerts* ; l'activity log alert est stateless |
| VM muette (plus de heartbeat) | Seuil de silence **15 min** ; dans une log search alert, une **fenêtre d'évaluation plus longue que le seuil** (sinon la VM sort des résultats et rien ne se déclenche) ; Microsoft recommande une metric alert sur Heartbeat |
| Faire taire les alertes pendant une maintenance | **Alert processing rule** (suppression) ; l'alerte reste visible |
| Envoyer les alertes intégrées de sauvegarde vers un action group | **Alert processing rule** *Apply action groups* |
| Collecter des logs de VM | **Azure Monitor Agent** + **DCR** (l'agent MMA est retiré) |
| VM, SQL dans une VM, Azure Files, MARS | **Recovery Services vault** |
| Disques managés, blobs, PostgreSQL flexible, AKS | **Backup vault** |
| Restaurer un seul fichier | **File Recovery** |
| VM supprimée | *Create new VM* ou *Restore disks* (pas *Replace existing*) |
| Restaurer dans la région secondaire | **Cross Region Restore** : coffre **GRS** choisi avant la première sauvegarde ; compte de **staging** dans la région secondaire (**ZRS** accepté) |
| Sauvegardes toutes les 4 h, Premium SSD v2 ou Ultra Disk | Politique **Enhanced**, obligatoire pour ces disques (pas de retour en Standard) |
| VM Trusted Launch | **Enhanced** (portail compris) ; Standard possible seulement via CLI ≥ 2.73, PowerShell Az ≥ 14 ou REST ≥ 2025-01-01 |
| Coffre ASR | Dans n'importe quelle région **sauf la source** |
| Ordre ASR | Test failover → **Cleanup** ; Failover → **Commit** → **Re-protect** → Failback → Re-protect |
| RTO garanti par Site Recovery | SLA de **RTO d'1 heure** (en pratique, quelques minutes par VM) |
| Supprimer un coffre tout de suite | Impossible : soft delete **imposé**, 14 j gratuits (jusqu'à 180) |
| Restaurer sans pouvoir modifier les politiques | **Backup Operator** (Backup Contributor pour les politiques) |

## Carte des chiffres

> Tous les « Chiffres à connaître » des 5 topics, sans doublon, triés par thème. Les dates de retrait sont dans [Retraits et renommages](#retraits-et-renommages).

| Chiffre | Ce que c'est | Topic |
|---|---|---|
| **Identités** | | |
| 30 jours | Restauration d'un user ou d'un groupe supprimé | [01](topics/01-identites-gouvernance.md) |
| 15 000 | Groupes dynamiques par tenant | [01](topics/01-identites-gouvernance.md) |
| 5 | Expressions max dans le *rule builder* d'un groupe dynamique | [01](topics/01-identites-gouvernance.md) |
| 500 | Groupes role-assignable par tenant (*Assigned* seulement, jamais dynamiques ni imbriqués) ; attributions de rôle par management group | [01](topics/01-identites-gouvernance.md) |
| 1 ou 2 | Méthodes requises pour SSPR (admins : 2, two-gate) | [01](topics/01-identites-gouvernance.md) |
| 0 à 730 jours | Reconfirmation des méthodes SSPR (0 = jamais) | [01](topics/01-identites-gouvernance.md) |
| 5 000 | Attributions de rôle par abonnement ; rôles custom par tenant | [01](topics/01-identites-gouvernance.md) |
| **Gouvernance** | | |
| 5 min / 15 min / 24 h | Policy : affectation active / résultat après création ou changement / cycle d'évaluation standard | [01](topics/01-identites-gouvernance.md) |
| 50 | Tags par ressource, RG ou abonnement (15 pour certaines ressources) | [01](topics/01-identites-gouvernance.md) |
| 512 / 256 / 128 | Longueur max : nom de tag / valeur / nom de tag sur un compte de stockage | [01](topics/01-identites-gouvernance.md) |
| 10 000 et 6 | Management groups par tenant ; niveaux sous la racine | [01](topics/01-identites-gouvernance.md) |
| 30 min | Cache de la hiérarchie des management groups dans ARM | [01](topics/01-identites-gouvernance.md) |
| 4 h | Verrouillage max des RG source et cible pendant un *move* | [01](topics/01-identites-gouvernance.md), [03](topics/03-compute.md) |
| 15 jours | Validité d'une demande de transfert de facturation | [01](topics/01-identites-gouvernance.md) |
| **Coûts** | | |
| 5 et 5 | Seuils et e-mails par budget | [01](topics/01-identites-gouvernance.md) |
| 0,01 à 1 000 % | Plage d'un seuil de budget | [01](topics/01-identites-gouvernance.md) |
| 8–24 h / 24 h / 48 h | Délai des données de coût / évaluation des budgets / données d'un nouvel abonnement | [01](topics/01-identites-gouvernance.md) |
| 5 | Catégories Advisor : Reliability, Security, Performance, Cost, Operational excellence | [01](topics/01-identites-gouvernance.md) |
| **Stockage : compte et redondance** | | |
| 11 / 12 / 16 neuf | Durabilité annuelle LRS / ZRS / GRS et GZRS | [02](topics/02-stockage.md) |
| 3–24 | Longueur du nom de compte (minuscules et chiffres) | [02](topics/02-stockage.md) |
| 250 / 1 000 | Comptes par région et abonnement, par défaut / sur demande | [02](topics/02-stockage.md) |
| 72 h | Délai habituel avant le début d'une conversion de zone (sans SLA) | [02](topics/02-stockage.md) |
| 24 h | Attente avant un nouveau changement de redondance | [02](topics/02-stockage.md) |
| 30 jours | Facturation RA qui continue après retrait du RA | [02](topics/02-stockage.md) |
| < 1 h | Durée habituelle d'un failover client | [02](topics/02-stockage.md) |
| 2 / 1 000 | Object replication : destinations max par source / règles max par politique | [02](topics/02-stockage.md) |
| TLS 1.2 | Version TLS minimale par défaut (Storage et App Service) | [02](topics/02-stockage.md), [03](topics/03-compute.md) |
| 445 / 2049 | Port SMB / port NFS | [02](topics/02-stockage.md) |
| 1 To | Au-delà, Microsoft oriente vers Azure Storage Mover | [02](topics/02-stockage.md) |
| **Stockage : accès** | | |
| 400 | Virtual network rules max, et IP rules max, par compte | [02](topics/02-stockage.md), [04](topics/04-reseau.md) |
| 200 | Resource instance rules max, et private endpoints max, par compte | [02](topics/02-stockage.md), [04](topics/04-reseau.md) |
| 7 jours | Vie maximale d'une clé de délégation, donc d'un user delegation SAS | [02](topics/02-stockage.md) |
| 2025-07-05 | Version de signature minimale d'un user delegation SAS pour Queue, Table et Files (Blob/ADLS : depuis toujours) | [02](topics/02-stockage.md) |
| 5 | Stored access policies max par conteneur, partage, file ou table | [02](topics/02-stockage.md) |
| 30 s | Délai d'application d'une stored access policy | [02](topics/02-stockage.md) |
| 2 × 512 bits | Les deux clés d'accès `key1` et `key2` | [02](topics/02-stockage.md) |
| 15 min | Mettre `st` (début du SAS) 15 min dans le passé (décalage d'horloge) | [02](topics/02-stockage.md) |
| 5 min | Propagation d'un rôle data avant qu'AzCopy marche | [02](topics/02-stockage.md) |
| **Stockage : données** | | |
| 30 / 90 / 180 jours | Durée minimale facturée Cool / Cold / Archive | [02](topics/02-stockage.md) |
| 15 h / < 1 h | Réhydratation Standard / High (objet de moins de 10 Go) | [02](topics/02-stockage.md) |
| 10 Gio/h | Plafond de réhydratation en priorité High, par compte | [02](topics/02-stockage.md) |
| 1–365 jours | Rétention du soft delete (blobs, conteneurs, partages) ; 7 par défaut | [02](topics/02-stockage.md) |
| 200 / 24 / 10 ans | Snapshots max par partage Azure Files / snapshots planifiés par jour (Azure Backup) / durée de conservation | [02](topics/02-stockage.md), [05](topics/05-monitoring-sauvegarde.md) |
| 100 | Règles max par politique lifecycle | [02](topics/02-stockage.md) |
| 24 h | Délai avant la première exécution d'une politique lifecycle | [02](topics/02-stockage.md) |
| ≈ 190,7 Tio / 8 Tio | Taille max d'un block blob / d'un page blob | [02](topics/02-stockage.md) |
| < 1 000 | Versions par blob recommandées | [02](topics/02-stockage.md) |
| **Compute : ARM et VM** | | |
| 800 | Ressources max par template ; déploiements max dans l'historique d'un scope (RG) | [01](topics/01-identites-gouvernance.md), [03](topics/03-compute.md) |
| 200 | Ressources max à l'export d'un groupe | [03](topics/03-compute.md) |
| 3 FD, 20 UD (5 par défaut) | Fault et update domains max d'un availability set, figés à la création | [03](topics/03-compute.md) |
| 99,95 % / 99,99 % / 99,9 % | SLA availability set (2 VM+) / zones (2 zones+) / VM seule tout en Premium SSD ou Ultra | [03](topics/03-compute.md) |
| 30 s | Préavis d'éviction d'une VM Spot (aucun SLA) | [03](topics/03-compute.md) |
| 90 min | Durée max d'une Custom Script Extension | [03](topics/03-compute.md) |
| 400 000 / 80 000 / 20 000 / 6 000 / 2 000 | IOPS max par disque : Ultra / Premium SSD v2 / Premium SSD / Standard SSD / Standard HDD | [03](topics/03-compute.md) |
| 4 Tio | Au-delà, plus de cache d'hôte | [03](topics/03-compute.md) |
| 3 à 10 / 15 | `maxShares` : Premium ou Standard SSD selon la taille / Ultra et Premium SSD v2 | [03](topics/03-compute.md) |
| 1 000 | Instances max d'un VMSS (Uniform : 100 avec répartition FD garantie) | [03](topics/03-compute.md) |
| 20 profils, 10 règles | Autoscale Azure Monitor : profils par paramètre, règles par profil | [03](topics/03-compute.md) |
| **Compute : conteneurs** | | |
| 10 / 100 / 500 Gio | Stockage inclus ACR Basic / Standard / Premium | [03](topics/03-compute.md) |
| 3 h | Durée du jeton `az acr login` | [03](topics/03-compute.md) |
| 1 vCPU / 1 Go | Minimum d'un container group ACI | [03](topics/03-compute.md) |
| 0 / 10 / 1 000 | Container Apps : min et max réplicas par défaut, max configurable | [03](topics/03-compute.md) |
| 10 | Requêtes HTTP simultanées par réplica, défaut d'une règle HTTP ACA | [03](topics/03-compute.md) |
| 30 s / 300 s | Container Apps : interrogation KEDA / cooldown avant de retomber à 0 | [03](topics/03-compute.md) |
| /27 et /23 | Sous-réseau ACA : workload profiles (délégué) / Consumption only | [03](topics/03-compute.md) |
| **Compute : App Service** | | |
| 3 / 10 / 30 / 100 | Instances max Basic / Standard / Premium v2+ / Isolated v2 | [03](topics/03-compute.md) |
| 5 / 20 | Slots hors production : Standard / Premium et Isolated | [03](topics/03-compute.md) |
| 1 h, 30 jours, 30 Go | Sauvegarde automatique App Service (Basic+), non configurable | [03](topics/03-compute.md) |
| 2 h, 12 par jour, 10 Go dont 4 Go | Sauvegarde custom, tous niveaux : 2 h minimum entre deux, au plus 12 par jour, 10 Go dont 4 Go de base liée | [03](topics/03-compute.md) |
| /28 min, /26 recommandé | Sous-réseau dédié de la VNet integration | [03](topics/03-compute.md) |
| 24 h | Délai de synchronisation d'un certificat importé de Key Vault | [03](topics/03-compute.md) |
| **Réseau : adressage** | | |
| 5 | Adresses réservées par sous-réseau (`.0`, `.1`, `.2`, `.3`, dernière) : « −5 » dans tout calcul | [04](topics/04-reseau.md) |
| `.4` | Première IP attribuable à une VM | [04](topics/04-reseau.md) |
| /29 et /2 | Plus petit et plus grand sous-réseau IPv4 (/29 = 3 IP) | [04](topics/04-reseau.md) |
| /64 | Taille exacte d'un sous-réseau IPv6 | [04](topics/04-reseau.md) |
| /26 | Minimum `AzureBastionSubnet` et taille `AzureFirewallSubnet` (59 IP) | [04](topics/04-reseau.md) |
| /27 | Minimum `GatewaySubnet` (/29 pour le SKU VPN Basic) | [04](topics/04-reseau.md) |
| /28 à /24 | Sous-réseau d'un endpoint DNS Private Resolver | [04](topics/04-reseau.md) |
| `168.63.129.16` | DNS Azure, DHCP, sonde LB (tag `AzureLoadBalancer`), non filtré par défaut par les NSG | [04](topics/04-reseau.md) |
| `169.254.169.254` | IMDS | [04](topics/04-reseau.md) |
| **Réseau : filtrage et routage** | | |
| 100 à 4096 | Priorités des règles NSG custom | [04](topics/04-reseau.md) |
| 65000 / 65001 / 65500 | Règles par défaut : VNet / AzureLoadBalancer (entrant) ou Internet (sortant) / Deny all | [04](topics/04-reseau.md) |
| 2 000 | Règles par NSG | [04](topics/04-reseau.md) |
| 10 / 20 | ASG en source ou en destination d'une règle NSG / ASG par configuration IP de NIC | [04](topics/04-reseau.md) |
| 650 | Peerings par VNet | [04](topics/04-reseau.md) |
| 1 000 / 250 (3 000) | AVNM : spokes en hub-and-spoke / VNets par connected group mesh (3 000 en high-scale) | [04](topics/04-reseau.md) |
| 400 | UDR par route table (1 000 avec AVNM) | [04](topics/04-reseau.md) |
| 25 | Routes à service tag par route table | [04](topics/04-reseau.md) |
| **Réseau : accès privé, DNS, LB** | | |
| 2 / 2 à 50 | Instances Bastion Basic (fixes) / Standard et Premium (20 RDP + 40 SSH par instance) | [04](topics/04-reseau.md) |
| 4 | Serveurs NS à recopier chez le registrar | [04](topics/04-reseau.md) |
| 1 | Zone privée avec autoregistration par VNet | [04](topics/04-reseau.md) |
| 20 | Serveurs DNS custom par VNet | [04](topics/04-reseau.md) |
| 99,99 % | SLA du Load Balancer Standard | [04](topics/04-reseau.md) |
| 5 s / 15 s | Intervalle de sonde par défaut : portail / CLI-ARM-PowerShell | [04](topics/04-reseau.md) |
| 200 | Seul code HTTP qui rend une sonde saine | [04](topics/04-reseau.md) |
| 64 000 | Ports SNAT par IP frontale | [04](topics/04-reseau.md) |
| 25 / 587 | Port SMTP sortant bloqué (PAYG, MSDN, CSP…) / relais authentifié | [04](topics/04-reseau.md) |
| **Network Watcher** | | |
| 1 | Instance Network Watcher par région et abonnement | [04](topics/04-reseau.md) |
| 10 ou 60 min | Intervalle de Traffic analytics (60 par défaut) | [04](topics/04-reseau.md) |
| **Azure Monitor** | | |
| 93 jours | Rétention des métriques de plateforme | [05](topics/05-monitoring-sauvegarde.md) |
| 30 jours | Durée maximale affichée par un graphique Metrics explorer | [05](topics/05-monitoring-sauvegarde.md) |
| 1 minute | Granularité minimale d'une métrique ; fréquence du heartbeat AMA | [05](topics/05-monitoring-sauvegarde.md) |
| 90 jours | Activity log gratuit ; `AzureActivity` et `Usage` gratuites dans le workspace | [05](topics/05-monitoring-sauvegarde.md) |
| 30 jours | Rétention par défaut d'un workspace ; conservation des alertes déclenchées ; requêtes directes en plan Basic | [05](topics/05-monitoring-sauvegarde.md) |
| 2 ans / 12 ans | Analytics retention maximale / rétention totale maximale | [05](topics/05-monitoring-sauvegarde.md) |
| 5 | Diagnostic settings par ressource ; action groups par règle d'alerte | [05](topics/05-monitoring-sauvegarde.md) |
| 1 | Destination de chaque type par diagnostic setting | [05](topics/05-monitoring-sauvegarde.md) |
| **Alertes** | | |
| Sev0 → Sev4 | Critique → verbose | [05](topics/05-monitoring-sauvegarde.md) |
| 3 | Évaluations OK pour résoudre une metric alert | [05](topics/05-monitoring-sauvegarde.md) |
| 30 minutes | Prise d'effet d'une processing rule ; validation OTP d'un email d'action group | [05](topics/05-monitoring-sauvegarde.md) |
| 12 caractères | Nom court d'un action group | [05](topics/05-monitoring-sauvegarde.md) |
| 15 minutes | Seuil de silence Heartbeat (fenêtre d'évaluation plus longue que le seuil) | [05](topics/05-monitoring-sauvegarde.md) |
| **Sauvegarde** | | |
| 14 → 180 jours | Soft delete du coffre : 14 gratuits, extensible jusqu'à 180 | [05](topics/05-monitoring-sauvegarde.md) |
| 4, 6, 8, 12, 24 h | Fréquences Enhanced (Standard : 1 par jour) | [05](topics/05-monitoring-sauvegarde.md) |
| 1-5 j / 1-30 j | Snapshots instant restore Standard (2 par défaut) / Enhanced (7 par défaut, 17 max à 4 h) | [05](topics/05-monitoring-sauvegarde.md) |
| 2.73 / 14 / 2025-01-01 | Versions minimales CLI / PowerShell Az / REST pour protéger une VM Trusted Launch en Standard | [05](topics/05-monitoring-sauvegarde.md) |
| 36 heures | RPO secondaire maximal en Cross Region Restore (24 h de sauvegarde + 12 h de réplication) | [05](topics/05-monitoring-sauvegarde.md) |
| 12 heures | Validité du script File Recovery | [05](topics/05-monitoring-sauvegarde.md) |
| 99 | Fichiers ou dossiers par restauration Azure Files | [05](topics/05-monitoring-sauvegarde.md) |
| 1 000 | VM Azure par Recovery Services vault | [05](topics/05-monitoring-sauvegarde.md) |
| 24 h / 2 jours | Première remontée des Backup Reports / délai conseillé avant de les lire | [05](topics/05-monitoring-sauvegarde.md) |
| **Site Recovery** | | |
| 5 minutes | Points crash-consistent ASR (non modifiable) | [05](topics/05-monitoring-sauvegarde.md) |
| 1 jour / 15 jours | Rétention ASR par défaut / maximale | [05](topics/05-monitoring-sauvegarde.md) |
| 1 heure | Fréquence minimale app-consistent ASR ; SLA de RTO d'ASR | [05](topics/05-monitoring-sauvegarde.md) |
| 7 | Groupes maximum dans un recovery plan | [05](topics/05-monitoring-sauvegarde.md) |
| 16 | VM maximum dans un replication group ASR | [05](topics/05-monitoring-sauvegarde.md) |
| 31 jours | Gratuité ASR par instance protégée | [05](topics/05-monitoring-sauvegarde.md) |

## Retraits et renommages

> Table unique : le glossaire et l'examen blanc y renvoient. Règle d'examen : toute réponse « Basic SKU », « MMA », « NSG flow logs » ou « classic » pour un nouveau déploiement est suspecte.

| Date | Ce qui disparaît ou change | Ce qu'on utilise | Topic |
|---|---|---|---|
| 31/08/2024 | Log Analytics agent (MMA/OMS) | **Azure Monitor Agent (AMA)** + DCR | [05](topics/05-monitoring-sauvegarde.md) |
| 31/08/2024 | Rôles d'administrateur classiques (Co-Admin, Service Admin) ; comptes de stockage classiques (ASM) | Azure RBAC ; comptes GPv2 | [01](topics/01-identites-gouvernance.md), [02](topics/02-stockage.md) |
| 2025 | Modules PowerShell MSOnline et AzureAD | Microsoft Graph PowerShell (`*-Mg*`) ou Microsoft Entra PowerShell | [01](topics/01-identites-gouvernance.md) |
| 30/09/2025 | Anciennes stratégies de méthodes MFA/SSPR | **Authentication methods policy** | [01](topics/01-identites-gouvernance.md) |
| 30/09/2025 | IP publiques et Load Balancers **Basic** | SKU **Standard** | [04](topics/04-reseau.md) |
| 31/03/2026 | Accès sortant par défaut (nouveaux VNets, API publiées après cette date) | Sous-réseaux **privés** par défaut + **NAT gateway** | [04](topics/04-reseau.md) |
| 31/03/2026 | Alertes classiques de sauvegarde | **Alertes intégrées Azure Monitor** (routées par processing rule) | [05](topics/05-monitoring-sauvegarde.md) |
| 30/09/2027 | NSG flow logs (plus de création) | **VNet flow logs** + Traffic analytics | [04](topics/04-reseau.md), [05](topics/05-monitoring-sauvegarde.md) |
| 31/03/2028 | Bases liées dans les sauvegardes custom App Service | Sauvegarde native de la base | [03](topics/03-compute.md) |
| 30/06/2028 | Map de VM insights | — | [05](topics/05-monitoring-sauvegarde.md) |
| 08/09/2028 | Standard HDD comme disque OS | Standard SSD ou Premium SSD | [03](topics/03-compute.md) |
| 15/09/2028 | **ADE** (Azure Disk Encryption) | **Encryption at host** | [03](topics/03-compute.md) |
| Renommage | Azure Active Directory (Azure AD) | **Microsoft Entra ID** | [01](topics/01-identites-gouvernance.md) |
| Renommage | Backup center, puis Azure Business Continuity Center | **Resiliency** | [05](topics/05-monitoring-sauvegarde.md) |
| Renommage | Action rule | **Alert processing rule** | [05](topics/05-monitoring-sauvegarde.md) |
| Renommage | Connection monitor (classic), Network Performance Monitor | **Connection monitor** | [05](topics/05-monitoring-sauvegarde.md) |

## Les commandes à reconnaître

| Commande | Ce qu'elle fait |
|---|---|
| `az role assignment create --assignee … --role … --scope …` | Attribuer un rôle Azure |
| `az policy assignment create` / `az policy remediation create` | Affecter une policy / lancer une remediation |
| `az lock create --lock-type CanNotDelete` | Poser un verrou |
| `az storage account update --sku Standard_RAGRS` | Changer la redondance (géo et RA) |
| `az storage container generate-sas --as-user --auth-mode login` | SAS de délégation utilisateur |
| `az storage account revoke-delegation-keys` | Révoquer tous les user delegation SAS du compte |
| `az storage account management-policy create` | Règle de cycle de vie |
| `azcopy copy` / `azcopy sync` | Copie / synchronisation |
| `az deployment group create --mode Complete` | Déploiement en mode complet |
| `az bicep decompile` / `az bicep build` | ARM → Bicep / Bicep → ARM |
| `az vm deallocate` puis `az vm resize` | Redimensionner hors des tailles disponibles |
| `az webapp deployment slot swap` | Swap de slots |
| `az network vnet peering create --allow-forwarded-traffic` | Peering |
| `az network route-table route create --next-hop-type VirtualAppliance` | UDR vers une NVA |
| `az network private-dns link vnet create` | Lier une zone DNS privée à un VNet |
| `az network bastion create` (sans `--sku` → Standard) | Déployer Bastion |
| `az network watcher test-ip-flow` | IP flow verify |
| `az monitor diagnostic-settings create` | Envoyer les logs d'une ressource |
| `az monitor metrics alert create` / `az monitor action-group create` | Alerte métrique / action group |
| `az backup protection enable-for-vm` | Protéger une VM |

**KQL** : `Heartbeat | summarize LastSeen = max(TimeGenerated) by Computer | where LastSeen < ago(15m)` (VM silencieuses depuis 15 min) · `Perf | where CounterName == "% Processor Time" | summarize avg(CounterValue) by bin(TimeGenerated, 5m), Computer` · `AzureActivity | where OperationNameValue endswith "DELETE"`.

## Les pièges qui reviennent
- **Contributor pour attribuer des rôles, poser un lock ou affecter une policy** : non, c'est Owner ou UAA (ou Resource Policy Contributor pour les policies).
- **Rôle Azure pour une tâche Entra** (mots de passe, licences, groupes), ou l'inverse.
- **Policy Deny pour corriger l'existant** : non, Modify ou DINE + remediation.
- **GRS quand on veut lire le secondaire** : non, RA-GRS.
- **Archive sur ZRS** : impossible.
- **Stored access policy pour révoquer un account SAS ou un user delegation SAS** : impossible.
- **User delegation SAS « Blob seulement »** : faux depuis la version 2025-07-05 (Queue, Table, Files aussi).
- **Basic pour des slots ou de l'autoscale** : non, Standard.
- **Sauvegarde custom App Service toutes les heures en Premium** : non, 2 h minimum et 12 par jour, quel que soit le niveau.
- **VNet integration pour l'accès entrant privé** : non, private endpoint.
- **Peering transitif** : jamais.
- **Deny à 200 contre Allow à 100** : la 100 gagne.
- **Route table sur une NIC** : impossible.
- **Service endpoint pour on-prem** : non, private endpoint + DNS privé.
- **Bastion Basic par défaut** : non, le défaut du portail (*Deploy Bastion*) et de la CLI est Standard.
- **Blobs ou disques dans un Recovery Services vault** : non, Backup vault.
- **Trusted Launch impossible en Standard** : possible, mais seulement via CLI, PowerShell ou REST récents ; Premium SSD v2 et Ultra Disk, eux, exigent Enhanced.
- **Log search alert Heartbeat avec une fenêtre plus courte que le seuil** : la VM muette sort des résultats, rien ne se déclenche.
- **Coffre ASR dans la région source** : interdit.
- **Toute réponse « Basic SKU », « MMA », « NSG flow logs » ou « classic »** pour un nouveau déploiement est suspecte (voir [Retraits et renommages](#retraits-et-renommages)).

## Le jour J
- Les séries **oui/non** et les **études de cas** ne permettent pas de revenir en arrière : décider avant de valider.
- Une **pause** est possible, mais le chrono continue et on ne revient plus aux questions vues avant la pause.
- Étude de cas : lire **d'abord la question**, puis chercher l'exigence dans le scénario.
- Microsoft Learn est accessible pendant l'examen, mais lent : seulement pour un chiffre ou une syntaxe précise.
- Les questions à choix multiples et d'ordonnancement ne rapportent souvent des points que si **tout** est juste.
