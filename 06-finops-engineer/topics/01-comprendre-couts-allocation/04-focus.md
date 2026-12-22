# FOCUS — FinOps Certified Engineer
> Fiche détaillée du sujet « FOCUS » de la mind map de [01 — Comprendre les coûts et les allouer](../01-comprendre-couts-allocation.md). Domaine officiel : **FOCUS** (thème du cours FCE), capabilities *Data Ingestion* et *Reporting & Analytics* du domaine **Understand Usage & Cost**.

## L'essentiel en 5 lignes
- **Principe** : FOCUS est une **spécification** ouverte qui donne le même schéma de coût à tous les fournisseurs ; version 1.5, ratifiée le 3 décembre 2026.
- Quatre coûts : `ListCost` ≥ `ContractedCost` ≥ `EffectiveCost` en agrégé, et `BilledCost` pour la facture ; l'achat d'engagement a `EffectiveCost = 0`.
- `ChargeCategory` = Usage, Purchase, Tax, Credit, Adjustment ; `ChargeClass = Correction` corrige une période close ; `CommitmentDiscountStatus = Unused` = engagement gaspillé.
- `Tags` = objet JSON de tags finalisés ; toute colonne propre au fournisseur commence par `x_`, obligatoire depuis la 1.0.
- 1.5 ajoute l'appelant (`PrincipalId`, `CredentialId`), `AllocatedServiceName`, la facturation des modèles IA dans `SkuPriceDetails` et le dataset SKU Price (preview).

## Quatre colonnes de coût
Bases Practitioner (définitions mot pour mot, billed vs accrual, blended / unblended, exemples) : [fiche FOCP FOCUS](../../../03-finops-practitioner/topics/03-understand-usage-cost/02-focus.md). Ici : colonnes, règles appliquées en SQL, versions, conversion.

| Colonne | Sens | Formule / règle | Requête typique |
|---|---|---|---|
| `ListCost` | Prix public suggéré | `ListUnitPrice × PricingQuantity` | Base des économies totales |
| `ContractedCost` | Prix négocié, **avant** engagements | = `ListCost` sans négociation ; `ContractedUnitPrice × PricingQuantity` | Gain de la négociation |
| `BilledCost` | Tel que facturé sur la période | Σ par `InvoiceId` = montant payable ; 0 pour une charge entièrement couverte | Rapprochement, trésorerie |
| `EffectiveCost` | Après toutes remises, engagements amortis | Usage couvert = sa part de l'achat ; achat couvrant = 0 | Showback, unit economics, forecast, anomalies |

### Règles à savoir appliquer
- `EffectiveCost = BilledCost` pour **Tax** et **Credit**, pour l'usage **non couvert**, et pour un **Purchase qui ne couvre rien** (ex. forfait de support).
- `EffectiveCost = 0` sur un **Purchase destiné à couvrir** d'autres charges (achat d'engagement), même si l'usage couvert est dans un autre dataset.
- Sur la période de l'engagement, quand les deux côtés sont présents : **Σ EffectiveCost (achat + couvert) = Σ BilledCost**. Sur un seul mois de facture, les sommes peuvent différer.
- Les 4 colonnes sont obligatoires, décimales, jamais nulles, en `BillingCurrency`.

### Décomposer les économies

| Écart | Signification |
|---|---|
| `ListCost − ContractedCost` | Remise **négociée** |
| `ContractedCost − EffectiveCost` | Remise d'**engagement** (diminuée par la part Unused) |
| `ListCost − EffectiveCost` | Économie **totale** |
| (List − Effective) / List | **Taux d'économie total** (toutes remises, base prix public) |

Ce taux n'est **pas** l'ESR officiel. Le use case FOCUS *Determine Effective Savings Rate by Service* calcule l'ESR sur `ContractedCost` : (Contracted − Effective) / Contracted, soit les économies d'**engagement** seules ; le Framework le définit comme 1 − dépense réelle ÷ équivalent on-demand. Formules et calculs : [Métriques de tarif](../03-optimisation-tarif/03-metriques.md).

FOCUS 1.5 resserre les définitions : les colonnes List et Contracted **séparent** désormais les conditions négociées des programmes d'engagement, et `ContractedUnitPrice` peut être absent quand le contrat n'a pas de prix unitaire (certains forfaits). Les calculs d'économies d'un historique 1.2 et d'un jeu 1.5 peuvent donc différer.

```sql
-- Décomposition des économies sur l'usage (hors corrections)
SELECT SUM(ListCost) AS list, SUM(ContractedCost) AS contracted, SUM(EffectiveCost) AS effective,
       SUM(ListCost) - SUM(ContractedCost)      AS negotiated_savings,
       SUM(ContractedCost) - SUM(EffectiveCost) AS commitment_savings,
       ROUND(100.0 * (SUM(ListCost) - SUM(EffectiveCost)) / SUM(ListCost), 1) AS total_savings_rate_pct,
       ROUND(100.0 * (SUM(ContractedCost) - SUM(EffectiveCost)) / SUM(ContractedCost), 1) AS esr_focus_pct
FROM focus_lab WHERE ChargeCategory = 'Usage' AND ChargeClass IS NULL;
-- Jeu focus_lab du lab du topic 01 : list 9 800 · contracted 9 330 · effective 8 980
-- négociation 470 · engagement 350 · taux d'économie total 8,4 % · ESR FOCUS 3,8 %
```
L'économie d'engagement du lab (350) = remise sur la VM couverte (1 350 − 900 = 450) − part Unused (100).

## ChargeCategory et ChargeClass

| `ChargeCategory` | Contenu | Traitement en allocation |
|---|---|---|
| **Usage** | Consommation, positive ou négative (remboursements inclus), lignes Unused d'engagement | Allocation directe (tags, compte) |
| **Purchase** | Achat d'avance ou récurrent : engagements, support, marketplace | Engagement : via l'usage couvert ; support : coût partagé |
| **Tax** | Taxes | Coût partagé, proportionnel |
| **Credit** | Montants accordés par le fournisseur (promotion, SLA) | Selon l'origine (équipe ou central) |
| **Adjustment** | Ce qui ne rentre ailleurs ; `EffectiveCost` peut différer de `BilledCost` | Cas par cas |

- `ChargeClass = 'Correction'` : la ligne corrige une période **déjà close** (refund, modification de crédit). Une correction d'une période encore ouverte a `ChargeClass` null.
- `ChargeFrequency` = One-Time, Recurring, Usage-Based.
- Mnémo : **« Un Petit Taxi Coûte Assez »**.

```sql
-- Billed vs effective par catégorie : l'engagement passe de Purchase (billed) à Usage (effective)
SELECT ChargeCategory, SUM(BilledCost) AS billed, SUM(EffectiveCost) AS effective
FROM focus_lab GROUP BY ALL ORDER BY billed DESC;
-- Lab : Usage 7 930 / 8 930 · Purchase 1 600 / 600 · Tax 500 / 500 · Credit −200 / −200 · total 9 830 = 9 830

-- Corrections publiées ce mois sur des périodes closes (à isoler des tendances)
SELECT SubAccountName, ServiceName, ChargePeriodStart, BillingPeriodStart, SUM(BilledCost) AS correction
FROM focus WHERE ChargeClass = 'Correction' GROUP BY ALL;
```

## Colonnes d'engagement

| Colonne | Valeurs / rôle |
|---|---|
| `CommitmentDiscountId`, `Name`, `Type` | Identifiant, nom, type d'engagement (ex. *Savings Plan*, *Reserved Instance*) |
| `CommitmentDiscountCategory` | **Spend** (montant engagé) ou **Usage** (quantité engagée) |
| `CommitmentDiscountStatus` | **Used** ou **Unused** ; null sans engagement ; obligatoire si engagement et Usage |
| `CommitmentDiscountQuantity`, `CommitmentDiscountUnit` | Quantité d'engagement consommée et son unité |
| `CommitmentProgramEligibilityDetails` (1.4+) | JSON `{"CommitmentPrograms":[{"ProgramType": …}]}` : programmes qui **pourraient** couvrir la charge → **dénominateur** des taux de couverture |
| `CapacityReservationId`, `CapacityReservationStatus` (1.1+) | Réservation de **capacité** (sans remise) ; Used / Unused |
| `ContractApplied` (1.3+) | JSON qui relie la charge à un ou plusieurs engagements **contractuels** (dataset Contract Commitment) |
| `PricingCategory` | Standard, **Dynamic** (spot…), **Committed**, Other |

```sql
-- Utilisation d'un engagement : Used vs Unused (EffectiveCost)
SELECT CommitmentDiscountId,
       SUM(EffectiveCost) FILTER (WHERE CommitmentDiscountStatus = 'Used')   AS used_cost,
       SUM(EffectiveCost) FILTER (WHERE CommitmentDiscountStatus = 'Unused') AS unused_cost,
       ROUND(100.0 * used_cost / (used_cost + unused_cost), 1) AS utilization_pct
FROM focus_lab WHERE CommitmentDiscountStatus IS NOT NULL GROUP BY ALL;
-- Lab : sp-001 · used 900 · unused 100 · utilization 90,0 %

-- Couverture (base ContractedCost, compute éligible)
SELECT SUM(ContractedCost) FILTER (WHERE CommitmentDiscountStatus = 'Used') AS covered,
       SUM(ContractedCost) FILTER (WHERE ServiceCategory = 'Compute' AND ChargeCategory = 'Usage'
                                  AND COALESCE(CommitmentDiscountStatus,'') <> 'Unused') AS eligible,
       ROUND(100.0 * covered / eligible, 1) AS coverage_pct
FROM focus_lab;
-- Lab : covered 1 350 · eligible 4 830 · coverage 28,0 %
```
- Avec un jeu 1.4+, préférer le dénominateur **`CommitmentProgramEligibilityDetails` non null** à l'approximation « tout le compute » (use case *Calculate commitment discount coverage rate with eligibility-adjusted denominator*).
- Les lignes **Unused** n'ont souvent pas de `ResourceId` : elles tombent dans le « non alloué » d'un rapport par ressource. Détails des métriques d'engagement : [Métriques de tarif](../03-optimisation-tarif/03-metriques.md).

## Tags et colonnes personnalisées x_
### `Tags`
- Type **JSON Object** (sérialisé en chaîne si besoin) ; colonne conditionnelle (*Includes Tags*), présente depuis 1.0-preview ; peut être null.
- Contient **tous** les tags utilisateur et fournisseur, **seulement des tags finalisés** : *« A tag becomes finalized when a single value is selected from a set of possible tag values »* ; l'héritage (compte → ressource) est résolu par le fournisseur, l'exemple de la spec fait gagner la ressource.
- Tags **définis par le fournisseur** : préfixe propre au fournisseur, documenté. Tags **utilisateur** : clé telle que saisie si un seul schéma de tags (pas de préfixe).
- Tag sans valeur : valeur booléenne `true`.

```sql
-- DuckDB : extraire un tag ; Databricks : get_json_object(Tags, '$.team') ; BigQuery : JSON_VALUE(Tags, '$.team')
SELECT COALESCE(json_extract_string(Tags, '$.team'), '(untagged)') AS team,
       SUM(BilledCost) AS billed, SUM(EffectiveCost) AS effective
FROM focus_lab GROUP BY ALL ORDER BY effective DESC;
-- Lab : web 1 080 billed / 1 980 effective : en billed, web semble ne pas payer ses VM couvertes
```

### Colonnes personnalisées `x_`
- 1.0 et 1.1 : *« All custom columns MUST be prefixed with a consistent x_ prefix »* ; elles **devraient** (SHOULD) être placées après les colonnes FOCUS, sans être intercalées.
- 1.5 (attribut *Custom Column Handling*, depuis 1.4) : préfixe `x_` **obligatoire**, PascalCase après le préfixe, 50 caractères maximum conseillés, suffixes `Id` / `Name`, schéma documenté pour une colonne JSON.
- Même règle pour les **clés personnalisées** dans les colonnes JSON (`SkuPriceDetails`, `ContractApplied`, `CommitmentProgramEligibilityDetails`) : `x_MyCustomKey`.
- Exemples : `x_SkuMeterCategory`, colonnes AWS de l'export *FOCUS with AWS columns*.

## Nouveautés de la version 1.5
### Datasets

| Dataset | Colonnes | Statut |
|---|---|---|
| **Cost and Usage** | 69 | Principal |
| Billing Period | 6 | Statut et dates des périodes |
| Contract Commitment | 30 | Engagements contractuels |
| Invoice Detail | 22 | Lignes de facture (depuis 1.4) |
| **SKU Price** | 23 | **Preview** : non évalué pour la conformité, peut changer sans préavis |

### Nouveautés
- **Attribution par demandeur** (colonnes conditionnelles, condition *Includes Requester Attribution*) :
  - `PrincipalId` : le principal (utilisateur, compte de service) à qui l'accès est accordé ; stable malgré la rotation des secrets ; **ne doit jamais** contenir une valeur qui authentifie (clé d'API, token, mot de passe).
  - `CredentialId` : la credential envoyée avec la requête, pour l'audit ; même interdiction de contenir le secret.
  - `RequesterDetails` : attributs descriptifs (nom affiché, type).
  - Le demandeur n'est pas forcément le bénéficiaire : sur une plateforme partagée, voir `AllocatedServiceName`.
- Aucune colonne n'est supprimée ni renommée en 1.5.
- **`AllocatedServiceName`** : service qui reçoit un coût réparti par le fournisseur (split cost allocation).
- **AI Model Billing** (*supported feature* depuis 1.5, **non** marquée preview) : propriétés de `SkuPriceDetails` `ModelDeveloper`, `ModelFamily`, `ModelId`, `ModelVersion`, `TokenDirection` (**Input** / **Output** ; les tokens de raisonnement sont Output), `TokenCacheAction` (**Uncached**, **Read**, **Write**, **Other**). Un token caché rapporté sur sa propre ligne n'est compté qu'une fois dans `ConsumedQuantity`. Propriétés recommandées, pas obligatoires.
- **Unités** de comptage ajoutées : `Characters`, `Images`, `Messages`, `Pages`.
- **6 raffinements qui changent les résultats** : List / Contracted séparent négocié et engagement ; *consumption currency* (crédits de plateforme sans code ISO 4217) remplace la *virtual currency* ; `SkuId`, `SkuMeter`, `SkuPriceId`, `SkuPriceDetails` rattachés au `ServiceProviderName`, un `SkuPriceId` par palier de prix ; `ContractedUnitPrice` absent possible ; durée d'engagement en plus grande unité entière (**« 1 Year »** et non « 12 Months ») ; `ServiceSubcategory` **Bare Metal** séparée de *Virtual Machines*.
- Preview : dataset SKU Price et ses 2 features (*Catalog Discovery and Price Estimation*, *Rate Optimization and Contract Evaluation*).

```sql
-- Coût effectif par million de tokens et par modèle (d'après l'exemple de la spec 1.5)
SELECT ServiceProviderName,
       JSON_VALUE(SkuPriceDetails, '$.ModelId')          AS ModelId,
       JSON_VALUE(SkuPriceDetails, '$.TokenDirection')   AS TokenDirection,
       JSON_VALUE(SkuPriceDetails, '$.TokenCacheAction') AS TokenCacheAction,
       SUM(ConsumedQuantity) AS TotalTokens,
       SUM(EffectiveCost) * 1000000 / NULLIF(SUM(ConsumedQuantity), 0) AS EffectiveCostPerMillionTokens
FROM CostAndUsage
WHERE ChargeCategory = 'Usage' AND ServiceCategory = 'AI and Machine Learning' AND ConsumedUnit = 'Tokens'
GROUP BY 1, 2, 3, 4;
```

## Historique des versions (approfondissement)

| Version | Changement à connaître |
|---|---|
| 1.0 | Première GA ; `ProviderName`, `PublisherName` ; préfixe `x_` obligatoire |
| 1.1 | `CapacityReservation*`, `CommitmentDiscountQuantity/Unit`, `SkuPriceDetails` |
| 1.2 | Extension SaaS / PaaS ; version livrée aujourd'hui par AWS et Azure (1.2-preview, qui garde `ProviderName` et `PublisherName` et ajoute des colonnes `x_` comme `x_ResourceGroupName`) |
| 1.3 | `ServiceProviderName` + `HostProviderName` (Provider / Publisher dépréciés) ; colonnes `Allocated*` ; `ContractApplied` |
| 1.4 | Provider / Publisher **retirés** ; datasets Billing Period et Invoice Detail ; `InvoiceDetailId` ; `CommitmentProgramEligibilityDetails` |
| **1.5** | Requester attribution, `AllocatedServiceName`, AI Model Billing, SKU Price (preview) |

Piège de lab : un jeu **FOCUS 1.0** (ex. `focus_sample.csv` du dépôt FOCUS-Sample-Data) contient `ProviderName`, pas `ServiceProviderName`.

## Familles de colonnes (Cost and Usage)

| Famille | Colonnes | Sert à | Exemples de valeurs |
|---|---|---|---|
| **Compte** | `BillingAccountId/Name/Type`, `SubAccountId/Name/Type` | Allocation par hiérarchie, rapprochement par facture | `BillingAccountType` = *Billing Profile* ; `SubAccountName` = *prod-data* |
| **Fournisseur** | `ServiceProviderName`, `HostProviderName`, `InvoiceIssuerName` | Qui vend, qui héberge, qui facture | SaaS acheté en marketplace : vendeur *Databricks*, émetteur *Microsoft* |
| **Période** | `BillingPeriodStart/End`, `ChargePeriodStart/End` | Mois de facture ou date d'usage | `2027-10-01T00:00:00Z` |
| **Nature de la charge** | `ChargeCategory`, `ChargeClass`, `ChargeFrequency`, `ChargeDescription` | Séparer usage, achats, taxes, crédits, corrections | `Usage`, `Purchase`, `Tax`, `Credit`, `Adjustment` ; `Correction` ; `One-Time`, `Recurring`, `Usage-Based` |
| **Coûts** | `BilledCost`, `EffectiveCost`, `ListCost`, `ContractedCost`, `BillingCurrency` | Facture, amorti, économies | voir [Quatre colonnes de coût](#quatre-colonnes-de-coût) |
| **Prix** | `ListUnitPrice`, `ContractedUnitPrice`, `PricingCategory`, `PricingCurrency*` | Vérifier les tarifs, repérer le spot | `PricingCategory` = `Standard`, `Dynamic` (spot…), `Committed`, `Other` |
| **Quantités** | `PricingQuantity/Unit`, `ConsumedQuantity/Unit` | Unit economics, rightsizing | Pricing : *730 Hours* ou *1 000 Requests* ; Consumed : *730 Hours* |
| **Engagements** | `CommitmentDiscountId/Name/Type/Category/Status/Quantity/Unit` | Couverture, utilisation, gaspillage | `Category` = `Spend` ou `Usage` ; `Status` = `Used` ou `Unused` |
| **Capacité** | `CapacityReservationId/Status` | Réservations de capacité, sans remise | `Used`, `Unused` |
| **Ressource et lieu** | `ResourceId/Name/Type`, `RegionId/Name`, `AvailabilityZone` | Allocation fine, egress par région | `RegionId` = *westeurope* |
| **Service** | `ServiceCategory` (19 valeurs), `ServiceSubcategory`, `ServiceName` | Comparaison multi-cloud homogène | `Compute`, `Storage`, `Networking`… |
| **SKU** | `SkuId`, `SkuPriceId`, `SkuMeter`, `SkuPriceDetails` | Lien au catalogue de prix | — |
| **Allocation** | `Tags`, `AllocatedMethodId/Details`, `AllocatedResourceId/Name`, `AllocatedTags`, `AllocatedServiceName` | Allocation, split par le fournisseur | `{"team":"data","env":"prod"}` |
| **Facture** | `InvoiceId`, `InvoiceDetailId` (1.4+) | Rapprochement ligne à ligne | — |
| **Personnalisées** | **`x_…`** | Colonnes propres au fournisseur | `x_SkuMeterCategory`, `x_ResourceGroupName` (Azure), colonnes AWS de l'export FOCUS |

Les 19 valeurs de `ServiceCategory` : AI and Machine Learning, Analytics, Business Applications, Compute, Databases, Developer Tools, Identity, Integration, Internet of Things, Management and Governance, Media, Migration, Mobile, Multicloud, Networking, Security, Storage, Web, Other.

## Convertir, valider, exploiter
- **Exports FOCUS natifs** d'abord : AWS (1.0 et 1.2), Azure (1.2-preview), GCP (preview), OCI, plusieurs SaaS (Databricks, Snowflake…).
- Sinon **FOCUS converters** (`finopsfoundation/focus_converters`, CLI Python : AWS, Azure, Google Cloud, Oracle) ou les outils du Microsoft FinOps toolkit.
- **FOCUS validator** : contrôle de conformité d'un jeu converti.
- **FOCUS Use Cases library** (focus.finops.org/use-cases) : questions classées par capability avec la requête SQL : *Analyze tag coverage*, *Identify unused commitments*, *Calculate commitment discount coverage rate with eligibility-adjusted denominator*, *Effective cost by service and region*, *Identify anomalous daily spending by subaccount*, *Verify accuracy of provider invoices*…
- **FOCUS Sandbox** : requêtes SQL sur des données réelles anonymisées.
- **Normalisation multi-cloud** : une devise de reporting (taux daté), comparaison par `ServiceCategory` / `ServiceSubcategory` plutôt que par noms de services, quantités comparées seulement à unités identiques, hiérarchie mappée (`SubAccountId` = compte AWS, subscription, projet), clés de tags unifiées, colonnes `x_` gardées pour le détail.

## Tableaux de comparaison / de décision

| Question | Colonne / filtre |
|---|---|
| Montant de la facture | Σ `BilledCost` par `InvoiceId` |
| Coût d'une équipe, engagements étalés | Σ `EffectiveCost` par tag |
| Gaspillage d'engagement | `CommitmentDiscountStatus = 'Unused'` |
| Charge qui corrige un mois clos | `ChargeClass = 'Correction'` |
| Spot | `PricingCategory = 'Dynamic'` |
| Vendeur d'un SaaS acheté en marketplace | `ServiceProviderName` (émetteur : `InvoiceIssuerName`) |
| Qui a appelé l'API facturée | `PrincipalId` / `CredentialId` (1.5) |
| Modèle IA et sens des tokens | `SkuPriceDetails.ModelId`, `TokenDirection`, `TokenCacheAction` |
| Part répartie par le fournisseur | `AllocatedMethodId IS NOT NULL` |

## Pièges d'examen
- « FOCUS est un outil » → **spécification** ; converter et validator sont des outils autour.
- « Toute ligne Purchase a un `EffectiveCost` nul » → seulement l'achat d'engagement qui couvre d'autres charges.
- « Σ EffectiveCost = Σ BilledCost chaque mois » → vrai sur la période de l'engagement, pas forcément sur un mois.
- « `ContractedCost` inclut les remises d'engagement » → non, **avant** engagements.
- « Les infos de modèle IA sont de nouvelles colonnes » → non, des **propriétés de `SkuPriceDetails`**.
- « `PrincipalId` dit qui profite de la dépense » → non, **qui a appelé** ; la valeur ne doit jamais être un secret.
- « AI Model Billing est en preview » → non ; ce qui est en preview en 1.5, c'est le dataset **SKU Price** et ses 2 features.
- Chercher `ServiceProviderName` dans un jeu 1.0 : la colonne s'appelle `ProviderName`.
- Une colonne propre au fournisseur sans `x_` n'est pas conforme.
- Appeler « ESR » le ratio (List − Effective) / List : c'est le **taux d'économie total** ; l'ESR du use case FOCUS se calcule sur `ContractedCost`.

## Questions flash
1. Quelle colonne sommer pour un showback qui étale un achat de réservation ?
<details><summary>Réponse</summary>

`EffectiveCost`.
</details>

2. `EffectiveCost` d'un forfait de support mensuel (Purchase) ?
<details><summary>Réponse</summary>

= `BilledCost` : l'achat ne couvre aucune autre charge.
</details>

3. Comment isoler l'économie due aux engagements ?
<details><summary>Réponse</summary>

`ContractedCost − EffectiveCost`.
</details>

4. Que signifie `ChargeClass = 'Correction'` ?
<details><summary>Réponse</summary>

La ligne corrige une période de facturation **déjà close** (refund, crédit modifié).
</details>

5. Valeurs autorisées de `TokenCacheAction` ?
<details><summary>Réponse</summary>

Uncached, Read, Write, Other.
</details>

6. Quelle colonne sert de dénominateur « éligible » pour la couverture d'engagement depuis 1.4 ?
<details><summary>Réponse</summary>

`CommitmentProgramEligibilityDetails` (non null quand la charge est éligible à un programme).
</details>

7. Qu'est-ce qu'un tag finalisé ?
<details><summary>Réponse</summary>

Un tag dont une seule valeur a été retenue parmi les valeurs possibles de la clé (héritage résolu par le fournisseur).
</details>

8. Quels éléments de FOCUS 1.5 sont en preview ?
<details><summary>Réponse</summary>

Le dataset **SKU Price** (23 colonnes) et ses features *Catalog Discovery and Price Estimation* et *Rate Optimization and Contract Evaluation*.
</details>

9. Préfixe d'une colonne personnalisée et depuis quand ?
<details><summary>Réponse</summary>

`x_`, obligatoire depuis FOCUS 1.0.
</details>

10. Sur le lab, taux d'économie total et ESR FOCUS : quelles bases ?
<details><summary>Réponse</summary>

Taux d'économie total = (List − Effective) / List = 820 / 9 800 = **8,4 %** ; ESR FOCUS = (Contracted − Effective) / Contracted = 350 / 9 330 = **3,8 %**.
</details>

11. Durée d'engagement d'un an en 1.5 : « 12 Months » ou « 1 Year » ?
<details><summary>Réponse</summary>

**« 1 Year »** (plus grande unité entière).
</details>

## Sources
- https://focus.finops.org/docs/use-cases/v1-4/determine-effective-savings-rate-by-service/ — ESR = (ContractedCost − EffectiveCost) / ContractedCost, exclusion des achats
- https://learn.microsoft.com/en-us/azure/cost-management-billing/dataset-schema/cost-usage-details-focus — schéma de l'export FOCUS Azure 1.2-preview (`ProviderName`, `x_ResourceGroupName`)
- https://focus.finops.org/docs/specification/v1-5/ — datasets, liste des 69 colonnes Cost and Usage
- https://www.finops.org/insights/introducing-focus-1-5/ — ratification, nouveautés, 6 raffinements, preview, unités
- https://focus.finops.org/docs/specification/v1-5/features/ai-model-billing/ — feature depuis 1.5, requêtes exemples
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/sku-price-details/ — propriétés, valeurs de `TokenDirection` / `TokenCacheAction`, clés `x_`
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/principal-id/ et https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/credential-id/ — attribution par demandeur
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/tags/ — JSON, tags finalisés, préfixes
- https://focus.finops.org/docs/specification/v1-0/attributes/column-naming-and-ordering/ — `x_` obligatoire en 1.0, ordre des colonnes
- https://focus.finops.org/docs/specification/v1-5/attributes/custom-column-handling/ — règles 1.5 des colonnes personnalisées (depuis 1.4)
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/commitment-program-eligibility-details/ — dénominateur de couverture (depuis 1.4)
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/contract-applied/ — depuis 1.3
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/capacity-reservation-status/ — depuis 1.1
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/invoice-detail-id/ — depuis 1.4
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/service-category/ — 19 valeurs
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/effective-cost/ — règles d'EffectiveCost
- https://focus.finops.org/use-cases/ — bibliothèque de cas d'usage
- https://github.com/finopsfoundation/focus_converters — converters
