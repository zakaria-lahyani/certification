# Annuler, échanger, rembourser : les règles — FinOps Certified Engineer
> Fiche détaillée du sujet « Règles » de la mind map de [03 — Optimiser le tarif](../03-optimisation-tarif.md). Domaine officiel : **Optimizations** (thème du cours, côté tarif) ; capability **Rate Optimization** du domaine *Optimize Usage & Cost* (gestion du risque des engagements).

## L'essentiel en 5 lignes
- **Azure, 1er février 2027** : les reservations achetées **après** cette date ne sont **plus échangeables** si le service est couvert par les savings plans (VM, App Service, SQL Database…) ; celles achetées **avant** gardent **un dernier échange** ; la flexibilité de taille, la politique d'annulation et le **trade-in** vers un savings plan ne changent pas.
- **Remboursement Azure** : total annulé plafonné à **50 000 USD sur 12 mois glissants** par billing profile (MCA) ou enrollment (EA) ; pas de frais aujourd'hui, **12 %** possibles plus tard ; les remboursements issus d'un **échange** ne comptent pas.
- **Savings plans Azure** : ni annulation ni remboursement. **AWS Savings Plans** : retour possible seulement si engagement **≤ 100 $/h**, acheté depuis **≤ 7 jours** et **dans le même mois calendaire** (dans la limite d'un quota).
- **Google CUD** (resource-based, flex) : **non annulables** ; facturés chaque mois pour tout le terme, utilisés ou non.
- **AWS RI** : Standard = *modify* (zone, taille Linux, réseau) + revente sur le **RI Marketplace** ; Convertible = **exchange** vers une Convertible de valeur **≥**, pas de revente. Pre-purchase, Red Hat, SUSE (Azure) : ni échange ni remboursement.

## Vue d'ensemble (état décembre 2026)
| Produit | Échange | Remboursement / annulation |
|---|---|---|
| AWS Standard RI | Non (*modify* : zone, taille Linux, type réseau) | Revente sur le **RI Marketplace** |
| AWS Convertible RI | **Oui**, vers une Convertible de valeur ≥ (famille, OS, tenancy, paiement) | Pas de revente |
| AWS Savings Plans | Non (termes non modifiables) | **Retour** : ≤ 100 $/h, ≤ 7 jours, même mois, quota |
| Azure Reservations | Oui aujourd'hui ; **restreint** pour les achats après le **01/02/2027** | **50 000 USD / 12 mois glissants** |
| Azure reservation → savings plan | **Trade-in** (inchangé) | — |
| Azure savings plans | Non | **Non** |
| Azure pre-purchase (DBCU…), Red Hat, SUSE | Non | Non |
| Google CUD resource-based et flex | Non | **Non annulables** |

## Échange Azure limité 2027
### Le changement
- *« Starting February 1, 2027, reservations purchased after this date aren't eligible for exchange if the corresponding service is supported by savings plans »* : Azure Virtual Machines, Azure App Service, Azure SQL Database et services similaires.
- Les reservations achetées **avant** le 01/02/2027 conservent **un dernier échange** (*« one final exchange »*).
- Un produit compute ou database qui devient éligible aux savings plans **après** cette date suit la même règle : ses reservations existantes deviennent échangeables une dernière fois.
- **Exclusions** (l'échange reste possible) : produits **dépréciés** en fin de vie ; services **non couverts** par les savings plans (ex. **Azure VMware Solution**) ; environnements cloud sans savings plans.
- **Inchangés** : la flexibilité de taille des VMs, la politique d'annulation (50 000 USD), la politique de **trade-in**.
- Aujourd'hui, la page indique encore qu'une période de grâce permet d'échanger les reservations compute (VM, Dedicated Host, App Service) *« until further notice »*.

### Ce qu'un échange permet (quand il est autorisé)
- Changer **famille, série, version, SKU, région, quantité, terme** ; échanger **une partie** de la quantité (5 sur 10).
- Seulement **dans la même famille de produits** : compute (VM ↔ Dedicated Host ↔ Azure VMware Solution ↔ Nutanix on Azure BareMetal), SQL (SQL MI ↔ SQL Database ↔ Elastic Pool). Pas de Cosmos DB → SQL Database.
- Traité comme un **remboursement + un nouvel achat** : le nouveau terme démarre au moment de l'échange.
- La **valeur totale** du nouvel achat doit être **≥ engagement restant** de l'ancienne reservation.
- **Pas de pénalité ni de limite annuelle** pour les échanges ; le remboursement issu d'un échange ne compte pas dans le plafond de 50 000 USD.
- Cas particulier : passer d'une taille sans stockage premium à son équivalent avec (F1 ↔ F1s) **ne réinitialise pas** le terme et ne crée pas de transaction.
- Non échangeables : **Red Hat**, **SUSE**, **tous les pre-purchase**.
- Droit requis : **Owner** ou **Reservation administrator** sur la *Reservation Order*.

### Calcul : valeur minimale d'un échange
- Reservation 3 ans à 100 $/mois, 18 paiements faits → engagement restant = 18 × 100 = **1 800 $** ; la nouvelle reservation doit valoir **≥ 1 800 $** sur sa durée (upfront ou mensuel).
- Reservation 1 an payée 2 400 $ upfront, échangée après 6 mois → restant **1 200 $** ; nouvel achat ≥ 1 200 $.

### Conséquence pour un engineer
Après février 2027, une reservation VM Azure devient un engagement **quasi rigide** : la sortie passe par le remboursement plafonné ou le trade-in vers un savings plan. Si la roadmap est incertaine : **savings plan** ou **terme plus court**. Les reservations achetées avant la date ont un dernier échange précieux : le garder pour un vrai changement d'architecture.

## Remboursement 50k USD
### Règles
| Règle | Détail |
|---|---|
| Plafond | Total des engagements annulés **≤ 50 000 USD** sur une **fenêtre glissante de 12 mois** |
| Périmètre du plafond | **Billing profile** (MCA), **enrollment** (EA), **client** (CSP / MPA) |
| Montant remboursé | **Prorata** des jours restants (UTC), calculé au **plus bas** entre le prix d'achat et le prix actuel |
| Paiement mensuel | Les **mensualités futures annulées** comptent dans le plafond |
| Frais | Aucun aujourd'hui ; **12 %** de frais de résiliation anticipée possibles à l'avenir (pas de date) |
| Échange | Le remboursement issu d'un échange **ne compte pas** |
| Non remboursables | Red Hat, SUSE, pre-purchase |
| Qui | Propriétaire de la *Reservation Order* |
| CSP | Le client ne peut ni échanger ni annuler lui-même : il le demande au **partenaire** |

### Où va l'argent
- **EA** : crédité sur l'**Azure Prepayment** ; si le terme de prépaiement d'origine est clos, crédit sur le terme actuel, **valable 90 jours**.
- **MCA** (virement) : imputé sur la facture suivante ; carte : remboursé sur la carte.

### Calcul : le pool de remboursement
- Reservation 3 ans à 100 USD/mois annulée au 12e mois : engagement annulé = 24 × 100 = **2 400 USD** ; plafond disponible = 50 000 − 2 400 = **47 600 USD** ; il remonte de 2 400 USD **365 jours** après.
- Reservation 3 ans à 3 000 USD/mois (108 000 USD au total) : on ne peut l'annuler qu'après avoir consommé **58 000 USD** d'engagement (108 000 − 50 000), et seulement si aucune autre annulation n'a entamé le pool.
- Portefeuille : deux annulations de 30 000 USD le même semestre → la seconde est **refusée** au-delà de 20 000 USD.

## Savings plan non annulable
### Azure
- *« Savings plan purchases can't be canceled or refunded »*.
- On ne peut pas échanger un savings plan contre une reservation ni contre un autre savings plan.
- Renouvellement automatique **désactivé par défaut** : à l'expiration, l'usage repasse au pay-as-you-go.

### Trade-in : reservation → savings plan
| Point | Règle |
|---|---|
| Éligibles | Reservations **VM, Dedicated Host, App Service** → savings plan **compute** ; reservations **database** → savings plan **databases** |
| Non éligibles | Toutes les autres reservations et les pre-purchase |
| Volume | Jusqu'à **100 reservations** par achat de savings plan |
| Valeur | Engagement total du nouveau plan **≥ engagement restant** des reservations rendues |
| Frais | Aucun aujourd'hui (possibles à l'avenir) |
| Rôles | Owner de la Reservation Order **et** *Savings plan purchaser* ou Owner de la subscription d'achat (les droits EA admin / billing profile contributor ne suffisent pas pour un trade-in) |
| Sens unique | Pas de retour savings plan → reservation |

Calcul de l'engagement horaire nécessaire (méthode Microsoft) : prix **upfront** du savings plan pour le produit ÷ **8 760** (1 an) ou **26 280** (3 ans), multiplié par le nombre d'instances. Exemple : upfront 1 an de 1 314 $ par VM → 0,15 $/h × 8 VMs = **1,20 $/h** d'engagement. L'engagement proposé par défaut (valeur restante des reservations) peut être **insuffisant** pour couvrir les mêmes VMs.

### AWS : retour d'un Savings Plan
- Conditions cumulatives : engagement horaire **≤ 100 $**, acheté depuis **≤ 7 jours**, **dans le même mois calendaire** (UTC), quota de retours non atteint, plan à l'état *active*.
- Remboursement de **100 %** de l'upfront, visible sous 24 h ; l'usage couvert repasse en on-demand ou sous un autre plan.
- Exclusions : plans All / Partial Upfront des clients AWS Brazil ou AWS Turkey ; demande depuis un autre compte de gestion que celui de l'achat.
- Droit IAM `savingsplans:ReturnSavingsPlan` (inclus dans `AWSSavingsPlansFullAccess`).
- Usage : corriger une **erreur d'achat**, pas gérer un portefeuille.

```bash
# AWS : retourner un Savings Plan éligible (erreur d'achat)
aws savingsplans return-savings-plan --savings-plan-id <id>
```

### AWS : Reserved Instances
| | Standard RI | Convertible RI |
|---|---|---|
| Modifier | Zone, taille (Linux, via normalization factor), type réseau | — |
| Échanger | Non | Vers une ou plusieurs Convertible de **valeur égale ou supérieure** |
| Revendre | **RI Marketplace** | Non |

## CUD non annulable
- Google : *« After you purchase a commitment, you can't cancel it »* (flex CUD) ; les resource-based CUD ne sont pas annulables non plus.
- Facturation **mensuelle** de l'engagement pendant tout le terme, utilisé ou non ; le montant d'un flex CUD reste **fixe** même si le prix on-demand change.
- Les Flexible Savings Plans (IA) suivent une logique d'engagement mensuel minimal sur tout le terme ; conditions d'annulation non précisées sur la page consultée (à vérifier).
- Leviers de rattrapage : activer le **partage** des CUD sur le billing account, réorienter des charges vers la série / région couverte, ne pas renouveler.

## Calcul : reservation ou savings plan quand la sortie devient rigide
10 VMs à 0,200 $/h ODE (17 520 $/an). Option R : reservation 3 ans à 0,088 $/h (−56 %), achetée après le 01/02/2027, donc **non échangeable**. Option S : savings plan compute 3 ans, remise supposée de 45 % (0,110 $/h, hypothèse pour l'exercice). Risque : migration vers Container Apps à la fin de l'an 1 (même ODE, couvert par le savings plan, pas par la reservation).

| Scénario | R (reservation) | S (savings plan) |
|---|---|---|
| Pas de migration | 7 708,80 × 3 = **23 126 $** | 9 636 × 3 = **28 908 $** |
| Migration fin an 1, sans remboursement | 23 126 + 2 × 17 520 = **58 166 $** | **28 908 $** (le plan suit l'usage) |
| Migration fin an 1, remboursement des 2 ans restants (15 418 $, sous le plafond) sans frais | 7 709 + 35 040 = **42 749 $** | 28 908 $ |
| Idem avec 12 % de frais futurs (1 850 $) | **44 599 $** | 28 908 $ |

- Probabilité de migration à partir de laquelle S bat R (sans remboursement) : 23 126 + p × 35 040 = 28 908 → **p ≈ 16,5 %**.
- Le remboursement plafonné réduit le risque de R mais consomme le pool de 50 000 USD partagé par tout le billing profile : on ne peut pas compter dessus pour tout le portefeuille.
- Conclusion : après février 2027, la reservation reste le bon choix pour un socle **vraiment** figé ; dès qu'une migration est plausible, le savings plan l'emporte malgré une remise moindre.

## Préparer le 1er février 2027
1. **Inventorier** les reservations achetées avant la date : chacune garde **un** dernier échange ; les classer par risque de changement (migration, nouvelle génération, région).
2. **Planifier** les achats de fin janvier 2027 : une reservation achetée avant le 01/02/2027 conserve ce dernier échange.
3. **Revoir la stratégie** : basculer la couche « durable mais mobile » vers les savings plans ; garder les reservations pour le socle figé et pour les services non couverts par les savings plans (ex. Azure VMware Solution).
4. **Suivre le pool** de remboursement (50 000 USD / 12 mois) comme une ressource partagée, avec un registre des annulations.

```powershell
# Inventaire des reservations et de leur date d'achat (module Az.Reservations ; noms de propriétés à vérifier)
Get-AzReservationOrder | Select-Object Name, DisplayName, CreatedDateTime, Term, OriginalQuantity
```

## Arbre de décision : sortir d'un sur-engagement
1. **Mesurer** : utilisation par engagement (lignes `Unused` en FOCUS), sur des données de plus de 48 h.
2. **Élargir l'usage candidat** : rescoper en shared (Azure, gratuit), activer le partage (AWS, Google).
3. **Réorienter** : déplacer de l'usage compatible sur le coupon vide (même famille ou région).
4. **Échanger** : Convertible RI (AWS) ; reservation Azure achetée avant le 01/02/2027 (dernier échange) ou exclue de la restriction.
5. **Trade-in** (Azure) vers un savings plan si l'usage est devenu dynamique.
6. **Revendre** une Standard RI sur le RI Marketplace (AWS).
7. **Rembourser** dans la limite des 50 000 USD (Azure).
8. **Ne pas renouveler** la part excédentaire ; documenter la leçon pour la prévision.

## Tableaux de comparaison / de décision
| Besoin de flexibilité futur | Choix recommandé |
|---|---|
| Faible, socle figé 3 ans | Reservation / Standard RI / resource-based CUD |
| Changement de famille possible (AWS) | Convertible RI ou Compute SP |
| Changement d'architecture probable (Azure, après 02/2027) | **Savings plan** plutôt que reservation |
| Incertitude forte | Terme **1 an**, tranches plus petites |
| Erreur d'achat AWS SP détectée vite | **Retour** sous 7 jours, même mois, ≤ 100 $/h |
| Achat via un partenaire CSP | Prévoir que les échanges et remboursements passent par lui |

| Fournisseur | Ce qui reste possible après l'achat |
|---|---|
| AWS | Modify / exchange / Marketplace (RI), retour très encadré (SP) |
| Azure | Rescope, split, échange (restreint dès 02/2027), trade-in, remboursement plafonné |
| Google | Partage des CUD ; pas d'annulation |

## Pièges d'examen
- Croire qu'un savings plan Azure se rembourse comme une reservation : **jamais**.
- Croire que le plafond de 50 000 USD s'applique par reservation : il s'applique par **billing profile / enrollment** (par client en CSP), sur 12 mois **glissants**.
- Compter un échange dans le plafond de remboursement : **non**.
- Penser que la restriction de février 2027 supprime la flexibilité de taille ou le trade-in : **non**.
- Croire que la restriction touche aussi Azure VMware Solution : **non**, service non couvert par les savings plans.
- Penser qu'un Savings Plan AWS se retourne à tout moment : seulement ≤ 7 jours, même mois, ≤ 100 $/h.
- Croire qu'on peut revendre une Convertible RI : seulement les **Standard**.
- Oublier qu'un CUD Google est payé chaque mois **jusqu'au bout**, même sans usage.
- Supposer qu'un client CSP peut annuler seul une reservation : il passe par son **partenaire**.

## Questions flash
1. Que change le 1er février 2027 pour les reservations Azure ?
<details><summary>Réponse</summary>

Achetées après cette date, elles ne sont **plus échangeables** si le service est couvert par les savings plans ; achetées avant, elles gardent **un dernier échange**.
</details>

2. Plafond de remboursement des reservations Azure ?
<details><summary>Réponse</summary>

**50 000 USD** d'engagements annulés sur **12 mois glissants**, par billing profile ou enrollment (par client en CSP).
</details>

3. Un échange de reservation compte-t-il dans ce plafond ?
<details><summary>Réponse</summary>

**Non**.
</details>

4. Quels frais de résiliation Azure pourrait appliquer à l'avenir ?
<details><summary>Réponse</summary>

**12 %** (aucun aujourd'hui, pas de date annoncée).
</details>

5. Conditions de retour d'un Savings Plan AWS ?
<details><summary>Réponse</summary>

Engagement **≤ 100 $/h**, acheté depuis **≤ 7 jours**, **même mois calendaire**, quota non atteint.
</details>

6. Peut-on échanger un savings plan Azure contre une reservation ?
<details><summary>Réponse</summary>

**Non** ; seul le sens reservation → savings plan (trade-in) existe.
</details>

7. Reservation 3 ans à 100 $/mois après 18 paiements : valeur minimale de la nouvelle reservation en cas d'échange ?
<details><summary>Réponse</summary>

**1 800 $** (engagement restant).
</details>

8. Quelle RI AWS peut être revendue sur le RI Marketplace ?
<details><summary>Réponse</summary>

La **Standard** RI.
</details>

9. Un CUD Google peut-il être annulé si le workload est décommissionné ?
<details><summary>Réponse</summary>

**Non** : il est facturé chaque mois jusqu'à la fin du terme.
</details>

10. Quelles reservations Azure ne sont ni échangeables ni remboursables ?
<details><summary>Réponse</summary>

**Red Hat**, **SUSE** et **tous les pre-purchase** (dont les DBCU Databricks).
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/exchange-and-refund-azure-reservations — changement du 01/02/2027, exclusions, 50 000 USD, 12 %, exemples, CSP, EA 90 jours
- https://learn.microsoft.com/en-us/azure/cost-management-billing/savings-plan/reservation-trade-in — trade-in, 100 reservations, 8 760 / 26 280, rôles
- https://learn.microsoft.com/en-us/azure/cost-management-billing/savings-plan/savings-plan-overview — savings plan non annulable
- https://learn.microsoft.com/en-us/azure/cost-management-billing/savings-plan/discount-application — renouvellement automatique désactivé par défaut
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepare-buy-reservation — mensualités futures dans le plafond
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepay-databricks-reserved-capacity — pre-purchase Databricks : ni annulation ni échange
- https://docs.aws.amazon.com/savingsplans/latest/userguide/return-sp.html — conditions de retour d'un Savings Plan
- https://docs.aws.amazon.com/savingsplans/latest/userguide/plan-types.html — termes non modifiables après achat
- https://aws.amazon.com/ec2/pricing/reserved-instances/ — Standard vs Convertible, RI Marketplace, échange à valeur ≥
- https://docs.cloud.google.com/compute/docs/instances/committed-use-discounts-overview — CUD non annulables, facturation mensuelle
- https://docs.cloud.google.com/run/cud — flex CUD non annulable, fee fixe
