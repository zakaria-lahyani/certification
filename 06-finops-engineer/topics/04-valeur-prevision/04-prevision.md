# Prévoir à partir des drivers d'usage — FinOps Certified Engineer
> Fiche détaillée du sujet « Prévision » de la mind map de [04 — Valeur, estimation et prévision](../04-valeur-prevision.md). Domaine officiel : **Data-Driven Decision Making** (thème du cours FCE) ; capability *Forecasting* du domaine Framework *Quantify Business Value*.

## L'essentiel en 5 lignes
- **Principe** : prévoir = s'engager sur un modèle de la dépense future d'un scope (historique, drivers, changements prévus) ; il sert de base au budget.
- **Méthodes** : Crawl = historique ; Walk = rolling et trend-based ; Run = rolling + trend + driver-based, sur données amorties et remisées.
- **Driver-based = unit economics à l'envers** : volume prévu du driver × coût unitaire attendu (+ part fixe) ; sans unit metric fiable, impossible.
- **Forecast Accuracy Rate** = `(Forecast − Actual) ÷ Forecast` ; négatif = réel au-dessus ; l'écart acceptable est fixé par l'organisation.
- **Forecast Drift Rate** compare deux prévisions successives (stabilité du modèle) ; la saisonnalité, absente de la page actuelle, reste une bonne pratique.

## Définition et place de la prévision

### Ce que dit le Framework
- Définition : créer un modèle du **coût et de la valeur futurs** des systèmes, à partir de méthodes statistiques, de l'historique de dépense, des **changements prévus** et de métriques liées ; ce modèle de dépense future **par scope** sert de **base au budget**.
- Activités : **gérer la stratégie** (critères, horizon, seuils de variance), **créer les modèles** (techniques selon le niveau d'organisation, paramètres de temps et de prix), **suivre et gérer** les prévisions (raffiner, décider comment elles alimentent le budget, gérer les exceptions et anomalies).
- Entrées : coûts et usage (*Reporting & Analytics*), **estimations** (*Planning & Estimating*), exigences fonctionnelles et non fonctionnelles (*Architecting & Workload Placement*, qui couvre aussi l'onboarding des workloads, et *Governance, Policy & Risk* ; la page Forecasting cite encore les anciens noms).
- Sorties : attentes du modèle vers le **Budgeting**, modèles mis à jour.
- Responsabilités **Engineering** : surveiller les prévisions qui **dépassent les budgets** ; identifier avec le FinOps les optimisations qui évitent le dépassement prévu ; **faire approuver** les changements planifiés qui dégradent les projections ; produire des estimations dont l'exactitude est vérifiée.
- Les **changements prévus** font partie de la définition (pas d'un niveau de maturité) : Walk y ajoute l'optimisation tarifaire et les remises d'engagement, Run les opportunités d'optimisation d'usage.
- Distinction : **estimer = explorer** (avant que le workload existe, [Shift left](03-shift-left.md)) ; **prévoir = s'engager** sur un modèle maintenu de la dépense d'un scope.
- Bases Practitioner : [fiche FOCP Forecasting](../../../03-finops-practitioner/topics/04-quantify-business-value/02-forecasting.md).

### Maturité détaillée

| Niveau | Prévision |
|---|---|
| **Crawl** | Peu de sources et d'outils ; modèles **manuels ou ad hoc** ; surtout **historique** (workloads supposés stables) ; analyse de variance manuelle ; visibilité agrégée (BU, centre de coût) ; Engineering absent |
| **Walk** | Prévisions comparées à l'usage réel et utilisées pour fixer les budgets ; incluent l'**optimisation tarifaire** et les **remises d'engagement** ; modèles **rolling et trend-based** ; cadence régulière non automatisée ; revue régulière des seuils avec les parties prenantes |
| **Run** | Métadonnées d'allocation appliquées partout ; suivi sur usage **amorti et remisé** ; **rolling + trend + driver-based** ; inclut les **opportunités d'optimisation d'usage** ; visibilité granulaire (équipe, produit, service) ; source unique en temps réel ; flux automatique vers la comptabilité |

## Méthode historique (Crawl)

### Principe
Prolonger la dépense passée, en général sur tableur : moyenne, dernier mois, ou dernier mois × (1 + croissance supposée).

### Calcul
Dépense des trois derniers mois : 30 000, 32 000, 34 000 €.

| Méthode historique | Prévision du mois suivant |
|---|---|
| Moyenne des 3 mois | (30 + 32 + 34) ÷ 3 = **32 000 €** |
| Dernier mois reconduit | **34 000 €** |
| Dernier mois + croissance moyenne (+6,5 %) | 34 000 × 1,065 ≈ **36 200 €** |

- La moyenne **sous-estime** une série en croissance régulière : c'est la limite de l'historique pur.
- Acceptable quand les workloads sont **stables ou simples** ; dangereux dès qu'un lancement, une migration ou un achat d'engagement arrive.

## Prévisions trend-based et rolling (Walk)

### Trend-based
- Tendance par régression linéaire ou moyenne mobile ; ajouter la **saisonnalité** quand elle existe.
- Sur la série 30 / 32 / 34 k€ : pente de régression = **+2 000 €/mois** → mois 4 = **36 000 €**, mois 6 = **40 000 €**.
- Moyenne mobile 3 mois = 32 000 € : lisse le bruit mais **retarde** la tendance.

Tendance calculée en SQL sur l'historique mensuel (coût effectif amorti) :
```sql
-- Pente et ordonnée à l'origine sur 12 mois, puis projection à M+1..M+3
WITH hist AS (
  SELECT ROW_NUMBER() OVER (ORDER BY month_utc) AS t,
         month_utc, SUM(effective_cost) AS cost
  FROM monthly_cost                      -- EffectiveCost agrégé par mois UTC
  WHERE month_utc >= add_months(date_trunc('month', current_date()), -12)
    AND month_utc <  date_trunc('month', current_date())   -- mois clos
  GROUP BY month_utc
), model AS (
  SELECT regr_slope(cost, t) AS slope, regr_intercept(cost, t) AS intercept,
         MAX(t) AS last_t
  FROM hist
)
SELECT last_t + h AS t_future,
       ROUND(intercept + slope * (last_t + h), 0) AS forecast_trend
FROM model CROSS JOIN (VALUES (1), (2), (3)) AS horizon(h);
```
- Sur la série 30 / 32 / 34 k€ (t = 1, 2, 3) : pente 2 000, ordonnée 28 000 → t = 4 : 28 000 + 2 000 × 4 = **36 000 €**.
- On exclut le mois en cours (non clos) et on part de l'`EffectiveCost` pour ne pas intégrer les pics d'achat d'engagement.

### Rolling forecast
- **Re-prévision à cadence régulière sur une fenêtre glissante** (ex. chaque mois, les 12 mois suivants) : on ne fige pas une prévision annuelle de janvier jusqu'à décembre.
- Exemple : en avril, la fenêtre couvre mai à avril N+1 ; les réels de mars remplacent la prévision de mars et recalent la tendance.
- Le Budgeting Run s'appuie sur un cycle court (**rolling quarterly**) avec collecte automatisée des prévisions ([Budgets](05-budgets-dashboards.md)).

### Outils fournisseurs

| Outil | Méthode | À retenir |
|---|---|---|
| Azure Cost Analysis | Régression linéaire de séries temporelles sur l'historique, jusqu'à **un an** | Recommande **au moins 90 jours** d'historique pour une prévision annuelle ; les achats de réservation créent des pics temporaires à filtrer |
| AWS Cost Explorer | Prévision sur l'usage passé, avec **intervalle de prédiction de 80 %** | Pas de prévision si les données ne suffisent pas (fréquent avec moins d'un cycle de facturation) ; remises incluses par défaut |

Fenêtre d'historique d'Azure Cost Analysis :

| Durée prévue | Période d'historique utilisée |
|---|---|
| Jusqu'à 28 jours | 28 jours |
| Plus de 28 jours | Même durée que la prévision |
| Plus de 90 jours | 90 jours |

- Ces prévisions natives sont **trend-based** : elles ignorent les lancements et migrations à venir. Elles servent de socle, pas de prévision Run.

## Prévision driver-based (Run)

### Formule
`Coût prévu = Σ (volume prévu du driver × coût unitaire attendu) + part fixe + changements prévus`
- Le **volume** vient du métier (Product, ventes, plan de migration) ; le **coût unitaire** vient des [unit economics](01-unit-economics.md) ; la part fixe des coûts qui ne bougent pas avec le volume.
- Prévoir l'**usage** (To, requêtes) puis le valoriser sépare l'erreur de **volume** de l'erreur de **prix ou d'efficacité**.

### Calcul pas à pas (plateforme data, T1)
Hypothèses : part fixe (socle réseau, catalogues, monitoring) **5 000 €/mois** ; coût variable **25 €/To** ; volumes annoncés par le métier : 160, 170, 190 To ; optimisation prévue (Photon + compaction) : −10 % sur le coût variable à partir de février.

| Mois | Volume | Coût unitaire | Variable | Fixe | Total |
|---|---|---|---|---|---|
| Janvier | 160 To | 25,00 | 4 000 | 5 000 | **9 000 €** |
| Février | 170 To | 22,50 | 3 825 | 5 000 | **8 825 €** |
| Mars | 190 To | 22,50 | 4 275 | 5 000 | **9 275 €** |
| **T1** | 520 To | | | | **27 100 €** |

### Changements prévus à intégrer

| Changement | Effet | Exemple chiffré |
|---|---|---|
| **Lancement** produit ou nouveau client | Nouveau driver ou volume supplémentaire | +40 To en mars × 22,50 = +900 € |
| **Migration** | Coûts doublés pendant la bascule, puis extinction | Ancien et nouveau système en parallèle 2 mois |
| **Optimisation d'usage** (citée en Run) | Baisse du coût unitaire | −10 % ci-dessus |
| **Expiration d'un engagement** (bonne pratique, non citée par la page) | Retour au tarif on-demand | Voir ci-dessous |
| **Achat d'engagement** | Baisse du coût effectif amorti | Inverse du cas ci-dessous |

Expiration : un compute à **20 000 €/mois effectif** bénéficie d'une remise d'engagement de 40 %. Si l'engagement expire fin mars sans renouvellement, l'équivalent on-demand = 20 000 ÷ 0,6 ≈ **33 333 €** → **+13 333 €/mois** à partir d'avril. Une prévision trend-based ne le voit pas ; une prévision qui intègre le portefeuille d'engagements, si ([Portefeuille](../03-optimisation-tarif/04-portefeuille.md)).

### Données de base
- Run : prévisions suivies et mises à jour sur l'usage **amorti et ajusté des remises** (`EffectiveCost` en FOCUS) ; sinon le mois d'achat d'un engagement fausse la tendance.
- Alignées sur les constructions d'**allocation** (mêmes scopes que les budgets).

## Saisonnalité

### Pourquoi l'ajouter
- La page Forecasting actuelle ne cite pas la saisonnalité (l'ancienne page la mentionnait) ; c'est une bonne pratique statistique dès que la dépense suit un calendrier : fins de mois, soldes, clôtures comptables, campagnes, rentrée.
- Méthode simple : **indice saisonnier** = dépense moyenne du mois ÷ moyenne annuelle, calculé sur au moins un an d'historique.

### Calcul
Tendance pour décembre : **36 000 €** ; historique : décembre pèse en moyenne 1,3 fois le mois moyen (pic de fin d'année).
- Prévision saisonnalisée = 36 000 × 1,3 = **46 800 €**.
- Sans indice : alerte de dépassement « surprise » chaque décembre, alors que le pic est prévisible.
- Avec l'outil natif Azure, le lookback de 90 jours au maximum ne capte pas un cycle **annuel** : ajouter l'indice soi-même.

## Précision et dérive de la prévision

### Forecast Accuracy Rate

| Variante | Formule |
|---|---|
| Spend | `(Forecasted Public Cloud Spend − Actual Public Cloud Spend) / Forecasted Public Cloud Spend` |
| Usage | `(Forecasted Resource Utilization − Actual Resource Utilization) / Forecasted Resource Utilization` |
| Carbon | `(Forecasted Public Cloud emissions − Actual Public Cloud emissions) / Forecasted Public Cloud emissions` |

- On divise par la **prévision**, jamais par le réel ; on compare la **valeur absolue** au seuil de l'organisation.
- La mesure de succès du Framework : coût prévu vs réel dans un pourcentage de variance établi, avec **notification** des parties prenantes quand le seuil est dépassé ou qu'un dépassement menace.

Calculs :
1. Prévision driver-based 500 To × 30 $ = 15 000 $, réel 16 500 $ → (15 000 − 16 500) ÷ 15 000 = **−10 %** (réel au-dessus). Diviser par le réel donnerait −9,1 % : faux.
2. Prévision 100 k€, réel 92 k€ → (100 − 92) ÷ 100 = **+8 %** (réel en dessous).

### Décomposer l'écart : volume vs coût unitaire
Prévision : 500 To × 30 € = 15 000 €. Réel : 520 To pour 16 500 € (coût unitaire réel 16 500 ÷ 520 ≈ 31,73 €/To).

| Effet | Formule | Montant |
|---|---|---|
| Volume | (V réel − V prévu) × u prévu = 20 × 30 | **600 €** |
| Coût unitaire | (u réel − u prévu) × V réel = 1,73 × 520 | **900 €** |
| Total | | **1 500 €** = écart observé |

Lecture : 40 % de l'écart vient du métier (plus de volume, plutôt une bonne nouvelle), 60 % d'une **perte d'efficacité** que l'ingénierie doit expliquer.

### Forecast Drift Rate
- Formule : `(New Forecasted Cloud Infrastructure Spend − Previous Forecasted Cloud Infrastructure Spend) / Previous Forecasted Cloud Infrastructure Spend`.
- Mesure la **stabilité** du modèle : changements de priorités, rightsizing, effets des engagements.
- Exemple : prévision T2 faite en janvier 120 k€, refaite en mars 132 k€ → (132 − 120) ÷ 120 = **+10 %**. Un drift élevé et répété signale des hypothèses fragiles ou des changements non annoncés.

## Tableaux de comparaison et de décision

| Méthode | Principe | Maturité | Point faible |
|---|---|---|---|
| Historique | Prolonger la dépense passée | Crawl | Rate croissance et ruptures |
| Trend-based | Régression, moyenne mobile (+ saisonnalité) | Walk | Ignore les changements prévus |
| Rolling | Re-prévision régulière sur fenêtre glissante | Walk | Coûteux si manuel |
| Driver-based | Volume du driver × coût unitaire (+ fixe) | Run, combiné | Exige des unit metrics fiables |

| Situation | Réponse |
|---|---|
| Workload stable, peu de dépense | Historique suffit |
| Croissance régulière | Trend-based + rolling |
| Volume piloté par le métier (To, commandes) | Driver-based |
| Pic connu chaque fin d'année | Indice saisonnier |
| Engagement qui expire dans 3 mois | Intégrer le retour au on-demand |
| Prévision vs réel −10 % | Décomposer volume / coût unitaire avant d'agir |

## Pièges d'examen
- Forecast accuracy se divise par la **prévision**, jamais par le réel ; un résultat négatif = réel au-dessus.
- La page Forecasting ne fixe **pas** de pourcentage d'écart : l'organisation le définit ; 20/15/12 % = variance de **budget**.
- La prévision doit intégrer optimisations, expirations d'engagements et lancements, pas seulement la tendance.
- Driver-based apparaît en **Run**, et **combiné** avec rolling et trend, pas seul.
- Prévoir sur `BilledCost` : le mois d'achat d'engagement casse la tendance ; Run = amorti et remisé.
- Une estimation IaC n'est pas une prévision.
- Les prévisions natives (Azure, AWS) sont trend-based : elles ne connaissent pas vos lancements.
- Drift ≠ accuracy : le drift compare deux prévisions, l'accuracy compare prévision et réel.

## Questions flash
1. Méthodes de prévision en Crawl, Walk, Run ?
<details><summary>Réponse</summary>

Crawl : historique ; Walk : rolling et trend-based ; Run : combinaison rolling + trend + driver-based.
</details>

2. Formule d'une prévision driver-based ?
<details><summary>Réponse</summary>

Volume prévu du driver × coût unitaire attendu, plus la part fixe et les changements prévus.
</details>

3. Prévision 15 000 $, réel 16 500 $ : Forecast Accuracy Rate ?
<details><summary>Réponse</summary>

(15 000 − 16 500) ÷ 15 000 = −10 %.
</details>

4. Qui fixe l'écart acceptable de prévision ?
<details><summary>Réponse</summary>

Chaque organisation (Leadership l'aligne sur les objectifs métier).
</details>

5. Formule du Forecast Drift Rate ?
<details><summary>Réponse</summary>

(Nouvelle prévision − prévision précédente) ÷ prévision précédente.
</details>

6. Historique minimal recommandé par Azure pour une prévision annuelle ?
<details><summary>Réponse</summary>

Au moins 90 jours.
</details>

7. Intervalle de prédiction des prévisions AWS Cost Explorer ?
<details><summary>Réponse</summary>

80 %.
</details>

8. Compute effectif 20 000 €/mois avec 40 % de remise d'engagement qui expire : effet ?
<details><summary>Réponse</summary>

Retour à environ 33 333 €/mois on-demand, soit +13 333 €/mois.
</details>

9. Prévu 500 To × 30 €, réel 520 To pour 16 500 € : effets volume et coût unitaire ?
<details><summary>Réponse</summary>

Volume 600 € ; coût unitaire 900 € ; total 1 500 €.
</details>

10. Sur quelles données une prévision Run est-elle suivie ?
<details><summary>Réponse</summary>

Usage amorti et ajusté des remises (EffectiveCost).
</details>

## Sources
- https://www.finops.org/framework/capabilities/forecasting/ — définition, activités, maturité, KPIs (accuracy Spend/Usage/Carbon, drift), variance définie par l'organisation, responsabilités Engineering, entrées et sorties
- https://www.finops.org/kpi/forecast-accuracy-rate-usage/ — formule, « Each organization defines its acceptable variance »
- https://www.finops.org/kpi/forecast-drift-rate/ — KPI de drift
- https://www.finops.org/framework/previous-capabilities/forecasting — ancienne page (mention de la saisonnalité)
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/quick-acm-cost-analysis — régression linéaire, 90 jours, lookback, horizon d'un an
- https://docs.aws.amazon.com/cost-management/latest/userguide/ce-forecast.html — intervalle de prédiction 80 %, données insuffisantes
- https://www.finops.org/framework/capabilities/budgeting/ — cycle rolling quarterly en Run, seuils 20/15/12

Contenu paraphrasé du FinOps Framework (FinOps Foundation, CC BY 4.0).
