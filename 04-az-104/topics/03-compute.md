# 3. Compute — 20–25 %
> AZ-104 · [Programme](../README.md) · [Suivi](../suivi.md)

> Guide d'étude vérifié le 20/12/2026 : compétences **au 17 avril 2026** (page mise à jour le 30/11/2026, aucun changement pour ce domaine).

## Fiches détaillées par sujet
- [ARM et Bicep](03-compute/01-arm-bicep.md) — lire et modifier un template ou un fichier Bicep, modes Incremental/Complete, what-if, deployment stacks, export du groupe ou de l'historique, decompile
- [Machines virtuelles](03-compute/02-vm.md) — création, encryption at host et retrait d'ADE, resize, move RG/abonnement, Resource Mover, disques, availability sets et zones, VMSS
- [Conteneurs](03-compute/03-conteneurs.md) — ACR (SKU, geo-replication, AcrPull), ACI (container groups, restart policy, limites), Container Apps (scale, révisions, jobs)
- [App Service](03-compute/04-app-service.md) — plans et scaling, domaine personnalisé, certificats et TLS, sauvegarde, réseau, slots et swap

## Ce qu'il faut maîtriser

### 1. ARM et Bicep : lire, modifier, déployer, exporter, convertir

**Structure d'un template ARM (JSON)**

| Section | Rôle |
|---|---|
| `$schema`, `contentVersion` | Version du schéma (la portée de déploiement en dépend : RG, abonnement, MG, tenant) |
| `parameters` | Valeurs fournies au déploiement (`type`, `defaultValue`, `allowedValues`, `minValue`, `securestring`) |
| `variables` | Valeurs calculées réutilisées |
| `resources` | `type`, `apiVersion`, `name`, `location`, `sku`, `properties`, `dependsOn`, `copy` (boucle), `condition` |
| `outputs` | Valeurs renvoyées après déploiement |

Fonctions à reconnaître : `[parameters('x')]`, `[variables('y')]`, `[resourceGroup().location]`, `[resourceId('Microsoft.Network/virtualNetworks', 'vnet1')]`, `[concat(...)]` / `[format(...)]`, `[uniqueString(resourceGroup().id)]`, `[copyIndex()]`, `[if(cond, a, b)]`, `[equals(a, b)]`.

**Bicep complet à savoir lire** (`main.bicep`)
```bicep
targetScope = 'resourceGroup'

@description('Environnement cible')
@allowed([ 'dev', 'prod' ])
param env string = 'dev'
param location string = resourceGroup().location
@minValue(1)
@maxValue(5)
param storageCount int = 2

var prefix = 'st${env}${uniqueString(resourceGroup().id)}'
var skuName = env == 'prod' ? 'Standard_GRS' : 'Standard_LRS'

// Boucle : N comptes de stockage
resource stg 'Microsoft.Storage/storageAccounts@2023-05-01' = [for i in range(0, storageCount): {
  name: take('${prefix}${i}', 24)
  location: location
  sku: { name: skuName }
  kind: 'StorageV2'
  properties: { minimumTlsVersion: 'TLS1_2' }
}]

// Ressource existante : référencée, jamais redéployée
resource vnet 'Microsoft.Network/virtualNetworks@2023-09-01' existing = {
  name: 'vnet-hub'
}

// Condition : le plan n'est créé qu'en prod
resource plan 'Microsoft.Web/serverfarms@2023-12-01' = if (env == 'prod') {
  name: 'plan-${env}'
  location: location
  sku: { name: 'S1' }
}

// Module : autre fichier Bicep, déployé comme un déploiement imbriqué
module web 'modules/webapp.bicep' = {
  name: 'webappDeploy'
  params: {
    location: location
    subnetId: '${vnet.id}/subnets/snet-app'
  }
}

output storageNames array = [for i in range(0, storageCount): stg[i].name]
output vnetId string = vnet.id
```
- Mots-clés : `param`, `var`, `resource`, `module`, `output`, `targetScope`, `existing`, `[for ...]`, `if (...)`. Décorateurs : `@secure()` (secret, jamais de valeur par défaut), `@allowed`, `@minValue/@maxValue`, `@minLength/@maxLength`, `@description`.
- Dépendances **implicites** : référencer `plan.id` ou `vnet.id` suffit, pas de `dependsOn`. En ARM JSON, il faut un `dependsOn` explicite.
- Fichier de paramètres : `main.bicepparam` (`using 'main.bicep'` puis `param env = 'prod'`) ou JSON classique `main.parameters.json`.

**Équivalent ARM JSON (squelette)**
```json
{
  "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
  "contentVersion": "1.0.0.0",
  "parameters": {
    "env": { "type": "string", "defaultValue": "dev", "allowedValues": [ "dev", "prod" ] },
    "location": { "type": "string", "defaultValue": "[resourceGroup().location]" },
    "storageCount": { "type": "int", "defaultValue": 2, "minValue": 1, "maxValue": 5 }
  },
  "variables": {
    "prefix": "[format('st{0}{1}', parameters('env'), uniqueString(resourceGroup().id))]",
    "skuName": "[if(equals(parameters('env'), 'prod'), 'Standard_GRS', 'Standard_LRS')]"
  },
  "resources": [
    {
      "copy": { "name": "stgLoop", "count": "[parameters('storageCount')]" },
      "type": "Microsoft.Storage/storageAccounts",
      "apiVersion": "2023-05-01",
      "name": "[take(format('{0}{1}', variables('prefix'), copyIndex()), 24)]",
      "location": "[parameters('location')]",
      "sku": { "name": "[variables('skuName')]" },
      "kind": "StorageV2"
    },
    {
      "condition": "[equals(parameters('env'), 'prod')]",
      "type": "Microsoft.Web/serverfarms",
      "apiVersion": "2023-12-01",
      "name": "[format('plan-{0}', parameters('env'))]",
      "location": "[parameters('location')]",
      "sku": { "name": "S1" }
    }
  ],
  "outputs": {
    "firstStorageName": {
      "type": "string",
      "value": "[take(format('{0}0', variables('prefix')), 24)]"
    }
  }
}
```

**Exercices « qu'est-ce qu'il faut changer ? »** (le format typique des questions « Modify »)

| Exigence | Dans ARM JSON | Dans Bicep |
|---|---|---|
| Autoriser `Standard_ZRS` | Ajouter la valeur à `allowedValues` | Ajouter la valeur à `@allowed([...])` |
| Déployer dans la région du RG | `"defaultValue": "[resourceGroup().location]"` | `param location string = resourceGroup().location` |
| Créer 3 comptes au lieu d'un | Bloc `copy` avec `count: 3` + `copyIndex()` dans le nom | `[for i in range(0, 3): {...}]` |
| Ne créer le plan qu'en prod | `"condition": "[equals(parameters('env'),'prod')]"` | `= if (env == 'prod') {...}` |
| La web app échoue car le plan n'existe pas encore | Ajouter `"dependsOn": [ "[resourceId('Microsoft.Web/serverfarms', 'plan-prod')]" ]` | Utiliser `serverFarmId: plan.id` (dépendance implicite) |
| Mot de passe admin non visible dans l'historique | `"type": "securestring"` | `@secure() param adminPassword string` |
| Réutiliser un VNet existant sans le recréer | Construire l'ID avec `resourceId(...)` | `resource vnet '...' existing = { name: 'vnet-hub' }` |
| Récupérer l'ID après déploiement | Section `outputs` | `output saId string = sa.id` |

**Déployer**
```bash
az deployment group create -g rg-app --template-file main.bicep --parameters env=prod storageCount=3
az deployment group create -g rg-app --template-file azuredeploy.json --parameters @azuredeploy.parameters.json
az deployment group what-if -g rg-app --template-file main.bicep        # aperçu : create / modify / delete
az deployment group create -g rg-app --template-file main.bicep --mode Complete
az deployment sub create --location francecentral --template-file sub.bicep   # portée abonnement (ex. créer des RG)
```
```powershell
New-AzResourceGroupDeployment -ResourceGroupName rg-app -TemplateFile main.bicep -TemplateParameterFile main.parameters.json -Mode Incremental
```

- **Portées** : `az deployment group|sub|mg|tenant create` ↔ `targetScope = 'resourceGroup'` (défaut) `| 'subscription' | 'managementGroup' | 'tenant'`. Les portées sub/mg/tenant exigent `--location` (où stocker les métadonnées du déploiement).

**Modes de déploiement**
- **Incremental (défaut)** : ajoute/met à jour ce qui est dans le template, **laisse** les ressources du RG absentes du template.
- **Complete** : **supprime** du RG les ressources absentes du template (y compris celles dont la `condition` est fausse). Non supporté à la portée **abonnement**, ni pour les templates liés/imbriqués, ni dans le portail. Si le RG est verrouillé, rien n'est supprimé.
- Microsoft déconseille désormais Complete (« gradually deprecated ») et recommande les **deployment stacks** pour gérer les suppressions. À l'examen, la question Incremental vs Complete reste classique.
- ⚠️ L'incrémental l'est **par ressource, pas par propriété** : redéployer une ressource applique sa définition complète. Une propriété ou un tag ajouté à la main hors template est **réinitialisé** ou supprimé. Lancez `what-if` avant.

**Exporter et convertir**

| Source | Commande / portail | Résultat |
|---|---|---|
| RG ou ressources (état actuel) | Portail *Export template* (JSON **ou Bicep**) ; `az group export --name rg-app [--resource-ids ...]` | Instantané autogénéré, inclut les changements manuels, beaucoup de valeurs codées en dur ; max **200 ressources** par RG |
| Historique de déploiement | RG → *Deployments* → template ; `az deployment group export -g rg-app --name <deploiement>` | Copie **exacte** du template déployé (JSON uniquement), paramètres inclus, sans les changements manuels |
| ARM → Bicep | `az bicep decompile --file main.json` (crée `main.bicep`, `--force` pour écraser) | Conversion « best effort », à relire (warnings) |
| Bicep → ARM | `az bicep build --file main.bicep` | `main.json` |

### 2. Machines virtuelles

**Créer une VM** (à savoir lire)
```bash
az vm create -g rg -n vm1 --image Ubuntu2204 --size Standard_D2s_v5 \
  --zone 1 --admin-username azureuser --generate-ssh-keys \
  --storage-sku Premium_LRS --data-disk-sizes-gb 128 --encryption-at-host true
```
Choix faits **à la création** (difficiles ou impossibles à changer ensuite) : zone ou availability set, image/génération, VNet de la NIC principale, région, **Spot** (pas de conversion Spot ↔ standard).

**Options de l'assistant de création à connaître**

| Option (onglet) | Défaut / règle | Piège |
|---|---|---|
| *Security type* (Basics) | **Trusted launch** (Secure Boot + vTPM) par défaut pour les VM **Gen2** créées par le portail, la CLI ou PowerShell | Activable ensuite sur une VM Gen2 existante ; impossible ensuite de redimensionner vers une famille non supportée (ex. M-series) sans repasser en `Standard` (hors portail) |
| *Azure Spot discount* (Basics) | Éviction avec **30 s** de préavis, **aucun SLA** ; *eviction policy* **Deallocate** (défaut : disques et quota toujours facturés/comptés) ou **Delete** ; *max price* `-1` = jamais évincée pour le prix | Pas de série **B** ; changer le max price exige de désallouer ; batch, dev/test uniquement |
| *Boot diagnostics* (Management) | **Activé par défaut** avec un **compte de stockage managé** (non facturé) | Compte custom : même région et abonnement, **pas de Premium ni ZRS** ; nécessaire pour la **Serial Console** |
| *Extensions* (Advanced) | **Custom Script Extension** : télécharge et lance un script (Storage, GitHub…) après déploiement | Exécution **une seule fois**, **90 min** max, compte `LocalSystem` ; une seule instance par VM : pour relancer, modifier la config (`timestamp`) |

```bash
az vm create -g rg -n vm-spot --image Ubuntu2204 --priority Spot --eviction-policy Deallocate --max-price -1
az vm extension set -g rg --vm-name vm1 --name CustomScript --publisher Microsoft.Azure.Extensions \
  --settings '{"fileUris":["https://.../init.sh"],"commandToExecute":"./init.sh"}'
```

**Chiffrement des disques**

| Option | Ce qui est chiffré | À retenir |
|---|---|---|
| SSE (server-side, toujours actif) | Disques managés OS/données au repos | Clés plateforme par défaut ; **CMK** via un *disk encryption set* (DES) + Key Vault (purge protection obligatoire). Ne chiffre **pas** disque temporaire ni caches |
| **Encryption at host** | + **disque temporaire**, **caches** et flux VM → stockage | Enregistrer la feature `Microsoft.Compute/EncryptionAtHost` ; VM existante : **désallouer** puis réallouer ; **impossible sur une VM qui a eu ADE** ; disque temporaire chiffré avec clés plateforme uniquement ; taille de VM compatible requise |
| Azure Disk Encryption (ADE) | BitLocker (Windows) / DM-Crypt (Linux) dans l'OS, clés dans Key Vault | **Retrait le 15 septembre 2028** : après cette date, les disques ADE ne se déverrouillent plus au redémarrage. Migrer vers encryption at host |

```bash
az feature register --namespace Microsoft.Compute --name EncryptionAtHost
az feature show --namespace Microsoft.Compute --name EncryptionAtHost   # attendre "Registered"
az vm deallocate -g rg -n vm1
az vm update -g rg -n vm1 --set securityProfile.encryptionAtHost=true
az vm start -g rg -n vm1
```

**Déplacer une VM**

| Vers | Outil | À retenir |
|---|---|---|
| Autre RG / abonnement | *Move* (portail) ou `az resource move --destination-group ... --ids ...` | Déplacer **avec** NIC, disques, IP publique, NSG ; **même tenant** ; l'ID de ressource change ; RG source et cible bloqués en écriture pendant le move ; la région ne change pas |
| Autre région | **Azure Resource Mover** (ou Azure Site Recovery) | Recrée les ressources dans la région cible avec leurs dépendances ; test puis commit ; nettoyage de la source |
| Autre tenant | Impossible avec Move | Transférer l'abonnement ou redéployer |

**Tailles et redimensionnement**
- `Standard_D4s_v5` : famille **D** (usage général), **4** vCPU, **s** = Premium SSD supporté, génération **v5**. Familles : B (burstable), D (général), E (mémoire), F (calcul), L (stockage), N (GPU), M (très grosse mémoire), H (HPC).
- La taille fixe le **nombre max de NIC et de disques de données**, les IOPS/débit max, la présence d'un disque temporaire.
- Redimensionner une VM **en marche la redémarre**. Si la taille n'est pas disponible sur le cluster actuel, il faut **désallouer** (et pour un availability set, parfois désallouer **toutes** les VM du set). La désallocation libère une IP **publique** dynamique (Basic, retiré) mais **pas** l'IP **privée** dynamique de la NIC, qui n'est libérée qu'à la suppression de la NIC ou à son changement de sous-réseau.
- Windows : pas de resize direct entre taille **avec** et **sans** disque temporaire ; pas de resize SCSI → NVMe.
```bash
az vm list-vm-resize-options -g rg -n vm1 -o table   # tailles possibles sur le cluster actuel
az vm resize -g rg -n vm1 --size Standard_D4s_v5
az vm deallocate -g rg -n vm1                        # si la taille voulue n'est pas listée
```

**Disques managés**

| Type | IOPS max / disque | Débit max | Taille max | Disque OS ? | Usage |
|---|---|---|---|---|---|
| **Ultra Disk** | 400 000 | 10 000 Mo/s | 64 Tio | **Non** | SAP HANA, bases très transactionnelles ; pas d'availability set, pas de cache |
| **Premium SSD v2** | 80 000 | 2 000 Mo/s | 64 Tio | **Non** | Production sensible à la latence, meilleur prix/perf ; IOPS/débit réglables sans arrêt ; pas de cache ; VM zonale en général |
| Premium SSD | 20 000 | 900 Mo/s | 32 Tio | Oui | Production, tailles fixes P1–P80 |
| Standard SSD | 6 000 | 750 Mo/s | 32 Tio | Oui | Web, dev/test, apps peu chargées |
| Standard HDD | 2 000 (3 000 avec performance plus) | 500 Mo/s | 32 Tio | Oui, **retiré comme disque OS le 8 sept. 2028** | Sauvegarde, non critique |

- **Choisir par besoin** : < 6 000 IOPS → Standard SSD ; ≤ 20 000 IOPS et taille fixe → Premium SSD ; jusqu'à 80 000 IOPS, sub-ms, réglable → **Premium SSD v2** ; > 80 000 IOPS ou 10 Go/s → **Ultra**.
- Types de disques : OS, données, **temporaire** (perdu à la désallocation/redéploiement : jamais de données).
- Opérations : attacher/détacher à chaud (données) ; **agrandir oui, réduire non** ; snapshots (complets ou **incrémentaux**, facturés à l'usage) ; changer de type (ex. Standard → Premium) VM désallouée. Un disque de données attaché doit ensuite être **initialisé et formaté dans l'OS**. Commandes : `az vm disk attach --new`, `az disk update --size-gb`, `az snapshot create --incremental true`, `az vm disk detach` (voir lab, étape 4).
- **Host caching** (Standard HDD, Standard SSD, Premium SSD ; pas sur Ultra ni Premium SSD v2, pas sur les disques ≥ 4 Tio) :

| Réglage | Défaut | Usage |
|---|---|---|
| **ReadWrite** | **Disque OS** | Seulement si l'app gère l'écriture du cache sur disque (risque de perte sinon) |
| **ReadOnly** | **Disque de données** | Lectures intensives (fichiers de données SQL) : latence plus basse, lectures du cache non comptées dans les IOPS du disque |
| **None** | — | Écriture intensive (journaux SQL) ; **disques de données uniquement** (sur l'OS, forcé en ReadOnly) |

- Changer le cache **détache puis rattache** le disque ; sur le disque OS, la VM **redémarre**.
- **Shared disks** (`maxShares` > 1) : un disque managé attaché à **plusieurs VM** à la fois, pour un cluster (WSFC, Pacemaker) ; **Ultra, Premium SSD v2, Premium SSD, Standard SSD** seulement (pas HDD) ; Premium/Standard SSD : disques de **données** seulement, `maxShares` 3 à 10 selon la taille ; Ultra/v2 : jusqu'à 15. **Pas de host caching**. `maxShares` ne se modifie que **disque détaché de toutes les VM**. Ce n'est pas un partage de fichiers SMB/NFS (→ Azure Files).

**Haute disponibilité : availability set vs zones vs VMSS**

| | Availability set | Availability zones | VMSS Flexible |
|---|---|---|---|
| Protège contre | Panne de rack / maintenance d'hôte dans **un** datacenter | Perte d'un **datacenter** (zone) entier | Selon répartition : FD ou zones |
| Mécanisme | **3 fault domains** max (2 ou 3 selon région) + **20 update domains** max (5 par défaut) ; non modifiable après création | VM placées dans les zones 1, 2, 3 | Répartition automatique sur FD ou zones, **pas d'UD** (maintenance FD par FD) |
| SLA (2+ VM) | **99,95 %** | **99,99 %** | 99,95 % (FD) / 99,99 % (zones) |
| Latence entre VM | Plus faible | Un peu plus élevée | Selon répartition |
| VM existante | **Non** : choix à la création, sinon recréer | Choix à la création (déplacement régional → zonal possible : Availability + scaling > Edit, rôle Owner, copie de la VM) | **Oui**, on peut attacher une VM existante |
| Autoscale | Non | Non (VM seules) | **Oui** |

- Une VM est **soit** dans un availability set, **soit** dans une zone. Microsoft recommande aujourd'hui **VMSS Flexible**.
- VM seule avec Premium SSD/Ultra sur tous les disques : SLA 99,9 % (chiffre de la page SLA Azure, hors Learn : à vérifier).

**Virtual Machine Scale Sets**

| | Uniform | **Flexible** (recommandé, défaut CLI/PowerShell depuis nov. 2023) |
|---|---|---|
| VM | Instances spécifiques VMSS, modèle unique | VM Azure **standard** (API VM, tags, RBAC, Backup, ASR) |
| Tailles / OS | Identiques | Mélange tailles, OS, Spot + à la demande |
| Instances max | 1 000 (100 avec garantie FD) | 1 000 |
| Ajouter une VM existante | Non | Oui |
| Mode d'orchestration | Choisi à la création, **non modifiable** | Idem |

- **Autoscale** (Azure Monitor) : profil min / max / défaut ; règles métrique (ex. CPU > 70 % moyenne 5 min → +N), et/ou planning ; cooldown (5 min par défaut). Prévoir **une règle de scale-in** symétrique.
- *Upgrade policy* : **Automatic**, **Manual**, **Rolling**. *Scale-in policy* : Default, NewestVM, OldestVM. Protection d'instance possible.
```bash
az vmss create -g rg -n vmss1 --image Ubuntu2204 --orchestration-mode Flexible --instance-count 2 --zones 1 2 3
az monitor autoscale create -g rg --resource vmss1 --resource-type Microsoft.Compute/virtualMachineScaleSets \
  --name as-vmss1 --min-count 2 --max-count 10 --count 2
az monitor autoscale rule create -g rg --autoscale-name as-vmss1 --condition "Percentage CPU > 70 avg 5m" --scale out 2
az monitor autoscale rule create -g rg --autoscale-name as-vmss1 --condition "Percentage CPU < 30 avg 5m" --scale in 1
az vmss scale -g rg -n vmss1 --new-capacity 4        # scale manuel
```

### 3. Conteneurs

**Quel service ?**

| Besoin | Service |
|---|---|
| Lancer vite un conteneur ou un job batch, sans orchestrateur, facturé à la seconde | **Azure Container Instances (ACI)** |
| Microservices/API serverless, autoscale HTTP/événements, **scale to zero**, révisions, répartition de trafic | **Azure Container Apps (ACA)** |
| Contrôle total de Kubernetes (API K8s, nœuds, opérateurs) | **AKS** |
| Application web (code ou conteneur), slots, domaine/TLS intégrés, pas de scale to zero | **App Service** (Web App for Containers) |
| Stocker et builder des images | **Azure Container Registry (ACR)** |

**ACR**

| | Basic | Standard | Premium |
|---|---|---|---|
| Stockage inclus | 10 Gio | 100 Gio | 500 Gio |
| Webhooks | 2 | 10 | 500 |
| Geo-replication, private endpoints, règles IP, CMK, content trust, connected registry, dedicated data endpoints | — | — | **Oui** |
| Anonymous pull, artifact cache | — | Oui | Oui |
| Zone redundancy | Oui (par défaut, toutes SKU) | Oui | Oui |

- Changer de SKU : **sans interruption** (supprimer d'abord les géo-réplicas avant de descendre de Premium).
- Login server `<nom>.azurecr.io`. Authentification : `az acr login` (identité Entra, jeton 3 h), service principal, **managed identity** avec rôle **AcrPull** (ou `Container Registry Repository Reader` sur un registre en mode ABAC), **admin user** (désactivé par défaut, un seul compte, 2 mots de passe, push+pull : tests uniquement ; requis pour certains déploiements portail vers ACI/ACA).
- **ACR Tasks** : `az acr build` (quick task, build dans le cloud sans Docker local) ; `az acr task create` avec déclencheurs commit, mise à jour d'image de base, planning.
```bash
az acr create -g rg -n monacr --sku Premium
az acr build --registry monacr --image app:v1 .
az acr replication create --registry monacr --location westeurope   # Premium uniquement
az acr update -n monacr --admin-enabled true
```

**ACI**
- *Container group* = conteneurs sur le **même hôte**, partagent cycle de vie, IP/ports, DNS label, volumes (comme un pod). **Multi-conteneurs = Linux uniquement**. Déploiement multi-conteneurs par **YAML** ou ARM/Bicep.
- Ressources = somme des *requests* des conteneurs ; minimum 1 vCPU / 1 Go pour le groupe. **Pas d'autoscale** : taille fixe, pour scaler on crée d'autres groupes.
- **Restart policy** : `Always` (**défaut**), `OnFailure` (redémarre seulement si code de sortie ≠ 0), `Never`. Fin de tâche → état **Terminated**.
- Volumes : Azure Files, secret, emptyDir, git repo. Déploiement dans un VNet possible.
```bash
az container create -g rg -n job1 --image monacr.azurecr.io/job:v1 --os-type Linux \
  --cpu 1 --memory 1.5 --restart-policy OnFailure --acr-identity <id-identite> --assign-identity <id-identite>
az container logs -g rg -n job1
```

**Container Apps**
- **Environment** : frontière commune (VNet, Log Analytics) ; type *workload profiles* (défaut : Consumption + Dedicated) ou *consumption only* (legacy).
- **Révisions** : instantané immuable ; mode *single* ou *multiple* (répartition du trafic en %). Modifier l'image ou les **règles de scale** crée une **nouvelle révision**.
- **Scale** : min **0** / max **10** par défaut (jusqu'à **1 000**). Règles **HTTP** (requêtes concurrentes, défaut 10), **TCP**, **custom** KEDA (Service Bus, Event Hubs, Kafka, Redis, queue, CPU, mémoire). Polling 30 s, cooldown 300 s avant de retomber à 0. CPU/mémoire ne permettent pas de descendre à 0 (à vérifier). Sans ingress et sans règle, une app à min 0 ne redémarre jamais : mettre min ≥ 1 ou une règle.
- Ressources par conteneur (vCPU/mémoire) ; **pas de scaling vertical**.
```bash
az containerapp up -n api -g rg --environment env1 --image mcr.microsoft.com/k8se/quickstart:latest --ingress external --target-port 80
az containerapp update -n api -g rg --min-replicas 0 --max-replicas 5 \
  --scale-rule-name http --scale-rule-type http --scale-rule-http-concurrency 100
az containerapp revision list -n api -g rg -o table
```

### 4. App Service

**Niveaux du plan (le plan = les VM qui hébergent les apps)**

| Niveau | Instances max | Slots (hors prod) | Scale out | Domaine perso / TLS | VNet integration | Private endpoint | Backup |
|---|---|---|---|---|---|---|---|
| Free F1 | 1 partagée | — | Non | **Aucun domaine** | Non | Non | Non |
| Shared D1 | 1 partagée | — | Non | Domaine oui, **pas de TLS** | Non | Non | Non |
| Basic B1–B3 | 3 | — | **Manuel** | Oui, SNI ; cert managé | **Oui** | Oui | Oui (prod seulement) |
| **Standard** S1–S3 | 10 | **5** | Manuel + **autoscale** | + 1 IP SSL inclus | Oui | Oui | Oui |
| Premium v2/v3/v4 | 30 (v1 : 20) | 20 | + **automatic scaling** | Oui | Oui | Oui | Oui (custom toutes les heures) |
| Isolated v2 (ASE v3) | 100 | 20 | Autoscale | Oui (pas de cert managé gratuit en ASE) | Intégré au VNet | — (déjà dans le VNet) | Oui |

**Choisir le niveau par exigence (moins cher qui répond)**

| Exigence | Niveau minimal |
|---|---|
| Domaine personnalisé sans HTTPS | Shared D1 |
| Domaine + TLS, certificat managé gratuit, VNet integration, private endpoint, backup | **Basic** |
| Slots de déploiement, autoscale par règles/planning | **Standard** |
| Plus de 5 slots, plus de 10 instances, automatic scaling HTTP | **Premium v2/v3/v4** |
| Isolation réseau complète, plus de 30 instances | **Isolated v2** |

- **Scale up** = changer de niveau/taille (plus de CPU/RAM, plus de fonctions) ; **scale out** = plus d'instances. Les deux s'appliquent à **toutes les apps du plan**.
- Scale out : **manuel** (Basic+), **autoscale** par règles/planning via Azure Monitor (Standard+), **automatic scaling** piloté par le trafic HTTP (Premium v2–v4, `az appservice plan update --elastic-scale true --max-elastic-worker-count 10`). Un seul mode actif par plan.
- Descendre de niveau : impossible si l'app utilise plus de slots que le niveau cible.

**Créer une app** : `az appservice plan create --sku S1 --is-linux` puis `az webapp create -p <plan> --runtime "NODE:22-lts"` (runtimes : `az webapp list-runtimes --os linux`). Une app appartient toujours à **un** plan, dans la région du plan.

**Domaine personnalisé** (plan payant, pas Free)

| Cas | Enregistrement de mappage | Vérification |
|---|---|---|
| Sous-domaine `www.contoso.com` | **CNAME** `www` → `monapp.azurewebsites.net` (recommandé) ou A vers l'IP | **TXT** `asuid.www` = ID de vérification |
| Apex `contoso.com` | **A** `@` → IP entrante de l'app (pas de CNAME à l'apex) | **TXT** `asuid` |
| Wildcard `*.contoso.com` | CNAME `*` | TXT `asuid` |

- Le TXT `asuid` est « fortement recommandé » (protège contre le subdomain takeover) ; le portail le demande systématiquement.
```bash
az webapp config hostname add --webapp-name monapp -g rg --hostname www.contoso.com
```

**Certificats et TLS**

| Option | À retenir |
|---|---|
| **App Service managed certificate** (gratuit) | Basic+ ; renouvelé automatiquement ; **pas de wildcard**, **non exportable**, pas en ASE, pas de DNS privé ; apex : enregistrement A + app joignable depuis Internet (pas d'IP restrictions) ; sous-domaine : CNAME **direct** vers `azurewebsites.net` |
| App Service certificate (payant) | Acheté dans Azure, stocké dans Key Vault, exportable, wildcard possible |
| Import depuis **Key Vault** | Donner à App Service (`Microsoft.Azure.WebSites`) le rôle *Key Vault Certificate User* ; synchro auto sous 24 h |
| Upload PFX | Protégé par mot de passe, chaîne complète, EKU server auth ; pas de renouvellement auto |
- Binding : **SNI SSL** (multiple, gratuit) ou **IP SSL** (un seul, Standard+).
- **HTTPS Only**, **version TLS minimale** (défaut **1.2**, 1.3 supporté), *minimum TLS cipher suite* (Basic+), TLS de bout en bout front-end → worker (Basic+).
```bash
az webapp update -g rg -n monapp --https-only true
az webapp config set -g rg -n monapp --min-tls-version 1.2
az webapp config ssl bind -g rg -n monapp --certificate-thumbprint <thumbprint> --ssl-type SNI
```

**Sauvegarde** (Basic+ ; Basic : slot production seulement)

| | Automatique | Custom |
|---|---|---|
| Configuration | Aucune, impossible à arrêter | Compte de stockage (accès SAS) + conteneur |
| Fréquence | Toutes les heures | Manuelle ou planifiée : 2 h min (Basic/Standard, 12/jour), **1 h** (Premium/Isolated, 50/jour) |
| Rétention | 30 jours (non configurable) | 0–30 jours ou illimitée |
| Taille max | 30 Go | **10 Go** (dont 4 Go de base liée) |
| Base de données liée | Non | Oui, mais option retirée des nouvelles configs (2025–2026), fin le **31/03/2028** |
| Contenu | Fichiers de l'app + configuration (pas domaines, TLS, identités, réseau, scale) | Idem + base liée ; sauvegarde partielle (`_backup.filter`) ; via VNet possible |
- La restauration **arrête** l'app/slot cible et écrase ses fichiers : restaurer vers un **slot** puis swap.

**Réseau**

| Sens | Fonction | À retenir |
|---|---|---|
| **Entrant** | *Access restrictions* | Règles allow/deny par priorité : IP/CIDR, service tag, sous-réseau (service endpoint), en-têtes ; règles séparées pour le site SCM |
| **Entrant privé** | **Private endpoint** | IP privée dans un VNet (Basic+) ; les access restrictions ne s'appliquent pas au trafic via PE |
| **Sortant** | **VNet integration** | Basic+ ; sous-réseau **dédié délégué** à `Microsoft.Web/serverFarms` (/28 min, /26 recommandé) ; **même région** ; 2 intégrations max par plan, 1 par app ; NSG/UDR/NAT gateway sur le sous-réseau ; option *Route All* |
- VNet integration ne donne **aucun** accès entrant privé. Pour joindre l'app en privé : private endpoint.

**Slots de déploiement** (Standard+)
- Chaque slot est une app live : `monapp-staging.azurewebsites.net`. Nouveau slot : vide (on peut cloner la configuration, pas le contenu).
- **Swap** : applique les settings de la cible à la source, redémarre et **préchauffe** la source, puis échange le routage → zéro coupure. Rollback = re-swap. Toujours mettre **production en cible**.
- **Swap with preview** (`--action preview` puis `swap` ou `reset`) : pause après la phase 1 pour valider. **Auto swap** : swap automatique après chaque déploiement sur le slot (pas sur Linux ni Web App for Containers). **Traffic %** : routage d'une part du trafic de prod vers un slot.

| Échangés (suivent le code) | Non échangés (restent attachés au slot) |
|---|---|
| Version du langage, 32/64 bits, WebSockets | **Domaines personnalisés**, certificats non publics et bindings TLS |
| **App settings et connection strings** (sauf cochés *Deployment slot setting*) | **Scale**, **managed identities**, **VNet integration** |
| Stockage monté (sauf si sticky) | HTTPS Only, version TLS, certificats client* |
| Handler mappings, path mappings, certificats publics | IP restrictions*, Always On*, CORS*, logs de diagnostic* |
| Contenu WebJobs, hybrid connections, service endpoints | Endpoints de publication, planificateurs WebJobs, settings `*_EXTENSION_VERSION` |

\* rendables échangeables avec `WEBSITE_OVERRIDE_PRESERVE_DEFAULT_STICKY_SLOT_SETTINGS=0`.
```bash
az webapp deployment slot create -g rg -n monapp --slot staging --configuration-source monapp
az webapp config appsettings set -g rg -n monapp --slot staging --slot-settings ENV_NAME=staging
az webapp deployment slot swap -g rg -n monapp --slot staging --target-slot production
az webapp deployment slot swap -g rg -n monapp --slot staging --target-slot production --action preview
az webapp deployment slot auto-swap -g rg -n monapp --slot staging
az webapp traffic-routing set -g rg -n monapp --distribution staging=10
```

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
      Param var resource output
      Incremental par défaut
      Complete supprime le reste
      Export RG ou historique
      Decompile vers Bicep
    VM
      Encryption at host
        ADE retraite 2028
      Resize redémarre
      Move RG ou abonnement
      Resource Mover inter-région
      Disques
        Premium SSD v2
        Ultra pas en OS
      Disponibilité
        Set 99.95
        Zones 99.99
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
- **« FU-3-20-5 »** → availability set : **F**ault domains 3, **U**pdate domains 20 max, 5 par défaut.
- **« Set = rack, Zone = bâtiment »** → 99,95 % contre 99,99 %.
- **« Up = plus gros, Out = plus nombreux »** → scale up change le niveau, scale out ajoute des instances.
- **« B = Base réseau, S = Slots et Scale, P = Plus »** → Basic : TLS, VNet integration, backup ; Standard : slots (5) + autoscale ; Premium : 20 slots, 30 instances, automatic scaling.
- **« 3-10-30-100 »** → instances max Basic, Standard, Premium v2+, Isolated.
- **« Ce qui colle au slot ne voyage pas »** → domaine, TLS, scale, identité, VNet integration restent ; code et settings non cochés partent.
- **« CNAME pour www, A pour l'apex, TXT asuid pour prouver »**.
- **« Decompile vers Bicep, build vers JSON »**.
- **« Complete = coupe-tout »** → supprime ce qui n'est pas dans le template ; jamais à la portée abonnement.
- **« Incrémental par ressource, pas par propriété »** → un tag ajouté à la main disparaît au redéploiement.
- **« ACI = docker run, ACA = KEDA »** → ponctuel sans autoscale contre microservices qui scalent à zéro.
- **« Premium pour sortir de la région »** → geo-replication et private link ACR = Premium.
- **« ADE 2028, EAH maintenant »** → migrer vers encryption at host avant le 15/09/2028.
- **« v2 et Ultra : data only »** → jamais en disque OS.
- **« OS en ReadWrite, data en ReadOnly, logs en None »** → cache des disques.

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
- Choisir `Never` pour un batch qui doit être relancé en cas d'erreur : c'est **`OnFailure`**. Et `Always` est la valeur **par défaut**.
- Utiliser le compte **admin** ACR en production : préférer une managed identity avec **AcrPull**.
- Choisir **Standard** ACR pour la geo-replication ou un private endpoint : il faut **Premium**.
- Lancer un déploiement en mode **Complete** sur un RG partagé : les ressources absentes du template sont supprimées.
- Croire qu'un swap emporte le **domaine** ou le **certificat** du slot : non, ils restent. Et un app setting **non coché** *Deployment slot setting* part avec le code.
- Restaurer un backup directement sur la prod : la restauration **arrête** l'app ; passer par un slot.
- Mapper un **apex** avec un CNAME : non, enregistrement **A** + TXT `asuid`.
- Exporter depuis l'**historique de déploiement** pour capturer des changements manuels : non, c'est l'export du **RG** (état actuel).
- Convertir une VM existante en **Spot** (ou l'inverse) : impossible, Spot se choisit à la création. Spot = aucun SLA, éviction avec 30 s de préavis.
- Mettre un disque de **journaux** (écriture intensive) en cache ReadOnly ou ReadWrite : la recommandation est **None** ; ReadOnly pour les fichiers de données.
- Vouloir partager un **Standard HDD** entre deux VM d'un cluster, ou changer `maxShares` disque attaché : shared disks = SSD/Ultra uniquement, disque détaché pour modifier.
- Relancer une **Custom Script Extension** avec exactement la même configuration : rien ne se passe ; changer un paramètre (`timestamp`).

## Lab guidé

**Durée** : 90–120 min · **Outil** : Azure Cloud Shell (Bash) · **Coût estimé** : < 1,50 € si tout est supprimé dans la foulée (prix indicatifs, à vérifier sur la calculatrice Azure) : VM B1s/B2s ~30 min ≈ 0,03 € · disques + snapshot < 0,05 € · VMSS 1–2 × B1s ~15 min ≈ 0,02 € · ACR Basic ≈ 0,05 € · ACI ~10 min ≈ 0,01 € · Container Apps Consumption ≈ 0 € (offre gratuite mensuelle) · plan S1 ~45 min ≈ 0,10 €.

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
Résultat attendu : en production après swap, `GREETING=v2` (échangé) et `ENV_NAME=production` (**sticky**, resté). Essayez `az appservice plan update -g $RG -n plan-lab --sku B1` : doit être **refusé** tant que le slot existe (Basic = pas de slots ; comportement exact du message à vérifier).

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
- Conteneurs : [SKU ACR](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-skus) · [authentification ACR](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-authentication) · [rôles ACR](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-rbac-built-in-roles-overview) · [ACI container groups](https://learn.microsoft.com/en-us/azure/container-instances/container-instances-container-groups) · [ACI restart policy](https://learn.microsoft.com/en-us/azure/container-instances/container-instances-restart-policy) · [Container Apps scaling](https://learn.microsoft.com/en-us/azure/container-apps/scale-app) · [Container Apps environments](https://learn.microsoft.com/en-us/azure/container-apps/environment)
- App Service : [plans](https://learn.microsoft.com/en-us/azure/app-service/overview-hosting-plans) · [limites](https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits#azure-app-service-limits) · [scale up](https://learn.microsoft.com/en-us/azure/app-service/manage-scale-up) · [automatic scaling](https://learn.microsoft.com/en-us/azure/app-service/manage-automatic-scaling) · [domaine personnalisé](https://learn.microsoft.com/en-us/azure/app-service/app-service-web-tutorial-custom-domain) · [certificats](https://learn.microsoft.com/en-us/azure/app-service/configure-ssl-certificate) · [TLS](https://learn.microsoft.com/en-us/azure/app-service/overview-tls) · [sauvegarde](https://learn.microsoft.com/en-us/azure/app-service/manage-backup) · [VNet integration](https://learn.microsoft.com/en-us/azure/app-service/overview-vnet-integration) · [slots](https://learn.microsoft.com/en-us/azure/app-service/deploy-staging-slots)
