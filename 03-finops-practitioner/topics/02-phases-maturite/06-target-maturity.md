# Choisir la maturité cible — FinOps Certified Practitioner
> Fiche détaillée du sujet « Target maturity » de la mind map de [02 — Phases et modèle de maturité](../02-phases-maturite.md). Domaine officiel : **FinOps Maturity Model** (Crawl, Walk, Run) ; pondération non publiée par la FinOps Foundation (voir le [programme](../../README.md)).

## L'essentiel en 5 lignes
- *« An organization's goal should never be simply to achieve a 'Run' maturity in every Capability »* : l'objectif ne doit **jamais** être Run partout.
- *« Prioritize maturing the Capabilities that provide your organization the highest business value »* : c'est la **valeur business** qui décide.
- Faire mûrir une capability qui **atteint déjà ses mesures de succès**, sans bénéfice supplémentaire, est un **effort gaspillé** ; être en Walk *« is not necessarily a good or bad thing »*.
- Côté assessment, la cible *« comes from what the business needs from the Capability, not from your current results »* : on relie chaque cible à une **raison business** et on note **qui l'a validée**.
- La cible se fixe **par capability et par target group** (BU, équipe, scope) : deux groupes peuvent avoir des cibles différentes pour la même capability.

## Business value decides : la valeur business décide
### Ce que dit la page Maturity Model
- Le modèle permet de grandir *« as business value warrants »* : la valeur conditionne la progression.
- **Prioriser** la maturation des capabilities qui apportent **la plus forte valeur business** à l'organisation.
- L'effort mis à faire mûrir une capability qui atteint déjà ses mesures de succès **n'apporte pas forcément de bénéfice** : il vaut mieux viser des **résultats business ou technologiques**.
- Principe associé : *Business value drives technology decisions* (voir [02 — Les six principes](../01-principes-scopes-personas/02-six-principes.md)).

### Critères pratiques pour fixer une cible
| Critère | Question | Effet sur la cible |
|---|---|---|
| Poids de la dépense | Quelle part de la dépense la capability touche-t-elle ? | Forte part → cible plus haute |
| Risque | Anomalies, conformité, dépassements de budget menacent-ils la santé financière ? | Risque élevé → cible plus haute |
| Complexité de l'environnement | Multi-cloud, nombreuses équipes, environnement dynamique ? | Complexe → besoin de processus / automatisation |
| Coût de la maturation | Outillage, temps d'ingénierie, conduite du changement | Coût élevé → justifier par le gain |
| Demande métier | La direction attend-elle un indicateur (prix, marge) ? | Demande forte → priorité |
| Dépendances | La capability est-elle le prérequis d'autres ? | Prérequis → priorité |

Ces critères sont une lecture pratique ; le framework ne publie pas de grille officielle de sélection de la cible.

### Exemple chiffré : le passage à Run vaut-il le coût ?
Capability Rate Optimization, au repère **Walk**, couverture 78 % sur 900 000 €/mois de consommation éligible ; remise moyenne des engagements : 30 %.

1. Passer à 85 % de couverture (au-delà du repère Run > 80 %) : 7 points × 900 000 = 63 000 € de consommation supplémentaire couverte.
2. Gain brut : 63 000 × 30 % = **18 900 €/mois**, soit 226 800 €/an.
3. Coût estimé : outil d'automatisation du portefeuille 60 000 €/an + 0,5 ETP à 80 000 € = 100 000 €/an.
4. Risque : un rightsizing prévu réduira la consommation éligible de 10 % ; à 85 % de couverture sur une base réduite, une partie de l'engagement serait sous-utilisée.
5. Décision : gain net potentiel ≈ 126 800 €/an, mais sous réserve du risque de sous-utilisation → faire d'abord le rightsizing, puis réévaluer. La cible reste **Walk** pour ce cycle, avec une revue au prochain assessment.

### Exemple chiffré : une maturation qui ne vaut pas la peine
- Forecasting au repère Walk : écart de prévision 8 %, budgets respectés, aucune demande de la Finance.
- Passer à Run (< 5 %, modèles à drivers, flux automatisés) coûterait environ 40 000 €/an d'outillage et d'intégration.
- Bénéfice identifié : aucun (pas de décision qui dépend d'un écart plus faible).
- Conclusion : **effort gaspillé** au sens de la page Maturity Model. On garde Walk.

## Not Run everywhere : pas de Run partout
### Les phrases clés
| Citation (page Maturity Model) | Sens |
|---|---|
| *« an organization's goal should never be simply to achieve a 'Run' maturity in every Capability »* | Run n'est pas un objectif en soi |
| *« establishing a Walk stage in a particular Capability is not necessarily a good or bad thing »* | Walk peut être la bonne cible |
| *« Prioritize maturing the Capabilities that provide your organization the highest business value »* | La valeur priorise |

### Pourquoi Run partout est une erreur
- Run exige des **KPIs très élevés**, une adoption par **toutes les équipes** et l'**automatisation** comme approche préférée : c'est coûteux.
- Dans un environnement **simple ou stable**, la page Budgeting décrit justement des budgets simples comme adaptés (Crawl) ; la page Rate Optimization note qu'en Crawl, augmenter la couverture **n'aurait pas d'impact financier significatif** quand l'usage est limité.
- Les ressources de l'équipe FinOps sont limitées : chaque effort de maturation non justifié prive une capability à plus forte valeur.

### Crawl peut être une cible
- Pour une capability à faible enjeu (petite dépense, environnement stable), **Crawl peut suffire durablement**.
- Exemple : une filiale avec 5 000 €/mois de SaaS stable n'a pas besoin d'un Licensing & SaaS en Walk.
- Calcul d'ordre de grandeur : même 10 % d'économie sur ces 5 000 € ne rapporterait que 500 €/mois, soit 6 000 €/an, à comparer au temps d'outillage et de suivi nécessaire pour passer en Walk.
- La cible peut remonter plus tard si le contexte change (croissance de la dépense, nouveau risque) : c'est l'intérêt de la **réévaluation continue**.

## Per capability and group : la cible par capability et par target group
### Le principe
- La maturité s'évalue **par capability** (page Maturity Model : chaque capability et activité fonctionnelle peut être à un niveau différent).
- La capability FinOps Assessment recommande d'évaluer **un sous-ensemble de capabilities** sur un **petit target group** (voir [07 — Assessment](07-assessment.md)).
- Des **target groups différents** peuvent justifier des **capabilities différentes** et des **cibles différentes**.

### Exemple : même capability, cibles différentes
| Target group | Capability | Contexte | Cible |
|---|---|---|---|
| BU e-commerce | Anomaly Management | Dépense élevée, autoscaling agressif, pics coûteux | **Run** |
| BU interne RH | Anomaly Management | Petite dépense stable | **Crawl** |
| Plateforme IA | Unit Economics | Pricing d'un produit IA à fixer | **Walk** |
| Plateforme IA | Rate Optimization | Usage encore instable, engagements risqués | **Crawl** |

### Fixer la cible dans un assessment (guide du working group)
- La cible vient de **ce dont le business a besoin** de la capability, **pas du score actuel**.
- Relier chaque cible à une **raison business précise** et **noter qui l'a validée**.
- Fixer la cible **avant la notation**, de façon **collaborative** (équipe FinOps + parties prenantes / experts) ; une cible **provisoire** est acceptable si elle est revue après le premier cycle.
- Pour la lens *Outcomes*, convenir d'un **Target Outcome**, de la **preuve** qui le montrera et de la **période** couverte.

## Méthode pratique en 5 étapes
Démarche de travail (lecture pratique, non publiée telle quelle par le framework) qui applique les règles de la page Maturity Model et du guide d'assessment :

| Étape | Question | Sortie |
|---|---|---|
| 1. Objectifs | Quels objectifs business la pratique FinOps doit-elle servir cette année ? | 2 à 4 objectifs validés par Leadership |
| 2. Capabilities | Quelles capabilities contribuent le plus à ces objectifs ? | Sous-ensemble de capabilities |
| 3. Groupes | Pour quels target groups l'enjeu est-il le plus fort ? | Target groups |
| 4. Cible | Quel niveau suffit pour atteindre l'objectif ? Avec quelle preuve ? | Cible par capability et par groupe, raison, validateur |
| 5. Écart et plan | Quel écart entre actuel et cible ? Quel coût pour le combler ? | Roadmap priorisée, réévaluation planifiée |

### Exemple déroulé
1. Objectif fixé par Leadership : « améliorer la marge brute du produit SaaS de 2 points ».
2. Capabilities qui y contribuent : Unit Economics (connaître le coût par client), Allocation (le numérateur), Usage Optimization (réduire le coût de service).
3. Target group : l'équipe produit SaaS et la plateforme qui l'héberge.
4. Cibles : Allocation **Walk** (sinon le coût par client est faux) ; Unit Economics **Walk** (KPI mensuel, suivi par Product) ; Usage Optimization **Walk**. Validées par le CFO et le Head of Product.
5. Écart : Allocation en Crawl, Unit Economics inexistante, Usage Optimization en Walk → effort concentré sur les deux premières.

### Exemple chiffré : l'objectif traduit en coût unitaire
- Chiffre d'affaires du produit : 1 000 000 €/mois ; coût d'infrastructure alloué : 180 000 €/mois → 18 % du chiffre d'affaires.
- Gagner 2 points de marge par le seul coût d'infrastructure = descendre à 16 % → 160 000 €/mois, soit **−20 000 €/mois**.
- Avec 4 000 clients : coût par client actuel 180 000 / 4 000 = **45 €** ; cible 160 000 / 4 000 = **40 €**.
- La cible de maturité (Walk sur Allocation et Unit Economics) se justifie parce que **sans elle, ce KPI n'existe pas**.

## Qui fixe la cible ?
| Persona | Rôle dans le choix de la cible |
|---|---|
| **Leadership** | Fixe les **objectifs business** que la cible doit servir ; alloue les ressources (page FinOps Assessment) |
| **FinOps Practitioner** | Propose les cibles, anime la discussion, s'assure de la cohérence entre capabilities |
| Finance | Valide les enjeux financiers (budget, risque de dépassement) |
| Product | Exprime le besoin métier (ex. coût par client pour le pricing) |
| Engineering | Estime l'effort de maturation (outillage, automatisation) |
| Procurement | Éclaire les enjeux contractuels (engagements, SaaS) |

- Le guide du working group demande de fixer les cibles **de façon collaborative** avec les parties prenantes et les experts.
- Une cible sans validateur identifié est une cible fragile : **noter qui l'a validée**.

## Cible et phases
- Fixer une cible et un plan relève de l'**Optimize** de la pratique elle-même (choisir parmi des options d'amélioration) ; les actions de maturation relèvent d'**Operate** ; mesurer le résultat relève d'**Inform** et du **FinOps Assessment**.
- La cible n'est pas figée : on la **revoit à chaque cycle d'assessment** (activité *Continuous Assessment* : revoir les objectifs).

## Scénarios d'examen
| Scénario | Raisonnement attendu |
|---|---|
| Le CFO veut « être Run partout d'ici un an » | Recadrer : prioriser les capabilities à plus forte valeur business ; Run partout n'est jamais l'objectif |
| Forecasting en Walk respecte ses objectifs ; l'équipe veut l'automatiser complètement | Vérifier le bénéfice ; sans bénéfice supplémentaire, effort gaspillé |
| Une BU à forte dépense subit des pics, une autre BU non | Cibles différentes par target group pour Anomaly Management |
| Le score actuel est de 8/20, l'équipe propose une cible de 12/20 « pour progresser » | La cible doit venir du besoin business, avec une raison et un validateur |
| Leadership demande le coût par client sous 6 mois | Prioriser Unit Economics, et l'Allocation dont elle dépend |

## Cas d'application : DataNova
Niveaux actuels établis dans [05 — Maturity Model](05-maturity-model.md).

| Capability | Actuel | Cible | Pourquoi / roadmap |
|---|---|---|---|
| Allocation | **Crawl (incomplet)** : 62 % < repère de 70 % | **Walk** (≥ 85 %) | Base de tout le reste (unit economics, showback). Roadmap : standard de tags obligatoire et policy « deny » à la création ; règle de répartition des coûts partagés ; showback mensuel |
| Anomaly Management | **Crawl** (alertes budget, réaction > 1 semaine) | **Walk** | Risque financier réel sur des clusters qui partent en vrille. Roadmap : détection d'anomalies au niveau des tags et des workspaces ; routage vers les propriétaires |
| Rate Optimization | **Walk** (> 75 %, processus coordonné, non automatisé) | **Rester en Walk** | Atteint ses mesures de succès ; passer en Run n'apporterait qu'un faible gain. Roadmap : simple revue trimestrielle |
| Forecasting | **Walk** (< 10 %, rolling, non automatisé) | **Walk** pour l'instant | Suffisant pour le besoin actuel ; à réévaluer au prochain assessment |
| Unit Economics | **Inexistante / pré-Crawl** | **Crawl → Walk** en 6 mois | Forte valeur business (la direction veut le « coût par client » pour fixer ses prix). Dépend de l'allocation. Roadmap : choisir l'unité (client), relier coûts alloués et données business, publier un premier KPI |

**Priorités** : 1) **Allocation** (prérequis), 2) **Unit Economics** (demande directe de la direction). On ne cherche pas le Run : la cible vient de la valeur business. **Assessment de suivi dans 3 à 6 mois** sur ces capabilities et ce target group.

### Exemple chiffré : prioriser les deux chantiers
| Chantier | Valeur attendue | Effort | Dépendance | Rang |
|---|---|---|---|---|
| Allocation Crawl → Walk | Rend possibles showback et unit economics ; réduit de 38 % à ≤ 15 % la part non allouée | Moyen | Aucune | **1** |
| Unit Economics pré-Crawl → Walk | Décision de prix sur un produit (enjeu de marge) | Moyen | Allocation ≥ 70-85 % | **2** |
| Anomaly Management Crawl → Walk | Pics évités | Faible à moyen | Allocation (contexte des anomalies) | 3 |
| Rate Optimization Walk → Run | Gain marginal | Élevé | Rightsizing préalable | Non retenu |

## Tableaux de comparaison / de décision
### Faut-il faire mûrir cette capability ?
| Situation | Décision |
|---|---|
| Capability qui atteint ses mesures de succès, aucun bénéfice supplémentaire identifié | **Ne pas investir** (effort gaspillé) |
| Capability prérequise d'autres capabilities à forte valeur | **Prioriser** |
| Demande directe de la direction liée à une décision business | **Prioriser** |
| Risque financier élevé (anomalies, dépassements) | **Monter d'un niveau** |
| Environnement simple et stable, faible dépense | **Crawl peut suffire** |
| Cible fixée à « actuel + 1 » sans justification | **Rejeter** : la cible vient du besoin business |

### Cible : bonnes et mauvaises justifications
| Bonne justification | Mauvaise justification |
|---|---|
| « La direction doit fixer un prix d'ici 6 mois » | « Toutes les capabilities doivent être Run » |
| « Les pics coûtent 100 k€ par an » | « Le score actuel est 2, visons 3 » |
| « L'allocation conditionne le showback » | « Le concurrent est en Run » |
| « Validée par le CFO le 12 mars » | « Cible fixée après la notation, pour qu'elle soit atteignable » |

## Pièges d'examen
- « L'objectif est d'être Run sur toutes les capabilities » → faux : **jamais** Run partout.
- « Être en Walk est un échec » → faux : *not necessarily a good or bad thing*.
- « La cible = score actuel + 1 » → faux : la cible vient du **besoin business**.
- « On fixe la cible après la notation » → faux : la cible se fixe **avant** (étape Define).
- « Une seule cible pour toute l'organisation » → faux : **par capability et par target group**.
- « Faire mûrir une capability qui atteint ses objectifs est toujours utile » → faux : sans bénéfice supplémentaire, c'est un **effort gaspillé**.
- « Prioriser la capability la moins mature » → faux : prioriser celle qui apporte **la plus forte valeur business**.
- « Run est requis avant tout chargeback » → aucun lien de ce type dans le framework.

## Questions flash
1. Que dit la page Maturity Model sur le fait d'atteindre Run partout ?
<details><summary>Réponse</summary>

Que l'objectif d'une organisation ne doit **jamais** être simplement d'atteindre Run dans chaque capability.
</details>

2. Quelles capabilities faut-il faire mûrir en priorité ?
<details><summary>Réponse</summary>

Celles qui apportent **la plus forte valeur business** à l'organisation.
</details>

3. Être en Walk sur une capability, c'est bien ou mal ?
<details><summary>Réponse</summary>

**Ni l'un ni l'autre en soi** (*not necessarily a good or bad thing*).
</details>

4. D'où vient la cible d'un assessment ?
<details><summary>Réponse</summary>

De **ce dont le business a besoin** de la capability, pas des résultats actuels.
</details>

5. Que faut-il noter avec chaque cible ?
<details><summary>Réponse</summary>

La **raison business** qui la justifie et **qui l'a validée**.
</details>

6. Quand fixe-t-on la cible : avant ou après la notation ?
<details><summary>Réponse</summary>

**Avant** (étape Define) ; une cible provisoire peut être revue après le premier cycle.
</details>

7. Deux BU peuvent-elles avoir des cibles différentes pour la même capability ?
<details><summary>Réponse</summary>

**Oui** : la cible se fixe par capability **et par target group**.
</details>

8. Une capability en Walk atteint ses mesures de succès ; la passer en Run coûterait 40 k€/an sans bénéfice identifié. Que faire ?
<details><summary>Réponse</summary>

**Ne pas investir** : ce serait un effort gaspillé ; garder Walk et réévaluer au prochain assessment.
</details>

9. Chez DataNova, pourquoi Allocation passe-t-elle avant Unit Economics ?
<details><summary>Réponse</summary>

Parce que l'allocation fournit le **numérateur** (coûts alloués) des unit economics : c'est un **prérequis**.
</details>

10. Coût alloué 180 000 €/mois pour 4 000 clients ; objectif 160 000 €/mois. Coût par client actuel et cible ?
<details><summary>Réponse</summary>

**45 €** puis **40 €** par client (180 000 / 4 000 et 160 000 / 4 000).
</details>

## Sources
- https://www.finops.org/framework/maturity-model/ — jamais Run partout, prioriser la plus forte valeur business, Walk ni bon ni mauvais, effort sans bénéfice
- https://www.finops.org/wg/finops-assessment/ — cible fondée sur le besoin business, raison et validation, cible avant la notation, Target Outcome
- https://www.finops.org/framework/capabilities/finops-assessment/ — sous-ensemble de capabilities, petit target group
- https://www.finops.org/framework/capabilities/rate-optimization/ — en Crawl, augmenter la couverture n'aurait pas d'impact financier significatif
- https://www.finops.org/framework/capabilities/budgeting/ — environnement simple ou stable en Crawl
