# Sustainability — FinOps Certified Practitioner
> Fiche détaillée du sujet « Sustainability » de la mind map de [05 — Optimize Usage & Cost](../05-optimize-usage-cost.md). Domaine officiel : **Optimize Usage & Cost** (capability **Sustainability**).

## L'essentiel en 5 lignes
- **Sustainability** : intégrer des **critères et métriques de durabilité** au FinOps pour que l'efficacité environnementale soit **pesée avec la valeur financière** et alignée sur les objectifs de l'organisation ; périmètre : **cloud, data centers, SaaS, IA, postes de travail** (ancien nom **Cloud Sustainability**, renommée en 2026).
- Émissions **Scope 1** (directes), **Scope 2** (énergie achetée, méthode **location-based** ou **market-based**), **Scope 3** (chaîne de valeur) selon le **GHG Protocol** ; **embodied carbon** = tout le cycle de vie (matériaux, fabrication, énergie, fin de vie).
- **L'efficacité d'usage est le levier principal** pour réduire **à la fois** le coût et les émissions (rightsizing, licences inutilisées, renouvellement matériel au bon moment).
- Arbitrages à rendre visibles : une **remise d'engagement peut décourager la réduction de taille**, la disponibilité ou la latence peuvent imposer un site moins efficace, la région la moins chère peut être plus carbonée (ou l'inverse).
- KPIs : **Carbon Waste** = carbone actuel − carbone optimisé ; **Carbon Efficiency** = carbone optimisé ÷ carbone actuel ; carbone par unité de SKU ; carbone par unité de dépense ; précision des prévisions carbone ; % de carbone conforme au tagging ; termes : **CO2e**, **carbon intensity** (par unité d'énergie), **PUE** (1,0 = idéal), **grid emission factor**.

## Définition et activités
### Ce que dit le framework
- La capability ajoute des **critères et métriques de durabilité** au travail FinOps.
- L'efficacité environnementale est **équilibrée avec la valeur financière**, pas opposée à elle.
- Périmètre : cloud, data centers, **SaaS**, **IA**, **end-user computing** (postes de travail).
- Le renommage de 2026 (*Cloud Sustainability* → *Sustainability*) reflète l'extension au-delà du cloud public.
- Données imparfaites : utiliser des **estimations directionnellement justes** quand les données précises manquent, et **documenter hypothèses, méthodes d'estimation et limites** de qualité.

### Les 6 activités officielles
| Groupe | Activité | Contenu |
|---|---|---|
| **Understanding Sustainability Impact** | **Assess technology carbon footprint across all technology categories** | Mesurer l'impact de toutes les catégories ; construire une **baseline même incomplète**, avec des estimations |
| | **Align sustainability strategy with optimization goals** | L'usage efficace est le **levier principal** pour le coût **et** les émissions |
| | **Identify and prioritize sustainability improvement opportunities** | Montrer où objectifs environnementaux et financiers **convergent ou s'opposent** ; donner les données à Engineering et Product |
| **Governing and Reporting Sustainability** | **Integrate sustainability data into FinOps reporting** | Émissions dans l'**allocation**, la **prévision** et les **unit economics**, à côté de la dépense |
| | **Engage intersecting disciplines when they exist** | Coordination avec la durabilité d'entreprise, Procurement, Finance (obligations, réglementations) |
| | **Support compliance and transparency** | Documenter hypothèses, méthodes, limites → crédibilité, **moindre risque réglementaire** |

## Scope 1 2 3
### Les trois scopes du GHG Protocol (terminologie)
| Scope | Définition | Exemples dans la technologie |
|---|---|---|
| **Scope 1** | Émissions **directes** (combustion de carburant, fluides frigorigènes) | Groupes électrogènes diesel et climatisation d'un data center **possédé** |
| **Scope 2** | Émissions **indirectes de l'énergie achetée**, en général l'électricité | Électricité consommée par son propre data center |
| **Scope 3** | **Toutes les autres** émissions indirectes de la chaîne de valeur (« supply chain emissions ») | Cloud public et SaaS (émissions du fournisseur), fabrication des serveurs et des postes, fin de vie |

- Un même kWh n'est pas dans le même scope selon **qui** le consomme : l'électricité d'un data center possédé est en Scope 2 pour l'entreprise ; celle du data center d'un fournisseur cloud est en Scope 2 pour le fournisseur et en **Scope 3** pour le client.
- Rôle du FinOps Practitioner : travailler avec les fournisseurs pour obtenir des données d'émissions **plus fines, de meilleure qualité, auditables**, et les rendre **utilisables** (format, granularité).

### Location-based vs market-based
| Méthode (GHG Protocol, Scope 2) | Principe | Conséquence |
|---|---|---|
| **Location-based** | Facteur d'émission **moyen du réseau** de la zone et de la période de consommation | Reflète le mix réel du réseau local |
| **Market-based** | Émissions de l'électricité que l'entreprise a **choisi d'acheter** (contrats, certificats, achats d'énergie renouvelable) | Peut être bien plus bas si le fournisseur achète de l'électricité renouvelable |

- Le framework note que les chiffres carbone du cloud peuvent être attribués par lieu ou région selon que le fournisseur publie des émissions **location-based ou market-based** : on ne compare pas deux fournisseurs sans vérifier la méthode.
- Le GHG Protocol demande en général de publier les **deux** méthodes quand des instruments contractuels existent ; une révision de la guidance Scope 2 est en consultation depuis octobre 2025 **(à vérifier : état de la révision)**.
- À **Run**, les praticiens **réconcilient** méthodes et facteurs d'émission différents dans un **« carbon ledger »** cohérent.

## Embodied carbon
- **Embodied carbon** (carbone intrinsèque) : émissions de **tout le cycle de vie** de la technologie : **matériaux, fabrication, consommation d'énergie, élimination** des serveurs et équipements réseau on-prem, **cycles de renouvellement des postes**, émissions amont des éditeurs SaaS. (Le terme n'est pas défini dans la page de terminologie ; la définition vient de la page de la capability.)
- Opposé au carbone **opérationnel** (énergie consommée pendant l'exploitation).
- Conséquence : renouveler le matériel **trop tôt** ajoute du carbone de fabrication ; **trop tard**, on garde des équipements moins efficaces. Le framework cite le **renouvellement matériel au bon moment** (*timely hardware refresh*) comme levier.

### Les autres impacts à suivre
- **IA** : l'entraînement et l'inférence sur GPU sont **bien plus énergivores** que le compute général ; leur intensité carbone dépend du **mix énergétique régional** → traiter l'IA comme une **catégorie distincte** dans la comptabilité carbone.
- **Eau et déchets** : impacts mesurables au-delà du carbone, à intégrer quand les données existent (**WUE** = eau totale du data center ÷ énergie IT en kWh, publiée par région chez certains fournisseurs, voir [02](02-usage-optimization.md)).

### Leviers de contrôle selon le domaine technologique
| Domaine | Vitesse du levier |
|---|---|
| Cloud | Changements **rapides** (taille, région, horaires) |
| Data center, colocation | Cycles de **renouvellement planifiés** |
| SaaS | Dépend des **engagements et de la transparence** de l'éditeur |

## Usage efficiency lever
- **L'efficacité d'usage** est le levier principal : les gains environnementaux durables viennent **du même travail qui supprime le gaspillage**.
- Exemples officiels : **rightsizing**, suppression des **licences inutilisées**, **renouvellement matériel au bon moment**.
- Le framework rappelle qu'à **Crawl**, l'optimisation se limite à l'**élasticité** et à l'**extinction** des ressources inutilisées.
- Question type : « réduire à la fois le gaspillage et les émissions » → **usage efficiency**.

### Terminologie officielle
| Terme | Définition | Unité / repère |
|---|---|---|
| **CO2e** | Émissions de gaz à effet de serre exprimées en **équivalent CO2** selon leur potentiel de réchauffement | kgCO2e, tCO2e |
| **Carbon Intensity** | Carbone émis **par unité d'énergie** consommée | gCO2/kWh ; plus bas = électricité plus verte |
| **Grid emission factor** | CO2e moyen émis **par MWh** d'électricité produite sur un réseau | tCO2e/MWh ; plus bas = mieux |
| **PUE** (*Power Usage Effectiveness*) | Énergie totale du site ÷ énergie des équipements IT | **1,0 = idéal** ; plus bas = mieux |
| **Carbon efficiency** | **Valeur économique** produite **par unité de carbone** émise | €/kgCO2e |

### Exemple chiffré : de l'énergie au carbone
Flotte de serveurs : **10 000 kWh/mois** d'énergie IT.
1. Énergie totale du site avec un **PUE de 1,2** : 10 000 × 1,2 = **12 000 kWh**.
2. Région A, intensité carbone **400 gCO2e/kWh** (0,4 kg) : 12 000 × 0,4 = **4 800 kgCO2e/mois** (4,8 t).
3. Région B, **50 gCO2e/kWh** : 12 000 × 0,05 = **600 kgCO2e/mois** → −87,5 %.
4. Même région A après rightsizing (−30 % d'énergie IT) : 7 000 × 1,2 × 0,4 = **3 360 kgCO2e** → −1 440 kg, **et** une baisse de coût du même ordre.
5. Le déplacement vers B n'est permis que si **conformité, souveraineté et performance** le permettent (geographic shifting de Usage Optimization).
Valeurs d'intensité fictives, choisies pour l'exemple.

## Commitment vs carbon
### Les arbitrages officiels
| Arbitrage | Sens |
|---|---|
| Usage optimization (rightsizing, licences, renouvellement) | En général **baisse** coût **et** carbone |
| **Rate optimization** (réservations) | Peut **décourager la réduction de taille** : la ressource « déjà payée » reste surdimensionnée |
| Disponibilité, latence | Peuvent imposer des sites **moins efficaces** énergétiquement, ou des serveurs peu chargés |
| Prix des régions | La région la **moins chère** peut être **plus carbonée**, ou l'inverse |

- Rate Optimization le dit aussi : aligner les décisions de taux sur les objectifs de durabilité, pour ne pas payer de réservations pour de la **capacité inutile** ([03](03-rate-optimization.md)).
- Réponse attendue : rendre l'arbitrage **visible**, l'arbitrer selon des **règles claires** de résolution coût vs durabilité (mesure de succès officielle), et **n'engager que le nécessaire** à l'avenir.

### Exemple chiffré
Une équipe garde une VM de 8 vCPU couverte par une **réservation de 3 ans** (reste 20 mois), alors que 4 vCPU suffisent.
| | Garder 8 vCPU | Passer à 4 vCPU |
|---|---|---|
| Carbone estimé | 40 kgCO2e/mois | 20 kgCO2e/mois |
| **Carbon Waste** | 40 − 20 = **20 kgCO2e/mois** | 0 |
| **Carbon Efficiency** | 20 ÷ 40 = **0,5** | 1,0 |
| Coût si la réservation n'a **pas** d'instance size flexibility | Réservation seule | Réservation (payée quand même) + 4 vCPU on-demand (ex. 146 €/mois) |
| Coût avec **instance size flexibility** | Réservation seule | Réservation qui couvre la petite VM et **libère** l'autre moitié pour une autre VM de la famille |

- Sans flexibilité, réduire la taille **augmente** le coût à court terme : c'est le conflit coût vs carbone que le framework demande de rendre visible.
- Avec flexibilité (ou échange), réduire la taille baisse le carbone **sans** surcoût, à condition de réutiliser la capacité libérée.
- Sur 20 mois : 20 × 20 = **400 kgCO2e** de carbon waste évitable.

### Shift left
- Peser les arbitrages carbone et efficacité **à la conception**, avec le coût, la valeur, la **souveraineté** et la **résilience** (même liste que le trade-off model de [01](01-architecting-placement.md)).
- À **Run**, le placement des workloads utilise les **données de durabilité avant le déploiement**, et les résultats post-déploiement alimentent la **pattern library**.

## Maturité Crawl / Walk / Run
| Niveau | Critères officiels (paraphrase) |
|---|---|
| **Crawl** | Compréhension de base de la contribution de l'infrastructure aux émissions ; évaluation **après déploiement**, rapports périodiques ; données d'émissions **mal intégrées** ; optimisation = **élasticité et extinction** ; collaboration informelle ; reporting **manuel et ad hoc** |
| **Walk** | La plupart des personas connaissent leur impact ; données carbone **plus fines**, partagées avec Engineering et Product, pas encore intégrées aux coûts ; **ré-architecture** pour le coût et le carbone ; arbitrages évalués **avant** migration ou build ; collaboration structurée ; métriques carbone qui **commencent** à apparaître en allocation et chargeback |
| **Run** | Toute l'organisation comprend l'impact ; durabilité **standard** dans toute migration, build, optimisation ; reporting **normalisé entre fournisseurs**, granulaire, intégré aux coûts, allouable ; **carbon ledger** cohérent ; placement avec données carbone **avant déploiement** ; retour d'expérience dans la pattern library ; collaboration formalisée, visibilité exécutive ; carbone **pleinement** dans allocation, chargeback, **unit economics** ; contribution aux standards du secteur |

## Personas
| Persona | Rôle |
|---|---|
| **FinOps Practitioner** | Aligne le FinOps sur les objectifs de durabilité ; exige des fournisseurs de meilleures données **Scope 1 à 3** ; **associe** recommandations durabilité et recommandations usage / rate ; rend les émissions visibles à côté du coût ; méthode d'**allocation carbone** cohérente ; suit les KPIs |
| **Product** | Intègre les objectifs au planning ; ajoute des métriques carbone à la santé produit ; pèse les arbitrages face au coût et à la performance ; soulève le carbone dès la conception |
| **Finance** | Arbitre options plus vertes vs moins chères ; **divulgations** exactes ; chiffre le coût du carbone (pénalités, compensations) ; suit les réglementations ; carbone dans budgets et prévisions |
| **Procurement** | Critères de durabilité dans la **sélection et le renouvellement** des fournisseurs ; exigences de données ; suivi des engagements des fournisseurs |
| **Engineering** | Comprend les priorités ; évite le gaspillage ; considère le carbone dans le choix des services et des designs ; signale les arbitrages ; choisit services et emplacements approuvés |
| **Leadership** | Fixe stratégie et priorités ; **cibles mesurables** ; intègre la durabilité à la culture et aux budgets ; prépare l'organisation aux réglementations |
| **Allied (Sustainability)** | Expertise réglementaire et de reporting ; coordonne les métriques avec FinOps ; critères fournisseurs cohérents ; représente l'organisation à l'extérieur |

- **Qui fixe les objectifs carbone ?** **Leadership** ; FinOps fournit KPIs et allocation carbone ; Engineering met en œuvre.

## KPIs
| KPI | Formule | Exemple |
|---|---|---|
| **% CSP Cloud Carbon that is Tagging Policy Compliant** | (Émissions des ressources conformes au tagging ÷ émissions cloud totales) × 100 | 7,2 t ÷ 9 t = **80 %** |
| **Carbon Waste** | Carbone de l'allocation actuelle − carbone de l'allocation optimisée pour le besoin réel | 800 − 500 = **300 kgCO2e** |
| **Carbon Efficiency** (KPI de la page) | Carbone optimisé ÷ carbone actuel | 500 ÷ 800 = **0,625** |
| **Carbon per Unit of Cloud Service SKU** | Émissions totales (kgCO2e) ÷ usage total du SKU | 1 200 kg ÷ 40 000 vCPU-h = **0,03 kgCO2e/vCPU-h** |
| **Carbon per Unit of Cloud Spend** | CO2e par unité monétaire | 9 000 kg ÷ 300 000 € = **0,03 kgCO2e/€** |
| **Forecast Accuracy Rate for Carbon Emissions** | (Émissions prévues − émissions réelles) ÷ émissions prévues | (10 t − 9 t) ÷ 10 t = **10 %** d'écart |

- **Deux sens de « carbon efficiency »** : le KPI de la page = ratio d'optimisation (carbone optimisé ÷ actuel) ; la **terminologie** = **valeur économique par unité de carbone**. Lire la question pour savoir lequel est visé.
- **Carbon per unit of spend** : la page écrit la formule « Effective cost ÷ CO2e », ce qui semble **inversé** par rapport au libellé ; l'exemple ci-dessus suit le libellé **(à vérifier)**.
- **Carbon intensity ≠ carbone par euro** : l'intensité est **par unité d'énergie**.
- Sources de données candidates : facturation CSP, consoles, fichiers **FOCUS**, tableaux de bord carbone des fournisseurs, outils d'optimisation avec conversion ressource → carbone. FOCUS v1.5 ne contient **pas de colonne carbone** dans sa liste de colonnes (constat sur la table des matières de la spécification).

### Mesures de succès officielles (résumé)
- Données de durabilité disponibles pour **tous** les fournisseurs, normalisées, assez fines pour la conformité.
- Rapports carbone **à côté** des coûts.
- Équipes dotées de **budgets carbone** et d'un suivi quasi temps réel.
- Impact documenté dans les décisions de migration, build, optimisation.
- **Règles claires** pour résoudre les conflits durabilité vs coût.
- Émissions allouables aux équipes, produits, workloads (l'allocation carbone est **plus nuancée** que l'allocation de coût).
- Carbone inclus dans la **prévision**, tendances visibles par les dirigeants.

## Entrées et sorties officielles
| Entrées | Sorties |
|---|---|
| Données d'émissions des fournisseurs (via **Data Ingestion**) ; recommandations fournisseurs, outils tiers, benchmarks ; coordination avec la durabilité d'entreprise (**Intersecting Disciplines**) ; stratégie, exigences réglementaires et cibles de Leadership et Finance | Carbone dans les rapports de coûts (**Reporting & Analytics**) ; efficacité carbone dans les métriques unitaires (**Unit Economics**, [05](../04-quantify-business-value/05-unit-economics.md)) ; attribution carbone et showback / chargeback (**Allocation**) ; carbone dans les prévisions (**Forecasting**) ; formation ; recommandations pour Engineering et Product ; stratégie de durabilité vivante |

## Tableaux de comparaison / de décision
| Situation dans la question | Réponse attendue |
|---|---|
| Réduire à la fois gaspillage et émissions | **Usage efficiency** (rightsizing, extinction, licences) |
| Ressource surdimensionnée gardée car réservée | Arbitrage **commitment vs carbon** à rendre visible ; n'engager que le nécessaire |
| Émissions du fournisseur cloud pour le client | **Scope 3** |
| Électricité de son propre data center | **Scope 2** |
| Groupe électrogène diesel du site | **Scope 1** |
| Fabrication et fin de vie des serveurs | **Embodied carbon** |
| Comparer deux fournisseurs publiant des méthodes différentes | Vérifier **location-based vs market-based**, réconcilier (carbon ledger) |
| Données carbone incomplètes | Estimations **directionnellement justes**, hypothèses **documentées** |
| Durabilité évaluée seulement après déploiement | **Crawl** |
| Placement décidé avec données carbone avant déploiement | **Run** |

| Terme | Mesure | Plus bas = mieux ? |
|---|---|---|
| Carbon intensity | gCO2e par kWh | Oui |
| Grid emission factor | CO2e par MWh du réseau | Oui |
| PUE | Énergie site ÷ énergie IT | Oui (1,0 minimum) |
| Carbon efficiency (terminologie) | Valeur par unité de carbone | Non, plus haut = mieux |
| Carbon waste | kgCO2e évitable | Oui |

## Pièges d'examen
- « Cloud Sustainability » : **ancien nom** ; la capability couvre aussi data center, SaaS, IA et postes de travail.
- Croire que remises et durabilité vont toujours dans le même sens : un **engagement peut freiner la réduction de taille**.
- Confondre **carbon intensity** (par unité d'énergie) et **carbone par unité de dépense** (autre KPI).
- Croire qu'un PUE plus élevé est meilleur : **1,0 = idéal**.
- Attendre des données parfaites avant d'agir : le framework demande des estimations **directionnellement justes** et documentées.
- Classer les émissions du fournisseur cloud en Scope 2 **pour le client** : c'est du **Scope 3** pour lui.
- Comparer deux fournisseurs sans vérifier **location-based vs market-based**.
- Oublier l'**embodied carbon** : un renouvellement matériel trop fréquent n'est pas neutre.
- Croire que la région la moins chère est toujours la plus verte (ou l'inverse).
- Penser que FinOps fixe les objectifs carbone : c'est **Leadership** ; FinOps mesure et alloue.

## Questions flash
1. Quel levier réduit à la fois le coût et les émissions selon le framework ?
<details><summary>Réponse</summary>

**L'efficacité d'usage** (rightsizing, suppression des licences inutilisées, renouvellement matériel au bon moment).
</details>

2. Définissez les Scopes 1, 2 et 3.
<details><summary>Réponse</summary>

**1** : émissions directes (carburant, frigorigènes) ; **2** : indirectes de l'énergie achetée (électricité) ; **3** : toutes les autres indirectes de la chaîne de valeur.
</details>

3. Qu'est-ce que l'embodied carbon ?
<details><summary>Réponse</summary>

Les émissions de **tout le cycle de vie** : matériaux, fabrication, énergie, élimination (serveurs, réseau, postes, amont des éditeurs SaaS).
</details>

4. Carbone actuel 800 kgCO2e, optimisé 600 : carbon waste et carbon efficiency (KPI de la page) ?
<details><summary>Réponse</summary>

Waste = **200 kgCO2e** ; efficiency = 600 ÷ 800 = **0,75**.
</details>

5. Définition de la carbon intensity ?
<details><summary>Réponse</summary>

Le carbone émis **par unité d'énergie** consommée (ex. gCO2/kWh).
</details>

6. Énergie totale du site 1 300 kW, équipements IT 1 000 kW : PUE ?
<details><summary>Réponse</summary>

1 300 ÷ 1 000 = **1,3** (1,0 = idéal).
</details>

7. Quel conflit entre rate optimization et durabilité le framework cite-t-il ?
<details><summary>Réponse</summary>

Une remise d'engagement (réservation) peut **décourager la réduction de taille** d'une ressource surdimensionnée.
</details>

8. Différence entre location-based et market-based ?
<details><summary>Réponse</summary>

**Location-based** : facteur moyen du réseau local ; **market-based** : émissions de l'électricité **choisie et contractée** (achats d'énergie renouvelable, certificats).
</details>

9. Durabilité évaluée après déploiement, rapports manuels, optimisation par extinction : quel niveau ?
<details><summary>Réponse</summary>

**Crawl**.
</details>

10. Formule du Forecast Accuracy Rate for Carbon Emissions ?
<details><summary>Réponse</summary>

**(Émissions prévues − émissions réelles) ÷ émissions prévues**.
</details>

## Sources
- https://www.finops.org/framework/capabilities/sustainability/ — définition, Scope 1-3, location vs market-based, embodied carbon, IA, eau, arbitrages, shift left, leviers par domaine, 6 activités, maturité, personas, KPIs, mesures de succès, entrées et sorties, estimations directionnellement justes
- https://www.finops.org/assets/terminology/ — Scope 1/2/3, CO2e, Carbon Intensity, Carbon efficiency, Grid emission factor, PUE
- https://www.finops.org/framework/capabilities/usage-optimization/ — PUE, WUE par région
- https://www.finops.org/framework/capabilities/rate-optimization/ — alignement des décisions de taux sur la durabilité
- https://www.finops.org/insights/2026-finops-framework/ — renommage Cloud Sustainability → Sustainability
- https://ghgprotocol.org/sites/default/files/ghgp/standards/Scope%202%20Guidance_Final_0.pdf — méthodes location-based et market-based
- https://ghgprotocol.org/sites/default/files/2025-10/GHG-Protocol-Scope2-Public-Consultation.pdf — consultation sur la révision de la guidance Scope 2

Contenu paraphrasé du FinOps Framework (FinOps Foundation, licence CC BY 4.0). Intensités carbone et montants des exemples fictifs.
