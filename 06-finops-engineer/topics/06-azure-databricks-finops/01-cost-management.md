# Cost Management — FinOps Certified Engineer
> Fiche détaillée du sujet « Cost Management » de la mind map de [06 — FinOps appliqué à Azure et Databricks](../06-azure-databricks-finops.md). Domaine officiel : **hors programme officiel** (fiche d'application) ; thèmes FCE transposés : **Cloud Journey for Organizations**, **Data**, **FOCUS**, **Data-Driven Decision Making**.

## L'essentiel en 5 lignes
- **Scopes** : RBAC (management group, subscription, resource group) et facturation (EA : enrollment, department, enrollment account ; MCA : billing account, billing profile, invoice section). Où l'on regarde un coût = où l'on configure budgets, exports et allocation.
- **Export *Cost and usage details (FOCUS)*** : combine actual et amortized, version **1.2-preview** (EA et MCA), CSV (None/Gzip) ou **Parquet (None/Snappy)**, partitionnement **toujours actif** (fichiers < 1 Go non compressés) décrit par `manifest.json` ; **pas** au scope management group, **pas** en MOSA (pay-as-you-go).
- **Budgets Azure** : jusqu'à **5 seuils** *Actual* ou *Forecasted*, évaluation toutes les **24 h**, sur le coût **actual** (sans amortissement) ; **action groups** aux scopes subscription et RG seulement ; un budget **ne stoppe rien**.
- **Anomalies** : modèle univarié (WaveNet) entraîné sur **60 jours**, lancé **36 h** après la fin de la journée UTC, **par subscription** ; alertes d'anomalie : scope subscription, **5 règles max**, un e-mail par détection.
- **Allocation** : *tag inheritance* (tags de subscription / RG, et billing profile / invoice section en MCA, écrits dans les **lignes d'usage**, pas sur les ressources) et *cost allocation rules* (EA et MCA, achats exclus, **aucun effet sur la facture**).

## Scopes EA MCA

### Les trois familles de scopes
| Famille | Scopes | Qui y accède |
|---|---|---|
| RBAC Azure | Management group, subscription, resource group | Rôles Azure : Owner, Contributor, Reader, **Cost Management Contributor / Reader** |
| EA (Enterprise Agreement) | Billing account (enrollment), department, enrollment account | Rôles EA : Enterprise Administrator, Department Administrator, Account Owner |
| MCA (Microsoft Customer Agreement) | Billing account, billing profile, invoice section (+ customer pour un partenaire MPA) | Rôles de facturation MCA : owner / contributor / reader sur chaque niveau |

- Le **billing profile** MCA porte la facture (une facture par billing profile) ; l'**invoice section** regroupe des coûts sur cette facture.
- Un nouvel abonnement peut attendre **jusqu'à 48 h** avant d'avoir toutes les fonctionnalités de Cost Management (budgets, exports).
- Données de coût disponibles en général sous **8 à 24 h** ; des frais tardifs du mois précédent peuvent arriver **jusqu'à 72 h** après la clôture.

### Transposition « Cloud Journey for Organizations »
Le thème FCE parle de **hiérarchie de comptes** et de **métadonnées d'allocation**, pas de noms Azure. La correspondance :

| Concept FCE neutre | Azure | Databricks |
|---|---|---|
| Compte de facturation / contrat | Billing account EA ou MCA | Compte Databricks (account console) |
| Hiérarchie de comptes | MG → subscriptions → RG | Compte → workspaces |
| Unité d'isolement des coûts | Subscription, RG | Workspace, compute, job |
| Métadonnées d'allocation | Tags Azure, tag inheritance | `custom_tags`, usage policies |

Exercice de la fiche parente : dessiner **où apparaît chaque coût Databricks**. Les **DBU** sortent sur un meter *Azure Databricks* rattaché au workspace ; les **VM, disques et IP** du compute classic sortent dans le **managed resource group** du workspace (le RG `databricks-rg-...` créé avec lui), avec les tags propagés (voir [03 — Gouvernance](03-gouvernance.md)). Un même job a donc deux lignes de coût dans deux RG différents.

Prérequis : [AZ-104 — Coûts](../../../04-az-104/topics/01-identites-gouvernance/04-couts.md) (budgets, Advisor) et [AZ-104 — Gouvernance](../../../04-az-104/topics/01-identites-gouvernance/03-gouvernance.md) (MG, tags) ; côté conception : [AZ-305 — Gouvernance](../../../05-az-305/topics/01-identite-gouvernance-monitoring/07-gouvernance.md).

### Cost analysis
- **Smart views** : *Resources*, *Resource groups*, *Services*, *Subscriptions*, *Reservations*, avec les **Insights** (dont la détection d'anomalie).
- **Vues personnalisables** : *Accumulated costs* (vue par défaut), *Daily costs*, *Cost by service*, *Invoice details*.
- **Group by** : tag, meter, resource, resource group, cost allocation… **Métrique** : *Actual cost* ou *Amortized cost*.
- *Actual* = ce qui est facturé (un achat de reservation apparaît en une fois). *Amortized* = l'achat réparti sur les jours couverts, et la part inutilisée visible comme telle. En FOCUS : **BilledCost** contre **EffectiveCost** (voir [FCE — FOCUS](../01-comprendre-couts-allocation/04-focus.md)).

## Export FOCUS Parquet

### Datasets d'export
| Dataset | Contenu | Remarque |
|---|---|---|
| Cost and usage details (**actual**) | Usage et achats, tels que facturés | — |
| Cost and usage details (**amortized**) | Achats (reservations, savings plans) amortis | — |
| Cost and usage details (**FOCUS**) | Actual **et** amortized dans le format FOCUS | Pas au scope MG, pas en MOSA |
| Cost and usage details (usage only) | Usage sans achats | Plus proposé pour les **nouveaux** exports (les anciens restent supportés) |
| Price sheet | Prix de l'organisation | Prix des reservations : mois en cours seulement (EA) |
| Reservation details / recommendations / transactions | Détails, recommandations, achats, échanges et remboursements | Recommendations : instantané courant seulement |

- Versions de schéma (index des datasets) : *cost and usage details* EA, MCA, MPA, CSP en **2026-10-01** (avec les colonnes `priceFactors` et `supplementalChargeDetails`, disponibles **seulement dans les exports** pour cette version) ; MOSA reste en **2019-11-01** ; FOCUS EA et MCA en **1.2-preview**.
- On peut choisir une version antérieure d'un dataset pour ne pas casser un pipeline existant.

### Fréquences, format, destination
| Réglage | Valeurs |
|---|---|
| Fréquence (cost and usage) | Ponctuelle ; **quotidienne** (month-to-date) ; mensuelle (mois précédent) ; mensuelle (mois de facturation précédent) |
| Destination | Compte de stockage, **blob** (défaut) ou fichiers |
| Format | **CSV** (None ou **Gzip**) ou **Parquet** (None ou **Snappy**) |
| Partitionnement | **Toujours actif**, non désactivable : chaque fichier < **1 Go** non compressé, même pour un petit export |
| Overwrite | Activé par défaut : un seul *RunID* par mois au lieu d'un par jour |
| Nombre | Jusqu'à **10 exports** par création groupée |

- Chemin : `container/dir/ExportName/[YYYYMMDD-YYYYMMDD]/[RunID]/` ; chaque run contient les `part_*` et un **`manifest.json`** (`byteCount`, `blobCount`, `dataRowCount`, `exportConfig`, `deliveryConfig`, `runInfo`, liste `blobs`).
- Règle d'ingestion : **lire le manifest**, ne jamais deviner ni coder en dur les noms de partitions.
- Une fois le run démarré, données disponibles en **4 h** environ ; le premier export peut prendre **jusqu'à 24 h**. Les runs suivent l'UTC.
- **Les 5 premiers jours du mois**, un export quotidien tourne **deux fois** : le run visible (mois courant) et un run invisible qui réécrit le **mois précédent**, pour capter les frais tardifs (jusqu'à 72 h après la clôture). Un export créé entre le 1er et le 5 ne génère pas le mois précédent.

### Historique
| Dataset | Portail (*Export selected dates*, mois par mois) | API REST |
|---|---|---|
| Cost and usage (actual, amortized, FOCUS) | **13 mois** | **7 ans** |
| Reservation transactions | 13 mois | 7 ans |
| Reservation details | 13 mois | 13 mois |
| Price sheet | 13 mois | EA 25 mois, MCA / MPA 13 mois |

### Scopes et limites
- FOCUS : EA (enrollment, department, account, subscription, RG), MCA (billing account, billing profile, invoice section, subscription, RG), MPA (customer, subscription, RG). **Pas de management group.**
- **Management group** : EA seulement (pas MCA), **usage seulement** (ni achats, ni amortized), CSV sans compression, une seule devise, **3 000 subscriptions** max par MG.
- **MOSA** (pay-as-you-go) : pas de dataset FOCUS.
- Droits sur la subscription : Owner (tout), Contributor (ses exports), Reader (planifier ce qu'il peut voir).

### Stockage derrière un pare-feu
- Activer *Allow trusted Azure services access* (activé automatiquement à la création si oublié).
- À la création, Cost Management crée une **managed identity system-assigned** et lui donne **Storage Blob Data Contributor** au scope du conteneur : il faut `Microsoft.Authorization/roleAssignments/write` (Owner ou rôle custom) pendant la création seulement.
- *Permitted scope for copy operations* doit valoir *From any storage account* ; API REST : version **2023-08-01** ou plus ; même tenant seulement.

```bash
# Squelette d'un export FOCUS quotidien par l'API REST (via az rest).
# Champs repris du manifest et de la doc Exports ; noms exacts et version d'API à vérifier.
az rest --method put \
  --url "https://management.azure.com/subscriptions/$SUB/providers/Microsoft.CostManagement/exports/focus-daily?api-version=2025-03-01" \
  --body '{
    "identity": {"type": "SystemAssigned"}, "location": "global",
    "properties": {
      "schedule": {"status": "Active", "recurrence": "Daily",
                   "recurrencePeriod": {"from": "2027-01-01T00:00:00Z", "to": "2027-12-31T00:00:00Z"}},
      "format": "Parquet", "compressionMode": "snappy",
      "partitionData": true, "dataOverwriteBehavior": "OverwritePreviousReport",
      "deliveryInfo": {"destination": {"resourceId": "'$STG_ID'", "container": "finops", "rootFolderPath": "focus"}},
      "definition": {"type": "FocusCost", "timeframe": "MonthToDate",
                     "dataSet": {"granularity": "Daily", "configuration": {"dataVersion": "1.2-preview"}}}
    }}'
```

### Lab A (fiche parente) pas à pas
1. Compte de stockage Standard LRS, *hierarchical namespace* activé, conteneur `finops`.
2. Cost Management → scope subscription (ou billing profile MCA) → **Exports** → **+ Create** → *Create your own export* → **+ Add export** : *Cost and usage details (FOCUS)*, version la plus récente, *Daily export of month-to-date costs*.
3. Destination `finops/focus`, **Parquet + Snappy**. **Review + create**, puis **Run now** et *Export selected dates* pour le mois précédent.
4. Attendu (jusqu'à 24 h) : `part_*.parquet` + `manifest.json` ; les lignes *Azure Databricks* (DBU) d'un côté, les VM du managed RG de l'autre. Comparer **BilledCost** et **EffectiveCost** sur une ligne couverte par une reservation ou un DBCU.

## Budgets et anomalies

### Budgets Azure
| Élément | Valeur |
|---|---|
| Scopes | MG, subscription, RG ; EA billing account, department, enrollment account ; MCA billing account (évalué en **USD**), billing profile, invoice section, customer (devise de facturation) |
| Période | Mensuelle, trimestrielle, annuelle (ou *billing month / quarter / year* pour PAYG, MSDN, Visual Studio) ; le trimestre et l'année sont répartis également sur les mois |
| Seuils | Au moins **1**, jusqu'à **5 seuils** et **5 e-mails** ; type **Actual** ou **Forecasted** ; plage **0,01 % à 1 000 %** |
| Évaluation | Toutes les **24 h** ; e-mail en général **dans l'heure** qui suit |
| Coût évalué | **Actual**, sans amortissement ; inclut les achats (filtrer *Publisher Type = Azure* et *Charge Type = Usage* pour n'avoir que la consommation) |
| Action groups | **Subscription et RG seulement** (Logic App, Function, runbook, webhook, push mobile) |
| Droits | Owner ; Contributor et **Cost Management Contributor** (leurs budgets) ; Reader et Cost Management Reader (lecture) |
| Devise | Une seule devise dans le scope (pas d'évaluation multidevise) |

- Un budget **notifie** ; c'est l'**action group** (runbook qui désalloue des VM, Logic App qui ouvre un ticket) qui agit. Concept neutre : *alerting* contre *automated response*.
- Un budget expiré est supprimé automatiquement ; un budget créé en PowerShell **n'envoie pas de notifications** (doc), préférer l'API REST, Bicep ou le portail.
- Détails d'administration (création portail, scénario de désallocation) : [AZ-104 — Coûts](../../../04-az-104/topics/01-identites-gouvernance/04-couts.md).

```bicep
// Budget mensuel de subscription en IaC (FinOps as code). Version d'API à adapter.
targetScope = 'subscription'
param actionGroupId string
resource budget 'Microsoft.Consumption/budgets@2023-05-01' = {
  name: 'bud-data-platform'
  properties: {
    category: 'Cost'
    amount: 12000
    timeGrain: 'Monthly'
    timePeriod: { startDate: '2027-01-01' }
    notifications: {
      actual80: {
        enabled: true, operator: 'GreaterThanOrEqualTo', threshold: 80
        thresholdType: 'Actual', contactEmails: [ 'finops@contoso.com' ], contactGroups: [ actionGroupId ]
      }
      forecast100: {
        enabled: true, operator: 'GreaterThanOrEqualTo', threshold: 100
        thresholdType: 'Forecasted', contactEmails: [ 'finops@contoso.com' ]
      }
    }
  }
}
```

Exemple chiffré : budget mensuel de 12 000 €, seuils *Actual* 80 % et *Forecasted* 100 %. Le 12 du mois, l'actual cumulé vaut 5 200 € et la prévision de fin de mois 13 100 € : seule l'alerte *Forecasted* part (13 100 ≥ 12 000), l'alerte *Actual* partira quand le cumul atteindra 9 600 €.

### Détection d'anomalies
| Élément | Valeur |
|---|---|
| Où | Cost analysis, **smart views**, au scope **subscription** (Insights) |
| Modèle | Série temporelle **univariée**, non supervisée, par reconstruction ; prévision par **WaveNet** (différent de la prévision Cost Management) |
| Historique | **60 jours** d'usage pour l'entraînement ; compare le total du jour à la plage attendue |
| Calendrier | Évaluation quotidienne, **36 h** après la fin de la journée (UTC) |
| Activation | Ouvrir une smart view sur la subscription ; statut visible **sous 24 h** |

### Alertes d'anomalie
- Cost Management → **Cost alerts** → **+ Add** → type **Anomaly** ; scope **subscription uniquement** ; **5 règles max** par subscription (au-delà : ajouter un destinataire à une règle existante).
- Rôle : **Cost Management Contributor** ou plus (ou `Microsoft.CostManagement/scheduledActions/write`).
- E-mail **une seule fois**, au moment de la détection : résumé, principaux RG en hausse par rapport aux 60 jours précédents, lien vers le portail.
- L'e-mail part selon les **droits actuels du créateur** : utiliser un **principal de service** et l'API **Scheduled Actions** (kind **`InsightAlert`**, vue `ms:DailyAnomalyByResourceGroup`) si les droits élevés ne sont pas permanents.
- Pas d'alertes d'anomalie en Azure Government ni dans les clouds souverains.
- Automatiser la réponse : boîte surveillée par **Logic Apps** ou **Power Automate** (Teams, ticket ITSM, requête Cost Management), ingestion dans **Microsoft Sentinel**, ou analyse par un modèle de langage.

Concept FCE : l'anomalie est un **écart à l'attendu**, détecté avec un **délai de données** (ici 36 h). Les paramètres 60 j / 36 h / 5 règles sont propres à Azure ; un examen neutre demande seuils, prévision, latence et circuit de réponse (voir [FCE — Anomalies](../01-comprendre-couts-allocation/07-anomalies.md) et [FOCP — Anomaly Management](../../../03-finops-practitioner/topics/03-understand-usage-cost/06-anomaly-management.md)).

### Investiguer à la main (méthode doc)
1. *Accumulated costs* → *Daily costs*, plage *Last year*, granularité mensuelle : repérer le RG qui monte.
2. Plage resserrée, granularité **quotidienne** : un changement en cours de journée met **2 jours** à apparaître en entier.
3. Filtrer le RG, *Group by Resource*, puis *Group by Meter* : un meter qui remplace un autre (ex. VpnGw1 → VpnGw3) révèle un changement de SKU.
4. Trouver le responsable : Activity log, droits sur le scope parent, tags `owner`.

## Allocation et tag inheritance

### Tag inheritance (Cost Management)
- Disponible en **EA, MCA et MPA** (Azure plan) ; réglée au scope EA billing account, MCA billing profile ou subscription.
- Applique les tags de **subscription et RG** (et, en MCA, de **billing profile et invoice section**) aux **lignes d'usage** des ressources enfants. **Aucune ressource n'est retaguée.**
- Effet sur le **mois en cours** (activé le 20 octobre → lignes réécrites depuis le 1er octobre avec les tags du 20) ; mise à jour sous **8 à 24 h**.
- Conflit : par défaut le **tag de la ressource** gagne ; option *Use the subscription or resource group tag* (EA) / *Use the inherited tag* (MCA) pour inverser ; si subscription et RG ont la même clé, c'est la subscription qui l'emporte.
- Les achats et les ressources qui n'émettent pas d'usage ne reçoivent pas les tags. Budgets filtrables sur les tags hérités **24 h** après l'activation.
- Droits : Cost Management Contributor (subscription), Enterprise Administrator (EA), Billing profile contributor (MCA).

### Cost allocation rules
| Élément | Valeur |
|---|---|
| Contrats | **EA**, **MCA-E** et MCA online |
| Droits | **Enterprise Administrator** (EA) ou **billing account owner** (MCA) |
| Sources / cibles | Subscriptions, RG ou tags |
| Répartition | *Distribute evenly*, *Total cost*, *Compute cost* (`Microsoft.Compute`), *Storage cost* (`Microsoft.Storage`), *Network cost* (`Microsoft.Network`), *Custom* (% entiers, total 100 %) |
| Délai | Jusqu'à **24 h** (création), **2 h** (modification) ; règles traitées dans l'ordre de création |
| Exclus | **Achats** (reservations, savings plans) |
| Visible dans | Cost analysis (*Group by Cost allocation*), budgets, prévisions, exports et Cost Details API (colonne **`costAllocationRuleName`**) ; **pas** dans l'app Power BI ni la Usage Details API |
| Facture | **Aucun effet** : filtrer `costAllocationRuleName` pour rapprocher la facture |

- Les pourcentages pré-remplis sont figés à la création ; ils ne changent que si l'on modifie la règle.
- Ordre : si CA-1 déplace tout le coût de la subscription A vers B, une règle CA-2 de A vers C ne déplace plus rien.
- En EA avec des règles actives, le prix unitaire de l'achat de RI apparaît à 0 dans les usage details (passer par la price sheet).

### Exemple chiffré : plateforme Databricks partagée
Une subscription `sub-data-shared` coûte 30 000 € par mois (VM du managed RG, stockage, réseau). Trois équipes consomment. Règle *Compute cost* vers les subscriptions des équipes dont le compute vaut 50 000 €, 30 000 € et 20 000 € : parts de 50 %, 30 %, 20 %, soit 15 000 €, 9 000 €, 6 000 € réaffectés. Côté FinOps : c'est du **showback / chargeback** fait dans l'outil, sans toucher la facture (voir [FCE — Allocation](../01-comprendre-couts-allocation/05-allocation.md)).

## Advisor, catégorie Cost
Recommandations de rightsizing de VM et VMSS (le levier d'usage côté Azure ; les leviers Databricks sont dans [07 — Leviers](07-leviers.md)).

| Recommandation | Règle (doc Advisor) |
|---|---|
| **Shutdown** | P95 du CPU max (somme des cœurs) < **3 %**, P100 du CPU moyen sur les **3 derniers jours** ≤ **2 %**, réseau sortant < **2 %** sur 7 jours ; la mémoire n'est pas considérée |
| **Resize** | CPU, mémoire et réseau sortant. Cible *user-facing* : P95 CPU et réseau ≤ **40 %**, P99 mémoire ≤ **60 %** ; *non user-facing* : **80 %** / **80 %** |
| **Burstable** | Vers une **B-series** de même nombre de cœurs si le CPU moyen est sous la ligne de base et le P95 sous 2 fois la ligne de base |

- Métriques échantillonnées toutes les 30 s, agrégées à 1 min puis 30 min. **Lookback** par défaut 7 jours, configurable à **7, 14, 21, 30, 60 ou 90 jours** (prise en compte sous **48 h**). Le filtre de CPU moyen par subscription **filtre** les recommandations sans changer leur calcul (sous 24 h).
- Peut proposer une taille plus petite de la même famille, une génération plus récente (D3v2 → D2v3) ou une **autre famille** (D3v2 → E3v2).
- Limites : économies au **prix public**, sans les remises ni les **reservations / savings plans** existants. Un resize de série peut faire **perdre** une reservation et **augmenter** le coût.
- Les VM du managed RG Databricks se dimensionnent par la configuration du cluster (type de nœud, autoscaling), pas en redimensionnant la VM dans Azure.

## Tableaux de comparaison / de décision
| Besoin | Outil Azure |
|---|---|
| Données brutes multi-cloud pour un lakehouse FinOps | Export **FOCUS** Parquet quotidien |
| Plus de 13 mois d'historique | API Exports (jusqu'à 7 ans) |
| Vue de 40 subscriptions en EA, au format FOCUS | Export FOCUS au scope **enrollment** (ou un par subscription) |
| Alerter avant le dépassement | Budget avec seuil **Forecasted** |
| Agir au dépassement | Budget + **action group** (sub ou RG) |
| Repérer un pic inattendu | Smart view + **alerte d'anomalie** (subscription) |
| Faire porter des tags de RG aux lignes de coût | **Tag inheritance** |
| Répartir une plateforme partagée | **Cost allocation rules** |
| Taguer réellement les ressources | **Azure Policy** `modify` (voir [03 — Gouvernance](03-gouvernance.md)) |

| Terme Azure | Équivalent FOCUS / FCE |
|---|---|
| Actual cost | **BilledCost** |
| Amortized cost | **EffectiveCost** |
| Prix public / prix négocié | **ListCost** / **ContractedCost** |
| Colonnes `x_...` d'un export | **Extensions** du fournisseur, hors spécification |
| Tag inheritance, cost allocation rules | Allocation par métadonnées, répartition des coûts partagés |

## Pièges d'examen
- Créer un export FOCUS au scope **management group** : non supporté ; utiliser l'enrollment ou une subscription.
- Proposer FOCUS sur un abonnement **pay-as-you-go (MOSA)** : impossible ; FinOps hubs 0.2+ en dépend aussi.
- Deviner les noms des fichiers d'export : toujours passer par `manifest.json`.
- Croire qu'un budget coupe des ressources : il notifie, l'**action group** agit, et seulement aux scopes subscription / RG.
- Penser qu'un budget compare l'**amortized** : il évalue l'**actual**.
- Créer une alerte d'anomalie au scope RG ou MG : **subscription uniquement**, 5 règles max.
- Confondre *tag inheritance* (lignes de coût, mois en cours) et Policy `modify` (tague la ressource).
- Attendre d'une cost allocation rule qu'elle change la **facture** ou qu'elle répartisse les **achats**.
- Suivre un resize Advisor de série sans regarder les reservations existantes.
- Au FCE : répondre « smart view » ou « action group » au lieu de *anomaly detection* et *automated response* ; retenir 60 j / 36 h comme des vérités générales.

## Questions flash
1. Quels formats et compressions pour un export *cost and usage* ?
<details><summary>Réponse</summary>

CSV (None ou Gzip) ou Parquet (None ou Snappy).
</details>

2. Peut-on désactiver le partitionnement d'un export ?
<details><summary>Réponse</summary>

Non. Il est toujours actif (fichiers < 1 Go non compressés) ; on lit `manifest.json` pour trouver les partitions.
</details>

3. Combien d'historique depuis le portail, et par l'API, pour un export FOCUS ?
<details><summary>Réponse</summary>

13 mois depuis le portail (*Export selected dates*, mois par mois) ; jusqu'à 7 ans par l'API.
</details>

4. Pourquoi un export quotidien tourne-t-il deux fois en début de mois ?
<details><summary>Réponse</summary>

Les 5 premiers jours, un second run réécrit le mois précédent, car des frais tardifs arrivent jusqu'à 72 h après la clôture.
</details>

5. À quels scopes un budget peut-il déclencher un action group ?
<details><summary>Réponse</summary>

Subscription et resource group seulement.
</details>

6. Combien de jours d'historique et quel délai pour la détection d'anomalies ?
<details><summary>Réponse</summary>

60 jours d'entraînement ; exécution 36 h après la fin de la journée UTC, par subscription.
</details>

7. Quel rôle minimum pour créer une alerte d'anomalie, et combien de règles par subscription ?
<details><summary>Réponse</summary>

Cost Management Contributor (ou la permission `scheduledActions/write`) ; 5 règles max.
</details>

8. La tag inheritance tague-t-elle les ressources ?
<details><summary>Réponse</summary>

Non : seulement les lignes d'usage du mois en cours, sous 8 à 24 h.
</details>

9. Une cost allocation rule réaffecte-t-elle le coût d'une reservation ?
<details><summary>Réponse</summary>

Non : les achats (reservations, savings plans) sont exclus, et la facture n'est jamais modifiée.
</details>

10. Sur quels prix Advisor calcule-t-il ses économies de rightsizing ?
<details><summary>Réponse</summary>

Prix publics (retail), sans remises ni reservations / savings plans existants.
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-improved-exports — datasets, fréquences, formats, partitionnement, manifest, historique 13 mois / 7 ans, MG, MOSA, pare-feu
- https://learn.microsoft.com/en-us/azure/cost-management-billing/dataset-schema/schema-index — versions 2026-10-01, FOCUS 1.2-preview, `priceFactors`, `supplementalChargeDetails`
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets — scopes, seuils, 24 h, actual, action groups, exemples CLI / PowerShell
- https://learn.microsoft.com/en-us/azure/cost-management-billing/understand/analyze-unexpected-charges — WaveNet, 60 jours, 36 h, alertes, 5 règles, InsightAlert, automatisation
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/enable-tag-inheritance — contrats, lignes d'usage, mois en cours, 8 à 24 h, priorité des tags
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/allocate-costs — contrats, rôles, répartitions, 24 h, achats exclus, `costAllocationRuleName`, facture
- https://learn.microsoft.com/en-us/azure/advisor/advisor-cost-recommendations — règles shutdown / resize / burstable, lookback, limites
