# Conteneurs — AZ-104
> Fiche détaillée du sujet « Conteneurs » de la mind map de [03 — Compute](../03-compute.md). Domaine officiel : **Deploy and manage Azure compute resources (20–25 %)** — sous-partie *Provision and manage containers in the Azure portal* (créer et gérer Azure Container Registry, provisionner un conteneur avec Azure Container Instances et avec Azure Container Apps, gérer le dimensionnement et la mise à l'échelle des conteneurs, dont ACI et ACA).

## L'essentiel en 5 lignes
- Plus le service est géré, moins on règle : **ACR** stocke les images, **ACI** lance un conteneur tel quel, **Container Apps** scale seul, jusqu'à zéro.
- ACR **Basic / Standard / Premium** ; geo-replication, private endpoints, règles IP et CMK sont **Premium** ; changer de SKU ne coupe rien.
- Tirer une image sans secret : **identité managée** + **AcrPull** (Repository Reader en mode ABAC) ; l'**admin user**, désactivé par défaut, sert aux tests.
- **ACI** : container group à taille fixe, **sans autoscale** ; restart policy `Always` (défaut), `OnFailure`, `Never` ; tâche finie = **Terminated**.
- **Container Apps** : règles HTTP, TCP ou KEDA, min **0** / max **10** par défaut ; changer l'image ou une règle de scale crée une **révision**.

## Azure Container Registry (ACR)

### Créer un registre
- Nom global unique, 5 à 50 caractères alphanumériques ; login server `<nom>.azurecr.io`.
- Portail : *Create a resource* > *Container Registry* > SKU, région, zone redundancy (activée par défaut), puis onglets *Networking* (Premium) et *Encryption* (CMK, Premium).

```bash
az acr create -g rg-cont -n acrcontoso01 --sku Standard
az acr login -n acrcontoso01
docker tag app:v1 acrcontoso01.azurecr.io/app:v1
docker push acrcontoso01.azurecr.io/app:v1
az acr repository list -n acrcontoso01 -o table
az acr show-usage -n acrcontoso01 -o table
```

```powershell
New-AzContainerRegistry -ResourceGroupName rg-cont -Name acrcontoso01 -Sku Standard -Location francecentral
Connect-AzContainerRegistry -Name acrcontoso01
```

### Comparer les SKU

| Fonctionnalité | Basic | Standard | Premium |
|---|---|---|---|
| Stockage inclus | 10 Gio | 100 Gio | 500 Gio |
| Stockage max | 40 Tio | 40 Tio | 100 Tio |
| Webhooks | 2 | 10 | 500 |
| Zone redundancy | oui (par défaut) | oui (par défaut) | oui (par défaut) |
| Anonymous pull, artifact cache | — | oui | oui |
| **Geo-replication** | — | — | **oui** |
| **Private endpoints** (200 max) | — | — | **oui** |
| Règles d'IP publiques (200 max) | — | — | oui |
| Clés gérées par le client (CMK) | — | — | oui |
| Content trust, connected registry, dedicated data endpoints, artifact streaming | — | — | oui |
| Rétention des manifestes non tagués, export policy, dedicated agent pools | — | — | oui |
| Jetons non Entra (tokens/scope maps) | 100 | 500 | 50 000 |

- Changer de SKU : `az acr update -n acrcontoso01 --sku Premium`, **sans interruption** ; pour redescendre depuis Premium, supprimer d'abord géo-réplicas et connected registries.
- Débit de lecture plus élevé en Premium (limites de requêtes données plus hautes).

### Geo-replication (Premium)
- Un seul registre, un seul login server, **réplicas dans plusieurs régions** : pull depuis la région la plus proche, push une fois.
- Webhooks et notifications par réplica ; coût d'un registre Premium par région répliquée.
- Lien réseau privé : [Accès privé](../04-reseau/05-acces-prive.md).

```bash
az acr update -n acrcontoso01 --sku Premium
az acr replication create -r acrcontoso01 --location westeurope
az acr replication list -r acrcontoso01 -o table
```

### Authentification et rôles : AcrPull via identité managée

| Méthode | Usage | À retenir |
|---|---|---|
| `az acr login` (identité Entra) | développeur, script | jeton de **3 heures** ; `--expose-token` sans démon Docker |
| **Identité managée** | ACI, ACA, App Service, AKS, VM | rôle **AcrPull** (pull) ou **AcrPush** (push + pull) |
| Service principal | CI/CD, outils sans identité managée | mot de passe valable 1 an par défaut |
| **Admin user** | tests, déploiements portail | **désactivé par défaut**, un seul compte, 2 mots de passe, droits push + pull |
| Jetons et scope maps | accès limité à des dépôts, sans Entra | non Entra |

Rôles intégrés selon le mode d'attribution du registre :

| Besoin | Mode « RBAC Registry Permissions » | Mode « RBAC Registry + ABAC Repository Permissions » |
|---|---|---|
| Tirer des images | **AcrPull** | **Container Registry Repository Reader** (limitable à des dépôts) |
| Pousser et tirer | **AcrPush** | Container Registry Repository Writer |
| Supprimer des images | AcrDelete | Container Registry Repository Contributor |
| Gérer le registre, `az acr login` | Container Registry Contributor and Data Access Configuration Administrator | idem |
| ACR Tasks, `az acr build` | Container Registry Tasks Contributor | idem |

- Attribuer un rôle sur le registre : **Owner** ou **Role Based Access Control Administrator**. Lien : [Azure RBAC](../01-identites-gouvernance/02-azure-rbac.md).
- Le rôle de gestion du registre ne donne **aucun** droit de pull/push.

```bash
ACR_ID=$(az acr show -n acrcontoso01 --query id -o tsv)
az identity create -g rg-cont -n id-pull
PRINCIPAL=$(az identity show -g rg-cont -n id-pull --query principalId -o tsv)
az role assignment create --assignee "$PRINCIPAL" --role AcrPull --scope "$ACR_ID"

az acr update -n acrcontoso01 --admin-enabled true          # tests uniquement
az acr credential show -n acrcontoso01
```

### ACR Tasks
- **Quick task** : `az acr build` construit l'image dans Azure, sans Docker local, et la pousse.
- Tâches déclenchées par commit Git, mise à jour de l'image de base ou planning (`az acr task create`).

```bash
az acr build -r acrcontoso01 --image app:v2 .
az acr task create -r acrcontoso01 -n build-app --image app:{{.Run.ID}} \
  --context https://github.com/<org>/<repo>.git --file Dockerfile --git-access-token <pat>
```

## Azure Container Instances (ACI)

### Container group
- Ensemble de conteneurs sur le **même hôte**, qui partagent cycle de vie, réseau local (`localhost`), IP publique/label DNS, ports et volumes : l'équivalent d'un **pod**.
- **Multi-conteneurs : Linux uniquement** ; Windows : un seul conteneur par groupe ; x64 seulement.
- Déploiement multi-conteneurs par **YAML** (seulement des container instances) ou **ARM/Bicep** (avec d'autres ressources) ; `az container export` produit le YAML d'un groupe.
- Ressources du groupe = **somme des requests** ; un conteneur peut avoir une *limit* ≥ à sa request.
- L'IP et le FQDN sont libérés à la suppression du groupe ; l'IP publique peut changer au redémarrage.
- Volumes : **Azure Files**, secret, emptyDir, dépôt git. Déploiement dans un VNet possible (IP privée).

### Politiques de redémarrage

| Politique | Comportement | Usage |
|---|---|---|
| **Always** (défaut) | redémarre toujours le conteneur | serveur web, service permanent |
| **OnFailure** | redémarre seulement si le code de sortie est non nul ; s'exécute au moins une fois | job batch qui doit réussir |
| **Never** | ne redémarre pas à la sortie (la plateforme peut encore relancer après une sortie en erreur) | tâche ponctuelle exécutée une fois |

- Groupe `OnFailure` ou `Never` arrivé au bout : état **Terminated** ; facturation à la seconde, uniquement pendant l'exécution.
- La politique se choisit à la création (`--restart-policy`).

```bash
az container create -g rg-cont -n job-report \
  --image acrcontoso01.azurecr.io/report:v1 --os-type Linux \
  --cpu 1 --memory 1.5 --restart-policy OnFailure \
  --assign-identity <id-identite> --acr-identity <id-identite> \
  --environment-variables MODE=nightly

az container show -g rg-cont -n job-report \
  --query "containers[0].instanceView.currentState.state" -o tsv
az container logs -g rg-cont -n job-report
az container exec -g rg-cont -n job-report --exec-command "/bin/sh"
az container export -g rg-cont -n job-report -f job-report.yaml
```

### Exemple YAML multi-conteneurs
```yaml
apiVersion: 2019-12-01
location: francecentral
name: web-with-sidecar
properties:
  osType: Linux
  restartPolicy: Always
  containers:
  - name: web
    properties:
      image: mcr.microsoft.com/azuredocs/aci-helloworld
      resources:
        requests: { cpu: 1, memoryInGB: 1.5 }
      ports:
      - port: 80
  - name: sidecar
    properties:
      image: mcr.microsoft.com/azuredocs/aci-tutorial-sidecar
      resources:
        requests: { cpu: 0.5, memoryInGB: 0.5 }
  ipAddress:
    type: Public
    ports:
    - protocol: tcp
      port: 80
type: Microsoft.ContainerInstance/containerGroups
```

```bash
az container create -g rg-cont --file web-with-sidecar.yaml
```

### Dimensionner ACI : limites et quotas

| Limite | Valeur |
|---|---|
| Conteneurs par groupe | 60 |
| Volumes par groupe | 20 |
| Ports par IP | 5 |
| Groupes standard par région et abonnement (quota par défaut) | 100 |
| Cœurs standard par région et abonnement (quota par défaut) | 100 |
| Max par groupe standard | 31 vCPU / 240 Go (au-delà de 4 vCPU / 16 Go, demande de quota possible) |
| Minimum par groupe | 1 vCPU / 1 Go |
| Journal d'un conteneur | 4 Mo |

- **Pas d'autoscale** dans un container group : pour plus de capacité, recréer le groupe plus gros ou ajouter des groupes.
- Fonctions récentes : **NGroups** (préversion : flotte de groupes identiques répartis sur les zones) et **standby pools** (groupes pré-provisionnés, 2 000 max) ; conteneurs **Spot** en préversion.
- GPU dans ACI : retiré le 14 juillet 2025.

## Azure Container Apps (ACA)

### Environnement Container Apps
- Frontière commune d'un ensemble d'apps et de jobs : même **VNet**, même espace **Log Analytics**, communication interne.
- Types : **workload profiles** (défaut : profil **Consumption** + profils **Dedicated** facultatifs) ou **Consumption only** (ancien type).
- VNet personnalisé : sous-réseau **dédié**, taille non modifiable ensuite :

| Type d'environment | Sous-réseau minimum | Délégation |
|---|---|---|
| Workload profiles | **/27** | `Microsoft.App/environments` obligatoire |
| Consumption only | **/23** | aucune délégation |

- Environment **internal** : pas d'accès entrant public ; **external** : entrée publique.
- Un environment inutilisé ou en échec depuis 90 jours est supprimé automatiquement.

```bash
az containerapp env create -g rg-cont -n env-app --location francecentral
az containerapp create -g rg-cont -n api --environment env-app \
  --image acrcontoso01.azurecr.io/api:v1 \
  --registry-server acrcontoso01.azurecr.io --registry-identity system \
  --ingress external --target-port 8080 \
  --cpu 0.5 --memory 1.0Gi --min-replicas 0 --max-replicas 10
```

### Dimensionner un conteneur : pas de scale vertical
- Profil Consumption : combinaisons **vCPU / mémoire** en ratio 1:2, de **0,25 vCPU / 0,5 Gi** à **4 vCPU / 8 Gi** ; environment Consumption only : 2 vCPU / 4 Gi max.
- Linux amd64 uniquement, pas de conteneurs privilégiés ; sidecars et init containers possibles.
- Changer CPU/mémoire = changement de template = **nouvelle révision** ; **pas de scale vertical automatique**.

### Scale horizontal et scale to zero

| Paramètre | Défaut | Plage |
|---|---|---|
| Min replicas | **0** | 0 à 1 000 |
| Max replicas | **10** | 1 à 1 000 |
| HTTP `concurrentRequests` | 10 | ≥ 1 |
| TCP `concurrentConnections` | 10 | ≥ 1 (pas dans le portail) |

| Type de règle | Déclencheur | Particularités |
|---|---|---|
| **HTTP** | requêtes simultanées (calculées toutes les 15 s) | règle par défaut si l'**ingress est activé** et qu'aucune règle n'est définie : HTTP, 0 à 10 |
| **TCP** | connexions simultanées | configurable par CLI/ARM/Bicep seulement |
| **Custom (KEDA)** | CPU, mémoire, Service Bus, Event Hubs, Kafka, Redis, file Azure… | authentification par **secret** ou **identité managée** (identité : pas dans le portail) |

- Plusieurs règles : l'app commence à scaler dès que **la première** condition est remplie.
- Comportement : polling **30 s** (KEDA), cooldown **300 s** (seulement pour passer de la dernière réplique à 0), stabilisation scale-down 300 s, pas de montée 1, 4, 8, 16, 32…, formule `desiredReplicas = ceil(valeur / cible)`.
- **Aucune facturation d'usage à zéro réplique** ; répliques inactives facturées à un tarif *idle* réduit.
- **Piège** : sans ingress, sans règle et avec min 0, l'app tombe à zéro et **ne redémarre jamais** : mettre min ≥ 1 ou une règle custom.
- Les règles **CPU** et **mémoire** ne permettent **pas** de descendre à zéro : pour le scale to zero, utiliser une règle HTTP, TCP ou événementielle (file, Service Bus…), ou la règle par défaut (HTTP, min 0). Les acteurs Dapr ne supportent pas non plus le scale to zero.
- En CLI, ajouter une règle à une app qui en a déjà une **remplace** l'ancienne ; pour plusieurs règles, passer par le YAML (`az containerapp update --yaml`).
- Règles non HTTP : passer `activeRevisionsMode` à **single**.

```bash
az containerapp update -g rg-cont -n api \
  --min-replicas 1 --max-replicas 20 \
  --scale-rule-name http-rule --scale-rule-type http --scale-rule-http-concurrency 100

az containerapp update -g rg-cont -n worker \
  --min-replicas 0 --max-replicas 15 \
  --scale-rule-name sb-queue --scale-rule-type azure-servicebus \
  --scale-rule-metadata "queueName=orders" "namespace=sb-contoso" "messageCount=5" \
  --scale-rule-auth "connection=sb-connection"
```

### Révisions : quels changements en créent une

| Changement | Portée | Nouvelle révision ? |
|---|---|---|
| Image, variables d'environnement, CPU/mémoire, sondes | revision-scope (`properties.template`) | **oui** |
| **Règles de scale**, min/max replicas | revision-scope | **oui** |
| Suffixe de révision | revision-scope | oui |
| Secrets, ingress, mode de révision, répartition du trafic, labels, identifiants de registre, Dapr | application-scope (`properties.configuration`) | **non** |

- Une révision est un **instantané immuable** ; 100 révisions inactives conservées.
- Modes : **Single** (défaut : la nouvelle révision remplace l'ancienne sans coupure), **Multiple** (plusieurs révisions actives, trafic réparti en %), **Labels** (préversion).
- En mode Multiple, l'ancienne révision garde ses anciennes règles de scale.

```bash
az containerapp revision set-mode -g rg-cont -n api --mode multiple
az containerapp revision list -g rg-cont -n api -o table
az containerapp ingress traffic set -g rg-cont -n api \
  --revision-weight api--v1=80 api--v2=20
```

### Container Apps jobs

| Déclencheur | Exemple | Paramètres |
|---|---|---|
| **Manual** | migration ponctuelle | `az containerapp job start` |
| **Schedule** | rapport nocturne | cron à 5 champs, **UTC** |
| **Event** | message dans une file | règle KEDA, polling 30 s par défaut |

- Réglages : `replicaTimeout`, `replicaRetryLimit`, `parallelism`, `replicaCompletionCount`.
- Les jobs n'ont ni ingress, ni règles HTTP/TCP, ni Dapr.

```bash
az containerapp job create -g rg-cont -n job-nightly --environment env-app \
  --trigger-type Schedule --cron-expression "0 2 * * *" \
  --image acrcontoso01.azurecr.io/report:v1 \
  --cpu 0.5 --memory 1.0Gi --replica-timeout 1800 --replica-retry-limit 1
az containerapp job start -g rg-cont -n job-nightly
```

## Tableaux de comparaison / de décision

### Quel service de conteneurs ?

| Besoin | Service |
|---|---|
| Lancer vite un conteneur ou un job, sans orchestrateur, facturé à la seconde | **ACI** |
| API ou microservices serverless, autoscale HTTP/événements, scale to zero, révisions, trafic réparti | **Container Apps** |
| Tâche planifiée ou pilotée par file, dans un environment ACA | **Container Apps job** |
| Accès complet à l'API Kubernetes, opérateurs, contrôle des nœuds | **AKS** |
| Application web avec slots, domaine et TLS intégrés | **App Service** (voir [App Service](04-app-service.md)) |
| Stocker, répliquer et construire des images | **ACR** |

### ACI ou Container Apps pour le scaling

| Critère | ACI | Container Apps |
|---|---|---|
| Autoscale | non (taille fixe) | oui, règles HTTP/TCP/KEDA |
| Scale to zero | arrêt manuel ou fin du job | oui, min 0 par défaut |
| Scale vertical | recréer le groupe | changer CPU/mémoire = nouvelle révision |
| Limite haute | 31 vCPU / 240 Go par groupe | 1 000 répliques par révision |
| Révisions, répartition du trafic | non | oui |

### Quelle SKU ACR ?

| Exigence | SKU minimale |
|---|---|
| Dev/test, petit volume | Basic |
| Production, artifact cache, pull anonyme | Standard |
| Plusieurs régions, private endpoint, règles IP, CMK, content trust | **Premium** |

## Pièges d'examen
- **Geo-replication** et **private endpoint** = **Premium** ; la zone redundancy, elle, existe pour toutes les SKU.
- Pull depuis ACI/ACA/App Service sans mot de passe : **identité managée + AcrPull** ; l'admin user n'est pas la bonne réponse en production.
- Le rôle de gestion du registre (`Contributor and Data Access Configuration Administrator`) ne donne **pas** le droit de pull.
- ACI : restart policy **par défaut = Always** ; un job qui doit tourner une fois et s'arrêter → `OnFailure` ou `Never`, état final **Terminated**.
- ACI n'a **pas d'autoscale** ; la capacité du groupe = somme des requests ; multi-conteneurs = Linux seulement.
- ACA : min replicas **0** et max **10** par défaut ; règle par défaut HTTP 0–10.
- Modifier une **règle de scale** ou l'image crée une **nouvelle révision** ; modifier un secret ou l'ingress, non.
- App ACA sans ingress, sans règle, min 0 : elle ne redémarrera jamais.
- Scale to zero avec une règle **CPU** ou **mémoire** : impossible ; il faut une règle HTTP, TCP ou événementielle.
- Sous-réseau ACA : **/27** et délégation pour workload profiles, **/23** sans délégation pour Consumption only.

## Questions flash
1. Quelle SKU ACR faut-il pour répliquer un registre en West Europe et en East US ?
<details><summary>Réponse</summary>

Premium : la geo-replication n'existe qu'en Premium (`az acr replication create`).
</details>

2. Une Container App doit tirer ses images d'ACR sans secret. Que configurer ?
<details><summary>Réponse</summary>

Une identité managée sur l'app avec le rôle AcrPull sur le registre (`--registry-identity`), ou Container Registry Repository Reader si le registre est en mode ABAC.
</details>

3. L'admin user d'un nouveau registre est-il activé ?
<details><summary>Réponse</summary>

Non, il est désactivé par défaut ; `az acr update --admin-enabled true` l'active (un compte, deux mots de passe, push + pull).
</details>

4. Quelle restart policy par défaut pour un container group ACI ?
<details><summary>Réponse</summary>

`Always`.
</details>

5. Un job ACI doit relancer le conteneur seulement s'il échoue. Quelle politique, et quel état à la fin ?
<details><summary>Réponse</summary>

`OnFailure` ; une fois le conteneur sorti avec succès, le groupe passe en Terminated.
</details>

6. Peut-on déployer un container group ACI de deux conteneurs Windows ?
<details><summary>Réponse</summary>

Non : les groupes multi-conteneurs sont réservés à Linux.
</details>

7. Quelles sont les valeurs par défaut de min et max replicas d'une Container App ?
<details><summary>Réponse</summary>

Min 0, max 10 ; le max peut aller jusqu'à 1 000.
</details>

8. Vous ajoutez une règle de scale Service Bus à une Container App. Que se passe-t-il côté révisions ?
<details><summary>Réponse</summary>

Une nouvelle révision est créée, car les règles de scale font partie du template (revision-scope).
</details>

9. Modifier un secret d'une Container App crée-t-il une révision ?
<details><summary>Réponse</summary>

Non : les secrets sont des changements application-scope ; il faut redémarrer ou créer une révision pour que les répliques prennent la nouvelle valeur.
</details>

10. Quelle taille minimale de sous-réseau pour un environment Container Apps à workload profiles ?
<details><summary>Réponse</summary>

/27, délégué à `Microsoft.App/environments`.
</details>

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences au 17 avril 2026, sous-partie conteneurs
- https://learn.microsoft.com/en-us/azure/container-registry/container-registry-skus — SKU, limites, fonctions Premium, changement de SKU
- https://learn.microsoft.com/en-us/azure/container-registry/container-registry-geo-replication — geo-replication
- https://learn.microsoft.com/en-us/azure/container-registry/container-registry-authentication — az acr login, jeton 3 h, admin user, service principal
- https://learn.microsoft.com/en-us/azure/container-registry/container-registry-rbac-built-in-roles-overview — AcrPull, AcrPush, rôles ABAC, rôles de gestion
- https://learn.microsoft.com/en-us/azure/container-registry/container-registry-tasks-overview — ACR Tasks, az acr build
- https://learn.microsoft.com/en-us/azure/container-instances/container-instances-container-groups — container group, Linux multi-conteneurs, YAML vs ARM, ressources
- https://learn.microsoft.com/en-us/azure/container-instances/container-instances-restart-policy — Always, OnFailure, Never, Terminated
- https://learn.microsoft.com/en-us/azure/container-instances/container-instances-resource-and-quota-limits — limites et quotas ACI
- https://learn.microsoft.com/en-us/azure/container-instances/container-instances-standby-pool-overview — standby pools
- https://learn.microsoft.com/en-us/azure/container-instances/container-instance-ngroups/container-instances-about-ngroups — NGroups
- https://learn.microsoft.com/en-us/azure/container-apps/environment — environments, types, suppression après 90 jours
- https://learn.microsoft.com/en-us/azure/container-apps/custom-virtual-networks — sous-réseaux /27 et /23, délégation
- https://learn.microsoft.com/en-us/azure/container-apps/containers — combinaisons CPU/mémoire, limites des conteneurs
- https://learn.microsoft.com/en-us/azure/container-apps/scale-app — limites, règles, comportement, scale to zero, nouvelle révision
- https://learn.microsoft.com/en-us/azure/container-apps/tutorial-scaling — règles CPU et mémoire sans scale to zero, une règle CLI remplace la précédente
- https://learn.microsoft.com/en-us/azure/container-apps/revisions — modes, changements revision-scope et application-scope
- https://learn.microsoft.com/en-us/azure/container-apps/jobs — jobs manuels, planifiés, événementiels
