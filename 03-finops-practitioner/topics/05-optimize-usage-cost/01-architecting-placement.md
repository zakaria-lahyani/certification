# Architecting & Workload Placement — FinOps Certified Practitioner
> Fiche détaillée du sujet « Architecting and Placement » de la mind map de [05 — Optimize Usage & Cost](../05-optimize-usage-cost.md). Domaine officiel : **Optimize Usage & Cost** (capability **Architecting & Workload Placement**).

## L'essentiel en 5 lignes
- **Architecting & Workload Placement** (conception et placement des workloads) : concevoir et moderniser des solutions **avec conscience du coût**, en équilibrant valeur business, performance, scalabilité et objectifs opérationnels, **et** décider **où** tournent les workloads entre catégories technologiques (public cloud, private cloud, data center, SaaS…).
- Ancien nom : **Architecting for Cloud** (créée en 2024) ; renommée en **2026** parce que le placement doit désormais comparer **plusieurs catégories technologiques**.
- Couvre la **nouvelle demande** et le **changement de l'existant** : modernisation, re-platforming, relocalisation, remplacement, consolidation, retrait.
- 4 notions de la mind map : **trade-off model** documenté (coût, valeur, souveraineté, résilience, durabilité), **transition states** (double run, déploiements progressifs, décommissionnement), **design variance** (construit vs modélisé, niveau Run), **shift left** (l'efficacité se décide à la conception et le modèle suit le workload jusqu'au build).
- **Engineering** modélise les arbitrages et exécute, **FinOps** apporte l'aide à la décision coût/usage/impact, **Leadership** **approuve les arbitrages** et le réinvestissement des économies ; KPIs : coût unitaire, bénéfices réalisés vs business case, durée et coût des transition states.

## Définition et périmètre
### Ce que dit le framework
- La capability aide les équipes à **concevoir et moderniser** des systèmes avec conscience du coût, pour maximiser la valeur business, en équilibrant performance, scalabilité et objectifs opérationnels.
- Elle couvre aussi le **placement** : évaluer et orienter l'endroit où les workloads tournent, entre catégories technologiques (public cloud, data center, private cloud, SaaS), avec de la **visibilité sur le coût, l'usage et l'impact**.
- Elle s'applique :
  - à la **nouvelle demande** (un nouveau produit, une nouvelle plateforme) ;
  - au **changement de l'existant** : **modernisation**, **re-platforming**, **relocalisation**, **remplacement**, **consolidation**, **retrait** (retirement).
- **Onboarding** (intégration) : l'exécution de la décision de placement choisie ; il doit fournir dès le départ la transparence sur le coût, l'usage et l'impact.
- Les **transition states** (états de transition, ex. exécution en parallèle) exigent un **pilotage de programme** serré.

### Place dans le domaine
| Capability | Question à laquelle elle répond | Lien avec Architecting |
|---|---|---|
| **Architecting & Workload Placement** | Le design et l'emplacement sont-ils les bons ? | — |
| Usage Optimization | La ressource est-elle bien choisie, dimensionnée, allumée seulement quand il faut ? | Agit **après** le build, sur l'existant ; Architecting agit **avant** et **pendant** le changement ([02](02-usage-optimization.md)) |
| Rate Optimization | Paie-t-on le bon taux ? | Un changement d'architecture ou de placement peut rendre un engagement inutile ([03](03-rate-optimization.md)) |
| Licensing & SaaS | Les licences suivent-elles le placement ? | Le BYOL et le choix IaaS / PaaS / SaaS se décident à l'architecture ([04](04-licensing-saas.md)) |
| Sustainability | Le placement est-il bas carbone ? | Région, data center, PUE entrent dans le trade-off model ([05](05-sustainability.md)) |

- Questions du domaine les plus liées (page domaine) : *les choix d'architecture, de catégorie technologique, de design, de licence et d'exploitation sont-ils pertinents ?* et *l'usage colle-t-il à la demande **dans le temps et dans l'espace** ?*

### Historique des noms
| Ancien nom | Nom actuel | Raison |
|---|---|---|
| Architecting for Cloud (2024) | **Architecting & Workload Placement** (2026) | Le placement doit considérer plusieurs catégories technologiques |
| Onboarding Workloads (domaine Manage, ancien framework) | Notion d'**onboarding** reprise dans la définition | La page actuelle décrit l'onboarding comme l'exécution du placement ; aucune fusion officielle annoncée **(à vérifier)** |

## Les 7 activités officielles
| # | Activité | Contenu |
|---|---|---|
| 1 | **Manage architecting and workload placement strategy** | Clarifier les responsabilités des personas, fixer la **cadence de revue** et les points de gouvernance, définir les **critères** pour la nouvelle demande et le changement |
| 2 | **Evaluate workloads for attention** | Repérer les candidats avec les signaux de **dépense, usage, valeur et adoption** ; confirmer les contraintes non fonctionnelles (sécurité, fiabilité, réglementation, performance, conformité, durabilité) ; valider la liste |
| 3 | **Understand cost-effective designs and usage patterns** | Étudier architectures et patterns d'usage, évaluer les **effets de second ordre** du changement, équilibrer échelle, vitesse, coût, compétences et exploitation |
| 4 | **Build the decision case** | Business case financier, comparaison des options d'architecture et de placement **entre catégories technologiques**, impact fonctionnel et de disponibilité, **mesures de succès** et validation |
| 5 | **Plan implementation and change** | Approche de changement, séquencement, dépendances, jalons, **critères d'acceptation**, contrôles ; planifier les **transition states** (parallel runs, phased rollouts, decommissioning) |
| 6 | **Coordinate execution** | Fondations et services partagés (pipelines de livraison, observabilité, sécurité, **landing zones**), transparence coût/usage avec des **baselines**, validation des résultats, pilotage de programme |
| 7 | **Establish an effective review cadence and continuously modernize** | Processus de revue et de décision répétable, comparer résultats et attentes, capitaliser les **leçons apprises** dans les standards et patterns, revoir les décisions quand le contexte change |

- Mnémotechnique de la séquence : **Stratégie → Candidats → Designs → Dossier → Plan → Exécution → Revue** (S-C-D-D-P-E-R).
- **Effets de second ordre** : un changement qui baisse un coût peut en augmenter un autre. Exemples : déplacer une base vers une autre région baisse le compute mais crée des **frais de transfert de données** (egress) ; passer en serverless supprime l'idle mais peut multiplier les appels facturés.

## Trade-off model
### Ce que c'est
- Un **modèle d'arbitrage documenté** qui guide le placement selon : **coût**, **valeur**, **souveraineté**, **résilience**, **durabilité** (liste du niveau Walk).
- Il est **réutilisé au moment du build** : la décision prise en conception n'est pas oubliée quand les équipes construisent.
- Entrées officielles qui l'alimentent (Inputs de la capability) :

| Famille d'entrées | Exemples |
|---|---|
| Business value and success measures | Métriques métier, résultats clients, hypothèses et critères de succès du dossier |
| Cost efficiency | Coûts d'infrastructure, de support, d'exploitation ; coûts de modernisation et de migration |
| Resiliency and risk | Objectifs de qualité de service, exigences sécurité et conformité, historique d'incidents |
| Velocity | Productivité des développeurs, fréquence de release, time-to-market |
| Innovation | Bénéfices attendus, **valeur d'option**, expérience des employés |
| Sustainability | Empreinte carbone, **PUE**, contraintes de cycle de vie et de fin de vie des actifs |
| Architecture and usage | Architectures de référence, patterns approuvés, cost drivers connus (dépendances, intégration, **mouvement de données**) |
| Governance and enablement | Standards de métadonnées d'allocation, landing zones, standards **IaC**, outils de détection des workloads |

### Exemple chiffré : comparer deux placements
Un workload analytique coûte aujourd'hui en data center. Trois options sont pondérées (poids fixés par Product et Leadership, notes de 1 à 5).

| Critère (poids) | A : rester en data center | B : public cloud, région X | C : public cloud, région Y bas carbone |
|---|---|---|---|
| Coût mensuel estimé | 60 000 € | 48 000 € | 51 000 € |
| Coût (30 %) | 2 | 5 | 4 |
| Valeur / time-to-market (25 %) | 2 | 4 | 4 |
| Souveraineté (15 %) | 5 | 4 | 4 |
| Résilience (15 %) | 3 | 4 | 4 |
| Durabilité (15 %) | 2 | 3 | 5 |
| **Score pondéré** | **2,6** | **4,15** | **4,15** |

Calcul de B : 0,30×5 + 0,25×4 + 0,15×4 + 0,15×4 + 0,15×3 = 1,50 + 1,00 + 0,60 + 0,60 + 0,45 = **4,15**.
Calcul de C : 0,30×4 + 0,25×4 + 0,15×4 + 0,15×4 + 0,15×5 = 1,20 + 1,00 + 0,60 + 0,60 + 0,75 = **4,15**.
À égalité, la décision devient un **arbitrage explicite** : 3 000 €/mois de plus (36 000 €/an) pour un placement bas carbone. C'est **Leadership** qui approuve cet arbitrage ; FinOps l'a rendu visible et chiffré. Les poids sont une illustration, pas une norme du framework.

## Transition states
### Définition
- **Transition states** = les états intermédiaires d'un changement : **exécution en parallèle** (double run, *parallel run*), **déploiements progressifs** (*phased rollouts*), **décommissionnement**.
- Ils créent des **impacts financiers et carbone imprévus** si on ne les planifie pas : on paie l'ancien **et** le nouveau.
- Ils se planifient à l'activité 5 (*Plan implementation and change*) et se pilotent à l'activité 6 (*Coordinate execution*).
- KPI officiel associé (catégorie *Change efficiency and time to market*) : **durée et coût des transition states** ; plus le délai entre décision et mise en production (*lead time*).

### Exemple chiffré : un double run qui dérape
Migration d'un data center vers le cloud. Coût actuel : **100 000 €/mois**. Coût cible cloud : **70 000 €/mois**. Coût de migration (une fois) : **300 000 €**. Simplification : pendant le double run, on paie les deux environnements en entier.

| | Business case | Réalité |
|---|---|---|
| Durée du double run | 3 mois | 6 mois |
| Surcoût mensuel du double run | 70 000 € (on paie 170 000 € au lieu de 100 000 €) | 70 000 € |
| Coût incrémental des transition states | 3 × 70 000 = **210 000 €** | 6 × 70 000 = **420 000 €** |
| Investissement total (migration + transition) | 300 000 + 210 000 = **510 000 €** | 300 000 + 420 000 = **720 000 €** |
| Économie mensuelle une fois le DC fermé | 100 000 − 70 000 = 30 000 € | 30 000 € |
| Retour sur investissement après la fin de la transition | 510 000 ÷ 30 000 = **17 mois** | 720 000 ÷ 30 000 = **24 mois** |

- Le dérapage de 3 mois coûte **210 000 €** et repousse le retour sur investissement de **7 mois**.
- Côté carbone : pendant 6 mois, deux environnements consomment de l'énergie ; le **décommissionnement** effectif (éteindre, recycler) fait partie du plan.
- Leviers : critères d'acceptation clairs pour couper l'ancien, décommissionnement planifié par vagues, reporting hebdomadaire du coût de transition.

## Design variance
- **Design variance** (écart de conception) : comparer ce qui a été **construit** avec ce qui a été **modélisé** ; l'écart **alimente la bibliothèque de patterns** (*pattern library*). C'est un critère du niveau **Run**.
- KPI officiel associé (catégorie *Continuous improvement*) : **pattern adoption and design variance**, taux de validations post-changement réalisées, réutilisation des patterns approuvés.
- Ce n'est pas une anomalie : une anomalie est un écart **imprévu** détecté dans les coûts (domaine Understand, [Anomaly Management](../03-understand-usage-cost/06-anomaly-management.md)) ; la design variance est une **revue planifiée** après changement.

### Exemple chiffré
| | Modélisé | Construit (après 3 mois) | Écart |
|---|---|---|---|
| Coût mensuel | 40 000 € | 46 000 € | +6 000 € (**+15 %**) |
| Transactions par mois | 2 000 000 | 2 000 000 | 0 |
| Coût par transaction | 0,020 € | 0,023 € | +15 % |

- Analyse : le modèle ignorait les frais de transfert entre zones (effet de second ordre) → mise à jour du pattern de référence (cache local, même zone) et des hypothèses du prochain business case.
- Le suivi se fait aussi via **Forecast variance for changed workloads** (écart de prévision des workloads modifiés, catégorie *Forecasting and financial controls*).

## Shift left et onboarding
- **Shift left** : l'efficacité des coûts se construit **tôt**, à la conception, plutôt que par des corrections après déploiement.
- Le trade-off model décidé en conception **suit le workload jusqu'au build** (Walk).
- À **Run**, l'automatisation fait respecter les choix : **infrastructure as code**, **policy as code**, templates.
- **Onboarding** : exécuter le placement avec un minimum de risque (Engineering), en posant dès le départ les **métadonnées d'allocation** (tags), les baselines et le reporting (FinOps). Voir [Allocation](../03-understand-usage-cost/03-allocation.md).
- Lien avec les autres capabilities : Shift left existe aussi en Usage Optimization (contrôles de consommation dès la conception), Rate Optimization (comparer prix et engagements **avant** l'achat), Licensing & SaaS (tester conditions et **sortie** avant signature), Sustainability (arbitrages carbone dès la conception).

## Maturité Crawl / Walk / Run
| Niveau | Critères officiels (paraphrase) |
|---|---|
| **Crawl** | Décisions **au cas par cas**, liées aux besoins immédiats de livraison, peu reliées aux métriques métier ; placement par **patterns par défaut et règles empiriques** ; revues **ad hoc** (nouvelle demande, incident, alerte coût) ; budgets, prévisions et approbations **informels** ; gouvernance manuelle ou peu scriptée |
| **Walk** | **Processus structuré** pour la nouvelle demande et le changement, de plus en plus relié aux métriques des business units ; **trade-off model documenté** (coût, valeur, souveraineté, résilience, durabilité) **réutilisé au build** ; personas requis présents à des **revues régulières** ; revue à cadence fixe ou sur signal ; planification et budget des workloads modifiés **obligatoires** mais pas encore standardisés ; automatisation de la conformité et reporting centralisé en croissance |
| **Run** | Approche **continue** et à l'échelle (architecture, placement, onboarding), **droits de décision clairs** et responsabilité partagée ; **design variance** réinjectée dans la pattern library ; **triage formel** (dépense, usage, valeur, adoption + faisabilité financière et technique) ; budgets, prévisions et mesures standardisés ; **IaC, policy as code, templates** très utilisés ; transparence complète du monitoring ; **évaluation post-changement systématique** ; décisions revues quand le contexte change |

Indices pour reconnaître le niveau dans une question :
- « on prend le pattern habituel », « revue quand la facture explose » → **Crawl**.
- « modèle d'arbitrage documenté », « revue trimestrielle avec Finance et Product » → **Walk**.
- « policy as code », « comparaison systématique construit vs modélisé » → **Run**.

## Personas
| Persona | Rôle dans la capability |
|---|---|
| **FinOps Practitioner** | Relier les options de placement aux métriques métier ; évaluer la viabilité financière ; **aide à la décision** coût, usage, impact (conception, intake, onboarding) ; métadonnées d'allocation, conformité aux policies et prévisions avec Engineering ; **suivi des bénéfices** |
| **Engineering** | Évaluer designs et placements face aux exigences ; **modéliser les arbitrages** ; choisir des services et patterns approuvés ; livrer la modernisation ; construire les fondations par automatisation ; **exécuter l'onboarding** avec un minimum de risque |
| **Product** | Définir les **résultats business** et les métriques d'évaluation ; comparer et prioriser les options avec Engineering et FinOps ; valider les mesures de succès |
| **Finance** | Évaluer la viabilité financière ; prévisions et budgets ; **suivre les bénéfices réalisés** |
| **Leadership** | Fixer cap et **garde-fous** ; sponsoriser la responsabilité partagée ; prioriser les candidats et **approuver les arbitrages** ; agir sur les résultats post-changement ; orienter le **réinvestissement des économies** |
| **Allied** (Security, ITAM, ITFM, Sustainability) | Apporter les **contraintes** et l'aide à la décision ; contrôles et reporting ; exigences d'allocation, d'observabilité et de cycle de vie ; standards de propriété et de métadonnées |

- Procurement n'est pas cité dans les personas de cette capability sur la page actuelle (il l'est en Rate et Licensing).

## KPIs et mesures de succès
### Catégories officielles
| Catégorie | Exemples de mesures |
|---|---|
| **Unit economics and value** | Tendance du **coût unitaire** (par transaction, par exécution de modèle) ; **bénéfices réalisés vs business case** ; taux de **réinvestissement** des économies |
| **Cost efficiency** | **Économies nettes** après coûts de modernisation et de migration ; baisse des indicateurs de gaspillage (capacité idle, sur-provisionnement, faible utilisation) |
| **Forecasting and financial controls** | **Écart de prévision** des workloads modifiés ; respect des budgets et garde-fous |
| **Change efficiency and time to market** | **Durée et coût des transition states** ; lead time de la décision à la mise en production |
| **Sustainability** | Émissions ou énergie **par unité de travail** ; impact durabilité des transitions |
| **Continuous improvement** | Taux de validation post-changement ; réutilisation des patterns ; **adoption des patterns et design variance** |

### KPIs avec formule (FinOps for SaaS Working Group)
| KPI | Formule | Lecture |
|---|---|---|
| **Redundant Application Coverage Percent** | Spend on Overlapping Tools ÷ Total SaaS Spend | Plus c'est haut, plus il y a à **consolider** |
| **SaaS Optimization ROI** | Savings from SaaS Optimization Actions ÷ Implementation Cost | Bas = mauvaise priorisation |

Exemple : dépense SaaS annuelle 500 000 €, dont 75 000 € pour des outils qui se recouvrent (deux outils de visioconférence, trois outils de diagramme) → **Redundant Application Coverage = 75 000 ÷ 500 000 = 15 %**. Si la consolidation économise 60 000 €/an pour 12 000 € de coût de projet → **SaaS Optimization ROI = 60 000 ÷ 12 000 = 5**.

### Coût unitaire : l'indicateur pivot
- Un placement « moins cher » en absolu peut être moins bon si le **coût par unité de valeur** monte. Exemple : 48 000 € pour 2 M de transactions (0,024 €) vs 51 000 € pour 2,4 M (0,021 €) → la seconde option est meilleure en unit economics. Voir [Unit Economics](../04-quantify-business-value/05-unit-economics.md).
- Le dénominateur (transactions, clients) vient de la persona **Product**.

## Sorties officielles
| Famille | Sorties |
|---|---|
| Triage and cadence | Processus de revue répétable ; liste priorisée de candidats (**valeur vs effort**) |
| Decision artifacts | Options d'architecture et de placement avec arbitrages ; business case financier ; mesures de succès et plan de validation |
| Onboarding and change artifacts | Stratégie d'onboarding ; plans de migration, estimations, séquencement, critères d'acceptation ; jalons et reporting de programme |
| Continuous improvement | Résultats d'évaluation post-changement, leçons apprises ; mises à jour des standards, patterns et gouvernance |

## Tableaux de comparaison / de décision
| Situation dans la question | Concept attendu |
|---|---|
| Deux environnements payés en parallèle pendant une migration | **Transition states** |
| Le coût réel du nouveau service dépasse le modèle de conception | **Design variance** (Run) |
| Choisir entre data center, private cloud et public cloud en pesant coût, souveraineté, résilience, carbone | **Trade-off model** |
| Évaluer le coût dès la conception plutôt qu'après la mise en production | **Shift left** |
| Exécuter la décision de placement avec tags et reporting dès le départ | **Onboarding** |
| Un changement réduit le compute mais crée de l'egress | **Effet de second ordre** |
| Qui approuve l'arbitrage « plus cher mais bas carbone » | **Leadership** |
| Qui modélise les options techniques | **Engineering** |

| | Architecting & Workload Placement | Usage Optimization |
|---|---|---|
| Moment | Conception, changement, placement | Exploitation de l'existant |
| Objet | Design, catégorie technologique, emplacement | Taille, horaires, élasticité, gaspillage |
| Livrable typique | Business case, options d'arbitrage | Recommandation actionnable, mini business case |
| KPI typique | Bénéfices réalisés vs business case, coût des transitions | COIN, taux de résolution des recommandations |

## Pièges d'examen
- « Architecting for Cloud » dans une question : c'est l'**ancien nom** d'Architecting & Workload Placement.
- Croire que la capability ne concerne que le **cloud public** : elle compare toutes les catégories (data center, private cloud, SaaS).
- Croire qu'elle ne concerne que les **nouveaux** projets : elle couvre aussi modernisation, relocalisation, consolidation et **retrait**.
- Oublier le coût du **double run** dans un business case : c'est le piège des **transition states**.
- Confondre **design variance** (revue planifiée construit vs modélisé) et **anomalie** (écart imprévu des coûts).
- Attribuer l'approbation des arbitrages à FinOps : FinOps **éclaire** la décision, **Leadership approuve**, Engineering modélise.
- Choisir l'option la moins chère en absolu sans regarder le **coût unitaire** ni la souveraineté, la résilience ou la durabilité.
- Croire que « policy as code » relève du Crawl : c'est un critère **Run**.
- Penser que le trade-off model s'arrête à la conception : à Walk, il est **réutilisé au build**.

## Questions flash
1. Quel est l'ancien nom de la capability et pourquoi a-t-elle été renommée en 2026 ?
<details><summary>Réponse</summary>

**Architecting for Cloud** ; renommée parce que les décisions de placement doivent désormais considérer **plusieurs catégories technologiques**, pas seulement le cloud public.
</details>

2. Quels sont les cinq axes du trade-off model documenté (niveau Walk) ?
<details><summary>Réponse</summary>

**Coût, valeur, souveraineté, résilience, durabilité.**
</details>

3. Citez les trois exemples officiels de transition states.
<details><summary>Réponse</summary>

**Parallel runs** (double run), **phased rollouts** (déploiements progressifs), **decommissioning** (décommissionnement).
</details>

4. Un double run prévu de 3 mois dure 6 mois, avec un surcoût de 70 000 €/mois. Quel est le surcoût du dérapage ?
<details><summary>Réponse</summary>

3 mois × 70 000 € = **210 000 €**.
</details>

5. Qu'est-ce que la design variance et à quel niveau de maturité apparaît-elle ?
<details><summary>Réponse</summary>

L'écart entre ce qui est **construit** et ce qui était **modélisé** ; il alimente la pattern library. Niveau **Run**.
</details>

6. Qui approuve les arbitrages et oriente le réinvestissement des économies ?
<details><summary>Réponse</summary>

**Leadership**.
</details>

7. Formule du Redundant Application Coverage Percent ?
<details><summary>Réponse</summary>

**Spend on Overlapping Tools ÷ Total SaaS Spend** ; plus c'est haut, plus il y a de consolidation possible.
</details>

8. Quels signaux servent à repérer les workloads candidats (activité « Evaluate workloads for attention ») ?
<details><summary>Réponse</summary>

**Dépense, usage, valeur et adoption**, puis vérification des contraintes non fonctionnelles.
</details>

9. Placement ad hoc avec patterns par défaut et revues déclenchées par une hausse de facture : quel niveau ?
<details><summary>Réponse</summary>

**Crawl**.
</details>

10. Qu'appelle-t-on « onboarding » dans cette capability ?
<details><summary>Réponse</summary>

L'**exécution de la décision de placement** choisie, avec transparence coût, usage et impact dès le départ.
</details>

## Sources
- https://www.finops.org/framework/capabilities/architecting-workload-placement/ — définition, 7 activités, maturité, personas, catégories de KPIs, Redundant Application Coverage Percent, SaaS Optimization ROI, inputs et outputs
- https://www.finops.org/framework/domains/optimize-usage-cost/ — description du domaine et questions (choix d'architecture, usage dans le temps et l'espace)
- https://www.finops.org/insights/2026-finops-framework/ — renommage Architecting for Cloud → Architecting & Workload Placement
- https://www.finops.org/framework/capabilities/sustainability/ — shift left des arbitrages carbone (coût, valeur, souveraineté, résilience)

Contenu paraphrasé du FinOps Framework (FinOps Foundation, licence CC BY 4.0). Les scores pondérés et montants des exemples sont fictifs.
