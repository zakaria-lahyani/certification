# Fiche de synthèse — Databricks DE Associate (à relire à J-2)

> Rien de nouveau ici : c'est le condensé des 7 [fiches topics](README.md#fiches-par-topic). Si une ligne ne te parle pas, relis la fiche concernée.
> À relire avec ta fiche d'erreurs ([suivi.md](suivi.md)).

## 1. Les réflexes « si la question dit X → réponds Y »

| La question dit… | Réponse attendue | Fiche |
|---|---|---|
| Rollback après une mauvaise ingestion, historique d'audit | Delta Lake (time travel, `RESTORE`, transaction log) | [01](topics/01-platform.md) |
| Accès gouverné, lignage, source de vérité unique | Unity Catalog | [01](topics/01-platform.md) |
| Analystes, SQL ad hoc, beaucoup d'utilisateurs simultanés, démarrage rapide | **Serverless SQL warehouse** | [01](topics/01-platform.md) |
| Job planifié qui a besoin d'un init script, d'un type d'instance, de GPU ou de Spark Submit | **Classic job compute** (sinon serverless jobs par défaut) | [01](topics/01-platform.md) |
| Des milliers de fichiers dans le temps | `COPY INTO` (idempotent) | [02](topics/02-ingestion-loading.md) |
| Des millions de fichiers, un schéma qui évolue, exactly-once | **Auto Loader** (`cloudFiles`) | [02](topics/02-ingestion-loading.md) |
| Fichier déjà chargé à recharger avec `COPY INTO` | `COPY_OPTIONS ('force' = 'true')` | [02](topics/02-ingestion-loading.md) |
| Salesforce, Workday, SQL Server CDC « avec un minimum de code » | **Lakeflow Connect, connecteur managé** | [02](topics/02-ingestion-loading.md) |
| Interroger une base externe sans copier les données | Lakehouse Federation (« regarder » vs Connect = « copier ») | [02](topics/02-ingestion-loading.md) |
| Garder la dernière version de chaque enregistrement | `row_number()` sur une fenêtre / `QUALIFY`, pas `dropDuplicates` | [03](topics/03-transformation-modeling.md) |
| Agrégat lourd lu par des dashboards, qui doit refléter des corrections tardives | **Materialized view** | [03](topics/03-transformation-modeling.md) |
| Append-only, chaque ligne traitée une fois | **Streaming table** | [03](topics/03-transformation-modeling.md) |
| Petite table de dimension dans une jointure lente | `broadcast()` | [03](topics/03-transformation-modeling.md) |
| Rejeter, supprimer ou bloquer les mauvaises lignes d'un pipeline | Expectations : warn (défaut) / `DROP ROW` / `FAIL UPDATE` | [03](topics/03-transformation-modeling.md) |
| Lire Kafka en Structured Streaming | `value` est binaire → `cast("string")` + `from_json` ; `kafka.bootstrap.servers` + `subscribe` | [02](topics/02-ingestion-loading.md) |
| Fichiers qui arrivent à intervalles imprévisibles, pas de compute au repos | **File arrival trigger** | [04](topics/04-lakeflow-jobs.md) |
| Lancer le job quand une ou plusieurs tables amont sont mises à jour | **Table update trigger** (Any / All) | [04](topics/04-lakeflow-jobs.md) |
| Tâche de nettoyage qui doit toujours tourner | Run if = **All done** | [04](topics/04-lakeflow-jobs.md) |
| Statut « Timed Out » | Augmenter le **timeout de la tâche** | [04](topics/04-lakeflow-jobs.md) |
| Relancer seulement ce qui a échoué | **Repair run** | [04](topics/04-lakeflow-jobs.md) |
| Équipe qui doit seulement lancer et annuler les runs d'un job | Permission **CAN MANAGE RUN** ; *Run as* = service principal en prod | [04](topics/04-lakeflow-jobs.md) |
| Déployer le même code en dev / test / prod, versionné, en CI/CD | **Declarative Automation Bundles** (`databricks.yml` + targets) | [05](topics/05-cicd.md) |
| Secret dans un déploiement automatisé | Variable de bundle + `BUNDLE_VAR_<nom>` injecté par la CI | [05](topics/05-cicd.md) |
| Ordre des commandes en CI | `bundle validate` → `deploy -t` → `run` | [05](topics/05-cicd.md) |
| Créer la pull request | Chez le fournisseur Git (GitHub, Azure DevOps), après Commit & Push | [05](topics/05-cicd.md) |
| Une tâche dure 10× plus que les autres (Max ≫ Médiane) | **Skew** : salting (pour un `groupBy`), AQE (pour une jointure) | [06](topics/06-troubleshooting-optimization.md) |
| Spill sur disque, tâches homogènes | Partitions trop grosses : `shuffle.partitions=auto` ou plus, plus de mémoire par cœur | [06](topics/06-troubleshooting-optimization.md) |
| OOM du driver | `collect()` ou broadcast trop gros, plus de workers n'y change rien | [06](topics/06-troubleshooting-optimization.md) |
| Moins de maintenance des tables, clés de clustering choisies automatiquement | Liquid Clustering + `CLUSTER BY AUTO` + Predictive Optimization | [06](topics/06-troubleshooting-optimization.md) |
| Lire une table UC | `USE CATALOG` + `USE SCHEMA` + `SELECT` | [07](topics/07-governance-security.md) |
| Cacher la valeur d'une colonne à certains groupes | **Column mask** avec `is_account_group_member()` | [07](topics/07-governance-security.md) |
| Cacher des lignes à certains groupes | **Row filter** | [07](topics/07-governance-security.md) |
| Masquer toutes les colonnes taguées PII, y compris dans les futures tables, centralement | **ABAC** : governed tag + `CREATE POLICY` | [07](topics/07-governance-security.md) |
| `DENY` dans une réponse sur Unity Catalog | **Faux** : `DENY` n'existe que dans le Hive metastore legacy | [07](topics/07-governance-security.md) |

## 2. Les chiffres à connaître

| Chiffre | Ce qu'il signifie |
|---|---|
| **30 / 7** | Transaction log gardé 30 jours ; `VACUUM` supprime les fichiers de plus de 7 jours |
| **7** | Jours pour `UNDROP` une table après un `DROP` |
| **14** | Jours pour `UNSET MANAGED` (annuler une conversion externe → managée) |
| **200 / 10 Mo** | Défauts Spark de `shuffle.partitions` et `autoBroadcastJoinThreshold` (30 Mo pour le broadcast décidé à l'exécution par l'AQE Databricks) |
| **4** | Clés de Liquid Clustering au maximum |
| **6** | Confs Spark modifiables en serverless |
| **60 / 395** | Jours d'historique des runs dans l'UI / dans `system.lakeflow.*` |
| **1 / 48 h / 1 000** | Max concurrent runs par défaut / attente max en file / plafond |
| **25 (10)** | Tables d'un table update trigger (10 sans file events) |
| **60 s** | Minimum des délais de déclencheur (file arrival, table update) |
| **DBR 15.4 / 16.4 / 17.3** | Minimums pour `CLUSTER BY AUTO` / lire des tables protégées par ABAC / `SET MANAGED` |

## 3. Les listes à réciter

- **Modes d'évolution de schéma Auto Loader (ARFN)** : `addNewColumns` (défaut sans schéma : le stream s'arrête puis repart), `rescue` (rien ne change, l'inattendu va dans `_rescued_data`), `failOnNewColumns` (bloque), `none` (ignore ; défaut si un schéma est fourni).
- **Run if** : All succeeded (défaut), At least one succeeded, None failed, All done, At least one failed, All failed. Condition non remplie : orientée succès → *Upstream failed* ; orientée échec → *Excluded* (compte comme un succès).
- **Statut d'un run** : ce sont les **tâches feuilles** qui décident (une feuille en échec = Failed ; feuilles OK mais d'autres tâches en échec = *Succeeded with failures*).
- **Priorité des variables de bundle** : `--var` > `BUNDLE_VAR_` > `variable-overrides.json` > target > `default`.
- **`mode: development`** : préfixe `[dev <short_name>]`, schedules et triggers en pause, runs concurrents permis.
- **Objets gold** (du plus léger au plus manuel) : view → materialized view → streaming table → table.
- **Résolution du managed storage** : schema > catalog > metastore (le plus proche gagne).
- **Predictive Optimization** : OPTIMIZE, VACUUM, ANALYZE (+ REFRESH INDEX), tables UC **managées** uniquement, jamais de ZORDER.

## 4. Les pièges qui reviennent

1. Le PySpark `union` **ne dédoublonne pas** (= `UNION ALL`). Il assemble les colonnes **par position** : utilise `unionByName` si l'ordre diffère.
2. `count(col)` ignore les NULL, `count(*)` non.
3. `explode` supprime les lignes dont le tableau est vide ou NULL ; `explode_outer` les garde.
4. L'AQE corrige le skew des **jointures** seulement, pas des agrégations.
5. Ajouter des machines ne raccourcit pas une tâche skewée.
6. Le serverless n'a ni Spark UI (utilise le query profile), ni init scripts, ni RDD, ni Scala/R.
7. Un fichier modifié reste ignoré par `COPY INTO` sans `force`.
8. Sans le mot-clé `STREAM`, `read_files` relit tout à chaque fois.
9. `ALL PRIVILEGES` n'inclut pas `MANAGE`, et `MANAGE` ne donne pas accès aux données.
10. Un `REVOKE` sur une table ne retire pas un droit hérité du schéma ou d'un groupe.
11. Il n'existe pas de `SET EXTERNAL` : pour passer de managée à externe, il faut recréer la table.
12. `bundle encrypt` n'existe pas, et un secret ne va jamais dans `databricks.yml`.

## 5. Le jour J
- 45 questions en 90 min, soit **2 min par question**. Un premier passage rapide en marquant les questions douteuses, puis un second passage.
- Lis la **contrainte** avant les réponses : coût minimal ? minimum de code ? latence ? gouvernance ?
- Élimine les options qui utilisent un vieux nom ou un vieux pattern (DBFS, copie manuelle, CSV versionné à la main, cluster all-purpose pour un job planifié).
