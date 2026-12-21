# Serverless : Functions et Logic Apps — AZ-305
> Fiche détaillée du sujet « Serverless » de la mind map de [04 — Infrastructure : compute et architecture applicative](../04-infra-compute-applicatif.md). Domaine officiel : **Design infrastructure solutions (30–35 %)**, objectif *Recommend a serverless-based solution*.

## L'essentiel en 5 lignes
- **Serverless = payer l'exécution, pas le serveur** : **Functions** pour du code, **Logic Apps** pour des connecteurs, **Power Automate** pour les utilisateurs métier.
- **Flex Consumption** = plan par défaut : scale à zéro, **1 000** instances, **VNet**, instances *always ready* en option, **Linux uniquement**.
- **Premium** = instances pré-chauffées, pas de cold start, au moins une instance facturée ; **Consumption** = legacy Windows, **5 / 10 min**, sans VNet.
- Fonction **HTTP** : réponse en **230 s** maximum, quel que soit le plan ; au-delà, **Durable Functions** en pattern asynchrone (202 + polling).
- **Logic Apps Standard** (single-tenant) pour VNet, private endpoints et données dans la région ; **Consumption** = multitenant, un workflow, paiement à l'exécution.

## Les plans d'hébergement Azure Functions
Source : « Azure Functions scale and hosting » (17/11/2026).

| Plan | Statut | Quand le choisir | Timeout défaut / max | Scale max | VNet sortant | OS |
|---|---|---|---|---|---|---|
| **Flex Consumption** | GA | Nouveau serverless, trafic variable de zéro à fort, VNet | 30 min / illimité | **1 000** par groupe de fonctions | **Oui** | **Linux** |
| **Premium** | GA | Exécution (quasi) continue, pas de cold start, gros CPU/mémoire, image Linux custom | 30 min / illimité | **100** (Windows), **20–100** (Linux) | Oui | Windows + Linux |
| **Dedicated** (App Service plan) | GA | Capacité App Service sous-utilisée, facturation prévisible, scale manuel, **ASE** | 30 min / illimité (**Always On**) | **10–30** (**100** en ASE) | Oui | Windows + Linux |
| **Container Apps** | GA | Functions conteneurisées avec d'autres microservices, image custom, **GPU** | 30 min / illimité si min replicas ≥ 1 | **300–1 000** (300 via portail) | Oui | Linux (conteneur) |
| **Consumption** | **Legacy** (Windows GA ; Linux en fin de vie, arrêt le 30/09/2028) | Uniquement dépendance **Windows** (.NET Framework complet, modules PowerShell Windows) | **5 / 10 min** | **200** (Windows), 100 (Linux) | **Non** | Windows |

Notes officielles :
- **Linux Consumption** : plus de nouvelles fonctionnalités ni versions de langage, et la page le marque déjà « Retired » ; les apps existantes tournent jusqu'à l'arrêt du **30/09/2028**. Migrer vers **Flex Consumption**. **Windows Consumption** n'est pas concerné.
- **230 secondes** maximum pour qu'une fonction HTTP réponde, quel que soit le `functionTimeout`.
- Timeout « illimité » : aucune limite imposée, mais **60 min** de grâce lors d'un scale-in (Flex et Premium) et **10 min** lors des mises à jour de plateforme.
- Le processus worker du langage doit démarrer en **60 s** (non configurable).
- Python = Linux uniquement ; Functions ne supporte **pas** les conteneurs Windows.
- Limite de **5 000** function apps par abonnement.

### Réseau par plan

| Fonction | Flex Consumption | Consumption | Premium | Dedicated / ASE | Container Apps |
|---|---|---|---|---|---|
| Restrictions d'accès entrant | Oui | Oui | Oui | Oui | Oui |
| **Private endpoints** (entrant) | Oui | **Non** | Oui | Oui | Non |
| **VNet integration** (sortant) | Oui | **Non** | Oui | Oui | Oui |
| Hybrid Connections | Non | Non | Oui (Windows) | Oui (Windows) | Oui (Windows) |

### Limites utiles

| Ressource | Flex | Premium | Dedicated | Consumption |
|---|---|---|---|---|
| Mémoire max par instance | 4 Go | 3,5–14 Go | 1,75–256 Go | 1,5 Go |
| Function apps par plan | 1 | 100 | Illimité | 100 |
| Deployment slots par app (production incluse) | **Non applicable** | 3 | 1–20 | 2 |
| Taille max de requête | 210 Mo | 210 Mo | 210 Mo | 210 Mo |

### Facturation

| Plan | Modèle |
|---|---|
| Flex Consumption | Nombre d'exécutions + mémoire des instances **pendant l'exécution** + instances *always ready* |
| Premium | Cœurs-secondes et mémoire des instances nécessaires et pré-chauffées ; **au moins une instance toujours chaude** ; le plus prévisible |
| Dedicated | Tarif App Service ; ASE : forfait mensuel + coût par vCPU de plan (modèle Isolated) |
| Container Apps | Selon le plan Container Apps (Consumption ou Dedicated) |
| Consumption | Exécutions + durée + mémoire |

## Flex Consumption : le plan par défaut
- Recommandé par Microsoft pour **toute nouvelle app serverless** et cible de migration des apps Consumption.
- **Per-function scaling** : chaque fonction scale sur ses propres instances, sauf les groupes **HTTP**, **Blob (Event Grid)** et **Durable** qui scalent ensemble par groupe ; le maximum de 1 000 instances s'applique **par groupe**, hors instances always ready.
- **Always ready instances** : une ou plusieurs instances provisionnées pour réduire le cold start, facturées en plus.
- Tailles d'instance : **512 Mo, 2 048 Mo, 4 096 Mo** ; quota mémoire régional par abonnement.
- **VNet** : accès sortant à des ressources privées (SQL derrière private endpoint, Key Vault restreint) ; private endpoints entrants supportés. Le routage de tout le trafic via le VNet est **automatique** sur Flex (configuration explicite nécessaire pour les autres apps Linux).
- Pas de **deployment slots** ; conteneurs Linux en préversion (*worker-only*).
- Restriction notée pour le plan Premium : des triggers HTTP restreints par private endpoint limitent le scale-out à **20** instances.

## Premium : des instances pré-chauffées
- **Prewarmed workers** : les applications répondent sans délai après une période d'inactivité ; *always ready instances* configurables (une ou plusieurs instances perpétuellement chaudes).
- Workers de taille fixe : **1 vCPU / 3,5 Go**, **2 vCPU / 7 Go**, **4 vCPU / 14 Go**.
- Cas de choix (liste officielle) :
  - apps qui tournent en continu ou presque ;
  - plusieurs function apps sur le même plan avec scale événementiel ;
  - beaucoup de petites exécutions (facture Consumption élevée en exécutions mais faible en GB-s) ;
  - plus de CPU/mémoire ;
  - code qui dépasse le timeout Consumption ;
  - VNet ;
  - image Linux custom.
- Windows + Linux, contrairement à Flex.
- Coût : jamais à zéro (une instance minimum).

### Flex ou Premium ?

| Critère | Flex Consumption | Premium |
|---|---|---|
| Trafic nul la nuit, coût minimal | **Oui** (scale à zéro) | Non (≥ 1 instance facturée) |
| Pas de cold start | Always ready (option payante) | **Natif** (pré-chauffé) |
| Windows | Non | **Oui** |
| Image conteneur custom | Préversion | **Oui** (Linux) |
| VNet | Oui | Oui |
| Deployment slots | Non | Oui (3) |

## Durable Functions : l'orchestration avec état en code
Durable Functions est une **extension** d'Azure Functions pour écrire des workflows **avec état** en code : fonctions **orchestrator**, **activity** et **entity** ; le runtime gère état, checkpoints, retries et reprise.

### Patterns d'application

| Pattern | Usage |
|---|---|
| **Function chaining** | Séquence d'étapes, la sortie de l'une alimente la suivante |
| **Fan-out/fan-in** | Lancer N activités en parallèle puis agréger les résultats |
| **Async HTTP APIs** | Opération longue : réponse **202** + URL de statut à interroger (contourne la limite de 230 s) |
| **Monitor** | Boucle de surveillance récurrente avec conditions d'arrêt |
| **Human interaction** | Attendre un événement externe (approbation) avec délai d'expiration |
| **Aggregator** (entités durables) | Agréger des événements dans une entité avec état |

- Langages : .NET (C#), JavaScript, TypeScript, Python, PowerShell, Java.
- Backends de stockage (*storage providers*), tous GA : **Durable Task Scheduler** (managé par Azure, **recommandé**, débit le plus élevé) ; en « bring your own » : **Azure Storage** (défaut historique, le moins cher), **MSSQL** (SQL Server ou Azure SQL, environnements déconnectés possibles) et **Netherite** (fin du support le **31/03/2028**, non supporté en Flex Consumption). Pas de migration de données d'un provider à l'autre.
- Durable Functions vs Logic Apps : **code-first impératif** vs **designer-first déclaratif** ; on peut combiner (un workflow appelle une fonction et inversement).
- L'orchestrateur est **rejoué** (*replay*) depuis l'historique à chaque reprise : son code doit être **déterministe** (pas d'appel direct à l'heure courante, à un GUID aléatoire ou au réseau ; passer par des activités ou les API du contexte).
- Un orchestrateur en attente (timer durable, événement externe) ne consomme pas de calcul : une approbation peut durer des jours sans payer d'instance active en plan serverless.

## Logic Apps : les workflows à connecteurs
Logic Apps est une plateforme d'intégration **serverless workflow** : designer visuel ou JSON, **1 400+ connecteurs** prébuilts (SaaS, PaaS, on-premises), **Enterprise Integration Pack** pour le B2B/EDI, connecteurs custom.

### Consumption ou Standard

| Critère | **Consumption** | **Standard** |
|---|---|---|
| Hébergement | **Multitenant** | **Single-tenant** (Workflow Service Plan), **ASE v3** (Windows), ou **hybride** sur ta propre infrastructure (Container Apps sur Kubernetes Arc) |
| Workflows par ressource | **1** | **Plusieurs** (stateful et stateless) |
| Facturation | **Par exécution** | Plan d'hébergement (+ transactions de stockage pour les workflows stateful) |
| VNet, private endpoints | Non | **Oui** |
| IP sortante statique dédiée | Non (IP partagées) | Oui |
| Résidence des données | Réplication en région appairée (GRS) | **Reste dans la région** |
| Connecteurs built-in | Moins | Plus (Service Bus, Event Hubs, SQL, Blob… exécutés dans le runtime) |
| Dev local | Non (contre une ressource Azure) | **VS Code**, débogage local |
| Code-first C# | Non | Préversion (Standard SDK) |
| Quand | Trafic faible/irrégulier, démarrage rapide | Débit élevé, réseau privé, isolation, CI/CD |

### Stateful ou stateless (Standard)

| Stateful | Stateless |
|---|---|
| Historique, entrées/sorties stockés en externe | En mémoire, pas d'historique par défaut |
| Reprise après panne | Pas de reprise automatique |
| Opérations asynchrones, chunking, gros messages | Idéal < 5 min et < 64 Ko |
| Triggers managés et Recurrence disponibles | **Push triggers** seulement (Request, Event Hubs, Service Bus) |

Le type est choisi **à la création** ; le changer ensuite cause des erreurs.

### Functions, Logic Apps, Power Automate, WebJobs

| Besoin | Service | Pourquoi pas les autres |
|---|---|---|
| Orchestration en **code**, tests unitaires | **Durable Functions** | Logic Apps = déclaratif |
| Intégration **designer-first**, connecteurs, B2B/EDI | **Logic Apps** | Functions : coder chaque connecteur |
| Automatisation par un **utilisateur métier** (approbation SharePoint) | **Power Automate** | Logic Apps = outil IT gouverné dans Azure |
| Script en arrière-plan d'une app App Service, contrôle fin du `JobHost` (ex. retry policy custom pour Storage) | **WebJobs** (WebJobs SDK) | Functions préférable dans tous les autres cas |

Microsoft conclut que **Functions** est le meilleur choix dans la plupart des scénarios face à WebJobs (serverless, paiement à l'usage, plus de langages).

## Tableaux de décision

| Exigence de l'énoncé | Réponse |
|---|---|
| « event-driven », « pay per execution », « VNet », « scale to zero » | Functions **Flex Consumption** |
| « no cold start », « always warm », « Windows » | Functions **Premium** |
| « existing App Service plan », « predictable billing », « full isolation (ASE) » | Functions **Dedicated** |
| « containerized functions alongside microservices », « GPU » | Functions sur **Container Apps** |
| « .NET Framework », « Windows-only PowerShell modules », serverless | **Consumption** (Windows, legacy) |
| « stateful orchestration », « fan-out/fan-in », « human approval » en code | **Durable Functions** |
| « HTTP request that takes 15 minutes » | Durable Functions (async HTTP 202) |
| « workflow », « connectors », « low-code », « B2B/EDI » | **Logic Apps** |
| Logic Apps + « VNet », « private endpoint », « data residency » | Logic Apps **Standard** |
| « business users », « without IT » | **Power Automate** |

## Pièges d'examen
- **Consumption** quand l'énoncé exige un VNet, pas de cold start ou plus de 10 min d'exécution : Flex Consumption (VNet, illimité) ou Premium (pré-chauffé).
- **Premium** quand on demande le **coût minimal** pour un trafic souvent nul : une instance reste facturée → Flex Consumption.
- **Flex Consumption** pour une dépendance **Windows** : Flex est Linux uniquement → Premium Windows ou Consumption Windows.
- **Fonction HTTP de 15 min** même en Premium : la réponse HTTP est coupée à **230 s** → Durable Functions.
- **Linux Consumption** dans un nouveau design : en fin de vie (arrêt le 30/09/2028), plus de nouvelles versions de langage.
- **Logic Apps Consumption + accès VNet** : non → Standard.
- **Power Automate** pour un workflow IT gouverné avec CI/CD Azure : Logic Apps.
- Oublier que **Flex Consumption n'a pas de deployment slots** quand l'énoncé exige swap/rollback : Premium ou Dedicated.

## Questions flash
1. Plan Functions recommandé pour une nouvelle app serverless ?
<details><summary>Réponse</summary>

**Flex Consumption**.
</details>

2. Timeout par défaut et maximum du plan Consumption ?
<details><summary>Réponse</summary>

**5 min** par défaut, **10 min** maximum.
</details>

3. Délai maximal de réponse d'une fonction HTTP, et pourquoi ?
<details><summary>Réponse</summary>

**230 secondes**, à cause de l'idle timeout par défaut d'Azure Load Balancer.
</details>

4. Jusqu'à quand le plan Linux Consumption fonctionne-t-il ?
<details><summary>Réponse</summary>

Jusqu'au **30 septembre 2028** ; il ne reçoit déjà plus de nouvelles fonctionnalités ni versions de langage. Cible : Flex Consumption.
</details>

5. Tailles de mémoire d'instance en Flex Consumption ?
<details><summary>Réponse</summary>

**512 Mo, 2 048 Mo, 4 096 Mo**.
</details>

6. Le plan Consumption supporte-t-il l'intégration VNet ?
<details><summary>Réponse</summary>

**Non** (ni private endpoints entrants) ; Flex, Premium, Dedicated et Container Apps oui.
</details>

7. Combien de workflows par ressource Logic Apps Consumption ? Et Standard ?
<details><summary>Réponse</summary>

**Un seul** en Consumption ; **plusieurs** (stateful et stateless) en Standard.
</details>

8. Quel pattern Durable Functions pour lancer 500 appels parallèles puis agréger ?
<details><summary>Réponse</summary>

**Fan-out/fan-in**.
</details>

9. Pourquoi Premium n'est pas le moins cher pour un trafic nul la nuit ?
<details><summary>Réponse</summary>

Au moins **une instance** par plan est toujours gardée chaude et facturée.
</details>

10. Dans quel cas WebJobs reste préférable à Functions ?
<details><summary>Réponse</summary>

Besoin de contrôler finement le **JobHost** (ex. retry policy custom pour Storage) ou d'exécuter du code dans le contexte d'une app App Service gérée dans le même pipeline.
</details>

## Syntaxe de référence (approfondissement)
Commandes et modèles pour se représenter la mise en œuvre. L'examen AZ-305 teste la décision d'architecture, pas la syntaxe.

### Créer une function app Flex Consumption

```bash
# Function app Flex Consumption, Python, instances de 2 Go
az functionapp create --resource-group rg-fn --name fn-scans \
  --storage-account stfnscans --flexconsumption-location westeurope \
  --runtime python --runtime-version 3.12 --instance-memory 2048
```

### Orchestrateur Durable Functions en fan-out/fan-in (Python)

```python
# Fan-out/fan-in : traiter N fichiers en parallèle puis agréger
import azure.durable_functions as df

def orchestrator_function(context: df.DurableOrchestrationContext):
    files = yield context.call_activity("ListFiles", None)
    tasks = [context.call_activity("ProcessFile", f) for f in files]  # fan-out
    results = yield context.task_all(tasks)                             # fan-in
    yield context.call_activity("SaveSummary", sum(results))
    return len(results)

main = df.Orchestrator.create(orchestrator_function)
```

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — objectif « Recommend a serverless-based solution »
- https://learn.microsoft.com/en-us/azure/azure-functions/functions-scale — plans, timeouts, 230 s, scale, réseau, limites, facturation, retrait Linux Consumption
- https://learn.microsoft.com/en-us/azure/azure-functions/functions-compare-logic-apps-ms-flow-webjobs — Functions vs Logic Apps vs Power Automate vs WebJobs, 1 400+ connecteurs
- https://learn.microsoft.com/en-us/azure/logic-apps/single-tenant-overview-compare — Consumption vs Standard, stateful/stateless, hybride, résidence des données
- https://learn.microsoft.com/en-us/azure/durable-task/durable-functions/durable-functions-overview — Durable Functions, types de fonctions, Durable Task Scheduler recommandé
- https://learn.microsoft.com/en-us/azure/durable-task/common/durable-task-storage-providers — providers Durable Task Scheduler, Azure Storage, MSSQL, Netherite (fin le 31/03/2028)
- https://learn.microsoft.com/en-us/azure/app-service/app-service-key-vault-references — routage VNet automatique sur Flex Consumption
