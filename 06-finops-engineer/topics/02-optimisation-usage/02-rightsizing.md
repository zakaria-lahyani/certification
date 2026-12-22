# Rightsizing — FinOps Certified Engineer
> Fiche détaillée du sujet « Rightsizing » de la mind map de [02 — Optimiser l'usage](../02-optimisation-usage.md). Domaine officiel : **Optimizations** (côté usage ; capability **Usage Optimization**).

## L'essentiel en 5 lignes
- **Principe** : réduire une ressource de taille fixe, durablement sous-utilisée, en la dimensionnant sur ses pics réels, jamais sur sa moyenne.
- **Percentiles** : CPU p95, mémoire p99 ; Advisor vise sur la nouvelle taille 40 % / 60 % (user-facing), 80 % / 80 % sinon.
- **Mémoire**, souvent le vrai facteur limitant : agent CloudWatch sur AWS, métriques *Available Memory* sur Azure, mesure par défaut sur Google Cloud.
- **Lookback** = un cycle métier complet : Advisor 7 j par défaut (jusqu'à 90), Compute Optimizer 14 j (93 payants), Google Cloud 8 j.
- **Rightsizer avant de réserver** : Advisor chiffre aux tarifs publics, sans réservations ni savings plans ; un changement de série peut coûter plus.

## Définition et place dans le Framework
- Activité officielle de **Usage Optimization** : *Rightsizing* = réduire la taille ou le tier de service des ressources **durablement sous-utilisées qui ne peuvent pas scaler**.
- Précautions officielles :
  - le rightsizing peut **interrompre le service** → coordination avec Engineering et les parties prenantes ;
  - tenir compte des **cycles d'usage** (pics de fin de mois) ;
  - respecter les contraintes de **garantie, de contrat et de performance logicielle**.
- Responsabilités Engineering (page Usage Optimization) : appliquer élasticité, rightsizing et workload management ; **revoir régulièrement l'utilisation** et remonter les opportunités ; suivre les **nouvelles générations** d'instances et de tiers managés.
- Différence avec les autres leviers :
  - **autoscaling** = suivre la demande dans le temps (voir [03 — Allumer si utile](03-allumer-si-utile.md)) ;
  - **rightsizing** = corriger une **taille fixe** trop grande ;
  - **suppression** = ressource sans aucun usage (voir [04 — Gaspillage](04-gaspillage.md)).
- Bases Practitioner : fiche FOCP [Usage Optimization](../../../03-finops-practitioner/topics/05-optimize-usage-cost/02-usage-optimization.md).

## Dimensionner sur les percentiles, pas sur la moyenne
### Pourquoi les percentiles
- La **moyenne** écrase les pics : une VM à 30 % de moyenne peut avoir un p95 à 90 % (batch nocturne). La réduire provoquerait une saturation à chaque exécution.
- Le **maximum absolu** (p100) conduit au sur-dimensionnement : un seul pic isolé (redémarrage, antivirus) fixe la taille.
- Le **p95** (ou p99 pour la mémoire) ignore les 5 % (ou 1 %) de valeurs les plus hautes : bon compromis entre risque et coût. La mémoire se dimensionne plus strictement car la saturer provoque du swap ou un arrêt (OOM), pas seulement un ralentissement.

### Projeter l'utilisation sur la nouvelle taille
Règle de base (même famille, même génération) : **utilisation projetée = utilisation actuelle × (capacité actuelle ÷ capacité cible)**.

Exemple : VM 8 vCPU / 32 Go, CPU p95 = **18 %**, mémoire p99 = **25 %**, profil user-facing.
1. Cible 4 vCPU / 16 Go : CPU p95 projeté = 18 % × 8 ÷ 4 = **36 %** (≤ 40 % : OK).
2. Mémoire p99 projetée = 25 % × 32 ÷ 16 = **50 %** (≤ 60 % : OK).
3. Cible 2 vCPU / 8 Go : CPU = 18 × 4 = **72 %** → refusé (> 40 %).
4. Décision : **4 vCPU**. Économie (prix fictifs 0,40 → 0,20 €/h) : 0,20 × 730 = **146 €/mois**.

Limites de la règle : un changement de **génération** ou de processeur change la performance par vCPU ; il faut alors tester (Azure publie un indice ACU par série, à comparer) plutôt que diviser.

### Repères Azure Advisor
Les cibles d'Advisor (P95 CPU et réseau ≤ 40 %, P99 mémoire ≤ 60 % en user-facing) appliquent exactement cette méthode. Toutes les règles d'Advisor sont regroupées plus bas, dans la section [Azure Advisor : la fiche de référence](#azure-advisor--la-fiche-de-référence).

### Repères AWS Compute Optimizer

| Préférence | Options | Défaut |
|---|---|---|
| Seuil CPU (percentile conservé) | P90, P95, **P99.5** | P99.5 (ignore les 0,5 % de points les plus hauts) |
| Marge CPU (*headroom*) | 0 %, 20 %, 30 % | 20 % |
| Marge mémoire | 10 %, 20 %, 30 % | 20 % |

| Preset | Seuil CPU | Marge CPU | Marge mémoire |
|---|---|---|---|
| Maximum savings | P90 | 0 % | 10 % |
| Balanced | P95 | 30 % | 30 % |
| Default | P99.5 | 20 % | 20 % |
| Maximum performance | P99.5 | 30 % | 30 % |

- Le preset *Default* vise un CPU sous 80 % plus de 99,5 % du temps et une mémoire sous 80 %.
- On peut restreindre les recommandations à des **familles préférées** (par exemple celles couvertes par des Savings Plans ou des RI).

### Réseau, disque et autres plafonds
- Une taille plus petite a des **plafonds plus bas** de bande passante réseau, d'IOPS et de débit disque : vérifier les métriques *Network Out Total*, *Data Disk IOPS Consumed Percentage*, *VM Uncached IOPS Consumed Percentage*.
- Une VM réduite peut devenir **limitée par ses disques** alors que son CPU est bas : regarder les métriques de consommation IOPS/bande passante avant de choisir.

## Mesurer la mémoire : souvent un agent
### Ce que voit chaque fournisseur

| Fournisseur | Mémoire sans agent ? | Ce qu'il faut faire |
|---|---|---|
| **AWS** | Non : l'hyperviseur ne voit pas la mémoire de l'OS invité | Installer le **CloudWatch agent** pour que Compute Optimizer intègre la mémoire (ou ingérer les métriques d'un outil d'observabilité tiers) |
| **Azure** | Oui, en partie : métriques de plateforme **Available Memory Bytes** et **Available Memory Percentage** (grain 1 min) | **Azure Monitor Agent** / VM insights pour le détail invité (processus, pages, swap) |
| **Google Cloud** | Oui : Compute Engine surveille la mémoire par défaut | **Ops Agent** : ses métriques CPU et mémoire sont utilisées automatiquement et rendent la recommandation plus précise |

- Sans donnée mémoire fiable, **ne pas réduire en regardant le CPU seul** : installer l'agent ou garder une marge.
- Signal typique : **CPU bas, mémoire haute** → ne pas réduire la taille, **changer de famille** (memory-optimized, série E sur Azure) ; inversement CPU haut, mémoire basse → compute-optimized (série F).

### Lire les métriques en CLI
```bash
VM_ID=$(az vm show -g rg-app -n vm-bi-03 --query id -o tsv)
# CPU : moyenne et maximum par heure sur 30 jours
az monitor metrics list --resource $VM_ID --metric "Percentage CPU" \
  --aggregation Average Maximum --interval PT1H --offset 30d -o table
# Mémoire disponible (métrique de plateforme)
az monitor metrics list --resource $VM_ID --metric "Available Memory Percentage" \
  --aggregation Minimum Average --interval PT1H --offset 30d -o table
# Recommandations de coût Advisor
az advisor recommendation list --category Cost -o table
```
- Mémoire utilisée ≈ 100 % − *Available Memory Percentage* ; pour un p99 d'utilisation, regarder les **minima** de mémoire disponible.

### Exemple chiffré : la mémoire décide
VM interne `vm-bi-03` : D8s_v5 (8 vCPU / 32 Go), 0,40 €/h ; CPU p95 **10 %**, mémoire p99 **70 %** (prix fictifs).
- D4s_v5 (4 / 16 Go, 0,20 €/h) : mémoire projetée 70 % × 32 ÷ 16 = **140 %** → impossible.
- E4s_v5 (4 / 32 Go, 0,26 €/h) : CPU 10 % × 2 = **20 %**, mémoire inchangée **70 %** (≤ 80 % non user-facing) → OK.
- Économie : (0,40 − 0,26) × 730 = **102,20 €/mois** grâce au **changement de famille**, pas de taille.

## Une fenêtre d'observation qui couvre un cycle complet
### Fenêtres par outil

| Outil | Lookback | Remarques |
|---|---|---|
| **Azure Advisor** | **7 jours** par défaut ; configurable **7, 14, 21, 30, 60 ou 90 jours** | Jusqu'à **48 h** pour recalculer après changement |
| **AWS Compute Optimizer** | **14 jours** par défaut ; **32 jours** (gratuit) ; **93 jours** (payant, *enhanced infrastructure metrics*) | Les 32 jours capturent un cycle mensuel ; préférences au niveau organisation, compte ou ressource |
| **Google Cloud** (machine type recommendations) | **8 jours** de métriques | Premières recommandations 24 h après la création ; recommandations < **10 $/mois** non affichées ; pas de recommandation pour GKE, Dataflow, VMs avec GPU/TPU ou disques éphémères, famille memory-optimized |

### Pourquoi 7 jours ne suffisent pas
- Une clôture mensuelle, une paie, un batch hebdomadaire ou une campagne saisonnière **n'apparaissent pas** dans une fenêtre de 7 jours prise au mauvais moment.
- Exemple : un serveur de reporting à 12 % de CPU p95 sur 7 jours en milieu de mois, mais **85 %** pendant les 3 jours de clôture. Avec 7 jours, Advisor propose la demi-taille ; à la clôture suivante, le CPU projeté atteint 85 × 2 = **170 %** → incident.
- Règle : **lookback ≥ le plus long cycle métier** (30 jours pour un cycle mensuel, 90 jours pour un trimestriel), complété par le **calendrier métier** connu des équipes.

### Contexte du workload

| Contexte | Cible d'utilisation |
|---|---|
| Prod user-facing | Prudente (p95 ≤ 40 % côté Advisor) |
| Batch, interne | Plus haute (≤ 80 %) |
| Hors prod | Haute, ou mieux : **scheduling** |
| DR, préchauffe, capacité réservée pour un lancement | Sous-utilisée **par conception** : ne pas rightsizer |

## Azure Advisor : la fiche de référence
Cette section est la référence de toute la certification FCE pour Azure Advisor ; les autres fiches renvoient ici.

### Règles de rightsizing des VM et VMSS (doc Microsoft)

| Règle | Seuil |
|---|---|
| Échantillonnage | Mesure toutes les 30 s, agrégée à 1 min puis à 30 min (max des moyennes) |
| **Shutdown** | CPU : P95 du maximum (somme des cœurs) **< 3 %** ; P100 de la moyenne CPU sur les 3 derniers jours **≤ 2 %** ; réseau sortant **< 2 %** sur 7 jours ; **mémoire non prise en compte** |
| **Resize**, critères | CPU, **mémoire**, réseau sortant |
| Cible user-facing | CPU et réseau sortant **P95 ≤ 40 %**, mémoire **P99 ≤ 60 %** sur la nouvelle taille |
| Cible non user-facing | CPU et réseau **P95 ≤ 80 %**, mémoire **P99 ≤ 80 %** |
| Contraintes | Mêmes capacités *Accelerated Networking* et *Premium Storage* ; taille disponible dans la région ; **moins chère** |
| Types de proposition | Taille inférieure dans la famille (D3v2 → D2v2), **génération plus récente** (D3v2 → D2v3), **autre famille** (D3v2 → E3v2) |
| VMSS | Priorité à la **baisse du nombre d'instances** (plus simple à appliquer) avant le changement de taille |
| **Burstable** (B-series) | Conditions dans la liste sous le tableau |
| Lookback | **7 jours** par défaut ; **7, 14, 21, 30, 60 ou 90 jours** ; jusqu'à **48 h** pour recalculer |

Recommandation **burstable**, toutes conditions réunies :
- moyenne CPU sous la performance de base de la taille B ;
- p95 CPU sous 2 fois cette base ;
- pas d'Accelerated Networking sur la taille actuelle ;
- crédits suffisants sur la période.

La taille B proposée garde le **même nombre de cœurs**.

- Advisor détermine seul si un workload est *user-facing* à partir du profil de CPU (méthode issue de Microsoft Research).
- Sur un VMSS, les métriques des instances sont moyennées pour la recommandation de nombre d'instances, et prises au maximum pour un changement de taille ; Advisor tient compte d'une gestion par Service Fabric ou AKS.
- Cas où la recommandation ne s'applique pas (à **Dismiss/Postpone**) : capacité provisionnée pour un trafic à venir, métriques autres que CPU/mémoire/réseau, tests, homogénéité de parc, **disaster recovery**.
- Un filtre par abonnement (*VM/VMSS right sizing*) n'affiche que les VMs sous un seuil de CPU moyen ; il **filtre** l'affichage sans changer le calcul (jusqu'à 24 h pour s'appliquer).
- Les VM du groupe de ressources managé d'Azure Databricks se dimensionnent par la configuration du cluster (type de nœud, autoscaling), pas par un resize Azure (voir [06 — Leviers Databricks](../06-azure-databricks-finops/07-leviers.md)).

### Limites des économies affichées
- Économies calculées aux **tarifs publics** (*retail rates*), **sans** remises négociées ni réservations ni savings plans : le gain réel peut être plus faible.
- Recommandation **cross-series** : si une réservation couvre l'ancienne série, le coût peut **augmenter** après le changement (exemple chiffré dans la section « Rightsizer avant de réserver »).

### Advisor score
- Score global en **pourcentage**, moyenne de **cinq catégories** alignées sur les piliers du Well-Architected Framework (Cost, Reliability, Security, Operational Excellence, Performance).
- 100 % dans une catégorie = toutes les ressources évaluées suivent les recommandations ; les recommandations reportées ou ignorées (*postpone*, *dismiss*) sortent du calcul.
- Score **Cost** : pondéré par le **coût public** des ressources évaluées ; les ressources inactives depuis longtemps pèsent plus lourd.
- Rafraîchi au moins **une fois par jour** ; une recommandation appliquée met au moins **24 h** à remonter le score.

### Autres recommandations de coût d'Advisor
- **Achats de réservations et de savings plans** (quantité qui maximise l'économie, scope d'une subscription, terme 3 ans par défaut) : voir [03 — Portefeuille](../03-optimisation-tarif/04-portefeuille.md).

## Méthode et ordre des leviers
1. **Taille inférieure** dans la même famille.
2. **Famille plus adaptée** (mémoire, calcul, burstable).
3. **Génération plus récente** ou **ARM** (Graviton, Cobalt, Axion) : meilleur prix-performance, à tester (voir [06 — Architecture](06-architecture.md)).
4. **PaaS ou serverless** si le profil s'y prête.
- Planifier l'**interruption** avec l'équipe (redémarrage au resize, voir la fiche AZ-104 [Machines virtuelles](../../../04-az-104/topics/03-compute/02-vm.md)), **mesurer après** (le gain réel vs estimé, la performance).

### Rightsizer avant de réserver
- On ne réserve pas une ressource surdimensionnée : l'engagement **verrouille le gaspillage** à prix réduit.
- Mais on n'attend pas la fin de toute l'optimisation : on engage la **base stable** post-optimisation (voir [03 — Optimiser le tarif](../03-optimisation-tarif/02-application.md)).
- **Advisor** : économies aux **tarifs publics**, **sans** remises ni réservations ni savings plans ; pour une recommandation **cross-series**, le coût peut même **augmenter** si la réservation ne couvre plus la nouvelle série.
- **Compute Optimizer** : avec le mode *savings estimation*, les économies intègrent les remises (Savings Plans, RI) ; sinon, prix on-demand.

### Exemple chiffré : l'engagement change le gain
VM 8 vCPU couverte par une réservation **sans flexibilité de taille** à 0,24 €/h effectifs (on-demand 0,40 €/h). Rightsizing vers 4 vCPU on-demand 0,20 €/h (prix fictifs).
- Gain affiché par Advisor : (0,40 − 0,20) × 730 = **146 €/mois**.
- Gain réel tant que la réservation court : on paie toujours 0,24 × 730 = 175,20 € de réservation **plus** 0,20 × 730 = 146 € pour la nouvelle VM → coût **+146 €/mois**.
- Bon réflexe : appliquer la flexibilité de taille ou échanger la réservation, ou réaffecter la réservation à une autre VM de la même famille, **avant** de compter l'économie.

## Bases de données et licences

| Situation | Levier de rightsizing |
|---|---|
| Requêtes coûteuses | Optimiser requêtes et index **avant** d'augmenter la taille |
| Lectures lourdes | **Read replicas** dimensionnées sur leur propre charge, pas copies de la primaire |
| Plusieurs petites bases aux pics décalés | **Pool élastique** |
| Base intermittente | Serverless avec auto-pause (voir [03 — Allumer si utile](03-allumer-si-utile.md)) |
| Licence par cœur, besoin de RAM mais peu de CPU | Taille à **vCPU contraints** (ex. Standard_E32-8s_v3 : mémoire d'une E32 avec 8 cœurs actifs) + BYOL / Azure Hybrid Benefit |

## Tableaux de comparaison / de décision
### Quel signal, quelle action

| Signal sur la période complète | Action |
|---|---|
| CPU, mémoire, réseau très bas (Advisor : CPU < 3 %) | **Arrêt / suppression** après accord du propriétaire |
| CPU et mémoire bas | **Taille inférieure** |
| CPU bas, mémoire haute | **Famille mémoire** |
| Moyenne basse, pics courts | **Burstable** ou **autoscaling** |
| Moyenne trompeuse, p95 élevé | **Ne pas réduire** ; scheduling ou spot si batch |
| Ancienne génération | **Modernisation** (vérifier les engagements liés) |
| Charge variable et application sans état | **Autoscaling** plutôt que rightsizing |

### Outils de recommandation

| | Azure Advisor | AWS Compute Optimizer | Google Cloud Recommender |
|---|---|---|---|
| Lookback par défaut | 7 j | 14 j | 8 j |
| Lookback max | 90 j | 93 j (payant) | 8 j |
| Mémoire | Métriques de plateforme | CloudWatch agent requis | Par défaut, Ops Agent plus précis |
| Remises dans le gain | Non (tarifs publics) | Oui avec *savings estimation mode* | Non : coût de la semaine précédente, avant *sustained use discount* |

## Pièges d'examen
- Rightsizer sur la **moyenne** CPU → faux : p95/p99, mémoire comprise.
- Lookback de 7 jours sur un workload à cycle mensuel → rate la clôture.
- « Pas de métrique mémoire, donc on réduit selon le CPU » → installer l'agent ou garder une marge.
- Réduire la taille d'une VM CPU basse / mémoire haute → il faut **changer de famille**.
- Rightsizer une VM de DR ou préchauffée pour un lancement → sous-utilisation voulue.
- Croire que les économies Advisor sont nettes : **tarifs publics, sans réservations** ; un cross-series peut coûter plus cher.
- Acheter une réservation **avant** le rightsizing → gaspillage verrouillé.
- Le rightsizing est mené par **l'ingénierie** ; le FinOps fournit données, priorités et suivi.
- Rightsizer une application sans état à charge variable au lieu de l'**autoscaler**.

## Questions flash
1. Quand le Framework recommande-t-il le rightsizing plutôt que le scaling ?
<details><summary>Réponse</summary>

Pour une ressource **qui ne peut pas scaler** et qui est **durablement sous-utilisée**.
</details>

2. Cibles Advisor sur la nouvelle taille pour un workload user-facing ?
<details><summary>Réponse</summary>

CPU et réseau sortant **P95 ≤ 40 %**, mémoire **P99 ≤ 60 %**.
</details>

3. Critères Advisor de recommandation d'arrêt ?
<details><summary>Réponse</summary>

P95 du max CPU **< 3 %**, P100 de la moyenne CPU sur 3 jours **≤ 2 %**, réseau sortant **< 2 %** sur 7 jours ; la mémoire n'est pas prise en compte.
</details>

4. Lookbacks disponibles dans Advisor et délai de recalcul ?
<details><summary>Réponse</summary>

**7 (défaut), 14, 21, 30, 60, 90 jours** ; jusqu'à **48 h** pour recalculer.
</details>

5. Lookbacks AWS Compute Optimizer ?
<details><summary>Réponse</summary>

**14 jours** par défaut, **32 jours** gratuits, **93 jours** avec les *enhanced infrastructure metrics* payantes.
</details>

6. Pourquoi faut-il un agent pour la mémoire sur AWS ?
<details><summary>Réponse</summary>

L'hyperviseur ne voit pas l'usage mémoire de l'OS invité : Compute Optimizer n'intègre la mémoire qu'avec le **CloudWatch agent** (ou des métriques externes).
</details>

7. VM 8 vCPU, CPU p95 18 %, mémoire p99 25 % : peut-on passer à 4 vCPU en user-facing ?
<details><summary>Réponse</summary>

Oui : CPU projeté 36 % (≤ 40 %), mémoire 50 % (≤ 60 %).
</details>

8. Quel preset Compute Optimizer maximise les économies et avec quels réglages ?
<details><summary>Réponse</summary>

*Maximum savings* : seuil CPU **P90**, marge CPU **0 %**, marge mémoire **10 %**.
</details>

9. Sur un VMSS, qu'Advisor propose-t-il en priorité ?
<details><summary>Réponse</summary>

La **réduction du nombre d'instances**, plus simple et plus rapide à appliquer que le changement de taille.
</details>

10. Pourquoi les économies d'Advisor peuvent-elles être fausses ?
<details><summary>Réponse</summary>

Elles sont calculées aux **tarifs publics** et ignorent les **réservations et savings plans** ; un rightsizing peut laisser un engagement inutilisé.
</details>

## Sources
- https://www.finops.org/framework/capabilities/usage-optimization/ — rightsizing (ressource qui ne peut pas scaler, sous-utilisée), précautions, responsabilités Engineering
- https://learn.microsoft.com/en-us/azure/advisor/advisor-cost-recommendations — lookback 7 à 90 jours, critères shutdown / resize / burstable (même nombre de cœurs), VMSS, limites (tarifs publics, RI et savings plans ignorés)
- https://docs.aws.amazon.com/compute-optimizer/latest/ug/rightsizing-preferences.html — lookback 14 / 32 / 93 jours, seuils P90 / P95 / P99.5, marges, presets, CloudWatch agent pour la mémoire
- https://docs.aws.amazon.com/compute-optimizer/latest/ug/enhanced-infrastructure-metrics.html — fonctionnalité payante, jusqu'à 93 jours
- https://docs.aws.amazon.com/compute-optimizer/latest/ug/view-idle-recommendations.html — économies estimées avec remises (*savings estimation mode*)
- https://docs.cloud.google.com/compute/docs/instances/apply-machine-type-recommendations-for-instances — 8 jours de métriques, mémoire surveillée par défaut, Ops Agent, exclusions, seuil 10 $/mois, économies avant *sustained use discount*
- https://learn.microsoft.com/en-us/azure/advisor/advisor-score — Advisor score (5 catégories, pondération du score Cost, rafraîchissement)
- https://learn.microsoft.com/en-us/azure/azure-monitor/reference/supported-metrics/microsoft-compute-virtualmachines-metrics — *Available Memory Bytes / Percentage*, *Percentage CPU*, métriques IOPS consommées
- https://learn.microsoft.com/en-us/azure/virtual-machines/disks-types — tailles à vCPU contraints (Standard_E32-8s_v3)

Contenu paraphrasé du FinOps Framework (FinOps Foundation, licence CC BY 4.0).
