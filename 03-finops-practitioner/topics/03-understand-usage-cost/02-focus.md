# FOCUS — FinOps Certified Practitioner
> Fiche détaillée du sujet « FOCUS » de la mind map de [03 — Understand Usage & Cost](../03-understand-usage-cost.md). Domaine officiel : **Understand Usage & Cost** (capability *Data Ingestion*, normalisation « FOCUS en priorité »).

## L'essentiel en 5 lignes
- **Principe** : FOCUS est une **spécification ouverte** qui met les données de facturation de tous les fournisseurs au même format ; ni outil ni produit.
- **4 colonnes de coût** : **ListCost** (prix public) → **ContractedCost** (négocié) → **BilledCost** (facturé, montant payable) → **EffectiveCost** (amorti).
- **Engagement prépayé** : ligne Purchase à **EffectiveCost = 0**, usage couvert à **BilledCost = 0** ; pour Tax et Credit, EffectiveCost = BilledCost.
- **ChargeCategory** : Usage, Purchase, Tax, Credit, Adjustment. **ChargeClass** : null, ou **Correction** si la ligne corrige une période déjà close.
- **Qui** : **ServiceProviderName** vend (remplace ProviderName depuis 1.3), **HostProviderName** héberge, **InvoiceIssuerName** facture. Version actuelle : **1.5**.

## Une spécification ouverte, pas un outil
- Projet de la FinOps Foundation (Linux Foundation) qui définit des **termes et jeux de données standard** de coût et d'usage. Slogan du site : *« The Unifying Language for Technology Value »*.
- Objectif : réduire la complexité pour les praticiens qui consomment des données de facturation de **plusieurs fournisseurs** (cloud, SaaS, data platform, IA, data center).
- Deux publics :
  - les **fournisseurs** (*data generators*) **produisent** leurs exports au format FOCUS ;
  - les **praticiens** et outils FinOps **consomment** ces exports.
- Ce n'est **pas** un outil : il existe des **convertisseurs** (`finopsfoundation/focus_converters`, pour AWS, Azure, Google Cloud, Oracle) et un **FOCUS validator**, mais la spec elle-même n'est qu'un ensemble de règles (MUST / MAY).
- Dans le Framework, la page du domaine demande de *« normalize data across sources, using FOCUS datasets as a priority »* et la capability Data Ingestion cite FOCUS comme l'approche qui *« shines »* pour normaliser. Voir [01 — Data Ingestion](01-data-ingestion.md).

## BilledCost : la colonne de la facture
### Les 4 colonnes de coût (définitions FOCUS 1.5)

| Colonne | Définition | Règles clés | Usage typique |
|---|---|---|---|
| **ListCost** | *Cost of a charge based on the service-provider-suggested pricing* | Avant conditions négociées et engagements ; = `ListUnitPrice × PricingQuantity` ; = BilledCost pour un *Credit* | Base des économies totales |
| **ContractedCost** | *Cost of a charge based on negotiated pricing terms*, avant engagements | **= ListCost** si aucune négociation ; = `ContractedUnitPrice × PricingQuantity` ; = BilledCost pour un *Credit* | Mesurer le gain de la négociation |
| **BilledCost** | *Cost of a charge as invoiced by the invoice issuer in a given billing period* | Montants **facturés**, pas estimés ; **= 0** pour une charge entièrement couverte ; somme par `InvoiceId` + `InvoiceIssuerName` = **montant payable** (à la tolérance d'arrondi près) | **Rapprochement des factures**, trésorerie |
| **EffectiveCost** | *Cost of a charge based on the resources used, services used, or contract commitments* | Toutes remises incluses ; usage couvert = sa part de l'achat ; achat couvrant = 0 | Vision **amortie** : allocation, showback, unit economics, prévisions |

Toutes les 4 : **Mandatory**, type Decimal, **jamais null**, exprimées dans la `BillingCurrency`.

### BilledCost en détail
- Reflète *« amounts as invoiced by the InvoiceIssuerName, not estimated or inferred values »*.
- N'inclut **aucune** part d'une charge couverte compensée par une charge couvrante.
- Vaut **0** pour les charges générées par une entité qui n'est pas responsable de la facturation (évite le double comptage entre jeux de données).
- **Avant émission** de la facture, la somme peut différer des montants préliminaires ou estimés.
- C'est **la** colonne du rapprochement : *Finance* rapproche usage et factures (Data Ingestion), puis *Invoicing & Chargeback* gère le rapprochement des factures. Voir [04 — Showback vs Chargeback](04-showback-chargeback.md).

### Billed vs amortized
- **Billed** : ce qui est facturé sur la période. Un engagement payé **d'avance** (*upfront*) tombe **en une seule fois** sur la facture du mois d'achat.
- **Amortized** : terminologie FinOps, *Amortization* = étaler un paiement initial sur la **durée de vie utile** de l'élément (ex. un RI payé d'avance amorti sur 1 ou 3 ans). Le coût amorti d'une ressource porte sa part du paiement initial. En FOCUS, c'est **EffectiveCost**.
- La spec parle de **billed basis** et d'**accrual basis** (base comptable d'engagement) : pour calculer des économies, *exclure les charges couvertes* en billed basis, *exclure les charges couvrantes* en accrual basis, pour éviter le double comptage.

| Besoin | Base de coût | Pourquoi |
|---|---|---|
| Rapprocher avec la facture, payer, trésorerie | **Billed** | Seule base égale au montant payable |
| Showback, allocation, unit economics | **Amortized / Effective** | Une équipe ne porte pas tout l'achat d'un mois ; reflète la consommation |
| Forecast et budget | **Amortized** (*discount-adjusted*) | Cité par la page Forecasting |
| Mesurer les économies | List ou Contracted vs Effective | Écart entre prix public ou négocié et coût réel |

> Ce tableau est une **synthèse de travail** cohérente avec les sources (Forecasting : *« Forecast models leverage discount-adjusted, amortized usage data »* ; ancienne page Managing Shared Cost : données *« adjusted and amortized »* ; Reporting : les rapports indiquent leur *cost basis*), pas une phrase officielle.

## EffectiveCost : la vision amortie
### Les règles normatives d'EffectiveCost (FOCUS 1.5)
- *« EffectiveCost MUST reflect all applicable pricing adjustments, including but not limited to negotiated discounts »*.
- **Usage non couvert** : EffectiveCost = BilledCost.
- **Purchase** qui ne couvre rien et n'est pas couvert (ex. un forfait mensuel) : EffectiveCost = BilledCost.
- **Tax** ou **Credit** : EffectiveCost = BilledCost.
- **Adjustment** : EffectiveCost **peut** différer de BilledCost.
- **Purchase destiné à couvrir** d'autres charges (engagement) : **EffectiveCost = 0**, même si l'usage couvert vient d'un autre jeu de données ou d'un autre ServiceProviderName.
- **Usage couvert** : EffectiveCost **inclut** la part du BilledCost de l'achat qui lui est appliquée.
- **Égalité** : sur l'ensemble des charges couvrantes et couvertes liées, dans la période de la charge couvrante, **somme EffectiveCost = somme BilledCost** (si les deux côtés sont dans le jeu).
- La somme sur **une** période de facturation peut différer quand l'engagement s'étale sur plusieurs périodes ou comptes.

### Exemple pas à pas : réservation 1 an payée d'avance
Achat le 1er mars : **12 000 €** upfront, couvre des VM. Amortissement mensuel = 12 000 / 12 = **1 000 €**. Les mêmes VM coûteraient **1 500 €/mois** au prix public, **1 350 €** au prix négocié (−10 %).

**Cas 1 : utilisation 100 % en mars**

| Ligne | ChargeCategory | CommitmentDiscountStatus | ListCost | ContractedCost | BilledCost | EffectiveCost |
|---|---|---|---|---|---|---|
| Achat de la réservation | Purchase | — | (prix de l'achat) | — | **12 000** | **0** |
| VM couvertes | Usage | Used | 1 500 | 1 350 | **0** | **1 000** |

- Facture de mars (Billed) : 12 000 €. Vision amortie de mars (Effective) : 1 000 €.
- Sur 12 mois : Billed = 12 000 (mars) ; Effective = 12 × 1 000 = 12 000 → l'égalité est respectée sur la durée.

**Cas 2 : utilisation 90 % en avril**

| Ligne | ChargeCategory | CommitmentDiscountStatus | BilledCost | EffectiveCost |
|---|---|---|---|---|
| VM couvertes | Usage | **Used** | 0 | 900 |
| Part non utilisée | Usage | **Unused** | 0 | 100 |

- La part inutilisée reste un coût réel (100 €) : elle apparaît avec `CommitmentDiscountStatus = Unused`. À l'allocation, elle est souvent traitée comme un **coût partagé** ou laissée au central (choix de l'organisation).

### Mesurer les économies avec les 3 colonnes
Sur la ligne « VM couvertes » du cas 1 :
1. Économie de **négociation** = ListCost − ContractedCost = 1 500 − 1 350 = **150 €**.
2. Économie d'**engagement** = ContractedCost − EffectiveCost = 1 350 − 1 000 = **350 €**.
3. Économie **totale** = ListCost − EffectiveCost = 1 500 − 1 000 = **500 €**, soit 500 / 1 500 = **33,3 %** (proche de l'*Effective Savings Rate* : voir [Rate Optimization](../05-optimize-usage-cost/03-rate-optimization.md)).

### Autres colonnes de prix et d'engagement à reconnaître

| Colonne | Valeurs / rôle |
|---|---|
| **PricingCategory** | **Standard** (tarif convenu, remises négociées incluses) · **Dynamic** (prix variable fixé par le fournisseur, ex. spot) · **Committed** (prix réduit par un engagement) · **Other** |
| `PricingUnit`, `PricingQuantity` | Unité et quantité de tarification |
| `ListUnitPrice`, `ContractedUnitPrice` | Prix unitaires ; × PricingQuantity = ListCost / ContractedCost |
| `ConsumedQuantity`, `ConsumedUnit` | Quantité réellement consommée |
| `CommitmentDiscountId`, `Name`, `Type` | Identifiant et type d'engagement |
| **CommitmentDiscountCategory** | **Spend** (montant de dépense engagé) · **Usage** (quantité d'usage engagée) |
| **CommitmentDiscountStatus** | **Used** · **Unused** ; null si pas d'engagement ; obligatoire si engagement et ChargeCategory = Usage |
| **ChargeFrequency** | **One-Time** · **Recurring** (même sans usage) · **Usage-Based** |
| `ChargePeriodStart/End`, `BillingPeriodStart/End` | Période de la charge vs période de facturation |
| `BillingCurrency`, `PricingCurrency` | Devise de facturation vs devise de tarification |

## Les 5 valeurs de ChargeCategory

| Valeur | Définition FOCUS | Exemple |
|---|---|---|
| **Usage** | Charges positives ou négatives fondées sur la **quantité consommée**, **remboursements inclus** | Heures de VM, Go stockés |
| **Purchase** | Acquisition d'un service ou d'une ressource achetée **d'avance ou de façon récurrente**, remboursements inclus | Réservation, savings plan, forfait support |
| **Tax** | Taxes appliquées par les autorités, remboursements inclus | TVA |
| **Credit** | Montants **accordés par le fournisseur** (ex. crédits promotionnels) ou corrections de ces crédits | Crédit de migration, crédit SLA |
| **Adjustment** | Ce qui ne tombe dans **aucune** autre catégorie | Ajustement commercial |

- Cheat code : **« Un Petit Taxi Coûte Assez »** = Usage, Purchase, Tax, Credit, Adjustment.
- Terminologie FinOps : un **Credit** vient du fournisseur, intentionnel (programme de migration comme AWS MAP) ou non (erreur de facturation, violation de SLA) ; il exige en général un processus formel côté fournisseur.
- Un **refund** (remboursement) n'est pas une catégorie : il apparaît en montant **négatif** dans la catégorie concernée (Usage, Purchase, Tax).

## ChargeClass : corriger une période close
- **ChargeClass** : *« Indicates whether a charge represents a correction to a previously closed billing period »*.
- Une seule valeur autorisée : **Correction** (*« e.g., refunds and credit modifications »*). Sinon **null** — y compris pour les corrections d'une période **encore ouverte**.
- Conséquence reporting : une correction sur une période close modifie un mois déjà communiqué. Il faut la **rapprocher** du reporting et du chargeback déjà publiés (ajustements, *true-up*).

| Situation | ChargeCategory | ChargeClass |
|---|---|---|
| Consommation normale du mois | Usage | null |
| Remboursement d'usage du mois en cours (période ouverte) | Usage (montant négatif) | null |
| Remboursement d'usage de janvier constaté en mars (janvier clos) | Usage (montant négatif) | **Correction** |
| Crédit SLA de janvier modifié en mars | Credit | **Correction** |
| TVA du mois | Tax | null |

## Qui vend, qui héberge, qui facture

| Colonne | Définition FOCUS | Depuis |
|---|---|---|
| **ServiceProviderName** | *Entity that provides the resources or services available for usage or purchase* ; en **marketplace**, c'est le **vendeur**, pas l'opérateur de la marketplace ; un revendeur en marque blanche est Service Provider | **1.3**, *« replacement for the removed ProviderName column »* |
| **HostProviderName** | *Entity whose resources are used by the Service Provider to make their resources or services available* | 1.3 |
| **InvoiceIssuerName** | *Entity responsible for invoicing for the resources or services consumed* | 0.5 |

Exemple : une base de données SaaS achetée via la marketplace d'un cloud, tournant sur ce cloud → ServiceProviderName = l'éditeur SaaS ; HostProviderName = le cloud qui héberge ; InvoiceIssuerName = l'entité qui émet la facture (ici l'opérateur de la marketplace) (exemple de synthèse ; voir l'annexe *Participating Entity Identification Examples* de la spec).

### Colonnes utiles à l'allocation et au reporting
- `ServiceCategory` (19 valeurs en 1.5, dont **AI and Machine Learning, Compute, Storage, Databases, Networking, Analytics, Multicloud, Other**) et `ServiceSubcategory` ; `ServiceName`.
- `BillingAccountId/Name/Type`, `SubAccountId/Name/Type` (hiérarchie), `ResourceId/Name/Type`, `RegionId/Name`, `AvailabilityZone`.
- **Tags** : objet **JSON** clé-valeur ; les tags **définis par le fournisseur** portent un **préfixe** ; avec un seul schéma de tags utilisateur, ses clés n'ont pas de préfixe.
- **Allocated*** (depuis 1.3, *Data Generator-Calculated Split Cost Allocation*) : `AllocatedMethodId`, `AllocatedMethodDetails`, `AllocatedResourceId/Name`, `AllocatedTags`, `AllocatedServiceName` (1.5) → le **fournisseur** répartit lui-même un coût partagé (ex. un cluster) et documente sa méthode. Voir [03 — Allocation](03-allocation.md).

## Blended vs unblended (terminologie)

| Terme | Définition FinOps | Usage |
|---|---|---|
| **Blended rate** | Taux de facture **AWS** qui fait la **moyenne** de l'usage remisé et non remisé de ressources similaires, pour lisser l'effet des réservations entre comptes liés | Vision moyenne, **masque** les écarts entre équipes |
| **Unblended rate / cost** | Taux réellement appliqué à une ressource après réservations ou savings plans (hors crédits négociés) ; *« the actual costs being charged for each resource »* ; peut varier d'une période à l'autre (paliers dégressifs) | Savoir **qui consomme quoi** |

Pour allouer aux équipes, partir de l'**unblended** ou de l'**amorti (EffectiveCost)**, pas du blended (synthèse personnelle).

## Versions, datasets et fournisseurs (approfondissement)
À retenir pour l'examen : **1.5** est la version publiée la plus récente, et **ServiceProviderName** remplace ProviderName depuis la **1.3**. Le reste de cette section est du contexte.

### Versions

| Version | Repère |
|---|---|
| 1.0 | Première version GA, soutenue par AWS, Google Cloud, Microsoft, Oracle |
| 1.2 | Extension SaaS / PaaS |
| 1.3 | Ajout de **ServiceProviderName** et **HostProviderName** ; *ProviderName* et *PublisherName* passent **DEPRECATED** ; colonnes d'**allocation** (split cost allocation) ; premières colonnes **Contract Commitment** |
| 1.4 | Datasets **Billing Period** et **Invoice Detail** ; *Provider* et *Publisher* **retirées** ; ratifiée le **4 juin 2026**, annoncée le 10 juin 2026 |
| **1.5** | **Version publiée actuelle** : ratifiée le **3 décembre 2026**, annoncée le **10 décembre 2026** |

Nouveautés 1.5 (page d'annonce focus.finops.org) :
- libellés communs pour la **facturation des tokens IA** (`ModelDeveloper`, `ModelFamily`, `ModelId`, `ModelVersion`, `TokenCacheAction`, `TokenDirection` dans `SkuPriceDetails`) ;
- dataset **SKU Price** (prix publiés séparément de la consommation), en **preview** : peut changer sans préavis de dépréciation, non évalué pour la conformité ;
- attribution d'une charge à un **principal** et une **credential** : colonnes conditionnelles `PrincipalId`, `CredentialId`, `RequesterDetails` ;
- **AllocatedServiceName** pour nommer le service dans les coûts répartis ;
- définitions **resserrées** de ListCost et ContractedCost ; catégories de service qui ne supposent plus le cloud ;
- **aucune colonne renommée ni supprimée** en 1.5 ; certaines valeurs s'écrivent autrement (durées de contrat en « 1 Year » plutôt que « 12 Months »).
- Hors 1.5 : le dataset **Recommendation** est reporté à la version suivante.

### Les datasets de la spec 1.5

| Dataset | Colonnes | Rôle |
|---|---|---|
| **Cost and Usage** | 69 | Le jeu principal : une ligne par charge |
| Billing Period | 6 | Statut et dates des périodes de facturation |
| Contract Commitment | 30 | Engagements contractuels (montant, durée, paiement) |
| Invoice Detail | 22 | Lignes de facture, échéances, rapprochement |
| SKU Price (preview) | 23 | Prix catalogue et négociés, paliers |

### Qui publie au format FOCUS (page d'accueil, version FOCUS de chaque fournisseur)
- **1.4** : Pinecone. **1.3** : Databricks, Snowflake, MongoDB, Oracle Cloud, OVHcloud, Vercel.
- **1.2** : AWS, Microsoft (Azure), Google Cloud, IBM Cloud, Grafana Cloud, Redis, Nebius, STACKIT.
- **1.0** : Alibaba Cloud, Tencent Cloud, Huawei Cloud, Cloudflare, CoreWeave, Magalu Cloud.
- À l'examen : retenir que **cloud, SaaS et data platforms** publient déjà du FOCUS, pas la version de chacun.

## Tableaux de comparaison / de décision

| Question posée | Colonne FOCUS |
|---|---|
| Combien vais-je payer sur cette facture ? | **BilledCost** (somme par InvoiceId) |
| Combien a coûté l'usage de l'équipe X ce mois, engagements étalés ? | **EffectiveCost** |
| Quel gain grâce au contrat négocié ? | ListCost − **ContractedCost** |
| Quel gain grâce aux engagements ? | ContractedCost − **EffectiveCost** |
| Cette ligne est-elle un achat d'engagement ? | **ChargeCategory = Purchase** + CommitmentDiscountId |
| Cette ligne corrige-t-elle un mois clos ? | **ChargeClass = Correction** |
| Qui a vendu ce service acheté en marketplace ? | **ServiceProviderName** |
| Qui m'envoie la facture ? | **InvoiceIssuerName** |
| Part d'engagement payée mais non consommée ? | **CommitmentDiscountStatus = Unused** |

## Pièges d'examen
- « FOCUS est un outil ou un produit » → **faux** : **spécification ouverte**.
- « Pour rapprocher la facture, sommer EffectiveCost » → **faux** : **BilledCost**.
- « L'EffectiveCost d'un achat d'engagement prépayé = le montant total » → **faux** : **0** (c'est son BilledCost qui vaut le total).
- « L'usage couvert a un BilledCost égal à sa part d'amortissement » → **faux** : BilledCost = **0**, c'est l'EffectiveCost qui porte la part.
- « ContractedCost inclut les remises d'engagement » → **faux** : **avant** engagements ; = ListCost sans négociation.
- « ChargeClass a plusieurs valeurs » → **non** : **null** ou **Correction** seulement, et uniquement pour une période **close**.
- « ProviderName » dans une question récente → depuis 1.3, **ServiceProviderName** (et HostProviderName).
- « Le blended rate est le coût réel de chaque ressource » → **faux** : c'est une **moyenne** ; le coût réel est l'**unblended**.
- « La version actuelle de FOCUS est 1.0 / 1.2 » → la version publiée la plus récente est **1.5** (décembre 2026) ; un fournisseur peut encore publier dans une version plus ancienne.
- « Un remboursement est une ChargeCategory » → **non** : montant négatif dans la catégorie d'origine.

## Questions flash
1. Que signifie FOCUS et qu'est-ce que ce n'est pas ?
<details><summary>Réponse</summary>

*FinOps Open Cost & Usage Specification* : une spécification ouverte ; **ni un outil ni un produit**.
</details>

2. Quelle colonne sommer pour retrouver le montant payable d'une facture ?
<details><summary>Réponse</summary>

**BilledCost**, par `InvoiceId` et `InvoiceIssuerName`.
</details>

3. EffectiveCost de la ligne Purchase d'une réservation prépayée ?
<details><summary>Réponse</summary>

**0**.
</details>

4. BilledCost d'une heure de VM entièrement couverte par cette réservation ?
<details><summary>Réponse</summary>

**0** ; son EffectiveCost porte sa part de l'achat.
</details>

5. ContractedCost quand aucune condition n'a été négociée ?
<details><summary>Réponse</summary>

**= ListCost**.
</details>

6. Les 5 valeurs de ChargeCategory ?
<details><summary>Réponse</summary>

**Usage, Purchase, Tax, Credit, Adjustment**.
</details>

7. Quand ChargeClass vaut-elle Correction ?
<details><summary>Réponse</summary>

Quand la ligne corrige une période de facturation **déjà close** (refund, modification de crédit) ; sinon null.
</details>

8. Quelle colonne a remplacé ProviderName, et depuis quelle version ?
<details><summary>Réponse</summary>

**ServiceProviderName**, depuis **1.3** (avec HostProviderName).
</details>

9. ListCost 1 500, ContractedCost 1 350, EffectiveCost 1 000 : économie due aux engagements ?
<details><summary>Réponse</summary>

1 350 − 1 000 = **350**.
</details>

10. Pour une charge *Tax* ou *Credit*, quel lien entre EffectiveCost et BilledCost ?
<details><summary>Réponse</summary>

**Égaux**.
</details>

## Sources
- https://focus.finops.org/ — définition, slogan, liste des fournisseurs et de leur version FOCUS, lien vers la spec 1.5
- https://focus.finops.org/?p=19885 — annonce FOCUS 1.5 : ratification 3 déc. 2026, annonce 10 déc. 2026, nouveautés, SKU Price en preview, aucune colonne renommée ou supprimée
- https://focus.finops.org/docs/specification/v1-5/ — datasets (Cost and Usage 69 colonnes, Billing Period, Contract Commitment, Invoice Detail, SKU Price) et liste des colonnes
- https://www.finops.org/insights/introducing-focus-1-4/ — FOCUS 1.4 ratifiée le 4 juin 2026, annonce du 10 juin 2026, datasets Invoice Detail et Billing Period
- https://focus.finops.org/docs/specification/v1-3/changelog/ — 1.3 : ajout ServiceProviderName, HostProviderName, colonnes Allocated*, Provider / Publisher dépréciées
- https://focus.finops.org/docs/specification/v1-4/changelog/ — Provider / Publisher retirés, ServiceProviderName introduit en 1.3 en remplacement de ProviderName
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/billed-cost/ — BilledCost, montant payable, charges couvertes = 0
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/effective-cost/ — règles d'EffectiveCost (achat couvrant = 0, Tax/Credit, égalité des sommes)
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/list-cost/ — ListCost, billed basis vs accrual basis
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/contracted-cost/ — ContractedCost = ListCost sans négociation
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/charge-category/ — 5 valeurs
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/charge-class/ — Correction
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/commitment-discount-status/ — Used / Unused
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/commitment-discount-category/ — Spend / Usage
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/pricing-category/ — Standard / Dynamic / Committed / Other
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/charge-frequency/ — One-Time / Recurring / Usage-Based
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/service-provider-name/ — ServiceProviderName, marketplace, revendeur
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/host-provider-name/ — HostProviderName
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/invoice-issuer-name/ — InvoiceIssuerName
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/service-category/ — 19 valeurs de ServiceCategory
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/tags/ — format JSON, préfixes
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/allocated-method-id/ — split cost allocation (depuis 1.3)
- https://www.finops.org/assets/terminology/ — amortization, blended / unblended, credit
- https://www.finops.org/framework/capabilities/forecasting/ — données *discount-adjusted, amortized*
