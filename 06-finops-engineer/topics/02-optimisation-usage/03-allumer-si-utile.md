# N'allumer que quand c'est utile — FinOps Certified Engineer
> Fiche détaillée du sujet « Allumer si utile » de la mind map de [02 — Optimiser l'usage](../02-optimisation-usage.md). Domaine officiel : **Optimizations** (côté usage ; capability **Usage Optimization**, activités *Workload management* et *Scaling*).

## L'essentiel en 5 lignes
- **Principe** : une ressource ne tourne que lorsqu'elle sert ; on éteint le hors prod, on suit la demande, on descend à zéro.
- **Hors prod en heures ouvrées** : 12 h × 5 j = 60 h sur 168 h, soit environ 64 % de compute économisé.
- **Stop ≠ Deallocate** : sur Azure, seul *Stopped (deallocated)* arrête la facture compute ; disques et IP publiques restent facturés.
- **Auto-scaling Efficiency Rate** = coût à capacité maximale ÷ coût autoscalé, pour la même demande ; plus haut = mieux.
- **Scale-to-zero** pour l'intermittent (Flex Consumption, Container Apps, SQL serverless auto-pause) ; le prix à payer est le cold start.

## Planifier l'arrêt du hors production
### Ce que dit le Framework
- *Workload management* (Usage Optimization) : faire tourner les ressources **seulement quand c'est nécessaire** ; les environnements de pré-production doivent avoir un **start/stop planifié** quand c'est faisable ; pour les services élastiques, **contrôler ce qui déclenche les exécutions** (fonctions, appels d'IA).
- Cible n° 1 : dev, test, recette, sandboxes, clusters interactifs d'analyse. La production user-facing ne s'éteint pas ; elle **scale**.

### Le calcul à connaître
Une semaine = **168 h** ; un mois moyen = **730 h** (8 760 h ÷ 12).

| Plage d'allumage | Heures / semaine | Heures / mois | Économie compute |
|---|---|---|---|
| 24/7 | 168 | 730 | — |
| 12 h × 5 j | 60 | 60 × 52 ÷ 12 = **260** | 1 − 60/168 = **64,3 %** |
| 10 h × 5 j | 50 | 50 × 52 ÷ 12 ≈ **216,7** | 1 − 50/168 = **70,2 %** |
| 8 h × 5 j | 40 | ≈ 173,3 | **76,2 %** |

Second repère, à ne pas confondre avec le premier : 10 h × 5 j ≈ **217 h facturées par mois au lieu de 730**, soit ≈ 70 % d'économie.

Exemple : 20 VMs de dev à 0,25 $/h, 24/7 → 10 h × 5 j.
1. Avant : 20 × 0,25 × 730 = **3 650 $/mois**.
2. Après : 20 × 0,25 × 217 = **1 085 $/mois**.
3. Économie : **2 565 $/mois** (≈ 70 %), soit ≈ 30 780 $/an.
4. Ajustements réalistes : jours fériés (encore moins d'heures), mais aussi heures de **démarrage avant** l'arrivée des équipes et exceptions (déploiement de nuit).

### Stop ≠ Deallocate (Azure)

| Power state | Ce qui se passe | Compute facturé ? |
|---|---|---|
| Running, Starting, Stopping | VM allumée ou en transition | **Oui** |
| **Stopped** (*Stopped (Allocated)*, *PoweredOff*) | Arrêt depuis l'OS invité ou API `PowerOff` ; la VM **garde son hôte** | **Oui** |
| Deallocating | Transition vers désalloué | Non |
| **Stopped (deallocated)** | La VM a **libéré** le matériel | **Non** |
| **Hibernated (deallocated)** | Mémoire sauvegardée sur disque, matériel libéré | **Non** |

- Disques managés et réseau (IP publiques) **continuent d'être facturés** même désalloués.
- *Hibernated (deallocated)* libère aussi le matériel : compute non facturé.
- Une IP publique **dynamique** est libérée à la désallocation ; une IP **statique** (seule possibilité en SKU Standard) reste réservée et facturée.
- Commandes :
```bash
az vm stop -g rg-dev -n vm-dev01         # Stopped : TOUJOURS facturée
az vm deallocate -g rg-dev -n vm-dev01   # Stopped (deallocated) : compute non facturé
az vm get-instance-view -g rg-dev -n vm-dev01 \
  --query "instanceView.statuses[1].displayStatus" -o tsv
```
- Détails AZ-104 : [Machines virtuelles](../../../04-az-104/topics/03-compute/02-vm.md).

### Outils de planification

| Outil | Portée | Points clés |
|---|---|---|
| **Auto-shutdown** de VM (Azure) | Une VM | Heure d'arrêt quotidienne ; fuseau **UTC par défaut** ; notification avant arrêt par e-mail ou webhook ; ne redémarre pas seul. Contrôler l'état obtenu avec `az vm get-instance-view` |
| **Start/Stop VMs v2** (Azure) | Abonnements, groupes de ressources ou liste de VMs | Basé sur **Azure Functions + Logic Apps** ; scénarios **Scheduled**, **Sequenced** (tags `sequencestart` / `sequencestop`), **AutoStop** (arrêt sur alerte CPU) ; facturé selon les services déployés |
| Start/Stop VMs v2 (suite) | — | Déploiement avec le rôle **Owner** ; **plus aucun développement** de fonctionnalités (maintenance seulement) |
| Runbooks Azure Automation, Logic Apps | Libre | Scripts sur mesure (tags de planning) |
| **Instance Scheduler on AWS** | EC2, RDS | Solution AWS déployée dans le compte : démarre et arrête les ressources selon des plannings associés par **tag** |
| Arrêt RDS (AWS) | Base RDS | Arrêt temporaire **jusqu'à 7 jours** (redémarrage automatique ensuite) |
| Instance schedules (Google Cloud) | VMs Compute Engine | Planning de démarrage / arrêt attaché aux VMs |
| Databricks | Clusters, SQL warehouses | **Auto-termination** du compute interactif ; SQL warehouse serverless : auto stop **10 min** par défaut (voir [Coûts DE Pro](../../../02-databricks-de-professional/topics/05-cost-performance/07-couts.md)) |
| AKS | Cluster | `az aks stop` / `az aks start` pour un cluster de dev entier ; namespaces mis à zéro hors heures (voir [07 — Kubernetes](07-kubernetes.md)) |

```bash
# Auto-shutdown quotidien à 19 h 00 UTC (heure au format HHMM)
az vm auto-shutdown -g rg-dev -n vm-dev01 --time 1900
```

### Industrialiser
- Un **tag de planning** obligatoire sur le hors prod (ex. `schedule=office-hours`, `schedule=always-on` avec justification), imposé par policy (voir [Policy as code](../05-automatisation-gouvernance/03-policy-as-code.md)).
- Un rapport hebdomadaire des VMs hors prod allumées la nuit, par propriétaire.
- Attention aux **engagements** : arrêter la nuit une VM couverte par une réservation fait **baisser l'utilisation** de la réservation. Ce n'est rentable que si la réservation se réaffecte ou si l'on réserve moins (voir [03 — Optimiser le tarif](../03-optimisation-tarif/02-application.md)).

## Autoscaling : suivre la demande
### Horizontal ou vertical

| Type | Principe | Quand | Outils |
|---|---|---|---|
| **Horizontal** (scale out / in) | Ajouter / retirer des instances | Charge variable, application **sans état** | VMSS autoscale, App Service, HPA Kubernetes, autoscaling Databricks |
| **Vertical** (scale up / down) | Changer la taille d'une instance | Application difficile à distribuer | Changement de taille (souvent avec **redémarrage**), VPA Kubernetes |

- Dimensionner au pic = **payer le pic 24/7**. L'autoscaling transforme une capacité fixe en capacité qui suit la demande.

### Auto-scaling Efficiency Rate (KPI officiel)
**Auto-scaling Efficiency Rate = coût d'un fonctionnement à capacité maximale pour satisfaire la demande ÷ coût du fonctionnement autoscalé pour la même demande.** Plus haut = scaling plus efficace.

Exemple : front web, pic à **16 instances** (heures ouvrées), **0,30 €/h** par instance (prix fictif).
1. Capacité maximale permanente : 16 × 730 × 0,30 = **3 504 €/mois**.
2. Autoscalé : 4 380 instance-heures sur le mois (6 instances en moyenne) → 4 380 × 0,30 = **1 314 €/mois**.
3. Taux = 3 504 ÷ 1 314 ≈ **2,67** ; économie = **2 190 €/mois**.
4. Si le minimum est réglé à 12 instances « par sécurité » : au moins 12 × 730 = 8 760 instance-heures → ≥ 2 628 €/mois, taux ≤ 1,33. **Un minimum trop haut annule le gain.**

### Bien régler un autoscaling (Azure Monitor autoscale)

| Bonne pratique (doc Microsoft) | Pourquoi |
|---|---|
| **Min ≠ max**, avec une marge | Min = max = 2 → aucune action possible |
| Toujours une règle de **scale-out ET** une de **scale-in** | Sinon on ne redescend jamais : pas d'économie |
| Même **métrique** pour scale-out et scale-in | Évite le **flapping** (conditions vraies en même temps) |
| Marge entre seuils (ex. > 70 % / < 30 %) | Évite les oscillations ; le moteur journalise `Flapping` / `FlappingOccurred` |
| Plusieurs règles : scale-out si **une** règle est vraie, scale-in si **toutes** le sont | Comportement asymétrique à connaître |
| **Default instance count** sûr | Utilisé si les métriques sont indisponibles |
| Files d'attente : le seuil est **par instance** | 50 messages avec 2 instances = 25 par instance : pas de scale-out |
| Cooldown par règle | Laisser la nouvelle capacité absorber la charge avant de réévaluer |

```bash
az monitor autoscale create -g rg-app --name as-web \
  --resource vmss-web --resource-type Microsoft.Compute/virtualMachineScaleSets \
  --min-count 2 --max-count 10 --count 2
az monitor autoscale rule create -g rg-app --autoscale-name as-web \
  --condition "Percentage CPU > 70 avg 5m" --scale out 2
az monitor autoscale rule create -g rg-app --autoscale-name as-web \
  --condition "Percentage CPU < 30 avg 10m" --scale in 1
```
- Choisir la **métrique qui représente la charge** : CPU pour un calcul, **longueur de file** pour des workers, requêtes concurrentes pour une API.
- Profils **planifiés** (heures ouvrées vs nuit) en complément quand la charge est prévisible.

## Descendre à zéro (scale-to-zero)
### Les options et ce qui reste facturé

| Service | Mécanisme | Ce qui reste facturé à zéro |
|---|---|---|
| **Azure Functions Flex Consumption** | Exécutions à la demande ; instances *always ready* optionnelles contre le cold start | Rien pour l'on-demand ; les instances **always ready** sont facturées même sans trafic |
| Functions **Consumption** (legacy) | Scale to zero | Rien ; **Linux Consumption retiré le 30 septembre 2028** → migrer vers Flex Consumption |
| Functions **Premium** | Au moins **une instance chaude** par plan | Les instances préchauffées : **pas** de scale-to-zero |
| **Azure Container Apps** | `minReplicas` par défaut **0** (max 10 par défaut) ; règles HTTP, TCP ou KEDA | Aucun usage facturé à zéro ; réplicas inactifs en mémoire au tarif « idle » réduit |
| **KEDA** (Kubernetes) | `minReplicaCount: 0` sur des événements (file, topic) | Les nœuds du cluster tant qu'ils existent |
| **Azure SQL Database serverless** | **Auto-pause** après inactivité | **Stockage** seulement |
| Databricks SQL warehouse | Auto stop | Rien côté compute |

### Azure SQL Database serverless

| Paramètre | Valeur |
|---|---|
| Tiers | **General Purpose** et **Hyperscale** (modèle vCore, matériel Standard-series Gen5) ; pas Business Critical ni DTU |
| Auto-pause General Purpose | **15 min** à **10 080 min** (7 jours), défaut **60 min**, `-1` pour désactiver |
| Auto-pause Hyperscale | **Preview**, minimum 60 min |
| Facturation | **À la seconde**, sur vCore et mémoire utilisés, avec un plancher au **minimum** configuré (défaut 0,5 vCore) |
| En pause | Compute **à zéro**, stockage seul |
| Idéal pour | Usage **intermittent et imprévisible**, base sans historique |
| Mauvais choix | Usage régulier et soutenu, pas de tolérance au délai de reprise → **provisionné** ; plusieurs bases intermittentes → **pool élastique** |

Exemple (prix fictifs, compute seul) : base de dev, 2 vCores provisionnés 24/7 à 0,25 €/vCore-h → 2 × 730 × 0,25 = **365 €/mois**. En serverless à 0,30 €/vCore-h, active 4 h par jour ouvré à 1 vCore en moyenne, plus 1 h d'attente avant pause au minimum 0,5 vCore :
1. Activité : 4 h × 22 j × 1 vCore × 0,30 = **26,40 €**.
2. Délai avant pause : 1 h × 22 j × 0,5 vCore × 0,30 = **3,30 €**.
3. Total ≈ **29,70 €/mois**, soit ≈ −92 %, au prix d'une **reprise lente** à la première connexion (prévoir la logique de retry).

### Container Apps et KEDA
```bicep
scale: {
  minReplicas: 0          // défaut : 0 ; 1 ou plus = toujours une instance
  maxReplicas: 5
  rules: [
    {
      name: 'http-rule'
      http: { metadata: { concurrentRequests: '100' } }
    }
  ]
}
```
| Comportement par défaut (Container Apps) | Valeur |
|---|---|
| Polling des sources KEDA | **30 s** |
| Cooldown avant de passer à 0 | **300 s** (ne s'applique qu'au passage du dernier réplica à 0) |
| Stabilisation scale-down | 300 s |
| Algorithme | `desiredReplicas = ceil(valeur métrique ÷ cible)` |

- Piège : ingress désactivé, pas de règle et `minReplicas` non défini → l'app **descend à 0 et ne redémarre jamais**.

### Le compromis : cold start
- Scale-to-zero = arbitrage **Cost vs Speed/Quality** (voir [01 — Iron Triangle](01-iron-triangle.md)) : la première requête subit un démarrage à froid.
- Parades payantes : instances **always ready** (Flex Consumption), plan **Premium**, `minReplicas = 1`. On paie alors une **base fixe** : à réserver aux API où la latence compte.
- Au-delà d'un certain volume constant, le serverless coûte plus cher que le provisionné : point de bascule détaillé dans [06 — Architecture](06-architecture.md).

## Tableaux de comparaison / de décision
### Quel mécanisme pour quel profil

| Profil de charge | Mécanisme | Exemple |
|---|---|---|
| Hors prod en heures ouvrées | **Scheduling** | Auto-shutdown, Start/Stop VMs v2, tag de planning |
| Cyclique (jour / nuit, fin de mois) | **Autoscaling horizontal** + profils planifiés | VMSS, App Service, HPA |
| Intermittent, longues périodes à zéro | **Scale-to-zero** | Flex Consumption, Container Apps min 0, SQL serverless |
| Stable et fort | **Provisionné** rightsizé + engagement | Voir [02 — Rightsizing](02-rightsizing.md) |
| Ponctuel (batch nocturne) | **Compute éphémère** créé pour le run | Job compute Databricks, conteneur de job |

### Économie par levier (même VM à 0,20 €/h, 730 h)

| Levier | Heures facturées | Coût / mois |
|---|---|---|
| Aucun | 730 | **146 €** |
| *Stopped* depuis l'OS la nuit | 730 (compute toujours facturé) | **146 €** |
| Désallouée hors 12 h × 5 j | 260 | **52 €** |
| Désallouée hors 10 h × 5 j | ≈ 217 | **≈ 43,40 €** |

## Pièges d'examen
- Arrêter une VM depuis l'OS et croire que la facture baisse : elle est *Stopped*, **pas désallouée**.
- Croire que la désallocation coupe **toute** la facture : disques et IP publiques restent facturés.
- Autoscaling avec seulement une règle de scale-out : la capacité ne redescend jamais.
- Scale-out sur le CPU et scale-in sur la mémoire : risque de **flapping**.
- Minimum d'instances trop haut : annule l'économie de l'autoscaling.
- Serverless « toujours moins cher » : faux à forte utilisation constante ; et les instances always ready sont payées même vides.
- Planifier l'arrêt d'une VM couverte par une réservation sans ajuster l'engagement : utilisation de réservation en baisse.
- Auto-shutdown Azure : l'heure est en **UTC** par défaut.
- Choisir un **plan Premium** de Functions pour un usage intermittent : il garde au moins une instance chaude.

## Questions flash
1. Économie compute d'un dev allumé 12 h × 5 j au lieu de 24/7 ?
<details><summary>Réponse</summary>

1 − 60/168 ≈ **64 %**.
</details>

2. 20 VMs à 0,25 $/h passent de 730 h à 217 h par mois : économie mensuelle ?
<details><summary>Réponse</summary>

20 × 0,25 × (730 − 217) = **2 565 $**.
</details>

3. Quels états de VM Azure ne facturent plus le compute ?
<details><summary>Réponse</summary>

**Stopped (deallocated)** et **Hibernated (deallocated)** (et la transition *Deallocating*) ; *Stopped* reste facturé.
</details>

4. Formule de l'Auto-scaling Efficiency Rate ?
<details><summary>Réponse</summary>

Coût à **capacité maximale** pour satisfaire la demande ÷ coût **autoscalé** pour la même demande ; plus haut = mieux.
</details>

5. Délais d'auto-pause d'Azure SQL Database serverless en General Purpose ?
<details><summary>Réponse</summary>

**15 min** minimum, **7 jours** maximum, **60 min** par défaut ; `-1` désactive.
</details>

6. `minReplicas` par défaut d'une Container App et que paie-t-on à zéro ?
<details><summary>Réponse</summary>

**0** ; aucun frais d'usage quand l'app est à zéro.
</details>

7. Sur quels services repose Start/Stop VMs v2 et quels scénarios offre-t-il ?
<details><summary>Réponse</summary>

**Azure Functions** et **Logic Apps** ; scénarios **Scheduled**, **Sequenced** et **AutoStop** (sur CPU).
</details>

8. Avec plusieurs règles Azure Monitor autoscale, quand scale-out et quand scale-in ?
<details><summary>Réponse</summary>

Scale-out si **une** règle est vraie ; scale-in seulement si **toutes** les règles sont vraies.
</details>

9. Quel plan Functions choisir pour une nouvelle app serverless, et que devient le Linux Consumption ?
<details><summary>Réponse</summary>

**Flex Consumption** ; l'hébergement Linux en Consumption est **retiré le 30 septembre 2028**.
</details>

10. Quel est le coût caché du scale-to-zero et comment le payer ?
<details><summary>Réponse</summary>

Le **cold start** ; on le réduit avec des instances always ready, un plan Premium ou `minReplicas` ≥ 1, ce qui crée une **base fixe facturée**.
</details>

## Points non confirmés
- État final d'une VM après l'**auto-shutdown** Azure : il est couramment décrit comme *Stopped (deallocated)*, mais la page Microsoft de l'auto-shutdown ne le précise pas. En pratique, vérifier l'état avec `az vm get-instance-view` ; pour être sûr de couper le compute, désallouer explicitement (`az vm deallocate`).

## Sources
- https://www.finops.org/framework/capabilities/usage-optimization/ — workload management (start/stop planifié du hors prod, déclencheurs des services élastiques), scaling, Auto-scaling Efficiency Rate
- https://learn.microsoft.com/en-us/azure/virtual-machines/states-billing — états d'alimentation et facturation (Stopped vs Stopped (deallocated), Hibernated, disques et réseau facturés)
- https://learn.microsoft.com/en-us/azure/virtual-machines/auto-shutdown-vm — auto-shutdown, notification, UTC par défaut, `az vm auto-shutdown`
- https://learn.microsoft.com/en-us/azure/azure-functions/start-stop-vms/overview — Start/Stop VMs v2 (Functions, Logic Apps, scénarios, portées, maintenance seulement)
- https://learn.microsoft.com/en-us/azure/azure-monitor/autoscale/autoscale-best-practices — min/max, règles in/out, flapping, default instance count, files d'attente
- https://learn.microsoft.com/en-us/azure/azure-functions/functions-scale — Flex Consumption, Premium (instance chaude), Consumption legacy, retrait Linux Consumption 30/09/2028
- https://learn.microsoft.com/en-us/azure/container-apps/scale-app — minReplicas 0 par défaut, règles HTTP/TCP/KEDA, polling 30 s, cooldown 300 s, facturation à zéro
- https://learn.microsoft.com/en-us/azure/azure-sql/database/serverless-tier-overview — auto-pause, facturation à la seconde, tiers supportés
- https://learn.microsoft.com/en-us/azure/virtual-network/ip-services/public-ip-addresses — IP dynamique libérée à l'arrêt, Standard = statique
- https://docs.aws.amazon.com/compute-optimizer/latest/ug/view-idle-recommendations.html — arrêt temporaire RDS jusqu'à 7 jours

Contenu paraphrasé du FinOps Framework (FinOps Foundation, licence CC BY 4.0).
