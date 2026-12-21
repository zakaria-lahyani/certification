# Infrastructure : compute et architecture applicative — partie du domaine 30–35 %
> AZ-305 · [Programme](../README.md) · [Suivi](../suivi.md)

> Guide d'étude vérifié le 20/12/2026 : compétences toujours **« as of April 17, 2026 »** (page mise à jour le 30/11/2026, aucun changement sur ce domaine). Objectifs couverts ici : *Design compute solutions* (5 puces) + *Design an application architecture* (6 puces).

## Fiches détaillées par sujet
- [Choisir le compute](04-infra-compute-applicatif/01-compute.md) — arbre de décision Azure, VM, AKS, Container Apps, ACI, App Service et leurs critères de choix
- [Solutions à base de VM](04-infra-compute-applicatif/02-vm.md) — familles et modèles d'achat, Spot VMs, VMSS Flexible, Dedicated Host, Azure VMware Solution, Trusted Launch / confidential VMs
- [Serverless : Functions et Logic Apps](04-infra-compute-applicatif/03-serverless.md) — plans Functions (Flex Consumption, Premium, Dedicated), Durable Functions, Logic Apps Consumption vs Standard
- [Traitement batch](04-infra-compute-applicatif/04-batch.md) — Azure Batch (pools, Spot, HPC), Container Apps jobs, jobs Databricks Spark
- [Messagerie et architecture événementielle](04-infra-compute-applicatif/05-messagerie.md) — Service Bus, Storage Queue, Event Grid, Event Hubs : tiers, limites et choix
- [Intégration d'API et cache](04-infra-compute-applicatif/06-api-cache.md) — tiers API Management (multi-région, VNet), Azure Managed Redis, cache Front Door
- [Gestion de la configuration applicative](04-infra-compute-applicatif/07-configuration.md) — App Configuration (labels, snapshots, feature flags, tiers), Key Vault references
- [Solutions de déploiement automatisé](04-infra-compute-applicatif/08-deploiement.md) — Bicep, template specs, deployment stacks, slots, révisions Container Apps, CI/CD OIDC

## Ce qu'il faut maîtriser

### 1. Spécifier le compute selon la charge — l'arbre de décision Azure (en tableau)
Source : Azure Architecture Center, « Choose an Azure compute service » (mis à jour le 13/11/2026). L'arbre a deux entrées : **Migrate** et **Build new**. Le résultat est un **point de départ**, pas une réponse définitive : une solution peut combiner plusieurs services.

| Branche | Question posée | Si oui → | Pourquoi pas les autres |
|---|---|---|---|
| Migrate | App non optimisée cloud, **lift and shift** possible, VMware à conserver tel quel | **Azure VMware Solution** (min. 3 hôtes) | Pas de conversion des VM, outils VMware conservés |
| Migrate | Lift and shift, pas de VMware | **Virtual Machines** | Aucune modification de code (rehost) |
| Migrate | Pas de lift and shift, app web modifiable un peu | **App Service** | PaaS, moins d'administration que des VM |
| Migrate | App **cloud optimized** (refactorisée) | → on suit la branche Build new | — |
| Build new | Besoin de **contrôle total** (OS, agents, drivers) | **Virtual Machines** | Seule offre IaaS |
| Build new | **HPC** / milliers de tâches parallèles | **Azure Batch** | Pools de VM gérés, ordonnancement des tâches |
| Build new | Code court **déclenché par événement** | **Azure Functions** | FaaS, scale à zéro, pas de serveur |
| Build new | **Hébergement web managé** (site/API) | **App Service** | Slots, autoscale, intégré |
| Build new | Conteneurs **sans orchestration** | **Azure Container Instances** | Démarrage rapide, facturé à la seconde, pas d'autoscale |
| Build new | Orchestration + **API Kubernetes** + investissement OpenShift | **Azure Red Hat OpenShift** | OpenShift managé (min. 6 nœuds) |
| Build new | Orchestration + **API Kubernetes** | **AKS** | Contrôle complet, mais charge d'exploitation élevée |
| Build new | Orchestration **sans** API Kubernetes | **Azure Container Apps** | Kubernetes caché, KEDA, Dapr, scale à zéro |

Charges spécialisées citées par le guide : HPC scheduling → **Azure CycleCloud** · SAP/Oracle → VM certifiées · état et calcul mêlés avec modèle opinionated → **Service Fabric** · bureaux virtuels → **Azure Virtual Desktop** · bare metal / isolation physique → **Azure Dedicated Host**.

| Service | Effort d'exploitation (guide) | Multi-région natif ? |
|---|---|---|
| Virtual Machines | Élevé | Non : routeur externe (Front Door / Traffic Manager) + plusieurs déploiements |
| App Service | Faible | Non (idem) |
| Functions | Très faible | Non (idem) |
| AKS / ARO | Élevé | Non : plusieurs clusters |
| Container Apps | Faible | Non : plusieurs environnements |
| ACI | Très faible | Non |
| Batch | Moyen | Non |

> Règle d'or : **aucune** plateforme de compute n'est multi-région à elle seule. Le multi-région = plusieurs déploiements + **Front Door** ou **Traffic Manager**.

**App Service : quel tier de plan ?** (limites officielles App Service)

| Exigence | Tier | Limites à connaître | Pourquoi pas les autres |
|---|---|---|---|
| Dev/test, coût nul ou minimal | **Free / Shared** | VM **partagée** avec d'autres clients, quota CPU, **1 instance**, pas de scale-out, pas de SLA | — |
| Petite prod, trafic faible et stable | **Basic** | 3 instances max, **pas d'autoscale ni de deployment slots**, SLA 99,95 % | — |
| Prod standard avec **autoscale** et **slots** | **Standard** | 10 instances, **5 slots** | Basic : ni autoscale ni slots |
| Prod exigeante, **zone redundancy**, plus de slots et d'instances | **Premium v3 / v4** (v2 encore listé) | **30 instances** (v2–v4), **20 slots**, zone redundancy (≥ 2 instances) | Standard : pas de zones |
| **Isolation réseau et compute** mono-client, app interne sur un VNet, très grande échelle, conformité | **Isolated v2** = **App Service Environment v3** | **100 instances** (plus sur demande), 20 slots, facturé par worker isolé | Premium : compute dédié au plan, mais pas d'isolation réseau (Isolated v2 = VM dédiées sur VNet dédié) |
| App Windows legacy (.NET Framework, registre, GAC, composants COM) sans gérer de VM | **Managed Instance on App Service** (GA dans certaines régions, Windows, plans Premium v3/v4) | Pas Linux, pas conteneurs | VM : patching à ta charge |

- Toutes les apps d'un plan partagent ses instances et **scalent ensemble** ; isoler une app gourmande = **nouveau plan** (ou per-app scaling).
- Les slots tournent sur les instances du plan (pas de coût en plus, mais de la capacité consommée).

### 2. Solutions à base de VM

| Besoin | Recommandation | Pourquoi pas … |
|---|---|---|
| Charge interruptible au coût minimal (batch, tests, rendu) | **Spot VMs** (pas de SLA, éviction avec préavis ~30 s via Scheduled Events) | Reservations : engagement inutile pour du ponctuel |
| Charge stable 24/7 sur 1 ou 3 ans | **Reservations** (VM précise) ou **Savings plan for compute** (flexible entre services/régions) | Pay-as-you-go : le plus cher |
| Réutiliser licences Windows Server / SQL Server | **Azure Hybrid Benefit** | — |
| Isolation physique, conformité, serveur dédié à un client | **Azure Dedicated Host** | VM isolées : une seule taille, moins de contrôle |
| Scale-out automatique, HA en zones | **VM Scale Sets** (orchestration **Flexible** recommandée ; 1 000 instances image plateforme, 600 image custom) | Availability set : pas d'autoscale, pas de zones |
| Image standardisée et versionnée, répliquée entre régions | **Azure VM Image Builder** + **Azure Compute Gallery** | Images managées isolées : pas de versionnage/réplication |
| Bureaux / apps virtuels Windows multi-session | **Azure Virtual Desktop** | RDS sur VM : tout à gérer |
| Garder VMware (vSphere, vSAN, NSX) sans réécrire | **Azure VMware Solution** | Azure Migrate vers VM natives : conversion nécessaire |
| Accès RDP/SSH sans IP publique | **Azure Bastion** | IP publique + NSG : surface d'attaque |
| Protéger le démarrage contre bootkits/rootkits (Secure Boot, vTPM, boot integrity monitoring) | **Trusted Launch** (Gen2, **défaut** des nouvelles VM portail/CLI/PS et API ≥ 2025-11-01, sans surcoût) | VM Gen1 : à mettre à niveau ; pas de managed image (→ Compute Gallery) |
| Protéger les **données en cours d'utilisation** contre l'hôte, l'hyperviseur et l'opérateur cloud (lift-and-shift sans changer le code) | **Confidential VMs** (AMD SEV-SNP / Intel TDX, séries DCasv5/v6, ECasv5/v6…, attestation, chiffrement confidentiel du disque OS) | Trusted Launch ne protège pas la mémoire contre l'hôte ; limites : **pas d'ASR**, pas d'accelerated networking, Backup en preview |

Familles : **B** (burstable, faible usage moyen) · **D** (usage général) · **E** (mémoire) · **F** (CPU) · **L** (stockage/IO, disques NVMe locaux) · **M** (très grande mémoire, SAP HANA) · **N** (GPU : NC calcul/IA, ND deep learning, NV visualisation) · **H** (HPC, InfiniBand).

### 3. Conteneurs : AKS vs Container Apps vs ACI vs App Service vs ARO

| Critère | AKS | Container Apps | ACI | Web App for Containers | Azure Red Hat OpenShift |
|---|---|---|---|---|---|
| Accès API Kubernetes | **Oui** | Non (caché) | Non | Non | **Oui** (OpenShift) |
| Scale à zéro | Via KEDA (à configurer) | **Oui natif** (KEDA intégré) | N/A (à la demande) | Non | Via config |
| Autoscale | HPA + cluster autoscaler | Règles de scale (HTTP, événements) | **Non** | Oui (plan) | Oui |
| Déploiement progressif | Rolling update (canary avec outils) | **Revisions** + traffic splitting | N/A | **Deployment slots** | Rolling update |
| Network policies deny-by-default entre pods | **Oui** (seul) | Non (trafic intra-environnement libre) | Non | Non | Oui |
| Multi-workloads isolés sur un même hôte | **Oui** (namespaces, RBAC) | Non : 1 environnement = 1 frontière | Non | Possible mais déconseillé | Oui |
| Effort d'exploitation | Élevé (AKS Automatic : réduit) | Faible | Très faible | Faible | Élevé |
| Cas typique | Plateforme multi-équipes, contrôle fin, CNCF | Microservices, API, event-driven, jobs | Tâche ponctuelle, burst, CI | Site/API web existant App Service | Client déjà investi OpenShift |

- **AKS Automatic** : AKS avec nœuds, scaling, patching et bonnes pratiques gérés par Azure → « je veux l'API Kubernetes mais moins d'exploitation ».
- **Container Apps** : plans **Consumption** (serverless) ou **workload profiles Dedicated** ; **jobs** (manuels, planifiés, déclenchés par événement) ; **Dapr** ; GPU serverless ; peut héberger des **Functions** conteneurisées.
- **ACI** : groupe de conteneurs, pas d'orchestration ni d'autoscale ; idéal pour un burst ou une tâche isolée. AKS peut déborder vers ACI via **virtual nodes** (Virtual Nodes v2 en preview).
- **Registre** : **Azure Container Registry** (géo-réplication et private link en tier **Premium**).
- **Azure Spring Apps** : en retrait (plus de nouveaux clients depuis le 17/03/2025, fin le **31/03/2028**) → migrer vers **Container Apps**.

### 4. Serverless

**Plans d'hébergement Azure Functions** (doc « Azure Functions scale and hosting », 17/11/2026)

| Plan | Quand le choisir | Timeout défaut / max | Scale max | VNet sortant | OS |
|---|---|---|---|---|---|
| **Flex Consumption** | **Défaut pour tout nouveau serverless** : paiement à l'usage, scale rapide par fonction, VNet, instances *always ready* optionnelles, mémoire 512 Mo / 2 Go / 4 Go | 30 min / illimité | 1 000 instances | **Oui** | Linux uniquement |
| **Premium** (Elastic Premium) | Exécution (quasi) continue, **pas de cold start** (instances pré-chauffées), CPU/mémoire plus gros, conteneur Linux custom, plusieurs apps sur le plan | 30 min / illimité | 100 (Windows), 20–100 (Linux) | Oui | Windows + Linux |
| **Dedicated** (App Service plan) | Capacité App Service déjà payée, coût prévisible, scale manuel, **ASE** pour isolation complète | 30 min / illimité (Always On) | 10–30 (100 en ASE) | Oui | Windows + Linux |
| **Container Apps** | Functions conteneurisées à côté d'autres microservices, image custom, GPU | 30 min / illimité si min replicas ≥ 1 | 300–1 000 | Oui | Linux (conteneur) |
| **Consumption** (legacy) | Uniquement dépendance **Windows** (.NET Framework, modules PowerShell Windows) | **5 min / 10 min** | 200 (Windows) | **Non** | Windows (Linux : retiré) |

- **Linux Consumption** : plus de nouvelles fonctionnalités ni versions de langage ; retrait définitif le **30/09/2028** → migrer vers Flex Consumption. Windows Consumption reste supporté (legacy).
- Quel que soit le plan, une fonction **HTTP** doit répondre en **230 s** max (idle timeout du load balancer) → au-delà : pattern asynchrone **Durable Functions** (202 + polling).
- **Durable Functions** : orchestration **avec état** en code (chaînage, fan-out/fan-in, attente d'événement humain, monitor, entités durables).

**Functions vs Logic Apps vs Power Automate vs WebJobs**

| Besoin | Service | Pourquoi pas les autres |
|---|---|---|
| Orchestration écrite en **code** (impératif), tests unitaires | **Durable Functions** | Logic Apps = designer déclaratif |
| Workflow d'intégration **designer-first**, 1 400+ connecteurs, B2B/EDI (Enterprise Integration Pack) | **Logic Apps** | Functions : il faudrait coder chaque connecteur |
| Automatisation par un **utilisateur métier** (approbation SharePoint, Office 365) | **Power Automate** | Logic Apps = outil IT/développeur gouverné dans Azure |
| Script en arrière-plan d'une app App Service existante, contrôle fin du JobHost | **WebJobs** | Functions préférable dans tous les autres cas |

**Logic Apps Consumption vs Standard**

| Critère | **Consumption** | **Standard** |
|---|---|---|
| Hébergement | Multitenant | Single-tenant (Workflow Service Plan), **ASE v3**, ou **hybride** on-prem (Container Apps sur Arc) |
| Workflows par ressource | **1** | Plusieurs (stateful et stateless) |
| Facturation | **Par exécution** | Plan d'hébergement (prévisible) |
| VNet / private endpoints | Non | **Oui** |
| Résidence des données | Réplication région appairée | Reste dans la région |
| Quand | Trafic faible/irrégulier, démarrage rapide | Débit élevé, réseau privé, connecteurs built-in, dev local VS Code |

### 5. Traitement batch

| Besoin | Service | Pourquoi pas … |
|---|---|---|
| Milliers de tâches parallèles indépendantes / HPC (rendu, simulation, Monte Carlo), pools de VM gérés | **Azure Batch** + nœuds **Spot** (dedicated en socle) | VMSS : il faudrait coder l'ordonnanceur |
| Cluster HPC classique (Slurm, PBS) à piloter | **Azure CycleCloud** | Batch = modèle job/task propriétaire |
| Transformations Spark à grande échelle | **Azure Databricks jobs** (job clusters ou serverless) / Fabric Spark | Batch : pas de moteur Spark |
| Tâche conteneurisée planifiée ou déclenchée par une file, scale à zéro | **Container Apps jobs** | AKS CronJob : cluster à exploiter |
| Petit traitement déclenché par événement | **Functions** (Flex Consumption) | Batch : surdimensionné |
| Orchestration de pipelines de données (copie, planification) | **Data Factory** / Fabric Data Factory | — |

- Batch + Spot : tâches interrompues **remises en file automatiquement** ; checkpointing à la charge de l'app ; les jobs **MPI longs multi-nœuds** ne conviennent pas au Spot. Les VM **low-priority** de Batch sont retirées (après le 30/09/2025) → **Spot**.

### 6. Messagerie : Service Bus vs Storage Queue

| Critère | **Service Bus** | **Storage Queue** |
|---|---|---|
| Positionnement | Broker **d'entreprise** (AMQP 1.0, JMS 2.0 en Premium) | File **simple** et peu chère (REST/HTTP) |
| Ordre FIFO | **Oui** via **sessions** | Non garanti |
| Détection de doublons | **Oui** (sur MessageId, fenêtre configurable) | Non |
| Transactions / opérations atomiques | **Oui** | Non |
| Dead-letter queue | **Oui** (automatique, TTL expiré ou échec) | Non (à coder via DequeueCount) |
| Pub/sub (1 message → N abonnés) | **Topics / subscriptions** (Standard+) | Non |
| Réception | Long polling, push (SDK) | Polling, jusqu'à 32 messages par lot |
| Taille de message | **256 KB** (Standard), **1 MB** par défaut et jusqu'à **100 MB** (Premium, AMQP) | **64 KB** (48 KB en Base64) |
| Taille de la file | **1 à 80 GB** | Capacité du compte Storage (**5 PiB**) |
| TTL par défaut | Configurable (TimeSpan.MaxValue) | **7 jours** par défaut (infini possible) |
| Journal serveur des transactions | Non | **Oui** (logs Storage) |
| Réseau privé | **Premium** (private endpoints, service endpoints) | Oui (compte Storage) |

Tiers Service Bus : **Basic** = files seulement (pas de topics, sessions, transactions, doublons) · **Standard** = + topics, sessions, transactions, duplicate detection (capacité partagée, paiement à l'opération) · **Premium** = messaging units dédiées, 100 MB, VNet/Private Link, **geo-replication**, zones, CMK.

Règle : **ordre, doublons, transactions, pub/sub, dead-letter, > 64 KB** → Service Bus. **File > 80 GB, journal des transactions, suivi de progression dans le message, coût minimal** → Storage Queue.

### 7. Architecture événementielle : Event Grid vs Event Hubs vs Service Bus

| Critère | **Event Grid** | **Event Hubs** | **Service Bus** |
|---|---|---|---|
| Rôle | Routage **réactif** d'événements | **Streaming** et ingestion big data | Messagerie **transactionnelle** d'entreprise |
| Modèle | **Événement discret** (« un blob a été créé ») | **Série d'événements** ordonnée dans le temps | **Message** à forte valeur (contrat producteur/consommateur) |
| Débit | Serverless, auto | **Millions d'événements/s** | Fiable, asynchrone |
| Ordre | Aucun | **Par partition** | FIFO (sessions) |
| Doublons / transactions | Non / Non | Non / Non | **Oui / Oui** |
| Dead-letter | Oui | Non | Oui |
| Rejeu / capture | Non | **Oui** (rétention + **Capture** vers Blob/ADLS) | Non |
| Protocoles | HTTP, **MQTT** (namespaces) | AMQP, **Kafka**, HTTP | AMQP, HTTP |
| Exemple | Blob créé → Function ; événements de ressources Azure | Télémétrie IoT, clickstream → Databricks / Stream Analytics | Commande client, paiement, workflow |

**Event Hubs par tier** (quotas officiels)

| | Basic | Standard | Premium | Dedicated |
|---|---|---|---|---|
| Rétention max | 1 jour | **7 jours** | **90 jours** | 90 jours |
| Taille d'événement | 256 KB | 1 MB | 1 MB | 20 MB |
| Consumer groups / hub | 1 | 20 | 100 | 1 000 |
| Partitions / hub | 32 | 32 | 100 | 1 024 |
| Capacité | 40 TU max (1 TU = 1 MB/s ou 1 000 évts/s en entrée) | 40 TU max | 16 PU | 10 CU (plus via support) |
| Kafka | Non | Oui | Oui | Oui |
| Capture | Non | Payante | **Incluse** | Incluse |
| Geo-replication | Non | Non (geo-DR métadonnées) | **Oui** | Oui |

> Calcul réflexe : Standard plafonne à 40 TU ≈ **40 000 événements/s** en entrée → « millions d'événements/s » = **Premium** ou **Dedicated**. IoT avec gestion des appareils et commandes cloud-to-device → **IoT Hub** (endpoint compatible Event Hubs).

**Event Grid par tier**

| | **Basic** (custom/system/partner topics, domains) | **Standard** (namespaces) |
|---|---|---|
| Débit | ≤ 5 MB/s | ≤ 40 MB/s en entrée, 80 MB/s en sortie, **autoscale** des TU |
| Livraison | **Push** : webhooks, Functions, Service Bus, Storage Queue, Event Hubs, Relay | **Pull HTTP** (plusieurs consommateurs), push vers Event Hubs et webhooks |
| **Événements système Azure** (blob créé, ressource modifiée), partenaires | **Oui** | Non |
| **MQTT** v3.1.1/v5 (IoT bidirectionnel) | Non | **Oui** |
| Rétention max | 1 jour (puis dead-letter vers Blob) | **7 jours** |

Choix : réagir à un événement Azure → **Basic** (system topic) ; MQTT, pull ou > 5 MB/s → **Standard** (namespace).

Rappel : **Event = notification légère** (le producteur ne s'attend à rien), **Stream = série continue analysable**, **Message = commande avec contrat**. Les trois se combinent (ex. Service Bus pour les commandes, Event Hubs pour la télémétrie, Event Grid pour « colis expédié »).

### 8. Intégration d'API : API Management

| Besoin | Tier APIM | Pourquoi pas … |
|---|---|---|
| Serverless, paiement à l'appel, trafic faible/variable | **Consumption** | Pas de developer portal, pas de VNet, pas de self-hosted gateway |
| Dev / test, évaluation | **Developer** | **Pas de SLA** → jamais en production |
| Production simple, portail développeur | **Basic v2 / Standard v2** (ou Basic/Standard classiques) | — |
| Atteindre des backends **isolés dans un VNet** (intégration sortante) | **Standard v2**, Premium, Premium v2 | Basic v2 / Standard classique : non |
| Gateway **injectée** dans un VNet (mode interne) | **Premium** ou **Premium v2** (Developer hors prod) | Standard v2 : intégration seulement, pas d'injection |
| **Multi-région** (gateways dans plusieurs régions, une instance) | **Premium classique uniquement** | Premium v2 : pas de multi-région |
| Gateway on-prem / autre cloud (hybride) | **Self-hosted gateway** → **Premium** (Developer : 1 nœud) | v2 et Consumption : non |
| Availability zones | **Premium** / **Premium v2** | Autres tiers : non |
| Isoler les API de plusieurs équipes dans une instance | **Workspaces** (Basic v2, Standard v2, Premium, Premium v2) | — |

À citer : **policies** (rate-limit, quota, validate-jwt, transformation, mise en cache des réponses, mock), **products** + **subscriptions** (clés), **developer portal**, **versions** (v1/v2 visibles des clients) et **revisions** (changements non cassants), façade unique devant Functions / App Service / AKS / Logic Apps. Cache intégré : 10 MB (Developer) à 5 GB (Premium) ; **cache externe** Redis possible sur tous les tiers.

**APIM vs Front Door vs Application Gateway** : APIM = **gestion d'API** (clés, quotas, versions, portail) ; **Front Door** = point d'entrée **global** L7, CDN, WAF ; **Application Gateway** = load balancer **régional** L7 + WAF. Architecture typique : Front Door (WAF) → APIM → backends.

### 9. Cache

| Besoin | Service | Pourquoi pas … |
|---|---|---|
| Cache applicatif en mémoire, sessions, leaderboard, dédoublonnage | **Azure Managed Redis** | Azure Cache for Redis : en retrait |
| Cache Redis actif-actif multi-région | **Azure Managed Redis** + **active geo-replication** (pas en Flash Optimized ni B0/B1) | Geo-replication passive de l'ancien Premium : retrait |
| Très gros jeu de données à coût réduit (RAM + NVMe) | **Azure Managed Redis Flash Optimized** | Memory Optimized : tout en RAM, plus cher |
| Contenu statique au plus près des utilisateurs, accélération globale | **Azure Front Door** Standard/Premium (CDN intégré) | CDN classic / Front Door classic : retirés en 2027 |
| Mettre en cache les réponses d'API | **APIM** (policy cache, intégré ou Redis externe) | — |

- **Azure Managed Redis** (Redis Enterprise) : tiers **Memory Optimized** (8:1 mémoire/vCPU, dev/test), **Balanced** (4:1, standard), **Compute Optimized** (2:1, débit max), **Flash Optimized** (RAM + NVMe). Zone redundant par défaut, Entra ID, clustering par défaut.
- **Retrait d'Azure Cache for Redis** :
  - **Enterprise / Enterprise Flash** : création bloquée depuis le **01/04/2026**, retrait le **31/03/2027** (désactivés le 01/04/2027).
  - **Basic / Standard / Premium** : création bloquée pour les **nouveaux clients** depuis le **01/04/2026** ; le blocage prévu en octobre 2026 pour les clients existants a été **annulé** (juillet 2026) ; retrait le **30/09/2028** (désactivés le 01/10/2028).
- Patterns : **cache-aside** (lire le cache, sinon la base puis remplir), session store, output cache, write-through.
- **Azure CDN Standard from Microsoft (classic)** : retrait le **30/09/2027** ; **Front Door (classic)** : retrait le **31/03/2027** → Front Door Standard/Premium.

### 10. Configuration applicative

| Besoin | Service | Pourquoi pas … |
|---|---|---|
| Paramètres centralisés partagés par plusieurs apps, par environnement (**labels**), rafraîchissement dynamique | **Azure App Configuration** | App settings : par app, pas partagés |
| Activer une fonctionnalité pour 10 % des utilisateurs ou un groupe, sans redéployer | **Feature flags** (App Configuration, filtres de ciblage/temps) | Slots : déploiement, pas activation fine |
| Mots de passe, chaînes de connexion, certificats, clés | **Key Vault** (référencé via **Key Vault references** dans App Configuration ou App Service) | App Configuration n'est pas un coffre à secrets |
| Accès sans secret dans le code | **Managed identity** + RBAC | Clés/chaînes de connexion : à faire tourner |
| Figer une configuration cohérente pour un déploiement | **Snapshots** App Configuration | — |

### 11. Déploiement automatisé

| Besoin | Recommandation | Pourquoi pas … |
|---|---|---|
| IaC native Azure, lisible, support day-0 des API | **Bicep** (transpile en ARM JSON) | ARM JSON : verbeux |
| IaC multi-cloud, état géré | **Terraform** | Bicep : Azure seulement |
| Partager des modèles versionnés, contrôlés par RBAC dans l'organisation | **Template specs** | Dépôt Git seul : pas de RBAC Azure natif |
| Gérer un ensemble de ressources comme une unité + **bloquer** modification/suppression + nettoyage auto | **Deployment stacks** (deny settings `denyDelete` / `denyWriteAndDelete`, `actionOnUnmanage` detach/delete) | Resource locks : pas de cycle de vie ; **Azure Blueprints** : retrait le **31/01/2027** |
| Pipelines CI/CD | **GitHub Actions** ou **Azure Pipelines** (connexion OIDC/workload identity federation) | — |
| Déploiement sans interruption App Service / Functions | **Deployment slots** (swap, rollback) | — |
| Canary / blue-green conteneurs | **Container Apps revisions** (traffic splitting) ou stratégies AKS | — |
| Environnements de dev/test en libre-service, conformes, à durée limitée | **Azure Deployment Environments** (retrait le **22/02/2027** → modèles Bicep/ARM, Azure Verified Modules et pipelines) | Abonnement libre : pas de garde-fous |
| GitOps sur AKS / Arc | **Flux** (extension GitOps) | — |

### 12. Mot-clé de contrainte → réponse (ce demi-domaine)

| Mot-clé dans l'énoncé | Réponse probable |
|---|---|
| « lift and shift », « no code changes » | Virtual Machines (VMware → Azure VMware Solution) |
| « Kubernetes API », « network policies », « Helm/operators » | AKS (OpenShift → ARO) |
| « containers » + « minimize administrative effort » / « scale to zero » | Azure Container Apps |
| « run a single container », « on demand », « no orchestration » | Azure Container Instances |
| « event-driven code », « pay per execution », « VNet » | Functions **Flex Consumption** |
| « no cold start », « always warm » | Functions **Premium** (ou Flex avec always ready) |
| « stateful orchestration », « fan-out/fan-in », « human approval » en code | Durable Functions |
| « workflow », « connectors », « no code », « B2B/EDI » | Logic Apps (VNet → **Standard**) |
| « business users » | Power Automate |
| « HPC », « thousands of parallel tasks », « rendering » | Azure Batch (+ Spot) |
| « interruptible », « lowest cost » | Spot VMs |
| « FIFO », « duplicate detection », « transactions », « dead-letter » | Service Bus (sessions) |
| « message > 256 KB » | Service Bus **Premium** |
| « queue > 80 GB », « transaction log », « simple and cheap » | Storage Queue |
| « react to blob created / resource event » | Event Grid |
| « millions of events per second », « telemetry », « Kafka », « replay » | Event Hubs (+ Capture) |
| « retention 30–90 days » Event Hubs | Premium / Dedicated |
| « throttling », « versioning », « developer portal », « API keys » | API Management |
| « multi-region API gateway », « on-premises gateway » | APIM **Premium** (+ self-hosted gateway) |
| « session state », « in-memory cache » | Azure Managed Redis |
| « static content », « global users » | Front Door Standard/Premium |
| « feature toggle », « without redeploying » | App Configuration feature flags |
| « secrets », « certificates » | Key Vault (+ managed identity) |
| « prevent deletion of deployed resources » | Deployment stacks (deny settings) |
| « share templates across the organization » | Template specs |

## Mind map
```mermaid
mindmap
  root((Compute et applicatif))
    Compute
      VM lift and shift
      AKS API Kubernetes
      Container Apps sans K8s
      ACI conteneur simple
      App Service web
    VM
      Spot VMs interruptible
      VMSS Flexible
      Dedicated Host isolation
      Azure VMware Solution
    Serverless
      Flex Consumption défaut
      Premium pré-chauffé
      Durable Functions état
      Logic Apps connecteurs
    Batch
      Azure Batch HPC
      Container Apps jobs
      Databricks jobs Spark
    Messagerie
      Service Bus FIFO doublons
      Storage Queue simple
      Event Grid réactif
      Event Hubs streaming
    API et cache
      APIM Premium multi-région
      APIM Standard v2 VNet
      Azure Managed Redis
      Front Door cache
    Configuration
      App Configuration flags
      Key Vault références
    Déploiement
      Bicep et Template specs
      Deployment stacks
      Slots et révisions
```

## Cheat codes
- **« K8s complet → AKS, K8s caché → Container Apps, juste un conteneur → ACI. »**
- **« Aucune plateforme n'est multi-région seule »** → toujours Front Door / Traffic Manager devant plusieurs déploiements.
- **« Functions = code, Logic Apps = connecteurs, Power Automate = métier. »**
- **« Flex d'abord »** → plan Functions serverless par défaut ; Consumption = legacy Windows ; Linux Consumption fini le 30/09/2028.
- **« 5-10-230 »** → Consumption : 5 min par défaut, 10 max ; HTTP : 230 s partout.
- **« Service Bus = la Banque »** → ordre, doublons, transactions, dead-letter : rien ne se perd.
- **« Storage Queue = la boîte aux lettres »** → simple, pas chère, énorme (64 KB, 7 jours par défaut).
- **« 64 – 256 – 100 »** → Storage Queue 64 KB, Service Bus Standard 256 KB, Premium 100 MB.
- **« Grid = Gâchette, Hubs = Hydrant, Bus = Bon de commande. »** → événement discret / flux massif / message métier.
- **« Hubs : 1 – 7 – 90 »** → rétention Basic / Standard / Premium-Dedicated (jours).
- **« Multi-région ou self-hosted APIM → Premium classique. »** Premium v2 = VNet injecté + zones, mais une seule région.
- **« Redis 2027 = Managed Redis. »** → Enterprise mort le 31/03/2027, Basic/Standard/Premium le 30/09/2028.
- **« Secret → Key Vault, Setting → App Configuration, Flag → App Configuration. »**
- **« Basic 3 / Standard 10 + 5 slots / Premium 30 + 20 slots + zones / Isolated 100. »** → tiers App Service.
- **« Event Grid Basic = événements Azure en push ; Standard = MQTT, pull, 7 jours. »**
- **« Trusted Launch = démarrage sûr ; Confidential = mémoire chiffrée face à l'hôte. »**
- **« Stack protège, Spec partage. »** → Deployment stacks vs Template specs ; Blueprints n'existe plus en 2027.

## Pièges d'examen
- **ACI pour des microservices en production** avec scale, découverte de services, révisions : non → Container Apps (ACI n'a pas d'autoscale).
- **AKS quand on dit « minimiser l'administration »** et qu'aucun besoin Kubernetes n'est cité → Container Apps / App Service. Inverse : **Container Apps quand on exige des network policies deny-by-default** ou plusieurs workloads isolés → AKS.
- **Event Grid pour de la télémétrie haut débit** : non → Event Hubs. **Event Hubs pour réagir à « un blob a été créé »** : non → Event Grid.
- **Event Hubs Standard pour « millions d'événements/s »** : plafond 40 TU ≈ 40 000 évts/s → Premium/Dedicated. **Rétention > 7 jours** → Premium/Dedicated. **Kafka** → pas Basic.
- **Storage Queue quand la question exige FIFO, doublons ou pub/sub** → Service Bus (sessions, duplicate detection, topics). **Service Bus Basic** n'a ni topics, ni sessions, ni duplicate detection → Standard minimum.
- **Message > 64 KB** → éliminer Storage Queue ; > 256 KB → Service Bus **Premium**. **File > 80 GB** → Storage Queue.
- **APIM Developer en production** : pas de SLA. **APIM Consumption** quand on demande un developer portal ou un VNet : non. **Premium v2** pour du multi-région ou un self-hosted gateway : non (Premium classique).
- **Azure Cache for Redis / Front Door classic / CDN classic / Azure Spring Apps / Azure Blueprints** dans une réponse « nouveau design » : services en retrait.
- **Functions Consumption + VNet / pas de cold start / exécution > 10 min** : choisir **Flex Consumption** (VNet, illimité) ou **Premium** (pré-chauffé).
- **Fonction HTTP qui tourne 15 min** : même en Premium, la réponse HTTP est coupée à 230 s → Durable Functions (pattern asynchrone).
- **Logic Apps Consumption + accès privé à un VNet** : non → Logic Apps **Standard**.
- **Spot pour un job MPI long multi-nœuds ou avec deadline stricte** : non → nœuds dedicated (ou mix avec socle dedicated).
- **Feature flag via deployment slots** : les slots servent au déploiement/swap, pas à l'activation progressive par utilisateur.
- **App Service Basic + slots / autoscale** : non → Standard minimum. **Zones** → Premium v2/v3/v4. **Isolation réseau mono-client** → Isolated v2 (ASE v3), pas Premium.
- **Event Grid namespace (Standard) pour réagir à un blob créé** : les événements système Azure passent par les **system topics** (Basic). **MQTT** → Standard (ou IoT Hub si gestion des appareils).
- **Confidential VM avec ASR** : non supporté ; « protéger la mémoire contre l'opérateur cloud » → confidential VM, pas Trusted Launch.

## Exercice d'architecture

**Durée : 45–60 min.** Lis l'étude de cas, prends tes décisions sur papier (service + tier + 1 phrase de justification), puis compare avec la solution.

### Étude de cas : Northwind Logistics

**Contexte.** Northwind Logistics (fictive) exploite un monolithe .NET sur deux VM on-prem : prise de commandes, suivi des camions, portail partenaires et facturation. La direction veut moderniser vers Azure d'ici 12 mois. L'équipe compte 6 développeurs, **aucune compétence Kubernetes**, et **un seul ops**.

**Exigences métier et techniques**
1. **Commandes** : chaque commande passe par plusieurs étapes (validation, réservation de stock, facturation). Les messages d'un **même client** doivent être traités **dans l'ordre**. Les partenaires renvoient parfois la même commande : les **doublons** doivent être éliminés automatiquement. Les messages en échec doivent être **isolés** pour analyse. Taille moyenne : 20 KB. Pas d'exigence de réseau privé pour la messagerie.
2. **Télémétrie** : 40 000 camions envoient une position et des capteurs toutes les secondes ; pics à **2 millions d'événements/s** lors des campagnes. Les data engineers lisent le flux avec Databricks Structured Streaming ; certains producteurs existants utilisent un client **Apache Kafka**. Les données brutes doivent être archivées dans ADLS Gen2 et **rejouables pendant 30 jours**.
3. **Bons de livraison scannés** : les chauffeurs déposent des PDF dans un compte Storage ; chaque dépôt doit déclencher l'extraction des données en moins d'une minute. Volume très irrégulier (zéro la nuit). Le traitement doit lire une base Azure SQL accessible **uniquement par private endpoint**.
4. **API partenaires** : exposer les API de suivi à 300 transporteurs avec **clés d'abonnement**, **quotas par partenaire**, **versioning** (v1 et v2 en parallèle) et un **portail développeur**. Les backends sont dans un VNet. Une seule région Azure, SLA exigé, coût maîtrisé.
5. **Batch nocturne** : chaque nuit, une simulation d'optimisation des tournées découpée en **50 000 tâches indépendantes** de 2 à 5 minutes, à terminer en 4 h. Les tâches peuvent être relancées sans risque. Budget serré.
6. **Session et panier du portail** : état de session partagé entre les instances, latence < 1 ms, HA dans la région.
7. **Hébergement des microservices** issus du monolithe (API commandes, API suivi, worker facturation) : conteneurs, scale à zéro hors heures ouvrées pour certains, déploiement **canary** à 10 %.
8. **Configuration et déploiement** : paramètres partagés par environnement, activation progressive des nouvelles fonctionnalités par groupe de partenaires, **aucun secret dans le code**, infrastructure reproductible et protégée contre les suppressions accidentelles.

**Ta mission** : pour chacune des 8 exigences, choisis le service (et le tier) et justifie en une phrase en écartant au moins une alternative.

<details><summary>Solution commentée</summary>

**D1 — Commandes → Azure Service Bus Standard, queue (ou topic) avec sessions + duplicate detection + dead-letter queue.**
- **Sessions** (SessionId = ID client) → FIFO par client ; **duplicate detection** sur le MessageId → doublons éliminés ; **DLQ** native → messages en échec isolés ; **transactions** possibles entre étapes.
- Standard suffit : 20 KB < 256 KB et pas de réseau privé exigé (sinon Premium).
- ❌ Storage Queue : pas de FIFO garanti, pas de détection de doublons, pas de DLQ automatique. ❌ Service Bus Basic : pas de sessions ni de duplicate detection. ❌ Event Grid : pas d'ordre ni de doublons, c'est de la notification.

**D2 — Télémétrie → Azure Event Hubs Dedicated (ou Premium si le débit mesuré le permet) + endpoint Kafka + Capture vers ADLS Gen2.**
- 2 millions d'évts/s ≫ Standard (40 TU ≈ 40 000 évts/s en entrée) ; rétention 30 jours → Premium/Dedicated (Standard = 7 jours max). Dedicated : 90 jours, mono-tenant, débit le plus élevé. **Kafka** : les producteurs existants changent juste la chaîne de connexion. **Capture** (incluse en Premium/Dedicated) → archive Avro/Parquet dans ADLS ; Databricks lit via un consumer group dédié.
- ❌ Event Grid : pas de flux massif ni de rejeu. ❌ Service Bus : pas fait pour des millions d'évts/s, pas de rejeu. ❌ IoT Hub : seulement si on doit gérer les appareils ou envoyer des commandes cloud-to-device (non demandé).

**D3 — Bons scannés → Event Grid (événement système BlobCreated) → Azure Functions Flex Consumption avec intégration VNet.**
- Event Grid pousse l'événement en quasi temps réel ; **Flex Consumption** = scale à zéro, paiement à l'usage, **intégration VNet** pour joindre le private endpoint SQL.
- ❌ Functions Consumption (legacy) : pas d'intégration VNet. ❌ Premium : au moins une instance toujours facturée, inutile pour un trafic nul la nuit. ❌ Polling du conteneur par un trigger blob classique : latence plus élevée (Event Grid recommandé).

**D4 — API partenaires → Azure API Management Standard v2.**
- **Products + subscriptions** (clés), policy **rate-limit-by-key / quota-by-key** par partenaire, **versions** v1/v2, **developer portal**, SLA, et **connexion aux backends isolés dans un VNet** (intégration sortante) disponible en Standard v2.
- ❌ Consumption : pas de developer portal ni de VNet. ❌ Developer : pas de SLA. ❌ Basic v2 : pas d'accès aux backends en VNet. ❌ Premium : multi-région et self-hosted gateway non requis → surcoût. ❌ Front Door / Application Gateway seuls : routage et WAF, mais pas de clés, quotas, versions ni portail.

**D5 — Batch nocturne → Azure Batch, pool majoritairement Spot + petit socle dedicated, autoscale.**
- 50 000 tâches indépendantes et relançables = cas d'école Batch ; les tâches préemptées sont **remises en file automatiquement** ; le socle dedicated garantit la progression pour tenir les 4 h ; Spot = remise maximale.
- ❌ VMSS « maison » : il faudrait coder l'ordonnanceur et la reprise. ❌ Databricks : pas de Spark nécessaire, ce n'est pas une transformation de données. ❌ Container Apps jobs : envisageable pour quelques tâches, mais Batch est conçu pour ce parallélisme massif avec Spot.

**D6 — Sessions → Azure Managed Redis (tier Balanced, haute disponibilité activée).**
- Store en mémoire < 1 ms, pattern **session store**, zone redundant par défaut, Entra ID.
- ❌ Azure Cache for Redis : création bloquée pour les nouveaux clients depuis le 01/04/2026, retrait le 30/09/2028. ❌ Cosmos DB / SQL : latence plus élevée, coût. ❌ Sessions en mémoire locale (affinité ARR) : perdues au scale-in, pas partagées.

**D7 — Microservices → Azure Container Apps (plan Consumption, workload profile Dedicated si besoin de capacité réservée).**
- Kubernetes caché (aucune compétence K8s, un seul ops), **scale à zéro** via KEDA (déclencheur Service Bus pour le worker de facturation), **revisions + traffic splitting** pour le canary 10 %, Dapr en option.
- ❌ AKS : charge d'exploitation élevée, aucun besoin d'API Kubernetes. ❌ ACI : pas d'autoscale ni de révisions. ❌ App Service : pas de scale à zéro, moins adapté à un worker piloté par file.

**D8 — Configuration et déploiement → App Configuration (labels par environnement + feature flags avec filtre de ciblage) + Key Vault references + managed identities ; Bicep déployé en deployment stack (`denyDelete`) par GitHub Actions avec workload identity federation.**
- Feature flags → activation par groupe de partenaires sans redéploiement ; Key Vault pour les secrets, lus par **managed identity** → aucun secret dans le code ; **deployment stack** avec deny settings → protection contre les suppressions, et nettoyage contrôlé via `actionOnUnmanage` ; **template specs** si les modèles doivent être partagés avec d'autres équipes.
- ❌ App settings par app : pas de partage ni de feature flags. ❌ Secrets dans App Configuration en clair : ce n'est pas un coffre. ❌ Resource locks seuls : pas de gestion du cycle de vie. ❌ Azure Blueprints : retiré le 31/01/2027.

</details>

## Questions d'entraînement

**Q1.** *[Recommend a container-based solution]*
A company is moving 12 containerized services to Azure. The security team requires deny-by-default network traffic between the services, enforced at the platform level. The operations team has strong Kubernetes experience and wants to use Helm charts and CNCF operators. Which service should you recommend?
A. Azure Container Apps
B. Azure Kubernetes Service (AKS)
C. Azure Container Instances
D. Azure App Service (Web App for Containers)

<details><summary>Réponse</summary>

**B. AKS.** Les **network policies** Kubernetes (deny-by-default entre composants colocalisés) sont une fonctionnalité réservée à AKS selon le guide « Choose an Azure container service » ; Helm et les opérateurs exigent l'**API Kubernetes**, et l'équipe a les compétences.
- A : Container Apps cache l'API Kubernetes et le trafic intra-environnement n'est pas restreint.
- C : ACI n'a ni orchestration ni network policies.
- D : App Service ne donne aucun accès Kubernetes.
</details>

**Q2.** *[Recommend a serverless-based solution]*
You are designing a Python function app triggered by Service Bus messages. Traffic is unpredictable and often zero for hours. The functions must query an Azure SQL database reachable only through a private endpoint. You need to minimize costs. Which hosting option should you recommend?
A. Consumption plan
B. Flex Consumption plan
C. Premium plan
D. Dedicated (App Service) plan with Always On

<details><summary>Réponse</summary>

**B. Flex Consumption.** Serverless (scale à zéro, paiement à l'usage) **et** intégration VNet sortante → accès au private endpoint. Python = Linux, et Flex est Linux.
- A : Consumption n'a pas d'intégration VNet et sa version Linux est retirée (fin le 30/09/2028).
- C : Premium fait du VNet mais facture au moins une instance en permanence → pas le coût minimal.
- D : Dedicated facture le plan 24/7.
</details>

**Q3.** *[Recommend a messaging architecture]* — **Select TWO.**
An application currently uses Azure Storage queues. New requirements arrive. Which TWO requirements force a move to Azure Service Bus?
A. Messages for the same customer must be processed in strict order.
B. The queue must store up to 500 GB of messages.
C. Messages resent by the producer within 10 minutes must be discarded automatically.
D. You need server-side logs of all transactions executed against the queue.
E. Message payloads are up to 40 KB.

<details><summary>Réponse</summary>

**A et C.** FIFO garanti = **sessions** Service Bus ; élimination automatique des doublons = **duplicate detection** (fenêtre configurable). Storage Queue ne fait ni l'un ni l'autre.
- B : 500 GB dépasse la limite Service Bus (80 GB) → c'est justement un argument **pour** Storage Queue.
- D : le journal serveur des transactions est une capacité de **Storage Queue**, pas de Service Bus.
- E : 40 KB tient dans les 64 KB d'une Storage Queue (48 KB en Base64).
</details>

**Q4.** *[Recommend an event-driven architecture]*
When a new image is uploaded to a Blob Storage container, a thumbnail must be generated within seconds. Uploads are sporadic. You need the lowest cost and the least custom code for detecting new blobs. What should you use to trigger the processing?
A. Azure Event Hubs with Capture
B. Azure Event Grid system topic for the storage account (BlobCreated)
C. Azure Service Bus topic with a subscription filter
D. A timer-triggered function that lists the container every minute

<details><summary>Réponse</summary>

**B. Event Grid.** Événement **discret** émis nativement par le compte Storage, livré en push, facturé à l'opération, filtrable par préfixe/suffixe.
- A : Event Hubs sert au streaming haut débit, pas à réagir à un événement de ressource ; il faudrait un producteur.
- C : Service Bus n'est pas alimenté nativement par Blob Storage ; il faudrait coder l'émission.
- D : polling = latence, coût et code inutiles.
</details>

**Q5.** *[Recommend an event-driven architecture]*
You need to ingest clickstream data at about 20,000 events per second. Existing producers use Apache Kafka clients. Data must be replayable for 30 days and archived automatically to ADLS Gen2 without extra cost for the archiving feature. You need to minimize costs. Which Event Hubs tier should you recommend?
A. Basic
B. Standard
C. Premium
D. Dedicated

<details><summary>Réponse</summary>

**C. Premium.** Rétention 30 jours → Premium ou Dedicated (Standard = 7 jours max) ; Kafka supporté ; **Capture incluse** en Premium. 20 000 évts/s n'exige pas un cluster Dedicated → Premium est le moins cher qui couvre tout.
- A : Basic = 1 jour de rétention, pas de Kafka, pas de Capture.
- B : Standard = 7 jours max et Capture payante.
- D : Dedicated convient techniquement mais coûte beaucoup plus cher.
</details>

**Q6.** *[Recommend a solution for API integration]*
A company must publish APIs through gateways in West Europe and East US managed as a single API Management instance. Some APIs must also be served from a gateway running in the on-premises datacenter. Which tier should you recommend?
A. Standard v2
B. Premium v2
C. Premium (classic)
D. Developer

<details><summary>Réponse</summary>

**C. Premium (classique).** C'est le seul tier qui offre à la fois le **déploiement multi-région** et le **self-hosted gateway** en production.
- A : Standard v2 = une région, pas de self-hosted gateway.
- B : Premium v2 apporte l'injection VNet et les zones, mais **ni multi-région ni self-hosted gateway**.
- D : Developer supporte un self-hosted gateway (1 nœud) mais n'a **pas de SLA** et pas de multi-région.
</details>

**Q7–Q9 — Série oui/non.** *[Recommend a messaging architecture]*
*Goal:* An order-processing system receives 15-KB order messages. Messages for the same customer must be processed in order, duplicates sent within 5 minutes must be discarded, and failed messages must be set aside automatically. You need to minimize cost.

**Q7.** Solution: You use an Azure Storage queue and set a 5-minute visibility timeout. Does this meet the goal?
A. Yes  B. No

<details><summary>Réponse</summary>

**B. Non.** Le visibility timeout gère la reprise après crash, pas l'ordre ni les doublons ; Storage Queue n'a ni FIFO garanti, ni duplicate detection, ni dead-letter automatique.
</details>

**Q8.** Solution: You use an Azure Service Bus Standard queue with sessions enabled (SessionId = customer ID) and duplicate detection with a 5-minute window. Does this meet the goal?
A. Yes  B. No

<details><summary>Réponse</summary>

**A. Oui.** Sessions → FIFO par client ; duplicate detection → doublons écartés ; la **dead-letter queue** est native. Standard suffit (15 KB < 256 KB, pas de réseau privé exigé) → coût minimal. Basic ne conviendrait pas (pas de sessions ni de duplicate detection).
</details>

**Q9.** Solution: You use an Azure Event Grid custom topic with dead-lettering to a storage account. Does this meet the goal?
A. Yes  B. No

<details><summary>Réponse</summary>

**B. Non.** Event Grid a bien du dead-lettering, mais **aucune garantie d'ordre** et **aucune détection de doublons** : c'est un routeur d'événements, pas un broker de messages transactionnels.
</details>

**Q10. Associer chaque exigence à un service** (chaque service est utilisé une fois au plus). *[Recommend a serverless-based solution / Recommend a compute solution for batch processing / Recommend an application configuration management solution]*

| Exigence | Services proposés |
|---|---|
| 1. Code-first orchestration that fans out 500 parallel calls and aggregates the results | Azure Logic Apps Standard |
| 2. EDI/B2B workflow with 1,400+ connectors that must reach systems in a VNet | Power Automate |
| 3. A finance user builds a SharePoint approval flow without IT | Durable Functions |
| 4. Enable a new checkout page for 5 % of users without redeploying | Azure Container Apps jobs |
| 5. Containerized nightly job, scale to zero between runs, no cluster to manage | Azure App Configuration feature flags |
| | Azure Batch |

<details><summary>Réponse</summary>

- 1 → **Durable Functions** : orchestration en code, pattern fan-out/fan-in.
- 2 → **Logic Apps Standard** : designer + connecteurs + Enterprise Integration Pack, single-tenant avec intégration VNet (Consumption n'en a pas).
- 3 → **Power Automate** : outil des utilisateurs métier, sans IT.
- 4 → **App Configuration feature flags** : filtre de ciblage en pourcentage, activation sans redéploiement.
- 5 → **Container Apps jobs** : job planifié conteneurisé, scale à zéro, Kubernetes caché.
- **Azure Batch** est le leurre : surdimensionné pour un seul job nocturne, il vise le parallélisme massif/HPC.
</details>

**Q11.** *[Recommend a caching solution for applications]*
In 2027, you are designing a new e-commerce platform deployed in two Azure regions (active-active). User sessions and carts must be stored in an in-memory cache that replicates writes in both directions between the regions. What should you recommend?
A. Azure Cache for Redis Premium with passive geo-replication
B. Azure Cache for Redis Enterprise with active geo-replication
C. Azure Managed Redis (Balanced tier) with active geo-replication
D. Azure Front Door caching

<details><summary>Réponse</summary>

**C. Azure Managed Redis avec active geo-replication** (disponible en Memory Optimized, Balanced, Compute Optimized ; pas en Flash Optimized ni en B0/B1) : actif-actif, écritures dans les deux régions.
- A : geo-replication **passive** (un seul primaire en écriture) et service en retrait (création bloquée pour les nouveaux clients depuis le 01/04/2026).
- B : Enterprise/Enterprise Flash retirés le 31/03/2027.
- D : Front Door met en cache du contenu HTTP en périphérie, pas un état de session applicatif.
</details>

**Q12.** *[Recommend an automated deployment solution for applications]*
A platform team deploys shared networking and monitoring resources with Bicep across several subscriptions. Application teams must not be able to delete or modify these resources, and resources removed from the Bicep file must be deleted automatically at the next deployment. You need to minimize administrative effort. What should you use?
A. Template specs
B. Azure Blueprints
C. Deployment stacks with deny settings set to denyWriteAndDelete and actionOnUnmanage set to deleteResources
D. Resource locks (CanNotDelete) applied by an Azure Policy

<details><summary>Réponse</summary>

**C. Deployment stacks.** Ils gèrent les ressources comme une unité : les **deny settings** bloquent modification/suppression (avec exceptions possibles pour le pipeline) et **actionOnUnmanage** supprime automatiquement ce qui sort du template.
- A : Template specs stockent et partagent des modèles versionnés, mais ne protègent ni ne nettoient rien.
- B : Azure Blueprints est retiré le 31/01/2027 ; Microsoft recommande deployment stacks + template specs à la place.
- D : les locks protègent contre la suppression mais ne gèrent pas le cycle de vie (aucune suppression automatique) et bloquent aussi le pipeline.
</details>

## Auto-test
1. Des commandes doivent être traitées exactement dans l'ordre par client, sans doublon, avec mise à l'écart des messages en échec.
<details><summary>Réponse</summary><b>Service Bus</b> Standard ou Premium (sessions pour le FIFO, duplicate detection, dead-letter queue). Basic ne convient pas.</details>

2. 2 millions d'événements/s de capteurs doivent être ingérés, conservés quelques jours et lus par Databricks, avec archive brute dans ADLS.
<details><summary>Réponse</summary><b>Event Hubs Premium ou Dedicated</b> (Standard plafonne à 40 TU ≈ 40 000 évts/s) + <b>Capture</b> vers ADLS Gen2.</details>

3. Une équipe veut héberger 20 microservices conteneurisés, scale à zéro la nuit, sans compétence Kubernetes.
<details><summary>Réponse</summary><b>Azure Container Apps</b>.</details>

4. Des API doivent être exposées depuis une gateway installée dans le datacenter on-prem et gérées depuis Azure.
<details><summary>Réponse</summary><b>API Management Premium</b> (classique) + <b>self-hosted gateway</b> (Developer seulement hors production, 1 nœud).</details>

5. Activer progressivement une nouvelle fonctionnalité pour certains utilisateurs sans redéployer.
<details><summary>Réponse</summary><b>Feature flags</b> d'<b>Azure App Configuration</b>.</details>

## Sources
- AZ-305 study guide (skills measured as of April 17, 2026) : https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305
- Choose an Azure compute service : https://learn.microsoft.com/en-us/azure/architecture/guide/technology-choices/compute-decision-tree
- Choose an Azure container service : https://learn.microsoft.com/en-us/azure/architecture/guide/choose-azure-container-service
- Azure Functions scale and hosting : https://learn.microsoft.com/en-us/azure/azure-functions/functions-scale
- Integration and automation platform options (Functions, Logic Apps, Power Automate, WebJobs) : https://learn.microsoft.com/en-us/azure/azure-functions/functions-compare-logic-apps-ms-flow-webjobs
- Differences between Standard and Consumption logic apps : https://learn.microsoft.com/en-us/azure/logic-apps/single-tenant-overview-compare
- Run Batch workloads on Spot VMs : https://learn.microsoft.com/en-us/azure/batch/batch-spot-vms
- Compare Storage queues and Service Bus queues : https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-azure-and-service-bus-queues-compared-contrasted
- Introduction to Azure Queue Storage : https://learn.microsoft.com/en-us/azure/storage/queues/storage-queues-introduction
- Service Bus Premium messaging : https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-premium-messaging
- Compare messaging services (Event Grid, Event Hubs, Service Bus) : https://learn.microsoft.com/en-us/azure/service-bus-messaging/compare-messaging-services
- Event Hubs quotas and limits : https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-quotas
- Choose the right Event Grid tier : https://learn.microsoft.com/en-us/azure/event-grid/choose-right-tier
- App Service plans (tiers, isolation, Managed Instance) : https://learn.microsoft.com/en-us/azure/app-service/overview-hosting-plans
- App Service limits (instances, slots, autoscale, SLA) : https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits
- Trusted Launch for Azure VMs : https://learn.microsoft.com/en-us/azure/virtual-machines/trusted-launch
- Azure confidential VMs : https://learn.microsoft.com/en-us/azure/confidential-computing/confidential-vm-overview
- API Management feature comparison by tier : https://learn.microsoft.com/en-us/azure/api-management/api-management-features
- What is Azure Managed Redis? : https://learn.microsoft.com/en-us/azure/redis/overview
- Azure Cache for Redis retirement FAQ : https://learn.microsoft.com/en-us/azure/azure-cache-for-redis/retirement-faq
- What's new in Azure Cache for Redis (creation block update, July 2026) : https://learn.microsoft.com/en-us/azure/azure-cache-for-redis/cache-whats-new
- Azure Front Door (classic) retirement FAQ : https://learn.microsoft.com/en-us/azure/frontdoor/classic-retirement-faq
- Azure Front Door vs Azure CDN comparison : https://learn.microsoft.com/en-us/azure/frontdoor/front-door-cdn-comparison
- Deployment stacks (Bicep) : https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/deployment-stacks
- Azure Blueprints overview (retirement notice) : https://learn.microsoft.com/en-us/azure/governance/blueprints/overview
- Azure Spring Apps retirement announcement : https://learn.microsoft.com/en-us/azure/spring-apps/basic-standard/retirement-announcement
