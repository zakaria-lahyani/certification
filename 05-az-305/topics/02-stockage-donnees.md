# Stockage des données — 20–25 %
> AZ-305 · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [Relationnel](02-stockage-donnees/01-relationnel.md) — SQL Database vs Managed Instance vs SQL sur VM, elastic pools, scalabilité et sharding, PostgreSQL/MySQL
- [Tiers SQL](02-stockage-donnees/02-tiers-sql.md) — DTU vs vCore, AHB et réservations, General Purpose / Business Critical / Hyperscale, serverless
- [Protection SQL](02-stockage-donnees/03-protection-sql.md) — TDE et CMK, Always Encrypted et enclaves, DDM, RLS, ledger, audit, Defender
- [Cosmos DB](02-stockage-donnees/04-cosmos-db.md) — API, cinq niveaux de cohérence, provisioned/autoscale/serverless, partitionnement, multi-tenant
- [Non structuré](02-stockage-donnees/05-non-structure.md) — Blob, ADLS Gen2, Azure Files et File Sync, NetApp Files, disques, tiers d'accès et réhydratation
- [Protection blobs](02-stockage-donnees/06-protection-blobs.md) — soft delete, versioning, PITR, WORM locked et legal hold, object replication, Azure Backup
- [Redondance](02-stockage-donnees/07-redondance.md) — LRS/ZRS/GRS/GZRS et RA, Archive et Smart tier, failover, conversion, redondance par service
- [Intégration analyse](02-stockage-donnees/08-integration-analyse.md) — Data Factory et IR, Event Hubs/IoT Hub, Stream Analytics, Fabric, Databricks, Data Explorer

## Ce qu'il faut maîtriser

> Guide d'étude vérifié le 20/12/2026 : « Skills measured as of April 17, 2026 » (page mise à jour le 30/11/2026, pas de nouvelle version des compétences). Domaine 2 = 3 blocs : **relationnel** (4 puces), **semi-structuré / non structuré** (4 puces), **intégration de données** (2 puces).

### 1. Relationnel : quel service ? *(Recommend a solution for storing relational data)*

| Exigence dans l'énoncé | Service | Pourquoi pas les autres |
|---|---|---|
| Nouvelle app cloud, une base, administration minimale, fonctions les plus récentes | **Azure SQL Database** (single) | MI = plus cher, inutile sans fonction d'instance ; VM = patchs/HA à ta charge |
| Des dizaines/centaines de bases aux pics **non simultanés** (SaaS multi-tenant) | **SQL Database elastic pool** | Bases single = sur-provisionnement de chaque base ; serverless = non disponible en pool |
| Lift-and-shift d'une instance avec **SQL Agent, cross-database queries / transactions, CLR, Service Broker, Database Mail, linked servers, DTC, restore .bak natif** | **Azure SQL Managed Instance** | SQL DB : aucune de ces fonctions (Agent → elastic jobs, cross-DB → elastic query en preview) ; VM : plus d'administration |
| Accès à l'**OS**, version de SQL non supportée en PaaS, **SSRS/SSAS/MDS** sur le serveur, agent tiers sur la machine, FILESTREAM/FileTable | **SQL Server on Azure VM** (+ extension SQL IaaS Agent) | MI : pas d'accès OS, pas de FILESTREAM, pas de SSRS/SSAS (MI peut seulement héberger les bases catalogue SSRS) |
| Packages **SSIS** existants à exécuter sans serveur | **Azure-SSIS IR** dans Azure Data Factory (SSISDB sur SQL DB ou MI) | Pas besoin d'une VM juste pour SSIS |
| PostgreSQL / MySQL open source managé | **Azure Database for PostgreSQL / MySQL – Flexible Server** | — |
| PostgreSQL distribué (sharding Citus) | **PostgreSQL Flexible Server – elastic clusters** | **Azure Cosmos DB for PostgreSQL** est en voie de retrait, « no longer recommended for new projects » |

**Arbre rapide** : besoin de l'OS ? → **VM**. Sinon, fonctions d'instance (Agent, cross-DB, CLR, Service Broker) ? → **Managed Instance**. Sinon → **SQL Database** (single, pool, ou Hyperscale si très grosse).

**Matrice SQL Database vs Managed Instance (à connaître par cœur)**

| Fonction | SQL Database | Managed Instance |
|---|---|---|
| SQL Server Agent | Non (→ **elastic jobs**) | Oui |
| Requêtes / transactions cross-database | Non (elastic query, preview) | Oui (dans l'instance) |
| CLR, Service Broker, Database Mail, DTC | Non | Oui |
| Linked servers | Non | Oui (vers SQL Server / SQL DB) |
| BACKUP / RESTORE natif (.bak depuis Blob) | Non (BACPAC) | Oui (copy-only + restore FROM URL) |
| Authentification Windows (Kerberos) | Non | Oui (via Microsoft Entra Kerberos) |
| VNet | Private endpoint / service endpoint | **Injectée dans un subnet** |
| Active geo-replication | Oui (jusqu'à 4 géo-secondaires) | Non → **failover group** (1 secondaire) |
| Serverless / Hyperscale | Oui | Non (mais **stop/start** en General Purpose) |
| Taille max | 4 TB (GP/BC), **128 TB** (Hyperscale) | 16 TB (GP/BC), **32 TB** (Next-gen General Purpose) |
| Commun aux deux | TDE, Always Encrypted, DDM, RLS, Ledger, Auditing, Defender for SQL, LTR 10 ans, PITR 1–35 j | |

À noter : **SQL Data Sync** (SQL DB) prend sa retraite en 2027 → transactional replication / alternatives.

### 2. Modèle d'achat et tiers *(Recommend a database service tier and compute tier)*

**DTU vs vCore**

| Critère | DTU (Basic / Standard / Premium) | vCore (General Purpose / Business Critical / Hyperscale) |
|---|---|---|
| Ressources | CPU + mémoire + IO **groupés** | Compute et stockage **séparés**, choix du matériel |
| Azure Hybrid Benefit (licences SQL) | **Non** | Oui (sauf **nouvelles** bases Hyperscale : pas de licence SQL facturée) |
| Réservations | **Non** | Oui |
| Serverless | Non | Oui (GP, Hyperscale) |
| Zone redundancy | Premium seulement | GP, BC, Hyperscale |
| Quand | Petite base simple, budget fixe | Migration, gros volumes, besoin de transparence/optimisation |

**Tiers vCore (Azure SQL Database)**

| | General Purpose | Business Critical | Hyperscale |
|---|---|---|---|
| Positionnement Microsoft | Budget, charges courantes | OLTP à forte transaction, IO très faible | « **Recommended and default** tier for all new and modernizing OLTP and HTAP workloads » |
| vCores | 2–128 | 2–128 | 2–192 |
| Stockage | Distant (premium), 1 GB–4 TB | **SSD local**, 1 GB–4 TB | Découplé (page servers + cache SSD), 10 GB–**128 TB** (pool : 100 TB) |
| Latence IO | 5–10 ms | 1–2 ms | 1–2 ms sur la partie « chaude » |
| HA | 1 réplica + nœuds de secours | **4 nœuds** (1 primaire + 3 secondaires, type Always On) | **0 à 4** réplicas HA (au choix) |
| Lecture | Pas de read scale-out | **1 réplica lisible gratuit** | Réplicas HA lisibles + jusqu'à **30 named replicas** (compute indépendant) + géo-réplicas |
| In-Memory OLTP | Non | Oui | Partiel (types de tables et variables mémoire ; pas de tables mémoire, durables ou non) |
| Coût | Référence | ≈ **2,7×** GP (3 réplicas en plus) | Pas de licence SQL ; stockage facturé à l'alloué |
| Serverless | Oui | **Non** | Oui (auto-pause en **preview**) |
| Sauvegardes | PITR 1–35 j (7 par défaut), LTR 10 ans | Idem | Snapshots quasi instantanés, restore en minutes |

- **Business Critical + active geo-replication** : RPO garanti **5 s**, RTO **30 s**.
- Hyperscale : retour vers General Purpose possible seulement **dans les 45 jours** suivant la migration ; impossible de restaurer une base non-Hyperscale en Hyperscale (et inversement).
- **Managed Instance** : General Purpose (80 vCores, 16 TB, 100 bases), **Next-gen General Purpose** (128 vCores, 32 TB, 500 bases, IOPS réglables), Business Critical (128 vCores, 16 TB, 1 réplica lisible). Pas de Hyperscale, pas de serverless.

**Compute tier : provisioned vs serverless**

| | Provisioned | Serverless |
|---|---|---|
| Profil | Usage régulier, moyenne élevée, ou plusieurs bases → **elastic pool** | **Intermittent, imprévisible**, moyenne faible, base neuve sans historique |
| Scaling | Manuel | Automatique entre min et max vCores |
| Facturation | À l'heure | **À la seconde** ; en pause = stockage seul |
| Réactivité | Immédiate | Délai de reprise après auto-pause → **retry logic** |
| Auto-pause | — | GP : délai min **15 min** (GA) ; Hyperscale : min **60 min** (preview) |
| Limites | — | vCore uniquement, matériel standard-series (Gen5), **pas** en Business Critical, **pas** en pool |

### 3. Scalabilité *(Recommend a solution for database scalability)*

| Besoin | Solution | Remarque |
|---|---|---|
| Plus de puissance pour une base | **Scale up** (vCores / tier), en ligne | Hyperscale : scale en minutes sans copie de données |
| Décharger les rapports sans payer plus | **Read scale-out** (`ApplicationIntent=ReadOnly`) | BC, Premium, Hyperscale ; **pas** GP |
| Rapports lourds isolés avec leur propre taille de compute | **Hyperscale named replicas** (jusqu'à 30) | Peuvent être dans un autre serveur logique / avoir d'autres droits |
| Lecture proche des utilisateurs dans d'autres régions | **Active geo-replication** (géo-secondaires lisibles) | SQL DB seulement ; MI → failover group |
| Beaucoup de bases aux pics décalés | **Elastic pool** (DTU, vCore GP/BC, Hyperscale pools) | Pas de serverless dans un pool |
| Une base au-delà de 128 TB, ou modèle « une base par tenant » à très grande échelle | **Sharding** : Elastic Database client library (**shard map manager**, data-dependent routing), **split-merge**, elastic query, **elastic jobs** | Complexité applicative → dernier recours |
| Croissance rapide au-delà de 4 TB | **Hyperscale** | Évite le sharding |
| PostgreSQL scale-out | Flexible Server **read replicas** / **elastic clusters** | — |

### 4. Protection des données relationnelles *(Recommend a solution for data protection)*

| Exigence | Fonction | Pourquoi pas une autre |
|---|---|---|
| Chiffrement au repos transparent (bases, logs, **sauvegardes**) | **TDE** (activé par défaut) | — |
| « Nous devons contrôler / révoquer **nos propres clés** » | **TDE with customer-managed key** (BYOK) dans **Key Vault** ou **Managed HSM** (soft delete + purge protection) | Service-managed key = Microsoft gère la clé |
| « Même les **DBA / admins cloud** ne doivent pas voir la colonne » | **Always Encrypted** (chiffrement côté client, clés hors du moteur) | TDE : données en clair pour quiconque interroge ; DDM : contournable par un privilégié |
| Idem + requêtes riches (LIKE, plages, tri) et chiffrement en place | **Always Encrypted with secure enclaves** → enclaves **VBS** | Enclaves **Intel SGX** (DC-series) : fin de support **31/10/2027**, bascule auto vers VBS |
| Masquer à l'affichage (xxxx-1234) pour les non-privilégiés, sans changer l'app | **Dynamic Data Masking** | Pas du chiffrement |
| Un utilisateur/tenant ne voit que **ses lignes** | **Row-Level Security** (predicate function) | DDM masque des colonnes, pas des lignes |
| Tracer qui a lu/modifié quoi | **Auditing** → Storage / Log Analytics / Event Hubs | — |
| Détection d'injection SQL, accès anormaux, évaluation des vulnérabilités | **Microsoft Defender for SQL** | Auditing = trace, pas de détection |
| Preuve cryptographique de non-altération (même par un admin) | **Ledger** (tables updatable / append-only, digests stockés en immuable) | Auditing peut être désactivé par un admin |
| Découverte et étiquetage des données sensibles | **Data Discovery & Classification** / **Microsoft Purview** | — |
| Pas d'authentification SQL | **Microsoft Entra-only authentication** + identités managées | — |
| Pas d'exposition Internet | **Private endpoint** + accès public désactivé (MI : VNet natif) | Service endpoint = IP publique conservée |

### 5. Semi-structuré : Cosmos DB *(Recommend a solution for storing semi-structured data)*

**API par charge de travail** (choisie à la création, non modifiable)

| Charge | Choix | Pourquoi pas les autres |
|---|---|---|
| Nouvelle app, documents JSON, vector search, fonctions les plus récentes | **Cosmos DB for NoSQL** | API native : tout arrive ici en premier |
| App MongoDB existante, besoin de distribution globale, RU, serverless | **Cosmos DB for MongoDB (RU)** | — |
| App MongoDB, modèle cluster/vCore, compatibilité maximale, requêtes longues | **Azure DocumentDB** (ex-« Cosmos DB for MongoDB vCore », désormais service séparé ; date exacte du renommage à vérifier) | RU = facturation par requête, moins adaptée aux agrégations lourdes |
| App Cassandra existante (CQL) | **Cassandra** (ou **Azure Managed Instance for Apache Cassandra** si besoin de contrôle du cluster) | — |
| Graphe : relations, recommandations, fraude | **Gremlin** | SQL graph possible mais moins scalable globalement |
| App Azure Table Storage voulant latence garantie, distribution globale, index secondaires automatiques | **Table** | Table Storage = moins cher si ces garanties sont inutiles |
| PostgreSQL distribué | **PostgreSQL Flexible Server elastic clusters** | Cosmos DB for PostgreSQL : en voie de retrait |

**Les 5 niveaux de cohérence** (du plus fort au plus faible ; défaut du compte = **Session**, surchargeable par requête vers plus faible)

| Niveau | Garantie | RPO région (multi-région) | Coût / latence | Cas typique |
|---|---|---|---|---|
| **Strong** | Linéarisable : toujours la dernière écriture validée | **0** (mono-écriture) | Écriture = 2× RTT entre régions les plus éloignées ; lecture **2× RU** (quorum minoritaire local) ; **interdit avec multi-region writes** ; bloqué par défaut au-delà de 8 000 km | Solde, stock, aucune lecture périmée tolérée |
| **Bounded staleness** | Retard borné : **K versions** ou **T secondes** (1er atteint) | K & T (min multi-région : 100 000 écritures / 300 s ; mono-région : 10 / 5 s) | Lecture **2× RU** | Mono-écriture multi-région, « quasi-fort » ; **anti-pattern en multi-write** |
| **Session** (défaut) | *Read-your-writes*, *write-follows-reads* dans la session (session token) | < 15 min | Latence et débit ≈ Eventual | Panier, profil — la majorité des apps |
| **Consistent prefix** | Jamais d'ordre inversé ; les écritures d'une transaction batch sont vues ensemble | < 15 min | Lecture 1 réplica | Fil d'actualité, statuts de commande |
| **Eventual** | Aucune garantie d'ordre, convergence à terme | < 15 min | Le moins cher | Likes, compteurs, commentaires non threadés |

Compte **mono-région** : RPO < 240 min quel que soit le niveau. Latence < 10 ms au P99 en lecture et écriture (hors Strong multi-région).

**Capacité et partitionnement**

| Mode | Quand | Limites |
|---|---|---|
| **Provisioned manual** | Trafic stable et prévisible | Payé même inutilisé |
| **Autoscale** | Pics prévisibles, variable | Scale de 10 % à 100 % du max ; facturé au plus haut RU/s atteint par heure |
| **Serverless** | Intermittent, ratio moyenne/pic < 10 %, dev/test, couplage avec Functions | **Une seule région** (pas d'ajout de région), 5 000 RU/s par partition physique, coût moins prévisible |

- **Partition key** : forte cardinalité, répartition homogène des lectures/écritures, présente dans les filtres des requêtes fréquentes. Partition logique limitée à **20 GB** et **10 000 RU/s** (limite par partition logique et physique) ; item max **2 MB** → **hierarchical partition keys** (jusqu'à 3 niveaux) si un tenant grossit ; une hausse temporaire par ticket existe mais **sans SLA**.
- Multi-tenant recommandé : **partition key par tenant** (B2C) ou **compte par tenant** (B2B, CMK/PITR par client) ; éviter conteneur/base par tenant.
- Analytique sur Cosmos sans ETL : **Cosmos DB Mirroring for Microsoft Fabric** (GA). **Synapse Link for Cosmos DB** : « no longer supported for new projects ».

### 6. Non structuré : quel service ? *(Recommend a solution for storing unstructured data)*

| Charge | Service | Pourquoi pas les autres |
|---|---|---|
| Objets (images, vidéos, sauvegardes, logs), accès HTTP/SDK | **Blob Storage** (block blobs, GPv2) | Files = protocole fichier inutile et plus cher |
| Data lake analytique (Spark, Databricks, Fabric), **ACL POSIX**, renommage de dossier atomique | **ADLS Gen2** = GPv2 + **hierarchical namespace** (ZRS recommandé) | Blob plat : renommage de « dossier » = copie de tous les objets |
| Petites transactions, latence faible constante (IoT, IA, interactif) | **Premium block blobs** (`BlockBlobStorage`, LRS/ZRS) | Pas de tiers Hot/Cool/Archive sur ce type de compte |
| Partage **SMB** pour Windows (ACL NTFS, AD DS / Entra Kerberos), lift-and-shift de serveur de fichiers | **Azure Files** SMB (HDD ou SSD) | Blob : pas de sémantique fichier |
| Partage **NFS 4.1** Linux | **Azure Files NFS** (SSD ; HDD en preview) | — |
| Cache local d'un partage + **cloud tiering**, plusieurs sites | **Azure File Sync** (+ Azure Files) | Ne fonctionne qu'avec Azure Files |
| NAS entreprise très haute performance, latence **sub-ms** (SAP HANA, HPC, Oracle), SMB/NFS/dual-protocol | **Azure NetApp Files** | Azure Files : latence/débit inférieurs pour ces charges |
| Disques de VM (bases sur IaaS) | **Managed disks** : **Ultra Disk** / **Premium SSD v2** (IOPS/débit réglables, SQL/Oracle), Premium SSD, Standard SSD, Standard HDD | Managed disks : LRS ou **ZRS** uniquement |
| SAN en bloc partagé consolidé (iSCSI) pour plusieurs workloads | **Azure Elastic SAN** | — |

**Tiers d'accès Blob** (block blobs uniquement)

| Tier | Durée min. facturée | Latence | Usage |
|---|---|---|---|
| **Hot** | — | ms | Accès fréquent (stockage cher, accès bon marché) |
| **Cool** | **30 j** | ms | Peu consulté, sauvegardes courtes |
| **Cold** | **90 j** | ms | Rarement lu mais doit rester **en ligne** |
| **Archive** | **180 j** | **heures**, hors ligne | Conformité, archives ; réhydratation standard **jusqu'à 15 h**, haute priorité souvent **< 1 h** (< 10 GB) ; 10 GiB/h max par compte en haute priorité |

- **Lifecycle management** : Hot → Cool → Cold → Archive → suppression ; ne **réhydrate pas** depuis Archive.
- **Smart tier** : déplace automatiquement entre Hot/Cool/Cold selon l'usage (GA ; comptes ZRS/GZRS/RA-GZRS seulement). **Turbo tier** : SSD, en preview.
- **Archive non supporté en ZRS / GZRS / RA-GZRS** ; Archive impossible comme tier par défaut du compte.
- Supprimer avant la durée minimale → **early deletion fee** au prorata.

**Redondance**

| Option | Réplication | Durabilité/an | Survit à | Remarques |
|---|---|---|---|---|
| **LRS** | 3 copies, 1 datacenter | ≥ 11 neuf | Disque, serveur, rack | Le moins cher ; données reconstituables |
| **ZRS** | 3+ zones, synchrone | ≥ 12 neuf | Perte d'une zone (lecture/écriture continuent) | Recommandé pour HA, ADLS, Azure Files ; **pas d'Archive** |
| **GRS / RA-GRS** | LRS + copie **asynchrone** vers la région appairée | ≥ 16 neuf | Perte de région (**failover** requis pour écrire) | Archive OK |
| **GZRS / RA-GZRS** | ZRS + copie asynchrone | ≥ 16 neuf | Zone **et** région | Pas d'Archive |

- **RA-** = lecture sur l'endpoint `-secondary` à tout moment. Sans RA : lecture seulement après failover (customer-managed).
- **Geo priority replication** : RPO ≤ 15 min garanti pour les block blobs.
- Azure Files : **pas de RA-GRS/RA-GZRS** ; SSD = LRS/ZRS ; NFS HDD = LRS.
- Résidence stricte (aucune copie hors région) → **ZRS** (ou LRS).

### 7. Équilibrer fonctionnalités, performance et coût *(balance features, performance, and costs)*

| Contrainte | Choix | Piège |
|---|---|---|
| Archivage rarement lu, coût minimal | Blob **Archive** + **LRS/GRS** | Pas d'Archive en ZRS/GZRS |
| Rarement lu mais doit être lisible **immédiatement** | **Cold** | Archive = heures de réhydratation |
| Analytique | **ADLS Gen2** + Parquet / **Delta** ; Hot pour les zones actives, Cool/Cold pour l'historique | — |
| Clé-valeur simple, budget serré | **Table Storage** | Cosmos DB Table si latence garantie / global |
| Cosmos à trafic faible et irrégulier | **Serverless** (mono-région) | Multi-région → autoscale |
| Cosmos à pics prévisibles | **Autoscale** | — |
| Base SQL intermittente | **Serverless GP** | Business Critical = pas de serverless |
| Réutiliser des licences SQL Server | **vCore + Azure Hybrid Benefit** (+ réservations) | DTU et nouvelles bases Hyperscale : pas d'AHB |
| Partage de fichiers peu sensible à la latence | Azure Files **HDD provisioned v2** + File Sync | SSD = coût inutile |

### 8. Protection et durabilité des données non structurées *(protection and durability)*

| Exigence | Fonction | Limites à connaître |
|---|---|---|
| Récupérer un blob supprimé | **Blob soft delete** (1–365 j) | Ne protège pas d'un écrasement sans versioning |
| Récupérer un conteneur supprimé | **Container soft delete** | — |
| Récupérer une version écrasée | **Blob versioning** | Coût de chaque version → lifecycle sur les versions |
| Ramener un ensemble de block blobs à un instant T | **Point-in-time restore** | Prérequis : **versioning + change feed + soft delete** ; GPv2 standard, Hot/Cool seulement ; **pas sur HNS (ADLS Gen2)** ; **incompatible** avec la version-level immutability ; ne restaure pas un conteneur supprimé |
| **WORM** réglementaire (SEC 17a-4(f), FINRA, CFTC) | **Immutable storage – time-based retention**, politique **verrouillée** (locked) | Unlocked = test seulement ; locked : on peut allonger, jamais raccourcir ni supprimer ; 1 j à 146 000 j |
| Conservation de durée **inconnue** (enquête, litige) | **Legal hold** (tags) | Jusqu'à levée explicite |
| Rétentions différentes blob par blob | **Version-level WORM** (nécessite versioning) | **Pas encore sur HNS** → ADLS Gen2 = **container-level WORM** |
| Copie asynchrone vers un autre compte/région | **Object replication** | Nécessite versioning + change feed |
| Empêcher la suppression du compte | **Resource lock CanNotDelete** | Ne protège pas les données elles-mêmes |
| Sauvegarde hors du compte, rétention longue, anti-ransomware | **Azure Backup for blobs** (operational + **vaulted**) | — |
| Chiffrement avec **nos clés** | **Customer-managed keys** (Key Vault / Managed HSM) ; double chiffrement : **infrastructure encryption** | Clé révoquée = données inaccessibles |
| Détection de malware / accès suspects | **Defender for Storage** | — |

Combinaisons utiles : immuabilité compatible avec **tous les tiers** et **toutes les redondances** ; activer le **soft delete avant** l'immuabilité.

### 9. Intégration de données *(Recommend a solution for data integration)*

| Besoin | Service | Pourquoi pas les autres |
|---|---|---|
| Orchestrer copies/ETL, 90+ connecteurs, sources **on-prem** via **Self-hosted IR**, paiement à l'usage, Azure-SSIS IR | **Azure Data Factory** | Fabric Data Factory exige une capacité Fabric |
| Pipelines dans une plateforme SaaS unifiée (OneLake, **Copy job**, **Dataflow Gen2**, **mirroring**) | **Fabric Data Factory** | — |
| Workspace Synapse existant avec pipelines | **Synapse pipelines** (même moteur qu'ADF) | Pour du neuf : ADF ou Fabric ; un outil de migration Synapse → Fabric existe |
| Réplication quasi temps réel **sans ETL** de SQL DB / MI / Cosmos DB vers l'analytique | **Mirroring in Microsoft Fabric** | Synapse Link for Cosmos DB : plus pour les nouveaux projets |
| Ingestion de millions d'événements/s, **compatible Kafka** | **Event Hubs** | Service Bus = messages transactionnels, pas du streaming |
| Archiver le flux brut dans le lac sans code | **Event Hubs Capture** → Blob/ADLS en **Avro** (Parquet via l'éditeur no-code de Stream Analytics) | Pas en tier **Basic** ; pas vers un compte premium |
| Télémétrie d'appareils avec identité par appareil, messages cloud-vers-appareil | **IoT Hub** | Event Hubs = ingestion seule, pas de gestion d'appareils |
| Réagir à des événements discrets (blob créé…) | **Event Grid** | — |
| Catalogue, lignage, classification | **Microsoft Purview** | — |

### 10. Analyse de données *(Recommend a solution for data analysis)* — ton terrain

| Besoin | Service | Pourquoi pas les autres |
|---|---|---|
| Spark à grande échelle, **Delta Lake**, ML/**MLflow**, gouvernance **Unity Catalog**, multi-cloud, équipe data engineering | **Azure Databricks** | Fabric moins fin sur le contrôle des clusters/ML ; Synapse Spark : plus d'investissement nouveau |
| Plateforme analytique **SaaS unifiée** (OneLake, Lakehouse, **Warehouse**, Eventhouse, Power BI/Direct Lake), administration minimale, capacité unique | **Microsoft Fabric** | « Microsoft's **strategic platform** for new analytics innovation » |
| Entrepôt **existant** en Synapse dedicated SQL pool, requêtes serverless SQL sur le lac | **Azure Synapse Analytics** (supporté, **aucune retraite annoncée**) | Pour du neuf → Fabric ; migration assistants pour dedicated pools, Spark et pipelines |
| Requêtes SQL **temps réel** sur un flux (fenêtres tumbling/hopping/sliding, jointures), low-code, géré | **Azure Stream Analytics** (unités de streaming) | Databricks Structured Streaming si transformations complexes / ML ; **Fabric Eventstreams** si on est dans Fabric |
| Analyse interactive de **logs / séries temporelles / télémétrie** en **KQL**, ingestion massive | **Azure Data Explorer** ou **Eventhouse** (Fabric Real-Time Intelligence) | SQL DB : pas fait pour des milliards de lignes append-only |
| BI sémantique | **Power BI** (semantic models) | Azure Analysis Services = historique |

**Statut Synapse (déc. 2026)** : service supporté ; **Synapse Data Explorer** (preview) retiré le **7 octobre 2025** → Eventhouse ; Spark 3.4 en fin de support depuis le 31/03/2026, **Spark 3.5** sans date de retraite ; Synapse Link for Cosmos DB fermé aux nouveaux projets. Le guide Architecture Center « Choose an analytical data store » ne cite plus Synapse : Fabric, Databricks, SQL DB, SQL VM, Analysis Services, Cosmos DB.

**Hors domaine mais lié (cache)** : Azure Cache for Redis Basic/Standard/Premium retiré le **30/09/2028**, Enterprise/Enterprise Flash le **31/03/2027** → **Azure Managed Redis**.

### 11. Mot-clé de contrainte → réponse

| Mot-clé dans l'énoncé | Réponse probable |
|---|---|
| « SQL Agent », « cross-database », « CLR », « Service Broker », « linked server » | **SQL Managed Instance** |
| « access to the operating system », « SSRS on the same server », « third-party agent » | **SQL Server on Azure VM** |
| « hundreds of databases », « unpredictable, non-overlapping peaks » | **Elastic pool** |
| « intermittent », « auto-pause », « billed per second » | **Serverless** (GP / Hyperscale) |
| « lowest I/O latency », « In-Memory OLTP », « free readable secondary » | **Business Critical** |
| « 100 TB », « fast restore regardless of size », « named replicas » | **Hyperscale** |
| « reuse SQL Server licenses » | **vCore + Azure Hybrid Benefit** |
| « DBAs must not see », « client-side encryption » | **Always Encrypted** (+ enclaves si requêtes riches) |
| « manage/rotate our own keys » | **CMK** dans Key Vault / Managed HSM (TDE, Storage, Cosmos) |
| « mask », « partial display » | **Dynamic Data Masking** |
| « tamper-evident », « prove data wasn't altered » | **Ledger** |
| « users see only their rows / tenant » | **Row-Level Security** |
| « read your own writes » | Cosmos **Session** |
| « never stale reads », « RPO 0 » (Cosmos) | **Strong** (mono-région d'écriture) |
| « writes in multiple regions » | Multi-region writes + **Session/Consistent prefix/Eventual** (pas Strong) |
| « graph », « relationships traversal » | Cosmos **Gremlin** |
| « POSIX ACLs », « hierarchical namespace », « big data analytics » | **ADLS Gen2** |
| « SMB », « NTFS ACLs », « lift-and-shift file server » | **Azure Files** (+ **File Sync** si cache on-prem) |
| « sub-millisecond », « SAP HANA », « HPC NAS » | **Azure NetApp Files** |
| « WORM », « SEC 17a-4 », « cannot be deleted even by admins » | **Immutable storage, locked time-based retention** |
| « unknown retention duration », « litigation » | **Legal hold** |
| « restore container to a point in time » | **Point-in-time restore** (pas sur HNS) |
| « read from secondary during outage without failover » | **RA-GRS / RA-GZRS** |
| « data must not leave the region » | **ZRS / LRS** |
| « millions of events per second », « Kafka » | **Event Hubs** (+ Capture) |
| « SQL-like real-time windows » | **Stream Analytics** |
| « KQL », « time series », « log analytics at scale » | **Azure Data Explorer / Eventhouse** |
| « on-premises sources », « hybrid ETL » | **Data Factory + Self-hosted IR** |
| « single SaaS analytics platform », « OneLake » | **Microsoft Fabric** |
| « Spark, Delta, MLflow, Unity Catalog » | **Azure Databricks** |

## Mind map
```mermaid
mindmap
  root((Stockage données))
    Relationnel
      SQL Database PaaS
      Managed Instance compat
      SQL sur VM OS
      Elastic pool SaaS
    Tiers SQL
      vCore Hybrid Benefit
      Business Critical latence
      Hyperscale 128 TB
      Serverless auto pause
    Protection SQL
      TDE clé client
      Always Encrypted enclaves
      Masquage et RLS
      Ledger preuve
    Cosmos DB
      API NoSQL native
      Session par défaut
      Strong mono écriture
      Serverless mono région
    Non structuré
      ADLS Gen2 HNS
      Azure Files SMB NFS
      NetApp Files sub ms
      Tiers Hot Cool Cold Archive
    Protection blobs
      WORM verrouillé
      Versioning soft delete
      PITR sans HNS
    Redondance
      ZRS sans Archive
      RA lecture secondaire
    Intégration analyse
      Data Factory SHIR
      Fabric plateforme cible
      Databricks Spark Delta
      Stream Analytics fenêtres
      Data Explorer KQL
```

## Cheat codes
- **« OS → VM, Agent → MI, sinon SQL DB. »** → arbre relationnel en 3 questions.
- **« GP = Général, BC = Bolide Critique, HS = Huge Size. »** → General Purpose / Business Critical / Hyperscale (128 TB, 30 named replicas, 0–4 HA).
- **« BC = 4 nœuds, 1 lecture gratuite, 2,7× le prix. »**
- **« Serverless = Sieste »** → auto-pause ; vCore GP (GA) / Hyperscale (preview), jamais BC, jamais pool, jamais DTU.
- **« DTU = Dépanne Très Unique »** → ni AHB, ni réservation, ni serverless.
- **« Tous les Pools Partagent leurs Pics »** → elastic pool quand les pics ne se chevauchent pas.
- **« Sophie Boit Souvent des Cafés Expresso »** → Strong, Bounded staleness, Session, Consistent prefix, Eventual (du plus cher/lent au plus rapide/économique).
- **« Strong et Bounded lisent à deux »** → 2× RU en lecture.
- **« Session = moi je vois mes écritures »** → défaut, panier/profil.
- **« Always Encrypted = le DBA est aveugle ; Masking = le DBA voit tout. »**
- **« 30 – 90 – 180 »** → durées minimales Cool, Cold, Archive ; Archive = « jusqu'à 15 h ».
- **« Z comme Zéro Archive »** → pas d'Archive en ZRS/GZRS/RA-GZRS.
- **« Z = Zones, G = Géo, RA = Read Anytime. »**
- **« Lac = HNS, HNS = pas de PITR ni de WORM par version. »**
- **« Locked = loi »** → seule une politique WORM verrouillée est conforme SEC 17a-4(f).
- **« Fabric = futur, Synapse = existant, Databricks = Spark pro. »**

## Pièges d'examen
- **Managed Instance vs SQL on VM** : « minimize administrative effort » + fonctions d'instance → MI. VM seulement si OS, SSRS/SSAS local, FILESTREAM, version non supportée.
- **SQL Database + SQL Agent** : impossible → elastic jobs (SQL DB) ou MI. Une réponse « SQL Database single » avec un job Agent est fausse.
- **Serverless en Business Critical** : n'existe pas. « Latence minimale » + « intermittent » → choisir la contrainte prioritaire.
- **Serverless dans un elastic pool** : n'existe pas ; plusieurs bases intermittentes → **pool provisioned**.
- **DTU + Azure Hybrid Benefit** : impossible. Et **nouvelle base Hyperscale + AHB** : non plus (pas de licence SQL facturée en Hyperscale).
- **Read scale-out en General Purpose** : n'existe pas → BC, Premium ou Hyperscale.
- **Hyperscale aller-retour** : retour vers GP seulement sous 45 jours ; pas de restauration d'un backup non-Hyperscale vers Hyperscale.
- **Active geo-replication sur MI** : non → failover group.
- **Dynamic Data Masking** n'empêche pas un admin de lire la donnée : « même les admins » → Always Encrypted.
- **TDE CMK ≠ Always Encrypted** : la CMK permet de révoquer l'accès au service, mais un utilisateur autorisé lit toujours en clair.
- **Enclaves SGX / DC-series** pour du neuf en 2027 : fin de support 31/10/2027 → **VBS**.
- **Strong + multi-region writes** : incompatibles. **Bounded staleness en multi-write** : anti-pattern.
- **Cosmos serverless + multi-région** : impossible (une seule région).
- **Archive + ZRS/GZRS** : non supporté ; « HA zonale » et « Archive » dans le même compte → GRS ou comptes séparés.
- **GRS ≠ lecture secondaire** : lire pendant une panne sans failover → RA-GRS / RA-GZRS.
- **Azure Files + RA-GRS** : non supporté ; SSD → LRS/ZRS seulement.
- **Point-in-time restore sur ADLS Gen2** : non supporté ; PITR + version-level WORM : incompatibles ; PITR ne ramène pas un conteneur supprimé (→ container soft delete).
- **WORM unlocked** : protège mais n'est **pas** conforme SEC 17a-4(f) → verrouiller.
- **Soft delete ≠ WORM** : un admin peut désactiver le soft delete ; seule l'immuabilité verrouillée résiste.
- **Event Hubs Basic + Capture** : Capture exige Standard, Premium ou Dedicated.
- **Synapse vs Fabric** : nouvelle plateforme analytique → Fabric ; existant Synapse dedicated pool → reste correct. Synapse Data Explorer (retiré) et Synapse Link for Cosmos DB (fermé au neuf) sont des réponses fausses en 2026–2027.
- **Cosmos DB for PostgreSQL** pour du neuf : non → PostgreSQL Flexible Server elastic clusters.
- **Azure Cache for Redis** dans une réponse « nouveau design » : préférer **Azure Managed Redis**.

## Exercice d'architecture

**Durée : 45–60 min.** Lis l'étude de cas, prends chaque décision par écrit avec une justification d'une ligne, puis compare avec la solution.

### Étude de cas : Northwind Outfitters

**Contexte.** Northwind Outfitters vend du matériel outdoor dans 14 pays (Europe, Amérique du Nord, Asie). Siège à Lyon, datacenter on-prem en fin de contrat dans 12 mois. Équipe IT réduite : la direction exige de **minimiser l'administration** et de **maîtriser les coûts**.

**Existant on-prem**
1. **ERP** : SQL Server 2019 Enterprise, 3 bases (Finance, Stock, Achats, 5 TB au total). Des **jobs SQL Server Agent** calculent les réapprovisionnements chaque nuit ; des procédures font des **requêtes cross-database** entre Stock et Achats ; un assembly **CLR** calcule les taxes. Licences SQL Server Enterprise avec Software Assurance.
2. **Gestion d'entrepôt (WMS)** d'un éditeur : SQL Server 2014, l'éditeur exige son **agent de supervision installé sur le serveur de base** et refuse tout PaaS.
3. **Portail partenaires** : 250 petites bases (une par revendeur, 2–10 GB), chacune peu utilisée, pics à des heures différentes selon le fuseau du revendeur.

**Nouveaux besoins**
4. **Catalogue produits mondial** : 2 millions de fiches JSON au schéma variable. Lecture < 10 ms partout dans le monde. Les équipes merchandising de chaque continent **modifient le catalogue dans leur région**. Un merchandiser doit **toujours voir ses propres modifications** immédiatement ; un léger retard est acceptable pour les autres.
5. **Télémétrie IoT** : 40 000 capteurs de température dans les entrepôts et camions, ~20 000 événements/s. Alerte en moins d'une minute si la moyenne glissante sur 5 min dépasse un seuil (vaccins et produits sensibles). Les données brutes doivent être conservées pour l'analyse.
6. **Data lake et analytique** : l'équipe data (4 data engineers) utilise déjà **Spark, Delta Lake et MLflow** et doit industrialiser des modèles de prévision de demande avec une gouvernance centralisée des tables. Les données ERP doivent être chargées chaque nuit, y compris depuis un SQL Server qui **reste on-prem** 12 mois.
7. **Conformité** : les factures PDF et les extraits comptables doivent être conservés **7 ans en WORM** (règle d'audit interne alignée sur SEC 17a-4), **jamais supprimables, même par un administrateur**, rarement consultés, au **coût minimal**.
8. **Chiffrement** : toutes les données au repos (bases et stockage) doivent être chiffrées avec des **clés gérées par Northwind**, révocables. Les **numéros de carte** stockés dans la base Finance ne doivent être lisibles **ni par les DBA ni par les opérateurs cloud**, mais l'application doit encore filtrer sur ces colonnes (égalité et recherche partielle).

**Décisions à prendre**
- D1 — Plateforme de l'ERP (et tier).
- D2 — Plateforme du WMS.
- D3 — Plateforme du portail partenaires.
- D4 — Stockage du catalogue : service, API, configuration régionale, cohérence, mode de capacité, clé de partition.
- D5 — Chaîne IoT : ingestion, traitement temps réel, conservation du brut.
- D6 — Data lake, orchestration et moteur analytique.
- D7 — Stockage de conformité WORM.
- D8 — Chiffrement et protection des colonnes sensibles.

<details><summary>Solution commentée</summary>

**D1 — ERP → Azure SQL Managed Instance, General Purpose (ou Next-gen GP), vCore avec Azure Hybrid Benefit.**
- SQL Agent, cross-database queries et CLR = fonctions d'instance → MI les supporte nativement, en PaaS (patchs, sauvegardes, HA gérés).
- 5 TB < 16 TB (GP) ; Next-gen GP si besoin d'IOPS réglables ou > 16 TB plus tard.
- AHB réutilise les licences Enterprise + SA → coût réduit ; réservation 3 ans possible.
- *Pourquoi pas SQL Database* : ni Agent (→ elastic jobs = réécriture), ni cross-DB, ni CLR.
- *Pourquoi pas SQL VM* : fonctionne, mais patchs/HA/sauvegardes à gérer → contraire à « minimiser l'administration ».
- *Pourquoi pas Business Critical* : aucune exigence de latence 1–2 ms ; 2,7× plus cher.

**D2 — WMS → SQL Server on Azure VM** (avec extension SQL IaaS Agent pour patchs/sauvegardes automatisés).
- L'éditeur exige un agent sur l'OS du serveur de base → seul l'IaaS donne accès à l'OS.
- *Pourquoi pas MI* : pas d'accès OS, l'éditeur refuse le PaaS.

**D3 — Portail partenaires → Azure SQL Database elastic pool (vCore General Purpose).**
- 250 petites bases aux pics décalés : le pool mutualise les vCores → bien moins cher que 250 bases provisionnées.
- *Pourquoi pas serverless* : économique pour une base intermittente, mais les bases ne peuvent pas partager de ressources (pas de serverless en pool) ; 250 minimums facturés.
- *Pourquoi pas MI* : aucune fonction d'instance nécessaire ; 100 bases max par instance GP.

**D4 — Catalogue → Azure Cosmos DB for NoSQL, multi-region writes, cohérence Session, autoscale, partition key `/productId`.**
- JSON au schéma variable, < 10 ms au P99 partout → Cosmos DB avec régions dans les 3 continents.
- Écriture régionale → **multi-region writes** (SLA de disponibilité 99,999 %).
- « Voir ses propres modifications, léger retard toléré pour les autres » = **Session** (défaut). Coût et latence proches d'Eventual.
- *Pourquoi pas Strong* : interdit avec multi-region writes. *Bounded staleness* : anti-pattern en multi-write, lectures 2× RU. *Eventual* : pas de read-your-writes.
- **Autoscale** : trafic e-commerce variable avec pics prévisibles (soldes). *Serverless* impossible (une seule région).
- `/productId` : forte cardinalité, répartition homogène. Une clé `/category` créerait des partitions chaudes.
- *Pourquoi pas API MongoDB / Azure DocumentDB* : pas d'app MongoDB existante → API native.

**D5 — IoT → IoT Hub (ou Event Hubs) → Azure Stream Analytics ; Event Hubs Capture → ADLS Gen2.**
- 40 000 appareils à identifier et piloter → **IoT Hub** (identité par appareil) ; si seule l'ingestion compte, Event Hubs Standard/Premium (compatible Kafka).
- Moyenne glissante sur 5 min, alerte < 1 min = fenêtre **hopping/sliding** en SQL → **Stream Analytics**, géré et low-code.
- Brut conservé : **Capture** (Avro) vers le lac, sans code et sans consommer le quota d'egress. Pas en tier Basic.
- *Pourquoi pas Azure Functions seul* : sans état, pas de fenêtrage natif. *Databricks Structured Streaming* : possible mais surdimensionné pour une simple agrégation. *ADX / Eventhouse* : excellent pour explorer l'historique en KQL (option complémentaire), mais le besoin ici est une alerte en continu.

**D6 — Lac et analytique → ADLS Gen2 (ZRS, Delta), Azure Data Factory + Self-hosted IR, Azure Databricks avec Unity Catalog.**
- **ADLS Gen2** : hierarchical namespace, ACL POSIX, Delta/Parquet ; ZRS recommandé pour les data lakes. Lifecycle Hot → Cool → Cold pour les zones anciennes.
- **ADF** : sources Azure (MI) et SQL Server resté on-prem via **Self-hosted Integration Runtime**, facturation à l'usage.
- **Azure Databricks** : Spark + Delta + MLflow déjà maîtrisés, **Unity Catalog** pour la gouvernance centralisée des tables et des modèles.
- *Pourquoi pas Synapse* : pas d'investissement neuf conseillé, Fabric est la plateforme stratégique ; Spark Synapse sans MLflow/Unity Catalog natifs.
- *Pourquoi pas Fabric seul* : valable si l'entreprise voulait une plateforme SaaS unique orientée BI ; ici la priorité est l'ingénierie ML sur Spark déjà en place. Fabric/Power BI peuvent consommer les tables Delta en aval (raccourcis OneLake ou mirroring de Unity Catalog).

**D7 — Conformité → compte GPv2 dédié (sans HNS) en GRS, immutable storage container-level, time-based retention 7 ans (2 557 jours) verrouillée, lifecycle vers Archive.**
- **Locked time-based retention** = WORM conforme SEC 17a-4(f) ; personne, même un Owner, ne peut supprimer ou raccourcir.
- Lifecycle : Cool à 30 j → **Archive** à 90–180 j ; l'immuabilité fonctionne sur tous les tiers.
- **GRS** (ou LRS) car **Archive n'existe pas en ZRS/GZRS** ; GRS ajoute la protection régionale pour des archives légales.
- Soft delete activé **avant** l'immuabilité ; resource lock CanNotDelete sur le compte.
- *Pourquoi pas PITR / versioning seuls* : supprimables par un admin, pas du WORM ; PITR est d'ailleurs incompatible avec la version-level immutability.
- *Pourquoi pas le lac ADLS Gen2* : la version-level WORM n'y est pas supportée, et on sépare les exigences de redondance/coût.

**D8 — Chiffrement → TDE avec CMK (Key Vault, purge protection) sur MI/SQL DB/VM, CMK sur les comptes de stockage et Cosmos DB ; Always Encrypted with secure enclaves (VBS) pour les numéros de carte.**
- **CMK** = clés gérées par Northwind, rotation et **révocation** possibles ; Key Vault avec soft delete + **purge protection** (obligatoire pour TDE CMK).
- **Always Encrypted** : chiffrement côté client, clés hors du moteur → ni les DBA ni l'opérateur ne voient la donnée.
- Filtres en égalité + recherche partielle (LIKE) → **secure enclaves**. Choisir **VBS** : SGX/DC-series en fin de support au 31/10/2027.
- *Disponibilité sur MI à vérifier* : la page de référence des enclaves vise Azure SQL Database. Si non supporté sur MI, Always Encrypted **déterministe** permet l'égalité seulement, ou on isole la table cartes en SQL Database.
- *Pourquoi pas DDM* : simple masquage, un privilégié lit tout. *TDE seul* : données en clair pour qui interroge.

</details>

## Questions d'entraînement

**Q1.** *(Skill: Recommend a solution for storing relational data)*
You plan to migrate an on-premises SQL Server 2017 instance that hosts four databases. The databases use SQL Server Agent jobs, Service Broker, and cross-database transactions. You need to minimize administrative effort and code changes. What should you recommend?
- A. Azure SQL Database single databases in the Hyperscale tier
- B. Azure SQL Database elastic pool
- C. Azure SQL Managed Instance
- D. SQL Server on Azure Virtual Machines

<details><summary>Réponse</summary>

**C.** MI supporte SQL Agent, Service Broker et les transactions cross-database dans l'instance, en PaaS.
- A et B : SQL Database ne supporte ni Agent (→ elastic jobs), ni Service Broker, ni les transactions cross-database → réécriture.
- D : techniquement compatible mais patchs, HA et sauvegardes restent à ta charge → ne minimise pas l'administration.
</details>

**Q2.** *(Skill: Recommend a database service tier and compute tier)* — **Select TWO.**
Which two statements about the serverless compute tier of Azure SQL Database are true?
- A. It is available in the General Purpose and Hyperscale service tiers.
- B. It is available in the Business Critical service tier.
- C. Compute is billed per second based on usage.
- D. It is available in the DTU purchasing model.
- E. Databases in an elastic pool can use serverless compute.

<details><summary>Réponse</summary>

**A et C.**
- B : faux, pas de serverless en Business Critical.
- D : faux, serverless = vCore uniquement.
- E : faux, serverless concerne les **single databases** ; plusieurs bases → pool provisionné.
- À retenir : l'auto-pause est GA en GP, en preview en Hyperscale.
</details>

**Q3.** *(Skill: Recommend a solution for database scalability)*
A 45-TB OLTP database grows 2 TB per month. Restores must complete in minutes regardless of size. The analytics team needs to run heavy read-only queries on a replica sized independently from the primary, without affecting high availability. What should you recommend?
- A. Business Critical with read scale-out
- B. Hyperscale with named replicas
- C. General Purpose with active geo-replication
- D. Sharding across General Purpose databases by using elastic database tools

<details><summary>Réponse</summary>

**B.** Hyperscale va jusqu'à 128 TB, avec des sauvegardes/restaurations par snapshots quasi instantanées. Les **named replicas** (jusqu'à 30) ont un compute indépendant et ne servent pas au basculement HA.
- A : BC est limité à 4 TB ; le réplica lisible a la même taille que le primaire.
- C : GP est limité à 4 TB ; un géo-secondaire sert d'abord au DR.
- D : complexité applicative inutile puisque Hyperscale absorbe la taille.
</details>

**Q4.** *(Skill: Recommend a solution for data protection)*
A database stores national ID numbers. Database administrators and Azure operators must never see plaintext values. The application must support equality and pattern-matching (LIKE) queries on the column. What should you include in the solution?
- A. Dynamic Data Masking
- B. Transparent Data Encryption with a customer-managed key
- C. Always Encrypted with secure enclaves
- D. Row-Level Security

<details><summary>Réponse</summary>

**C.** Always Encrypted chiffre côté client : le moteur et les DBA ne voient jamais le clair. Les **enclaves** (préférer **VBS**, SGX en fin de support le 31/10/2027) permettent LIKE, comparaisons de plages et tri.
- A : simple masquage à l'affichage, contournable par un privilégié.
- B : chiffrement au repos ; une requête autorisée retourne le clair.
- D : filtre des **lignes**, ne protège pas une colonne.
</details>

**Série Oui/Non (Q5–Q7)** *(Skill: Recommend a data solution for protection and durability)*
Your company must retain audit log files for seven years. The files must be immutable and must not be deletable by anyone, including administrators, until the retention period ends. The files are rarely read. You need to minimize storage costs. Each question presents a different solution.

**Q5.** Solution: You create a general-purpose v2 storage account that uses **ZRS**, configure a locked time-based retention policy on the container, and add a lifecycle management rule that moves blobs to the **Archive** tier after 30 days. Does this meet the goal?

<details><summary>Réponse</summary>

**Non.** Le tier **Archive n'est pas supporté en ZRS/GZRS/RA-GZRS** : la règle de lifecycle vers Archive ne peut pas s'appliquer, l'objectif de coût minimal n'est pas atteint. Il faut un compte LRS, GRS ou RA-GRS.
</details>

**Q6.** Solution: You create a general-purpose v2 storage account that uses **GRS**, configure a container-level time-based retention policy of seven years, **lock** the policy, and add a lifecycle management rule that moves blobs to the Archive tier after 90 days. Does this meet the goal?

<details><summary>Réponse</summary>

**Oui.** Une politique **verrouillée** empêche toute suppression ou réduction de la rétention, même par un admin (conforme SEC 17a-4(f)). L'immuabilité est compatible avec tous les tiers, et GRS supporte Archive. Coût minimal, avec en prime une copie dans une autre région.
</details>

**Q7.** Solution: You create a general-purpose v2 storage account that uses LRS and enable **blob versioning**, **blob soft delete** with a 365-day retention, and **point-in-time restore**. Does this meet the goal?

<details><summary>Réponse</summary>

**Non.** Versioning, soft delete et PITR protègent des erreurs, pas des admins : un administrateur peut désactiver ces fonctions ou purger les données. Le soft delete est en plus limité à 365 jours. Seul l'**immutable storage** (time-based retention verrouillée) fournit du WORM.
</details>

**Q8.** *(Skills: Recommend a solution for data integration / for data analysis)* — **Match each requirement to the most appropriate service.** Each service may be used once, more than once, or not at all.

Requirements:
1. Ingest millions of events per second from Kafka producers without code changes.
2. Calculate 5-minute rolling averages over a stream by using a SQL-like language, with minimal management.
3. Run interactive KQL queries over billions of log and time-series records.
4. Copy data nightly from an on-premises SQL Server to ADLS Gen2, paying per use.
5. Build Delta Lake pipelines and ML models with MLflow and centralized governance by using Unity Catalog.

Services: Azure Data Factory · Azure Event Hubs · Azure Stream Analytics · Azure Data Explorer · Azure Databricks · Azure Service Bus

<details><summary>Réponse</summary>

1 → **Event Hubs** (endpoint compatible Kafka). Service Bus = messagerie transactionnelle, pas du streaming massif.
2 → **Stream Analytics** (fenêtres hopping/sliding en SQL, service géré).
3 → **Azure Data Explorer** (ou Eventhouse dans Fabric), moteur KQL fait pour les logs et séries temporelles.
4 → **Azure Data Factory** avec **Self-hosted Integration Runtime**, facturation à l'usage. Fabric Data Factory exigerait une capacité Fabric.
5 → **Azure Databricks** (Delta, MLflow, Unity Catalog natifs).
Service Bus n'est utilisé nulle part.
</details>

**Q9.** *(Skill: Recommend a solution for storing semi-structured data)*
An Azure Cosmos DB for NoSQL account is configured with **multi-region writes** across three regions. Users must always read their own updates. You need the lowest possible read latency and RU cost beyond that requirement. Which consistency level should you configure?
- A. Strong
- B. Bounded staleness
- C. Session
- D. Eventual

<details><summary>Réponse</summary>

**C. Session.** Elle garantit le read-your-writes par session (session token), avec des lectures sur un seul réplica (coût ≈ Eventual). C'est le niveau par défaut.
- A : impossible avec multi-region writes.
- B : anti-pattern en multi-write, et lectures à 2× RU.
- D : moins cher, mais aucune garantie de lire ses propres écritures.
</details>

**Q10.** *(Skill: Recommend a solution for storing unstructured data)* — **Select TWO.**
You are migrating a Windows file server that uses NTFS permissions. Branch offices must keep a local cache of frequently used files, and older files must be tiered to the cloud. Users authenticate with on-premises Active Directory. Costs must be minimized. Which two components should you recommend?
- A. Azure Files SMB share with AD DS authentication
- B. Azure File Sync
- C. Azure Blob Storage with NFS 3.0
- D. Azure NetApp Files
- E. ADLS Gen2 with POSIX ACLs

<details><summary>Réponse</summary>

**A et B.** Azure Files SMB garde les ACL NTFS et accepte l'authentification Kerberos AD DS. **Azure File Sync** fournit le cache local en agence et le **cloud tiering**, et ne fonctionne qu'avec Azure Files.
- C : protocole NFS, pas de sémantique Windows.
- D : NAS haute performance, plus cher, et non compatible avec File Sync.
- E : ACL POSIX pour l'analytique, pas un serveur de fichiers Windows.
</details>

**Q11.** *(Skill: Recommend a data storage solution to balance features, performance, and costs)*
A new internal app uses Azure Cosmos DB for NoSQL in a single region. Traffic is sporadic: a few bursts per day and idle the rest of the time. Average traffic is less than 5% of peak. You need to minimize cost. What should you configure?
- A. Provisioned throughput, manual 400 RU/s
- B. Autoscale throughput with a maximum of 4,000 RU/s
- C. Serverless account
- D. Serverless account with an additional read region

<details><summary>Réponse</summary>

**C.** Le serverless facture seulement les RU consommées. C'est le cas cible : trafic intermittent, ratio moyenne/pic < 10 %, une seule région.
- A : facturé 24 h/24 même au repos.
- B : facturé au minimum 10 % du max (400 RU/s) chaque heure.
- D : impossible, un compte serverless ne peut pas avoir d'autre région.
</details>

**Q12.** *(Skill: Recommend a solution for data analysis)*
A company runs an Azure Synapse Analytics dedicated SQL pool and Power BI. Leadership wants a single SaaS analytics platform with one copy of data in a unified lake, integrated Power BI, real-time analytics, and minimal infrastructure management for all new analytics projects. What should you recommend?
- A. Create a new Azure Synapse Analytics workspace with Data Explorer pools.
- B. Microsoft Fabric, migrating the dedicated SQL pool to Fabric Data Warehouse.
- C. Azure HDInsight with Apache Spark and Kafka.
- D. Azure SQL Database Hyperscale with named replicas.

<details><summary>Réponse</summary>

**B.** Fabric est la plateforme SaaS unifiée (OneLake, Warehouse, Eventhouse, Power BI) et la « strategic platform for new analytics innovation » de Microsoft. Des migration assistants existent pour les dedicated SQL pools.
- A : Synapse Data Explorer a été retiré le 7/10/2025, et un nouveau workspace Synapse va à contre-courant de la recommandation.
- C : IaaS managé, administration plus lourde, pas de plateforme unifiée.
- D : base OLTP/HTAP, pas une plateforme analytique.
</details>

## Auto-test
1. Une app SaaS héberge 300 bases clients, chacune très peu utilisée sauf à des moments différents. Coût minimal ?
<details><summary>Réponse</summary><b>SQL Database elastic pool</b> (les bases partagent les ressources du pool ; le serverless n'existe pas en pool).</details>

2. Migration d'un SQL Server 2016 qui utilise SQL Agent et des requêtes inter-bases, administration minimale.
<details><summary>Réponse</summary><b>Azure SQL Managed Instance</b>.</details>

3. Base de dev utilisée quelques heures par jour à des moments imprévisibles, coût minimal.
<details><summary>Réponse</summary>SQL Database <b>vCore General Purpose serverless</b> avec auto-pause (délai minimum 15 min).</details>

4. App mondiale Cosmos DB : l'utilisateur doit toujours voir ses propres modifications, coût et latence les plus bas possible au-delà de ça.
<details><summary>Réponse</summary>Cohérence <b>Session</b> (niveau par défaut).</details>

5. Des fichiers de logs doivent être conservés 7 ans, non modifiables, et ne sont presque jamais relus.
<details><summary>Réponse</summary>Blob avec <b>immutable storage</b> (rétention temporelle <b>verrouillée</b>) + <b>lifecycle policy</b> vers <b>Archive</b>, sur un compte <b>LRS/GRS/RA-GRS</b> (pas ZRS/GZRS).</details>

## Sources
- Guide d'étude AZ-305 (skills measured as of April 17, 2026) : https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305
- vCore purchasing model – Azure SQL Database : https://learn.microsoft.com/en-us/azure/azure-sql/database/service-tiers-sql-database-vcore
- Hyperscale service tier : https://learn.microsoft.com/en-us/azure/azure-sql/database/service-tier-hyperscale
- Serverless compute tier : https://learn.microsoft.com/en-us/azure/azure-sql/database/serverless-tier-overview
- Features comparison SQL Database vs Managed Instance : https://learn.microsoft.com/en-us/azure/azure-sql/database/features-comparison
- vCore purchasing model – SQL Managed Instance : https://learn.microsoft.com/en-us/azure/azure-sql/managed-instance/service-tiers-managed-instance-vcore
- Availability through local and zone redundancy – SQL Database : https://learn.microsoft.com/en-us/azure/azure-sql/database/high-availability-sla-local-zone-redundancy
- Always Encrypted with secure enclaves – getting started : https://learn.microsoft.com/en-us/azure/azure-sql/database/always-encrypted-enclaves-getting-started
- Cosmos DB consistency levels : https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels
- Cosmos DB documentation hub (APIs, Azure DocumentDB) : https://learn.microsoft.com/en-us/azure/cosmos-db/
- Cosmos DB serverless : https://learn.microsoft.com/en-us/azure/cosmos-db/serverless
- Cosmos DB service quotas (20 GB par partition logique, 10 000 RU/s, item 2 MB) : https://learn.microsoft.com/en-us/azure/cosmos-db/concepts-limits
- Cosmos DB for PostgreSQL (retirement path) : https://learn.microsoft.com/en-us/azure/cosmos-db/postgresql/introduction
- Synapse Link for Cosmos DB (no longer for new projects) : https://learn.microsoft.com/en-us/azure/cosmos-db/synapse-link
- Blob access tiers : https://learn.microsoft.com/en-us/azure/storage/blobs/access-tiers-overview
- Archive rehydration : https://learn.microsoft.com/en-us/azure/storage/blobs/archive-rehydrate-overview
- Azure Storage redundancy : https://learn.microsoft.com/en-us/azure/storage/common/storage-redundancy
- Immutable storage for blobs : https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-storage-overview
- Point-in-time restore for block blobs : https://learn.microsoft.com/en-us/azure/storage/blobs/point-in-time-restore-overview
- Plan an Azure Files deployment : https://learn.microsoft.com/en-us/azure/storage/files/storage-files-planning
- Choose an analytical data store : https://learn.microsoft.com/en-us/azure/architecture/data-guide/technology-choices/analytical-data-stores
- Choose a data pipeline orchestration technology : https://learn.microsoft.com/en-us/azure/architecture/data-guide/technology-choices/pipeline-orchestration-data-movement
- Choose a stream processing technology : https://learn.microsoft.com/en-us/azure/architecture/data-guide/technology-choices/stream-processing
- Event Hubs Capture : https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-capture-overview
- Synapse Spark 3.5 runtime (statut Synapse, Fabric stratégique) : https://learn.microsoft.com/en-us/azure/synapse-analytics/spark/apache-spark-35-runtime
- Upgrade Synapse pipelines to Fabric Data Factory : https://learn.microsoft.com/en-us/azure/data-factory/how-to-upgrade-your-azure-synapse-analytics-pipelines-to-fabric-data-factory
- Migrate Synapse Data Explorer to Fabric (retrait 7/10/2025) : https://learn.microsoft.com/en-us/fabric/real-time-intelligence/migrate-synapse-data-explorer
- Azure Cache for Redis retirement FAQ : https://learn.microsoft.com/en-us/azure/azure-cache-for-redis/retirement-faq
