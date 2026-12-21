# Outils — FinOps Certified Engineer
> Fiche détaillée du sujet « Outils » de la mind map de [06 — FinOps appliqué à Azure et Databricks](../06-azure-databricks-finops.md). Domaine officiel : **hors programme officiel** (fiche d'application) ; thèmes FCE transposés : **Data**, **Data-Driven Decision Making**, **Automation** (capability *Automation, Tools & Services*).

## L'essentiel en 5 lignes
- **FinOps toolkit** Microsoft (open source, **versions mensuelles**) : **FinOps hubs**, **Power BI reports** (5 rapports, 3 jeux : *demo*, *kql*, *storage*), **workbooks** (optimization, governance), **Azure Optimization Engine**, module **PowerShell**, modules **Bicep**, **open data** (pricing units, regions, resource types, services → catégories de service FOCUS, exports d'exemple).
- **FinOps hubs** : exports Cost Management → **Data Lake Storage Gen2** → **Data Factory** → **Azure Data Explorer** ou **Microsoft Fabric Real-Time Intelligence** (optionnels) ; à partir de **120 $/mois** (ADX une instance ; 300 $ avec Fabric F2) **+ 10 $ par million de dollars** suivi ; versions **0.2+** exigent des exports **FOCUS** (donc pas de MOSA) ; serveur **MCP** pour les agents IA.
- **Usage dashboards** Databricks : account console → **Usage** → **Setup dashboard**, version **2.0 (Preview)** (prévisions, détail par objet), compte entier ou un workspace, importé dans un workspace UC ; il faut `SELECT` sur `system.billing.usage` et `list_prices` (et d'autres tables pour la v2.0).
- **SQL alerts** (nouvelle version) : chaque alerte **possède sa requête**, états `OK`, `TRIGGERED`, `ERROR` ; notification (e-mail, webhook) ou **tâche de job** ; utiles sur les requêtes de coût des tables système.
- **Azure pricing calculator** : estimation **avant déploiement** (shift-left) ; pour Databricks classic, compter **les DBU et les VM** ; le calculateur propose aussi une estimation du coût d'un FinOps hub.

## FinOps hubs

### Ce que c'est et pourquoi
- Plateforme d'analyse de coûts « au-delà de Cost Management » : multi-tenant, années de données, requêtes rapides, intégration d'autres coûts (dont Databricks).
- Principes : *Be the standard* (incarner le FinOps Framework), *Built for scale*, *Open and extensible* ; aligné sur **FOCUS**.
- Avantages listés : coûts de plusieurs comptes et tenants, **économies négociées et d'engagement** résumées pour EA et MCA, tendances annuelles en secondes, **MCP server** pour GitHub Copilot ou des agents, Azure Government et 21Vianet, conversion en **Parquet**, compatibilité ascendante des versions de dataset.

### Architecture et coût
| Composant | Rôle |
|---|---|
| Exports Cost Management (FOCUS, prix, reservations…) | Source |
| **Storage account Data Lake Gen2** | Zone de staging (`msexports`, `ingestion`) |
| **Data Factory** | Ingestion, transformation, nettoyage |
| **Key Vault** | Identifiants de l'identité managée de Data Factory |
| **Azure Data Explorer** ou **Fabric RTI** (optionnel) | Base analytique (KQL) |
| Power BI, dashboards Data Explorer ou Fabric | Restitution |

| Option | Coût estimé (doc) |
|---|---|
| Avec Azure Data Explorer (une instance) | **120 $/mois** + 10 $ par million de dollars suivi |
| Avec Fabric **F2** | **300 $/mois** + 10 $ par million |
| Sans ADX ni Fabric (stockage seul) | **5 $** par million de dollars suivi |
| Volume de données | Environ **20 Go par million** de dollars |

### Contraintes
- **MOSA** (pay-as-you-go) : seulement FinOps hubs **0.1.1** ; les versions **0.2+** exigent des exports **FOCUS**, non supportés en MOSA (passer en MCA).
- CSP : un export par subscription (pas d'export au scope MG pour MCA ou CSP).
- Déploiement : activer les fournisseurs **`Microsoft.CostManagementExports`** et **`Microsoft.EventGrid`**, planifier le réseau (public ou privé), déployer le template (**Contributor + Role Based Access Control Administrator**, ou Owner), créer les exports.
- Droits pour les exports : **Cost Management Contributor** (subscription, RG) ; Enterprise Reader, Department Reader ou Account Owner (EA) ; Contributor sur le billing account, billing profile ou invoice section (MCA).
- Power BI : *Storage Blob Data Reader* (rapports storage) ou *Viewer* sur les bases Hub et Ingestion (rapports KQL).
- Personnalisation : ne pas modifier les pipelines intégrés ni le conteneur `msexports` ; créer ses propres pipelines Data Factory avec un préfixe ; référencer `finops-hub/main.bicep` dans un module à soi pour garder les mises à jour.
- Numéro de la dernière version du toolkit : **(à vérifier)** sur GitHub (versions mensuelles).

### Alternative légère
Export **FOCUS** chargé directement dans un **workspace Microsoft Fabric** (doc *Create a Fabric workspace for FinOps*) : pas de Data Factory ni d'ADX à opérer, adapté à une petite équipe. Autre voie côté lakehouse : lire les fichiers Parquet de l'export depuis Databricks (via `manifest.json`) et les joindre aux tables système, ce qui donne le **coût complet** DBU + VM dans un même modèle.

```python
# Lire un export FOCUS depuis Databricks en suivant le manifest (chemin à adapter)
import json
base = "abfss://finops@<compte>.dfs.core.windows.net/focus/focus-daily/20261201-20261231/<RunID>/"
manifest = json.loads(dbutils.fs.head(base + "manifest.json", 1_000_000))
files = ["abfss://finops@<compte>.dfs.core.windows.net/" + b["blobName"].strip() for b in manifest["blobs"]]
focus = spark.read.parquet(*files)
focus.groupBy("ServiceName").sum("EffectiveCost").orderBy("sum(EffectiveCost)", ascending=False).show()
```

## Les autres composants du FinOps toolkit
| Composant | À quoi il sert |
|---|---|
| **Power BI reports** | 5 rapports (dont *Cost summary*, *Rate optimization*, *Workload optimization*, *Governance*) ; jeux `PowerBI-demo`, `PowerBI-kql` (Data Explorer), `PowerBI-storage` (compte de stockage) ; modèles à personnaliser |
| **Workbooks** | *Cost optimization* (hub central des recommandations) et *Governance* (Azure Monitor workbooks) |
| **Azure Optimization Engine** | Recommandations d'optimisation personnalisées et extensibles |
| **Module PowerShell** | Automatiser la configuration (exports, hubs) et les tâches FinOps |
| **Bicep Registry modules** | Modules officiels (ex. exports, scheduled actions) pour le FinOps as code |
| **Open data** | *Pricing units* (unités, facteurs d'échelle), *Regions*, *Resource types*, *Services* (services consommés → **catégories de service FOCUS**), exports d'exemple |

Concept FCE : *build vs buy* d'un outillage FinOps ; un outil open source réduit le coût de licence mais pas le coût d'exploitation (voir [FCE — Outillage](../05-automatisation-gouvernance/07-outillage.md) et [FOCP — Tools and Neighbors](../../../03-finops-practitioner/topics/06-manage-finops-practice/04-tools-and-neighbors.md)).

## Usage dashboards

### Import
1. Account console → **Usage** → **Setup dashboard**.
2. Version : **Usage Dashboard version 2.0 (Preview)** (prévisions de coût, détail par objet).
3. Portée : **compte entier** ou **un seul workspace**.
4. Workspace cible (UC, l'account admin doit en être utilisateur) → **Import** ; dashboard AI/BI entièrement personnalisable et publiable, réimportable à chaque nouvelle version.

### Droits des lecteurs
| Version | Droits |
|---|---|
| Toutes | `USE CATALOG` sur `system`, `USE SCHEMA` sur `system.billing`, `SELECT` sur `system.billing.usage` et `system.billing.list_prices` |
| 2.0 (Preview) en plus | `USE SCHEMA` sur `system.access`, `system.compute`, `system.lakeflow`, `system.serving` ; `SELECT` sur `system.billing.account_prices` (table absente de la liste officielle, à vérifier), `system.access.workspaces_latest`, `system.access.clean_room_events`, `system.compute.clusters`, `system.compute.warehouses`, `system.lakeflow.jobs`, `system.lakeflow.pipelines`, `system.serving.served_entities` |

- Contenu par défaut : ventilation par produit, SKU et custom tags, analyse des sources les plus chères ; données soumises à la rétention de `usage`.
- Autres vues natives : page **Cost** de **Governance Hub** (statut des budgets, part de dépense taggée) ; détail d'un budget (cumul quotidien et seuils).

### Dashboard maison (lab G de la fiche parente)
1. **New → Dashboard** ; datasets = requêtes 2 (coût par équipe), 3 (serverless / classic) et 6 (tendance avec drapeau) de [05 — Tables système](05-tables-systeme.md).
2. Widgets : barres (coût par équipe), camembert (serverless / classic), courbe quotidienne colorée par `flag`. Publier.
3. Comparer au dashboard importé (v2.0, scope workspace).

## SQL alerts
| Point | Nouvelle version |
|---|---|
| Requête | **Propre à l'alerte** (une requête enregistrée existante ne peut pas être réutilisée) |
| États | `OK`, `TRIGGERED`, `ERROR` (plus d'`UNKNOWN`) |
| Exécution | Planifiée ; historique des évaluations ; tables `system.alert.alerts` et `system.alert.alert_evaluation_history` (395 jours) |
| Sorties | Notification (e-mail, destinations dont webhook) ; **tâche SQL alert** dans un job, avec branchement des tâches suivantes |
| Cas d'usage doc | « Track usage and cost » sur les tables système de facturation serverless |

Lab G (alerte) : requête 6 filtrée sur `usage_date = current_date() - 1`, condition `flag` = `ANOMALY`, planification quotidienne vers **12:00 UTC** (les données d'usage arrivent en environ 12 h), notification par e-mail. Variante d'automatisation : l'alerte comme **tâche** d'un job dont la tâche suivante met en pause un job coûteux ou ouvre un ticket.

## Pricing calculator

### Estimer avant de déployer (shift-left)
- **Azure pricing calculator** : estimation par service, région, offre (pay-as-you-go, reservation, savings plan) ; exportable et partageable ; base d'une revue d'architecture.
- **Azure Databricks classic** : compter **deux composantes**, les **DBU** (par workload et tier) et les **VM** (driver + workers), plus disques et stockage ; la page de prix Azure Databricks présente les deux (présentation exacte des lignes dans le calculateur : à vérifier).
- **Serverless** : DBU seulement (compute inclus), avec les DBU/h des warehouses et les multiplicateurs ([06 — Modèle de coût](06-modele-de-cout.md)).
- Le calculateur propose aussi une **estimation de FinOps hub** (lien depuis la doc des hubs).
- Pour PTU (Foundry) : calculateur de capacité dans le portail Foundry, puis tarif horaire ou reservation.

### Exemple d'estimation d'un nouveau pipeline
| Hypothèse | Valeur (illustration) |
|---|---|
| Job quotidien, 1 driver + 4 workers, 1,5 h | 5 nœuds |
| DBU par nœud et par heure | 2 |
| Prix DBU jobs Premium | 0,30 $ |
| Prix VM | 0,45 $/h |

- DBU/mois : 5 × 2 × 1,5 × 30 = 450 DBU → **135 $**.
- VM/mois : 5 × 0,45 × 1,5 × 30 = **101,25 $**.
- Total ≈ **236 $/mois** hors stockage ; en serverless jobs mode standard, estimer en DBU serverless seulement. L'estimation devient la base du **budget** (Azure et Databricks) et du **coût par run** cible.

Méthode générale : [FCE — Shift left](../04-valeur-prevision/03-shift-left.md) et [FCE — Budgets et dashboards](../04-valeur-prevision/05-budgets-dashboards.md).

## Assembler la chaîne d'outils
| Étape FinOps | Azure | Databricks | Fiche |
|---|---|---|---|
| Ingérer | Exports Cost Management (FOCUS, Parquet) | Tables système (`usage`, `list_prices`) | [01](01-cost-management.md), [05](05-tables-systeme.md) |
| Normaliser | FOCUS ; open data *Services*, *Pricing units* | Jointure prix catalogue, tags | [FCE — FOCUS](../01-comprendre-couts-allocation/04-focus.md) |
| Stocker et requêter | FinOps hubs (ADX / Fabric) ou Fabric | Delta dans Unity Catalog | Ci-dessus |
| Allouer | Tag inheritance, cost allocation rules | Custom tags, usage policies | [03](03-gouvernance.md) |
| Restituer | Cost analysis, Power BI du toolkit | Usage dashboard, dashboards AI/BI | Ci-dessus |
| Alerter | Budgets, alertes d'anomalie | Budgets Databricks, SQL alerts | [01](01-cost-management.md), [03](03-gouvernance.md) |
| Recommander | Advisor, workbook *Cost optimization*, Azure Optimization Engine | Requêtes de symptômes (all-purpose, warehouses) | [07](07-leviers.md) |
| Prévenir | Pricing calculator, Azure Policy | Compute policies, estimation en revue de code | [03](03-gouvernance.md) |

### Choisir entre les deux mondes
- **Une seule source de vérité financière** : la facture Azure (exports), qui inclut VM, remises et DBCU.
- **Le grain d'ingénierie** (job, run, warehouse, endpoint, utilisateur) n'existe que dans les tables système Databricks.
- La bonne architecture les **joint** : coût réel du mois par workspace depuis l'export, réparti par job selon la part de DBU des tables système ; écart résiduel expliqué (VM, remises).
- Fréquence : l'export Azure et les tables système se rafraîchissent en quelques heures ; recalculer la répartition chaque jour, la réconcilier avec la facture à la clôture mensuelle.
- Responsabilités : l'équipe FinOps possède le modèle et les définitions ; la plateforme data opère les pipelines ; les équipes produit consomment les dashboards (voir [FCE — Outillage](../05-automatisation-gouvernance/07-outillage.md)).

### Automatiser le déploiement des outils
- Exports, budgets et hubs en **Bicep** (modules du toolkit, `Microsoft.Consumption/budgets`) ou **Terraform** ; exports aussi par le module **PowerShell** du toolkit.
- Côté Databricks : dashboards, alertes et jobs de collecte versionnés en **Databricks Asset Bundles** ou avec le provider Terraform Databricks.
- Mesurer l'outillage lui-même : coût du hub (ADX, stockage), DBU des dashboards et alertes ; un outil FinOps qui coûte plus qu'il ne fait gagner est un anti-pattern.

## Tableaux de comparaison / de décision
| Besoin | Outil |
|---|---|
| Analyse ad hoc d'une subscription | **Cost analysis** |
| Plusieurs tenants, des années de données, KQL, agents IA | **FinOps hubs** (ADX ou Fabric RTI) |
| Petite équipe, données FOCUS dans Fabric | Workspace **Fabric for FinOps** |
| Coût complet DBU + VM dans le lakehouse | Export FOCUS + tables système dans Databricks |
| Vue Databricks prête à l'emploi | **Usage dashboard** v2.0 |
| Vue Databricks sur mesure | Dashboard AI/BI sur les tables système |
| Alerter sur un pic de DBU | **SQL alert** (+ tâche de job) |
| Alerter sur un pic de la facture Azure | Alerte d'anomalie Cost Management |
| Estimer un projet | **Azure pricing calculator** |
| Recommandations Azure consolidées | Workbook *Cost optimization*, Advisor |

| Outil | Données | Prix | Délai |
|---|---|---|---|
| Cost analysis / exports | Facture Azure (DBU, VM, remises, DBCU) | Réel (actual / amortized) | 8 à 24 h |
| FinOps hubs | Exports FOCUS | Réel | Selon l'export (quotidien) |
| Usage dashboard, tables système | DBU Databricks | **Catalogue** | ~12 h |
| Budget Databricks | DBU Databricks | Catalogue | Jusqu'à 24 h |

## Pièges d'examen
- Déployer FinOps hubs 0.2+ pour des abonnements **pay-as-you-go** : il faut des exports FOCUS, absents en MOSA.
- Croire qu'un usage dashboard Databricks montre la **facture** : prix catalogue, sans VM ni DBCU.
- Donner `SELECT` sur `usage` seulement : il faut aussi `list_prices` (et plus pour la v2.0).
- Réutiliser une requête enregistrée dans une nouvelle SQL alert : chaque alerte a sa requête.
- Planifier l'alerte de coût à 1 h du matin sur la veille : les données d'usage ne sont pas encore là (~12 h).
- Estimer un cluster classic avec les seules DBU dans le calculateur.
- Modifier les pipelines intégrés d'un hub : perdus à la mise à jour.
- Construire deux dashboards concurrents (Azure et Databricks) sans les réconcilier : deux chiffres pour la même dépense ruinent la confiance ; documenter l'écart (VM, remises, DBCU).
- Oublier le coût de l'outillage lui-même (cluster ADX, Fabric, DBU des requêtes de dashboards).
- Au FCE : répondre « FinOps hubs » ou « Power BI » au lieu de *FinOps data platform / reporting tool* ; l'examen évalue le choix d'outil (build vs buy, données normalisées), pas les noms de produits.

## Questions flash
1. Quels composants Azure déploie un FinOps hub ?
<details><summary>Réponse</summary>

Storage account Data Lake Gen2, Data Factory, Key Vault, et en option Azure Data Explorer ou Fabric Real-Time Intelligence.
</details>

2. Coût estimé d'un FinOps hub avec ADX ?
<details><summary>Réponse</summary>

À partir de 120 $/mois, plus 10 $ par million de dollars suivi (300 $/mois avec Fabric F2).
</details>

3. Pourquoi un client pay-as-you-go ne peut-il pas utiliser FinOps hubs 0.2+ ?
<details><summary>Réponse</summary>

Les versions 0.2+ exigent des exports FOCUS, non supportés pour les abonnements MOSA.
</details>

4. Quels jeux de rapports Power BI fournit le toolkit ?
<details><summary>Réponse</summary>

Cinq rapports en trois jeux : demo (données d'exemple), kql (Data Explorer), storage (compte de stockage).
</details>

5. Comment importer le usage dashboard Databricks ?
<details><summary>Réponse</summary>

Account console → Usage → Setup dashboard, choisir la version (2.0 Preview), la portée (compte ou workspace) et le workspace cible.
</details>

6. Quels droits minimum pour lire le usage dashboard ?
<details><summary>Réponse</summary>

`USE CATALOG` sur `system`, `USE SCHEMA` sur `system.billing`, `SELECT` sur `usage` et `list_prices`.
</details>

7. Quels états pour une SQL alert de la nouvelle version ?
<details><summary>Réponse</summary>

`OK`, `TRIGGERED`, `ERROR`.
</details>

8. Que faut-il additionner pour estimer un job Databricks classic ?
<details><summary>Réponse</summary>

Les DBU (workload et tier) et les VM (driver + workers), plus disques, réseau et stockage.
</details>

9. Quel jeu d'open data du toolkit relie les services Azure aux catégories FOCUS ?
<details><summary>Réponse</summary>

*Services* (services consommés, types de ressources et catégories de service FOCUS).
</details>

10. Quelle source fait foi pour le coût réel d'un workspace classic, et laquelle donne le grain par job ?
<details><summary>Réponse</summary>

La facture Azure (exports Cost Management, avec VM, remises et DBCU) fait foi ; les tables système Databricks donnent le grain par job, run ou warehouse, au prix catalogue. On les joint.
</details>

## Sources
- https://learn.microsoft.com/en-us/cloud-computing/finops/toolkit/finops-toolkit-overview — composants du toolkit, versions mensuelles, open data
- https://learn.microsoft.com/en-us/cloud-computing/finops/toolkit/hubs/finops-hubs-overview — architecture, coûts, MOSA / 0.2+, MCP, droits, rapports Power BI
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-improved-exports — export FOCUS comme entrée d'un workspace Fabric for FinOps, manifest
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/usage — usage dashboards, v2.0 Preview, droits
- https://learn.microsoft.com/en-us/azure/databricks/sql/user/alerts/ — nouvelle version des alertes, états, tâche de job
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/ — tables `system.alert.*`
- https://learn.microsoft.com/en-us/azure/databricks/lakehouse-architecture/cost-optimization/best-practices — dashboards, budgets, system tables, Cost Analysis
