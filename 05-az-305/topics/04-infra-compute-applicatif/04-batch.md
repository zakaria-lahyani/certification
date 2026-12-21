# Traitement batch — AZ-305
> Fiche détaillée du sujet « Batch » de la mind map de [04 — Infrastructure : compute et architecture applicative](../04-infra-compute-applicatif.md). Domaine officiel : **Design infrastructure solutions (30–35 %)**, objectif *Recommend a compute solution for batch processing*.

## L'essentiel en 5 lignes
- **Azure Batch** crée et gère un **pool** de nœuds (VM), installe les applications et **ordonnance** les **jobs** et **tasks** : pas de cluster ni d'ordonnanceur à gérer ; **aucun coût Batch** en plus, on paie VM, stockage et réseau.
- Batch vise les charges **intrinsèquement parallèles** (Monte Carlo, rendu, transcodage, OCR, ETL) et accepte aussi les charges **fortement couplées** en **MPI** (Microsoft MPI, Intel MPI) ; ordonnanceur existant (Slurm, PBS) à conserver → **Azure CycleCloud**.
- Nœuds **Spot** dans Batch : pas de SLA, éviction **pour capacité uniquement** (pas de max price), tâches interrompues **remises en file automatiquement** ; checkpointing à la charge de l'application ; les VM **low-priority** ont été retirées le **30/09/2025** au profit de Spot.
- **Container Apps jobs** : conteneur qui démarre, travaille et s'arrête ; déclencheurs **Manual**, **Schedule** (cron 5 champs, **UTC**) ou **Event** (scalers KEDA) ; scale à zéro entre deux exécutions, pas de cluster.
- Transformations **Spark** à grande échelle → **Azure Databricks jobs** (serverless ou job clusters) ou Fabric ; orchestration de pipelines de données → **Data Factory** ; petit traitement événementiel → **Functions** (Flex Consumption).

## Choisir le service batch
| Besoin | Service | Pourquoi pas … |
|---|---|---|
| Milliers de tâches indépendantes, HPC, rendu, pools de VM gérés | **Azure Batch** (+ nœuds Spot, socle dedicated) | VMSS « maison » : il faudrait coder l'ordonnanceur et la reprise |
| Cluster HPC classique (Slurm, PBS, LSF) à conserver | **Azure CycleCloud** | Batch : traduire les scripts en pools/jobs/tasks = refonte |
| Slurm prêt à l'emploi sans concevoir l'infrastructure | **Azure CycleCloud Workspace for Slurm** (Marketplace) | CycleCloud nu : tout à assembler |
| Tâche conteneurisée planifiée ou déclenchée par une file, scale à zéro | **Container Apps jobs** | AKS CronJob : cluster à exploiter |
| Transformations Spark, lakehouse | **Azure Databricks jobs** / Fabric Spark | Batch : pas de moteur Spark |
| Copie et orchestration de pipelines de données | **Data Factory** / Fabric Data Factory | Batch : pas de connecteurs de données |
| Petit traitement déclenché par un événement | **Functions** (Flex Consumption) | Batch : surdimensionné |
| Job ponctuel isolé, sans orchestration | **ACI** | Pas d'autoscale ni de retry intégré |

Règle du guide Batch : **ne pas choisir Batch seulement pour éviter de gérer des VM** ; si la compatibilité avec un ordonnanceur existant est une exigence, choisir CycleCloud ou Workspace for Slurm.

## Azure Batch HPC
### Fonctionnement
| Étape | Détail |
|---|---|
| 1. Charger | Fichiers d'entrée et applications dans un compte **Azure Storage** |
| 2. Créer | Un **pool** de nœuds dans le compte Batch (taille et nombre de VM, image Windows ou Linux, application à installer), un **job**, puis des **tasks** |
| 3. Télécharger | Chaque task récupère ses données (et l'application si absente) sur le nœud |
| 4. Surveiller | Le client interroge Batch en HTTPS (requêtes de liste efficaces pour des milliers de tasks) |
| 5. Publier | Les tasks écrivent leurs résultats dans Storage |
| 6. Récupérer | Le client télécharge les sorties |

- Plusieurs tasks en parallèle par nœud possibles ; **job preparation** et **job release tasks** pour préparer et nettoyer les nœuds.
- Batch peut s'insérer dans un workflow **Data Factory** (activité custom).
- Rendu : outils supportés comme Autodesk Maya, 3ds Max, Arnold, V-Ray.
- **Résidence des données** : Batch ne déplace ni ne stocke de données client hors de la région.
- Le pool peut **redescendre à zéro** nœud après le job (note du guide compute) ; Batch est **mono-région**.

### Charges adaptées
| Intrinsèquement parallèles (*embarrassingly parallel*) | Fortement couplées (MPI) |
|---|---|
| Modélisation du risque Monte Carlo | Analyse par éléments finis |
| Rendu VFX et 3D | Dynamique des fluides |
| Analyse et traitement d'images, OCR | Entraînement IA multi-nœuds |
| Transcodage média | — |
| Séquençage génétique | — |
| Ingestion, traitement, ETL | — |
| Exécution de tests logiciels | — |

Tailles **HPC** (série H, InfiniBand) et **GPU** (série N) pour la performance.

### Quotas et limites par défaut
| Ressource | Défaut | Maximum |
|---|---|---|
| Comptes Batch par région et abonnement | 1–3 | 50 |
| Cœurs dedicated par compte | 0–900 | Sur demande au support |
| Cœurs low-priority / Spot par compte | 0–100 | Sur demande au support |
| Pools par compte | 0–100 | 500 |
| Jobs actifs et job schedules | 100–300 | 1 000 |

Les quotas par défaut des nouveaux comptes ont été **réduits, parfois à zéro**, dans certaines régions : vérifier et demander une augmentation **avant** la production. Le quota Spot est **séparé** et plus élevé que le quota dedicated.

### Spot dans Batch
| Aspect | Comportement |
|---|---|
| SLA | **Aucun** ; préemption possible à tout moment, même à la création |
| Éviction | **Capacité uniquement** : pas de max price, pas d'éviction pour prix |
| Task interrompue | **Remise en file automatiquement** sur un autre nœud |
| Données locales | Perdues (la VM est effectivement supprimée) |
| Restauration du nœud | Tentée pendant **48 h** au plus, sans garantie ; le nœud garde son ID |
| Cible | Le pool cherche en permanence à atteindre `targetLowPriorityNodes` |
| Disque OS éphémère | **Non supporté** avec Spot |
| Métriques | Low-Priority Node Count, Low-Priority Core Count, Preempted Node Count |

Le service a gardé le vocabulaire *low priority* dans l'API (`targetLowPriorityNodes`, `$TargetLowPriorityNodes`), mais les VM low-priority sont **retirées depuis le 30/09/2025** : les nœuds évictables sont des **Spot**. Selon la documentation de l'époque, seuls les comptes en mode d'allocation **User subscription** obtenaient des Spot (à vérifier : comportement actuel en mode Batch service).

| Charge | Spot | Dedicated |
|---|---|---|
| Tâches courtes, relançables, checkpointées | **Oui** | — |
| Échéance flexible | **Oui** | — |
| Travail réparti sur beaucoup de tasks indépendantes | **Oui** | — |
| Interruption = perte coûteuse non reprenable | — | **Oui** |
| Échéance stricte, capacité prévisible | — | **Oui** (ou socle dedicated) |
| **Jobs MPI longs multi-nœuds** | — | **Oui** : une VM préemptée relance tout le job |

Trois configurations de pool :
- **100 % Spot** : le moins cher, Batch récupère la capacité quand elle revient.
- **Socle fixe de dedicated + Spot** : progression garantie.
- **Mix dynamique** : Spot quand disponible, dedicated qui montent si la capacité Spot baisse (autoscale sur `$PreemptedNodeCount`).

```bash
# Pool Batch : 5 nœuds dedicated (socle) + 20 nœuds Spot
az batch pool create --id pool-tournees \
  --vm-size Standard_D4s_v5 \
  --target-dedicated-nodes 5 --target-low-priority-nodes 20 \
  --image "Canonical:ubuntu-24_04-lts:server" \
  --node-agent-sku-id "batch.node.ubuntu 24.04"
```

Côté tasks : `JobManagerTask.AllowLowPriorityNode` (planifier le job manager sur Spot ou non) et la variable `AZ_BATCH_NODE_IS_DEDICATED` (la task sait sur quel type de nœud elle tourne). Avant la production, Microsoft recommande de **tester une préemption** (requeue, reprise depuis checkpoint, résultat unique), de mesurer le **coût par job terminé** (calcul dupliqué inclus) et de définir une alerte sur la préemption soutenue.

### CycleCloud et Workspace for Slurm
| Service | Modèle |
|---|---|
| **Azure Batch** | Ordonnancement **en tant que service** ; tu codes contre les API Batch |
| **Azure CycleCloud** | Tu déploies et gères l'ordonnanceur (Slurm, PBS…) ; CycleCloud provisionne et autoscale l'infrastructure Azure |
| **CycleCloud Workspace for Slurm** | Solution Marketplace : CycleCloud + Slurm + réseau + stockage prêts à l'emploi |

## Container Apps jobs
### Apps ou jobs
| | App | Job |
|---|---|---|
| Durée | Continue ; redémarre si le conteneur échoue | Finie : démarre, travaille, s'arrête |
| Exemples | API HTTP, worker qui traite une file en continu | Rapport nocturne, traitement d'un message puis arrêt, runner CI |
| Scale | Une règle détermine le nombre de **réplicas** | Une règle détermine le nombre d'**exécutions** |

### Types de déclencheur
| Type | Démarrage | Détail |
|---|---|---|
| **Manual** | À la demande (CLI, portail, API ARM) | Migration ponctuelle, traitement lancé par une app |
| **Schedule** | Expression **cron à 5 champs** (minute, heure, jour du mois, mois, jour de semaine) | Évaluée en **UTC** |
| **Event** | Scalers **KEDA** (Service Bus, Kafka, RabbitMQ, Storage Queue, runners GitHub Actions / Azure Pipelines) | Chaque exécution traite généralement **un** événement ; `minExecutions` / `maxExecutions`, polling **30 s** par défaut |

### Réglages
| Réglage | Rôle |
|---|---|
| `replicaTimeout` | Durée max d'un réplica (secondes) |
| `replicaRetryLimit` | Nombre de retries d'un réplica en échec (`0` = pas de retry) |
| `parallelism` | Réplicas par exécution |
| `replicaCompletionCount` | Réplicas à réussir pour que l'exécution réussisse (≤ parallelism) |

- Historique limité aux **100** dernières exécutions (planifiées et événementielles) ; au-delà, interroger les logs.
- Non supportés dans les jobs : **Dapr**, **ingress** (domaines custom, certificats).
- Jobs longs : la maintenance de plateforme peut interrompre un réplica → `replicaRetryLimit` ≥ 1 et traitement **at-least-once**.
- Rôles : **Container Apps Jobs Contributor** (créer, gérer) et **Container Apps Jobs Operator** (lire, démarrer, arrêter) ; tous deux permettent de lire les secrets du job.

```bash
# Job planifié chaque nuit à 2 h UTC, 3 tentatives
az containerapp job create --name job-factures --resource-group rg-app \
  --environment env-prod --trigger-type Schedule \
  --cron-expression "0 2 * * *" --replica-timeout 3600 \
  --replica-retry-limit 3 --parallelism 1 --replica-completion-count 1 \
  --image myacr.azurecr.io/factures:2.0 --cpu 1 --memory 2Gi
```

## Databricks jobs Spark
- Pour des **transformations de données** Spark (Delta Lake, médaillon, streaming), le compute batch adapté est **Azure Databricks** (Lakeflow Jobs) ou **Microsoft Fabric** (notebooks et pipelines Spark), pas Batch.
- Compute recommandé pour les jobs Databricks : **serverless** par défaut ; **job compute** classique (cluster créé pour le run puis détruit) quand un réglage indisponible en serverless est requis ; éviter le compute **all-purpose** pour l'automatisation (plus cher, partagé).
- Les déclencheurs (planifié, arrivée de fichier, mise à jour de table, continu) et le contrôle de flux sont détaillés dans les fiches Databricks : [Jobs — DE Professional](../../../02-databricks-de-professional/topics/01-code-python-sql/06-jobs.md) et [Compute — DE Professional](../../../02-databricks-de-professional/topics/01-code-python-sql/07-compute.md).
- Côté AZ-305, l'angle est architectural : Databricks pour l'analytique et l'ingénierie de données, intégré à ADLS Gen2, Event Hubs (lecture de flux) et Data Factory (orchestration). Le choix des services d'intégration et d'analyse est dans [Intégration et analyse](../02-stockage-donnees/08-integration-analyse.md).

## Tableaux de comparaison / de décision
| Critère | Azure Batch | CycleCloud | Container Apps jobs | Databricks jobs | Functions |
|---|---|---|---|---|---|
| Unité de travail | Task (ligne de commande) | Job de l'ordonnanceur | Exécution de conteneur | Tâche Spark/SQL/notebook | Exécution de fonction |
| Échelle | Milliers de nœuds | Cluster HPC | Réplicas en parallèle | Cluster ou serverless | 1 000 instances (Flex) |
| Spot | **Oui** (requeue auto) | Oui | Non (serverless) | Oui (classic) | Non |
| MPI | **Oui** | **Oui** | Non | Non | Non |
| Ordonnanceur à gérer | Non | **Oui** | Non | Non | Non |
| Scale à zéro | Oui (pool à 0) | Oui | **Oui** | Oui | **Oui** |

| Mot-clé de l'énoncé | Réponse |
|---|---|
| « HPC », « thousands of parallel tasks », « rendering », « Monte Carlo » | Azure Batch |
| « interruptible », « lowest cost », tâches relançables | Batch + Spot (socle dedicated si échéance) |
| « existing Slurm/PBS scripts », « keep the scheduler » | Azure CycleCloud |
| « containerized nightly job », « no cluster », « scale to zero » | Container Apps jobs (Schedule) |
| « process each queue message in its own container » | Container Apps jobs (Event) |
| « Spark transformations », « Delta Lake » | Azure Databricks jobs / Fabric |
| « orchestrate data copy pipelines » | Data Factory |

## Pièges d'examen
- **VMSS** avec un ordonnanceur maison pour 50 000 tâches : Batch fournit l'ordonnancement, la reprise et le requeue.
- **Spot** pour un job **MPI** long multi-nœuds ou avec échéance stricte : une préemption relance tout → nœuds dedicated ou socle dedicated.
- Oublier le **checkpointing** : Batch remet la task en file, mais le travail non sauvegardé est perdu.
- **Batch** pour une transformation Spark : pas de moteur Spark → Databricks.
- **Batch** quand l'énoncé impose de garder Slurm : CycleCloud.
- **AKS CronJob** quand on demande « minimize administrative effort » : Container Apps jobs.
- Supposer que le cron d'un Container Apps job suit le fuseau local : il est évalué en **UTC**.
- Recommander des **VM low-priority** : retirées le 30/09/2025, ce sont des Spot.
- Oublier les **quotas Batch** par défaut (parfois à zéro) dans un plan de capacité.

## Questions flash
1. Combien coûte le service Azure Batch lui-même ?
<details><summary>Réponse</summary>

**Rien** : on paie seulement les ressources sous-jacentes (VM, stockage, réseau).
</details>

2. Que devient une task Batch dont le nœud Spot est préempté ?
<details><summary>Réponse</summary>

Elle est **remise en file automatiquement** et relancée sur un autre nœud ; le travail non checkpointé est perdu.
</details>

3. Les nœuds Spot de Batch peuvent-ils être évincés pour une raison de prix ?
<details><summary>Réponse</summary>

**Non** : pas de max price dans Batch, éviction pour capacité uniquement.
</details>

4. Pourquoi Spot convient mal aux jobs MPI longs ?
<details><summary>Réponse</summary>

Une seule VM préemptée peut obliger à **relancer tout le job**.
</details>

5. Quand préférer CycleCloud à Batch ?
<details><summary>Réponse</summary>

Quand il faut **conserver un ordonnanceur** existant (Slurm, PBS), ses scripts, files et politiques.
</details>

6. Quels sont les trois types de déclencheur d'un Container Apps job ?
<details><summary>Réponse</summary>

**Manual**, **Schedule** (cron 5 champs, UTC), **Event** (scalers KEDA).
</details>

7. Quelle fonctionnalité Container Apps n'est pas supportée dans les jobs ?
<details><summary>Réponse</summary>

**Dapr** et l'**ingress** (domaines custom, certificats).
</details>

8. Quel service pour des transformations Spark nocturnes sur Delta Lake ?
<details><summary>Réponse</summary>

**Azure Databricks jobs** (compute serverless ou job compute), ou Fabric Spark.
</details>

9. Date de retrait des VM low-priority de Batch ?
<details><summary>Réponse</summary>

Le **30 septembre 2025** ; remplacées par les **Spot VMs**.
</details>

10. Quotas par défaut de cœurs dedicated et low-priority d'un compte Batch ?
<details><summary>Réponse</summary>

**0–900** cœurs dedicated et **0–100** cœurs low-priority/Spot, parfois à zéro pour les nouveaux comptes : demander une augmentation.
</details>

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — objectif « Recommend a compute solution for batch processing »
- https://learn.microsoft.com/en-us/azure/batch/batch-technical-overview — fonctionnement, charges parallèles et MPI, Batch vs CycleCloud vs Workspace for Slurm, aucun coût Batch
- https://learn.microsoft.com/en-us/azure/batch/batch-spot-vms — Spot dans Batch, requeue, 48 h, MPI, configurations de pool, limitations
- https://azure.microsoft.com/en-us/updates/azure-batch-low-priority-vms-will-be-retired-on-30-september-2025/ — retrait des VM low-priority
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits — quotas Batch par défaut
- https://learn.microsoft.com/en-us/azure/container-apps/jobs — apps vs jobs, déclencheurs, cron UTC, réglages, restrictions, rôles
- https://learn.microsoft.com/en-us/azure/architecture/guide/technology-choices/compute-decision-tree — Batch : effort moyen, mono-région, scale à zéro, CycleCloud en charge spécialisée
