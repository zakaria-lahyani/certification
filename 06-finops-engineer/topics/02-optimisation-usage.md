# Optimiser l'usage
> FinOps Certified Engineer · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-02)

## Le principe
- **En une phrase :** payer seulement ce qui sert : supprimer l'inutile, éteindre, réduire, puis choisir une architecture qui suit la demande, sans casser les exigences.
- **L'image à retenir :** une maison en hiver. On éteint les pièces vides (orphelins, hors prod), on règle le chauffage à la taille des pièces (rightsizing), puis seulement on négocie le prix de l'électricité (tarif, fiche 03).
- **La question à se poser à l'examen :** quelle est l'option la moins chère qui respecte encore le SLA, la performance et la conformité exigés ?

### Arbre de décision

| L'énoncé dit… | Réponse (pourquoi) |
|---|---|
| Ressource sans usage, propriétaire inconnu | Notifier le propriétaire, délai, puis supprimer (gain sans aucun arbitrage) |
| Dev / test allumé 24/7, utilisé en heures ouvrées | Scheduling avec désallocation (60 h sur 168 suffisent) |
| Charge cyclique, application sans état | Autoscaling horizontal (ne plus payer le pic 24/7) |
| Longues périodes sans aucune requête | Serverless, scale-to-zero (on accepte le cold start) |
| Taille fixe, utilisation durablement basse | Rightsizing sur p95 / p99, cycle complet (pas la moyenne) |
| CPU bas, mémoire haute | Changer de famille, pas de taille (la mémoire limite) |
| Batch relançable, deadline souple | Spot avec checkpoint (remise forte, interruption tolérée) |
| Données rarement lues en tier chaud | Lifecycle vers Cool, Cold, Archive (respecter les durées minimales) |
| Gros volumes lus dans une autre région | Co-localiser calcul et données, pas de CDN (l'egress est facturé) |
| Pods *pending*, nœuds peu utilisés | Baisser les requests (le scheduler lit les requests) |
| Logiciel licencié par cœur, besoin de RAM | vCPU contraints + BYOL (moins de cœurs licenciés) |
| Facture de tokens qui explose | Plus petit modèle suffisant, cache, moins de tokens |
| Job flexible, objectif carbone | Time ou region shifting (si souveraineté et latence OK) |
| Une policy a bloqué une dépense | Cost avoidance, pas savings (jamais sur la facture) |

## Fiches détaillées par sujet
- [The Iron Triangle](02-optimisation-usage/01-iron-triangle.md) — arbitrage coût, vitesse, qualité (principe 2), « pick two » documenté et revu, value thresholds et coût unitaire
- [Rightsizing](02-optimisation-usage/02-rightsizing.md) — p95 CPU / p99 mémoire plutôt que la moyenne, agent pour la mémoire, lookback sur un cycle complet, **Azure Advisor (fiche de référence)**, Compute Optimizer, rightsizer avant de réserver
- [N'allumer que quand c'est utile](02-optimisation-usage/03-allumer-si-utile.md) — scheduling du hors prod (60 h sur 168), Stop ≠ Deallocate, autoscaling et Auto-scaling Efficiency Rate, scale-to-zero
- [Gaspillage](02-optimisation-usage/04-gaspillage.md) — disques non attachés, IP publiques libres, snapshots anciens, autres inactifs, requêtes de détection et cycle de nettoyage
- [Stockage](02-optimisation-usage/05-stockage.md) — tiers et lifecycle (30 / 90 / 180 j, Archive, smart tier), Parquet et Delta, rétention, suppression et redondance
- [Architecture](02-optimisation-usage/06-architecture.md) — serverless si irrégulier, ARM et génération récente, spot si interruptible, point de bascule, egress, observabilité, licences
- [Kubernetes](02-optimisation-usage/07-kubernetes.md) — requests justes, bin packing, cluster autoscaler et Karpenter, coût idle et frais de control plane
- [IA et GenAI](02-optimisation-usage/08-ia-genai.md) — tokens d'entrée et de sortie, plus petit modèle suffisant, débit provisionné seulement si stable, KPIs par résultat réussi
- [Priorisation](02-optimisation-usage/09-priorisation.md) — quick wins, matrice gain × effort, payback, savings vs cost avoidance, usage avant tarif
- [Sustainability](02-optimisation-usage/10-sustainability.md) — scopes 1, 2, 3, carbon-aware computing (time et region shifting), SCI par unité fonctionnelle, outils carbone

## Ce qu'il faut maîtriser

Topics officiels du cours couverts : **The Iron Triangle**, **Optimizations** (côté usage ; le côté tarif est dans la fiche 03) et **Sustainability**.
Capabilities du Framework : **Usage Optimization**, **Architecting & Workload Placement**, **Licensing & SaaS** et **Sustainability** (domaine *Optimize Usage & Cost*), plus la catégorie technologique **AI** (§ 14). Le travail est porté par l'**ingénierie**, de façon décentralisée, avec une stratégie définie avec FinOps et Product. Les bases (leviers, COIN, personas, maturité) sont dans la fiche FOCP [05](../../03-finops-practitioner/topics/05-optimize-usage-cost.md) : ici on va dans le **technique**.

### 1. The Iron Triangle : coût, vitesse, qualité
- Règle : principe FinOps n° 2, *« Make conscious trade-off decisions among cost, quality, and speed. »* On tient deux coins, le troisième cède ; l'arbitrage est **conscient, documenté et revu**, et on le juge sur le **coût unitaire**.
- La page Usage Optimization ajoute la performance et l'impact environnemental ; les **value thresholds** écartent les gains triviaux.
- Profils types, ADR d'arbitrage, exemples chiffrés : fiche de référence [01 — Iron Triangle](02-optimisation-usage/01-iron-triangle.md).

### 2. Rightsizing
- Réduire une ressource **qui ne peut pas scaler** et reste **durablement sous-utilisée** ; mené par l'ingénierie, souvent avec redémarrage.
- Dimensionner sur **p95 CPU / p99 mémoire**, mémoire comprise (souvent via un agent), sur un **cycle métier complet** ; CPU bas + mémoire haute = changer de famille.
- Ordre : taille inférieure → famille adaptée → génération récente / ARM → PaaS ou serverless ; **rightsizer avant de réserver**.
- Toutes les règles d'Azure Advisor (shutdown, resize, burstable, lookback, limites, Advisor score) : fiche de référence [02 — Rightsizing](02-optimisation-usage/02-rightsizing.md#azure-advisor--la-fiche-de-référence).

### 3. N'allumer que quand c'est utile
- **Hors prod en heures ouvrées** : 12 h × 5 j = 60 h sur 168 h, soit ≈ 64 % de compute économisé.
- **Variante mensuelle** : 10 h × 5 j ≈ 217 h facturées par mois au lieu de 730, soit ≈ 70 % économisé.
- **Stop ≠ Deallocate** : seul *Stopped (deallocated)* arrête la facture compute ; disques et IP restent facturés.
- Autoscaling (min réaliste, règle de scale-in, cooldown) ; scale-to-zero pour l'intermittent. KPI : **Auto-scaling Efficiency Rate**. Détail : [03 — Allumer si utile](02-optimisation-usage/03-allumer-si-utile.md).

### 4. Ressources orphelines et inactives
- Disques non attachés (payés à la taille provisionnée), IP publiques libres, snapshots sans rétention, gateways et plans vides, VM arrêtées non désallouées.
- Cycle sûr : **détecter → notifier le propriétaire → délai → supprimer → prévenir** (tags, TTL, suppression des disques avec la VM). Requêtes et seuils par outil : [04 — Gaspillage](02-optimisation-usage/04-gaspillage.md).

### 5. Stockage
- Tiers Blob : Hot, **Cool 30 j**, **Cold 90 j**, **Archive 180 j** (hors ligne, réhydratation jusqu'à 15 h, pas en ZRS / GZRS) ; plus froid = lecture plus chère, sortie anticipée facturée.
- Lifecycle (sans réhydratation), smart tier, formats colonnes (Parquet, Delta, `VACUUM`), rétention par politique, redondance payée seulement si le RPO l'exige. Bases de données : serverless auto-pause, pool élastique, read replicas, requêtes optimisées avant d'agrandir. Détail : [05 — Stockage](02-optimisation-usage/05-stockage.md) et [02 — Rightsizing](02-optimisation-usage/02-rightsizing.md).

### 6. Choix d'architecture compute
- **Irrégulier → serverless ; stable et fort → provisionné rightsizé + engagement ; interruptible → spot** ; moyenne basse avec pics courts → burstable ; services à densifier → conteneurs ; coût humain important → PaaS (TCO).
- **Point de bascule** = coût fixe mensuel du provisionné ÷ coût variable unitaire du serverless (ex. 1 500 $ ÷ 200 $ par million = 7,5 M requêtes/mois), à corriger par la croissance et le TCO.
- ARM : Graviton jusqu'à 20 % de coût en moins (chiffre fournisseur) ; spot : préavis 2 min (AWS), 30 s (Azure), 0 s par défaut ou 120 s configurables puis arrêt sous 30 s (Google Cloud).
- Modèles de coût FaaS et conteneurs, Well-Architected Cost Optimization, placement : [06 — Architecture](02-optimisation-usage/06-architecture.md).

### 7. Kubernetes
- Le scheduler, le Cluster Autoscaler et le mode autopilot raisonnent sur les **requests** : des requests gonflées remplissent les nœuds « sur le papier ».
- **Idle** = capacité des nœuds − requests. Leviers : requests justes (VPA en Off), bin packing, Cluster Autoscaler ou Karpenter / NAP, pools spot, namespaces à zéro hors heures, moins de clusters (frais de control plane). Détail : [07 — Kubernetes](02-optimisation-usage/07-kubernetes.md).

### 8. Transfert de données, egress et observabilité
- **Co-localiser** calcul et données ; filtrer et agréger à la source ; CDN pour la diffusion vers les utilisateurs seulement ; répliquer une fois plutôt que relire en continu ; l'ingress est en général gratuit.
- Observabilité : moins ingérer (pas de *debug* en prod, échantillonnage), classes de logs moins chères, rétention courte, cardinalité maîtrisée, coût réparti par proxy. Détail : [06 — Architecture](02-optimisation-usage/06-architecture.md).

### 9. Licences et SaaS
- Le modèle de licence est un critère de placement : **BYOL / Azure Hybrid Benefit**, **vCPU contraints**, bonne édition, hôtes dédiés si la licence l'impose.
- Contrats en **true-up** sans *true-down* : optimiser **avant** le renouvellement ; KPIs *Active-to-Provisioned User Ratio*, *License Utilization Rate* ; piège : racheter en marketplace ce qu'on détient en BYOL. Détail : [06 — Architecture](02-optimisation-usage/06-architecture.md).

### 10. Prioriser et mesurer
- Matrice gain × effort pondérée par le risque : **quick wins**, **big bets**, **fill-ins**, **money pits** ; score = économie × facteur de risque ÷ jours ; payback = coût de mise en œuvre ÷ économie mensuelle.
- Économies au **coût effectif**, sans double comptabilisation usage + tarif ; usage avant tarif, mais on engage la base stable sans attendre. Détail : [09 — Priorisation](02-optimisation-usage/09-priorisation.md).

### 11. Savings ou cost avoidance
- *Savings* = baisse **visible sur la facture** par rapport à une baseline (ex. rightsizing de 10 k$ à 6 k$ = 4 k$/mois). *Cost avoidance* = coût qui aurait eu lieu mais a été évité (ex. une policy bloque un déploiement surdimensionné) : réel, mais **invisible sur la facture**, reporté **séparément**.
- Ce *savings* d'ingénieur correspond à la *run rate reduction* du Framework ; le sens strict de *savings* (dépense sous le budget) et le tableau des trois termes sont dans [04 — Valeur et prévision](04-valeur-prevision.md), section 8.

### 12. Sustainability (GreenOps)
- Capability Sustainability : peser l'impact environnemental **à côté** de la valeur financière. Premier levier : supprimer l'inactif et utiliser mieux (coût et carbone baissent ensemble).
- Scopes GHG (les scopes 1 et 2 du fournisseur = scope 3 du client), location- vs market-based, carbone opérationnel vs embodied ; carbon-aware (time shifting, region shifting, demand shaping) ; **SCI = ((E × I) + M) par R**, un taux que les compensations ne baissent pas.
- KPIs Carbon Waste et Carbon Efficiency, outils fournisseurs (AWS Sustainability console, Azure Carbon optimization, Google Carbon Footprint) : [10 — Sustainability](02-optimisation-usage/10-sustainability.md).

### 13. Arbitrages carbone
- Un engagement peut **décourager la réduction de taille** ; une région moins chère peut être plus carbonée (ou l'inverse) ; le multi-région actif augmente coût et carbone ; une compensation **compense**, elle ne réduit pas.

### 14. FinOps pour l'IA (GenAI, tokens, GPU)
- Le plan publié du cours FCE n'a pas de module IA dédié ; la source est le paper *AI FinOps Overview* (FinOps Foundation).
- Tokens d'entrée et de sortie, system prompt, historique et RAG refacturés à chaque appel ; **plus petit modèle suffisant** avec routage, prompt caching, batch ; **débit provisionné** seulement pour le plancher stable.
- KPI de tête : **coût par résultat réussi** (tous les runs ÷ runs réussis) ; allocation par clé d'API ou passerelle ; *Total Cost of AI* avec le travail humain. Détail : [08 — IA et GenAI](02-optimisation-usage/08-ia-genai.md).

## Mind map
```mermaid
mindmap
  root((Optimiser usage))
    Iron Triangle
      Cost Speed Quality
      Pick two
      Value thresholds
    Rightsizing
      p95 pas moyenne
      Agent pour mémoire
      Lookback cycle complet
    Allumer si utile
      Scheduling hors prod
      Autoscaling
      Scale to zero
    Gaspillage
      Disques non attachés
      IP publiques libres
      Snapshots anciens
    Stockage
      Tiers et lifecycle
      Parquet et Delta
      Rétention et suppression
    Architecture
      Serverless si irrégulier
      ARM et génération récente
      Spot si interruptible
    Kubernetes
      Requests justes
      Bin packing
      Autoscaler et Karpenter
    IA et GenAI
      Tokens entrée et sortie
      Plus petit modèle suffisant
      Débit provisionné si stable
    Priorisation
      Quick wins
      Savings vs avoidance
    Sustainability
      Scopes GHG
      Carbon aware
      SCI par unité
```

## Cheat codes
- **« Deux coins sur trois »** : l'image du triangle.
  On tient deux coins (coût, vitesse, qualité), le troisième cède ; l'arbitrage est conscient, écrit et revu.
- **« Stop n'est pas Deallocate »** : contraste d'état.
  *Stopped* garde l'hôte et la facture compute ; seul *Stopped (deallocated)* la coupe.
- **« La taille avant le tarif »** : l'ordre des leviers.
  On rightsize avant d'acheter un engagement, sans attendre la fin de toute l'optimisation pour engager la base stable.
- **« Plus c'est froid, plus c'est cher à relire »** : le paradoxe du stockage.
  Le Go stocké baisse, la lecture, les transactions et la sortie anticipée montent.
- **« La donnée ne voyage pas, le calcul vient à elle »** : contre l'egress.
  On co-localise ; le CDN sert les utilisateurs, pas l'analytique inter-régions.
- **« Les requests font la facture du cluster »** : Kubernetes en une phrase.
  Requests gonflées = nœuds pleins sur le papier, vides en réalité, et payés.
- **« Savings sur la facture, avoidance hors facture »** : contraste de reporting.
  Ce qui baisse la facture vs ce qui ne l'a jamais atteinte ; deux colonnes séparées.
- **« Leur scope 1 + 2 = ton scope 3 »** : le jeu de miroir des émissions.
  Les émissions directes et électriques du fournisseur entrent dans la chaîne de valeur du client.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 60 h sur 168 h | Hors prod 12 h × 5 j → ≈ 64 % de compute économisé | Une semaine = 168 h |
| ≈ 217 h sur 730 h | Hors prod 10 h × 5 j par mois → ≈ 70 % économisé | Un mois moyen = 730 h |
| p95 CPU, p99 mémoire | Percentiles de dimensionnement | La mémoire, plus stricte |
| 40 % / 60 % | Cibles Advisor user-facing : CPU p95 / mémoire p99 sur la nouvelle taille | — |
| 80 % / 80 % | Cibles Advisor non user-facing | — |
| < 3 % CPU, < 2 % réseau | Critères d'arrêt (shutdown) d'Advisor ; mémoire ignorée | — |
| 7 j (7 à 90 j) | Lookback Advisor par défaut (configurable), recalcul sous 48 h | — |
| 14 / 32 / 93 j | Lookback Compute Optimizer : défaut / gratuit / payant | — |
| 8 j | Métriques des recommandations de type de machine Google Cloud | — |
| 30 / 90 / 180 j | Durées minimales Cool / Cold / Archive | Le froid se paie au temps |
| Jusqu'à 15 h | Réhydratation Archive en priorité standard | — |
| 7 j | Rétention par défaut des fichiers supprimés Delta avant `VACUUM` | — |
| 0,005 $/h | IPv4 publique AWS, utilisée ou non (≈ 3,65 $/mois) | — |
| 15 j | Seuil d'inactivité Google Cloud pour disques et IP non attachés | — |
| 2 min / 30 s / 0 ou 120 s | Préavis spot AWS / Azure / Google Cloud (puis arrêt sous 30 s) | — |
| Jusqu'à 90 % (91 % Google) | Remise spot maximale annoncée | — |
| Jusqu'à 20 % / 60 % | Graviton : coût / énergie en moins (chiffres fournisseur) | — |
| Fixe ÷ variable | Point de bascule serverless / provisionné (1 500 $ ÷ 200 $/M = 7,5 M) | — |
| 0,20 $ par million ; 0,0000166667 $/Go-s | Requêtes et durée AWS Lambda (x86) | — |
| 0,10 $/cluster/h | Control plane EKS, GKE, AKS Standard | — |
| 0,60 $/cluster/h | Control plane EKS / GKE en support étendu | — |
| < 50 % pendant 10 min | Requests d'un nœud sous lesquelles le Cluster Autoscaler le retire | — |
| 10 % | Budget de disruption Karpenter par défaut | — |
| −50 % | Batch Bedrock vs on-demand | — |
| 1 / 0,7 / 0,4 | Facteurs de risque faible / moyen / élevé (score de priorisation) | — |
| Payback ≤ 6 mois | Value threshold d'exemple | — |
| ((E × I) + M) par R | SCI, ISO/IEC 21031:2024 | Un taux, pas un total |
| 30 juin 2026 / 31 mars 2027 | AWS CCFT déprécié / Azure Emissions Impact Dashboard retiré | — |
| Jour 19, 12 mois | Azure Carbon optimization : données du mois précédent, rétention | — |

## Pièges d'examen
- La moins chère n'est pas forcément la bonne réponse : il faut **respecter les exigences** (SLA, performance, conformité) au moindre coût.
- « Rightsizer sur la moyenne CPU » → faux : p95/p99, mémoire comprise, sur un cycle métier complet.
- « Pas de métrique mémoire, donc on réduit selon le CPU » → risqué : installer l'agent ou garder une marge.
- Supprimer une ressource « orpheline » sans contacter le propriétaire = mauvaise pratique ; notifier d'abord.
- Archive n'est pas lisible en ligne : réhydratation jusqu'à 15 h et payante ; pas d'Archive sur ZRS / GZRS.
- Changer de tier ou supprimer avant la durée minimale → frais de suppression anticipée.
- Le rightsizing est mené par **l'ingénierie** ; le FinOps fournit données, priorités et suivi.
- Serverless n'est pas toujours moins cher : à forte utilisation constante, le provisionné engagé gagne.
- Spot pour une base de données stateful critique → faux.
- CDN pour réduire l'egress d'un cluster analytique qui lit cross-région → faux : le CDN sert la diffusion vers les utilisateurs ; il faut **co-localiser**.
- Les économies Advisor ignorent les réservations : un rightsizing peut « orpheliner » un engagement.
- Reporter le cost avoidance comme une baisse de facture → faux, à reporter séparément.
- « Acheter des crédits carbone » n'est pas une optimisation : on **réduit** d'abord (usage), on compense éventuellement ensuite ; les offsets ne font pas baisser le SCI.
- Pour baisser coût **et** carbone, commencer par supprimer l'inactif : le kWh le plus propre est celui qu'on ne consomme pas.
- Le geographic shifting est conditionné par la souveraineté des données, la latence et l'egress.
- Un engagement peut aller **contre** la durabilité s'il décourage la réduction de taille.
- « Le provisioned throughput est toujours moins cher par token » → **faux** : payé même inutilisé ; plus cher que l'on-demand à faible utilisation.
- Le coût de tokens d'une application ≠ la longueur des questions des utilisateurs : system prompt, historique et contexte RAG sont facturés.
- « Prendre le modèle le plus puissant partout pour la qualité » → mauvaise réponse ; le modèle le moins cher qui atteint le niveau de qualité, avec routage.
- Coût par inférence sans tenir compte des échecs → flatteur ; la métrique de tête est le **coût par résultat réussi**.
- Kubernetes : multiplier les petits clusters multiplie les **frais de control plane** et l'idle.
- Le coût de l'observabilité est un coût **partagé** à allouer par proxy (Go ingérés), pas un forfait invisible ; le réduire = moins ingérer, moins garder, moins de labels.
- Licences : attendre le renouvellement pour optimiser → trop tard, les contrats acceptent le true-up mais rarement le true-down.

## Lab guidé

**Durée : 60–90 min · Coût : < 0,50 € si on supprime tout à la fin** (VM B1s, disque 4 Go, IP Standard et compte de stockage pendant ~1 h). Environnement : Azure Cloud Shell (Bash). Leçon vendor-neutral : **mesurer → détecter → corriger → prévenir → prioriser**.

### Partie 0 — Préparation (5 min)
```bash
RG=rg-fce-lab; LOC=francecentral
az group create -n $RG -l $LOC --tags Owner=moi Env=lab
az extension add --name resource-graph --upgrade
```

### Partie 1 — Identifier un candidat au rightsizing (15 min)
Avec un abonnement actif depuis plus de 7 jours :
```bash
az advisor recommendation list --category Cost -o table
VM_ID=$(az vm list --query "[0].id" -o tsv)   # une VM existante
az monitor metrics list --resource $VM_ID --metric "Percentage CPU" \
  --aggregation Average Maximum --interval PT1H --offset 7d -o table
```
Sinon, utiliser ce tableau (30 jours de lookback, prix **fictifs**) :

| VM | Taille (vCPU / Go) | €/h | CPU moy | CPU p95 | Mém p99 | Réseau | Profil |
|---|---|---|---|---|---|---|---|
| vm-api-01 | D8s_v5 (8 / 32) | 0,40 | 7 % | 18 % | 25 % | faible | user-facing |
| vm-etl-02 | E16s_v5 (16 / 128) | 1,05 | 30 % | 92 % | 55 % | moyen | batch nocturne 2 h–5 h |
| vm-bi-03 | D8s_v5 (8 / 32) | 0,40 | 4 % | 10 % | 70 % | faible | interne |
| vm-test-04 | D4s_v5 (4 / 16) | 0,20 | 1 % | 2 % | 10 % | ~0 | test |

Prix de référence fictifs : D4s_v5 0,20 €/h · E4s_v5 (4 / 32) 0,26 €/h. Décider pour chaque VM avec les cibles Advisor (voir [02 — Rightsizing](02-optimisation-usage/02-rightsizing.md#azure-advisor--la-fiche-de-référence)).

<details><summary>Solution</summary>

- **vm-api-01** → D4s_v5 : CPU p95 18 % × 2 = 36 % (≤ 40 %) ; mémoire 8 Go sur 16 = 50 % (≤ 60 %). Gain (0,40 − 0,20) × 730 = **146 €/mois**.
- **vm-etl-02** → **pas de rightsizing** : la moyenne (30 %) cache un p95 à 92 %. Le bon levier est le **scheduling** (ne tourner que pendant la fenêtre batch), le **spot** si le job est relançable, ou un compute de type job qui s'éteint seul.
- **vm-bi-03** → **changement de famille** E4s_v5 : CPU p95 10 % × 2 = 20 %, mémoire inchangée (32 Go, 70 % ≤ 80 % non user-facing). Une D4s_v5 (16 Go) saturerait la mémoire (140 %). Gain (0,40 − 0,26) × 730 = **102,20 €/mois**.
- **vm-test-04** → **arrêt / suppression** après accord du propriétaire (critères shutdown : CPU < 3 %, réseau ~0). Gain 0,20 × 730 = **146 €/mois**.
- Total ≈ **394 €/mois**, à recalculer au **coût effectif** si des réservations existent.
</details>

### Partie 2 — Créer puis détecter des orphelins avec Azure Resource Graph (20 min)
```bash
az disk create -g $RG -n disk-orphan --size-gb 4 --sku Standard_LRS
az network public-ip create -g $RG -n pip-orphan --sku Standard
az snapshot create -g $RG -n snap-old --source disk-orphan
```
Attendre 1–2 min (indexation Resource Graph), puis lancer les requêtes avec `az graph query -q "<requête>" -o table` ou dans le portail (*Resource Graph Explorer*).

```kusto
// 1. Disques managés non attachés
Resources
| where type =~ 'microsoft.compute/disks'
| where properties.diskState =~ 'Unattached'
| project name, resourceGroup, location, sku = tostring(sku.name),
          sizeGb = toint(properties.diskSizeGB), owner = tostring(tags.Owner),
          created = todatetime(properties.timeCreated)
```

Requêtes 2 (IP publiques non associées) et 3 (snapshots plus vieux que la rétention ; en lab, remplacer `ago(90d)` par `ago(5m)`) : les copier depuis [04 — Gaspillage](02-optimisation-usage/04-gaspillage.md), sections « IP publiques non associées » et « Snapshots anciens ».

```kusto
// 4. VMs arrêtées mais non désallouées (compute toujours facturé)
Resources
| where type =~ 'microsoft.compute/virtualmachines'
| extend power = tostring(properties.extended.instanceView.powerState.code)
| where power =~ 'PowerState/stopped'
| project name, resourceGroup, power
```

À retenir : en production, ces requêtes alimentent un **rapport hebdomadaire par tag Owner**, puis une remédiation automatisée après un délai (fiche 05).

### Partie 3 — Auto-shutdown et désallocation (15 min)
```bash
az vm create -g $RG -n vm-lab --image Ubuntu2204 --size Standard_B1s \
  --admin-username azureuser --generate-ssh-keys --public-ip-address "" --nsg ""
az vm auto-shutdown -g $RG -n vm-lab --time 1900      # heure en UTC
az vm stop -g $RG -n vm-lab                           # arrêtée, NON désallouée
az vm get-instance-view -g $RG -n vm-lab \
  --query "instanceView.statuses[1].displayStatus" -o tsv   # "VM stopped"
# relancer la requête 4 : la VM apparaît
az vm deallocate -g $RG -n vm-lab
az vm get-instance-view -g $RG -n vm-lab \
  --query "instanceView.statuses[1].displayStatus" -o tsv   # "VM deallocated"
```
Après l'heure d'auto-shutdown, contrôler l'état avec la même commande : seul *VM deallocated* coupe la facture compute. Pour un parc entier : Start/Stop VMs v2 ou une policy qui impose un tag de planning.

### Partie 4 — Lifecycle policy de stockage (10 min)
```bash
SA=stfcelab$RANDOM
az storage account create -g $RG -n $SA -l $LOC --sku Standard_LRS --kind StorageV2
az storage container create --account-name $SA -n logs --auth-mode login
# policy.json : copier la règle logs-tiering de la fiche 05 — Stockage (section Lifecycle management)
az storage account management-policy create -g $RG --account-name $SA --policy @policy.json
az storage account management-policy show -g $RG --account-name $SA -o jsonc
```
- La policy JSON (règle `logs-tiering` : Cool à 30 j, Cold à 90 j, Archive à 180 j, suppression à 2 555 j, snapshots et versions à 90 j) est dans [05 — Stockage](02-optimisation-usage/05-stockage.md).
- `prefixMatch` commence par le **nom du conteneur** (`logs/`).
- 2 555 jours ≈ 7 ans de rétention légale.
- La policy s'exécute environ une fois par jour : rien ne bouge pendant le lab.
- Les frais de suppression anticipée sont respectés (30 → 90 → 180 jours).
- Le compte est en LRS, ce qui permet l'Archive.

### Partie 5 — Exercice papier : prioriser 10 opportunités (20 min)
Coût de main-d'œuvre : 600 €/jour. Facteur de risque : faible 1 · moyen 0,7 · élevé 0,4. **Score = économie mensuelle × facteur ÷ jours.** Value threshold : payback ≤ 6 mois.

| # | Opportunité | Calcul de l'économie | Jours | Risque |
|---|---|---|---|---|
| 1 | 12 VMs de dev à 0,20 €/h, 24/7 → heures ouvrées 12 h × 5 j | ? | 2 | faible |
| 2 | 40 disques non attachés (600 €/mois), garder des snapshots (60 €/mois) | ? | 1 | faible |
| 3 | VM SQL prod 1 200 €/mois, p95 CPU 15 %, mémoire p99 35 % → demi-taille | ? | 3 | moyen |
| 4 | 100 To de logs en hot à 0,020 €/Go ; 80 % lus < 1×/an → cold à 0,004 €/Go | ? | 1 | faible |
| 5 | AKS 20 nœuds à 0,40 €/h, requests 3× l'usage → 12 nœuds après rightsizing | ? | 10 | moyen |
| 6 | Batch ETL 2 000 €/mois on-demand → spot à −70 % | ? | 8 | moyen |
| 7 | Ré-architecture d'un monolithe en serverless : −900 €/mois | 900 | 40 | élevé |
| 8 | 25 IP publiques libres à 3,60 €/mois | ? | 0,5 | faible |
| 9 | Egress : 50 To/mois cross-région à 0,02 €/Go → co-localiser | ? | 5 | moyen |
| 10 | Réécrire un job Python : −20 €/mois | 20 | 3 | faible |

<details><summary>Solution</summary>

| # | Économie €/mois | Score | Payback | Décision |
|---|---|---|---|---|
| 4 | 80 000 Go × 0,016 = **1 280** | 1 280 | 0,5 mois | Quick win n° 1 (vérifier les coûts de lecture) |
| 1 | 12 × 0,20 × 730 = 1 752 ; × (1 − 60/168) = **1 126** | 563 | 1,1 mois | Quick win |
| 2 | 600 − 60 = **540** | 540 | 1,1 mois | Quick win, après notification |
| 8 | 25 × 3,60 = **90** | 180 | 3,3 mois | Fill-in : automatiser |
| 5 | 8 × 0,40 × 730 = **2 336** | 163,5 | 2,6 mois | Big bet rentable : planifier |
| 3 | 1 200 − 600 = **600** | 140 | 3 mois | Faire, mais vérifier la réservation (double comptabilisation) |
| 9 | 50 000 Go × 0,02 = **1 000** | 140 | 3 mois | Faire (migration de données) |
| 6 | 2 000 × 0,70 = **1 400** | 122,5 | 3,4 mois | Faire après checkpointing ; compté en rate ou usage |
| 7 | **900** | 9 | 24 000 ÷ 900 ≈ 26,7 mois | Hors seuil : ne pas lancer pour le coût seul (sauf autre valeur) |
| 10 | **20** | 6,7 | 1 800 ÷ 20 = 90 mois | Money pit : ne pas faire |

- Quick wins (4, 1, 2, 8) : **3 036 €/mois** pour 4,5 jours.
- Total retenu (tout sauf 7 et 10) : 1 126 + 540 + 600 + 1 280 + 2 336 + 1 400 + 90 + 1 000 = **8 372 €/mois** (≈ 100 k€/an).
- Reporter en **savings** (baisse de facture vs baseline) ; recalculer au coût effectif si des engagements couvrent les ressources 3, 5 et 6.
</details>

### Partie 6 — Nettoyage (5 min)
```bash
az group delete -n $RG --yes --no-wait
# vérifier ensuite qu'aucun orphelin ne reste (requêtes 1 à 3), puis Cost Management le lendemain
```

## Questions d'entraînement

**Q1.** *(The Iron Triangle)* A product team must launch a highly available feature in two weeks for a major marketing event. Which trade-off is the most appropriate from a FinOps perspective?
A. Delay the launch until the architecture is fully cost-optimized
B. Accept a temporarily higher cost to secure speed and quality, document the decision, and schedule an optimization review after the event
C. Run the feature on spot capacity to minimize cost
D. Remove redundancy to stay within the original budget
<details><summary>Réponse</summary>

**B.** Speed et quality sont prioritaires, donc le coût est le coin sacrifié. Le principe FinOps demande un arbitrage **conscient** et documenté, puis revu.
A : sacrifie la vitesse alors que la date est fixe. C : le spot peut être récupéré, ce qui est incompatible avec la haute disponibilité. D : sacrifie la qualité exigée.
</details>

**Q2.** *(Optimizations)* Which dataset is the most appropriate basis for rightsizing a production VM?
A. Average CPU over the last 7 days
B. The single highest CPU spike ever recorded
C. p95 CPU and p95/p99 memory over a lookback window that covers a full business cycle, including month-end
D. CPU only, because memory cannot be measured in the cloud
<details><summary>Réponse</summary>

**C.** On dimensionne sur les percentiles hauts, mémoire comprise, sur un cycle métier complet.
A : la moyenne cache les pics, et 7 jours ratent la fin de mois. B : un pic isolé conduit au surdimensionnement. D : la mémoire se mesure, en général avec un agent dans l'OS invité.
</details>

**Q3.** *(Optimizations — calcul)* 20 development VMs cost $0.25/hour each and run 24/7 (730 hours/month). They will be scheduled to run 10 hours/day on weekdays only (about 217 hours/month). What is the approximate monthly saving?
A. $1,085
B. $1,825
C. $2,565
D. $3,650
<details><summary>Réponse</summary>

**C.** Avant : 20 × 0,25 × 730 = 3 650 $. Après : 20 × 0,25 × 217 = 1 085 $. Économie = **2 565 $** (≈ 70 %).
A : c'est le nouveau coût, pas l'économie. B : simple hypothèse de 50 %. D : c'est le coût initial.
</details>

**Q4.** *(Optimizations)* A Kubernetes cluster shows nodes at 30 % actual CPU utilization, yet new pods stay pending and the cluster autoscaler keeps adding nodes. What should the engineering team do first?
A. Buy commitments for all current nodes
B. Rightsize pod resource requests based on observed usage so the scheduler can bin-pack, letting the autoscaler remove nodes
C. Raise all pod limits to avoid throttling
D. Add a larger node pool
<details><summary>Réponse</summary>

**B.** Le scheduler place les pods selon leurs **requests**. Des requests gonflées rendent les nœuds « pleins » sur le papier. Les ajuster permet le bin packing et la réduction du nombre de nœuds.
A : engager une capacité surdimensionnée verrouille le gaspillage. C : les limits ne changent pas le placement. D : ajoute encore de la capacité inutilisée.
</details>

**Q5.** *(Optimizations)* An internal API runs on a pay-per-invocation serverless platform. Traffic is now constant, 24/7, with high and predictable utilization, and the monthly bill keeps growing. Which option is most likely to lower cost without hurting the service?
A. Keep serverless and enable a CDN
B. Move to provisioned containers or VMs sized to the steady load, then consider a commitment for the baseline
C. Move to spot instances
D. Switch to the archive storage tier
<details><summary>Réponse</summary>

**B.** À utilisation forte et constante, le provisionné bien dimensionné, puis engagé sur la base stable, coûte en général moins cher que le paiement à l'invocation.
A : un CDN aide la diffusion de contenu, pas le coût d'exécution d'une API interne. C : une API permanente ne tolère pas les interruptions. D : sans rapport avec le compute.
</details>

**Q6.** *(Optimizations)* Audit records must be kept for 7 years, are almost never read, and auditors accept a 48-hour retrieval delay. What is the most cost-effective approach?
A. Keep them in the hot tier with compression
B. A lifecycle policy that moves them to an archive tier after the minimum durations, with deletion at the end of retention
C. Move them to the cool tier permanently
D. Delete them after 1 year to save cost
<details><summary>Réponse</summary>

**B.** Accès quasi nul et délai de récupération tolérant : c'est le profil de l'archive, automatisé par une lifecycle policy (avec suppression à 7 ans).
A : le hot a le stockage le plus cher. C : le cool reste bien plus cher que l'archive pour 7 ans de rétention. D : viole l'obligation de conservation.
</details>

**Q7.** *(Optimizations)* A Spark cluster in Region A reads 40 TB per month from object storage in Region B, and data transfer charges are significant. What is the best fix?
A. Put a CDN in front of the storage account
B. Co-locate compute and data in the same region, or replicate the needed subset once instead of re-reading it
C. Increase the cluster size so jobs finish faster
D. Buy a commitment for the cluster
<details><summary>Réponse</summary>

**B.** L'egress inter-région se supprime en rapprochant le calcul de la donnée, ou en répliquant une fois le sous-ensemble utile.
A : le CDN sert la diffusion vers des utilisateurs, pas des lectures analytiques massives. C : ne change pas le volume transféré. D : réduit le taux du compute, pas les frais de transfert.
</details>

**Q8.** *(Data-Driven Decision Making)* A team rightsized a database from $10,000 to $6,000 per month. Separately, a policy blocked a planned oversized deployment that would have added $3,000 per month. How should the results be reported?
A. $7,000 of savings
B. $4,000 of savings and $3,000 of cost avoidance
C. $3,000 of savings and $4,000 of cost avoidance
D. $0, because the bill did not reach zero
<details><summary>Réponse</summary>

**B.** Le rightsizing fait baisser la facture par rapport à la baseline : ce sont des **savings** (4 000 $). Le déploiement bloqué n'a jamais été facturé : c'est du **cost avoidance** (3 000 $), à reporter séparément.
A : mélange les deux, ce qui gonfle les économies visibles. C : catégories inversées. D : absurde, les économies se mesurent par rapport à une baseline.
</details>

**Q9.** *(Sustainability)* An organization wants to reduce both cloud cost and carbon emissions quickly. Which action should come first?
A. Purchase carbon offsets for all cloud usage
B. Remove idle resources and rightsize over-provisioned workloads
C. Buy 3-year commitments for all workloads
D. Move every workload to the cheapest region
<details><summary>Réponse</summary>

**B.** Le Framework présente l'efficacité d'usage comme le levier principal pour réduire **à la fois** coût et carbone, sans arbitrage.
A : la compensation ne réduit pas les émissions réelles et coûte plus. C : réduit le taux, pas la consommation, et peut freiner la réduction de taille. D : la région la moins chère peut être plus carbonée, avec des contraintes de souveraineté et de latence.
</details>

**Q10.** *(Sustainability)* A nightly ML training job has a flexible 24-hour completion window and no data residency constraints. Which approach is carbon-aware?
A. Run it immediately at submission time, whatever the grid conditions
B. Schedule it when and where grid carbon intensity is lowest (time and region shifting), within the deadline
C. Run it on larger instances so it finishes faster regardless of energy use
D. Duplicate it across three regions for resilience
<details><summary>Réponse</summary>

**B.** Le carbon-aware computing décale les workloads flexibles dans le temps et/ou l'espace vers une électricité moins carbonée.
A : ignore l'intensité carbone. C : plus rapide n'est pas forcément moins d'énergie, et ce n'est pas carbon-aware. D : triple la consommation.
</details>

**Q11.** *(Sustainability — calcul)* A resource currently emits 500 kgCO2e per month. After rightsizing, the optimized resource would emit 350 kgCO2e per month. Using the FinOps Framework KPIs, what are Carbon Waste and Carbon Efficiency?
A. Carbon Waste 150 kgCO2e; Carbon Efficiency 0.70
B. Carbon Waste 350 kgCO2e; Carbon Efficiency 0.30
C. Carbon Waste 150 kgCO2e; Carbon Efficiency 1.43
D. Carbon Waste 0.30; Carbon Efficiency 150 kgCO2e
<details><summary>Réponse</summary>

**A.** Carbon Waste = actuel − optimisé = 500 − 350 = **150 kgCO2e**. Carbon Efficiency = optimisé ÷ actuel = 350 ÷ 500 = **0,70**.
B : confond waste et carbone optimisé, et donne l'inverse de l'efficiency (1 − 0,70). C : ratio inversé (500 ÷ 350). D : unités et formules mélangées.
</details>

**Q12.** *(Optimizations)* A database server needs 256 GB of RAM but only 8 cores of CPU. The database engine is licensed per core. Which option best reduces total cost?
A. Choose the general-purpose size with 256 GB, even though it brings 64 vCPUs
B. Choose a memory-optimized size with constrained (reduced) vCPUs, and apply existing licenses via BYOL / Hybrid Benefit if eligible
C. Run the database on spot instances
D. Split the database across eight small VMs with license-included images
<details><summary>Réponse</summary>

**B.** Avec une licence par cœur, les vCPU inutiles coûtent cher. Une taille mémoire avec vCPU contraints garde la RAM et réduit les cœurs à licencier ; le BYOL évite de repayer la licence.
A : on paie la licence de 64 cœurs pour en utiliser 8. C : une base de données stateful ne tolère pas les interruptions. D : multiplie licences et complexité sans réduire les cœurs.
</details>

**Q13.** *(Optimizations — FinOps for AI)* A customer-support assistant calls a large language model through a pay-per-token API. Spend has tripled. Analysis shows most requests are simple FAQ lookups, every call resends the same long system prompt, and the full conversation history is sent each turn. Which TWO actions reduce cost while keeping quality? (Choose two.)
A. Route simple requests to a smaller model that meets the quality bar, keeping the larger model for complex cases
B. Buy a provisioned throughput block sized to the current peak
C. Use prompt caching for the stable system-prompt prefix and trim the conversation history and retrieved context sent with each call
D. Switch every request to the most capable model to reduce the number of retries
E. Remove the per-team API keys to simplify billing
<details><summary>Réponse</summary>

**A et C.** Le paper *AI FinOps Overview* : le bon modèle est le moins cher qui atteint le niveau de qualité (routage) ; le prompt caching pour les préfixes stables et la réduction des tokens envoyés (historique, contexte) baissent le coût sans dégrader la qualité.
B : un débit réservé au pic est payé même vide ; il ne réduit pas le nombre de tokens. D : augmente le coût par token. E : supprime la clé d'allocation (une clé par équipe / application est la pratique recommandée).
</details>

**Q14.** *(Data-Driven Decision Making — FinOps for AI)* An AI document-extraction service ran 10,000 jobs last month for a total cost of $4,000. Only 8,000 jobs produced output that met the quality bar. What is the cost per successful outcome?
A. $0.40
B. $0.50
C. $0.32
D. $0.08
<details><summary>Réponse</summary>

**B.** Coût par résultat réussi = coût total de **tous** les runs ÷ runs qui atteignent le niveau de qualité = 4 000 ÷ 8 000 = **0,50 $**.
A : coût par run lancé (cache le coût des échecs). C : 0,40 × 0,8, formule inversée. D : coût des échecs seuls réparti à tort.
</details>

**Q15.** *(Optimizations — Licensing & SaaS)* A SaaS analytics tool has 500 provisioned seats; 300 users were active in the last 90 days. The contract allows true-ups but not true-downs and renews in four months. What should the engineering and FinOps teams do?
A. Nothing until the renewal date, then decide
B. Compute the Active-to-Provisioned User Ratio (60 %), reclaim and reassign dormant seats now, and complete the optimization with SAM and Procurement before renewal to negotiate on the cleaned-up volume
C. Cancel the contract immediately
D. Buy 100 more seats in advance to get a volume discount
<details><summary>Réponse</summary>

**B.** Active-to-Provisioned = 300 ÷ 500 = 60 % : 200 sièges dormants. Sans true-down en cours de contrat, on récupère et réaffecte maintenant, puis on renégocie au renouvellement après optimisation (critère Run de Licensing & SaaS).
A : revue seulement au renouvellement = Crawl. C : rupture sans analyse de la valeur ni des clauses. D : augmente le shelfware.
</details>

## Auto-test
1. Une VM de test est arrêtée depuis l'OS chaque soir. La facture compute ne baisse pas. Pourquoi ?
<details><summary>Réponse</summary>Elle est *Stopped* mais pas *deallocated* : la capacité reste réservée et facturée. La désallouer (`az vm deallocate`, ou un outil de planification dont on a contrôlé qu'il laisse la VM en *deallocated*). Disques et IP restent facturés de toute façon.</details>

2. Quel tier pour des logs bruts lus une fois par an, conservés 3 ans ?
<details><summary>Réponse</summary>Archive (après un passage éventuel en Cool/Cold), via une lifecycle policy avec suppression à 3 ans. Accepter jusqu'à 15 h de réhydratation et le coût de lecture. Le compte doit être en LRS / GRS / RA-GRS (pas ZRS).</details>

3. Une API reçoit 200 requêtes par jour, très irrégulières. Quel modèle ?
<details><summary>Réponse</summary>Serverless / consommation avec scale-to-zero (Functions consumption, Container Apps min 0) : on ne paie que l'exécution, au prix d'un éventuel cold start.</details>

4. Pourquoi rightsizer avant d'acheter une réservation ?
<details><summary>Réponse</summary>Sinon on s'engage 1 ou 3 ans sur une taille trop grande : le gaspillage est verrouillé au tarif réduit, et un rightsizing ultérieur peut laisser l'engagement inutilisé. Mais on n'attend pas la fin de toute l'optimisation : on engage la base stable.</details>

5. Deux options pour réduire un coût d'egress entre un job Databricks en West Europe et un stockage en North Europe ?
<details><summary>Réponse</summary>Co-localiser compute et données dans la même région ; filtrer/agréger avant transfert ou répliquer une fois la donnée utile au lieu de la relire à chaque job.</details>

## Sources
- FinOps Framework, Usage Optimization : https://www.finops.org/framework/capabilities/usage-optimization/
- FinOps Framework, Sustainability : https://www.finops.org/framework/capabilities/sustainability/
- FinOps Principles (trade-offs cost, quality, speed) : https://www.finops.org/framework/principles/
- FinOps Sustainability Working Group : https://www.finops.org/wg/sustainability/
- Fiche FOCP 05 (Architecting & Workload Placement, Licensing & SaaS, Rate) et ses sources finops.org
- Azure Advisor, recommandations VM / VMSS : https://learn.microsoft.com/en-us/azure/advisor/advisor-cost-recommendations
- Azure Advisor score : https://learn.microsoft.com/en-us/azure/advisor/advisor-score
- Azure Blob access tiers : https://learn.microsoft.com/en-us/azure/storage/blobs/access-tiers-overview
- Azure VM metrics (Available Memory Bytes) : https://learn.microsoft.com/en-us/azure/azure-monitor/reference/supported-metrics/microsoft-compute-virtualmachines-metrics
- Azure Carbon optimization : https://learn.microsoft.com/en-us/azure/carbon-optimization/overview
- AKS Node Auto Provisioning : https://learn.microsoft.com/azure/aks/node-auto-provisioning
- AWS Sustainability console (remplace CCFT) : https://aws.amazon.com/about-aws/whats-new/2026/03/aws-launches-sustainability-console
- AWS CCFT, scope 3 : https://aws.amazon.com/about-aws/whats-new/2025/10/aws-customer-carbon-footprint-tool-scope-3-emissions-data
- AWS Graviton (prix-performance, énergie) : https://aws.amazon.com/ec2/graviton/
- AWS Well-Architected, Sustainability Pillar : https://docs.aws.amazon.com/wellarchitected/latest/sustainability-pillar/sustainability-pillar.html
- Google Cloud Carbon Footprint, méthodologie : https://docs.cloud.google.com/carbon-footprint/docs/methodology
- SCI (Green Software Foundation) : https://sci-guide.greensoftware.foundation/ · ISO/IEC 21031:2024 : https://www.iso.org/standard/86612.html
- FinOps Framework, Licensing & SaaS : https://www.finops.org/framework/capabilities/licensing-saas/
- FinOps Foundation, AI FinOps Overview : https://www.finops.org/wg/finops-for-ai-overview/
- FinOps Foundation, Total Cost of AI (TCA) : https://www.finops.org/wg/total-cost-of-ai-tca/
- FinOps Foundation, sujet FinOps for AI : https://www.finops.org/topic/finops-for-ai/
- Amazon EKS pricing (control plane, extended support) : https://aws.amazon.com/eks/pricing/
- GKE pricing (cluster management fee, free tier) : https://cloud.google.com/kubernetes-engine/pricing
- AKS pricing tiers Free / Standard / Premium : https://learn.microsoft.com/azure/aks/free-standard-pricing-tiers
- AKS Standard à 0,10 $/cluster/h : https://learn.microsoft.com/azure/architecture/aws-professional/eks-to-aks/cost-management
- Plan du cours FCE (modules) : https://learn.finops.org/finops-certified-engineer-course-materials
- Azure Monitor Logs table plans : https://learn.microsoft.com/azure/azure-monitor/logs/logs-table-plans
- CloudWatch Logs log classes : https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CloudWatch_Logs_Log_Classes.html

Contenu paraphrasé du FinOps Framework (FinOps Foundation, licence CC BY 4.0).
