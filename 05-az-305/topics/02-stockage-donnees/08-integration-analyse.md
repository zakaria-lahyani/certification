# Intégration et analyse de données — AZ-305
> Fiche détaillée du sujet « Intégration analyse » de la mind map de [02 — Stockage des données](../02-stockage-donnees.md). Domaine officiel : **Design data storage solutions (20–25 %)** — *Recommend a solution for data integration* et *Recommend a solution for data analysis*.

## L'essentiel en 5 lignes
- **Azure Data Factory** : orchestration et ETL/ELT managés, paiement à l'usage, trois **integration runtimes** : **Azure** (cloud), **Self-hosted** (sources on-prem ou réseau privé, Windows), **Azure-SSIS** (packages SSIS) ; Microsoft présente **Data Factory in Microsoft Fabric** comme « the next generation of Azure Data Factory ».
- **Microsoft Fabric** : plateforme analytique **SaaS** unifiée sur **OneLake** (Lakehouse, Warehouse, Eventhouse, Data Factory, Power BI) ; le guide Architecture Center recommande **Fabric Data Factory** pour l'orchestration ; **mirroring** sans ETL depuis SQL DB, MI, Cosmos DB, PostgreSQL, Snowflake…
- **Azure Databricks** : lakehouse Spark avec **Delta Lake**, **MLflow**, **Unity Catalog** (gouvernance unifiée) ; le choix quand l'équipe fait de l'ingénierie de données et du ML sur Spark.
- **Stream Analytics** : SQL sur flux, fenêtres **tumbling, hopping, sliding, session, snapshot**, facturé en **streaming units** ; entrées Event Hubs / IoT Hub / Blob ; **Event Hubs Capture** archive le flux brut en **Avro** (Parquet via l'éditeur no-code), pas en tier **Basic**.
- **Azure Data Explorer / Eventhouse** : analyse interactive **KQL** de logs, télémétrie et séries temporelles ; **Synapse Analytics** reste supporté pour l'existant mais **Synapse Data Explorer** a été retiré le **7 octobre 2025** et **Synapse Link for Cosmos DB** est fermé aux nouveaux projets.

## Data Factory SHIR
### Concepts
- **Pipeline** : « a logical grouping of activities that performs a unit of work ».
- **Activities** (copy, data flow, notebook, procédure stockée…), **datasets** (structure des données), **linked services** (connexions), **triggers** (planifié, tumbling window, événement), **mapping data flows** (transformations visuelles exécutées sur un cluster Spark géré à la demande).
- Nombre de connecteurs : « 90+ » couramment cité, non retrouvé sur les pages actuelles (à vérifier) ; Fabric Data Factory annonce « more than 200 native connectors ».

### Les trois integration runtimes
| IR | Rôle | Quand |
|---|---|---|
| **Azure IR** | Copie entre magasins cloud, data flows, dispatch d'activités ; **Managed Virtual Network** + private endpoints managés | Sources et cibles Azure / SaaS |
| **Self-hosted IR (SHIR)** | Copie entre on-prem / réseau privé et cloud ; installé sur **Windows** uniquement, JRE requis pour certains formats | « On-premises SQL Server », « behind a firewall », sources dans un VNet sans endpoint public |
| **Azure-SSIS IR** | Cluster managé de VM Azure exécutant des **packages SSIS** ; SSISDB sur SQL Database ou MI | Lift-and-shift de packages SSIS existants |

- Synapse pipelines : même moteur, mais seulement Azure IR et Self-hosted IR.
- Le SHIR n'utilise que des connexions **sortantes** (pas de port entrant à ouvrir côté on-prem) et se rend hautement disponible avec plusieurs nœuds (à vérifier).

```bash
az datafactory create -g rg-int -n adf-northwind -l westeurope
az datafactory integration-runtime self-hosted create -g rg-int \
  --factory-name adf-northwind -n shir-onprem
```

### ADF, Fabric Data Factory ou Synapse pipelines ?
| Situation | Choix |
|---|---|
| Orchestration Azure en paiement à l'usage, pas de capacité Fabric | **Azure Data Factory** |
| Plateforme Fabric en place ou visée (OneLake, **Copy job**, **Dataflow Gen2**, mirroring) | **Fabric Data Factory** (recommandé par le guide Architecture Center) |
| Workspace Synapse existant avec pipelines | **Synapse pipelines** (un outil de mise à niveau vers Fabric Data Factory existe) |
| Packages SSIS à conserver | **Azure-SSIS IR** (ADF) ; Fabric Data Factory sait aussi exécuter des packages SSIS selon le guide |
| Workflows applicatifs, connecteurs métiers (Office 365, SAP…) | Logic Apps (hors analytique, voir [Messagerie et intégration](../04-infra-compute-applicatif/05-messagerie.md)) |

## Ingestion d'événements
| Besoin | Service | Points clés |
|---|---|---|
| Millions d'événements/s, protocole **Kafka** | **Event Hubs** | Partitions (32 en Basic/Standard, 100 en Premium, 1 024 en Dedicated), rétention 1 / 7 / 90 / 90 jours |
| Archiver le flux brut sans code | **Event Hubs Capture** | Avro vers Blob/ADLS ; Standard (payant par TU), Premium et Dedicated (inclus) ; **pas Basic**, **pas vers un compte premium** |
| Appareils IoT : identité par appareil, commandes cloud-vers-appareil, device twins | **IoT Hub** | Registre d'identités, auth SAS ou X.509, routage vers Storage, Event Hubs, Service Bus, Cosmos DB |
| Réagir à des événements discrets (blob créé, ressource modifiée) | **Event Grid** | Pub/sub d'événements, pas de streaming |
| Messages transactionnels (commandes, files, sessions) | **Service Bus** | Pas du streaming massif |

### Event Hubs : tiers
| | Basic | Standard | Premium | Dedicated |
|---|---|---|---|---|
| Rétention max | 1 jour | 7 jours | 90 jours | 90 jours |
| Consumer groups par event hub | 1 | 20 | 100 | 1 000 |
| Capture | Non | Payant | Inclus | Inclus |
| Taille max d'un événement | 256 KB | 1 MB | 1 MB | 20 MB |
| Unité de capacité | TU | TU | PU | CU |

Kafka : endpoint compatible à partir de **Standard** (pas de groupes de consommateurs Kafka en Basic).

## Stream Analytics fenêtres
- « Fully managed stream processing engine » ; langage **SQL** ; traitement « exactly once », livraison « at-least-once » ; SLA **99,9 %**.
- Entrées : **Event Hubs**, **IoT Hub**, Blob, ADLS Gen2 ; données de référence depuis Blob ou SQL Database.
- Sorties : Blob/ADLS, SQL Database, Cosmos DB, Event Hubs, Power BI, Synapse…
- Facturation en **streaming units**.

### Les cinq fenêtres
| Fenêtre | Comportement | Exemple |
|---|---|---|
| **Tumbling** | Taille fixe, **sans chevauchement** ni répétition | Total par tranche de 5 min |
| **Hopping** | Taille fixe, avance d'un pas plus petit → **chevauchement** | Moyenne sur 5 min recalculée chaque minute |
| **Sliding** | Sortie seulement quand le contenu de la fenêtre **change** | Alerte dès que 3 erreurs en 10 s |
| **Session** | Regroupe les événements proches, fermée après un **timeout** d'inactivité (durée max) | Sessions de navigation |
| **Snapshot** | Événements de **même horodatage** (`System.Timestamp()` dans GROUP BY) | Agrégat instantané |

```sql
SELECT DeviceId, AVG(Temperature) AS AvgTemp
INTO alertOutput
FROM iotInput TIMESTAMP BY EventTime
GROUP BY DeviceId, HoppingWindow(minute, 5, 1)
HAVING AVG(Temperature) > 8
```

### Stream Analytics ou autre ?
| Situation | Choix |
|---|---|
| Filtrer, agréger, joindre des flux en SQL, low-code, géré | **Stream Analytics** |
| Transformations complexes, ML, état volumineux, code Spark | **Databricks Structured Streaming** (ou Spark dans Fabric) |
| Tout est dans Fabric | **Fabric Eventstreams** + Eventhouse (Real-Time Intelligence) |
| Traitement événement par événement, sans état | **Azure Functions** (durable functions pour l'état) |

## Fabric plateforme cible
### Ce qu'est Fabric
- Plateforme **SaaS** ; facturation par **capacité Fabric** (SKU F).
- Workloads : **Power BI**, **Databases** (SQL database in Fabric), **Data Factory**, **Data Engineering** (Spark, Lakehouse), **Fabric Data Warehouse**, **Data Science**, **Real-Time Intelligence** (Eventstreams, **Eventhouse**), **Industry Solutions**, **Fabric IQ** (preview).
- **OneLake** : « a unified logical data lake built on Azure Data Lake Storage » ; **shortcuts** pour un accès sans copie à ADLS, S3, GCS.

### Mirroring
- Réplication quasi temps réel **sans ETL** vers OneLake (Delta), changements publiés jusqu'à toutes les **15 secondes**.
- Sources de bases : Azure **SQL Database**, **SQL Managed Instance**, **Cosmos DB**, Azure Database for **PostgreSQL**, Azure Database for MySQL (**preview**), Google BigQuery, Oracle, SAP, **Snowflake**, SQL Server, SharePoint List (preview).
- **Metadata mirroring** : catalogue **Azure Databricks Unity Catalog** (les tables Delta restent où elles sont), Dremio, Snowflake.
- **Open mirroring** pour des sources personnalisées.

### Quand recommander Fabric
- « Single SaaS analytics platform », « one copy of data », « OneLake », Power BI intégré (Direct Lake), administration minimale.
- Nouveau projet analytique d'une organisation centrée sur la BI et le self-service.
- Remplacer Synapse dedicated SQL pool → **Fabric Data Warehouse** (assistants de migration) ; Synapse Data Explorer → **Eventhouse**.

## Databricks Spark Delta
- « A unified, open analytics platform for building, deploying, sharing, and maintaining enterprise-grade data, analytics, and AI solutions at scale. »
- **Lakehouse** : entrepôt + lac sur stockage ouvert (**Delta Lake** sur ADLS Gen2).
- Briques : **Apache Spark** et **Structured Streaming**, **Auto Loader**, **Lakeflow** (pipelines déclaratifs, jobs), **MLflow**, **Unity Catalog** (« a unified data governance model for the data lakehouse »), **Lakebase** (OLTP Postgres).
- Quand : équipe de data engineering et data science, Spark déjà maîtrisé, ML industrialisé, contrôle fin du compute, multi-cloud, gouvernance centralisée des tables et modèles.
- Interop : Fabric lit les tables Unity Catalog par **metadata mirroring** ou shortcuts OneLake.
- Approfondir : [Delta Lake](../../../01-databricks-de-associate/topics/01-platform/02-delta-lake.md), [Unity Catalog](../../../01-databricks-de-associate/topics/01-platform/03-unity-catalog.md), [Message buses et Databricks](../../../02-databricks-de-professional/topics/02-ingestion-acquisition/02-message-buses.md).

## Data Explorer KQL
- **Azure Data Explorer** : « a fully managed, high-performance, big data analytics platform » ; langage **KQL** (et T-SQL partiel) ; ingestion massive, requêtes interactives sur des milliards de lignes **append-only**.
- Cas : logs applicatifs, télémétrie IoT, séries temporelles, sécurité.
- Dans Fabric : **Eventhouse** (base KQL de Real-Time Intelligence), cible de migration de Synapse Data Explorer.
- Différence avec Stream Analytics : ADX/Eventhouse **explore l'historique** interactivement ; Stream Analytics **calcule en continu** sur le flux.

## Statut de Synapse et autres services
| Service | Statut (déc. 2026) | Recommandation |
|---|---|---|
| **Azure Synapse Analytics** (dedicated / serverless SQL pools, Spark, pipelines) | Supporté | Garder l'existant ; nouveau projet → Fabric ou Databricks |
| **Synapse Data Explorer** (preview) | **Retiré le 7 octobre 2025** | Eventhouse |
| **Synapse Link for Cosmos DB** | Fermé aux nouveaux projets | Mirroring Fabric |
| **Azure Analysis Services** | Toujours listé par Architecture Center | Power BI semantic models pour du neuf |
| **HDInsight** | Kafka on HDInsight cité comme source d'ingestion | Pas de recommandation pour du neuf (Databricks / Fabric) |

- Le guide « Choose an analytical data store » liste : **Fabric** (Lakehouse, Warehouse, Eventhouse, SQL database), **Azure Databricks**, **Azure SQL Database**, **SQL Server on Azure VM**, **Azure Analysis Services**, **Azure Cosmos DB** ; Synapse n'y figure plus.
- Gouvernance du patrimoine (catalogue, lignage, classification) : **Microsoft Purview**.

## Architectures de référence
### Lakehouse batch + temps réel (scénario Northwind)
| Étape | Service | Pourquoi |
|---|---|---|
| Ingestion batch depuis l'ERP sur MI et le SQL Server resté on-prem | **ADF** (Azure IR + **Self-hosted IR**) | Sources cloud et on-prem, paiement à l'usage |
| Ingestion télémétrie (40 000 capteurs) | **IoT Hub** (ou Event Hubs) | Identité par appareil, ~20 000 événements/s |
| Alerte < 1 min sur moyenne glissante 5 min | **Stream Analytics** (HoppingWindow) | SQL géré, low-code |
| Brut conservé | **Event Hubs Capture** (Avro) ou routage IoT Hub vers ADLS | Sans code |
| Stockage | **ADLS Gen2** ZRS, Delta, zones bronze/silver/gold | ACL POSIX, renommages atomiques |
| Transformation et ML | **Azure Databricks** + Unity Catalog + MLflow | Compétences Spark existantes, gouvernance centralisée |
| Exploration de l'historique de télémétrie | **ADX / Eventhouse** (option) | KQL interactif |
| Consommation BI | Power BI / Fabric (mirroring du catalogue Unity Catalog) | Pas de copie |

### Plateforme SaaS unifiée
- Organisation centrée BI, petite équipe, administration minimale : **Fabric** de bout en bout (Data Factory, Lakehouse/Warehouse, Eventstreams + Eventhouse, Power BI), **mirroring** des bases opérationnelles (SQL DB, MI, Cosmos DB) au lieu d'ETL.
- Critère de bascule vers Databricks : besoins avancés de data engineering et de ML, contrôle du compute, multi-cloud.

## Tableaux de comparaison / de décision
| Besoin | Service |
|---|---|
| Copier chaque nuit un SQL Server on-prem vers ADLS, payer à l'usage | **ADF + Self-hosted IR** |
| Exécuter des packages SSIS sans serveur | **Azure-SSIS IR** |
| Plateforme SaaS unique, OneLake, Power BI | **Microsoft Fabric** |
| Réplication sans ETL de SQL DB / MI / Cosmos DB vers l'analytique | **Fabric mirroring** |
| Spark, Delta, MLflow, Unity Catalog | **Azure Databricks** |
| Millions d'événements/s, Kafka | **Event Hubs** (Standard ou plus) |
| Archiver le flux brut | **Event Hubs Capture** |
| Identité et commandes par appareil | **IoT Hub** |
| Moyenne glissante sur 5 min en SQL, alerte < 1 min | **Stream Analytics** (hopping/sliding) |
| Requêtes interactives KQL sur des milliards de logs | **Azure Data Explorer** / **Eventhouse** |
| Entrepôt Synapse dedicated existant | **Synapse** (supporté) ou migration vers Fabric Warehouse |

## Pièges d'examen
- **Fabric Data Factory sans capacité Fabric** : il faut une capacité ; sinon ADF.
- **Azure IR pour une source on-prem derrière un pare-feu** : non, **Self-hosted IR**.
- **SHIR sous Linux** : non supporté (Windows uniquement).
- **Event Hubs Basic + Capture** : non supporté ; **Capture vers un compte premium** : non plus.
- **Service Bus** pour du streaming massif : non, Event Hubs.
- **Event Hubs** pour envoyer des commandes aux appareils : non, IoT Hub.
- **Azure Functions** seules pour une moyenne glissante : pas de fenêtrage natif.
- **Synapse Data Explorer** ou **Synapse Link for Cosmos DB** dans un nouveau design : réponses fausses.
- **Nouveau workspace Synapse** pour un projet neuf : Microsoft oriente vers Fabric.
- **Stream Analytics** pour explorer un historique de logs en interactif : c'est ADX / Eventhouse.

## Questions flash
1. Quels sont les trois types d'integration runtime d'ADF ?
<details><summary>Réponse</summary>

**Azure**, **Self-hosted**, **Azure-SSIS**.
</details>

2. Sur quel OS s'installe le Self-hosted IR ?
<details><summary>Réponse</summary>

**Windows** uniquement.
</details>

3. Dans quels tiers Event Hubs Capture est-il disponible ?
<details><summary>Réponse</summary>

**Standard**, **Premium**, **Dedicated** (pas Basic).
</details>

4. Format par défaut d'Event Hubs Capture ?
<details><summary>Réponse</summary>

**Apache Avro** (Parquet via l'éditeur no-code de Stream Analytics vers ADLS).
</details>

5. Quelle fenêtre Stream Analytics se chevauche ?
<details><summary>Réponse</summary>

**Hopping** (tumbling ne se chevauche jamais).
</details>

6. Quand Synapse Data Explorer a-t-il été retiré et vers quoi migrer ?
<details><summary>Réponse</summary>

Le **7 octobre 2025** ; vers **Eventhouse** dans Microsoft Fabric.
</details>

7. Quel service Microsoft présente-t-il comme la nouvelle génération d'ADF ?
<details><summary>Réponse</summary>

**Data Factory in Microsoft Fabric**.
</details>

8. Quel service pour la gouvernance unifiée des tables et modèles dans Databricks ?
<details><summary>Réponse</summary>

**Unity Catalog**.
</details>

9. Rétention max d'Event Hubs Standard et Premium ?
<details><summary>Réponse</summary>

**7 jours** et **90 jours**.
</details>

10. Comment Fabric accède-t-il aux tables Unity Catalog sans les copier ?
<details><summary>Réponse</summary>

Par **metadata mirroring** d'Azure Databricks Unity Catalog (ou des shortcuts OneLake).
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/data-factory/introduction — concepts ADF, Fabric Data Factory « next generation »
- https://learn.microsoft.com/en-us/azure/data-factory/concepts-integration-runtime — trois IR, SHIR Windows, Managed VNet, Synapse pipelines
- https://learn.microsoft.com/en-us/azure/data-factory/connector-overview — liste des connecteurs (sans total chiffré)
- https://learn.microsoft.com/en-us/azure/architecture/data-guide/technology-choices/pipeline-orchestration-data-movement — comparaison et recommandation Fabric Data Factory
- https://learn.microsoft.com/en-us/azure/architecture/data-guide/technology-choices/analytical-data-stores — magasins analytiques listés, absence de Synapse
- https://learn.microsoft.com/en-us/azure/architecture/data-guide/technology-choices/stream-processing — Stream Analytics, Spark, Eventstreams, Functions
- https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-capture-overview — Avro, Parquet, destinations, tiers, compte premium
- https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-quotas — rétention, consumer groups, partitions, tailles par tier
- https://learn.microsoft.com/en-us/azure/stream-analytics/stream-analytics-introduction — moteur, entrées/sorties, SU, 99,9 %
- https://learn.microsoft.com/en-us/azure/stream-analytics/stream-analytics-window-functions — cinq fenêtres
- https://learn.microsoft.com/en-us/azure/iot-hub/iot-concepts-and-iot-hub — registre d'identités, cloud-to-device, routage
- https://learn.microsoft.com/en-us/azure/data-explorer/data-explorer-overview — ADX, KQL
- https://learn.microsoft.com/en-us/fabric/fundamentals/microsoft-fabric-overview — workloads, OneLake, 200+ connecteurs
- https://learn.microsoft.com/en-us/fabric/mirroring/overview — sources de mirroring, metadata mirroring, 15 s
- https://learn.microsoft.com/en-us/azure/databricks/introduction/ — lakehouse, Delta, MLflow, Unity Catalog
- https://learn.microsoft.com/en-us/azure/synapse-analytics/overview-what-is — Synapse
- https://learn.microsoft.com/en-us/azure/synapse-analytics/data-explorer/data-explorer-overview — retrait de Synapse Data Explorer le 7/10/2025
