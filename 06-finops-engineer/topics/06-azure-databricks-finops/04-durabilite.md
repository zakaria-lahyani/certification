# Durabilité — FinOps Certified Engineer
> Fiche détaillée du sujet « Durabilite » de la mind map de [06 — FinOps appliqué à Azure et Databricks](../06-azure-databricks-finops.md). Domaine officiel : **hors programme officiel** (fiche d'application) ; thème FCE transposé : **Sustainability**.

## L'essentiel en 5 lignes
- **Carbon optimization** (portail Azure, **gratuit**) : émissions par subscription, resource group, ressource, type de ressource et région, vue **billing account** ; export **CSV** et **REST API** ; recommandations (SKU plus efficace, arrêt des ressources inactives) avec gain carbone **et** impact coût.
- Données **mensuelles** : le mois M est disponible au plus tard le **19 de M+1** ; rétention de **12 mois** (exporter régulièrement pour garder l'historique) ; l'UI montre les **2 derniers mois** en tableau.
- Accès : **Owner, Contributor, Reader** ou **Carbon optimization Reader** sur chaque subscription (au billing account : Carbon optimization Reader en **MCA** seulement).
- **Emissions Impact Dashboard** (Power BI, licence Pro) : **retiré le 31 mars 2027**, donc avant l'examen de novembre 2027 ; exporter son historique avant cette date.
- Méthodologie Microsoft (GHG Protocol) : scopes **1, 2 et 3** de Microsoft, qui sont le **scope 3** du client ; émissions réparties selon l'**usage relatif** par région de datacenter ; unité **MTCO2E** ; l'usage retenu peut différer de l'usage facturé.

## Carbon optimization

### Ce que fait l'outil
| Fonction | Détail |
|---|---|
| Émissions détaillées | Niveau **resource group** et **ressource**, **12 derniers mois**, tous services Azure |
| Vue billing account | Toutes les subscriptions d'un billing account éligible, à la granularité **subscription** (pour aller au RG ou à la ressource : vue *Subscriptions*) |
| Dimensions | Subscription, resource group, ressource, type de ressource, **location** |
| Recommandations | Générées par IA à partir de l'utilisation : **SKU plus efficace**, **arrêt** des ressources inactives ou sous-utilisées ; gain carbone et impact coût affichés **avant** d'agir |
| Équivalents | Smartphones rechargés, sacs de déchets recyclés… (calculateur EPA) |
| Couverture | Tous les types de ressources Azure, à partir de la facturation et de l'usage |
| Prix | **Gratuit** pour tous les clients Azure |

- Accès : rechercher **carbon optimization** dans le portail.
- Les recommandations recoupent celles d'Advisor (shutdown, resize) : un même geste baisse le coût **et** les émissions (voir [01 — Cost Management](01-cost-management.md), section Advisor).

### Rôles
| Niveau | Rôles acceptés |
|---|---|
| Subscription | Owner, Contributor, Reader, **Carbon optimization Reader** |
| Billing account | Carbon optimization Reader (**MCA uniquement**) ; autres rôles de facturation selon la page *permissions* |

Principe du moindre privilège : donner **Carbon optimization Reader** à l'équipe durabilité plutôt que Reader (qui ouvre la lecture de toutes les ressources).

## Donnees mensuelles J19

### Calendrier et rétention
| Élément | Valeur |
|---|---|
| Granularité | **Mensuelle** (pas de données quotidiennes) |
| Disponibilité | Mois précédent disponible **au plus tard le 19** du mois courant (février → 19 mars) |
| Rétention | **12 mois** dans l'outil et l'API |
| Affichage | L'UI montre les **2 derniers mois** dans la vue tableau ; l'API donne jusqu'à 12 mois |
| Historique long | **Exporter** régulièrement (CSV ou API) vers son propre stockage |

Conséquence pratique : l'émission carbone ne sert **pas** à la détection d'anomalie en quasi temps réel (contrairement au coût, disponible sous 8 à 24 h). Pour piloter au jour le jour, on suit des **proxys** (heures de VM, DBU, taux d'inactivité) et on rapproche le carbone chaque mois.

### API Carbon Service
- Point d'entrée : `POST /providers/Microsoft.Carbon/carbonEmissionReports?api-version=2026-05-01-preview` (scope subscriptions) ou `/providers/Microsoft.Billing/billingAccounts/{id}/providers/Microsoft.Carbon/carbonEmissionReports` (billing account).
- Authentification : **principal de service** Entra ID avec un rôle d'accès carbone sur le scope.

| `reportType` | Usage | Contrainte de dates |
|---|---|---|
| `OverallSummaryReport` | Total et comparaison sur la période | Plage libre |
| `MonthlySummaryReport` | Émissions par mois | Plage libre |
| `TopItemsSummaryReport` | **N ≤ 10** plus gros émetteurs | **Un seul mois** (start = end) |
| `TopItemsMonthlySummaryReport` | Top N par mois | Plage |
| `ItemDetailsReport` | Liste détaillée par `categoryType` : `Resource`, `ResourceGroup`, `ResourceType`, `Location`, `Subscription` | **Un seul mois** ; `pageSize` ≤ **5 000** |

- `carbonScopeList` : `Scope1`, `Scope2`, `Scope3` (au moins un) ; `subscriptionList` : IDs en **minuscules**, **100** subscriptions max par requête au scope subscription (pas de limite au scope billing account).

```bash
# Émissions par resource group (dont le managed RG Databricks) pour un mois donné
az rest --method post \
  --url "https://management.azure.com/providers/Microsoft.Carbon/carbonEmissionReports?api-version=2026-05-01-preview" \
  --body '{
    "reportType": "ItemDetailsReport",
    "subscriptionList": ["'$SUB'"],
    "carbonScopeList": ["Scope1", "Scope2", "Scope3"],
    "dateRange": {"start": "2026-11-01", "end": "2026-11-01"},
    "categoryType": "ResourceGroup",
    "orderBy": "LatestMonthEmissions", "sortDirection": "Desc", "pageSize": 100
  }'
```
(`orderBy`, `sortDirection` et `pageSize` sont obligatoires pour `ItemDetailsReport`.)

### Exercice de la fiche parente : un RG Databricks sur 2 mois
1. Lancer deux `ItemDetailsReport` (mois M-2 et M-1), `categoryType` = `ResourceGroup`.
2. Retenir le **managed RG** du workspace (VM du compute classic) et le RG du workspace.
3. Mettre en regard le coût des mêmes RG (export FOCUS) : **kgCO2e par euro** et, mieux, **kgCO2e par run réussi** (avec la requête de coût par run de [05 — Tables système](05-tables-systeme.md)).
4. Limite : le compute **serverless** tourne dans le plan de calcul géré par Databricks, pas dans ta subscription ; sa part d'émissions n'apparaît pas sur tes VM. Comment elle est attribuée dans Carbon optimization : **(à vérifier)**.

## EID retire mars 2027

### Les offres Microsoft
| Offre | Usage | Utilisateurs | Accès |
|---|---|---|---|
| **Microsoft Sustainability Manager** | Gestion large (carbone, eau, déchets) sur **toute la chaîne d'approvisionnement** | Équipes ESG | **Payant** |
| **Emissions Impact Dashboard** (EID) | Suivi et reporting des émissions Azure à l'échelle de l'organisation | Équipe IT durabilité centrale | **Power BI Pro** requis ; **retiré le 31 mars 2027** |
| **Carbon optimization** | Suivi granulaire et **optimisation** | IT pros, développeurs | Portail Azure, gratuit |

- Après le 31 mars 2027, Carbon optimization est l'outil recommandé. Avant cette date : **exporter l'historique EID**, puis exporter Carbon optimization chaque mois au-delà des 12 mois de rétention.
- Pour l'examen FCE de novembre 2027, l'EID n'existe plus : ne pas le citer comme outil courant.

### Méthodologie de calcul (commune EID et Carbon optimization)
| Scope (vu de Microsoft) | Contenu |
|---|---|
| **Scope 1** | Combustion (diesel des groupes de secours), émissions fugitives des réfrigérants ; faibles, **combinées** au scope 2 dans le reporting |
| **Scope 2** | Électricité des datacenters détenus et loués ; tient compte de l'efficacité du datacenter et des serveurs, des **facteurs d'émission du réseau**, des **achats d'énergie renouvelable** (PPA) |
| **Scope 3** | Cycle de vie du matériel (serveurs, réseau) : extraction des matières, assemblage de composants, fin de vie ; catégories GHG **1, 2, 4, 5, 9 et 12** ; durée de vie des équipements **6 ans** par défaut |

- Répartition client : un **facteur d'usage** par région de datacenter (calcul, stockage, transfert de données relatifs aux autres clients) ; même méthode pour les trois scopes.
- Les scopes 1, 2 et 3 de Microsoft deviennent le **scope 3** du client (achats de services cloud).
- Exclus : régions Azure Government, Chine, Allemagne souveraine. Les bâtiments (infrastructure critique) ne sont pas encore inclus.
- L'usage retenu pour le carbone **peut ne pas correspondre** à l'usage facturé : ne pas rapprocher ligne à ligne coût et carbone.
- Notions location-based / market-based, scopes GHG, embodied carbon : [FOCP — Sustainability](../../../03-finops-practitioner/topics/05-optimize-usage-cost/05-sustainability.md).

## Leviers carbone sur Azure et Databricks
| Levier | Effet carbone | Effet coût | Où |
|---|---|---|---|
| Supprimer l'inactif (auto-termination, auto stop de warehouse) | Moins d'heures de VM | Moins de DBU et de VM | [07 — Leviers](07-leviers.md) |
| Rightsizing, SKU plus récent ou plus efficace | Moins d'énergie par unité de travail | En général plus bas | Advisor, Carbon optimization |
| Serverless pour l'intermittent | Mutualisation, arrêt rapide | Pas d'inactif payé | [06 — Modèle de coût](06-modele-de-cout.md) |
| Streaming 24/7 → `AvailableNow` planifié | Compute allumé quelques heures au lieu de 24 | Idem | [07 — Leviers](07-leviers.md) |
| Choix de **région** (grille moins carbonée) | Facteur d'émission plus bas | Prix et egress variables, latence, résidence | Décision d'architecture |
| Décalage **dans le temps** (batch la nuit) | Selon l'intensité carbone horaire du réseau (non exposée par Carbon optimization, données mensuelles) | Neutre, ou spot moins cher | Planification des jobs |
| Rétention et tiering du stockage | Moins de disques actifs (scope 3) | Moins de stockage | VACUUM, cycle de vie |
| GPU seulement si nécessaire | Matériel lourd en scope 3 | GPU très chers | Compute policy (allowlist) |

Arbitrages : un engagement 3 ans (reservation) peut **figer** une série moins efficace ; un changement de région vers une grille plus propre peut créer de l'**egress** et de la latence. Le FinOps de la durabilité cherche le geste qui baisse **les deux** (gaspillage) avant les arbitrages (voir [FCE — Sustainability](../02-optimisation-usage/10-sustainability.md)).

### Exemple chiffré (illustration)
Un cluster all-purpose de 4 nœuds reste allumé 24 h/24 alors que les analystes l'utilisent 8 h par jour ouvré. Heures de VM par mois : 4 × 24 × 30 = 2 880. Avec une auto-termination à 30 min et 22 jours de 8,5 h : 4 × 8,5 × 22 = 748 heures, soit **−74 %** d'heures de VM. À méthode d'allocation constante, la part scope 2 attribuée à ces VM baisse dans le même ordre de grandeur ; le DBU all-purpose baisse aussi de 74 %. Les chiffres de carbone exacts se lisent dans Carbon optimization le 19 du mois suivant.

### KPIs durabilité
| KPI | Formule | Remarque |
|---|---|---|
| Émissions totales | Σ MTCO2E du mois (scopes 1 + 2 + 3) | Tendance mensuelle |
| **Intensité carbone unitaire** | kgCO2e / unité métier (run réussi, To traité, client) | Le pendant carbone des unit economics |
| Intensité carbone du coût | kgCO2e / € | Utile pour prioriser, pas pour comparer des régions |
| Part d'heures inactives | Heures allumées sans activité / heures allumées | Proxy quotidien, disponible avant le carbone |
| Taux d'adoption des recommandations | Recommandations appliquées / proposées | Suivi de l'Operate |

## Intégrer le carbone au modèle FinOps

### Cadence mensuelle (processus)
| Jour | Action | Responsable |
|---|---|---|
| J1 à J5 | Coût du mois clos disponible (export FOCUS, tables système) | FinOps |
| J19 | Carbone du mois M-1 disponible : lancer les rapports API, archiver | FinOps / data engineering |
| J20 à J25 | Jointure coût × carbone par RG, calcul des KPIs d'intensité | Data engineering |
| Revue mensuelle | Top émetteurs, recommandations non appliquées, arbitrages | FinOps + équipes produit + durabilité |

### Jointure dans le lakehouse (squelette)
On charge chaque mois la réponse `ItemDetailsReport` (catégorie `ResourceGroup`) dans une table Delta, puis on la joint au coût FOCUS agrégé par mois et par RG. Les noms de colonnes de la réponse API sont à adapter au JSON reçu (à vérifier sur un appel réel).

```sql
-- carbon_rg : une ligne par (mois, subscription, resource_group) issue de l'API Carbon
-- focus_cost : export FOCUS chargé en Delta
WITH cost_rg AS (
  SELECT date_trunc('MONTH', ChargePeriodStart) AS month,
         lower(SubAccountId)                    AS subscription_id,
         lower(x_ResourceGroupName)             AS resource_group,
         SUM(EffectiveCost)                     AS effective_cost
  FROM finops.focus_cost
  GROUP BY ALL
)
SELECT c.month, c.resource_group, c.effective_cost,
       k.emissions_kgco2e,
       k.emissions_kgco2e / NULLIF(c.effective_cost, 0) AS kgco2e_per_currency_unit
FROM cost_rg c
JOIN finops.carbon_rg k
  ON k.month = c.month AND k.subscription_id = c.subscription_id AND k.resource_group = c.resource_group
ORDER BY k.emissions_kgco2e DESC;
```

- `SubAccountId` contient l'ID ARM complet de la subscription selon le format d'export : normaliser avant la jointure (à vérifier sur ses propres données).
- La jointure se fait au **mois** et au **RG**, pas à la ligne : la doc prévient que l'usage carbone peut différer de l'usage facturé.
- Le DBU Databricks étant facturé sur la ressource workspace (RG du workspace) et les VM dans le **managed RG**, additionner les deux RG pour un workspace classic.

## Tableaux de comparaison / de décision
| Besoin | Outil |
|---|---|
| Émissions par RG et ressource sur 12 mois | **Carbon optimization** (portail) |
| Historique au-delà de 12 mois | Export mensuel CSV ou API vers un stockage |
| Reporting ESG multi-sources (eau, déchets, fournisseurs) | Microsoft Sustainability Manager |
| Top 10 des ressources émettrices d'un mois | API `TopItemsSummaryReport` |
| Intégrer le carbone au lakehouse FinOps | API `ItemDetailsReport` + jointure avec le coût FOCUS par RG |
| Rapport Power BI EID existant | Migrer avant le **31 mars 2027** |

| Donnée | Coût (Cost Management) | Carbone (Carbon optimization) |
|---|---|---|
| Granularité temporelle | Quotidienne (horaire en détail d'usage) | **Mensuelle** |
| Délai | 8 à 24 h | Jusqu'au **19 de M+1** |
| Rétention outil | Exports 13 mois (portail), 7 ans (API) | **12 mois** |
| Plus petit grain | Ligne d'usage, meter | Ressource |

## Pièges d'examen
- Croire que le carbone est disponible au quotidien : il est **mensuel**, avec un délai jusqu'au 19.
- Oublier la rétention de **12 mois** : sans export, l'historique est perdu.
- Citer l'**Emissions Impact Dashboard** comme outil courant en novembre 2027 : il est retiré.
- Donner le rôle Reader « pour voir le carbone » alors que **Carbon optimization Reader** suffit.
- Comparer ligne à ligne usage facturé et usage carbone : la doc prévient qu'ils peuvent différer.
- Penser que les émissions du cloud sont le scope 1 ou 2 du client : pour le client, c'est du **scope 3**.
- Choisir une région « verte » sans regarder egress, latence et résidence des données.
- Croire que le serverless Databricks apparaît sur les VM de sa subscription.
- Au FCE : répondre « Carbon optimization » au lieu de *cloud provider carbon footprint tools*, et oublier que **réduire le gaspillage** baisse coût et carbone en même temps.

## Questions flash
1. Quand les émissions de février sont-elles disponibles dans Carbon optimization ?
<details><summary>Réponse</summary>

Au plus tard le 19 mars (données mensuelles, mois précédent disponible le 19).
</details>

2. Quelle rétention pour les données de Carbon optimization ?
<details><summary>Réponse</summary>

12 mois ; exporter régulièrement pour garder un historique plus long.
</details>

3. Quels rôles donnent accès aux émissions d'une subscription ?
<details><summary>Réponse</summary>

Owner, Contributor, Reader ou Carbon optimization Reader.
</details>

4. Quand l'Emissions Impact Dashboard est-il retiré ?
<details><summary>Réponse</summary>

Le 31 mars 2027.
</details>

5. Quels types de recommandations propose Carbon optimization ?
<details><summary>Réponse</summary>

Passer à un SKU plus efficace et arrêter les ressources inactives ou sous-utilisées, avec gain carbone et impact coût.
</details>

6. Quel `reportType` donne le détail par resource group pour un mois ?
<details><summary>Réponse</summary>

`ItemDetailsReport` avec `categoryType` = `ResourceGroup` (un seul mois, start = end).
</details>

7. Pour le client, de quel scope relèvent les émissions du cloud ?
<details><summary>Réponse</summary>

Du scope 3 (les scopes 1, 2 et 3 de Microsoft deviennent le scope 3 du client).
</details>

8. Combien coûte Carbon optimization ?
<details><summary>Réponse</summary>

Rien : gratuit pour tous les clients Azure.
</details>

9. Quelle durée de vie du matériel retient la méthodologie pour le scope 3 ?
<details><summary>Réponse</summary>

6 ans par défaut.
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/carbon-optimization/overview — fonctions, rôles, J19, 12 mois, EID retiré le 31/03/2027, gratuité, comparatif des offres
- https://learn.microsoft.com/en-us/azure/carbon-optimization/api-export-data — API Carbon Service, types de rapports, `carbonScopeList`, limites
- https://learn.microsoft.com/en-us/power-bi/connect-data/azure-emissions-calculation-methodology — scopes 1/2/3, catégories, 6 ans, allocation par usage, MTCO2E, régions exclues
- https://learn.microsoft.com/en-us/azure/databricks/lakehouse-architecture/cost-optimization/best-practices — leviers d'inactivité, `AvailableNow`, GPU
