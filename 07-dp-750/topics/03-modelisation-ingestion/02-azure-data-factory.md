# Azure Data Factory avec Azure Databricks — DP-750
> Fiche détaillée du sujet « Azure Data Factory » de [03 — Modélisation et ingestion](../03-modelisation-ingestion.md). Objectif(s) officiel(s) : **Choose an appropriate data ingestion tool, including Lakeflow Connect, notebooks, and Azure Data Factory** (et le prérequis du guide : familiarité avec Azure Data Factory).

## L'essentiel en 5 lignes
- Principe : ADF **déplace et orchestre**, Databricks **transforme**. ADF dépose dans ADLS ou une table Delta, puis déclenche un notebook ou un job Databricks.
- Briques ADF : pipeline, activité, dataset, linked service, integration runtime (Azure, Self-hosted, Azure-SSIS), trigger.
- Activités Databricks : **Notebook**, **Jar**, **Python** (compute du linked service) et **Job** (`DatabricksJob`, job Lakeflow existant, serverless possible).
- Le notebook reçoit `baseParameters` (widgets) et renvoie une valeur par `dbutils.notebook.exit()`, lue avec `@activity('…').output.runOutput` (2 Mo max).
- Le connecteur **Azure Databricks Delta Lake** (Copy activity) écrit ou lit des tables Delta via un cluster interactif ; copie directe ou **staged copy** par un stockage intermédiaire.

## ADF en bref : les briques
| Brique | Rôle | Équivalent Databricks |
|---|---|---|
| **Pipeline** | Groupe logique d'activités (une unité de travail) | Job Lakeflow |
| **Activité** | Une étape : déplacement (Copy), transformation (Notebook, Job…), contrôle (If, ForEach, Lookup…) | Tâche |
| **Dataset** | Structure des données lues ou écrites | Table, volume |
| **Linked service** | « Chaîne de connexion » vers un magasin de données ou un compute | Connexion UC, compute |
| **Integration runtime (IR)** | Compute qui exécute la copie ou **dispatch** l'activité | — |
| **Trigger** | Quand le pipeline démarre (planning, fenêtre, événement) | Trigger de job |

### Les trois integration runtimes
| IR | Fait | Quand |
|---|---|---|
| **Azure IR** | Data flows, copie entre magasins cloud, dispatch des activités (dont Databricks Notebook / Jar / Python) | Sources et cibles accessibles depuis Azure (public ou managed VNet + Private Link) |
| **Self-hosted IR** | Copie entre un magasin privé (on-premises, VNet) et le cloud ; dispatch de certaines activités | Base **on-premises** derrière un pare-feu ; installé sur une machine Windows, connexions sortantes HTTP seulement |
| **Azure-SSIS IR** | Exécution de packages SSIS | Lift and shift SSIS |

- Le self-hosted IR **ne dispatch pas** les activités Databricks (elles passent par l'Azure IR) ; il sert à **copier** depuis le réseau privé.
- Scénario type d'examen : « SQL Server on-premises, pas de connectivité directe, l'entreprise utilise ADF » → Copy activity sur **self-hosted IR** vers ADLS Gen2, puis Auto Loader ou pipeline Lakeflow.

## Copier vers Delta : le connecteur Azure Databricks Delta Lake
### Capacités
| Capacité | IR |
|---|---|
| Copy activity (source et sink) | Azure IR, Self-hosted IR |
| Mapping data flow (source et sink, format Delta générique sur Azure Storage) | Azure IR |
| Lookup activity (1 000 lignes max renvoyées) | Azure IR, Self-hosted IR |

### Comment ça marche
- La Copy activity **utilise un cluster Azure Databricks** (`clusterId` d'un cluster interactif existant) pour lire ou écrire la table Delta. Si le cluster est arrêté, ADF le démarre ; pour l'aperçu des données à la conception, il doit déjà tourner.
- **Copie directe** vers Delta si la source est Blob ou ADLS Gen2, au format Parquet, texte délimité ou Avro, pointant un **dossier**, sans conversion de type ni colonnes additionnelles. Sinon : **staged copy** (`enableStaging` + `stagingSettings` vers un Blob ou ADLS Gen2 intermédiaire), qui améliore aussi le débit.
- Le cluster doit pouvoir lire le stockage source ou de staging : la page décrit une configuration Spark avec service principal (ADLS Gen2) ou clé/SAS (Blob).
- Sink : `preCopyScript` (SQL lancé avant l'écriture, par exemple un `TRUNCATE` ou `VACUUM … DRY RUN`) ; source : requête avec time travel (`VERSION AS OF`, `TIMESTAMP AS OF`).
- Authentification du linked service `AzureDatabricksDeltaLake` : **access token**, **identité managée système** ou **identité managée utilisateur** (l'identité reçoit au moins le rôle **Contributor** dans l'IAM du workspace).

```json
{
  "name": "AzureDatabricksDeltaLakeLinkedService",
  "properties": {
    "type": "AzureDatabricksDeltaLake",
    "typeProperties": {
      "domain": "https://adb-xxxxxxxxx.xx.azuredatabricks.net",
      "clusterId": "<cluster id>",
      "workspaceResourceId": "<workspace resource id>"
    }
  }
}
```

À l'examen, ce connecteur sert surtout à reconnaître le scénario « ADF écrit directement dans une table Delta ». Le design recommandé dans une plateforme Unity Catalog reste : ADF dépose les fichiers dans ADLS, puis Databricks ingère (Auto Loader, `COPY INTO`) sous la gouvernance UC.

## Lancer du code Databricks depuis ADF
### Les activités Databricks
| Activité | `type` | Ce qu'elle lance | Compute |
|---|---|---|---|
| Notebook | `DatabricksNotebook` | Un notebook (`notebookPath` absolu, commence par `/`) | Celui du linked service : nouveau job cluster, cluster interactif existant ou pool |
| Jar | `DatabricksSparkJar` | `mainClassName` d'un JAR fourni en `libraries`, `parameters` | Idem |
| Python | `DatabricksSparkPython` | `pythonFile` (chemins DBFS seulement), `parameters` | Idem |
| **Job** | `DatabricksJob` | Un **job Lakeflow existant** (`jobId`, `jobParameters`) | Celui défini dans le job ; option **Serverless** dans le linked service |

- La doc Azure Databricks (page Lakeflow Jobs) : ADF peut **orchestrer un job Azure Databricks** dans un pipeline, et sait aussi lancer nativement notebooks, scripts Python et JAR.
- L'activité **Job** n'existe pas dans Synapse ; ses `jobParameters` exigent un self-hosted IR en version 5.52.0.0 ou plus si un tel IR est utilisé.
- Préférer l'activité **Job** quand la logique a plusieurs tâches : le DAG, les retries, les notifications et le compute restent dans Lakeflow Jobs, ADF ne fait que déclencher.

### Le linked service Azure Databricks (compute)
```json
{
  "name": "AzureDatabricks_LS",
  "properties": {
    "type": "AzureDatabricks",
    "typeProperties": {
      "domain": "https://adb-xxxxxxxxx.xx.azuredatabricks.net",
      "newClusterVersion": "<runtime>",
      "newClusterNodeType": "Standard_D4ds_v5",
      "newClusterNumOfWorker": "1:4",
      "accessToken": { "type": "SecureString", "value": "<PAT>" }
    }
  }
}
```

| Propriété | Rôle |
|---|---|
| `domain` | URL du workspace |
| `accessToken` | PAT ; à remplacer de préférence par **MSI** (identité managée système de la factory) ou par une référence de secret **Key Vault** |
| `existingClusterId` | Cluster **interactif** existant ; la doc rappelle que Databricks recommande des **nouveaux** clusters pour la fiabilité |
| `instancePoolId` | Pool d'instances existant (démarrage plus rapide) |
| `newClusterVersion`, `newClusterNodeType`, `newClusterNumOfWorker` | **Job cluster** créé à chaque run ; `"1:10"` = autoscaling de 1 à 10 workers |
| `newClusterSparkConf`, `newClusterInitScripts` | Configuration Spark et init scripts (fichiers workspace recommandés) |

- « Les linked services Databricks supportent les instance pools et l'authentification par identité managée système » (doc ADF).
- Coût : un **job cluster** par activité (facturation job compute, arrêt en fin de run) est moins cher qu'un cluster interactif laissé allumé pour ADF.

### Passer des paramètres et récupérer un résultat
```json
{
  "name": "IngestOrders",
  "type": "DatabricksNotebook",
  "linkedServiceName": { "referenceName": "AzureDatabricks_LS", "type": "LinkedServiceReference" },
  "typeProperties": {
    "notebookPath": "/Workspace/Shared/ingest/orders",
    "baseParameters": { "load_date": "@{formatDateTime(pipeline().TriggerTime,'yyyy-MM-dd')}" }
  }
}
```
```python
# Dans le notebook
load_date = dbutils.widgets.get("load_date")          # baseParameters arrive en widget
n = spark.sql(f"SELECT count(*) FROM prod.bronze.orders WHERE load_date = '{load_date}'").first()[0]
dbutils.notebook.exit(str(n))                          # valeur renvoyée à ADF
```
- Côté ADF : `@{activity('IngestOrders').output.runOutput}` ; si le notebook renvoie un JSON, `…output.runOutput.PropertyName`.
- Taille maximale de la valeur renvoyée : **2 Mo**.
- Un paramètre absent de `baseParameters` prend la valeur par défaut du widget.
- `libraries` installe des bibliothèques sur le cluster du run : `jar`, `egg`, `whl`, `maven`, `pypi`, `cran`.

## Charger en incrémental avec ADF
| Motif ADF | Principe | Équivalent Databricks |
|---|---|---|
| **Watermark** | Colonne `last_modified` ou clé croissante ; on charge entre l'ancien et le nouveau watermark, stocké dans une table de contrôle (Lookup + Copy + mise à jour) | Connecteur query-based, ou JDBC incrémental en notebook |
| **Change Tracking** (SQL Server, Azure SQL) | Le moteur SQL fournit inserts, updates, deletes | Lakeflow Connect SQL Server (CT ou CDC) |
| **LastModifiedDate** sur des fichiers | ADF liste tous les fichiers et filtre par date ; lent si beaucoup de fichiers | Auto Loader (checkpoint, file events) |
| **Dossiers partitionnés par date** (`/yyyy/mm/dd/`) | Ne copie que la tranche du jour ; le plus performant côté ADF | Auto Loader ou `COPY INTO` avec `PATTERN` |

### Exemple de bout en bout : déposer puis ingérer
Le schéma recommandé par Microsoft tient en deux activités : ADF **copie** la source vers ADLS Gen2, puis lance un **job** Databricks qui ingère (Auto Loader ou `COPY INTO`) et transforme.
```json
{
  "name": "pl_orders_daily",
  "properties": {
    "activities": [
      { "name": "CopyToLanding", "type": "Copy",
        "typeProperties": { "source": { "type": "SqlServerSource" }, "sink": { "type": "ParquetSink" } } },
      { "name": "RunIngestJob", "type": "DatabricksJob",
        "dependsOn": [ { "activity": "CopyToLanding", "dependencyConditions": [ "Succeeded" ] } ],
        "linkedServiceName": { "referenceName": "AzureDatabricks_LS", "type": "LinkedServiceReference" },
        "typeProperties": { "jobId": "123456", "jobParameters": { "load_date": "@{formatDateTime(pipeline().TriggerTime,'yyyy-MM-dd')}" } } }
    ]
  }
}
```
- Les datasets (`inputs` et `outputs`) de l'activité Copy sont omis ici pour la lisibilité. La source SQL Server passe par un self-hosted IR si la base est on-premises.
- `dependsOn` avec `Succeeded` : le job ne part que si la copie a réussi.
- L'activité **Job** confie le DAG multi-tâches, les retries et le compute (dont le serverless) à Lakeflow Jobs ; ADF ne garde que la coordination.

## Orchestration : ADF ou Lakeflow Jobs ?
| Situation | Choix |
|---|---|
| Toutes les tâches sont dans Databricks (notebooks, pipelines, SQL) | **Lakeflow Jobs** (DAG, repair, notifications, file arrival trigger) |
| Le pipeline enchaîne d'autres services Azure (copie depuis on-premises, procédure stockée Azure SQL, Azure Function) | **ADF** en couche externe, qui déclenche un **job** Databricks |
| Politique d'entreprise : tout mouvement de données passe par ADF | ADF pour la copie, Databricks pour la transformation |
| Transformation lourde | **Databricks** ; pas de Mapping Data Flow pour l'ETL principal |

- La doc ADF signale **Data Factory in Microsoft Fabric** comme « next generation » d'ADF ; l'examen DP-750 parle d'**Azure Data Factory**.
- Les runs lancés par ADF apparaissent dans l'onglet **Runs** des Lakeflow Jobs (voir DE Associate, Jobs UI).
- Les conditions de dépendance entre activités ADF (succès, échec, terminé, ignoré) relèvent de la conception des pipelines (topic 05 de la DP-750).

## Tableaux de comparaison / de décision
| L'énoncé dit… | Réponse |
|---|---|
| « Base on-premises, aucune ligne réseau vers Azure Databricks, ADF en place » | Copy activity sur **self-hosted IR** → ADLS Gen2 → Auto Loader |
| « Lancer un notebook avec la date du run et brancher la suite sur son résultat » | Notebook activity + `baseParameters` ; `dbutils.notebook.exit()` ; `output.runOutput` dans un If Condition |
| « Pas de PAT dans ADF » | Linked service en **identité managée** (MSI) |
| « Exécuter un job multi-tâches existant, en serverless, depuis ADF » | Activité **Job** (`DatabricksJob`) |
| « Démarrage du cluster trop lent à chaque activité » | `instancePoolId` (pool) |
| « Copier un CSV d'un serveur SFTP vers une table Delta en une activité » | Copy activity, sink **Azure Databricks Delta Lake**, **staged copy** (le CSV ne remplit pas les conditions de la copie directe depuis un SFTP) |

## Pièges d'examen
- Mettre la transformation principale dans une Mapping Data Flow ADF alors que Databricks est là : Microsoft recommande de laisser ADF déplacer et orchestrer.
- Croire que le self-hosted IR exécute le notebook : il copie depuis le réseau privé ; l'activité Databricks est dispatchée par l'Azure IR.
- Lire le résultat d'un notebook avec `output.result` ou `output.value` : c'est **`output.runOutput`**, alimenté par `dbutils.notebook.exit()`.
- Renvoyer un gros DataFrame via `runOutput` : limite de **2 Mo** ; écrire plutôt une table et renvoyer son nom ou un compteur.
- Utiliser `existingClusterId` d'un cluster interactif pour la production : la doc recommande des job clusters (nouveaux clusters) pour la fiabilité, et c'est moins cher. Problème connu documenté : des activités Jar concurrentes sur le même cluster interactif peuvent recevoir les paramètres de la première ; la parade est un job cluster.
- Stocker le PAT en clair dans le linked service : identité managée ou référence Key Vault.
- Penser que le connecteur Delta Lake d'ADF tourne sans Databricks : il exige un **cluster** Azure Databricks.
- Croire que `notebookPath` accepte un chemin relatif : il doit être **absolu** (commencer par `/`).
- Orchestrer depuis ADF une chaîne de dix notebooks Databricks avec des Notebook activities : mieux vaut un job Lakeflow multi-tâches déclenché par l'activité **Job**.

## Questions flash
1. Quelles sont les trois sortes d'integration runtime ?
<details><summary>Réponse</summary>

Azure IR, Self-hosted IR et Azure-SSIS IR.
</details>

2. Quel IR faut-il pour copier depuis une base on-premises derrière un pare-feu ?
<details><summary>Réponse</summary>

Un **self-hosted IR** installé dans le réseau privé (Windows, connexions sortantes uniquement).
</details>

3. Comment un notebook renvoie-t-il une valeur à ADF, et comment la lire ?
<details><summary>Réponse</summary>

`dbutils.notebook.exit("valeur")` dans le notebook ; `@{activity('Nom').output.runOutput}` dans ADF (2 Mo max).
</details>

4. Comment un notebook lit-il un paramètre envoyé par ADF ?
<details><summary>Réponse</summary>

Les `baseParameters` arrivent comme widgets : `dbutils.widgets.get("nom")`.
</details>

5. Quelles options de compute offre le linked service Azure Databricks ?
<details><summary>Réponse</summary>

Nouveau job cluster (`newCluster*`), cluster interactif existant (`existingClusterId`), pool d'instances (`instancePoolId`) ; pour l'activité Job, l'option Serverless.
</details>

6. Quelles authentifications le linked service Azure Databricks Delta Lake accepte-t-il ?
<details><summary>Réponse</summary>

Access token, identité managée système, identité managée utilisateur.
</details>

7. Quand la Copy activity vers Delta a-t-elle besoin d'une staged copy ?
<details><summary>Réponse</summary>

Quand la source n'est pas Blob ou ADLS Gen2, ou pas en Parquet / texte délimité / Avro sur un dossier, ou si une conversion de type ou des colonnes additionnelles sont demandées.
</details>

8. Quelle activité ADF lance un job Lakeflow existant ?
<details><summary>Réponse</summary>

L'activité **Job** (`DatabricksJob`) avec `jobId` et `jobParameters`.
</details>

9. Quel motif incrémental ADF est le plus performant pour des fichiers ?
<details><summary>Réponse</summary>

Les dossiers ou noms de fichiers partitionnés par date (copier seulement la tranche) ; LastModifiedDate oblige à lister tous les fichiers.
</details>

10. Combien de lignes renvoie au plus une Lookup activity ?
<details><summary>Réponse</summary>

1 000 lignes (les premières si le résultat est plus grand).
</details>

## Points non confirmés
- Le support du **serverless** par l'activité **Notebook** n'est pas documenté : la doc ne l'indique que pour l'activité **Job**. À vérifier.
- Le rôle Azure exact attendu pour l'identité managée du linked service **compute** Azure Databricks (MSI) n'est pas précisé sur la page relue ; la page du connecteur Delta Lake demande au moins **Contributor** sur le workspace (à vérifier pour le linked service compute).

## Sources
- https://learn.microsoft.com/en-us/azure/data-factory/introduction — briques ADF (pipeline, activité, dataset, linked service, IR, trigger), Fabric Data Factory
- https://learn.microsoft.com/en-us/azure/data-factory/concepts-integration-runtime — Azure, Self-hosted, Azure-SSIS IR ; activités dispatchées par chaque IR
- https://learn.microsoft.com/en-us/azure/data-factory/transform-data-databricks-notebook — `DatabricksNotebook`, `notebookPath`, `baseParameters`, `libraries`, `runOutput`, 2 Mo
- https://learn.microsoft.com/en-us/azure/data-factory/transform-data-databricks-job — `DatabricksJob`, `jobId`, `jobParameters`, option Serverless, non disponible dans Synapse
- https://learn.microsoft.com/en-us/azure/data-factory/transform-data-databricks-jar — `DatabricksSparkJar`, `mainClassName`, problème connu des paramètres sur cluster interactif partagé
- https://learn.microsoft.com/en-us/azure/data-factory/transform-data-databricks-python — `DatabricksSparkPython`, `pythonFile` (DBFS seulement)
- https://learn.microsoft.com/en-us/azure/data-factory/compute-linked-services — linked service `AzureDatabricks` : `domain`, `accessToken`, MSI, `existingClusterId`, `instancePoolId`, `newCluster*`
- https://learn.microsoft.com/en-us/azure/data-factory/connector-azure-databricks-delta-lake — connecteur Delta Lake : cluster, copie directe, staged copy, auth, `preCopyScript`, Lookup 1 000 lignes
- https://learn.microsoft.com/en-us/azure/data-factory/tutorial-incremental-copy-overview — watermark, Change Tracking, LastModifiedDate, dossiers partitionnés
- https://learn.microsoft.com/en-us/azure/databricks/jobs/ — orchestration d'un job Azure Databricks par ADF, activités notebook / Python / JAR
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-modeling-unity-catalog/3-choose-data-ingestion-tool — rôle d'ADF (orchestration, dépôt initial, politique d'entreprise), pas d'ETL principal dans ADF
