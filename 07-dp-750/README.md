# DP-750 — Microsoft Certified: Azure Databricks Data Engineer Associate

**Examen cible : vendredi 13 août 2027** · Préparation : 4 semaines (19 juil. → 13 août) · ~31 h

C'est le badge **Microsoft** sur Azure Databricks. Il recoupe largement le DE Associate et le DE Pro, que tu auras passés juste avant (le DE Pro le 16 juillet). Le travail porte donc sur deux choses seulement : l'**intégration Azure** (Entra, Key Vault, ADLS, Azure Data Factory, Event Hubs, Azure Monitor) et le **vocabulaire Microsoft** du programme.

## Fiche examen (guide d'étude officiel mis à jour le 15 déc. 2026, compétences au 14 janv. 2027)

| | |
|---|---|
| Examen | DP-750 : *Implementing Data Engineering Solutions Using Azure Databricks*, niveau intermédiaire |
| Durée | 120 min |
| Score de réussite | 700 / 1000 |
| Questions | Nombre non publié ; QCM, avec des composants interactifs possibles |
| Passage | Pearson VUE : en ligne surveillé (OnVUE) ou en centre |
| Compte | Inscription avec un compte Microsoft **personnel** (MSA), pas celui de l'employeur |
| Langues | Anglais, **français**, allemand, espagnol, italien, portugais (Brésil), japonais, coréen, chinois simplifié et traditionnel. Les traductions sont mises à jour environ 8 semaines après l'anglais |
| Prix | Selon le pays, non affiché sur la page (**à vérifier à l'inscription**) |
| Statut | Annoncé en **bêta** en mars 2026, disponibilité générale prévue début mai 2026. La page ne parle plus de bêta mais n'écrit pas « GA » (**à vérifier à l'inscription**) |
| Prérequis | Aucun prérequis formel. Profil attendu : Azure Databricks, Unity Catalog, SQL et Python, Git, et une familiarité avec Microsoft Entra, Azure Data Factory et Azure Monitor |
| Repassage | 24 h après le 1er échec, puis délai selon la politique de repassage Microsoft |
| Validité | 1 an, renouvellement **gratuit** par une évaluation en ligne sur Microsoft Learn (ouverte 6 mois avant l'expiration) |

⚠️ Le guide précise : « la plupart des questions portent sur des fonctionnalités GA ; l'examen peut contenir des questions sur des fonctionnalités en Preview si elles sont couramment utilisées ».
⚠️ Relis le guide d'étude deux semaines avant l'examen : Microsoft le met à jour plusieurs fois par an. Le journal des changements du 14 janv. 2027 ne signale que des changements mineurs (objets Unity Catalog, modélisation).

## Programme officiel — ce que je dois préparer

### 1. Mettre en place et configurer un environnement Azure Databricks (*Set up and configure an Azure Databricks environment*) — 15–20 %
**Choisir et configurer le compute d'un workspace**
- [ ] Choisir le type de compute : job compute, serverless, SQL warehouse (*warehouse*), compute classique, compute partagé (*shared compute*)
- [ ] Régler les performances : CPU, nombre de nœuds, autoscaling, arrêt automatique (*termination*), type de nœud, taille du cluster, pools (*pooling*)
- [ ] Régler les fonctionnalités : accélération Photon, version du runtime Databricks / de Spark, runtime machine learning
- [ ] Installer des bibliothèques sur un compute
- [ ] Configurer les permissions d'accès à un compute

**Créer et organiser les objets Unity Catalog**
- [ ] Appliquer des conventions de nommage selon le besoin : isolation, environnement de développement, partage externe
- [ ] Créer un catalogue selon le besoin
- [ ] Créer un schéma selon le besoin
- [ ] Créer des volumes selon le besoin
- [ ] Créer des tables, des vues et des vues matérialisées (*materialized views*)
- [ ] Mettre en place un catalogue étranger (*foreign catalog*) en configurant des connexions
- [ ] Exécuter des opérations DDL sur les tables managées et externes
- [ ] Configurer les instructions de **Genie One** pour la découverte des données

### 2. Sécuriser et gouverner les objets Unity Catalog (*Secure and govern Unity Catalog objects*) — 15–20 %
**Sécuriser les objets Unity Catalog**
- [ ] Accorder des privilèges à un principal (utilisateur, service principal ou groupe) sur les objets sécurisables
- [ ] Mettre en place le contrôle d'accès au niveau table et colonne, et la sécurité au niveau ligne (*row-level security*)
- [ ] Lire des secrets **Azure Key Vault** depuis Azure Databricks
- [ ] Authentifier l'accès aux données avec des **service principals**
- [ ] Authentifier l'accès aux ressources avec des **managed identities** (identités managées)

**Gouverner les objets Unity Catalog**
- [ ] Créer, appliquer et conserver les définitions et descriptions des tables et colonnes pour la découverte des données
- [ ] Configurer le contrôle d'accès par attributs (**ABAC**) avec des tags et des politiques
- [ ] Configurer les filtres de lignes et les masques de colonnes (*row filters*, *column masks*)
- [ ] Appliquer des politiques de rétention des données
- [ ] Mettre en place et gérer le suivi du lignage avec Catalog Explorer : propriétaire, historique, dépendances et lignage
- [ ] Configurer les journaux d'audit (*audit logging*)
- [ ] Concevoir et mettre en œuvre une stratégie sécurisée de **Delta Sharing**

### 3. Préparer et traiter les données (*Prepare and process data*) — 30–35 %
**Concevoir et mettre en œuvre la modélisation dans Unity Catalog**
- [ ] Concevoir la logique d'ingestion et la configuration des sources : type d'extraction, type de fichier
- [ ] Choisir l'outil d'ingestion : Lakeflow Connect, notebooks, **Azure Data Factory**
- [ ] Choisir la méthode de chargement : batch ou streaming
- [ ] Choisir le format de table : Parquet, Delta, CSV, JSON, Iceberg
- [ ] Concevoir et mettre en œuvre un schéma de partitionnement
- [ ] Choisir un type de dimension à évolution lente (*slowly changing dimension*, SCD)
- [ ] Choisir la granularité d'une colonne ou d'une table selon le besoin
- [ ] Concevoir et mettre en œuvre une table d'historique (*temporal table*) qui enregistre les changements dans le temps
- [ ] Concevoir et mettre en œuvre une stratégie de clustering : liquid clustering et Z-ordering
- [ ] Choisir entre table managée et table externe

**Ingérer des données dans Unity Catalog**
- [ ] Ingérer avec Lakeflow Connect, en batch et en streaming
- [ ] Ingérer avec des notebooks, en batch et en streaming
- [ ] Ingérer en SQL : `CREATE TABLE … AS` (CTAS), `CREATE OR REPLACE TABLE`, `COPY INTO`
- [ ] Ingérer un flux de capture des changements (*change data capture*, CDC)
- [ ] Ingérer avec Spark Structured Streaming
- [ ] Ingérer des données en streaming depuis **Azure Event Hubs**
- [ ] Ingérer avec Lakeflow Spark Declarative Pipelines, y compris Auto Loader

**Nettoyer, transformer et charger les données dans Unity Catalog**
- [ ] Profiler les données : statistiques descriptives et distributions
- [ ] Choisir les types de colonnes adaptés
- [ ] Repérer et traiter les doublons, les valeurs manquantes et les nulls
- [ ] Transformer : filtrer, grouper, agréger
- [ ] Transformer avec les opérateurs join, union, intersect et except
- [ ] Transformer en dénormalisant, en pivotant et en dépivotant (*pivot*, *unpivot*)
- [ ] Charger avec des opérations merge, insert et append

**Mettre en œuvre et gérer les contraintes de qualité dans Unity Catalog**
- [ ] Contrôles de validation : nullabilité, cardinalité, plages de valeurs (*range checking*)
- [ ] Contrôles de type de données
- [ ] Application du schéma (*schema enforcement*) et gestion de la dérive du schéma (*schema drift*)
- [ ] Gérer la qualité avec les **expectations** des Lakeflow Spark Declarative Pipelines

### 4. Déployer et maintenir les pipelines et les charges de travail (*Deploy and maintain data pipelines and workloads*) — 30–35 %
**Concevoir et mettre en œuvre des pipelines de données**
- [ ] Concevoir l'ordre des opérations d'un pipeline
- [ ] Choisir entre notebook et Lakeflow Spark Declarative Pipelines
- [ ] Concevoir la logique des tâches d'un Lakeflow Job
- [ ] Concevoir et mettre en œuvre la gestion des erreurs dans les pipelines, les notebooks et les jobs
- [ ] Créer un pipeline à partir d'un notebook, avec des contraintes de précédence (*precedence constraints*)
- [ ] Créer un pipeline avec Lakeflow Spark Declarative Pipelines

**Mettre en œuvre les Lakeflow Jobs**
- [ ] Créer un job : mise en place et configuration
- [ ] Configurer les déclencheurs (*triggers*)
- [ ] Planifier un job
- [ ] Configurer les alertes d'un job
- [ ] Configurer les redémarrages automatiques d'un job ou d'un pipeline

**Mettre en œuvre le cycle de développement dans Azure Databricks**
- [ ] Appliquer les bonnes pratiques de gestion de versions avec Git
- [ ] Gérer les branches, les pull requests et la résolution de conflits
- [ ] Mettre en œuvre une stratégie de tests : unitaires, d'intégration, de bout en bout, de recette (*user acceptance testing*, UAT)
- [ ] Configurer et empaqueter des **Declarative Automation Bundles**
- [ ] Déployer un bundle avec la CLI Databricks
- [ ] Déployer un bundle avec les API REST

**Surveiller, dépanner et optimiser les charges de travail**
- [ ] Surveiller et gérer la consommation des clusters pour optimiser performance et coût
- [ ] Dépanner les Lakeflow Jobs : repair, restart, stop, run
- [ ] Dépanner les jobs Spark et les notebooks : tuning des performances, goulets d'étranglement de ressources, redémarrage du cluster
- [ ] Diagnostiquer et corriger les problèmes de cache, de skew, de spill et de shuffle avec le DAG (*Directed Acyclic Graph*), la Spark UI et le query profile
- [ ] Optimiser les tables Delta en performance et en coût : `OPTIMIZE` et `VACUUM`
- [ ] Mettre en place le streaming des logs vers **Log Analytics** dans Azure Monitor
- [ ] Configurer des alertes avec **Azure Monitor**

## Vocabulaire Microsoft ↔ Databricks

Le programme emploie des termes Microsoft ou des noms récents. Les questions les reprennent tels quels.

| Terme du programme DP-750 | Ce que c'est côté Databricks |
|---|---|
| *shared compute* | Mode d'accès **Standard** (ex-*Shared*) |
| *warehouse* | **SQL warehouse** |
| *Lakeflow Spark Declarative Pipelines* | Ex-**DLT** (Delta Live Tables) |
| *Declarative Automation Bundles* | Ex-**Databricks Asset Bundles** (DABs) |
| *Genie One* | La famille Genie (chat en langage naturel sur les données) : fichier d'instructions de workspace `/Workspace/.genie_workspace_instructions.md` et Genie Agents. Voir [topic 01](topics/01-environnement-compute-uc/05-genie-one-instructions.md) |
| *precedence constraints* | Terme hérité de SSIS / ADF : les **dépendances entre tâches** et leurs conditions d'exécution |

## Ce que tu peux sauter
- Ce que le DE Associate et le DE Pro ont déjà couvert. Chaque fiche de topic le signale dans sa section « Déjà vu » : révise-le en **rappel actif** (questions flash d'abord), sans relire les fiches en entier.
- La théorie Azure générale (RBAC, Entra), acquise avec l'AZ-104. Revois seulement ce qui touche Databricks : service principals, managed identities, Key Vault, Azure Monitor.

## Ressources
- Guide d'étude : https://aka.ms/DP750-StudyGuide
- Page de la certification : https://learn.microsoft.com/credentials/certifications/implementing-data-engineering-solutions-using-azure-databricks/
- Practice assessment **gratuit** Microsoft, sur AI Skills Navigator : http://aka.ms/DP750-PA
- Exam sandbox Microsoft, pour s'entraîner à l'interface : https://aka.ms/examdemo
- Plan Microsoft Learn « Get Exam-Ready for DP-750 » : https://aka.ms/AzureDatabricks_DP750Plan
- **Workspace Azure Databricks Premium** : celui du DE Pro suffit. Il faut en plus quelques ressources Azure pour les labs (Key Vault, Event Hubs, Data Factory, Log Analytics), avec une alerte de budget
- Renouvellement : chaque année, évaluation en ligne **gratuite** sur Microsoft Learn

## Fiches par topic
Chaque fiche suit la même organisation que les autres dossiers : « Le principe », ce qu'il faut maîtriser, mind map, cheat codes, pièges, lab guidé, questions d'entraînement (en anglais, explications en français), auto-test et sources.

Chaque fiche contient aussi une section « **Déjà vu dans DE Associate, DE Pro ou AZ-104** ». Elle renvoie aux fiches détaillées des dossiers [01](../01-databricks-de-associate/README.md), [02](../02-databricks-de-professional/README.md) et [04](../04-az-104/README.md) qui couvrent déjà le sujet, pour ne réapprendre que l'écart propre au DP-750.

| Topic | Partie du programme | Poids |
|---|---|---|
| [01 — Environnement, compute et objets UC](topics/01-environnement-compute-uc.md) | Compute, objets Unity Catalog, foreign catalog, Genie One | 15–20 % |
| [02 — Sécurité et gouvernance](topics/02-securite-gouvernance.md) | Privilèges, RLS/CLS, Key Vault, service principals, managed identities, ABAC, rétention, lignage, audit, Delta Sharing | 15–20 % |
| [03 — Modélisation et ingestion](topics/03-modelisation-ingestion.md) | Outils, formats, partitionnement, SCD, historisation, clustering ; Lakeflow Connect, SQL, CDC, Structured Streaming, Event Hubs, Auto Loader, ADF | partie des 30–35 % |
| [04 — Transformation et qualité](topics/04-transformation-qualite.md) | Profilage, types, doublons et nulls, transformations, merge/insert/append, contraintes, expectations | partie des 30–35 % |
| [05 — Pipelines, jobs et CI/CD](topics/05-pipelines-jobs-cicd.md) | Conception de pipelines, gestion d'erreurs, Lakeflow Jobs, Git, tests, bundles (CLI, API REST) | partie des 30–35 % |
| [06 — Supervision et optimisation](topics/06-supervision-optimisation.md) | Consommation, repair/restart, tuning Spark, DAG/Spark UI/query profile, OPTIMIZE/VACUUM, Log Analytics et alertes Azure Monitor | partie des 30–35 % |

## Révision et entraînement
- [Examen blanc](examen-blanc.md) : à garder intact pour le **lundi 9 août**, avec corrigé et explications sourcées
- [Révision express J-1](revision-express.md) : une page à relire la veille
- [Stickers](stickers.md) : un post-it par topic, ce qu'il faut apprendre et ne pas oublier
- [Fiche de synthèse](fiche-synthese.md) : les principes, les réflexes et les pièges en une page, à relire à J-2
- [Glossaire](glossaire.md) : les termes de l'examen, avec leur équivalent Microsoft ↔ Databricks
