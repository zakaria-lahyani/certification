# Stickers — Databricks Certified Data Engineer Associate

> Un post-it par topic : ce qu'il y a à apprendre, ce qu'il ne faut pas oublier. Une minute par sticker. Le détail est dans chaque topic.

| # | Topic | Poids |
|---|---|---|
| [01](#topic-01) | Databricks Intelligence Platform | 6 % |
| [02](#topic-02) | Data Ingestion and Loading | 21 % |
| [03](#topic-03) | Data Transformation and Modeling | 22 % |
| [04](#topic-04) | Working with Lakeflow Jobs | 16 % |
| [05](#topic-05) | Implementing CI/CD | 10 % |
| [06](#topic-06) | Troubleshooting, Monitoring, and Optimization | 10 % |
| [07](#topic-07) | Governance and Security | 15 % |

---

<a id="topic-01"></a>
## 01 · Databricks Intelligence Platform

> **Le principe** : les données restent dans ton stockage en Delta, Unity Catalog les gouverne, et tu loues le compute adapté à chaque usage.

```mermaid
mindmap
  root((Platform))
    Architecture
      Situer control et compute planes
      Placer un metastore par région
    Delta Lake
      Revenir en arrière avec RESTORE
      Mesurer l'effet de VACUUM
      Faire évoluer le schéma
    Unity Catalog
      Choisir managed ou external
      Trouver la managed location gagnante
      Ranger les fichiers en volume
    Compute
      Choisir serverless ou classique
      Dimensionner un SQL warehouse
      Choisir Standard ou Dedicated
    Coûts
      Lire une facture DBU plus VM
      Couper l'idle avec auto stop
```

**À ne pas oublier**
- **Taille = latence, max clusters = concurrence** : plus d'analystes SQL → augmenter max clusters, pas la taille du warehouse.
- Log gardé **30 jours**, fichiers retirés **7 jours** : `VACUUM` supprime des fichiers de données, **jamais le log**, et coupe le time travel.
- `RESTORE` ajoute un **nouveau commit** (exige `MODIFY`) : les versions postérieures restent lisibles.
- Serverless **sans** R, Scala en notebook, RDD, init script, choix d'instance ni Spark UI → compute **classique** (R et RDD : **Dedicated**).
- `DROP` d'une managée : fichiers supprimés **après 7 jours** (`UNDROP` avant) ; `DROP` d'une external : **fichiers conservés**.
- Managed location : **schema > catalog > metastore**, le niveau le plus bas l'emporte.
- Pools : **pas de DBU en idle, mais VMs facturées** ; Photon n'accélère **ni les UDF ni les RDD**.

**Phrase-clé** : « Taille = latence, clusters = concurrence. »

→ [Topic complet](topics/01-platform.md)

---

<a id="topic-02"></a>
## 02 · Data Ingestion and Loading

> **Le principe** : ingérer, c'est copier une source dans des tables Delta UC en ne traitant que le nouveau, avec l'outil le plus managé qui couvre la source.

```mermaid
mindmap
  root((Ingestion))
    Choisir l'outil
      Classer batch incrémental ou streaming
      Mille COPY million Auto Loader
      Préférer la couche la plus managée
    COPY INTO
      Recharger un fichier avec force
      Placer mergeSchema dans COPY_OPTIONS
    Auto Loader
      Choisir le mode d'évolution
      Choisir listing ou file events
      Lancer en availableNow sur serverless
    SQL read_files
      Rendre incrémental avec STREAM
      Planifier une streaming table
    Lakeflow Connect
      Distinguer standard et managé
      Repérer quand une gateway sert
    Notebook et semi structuré
      Paralléliser une lecture JDBC
      Déposer un appel REST en volume
      Parser JSON et Kafka binaire
```

**À ne pas oublier**
- `COPY INTO` **idempotent** : un fichier déjà chargé est ignoré **même modifié** ; `force` le recharge (`FILES` : **1 000 max**, jamais avec `PATTERN`).
- Évolution Auto Loader : **Add** s'arrête puis repart, **Rescue** range dans `_rescued_data`, **Fail** bloque, **None** ignore ; défaut avec schéma = **None**.
- Auto Loader Python infère JSON/CSV en **STRING** sans `inferColumnTypes` ; `read_files` infère les types **par défaut**.
- Détection par défaut = **directory listing** ; « minimal setup, sans droits cloud » → **file events**, pas `useNotifications`.
- Serverless : stream sans `availableNow` → **échec** ; `read_files` sans `STREAM` → **relit tout**.
- Bases CDC : **gateway** sur compute classique, staging purgé à **30 jours** ; historique **SCD type 1** par défaut.
- Kafka : `value` en **binaire** → `cast("string")` puis `from_json` ; logs d'audit JSON **écrasables** → `cloudFiles.allowOverwrites`.

**Phrase-clé** : « Mille → COPY, Million → Loader ».

→ [Topic complet](topics/02-ingestion-loading.md)

---

<a id="topic-03"></a>
## 03 · Data Transformation and Modeling

> **Le principe** : silver = typer, nettoyer et dédoublonner par clé (`row_number`) ; gold = choisir quand le calcul a lieu (view, MV, ST ou table) ; toujours vérifier la sémantique par défaut de l'opération.

```mermaid
mindmap
  root((Transformation))
    Nettoyer bronze vers silver
      Traiter les NULL
      Choisir cast ou try_cast
      Écrire avec CTAS ou MERGE
      Découper et exploser des colonnes
    Combiner
      Choisir le type de jointure
      Broadcaster la petite dimension
      Choisir union ou unionByName
    Dédoublonner et agréger
      Garder la dernière version par clé
      Compter avec ou sans NULL
    Tuning
      Régler shuffle partitions
      Savoir où régler la mémoire
    Couche Gold
      Choisir view MV ST ou table
      Savoir quel warehouse crée quoi
    Qualité
      Choisir warn drop ou fail
      Distinguer expectation et CHECK
```

**À ne pas oublier**
- `union` aligne **par position** et garde les doublons ; SQL `UNION`, `INTERSECT`, `EXCEPT` = **DISTINCT** par défaut.
- `split` prend une **regex** ; `[0]` et `getItem` en **base 0**, `element_at` en **base 1** ; `explode` **supprime** les tableaux vides ou NULL.
- **ANSI actif** (serverless, DBR 17.0+) : `CAST('abc' AS INT)` **échoue** → `try_cast` renvoie NULL.
- `MERGE` échoue si **deux lignes source** visent la même cible ; dernière version par clé → `row_number()`, car `dropDuplicates` ne choisit pas.
- `shuffle.partitions` **200** (`auto` en serverless) ; broadcast **10 Mo** au plan, **30 Mo** AQE ; `default.parallelism` = **RDD seulement**.
- MV : warehouse **Pro ou Serverless** ; ST : **tout** warehouse UC, même Classic ; requête de ST modifiée → `REFRESH … FULL`.
- Expectation **warn par défaut** (ligne gardée) ; `FAIL UPDATE` **sans métriques** ; `CHECK` rejette **toute la transaction**.

**Phrase-clé** : « PySpark empile à l'aveugle, SQL fait le tri. »

→ [Topic complet](topics/03-transformation-modeling.md)

---

<a id="topic-04"></a>
## 04 · Working with Lakeflow Jobs

> **Le principe** : un job est un DAG de tâches : la tâche dit quoi exécuter et où, le DAG dans quel ordre, le trigger quand démarrer.

```mermaid
mindmap
  root((Lakeflow Jobs))
    Tâches
      Choisir le type de tâche
      Passer job parameters et task values
    Compute
      Préférer serverless ou job cluster
      Réserver all purpose au dev
    DAG
      Régler Run if sur l'aval
      Lire Upstream failed contre Excluded
      Réparer avec Repair run
    Contrôle de flux
      Régler retries et timeout
      Aiguiller avec If else
      Boucler avec For each
    Déclencheurs
      Choisir horaire ou arrivée de données
      Écrire un cron Quartz
      Lisser une rafale de fichiers
    Concurrence
      Choisir queue ou Skipped
      Mettre un SP en Run as
```

**À ne pas oublier**
- Fichiers à heures **imprévisibles** → **file arrival** (volume ou external location, **sans wildcard**), pas un cron toutes les 5 min.
- Cron **Quartz** : commence par les **secondes**, `?` en jour du mois ou de semaine (`0 0 6 ? * MON-FRI`).
- *Timed Out* → monter le **timeout de la tâche**, pas l'auto-termination ; aucun retry sans `retry_on_timeout`.
- `max_retries` **0** par défaut ; `min_retry_interval_millis` en **millisecondes** ; alerte à chaque retry = notification **de tâche**.
- If/else : `==` compare des **chaînes** (`12.0 == 12` faux), `>` des nombres ; task value **48 KiB** max.
- `max_concurrent_runs` **1** par défaut ; sans queue → run **Skipped** ; avec queue → attente **48 h** max.
- Job parameter **l'emporte** sur un task parameter ; *Wait after last change* **≥ 60 s** ; owner **jamais un groupe**.

**Phrase-clé** : « L'horloge, la boîte aux lettres, la sonnette, le moteur ».

→ [Topic complet](topics/04-lakeflow-jobs.md)

---

<a id="topic-05"></a>
## 05 · Implementing CI/CD

> **Le principe** : le code vit dans Git ; un bundle YAML décrit jobs et pipelines ; le CLI redéploie le même commit vers chaque environnement.

```mermaid
mindmap
  root((CI CD))
    Git folders
      Brancher commit et push
      Ouvrir la PR chez le provider
      Résoudre un conflit
    Bundles
      Décrire jobs et pipelines en YAML
      Référencer une ressource sans ID
    Targets
      Choisir mode development ou production
      Surcharger par target
    Variables
      Classer les 5 niveaux de priorité
      Résoudre un ID avec lookup
    CLI
      Enchaîner validate deploy run
      Reprendre un job avec generate bind
    Sécurité CI
      Authentifier un SP en OAuth M2M
      Passer un secret par BUNDLE_VAR
```

**À ne pas oublier**
- Priorité : `--var` > `BUNDLE_VAR_<nom>` > `variable-overrides.json` > target > `default` ; une variable **complex** ne passe **ni** par `--var` **ni** par `BUNDLE_VAR_`.
- `bundle run` **ne déploie pas** ; `validate` ne crée rien ; oublier `-t` déploie le target **`default: true`**.
- Variables **figées au déploiement** ; valeur différente à chaque run → **job parameter**.
- `--force` = contrôle de **branche Git** ; `--force-lock` = **verrou de déploiement** ; `--auto-approve` indispensable en CI.
- Rebase et Reset = **force push** ; changer de branche donne un **nouvel ID** aux notebooks qui reviennent.
- `databricks bundle encrypt` **n'existe pas** ; secret lu pendant le run → **secret scope** (`dbutils.secrets.get`).
- **Un Git folder par utilisateur** ; la PR se crée **chez le provider** ; `destroy` supprime ressources **et** fichiers du target.

**Phrase-clé** : « Le plus près du clavier gagne. »

→ [Topic complet](topics/05-cicd.md)

---

<a id="topic-06"></a>
## 06 · Troubleshooting, Monitoring, and Optimization

> **Le principe** : comparer à la baseline, ouvrir le bon outil, trouver la première cause, puis corriger données, code ou config plutôt qu'ajouter des workers.

```mermaid
mindmap
  root((Troubleshoot))
    Lakeflow Jobs UI
      Comparer un run à la baseline
      Remonter à la tâche rouge amont
      Choisir UI ou system tables
    Spark UI
      Repérer skew et spill
      Corriger skew de jointure ou groupBy
      Ouvrir le query profile serverless
    Liquid Clustering
      Choisir les clés de clustering
      Reclusteriser avec OPTIMIZE FULL
    Predictive Optimization
      Savoir quelles tables PO couvre
      Retirer les jobs de maintenance
    Compute
      Lire l'event log au démarrage
      Réinstaller une librairie proprement
      Distinguer OOM driver et executor
```

**À ne pas oublier**
- L'AQE traite le skew des **jointures seulement** ; `groupBy` skewé → **salting** puis seconde agrégation ; ajouter des workers n'y change rien.
- Skew = ligne **Max** des Summary Metrics (doc : **Max ≥ 1,5 × P75**) ; spill partout → `shuffle.partitions = auto`, **jamais baisser**.
- UI des runs : **60 jours** ; au-delà, `system.lakeflow.*` sur **395 jours**, en sommant par `run_id`.
- Serverless et SQL warehouses : **pas de Spark UI** → **query profile**.
- Liquid clustering : **4 clés max**, ni `PARTITIONED BY` ni `ZORDER` ; `CLUSTER BY AUTO` = managée UC + PO + **DBR 15.4 LTS+**.
- PO : **tables managées UC seulement** ; `OPTIMIZE`, `VACUUM`, `ANALYZE`, `REFRESH INDEX`, **jamais `ZORDER`**.
- `%pip` en tête puis `dbutils.library.restartPython()` ; OOM du **driver** (`collect()`) : des workers en plus **n'y changent rien**.

**Phrase-clé** : « Une tâche obèse = skew ; toutes grasses = spill. »

→ [Topic complet](topics/06-troubleshooting-optimization.md)

---

<a id="topic-07"></a>
## 07 · Governance and Security

> **Le principe** : Unity Catalog range chaque donnée sous `catalog.schema.objet` ; les GRANT sont additifs et hérités vers le bas, il n'existe pas de DENY : ce qui n'est pas accordé est refusé ; filtres et masques réduisent ensuite ce qu'on voit.

```mermaid
mindmap
  root((Gouvernance UC))
    Hiérarchie
      Naviguer catalog schema objet
      Accorder au niveau qui hérite
    Managée vs externe
      Choisir managée ou externe
      Convertir avec SET MANAGED
      Récupérer avec UNDROP
    Privilèges
      Composer USE USE SELECT
      Révoquer au bon endroit
      Restreindre sans DENY
    Masques et filtres
      Filtrer les lignes par groupe
      Masquer une colonne
    ABAC
      Taguer puis créer une policy
      Distinguer WHEN et MATCH COLUMNS
    Audit et lineage
      Trouver qui a fait quoi
      Suivre le lineage colonne
```

**À ne pas oublier**
- **Pas de `DENY` dans Unity Catalog** (`hive_metastore` seulement) : restreindre = ne pas accorder, `REVOKE`, row filter ou column mask.
- `SELECT` seul → `PERMISSION_DENIED` : il faut aussi **`USE CATALOG` + `USE SCHEMA`** ; tables futures → grant au **schema**.
- `REVOKE` sur la table **sans effet** si le droit vient du schema ou d'un groupe.
- `UNDROP` sous **7 jours** ; `UNSET MANAGED` sous **14 jours** ; **pas de `SET EXTERNAL`** (recréer avec CTAS + `LOCATION`).
- Filtres et masques : **pas sur une vue**, **un row filter par table** ; `DROP MASK` **avant** de supprimer la fonction.
- `is_account_group_member()`, pas `is_member()` ; `MANAGE` gère sans lire et `ALL PRIVILEGES` **n'inclut pas `MANAGE`**.
- ABAC : tags **gouvernés** seulement, **DBR 16.4+** ou serverless ; une policy **n'accorde rien** (`SELECT` toujours requis).

**Phrase-clé** : « UC ne dit jamais DENY ».

→ [Topic complet](topics/07-governance-security.md)

---
