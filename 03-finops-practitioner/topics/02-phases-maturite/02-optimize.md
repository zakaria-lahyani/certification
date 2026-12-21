# Optimize : Rates & Usage — FinOps Certified Practitioner
> Fiche détaillée du sujet « Optimize » de la mind map de [02 — Phases et modèle de maturité](../02-phases-maturite.md). Domaine officiel : **FinOps Phases** (Inform, Optimize, Operate) ; pondération non publiée par la FinOps Foundation (voir le [programme](../../README.md)).

## L'essentiel en 5 lignes
- **Optimize = Rates & Usage** : **identifier les opportunités** d'améliorer l'efficacité et la valeur, à partir de la vue construite en Inform.
- Livrable : une **liste documentée d'options** d'optimisation, **priorisée** selon des critères fondés sur les objectifs de l'organisation ; le reste va dans un **backlog** pour les cycles suivants.
- **Usage optimization** = consommer **moins de ressources** pour un résultat acceptable → surtout **Engineering**.
- **Rate optimization** = **payer un prix approprié** pour les ressources nécessaires → **Procurement + Leadership**.
- Optimize **identifie et recommande** ; c'est **Operate** qui **met en œuvre**. Les options varient selon la catégorie technologique (cloud, SaaS, licences…).

## Rates and Usage : la définition de la phase
### Ce que dit la page Phases
- Sous-titre officiel : ***Rates & Usage*** (inchangé entre les versions du framework).
- Définition : **identifier les opportunités d'améliorer l'efficacité et la valeur**, en s'appuyant sur la vue du parc technologique construite en Inform.
- Deux leviers, qui donnent leur nom au sous-titre :

| Levier | Définition (page Phases, paraphrase) | Personas porteuses | Capability |
|---|---|---|---|
| **Usage** | Utiliser **moins de ressources** pour un résultat acceptable | **Engineering** (équipes d'ingénierie) | Usage Optimization |
| **Rate** | Payer un **montant approprié** pour les ressources dont on a besoin | **Procurement** et **Leadership** | Rate Optimization |

- Microsoft Learn : en Optimize, les activités FinOps consistent à **identifier des opportunités** d'améliorer l'efficacité, avec les données et capabilities développées en Inform.

### Optimize n'est pas « exécuter »
- Le mot *Optimize* piège : la phase **ne déploie rien**. Elle produit des **options** argumentées.
- L'achat d'engagements, l'exécution d'un rightsizing, le déploiement d'une policy : **Operate** (voir [03 — Operate](03-operate.md)).
- Moyen mnémotechnique : **« Voir → Choisir → Faire »** ; Optimize = **choisir**.

## Identify opportunities : les options selon la catégorie technologique
### Exemples cités par la page Phases
| Catégorie | Exemples d'options |
|---|---|
| Cloud (public, IaaS / PaaS) | **Rightsizing**, adoption d'**architectures modernes**, **élimination du gaspillage** (*removing waste*) |
| SaaS et licences | Modifier les **contrats fournisseurs**, **rationaliser** pour ne pas payer plusieurs fournisseurs dans la même catégorie, **retirer les licences** des personnes qui ne les utilisent pas |

### Panorama des capabilities d'optimisation
| Capability (domaine Optimize Usage & Cost) | Type d'options | Fiche détaillée |
|---|---|---|
| Architecting & Workload Placement | Choix d'architecture, de région, de modèle (serverless, conteneurs) | [01 — Architecting & placement](../05-optimize-usage-cost/01-architecting-placement.md) |
| Usage Optimization | Rightsizing, arrêt des ressources inutilisées, planification, scaling | [02 — Usage optimization](../05-optimize-usage-cost/02-usage-optimization.md) |
| Rate Optimization | Engagements (réservations, savings plans), remises négociées, spot | [03 — Rate optimization](../05-optimize-usage-cost/03-rate-optimization.md) |
| Licensing & SaaS | Licences inutilisées, BYOL, consolidation SaaS | [04 — Licensing & SaaS](../05-optimize-usage-cost/04-licensing-saas.md) |
| Sustainability | Réduire l'empreinte carbone en même temps que le coût | [05 — Sustainability](../05-optimize-usage-cost/05-sustainability.md) |

### D'où viennent les opportunités
- Des données d'**Inform** : taux d'utilisation, ressources orphelines, couverture des engagements, licences non attribuées, coût unitaire en hausse.
- Des **recommandations** des outils (natifs des fournisseurs, tiers, maison).
- Des **revues d'architecture** avec Engineering et Product.
- Des **échéances contractuelles** (renouvellement SaaS, fin d'un engagement).

## Usage with Engineering : consommer moins
### Le principe
- Usage optimization = **réduire la quantité consommée** sans dégrader un résultat acceptable : arrêter, réduire, planifier, moderniser.
- Les équipes d'**ingénierie** connaissent les contraintes de performance, de disponibilité et de risque : elles portent le levier usage.
- Principe associé : *Everyone takes ownership for their technology usage*.

### Exemples d'options usage
| Constat (Inform) | Option (Optimize) |
|---|---|
| VM à 8 % de CPU moyen sur 30 jours | Rightsizing vers une taille inférieure |
| Environnements de dev allumés la nuit et le week-end | Planification d'arrêt hors heures ouvrées |
| Disques non attachés depuis 60 jours | Suppression après validation du propriétaire |
| Stockage froid en tier chaud | Politique de cycle de vie vers un tier moins cher |
| Clusters de données sans auto-termination | Policy d'auto-termination |
| Charges stables sur VM | Étudier une architecture serverless ou conteneurisée |

### Exemple chiffré : option usage
- 20 environnements de dev à 1,50 €/h chacun, allumés 730 h/mois → 20 × 1,50 × 730 = **21 900 €/mois**.
- Option : allumer seulement en heures ouvrées, 12 h × 22 jours = 264 h/mois → 20 × 1,50 × 264 = **7 920 €/mois**.
- Gain potentiel : 21 900 − 7 920 = **13 980 €/mois** (≈ 64 %).
- En Optimize, on **documente** cette option (gain, effort, risque, propriétaire). L'exécuter sera de l'Operate.

## Rate with Procurement and Leadership : payer le juste prix
### Le principe
- Rate optimization = **payer un prix approprié** : remises d'engagement (*commitment discounts* : réservations, savings plans, CUD), remises négociées, instances interruptibles (*spot*), modèles de licence.
- Porteurs selon la page Phases : **Procurement et Leadership** (contrats, engagement financier pluriannuel, arbitrage du risque). La Finance et l'équipe FinOps contribuent à l'analyse.
- Maturité de la page Rate Optimization : en **Crawl**, achats **on-demand par défaut**, engagements achetés de façon **ad hoc** par plusieurs équipes sans coordination ; en **Walk**, analyse et achats **centralisés** à cadence régulière, avec Engineering et Finance ; en **Run**, stratégie documentée avec automatisation et seuils, portefeuille **rééquilibré en continu**.

### KPIs utiles (page Rate Optimization)
| KPI | Formule |
|---|---|
| Commitment Utilization Score | (Used Commitment / Total Commitment) × 100 |
| % de gaspillage d'engagement | (Cost of Commitment Discount unused / total cost Commitment Discount) × 100 |
| Effective Savings Rate (option 2) | 1 − (Actual Spend with Discounts / Equivalent Spend at On Demand Rate) |

La **couverture** (*coverage*) se calcule usuellement comme la part de la consommation éligible couverte par un engagement ; la page Rate Optimization ne publie pas de formule de couverture. Repères du Maturity Model : **≈ 60 %** (Crawl), **> 75 %** (Walk), **> 80 %** (Run).

### Exemple chiffré : option rate
- Dépense de calcul éligible : 100 000 €/mois au tarif on-demand, couverte à 40 % par des engagements.
- Option étudiée : porter la couverture à 75 % avec un savings plan qui offre 30 % de remise sur la part couverte.
- Part additionnelle couverte : 35 % × 100 000 = 35 000 € de consommation on-demand → coût après remise : 35 000 × 0,70 = 24 500 €.
- Gain potentiel : 35 000 − 24 500 = **10 500 €/mois**.
- Risques à documenter : engagement de durée, baisse future de l'usage (un rightsizing prévu réduirait la base éligible). D'où l'intérêt de **traiter l'usage d'abord** ou de coordonner les deux leviers.

### Usage et rate s'influencent
- Réduire l'usage **après** avoir acheté des engagements peut créer du **gaspillage d'engagement** (engagement sous-utilisé).
- En Run, la page Rate Optimization décrit une **connexion bidirectionnelle** entre rightsizing / utilisation / refactoring et le bon type et la bonne durée d'engagement.
- C'est une raison pour laquelle les options **entrent en concurrence** et doivent être priorisées ensemble.

## Prioritize then backlog : le livrable d'Optimize
### Ce que dit la page Phases
- Les options peuvent **entrer en concurrence** (budget, temps d'ingénierie, effets croisés).
- Un **processus collaboratif** et un ensemble de **critères bien défini, fondé sur les objectifs de l'organisation**, permettent à l'équipe FinOps de **prioriser les options les plus utiles**.
- Les options non retenues restent dans un **backlog** pour les **cycles suivants**.

### Critères de priorisation courants
| Critère | Question |
|---|---|
| Gain financier | Combien par mois / par an ? Économie ou coût évité ? |
| Effort | Combien de jours d'ingénierie ? |
| Risque | Impact sur la performance, la disponibilité, la conformité ? |
| Délai | Quand le gain sera-t-il visible ? |
| Alignement | L'option sert-elle un objectif de l'organisation (marge, croissance, durabilité) ? |
| Dépendances | Faut-il d'abord une meilleure allocation ? Un rightsizing avant un achat d'engagement ? |

### Exemple chiffré : grille de priorisation
Grille fictive : score = gain (1-5) × 2 + (6 − effort) + (6 − risque).

| Option | Gain | Effort | Risque | Score | Décision |
|---|---|---|---|---|---|
| Arrêt des dev la nuit | 4 | 2 | 1 | 8 + 4 + 5 = **17** | Retenue |
| Savings plan à 75 % | 4 | 1 | 3 | 8 + 5 + 3 = **16** | Retenue, après le rightsizing |
| Rightsizing des bases | 3 | 3 | 3 | 6 + 3 + 3 = **12** | Retenue |
| Migration serverless | 5 | 5 | 4 | 10 + 1 + 2 = **13** | Backlog (effort trop élevé ce cycle) |
| Consolidation de 2 outils SaaS | 2 | 3 | 2 | 4 + 3 + 4 = **11** | Backlog |

Le format de grille n'est pas imposé par le framework : ce qui compte pour l'examen, ce sont des **critères liés aux objectifs**, une **décision collaborative** et un **backlog**.

## Classer une activité en Optimize
| Activité | Phase | Indice |
|---|---|---|
| Repérer les VM sous-utilisées et lister les recommandations de rightsizing | **Optimize** | identifier des options |
| Analyser la couverture des engagements et proposer un achat de savings plans | **Optimize** | rate optimization (option) |
| Identifier les licences SaaS inutilisées | **Optimize** | gaspillage SaaS |
| Évaluer une migration vers une architecture serverless | **Optimize** | architecture (option) |
| Prioriser les options selon des critères et mettre le reste au backlog | **Optimize** | liste documentée d'options |
| Préparer la renégociation d'un contrat fournisseur | **Optimize** | rate (Procurement) |
| Exécuter le rightsizing validé | Operate | mise en œuvre |
| Acheter les engagements validés | Operate | mise en œuvre |
| Vérifier le gain un mois après | Inform | valider l'impact |

Règle d'or : **identifier / recommander / prioriser → Optimize**.

## Exemple chiffré : une option SaaS
- Outil de collaboration : 1 200 licences à 25 €/mois = 30 000 €/mois.
- Inform montre que 270 comptes ne se sont pas connectés depuis 90 jours.
- Option 1 (usage) : retirer ces licences → 270 × 25 = **6 750 €/mois**.
- Option 2 (rate / contrat) : au renouvellement, négocier une remise de 10 % sur les 930 licences restantes → 930 × 25 × 10 % = **2 325 €/mois**.
- Option 3 (rationalisation) : un deuxième outil équivalent coûte 4 000 €/mois pour 150 utilisateurs ; consolider sur un seul fournisseur.
- Les trois options sont **documentées** et **priorisées** ; l'option 2 dépend de la date de renouvellement (Procurement), l'option 1 peut être exécutée tout de suite en Operate.

## Optimize et maturité
- La qualité des options dépend de la maturité d'**Inform** : sans allocation fiable, on ne sait pas à qui proposer un rightsizing.
- En Crawl, Optimize vise les ***low hanging fruit*** ; en Run, les recommandations sont produites et suivies de façon **automatisée** (voir [05 — Maturity Model](05-maturity-model.md)).

## Tableaux de comparaison / de décision
### Usage ou rate ?
| Indice dans la question | Levier | Persona attendue |
|---|---|---|
| « moins de ressources », rightsizing, arrêt, scaling, architecture | **Usage** | Engineering |
| remise, engagement, contrat, négociation, prix, spot | **Rate** | Procurement + Leadership |
| licences inutilisées | Usage (moins de licences) côté SaaS | Engineering / ITAM selon le contexte |
| consolidation de fournisseurs SaaS, clauses contractuelles | Rate / contrat | Procurement |

### Optimize face aux autres phases
| | Inform | **Optimize** | Operate |
|---|---|---|---|
| Sous-titre | Visibility & Allocation | **Rates & Usage** | Continuous Improvement & Usage |
| Livrable | Visibilité, KPIs | **Options documentées + priorisées + backlog** | Changements appliqués |
| Exemple « engagement » | Mesurer la couverture | **Proposer** un achat | **Acheter** |

## Pièges d'examen
- « Optimize = appliquer les optimisations » → faux : Optimize **identifie et documente** ; Operate **exécute**.
- « Rate optimization est l'affaire d'Engineering » → faux : la page Phases cite **Procurement et Leadership** ; Engineering porte l'**usage**.
- « On applique toutes les options trouvées » → faux : les options **entrent en concurrence**, on **priorise** et on garde un **backlog**.
- « Optimize = réduire les coûts au maximum » → faux : on cherche l'**efficacité et la valeur** (résultat acceptable, prix approprié).
- « Prioriser selon le plus gros gain uniquement » → faux : critères fondés sur les **objectifs de l'organisation** (effort, risque, alignement).
- « Optimize ne concerne que le cloud » → faux : la page cite le SaaS et les licences (contrats, rationalisation, licences inutilisées).
- Acheter des engagements avant un rightsizing majeur : risque de **sous-utilisation** de l'engagement.
- Le sous-titre est **Rates & Usage**, pas *Cost & Usage*.
- « Le backlog est une liste d'options rejetées définitivement » → faux : il sert aux **cycles suivants**.
- « L'équipe FinOps priorise seule » → faux : la page Phases parle d'un **processus collaboratif**.

## Personas en Optimize
| Persona | Rôle |
|---|---|
| FinOps Practitioner | Rassemble les options, anime la priorisation, tient le backlog |
| Engineering | Propose et évalue les options d'**usage** (faisabilité, risque) |
| Procurement | Porte les options de **rate** et de contrat |
| Leadership | Arbitre les options de **rate** (engagements) et les priorités |
| Finance | Évalue l'impact budgétaire et les flux de trésorerie |
| Product | Vérifie que l'option préserve la valeur client |

## Questions flash
1. Sous-titre officiel d'Optimize ?
<details><summary>Réponse</summary>

**Rates & Usage**.
</details>

2. Quel est le livrable d'Optimize ?
<details><summary>Réponse</summary>

Une liste **documentée** d'options d'optimisation, **priorisée** selon des critères fondés sur les objectifs de l'organisation ; le reste va dans un **backlog**.
</details>

3. Définition de l'usage optimization selon la page Phases ?
<details><summary>Réponse</summary>

Utiliser **moins de ressources** pour obtenir un résultat acceptable.
</details>

4. Définition de la rate optimization ?
<details><summary>Réponse</summary>

Payer un **montant approprié** pour les ressources dont on a besoin.
</details>

5. Quelles personas portent surtout la rate optimization ?
<details><summary>Réponse</summary>

**Procurement et Leadership**.
</details>

6. Que deviennent les options non retenues ?
<details><summary>Réponse</summary>

Elles vont dans un **backlog** pour les cycles suivants.
</details>

7. Trois exemples d'options SaaS cités par la page Phases ?
<details><summary>Réponse</summary>

Modifier les contrats fournisseurs, rationaliser pour éviter plusieurs fournisseurs dans une même catégorie, retirer les licences inutilisées.
</details>

8. « Acheter le savings plan validé par Finance » : quelle phase ?
<details><summary>Réponse</summary>

**Operate** (exécution). Proposer cet achat serait Optimize.
</details>

9. Couverture 40 % → 75 % sur 100 000 €/mois éligibles, remise 30 %. Gain potentiel ?
<details><summary>Réponse</summary>

35 000 € passent sous engagement : 35 000 × 30 % = **10 500 €/mois**.
</details>

10. Formule du Commitment Utilization Score ?
<details><summary>Réponse</summary>

**(Used Commitment / Total Commitment) × 100**.
</details>

## Sources
- https://www.finops.org/framework/phases/ — sous-titre, définition, usage vs rate, personas, exemples cloud et SaaS, priorisation par critères, backlog
- https://www.finops.org/framework/capabilities/rate-optimization/ — maturité Crawl/Walk/Run, Commitment Utilization Score, gaspillage, Effective Savings Rate, connexion rightsizing / engagements
- https://www.finops.org/framework/maturity-model/ — repères de couverture ≈ 60 / > 75 / > 80 %
- https://www.finops.org/framework/ — liste des capabilities du domaine Optimize Usage & Cost
- https://learn.microsoft.com/en-us/training/modules/get-started-with-finops/5-finops-phases — Optimize = identifier des opportunités à partir d'Inform
