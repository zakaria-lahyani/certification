# Fiche de synthèse — Databricks DE Professional (à relire à J-2)

> Le condensé des 9 [fiches topics](README.md#fiches-par-topic). Les bases de l'Associate sont supposées acquises (voir sa [fiche de synthèse](../01-databricks-de-associate/fiche-synthese.md)).
> À relire avec ta fiche d'erreurs ([suivi.md](suivi.md)). L'examen est **en anglais** : les mots-clés sont laissés en anglais.

## 1. Les réflexes « si la question dit X → réponds Y »

### Code, pipelines, streaming (S1 — 23 %)
| La question dit… | Réponse attendue |
|---|---|
| Source append-only, latence faible, chaque ligne une fois | **Streaming table** |
| Agrégat qui doit refléter des mises à jour tardives ou des suppressions en amont | **Materialized view** (incrémentale seulement en serverless) |
| CDC avec historique des versions | **AUTO CDC** + `stored_as_scd_type=2` (colonnes `__START_AT` / `__END_AT`, ligne courante = `__END_AT IS NULL`) |
| La source n'envoie que les colonnes modifiées | `ignore_null_updates = True` |
| Pas de flux CDC, seulement des snapshots complets | **AUTO CDC FROM SNAPSHOT** |
| Upsert depuis un stream | `foreachBatch` + `MERGE` par clé (le sink Delta accepte seulement append et complete) |
| Borner l'état et reprendre sans doublon | **Watermark + checkpoint** |
| Jointure stream-stream externe (outer) | Watermark **obligatoire** des deux côtés |
| Streaming en serverless | `availableNow` (pas de `processingTime`, pas de mode continu) |
| UDF gouvernée, utilisable depuis un SQL warehouse | **Fonction UC** (SQL ou Python avec `ENVIRONMENT`) |
| Performance d'une UDF | Fonction native > SQL UDF > Pandas UDF > Python UDF |
| Tâche Python script, wheel ou dbt en serverless | Déclarer un `environment_key` dans le job |
| Librairie native qui casse en serverless | Wheel disponible pour x86 **et** ARM |
| Job non pressé, coût minimal en serverless | Mode **Standard** (démarrage en 4 à 6 min) plutôt que performance-optimized |
| Tâche non idempotente | Désactiver l'**auto-optimisation** (elle peut rejouer la tâche) |
| OOM pandas dans une tâche notebook serverless | **High memory** (32 Go de REPL) |
| Tester une transformation | `df.transform(f)` + `assertDataFrameEqual` (ordre des lignes ignoré par défaut) |
| Lancer un job quand des fichiers arrivent / quand une table amont change | **File arrival trigger** (+ Auto Loader `availableNow`) / **table update trigger** (25 tables max) ; pas un cron qui scrute |
| Job toujours actif | **Continuous trigger** (seul, sans override de paramètres) ; `max_concurrent_runs` = 1 par défaut, queue jusqu'à 48 h |
| Pipeline rafraîchi chaque heure au moindre coût | Pipeline **triggered** (défaut) lancé par un job planifié ; continuous = compute toujours allumé |

### Ingestion et partage (S2 — 12 %)
| La question dit… | Réponse attendue |
|---|---|
| CDC depuis SQL Server, MySQL ou PostgreSQL avec un minimum de code | **Lakeflow Connect** (gateway sur compute classique, qui tourne en continu) |
| Interroger une base externe sans copier | **Lakehouse Federation** (query federation = pushdown JDBC ; catalog federation = lecture directe du stockage) |
| Partager avec une autre organisation sur Databricks | **OpenSharing D2D** (identifiant de partage ; notebooks, volumes et modèles en D2D seulement) |
| Partager avec un client hors Databricks | **OpenSharing D2O** (bearer token ou fédération OIDC) |
| Calcul conjoint sans exposer les données brutes | **Clean Rooms** (tous les participants sur Databricks, notebooks approuvés, 10 collaborateurs max) |
| Lire Kafka | `kafka.bootstrap.servers`, `subscribe`, `startingOffsets` (latest par défaut en streaming), `value` à caster en string |
| Un stream sur une table Delta casse après un UPDATE ou un DELETE en amont | `skipChangeCommits` (ignorer) ou **CDF** (propager) |
| CDC vers Iceberg dans un pipeline | Les tables Iceberg managées par un pipeline **n'acceptent pas AUTO CDC** : CDC dans une table Delta, lecture Iceberg via `IcebergCompatV3` |
| Auto Loader sur un très gros bucket | **File events** (`cloudFiles.useManagedFileEvents = true`, DBR 14.3+) plutôt que le directory listing par défaut |

### Manipulation (S3 — 12 %)
| La question dit… | Réponse attendue |
|---|---|
| JSON de forme variable, extraction rapide sans schéma fixe | **VARIANT** : `parse_json`, `variant_get`, `:` (chemins sensibles à la casse, pas de `[*]`) |
| JSON parfois malformé | `try_parse_json` / `try_variant_get` (NULL au lieu d'une erreur) |
| Grouper ou trier sur un champ VARIANT | Le caster d'abord (VARIANT ne supporte ni `GROUP BY`, ni `ORDER BY`, ni `DISTINCT`) |
| Classer ou extraire avec un LLM dans un pipeline | Fonction IA spécialisée d'abord (`ai_classify`, `ai_extract`…), sinon `ai_query` ; dans une **streaming table** (une inférence par ligne) |
| Inférence qui ne doit pas faire échouer la requête | `failOnError => false` → STRUCT `response` + `errorMessage` |
| Mettre les mauvaises lignes de côté sans les perdre | Quarantaine : `expect_all` (warn) + flag `is_quarantined` + vues valides et invalides |
| Cumul ligne à ligne avec des ex aequo | Frame `ROWS` explicite (`ORDER BY` seul = `RANGE`) |
| Dernière valeur d'une fenêtre | `last_value` avec `UNBOUNDED FOLLOWING` |

### Monitoring (S4 — 10 %)
| La question dit… | Réponse attendue |
|---|---|
| Coût en $ par job | `system.billing.usage` × `list_prices` (jointure sur `sku_name` + `cloud` **et** fenêtre de prix) ; toujours `SUM` |
| Coût du serverless par équipe | Usage policies → `custom_tags` |
| Qui a changé une permission | `system.access.audit` |
| Historique des runs au-delà de 60 jours | `system.lakeflow.*` (395 jours) |
| Lignes rejetées par les expectations | Event log, `flow_progress.data_quality` |
| Statut d'un run maintenant, depuis un script | Jobs API / CLI / SDK (`state` est déprécié au profit de `status`) |
| Être prévenu quand une métrique franchit un seuil | **Alerte Databricks SQL** (requête + condition + planning + destination) |
| Brancher un job selon une alerte | La tâche d'alerte réussit même si l'alerte se déclenche : brancher avec **If/else** |
| Job trop long ou backlog de streaming | **Health rules** (`RUN_DURATION_SECONDS`, `STREAMING_BACKLOG_*`) : préviennent sans tuer |
| Surveiller la fraîcheur de centaines de tables | **Anomaly detection** au niveau du schéma |

### Coût et performance (S5 — 15 %)
| La question dit… | Réponse attendue |
|---|---|
| Nombreux petits MERGE, UPDATE ou DELETE | **Deletion vectors** |
| Suppression physique (RGPD) avec deletion vectors | `REORG TABLE … APPLY (PURGE)` puis `VACUUM` |
| Colonnes de filtre connues | `CLUSTER BY (cols)` (4 clés max) |
| Colonnes de filtre inconnues ou changeantes | `CLUSTER BY AUTO` (UC managée + PO + DBR 15.4+) |
| Nouvelles clés de clustering sur une table existante | `OPTIMIZE … FULL` (DBR 16+) |
| Table de moins de 1 To | Ne pas partitionner (liquid clustering de 1 à 100 To, partitions ≥ 1 Go) |
| Moins de maintenance des tables | Tables UC **managées** + Predictive Optimization |
| Propager les changements ligne à ligne en aval | **CDF** (`table_changes`, `readChangeFeed`), ignorer `update_preimage` |
| Fichiers lus = fichiers totaux dans le query profile | Data skipping raté (clustering, stats sur les 32 premières colonnes) |
| Sort-merge avec une petite table | Broadcast |
| Relire souvent les mêmes fichiers | **Cache disque** (SSD, automatique ; `CACHE SELECT` est ignoré aujourd'hui) |

### Sécurité et conformité (S6 — 8 %) et gouvernance (S7 — 5 %)
| La question dit… | Réponse attendue |
|---|---|
| Relancer un job sans pouvoir le modifier | **CAN MANAGE RUN** |
| Voir les requêtes des autres sur un warehouse | **CAN MONITOR** (au-dessus de CAN USE) |
| Masquer toutes les colonnes PII, tables futures comprises | **ABAC** (governed tag + `CREATE POLICY`) |
| Détecter automatiquement les PII | **Data classification** (tags `class.*`, résultats dans `system.data_classification.results`) |
| Pipeline ciblé par une politique de masquage | Ses MV et streaming tables stockent des valeurs masquées : mettre son identité dans `EXCEPT` |
| Hachage, tokenisation, chiffrement | **Pseudonymisation** (encore des données personnelles au sens du RGPD) |
| Anonymisation | Suppression + généralisation (k-anonymity) |
| Droit à l'effacement | DELETE en bronze puis propagation → `REORG PURGE` si deletion vectors → `VACUUM` après la rétention ; streams en aval : `skipChangeCommits` |
| Rendre une table trouvable | Commentaires + tags (`information_schema.table_tags`) ; certification = tag système `system.certification_status` |
| Grant sur un catalog | Hérité par tous les schémas et objets, **y compris futurs** ; un grant sur le metastore n'est pas hérité |
| Retirer un droit hérité sur une seule table | Impossible (pas de DENY) : restructurer les grants ou les schémas |
| Lire une vue sans accès aux tables sous-jacentes | `SELECT` sur la vue + `USE CATALOG` / `USE SCHEMA` suffisent (droits du propriétaire de la vue) |

### Debug et déploiement (S8 — 10 %) et modélisation (S9 — 5 %)
| La question dit… | Réponse attendue |
|---|---|
| Diagnostiquer un run précis / sur des mois / en serverless | Spark UI / tables système / query profile |
| Le cluster ne démarre pas | Event log ; pour un init script, il faut que la log delivery ait été configurée **avant** |
| Permission denied dans un job | Regarder le **Run as** : le GRANT va à l'identité qui exécute |
| Relancer seulement ce qui a échoué, avec un autre paramètre | **Repair run** + surcharge de paramètres (réglages actuels du job, paramètres du run d'origine sauf surcharge) |
| Deuxième repair du même run | `latest_repair_id` obligatoire |
| Reprendre en bundle un job créé dans l'UI | `bundle generate` → `deployment bind` → `plan` → `deploy` (deploy avant bind = doublon) |
| Mettre à jour le Git folder de prod | La CI lance `databricks repos update` ; les utilisateurs n'ont que Can Run |
| ConcurrentAppendException sur des MERGE parallèles | Prédicats disjoints, ou row-level concurrency (deletion vectors + table non partitionnée + DBR 14.3) |
| Une métrique calculée différemment dans chaque dashboard | **Metric view** (requêtée avec `MEASURE()`), plus des MV pour la vitesse |
| Clé substitut dans une dimension | IDENTITY (BIGINT, unique, avec trous, pas dans une MV) ; sinon clé naturelle stable |
| PK/FK pour aider l'optimiseur | Contraintes informatives + `RELY` |

## 2. Les chiffres à connaître

| Chiffre | Signification |
|---|---|
| **4** | Clés de liquid clustering au maximum |
| **1 To / 1 Go / 100 To** | Pas de partition sous 1 To ; ≥ 1 Go par partition ; partitionner seulement vers 100 To |
| **32** | Colonnes avec statistiques de data skipping par défaut |
| **7 / 30 / 7** | Rétention des fichiers (VACUUM) / du log / fenêtre d'UNDROP, en jours |
| **14** | Jours pour annuler une conversion avec `UNSET MANAGED` |
| **60 / 395** | Jours d'historique des runs dans l'UI ou l'API / dans `system.lakeflow.*` |
| **15.4 / 16.0 / 16.4 / 17.3** | DBR minimal pour `CLUSTER BY AUTO` / `OPTIMIZE FULL` / ABAC / `SET MANAGED` (ou serverless) |
| **10** | Collaborateurs max d'une clean room |
| **1 an** | Durée max d'un bearer token OpenSharing |
| **5 Mo** | Sortie récupérable par `get-run-output` |

## 3. Les 10 pièges qui coûtent le plus

1. Les examens blancs d'avant octobre 2026 utilisent l'ancien programme (`APPLY CHANGES`, DLT, ZORDER par défaut).
2. La MV n'est incrémentale **qu'en serverless**. Sur du compute classique, elle est recalculée entièrement.
3. `foreachBatch` est **at-least-once** : MERGE par clé ou `txnAppId` / `txnVersion` pour l'idempotence.
4. Un watermark ne « jette » pas ce qui est dans le seuil. Au-delà du seuil, le traitement n'est simplement plus garanti.
5. L'AQE ne corrige pas le skew d'un `groupBy` : il faut du salting.
6. Les deletion vectors ne suppriment rien physiquement sans `REORG … PURGE` + `VACUUM`.
7. `system.compute.node_timeline` ne contient ni le serverless ni les SQL warehouses.
8. Une alerte qui se déclenche ne fait pas échouer la tâche d'alerte.
9. La pseudonymisation (hachage) reste soumise au RGPD.
10. `ALTER TABLE … CLUSTER BY` ne réécrit pas les données existantes : il faut `OPTIMIZE FULL`.

## 4. Le jour J
- 60 questions en 120 min, soit **2 min par question**. Les scénarios sont longs : lis d'abord la **question** (la dernière phrase), puis le scénario.
- Repère la contrainte : *minimal code*, *lowest cost*, *exactly-once*, *governed*, *at scale*, *without rewriting*.
- Méfie-toi des réponses qui étaient justes en 2024 (ZORDER, DLT, `APPLY CHANGES`, DBFS, partitionnement par défaut).
