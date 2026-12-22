# Les métriques des engagements — FinOps Certified Engineer
> Fiche détaillée du sujet « Métriques » de la mind map de [03 — Optimiser le tarif](../03-optimisation-tarif.md). Domaine officiel : **Optimizations** (thème du cours, côté tarif) ; capability **Rate Optimization** du domaine *Optimize Usage & Cost* ; calculs utiles aussi pour **Data-Driven Decision Making**.

## L'essentiel en 5 lignes
- **Principe** : la remise affichée est un plafond ; l'économie réelle dépend aussi de la **couverture** et de l'**utilisation**, que l'ESR combine.
- **Coverage** = usage éligible couvert ÷ usage éligible (côté usage) ; **utilization** = engagement consommé ÷ engagement acheté ; **waste** = 1 − utilization.
- **ESR** = 1 − dépense réelle ÷ dépense on-demand (Framework) ; officiel FOCUS : (`ContractedCost` − `EffectiveCost`) ÷ `ContractedCost`. Toujours inférieur à la remise.
- Rentable si **U > 1 − d** ; break-even = durée × (1 − d) ÷ U ; repères : utilisation ~**80 %**, break-even **< 9 mois**, ROI **> 10 %**.
- **Facturé ou amorti** : le facturé montre le paiement (upfront le mois d'achat), l'amorti étale le coût sur le terme ; FOCUS `BilledCost` vs `EffectiveCost`.

## Les KPIs officiels du Framework

| KPI (Framework) | Formule |
|---|---|
| *Commitment Utilization Score* | (Used Commitment ÷ Total Commitment) × 100 |
| *Consumption versus Commitment* | Actual Consumption Units ÷ Committed Units |
| *Effective Savings Rate*, option 1 | (CB Discount Savings − Cost to achieve CB Discount Savings) ÷ Compute On-Demand Equivalent Spend |
| *Effective Savings Rate*, option 2 | 1 − (Actual Spend with Discounts ÷ Equivalent Spend at On Demand Rate) |
| *Percentage of Commitment Discount Waste* | (Cost of Commitment Discount unused ÷ total cost Commitment Discount) × 100 |

Les deux options de l'ESR donnent le même résultat si l'on prend « savings » = valeur ODE de l'usage couvert et « cost to achieve » = coût total des engagements (vide compris) : (couvert − coût) ÷ ODE = 1 − (coût + on-demand restant) ÷ ODE.

## Coverage : la part d'usage remisée
### Définition
*« The percentage of eligible workloads that were covered by active commitments during the specified period »* (page ESR de la FinOps Foundation). Question posée : **quelle part de mon usage paie le tarif réduit ?**

### Unité de mesure

| Type d'engagement | Mesure de la couverture |
|---|---|
| Resource-based | En **heures** (ou unités normalisées) couvertes ÷ heures éligibles |
| Spend-based | En **dollars équivalent on-demand (ODE)** couverts ÷ ODE éligible |
| Portefeuille mixte | Toujours en **ODE** pour pouvoir additionner |

- Piège classique : calculer la couverture d'un savings plan avec le **montant engagé** (dollars remisés). 14 $/h de SP à 30 % couvrent 20 $/h ODE ; sur 25 $/h d'usage, coverage = 20 ÷ 25 = **80 %**, pas 14 ÷ 25 = 56 %.
- Seul l'usage **éligible** entre au dénominateur (un savings plan compute ne couvre ni le stockage ni le réseau).

### Coverage n'est pas un objectif en soi
100 % de couverture signifie qu'on a couvert les pics : le vide le reste du temps fait baisser l'ESR. La cible se fixe **par couche** (le plancher stable presque entièrement, les pics pas du tout), voir [Portefeuille](04-portefeuille.md).

## Utilization : la part d'engagement consommée
### Définition
*« The percentage of active commitments utilized during the specified period »*. Question posée : **est-ce que je consomme ce que j'ai payé ?**

- Resource-based : heures consommées ÷ heures achetées (FOCUS : `CommitmentDiscountQuantity` en `Hours`).
- Spend-based : dollars d'engagement consommés ÷ dollars engagés (FOCUS : `CommitmentDiscountUnit` en devise).
- Granularité **horaire** : une moyenne journalière masque le vide. Exemple : engagement 100 unités/h ; usage 120 pendant 12 h et 80 pendant 12 h ; moyenne 100, mais utilisation réelle = (12 × 100 + 12 × 80) ÷ 2 400 = **90 %**.

### Utilisation de rentabilité : 1 − d
Un engagement à remise *d* coûte (1 − d) × capacité ODE. Il rapporte U × capacité ODE. Il est rentable si **U > 1 − d**.

| Remise d | Utilisation minimale |
|---|---|
| 20 % | 80 % |
| 30 % | 70 % |
| 40 % | 60 % |
| 56 % | 44 % |
| 72 % | 28 % |

Plus la remise est forte, plus on tolère de vide : c'est pourquoi un 3 ans très remisé peut rester rentable malgré un rightsizing.

## Waste : le coût du vide (vacancy)
- **Waste %** = coût inutilisé ÷ coût total de l'engagement × 100 = **1 − utilization**.
- **Waste $** = (1 − U) × coût de l'engagement. Le paper *Commitment Discounts Overview* donne le risque maximal : $/h engagé × nombre total d'heures du terme.
- Le Framework attend une détection de la vacancy **au jour près** et une alerte avant qu'elle ne s'installe.

## ESR : le rendement réel des engagements
### Formules

| Forme | Formule | Source |
|---|---|---|
| Simplifiée | Économies générées ÷ dépense ODE | FinOps Foundation (page ESR) |
| Framework | 1 − (dépense réelle ÷ dépense ODE) | Rate Optimization |
| Décomposée (approximation) | Utilization × Coverage × Discount | FinOps Foundation (page ESR) |
| **Exacte** (dérivée ici) | **Coverage × (1 − (1 − d) ÷ U)** | Calcul : coût = (1 − d) × K + (E − U × K), avec K = capacité ODE, E = ODE éligible |
| **Officielle FOCUS** (référence de ces fiches) | (`ContractedCost` − `EffectiveCost`) ÷ `ContractedCost` | Use case FOCUS *Determine Effective Savings Rate by Service* : *« a KPI to track the efficiency of using commitment-based discounts »* |

- La forme décomposée **surestime** quand l'utilisation est inférieure à 100 % : elle ne retranche pas le coût du vide. Exemple ci-dessous : 0,9 × 0,72 × 0,30 = 19,4 % contre **16 %** réels.
- ESR **négatif** = on paie plus qu'en on-demand : sur-engagement ou engagements sous-utilisés.
- L'ESR fluctue **chaque jour** ; il dépend des choix d'ingénierie (région, famille, OS, volatilité de la charge, type d'instrument).

### ESR officiel ou taux d'économie total : la base change tout
- **ESR officiel** (use case FOCUS) : base **`ContractedCost`** = prix après remises négociées, avant remises d'engagement. Il mesure l'efficacité des **engagements** seulement.
- **Taux d'économie total** (terme de la fiche [FOCUS](../01-comprendre-couts-allocation/04-focus.md)) : même formule sur base **`ListCost`** (prix public). Il mesure **toutes** les remises, négociées comprises.
- En une ligne : **ESR = (ContractedCost − EffectiveCost) ÷ ContractedCost, engagements seuls ; taux total = (ListCost − EffectiveCost) ÷ ListCost, remises négociées en plus.**
- La page ESR de la FinOps Foundation compare à l'**on-demand** (coût sans aucune remise). Sans remise négociée, `ContractedCost` = `ListCost` = on-demand, et les trois chiffres coïncident.

| Base | Nom | Ce qu'on mesure |
|---|---|---|
| `ContractedCost` (prix négocié) | **ESR** (officiel FOCUS) | Économies dues aux **engagements** seulement |
| `ListCost` (prix public) | **Taux d'économie total** | **Toutes** les remises : négociées + engagements |

Exclure les lignes d'achat (`ChargeCategory = 'Purchase'` avec `EffectiveCost = 0`) pour ne pas compter deux fois l'engagement.

```sql
-- ESR par service (d'après le use case FOCUS)
SELECT ServiceProviderName, ServiceName,
       SUM(ContractedCost) AS contracted,
       SUM(EffectiveCost)  AS effective,
       (SUM(ContractedCost) - SUM(EffectiveCost)) / NULLIF(SUM(ContractedCost), 0) AS esr
FROM focus_data_table
WHERE ChargePeriodStart >= '2026-11-01' AND ChargePeriodEnd < '2026-12-01'
  AND NOT (ChargeCategory = 'Purchase' AND BilledCost > 0 AND EffectiveCost = 0)
GROUP BY ServiceProviderName, ServiceName;
```

```sql
-- Utilisation et vide par engagement
SELECT CommitmentDiscountId, CommitmentDiscountCategory,
       SUM(CASE WHEN CommitmentDiscountStatus = 'Used'   THEN EffectiveCost ELSE 0 END) AS used_cost,
       SUM(CASE WHEN CommitmentDiscountStatus = 'Unused' THEN EffectiveCost ELSE 0 END) AS unused_cost,
       SUM(CASE WHEN CommitmentDiscountStatus = 'Used'   THEN EffectiveCost ELSE 0 END)
         / NULLIF(SUM(EffectiveCost), 0) AS utilization
FROM focus_data_table
WHERE ChargeCategory = 'Usage' AND CommitmentDiscountId IS NOT NULL
GROUP BY CommitmentDiscountId, CommitmentDiscountCategory;
```

Pour la couverture, il faut identifier l'usage **éligible** non couvert. FOCUS 1.5 ajoute `CommitmentProgramEligibilityDetails` : un objet JSON listant les programmes d'engagement qui **pourraient** couvrir la ligne, non nul dès que la ligne est éligible, qu'un engagement s'applique ou non. Avant 1.5 : filtrer par service et SKU éligibles.

## Break-even et ROI
### Formule
- FinOps Foundation : **Break-even = durée du terme × (coût total de l'engagement ÷ coût d'origine de l'usage remisé)**.
- Exemple officiel : on-demand 1,50 $/h, engagé 1,00 $/h (−33 %), 12 mois → **8 mois** à 100 % d'utilisation, **8,88 mois** à 90 %, **10 mois** à 80 %.
- Forme pratique : **durée × (1 − d) ÷ U**. Un engagement dont le break-even dépasse la durée du terme n'est **jamais** rentable (équivaut à U < 1 − d).

### Repère de 9 mois
Le Framework conseille un break-even **< 9 mois** pour limiter le risque, et, pour les achats spend-based, *« at least 90% savings per dollar of commitment »*. Un 3 ans le dépasse presque toujours : 36 × 0,44 ÷ 0,95 ≈ **16,7 mois** pour 56 % de remise à 95 % d'utilisation. Le repère sert à arbitrer le **risque**, pas à interdire le 3 ans quand la roadmap est sûre.

### ROI d'un engagement
ROI = (valeur ODE consommée − coût) ÷ coût = **U ÷ (1 − d) − 1**. Repère Framework : **> 10 %**. À 30 % de remise et 90 % d'utilisation : 0,9 ÷ 0,7 − 1 = **28,6 %**.

## Amortissement : facturé ou amorti

| Vue | Ce qu'elle montre | Azure | FOCUS |
|---|---|---|---|
| **Billed / actual** | Le paiement quand il a lieu (upfront le mois d'achat, ou mensualité) | *Actual cost* | `BilledCost` |
| **Amortized** | Le coût réparti sur chaque jour du terme et sur les ressources couvertes ; les heures vides apparaissent | *Amortized cost* (lignes *unused reservation*) | `EffectiveCost` (`Purchase` à 0, `Used` / `Unused` portent le coût) |

- Calcul : reservation 3 ans **all upfront** à 26 280 $ → *billed* 26 280 $ le mois d'achat ; *amortized* = 26 280 ÷ 36 = **730 $/mois**, soit **24 $/jour** (26 280 ÷ 1 095 jours).
- Pour l'allocation et les coûts unitaires, utiliser la vue **amortie** ; pour la trésorerie et le rapprochement de facture, la vue **facturée**.
- FOCUS (exemple de l'annexe *Commitment discounts*, RR all upfront) : 1 ligne d'achat à 402 960 $ (`BilledCost`) et `EffectiveCost = 0` ; sur une journée, 24 lignes d'usage à `BilledCost = 0` et 1 104 $ d'`EffectiveCost` au total.

## Calculs complets
### Calcul 1 — coverage, utilization, ESR, break-even
Usage éligible = 50 000 $/mois ODE. Engagement 1 an, remise 30 %, capacité 40 000 $ ODE/mois, dont 36 000 $ consommés.
- Coût de l'engagement = 40 000 × 0,7 = **28 000 $**. Utilization = 36 000 ÷ 40 000 = **90 %**. Waste = 4 000 × 0,7 = **2 800 $** (10 %).
- Coverage = 36 000 ÷ 50 000 = **72 %**. On-demand restant = 14 000 $.
- Dépense = 28 000 + 14 000 = 42 000 $ → **ESR = 1 − 42 000 ÷ 50 000 = 16 %** (formule exacte : 0,72 × (1 − 0,7 ÷ 0,9) = 16 %).
- Break-even = 12 × 0,7 ÷ 0,9 = **9,3 mois** (au-dessus du repère de 9). ROI = 0,9 ÷ 0,7 − 1 = **28,6 %**.

### Calcul 2 — gaspillage après un rightsizing
10 reservations VM 3 ans, 0,40 $/h on-demand, remise 40 % (0,24 $/h). Le rightsizing ramène la flotte à 7 VMs.
- Utilization = 7 ÷ 10 = **70 %** > 60 % (1 − 0,40) : encore rentable.
- Waste = 3 × 0,24 × 730 = **525,60 $/mois** (30 %).
- ESR = 1 − (10 × 0,24) ÷ (7 × 0,40) = 1 − 2,40 ÷ 2,80 = **14,3 %** (contre 40 % avant).
- Actions : rescoper en shared, échanger ou trade-in (voir [Règles](05-regles.md)).

### Calcul 3 — question d'examen type
Usage 200 000 $/mois ODE ; engagement à 120 000 $/mois couvrant jusqu'à 160 000 $ ODE (−25 %), utilisation 90 %.
- Couvert = 144 000 ; on-demand = 56 000 ; dépense = 176 000 → **ESR = 12 %**.
- Distracteurs : 25 % (remise affichée), 16,2 % (U × C × D = 0,9 × 0,72 × 0,25), 28 % (part payée à l'on-demand).

## Tableaux de comparaison / de décision

| Coverage | Utilization | Diagnostic | Action |
|---|---|---|---|
| Basse | Haute | **Sous-engagé** : de l'argent reste sur la table | Acheter une tranche sur le plancher stable |
| Haute | Basse | **Sur-engagé** : coupons vides | Rescoper en shared, échanger, trade-in, ne pas renouveler |
| Basse | Basse | Mauvais **ciblage** (mauvaise famille, région, scope) | Revoir scope et type ; préférer le spend-based |
| Haute | Haute | Sain | Surveiller les expirations et la roadmap |

| Indicateur | Ce qu'il voit | Ce qu'il ne voit pas |
|---|---|---|
| Coverage | La part d'usage remisée | Le vide |
| Utilization | Le vide | L'usage non couvert |
| Remise affichée | La profondeur de remise | Le vide et le non couvert |
| **ESR** | **Les trois** | La valeur métier (unit economics) |

## Pièges d'examen
- Confondre **coverage** (côté usage) et **utilization** (côté engagement).
- Calculer la couverture d'un savings plan avec son montant en dollars remisés au lieu de son équivalent on-demand.
- Prendre la remise affichée ou le produit U × C × D pour l'économie réelle : l'**ESR** retranche le coût du vide.
- Viser 100 % de couverture ou 100 % d'utilisation : l'objectif est l'**ESR maximal**.
- Croire que le break-even se mesure à la fin du terme : il survient dès que la valeur consommée égale le coût.
- Utiliser la remise *d* au lieu de **(1 − d)** dans la formule du break-even.
- Mesurer l'utilisation sur des moyennes journalières : le vide est **horaire**.
- Mélanger vues *billed* et *amortized* dans un même rapport d'allocation.
- Compter les lignes `Purchase` dans l'ESR FOCUS : double comptage.

## Questions flash
1. Formule de l'ESR selon le Framework ?
<details><summary>Réponse</summary>

**1 − (dépense réelle avec remises ÷ dépense équivalente on-demand)**.
</details>

2. Remise de 35 % : utilisation minimale pour être rentable ?
<details><summary>Réponse</summary>

**65 %** (1 − 0,35).
</details>

3. Break-even d'un 1 an à 35 % de remise et 80 % d'utilisation ?
<details><summary>Réponse</summary>

12 × 0,65 ÷ 0,80 = **9,75 mois** : au-dessus du repère de 9 mois.
</details>

4. Payé 81 000 € pour un usage valant 100 000 € à la demande : ESR ?
<details><summary>Réponse</summary>

**19 %**.
</details>

5. Coverage 95 %, utilization 65 % : diagnostic ?
<details><summary>Réponse</summary>

**Sur-engagement** : trop d'engagements pour l'usage réel ; rescoper, échanger ou trade-in, ne pas renouveler l'excédent.
</details>

6. Quels sont les trois repères chiffrés du Framework pour les engagements ?
<details><summary>Réponse</summary>

Utilisation **~80 %** (resource-based, usage stable), break-even **< 9 mois**, ROI **> 10 %**.
</details>

7. Dans FOCUS, comment isoler le coût du vide ?
<details><summary>Réponse</summary>

Filtrer `CommitmentDiscountStatus = 'Unused'` et sommer `EffectiveCost`.
</details>

8. Reservation 3 ans all upfront à 36 000 $ : coût amorti mensuel ?
<details><summary>Réponse</summary>

36 000 ÷ 36 = **1 000 $/mois** ; *billed* = 36 000 $ le mois d'achat.
</details>

9. ESR officiel (base `ContractedCost`) ou taux d'économie total (base `ListCost`) : quelle différence ?
<details><summary>Réponse</summary>

L'**ESR** officiel FOCUS, sur `ContractedCost`, isole les économies des **engagements** ; le **taux d'économie total**, sur `ListCost`, mesure **toutes** les remises (négociées + engagements).
</details>

10. ROI d'un engagement à 40 % de remise utilisé à 75 % ?
<details><summary>Réponse</summary>

0,75 ÷ 0,60 − 1 = **25 %** (> 10 %).
</details>

## Sources
- https://www.finops.org/framework/capabilities/rate-optimization/ — KPIs officiels, repères 80 % / 9 mois / 10 %, spend-based 90 %
- https://www.finops.org/wg/how-to-calculate-effective-savings-rate-esr/ — formules de l'ESR, décomposition, définitions de coverage et utilization, ESR négatif
- https://www.finops.org/wg/commitment-based-discounts-overview/ — formule et exemple du break-even (8 / 8,88 / 10 mois), risque de vide
- https://focus.finops.org/docs/use-cases/v1-4/determine-effective-savings-rate-by-service/ — ESR FOCUS et requête SQL
- https://focus.finops.org/docs/specification/v1-4/columns/cost-and-usage/commitment-discount-status/ — Used / Unused
- https://focus.finops.org/docs/specification/v1-4/sections/appendix/commitment-discounts/ — exemples chiffrés achat / usage, `BilledCost` / `EffectiveCost`
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/commitment-program-eligibility-details/ — `CommitmentProgramEligibilityDetails` (FOCUS 1.5)
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/manage-reserved-vm-instance — actual vs amortized, unused reservation hours
