# Le compute des jobs — Databricks DE Associate
> Fiche détaillée du sujet « Compute » de la mind map de [04 — Lakeflow Jobs](../04-lakeflow-jobs.md). Section(s) du guide officiel : **Section 4 — Working with Lakeflow Jobs** et **Section 1 — Databricks Intelligence Platform** (offres de compute : all-purpose, job, serverless, SQL warehouse ; coûts ; quel choix pour quel cas).

## L'essentiel en 5 lignes
- **Serverless jobs** par défaut ; un compute classique seulement quand il faut le configurer soi-même (type de VM, init scripts, Spark conf).
- Serverless : mode **performance optimized** (défaut, démarrage rapide) ou **standard** (4 à 6 min, moins de DBU) pour les batchs tolérants.
- **Job cluster** : créé pour le run, détruit à la fin, tarif DBU plus bas ; **partagé** (`job_cluster_key`) entre tâches du même run.
- **All-purpose** (`existing_cluster_id`) : développement et debug seulement ; plus cher, partagé avec des humains, coût mal attribuable.
- Dépendances : un **environnement** (`environment_key`) sur serverless ; des **librairies par tâche** sur cluster, jamais dans la définition du cluster partagé.

## Les options de compute d'une tâche

| Option | Champ de la tâche | Cycle de vie | Pour quoi |
|---|---|---|---|
| **Serverless jobs** | `environment_key` (ou rien pour un notebook) | Géré par Databricks | Notebook, Python script, wheel, JAR, dbt CLI |
| **Jobs compute** dédié | `new_cluster` | Créé au début de la tâche, détruit à la fin | Contrôle fin d'une tâche lourde |
| **Job cluster partagé** | `job_cluster_key` → `job_clusters[]` | Démarre avec la 1re tâche qui l'utilise, s'arrête après la dernière | Plusieurs tâches du même run |
| **All-purpose** | `existing_cluster_id` | Vit indépendamment du job | Dev, debug |
| **SQL warehouse** | `warehouse_id` | Indépendant du job | SQL, Dashboard, dbt (SQL), alertes, notebook 100 % SQL |
| **Compute du pipeline** | (rien : défini dans le pipeline) | Celui du pipeline | Tâche Pipeline |

Compute **recommandé / supporté** par type (doc *Configure compute for jobs*) :

| Tâche | Recommandé | Supporté |
|---|---|---|
| Notebook, Python script, Python wheel, JAR | Serverless jobs | Serverless, jobs compute classique, all-purpose |
| dbt (commandes CLI) | Serverless jobs | Serverless, jobs compute, all-purpose |
| SQL, dbt (SQL généré) | Warehouse serverless | Warehouse serverless ou pro |
| Pipeline | Pipeline serverless | Pipeline serverless ou classique |
| Spark Submit | Jobs compute classique | **Jobs compute classique uniquement** |

- Si le workspace n'a pas le serverless jobs, il faut choisir un compute pour chaque tâche.
- Le panneau **Job details → Compute** liste tous les computes du job ; survoler une entrée surligne ses tâches dans le graphe ; **Swap** change le compute de toutes les tâches liées à une ressource.

## Serverless jobs : le compute par défaut
### Prérequis et fonctionnement du serverless
- Workspace avec **Unity Catalog** ; la charge doit être compatible avec le **standard access mode** (ex-*shared*), seul mode du serverless.
- Types supportés : **Notebook, Python script, dbt, Python wheel, JAR**. Serverless est proposé par défaut quand on ajoute ces types.
- Autoscaling et **Photon** activés automatiquement ; version du runtime **mise à jour automatiquement**.
- Pas besoin du droit de création de cluster : tous les utilisateurs ont accès au compute serverless automatisé par défaut (un admin peut restreindre).
- **Spark conf** : seule une liste blanche de paramètres est modifiable, et seulement **au niveau session** (dans un notebook du job). Pas de choix de type de VM, pas d'init scripts.
- **Streaming** : seulement des triggers **bornés** (`Trigger.AvailableNow`, recommandé ; `Trigger.Once`, accepté mais déprécié) ; `Trigger.ProcessingTime` et `Trigger.Continuous` ne sont **pas** supportés. Pour du streaming basse latence en serverless : pipeline + job continu.
- Démarrage plus long possible pour les jobs à gros besoins mémoire ou avec beaucoup de tâches.

### Auto-optimisation et retries
- **Activée par défaut** : optimise le compute et **relance automatiquement** les tâches échouées ; recommandée pour les charges critiques.
- À **désactiver** pour une charge qui doit s'exécuter **au plus une fois** (non idempotente) : *Retries → Add/Edit → décocher « Enable serverless auto-optimization (may include additional retries) » → Confirm → Save task*.

### Modes de performance

| | **Performance optimized** (défaut) | **Standard** |
|---|---|---|
| Démarrage | Rapide (pool de compute chaud, typiquement < 1 min) | Typiquement **4 à 6 min** (indicatif, pas garanti) |
| Coût | Plus de DBU | **Moins de DBU** |
| Pour | Interactif, urgent, SLA serré | Batchs planifiés qui tolèrent l'attente |
| API / bundle | `performance_target: PERFORMANCE_OPTIMIZED` | `performance_target: STANDARD` |

- UI : **Job details → décocher *Performance optimized*** (visible seulement si le job a au moins une tâche serverless ; ne s'applique qu'aux tâches serverless).
- One-off : `databricks jobs run-now <id> --performance-target STANDARD` (le champ `effective_performance_target` du run indique le mode réellement appliqué).
- Ne s'applique pas aux notebooks interactifs, ni au serverless GPU ; un pipeline en **mode continu intégré** reste en performance optimized (d'où l'intérêt d'un **job continu** qui, lui, accepte le mode standard).
- La référence API Jobs liste aussi une valeur `COST_OPTIMIZED`, en **Beta** (hors périmètre de l'examen).

```yaml
resources:
  jobs:
    nightly_batch:
      name: nightly-batch
      performance_target: STANDARD      # absent = PERFORMANCE_OPTIMIZED
targets:
  dev:
    resources:
      jobs:
        nightly_batch:
          performance_target: PERFORMANCE_OPTIMIZED   # itérations rapides en dev
```

### Autres réglages serverless (approfondissement)
- **Usage policy** (ex-*serverless budget policy*, Public Preview) : applique des **tags personnalisés** de facturation aux charges serverless ; à choisir dans *Job details* (sélection automatique si une seule policy). Les jobs existants ne sont pas retaggés automatiquement.
- **Rate-limited compute** (Beta) : une compute policy plafonne l'autoscaling des executors (pas le coût total).
- **High memory** (Public Preview, tâches notebook) : 16 GB → 32 GB de mémoire REPL, tarif DBU plus élevé.
- Coût : table système `system.billing.usage` (voir [06](06-concurrence.md)).

## Environnement et dépendances sur serverless
- **Base environment** (version d'environnement) : *Standard* (défaut), *ML*, *AI* (GPU), versions précédentes, *Custom* (YAML exporté), ou *Workspace environments* définis par un admin. Databricks recommande la dernière version.
- **Dépendances** : tout format valide dans un `requirements.txt` (`pandas==2.2.2`, `requests>=2.31`…), wheels ou projets depuis `/Workspace/...` ou `/Volumes/<cat>/<sch>/<vol>/....whl`. Dépôt privé : `--index-url` / `--extra-index-url`, ou dépôt par défaut configuré par un admin.
- **Ne pas installer PySpark** (ni une librairie qui le tire) : la session s'arrête en erreur.
- Architecture CPU non garantie (`aarch64` ou `x86_64`) : préférer des wheels `py3-none-any`.
- Par type de tâche :

| Tâche | Environnement |
|---|---|
| Notebook | *Notebook Environment* (panneau Environment ou `%pip install`) ou environnement du job qui le **surcharge** (aussi pour `dbutils.notebook.run()`) |
| Python script, Python wheel | **Environnement obligatoire** (`environment_key`) |
| dbt | Environnement de niveau job |
| JAR | Pas d'environnement de base workspace ; JAR dans *JAR Dependencies* |

- **Version figée** : sans version, un job prend la dernière disponible **à sa création** et la garde ; les runs ponctuels (`runs/submit`, `dbutils.notebook.run()`) prennent la dernière à chaque run. Pour la reproductibilité : `environments[].spec.environment_version`.
- **Cache** : les tâches d'un même run avec le même jeu de dépendances réutilisent le cache ; après modification d'un package maison, **incrémenter sa version**.

```yaml
resources:
  jobs:
    etl:
      name: etl
      environments:
        - environment_key: default
          spec:
            environment_version: "4"
            dependencies:
              - pandas==2.2.2
              - /Volumes/main/libs/wheels/my_utils-0.3.0-py3-none-any.whl
      tasks:
        - task_key: transform
          environment_key: default
          spark_python_task: { python_file: ../src/transform.py }
```

- **Project environments** (Beta) : `spec.project_environment: ../pyproject.toml` (environnement v5+, `uv.lock` conseillé) ; ce champ doit alors être la **seule** source (pas de `environment_version` ni `dependencies`).

## Jobs compute classique : le job cluster
- Configuré dans la définition du job avec les mêmes réglages qu'un all-purpose : runtime, type de nœuds, autoscaling, Spark conf, init scripts, access mode, compute policy.
- **Éphémère** : créé pour le run, détruit à la fin ; facturé au SKU **Jobs Compute**, moins cher que l'All-Purpose Compute.
- Les **tags du job** sont propagés aux job clusters (utile pour le suivi des coûts).

### Job cluster partagé
```yaml
job_clusters:
  - job_cluster_key: etl_cluster
    new_cluster:
      spark_version: 16.4.x-scala2.12      # exemple
      node_type_id: i3.xlarge
      autoscale: { min_workers: 2, max_workers: 8 }
      data_security_mode: USER_ISOLATION   # standard access mode (exemple)
tasks:
  - task_key: bronze
    job_cluster_key: etl_cluster
    notebook_task: { notebook_path: ../src/bronze.ipynb }
    libraries:
      - pypi: { package: great-expectations==1.3.0 }   # librairie déclarée DANS la tâche
  - task_key: silver
    depends_on: [{ task_key: bronze }]
    job_cluster_key: etl_cluster
    notebook_task: { notebook_path: ../src/silver.ipynb }
```
- Démarre quand la **première tâche** qui l'utilise démarre (pas au début du job) ; s'arrête après la **dernière** ; reste allumé (et facturé) pendant que d'autres tâches tournent ailleurs.
- **Portée = un run** : ni un autre job, ni un autre run du même job ne peut l'utiliser.
- **Librairies interdites dans la config du cluster partagé** : les déclarer dans *Dependent libraries* de chaque tâche (mode *Cluster libraries*) ou via un environnement du job (mode *Environments*).
- Les tâches partagent le **même driver JVM** : état de classes, singletons et librairies chargées persistent d'une tâche à l'autre. Pour isoler : compute séparé, tâches séquentielles, ou pas d'état mutable partagé.
- **Repair** : un repair pendant un run actif ne réutilise le cluster que si sa config et le *Run as* n'ont pas changé (sinon nouvelle instance, ex. `my_job_cluster_v1`) ; le repair d'un run **terminé** crée toujours une nouvelle instance.

## Compute all-purpose : réservé au développement
- `existing_cluster_id` : le job tourne sur un cluster interactif existant. Possible, **non recommandé en production**.
- Plus cher (SKU All-Purpose), partagé avec des utilisateurs (contention, redémarrages imprévus, librairies modifiées par d'autres), coût d'un job **approximatif** dans les tables système.
- Usage légitime : mise au point rapide d'un job pendant le développement.
- Requête utile : les tâches de job sur all-purpose se repèrent en joignant `system.lakeflow.job_task_run_timeline.compute_ids` à `system.compute.clusters`.

## SQL warehouses pour les tâches SQL
- Requis pour SQL, SQL Alert, Dashboard et le SQL de dbt ; **serverless ou pro** (pas *classic*).
- Créés par un admin ou un utilisateur ayant le droit de création ; la tâche tourne sur un warehouse **existant** ; le *Run as* doit avoir **CAN USE**.
- Un notebook entièrement SQL peut aussi tourner sur un warehouse.

## Librairies sur compute classique
- Déclarées **par tâche** (`libraries`) : `pypi`, `maven`, `cran`, `whl`, `jar`, `requirements` (fichier `requirements.txt`).
- Emplacements : fichiers workspace, **volumes UC**, dépôts de packages ; la racine DBFS et les mounts sont déconseillés.
- Sur serverless, on ne parle pas de *libraries* mais d'**environnement** (sauf JAR Dependencies).

## Tableaux de comparaison / de décision

| Critère | Serverless jobs | Job cluster | All-purpose |
|---|---|---|---|
| Démarrage | Rapide (optimized) / 4–6 min (standard) | Plusieurs minutes (création de VM) | Immédiat s'il tourne |
| Configuration | Aucune (environnement seulement) | Totale | Totale |
| Coût | Payé à l'usage, pas d'idle | Tarif Jobs, idle limité au run | Tarif All-Purpose, idle possible |
| Isolation | Par tâche | Par run (partagée entre tâches) | Partagée avec des humains |
| Init scripts, type de VM, Spark conf libre | Non | Oui | Oui |
| Production | **Oui (défaut)** | Oui (besoins spécifiques) | **Non** |

| Situation | Choix |
|---|---|
| Job standard, pas de besoin exotique | Serverless, performance optimized |
| Batch de nuit, SLA large, réduire le coût | Serverless **standard** |
| Besoin d'init script, GPU particulier, Spark conf hors liste blanche | Job cluster |
| 5 tâches enchaînées sur classique, éviter 5 démarrages | **Job cluster partagé** |
| Tâches qui ne doivent pas partager d'état JVM | Un compute par tâche |
| Transformations SQL, dashboard, dbt | Warehouse serverless (ou pro) |
| Mise au point en développement | All-purpose |
| Tâche non idempotente sur serverless | Désactiver l'auto-optimisation |

## Pièges d'examen
- Mettre un job de prod sur un **all-purpose** « pour gagner le temps de démarrage » : plus cher et fragile ; la réponse est serverless ou job cluster.
- Déclarer les librairies **dans** la définition du job cluster partagé : impossible, c'est **par tâche**.
- Croire qu'un job cluster partagé peut servir à **deux jobs** ou à deux runs : portée = un run.
- Croire que le mode **standard** démarre aussi vite : 4–6 min typiques, réservé aux batchs tolérants.
- Lancer un stream `ProcessingTime` sur serverless : non supporté, utiliser `AvailableNow` (ou un pipeline).
- Oublier que l'auto-optimisation serverless **ajoute des retries** : danger pour une tâche non idempotente.
- Installer `pyspark` dans l'environnement serverless : erreur.
- Chercher le compute d'une tâche **Pipeline** dans le job : il est dans le pipeline.
- Prendre un warehouse **classic** pour une tâche SQL.

## Questions flash
1. Quel est le compute par défaut d'une tâche notebook dans un workspace UC avec serverless ?
<details><summary>Réponse</summary>

**Serverless jobs**, en mode performance optimized.
</details>

2. Démarrage typique du mode standard ?
<details><summary>Réponse</summary>

**4 à 6 minutes**, contre une consommation de DBU plus faible.
</details>

3. Où déclarer une librairie PyPI pour une tâche sur un job cluster partagé ?
<details><summary>Réponse</summary>

Dans les **Dependent libraries de la tâche** (ou dans un environnement du job), jamais dans la config du cluster partagé.
</details>

4. Quand démarre un job cluster partagé ?
<details><summary>Réponse</summary>

Quand la **première tâche** qui l'utilise démarre ; il s'arrête après la dernière.
</details>

5. Quels types de tâches tournent sur serverless jobs ?
<details><summary>Réponse</summary>

Notebook, Python script, Python wheel, JAR, dbt (CLI).
</details>

6. Quel champ fige la version d'environnement serverless ?
<details><summary>Réponse</summary>

`environments[].spec.environment_version`, référencé par `environment_key` dans la tâche.
</details>

7. Quand désactiver l'auto-optimisation serverless ?
<details><summary>Réponse</summary>

Pour une tâche **non idempotente** qui doit tourner au plus une fois (l'auto-optimisation peut ajouter des retries).
</details>

8. Quel type de tâche exige un jobs compute classique ?
<details><summary>Réponse</summary>

**Spark Submit** (legacy).
</details>

9. Pourquoi le coût d'un job sur all-purpose est-il approximatif dans les tables système ?
<details><summary>Réponse</summary>

Parce que le compute est **partagé** : `usage_metadata.job_id` n'est renseigné que pour le job compute et le serverless.
</details>

## Sources
- https://docs.databricks.com/aws/en/jobs/compute
- https://docs.databricks.com/aws/en/jobs/run-serverless-jobs
- https://docs.databricks.com/aws/en/compute/serverless/performance-modes
- https://docs.databricks.com/aws/en/compute/serverless/dependencies
- https://docs.databricks.com/aws/en/jobs/configure-job — performance mode, tags propagés aux job clusters
- https://docs.databricks.com/aws/en/jobs/repair-job-failures — réutilisation du job cluster en repair
- https://docs.databricks.com/aws/en/admin/system-tables/jobs — attribution des coûts, all-purpose
- https://docs.databricks.com/api/jobs/v2/create-job — `job_clusters`, `environments`, `performance_target`
- https://docs.databricks.com/api/jobs/v2/run — `performance_target` : `PERFORMANCE_OPTIMIZED`, `STANDARD`, `COST_OPTIMIZED` (Beta)
