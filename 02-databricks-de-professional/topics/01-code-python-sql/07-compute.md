# Choix du compute et de sa configuration — Databricks DE Professional
> Fiche détaillée du sujet « Compute » de la mind map de [01 — Code Python & SQL](../01-code-python-sql.md). Section(s) du guide officiel : **Section 1 — Developing Code for Data Processing using Python and SQL**, objectif « Choose appropriate compute and configuration for environments and dependencies — including serverless compute (serverless environments, dependency management, performance mode), high-memory notebook tasks, and auto-optimization settings (e.g., disallowing retries) ».

## L'essentiel en 5 lignes
- Principe : serverless par défaut, on n'y règle que coût, mémoire et retries. Classic seulement quand une fonctionnalité manque en serverless.
- Performance mode : *performance optimized* par défaut ; **Standard** démarre en 4 à 6 min mais consomme **moins de DBU**. Réglage de job.
- High memory (Public Preview) : mémoire **REPL** du notebook 16 → 32 Go, pas la mémoire Spark ; tâches notebook seulement.
- Auto-optimisation serverless, activée par défaut, peut **relancer une tâche en échec** : la désactiver pour une tâche non idempotente.
- Fixer `environment_version` pour des runs reproductibles. Usage policy = tags d'**attribution** des coûts, pas un plafond.

## Panorama : quel compute pour quel travail

| Charge | Recommandation doc | Remarques |
|---|---|---|
| Notebook interactif | Serverless (« generally recommended ») | Classic si RDD API, R |
| Job automatisé (Python, notebook, wheel, dbt, JAR) | **Serverless** (« recommended for most automated workloads ») | Sélectionné par défaut pour ces types |
| Tâche SQL | SQL warehouse (serverless de préférence) | Serverless SQL warehouse : démarrage ~2-6 s |
| Job avec réglages de cluster spécifiques | Classic **jobs compute** | Confs Spark, init scripts, GPU spécifique, Spark UI |
| Pipeline | Serverless | Classic pour fonctionnalités non supportées ou Hive metastore legacy |
| Automatisation sur all-purpose | « Generally avoid » | Plus cher, non optimisé |

### Ce qui impose encore le classic compute
- RDD API, R, Scala dans les notebooks.
- Init scripts, bibliothèques compute-scoped, JAR / Maven dans les notebooks.
- Configurations Spark avancées (la plupart non supportées en serverless).
- Spark UI et logs Spark (serverless : **query profile** seulement).
- Triggers streaming `processingTime` / continuous dans une requête.
- Accès DBFS mounts / instance profiles, Hive SerDe, global temp views.
- Détail des coûts et du choix plateforme : voir [05 — Plateforme](../05-cost-performance/01-plateforme.md).

### Quand on reste en classic : configurer un job cluster

| Choix | Recommandation |
|---|---|
| Job compute vs all-purpose | **Job compute** : créé pour le run, arrêté à la fin, tarif jobs ; all-purpose à éviter pour l'automatisation |
| Access mode | **Standard** (ex-shared, multi-utilisateur, isolation, UC) par défaut ; **Dedicated** (ex-single user) pour les fonctionnalités non supportées en standard (RDD, certaines API JVM, GPU ML) |
| Version DBR | LTS récente, figée dans `spark_version` |
| Partage entre tâches | `job_clusters` + `job_cluster_key` : un cluster réutilisé par plusieurs tâches du même run |
| Coûts | Autoscaling, Photon si gros SQL / DataFrame, instance pools pour réduire le démarrage, cluster policies pour encadrer |
| Bibliothèques | `libraries` de tâche (PyPI, whl, Maven, JAR, requirements) ; init scripts depuis volumes / workspace files |

```yaml
resources:
  jobs:
    legacy_streaming:
      name: legacy_streaming
      job_clusters:
        - job_cluster_key: main
          new_cluster:
            spark_version: 16.4.x-scala2.12
            node_type_id: i3.xlarge
            autoscale: { min_workers: 2, max_workers: 8 }
            data_security_mode: DATA_SECURITY_MODE_STANDARD   # standard access mode
            spark_conf:
              spark.sql.streaming.stateStore.providerClass: com.databricks.sql.streaming.state.RocksDBStateStoreProvider
      tasks:
        - task_key: stream
          job_cluster_key: main
          notebook_task: { notebook_path: ../src/stream_processing_time.py }
          libraries:
            - maven: { coordinates: "com.example:connector_2.13:1.0.0" }
```
- Valeurs actuelles de `data_security_mode` : `DATA_SECURITY_MODE_STANDARD` (standard), `DATA_SECURITY_MODE_DEDICATED` (dedicated, avec `single_user_name`), `DATA_SECURITY_MODE_AUTO` (Databricks choisit selon la configuration). `USER_ISOLATION` et `SINGLE_USER` restent acceptés comme **alias legacy** de standard et dedicated.
- La classe `com.databricks.sql.streaming.state.RocksDBStateStoreProvider` active RocksDB avant DBR 17.3 LTS ; à partir de 17.3 LTS, RocksDB est le state store par défaut.

### Limites serverless à connaître (chiffres)

| Limite | Valeur |
|---|---|
| Mémoire d'une PySpark UDF | **1 GiB** par sandbox, non configurable |
| Durée max d'un run | **7 jours** (terminé, pas de retry) |
| Timeout de requête des jobs | Aucun par défaut (`spark.databricks.execution.timeout` pour en fixer un) |
| Ligne `createDataFrame` depuis données locales | **128 Mo** max |
| Cache de modèles ML | 1 Go par session, 100 Mo par modèle |
| `df.cache()` / `persist()` | Seulement environment version ≥ 5 avec la preview activée ; `CACHE TABLE` non supporté |
| Fuseau / ANSI | Session en `Etc/UTC`, ANSI activé par défaut |

## Performance mode : optimisé ou Standard

- Bundles : `performance_target: STANDARD` sur la ressource job (CLI ≥ 0.241.0) ; API : champ `performance_target`.

| | Performance optimized | Standard |
|---|---|---|
| Défaut | **Oui** (UI, API, bundles, Terraform, SDK) | Non (sauf jobs UI créés avant sept. 2025, et refresh planifiés de MV / ST) |
| Démarrage | Typiquement < 1 min | Typiquement **4 à 6 min** |
| Coût | Plus de DBU | **Moins de DBU**, même SKU et même prix par DBU |
| Usage | Interactif, sensible au temps, dev | Batch planifié non urgent |

### Portée et restrictions
- Concerne : tâches serverless notebook, Python script, Python wheel, JAR, dbt ; pipelines serverless lancés par une tâche pipeline ; refresh de MV / ST lancés par une tâche SQL.
- Ne concerne pas : notebooks interactifs, classic compute, SQL warehouses.
- **Niveau job**, pas tâche ; modifiable seulement si le job a au moins une tâche serverless ; **CAN MANAGE** requis ; s'applique aux runs démarrés après l'enregistrement.
- Pipeline en mode continu intégré : **toujours performance optimized** → pour Standard, lancer le pipeline par un **job continuous**.
- Update de pipeline lancé manuellement : performance optimized.
- `runs/submit` : performance optimized sauf `performance_target` explicite.
- Ponctuellement : *Run now with different settings*, repair, ou `databricks jobs run-now <id> --performance-target STANDARD`.

```yaml
resources:
  jobs:
    nightly_batch:
      name: nightly_batch
      performance_target: STANDARD        # CLI >= 0.241.0
      tasks:
        - task_key: transform
          notebook_task: { notebook_path: ../src/transform.py }
```
```bash
# API : update partiel (un reset sans le champ repasse en performance optimized)
databricks jobs update --json '{"job_id": 123, "new_settings": {"performance_target": "STANDARD"}}'
```
- Sans rapport avec le **standard access mode** du classic compute (ex-shared).

## High memory pour les tâches notebook

| Point | Règle |
|---|---|
| Statut | **Public Preview** |
| Réglage | Panneau Environment du notebook → *Memory* : Standard (16 Go) / **High (32 Go)** |
| Ce qui augmente | Mémoire **REPL** (process Python du driver), **pas** la mémoire de la session Spark |
| Coût | Taux d'émission de DBU plus élevé |
| Portée | **Tâches notebook** qui utilisent la préférence mémoire du notebook ; changement appliqué au **run suivant** |
| Symptôme visé | OOM côté Python driver : `toPandas()`, pandas volumineux, `collect()` |
- Pour un OOM côté exécuteurs ou un shuffle : High memory n'aide pas → réduire le volume, éviter `collect`, revoir les UDF (sandbox 1 GiB), ou classic compute dimensionné.

## Auto-optimisation serverless et retries
- Activée par défaut : sélectionne les ressources (types d'instances, mémoire, moteur) **et relance automatiquement les tâches en échec**. Databricks recommande de la laisser pour que les charges critiques « run successfully at least once ».
- **Tâche non idempotente** (appel d'API de facturation, envoi d'e-mails, `INSERT` non dédupliqué) : désactiver **par tâche** dans la Retry policy (*Enable serverless auto-optimization (may include additional retries)* décoché) → API `disable_auto_optimization: true`.
- `max_retries: 0` **ne suffit pas** à empêcher les retries de l'auto-optimisation : il faut décocher l'option.
- `runs/submit` : pas de retry et pas d'auto-optimisation possible.

```yaml
tasks:
  - task_key: charge_customers
    notebook_task: { notebook_path: ../src/billing_api.py }
    max_retries: 0
    disable_auto_optimization: true      # tâche non idempotente : au plus une fois
```

### Rendre idempotent plutôt que désactiver

| Écriture | Technique d'idempotence |
|---|---|
| Delta append batch | `MERGE` sur clé métier, ou `replaceWhere` sur la partition du run |
| Streaming `foreachBatch` | `txnAppId` + `txnVersion = batch_id` |
| API externe | Clé d'idempotence côté API, table de suivi des appels |
- Si l'idempotence est impossible : désactiver l'auto-optimisation **et** garder `max_retries: 0`.

## Environnements et policies serverless
### Environment version
- Non fixée : dernière version à la **création** du job, conservée ensuite ; `runs/submit` : dernière à chaque run.
- Recommandation : **fixer** `environments[].spec.environment_version` (jobs, bundles, SDK) pour des runs reproductibles.
- Une version débloque des fonctionnalités : `transformWithState` ≥ 4, `df.cache()` (preview) ≥ 5, `SECRETS` des UC UDF ≥ 6, task values agrégées For each `get` ≥ 5.
- Dépendances, cache, base environments : voir [02 — Dépendances](02-dependances.md).

### Serverless usage policy (ex-budget policy, Public Preview)

| Point | Règle |
|---|---|
| Nature | Jeu de **tags** créé par un workspace admin |
| Effet | **Attribution** des coûts (`custom_tags` de `system.billing.usage`), pas de plafond |
| Sélection | À la création d'un notebook, job ou pipeline ; une seule policy assignée → appliquée d'office ; sinon la première par ordre alphabétique |
| Assets existants | Non mis à jour automatiquement |
| Job → pipeline | Un pipeline lancé par un job **n'hérite pas** de la policy du job : la régler sur le pipeline |
| Bundles | `usage_policy_id` sur les ressources job et pipeline ; l'ancien champ `budget_policy_id` existe encore sur les deux |
- Analyse des coûts avec les tables système : voir [05 — Coûts](../05-cost-performance/07-couts.md).

### Réglages job vs tâche

| Niveau job | Niveau tâche |
|---|---|
| Performance mode, usage policy, compute rate-limited | Auto-optimisation et retry policy, type de compute, environnement (`environment_key`) |
- Les confs Spark en serverless se règlent **dans la session** (notebook), pas sur le compute.

## Tableaux de comparaison / de décision

| Énoncé | Réponse |
|---|---|
| Batch nocturne, fenêtre de 3 h, budget serré | Serverless + `performance_target: STANDARD` |
| Pipeline continu au coût minimal | Job continuous (Standard possible) qui lance un pipeline en triggered |
| `toPandas()` OOM dans une tâche notebook serverless | High memory (32 Go REPL) |
| OOM dans un shuffle Spark | Pas High memory : revoir le plan / classic dimensionné |
| Tâche qui appelle une API non idempotente | Désactiver l'auto-optimisation + `max_retries: 0` |
| Besoin d'un init script / JAR Maven / Spark UI | Classic jobs compute |
| Attribuer le coût serverless par équipe | Serverless usage policy (tags) |
| Runs reproductibles d'une année à l'autre | Fixer `environment_version` |
| Démarrage < 1 min pour un job interactif | Performance optimized |

## Pièges d'examen
- Standard performance mode « moins cher par DBU » : non, même prix par DBU, **moins de DBU** consommés.
- Performance mode par tâche : c'est un réglage **de job**.
- High memory pour accélérer Spark ou éviter un OOM d'exécuteur : non, mémoire REPL.
- High memory sur une tâche Python script ou wheel : réservé aux tâches notebook.
- `max_retries: 0` pour empêcher tout retry en serverless : l'auto-optimisation peut encore relancer.
- Usage policy pour **plafonner** une dépense : elle sert à attribuer, pas à bloquer.
- Pipeline lancé par un job qui hériterait de la policy du job : non.
- Confondre *standard performance mode* (serverless) et *standard access mode* (classic).
- Pipeline en mode continu intégré + Standard : impossible, passer par un job continuous.

## Questions flash
1. Quel est le temps de démarrage typique en performance mode Standard ?
<details><summary>Réponse</summary>

4 à 6 minutes selon la disponibilité du compute ; performance optimized : typiquement moins d'une minute.
</details>

2. Le mode Standard est-il moins cher par DBU ?
<details><summary>Réponse</summary>

Non : même SKU et même prix par DBU ; il consomme moins de DBU pour la même charge.
</details>

3. Quelle clé de bundle règle le performance mode, et depuis quelle version du CLI ?
<details><summary>Réponse</summary>

`performance_target: STANDARD` sur la ressource job, CLI ≥ 0.241.0.
</details>

4. Que double exactement l'option High memory ?
<details><summary>Réponse</summary>

La mémoire REPL du notebook (16 Go → 32 Go), pas la mémoire de la session Spark. Tâches notebook seulement, Public Preview, DBU plus élevés.
</details>

5. Pourquoi désactiver l'auto-optimisation serverless sur une tâche ?
<details><summary>Réponse</summary>

Parce qu'elle peut relancer automatiquement une tâche en échec : une tâche non idempotente (facturation, e-mails) serait exécutée deux fois.
</details>

6. Comment utiliser le mode Standard avec un pipeline continu ?
<details><summary>Réponse</summary>

Le pipeline en mode continu intégré est toujours performance optimized. Laisser le pipeline en triggered et le lancer par un job continuous en mode Standard.
</details>

7. Quelle est la durée maximale d'un run serverless ?
<details><summary>Réponse</summary>

7 jours ; au-delà, le run est terminé et n'est pas relancé.
</details>

8. Quelle environment version utilise un job créé sans la préciser ?
<details><summary>Réponse</summary>

La dernière disponible à la création du job, conservée pour les runs suivants.
</details>

9. Une serverless usage policy peut-elle empêcher un job de dépasser 500 USD ?
<details><summary>Réponse</summary>

Non : elle applique des tags pour attribuer les coûts (`custom_tags` de `system.billing.usage`), elle ne plafonne pas.
</details>

10. Quelles charges imposent encore le classic compute ?
<details><summary>Réponse</summary>

RDD API, R, init scripts, JAR / Maven dans les notebooks, confs Spark avancées, Spark UI, triggers `processingTime` / continuous, Hive metastore legacy pour les pipelines.
</details>

## Points non confirmés
- Désactiver l'auto-optimisation rendrait le démarrage ou l'exécution un peu plus lents : retour communautaire, absent de la doc.

## Sources
- https://docs.databricks.com/api/workspace/clusters/create — valeurs de `data_security_mode` (`DATA_SECURITY_MODE_STANDARD` / `_DEDICATED` / `_AUTO`, alias legacy `USER_ISOLATION` / `SINGLE_USER`)
- https://docs.databricks.com/aws/en/structured-streaming/rocksdb-state-store — classe RocksDB, défaut dès DBR 17.3 LTS
- https://docs.databricks.com/aws/en/dev-tools/bundles/resources — `usage_policy_id` / `budget_policy_id` sur job et pipeline
- https://docs.databricks.com/aws/en/compute/choose-compute — recommandations serverless / classic / all-purpose, cas classic
- https://docs.databricks.com/aws/en/compute/serverless/performance-modes — modes, démarrage, DBU, portée, bundles CLI 0.241.0, API, continu
- https://docs.databricks.com/aws/en/jobs/run-serverless-jobs — auto-optimisation et retries, high memory, réglages job / tâche, usage policy
- https://docs.databricks.com/aws/en/compute/serverless/dependencies — Memory 16 / 32 Go, REPL, environment version
- https://docs.databricks.com/aws/en/compute/serverless/limitations — limites chiffrées serverless
- https://docs.databricks.com/aws/en/admin/usage/budget-policies — serverless usage policies
- https://docs.databricks.com/api/workspace/jobs/create — champ `disable_auto_optimization`
