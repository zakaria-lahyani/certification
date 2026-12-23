# Structured Streaming avec état : watermarks, output modes, foreachBatch, checkpoints — Databricks DE Professional
> Fiche détaillée du sujet « Streaming etat » de la mind map de [01 — Code Python & SQL](../01-code-python-sql.md). Section(s) du guide officiel : **Section 1 — Developing Code for Data Processing using Python and SQL**, objectif « Apply Structured Streaming stateful-processing semantics, including watermarks, output modes, foreachBatch, and checkpoints for fault-tolerant exactly-once state recovery ».

## L'essentiel en 5 lignes
- Principe : le watermark décide ce qu'on peut **oublier**, le checkpoint retient où on en **est** ; ensemble, état borné et reprise sans doublon.
- Watermark : données dans le seuil toujours traitées, au-delà non garanties ; requis pour l'append d'agrégat, les jointures outer, `dropDuplicatesWithinWatermark`.
- Output modes : append émet une fenêtre finalisée, update les lignes modifiées (**refusé par le sink Delta**), complete tout (état jamais purgé).
- `foreachBatch` est **at-least-once** : écriture idempotente par `txnAppId` + `txnVersion`, ou `MERGE` qui écrase par clé.
- Un checkpoint **par requête**, jamais partagé. Serverless : `availableNow` (ou `once`, déprécié), jamais `processingTime` ni continuous.

## Le watermark borne l'état
### Mécanique
- Le moteur suit le **max de l'event time observé** ; le watermark ≈ max(event time) − délai. Une fenêtre / clé dont la fin est plus ancienne que le watermark est **finalisée** puis son état **purgé**.
- Garanties doc : « Queries always process records that arrive within the threshold » ; au-delà, traitement possible mais **non garanti**.
- Sans watermark, l'état d'un agrégat sur event time **croît indéfiniment** (risque OOM, latence croissante).

```python
from pyspark.sql import functions as F

counts = (events
  .withWatermark("event_ts", "10 minutes")
  .groupBy(F.window("event_ts", "5 minutes"), "store")
  .agg(F.count("*").alias("n"), F.sum("amount").alias("total")))
```

### Choisir le délai

| Délai | Effet |
|---|---|
| Court (1 min) | État petit, latence faible en append, **plus de données tardives perdues** |
| Long (2 h) | Plus de retardataires pris en compte, **état plus gros**, émission append plus tardive |
- Règle : délai ≥ retard réaliste maximal des données (mesuré), arbitré contre le coût de l'état.

### Jointures stream-stream

| Type | Watermark | Mode |
|---|---|---|
| Inner | **Recommandé** sur chaque flux (sinon état non borné) + condition temporelle | Append uniquement (micro-batch) |
| Left / right / full outer | **Obligatoire** + condition de temps sur la jointure | Append ; les lignes sans correspondance sortent quand le watermark dépasse la borne |

```python
imp = impressions.withWatermark("imp_ts", "2 hours")
clk = clicks.withWatermark("click_ts", "3 hours")
joined = imp.join(clk, F.expr("""
    clk_ad_id = imp_ad_id AND
    click_ts BETWEEN imp_ts AND imp_ts + interval 1 hour"""), "leftOuter")
```

### Plusieurs watermarks
- Global = **minimum** des watermarks des flux (défaut, sûr).
- `spark.sql.streaming.multipleWatermarkPolicy = max` : suit le flux le plus rapide → latence moindre mais **les données du flux le plus lent sont perdues**.

### Déduplication

| API | État | Watermark |
|---|---|---|
| `dropDuplicates(cols)` en streaming | Garde toutes les clés vues (borné seulement si la colonne d'event time fait partie des clés + watermark) | Optionnel |
| `dropDuplicatesWithinWatermark(cols)` | Borné par le watermark ; doublons dont les timestamps diffèrent tolérés | **Obligatoire** ; délai > écart max entre doublons |
- Ne pas changer l'access mode du compute entre redémarrages d'une requête avec déduplication (seules certaines transitions sont permises : dedicated ↔ no isolation, standard ↔ serverless).

## Les modes de sortie (output modes)

| Mode | Émet | Agrégat avec watermark | Sink Delta | Remarques |
|---|---|---|---|---|
| **Append** (défaut) | Lignes **finales**, jamais réémises | Fenêtre émise **après** que le watermark a dépassé sa fin → latence ≥ délai | **Oui** | Seul mode des jointures stream-stream |
| **Update** | Lignes **modifiées** pendant le trigger | Résultats partiels à chaque trigger, état purgé après le seuil | **Non** | Coûteux si le sink facture par écriture ; obligatoire en real-time mode |
| **Complete** | **Tout** le résultat à chaque trigger | État **jamais purgé** | Oui | Agrégats uniquement ; la doc recommande plutôt une **materialized view** |
- Opérateurs **non affectés** par le mode : déduplication, `mapGroupsWithState`, `flatMapGroupsWithState` ; `transformWithState` **affecté**. Sans état : les trois modes se comportent pareil.
- Kafka supporte tous les modes ; Delta : append et complete.

```python
(counts.writeStream
   .outputMode("append")
   .option("checkpointLocation", "/Volumes/main/chk/vol/store_counts")
   .trigger(availableNow=True)
   .toTable("main.gold.store_counts"))
```

## foreachBatch idempotent : upsert et append rejouables
### Sémantique
- Signature : `func(batch_df: DataFrame, batch_id: int)` ; le lot est un **DataFrame batch** (toutes les API batch disponibles : `MERGE`, écritures JDBC, plusieurs tables).
- Garantie : **at-least-once** — un lot peut être **rejoué** avec le même `batch_id` après une panne entre l'écriture et le commit du checkpoint.
- Lots **vides** possibles (pruning, `OPTIMIZE` sans fichier) : tester `batch_df.isEmpty()`.
- Non compatible avec le **continuous processing** (utiliser `foreach`).
- Standard access mode (DBR 14.0+) : `print` dans les logs driver, pas de `dbutils.widgets` dans la fonction, objets référencés sérialisables.
- Avec un opérateur à état en amont (`dropDuplicatesWithinWatermark`), chaque lot doit être **entièrement consommé** (sinon redémarrer la requête).

### Upsert idempotent : `MERGE`
```python
def upsert_counts(batch_df, batch_id):
    if batch_df.isEmpty():
        return
    (batch_df
       .dropDuplicates(["window", "store"])            # une ligne par clé dans le lot
       .createOrReplaceTempView("updates"))
    batch_df.sparkSession.sql("""
      MERGE INTO main.gold.store_counts t
      USING updates s
      ON t.window = s.window AND t.store = s.store
      WHEN MATCHED THEN UPDATE SET *
      WHEN NOT MATCHED THEN INSERT *""")

(counts.writeStream
   .outputMode("update")                                # résultats partiels à chaque lot
   .foreachBatch(upsert_counts)
   .option("checkpointLocation", "/Volumes/main/chk/vol/store_counts_merge")
   .trigger(availableNow=True)
   .start())
```
- MERGE qui **écrase** par clé (`SET *`) = idempotent (rejouer donne le même état). MERGE qui **incrémente** (`t.n = t.n + s.n`) = **non idempotent** → doublon de comptage en cas de rejeu.

### Append idempotent : `txnAppId` / `txnVersion`
```python
APP_ID = "orders_log_v2"          # changer si on repart d'un nouveau checkpoint (batch_id repart à 0)

def append_idem(batch_df, batch_id):
    (batch_df.write.format("delta")
        .option("txnAppId", APP_ID)
        .option("txnVersion", batch_id)
        .mode("append").saveAsTable("main.silver.orders_log"))
```
- Delta ignore une écriture dont le couple (`txnAppId`, `txnVersion`) a déjà été commité.

### Plusieurs sinks
- Plusieurs écritures dans un même `foreachBatch` sont **sérialisées** (latence du lot = somme) ; la doc recommande **plusieurs requêtes streaming** (writers) pour le débit.
- Si on garde un seul `foreachBatch` (cohérence entre tables), `batch_df.persist()` évite de relire la source deux fois (puis `unpersist()`) — en serverless, `persist()` n'est disponible qu'en preview environment version ≥ 5.
- Erreurs : laisser la requête **échouer vite** et confier les retries à l'orchestrateur (Lakeflow Jobs) ; router les enregistrements invalides vers une **table DLQ** (dead-letter queue).

## Un checkpoint par requête
### Contenu

| Élément | Rôle |
|---|---|
| Offsets | Positions de source traitées par micro-batch (et configuration) |
| Commits | Micro-batches commités dans le sink → **exactly-once** |
| État | Métadonnées des opérateurs, schéma d'état, contenu du state store |
| Métadonnées | Identifiant unique de la requête |
- Emplacement : **volume UC** (`/Volumes/<cat>/<sch>/<vol>/...`) ou stockage cloud. Toujours le préciser : sans lui, un emplacement temporaire sans garantie est généré.
- **Chaque requête a son propre checkpoint** ; deux requêtes ne partagent **jamais** un emplacement.
- Supprimer le checkpoint ou en changer = la requête **repart de zéro** (retraitement complet ou perte selon la source).

### Changements entre deux redémarrages

| Changement | Autorisé ? |
|---|---|
| Ajouter / retirer un filtre | Oui |
| Projection avec schéma de sortie inchangé | Oui |
| Ajouter / modifier `maxOffsetsPerTrigger` / `maxFilesPerTrigger` | Oui |
| Passer de `availableNow` à un intervalle (ou l'inverse) | Oui |
| Sink fichiers → Kafka | Oui |
| Kafka → fichiers, changer le dossier d'un sink fichiers | Non |
| Changer le topic de sortie Kafka | Oui |
| Changer les topics source souscrits | Non (résultats imprévisibles) |
| Ajouter / retirer / changer le nombre de sources | Non par défaut (oui avec **source evolution**, DBR 18.2+, nouveau checkpoint, irréversible) |
| Changer clés de groupement, agrégats, ajouter / retirer un opérateur à état, changer le schéma d'état | **Non** → nouveau checkpoint (souvent nouvelle table cible) |
- Logique interne d'une fonction d'état arbitraire : modifiable, mais schéma d'état inchangé.

### Exactly-once de bout en bout

| Maillon | Garantie |
|---|---|
| Source rejouable (Delta, Kafka, fichiers Auto Loader) | Offsets dans le checkpoint |
| Moteur | État + commits dans le checkpoint |
| Sink Delta natif (`toTable`) | Idempotent via le log de commits → exactly-once |
| `foreachBatch` | At-least-once → idempotence à construire |
| Sink externe (API) | Clé d'idempotence côté cible |

## Les triggers de requête

| Trigger | Comportement | Serverless |
|---|---|---|
| Défaut (aucun) | Micro-batch dès que le précédent finit | Non (requête infinie) |
| `processingTime="1 minute"` | Micro-batch à intervalle fixe | **Non** |
| `availableNow=True` | Traite tout ce qui est disponible en plusieurs lots puis **s'arrête** | **Oui (recommandé)** |
| `once=True` | Un seul lot puis arrêt | Oui mais **déprécié** |
| `continuous="1 second"` | Continuous processing expérimental | **Non** |
| Real-time mode | Latence sub-seconde, output mode **update** obligatoire, compute dédié | **Non** pour une requête directe en notebook ou job serverless ; oui dans un pipeline serverless |
- Serverless refuse `processingTime` et continuous avec l'erreur `INFINITE_STREAMING_TRIGGER_NOT_SUPPORTED`.
- Pattern coût : requête `availableNow` planifiée (job, file arrival trigger) au lieu d'un stream permanent.

## Tableaux de comparaison / de décision

| Exigence | Configuration |
|---|---|
| Borner l'état d'un agrégat fenêtré | Watermark |
| Reprendre sans double comptage après panne | Checkpoint (+ sink idempotent) |
| Compteurs partiels visibles à chaque run dans une table Delta | Update + `foreachBatch` + `MERGE` par clé |
| N'émettre que des fenêtres définitives | Append + watermark |
| Recalculer tout le résultat à chaque lot | Complete (ou mieux : materialized view) |
| Dédupliquer un flux avec doublons espacés de ≤ 5 min | `dropDuplicatesWithinWatermark` + watermark > 5 min |
| Jointure left outer de deux flux | Watermarks sur les deux + condition temporelle |
| Append rejouable vers Delta dans `foreachBatch` | `txnAppId` + `txnVersion` |
| Écrire vers 3 tables avec débit maximal | 3 requêtes streaming |
| Stream en serverless | `availableNow` |

## Pièges d'examen
- Complete « pour être correct » : état jamais purgé (même avec un watermark), ne passe pas à l'échelle. Bonne réponse : watermark + `append` (ou `foreachBatch` + `MERGE`), ou une materialized view en déclaratif.
- `outputMode("update")` + `toTable` Delta : échec ; upsert = `foreachBatch` + `MERGE`.
- Retirer le watermark pour « faire passer » l'update : le problème est le sink.
- `foreachBatch` exactly-once par défaut : non, at-least-once.
- MERGE qui incrémente un compteur dans `foreachBatch` : non idempotent.
- Partager un checkpoint entre deux requêtes ou le supprimer pour accélérer : casse la reprise / repart de zéro.
- Garder le checkpoint après avoir changé les clés d'agrégation : interdit.
- Oublier de changer `txnAppId` avec un nouveau checkpoint : les `batch_id` repartent à 0 et les lots seraient ignorés.
- `multipleWatermarkPolicy=max` pour « ne rien perdre » : c'est l'inverse.
- `processingTime` en serverless : refusé.

## Questions flash
1. Quelle garantie offre un watermark de 10 minutes sur les données tardives ?
<details><summary>Réponse</summary>

Les données arrivées dans le seuil sont toujours traitées ; au-delà, leur traitement n'est pas garanti.
</details>

2. Quels output modes supporte le sink Delta ?
<details><summary>Réponse</summary>

Append et complete ; pas update.
</details>

3. En append avec agrégat fenêtré, quand une fenêtre est-elle écrite ?
<details><summary>Réponse</summary>

Une seule fois, quand le watermark dépasse la fin de la fenêtre (latence au moins égale au délai du watermark).
</details>

4. Watermark obligatoire ou recommandé pour une jointure stream-stream inner ? outer ?
<details><summary>Réponse</summary>

Recommandé pour inner, obligatoire pour outer.
</details>

5. Quelle est la garantie de `foreachBatch` et comment la renforcer pour un append Delta ?
<details><summary>Réponse</summary>

At-least-once ; utiliser `txnAppId` (stable) et `txnVersion = batch_id` pour que Delta ignore un lot rejoué.
</details>

6. Que contient un checkpoint ?
<details><summary>Réponse</summary>

Les offsets de source, les commits des micro-batches, l'état des opérateurs et les métadonnées (id de requête).
</details>

7. On change les clés de `groupBy` d'une requête en production. Que faire du checkpoint ?
<details><summary>Réponse</summary>

Repartir d'un nouveau checkpoint (et souvent d'une nouvelle table cible) : les changements d'opérateurs à état sont interdits.
</details>

8. Quelle politique de watermark global par défaut avec plusieurs flux ?
<details><summary>Réponse</summary>

Le minimum. `max` réduit la latence mais perd les données du flux le plus lent.
</details>

9. Pourquoi préférer plusieurs requêtes streaming à un `foreachBatch` qui écrit trois tables ?
<details><summary>Réponse</summary>

Les écritures dans un `foreachBatch` sont sérialisées ; plusieurs writers parallélisent et augmentent le débit.
</details>

10. Quel trigger utiliser en serverless ?
<details><summary>Réponse</summary>

`availableNow=True` (`once` est supporté mais déprécié) ; `processingTime` et continuous sont refusés.
</details>

## Sources
- https://docs.databricks.com/aws/en/structured-streaming/watermarks — définition, garanties, jointures, multiple watermarks, `dropDuplicatesWithinWatermark`
- https://docs.databricks.com/aws/en/structured-streaming/output-mode — modes, sink Delta, complete vs MV, real-time mode en update
- https://docs.databricks.com/aws/en/structured-streaming/foreach — at-least-once, `txnAppId` / `txnVersion`, lots vides, plusieurs sinks, DLQ
- https://docs.databricks.com/aws/en/structured-streaming/checkpoints — contenu, un par requête, changements autorisés, source evolution
- https://docs.databricks.com/aws/en/structured-streaming/delta-lake — `MERGE` en streaming via `foreachBatch`
- https://docs.databricks.com/aws/en/compute/serverless/limitations — triggers supportés en serverless
- https://docs.databricks.com/aws/en/stateful-applications/ — `transformWithState` et output modes
- https://docs.databricks.com/aws/en/structured-streaming/real-time/reference — real-time mode : update seulement, compute supporté (pas de requête directe en serverless)
