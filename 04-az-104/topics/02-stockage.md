# 2. Stockage — 15–20 %
> AZ-104 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-02)

*Fiche vérifiée le 21/12/2026 sur Microsoft Learn. Guide d'étude : « skills measured as of April 17, 2026 » (page mise à jour le 30/11/2026, rien de changé pour ce domaine). Deux détails que la doc ne tranche pas sont listés en fin de [Comptes](02-stockage/02-compte.md#points-non-confirmés).*

## Le principe
- **En une phrase :** un compte de stockage se règle sur trois axes : qui entre (réseau, identité, SAS), combien de copies (redondance), combien de temps garder (niveaux, protection).
- **L'image à retenir :** un immeuble de coffres. Le pare-feu est le portier (il regarde l'adresse, pas le badge), la clé du compte est le passe-partout, le SAS est un badge visiteur daté, et la redondance, ce sont les photocopies rangées dans la même pièce (LRS), dans trois bâtiments du quartier (ZRS) ou dans une autre ville (GRS).
- **La question à se poser à l'examen :** à quoi faut-il survivre, qui doit entrer et pour combien de temps, à quelle fréquence lit-on ? Puis prendre l'option **la moins chère** qui répond à tout.

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Survivre à la perte d'un datacenter, données interdites hors de la région | **ZRS** (trois zones, même région) |
| Survivre à la perte de toute la région | **GRS**, ou **GZRS** s'il faut aussi survivre à une zone |
| Lire la région secondaire sans attendre un failover | **RA-GRS / RA-GZRS** (RA = Read Access) |
| Blobs en Archive **et** copie géo | **GRS / RA-GRS** (Archive refusé en ZRS, GZRS, RA-GZRS) |
| Compte LRS qui contient déjà de l'Archive, à passer en GRS | **Réhydrater tous les blobs archivés** (Hot ou Cool) d'abord, ou migration manuelle |
| Passer un compte LRS en ZRS | **Conversion** (démarre sous 72 h, sans SLA, sans coupure) ; Archive à déplacer avant |
| Un seul jeton pour plusieurs services (Blob + Queue) ou des opérations de niveau service | **Account SAS** (signé par la clé ; `ss`, `srt`) |
| Double chiffrement des données au repos | **Infrastructure encryption** (à la création du compte seulement) |
| Copier automatiquement les blobs d'un compte vers un autre (autre région) | **Object replication** (versioning des deux côtés, change feed sur la source) |
| Accès délégué sans exposer la clé du compte | **User delegation SAS** (signé par Entra) |
| Révoquer un SAS sans tourner la clé | **Service SAS + stored access policy** |
| VM Azure bloquée malgré une IP rule | **VNet rule + service endpoint**, ou private endpoint |
| Accès privé depuis l'on-prem (VPN, ExpressRoute), accès public coupé | **Private endpoint** |
| Lu quelques fois par an, mais lecture immédiate exigée | **Cold** (90 jours minimum) |
| Blob archivé à lire dans l'heure, sans frais de suppression anticipée | **Copy Blob** vers un nouveau blob, priorité **High** |
| Blob écrasé / conteneur supprimé / partage supprimé | **Versioning** / **soft delete conteneurs** / **soft delete partages** |
| Empêcher la perte du compte entier | **Resource lock CanNotDelete** (+ Azure Backup) |
| Utilisateurs cloud-only, PC joints à Entra, partage SMB | **Entra Kerberos** + rôle *SMB Share* + ACL NTFS |
| Garder un dossier et un conteneur identiques | **`azcopy sync --delete-destination=true`** |

## Fiches détaillées par sujet
- [Accès au stockage](02-stockage/01-acces.md) — pare-feu et VNet rules, trois types de SAS, stored access policies, clés et Shared Key, accès par identité à Azure Files, authentification des outils
- [Comptes de stockage](02-stockage/02-compte.md) — types et création, redondance, conversion et failover, object replication, chiffrement, AzCopy et Storage Explorer
- [Données : Azure Files et Blob Storage](02-stockage/03-donnees.md) — partages et conteneurs, niveaux et réhydratation, soft delete, versioning, snapshots, PITR, lifecycle

## Ce qu'il faut maîtriser

### Accès au stockage
Détail, commandes et URL SAS commentées : [Accès au stockage](02-stockage/01-acces.md).

**Pare-feu (onglet *Networking*)**
- *Public network access* : **tous les réseaux**, **réseaux sélectionnés** (règle par défaut **Deny** + exceptions) ou **Disabled** (seul le **private endpoint** passe).
- Exceptions possibles : **VNet rule** (sous-réseau avec service endpoint `Microsoft.Storage` ou `.Global`, 400 max), **IP rule** (IPv4 **publique** seulement, 400 max), **resource instance rule** (ressource du même tenant, 200 max), **trusted services** (`--bypass AzureServices Logging Metrics`).
- Le pare-feu filtre le **plan de données** (REST et SMB), jamais le plan de contrôle ARM. Les IP rules ne voient pas le trafic de la **même région**. Un SAS avec `sip` ne contourne jamais le pare-feu.
- **Service endpoint ou private endpoint ?** Service endpoint : gratuit, le compte garde son IP publique, réservé aux VNet Azure. Private endpoint : IP privée du VNet, joignable depuis l'on-prem, seul choix si l'accès public est *Disabled*. Fonctionnement réseau : [Accès privé](04-reseau/05-acces-prive.md).

**Jetons SAS**

| | User delegation SAS | Service SAS | Account SAS |
|---|---|---|---|
| Signé avec | Clé de délégation obtenue avec une identité **Entra** | Clé du compte | Clé du compte |
| Services | Blob (et Data Lake), Queue, Table, Files | **Un seul** service | **Un ou plusieurs** + opérations de niveau service |
| Stored access policy | Non | **Oui** | Non |
| Durée max | **7 jours** (vie de la clé de délégation) | Pas de plafond (voir *SAS expiration policy*) | Idem |
| Révocation | `revoke-delegation-keys` ou retrait du rôle | Supprimer ou expirer la policy, sinon tourner la clé | Tourner la clé |
| Shared Key désactivé | **Fonctionne** | 403 | 403 |

- Le user delegation SAS est le SAS **recommandé**. Il exige l'action `generateUserDelegationKey` au niveau compte, RG ou abonnement (*Storage Blob Delegator*, *Storage Blob Data …*, *Contributor*). Queue, Table et Files exigent une signature de version **2025-07-05** ou plus.
- **Stored access policy** : sur un conteneur, partage, file d'attente ou table ; **5 max** ; effet sous **30 s** ; un paramètre est dans le SAS **ou** dans la policy, jamais les deux.
- **SAS expiration policy** : durée maximale recommandée, action **Log** (défaut) ou **Block**. La création d'un SAS n'est ni auditée ni comptée.
- Reconnaître un SAS à son URL : `ss` + `srt` = account SAS ; `si` = policy ; `skoid`, `sktid`, `ske`… = user delegation.
- Copie entre comptes (AzCopy) : **Entra ID des deux côtés** (les deux comptes dans le **même tenant**) **ou** SAS. Une copie blob ↔ fichier exige un **SAS**, même dans un seul compte.

**Clés et Shared Key**
- Deux clés (`key1`, `key2`) = accès **total**. *Owner*, *Contributor* et *Storage Account Contributor* ont `listkeys`, donc accès à toutes les données par la clé.
- Rotation sans coupure : apps sur `key2` → régénérer `key1` → apps sur `key1` → régénérer `key2`. Régénérer une clé tue les service SAS et account SAS signés avec elle.
- *Allow storage account key access* = **Disabled** (propriété `allowSharedKeyAccess = false` : c'est le même réglage) : clé, service SAS et account SAS → 403 ; seuls Entra et le user delegation SAS restent. **Obligatoire** pour l'accès conditionnel Entra. Le portail perd par défaut l'accès aux partages de fichiers.

**Azure Files : accès par identité (SMB seulement, pas NFS)**

| Source d'identité | Identités | Clients |
|---|---|---|
| **AD DS** | Hybrides | Windows, Linux, qui voient un contrôleur de domaine |
| **Entra Domain Services** | Cloud-only ou hybrides | Windows, Linux joints au domaine managé |
| **Entra Kerberos** | Hybrides **ou cloud-only** | Windows joints à Entra ou hybrides, macOS (preview), **pas Linux** |

- Identités **cloud-only** (Entra Kerberos) : RBAC par utilisateur ou groupe possible dans les régions publiques ; sinon (région non supportée, identités non synchronisées) **permission par défaut au niveau du partage**, appliquée à tous les utilisateurs authentifiés.
- **Une seule** source par compte. Deux couches cumulées : **RBAC au niveau partage** (*Storage File Data SMB Share Reader / Contributor / Elevated Contributor*) puis **ACL NTFS** ; la plus restrictive gagne.
- Monter avec la **clé** = droits admin complets, ACL ignorées. Un **SAS ne monte pas** un partage. Port **TCP 445** ; hors de la région Azure, **SMB 3.x** obligatoire.

**Outils : quelle authentification ?** Storage Explorer accepte Entra (sauf pour les **partages de fichiers**), la clé du compte et les SAS ; AzCopy accepte Entra ou un SAS. Être *Owner* ne donne pas accès aux données : il faut un rôle *Storage … Data …*. Tableau complet : [Accès au stockage](02-stockage/01-acces.md#outils--quelle-méthode-dauthentification-).

### Comptes de stockage
Détail, assistant de création et commandes : [Comptes de stockage](02-stockage/02-compte.md).

| Type (`--kind`) | Services | Redondance |
|---|---|---|
| **Standard GPv2** (`StorageV2`), le défaut | Blob (et ADLS), Files, Queue, Table | LRS, ZRS, GRS, RA-GRS, GZRS, RA-GZRS |
| **Premium block blobs** (`BlockBlobStorage`) | Block et append blobs | LRS, ZRS |
| **Premium file shares** (`FileStorage`) | Azure Files SMB **et NFS** | LRS, ZRS |
| **Premium page blobs** (`StorageV2` premium) | Page blobs | **LRS** |

- Nom : 3–24 caractères, **minuscules et chiffres**, unique dans Azure. 250 comptes par région et par abonnement (1 000 sur demande).
- Fixés **à la création** : type et performance, région, **infrastructure encryption**. Le hierarchical namespace s'active ensuite seulement par migration. Changer de type = nouveau compte + copie.
- Défauts de l'assistant : Standard, **Hot**, **TLS 1.2**, HTTPS obligatoire, clé de compte autorisée, accès anonyme interdit, clés gérées par Microsoft.

**Redondance**

| Option | Copies | Survit à | Durabilité |
|---|---|---|---|
| **LRS** | 3 dans un datacenter | Disque, serveur, rack | 11 neuf |
| **ZRS** | 3 dans trois zones (synchrone) | Perte d'une zone | 12 neuf |
| **GRS** | LRS + LRS en région **pairée** (asynchrone) | Perte de la région, après failover | 16 neuf |
| **GZRS** | ZRS + LRS en région pairée | Zone **et** région | 16 neuf |
| **RA-GRS / RA-GZRS** | Idem + **lecture** sur `<nom>-secondary` | Idem, lecture sans failover | 16 neuf |

- **Archive** : LRS, GRS, RA-GRS seulement. **Azure Files** : jamais de RA ; partages SSD en LRS ou ZRS.
- Prix croissant : LRS < ZRS < GRS < RA-GRS < GZRS < RA-GZRS. Retirer le RA : encore 30 jours facturés en RA.
- Changer : géo ou RA = **changement de SKU** immédiat ; zones (LRS ↔ ZRS, GRS ↔ GZRS) = **conversion** qui démarre sous 72 h, sans SLA ; changer de région = migration manuelle (AzCopy).
- **Failover client** : *planned* (pas de perte, géo conservé) ou *unplanned* (perte après la *Last Sync Time*, compte **LRS** ensuite) ; en général moins d'1 h. Pas pour premium block blobs, Azure File Sync, NFSv3.

**Object replication, chiffrement, outils**
- **Object replication** : copie asynchrone de **block blobs** entre conteneurs. Prérequis : **versioning des deux côtés**, **change feed sur la source**. Pas de HNS, pas d'Archive. Politique créée d'abord sur la **destination** ; 2 destinations max par source.
- **Chiffrement SSE** AES-256 toujours actif et gratuit. Clés **Microsoft** (défaut) ou **client** (Key Vault / Managed HSM via managed identity, soft delete + purge protection). CMK à la création = identité **user-assigned**. Double chiffrement = **infrastructure encryption**, à la création seulement.
- **AzCopy v10** (préinstallé dans Cloud Shell) : `copy` envoie tout, `sync` n'envoie que les différences et peut supprimer à la destination. Plus de 1 To à migrer : **Azure Storage Mover**. **Storage Explorer** : application de bureau, génère des SAS et gère les policies.

### Azure Files et Blob Storage
Détail, calculs et JSON lifecycle : [Données](02-stockage/03-donnees.md).

- **Partages** : SSD (compte `FileStorage`, SMB **et NFS 4.1**, LRS/ZRS) ou HDD (provisioned v2 en `FileStorage`, ou pay-as-you-go en GPv2 avec *Transaction optimized*, *Hot*, *Cool*). Un partage est SMB **ou** NFS.
- **Conteneurs** : accès anonyme interdit par défaut au niveau du compte, qui l'emporte toujours ; niveaux de conteneur *Private*, *Blob*, *Container*.
- **Types de blobs**, fixés à la création : **block** (fichiers, seul type avec niveaux), **append** (journaux), **page** (disques de VM, 8 Tio).

**Niveaux d'accès (block blobs seulement)**

| Niveau | Usage | Durée minimale facturée | Latence |
|---|---|---|---|
| **Hot** | Accès fréquent | — | ms |
| **Cool** | Quelques fois par mois | **30 jours** | ms |
| **Cold** | Quelques fois par an, lecture immédiate | **90 jours** | ms |
| **Archive** | Quasi jamais, **hors ligne** | **180 jours** | **Heures** |

- Plus le niveau est froid, moins le stockage coûte et plus l'accès coûte. Niveau par défaut du compte : Hot, Cool ou Cold, **jamais Archive**. Frais anticipés au prorata.
- **Réhydratation** : *Set Blob Tier* (frais anticipés si moins de 180 jours) ou *Copy Blob* vers un nouveau blob (pas de frais, deux blobs facturés). Priorité **Standard** jusqu'à 15 h, **High** en général moins d'1 h sous 10 Go, dans la limite de **10 Gio/h par compte**. Le lifecycle ne réhydrate **jamais**.

**Protection des données**

| Fonction | Protège contre | À retenir |
|---|---|---|
| **Soft delete blobs** | Suppression, écrasement | 1–365 jours ; *Undelete* |
| **Soft delete conteneurs** | Suppression d'un conteneur | Restauration sous le **même nom** seulement |
| **Soft delete partages** | Suppression d'un partage | **Activé par défaut**, 7 jours ; restaure aussi les snapshots |
| **Versioning** | Écrasement, suppression | Restaurer = **copier** la version ; pas avec HNS |
| **Snapshot de partage** | Fichiers corrompus | 200 par partage, **supprimés avec le partage** |
| **Point-in-time restore** | Retour arrière massif | Exige versioning + change feed + soft delete |

- Rien de tout cela ne survit à la **suppression du compte** : **resource lock** CanNotDelete et Azure Backup.

**Cycle de vie (lifecycle)**
- Une politique JSON par compte, **100 règles**. Filtres : `blobTypes` (**obligatoire**), `prefixMatch` (**commence par le nom du conteneur**), `blobIndexMatch`.
- Actions : `tierToCool`, `tierToCold`, `tierToArchive`, `enableAutoTierToHotFromCool`, `delete` ; plusieurs éligibles → la **moins chère** gagne : `delete` l'emporte sur `tierToArchive`, qui l'emporte sur `tierToCool`.
- Jusqu'à **24 h** avant la première exécution. `daysAfterLastAccessTimeGreaterThan` exige l'**access time tracking** ; `daysAfterLastTierChangeGreaterThan` évite de ré-archiver un blob réhydraté.

## Mind map
```mermaid
mindmap
  root((Stockage Azure))
    Accès
      Pare-feu
        VNet rule service endpoint
        IP publiques seulement
        Trusted services instances
        Private endpoint si Disabled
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
        Copy ou sync
        Explorer sans Entra pour Files
    Données
      Niveaux
        Hot Cool Cold
        Archive hors ligne
        Réhydratation High ou Standard
      Protection
        Soft delete 1 à 365
        Versioning
        Snapshots
      Lifecycle JSON
        Action la moins chère
        Ne réhydrate jamais
```

## Cheat codes
- **« La pièce, le quartier, la ville »** : LRS garde les copies dans une pièce, ZRS dans trois bâtiments du quartier, GRS dans une autre ville, GZRS dans le quartier **et** une autre ville.
- **« RA = Read Access »** : pour **lire** la région secondaire sans failover, il faut le préfixe RA-. Azure Files n'en a jamais.
- **« Géo = un clic, zone = un chantier »** : ajouter le géo ou le RA est un changement de SKU immédiat ; ajouter ou retirer les zones passe par une conversion (sous 72 h, sans SLA).
- **« Archive ne vit pas en zones »** : aucun blob Archive en ZRS, GZRS ou RA-GZRS, et Archive n'est jamais le niveau par défaut du compte.
- **« Plus c'est froid, moins on paie pour garder, plus on paie pour sortir »** : Cool, Cold puis Archive baissent le prix du stockage, montent le prix de l'accès et allongent la durée minimale.
- **« Le portier regarde l'adresse, pas le badge »** : le pare-feu filtre le réseau ; un SAS, même avec `sip`, ne le contourne jamais, et une IP rule ne voit pas les voisins de la même région.
- **« La policy se supprime, la clé se tourne, la délégation se révoque »** : service SAS lié → supprimer la policy ; SAS signé par clé → tourner la clé ; user delegation SAS → `revoke-delegation-keys`.
- **« Partage = RBAC, fichier = NTFS »** : les deux couches d'Azure Files avec identité ; la plus restrictive gagne.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 11 / 12 / 16 neuf | Durabilité annuelle LRS / ZRS / GRS et GZRS | Plus de lieux, plus de neuf |
| 400 | VNet rules max, et IP rules max, par compte | |
| 200 | Resource instance rules max, et private endpoints max, par compte | La moitié des 400 |
| 7 jours | Vie maximale d'une clé de délégation, donc d'un user delegation SAS | Une semaine de badge visiteur |
| 5 | Stored access policies max par conteneur, partage, file ou table | Les doigts d'une main |
| 30 s | Délai d'application d'une stored access policy | |
| 2 × 512 bits | Les deux clés d'accès `key1` et `key2` | |
| 15 min | Mettre `st` (début du SAS) 15 min dans le passé | Décalage d'horloge |
| 3–24 | Longueur du nom de compte (minuscules et chiffres) | |
| 250 / 1 000 | Comptes par région et abonnement, par défaut / sur demande | |
| 72 h | Délai habituel avant le début d'une conversion de zone (sans SLA) | |
| 24 h | Attente avant un nouveau changement de redondance | |
| 30 jours | Facturation RA qui continue après retrait du RA | |
| < 1 h | Durée habituelle d'un failover client | |
| 2 / 1 000 | Destinations max par source / règles max par politique d'object replication | |
| 30 / 90 / 180 jours | Durée minimale Cool / Cold / Archive | Chaque palier triple ou double |
| 15 h / < 1 h | Réhydratation Standard / High (objet de moins de 10 Go) | |
| 10 Gio/h | Plafond de réhydratation en priorité High, par compte | |
| 1–365 jours | Rétention du soft delete (blobs, conteneurs, partages) ; 7 par défaut | |
| 200 / 10 ans | Snapshots max par partage / durée de conservation | |
| 100 | Règles max par politique lifecycle | |
| 24 h | Délai avant la première exécution d'une politique lifecycle | |
| ≈ 190,7 Tio / 8 Tio | Taille max d'un block blob / d'un page blob | |
| < 1 000 | Versions par blob recommandées | |
| 445 / 2049 | Port SMB / port NFS | |
| TLS 1.2 | Version TLS minimale par défaut | |
| 1 To | Au-delà, Microsoft oriente vers Azure Storage Mover | |
| 5 min | Propagation d'un rôle data avant qu'AzCopy marche | |

## Pièges d'examen
- Choisir **GRS** quand la question exige la lecture du secondaire en permanence : il faut **RA-GRS / RA-GZRS**.
- Croire que LRS → ZRS se fait par simple changement de SKU : c'est une **conversion** (ou une migration manuelle s'il faut une date garantie).
- Oublier qu'après un failover **non planifié** le compte est **LRS** dans la nouvelle région (et non convertible en zones).
- Vouloir révoquer un **account SAS** ou un **user delegation SAS** via une stored access policy : impossible. Account SAS → régénérer la clé ; user delegation → révoquer les clés de délégation.
- Mettre l'expiration d'un **user delegation SAS** à 30 jours : il meurt au bout de 7 jours.
- Désactiver Shared Key et s'étonner que les **service/account SAS** renvoient 403 (et que le portail n'ouvre plus les partages de fichiers).
- Donner *Owner* à un utilisateur pour AzCopy avec `azcopy login` : il faut un rôle **Storage Blob Data …**.
- Se connecter à un **partage de fichiers** dans Storage Explorer avec Entra ID : non supporté, il faut la clé du compte (rôle avec `listkeys`) ou un SAS.
- Mettre un blob en **Archive** sur un compte ZRS, ou mettre **Archive** comme niveau par défaut : non supporté.
- Réhydrater avec une **règle lifecycle** : impossible. Et une règle `tierToArchive` sans `daysAfterLastTierChangeGreaterThan` ré-archive le blob réhydraté.
- Activer **object replication** sur un compte ADLS Gen2 (HNS), sans versioning sur la destination, ou avec des blobs en Archive : échec.
- Croire qu'une **IP rule** avec une adresse privée 10.x autorise une VM : il faut une VNet rule (service endpoint) ou un private endpoint.
- Supprimer un partage en comptant sur ses **snapshots** : ils partent avec lui → soft delete des partages.
- Compter sur le **soft delete des blobs** pour récupérer un **conteneur** supprimé : il faut le soft delete des conteneurs.
- Restaurer un conteneur soft-deleted alors qu'un nouveau conteneur porte déjà le même nom : il faut d'abord libérer le nom.
- Compter sur soft delete, versioning ou snapshots pour un **compte supprimé** : ils vivent dans le compte ; seul un **resource lock** l'empêche.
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
- Storage Explorer : https://learn.microsoft.com/en-us/azure/storage/storage-explorer/vs-azure-tools-storage-manage-with-storage-explorer · https://learn.microsoft.com/en-us/azure/storage/common/storage-explorer-security
- Outils préinstallés dans Cloud Shell (AzCopy) : https://learn.microsoft.com/en-us/azure/cloud-shell/features
- Azure Files : https://learn.microsoft.com/en-us/azure/storage/files/storage-files-planning · https://learn.microsoft.com/en-us/azure/storage/files/storage-snapshots-files · https://learn.microsoft.com/en-us/azure/storage/files/storage-files-prevent-file-share-deletion
- Niveaux et réhydratation : https://learn.microsoft.com/en-us/azure/storage/blobs/access-tiers-overview · https://learn.microsoft.com/en-us/azure/storage/blobs/archive-rehydrate-overview
- Soft delete et versioning : https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-blob-overview · https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-container-overview · https://learn.microsoft.com/en-us/azure/storage/blobs/versioning-overview
- Lifecycle : https://learn.microsoft.com/en-us/azure/storage/blobs/lifecycle-management-overview · https://learn.microsoft.com/en-us/azure/storage/blobs/lifecycle-management-policy-structure
