# Glossaire — Databricks DE Professional

Complète le [glossaire Associate](../01-databricks-de-associate/glossaire.md) (Delta, UC, Auto Loader, Lakeflow Jobs, bundles… y sont définis). Ici, seulement les termes propres au Pro. Le numéro renvoie à la fiche topic. Les anciens noms (DLT, `APPLY CHANGES`, Delta Sharing, Repos…) sont dans la table [Retraits et renommages](fiche-synthese.md#retraits-et-renommages) de la fiche de synthèse.

| Terme | Définition courte | Fiche |
|---|---|---|
| **ABAC policy** | Politique UC (`CREATE POLICY`) qui applique un row filter ou un column mask selon des governed tags. GA le 28 avril 2026 (notes de version ; annonce blog le 13 mai), DBR 16.4+ ou serverless | 06 |
| **ai_classify / ai_extract / ai_mask** | Fonctions IA spécialisées. `ai_classify` / `ai_extract` GA (11 juin 2026), version déduite des types d'entrée avec repli sur 1.0, 2.1 recommandée ; `ai_mask` Public Preview, v1.0 sans option, v2.0 Beta ; DBR 15.4 LTS+ (17.3 LTS annoncé comme futur minimum) ; pas sur SQL warehouse Classic | 03 |
| **ai_query** | Fonction SQL qui appelle un endpoint de model serving ligne à ligne (`failOnError`, `responseFormat`, `modelParameters`) | 03 |
| **Alerte Databricks SQL** | Requête + condition + planning + destination ; états OK, TRIGGERED, ERROR. Le guide d'examen dit « Lakehouse alerts » (objectif S4.4, qui couvre aussi la qualité d'un agent IA) | 04 |
| **Anomaly detection** | Surveillance de la fraîcheur et de la complétude des tables d'un schéma (data quality monitoring) | 04 |
| **assertDataFrameEqual / assertSchemaEqual** | Utilitaires de test PySpark (`checkRowOrder=False` par défaut) | 01 |
| **AUTO CDC FROM SNAPSHOT** | Variante d'AUTO CDC qui déduit les changements en comparant des snapshots successifs | 01, 02 |
| **Auto-optimization** | Option des jobs serverless qui peut rejouer une tâche ; à désactiver pour une tâche non idempotente | 01 |
| **BROWSE** | Privilège UC (posé sur un catalog) qui permet de voir les métadonnées des objets (nom, description, tags) et de demander l'accès, sans lire les données | 07 |
| **Catalog federation** | Fédération qui lit directement le stockage des tables d'un catalogue externe (Hive, Glue…) | 02 |
| **CDF** (Change Data Feed) | Flux des changements ligne à ligne d'une table Delta (`_change_type`, `_commit_version`) | 05 |
| **Clean Room** | Espace de calcul conjoint où chaque participant garde ses données privées ; les notebooks doivent être approuvés ; cloud = celui du créateur, région au choix | 02 |
| **CLUSTER BY AUTO** | Liquid clustering avec clés choisies automatiquement (UC managée + PO + DBR 15.4+) | 05 |
| **ConcurrentAppendException** | Conflit entre écritures concurrentes sur les mêmes fichiers ; se règle par des prédicats disjoints ou la row-level concurrency | 08 |
| **Data classification** | Détection automatique des données sensibles dans UC, qui pose des tags `class.*` | 06 |
| **Deletion vectors** | Marquage des lignes supprimées sans réécrire le fichier (merge-on-read) | 05 |
| **Deployment bind** | `databricks bundle deployment bind <clé> <id>` : rattache une clé du bundle à une ressource existante (job créé dans l'UI…) ; le deploy suivant la met à jour au lieu d'en créer un doublon. Ordre : `generate` → `bind` → `plan` → `deploy` | 08 |
| **Disk cache** (ex-Delta cache) | Cache SSD local automatique des fichiers Parquet/Delta lus ; actif par défaut sur les workers à SSD local (cache-accelerated) et sur les SQL warehouses ; invalidé si les fichiers changent. Différent du cache Spark (manuel, en mémoire, figé) | 05 |
| **environment_key** | Référence à un environnement serverless (version + dépendances) dans un job ou un bundle | 01, 08 |
| **event_log()** | Fonction table qui lit l'event log d'un pipeline (appelable seulement par le propriétaire de la ST ou de la MV) | 04 |
| **File arrival trigger** | Trigger de job qui lance un run quand de nouveaux fichiers arrivent dans un volume UC ou une external location (file events recommandés) | 01 |
| **File events** | Suivi des fichiers d'une external location UC ; Auto Loader l'utilise avec `cloudFiles.useManagedFileEvents = true` (DBR 14.3+) | 02 |
| **foreachBatch** | Sink de streaming qui applique une fonction batch à chaque micro-batch (at-least-once) | 01 |
| **Governed tag** | Tag défini au niveau du compte avec ses valeurs autorisées et le droit de l'assigner (`ASSIGN`) ; pilote les policies ABAC. GA le 2 avril 2026 ; 1 000 par compte, 500 valeurs par tag | 06, 07 |
| **Health rules** | Seuils d'un job (durée, backlog de streaming) qui déclenchent une notification sans tuer le run | 04 |
| **High memory** | Option des tâches notebook serverless qui porte la mémoire du REPL à 32 Go | 01 |
| **Iceberg managé** | Table Iceberg dont UC gère le stockage ; liquid clustering seulement, pas d'AUTO CDC dans un pipeline | 02, 09 |
| **IcebergCompatV3** | Propriété qui rend une table Delta (y compris une streaming table) lisible en Iceberg | 02 |
| **IDENTITY column** | Colonne BIGINT auto-générée (unique, avec trous), utilisée comme clé substitut | 09 |
| **k-anonymity** | Critère d'anonymisation : chaque combinaison de quasi-identifiants (code postal, date de naissance, sexe…) est partagée par au moins *k* personnes ; s'obtient par suppression et généralisation | 06 |
| **Lakehouse Federation** | Requêtes sur des systèmes externes via une connection UC et un catalogue étranger (foreign catalog) | 02 |
| **latest_repair_id** | Identifiant de la réparation précédente, exigé à partir du deuxième repair d'un même run | 08 |
| **MANAGE** | Privilège UC hérité qui permet de gérer les droits d'un objet et de ses enfants (grants, transfert de propriété, objets orphelins), sans accès aux données | 07 |
| **Materialized view (MV)** | Résultat précalculé, rafraîchi incrémentalement **en serverless**. `REFRESH POLICY` (DBR 17.3) : `AUTO` (défaut), `INCREMENTAL` (repli sur un full refresh), `INCREMENTAL STRICT` (échec au lieu du repli), `FULL` | 01, 09 |
| **Metric view** | Vue UC définie en YAML (`WITH METRICS LANGUAGE YAML`, spec `version: 1.1`) avec fields (dimensions) et mesures, requêtée avec `MEASURE()` + `GROUP BY` (pas de `SELECT *`). DBR 16.4+ ; `materialization` et exemples YAML 1.1 : DBR 17.3+ | 09 |
| **OpenSharing D2D / D2O** | Partage Databricks-to-Databricks (identifiant de partage) / Databricks-to-Open (token ou OIDC) | 02 |
| **Performance mode** | Mode des jobs serverless : `PERFORMANCE_OPTIMIZED` (défaut) ou `STANDARD` (moins cher, démarre en 4 à 6 min) | 01, 05 |
| **Predictive Optimization (PO)** | OPTIMIZE, VACUUM, ANALYZE et REFRESH INDEX automatiques sur les tables UC managées | 05 |
| **Pseudonymisation** | Remplacement réversible ou liable de l'identité (hachage, tokenisation) ; reste une donnée personnelle | 06 |
| **Query federation** | Fédération qui pousse les requêtes vers la source via JDBC (pushdown) | 02 |
| **Query profile** | Plan d'exécution visuel avec métriques ; remplace la Spark UI en serverless | 05, 08 |
| **RELY** | Option d'une contrainte PK/FK informative qui autorise l'optimiseur à s'en servir | 09 |
| **REORG TABLE … APPLY (PURGE)** | Réécrit les fichiers pour supprimer physiquement les lignes marquées par les deletion vectors | 05, 06 |
| **Repair run** | Relance des tâches non réussies et de leurs dépendantes, avec surcharge possible des paramètres. API : `rerun_tasks` ou `rerun_all_failed_tasks`, plus `rerun_dependent_tasks` (combinable avec les deux) | 08 |
| **Row-level concurrency** | Résolution des conflits au niveau ligne (deletion vectors + table non partitionnée + DBR 14.3+) | 05, 08 |
| **Service principal: User** | Rôle sur un service principal qui permet de le choisir comme `run_as` d'un job (avec CAN MANAGE ou IS OWNER sur le job) ; ce n'est pas une permission `CAN_USE` | 06, 08 |
| **skipChangeCommits** | Option d'un stream sur une table Delta qui ignore les commits UPDATE ou DELETE en amont | 02, 06 |
| **Stateful streaming** | Opérations avec état (agrégats, dédoublonnage, jointures) bornées par un watermark | 01 |
| **System tables** | `system.billing`, `access`, `lakeflow`, `compute`, `query`… pour les coûts, l'audit et l'historique (admins du compte par défaut) | 04 |
| **Table update trigger** | Trigger de job déclenché par la mise à jour d'une ou de toutes les tables surveillées (25 max ; file events requis au-delà de 10) | 01 |
| **table_changes()** | Fonction SQL qui lit le CDF d'une table entre deux versions ou deux dates | 05 |
| **Tokenisation** | Remplacement d'une valeur par un jeton aléatoire stable ; la table de correspondance (vault), en accès restreint, permet la ré-identification. Pseudonymisation, donc toujours soumise au RGPD | 06 |
| **Triggered / continuous** (pipeline) | Mode d'un pipeline : triggered (défaut) traite puis s'arrête ; continuous tourne en permanence | 01 |
| **Usage policy** | Attribution du coût serverless par tags (ex-budget policy), visibles dans `custom_tags` de `billing.usage` | 04 |
| **VARIANT** | Type semi-structuré : `parse_json`, `variant_get`, `:` ; chemins sensibles à la casse ; ne se groupe pas | 03 |
| **Watermark** | Seuil de retard toléré, qui permet de borner l'état d'un stream | 01 |
| **Workspace binding** | Restriction d'un catalogue à certains workspaces, qui prime sur les grants | 07 |
