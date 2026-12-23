# Fiche de synthèse — Databricks DE Professional (à relire à J-2)

> Le condensé des 9 [fiches topics](README.md#fiches-par-topic). Les bases de l'Associate sont supposées acquises (voir sa [fiche de synthèse](../01-databricks-de-associate/fiche-synthese.md)).
> À relire avec ta fiche d'erreurs ([suivi.md](suivi.md)). L'examen est **en anglais** : les mots-clés sont laissés en anglais.

## Les principes en une page

| Topic | Le principe en une phrase | L'image à retenir |
|---|---|---|
| [01 — Code Python & SQL](topics/01-code-python-sql.md) (23 %) | La réponse la plus gérée gagne : natif > UDF, pipeline déclaratif > Structured Streaming, environnement serverless > libraries/init scripts, bundle > copie manuelle ; on ne prend la main que si l'énoncé l'exige. | Une usine automatisée : les machines (fonction native, pipeline déclaratif, environnement serverless, bundle) produisent en série, réglées et contrôlées d'avance ; l'opérateur ne passe en manuel (UDF, Structured Streaming, init script, copie à la main) que pour la pièce sur mesure que le cahier des charges impose. |
| [02 — Ingestion & Acquisition](topics/02-ingestion-acquisition.md) (12 %) | Chaque outil répond à un verbe (regarder sur place, copier en continu, donner à lire, calculer ensemble) ; la source et la contrainte choisissent le verbe. | La maison du partenaire : Federation regarde par la fenêtre, Lakeflow Connect déménage les meubles au fil de l'eau, OpenSharing prête une clé en lecture seule, Clean Room loue une salle neutre. |
| [03 — Data Manipulation](topics/03-data-manipulation.md) (12 %) | La réponse correcte rend explicite ce que le défaut cache : cadre `ROWS`, `NOT EXISTS`, `grouping()`, `cast`, `try_*` / `failOnError => false`, quarantaine, streaming table pour l'inférence par ligne. | Les réglages par défaut sont des pièges, comme ceux d'un appareil photo en mode auto : le cadre `RANGE` additionne les ex aequo, `NOT IN` ne renvoie rien dès qu'un NULL est dans la liste, le NULL de `ROLLUP` se confond avec un vrai NULL, le JSON reste une chaîne, une erreur fait tomber toute la requête, une MV ré-infère tout. La bonne réponse passe en manuel sur le réglage qui compte. |
| [04 — Monitoring & Alerting](topics/04-monitoring-alerting.md) (10 %) | Surveiller, c'est requêter en SQL des données gouvernées (tables système, event log) ; être prévenu, c'est une alerte ou une notification native, jamais du polling. | L'avion : tables système et event log = boîte noire (tout, mais en retard) ; UI et API = tableau de bord (l'instant présent, 60 jours) ; alertes et health rules = sirène qui n'arrête pas l'avion ; seul le timeout coupe le moteur. |
| [05 — Cost & Performance](topics/05-cost-performance.md) (15 %) | Payer moins, c'est lire moins, réécrire moins et éteindre plus tôt ; sur les tables managées, Databricks fait la maintenance, toi tu choisis la technique. | Une bibliothèque : liquid clustering = rayons, deletion vectors = post-it « retiré », CDF = journal des modifications, disk cache = pile sur ton bureau, Predictive Optimization = bibliothécaire de nuit. |
| [06 — Security & Compliance](topics/06-security-compliance.md) (8 %) | Accès : des groupes et le strict nécessaire ; à l'échelle : governed tags + ABAC ; conformité : savoir si la donnée est cachée (masque), pseudonymisée, anonymisée ou effacée (`DELETE` → `REORG ... APPLY (PURGE)` → `VACUUM`). | Un immeuble de bureaux : badges aux équipes (groupes), étiquette rouge qui baisse le rideau partout, même dans les salles construites demain (governed tag + ABAC), broyeuse qui ne détruit que les papiers jetés depuis plus de 7 jours (`VACUUM` et sa rétention). |
| [07 — Data Governance](topics/07-governance.md) (5 %) | Unity Catalog gouverne avec deux leviers : des métadonnées (commentaires, tags) pour trouver les données, et des droits qui descendent la hiérarchie. | Une bibliothèque : commentaire = quatrième de couverture, tag = étiquette de rayon, `BROWSE` = vitrine ; la clé d'un étage ouvre toutes ses salles, même futures, et on ne condamne pas une seule porte. |
| [08 — Debugging & Deploying](topics/08-debugging-deploying.md) (10 %) | Diagnostiquer avec l'outil adapté au compute et à la période, réparer seulement ce qui a cassé, déployer jobs et code par un bundle. | Un garage : carnet d'entretien (tables système) sur des mois, valise de diagnostic (Spark UI, query profile) pour la panne du jour, on ne change que la pièce cassée (repair), les voitures neuves sortent de l'usine selon un plan (bundle). |
| [09 — Data Modeling](topics/09-data-modeling.md) (5 %) | Ranger chaque table selon son accès (clustering ; partition seulement au grain grossier sur une très grosse table) et la compacter, puis servir l'analyse par une étoile gold, des materialized views pour le pré-calcul et des metric views pour définir chaque métrique une seule fois. | Une cuisine de restaurant : garde-manger rangé par usage (clustering), plat préparé d'avance (materialized view), recette officielle (metric view). |

## 1. Les réflexes « si la question dit X → réponds Y »

### Code, pipelines, streaming (S1 — 23 %)
| La question dit… | Réponse attendue |
|---|---|
| Source append-only, latence faible, chaque ligne une fois | **Streaming table** |
| Agrégat qui doit refléter des mises à jour tardives ou des suppressions en amont | **Materialized view** (incrémentale seulement en serverless) |
| MV qui ne doit jamais retomber en recalcul complet coûteux | `REFRESH POLICY INCREMENTAL STRICT` (échec si non incrémentalisable) ; `INCREMENTAL` seul se replie sur un full refresh |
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
| Lancer un job quand des fichiers arrivent / quand une table amont change | **File arrival trigger** (+ Auto Loader `availableNow`) / **table update trigger** (25 tables max, file events au-delà de 10) ; pas un cron qui scrute |
| Job toujours actif | **Continuous trigger** (seul, sans override de paramètres) ; `max_concurrent_runs` = 1 par défaut, queue jusqu'à 48 h |
| Pipeline rafraîchi chaque heure au moindre coût | Pipeline **triggered** (défaut) lancé par un job planifié ; continuous = compute toujours allumé |

### Ingestion et partage (S2 — 12 %)
| La question dit… | Réponse attendue |
|---|---|
| CDC depuis SQL Server, MySQL ou PostgreSQL avec un minimum de code | **Lakeflow Connect** (gateway sur compute classique, qui tourne en continu) |
| Interroger une base externe sans copier | **Lakehouse Federation** (query federation = pushdown JDBC ; catalog federation = lecture directe du stockage) |
| Partager avec une autre organisation sur Databricks | **OpenSharing D2D** (identifiant de partage ; notebooks, volumes et modèles en D2D seulement) |
| Partager avec un client hors Databricks | **OpenSharing D2O** (bearer token ou fédération OIDC) |
| Calcul conjoint sans exposer les données brutes | **Clean Rooms** (tous les participants sur Databricks, notebooks approuvés, 10 collaborateurs max ; cloud = celui du créateur, région au choix) |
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
| Coût en $ par job | `system.billing.usage` × `list_prices` (`usage_quantity * pricing.default`, jointure sur `sku_name` + `cloud` **et** fenêtre de prix) ; toujours `SUM` |
| Coût du serverless par équipe | Usage policies → `custom_tags` |
| Qui a changé une permission | `system.access.audit` |
| Historique des runs au-delà de 60 jours | `system.lakeflow.*` (395 jours) |
| Lignes rejetées par les expectations | Event log, `flow_progress.data_quality` |
| Statut d'un run maintenant, depuis un script | Jobs API / CLI / SDK (`state` est déprécié au profit de `status`) |
| Statut, durées et métriques des runs d'un job, à l'écran (objectif S4.5) | **UI Lakeflow Jobs** (liste des runs, graphe, onglet Metrics) ou Jobs API |
| Être prévenu quand une métrique franchit un seuil (« Lakehouse alerts », objectif S4.4) | **Alerte Databricks SQL** (requête + condition + planning + destination) |
| Surveiller la qualité d'un agent IA (objectif S4.4) | `mlflow.genai.evaluate` + juges LLM, scorers en production, puis **alerte SQL** sur le taux |
| Brancher un job selon une alerte | La tâche d'alerte réussit même si l'alerte se déclenche : brancher avec **If/else** |
| Job trop long ou backlog de streaming | **Health rules** (`RUN_DURATION_SECONDS`, `STREAMING_BACKLOG_*`) : préviennent sans tuer |
| Surveiller la fraîcheur de centaines de tables | **Anomaly detection** au niveau du schéma |

### Coût et performance (S5 — 15 %)
| La question dit… | Réponse attendue |
|---|---|
| Nombreux petits MERGE, UPDATE ou DELETE | **Deletion vectors** |
| Suppression physique (RGPD) avec deletion vectors | `REORG TABLE … APPLY (PURGE)` puis `VACUUM` (rétention = `delta.deletedFileRetentionDuration`) |
| Colonnes de filtre connues | `CLUSTER BY (cols)` (4 clés max) |
| Colonnes de filtre inconnues ou changeantes | `CLUSTER BY AUTO` (UC managée + PO + DBR 15.4+) |
| Nouvelles clés de clustering sur une table existante | `OPTIMIZE … FULL` (DBR 16+) |
| Table de moins de 1 To | Ne pas partitionner (liquid clustering de 1 à 100 To, partitions ≥ 1 Go) |
| Moins de maintenance des tables | Tables UC **managées** + Predictive Optimization |
| Propager les changements ligne à ligne en aval | **CDF** (`table_changes`, `readChangeFeed`), ignorer `update_preimage` |
| Fichiers lus = fichiers totaux dans le query profile | Data skipping raté (clustering, stats sur les 32 premières colonnes) |
| Sort-merge avec une petite table | Broadcast |
| Skew sur une jointure `FULL OUTER` | L'AQE ne découpe aucun côté : clé chaude à part ou salting |
| Relire souvent les mêmes fichiers | **Disk cache** (SSD local, automatique sur les workers à SSD et les SQL warehouses ; `CACHE SELECT` est ignoré aujourd'hui) |

### Sécurité et conformité (S6 — 8 %) et gouvernance (S7 — 5 %)
| La question dit… | Réponse attendue |
|---|---|
| Relancer un job sans pouvoir le modifier | **CAN MANAGE RUN** |
| Choisir un service principal comme run-as | CAN MANAGE ou IS OWNER sur le job **+** rôle **« Service principal: User »** sur le SP (pas `CAN_USE`) |
| Voir les requêtes des autres sur un warehouse | **CAN MONITOR** (au-dessus de CAN USE) |
| Masquer toutes les colonnes PII, tables futures comprises | **ABAC** (governed tag + `CREATE POLICY`) |
| Détecter automatiquement les PII | **Data classification** (tags `class.*`, résultats dans `system.data_classification.results`) |
| Pipeline ciblé par une politique de masquage | Ses MV et streaming tables stockent des valeurs masquées : mettre son identité dans `EXCEPT` |
| Lire en streaming une table masquée ou filtrée | Le masque s'applique à chaque lecture : la cible stocke des valeurs masquées ; sur **dedicated compute**, streaming non supporté |
| Hachage, tokenisation, chiffrement | **Pseudonymisation** (encore des données personnelles au sens du RGPD) |
| Anonymisation | Suppression + généralisation (k-anonymity) |
| Droit à l'effacement | DELETE en bronze puis propagation → `REORG PURGE` si deletion vectors → `VACUUM` après la rétention ; streams en aval : `skipChangeCommits` |
| Rendre une table trouvable | Commentaires + tags (`information_schema.table_tags`) ; certification = tag système `system.certification_status` |
| Voir ce qui existe et demander l'accès, sans lire | `BROWSE` sur le catalog |
| Gérer les droits d'un schéma sans lire les données | `MANAGE` sur le schéma |
| Grant sur un catalog | Hérité par tous les schémas et objets, **y compris futurs** ; un grant sur le metastore n'est pas hérité |
| Retirer un droit hérité sur une seule table | Impossible (pas de DENY) : restructurer les grants ou les schémas |
| Lire une vue sans accès aux tables sous-jacentes | `SELECT` sur la vue + `USE CATALOG` / `USE SCHEMA` suffisent (droits du propriétaire de la vue) |
| Le propriétaire des tables quitte l'entreprise | Les objets restent à son nom (orphelins) : propriétaire du schéma ou du catalog, `MANAGE` ou metastore admin les réattribue à un groupe |

### Debug et déploiement (S8 — 10 %) et modélisation (S9 — 5 %)
| La question dit… | Réponse attendue |
|---|---|
| Diagnostiquer un run précis / sur des mois / en serverless | Spark UI / tables système / query profile |
| Le cluster ne démarre pas | Event log ; pour un init script, il faut que la log delivery ait été configurée **avant** |
| Permission denied dans un job | Regarder le **Run as** : le GRANT va à l'identité qui exécute |
| Relancer seulement ce qui a échoué, avec un autre paramètre | **Repair run** + surcharge de paramètres (réglages actuels du job, paramètres du run d'origine sauf surcharge) |
| Relancer une tâche réussie et tout son aval (API) | `rerun_tasks` + `rerun_dependent_tasks: true` (combinable aussi avec `rerun_all_failed_tasks`) |
| Deuxième repair du même run | `latest_repair_id` obligatoire |
| Reprendre en bundle un job créé dans l'UI | `bundle generate` → `deployment bind` → `plan` → `deploy` (deploy avant bind = doublon) |
| Mettre à jour le Git folder de prod | La CI (SP en **Can Manage**) lance `databricks repos update` ; les utilisateurs n'ont que Can Run |
| ConcurrentAppendException sur des MERGE parallèles | Prédicats disjoints, ou row-level concurrency (deletion vectors + table non partitionnée + DBR 14.3) |
| Une métrique calculée différemment dans chaque dashboard | **Metric view** (requêtée avec `MEASURE()`), plus des MV pour la vitesse |
| Clé substitut dans une dimension | IDENTITY (BIGINT, unique, avec trous, pas dans une MV) ; sinon clé naturelle stable |
| PK/FK pour aider l'optimiseur | Contraintes informatives + `RELY` |

## Carte des chiffres

Tous les « Chiffres à connaître » des topics, sans doublon, triés par thème. Le topic indique où le chiffre est expliqué.

| Chiffre | Ce que c'est | Topic |
|---|---|---|
| **Examen** | | |
| 60 / 120 min | Questions notées / durée, soit 2 min par question | [README](README.md) |
| 23 / 12 / 12 / 10 / 15 / 8 / 5 / 10 / 5 % | Poids de S1 à S9 (~14 / 7 / 7 / 6 / 9 / 5 / 3 / 6 / 3 questions) | tous |
| **Code, jobs, compute serverless** | | |
| 1 GiB | Mémoire d'une sandbox UDF serverless, non configurable | [01](topics/01-code-python-sql.md) |
| ~100x | Gain annoncé d'une Pandas UDF sur une Python UDF | [01](topics/01-code-python-sql.md) |
| 10 000 | Lignes par lot Arrow (`maxRecordsPerBatch`), sans effet en serverless | [01](topics/01-code-python-sql.md) |
| < 1 min / 4 à 6 min | Démarrage serverless performance optimized / standard | [01](topics/01-code-python-sql.md), [05](topics/05-cost-performance.md) |
| 16 → 32 Go | Mémoire REPL du notebook serverless, Standard → High memory | [01](topics/01-code-python-sql.md) |
| 7 jours | Durée max d'un run serverless | [01](topics/01-code-python-sql.md) |
| 1 | `concurrency` d'un For each et `max_concurrent_runs` d'un job, par défaut | [01](topics/01-code-python-sql.md) |
| 5 000 car. / 48 Ko / 10 000 car. | Entrée d'un For each : zone *Inputs* / task value / job parameter | [01](topics/01-code-python-sql.md) |
| 48 h | Attente max d'un run en queue | [01](topics/01-code-python-sql.md) |
| 0 | `max_retries` (−1 = illimité) et `timeout_seconds` par défaut (0 = pas de timeout) | [01](topics/01-code-python-sql.md), [04](topics/04-monitoring-alerting.md) |
| 5 / 12 000 | Triggers max par job / triggers actifs max par workspace | [01](topics/01-code-python-sql.md) |
| 25 (10) | Tables max d'un table update trigger (au-delà de 10 : file events requis) | [01](topics/01-code-python-sql.md) |
| 50 / 10 000 | Sans file events : jobs file arrival par workspace / fichiers par chemin | [01](topics/01-code-python-sql.md) |
| ~1 min | Fréquence de contrôle d'un file arrival trigger | [01](topics/01-code-python-sql.md) |
| `1e-5` / `1e-8` | `rtol` / `atol` par défaut d'`assertDataFrameEqual` | [01](topics/01-code-python-sql.md) |
| 15/04/2024 | Queue activée par défaut pour les jobs créés dans l'UI | [01](topics/01-code-python-sql.md) |
| **Pipelines, streaming, ingestion** | | |
| 2 jours | Rétention des tombstones AUTO CDC | [01](topics/01-code-python-sql.md) |
| 2 h | Cluster gardé après un run manuel de pipeline | [01](topics/01-code-python-sql.md) |
| 4 s / 1 min / 10 min | `pipelines.trigger.interval` par défaut (streaming / complet sur Delta / sources non Delta), mode continu | [01](topics/01-code-python-sql.md) |
| 50 Go ou 1 000 fichiers | Échantillon d'inférence de schéma Auto Loader | [01](topics/01-code-python-sql.md) |
| 1 000 | `maxFilesPerTrigger` par défaut (source Delta et Auto Loader) | [02](topics/02-ingestion-acquisition.md) |
| 30 jours | `cloudFiles.cleanSource.retentionDuration` par défaut ; purge du staging volume de la gateway Lakeflow Connect | [02](topics/02-ingestion-acquisition.md) |
| 7 jours | Fréquence minimale d'un stream Auto Loader en file events | [02](topics/02-ingestion-acquisition.md) |
| 9093 | Port Kafka d'Event Hubs | [02](topics/02-ingestion-acquisition.md) |
| 2 MB/s, 20 | Kinesis EFO : débit par shard et par consumer / consumers max par stream | [02](topics/02-ingestion-acquisition.md) |
| 250 | Tables max par pipeline Lakeflow Connect | [02](topics/02-ingestion-acquisition.md) |
| 5.7.44 / 13 | Versions minimales MySQL / PostgreSQL pour Lakeflow Connect | [02](topics/02-ingestion-acquisition.md) |
| 2012 / 2012 SP1 CU3 | SQL Server minimal pour Change Tracking / pour CDC (Enterprise avant 2016) | [02](topics/02-ingestion-acquisition.md) |
| 2023.40 | Version minimale d'un SQL warehouse Pro ou Serverless pour Federation | [02](topics/02-ingestion-acquisition.md) |
| 1.9.2 | Client Iceberg recommandé pour l'API REST d'UC | [02](topics/02-ingestion-acquisition.md) |
| **Partage** | | |
| 1 an, 2 tokens | Durée max d'un token D2O ; tokens actifs pendant une rotation | [02](topics/02-ingestion-acquisition.md) |
| 10 / 100 | Collaborateurs max d'une clean room (créateur inclus) / clean rooms par metastore | [02](topics/02-ingestion-acquisition.md) |
| 30 jours | Conservation des output tables d'une clean room | [02](topics/02-ingestion-acquisition.md) |
| **Manipulation et IA** | | |
| N+1 / 2^N | Ensembles produits par `ROLLUP` / `CUBE` sur N colonnes | [03](topics/03-data-manipulation.md) |
| 10 Mo / 30 Mo | Seuil broadcast statique Spark / seuil AQE à l'exécution | [03](topics/03-data-manipulation.md), [05](topics/05-cost-performance.md) |
| 5 × médiane et > 256 Mo | Partition skewée pour l'AQE (les deux conditions) | [03](topics/03-data-manipulation.md), [05](topics/05-cost-performance.md) |
| p90, p99 / 10, p99,9 / 100 | Bin size d'un range join sur des intervalles skewés : le max des trois | [03](topics/03-data-manipulation.md) |
| Base 0 / base 1 | `arr[0]` et `payload:items[0]` / `element_at(arr, 1)` | [03](topics/03-data-manipulation.md) |
| 128 Mio (16 Mio) | Taille max d'une valeur `VARIANT` (DBR ≤ 17.1) | [03](topics/03-data-manipulation.md) |
| 16 Mo | Au-delà, enregistrement corrompu à l'ingestion `singleVariantColumn` | [03](topics/03-data-manipulation.md) |
| 2 à 20 / 2 à 500 | Labels de `ai_classify` v1.0 / v2.x | [03](topics/03-data-manipulation.md) |
| 500 pages, 100 Mo | Limites de `ai_parse_document` | [03](topics/03-data-manipulation.md) |
| 50 mots / 0.0 | Longueur par défaut d'`ai_summarize` / `temperature` par défaut de `modelParameters` | [03](topics/03-data-manipulation.md) |
| 11 juin 2026 | GA d'`ai_classify` et `ai_extract` | [03](topics/03-data-manipulation.md) |
| 15 min, 20 scorers | Monitoring de production MLflow : fréquence par défaut, scorers max par expérience | [03](topics/03-data-manipulation.md) |
| **Monitoring** | | |
| 12 h | Latence typique de `billing.usage` (lignes `ORIGINAL`) | [04](topics/04-monitoring-alerting.md) |
| 1 h | Latence de `lakeflow.*`, `query.history`, `warehouse_events`, `compute.*`, `alert_evaluation_history` ; une ligne de timeline couvre au plus 1 h | [04](topics/04-monitoring-alerting.md), [08](topics/08-debugging-deploying.md) |
| 5 min | Latence de `system.lakeflow.pipeline_events` | [04](topics/04-monitoring-alerting.md) |
| 395 jours | Rétention par défaut des tables système (`lakeflow.*`, lineage…) | [04](topics/04-monitoring-alerting.md), [07](topics/07-governance.md), [08](topics/08-debugging-deploying.md) |
| 30 à 3 650 jours | Rétention réglable par un account admin | [04](topics/04-monitoring-alerting.md) |
| 60 jours | Historique des runs dans l'UI et l'API ; event log du compute | [04](topics/04-monitoring-alerting.md), [08](topics/08-debugging-deploying.md) |
| 48 h | Graphe des runs terminés ; profondeur de l'onglet Metrics streaming | [04](topics/04-monitoring-alerting.md) |
| 5 | Derniers runs dans la liste des jobs ; *Top 5 error types* | [04](topics/04-monitoring-alerting.md) |
| 7 jours | VACUUM des tables système : retard maximal d'un stream qui les lit | [04](topics/04-monitoring-alerting.md) |
| 2.2 / 2.0 | Version de la Jobs API / de la Pipelines API | [04](topics/04-monitoring-alerting.md) |
| 20 / 25 | `limit` de `runs/list` : défaut / maximum | [04](topics/04-monitoring-alerting.md) |
| 5 Mo | Sortie renvoyée par `runs/get-output` | [04](topics/04-monitoring-alerting.md) |
| 1 000 | `max_results` maximal de `list-pipeline-events` | [04](topics/04-monitoring-alerting.md) |
| 250 | Runs d'alerte actifs simultanés par workspace (au-delà, évaluation sautée) | [04](topics/04-monitoring-alerting.md) |
| 3 | Destinations système par type d'événement d'un job ou d'une tâche | [04](topics/04-monitoring-alerting.md) |
| 10 min / 30 min | Moyenne du backlog avant notification / intervalle de renvoi | [04](topics/04-monitoring-alerting.md) |
| 50 / 24 h | Schémas activables d'un coup pour l'anomaly detection / fenêtre du contrôle de complétude | [04](topics/04-monitoring-alerting.md) |
| `workspace_id = 0` | Événement de niveau compte dans les tables système | [04](topics/04-monitoring-alerting.md) |
| **Stockage, layout, performance** | | |
| 7 jours | `delta.deletedFileRetentionDuration` (fenêtre avant `VACUUM`) et fenêtre d'`UNDROP` | [05](topics/05-cost-performance.md), [06](topics/06-security-compliance.md), [09](topics/09-data-modeling.md) |
| 30 jours | `delta.logRetentionDuration` par défaut | [06](topics/06-security-compliance.md) |
| 14 jours | Retour arrière possible après `SET MANAGED` (`UNSET MANAGED`) | [05](topics/05-cost-performance.md) |
| 4 | Clés de liquid clustering au maximum | [05](topics/05-cost-performance.md), [09](topics/09-data-modeling.md) |
| < 10 To | En dessous, trop de clés dégrade les filtres sur une seule colonne | [05](topics/05-cost-performance.md), [09](topics/09-data-modeling.md) |
| < 1 To / 1 à 100 To / ≥ 100 To | Pas de partition / liquid clustering / partition envisageable ; ≥ 1 Go par partition | [05](topics/05-cost-performance.md), [09](topics/09-data-modeling.md) |
| 32 | Colonnes avec stats de data skipping par défaut | [05](topics/05-cost-performance.md), [09](topics/09-data-modeling.md) |
| 16 × la cible | Volume d'une transaction pour clusteriser à l'écriture | [05](topics/05-cost-performance.md), [09](topics/09-data-modeling.md) |
| 64 Mo / 256 Mo → 1 Go | Taille de fichier cible : managée UC < 640 Go / autotunée < 2,56 To → ≥ 10 To ; `delta.targetFileSize` prioritaire, `autoCompact = true` 128 Mo | [05](topics/05-cost-performance.md), [09](topics/09-data-modeling.md) |
| 128 Mo | Cible fixe de l'auto compaction en mode `true` / `legacy` | [05](topics/05-cost-performance.md), [09](topics/09-data-modeling.md) |
| ½ | Part maximale du SSD local utilisée par le disk cache | [05](topics/05-cost-performance.md) |
| 24 h | Durée des caches de résultats local et remote | [05](topics/05-cost-performance.md) |
| 7 jours | Durée max d'un `df.cache()` serverless et du cache de l'éditeur SQL | [05](topics/05-cost-performance.md) |
| 200 / 64 Mo | `spark.sql.shuffle.partitions` par défaut / taille conseillée après fusion AQE | [05](topics/05-cost-performance.md) |
| 2 s | En dessous, Photon apporte peu | [05](topics/05-cost-performance.md) |
| 10 min / 45 min | Auto stop par défaut : warehouse serverless / pro et classic | [05](topics/05-cost-performance.md) |
| 10 à 43 200 min | Plage de l'auto-termination d'un cluster ; `0` = désactivée | [05](topics/05-cost-performance.md) |
| 1 000 | Requêtes max dans la file d'un SQL warehouse | [05](topics/05-cost-performance.md) |
| 10 sources, 1 min | Limites de `TRIGGER ON UPDATE` d'une MV | [09](topics/09-data-modeling.md) |
| 72 h, 31 jours, 8 semaines | Bornes de `SCHEDULE EVERY` d'une MV | [09](topics/09-data-modeling.md) |
| 1.1 | Version de la spec YAML des metric views (pas une révision de la vue) | [09](topics/09-data-modeling.md) |
| **Sécurité et gouvernance** | | |
| 20 | Principals max dans `TO` + `EXCEPT` d'une policy ABAC | [06](topics/06-security-compliance.md) |
| 6 / 3 | Conditions `MATCH COLUMNS` max : filtre / masque | [06](topics/06-security-compliance.md) |
| 100 / 100 / 50 | Policies max par catalogue / schéma / table | [06](topics/06-security-compliance.md) |
| 5 | Policies empilées max par requête sur une vue | [06](topics/06-security-compliance.md) |
| 1 000 / 500 | Governed tags par compte / valeurs autorisées par tag | [06](topics/06-security-compliance.md), [07](topics/07-governance.md) |
| ~30 s | Propagation d'un changement de permission sur un governed tag | [07](topics/07-governance.md) |
| ~24 h | Scan incrémental d'une nouvelle table par la data classification | [06](topics/06-security-compliance.md) |
| ~6 jours + rétention | Délai typique, non garanti, d'effacement physique par l'Auto-TTL (en général < 3 j `DELETE` + 3 j `VACUUM`) | [06](topics/06-security-compliance.md) |
| 2 avr. / 28 avr. / 13 mai 2026 | GA des governed tags / GA de l'ABAC (notes de version) / annonce blog commune | [06](topics/06-security-compliance.md) |
| 50 / 1 000 | Tags par objet (propagés inclus) / tags de colonnes par table | [07](topics/07-governance.md) |
| 256 | Caractères max d'une clé ou d'une valeur de tag | [07](topics/07-governance.md) |
| 1 | Colonne par `ALTER TABLE ... SET TAGS` | [07](topics/07-governance.md) |
| 1er sept. 2024 | Début du lineage conservé | [07](topics/07-governance.md) |
| 365 / 90 jours | Conservation des demandes d'accès / délai pour réintégrer un utilisateur supprimé avec ses permissions | [07](topics/07-governance.md) |
| **Debug et déploiement** | | |
| 2 tâches | Minimum pour un repair (sinon Run now) | [04](topics/04-monitoring-alerting.md), [08](topics/08-debugging-deploying.md) |
| 2e réparation | `latest_repair_id` devient obligatoire | [08](topics/08-debugging-deploying.md) |
| 20 min | Timeout par défaut de `jobs repair-run` / `run-now` (CLI) | [08](topics/08-debugging-deploying.md) |
| 10 000 lignes | Export CSV / Excel de l'event log du compute | [08](topics/08-debugging-deploying.md) |
| 30 jours (100) | Compute terminé supprimé après sa terminaison (sauf épinglé, 100 max) | [08](topics/08-debugging-deploying.md) |
| 5 min / 1 min | Fréquence de la cluster log delivery / collecte des Metrics du compute | [08](topics/08-debugging-deploying.md) |
| Max ≥ 1,5 × p75 | Seuil de skew dans *Summary Metrics* de la Spark UI | [08](topics/08-debugging-deploying.md) |
| 1 GB / 2 GB / 4 GB | Git folder : branche de travail / mémoire / écritures disque par opération Git | [08](topics/08-debugging-deploying.md) |
| 10 MB / 20 000 | Fichier non affichable au-delà / assets conseillés au plus par Git folder | [08](topics/08-debugging-deploying.md) |
| **Versions (DBR, environnements, CLI)** | | |
| DBR 10.4 LTS | `QUALIFY`, `session_window` | [03](topics/03-data-manipulation.md) |
| DBR 12.2 LTS | `UNPIVOT`, `GROUP BY ALL` ; DV avec Photon et lecture des DV ; PO ; filtres et masques manuels sur standard | [03](topics/03-data-manipulation.md), [05](topics/05-cost-performance.md), [06](topics/06-security-compliance.md) |
| DBR 13.1 | `availableNow` pour Kinesis | [02](topics/02-ingestion-acquisition.md) |
| DBR 13.3 LTS | `read_kafka` ; minimum Lakehouse Federation ; `dataSkippingStatsColumns` ; écriture dans une table liquid ; `SET TAGS` / `UNSET TAGS` | [02](topics/02-ingestion-acquisition.md), [05](topics/05-cost-performance.md), [07](topics/07-governance.md) |
| DBR 14.2 | `CACHE SELECT` ignoré | [05](topics/05-cost-performance.md) |
| DBR 14.3 LTS | File events ; `MERGE` avec DV sans Photon ; row-level concurrency ; `ANALYZE ... COMPUTE DELTA STATISTICS` | [02](topics/02-ingestion-acquisition.md), [05](topics/05-cost-performance.md), [08](topics/08-debugging-deploying.md) |
| DBR 15.1 | Bibliothèques à la racine DBFS désactivées par défaut | [01](topics/01-code-python-sql.md) |
| DBR 15.3 | Type `VARIANT` ; `singleVariantColumn` JSON ; dedicated ≤ 15.3 : le lecteur d'une vue doit avoir `SELECT` sur les sources | [03](topics/03-data-manipulation.md), [07](topics/07-governance.md) |
| DBR 15.4 LTS | Tables Delta avec `VARIANT` ; minimum des AI Functions ; liquid GA ; `CLUSTER BY AUTO` ; filtres et masques manuels sur dedicated | [03](topics/03-data-manipulation.md), [05](topics/05-cost-performance.md), [06](topics/06-security-compliance.md) |
| DBR 16.0 | `OPTIMIZE ... FULL` | [05](topics/05-cost-performance.md), [09](topics/09-data-modeling.md) |
| DBR 16.1 | Service credential UC pour Kafka, Kinesis, Pub/Sub ; `SET TAG ON`, `COMMENT ON COLUMN` | [02](topics/02-ingestion-acquisition.md), [07](topics/07-governance.md) |
| DBR 16.2 / 16.3 | `transformWithState` / batch UC Python UDF sur classic, `COMMENT ON` d'une MV | [01](topics/01-code-python-sql.md), [07](topics/07-governance.md) |
| DBR 16.4 LTS | Minimum ABAC (sinon serverless) ; metric views ; tables Iceberg managées ; `DROP FEATURE deletionVectors` ; streaming sur les tables système ; `singleVariantColumn` CSV et XML | [04](topics/04-monitoring-alerting.md), [05](topics/05-cost-performance.md), [06](topics/06-security-compliance.md), [09](topics/09-data-modeling.md) |
| DBR 17.3 LTS | `SET MANAGED` ; `REFRESH POLICY` des MV ; `materialization` et exemples YAML 1.1 des metric views ; Iceberg reads V3 sur ST et MV ; RocksDB par défaut ; variant shredding ; futur minimum des AI Functions ; Auto-TTL | [01](topics/01-code-python-sql.md), [02](topics/02-ingestion-acquisition.md), [03](topics/03-data-manipulation.md), [05](topics/05-cost-performance.md), [06](topics/06-security-compliance.md), [09](topics/09-data-modeling.md) |
| DBR 18 LTS / 18.1 | Iceberg v3 / `REPLACE PARTITIONED BY WITH CLUSTER BY`, `OPTIMIZE ... FULL WHERE`, `CREATE GOVERNED TAG`, file events automatiques, stats sur variant | [02](topics/02-ingestion-acquisition.md), [03](topics/03-data-manipulation.md), [07](topics/07-governance.md), [09](topics/09-data-modeling.md) |
| DBR 18.2+ | Version recommandée pour les AI Functions | [03](topics/03-data-manipulation.md) |
| DBR 19 | CDF automatique (row tracking) ; `hmac()` ; policies ABAC sur les vues ; vues `*_by_principal` | [02](topics/02-ingestion-acquisition.md), [04](topics/04-monitoring-alerting.md), [06](topics/06-security-compliance.md) |
| Env. 4 / 5 / 6 | Environnement serverless : `transformWithState` / `df.cache()` en preview / `SECRETS` des UC UDF | [01](topics/01-code-python-sql.md) |
| Spark 3.5 / 4.0 (DBR 17.0) | `assertDataFrameEqual` et `useArrow` / options `ignore*` | [01](topics/01-code-python-sql.md) |
| CLI 0.241.0 | `performance_target` dans un bundle | [01](topics/01-code-python-sql.md) |

## Retraits et renommages

Table unique pour la certification : les autres fichiers y renvoient. Sur l'examen d'octobre 2026, c'est toujours le **nouveau** nom qui est la bonne réponse.

| Ancien nom ou ancienne pratique | Nouveau nom ou statut | Topic |
|---|---|---|
| Programme en 10 sections | 9 sections, nouvelles pondérations (guide du 9 oct. 2026) | [README](README.md) |
| DLT (Delta Live Tables) | Lakeflow Spark Declarative Pipelines (« Lakeflow Pipelines ») | [01](topics/01-code-python-sql.md) |
| `APPLY CHANGES INTO` / `dlt.apply_changes` | **AUTO CDC** / `dp.create_auto_cdc_flow` (même signature) | [01](topics/01-code-python-sql.md) |
| Databricks Asset Bundles (DABs) | Declarative Automation Bundles | [08](topics/08-debugging-deploying.md) |
| Moteur Terraform des bundles | Retiré en CLI 1.20.0 (épingler 1.19 pour le garder) | [08](topics/08-debugging-deploying.md) |
| Repos | Git folders | [08](topics/08-debugging-deploying.md) |
| Delta Sharing | **OpenSharing** (renommé en juin 2026) | [02](topics/02-ingestion-acquisition.md) |
| Tokens D2O sans expiration | Expiration forcée le **25/02/2027** | [02](topics/02-ingestion-acquisition.md) |
| `ignoreChanges` | Déprécié : `skipChangeCommits` ou CDF | [02](topics/02-ingestion-acquisition.md) |
| Trigger `once` | Déprécié : `availableNow` | [01](topics/01-code-python-sql.md) |
| `USER_ISOLATION` / `SINGLE_USER` | Alias legacy de `DATA_SECURITY_MODE_STANDARD` / `_DEDICATED` | [01](topics/01-code-python-sql.md) |
| Delta cache (DBIO cache) | Disk cache ; `CACHE SELECT` ignoré depuis DBR 14.2 | [05](topics/05-cost-performance.md) |
| `VACUUM ... RETAIN n HOURS` | Absent de la syntaxe documentée (`VACUUM t { {FULL \| LITE} \| DRY RUN }`) : la rétention vient de `delta.deletedFileRetentionDuration` | [05](topics/05-cost-performance.md) |
| ZORDER et partitionnement par défaut | Liquid clustering (`CLUSTER BY`, `CLUSTER BY AUTO`) | [05](topics/05-cost-performance.md) |
| Budget policy (`budget_policy_id`) | Usage policy (`usage_policy_id`) | [04](topics/04-monitoring-alerting.md) |
| Champ `state` de la Jobs API | Déprécié : lire `status` | [04](topics/04-monitoring-alerting.md) |
| Lakehouse Monitoring | Data profiling (data quality monitoring) | [04](topics/04-monitoring-alerting.md) |
| « Lakehouse alerts » (libellé du guide) | Alertes Databricks SQL | [04](topics/04-monitoring-alerting.md) |
| Mosaic AI Agent Evaluation (`mlflow.evaluate`, MLflow 2) | `mlflow.genai.evaluate` (MLflow 3) | [03](topics/03-data-manipulation.md) |
| `current_user()` | Alias déprécié de `session_user()` | [06](topics/06-security-compliance.md) |
| Clé `dimensions` des metric views | `fields` (préféré ; `dimensions` accepté) | [09](topics/09-data-modeling.md) |

## Les 10 pièges qui coûtent le plus

1. Les examens blancs d'avant octobre 2026 utilisent l'ancien programme (voir [Retraits et renommages](#retraits-et-renommages)).
2. La MV n'est incrémentale **qu'en serverless**. Sur du compute classique, elle est recalculée entièrement.
3. `foreachBatch` est **at-least-once** : MERGE par clé ou `txnAppId` / `txnVersion` pour l'idempotence.
4. Un watermark ne « jette » pas ce qui est dans le seuil. Au-delà du seuil, le traitement n'est simplement plus garanti.
5. L'AQE ne corrige pas le skew d'un `groupBy` ni d'un `FULL OUTER JOIN` : il faut du salting ou traiter la clé chaude à part.
6. Les deletion vectors ne suppriment rien physiquement sans `REORG … PURGE` + `VACUUM`.
7. `system.compute.node_timeline` ne contient ni le serverless ni les SQL warehouses.
8. Une alerte qui se déclenche ne fait pas échouer la tâche d'alerte.
9. La pseudonymisation (hachage, tokenisation) reste soumise au RGPD.
10. `ALTER TABLE … CLUSTER BY` ne réécrit pas les données existantes : il faut `OPTIMIZE FULL`.

## Le jour J
- 60 questions en 120 min, soit **2 min par question**. Les scénarios sont longs : lis d'abord la **question** (la dernière phrase), puis le scénario.
- Repère la contrainte : *minimal code*, *lowest cost*, *exactly-once*, *governed*, *at scale*, *without rewriting*.
- Méfie-toi des réponses qui étaient justes en 2024 (ZORDER, DLT, `APPLY CHANGES`, DBFS, partitionnement par défaut).
