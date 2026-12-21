# Forecasting — FinOps Certified Practitioner
> Fiche détaillée du sujet « Forecasting » de la mind map de [04 — Quantify Business Value](../04-quantify-business-value.md). Domaine officiel : **Quantify Business Value** (domaine 2 du FinOps Framework ; capability *Forecasting*).

## L'essentiel en 5 lignes
- **Définition** : *creating a model of the anticipated future cost and value* d'un scope (système, service, application) par des **méthodes statistiques**, à partir de l'**historique**, des **changements prévus** et des métriques associées ; elle fixe des **attentes partagées** et sert de base au **Budgeting**.
- **3 blocs** : *Manage the forecasting strategy* (critères, **horizon**, **seuils d'écart**) · *Create forecast models* (technique, calendrier, prix) · *Track & Manage forecasts* (affiner, décider comment la prévision nourrit le budget, traiter les anomalies).
- **Méthodes** : **trend-based** (historique + saisonnalité), **driver-based** (indicateur métier), **rolling** (re-prévision régulière) ; Crawl = historique manuel, Walk = rolling + trend, **Run = rolling + trend + driver**.
- **KPIs** : **Forecast Accuracy Rate (Spend)** = (Forecast − Actual) ÷ Forecast (variantes *Usage* et *Carbon Emissions*) ; **Forecast Drift Rate** = (Nouvelle − Ancienne) ÷ Ancienne ; le **%** prime sur le montant.
- **Seuils** : la page actuelle n'en donne **aucun** (« chaque organisation définit son écart acceptable ») ; 20/15/12 % venaient de l'**ancienne** page Forecasting ; la page Maturity Model donne en exemple < 20 / < 10 / < 5 %.

## Statistical model (la prévision, un modèle entretenu)
### Définition et rôle
- La prévision modélise le **coût et la valeur futurs** attendus, à partir de l'historique de dépense, des **changements prévus** et des facteurs de **cycle de vie**.
- **Planning & Estimating** est l'entrée **investigative** ([fiche](01-planning-estimating.md)) ; le Forecasting en fait un modèle détaillé et **entretenu**.
- Elle crée des **attentes partagées** entre parties prenantes et alimente le **Budgeting**, qui prend les prévisions comme **base de financement** ([fiche](03-budgeting.md)).
- Elle se met à jour lors de **nouvelles fonctionnalités**, de **changements d'architecture** (modernisation) ou de travaux d'**efficacité** (optimisations), ou via des **prévisions intermédiaires** liées aux *business drivers*.
- Règle clé : **une fois la prévision acceptée**, le propriétaire du budget de l'application doit **la tenir** ou chercher un **financement d'écart** (*variance funding*).
- Une prévision fiable dépend d'une **allocation** solide ([fiche Allocation](../03-understand-usage-cost/03-allocation.md)) : un coût non alloué ne peut être prévu par propriétaire.
- Glossaire : *« Forecasting is the practice of predicting future spending »*, à partir de l'historique et des plans futurs.

### Les 3 blocs d'activités
| Bloc | Contenu |
|---|---|
| **Manage the forecasting strategy** | Critères fonctionnels et non fonctionnels ; paramètres : **horizon de temps** (*forecast horizon*), **seuils d'écart**, liés aux objectifs business |
| **Create forecast models** | Technique choisie **selon le niveau de l'organisation** ; paramètres de **calendrier**, de mise en œuvre et de **prix** ; quantifier coût et exigences fonctionnelles |
| **Track & Manage forecasts** | **Affiner** les modèles quand les attentes de valeur changent ; décider **comment la prévision informe le budget** ; définir le traitement des **anomalies** de prévision |

### Entrées et sorties officielles
| Entrées | Sorties |
|---|---|
| Coût et usage venant de **Reporting & Analytics** | **Attentes** du modèle de prévision transmises au **Budgeting** |
| **Estimations** venant de **Planning & Estimating** | Modèles de prévision **mis à jour** |
| Exigences venant d'Architecting, d'Onboarding Workloads et de Cloud Policy & Governance | |

- La capability **KPIs & Benchmarking** envoie aussi des **tendances de KPIs** au Forecasting ([fiche](04-kpis-benchmarking.md)).

### Données à utiliser
- Données **amorties** et **ajustées des remises** (*discount-adjusted, amortized*) : c'est la première mesure de succès. En FOCUS, cela correspond à la colonne **EffectiveCost** plutôt qu'à **BilledCost** ([fiche FOCUS](../03-understand-usage-cost/02-focus.md)).
- Pourquoi : un achat d'engagement payé d'avance fait un pic en BilledCost le mois de l'achat ; en EffectiveCost, il est **étalé** sur la durée et la prévision n'est pas faussée.

### Shift Left
- Traiter les **estimations pré-décision** comme des prévisions qui ont **leur propre historique d'exactitude**.
- Crawl : estimation **ponctuelle**. Walk : **point de revisite** (ex. mise en production) pour comparer l'estimation aux premiers réels. Run : l'écart est réinjecté dans la méthode d'estimation de la **gate de priorisation suivante**.
- Terme lié du glossaire : **Forecast Risk Prevention** — quand une forte hausse est prévue, le FinOps donne du feedback aux architectes **dès la conception**.

## Trend driver rolling (les méthodes)
### Tableau des méthodes
| Méthode | Principe | Limite | Quand l'utiliser |
|---|---|---|---|
| **Trend-based** | Prolonger la tendance passée, idéalement avec la **saisonnalité** (pics annuels, pics journaliers) | Ne capte pas les événements **hors tendance** | Workloads **stables** avec assez d'historique |
| **Driver-based** | Relier la dépense à un **indicateur métier** (comptes actifs, widgets vendus, impressions publicitaires) et appliquer sa croissance à la dépense réelle | Ne prévoit pas les workloads **pas encore** dans le cloud | Croissance pilotée par l'activité, lancement produit |
| **Rolling forecast** | Prévoir le mois, le trimestre et l'année **suivants**, et **ajuster** quand le contexte change | Exige une cadence de mise à jour | Environnements **dynamiques** |
| *Static forecast* (ancienne page) | Une prévision pour l'**exercice fiscal**, **sans ajustement** | Rigide | Peu de changement attendu ; à éviter pour le cloud |
| *Special projects* (ancienne page) | Estimer les workloads **planifiés pas encore** dans le cloud et les coûts **hors facture** (licences, services professionnels), puis les **superposer** aux prévisions trend ou driver | Estimations d'ingénieurs | Lancements prévus, coûts non facturés par le fournisseur |

- La colonne « Quand l'utiliser » est une déduction des forces et limites décrites (la page ne donne pas cette colonne).
- Glossaire : **Demand driver** = *« A factor that has material influence over cloud resource usage »* → c'est la base du driver-based.

### Exemple pas à pas — trend-based avec saisonnalité
Historique (k€) : janv. 100, févr. 104, mars 108, avr. 112 → croissance linéaire de +4 k€/mois. Décembre de l'an passé a été 30 % au-dessus de la tendance (pic de fêtes).
1. Tendance pour décembre (8 mois après avril) : 112 + 8 × 4 = **144 k€**.
2. Facteur saisonnier de décembre : × 1,30 → 144 × 1,30 = **187,2 k€**.
3. Sans saisonnalité, la prévision de décembre serait sous-estimée de 187,2 − 144 = 43,2 k€.

### Exemple pas à pas — driver-based
Dépense actuelle 140 k€/mois pour 3,5 M transactions ; le marketing prévoit **+60 %** de transactions au semestre suivant.
1. Coût unitaire actuel = 140 000 ÷ 3 500 000 = **0,04 €** par transaction (40 € pour 1 000).
2. Volume futur = 3,5 M × 1,6 = **5,6 M** transactions/mois.
3. Prévision brute = 5 600 000 × 0,04 = **224 k€/mois**.
4. Ajustement : si l'historique montre des **économies d'échelle** (coût unitaire −5 % quand le volume augmente fortement), 224 × 0,95 = **212,8 k€/mois**.
5. Une prévision trend-based (+4 k€/mois) aurait donné bien moins : elle **ne voit pas** la campagne marketing.

### Exemple pas à pas — rolling forecast
- Fin mars, on prévoit avril → mars de l'année suivante (12 mois glissants). Fin avril, on **remplace** la valeur réelle d'avril, on ajoute avril de l'année suivante et on **re-prévoit** les 11 autres mois.
- Chaque re-prévision produit un **Forecast Drift Rate** (voir plus bas).

### Choisir la méthode
| Indice dans l'énoncé | Méthode attendue |
|---|---|
| « Stable depuis 2 ans », « même profil chaque année » | **Trend-based** |
| « Utilisateurs actifs », « commandes », « transactions » comme base | **Driver-based** |
| « Re-prévu chaque mois sur 12 mois glissants » | **Rolling** |
| « Une seule prévision pour l'exercice, jamais ajustée » | *Static* (immature) |
| « Workload pas encore migré », « licences hors facture cloud » | *Special projects* / estimation superposée |
| Organisation Run | **Combinaison** rolling + trend + driver |

## Run combines all three (maturité)
| Niveau | Indicateurs (page actuelle) |
|---|---|
| **Crawl** | Peu de sources de données et d'outils ; modèles **manuels / ad hoc**, surtout fondés sur l'**historique** ; analyse d'écart **manuelle** ; visibilité **agrégée** (BU ou centre de coût) ; **Engineering et Operations non impliqués** |
| **Walk** | Prévision suivie face à l'usage réel et **utilisée pour fixer les budgets** ; inclut **rate optimization et commitment discounts** ; modèles **rolling et trend-based** ; mises à jour régulières mais **manuelles** ; parties prenantes ont accès aux prévisions ; prévisions qui **complètent** les données comptables ; le FinOps revoit seuils et tendances |
| **Run** | **Politique globale de métadonnées d'allocation** (pas de coût non alloué) ; prévisions sur usage **ajusté des remises et amorti**, incluant l'**usage optimization** ; modèles **rolling + trend-based + driver-based** ; alignées sur les constructions d'allocation ; visibilité fine liée aux KPIs ; **source unique de vérité** temps réel ; **flux automatisé** vers les systèmes comptables |

- Ancienne page Forecasting : mêmes grandes lignes, plus des **seuils chiffrés** (20 / 15 / 12 %) et des cibles d'allocation (**≥ 80 %** en Crawl, **≥ 90 %** en Run). Elle citait aussi une répartition State of FinOps 2024 : Crawl 48,2 %, Walk 32,8 %, Run 19 %.
- Le modèle de maturité général : [fiche Maturity Model](../02-phases-maturite/05-maturity-model.md).

### Personas
| Persona | Rôle |
|---|---|
| **FinOps Practitioner** | Co-construit la **stratégie** de prévision ; fixe échéances et fréquence de mise à jour ; produit des prévisions fines ; **compare l'évitement projeté aux résultats** ; aide à définir les KPIs ; accompagne les équipes en dépassement ; fournit les données au budget ; rapporte **prévision, budget et réel** face aux KPIs d'écart |
| **Finance** | Fixe le **calendrier et la fréquence** des prévisions ; produit des prévisions fines ; aide aux KPIs ; rapporte par dimensions business et l'écart budget / réel / prévision |
| **Product** | Estime coût et valeur sur le cycle de vie ; définit des KPIs d'efficacité produit ; **fixe les seuils d'écart** de ses lignes de produit ; affine les prévisions avec Engineering |
| **Engineering** | Surveille les prévisions face aux budgets ; identifie les optimisations avec le FinOps ; **fait approuver** les changements prévus qui **dégradent** les projections |
| **Leadership** | Surveille l'impact business ; **fixe les seuils d'écart** alignés sur les objectifs ; arbitre quand une prévision menace un budget prioritaire ; assure la communication FinOps ↔ BU |
| **Procurement** | Surveille les prévisions qui **dépassent les budgets** dans son périmètre (impact sur engagements et contrats) |

### Mesures de succès
- Modèles sur usage **ajusté des remises et amorti**.
- Tendances prévision vs réel **dans un seuil d'écart convenu**.
- **Alertes** aux parties prenantes quand le seuil est dépassé ou qu'un dépassement de budget est probable.
- **Prévisions intermédiaires** qui mettent à jour les budgets quand les business drivers changent.
- Équipes et BU gèrent leur budget à partir des prévisions.

## Accuracy and drift rate (les KPIs)
### Forecast Accuracy Rate (Spend)
- **Formule** : (dépense prévue − dépense réelle) ÷ dépense prévue, sur une période.
- On divise par la **prévision** (la référence), jamais par le réel.
- Signe : **négatif** = réel **au-dessus** de la prévision. Convention inverse fréquente : (Actual − Forecast) ÷ Forecast → même valeur absolue, signe opposé. On compare la **valeur absolue** au seuil.
- Sources : données de facturation du fournisseur, documents de prévision.

**Exemple pas à pas** : prévision trimestrielle 200 000 $, réel 230 000 $.
1. Écart = 200 000 − 230 000 = −30 000 $.
2. Taux = −30 000 ÷ 200 000 = **−15 %** (réel 15 % au-dessus).
3. Erreur fréquente : −30 000 ÷ 230 000 = −13 % (division par le réel) → **faux**.

### Variantes
| KPI | Formule | Particularité |
|---|---|---|
| **Forecast Accuracy Rate (Usage)** | (utilisation prévue − utilisation réelle) ÷ utilisation prévue | Mesurer **par service, catégorie, sous-catégorie ou SKU** |
| **Forecast Accuracy Rate for Carbon Emissions** | Même formule appliquée aux **émissions** | Sources : facturation + source de données carbone |

Exemple Usage : 50 000 vCPU-heures prévues, 46 000 consommées → (50 000 − 46 000) ÷ 50 000 = **+8 %** (sous-consommation : attention aux engagements sur-dimensionnés, voir [Rate Optimization](../05-optimize-usage-cost/03-rate-optimization.md)).

### Forecast Drift Rate
- **Formule** : (nouvelle prévision − prévision précédente) ÷ prévision précédente.
- Mesure la **stabilité** du modèle : variations dues aux changements de priorités, aux fluctuations de workload, au **rightsizing** et aux effets des **commitment discounts**.
- Le **%** est l'indicateur principal, le montant complète ; chaque organisation fixe ses seuils.

**Exemple pas à pas** : prévision annuelle faite en janvier 1 200 k€ ; re-prévision d'avril 1 290 k€.
1. Dérive = (1 290 − 1 200) ÷ 1 200 = 90 ÷ 1 200 = **+7,5 %**.
2. Re-prévision de juillet 1 260 k€ → (1 260 − 1 290) ÷ 1 290 = **−2,3 %** : le modèle se stabilise.

### Tableau de suivi complet (exemple)
| Mois | Prévision | Réel | Accuracy (F − A) ÷ F | Dans ±10 % ? |
|---|---|---|---|---|
| Avr. | 120 k€ | 124 k€ | (120 − 124) ÷ 120 = −3,3 % | Oui |
| Mai | 126 k€ | 132 k€ | (126 − 132) ÷ 126 = −4,8 % | Oui |
| Juin | 130 k€ | 140 k€ | (130 − 140) ÷ 130 = **−7,7 %** | Oui, mais tendance à surveiller |

- Le réel dépasse la prévision **trois mois de suite** : biais systématique → le modèle trend-based ignore un driver ; passer en driver-based.

### Les seuils chiffrés : qui dit quoi
| Source | Crawl | Walk | Run |
|---|---|---|---|
| Page **Forecasting actuelle** | — | — | — (« chaque organisation définit son écart acceptable ») |
| **Ancienne** page Forecasting : écart max prévision vs réel | 20 % | 15 % | 12 % |
| Page **Maturity Model** (exemples illustratifs) | < 20 % | < 10 % | < 5 % |
| Page **Budgeting** actuelle : écart **budget** vs réel | 20 % | 15 % | 12 % |

## Tableaux de comparaison / de décision
| | Forecast | Budget |
|---|---|---|
| Nature | **Promesse** des propriétaires de délivrer de la valeur pour une dépense | **Engagement** de l'organisation à financer |
| Mise à jour | Fréquente (rolling, intermédiaire) | Plus statique (annuel → trimestriel glissant) |
| Données | Quasi temps réel | Fixé au cycle |
| KPI d'écart | Forecast Accuracy Rate | Budget vs Actual, Budget vs Forecast |

| Question de l'examen | Réponse |
|---|---|
| Méthode caractéristique de Run | Rolling + trend + driver |
| Méthode caractéristique de Crawl | Historique, manuelle, ad hoc |
| Quoi après une prévision acceptée ? | La tenir **ou** demander du *variance funding* |
| Qui fixe les seuils d'écart ? | **Leadership** et **Product** (pour leurs lignes) |
| Donnée à privilégier | **Amortie et ajustée des remises** |

## Pièges d'examen
- « Le Forecasting impose 20/15/12 % » → **piège de version** : chiffres de l'**ancienne** page ; aujourd'hui 20/15/12 est sur la page **Budgeting** (budget vs réel). Si une question les attribue au forecasting, la réponse attendue reste 20/15/12.
- Diviser l'écart par le **réel** → faux : on divise par la **prévision**.
- « Prévoir sur le coût facturé brut » → à éviter : données **amorties et ajustées des remises**.
- « Une prévision trend-based capte une campagne marketing » → **faux** : il faut un **driver-based**.
- « Driver-based peut prévoir un workload pas encore migré » → **faux** : c'est une limite explicite ; on superpose une **estimation**.
- « En Run, on choisit la meilleure des trois méthodes » → **faux** : on les **combine**.
- « Engineering n'a pas à intervenir dans la prévision » → c'est un indicateur **Crawl** ; en Run il fait approuver les changements qui dégradent la prévision.
- « Une prévision statique annuelle est la cible » → **faux** : rolling.
- « La prévision acceptée est indicative » → **faux** : le propriétaire doit la tenir ou demander du *variance funding*.

## Questions flash
1. Définition officielle du Forecasting ?
<details><summary>Réponse</summary>

Créer un **modèle** du coût et de la valeur futurs attendus des systèmes IT, par des méthodes statistiques, à partir de l'historique, des changements prévus et des métriques associées.
</details>

2. Quelles capabilities alimentent le Forecasting, et laquelle reçoit sa sortie ?
<details><summary>Réponse</summary>

Entrées : **Reporting & Analytics** (coût, usage) et **Planning & Estimating** (estimations). Sortie : **Budgeting**.
</details>

3. Quelle méthode utiliser quand la dépense suit le nombre de comptes actifs ?
<details><summary>Réponse</summary>

**Driver-based**.
</details>

4. Méthodes du niveau Run ?
<details><summary>Réponse</summary>

Combinaison **rolling + trend-based + driver-based**, sur données amorties et ajustées des remises, incluant l'usage optimization.
</details>

5. Prévision 80 k€, réel 92 k€ : Forecast Accuracy Rate ?
<details><summary>Réponse</summary>

(80 − 92) ÷ 80 = **−15 %** (réel 15 % au-dessus de la prévision).
</details>

6. Prévision précédente 500 k€, nouvelle 540 k€ : Forecast Drift Rate ?
<details><summary>Réponse</summary>

(540 − 500) ÷ 500 = **+8 %**.
</details>

7. Que doit faire un propriétaire dont la prévision acceptée va être dépassée ?
<details><summary>Réponse</summary>

La tenir (optimiser) **ou** chercher un financement complémentaire (*variance funding*).
</details>

8. Quel seuil d'écart la page Forecasting actuelle impose-t-elle ?
<details><summary>Réponse</summary>

**Aucun** : chaque organisation définit son écart acceptable (20/15/12 vient de l'ancienne page).
</details>

9. Quelle limite a le trend-based ?
<details><summary>Réponse</summary>

Il ne capte pas les **événements hors tendance** (lancement, campagne) ; il doit intégrer la saisonnalité.
</details>

10. Quelle persona surveille les prévisions qui dépassent le budget en raison de ses engagements fournisseurs ?
<details><summary>Réponse</summary>

**Procurement**.
</details>

## Sources
- https://www.finops.org/framework/capabilities/forecasting/ — définition, 3 blocs, maturité, personas, mesures de succès, KPIs, entrées / sorties, Shift Left
- https://www.finops.org/framework/previous-capabilities/forecasting/ — ancienne version : méthodes (trend, driver, rolling, static, special projects), seuils 20/15/12, allocation 80/90 %
- https://www.finops.org/framework/maturity-model/ — exemples < 20 / < 10 / < 5 %
- https://www.finops.org/kpi/forecast-drift-rate/ — Forecast Drift Rate
- https://www.finops.org/wg/finops-kpis/ — KPI Library (variantes Usage et Carbon)
- https://www.finops.org/assets/terminology/ — Forecast, Demand driver, Forecast Risk Prevention
- https://focus.finops.org/docs/specification/v1-4/features/cost-comparison/ — BilledCost (vue trésorerie) vs EffectiveCost (vue amortie)
