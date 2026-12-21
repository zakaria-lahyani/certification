# Comment un engagement s'applique — FinOps Certified Engineer
> Fiche détaillée du sujet « Application » de la mind map de [03 — Optimiser le tarif](../03-optimisation-tarif.md). Domaine officiel : **Optimizations** (thème du cours, côté tarif) ; capability **Rate Optimization** du domaine *Optimize Usage & Cost*.

## L'essentiel en 5 lignes
- Un engagement s'applique **heure par heure**, automatiquement, à l'usage éligible qui tourne : *use-it-or-lose-it*, l'heure non consommée est **perdue** (exceptions : DBCU Databricks consommables sur tout le terme, Flexible Savings Plans Google sur une fenêtre **mensuelle**).
- **Resource-based avant spend-based** chez les trois fournisseurs : RI → EC2 Instance SP → Compute SP (AWS) ; reservations → savings plans (Azure) ; resource-based CUD → flex CUD → on-demand (Google). Raison : le plus restrictif ne peut servir qu'à cet usage, l'appliquer d'abord réduit le vide.
- À l'intérieur d'un plan spend-based : usage au **plus fort % de remise d'abord** ; Azure applique aussi le **3 ans avant le 1 an** et le **scope le plus restreint d'abord**, et recalcule sur une fenêtre glissante de **48 h**.
- **Scope** : AWS = compte acheteur d'abord, puis l'organisation selon les préférences de partage ; Azure = **RG → subscription → management group → shared**, rescope gratuit ; Google = projet ou billing account (partage par défaut pour les comptes créés depuis le **16/06/2026**).
- **Flexibilité de taille** : AWS **normalization factors** (small = 1, large = 4, xlarge = 8…) pour les RI **régionales**, appliquées de la plus petite à la plus grande taille ; Azure **ratios** dans un *instance size flexibility group* ; Google CUD en vCPU / mémoire, sans notion de taille.

## Vue d'ensemble
| | AWS | Azure | Google Cloud |
|---|---|---|---|
| Granularité | Horaire ; l'heure non consommée ne se reporte pas | Horaire, *use-it-or-lose-it* ; recalcul sur **48 h** | Horaire (flex CUD) ; **mensuelle** pour les FSP |
| Ordre entre familles | **RI**, puis **EC2 Instance SP**, puis **Compute SP** | **Reservations**, puis **savings plans** | **Resource-based CUD**, puis **flex CUD**, puis on-demand (éventuellement *sustained use discounts*) |
| Ordre dans un plan | Plus fort % d'économie ; à égalité, taux SP le plus bas | Plus fort % de remise ; plans **3 ans** d'abord ; **scope le plus restreint** d'abord | Critères d'utilisation propres à Google (non détaillés sur la page Cloud Run) |
| Cumul sur une même heure | Non | Non (mais ACD : le tarif le plus bas l'emporte) | Non : *« mutually exclusive »* |
| Scope | Compte acheteur, puis organisation (open / group / level sharing) | RG, subscription, management group, shared | Projet (resource-based) ou billing account |
| Taille | Normalization factor (RI régionale) | Ratio (*instance size flexibility*) | vCPU / mémoire |

## Resource avant spend
### Règle
- **AWS** : *« Savings Plans apply to your usage after the Amazon EC2 Reserved Instances (RI) are applied »* ; *« EC2 Instance Savings Plans are applied before Compute Savings Plans because Compute Savings Plans have broader applicability »*.
- **Azure** : *« Because reservation benefits are more restrictive than savings plan benefits and usually offer greater discounts, Azure applies reservation benefits first »*. Si une VM éligible au savings plan a une reservation compatible disponible, c'est la reservation qui est consommée.
- **Google** : (1) resource-based CUD, (2) compute flexible CUD sur l'usage restant, (3) on-demand, qui peut encore bénéficier des *sustained use discounts*. Une portion d'usage ne reçoit qu'une seule remise.

### Pourquoi c'est logique
Une RI m5 dans us-east-1 ne peut servir qu'à du m5 dans us-east-1 ; un Compute SP peut servir à n'importe quoi d'éligible. Si le SP consommait d'abord le m5, la RI resterait vide alors que le SP aurait pu couvrir du Fargate. L'ordre maximise l'utilisation globale du portefeuille.

### Exemple AWS (doc officielle, tarifs illustratifs)
Usage d'une heure : 4 × r5.4xlarge Linux (on-demand 1,00 $ ; Compute SP 0,70 $ = −30 % ; EC2 Instance SP 0,60 $ = −40 %), Fargate (−25 %), m5.24xlarge Windows (−18 %), Lambda (−15 % sur la durée, 0 % sur les requêtes). Total on-demand : **59,10 $**.

| Scénario | Engagements | Ce qui se passe |
|---|---|---|
| 1 | Compute SP 50 $/h | Tout l'usage au taux SP coûte 47,13 $ < 50 $ : tout est couvert, 2,87 $ d'engagement perdus |
| 2 | Compute SP 2 $/h | Appliqué au r5 (30 %, le plus fort) : 2 ÷ 0,70 ≈ **2,9** unités couvertes ; 1,1 unité à l'on-demand (1,14 $) ; total on-demand 56,24 $ |
| 3 | Compute SP 19,60 $/h | r5 d'abord (30 %), puis Fargate (25 %), mémoire (GB) avant vCPU (taux SP plus bas) ; reste on-demand : 32,70 $ |
| 4 | 2 RI r5.4xlarge + Compute SP 18,20 $/h | Les RI couvrent 2 r5 ; le SP couvre les 2 autres r5 puis Fargate |
| 5 | EC2 Instance SP r5 3 $/h + Compute SP 16,80 $/h | Le SP EC2 Instance couvre tout le r5 (2,40 $ < 3 $) ; le Compute SP passe à Fargate |

À noter dans le scénario 5 : l'EC2 Instance SP de 3 $/h n'utilise que 2,40 $ ; **0,60 $/h sont perdus** (utilisation 80 %) même si le Compute SP manque de place.

### Calcul : une heure avec RI et Compute SP
Usage : 10 instances X (1,00 $/h on-demand, Compute SP 0,70 $), Fargate 20 $ ODE (SP −25 %), Lambda 10 $ ODE (SP −15 %). ODE total = **40 $**. Engagements : 4 RI pour X (coût effectif 0,45 $/h chacune) et un Compute SP de **12 $/h**.
1. RI : couvrent 4 X → 4 × 0,45 = 1,80 $.
2. Compute SP sur le plus fort % (X, 30 %) : 6 × 0,70 = 4,20 $ ; reste 7,80 $ d'engagement.
3. Fargate (25 %) : 7,80 $ au taux SP = 7,80 ÷ 0,75 = **10,40 $ ODE** couverts ; reste 9,60 $ de Fargate à l'on-demand.
4. Lambda (15 %) : plus d'engagement, 10 $ à l'on-demand.
- Coût de l'heure = 1,80 + 12 + 9,60 + 10 = **33,40 $** → ESR = 1 − 33,40 ÷ 40 = **16,5 %**.
- Coverage = (4 + 6 + 10,40) ÷ 40 = **51 %** ; utilisation du SP = **100 %**.

## Plus forte remise d'abord
### Dans un savings plan
- **AWS** : *« Your Savings Plans apply to the usage with the highest savings percentage first »* ; à égalité, à l'usage dont le **taux SP est le plus bas**. Le plan s'applique jusqu'à épuisement de l'engagement ou de l'usage éligible.
- **Azure** : *« Azure first applies the benefit to the product with the greatest savings plan discount »* ; Azure multiplie le taux du plan par l'usage et le déduit de l'engagement horaire, jusqu'à épuisement.
- Conséquence : le gain d'un savings plan **dépend du mix** d'usage de l'heure ; deux heures avec le même ODE peuvent donner des économies différentes.

### Entre plusieurs savings plans Azure
- Plusieurs termes : le plan **3 ans** s'applique d'abord (meilleur taux).
- Plusieurs scopes : le plan au **scope le plus restreint** s'applique d'abord (réduit le risque de vide).

### Remise négociée (ACD) contre savings plan
Si un tarif négocié (*Azure consumption discount*) est plus bas que le taux du savings plan, Azure applique **le tarif ACD**, et ce montant est déduit de l'engagement horaire. Toujours le meilleur prix, mais le plan peut alors couvrir plus d'usage que prévu.

### Fenêtre de 48 h (Azure)
Le calcul d'une heure intègre l'usage arrivé **jusqu'à 48 h après** : pendant cette fenêtre, les charges peuvent changer et l'utilisation affichée peut dépasser 100 %. Ne pas déclencher d'alerte d'utilisation sur des données de moins de 48 h.

### Google : démarrage et fenêtre
- Flex CUD acheté entre les minutes 0 et 49 d'une heure : démarre à **l'heure suivante** ; entre 50 et 59 : à l'heure **d'après**.
- Flexible Savings Plans : engagement sur une **fenêtre mensuelle**, usage évalué heure par heure ; FSP acheté = début à l'heure suivante ; au-delà de l'engagement du mois, tarif on-demand.
- Resource-based CUD : démarre le **lendemain à 0 h** (heure du Pacifique).

## Scope partagé
### AWS
- RI et SP s'appliquent **d'abord au compte qui les possède**, puis aux autres comptes de l'organisation selon les préférences de partage :

| Préférence | Comportement |
|---|---|
| **Open sharing** (défaut) | Tous les comptes de l'organisation où le partage est activé |
| **Group sharing** | Comptes du groupe du propriétaire d'abord ; *prioritized* : puis le reste de l'organisation ; *restricted* : jamais hors du groupe |
| **Level sharing** | Comptes définis pour ce SP d'abord ; *prioritized* / *restricted* idem ; prévaut sur le group sharing |

- RI **zonales** : des RI zonales inutilisées d'un autre compte sont appliquées **avant** les RI régionales du compte lui-même, pour maximiser l'utilisation (*« all the accounts in the organization are treated as one account »*).
- La **capacité** d'une RI zonale n'est réservée que pour le compte propriétaire ; pour partager de la capacité : *On-Demand Capacity Reservations*.
- Désactiver le partage pour un compte : le compte ne reçoit plus et ne donne plus de remise ; utile pour isoler une entité juridique, coûteux en utilisation.

### Azure
| Scope | Applique la remise à | Ordre de traitement |
|---|---|---|
| **Single resource group** | Ressources du RG | 1 |
| **Single subscription** | Ressources de la subscription | 2 |
| **Management group** | Subscriptions du MG **et** du billing scope (toute la hiérarchie) | 3 |
| **Shared** | Subscriptions éligibles du contexte de facturation : **enrollment** (EA) ou **billing profile** (MCA), y compris plusieurs tenants Entra | 4 |

- **Rescoper est gratuit** : ce n'est pas une transaction commerciale, le terme ne change pas (*Reservations → Configuration*).
- **Split** : diviser une reservation de 10 VMs en 7 + 3 pour deux subscriptions ; mêmes dates de fin, pas de nouvelle transaction.
- Si toutes les subscriptions quittent un management group, la reservation passe **automatiquement en shared**.
- Passer de shared à single : seulement vers des subscriptions dont on est **Owner**, dans le même contexte de facturation.

```powershell
# Diviser une reservation (3 + 2) puis rescoper une partie
Split-AzReservation -ReservationOrderId <order-id> -ReservationId <res-id> -Quantity 3,2
Update-AzReservation -ReservationOrderId <order-id> -ReservationId <new-res-id> `
  -AppliedScopeType Single -AppliedScope /subscriptions/<sub-id>
```

### Google Cloud
- **Spend-based** (flex CUD, FSP, CUD par service) : acheté au niveau du **billing account**, s'applique à tous les projets qu'il paie.
- **Resource-based** : lié à un **projet** et une **région** ; partagé sur le billing account si le **partage de CUD** est activé (activable / désactivable à tout moment) ; **activé par défaut** pour les billing accounts créés **à partir du 16 juin 2026**.
- Attribution du bénéfice : *proportionnelle* ou *priorisée* pour le resource-based, proportionnelle seulement pour le spend-based.

### Arbitrage du scope
| Scope large (shared, organisation) | Scope étroit (RG, compte, projet) |
|---|---|
| **Utilisation maximale** : plus d'usage candidat | Remise attribuée à l'équipe qui a justifié l'achat |
| Allocation moins lisible : la remise va là où elle rapporte le plus | Risque de vide si l'équipe change ses ressources |
| Adapté à un **portefeuille central** | Adapté à un modèle décentralisé, ou à une entité isolée |

La règle d'allocation qui compense la dispersion du bénéfice est traitée dans [Portefeuille](04-portefeuille.md).

## Size flexibility
### AWS : normalization factors
Une RI **régionale** s'applique à toute la **famille**, quelle que soit la taille, de la **plus petite à la plus grande**, selon le facteur de normalisation. Attributs à faire correspondre : famille, tenancy, plateforme.

| Taille | Facteur | Taille | Facteur |
|---|---|---|---|
| nano | 0,25 | 2xlarge | 16 |
| micro | 0,5 | 4xlarge | 32 |
| small | 1 | 8xlarge | 64 |
| medium | 2 | 12xlarge | 96 |
| large | 4 | 16xlarge | 128 |
| xlarge | 8 | 24xlarge | 192 |

- Exemple officiel : 1 RI m3.2xlarge (16 unités) face à 2 m3.large (2 × 4) et 2 m3.xlarge (2 × 8) : couvre d'abord les 2 large (8 unités), puis **1** xlarge (8 unités) ; le second xlarge paie l'on-demand.
- Exemple officiel : 1 RI c4.large (4) face à 1 c4.xlarge (8) → **50 %** de l'instance couverte.
- **Pas de flexibilité** pour : RI zonales ; RI Windows, SQL Server, RHEL, SUSE ; tenancy dédiée ; certaines familles GPU et spécialisées (G4dn, G5, G6, P5, Inf1, Inf2…).
- Les bare metal ont le facteur de la taille virtualisée équivalente (i3.metal = 128 comme i3.16xlarge).

### Azure : instance size flexibility
- Une reservation VM *optimisée pour instance size flexibility* s'applique à toutes les tailles du même **instance size flexibility group**, selon un **ratio** (empreinte relative).
- Exemple officiel (groupe DSv2) : reservation Standard_DS4_v2 (ratio **8**) → couvre 8 DS1_v2 (ratio 1), ou 2 DS2_v2 + 1 DS3_v2 (2 + 2 + 4), ou **la moitié** d'une DS5_v2 (ratio 16).
- Ne s'applique pas entre groupes différents (DSv2 ≠ DSv2 High Memory) ni entre régions.
- Ratios : par API ou PowerShell (le fichier CSV historique n'est plus mis à jour depuis mai 2026).
- Alternative : ***capacity priority*** (scope single) : priorise la capacité, perd la flexibilité de taille.

### Google : pas de taille
Les CUD resource-based portent sur des **vCPU et de la mémoire** (et GPU, Local SSD) d'une série dans une région : toute VM de la série consomme le coupon, quelle que soit sa forme.

### Calcul : rightsizing et flexibilité
Une équipe détient 4 RI régionales m5.xlarge (4 × 8 = 32 unités). Après rightsizing, elle fait tourner 6 m5.large (6 × 4 = 24 unités).
- Utilisation = 24 ÷ 32 = **75 %** : la flexibilité de taille absorbe une partie du rightsizing.
- Si elle passe en m6i (autre famille), la RI m5 est **vide** : seul un Compute SP (ou une Convertible RI échangée) suit le changement de famille.

## Ce que voit la donnée (FOCUS)
| Ligne | Colonnes |
|---|---|
| Usage couvert | `PricingCategory = Committed`, `CommitmentDiscountStatus = Used`, `CommitmentDiscountId` renseigné, `BilledCost = 0`, `EffectiveCost` = coût amorti |
| Usage non couvert | `PricingCategory = Standard`, pas de `CommitmentDiscountId` |
| Capacité vide | `CommitmentDiscountStatus = Unused`, `EffectiveCost` = coût du vide, champs de ressource nuls |
| Achat | `ChargeCategory = Purchase`, `EffectiveCost = 0` |

Calculs détaillés dans [Métriques](03-metriques.md) ; colonnes dans [FOCUS](../01-comprendre-couts-allocation/04-focus.md).

## Tableaux de comparaison / de décision
| Question | Réponse |
|---|---|
| RI et SP peuvent couvrir la même instance : lequel s'applique ? | La **RI** (resource-based d'abord) |
| Deux savings plans Azure, 1 an et 3 ans ? | Le **3 ans** d'abord |
| Deux savings plans Azure, scope subscription et shared ? | Le **scope subscription** d'abord |
| Deux usages éligibles au même SP, 30 % et 18 % ? | Celui à **30 %** d'abord |
| Reservation Azure scope RG et une autre en shared ? | **RG** d'abord, puis shared |
| Utilisation qui baisse après une réorganisation des subscriptions ? | **Rescoper en shared** (gratuit) |
| Utilisation qui dépasse 100 % dans Cost Management aujourd'hui ? | Effet de la fenêtre de **48 h**, attendre |
| RI Windows qui ne couvre pas une taille supérieure ? | Pas de flexibilité de taille pour les RI Windows |

## Pièges d'examen
- Croire que l'engagement acheté en premier s'applique en premier : l'ordre dépend du **type** (resource avant spend), pas de la date.
- Croire que les remises d'une RI et d'un SP s'additionnent sur la même heure : **non**, une seule remise par portion d'usage.
- Penser qu'un SP s'applique d'abord à l'usage le plus cher en dollars : c'est le plus fort **pourcentage** d'économie.
- Oublier que l'heure non consommée est **perdue** (pas de report), sauf DBCU et fenêtre mensuelle des FSP.
- Croire que rescoper une reservation Azure relance le terme ou coûte des frais : **gratuit**, terme inchangé.
- Attendre une flexibilité de taille sur une RI **zonale**, Windows ou dédiée.
- Confondre ordre des **scopes** Azure (RG → subscription → MG → shared) et ordre des **plans** (3 ans avant 1 an, scope restreint d'abord).
- Analyser l'utilisation Azure sur des données de moins de **48 h**.
- Croire qu'une RI régionale réserve de la capacité : seule la **zonale** le fait (AWS).

## Questions flash
1. Ordre d'application chez AWS entre RI, EC2 Instance SP et Compute SP ?
<details><summary>Réponse</summary>

**RI**, puis **EC2 Instance SP**, puis **Compute SP** (du plus restrictif au plus large).
</details>

2. Dans un savings plan, quel usage est couvert en premier ?
<details><summary>Réponse</summary>

Celui qui a le **plus fort pourcentage de remise** ; à égalité chez AWS, celui dont le taux SP est le plus bas.
</details>

3. Ordre des scopes de reservation Azure ?
<details><summary>Réponse</summary>

**Resource group → subscription → management group → shared**.
</details>

4. Quel savings plan Azure s'applique d'abord entre un 1 an et un 3 ans ?
<details><summary>Réponse</summary>

Le **3 ans**.
</details>

5. Combien de m5.large une RI régionale m5.2xlarge couvre-t-elle ?
<details><summary>Réponse</summary>

**4** (16 ÷ 4).
</details>

6. Une reservation Standard_DS4_v2 (ratio 8) face à une DS5_v2 (ratio 16) ?
<details><summary>Réponse</summary>

Elle couvre **la moitié** du coût compute de la DS5_v2.
</details>

7. Que se passe-t-il pour l'engagement non consommé d'une heure ?
<details><summary>Réponse</summary>

Il est **perdu** (*use-it-or-lose-it*) et payé quand même.
</details>

8. Depuis quand le partage des CUD est-il activé par défaut chez Google ?
<details><summary>Réponse</summary>

Pour les billing accounts créés **à partir du 16 juin 2026**.
</details>

9. Pourquoi l'utilisation d'un savings plan Azure peut-elle dépasser 100 % temporairement ?
<details><summary>Réponse</summary>

Fenêtre de recalcul de **48 h** : l'usage arrivé en retard est réintégré et l'application est réoptimisée.
</details>

10. Une RI zonale inutilisée du compte C et une RI régionale du compte A : laquelle couvre d'abord une instance du compte A dans la zone de C ?
<details><summary>Réponse</summary>

La **RI zonale** de C : AWS l'applique avant la régionale de A pour maximiser l'utilisation ; la régionale de A couvre alors l'usage d'un autre compte.
</details>

## Sources
- https://docs.aws.amazon.com/savingsplans/latest/userguide/sp-applying.html — ordre RI / SP, plus fort %, partage, 5 scénarios chiffrés
- https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/apply_ri.html — zonale vs régionale, normalization factors, exemples, RI zonales cross-account
- https://learn.microsoft.com/en-us/azure/cost-management-billing/savings-plan/discount-application — plus forte remise, reservations d'abord, ACD, 48 h, 3 ans d'abord, scope restreint d'abord
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepare-buy-reservation — 4 scopes, ordre de traitement, rescope
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/manage-reserved-vm-instance — split, rescope, capacity priority
- https://learn.microsoft.com/en-us/azure/virtual-machines/reserved-vm-instance-size-flexibility — ratios, exemple DS4_v2
- https://docs.cloud.google.com/compute/docs/instances/committed-use-discounts-overview — ordre resource / flex / on-demand, partage par défaut au 16/06/2026, démarrage
- https://docs.cloud.google.com/docs/cuds — spend-based au niveau billing account, attribution
- https://docs.cloud.google.com/docs/cuds-flexible-savings-plans — fenêtre mensuelle des FSP
- https://focus.finops.org/docs/specification/v1-4/sections/appendix/commitment-discounts/ — lignes Used / Unused / Purchase
