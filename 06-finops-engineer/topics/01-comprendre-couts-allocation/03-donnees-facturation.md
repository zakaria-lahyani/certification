# Données de facturation — FinOps Certified Engineer
> Fiche détaillée du sujet « Données de facturation » de la mind map de [01 — Comprendre les coûts et les allouer](../01-comprendre-couts-allocation.md). Domaine officiel : **Data** (thème du cours FCE), capability **Data Ingestion** du domaine *Understand Usage & Cost*.

## L'essentiel en 5 lignes
- **Principe** : un export de coût est une photo du mois à date, réécrite chaque jour ; le pipeline remplace le mois, puis rapproche la facture.
- **Billed** (`BilledCost`) = facture et trésorerie ; **amorti** (`EffectiveCost`) = engagements étalés, pour le showback, les unit economics et la prévision.
- La donnée récente est **estimée** : Azure ajoute des charges tardives jusqu'à **72 h** après clôture ; AWS peut réviser le mois précédent pendant deux semaines.
- Exports natifs : AWS Data Exports (CUR 2.0, FOCUS 1.0 et 1.2), Azure Cost Management exports (FOCUS 1.2-preview), GCP export BigQuery (FOCUS en preview).
- Pipeline : ingest → normalize (FOCUS) → enrich → store → serve ; contrôles : Σ `BilledCost` = facture, fraîcheur, volume de lignes, % non tagué.

## Comment fonctionne une donnée de facturation
### Granularité et stabilité
- **Grain** : une ligne par combinaison ressource × meter × période de charge ; `ChargePeriodStart/End` en FOCUS. Grain horaire pour l'analyse fine, quotidien pour les tableaux de bord, mensuel pour la facture.
- **Donnée provisoire** : les coûts du jour sont estimés et peuvent être révisés. Azure exécute même, les **5 premiers jours du mois**, un second run quotidien qui régénère le mois précédent, car des charges tardives peuvent entrer dans la facture jusqu'à **72 h** après la clôture.
- **Corrections** après clôture : en FOCUS, `ChargeClass = 'Correction'` marque une ligne qui corrige une période de facturation **déjà close** (voir [FOCUS](04-focus.md)).
- **Délais de disponibilité** : Azure, données de coût généralement disponibles en 8 à 24 h ; AWS, première livraison d'un export jusqu'à 24 h après sa création puis rafraîchissement au moins quotidien ; GCP, export alimenté plusieurs fois par jour.

### Période de charge vs période de facturation

| Colonne FOCUS | Sens | Usage |
|---|---|---|
| `ChargePeriodStart/End` | Quand l'usage a eu lieu | Tendances, anomalies, unit economics |
| `BillingPeriodStart/End` | Sur quelle facture la ligne tombe | Rapprochement, clôture comptable |

Une correction de janvier publiée en mars a un `BillingPeriodStart` en mars : filtrer sur la mauvaise colonne déplace des coûts d'un mois à l'autre.

## Coût facturé ou coût amorti
Rappel détaillé (définitions FOCUS, égalité des sommes) : fiche FOCP [FOCUS](../../../03-finops-practitioner/topics/03-understand-usage-cost/02-focus.md). Vue ingénieur :

| Besoin | Base | Export à utiliser |
|---|---|---|
| Rapprocher la facture, prévoir la trésorerie | **Billed** | Azure *actual*, CUR 2.0 `line_item_unblended_cost`, FOCUS `BilledCost` |
| Showback par équipe avec engagements | **Amortized** | Azure *amortized*, FOCUS `EffectiveCost` |
| Unit economics, forecast | **Amortized** | FOCUS `EffectiveCost` |
| Économies réalisées | List / Contracted vs Effective | FOCUS `ListCost`, `ContractedCost`, `EffectiveCost` |
| Budgets Azure | **Actual** (les budgets n'incluent pas l'amortissement) | — |

### Exemple pas à pas
Savings plan 1 an payé d'avance le 1er mars : **12 000 €**, couvre des VM.

| Mois | Billed (facture) | Amortized (`EffectiveCost`) |
|---|---|---|
| Mars | 12 000 (achat) + 0 (usage couvert) | 1 000 |
| Avril à février | 0 | 1 000 par mois |
| **Total 12 mois** | **12 000** | **12 000** |

Un dashboard d'équipe en billed montrerait 12 000 € en mars puis 0 : inutilisable pour le showback. Un dashboard de trésorerie en amortized raterait le décaissement de mars.

## Exports natifs

| Fournisseur | Export et jeux de données | Destination et rafraîchissement |
|---|---|---|
| **AWS** | **Data Exports** : *CUR 2.0*, *FOCUS 1.0 with AWS columns*, *FOCUS 1.2 with AWS columns*, *Cost optimization recommendations*, *Cost and usage dashboard*, *Carbon emissions* | S3 ; première livraison sous 24 h, puis à chaque mise à jour des données source, **au moins une fois par jour** (carbone : au moins une fois par mois) |
| **Azure** | **Cost Management exports** : *Cost and usage details* (actual), (amortized), (**FOCUS**), (usage only, existant seulement), *Price sheet*, *Reservation details / recommendations / transactions* | Storage account ; daily month-to-date ou mensuel ; **overwrite** activé par défaut |
| **GCP** | **Cloud Billing export to BigQuery** : *Standard usage cost*, *Detailed usage cost* (niveau ressource), *Pricing*, *CUD metadata* (preview), **FOCUS usage cost** (preview) | BigQuery ; alimenté plusieurs fois par jour |
| **SaaS** | Databricks `system.billing.usage` + `system.billing.list_prices` ; Snowflake, MongoDB, etc. | Plusieurs éditeurs publient aussi du FOCUS ; voir [Tables système Databricks](../../../02-databricks-de-professional/topics/04-monitoring-alerting/01-tables-systeme.md) |

Points clés par fournisseur :
- **AWS** : limites par table, **5** exports CUR 2.0 et **2** par table FOCUS ; création en console (choix de la table) ou par SDK / CLI (requête SQL de sélection de colonnes et de filtres) ; CUR 2.0 propose les options *resource IDs* et *split cost allocation data* (conteneurs ECS / EKS, réseau NAT et peering, préfixes S3).
- **AWS** : le « jusqu'à trois fois par jour » est une capacité du **CUR legacy** ; pour Data Exports, la doc ne garantit que « au moins une fois par jour », et le rythme réel peut varier.
- **Azure** : CSV (None / Gzip) ou **Parquet** (None / **Snappy**) ; **partitionnement** toujours actif (fichiers < 1 Go non compressés) avec un `manifest.json`.
- **Azure** : l'export FOCUS réunit actual **et** amortized dans un seul jeu, version **1.2-preview** ; il n'existe ni au scope management group ni pour les subscriptions MOSP (pay-as-you-go).
- **GCP** : dataset multi-région US / EU, données depuis le **début du mois précédent** (backfill jusqu'à 5 jours) ; dataset régional, **aucune** donnée rétroactive ; pricing jamais rétroactif ; changer de dataset ne recopie pas l'historique.

### Décision : quel export pour quel besoin ?

| Besoin | Export conseillé | Pourquoi |
|---|---|---|
| Rapprocher la facture Azure / AWS | Actual / CUR 2.0 (`BilledCost` si FOCUS) | Correspond au montant payable |
| Showback par équipe avec réservations / savings plans | Amortized ou **FOCUS** (`EffectiveCost`) | Étale les engagements |
| Vue multi-cloud homogène | **FOCUS** de chaque fournisseur | Même schéma, même sémantique |
| Coût par ressource / par pod | CUR 2.0 *resource IDs* + *split cost allocation* ; GCP *detailed* ; Azure FOCUS (`ResourceId`) | Granularité ressource |
| Coût d'une architecture avant déploiement | Price sheet / Pricing export (FOCUS 1.5 : dataset *SKU Price*, preview) | Prix négociés |
| Piloter les engagements | Reservation details / transactions, CUD metadata, colonnes `CommitmentDiscount*` | Couverture et utilisation |

## Détails des exports AWS et Azure (approfondissement)
### AWS : livraison, partitions et rafraîchissement
- Chemin : `s3://<bucket>/<prefix>/<export>/data/BILLING_PERIOD=YYYY-MM/` ; un `Manifest.json` par partition, livré **après** tous les fichiers de données.
- **Overwrite** : seule la dernière version du mois est gardée. **Create new** : chaque rafraîchissement reste dans un sous-dossier `<timestamp>-<execution-id>` (plus de stockage).
- Le mois en cours est rafraîchi jusqu'à sa fin ; AWS peut encore mettre à jour le mois précédent pendant les **deux semaines** qui suivent sa clôture : le pipeline doit alors remplacer cette partition aussi.

### Azure : fréquences, rattrapage et manifest

| Jeu de données | Fréquences proposées |
|---|---|
| Cost and usage details (actual, amortized, FOCUS) | One-time, **daily month-to-date**, monthly (mois précédent), monthly (mois de facturation précédent) |
| Price sheet | One-time, mois courant, daily du mois courant |
| Reservation transactions | One-time, daily, monthly |

| Historique | Portail | REST API |
|---|---|---|
| Cost and usage (actual, amortized, FOCUS) | **13 mois** (*Export selected dates*, un mois à la fois) | **7 ans** |
| Price sheet | 13 mois | EA 25 mois, MCA / MPA 13 mois |
| Reservation recommendations | Snapshot courant seulement | Idem |

- Arborescence : `Container/Directory/ExportName/[YYYYMMDD-YYYYMMDD]/[RunID]/` ; avec overwrite, **un seul RunID** par mois ; sans overwrite, un RunID par run (30 par mois en daily).
- Ne jamais deviner les noms de partitions : lire le `manifest.json` (`blobCount`, `dataRowCount`, liste `blobs`).

```json
{
  "manifestVersion": "2024-04-01",
  "dataRowCount": 36,
  "exportConfig": { "type": "ReservationRecommendations", "timeFrame": "MonthToDate" },
  "deliveryConfig": { "partitionData": true, "dataOverwriteBehavior": "OverwritePreviousReport",
                      "fileFormat": "Csv", "compressionMode": "None" },
  "runInfo": { "runId": "bbac73f1-...", "startDate": "2025-03-01T00:00:00", "endDate": "2025-03-21T00:00:00Z" },
  "blobs": [ { "blobName": "folder/sample/.../part0.csv", "dataRowCount": 36 } ]
}
```
(extrait raccourci de l'exemple de la documentation Microsoft)

## Pipeline : ingérer, normaliser, enrichir, stocker, servir

| Étape | Ce qu'on fait | Choix d'ingénieur / pièges |
|---|---|---|
| **Ingest** | Exports natifs vers S3 / ADLS / BigQuery, ou API | Lire le `manifest.json` ; respecter l'overwrite ; idempotence ; alerte si un export manque |
| **Normalize** | Mapper vers **FOCUS** (export natif ou converter) | Devise, UTC, typage **décimal** (ne pas tronquer les coûts), colonnes `x_` conservées |
| **Enrich** | Joindre tags, **CMDB**, annuaire des équipes, données business | Correction des tags (casse, alias), tags synthétiques, mapping compte → BU, répartition des coûts partagés |
| **Store** | Delta / Parquet partitionné par `BillingPeriodStart` + fournisseur | Remplacer la partition du mois (`MERGE` / `replaceWhere`), garder le brut (*bronze*) |
| **Query / Serve** | Vues amorties, dashboards, API, alertes | Indiquer **périmètre, devise, base de coût, dernier rafraîchissement** ; self-service |

### Idempotence : remplacer le mois, pas l'ajouter
```sql
-- Databricks / Delta : réécrire uniquement la partition du mois livré
INSERT INTO finops.silver.focus_costs
REPLACE WHERE BillingPeriodStart = DATE'2027-10-01' AND ServiceProviderName = 'Microsoft'
SELECT * FROM finops.bronze.focus_azure_latest_run;
```
```python
# Équivalent PySpark
(df.write.format("delta").mode("overwrite")
   .option("replaceWhere", "BillingPeriodStart = '2027-10-01' AND ServiceProviderName = 'Microsoft'")
   .saveAsTable("finops.silver.focus_costs"))
```
```sql
-- DuckDB / SQL générique : supprimer puis insérer dans une transaction
BEGIN;
DELETE FROM focus_costs WHERE BillingPeriodStart = DATE '2027-10-01' AND ServiceProviderName = 'Microsoft';
INSERT INTO focus_costs SELECT * FROM read_parquet('export/20271001-20271031/run-latest/*.parquet');
COMMIT;
```
- Pourquoi : chaque fichier daily contient **tout le mois à date**. Après 7 jours d'ajout, le 1er du mois est compté 7 fois.
- Le run du mois précédent livré les 5 premiers jours (Azure) doit aussi **remplacer** la partition du mois précédent.

### Normaliser plusieurs sources
- **Devise** : `BillingCurrency` peut différer d'un fournisseur à l'autre ; convertir vers une devise de reporting avec un taux daté et documenté.
- **Temps** : tout en UTC ; FOCUS impose des dates ISO 8601 en UTC.
- **Types** : coûts en décimal ; Azure signale des écarts de totaux dus à des outils qui tronquent les décimales (Power BI, Excel).
- **Hiérarchie** : `SubAccountId` = compte AWS, subscription Azure, projet GCP.
- **Tags** : unifier la casse et les alias (`CostCenter`, `costcenter`, `cost-center`).
- **Version FOCUS** : un jeu 1.0 contient `ProviderName`, un jeu 1.3+ `ServiceProviderName` ; prévoir une vue de compatibilité.

### Contrôles qualité automatiques
```sql
-- 1. Rapprochement : Σ BilledCost par facture = montant facturé (table invoices saisie depuis les PDF ou l'API)
SELECT f.InvoiceIssuerName, f.InvoiceId, ROUND(SUM(f.BilledCost), 2) AS billed, i.amount_due,
       ROUND(SUM(f.BilledCost) - i.amount_due, 2) AS gap
FROM focus_costs f JOIN invoices i USING (InvoiceIssuerName, InvoiceId)
GROUP BY ALL HAVING ABS(gap) > 0.01;

-- 2. Fraîcheur : dernière date d'usage par fournisseur (alerte si < J-2)
SELECT ServiceProviderName, MAX(ChargePeriodStart) AS last_charge
FROM focus_costs GROUP BY ALL;

-- 3. Volume : nombre de lignes par jour (une chute brutale = export incomplet)
SELECT DATE_TRUNC('day', ChargePeriodStart) AS d, COUNT(*) AS n
FROM focus_costs GROUP BY ALL ORDER BY d DESC LIMIT 14;
```
Autres contrôles : % du coût non tagué, présence de la donnée de J-1, ETL Processing Time < intervalle de mise à jour, **FOCUS validator** sur les jeux convertis.

### KPIs Data Ingestion (formules officielles)

| KPI | Formule |
|---|---|
| Cost Visibility Delay | Time of Displaying Cost − Time of Cost Generation |
| Frequency of Data Updates | Time of Latest Cost Update − Time of Previous Cost Update |
| ETL Processing Time | End Time − Start Time (doit être < fréquence de mise à jour) |
| Coverage | % du coût total disponible en reporting normalisé |

Cibles citées par la page : données de facturation **au moins une fois par jour**, problème de données investigué sous **1 jour ouvré**.

## Tableaux de comparaison / de décision

| Situation | Réponse |
|---|---|
| Coût du mois multiplié après quelques jours de pipeline | Exports daily **ajoutés** au lieu de remplacés |
| Écart de quelques euros entre export et portail | Décimales tronquées par l'outil de lecture |
| Écart en début de mois sur le mois précédent | Charges tardives (72 h) : relire le run de régénération |
| Besoin de 3 ans d'historique Azure | Export via REST API (jusqu'à 7 ans) |
| Activer l'export GCP aujourd'hui, besoin de l'année passée | Impossible : backfill limité au mois précédent (multi-région) |
| Rapport de showback qui « saute » le mois d'achat d'un engagement | Il est en billed : passer en amortized |
| Rapport de trésorerie | Billed |

## Pièges d'examen
- Additionner chaque fichier daily month-to-date : doublons.
- Sommer `EffectiveCost` pour rapprocher une facture : c'est `BilledCost` par `InvoiceId`.
- Filtrer sur `ChargePeriodStart` pour clôturer un mois comptable : c'est `BillingPeriodStart`.
- Croire que les données du jour sont définitives : elles sont estimées.
- Deviner les noms des fichiers partitionnés au lieu de lire le `manifest.json`.
- Croire que l'export FOCUS Azure existe au scope management group ou pour une subscription pay-as-you-go : non.
- Croire qu'un export GCP activé tard récupère tout l'historique : non.
- Croire qu'AWS Data Exports garantit trois rafraîchissements par jour : la doc garantit **au moins un** ; le « jusqu'à 3 » vient du CUR legacy.
- Construire un pipeline sans contrôle de rapprochement : on ne détecte ni doublon ni trou.
- Confondre « FOCUS export natif » et « FOCUS converter » : le premier est produit par le fournisseur, le second est un outil de conversion.

## Questions flash
1. Pourquoi un pipeline doit-il remplacer la partition du mois quand il charge un export daily ?
<details><summary>Réponse</summary>

Chaque fichier contient le mois à date ; l'ajouter compte plusieurs fois les mêmes jours.
</details>

2. Jusqu'à quand Azure peut-il ajouter des charges tardives au mois clos ?
<details><summary>Réponse</summary>

Jusqu'à **72 h** après la clôture du mois ; d'où un second run quotidien les 5 premiers jours du mois.
</details>

3. Formats et compressions possibles pour un export Azure FOCUS ?
<details><summary>Réponse</summary>

CSV (None ou Gzip) ou Parquet (None ou Snappy).
</details>

4. Quelle version de FOCUS produit l'export Azure ?
<details><summary>Réponse</summary>

**1.2-preview** (actual et amortized dans un seul jeu).
</details>

5. Quels types d'export FOCUS propose AWS Data Exports ?
<details><summary>Réponse</summary>

*FOCUS 1.0 with AWS columns* et *FOCUS 1.2 with AWS columns* (2 exports maximum par table).
</details>

6. Quel historique récupère un export GCP vers un dataset BigQuery régional ?
<details><summary>Réponse</summary>

Aucun : les données ne sont pas ajoutées rétroactivement (multi-région US / EU : depuis le début du mois précédent).
</details>

7. Quelle base de coût utilisent les budgets Azure ?
<details><summary>Réponse</summary>

Le coût **actual** : ils n'incluent pas l'amortissement.
</details>

8. Combien d'historique Azure via le portail et via l'API ?
<details><summary>Réponse</summary>

13 mois via le portail (un mois à la fois), jusqu'à 7 ans via l'API Exports - Execute.
</details>

9. Deux colonnes FOCUS pour séparer date d'usage et mois de facture ?
<details><summary>Réponse</summary>

`ChargePeriodStart/End` (usage) et `BillingPeriodStart/End` (facture).
</details>

10. Quel contrôle garantit que le dépôt correspond à la facture ?
<details><summary>Réponse</summary>

Σ `BilledCost` par `InvoiceId` (et `InvoiceIssuerName`) = montant de la facture.
</details>

## Sources
- https://docs.aws.amazon.com/cur/latest/userguide/dataexports-create.html — types de tables, limites par table, livraison sous 24 h, rafraîchissement au moins quotidien
- https://docs.aws.amazon.com/cur/latest/userguide/split-cost-allocation-data.html — split cost allocation dans CUR (conteneurs, réseau, S3)
- https://docs.aws.amazon.com/cur/latest/userguide/dataexports-export-delivery.html — chemins et partitions, manifest, overwrite ou create new, rafraîchissement au moins quotidien, mois précédent révisable deux semaines
- https://docs.aws.amazon.com/cur/latest/userguide/what-is-cur.html — CUR legacy : mise à jour jusqu'à trois fois par jour
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-improved-exports — jeux de données, formats, partitionnement, manifest, overwrite, 72 h, rattrapage 13 mois / 7 ans, limites FOCUS
- https://learn.microsoft.com/en-us/azure/cost-management-billing/dataset-schema/schema-index — FOCUS 1.2-preview
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets — données en 8 à 24 h, budgets en coût actual sans amortissement
- https://docs.cloud.google.com/billing/docs/how-to/export-data-bigquery — types d'export, FOCUS en preview, règles de backfill
- https://www.finops.org/framework/capabilities/data-ingestion/ — définition, KPIs, cibles de fraîcheur
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/billed-cost/ — BilledCost et montant payable
- https://docs.databricks.com/aws/en/admin/system-tables/billing — `system.billing.usage`
