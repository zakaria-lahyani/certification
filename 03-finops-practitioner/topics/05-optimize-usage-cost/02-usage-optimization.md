# Usage Optimization — FinOps Certified Practitioner
> Fiche détaillée du sujet « Usage Optimization » de la mind map de [05 — Optimize Usage & Cost](../05-optimize-usage-cost.md). Domaine officiel : **Optimize Usage & Cost** (capability **Usage Optimization**).

## L'essentiel en 5 lignes
- **Principe** : consommer le juste nécessaire ; ressources bien choisies, bien dimensionnées, allumées seulement quand il faut, au coût et à l'impact environnemental minimaux.
- **Engineering** fait le travail (principe 3), guidé par une stratégie FinOps et Product avec des seuils valeur/risque (value thresholds).
- Leviers : suppression du gaspillage, scheduling du hors production, autoscaling, rightsizing, licences et SaaS, déplacement temporel ou géographique, stockage, modernisation.
- Ancien nom **Workload Optimization**, renommée en 2026 pour tous les scopes ; le **rightsizing** est une pratique, pas une capability.
- KPI phare : **COIN** = [1 − (opportunités ÷ coût total)] × 100, de 0 à 100 ; aussi Optimization ROI et Auto-scaling Efficiency Rate.

## Consommer moins : le principe
### Définition officielle
- **Usage Optimization** : s'assurer que les ressources de tous les FinOps Scopes sont **bien choisies, bien dimensionnées, allumées seulement quand il faut, bien configurées et fortement utilisées**, pour répondre aux exigences au **coût et à l'impact environnemental les plus bas**. C'est la capability la plus pratiquée du domaine.
- **Historique** : Workload Optimization regroupait les anciennes capabilities *Resource Utilization & Efficiency* et *Workload Management & Automation* (pages archivées « previous capabilities », qui renvoient vers Usage Optimization) ; renommée Usage Optimization en **2026**.
- Autres KPIs liés : PUE et WUE (voir [Autres KPIs officiels](#autres-kpis-officiels)).

### Coût = quantité × taux
- Usage Optimization agit sur la **quantité** consommée ; Rate Optimization agit sur le **taux** ([03](03-rate-optimization.md)).
- « Use less » ne veut pas dire « couper » : on cherche à consommer **le juste nécessaire** pour le résultat attendu, en arbitrant coût, qualité, performance et environnement.
- Parfois une **utilisation plus élevée** est justifiée par la valeur business ; parfois les objectifs de coût priment sur le carbone ou la performance (le framework le dit explicitement).
- **Waste** (terminologie) = « usage ou coût de ressources qui n'apporte **aucune valeur** à l'organisation ».

### Les 3 blocs d'activités officielles

| Bloc | Contenu |
|---|---|
| **Creating a Usage Optimization Strategy** | Évaluer les workloads **cloud, SaaS et on-prem** ; fixer des **seuils valeur / risque** ; cibles de coût, performance, durabilité ; règles d'équilibre entre usage et options de rate / engagements ; arbitrages coût, qualité, performance, environnement |
| **Managing Usage Optimizations** | **Recommandations actionnables** adaptées à chaque persona ; priorisation **prod / préprod** selon urgence, risque, impact ; **délais réalistes et propriétaires** convenus avec Engineering ; alignement avec Sustainability et ITAM |
| **Understanding Where Opportunities Have Value** | Évaluer services modernes, managés, automatisés ; bénéfice face au temps d'ingénierie ; **ROI** (économies et gains vs effort, risque, perturbation) ; **méthode de classement cohérente** |

### Stratégies types citées par le framework

| Stratégie | Contenu |
|---|---|
| **Foundational** | Seuils, règles d'arbitrage, KPIs ; élasticité, rightsizing, stockage, choix du processeur, placement |
| **Practical cloud and workload** | Élasticité, scheduling, serverless, rightsizing automatisé avec les outils natifs et l'IaC |
| **AI and GenAI** | Adapter la taille du modèle à la valeur du cas d'usage ; efficacité GPU (pooling, multi-tenancy, scaling dynamique) ; coût d'inférence réduit par batching, cache, RAG, quantization, routing ; contrôler les workflows agentiques et modes « enhanced » qui multiplient les tokens |
| **Measure efficiency and commitment waste** | Classer valeur vs effort ; suivre taux d'économies, gains d'efficacité, couverture |

## Rightsizing : redimensionner au juste besoin
- **Définition (terminologie)** : faire correspondre un workload à une ressource dimensionnée pour fonctionner efficacement avec un **minimum de gaspillage**, à partir de l'**usage mesuré dans le temps**. Ne pas se fier aux **moyennes** ; la supervision technique (Engineering) doit toujours être impliquée.
- **Quand** (framework) : ressource **qui ne peut pas scaler** mais tourne **durablement à faible utilisation** → ajuster **taille, scale ou tier**.
- **Précautions officielles** :
  - surveiller les **cycles longs de forte utilisation** (pics de fin de mois) ;
  - respecter les contraintes de **garantie, contrat et performance logicielle** ;
  - **Coordonner avec Engineering** : le rightsizing est souvent **disruptif**.
- **Lien avec les engagements** : rightsizer une ressource couverte par un engagement resource-based peut créer de la **vacancy** et une **double comptabilisation** des économies → coordination avec Rate Optimization (instance size flexibility, échange).

### Exemple chiffré
VM de base de données : 8 vCPU à **0,40 €/h**, CPU p95 à 18 %, mémoire 25 % depuis 3 mois. Taille inférieure 4 vCPU à **0,20 €/h** (p95 projeté ~36 %, sous un seuil cible de 60 %).
- Coût actuel : 0,40 × 730 h = **292 €/mois**.
- Coût après : 0,20 × 730 = **146 €/mois**.
- Économie : **146 €/mois**, soit 1 752 €/an (−50 %).
- Si la VM est couverte par une réservation de la taille 8 vCPU **sans** flexibilité de taille, l'économie on-demand est fictive tant que l'engagement court : on paie l'engagement et la nouvelle taille. Avec **instance size flexibility**, la remise s'applique à la nouvelle taille et libère de la capacité pour d'autres VMs de la même famille.

## Scheduling : éteindre le hors production
- **Workload management** (officiel) : programmer les ressources **hors production** pour qu'elles ne tournent **que quand c'est nécessaire** ; gérer les **déclencheurs** des exécutions élastiques (fonctions serverless, **tokens d'IA**) pour éviter les appels peu utiles.
- Cible n° 1 : dev, test, recette, sandboxes, clusters d'analyse interactifs (arrêt automatique en cas d'inactivité).

### Exemple chiffré
VM de dev à **0,50 €/h**, allumée 24/7 (**730 h/mois**), utilisée 10 h/jour, 5 jours/semaine.

| Scénario | Heures / mois | Coût / mois | Économie |
|---|---|---|---|
| 24/7 | 730 | 0,50 × 730 = **365 €** | — |
| 10 h × 5 j | 50 × 52 ÷ 12 ≈ **216,7** | ≈ **108 €** | ≈ **257 €** (−70 %) |
| 12 h × 5 j (marge) | 60 × 52 ÷ 12 = **260** | **130 €** | **235 €** (−64 %) |

- Règle utile : une semaine de 168 h ; une plage de 50 h = 29,8 % du temps → **−70 %** d'heures.
- Le scheduling d'une ressource couverte par un engagement **réduit l'utilisation** de cet engagement : à coordonner.

## Autoscaling : suivre la demande
- **Scaling** (officiel) : introduire un **scaling dynamique** là où l'usage a des **patterns cycliques**.
- Différence avec le rightsizing : l'autoscaling suit la demande **dans le temps** ; le rightsizing corrige une taille **fixe** trop grande.
- **Auto-scaling Efficiency Rate** = **coût d'un fonctionnement à capacité maximale pour satisfaire la demande ÷ coût du fonctionnement autoscalé pour la même demande**. Plus haut = scaling plus efficace. On peut utiliser l'**effective cost** ou le **list cost** (le list cost isole l'effet du scaling de celui des remises). Source : données de facturation du fournisseur.

### Exemple chiffré
Front web : pic à **20 nœuds** (12 h-14 h), **0,50 €/h** par nœud.
- Capacité maximale permanente : 20 × 730 × 0,50 = **7 300 €/mois**.
- Autoscalé : 5 840 nœud-heures consommées sur le mois (moyenne 8 nœuds) → 5 840 × 0,50 = **2 920 €/mois**.
- **Auto-scaling Efficiency Rate = 7 300 ÷ 2 920 = 2,5**. Économie : 4 380 €/mois.

## Supprimer le gaspillage et autres leviers
### Waste reduction (officiel)
- Supprimer : **stockage inutilisé** (disques non attachés), **snapshots ou sauvegardes en excès**, **sandboxes idle**, **licences redondantes**, **sièges SaaS inactifs**.
- **Automatiser** le provisionnement et le nettoyage là où le gaspillage revient.
- **Stockage** : inefficacité latente fréquente, ex. données **compressibles non compressées**, données **rarement lues sur un tier premium** → compression, tiering, déduplication, cycle de vie.

### Exemple chiffré : stockage
Logs de 3 ans : 50 To en tier chaud à **0,020 €/Go/mois**, lus moins d'une fois par an. Tier archive hypothétique à **0,002 €/Go/mois** (prix fictifs).
- Avant : 50 000 Go × 0,020 = **1 000 €/mois**.
- Après : 50 000 × 0,002 = **100 €/mois** → **900 €/mois** d'économie, à mettre en regard des frais de lecture et de la latence de réhydratation, et de la **rétention légale**.

### Les autres leviers

| Levier | Quand | Exemple |
|---|---|---|
| **License & SaaS optimization** | Droits assignés vs consommés | Revoir régulièrement assignations et droits ([04](04-licensing-saas.md)) |
| **Temporal shifting** | Processus flexible | Lancer le batch quand le compute est moins cher ou l'électricité **moins carbonée** |
| **Geographic shifting** | Workload flexible | Région au meilleur prix ou à plus faible intensité carbone, **sous réserve** de conformité, souveraineté et performance |
| **Modernization** | Nouvelle génération, serverless, nouveau tier | Chaque nouveauté **déclenche une revue** ; pas d'action immédiate obligatoire, mais intégrée au planning ; compter le **coût complet du changement** (main-d'œuvre, perturbation, complexité de migration) |
| **Spot** | Workload interruptible | Compte comme rate **ou** usage optimization, car il faut **modifier le workload** ([03](03-rate-optimization.md)) |

### Value thresholds
- Seuils **valeur / risque** fixés dans la stratégie pour ne pas consommer du temps d'ingénierie sur des gains triviaux.
- Exemple : un gain de **15 €/mois** demande **2 jours** d'ingénierie à 600 €/jour = **1 200 €** → retour en 1 200 ÷ 15 = **80 mois**, plus un risque de régression → **ne rien faire** (sous le seuil).
- À **Run**, un **tri automatique** ne présente aux personas que les opportunités au-dessus des seuils de valeur et d'effort.

## COIN : l'indice d'optimisation des coûts
### Formule officielle
**COIN (Cost Optimization Index) = [1 − (Total Savings Opportunity ÷ Total Cost)] × 100**
- Score de **0 à 100**, **plus haut = mieux** ; fonctionne comme l'**inverse du gaspillage**.
- S'applique à n'importe quel découpage : équipe, service, compte.
- Chaque opportunité d'économie a **son propre modèle de calcul**.
- Sources : rapports de facturation fournisseur, magasin de données d'utilisation.

### Exemple officiel, pas à pas
Équipe avec un coût total de **500 $** :

| Poste | Coût | Modèle | Opportunité |
|---|---|---|---|
| Stockage legacy | 100 $ | 20 % d'économie possible | 100 × 0,20 = **20,00 $** |
| Compute | 100 $ | P95 d'utilisation 25 % pour une cible de 30 % | 100 × (1 − 25 ÷ 30) = **16,67 $** |
| Réseau | 100 $ | 25 % d'économie via une fonctionnalité fournisseur | 100 × 0,25 = **25,00 $** |
| Reste (non détaillé par la page) | 200 $ | aucune opportunité | 0 |
| **Total** | **500 $** | | **61,67 $** |

COIN = [1 − (61,67 ÷ 500)] × 100 = (1 − 0,1233) × 100 ≈ **87,7** (la page indique 87,66). Environ **12 %** de la dépense est du gaspillage connu, **88 %** est efficace.

### Autre exemple
Coût mensuel 40 000 $, opportunités 6 000 $ → COIN = [1 − 0,15] × 100 = **85**. Le **% de gaspillage** est 15 : ne pas confondre les deux.

## Autres KPIs officiels

| KPI | Formule | Exemple |
|---|---|---|
| **Optimization ROI** (Efficiency & Performance ROI, FinOps for Data Center WG) | (Cost Savings + Performance Gains) ÷ Implementation Cost | (30 000 + 10 000) ÷ 16 000 = **2,5** |
| **Auto-scaling Efficiency Rate** | Coût capacité max ÷ coût autoscalé, même demande | 7 300 ÷ 2 920 = **2,5** |
| **Data Center PUE** | Total Facility Power ÷ IT Equipment Power ; **1,0 = idéal** | 1 500 kW ÷ 1 200 kW = **1,25** |
| **PUE / WUE entre régions ou fournisseurs** | PUE = énergie totale du site ÷ énergie IT ; **WUE** = eau totale utilisée par le data center ÷ énergie IT (kWh) | 36 000 L ÷ 120 000 kWh = **0,3 L/kWh** |

- Certains fournisseurs publient PUE et WUE **par région** : à utiliser pour le choix de région ou de fournisseur, toujours sous contrainte de conformité et de confidentialité.
- **Mesures de succès** : pratiques appliquées avec constance ; **effective rates** en baisse face aux baselines ; bibliothèque de KPIs et de **waste** ; KPIs d'unit economics ; **part des recommandations traitées en hausse** et **délai de résolution en baisse** ; impact financier et durabilité mesuré ; couverture de l'automatisation ; benchmarks ; arbitrages documentés.

## Shift left
- Configurer les **contrôles de consommation à la conception**, avant la mise en service, plutôt que de découvrir le gaspillage lors de balayages ultérieurs.
- Progression par niveau :
  - **Crawl** : revue **manuelle et périodique** des ressources déjà en service.
  - **Walk** : contrôles de consommation, **quotas**, **tiering**, **règles d'expiration** définis **lors de l'approbation d'un type de ressource**.
  - **Run** : contrôles (limites de modèle, de requêtes, d'API, d'**egress**) **appliqués automatiquement au moment de la consommation**.

## Maturité Crawl / Walk / Run

Critères officiels (paraphrase), par niveau :

- **Crawl** :
  - Stratégie de base (zones prioritaires, critères simples, premiers KPIs coût et carbone)
  - Visibilité via facturation ou monitoring
  - Optimisation **périodique et manuelle**
  - Un indicateur d'efficacité métier simple
  - Zones familières
  - Travail **réactif et informel**, pas de suivi formel
  - Durabilité émergente
- **Walk** :
  - Stratégie différenciée par type d'usage et catégorie technologique
  - Valeur financière, opérationnelle et durabilité utilisée pour prioriser
  - **Économie estimée par opportunité** (« rightsizing : X $/mois et Y % de carbone en moins »)
  - Coût et effort estimés
  - Recommandations **documentées, suivies, comparées au réel**
  - **Automatisation basique**
  - Contrôles définis à l'approbation du type de ressource
- **Run** :
  - Stratégie couvrant tous les usages et scopes, attentes par persona, KPIs financiers, opérationnels et durabilité
  - Contrôles **automatiques au point d'usage**
  - Données coût, utilisation, durabilité normalisées
  - **Automatisation large** (alerte, action, nettoyage de l'idle, rightsizing)
  - **Tri automatique** par seuils
  - Suivi de bout en bout et réel vs estimé
  - **Benchmarking**

## Personas

| Persona | Rôle |
|---|---|
| **FinOps Practitioner** | Tient la **stratégie**, facilite la collaboration, **récupère** licences et capacité inutilisées, données et reporting, **trie** les opportunités (y compris l'équilibre avec Rate Optimization), suit les recommandations vs estimations, fixe les règles d'arbitrage |
| **Engineering** | Construit et achète conformément à la stratégie dès le départ, définit **rétention et récupération**, applique **élasticité et rightsizing**, automatise la mesure, revoit l'utilisation, s'engage sur des délais, suit la modernisation |
| **Finance** | Identifie les écarts d'efficacité, chiffre le **coût de l'inaction**, aide à fixer des cibles, intègre les économies aux **budgets et prévisions**, modélise les arbitrages |
| **Procurement** | Intègre les changements d'usage prévus aux **contrats et engagements**, exige données et reporting des fournisseurs, privilégie les offres efficaces et durables, renégocie quand l'usage change |
| **Product** | Fixe KPIs de service et **limites de performance**, fournit **prévisions de demande**, objectifs et critères de succès, évalue l'impact business, intègre l'efficacité aux roadmaps |
| **Leadership** | Vision de la valeur, **sponsorise** KPIs et cibles, priorise, fait de l'optimisation un engagement continu, récompense les progrès |

## Entrées et sorties officielles (approfondissement)
**Entrées**
- **Reporting & Analytics** : ressources sous-utilisées, idle, décalées de la demande.
- **Data Ingestion** : performance, utilisation, durabilité ; schémas ouverts comme **FOCUS**.
- **Unit Economics** ; **Anomaly Management** (changements d'usage inattendus).
- Cibles et seuils de Finance et Product ; approbations Finance ; données carbone et eau ; **rate guidance**.

**Sorties**
- **Guidance pour Procurement** : usage prévu, négociations, engagements.
- Entrées pour **Planning & Estimating** et **Forecasting**.
- **Mini business case** par opportunité : raison, valeur, effort, arbitrages.
- Données d'impact environnemental pour **Sustainability** ; stratégie affinée en continu.

## Tableaux de comparaison / de décision

| Constat | Levier | Qui agit |
|---|---|---|
| Ressource sans valeur (disque orphelin, sandbox oubliée) | **Waste reduction** (suppression) | Engineering |
| Hors prod allumée 24/7, utilisée en journée | **Scheduling** | Engineering |
| Trafic cyclique, ressource scalable | **Autoscaling** | Engineering |
| Ressource non scalable, utilisation durablement basse | **Rightsizing** | Engineering, coordonné avec FinOps (engagements) |
| Batch relançable, sans état | **Spot** (rate ou usage) | Engineering + Product |
| Nouvelle génération moins chère à performance égale | **Modernization** | Engineering |
| Données froides en tier premium | **Tiering / lifecycle** | Engineering |
| Gain trivial, risque élevé | **Ne rien faire** (value threshold) | FinOps (tri) |
| Batch flexible, région bas carbone autorisée | **Geographic / temporal shifting** | Engineering |

| | Rightsizing | Autoscaling | Scheduling |
|---|---|---|---|
| Problème | Taille fixe trop grande | Demande variable | Usage limité à certaines heures |
| Effet | Taille réduite en permanence | Capacité suit la demande | Ressource éteinte hors plage |
| Risque | Disruptif, pics de fin de mois | Configuration, latence de montée | Oubli de rallumage, jobs de nuit |

## Pièges d'examen
- « Rightsizing » proposé comme **capability** : c'est une **pratique** de Usage Optimization.
- « Workload Optimization » ou « Resource Utilization & Efficiency » : **anciens noms** de Usage Optimization.
- Confondre **COIN** et **% de gaspillage** : COIN 85 = 15 % de gaspillage.
- Rightsizer sur la **moyenne** d'utilisation : utiliser l'usage mesuré dans le temps (p95, pics de fin de mois).
- Faire faire le rightsizing par FinOps seul : c'est **Engineering** qui agit ; FinOps porte la stratégie, trie et suit.
- Optimiser une opportunité **sous le value threshold** parce qu'« une économie est une économie » : le coût du travail et du risque compte.
- Oublier que rightsizing ou scheduling peuvent créer de la **vacancy** sur un engagement et une **double comptabilisation** des économies.
- Croire que l'utilisation la plus basse est toujours le but : une utilisation plus haute peut être justifiée par la valeur, et la performance compte.
- Croire que le geographic shifting est libre : **conformité, souveraineté, performance** d'abord.

## Questions flash
1. Quelle est la formule du COIN et son intervalle ?
<details><summary>Réponse</summary>

**[1 − (Total Savings Opportunity ÷ Total Cost)] × 100**, de **0 à 100**, plus haut = mieux.
</details>

2. Coût 200 000 €, opportunités 30 000 € : COIN ?
<details><summary>Réponse</summary>

[1 − 0,15] × 100 = **85**.
</details>

3. Quand le framework recommande-t-il le rightsizing plutôt que l'autoscaling ?
<details><summary>Réponse</summary>

Pour une ressource **qui ne peut pas scaler** mais tourne **durablement à faible utilisation**.
</details>

4. Une VM à 0,50 €/h passe de 730 h à 260 h/mois. Économie ?
<details><summary>Réponse</summary>

(730 − 260) × 0,50 = **235 €/mois** (−64 %).
</details>

5. Formule de l'Auto-scaling Efficiency Rate ?
<details><summary>Réponse</summary>

**Coût à capacité maximale pour la demande ÷ coût autoscalé pour la même demande** ; plus haut = mieux.
</details>

6. Quel était le nom de la capability avant 2026 ?
<details><summary>Réponse</summary>

**Workload Optimization** (elle-même issue de Resource Utilization & Efficiency + Workload Management & Automation).
</details>

7. Qui fait l'essentiel du travail de Usage Optimization, et selon quel principe ?
<details><summary>Réponse</summary>

**Engineering**, principe 3 : *Everyone takes ownership for their technology usage*.
</details>

8. À quel niveau les contrôles de consommation sont-ils appliqués automatiquement au point d'usage ?
<details><summary>Réponse</summary>

**Run** (Walk : définis à l'approbation du type de ressource ; Crawl : revue manuelle).
</details>

9. Citez deux sorties officielles de la capability.
<details><summary>Réponse</summary>

**Guidance pour Procurement** sur l'usage prévu et les engagements ; **mini business case** par opportunité ; entrées pour Forecasting ; données pour Sustainability.
</details>

10. Formule de l'Optimization ROI ?
<details><summary>Réponse</summary>

**(Cost Savings + Performance Gains) ÷ Implementation Cost**.
</details>

## Sources
- https://www.finops.org/framework/capabilities/usage-optimization/ — définition, activités, leviers, modernisation, stratégies (dont IA), shift left, maturité, personas, COIN (exemple 500 $ / 61,67 $), Optimization ROI, Auto-scaling Efficiency Rate, PUE, WUE, inputs et outputs
- https://www.finops.org/assets/terminology/ — Rightsizing, Waste, PUE
- https://www.finops.org/framework/capabilities/rate-optimization/ — spot compté comme usage optimization, conflits rightsizing / engagements
- https://www.finops.org/insights/2026-finops-framework/ — renommage Workload Optimization → Usage Optimization
- https://www.finops.org/framework/principles/ — principe 3

Contenu paraphrasé du FinOps Framework (FinOps Foundation, licence CC BY 4.0). Les prix des exemples (VM, stockage) sont fictifs.
