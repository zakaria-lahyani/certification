# Databricks Certified Data Engineer Professional

**Examen cible : vendredi 16 juillet 2027** · Préparation : 12 semaines (26 avr. → 16 juil.) · ~92 h · 4e certification du plan, après DE Associate, FOCP et AZ-104 ; ensuite : [DP-750](../07-dp-750/README.md), qui recoupe fortement ce programme

## Fiche examen (guide officiel : nouvel examen publié le 9 oct. 2026)

| | |
|---|---|
| Questions | 60 QCM notés + questions non notées |
| Durée | 120 min |
| Prix | 200 USD + taxes, chaque tentative |
| Score de réussite | Non publié |
| Passage | En ligne surveillé ou en centre (Kryterion / Webassessor) |
| Langue | **Anglais uniquement** |
| Expérience recommandée | 1 an sur les tâches du programme |
| Validité | 2 ans, échéance ~juil. 2029 (recertification = repasser l'examen en vigueur) |

⚠️ **Le programme a changé le 9 oct. 2026** : 9 sections au lieu de 10, avec de nouvelles pondérations. La page web officielle affichait encore l'ancien découpage en déc. 2026. Le PDF du guide fait foi.
⚠️ La plupart des examens blancs du marché datent d'avant ce changement. Vérifie leur date et ignore les questions hors programme (DLT « classique », `APPLY CHANGES`, ZORDER comme réponse par défaut…). Anciens noms et retraits : table [Retraits et renommages](fiche-synthese.md#retraits-et-renommages).

## Programme officiel — ce que je dois préparer

### 1. Developing Code for Data Processing (Python & SQL) — 23 %
- [ ] Structure de projet Python pour **Declarative Automation Bundles** (ex-DABs), modulaire et compatible CI/CD
- [ ] Résoudre des conflits de dépendances (PyPI, wheels locaux, archives) en serverless, en pipeline et en bundle
- [ ] UDF Pandas, Python, SQL et **fonctions Unity Catalog**
- [ ] Pipelines streaming de production avec Lakeflow Pipelines et Auto Loader
- [ ] Créer et automatiser des ETL avec Lakeflow Jobs via l'UI, l'API et la CLI (S1.5 : création ; la surveillance des runs est en S4.5)
- [ ] **Streaming table vs materialized view** selon la latence, le coût et le rafraîchissement
- [ ] CDC avec **AUTO CDC** (ex-`APPLY CHANGES`) : SCD Type 1 et 2 via `stored_as_scd_type`
- [ ] Choisir entre Structured Streaming et Spark Declarative Pipelines selon les contraintes
- [ ] Jobs avec If/Else et For Each
- [ ] Choix du compute : environnements serverless, dépendances, *performance mode*, tâches high-memory, auto-optimisation (désactiver les retries)
- [ ] Tests unitaires et d'intégration : `assertDataFrameEqual`, `assertSchemaEqual`, `DataFrame.transform`
- [ ] Streaming avec état : **watermarks, output modes, `foreachBatch`, checkpoints** (exactly-once)

### 2. Data Ingestion & Acquisition — 12 %
- [ ] Formats Delta, Parquet, JSON, **Iceberg**, CSV, Binary ; sources Kafka, Kinesis, Pub/Sub et stockage cloud
- [ ] CDC incrémental avec Lakeflow Pipelines vers Delta ou Iceberg
- [ ] CDC depuis SQL Server, MySQL et PostgreSQL avec **Lakeflow Connect**
- [ ] **OpenSharing** (D2D et Databricks-to-Open) et **Clean Rooms**
- [ ] **Lakehouse Federation** : permissions UC et identifiants au niveau de la connexion

### 3. Data Manipulation — 12 %
- [ ] Fonctions de fenêtre, jointures et agrégations avancées (Spark SQL et PySpark)
- [ ] Type **VARIANT** : `parse_json`, `variant_get`, accès par chemin `:`
- [ ] Fonctions IA : `ai_query` pour enrichir ou classer dans un pipeline
- [ ] Expectations : mettre en quarantaine, supprimer ou faire échouer sur les mauvais enregistrements

### 4. Monitoring and Alerting — 10 %
- [ ] Tables système (`billing`, `compute`, `access`, `lakeflow`) pour les coûts, l'audit et le monitoring
- [ ] REST API, CLI et SDK pour analyser les jobs et pipelines
- [ ] Event log des pipelines (santé, qualité)
- [ ] S4.4 — Alertes Lakehouse (= alertes Databricks SQL) : métriques métier gouvernées, qualité des données et anomalies, usage et coûts, santé des SQL warehouses et des requêtes, audit et sécurité, **qualité d'un agent IA** (`mlflow.genai.evaluate`, scorers, puis alerte), branchement d'un job
- [ ] S4.5 — Surveiller le statut et les métriques des jobs avec l'**UI Lakeflow Jobs** et la Jobs API

### 5. Cost & Performance Optimization — 15 %
- [ ] Ce que les tables managées UC, **Predictive Optimization** et **Liquid Clustering** suppriment comme maintenance
- [ ] Choisir entre **deletion vectors**, Liquid Clustering et `CLUSTER BY AUTO` selon le profil d'accès
- [ ] Cache disque (Delta cache) pour les lectures répétées
- [ ] **Change Data Feed** pour l'incrémental en aval
- [ ] **Query profile** : data skipping, stratégie de jointure, shuffle
- [ ] Liquid Clustering vs partitionnement/ZORDER selon la taille de la table et les requêtes

### 6. Ensuring Data Security and Compliance — 8 %
- [ ] ACL en moindre privilège sur les objets UC et les ressources du workspace
- [ ] **ABAC avec governed tags** : filtres de lignes et masques de colonnes à l'échelle
- [ ] Anonymisation et pseudonymisation : hachage, tokenisation, suppression, généralisation
- [ ] Pipeline conforme : détection et masquage des PII en batch et en streaming
- [ ] Purge RGPD (droit à l'effacement) avec Delta et UC : `DELETE`, puis `VACUUM`, en tenant compte de la rétention

### 7. Data Governance — 5 %
- [ ] Tags et commentaires UC pour la découvrabilité
- [ ] Héritage des permissions catalogue → schéma → objets (y compris les objets créés plus tard)

### 8. Debugging and Deploying — 10 %
- [ ] Diagnostiquer avec la Spark UI, les logs de cluster, les tables système et le query profile
- [ ] **Repair run** et surcharge de paramètres sur un run échoué
- [ ] Déployer avec les bundles (`databricks.yml`, cibles, `bundle deploy -t`)
- [ ] CI/CD Git avec les Git folders

### 9. Data Modeling — 5 %
- [ ] Organisation des tables Delta/Iceberg : partitionnement selon le grain, clustering selon les accès, compaction
- [ ] Modèle dimensionnel avec materialized views et **Metric Views UC**

## Ce que tu peux sauter
- Ce que l'Associate a déjà couvert (jointures de base, GRANT simples, déclencheurs). Ne repasse dessus que si le diagnostic à froid le demande.
- Ce que l'AZ-104 t'a appris côté Azure : Entra ID, RBAC Azure, réseau (VNet, private endpoints), budgets et alertes de coût. L'examen DE Pro reste sur la couche Databricks (Unity Catalog, ACL du workspace) : ne révise pas la sécurité Azure.
- Le vocabulaire FinOps vu en FOCP (allocation, showback, unit economics) : ici, on l'applique seulement aux tables système `billing` et aux tags.
- ZORDER et le partitionnement « à l'ancienne » en profondeur : l'examen les compare au Liquid Clustering, qui est presque toujours la bonne réponse.

## Pièges types (questions officielles)
- Agrégat qui doit refléter des mises à jour tardives sur l'historique → **materialized view**, pas une streaming table.
- Borner l'état et reprendre sans doublon → **watermark + checkpoint**.
- Nombreux petits MERGE → **deletion vectors**. Jamais `VACUUM` à 0 h.
- Masquer tout ce qui est tagué `pii`, y compris les futures tables → **politique ABAC**.
- Attribuer les DBU par job → `system.billing.usage` joint aux tables de compute et de prix.

## Ressources
- Page et guide officiels : https://www.databricks.com/learn/certification/data-engineer-professional
- Formation officielle : *Advanced Data Engineering with Databricks* (instructeur), ou en self-paced : *Advanced Techniques with Spark Declarative Pipelines*, *Databricks Data Privacy*, *Databricks Performance Optimization*, *Automated Deployment with Declarative Automation Bundles*
- AI Prep Guide Databricks (prompt « Hands-on minimum »)
- **Workspace Azure Databricks Premium** recommandé : ABAC, Clean Rooms, tables système et serverless sont limités ou absents en Free Edition

## Fiches par topic
Chaque fiche contient : ce qu'il faut maîtriser, mind map, cheat codes, pièges, **lab guidé**, **questions d'entraînement** (en anglais, explications en français), auto-test et sources officielles.

**Organisation des fiches** : chaque fiche de topic commence par « **Le principe** » (une phrase, une image, la question à se poser et un arbre de décision), puis rassemble ses chiffres dans « **Chiffres à connaître** » (tous regroupés dans la [carte des chiffres](fiche-synthese.md#carte-des-chiffres)). Les sections marquées « **(approfondissement)** » dans les fiches détaillées sont à sauter en révision de dernière minute.

**Fiches détaillées par sujet** : chaque branche de mind map a sa propre fiche, dans le sous-dossier du même nom (ex. `topics/09-data-modeling/02-liquid-clustering.md`). Elle contient l'essentiel en 5 lignes, une section détaillée par sous-nœud (syntaxe, défauts, limites, versions DBR, exemples SQL/PySpark/YAML), des tableaux de décision, les pièges, 9 à 10 questions flash et les sources. 58 fiches au total. Les liens sont en tête de chaque fiche de topic, section « Fiches détaillées par sujet ». Usage conseillé : lire la fiche de topic, puis la fiche détaillée de chaque sujet raté au diagnostic ou à l'examen blanc.

| Topic | Fiches détaillées |
|---|---|
| [01 — Developing Code for Data Processing (23 %)](topics/01-code-python-sql.md) | 9 : bundles, dépendances, UDF, pipelines, choix moteur, jobs, compute, tests, streaming avec état |
| [02 — Data Ingestion & Acquisition (12 %)](topics/02-ingestion-acquisition.md) | 7 : formats, message buses, CDC, Lakeflow Connect, OpenSharing, Clean Rooms, Federation |
| [03 — Data Manipulation (12 %)](topics/03-data-manipulation.md) | 6 : fenêtres, jointures, agrégations, VARIANT, fonctions IA, expectations |
| [04 — Monitoring & Alerting (10 %)](topics/04-monitoring-alerting.md) | 5 : tables système, API/CLI/SDK, event log, alertes SQL, Jobs UI |
| [05 — Cost & Performance (15 %)](topics/05-cost-performance.md) | 7 : plateforme, layout, écritures, incrémental, cache, query profile, coûts |
| [06 — Security & Compliance (8 %)](topics/06-security-compliance.md) | 6 : moindre privilège UC, ACL workspace, ABAC, anonymisation, pipeline PII, purge RGPD |
| [07 — Data Governance (5 %)](topics/07-governance.md) | 6 : commentaires, tags, governed tags, découverte, héritage, propriété |
| [08 — Debugging & Deploying (10 %)](topics/08-debugging-deploying.md) | 5 : diagnostic, erreurs, repair run, bundles, Git folders |
| [09 — Data Modeling (5 %)](topics/09-data-modeling.md) | 7 : partitionnement, liquid clustering, compaction, Iceberg, étoile, materialized views, metric views |

## Révision et entraînement
- [Examen blanc](examen-blanc.md) : 60 questions réparties selon les pondérations officielles, avec corrigé et explications sourcées
- [Révision express J-1](revision-express.md) : une page à relire la veille
- [Stickers](stickers.md) : un post-it par topic, ce qu'il faut apprendre et ne pas oublier
- [Fiche de synthèse](fiche-synthese.md) : les principes en une page, les réflexes, la carte des chiffres, les retraits et renommages et les pièges, à relire à J-2
- [Glossaire](glossaire.md) : les termes propres au Pro (les bases sont dans le [glossaire Associate](../01-databricks-de-associate/glossaire.md))
- [Guide officiel (PDF, oct. 2026)](guide-officiel-oct-2026.pdf)
