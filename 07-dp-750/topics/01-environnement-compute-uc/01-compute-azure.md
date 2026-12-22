# Choisir et régler le compute sur Azure — DP-750
> Fiche détaillée du sujet « Compute » de [01 — Environnement Azure Databricks](../01-environnement-compute-uc.md). Objectif(s) officiel(s) : **Choose an appropriate compute type, including job compute, serverless, warehouse, classic compute, and shared compute** ; **Configure compute performance settings, including CPU, node count, autoscaling, termination, node type, cluster size, and pooling** ; **Configure compute feature settings, including Photon acceleration, Azure Databricks runtime/Spark version, and machine learning**.

## L'essentiel en 5 lignes
- Principe : serverless d'abord ; le compute classique seulement si l'énoncé exige une VM précise, un init script, du GPU, du R ou des RDD.
- « Shared compute » dans le programme = mode d'accès **Standard** (ex-Shared) et policy **Shared Compute** ; « warehouse » = **SQL warehouse**.
- Sur Azure, un nœud est une **VM Azure** (familles D, E, F, L, NC…) : le type de nœud fixe CPU, RAM et disque local.
- Coût : **spot** Azure (driver toujours on-demand), **auto termination** de 10 à 43 200 min, **pools** sans DBU à l'arrêt mais VM facturées par Azure.
- Fonctionnalités : **Photon** coché par défaut (DBR 9.1 LTS+), runtime **LTS** pour les jobs, runtime **ML** seulement pour GPU, ML distribué ou AutoML.

## Le vocabulaire Microsoft du programme
Le guide d'étude utilise des mots qui ne sont pas exactement ceux de l'interface. La correspondance :

| Mot du programme | Nom dans Azure Databricks | Ce que c'est |
|---|---|---|
| *job compute* | Job compute (classique) | Cluster créé pour un run de job, détruit à la fin, tarif DBU plus bas que l'all-purpose |
| *serverless* | Serverless compute (notebooks, jobs, pipelines) | Compute géré par Databricks, démarrage en secondes, aucune VM dans ton abonnement |
| *warehouse* | **SQL warehouse** (serverless, pro, classic) | Compute SQL : éditeur SQL, dashboards, Genie, outils BI, tâches SQL |
| *classic compute* | All-purpose ou job compute | VM dans **ton** abonnement Azure (groupe de ressources managé du workspace) |
| *shared compute* | Mode d'accès **Standard** (ex-*Shared*) ; policy par défaut **Shared Compute** | Compute partagé par plusieurs utilisateurs, isolés par Lakeguard |

- La policy **Shared Compute** crée de l'all-purpose multi-nœuds en mode **Standard**, sur le dernier runtime LTS. Par défaut, seuls les workspace admins y ont accès.
- Les trois autres policies par défaut : **Personal Compute** (dedicated, mono-nœud, accessible à tous par défaut), **Power User Compute** (dedicated, runtime ML), **Job Compute** (job compute, dernier LTS).
- Les policies exigent le plan **Premium**. Sur Azure, le niveau Standard est en fin de vie : plus de création depuis le 1er avril 2026, migration automatique vers Premium à partir du 1er octobre 2026.

## Choisir le type de compute

| Besoin dans l'énoncé | Type | Pourquoi |
|---|---|---|
| ETL planifié sans contrainte d'infrastructure | **Serverless jobs** | Rien à dimensionner, pas d'idle facturé, compute par défaut des nouveaux jobs |
| ETL planifié avec init script, VM précise, GPU, Maven, R | **Job compute** classique | Le serverless n'offre ni choix de VM ni init scripts |
| Analystes, SQL ad hoc, Power BI, dashboards | **SQL warehouse** serverless | Démarrage en secondes, Photon et montée en concurrence automatique |
| Région sans serverless, ou accès réseau privé à des bases internes | **SQL warehouse pro** | Tourne dans ton réseau Azure (VNet du workspace) |
| Équipe de data engineers qui développe ensemble | **Serverless notebooks** ou all-purpose **Standard** | Partage du compute avec isolation des utilisateurs |
| Data scientist avec GPU, R ou RDD | All-purpose **Dedicated** + runtime ML | Le mode Standard refuse R, RDD, GPU et runtime ML |
| Tâche SQL ou dbt dans un job | **SQL warehouse** (serverless ou pro) | Une tâche SQL tourne sur un warehouse |
| Job de production sur un all-purpose | Mauvais choix | Tarif DBU le plus élevé, compute partagé avec des humains, coût mal attribué |

Détail des offres, des modes d'accès et des warehouses : [DE Associate — Compute](../../../01-databricks-de-associate/topics/01-platform/04-compute.md). Performance mode et auto-optimisation serverless : [DE Pro — Compute](../../../02-databricks-de-professional/topics/01-code-python-sql/07-compute.md).

## Régler les performances d'un compute classique sur Azure

### CPU, RAM et type de nœud
- Un compute classique = **1 driver** + **0 à N workers**. Azure Databricks lance **un executor par worker** : « worker » et « executor » sont donc synonymes.
- Le **worker type** est une taille de VM Azure. La famille dépend de la charge :

| Famille Azure (exemples) | Profil | Usage typique dans un énoncé |
|---|---|---|
| D / Ds (usage général) | CPU et RAM équilibrés | ETL standard |
| E / Es (mémoire) | Beaucoup de RAM par cœur | Jointures larges, gros shuffles, spill sur disque |
| F / Fs (calcul) | Beaucoup de CPU par Go | Transformations CPU, peu de shuffle |
| L / Ls (stockage) | Disques NVMe locaux | **Disk cache**, lectures répétées des mêmes données (analyse, ML) |
| NC / ND (GPU) | GPU NVIDIA | Deep learning ; runtime ML, mode Dedicated |
| DC / EC (confidential computing) | Chiffrement en cours d'utilisation | Secteurs régulés ; indisponibles avec le compliance security profile |

- Le **driver type** vaut par défaut le worker type. On le grossit seulement si le code ramène beaucoup de données sur le driver (`collect()`, `toPandas()`).
- La taille totale se raisonne en **cœurs d'executors** (parallélisme), **mémoire d'executors** (avant spill) et **stockage local** (spill et cache). Deux workers de 16 cœurs et 128 Go = huit workers de 4 cœurs et 32 Go en capacité.
- Recommandation officielle : pour un ETL complexe (jointures, unions), **moins de workers plus gros** pour limiter le shuffle ; pour un ETL simple, des VM plus petites et moins chères.
- **Flexible node types** (si activé dans le workspace) : repli automatique vers un type de VM compatible quand le type demandé manque de capacité.
- **Azure capacity reservation group** : réserve de la capacité Azure pour un type de VM (GPU notamment). Champ `azure_attributes.capacity_reservation_group`, **API seulement**, VM **on-demand** seulement, workspace en **VNet injection** obligatoire.

### Nombre de nœuds et taille du cluster
- **Single node** : driver seul, Spark en local, un thread d'executor par cœur moins un. Pour les petits volumes et le ML mono-machine. **Non convertible** en multi-nœuds, pas de GPU scheduling.
- **Multi node** : un compute multi-nœuds ne descend jamais à 0 worker. Sans worker, les commandes Spark échouent.
- **Taille fixe** : champ *Workers*. **Autoscaling** : champs *Min* et *Max*.

### Autoscaling

| | Optimized autoscaling (plan **Premium**) | Standard autoscaling (plan Standard, en fin de vie) |
|---|---|---|
| Montée | De min à max en **2 étapes** au plus | Ajoute 8 nœuds, puis croissance exponentielle |
| Descente | Même si le compute n'est pas idle (état des fichiers de shuffle) ; en pourcentage des nœuds | Quand 90 % des nœuds sont inactifs depuis 10 min et le compute idle depuis 30 s |
| Délai de sous-utilisation | **40 s** (job compute) / **150 s** (all-purpose) | — |

- `spark.databricks.aggressiveWindowDownS` règle la fréquence des décisions de descente (600 s au plus).
- Ne jamais activer `spark.dynamicAllocation.enabled` avec l'autoscaling Databricks : décisions concurrentes, erreurs `NODES_LOST`.
- Pas d'autoscaling pour `spark-submit`. Pour du Structured Streaming, la descente est limitée : la doc recommande les pipelines Lakeflow (enhanced autoscaling).
- Reconfigurer un compute fixe en autoscaling 5–10 : 6 nœuds restent à 6, 12 passent à 10, 3 passent à 5.

### Arrêt automatique (*termination*)
- Champ *Terminate after N minutes of inactivity* ; API `autotermination_minutes`. Plage **10 à 43 200 min** (30 jours) ; `0` ou case décochée = pas d'arrêt automatique.
- Inactif = plus aucune commande, job Spark, Structured Streaming, appel JDBC ni activité du web terminal. Les DStreams ne comptent pas comme activité.
- Pendant la période d'inactivité, DBU **et** VM Azure continuent d'être facturés.
- Terminé n'est pas supprimé : la configuration reste 30 jours, puis suppression définitive, sauf si un admin **épingle** le compute (100 au plus).
- Un job planifié ou une connexion JDBC/ODBC sur un all-purpose terminé le **redémarre** (*autostart*).
- Ne pas confondre avec l'**auto stop** d'un SQL warehouse ni avec le **timeout** d'une tâche de job.

### Spot Azure
- Case *Spot instances* : le **premier nœud (le driver) reste on-demand**, les suivants sont des VM Spot Azure.
- En cas d'éviction, Databricks cherche d'autres VM spot, puis se replie sur de l'on-demand (seulement pour des VM spot déjà acquises et en marche).
- Par API, bloc `azure_attributes` :

```json
{
  "spark_version": "<dernier LTS>",
  "node_type_id": "Standard_D4ds_v5",
  "autoscale": {"min_workers": 2, "max_workers": 8},
  "autotermination_minutes": 30,
  "data_security_mode": "DATA_SECURITY_MODE_STANDARD",
  "runtime_engine": "PHOTON",
  "azure_attributes": {
    "first_on_demand": 1,
    "availability": "SPOT_WITH_FALLBACK_AZURE",
    "spot_bid_max_price": -1
  },
  "custom_tags": {"cost_center": "finance", "env": "prod"}
}
```

- `availability` : `ON_DEMAND_AZURE`, `SPOT_AZURE` ou `SPOT_WITH_FALLBACK_AZURE`. `first_on_demand = 1` garde le driver on-demand. `spot_bid_max_price = -1` : pas d'éviction pour une raison de prix, seulement de capacité.
- **Décommissionnement** (`spark.decommission.enabled true`, plus la migration des blocs de shuffle) : Spark profite du préavis d'éviction pour déplacer les données ; best effort.
- Spot pour les charges tolérantes à la latence ; on-demand pour un SLA serré.

### Pools (*pooling*)
- Un **pool** garde des VM **idle prêtes** : démarrage et autoscaling plus rapides. Une VM libérée retourne au pool.
- **Facturation** : **aucun DBU** pour une VM idle du pool, mais **Azure facture la VM**.
- Réglages : **minimum idle instances** (jamais arrêtées), **maximum capacity** (idle + utilisées ; dépassement → `INSTANCE_POOL_MAX_CAPACITY_FAILURE`), **idle instance auto termination** (au-delà du minimum), **type de VM unique et non modifiable**, **runtime préchargé** (sinon téléchargé à la demande).
- Spot dans un pool : pool **all-spot** (driver compris, sans repli on-demand) ou **spot with fallback**. Driver : ne jamais utiliser un pool spot, choisir un driver on-demand.
- Autoscaling avec pool : taille demandée ≤ minimum idle (sinon pas de gain), max workers ≤ maximum capacity (sinon échec).
- Tags : trois tags par défaut (`Vendor`, `DatabricksInstancePoolId`, `DatabricksInstancePoolCreatorId`) et jusqu'à **41** tags personnalisés. Les tags d'un compute issu d'un pool ne vont **que** dans les rapports DBU, pas sur les VM Azure.
- Créer un pool : entitlement **Allow pool creation** (admins par défaut). Permissions : CAN ATTACH TO, CAN MANAGE.
- La doc recommande désormais le **serverless** plutôt que les pools quand la charge le permet ; le serverless n'utilise pas de pools.

### Autres réglages utiles à l'examen
- **Autoscaling local storage** : activé d'office sur Azure ; Databricks ajoute des disques managés jusqu'à **5 To** par VM.
- **Local disk encryption** (Public Preview, API seulement : `enable_local_disk_encryption`) : chiffre le shuffle sur disque local, avec un coût en performance.
- **Tags** : propagés aux VM, aux disques et aux logs d'usage, d'où la répartition des coûts par `cost_center` (Cost Management côté Azure, `system.billing.usage` côté Databricks).
- **Compute log delivery** : vers un **volume UC** (recommandé) ou DBFS (legacy) ; livraison toutes les 5 minutes.
- **Secret dans une Spark conf** : `spark.password {{secrets/<scope>/<clé>}}`.

## Régler les fonctionnalités : Photon, runtime, machine learning

### Photon
- Case *Use Photon Acceleration*, **cochée par défaut** sur DBR 9.1 LTS+. Par API (Clusters, Jobs), il faut le demander **explicitement** : `runtime_engine = "PHOTON"`.
- Non supporté : UDF, API RDD et Dataset, streaming **stateful** (Photon ne gère que le streaming stateless) ; fallback transparent vers Spark.
- Toujours actif sur serverless et SQL warehouses.
- Gain maximal : SQL et DataFrames avec jointures, agrégations, scans de grosses tables, tables larges. Gain faible : ETL simple, requêtes de moins de 2 secondes, UDF Python (fallback vers Spark).
- Sur le compute classique, une VM Photon consomme des DBU à un **taux plus élevé** : on le compense par une durée plus courte.

### Runtime Databricks (version de Spark)
- Chaque runtime embarque une version d'Apache Spark, choisie dans *Databricks Runtime Version*.
- Recommandations : **dernière version** pour l'all-purpose ; **LTS** pour les jobs de production ; **ML** seulement si GPU, ML distribué ou AutoML (le runtime ML installe beaucoup de bibliothèques qui peuvent entrer en conflit avec les tiennes).
- Le **mode d'accès Auto** (défaut) résout en **Standard**, sauf runtime **ML**, VM **GPU** ou runtime **< 14.3** : il choisit alors **Dedicated**.
- Le passthrough d'identifiants (legacy) n'est plus supporté en DBR 20+. Par API, `single_user_name` sans `data_security_mode` donne du passthrough, donc une erreur en DBR 20+ : toujours préciser `DATA_SECURITY_MODE_DEDICATED` ou `_STANDARD`.

### Machine learning
- *Machine learning* dans le programme = runtime **Databricks Runtime ML**, éventuellement sur des VM **GPU**, en mode **Dedicated**.
- La policy **Power User Compute** l'impose : dedicated, dernière version du runtime ML (pas la dernière LTS ML).
- Pour expérimenter : **single node** avec une grosse VM (policy Personal Compute), puis quelques workers si besoin.

## Tableaux de comparaison / de décision

| Symptôme ou contrainte | Réglage à proposer |
|---|---|
| Démarrage de cluster trop lent pour des jobs courts | Serverless ; sinon **pool** avec minimum idle |
| Facture d'idle la nuit sur un all-purpose | **Auto termination** courte |
| Spill sur disque, OOM d'executor | VM **E** (plus de RAM par cœur) ou VM plus grosses |
| Lectures répétées des mêmes données | VM **L** (disk cache) |
| Batch tolérant au retard, budget serré | **Spot** avec `SPOT_WITH_FALLBACK_AZURE`, driver on-demand |
| Quota vCPU Azure partagé entre deux équipes | Deux pools avec **maximum capacity** |
| Capacité GPU introuvable dans la région | **Capacity reservation group** (VNet injection, on-demand) |
| Charge variable dans la journée | **Autoscaling** min/max |
| Job de production qui doit rester reproductible | Runtime **LTS** fixé |

| | Pool | Serverless |
|---|---|---|
| Démarrage | Rapide si VM idle | Secondes |
| Coût à l'arrêt | VM Azure idle facturées | Rien |
| Choix de la VM | Oui, un seul type par pool | Non |
| Où tournent les VM | Ton abonnement | Compte Databricks |

## Pièges d'examen
- Croire que « shared compute » est un type de compute à part : c'est le mode d'accès **Standard** (et la policy *Shared Compute*).
- Penser qu'un pool est gratuit : pas de DBU pour les VM idle, mais Azure facture les VM.
- Mettre le driver sur un pool spot, ou supposer qu'un pool *all-spot* remplace les VM évincées par de l'on-demand.
- Ajouter des workers pour un OOM **driver** (`collect()`) : c'est le driver qu'il faut grossir.
- Activer la dynamic allocation Spark en plus de l'autoscaling Databricks.
- Choisir un runtime ML pour un ETL : bibliothèques en trop, conflits, et mode Dedicated imposé.
- Confondre auto termination (compute), auto stop (warehouse) et timeout (tâche de job).
- Proposer un capacity reservation group avec du spot, ou sur un workspace sans VNet injection.
- Chercher les tags d'un compute issu d'un pool sur les VM Azure : ils ne vont que dans les rapports DBU.
- Convertir un single node en multi-nœuds : impossible, il faut recréer le compute.

## Questions flash
1. À quoi correspond « shared compute » dans le programme DP-750 ?
<details><summary>Réponse</summary>

Au mode d'accès **Standard** (ex-Shared), utilisé notamment par la policy par défaut **Shared Compute** (all-purpose multi-nœuds, dernier LTS).
</details>

2. Plage de l'arrêt automatique d'un compute classique ?
<details><summary>Réponse</summary>

10 à 43 200 minutes ; 0 (ou case décochée) le désactive.
</details>

3. Avec la case *Spot instances*, quel nœud reste on-demand ?
<details><summary>Réponse</summary>

Le premier, c'est-à-dire le driver ; les workers sont des VM Spot Azure.
</details>

4. Que signifie `spot_bid_max_price = -1` ?
<details><summary>Réponse</summary>

Pas d'éviction liée au prix : la VM spot n'est évincée que faute de capacité.
</details>

5. Que paie-t-on pour 10 VM idle dans un pool toute la nuit ?
<details><summary>Réponse</summary>

Les VM à Azure ; aucun DBU.
</details>

6. Quelle erreur apparaît si un cluster dépasse la capacité maximale de son pool ?
<details><summary>Réponse</summary>

`INSTANCE_POOL_MAX_CAPACITY_FAILURE`.
</details>

7. En optimized autoscaling, après combien de temps de sous-utilisation un job compute descend-il ? Et un all-purpose ?
<details><summary>Réponse</summary>

40 secondes pour un job compute, 150 secondes pour un all-purpose.
</details>

8. Quel mode d'accès choisit Auto avec un runtime ML ?
<details><summary>Réponse</summary>

Dedicated (comme avec une VM GPU ou un runtime inférieur à 14.3) ; Standard sinon.
</details>

9. Quelle famille de VM Azure pour des lectures répétées avec disk cache ?
<details><summary>Réponse</summary>

Une VM optimisée stockage (série L), avec disques locaux.
</details>

10. Quelles conditions pour lancer un cluster sur un Azure capacity reservation group ?
<details><summary>Réponse</summary>

Champ `azure_attributes.capacity_reservation_group` (API ou SDK), VM on-demand, workspace en VNet injection, droits RBAC accordés à l'application `databricks-login-prod` sur le groupe.
</details>

## Points non confirmés
- `Standard_D4ds_v5` est un exemple de taille de VM Azure, pas une valeur par défaut documentée.
- La valeur par défaut de l'arrêt automatique dans le formulaire actuel n'est pas indiquée sur la page de référence (à vérifier dans l'interface).

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/compute/configure — performance (runtime, Photon, worker et driver type, single node, autoscaling optimisé et standard, 40 s / 150 s), spot Azure, auto termination, capacity reservation group, autoscaling local storage 5 To, local disk encryption, mode d'accès Auto, passthrough et DBR 20
- https://learn.microsoft.com/en-us/azure/databricks/compute/clusters-manage — 10 à 43 200 min, activité, 30 jours, épinglage (100), autostart, décommissionnement spot
- https://learn.microsoft.com/en-us/azure/databricks/compute/pool-index — pools : facturation idle, création, permissions, suppression, recommandation serverless
- https://learn.microsoft.com/en-us/azure/databricks/compute/pools — minimum idle, maximum capacity, type unique, runtime préchargé, tags (3 + 41), pools spot
- https://learn.microsoft.com/en-us/azure/databricks/compute/cluster-config-best-practices — taille (cœurs, mémoire, stockage), exemples par charge, runtime LTS et ML, éviter init scripts et dynamic allocation
- https://learn.microsoft.com/en-us/azure/databricks/admin/clusters/policy-families — policies Personal, Shared, Power User et Job Compute
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/standard-tier — fin de vie du niveau Standard (1er avril et 1er octobre 2026)
- https://databricks-sdk-py.readthedocs.io/en/latest/dbdataclasses/compute.html — `AzureAttributes` : `availability`, `first_on_demand`, `spot_bid_max_price`
