# Fiche de synthèse — DP-750 Azure Databricks Data Engineer Associate (à relire à J-2)

> Le condensé des 6 [fiches topics](README.md#fiches-par-topic). Les bases Databricks sont supposées acquises (voir les fiches de synthèse du [DE Associate](../01-databricks-de-associate/fiche-synthese.md) et du [DE Pro](../02-databricks-de-professional/fiche-synthese.md)) : ici, seulement l'écart DP-750, c'est-à-dire l'intégration Azure et le vocabulaire Microsoft.
> À relire avec ta fiche d'erreurs ([suivi.md](suivi.md)). Les mots-clés restent en anglais : ce sont ceux des énoncés.

## Les principes en une page

| Topic | Le principe en une phrase | L'image à retenir |
|---|---|---|
| [01 — Environnement, compute et objets UC](topics/01-environnement-compute-uc.md) (15–20 %) | Choisir le compute le plus géré qui satisfait la contrainte, ranger les données dans des catalogues UC qui isolent environnements et domaines sur ADLS Gen2, et les rendre trouvables (foreign catalogs, Genie One) sans contourner les grants. | Un immeuble de bureaux : salles de réunion = compute (serverless = salle réservée par l'accueil, classique = salle que tu meubles avec tes VM), étages et badges = catalogues et binding, passerelle = foreign catalog, hôte d'accueil = Genie One. |
| [02 — Sécurité et gouvernance](topics/02-securite-gouvernance.md) (15–20 %) | Privilèges UC à des groupes, affinés par filtres, masques et ABAC ; Azure branché par des identités sans secret ; tout documenté et tracé ; partage externe réduit au strict nécessaire. | Un immeuble : badges = privilèges, stores = row filters et column masks, étiquettes de couleur = governed tags, gardien du local technique = Access Connector, coffre = Key Vault, registre = audit, guichet de colis = Delta Sharing. |
| [03 — Modélisation et ingestion](topics/03-modelisation-ingestion.md) (30–35 % avec 04) | Partir des exigences (volume, fraîcheur, source, consommateurs), puis choisir dans l'ordre l'extraction, l'outil le plus managé, le format et le type de table, le layout et la façon de garder l'historique. | Un entrepôt logistique : camions (ADF, Event Hubs, Lakeflow Connect) au quai (ADLS, bronze), cariste qui ne traite jamais deux fois un colis (checkpoint), rayonnages par usage (liquid clustering), registre des mouvements (CDF, SCD 2). |
| [04 — Transformation et qualité](topics/04-transformation-qualite.md) (30–35 % avec 03) | Mesurer (profil), corriger (types, doublons, manquants), transformer, charger (merge, insert, append), et placer des règles au bon endroit pour décider de ce qui passe. | Le garage : diagnostic = profil, contrôle technique = `CHECK` (un défaut refuse toute la voiture), mécanicien = expectations (warn, drop, fail), étiquette = clé primaire (informe, ne vérifie rien). |
| [05 — Pipelines, jobs et CI/CD](topics/05-pipelines-jobs-cicd.md) (30–35 % avec 06) | Un DAG de tâches idempotentes reliées par des dépendances conditionnelles, rendu résistant (retries, alertes, redémarrages), qui vit par Git, des tests et un déploiement automatisé. | La cuisine d'un restaurant : recette = pipeline, chef = Lakeflow Jobs (precedence constraints, retry, notification), carnet versionné = Git, dégustation = pyramide de tests, menu livré dans la chaîne = bundle. |
| [06 — Supervision et optimisation](topics/06-supervision-optimisation.md) (30–35 % avec 05) | Observer (Metrics, Spark UI, query profile, tables système, Log Analytics), agir au bon niveau (run, tâche, compute, table) et prévenir par le bon canal (notification du job, alerte SQL, Azure Monitor). | Une flotte de camions : tableau de bord = Metrics et Spark UI, garagiste = Repair run ou restart, entretien = `OPTIMIZE` et `VACUUM`, boîte noire = diagnostic setting, sirène = alerte Azure Monitor, facture par plaque = tags. |

## 1. Les réflexes « si la question dit X → réponds Y »

### Environnement (15–20 %) — topic 01
| La question dit… | Réponse attendue |
|---|---|
| Job planifié, minimiser l'administration et le démarrage | **Serverless jobs** |
| Init script, VM Azure précise, GPU, R ou Maven dans un job | **Job compute** classique (le serverless n'offre ni choix de VM ni init script) |
| « Shared compute », plusieurs ingénieurs sur un cluster | Mode d'accès **Standard**, policy **Shared Compute** |
| GPU, deep learning, runtime ML | All-purpose **Dedicated** + runtime ML (Standard les refuse) |
| Réduire le coût en tolérant des interruptions | Spot `SPOT_WITH_FALLBACK_AZURE`, `first_on_demand = 1` (driver on-demand) |
| JAR ou Maven refusé sur un compute Standard | **Allowlist** du metastore (`MANAGE ALLOWLIST`) |
| Données RH lisibles depuis le seul workspace RH | Catalogue dédié + **binding `ISOLATED`** + managed location propre |
| Lire Azure SQL sans copier / un Lakehouse Fabric | `CREATE CONNECTION ... TYPE sqlserver` + foreign catalog / **catalog federation OneLake** (DBR 18.0+, Standard) |
| Vue matérialisée, Genie Agent ou fédération sur un warehouse | Warehouse **pro ou serverless**, jamais classic |
| Toutes les conversations Genie One doivent connaître le vocabulaire maison | **`/Workspace/.genie_workspace_instructions.md`** partagé en CAN VIEW |

### Sécurité et gouvernance (15–20 %) — topic 02
| La question dit… | Réponse attendue |
|---|---|
| Un groupe d'analystes doit lire une table | `USE CATALOG` + `USE SCHEMA` + `SELECT` à un **groupe de compte** |
| Un job doit écrire sans dépendre d'une personne | Grants au **service principal** (application ID), job en *run as* SP |
| Chaque région ne voit que ses lignes / e-mail masqué sauf RH | **Row filter** / **column mask** |
| Masquer les PII de tout un catalogue, tables futures comprises | **ABAC** : governed tag + `CREATE POLICY ... MATCH COLUMNS has_tag_value(...)` |
| Lire un mot de passe stocké dans Key Vault | Secret scope **Azure Key Vault-backed** (vault en *Vault access policy*) + `dbutils.secrets.get` |
| Pipeline CI/CD qui déploie sur Databricks | **Service principal** + **OAuth M2M** ou workload identity federation, pas de PAT |
| UC doit lire ADLS Gen2 sans secret | **Access Connector** + *Storage Blob Data Contributor* + storage credential + external location |
| Appeler un autre service Azure depuis Python | **Service credential** UC (DBR 16.2+) |
| Logs d'audit vers Sentinel ou Log Analytics | **Diagnostic settings** du workspace (Premium), catégorie `unityCatalog` |
| Prouver qui a lu une table partagée | **`system.access.audit`** (pas dans les diagnostic settings) |
| Partenaire Power BI hors Databricks, pas de secret longue durée | Delta Sharing **D2O + OIDC federation** (Entra ID) |
| Partager une table qui porte un row filter | Impossible : **vue dynamique** avec `CURRENT_RECIPIENT()` |

### Prepare and process data (30–35 %) — topics 03 et 04
| La question dit… | Réponse attendue |
|---|---|
| Les deletes de la source doivent arriver dans le lakehouse | **CDC** (Lakeflow Connect, ou CDF + AUTO CDC) ; jamais un incrémental par `updated_at` |
| Base on-premises sans connectivité directe, ADF déjà là | ADF Copy sur **self-hosted IR** → ADLS Gen2 → **Auto Loader** |
| Salesforce, Dynamics 365, ServiceNow, minimum de maintenance | **Lakeflow Connect** (le plus managé d'abord) |
| Lire Event Hubs / sans aucun secret | Connecteur **Kafka** sur `:9093` / **service credential** (DBR 16.1+) |
| Trino et Snowflake doivent lire **et écrire** les tables | Table **Iceberg managée** ; sinon Delta |
| Table de 300 Go filtrée sur deux colonnes | **Liquid clustering** (pas de partition sous 1 To) |
| Analyse « au moment de la vente » / corriger une faute | **SCD 2** (clé de substitution) / **SCD 1** |
| Audit de chaque changement sur des années | **CDF** + table d'historique persistée |
| Montant financier / `INT` qui va déborder | `DECIMAL(p,s)` / **type widening** puis `ALTER COLUMN ... TYPE BIGINT` |
| Rejeter tout le lot / écarter seulement les lignes invalides | `CHECK` ou `NOT NULL` / `ON VIOLATION DROP ROW` (`expect_or_drop`) |
| Garantir l'unicité d'une clé | `GROUP BY ... HAVING count(*) > 1` ou MV de validation + `expect_or_fail` |
| Faits dont la dimension n'existe pas | `LEFT ANTI JOIN` (jamais `NOT IN` avec des NULL) |
| Rechargement quotidien rejouable | `MERGE` sur la clé ou `REPLACE WHERE`, jamais `INSERT INTO` |

### Deploy and maintain (30–35 %) — topics 05 et 06
| La question dit… | Réponse attendue |
|---|---|
| La transformation démarre après l'ingestion (precedence constraint) | `depends_on` + Run if **All succeeded** |
| Une tâche de nettoyage tourne quoi qu'il arrive | Run if **All done** (ADF : Upon Completion) |
| Faire échouer la tâche si un contrôle échoue | **`raise`** (`dbutils.notebook.exit()` laisse la tâche Succeeded) |
| Pipeline lancé à la main, pas relancé après l'erreur | Le lancer par un **job** ou l'API : seuls ces runs ont retries et restart |
| Prévenir l'astreinte sur Teams une seule fois après les retries | Destination système Teams + **Mute until the last retry** |
| Azure DevOps, même tenant | Jeton **Entra ID** automatique ; PAT seulement en cross-tenant |
| Déployer dev, staging, prod depuis Azure DevOps | **Bundle** + CLI dans `AzureCLI@2`, service connection en **workload identity federation** |
| Pas de CLI, créer ou remplacer le job par HTTP | Jeton Entra ID + `jobs/create` ou **`jobs/reset`** (API 2.2) |
| ADF doit lancer un job Databricks serverless existant | Activité ADF **Job** (`jobId`, `jobParameters`) |
| Une tâche sur cinq a échoué / job mono-tâche en échec | **Repair run** / **Run now** |
| Coût total d'un cluster, VM comprises | **Cost analysis** groupé par tag |
| Un nœud chargé, Max ≫ médiane | **Skew** : AQE, broadcast, salting ; pas un restart |
| Capacité ADLS qui grossit, tables externes | `VACUUM` planifié (PO ne couvre que le managé) ; vérifier le **soft delete** |
| Alerte Azure Monitor à chaque job en échec | **Log search alert** stateless sur `DatabricksJobs` + action group |
| Condition sur une table (KPI, lignes rejetées) | **Alerte SQL** Databricks, pas Azure Monitor |

## Vocabulaire Microsoft ↔ Databricks

Les énoncés emploient les termes Microsoft. Traduis-les avant de lire les réponses.

| Terme Microsoft (programme ou énoncé) | Côté Databricks | Topic |
|---|---|---|
| *shared compute* | Mode d'accès **Standard** (ex-Shared) ; la policy par défaut garde le nom *Shared Compute* | [01](topics/01-environnement-compute-uc.md) |
| *warehouse* | **SQL warehouse** (classic, pro, serverless) | [01](topics/01-environnement-compute-uc.md) |
| *classic compute* | All-purpose ou job compute, VM dans l'abonnement Azure | [01](topics/01-environnement-compute-uc.md) |
| *Lakeflow Spark Declarative Pipelines* | Ex-**DLT** (Delta Live Tables) | [03](topics/03-modelisation-ingestion.md), [05](topics/05-pipelines-jobs-cicd.md) |
| *Declarative Automation Bundles* | Ex-**Databricks Asset Bundles** (DABs) | [README](README.md), [05](topics/05-pipelines-jobs-cicd.md) |
| *precedence constraints* (SSIS, ADF) | **`depends_on`** + condition **Run if** | [05](topics/05-pipelines-jobs-cicd.md) |
| Upon Success / Upon Failure / Upon Completion (ADF) | `ALL_SUCCESS` / `AT_LEAST_ONE_FAILED` / `ALL_DONE` | [05](topics/05-pipelines-jobs-cicd.md) |
| *Genie One* / *Genie Agents* | Ex-**Databricks One** / ex-**Genie Spaces** ; Genie Code = assistant des développeurs | [01](topics/01-environnement-compute-uc.md) |
| *Delta Sharing* (programme) | **OpenSharing** dans la doc learn.microsoft.com ; mêmes objets SQL (`SHARE`, `RECIPIENT`) | [02](topics/02-securite-gouvernance.md) |
| *managed identity* | **Access Connector for Azure Databricks** → storage credential ou service credential | [02](topics/02-securite-gouvernance.md) |
| ABAC Azure RBAC / tags de ressources Azure | ≠ **policies ABAC UC** / ≠ **tags UC** ; Azure Policy ne gouverne pas les objets UC | [02](topics/02-securite-gouvernance.md) |
| Namespace / event hub (Event Hubs) | Cluster Kafka / **topic** Kafka | [03](topics/03-modelisation-ingestion.md) |
| *temporal (history) table* | CDF + `table_changes()`, time travel, table d'audit persistée | [03](topics/03-modelisation-ingestion.md) |
| Assert *Expect true / unique / exists* (ADF) | `CHECK` ou expectation / `GROUP BY ... HAVING` / `LEFT ANTI JOIN` | [04](topics/04-transformation-qualite.md) |
| *Allow schema drift* (ADF) | Auto Loader `addNewColumns`, `mergeSchema` | [04](topics/04-transformation-qualite.md) |
| *Rerun from failed activity* (ADF) | Relance **tout** le job ; pour une seule tâche : **Repair run** | [06](topics/06-supervision-optimisation.md) |
| Log Analytics (tables `Databricks*`) | Rempli par un **diagnostic setting** ; Databricks recommande plutôt `system.access.audit` | [06](topics/06-supervision-optimisation.md) |

## Carte des chiffres

Tous les « Chiffres à connaître » des topics, sans doublon, triés par thème. Le topic indique où le chiffre est expliqué.

| Chiffre | Ce que c'est | Topic |
|---|---|---|
| **Examen** | | |
| 120 min / 700 sur 1000 | Durée / score de réussite (nombre de questions non publié) | [README](README.md) |
| 15–20 / 15–20 / 30–35 / 30–35 % | Poids des 4 domaines : environnement, sécurité, *prepare and process*, *deploy and maintain* | [README](README.md) |
| 24 h | Repassage possible après le 1er échec ; report gratuit jusqu'à 24 h avant | [README](README.md), [checklist](checklist-examen.md) |
| 1 an | Validité ; renouvellement gratuit, évaluation ouverte 6 mois avant | [README](README.md) |
| **Compute** | | |
| 10 à 43 200 min | Plage d'auto termination (`0` = désactivé ; 43 200 min = 30 jours) | [01](topics/01-environnement-compute-uc.md), [06](topics/06-supervision-optimisation.md) |
| 30 jours / 100 | Conservation de la configuration d'un compute terminé / computes épinglables | [01](topics/01-environnement-compute-uc.md), [06](topics/06-supervision-optimisation.md) |
| 40 s / 150 s | Sous-utilisation avant réduction de l'autoscaling optimisé : job / all-purpose | [01](topics/01-environnement-compute-uc.md), [06](topics/06-supervision-optimisation.md) |
| 5 To | Disque local maximal par VM (autoscaling local storage) | [01](topics/01-environnement-compute-uc.md), [06](topics/06-supervision-optimisation.md) |
| 2 h | Installation de bibliothèque au-delà de laquelle elle échoue | [01](topics/01-environnement-compute-uc.md) |
| **Coûts et consommation** | | |
| 30 j | Historique de l'onglet Metrics d'un compute classique | [06](topics/06-supervision-optimisation.md) |
| 50 / 1 h | Tags max par ressource Azure / propagation d'un tag de workspace | [06](topics/06-supervision-optimisation.md) |
| 4 | Seuils d'un budget Databricks (délai de notification jusqu'à 24 h) | [06](topics/06-supervision-optimisation.md) |
| 1 ou 3 ans | Durée d'un préachat DBCU (DBU seulement, ni annulable ni échangeable) | [06](topics/06-supervision-optimisation.md) |
| **Unity Catalog et Genie One** | | |
| 255 | Longueur max d'un nom UC (stocké en minuscules) | [01](topics/01-environnement-compute-uc.md) |
| 3 à 10 | Catalogues recommandés par metastore | [01](topics/01-environnement-compute-uc.md) |
| 20 000 | Requêtes/s par défaut d'un compte ADLS ; caractères max du fichier d'instructions Genie One | [01](topics/01-environnement-compute-uc.md) |
| 30 s | Délai d'application du fichier d'instructions Genie One | [01](topics/01-environnement-compute-uc.md) |
| 50 / 100 / 200 | Tables, instructions, snippets d'un Genie Agent | [01](topics/01-environnement-compute-uc.md) |
| **Secrets et identités** | | |
| 128 Ko / 1 000 | Taille max d'un secret / secrets par scope | [02](topics/02-securite-gouvernance.md) |
| 60 à 90 min | Durée d'un jeton Entra ID d'un service principal | [02](topics/02-securite-gouvernance.md) |
| 14 j / 365 j | Durée par défaut / maximale d'un secret OAuth de SP (annoncée au 15 mars 2027, à vérifier) | [02](topics/02-securite-gouvernance.md) |
| `2ff814a6-…` | Identifiant de ressource Azure Databricks pour demander un jeton Entra ID | [02](topics/02-securite-gouvernance.md), [05](topics/05-pipelines-jobs-cicd.md) |
| **Rétention, lineage, audit et logs** | | |
| 7 jours | `delta.deletedFileRetentionDuration` (rétention de `VACUUM`) et fenêtre d'`UNDROP` | [01](topics/01-environnement-compute-uc.md), [02](topics/02-securite-gouvernance.md), [03](topics/03-modelisation-ingestion.md), [06](topics/06-supervision-optimisation.md) |
| 30 jours | `delta.logRetentionDuration` (prérequis de `VACUUM LITE`) ; fenêtre de l'onglet Insights | [02](topics/02-securite-gouvernance.md), [03](topics/03-modelisation-ingestion.md), [06](topics/06-supervision-optimisation.md) |
| 395 jours | Rétention par défaut des tables système (réglable de 30 à 3 650) | [02](topics/02-securite-gouvernance.md) |
| 15 min | Latence typique des diagnostic settings, sans garantie | [02](topics/02-securite-gouvernance.md), [06](topics/06-supervision-optimisation.md) |
| 100 Ko | Troncature de `RequestParams` | [02](topics/02-securite-gouvernance.md), [06](topics/06-supervision-optimisation.md) |
| 60 j / 45 j | Event log du compute et runs dans l'UI ou l'API / runs dans ADF | [06](topics/06-supervision-optimisation.md) |
| 5 min | Livraison de la compute log delivery (logs Spark) | [06](topics/06-supervision-optimisation.md) |
| **Delta Sharing** | | |
| 1 an / 25/02/2027 | Durée max d'un bearer token D2O / expiration forcée des anciens tokens sans expiration | [02](topics/02-securite-gouvernance.md) |
| 100 / 2 | Entrées IPv4 de l'IP access list d'un recipient / tokens actifs pendant une rotation | [02](topics/02-securite-gouvernance.md) |
| **Ingestion : Event Hubs et ADF** | | |
| 9093 | Port Kafka d'Event Hubs (pas 9092) | [03](topics/03-modelisation-ingestion.md) |
| 1 j / 7 j / 90 j | Rétention max Event Hubs : Basic / Standard / Premium et Dedicated | [03](topics/03-modelisation-ingestion.md) |
| 32 / 20 | Partitions max par event hub (Basic, Standard) / consumer groups en Standard (1 en Basic) | [03](topics/03-modelisation-ingestion.md) |
| 1 Mo/s, 1 000 évt/s | Entrée d'une throughput unit (sortie : 2 Mo/s, 4 096 évt/s) | [03](topics/03-modelisation-ingestion.md) |
| 2 Mo | `runOutput` max d'un notebook lancé par ADF | [03](topics/03-modelisation-ingestion.md), [06](topics/06-supervision-optimisation.md) |
| 1 000 | Lignes max renvoyées par une Lookup activity ADF | [03](topics/03-modelisation-ingestion.md) |
| **Modélisation, layout et maintenance Delta** | | |
| 1 To / 1 Go | Pas de partition sous 1 To ; au moins 1 Go par partition | [03](topics/03-modelisation-ingestion.md) |
| 4 | Clés de liquid clustering au maximum | [03](topics/03-modelisation-ingestion.md) |
| 32 | Colonnes avec statistiques par défaut (tables externes) | [03](topics/03-modelisation-ingestion.md) |
| 9999-12-31 | Date de fin conventionnelle d'une version SCD 2 courante | [03](topics/03-modelisation-ingestion.md) |
| 1 Go | Taille cible d'`OPTIMIZE` | [06](topics/06-supervision-optimisation.md) |
| 1–4 workers, driver 8–32 cœurs | Compute recommandé pour `VACUUM` ; à agrandir au-delà de 10 000 fichiers ou 30 min | [06](topics/06-supervision-optimisation.md) |
| 11 nov. 2024 | Predictive Optimization activée par défaut pour les comptes créés depuis | [02](topics/02-securite-gouvernance.md), [06](topics/06-supervision-optimisation.md) |
| **Profil, types et qualité** | | |
| ~5 % / 0,01 % / 0,0001 % | Erreur de `summarize` : distincts par défaut / histogrammes et percentiles par défaut / avec `precise=True` | [04](topics/04-transformation-qualite.md) |
| 10 000 lignes / 2 Mo | Troncature du résultat d'un `display` | [04](topics/04-transformation-qualite.md) |
| 38 / (10,0) | Précision max d'un `DECIMAL` / type `DECIMAL` par défaut | [04](topics/04-transformation-qualite.md) |
| 3 | Actions d'une expectation (warn, drop, fail ; fail sans métriques) ; protocole écrivain minimal après ajout d'une contrainte | [04](topics/04-transformation-qualite.md) |
| 12/11/2027 | Fin de la maintenance des fonctions de gouvernance de Purview | [04](topics/04-transformation-qualite.md) |
| **Jobs, pipelines et CI/CD** | | |
| 6 | Conditions Run if (ADF n'en a que 4) | [05](topics/05-pipelines-jobs-cicd.md) |
| 0 | Retries par défaut d'une tâche classique (sauf serverless et job continu) | [05](topics/05-pipelines-jobs-cicd.md) |
| 3 | Destinations système par type d'événement ; retries max d'une tâche *On failure* dans un job continu à une tâche | [05](topics/05-pipelines-jobs-cicd.md) |
| 1 / 48 h | `max_concurrent_runs` par défaut / attente max d'un run en file | [05](topics/05-pipelines-jobs-cicd.md) |
| 10 s / 10 min | Intervalle min entre deux runs planifiés / fenêtre de moyenne du streaming backlog | [05](topics/05-pipelines-jobs-cicd.md) |
| 2 / 5 | `maxFlowRetryAttempts` / `numUpdateRetryAttempts` (pipeline triggered) | [05](topics/05-pipelines-jobs-cicd.md) |
| 2 h | Réutilisation du cluster d'un pipeline lancé à la main | [05](topics/05-pipelines-jobs-cicd.md) |
| 30 jours | Durée max d'un `dbutils.notebook.run()` | [05](topics/05-pipelines-jobs-cicd.md) |
| 1 Go / 20 000 / 10 | Branche d'un Git folder / assets max conseillés / credentials Git par utilisateur | [05](topics/05-pipelines-jobs-cicd.md) |
| 10 Mo / 1 000 | Contenu max d'un `workspace/import` / tâches max d'un `jobs/create` | [05](topics/05-pipelines-jobs-cicd.md) |
| CLI 1.20.0 | Retrait du moteur Terraform des bundles (oct. 2026) | [05](topics/05-pipelines-jobs-cicd.md) |
| 2 tâches | Minimum pour un Repair run | [06](topics/06-supervision-optimisation.md) |
| 20 min | Attente par défaut de `run-now`, `cancel-run`, `repair-run` en CLI | [06](topics/06-supervision-optimisation.md) |
| **Alertes Azure Monitor** | | |
| 1 min à 24 h / 2 j | Fréquence d'une log search alert / données lues au plus | [06](topics/06-supervision-optimisation.md) |
| 6 / Sev0 à Sev4 | Dimensions max / sévérités (défaut CLI : 2) | [06](topics/06-supervision-optimisation.md) |
| **Versions de runtime** | | |
| DBR 9.1 LTS / 10.4 LTS | Photon coché par défaut dans l'interface et Data Profile du notebook / paramètre `precise` | [01](topics/01-environnement-compute-uc.md), [04](topics/04-transformation-qualite.md) |
| DBR 12.2 LTS | `UNPIVOT` ; `WHEN NOT MATCHED BY SOURCE` | [04](topics/04-transformation-qualite.md) |
| DBR 13.3 LTS | Query federation ; liquid clustering recommandé pour les nouvelles tables | [01](topics/01-environnement-compute-uc.md), [03](topics/03-modelisation-ingestion.md) |
| DBR 15.2 / 15.3 | PK et FK GA / clause `WITH SCHEMA` des vues | [04](topics/04-transformation-qualite.md) |
| DBR 15.4 LTS | Type widening ; `MERGE WITH SCHEMA EVOLUTION` | [04](topics/04-transformation-qualite.md) |
| DBR 16.0 | `OPTIMIZE ... FULL` | [06](topics/06-supervision-optimisation.md) |
| DBR 16.1 | Service credential pour Kafka et Event Hubs ; collations ; `COMMENT ON COLUMN` | [02](topics/02-securite-gouvernance.md), [03](topics/03-modelisation-ingestion.md), [04](topics/04-transformation-qualite.md) |
| DBR 16.2 | Service credentials en Python ; `WITH HISTORY` par défaut au partage | [02](topics/02-securite-gouvernance.md) |
| DBR 16.4 | Lecture d'une table sous ABAC (hors serverless) ; `VACUUM LITE` (16.4 LTS) | [02](topics/02-securite-gouvernance.md), [06](topics/06-supervision-optimisation.md) |
| DBR 17.3 LTS | `ALTER TABLE ... SET MANAGED` | [01](topics/01-environnement-compute-uc.md) |
| DBR 18.0 / 18 LTS | Fédération OneLake / type `TIME` (Beta) | [01](topics/01-environnement-compute-uc.md), [04](topics/04-transformation-qualite.md) |
| DBR 18.1 / 18.2 | `INSERT WITH SCHEMA EVOLUTION` / `UNIQUE` en Public Preview | [04](topics/04-transformation-qualite.md) |

## Retraits et renommages

Table unique pour la certification : les autres fichiers y renvoient. Une réponse juste en 2024 peut être un distracteur aujourd'hui.

| Ancien nom ou ancienne pratique | Nouveau nom ou statut | Topic |
|---|---|---|
| DLT (Delta Live Tables) | **Lakeflow Spark Declarative Pipelines** | [03](topics/03-modelisation-ingestion.md), [README](README.md) |
| Databricks Asset Bundles (DABs) | **Declarative Automation Bundles** | [README](README.md), [05](topics/05-pipelines-jobs-cicd.md) |
| Moteur Terraform des bundles | Retiré en CLI 1.20.0 | [05](topics/05-pipelines-jobs-cicd.md) |
| Delta Sharing | **OpenSharing** dans la doc ; le programme garde « Delta Sharing », c'est le même produit | [02](topics/02-securite-gouvernance.md) |
| Mode d'accès Shared | Mode **Standard** (le programme dit *shared compute*) | [01](topics/01-environnement-compute-uc.md) |
| Databricks One / Genie Spaces | **Genie One** / **Genie Agents** | [01](topics/01-environnement-compute-uc.md) |
| Plan Standard d'Azure Databricks | Plus de création depuis le 1er avril 2026, migration vers Premium à partir du 1er octobre 2026 | [01](topics/01-environnement-compute-uc.md) |
| DBFS comme source de bibliothèques | Déprécié, désactivé par défaut depuis DBR 15.1 : volumes UC ou workspace files | [01](topics/01-environnement-compute-uc.md) |
| Clé de compte, mount, config Spark OAuth avec secret de SP | Pattern legacy : **external location** adossée à l'Access Connector | [02](topics/02-securite-gouvernance.md) |
| Tokens D2O sans expiration | Expiration forcée le **25/02/2027** ; 1 an max | [02](topics/02-securite-gouvernance.md) |
| `VACUUM ... RETAIN n HOURS` | Absent de la syntaxe documentée : la rétention se règle par propriété de table | [02](topics/02-securite-gouvernance.md), [06](topics/06-supervision-optimisation.md) |
| Z-order et partitionnement par défaut | **Liquid clustering** (`CLUSTER BY`, puis `OPTIMIZE FULL` pour migrer) | [03](topics/03-modelisation-ingestion.md) |
| Bibliothèque `azure-eventhubs-spark` (`format("eventhubs")`) | **Connecteur Kafka** sur l'endpoint Event Hubs (seul possible dans un pipeline) | [03](topics/03-modelisation-ingestion.md) |
| Trigger `once` | Déprécié : `availableNow` | [03](topics/03-modelisation-ingestion.md) |
| `autoMerge` de session | Legacy : évolution par opération (`mergeSchema`, `WITH SCHEMA EVOLUTION`) | [04](topics/04-transformation-qualite.md) |
| Gouvernance de Microsoft Purview Unified Catalog | En retrait, maintenance jusqu'au 12/11/2027 : l'outil natif Databricks est attendu | [04](topics/04-transformation-qualite.md) |

## Les 10 pièges qui coûtent le plus

1. Le mode **Standard** (*shared compute*) refuse GPU, runtime ML, R et RDD : il faut **Dedicated**.
2. Un **pool** n'est pas gratuit à l'arrêt (VM Azure facturées), et les tags d'un compute issu d'un pool n'arrivent pas sur les VM : taguer le pool.
3. Un scope **Key Vault-backed** exige un vault en *Vault access policy* (pas Azure RBAC), est en lecture seule, et donne accès à **tout** le coffre.
4. L'Access Connector a besoin de **Storage Blob Data Contributor**, pas de Contributor ; jamais de clé de compte ni de mount.
5. Un SP **Contributor** ou Owner sur la ressource workspace devient **workspace admin** à sa première connexion.
6. Un incrémental par `updated_at` ne voit pas les **deletes** : il faut du CDC.
7. Event Hubs : pas d'endpoint Kafka en **Basic**, port **9093**, `subscribe` = l'event hub, jamais `format("eventhubs")` dans un pipeline.
8. `PRIMARY KEY` n'empêche aucun doublon ; `CHECK` fait échouer **toute la transaction**.
9. `dbutils.notebook.exit()` laisse la tâche **Succeeded** (il faut `raise`) ; et il n'y a **aucun retry** par défaut, malgré la phrase « 3 retries » du module Microsoft Learn.
10. Sans **diagnostic setting** (plan Premium), Log Analytics est vide ; même avec, ni les événements Delta Sharing ni ceux du compte n'y sont : `system.access.audit`.

## Le jour J
- **120 min**, score de réussite **700/1000**, nombre de questions non publié ; QCM avec des composants interactifs possibles. Détail : [README](README.md).
- **Pearson VUE**, en ligne (OnVUE) ou en centre, avec ton compte Microsoft **personnel** (MSA). Pièce d'identité, connexion 30 min avant : voir la [checklist](checklist-examen.md).
- Les séries **oui/non** et les études de cas ne permettent plus de revenir en arrière une fois validées : vérifie avant de valider. Cette règle vient de la checklist ; les topics n'en parlent pas.
- Repère la **contrainte** : coût, sécurité, effort minimal, sans secret, outil Azure ou outil Databricks.
- Traduis le vocabulaire (*shared compute*, *warehouse*, *precedence constraints*, Declarative Pipelines, Declarative Automation Bundles), puis prends la réponse **la plus managée et sans secret**. Élimine celles qui contournent UC : clé de stockage, mount, secret en clair, une table par population.
