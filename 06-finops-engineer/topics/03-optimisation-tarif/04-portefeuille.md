# Gérer un portefeuille d'engagements — FinOps Certified Engineer
> Fiche détaillée du sujet « Portefeuille » de la mind map de [03 — Optimiser le tarif](../03-optimisation-tarif.md). Domaine officiel : **Optimizations** (thème du cours, côté tarif) et **Data-Driven Decision Making** ; capability **Rate Optimization** du domaine *Optimize Usage & Cost*.

## L'essentiel en 5 lignes
- **Couvrir le plancher** : la baseline se mesure sur la courbe **horaire** (le minimum stable), pas sur la moyenne ; une tranche d'engagement au niveau *x* n'est rentable que si l'usage dépasse *x* plus de **(1 − d)** du temps.
- **Taille avant tarif, mais n'attends pas** : optimiser l'usage d'abord, puis engager tout de suite la base qui survivra aux optimisations connues ; attendre la fin coûte plus cher qu'un engagement partiel.
- **Échelonner** (*laddering*) : *« Commitment purchases are spread over the year to allow for flexibility »* ; des achats par petites tranches, décidés sur un usage **observé**, qui expirent à intervalles réguliers : pas de « falaise d'expiration ».
- **Achat centralisé** : *« Analysis and management is done centrally using a holistic view »* ; l'équipe FinOps est *« the primary driver coordinating purchases »* ; les équipes d'ingénierie fournissent prévisions et roadmap, pas des achats isolés.
- **Chargeback équitable** : le fournisseur applique la remise là où elle rapporte le plus ; trois méthodes (bénéfice suit l'usage, répartition **proportionnelle** = **même ESR pour tous**, tarif on-demand + pot central) et une règle explicite pour le **vide**.

## Couvrir le plancher
### Optimiser l'usage d'abord, sans attendre la fin
1. Rightsizing, extinction, nettoyage : on ne réserve pas une ressource surdimensionnée (voir [Rightsizing](../02-optimisation-usage/02-rightsizing.md)).
2. Mais l'optimisation n'est jamais finie : engager **dès maintenant** la part de la base qui **survivra** aux optimisations connues.
3. « Les remises réduisent le tarif, pas le gaspillage » (formule de la séquence Microsoft) : un coupon sur une VM inutile reste du gaspillage.

### Mesurer la baseline
- Partir de l'usage **horaire** éligible en ODE sur 30 à 60 jours ; comparer plusieurs fenêtres (Azure calcule ses recommandations sur **7, 30 et 60 jours**).
- La **moyenne** inclut les pics → sur-engagement. Le **plancher** (minimum stable, ou un percentile bas) est la base de l'engagement.
- Retirer de la baseline : les ressources en fin de vie, les migrations prévues, les workloads candidats au Spot.

### La règle marginale
Une tranche d'engagement entre *x* et *x + Δ* coûte (1 − d) × Δ **toutes** les heures, et ne rapporte Δ que pendant les heures où l'usage dépasse *x + Δ*. Elle est rentable si la part de ces heures dépasse **1 − d**. C'est la traduction chiffrée du principe de la FinOps Foundation : l'optimum est atteint quand le vide ajouté dépasse l'économie ajoutée.

### Calcul : profil à trois paliers
Mois de 720 h ; remise 1 an spend-based **30 %**. Usage ODE : **60 $/h** pendant 480 h (socle), **90 $/h** pendant 220 h (jours ouvrés), **130 $/h** pendant 20 h (clôture). ODE mensuel = 480 × 60 + 220 × 90 + 20 × 130 = **51 200 $**.

| Engagement (ODE $/h) | 60 | 90 | 130 |
|---|---|---|---|
| Coût (× 720 h × 0,7) | 30 240 | 45 360 | 65 520 |
| Usage couvert | 43 200 | 50 400 | 51 200 |
| Coverage | 84,4 % | 98,4 % | 100 % |
| Utilization | **100 %** | 77,8 % | 54,7 % |
| On-demand restant | 8 000 | 800 | 0 |
| Dépense totale | **38 240** | 46 160 | 65 520 |
| **ESR** | **25,3 %** | 9,8 % | −28,0 % |
| Break-even (12 × 0,7 ÷ U) | 8,4 mois | 10,8 mois | 15,4 mois |

- Tranche 60 → 90 : utilisée 240 h sur 720 = **33 %** du temps < 70 % → perte. **Optimum = 60 $/h ODE**, soit **42 $/h** à saisir pour un savings plan.
- Avec un 3 ans à 50 % : seuil 50 % ; 33 % < 50 % → optimum toujours 60. Il faudrait une remise > **66,7 %** pour couvrir jusqu'à 90.

### Calcul : risque de migration
15 $/h du socle pourraient migrer vers du serverless au mois 7, probabilité 50 % (le profil devient 45 / 75 / 115).
- Tranche 45 → 60 sans migration : 15 × 720 − 0,7 × 15 × 720 = **+3 240 $/mois**.
- Après migration : elle ne sert que 240 h → 3 600 − 7 560 = **−3 960 $/mois**.
- Espérance sur 12 mois : 6 × 3 240 + 0,5 × 6 × 3 240 + 0,5 × 6 × (−3 960) = **+17 280 $** → engager **60**.
- Seuil : 38 880 − 43 200 × p = 0 → p = **90 %**. Il faut une migration quasi certaine pour s'arrêter à 45.

### Superposer les leviers (« mille-feuille »)
| Couche de la courbe | Levier |
|---|---|
| Socle le plus stable, architecture figée | Resource-based (RI, reservation, CUD) |
| Couche durable mais qui change de forme | Spend-based (savings plan, flex CUD) |
| Pics journaliers et saisonniers | On-demand + autoscaling |
| Batch interruptible | Spot |

## Échelonner les achats
### Pourquoi
- Chaque achat se fait sur un usage **observé** et stabilisé, pas sur une prévision lointaine.
- Des engagements **expirent régulièrement** : on réévalue souvent, on ne subit pas une « falaise » où tout le portefeuille expire le même mois.
- L'imprévu (vague de migration annulée, décommissionnement) n'est jamais couvert par un achat déjà fait.

### Calcul : laddering sur 12 mois
Le plancher passe de **60** (T1) à **80** (T2), **100** (T3), **120** (T4) par vagues de migration ; même forme de profil (plancher sur 480 h, +30 sur 220 h, +70 sur 20 h) ; tranches 1 an à 30 %.

| Plan | Payé sur 12 mois | ESR | Waste |
|---|---|---|---|
| (a) Attendre, tout on-demand | 873 600 $ | 0 % | 0 |
| (b) 120 dès M1 | 761 760 $ | 12,8 % | 139 440 $ |
| (c) 60 seulement | 718 080 $ | 17,8 % | 0 |
| (d) **Ladder** 60 à M1, +20 à M4, M7, M10 | **640 320 $** | **26,7 %** | 0 |

- Vérification (d) : coût mensuel = 0,7 × 720 × plancher + 8 000 $ d'on-demand (les deux paliers au-dessus du plancher) ; 3 × (504 × (60 + 80 + 100 + 120) + 4 × 8 000) = **640 320 $**.
- Vague 4 annulée : (b) paie 747 360 $ (ESR 10,0 %) ; (d) n'achète pas la tranche de M10 → 610 080 $ (ESR 26,5 %, zéro vide).
- Expirations en année 2 : fin M12 (60, soit 50 % du portefeuille), fin M15, M18, M21 (20 chacune). Pour lisser la grosse tranche : la renouveler en deux moitiés (par exemple 30 en 1 an, 30 en 3 ans si le socle est sûr).

### Surveiller en continu
- Utilisation et couverture suivies **chaque jour** (le Framework attend une détection de la vacancy au jour près ; Azure : attendre la fenêtre de 48 h).
- Alertes sur les **baisses d'utilisation** et **avant les expirations** (Azure envoie des notifications d'expiration prochaine aux propriétaires et administrateurs de reservations).
- Décider du renouvellement **en amont** : les savings plans Azure ne se renouvellent **pas** automatiquement par défaut ; une expiration non anticipée bascule l'usage en on-demand du jour au lendemain.
- Automatisation : recommandations par API (*Benefit Recommendations*, *Reservation Recommendations* chez Azure ; Cost Explorer API chez AWS), voir [Automatisation](../05-automatisation-gouvernance/06-remediation.md).

### Séquence recommandée par Microsoft
1. **Rightsizer** l'usage.
2. **Échanger** les reservations sous-utilisées (tant que c'est permis, voir [Règles](05-regles.md)).
3. **Trade-in** vers un savings plan si l'usage varie.
4. Acheter des **reservations** pour le stable.
5. Compléter par un **savings plan** dimensionné sur la baseline nettoyée.
- Attendre **au moins 3 jours** entre l'achat d'un savings plan et d'une reservation (le temps que les recommandations intègrent l'achat) ; ne pas acheter les deux en même temps.

### Lire une recommandation (Azure Advisor)
| Point | Ce que dit la documentation |
|---|---|
| Méthode | Simulation des coûts avec et sans reservation sur 7, 30, 60 jours ; recommande la quantité qui **maximise l'économie** (pas 100 % d'utilisation) |
| Scope | Advisor : **une seule subscription** ; vue billing account / billing profile dans *Reservations → Add* |
| Terme | **3 ans** quand il existe, sinon 1 an |
| Prix | Inclut les remises négociées |
| Achat récent | Recommandation shared : jusqu'à **5 jours** pour disparaître après achat |

Exemple : 30 jours de D4s_v5 ; 4 VMs 15 % du temps, 6 VMs 45 %, 8 VMs 30 %, 10 VMs 10 % ; PAYG 0,200 $/h, reservation 3 ans 0,088 $/h (remise 56 %, seuil 44 %).

| Quantité | VMs couvertes en moyenne | Utilization | Économie annuelle |
|---|---|---|---|
| 4 | 4,0 | 100 % | 3 925 $ |
| **6** | 5,7 | 95 % | **5 361 $** |
| 8 | 6,5 | 81,3 % | 5 221 $ |
| 10 | 6,7 | 67 % | 4 030 $ |

Les 7e et 8e reservations ne servent que 40 % du temps (< 44 %) : **6** est l'optimum. Avant d'acheter : vérifier le scope (doublons entre subscriptions), comparer 1 an et savings plan, confronter à la roadmap (migration vers AKS ou serverless ?), vérifier les achats récents et la politique d'échange après le 01/02/2027.

## Achat centralisé
### Ce que dit le Framework
- Gestion **centrale** avec une vue d'ensemble du parc, pas par sous-compte ; l'équipe FinOps centrale coordonne les achats spend-based et resource-based, **même ceux achetés par d'autres équipes**.
- Paper *Commitment Discounts Overview* : les pratiques qui réussissent sont **en général centralisées** et les équipes d'ingénierie ne devraient pas acheter leurs propres engagements ; le modèle **décentralisé** a un avantage : l'équipe qui porte le vide est plus motivée à valider ses prévisions.

| | Centralisé | Décentralisé |
|---|---|---|
| Vue | Portefeuille global, partage maximal | Silo par équipe |
| Utilisation | Plus élevée (scope shared) | Plus faible, doublons |
| Responsabilité des prévisions | Diluée (à compenser par la règle du vide) | Forte |
| Expertise | Concentrée (calculs, contrats, timing) | Dispersée |

### Contrôles techniques
| Fournisseur | Restreindre l'achat aux acheteurs centraux |
|---|---|
| Azure | Rôles intégrés **Owner** / **Reservation Purchaser** / *Savings plan purchaser* ; politique **Reserved Instances** désactivée dans l'EA ou le billing profile MCA (les admins de facturation gardent le droit d'acheter) |
| AWS | Politiques IAM / SCP refusant par exemple `ec2:PurchaseReservedInstancesOffering` et `savingsplans:CreateSavingsPlan` hors du compte acheteur (à adapter) ; achats depuis le compte de gestion ou un compte dédié |
| Google | Achat des spend-based au niveau du billing account ; rôles de facturation |

### Qui fait quoi
| Persona | Rôle dans le portefeuille |
|---|---|
| **FinOps Practitioner** | Analyse, recommandation, achat, suivi des KPIs |
| **Engineering** | Besoins de ressources et de flexibilité, roadmap (migrations, fin de vie), alerte en cas de changement |
| **Finance** | Budget, upfront ou mensuel, approbation, traitement comptable de l'amortissement |
| **Procurement** | Contrats et remises négociées |
| **Leadership** | Appétit pour le risque (1 an ou 3 ans, cible de couverture) |

## Chargeback équitable
### Le problème
Avec un scope partagé, le fournisseur applique la remise à l'usage où elle rapporte le plus. L'équipe qui a « justifié » l'achat peut ne rien voir, une autre peut en profiter sans l'avoir demandé. Il faut une règle d'allocation **explicite**, décidée **avant** l'achat et communiquée (éviter le *bill shock*).

### Méthodes
| Méthode | Principe | + | − |
|---|---|---|---|
| **Bénéfice suit l'usage** | Chaque équipe paie le coût **amorti** de ses lignes couvertes (`EffectiveCost` en FOCUS) | Natif, simple | Équipes « chanceuses » et « malchanceuses » selon l'algorithme d'application |
| **Répartition proportionnelle** | Coût total (engagements + on-demand éligible) réparti au prorata de l'usage éligible en ODE | **Même ESR pour tous** | Moins lisible ligne à ligne |
| **On-demand + pot central** | Équipes facturées au tarif on-demand ; l'économie finance la pratique FinOps ou est redistribuée | Finance l'équipe centrale | Masque le vrai coût unitaire |

Le paper *Commitment Discounts Overview* cite trois options : imputer là où la remise s'applique, **partager également** dans l'organisation (fréquent en achat centralisé), **financer** l'équipe FinOps avec les économies.

### Calcul : deux équipes
Savings plan à **7 000 $/mois** couvrant 10 000 $ ODE. Équipe A : 8 000 $ ODE, entièrement couverts. Équipe B : 4 000 $ ODE, dont 2 000 couverts.
- **Bénéfice suit l'usage** : A paie 8 000 × 0,7 = 5 600 $ (ESR 30 %) ; B paie 2 000 × 0,7 + 2 000 = 3 400 $ (ESR 15 %).
- **Proportionnel** : total 9 000 $ pour 12 000 $ ODE (ESR global 25 %) → A paie 6 000 $, B 3 000 $, **ESR 25 % chacun**.

### Qui porte le vide ?
| Option | Effet |
|---|---|
| Le **central** (achat central) | Incite à partager le scope ; les équipes ne sont pas pénalisées |
| L'**équipe demandeuse** | Responsabilise ses prévisions ; risque de réticence à engager |

Liens : [Allocation](../01-comprendre-couts-allocation/05-allocation.md) et, pour les bases du showback, la fiche FOCP [Showback & Chargeback](../../../03-finops-practitioner/topics/03-understand-usage-cost/04-showback-chargeback.md).

## Tableaux de comparaison / de décision
| Situation | Décision |
|---|---|
| Courbe avec un plancher net et des pics | Engager le **plancher** ; pics en on-demand |
| Tranche au-dessus du plancher utilisée 40 % du temps, remise 30 % | **Ne pas** l'acheter (40 % < 70 %) |
| Migration incertaine d'une partie du socle | Calculer l'espérance ; souvent engager quand même si p < seuil |
| Croissance par vagues | **Ladder** : une tranche par vague stabilisée |
| 50 % du portefeuille expire le même mois | Renouveler en plusieurs tranches et termes |
| Équipes qui se plaignent de ne pas voir la remise | Répartition **proportionnelle** |
| Équipes qui achètent leurs propres RI | Centraliser, restreindre par rôle ou politique |

## Pièges d'examen
- Acheter des engagements **avant** toute optimisation d'usage… ou attendre la fin de toutes les optimisations.
- Prendre la **moyenne** comme baseline.
- Viser 100 % de couverture : l'objectif est l'**ESR maximal**, la couverture optimale s'arrête au plancher (ou un peu au-dessus si la remise est forte).
- Un gros achat annuel unique : falaise d'expiration et achat sur prévision.
- Laisser chaque équipe acheter ses engagements : doublons, faible utilisation.
- Allouer la remise « là où le fournisseur l'a mise » sans règle : iniquité perçue.
- Suivre la recommandation du fournisseur sans la confronter à la roadmap et au scope.
- Acheter une reservation et un savings plan le même jour (attendre **3 jours**).

## Questions flash
1. Sur quoi dimensionner un engagement : moyenne ou plancher ?
<details><summary>Réponse</summary>

Le **plancher** stable de la courbe horaire.
</details>

2. Remise 30 %, tranche marginale utilisée 33 % du temps : l'acheter ?
<details><summary>Réponse</summary>

Non : 33 % < **70 %** (1 − 0,30).
</details>

3. Pour couvrir 60 $/h ODE avec un savings plan à 30 %, quel montant saisir ?
<details><summary>Réponse</summary>

60 × 0,7 = **42 $/h**.
</details>

4. Pourquoi échelonner les achats ?
<details><summary>Réponse</summary>

Pour acheter sur de l'usage **observé** et avoir des expirations régulières qui permettent d'ajuster le portefeuille ; pas de falaise d'expiration.
</details>

5. Quelle méthode de chargeback donne le même ESR à toutes les équipes ?
<details><summary>Réponse</summary>

La **répartition proportionnelle** du coût total au prorata de l'usage éligible en ODE.
</details>

6. Qui coordonne les achats d'engagements selon le Framework ?
<details><summary>Réponse</summary>

L'équipe **FinOps centrale**, même pour les achats faits par d'autres équipes.
</details>

7. Combien de jours attendre entre l'achat d'un savings plan et celui d'une reservation Azure ?
<details><summary>Réponse</summary>

**Au moins 3 jours**.
</details>

8. Advisor recommande-t-il la quantité qui donne 100 % d'utilisation ?
<details><summary>Réponse</summary>

Non : celle qui **maximise l'économie**, calculée au scope d'une subscription et en 3 ans par défaut.
</details>

9. Un avantage du modèle décentralisé cité par la FinOps Foundation ?
<details><summary>Réponse</summary>

L'équipe responsable du vide est plus motivée à **valider ses prévisions**.
</details>

10. Comment empêcher les équipes d'acheter des reservations Azure elles-mêmes ?
<details><summary>Réponse</summary>

Désactiver la politique **Reserved Instances** de l'EA / du billing profile et limiter les rôles **Reservation Purchaser** au central.
</details>

## Sources
- https://www.finops.org/framework/capabilities/rate-optimization/ — achats étalés sur l'année, gestion centrale, coordination par FinOps, personas
- https://www.finops.org/wg/commitment-based-discounts-overview/ — optimum (vide ajouté contre économie ajoutée), centralisé vs décentralisé, options d'allocation
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/reserved-instance-purchase-recommendations — 7 / 30 / 60 jours, quantité maximisant l'économie, scope Advisor, 3 ans, 3 jours, 5 jours
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepare-buy-reservation — rôles d'achat, politique Reserved Instances, notifications d'expiration
- https://learn.microsoft.com/en-us/azure/cost-management-billing/savings-plan/discount-application — renouvellement automatique désactivé par défaut, 48 h
- https://learn.microsoft.com/en-us/azure/cost-management-billing/savings-plan/savings-plan-overview — recommandations de savings plan
- https://docs.aws.amazon.com/savingsplans/latest/userguide/sp-applying.html — préférences de partage
