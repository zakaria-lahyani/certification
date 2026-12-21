# Dépannage du compute (démarrage, librairies, OOM) — Databricks DE Associate
> Fiche détaillée du sujet « Compute » de la mind map de [06 — Troubleshooting et optimisation](../06-troubleshooting-optimization.md). Section(s) du guide officiel : **6.5** *Diagnose cluster startup failures, library conflicts, and out-of-memory issues*.

## L'essentiel en 5 lignes
1. Un compute qui ne démarre pas : onglet **Event log** (60 jours) → **code de terminaison** + type + paramètres (`databricks_error_message`). Le code oriente le fix : capacité, quota, init script, réseau, config.
2. **Init script** en échec : lire les logs `<log-path>/<cluster-id>/init_scripts/…sh.stderr.log`. Il faut une **log delivery** pour les lire quand le cluster n'a pas démarré.
3. **Librairies** : `%pip install pkg==x.y` en **tête** de notebook, puis `dbutils.library.restartPython()`. Versions **épinglées**. Pas de librairies de compute ni d'init scripts sur **serverless** (panneau *Environment*).
4. **OOM driver** (`collect`, `toPandas`, broadcast trop gros) : rester distribué ou driver plus gros. **Ajouter des workers n'y change rien.**
5. **OOM executor** (`ExecutorLostFailure`, skew, trop peu de partitions, UDF) : `shuffle.partitions=auto`, traiter le skew, **plus de mémoire par cœur**. Spill = lent ; OOM = échec.

## Méthode générale
| Étape | Où | Ce qu'on cherche |
|---|---|---|
| 1 | Message d'erreur (cellule, *Task run details*, list view du job) | Type d'échec, error code |
| 2 | **Event log** du compute | Code de terminaison, nœuds perdus, redimensionnements, init scripts |
| 3 | **Driver logs** (stdout, stderr, log4j) | Stack traces, GC, avertissements |
| 4 | Init script logs (log delivery) | Commande qui a échoué |
| 5 | Libraries (statut) | *Failed*, bouton **Diagnose error** |
| 6 | Spark UI (Executors, Stages) | Executors perdus, skew, spill |

## Compute event log
- Page du compute → onglet **Event log**. Événements du cycle de vie : création, démarrage, redimensionnement, terminaison, modifications de config… déclenchés par un utilisateur ou par Databricks.
- **Rétention : 60 jours.**
- Sélectionner une ligne → onglet **JSON** pour le détail.
- **Download** en CSV ou Excel (filtres et tri courants, **10 000 lignes** max).
- API : `POST /api/2.1/clusters/events` (paginée).
- ⚠️ **Pas d'event log sur serverless.**

Types d'événements utiles (enum de l'API Clusters) :

| Événement | Sens |
|---|---|
| `CREATING`, `STARTING`, `RUNNING`, `RESTARTING`, `TERMINATING` | Cycle de vie |
| `EDITED` | Configuration modifiée |
| `RESIZING`, `UPSIZE_COMPLETED` | Autoscaling, nouveaux nœuds arrivés |
| **`NODES_LOST`** | Des nœuds ont été perdus (spot récupéré, panne) |
| `INIT_SCRIPTS_STARTED`, `INIT_SCRIPTS_FINISHED` | Début et fin des init scripts (durée dans le second) |
| `DRIVER_HEALTHY`, **`DRIVER_NOT_RESPONDING`**, `DRIVER_UNAVAILABLE` | Santé du driver (*not responding* : driver surchargé, par exemple en GC) |
| `METASTORE_DOWN`, `DBFS_DOWN` | Dépendances injoignables |

Une entrée de terminaison donne : le **code**, un **type** entre parenthèses (ex. `CLOUD_FAILURE`, `SERVICE_FAULT`) et des **paramètres** : `databricks_error_message`, `instance_id`, et pour AWS `aws_error_message`, `aws_api_error_code`.

## Codes de terminaison par famille
### Capacité, quota, cloud
| Code | Cause | Correction |
|---|---|---|
| `AWS_INSUFFICIENT_INSTANCE_CAPACITY_FAILURE` (équivalents Azure/GCP) | Plus de capacité pour ce type d'instance dans la zone | Autre zone ou `auto`, autre type, on-demand au lieu de spot, flexible node types |
| `AWS_RESOURCE_QUOTA_EXCEEDED` / quota vCPU Azure | Quota du compte cloud dépassé | Demander une hausse de quota, libérer des ressources |
| `AWS_INSUFFICIENT_FREE_ADDRESSES_IN_SUBNET_FAILURE` | Plus d'IP libres dans le subnet | Autre zone, élargir le CIDR, nettoyer |
| `CLOUD_PROVIDER_LAUNCH_FAILURE` | Le fournisseur n'a pas pu lancer la VM (souvent transitoire) | Lire `aws_error_message`, réessayer |
| `CLOUD_PROVIDER_RESOURCE_STOCKOUT_DUE_TO_MISCONFIG` | Contraintes de config qui empêchent l'allocation | Flexible node types, autre zone, types de repli dans la policy |
| `SPOT_INSTANCE_TERMINATION` | Instances spot récupérées | On-demand en prod, retries de job, mix de types |
| `REQUEST_THROTTLED`, `RATE_LIMITED` | API cloud ou workspace saturés | Étaler les lancements, backoff, hausse de limite |

**Capacité ≠ quota** : la **capacité** est un manque de machines chez le fournisseur dans une zone (on change de zone ou de type) ; le **quota** est une limite de **votre compte** cloud (on demande une hausse).

### Init scripts
| Code | Cause | Correction |
|---|---|---|
| `INIT_SCRIPT_FAILURE` | Script **cluster-scoped** introuvable ou code de sortie ≠ 0 sur un nœud | Lire les logs, corriger chemin, droits ou commande |
| `GLOBAL_INIT_SCRIPT_FAILURE` | Script **global** (posé par un admin) en échec | Un admin lit les logs et corrige |

### Réseau
| Code / indice | Cause | Correction |
|---|---|---|
| `NETWORK_CONFIGURATION_FAILURE` | Routes, NSG / security group, DNS, inspection TLS, HTTP 401 | Corriger le réseau, puis relancer (pas de retry automatique utile) |
| `NETWORK_CHECK_*` (`CONTROL_PLANE`, `DNS_SERVER`, `STORAGE`, `METADATA_ENDPOINT`…) | Un contrôle réseau avant bootstrap échoue | Sortie HTTPS, DNS (port 53), pare-feu, UDR |
| `BOOTSTRAP_TIMEOUT_DUE_TO_MISCONFIG` | Bootstrap de la VM > **700 s** | Connectivité stockage et control plane, DNS |
| `NPIP_TUNNEL_SETUP_FAILURE` | Tunnel du relais SCC non établi | Port 443 (ou Private Link) vers le relais, proxys |
| `COMMUNICATION_LOST`, `INSTANCE_UNREACHABLE` | Le control plane perd le contact avec le nœud | Pare-feu, routes, ressources du nœud |
| Message *The compute plane network is misconfigured* après 20–30 min | Routage ou pare-feu empêchent le bootstrap | Tester le port 443 (`nc`), `curl` de l'API ; si `curl` ne marche qu'avec `-k`, un pare-feu casse le TLS |

### Spark, image, configuration
| Code | Cause | Correction |
|---|---|---|
| `SPARK_STARTUP_FAILURE` | Le driver ne démarre pas dans le délai (typiquement **200 s**) | Retirer confs Spark et init scripts custom pour isoler, autre type d'instance |
| `INVALID_ARGUMENT` | Paramètre invalide, secret manquant, permission (instance profile) | Corriger le paramètre cité |
| `EOS_SPARK_IMAGE` | DBR en fin de support | Passer à un DBR supporté |
| `DOCKER_IMAGE_PULL_FAILURE` | Image custom non téléchargée | Nom, tag, identifiants, accès au registre |
| `WORKSPACE_CONFIGURATION_ERROR` | Problème IAM / rôle | Relations de confiance, droits de l'instance profile |

### Pools et policies
| Code / indice | Cause | Correction |
|---|---|---|
| `INSTANCE_POOL_MAX_CAPACITY_REACHED` | Pool plein | Augmenter le max, ajouter un pool, libérer des clusters |
| `INSTANCE_POOL_NOT_FOUND` | Pool supprimé ou ID faux | Corriger la référence |
| Création refusée, options grisées | **Compute policy** ou droits | Policy adaptée ; droits *Can attach to*, *Can restart*, *Can manage* |

## Init scripts en détail
- **Cluster-scoped** : définis dans la config du compute (onglet *Advanced* → *Init scripts*), stockés en workspace files ou volumes.
- **Global** : définis par un admin, exécutés sur tous les computes du workspace.
- Les événements `INIT_SCRIPTS_STARTED` / `INIT_SCRIPTS_FINISHED` apparaissent dans l'event log ; dans le détail, les scripts globaux sont sous la clé `"global"`, les cluster-scoped sous `"cluster"`. Un seul nœud représente tous les nœuds dans l'event log.
- **Logs** :
  - avec log delivery : `<cluster-log-path>/<cluster-id>/init_scripts/<cluster-id>_<container-ip>/` ;
  - sans log delivery : en local sur le nœud, dans `/databricks/init_scripts` (lisible depuis un notebook **seulement si** le cluster tourne) ;
  - fichiers : `<timestamp>_<log-id>_<script>.sh.stdout.log` et `.sh.stderr.log`.
- Configurer la log delivery : compute → **Configuration** → **Advanced** → **Logging** (API : `cluster_log_conf`). Les logs des workers et du driver sont livrés au même endroit.
- ⚠️ Pour un cluster qui **ne démarre pas**, seule la log delivery configurée **avant** l'échec permet de lire les logs.
- Sécurité : un utilisateur qui active la log delivery peut lire stdout/stderr des scripts globaux. Ne rien afficher de sensible.
- **Serverless** : pas d'init scripts compute-scoped ; on utilise un base environment ou les dépendances du notebook.

## Démarrage lent (pas un échec)
| Phase | Classique | Serverless |
|---|---|---|
| Attente du compute | VM lentes, quota, capacité | Mode *standard* : démarrage typique **4 à 6 min** ; mode *performance optimized* plus rapide |
| Installation des librairies | Gros environnement, init scripts | Environnement non mis en cache, beaucoup de packages, PyPI privé lent |
| Remèdes | Pools avec idle auto-termination, regrouper les tâches dans un job, flexible node types | Moins de packages, base environment |

## Librairies et conflits
### Les quatre portées
| Portée | Comment | Points clés |
|---|---|---|
| **Compute-scoped** | Onglet **Libraries** du cluster → *Install new* (workspace files, volumes, chemin/S3, PyPI, Maven, CRAN) | Pour tous les notebooks et jobs du cluster. Un notebook déjà attaché doit ouvrir une **nouvelle session**. Échec si l'install dure plus de **2 h** |
| **Notebook-scoped** | `%pip install pkg==x.y` | Ce notebook (et ses jobs) seulement ; les autres notebooks du cluster ne sont pas affectés. **Ne persiste pas** entre sessions ni après détachement |
| **Serverless** | Panneau **Environment** (dépendances, base environment, version d'environnement) ou `%pip` | Pas de librairies de compute, pas d'init scripts, pas de JAR en notebook, pas de coordonnées Maven |
| **Tâche de job** | *Dependent libraries* (classique) ou environment de la tâche (serverless) | Versions **épinglées** pour la reproductibilité |

### `%pip` et `restartPython`
```python
# Cellule 1 : toujours en tête du notebook
%pip install requests==2.31.0 pandas==2.2.2
```
```python
# Cellule 2 : seule dans sa cellule
dbutils.library.restartPython()
```
```python
# Cellule 3 : imports après le redémarrage
import requests, pandas as pd
print(requests.__version__, pd.__version__)
```
- `%pip` **ne redémarre pas** Python : un module **déjà importé** garde l'ancienne version en mémoire.
- `restartPython()` **efface l'état Python** (variables, imports) : d'où l'installation en tête de notebook.
- Redémarrer après : épinglage ou version custom d'un package livré avec le DBR, mise à jour avec `%pip`, `requirements.txt`, librairie qui change les versions de dépendances du DBR.
- Fichier de dépendances :
```python
%pip install -r /Volumes/main/config/libs/requirements.txt
%pip freeze > /Volumes/main/config/libs/requirements_lock.txt   # le dossier doit exister
```
- PyPI privé : `--index-url`, avec un jeton lu via `dbutils.secrets.get`.
- Désinstaller : `%pip uninstall -y pkg`. On **ne peut pas** désinstaller une librairie livrée avec le DBR ni une librairie de cluster ; si on a installé une autre version, l'uninstall revient à la version par défaut.
- Toucher à des paquets cœur (IPython…) peut casser le notebook : nouvelle session ou redémarrage du cluster.
- DBR 11.3 LTS+ : `%pip`, `%sh pip` et `!pip` installent tous en notebook-scoped (préférer `%pip`).
- Serverless : un package **non épinglé** peut se résoudre différemment selon la version d'environnement serverless.

### Librairies de cluster : statuts et maintenance
- L'onglet Libraries affiche nom, version, type, **statut**, source. Une librairie en échec a un bouton **Diagnose error** (diagnostic assisté par Genie Code).
- Désinstaller : statut **Uninstall pending restart**, effectif après **Restart**.
- Mettre à jour : désinstaller l'ancienne, installer la nouvelle (un `requirements.txt` peut simplement être réinstallé).
- Compute sous **policy** qui fixe les librairies : on ne peut pas en installer ou en retirer, c'est l'admin qui gère.
- Compute dédié avec identité assignée : il faut **CAN MANAGE** sur le compute (erreurs *Single-user check failed*).
- Les librairies depuis le **DBFS root** sont dépréciées (désactivées par défaut à partir du DBR 15.1) : préférer workspace files ou volumes.
- Job : un échec d'installation donne le `termination_code` **`LIBRARY_INSTALLATION_ERROR`** (system tables).

### Symptômes, causes, remèdes
| Symptôme | Cause probable | Remède |
|---|---|---|
| `ModuleNotFoundError` | Librairie non installée dans cette session, installée sur un autre notebook, session redémarrée | `%pip` en tête, environment serverless, librairie de tâche |
| Ancienne version après `%pip` | Module déjà importé | `dbutils.library.restartPython()` puis réimporter |
| `ImportError` / `AttributeError` | API changée entre versions, conflit avec la version du DBR | Épingler une version compatible, aligner le DBR |
| *ResolutionImpossible* / *conflicting dependencies* | Deux exigences incompatibles (ex. `requests==2.28.2` exige `urllib3<1.27`) | Choisir des versions compatibles |
| Statut *Failed* dans Libraries | Paquet introuvable, réseau, droits | **Diagnose error**, vérifier la source |
| Une fonction du DBR casse après install | Version écrasée d'une dépendance du runtime | Revenir à la version du DBR (`%pip uninstall -y`) |

## Driver logs
- Onglet **Driver logs** du compute : trois sorties, **standard output** (`print`, stdout), **standard error** (stack traces Python), **Log4j** (logs JVM et Spark, GC). Clic sur un fichier pour le télécharger.
- Les logs des **workers** passent par la Spark UI (onglet Executors → stdout/stderr).
- Pour garder les logs après la suppression du cluster (un cluster terminé est supprimé **30 jours** après, sauf s'il est épinglé), configurer la **log delivery**.
- Serverless : pas de logs Spark ; seulement les logs applicatifs côté client.

## OOM du driver
**Messages typiques** :
- *The spark driver has stopped unexpectedly and is restarting.*
- Driver injoignable, `DRIVER_NOT_RESPONDING` dans l'event log, gros temps de GC dans le log4j (*paused the JVM process … because of GC*).
- *Total size of serialized results … is bigger than spark.driver.maxResultSize* (trop de données renvoyées au driver).

**Causes** : `collect()`, `toPandas()`, `display` énorme, **broadcast trop gros** (la table est d'abord matérialisée sur le driver), boucle Python sur les lignes, beaucoup d'objets lourds créés en même temps.

**Remèdes** :
```python
# ❌ Rapatrie 300 M de lignes sur le driver
ids = [r.id for r in spark.table("main.silver.orders").collect()]
result = df.filter(F.col("id").isin(ids))

# ✅ Reste distribué
orders = spark.table("main.silver.orders").select("id")
result = df.join(orders, "id", "left_semi")

# ❌ toPandas sur une grosse table
pdf = spark.table("main.silver.orders").toPandas()

# ✅ Agréger ou limiter avant, ou écrire en table
pdf = spark.table("main.silver.orders").groupBy("country").count().toPandas()
```
- Baisser le seuil de broadcast ou retirer un hint `BROADCAST` sur une grosse table (`spark.sql.autoBroadcastJoinThreshold = -1` désactive le broadcast automatique statique).
- **Driver plus gros** si le traitement doit vraiment se faire sur le driver.
- Nuance (KB Databricks) : si la cause est le **GC** du driver, augmenter la mémoire ne suffit pas ; il faut réduire les objets en mémoire en même temps et répartir le travail.
- ❌ **Ajouter des workers** : ne change pas la mémoire du driver.
- ❌ Monter `spark.sql.shuffle.partitions` : concerne les executors.

## OOM des executors
**Messages typiques** : `ExecutorLostFailure (executor 4 exited caused by one of the running tasks)` avec *Remote RPC client disassociated* ; *Likely due to containers exceeding thresholds, or network issues* ; tâches relancées, executors retirés (rouge dans la jobs timeline). Ces messages sont génériques : d'autres causes sont possibles.

| Cause | Remède |
|---|---|
| Trop peu de partitions de shuffle | `spark.sql.shuffle.partitions = auto` |
| Broadcast trop gros | Vérifier les hints, le seuil de broadcast à l'exécution |
| **UDF** qui charge la partition entière | Fonctions natives, ou `repartition` avant l'UDF |
| Fenêtre sans `PARTITION BY` | Ajouter `PARTITION BY` |
| **Skew** | Summary Metrics ; jointure : AQE skew join ; agrégation : salting |
| État de streaming | State store **RocksDB**, limiter sa mémoire |

**Vérifier que c'est la mémoire** : **doubler la mémoire par cœur** à nombre de cœurs égal (ex. 4 cœurs/16 Go → 4 cœurs/32 Go). Si l'échec recule ou disparaît, c'est la mémoire. « *The ratio of memory to cores matters, not the total memory.* »

**Avant d'accuser la mémoire** : chercher dans l'event log une perte de nœuds (`NODES_LOST`, spot récupéré, `SPOT_INSTANCE_TERMINATION`) ou un downscaling d'autoscaling.

## Spill ou OOM ?
| | Spill | OOM |
|---|---|---|
| Effet | Lent, mais le run passe | Tâche, executor ou driver qui tombe |
| Où | Colonnes Spill du stage, `DATA_SPILL` | Event log, driver logs, `ExecutorLostFailure` |
| Premier remède | Plus de partitions | Selon le côté : rester distribué (driver), partitions/skew/mémoire par cœur (executor) |

## Limites du serverless utiles au dépannage
- Pas de **Spark UI**, pas de **logs Spark**, pas d'**event log** du compute.
- Pas de librairies compute-scoped, d'init scripts compute-scoped, de variables d'environnement compute-scoped, de **JAR** en notebook, de coordonnées **Maven**.
- `%pip` à refaire à chaque nouvelle session ; librairies de tâche notebook non supportées (on utilise le notebook-scoped ou l'environment).
- Pas de **compute policies**, d'**instance pools**, de conteneurs custom.
- **R** non supporté ; Scala non supporté en notebook ; **API RDD** non supportées (Spark Connect).
- Seules 6 confs Spark modifiables (dont `spark.sql.shuffle.partitions`).
- Sandbox des UDF PySpark : **1 Gio** de mémoire, non configurable.
- Durée max d'exécution : **7 jours**. Par défaut, pas de timeout d'exécution de requête pour les jobs serverless (`spark.databricks.execution.timeout` pour en fixer un).
- `CACHE TABLE`, `df.checkpoint()`, `spark.catalog.cacheTable()` lèvent une exception ; `df.cache()` seulement en environnement v5+ avec la preview activée.
- Streaming : `Trigger.AvailableNow()` (ou `Once`, déprécié) ; `ProcessingTime` et `Continuous` lèvent `INFINITE_STREAMING_TRIGGER_NOT_SUPPORTED`.

## Tableaux de comparaison / de décision
| Symptôme | Où regarder | Cause | Fix |
|---|---|---|---|
| Cluster *Terminated* au démarrage | **Event log** | Quota, capacité, init script, réseau | Selon le code |
| `INIT_SCRIPT_FAILURE` | Logs `init_scripts` | Script en erreur, chemin, droits | Corriger le script |
| `*_QUOTA_EXCEEDED` | Event log | Quota du compte cloud | Hausse de quota |
| `*_INSUFFICIENT_INSTANCE_CAPACITY_*` | Event log | Pas de machines dans la zone | Autre zone/type, on-demand |
| `ModuleNotFoundError` après `%pip` | Sortie de cellule | Pas de restart, mauvais ordre | `%pip` en tête + `restartPython()` |
| *ResolutionImpossible* | Sortie de `%pip` | Dépendances incompatibles | Versions compatibles, épinglées |
| Driver redémarre | Driver logs, event log | `collect` / `toPandas` / broadcast | Rester distribué, driver plus gros |
| `ExecutorLostFailure` | Spark UI, event log | Skew, partitions, UDF | `auto`, salting, natif, mémoire/cœur |
| Tâches perdues sans OOM | Event log `NODES_LOST` | Spot récupéré | On-demand, retries |
| Options de création grisées | Formulaire de compute | Policy, droits | Policy adaptée, droits |

| Besoin de librairie | Où l'installer |
|---|---|
| Un notebook, test rapide | `%pip` en tête + `restartPython()` |
| Tous les notebooks d'un cluster partagé | Library compute-scoped |
| Notebook ou job serverless | Panneau **Environment** |
| Tâche de job en production | Dependent libraries / environment, versions épinglées |
| Paquet système (apt) au démarrage | Init script (pas en serverless) |

## Pièges d'examen
- Chercher la cause d'un échec de démarrage dans la Spark UI : c'est l'**event log**.
- Confondre **auto-termination** (inactivité) et échec de démarrage.
- Demander une hausse de quota pour un `INIT_SCRIPT_FAILURE`, ou agrandir le driver.
- Confondre **capacité** (zone du fournisseur) et **quota** (compte cloud).
- Oublier de configurer la **log delivery** avant de devoir lire les logs d'un script qui empêche le démarrage.
- Faire `%pip install` au milieu du notebook sans `restartPython()`.
- Redémarrer un cluster partagé pour un problème de librairie d'un seul notebook.
- Croire pouvoir désinstaller une librairie du DBR avec `%pip uninstall`.
- Installer une librairie de cluster ou un init script sur **serverless**.
- Ajouter des workers pour un OOM du **driver**.
- Confondre spill (lent) et OOM (échec).
- Accuser la mémoire alors que l'event log montre des nœuds spot perdus.
- Augmenter la mémoire totale sans changer le ratio **mémoire par cœur**.

## Questions flash
1. Où trouve-t-on le code de terminaison d'un cluster, et combien de temps est-il conservé ?
<details><summary>Réponse</summary>

Dans l'onglet **Event log** du compute ; 60 jours.
</details>

2. Différence entre `AWS_INSUFFICIENT_INSTANCE_CAPACITY_FAILURE` et `AWS_RESOURCE_QUOTA_EXCEEDED` ?
<details><summary>Réponse</summary>

Capacité : le fournisseur manque de machines de ce type dans la zone (changer de zone/type, on-demand). Quota : limite du compte cloud atteinte (demander une hausse).
</details>

3. Où sont écrits les logs d'init script avec la log delivery ?
<details><summary>Réponse</summary>

`<cluster-log-path>/<cluster-id>/init_scripts/`, fichiers `…sh.stdout.log` et `…sh.stderr.log`.
</details>

4. Pourquoi `pd.__version__` affiche-t-il l'ancienne version après un `%pip install` ?
<details><summary>Réponse</summary>

Pandas était déjà importé et `%pip` ne redémarre pas Python : il faut `dbutils.library.restartPython()` (et mettre les `%pip` en tête).
</details>

5. Une librairie `%pip` survit-elle à un détachement du notebook ?
<details><summary>Réponse</summary>

Non : les librairies notebook-scoped ne persistent pas entre sessions.
</details>

6. Comment installer une librairie sur un notebook serverless ?
<details><summary>Réponse</summary>

Panneau **Environment** (dépendances) ou `%pip` ; pas de librairies de compute ni d'init scripts.
</details>

7. Trois causes d'OOM du driver ?
<details><summary>Réponse</summary>

`collect()`, `toPandas()`, broadcast trop gros (aussi `display` énorme, boucles Python sur les lignes).
</details>

8. Message typique d'un OOM d'executor ?
<details><summary>Réponse</summary>

`ExecutorLostFailure … exited caused by one of the running tasks`, *Remote RPC client disassociated*.
</details>

9. Quel test la doc propose-t-elle pour confirmer un problème de mémoire d'executor ?
<details><summary>Réponse</summary>

Doubler la mémoire par cœur à nombre de cœurs égal ; si l'échec recule ou disparaît, c'est la mémoire.
</details>

10. Quels sont les trois fichiers de l'onglet Driver logs ?
<details><summary>Réponse</summary>

Standard output, standard error, Log4j.
</details>

## Sources
- https://docs.databricks.com/aws/en/compute/troubleshooting/cluster-error-codes — codes de terminaison, paramètres, logs d'init script
- https://docs.databricks.com/aws/en/compute/troubleshooting/ — démarrage, réseau mal configuré, Diagnose error
- https://docs.databricks.com/aws/en/compute/clusters-manage — event log (60 jours, export), driver logs, log delivery, 30 jours après terminaison
- https://docs.databricks.com/api/clusters/v2/list-events — types d'événements du compute
- https://docs.databricks.com/aws/en/init-scripts/logs — logs et événements des init scripts
- https://docs.databricks.com/aws/en/libraries/notebooks-python-libraries — `%pip`, portée, désinstallation, requirements
- https://docs.databricks.com/aws/en/libraries/restart-python-process — `dbutils.library.restartPython()`
- https://docs.databricks.com/aws/en/libraries/cluster-libraries — librairies de cluster, statuts, 2 h, policies
- https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/spark-memory-issues — OOM des executors, test mémoire par cœur
- https://docs.databricks.com/aws/en/jobs/diagnose-job-performance — attente du compute, installation des librairies, serverless 4–6 min
- https://docs.databricks.com/aws/en/compute/serverless/limitations — limites du serverless
- https://docs.databricks.com/aws/en/admin/system-tables/jobs — `LIBRARY_INSTALLATION_ERROR`
- https://kb.databricks.com/cloud/apache-spark-driver-failing-with-unexpected-stop-and-restart-message — driver qui redémarre (GC)
