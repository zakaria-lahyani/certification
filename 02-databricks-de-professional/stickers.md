# Stickers — Databricks Certified Data Engineer Professional

> Un post-it par topic : ce qu'il y a à apprendre, ce qu'il ne faut pas oublier. Une minute par sticker. Le détail est dans chaque topic.

| # | Topic | Poids |
|---|---|---|
| [01](#topic-01) | Developing Code for Data Processing (Python & SQL) | 23 % |
| [02](#topic-02) | Data Ingestion & Acquisition | 12 % |
| [03](#topic-03) | Data Manipulation | 12 % |
| [04](#topic-04) | Monitoring and Alerting | 10 % |
| [05](#topic-05) | Cost & Performance Optimization | 15 % |
| [06](#topic-06) | Ensuring Data Security and Compliance | 8 % |
| [07](#topic-07) | Data Governance | 5 % |
| [08](#topic-08) | Debugging and Deploying | 10 % |
| [09](#topic-09) | Data Modeling | 5 % |

---

<a id="topic-01"></a>
## 01 · Developing Code for Data Processing (Python & SQL)

> **Le principe** : la réponse la plus gérée gagne : natif > UDF, pipeline déclaratif > Structured Streaming, environnement serverless > libraries/init scripts, bundle > copie manuelle ; on ne prend la main que si l'énoncé l'exige.

```mermaid
mindmap
  root((Code Python SQL))
    Bundles et dépendances
      Structurer un package wheel src
      Déployer par target dev prod
      Déclarer les libs par environment_key
    UDF
      Préférer natif puis SQL UDF
      Créer une fonction UC gouvernée
    Pipelines et moteur
      Choisir ST ou MV
      Coder AUTO CDC SCD1 ou SCD2
      Choisir SDP ou Structured Streaming
    Jobs et compute
      Brancher If else et For each
      Choisir trigger fichier ou table
      Désactiver auto-optimisation si non idempotent
    Tests
      Comparer avec assertDataFrameEqual
      Chaîner avec DataFrame.transform
    Streaming avec état
      Borner l'état par watermark
      Rendre foreachBatch idempotent
      Isoler un checkpoint par requête
```

**À ne pas oublier**
- `REFRESH POLICY INCREMENTAL` se replie sur un full refresh ; seul **`INCREMENTAL STRICT` échoue**. MV incrémentale **en serverless seulement**.
- `foreachBatch` est **at-least-once** : MERGE idempotent ou `txnAppId` + `txnVersion`. `outputMode("update")` vers Delta : **non supporté**.
- Serverless : **ni `processingTime` ni trigger continu** (→ `availableNow`), **pas de `libraries:`** (→ `environment_key`), **pas d'init scripts**.
- `max_retries: 0` **ne suffit pas** pour une tâche non idempotente en serverless : décocher l'**auto-optimisation**.
- High memory = mémoire REPL du notebook, **16 → 32 Go**, pas les exécuteurs. Performance mode Standard : démarrage en **4 à 6 min**.
- `assertSchemaEqual` prend des **`StructType`** (`df.schema`) ; `assertDataFrameEqual` ignore l'ordre (**`checkRowOrder=False`** par défaut).
- If/else compare du texte : **`12.0 == 12` est faux**. For each : concurrence **1** par défaut, **pas d'imbrication**.

**Phrase-clé** : « Ça s'ajoute → ST, ça change → MV »

→ [Topic complet](topics/01-code-python-sql.md)

---

<a id="topic-02"></a>
## 02 · Data Ingestion & Acquisition

> **Le principe** : chaque outil répond à un verbe (regarder sur place, copier en continu, donner à lire, calculer ensemble) ; la source et la contrainte choisissent le verbe.

```mermaid
mindmap
  root((Ingestion))
    Formats et fichiers
      Ingérer les fichiers par Auto Loader
      Passer en file events
      Choisir CDF ou skipChangeCommits
    Bus de messages
      Caster key et value binaires
      Régler startingOffsets
      Authentifier par service credential UC
    CDC en pipeline
      Coder AUTO CDC SCD1 ou SCD2
      Utiliser FROM SNAPSHOT sans flux
      Exposer en Iceberg reads V3
    Lakeflow Connect
      Répliquer SQL Server MySQL PostgreSQL
      Vérifier les prérequis CDC
      Laisser la gateway tourner
    Partage
      Choisir D2D ou D2O
      Accorder seulement SELECT
      Calculer ensemble en Clean Room
    Federation
      Choisir query ou catalog federation
      Garder le secret dans la connexion
```

**À ne pas oublier**
- Kafka : `startingOffsets` vaut **`latest`** par défaut en streaming, un topic déjà rempli ne renvoie rien ; `key` et `value` arrivent **en binaire**.
- Service credential UC (**DBR 16.1**) : **aucune option `kafka.sasl.*`** en plus.
- AUTO CDC **n'écrit jamais** dans une table `USING ICEBERG` : table Delta + Iceberg reads **V3**, en lecture seule.
- Gateway Lakeflow Connect : compute classique **continu**, l'arrêter risque des logs source tronqués. **250 tables** max par pipeline.
- Share : **`SELECT`** est le seul privilège accordable au recipient ; volumes et notebooks **en D2D seulement**.
- Clean room : **10 collaborateurs** max, output tables gardées **30 jours**, notebook **à faire approuver**, partenaire sans Databricks impossible.
- Glue ou Hive metastore → **catalog federation**, pas query federation. Federation **n'écrit pas**.

**Phrase-clé** : « Regarder, Copier, Donner, Calculer ensemble »

→ [Topic complet](topics/02-ingestion-acquisition.md)

---

<a id="topic-03"></a>
## 03 · Data Manipulation

> **Le principe** : la réponse correcte rend explicite ce que le défaut cache : cadre `ROWS`, `NOT EXISTS`, `grouping()`, `cast`, `try_*` / `failOnError => false`, quarantaine, streaming table pour l'inférence par ligne.

```mermaid
mindmap
  root((Data Manipulation))
    Fenêtres
      Choisir ROWS plutôt que RANGE
      Dédoublonner par QUALIFY row_number
      Sessioniser par lag flag sum
    Jointures
      Écrire LEFT ANTI, pas NOT IN
      Broadcaster une petite dimension
      Traiter un BETWEEN par RANGE_JOIN
    Agrégations
      Classer ROLLUP CUBE GROUPING SETS
      Étiqueter les sous-totaux par grouping
    VARIANT
      Parser avec try_parse_json
      Extraire par chemin ou variant_get
      Caster avant GROUP BY
    Fonctions IA
      Préférer une fonction spécialisée
      Garder les erreurs par failOnError
      Enrichir en streaming table
    Expectations
      Choisir warn, drop ou fail
      Monter une quarantaine à deux vues
```

**À ne pas oublier**
- `ORDER BY` dans `OVER` = cadre **`RANGE`** caché : les ex aequo reçoivent le même cumul. `last_value` sans **`UNBOUNDED FOLLOWING`** renvoie la ligne courante.
- **`NOT IN` + un seul `NULL` = 0 ligne** → `LEFT ANTI` ou `NOT EXISTS`.
- AQE : broadcast sous **30 Mo** ; skew si **> 5 × la médiane et > 256 Mo** ; **jointures seulement** (`groupBy` skewé → salting).
- VARIANT : chemins **sensibles à la casse** (NULL silencieux), **pas de `[*]`** (→ `variant_explode`), `GROUP BY` interdit sans cast.
- `failOnError => false` renvoie un **STRUCT avec `errorMessage`**, pas un NULL muet. `ai_query` **indisponible sur warehouse Classic**.
- **Fail n'écrit aucune métrique** dans l'event log : pour mesurer un taux de violation, warn ou drop.
- `CHECK` Delta : **toute la transaction échoue**. `PRIMARY KEY` **informative**, seul `RELY` sert l'optimiseur.

**Phrase-clé** : « NOT IN + NULL = vide »

→ [Topic complet](topics/03-data-manipulation.md)

---

<a id="topic-04"></a>
## 04 · Monitoring and Alerting

> **Le principe** : surveiller, c'est requêter en SQL des données gouvernées (tables système, event log) ; être prévenu, c'est une alerte ou une notification native, jamais du polling.

```mermaid
mindmap
  root((Monitoring Alerting))
    Tables système
      Choisir le schéma selon la question
      Joindre list_prices dans la fenêtre
      Compter par DISTINCT run_id
    API CLI SDK
      Lire l'état en temps réel
      Appeler get-output du run de tâche
      Lire status, pas state
    Event log
      Lire data_quality dans flow_progress
      Publier dans UC pour partager
    Alertes SQL
      Alerter sur une metric view
      Brancher If else sur alert_state
      Activer anomaly detection par schéma
    Jobs UI
      Distinguer health rule et timeout
      Réparer les échouées et leurs dépendantes
      Choisir notification de job ou tâche
```

**À ne pas oublier**
- UI et API : **60 jours** d'historique ; tables système : **395 jours** par défaut, réglables de **30 à 3 650 jours**.
- Latences : `billing.usage` **~12 h**, `lakeflow.*` **1 h**, `pipeline_events` **5 min**. Lecture par défaut : **account admin**, pas metastore admin.
- API : `SUCCESS`, `TIMEDOUT`, `CANCELED` ; tables système : **`SUCCEEDED`, `TIMED_OUT`, `CANCELLED`**. `state` déprécié → **`status`**.
- Jointure `list_prices` sans **`price_start_time ≤ usage_start_time < price_end_time`** : facture multipliée. Serverless par équipe : **usage policy `custom_tags`**.
- `event_log()` lisible **par le seul propriétaire** : publier dans UC, créer une vue, `GRANT SELECT`.
- Alerte déclenchée ≠ tâche en échec : la tâche **réussit**, brancher en **If/else**. Legacy alert ou warehouse classic : **non supportés**.
- Repair run : **2 tâches minimum**. Le **timeout arrête** le run, la **health rule prévient**.

**Phrase-clé** : « Maintenant → API. Historique → tables système. Prévenir → alerte. »

→ [Topic complet](topics/04-monitoring-alerting.md)

---

<a id="topic-05"></a>
## 05 · Cost & Performance Optimization

> **Le principe** : payer moins, c'est lire moins, réécrire moins et éteindre plus tôt ; sur les tables managées, Databricks fait la maintenance, toi tu choisis la technique.

```mermaid
mindmap
  root((Coût Performance))
    Plateforme
      Convertir par SET MANAGED
      Laisser PO faire la maintenance
      Choisir CLUSTER BY AUTO
    Layout
      Choisir liquid plutôt que partition
      Nommer 1 à 4 clés
      Comparer fichiers lus et totaux
    Écritures et CDF
      Activer deletion vectors pour MERGE
      Propager les changements par CDF
      Purger par REORG puis VACUUM
    Caches
      Distinguer disk, Spark, result cache
      Laisser le disk cache automatique
    Query profile
      Repérer un sort-merge à broadcaster
      Repérer skew et spill
    Coûts
      Dimensionner taille ou max clusters
      Choisir serverless Standard ou optimisé
```

**À ne pas oublier**
- PO : tables **managées UC seulement**, **jamais de ZORDER** ni de changement de rétention. `INHERIT` reprend le **parent le plus proche**.
- Partition : **jamais sous 1 To**, **≥ 1 Go** par partition. Liquid : **4 clés max**, incompatible avec ZORDER et partition.
- Nouvelles clés de clustering : **nouvelles écritures seulement**, sinon **`OPTIMIZE FULL`**. `CREATE OR REPLACE` sans `CLUSTER BY AUTO` le perd.
- `DELETE` avec DV ne détruit rien : **`REORG ... APPLY (PURGE)` puis `VACUUM`** après **7 jours**. Jamais de rétention à **0 h** (garde-fou **`retentionDurationCheck`**).
- CDF : un `UPDATE` = **preimage + postimage**, ne garder que `update_postimage`. Rien de lisible **avant l'activation**.
- AQE ne coupe **rien en `FULL OUTER`** ni en broadcast. Seuils broadcast : **10 Mo** statique, **30 Mo** AQE.
- Spill → **taille** du warehouse ; file d'attente → **max clusters**. Serverless Standard : **même prix par DBU**, moins de DBU.

**Phrase-clé** : « Je sais filtrer → je nomme les colonnes ; je ne sais pas → AUTO »

→ [Topic complet](topics/05-cost-performance.md)

---

<a id="topic-06"></a>
## 06 · Ensuring Data Security and Compliance

> **Le principe** : accès : des groupes et le strict nécessaire ; à l'échelle : governed tags + ABAC ; conformité : savoir si la donnée est cachée (masque), pseudonymisée, anonymisée ou effacée (`DELETE` → `REORG ... APPLY (PURGE)` → `VACUUM`).

```mermaid
mindmap
  root((Sécurité Conformité))
    Moindre privilège UC
      Ouvrir les trois portes de lecture
      Accorder aux groupes
      Séparer MANAGE et SELECT
    ACL workspace
      Choisir CAN MANAGE RUN ou MANAGE
      Définir un SP en run-as
    ABAC
      Écrire une policy sur governed tag
      Distinguer WHEN et MATCH COLUMNS
      Exclure le run-as du pipeline
    Anonymisation
      Saler le hachage par HMAC
      Distinguer pseudonymiser et anonymiser
    Pipeline PII
      Chaîner classification, tag, policy
      Isoler le bronze et transformer
    Purge RGPD
      Enchaîner DELETE, PURGE, VACUUM
      Protéger les streams aval
```

**À ne pas oublier**
- **Pas de `DENY`** dans UC. `ALL PRIVILEGES` **n'inclut pas `MANAGE`**, et `MANAGE` **ne permet pas de lire**.
- Run-as SP : **CAN MANAGE ou IS OWNER** sur le job **+ rôle « Service principal: User »**, pas CAN_USE. Owner jamais un groupe.
- ABAC : compute **DBR 16.4+** ou serverless, **governed tags seulement**, **20 principals** max dans `TO` + `EXCEPT`.
- Run-as du pipeline visé par la policy : la MV ou ST stocke des **`***`** → le mettre dans **`EXCEPT`**, puis refresh.
- Haché, tokenisé, chiffré = **pseudonymisé**, toujours soumis au RGPD. **Column mask ≠ anonymisation** : la donnée stockée reste en clair.
- Data classification : scan **sous ~24 h**, auto-tagging **à activer** : aucune protection immédiate.
- Purge : **7 jours** avant `VACUUM`, log **30 jours** ; streams aval → **`skipChangeCommits`**. Pas de `VACUUM` à 0 h.

**Phrase-clé** : « DELETE efface la version, VACUUM efface le fichier »

→ [Topic complet](topics/06-security-compliance.md)

---

<a id="topic-07"></a>
## 07 · Data Governance

> **Le principe** : Unity Catalog gouverne avec deux leviers : des métadonnées (commentaires, tags) pour trouver les données, et des droits qui descendent la hiérarchie.

```mermaid
mindmap
  root((Gouvernance))
    Commentaires
      Commenter par COMMENT ON
      Vérifier MODIFY ou propriétaire
    Tags
      Poser un tag par APPLY TAG
      Lister via information_schema
    Governed tags
      Choisir governed tag pour ABAC
      Certifier par system tag
    Découverte
      Accorder BROWSE sur le catalog
      Suivre le lineage en tables système
    Héritage
      Granter au catalog ou schéma
      Révoquer au niveau de objectType
      Vérifier le workspace binding
    Propriété
      Transférer la propriété à un groupe
      Séparer propriétaire et MANAGE
```

**À ne pas oublier**
- Grant sur catalog ou schéma = **objets futurs inclus**. Le **metastore ne s'hérite pas** (sauf `READ METADATA`).
- `REVOKE` sur la table **sans effet ni erreur** si le droit vient du schéma : lire **`objectType`** dans `SHOW GRANTS`.
- Tag de catalog ou schéma hérité par les objets, **jamais par les colonnes**. **50 tags** par objet, **256 caractères** max.
- Commenter : table → **`MODIFY`**, vue → **propriétaire seulement**. Taguer : **`APPLY TAG`** + 2 `USE`, plus **`ASSIGN`** si governed.
- `BROWSE` sur le catalog = voir et demander l'accès **sans lire**. `USE CATALOG` + `USE SCHEMA` seuls ne montrent rien.
- **Workspace binding prime sur les grants**. Vue : `SELECT` sur la vue suffit, droits du **propriétaire de la vue**.
- Propriété **non héritée**. Utilisateur supprimé : ses tables **restent à son nom**, à réattribuer.

**Phrase-clé** : « Grant en haut, ça coule en bas, même demain »

→ [Topic complet](topics/07-governance.md)

---

<a id="topic-08"></a>
## 08 · Debugging and Deploying

> **Le principe** : diagnostiquer avec l'outil adapté au compute et à la période, réparer seulement ce qui a cassé, déployer jobs et code par un bundle.

```mermaid
mindmap
  root((Debug Déploiement))
    Diagnostic
      Choisir l'outil selon compute, période
      Lire le skew dans Summary Metrics
      Configurer la log delivery avant
    Erreurs
      Rester distribué contre OOM driver
      Donner le GRANT au run_as
      Rendre les MERGE disjoints
      Recréer le checkpoint si clés changent
    Repair run
      Réparer tâches échouées et aval
      Surcharger un job parameter
      Citer latest_repair_id dès la 2e
    Bundles
      Enchaîner generate, bind, plan, deploy
      Séparer déployeur et run_as
      Déclarer un target par workspace
    Git folders
      Verrouiller la prod en Can Run
      Mettre à jour par repos update
```

**À ne pas oublier**
- **Pas de Spark UI en serverless** → query profile. UI des runs et event log du compute : **60 jours** ; `system.lakeflow.*` : **395 jours**.
- Skew : max **≥ 1,5 × p75** dans *Summary Metrics*. OOM driver après `collect()` : **plus de workers n'aide pas**.
- `ConcurrentAppendException` : relancer l'opération qui **lit** (`MERGE`, `UPDATE`, `DELETE`), pas l'`INSERT`. Row-level concurrency : **DBR 14.3 LTS**.
- Repair : **2 tâches minimum**, graphe inchangé, **pas une seule itération de For each** ; `latest_repair_id` **dès la 2e réparation**.
- Le **job parameter gagne** sur un task parameter de même clé. Le repair repart du début : un `append` **crée des doublons**.
- `bundle validate` ne construit rien : **`deploy` lance le build** du wheel. Secret client jamais dans `databricks.yml` → **OIDC**.
- CLI : `--rerun-tasks` et `--job-parameters` **n'existent pas**, passer par **`--json`**.

**Phrase-clé** : « Une run → Spark UI ; des mois → tables système ; serverless → query profile »

→ [Topic complet](topics/08-debugging-deploying.md)

---

<a id="topic-09"></a>
## 09 · Data Modeling

> **Le principe** : ranger chaque table selon son accès (clustering ; partition seulement au grain grossier sur une très grosse table) et la compacter, puis servir l'analyse par une étoile gold, des materialized views pour le pré-calcul et des metric views pour définir chaque métrique une seule fois.

```mermaid
mindmap
  root((Data Modeling))
    Partitionnement
      Ne pas partitionner sous 1 To
      Partitionner à faible cardinalité
      Migrer par REPLACE PARTITIONED BY
    Liquid Clustering
      Choisir 1 à 4 clés
      Passer en CLUSTER BY AUTO
      Réorganiser par OPTIMIZE FULL
    Compaction
      Activer auto compaction sur externe
      Laisser PO aux tables managées
    Iceberg
      Clusteriser au lieu de partitionner
      Exposer via Iceberg reads
    Modèle en étoile
      Historiser une dimension en SCD 2
      Choisir une clé déterministe ordonnée
      Déclarer une PK RELY
    MV et metric views
      Pré-calculer l'agrégat en MV
      Définir la mesure en metric view
      Lire une mesure par MEASURE
```

**À ne pas oublier**
- **< 1 To** : pas de partition ; **1 à 100 To** : liquid ; partition envisageable vers **100 To**, **≥ 1 Go** par partition.
- Liquid : **4 clés max**, et sous **10 To** 2 clés font mieux que 4. **Jamais** avec partition ni ZORDER.
- `ALTER ... CLUSTER BY` ne réécrit rien : **`OPTIMIZE FULL`** (DBR 16.0) pour réorganiser l'historique.
- Iceberg managé : **`days()` et `bucket()` refusés** → liquid. Predictive Optimization **pas sur une table externe**.
- MV incrémentale : **serverless + row tracking**. `current_timestamp()` dans le `SELECT` force un **recalcul complet**.
- Metric view : `version` = **spec 1.1**, `source` obligatoire, **pas de `SELECT *`**, mesure lue par **`MEASURE()`**.
- PK **non appliquée**. `monotonically_increasing_id()` instable, `sha2()` non ordonné. **On ne moyenne pas une moyenne**.

**Phrase-clé** : « MV = vite, Metric View = juste »

→ [Topic complet](topics/09-data-modeling.md)

---
