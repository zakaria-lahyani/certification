# Budgeting — FinOps Certified Practitioner
> Fiche détaillée du sujet « Budgeting » de la mind map de [04 — Quantify Business Value](../04-quantify-business-value.md). Domaine officiel : **Quantify Business Value** (domaine 2 du FinOps Framework ; capability *Budgeting*, ex-*Budget Management*).

## L'essentiel en 5 lignes
- **Définition** : *strategic and ongoing process for setting limits, monitoring, and managing technology spending*, aligné sur les objectifs business ; fixe le **financement approuvé**, suit dépense **et valeur**, ajuste en transparence, rend chaque **centre de coût responsable** ; porté surtout par la **Finance**.
- **Budget ≠ prévision** : le budget est l'**engagement de l'organisation à financer** les propriétaires ; la prévision est la **promesse des propriétaires** de délivrer de la valeur pour cette dépense ; le budget se construit **à partir** des prévisions.
- **Holdback** : réserve détenue par le propriétaire du budget, non affectée, pour changements, dépassements, erreurs de prévision et petites corrections ; elle **diminue** quand les workloads se stabilisent et se **récupère** une fois les risques compris.
- **Cycle** : Crawl **annuel** (tableurs, holdback centralisé à la Finance) → Walk **hybride** → Run **trimestriel glissant** automatisé, avec **seuils d'exécution en temps réel** (alerte, approbation, throttle) **avant** le dépassement.
- **Chiffres** : écart **budget vs réel** acceptable **20 % (Crawl) / 15 % (Walk) / 12 % (Run)** ; KPIs : **Burn Rate** = dépense ÷ période, **BvA** = (Budget − Actual) ÷ Budget, **BvF** = (Budget − Forecast) ÷ Budget.

## Finance commitment (le budget, engagement de financement)
### Définition et contexte
- Le Budgeting établit le financement **approuvé** du travail technologique prévu, suit la dépense **et la valeur** face à ce financement, fait des **ajustements transparents** et rend chaque **centre de coût budgété responsable**.
- Il commence souvent **dans le processus budgétaire IT global** et mûrit avec la complexité du parc.
- Les plateformes rapides (**cloud, IA, data cloud**) poussent vers des **cycles plus courts**, avec plus de souplesse via le **holdback** et les **ajustements hors cycle**.
- **La Finance pilote** ; l'équipe FinOps collabore avec elle pour fixer et faire évoluer la stratégie de budget et de holdback.
- Budgets attribués à des **budget owners**, à plusieurs niveaux ; chaque propriétaire est responsable d'un ou plusieurs systèmes.
- Organisations **réglementées, secteur public, gouvernement** : contraintes de financement et de calendrier supplémentaires.
- Plusieurs approches coexistent souvent selon la catégorie (**R&D**, IT interne, systèmes clients) ; les budgets peuvent se combiner avec des budgets de **main-d'œuvre**, de **licences** ou de **ressources carbone**.
- Glossaire : **Budget** = *« An estimate of revenues and expenses companies plan to spend within a time period »*.

### Budget vs forecast (règle officielle)
| | **Forecast** | **Budget** |
|---|---|---|
| Qui s'engage | Les propriétaires Engineering / Product | L'**organisation** |
| Sur quoi | Délivrer **une valeur donnée** pour **une dépense donnée** | **Financer** ces propriétaires à un certain niveau |
| Fréquence | Quasi temps réel, rolling | Relativement **statique** |
| Lien | Base du budget | Construit à partir des prévisions |

- Le budget doit **soutenir** le travail de l'équipe tout en imposant des **contraintes saines** pour l'ensemble de l'organisation.
- Engineering garde son modèle de prévision à jour ; quand la prévision annonce un dépassement, les personas **travaillent ensemble** pour le résoudre.

### Les 3 blocs d'activités
| Bloc | Contenu |
|---|---|
| **Create technology budgeting strategy** | Niveaux, **%** et facteurs de **holdback** ; durée du **cycle** (annuel, trimestriel…) |
| **Set Budgets** | Budgets qui créent des **contraintes saines** ; comment ils **informent la prévision** |
| **Track and manage budgets** | Seuils d'écart **budget/prévision** et **budget/réel** ; traitement des changements **hors cycle** |

### Entrées et sorties officielles
| Entrées | Sorties |
|---|---|
| **Modèles de prévision** de toutes les parties prenantes ([Forecasting](02-forecasting.md)) | **Stratégie budgétaire** pour les propriétaires P&L et budget |
| Stratégie budgétaire de **Leadership et Finance** (propriétaires, niveaux, paramètres) | **Budgets** de tous les systèmes financés, par propriétaire |
| Stratégie P&L / **centres de coût** venant de l'**Allocation** ([fiche](../03-understand-usage-cost/03-allocation.md)) | **Processus d'ajustement hors cycle** |
| Reporting coût, impact, usage de **Reporting & Analytics** | **Stratégie** et **allocations de holdback** |
| | Allocations aux centres de coût P&L pour **Invoicing & Chargeback** ([fiche](../03-understand-usage-cost/04-showback-chargeback.md)) |

### Personas
| Persona | Rôle |
|---|---|
| **Finance** | Fixe **quand** les prévisions sont dues et leur fréquence ; **consolide** les prévisions fines en budgets ; définit **quotas, budgets et seuils d'exécution** ; rapporte réel vs budget et budget vs réel vs prévision |
| **Leadership** | Gère budgets, prévisions et estimations ; **fixe les seuils d'écart** ; arbitre quand une prévision menace une initiative prioritaire |
| **FinOps Practitioner** | Stratégie budget et holdback avec toutes les personas ; KPIs ; optimisation avec les équipes en risque de dépassement ; collecte estimations et prévisions ; **enregistre dérogations, exceptions et impacts de service** ; reporting budget vs réel vs prévision |
| **Product** | **Priorise la demande** selon l'**affordability** et la valeur ; KPIs produit ; suit les écarts de ses produits |
| **Engineering** | Surveille la dépense qui dépasse ou tend vers le budget ; optimise ; **fait approuver** par les budget owners les changements qui dégradent dépense ou valeur |
| **Procurement** | Surveille budget vs réel pour repérer un dépassement qui touche les **engagements** ou contrats fournisseurs |

## Holdback reserve (la réserve)
### Définition
- Réserve détenue par le **propriétaire du budget**, **non affectée** à un usage précis.
- Couvre : **changements**, **dépassements**, **erreurs de prévision**, **petites corrections** dans la période budgétaire.
- Les organisations matures **réduisent** le holdback et ses règles d'usage, surtout pour les workloads **stables**.
- Environnements cloud **dynamiques** ou en forte croissance : holdback **plus important** ou **plus de niveaux** de propriétaires.
- Un holdback **inutilisé** pourrait financer d'autres priorités : une fois les risques compris, budget owners et Finance le **récupèrent** et le **réaffectent**.
- **Distribuer** budgets et holdbacks aux propriétaires dans l'organisation applique le principe « chacun est responsable de son usage » et **réduit les goulots d'approbation**.

### Exemple de calcul — dimensionner le holdback
Budget trimestriel de la BU « Data » : 900 k€, dont 2 systèmes.

| Système | Prévision trimestrielle | Profil | Holdback |
|---|---|---|---|
| Entrepôt de reporting | 300 k€ | Stable | 5 % → 15 k€ |
| Plateforme IA | 500 k€ | Très dynamique | 15 % → 75 k€ |
| **Total** | **800 k€** | | **90 k€** |

Pas à pas : 300 × 0,05 = 15 ; 500 × 0,15 = 75 ; budget = 800 + 90 = **890 k€**, sous l'enveloppe de 900 k€ (les pourcentages sont un choix de l'organisation, le framework n'en impose pas).

Au trimestre suivant, l'entrepôt a tenu sa prévision à ±2 % : le holdback peut descendre à 3 % (300 × 0,03 = 9 k€), et les 6 k€ libérés sont **réaffectés**.

### Escalade d'un dépassement (5 étapes officielles)
| Étape | Action | Personas |
|---|---|---|
| 1 | Un **rapport de seuil** signale le dépassement attendu | Engineering |
| 2 | Analyse de la cause et **optimisation corrective** | Engineering, Product |
| 3 | Demande au **budget owner** de libérer du **holdback** (si disponible et cause comprise) | Engineering, Product, Budget Owner |
| 4 | Revue par un **propriétaire de niveau supérieur** ou la **Finance**, financement possible depuis un holdback de niveau supérieur | Engineering, Budget Owner, Product, Finance |
| 5 | Le **Leadership** approuve une modification du budget (et en **acte l'impact sur les attentes de performance**) ou refuse et fait corriger | Engineering, Product, Finance, Leadership |

### Favorable vs unfavorable
- **Unfavorable** : dépense **au-dessus** du plan → **action dès la détection**.
- **Favorable** : dépense **en dessous** du plan. Un écart **fortement favorable** n'est **pas souhaitable** non plus : holdback inutilisé, fonds immobilisés, budget mal estimé.
- L'ancienne page Budget Management parlait d'écart favorable comme « *potential benefit* » et d'écart défavorable comme « *risk* ».

## Annual to rolling quarterly (le cycle et la maturité)
| Niveau | Indicateurs (page actuelle) | Écart max budget vs réel |
|---|---|---|
| **Crawl** | **Tableurs** par propriétaire et système ; prévisions transformées **manuellement** en budgets ; analyse d'écart manuelle ou rapports standard ; granularité limitée par l'allocation ; **Engineering absent** ; holdback **centralisé à la Finance**, manuel et ad hoc ; cycle **annuel**, comme les autres budgets IT ; budget fixé à l'approbation et **rapproché après coup** | **20 %** |
| **Walk** | Outils de suivi **structurés** ; modèles de prévision plus complexes ; cadence régulière **non automatisée** ; parties prenantes ont accès aux prévisions et budgets ; le FinOps revoit seuils et tendances ; **quelques budget owners de BU** gèrent le holdback ; processus holdback / dépassement existants mais ni automatisés ni universels ; cycle **hybride** (annuel + plus court pour les systèmes dynamiques) ; **affordability** vérifiée à la **gate de priorisation** | **15 %** |
| **Run** | Suivi **distribué** et outillé ; **politique globale de métadonnées d'allocation** ; prévisions agrégeant de nombreux modèles et métriques ; budgets alignés sur **allocation et chargeback** ; visibilité fine (BU, centre de coût, équipe, produit, service) ; **source unique de vérité** temps réel ; échanges **automatiques** entre prévision, budget et comptabilité ; **plusieurs** owners gèrent le holdback ; processus holdback / dépassement **automatisés et obligatoires** ; cycle **court (trimestriel glissant)** automatisé ; **seuils d'exécution en temps réel** | **12 %** |

- **Cycles plus courts** et seuils plus larges : ajuster plus souvent, libérer le holdback inutilisé, repérer tôt les problèmes de prévision.
- **Cycles fréquents** particulièrement utiles pour les **investissements IA**, plus rapides et soumis plus souvent que les projets classiques (financement par paliers, *incremental budgeting*).
- Une organisation stable a besoin de **moins d'ajustements** et peut **réduire le holdback** à chaque cycle.

## Live thresholds before overage (Shift Left)
- **Shift Left** : le budget devient une **donnée d'entrée de la conception**, pas seulement une ligne de suivi.
  - Crawl : budget fixé à l'approbation, **rapproché du réel chaque mois**.
  - Walk : contrôle d'**affordability** à la gate de priorisation, **avant** d'engager le financement.
  - Run : des **seuils d'exécution en temps réel** déclenchent une réponse définie (**alerte**, **gate d'approbation** ou **throttle**) **avant** le dépassement.
- Les seuils doivent laisser une **marge** pour le **délai des données de facturation** et l'intervalle d'évaluation des alertes ; chaque seuil a un **propriétaire** et un **délai de réponse**.
- Les limites de dépense exigent des contrôles documentés d'**approbation, throttling ou arrêt**, avec vérification de l'**impact de service** et des réponses **testées**.

### Exemple de calcul — placer un seuil avec marge
Budget mensuel 120 k€ ; dépense moyenne 4 k€/jour ; données de facturation disponibles avec **2 jours** de retard (hypothèse de l'exemple) ; délai de réponse du propriétaire : 1 jour.
1. Dépense « invisible » au moment de l'alerte : 2 jours × 4 k€ = 8 k€.
2. Dépense pendant la réponse : 1 jour × 4 k€ = 4 k€.
3. Marge nécessaire = 8 + 4 = 12 k€.
4. Seuil d'action = 120 − 12 = **108 k€** observés, soit **90 %** du budget. Un seuil à 100 % déclencherait **après** le dépassement réel.

## Variance 20 15 12 (KPIs et calculs)
### Les KPIs
| KPI | Formule | Lecture |
|---|---|---|
| **CSP Cloud Budget Burn Rate** | Dépense cloud réelle ÷ période | Plus élevé = usage en plus ou coûts imprévus ; plus bas = efficacité ou économies ; succès = rythme **aligné** sur le budget |
| **% Variance Budgeted vs Actual** (KPI Library) | (Budget − Actual) ÷ Budget | Négatif = **défavorable** |
| **% Variance Budgeted vs Forecasted** | (Budgeted effective cost − Forecasted effective cost) ÷ Budgeted effective cost | Montre si le budget initial colle aux prévisions récentes ; **anticipe** un dépassement |
| **CSP Cloud Carbon Budget Burn Rate** | Émissions cloud allouées ÷ période | Même logique que le burn rate en coût |

- Le **%** est recommandé plutôt que le montant brut ; chaque organisation décide de l'écart acceptable (la page Budgeting fournit 20/15/12 comme repères de maturité).
- Le BvF compare des coûts **effectifs** : la prévision doit intégrer la consommation passée et les changements d'usage ou de taux (**commitment discounts**).
- Glossaire : **Budget vs Actual (BvA)** = reporting qui compare le réel au budget ou à la prévision pour suivre les tendances.

### Exemple pas à pas — un trimestre
Budget 500 000 $, prévision mise à jour 540 000 $, réel 570 000 $ sur 90 jours.
1. **BvA** = (500 000 − 570 000) ÷ 500 000 = −70 000 ÷ 500 000 = **−14 %** (défavorable).
2. Maturité : |14 %| ≤ 15 % → **Walk** respecté ; > 12 % → **Run** non respecté.
3. **BvF** = (500 000 − 540 000) ÷ 500 000 = **−8 %** : la prévision annonçait déjà le dépassement → il fallait lancer l'**escalade** (holdback) **avant**.
4. **Burn rate** = 570 000 ÷ 90 = **6 333 $/jour**, contre 500 000 ÷ 90 = 5 556 $/jour budgétés.
5. Piège : 70 000 ÷ 570 000 = 12,3 % (division par le réel) → formule **fausse**.

### Exemple pas à pas — un semestre
| Mois | Budget | Réel | BvA mensuel |
|---|---|---|---|
| Janv. | 110 | 100 | (110 − 100) ÷ 110 = +9,1 % |
| Févr. | 110 | 108 | +1,8 % |
| Mars | 115 | 115 | 0 % |
| Avr. | 115 | 124 | −7,8 % |
| Mai | 120 | 132 | −10,0 % |
| Juin | 120 | 140 | **−16,7 %** |

- Cumul : budget 690 k€, réel 719 k€ → (690 − 719) ÷ 690 = **−4,2 %** (dans le seuil Run sur le semestre).
- Juin seul : 16,7 % > 15 % → seulement **Crawl**. La **tendance** des derniers mois est le vrai signal.
- Burn rate moyen = 719 ÷ 6 = **119,8 k€/mois**, contre 115 k€ de budget moyen (690 ÷ 6).

### Les autres chiffres à ne pas confondre
| Source | Chiffre |
|---|---|
| Budgeting actuel : budget vs réel | **20 / 15 / 12 %** |
| Ancienne page Budget Management | Run = organisations restant dans les **5 %** du budget |
| Ancienne page Forecasting : prévision vs réel | 20 / 15 / 12 % |
| Maturity Model (exemples) : prévision vs réel | < 20 / < 10 / < 5 % |

## Tableaux de comparaison / de décision
| Situation | Réponse attendue |
|---|---|
| Dépassement prévu après analyse et optimisation | Demander le **holdback** au budget owner |
| Holdback inutilisé depuis 3 cycles sur un workload stable | **Réduire** et **réaffecter** |
| Dépense fortement sous le budget | Pas idéal : revoir l'estimation, libérer les fonds |
| Besoin d'agir **avant** le dépassement | Seuils temps réel (alerte, approbation, throttle) = **Run** |
| Vérifier qu'un projet est finançable avant engagement | **Affordability** à la gate de priorisation = **Walk** |
| Investissement IA à fort rythme | Cycles **courts**, financement **par paliers** |

| | Crawl | Walk | Run |
|---|---|---|---|
| Outil | Tableur | Outils structurés | Outillage distribué, automatisé |
| Cycle | Annuel | Hybride | Trimestriel glissant |
| Holdback | Centralisé Finance | Quelques owners de BU | Plusieurs owners, automatisé |
| Engineering | Absent | Associé | Intégré, seuils temps réel |
| Écart budget/réel | ≤ 20 % | ≤ 15 % | ≤ 12 % |

## Pièges d'examen
- « Budget et prévision, c'est pareil » → **faux** : engagement de financement vs promesse de valeur.
- « Un écart favorable est toujours bon » → **faux** : fortement favorable = fonds immobilisés, budget mal estimé.
- « Le budget annuel fixe est la cible » → **faux** : Run = **trimestriel glissant**.
- « En Run, on rapproche budget et réel en fin de mois » → **faux** : seuils temps réel **avant** le dépassement.
- « Le seuil d'alerte doit être à 100 % du budget » → **faux** : laisser une marge pour le **délai de facturation**.
- Sauter des étapes d'escalade (aller directement au Leadership) → **faux** : holdback du budget owner d'abord.
- « Le holdback est géré par la Finance en Run » → **faux** : centralisé à la Finance = **Crawl** ; distribué en Run.
- « C'est Engineering qui compile les budgets » → **faux** : la **Finance**.
- Diviser par le réel → **faux** : (Budget − Actual) ÷ **Budget**.
- Confondre 20/15/12 (Budgeting, budget vs réel) et < 20/< 10/< 5 (Maturity Model, prévision vs réel).

## Questions flash
1. Qui pilote principalement le Budgeting ?
<details><summary>Réponse</summary>

La **Finance**, avec l'équipe FinOps pour la stratégie de budget et de holdback.
</details>

2. Différence officielle entre budget et prévision ?
<details><summary>Réponse</summary>

Budget = engagement de l'organisation à **financer** les propriétaires ; prévision = promesse des propriétaires de **délivrer une valeur** pour une dépense donnée.
</details>

3. À quoi sert le holdback ?
<details><summary>Réponse</summary>

Réserve non affectée du budget owner pour changements, dépassements, erreurs de prévision et petites corrections ; à réduire quand ça se stabilise et à récupérer si inutilisée.
</details>

4. Étape d'escalade après l'analyse et l'optimisation ?
<details><summary>Réponse</summary>

Demander au **budget owner** de libérer du **holdback**.
</details>

5. Écart max budget vs réel par niveau ?
<details><summary>Réponse</summary>

**20 % (Crawl), 15 % (Walk), 12 % (Run)**.
</details>

6. Budget 200 k€, réel 228 k€ : BvA et niveau atteint ?
<details><summary>Réponse</summary>

(200 − 228) ÷ 200 = **−14 %** → Walk (≤ 15 %), pas Run (> 12 %).
</details>

7. Quel cycle budgétaire caractérise le Run ?
<details><summary>Réponse</summary>

**Trimestriel glissant**, automatisé.
</details>

8. Quelles réponses un seuil d'exécution temps réel peut-il déclencher ?
<details><summary>Réponse</summary>

**Alerte**, **gate d'approbation** ou **throttle**, avant le dépassement.
</details>

9. Formule du CSP Cloud Budget Burn Rate ?
<details><summary>Réponse</summary>

Dépense cloud réelle ÷ période.
</details>

10. Vers quelle capability le Budgeting envoie-t-il les allocations par centre de coût ?
<details><summary>Réponse</summary>

**Invoicing & Chargeback**.
</details>

## Sources
- https://www.finops.org/framework/capabilities/budgeting/ — définition, budget vs forecast, holdback, escalade, favorable / unfavorable, Shift Left, maturité 20/15/12, personas, KPIs, entrées / sorties
- https://www.finops.org/kpi/percentage-variance-of-budgeted-vs-actual-csp-cloud-spend/ — formule BvA
- https://www.finops.org/kpi/percentage-variance-of-budgeted-vs-forecasted-csp-cloud-spend/ — formule BvF
- https://www.finops.org/kpi/csp-cloud-budget-burn-rate/ — burn rate
- https://www.finops.org/framework/previous-capabilities/budget-management/ — ancienne version (Run dans les 5 %)
- https://www.finops.org/framework/maturity-model/ — exemples < 20 / < 10 / < 5 %
- https://www.finops.org/assets/terminology/ — Budget, Budget vs Actual
