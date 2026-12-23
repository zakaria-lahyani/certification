# 1. Developing Code for Data Processing (Python & SQL) — 23 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-01)

Section la plus lourde : ~14 questions sur 60. Priorité absolue. Fiche validée contre la doc Databricks / Spark de déc. 2026.

## Le principe
- **En une phrase :** la réponse la plus gérée gagne : natif > UDF, pipeline déclaratif > Structured Streaming, environnement serverless > libraries/init scripts, bundle > copie manuelle ; on ne prend la main que si l'énoncé l'exige.
- **L'image à retenir :** une usine automatisée. Les machines (fonction native, pipeline déclaratif, environnement serverless, bundle) produisent en série, réglées et contrôlées d'avance (package testé). L'opérateur ne passe en manuel (UDF, Structured Streaming, init script, copie à la main) que pour la pièce sur mesure que le cahier des charges impose.
- **La question à se poser à l'examen :** « Qu'est-ce que la plateforme peut gérer à ma place ? » La réponse la plus gérée et la moins codée gagne, sauf si l'énoncé exige un contrôle explicite (checkpoint, trigger, sink, état custom).

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Logique partagée entre job et pipeline, tests en CI, même code en prod | Package `src/` construit en wheel + bundle (`deploy -t <target>`) |
| Tâche wheel, script ou dbt en serverless | `environments` du job + `environment_key` (pas `libraries`) |
| La logique existe en fonction Spark | Fonction native, jamais d'UDF |
| Fonction Python gouvernée, appelée depuis un SQL warehouse | UC Python UDF + `ENVIRONMENT` + `GRANT EXECUTE` |
| Source append-only, faible latence | Streaming table |
| Agrégat ou jointure qui doit refléter des corrections passées | Materialized view (incrémentale en serverless) |
| Agrégat fenêtré en Structured Streaming, état qui grossit sans fin | **Watermark** + output mode **`append`** (jamais `complete`) ; upsert → `foreachBatch` + `MERGE` |
| Tester une transformation PySpark en CI | Fonction `DataFrame → DataFrame` appelée par **`df.transform(f)`**, vérifiée par **`assertDataFrameEqual`** (pytest) |
| Flux CDC à historiser / snapshots complets sans CDC | AUTO CDC SCD 2 / AUTO CDC FROM SNAPSHOT |
| Nouveaux champs : jamais d'arrêt, rien de perdu, schéma figé | `cloudFiles.schemaEvolutionMode = rescue` |
| Timers, TTL, checkpoint et cycle de vie maîtrisés | Structured Streaming + `transformWithState` dans un Job |
| Upsert d'un stream dans une table Delta | `foreachBatch` + `MERGE` idempotent |
| Agir selon une valeur / un échec / une liste | If/else / *Run if* / For each |
| Lancer quand un fichier arrive / quand une table change | File arrival trigger / table update trigger |
| Batch nocturne pas urgent, budget serré | `performance_target: STANDARD` |
| Tâche non idempotente en serverless | Décocher l'auto-optimisation (+ `max_retries: 0`) |

## Fiches détaillées par sujet
- [Bundles](01-code-python-sql/01-bundles.md) — structure de projet, `databricks.yml`, resources, artifacts / wheel, targets et presets, variables
- [Dépendances](01-code-python-sql/02-dependances.md) — où déclarer les libs, environment version, wheels en volume, sdist natives, PySpark, diagnostic des échecs
- [UDF](01-code-python-sql/03-udf.md) — natif vs SQL UDF vs Pandas UDF vs Python UDF, fonctions UC Python (`ENVIRONMENT`, batch), limites serverless
- [Pipelines](01-code-python-sql/04-pipelines.md) — API `dp`, Auto Loader et évolution de schéma, ST vs MV, refresh policy, AUTO CDC SCD 1/2, exploitation
- [Choix moteur](01-code-python-sql/05-choix-moteur.md) — Lakeflow SDP vs Structured Streaming, `transformWithState`, contraintes qui tranchent
- [Jobs](01-code-python-sql/06-jobs.md) — If/else, For each, Run if, task values, UI / CLI / API / bundle, triggers, réglages de job
- [Compute](01-code-python-sql/07-compute.md) — serverless vs classic, performance mode, high memory, auto-optimisation, usage policies
- [Tests](01-code-python-sql/08-tests.md) — `assertDataFrameEqual`, `assertSchemaEqual`, `DataFrame.transform`, pytest, Databricks Connect, intégration
- [Streaming avec état](01-code-python-sql/09-streaming-etat.md) — watermarks, output modes, `foreachBatch` idempotent, checkpoints, triggers

## Ce qu'il faut maîtriser
Résumé par sujet : la règle à retenir. Tableaux complets, paramètres et exemples sont dans la fiche détaillée liée.

### 1. Bundles : un projet, plusieurs cibles
- Un seul `databricks.yml` à la racine ; `resources/*.yml` chargés par `include` ; code métier dans `src/` (package wheel construit par `artifacts`) ; tests dans `tests/`. Pas de `%run` en cascade.
- Démarrage : `databricks bundle init default-python` (job + pipeline, requiert `uv`). Cycle : `validate` → `deploy -t <target>` → `run <clé>` → `destroy`.
- `mode: development` : ressources préfixées, schedules en pause. `mode: production` : contrôles (branche Git, `run_as`, permissions).
- Variables résolues au déploiement ; une valeur qui change à chaque run est un job parameter.
- Détail : [Bundles](01-code-python-sql/01-bundles.md) (arborescence, `artifacts`, presets, précédence des variables, ressources en Python).

### 2. Dépendances : tout passe par l'environnement
- Serverless : ni init scripts ni bibliothèques de cluster. Notebook → panneau Environment ou `%pip` ; tâche script / wheel / dbt → `environments` + `environment_key` ; pipeline → `environment: dependencies:` ; UC UDF → clause `ENVIRONMENT`.
- Tâche notebook serverless : *task libraries* non supportées, c'est l'environnement du notebook qui compte.
- Fixer `environment_version` ; publier en CI des wheels dans un volume UC ; incrémenter la version à chaque changement (cache d'environnement).
- Échecs types : sdist native qui ne compile pas, wheel d'une seule architecture, lib qui installe PySpark (*Reset to defaults*), proxy défini au runtime sans effet (`--index-url`).
- Détail : [Dépendances](01-code-python-sql/02-dependances.md) (tableau de diagnostic complet, formats de `dependencies`, DBFS).

### 3. UDF : du natif à la fonction UC

| Type | Quand |
|---|---|
| Fonction native Spark | Toujours en premier |
| SQL UDF (`CREATE FUNCTION … RETURN expr`) | Règle SQL réutilisable, row filter / column mask ; inlinée, utilisable partout |
| Pandas UDF `@pandas_udf` | Calcul Python lourd ; Arrow par lots, jusqu'à ~100x une Python UDF |
| Python UDF `@udf` | Dernier recours (`useArrow=True` réduit le coût) |
| UC Python UDF `LANGUAGE PYTHON` | Python gouverné (`EXECUTE`), appelable depuis un SQL warehouse pro / serverless |
| Batch UC Python UDF | Idem, vectorisé (`PARAMETER STYLE PANDAS` + `HANDLER`, DBR ≥ 16.3) |

- Créer une fonction UC : `USE CATALOG` + `USE SCHEMA` + `CREATE FUNCTION` ; l'appeler : `EXECUTE`.
- Détail : [UDF](01-code-python-sql/03-udf.md) (formes de Pandas UDF, clause `ENVIRONMENT`, sandbox, NULL, `DETERMINISTIC`).

### 4. Lakeflow Pipelines (Spark Declarative Pipelines, ex-DLT) et Auto Loader
- API `from pyspark import pipelines as dp` : `@dp.table` (lecture streaming → ST), `@dp.materialized_view`, `@dp.temporary_view`, `dp.create_streaming_table` + `@dp.append_flow`, `dp.create_auto_cdc_flow`, `dp.create_sink`. `import dlt` = ancienne API.
- Auto Loader : `rescue` (jamais d'arrêt, `_rescued_data`), `addNewColumns` (échec puis restart), `none` (colonnes ignorées), `failOnNewColumns` (arrêt). Dans un pipeline, schemaLocation et checkpoints sont gérés.
- Deux comportements d'exécution d'un pipeline (anciennement **development mode** et **production mode**) :
  - **Development mode** (la doc dit aujourd'hui *fast-start, debugging-focused*) : le cluster est **réutilisé** entre les updates (gardé **2 h** par défaut, `pipelines.clusterShutdown.delay`) et les **retries sont désactivés** pour voir l'erreur tout de suite. C'est le comportement des updates d'un pipeline triggered lancées depuis l'éditeur ou l'UI de monitoring (*Run now*).
  - **Production mode** (*automatic retry and restart*) : **restart** du cluster sur erreur récupérable (fuite mémoire, credentials expirés), **retries** sur erreurs spécifiques (échec de démarrage du cluster), cluster **arrêté** dès la fin du run. C'est le comportement des updates lancées par un **job**, par l'**API**, et de **tout pipeline continuous**.
  - Le comportement suit le déclencheur ; *Run now with different settings* le change pour un run. À ne pas confondre avec `mode: development` d'un bundle (préfixe, schedules en pause), qui verrouille toutefois les pipelines en development mode (preset `pipelines_development`).
- Production : pipeline **triggered** (défaut) lancé par un job → production mode.
- Full refresh d'une ST : données **et** checkpoints vidés. `pipelines.reset.allowed = false` protège une source à rétention courte.
- Détail : [Pipelines](01-code-python-sql/04-pipelines.md) (paramètres `@dp.table`, réglages de production, types d'update) ; Auto Loader avancé (file events, `cleanSource`) : [fiche 02](02-ingestion-acquisition.md#auto-loader-au-niveau-pro--détection-débit-nettoyage).

### 5. Streaming table ou materialized view

| Critère | Streaming table | Materialized view |
|---|---|---|
| Source | Append-only | Quelconque, y compris modifiée |
| Corrections amont, dimension qui change | Non reflétées (sauf AUTO CDC) | Reflétées au refresh |
| Latence | Secondes, voire real-time mode | Secondes à minutes |
| Coût | Rien n'est relu | Incrémental en serverless, recalcul complet sur classic |
| Couche typique | Bronze / silver, cible AUTO CDC | Gold : agrégats, jointures |

- `REFRESH POLICY` d'une MV : `AUTO` (défaut, modèle de coût) ; `INCREMENTAL` (création refusée si la requête n'est pas incrémentalisable ; au refresh, **repli sur un full refresh** si l'incrémental est indisponible) ; `INCREMENTAL STRICT` (au refresh, **échec** `MATERIALIZED_VIEW_NOT_INCREMENTALIZABLE` au lieu du repli) ; `FULL`.
- Détail : [Pipelines](01-code-python-sql/04-pipelines.md#materialized-views--le-refresh-incrémental-en-serverless) (opérateurs incrémentalisables, event log `planning_information`).

### 6. AUTO CDC (ex-`APPLY CHANGES`)
```sql
CREATE OR REFRESH STREAMING TABLE customers;

CREATE FLOW customers_cdc AS AUTO CDC INTO customers
FROM stream(cdc_feed)
KEYS (customer_id)
IGNORE NULL UPDATES
APPLY AS DELETE WHEN op = 'DELETE'
SEQUENCE BY event_ts
COLUMNS * EXCEPT (op, event_ts)
STORED AS SCD TYPE 2
TRACK HISTORY ON (city, segment);
```
- Obligatoires : `KEYS` et `SEQUENCE BY` (triable, jamais NULL). SCD 1 par défaut. SCD 2 : `__START_AT` / `__END_AT`, version courante = `__END_AT IS NULL`.
- `TRACK HISTORY ON` : seules ces colonnes créent une version ; un changement ailleurs met à jour la ligne courante en place.
- Sans `IGNORE NULL UPDATES`, un NULL écrase. `APPLY AS TRUNCATE WHEN` : SCD 1 seulement. Snapshots sans CDC → AUTO CDC FROM SNAPSHOT.
- Requiert serverless ou édition Pro / Advanced ; absent d'Apache SDP open source.
- Détail : [Pipelines](01-code-python-sql/04-pipelines.md#auto-cdc--scd-de-type-1-et-2) (paramètres Python, tombstones, schéma cible).

### 7. Structured Streaming ou Spark Declarative Pipelines
- SDP : minimum de code ; DAG, checkpoints, retries, expectations, AUTO CDC et MV incrémentales gérés.
- Structured Streaming dans un Job : contrôle explicite du checkpoint, du trigger et du cycle de vie, sink arbitraire (`foreachBatch`), code Spark existant.
- `transformWithState` (DBR 16.2+, serverless environment version ≥ 4) remplace `mapGroupsWithState` / `flatMapGroupsWithState`. Il s'utilise aussi dans un flow Python de pipeline, mais « contrôle complet » reste Structured Streaming.
- Détail : [Choix moteur](01-code-python-sql/05-choix-moteur.md) (même besoin codé des deux façons, contraintes qui tranchent).

### 8. Lakeflow Jobs : contrôle de flux, canaux, triggers
- If/else : `==` / `!=` comparent des chaînes, `>`, `>=`, `<`, `<=` des nombres ; branches par `outcome`. For each : `inputs` JSON, `{{input}}`, `concurrency` 1 par défaut, jamais imbriqué. *Run if* : réagir aux statuts (All done pour un nettoyage, At least one failed pour une alerte).
- Task values : `dbutils.jobs.taskValues.set/get` ; références `{{tasks.<t>.values.<k>}}`, `{{job.parameters.<p>}}`.
- Canaux : UI, CLI `databricks jobs …`, REST `/api/2.2/jobs/...` (`reset` remplace tout, `update` est partiel), SDK, bundle (recommandé en CI/CD). `runs/submit` = run ponctuel sans retry.
- Triggers : scheduled, file arrival, table update, continuous (seul, sans override) ; 5 par job. Pattern recommandé : file arrival + Auto Loader en `availableNow`.
- Réglages : `max_concurrent_runs` 1 par défaut. Au-delà : si la **queue** est activée (défaut des jobs créés dans l'UI depuis le 15/04/2024), le run est **mis en file** jusqu'à **48 h** ; sinon il est **sauté** (`MAXIMUM_CONCURRENT_RUNS_REACHED`). Aucun timeout, `max_retries` 0.
- Détail : [Jobs](01-code-python-sql/06-jobs.md) (YAML If/else et For each, limites des triggers, références dynamiques).

### 9. Compute
- Serverless par défaut : ni init scripts, ni Spark UI, ni RDD. Classic jobs compute pour JAR / Maven en notebook, init scripts, confs Spark avancées, Spark UI, `processingTime`.
- Performance mode (réglage de job) : optimized (défaut) vs **Standard** (démarrage 4 à 6 min, moins de DBU). Exception : refresh planifié d'une MV / ST, standard par défaut.
- High memory : 32 Go de REPL, tâches notebook seulement. Auto-optimisation : peut rejouer une tâche → la décocher si non idempotente (`disable_auto_optimization`).
- Usage policy : tags d'attribution des coûts, pas de plafond ; un pipeline lancé par un job n'hérite pas de la policy du job.
- Classic : `data_security_mode` = `DATA_SECURITY_MODE_STANDARD`, `_DEDICATED` ou `_AUTO` (`USER_ISOLATION` et `SINGLE_USER` = alias legacy).
- Détail : [Compute](01-code-python-sql/07-compute.md) (limites chiffrées serverless, portée du performance mode, environment version).

### 10. Tests unitaires et d'intégration
```python
from pyspark.testing import assertDataFrameEqual, assertSchemaEqual
from pyspark.sql import DataFrame, functions as F

def add_vat(df: DataFrame, rate: float = 0.2) -> DataFrame:
    return df.withColumn("ttc", F.col("ht") * (1 + rate))

def test_add_vat(spark):
    out = spark.createDataFrame([(10.0,)], "ht double").transform(add_vat)
    expected = spark.createDataFrame([(10.0, 12.0)], "ht double, ttc double")
    assertDataFrameEqual(out, expected)
    assertSchemaEqual(out.schema, expected.schema)
```
- `assertDataFrameEqual` : ordre des lignes ignoré, tolérances par défaut, accepte une liste de `Row`. `assertSchemaEqual` : deux `StructType`.
- Fixture `spark` : Spark local ou Databricks Connect. Intégration : `bundle deploy -t staging` + `bundle run`, puis promotion.
- Détail : [Tests](01-code-python-sql/08-tests.md) (signatures complètes, conftest, pytest en notebook, chaîne CI).

### 11. Streaming avec état
- Watermark : borne l'état ; données dans le seuil toujours traitées. Watermark obligatoire pour une jointure stream-stream outer.
- Output modes : append émet une fenêtre finalisée, update est refusé par le sink Delta, complete ne purge jamais l'état.
- Checkpoint : un par requête ; changer clés, agrégats ou opérateurs à état → nouveau checkpoint.
- `foreachBatch` est at-least-once → `MERGE` qui écrase par clé, ou `txnAppId` + `txnVersion = batch_id`.
- Serverless : `availableNow` (ou `once`, déprécié) ; ni `processingTime` ni continu.
- Détail : [Streaming avec état](01-code-python-sql/09-streaming-etat.md) (code `foreachBatch` + `MERGE`, changements autorisés sur un checkpoint, exactly-once de bout en bout).

## Mind map
```mermaid
mindmap
  root((Code Python SQL))
    Bundles
      package wheel dans src
      tests pytest en CI
      targets dev et prod
    Dépendances
      environment version figée
      wheel dans un volume UC
      wheels x86 et ARM
      jamais PySpark
    UDF
      natif puis SQL UDF
      Pandas UDF vectorisée
      UC Python avec ENVIRONMENT
    Pipelines
      Auto Loader rescue
      ST en ajout seul
      MV incrémentale serverless
      AUTO CDC SCD 1 ou 2
    Choix moteur
      SDP déclaratif géré
      Structured Streaming contrôlé
    Jobs
      If else sur une valeur
      For each borné
      UI API CLI bundle
      triggers fichier table continu
    Compute
      performance mode Standard
      high memory notebook
      auto-optimisation et retries
    Tests
      assertDataFrameEqual
      assertSchemaEqual
      DataFrame transform
    Streaming état
      watermark borne l'état
      modes append update complete
      foreachBatch idempotent
      checkpoint par requête
```

## Cheat codes

| Formule | Ce qu'elle rappelle |
|---|---|
| **« Ça s'ajoute → ST, ça change → MV »** | Source qui ne fait qu'ajouter : streaming table. Amont corrigé, dimension qui change, agrégat : materialized view |
| **« Plus loin de la JVM, plus lent »** | Natif > SQL UDF > Pandas UDF > Python UDF : chaque aller-retour JVM ↔ Python coûte. Gouvernance ou SQL warehouse → fonction UC |
| **« Qui, quand, comment, quoi »** | AUTO CDC dans l'ordre des clauses : `KEYS` (qui), `SEQUENCE BY` (quand), `STORED AS SCD TYPE` (comment), `TRACK HISTORY ON` (quoi historiser) |
| **« rescue = canot de sauvetage »** | Le navire continue, rien ne tombe à l'eau (`_rescued_data`). `addNewColumns` fait escale puis repart, `none` laisse les passagers à quai, `failOnNewColumns` reste au port |
| **« Le watermark oublie, le checkpoint se souvient »** | Watermark = ce qu'on peut purger de l'état. Checkpoint = où reprendre sans doublon |
| **« foreachBatch peut bégayer »** | At-least-once : un lot peut être rejoué. Écrire pour que la répétition ne compte pas (MERGE qui écrase, `txnAppId` + `txnVersion`) |
| **« == lit du texte, > compte des nombres »** | Opérateurs If/else : `12.0 == 12` est faux |
| **« Le trigger dit ce qu'il surveille »** | File arrival → fichiers, table update → tables, scheduled → horloge, continuous → rien (relance dès la fin, seul, sans override) |

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| ~14 sur 60 | Questions de cette section (23 %) | La plus lourde |
| 1 GiB | Mémoire d'une sandbox UDF serverless, non configurable | |
| ~100x | Gain annoncé d'une Pandas UDF sur une Python UDF | |
| 10 000 | Lignes par lot Arrow (`maxRecordsPerBatch`), sans effet en serverless | |
| 4 à 6 min | Démarrage en performance mode Standard (optimized : < 1 min) | Standard = patient et économe |
| 16 → 32 Go | Mémoire REPL du notebook, Standard → High memory | High = double |
| 7 jours | Durée max d'un run serverless | |
| 2 jours | Rétention des tombstones AUTO CDC (`pipelines.cdc.tombstoneGCThresholdInSeconds`) | |
| 2 h | Cluster gardé après un run manuel de pipeline (`pipelines.clusterShutdown.delay`) | |
| 4 s / 1 min / 10 min | Défauts de `pipelines.trigger.interval` (streaming / complet sur Delta / sources non Delta), mode continu seulement | |
| 50 Go ou 1 000 fichiers | Échantillon d'inférence de schéma Auto Loader | |
| 1 | `concurrency` d'un For each et `max_concurrent_runs` d'un job, par défaut | Un à la fois |
| 5 000 car. / 48 Ko / 10 000 car. | Limites d'entrée d'un For each : zone *Inputs* / task value / job parameter | |
| 48 h | Attente max d'un run en queue | |
| 0 | `max_retries` (−1 = illimité) et `timeout_seconds` par défaut | |
| 5 | Triggers max par job | |
| 12 000 | Triggers actifs max par workspace (en pause : non comptés) | |
| 25 (10) | Tables max d'un table update trigger (au-delà de 10 : file events requis) | |
| 50 / 10 000 | Sans file events : jobs file arrival par workspace / fichiers par chemin | Avec file events : pas de limite |
| ~1 min | Fréquence de contrôle d'un file arrival trigger | |
| `1e-5` / `1e-8` | `rtol` / `atol` par défaut d'`assertDataFrameEqual` | |
| Spark 3.5 / 4.0 | `assertDataFrameEqual` et `useArrow` / options `ignore*` (DBR 17.0) | |
| DBR 16.2 / 17.3 LTS | `transformWithState` / RocksDB par défaut | |
| DBR 16.3 | Batch UC Python UDF sur classic | |
| DBR 15.1 | Bibliothèques à la racine DBFS désactivées par défaut | |
| Env. version 4 / 5 / 6 | `transformWithState` / `df.cache()` en preview / `SECRETS` des UC UDF | |
| CLI 0.241.0 | `performance_target` dans un bundle | |
| 15/04/2024 | Queue activée par défaut pour les jobs créés dans l'UI | |

## Pièges d'examen
- **`APPLY CHANGES INTO` / `dlt.apply_changes`** : ancienne syntaxe. Sur le nouvel examen, cherche **AUTO CDC** / `dp.create_auto_cdc_flow` (même signature).
- **`import dlt` / `@dlt.table`** : ancienne API, encore fonctionnelle. L'API recommandée est `from pyspark import pipelines as dp`.
- **Streaming table pour un agrégat ou une jointure qui doit refléter des corrections passées** : faux, c'est une **materialized view**.
- **« MV = toujours incrémentale »** : seulement en serverless. Sur classic, recalcul complet.
- **« `REFRESH POLICY INCREMENTAL` échoue si un refresh ne peut pas être incrémental »** : non, il se replie sur un full refresh. C'est `INCREMENTAL STRICT` qui échoue.
- **Mode complete pour « garder tout l'état pour être correct »** : l'état n'est jamais purgé (même avec un watermark). Bonne réponse : watermark + `append` (ou `foreachBatch` + `MERGE` pour des mises à jour) en Structured Streaming, ou une **materialized view** si on passe au déclaratif.
- **`outputMode("update")` vers une table Delta** : non supporté. Upsert = `foreachBatch` + `MERGE`.
- **Partager un checkpoint entre deux requêtes**, le supprimer pour « accélérer la reprise » ou le garder après avoir changé les clés d'agrégation : casse l'exactly-once / la reprise.
- **`foreachBatch` « exactly-once » par défaut** : non, at-least-once. Il faut `txnAppId` / `txnVersion` ou un MERGE idempotent.
- **`processingTime` ou trigger continu en serverless** : non supportés. `availableNow` (ou `once`, déprécié). Real-time mode : pas de requête directe en notebook ou job serverless.
- **UDF de session (`@udf`, `spark.udf.register`) appelée depuis un SQL warehouse ou par une autre équipe** : impossible, il faut une **fonction UC**.
- **Init scripts pour installer des libs en serverless** : n'existent pas, passe par l'environnement serverless.
- **`libraries:` sur une tâche serverless** : refusé. Notebook → environnement du notebook ; script, wheel, dbt → `environment_key`.
- **Installer une lib qui tire PySpark** sur serverless : casse la session.
- **Wheel native `x86_64` seule en serverless** : échecs intermittents, l'architecture CPU n'est pas garantie.
- **`SEQUENCE BY` sur une colonne parfois NULL** : non supporté.
- **`APPLY AS TRUNCATE WHEN` avec SCD 2** : non supporté.
- **Source qui n'envoie que les colonnes modifiées, sans `IGNORE NULL UPDATES`** : les NULL écrasent les valeurs.
- **AUTO CDC sur un pipeline classic édition Core** : non supporté (serverless ou Pro/Advanced).
- **For each imbriqué** ou tableau de 10 000 éléments dans *Inputs* : impossible. Table de lookup.
- **High memory pour accélérer Spark** : non, c'est la mémoire REPL du notebook (driver Python), pas celle des exécuteurs.
- **`max_retries: 0` pour protéger une tâche non idempotente en serverless** : insuffisant, l'auto-optimisation peut la rejouer.
- **`assertSchemaEqual(df1, df2)`** : prend des `StructType` (`df.schema`).
- **`assertDataFrameEqual` qui échouerait sur un ordre de lignes différent** : non, `checkRowOrder=False` par défaut.
- **Job planifié toutes les 5 min qui « surveille » un dossier** : la réponse attendue est un **file arrival trigger** (idéalement + Auto Loader). Pour réagir à la mise à jour d'une table amont : **table update trigger**, pas un cron.
- **Continuous trigger + paramètres différents par run** ou combiné à un schedule : impossible.
- **Pipeline continuous pour un rafraîchissement horaire** : triggered (plus économique), lancé par un job planifié. `pipelines.trigger.interval` n'a d'effet qu'en continu.
- **Pipeline lancé par un job qui « hérite » de la usage policy du job** : non, la policy se règle sur le pipeline.

## Lab guidé
Durée : 75–90 min. **Free Edition suffit** pour les étapes 1 à 6 (serverless, UC, pipelines, jobs). Performance mode Standard, High memory et `disable_auto_optimization` se testent sur un workspace payant (étape 7). Remplace `workspace` par ton catalogue (en Free Edition, le catalogue par défaut s'appelle `workspace`).

**Étape 1 — Préparer les données (10 min)** · notebook serverless
```python
CAT, SCH = "workspace", "lab01"
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CAT}.{SCH}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {CAT}.{SCH}.raw")
base = f"/Volumes/{CAT}/{SCH}/raw"

import json, random
for i in range(3):
    rows = [{"order_id": i*100+j, "store": random.choice(["PAR","LYO"]),
             "amount": round(random.uniform(-5, 100), 2),
             "ts": f"2027-02-01T10:{j%60:02d}:00"} for j in range(100)]
    dbutils.fs.put(f"{base}/orders/part_{i}.json", "\n".join(json.dumps(r) for r in rows), True)

spark.sql(f"""CREATE OR REPLACE TABLE {CAT}.{SCH}.cdc_customers
  (customer_id INT, name STRING, city STRING, email STRING, op STRING, seq INT)""")
spark.sql(f"""INSERT INTO {CAT}.{SCH}.cdc_customers VALUES
  (1,'Ana','Paris','a@x.fr','UPSERT',1), (2,'Bob','Lyon','b@x.fr','UPSERT',1),
  (1,'Ana','Lille','a@x.fr','UPSERT',2), (2,'Bob','Lyon','bob@x.fr','UPSERT',2)""")
```
→ Attendu : 3 fichiers JSON dans le Volume, 4 événements CDC.

**Étape 2 — Pipeline Auto Loader + AUTO CDC + MV (25 min)** · Jobs & Pipelines → *ETL pipeline* → serverless, catalogue/schéma `workspace.lab01`, fichier Python :
```python
from pyspark import pipelines as dp
from pyspark.sql.functions import col, expr, to_timestamp

RAW = "/Volumes/workspace/lab01/raw/orders"

@dp.table
def bronze_orders():
    return (spark.readStream.format("cloudFiles")
            .option("cloudFiles.format", "json")
            .option("cloudFiles.inferColumnTypes", "true")
            .option("cloudFiles.schemaEvolutionMode", "rescue")
            .load(RAW))

@dp.table
@dp.expect_or_drop("positive_amount", "amount > 0")
def silver_orders():
    return spark.readStream.table("bronze_orders").withColumn("ts", to_timestamp("ts"))

@dp.materialized_view
def gold_store_totals():
    return spark.read.table("silver_orders").groupBy("store").sum("amount")

@dp.temporary_view
def cdc_src():
    return spark.readStream.table("workspace.lab01.cdc_customers")

dp.create_streaming_table("dim_customer")
dp.create_auto_cdc_flow(
    target="dim_customer", source="cdc_src", keys=["customer_id"],
    sequence_by=col("seq"), apply_as_deletes=expr("op = 'DELETE'"),
    except_column_list=["op", "seq"], stored_as_scd_type=2,
    track_history_column_list=["city"])
```
→ Lance *Start*. Attendu : graphe à 5 nœuds. Dans `dim_customer`, client 1 a **2 lignes** (Paris fermée, Lille courante avec `__END_AT` NULL). Client 2 a **1 ligne** avec `bob@x.fr` : le changement d'email (non historisé) a mis à jour la ligne en place. Le panneau qualité montre des lignes supprimées par `positive_amount`.

**Étape 3 — Faire évoluer les sources (10 min)**
```python
dbutils.fs.put(f"{base}/orders/part_9.json",
  json.dumps({"order_id": 999, "store": "PAR", "amount": 10.0,
              "ts": "2027-02-01T11:00:00", "coupon": "WELCOME"}), True)
spark.sql(f"""INSERT INTO {CAT}.{SCH}.cdc_customers VALUES
  (2,'Bob','Lyon','bob@x.fr','DELETE',3), (1,'Ana','Nice','a@x.fr','UPSERT',0)""")
```
→ Relance le pipeline. Attendu : le pipeline **n'échoue pas**, `coupon` apparaît dans `_rescued_data` de `bronze_orders`. Client 2 : plus de version courante (supprimé). L'événement `seq=0` pour Ana arrive en retard : la version courante **reste Lille** (hors ordre géré par `SEQUENCE BY`). L'événement ancien peut apparaître comme version historique : observe-le. Change le mode en `addNewColumns`, full refresh de `bronze_orders` puis ajoute un nouveau champ : observe l'échec puis la reprise au run suivant.

**Étape 4 — Structured Streaming avec état (15 min)** · notebook serverless
```python
from pyspark.sql.functions import window, col
chk = f"/Volumes/{CAT}/{SCH}/raw/_chk/store_counts"
q = (spark.readStream.table(f"{CAT}.{SCH}.silver_orders")
     .withWatermark("ts", "10 minutes")
     .groupBy(window("ts", "5 minutes"), "store").count()
     .writeStream.outputMode("update")
     .option("checkpointLocation", chk)
     .trigger(availableNow=True)
     .toTable(f"{CAT}.{SCH}.store_counts"))
```
→ Attendu : **erreur**, le sink Delta ne supporte pas `update`. Remplace par un `foreachBatch` qui fait un `MERGE` sur `(window, store)` (modèle dans [Streaming avec état](01-code-python-sql/09-streaming-etat.md#foreachbatch-idempotent--upsert-et-append-rejouables)), avec un nouveau checkpoint. Relance deux fois : la seconde exécution ne traite **rien** (offsets déjà commités dans le checkpoint). Essaie `.trigger(processingTime="1 minute")` : refusé en serverless.

**Étape 5 — Test unitaire local (10 min)** · sur ton poste (`pip install pyspark pytest`)
```python
# tests/test_transforms.py
from pyspark.sql import SparkSession
from pyspark.testing import assertDataFrameEqual

def clean(df): return df.where("amount > 0").withColumn("amount", df.amount * 1.0)

def test_clean():
    spark = SparkSession.builder.master("local[1]").getOrCreate()
    src = spark.createDataFrame([(2, 0.1 + 0.2), (1, -1.0), (3, 5.0)], "id int, amount double")
    exp = spark.createDataFrame([(3, 5.0), (2, 0.3)], "id int, amount double")
    assertDataFrameEqual(src.transform(clean), exp)              # passe
    assertDataFrameEqual(src.transform(clean), exp, checkRowOrder=True)  # échoue
```
→ Attendu : le 1er assert passe (ordre ignoré, tolérance `rtol`), le 2e échoue avec un diff lisible.

**Étape 6 — Bundle + Job If/else + For each via CLI (15 min)** · CLI installée et authentifiée (`databricks auth login`)
```bash
databricks bundle init default-python      # nom : lab01_bundle
cd lab01_bundle
```
Crée `src/count_rows.py` (`dbutils.jobs.taskValues.set(key="n", value=spark.table("workspace.lab01.silver_orders").count())`) et `src/load_one.py` (`print(dbutils.widgets.get("table"))`), puis `resources/control.job.yml` :
```yaml
resources:
  jobs:
    lab_control_flow:
      name: lab_control_flow
      parameters:
        - { name: tables, default: '["orders","customers","stores"]' }
      tasks:
        - task_key: count
          notebook_task: { notebook_path: ../src/count_rows.py }
        - task_key: check
          depends_on: [ { task_key: count } ]
          condition_task: { op: GREATER_THAN, left: "{{tasks.count.values.n}}", right: "0" }
        - task_key: load_all
          depends_on: [ { task_key: check, outcome: "true" } ]
          for_each_task:
            inputs: "{{job.parameters.tables}}"
            concurrency: 2
            task:
              task_key: load_one
              notebook_task:
                notebook_path: ../src/load_one.py
                base_parameters: { table: "{{input}}" }
```
```bash
databricks bundle validate
databricks bundle deploy -t dev
databricks bundle run lab_control_flow -t dev
databricks jobs list --name lab_control_flow          # récupère le JOB_ID (préfixé [dev ...])
databricks jobs run-now <JOB_ID> --json '{"job_parameters": {"tables": "[\"orders\"]"}}'
```
→ Attendu : 3 itérations (2 en parallèle) au 1er run, 1 seule au 2e. Dans l'UI, le tableau des itérations du For each. Modifie `right: "100000"` : la branche `load_all` est sautée.

**Étape 7 — Workspace payant uniquement (5 min)** · Job details : décoche *Performance optimized* (Standard) et note le temps de démarrage. Retry policy d'une tâche : décoche *Enable serverless auto-optimization*. Environnement d'un notebook : *Memory* → High. Puis `databricks bundle destroy -t dev` et `DROP SCHEMA workspace.lab01 CASCADE`.

## Questions d'entraînement

**Q1.** *(Obj. : project structures for Declarative Automation Bundles / CI/CD)*
A team has 40 notebooks with copy-pasted transformation functions. They want to share the logic between a Lakeflow Job and a Lakeflow pipeline, run unit tests in their CI system on every pull request, and promote the same code to production. What should they do?
- A. Keep the functions in a shared notebook, `%run` it from every notebook, and validate changes by running the notebooks in production.
- B. Copy the functions into a production workspace folder, append it to `sys.path`, and deploy with `databricks workspace import-dir`.
- C. Move the logic into a Python package under `src/` built as a wheel by the bundle's `artifacts`, keep notebooks thin, run `pytest` in CI, then deploy with `databricks bundle deploy -t prod`.
- D. Merge all logic into a single large notebook task so that no dependency management is needed.
<details><summary>Réponse</summary>

**C.** Le package dans `src/` est importable par le job (wheel) et le pipeline, testable hors notebook avec pytest en CI, et le bundle déploie le même artefact sur chaque cible.
- A : `%run` n'est pas testable unitairement en CI et tester en prod est l'inverse du CI/CD.
- B : manipulation de `sys.path` fragile, pas de versionnage ni de cibles. `import-dir` ne gère pas jobs et pipelines.
- D : un notebook monolithique n'est ni modulaire ni testable.
</details>

**Q2.** *(Obj. : dependency troubleshooting / serverless environments)*
This bundle resource runs on serverless compute (no cluster is defined). The deployment is rejected because the task configuration is invalid for serverless.
```yaml
resources:
  jobs:
    ingest:
      tasks:
        - task_key: main
          python_wheel_task: { package_name: my_pkg, entry_point: main }
          libraries:
            - whl: ../dist/*.whl
```
What is the correct fix?
- A. Add a compute-scoped init script that runs `pip install` on the wheel.
- B. Add a job-level `environments` entry whose `spec` sets `environment_version` and lists `../dist/*.whl` in `dependencies`, and set `environment_key` on the task.
- C. Add the Spark configuration `spark.jars` pointing to the wheel.
- D. Convert the task to a notebook task and keep the `libraries` block, because notebook tasks accept task libraries on serverless.
<details><summary>Réponse</summary>

**B.** En serverless, les tâches Python script, wheel et dbt exigent un `environment_key` qui pointe vers un environnement de job (`environment_version` + `dependencies`).
- A : les init scripts n'existent pas en serverless.
- C : `spark.jars` concerne les JAR, et la plupart des confs Spark ne sont pas réglables en serverless.
- D : les *task libraries* ne sont justement pas supportées pour les tâches notebook serverless.
</details>

**Q3.** *(Obj. : UDFs including Unity Catalog functions)*
Analysts query a serverless SQL warehouse. They need a reusable function that normalizes phone numbers with the `phonenumbers` PyPI library. Access must be governed with grants, and other teams must be able to discover it. What should the engineer create?
- A. A Unity Catalog function with `LANGUAGE PYTHON` and an `ENVIRONMENT` clause listing `phonenumbers` in `dependencies`, then `GRANT EXECUTE` to the analysts group.
- B. A `@udf` function registered with `spark.udf.register` in a shared notebook that analysts run before their queries.
- C. A `@pandas_udf` deployed in a nightly job that writes normalized numbers back into every table.
- D. An init script on the SQL warehouse that installs `phonenumbers`, plus a SQL UDF that calls it.
<details><summary>Réponse</summary>

**A.** Une UC Python UDF est gouvernée par UC (`EXECUTE`), découvrable, appelable depuis un SQL warehouse pro/serverless, et la clause `ENVIRONMENT` déclare ses dépendances PyPI.
- B : une UDF de session n'existe que dans la SparkSession courante et n'est pas utilisable depuis un SQL warehouse.
- C : ce n'est pas une fonction réutilisable, et cela duplique les données.
- D : pas d'init scripts sur un SQL warehouse, et une SQL UDF ne peut pas importer une lib Python.
</details>

**Q4.** *(Obj. : UDFs — performance)*
A job processes 2 billion rows with this code and is slow:
```python
from pyspark.sql.functions import udf
@udf("double")
def score(x):
    import math
    return math.log1p(x) * 3.0

df = df.withColumn("s", score("amount"))
```
Which change gives the largest speed-up with the least code?
- A. Register the same logic as a scalar Unity Catalog Python UDF.
- B. Increase `spark.sql.shuffle.partitions` to 2000.
- C. Rewrite it as a `@pandas_udf` taking and returning a `pd.Series`.
- D. Replace the UDF with the built-in expression `F.log1p("amount") * 3.0`.
<details><summary>Réponse</summary>

**D.** `log1p` existe en fonction native : exécution JVM/Photon, sans sérialisation vers Python ni UDF. Le natif bat toujours n'importe quelle UDF.
- A : une UC Python UDF scalaire reste une exécution Python ligne par ligne, en sandbox.
- B : le code ne fait aucun shuffle, ce réglage ne change rien.
- C : une Pandas UDF serait bien plus rapide que `@udf`, mais reste plus lente et plus complexe que la fonction native.
</details>

**Q5.** *(Obj. : production streaming pipelines with Lakeflow Pipelines and Auto Loader)*
A bronze streaming table ingests partner JSON files with Auto Loader. The partner adds fields without notice. The pipeline must never stop because of a new field, no incoming data may be lost, and the table schema must stay unchanged until a reviewed release. Which setting meets all requirements?
- A. `cloudFiles.schemaEvolutionMode = "rescue"`
- B. `cloudFiles.schemaEvolutionMode = "addNewColumns"`
- C. `cloudFiles.schemaEvolutionMode = "none"` without a rescued data column
- D. `cloudFiles.schemaEvolutionMode = "failOnNewColumns"`
<details><summary>Réponse</summary>

**A.** `rescue` ne fait jamais évoluer le schéma, n'échoue pas, et range les champs inconnus dans `_rescued_data` : rien n'est perdu.
- B : ajoute la colonne (le schéma change) et le stream échoue avec `UnknownFieldException` avant de repartir.
- C : les nouvelles colonnes sont ignorées → perte de données.
- D : le stream s'arrête jusqu'à intervention manuelle.
</details>

**Q6.** *(Obj. : streaming table vs materialized view)*
In a serverless pipeline, `silver_orders_enriched` is a streaming table that joins the orders stream with the `customers` dimension. When a customer's segment changes, dashboards must show the new segment on all of that customer's orders, including old ones. Hourly freshness is acceptable and cost matters. What should the engineer do?
- A. Keep the streaming table and schedule a full refresh every hour.
- B. Define `orders_enriched` as a materialized view that performs the join, refreshed hourly.
- C. Add a watermark on the orders stream so the join is recomputed when the dimension changes.
- D. Define the join as a temporary view in the pipeline and point dashboards to it.
<details><summary>Réponse</summary>

**B.** Une jointure stream-static dans une streaming table n'est pas recalculée quand la dimension change. Une materialized view recalcule la jointure et, en serverless, se rafraîchit de façon incrémentale quand c'est possible.
- A : un full refresh horaire retraite toute la source et vide les checkpoints : coûteux et risqué.
- C : le watermark borne l'état, il ne déclenche aucun recalcul des lignes déjà émises.
- D : une vue temporaire n'est pas persistée et n'est utilisable que dans le pipeline, pas par des dashboards.
</details>

**Q7.** *(Obj. : AUTO CDC, SCD Type 1/2)*
```python
dp.create_streaming_table("dim_customer")
dp.create_auto_cdc_flow(
    target="dim_customer", source="customers_cdc", keys=["customer_id"],
    sequence_by=col("event_ts"), stored_as_scd_type=2,
    track_history_column_list=["city"])
```
Customer 42 currently has one active row. A new event with a later `event_ts` changes only their `email`. What happens in `dim_customer`?
- A. The current row is closed (`__END_AT` set) and a new version is inserted.
- B. The event is discarded because `email` is not tracked.
- C. The update fails because every changed column must appear in `track_history_column_list`.
- D. The active row (`__END_AT IS NULL`) is updated in place with the new email; no new version is created.
<details><summary>Réponse</summary>

**D.** Avec `track_history_column_list`, seules les colonnes listées créent une nouvelle version SCD 2. Les autres colonnes sont mises à jour sur la version courante.
- A : ce serait le comportement si `email` était historisée (ou sans liste, où toutes les colonnes le sont).
- B : la valeur n'est pas ignorée, elle est appliquée sans historique.
- C : aucune contrainte de ce type, la liste sert justement à limiter l'historique.
</details>

**Q8.** *(Obj. : Structured Streaming vs Spark Declarative Pipelines)*
A team must sessionize clickstream events per user: keep several custom state variables per user, emit a session when a 30-minute inactivity timer fires, and expire state with a TTL. They also require explicit control over the checkpoint location, trigger and query lifecycle. Which approach fits best?
- A. A materialized view grouping clicks by user and 30-minute windows.
- B. An AUTO CDC flow with `stored_as_scd_type=2` keyed on user ID.
- C. A Structured Streaming query using `transformWithState`, run as a Lakeflow Job task.
- D. A pipeline streaming table using `dropDuplicatesWithinWatermark` on user ID.
<details><summary>Réponse</summary>

**C.** `transformWithState` offre plusieurs variables d'état, des timers et un TTL. Structured Streaming donne le contrôle explicite du checkpoint, du trigger et du cycle de vie demandé.
- A : une MV n'est pas faite pour un état custom à faible latence, et des fenêtres fixes ne sont pas des sessions par inactivité.
- B : AUTO CDC applique des changements de lignes, ce n'est pas un moteur d'état arbitraire.
- D : déduplique des événements, ne construit pas de sessions.
</details>

**Q9.** *(Obj. : Lakeflow Jobs control flow, If/Else and For Each)*
`check_new_files` is an If/else condition task that depends on `list_tables`, which calls `dbutils.jobs.taskValues.set(key="tables", value=[{"name": "orders"}, {"name": "items"}, ...])`.
```yaml
- task_key: load_tables
  depends_on:
    - { task_key: check_new_files, outcome: "true" }
  for_each_task:
    inputs: "{{tasks.list_tables.values.tables}}"
    concurrency: 4
    task:
      task_key: load_one
      notebook_task:
        notebook_path: ../src/load.py
        base_parameters: { table: "{{input.name}}" }
```
Which statement is true?
- A. `load_one` runs exactly 4 times, once per concurrency slot.
- B. When the condition is true, `load_one` runs once per array element, at most 4 at a time, each receiving the element's `name` field.
- C. The nested task could be replaced by another `for_each_task` to iterate over partitions of each table.
- D. `check_new_files` must be a notebook that returns a boolean through `dbutils.notebook.exit()`.
<details><summary>Réponse</summary>

**B.** For each itère sur chaque élément du tableau (ici fourni par une task value), `concurrency` limite le parallélisme, `{{input.name}}` lit le champ de l'objet courant, et `outcome: "true"` rattache la tâche à la branche vraie.
- A : `concurrency` = parallélisme max, pas nombre d'itérations.
- C : un For each ne peut pas contenir un autre For each.
- D : une tâche If/else compare deux opérandes, elle n'exécute pas de notebook.
</details>

**Q10.** *(Obj. : compute and configuration — serverless performance mode, auto-optimization)*
A nightly serverless job has a 3-hour window and a tight budget. One of its tasks calls an external billing API that charges customers and is not idempotent. Which configuration is most appropriate?
- A. Keep performance-optimized mode and raise the task's maximum retries to 3.
- B. Move to a classic job cluster with an init script that disables retries.
- C. Use standard performance mode and enable high memory on the API task.
- D. Use standard performance mode (`performance_target: STANDARD`) and disable serverless auto-optimization in the API task's retry policy.
<details><summary>Réponse</summary>

**D.** Standard démarre plus lentement (4–6 min) mais consomme moins de DBU, ce qui convient à une fenêtre de 3 h. Désactiver l'auto-optimisation empêche les retries automatiques qui factureraient deux fois.
- A : plus cher, et plus de retries = plus de risque de double facturation.
- B : abandonne le serverless sans raison. Les retries se règlent sur la tâche, pas par init script.
- C : high memory augmente les DBU, est réservé aux tâches notebook et ne règle pas les retries.
</details>

**Q11.** *(Obj. : unit tests with assertDataFrameEqual / DataFrame.transform)*
```python
actual = spark.createDataFrame([(2, 0.1 + 0.2), (1, 1.0)], "id int, v double")
expected = spark.createDataFrame([(1, 1.0), (2, 0.3)], "id int, v double")
assertDataFrameEqual(actual, expected)
```
What is the result?
- A. The assertion passes: row order is ignored by default and `0.30000000000000004` is within the default relative tolerance.
- B. The assertion fails because rows are in a different order.
- C. The assertion fails because floating-point values are compared exactly.
- D. The assertion raises an error because `checkRowOrder=True` is required when both inputs are DataFrames.
<details><summary>Réponse</summary>

**A.** `checkRowOrder=False` par défaut, et les doubles sont comparés avec `rtol=1e-5` / `atol=1e-8`.
- B : il faudrait passer `checkRowOrder=True` pour que l'ordre compte.
- C : les tolérances s'appliquent par défaut.
- D : aucun paramètre n'est obligatoire, `checkRowOrder` vaut `False` par défaut.
</details>

**Q12.** *(Obj. : stateful Structured Streaming — output modes, foreachBatch, checkpoints)*
```python
(events.withWatermark("ts", "10 minutes")
   .groupBy(window("ts", "5 minutes"), "store").count()
   .writeStream.outputMode("update")
   .option("checkpointLocation", chk)
   .trigger(availableNow=True)
   .toTable("main.gold.store_counts"))
```
The query fails. Dashboards must see partial counts updated on every run (not only after a window closes), state must stay bounded, and restarts must not double-count. What should the engineer do?
- A. Switch to `outputMode("complete")` and keep the watermark.
- B. Remove the watermark so that update mode is accepted.
- C. Keep update mode and write with `foreachBatch`, merging each micro-batch into the table on `(window, store)` with `WHEN MATCHED THEN UPDATE SET *`.
- D. Replace `availableNow` with `trigger(processingTime="1 minute")`.
<details><summary>Réponse</summary>

**C.** Le sink Delta ne supporte pas `update`. `foreachBatch` + `MERGE` applique les compteurs mis à jour de chaque lot. Un MERGE qui écrase par clé est idempotent en cas de rejeu, le watermark borne l'état et le checkpoint assure la reprise.
- A : complete fonctionne sur Delta mais réécrit tout le résultat et ne purge jamais l'état.
- B : le problème vient du sink, pas du watermark. Sans watermark, l'état devient non borné.
- D : le trigger n'a rien à voir avec le mode de sortie, et `processingTime` n'est pas supporté en serverless.
</details>

**Q13.** *(Obj. : create and automate ETL workloads using Lakeflow Jobs)*
A partner drops CSV files at irregular times into a Unity Catalog volume. Today a job runs every 5 minutes on a schedule, lists the folder and often starts runs that find nothing. The team wants runs to start only when new files land, at most once every 15 minutes, and each file to be processed exactly once. What should the engineer configure?
- A. A continuous trigger on the job, with a job parameter override that passes the new file names.
- B. A file arrival trigger on the volume path with *Minimum time between triggers* = 900 seconds, and a task that reads the files with Auto Loader using `trigger(availableNow=True)`.
- C. A table update trigger on the volume, with *Wait after last change* = 900 seconds.
- D. Keep the 5-minute schedule and add an If/else task that checks `dbutils.fs.ls` before running the notebook.
<details><summary>Réponse</summary>

**B.** Le **file arrival trigger** surveille un volume UC ou une external location (environ une fois par minute) et ne lance un run que s'il y a de nouveaux fichiers. *Minimum time between triggers* = 900 s limite à un run par 15 min. Auto Loader en `availableNow` garantit le traitement exactly-once (la doc recommande ce couple).
- A : un trigger continuous relance un run dès que le précédent finit, même sans fichier, et n'accepte pas d'override de paramètres.
- C : le table update trigger surveille des **tables** (Delta, Iceberg, MV, ST, vues…), pas des fichiers d'un volume.
- D : on garde des runs inutiles toutes les 5 minutes, et le listing manuel ne garantit pas l'exactly-once.
</details>

**Q14.** *(Obj. : production-ready pipelines with Lakeflow Pipelines)*
A Lakeflow pipeline refreshes gold materialized views. The business needs data refreshed once per hour, at minimal cost. The pipeline is currently set to continuous mode with `pipelines.trigger.interval = 1 hour`, and its cluster runs 24/7. What should the engineer change?
- A. Lower `pipelines.trigger.interval` to 5 seconds so updates finish faster.
- B. Keep continuous mode but enable development mode to reuse the cluster.
- C. Switch the pipeline to triggered mode and run it from a job with an hourly schedule.
- D. Switch every materialized view to a streaming table.
<details><summary>Réponse</summary>

**C.** En mode **triggered** (le défaut), le pipeline traite les données disponibles puis s'arrête : le compute n'est payé que pendant l'update. Un job planifié toutes les heures le lance (et apporte retries et restart automatiques). Le mode continuous garde un cluster toujours allumé.
- A : réduire l'intervalle augmente la fréquence de calcul, donc le coût.
- B : le development mode (cluster réutilisé, retries désactivés) sert au débogage des runs manuels, pas à la production ; un pipeline continuous reste de toute façon en production mode (retry et restart), et rien ne coupe le compute continu.
- D : une MV gold reflète les corrections amont ; la remplacer par une ST change la sémantique sans résoudre le coût du compute continu.
</details>

## Auto-test
1. A gold aggregate must reflect late updates to past days. Streaming table or materialized view?
<details><summary>Réponse</summary>Materialized view : elle maintient le résultat complet et reflète les changements tardifs au refresh (incrémentalement en serverless, recalcul complet sur classic). La streaming table ne traite que les nouvelles lignes ajoutées.</details>

2. Which AUTO CDC clause handles out-of-order change events?
<details><summary>Réponse</summary><code>SEQUENCE BY</code> (Python : <code>sequence_by</code>). La colonne doit être triable et jamais NULL. Plusieurs colonnes : un <code>struct()</code>.</details>

3. A serverless job writes to an external non-idempotent API. What setting should you change?
<details><summary>Réponse</summary>Décocher <i>Enable serverless auto-optimization (may include additional retries)</i> dans la Retry Policy de la tâche (API : <code>disable_auto_optimization</code>).</details>

4. You need to upsert each micro-batch of a stream into a Delta table. Which API?
<details><summary>Réponse</summary><code>foreachBatch</code> avec un <code>MERGE INTO</code> dans la fonction. <code>foreachBatch</code> est at-least-once : le MERGE doit être idempotent (écrasement par clé, lot dédupliqué). Pour un append dans <code>foreachBatch</code>, utiliser <code>txnAppId</code> + <code>txnVersion</code> = <code>batch_id</code>.</details>

5. A Job must run the same notebook for 30 tables, 5 at a time. How?
<details><summary>Réponse</summary>Une tâche For each avec un tableau JSON des tables en entrée (paramètre de job ou task value), <code>concurrency</code> = 5, et <code>{{input}}</code> passé en paramètre au notebook. Pas de For each imbriqué.</details>

## Sources
- https://docs.databricks.com/aws/en/ldp/developer/python-ref — module `pyspark.pipelines`, liste des décorateurs/fonctions
- https://docs.databricks.com/aws/en/ldp/developer/ldp-python-ref-table — paramètres de `@dp.table`
- https://docs.databricks.com/aws/en/ldp/developer/ldp-python-ref-apply-changes — signature `create_auto_cdc_flow`
- https://docs.databricks.com/aws/en/ldp/developer/ldp-sql-ref-apply-changes-into — syntaxe SQL AUTO CDC
- https://docs.databricks.com/aws/en/ldp/cdc — limites AUTO CDC, SCD 2, FROM SNAPSHOT, éditions
- https://docs.databricks.com/aws/en/ldp/streaming-tables — streaming tables, jointures, full refresh
- https://docs.databricks.com/aws/en/ldp/materialized-views — MV, refresh incrémental serverless
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-materialized-view-refresh-policy — `REFRESH POLICY` (INCREMENTAL : repli sur full refresh ; STRICT : échec)
- https://docs.databricks.com/api/workspace/clusters/create — valeurs actuelles de `data_security_mode` et alias legacy
- https://docs.databricks.com/aws/en/ldp/concepts — vues vs MV vs ST
- https://docs.databricks.com/aws/en/ldp/updates — modes de run, retries, full refresh
- https://docs.databricks.com/aws/en/ldp/for-each-batch — `foreach_batch_sink` (Public Preview)
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema — modes d'évolution de schéma Auto Loader
- https://docs.databricks.com/aws/en/dev-tools/bundles/templates — templates `bundle init`
- https://docs.databricks.com/aws/en/dev-tools/bundles/python-wheel — artefact wheel, `python_wheel_task`
- https://docs.databricks.com/aws/en/dev-tools/bundles/resource-examples — job serverless `environments`, pipeline `environment`
- https://docs.databricks.com/aws/en/dev-tools/bundles/library-dependencies — dépendances dans les bundles
- https://docs.databricks.com/aws/en/compute/serverless/dependencies — environnements serverless, conflits, high memory
- https://docs.databricks.com/aws/en/compute/serverless/limitations — limites serverless (triggers, UDF, caches)
- https://docs.databricks.com/aws/en/compute/serverless/performance-modes — performance mode
- https://docs.databricks.com/aws/en/jobs/run-serverless-jobs — auto-optimisation, high memory, performance mode
- https://docs.databricks.com/aws/en/jobs/for-each — tâche For each
- https://docs.databricks.com/aws/en/jobs/if-else — tâche If/else
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/jobs-commands — commandes `databricks jobs`
- https://docs.databricks.com/aws/en/udf/ — comparatif des UDF
- https://docs.databricks.com/aws/en/udf/unity-catalog — UC Python UDF, `ENVIRONMENT`, privilèges
- https://docs.databricks.com/aws/en/udf/python-batch-udf — batch UC Python UDF
- https://raw.githubusercontent.com/apache/spark/master/python/pyspark/testing/utils.py — signatures `assertDataFrameEqual` / `assertSchemaEqual`
- https://docs.databricks.com/aws/en/structured-streaming/output-mode — modes de sortie, sink Delta
- https://docs.databricks.com/aws/en/structured-streaming/foreach — `foreachBatch`, `txnAppId` / `txnVersion`
- https://docs.databricks.com/aws/en/structured-streaming/watermarks — watermarks, jointures, `dropDuplicatesWithinWatermark`
- https://docs.databricks.com/aws/en/structured-streaming/checkpoints — contenu du checkpoint, changements autorisés
- https://docs.databricks.com/aws/en/stateful-applications/ — `transformWithState`
- https://docs.databricks.com/aws/en/jobs/triggers — types de triggers, 5 par job, 12 000 par workspace, continuous
- https://docs.databricks.com/aws/en/jobs/file-arrival-triggers — file arrival : file events, limites 50 jobs / 10 000 fichiers, options
- https://docs.databricks.com/aws/en/jobs/trigger-table-update — table update : 25 tables, Any/All, paramètres dynamiques
- https://docs.databricks.com/aws/en/jobs/configure-job — max concurrent runs, queue 48 h, timeout, tags
- https://docs.databricks.com/aws/en/ldp/pipeline-mode — triggered vs continuous, real-time mode
- https://docs.databricks.com/aws/en/ldp/properties — `pipelines.trigger.interval`, `pipelines.reset.allowed`
- https://docs.databricks.com/aws/en/admin/usage/budget-policies — serverless usage policies
