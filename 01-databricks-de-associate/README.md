# Databricks Certified Data Engineer Associate

**Examen cible : vendredi 29 janvier 2027** · Préparation : 4 semaines (4 → 29 janv.) · ~34 h

## Fiche examen (guide officiel, mis à jour le 6 août 2026)

| | |
|---|---|
| Questions | 45 QCM notés + jusqu'à 10 non notés (non identifiés) |
| Durée | 90 min |
| Prix | 200 USD + taxes, chaque tentative |
| Score de réussite | Non publié |
| Passage | En ligne surveillé ou en centre (Kryterion / Webassessor) |
| Langues | EN, JA, PT-BR, KO |
| Documents | Aucun |
| Repassage | Après 14 jours, 200 USD |
| Validité | 2 ans (renouvellement par *Renewal Exam* ou examen complet) |

⚠️ Relis le guide sur la page officielle **deux semaines avant l'examen** (vers le 15 janv.) au cas où il aurait changé.

## Vocabulaire 2026 (les vieux supports utilisent les anciens noms)

Les anciens noms (DLT, Delta Sharing, SQL endpoint, Workflows, DABs, Repos…) et leurs noms actuels sont regroupés dans une seule table : [Retraits et renommages](fiche-synthese.md#3-retraits-et-renommages) de la fiche de synthèse. Un ancien nom dans une option ne la rend pas fausse.

## Programme officiel — ce que je dois préparer

Coche un objectif quand tu sais le faire **en lab**, pas seulement le réciter.

### 1. Databricks Intelligence Platform — 6 %
- [ ] Composants clés : architecture, Delta Lake, Unity Catalog
- [ ] Les offres de compute (all-purpose, job, serverless, SQL warehouse) : caractéristiques, limites, modèle de coût, quel choix pour quel cas

### 2. Data Ingestion and Loading — 21 %
- [ ] Modes d'ingestion batch / streaming / incrémental ; fichiers locaux, connecteurs Lakeflow Connect standard et managés
- [ ] `COPY INTO` incrémental depuis ADLS/S3/GCS vers une table gouvernée par UC
- [ ] Auto Loader : application du schéma et évolution du schéma ; directory listing vs file notification
- [ ] Configurer Lakeflow Connect pour des sources d'entreprise
- [ ] JDBC/ODBC ou clients REST dans un notebook → stockage cloud ou table UC, orchestré par Lakeflow Jobs
- [ ] **Choisir** entre Auto Loader, Lakeflow Connect (standard/managé), connecteurs partenaires… selon le volume, la fréquence, les types et la gouvernance
- [ ] Ingestion de données semi-structurées (JSON imbriqué) vers des tables Delta

### 3. Data Transformation and Modeling — 22 %
- [ ] Bronze → Silver : nulls, types, écriture d'une table silver (PySpark et SQL)
- [ ] Jointures : inner, left, broadcast, multi-clés, cross ; `union` vs `unionAll`
- [ ] Ajouter, supprimer, découper ou renommer des colonnes ; filtres ; `explode`
- [ ] Dédoublonnage ; agrégations (`count`, `approx_count_distinct`, `mean`, `summary`)
- [ ] Paramètres de tuning de base : `spark.sql.shuffle.partitions`, `spark.default.parallelism`, mémoire executor/driver, `spark.sql.autoBroadcastJoinThreshold`
- [ ] Objets Gold : **materialized view vs view vs streaming table vs table** — différences et quand utiliser lequel
- [ ] Contrôles qualité sur Silver et Gold (expectations)

### 4. Working with Lakeflow Jobs — 16 %
- [ ] Flux de contrôle : retries, tâches conditionnelles (If/Else), boucles (For Each)
- [ ] Types de tâches (notebook, SQL, dashboard, pipeline) et dépendances dans le DAG
- [ ] Déclencheurs : planifié, **file arrival**, **table update**
- [ ] Choisir entre déclencheur horaire et déclencheur sur arrivée de données

### 5. Implementing CI/CD — 10 %
- [ ] Git folders : branches, commit, push, pull request depuis l'UI
- [ ] Bundles : variables et surcharges par cible (dev / test / prod)
- [ ] Déployer un bundle (jobs, pipelines, assets) sur plusieurs environnements
- [ ] CLI : `databricks bundle validate / deploy -t <cible> / run` en CI/CD ; secrets via `BUNDLE_VAR_<nom>`

### 6. Troubleshooting, Monitoring, and Optimization — 10 %
- [ ] Historique des runs : comparer la durée actuelle à la tendance
- [ ] UI Jobs : statuts, DAG pour repérer le blocage en amont, taux d'échec
- [ ] Spark UI : repérer le **skew**, le shuffle, le **spill** via les métriques de stage (min/médiane/max)
- [ ] Liquid Clustering et Predictive Optimization
- [ ] Diagnostiquer un cluster qui ne démarre pas, un conflit de librairies, un OOM

### 7. Governance and Security — 15 %
- [ ] Tables managées vs externes : créer, modifier, supprimer, convertir (`SET MANAGED` / `UNSET MANAGED`, avec 14 jours pour annuler)
- [ ] `GRANT` / `REVOKE` / `DENY` aux utilisateurs, groupes et service principals, au bon niveau de la hiérarchie. ⚠️ `DENY` n'existe que dans le Hive metastore legacy, **pas dans Unity Catalog** (droits additifs). Voir [fiche 07](topics/07-governance-security.md)
- [ ] Masquage de colonnes et filtres de lignes (`is_account_group_member`)
- [ ] Politiques **ABAC** UC pour filtrer et masquer de façon centralisée

## Ce que tu peux sauter
- Les bases Spark/SQL que tu maîtrises déjà. Survole-les dans l'examen blanc à froid et ne reviens que sur les erreurs.
- Les vidéos complètes : uniquement en x1,5–x2 et seulement sur tes domaines faibles.

## Pièges connus (tirés des questions officielles)
- L'AQE gère le skew sur les **jointures**, pas sur un `groupBy`. Pour une agrégation, la solution est le *salting*.
- Un « Timed Out » se corrige avec le **timeout de la tâche**, pas avec l'auto-termination du cluster.
- Des fichiers qui arrivent à intervalles imprévisibles appellent un déclencheur **file arrival**, pas un cron toutes les 5 min.
- Les logs d'audit sont livrés en JSON et **peuvent être écrasés**.

## Ressources
- Page et guide officiels : https://www.databricks.com/learn/certification/data-engineer-associate
- Databricks Academy (gratuit en self-paced) : *Data Ingestion with Lakeflow Connect*, *Deploy Workloads with Lakeflow Jobs*, *DevOps Essentials for Data Engineering*, *Build Data Pipelines with Spark Declarative Pipelines*, *Getting started with Governance*
- AI Prep Guide (Databricks, juin 2026) : son prompt « Step 5 — Hands-on minimum » génère 6 à 10 labs adaptés à l'examen
- Labs : Databricks Free Edition suffit pour l'Associate ; prends un workspace Azure Databricks Premium si tu veux tester l'ABAC et Lakeflow Connect en conditions réelles
- Doc officielle : https://docs.databricks.com

## Fiches par topic
Chaque fiche contient : le principe, ce qu'il faut maîtriser, mind map, cheat codes, chiffres à connaître, pièges, **lab guidé**, **questions d'entraînement** (en anglais, explications en français), auto-test et sources officielles.

**Organisation des fiches** : chaque fiche de topic commence par « **Le principe** » (une phrase, une image, la question à se poser, puis un arbre de décision) ; ses chiffres sont réunis dans « **Chiffres à connaître** » (et tous ensemble dans la [carte des chiffres](fiche-synthese.md#2-carte-des-chiffres)). Dans les fiches détaillées, les sections marquées « **(approfondissement)** » vont au-delà de l'examen : saute-les en révision de dernière minute.

**Fiches détaillées par sujet** : chaque branche de mind map a sa propre fiche, dans le sous-dossier du même nom (ex. `topics/01-platform/02-delta-lake.md`). Elle contient l'essentiel en 5 lignes, une section détaillée par sous-nœud (syntaxe, défauts, limites, exemples SQL/PySpark), des tableaux de décision, les pièges, 9 à 10 questions flash et les sources. 42 fiches au total. Les liens sont en tête de chaque fiche de topic, section « Fiches détaillées par sujet ». Usage conseillé : lire la fiche de topic, puis la fiche détaillée de chaque sujet raté au diagnostic ou à l'examen blanc.

| Topic | Fiches détaillées |
|---|---|
| [01 — Databricks Intelligence Platform (6 %)](topics/01-platform.md) | 5 : architecture, Delta Lake, Unity Catalog, compute, coûts |
| [02 — Ingestion & Loading (21 %)](topics/02-ingestion-loading.md) | 7 : modes, COPY INTO, Auto Loader, read_files, Lakeflow Connect, JDBC/REST, semi-structuré |
| [03 — Transformation & Modeling (22 %)](topics/03-transformation-modeling.md) | 7 : bronze→silver, jointures/unions, colonnes/lignes, dédup/agrégats, tuning, gold, qualité |
| [04 — Lakeflow Jobs (16 %)](topics/04-lakeflow-jobs.md) | 6 : tâches, compute, DAG, contrôle de flux, déclencheurs, concurrence |
| [05 — CI/CD (10 %)](topics/05-cicd.md) | 6 : Git folders, bundles, targets, variables, CLI, sécurité CI |
| [06 — Troubleshooting, Monitoring & Optimization (10 %)](topics/06-troubleshooting-optimization.md) | 5 : Jobs UI, Spark UI, liquid clustering, predictive optimization, compute |
| [07 — Governance & Security (15 %)](topics/07-governance-security.md) | 6 : hiérarchie UC, managée vs externe, privilèges, masques/filtres, ABAC, audit/lineage |

## Révision et entraînement
- [Examen blanc](examen-blanc.md) : 45 questions réparties selon les pondérations officielles, avec corrigé et explications sourcées
- [Fiche de synthèse](fiche-synthese.md) : les principes des 7 topics, les réflexes, la carte des chiffres, les retraits et renommages et les pièges, à relire à J-2
- [Révision express J-1](revision-express.md) : une page à relire la veille
- [Stickers](stickers.md) : un post-it par topic, ce qu'il faut apprendre et ne pas oublier
- [Glossaire](glossaire.md) : les termes de l'examen et leurs anciens noms
- [Guide officiel (PDF, août 2026)](guide-officiel-aout-2026.pdf)
