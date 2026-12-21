# Fiche de synthèse — AZ-104 Microsoft Azure Administrator (à relire à J-2)

> Le condensé des 5 [fiches topics](README.md#fiches-par-topic). Compétences évaluées au 17 avril 2026, toujours valables d'après le guide vérifié le 20 déc. 2026.
> À relire avec ta fiche d'erreurs ([suivi.md](suivi.md)). L'examen est **en anglais** : les noms officiels, les libellés du portail et les commandes sont laissés en anglais.

## 1. Les réflexes « si la question dit X → réponds Y »

### Identités et gouvernance (20–25 %)
| La question dit… | Réponse attendue |
|---|---|
| Réinitialiser des mots de passe, attribuer des licences, gérer des groupes | **Rôle Entra** (User Administrator, License Administrator…), pas un rôle Azure |
| Gérer des VM, du stockage, un RG | **Rôle Azure (RBAC)** |
| Tout faire sauf donner des droits | **Contributor** |
| Donner des droits sans gérer les ressources | **User Access Administrator** (ou RBAC Administrator pour les rôles seulement) |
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
| Ordre d'évaluation des effets | **D-AM-D-A** : Disabled → Append/Modify → Deny → Audit, puis AINE/DINE |
| Empêcher la suppression d'une ressource critique | Lock **CanNotDelete** (bloque aussi la suppression du RG) |
| ReadOnly sur un compte de stockage | Bloque **listKeys**, start/restart VM, scale, move (les POST du plan de contrôle) ; **pas** l'écriture de blobs avec Entra |
| Déplacer une ressource vers un autre RG ou abonnement | Nouvel **ID**, même **région**, attributions de rôle **perdues** ; même tenant uniquement |
| Être prévenu d'un dépassement de coût | **Budget** + alertes (5 seuils max), avec un action group pour automatiser ; un budget n'arrête rien seul |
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
| Durée minimale facturée | Cool **30 j** · Cold **90 j** · Archive **180 j** |
| Réhydrater vite | Priorité **High** (< 1 h pour < 10 Go) ; Standard jusqu'à 15 h ; une règle lifecycle ne réhydrate pas |
| SAS recommandé, signé avec Entra | **User delegation SAS** : 7 jours max, `skoid` dans l'URL, survit à Shared Key désactivé |
| Révoquer un SAS sans tourner la clé | **Stored access policy** (service SAS seulement, 5 par conteneur) |
| Révoquer un account SAS | **Régénérer la clé** qui l'a signé |
| Restaurer un conteneur supprimé | **Soft delete des conteneurs** (celui des blobs ne suffit pas) |
| Restaurer une version précédente d'un blob | **Versioning** |
| Object replication | Versioning (source et destination) + change feed (source) ; pas de HNS, pas d'Archive |
| Copier en masse entre comptes | **AzCopy** (`copy`, ou `sync` pour le différentiel, qui peut supprimer à la destination) ; `azcopy login` demande un rôle **Storage Blob Data …** |
| VM du même VNet ou de la même région, accès au compte | **VNet rule** (service endpoint) ou **private endpoint** : les IP rules ne voient pas les IP privées |
| Azure Files avec identité | RBAC au niveau du **partage** + NTFS au niveau des **fichiers** ; Entra Kerberos pour hybride et cloud-only, pas pour Linux |
| Double chiffrement | **Infrastructure encryption**, seulement **à la création** |
| Monter un partage Azure Files depuis l'on-prem | Port **445** + SMB 3.x ; **jamais avec un SAS** |

### Compute (20–25 %)
| La question dit… | Réponse attendue |
|---|---|
| Protection contre une panne de rack | **Availability set** (3 FD, 20 UD max, 5 par défaut) → 99,95 % |
| Protection contre la perte d'un datacenter | **Availability zones** → 99,99 % |
| Ajouter une VM existante à un availability set | **Impossible** : la recréer (VMSS Flexible accepte d'attacher une VM) |
| Redimensionner | La VM **redémarre** ; **désallouer** si la taille n'est pas listée |
| Déplacer une VM vers une autre région | **Azure Resource Mover** (ou ASR), pas *Move* |
| Chiffrer disque temporaire et cache | **Encryption at host** (feature à enregistrer, VM désallouée, impossible après ADE ; ADE retiré le 15/09/2028) |
| Premium SSD v2 ou Ultra | Disques de **données** seulement ; un disque ne se réduit jamais |
| Cache des disques | OS **ReadWrite**, données **ReadOnly**, journaux **None** ; changer le cache de l'OS redémarre la VM |
| VM Spot | Choisi à la création, aucun SLA, éviction 30 s, Deallocate (défaut) ou Delete |
| ARM → Bicep | `az bicep decompile` (`az bicep build` fait l'inverse) |
| Supprimer ce qui n'est pas dans le template | Mode **Complete** (jamais à la portée abonnement ; déconseillé au profit des deployment stacks) |
| Capturer des changements manuels | **Export du RG** (état actuel), pas l'historique de déploiement |
| Conteneur ponctuel sans autoscale | **ACI** (`OnFailure` pour un batch à relancer ; `Always` par défaut) |
| Microservices qui scalent à zéro sur événements | **Container Apps** (règles KEDA) |
| Geo-replication ou private endpoint ACR | ACR **Premium** ; en production, **AcrPull** via managed identity, pas le compte admin |
| Slots ou autoscale App Service | **Standard** minimum (5 slots ; Premium : 20) |
| TLS, VNet integration, backup App Service | **Basic** suffit |
| Instances max | **3-10-30-100** : Basic, Standard, Premium, Isolated |
| App joignable en privé | **Private endpoint** (la VNet integration est **sortante**) |
| Domaine personnalisé | CNAME pour `www`, **A** pour l'apex, TXT `asuid` pour prouver ; pas en Free |
| Swap de slots | Le code et les settings non cochés partent ; domaine, liaisons TLS, scale, VNet integration et settings *sticky* restent |

### Réseau (15–20 %)
| La question dit… | Réponse attendue |
|---|---|
| Spoke1 ↔ Spoke2, tous deux appairés au hub | **Pas de transit** : peering direct, ou NVA/Firewall + UDR + IP forwarding + *Allow forwarded traffic*, ou Virtual Network Manager |
| Les spokes utilisent la passerelle VPN du hub | *Allow gateway transit* (hub) + *Use remote gateways* (spokes) |
| IP utilisables dans un sous-réseau | **Taille − 5** : /24 → 251, /26 → 59, /27 → 27, /29 → 3 |
| Deux règles NSG en conflit | **Plus petit numéro** gagne ; la première correspondance arrête l'évaluation |
| Ordre des NSG | Entrant : **sous-réseau puis NIC** ; sortant : **NIC puis sous-réseau** ; il faut un Allow aux deux niveaux |
| Grouper des VM dans une règle NSG | **ASG** (toutes les NIC dans le même VNet) |
| Choix de la route | **Préfixe le plus long**, puis UDR > BGP > système |
| Route table | Associée au **sous-réseau**, jamais à la NIC ; une seule par sous-réseau |
| Forcer le trafic vers une NVA | UDR, next hop **Virtual appliance** |
| Accès depuis on-prem ou un VNet appairé vers un PaaS | **Private endpoint** + zone `privatelink.*` liée au VNet qui résout |
| Le nom résout encore vers l'IP publique | Zone DNS privée **non liée** au VNet |
| Serveurs DNS du VNet changés, VM pas à jour | **Renouveler le bail DHCP** (ou redémarrer) ; DNS Azure par défaut = un seul VNet |
| Bastion | Sous-réseau **AzureBastionSubnet /26** ; Developer = gratuit, 1 VM, sans peering ; client natif = **Standard** ou Premium |
| Apex du domaine vers une ressource Azure | **Alias record** (un CNAME à l'apex est interdit) |
| Délégation d'une zone publique | Recopier les **NS** d'Azure DNS chez le registrar |
| Couche 7, URL, WAF | **Application Gateway** ; TCP/UDP → **Load Balancer** |
| Backend du LB « unhealthy » | **Health probe** + NSG qui autorise le tag **AzureLoadBalancer** |
| SKU Basic (IP publique, LB) | **Retiré le 30/09/2025** : toujours Standard |
| VM d'un nouveau VNet sans IP publique qui ne sort pas | Sous-réseau **privé par défaut** (API après le 31/03/2026) → **NAT gateway** |

### Monitoring et maintenance (10–15 %)
| La question dit… | Réponse attendue |
|---|---|
| Qui a supprimé la ressource ? | **Activity log** (alerte activity log ou table `AzureActivity`) |
| Logs de lecture des blobs | **Diagnostic setting** obligatoire : rien n'est collecté d'office |
| Destination Storage ou Event Hubs | Dans la **même région** ; 5 diagnostic settings par ressource |
| Alerte qui se résout seule | **Metric alert** (stateful) ; l'activity log alert est stateless |
| Faire taire les alertes pendant une maintenance | **Alert processing rule** (suppression) ; l'alerte reste visible |
| Envoyer les alertes intégrées de sauvegarde vers un action group | **Alert processing rule** *Apply action groups* |
| Collecter des logs de VM | **Azure Monitor Agent** + **DCR** (l'agent MMA est retiré) |
| Le paquet passe-t-il le NSG ? | **IP flow verify** ; quelle route ? **Next hop** ; test ponctuel : **Connection troubleshoot** ; test continu : **Connection Monitor** |
| VM, SQL dans une VM, Azure Files, MARS | **Recovery Services vault** |
| Disques managés, blobs, PostgreSQL flexible, AKS | **Backup vault** |
| Restaurer un seul fichier | **File Recovery** |
| VM supprimée | *Create new VM* ou *Restore disks* (pas *Replace existing*) |
| Restaurer dans la région secondaire | **Cross Region Restore** : coffre **GRS** choisi avant la première sauvegarde |
| Sauvegardes toutes les 4 h, Trusted Launch | Politique **Enhanced** (sans retour en Standard) |
| Coffre ASR | Dans n'importe quelle région **sauf la source** |
| Ordre ASR | Test failover → **Cleanup** ; Failover → **Commit** → **Re-protect** → Failback → Re-protect |
| Supprimer un coffre tout de suite | Impossible : soft delete **imposé**, 14 j par défaut (jusqu'à 180) |
| Restaurer sans pouvoir modifier les politiques | **Backup Operator** (Backup Contributor pour les politiques) |

## 2. Les chiffres à connaître

| Sujet | Chiffre |
|---|---|
| Adresses réservées par sous-réseau | **5** ; plus petit sous-réseau /29 |
| Priorités NSG | 100 à 4096 ; règles par défaut 65000, 65001, 65500 |
| AzureBastionSubnet | **/26** minimum |
| Availability set | 3 FD, 20 UD max (5 par défaut) ; SLA 99,95 % ; zones 99,99 % |
| App Service | 5 slots (Standard), 20 (Premium) ; instances 3 / 10 / 30 / 100 ; backup toutes les 2 h (Basic/Standard) ou 1 h (Premium) |
| Niveaux d'accès | Cool 30 j, Cold 90 j, Archive 180 j ; réhydratation 15 h / < 1 h |
| SAS | User delegation 7 j max ; 5 stored access policies par conteneur |
| Soft delete stockage | 1 à 365 j (blobs, conteneurs, partages) ; 200 snapshots par partage |
| Rétention Monitor | Métriques **93 j** ; activity log **90 j** ; Log Analytics **30 j** par défaut, 2 ans en analytics, 12 ans au total |
| Budget | 5 seuils, 5 e-mails |
| Policy | Application ~5 min après l'affectation, évaluation ~15 min après un changement, puis cycle de 24 h |
| Groupes role-assignable | 500 max, jamais dynamiques ni imbriqués |
| Sauvegarde | Soft delete 14 à 180 j ; instant restore Standard 1–5 j, Enhanced 1–30 j |
| Retraits | IP publique et LB Basic : 30/09/2025 · MMA : août 2024 · alertes classiques de sauvegarde : 31/03/2026 · NSG flow logs : 30/09/2027 · ADE : 15/09/2028 |

## 3. Les commandes à reconnaître

| Commande | Ce qu'elle fait |
|---|---|
| `az role assignment create --assignee … --role … --scope …` | Attribuer un rôle Azure |
| `az policy assignment create` / `az policy remediation create` | Affecter une policy / lancer une remediation |
| `az lock create --lock-type CanNotDelete` | Poser un verrou |
| `az storage account update --sku Standard_RAGRS` | Changer la redondance (géo et RA) |
| `az storage container generate-sas --as-user --auth-mode login` | SAS de délégation utilisateur |
| `az storage account management-policy create` | Règle de cycle de vie |
| `azcopy copy` / `azcopy sync` | Copie / synchronisation |
| `az deployment group create --mode Complete` | Déploiement en mode complet |
| `az bicep decompile` / `az bicep build` | ARM → Bicep / Bicep → ARM |
| `az vm deallocate` puis `az vm resize` | Redimensionner hors des tailles disponibles |
| `az webapp deployment slot swap` | Swap de slots |
| `az network vnet peering create --allow-forwarded-traffic` | Peering |
| `az network route-table route create --next-hop-type VirtualAppliance` | UDR vers une NVA |
| `az network private-dns link vnet create` | Lier une zone DNS privée à un VNet |
| `az network watcher test-ip-flow` | IP flow verify |
| `az monitor diagnostic-settings create` | Envoyer les logs d'une ressource |
| `az monitor metrics alert create` / `az monitor action-group create` | Alerte métrique / action group |
| `az backup protection enable-for-vm` | Protéger une VM |

**KQL** : `Heartbeat | summarize max(TimeGenerated) by Computer | where max_TimeGenerated < ago(5m)` (VM silencieuses) · `Perf | where CounterName == "% Processor Time" | summarize avg(CounterValue) by bin(TimeGenerated, 5m), Computer` · `AzureActivity | where OperationNameValue endswith "DELETE"`.

## 4. Les pièges qui reviennent
- **Contributor pour attribuer des rôles ou poser un lock** : non, c'est Owner ou UAA.
- **Rôle Azure pour une tâche Entra** (mots de passe, licences, groupes), ou l'inverse.
- **Policy Deny pour corriger l'existant** : non, Modify ou DINE + remediation.
- **GRS quand on veut lire le secondaire** : non, RA-GRS.
- **Archive sur ZRS** : impossible.
- **Stored access policy pour révoquer un account SAS** : impossible.
- **Basic pour des slots ou de l'autoscale** : non, Standard.
- **VNet integration pour l'accès entrant privé** : non, private endpoint.
- **Peering transitif** : jamais.
- **Deny à 200 contre Allow à 100** : la 100 gagne.
- **Route table sur une NIC** : impossible.
- **Service endpoint pour on-prem** : non, private endpoint + DNS privé.
- **Blobs ou disques dans un Recovery Services vault** : non, Backup vault.
- **Coffre ASR dans la région source** : interdit.
- **Toute réponse « Basic SKU », « MMA », « NSG flow logs » ou « classic »** pour un nouveau déploiement est suspecte.

## 5. Le jour J
- Les séries **oui/non** et les **études de cas** ne permettent pas de revenir en arrière : décider avant de valider.
- Étude de cas : lire **d'abord la question**, puis chercher l'exigence dans le scénario.
- Microsoft Learn est accessible pendant l'examen, mais lent : seulement pour un chiffre ou une syntaxe précise.
- Les questions à choix multiples et d'ordonnancement ne rapportent souvent des points que si **tout** est juste.
