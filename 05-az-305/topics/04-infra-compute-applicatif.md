# Infrastructure : compute et architecture applicative — partie du domaine 30–35 %
> AZ-305 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-04)

> Guide d'étude vérifié le 20/12/2026 : compétences toujours **« as of April 17, 2026 »** (page mise à jour le 30/11/2026, aucun changement sur ce domaine). Objectifs couverts ici : *Design compute solutions* (5 puces) + *Design an application architecture* (6 puces).

## Le principe
- **En une phrase :** choisir le service le plus managé qui couvre la contrainte écrite dans l'énoncé, puis le tier le moins cher qui la satisfait.
- **L'image à retenir :** une boîte à outils. On ne sort pas la grue (AKS, Premium, Dedicated) pour planter un clou ; mais un mot précis de l'énoncé (« network policies », « multi-région », « FIFO ») réclame l'outil spécialisé.
- **La question à se poser à l'examen :** quel mot de l'énoncé élimine les options plus simples (VNet, FIFO, API Kubernetes, multi-région, rétention > 7 jours) ? Sans ce mot, la réponse la plus managée et la moins chère gagne.

### Arbre de décision
- Si « lift and shift », « no code changes » → **Virtual Machines**, ou **Azure VMware Solution** si VMware (rehost sans conversion ni refonte).
- Si conteneurs + « Kubernetes API », Helm ou network policies → **AKS** (seul à exposer Kubernetes complet).
- Si conteneurs + « minimize administration » ou « scale to zero » → **Container Apps** (Kubernetes caché, KEDA intégré).
- Si code événementiel + VNet + coût minimal → Functions **Flex Consumption** (scale à zéro avec intégration VNet).
- Si « no cold start », « always warm » → Functions **Premium** (instances pré-chauffées en permanence).
- Si workflow, connecteurs, B2B/EDI → **Logic Apps**, **Standard** si VNet (designer et 1 400 connecteurs).
- Si milliers de tâches parallèles, HPC, rendu → **Azure Batch** + Spot (ordonnanceur fourni, requeue automatique).
- Si FIFO, doublons, transactions, dead-letter → **Service Bus** Standard (sessions et duplicate detection natives).
- Si « react to blob created » → **Event Grid** system topic (événement discret poussé nativement).
- Si millions d'événements/s, Kafka, rejeu → **Event Hubs**, Premium si rétention > 7 jours (flux partitionné et conservé).
- Si clés, quotas, versions, portail développeur → **API Management**, Premium classique si multi-région (Front Door ne gère pas d'API).
- Si paramètre partagé → **App Configuration** ; si secret → **Key Vault** (App Configuration n'est pas un coffre).
- Si « prevent deletion of deployed resources » → **Deployment stacks** (deny settings et nettoyage du cycle de vie).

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

### 1. Spécifier le compute selon la charge
- L'arbre Microsoft « Choose an Azure compute service » a deux entrées. **Migrate** : lift and shift → VM (AVS si VMware), petite refonte web → App Service. **Build new** : contrôle total → VM, HPC → Batch, événementiel → Functions, web → App Service, conteneurs → ACI, AKS, ARO ou Container Apps.
- Le résultat est un **point de départ** ; l'arbitrage central est **contrôle contre effort d'exploitation** (élevé pour VM et AKS, faible pour App Service et Container Apps, très faible pour Functions et ACI).
- **Aucune plateforme n'est multi-région seule** : plusieurs déploiements régionaux + **Front Door** ou **Traffic Manager**.
- App Service : **Standard** minimum pour autoscale et slots, **Premium v2 à v4** (≥ 2 instances) pour les zones, **Isolated v2 (ASE v3)** pour l'isolation réseau mono-client. Les apps d'un plan scalent ensemble : une app gourmande va dans son propre plan.

Détail (tableaux officiels, limites d'échelle, tiers App Service) : [Choisir le compute](04-infra-compute-applicatif/01-compute.md).

### 2. Solutions à base de VM
- Coût : interruptible → **Spot** (sans SLA, préavis 30 s) ; charge stable → **Reservations** ou **Savings plan for compute** ; licences existantes → **Azure Hybrid Benefit**.
- Échelle et isolation : scale-out et zones → **VMSS Flexible** ; serveur physique dédié → **Dedicated Host** ; VMware conservé → **Azure VMware Solution** ; image dorée répliquée → **Image Builder + Azure Compute Gallery** ; RDP/SSH sans IP publique → **Bastion**.
- Sécurité : démarrage protégé contre bootkits → **Trusted Launch** (Gen2, défaut, gratuit).
- Données en cours d'utilisation protégées contre l'hôte et l'opérateur → **confidential VMs** (AMD SEV-SNP / Intel TDX). Limites : pas d'ASR, pas d'accelerated networking, Backup en préversion.

Détail (familles, éviction, Flexible vs Uniform, Dedicated Host, AVS) : [Solutions à base de VM](04-infra-compute-applicatif/02-vm.md).

### 3. Conteneurs : AKS, Container Apps, ACI
- **AKS** : API Kubernetes, network policies deny-by-default, plusieurs workloads isolés par namespaces. **AKS Automatic** garde l'API mais réduit l'exploitation.
- **Container Apps** : Kubernetes caché, scale à zéro (KEDA), révisions et traffic splitting, jobs, Dapr ; l'**environnement** est la frontière de sécurité.
- **ACI** : un groupe de conteneurs sans orchestration ni autoscale (burst, tâche isolée). **ARO** : client déjà investi dans OpenShift. **Web App for Containers** : client App Service.
- Registre : **ACR** (géo-réplication et private link en Premium). **Azure Spring Apps** est en retrait (fin le 31/03/2028) → Container Apps.

Détail (tableau comparatif, tiers AKS, virtual nodes) : [Choisir le compute](04-infra-compute-applicatif/01-compute.md).

### 4. Serverless
- **Flex Consumption** = défaut : scale à zéro, VNet, 1 000 instances, Linux. **Premium** = pas de cold start, au moins une instance facturée. **Dedicated** = plan App Service déjà payé ou ASE. **Container Apps** = Functions conteneurisées, GPU.
- **Consumption** = legacy, réservé aux dépendances Windows (timeout 5 / 10 min, pas de VNet).
- **Linux Consumption** est en fin de vie : plus de nouvelles fonctionnalités ni versions de langage, arrêt le **30/09/2028** → migrer vers Flex Consumption. Windows Consumption n'est pas concerné.
- Une fonction **HTTP** répond en **230 s** maximum, quel que soit le plan → au-delà, **Durable Functions** (202 + polling).
- **Durable Functions** = orchestration en code ; **Logic Apps** = designer et connecteurs (**Standard** pour VNet et résidence des données) ; **Power Automate** = utilisateurs métier ; **WebJobs** = cas résiduel.

Détail (plans, réseau, facturation, Logic Apps Consumption vs Standard) : [Serverless](04-infra-compute-applicatif/03-serverless.md).

### 5. Traitement batch
- Milliers de tâches indépendantes → **Azure Batch** + nœuds Spot (socle dedicated si échéance) ; Slurm ou PBS à garder → **CycleCloud** ; Spark → **Databricks jobs** ; conteneur planifié ou déclenché par une file → **Container Apps jobs** ; copie de données → **Data Factory**.
- Spot dans Batch : tâches remises en file automatiquement, checkpointing à coder, mauvais choix pour les jobs MPI longs. Les VM low-priority sont retirées depuis le 30/09/2025 → Spot.

Détail : [Traitement batch](04-infra-compute-applicatif/04-batch.md).

### 6. Messagerie : Service Bus ou Storage Queue
- **Service Bus** dès que l'énoncé cite **ordre, doublons, transactions, pub/sub, dead-letter ou message > 64 Ko**.
- **Storage Queue** pour une **file > 80 Go**, un **journal serveur** des transactions, la **progression** stockée dans le message, ou le coût minimal.
- Tiers Service Bus : **Basic** = files seules ; **Standard** = + topics, sessions, transactions, duplicate detection ; **Premium** = messaging units dédiées, 100 Mo, VNet, geo-replication.

Détail (tableau comparatif, tailles, TTL, modes de réception) : [Messagerie](04-infra-compute-applicatif/05-messagerie.md).

### 7. Architecture événementielle : Event Grid, Event Hubs, Service Bus
- **Event** = notification légère, **stream** = série continue analysable, **message** = commande avec contrat. Les trois se combinent.
- **Event Hubs** : Standard plafonne à 40 TU ≈ 40 000 événements/s et 7 jours ; **Premium / Dedicated** pour des millions d'événements/s, 90 jours, Capture incluse. Kafka partout sauf Basic. Gestion d'appareils → **IoT Hub**.
- **Event Grid** : **Basic** = événements système Azure en push (system topics), ≤ 5 Mo/s ; **Standard** (namespaces) = MQTT, pull HTTP, 7 jours de rétention.

Détail (quotas par tier, Capture) : [Messagerie](04-infra-compute-applicatif/05-messagerie.md).

### 8. Intégration d'API : API Management
- APIM = **policies** (rate-limit, quota, validate-jwt, cache), **products + subscriptions** (clés), **developer portal**, **versions** (cassantes) et **revisions** (non cassantes).
- Tier : **Consumption** (serverless, ni portail ni VNet) ; **Developer** (pas de SLA) ; **Standard v2** (backends dans un VNet) ; **Premium / Premium v2** (gateway injectée dans le VNet, zones) ; **Premium classique** seul pour le multi-région et le self-hosted gateway.
- APIM gère les API ; **Front Door** = entrée mondiale L7, CDN, WAF ; **Application Gateway** = load balancer régional L7. Schéma type : Front Door → APIM → backends.

Détail (tableau des tiers, intégration vs injection VNet) : [Intégration d'API et cache](04-infra-compute-applicatif/06-api-cache.md).

### 9. Cache
- Cache applicatif et sessions → **Azure Managed Redis** (Memory Optimized, Balanced, Compute Optimized, Flash Optimized) ; actif-actif multi-région → **active geo-replication** (pas en Flash Optimized ni B0/B1).
- **Azure Cache for Redis** est en retrait : Enterprise le 31/03/2027, Basic/Standard/Premium le 30/09/2028.
- Contenu statique pour des utilisateurs mondiaux → **Front Door Standard/Premium** ; Front Door classic et CDN classic disparaissent en 2027. Réponses d'API → policy de cache **APIM**.

Détail (tiers, patterns cache-aside et session store) : [Intégration d'API et cache](04-infra-compute-applicatif/06-api-cache.md).

### 10. Configuration applicative
- Paramètres partagés par plusieurs apps, par environnement (labels), rafraîchis à chaud → **App Configuration** ; configuration figée d'une release → **snapshot**.
- Activation progressive sans redéployer → **feature flags** (Targeting, Time Window).
- Secrets et certificats → **Key Vault**, exposés par **Key Vault references** ; accès sans secret → **identité managée** + RBAC.

Détail : [Configuration applicative](04-infra-compute-applicatif/07-configuration.md).

### 11. Déploiement automatisé
- IaC : **Bicep** (natif Azure) ou **Terraform** (multi-cloud). Partager des modèles versionnés avec RBAC → **template specs**.
- Gérer un ensemble de ressources comme une unité, bloquer les suppressions, nettoyer → **deployment stacks** (Azure Blueprints : retrait le 31/01/2027).
- Sans interruption : **deployment slots** (App Service, Functions) ; canary sur conteneurs → **révisions Container Apps** ; flotte AKS → **GitOps Flux**.
- Pipelines **GitHub Actions** ou **Azure Pipelines** en **OIDC** (workload identity federation). **Azure Deployment Environments** : retrait le 22/02/2027.

Détail : [Déploiement automatisé](04-infra-compute-applicatif/08-deploiement.md).

### 12. Autres mots-clés de contrainte → réponse
Complète l'arbre de décision du principe.

| Mot-clé dans l'énoncé | Réponse probable |
|---|---|
| « run a single container », « on demand », « no orchestration » | Azure Container Instances |
| « OpenShift » | Azure Red Hat OpenShift |
| « stateful orchestration », « fan-out/fan-in », « human approval » en code | Durable Functions |
| « business users » | Power Automate |
| « existing Slurm/PBS scheduler » | Azure CycleCloud |
| « interruptible », « lowest cost » | Spot VMs |
| « hardware isolation », « control maintenance » | Azure Dedicated Host |
| « message > 256 KB » | Service Bus **Premium** |
| « queue > 80 GB », « transaction log », « simple and cheap » | Storage Queue |
| « MQTT », « pull delivery » | Event Grid **Standard** (namespace) |
| « retention 30–90 days » Event Hubs | Premium / Dedicated |
| « on-premises API gateway » | APIM **Premium** + self-hosted gateway |
| « session state », « in-memory cache » | Azure Managed Redis |
| « static content », « global users » | Front Door Standard/Premium |
| « feature toggle », « without redeploying » | App Configuration feature flags |
| « share templates across the organization » | Template specs |
| « multi-cloud IaC » | Terraform |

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
  Trois degrés de Kubernetes, du plus visible au plus absent : on descend tant que l'énoncé n'exige pas l'API.
- **« Functions code, Logic Apps connecte, Power Automate délègue au métier. »**
  Le développeur écrit, l'intégrateur assemble, l'utilisateur métier automatise sans IT.
- **« Service Bus = la banque, Storage Queue = la boîte aux lettres. »**
  La banque garantit ordre, unicité, transactions et réclamations (dead-letter) ; la boîte aux lettres est simple, énorme et bon marché.
- **« Grid = Gâchette, Hubs = Hydrant, Bus = Bon de commande. »**
  Un événement discret déclenche ; un flux massif coule en continu ; un message métier engage producteur et consommateur.
- **« Flex d'abord, Premium au chaud, Consumption au musée. »**
  Flex Consumption est le défaut serverless ; Premium sert à éviter le cold start ; Consumption ne reste que pour Windows legacy.
- **« Le Premium classique est le seul globe-trotteur d'APIM. »**
  Multi-région et self-hosted gateway exigent le Premium classique ; Premium v2 reste dans une seule région.
- **« Trusted Launch garde la porte, confidential VM garde la pièce. »**
  Trusted Launch protège le démarrage (Secure Boot, vTPM) ; la confidential VM chiffre la mémoire en cours d'utilisation face à l'hôte.
- **« Stack protège, Spec partage. »**
  Le deployment stack verrouille et nettoie les ressources déployées ; le template spec distribue un modèle versionné par RBAC.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 3 à 16 | Hôtes Azure VMware Solution par cluster (minimum 3) | — |
| 6 | Nœuds minimum d'un AKS de production (3 système + 3 utilisateur) et d'ARO (3 maîtres + 3 workers) | 3 + 3 |
| 3 / 10 / 30 / 100 | Instances max App Service : Basic / Standard / Premium v3-v4 / Isolated v2 | Chaque tier multiplie environ par 3 |
| 5 / 20 | Slots App Service : Standard / Premium et Isolated (Basic : aucun) | — |
| 1 000 | VM max dans un scale set Flexible ; Uniform : 100 par placement group, 1 000 avec `singlePlacementGroup=false` (600 avec image custom) | — |
| 30 s | Préavis d'éviction d'une Spot VM (Scheduled Events) | Une demi-minute pour sauver son travail |
| 35 jours | Fenêtre de Maintenance Control d'un Dedicated Host | — |
| 1 000 | Instances max Functions Flex Consumption (par groupe de fonctions) | — |
| 512 Mo / 2 Go / 4 Go | Tailles d'instance Flex Consumption | — |
| 5 / 10 min | Timeout Consumption par défaut / maximum (autres plans : 30 min / illimité) | — |
| 230 s | Réponse maximale d'une fonction HTTP, tous plans (idle timeout du load balancer) | — |
| 30/09/2028 | Arrêt du plan Linux Consumption | Même date que Redis Basic/Standard/Premium |
| 1 400+ | Connecteurs Logic Apps | — |
| 30/09/2025 | Retrait des VM low-priority de Batch (remplacées par Spot) | — |
| 64 Ko | Message Storage Queue (48 Ko en Base64) | — |
| 7 jours | TTL par défaut d'un message Storage Queue (infini possible) | — |
| 256 Ko / 100 Mo | Message Service Bus Standard / Premium (1 Mo par défaut en Premium) | 64 – 256 – 100 en montant de gamme |
| 80 Go | Taille max d'une file Service Bus | Au-delà → Storage Queue |
| 1 / 7 / 90 jours | Rétention Event Hubs Basic / Standard / Premium-Dedicated | — |
| 1 Mo/s ou 1 000 évts/s | Entrée d'une throughput unit Event Hubs | — |
| 40 TU | Plafond Event Hubs Standard ≈ 40 000 événements/s | — |
| 20 Mo | Taille d'événement Event Hubs Dedicated (1 Mo en Standard/Premium) | — |
| 5 Mo/s / 1 jour | Débit et rétention Event Grid Basic (Standard : 40 Mo/s, 7 jours) | — |
| 12 / 30 | Unités max APIM : par région en Premium classique / Premium v2 | — |
| 10 Mo à 5 Go | Cache intégré APIM, du Developer au Premium (aucun en Consumption) | — |
| 01/04/2026 | Création bloquée d'Azure Cache for Redis (Enterprise ; Basic/Standard/Premium pour les nouveaux clients) | — |
| 31/03/2027 | Retrait d'Azure Cache for Redis Enterprise et de Front Door (classic) | — |
| 30/09/2027 | Retrait d'Azure CDN Standard from Microsoft (classic) | — |
| 30/09/2028 | Retrait d'Azure Cache for Redis Basic/Standard/Premium | — |
| 31/03/2028 | Fin d'Azure Spring Apps | — |
| 31/01/2027 | Retrait d'Azure Blueprints | — |
| 22/02/2027 | Retrait d'Azure Deployment Environments | — |
| 10 Ko | Taille max d'un key-value App Configuration | — |
| 24 h | Délai de reprise d'un secret par une Key Vault reference sans version | — |
| 5 | Principals exclus au maximum des deny settings d'un deployment stack | Utiliser des groupes |

## Pièges d'examen
- **ACI pour des microservices en production** avec scale, découverte de services, révisions : non → Container Apps (ACI n'a pas d'autoscale).
- **AKS quand on dit « minimiser l'administration »** et qu'aucun besoin Kubernetes n'est cité → Container Apps / App Service. Inverse : **Container Apps quand on exige des network policies deny-by-default** ou plusieurs workloads isolés → AKS.
- **Croire qu'une plateforme de compute est multi-région nativement** : il faut plusieurs déploiements + Front Door ou Traffic Manager.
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
- **Secret stocké dans App Configuration** : non → Key Vault, référencé par une Key Vault reference et lu par identité managée.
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
- ❌ App settings par app : pas de partage ni de feature flags. ❌ Secrets dans App Configuration en clair : ce n'est pas un coffre. ❌ Resource locks seuls : pas de gestion du cycle de vie. ❌ Azure Blueprints : retrait le 31/01/2027.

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
- A : Consumption n'a pas d'intégration VNet, et sa version Linux est en fin de vie (arrêt le 30/09/2028).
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
- B : Azure Blueprints est en retrait (31/01/2027) ; Microsoft recommande deployment stacks + template specs à la place.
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
