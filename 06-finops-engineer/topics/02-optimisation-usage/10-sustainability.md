# Sustainability — FinOps Certified Engineer
> Fiche détaillée du sujet « Sustainability » de la mind map de [02 — Optimiser l'usage](../02-optimisation-usage.md). Domaine officiel : **Sustainability** (thème du cours FCE) ; capability **Sustainability** (domaine *Optimize Usage & Cost* du Framework, données utilisées dans d'autres domaines).

## L'essentiel en 5 lignes
- **Principe** : on pèse le carbone à côté du coût ; le premier levier, gagnant sur les deux, est de supprimer l'inactif et d'utiliser mieux.
- **Scopes GHG** : 1 direct, 2 électricité achetée, 3 chaîne de valeur ; les scopes 1 et 2 du fournisseur = scope 3 du client.
- **KPIs** : Carbon Waste = carbone actuel − carbone optimisé ; Carbon Efficiency = carbone optimisé ÷ carbone actuel.
- **Carbon-aware** : l'intensité carbone varie selon la région et l'heure → time shifting, region shifting, demand shaping, si les contraintes le permettent.
- **SCI = ((E × I) + M) par R** (ISO/IEC 21031:2024) : un taux par unité fonctionnelle, que les compensations carbone ne font pas baisser.

## La capability vue par l'ingénieur
- Définition : *« Incorporating sustainability criteria and metrics into FinOps activities »*, en équilibrant l'efficacité environnementale avec la valeur financière.
- **GreenOps** : terme d'usage courant (absent de la page du Framework) pour la même idée, réduire l'empreinte carbone par l'usage efficace des ressources.

Bases (définition, personas, place dans le Framework) : fiche FOCP [Sustainability](../../../03-finops-practitioner/topics/05-optimize-usage-cost/05-sustainability.md). Application Azure : [06 — Durabilité](../06-azure-databricks-finops/04-durabilite.md).

### Responsabilités Engineering (page Framework)

| Responsabilité | Concrètement |
|---|---|
| Comprendre la stratégie et les priorités durabilité de l'organisation pour ses systèmes | Connaître les cibles de réduction de son périmètre |
| Considérer l'impact durabilité des décisions de ressources **à côté du coût** ; déployer des solutions **élastiques et efficaces** | Autoscaling, scale-to-zero, rightsizing |
| Connaître l'impact des services et options d'infrastructure | Génération récente, ARM, régions moins carbonées |
| **Suivre les métriques de durabilité avec les métriques de coût et de performance** | Tableau de bord unique coût + carbone par service |
| **Remonter les arbitrages** quand la durabilité entre en conflit avec le coût ou la performance | Décision explicite avec Product et FinOps |
| Se tenir à jour des outils et pratiques d'efficacité carbone | Carbon Aware SDK, patterns GSF |
| Choisir des services, patterns et placements **approuvés** | Catalogue de la plateforme |

### Maturité

| Niveau | Signe |
|---|---|
| **Crawl** | Évaluation **après** déploiement par reporting périodique ; données carbone mal intégrées, reporting manuel ; collaboration informelle |
| **Walk** | Données carbone partagées avec l'ingénierie et le produit à un grain plus fin, pas encore pleinement intégrées aux coûts ; métriques durabilité dans l'allocation et le chargeback ; collaboration plus structurée |
| **Run** | Durabilité prise en compte dans **toutes** les migrations, constructions et optimisations ; reporting normalisé entre fournisseurs, intégré aux coûts, allouable aux équipes (méthodologies réconciliées, ex. alignement GHG Protocol) |
| **Run** (suite) | Métriques dans l'allocation, le chargeback et les **unit economics** ; contribution aux standards |

Entrées de la capability : données carbone des fournisseurs (via *Data Ingestion*), recommandations des fournisseurs comparant types d'infrastructure, régions ou architectures, outils tiers et benchmarks, coordination avec les fonctions durabilité de l'organisation, stratégie et cibles venant de la direction et de la Finance.

## Scopes 1, 2 et 3 du GHG Protocol
### Les définitions (GHG Protocol)

| Scope | Contenu | Exemples côté fournisseur cloud |
|---|---|---|
| **Scope 1** | Émissions **directes** | Groupes électrogènes, chauffage, véhicules, fuites de réfrigérants |
| **Scope 2** | **Électricité** (et énergie) achetée | Électricité des data centers |
| **Scope 3** | **Chaîne de valeur**, amont et aval | Fabrication des serveurs et bâtiments (*embodied*), transport, déplacements, pertes de transport d'électricité, extraction des combustibles |

- Pour le **client** cloud, les scopes 1 et 2 du fournisseur (et la part qui lui est allouée du scope 3 du fournisseur) entrent dans **son propre scope 3** (biens et services achetés). Les outils fournisseurs rapportent les émissions **attribuées au client** ventilées selon les scopes **du fournisseur**.
- Le Framework cite les scopes 1, 2 et 3 comme exigences de données et obligations de reporting (personas FinOps Practitioner, Finance, allied personas).

### Location-based vs market-based

| Méthode | Principe | Effet |
|---|---|---|
| **Location-based** (LBM) | Facteur d'émission **moyen du réseau local** (Google : facteurs **horaires**, sans crédit pour les achats d'énergie propre) | Reflète le réseau physique ; utile pour décider **où** et **quand** exécuter |
| **Market-based** (MBM) | Intègre les **achats contractuels** d'énergie renouvelable du fournisseur (Google : facteurs annuels) | Souvent plus bas ; reflète les choix d'achat du fournisseur |

La page Framework note que l'identification par région dépend de *« if CSP supports carbon reporting as market-based or location-based »* : comparer deux fournisseurs exige la **même méthode**.

### Opérationnel vs embodied
- **Opérationnel** : énergie consommée pendant l'exécution (scope 2 du fournisseur, et scope 1 pour le secours).
- **Embodied** : fabrication, transport et fin de vie du matériel et des bâtiments (scope 3 du fournisseur). Google l'amortit sur **4 ans** pour les équipements et **20 ans** pour les bâtiments.
- Conséquence : allonger la durée de vie utile et **mieux remplir** le matériel existant réduit le carbone par unité ; ajouter du matériel inutilisé ajoute de l'embodied.

### Les outils fournisseurs (état décembre 2026)

| Outil | Ce qu'il donne | État |
|---|---|---|
| **AWS Sustainability console** | Émissions estimées par **scope 1, 2 et 3**, par région et par service, toutes régions commerciales ; méthodes **MBM et LBM** ; API / SDK ; exports CSV ; pas besoin de permissions de facturation | Lancée le **31 mars 2026**, gratuite |
| **AWS Customer Carbon Footprint Tool** (CCFT) | Ancien outil dans la console de facturation (scope 3 ajouté en octobre 2025) | **Déprécié le 30 juin 2026** |
| **Azure Carbon optimization** | Émissions par ressource, groupe de ressources, abonnement, type, région ; vue **billing account** ; recommandations (SKU plus efficaces, arrêt de l'inactif) avec impact carbone et coût ; REST API et CSV | Outil recommandé, gratuit |
| Azure Carbon optimization (suite) | **Mensuel**, données du mois précédent **au jour 19**, **12 mois** de rétention ; rôles Owner, Contributor, Reader ou **Carbon optimization Reader** | — |
| **Azure Emissions Impact Dashboard** (Power BI) | Reporting d'entreprise, scopes 1 à 3 | **Retrait le 31 mars 2027** (exporter l'historique avant) |
| **Google Cloud Carbon Footprint** | Scope 1, scope 2 **location- et market-based**, scope 3 ; par **projet, produit et région** ; agrégation **mensuelle** | Actif |

Les banques de questions peuvent encore citer les anciens noms (CCFT, Emissions Impact Dashboard) : retenir la fonction, pas le nom.

## Les KPIs du Framework, avec calculs

| KPI | Formule (page Framework) |
|---|---|
| **Carbon Waste** | Carbone de la ressource actuelle − carbone de la ressource optimisée pour le besoin réel |
| **Carbon Efficiency** | Carbone optimisé ÷ carbone actuel |
| **Carbon per Unit of Cloud Service SKU** | Émissions totales (kgCO2e) ÷ usage total de la ressource (SKU) |
| **Carbon per Unit of Cloud Spend** | CO2e par unité monétaire (voir la note sous le tableau) |
| **Forecast Accuracy Rate for Carbon Emissions** | (Émissions prévues − émissions réelles) ÷ émissions prévues |
| **% CSP Cloud Carbon Tagging Policy Compliant** | Émissions des ressources conformes à la politique de tags ÷ émissions totales × 100 |

Note sur *Carbon per Unit of Cloud Spend* : la page écrit la formule « CO2e/unit of currency = Effective Cost / CO2e ». Le calcul écrit donne l'inverse de l'intitulé (des euros par kgCO2e). Retenir le sens de l'intitulé et de la description, « CO2e per unit of cloud spend », soit CO2e ÷ coût effectif.

Calculs pas à pas :
1. **Carbon Waste / Efficiency** : ressource à 500 kgCO2e/mois, version rightsizée à 350 → waste = **150 kgCO2e**, efficiency = 350 ÷ 500 = **0,70**.
2. **Par unité de SKU** : 1 200 kgCO2e pour 40 000 vCPU-heures → **0,03 kgCO2e par vCPU-heure**.
3. **Par unité de dépense** : 1 200 kgCO2e pour 30 000 € de coût effectif → 1 200 ÷ 30 000 = **0,04 kgCO2e par €** (au sens de l'intitulé).
4. **Précision de prévision** : prévu 1 000 kgCO2e, réel 1 100 → (1 000 − 1 100) ÷ 1 000 = **−10 %** (dépassement).
5. **Conformité de tags** : 900 kgCO2e sur des ressources taguées conformes sur 1 200 → **75 %** du carbone allouable proprement.

Autre KPI de la page Usage Optimization : **PUE** = énergie totale du site ÷ énergie IT (ex. 1 200 kW ÷ 1 000 kW = **1,2** ; plus proche de 1,0 = plus efficace), utile pour les data centers en propre.

## Carbon-aware computing
### Pourquoi
L'intensité carbone du réseau (gCO2e/kWh) dépend du **mix de production** : elle change **d'une région à l'autre** et **d'une heure à l'autre** (solaire en journée, vent, pointes de consommation).

### Les trois techniques

| Technique | Principe | Conditions |
|---|---|---|
| **Time shifting** (déplacement temporel) | Lancer un job flexible quand l'électricité est la moins carbonée | Workload **flexible** avec deadline (batch, entraînement, rapports) |
| **Region shifting** (déplacement géographique) | Exécuter dans une région au mix plus bas carbone | **Souveraineté** des données, **latence**, **egress**, coût de la région |
| **Demand shaping** | Garder le workload où il est mais **adapter la quantité de travail** à l'intensité (résolution, fréquence, fonctions optionnelles), voire annuler un travail non essentiel | Accord du produit sur la qualité de service dégradée |

Le *demand shifting* déplace la demande dans le temps ou l'espace ; le *demand shaping* change la **forme** de la demande (Microsoft Learn, module *Sustainable software engineering*).

### Calcul pas à pas : time shifting
Job d'entraînement de **100 kWh**, fenêtre de 24 h, pas de contrainte de résidence.
1. Lancé à 18 h (intensité prévue 450 gCO2e/kWh) : 100 × 450 = **45 kgCO2e**.
2. Lancé à 3 h (250 gCO2e/kWh) : 100 × 250 = **25 kgCO2e**.
3. Réduction : 20 kgCO2e (**−44 %**), coût identique si le prix ne dépend pas de l'heure (≈ dans le tableau des leviers).

### Calcul pas à pas : region shifting
Serveur moyen à 0,2 kW pendant 730 h = **146 kWh/mois**.

| Région (intensités fictives) | Calcul | Émissions / mois |
|---|---|---|
| Réseau fortement carboné (400 g/kWh) | 146 × 0,400 | **58,4 kgCO2e** |
| Réseau bas carbone (50 g/kWh) | 146 × 0,050 | **7,3 kgCO2e** |
Avant de déplacer : souveraineté, latence vers les utilisateurs, **egress** vers les données, prix de la région (parfois plus cher), et méthode (LBM pour la décision physique).

### Données et outils
- Fournisseurs de données d'intensité : **Electricity Maps**, **WattTime**.
- **Carbon Aware SDK** (Green Software Foundation, licence MIT) : **WebApi** (centralisé, auditable, en conteneur) ou **CLI** (pipelines DevOps), fonctionnalités identiques ; normalise les données des fournisseurs en **gCO2/kWh**.
- Intégration : un ordonnanceur (cron, Kubernetes, orchestrateur de jobs) interroge la prévision et choisit le créneau dans la deadline.

## SCI : un taux par unité fonctionnelle
### La formule
**SCI = ((E × I) + M) par R** — forme courte : SCI = (O + M) par R, avec O = E × I.

| Terme | Définition | Unité |
|---|---|---|
| **E** | Énergie consommée par les composants du périmètre logiciel (CPU/GPU, stockage, mémoire, réseau) sur une période | kWh |
| **I** | Intensité carbone de l'électricité (location-based, idéalement plus fine que la moyenne annuelle) | gCO2e/kWh |
| **M** | Émissions **embodied** du matériel, part allouée au logiciel | gCO2e |
| **R** | **Unité fonctionnelle** : ce qui décrit comment l'application passe à l'échelle (appel d'API, utilisateur, job, lecture/écriture, entraînement de modèle) | — |

- **Taux**, pas total : *« a score rather than a total; lower numbers are better »*.
- Périmètre : *« all supporting infrastructure and systems »* (compute, stockage, réseau, monitoring, sauvegarde, terminaux le cas échéant).
- **Les compensations ne réduisent pas le SCI** (*« Neutralization or avoidance offsets do not reduce an SCI score »* ; ni les certificats d'énergie renouvelable, ni les crédits carbone) : seules l'efficacité énergétique, l'efficacité matérielle et la conscience carbone le font baisser.
- Standardisé : **ISO/IEC 21031:2024** (*Software Carbon Intensity (SCI) specification*).

### Calcul pas à pas
API : E = 500 kWh/mois, I = 300 gCO2e/kWh, M = 50 kgCO2e/mois (part amortie), R = 10 millions d'appels/mois.
1. Opérationnel : 500 × 300 = 150 000 g = 150 kgCO2e.
2. Total : 150 + 50 = 200 kgCO2e = 200 000 g.
3. SCI = 200 000 ÷ 10 000 000 = **0,02 gCO2e par appel**.
4. Optimisation du code (E −30 %) : 350 × 300 = 105 kg ; + 50 = 155 kg → **0,0155 g/appel** (−22,5 %).
5. Trafic doublé à efficacité égale : émissions totales × 2, **SCI inchangé** (taux).
6. Achat de crédits carbone : SCI **inchangé**.

### Green Software Foundation : trois leviers

| Levier | Idée |
|---|---|
| **Energy efficiency** | Consommer le moins d'énergie possible pour le même travail |
| **Hardware efficiency** | Utiliser le moins de matériel possible (moins d'embodied) : mieux remplir, prolonger la durée de vie |
| **Carbon awareness** | Consommer quand et où l'électricité est la plus propre (shifting, shaping) |

### AWS Well-Architected, pilier Sustainability
- **Responsabilité partagée** : le fournisseur gère la durabilité *du* cloud, le client la durabilité *dans* le cloud.
- Principes : *Understand your impact* (impact par unité de travail, KPIs) ; *Establish sustainability goals* (ex. ressources par transaction) ; **Maximize utilization** (*« Two hosts running at 30% utilization are less efficient than one host running at 60% due to baseline power consumption per host »*) ; *Anticipate and adopt new, more efficient hardware and software offerings* ; *Use managed services* ; *Reduce the downstream impact of your cloud workloads*.
- Ce livre blanc est marqué « historique » : les pratiques vivent désormais dans le Well-Architected Framework principal.

## Tableaux de comparaison / de décision

| Levier | Effet coût | Effet carbone | Remarque |
|---|---|---|---|
| Supprimer l'inactif / les orphelins | Baisse forte | Baisse forte | Gain double, sans arbitrage : **premier levier** |
| Rightsizing, scheduling, autoscaling | Baisse | Baisse | L'efficacité d'usage est le levier principal |
| Génération récente / ARM | Baisse | Baisse | Meilleure performance par watt (Graviton : jusqu'à 60 % d'énergie en moins, chiffre fournisseur) |
| Managé / serverless (mutualisé) | Variable | Baisse | Utilisation plus haute du matériel partagé |
| Tiering, rétention, compression, colonnes | Baisse | Baisse | Moins de disques et de calcul |
| Time shifting | ≈ | Baisse | Workload flexible |
| Region shifting vers un réseau bas carbone | Variable (parfois hausse) | Baisse forte | Souveraineté, latence, egress |
| Engagement (réservation) | Baisse | 0, voire hausse | Peut **décourager la réduction de taille** |
| Multi-région actif pour la résilience | Hausse | Hausse | Arbitrage qualité / coût / carbone |
| Compensation carbone (offsets) | Hausse | 0 en opérationnel | Compense, ne **réduit** pas ; SCI inchangé |

**Arbitrages cités par le Framework** : une remise sur des ressources réservées peut décourager leur réduction ; des politiques de disponibilité (ex. serveurs limités à **30 %** de CPU max) vont contre l'efficacité ; une co-location à faible latence peut être moins efficace énergétiquement ; une région moins chère peut être plus carbonée, ou l'inverse.

| Question | Réponse |
|---|---|
| Premier geste pour baisser coût **et** carbone ? | Supprimer l'inactif, puis rightsizer |
| Comparer deux régions pour décider où exécuter ? | Intensité **location-based** (et horaire si possible) |
| Reporting d'entreprise ? | Méthode alignée GHG Protocol, souvent les deux (LBM et MBM) |
| Mesurer le progrès d'une application qui grandit ? | **SCI** par unité fonctionnelle, pas le total |
| Données carbone imparfaites ? | Les utiliser : directionnellement justes, hypothèses documentées |

## Pièges d'examen
- « Acheter des crédits carbone » présenté comme une optimisation : on **réduit** d'abord ; les offsets ne baissent pas le SCI.
- Confondre les scopes : l'électricité est le **scope 2** ; pour le client cloud, tout ce qui vient du fournisseur est du **scope 3**.
- Comparer un chiffre market-based d'un fournisseur à un chiffre location-based d'un autre.
- Déplacer un workload vers une région bas carbone sans vérifier **souveraineté, latence et egress**.
- Croire que la région la moins chère est la moins carbonée (ou l'inverse).
- Oublier qu'un **engagement** peut freiner la réduction de taille : arbitrage cité par le Framework.
- Lire une hausse des émissions totales comme une régression alors que le **SCI par unité** baisse avec la croissance.
- Ignorer l'**embodied** : du matériel ajouté mais sous-utilisé émet déjà.
- Attendre des données carbone parfaites pour agir.
- Citer le CCFT ou l'Emissions Impact Dashboard comme outils actuels : remplacés par la Sustainability console (AWS) et Carbon optimization (Azure).

## Questions flash
1. Définition de la capability Sustainability ?
<details><summary>Réponse</summary>

*« Incorporating sustainability criteria and metrics into FinOps activities »*, en équilibrant l'efficacité environnementale avec la valeur financière.
</details>

2. Dans quel scope du client tombent les émissions de son fournisseur cloud ?
<details><summary>Réponse</summary>

Le **scope 3** du client (biens et services achetés) ; les scopes 1 et 2 du fournisseur deviennent le scope 3 du client.
</details>

3. Carbon Waste et Carbon Efficiency pour 500 → 350 kgCO2e ?
<details><summary>Réponse</summary>

Waste = **150 kgCO2e** ; efficiency = 350 ÷ 500 = **0,70**.
</details>

4. Formule du SCI et effet des compensations ?
<details><summary>Réponse</summary>

**((E × I) + M) par R** ; les compensations (offsets, certificats) **ne réduisent pas** le SCI.
</details>

5. E = 500 kWh, I = 300 g/kWh, M = 50 kg, R = 10 M appels : SCI ?
<details><summary>Réponse</summary>

(150 + 50) kg = 200 000 g ÷ 10 000 000 = **0,02 gCO2e par appel**.
</details>

6. Différence entre time shifting et demand shaping ?
<details><summary>Réponse</summary>

**Time shifting** déplace le travail vers une heure moins carbonée ; **demand shaping** garde le moment et le lieu mais **réduit ou adapte la quantité de travail** selon l'intensité carbone.
</details>

7. Quel outil AWS remplace le Customer Carbon Footprint Tool, et depuis quand ?
<details><summary>Réponse</summary>

L'**AWS Sustainability console**, lancée le 31 mars 2026 ; le CCFT est déprécié depuis le **30 juin 2026**.
</details>

8. Cadence et rétention des données Azure Carbon optimization ?
<details><summary>Réponse</summary>

Mises à jour **mensuelles**, mois précédent disponible **au jour 19**, **12 mois** de rétention (exporter pour garder plus).
</details>

9. Les trois leviers de la Green Software Foundation ?
<details><summary>Réponse</summary>

**Energy efficiency, hardware efficiency, carbon awareness**.
</details>

10. Pourquoi un engagement peut-il aller contre la durabilité ?
<details><summary>Réponse</summary>

Une remise sur une capacité réservée peut **décourager sa réduction de taille ou sa suppression** : arbitrage cité par le Framework.
</details>

## Sources
- https://www.finops.org/framework/capabilities/sustainability/ — définition, KPIs et formules, maturité, responsabilités Engineering, arbitrages, entrées
- https://www.finops.org/framework/capabilities/usage-optimization/ — KPI PUE, arbitrage coût / qualité / performance / impact environnemental
- https://www.finops.org/wg/sustainability/ — groupe de travail Sustainability de la FinOps Foundation
- https://sci.greensoftware.foundation/ — SCI, unité fonctionnelle, périmètre, offsets exclus, score
- https://sci-guide.greensoftware.foundation/ — E, I, M, R
- https://www.iso.org/standard/86612.html — ISO/IEC 21031:2024
- https://github.com/Green-Software-Foundation/carbon-aware-sdk — Carbon Aware SDK (WebApi, CLI)
- https://learn.microsoft.com/en-us/training/modules/sustainable-software-engineering-overview/9-demand-shaping — demand shifting vs demand shaping
- https://learn.microsoft.com/en-us/azure/carbon-optimization/overview — Carbon optimization, rôles, cadence, rétention, retrait de l'Emissions Impact Dashboard
- https://aws.amazon.com/about-aws/whats-new/2026/03/aws-launches-sustainability-console — Sustainability console (scopes 1 à 3, MBM et LBM, API, CSV)
- https://docs.aws.amazon.com/ccft/latest/releasenotes/what-is-ccftrn.html — dépréciation du CCFT au 30 juin 2026
- https://docs.cloud.google.com/carbon-footprint/docs/methodology — scopes, LBM et MBM, granularité, amortissement de l'embodied
- https://docs.aws.amazon.com/wellarchitected/latest/sustainability-pillar/design-principles-for-sustainability-in-the-cloud.html — principes de conception, exemple 30 % vs 60 %
- Fiche parente [02 — Optimiser l'usage](../02-optimisation-usage.md) §13, questions Q9 à Q11
