# Glossaire — Databricks DE Associate

Les noms en anglais tels qu'ils apparaissent à l'examen, suivis de l'ancien nom quand il a changé. Le numéro renvoie à la fiche topic où le terme est détaillé. Tous les renommages et retraits sont regroupés dans la table [Retraits et renommages](fiche-synthese.md#3-retraits-et-renommages) de la fiche de synthèse.

| Terme | Définition courte | Fiche |
|---|---|---|
| **ABAC** (attribute-based access control) | Politiques UC (`CREATE POLICY`) qui appliquent un row filter ou un column mask à tout objet portant un governed tag | 07 |
| **Access mode** | Mode d'un compute classique : *Standard* (ex-Shared, multi-utilisateurs isolés) ou *Dedicated* (ex-Single user, un utilisateur ou un groupe) | 01 |
| **AQE** (Adaptive Query Execution) | Réoptimisation pendant l'exécution : fusion de partitions, broadcast à la volée, skew des jointures | 03, 06 |
| **Auto Loader** | Source Structured Streaming `cloudFiles` qui détecte les nouveaux fichiers en stockage cloud, avec évolution du schéma | 02 |
| **availableNow** | Trigger qui traite tout ce qui est nouveau puis s'arrête (« batch déguisé en stream ») ; trigger recommandé en serverless, où seul `once` (déprécié) est aussi accepté | 02 |
| **AUTO CDC** (ex-`APPLY CHANGES`) | API des pipelines déclaratifs qui applique un flux de changements en SCD type 1 ou 2 | 03 |
| **Bronze / Silver / Gold** | Couches de l'architecture médaillon : brut → nettoyé → agrégé pour la BI | 03 |
| **Broadcast join** | Jointure où la petite table est copiée sur chaque executor, ce qui évite de redistribuer (shuffle) la grande | 03 |
| **BUNDLE_VAR_\<nom\>** | Variable d'environnement qui fournit la valeur d'une variable de bundle (typiquement un secret en CI) | 05 |
| **Checkpoint** | Emplacement où un stream enregistre sa progression et son état, pour reprendre sans doublon | 02 |
| **CLUSTER BY AUTO** | Liquid Clustering avec choix automatique des clés (nécessite Predictive Optimization) | 06 |
| **Column mask** | Fonction SQL attachée à une colonne (`ALTER COLUMN … SET MASK`) qui renvoie une valeur masquée selon l'utilisateur ; son type de retour doit être castable vers le type de la colonne (en pratique le même type) | 07 |
| **Compute plane / Control plane** | Où tournent les calculs (classic : ton compte cloud ; serverless : compte Databricks) / services de gestion hébergés par Databricks | 01 |
| **COPY INTO** | Commande SQL de chargement incrémental et idempotent de fichiers vers une table | 02 |
| **Data quality monitoring** | Surveillance serverless des tables UC : *anomaly detection* (fraîcheur, complétude, au niveau schema/catalog) et *data profiling* (ex-Lakehouse Monitoring, au niveau table) ; observe sans bloquer les écritures | 03 |
| **Data + AI Platform** (ex-Data Intelligence Platform) | Nom de la plateforme Databricks dans la doc de fin 2026 ; l'examen dit encore « Intelligence Platform » | 01 |
| **DBU** | Databricks Unit, l'unité de facturation de la consommation de calcul | 01 |
| **Declarative Automation Bundles** (ex-Databricks Asset Bundles, DABs) | Projet `databricks.yml` qui décrit jobs, pipelines et ressources, déployé par la CLI sur des targets | 05 |
| **Deletion vectors** | Marquage des lignes supprimées ou modifiées sans réécrire tout le fichier | 01 |
| **DENY** | N'existe pas en Unity Catalog (droits additifs) ; seulement dans le Hive metastore legacy. Les policies ABAC DENY (Beta) ne refusent que `MANAGE ACCESS CONTROL` | 07 |
| **Delta Lake** | Format de table open source : transaction log, ACID, time travel, schema enforcement | 01 |
| **Dynamic value reference** | Syntaxe `{{...}}` pour passer des valeurs entre tâches (`{{tasks.t.values.k}}`, `{{job.parameters.p}}`, `{{input}}`) | 04 |
| **Expectation** | Règle de qualité d'un pipeline déclaratif : warn (défaut), drop row ou fail update | 03 |
| **External location** | Objet UC qui associe un chemin de stockage cloud à une storage credential | 07 |
| **External table** | Table dont les fichiers sont à un emplacement que tu gères ; `DROP` ne supprime que les métadonnées | 07 |
| **File arrival trigger** | Lance un job quand de nouveaux fichiers arrivent dans un volume ou une external location | 04 |
| **File events / file notification** | Mode de détection d'Auto Loader par événements cloud plutôt que par listing de répertoire | 02 |
| **For each task** | Tâche qui exécute une tâche imbriquée pour chaque élément d'une liste, avec une concurrence réglable | 04 |
| **Git folders** (ex-Repos) | Dossiers du workspace synchronisés avec un dépôt Git (branches, commit, push, pull) | 05 |
| **Governed tag** | Tag contrôlé au niveau du compte, utilisé par les politiques ABAC | 07 |
| **If/else condition task** | Tâche qui oriente le DAG selon une comparaison (`==` compare des chaînes, `>` des nombres) | 04 |
| **JDBC connection** (UC) | Securable UC (`TYPE JDBCENVIRONMENT`) qui porte driver, URL et identifiants ; lecture via `option("databricks.connection", ...)` ou `remote_query`, droit `USE CONNECTION` | 02 |
| **Job compute** | Compute classique créé pour un run de job puis détruit (moins cher que l'all-purpose) | 01 |
| **Lakehouse Federation** | Interrogation de bases externes sans copier les données (via une connection UC) | 02 |
| **Lakeflow Connect** | Connecteurs d'ingestion : *managés* (SaaS, bases de données) et standard / API SQL et Spark (Auto Loader, `read_files`, Kafka…) | 02 |
| **Lakeflow Declarative Pipelines** (ex-DLT ; « Lakeflow pipelines » dans la doc de déc. 2026) | Pipelines déclaratifs de streaming tables et materialized views | 03 |
| **Lakeflow Jobs** (ex-Workflows / Jobs) | Orchestrateur de Databricks : DAG de tâches, triggers, retries | 04 |
| **Liquid Clustering** | Organisation des données par clés (`CLUSTER BY`) qui remplace le partitionnement et le ZORDER | 06 |
| **Managed table** | Table dont Unity Catalog gère les fichiers ; `DROP` les supprime (récupérable 7 jours avec `UNDROP`) | 07 |
| **Materialized view** | Résultat de requête précalculé et rafraîchi (incrémentalement si possible) | 03 |
| **Medallion architecture** | Voir Bronze / Silver / Gold | 03 |
| **Metastore** | Conteneur de plus haut niveau d'Unity Catalog, un par région | 01, 07 |
| **OpenSharing** (ex-Delta Sharing) | Partage de données entre organisations | 01, 07 |
| **Partner Connect** | Connexion en quelques clics à un partenaire (ex. Fivetran) : crée un essai et provisionne SQL warehouse, service principal et token | 02 |
| **Photon** | Moteur d'exécution vectorisé en C++ qui accélère le SQL et les DataFrames (pas les UDF ni les RDD) | 01 |
| **Predictive Optimization** | Maintenance automatique des tables UC managées (`OPTIMIZE`, `VACUUM`, `ANALYZE`, `REFRESH INDEX`), jamais de `ZORDER` | 06 |
| **Query profile** | Visualisation de l'exécution d'une requête ; remplace la Spark UI en serverless | 06 |
| **read_files** | Fonction SQL qui lit des fichiers (en batch, ou en stream avec `STREAM read_files`) | 02 |
| **read_kafka** | Fonction SQL qui lit un topic Kafka : lecture batch possible en Databricks SQL ; le streaming SQL (`STREAM read_kafka`) est limité aux Lakeflow pipelines et aux streaming tables | 02 |
| **Repair run** | Relance des tâches non réussies d'un run (et de leurs dépendantes) sans tout rejouer | 04, 06 |
| **Rescued data column** | Colonne `_rescued_data` qui recueille les données qui ne correspondent pas au schéma | 02 |
| **Row filter** | Fonction SQL attachée à une table qui filtre les lignes visibles selon l'utilisateur | 07 |
| **Run if** | Condition de dépendance d'une tâche (All succeeded, All done, …) | 04 |
| **Run as** | Identité sous laquelle un job s'exécute (par défaut le créateur/owner ; service principal recommandé en prod) | 04 |
| **Salting** | Ajout d'un suffixe aléatoire à une clé chaude pour répartir le skew, suivi d'une seconde agrégation | 06 |
| **Schema evolution / enforcement** | Accepter ou refuser les changements de schéma à l'écriture (`mergeSchema`, `schemaEvolutionMode`) | 01, 02 |
| **Serverless** | Compute géré par Databricks : démarrage en quelques secondes, sans configuration de cluster, facturé en DBU tout compris | 01 |
| **Service principal** | Identité technique d'un job ou d'une CI, référencée par son ID d'application | 05, 07 |
| **Skew** | Partition beaucoup plus grosse que les autres : une tâche très lente (examen : Max ≫ Médiane ; doc : Max ≥ 1,5 × P75) | 06 |
| **Spill** | Données écrites sur disque faute de mémoire pendant un shuffle | 06 |
| **SQL warehouse** (ex-SQL endpoint) | Compute SQL pour la BI : serverless, pro ou classic | 01 |
| **Streaming table** | Table Delta alimentée incrémentalement, chaque ligne source traitée une fois | 03 |
| **System tables** | Tables `system.*` (billing, lakeflow, access, storage…) pour l'audit, les coûts et l'historique ; coût catalogue = `system.billing.usage` × `system.billing.list_prices` sur `pricing.default` | 01, 06 |
| **Table update trigger** | Lance un job quand une ou plusieurs tables UC sont mises à jour (Any / All) | 04 |
| **Target** | Environnement d'un bundle (dev, test, prod) avec ses propres surcharges | 05 |
| **Task values** | Valeurs passées entre tâches d'un job (`dbutils.jobs.taskValues.set/get`) | 04 |
| **Time travel** | Lecture d'une version passée d'une table Delta (`VERSION AS OF`, `TIMESTAMP AS OF`) | 01 |
| **Unity Catalog** | Gouvernance unifiée : catalog.schema.objet, permissions, lignage, audit | 01, 07 |
| **UNDROP** | Récupère une table supprimée (7 jours par défaut) | 07 |
| **VACUUM** | Supprime les fichiers de données qui ne sont plus référencés, après le délai de rétention (7 jours par défaut) | 01 |
| **VARIANT** | Type semi-structuré pour stocker du JSON sans schéma fixe (`parse_json`, `variant_get`, `:`) | 02 |
| **Volume** | Objet UC qui gouverne l'accès à des fichiers (managé ou externe) | 01, 07 |
