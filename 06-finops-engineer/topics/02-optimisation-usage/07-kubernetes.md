# Kubernetes — FinOps Certified Engineer
> Fiche détaillée du sujet « Kubernetes » de la mind map de [02 — Optimiser l'usage](../02-optimisation-usage.md). Domaine officiel : **Optimizations** (thème du cours FCE, côté usage) ; capabilities **Usage Optimization** et **Architecting & Workload Placement** (domaine *Optimize Usage & Cost* du Framework).

## L'essentiel en 5 lignes
- **Principe** : les requests font la facture ; le scheduler, le Cluster Autoscaler, l'HPA et le mode autopilot raisonnent sur les requests, pas sur l'usage.
- **Trois couches** : usage < requests < capacité des nœuds ; slack = requests − usage, **idle** = capacité des nœuds − requests.
- **Bin packing** : requests justes et scoring `MostAllocated` ; le Cluster Autoscaler retire un nœud dont les requests restent sous 50 % pendant 10 min.
- **Karpenter** et AKS **Node Auto Provisioning** choisissent la taille des nœuds et **consolident** ; budget de disruption par défaut : 10 % des nœuds.
- **Frais fixes** : control plane 0,10 $/cluster/h (EKS, GKE, AKS Standard), 0,60 $ en support étendu ; trop de clusters = frais et idle multipliés.

## Pourquoi Kubernetes est un sujet FinOps à part
- La facture du fournisseur voit des **nœuds** (VM), des disques, des load balancers ; elle ne voit **pas** les pods. L'allocation par namespace / label demande les métriques du cluster : voir [01 — Kubernetes (allocation)](../01-comprendre-couts-allocation/06-kubernetes.md) (requests vs usage vs max(request, usage), OpenCost, idle partagé).
- Ici, l'angle est l'**optimisation** : réduire le nombre et la taille des nœuds payés pour une même charge.

### Les trois couches de coût

| Couche | Définition | Qui la « possède » | Levier |
|---|---|---|---|
| **Usage** | CPU / mémoire réellement consommés | L'équipe applicative | Code, efficacité |
| **Slack** (sur-réservation) | Requests − usage | L'équipe (elle a réservé) | **Rightsizing des requests** |
| **Idle** du cluster | Capacité des nœuds − requests | La plateforme (ou réparti) | **Bin packing**, autoscaler, consolidation |

### Calcul pas à pas : décomposer un cluster
Cluster : 10 nœuds de 8 vCPU / 32 Go à 0,40 €/h (prix fictif) ; requests CPU totales : 48 vCPU ; usage p95 : 24 vCPU.
1. Coût : 10 × 0,40 × 730 = **2 920 €/mois** pour 80 vCPU.
2. Taux de requests : 48 ÷ 80 = **60 %** → **idle** = 40 % × 2 920 = **1 168 €/mois**.
3. Slack : (48 − 24) ÷ 80 = 30 % → **876 €/mois** réservés mais non utilisés.
4. Usage réel : 24 ÷ 80 = 30 % → seulement **876 €/mois** de travail utile sur 2 920 €.

## Des requests justes
### Requests, limits, usage

| Paramètre | Rôle | Effet coût |
|---|---|---|
| **Request** | Ce que le scheduler **réserve** sur un nœud | Détermine le nombre de nœuds ; base de l'allocation |
| **Limit** | Plafond à l'exécution | CPU au-dessus de la limit = **bridé** (throttling) ; mémoire au-dessus = **OOMKilled** |
| **Usage** | Ce qui est consommé | Seul ce qui crée de la valeur |

- Pas de request → le pod peut être placé n'importe où, l'HPA ne peut pas calculer d'utilisation CPU, l'allocation se fausse.
- Request trop haute → nœuds « pleins » sur le papier, peu utilisés en réalité, et le Cluster Autoscaler ajoute des nœuds.
- Request trop basse → contention, éviction sous pression mémoire, latence.
- Mémoire sans limit = risque pour les voisins ; règle courante : **limit mémoire = request mémoire** pour les services critiques (à adapter).

### Policies de namespace

| Objet | Portée | Usage FinOps |
|---|---|---|
| **LimitRange** | Chaque pod / conteneur / PVC d'un namespace | **Requests et limits par défaut** injectés, min / max par conteneur, ratio request/limit ; objet non conforme rejeté (`403 Forbidden`) ; validé à l'admission seulement |
| **ResourceQuota** | Total d'un namespace | Plafonne la somme des requests / limits et le nombre d'objets (garde-fou budgétaire par équipe) |

```yaml
apiVersion: v1
kind: LimitRange
metadata:
  name: defaults
  namespace: team-a
spec:
  limits:
  - type: Container
    defaultRequest: { cpu: 250m, memory: 256Mi }
    default:        { cpu: "1",  memory: 512Mi }
    max:            { cpu: "2",  memory: 2Gi }
---
apiVersion: v1
kind: ResourceQuota
metadata:
  name: quota
  namespace: team-a
spec:
  hard:
    requests.cpu: "20"
    requests.memory: 64Gi
    limits.memory: 96Gi
```

### Vertical Pod Autoscaler (VPA) : la source des recommandations
- VPA **n'est pas dans le cœur** de Kubernetes : CRD à installer (projet kubernetes/autoscaler, API `autoscaling.k8s.io/v1`), nécessite une source de métriques (Metrics Server).
- Composants : **Recommender** (calcule *Target*, *Lower bound*, *Upper bound* dans `.status.recommendation`), **Updater** (évince ou modifie en place, respecte les PodDisruptionBudgets), **Admission controller** (applique la cible aux pods créés).

| Mode (`updateMode`) | Effet |
|---|---|
| **Off** | Recommandations seulement, rien n'est appliqué → idéal pour démarrer (rapport de rightsizing) |
| **Initial** | Requests posées à la création des pods uniquement |
| **Recreate** | Évince les pods dont les requests s'écartent trop de la recommandation |
| **InPlaceOrRecreate** | Mise à jour **sans redémarrage** si possible, sinon éviction |
| **InPlace** | Sans redémarrage ni éviction, jamais de repli (alpha dans VPA 1.7.0, Kubernetes ≥ 1.33) |
| **Auto** | **Déprécié** depuis VPA 1.4.0, alias de `Recreate` |

Méthode d'ingénieur : VPA en **Off** sur 2 à 4 semaines (cycle métier complet), requests = p95 + marge, mémoire sur p99 ; déploiement progressif ; puis `Initial` ou `InPlaceOrRecreate` pour les workloads non critiques. Ne pas laisser VPA et HPA piloter **la même métrique CPU ou mémoire** sur le même workload (limite documentée du projet VPA) ; on peut combiner VPA sur la mémoire et HPA sur le CPU, ou HPA sur des métriques personnalisées ou externes.

### Calcul pas à pas : rightsizing des requests
Nœuds de 8 vCPU / 32 Go à 0,40 €/h (allocatable simplifié = capacité). 60 pods identiques.

| | Request par pod | Pods par nœud (CPU / mémoire) | Nœuds | Coût / mois |
|---|---|---|---|---|
| Avant | 1 vCPU / 2 Go | 8 / 16 → **8** (CPU limitant) | 60 ÷ 8 = 7,5 → **8** | 8 × 0,40 × 730 = **2 336 €** |
| Après (p95 0,3 vCPU / 1,2 Go + marge) | 0,4 vCPU / 1,5 Go | 20 / 21 → **20** | 60 ÷ 20 = **3** | 3 × 0,40 × 730 = **876 €** |

Économie **1 460 €/mois**, à condition que l'autoscaler ou la consolidation **retire réellement** les nœuds libérés : réduire les requests sans autoscaler ne baisse pas la facture.

### En mode « autopilot », les requests sont la facture
- **GKE Autopilot** (facturation par pod, plateforme *container-optimized* par défaut) : on paie **à la seconde** le vCPU, la mémoire et le stockage éphémère **demandés** par les pods en cours d'exécution, sans durée minimale. Autopilot applique des requests par défaut et **relève** les valeurs sous les minimums ou hors ratio CPU/mémoire.
- Non facturés : pods *pending*, pods terminés avec succès, DaemonSets système non modifiés, overhead OS, espace non alloué. **Facturés** : pods en boucle d'erreur (`CrashLoopBackOff`, `ImagePullBackOff`).
- Pods qui sélectionnent un matériel précis (GPU, série de machine) : facturation **au nœud entier** + prime de gestion Autopilot.
- Calcul (us-central1, tarif horaire par défaut : 0,0445 $/vCPU, 0,0049225 $/Gio) : pod à 0,5 vCPU / 2 Gio pendant 730 h = 0,5 × 0,0445 × 730 + 2 × 0,0049225 × 730 ≈ 16,24 + 7,19 = **23,43 $/mois** ; à 0,25 vCPU / 1 Gio ≈ **11,71 $/mois**. Diviser les requests par deux divise la facture du pod par deux.
- **EKS Auto Mode** : frais de gestion **par instance** EC2 lancée, en plus du prix de l'instance (variable selon le type).

## Bin packing : remplir les nœuds
### Principe
Remplir les nœuds existants avant d'en ajouter, pour que les nœuds sous-utilisés puissent être **vidés et retirés**.
- Le scheduler par défaut **répartit** la charge ; le plugin `NodeResourcesFit` accepte la stratégie de scoring **`MostAllocated`** (favorise les nœuds les plus alloués) ou **`RequestedToCapacityRatio`** : *« This helps prepare for scale-down of the least utilized nodes »*.
- Sur un service managé, le profil de scheduling n'est pas toujours modifiable ; le bin packing passe alors par des requests justes, la consolidation (Karpenter / NAP) ou les profils d'autoscaler (ex. profil `optimize-utilization` de GKE : placement de préférence sur les nœuds déjà très alloués, scale-down plus rapide).

```yaml
apiVersion: kubescheduler.config.k8s.io/v1
kind: KubeSchedulerConfiguration
profiles:
- pluginConfig:
  - name: NodeResourcesFit
    args:
      scoringStrategy:
        type: MostAllocated
        resources:
        - { name: cpu, weight: 1 }
        - { name: memory, weight: 1 }
```

### Ce qui empêche de bien remplir

| Obstacle | Correction |
|---|---|
| Requests gonflées | VPA Off → requests p95 |
| Ratio CPU/mémoire des pods ≠ ratio des nœuds | Choisir la famille de nœuds selon le ratio (Karpenter le fait) |
| Nœuds trop petits : overhead fixe (DaemonSets, réservations système) élevé en proportion | Nœuds plus grands, moins nombreux |
| Nœuds trop grands : un gros nœud presque vide ne peut pas être retiré | Mélange de tailles, consolidation |
| Anti-affinités et topology spread trop stricts | Les limiter aux services qui l'exigent |
| PodDisruptionBudgets trop restrictifs, stockage local, pods sans contrôleur | Bloquent l'éviction et donc le scale-down |

### GPU : partager plutôt que dédier
Kubernetes alloue les GPU **par unité entière** : un conteneur qui a besoin de 10 % d'un GPU en bloque un entier.

| Stratégie (GKE) | Isolation | Pour quoi |
|---|---|---|
| **Multi-instance GPU (MIG)** | Matérielle, jusqu'à **7** partitions par GPU compatible | Inférence concurrente, QoS stable |
| **NVIDIA MPS** | Logicielle, limites de threads et de mémoire | Petits batchs coopératifs |
| **Time-sharing** | Logicielle, **pas de limite mémoire** entre workloads | Usage intermittent (prototypage, notebooks) |
Détail du coût GPU : [08 — IA et GenAI](08-ia-genai.md).

## Autoscaling des pods et des nœuds, Karpenter
### Les étages de l'autoscaling

| Étage | Outil | Décide quoi | Base de calcul |
|---|---|---|---|
| Pods (horizontal) | **HPA** | Nombre de réplicas | Métrique ÷ cible (CPU en % des **requests**) |
| Pods (événements, jusqu'à zéro) | **KEDA** | 0 ↔ 1 (activation) puis 1 ↔ N via l'HPA | Longueur de file, messages, cron… |
| Pods (vertical) | **VPA** | Requests / limits par pod | Historique d'usage |
| Nœuds (groupes fixes) | **Cluster Autoscaler** | Nombre de nœuds par node group | Pods *pending* ; requests < seuil |
| Nœuds (juste-à-temps) | **Karpenter**, AKS **NAP** | Type, taille et nombre de nœuds | Pods *pending* ; consolidation |

### HPA : la formule
**desiredReplicas = ceil[currentReplicas × (currentMetricValue ÷ desiredMetricValue)]**
- Tolérance par défaut **0,1** : pas d'action si le ratio est entre 0,9 et 1,1.
- Boucle toutes les **15 s** ; fenêtre de stabilisation à la baisse **5 min** par défaut (anti-oscillation).
- Exemples : 4 réplicas, CPU à 90 % des requests, cible 60 % → ceil(4 × 1,5) = **6** ; à 64 % → ratio 1,07, dans la tolérance → **aucune action**.
- Requests gonflées → l'utilisation en % paraît basse → l'HPA scale **trop tard** ; requests trop basses → il scale **trop tôt** et multiplie les pods.
- Scale-to-zero natif de l'HPA seulement avec la feature gate `HPAScaleToZero` ; en pratique, **KEDA** gère le passage 0 ↔ 1.

### Cluster Autoscaler (CA)
- **Scale-up** : des pods ne peuvent être placés sur aucun nœud faute de ressources (*pending*).
- **Scale-down** : un nœud est candidat si la somme des **requests** CPU et mémoire de ses pods est **< 50 %** de son allocatable (`--scale-down-utilization-threshold`), pendant **10 min** (`--scale-down-unneeded-time`) ; pas d'évaluation pendant **10 min** après un scale-up (`--scale-down-delay-after-add`).
- Bloquent le scale-down : PDB restrictif, pods `kube-system` sans PDB, stockage local (`emptyDir` non mémoire, `hostPath`), pods sans contrôleur, pods non replaçables, annotation `cluster-autoscaler.kubernetes.io/safe-to-evict: "false"`.
- Le CA **ne regarde pas l'usage réel** : des nœuds à 30 % d'usage avec des requests à 90 % ne seront jamais retirés.

### Karpenter et AKS Node Auto Provisioning
- Karpenter crée les nœuds **à la volée** selon les requests des pods *pending* (type, taille, spot ou on-demand) et **consolide** en continu.
- `consolidationPolicy` : **`WhenEmptyOrUnderutilized`** (défaut, supprime ou remplace tout nœud dont le retrait baisse le coût), **`WhenEmpty`** (seulement les nœuds vides), **`Balanced`** (agit si l'économie dépasse la disruption) ; `consolidateAfter` (défaut `0s`, `Never` désactive).
- Ordre : nœuds **vides** (en parallèle), puis **multi-nœuds** (plusieurs retirés, éventuellement un remplaçant moins cher), puis **nœud unique**.
- Spot → spot en remplacement d'un seul nœud : au moins **15 types d'instances** possibles et la feature flag `SpotToSpotConsolidation`.
- Budgets : par défaut **`nodes: 10%`** ; annotation `karpenter.sh/do-not-disrupt` sur un pod pour le protéger de la consolidation.
- **AKS NAP** : *« based on the open-source Karpenter »* ; utilise les requests des pods *pending* pour choisir la configuration de VM *« in the most efficient and cost-effective manner »* ; préconfiguré dans **AKS Automatic**, à activer dans AKS Standard. Limites : pas de nœuds Windows, pas de service principal (identité managée), cluster NAP non arrêtable.

```yaml
apiVersion: karpenter.sh/v1
kind: NodePool
metadata:
  name: general
spec:
  template:
    spec:
      requirements:
      - key: karpenter.sh/capacity-type
        operator: In
        values: ["spot", "on-demand"]   # spot en priorité, repli on-demand
      - key: kubernetes.io/arch
        operator: In
        values: ["amd64", "arm64"]      # ouvre la porte à ARM
      nodeClassRef: { group: karpenter.k8s.aws, kind: EC2NodeClass, name: default }
  disruption:
    consolidationPolicy: WhenEmptyOrUnderutilized
    consolidateAfter: 5m
  limits:
    cpu: "400"                          # plafond de capacité du pool
```

### Node pools spot
- Workloads tolérants (batch, workers sans état, CI) sur un pool **spot**, isolés par **taints / tolerations** ; sur AKS, un pool spot porte la taint `kubernetes.azure.com/scalesetpriority=spot:NoSchedule`.
- Garder les composants critiques (ingress, bases, contrôleurs) sur un pool on-demand.
- PodDisruptionBudgets et réplicas sur plusieurs nœuds pour absorber les évictions.

### Namespaces inactifs et environnements éphémères
- Dev / test réduits à **zéro réplica** hors heures (scale planifié, KEDA cron) : l'autoscaler retire ensuite les nœuds.
- **TTL** sur les environnements de preview (une branche = un namespace supprimé à la fusion).
- Calcul : 30 namespaces de dev à 4 vCPU de requests chacun, utilisés 60 h sur 168 → 120 vCPU réservés 24/7 ; en scale-to-zero hors heures, ≈ 64 % de la capacité correspondante libérable.

## Les frais fixes de cluster

| Service | Control plane | Remarques |
|---|---|---|
| **EKS** | **0,10 $/cluster/h** ; **0,60 $/h** en support étendu d'une version | Provisioned Control Plane (XL à 8XL) en plus pour les très gros clusters ; Auto Mode = frais par instance |
| **GKE** | **0,10 $/cluster/h** (tous modes) ; **0,60 $/h** sur le canal Extended | Crédit gratuit **74,40 $/mois** par billing account (= 1 cluster zonal ou Autopilot), non reportable, pas pour les clusters régionaux |
| **AKS Free** | Gestion **gratuite**, pas de SLA financier | Jusqu'à 1 000 nœuds (recommandé < 10 nœuds) |
| **AKS Standard** | **0,10 $/cluster/h** | SLA API server 99,95 % avec zones / 99,9 % sans ; jusqu'à 5 000 nœuds |
| **AKS Premium** | Payant, au-dessus du Standard | Standard + **LTS** 24 mois |

### Calcul pas à pas : la prolifération de clusters
30 petits clusters EKS (un par équipe et par environnement).
1. Control plane : 30 × 0,10 × 730 = **2 190 $/mois**.
2. Si 20 d'entre eux restent sur une version en **support étendu** : 20 × 0,50 × 730 = **7 300 $/mois** de surcoût, évitable en montant de version.
3. Consolidation en 3 clusters multi-tenants (namespaces, quotas, RBAC) : 3 × 0,10 × 730 = 219 $/mois, soit **1 971 $/mois** d'économie sur le control plane seul, plus l'idle et les DaemonSets dupliqués (monitoring, sécurité) sur 27 clusters.
4. Contrepartie : isolation, rayon d'impact, conformité. C'est un arbitrage de l'Iron Triangle, pas une règle absolue ([01 — Iron Triangle](01-iron-triangle.md)).

## Tableaux de comparaison / de décision

| Symptôme | Cause probable | Action |
|---|---|---|
| Nœuds à 30 % d'usage, pods *pending*, le CA ajoute des nœuds | Requests gonflées | Rightsizing des requests (VPA Off) |
| Nœuds à moitié vides qui ne disparaissent jamais | Pas de scale-down : PDB, stockage local, `safe-to-evict: false` | Corriger les bloqueurs, consolidation |
| Beaucoup de types de pods différents, node groups figés | Mauvais ajustement taille / ratio | Karpenter / NAP |
| Facture GKE Autopilot élevée | Requests par défaut ou relevées | Poser des requests justes |
| Charge pilotée par une file | HPA CPU inadapté | KEDA sur la longueur de file, min 0 |
| Dev allumé la nuit | Réplicas permanents | Scale planifié à 0 |
| 1 GPU par conteneur pour de l'inférence légère | Allocation par GPU entier | MIG, time-sharing, MPS |
| 40 clusters pour 40 équipes | Prolifération | Multi-tenancy, moins de clusters |

| Outil | Agit sur | Réduit la facture si… |
|---|---|---|
| VPA | Requests | …un autoscaler de nœuds retire la capacité libérée |
| HPA / KEDA | Réplicas | …les nœuds suivent (CA, Karpenter) |
| Cluster Autoscaler | Nœuds d'un groupe | …les requests sont justes |
| Karpenter / NAP | Type et nombre de nœuds | …les requests sont justes et la disruption est permise |

## Pièges d'examen
- Augmenter les **limits** pour régler des pods *pending* → faux : le placement dépend des **requests**.
- Acheter des engagements sur tous les nœuds d'un cluster surdimensionné → verrouille le gaspillage ; rightsizer d'abord.
- Croire que le Cluster Autoscaler retire un nœud peu **utilisé** : il regarde les **requests**.
- Rightsizer les requests sans autoscaler de nœuds : la facture ne bouge pas.
- Allouer le coût sur l'usage seul : l'idle reste non alloué et pousse à sur-réserver ([01](../01-comprendre-couts-allocation/06-kubernetes.md)).
- VPA en mode `Auto` présenté comme recommandé : il est **déprécié** (alias de `Recreate`).
- Multiplier les clusters « pour isoler » sans compter les frais de control plane, l'idle et les add-ons dupliqués.
- Rester en **support étendu** : 0,60 $/h au lieu de 0,10 $/h par cluster sur EKS et GKE.
- Spot pour tout le cluster, y compris ingress et bases → indisponibilités ; pools séparés.
- GKE Autopilot : penser que les pods en `CrashLoopBackOff` ne coûtent rien → ils sont facturés.

## Questions flash
1. Sur quoi le Cluster Autoscaler décide-t-il qu'un nœud est retirable ?
<details><summary>Réponse</summary>

Somme des **requests** CPU et mémoire < **50 %** de l'allocatable pendant **10 min** (défauts), et pods déplaçables ; pas l'usage réel.
</details>

2. Formule de l'HPA et tolérance par défaut ?
<details><summary>Réponse</summary>

desiredReplicas = ceil[currentReplicas × (valeur actuelle ÷ valeur cible)] ; tolérance **0,1**.
</details>

3. 4 réplicas à 90 % de CPU (en % des requests), cible 60 % : combien de réplicas ?
<details><summary>Réponse</summary>

ceil(4 × 90 ÷ 60) = **6**.
</details>

4. Cluster de 80 vCPU à 2 920 €/mois, requests 48 vCPU : coût de l'idle ?
<details><summary>Réponse</summary>

(80 − 48) ÷ 80 = 40 % → **1 168 €/mois**.
</details>

5. Quel mode VPA pour commencer un programme de rightsizing ?
<details><summary>Réponse</summary>

**Off** : recommandations sans modification des pods ; on applique ensuite par vagues.
</details>

6. Politique de consolidation Karpenter par défaut ?
<details><summary>Réponse</summary>

**WhenEmptyOrUnderutilized** (supprime ou remplace tout nœud dont le retrait baisse le coût), avec un budget de disruption par défaut de **10 %** des nœuds.
</details>

7. Comment GKE Autopilot facture-t-il les pods généralistes ?
<details><summary>Réponse</summary>

À la seconde, sur le **vCPU, la mémoire et le stockage éphémère demandés** par les pods en exécution, sans minimum de durée ; les requests deviennent la facture.
</details>

8. Frais de control plane de 30 clusters EKS en support standard ?
<details><summary>Réponse</summary>

30 × 0,10 × 730 = **2 190 $/mois** (0,60 $/h par cluster en support étendu).
</details>

9. Différence LimitRange / ResourceQuota ?
<details><summary>Réponse</summary>

**LimitRange** : défauts et bornes **par conteneur / pod** d'un namespace ; **ResourceQuota** : plafond **total** du namespace.
</details>

10. Pourquoi partager un GPU (MIG, time-sharing) réduit-il le coût ?
<details><summary>Réponse</summary>

Kubernetes alloue les GPU par unité entière ; le partage évite de payer un GPU complet pour un conteneur qui n'en utilise qu'une fraction (MIG : jusqu'à 7 partitions isolées).
</details>

## Sources
- https://github.com/kubernetes/autoscaler/blob/master/cluster-autoscaler/FAQ.md — scale-up / scale-down, seuil 50 %, 10 min, bloqueurs
- https://karpenter.sh/docs/concepts/disruption/ — consolidation, politiques, budgets 10 %, spot-to-spot 15 types, do-not-disrupt
- https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/ — formule, tolérance 0,1, stabilisation 5 min, requests
- https://kubernetes.io/docs/concepts/workloads/autoscaling/vertical-pod-autoscale/ — composants et modes VPA, `Auto` déprécié
- https://kubernetes.io/docs/concepts/scheduling-eviction/resource-bin-packing/ — `MostAllocated`, `RequestedToCapacityRatio`
- https://kubernetes.io/docs/concepts/policy/limit-range/ — LimitRange vs ResourceQuota
- https://keda.sh/docs/latest/concepts/scaling-deployments/ — activation 0 ↔ 1, HPA 1 ↔ N
- https://learn.microsoft.com/en-us/azure/aks/node-auto-provisioning — NAP basé sur Karpenter, limites
- https://learn.microsoft.com/en-us/azure/aks/free-standard-pricing-tiers — tiers Free / Standard / Premium, SLA, nœuds
- https://learn.microsoft.com/en-us/azure/architecture/aws-professional/eks-to-aks/cost-management — AKS Standard : 0,10 $ par cluster et par heure
- https://github.com/kubernetes/autoscaler/blob/master/vertical-pod-autoscaler/docs/known-limitations.md — VPA et HPA pas sur la même métrique CPU ou mémoire
- https://docs.cloud.google.com/kubernetes-engine/docs/concepts/cluster-autoscaler — profil `optimize-utilization` (placement sur nœuds très alloués, scale-down plus agressif)
- https://aws.amazon.com/eks/pricing/ — 0,10 $ / 0,60 $ par cluster et par heure, Auto Mode, Provisioned Control Plane
- https://cloud.google.com/kubernetes-engine/pricing — frais de gestion, crédit 74,40 $, Autopilot facturé aux requests
- https://docs.cloud.google.com/kubernetes-engine/docs/concepts/timesharing-gpus — MIG, MPS, time-sharing
- Fiche parente [02 — Optimiser l'usage](../02-optimisation-usage.md) §8 et §9 (questions Q4)
