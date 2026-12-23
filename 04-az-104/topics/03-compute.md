# 3. Compute — 20–25 %
> AZ-104 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-03)

> Guide d'étude vérifié le 20/12/2026 : compétences **au 17 avril 2026** (page mise à jour le 30/11/2026, aucun changement pour ce domaine). Sauvegarde App Service, scale to zero de Container Apps, cache des disques et boot diagnostics revérifiés sur Learn le 21/12/2026.

## Le principe
- **En une phrase :** prendre le service le moins cher qui coche toutes les exigences, et savoir ce qui se modifie après création ou impose de recréer.
- **L'image à retenir :** un hôtel. ARM/Bicep est le bon de réservation ; la VM, une maison qu'on entretient soi-même ; le VMSS, un lotissement de maisons identiques qui grandit ou rétrécit selon la demande ; ACI, une chambre louée telle quelle, facturée à la seconde ; Container Apps, des chambres qui ouvrent quand des clients arrivent et ferment toutes quand il n'y a personne ; App Service, une suite dont la gamme (Basic, Standard, Premium) fixe les services inclus ; ACR, la bagagerie où l'on dépose les images.
- **La question à se poser à l'examen :** quel est le niveau ou le service **minimal** qui coche **toutes** les exigences, et l'action demandée impose-t-elle de recréer, de désallouer ou de redémarrer ?

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Le groupe doit refléter exactement le template | mode **Complete**, what-if avant (supprime le reste) |
| Template d'un environnement modifié à la main | **export du groupe** (état actuel, pas l'historique) |
| Convertir un JSON ARM en Bicep | `az bicep decompile` (build fait l'inverse) |
| Chiffrer aussi disque temporaire et caches | **encryption at host** (VM désallouée, jamais après ADE) |
| Survivre à la perte d'un datacenter | **zones** ou VMSS réparti sur zones (99,99 %) |
| Changer la région d'une VM | **Azure Resource Mover** (Move ne change pas la région) |
| Taille absente de la liste de resize | **désallouer** puis redimensionner (autre cluster possible) |
| Plus de 80 000 IOPS | **Ultra** (jamais en disque OS) |
| Jusqu'à 80 000 IOPS réglables à chaud | **Premium SSD v2** (jamais en disque OS) |
| Autoscale, tailles mélangées, Spot, VM existante | **VMSS Flexible** (VM standard, mode figé) |
| Job batch relancé seulement en cas d'erreur | ACI `--restart-policy OnFailure` (défaut : Always) |
| Zéro instance quand la file est vide | **Container Apps**, min 0 + règle KEDA (ACI sans autoscale) |
| Registre dans plusieurs régions ou derrière un private endpoint | ACR **Premium** (seule SKU qui le permet) |
| Slots de déploiement ou autoscale | **Standard** (le moins cher qui suffit) |
| Certificat TLS, VNet integration, private endpoint ou backup | **Basic** (le moins cher qui suffit) |
| Joindre l'app web par une IP privée | **private endpoint** (VNet integration = sortant) |
| Survivre à une panne de rack ou à une maintenance, sans zones | **availability set** (fault et update domains, 99,95 %, à la création) |
| Changer une VM de RG ou d'abonnement | **Move** (même région, même tenant, nouvel ID) |
| Domaine racine `contoso.com` sur App Service | Enregistrement **A** vers l'IP de l'app + **TXT `asuid`** (pas de CNAME à l'apex) |

## Fiches détaillées par sujet
- [ARM et Bicep](03-compute/01-arm-bicep.md) — lire et modifier un template ou un fichier Bicep, exercices « qu'est-ce qu'il faut changer ? », modes Incremental/Complete, what-if, deployment stacks, export du groupe ou de l'historique, decompile
- [Machines virtuelles](03-compute/02-vm.md) — création, encryption at host et retrait d'ADE, resize, move RG/abonnement, Resource Mover, disques, availability sets et zones, VMSS
- [Conteneurs](03-compute/03-conteneurs.md) — ACR (SKU, geo-replication, AcrPull), ACI (container groups, restart policy, limites), Container Apps (scale, révisions, jobs)
- [App Service](03-compute/04-app-service.md) — plans et scaling, domaine personnalisé, certificats et TLS, sauvegarde, réseau, slots et swap

## Ce qu'il faut maîtriser

### 1. ARM et Bicep : lire, modifier, déployer, exporter, convertir
Exemples complets (Bicep et ARM JSON), exercices de modification et limites : [ARM et Bicep](03-compute/01-arm-bicep.md).
- **Lire** : `parameters` (valeurs fournies), `variables` (valeurs calculées), `resources` (`type`, `apiVersion`, `name`, `location`, `dependsOn`, `copy`, `condition`), `outputs`. En Bicep : `param`, `var`, `resource`, `module`, `output`, `targetScope`, `existing`, `[for ...]`, `if (...)` et les décorateurs `@secure()`, `@allowed`, `@minValue`/`@maxValue`, `@description`.
- **Modifier** : boucle = `copy` + `copyIndex()` (ARM) ou `[for i in range(0, n): {...}]` (Bicep) ; condition = `"condition"` ou `= if (...)` ; ordre = `dependsOn` en ARM, implicite en Bicep (`plan.id`) ; secret = `securestring` / `@secure()` sans valeur par défaut ; ressource déjà là = `existing`.
- **Déployer** : `az deployment group|sub|mg|tenant create` ↔ `targetScope` ; `--location` obligatoire hors groupe de ressources ; paramètres par `main.bicepparam` ou JSON ; `what-if` pour prévisualiser (Create, Delete, Modify, NoChange, Ignore, NoEffect, Deploy).
- **Modes** : **Incremental** (défaut) laisse les ressources absentes du template mais réapplique la définition **complète** des ressources présentes. **Complete** supprime les ressources absentes, y compris celles dont la `condition` est fausse ; groupe de ressources seulement, ni portail, ni templates liés ; rien n'est supprimé si le groupe est verrouillé. Microsoft dépréciera Complete au profit des **deployment stacks**.
- **Exporter** : groupe ou ressources = **état actuel**, JSON ou Bicep, 200 ressources max (`az group export`) ; historique = **template exact** envoyé, JSON seulement (`az deployment group export`).
- **Convertir** : `az bicep decompile --file main.json` (JSON → Bicep, à relire) ; `az bicep build` (Bicep → JSON).

### 2. Machines virtuelles
Options de création, commandes, limites de move et tableaux de disques : [Machines virtuelles](03-compute/02-vm.md).
- **Créer** : figés à la création : zone ou availability set, image, VNet de la NIC principale, région, **Spot**. Région et zone ne changent ensuite que par **copie** de la VM (Azure Resource Mover), jamais par un *Move*. Défauts : **Trusted launch** (Gen2), **boot diagnostics** sur compte managé. Spot : 30 s de préavis, aucun SLA, éviction Deallocate par défaut. Custom Script Extension : une exécution, 90 min max.
- **Chiffrer** : SSE est toujours actif (CMK via un *disk encryption set*) mais ne couvre ni disque temporaire ni caches ; **encryption at host** les couvre : enregistrer la feature, désallouer la VM existante, impossible si la VM a eu **ADE**. ADE est retiré le 15/09/2028.
- **Redimensionner** : la VM **redémarre** ; taille absente de `az vm list-vm-resize-options` → **désallouer**. La désallocation libère l'IP publique dynamique, pas l'IP privée de la NIC.
- **Déplacer** : *Move* = autre groupe ou abonnement, même tenant, même région, nouvel ID, dépendances déplacées ensemble ; autre région = **Azure Resource Mover** ; autre tenant = impossible.
- **Disques** : < 6 000 IOPS → Standard SSD ; ≤ 20 000, tailles fixes → Premium SSD ; ≤ 80 000, réglable à chaud → **Premium SSD v2** ; au-delà → **Ultra**. v2 et Ultra : données seulement, pas de cache. Agrandir oui, réduire jamais ; changer de type VM désallouée. Cache : OS **ReadWrite**, données **ReadOnly**, journaux **None**. *Shared disks* (`maxShares`) : cluster, SSD ou Ultra seulement.
- **Disponibilité** : availability set (fault et update domains, 99,95 %, à la création seulement) ; zones (99,99 %) ; VM seule tout en Premium SSD ou Ultra : 99,9 %. **VMSS Flexible** (recommandé) : VM standard, tailles et Spot mélangés, VM existante attachable, autoscale Azure Monitor avec règles de scale-out **et** de scale-in ; mode d'orchestration figé à la création ; **pas d'accès sortant par défaut** (prévoir NAT gateway, LB avec outbound rules ou IP publique).

### 3. Conteneurs
SKU, rôles, limites, règles de scale et révisions : [Conteneurs](03-compute/03-conteneurs.md).

| Besoin | Service |
|---|---|
| Lancer vite un conteneur ou un job, sans orchestrateur, facturé à la seconde | **Azure Container Instances (ACI)** |
| Microservices ou API serverless, autoscale HTTP/événements, **scale to zero**, révisions | **Azure Container Apps (ACA)** |
| Contrôle total de Kubernetes | **AKS** |
| Application web avec slots, domaine et TLS intégrés, pas de scale to zero | **App Service** (Web App for Containers) |
| Stocker et construire des images | **Azure Container Registry (ACR)** |

- **ACR** : Basic, Standard, Premium (10, 100, 500 Gio) ; geo-replication, private endpoints, règles IP et CMK = **Premium** ; changement de SKU sans interruption. Pull sans secret : identité managée + **AcrPull** ; *admin user* désactivé par défaut, réservé aux tests. `az acr build` construit l'image dans Azure (ACR Tasks).
- **ACI** : *container group* = équivalent d'un pod (même hôte, IP, volumes) ; multi-conteneurs **Linux seulement** (YAML ou ARM/Bicep) ; taille fixe = somme des *requests*, **pas d'autoscale** ; restart policy `Always` (défaut), `OnFailure`, `Never`.
- **Container Apps** : *environment* commun (VNet, Log Analytics) ; min **0** / max **10** par défaut (1 000 max) ; règles HTTP (10 requêtes simultanées par défaut), TCP, custom KEDA. Les règles **CPU et mémoire ne descendent pas à 0**. Sans ingress ni règle, une app à min 0 ne redémarre jamais. Changer l'image ou une règle de scale crée une **révision** ; pas de scale vertical.

### 4. App Service
Limites par niveau, certificats, sauvegarde, réseau et détail du swap : [App Service](03-compute/04-app-service.md).

| Exigence | Niveau minimal |
|---|---|
| Domaine personnalisé sans HTTPS | Shared D1 (Windows) |
| TLS sur domaine, certificat managé gratuit, VNet integration, private endpoint, backup ; scale manuel jusqu'à 3 instances | **Basic** |
| Slots (5), autoscale par règles ou planning, 10 instances | **Standard** |
| 20 slots, 30 instances, *automatic scaling* piloté par le trafic HTTP | **Premium v2/v3/v4** |
| Isolation réseau complète, 100 instances | **Isolated v2** (ASE v3) |

- **Scale up** = changer de niveau ou de taille ; **scale out** = ajouter des instances ; les deux touchent **toutes les apps du plan**. Descendre de niveau échoue si les apps utilisent une fonction absente du niveau cible (des slots, par exemple).
- **Domaine personnalisé** (impossible en **Free**) : **CNAME** pour un sous-domaine, **A** pour l'apex, **TXT `asuid`** pour prouver la propriété.
- **Certificats** : managé gratuit (Basic+, renouvelé seul, **pas de wildcard**, non exportable) ; App Service certificate payant ; import Key Vault (rôle *Key Vault Certificate User*, synchronisation sous 24 h) ; PFX. **HTTPS Only**, TLS minimal **1.2** par défaut ; binding SNI ou IP SSL.
- **Sauvegarde** (Basic+, Basic : slot production seulement) : automatique toutes les heures, 30 jours, 30 Go, non configurable ; custom vers un compte de stockage (SAS) : **2 h minimum, 12 par jour**, **10 Go** dont 4 Go de base liée, quel que soit le niveau. Les bases liées disparaissent le 31/03/2028. Restaurer **arrête** l'app : restaurer dans un slot, puis swap.
- **Réseau** : *access restrictions* = entrant filtré ; **private endpoint** = entrant privé ; **VNet integration** = **sortant** (sous-réseau dédié délégué, /28 min, /26 recommandé, même région).
- **Slots** (Standard+) : le swap applique d'abord **à la source** les réglages collants de la cible (la prod), redémarre et préchauffe la source avec ces réglages, puis échange le routage. Production toujours en cible ; rollback = re-swap ; *swap with preview* ; *auto swap* (pas sur Linux). Restent sur le slot : domaines, TLS, scale, identités managées, VNet integration et réglages cochés *Deployment slot setting*.

### 5. Commandes à reconnaître

| Commande | Ce qu'elle fait |
|---|---|
| `az deployment group create --mode Complete` | Déploie et supprime ce qui n'est pas dans le template |
| `az deployment group what-if` | Aperçu des changements sans déployer |
| `az group export` / `az deployment group export` | Export de l'état actuel / du template d'un déploiement passé |
| `az bicep decompile` / `az bicep build` | ARM → Bicep / Bicep → ARM |
| `az vm deallocate` / `az vm resize` / `az vm list-vm-resize-options` | Libérer l'hôte / changer de taille / tailles disponibles |
| `az vm update --set securityProfile.encryptionAtHost=true` | Activer encryption at host (VM désallouée) |
| `az resource move` | Changer de RG/abonnement |
| `az vmss scale --new-capacity` | Nombre d'instances manuel |
| `az monitor autoscale create` / `rule create` | Profil et règles d'autoscale (VMSS, App Service) |
| `az acr build` | Build d'image dans ACR (ACR Tasks) |
| `az container create --restart-policy` | Conteneur ACI avec politique de redémarrage |
| `az containerapp up` | Crée env + app (+ build) en une commande |
| `az webapp deployment slot swap` | Swap de slots |

## Mind map
```mermaid
mindmap
  root((Compute AZ-104))
    ARM et Bicep
      Lire param var resource output
      Incremental par défaut
      Complete supprime le reste
      Export RG ou historique
      Decompile vers Bicep
    VM
      Chiffrement
        Encryption at host
        ADE retiré en 2028
      Taille et déplacement
        Resize redémarre
        Move RG ou abonnement
        Resource Mover inter-région
      Disques
        Premium SSD v2 réglable
        Ultra jamais en OS
      Disponibilité
        Set rack SLA 99,95
        Zones SLA 99,99
      VMSS Flexible recommandé
    Conteneurs
      ACR
        Premium geo-replication
        AcrPull via identité
      ACI restart policy
      Container Apps
        Scale to zero
        Règle crée révision
    App Service
      Plan
        Basic VNet integration
        Standard slots autoscale
        Premium automatic scaling
      Domaine CNAME A TXT
      Certificat managé gratuit
      Backup Basic et plus
      Slots
        Swap sans coupure
        Slot setting collant
```

## Cheat codes
- **« Set = rack, Zone = bâtiment »**
  Un availability set survit à une panne de rack (99,95 %), des zones à la perte d'un datacenter entier (99,99 %).
- **« Up = plus gros, Out = plus nombreux »**
  Scale up change le niveau ou la taille ; scale out ajoute des instances.
- **« Ce qui colle au slot ne voyage pas »**
  Domaines, TLS, scale, identités managées, VNet integration et réglages cochés restent ; le code et les réglages non cochés partent au swap. Avant l'échange, la source reçoit les réglages collants de la prod et se préchauffe avec.
- **« CNAME pour www, A pour l'apex, TXT pour prouver »**
  Sous-domaine, domaine racine, puis enregistrement `asuid` de vérification.
- **« Decompile vers Bicep, build vers JSON »**
  Les deux sens de conversion, dans le bon ordre.
- **« Complete = coupe-tout »**
  Tout ce qui n'est pas dans le template est supprimé du groupe de ressources.
- **« ACI = docker run, ACA = KEDA »**
  ACI lance un conteneur tel quel, sans autoscale ; Container Apps scale sur des événements, jusqu'à zéro.
- **« Premium pour sortir »**
  Sortir de la région (geo-replication) ou d'Internet (private endpoint) : seule la SKU Premium d'ACR le permet.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 3 FD, 20 UD (5 par défaut) | Fault et update domains max d'un availability set, figés à la création | Trois racks, vingt vagues de redémarrage |
| 99,95 % / 99,99 % / 99,9 % | SLA availability set (2 VM+) / zones (2 zones+) / VM seule tout en Premium SSD ou Ultra | Rack, bâtiment, VM seule |
| 30 s | Préavis d'éviction d'une VM Spot (aucun SLA) | |
| 90 min | Durée max d'une Custom Script Extension | |
| 15/09/2028 | Retrait d'ADE : migrer vers encryption at host avant | ADE 2028, encryption at host maintenant |
| 08/09/2028 | Fin du Standard HDD comme disque OS | |
| 400 000 / 80 000 / 20 000 / 6 000 / 2 000 | IOPS max par disque : Ultra / Premium SSD v2 / Premium SSD / Standard SSD / Standard HDD | Ordre décroissant de prix |
| 4 Tio | Au-delà, plus de cache d'hôte | |
| 3 à 10 / 15 | `maxShares` : Premium ou Standard SSD selon la taille / Ultra et Premium SSD v2 | |
| 1 000 | Instances max d'un VMSS (Uniform : 100 avec répartition FD garantie) | |
| 20 profils, 10 règles | Autoscale Azure Monitor : profils par paramètre, règles par profil | |
| 4 h | Verrouillage max des groupes source et cible pendant un move | |
| 200 | Ressources max à l'export d'un groupe | |
| 800 | Ressources max par template ; déploiements max dans l'historique d'un scope | |
| 10 / 100 / 500 Gio | Stockage inclus ACR Basic / Standard / Premium | ×10 puis ×5 |
| 3 h | Durée du jeton `az acr login` | |
| 1 vCPU / 1 Go | Minimum d'un container group ACI | |
| 0 / 10 / 1 000 | Container Apps : min et max réplicas par défaut, max configurable | |
| 10 | Requêtes HTTP simultanées par réplica, défaut d'une règle HTTP ACA | |
| 30 s / 300 s | Container Apps : interrogation KEDA / cooldown avant de retomber à 0 | |
| /27 et /23 | Sous-réseau ACA : workload profiles (délégué) / Consumption only | |
| 3 / 10 / 30 / 100 | Instances max Basic / Standard / Premium v2+ / Isolated v2 | |
| 5 / 20 | Slots hors production : Standard / Premium et Isolated | |
| 1 h, 30 jours, 30 Go | Sauvegarde automatique App Service, non configurable | |
| 2 h, 12 par jour, 10 Go dont 4 Go | Sauvegarde custom, tous niveaux confondus | 12 × 2 h = 24 h |
| 31/03/2028 | Fin des bases liées dans les sauvegardes custom | |
| /28 min, /26 recommandé | Sous-réseau dédié de la VNet integration | |
| TLS 1.2 | Version TLS minimale par défaut d'App Service | |
| 24 h | Délai de synchronisation d'un certificat importé de Key Vault | |

## Pièges d'examen
- Vouloir ajouter une VM **existante** à un availability set : impossible, il faut la recréer (en revanche on peut attacher une VM à un **VMSS Flexible**).
- Proposer **Basic** pour des slots ou de l'autoscale : non, il faut **Standard** minimum. Mais Basic suffit pour TLS, VNet integration, backup et private endpoint.
- Proposer **Free** pour un domaine personnalisé, ou **Shared** pour du HTTPS sur domaine personnalisé.
- Croire que la **VNet integration** rend l'app joignable en privé : non, c'est sortant ; pour l'entrant privé, **private endpoint**.
- Déplacer une VM vers une **autre région** avec *Move* : non, c'est **Azure Resource Mover** (ou ASR). Move change seulement RG/abonnement, dans le même tenant.
- Oublier qu'un **resize redémarre** la VM, et qu'il faut **désallouer** si la taille n'est pas listée.
- Mettre un disque **Ultra / Premium SSD v2** en disque OS, ou vouloir **réduire** un disque : impossible.
- Encryption at host : enregistrer la feature, **désallouer** la VM existante, et c'est **impossible si la VM a déjà eu ADE**.
- Croire que SSE avec CMK chiffre le disque temporaire : non, c'est **encryption at host**.
- Choisir ACI quand la question exige **l'autoscale** ou le scale to zero piloté par événements : c'est **Container Apps**.
- Compter sur une règle **CPU ou mémoire** pour qu'une Container App tombe à zéro : impossible ; il faut une règle HTTP, TCP ou événementielle.
- Choisir `Never` pour un batch qui doit être relancé en cas d'erreur : c'est **`OnFailure`**. Et `Always` est la valeur **par défaut**.
- Utiliser le compte **admin** ACR en production : préférer une managed identity avec **AcrPull**.
- Choisir **Standard** ACR pour la geo-replication ou un private endpoint : il faut **Premium**.
- Lancer un déploiement en mode **Complete** sur un RG partagé : les ressources absentes du template sont supprimées.
- Croire que le mode **Incremental** ne touche à rien : il applique la définition complète de chaque ressource du template ; un tag ajouté à la main disparaît au redéploiement.
- Croire qu'un swap emporte le **domaine** ou le **certificat** du slot : non, ils restent. Et un app setting **non coché** *Deployment slot setting* part avec le code.
- Restaurer un backup directement sur la prod : la restauration **arrête** l'app ; passer par un slot.
- Croire qu'un plan Premium permet une sauvegarde custom toutes les heures : le minimum est **2 h** et **12 sauvegardes par jour**, quel que soit le niveau.
- Mapper un **apex** avec un CNAME : non, enregistrement **A** + TXT `asuid`.
- Exporter depuis l'**historique de déploiement** pour capturer des changements manuels : non, c'est l'export du **RG** (état actuel).
- Convertir une VM existante en **Spot** (ou l'inverse) : impossible, Spot se choisit à la création. Spot = aucun SLA, éviction avec 30 s de préavis.
- Mettre un disque de **journaux** (écriture intensive) en cache ReadOnly ou ReadWrite : la recommandation est **None** ; ReadOnly pour les fichiers de données.
- Vouloir partager un **Standard HDD** entre deux VM d'un cluster, ou changer `maxShares` disque attaché : shared disks = SSD/Ultra uniquement, disque détaché pour modifier.
- Relancer une **Custom Script Extension** avec exactement la même configuration : rien ne se passe ; changer un paramètre (`timestamp`).

## Lab guidé

**Durée** : 90–120 min · **Outil** : Azure Cloud Shell (Bash) · **Coût estimé** : < 1,50 € si tout est supprimé dans la foulée (prix indicatifs : contrôlez sur la calculatrice Azure) : VM B1s/B2s ~30 min ≈ 0,03 € · disques + snapshot < 0,05 € · VMSS 1–2 × B1s ~15 min ≈ 0,02 € · ACR Basic ≈ 0,05 € · ACI ~10 min ≈ 0,01 € · Container Apps Consumption ≈ 0 € (offre gratuite mensuelle) · plan S1 ~45 min ≈ 0,10 €.

> ⚠️ Si votre abonnement n'a pas de quota pour une taille, prenez une autre taille B ou changez de région. **Ne sautez pas le nettoyage.**

**Étape 0 — Préparer (5 min)**
```bash
LOC=francecentral
RG=rg-az104-compute-lab
SUFFIX=$RANDOM
az group create -n $RG -l $LOC
for p in Microsoft.App Microsoft.OperationalInsights Microsoft.ContainerInstance Microsoft.ContainerRegistry Microsoft.Web; do
  az provider register --namespace $p
done
mkdir -p ~/lab-compute && cd ~/lab-compute
```
Résultat attendu : RG créé (`"provisioningState": "Succeeded"`), fournisseurs en cours d'enregistrement.

**Étape 1 — Déployer un fichier Bicep (10 min)**
```bash
cat > main.bicep <<'EOF'
@allowed([ 'Standard_LRS', 'Standard_GRS' ])
param skuName string = 'Standard_LRS'
param location string = resourceGroup().location
var saName = 'stlab${uniqueString(resourceGroup().id)}'

resource sa 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: saName
  location: location
  sku: { name: skuName }
  kind: 'StorageV2'
  properties: { minimumTlsVersion: 'TLS1_2' }
}
output saName string = sa.name
EOF
az deployment group create -g $RG -n deploy-v1 --template-file main.bicep --parameters skuName=Standard_LRS
```
Résultat attendu : déploiement `Succeeded`, l'output `saName` affiche le nom du compte.

**Étape 2 — Modifier et redéployer (10 min)**
1. Ajoutez `'Standard_ZRS'` dans `@allowed` et un tag : `tags: { env: 'lab' }` dans la ressource.
2. Ajoutez à la main (portail) un tag `owner=moi` sur le compte de stockage.
3. Prévisualisez puis redéployez :
```bash
az deployment group what-if -g $RG --template-file main.bicep --parameters skuName=Standard_ZRS
az deployment group create -g $RG -n deploy-v2 --template-file main.bicep --parameters skuName=Standard_ZRS
az storage account show -g $RG -n <saName> --query "{sku:sku.name, tags:tags}"
```
Résultat attendu : what-if montre `~ Modify` (sku, tags) ; après déploiement, SKU `Standard_ZRS` et le tag `owner` a **disparu** (incrémental = par ressource, pas par propriété).

**Étape 3 — Exporter et décompiler (10 min)**
```bash
az group export -n $RG > exported-rg.json                 # état actuel
az deployment group export -g $RG -n deploy-v2 > deploy-v2.json   # template exact du déploiement
az bicep decompile --file deploy-v2.json
ls *.bicep && head -20 deploy-v2.bicep
```
Résultat attendu : `exported-rg.json` contient des valeurs codées en dur ; `deploy-v2.bicep` est créé (avertissements possibles).

**Étape 4 — VM : création, resize, disque de données (25 min)**
```bash
az vm create -g $RG -n vm-lab --image Ubuntu2204 --size Standard_B1s \
  --admin-username azureuser --generate-ssh-keys \
  --public-ip-address "" --nsg "" --storage-sku StandardSSD_LRS
az vm list-vm-resize-options -g $RG -n vm-lab --query "[?contains(name,'B2')].name" -o tsv
az vm resize -g $RG -n vm-lab --size Standard_B2s
az vm disk attach -g $RG --vm-name vm-lab --name disk-data1 --new --size-gb 4 --sku Standard_LRS
az vm deallocate -g $RG -n vm-lab
az disk update -g $RG -n disk-data1 --size-gb 8
az snapshot create -g $RG -n snap-data1 --source disk-data1 --incremental true
az vm disk detach -g $RG --vm-name vm-lab --name disk-data1
az vm show -g $RG -n vm-lab -d --query "{size:hardwareProfile.vmSize, power:powerState}"
```
Résultat attendu : la VM passe en B2s (redémarrage pendant le resize) ; disque de 8 Go ; snapshot créé ; VM `VM deallocated`. Essayez `az disk update --size-gb 4` : **erreur** (réduction impossible).
Optionnel : `az feature show --namespace Microsoft.Compute --name EncryptionAtHost` ; si `Registered` et la taille compatible, `az vm update -g $RG -n vm-lab --set securityProfile.encryptionAtHost=true` (VM désallouée).

**Étape 5 — VMSS + autoscale (optionnel selon quota, 15 min)**
```bash
az vmss create -g $RG -n vmss-lab --image Ubuntu2204 --vm-sku Standard_B1s \
  --orchestration-mode Flexible --instance-count 1 --lb "" \
  --admin-username azureuser --generate-ssh-keys
az monitor autoscale create -g $RG --resource vmss-lab --resource-type Microsoft.Compute/virtualMachineScaleSets \
  --name as-lab --min-count 1 --max-count 2 --count 1
az monitor autoscale rule create -g $RG --autoscale-name as-lab --condition "Percentage CPU > 70 avg 5m" --scale out 1
az monitor autoscale rule create -g $RG --autoscale-name as-lab --condition "Percentage CPU < 30 avg 5m" --scale in 1
az vmss scale -g $RG -n vmss-lab --new-capacity 2
az vm list -g $RG --query "[?virtualMachineScaleSet!=null].name" -o tsv
az vmss delete -g $RG -n vmss-lab --no-wait
```
Résultat attendu : profil d'autoscale avec 2 règles ; 2 VM standard visibles (Flexible = VM normales) ; VMSS supprimé.

**Étape 6 — ACR build puis exécution dans ACI (15 min)**
```bash
ACR=acrlab$SUFFIX
az acr create -g $RG -n $ACR --sku Basic
echo "FROM mcr.microsoft.com/azuredocs/aci-helloworld:latest" > Dockerfile
az acr build -r $ACR -t hello:v1 .
az acr update -n $ACR --admin-enabled true           # lab uniquement
ACR_PWD=$(az acr credential show -n $ACR --query "passwords[0].value" -o tsv)
az container create -g $RG -n aci-hello --image $ACR.azurecr.io/hello:v1 --os-type Linux \
  --cpu 1 --memory 1 --ports 80 --ip-address Public --restart-policy Always \
  --registry-login-server $ACR.azurecr.io --registry-username $ACR --registry-password $ACR_PWD
az container show -g $RG -n aci-hello --query "{state:instanceView.state, ip:ipAddress.ip}"
az container delete -g $RG -n aci-hello --yes
```
Résultat attendu : `az acr build` affiche les logs de build et pousse `hello:v1` ; l'ACI est `Running`, l'IP affiche la page « Welcome to Azure Container Instances ».

**Étape 7 — Container App avec règle de scale (15 min)**
```bash
az containerapp up -n ca-hello -g $RG --location $LOC --environment cae-lab \
  --image mcr.microsoft.com/k8se/quickstart:latest --ingress external --target-port 80
az containerapp update -n ca-hello -g $RG --min-replicas 0 --max-replicas 3 \
  --scale-rule-name http-rule --scale-rule-type http --scale-rule-http-concurrency 20
az containerapp revision list -n ca-hello -g $RG -o table
az containerapp show -n ca-hello -g $RG --query properties.configuration.ingress.fqdn -o tsv
```
Résultat attendu : URL publique fonctionnelle ; **deux révisions** listées (la règle de scale a créé une nouvelle révision) ; après quelques minutes sans trafic, `az containerapp replica list -n ca-hello -g $RG` renvoie 0 réplica.

**Étape 8 — App Service : plan, slot, swap, setting collant (20 min)**
```bash
APP=app-lab-$SUFFIX
az appservice plan create -g $RG -n plan-lab --sku S1 --is-linux
az webapp create -g $RG -p plan-lab -n $APP --runtime "NODE:22-lts"   # vérifier avec az webapp list-runtimes --os linux
az webapp update -g $RG -n $APP --https-only true
az webapp config set -g $RG -n $APP --min-tls-version 1.2
az webapp config appsettings set -g $RG -n $APP --settings GREETING=v1 --slot-settings ENV_NAME=production
az webapp deployment slot create -g $RG -n $APP --slot staging
az webapp config appsettings set -g $RG -n $APP --slot staging --settings GREETING=v2 --slot-settings ENV_NAME=staging
az webapp deployment slot swap -g $RG -n $APP --slot staging --target-slot production
az webapp config appsettings list -g $RG -n $APP --query "[].{name:name, value:value, sticky:slotSetting}" -o table
```
Résultat attendu : en production après swap, `GREETING=v2` (échangé) et `ENV_NAME=production` (**sticky**, resté). Essayez `az appservice plan update -g $RG -n plan-lab --sku B1` : doit être **refusé** tant que le slot existe (Basic n'a pas de slots).

**Étape 9 — Nettoyage (obligatoire, 5 min)**
```bash
az group delete -n $RG --yes --no-wait
az group list --query "[?starts_with(name,'rg-az104')].{name:name, state:properties.provisioningState}" -o table
az group list --query "[?starts_with(name,'ME_') || starts_with(name,'NetworkWatcherRG')].name" -o tsv
rm -rf ~/lab-compute
```
Résultat attendu : le RG passe en `Deleting` puis disparaît. Vérifiez qu'aucun RG créé automatiquement (ex. `ME_...` pour Container Apps si présent) ne reste, sinon supprimez-le aussi. Contrôlez *Cost Management* le lendemain.

## Questions d'entraînement

**Q1.** *(Deploy resources by using an ARM template or a Bicep file — single choice)*
Resource group RG1 contains VM1, VNET1 and ST1. You deploy a template that defines VNET1 and ST2 by running `az deployment group create -g RG1 --template-file main.json --mode Complete`. No locks exist. What does RG1 contain after the deployment?
A. VM1, VNET1, ST1, ST2 · B. VNET1, ST2 · C. VNET1, ST1, ST2 · D. VM1, VNET1, ST2

<details><summary>Réponse</summary>

**B.** En mode Complete, Resource Manager supprime du RG toutes les ressources absentes du template : VM1 et ST1 disparaissent, VNET1 est conservé/mis à jour, ST2 est créé. A correspond au mode Incremental (défaut). C et D suppriment de façon partielle, ce que Complete ne fait jamais. Un verrou sur le RG aurait empêché les suppressions.
</details>

**Q2.** *(Modify an existing Bicep file — complete the snippet)*
You must deploy `count` storage accounts, and deploy the Log Analytics workspace only when `env` is `prod`. Complete the blanks.
```bicep
resource stg 'Microsoft.Storage/storageAccounts@2023-05-01' = [ ____1____ : {
  name: 'st${uniqueString(resourceGroup().id)}${i}'
  location: location
  sku: { name: 'Standard_LRS' }
  kind: 'StorageV2'
}]
resource law 'Microsoft.OperationalInsights/workspaces@2023-09-01' = ____2____ {
  name: 'law-${env}'
  location: location
}
```
A. 1 = `copy i in count` · 2 = `condition(env == 'prod')`
B. 1 = `for i in range(0, count)` · 2 = `if (env == 'prod')`
C. 1 = `for i in count` · 2 = `when env == 'prod'`
D. 1 = `foreach i in range(1, count)` · 2 = `if env = 'prod'`

<details><summary>Réponse</summary>

**B.** La boucle Bicep s'écrit `[for i in range(0, count): {...}]` et la condition `= if (env == 'prod') {...}`. A mélange la syntaxe ARM JSON (`copy`, `condition`) avec Bicep. C : `for i in count` ne fonctionne pas sur un entier, et `when` n'existe pas. D : `foreach` n'existe pas, `=` n'est pas un opérateur de comparaison, et les parenthèses sont obligatoires.
</details>

**Q3.** *(Export a deployment as an ARM template — single choice)*
Six months ago, RG2 was deployed from a template. Since then, administrators changed several settings in the portal and added two resources manually. You need a template that reflects the **current** configuration of only three specific resources. What should you use?
A. `az deployment group export` · B. `az group export --name RG2 --resource-ids <id1> <id2> <id3>` · C. `az bicep build` · D. Deployments blade → Template

<details><summary>Réponse</summary>

**B.** L'export depuis le RG (ou les ressources) produit un instantané de l'état **actuel**, changements manuels compris, et permet de choisir les ressources avec `--resource-ids`. A et D renvoient le template **exact** du déploiement d'origine : sans les changements manuels ni les ressources ajoutées, et sans possibilité de choisir un sous-ensemble. C compile du Bicep en JSON, sans rapport.
</details>

**Q4.** *(Configure encryption at host — multi-select, choose three)*
VM1 is a running Azure VM with platform-managed keys. You plan to enable encryption at host on VM1. Which three conditions or actions are required?
A. Register the `EncryptionAtHost` feature for the subscription
B. Create an Azure Key Vault and a disk encryption set
C. Deallocate VM1 before applying the change
D. Ensure VM1 has never had Azure Disk Encryption enabled
E. Convert all disks to Premium SSD
F. Enable a system-assigned managed identity on VM1

<details><summary>Réponse</summary>

**A, C, D.** Il faut enregistrer la feature `Microsoft.Compute/EncryptionAtHost`, désallouer la VM existante (puis la réallouer), et la VM ne doit jamais avoir eu ADE (incompatibilité documentée). B n'est nécessaire qu'avec des **clés gérées par le client** ; avec les clés plateforme, pas de Key Vault. E : encryption at host fonctionne avec tous les types de disques managés (la **taille de VM** doit être compatible, pas le type de disque). F : aucune identité managée n'est requise sur la VM.
</details>

**Q5.** *(Deploy VMs to availability zones and availability sets — yes/no series)*
An application runs on four VMs in West Europe. It must stay available if an entire datacenter fails, with a 99.99 % SLA. For each statement, answer Yes or No.
1. Deploying the four VMs in an availability set with three fault domains meets the requirement.
2. Deploying a Virtual Machine Scale Set in Flexible orchestration mode spread across zones 1, 2 and 3 meets the requirement.
3. You can meet the requirement by adding the four existing VMs to a new availability set from the VM properties.

<details><summary>Réponse</summary>

**1 : Non. 2 : Oui. 3 : Non.**
1. Un availability set répartit les VM entre racks (fault domains) d'**un même datacenter** : SLA 99,95 %, pas de protection contre la perte du datacenter.
2. Des instances réparties sur plusieurs zones donnent le SLA 99,99 % et survivent à la perte d'une zone ; Flexible est le mode recommandé.
3. On ne peut pas ajouter une VM existante à un availability set (il faut la recréer), et un set ne répondrait de toute façon pas au besoin.
</details>

**Q6.** *(Manage virtual machine disks — single choice)*
A database VM needs a **data** disk with 60,000 IOPS, sub-millisecond latency, and the ability to raise IOPS during month-end without detaching the disk. Cost must be minimized. Which disk type?
A. Premium SSD P80 · B. Premium SSD v2 · C. Ultra Disk · D. Standard SSD E80

<details><summary>Réponse</summary>

**B.** Premium SSD v2 monte jusqu'à 80 000 IOPS, offre une latence inférieure à la milliseconde, et ses IOPS/débit se règlent sans arrêt ; c'est le meilleur rapport prix/performance. A plafonne à 20 000 IOPS. C répond techniquement mais coûte plus cher (utile au-delà de 80 000 IOPS). D plafonne à 6 000 IOPS.
</details>

**Q7.** *(Deploy and configure Virtual Machine Scale Sets — single choice)*
You need a scale set that mixes Spot and pay-as-you-go instances of different VM sizes, supports Azure Backup on instances, and lets you attach an existing VM. What should you configure?
A. Uniform orchestration with overprovisioning · B. Flexible orchestration · C. An availability set with 3 fault domains · D. Uniform orchestration with a rolling upgrade policy

<details><summary>Réponse</summary>

**B.** Le mode Flexible gère des VM Azure standard : mélange de tailles et de Spot/à la demande, Azure Backup, attachement d'une VM existante. A et D : en mode Uniform, les instances sont identiques et tout Spot ou tout régulier ; pas d'Azure Backup ni d'ajout de VM existante (l'upgrade policy ne change rien). C : un availability set n'est pas un scale set (pas d'autoscale) et ne supporte pas Spot.
</details>

**Q8.** *(Provision a container by using Azure Container Instances — single choice)*
A nightly job, stored in a private ACR, must run in a container, stop when it finishes successfully, and be retried automatically only if it crashes. The container must pull the image without stored credentials. What should you configure?
A. ACI with `--restart-policy Always` and the ACR admin user
B. ACI with `--restart-policy OnFailure` and a managed identity that has the AcrPull role
C. ACI with `--restart-policy Never` and a managed identity that has the AcrPush role
D. Azure Container Apps with `--min-replicas 1`

<details><summary>Réponse</summary>

**B.** `OnFailure` redémarre seulement en cas de code de sortie différent de 0 et laisse le conteneur en *Terminated* après un succès ; une identité managée avec **AcrPull** évite tout secret. A : `Always` (défaut) relance le job en boucle, et le compte admin est un identifiant partagé. C : `Never` ne relance pas proprement après un échec, et AcrPush donne plus de droits que nécessaire. D : une app à min 1 tourne en permanence ; pour du batch planifié, Container Apps propose des *jobs*, pas une app.
</details>

**Q9.** *(Manage sizing and scaling for containers — multi-select, choose two)*
A container app processes messages from an Azure Service Bus queue. It must run **zero** replicas when the queue is empty and scale out to 20 replicas under load. Which two settings should you configure?
A. `--min-replicas 0` and `--max-replicas 20`
B. An HTTP scale rule with `--scale-rule-http-concurrency 20`
C. A custom scale rule of type `azure-servicebus` with `messageCount` metadata
D. A CPU scale rule at 70 %
E. Increase the container CPU allocation to 4 vCPU

<details><summary>Réponse</summary>

**A et C.** Les limites min 0 / max 20 autorisent le scale to zero et plafonnent à 20 ; la règle custom KEDA `azure-servicebus` déclenche le scale selon la longueur de la file. B : une règle HTTP réagit aux requêtes entrantes, pas aux messages en file. D : une règle CPU ne reflète pas la file et ne permet pas de retomber à 0. E : c'est du dimensionnement vertical, qui ne gère pas le nombre de réplicas (et le scaling vertical automatique n'existe pas).
</details>

**Q10.** *(Provision an App Service plan — single choice)*
A web app needs: a custom domain with TLS, **three** staging slots, rule-based autoscale, outbound access to a VM in a VNet, and private inbound access from that VNet. Which plan tier has the lowest cost?
A. Basic B1 · B. Standard S1 · C. Premium v3 P0v3 · D. Isolated v2 I1v2

<details><summary>Réponse</summary>

**B.** Standard est le premier niveau avec slots (5) et autoscale ; il supporte TLS, VNet integration (sortant) et private endpoint (entrant privé). A : Basic n'a ni slots ni autoscale. C répond aussi mais coûte plus cher (utile pour plus de 5 slots, 30 instances, automatic scaling). D : ASE, bien plus cher, inutile ici.
</details>

**Q11.** *(Map an existing custom DNS name / Configure certificates and TLS — ordering)*
You must serve `https://www.contoso.com` from App1, currently in the **Free** tier, by using a free certificate. Put the five actions in order.
- a. Create an App Service managed certificate for www.contoso.com
- b. Scale up the App Service plan to Basic B1
- c. Add an SNI SSL binding for www.contoso.com
- d. Create a CNAME record `www` → `app1.azurewebsites.net` and a TXT record `asuid.www`
- e. Add and validate the custom domain in App1

<details><summary>Réponse</summary>

**b → d → e → a → c.** Le niveau Free ne supporte ni domaine personnalisé ni certificat managé : on passe d'abord en Basic. On crée ensuite les enregistrements DNS (CNAME de mappage + TXT `asuid.www` de vérification), puis on ajoute et valide le domaine dans l'app. Le certificat managé exige un domaine déjà mappé. Le binding SNI vient en dernier, car il lie un certificat existant à un domaine existant. (Le portail peut enchaîner e, a et c en un seul assistant, mais l'ordre logique reste le même.)
</details>

**Q12.** *(Configure deployment slots — multi-select, choose three)*
App1 has a production slot and a staging slot. You swap staging into production. Which three items stay with the production slot (are **not** swapped)?
A. The custom domain `www.contoso.com` and its TLS binding
B. An app setting `API_URL` with no *Deployment slot setting* checkbox
C. The scale-out settings (instance count and autoscale)
D. A connection string marked *Deployment slot setting*
E. Handler mappings
F. The language framework version

<details><summary>Réponse</summary>

**A, C, D.** Domaines personnalisés et bindings TLS, réglages de scale et settings marqués *Deployment slot setting* sont spécifiques au slot. B : un app setting non coché suit le code et part donc avec le swap. E et F (handler mappings, version du langage) font partie des éléments échangés.
</details>

## Auto-test
1. Quelle commande convertit `azuredeploy.json` en Bicep ?
<details><summary>Réponse</summary><code>az bicep decompile --file azuredeploy.json</code> (crée <code>azuredeploy.bicep</code> ; <code>az bicep build</code> fait l'inverse).</details>

2. Une app doit avoir un slot de préproduction et l'autoscale, au coût minimal. Quel niveau ?
<details><summary>Réponse</summary><strong>Standard</strong> (S1) : premier niveau avec slots (5 hors production) et autoscale par règles.</details>

3. Après un swap, le domaine personnalisé et le certificat sont-ils passés dans l'autre slot ?
<details><summary>Réponse</summary>Non : domaines personnalisés, certificats non publics et bindings TLS restent attachés au slot, comme le scale, les identités managées, la VNet integration et les settings marqués <em>Deployment slot setting</em>.</details>

4. Il faut survivre à la perte d'un datacenter avec 2 VM. Availability set ou zones ? Quel SLA ?
<details><summary>Réponse</summary><strong>Availability zones</strong> (ou VMSS Flexible réparti sur les zones), SLA 99,99 %. L'availability set (99,95 %) ne protège qu'à l'intérieur d'un datacenter.</details>

5. Un conteneur doit traiter des messages d'une file et tomber à 0 instance quand la file est vide. Quel service ?
<details><summary>Réponse</summary><strong>Azure Container Apps</strong> avec une règle de scale custom (KEDA, ex. <code>azure-servicebus</code> ou <code>azure-queue</code>) et <code>minReplicas</code> = 0. ACI n'a pas d'autoscale.</details>

## Sources
- Examen : [guide d'étude AZ-104](https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104)
- ARM/Bicep : [modes de déploiement](https://learn.microsoft.com/en-us/azure/azure-resource-manager/templates/deployment-modes) · [export de template (CLI)](https://learn.microsoft.com/en-us/azure/azure-resource-manager/templates/export-template-cli) · [decompile ARM → Bicep](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/decompile) · [déplacer des ressources](https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/move-resources-overview)
- VM : [chiffrement des disques](https://learn.microsoft.com/en-us/azure/virtual-machines/disk-encryption-overview) · [encryption at host (CLI)](https://learn.microsoft.com/en-us/azure/virtual-machines/linux/disks-enable-host-based-encryption-cli) · [resize](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/resize-vm) · [types de disques](https://learn.microsoft.com/en-us/azure/virtual-machines/disks-types) · [options de disponibilité](https://learn.microsoft.com/en-us/azure/virtual-machines/availability) · [availability sets](https://learn.microsoft.com/en-us/azure/virtual-machines/availability-set-overview) · [Trusted launch](https://learn.microsoft.com/en-us/azure/virtual-machines/trusted-launch) · [Spot VMs](https://learn.microsoft.com/en-us/azure/virtual-machines/spot-vms) · [boot diagnostics](https://learn.microsoft.com/en-us/azure/virtual-machines/boot-diagnostics) · [Custom Script Extension](https://learn.microsoft.com/en-us/azure/virtual-machines/extensions/custom-script-windows) · [cache des disques](https://learn.microsoft.com/en-us/azure/virtual-machines/premium-storage-performance#disk-caching-settings) · [shared disks](https://learn.microsoft.com/en-us/azure/virtual-machines/disks-shared) · [IP privées](https://learn.microsoft.com/en-us/azure/virtual-network/ip-services/private-ip-addresses)
- VMSS : [modes d'orchestration](https://learn.microsoft.com/en-us/azure/virtual-machine-scale-sets/virtual-machine-scale-sets-orchestration-modes) · [autoscale (CLI)](https://learn.microsoft.com/en-us/azure/virtual-machine-scale-sets/tutorial-autoscale-cli)
- Conteneurs : [SKU ACR](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-skus) · [authentification ACR](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-authentication) · [rôles ACR](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-rbac-built-in-roles-overview) · [ACI container groups](https://learn.microsoft.com/en-us/azure/container-instances/container-instances-container-groups) · [ACI restart policy](https://learn.microsoft.com/en-us/azure/container-instances/container-instances-restart-policy) · [Container Apps scaling](https://learn.microsoft.com/en-us/azure/container-apps/scale-app) · [scaling CPU/mémoire](https://learn.microsoft.com/en-us/azure/container-apps/tutorial-scaling) · [Container Apps environments](https://learn.microsoft.com/en-us/azure/container-apps/environment)
- App Service : [plans](https://learn.microsoft.com/en-us/azure/app-service/overview-hosting-plans) · [limites](https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits#azure-app-service-limits) · [scale up](https://learn.microsoft.com/en-us/azure/app-service/manage-scale-up) · [automatic scaling](https://learn.microsoft.com/en-us/azure/app-service/manage-automatic-scaling) · [domaine personnalisé](https://learn.microsoft.com/en-us/azure/app-service/app-service-web-tutorial-custom-domain) · [certificats](https://learn.microsoft.com/en-us/azure/app-service/configure-ssl-certificate) · [TLS](https://learn.microsoft.com/en-us/azure/app-service/overview-tls) · [sauvegarde](https://learn.microsoft.com/en-us/azure/app-service/manage-backup) · [VNet integration](https://learn.microsoft.com/en-us/azure/app-service/overview-vnet-integration) · [slots](https://learn.microsoft.com/en-us/azure/app-service/deploy-staging-slots)
