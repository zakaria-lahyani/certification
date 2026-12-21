# Accès privé : Bastion, service endpoints, private endpoints — AZ-104
> Fiche détaillée du sujet « Accès privé » de la mind map de [04 — Réseau virtuel](../04-reseau.md). Domaine officiel : **Implement and manage virtual networking (15–20 %)** — *Configure secure access to virtual networks* (Implement Azure Bastion ; Configure service endpoints for Azure platform as a service (PaaS) ; Configure private endpoints for Azure PaaS).

## L'essentiel en 5 lignes
- Accès privé = **Bastion** pour administrer les VM sans IP publique, **service endpoint** ou **private endpoint** pour joindre un service PaaS sans exposition.
- **Bastion** : RDP/SSH via le portail (TLS 443) vers l'IP privée ; SKU dédiés dans `AzureBastionSubnet` **/26** ; **Developer** gratuit, une VM, sans peering.
- **Service endpoint** : option gratuite du sous-réseau ; le service garde son **IP publique** mais voit l'IP privée de la VM ; inutilisable depuis l'on-prem.
- **Private endpoint** : NIC à **IP privée** pour **une** ressource et **une** sous-ressource ; joignable depuis les VNets appairés et l'on-prem ; payant.
- Un private endpoint exige la zone **`privatelink.*`** liée aux VNets qui résolvent ; il ne coupe pas l'accès public : le désactiver sur la ressource.

## Azure Bastion
### Principe
- Service PaaS managé déployé **dans ton VNet** : l'utilisateur se connecte au portail (ou au client natif), Bastion ouvre la session RDP/SSH vers l'**IP privée** de la VM.
- Plus besoin d'IP publique sur les VM ni de 3389/22 exposé sur Internet ; protection contre le scan de ports.
- Le NSG du sous-réseau des VM cibles doit autoriser **3389/22 depuis la plage de l'`AzureBastionSubnet`** (ou depuis `VirtualNetwork`, couvert par la règle par défaut 65000).
- Connexion depuis le portail : *VM → Connect → Bastion*, authentification par mot de passe, clé SSH (fichier local ou **Key Vault**), Microsoft Entra ID (client natif).

### Sous-réseau AzureBastionSubnet et règles NSG
- Nom **exact** `AzureBastionSubnet`, taille **/26 ou plus** (exigence depuis le 2 novembre 2021), dans le **même VNet** et le **même groupe de ressources** que le Bastion, **aucune autre ressource** dedans.
- IP publique **Standard, statique** pour les SKU Basic, Standard, Premium (sauf Premium **private-only**, sans IP publique).
- Zones de disponibilité choisies au déploiement (non modifiables ensuite). IPv6 dual stack en preview.
- NSG sur l'`AzureBastionSubnet` : facultatif, mais s'il existe il doit contenir les règles suivantes.

| Sens | Source / destination | Ports | Raison |
|---|---|---|---|
| Entrant | **Internet** → * | 443 | Sessions des utilisateurs |
| Entrant | **GatewayManager** → * | 443 | Plan de contrôle |
| Entrant | **AzureLoadBalancer** → * | 443 | Sonde de santé |
| Entrant | **VirtualNetwork** → **VirtualNetwork** | 8080, 5701 | Communication interne du data plane |
| Sortant | * → **VirtualNetwork** | 22, 3389 | Vers les VM cibles |
| Sortant | * → **AzureCloud** | 443 | Diagnostics, métriques |
| Sortant | **VirtualNetwork** → **VirtualNetwork** | 8080, 5701 | Data plane |
| Sortant | * → **Internet** | 80 | Validation de session et de certificats |

### Les quatre SKU de Bastion

| SKU | À retenir |
|---|---|
| **Developer** | **Gratuit**, infrastructure **partagée**, **une connexion à la fois** (une VM), **pas de peering**, ni `AzureBastionSubnet` ni IP publique ; dev/test |
| **Basic** | Dédié, **2 instances fixes** (≈ 40 RDP / 80 SSH simultanées), **VNets appairés OK** |
| **Standard** | Basic + **client natif**, **IP-based connection**, **port personnalisé**, **shareable link**, upload/download de fichiers, RDP vers Linux / SSH vers Windows, désactiver le copier/coller, **host scaling 2 à 50 instances** (20 RDP + 40 SSH par instance) |
| **Premium** | Standard + **session recording** (vers un blob via SAS) + déploiement **private-only** ; SSH command logging et RDP/SSH Vision en preview ; recommandé en production |

- Developer : régions limitées (dont France Central, West Europe, North Europe, Germany West Central, Sweden Central, Switzerland North, UK South) ; ACL réseau possibles (`--network-acls-ips`) ; une seule session active par ressource : ouvrir une nouvelle session coupe la précédente.
- Tous les SKU : intégration **Key Vault** (clés SSH), **Kerberos**, audio.
- Transfert de données sortant : **5 Go/mois** gratuits, puis facturé.
- Changement de SKU : on peut **monter** (environ 10 min), **pas descendre** (supprimer et recréer). Passer de Developer à un SKU dédié exige d'ajouter l'`AzureBastionSubnet` /26 et une IP publique Standard.
- SKU par défaut : **Standard**, aussi bien avec *Deploy Bastion* (paramètres par défaut du portail, depuis *VM ou VNet → Connect → Bastion*) qu'avec `az network bastion create` sans `--sku`. Pour un autre SKU : *Configure manually* (portail) ou `--sku`.

### Client natif et fonctions du SKU Standard
- Le **client natif** (mstsc, ssh local) passe par la CLI : `az network bastion ssh`, `az network bastion rdp` (Windows), `az network bastion tunnel` ; exige **Standard ou Premium** et l'option *Native client support* (`--enable-tunneling`).
- **IP-based connection** (`--enable-ip-connect`) : se connecter à une IP privée (VM on-prem via VPN/ER, autre VNet appairé).
- **Shareable link** : URL pour un utilisateur sans accès au portail.
```bash
az network bastion create -g rg-net -n bas-dev --sku Developer --vnet-name vnet-spoke1
az network public-ip create -g rg-net -n pip-bas --sku Standard
az network bastion create -g rg-net -n bas-std --sku Standard --vnet-name vnet-hub \
  --public-ip-address pip-bas --enable-tunneling --enable-ip-connect --scale-units 2
az network bastion update -g rg-net -n bas-std --enable-tunneling true
az network bastion ssh -g rg-net -n bas-std --target-resource-id $VM_ID --auth-type ssh-key \
  --username azureuser --ssh-key ~/.ssh/id_rsa
az network bastion rdp -g rg-net -n bas-std --target-resource-id $VM_ID
az network bastion tunnel -g rg-net -n bas-std --target-resource-id $VM_ID --resource-port 22 --port 2222
```
- Options CLI : `--sku {Basic, Developer, Premium, Standard}`, `--file-copy`, `--disable-copy-paste`, `--kerberos`, `--session-recording`, `--shareable-link`, `--network-acls-ips` (Developer), `--zones`, `--auth-type {password, ssh-key, AAD}`.

## Service endpoints : le sous-réseau vers le service
### Fonctionnement
- Activé **par sous-réseau** et **par service** (`Microsoft.Storage`, `Microsoft.Sql`…).
- Effet : ajout d'une route système **`VirtualNetworkServiceEndpoint`** vers les préfixes publics du service, **pour ce sous-réseau uniquement** ; cette route ne peut pas être surchargée, même par une UDR 0/0 ([03 — Routage UDR](03-routage-udr.md)).
- Le trafic arrive au service avec l'**IP privée** de la VM comme source, ce qui permet une **virtual network rule** dans le pare-feu du service (ex. *Storage → Networking → Virtual networks*, [01 — Accès stockage](../02-stockage/01-acces.md)).
- L'**IP du service reste publique** et le **DNS ne change pas**.
- **Gratuit**, sans limite de nombre ; Microsoft recommande désormais **Private Link** pour un accès sécurisé.

### Services GA
`Microsoft.Storage`, `Microsoft.Storage.Global` (comptes d'autres régions), `Microsoft.Sql` (Azure SQL, Synapse, MariaDB), `Microsoft.AzureCosmosDB`, `Microsoft.KeyVault`, `Microsoft.ServiceBus`, `Microsoft.EventHub`, `Microsoft.Web`, `Microsoft.CognitiveServices`, `Microsoft.ContainerRegistry`.

### Règles et limites
- **SQL : même région** que le VNet. Storage : `Microsoft.Storage` pour les comptes de la **même région**, `Microsoft.Storage.Global` pour **toutes les régions** (un seul des deux par sous-réseau). Autres services : toute région.
- Les service endpoints ne supportent pas **IPv6**.
- Ressource dans le même abonnement ou un autre du **même tenant** (Storage et Key Vault acceptent un autre tenant).
- **Pas depuis l'on-prem** : pour le trafic on-prem, autoriser les IP publiques NAT dans le pare-feu du service (ou utiliser un private endpoint).
- **VNet appairé** : activer le service endpoint sur **ses propres** sous-réseaux.
- À l'activation, les **connexions TCP ouvertes** vers le service sont **coupées** (bascule d'IP source publique → privée) et les règles de pare-feu basées sur l'IP publique de la VM cessent de correspondre.
- Écriture sur le sous-réseau suffisante pour activer ; pour **ajouter la virtual network rule** côté service, permission `Microsoft.Network/virtualNetworks/subnets/joinViaServiceEndpoint/action` sur le sous-réseau.
- Nombre de virtual network rules par ressource : **Storage 400** par compte (avec aussi 400 IP rules, 200 resource instance rules et 200 private endpoints par compte), SQL 128, Key Vault 200, Cosmos DB 64, Event Hubs / Service Bus 128.
- TCP uniquement (le ping ICMP vers le service n'est pas concerné) ; le trafic des **disques managés** de VM n'utilise pas le service endpoint.
```bash
az network vnet subnet update -g rg-net --vnet-name vnet-hub -n snet-app --service-endpoints Microsoft.Storage Microsoft.KeyVault
az storage account network-rule add -g rg-data --account-name stdata01 --vnet-name vnet-hub --subnet snet-app
az storage account update -g rg-data -n stdata01 --default-action Deny
```

### Service endpoint policy
- **Storage uniquement**, GA : liste blanche de comptes Storage (par compte, groupe de ressources ou abonnement) appliquée au sous-réseau ; **tout le reste est refusé** (anti-exfiltration).
- La politique et le VNet : **même région et même abonnement** ; le compte Storage peut être dans un autre abonnement ou tenant.
- Plusieurs politiques par sous-réseau ; ne s'applique pas au trafic on-prem ; gratuite.
- Limites : 500 politiques par abonnement, 100 par sous-réseau, 200 ressources par définition.

## Private endpoints : le service dans ton VNet
### Ce que c'est
- Une **interface réseau** (en lecture seule, gérée par Azure) avec une **IP privée** d'un sous-réseau de ton VNet, connectée via **Private Link** à **une** ressource (compte Storage, SQL, Key Vault, Web App…) et **une sous-ressource** (*group ID*).
- Sous-ressources Storage : `blob`, `table`, `queue`, `file`, `web`, `dfs` (et `_secondary`) : **un PE par sous-ressource** (blob et file = 2 PE). Storage : compte **GPv2** requis.
- IP **dynamique** par défaut mais qui **ne change jamais** pendant la vie du PE ; IP statique possible (sauf quelques services comme AKS, App Gateway, HDInsight, coffres Recovery Services).
- Le PE est dans **la même région et le même abonnement que le VNet** ; la ressource cible peut être dans une **autre région**.
- Joignable depuis : le même VNet, les **VNets appairés** (régional et global), l'**on-prem** via VPN ou ExpressRoute.
- Connexions **unidirectionnelles** : le client initie vers le service, pas l'inverse.
- **Pas de PE dans un sous-réseau délégué** ([01 — VNet et sous-réseaux](01-vnet-sous-reseaux.md)).
- Payant : à l'heure + au Go traité (entrant et sortant).

### Approbation

| Mode | Quand | Détail |
|---|---|---|
| **Automatique** | L'auteur a les droits sur la ressource cible | Permission `Microsoft.<Provider>/<type>/privateEndpointConnectionsApproval/action` |
| **Manuel** | Ressource d'un autre propriétaire (ou connexion par **alias** à un Private Link service) | État **Pending** → le propriétaire approuve ou rejette |

- États : **Approved**, **Pending**, **Rejected**, **Disconnected** ; seul **Approved** fait passer le trafic.

### Network policies : NSG et UDR sur le private endpoint
- Par défaut, NSG et UDR ne s'appliquent pas au PE. Activer les *private endpoint network policies* du sous-réseau (NSG, UDR, ou les deux) pour qu'ils s'appliquent.
- Les règles effectives ne s'affichent pas sur la NIC du PE ; avec une NVA, Microsoft recommande du **SNAT** pour un retour symétrique.
```bash
SA_ID=$(az storage account show -g rg-data -n stdata01 --query id -o tsv)
az network vnet subnet update -g rg-net --vnet-name vnet-hub -n snet-pe --private-endpoint-network-policies Enabled
az network private-endpoint create -g rg-net -n pe-blob --vnet-name vnet-hub --subnet snet-pe \
  --private-connection-resource-id $SA_ID --group-id blob --connection-name pe-blob-conn
az storage account update -g rg-data -n stdata01 --public-network-access Disabled
```
```powershell
$sa = Get-AzStorageAccount -ResourceGroupName rg-data -Name stdata01
$conn = New-AzPrivateLinkServiceConnection -Name pe-blob-conn -PrivateLinkServiceId $sa.Id -GroupId blob
$vnet = Get-AzVirtualNetwork -Name vnet-hub -ResourceGroupName rg-net
$snet = $vnet.Subnets | Where-Object Name -eq snet-pe
New-AzPrivateEndpoint -Name pe-blob -ResourceGroupName rg-net -Location francecentral -Subnet $snet -PrivateLinkServiceConnection $conn
```

## DNS du private endpoint : la zone privatelink
### Chaîne de résolution
1. La VM demande `stdata01.blob.core.windows.net`.
2. Le DNS public renvoie un **CNAME** `stdata01.privatelink.blob.core.windows.net`.
3. Si le résolveur de la VM voit la **zone privée** `privatelink.blob.core.windows.net` (zone **liée** au VNet), il renvoie l'enregistrement **A 10.0.2.4** (IP du PE).
4. Sinon, la résolution continue sur Internet et renvoie l'**IP publique** (et l'accès échoue si l'accès public est désactivé).

### Zones à connaître

| Service (sous-ressource) | Zone privée |
|---|---|
| Storage blob / table / queue / file / web / dfs | `privatelink.blob.core.windows.net`, `privatelink.table…`, `privatelink.queue…`, `privatelink.file…`, `privatelink.web…`, `privatelink.dfs.core.windows.net` |
| Azure SQL Database (`sqlServer`) | `privatelink.database.windows.net` |
| Key Vault (`vault`) | `privatelink.vaultcore.azure.net` |
| Cosmos DB (`Sql`) | `privatelink.documents.azure.com` |
| App Service / Functions (`sites`) | `privatelink.azurewebsites.net` |
| Container Registry (`registry`) | `privatelink.azurecr.io` |

### Configurer le DNS
- **DNS zone group** sur le PE : crée et maintient automatiquement l'enregistrement A dans la zone (seulement avec les **noms de zone recommandés**).
- **Lier** la zone à **chaque VNet** dont les clients résolvent le nom (un VNet **appairé** mais **non lié** obtient l'IP publique).
- **On-prem** : forwarder conditionnel vers un **Azure DNS Private Resolver** (inbound endpoint) ou un DNS dans Azure qui transfère vers `168.63.129.16` ([06 — DNS](06-dns.md)).
- Ne pas regrouper plusieurs services dans la même zone ; le fichier **hosts** ne sert qu'aux tests.
- Option *Fallback to Internet* sur un lien de zone : si l'enregistrement est absent, résolution publique.
- Après un changement de résolution vers un partage **Azure Files**, remonter le partage.
```bash
az network private-dns zone create -g rg-net -n privatelink.blob.core.windows.net
az network private-dns link vnet create -g rg-net -z privatelink.blob.core.windows.net -n link-hub \
  --virtual-network vnet-hub --registration-enabled false
az network private-endpoint dns-zone-group create -g rg-net --endpoint-name pe-blob -n default \
  --private-dns-zone privatelink.blob.core.windows.net --zone-name blob
nslookup stdata01.blob.core.windows.net   # depuis une VM du VNet lié : 10.0.2.4
```

## Tableaux de comparaison / de décision

| | Service endpoint | Private endpoint (Private Link) |
|---|---|---|
| Ce que c'est | Option **du sous-réseau** vers un service | **NIC avec IP privée** pour **une ressource** et une sous-ressource |
| Chemin du trafic | Backbone, route `VirtualNetworkServiceEndpoint`, source = IP privée de la VM | Vers l'IP privée du PE, puis Private Link |
| IP du service | Reste **publique** | **Privée** (dans ton VNet) |
| DNS | Inchangé | Zone **`privatelink.*`** obligatoire, liée aux VNets |
| Depuis l'on-prem (VPN/ER) | **Non** | **Oui** (+ forwarder / DNS Private Resolver) |
| Depuis un VNet appairé | Seulement si activé sur **ses** sous-réseaux | **Oui** (régional et global) |
| Côté service | *Virtual network rule* | Peut **désactiver l'accès public** |
| Exfiltration | Tous les comptes du service, sauf **service endpoint policy** (Storage) | Limité à **la** ressource |
| Région | Storage : même région (`Microsoft.Storage`) ou toutes (`Microsoft.Storage.Global`) ; **SQL : même région** | PE dans la région du VNet ; ressource n'importe où |
| Coût | **Gratuit** | Payant (heure + Go) |

| Besoin | Réponse |
|---|---|
| RDP vers 1 VM de test, gratuit | Bastion **Developer** |
| SSH via le client natif vers des VM de spokes appairés | Bastion **Standard** (moins cher que Premium) |
| Enregistrer les sessions | Bastion **Premium** |
| Storage depuis l'on-prem via ExpressRoute, accès public coupé | **Private endpoint** + zone `privatelink` + forwarder |
| Sécuriser vite et gratuitement un compte Storage pour un sous-réseau | **Service endpoint** + virtual network rule |
| Empêcher l'exfiltration vers d'autres comptes Storage | **Service endpoint policy** ou private endpoint |

## Pièges d'examen
- Choisir un **service endpoint** pour un accès depuis l'**on-prem** : il faut un **private endpoint**.
- Créer un PE sans **lier** la zone `privatelink` au VNet client : le nom résout l'IP publique.
- Croire qu'un VNet **appairé** voit la zone privée du hub : il doit être **lié** lui aussi.
- Croire qu'un seul PE couvre **blob et file** : un PE par sous-ressource.
- Penser que le PE **désactive** l'accès public : il faut le couper sur la ressource.
- Prendre Bastion **Basic** pour le client natif, ou **Developer** pour un VNet appairé : Standard (ou Premium) / Basic+.
- Créer l'`AzureBastionSubnet` en **/27** : minimum **/26**.
- Vouloir **descendre** de Standard à Basic : impossible, supprimer et recréer.
- Oublier que l'activation d'un service endpoint **coupe** les connexions TCP existantes vers le service.
- Utiliser un service endpoint SQL vers un serveur d'une **autre région** : non supporté (même région).

## Questions flash
1. Taille et nom du sous-réseau d'un Bastion Standard ?
<details><summary>Réponse</summary>

`AzureBastionSubnet`, **/26 ou plus**, dans le même VNet et le même RG, sans autre ressource.
</details>

2. Quel SKU Bastion est gratuit et quelles sont ses limites ?
<details><summary>Réponse</summary>

**Developer** : partagé, **une VM à la fois**, **pas de peering**, régions limitées, dev/test.
</details>

3. Quel SKU minimum pour `az network bastion ssh` ?
<details><summary>Réponse</summary>

**Standard** (avec *Native client support* / `--enable-tunneling`).
</details>

4. Quel SKU Bastion enregistre les sessions ?
<details><summary>Réponse</summary>

**Premium**.
</details>

5. Un service endpoint change-t-il l'IP du compte Storage ?
<details><summary>Réponse</summary>

**Non** : le service garde son IP publique ; seule l'IP source vue par le service devient l'IP privée de la VM.
</details>

6. Combien de private endpoints pour accéder au blob **et** aux files d'un compte ?
<details><summary>Réponse</summary>

**Deux** (un par sous-ressource).
</details>

7. Quelle zone DNS privée pour un PE Key Vault ?
<details><summary>Réponse</summary>

`privatelink.vaultcore.azure.net`.
</details>

8. Un PE peut-il être dans un sous-réseau délégué ?
<details><summary>Réponse</summary>

**Non**.
</details>

9. Quel est le seul état de connexion d'un PE qui laisse passer le trafic ?
<details><summary>Réponse</summary>

**Approved** (les autres : Pending, Rejected, Disconnected).
</details>

10. Quelle fonction limite un sous-réseau à certains comptes Storage seulement, avec des service endpoints ?
<details><summary>Réponse</summary>

Une **service endpoint policy** (Storage uniquement).
</details>

## Points non confirmés
- Virtual network rules d'un compte Storage : la FAQ Virtual Network affiche encore **200**, alors que la doc Azure Storage (pare-feu et objectifs de scalabilité) donne **400** par compte. La fiche retient 400 ; 200 correspond aux resource instance rules et aux private endpoints par compte.

## Sources
- https://learn.microsoft.com/en-us/azure/bastion/bastion-sku-comparison — SKU Developer/Basic/Standard/Premium, instances, fonctions, montée de SKU, régions Developer
- https://learn.microsoft.com/en-us/azure/bastion/configuration-settings — AzureBastionSubnet /26, IP publique Standard, ports, session recording, zones
- https://learn.microsoft.com/en-us/azure/bastion/bastion-nsg — règles NSG de l'AzureBastionSubnet et des VM cibles
- https://learn.microsoft.com/en-us/cli/azure/network/bastion — `az network bastion create/ssh/rdp/tunnel/update`, `--sku` par défaut Standard, options
- https://learn.microsoft.com/en-us/azure/bastion/quickstart-host-portal — *Deploy Bastion* (défaut) = SKU Standard, *Configure manually*, Developer
- https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-service-endpoints-overview — fonctionnement, services GA, régions, on-prem, coupure TCP, gratuit
- https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-service-endpoint-policies-overview — service endpoint policies (Storage)
- https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-faq — permission joinViaServiceEndpoint, limites de virtual network rules (SQL, Key Vault, Cosmos DB, Event Hubs, Service Bus)
- https://learn.microsoft.com/en-us/azure/storage/common/storage-network-security — 400 virtual network rules et 400 IP rules par compte, `Microsoft.Storage` (même région) vs `Microsoft.Storage.Global`
- https://learn.microsoft.com/en-us/azure/storage/common/scalability-targets-standard-account — 400 VNet rules, 400 IP rules, 200 resource instance rules, 200 private endpoints par compte
- https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-overview — propriétés, approbation, états, sous-ressources, network policies, région
- https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-dns — zones privatelink, CNAME, DNS zone group, on-prem, fallback to Internet
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences Bastion, service endpoints, private endpoints
