# Accès au stockage — AZ-104
> Fiche détaillée du sujet « Accès » de la mind map de [02 — Stockage](../02-stockage.md). Domaine officiel : **Implement and manage storage (15–20 %)**, sous-domaine **Configure access to storage** (firewalls and virtual networks, SAS tokens, stored access policies, access keys, identity-based access for Azure Files).

## L'essentiel en 5 lignes
- Le principe : deux portes successives. Le **réseau** (pare-feu) décide d'où l'on vient, puis l'**autorisation** (Entra, clé ou SAS) décide qui l'on est.
- **Pare-feu** : règle par défaut **Deny**, puis exceptions (VNet rule, IP rule publique, resource instance, trusted services) ; il filtre le plan de données seulement.
- Trois **SAS** : **user delegation** (Entra, 7 jours, recommandé), **service** (clé, un service, stored access policy possible), **account** (clé, plusieurs services).
- Deux **clés** = accès total ; rotation en quatre étapes ; désactiver **Shared Key** ne laisse que Entra et le user delegation SAS.
- **Azure Files** par identité (SMB) : une source par compte, puis rôle RBAC sur le partage **et** ACL NTFS ; la plus restrictive gagne.

## Pare-feu et réseaux virtuels

### Accès public et règle par défaut
Onglet *Networking* > *Firewalls and virtual networks* (ou *Public network access*) du compte :

| Réglage | Effet | Valeur ARM |
|---|---|---|
| **Enable** + *Enable from all networks* | Tout Internet passe (sous réserve d'authentification) | `publicNetworkAccess: Enabled`, `defaultAction: Allow` |
| **Enable** + *Enable from selected virtual networks and IP addresses* | Seules les exceptions passent | `defaultAction: Deny` |
| **Disable** | Plus d'accès public ; reste le **private endpoint** | `publicNetworkAccess: Disabled` |
| **Secure by perimeter** | Accès gouverné par un **network security perimeter** | `SecuredByPerimeter` |

- Le pare-feu s'applique à **tous les protocoles** du plan de données : REST (Blob, Queue, Table, Data Lake) **et SMB** pour Azure Files. Il ne s'applique **pas** au plan de contrôle : créer un conteneur via ARM, lire la configuration ou lister les clés reste possible depuis n'importe où.
- Il n'a aucun effet sur le trafic des **disques de VM** (managed disks), qui ne passe pas par le compte.
- Repasser à *Disabled* **garde** les resource instance rules et les exceptions trusted services : elles ont la priorité la plus haute.
- Piège ARM/Bicep : un modèle avec `publicNetworkAccess: Disabled` laisse `defaultAction: Allow` (Defender le signale) ; le portail et la CLI mettent `Deny`. Fixe les deux explicitement.

```bash
# Restreindre puis ouvrir les exceptions
az storage account update -g rg -n monsa --default-action Deny --bypass AzureServices Logging Metrics
az storage account update -g rg -n monsa --public-network-access Disabled   # Enabled | Disabled | SecuredByPerimeter
```

### VNet rule : le sous-réseau doit avoir un service endpoint
- Une VNet rule autorise un **sous-réseau** qui a le **service endpoint** `Microsoft.Storage` (comptes de la **même région**) ou `Microsoft.Storage.Global` (comptes de **toutes les régions**) ; **un seul des deux** par sous-réseau. Le portail l'active pour toi quand tu ajoutes le VNet.
- Le VNet peut être dans **un autre abonnement, un autre tenant, une autre région**. **400 VNet rules** max par compte.
- Tant que le sous-réseau n'est pas ajouté, ses requêtes prennent un **403**. Avec le service endpoint, le trafic arrive avec l'**IP privée** de la VM : les IP rules n'ont alors plus d'effet pour ce sous-réseau.
- Une VNet rule donne aussi accès au **secondaire RA-GRS** : prévois la région pairée dans ton PRA.
- Supprimer puis recréer un sous-réseau du même nom **fait perdre** l'accès : il faut recréer la règle.
- Fonctionnement réseau des service endpoints (services couverts, limites, service endpoint policies) : voir [Accès privé](../04-reseau/05-acces-prive.md).

```bash
az network vnet subnet update -g rg --vnet-name vnet1 -n snet-app --service-endpoints Microsoft.Storage
az storage account network-rule add -g rg --account-name monsa --vnet-name vnet1 --subnet snet-app
az storage account network-rule list -g rg --account-name monsa
```
```powershell
Add-AzStorageAccountNetworkRule -ResourceGroupName rg -Name monsa -VirtualNetworkResourceId $subnet.Id
Update-AzStorageAccountNetworkRuleSet -ResourceGroupName rg -Name monsa -DefaultAction Deny
```

### Service endpoint ou private endpoint pour un compte de stockage ?

| Critère | Service endpoint + VNet rule | Private endpoint |
|---|---|---|
| Adresse du compte | Reste **publique** | **IP privée** dans ton VNet (un PE par sous-ressource : blob, file…) |
| Accès depuis l'on-prem (VPN, ExpressRoute) | Non | **Oui** |
| Accès public *Disabled* | Ne marche plus | **Seule option** |
| Coût | Gratuit | Payant (heure + données) |
| Limite par compte | 400 VNet rules | 200 private endpoints |

- Règle de choix : VM Azure, solution rapide et gratuite → **service endpoint** ; on-prem privé ou accès public coupé → **private endpoint**. DNS `privatelink`, approbation et network policies : voir [Accès privé](../04-reseau/05-acces-prive.md).

### IP rules : publiques IPv4 seulement
- Adresses ou plages **publiques IPv4** ; pas de RFC 1918 (`10.x`, `172.16–31.x`, `192.168.x`). Les préfixes **/31 et /32 ne sont pas acceptés** en CIDR : saisis l'adresse seule. **400 IP rules** max.
- Les IP rules **n'ont aucun effet** sur :
  - les requêtes qui viennent de la **même région Azure** que le compte (adresses Azure privées) ;
  - les clients de la région pairée qui ont un service endpoint ;
  - les services Azure déployés dans la même région.
- ExpressRoute en **Microsoft peering** : autoriser les IP de NAT utilisées par le circuit.
- Un SAS avec `sip` **ne contourne jamais** le pare-feu : il ne fait que restreindre en plus.

```bash
az storage account network-rule add -g rg --account-name monsa --ip-address 203.0.113.10
az storage account network-rule add -g rg --account-name monsa --ip-address 198.51.100.0/24
```

### Resource instances et services de confiance
- **Resource instance rule** : autorise une ressource précise (un workspace Synapse, une Data Factory, un Search…) identifiée par son ID, dans le **même tenant** (n'importe quel abonnement). **200 max**. La règle ouvre le **chemin réseau** ; l'accès aux données dépend des **rôles RBAC** de l'identité managée de la ressource.
- **Exceptions** (`--bypass`, défaut `AzureServices`) :
  - `AzureServices` = *Allow Azure services on the trusted services list to access this storage account* (Backup, Event Grid, Monitor, Site Recovery…) ; l'assistant de création l'active toujours ;
  - `Logging` et `Metrics` = lecture des journaux et métriques depuis n'importe où ;
  - `None` = aucune exception.

```bash
az storage account network-rule add -g rg --account-name monsa \
  --resource-id /subscriptions/<sub>/resourceGroups/rg/providers/Microsoft.Synapse/workspaces/ws1 --tenant-id <tenant>
```
```powershell
Add-AzStorageAccountNetworkRule -ResourceGroupName rg -Name monsa -TenantId <tenant> -ResourceId <id>
Update-AzStorageAccountNetworkRuleSet -ResourceGroupName rg -Name monsa -Bypass AzureServices,Metrics,Logging
```

```bicep
resource sa 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: 'monsa'
  location: location
  sku: { name: 'Standard_ZRS' }
  kind: 'StorageV2'
  properties: {
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Deny'
      bypass: 'AzureServices'
      ipRules: [ { value: '203.0.113.10', action: 'Allow' } ]
      virtualNetworkRules: [ { id: subnetId, action: 'Allow' } ]
    }
  }
}
```

## Signatures d'accès partagé (SAS)

### Les trois types

| | User delegation SAS | Service SAS | Account SAS |
|---|---|---|---|
| Signé avec | **Clé de délégation** demandée avec une identité **Entra** | Clé du compte (Shared Key) | Clé du compte (Shared Key) |
| Services | Blob (et Data Lake), Queue, Table, Azure Files (Queue, Table, Files : version de signature 2025-07-05 ou plus) | **Un seul** service | **Un ou plusieurs** services + opérations de niveau service (Get/Set Service Properties, Get Service Stats) |
| Stored access policy | **Non**, ad hoc uniquement | **Oui** (optionnel) | **Non**, ad hoc uniquement |
| Durée max | **7 jours** (vie de la clé de délégation) | Pas de plafond technique (voir *SAS expiration policy*) | Idem |
| Révocation | **Revoke User Delegation Keys** (le plus rapide) ou retrait du rôle RBAC | Supprimer / renommer / expirer la policy ; sinon rotation de la clé | Rotation de la clé |
| Si Shared Key désactivé | Fonctionne | **403** | **403** |
| Recommandé par Microsoft | **Oui** | | |

- La création d'un SAS est **locale** (calcul HMAC) : elle n'est **pas auditée** et Azure ne compte pas les SAS émis. Seule l'utilisation apparaît dans les logs.
- Toujours en **HTTPS** (`spr=https`) ; mettre `st` **15 minutes dans le passé** (décalage d'horloge). Signature invalide ou expirée = **403**.
- Copie entre comptes (AzCopy) : **Entra ID des deux côtés** (les deux comptes dans le **même tenant**) **ou** SAS. Une copie blob ↔ fichier exige un **SAS**, **même dans le même compte**.

### User delegation SAS
- Étape 1 : obtenir une **clé de délégation** (*Get User Delegation Key*), valable **7 jours max**. Étape 2 : signer le SAS avec. Si `se` dépasse l'expiration de la clé, le SAS meurt quand même à l'expiration de la clé.
- Permission requise : `Microsoft.Storage/storageAccounts/blobServices/generateUserDelegationKey`, assignée au niveau **compte, groupe de ressources ou abonnement** (pas conteneur). Rôles qui l'incluent : *Contributor*, *Storage Account Contributor*, *Storage Blob Data Owner / Contributor / Reader*, *Storage Blob Delegator* (et *Storage Queue / Table / File Delegator*).
- Si l'identité n'a un rôle data qu'au niveau **conteneur**, ajoute *Storage Blob Delegator* au niveau compte.
- Services : Blob et Data Lake depuis toujours ; **Queue, Table et Azure Files** avec une signature de version **2025-07-05** ou plus récente. Une question écrite avant 2025 peut encore supposer « Blob seulement ».
- Les permissions effectives = intersection des permissions du SAS et des droits RBAC (ou ACL ADLS) de l'identité qui a demandé la clé.
- Révocation : `az storage account revoke-delegation-keys` (toutes les clés du compte) ou retrait du rôle (effet retardé par le cache).
- Nouveau (version de service 2025-07-05+) : **user-bound user delegation SAS** avec `sduoid` ; l'utilisateur final doit aussi présenter un jeton Entra. Propriété de compte `requireUserBoundUserDelegationSas` (défaut false). Peu probable à l'examen.

```bash
az storage container generate-sas --account-name monsa --name raw --permissions rl \
  --expiry 2027-07-03T00:00Z --auth-mode login --as-user -o tsv
az storage account revoke-delegation-keys -g rg -n monsa
```
```powershell
$ctx = New-AzStorageContext -StorageAccountName monsa -UseConnectedAccount
New-AzStorageContainerSASToken -Context $ctx -Name raw -Permission rl -ExpiryTime (Get-Date).AddDays(2)
Revoke-AzStorageAccountUserDelegationKeys -ResourceGroupName rg -StorageAccountName monsa
```

### Service SAS et stored access policy
- **Stored access policy** = politique nommée posée sur un **conteneur, partage, file d'attente ou table** ; le SAS la référence par `si=<id>`.
- **5 policies max** par ressource (la 6e renvoie **400**). Identifiant jusqu'à 64 caractères.
- Un paramètre (début, fin, permissions) est **soit** dans le SAS, **soit** dans la policy, **jamais les deux**.
- Une modification met jusqu'à **30 s** à s'appliquer (403 possibles entre-temps).
- Révoquer un service SAS lié : **supprimer** la policy, **changer son identifiant**, ou mettre son **expiration dans le passé**. Supprimer toutes les policies : *Set Container ACL* avec un corps vide.

```bash
az storage container policy create --account-name monsa --container-name raw --name pol-read \
  --permissions rl --expiry 2027-12-31T00:00Z
az storage container generate-sas --account-name monsa --name raw --policy-name pol-read
az storage container policy update --account-name monsa --container-name raw --name pol-read --expiry 2020-01-01T00:00Z
az storage container policy delete --account-name monsa --container-name raw --name pol-read
```

### Account SAS
- Reconnaissable à `ss` (services `b`, `f`, `q`, `t`) et `srt` (types de ressources `s` service, `c` conteneur, `o` objet).
- Seul SAS capable de couvrir **plusieurs services** avec un jeton, ou des opérations de **niveau service**.

```bash
az storage account generate-sas --account-name monsa --services bq --resource-types sco \
  --permissions rl --expiry 2027-07-01T12:00Z --https-only
```
```powershell
New-AzStorageAccountSASToken -Service Blob,Queue -ResourceType Service,Container,Object -Permission rl `
  -ExpiryTime (Get-Date).AddHours(4) -Protocol HttpsOnly -Context $ctxKey
```

### Anatomie d'une URL SAS
```text
# Account SAS : ss + srt
https://monsa.blob.core.windows.net/raw?sv=2022-11-02&ss=b&srt=co&sp=rl&st=2027-07-01T08:00Z&se=2027-07-01T12:00Z&spr=https&sip=203.0.113.10&sig=XXXX
# Service SAS avec stored access policy : si
https://monsa.blob.core.windows.net/raw?sv=2022-11-02&sr=c&si=pol-read&sig=XXXX
# User delegation SAS : skoid, sktid, skt, ske, sks, skv
https://monsa.blob.core.windows.net/raw/f.csv?sv=2022-11-02&sr=b&sp=r&se=2027-07-02T08:00Z&skoid=<objectId>&sktid=<tenantId>&skt=2027-07-01T08:00Z&ske=2027-07-02T08:00Z&sks=b&skv=2022-11-02&spr=https&sig=XXXX
```

| Paramètre | Sens | Présent dans |
|---|---|---|
| `sv` | Version de l'API de signature | Tous |
| `ss` / `srt` | Services / types de ressources | Account SAS |
| `sr` | Ressource : `b` blob, `c` conteneur, `d` répertoire (avec `sdd`), `bs` snapshot, `bv` version ; `f` fichier, `s` partage | Service et user delegation SAS |
| `sp` | Permissions : `r`, `a`, `c`, `w`, `d`, `x` (supprimer une version), `l`… | Tous (sauf si fourni par la policy) |
| `st` / `se` | Début / fin (UTC) | Tous |
| `sip` / `spr` | Plage IP / protocole | Optionnels |
| `si` | Identifiant de la stored access policy | Service SAS |
| `skoid`, `sktid`, `skt`, `ske`, `sks`, `skv` | Identité, tenant, début, fin, service (`b`) et version de la clé de délégation | User delegation SAS |
| `sig` | Signature HMAC-SHA256 | Tous |

### SAS expiration policy
- Réglage du compte : *Configuration* > *Allow recommended upper limit for shared access signature (SAS) expiry interval*. Format `jours.hh:mm:ss`.
- S'applique aux **user delegation, service et account SAS** (pas aux user delegation SAS via HDFS ni aux service SAS liés à une stored access policy). Un user delegation SAS reste de toute façon limité à 7 jours.
- Action : **Log** (défaut, la requête passe et le log `SasExpiryStatus` la signale) ou **Block** (la requête est refusée). Un SAS « hors politique » = intervalle trop long **ou** pas de `st` (le début devient obligatoire dès qu'une politique existe).
- Prérequis possible : avoir tourné les deux clés une fois (sinon `keyCreationTime` est null).
- Azure Policy intégrée : *Storage accounts should have shared access signature (SAS) policies configured*.

```bash
az storage account update -g rg -n monsa --sas-exp 1.00:00:00 --sas-expiration-action Block
```
```powershell
Set-AzStorageAccount -ResourceGroupName rg -Name monsa -SasExpirationPeriod 1.00:00:00 -SasExpirationAction Block
```

## Clés d'accès

### Rotation des clés key1 et key2 sans coupure
- Deux clés de **512 bits** : `key1` (primaire) et `key2` (secondaire). Chacune = accès **total** au compte, tous services.
- **Voir** les clés = action `listkeys` ; **régénérer** = action `regeneratekey`. Rôles : *Owner*, *Contributor*, *Storage Account Contributor*, *Storage Account Key Operator Service Role*. Donc ces rôles « de contrôle » donnent indirectement accès aux données, même sans rôle data.
- Rotation sans coupure, toujours dans cet ordre :
  1. basculer les applications sur `key2` ;
  2. régénérer `key1` ;
  3. rebasculer les applications sur la nouvelle `key1` ;
  4. régénérer `key2`.
- Régénérer une clé **révoque tous les service SAS et account SAS** signés avec elle, pas les user delegation SAS.
- Bonnes pratiques : une seule clé utilisée partout, secret dans **Key Vault**, *key expiration policy* = simple **rappel** de rotation (*Set rotation reminder*, `keyPolicy.keyExpirationPeriodInDays`). Azure Policy intégrée : *Storage account keys should not be expired*.

```bash
az storage account keys list -g rg -n monsa -o table
az storage account keys renew -g rg -n monsa --key primary      # key1 ; --key secondary pour key2
az storage account update -g rg -n monsa --key-exp-days 90      # rappel de rotation
```
```powershell
New-AzStorageAccountKey -ResourceGroupName rg -Name monsa -KeyName key1
Set-AzStorageAccount -ResourceGroupName rg -Name monsa -KeyExpirationPeriodInDay 90
```

### Désactiver l'autorisation par clé (Shared Key)
- Propriété `AllowSharedKeyAccess` : **null par défaut = autorisé**. Portail : *Configuration* > *Allow storage account key access* = *Disabled*. Il faut `Microsoft.Storage/storageAccounts/write` (*Owner*, *Contributor*, *Storage Account Contributor*).
- Effets quand elle vaut `false` :
  - toute requête signée par la clé = **403** ;
  - **service SAS et account SAS refusés** pour tous les services ;
  - seul le **user delegation SAS** et l'accès Entra (OAuth) fonctionnent ;
  - le portail, qui utilise la clé par défaut pour Azure Files, ne peut plus ouvrir les partages ; les fichiers de Cloud Shell stockés dans le compte deviennent inaccessibles ;
  - Storage Explorer et AzCopy doivent passer en Entra (voir Outils plus bas) ; Storage Explorer n'ouvre plus les partages de fichiers.
- **Obligatoire** pour que l'**accès conditionnel** Entra s'applique au compte (sinon on contourne Entra avec la clé).
- Démarche recommandée (DRAG) : **D**etect (métrique *Transactions* filtrée par *Authentication* = *Account Key* / *SAS*, ou KQL sur `StorageBlobLogs` champ `AuthenticationType`), **R**emediate, **A**udit, **G**overn avec Azure Policy *Storage accounts should prevent shared key access* (Audit puis Deny, effet jusqu'à 30 min).

```bash
az storage account update -g rg -n monsa --allow-shared-key-access false
```
```powershell
Set-AzStorageAccount -ResourceGroupName rg -Name monsa -AllowSharedKeyAccess $false
```
```bicep
properties: {
  allowSharedKeyAccess: false
  defaultToOAuthAuthentication: true
}
```

Pour les rôles RBAC génériques (portée, héritage, actions vs dataActions), voir [Azure RBAC](../01-identites-gouvernance/02-azure-rbac.md) : retiens que les rôles *Storage … Data …* portent des **dataActions** et que *Owner* n'en a aucune.

## Azure Files : accès par identité

### Sources d'identité
Identité seulement en **SMB** ; **NFS** n'a pas d'authentification par identité (il repose sur le réseau). **Une seule source** par compte, valable pour tous ses partages, et **Kerberos** doit être coché dans les paramètres de sécurité SMB.

| Source | Identités | Clients | À retenir |
|---|---|---|---|
| **AD DS** (on-prem ou VM) | Hybrides, synchronisées vers Entra (Entra Connect) | Windows, Linux | Compte de stockage joint au domaine ; les clients doivent joindre un contrôleur de domaine ; ACL via l'Explorateur ou `icacls` |
| **Microsoft Entra Domain Services** | Cloud-only ou hybrides | Windows, Linux joints au domaine managé | Domaine managé dans Azure |
| **Microsoft Entra Kerberos** | Hybrides **ou cloud-only** | Windows (joints Entra ou hybrides), macOS (preview), **pas Linux** | Pas de contrôleur de domaine à joindre ; exclure l'app du compte de stockage du MFA ; ACL cloud-only via portail ou `RestSetAcls` ; idéal FSLogix / Azure Virtual Desktop |

- **Managed identity pour SMB** (*Enable Managed Identity for SMB*, `--enable-smb-oauth true`) : option distincte, cumulable avec une source ci-dessus, pour des VM ou applications **non jointes à un domaine** (Windows Server 2019+, Ubuntu 22.04/24.04, RHEL 9.6+, SLES 15 SP6+, Azure Linux 3.0). Rôle requis : **Storage File Data SMB MI Admin**. Pas d'ACL par identité.
- Changer de source plus tard est possible (interruption temporaire).
- Ordre de mise en place : activer la source → permission niveau partage → ACL fichiers/dossiers → réseau et DNS (port 445) → montage.

### Niveau partage : rôles RBAC

| Rôle | Ce qu'il donne |
|---|---|
| **Storage File Data SMB Share Reader** | Lecture |
| **Storage File Data SMB Share Contributor** | Lecture, écriture, suppression |
| **Storage File Data SMB Share Elevated Contributor** | + modifier les ACL NTFS |
| **Storage File Data SMB Admin** | Accès admin (équivalent clé sur SMB), prise de possession ; recommandé pour configurer les ACL |
| **Storage File Data SMB Take Ownership** | Prise de possession des fichiers |
| **Storage File Data Privileged Reader / Contributor** | Lecture / écriture **en ignorant les ACL** (REST, portail, AzCopy) |

- Portée : le partage (`.../storageAccounts/<sa>/fileServices/default/fileshares/<partage>`) ou au-dessus.
- **Permission par défaut** au niveau compte, pour **toutes les identités authentifiées** : `None` (à l'initialisation), `StorageFileDataSmbShareReader`, `…Contributor`, `…ElevatedContributor`, `StorageFileDataPrivilegedContributor`, `StorageFileDataPrivilegedReader`, `StorageFileDataSmbAdmin`. Le plus élevé entre défaut et RBAC s'applique. Les **comptes ordinateur** n'ont accès que par cette permission par défaut.
- Identités cloud-only avec assignation individuelle : uniquement avec **Entra Kerberos**. Une assignation met en général jusqu'à **30 min** à s'appliquer.
- Portail : compte > *Data storage* > *Classic file shares* > *Identity-based access*. Storage Explorer exige en plus *Reader and Data Access*.

```bash
az role assignment create --role "Storage File Data SMB Share Contributor" --assignee user@contoso.com \
  --scope /subscriptions/<sub>/resourceGroups/rg/providers/Microsoft.Storage/storageAccounts/monsa/fileServices/default/fileshares/partage
az storage account update -g rg -n monsa --default-share-permission StorageFileDataSmbShareReader
```
```powershell
Set-AzStorageAccount -ResourceGroupName rg -Name monsa -DefaultSharePermission StorageFileDataSmbShareContributor
```

### Niveau fichier et dossier : ACL NTFS
- Les ACL Windows (NTFS) sur dossiers et fichiers s'ajoutent à la couche RBAC : **la plus restrictive des deux gagne** (un Contributor de partage avec une ACL en lecture seule ne fait que lire).
- Outils : **Explorateur Windows** et **`icacls`** pour AD DS, Entra Domain Services et Entra Kerberos hybride ; **portail** ou **RestSetAcls** pour Entra Kerberos (hybride et cloud-only).
- Pour poser les ACL, monter avec un accès admin : rôle **SMB Admin** (recommandé) ou **clé du compte** (moins sûr), ou *Elevated Contributor* avec contrôle total. Monter avec `net use` (pas `New-PSDrive`) pour éditer les ACL.
- La racine a des ACL par défaut (*BUILTIN\Administrators* contrôle total, *Authenticated Users* modification…).

```powershell
net use Z: \\monsa.file.core.windows.net\partage
icacls Z:\finance /grant "CONTOSO\grp-finance:(OI)(CI)M"
icacls Z:\finance
```

### Monter le partage SMB
- Port **TCP 445** sortant (souvent bloqué par les FAI) ; depuis l'on-prem : VPN/ExpressRoute + private endpoint, ou Azure File Sync.
- Hors de la région Azure du compte (on-prem, autre région) : **SMB 3.x** obligatoire sur l'endpoint public ; *Encryption in transit* est activé par défaut.
- Un **SAS ne permet pas** de monter un partage. Méthodes : identité (AD DS / Entra) ou **clé du compte** (NTLMv2, droits admin complets sur le partage, ACL contournées).
- Portail : *File shares* > partage > **Connect** > lettre de lecteur + méthode (*Active Directory or Microsoft Entra* / *Storage account key*) > **Show script**. Garde le suffixe `file.core.windows.net` même avec un private endpoint.
- Client non joint au domaine : `/user:utilisateur@domaine.fqdn`.

```powershell
Test-NetConnection -ComputerName monsa.file.core.windows.net -Port 445
net use Z: \\monsa.file.core.windows.net\partage                                  # identité (machine jointe)
cmdkey /add:monsa.file.core.windows.net /user:localhost\monsa /pass:<clé>          # avec la clé (déconseillé)
New-PSDrive -Name Z -PSProvider FileSystem -Root "\\monsa.file.core.windows.net\partage" -Persist
```

Création des partages, niveaux de facturation, snapshots et soft delete : voir [Données](03-donnees.md). Réglages du compte qui conditionnent l'accès (*Enable storage account key access*, TLS, *Default to Microsoft Entra authorization*) : voir [Compte](02-compte.md).

## Outils : quelle méthode d'authentification ?
Trois façons de prouver qui l'on est au compte : une **identité Entra** (qui doit avoir un rôle data), la **clé du compte** (Shared Key) ou un **SAS**. Chaque outil n'accepte pas tout.

| Outil | Entra ID | Clé du compte | SAS |
|---|---|---|---|
| **Storage Explorer** | Comptes, Blob, ADLS Gen2, Queue, Table ; **pas les partages de fichiers** | Oui (*Account name and key*) ; utilisée par défaut si l'identité peut lister les clés | Oui : chaîne de connexion (compte) ou URL (conteneur, partage, file, table) |
| **AzCopy v10** | `azcopy login` ou `AZCOPY_AUTO_LOGIN_TYPE` : Blob et Files | Non proposée : la doc ne donne que Entra ou SAS | Oui, ajouté à chaque URL |
| **Portail** | Si *Default to Microsoft Entra authorization* est coché, ou par bascule manuelle | Méthode par défaut, notamment pour Azure Files | Non |
| **Azure CLI / PowerShell** | `--auth-mode login` / `New-AzStorageContext -UseConnectedAccount` | `--account-key` / contexte créé avec la clé | `--sas-token` / contexte créé avec le SAS |

- **Storage Explorer** : deux façons d'entrer. *Sign in to Azure* parcourt les abonnements et exige des droits **ARM et données**. *Attach* une ressource avec Entra suffit avec des droits **données** seulement. Aussi : accès anonyme (blob) et émulateur **Azurite**.
- **Partage de fichiers dans Storage Explorer** : il faut un rôle qui liste les clés (*Storage Account Key Operator Service Role*, *Reader and Data Access*, *Contributor*…) ou un SAS. Avec Shared Key désactivé, plus d'accès.
- **Entra ne donne rien sans rôle data** : *Owner* ne lit pas un blob par Entra (il lit seulement les clés). AzCopy : *Storage Blob Data Reader* pour télécharger, *Contributor* ou *Owner* pour envoyer ; Files : *Storage File Data Privileged Reader / Contributor*.
- Installation, commandes `copy` et `sync`, génération de SAS : voir [Comptes](02-compte.md#outils-de-transfert--azcopy-et-storage-explorer).

## Tableaux de comparaison / de décision

**Quel SAS choisir ?**

| Besoin | Choix |
|---|---|
| Accès délégué le plus sûr, sans exposer la clé | **User delegation SAS** |
| Révoquer un SAS **sans tourner la clé** | **Service SAS + stored access policy** |
| Un jeton pour Blob **et** Queue, ou des opérations de niveau service | **Account SAS** |
| Shared Key désactivé | **User delegation SAS** (seul possible) |
| Accès de plus de 7 jours sans clé | Pas de SAS : identité Entra (managed identity + RBAC) |
| Monter un partage SMB | Pas de SAS : identité ou clé |

**Quel mécanisme réseau ?**

| Situation | Solution |
|---|---|
| VM Azure dans un VNet (même région ou non) | **VNet rule** + service endpoint (ou private endpoint) |
| Poste ou serveur on-prem avec IP publique fixe | **IP rule** |
| Accès on-prem privé via VPN / ExpressRoute | **Private endpoint** |
| Service Azure PaaS précis (Synapse, Data Factory) | **Resource instance rule** |
| Azure Backup, Site Recovery, Event Grid | Exception **trusted services** |
| Plus aucun accès public | *Public network access* = **Disabled** + private endpoint |

**Comment révoquer ?**

| Accès à couper | Action |
|---|---|
| Service SAS lié à une policy | Supprimer / renommer / expirer la policy (≤ 30 s) |
| Service SAS ad hoc ou account SAS | Régénérer la clé qui l'a signé |
| User delegation SAS | `revoke-delegation-keys` ou retrait du rôle |
| Tout accès par clé | `allowSharedKeyAccess = false` |
| Un utilisateur sur un partage SMB | Retirer le rôle de partage ou l'ACL NTFS |

## Pièges d'examen
- Ajouter l'**IP privée** d'une VM en IP rule, ou son IP publique alors qu'elle est **dans la même région** : aucun effet → VNet rule (service endpoint) ou private endpoint.
- Croire que le pare-feu bloque le plan de contrôle : lister les clés ou créer un conteneur via ARM marche toujours depuis n'importe où.
- Vouloir lier un **user delegation SAS** ou un **account SAS** à une stored access policy : seul le **service SAS** l'accepte.
- Mettre `se` à 30 jours sur un user delegation SAS : il expire au plus tard avec la clé de délégation (**7 jours**).
- Créer une **6e** stored access policy sur un conteneur : erreur 400.
- Régénérer la clé encore utilisée par l'application (étape 2 avant l'étape 1) : coupure immédiate.
- Désactiver Shared Key et s'étonner que les **service/account SAS** et le portail Azure Files renvoient 403.
- Croire qu'*Owner* ne voit pas les données : il a `listkeys`, donc les clés, donc tout (sauf si Shared Key est désactivé).
- Ouvrir un **partage de fichiers** dans Storage Explorer avec Entra ID : non supporté ; il faut une clé (rôle avec `listkeys`) ou un SAS.
- Configurer **Entra Kerberos** pour des clients **Linux**, ou chercher l'auth par identité pour un partage **NFS** : non supporté.
- Donner *Storage File Data SMB Share Contributor* et oublier les **ACL NTFS** (ou l'inverse) : les deux couches sont nécessaires, la plus restrictive gagne.

## Questions flash
1. Quels sont les quatre types de règles du pare-feu d'un compte de stockage et leurs plafonds ?
<details><summary>Réponse</summary>

VNet rules (400), IP rules (400, IPv4 publiques), resource instance rules (200, même tenant), exceptions trusted services / Logging / Metrics (`--bypass`).
</details>

2. Pourquoi une IP rule ne fonctionne-t-elle pas pour une VM de la même région que le compte ?
<details><summary>Réponse</summary>

Le trafic intra-région utilise des adresses Azure privées, que les IP rules ne voient pas. Il faut une VNet rule (service endpoint `Microsoft.Storage`) ou un private endpoint.
</details>

3. Différence entre `Microsoft.Storage` et `Microsoft.Storage.Global` ?
<details><summary>Réponse</summary>

`Microsoft.Storage` couvre les comptes de la même région que le VNet, `Microsoft.Storage.Global` ceux de toutes les régions. Un seul des deux par sous-réseau.
</details>

4. Quel SAS accepte une stored access policy, et combien de policies par conteneur ?
<details><summary>Réponse</summary>

Le service SAS uniquement ; 5 policies maximum par conteneur, partage, file d'attente ou table.
</details>

5. Quelle est la durée de vie maximale d'un user delegation SAS et pourquoi ?
<details><summary>Réponse</summary>

7 jours : c'est la durée de vie maximale de la clé de délégation qui le signe.
</details>

6. Que se passe-t-il pour les SAS existants quand on régénère `key1` ?
<details><summary>Réponse</summary>

Tous les service SAS et account SAS signés avec `key1` deviennent invalides ; les user delegation SAS ne sont pas affectés.
</details>

7. Quelles sont les deux actions possibles d'une SAS expiration policy ?
<details><summary>Réponse</summary>

Log (défaut : la requête passe et est journalisée) et Block (la requête hors politique est refusée).
</details>

8. Quels accès restent possibles quand `allowSharedKeyAccess` vaut `false` ?
<details><summary>Réponse</summary>

L'accès Entra ID (OAuth) et le user delegation SAS. Clés, service SAS et account SAS renvoient 403.
</details>

9. Quelle source d'identité Azure Files choisir pour des utilisateurs cloud-only sur des PC Windows joints à Entra, sans contrôleur de domaine ?
<details><summary>Réponse</summary>

Microsoft Entra Kerberos, plus un rôle *Storage File Data SMB Share …* au niveau partage et des ACL NTFS.
</details>

10. Quel rôle permet de modifier les ACL NTFS d'un partage tout en gardant l'accès par identité ?
<details><summary>Réponse</summary>

*Storage File Data SMB Share Elevated Contributor* (ou *Storage File Data SMB Admin*, recommandé pour l'administration avec prise de possession).
</details>

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences du sous-domaine *Configure access to storage* (skills as of April 17, 2026)
- https://learn.microsoft.com/en-us/azure/storage/common/storage-network-security — types de règles réseau, service endpoints, 400 règles, Secure by perimeter
- https://learn.microsoft.com/en-us/azure/storage/common/storage-network-security-limitations — plan de données seulement, RFC 1918, /31 /32, même région, priorité des trusted services
- https://learn.microsoft.com/en-us/azure/storage/common/storage-network-security-resource-instances — resource instance rules, même tenant, RBAC
- https://learn.microsoft.com/en-us/azure/storage/common/scalability-targets-standard-account — 400 IP rules, 400 VNet rules, 200 resource instances, 200 private endpoints
- https://learn.microsoft.com/en-us/azure/storage/common/storage-sas-overview — trois types de SAS, services couverts, bonnes pratiques, non-auditabilité
- https://learn.microsoft.com/en-us/rest/api/storageservices/create-user-delegation-sas — clé de délégation 7 jours, rôles, paramètres `sk*`, user-bound SAS
- https://learn.microsoft.com/en-us/rest/api/storageservices/define-stored-access-policy — 5 policies, 30 s, révocation
- https://learn.microsoft.com/en-us/azure/storage/common/sas-expiration-policy — Log / Block, types de SAS concernés
- https://learn.microsoft.com/en-us/azure/storage/common/storage-account-keys-manage — 512 bits, rotation, rôles listkeys, key expiration policy
- https://learn.microsoft.com/en-us/azure/storage/common/shared-key-authorization-prevent — allowSharedKeyAccess, effets, accès conditionnel, Azure Policy
- https://learn.microsoft.com/en-us/azure/storage/files/storage-files-active-directory-overview — sources d'identité, clients supportés
- https://learn.microsoft.com/en-us/azure/storage/files/storage-files-identity-assign-share-level-permissions — rôles de partage, permission par défaut
- https://learn.microsoft.com/en-us/azure/storage/files/storage-files-identity-configure-file-level-permissions — ACL NTFS, outils, combinaison avec RBAC
- https://learn.microsoft.com/en-us/azure/storage/files/files-managed-identities — Managed Identity for SMB, rôle SMB MI Admin, OS supportés
- https://learn.microsoft.com/en-us/azure/storage/files/storage-how-to-use-files-windows — montage, port 445, SMB 3.x, SAS non supporté
- https://learn.microsoft.com/en-us/azure/storage/storage-explorer/vs-azure-tools-storage-manage-with-storage-explorer — sign-in Azure (ARM + données), attach, méthodes par type de ressource
- https://learn.microsoft.com/en-us/azure/storage/common/storage-explorer-security — RBAC supporté pour comptes, blobs, files d'attente, tables ; partages de fichiers par clé
- https://learn.microsoft.com/en-us/azure/storage/common/storage-use-azcopy-v10 — AzCopy : Entra ID ou SAS
