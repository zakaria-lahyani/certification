# Messagerie et architecture événementielle — AZ-305
> Fiche détaillée du sujet « Messagerie » de la mind map de [04 — Infrastructure : compute et architecture applicative](../04-infra-compute-applicatif.md). Domaine officiel : **Design infrastructure solutions (30–35 %)**, objectifs *Recommend a messaging architecture* et *Recommend an event-driven architecture*.

## L'essentiel en 5 lignes
- **Événement = notification légère, message = commande avec contrat** : Event Grid réagit, Event Hubs ingère des flux, Service Bus transporte des messages métier.
- **Service Bus** : FIFO par sessions, duplicate detection, transactions, dead-letter ; **Standard** minimum pour ces fonctions, **Premium** pour VNet et messages jusqu'à **100 Mo**.
- **Storage Queue** : file simple et peu chère, **64 Ko** par message, capacité du compte ; choisie au-delà de **80 Go** ou pour un journal serveur.
- **Event Hubs** : millions d'événements/s, ordre par partition, Kafka, rétention **1 / 7 / 90** jours ; Standard plafonne à **40 TU**, soit 40 000 événements/s.
- **Event Grid Basic** pour les événements système Azure en push ; **Standard** (namespaces) pour MQTT, pull HTTP et rétention de **7 jours**.

## Événements ou messages : le cadre

| Critère | **Event Grid** | **Event Hubs** | **Service Bus** |
|---|---|---|---|
| Rôle | Routage **réactif** d'événements | **Streaming** et ingestion big data | Messagerie **transactionnelle** d'entreprise |
| Modèle | Événement discret (« un blob a été créé ») | Flux d'événements ordonné dans le temps | Message à forte valeur |
| Garantie | At least once | At least once | At least once (ordre et *exactly once* possibles avec sessions) |
| Débit | Serverless, automatique | **Millions d'événements/s** | Livraison asynchrone fiable |
| Scaling | Automatique | Throughput / processing / capacity units | Messaging units (Premium) |
| Protocoles | **MQTT**, HTTP | AMQP, **Kafka**, HTTP | AMQP, HTTP |
| Pub/sub | Oui | Oui (consumer groups) | Oui (topics/subscriptions) |
| Ordre | **Aucun** | **Par partition** | **FIFO** (sessions) |
| Transactions / doublons | Non / Non | Non / Non | **Oui / Oui** |
| Dead-letter | Oui | Non | Oui |
| Capture / rejeu | Non | **Oui** (Capture) | Non |
| Exemple | Blob créé → Function ; événements de ressources | Télémétrie, clickstream → Databricks / Stream Analytics | Commande, paiement, workflow |

Les trois se **combinent** : un site e-commerce utilise Service Bus pour les commandes, Event Hubs pour la télémétrie du site et Event Grid pour réagir à « colis expédié ». Event Grid peut aussi réagir aux événements des deux autres (pipeline d'événements).

## Service Bus : le broker d'entreprise
Broker de messages **d'entreprise** entièrement managé : files (point à point) et **topics** (publish/subscribe), protocole **AMQP 1.0** (standard ISO/IEC), HTTP/REST.

### Fonctionnalités avancées

| Fonctionnalité | Rôle |
|---|---|
| **Sessions** | FIFO garanti par groupe logique (SessionId = ID client) ; pattern request-response ; état de session |
| **Duplicate detection** | Écarte les doublons sur le **MessageId** dans une fenêtre configurée côté entité |
| **Transactions** | Plusieurs opérations atomiques sur une entité (recevoir, publier le résultat, régler le message) |
| **Dead-letter queue** | Sous-file `$DeadLetterQueue` : messages non traitables ou dont le **TTL** a expiré |
| **Topics + filtres/actions** | Chaque subscription reçoit une copie des messages qui passent ses règles |
| **Scheduled delivery** | Message disponible à une date donnée |
| **Message deferral** | Mettre de côté un message pour plus tard |
| **Autoforwarding** | Chaîner une file ou subscription vers une autre entité du même namespace |
| **Auto-delete on idle** | Suppression d'une file inactive (minimum **5 minutes**) |
| **Geo-Replication** | Réplication métadonnées **et données** vers une ou plusieurs régions secondaires, promotion quasi instantanée (Premium) |

TTL par défaut d'un message : `TimeSpan.MaxValue` (pas d'expiration), configurable par file ou par message.

Modes de réception : **PeekLock** (défaut, at-least-once, verrou de **30 s** renouvelable) ou **ReceiveAndDelete** (at-most-once, moins d'opérations). Réception en **long polling** (pull qui attend un message), API push dans les SDK .NET, Java, JavaScript, Go.

### Tiers

| Tier | Capacités |
|---|---|
| **Basic** | **Files uniquement** : pas de topics, sessions, transactions ni duplicate detection |
| **Standard** | + topics/subscriptions, sessions, transactions, duplicate detection ; capacité **partagée**, paiement à l'opération ; messages **256 Ko** ; files 1 à 5 Go (× 16 partitions = **80 Go**) ; JMS 1.1 (files) |
| **Premium** | **Messaging units** dédiées (1, 2, 4, 8 ou 16 par namespace), performance prévisible, messages **1 Mo** par défaut et jusqu'à **100 Mo** (AMQP ; HTTP limité à 1 Mo), **VNet / Private Link**, service endpoints, **Geo-Replication**, **CMK**, **JMS 2.0** |

- Dimensionnement Premium : démarrer à 1 ou 2 MU ; **scale up** si CPU > 75 % ou mémoire > 60 %, **scale down** si CPU < 25 %. Facturation horaire sur le maximum de MU de l'heure.
- Migration Basic → Premium : en passant par Standard.
- Quotas : **10 000** files par namespace Standard, **1 000 par MU** en Premium ; **5 000** clients concurrents ; 100 connexions TCP concurrentes par file.

## Storage Queue : la file simple et bon marché
File de messages incluse dans **Azure Storage**, accessible en HTTP/HTTPS, conçue pour stocker un **grand nombre** de messages et créer un backlog de travail asynchrone (découplage, **load leveling**).

| Caractéristique | Valeur |
|---|---|
| Taille de message | **64 Ko** (48 Ko si encodé en **Base64**) ; au-delà : message + blob (jusqu'à 200 Go par élément) |
| Taille de file | Capacité du compte Storage (**5 PiB**) |
| Nombre de files | Illimité |
| TTL | **7 jours** par défaut, **infini** possible (API 2017-07-27+) |
| Lease (visibility timeout) | **30 s** par défaut, **7 jours** max, par message et modifiable (UpdateMessage) |
| Réception | **Polling** non bloquant, jusqu'à **32** messages par lot |
| Ordre | **Non garanti** (un message peut réapparaître après expiration du visibility timeout) |
| Livraison | At-least-once |
| Poison messages | À coder : examiner **DequeueCount** et déplacer vers une file « dead letter » applicative |
| Journal serveur des transactions | **Oui** (logs Storage) |
| Mise à jour du contenu | Oui : y stocker la **progression** pour reprendre au dernier checkpoint |
| Authentification | Clé partagée, SAS, **Entra ID** (RBAC) ; pas d'accès anonyme |

### Storage Queue ou Service Bus ?
Microsoft recommande **Storage Queue** quand :
- la file doit stocker **plus de 80 Go** ;
- l'application veut **suivre la progression** du traitement dans le message (reprise par un autre worker) ;
- il faut des **logs serveur** de toutes les transactions sur la file.

Et **Service Bus** quand : réception sans polling, **FIFO**, **duplicate detection**, traitement en flux parallèles par **session ID**, **transactions**, messages **> 64 Ko**, RBAC distinct émetteurs/récepteurs, file **≤ 80 Go**, **AMQP 1.0**, évolution vers le **pub/sub**, garanties at-most-once et at-least-once sans infrastructure en plus, envoi et réception **par lots**.

## Event Grid : réagir à des événements discrets
Service de routage d'événements **serverless** : un éditeur (ressource Azure, application, partenaire) publie, Event Grid filtre et pousse vers les abonnés (*event handlers*), avec retries et **dead-lettering** vers un blob.

### Choisir le tier

| Fonctionnalité | **Standard** (namespaces) | **Basic** (custom, system, partner topics, domains) |
|---|---|---|
| Débit | Jusqu'à **40 Mo/s** en entrée, **80 Mo/s** en sortie | Jusqu'à **5 Mo/s** |
| **MQTT** v3.1.1 et v5 | **Oui** (broker pub/sub bidirectionnel, 40 Mo/s) | Non |
| **Pull delivery** HTTP | **Oui** (plusieurs consommateurs) | Non |
| Push vers webhooks | Oui | Oui |
| Push vers Event Hubs | Oui (AMQP) | Oui |
| Push vers Functions, files/topics Service Bus, Relay, Storage Queue | Non | **Oui** |
| **Événements système Azure** | Non | **Oui** |
| Événements partenaires | Non | Oui |
| Domaines (milliers de topics) | Non | Oui |
| Rétention max | **7 jours** | **1 jour** (puis dead-letter vers Blob) |
| Autoscale des TU | Oui | Non |
| Pull vers Fabric Eventstream | Oui | Non |

- Réagir à « un blob a été créé », « une ressource a été modifiée » → **system topic** (Basic).
- IoT bidirectionnel **MQTT**, consommation en **pull**, débit **> 5 Mo/s**, rétention > 1 jour → **namespace** (Standard).
- Gestion d'appareils, commandes cloud-to-device, jumeaux → **IoT Hub** (point de terminaison compatible Event Hubs).

## Event Hubs : ingérer et rejouer des flux
Plateforme d'ingestion de **flux** : producteurs → event hub partitionné → **consumer groups** (chaque application de lecture a sa vue et son offset) ; l'ordre est garanti **par partition** ; les événements sont **conservés** pendant la rétention et peuvent être **relus**.

### Tiers (quotas officiels)

| Limite | Basic | Standard | Premium | Dedicated |
|---|---|---|---|---|
| Taille de publication | 256 Ko | 1 Mo | 1 Mo | **20 Mo** |
| Consumer groups par event hub | **1** | 20 | 100 | 1 000 |
| Rétention max | **1 jour** | **7 jours** | **90 jours** | 90 jours |
| Capacité max | 40 TU | **40 TU** | 16 PU | 10 CU (plus via support) |
| Partitions par event hub | 32 | 32 | 100 (200 par PU au niveau namespace) | 1 024 (2 000 par CU) |
| Event hubs par namespace | 10 | 10 | 100 par PU | 1 000 |
| Débit par unité | 1 Mo/s ou 1 000 évts/s en entrée ; 2 Mo/s ou 4 096 évts/s en sortie | Idem | Sans limite par PU (dépend des partitions) | Sans limite par CU |
| **Kafka** | Non | Oui | Oui | Oui |
| **Capture** | Non | **Payante** (à l'heure) | **Incluse** | Incluse |
| Private Link, IP firewall | Non | Oui | Oui | Oui |
| CMK | Non | Non | Oui | Oui |
| Geo-disaster recovery (métadonnées) | Non | Oui | Oui | Oui |
| **Geo-replication** (données) | Non | Non | **Oui** | Oui |
| Tenancy | Multitenant | Multitenant | Multitenant avec isolation des ressources | **Mono-tenant** exclusif |

> Calcul réflexe : Standard = 40 TU × 1 000 évts/s = **40 000 événements/s** en entrée au maximum. « Millions d'événements par seconde » → **Premium** ou **Dedicated**. Rétention **> 7 jours** → Premium ou Dedicated. **Kafka** → tout sauf Basic.

- **Capture** : archive automatique du flux au format **Avro** dans Blob Storage ou **ADLS Gen2**, sans code (Standard, Premium, Dedicated ; pas Basic). Le format **Parquet** vers ADLS passe par l'**éditeur sans code** du portail (Stream Analytics).
- **Auto-inflate** (Standard) : augmente automatiquement le nombre de TU jusqu'à un plafond.
- **Schema Registry** : 25 Mo (Standard), 100 Mo (Premium), 1 024 Mo (Dedicated) par namespace.
- Lecteurs typiques : **Databricks Structured Streaming**, **Stream Analytics**, Fabric Eventstream, Functions (trigger Event Hubs).
- IoT avec gestion des appareils → **IoT Hub** (expose un endpoint compatible Event Hubs).

## Tableaux de décision

| Mot-clé de l'énoncé | Réponse |
|---|---|
| « FIFO », « in order per customer » | Service Bus **sessions** (Standard+) |
| « duplicate detection », « discard resent messages » | Service Bus duplicate detection (Standard+) |
| « transactions », « atomic » | Service Bus |
| « dead-letter » automatique | Service Bus (ou Event Grid pour des événements) |
| « publish/subscribe » de messages métier | Service Bus **topics** (Standard+) |
| « message > 64 KB » | Service Bus ; **> 256 KB** → Service Bus **Premium** |
| « private endpoint » pour la messagerie | Service Bus **Premium** |
| « queue > 80 GB », « transaction log », « simple and cheap » | Storage Queue |
| « react to blob created / resource event » | Event Grid (system topic) |
| « MQTT », « pull delivery » | Event Grid **Standard** (namespace) |
| « millions of events per second », « telemetry », « Kafka », « replay » | Event Hubs (+ Capture) |
| « retention 30–90 days » Event Hubs | Premium / Dedicated |
| « device management », « cloud-to-device » | IoT Hub |

| Besoin de taille | Service minimal |
|---|---|
| ≤ 64 Ko | Storage Queue |
| ≤ 256 Ko | Service Bus Standard |
| ≤ 100 Mo | Service Bus Premium (AMQP) |
| Événement ≤ 1 Mo | Event Hubs Standard/Premium |
| Événement ≤ 20 Mo | Event Hubs Dedicated |

## Pièges d'examen
- **Event Grid** pour de la télémétrie haut débit : non → Event Hubs. **Event Hubs** pour réagir à « un blob a été créé » : non → Event Grid.
- **Event Hubs Standard** pour des millions d'événements/s : plafond 40 TU ≈ 40 000 évts/s → Premium/Dedicated. Rétention > 7 jours → Premium/Dedicated. **Kafka** avec Basic : non.
- **Storage Queue** quand l'énoncé exige FIFO, doublons ou pub/sub : Service Bus.
- **Service Bus Basic** pour des sessions, topics ou duplicate detection : Standard minimum.
- Confondre **visibility timeout** (reprise après crash) et ordre ou déduplication : il ne garantit ni l'un ni l'autre.
- **Event Grid namespace (Standard)** pour réagir à un blob créé : les événements système passent par les **system topics** (Basic).
- Croire que **Event Grid** garantit l'ordre ou déduplique : ni l'un ni l'autre, malgré le dead-lettering.
- **Capture** en Standard « sans surcoût » : payante en Standard, incluse en Premium/Dedicated.
- Oublier que le journal serveur des transactions est une capacité de **Storage Queue**, pas de Service Bus.

## Questions flash
1. Comment obtenir un FIFO garanti dans Service Bus ?
<details><summary>Réponse</summary>

Avec les **sessions** (SessionId commun aux messages d'un même groupe), en tier Standard ou Premium.
</details>

2. Taille maximale d'un message Storage Queue ? Service Bus Standard ? Premium ?
<details><summary>Réponse</summary>

**64 Ko** (48 Ko en Base64) ; **256 Ko** ; **100 Mo** (1 Mo par défaut, AMQP au-delà de 1 Mo).
</details>

3. Taille maximale d'une file Service Bus, et quand préférer Storage Queue ?
<details><summary>Réponse</summary>

**80 Go** ; Storage Queue au-delà (capacité du compte, 5 PiB).
</details>

4. TTL par défaut d'un message Storage Queue ?
<details><summary>Réponse</summary>

**7 jours** (infini possible).
</details>

5. Que manque-t-il au tier Basic de Service Bus ?
<details><summary>Réponse</summary>

Topics/subscriptions, sessions, transactions, duplicate detection : il ne fait que des **files**.
</details>

6. Rétention maximale Event Hubs par tier ?
<details><summary>Réponse</summary>

Basic **1 jour**, Standard **7 jours**, Premium et Dedicated **90 jours**.
</details>

7. Débit d'entrée d'une throughput unit Event Hubs ?
<details><summary>Réponse</summary>

**1 Mo/s ou 1 000 événements/s** (2 Mo/s ou 4 096 évts/s en sortie) ; 40 TU max en Basic/Standard.
</details>

8. Quel tier Event Grid pour recevoir les événements système d'un compte Storage ?
<details><summary>Réponse</summary>

**Basic** (system topic) ; le tier Standard ne s'abonne pas aux événements système Azure.
</details>

9. Quel service Event Grid choisir pour de l'IoT en MQTT v5 ?
<details><summary>Réponse</summary>

**Event Grid Standard** (namespace, broker MQTT) ; IoT Hub si gestion des appareils.
</details>

10. Event Hubs garantit-il l'ordre ?
<details><summary>Réponse</summary>

Oui, **par partition** seulement ; aucune déduplication ni transaction.
</details>

## Syntaxe de référence (approfondissement)
Commandes et modèles pour se représenter la mise en œuvre. L'examen AZ-305 teste la décision d'architecture, pas la syntaxe.

### Service Bus : file avec sessions et détection de doublons

```bash
# Namespace Standard + file avec sessions, détection de doublons (10 min) et dead-letter sur expiration
az servicebus namespace create --resource-group rg-msg --name sb-commandes --sku Standard
az servicebus queue create --resource-group rg-msg --namespace-name sb-commandes \
  --name commandes --enable-session true \
  --enable-duplicate-detection true --duplicate-detection-history-time-window PT10M \
  --enable-dead-lettering-on-message-expiration true
```

### Event Grid : system topic et abonnement BlobCreated

```bash
# System topic sur un compte Storage + abonnement BlobCreated filtré vers une Function
az eventgrid system-topic create --resource-group rg-scan --name st-scans-topic \
  --location westeurope --topic-type Microsoft.Storage.StorageAccounts \
  --source /subscriptions/<sub>/resourceGroups/rg-scan/providers/Microsoft.Storage/storageAccounts/stscans
az eventgrid system-topic event-subscription create --resource-group rg-scan \
  --system-topic-name st-scans-topic --name to-function \
  --endpoint-type azurefunction \
  --endpoint /subscriptions/<sub>/resourceGroups/rg-scan/providers/Microsoft.Web/sites/fn-scans/functions/ProcessScan \
  --included-event-types Microsoft.Storage.BlobCreated --subject-ends-with .pdf
```

### Event Hubs : namespace Premium et rétention de 30 jours

```bash
# Namespace Premium (2 PU) et event hub à 30 jours de rétention
az eventhubs namespace create --resource-group rg-tele --name eh-telemetrie --sku Premium --capacity 2
az eventhubs eventhub create --resource-group rg-tele --namespace-name eh-telemetrie \
  --name positions --partition-count 32 --retention-time-in-hours 720 --cleanup-policy Delete
```

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — objectifs « Recommend a messaging architecture » et « Recommend an event-driven architecture »
- https://learn.microsoft.com/en-us/azure/service-bus-messaging/compare-messaging-services — events vs messages, tableau Event Grid / Event Hubs / Service Bus, usage combiné
- https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-azure-and-service-bus-queues-compared-contrasted — Storage Queue vs Service Bus : critères, tailles, TTL, lease, 32 messages, journal
- https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-messaging-overview — fonctionnalités avancées Service Bus, AMQP, JMS
- https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-premium-messaging — tiers Basic/Standard/Premium, messaging units, 100 Mo, geo-replication
- https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-quotas — quotas et fonctionnalités par tier Event Hubs
- https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-capture-overview — Capture : Avro, Parquet via l'éditeur sans code, tiers, facturation
- https://learn.microsoft.com/en-us/azure/event-grid/choose-right-tier — Event Grid Basic vs Standard
