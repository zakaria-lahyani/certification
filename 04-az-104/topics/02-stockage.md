# 2. Stockage — 15–20 %
> AZ-104 · [Programme](../README.md) · [Suivi](../suivi.md)

*Fiche vérifiée le 20/12/2026 sur Microsoft Learn. Guide d'étude : « skills measured as of April 17, 2026 » (page mise à jour le 30/11/2026, rien de changé pour ce domaine).*

## Fiches détaillées par sujet
- [Accès au stockage](02-stockage/01-acces.md) — pare-feu et VNet rules, trois types de SAS, stored access policies, clés et Shared Key, accès par identité à Azure Files
- [Comptes de stockage](02-stockage/02-compte.md) — types et création, redondance, conversion et failover, object replication, chiffrement, AzCopy et Storage Explorer
- [Données : Azure Files et Blob Storage](02-stockage/03-donnees.md) — partages et conteneurs, niveaux et réhydratation, soft delete, versioning, snapshots, PITR, lifecycle

## Ce qu'il faut maîtriser

### Accès au stockage

**Pare-feu et réseaux virtuels (onglet *Networking* du compte)**
- *Public network access* : **Enabled from all networks** / **Enabled from selected virtual networks and IP addresses** / **Disabled** (accès alors seulement via **private endpoint**).
- Dès qu'on restreint, la règle par défaut passe à **Deny** (`--default-action Deny`), puis on ajoute des exceptions :
  - **Virtual network rules** : un sous-réseau avec le **service endpoint `Microsoft.Storage`** (même région) ou `Microsoft.Storage.Global` (toutes régions, un seul des deux par subnet). Le VNet peut être dans un autre abonnement ou tenant. 400 règles max.
  - **IP rules** : adresses ou plages **publiques IPv4** uniquement, pas de RFC 1918 (10.x, 172.16–31.x, 192.168.x). /31 et /32 refusés en CIDR, il faut saisir l'adresse seule. 400 règles max.
  - **Resource instance rules** : une ressource Azure précise (ex. un workspace Synapse, une factory) du **même tenant**. Ce qu'elle peut faire dépend de ses rôles RBAC. 200 max.
  - **Exceptions** (`--bypass`) : `AzureServices` (*Allow Azure services on the trusted services list*), `Logging`, `Metrics` (lecture des logs et métriques).
- Les IP rules **ne s'appliquent pas** aux requêtes qui viennent de la **même région Azure** que le compte (adresses privées Azure) → VNet rule ou private endpoint.
- Le pare-feu filtre le **plan de données** seulement (REST **et** SMB). Le plan de contrôle (ARM : créer un conteneur via `share-rm`, lister les clés…) n'est pas filtré.
- Un SAS avec `sip` **ne donne pas** d'accès au-delà des règles réseau.
- Repasser à *Disabled* **garde** les resource instances et les trusted services configurés avant (ils passent en priorité).

**Jetons SAS**

| | User delegation SAS | Service SAS | Account SAS |
|---|---|---|---|
| Signé avec | **Clé de délégation** obtenue avec une identité **Entra** | Clé du compte (Shared Key) | Clé du compte (Shared Key) |
| Services | Blob/ADLS, Queue, Table, Files (doc 2026) | **Un seul** service | **Un ou plusieurs** services + opérations de niveau service (Get/Set Service Properties) |
| Stored access policy | **Non** (ad hoc uniquement) | **Oui** | **Non** (ad hoc uniquement) |
| Durée max | **7 jours** (durée de vie de la clé de délégation) | Pas de plafond technique (voir la *SAS expiration policy*) | Idem |
| Recommandé par Microsoft | **Oui** | | |
| Révocation | `az storage account revoke-delegation-keys` (le plus rapide) ou retrait du rôle RBAC (délai de cache) | Supprimer, renommer ou expirer la **stored access policy** ; sinon **rotation de la clé** | **Rotation de la clé** |
| Avec *Allow storage account key access = Disabled* | Fonctionne | Refusé (403) | Refusé (403) |

- User delegation SAS : il faut l'action `Microsoft.Storage/storageAccounts/blobServices/generateUserDelegationKey`, assignée au niveau **compte, RG ou abonnement** (pas conteneur). Rôles qui l'incluent : *Contributor*, *Storage Account Contributor*, *Storage Blob Data Owner/Contributor/Reader*, *Storage Blob Delegator* (et *Storage Queue/Table/File Delegator*).
- Si la date d'expiration dépasse 7 jours, le SAS meurt quand même à l'expiration de la clé de délégation.
- La page *Prevent Shared Key* parle encore de « User delegation SAS (Blob Storage only) », alors que la page SAS 2026 cite Blob, Queue, Table et Files. À l'examen, pense Blob d'abord (à vérifier si une question porte sur Files).
- **Stored access policy** : posée sur un **conteneur, partage, file d'attente ou table** ; **5 max** par ressource (6e = erreur 400). Un paramètre (début, fin, permissions) est soit dans le SAS, soit dans la policy, **jamais les deux**. Une modification met jusqu'à **30 s** à s'appliquer. Révoquer = supprimer la policy, changer son identifiant ou mettre son expiration dans le passé.
- **SAS expiration policy** (`--sas-expiration-period`) : durée maximale recommandée pour les user delegation, service et account SAS. Au-delà, action **Log** (défaut : la requête passe et est journalisée) ou **Block** (requête refusée).
- La génération de SAS n'est **pas auditable** et Azure ne compte pas les SAS émis.

**Anatomie d'une URL SAS**
```text
# Account SAS : on le reconnaît à ss + srt
https://monsa.blob.core.windows.net/raw?sv=2022-11-02&ss=b&srt=co&sp=rl&st=2027-07-01T08:00Z&se=2027-07-01T12:00Z&spr=https&sip=203.0.113.10&sig=XXXX
# Service SAS avec stored access policy : on le reconnaît à si
https://monsa.blob.core.windows.net/raw?sv=2022-11-02&sr=c&si=pol-read&sig=XXXX
# User delegation SAS : on le reconnaît à skoid, sktid, skt, ske, sks, skv
https://monsa.blob.core.windows.net/raw/f.csv?sv=2022-11-02&sr=b&sp=r&se=2027-07-02T08:00Z&skoid=<objectId>&sktid=<tenantId>&skt=2027-07-01T08:00Z&ske=2027-07-02T08:00Z&sks=b&skv=2022-11-02&spr=https&sig=XXXX
```

| Paramètre | Sens | Présent dans |
|---|---|---|
| `sv` | Version de l'API de signature | Tous |
| `ss` | Services : `b` blob, `f` file, `q` queue, `t` table | Account SAS |
| `srt` | Types de ressources : `s` service, `c` conteneur, `o` objet | Account SAS |
| `sr` | Ressource : `b` blob, `c` conteneur, `d` répertoire, `bs` snapshot, `bv` version ; `f` fichier, `s` partage | Service et user delegation SAS |
| `sp` | Permissions : `r` read, `a` add, `c` create, `w` write, `d` delete, `x` delete version, `l` list… | Tous (sauf si fourni par la policy) |
| `st` / `se` | Début / fin de validité (UTC). Mettre `st` 15 min dans le passé (décalage d'horloge) | Tous |
| `sip` / `spr` | Plage IP autorisée / protocole (`https`) | Optionnels |
| `si` | Nom de la stored access policy | Service SAS seulement |
| `skoid`, `sktid` | Object ID et tenant de l'identité qui a demandé la clé | User delegation SAS |
| `skt`, `ske`, `sks`, `skv` | Début, fin, service et version de la clé de délégation | User delegation SAS |
| `sig` | Signature HMAC | Tous |

**Quel SAS choisir ?**

| Besoin | Choix |
|---|---|
| Accès délégué le plus sûr, sans exposer la clé du compte | **User delegation SAS** |
| Pouvoir révoquer un SAS **sans tourner la clé** | **Service SAS + stored access policy** |
| Un seul jeton pour Blob **et** Queue, ou pour des opérations de niveau service | **Account SAS** |
| Shared Key désactivé sur le compte | **User delegation SAS** (seul possible) |
| Copier un blob vers un **autre compte**, ou blob ↔ fichier | SAS obligatoire sur la source (pour blob ↔ fichier, même dans le même compte) |
| Accès sur plus de 7 jours sans clé de compte | Pas de SAS : identité Entra (managed identity + RBAC) |

**Clés d'accès**
- Deux clés (`key1`, `key2`) = accès **total** au compte (équivalent root). Toute personne avec l'action `listkeys` (*Owner*, *Contributor*, *Storage Account Contributor*) peut donc lire toutes les données.
- Rotation sans coupure : basculer les apps sur `key2` → régénérer `key1` (`az storage account keys renew --key primary`) → rebasculer les apps sur `key1` → régénérer `key2`.
- Régénérer une clé **invalide tous les service SAS et account SAS** signés avec elle.
- Bonnes pratiques : secret dans **Key Vault**, *key expiration policy* (`--key-expiration-period-in-days`, simple rappel de rotation), et surtout préférer Entra ID.
- **Désactiver Shared Key** : *Configuration > Allow storage account key access = Disabled* (`--allow-shared-key-access false`). Par défaut la propriété vaut **null = autorisé**. Ensuite : 403 pour toute requête signée par clé ; **nécessaire** pour appliquer l'**accès conditionnel** Entra ; attention, le portail utilise la clé par défaut pour Azure Files, et Cloud Shell stocke ses fichiers dans un partage.

**Azure Files : accès par identité (SMB uniquement, pas NFS)**

| Source d'identité | Identités | Clients | À retenir |
|---|---|---|---|
| **AD DS** (on-prem ou VM) | Hybrides (synchronisées vers Entra par Entra Connect) | Windows, Linux | Compte de stockage joint au domaine ; les clients voient un contrôleur de domaine |
| **Microsoft Entra Domain Services** | Cloud-only ou hybrides | Windows, Linux joints au domaine managé | Domaine managé dans Azure |
| **Microsoft Entra Kerberos** | Hybrides **ou cloud-only** | Windows joints à Entra / hybrides, macOS (preview), **pas Linux** | Pas besoin de voir un contrôleur ; exclure l'app du compte de stockage du MFA ; idéal FSLogix |

- **Une seule** source par compte (vaut pour tous ses partages). Kerberos doit être coché dans les paramètres SMB.
- Deux couches, les deux sont nécessaires :
  1. **Niveau partage** = RBAC : *Storage File Data SMB Share Reader / Contributor / Elevated Contributor* (Elevated = peut modifier les ACL NTFS), ou une **permission par défaut** pour tous les utilisateurs authentifiés.
  2. **Niveau fichier/dossier** = **ACL Windows (NTFS)**, gérées avec l'Explorateur ou `icacls` (portail ou `RestSetAcls` pour le cloud-only).
- Monter avec la **clé du compte** = NTLMv2 et droits admin complets (les ACL sont ignorées) : à éviter.
- SMB utilise le port **TCP 445** (souvent bloqué par les FAI) → VPN/ExpressRoute + private endpoint depuis l'on-prem.
- **Monter le partage** : portail *File shares* > partage > **Connect** > lettre de lecteur + méthode d'authentification > *Show script* (script PowerShell qui teste le port 445 puis monte). Hors de la région Azure (on-prem, autre région) : client **SMB 3.x** obligatoire (SMB 2.1 refusé sur l'endpoint public). Un **SAS ne permet pas** de monter un partage. Utiliser le suffixe `file.core.windows.net` même avec un private endpoint.
```powershell
Test-NetConnection -ComputerName monsa.file.core.windows.net -Port 445
net use Z: \\monsa.file.core.windows.net\partage                          # identité AD DS/Entra (VM jointe)
cmdkey /add:monsa.file.core.windows.net /user:localhost\monsa /pass:<clé>  # avec la clé (déconseillé)
```

### Comptes de stockage

| Type (`--kind` / `--sku`) | Services | Redondance |
|---|---|---|
| **Standard general-purpose v2** (`StorageV2`, `Standard_*`) — par défaut | Blob (et ADLS), Files, Queue, Table | LRS, ZRS, GRS, RA-GRS, GZRS, RA-GZRS |
| **Premium block blobs** (`BlockBlobStorage`) | Block et append blobs | LRS, ZRS |
| **Premium file shares** (`FileStorage`) | Azure Files SMB **et NFS** | LRS, ZRS |
| **Premium page blobs** (`StorageV2` premium) | Page blobs | LRS (ZRS selon la page) |

- Nom : 3–24 caractères, **minuscules et chiffres**, **unique dans Azure** (`<nom>.blob.core.windows.net`, `.file.`, `.dfs.`, `.queue.`, `.table.`, `.web.`).
- On ne **change pas le type** d'un compte après création → nouveau compte + copie. GPv1 et Blob Storage (legacy) : mise à niveau vers GPv2, irréversible.
- 250 comptes par région et par abonnement par défaut (endpoints standard).
- Choix faits **à la création seulement** : type et performance, **hierarchical namespace** (migration possible mais bloquée si soft delete actif), **infrastructure encryption**, région.

**Assistant de création : réglages et valeurs par défaut** (portail, doc 2026)

| Onglet | Réglage | Défaut / à retenir |
|---|---|---|
| Basics | *Performance* | **Standard** (GPv2) ; Premium → choisir block blobs, file shares ou page blobs |
| Basics | *Redundancy* | Case *Make read access to data available…* = transforme GRS/GZRS en **RA-** |
| Advanced | *Access tier* | **Hot** (ou Cool, Cold) |
| Advanced | *Enable hierarchical namespace* | Décoché ; à cocher pour ADLS Gen2 |
| Networking | *Network routing* | **Microsoft network routing** (option *Internet routing* = POP le plus proche, moins cher) |
| Data protection | Soft delete blobs / conteneurs / partages, versioning, change feed, point-in-time restore | Microsoft recommande **7 jours** minimum ; point-in-time restore active aussi versioning, soft delete et change feed |
| Security | *Require secure transfer for REST API operations* | **Activé** (HTTPS uniquement ; s'applique aussi à SMB/NFS sauf réglage *Encryption in transit* propre à Azure Files) |
| Security | *Minimum TLS version* | **TLS 1.2** (1.0 et 1.1 refusés) |
| Security | *Enable storage account key access* | **Activé** (désactiver = Entra uniquement) |
| Security | *Default to Microsoft Entra authorization in the Azure portal* | Décoché ; si coché, le portail utilise l'identité Entra (et retombe sur la clé si pas de rôle data) |
| Security | *Permitted scope for copy operations* (preview) | **From any storage account** ; restreignable au même tenant ou aux comptes avec private endpoint sur le même VNet |
| Encryption | *Encryption type* | **Microsoft-managed keys** ; CMK à la création exige une **user-assigned managed identity** ; CMK pour Queue/Table seulement si *All service types* est choisi ici |
| Encryption | *Enable infrastructure encryption* | Décoché, **non modifiable après** |

**Redondance**

| Option | Copies | Survit à | Durabilité annuelle (min) |
|---|---|---|---|
| **LRS** | 3, un datacenter | Disque, serveur, rack | 11 neuf |
| **ZRS** | 3, trois zones de la région (écriture synchrone) | Perte d'une zone | 12 neuf |
| **GRS** | LRS + LRS en région **pairée** (asynchrone) | Perte de la région (après failover) | 16 neuf |
| **GZRS** | ZRS + LRS en région pairée | Zone **et** région | 16 neuf |
| **RA-GRS / RA-GZRS** | Idem + **lecture** sur `<nom>-secondary.blob.core.windows.net` | Idem, lecture sans attendre un failover | 16 neuf |

- Sans `RA-`, le secondaire n'est lisible qu'après un **failover**. Les clés sont les mêmes pour les deux endpoints.
- **Azure Files** ne supporte **pas** RA-GRS/RA-GZRS (facturé comme GRS/GZRS). Partages SSD (premium) : LRS ou ZRS seulement.
- **Archive** : uniquement LRS, GRS, RA-GRS (pas ZRS, GZRS, RA-GZRS).
- Ordre de prix croissant : LRS < ZRS < GRS < RA-GRS < GZRS < RA-GZRS.
- Retirer le RA (RA-GRS → GRS ou LRS) : facturé en RA-GRS **30 jours de plus**.

**Changer la redondance**

| Changement | Méthode | Délai / impact |
|---|---|---|
| Ajouter/retirer le géo ou le RA (LRS ↔ GRS ↔ RA-GRS, ZRS ↔ GZRS ↔ RA-GZRS) | Simple changement de SKU : portail ou `az storage account update --sku` | Immédiat, sans coupure ; ajout du géo = frais d'egress ponctuels ; failover impossible avant fin de la synchro |
| Ajouter/retirer les zones (LRS ↔ ZRS, GRS ↔ GZRS) | **Conversion** : portail (*Redundancy*), `az storage account migration start --sku`, ou demande au support | Démarre en général sous **72 h**, **sans SLA**, sans coupure ; attendre **24 h** avant un autre changement |
| LRS → GZRS | Deux étapes (géo + zones), dans n'importe quel ordre | |
| Changer de région, compte premium block blob, archive à ne pas réhydrater, NFSv3 activé | **Migration manuelle** (AzCopy vers un nouveau compte) | Coupure possible, mais date maîtrisée |

- Compte avec blobs en **Archive** : réhydrater d'abord (ou migrer) avant de passer en zone ou en géo.
- Compte **LRS issu d'un failover non planifié** : conversion vers ZRS/GZRS **non supportée** → migration manuelle.

**Failover de compte (comptes géo-redondants)**

| Type | Quand | Perte de données | Redondance après |
|---|---|---|---|
| **Customer-managed planned failover** | Test de PRA, primaire encore disponible | Non | Régions inversées, **géo conservé** (GZRS devient GRS pendant le failover, redevient GZRS après failback) |
| **Customer-managed (unplanned) failover** | Primaire indisponible | Oui : tout ce qui est après la **Last Sync Time** | Compte **LRS** dans la nouvelle région primaire ; réactiver GRS ensuite (payant) |
| **Microsoft-managed** | Catastrophe sur toute la région | Oui | Ne pas compter dessus pour un PRA |

- Non supporté en failover client : premium block blobs, Azure File Sync, comptes source ou destination d'une **object replication**, NFSv3. Le failover prend en général moins d'1 h.

**Réplication d'objets (object replication)**
- Copie **asynchrone de block blobs** d'un conteneur source vers un conteneur destination (même région ou non, autre abonnement possible).
- Prérequis : **versioning sur la source et la destination**, **change feed sur la source**. Comptes **GPv2 ou premium block blob** des deux côtés.
- Non supporté : **hierarchical namespace** (ADLS Gen2), append/page blobs, snapshots, blobs en **Archive** (la réplication échoue), blobs chiffrés avec une *customer-provided key*, failover client.
- Politique créée sur la **destination** (`policyId: default`), puis associée à la source avec le même ID. Une source → **2 destinations max** (une politique par paire), **1 000 règles** par politique, une règle = une paire de conteneurs.
- Par défaut, seuls les **nouveaux** blobs sont copiés (option pour inclure les existants). Filtres : `prefixMatch`, `minCreationTime`.
- Destination : écriture refusée (**409**), lecture et suppression autorisées.
- **Cross-tenant désactivé par défaut** (`AllowCrossTenantReplication = false` pour les comptes créés depuis le 15/12/2023).
- Impossible de désactiver le versioning tant qu'une politique existe.

**Chiffrement**
- **SSE** toujours actif (AES-256), **non désactivable**, gratuit, y compris Archive et région secondaire.

| Option de clé | Où est la clé | Services | Qui tourne la clé |
|---|---|---|---|
| **Microsoft-managed keys** (défaut) | Microsoft | Tous | Microsoft |
| **Customer-managed keys** | **Key Vault ou Managed HSM** ; le compte y accède via une **managed identity** (soft delete + purge protection exigés sur le vault) | Blob et Files ; Queue/Table seulement si le compte est créé avec une clé de portée compte | Client (rotation auto possible en ne versionnant pas l'URI de la clé) |
| **Customer-provided keys** | Envoyée par le client à chaque requête | Blob | Client |

- **Infrastructure encryption** (double chiffrement, 2e couche toujours en clé Microsoft) : **uniquement à la création** du compte (`--require-infrastructure-encryption`), impossible à activer ou désactiver ensuite. GPv2, premium block blob, premium page blob.
- **Encryption scopes** : une clé (MMK ou CMK) par **conteneur ou blob**, pour isoler des clients dans un même compte. Un blob avec encryption scope **ne peut pas** aller en Archive.

**Storage Explorer et AzCopy**
- **Storage Explorer** : application de bureau (Windows, macOS, Linux). Connexions : sign-in Azure (Entra, il faut des droits ARM **et** données), nom + clé, chaîne de connexion SAS, URL SAS, émulateur Azurite. Peut générer des SAS. Entra pour les partages de fichiers : la doc 2026 se contredit (à vérifier).
- **AzCopy v10** (seule version supportée, préinstallé dans Cloud Shell) : ligne de commande, Blob, Files, ADLS, et import depuis S3 ou Google Cloud.
- Auth : **Entra** (`azcopy login`, ou variable `AZCOPY_AUTO_LOGIN_TYPE=AZCLI|PSCRED|DEVICE|MSI|SPN`) ou **SAS** ajouté à chaque URL.
- Être *Owner* ne donne **pas** l'accès aux données : il faut *Storage Blob Data Reader* (download) ou *Contributor/Owner* (upload) ; Files : *Storage File Data Privileged Reader/Contributor*. Propagation du rôle : jusqu'à 5 min.
```bash
export AZCOPY_AUTO_LOGIN_TYPE=AZCLI            # réutilise la session az login
azcopy copy './data' 'https://monsa.blob.core.windows.net/raw' --recursive
azcopy copy 'https://src.blob.core.windows.net/c?<SAS>' 'https://dst.blob.core.windows.net/c?<SAS>' --recursive
azcopy sync './data' 'https://monsa.blob.core.windows.net/raw?<SAS>' --delete-destination=true
azcopy set-properties 'https://monsa.blob.core.windows.net/raw/old/*' --block-blob-tier=Cool
```
- `copy` copie tout ce qu'on lui donne ; `sync` compare (date de modification) et ne copie que les différences, et peut supprimer à la destination avec `--delete-destination=true`. Entre deux comptes, la copie se fait **de serveur à serveur**. AzCopy n'a pas de commande pour renommer.
- Plus de 1 To à migrer : Microsoft oriente vers **Azure Storage Mover**.

### Azure Files et Blob Storage

**Partages Azure Files**

| Média | Modèles de facturation | Protocoles | Redondance |
|---|---|---|---|
| **SSD (premium)**, compte `FileStorage` | Provisioned v2, provisioned v1 | SMB **et NFS 4.1** | LRS, ZRS |
| **HDD (standard)** : provisioned v2 en compte `FileStorage` (`StandardV2_*`), pay-as-you-go en compte GPv2 | Provisioned v2 (recommandé), **pay-as-you-go** avec niveaux *Transaction optimized*, *Hot*, *Cool* | SMB (NFS sur HDD en preview) | LRS, ZRS, GRS, GZRS |

- Un partage est SMB **ou** NFS, pas les deux. On ne change pas un partage de média (HDD → SSD) : nouveau partage + copie.
- *Encryption in transit* activé par défaut : SMB 3.x chiffré ou HTTPS seulement.

**Conteneurs Blob** : accès anonyme **désactivé** par défaut au niveau du compte (`--allow-blob-public-access false`). Niveaux d'accès anonyme du conteneur : *Private* (défaut), *Blob* (lecture des blobs, pas de listing), *Container* (lecture + listing) ; le réglage du **compte** l'emporte toujours. Exception : le conteneur `$web` (site statique) reste public.

**Types de blobs** (choisi à la création du blob, **jamais modifiable** ensuite)

| Type | Optimisé pour | À retenir |
|---|---|---|
| **Block blob** | Fichiers, images, sauvegardes, données analytiques | Blocs uploadés en parallèle ; ≈ **190,7 Tio** max ; **seul type avec niveaux Hot/Cool/Cold/Archive** et object replication |
| **Append blob** | Journaux (ajout en fin uniquement) | Pas de modification ni suppression de blocs existants |
| **Page blob** | Lecture/écriture **aléatoire** (pages de 512 octets) | **8 Tio** max ; sert de support aux disques de VM (VHD) |

**Niveaux d'accès (block blobs seulement)**

| Niveau | Usage type | Durée minimale (frais de suppression anticipée) | Latence | Coût stockage / accès |
|---|---|---|---|---|
| **Hot** | Accès fréquent | — | ms | Stockage le plus cher, accès le moins cher |
| **Cool** | Peu fréquent (backup court) | **30 jours** | ms | ↓ / ↑ |
| **Cold** | Rare mais lecture immédiate | **90 jours** | ms | ↓↓ / ↑↑ |
| **Archive** | Quasi jamais, **hors ligne** | **180 jours** | **Heures** (réhydratation) | Le moins cher / le plus cher |

- Niveau par défaut du compte : **Hot, Cool ou Cold** (Hot par défaut). **Archive se règle par blob** seulement, jamais comme défaut du compte.
- Frais anticipés au prorata : un blob Archive supprimé à 45 jours paie encore 135 jours. Un blob seulement soft-deleted n'est pas compté comme supprimé.
- Blob en Archive : métadonnées lisibles, contenu illisible, pas de snapshot.
- Nouveau : **Smart tier** (déplacement automatique Hot/Cool/Cold selon l'usage). Peu probable à l'examen.

**Réhydratation depuis Archive**
- Deux méthodes : **Set Blob Tier** (change le niveau du blob, frais anticipés si < 180 j) ou **Copy Blob** vers un **nouveau** blob en Hot/Cool/Cold (pas de frais anticipés, mais deux blobs facturés ; autre compte possible dans la même région).
- Priorité `x-ms-rehydrate-priority` : **Standard** (défaut) jusqu'à **15 h** ; **High** en moins d'**1 h** pour les objets < 10 Go (plafond de 10 Gio/h par compte). On peut passer de Standard à High en cours de route, pas l'inverse.
- **Lifecycle ne réhydrate jamais**. Après un Set Blob Tier, une règle `tierToArchive` peut ré-archiver le blob → ajouter `daysAfterLastTierChangeGreaterThan`.
- Fin de réhydratation : événement Event Grid `Microsoft.Storage.BlobTierChanged`.

**Quel niveau choisir ?**

| Profil d'accès | Niveau |
|---|---|
| Données actives, lues plusieurs fois par jour | Hot |
| Lues quelques fois par mois, gardées ≥ 30 jours | Cool |
| Lues quelques fois par an, mais lecture immédiate exigée, gardées ≥ 90 jours | Cold |
| Conformité ou archives, délai de plusieurs heures acceptable, gardées ≥ 180 jours | Archive (compte LRS/GRS/RA-GRS) |
| Données premium block blob | Pas de niveaux : copier vers un compte GPv2 |

**Protection des données**

| Fonction | Protège contre | Portée | Points clés |
|---|---|---|---|
| **Soft delete blobs** | Suppression ou **écrasement** d'un blob, snapshot ou version | Compte | 1–365 jours ; *Undelete Blob* ; sans versioning, un écrasement crée un snapshot soft-deleted ; ne protège pas les métadonnées |
| **Soft delete conteneurs** | Suppression d'un conteneur | Compte | 1–365 jours (7 par défaut) ; *Restore Container* sous le **même nom** (nom libre) |
| **Soft delete partages** | Suppression d'un partage Azure Files | Compte | 1–365 jours, **7 par défaut**, **activé par défaut** sur les nouveaux comptes ; restaure aussi les snapshots du partage ; pas de restauration fichier par fichier |
| **Versioning** | Écrasement et suppression, automatiquement | Compte | Chaque écriture crée une version précédente ; restaurer = **copier** la version sur le blob de base ; requis pour object replication ; **pas avec HNS** ; < 1 000 versions par blob conseillé |
| **Snapshot blob** | Ce que tu décides, copie **manuelle** en lecture seule | Blob | Supprimer le blob impose de supprimer ses snapshots ; inutile une fois le versioning activé |
| **Snapshot de partage** | Corruption ou suppression de **fichiers** | Partage | **200 max** par partage, incrémental, gardé jusqu'à 10 ans ; « Versions précédentes » sous Windows ; **supprimé avec le partage** |
| **Point-in-time restore** | Retour arrière d'un ensemble de block blobs | Compte | Exige versioning + change feed + soft delete |
| **Azure Backup** | Ransomware, suppression du compte, rétention longue | Hors compte (vault) | Seule option contre la perte du compte, avec un **lock** CanNotDelete |

- Aucune de ces fonctions ne protège contre la **suppression du compte** → **resource lock** (et Azure Backup).
- Versioning + soft delete activés : supprimer un blob en fait une version précédente (pas de soft delete du blob) ; supprimer une version précédente la soft-delete.
- Soft delete sur un compte sans HNS **bloque l'endpoint `dfs`** et bloque la migration vers HNS.
- **Immutabilité** (WORM : time-based retention, legal hold) : pas dans la liste du guide, mais elle bloque les suppressions par lifecycle et l'object replication.

**Cycle de vie (lifecycle management)**
- Une politique JSON par compte, **100 règles max**, réécrite en entier à chaque modification. GPv2, premium block blob (sans tiering), Blob Storage legacy. Ignore `$logs` et `$web`.
- Filtres (ET logique) : `blobTypes` (**obligatoire** : `blockBlob`, `appendBlob`), `prefixMatch` (**commence par le nom du conteneur**, 10 max, sans joker), `blobIndexMatch` (tags, 10 max).
- Actions sur `baseBlob`, `snapshot`, `version` : `tierToCool`, `tierToCold`, `tierToArchive`, `enableAutoTierToHotFromCool` (seul moyen de remonter en Hot : il n'existe pas d'action `tierToHot`) (avec le dernier accès seulement), `delete`.
- Conditions : `daysAfterModificationGreaterThan`, `daysAfterCreationGreaterThan` (versions et snapshots), `daysAfterLastAccessTimeGreaterThan` (exige l'**access time tracking**), `daysAfterLastTierChangeGreaterThan` (pour `tierToArchive`).
- Plusieurs actions applicables au même blob : la **moins chère** gagne (delete < archive < cool).
- Une modification met **jusqu'à 24 h** avant la première exécution ; ensuite la politique tourne périodiquement (« une fois par jour » dans les anciennes versions de la doc). Une suppression par lifecycle reste soft-deleted si le soft delete est actif.
- Pas de `tierToArchive` sur un compte ZRS/GZRS ni sur un blob avec encryption scope.
```json
{
  "rules": [
    {
      "name": "logs-cycle",
      "enabled": true,
      "type": "Lifecycle",
      "definition": {
        "filters": { "blobTypes": ["blockBlob"], "prefixMatch": ["raw/logs/"] },
        "actions": {
          "baseBlob": {
            "tierToCool":    { "daysAfterModificationGreaterThan": 30 },
            "tierToArchive": { "daysAfterModificationGreaterThan": 90, "daysAfterLastTierChangeGreaterThan": 7 },
            "delete":        { "daysAfterModificationGreaterThan": 365 }
          },
          "version":  { "delete": { "daysAfterCreationGreaterThan": 90 } },
          "snapshot": { "delete": { "daysAfterCreationGreaterThan": 90 } }
        }
      }
    }
  ]
}
```

### Commandes à reconnaître
```bash
# Compte : type, redondance, sécurité
az storage account create -g rg -n monsa -l francecentral --kind StorageV2 --sku Standard_RAGRS \
  --access-tier Hot --min-tls-version TLS1_2 --allow-blob-public-access false --require-infrastructure-encryption
az storage account update -g rg -n monsa --sku Standard_GRS                      # géo/RA : changement de SKU
az storage account migration start -g rg --account-name monsa --sku Standard_ZRS  # zones : conversion
az storage account update -g rg -n monsa --allow-shared-key-access false
az storage account keys renew -g rg -n monsa --key primary
# Réseau
az storage account update -g rg -n monsa --default-action Deny --bypass AzureServices Logging Metrics
az storage account network-rule add -g rg --account-name monsa --vnet-name vnet1 --subnet snet1
az storage account network-rule add -g rg --account-name monsa --ip-address 203.0.113.10
# SAS
az storage account generate-sas --account-name monsa --services b --resource-types co --permissions rl --expiry 2027-07-01T12:00Z --https-only
az storage container policy create --account-name monsa --container-name raw --name pol-read --permissions rl --expiry 2027-12-31T00:00Z
az storage container generate-sas --account-name monsa --name raw --policy-name pol-read
az storage container generate-sas --account-name monsa --name raw --permissions rl --expiry 2027-07-03T00:00Z --auth-mode login --as-user
az storage account revoke-delegation-keys -g rg -n monsa
# Protection et cycle de vie
az storage account blob-service-properties update -g rg --account-name monsa --enable-versioning true \
  --enable-delete-retention true --delete-retention-days 14 --enable-container-delete-retention true --container-delete-retention-days 14
az storage account management-policy create -g rg --account-name monsa --policy @policy.json
az storage blob set-tier --account-name monsa -c raw -n big.parquet --tier Hot --rehydrate-priority High --auth-mode login
# Azure Files
az storage share-rm create -g rg --storage-account monsa --name partage --quota 100 --access-tier TransactionOptimized
az storage share snapshot --account-name monsa --name partage
az storage account file-service-properties update -g rg --account-name monsa --enable-delete-retention true --delete-retention-days 14
```

## Mind map
```mermaid
mindmap
  root((Stockage Azure))
    Accès
      Pare-feu
        VNet rule service endpoint
        IP publiques seulement
        Trusted services instances
      SAS
        User delegation Entra
        Service SAS policy
        Account SAS clé
      Clés
        Rotation key1 key2
        Shared Key désactivable
      Azure Files identité
        RBAC niveau partage
        NTFS niveau fichier
    Compte
      Redondance
        LRS ZRS GRS GZRS
        RA lecture secondaire
        Conversion ou SKU
      Object replication
        Versioning des deux côtés
        Change feed source
      Chiffrement
        MMK ou CMK
        Infrastructure à la création
      AzCopy et Explorer
    Données
      Niveaux
        Hot Cool Cold
        Archive hors ligne
      Protection
        Soft delete 1 à 365
        Versioning
        Snapshots
      Lifecycle JSON
```

## Cheat codes
- **« L-Z-G-GZ : Local, Zones, Géo, les deux »** → monte l'échelle LRS → ZRS → GRS → GZRS selon la panne à survivre (rack, zone, région, zone + région).
- **« RA = Read Access »** → si la question veut **lire** dans la région secondaire **sans failover**, il faut un `RA-`. Azure Files n'a jamais de RA.
- **« Géo = SKU, Zone = conversion »** → ajouter le géo ou le RA est immédiat ; ajouter ou retirer les zones passe par une conversion (72 h, sans SLA).
- **« Unplanned = LRS »** → après un failover non planifié, le compte est LRS dans la nouvelle région.
- **« Archive ne vit pas en zones »** → pas d'Archive avec ZRS/GZRS/RA-GZRS, ni comme niveau par défaut du compte.
- **« 30-90-180 »** → durée minimale Cool, Cold, Archive.
- **« 15 h ou 1 h »** → réhydratation Standard jusqu'à 15 h, High < 1 h (objets < 10 Go). Copy Blob évite les frais anticipés.
- **« Révoquer sans tourner la clé ? Stored access policy »** → service SAS uniquement ; 5 par conteneur.
- **« Entra signe = user delegation = 7 jours »** → le SAS recommandé ; `skoid` dans l'URL ; seul SAS qui survit à Shared Key désactivé.
- **« ss + srt = account, si = policy, sk* = délégation »** → pour reconnaître un SAS à son URL.
- **« OR = V + V + CF »** → object replication = versioning (source et destination) + change feed (source) ; pas de HNS, pas d'Archive.
- **« Partage = RBAC, fichier = NTFS »** → les deux couches d'Azure Files avec identité.
- **« Même région ? Les IP rules ne voient rien »** → VNet rule ou private endpoint.
- **« Double chiffrement = jour J »** → infrastructure encryption seulement à la création.
- **« Rien ne sauve un compte supprimé, sauf un lock »** → soft delete, versioning et snapshots vivent dans le compte.
- **« Block pour tout, Append pour les logs, Page pour les disques »** → types de blobs ; seuls les block blobs ont des niveaux.

## Pièges d'examen
- Choisir **GRS** quand la question exige la lecture du secondaire en permanence : il faut **RA-GRS / RA-GZRS**.
- Croire que LRS → ZRS se fait par simple changement de SKU : c'est une **conversion** (ou une migration manuelle s'il faut une date garantie).
- Vouloir révoquer un **account SAS** ou un **user delegation SAS** via une stored access policy : impossible. Account SAS → régénérer la clé ; user delegation → révoquer les clés de délégation.
- Mettre l'expiration d'un **user delegation SAS** à 30 jours : il meurt au bout de 7 jours.
- Désactiver Shared Key et s'étonner que les **service/account SAS** renvoient 403 (et que le portail n'ouvre plus les partages de fichiers).
- Donner *Owner* à un utilisateur pour AzCopy avec `azcopy login` : il faut un rôle **Storage Blob Data …**.
- Mettre un blob en **Archive** sur un compte ZRS, ou mettre **Archive** comme niveau par défaut : non supporté.
- Réhydrater avec une **règle lifecycle** : impossible. Et une règle `tierToArchive` sans `daysAfterLastTierChangeGreaterThan` ré-archive le blob réhydraté.
- Activer **object replication** sur un compte ADLS Gen2 (HNS), sans versioning sur la destination, ou avec des blobs en Archive : échec.
- Croire qu'une **IP rule** avec une adresse privée 10.x autorise une VM : il faut une VNet rule (service endpoint) ou un private endpoint.
- Supprimer un partage en comptant sur ses **snapshots** : ils partent avec lui → soft delete des partages.
- Compter sur le **soft delete des blobs** pour récupérer un **conteneur** supprimé : il faut le soft delete des conteneurs.
- Restaurer un conteneur soft-deleted alors qu'un nouveau conteneur porte déjà le même nom : il faut d'abord libérer le nom.
- Oublier qu'une règle lifecycle sur le dernier accès exige l'**access time tracking**, et qu'un `prefixMatch` commence par le **nom du conteneur**.
- Confondre `azcopy sync` (différentiel, peut supprimer à la destination) et `azcopy copy`.
- Vouloir activer l'**infrastructure encryption** sur un compte existant : nouveau compte + copie.
- Configurer Entra Kerberos pour des **clients Linux** : non supporté (AD DS ou Entra Domain Services).
- Monter un partage Azure Files avec un **SAS** : non supporté (identité AD DS/Entra, ou clé du compte) ; depuis l'on-prem, il faut **SMB 3.x** et le port **445** ouvert.
- Vouloir changer le **type d'un blob** (append → block) ou archiver un append/page blob : impossible, les niveaux d'accès ne concernent que les **block blobs**.
- Configurer des CMK **à la création** du compte avec une system-assigned identity : il faut une **user-assigned** identity (l'identité système n'existe pas encore).

## Lab guidé

**Durée** : 60–90 min · **Outil** : Azure Cloud Shell (Bash) · **Coût estimé** : < 0,10 € (quelques Ko de données et quelques centaines de transactions ; VNet et service endpoint gratuits). Le passage RA-GRS → LRS est facturé RA-GRS 30 jours de plus, sur quelques Ko donc négligeable.

0. **Variables** (à recoller si Cloud Shell se reconnecte, en remettant la **même** valeur de `SUF` : note-la)
```bash
RG=rg-az104-stockage; LOC=francecentral; SUF=$RANDOM; echo $SUF
SA1=sa1lab$SUF; SA2=sa2lab$SUF
ME=$(az ad signed-in-user show --query id -o tsv)
exp() { date -u -d "+$1" '+%Y-%m-%dT%H:%MZ'; }   # ex. $(exp '1 hour')
U="https://$SA1.blob.core.windows.net/raw?restype=container&comp=list"
code() { curl -s -o /dev/null -w "%{http_code}\n" "$U&$1"; }   # teste un SAS en listant le conteneur raw
az group create -n $RG -l $LOC -o table
```
*Attendu* : RG `Succeeded`.

1. **Créer le compte et changer la redondance** (10 min)
```bash
az storage account create -g $RG -n $SA1 -l $LOC --kind StorageV2 --sku Standard_LRS \
  --min-tls-version TLS1_2 --allow-blob-public-access false --query "{sku:sku.name,tier:accessTier}" -o table
az storage account update -g $RG -n $SA1 --sku Standard_RAGRS --query "secondaryEndpoints.blob" -o tsv
az storage account update -g $RG -n $SA1 --sku Standard_LRS --query sku.name -o tsv
# À lire seulement (conversion de zone, démarre sous 72 h) : az storage account migration start -g $RG --account-name $SA1 --sku Standard_ZRS
```
*Attendu* : `Standard_LRS / Hot`, puis l'URL `https://<sa1>-secondary.blob.core.windows.net/` (lecture secondaire), puis retour à `Standard_LRS`. Ces deux changements sont immédiats car ils ne touchent que le géo et le RA.

2. **Donner l'accès aux données avec RBAC** (5 min)
```bash
SA1_ID=$(az storage account show -g $RG -n $SA1 --query id -o tsv)
az role assignment create --assignee-object-id $ME --assignee-principal-type User \
  --role "Storage Blob Data Contributor" --scope $SA1_ID -o none
sleep 120   # propagation du rôle
```
*Attendu* : pas d'erreur. Ce rôle inclut `generateUserDelegationKey` (étape 4).

3. **Versioning, soft delete et restauration** (15 min)
```bash
az storage account blob-service-properties update -g $RG --account-name $SA1 --enable-versioning true \
  --enable-delete-retention true --delete-retention-days 7 \
  --enable-container-delete-retention true --container-delete-retention-days 7 -o none
az storage container create --account-name $SA1 -n raw --auth-mode login -o none
echo "v1" > hello.txt; az storage blob upload --account-name $SA1 -c raw -n hello.txt -f hello.txt --auth-mode login -o none
echo "v2" > hello.txt; az storage blob upload --account-name $SA1 -c raw -n hello.txt -f hello.txt --overwrite --auth-mode login -o none
az storage blob list --account-name $SA1 -c raw --include v --auth-mode login --query "[].{v:versionId,current:isCurrentVersion}" -o table
V1=$(az storage blob list --account-name $SA1 -c raw --include v --auth-mode login --query '[?!isCurrentVersion].versionId | [0]' -o tsv)
az storage blob copy start --account-name $SA1 --destination-container raw --destination-blob hello.txt \
  --source-uri "https://$SA1.blob.core.windows.net/raw/hello.txt?versionid=$V1" --auth-mode login -o none
az storage blob download --account-name $SA1 -c raw -n hello.txt -f out.txt --auth-mode login -o none; cat out.txt
# Soft delete de conteneur
az storage container create --account-name $SA1 -n tmp --auth-mode login -o none
az storage container delete --account-name $SA1 -n tmp --auth-mode login -o none
DV=$(az storage container list --account-name $SA1 --include-deleted --auth-mode login --query "[?name=='tmp'].version" -o tsv)
az storage container restore --account-name $SA1 -n tmp --deleted-version $DV --auth-mode login -o none
az storage container list --account-name $SA1 --auth-mode login --query "[].name" -o tsv
```
*Attendu* : deux versions listées (une courante) ; après la copie, `out.txt` contient `v1` (la version précédente est devenue courante, ce qui crée une nouvelle version) ; `tmp` réapparaît après la restauration.

4. **SAS : account SAS, stored access policy, user delegation SAS** (15 min)
```bash
KEY1=$(az storage account keys list -g $RG -n $SA1 --query "[0].value" -o tsv)
# a) Account SAS (signé avec la clé)
ASAS=$(az storage account generate-sas --account-name $SA1 --account-key $KEY1 --services b \
  --resource-types co --permissions rl --expiry $(exp '1 hour') --https-only -o tsv); echo $ASAS; code "$ASAS"
# b) Service SAS lié à une stored access policy, puis révocation
az storage container policy create --account-name $SA1 --account-key $KEY1 -c raw -n pol-read --permissions rl --expiry $(exp '1 day') -o none
PSAS=$(az storage container generate-sas --account-name $SA1 --account-key $KEY1 -n raw --policy-name pol-read -o tsv); code "$PSAS"
az storage container policy delete --account-name $SA1 --account-key $KEY1 -c raw -n pol-read -o none; sleep 35; code "$PSAS"
# c) User delegation SAS (Entra), puis révocation des clés de délégation
UDSAS=$(az storage container generate-sas --account-name $SA1 -n raw --permissions rl --expiry $(exp '1 day') --auth-mode login --as-user -o tsv)
echo $UDSAS | tr '&' '\n' | grep '^sk'; code "$UDSAS"
az storage account revoke-delegation-keys -g $RG -n $SA1 -o none; sleep 60; code "$UDSAS"
```
*Attendu* : a) `200`, et `ss=b&srt=co` dans le jeton. b) `200`, puis `403` après suppression de la policy (la clé n'a pas changé). c) les paramètres `skoid`, `sktid`, `skt`, `ske`… puis `200`, puis `403` (peut prendre quelques minutes à cause du cache : relance `code "$UDSAS"`).

5. **Règle de cycle de vie** (5 min)
```bash
cat > policy.json <<'EOF'
{ "rules": [ { "name": "logs-cycle", "enabled": true, "type": "Lifecycle",
  "definition": { "filters": { "blobTypes": ["blockBlob"], "prefixMatch": ["raw/logs/"] },
    "actions": { "baseBlob": { "tierToCool": { "daysAfterModificationGreaterThan": 30 },
                               "delete": { "daysAfterModificationGreaterThan": 365 } },
                 "version": { "delete": { "daysAfterCreationGreaterThan": 90 } } } } } ] }
EOF
az storage account management-policy create -g $RG --account-name $SA1 --policy @policy.json --query "policy.rules[].name" -o tsv
```
*Attendu* : `logs-cycle`. Aucun effet immédiat (jusqu'à 24 h avant la première exécution, et les seuils sont en jours).

6. **AzCopy entre deux comptes** (10 min)
```bash
az storage account create -g $RG -n $SA2 -l $LOC --kind StorageV2 --sku Standard_LRS --allow-blob-public-access false -o none
SA2_ID=$(az storage account show -g $RG -n $SA2 --query id -o tsv)
az role assignment create --assignee-object-id $ME --assignee-principal-type User --role "Storage Blob Data Contributor" --scope $SA2_ID -o none
sleep 120
az storage container create --account-name $SA2 -n copie --auth-mode login -o none
export AZCOPY_AUTO_LOGIN_TYPE=AZCLI; export AZCOPY_TENANT_ID=$(az account show --query tenantId -o tsv)
azcopy copy "https://$SA1.blob.core.windows.net/raw/*" "https://$SA2.blob.core.windows.net/copie" --recursive
azcopy sync "https://$SA1.blob.core.windows.net/raw" "https://$SA2.blob.core.windows.net/copie" --recursive --delete-destination=true
```
*Attendu* : `Final Job Status: Completed` (copie de serveur à serveur), puis un `sync` sans fichier à transférer. Si AzCopy refuse l'auth Entra des deux côtés, refais la copie avec un SAS sur chaque URL (variante à connaître pour l'examen).

7. **Partage Azure Files, snapshot et soft delete** (10 min)
```bash
KEY2=$(az storage account keys list -g $RG -n $SA2 --query "[0].value" -o tsv)
az storage share-rm create -g $RG --storage-account $SA2 -n partage --quota 1 --access-tier TransactionOptimized -o none
az storage file upload --account-name $SA2 --account-key $KEY2 --share-name partage --source hello.txt -o none
az storage share snapshot --account-name $SA2 --account-key $KEY2 -n partage --query snapshot -o tsv
az storage share list --account-name $SA2 --account-key $KEY2 --include-snapshots --query "[].{n:name,snap:snapshot}" -o table
az storage account file-service-properties show -g $RG --account-name $SA2 --query shareDeleteRetentionPolicy
az storage share delete --account-name $SA2 --account-key $KEY2 -n partage --delete-snapshots include -o none
DSV=$(az storage share-rm list -g $RG --storage-account $SA2 --include-deleted --query "[?name=='partage'].version" -o tsv)
az storage share-rm restore -g $RG --storage-account $SA2 -n partage --deleted-version $DSV -o none
az storage share list --account-name $SA2 --account-key $KEY2 --include-snapshots -o table
```
*Attendu* : un horodatage de snapshot ; la politique de soft delete `enabled: true, days: 7` (défaut des nouveaux comptes) ; après restauration, le partage **et son snapshot** sont de retour.

8. **Pare-feu et VNet rule** (10 min)
```bash
az network vnet create -g $RG -n vnet-lab --address-prefix 10.10.0.0/16 --subnet-name snet-app --subnet-prefix 10.10.1.0/24 -o none
az network vnet subnet update -g $RG --vnet-name vnet-lab -n snet-app --service-endpoints Microsoft.Storage -o none
az storage account network-rule add -g $RG --account-name $SA1 --vnet-name vnet-lab --subnet snet-app -o none
az storage account update -g $RG -n $SA1 --default-action Deny --bypass AzureServices Logging Metrics -o none
sleep 60
az storage blob list --account-name $SA1 -c raw --auth-mode login -o table        # plan de données
az storage account show -g $RG -n $SA1 --query networkRuleSet -o json             # plan de contrôle
az storage account update -g $RG -n $SA1 --default-action Allow -o none
```
*Attendu* : le `blob list` échoue (`AuthorizationFailure`, 403) car Cloud Shell n'est pas dans `snet-app`, alors que `account show` marche (le pare-feu ne filtre pas le plan de contrôle). Une IP rule pour Cloud Shell ne marcherait pas si Cloud Shell tourne dans la même région que le compte.

9. **Désactiver Shared Key** (5 min)
```bash
az storage account update -g $RG -n $SA1 --allow-shared-key-access false -o none; sleep 30
code "$ASAS"
UDSAS2=$(az storage container generate-sas --account-name $SA1 -n raw --permissions rl --expiry $(exp '1 hour') --auth-mode login --as-user -o tsv); code "$UDSAS2"
```
*Attendu* : account SAS → `403` ; nouveau user delegation SAS → `200`.

10. **Nettoyage (obligatoire)**
```bash
az group delete -n $RG --yes --no-wait
az role assignment list --assignee $ME --all --query "[?contains(scope,'$RG')].id" -o tsv   # supprimer d'éventuels restes avec az role assignment delete --ids
rm -f hello.txt out.txt policy.json
```
*Attendu* : le RG disparaît en quelques minutes (comptes, données soft-deleted, VNet compris). Vérifie dans le portail qu'il n'existe plus.

## Questions d'entraînement

**Q1.** *(Configure Azure Storage redundancy)* — Single choice
A company stores application data in a new general-purpose v2 storage account. Data must remain available if one datacenter in the region fails. Regulations forbid copying the data outside the region. You need the lowest-cost option. Which redundancy should you choose?
A. LRS · B. ZRS · C. GRS · D. RA-GZRS
<details><summary>Réponse</summary><strong>B. ZRS.</strong> Trois copies synchrones dans trois zones de la même région : on survit à la perte d'un datacenter sans sortir de la région. LRS reste dans un seul datacenter, donc il ne survit pas à sa perte. GRS et RA-GZRS copient les données dans la région pairée, ce que la réglementation interdit, et ils coûtent plus cher.</details>

**Q2.** *(Configure object replication)* — Multi-select (choose two)
You plan to configure object replication from storage account **src** to storage account **dst**. Both are general-purpose v2 accounts without hierarchical namespace. Which two settings must be enabled?
A. Change feed on src · B. Change feed on dst · C. Blob versioning on src and dst · D. Blob soft delete on src · E. Hierarchical namespace on dst
<details><summary>Réponse</summary><strong>A et C.</strong> Object replication lit le change feed de la <strong>source</strong> et exige le versioning des <strong>deux</strong> côtés. Le change feed sur la destination n'est pas requis (B). Le soft delete est recommandé mais pas obligatoire (D). Le hierarchical namespace rend au contraire l'object replication impossible (E).</details>

**Q3.** *(Create and use SAS tokens / Configure stored access policies)* — Yes/No series. Answer each statement separately.
1. You can associate a user delegation SAS with a stored access policy on a container to revoke it later.
2. Running `az storage account revoke-delegation-keys` invalidates every user delegation SAS issued for the account.
3. Deleting a stored access policy on a container revokes an account SAS that grants access to that container.
<details><summary>Réponse</summary><strong>1 : No · 2 : Yes · 3 : No.</strong><br>1. Les stored access policies ne marchent qu'avec les <strong>service SAS</strong>. User delegation SAS et account SAS sont toujours ad hoc.<br>2. Révoquer les clés de délégation invalide tous les SAS signés avec elles. C'est la méthode la plus rapide, même si le cache peut retarder l'effet.<br>3. Un account SAS ne référence jamais de policy : il faut régénérer la clé du compte qui l'a signé.</details>

**Q4.** *(Manage access keys)* — Ordering
An application uses **key1** of a storage account. You must rotate both keys without downtime. Put the actions in order.
- Regenerate key2
- Update the application to use key2
- Regenerate key1
- Update the application to use the new key1
<details><summary>Réponse</summary><strong>1.</strong> Update the application to use key2 → <strong>2.</strong> Regenerate key1 → <strong>3.</strong> Update the application to use the new key1 → <strong>4.</strong> Regenerate key2.<br>On ne régénère jamais une clé encore utilisée : l'application doit d'abord basculer sur l'autre clé. Commencer par régénérer key1 couperait l'application tout de suite.</details>

**Q5.** *(Configure snapshots and soft delete for Azure Files)* — Single choice
An Azure file share named **finance** has 20 share snapshots. An administrator accidentally deletes the share. Which setting must have been enabled beforehand so that you can recover the share and its snapshots?
A. Blob soft delete · B. Container soft delete · C. Soft delete for file shares · D. Blob versioning
<details><summary>Réponse</summary><strong>C.</strong> Le soft delete des partages (1–365 jours, activé par défaut sur les nouveaux comptes) restaure le partage <strong>avec ses snapshots</strong>. Les snapshots seuls ne servent à rien ici : ils sont supprimés avec le partage. A, B et D concernent Blob Storage, pas Azure Files.</details>

**Q6.** *(Configure storage tiers)* — Single choice
A 2-GB blob was moved to the Archive tier 60 days ago. Analysts need to read it within one hour. You must avoid the early deletion charge. What should you do?
A. Run Set Blob Tier to Hot with Standard priority · B. Run Set Blob Tier to Hot with High priority · C. Copy the blob to a new blob in the Hot tier with High rehydration priority · D. Add a lifecycle rule with the tierToHot action
<details><summary>Réponse</summary><strong>C.</strong> Copy Blob laisse la source en Archive, donc pas de frais de suppression anticipée (il resterait 120 jours dus avec Set Blob Tier). La priorité High vise moins d'1 h pour un objet de moins de 10 Go. A : Standard peut prendre jusqu'à 15 h, et il y a les frais. B : le délai est bon mais on paie les frais anticipés. D : le lifecycle ne réhydrate jamais depuis Archive.</details>

**Q7.** *(Configure identity-based access for Azure Files)* — Multi-select (choose two)
Users with cloud-only Microsoft Entra identities work on Microsoft Entra joined Windows 11 devices. The devices cannot reach any domain controller. Users must access an SMB share with their own identities. Which two actions should you perform?
A. Enable Microsoft Entra Kerberos authentication on the storage account · B. Assign the Storage File Data SMB Share Contributor role to the users · C. Join the storage account to on-premises AD DS · D. Assign the Storage Blob Data Contributor role to the users · E. Give the users the storage account key
<details><summary>Réponse</summary><strong>A et B.</strong> Entra Kerberos fonctionne pour les identités cloud-only et les appareils joints à Entra, sans contrôleur de domaine. Il faut ensuite la permission de niveau partage (RBAC <em>Storage File Data SMB Share …</em>), puis les ACL NTFS. C : AD DS exige des identités hybrides et l'accès à un contrôleur. D : c'est un rôle Blob, sans effet sur SMB. E : la clé donne des droits admin à tout le monde et n'est pas un accès par identité.</details>

**Q8.** *(Configure Azure Storage firewalls and virtual networks)* — Single choice
A storage account allows access only from selected networks. A VM in subnet **snet-app** of a VNet in the **same region** cannot reach the account, even though you added an IP rule with the VM's public IP address. What should you do?
A. Add the VM's private IP address as an IP rule · B. Enable the Microsoft.Storage service endpoint on snet-app and add a virtual network rule · C. Enable "Allow Azure services on the trusted services list" · D. Generate an account SAS with the sip parameter
<details><summary>Réponse</summary><strong>B.</strong> Les IP rules ne s'appliquent pas au trafic qui vient de la même région Azure. Il faut une VNet rule avec le service endpoint (ou un private endpoint). A : les adresses privées RFC 1918 sont interdites dans les IP rules. C : l'exception vise des services Azure de confiance, pas tes VM. D : un SAS ne contourne jamais le pare-feu, <code>sip</code> ne fait que restreindre.</details>

**Q9.** *(Configure blob lifecycle management)* — Single choice
A storage account (LRS) has this lifecycle rule:
```json
{ "filters": { "blobTypes": ["blockBlob"], "prefixMatch": ["data/logs/"] },
  "actions": { "baseBlob": { "tierToCool": { "daysAfterModificationGreaterThan": 30 },
                             "tierToArchive": { "daysAfterModificationGreaterThan": 90 },
                             "delete": { "daysAfterModificationGreaterThan": 365 } } } }
```
Blob **logs/app1.log** is in container **data** and was last modified 120 days ago. Blob **logs/app2.log** is in container **archive** and was last modified 400 days ago. What happens on the next policy run?
A. app1 moves to Archive; app2 is deleted · B. app1 moves to Archive; app2 is unchanged · C. app1 moves to Cool; app2 is unchanged · D. Both blobs are unchanged
<details><summary>Réponse</summary><strong>B.</strong> Le <code>prefixMatch</code> commence par le nom du conteneur : seul <code>data/logs/…</code> correspond. app1 remplit les conditions Cool (30) et Archive (90) : la politique applique l'action la moins chère, donc Archive. app2 est dans le conteneur <code>archive</code> : le filtre ne le sélectionne pas, il ne bouge pas malgré ses 400 jours. A oublie ce détail du préfixe. C oublie la règle de l'action la moins chère.</details>

**Q10.** *(Manage data by using Azure Storage Explorer and AzCopy)* — Single choice
You must keep a blob container identical to the on-premises folder D:\exports. Files deleted locally must also be removed from the container, and unchanged files must not be uploaded again. Which command should you use?
A. `azcopy copy "D:\exports" "https://sa.blob.core.windows.net/exp?<SAS>" --recursive --overwrite=true`
B. `azcopy sync "D:\exports" "https://sa.blob.core.windows.net/exp?<SAS>" --delete-destination=true`
C. `az storage blob upload-batch -d exp -s D:\exports --overwrite`
D. `azcopy copy "D:\exports" "https://sa.blob.core.windows.net/exp?<SAS>" --recursive`
<details><summary>Réponse</summary><strong>B.</strong> <code>azcopy sync</code> compare la source et la destination, n'envoie que ce qui a changé, et <code>--delete-destination=true</code> supprime ce qui n'existe plus en local. A et D renvoient tout et ne suppriment jamais rien à la destination. C fait aussi un envoi complet, sans suppression.</details>

**Q11.** *(Create and configure storage accounts / Configure storage account encryption)* — Single choice
Compliance requires that all data in a new storage account is encrypted twice, with two different keys and algorithms. Which setting must you configure when you create the account?
A. Customer-managed keys in Azure Key Vault · B. Infrastructure encryption · C. An encryption scope that uses Microsoft-managed keys · D. Customer-provided keys
<details><summary>Réponse</summary><strong>B.</strong> L'infrastructure encryption ajoute une deuxième couche AES-256 avec une clé distincte. Elle se règle <strong>seulement à la création</strong> du compte. A et D changent qui gère la clé de la couche service, mais il n'y a toujours qu'une couche. C change la portée de la clé (conteneur ou blob), pas le nombre de couches.</details>

**Q12.** *(Configure soft delete for blobs and containers / Configure blob versioning)* — Multi-select (choose two)
Users sometimes overwrite blobs by mistake, and once a whole container was deleted. You need to be able to restore the previous content of any overwritten blob and restore deleted containers, using only features inside the storage account. Which two features should you enable?
A. Blob versioning · B. Container soft delete · C. Soft delete for file shares · D. Object replication · E. A CanNotDelete lock on the storage account
<details><summary>Réponse</summary><strong>A et B.</strong> Le versioning garde automatiquement l'état précédent à chaque écriture, et on le restaure en copiant la version. Le soft delete des conteneurs restaure un conteneur supprimé avec ses blobs. C ne concerne qu'Azure Files. D copie vers un autre compte, et une suppression dans la source est aussi répliquée. E protège le <strong>compte</strong> contre sa suppression, pas les conteneurs (supprimer un conteneur est une opération de données).</details>

## Auto-test
1. Une application doit lire les données dans la région secondaire même quand la primaire va bien, et survivre à la perte d'une zone. Quelle redondance ?
<details><summary>Réponse</summary><strong>RA-GZRS</strong> : ZRS dans la primaire (zones), copie géo, et lecture sur le point de terminaison <code>-secondary</code>.</details>

2. Un service SAS a fuité ; il a été créé avec la stored access policy <code>pol-read</code>. Comment le révoquer sans casser les autres applications qui utilisent la clé du compte ?
<details><summary>Réponse</summary>Supprimer <code>pol-read</code>, changer son identifiant ou mettre son expiration dans le passé (effet en 30 s maximum). Pas besoin de régénérer la clé.</details>

3. Quels prérequis pour object replication ?
<details><summary>Réponse</summary>Versioning activé sur la source et la destination, change feed sur la source, comptes GPv2 ou premium block blob, pas de hierarchical namespace, pas de blobs en Archive.</details>

4. Un blob en Archive doit être lisible dans l'heure (fichier de 2 Go). Que faire ?
<details><summary>Réponse</summary>Le réhydrater vers Hot/Cool/Cold avec la priorité <strong>High</strong>. Copy Blob vers un nouveau blob évite les frais de suppression anticipée ; Set Blob Tier les déclenche si le blob a moins de 180 jours en Archive.</details>

5. Des utilisateurs du domaine doivent accéder à un partage Azure Files avec leurs identifiants AD. Quelles deux couches de permissions configurer ?
<details><summary>Réponse</summary>Activer une source d'identité (AD DS, Entra Domain Services ou Entra Kerberos), puis : rôle RBAC <em>Storage File Data SMB Share …</em> au niveau du partage (ou permission par défaut) + ACL NTFS sur les dossiers et fichiers.</details>

## Sources
- Guide d'étude AZ-104 : https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104
- Pare-feu : https://learn.microsoft.com/en-us/azure/storage/common/storage-network-security · https://learn.microsoft.com/en-us/azure/storage/common/storage-network-security-limitations
- SAS : https://learn.microsoft.com/en-us/azure/storage/common/storage-sas-overview · https://learn.microsoft.com/en-us/rest/api/storageservices/create-user-delegation-sas · https://learn.microsoft.com/en-us/azure/storage/blobs/storage-blob-user-delegation-sas-create-cli
- Stored access policy : https://learn.microsoft.com/en-us/rest/api/storageservices/define-stored-access-policy
- Shared Key : https://learn.microsoft.com/en-us/azure/storage/common/shared-key-authorization-prevent
- Azure Files identité : https://learn.microsoft.com/en-us/azure/storage/files/storage-files-active-directory-overview
- Types de comptes : https://learn.microsoft.com/en-us/azure/storage/common/storage-account-overview
- Création d'un compte (réglages et défauts du portail) : https://learn.microsoft.com/en-us/azure/storage/common/storage-account-create
- Accès anonyme : https://learn.microsoft.com/en-us/azure/storage/blobs/anonymous-read-access-prevent
- Types de blobs : https://learn.microsoft.com/en-us/rest/api/storageservices/understanding-block-blobs--append-blobs--and-page-blobs
- Monter un partage SMB (Windows) : https://learn.microsoft.com/en-us/azure/storage/files/storage-how-to-use-files-windows
- Redondance : https://learn.microsoft.com/en-us/azure/storage/common/storage-redundancy · https://learn.microsoft.com/en-us/azure/storage/common/redundancy-migration
- Failover : https://learn.microsoft.com/en-us/azure/storage/common/storage-disaster-recovery-guidance
- Object replication : https://learn.microsoft.com/en-us/azure/storage/blobs/object-replication-overview
- Chiffrement : https://learn.microsoft.com/en-us/azure/storage/common/storage-service-encryption · https://learn.microsoft.com/en-us/azure/storage/common/infrastructure-encryption-enable
- AzCopy : https://learn.microsoft.com/en-us/azure/storage/common/storage-use-azcopy-v10 · https://learn.microsoft.com/en-us/azure/storage/common/storage-use-azcopy-authorize-user-identity
- Storage Explorer : https://learn.microsoft.com/en-us/azure/storage/storage-explorer/vs-azure-tools-storage-manage-with-storage-explorer
- Azure Files : https://learn.microsoft.com/en-us/azure/storage/files/storage-files-planning · https://learn.microsoft.com/en-us/azure/storage/files/storage-snapshots-files · https://learn.microsoft.com/en-us/azure/storage/files/storage-files-prevent-file-share-deletion
- Niveaux et réhydratation : https://learn.microsoft.com/en-us/azure/storage/blobs/access-tiers-overview · https://learn.microsoft.com/en-us/azure/storage/blobs/archive-rehydrate-overview
- Soft delete et versioning : https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-blob-overview · https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-container-overview · https://learn.microsoft.com/en-us/azure/storage/blobs/versioning-overview
- Lifecycle : https://learn.microsoft.com/en-us/azure/storage/blobs/lifecycle-management-overview · https://learn.microsoft.com/en-us/azure/storage/blobs/lifecycle-management-policy-structure
