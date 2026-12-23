# Le modèle de maturité Crawl, Walk, Run — FinOps Certified Practitioner
> Fiche détaillée du sujet « Maturity Model » de la mind map de [02 — Phases et modèle de maturité](../02-phases-maturite.md). Domaine officiel : **FinOps Maturity Model** (Crawl, Walk, Run) ; pondération non publiée par la FinOps Foundation (voir le [programme](../../README.md)).

## L'essentiel en 5 lignes
- **Principe** : la maturité **s'améliore par la répétition** ; on commence petit et on grandit quand la valeur business le justifie, **capability par capability**.
- **Crawl** : peu de reporting et d'outillage, **KPIs basiques**, pas suivie par toutes les grandes équipes, plans sur les ***low hanging fruit***.
- **Walk** : suivie dans l'organisation, cas limites identifiés mais **ignorés en connaissance de cause** (***informed ignoring***), KPIs moyens à élevés.
- **Run** : suivie par **toutes les équipes**, cas limites difficiles **traités**, KPIs très élevés, ***automation is the preferred approach***.
- KPIs d'exemple (Crawl, Walk, Run) : allocation **70-85-90 %**, couverture des engagements **60-75-80 %**, écart de prévision **20-10-5 %**.

## Le modèle : principes généraux
### Ce que dit la page Maturity Model
- *« The practice of FinOps is inherently iterative »* : la maturité d'une activité, d'une capability ou d'un domaine s'améliore par la répétition ; on progresse en répétant le cycle Inform → Optimize → Operate (voir [04 — Lifecycle](04-lifecycle.md)).
- L'approche **Crawl, Walk, Run** permet de commencer petit et de grandir *« in scale, scope, and complexity as business value warrants »*.
- Les niveaux servent aussi à **indiquer où une capability opère aujourd'hui** et quelles zones faire progresser : un **langage commun** pour communiquer.
- Chaque capability, et même chaque activité fonctionnelle, peut être à un **niveau différent**.
- L'objectif n'est **jamais** d'être Run partout : voir [06 — Target maturity](06-target-maturity.md).

### Ce que le modèle n'est pas

| Idée reçue | Réalité |
|---|---|
| Une note unique pour toute l'entreprise | Un niveau **par capability** (et par target group) |
| Une échelle « mauvais → bon » | Un **constat** : Crawl est un point de départ légitime |
| Un objectif à atteindre partout | La cible dépend de la **valeur business** |
| Des seuils chiffrés obligatoires | Des **exemples** de KPIs, pas des normes |
| Un niveau « Optimized » ou « Fly » | Seulement **Crawl, Walk, Run** |

### Quatre usages du modèle

| Usage | Exemple |
|---|---|
| **Situer** une capability | « Notre Allocation est en Crawl » |
| **Communiquer** (langage commun) | Expliquer à Leadership pourquoi Anomaly Management doit passer en Walk |
| **Planifier** la progression | Roadmap Crawl → Walk sur 2 capabilities ce semestre |
| **Fixer des attentes** de KPI | Viser ≥ 85 % d'allocation si la cible est Walk |

Le positionnement précis se fait avec un **FinOps Assessment** (rubrique de notation) : voir [07 — Assessment](07-assessment.md).

## Crawl
### Caractéristiques (page Maturity Model)
1. *Very little reporting and tooling* : très peu de reporting et d'outillage.
2. *Measurements only provide insight into the benefits of maturing the capability* : les mesures montrent seulement ce qu'apporterait la maturation.
3. *Basic KPIs set for the measurement of success* : **KPIs basiques**.
4. *Basic processes and policies are defined around the capability* : processus et policies basiques.
5. *Capability is understood but not followed by all the major teams within the organization* : comprise mais **pas suivie par toutes les grandes équipes**.
6. *Plans to address "low hanging fruit"* : plans centrés sur les **quick wins**.

### KPIs d'exemple (Crawl)

| KPI | Repère |
|---|---|
| Coûts alloués à un propriétaire connu | **au moins 70 %** |
| Couverture des remises d'engagement | **≈ 60 %** (cible) |
| Écart prévision / réel | **< 20 %** |

### KPIs basiques et quick wins (low hanging fruit)
- *Basic KPIs* : quelques indicateurs simples (% alloué, dépense par BU), produits à la main, à une cadence irrégulière.
- *Low hanging fruit* : ressources orphelines, disques non attachés, environnements de dev allumés la nuit, licences inutilisées évidentes. Effort faible, gain rapide, risque faible.
- Crawl n'est **ni un échec ni un retard** : c'est le niveau normal d'une capability qui démarre, ou d'une capability qui n'a pas besoin de plus.

## Walk
### Caractéristiques (page Maturity Model)
1. *Capability is understood and followed within the organization* : comprise et **suivie dans l'organisation**.
2. *Difficult edge cases are identified but decision to not address them (informed ignoring) is adopted* : cas limites identifiés, **décision consciente de ne pas les traiter**.
3. *Automation and/or processes cover most of the Capability requirements* : automatisation **et/ou** processus couvrent **la plupart** des besoins.
4. *Most difficult edge cases (ones that threaten the financial well-being of the organization) are identified and effort to resolve has been estimated* : les cas limites les plus graves sont identifiés et **leur effort de résolution est estimé**.
5. *Medium to high goals/KPIs set on the measurement of success* : objectifs / KPIs **moyens à élevés**.

### KPIs d'exemple (Walk)

| KPI | Repère |
|---|---|
| Coûts alloués | **au moins 85 %** |
| Couverture des engagements | **> 75 %** |
| Écart prévision / réel | **< 10 %** |

### Informed ignoring
- Définition : on **connaît** les cas limites difficiles, on a **évalué** leur poids, et on **décide** de ne pas les traiter maintenant, car l'effort dépasserait le bénéfice.
- Exemple : 3 % de la dépense vient de services legacy sans tags, impossibles à retagger sans refonte. On l'accepte, on le documente, on le suit.
- C'est un marqueur de **Walk**, pas de Crawl (en Crawl, les cas limites ne sont pas encore analysés) ni de Run (en Run, ils **sont traités**).

## Run
### Caractéristiques (page Maturity Model)
1. *Capability is understood and followed by all teams within the organization* : suivie par **toutes les équipes**.
2. *Difficult edge cases are being addressed* : les cas limites difficiles **sont traités**.
3. *Very high goals/KPIs set on the measurement of success* : objectifs / KPIs **très élevés**.
4. *Automation is the preferred approach* : **l'automatisation est l'approche préférée**.

### KPIs d'exemple (Run)

| KPI | Repère |
|---|---|
| Dépense allouable effectivement allouée | **> 90 %** |
| Couverture des engagements | **> 80 %** |
| Écart prévision / réel | **< 5 %** |

### L'automatisation, approche préférée
- Walk : « automatisation **et/ou** processus couvrent **la plupart** des besoins ».
- Run : « l'automatisation est **l'approche préférée** ».
- Indice d'examen : si la réponse dit *preferred approach*, c'est Run ; si elle dit *most requirements* avec *and/or processes*, c'est Walk.

## Les chiffres à connaître
### Les trois séries du Maturity Model

| KPI | Crawl | Walk | Run | Mnémotechnique |
|---|---|---|---|---|
| Allocation | ≥ 70 % | ≥ 85 % | > 90 % | **70-85-90** |
| Couverture des engagements | ≈ 60 % | > 75 % | > 80 % | **60-75-80** |
| Écart prévision / réel | < 20 % | < 10 % | < 5 % | **20-10-5** (la marge est divisée par deux) |

### Une quatrième série, sur une autre page
- Page **Budgeting** (section *Measures of Success & KPIs*) : écart **budget** / réel maximal de **20 % (Crawl), 15 % (Walk), 12 % (Run)**.
- **20-15-12** (budget) ≠ **20-10-5** (prévision). Les deux séries commencent à 20 : le piège est là.

### Évolution des chiffres entre versions

| Ancien | Actuel | Statut |
|---|---|---|
| Écart de **prévision** 20 / 15 / 12 % (ancienne page Forecasting) | Écart **budget** 20 / 15 / 12 % (Budgeting) ; écart **prévision** 20 / 10 / 5 % (Maturity Model) | confirmé |
| Allocation 80 % (Crawl) → 90 % (Run) (ancienne page Forecasting) | 70 / 85 / > 90 % | 80 → 90 confirmé |

Si une question cite un chiffre « ancien », raisonne par **ordre** : allocation et couverture **montent** de Crawl à Run ; l'écart **descend**.

### Exemple chiffré : situer trois KPIs
Données fictives : dépense 2 000 000 €, dont 1 640 000 € alloués ; consommation éligible aux engagements 900 000 €, dont 702 000 € couverts ; prévision 1 900 000 €, réel 2 000 000 €.

1. Allocation : 1 640 000 / 2 000 000 = **82 %** → au-dessus de 70 % (Crawl), sous 85 % (Walk).
2. Couverture : 702 000 / 900 000 = **78 %** → au-dessus de 75 % (Walk), sous 80 % (Run).
3. Écart de prévision (formule de la page Forecasting, dénominateur = prévision) : (1 900 000 − 2 000 000) / 1 900 000 ≈ **−5,3 %** → sous 10 % (Walk), au-dessus de 5 % (Run).
4. Conclusion : Allocation au repère **Crawl**, Rate Optimization et Forecasting au repère **Walk**. Trois capabilities, trois lectures : la maturité est **par capability**.

## Maturité par capability : exemples Crawl → Run
Chaque page capability publie ses propres caractéristiques de maturité.

| Capability | Crawl | Walk | Run |
|---|---|---|---|
| **Allocation** | Listes de comptes connus ; conformité des tags **inégale** ; métadonnées saisies à la main après déploiement ; coûts partagés payés par des budgets centraux | Stratégie documentée ; champs requis dans les templates, contrôlés périodiquement ; coûts partagés répartis (proportionnel, fixe, égal) | Métadonnées **imposées avant le provisioning** ; correction automatique des tags ; allocation **quasi temps réel** |
| **Anomaly Management** | Contrôle manuel ; réaction **plus d'une semaine** après les faits ; **alertes budget** au lieu d'un service de détection | Détection automatisée ; seuils adaptés au contexte ; routage automatique vers les équipes responsables | Détection intégrée ; alertes vers le **ticketing / gestion d'événements** ; seuils **par persona** ; post-mortem |
| **Forecasting** | Modèles manuels ou ad hoc, fondés sur l'historique ; Engineering non impliquée | Modèles **rolling et fondés sur la tendance** ; mis à jour régulièrement mais **non automatisés** ; inclut la rate optimization | Modèles rolling + tendance + **drivers** ; données **amorties et ajustées des remises** ; flux automatisés vers la comptabilité |
| **Rate Optimization** | **On-demand par défaut** ; engagements achetés de façon ad hoc par plusieurs équipes sans coordination | Analyse et achats **centralisés** à cadence régulière ; alertes sur la sous-utilisation | Stratégie avec automatisation et seuils ; portefeuille **rééquilibré en continu** |
| **Budgeting** | Budgets faits à la main à partir des prévisions ; cycle **annuel** ; Engineering non impliquée | Cycle régulier non automatisé ; cycle hybride (annuel + plus court) | Cycle **court (trimestriel glissant)** et automatisé ; seuils d'exécution appliqués en direct |

Fiches liées : [03 — Allocation](../03-understand-usage-cost/03-allocation.md), [06 — Anomaly Management](../03-understand-usage-cost/06-anomaly-management.md), [02 — Forecasting](../04-quantify-business-value/02-forecasting.md), [03 — Budgeting](../04-quantify-business-value/03-budgeting.md), [03 — Rate optimization](../05-optimize-usage-cost/03-rate-optimization.md).

## Cas d'application : DataNova
Scope : Public Cloud + Data Platform.

| Capability | Constat | Niveau | Justification |
|---|---|---|---|
| Allocation | 62 % des coûts attribués ; tags inégaux ; coûts partagés payés par l'IT central | **Crawl débutant** | 62 % < repère Crawl de 70 % ; marqueurs Crawl de la page Allocation |
| Anomaly Management | Alertes budget seulement ; pics découverts 10 jours après | **Crawl** | Alertes budget et réaction > 1 semaine = marqueurs Crawl |
| Rate Optimization | Couverture 78 % ; achats trimestriels Finance + FinOps ; pas d'automatisation | **Walk** | > 75 % ; achats centralisés à cadence régulière |
| Forecasting | Écart 8 % ; modèle rolling sur la tendance, mis à jour à la main | **Walk** | < 10 % ; rolling + tendance, non automatisé |
| Unit Economics | Aucun indicateur | **Inexistante (pré-Crawl)** | Pas encore de pratique |

La suite (choisir la cible de chaque capability) est traitée dans [06 — Target maturity](06-target-maturity.md).

## Tableaux de comparaison / de décision
### Reconnaître un niveau à partir d'un indice

| Indice dans la question | Niveau |
|---|---|
| *low hanging fruit*, *basic KPIs*, *very little reporting and tooling* | **Crawl** |
| *not followed by all the major teams* | **Crawl** |
| *informed ignoring*, *followed within the organization* | **Walk** |
| *automation and/or processes cover most requirements*, *medium to high KPIs* | **Walk** |
| *most dangerous edge cases identified and effort estimated* | **Walk** |
| *automation is the preferred approach*, *very high KPIs* | **Run** |
| *followed by all teams*, *edge cases are being addressed* | **Run** |

### Cas limites selon le niveau

| | Crawl | Walk | Run |
|---|---|---|---|
| Cas limites difficiles | Non mentionnés (plans centrés sur les *low hanging fruit*) | Identifiés ; **informed ignoring** ; les plus graves estimés | **En cours de traitement** |
| Couverture des besoins | Basique | La plupart (automatisation et/ou processus) | Automatisation préférée |
| Adoption | Pas toutes les grandes équipes | L'organisation | Toutes les équipes |

## Pièges d'examen
- « Informed ignoring = Crawl » → faux : c'est un marqueur de **Walk**.
- « Automation is the preferred approach = Walk » → faux : **Run**. Walk = automatisation **et/ou** processus pour **la plupart** des besoins.
- « Crawl = mauvais » → faux : point de départ légitime, centré sur les *low hanging fruit*.
- « La maturité se mesure pour toute l'organisation » → faux : **capability par capability**, pour un target group.
- « Il existe un 4e niveau (Optimized, Fly) » → faux : Crawl, Walk, Run.
- Confondre **20/10/5** (prévision) et **20/15/12** (budget).
- Confondre **70-85-90** (allocation) et **60-75-80** (couverture).
- « Les KPIs d'exemple sont des seuils obligatoires » → faux : ce sont des **repères** publiés à titre d'exemple.
- « Run doit être la cible de toutes les capabilities » → faux : la **valeur business** décide.

## Questions flash
1. Les trois niveaux du modèle de maturité ?
<details><summary>Réponse</summary>

**Crawl, Walk, Run**.
</details>

2. Quel niveau correspond à l'*informed ignoring* ?
<details><summary>Réponse</summary>

**Walk**.
</details>

3. Marqueur de Run concernant l'automatisation ?
<details><summary>Réponse</summary>

*Automation is the preferred approach*.
</details>

4. Repères d'allocation Crawl / Walk / Run ?
<details><summary>Réponse</summary>

**≥ 70 % / ≥ 85 % / > 90 %**.
</details>

5. Repères de couverture des engagements ?
<details><summary>Réponse</summary>

**≈ 60 % / > 75 % / > 80 %**.
</details>

6. Repères d'écart prévision / réel ? Et d'écart budget / réel ?
<details><summary>Réponse</summary>

Prévision : **< 20 / < 10 / < 5 %** (Maturity Model). Budget : **20 / 15 / 12 %** (Budgeting).
</details>

7. Une capability est comprise mais pas suivie par toutes les grandes équipes, avec des KPIs basiques. Niveau ?
<details><summary>Réponse</summary>

**Crawl**.
</details>

8. Comment évalue-t-on la maturité : pour toute l'organisation ou autrement ?
<details><summary>Réponse</summary>

**Par capability** (et par target group) : chaque capability peut être à un niveau différent.
</details>

9. 82 % alloués, couverture 78 %, écart de prévision 5,3 %. Niveaux ?
<details><summary>Réponse</summary>

Allocation au repère **Crawl** (sous 85 %) ; couverture au repère **Walk** (sous 80 %) ; prévision au repère **Walk** (au-dessus de 5 %).
</details>

10. Selon la page Anomaly Management, quel est le marqueur Crawl lié au délai ?
<details><summary>Réponse</summary>

Réagir à une anomalie **plus d'une semaine** après les faits (après réception des données de facturation).
</details>

## Points non confirmés
- Un ancien modèle de repères d'allocation à **50 / 80 / 90 %** (Crawl / Walk / Run) est parfois cité ; aucune page finops.org actuelle ou archivée consultée ne le confirme. Les repères confirmés sont **70 / 85 / > 90 %** (page Maturity Model) et l'ancien **80 → 90 %** (ancienne page Forecasting).

## Sources
- https://www.finops.org/framework/maturity-model/ — caractéristiques Crawl/Walk/Run, KPIs d'exemple, itératif, langage commun
- https://www.finops.org/framework/capabilities/budgeting/ — écart budget 20 / 15 / 12 %, maturité du Budgeting
- https://www.finops.org/framework/capabilities/forecasting/ — maturité, formule Forecast Accuracy Rate
- https://www.finops.org/framework/previous-capabilities/forecasting — ancienne version (écart de prévision 20 / 15 / 12 %)
- https://www.finops.org/framework/capabilities/allocation/ — maturité Allocation
- https://www.finops.org/framework/capabilities/anomaly-management/ — maturité Anomaly Management
- https://www.finops.org/framework/capabilities/rate-optimization/ — maturité Rate Optimization
