# Compute — Databricks DE Associate
> Fiche détaillée du sujet « Compute » de la mind map de [01 — Platform](../01-platform.md). Section(s) du guide officiel : Section 1 « Databricks Intelligence Platform » (6 %), objectif « offres de compute (all-purpose, job, serverless, SQL warehouse) : caractéristiques, limites, modèle de coût, quel choix pour quel cas ».

## L'essentiel en 5 lignes
- **Principe** : on choisit le compute selon l'usage (interactif, planifié ou SQL), puis selon le besoin de contrôler l'infrastructure (classique) ou non (serverless).
- **All-purpose** : interactif, redémarrable, tarif DBU le plus élevé ; **job compute** : créé pour un run puis détruit, moins cher.
- **Serverless** : démarrage en secondes, UC obligatoire, mais ni Scala/R, ni RDD, ni init scripts, ni Spark UI, ni pools.
- **SQL warehouse** : taille = latence d'une requête, nombre de clusters = concurrence ; types serverless, pro, classic ; auto stop.
- Access modes : **Standard** partagé via Lakeguard, **Dedicated** pour R, RDD, GPU, ML ; **Photon** accélère SQL et DataFrame, pas les UDF.

## Panorama des offres de compute

| Compute | Plan | Pour quoi | Démarrage | Gestion |
|---|---|---|---|---|
| **All-purpose** | Classique | Dev interactif, notebooks partagés | Minutes | Créé à la main (UI/API), redémarrable |
| **Job compute** | Classique | Jobs planifiés exigeant du classique | Minutes, à chaque run | Créé et détruit par le job |
| **Serverless notebooks** | Serverless | Dev interactif Python/SQL | Secondes | Databricks |
| **Serverless jobs** | Serverless | Jobs (notebook, script Python, wheel, JAR, dbt) | Secondes (perf-optimized) / 4–6 min (standard) | Databricks |
| **Serverless pipelines** | Serverless | Lakeflow pipelines | Secondes | Databricks |
| **SQL warehouse** | Serverless ou classique | SQL, BI, dashboards, tâches SQL/dbt | 2–6 s (serverless) / ~4 min (pro, classic) | Databricks (serverless) ou ton compte |

## All-purpose : le compute interactif
- Créé depuis **Compute → Create compute** ou l'API Clusters ; **partageable** par plusieurs utilisateurs (selon l'access mode) ; on y **attache** des notebooks.
- **Auto-termination** : arrêt après N minutes d'inactivité, **10 à 43 200 min** ; désactivable (case décochée ou 0). Sont comptés comme activité : commandes en cours, jobs Spark, Structured Streaming, appels JDBC, web terminal (pas les commandes SSH hors web terminal).
- **Redémarrable** : *terminate* garde la configuration, *delete* la supprime (irréversible). Un job planifié ou une connexion JDBC/ODBC sur un all-purpose terminé le **redémarre automatiquement** (*autostart*).
- **Rétention** : un compute terminé est supprimé définitivement **30 jours** après, sauf s'il est **pinned** par un admin (jusqu'à **100** computes pinnés) ou redémarré.
- **Permissions** : NO PERMISSIONS, CAN VIEW, **CAN ATTACH TO**, **CAN RESTART**, **CAN MANAGE**.
- Redémarrer régulièrement les computes longue durée (streaming) pour récupérer les dernières images.
- Tarif DBU « interactive / all-purpose » le plus élevé → **déconseillé pour la production**.

### Options de configuration du compute classique

| Option | À retenir |
|---|---|
| **Runtime (DBR)** | All-purpose : version la plus récente ; **jobs de production : version LTS** ; ML : runtime **ML** |
| **Single node** | Driver seul (sert de master et de worker) ; petits volumes ; **non convertible** en multi-node ; pas de GPU scheduling |
| **Multi node** | 1 driver + N workers (1 executor par worker) ; ne descend pas à 0 worker |
| **Autoscaling** | Min / max workers ; scale-down après **40 s** de sous-utilisation (job compute) ou **150 s** (all-purpose). Détails sous le tableau |
| **Taille fixe** | Nombre de workers constant |
| **Driver type** | Par défaut = type des workers ; plus gros si gros `collect()` |
| **Spot** | Le 1ᵉʳ nœud (driver) reste **on-demand**, les suivants en spot ; pas de driver spot depuis un pool spot |
| **Photon** | Case *Use Photon Acceleration* (cochée par défaut DBR 9.1 LTS+) |
| **Tags** | Propagés aux ressources cloud et aux logs de facturation (pour un compute issu d'un pool : seulement aux rapports DBU) |
| **Compute policies** | Limitent les options autorisées ; sans le droit *Unrestricted cluster creation*, on ne crée que via ses policies ; tout le monde a la policy **Personal Compute** (single node) par défaut |
| **Init scripts, librairies, Spark conf, variables d'env.** | Possibles sur le classique uniquement |
| **Instance profile** | Accès S3 legacy ; préférer les external locations UC |

- *Optimized autoscaling* (Premium) : va de min à max en 2 étapes au plus.
- Pas d'autoscaling pour `spark-submit` ; ne pas combiner l'autoscaling avec la dynamic allocation Spark.

## Job compute : la production classique
- Défini **dans le job** (UI Lakeflow Jobs, API Jobs, bundles) ; **créé au démarrage du run** et **terminé à la fin** ; **non redémarrable** après le run.
- Peut être **partagé entre plusieurs tâches d'un même run** (*shared job cluster*) pour éviter des démarrages multiples ; pas entre runs ni entre jobs.
- **Tarif DBU plus bas** que l'all-purpose ; isolation de la production ; pas d'idle facturé entre les runs.
- Bonnes pratiques : runtime **LTS**, autoscaling, policies, tags de coût ; scale-down rapide (40 s).
- Obligatoire (vs serverless) quand il faut : init script, type d'instance précis, GPU, Scala/R, RDD, librairies Maven, Spark conf arbitraires, **Spark Submit** (tâche classique uniquement, dépréciée).
```json
{
  "job_clusters": [{
    "job_cluster_key": "etl_cluster",
    "new_cluster": {
      "spark_version": "<version LTS>",
      "node_type_id": "i3.xlarge",
      "autoscale": {"min_workers": 2, "max_workers": 8},
      "data_security_mode": "DATA_SECURITY_MODE_STANDARD",
      "runtime_engine": "PHOTON"
    }
  }]
}
```
> `data_security_mode` (API Clusters) : `DATA_SECURITY_MODE_STANDARD` (alias legacy `USER_ISOLATION`), `DATA_SECURITY_MODE_DEDICATED` (alias `SINGLE_USER`), `DATA_SECURITY_MODE_AUTO`, `NONE` (sans isolation ni gouvernance).

## Serverless : aucune infrastructure à gérer
- **Pas de compute à provisionner** dans ton compte : Databricks alloue et gère les ressources, **versionless** (mis à jour automatiquement).
- Prérequis : workspace **Unity Catalog** ; disponible par défaut dans la plupart des workspaces ; workloads compatibles avec l'access mode **Standard**.
- **Notebooks** : compute **par défaut** d'un nouveau notebook ; timeout d'exécution par défaut **2,5 h** (réglable par l'admin, surchargeable via `spark.databricks.execution.timeout`). Librairies via le panneau **Environment** (versions d'environnement à épingler) ou `%pip`.
- **Jobs** : compute **par défaut** des nouveaux jobs pour les types compatibles (notebook, script Python, wheel, JAR, dbt).
  - Mode **performance-optimized** (défaut) : démarrage rapide, pour les charges urgentes / interactives.
  - Mode **standard** : démarrage typique **4–6 min**, **moins de DBU** → batchs avec une fenêtre confortable. Réglage : décocher *Performance optimized* dans *Job details*.
  - **Auto-optimisation** activée par défaut (peut **relancer** des tâches en échec) → la désactiver pour les jobs **non idempotents**.
  - Seuls les paramètres Spark **autorisés** (allowlist) sont modifiables, au niveau session.
- **Pipelines** : recommandé pour les nouveaux Lakeflow pipelines ; ne demande pas le droit de créer du compute.
- **Usage policies** (ex-budget policies) : appliquent des **tags** de facturation à l'usage serverless.

### Limites du serverless (notebooks / jobs)

| Non supporté | Alternative |
|---|---|
| **Scala et R** dans les notebooks | Classique (Dedicated pour R) |
| **API RDD**, `sparkContext` (Spark Connect seulement) | Classique Dedicated |
| **Spark UI**, logs Spark | **Query profile** |
| **Init scripts**, **compute policies**, **pools**, librairies compute-scoped, coordonnées **Maven** | Classique |
| La plupart des confs Spark (sauf ex. `spark.sql.session.timeZone`, `spark.databricks.execution.timeout`) | Classique |
| `CACHE TABLE` / `cacheTable()`, **global temp views** | Vues temporaires de session, tables |
| Streaming `ProcessingTime` et `Continuous` (seul `Trigger.AvailableNow()` ; `Once` déprécié) | Classique pour du streaming continu |
| Choix du type d'instance, GPU | Classique |
| Run de plus de **7 jours** ; UDF PySpark > 1 GiB de mémoire | Classique |
| Workspace sans UC, DBFS (accès limité) | Activer UC, volumes |

## SQL warehouse : le SQL et la BI concurrente
- Compute dédié au **SQL** : SQL editor, dashboards AI/BI, Genie, alertes, outils BI via JDBC/ODBC, **tâches SQL et dbt** dans les jobs. N'exécute **pas** de Python ni de notebook Python.
- **Photon toujours activé**.

| Type | Où | Démarrage | Photon | Predictive I/O | Intelligent Workload Management | Auto stop défaut / min |
|---|---|---|---|---|---|---|
| **Serverless** | Compte Databricks | **2–6 s** | Oui | Oui | **Oui** | 10 min / 5 min (UI), 1 min (API) |
| **Pro** | Ton compte cloud | ~4 min | Oui | Oui | Non | 45 min / 10 min |
| **Classic** | Ton compte cloud | ~4 min | Oui | Non | Non | 45 min / 10 min |

- **Type par défaut** : serverless dans l'UI si activé ; via l'API, classic sauf `enable_serverless_compute = true` (et pro si `warehouse_type = PRO`).
- **Pro** : quand le serverless n'est pas dispo dans la région, ou pour un **réseau custom** (accès à des bases internes). **Classic** : exploration basique, performances « entry-level ».
- **Taille** (*cluster size*) : T-shirt **2X-Small → 4X-Large** ; défaut à la création dans l'UI : **X-Large**.
- Plus grand = **latence** plus faible pour une requête lourde ; augmenter si les requêtes **débordent sur disque** (spill).
- **Scaling** : `min` / `max` **clusters** (défaut 1/1) → **concurrence**. Recommandation : ≈ **1 cluster pour 10 requêtes simultanées**.
  - Serverless : **IWM** prédit le coût de chaque requête, l'admet ou la met en file, ajoute des clusters si l'attente monte, réduit en gardant de la marge.
  - Pro/classic : scale-up si une requête attend **5 min** en file (ou selon le temps estimé de la charge) ; scale-down après **15 min** de faible charge.
  - File d'attente max : **1 000 requêtes** (tous types).
- **Statement timeout** : `statement_timeout` de 0 à 172 800 s ; session > warehouse > workspace.
- **Création** : workspace admins et utilisateurs avec *unrestricted cluster creation* ; les autres peuvent **redémarrer** ceux auxquels ils ont accès.
- Canal *Preview* pour tester les nouveautés (pas en production).
```sql
-- Dans un warehouse
SELECT customer, sum(amount) FROM main.silver.orders GROUP BY ALL;
-- Analyse : Query history → Query profile (pas de Spark UI)
```

## Access modes : Standard ou Dedicated

| Mode (API `data_security_mode`) | Utilisateurs | Langages | Limites / cas |
|---|---|---|---|
| **Standard** (ex-*Shared*) — recommandé | Plusieurs utilisateurs, isolés par **Lakeguard** (code utilisateur séparé de l'infra Spark) | Python, SQL ; **Scala DBR 13.3 LTS+** | Pas de **R**, **RDD**, `sparkContext`, runtime **ML**, **GPU** |
| **Dedicated** (ex-*Single user*) | **1 utilisateur** ou **1 groupe** (groupe : Public Preview) | Python, SQL, Scala, **R** | RDD, GPU, ML runtime, accès machine privilégié ; row filters et masks : voir sous le tableau |
| **Auto** (défaut dans l'UI) | — | — | Résout en **Standard**, sauf runtime ML, GPU ou DBR < 14.3 → **Dedicated** |
| *No isolation shared*, *credential passthrough* | Legacy | — | **Non compatibles UC** ; passthrough non supporté en DBR 20+ |

- Dedicated : lire une table avec row filter ou column mask demande DBR 15.4+ et le serverless activé (filtrage délégué au serverless).
- Serverless notebooks/jobs = architecture **Standard** (Lakeguard), d'où les mêmes limites (pas de R, RDD).
- Cas d'usage Standard : ETL général, data science collaborative, exploration, **partage pour réduire les coûts**.

## Photon : le moteur vectorisé
- **Moteur de requêtes natif vectorisé en C++** qui remplace la couche d'exécution JVM de Spark SQL ; **Catalyst** planifie toujours la requête. Traitement en **lots colonnaires** (instructions SIMD).
- Compatible API Spark, **aucun changement de code** ; pour une opération non supportée, **fallback** automatique vers Spark (résultats corrects).
- **Activation** : toujours actif sur **serverless**, **SQL warehouses**, pipelines serverless ; **par défaut** sur all-purpose, job compute et pipelines classiques (DBR 9.1 LTS+), case *Use Photon Acceleration*.
- Par API : Clusters/Jobs `runtime_engine = "PHOTON"` (à préciser explicitement) ; Pipelines `photon: true`.
- **Accélère** : scans (Parquet, Delta, CSV, JSON), filtres, jointures, agrégations, window functions, tris, **écritures Delta/Parquet** ; requêtes longues, gros volumes, beaucoup de colonnes.
- **N'accélère pas** : **UDF**, **RDD**, **Dataset API**, **streaming stateful** (seul le stateless est supporté), requêtes qui durent **< 2 s**.
- **Requis pour** : **Predictive I/O** (lecture/écriture) et le *dynamic file pruning* dans `MERGE`/`UPDATE`/`DELETE`.
- **Prix** : sur le classique, les instances Photon consomment des DBU à un **taux différent** (plus élevé) ; souvent compensé par la durée plus courte.
- **Vérifier** : Spark UI (opérateurs Photon en orange) sur le classique ; **query profile** (part du temps en Photon) sur warehouses et serverless.

## Instance pools : démarrer plus vite
- **Instance pool** = ensemble d'instances **idle prêtes à l'emploi** → réduit le temps de **démarrage** et d'**autoscaling** des clusters attachés.
- Une instance libérée par un cluster **revient au pool** ; sans instance idle, le pool en alloue une nouvelle au fournisseur cloud.
- **Facturation** : **pas de DBU** pour les instances idle du pool, mais le **fournisseur cloud facture les VMs**.
- Driver et workers peuvent utiliser le même pool ou des pools différents (API : `driver_instance_pool_id`, `instance_pool_id`). Ne pas mettre le **driver** sur un pool **spot**.
- Paramètres :
  - **minimum idle instances** (jamais terminées) ; **maximum capacity** (idle + utilisées ; dépassement → `INSTANCE_POOL_MAX_CAPACITY_FAILURE`) ;
  - **idle instance auto termination** (minutes au-delà du minimum) ;
  - **type d'instance unique** (non modifiable), **runtime préchargé** (sinon téléchargement au démarrage) ;
  - disponibilité AWS *On-demand* / *Spot* / *Spot with fallback*.
- Création : droit **Allow pool creation** (admins par défaut) ; permissions CAN ATTACH TO / CAN MANAGE ; supprimer un pool termine ses instances idle, et les clusters terminés qui y sont attachés ne redémarrent plus.
- **Pas de pools en serverless** ; Databricks recommande désormais le **serverless** plutôt que les pools quand la charge le permet.

## Tableaux de comparaison et de décision
### Arbre de décision

| Scénario | Choix |
|---|---|
| Analystes, SQL ad hoc toute la journée, concurrence, démarrage rapide | **SQL warehouse serverless** + max clusters |
| Région sans serverless ou réseau custom, besoin Photon + Predictive I/O | **SQL warehouse pro** |
| ETL planifié, aucune contrainte d'infra | **Serverless jobs** (mode *standard* si la fenêtre le permet) |
| ETL planifié urgent (SLA serré) | **Serverless jobs performance-optimized** |
| ETL planifié avec init script, instance précise, GPU, Spark Submit | **Job compute classique** |
| Tâche SQL / dbt dans un job | **SQL warehouse** (serverless ou pro) |
| Data engineers qui développent ensemble | **Serverless notebooks** ou all-purpose **Standard** |
| R, RDD, ML runtime, GPU | All-purpose / job **Dedicated** |
| Lakeflow pipeline | **Serverless pipeline** (classique si instance/policy/init script) |
| Petit test, une personne | Serverless notebook ou **single node** |
| Job de production sur un all-purpose | ❌ plus cher, partagé, non isolé |

### All-purpose vs job compute vs serverless jobs

| | All-purpose | Job compute | Serverless jobs |
|---|---|---|---|
| Durée de vie | Jusqu'à auto-termination | Le temps du run | Géré par Databricks |
| Redémarrable | Oui | Non | — |
| Tarif DBU | Le plus élevé | Plus bas | Plus élevé par DBU mais infra incluse, pas d'idle |
| Facture VM cloud | Oui | Oui | Non |
| Personnalisation | Complète | Complète | Minimale |
| Idéal pour | Dev interactif | Prod avec contraintes d'infra | Prod sans contrainte |

### Taille vs nombre de clusters (SQL warehouse)

| Symptôme | Action |
|---|---|
| Une requête lourde est lente, spill sur disque | **Augmenter la taille** |
| Beaucoup d'utilisateurs, requêtes en file d'attente | **Augmenter max clusters** |
| Coût d'idle la nuit | **Auto stop** court (serverless : 5 min UI) |

## Pièges d'examen
- Augmenter la **taille** d'un warehouse pour plus d'utilisateurs → c'est **max clusters**.
- Job compute pour de l'interactif → il n'existe que pendant le run.
- Serverless quand l'énoncé exige R, Scala notebook, RDD, init script, instance, GPU, Spark UI → **classique**.
- Standard access mode pour du R ou des RDD → **Dedicated**.
- *No isolation shared* avec UC → incompatible.
- Pools « gratuits » → VMs facturées par le cloud ; et pas de pools en serverless.
- Photon accélère une UDF Python → non (fallback Spark).
- SQL warehouse pour exécuter un notebook Python → non.
- Confondre **auto-termination** (all-purpose), **auto stop** (warehouse) et **timeout** de tâche/job.
- Single node « converti » en multi-node → impossible, recréer.
- Runtime non-LTS pour la prod → préférer **LTS**.

## Questions flash
1. Plage de l'auto-termination d'un all-purpose ?
<details><summary>Réponse</summary>

10 à 43 200 minutes, désactivable.
</details>

2. Un job compute peut-il être partagé entre deux tâches ? Entre deux jobs ?
<details><summary>Réponse</summary>

Entre tâches d'un même run (shared job cluster) oui ; entre jobs ou runs non.
</details>

3. Démarrage typique d'un serverless job en mode standard et intérêt ?
<details><summary>Réponse</summary>

4–6 minutes ; consomme moins de DBU, idéal pour un batch qui a de la marge.
</details>

4. Pourquoi désactiver l'auto-optimisation d'un serverless job ?
<details><summary>Réponse</summary>

Elle peut relancer les tâches en échec ; à désactiver pour les jobs non idempotents.
</details>

5. Auto stop par défaut et minimum d'un warehouse serverless ?
<details><summary>Réponse</summary>

10 min par défaut, 5 min minimum dans l'UI (1 min via l'API).
</details>

6. Quel type de warehouse n'a pas Predictive I/O ?
<details><summary>Réponse</summary>

Classic.
</details>

7. Que choisit le mode d'accès Auto avec un runtime ML ?
<details><summary>Réponse</summary>

Dedicated (Standard sinon, sauf GPU ou DBR < 14.3).
</details>

8. Trois charges que Photon n'accélère pas ?
<details><summary>Réponse</summary>

UDF, RDD/Dataset API, streaming stateful (et les requêtes < 2 s).
</details>

9. Où voir les opérateurs Photon d'une requête serverless ?
<details><summary>Réponse</summary>

Dans le query profile (pas de Spark UI en serverless).
</details>

10. Un pool a 5 instances idle toute la nuit : que paie-t-on ?
<details><summary>Réponse</summary>

Les VMs au fournisseur cloud ; aucun DBU pour les instances idle.
</details>

## Sources
- https://docs.databricks.com/aws/en/compute/ — panorama des offres de compute
- https://docs.databricks.com/aws/en/compute/configure — access modes, Auto, single node, autoscaling, spot, policies, LTS, Photon
- https://docs.databricks.com/aws/en/compute/clusters-manage — auto-termination, autostart, job compute non redémarrable, 30 jours, pin, permissions
- https://docs.databricks.com/aws/en/jobs/compute — compute des jobs, shared job cluster
- https://docs.databricks.com/aws/en/compute/serverless/ — serverless : prérequis, versionless
- https://docs.databricks.com/aws/en/compute/serverless/limitations — limites du serverless
- https://docs.databricks.com/aws/en/compute/serverless/notebooks — timeout 2,5 h, compute par défaut
- https://docs.databricks.com/aws/en/jobs/run-serverless-jobs — performance-optimized vs standard, auto-optimisation, task types
- https://docs.databricks.com/aws/en/ldp/configure-compute — compute des Lakeflow pipelines
- https://docs.databricks.com/aws/en/compute/sql-warehouse/warehouse-types — serverless / pro / classic
- https://docs.databricks.com/aws/en/compute/sql-warehouse/create — taille (défaut X-Large), scaling, auto stop, création
- https://docs.databricks.com/api/workspace/clusters/create — valeurs de `data_security_mode` et alias legacy
- https://docs.databricks.com/aws/en/compute/sql-warehouse/warehouse-behavior — IWM, règles de scaling, file de 1 000, statement timeout
- https://docs.databricks.com/aws/en/compute/standard-overview — Standard, Lakeguard, langages
- https://docs.databricks.com/aws/en/compute/dedicated-overview — Dedicated, groupe
- https://docs.databricks.com/aws/en/compute/access-mode-limitations — limites du mode Standard
- https://docs.databricks.com/aws/en/compute/photon — Photon : fonctionnement, activation, limites, prix
- https://docs.databricks.com/aws/en/compute/pool-index — pools, facturation idle, permissions
- https://docs.databricks.com/aws/en/compute/pools — paramètres d'un pool (min idle, max capacity, auto termination, spot)
