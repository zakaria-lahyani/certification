# Stickers — DP-750 Azure Databricks Data Engineer Associate

> Un post-it par topic : ce qu'il y a à apprendre, ce qu'il ne faut pas oublier. Une minute par sticker. Le détail est dans chaque topic.

| # | Topic | Poids |
|---|---|---|
| [01](#topic-01) | Environnement, compute et objets UC | 15–20 % |
| [02](#topic-02) | Sécurité et gouvernance | 15–20 % |
| [03](#topic-03) | Modélisation et ingestion | 30–35 % avec 04 |
| [04](#topic-04) | Transformation et qualité | 30–35 % avec 03 |
| [05](#topic-05) | Pipelines, jobs et CI/CD | 30–35 % avec 06 |
| [06](#topic-06) | Supervision et optimisation | 30–35 % avec 05 |

---

<a id="topic-01"></a>
## 01 · Environnement, compute et objets UC

> **Le principe** : on choisit le compute le plus géré qui satisfait la contrainte de l'énoncé, on range les données dans des catalogues Unity Catalog qui isolent environnements et domaines sur ADLS Gen2, et on rend ces données trouvables (foreign catalogs, Genie One) sans jamais contourner les grants.

```mermaid
mindmap
  root((Environnement Azure))
    Compute Azure
      Choisir serverless job ou warehouse
      Traduire shared compute en Standard
      Régler spot pools et termination
      Activer Photon ou runtime ML
    Bibliothèques et permissions
      Choisir la portée d'installation
      Autoriser un JAR par allowlist
      Distinguer ATTACH RESTART MANAGE
    Organisation UC
      Isoler par catalogue et binding
      Créer un volume externe ADLS
      Choisir managée ou externe
    Foreign catalog
      Connecter Azure SQL ou Synapse
      Fédérer OneLake par Access Connector
    Genie One
      Écrire le fichier d'instructions
      Configurer un Genie Agent
```

**À ne pas oublier**
- Le mode **Standard** refuse GPU, runtime ML, R et RDD : il faut **Dedicated**.
- Auto termination de **10 à 43 200 min** ; `0` **désactive** l'arrêt automatique.
- Pool : **pas de DBU** à l'arrêt, mais **VM Azure facturées** ; driver jamais en spot (`first_on_demand = 1`).
- Photon coché par défaut **dans l'interface seulement** : par API, il faut `runtime_engine: PHOTON`.
- MV, Genie Agent, fédération : warehouse **pro ou serverless**, jamais classic. `TYPE sqldw` = **Synapse**, pas Azure SQL.
- Fichier Genie One : **chat seulement**, partagé en **CAN VIEW**, moins de **20 000** caractères ; une instruction ne protège aucune donnée.

**Phrase-clé** : « Shared compute = mode Standard »

→ [Topic complet](topics/01-environnement-compute-uc.md)

---

<a id="topic-02"></a>
## 02 · Sécurité et gouvernance

> **Le principe** : on sécurise les objets UC par des privilèges accordés à des groupes, on affine ligne par ligne et colonne par colonne (filtres, masques, ABAC), on branche Azure par des identités sans secret (managed identity, Key Vault), on documente et on trace (commentaires, lineage, audit), et on ne partage vers l'extérieur que le strict nécessaire (Delta Sharing).

```mermaid
mindmap
  root((Sécurité et gouvernance))
    Privilèges et filtres
      Accorder USE CATALOG SCHEMA SELECT
      Poser row filter ou column mask
      Passer à l'ABAC à l'échelle
    Secrets Key Vault
      Créer un scope Key Vault-backed
      Lire par dbutils.secrets.get
      Choisir scope ou secret UC
    Service principals
      Accorder par application ID
      Authentifier en OAuth M2M
      Éviter Contributor sur le workspace
    Managed identities
      Chaîner connector credential location
      Choisir storage ou service credential
    Audit
      Choisir table système ou diagnostic
      Activer les verbose audit logs
    Delta Sharing
      Choisir D2D D2O ou OIDC
      Filtrer par CURRENT_RECIPIENT
      Restreindre par IP access list
```

**À ne pas oublier**
- Lire une table = **`USE CATALOG` + `USE SCHEMA` + `SELECT`**, à un **groupe de compte** ; un SP se désigne par son **application ID**.
- Scope Key Vault-backed : vault en **Vault access policy**, pas Azure RBAC ; **lecture seule** ; un lecteur du scope lit **tout le coffre**.
- SP **Contributor** sur la ressource workspace = **workspace admin** à sa première connexion.
- Access Connector : rôle **Storage Blob Data Contributor**, pas Contributor ; jamais de clé de compte ni de mount.
- ABAC lisible en **serverless ou DBR 16.4+** ; `ALL PRIVILEGES` **n'inclut pas** `MANAGE`.
- Diagnostic settings : plan **Premium**, ~**15 min** de latence ; événements Delta Sharing **seulement** dans `system.access.audit`.
- Table à row filter ou column mask **non partageable** : vue dynamique avec `CURRENT_RECIPIENT()`. Bearer token D2O : **1 an** max.

**Phrase-clé** : « Ligne = filter, colonne = mask, échelle = ABAC »

→ [Topic complet](topics/02-securite-gouvernance.md)

---

<a id="topic-03"></a>
## 03 · Modélisation et ingestion

> **Le principe** : partir des exigences (volume, fraîcheur, capacités de la source, consommateurs), puis choisir dans l'ordre l'extraction, l'outil le plus managé, le format et le type de table, le layout, et la façon de garder l'historique.

```mermaid
mindmap
  root((Modélisation et ingestion))
    Conception
      Choisir l'extraction selon l'exigence
      Choisir Delta Iceberg ou externe
      Partitionner ou clusterer
    Outils Databricks
      Préférer Lakeflow Connect
      Charger un lot par COPY INTO
      Ingérer des fichiers par Auto Loader
    Azure Data Factory
      Déposer puis lancer Databricks
      Lire le runOutput d'un notebook
      Choisir l'integration runtime
    Event Hubs
      Lire par l'endpoint Kafka
      Authentifier par service credential
      Rejouer par Capture Avro
    SCD et historique
      Choisir le type de SCD
      Coder un SCD 2 AUTO CDC
      Persister l'historique par CDF
      Fixer le grain atomique
```

**À ne pas oublier**
- Un incrémental par `updated_at` **ne voit pas les deletes** : il faut du **CDC**, avec une colonne de séquence.
- Event Hubs : endpoint Kafka sur le port **9093**, **pas en Basic** ; `subscribe` = l'event hub ; jamais `format("eventhubs")` dans un pipeline.
- Avec un service credential (**DBR 16.1+**) : **aucune** option `kafka.sasl.*` en plus.
- Pas de partition **sous 1 To**, au moins **1 Go** par partition ; liquid clustering : **4 clés** max, incompatible avec `ZORDER`.
- Table managée = **Delta ou Iceberg** seulement ; un CSV ou un JSON devient une table **externe**.
- ADF : résultat dans `output.runOutput`, **2 Mo** max ; le **self-hosted IR** copie, il n'exécute pas le notebook.
- Time travel = **7 jours** de fichiers par défaut : un audit long passe par **CDF + table persistée**.

**Phrase-clé** : « Supprimer ? CDC. Rejouer ? Capture ou bronze protégé. Partager l'écriture ? Iceberg. Sinon : Delta. »

→ [Topic complet](topics/03-modelisation-ingestion.md)

---

<a id="topic-04"></a>
## 04 · Transformation et qualité

> **Le principe** : on mesure la donnée (profil), on la corrige (types, doublons, manquants), on la transforme (filtrer, joindre, pivoter, dénormaliser), on la charge (merge, insert, append), et des règles placées au bon endroit décident de ce qui passe.

```mermaid
mindmap
  root((Transformation et qualité))
    Profilage
      Profiler par Data Profile
      Choisir precise ou approché
      Historiser par requête d'agrégats
    Types
      Choisir DECIMAL pour l'argent
      Élargir par type widening
      Repérer par try_cast
    Contrôles de validation
      Placer CHECK ou expectation
      Choisir warn drop ou fail
      Contrôler l'unicité par agrégat
      Trouver les orphelins par anti-join
    Schema drift
      Absorber le drift en bronze
      Faire évoluer par opération
    Dénormalisation et pivot
      Pivoter sans colonne en trop
      Dépivoter en gardant les NULL
    Chargement
      Charger par MERGE idempotent
      Remplacer une plage par REPLACE WHERE
```

**À ne pas oublier**
- `CHECK` et `NOT NULL` : **toute la transaction échoue** ; `PRIMARY KEY` et `UNIQUE` sont **informatives**, rien n'est bloqué.
- Ni agrégat ni fenêtre dans un `CHECK` : l'unicité passe par `GROUP BY ... HAVING` ou une MV de validation.
- Expectation `FAIL UPDATE` : **pas de métriques** ; `expect_all` existe **en Python seulement**.
- `DECIMAL` sans paramètre = **`DECIMAL(10,0)`** ; le type widening (**DBR 15.4 LTS+**) élargit seulement, jamais `STRING` → `INT`.
- `summarize` analyse **tout** le DataFrame et **ne renvoie rien** ; avec `precise=True`, histogrammes et percentiles restent approchés.
- `NOT IN` avec des NULL renvoie **vide** : `LEFT ANTI JOIN`. `UNPIVOT` **exclut les NULL** par défaut.
- `INSERT WITH SCHEMA EVOLUTION` : **DBR 18.1+** ; `MERGE WITH SCHEMA EVOLUTION` : **DBR 15.4 LTS+**.

**Phrase-clé** : « CHECK refuse tout, DROP retire un, la PK ne fait rien. »

→ [Topic complet](topics/04-transformation-qualite.md)

---

<a id="topic-05"></a>
## 05 · Pipelines, jobs et CI/CD

> **Le principe** : on conçoit un pipeline comme un DAG de tâches idempotentes reliées par des dépendances conditionnelles, on le rend résistant (retries, alertes, redémarrages), puis on le fait vivre par Git, des tests et un déploiement automatisé.

```mermaid
mindmap
  root((Pipelines jobs CI CD))
    Conception
      Ordonner du bronze au gold
      Choisir notebook ou SDP
      Traduire precedence constraints en Run if
    Jobs et triggers
      Choisir le trigger adapté
      Écrire un cron Quartz UTC
    Erreurs et redémarrages
      Faire échouer par raise
      Régler retries et timeout
      Router les alertes vers Teams
    Git et Azure DevOps
      Brancher un Git folder
      Résoudre un conflit
      Choisir jeton Entra ou PAT
    Tests
      Placer chaque test dans la pyramide
      Tester sur un catalogue de test
      Faire valider l'UAT par les métiers
    Bundles
      Enchaîner validate plan deploy
      Authentifier Azure DevOps en WIF
      Appeler jobs/create ou jobs/reset
```

**À ne pas oublier**
- `dbutils.notebook.exit()` laisse la tâche **Succeeded** ; seul un **`raise`** la fait échouer.
- **Aucun retry** par défaut, malgré le « 3 retries » du module Microsoft Learn ; job continu = **backoff exponentiel**, sans retry policy.
- Pipeline lancé par **Run now** : **pas de retry** ; par job, API ou continu : `maxFlowRetryAttempts` **2**, `numUpdateRetryAttempts` **5**.
- **3** destinations système max par type d'événement ; un pipeline n'envoie que des **emails**.
- Azure DevOps dans le même tenant : jeton **Entra ID** ; **PAT** seulement en cross-tenant. La PR se fait **chez le provider**.
- **Pas d'endpoint REST** « deploy bundle » ; le SP de la CI doit être **ajouté au workspace**.
- `max_concurrent_runs` = **1** par défaut ; un run attend en file jusqu'à **48 h**.

**Phrase-clé** : « Precedence constraint = depends_on + Run if. »

→ [Topic complet](topics/05-pipelines-jobs-cicd.md)

---

<a id="topic-06"></a>
## 06 · Supervision et optimisation

> **Le principe** : observer (Metrics, Spark UI, query profile, tables système, Log Analytics), agir au bon niveau (run, tâche, compute, table) et prévenir par le bon canal (notification du job, alerte SQL, alerte Azure Monitor).

```mermaid
mindmap
  root((Supervision et optimisation))
    Consommation et coûts
      Ventiler la facture par tags
      Plafonner par compute policy
      Lire l'onglet Metrics
    Run stop repair restart
      Choisir Repair run ou Run now
      Annuler tous les runs
      Redémarrer pour appliquer la conf
    Performance Spark
      Diagnostiquer skew spill shuffle
      Lire le query profile serverless
    OPTIMIZE et VACUUM
      Compacter par OPTIMIZE
      Planifier VACUUM des tables externes
      Vérifier le soft delete ADLS
    Log Analytics
      Créer un diagnostic setting
      Requêter les tables Databricks en KQL
    Alertes Azure Monitor
      Créer une log search alert
      Choisir stateful ou stateless
      Choisir Azure Monitor ou alerte native
```

**À ne pas oublier**
- `system.billing.usage` = **DBU seulement** ; la facture complète, VM comprises, est dans **Cost analysis**, par tags.
- Compute issu d'un **pool** : seuls les tags du **workspace et du pool** arrivent sur les VM.
- **Repair run** : **2 tâches** minimum, chaque tâche repart **du début** ; `clusters delete` **termine**, `permanent-delete` supprime.
- `OPTIMIZE` **ajoute** des fichiers ; seul `VACUUM` libère ADLS, après **7 jours** et le soft delete. PO : **tables managées** seulement.
- Diagnostic setting : **Premium**, ~**15 min** ; ni événements de **compte** ni logs Spark dans Log Analytics.
- SIEM en streaming → **Event Hubs**, pas Storage. Un email par échec → alerte **stateless**.
- Log search alert : fréquence **1 min à 24 h**, **2 jours** de données lues au plus, **6** dimensions.

**Phrase-clé** : « Le plus petit geste qui corrige la cause. »

→ [Topic complet](topics/06-supervision-optimisation.md)

---
