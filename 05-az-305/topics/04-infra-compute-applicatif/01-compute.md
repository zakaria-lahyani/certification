# Choisir le compute — AZ-305
> Fiche détaillée du sujet « Compute » de la mind map de [04 — Infrastructure : compute et architecture applicative](../04-infra-compute-applicatif.md). Domaine officiel : **Design infrastructure solutions (30–35 %)**, objectifs *Specify components of a compute solution based on workload requirements* et *Recommend a container-based solution*.

## L'essentiel en 5 lignes
- **Choisir le compute, c'est arbitrer contrôle contre effort d'exploitation** ; l'arbre **Migrate / Build new** de Microsoft donne un point de départ, pas une réponse.
- **VM** = contrôle total, lift and shift ; **App Service** = web managé ; **Functions** = code événementiel ; **AKS** = API Kubernetes ; **Container Apps** = Kubernetes caché.
- **ACI** = un conteneur isolé, sans orchestration ni autoscale : tâche ponctuelle ou burst, jamais des microservices de production.
- **Aucune plateforme n'est multi-région seule** : plusieurs déploiements régionaux, avec **Front Door** ou **Traffic Manager** devant.
- **Network policies deny-by-default** ou plusieurs workloads isolés sur un hôte → **AKS** ; sinon, « minimiser l'exploitation » → **Container Apps** ou **App Service**.

## L'arbre de décision Azure
Source : Azure Architecture Center, « Choose an Azure compute service » (mis à jour le 13/11/2026). Le résultat de l'arbre est un **point de départ** (*starting point*) : une solution peut combiner plusieurs services.

Le guide distingue deux stratégies de migration :
- **Lift and shift** (*rehosting*) : migrer sans redesign ni changement de code. Microsoft recommande une approche *like-for-like* et de reporter l'optimisation, sauf si le planning et le budget permettent la refonte cloud-native.
- **Cloud optimized** : refactoriser l'application pour utiliser les capacités cloud-native ; le terme couvre aussi les nouvelles charges (*greenfield*).

| Branche | Question | Si oui | Pourquoi pas les autres |
|---|---|---|---|
| Migrate | App non optimisée cloud, lift and shift possible, VMware à conserver | **Azure VMware Solution** (min. 3 hôtes) | Pas de conversion des VM, outils VMware conservés |
| Migrate | Lift and shift, pas de VMware | **Virtual Machines** | Aucune modification de code |
| Migrate | Pas de lift and shift, app web modifiable un peu | **App Service** | PaaS, moins d'administration que des VM |
| Migrate | App cloud optimized | → branche Build new | — |
| Build new | Contrôle total (OS, agents, drivers) | **Virtual Machines** | Seule offre IaaS |
| Build new | HPC, milliers de tâches parallèles | **Azure Batch** | Pools de VM gérés + ordonnancement |
| Build new | Code court déclenché par événement | **Azure Functions** | FaaS, scale à zéro |
| Build new | Hébergement web managé | **App Service** | Slots, autoscale intégré |
| Build new | Conteneurs sans orchestration | **Azure Container Instances** | Démarrage rapide, facturé à la seconde |
| Build new | Orchestration + API Kubernetes + investissement OpenShift | **Azure Red Hat OpenShift** | OpenShift managé (6 nœuds min.) |
| Build new | Orchestration + API Kubernetes | **AKS** | Contrôle complet, exploitation élevée |
| Build new | Orchestration sans API Kubernetes | **Azure Container Apps** | Kubernetes caché, KEDA, Dapr |

Nœuds minimum cités par le guide : VM **1**, App Service **1**, AKS en production **6** (3 dans le pool système + 3 par pool utilisateur), Azure Red Hat OpenShift **6** (3 maîtres + 3 workers), Azure VMware Solution **3** hôtes.

L'organigramme distingue aussi les services **container-exclusive** (ACI, ARO, Kubernetes ou OpenShift sur VM) et **container-compatible** (Batch, Functions, App Service).

### Modèles d'hébergement

| Modèle | Qui gère quoi | Exemples |
|---|---|---|
| **IaaS** | Microsoft gère l'infrastructure, toi les VM (OS, patchs, réseau) | Virtual Machines, Azure VMware Solution |
| **PaaS** | Environnement managé, une partie de configuration reste à toi | App Service, Container Apps |
| **FaaS** | Tu déposes le code, la plateforme gère presque tout | Azure Functions |

Le guide insiste : l'autoscale n'est pas réservé au PaaS (les VM scalent avec les **scale sets**) ; les capacités varient par service, pas par catégorie. Le compromis reste **contrôle contre facilité de gestion**.

### Effort d'exploitation et compétences (tableau officiel « Team skills and operational overhead »)

| Service | Effort | Compétences | Équipe type |
|---|---|---|---|
| Virtual Machines | **Élevé** | Administration OS, réseau, patchs | IT traditionnelle |
| App Service | Faible | Développement web | Développeurs centrés code |
| Functions | **Très faible** | Programmation événementielle | Équipes event-driven |
| AKS | **Élevé** | Administration Kubernetes | DevOps avec expertise Kubernetes |
| Container Apps | Faible | Bases des conteneurs | Patterns modernes sans complexité Kubernetes |
| ACI | Très faible | Bases des conteneurs | Exécution simple de conteneurs |
| Azure Red Hat OpenShift | Élevé | OpenShift / Kubernetes | Investissement OpenShift existant |
| Batch | Moyen | Ordonnancement, parallélisme | HPC, batch |
| Azure VMware Solution | Moyen | Administration VMware | Exigences plateforme VMware |

### Limites d'échelle (tableau officiel « Scalability »)

| Service | Autoscale | Limite |
|---|---|---|
| Virtual Machines | Scale sets | **1 000** nœuds par scale set (image plateforme), **600** (image custom) |
| App Service | Intégré | **30** instances par plan Premium v2/v3/v4 ; **100** en Isolated v2 (plus sur demande) ; ASE v3 : **200** instances au total |
| Functions | Intégré | Flex Consumption : jusqu'à **1 000** instances par groupe de fonctions ; Premium : **100** par plan |
| AKS | Pods (HPA) + cluster autoscaler | **5 000** nœuds en tier Standard ou Premium |
| Container Apps | Règles de scale | **1 000** réplicas par révision, **15** environnements par région |
| ACI | **Non supporté** | **100** container groups par abonnement (défaut) |
| Azure Red Hat OpenShift | Pods + cluster | **250** nœuds par cluster (défaut) |
| Batch | N/A | 900 cœurs dedicated et 100 cœurs low-priority (quota par défaut) |
| Azure VMware Solution | Intégré | **3 à 16** hôtes ESXi par vCenter (cluster) |

### Charges spécialisées (« Specialty workloads »)

| Scénario | Option citée |
|---|---|
| Ordonnancement HPC (Slurm, PBS) | **Azure CycleCloud** |
| SAP, Oracle | VM certifiées (SAP on Azure, Oracle on Azure VMs) |
| État et calcul mêlés, modèle de programmation *opinionated* | **Azure Service Fabric** |
| Mainframe | Refactorisation (Architecture Center) |
| Bureaux virtuels | **Azure Virtual Desktop** |
| Bare metal, isolation physique | **Azure Dedicated Host**, Nutanix Cloud Clusters on Azure |
| Calcul quantique | Azure Quantum |

### Multi-région : la règle d'or
Le guide est explicite : toutes les plateformes couvertes sont **régionales**. Actif-actif ou actif-passif = au moins une instance par région + un routeur externe.

| Service | Option multi-région |
|---|---|
| VM | Plusieurs déploiements + routeur externe |
| App Service | Plusieurs plans + routeur externe |
| Functions | Plusieurs hôtes + routeur externe |
| AKS / ARO | Plusieurs clusters + routeur externe |
| Container Apps | Plusieurs environnements + routeur externe |
| ACI, Batch | Région unique |
| Azure VMware Solution | Plusieurs instances AVS + routeur externe |

Routeurs : **Front Door** (HTTP global, CDN, WAF) ou **Traffic Manager** (DNS, tout protocole). Le détail est dans [Load balancing](../05-infra-migration-reseau/07-load-balancing.md) ; la haute disponibilité du compute dans [HA](../03-continuite/06-ha.md).

### Réseau et DevOps

| Service | Intégration VNet | Connectivité hybride | Mise à jour applicative |
|---|---|---|---|
| VM | Oui | Oui | Aucun mécanisme intégré |
| App Service | Oui (tier **Basic** ou plus, ou ASE) | Hybrid Connections | **Deployment slots** |
| Functions | Oui | Plan App Service, **Premium** ou **Flex Consumption** | Deployment slots |
| AKS / ARO | Oui (Azure CNI) | Oui | Rolling update |
| Container Apps | Oui | Oui | **Revision management** |
| ACI | Oui | Oui | N/A |
| Batch | Oui | Oui | N/A |

Support GPU (tableau « Other criteria ») : VM, AKS, Container Apps (GPU serverless), ARO et Batch **oui** ; App Service, Functions, ACI et Azure VMware Solution **non**.

## Machines virtuelles : le lift and shift
- Cas d'école : application à rehoster **sans changer le code**, dépendances OS, agents tiers, licences, logiciel non supporté en PaaS.
- Seule offre **IaaS** du tableau : contrôle total, mais patching, sauvegarde, durcissement et HA restent à ta charge.
- SLA plus élevé dès **deux instances** ou plus (note 1 du guide) : availability set, zones, scale sets.
- VMware à garder tel quel (vSphere, vSAN, NSX, HCX) → **Azure VMware Solution**, pas des VM natives.
- Les options de conception VM (Spot, VMSS Flexible, Dedicated Host, Trusted Launch, confidential VMs) sont dans [VM](02-vm.md). Les bases d'administration (tailles, disques, disponibilité) : [AZ-104 — VM](../../../04-az-104/topics/03-compute/02-vm.md).

## AKS : quand il faut l'API Kubernetes
AKS est un mélange **IaaS/PaaS** orienté contrôle : accès direct à l'**API server Kubernetes**, écosystème CNCF (Helm, operators, service mesh), mais la plateforme à base de VM est exposée à tes applications et exige garde-fous et processus (patching, upgrades).

### Quand AKS
- L'énoncé cite **Kubernetes API**, **Helm**, **operators**, **CRD**, **network policies**, ou une équipe **déjà experte** Kubernetes.
- Plusieurs workloads ou composants **sans rapport** sur le même hôte, isolés par **namespaces**, RBAC et contrôles réseau.
- Exigence de sécurité **deny-by-default** entre composants colocalisés : seule AKS l'offre (Kubernetes network policies). C'est l'exemple de compromis cité par Microsoft.
- Matériel spécifique (GPU, tailles de nœuds variées) et besoin de **flexibilité SKU** : AKS offre le plus de choix.

### Tiers et variantes

| Variante | Points clés |
|---|---|
| AKS Standard, tier **Free** | Cluster gratuit, recommandé jusqu'à 10 nœuds, jusqu'à 1 000 nœuds possibles, sans SLA de disponibilité |
| AKS tier **Standard** | Jusqu'à **5 000** nœuds, **uptime SLA** |
| AKS tier **Premium** | Comme Standard + **long term support** (LTS) |
| **AKS Automatic** | Cluster préconfiguré et géré par Azure (détail sous le tableau) ; **pod readiness SLA** (99,9 % des opérations en moins de 5 min) et uptime SLA de **99,95 %** de l'API server |

Ce qu'AKS Automatic gère pour toi :
- nœuds provisionnés automatiquement (*node autoprovisioning*) ;
- HPA, KEDA et VPA activés, upgrades automatiques ;
- deployment safeguards (Azure Policy), Azure CNI Overlay powered by Cilium, workload identity.

> « Je veux l'API Kubernetes mais **moins d'exploitation** » → **AKS Automatic**. « Je ne veux pas de Kubernetes du tout » → Container Apps.

- Le SLA AKS se **compose** : plan de contrôle et node pools ont chacun leur SLA (le guide note que c'est plus compliqué à calculer que Container Apps ou App Service).
- AKS peut déborder vers ACI via les **virtual nodes** : pods Linux exécutés dans ACI, facturés à la seconde, sans attendre le cluster autoscaler. L'add-on d'origine (Virtual Kubelet, Azure CNI requis) est documenté ; **Virtual Nodes v2**, livré comme extension de cluster, est encore en **préversion** (donc hors production).
- Azure Spring Apps est en retrait (plus de nouveaux clients depuis le 17/03/2025, fin le **31/03/2028**) : cibles recommandées **Container Apps** et **AKS** (AKS si Tanzu ou support Spring commercial).
- **Azure Red Hat OpenShift** : OpenShift entièrement managé, 3 nœuds maîtres + 3 workers minimum, 250 nœuds par défaut ; choisi quand le client a déjà investi dans OpenShift.

Bases d'administration AKS, ACR, ACI, Container Apps : [AZ-104 — conteneurs](../../../04-az-104/topics/03-compute/03-conteneurs.md).

## Container Apps : Kubernetes sans l'exploiter
Container Apps est une **couche d'abstraction sur Kubernetes** : pas d'accès direct aux API Kubernetes, mais ingress L7, **traffic splitting**, A/B testing, révisions, scale basé sur **KEDA**, **Dapr** intégré.

### Plans

| Plan | Caractéristiques |
|---|---|
| **Consumption** | Serverless, **scale à zéro**, paiement des ressources consommées ; **GPU serverless** à la demande |
| **Dedicated** (workload profiles) | Profils généraux ou spécialisés (CPU, mémoire, GPU), **isolation compute** mono-tenant, facturation par instance de profil, plus prévisible à forte charge stable |

### Frontière de sécurité
- L'**environnement** Container Apps est la frontière unique : le trafic **intra-environnement n'est pas restreint** et toutes les apps partagent un seul Log Analytics workspace.
- Plusieurs frontières de sécurité → **plusieurs environnements**, ou AKS.
- Usage recommandé : **une seule charge** (ou des composants proches, même cycle de vie, même équipe).

### Ce que Container Apps fait bien
- Microservices, API, workers pilotés par files (scale rule Service Bus, Kafka, etc.), **jobs** (manuels, planifiés, événementiels : voir [Batch](04-batch.md)).
- **Revisions** + traffic splitting pour canary et blue-green (voir [Déploiement](08-deploiement.md)).
- **Functions conteneurisées** (plan Container Apps de Functions, voir [Serverless](03-serverless.md)).
- Cible de migration recommandée pour Azure Spring Apps.
- Registre d'images : **Azure Container Registry** ; géo-réplication et private link en tier **Premium**.

## ACI : un conteneur isolé, sans orchestration
- **Container group** : un ou plusieurs conteneurs démarrés ensemble, sans VM à provisionner, facturés à la seconde.
- **Pas d'orchestration complète, pas d'autoscale** (« Not supported » dans le tableau officiel), pas de load balancer intégré, état sans persistance (*stateless*).
- Limite par défaut : **100 container groups par abonnement**.
- TLS : via un conteneur **sidecar**. GPU : non supporté.
- Styles adaptés : tâche ponctuelle, automatisation, petit batch, burst, agent CI.
- Microservices de production avec scale, découverte de services, révisions → **Container Apps**, pas ACI.

## App Service : l'hébergement web managé
App Service héberge apps web, back-ends mobiles, API REST, avec maintenance, patching, scaling et diagnostics intégrés. **Web App for Containers** est la variante conteneur, pensée pour les clients App Service existants (simplicité plutôt que contrôle).

### Quel tier de plan ?

| Exigence | Tier | Limites (App Service limits) | Pourquoi pas les autres |
|---|---|---|---|
| Dev/test, coût nul | **Free / Shared** | VM **partagée** avec d'autres clients, quota CPU, **1** instance, pas de scale-out, pas de SLA | — |
| Petite prod stable | **Basic** | **3** instances dedicated, SLA 99,95 %, pas d'autoscale ni de slots | — |
| Prod avec **autoscale** et **slots** | **Standard** | **10** instances, **5** slots de staging | Basic : ni autoscale ni slots |
| Prod exigeante, **zones**, plus d'échelle | **Premium v3 / v4** (v2 encore listé) | **30** instances (v2 à v4 ; 20 en v1), **20** slots | Standard : pas de zones |
| Isolation **réseau** + compute mono-client, VNet dédié | **Isolated v2** = **App Service Environment v3** | **100** instances (plus sur demande), 20 slots, facturé par worker isolé ; ASE v3 : 200 instances au total | Premium : compute dédié au plan, mais VM sur réseau partagé |
| App Windows legacy (.NET Framework, registre, COM) sans gérer de VM | **Managed Instance on App Service** | GA dans certaines régions, Windows uniquement, plans Premium v3/v4 (la doc cite aussi IV4) ; pas Linux ni conteneurs | VM : patching à ta charge |

- Catégories officielles : **Shared compute** (Free, Shared), **Dedicated compute** (Basic à PremiumV4 : VM dédiées au plan), **Isolated** (IsolatedV2 : VM dédiées sur VNet dédié).
- Toutes les apps d'un plan partagent ses instances et **scalent ensemble** ; slots, WebJobs, sauvegardes et logs consomment aussi ces instances.
- Isoler une app gourmande = **nouveau plan** (ou **per-app scaling**). Densité indicative : 8 apps sur B1/S1/P1v2, 16 sur P1v3, 32 sur P2v3.
- Le compute est dédié **au plan**, pas à l'app : « isoler une app du voisin bruyant » = plan séparé.
- Bases d'administration (slots, autoscale, sauvegarde) : [AZ-104 — App Service](../../../04-az-104/topics/03-compute/04-app-service.md).

## Tableaux de décision

### Conteneurs : quel service ?

| Critère | AKS | Container Apps | ACI | Web App for Containers | ARO |
|---|---|---|---|---|---|
| API Kubernetes | **Oui** | Non | Non | Non | **Oui** (OpenShift) |
| Scale à zéro | Via KEDA | **Natif** | N/A | Non | Via config |
| Autoscale | HPA + cluster autoscaler | Règles HTTP/événements | **Non** | Oui (plan) | Oui |
| Déploiement progressif | Rolling update | **Revisions** + traffic splitting | N/A | **Slots** | Rolling update |
| Network policies deny-by-default | **Oui** (seul) | Non | Non | Non | Oui |
| Plusieurs workloads isolés | **Oui** (namespaces) | Non (1 env = 1 frontière) | Non | Déconseillé | Oui |
| Exploitation | Élevée (Automatic : réduite) | Faible | Très faible | Faible | Élevée |

### Mot-clé → service

| Mot-clé | Réponse |
|---|---|
| « lift and shift », « no code changes » | Virtual Machines (VMware → AVS) |
| « Kubernetes API », « Helm », « operators », « network policies » | AKS (OpenShift → ARO) |
| « containers » + « minimize administrative effort » ou « scale to zero » | Container Apps |
| « run a single container », « on demand », « no orchestration » | ACI |
| « web app », « deployment slots », « minimal changes » | App Service |
| « network isolation », « single-tenant », « internal app on a VNet » | App Service Environment v3 (Isolated v2) |
| « multi-region » | Plusieurs déploiements + Front Door / Traffic Manager |

## Pièges d'examen
- Choisir **ACI** pour des microservices de production qui doivent scaler et se découvrir : ACI n'a pas d'autoscale ; réponse Container Apps.
- Choisir **AKS** quand l'énoncé dit « minimize administrative effort » sans aucun besoin Kubernetes : Container Apps ou App Service.
- Choisir **Container Apps** quand on exige des **network policies deny-by-default** ou plusieurs workloads isolés sur un même hôte : AKS.
- Croire qu'une plateforme est **multi-région** nativement : il faut plusieurs déploiements et un routeur global.
- Prendre **Basic** pour des slots ou de l'autoscale (Standard minimum) ; prendre **Standard** pour des zones (Premium v2+) ; prendre **Premium** pour une isolation réseau mono-client (Isolated v2 / ASE v3).
- Oublier que les apps d'un plan **scalent ensemble** : l'app gourmande va dans un plan séparé.
- Recommander **Azure Spring Apps** dans un nouveau design : en retrait, fin le 31/03/2028.
- Confondre **AKS Automatic** (Kubernetes géré, API conservée) et **Container Apps** (pas d'API Kubernetes).

## Questions flash
1. Quelles sont les deux entrées de l'arbre de décision compute ?
<details><summary>Réponse</summary>

**Migrate** et **Build new** ; le résultat est un point de départ à évaluer.
</details>

2. Nombre minimal de nœuds d'un cluster AKS de production selon le guide ?
<details><summary>Réponse</summary>

**6** : 3 dans le pool système et 3 par pool utilisateur.
</details>

3. Quelle fonctionnalité de sécurité réseau est réservée à AKS parmi les services de conteneurs ?
<details><summary>Réponse</summary>

Les **Kubernetes network policies** (deny-by-default entre composants colocalisés).
</details>

4. Quel service de conteneurs n'a pas d'autoscale ?
<details><summary>Réponse</summary>

**Azure Container Instances** (limite par défaut : 100 container groups par abonnement).
</details>

5. Combien d'instances maximum pour un plan App Service Standard, Premium v3, Isolated v2 ?
<details><summary>Réponse</summary>

**10**, **30**, **100** (plus sur demande en Isolated v2).
</details>

6. Comment rendre une application App Service multi-région ?
<details><summary>Réponse</summary>

Déployer un plan par région et placer **Front Door** ou **Traffic Manager** devant : App Service est mono-région.
</details>

7. Quelle est la frontière de sécurité de Container Apps ?
<details><summary>Réponse</summary>

L'**environnement** : trafic intra-environnement non restreint, un seul Log Analytics workspace partagé.
</details>

8. Nombre minimal d'hôtes Azure VMware Solution, et maximum par cluster ?
<details><summary>Réponse</summary>

**3** hôtes minimum, **16** par cluster.
</details>

9. Quel service pour une app Windows .NET Framework avec dépendances registre/COM, sans gérer de VM ?
<details><summary>Réponse</summary>

**Managed Instance on App Service** (Windows, plans Premium v3/v4 ; pas de Linux ni de conteneurs).
</details>

10. Quelle variante AKS donne un pod readiness SLA ?
<details><summary>Réponse</summary>

**AKS Automatic** : 99,9 % des opérations de pod readiness en moins de 5 minutes.
</details>

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — objectifs « Design compute solutions » (skills as of April 17, 2026)
- https://learn.microsoft.com/en-us/azure/architecture/guide/technology-choices/compute-decision-tree — arbre Migrate / Build new, nœuds minimum, effort d'exploitation, limites d'échelle, multi-région, charges spécialisées, GPU
- https://learn.microsoft.com/en-us/azure/architecture/guide/choose-azure-container-service — AKS vs Container Apps vs Web App for Containers, network policies réservées à AKS, environnement = frontière
- https://learn.microsoft.com/en-us/azure/aks/intro-aks-automatic — AKS Automatic, SLA, tiers Free/Standard/Premium
- https://learn.microsoft.com/en-us/azure/container-apps/plans — plans Consumption et Dedicated
- https://learn.microsoft.com/en-us/azure/app-service/overview-hosting-plans — catégories de tiers, scale commun, Managed Instance
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits — instances et slots par tier App Service, SLA
- https://learn.microsoft.com/en-us/azure/azure-vmware/introduction — AVS 3 à 16 hôtes par cluster
- https://learn.microsoft.com/en-us/azure/spring-apps/basic-standard/retirement-announcement — retrait d'Azure Spring Apps (31/03/2028)
