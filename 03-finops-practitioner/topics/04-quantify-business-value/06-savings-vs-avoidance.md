# Savings vs Avoidance — FinOps Certified Practitioner
> Fiche détaillée du sujet « Savings vs Avoidance » de la mind map de [04 — Quantify Business Value](../04-quantify-business-value.md). Domaine officiel : **Quantify Business Value** (domaine 2 du FinOps Framework ; capability *KPIs & Benchmarking*, avec des liens vers *Planning & Estimating*, *Usage Optimization*, *Rate Optimization* et *Anomaly Management*).

## L'essentiel en 5 lignes
- **Savings / run rate reduction** : baisse de la dépense **existante** (le *run rate*) suite à une **action directe** (rightsizing, arrêt, décommissionnement, achat de remises) ; glossaire : *« Run rate reduction is the amount reduced due to a direct action taken »* ; elle se **voit sur la facture**.
- **Cost avoidance** : *« an action taken to avoid spending in the future »* ; dépense future évitée, **not a reduction from the existing run rate** ; elle **n'apparaît pas** sur la facture et ne baisse pas le niveau de dépense actuel.
- **Nuance du glossaire** : le mot **savings** devrait désigner la dépense **inférieure au budget** fixé par la Finance ; à l'examen, « savings » ≈ réduction du run rate, opposée à l'avoidance.
- **Avoidance crédible** = 5 exigences : **baseline contrefactuelle documentée**, hypothèses de **demande et de service** cohérentes, **preuve de l'intervention**, **horizon de temps**, **validation après action** ; Crawl = sans baseline, Walk = baseline **avant** de créditer, Run = baseline **validée** face aux résultats.
- **Mesures chiffrées** : savings de taux = ListCost / ContractedCost / **EffectiveCost** (FOCUS) ; **Effective Savings Rate** = 1 − (dépense avec remises ÷ équivalent on-demand) ; **Anomaly-Detected Cost Avoidance** = coût de la dépense imprévue corrigeable × jours projetés.

## Pourquoi cette distinction compte
- Le domaine Quantify Business Value doit **prouver la valeur** créée : si l'on additionne savings et avoidance sans distinction, la Finance ne retrouve pas l'effet dans la facture ni dans le budget, et la **crédibilité** de la pratique FinOps s'effondre.
- Le **Practitioner** a pour rôle explicite, dans plusieurs capabilities (Planning & Estimating, Forecasting, KPIs & Benchmarking, Unit Economics), de **séparer avoidance, savings et cost reduction** et de **comparer l'évitement projeté aux résultats observés**.
- **Shift Left** (page KPIs & Benchmarking) : définir la **baseline contrefactuelle avant l'intervention**, plutôt que de justifier un chiffre après coup.

### Vocabulaire
| Terme | Définition | Se voit sur la facture ? |
|---|---|---|
| **Run rate** | Niveau de dépense **courant** (ex. par mois), projeté dans le temps | — |
| **Run rate reduction** | Montant réduit **suite à une action directe** (glossaire) | **Oui** : la facture baisse |
| **Savings** (glossaire) | Dépense **inférieure au budget** fixé par la Finance | Oui, par comparaison au budget |
| **Cost reduction** | Baisse effective de la dépense ; le Practitioner la sépare des savings et de l'avoidance dans ses rapports | Oui |
| **Cost avoidance** | Action pour **éviter une dépense future** ; ne baisse pas le niveau actuel | **Non** : la dépense évitée n'a jamais existé |
| **Counterfactual baseline** | Ce qui se serait passé **sans** l'intervention | — |

## Savings cut run rate (les économies)
### Ce qui compte comme savings
| Action | Capability d'origine | Pourquoi c'est du savings |
|---|---|---|
| **Rightsizing** d'une VM ou d'un cluster existant | Usage Optimization ([fiche](../05-optimize-usage-cost/02-usage-optimization.md)) | La dépense existante baisse |
| **Arrêt** / planification des ressources hors heures | Usage Optimization | Idem |
| **Décommissionnement** d'un environnement inutilisé | Usage Optimization | Idem |
| **Achat d'un commitment discount** sur un usage stable existant | Rate Optimization ([fiche](../05-optimize-usage-cost/03-rate-optimization.md)) | Le taux payé sur une dépense existante baisse |
| Renégociation d'un contrat SaaS **en cours** | Licensing & SaaS ([fiche](../05-optimize-usage-cost/04-licensing-saas.md)) | Le montant récurrent baisse |

### Exemple pas à pas — run rate reduction (usage)
Cluster existant : 20 000 €/mois. Après rightsizing : 14 000 €/mois.
1. Réduction mensuelle = 20 000 − 14 000 = **6 000 €/mois**.
2. En % du run rate = 6 000 ÷ 20 000 = **30 %**.
3. Effet sur l'exercice si l'action a lieu au début du mois 4 : 6 000 × 9 mois = **54 000 €** dans l'exercice ; « **annualisé** » (12 mois) = 72 000 €. Ne pas présenter l'annualisé comme l'effet de l'exercice.
4. Vérification : la facture de la ligne passe effectivement de 20 k€ à ~14 k€ en EffectiveCost.

Exemple QCM : VM sur-dimensionnées, 100 $/jour → 40 $/jour : réduction = 60 $/jour, soit 60 × 30 = 1 800 $/mois, (100 − 40) ÷ 100 = **60 %** du run rate.

### Exemple pas à pas — savings de taux (rate)
Usage stable de 10 000 h/mois à 0,40 €/h on-demand = 4 000 € ; un engagement de 1 an ramène le taux effectif à 0,28 €/h.
1. Nouveau coût = 10 000 × 0,28 = **2 800 €/mois**.
2. Savings = 4 000 − 2 800 = **1 200 €/mois** (30 %).
3. **Effective Savings Rate** (option 2) = 1 − (2 800 ÷ 4 000) = 1 − 0,70 = **30 %**.
4. Si l'engagement est sous-utilisé à 90 % (1 000 h d'engagement non utilisées, payées quand même), l'ESR **baisse** : la page Rate Optimization rappelle que la sous-utilisation dégrade l'ESR.

### Effective Savings Rate (KPI Library)
- *« Return on investment metric of all commitment discounts »*.
- Option 1 : (savings des remises d'engagement − coût pour les obtenir) ÷ dépense compute **équivalente on-demand**.
- Option 2 : **1 − (dépense réelle avec remises ÷ dépense équivalente au tarif on-demand)**.

### Mesurer les savings dans FOCUS
| Comparaison (spec FOCUS, *Cost Comparison*) | Ce qu'elle isole |
|---|---|
| **ListCost** vs **ContractedCost** | Savings des **remises négociées** |
| **ContractedCost** vs **EffectiveCost** | Savings des **commitment discounts** |
| **ListCost** vs **EffectiveCost** | Savings **totales combinées** |

- Formules de l'exemple de la spec : remise contractuelle = (1 − ContractedCost ÷ ListCost) × 100 ; remise effective = (1 − EffectiveCost ÷ ListCost) × 100.
- **BilledCost** = vue **trésorerie** (facturé) ; **EffectiveCost** = vue **amortie** (achats d'engagement étalés). Les deux divergent quand le paiement n'a pas lieu au moment de la consommation.
- Version : la spec **v1.4** contient la section *Cost Comparison* ; le site indique **v1.5** comme dernière version ([fiche FOCUS](../03-understand-usage-cost/02-focus.md)).

**Exemple pas à pas FOCUS** (somme des lignes d'usage d'un service sur un mois) : ListCost 50 000 €, ContractedCost 45 000 €, EffectiveCost 36 000 €.
1. Remises négociées = 50 000 − 45 000 = **5 000 €** → (1 − 45 000 ÷ 50 000) × 100 = **10 %**.
2. Commitment discounts = 45 000 − 36 000 = **9 000 €**.
3. Total = 50 000 − 36 000 = **14 000 €** → (1 − 36 000 ÷ 50 000) × 100 = **28 %**.
4. Vérification : 5 000 + 9 000 = 14 000.

## Avoidance prevents future spend (l'évitement)
### Ce qui compte comme avoidance
| Action | Pourquoi c'est de l'avoidance |
|---|---|
| Mettre à jour un logiciel vieillissant pour **éviter les frais de support étendu** (exemple du glossaire) | La dépense future n'arrive jamais |
| Choisir, **avant le lancement**, un tier de stockage froid (estimation 10 k€ → 6 k€) | La dépense estimée n'a jamais existé ([Planning & Estimating](01-planning-estimating.md)) |
| Détecter et corriger une **anomalie** avant qu'elle ne coûte ([Anomaly Management](../03-understand-usage-cost/06-anomaly-management.md)) | Dépense projetée évitée |
| Retenir une architecture moins chère qu'une alternative lors d'une revue de conception | Contrefactuel = l'alternative |
| Bloquer par une **politique** le déploiement d'instances non approuvées | Dépense qui aurait eu lieu |

### Les 5 exigences d'une revendication crédible (page KPIs & Benchmarking)
1. **Baseline contrefactuelle documentée** : quelle dépense **sans** l'intervention ?
2. **Hypothèses de demande et de service cohérentes** : même volume, même niveau de service dans les deux scénarios.
3. **Preuve de l'intervention** : ticket, changement IaC, date.
4. **Horizon de temps défini** : on n'évite pas « pour toujours ».
5. **Validation après action** : comparer le projeté au **réel** observé.

### Exemple pas à pas — anomalie
KPI **Anomaly-Detected Cost Avoidance** = coût de la dépense imprévue et corrigeable × **jours projetés** pendant lesquels l'anomalie aurait continué sans correction (lecture : coût **journalier** × jours ; la page ne donne pas d'exemple, interprétation à vérifier).
- Une fuite de logs coûte 1 500 €/jour de plus ; détectée et corrigée en 2 jours ; sans correction, elle aurait duré jusqu'à la fin du mois, soit 10 jours de plus.
1. Coût réellement subi (pas évité) = 2 × 1 500 = **3 000 €**.
2. Avoidance = 1 500 × 10 = **15 000 €**, avec pour baseline « la fuite continue jusqu'à la clôture du mois ».
3. Horizon : fin du mois (pas d'extrapolation sur 12 mois sans justification).
4. KPI voisin : **Total Unpredicted Variance of Spend** = coût effectif total des anomalies − dépense prévue des services concernés.

### Exemple pas à pas — revue de conception et validation (Walk → Run)
Baseline documentée **avant** décision : scénario B à 35 900 €/mois ; scénario retenu C estimé à 32 000 €/mois ; horizon 12 mois ; même volume.
1. Avoidance **projetée** = (35 900 − 32 000) × 12 = 3 900 × 12 = **46 800 €**.
2. Après 6 mois, C coûte en réalité 33 500 €/mois en moyenne, à volume conforme.
3. Avoidance **validée** sur 6 mois = (35 900 − 33 500) × 6 = 2 400 × 6 = **14 400 €** (au lieu des 3 900 × 6 = 23 400 € projetés).
4. Écart de projection = (23 400 − 14 400) ÷ 23 400 = **38 %** → réinjecté dans les standards d'estimation (Run).
5. Si le volume réel a doublé, l'hypothèse de demande n'est plus cohérente : il faut **recalculer** la baseline au volume réel avant de comparer.

### Maturité (page KPIs & Benchmarking)
| Niveau | Traitement de l'avoidance |
|---|---|
| **Crawl** | Avoidance **affirmée sans baseline** ni contrefactuel documentés |
| **Walk** | **Baseline et contrefactuel documentés avant** de créditer l'avoidance |
| **Run** | Baselines et contrefactuels **validés face aux résultats** après action, comme étape standard ; l'écart nourrit les standards d'**estimation** et les **contrôles** |

### Qui fait quoi
| Persona | Rôle |
|---|---|
| **FinOps Practitioner** | Capture **baseline, intervention et preuve de résultat** ; sépare avoidance, savings et cost reduction ; compare l'évitement projeté au réel |
| **Product** | Capture baseline, intervention et résultat pour ses métriques (notamment IA) |
| **Finance** | Valide les hypothèses, rapproche les sources ; reflète les savings attendus dans les **plans financiers** (page Usage Optimization) |
| **Engineering** | Fournit la preuve technique de l'intervention et la télémétrie |
| **Leadership** | Utilise ces chiffres pour communiquer la **valeur business** du FinOps |

## Doubles comptes et rapports
- La page **Rate Optimization** avertit que des recommandations d'**usage** et de **taux** qui se chevauchent peuvent **compter deux fois** l'avoidance potentielle.
- **Exemple** : une VM à 1 000 €/mois ; rightsizing proposé −50 % ; engagement proposé −30 %.
  1. Addition naïve : 500 + 300 = 800 € → **faux**.
  2. Séquence correcte : rightsizing d'abord → 500 € ; engagement sur le reste → 500 × 0,30 = 150 €.
  3. Total réel = 500 + 150 = **650 €** (soit 1 000 → 350 €).
- Ne pas recompter la même action chaque mois comme une « nouvelle » économie : la réduction du run rate est **acquise une fois**, puis se **constate** dans la tendance.
- Présenter dans le reporting **trois colonnes séparées** : savings / run rate reduction (vérifiables sur la facture), **avoidance validée**, avoidance projetée (non encore validée).
- **COIN** (Usage Optimization) : COIN Score = [1 − (Total Savings Opportunity ÷ Total Cost)] × 100 → mesure d'**opportunités** restantes, pas de savings réalisés. Ex. : opportunités 30 k€ sur 200 k€ → [1 − 0,15] × 100 = **85**.

### Exemple — « savings » au sens du glossaire (par rapport au budget)
Budget trimestriel de l'équipe : 300 k€ ; dépense réelle : 276 k€.
1. Sous-consommation = 300 − 276 = **24 k€**.
2. BvA = (300 − 276) ÷ 300 = **+8 %** (favorable).
3. Au sens strict du glossaire, ces 24 k€ sont des **savings** (dépense sous le budget fixé par la Finance). Mais ils peuvent venir d'un **projet décalé** et non d'une action d'optimisation : le rapport doit dire **pourquoi** (optimisation réelle, retard, erreur de prévision), et un écart fortement favorable fait **récupérer le holdback** ([Budgeting](03-budgeting.md)).

### Rapport mensuel type
| Ligne | Montant du mois | Statut | Preuve |
|---|---|---|---|
| Rightsizing cluster Databricks | 6 000 € | Run rate reduction **constatée** | Facture avant / après (EffectiveCost) |
| Engagement 1 an sur compute stable | 1 200 € | Savings de taux **constatées** | ContractedCost − EffectiveCost |
| Anomalie de logs corrigée | 15 000 € | Avoidance **validée** | Baseline documentée, ticket, horizon fin de mois |
| Choix d'architecture C au lieu de B | 3 900 € | Avoidance **projetée** | Baseline B documentée avant décision ; validation à 6 mois |
| **Total vérifiable sur la facture** | **7 200 €** | | 6 000 + 1 200 |
| **Total avoidance (validée + projetée)** | **18 900 €** | Présenté **à part** | 15 000 + 3 900 |

## Tableaux de comparaison / de décision
| Critère | **Savings / run rate reduction** | **Cost avoidance** |
|---|---|---|
| Porte sur | Dépense **existante** | Dépense **future** |
| Visible sur la facture | **Oui** | **Non** |
| Preuve | Facture avant / après | **Baseline contrefactuelle** + validation |
| Exemples | Rightsizing, arrêt, décommissionnement, achat de remises | Mise à jour avant support étendu, choix de conception, anomalie corrigée |
| Effet sur le budget | Peut libérer du budget | Empêche un dépassement futur |
| KPI typique | Effective Savings Rate, % réduction du run rate | Anomaly-Detected Cost Avoidance |

| Énoncé | Classement |
|---|---|
| Cluster existant 20 k€ → 14 k€/mois | **Savings** |
| Avant lancement, tier froid : estimation 10 k€ → 6 k€ | **Avoidance** |
| Commitment discount sur usage stable existant : −8 k€/mois | **Savings** |
| Anomalie corrigée en 2 jours, aurait coûté 15 k€ | **Avoidance** |
| Mise à jour logicielle évitant le support étendu | **Avoidance** |
| Suppression d'un environnement de dev inutilisé | **Savings** |
| Dépense trimestrielle 40 k€ sous le budget | **Savings** au sens du glossaire (sous le budget) — mais écart **fortement favorable** à examiner ([Budgeting](03-budgeting.md)) |

## Pièges d'examen
- « Compter l'avoidance comme des savings » → **faux** : l'avoidance ne réduit pas le run rate existant.
- « Une facture en baisse prouve une avoidance » → **faux** : une facture en baisse traduit une **réduction du run rate** (savings).
- « Un achat de commitment discount, c'est de l'avoidance » → **faux** dans le framework : c'est une réduction du run rate sur une dépense existante (savings / rate optimization).
- « En Walk, on peut créditer une avoidance puis documenter la baseline » → **faux** : baseline **avant**.
- « Additionner les gains de rightsizing et d'engagement sur la même ressource » → **double compte**.
- « Annualiser une économie pour l'exercice en cours » → **faux** si l'action a eu lieu en cours d'année.
- « Le Procurement est garant de la mesure de l'avoidance » → **faux** : c'est le Practitioner qui capture baseline et preuves.
- « Une baseline reste valable même si la demande double » → **faux** : hypothèses de demande **cohérentes** exigées.
- « Le COIN mesure les économies réalisées » → **faux** : il mesure l'opportunité restante.

## Questions flash
1. Définition de la cost avoidance (glossaire) ?
<details><summary>Réponse</summary>

*An action taken to avoid spending in the future* ; elle ne réduit pas le niveau de dépense actuel.
</details>

2. Définition de la run rate reduction ?
<details><summary>Réponse</summary>

Le montant réduit **suite à une action directe** sur la dépense existante.
</details>

3. Selon le glossaire, à quoi devrait se référer le mot « savings » ?
<details><summary>Réponse</summary>

À la dépense **inférieure au budget** fixé par la Finance.
</details>

4. Les 5 exigences d'une avoidance crédible ?
<details><summary>Réponse</summary>

Baseline contrefactuelle documentée, hypothèses de demande et de service cohérentes, preuve de l'intervention, horizon de temps, validation après action.
</details>

5. Mettre à jour un logiciel pour éviter des frais de support étendu : savings ou avoidance ?
<details><summary>Réponse</summary>

**Avoidance** (exemple du glossaire).
</details>

6. Achat d'une réservation sur un usage stable existant : savings ou avoidance ?
<details><summary>Réponse</summary>

**Savings** (réduction du run rate par rate optimization).
</details>

7. Anomalie à 800 €/jour corrigée, qui aurait duré 12 jours de plus : avoidance ?
<details><summary>Réponse</summary>

800 × 12 = **9 600 €** (Anomaly-Detected Cost Avoidance), avec cette baseline documentée.
</details>

8. Dépense avec remises 7 000 €, équivalent on-demand 10 000 € : Effective Savings Rate ?
<details><summary>Réponse</summary>

1 − 7 000 ÷ 10 000 = **30 %**.
</details>

9. Quelle comparaison FOCUS isole les savings des commitment discounts ?
<details><summary>Réponse</summary>

**ContractedCost vs EffectiveCost**.
</details>

10. Quel niveau de maturité valide les baselines face aux résultats après action ?
<details><summary>Réponse</summary>

**Run** (Walk documente la baseline avant ; Crawl n'en a pas).
</details>

## Sources
- https://www.finops.org/assets/terminology/ — Cost Avoidance, Savings, Run Rate Reduction
- https://www.finops.org/framework/capabilities/kpis-benchmarking/ — Shift Left, avoidance vs run rate, 5 exigences, maturité de l'avoidance
- https://www.finops.org/framework/capabilities/planning-estimating/ — comparer l'évitement projeté aux résultats, séparer avoidance, savings et cost reduction
- https://www.finops.org/kpi/anomaly-detected-cost-avoidance/ — formule Anomaly-Detected Cost Avoidance
- https://www.finops.org/kpi/total-unpredicted-variance-of-spend/ — Total Unpredicted Variance of Spend
- https://www.finops.org/kpi/effective-savings-rate-percentage/ — Effective Savings Rate
- https://www.finops.org/framework/capabilities/rate-optimization/ — sous-utilisation et ESR, risque de double compte de l'avoidance
- https://www.finops.org/framework/capabilities/usage-optimization/ — savings, cost avoidance, COIN
- https://focus.finops.org/docs/specification/v1-4/features/cost-comparison/ — ListCost / ContractedCost / EffectiveCost, BilledCost vs EffectiveCost
