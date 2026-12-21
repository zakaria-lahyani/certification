# Kubernetes — FinOps Certified Engineer
> Fiche détaillée du sujet « Kubernetes » de la mind map de [01 — Comprendre les coûts et les allouer](../01-comprendre-couts-allocation.md). Domaine officiel : **Data** (thème du cours FCE : allocation des coûts de conteneurs), capability **Allocation** du domaine *Understand Usage & Cost*.

## L'essentiel en 5 lignes
- La facture voit des **nœuds** (VM), pas des pods : il faut combiner **facture + métriques Kubernetes + labels** pour allouer.
- Trois bases : **requests** (le réservé), **usage** réel, **max(request, usage)** ; OpenCost et AWS split cost allocation utilisent le **max**, qui fait payer à la fois le réservé et le burst.
- **Idle** = coût des nœuds − coût alloué aux workloads (*Cluster Idle Cost = Cluster Asset Costs − Workload Costs*) ; qui le paie est une **décision explicite** (*« Who pays for the rest? »*).
- **Overhead partagé** : control plane managé (0,10 $/cluster/h sur EKS et GKE), `kube-system`, DaemonSets, ingress / LB, observabilité, sécurité → règle de coût partagé (uniforme, proportionnelle ou métrique).
- Namespace obligatoire sur les gros clusters ; labels `team`, `app`, `env`, `cost-center` **alignés sur les tags cloud** ; commencer simple (proportionnel) puis Crawl → Walk → Run.

Optimisation des clusters (requests, autoscaling, bin packing) : voir [Kubernetes côté usage](../02-optimisation-usage/07-kubernetes.md). Ici : **allocation** du coût.

## Pourquoi c'est difficile
- Un nœud porte des pods de plusieurs équipes ; un pod vit parfois quelques minutes ; les tags cloud ne descendent pas au pod.
- Le paper FinOps *Calculating Container Costs* : la correspondance un tag = un propriétaire **ne tient plus** ; il faut joindre la donnée de facturation aux métriques Kubernetes et aux métadonnées de workload.
- Coûts « satellites » à ne pas oublier (paper FinOps) : gestion et exploitation du cluster, stockage (OS hôte, sauvegardes), licences (BYOL), observabilité, sécurité, services d'edge (load balancers, WAF).

## Requests vs usage
| Méthode | Principe | + | − |
|---|---|---|---|
| **Requests** | Coût = ressources demandées × prix unitaire | *« Allocate all costs »* du réservé ; incite à ne demander que le nécessaire | Requests absentes ou sous-déclarées faussent tout |
| **Usage réel** | Coût = ressources consommées × prix unitaire | *« Each team / app only pays for what they use »* | L'**idle** reste non alloué ; n'incite pas à réduire les requests |
| **max(request, usage)** | Le plus grand des deux, par conteneur et par période | Couvre le réservé **et** le burst | Plus difficile à expliquer |
| **Proportionnel simple** | Part du cluster par namespace (ex. 25 % chacun) | Simple, premier showback | Grossier |

### Prix unitaire d'un nœud
- Coût du nœud **amorti** (`EffectiveCost`, engagements inclus) réparti entre CPU, mémoire et éventuellement GPU.
- OpenCost : CPU cost = cores × duration × price ; RAM cost = ram bytes × duration × price.
- La clé de répartition CPU / mémoire est une **convention** à documenter (ratio de prix du fournisseur, ou ratio fixe comme 2/3 CPU, 1/3 mémoire dans l'exercice ci-dessous).

### Ce que fait AWS split cost allocation (EKS, ECS)
- Coût par pod ou tâche à partir du **coût amorti de l'instance EC2** et du pourcentage de CPU et mémoire (et accélérateurs GPU, Trainium, Inferentia sur EKS) consommés.
- `split_line_item_split_usage` = **maximum** de `split_line_item_reserved_usage` (le configuré) et `split_line_item_actual_usage` (le consommé).
- `split_line_item_split_cost` = coût alloué au pod (amortissement des RI / savings plans inclus) ; `split_line_item_unused_cost` = coût des ressources de l'instance **non utilisées** (l'idle) ; versions `net_*` après remises, `public_on_demand_*` au tarif public.
- `split_line_item_parent_resource_id` = l'instance EC2 qui portait le pod.
- Tags générés : `aws:eks:cluster-name`, `aws:eks:namespace`, `aws:eks:node`, `aws:eks:workload-name`, `aws:eks:workload-type`, `aws:eks:deployment` (activés par défaut).
- Activation : **Cost Management preferences** (EKS, ECS) + export CUR 2.0 avec *split cost allocation data*.
- Volume : **2 lignes par pod et par heure** (CPU, mémoire ; 3 avec accélérateur). 1 000 pods de moins d'une heure → (1 000 × 1 × 2) × 24 = **48 000 lignes / jour**.
- Piège : la ligne de l'instance **garde son coût total** et les lignes de split s'ajoutent ; sommer `line_item_unblended_cost` de l'instance et `split_cost` des pods compte deux fois.

## Idle et overhead
### Idle
- OpenCost : **Cluster Idle Cost = Cluster Asset Costs − Workload Costs** ; **Idle % = Idle Cost / Resource Allocation Costs** (exclure les ressources facturées seulement à l'usage, comme l'egress).
- L'idle dépend de la méthode : il est **maximal** en usage réel, plus faible en requests, **minimal** en max(request, usage).
- Options : budget central de la plateforme ; redistribution **au prorata** ; affichage **à part** pour pousser l'optimisation (bin packing, autoscaling). Le paper FinOps pose la question sans trancher et rappelle que viser 100 % d'utilisation est irréaliste.

### Overhead partagé
| Élément | Exemple de coût | Règle suggérée |
|---|---|---|
| Control plane managé | EKS 0,10 $/h (0,60 $/h en support étendu) ; GKE 0,10 $/h (crédit de 74,40 $/mois par compte de facturation) | Partagé, proportionnel |
| `kube-system`, DaemonSets (agents de logs, sécurité, CNI) | CPU / mémoire réservés sur chaque nœud | Partagé, proportionnel au coût direct |
| Ingress, load balancers | Heure + Go / connexions | Proxy : requêtes ou octets par service |
| Observabilité | Go de logs et métriques ingérés | Proxy : volume par namespace |
| Stockage persistant | Capacité demandée par PVC | **Direct** : rattaché au pod / namespace du PVC |
| Réseau | Octets entre zones, régions, Internet | Direct si mesuré par pod, sinon proxy |

Méthodes OpenCost pour les coûts partagés (`kube-system`, idle, overhead) : **uniforme** entre locataires, **proportionnelle** à leur consommation d'actifs, ou **métrique personnalisée** (ex. octets d'egress).

## Namespace et labels
- **Namespace** : unité d'isolation et d'allocation ; *« enforced namespacing for large clusters »* (exemple du paper FinOps).
- **Labels** : `team`, `app`, `env`, `cost-center` ; *« align with internal cost centers »* et **unifier avec les tags cloud** (mêmes clés, mêmes valeurs).
- **Faire respecter** : contrôleur d'admission ou policy engine (OPA Gatekeeper, Kyverno) qui refuse un Deployment sans label `team` ; labels posés par les templates Helm / Kustomize.
- Un workload sans label tombe dans un **« (unallocated) »** visible, jamais silencieusement réparti.

```yaml
# Labels de coût alignés sur les tags cloud
apiVersion: apps/v1
kind: Deployment
metadata:
  name: orders-api
  namespace: web
  labels: { team: web, app: orders-api, env: prod, cost-center: cc-1042 }
spec:
  template:
    metadata:
      labels: { team: web, app: orders-api, env: prod, cost-center: cc-1042 }
    spec:
      containers:
        - name: api
          image: example/orders-api:1.4
          resources:
            requests: { cpu: "500m", memory: "1Gi" }   # base de l'allocation par requests
            limits:   { memory: "1Gi" }
```

## OpenCost
- **Spécification** et outil open source (projet CNCF) de mesure et d'allocation des coûts Kubernetes.
- **Total Cluster Costs = Cluster Asset Costs + Cluster Overhead Costs** ; actifs facturés à l'allocation (*Amount × Duration × HourlyRate*, ex. CPU) ou à l'usage (*Amount × UnitRate*, ex. Go d'egress) ; overhead = frais de gestion du cluster, frais d'opérateur.
- Coût calculé **au niveau du conteneur** puis agrégé : container, pod, deployment, statefulset, job, controller, **label**, annotation, **namespace**, cluster.
- Par ressource : CPU, mémoire, GPU = **max(demandé, utilisé)** ; stockage = capacité demandée du PVC ; réseau = octets entre zones, régions, Internet ; load balancers = nombre + connexions / octets.
- Pods en **Running** comptés au max(usage, request) ; pas de ressources comptées pour un pod en `ImagePullBackOff`.

### Les sources côte à côte
| Source | Grain | Méthode | Idle |
|---|---|---|---|
| OpenCost | Conteneur → agrégats | max(request, usage) | *Cluster idle cost* explicite |
| AWS split cost allocation (CUR) | Pod / tâche, heure | max(reserved, actual) | `unused_cost` |
| FOCUS `Allocated*` (1.3+) | Selon le fournisseur | Documentée par `AllocatedMethodId` | `AllocatedResourceId` null |
| Proportionnel maison | Namespace, mois | Part du CPU ou du namespace | Central |

## Exercice chiffré (repris du lab de la fiche parente)
Cluster partagé `aks-01` : **2 400 €/mois**, capacité **48 vCPU / 192 GiB**. Convention : 1 600 € pour le CPU (**33,33 €/vCPU**), 800 € pour la mémoire (**4,1667 €/GiB**).

| Namespace | Request vCPU / GiB | Usage moyen vCPU / GiB |
|---|---|---|
| web | 16 / 64 | 10 / 40 |
| data | 8 / 32 | 12 / 36 |
| ml | 8 / 16 | 4 / 8 |
| kube-system | 4 / 8 | 4 / 8 |

Travail : coût par namespace selon (a) requests, (b) usage, (c) max(request, usage) ; idle de chaque méthode ; puis répartir idle + `kube-system` au prorata de (c) entre web, data, ml.

<details><summary>Solution</summary>

| Namespace | (a) Requests | (b) Usage | (c) max |
|---|---|---|---|
| web | 800,00 | 500,00 | 800,00 |
| data | 400,00 | 550,00 | 550,00 (CPU 12 × 33,33 + mém. 36 × 4,17) |
| ml | 333,33 | 166,67 | 333,33 |
| kube-system | 166,67 | 166,67 | 166,67 |
| **Alloué** | 1 700,00 | 1 383,33 | 1 850,00 |
| **Idle** | **700,00** | **1 016,67** | **550,00** |

Répartition (c) : coût partagé = idle 550 + kube-system 166,67 = **716,67 €** ; base web + data + ml = 1 683,33.

| Équipe | Direct (c) | Part | Partagé | **Total** |
|---|---|---|---|---|
| web | 800,00 | 47,52 % | 340,59 | **1 140,59** |
| data | 550,00 | 32,67 % | 234,16 | **784,16** |
| ml | 333,33 | 19,80 % | 141,91 | **475,25** |
| **Total** | | | 716,67 | **2 400,00** |

Lecture : à l'usage, data (qui dépasse ses requests) paierait plus que web alors que web bloque 16 vCPU. Le max fait payer le burst **et** le réservé ; l'idle restant reste à décider (central ou prorata).
</details>

### Requête type : du nœud au namespace
```sql
-- Coût par namespace à partir d'une table de métriques (pod_hours) et du coût amorti des nœuds
WITH node_price AS (
  SELECT ResourceId AS node_id,
         SUM(EffectiveCost) * 2/3 / SUM(x_vcpu_hours)   AS eur_per_vcpu_h,   -- convention 2/3 CPU
         SUM(EffectiveCost) * 1/3 / SUM(x_gib_hours)    AS eur_per_gib_h
  FROM focus_nodes GROUP BY ResourceId)
SELECT p.namespace,
       SUM(GREATEST(p.cpu_request, p.cpu_usage) * n.eur_per_vcpu_h
         + GREATEST(p.mem_request_gib, p.mem_usage_gib) * n.eur_per_gib_h) AS allocated_eur
FROM pod_hours p JOIN node_price n USING (node_id)
GROUP BY p.namespace ORDER BY allocated_eur DESC;
-- idle = Σ EffectiveCost des nœuds − Σ allocated_eur
```
(`x_vcpu_hours` et `x_gib_hours` sont des colonnes d'enrichissement maison, d'où le préfixe `x_`.)

## Cas particuliers
- **GPU** : ressource chère et indivisible par défaut ; OpenCost l'alloue au max(demandé, utilisé). AWS split cost allocation couvre les GPU NVIDIA / AMD et les accélérateurs Trainium / Inferentia sur EKS (3 lignes par pod et par heure).
- **Stockage persistant** : coût **direct** du namespace propriétaire du PVC (capacité demandée), pas un overhead.
- **Jobs éphémères** : la durée de vie du pod compte ; un label de job ou de pipeline est indispensable pour regrouper des milliers de pods courts.
- **Engagements** sur les nœuds : utiliser le coût **amorti** du nœud ; sinon un mois d'achat d'engagement gonfle le prix unitaire de tous les pods.

## Crawl / Walk / Run de l'allocation K8s (paper FinOps : « start simple »)
| Niveau | Pratique |
|---|---|
| Crawl | Cluster par équipe ou namespace ; partage **proportionnel** simple ; idle au central |
| Walk | Requests obligatoires ; allocation par requests ou max ; labels imposés ; idle visible |
| Run | OpenCost ou split du fournisseur au grain pod / heure, rapproché de la facture amortie ; idle et overhead répartis par règle ; coût dans les tableaux de bord des équipes |

## Tableaux de comparaison / de décision
| Situation | Méthode |
|---|---|
| Requests bien posées, objectif : responsabiliser sur le réservé | **Requests** + idle montré à part |
| Workloads qui dépassent leurs requests | **max(request, usage)** |
| Cluster mutualisé, équipes immatures, premier showback | **Proportionnel** simple (CPU ou namespace), idle au central |
| Jobs batch / éphémères | Usage (ou request) × durée par job, label de job obligatoire |
| EKS / ECS, besoin du coût par pod dans la facture | AWS **split cost allocation data** |
| Multi-cloud, besoin d'une méthode homogène | **OpenCost** sur chaque cluster |

## Pièges d'examen
- « Allouer à l'usage réel répartit 100 % du coût » → **faux** : l'idle reste.
- « L'idle est une erreur de facturation » → non, c'est de la capacité payée non allouée.
- « Requests seules sont équitables » → le burst au-delà des requests devient gratuit.
- « kube-system doit porter tout l'idle » → non, c'est un overhead parmi d'autres.
- Oublier le control plane, les DaemonSets, l'observabilité dans le coût du cluster.
- Sommer ligne d'instance et lignes de split dans le CUR : double comptage.
- Labels K8s différents des tags cloud (`team` vs `Team`) : rapports impossibles à joindre.
- Viser 100 % d'utilisation : irréaliste selon le paper FinOps.

## Questions flash
1. Comment OpenCost calcule-t-il le coût CPU d'un workload ?
<details><summary>Réponse</summary>

Sur **max(request, usage)** des cœurs, au niveau du conteneur, × durée × prix.
</details>

2. Formule de l'idle d'un cluster selon OpenCost ?
<details><summary>Réponse</summary>

Cluster Idle Cost = Cluster Asset Costs − Workload Costs.
</details>

3. Quelle colonne CUR donne l'usage alloué à un pod et comment est-elle définie ?
<details><summary>Réponse</summary>

`split_line_item_split_usage` = maximum de `reserved_usage` et `actual_usage`.
</details>

4. Que contient `split_line_item_unused_cost` ?
<details><summary>Réponse</summary>

Le coût des ressources de l'instance EC2 non utilisées sur la période (l'idle), amortissement inclus.
</details>

5. Combien de lignes CUR ajoute un pod par heure avec split cost allocation ?
<details><summary>Réponse</summary>

2 (CPU et mémoire), 3 avec un accélérateur.
</details>

6. Cluster à 10 000, allocations par requests à 7 000 : que sont les 3 000 restants ?
<details><summary>Réponse</summary>

L'**idle** : à rendre visible et à traiter par une règle explicite (central ou prorata).
</details>

7. Trois méthodes OpenCost pour répartir les coûts partagés ?
<details><summary>Réponse</summary>

Uniforme, proportionnelle à la consommation, métrique personnalisée (ex. octets d'egress).
</details>

8. Quels labels le paper FinOps recommande-t-il ?
<details><summary>Réponse</summary>

Équipe, centre de coût, application, environnement, alignés sur les tags cloud.
</details>

9. Dans l'exercice, quel est l'idle avec la méthode max ?
<details><summary>Réponse</summary>

2 400 − 1 850 = **550 €**.
</details>

10. Frais de control plane d'un cluster GKE et crédit gratuit ?
<details><summary>Réponse</summary>

0,10 $/cluster/h ; crédit de 74,40 $/mois par compte de facturation (Autopilot ou zonal).
</details>

## Sources
- https://opencost.io/docs/specification — Total Cluster Costs, max(request, usage), idle, agrégations, coûts partagés
- https://www.finops.org/wg/calculating-container-costs/ — requests vs usage, « Who pays for the rest? », coûts satellites, labels, Crawl/Walk/Run
- https://docs.aws.amazon.com/cur/latest/userguide/split-cost-allocation-data.html — split cost allocation EKS / ECS, tags `aws:eks:*`, volume de lignes, ligne d'instance conservée
- https://docs.aws.amazon.com/cur/latest/userguide/table-dictionary-cur2-split-line-item.html — colonnes `split_line_item_*`, split_usage = max(reserved, actual)
- https://aws.amazon.com/eks/pricing/ — 0,10 $ / 0,60 $ par cluster et par heure
- https://cloud.google.com/kubernetes-engine/pricing — 0,10 $/h, crédit 74,40 $/mois
- https://focus.finops.org/docs/specification/v1-5/features/data-generator-calculated-split-cost-allocation/ — `Allocated*`
