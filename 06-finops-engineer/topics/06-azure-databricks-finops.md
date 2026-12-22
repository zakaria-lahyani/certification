# FinOps appliqué à Azure et Databricks
> FinOps Certified Engineer · [Programme](../README.md) · [Suivi](../suivi.md) · **fiche d'application, hors programme officiel** (transposable) · [Sticker](../stickers.md#topic-06)

L'examen FCE est neutre et multi-cloud : aucune question ne portera sur un nom Azure ou Databricks. Cette fiche applique chaque thème officiel du cours à ta stack (AZ-104, AZ-305, Databricks Pro) pour que tu pratiques les concepts sur du concret. Optimisation Delta, Photon et query profile : voir la fiche Pro [05 — Cost & Performance](../../02-databricks-de-professional/topics/05-cost-performance.md), non répétée ici. État des docs au 22/12/2026.

## Le principe
- **En une phrase :** Databricks classic a deux factures, DBU et VM Azure : mesurer tout, optimiser l'usage, engager la base stable, et répondre à l'examen en concepts neutres.
- **L'image à retenir :** un taxi. Le compteur Databricks (DBU) tourne pendant la course ; la voiture (VM Azure) se paie à part tant qu'elle n'est pas rendue. En serverless, le prix de la course inclut la voiture.
- **La question à se poser à l'examen :** « Quel concept neutre se cache derrière ce nom de produit, et à quelle étape suis-je : voir, optimiser l'usage, ou seulement ensuite s'engager ? »

### Arbre de décision

| L'énoncé dit… | Réponse (pourquoi) |
|---|---|
| Coût complet d'un pipeline sur cluster classic | DBU des tables système **+** VM de la facture Azure, reliés par les tags (deux factures) |
| Job planifié sur un cluster interactif | Job compute ou serverless jobs (DBU moins chers, `job_id` renseigné) |
| Cluster interactif allumé tout le week-end | Compute policy qui borne l'auto-termination (préventif, pas une alerte) |
| Usage serverless sans tag d'équipe | Serverless usage policy (les compute policies ne voient que le classic) |
| Moteur plus rapide mais plus d'unités par heure (Photon) | Décider sur le coût par run = taux × durée |
| DBU stables sur 12 mois, la finance veut un achat | Optimiser d'abord, puis DBCU sur la base stable (achat définitif) |
| VM stables, même série pendant 3 ans / parc qui change | Reservation / savings plan compute |
| Coût réel d'un usage couvert par un engagement | EffectiveCost (amortized) : l'actual l'affiche à 0 |
| Export FOCUS au scope management group ou en pay-as-you-go | Impossible : enrollment, billing profile ou subscription |
| Le budget doit arrêter la dépense | Le budget alerte ; un action group (Azure) ou un budget Unity Gateway agit |
| Taguer les ressources Azure existantes | Policy `modify` + remediation task (la tag inheritance ne tague que les lignes de coût) |
| Total des DBU après corrections | `SUM(usage_quantity)` (les retractions sont négatives) |
| SQL warehouse cher ou lent | Taille = vitesse d'une requête, max clusters = concurrence ; réduire le X-Large par défaut |

## Fiches détaillées par sujet
- [Cost Management](06-azure-databricks-finops/01-cost-management.md) — scopes EA / MCA, exports FOCUS en Parquet, budgets, anomalies, allocation et tag inheritance, Advisor.
- [Engagements Azure](06-azure-databricks-finops/02-engagements-azure.md) — **fiche de référence** des reservations et savings plans Azure ; DBCU pour les seules DBU, Hybrid Benefit, PTU.
- [Gouvernance](06-azure-databricks-finops/03-gouvernance.md) — Azure Policy (deny, modify), compute policies, serverless usage policies, budgets Databricks et tags.
- [Durabilité](06-azure-databricks-finops/04-durabilite.md) — Carbon optimization, données mensuelles au 19, API, retrait de l'EID en mars 2027, méthodologie.
- [Tables système](06-azure-databricks-finops/05-tables-systeme.md) — `usage`, `list_prices`, `cost` et `attributed_cost` (Beta), corrections par SUM, les 8 requêtes du lab.
- [Modèle de coût](06-azure-databricks-finops/06-modele-de-cout.md) — classic DBU + VM, serverless tout inclus, multiplicateurs, warehouses, règle Photon.
- [Leviers](06-azure-databricks-finops/07-leviers.md) — job compute, spot (driver on-demand), auto-termination, Predictive Optimization, mesure du gain.
- [Outils](06-azure-databricks-finops/08-outils.md) — FinOps toolkit et hubs, usage dashboards, SQL alerts, pricing calculator.

## Ce qu'il faut maîtriser

### 0. Correspondance thème FCE → Azure / Databricks → exercice

| Thème officiel FCE | Ce que tu pratiques sur Azure / Databricks | Exercice (voir Lab) |
|---|---|---|
| **Cloud Journey for Organizations** | Hiérarchie MG → subscriptions → RG ; scopes de facturation EA / MCA ; compte Databricks → workspaces ; managed resource group des VM classic | Dessiner où apparaît chaque coût Databricks : DBU (meter Azure Databricks) et VM (managed RG) |
| **Data** | Exports Cost Management, `system.billing.*`, `system.compute.*`, `system.lakeflow.*` | Requêtes 1 à 8 de [Tables système](06-azure-databricks-finops/05-tables-systeme.md) |
| **FOCUS** | Export *Cost and usage details (FOCUS)*, FinOps hubs, colonnes `x_` (extensions Microsoft) | Lab A : export FOCUS, comparer BilledCost et EffectiveCost |
| **Sustainability** | Carbon optimization (portail), Emissions Impact Dashboard (retiré le 31/03/2027), auto-stop, choix de région | Relever les émissions d'un RG Databricks sur 2 mois |
| **Partnerships** | Finance et achats (budgets, chargeback), équipe compte Microsoft (EA / MCA), équipe compte Databricks (pré-achat DBCU) | Normaliser 12 mois d'usage en DBCU pour préparer une négociation |
| **The Iron Triangle** | Photon (vitesse contre DBU), serverless *performance optimized* contre *standard*, taille de warehouse contre auto-stop, spot (coût contre fiabilité) | Calculer le coût par run avec et sans Photon |
| **Optimizations** | Advisor, reservations, savings plans, Hybrid Benefit, job compute, spot, auto-termination, Predictive Optimization | Requête 7 (jobs sur all-purpose), plan de migration |
| **Automation** | Azure Policy (*deny*, *modify*), compute policies, serverless usage policies, budgets avec action groups, SQL alerts, IaC | Lab E, F, G |
| **Data-Driven Decision Making** | Cost analysis, usage dashboards, AI/BI dashboard, métriques unitaires, détection d'anomalies | Lab G et H : coût par run réussi |
| **FinOps for AI** (catégorie technologique, fiche 02 § 14) | Azure OpenAI / Foundry : standard, batch, **provisioned (PTU)** ; Databricks : model serving, foundation model APIs, AI Gateway (détail ci-dessous) | DBU de model serving par `endpoint_name` et par tag ; coût PTU mensuel contre tokens au tarif standard |

Détail de la ligne *FinOps for AI* ([02 — Engagements Azure](06-azure-databricks-finops/02-engagements-azure.md), [06 — Modèle de coût](06-azure-databricks-finops/06-modele-de-cout.md)) :
- **Standard** : facturé au token. **Batch** : token remisé, résultats asynchrones.
- **Provisioned throughput** : facturé **par PTU et par heure, quel que soit le nombre de tokens** ; remisé par une **Azure reservation d'1 mois ou 1 an**, qui ne garantit pas la capacité (déployer d'abord, réserver ensuite).
- **Spillover** : le provisionné saturé déborde vers un déploiement standard (débit réservé pour la base, pics au token).
- Databricks : `billing_origin_product = 'MODEL_SERVING'`, `usage_type = 'TOKEN'` pour le pay-per-token ; AI Gateway (limites de débit, suivi d'usage) facturé en DBU par Go de payload (`AI_GATEWAY`).

### 1. Azure Cost Management + Billing → [fiche 01](06-azure-databricks-finops/01-cost-management.md)
- **Scopes** RBAC (MG, subscription, RG) et de facturation (EA : enrollment, department, account ; MCA : billing account, billing profile, invoice section) : on configure là où l'on regarde.
- **Export FOCUS** (*Cost and usage details (FOCUS)*, version 1.2-preview) : actual et amortized réunis, CSV ou **Parquet**, partitionné (lire `manifest.json`), 13 mois depuis le portail, 7 ans par l'API. **Ni au scope management group, ni en MOSA (pay-as-you-go).**
- **Budgets** : ils alertent (actual ou forecasted), seul un action group agit ; détail dans la fiche de référence [Budgets et dashboards](04-valeur-prevision/05-budgets-dashboards.md).
- **Anomalies** : 60 jours d'entraînement, évaluation 36 h après la journée, alertes au scope subscription seulement (5 règles max).
- **Allocation** : *tag inheritance* = tags de subscription / RG recopiés dans les **lignes de coût** du mois en cours ; *cost allocation rules* (EA, MCA) = réaffectation sans effet sur la facture, achats exclus.
- **Advisor** : rightsizing au prix public, sans les engagements existants ; règles dans la fiche de référence [Rightsizing](02-optimisation-usage/02-rightsizing.md).

### 2. Engagements tarifaires Azure et Databricks → [fiche 02](06-azure-databricks-finops/02-engagements-azure.md)
- Ordre d'application : **reservation d'abord**, puis **savings plan** (usage le plus remisé en premier, heure non consommée perdue).
- **Reservation** : remboursement plafonné à 50 000 USD sur 12 mois glissants ; achats après le **1er février 2027** non échangeables si les savings plans couvrent le service. **Savings plan** : ni annulation, ni échange (trade-in de reservations possible).
- **DBCU** (pré-achat Azure Databricks, 1 ou 3 ans) : couvre **seulement les DBU**, tous workloads ; décompte au ratio du prix catalogue (1 DBU All-purpose Premium = 0,55 DBCU, Jobs Premium = 0,30) ; **achat définitif** ; la charge couverte apparaît à 0 dans l'actual.
- Les reservations et savings plans compute s'appliquent aux VM du classic comme à toute VM `Microsoft.Compute` ; jamais aux VM spot.
- **Hybrid Benefit** (licences Windows Server) : sans objet pour les VM Linux de Databricks.

### 3. Gouvernance et tags → [fiche 03](06-azure-databricks-finops/03-gouvernance.md)
- **Azure Policy** : `deny` bloque (*Require a tag on resources*, qui ne vise pas les RG) ; `modify` écrit le tag et corrige l'existant par une **remediation task** ; `append` ne remédie pas.
- **Compute policies** (classic) : auto-termination bornée, taille, spot avec driver on-demand, tags obligatoires, pools interdits (sinon les tags du cluster n'atteignent pas les VM). La policy du lab est dans la fiche 03.
- **Serverless usage policies** (Public Preview) : tags de l'usage serverless, dans `custom_tags` et dans Azure cost analysis ; rien sur le classic, rien de rétroactif.
- **Budgets Databricks** : 4 seuils mensuels au prix catalogue (sans DBCU ni remises) ; seul un budget **Unity Gateway** peut bloquer.
- **Tags jamais rétroactifs** (Azure comme Databricks) ; 50 tags max par ressource Azure ; conflit avec un tag par défaut → préfixe `x_`.

### 4. Durabilité → [fiche 04](06-azure-databricks-finops/04-durabilite.md)
- **Carbon optimization** : gratuit, émissions par subscription, RG, ressource et région, recommandations avec gain carbone et coût.
- Données **mensuelles**, disponibles le **19 de M+1**, rétention **12 mois** : exporter.
- **Emissions Impact Dashboard retiré le 31 mars 2027**, avant l'examen.

### 5. Tables système et requêtes → [fiche 05](06-azure-databricks-finops/05-tables-systeme.md)
- `system.billing.usage` (globale, illimitée, ~12 h de délai) × `system.billing.list_prices` (`pricing.default`) = **coût catalogue**, pas la facture : ni VM, ni remises, ni DBCU.
- `system.billing.cost` (Beta) : sur Azure, **list cost seulement**. `system.billing.attributed_cost` (Beta) : coût par requête de SQL warehouse, temps inactif non attribué.
- **Toujours `SUM(usage_quantity)`** ; `job_id` **NULL** pour un job sur all-purpose ; `budget_policy_id` déprécié au profit de `usage_policy_id`.
- Les 8 requêtes du lab (vue `usage_priced`, coût par job, par équipe, serverless contre classic, warehouses, % non taggé, anomalies, jobs sur all-purpose, coût par run réussi) sont dans la fiche 05.

### 6. Modèle de coût → [fiche 06](06-azure-databricks-finops/06-modele-de-cout.md)
- **Classic** = DBU + VM, disques, réseau (managed RG) ; **serverless** = DBU qui incluent le compute.
- Les DBU affichés incluent déjà les **multiplicateurs** (Data Quality Monitoring 2×, Data Classification 3×, Predictive Optimization 1×).
- **SQL warehouse** : X-Large (80 DBU/h) par défaut ; auto stop serverless 10 min par défaut (5 min dans l'UI, 1 min par l'API) ; 1 cluster pour 10 requêtes concurrentes.
- **Photon** : la règle est dans la fiche 06 (plus de DBU par heure, verdict sur le coût par run).
- **Pools** : 0 DBU à l'inactivité, mais VM payées.

### 7. Leviers d'optimisation → [fiche 07](06-azure-databricks-finops/07-leviers.md)
- Ordre : couper l'inactif (auto-termination, auto stop), passer les jobs sur **job compute**, dimensionner, `AvailableNow` pour le streaming peu frais, **puis** engager la base stable.
- **Spot** : workers seulement, driver on-demand (`first_on_demand = 1`, `SPOT_WITH_FALLBACK_AZURE`).
- **Serverless** pour l'intermittent et la BI ; mode `STANDARD` pour les jobs non urgents ; **classic** pour les charges longues et stables.
- Un levier n'est fait que si le gain est **mesuré** (coût par run avant / après).

### 8. Outils → [fiche 08](06-azure-databricks-finops/08-outils.md)
- **FinOps hubs** (toolkit Microsoft) : exports FOCUS → Data Lake → Data Factory → Data Explorer ou Fabric ; les versions 0.2+ exigent FOCUS, donc pas de MOSA.
- **Usage dashboard** Databricks v2.0 (Preview) et **SQL alerts** sur les tables système ; **pricing calculator** pour estimer avant de déployer (DBU **et** VM).
- La facture Azure fait foi ; les tables système donnent le grain par job : on **joint** les deux.

## Mind map
```mermaid
mindmap
  root((Azure et Databricks FinOps))
    Cost Management
      Scopes EA et MCA
      Export FOCUS Parquet
      Budgets et anomalies
      Allocation et tag inheritance
    Engagements Azure
      Reservation en premier
      Savings plan horaire
      DBCU pour les DBU seulement
      Hybrid Benefit
    Gouvernance
      Azure Policy deny et modify
      Compute policies du classic
      Usage policies du serverless
      Budgets Databricks
    Durabilité
      Carbon optimization gratuit
      Données mensuelles le 19
      EID retiré en mars 2027
    Tables système
      Usage horaire en DBU
      Prix catalogue
      Cost et attributed cost en Beta
      Toujours sommer les corrections
    Modèle de coût
      Classic DBU plus VM
      Serverless tout inclus
      Warehouse taille et auto stop
      Photon coût par run
    Leviers
      Job compute
      Spot sauf le driver
      Auto termination
      Predictive Optimization
    Outils
      FinOps hubs
      Usage dashboards
      Pricing calculator
```

## Cheat codes
- **« Le taxi : compteur Databricks, voiture Azure »** : en classic, le DBU (compteur) et la VM (voiture) se paient séparément ; en serverless, la course inclut la voiture.
- **« Le batch au job, l'humain à l'all-purpose »** : un job planifié sur all-purpose coûte plus cher **et** perd son `job_id` dans `usage`.
- **« Photon, le taxi plus cher à la minute qui arrive plus tôt »** : comparer le prix de la course (coût par run), jamais le tarif seul ni la durée seule.
- **« Le driver ne joue pas à la loterie du spot »** : workers en spot, driver on-demand (`first_on_demand = 1`), sinon une éviction tue le job.
- **« SUM, jamais COUNT »** : une retraction négative s'annule dans une somme, pas dans un comptage.
- **« Le budget sonne, l'action group agit »** : aucun budget Azure ni budget Databricks « All » n'arrête le compute ; seul le budget Unity Gateway bloque.
- **« R avant S, comme dans l'alphabet »** : la Reservation s'applique avant le Savings plan ; le DBCU vit à part, sur les seules DBU.
- **« Compute policy garde le classic, usage policy étiquette le serverless »** : deux outils, deux mondes, aucun ne couvre l'autre.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 60 j / 36 h / 5 règles | Anomalies Azure : entraînement, délai d'évaluation, règles d'alerte par subscription | Deux mois d'historique, un jour et demi d'attente |
| 5 seuils, 24 h | Budget Azure : seuils max, cycle d'évaluation | Une main de seuils, un tour par jour |
| 4 seuils mensuels, 1 000 budgets | Budgets Databricks | Un seuil de moins qu'Azure |
| 13 mois / 7 ans | Historique d'export : portail / API | — |
| < 1 Go | Taille d'une partition d'export, non compressée | — |
| 5 premiers jours, 72 h | Second run qui réécrit le mois précédent ; délai des frais tardifs | — |
| 8 à 24 h | Effet de la tag inheritance ; disponibilité habituelle des coûts Azure | — |
| 1er février 2027 | Reservations achetées après cette date non échangeables si les savings plans couvrent le service (celles d'avant gardent un dernier échange) | — |
| 50 000 USD / 12 mois | Plafond de remboursement des reservations | — |
| 0,55 / 0,30 | DBCU consommés par 1 DBU All-purpose / Jobs Premium | L'interactif coûte presque le double |
| 65 % / 35 % | Remise max des savings plans compute / databases | — |
| 8 licences cœur | Minimum Hybrid Benefit par VM Windows Server | — |
| 31 mars 2027 | Retrait de l'Emissions Impact Dashboard | Avant l'examen de novembre 2027 |
| Le 19, 12 mois | Carbone du mois M disponible le 19 de M+1 ; rétention | — |
| ~12 h | Délai habituel des lignes `ORIGINAL` de `system.billing.usage` | D'où l'alerte SQL planifiée vers midi UTC |
| 395 j | Rétention de `attributed_cost` et de la plupart des tables système non billing | — |
| 01/01/2026 | Début des données de `system.billing.cost` (Beta) | — |
| 4 et 80 DBU/h | SQL Serverless 2X-Small et X-Large (défaut) | Du plus petit au défaut : ×20 |
| 10 / 5 / 1 min | Auto stop serverless : défaut, minimum UI, minimum API | — |
| 45 / 10 min | Auto stop pro et classic : défaut, minimum | — |
| 10 requêtes | Concurrence prévue par cluster de warehouse | — |
| 10 à 43 200 min | Plage d'auto-termination d'un cluster (`0` = jamais) | 43 200 min = 30 jours |
| 2× / 3× | Multiplicateurs Data Quality Monitoring / Data Classification | — |
| 4 à 6 min | Démarrage d'un serverless job en mode `STANDARD` | — |
| DBR 9.1 LTS | Photon activé par défaut sur le classic à partir de cette version | — |
| 50 tags | Maximum par ressource Azure | — |
| 120 $/mois | FinOps hub avec Data Explorer, + 10 $ par million de dollars suivi (300 $ avec Fabric F2) | — |
| 1.2-preview | Version FOCUS la plus récente des exports EA et MCA | — |

## Pièges d'examen
Ici : **pièges de transposition**. Une réponse juste sur Azure peut être fausse à l'examen FCE neutre.

**Ce qui serait une mauvaise réponse au FCE (vocabulaire ou logique propre à un fournisseur)**
- Répondre avec un nom de produit (« Azure Advisor », « cluster policy », « savings plan ») là où l'examen attend le concept : *rightsizing recommendations*, *policy-as-code / guardrail*, *commitment-based discount* (spend-based contre resource-based).
- « DBU », « DBCU », « meter » : au FCE, on parle de *pricing unit / usage unit* et de *prepaid commitment with a vendor*.
- « Actual cost » et « amortized cost » : en FOCUS, ce sont **BilledCost** et **EffectiveCost**. **ListCost** et **ContractedCost** sont d'autres colonnes.
- Les colonnes `x_...` d'un export Azure sont des **extensions du fournisseur**, pas des colonnes FOCUS standard.
- « Management group / subscription / RG » : concepts neutres = *hiérarchie de comptes* et *allocation par métadonnées* (tags, labels).
- Retenir 60 j / 36 h / 5 règles comme des vérités générales : ce sont des **paramètres Azure**. Le concept FCE : seuils, prévision, détection d'anomalie, délai de disponibilité des données.
- « Hybrid Benefit » → concept neutre : *license optimization / BYOL*.
- « Le budget ne coupe rien » vaut pour Azure et pour le compute Databricks. Le concept neutre : un budget **alerte**, une **automatisation** agit (action group, webhook). Et certains services bloquent bien (budget Unity Gateway / Genie).
- Prendre le coût catalogue de `system.billing.usage` pour le coût complet : au FCE, le **coût complet** = plateforme + infrastructure + remises + amortissement des engagements.

**Faits Azure / Databricks faciles à rater**
- Alertes d'anomalie Azure : **scope subscription uniquement**.
- Export FOCUS impossible au scope MG et en pay-as-you-go (MOSA).
- Cost allocation rules : EA / MCA seulement, achats exclus, **aucun effet sur la facture**.
- Tag inheritance (Cost Management) ≠ Azure Policy `modify` : la première ne tague pas la ressource.
- Un job planifié sur un cluster all-purpose : plus cher, **et** non attribuable (`job_id` NULL).
- Pool + custom tags du cluster : les tags ne vont pas sur les VM.
- Serverless usage policies : pas de tags sur le classic, pas de rétroactivité.
- `budget_policy_id` est déprécié : utiliser `usage_policy_id`.
- DBCU : non remboursable, non échangeable, sans effet sur les VM.
- Spot sur le driver = risque de perdre tout le job à la première éviction.
- Advisor ignore les reservations existantes : un resize de série peut **augmenter** le coût.

## Lab guidé
**Durée** : 90 min. **Coût** : quelques euros (stockage, warehouse serverless 2X-Small à 4 DBU/h avec auto-stop court, petit job serverless).

**Prérequis** : subscription **EA ou MCA** (FOCUS n'existe pas en pay-as-you-go ; sinon faire la partie A avec *Cost and usage details (amortized)*). Workspace Azure Databricks **Premium** avec Unity Catalog. Être **account admin** (tables système, budgets) et workspace admin (policies). Les tables système doivent être activées.

### A. Export FOCUS vers le stockage (15 min)
1. Créer un compte de stockage (Standard LRS, *hierarchical namespace* activé) et un conteneur `finops`.
2. Portail → **Cost Management** → scope = ta subscription (ou ton billing profile MCA) → **Exports** → **+ Create** → *Create your own export* → **+ Add export** :
   - Type of data : **Cost and usage details (FOCUS)** ; dataset version : la plus récente proposée (1.2-preview).
   - Frequency : **Daily export of month-to-date costs**.
3. Destination : ton compte, conteneur `finops`, répertoire `focus` ; Format **Parquet**, Compression **Snappy**. Partitionnement et overwrite sont déjà actifs.
4. **Review + create**, puis sur l'export : **Run now**. Ensuite *Export selected dates* pour le mois précédent.
5. 👉 **Attendu** (jusqu'à 24 h) : `focus/<export>/[YYYYMMDD-YYYYMMDD]/<RunID>/part_*.parquet` + `manifest.json` (`blobCount`, `dataRowCount`). Dans les données : les lignes Azure Databricks (DBU) d'un côté, les VM du managed RG de l'autre.

### B. Budget et alerte d'anomalie Azure (10 min)
6. Subscription → **Budgets** → **Add** : mensuel, montant = environ 120 % du dernier mois. Alertes : *Actual* 80 %, *Forecasted* 100 %. Action group avec ton email.
7. Cost Management → **Cost alerts** → **+ Add** → Alert type **Anomaly** → ton email.
8. 👉 **Attendu** : le budget apparaît dans cost analysis. L'insight d'anomalie (smart view Resources) montre les dates évaluées, ou *No anomalies detected*.

### C. Préparer Databricks (5 min)
9. Créer un **SQL warehouse serverless 2X-Small**, Scaling 1-1, Auto stop **5 min** (1 min possible par l'API), tag `team = finops-lab`.
10. Exécuter la création de la vue `main.finops_lab.usage_priced` ([fiche Tables système](06-azure-databricks-finops/05-tables-systeme.md)) et vérifier les accès : `SELECT COUNT(*) FROM system.billing.usage WHERE usage_date >= current_date() - 7`.

### D. Requêtes sur les tables système (20 min)
11. Lancer les requêtes **1 à 7** de la [fiche Tables système](06-azure-databricks-finops/05-tables-systeme.md).
12. 👉 **Attendu** :
   - Requête 2 : une ligne `(non taggé)`, ton premier chiffre de **dette d'allocation**.
   - Requête 3 : `PREDICTIVE_OPTIMIZATION` ou `SQL` côté serverless, même si tu n'as lancé aucun job.
   - Requête 7 : la liste des jobs à migrer vers job compute ou serverless.
   - `SELECT DISTINCT sku_name FROM system.billing.list_prices WHERE cloud = 'AZURE'` : les vrais noms de SKU.
13. Comparer le total du mois de la requête 2 au montant « Azure Databricks » de cost analysis. 👉 **Attendu** : écart dû aux remises, au DBCU et aux VM, qui ne sont que dans Azure.

### E. Compute policy (10 min)
14. Workspace → **Compute** → **Policies** → **Create policy** → *Edit definition as JSON* → coller le JSON de la [fiche Gouvernance](06-azure-databricks-finops/03-gouvernance.md) (adapter les types de nœuds) → nom `finops-lab-small`.
15. Créer un compute avec cette policy **sans** choisir `team`. 👉 **Attendu** : création refusée tant que `team` et `cost_center` sont invalides. Le champ spot est masqué. L'auto-termination est bornée de 10 à 60 min.
16. Optionnel : démarrer 10 min avec `team = data-eng`, puis l'arrêter. Le lendemain : `custom_tags['team']` dans `usage` et le tag sur la VM dans cost analysis (group by tag).

### F. Serverless usage policy (5 min)
17. Settings → **Compute** → *Serverless usage policies* → **Manage** → **Create** : nom `finops-lab`, tag `team = finops-lab`. Onglet Permissions : t'ajouter en **User**.
18. Ouvrir un notebook serverless, choisir la policy (compute → More… ou panneau Environment), exécuter `spark.range(10_000_000).count()`.
19. 👉 **Attendu** (sous environ 12 h) : lignes `INTERACTIVE` avec `custom_tags['team'] = 'finops-lab'` et `usage_metadata.usage_policy_id` renseigné.

### G. Dashboard AI/BI ou alerte SQL (15 min)
20. **Dashboard** : New → Dashboard. Datasets = requêtes 2, 3 et 6. Widgets : barres (coût par équipe), camembert (serverless / classic), courbe (coût quotidien coloré par `flag`). Publier.
21. **Alerte** : SQL → **Alerts** → Create. Requête = la 6 filtrée sur `usage_date = current_date() - 1`. Condition : `flag` = `ANOMALY`. Planification quotidienne vers **12:00 UTC** (latence d'environ 12 h des données). Notification par email.
22. Optionnel : account console → Usage → **Setup dashboard** (v2.0 Preview, scope workspace) et comparer au tien.

### H. Métrique unitaire : coût par run (5 min, résultat le lendemain)
23. Créer un job serverless (une tâche notebook avec la cellule de l'étape 18, tag ou policy `finops-lab`), le lancer 3 fois, et faire échouer un run (`raise Exception()`).
24. Le lendemain, requête 8. 👉 **Attendu** : `ok_runs = 3`, `cost_per_successful_run` en dollars (catalogue) et `wasted_cost` > 0 pour le run en échec. Le KPI se lit : « coût par exécution réussie », à suivre par semaine.

### I. Nettoyage (5 min)
25. Supprimer : le job, le warehouse (ou le laisser arrêté), la compute policy, la serverless usage policy, le dashboard et l'alerte, `DROP SCHEMA main.finops_lab CASCADE`.
26. Azure : supprimer l'export (sinon il continue chaque jour), le budget, la règle d'anomalie, le conteneur, et le compte de stockage si tu ne le gardes pas pour FinOps hubs.

## Questions d'entraînement

**Q1.** *(FCE topic: Data / allocation)* A data platform bills its own usage units through usage tables, while the virtual machines that run classic clusters appear on the cloud invoice in a separate, provider-managed resource group. Leadership asks for the full cost of each data pipeline. What should the FinOps engineer do?
- A. Report the platform usage units multiplied by list price; the VM costs are negligible
- B. Combine platform usage data and cloud infrastructure cost data into one normalized dataset, link them through shared metadata such as pipeline or cluster tags, and apply discounts and commitments
- C. Split the VM costs evenly across all pipelines at month end
- D. Ask each team to estimate its share of the infrastructure costs
<details><summary>Réponse</summary>

**B.** Sur Databricks classic, le coût complet d'un pipeline = DBU (tables système) + VM, disques et réseau (facture Azure). Le lien se fait par les tags propagés (`JobId`, `ClusterId`, custom tags), dans un modèle normalisé (FOCUS), avec les remises et l'amortissement des engagements.
- A : le prix catalogue des seules DBU sous-estime le coût (VM absentes, remises ignorées).
- C : une répartition égale ignore la consommation réelle, alors que les tags permettent une allocation directe.
- D : une estimation déclarative n'est pas pilotée par la donnée.
</details>

**Q2.** *(FCE topic: Optimizations / rate)* A team runs a steady 24/7 batch workload on a data platform. It pays both platform usage units and the underlying VMs. Usage analysis shows oversized clusters running on interactive compute. Finance wants a commitment purchased this week. What is the best sequence?
- A. Buy a 3-year commitment sized to current peak usage for both units and VMs
- B. Move all workers and drivers to spot capacity, then buy commitments for the remainder
- C. First optimize usage (job compute, right-sizing, autoscaling), then cover the stable baseline with a platform-unit commitment and an infrastructure commitment sized to that baseline
- D. Buy a commitment only for the VMs, because platform units cannot be committed
<details><summary>Réponse</summary>

**C.** On optimise l'usage **avant** de s'engager, puis on couvre la **base stable**. Sur Azure : DBCU pour les DBU, reservation ou savings plan pour les VM du classic (couvertes comme toute VM Azure, jamais en spot).
- A : s'engager sur le pic d'un parc surdimensionné fige le gaspillage. Un DBCU n'est ni remboursable ni échangeable.
- B : un driver en spot fait échouer le job à la première éviction. Le spot vise les charges tolérantes, pas le driver.
- D : les unités de plateforme s'engagent aussi (pré-achat DBCU).
</details>

**Q3.** *(FCE topic: FOCUS)* A team consumes credits that were prepaid at the start of the year to a data platform vendor. In the cost data, daily usage rows for that platform show a billed amount of 0. Product owners want to see what their workloads really consume each month. Which FOCUS column should the showback report use?
- A. BilledCost
- B. EffectiveCost
- C. ListCost
- D. ContractedCost
<details><summary>Réponse</summary>

**B.** EffectiveCost amortit les achats anticipés sur l'usage qu'ils couvrent. C'est la vue « coût réellement consommé ». Sur Azure, le DBCU met la charge à 0 dans l'actual, alors que l'amortized / EffectiveCost la répartit.
- A : BilledCost reflète la facture. L'achat y apparaît en une fois et l'usage couvert à 0.
- C : ListCost = prix public, sans remise ni engagement.
- D : ContractedCost applique le tarif négocié mais pas l'amortissement de l'engagement.
</details>

**Q4.** *(FCE topic: The Iron Triangle)* Engineers enable a vectorized query engine on a nightly job. Runtime drops by 40%, but the platform charges twice as many usage units per hour with the engine on. The job has no business deadline issue. What is the correct conclusion?
- A. Keep the engine on; faster always means cheaper
- B. The job now costs about 20% more per run; keep the engine only if the speed creates business value, and decide on cost per run
- C. The cost is unchanged, because time and rate cancel out
- D. Disable autoscaling to compensate
<details><summary>Réponse</summary>

**B.** Coût = taux × durée = 2 × 0,6 = **1,2**, soit +20 % par run. C'est le triangle coût / vitesse / qualité. Photon consomme plus de DBU par heure ; il ne coûte moins au total que si la durée baisse assez (ici, il faudrait plus de −50 %), sinon il ne se justifie que si la vitesse a de la valeur (SLA, fraîcheur).
- A : « plus rapide » ne veut pas dire « moins cher » quand le tarif horaire augmente.
- C : 2 × 0,6 ≠ 1.
- D : sans rapport. L'autoscaling ajuste le nombre de nœuds, pas le tarif du moteur.
</details>

**Q5.** *(FCE topic: Automation)* Interactive development clusters regularly stay up all weekend, and many have no owner tag. The organization wants a control that prevents the problem rather than reports it. What fits best?
- A. A monthly cost report per team
- B. A budget alert at 80% of the monthly amount
- C. Policy-as-code applied at resource creation that enforces an idle auto-shutdown limit and mandatory owner and cost center tags
- D. A weekly manual review of running clusters
<details><summary>Réponse</summary>

**C.** C'est un garde-fou **préventif** et automatisé : sur Databricks, une compute policy (`autotermination_minutes` borné, `custom_tags.*` obligatoires) ; sur Azure, une Azure Policy `deny` ou `modify`.
- A : un rapport est **détectif** et arrive après la dépense.
- B : un budget alerte mais ne stoppe rien, et trop tard.
- D : manuel, coûteux et faillible.
</details>

**Q6.** *(FCE topic: Data-Driven Decision Making)* Data volume processed by the platform tripled this year, and total platform cost rose by 80%. The CFO asks whether engineering became more or less efficient. Which metric answers best?
- A. Total monthly platform cost
- B. Commitment coverage percentage
- C. Cost per unit of business output, such as cost per successful pipeline run or per TB processed, tracked over time
- D. Number of clusters running
<details><summary>Réponse</summary>

**C.** Une métrique unitaire normalise le coût par la valeur produite. Ici : +80 % de coût pour ×3 de volume, soit un coût par To d'environ 0,6× : plus efficace. Sur Databricks : requête 8 (coût par run réussi) ou coût par To traité.
- A : le coût total augmente avec l'activité, sans rien dire de l'efficacité.
- B : la couverture mesure l'optimisation du tarif, pas l'efficacité de l'usage.
- D : compter les ressources ne relie pas le coût à la valeur.
</details>

**Q7.** *(Azure)* You must deliver FOCUS-formatted cost data for 40 subscriptions grouped under a management group, on an Enterprise Agreement. What should you configure?
- A. A Cost and usage details (FOCUS) export at the management group scope
- B. A Cost and usage details (FOCUS) export at the EA billing account (enrollment) scope, or one export per subscription
- C. An amortized cost export at the management group scope, then rename the columns to FOCUS
- D. A tag inheritance rule, which produces FOCUS files automatically
<details><summary>Réponse</summary>

**B.** Le dataset FOCUS n'est **pas supporté au scope management group**. Il l'est aux scopes enrollment, department, enrollment account, subscription et RG.
- A : scope non supporté pour FOCUS.
- C : au scope MG, les exports ne gèrent que le type usage, sans amortized ; renommer les colonnes ne produit pas un vrai FOCUS.
- D : la tag inheritance enrichit les lignes de coût, elle ne produit aucun export.
</details>

**Q8.** *(Databricks)* Analysts use serverless notebooks and serverless jobs. The `team` custom tag is enforced through compute policies, yet serverless usage in `system.billing.usage` has no `team` tag. What should the admin do?
- A. Add `custom_tags.team` as a fixed value in every compute policy
- B. Create serverless usage policies containing the `team` tag, grant users the User role, and set the policy on existing jobs and notebooks
- C. Enable tag inheritance in Azure Cost Management
- D. Rerun the past jobs so that the tags are written retroactively
<details><summary>Réponse</summary>

**B.** Les compute policies ne gouvernent que le compute classic. Le serverless s'attribue avec les **serverless usage policies** (Public Preview), dont les tags arrivent dans `custom_tags` et dans les lignes de facturation Azure. Les assets existants doivent être mis à jour à la main.
- A : sans effet sur le serverless.
- C : la tag inheritance Azure porte sur les tags de subscription / RG des lignes Azure, pas sur les tags Databricks dans `system.billing.usage`.
- D : les tags ne sont jamais rétroactifs ; relancer double la dépense.
</details>

**Q9.** *(Databricks)* A FinOps engineer queries `system.billing.usage` for rows where `usage_metadata.job_id IS NOT NULL AND sku_name LIKE '%ALL_PURPOSE%'` to find production jobs running on all-purpose clusters. The query returns nothing, but such jobs exist. Why, and what works?
- A. The SKU name is wrong; use `LIKE '%INTERACTIVE%'`
- B. `job_id` is not populated for jobs on all-purpose compute; explode `compute_ids` from `system.lakeflow.job_task_run_timeline` and join `system.compute.clusters` where `cluster_source` is `UI` or `API`
- C. Billing records for all-purpose compute are only in the Azure invoice
- D. The retention of the usage table is 30 days
<details><summary>Réponse</summary>

**B.** Dans `usage`, `job_id` et `job_run_id` ne sont renseignés que pour job compute et serverless. Les tâches d'un job gardent les IDs de compute dans `job_task_run_timeline.compute_ids`. Un cluster créé par l'UI ou l'API est un all-purpose. C'est la requête officielle (n° 7 de la fiche Tables système).
- A : `INTERACTIVE` est un `billing_origin_product` du serverless interactif, pas un filtre pour l'all-purpose classic.
- C : les DBU all-purpose sont bien dans `usage` (`billing_origin_product = 'ALL_PURPOSE'`), simplement sans `job_id`.
- D : `system.billing.usage` a une rétention illimitée.
</details>

**Q10.** *(Azure + Databricks)* A team plans to buy a 3-year Azure Databricks pre-purchase sized to 100% of last year's DBU consumption, expecting it to also cover the cluster VMs and to be able to exchange it if they migrate workloads to serverless. What is correct?
- A. The plan covers DBUs and VMs, and can be exchanged within 12 months
- B. The plan covers DBUs only (all workloads and tiers, serverless included), and it cannot be cancelled or exchanged; size it to the expected stable baseline after optimization
- C. The plan covers VMs only; DBUs need a savings plan
- D. The plan expires hourly like a VM reservation, so it should be sized to the minimum hourly usage
<details><summary>Réponse</summary>

**B.** Le DBCU est un pool de DBU prépayées, décompté au ratio du prix catalogue de chaque workload et tier. Il ne couvre ni compute, ni stockage, ni réseau, et **« all purchases are final »**. Comme il couvre tous les tiers, passer au serverless reste couvert, mais il faut le dimensionner sur la base stable **après** optimisation.
- A : les VM ne sont pas couvertes, et aucun échange n'est possible.
- C : c'est l'inverse. Les savings plans ne couvrent pas les DBU.
- D : contrairement aux VM, les DBCU n'expirent pas à l'heure ; ils restent utilisables pendant toute la durée.
</details>

## Auto-test
1. Pourquoi le coût d'un job classic calculé avec `system.billing.usage` × `list_prices` est-il sous-estimé, ou en tout cas différent de la facture ?
<details><summary>Réponse</summary>Il ne compte que les DBU au prix catalogue. Les VM, disques et réseau Azure sont facturés à part, et les remises négociées, le DBCU et les crédits ne sont pas pris en compte. Même `system.billing.cost` (Beta) n'affiche que le list cost sur Azure.</details>

2. Quel champ indique si une ligne d'usage est serverless, et quand vaut-il NULL ?
<details><summary>Réponse</summary><code>product_features.is_serverless</code>. Il vaut NULL quand le produit n'offre pas le choix entre serverless et classic. Alternative : <code>sku_name LIKE '%SERVERLESS%'</code>.</details>

3. Un notebook d'exploration reste allumé tout le week-end. Quel contrôle préventif ?
<details><summary>Réponse</summary>Une compute policy avec <code>autotermination_minutes</code> borné (par exemple <code>range</code> de 10 à 60, ou <code>fixed</code> + <code>hidden</code>), associée à des custom tags obligatoires. Sur du serverless, le problème ne se pose pas de la même façon : l'arrêt est automatique.</details>

4. Quel dataset d'export Azure combine coûts réels et amortis dans un format multi-cloud, et où ne peut-on pas le créer ?
<details><summary>Réponse</summary><b>Cost and usage details (FOCUS)</b> (version 1.2-preview la plus récente). Impossible au scope management group et pour les abonnements MOSA (pay-as-you-go).</details>

5. Un pipeline streaming tourne 24/7 alors que le métier lit les données une fois par jour. Levier ?
<details><summary>Réponse</summary>Passer à un trigger <code>AvailableNow</code> planifié (batch incrémental) sur job compute ou serverless jobs (mode <code>STANDARD</code> si le délai de démarrage est acceptable), et arrêter le cluster permanent.</details>

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/ — liste des tables système, statuts, rétention, accès
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/billing — schéma de `system.billing.usage`, `usage_policy_id`, `budget_policy_id` déprécié, `job_id` absent sur all-purpose
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/pricing — `system.billing.list_prices`
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/cost — `system.billing.cost` (Beta), list cost seulement sur Azure
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/attributed-cost — `system.billing.attributed_cost` (Beta)
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/jobs-cost — requêtes officielles de coût des jobs
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/jobs — `compute_ids`, jobs sur all-purpose
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/serverless-billing — suivi du coût serverless, alertes
- https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/warehouses — `system.compute.warehouses`
- https://learn.microsoft.com/en-us/azure/databricks/admin/usage/budget-policies — serverless usage policies
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/budgets — budgets Databricks
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/usage — usage dashboards (v2.0 Preview, `account_prices`)
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/usage-detail-tags — tags par défaut, propagation, pools, limites
- https://learn.microsoft.com/en-us/azure/databricks/admin/clusters/policy-definition — attributs et types des compute policies
- https://learn.microsoft.com/en-us/azure/databricks/compute/configure — spot, Photon par défaut, autoscaling
- https://learn.microsoft.com/en-us/azure/databricks/compute/clusters-manage — auto-termination de 10 à 43 200 min
- https://docs.databricks.com/aws/en/compute/photon — taux de DBU propre à Photon
- https://docs.databricks.com/aws/en/admin/system-tables/pricing — `pricing.default`, `effective_list`
- https://learn.microsoft.com/en-us/azure/databricks/compute/sql-warehouse/create — taille par défaut, auto stop
- https://learn.microsoft.com/en-us/azure/databricks/resources/pricing — SKU serverless, DBU/h des warehouses, multiplicateurs
- https://learn.microsoft.com/en-us/azure/databricks/lakehouse-architecture/cost-optimization/best-practices — bonnes pratiques de coût
- https://learn.microsoft.com/en-us/azure/databricks/sql/user/alerts/ — SQL alerts
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-improved-exports — exports, FOCUS, partitionnement, historique
- https://learn.microsoft.com/en-us/azure/cost-management-billing/dataset-schema/schema-index — version FOCUS 1.2-preview, datasets 2026-10-01
- https://learn.microsoft.com/en-us/azure/cost-management-billing/understand/analyze-unexpected-charges — détection d'anomalies et alertes
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/allocate-costs — cost allocation rules
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/enable-tag-inheritance — tag inheritance
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets — budgets Azure
- https://learn.microsoft.com/en-us/azure/advisor/advisor-cost-recommendations — règles de rightsizing d'Advisor
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/exchange-and-refund-azure-reservations — échanges (1er février 2027) et remboursements
- https://learn.microsoft.com/en-us/azure/cost-management-billing/savings-plan/savings-plan-compute-overview — savings plans compute et databases
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepay-databricks-reserved-capacity — pré-achat DBCU
- https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/understand-vm-reservation-charges — remise de reservation sur toute VM `Microsoft.Compute`, pas de reservation spot
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/reservation-discount-databricks — application de la remise DBCU
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-policies — Azure Policy intégrées pour les tags
- https://learn.microsoft.com/en-us/azure/carbon-optimization/overview — Carbon optimization, retrait de l'EID
- https://learn.microsoft.com/en-us/cloud-computing/finops/toolkit/finops-toolkit-overview — composants du FinOps toolkit
- https://learn.microsoft.com/en-us/cloud-computing/finops/toolkit/hubs/finops-hubs-overview — FinOps hubs
- https://learn.microsoft.com/en-us/azure/well-architected/service-guides/azure-databricks — WAF Azure Databricks (DBCU)
- https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/provisioned-throughput — provisioned throughput (PTU/heure, reservations 1 mois ou 1 an, spillover)
