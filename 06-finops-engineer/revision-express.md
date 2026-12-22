# Révision express J-1 — FinOps Certified Engineer (FCE)

> Une page à relire la veille. Le détail est dans la [fiche de synthèse](fiche-synthese.md) et les topics.

## L'examen en 3 lignes

- **50 QCM en anglais, ~60 min, barre 75 % (38/50)**, en ligne, **non surveillé** ; « Choose two » = les deux réponses sont nécessaires. Nombre de questions et durée à confirmer à l'inscription ([README](README.md#fiche-examen)).
- Examen **neutre vis-à-vis des fournisseurs** : on répond avec le concept (*commitment-based discount*, *policy as code*), pas avec un nom de produit.
- Aucune pondération publiée. Répartition estimée de l'[examen blanc](examen-blanc.md) : Data & FOCUS 9 · Usage 8 · Rate 7 · Automation 6 · Data-Driven Decision Making 5 · Cloud Journey 4 · Iron Triangle 4 · Sustainability 4 · Partnerships 3.

## Les principes (un par topic)

| Topic | Le principe en une phrase | La question à se poser |
|---|---|---|
| [01 — Coûts et allocation](topics/01-comprendre-couts-allocation.md) | Une donnée fiable et normalisée, attribuée à un propriétaire, puis surveillée ; sans propriétaire, aucune action. | Quelle colonne de coût répond, à qui revient ce coût, et reste-t-il visible sans propriétaire ? |
| [02 — Optimiser l'usage](topics/02-optimisation-usage.md) | Payer seulement ce qui sert : supprimer, éteindre, réduire, puis une architecture qui suit la demande, sans casser les exigences. | Quelle est l'option la moins chère qui respecte encore le SLA, la performance et la conformité ? |
| [03 — Optimiser le tarif](topics/03-optimisation-tarif.md) | S'engager seulement sur la part d'usage qui durera, au bon niveau, sans s'enfermer. | Quelle part sera là tout le terme ? Figée → resource-based ; durable mais mobile → spend-based ; incertaine → on-demand. |
| [04 — Valeur et prévision](topics/04-valeur-prevision.md) | Rapporter chaque euro à ce qu'il produit, le chiffrer avant de construire, donner à l'ingénieur un signal actionnable. | Par quelle unité de valeur divise-t-on, et l'équipe peut-elle agir **avant** que ce soit facturé ? |
| [05 — Automatisation et gouvernance](topics/05-automatisation-gouvernance.md) | Coder les règles pour contrôler le coût avant qu'il soit engagé, puis détecter et corriger automatiquement ce qui passe. | Réversible, fréquent, petit → automatique (guardrail) ; irréversible, rare, coûteux → humain (gate) ? |
| [06 — Azure et Databricks](topics/06-azure-databricks-finops.md) (hors examen) | Databricks classic = deux factures (DBU + VM) : tout mesurer, optimiser l'usage, puis engager la base stable. | Quel concept neutre se cache derrière ce nom de produit, et à quelle étape suis-je ? |

## Les 20 chiffres clés

| Chiffre | Ce que c'est |
|---|---|
| `ListCost` ≥ `ContractedCost` ≥ `EffectiveCost` | Ordre des coûts FOCUS en agrégé ; `BilledCost` = facture, `EffectiveCost` = amorti (showback, unitaire) |
| (ContractedCost − EffectiveCost) ÷ ContractedCost | **ESR** officiel : engagements seuls, inutilisés compris |
| (ListCost − EffectiveCost) ÷ ListCost | **Taux d'économie total** (remises négociées + engagements), pas l'ESR |
| Couvert ÷ éligible total | **Coverage**, en équivalent on-demand ; jamais la dépense totale au dénominateur |
| Consommé ÷ acheté | **Utilization** de l'engagement ; l'usage au-delà ne la fait pas dépasser 100 % |
| 1 − d | Utilisation de rentabilité d'un engagement (30 % de remise → 70 %) |
| durée × (1 − d) ÷ U | Break-even d'un engagement |
| ~80 % · < 9 mois · > 10 % | Repères Framework : utilisation, break-even, ROI (« 80 / 9 / 10 ») |
| Jusqu'à ~90 % | Remise spot maximale (90 % AWS, 91 % Google) ; préavis 2 min AWS, 30 s Azure |
| p95 CPU, p99 mémoire | Percentiles de rightsizing, jamais la moyenne |
| 2 à 4 semaines | Fenêtre de métriques usuelle d'un rightsizing (couvrir un cycle métier) |
| 60 h sur 168 h → ≈ 64 % | Hors prod allumé 12 h × 5 j au lieu de 24 × 7 |
| Fixe ÷ coût unitaire | Point de bascule serverless / provisionné (1 500 $ ÷ 200 $/M = 7,5 M req/mois) |
| > 90 % | Repère de *tagging compliance*, en coût effectif |
| 100 % | Partagé réparti ÷ partagé : validation de l'allocation |
| (Prévision − Réel) ÷ Prévision | Forecast Accuracy Rate ; on divise par la référence, jamais par le réel |
| (Budget − Réel) ÷ Budget | Variance budget vs réel ; négatif = défavorable |
| 20 / 15 / 12 % | Variance max budget vs réel en Crawl / Walk / Run (Budgeting, pas Forecasting) |
| Volume × coût unitaire (+ fixe) | Prévision driver-based (niveau Run, avec rolling et trend) |
| (bénéfices − coût) ÷ coût | ROI d'une automatisation (ex. (330 − 160) / 160 ≈ 106 %) |

## Les 10 pièges majeurs

1. **Piège** : la réponse la moins chère → **Réponse** : la moins chère qui respecte SLA, performance et conformité (la valeur avant le coût).
2. **Piège** : acheter des engagements d'abord, ou tout attendre → **Réponse** : usage avant tarif, mais engager la base stable sans attendre une optimisation parfaite.
3. **Piège** : ESR = (ListCost − EffectiveCost) ÷ ListCost → **Réponse** : c'est le taux d'économie total ; l'ESR prend `ContractedCost` (ou l'équivalent on-demand) comme base.
4. **Piège** : `BilledCost` pour comparer des équipes ou un coût unitaire → **Réponse** : `EffectiveCost` amorti ; `BilledCost` sert à rapprocher la facture.
5. **Piège** : confondre coverage et utilization → **Réponse** : coverage = côté usage (dénominateur éligible) ; utilization = côté engagement acheté.
6. **Piège** : rightsizer sur la moyenne CPU → **Réponse** : p95 CPU / p99 mémoire, mémoire comprise, sur un cycle métier complet.
7. **Piège** : le budget arrête la dépense → **Réponse** : un budget alerte ; l'arrêt exige une automatisation explicite (action group, Budgets actions).
8. **Piège** : l'automatisation la plus agressive, bloquer dès le premier jour → **Réponse** : audit → warn → deny, dry-run, délai de grâce, exception tracée, hors-prod d'abord.
9. **Piège** : additionner savings et cost avoidance → **Réponse** : reporter séparément ; une dépense bloquée ou évitée n'apparaît jamais sur la facture.
10. **Piège** : spot pour une base stateful critique ou un driver Spark → **Réponse** : spot seulement pour l'interruptible et rejouable (batch avec checkpoint, runners de CI).

## Les noms qui ont changé

- FOCUS `ProviderName` → `ServiceProviderName` (+ `HostProviderName`), depuis FOCUS 1.3 ; un jeu 1.0 dit encore `ProviderName`.
- AWS CUR legacy → **Data Exports** (CUR 2.0, FOCUS 1.0 et 1.2) ; « jusqu'à 3 / jour » = CUR legacy, Data Exports = au moins 1 / jour.
- AWS EDP → **AWS Private Pricing** (souvent appelé PPA).
- Google preemptible VMs → **Spot VMs**.
- AWS Customer Carbon Footprint Tool → **AWS Sustainability console** (déprécié le 30 juin 2026).
- Azure Emissions Impact Dashboard → **Carbon optimization** (retiré le 31 mars 2027).
- Infracost `breakdown`, `diff`, `comment` → absents de la référence CLI actuelle (`scan`, `price`…).

## Réflexes du jour J

- **~1 min par question** : non surveillé ne veut pas dire qu'on a le temps de chercher ; « Choose two » = les deux réponses justes.
- Repérer le mot qui décide dans l'énoncé (« irréversible », « sans bloquer », « rapprocher la facture », « par To traité ») et le passer dans l'arbre de décision du topic.
- Éliminer d'abord : la plus agressive, la moins chère qui casse le SLA, la réponse dogmatique, le nom de produit à la place du concept.
- Doute entre deux : prendre la réponse **collaborative, progressive, fondée sur les données et neutre** vis-à-vis des fournisseurs.
- Calculs : diviser par la référence (prévision, budget, éligible, on-demand), vérifier les unités, comparer des coûts unitaires et pas des totaux.
