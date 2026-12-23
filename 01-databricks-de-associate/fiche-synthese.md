# Fiche de synthèse — Databricks DE Associate (à relire à J-2)

> Rien de nouveau ici : c'est le condensé des 7 [fiches topics](README.md#fiches-par-topic). Si une ligne ne te parle pas, relis la fiche concernée.
> À relire avec ta fiche d'erreurs ([suivi.md](suivi.md)).

## Les principes en une page

| Topic | Le principe | L'image à retenir |
|---|---|---|
| [01 — Plateforme (6 %)](topics/01-platform.md#le-principe) | Les données restent dans ton stockage en Delta, Unity Catalog les gouverne, et tu loues le compute adapté à chaque usage. | Une bibliothèque : les livres (fichiers Delta) restent sur tes étagères, le bibliothécaire (UC) décide qui lit quoi, et tu loues une salle de lecture (compute) meublée (serverless) ou à aménager (classique). |
| [02 — Ingestion (21 %)](topics/02-ingestion-loading.md#le-principe) | Ingérer, c'est copier une source dans des tables Delta UC en ne traitant que le nouveau, avec l'outil le plus managé qui couvre la source. | Un carnet de livraison (checkpoint, liste des fichiers chargés, curseur) : avec le carnet, on ne livre que le nouveau ; sans carnet, on relit tout. |
| [03 — Transformation (22 %)](topics/03-transformation-modeling.md#le-principe) | Silver = typer, nettoyer et dédoublonner par clé (`row_number`) ; gold = choisir quand le calcul a lieu (view, MV, ST ou table) ; toujours vérifier la sémantique par défaut de l'opération. | Une cuisine de restaurant : on lave les légumes (silver), on assemble les plats, puis on sert à la minute (view), préparé d'avance (MV) ou au tapis roulant (ST). |
| [04 — Lakeflow Jobs (16 %)](topics/04-lakeflow-jobs.md#le-principe) | Un job est un DAG de tâches : la tâche dit quoi exécuter et où, le DAG dans quel ordre, le trigger quand démarrer. | Une chaîne de montage : les postes (tâches), le tapis (DAG, Run if), la sonnette (trigger) et le chef d'atelier qui gère les pannes (retries, timeout, alertes). |
| [05 — CI/CD (10 %)](topics/05-cicd.md#le-principe) | Le code vit dans Git ; un bundle YAML décrit jobs et pipelines ; le CLI redéploie le même commit vers chaque environnement. | Une seule recette (le bundle) cuisinée dans trois cuisines (dev, test, prod) : seuls les ingrédients locaux (variables, targets) changent. |
| [06 — Troubleshooting (10 %)](topics/06-troubleshooting-optimization.md#le-principe) | Comparer à la baseline, ouvrir le bon outil, trouver la première cause, puis corriger données, code ou config plutôt qu'ajouter des workers. | Un convoi avance à la vitesse du camion le plus lent : un stage dure autant que sa tâche la plus lente, et ajouter des camions ne répare pas celui qui est en panne. |
| [07 — Gouvernance (15 %)](topics/07-governance-security.md#le-principe) | Unity Catalog range chaque donnée sous `catalog.schema.objet` ; les GRANT sont additifs et hérités vers le bas, il n'existe pas de DENY : ce qui n'est pas accordé est refusé ; filtres et masques réduisent ensuite ce qu'on voit. | Un immeuble aux portes fermées par défaut : le badge ouvre le bâtiment (`USE CATALOG`), l'étage (`USE SCHEMA`) puis le bureau (`SELECT`) ; pas de badge « interdit », on reprend la clé (`REVOKE`) ; dans le bureau, pages retirées (row filter) ou mots floutés (column mask). |

## 1. Les réflexes « si la question dit X → réponds Y »

| La question dit… | Réponse attendue | Fiche |
|---|---|---|
| Rollback après une mauvaise ingestion, historique d'audit | Delta Lake (time travel, `RESTORE`, transaction log) | [01](topics/01-platform.md) |
| Accès gouverné, lignage, source de vérité unique | Unity Catalog | [01](topics/01-platform.md) |
| Analystes, SQL ad hoc, beaucoup d'utilisateurs simultanés, démarrage rapide | **Serverless SQL warehouse** | [01](topics/01-platform.md) |
| Job planifié qui a besoin d'un init script, d'un type d'instance, de GPU ou de Spark Submit | **Classic job compute** (sinon serverless jobs par défaut) | [01](topics/01-platform.md) |
| Coût catalogue d'un job ou d'un produit | `system.billing.usage` joint à `system.billing.list_prices`, `usage_quantity × pricing.default` (toujours sommer `usage_quantity`) | [01](topics/01-platform/05-couts.md) |
| Des milliers de fichiers dans le temps, `COPY INTO` déjà en place ou fichier précis à recharger | `COPY INTO` (idempotent) ; nouveau besoin en SQL → **streaming table** + `STREAM read_files` (recommandé) | [02](topics/02-ingestion-loading.md) |
| Des millions de fichiers, un schéma qui évolue, exactly-once | **Auto Loader** (`cloudFiles`) | [02](topics/02-ingestion-loading.md) |
| Fichier déjà chargé à recharger avec `COPY INTO` | `COPY_OPTIONS ('force' = 'true')` | [02](topics/02-ingestion-loading.md) |
| Salesforce, Workday, SQL Server CDC « avec un minimum de code » | **Lakeflow Connect, connecteur managé** | [02](topics/02-ingestion-loading.md) |
| Interroger une base externe sans copier les données | Lakehouse Federation (« regarder » vs Connect = « copier ») | [02](topics/02-ingestion-loading.md) |
| Lire Kafka en Structured Streaming | `value` est binaire → `cast("string")` + `from_json` ; `kafka.bootstrap.servers` + `subscribe` | [02](topics/02-ingestion-loading.md) |
| Lire Kafka en SQL | `read_kafka` : la lecture **batch** est possible en Databricks SQL ; seul le streaming SQL (`STREAM read_kafka`) est limité aux Lakeflow pipelines et aux streaming tables | [02](topics/02-ingestion-loading.md) |
| Garder la dernière version de chaque enregistrement | `row_number()` sur une fenêtre / `QUALIFY`, pas `dropDuplicates` | [03](topics/03-transformation-modeling.md) |
| Agrégat lourd lu par des dashboards, qui doit refléter des corrections tardives | **Materialized view** | [03](topics/03-transformation-modeling.md) |
| Append-only, chaque ligne traitée une fois | **Streaming table** | [03](topics/03-transformation-modeling.md) |
| Petite table de dimension dans une jointure lente | `broadcast()` | [03](topics/03-transformation-modeling.md) |
| Rejeter, supprimer ou bloquer les mauvaises lignes d'un pipeline | Expectations : warn (défaut) / `DROP ROW` / `FAIL UPDATE` | [03](topics/03-transformation-modeling.md) |
| Fichiers qui arrivent à intervalles imprévisibles, pas de compute au repos | **File arrival trigger** | [04](topics/04-lakeflow-jobs.md) |
| Lancer le job quand une ou plusieurs tables amont sont mises à jour | **Table update trigger** (Any / All) | [04](topics/04-lakeflow-jobs.md) |
| Tâche de nettoyage qui doit toujours tourner | Run if = **All done** | [04](topics/04-lakeflow-jobs.md) |
| Statut « Timed Out » | Augmenter le **timeout de la tâche** | [04](topics/04-lakeflow-jobs.md) |
| Relancer seulement ce qui a échoué | **Repair run** | [04](topics/04-lakeflow-jobs.md) |
| Équipe qui doit seulement lancer et annuler les runs d'un job | Permission **CAN MANAGE RUN** ; *Run as* = service principal en prod | [04](topics/04-lakeflow-jobs.md) |
| Déployer le même code en dev / test / prod, versionné, en CI/CD | **Declarative Automation Bundles** (`databricks.yml` + targets) | [05](topics/05-cicd.md) |
| Secret dans un déploiement automatisé | Variable de bundle + `BUNDLE_VAR_<nom>` injecté par la CI (résolu au déploiement) ; secret lu au run → secret scope, à préférer | [05](topics/05-cicd.md) |
| Ordre des commandes en CI | `bundle validate` → `deploy -t` → `run` | [05](topics/05-cicd.md) |
| Créer la pull request | Chez le fournisseur Git (GitHub, Azure DevOps), après Commit & Push | [05](topics/05-cicd.md) |
| Une tâche dure bien plus que les autres | **Skew** (examen : Max ≫ Médiane ; doc : Max ≥ 1,5 × P75) : salting (pour un `groupBy`), AQE (pour une jointure) | [06](topics/06-troubleshooting-optimization.md) |
| Spill sur disque, tâches homogènes | Partitions trop grosses : `shuffle.partitions=auto` ou plus, plus de mémoire par cœur | [06](topics/06-troubleshooting-optimization.md) |
| OOM du driver | `collect()` ou broadcast trop gros, plus de workers n'y change rien | [06](topics/06-troubleshooting-optimization.md) |
| Moins de maintenance des tables, clés de clustering choisies automatiquement | Liquid Clustering + `CLUSTER BY AUTO` + Predictive Optimization | [06](topics/06-troubleshooting-optimization.md) |
| Lire une table UC | `USE CATALOG` + `USE SCHEMA` + `SELECT` | [07](topics/07-governance-security.md) |
| Cacher la valeur d'une colonne à certains groupes | **Column mask** avec `is_account_group_member()` ; type de retour castable vers le type de la colonne (en pratique le même type) | [07](topics/07-governance-security.md) |
| Cacher des lignes à certains groupes | **Row filter** (UDF qui renvoie `BOOLEAN`) | [07](topics/07-governance-security.md) |
| Masquer toutes les colonnes taguées PII, y compris dans les futures tables, centralement | **ABAC** : governed tag + `CREATE POLICY` | [07](topics/07-governance-security.md) |
| `DENY` dans une réponse sur Unity Catalog | **Faux** : `DENY` n'existe pas en Unity Catalog (seulement dans le Hive metastore legacy) ; on n'accorde pas, on `REVOKE`, on filtre ou on masque | [07](topics/07-governance-security.md) |

## 2. Carte des chiffres

Tous les « Chiffres à connaître » des 7 topics, sans doublon, regroupés par thème. Les dates de renommage sont dans [Retraits et renommages](#3-retraits-et-renommages).

| Chiffre | Ce que c'est | Topic |
|---|---|---|
| **Examen** | | |
| 6 / 21 / 22 / 16 / 10 / 10 / 15 % | Poids des sections 1 à 7 (≈ 3 / 9 / 10 / 7 / 5 / 4 / 7 questions sur 45) | 01 à 07 |
| **Plateforme et Unity Catalog** | | |
| 1 | Metastore UC par région et par compte | 01, 07 |
| 3 | Niveaux du namespace `catalog.schema.objet` | 01 |
| 8 nov. 2023 | UC activé automatiquement pour les workspaces créés après | 01 |
| **Delta Lake et tables** | | |
| 30 jours | `delta.logRetentionDuration` (historique du log) | 01 |
| 7 jours | `delta.deletedFileRetentionDuration` : seuil de `VACUUM` et du safety check | 01, 06 |
| 7 jours (0 h ou 7 à 30 j) | `UNDROP` d'une table managée supprimée ; réglable au niveau catalog ou schema | 01, 07 |
| 14 jours | Fenêtre du rollback `UNSET MANAGED` (fichiers externes gardés) | 07 |
| 7 jours | Après un `UNSET MANAGED`, la copie managée est supprimée 7 jours plus tard (la table repart sur ses fichiers externes) | 07 |
| ~1 Go | Taille cible des fichiers après `OPTIMIZE` | 01 |
| DBR 12.2 LTS+ | `UNDROP TABLE` ; filtres et masques au niveau table | 07 |
| DBR 17.3 LTS+ | `SET MANAGED` / `UNSET MANAGED` (ou serverless) ; `RETAIN DROPPED` | 07 |
| **Compute** | | |
| 10 à 43 200 min | Plage de l'auto-termination d'un all-purpose (43 200 min = 30 jours) | 01 |
| 30 jours | Conservation d'un compute terminé (sauf pin, 100 max) | 01 |
| 40 s / 150 s | Scale-down : job compute / all-purpose | 01 |
| 2,5 h | Timeout d'exécution par défaut d'un notebook serverless | 01 |
| 4–6 min | Démarrage d'un serverless job en mode standard | 01, 04 |
| 7 jours | Durée max d'un run serverless | 01 |
| 2–6 s / ~4 min | Démarrage SQL warehouse serverless / pro et classic | 01 |
| 10 min, min 5 (1 via API) | Auto stop d'un warehouse serverless | 01 |
| 45 min, min 10 | Auto stop d'un warehouse pro ou classic | 01 |
| 1 cluster / 10 requêtes | Règle de concurrence d'un SQL warehouse | 01 |
| 2X-Small → 4X-Large | Tailles de SQL warehouse | 01 |
| < 2 s | Requêtes que Photon n'accélère pas vraiment | 01 |
| DBR 9.1 LTS | Photon coché par défaut sur le classique | 01 |
| DBR 14.3 | Mode Auto → Dedicated si DBR plus ancien | 01 |
| 6 | Confs Spark modifiables en serverless (dont `shuffle.partitions`, `ansi.enabled`) | 03, 06 |
| 5 | Tâches de job concurrentes en Free Edition | 04 |
| ~0,15 / ~0,22 / ~0,40 $ | Prix catalogue « à partir de » par DBU : Jobs / SQL / Interactive (retenir l'ordre) | 01 |
| **Ingestion** | | |
| Milliers / millions | `COPY INTO` / Auto Loader | 02 |
| 1 000 | Fichiers max dans `FILES = (...)` de `COPY INTO` | 02 |
| 1 000 | Défaut de `cloudFiles.maxFilesPerTrigger` (plafond strict par micro-batch) | 02 |
| 50 Go ou 1 000 fichiers | Échantillon d'inférence d'Auto Loader (première limite atteinte) | 02 |
| 7 jours | Fréquence minimale de run d'un stream en file events | 02 |
| 100 / 500 | Streams en notifications classiques par bucket S3 ou GCS / par compte de stockage Azure | 02 |
| 0 ms | Intervalle du trigger par défaut (micro-batches enchaînés) | 02 |
| DBR 11.3 LTS | Table cible sans schéma pour `COPY INTO` ; `once` déprécié | 02 |
| DBR 14.3 LTS | File events Auto Loader ; XML natif | 02 |
| < 2 Go, 10 fichiers | Upload UI vers une table (pas de zip/tar) | 02 |
| 5 Go | Taille max d'un fichier uploadé dans un volume via l'UI | 02 |
| 30 jours | Purge du staging des connecteurs CDC | 02 |
| 50 | Seuil de prudence pour `numPartitions` en JDBC | 02 |
| 10 | `fetchsize` par défaut du driver Oracle | 02 |
| DBR 17.3 LTS / 19 | Connexion JDBC UC en Public Preview / GA | 02 |
| 15 min | Délai habituel de livraison des logs d'audit (JSON, écrasables) | 02 |
| 16 Mo | Taille max d'un enregistrement VARIANT | 02 |
| DBR 15.3 | Ingestion JSON en VARIANT, `parse_json` | 02 |
| **Spark : partitions, broadcast, AQE** | | |
| 200 / `auto` | `spark.sql.shuffle.partitions` par défaut : classique / serverless | 03, 06 |
| 10 Mo (`-1` désactive) | `autoBroadcastJoinThreshold`, décidé au plan | 03, 06 |
| 30 Mo | Seuil de broadcast de l'AQE Databricks (à l'exécution) | 03, 06 |
| 64 Mo | Taille cible des partitions coalescées par l'AQE | 03, 06 |
| 5 × médiane et 256 Mo | Partition jugée skewed par l'AQE (les deux conditions à la fois) | 03, 06 |
| 128 Mo | `spark.sql.files.maxPartitionBytes` (partitions de lecture) | 03 |
| 300 s | `spark.sql.broadcastTimeout` | 03 |
| 1g | `executor.memory` / `driver.memory` en Spark brut (Databricks dérive du nœud) | 03 |
| **Transformation et objets gold** | | |
| 5 % | Erreur relative par défaut d'`approx_count_distinct` (`rsd=0.05`) | 03 |
| 5 et 8 | Statistiques de `describe()` (5) et de `summary()` (8, avec 25/50/75 %) | 03 |
| Base 0 / base 1 | `[0]`, `getItem`, `posexplode` / `element_at`, `substring`, `slice`, `split_part` | 03 |
| DBR 17.0+ | ANSI actif par défaut (aussi serverless et SQL warehouses) | 03 |
| DBR 12.2+ | `WHEN NOT MATCHED BY SOURCE` dans `MERGE` | 03 |
| DBR 18.1+ | Créer une MV ou ST depuis un notebook serverless | 03 |
| 1 min, 10 sources | Minimum de `TRIGGER ON UPDATE AT MOST EVERY` ; sources amont max | 03 |
| 1–72 h, 1–31 j, 1–8 sem. | Plages de `SCHEDULE EVERY` | 03 |
| 50 | Schémas activables d'un coup pour l'anomaly detection | 03 |
| 24 h | Fenêtre de la complétude (anomaly detection) | 03 |
| **Lakeflow Jobs** | | |
| 3 niveaux | Imbrication max de tâches Run Job (pas de cycle) | 04 |
| 15 pages / 5 widgets | PDF et données joints par une tâche Dashboard | 04 |
| 10 | Commandes max d'une tâche dbt | 04 |
| 0 / -1 | `max_retries` : défaut (pas de retry) / infini | 04 |
| 300 000 | 5 min dans `min_retry_interval_millis` (champ en millisecondes) | 04 |
| 0 | `timeout_seconds` par défaut = aucun timeout | 04 |
| 3 | System destinations max par type d'événement de notification | 04, 06 |
| 48 KiB | Taille max d'une task value (JSON) | 04 |
| 1 / 100 | `concurrency` d'un For each : défaut / max API | 04 |
| 5 000 / 10 000 | Caractères max des inputs For each : statique / job parameter | 04 |
| 1 / 1 000 / 0 | `max_concurrent_runs` : défaut / max / tout nouveau run sauté | 04 |
| 48 h | Attente max d'un run dans la file d'attente | 04 |
| 10 s | Intervalle minimal entre deux runs planifiés | 04 |
| ≈ 1 min | Fréquence de vérification du file arrival | 04 |
| 10 000 / 50 | File arrival sans file events : fichiers par emplacement / jobs par workspace | 04 |
| 25 / 10 | Tables par trigger table update : max / sans file events | 04 |
| ≥ 60 s | *Minimum time between triggers* et *Wait after last change* | 04 |
| < 60 s | Délai de relance d'un job continu | 04 |
| 5 | Triggers max par job (préversion *Multiple triggers*, jamais avec Continuous) | 04 |
| 25 | Tags max par job | 04 |
| 2 tâches | Minimum pour un Repair run (sinon *Run now*) | 06 |
| **Suivi des runs et system tables** | | |
| 60 jours | Historique des runs dans l'UI ; rétention de l'event log du compute | 04, 06 |
| 395 jours | Rétention des tables `system.lakeflow.*`, et rétention gratuite de l'audit et du lineage | 04, 06, 07 |
| < 1 heure | Latence habituelle des lignes `system.lakeflow.*` | 06 |
| 48 heures | Graphe *Finished runs count* de la vue Runs globale | 06 |
| **CI/CD** | | |
| 1 | `databricks.yml` par bundle, à la racine | 05 |
| 1 | Target avec `default: true` | 05 |
| 1 | Utilisateur par Git folder | 05 |
| 5 | Niveaux de priorité d'une variable (`--var`, ENV, fichier, target, default) | 05 |
| 3 | Niveaux du mapping `permissions` top-level (`CAN_VIEW`, `CAN_RUN` = `CAN_MANAGE_RUN` sur un job, `CAN_MANAGE`) | 05 |
| 10 | Git credentials max par utilisateur (1 par défaut par provider) | 05 |
| 1 Go | Taille max d'une branche de travail de Git folder (< 20 000 assets recommandé) | 05 |
| 30 jours | Durée de vie d'une branche locale après suppression de la distante | 05 |
| 1 heure | Validité d'un access token OAuth M2M (renouvelé automatiquement) | 05 |
| 365 jours | Durée max d'un secret OAuth de SP (730 jours tolérés jusqu'au 15 mars 2027) | 05 |
| 0.218.0 | Version minimale du CLI pour les bundles | 05 |
| **Troubleshooting et optimisation** | | |
| 1,5 × P75 | Seuil de skew de la doc (examen : Max ≫ Median) | 06 |
| 10 % | GC time affiché en rouge dans l'onglet Executors | 06 |
| 1 minute | Trou dans la jobs timeline qui mérite une enquête | 06 |
| 3 Mo/s par cœur | Débit qui signale un stage I/O bound | 06 |
| 4 clés | Maximum de clés de liquid clustering | 06 |
| 32 colonnes | Colonnes avec statistiques par défaut (une clé doit en avoir) | 06 |
| DBR 13.3 / 15.4 / 16.0 | Écrire dans une table liquid / `CLUSTER BY AUTO` / `OPTIMIZE FULL` | 06 |
| 1 à 2 heures | Fréquence d'`OPTIMIZE` conseillée sans PO sur une table très mise à jour | 06 |
| ~12 heures | Délai d'arrivée des lignes dans la system table de PO | 06 |
| 11 nov. 2024 | PO activée par défaut pour les nouveaux comptes | 06 |
| **Gouvernance** | | |
| DBR 15.4 LTS+ / 16.3+ | Filtres et masques sur compute dedicated : lecture / écriture | 07 |
| DBR 16.4+ | ABAC sur compute standard ou dedicated (sinon serverless) | 07 |
| 1 et 1 | Un row filter par table, un masque par colonne | 07 |
| 20 | Principals au plus par policy ABAC (`TO` + `EXCEPT`) | 07 |
| 6 / 3 | Conditions `MATCH COLUMNS` au plus : row filter / column mask | 07 |
| Avril 2026 | GA des policies ABAC row filter / column mask (28 avril) et des governed tags (2 avril) ; annonce le 13 mai | 07 |

## 3. Retraits et renommages

Table unique : le README, le glossaire et la checklist y renvoient. Un ancien nom dans une option ne la rend pas fausse.

| Ancien nom ou élément retiré | Nom actuel ou remplaçant | Quand / remarque | Topic |
|---|---|---|---|
| Delta Live Tables (DLT) | **Lakeflow Declarative Pipelines** (nom du guide d'examen) ; « Lakeflow pipelines » dans la doc de déc. 2026 ; moteur open source : Apache Spark Declarative Pipelines | | 01, 03 |
| `APPLY CHANGES INTO` | **AUTO CDC** | | 03 |
| Delta Sharing | **OpenSharing** | Juin 2026 | 01, 07 |
| Data Intelligence Platform | **Data + AI Platform** | L'examen dit encore « Intelligence Platform » | 01 |
| SQL endpoint | **SQL warehouse** | | 01 |
| Interactive / automated cluster | **All-purpose** / **job compute** | | 01 |
| Access modes Shared / Single user | **Standard** / **Dedicated** | *No isolation shared* = legacy, incompatible UC | 01 |
| Workflows / Jobs | **Lakeflow Jobs** | | 04 |
| Databricks Asset Bundles (DABs) | **Declarative Automation Bundles** | | 05 |
| Repos | **Databricks Git folders** | | 05 |
| *Standard connectors in Lakeflow Connect* | *Ingest with SQL and Spark APIs* (doc) | L'examen dit encore « connecteurs standard » | 02 |
| Lakehouse Monitoring | **Data profiling** (dans *Data quality monitoring*) | | 03 |
| Serverless budget policy (`budget_policy_id`) | **Serverless usage policy** (`usage_policy_id`) | `budget_policy_id` déprécié | 01 |
| Delta Engine | **Photon** | | 01 |
| `trigger(once=True)` | `trigger(availableNow=True)` | Déprécié depuis DBR 11.3 LTS | 02 |
| `current_user()` | `session_user()` | Alias déprécié | 07 |
| `is_member()` (groupe de workspace) | `is_account_group_member()` | `is_member` = legacy | 07 |
| `hive_metastore` (table ACLs, `DENY`) | Unity Catalog | Legacy ; seul endroit où `DENY` existe | 07 |
| DBFS root, mounts | **Volumes UC** | Legacy | 01 |

## 4. Les listes à réciter

- **Modes d'évolution de schéma Auto Loader (ARFN)** : `addNewColumns` (défaut sans schéma : le stream s'arrête puis repart), `rescue` (rien ne change, l'inattendu va dans `_rescued_data`), `failOnNewColumns` (bloque), `none` (ignore ; défaut si un schéma est fourni).
- **Run if** : All succeeded (défaut), At least one succeeded, None failed, All done, At least one failed, All failed. Condition non remplie : orientée succès → *Upstream failed* ; orientée échec → *Excluded* (compte comme un succès).
- **Statut d'un run** : ce sont les **tâches feuilles** qui décident (une feuille en échec = Failed ; feuilles OK mais d'autres tâches en échec = *Succeeded with failures*).
- **Priorité des variables de bundle** : `--var` > `BUNDLE_VAR_` > `variable-overrides.json` > target > `default`.
- **`mode: development`** : préfixe `[dev <short_name>]`, schedules et triggers en pause, runs concurrents permis.
- **Objets gold** (du plus léger au plus manuel) : view → materialized view → streaming table → table.
- **Résolution du managed storage** : schema > catalog > metastore (le plus proche gagne).
- **Predictive Optimization** : `OPTIMIZE`, `VACUUM`, `ANALYZE` et `REFRESH INDEX`, tables UC **managées** uniquement, jamais de `ZORDER`.

## 5. Les pièges qui reviennent

1. Le PySpark `union` **ne dédoublonne pas** (= `UNION ALL`). Il assemble les colonnes **par position** : utilise `unionByName` si l'ordre diffère.
2. `count(col)` ignore les NULL, `count(*)` non.
3. `explode` supprime les lignes dont le tableau est vide ou NULL ; `explode_outer` les garde.
4. L'AQE corrige le skew des **jointures** seulement, pas des agrégations.
5. Ajouter des machines ne raccourcit pas une tâche skewée.
6. Le serverless n'a ni Spark UI (utilise le query profile), ni init scripts, ni RDD, ni Scala/R ; en streaming, `availableNow` est le trigger recommandé (sans trigger, le stream échoue).
7. Un fichier modifié reste ignoré par `COPY INTO` sans `force`.
8. Sans le mot-clé `STREAM`, `read_files` relit tout à chaque fois.
9. `ALL PRIVILEGES` n'inclut pas `MANAGE`, et `MANAGE` ne donne pas accès aux données.
10. Un `REVOKE` sur une table ne retire pas un droit hérité du schéma ou d'un groupe.
11. Il n'existe pas de `SET EXTERNAL` : pour passer de managée à externe, il faut recréer la table.
12. `bundle encrypt` n'existe pas, et un secret ne va jamais dans `databricks.yml`.

## 6. Le jour J
- 45 questions en 90 min, soit **2 min par question**. Un premier passage rapide en marquant les questions douteuses, puis un second passage.
- Lis la **contrainte** avant les réponses : coût minimal ? minimum de code ? latence ? gouvernance ?
- Élimine les options qui utilisent un vieux pattern (DBFS, copie manuelle, CSV versionné à la main, cluster all-purpose pour un job planifié). Un **ancien nom** seul ne rend pas une option fausse (voir [Retraits et renommages](#3-retraits-et-renommages)).
