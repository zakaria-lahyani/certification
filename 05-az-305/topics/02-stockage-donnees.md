# Stockage des données — 20–25 %
> AZ-305 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-02)

## Le principe
- **En une phrase :** Choisir le stockage selon la forme des données et la façon d'y accéder, puis ajouter seulement la protection et la redondance exigées.
- **L'image à retenir :** Un déménagement : on choisit d'abord le contenant (armoire SQL, cartons JSON Cosmos DB, entrepôt Blob), puis l'assurance (chiffrement, WORM) et le nombre de garde-meubles (LRS → GZRS).
- **La question à se poser à l'examen :** « Quelle contrainte de l'énoncé élimine les autres options ? » Une fonction d'instance, « intermittent », « même les admins », « Archive » ou « Kafka » tranche presque toujours.

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Accès à l'OS, agent tiers sur le serveur, SSRS local | **SQL Server sur VM** (seul l'IaaS donne l'OS) |
| SQL Agent, cross-database, CLR, administration minimale | **SQL Managed Instance** (fonctions d'instance en PaaS) |
| Des centaines de bases aux pics décalés | **Elastic pool** (ressources mutualisées, pas de serverless) |
| Base intermittente, facturation à la seconde | **Serverless** GP ou Hyperscale (jamais Business Critical) |
| Plus de 4 TB, restauration rapide, named replicas | **Hyperscale** (jusqu'à 128 TB) |
| « Même les DBA ne doivent pas voir la colonne » | **Always Encrypted** ; LIKE → enclaves VBS sur **SQL Database** (pas sur MI) |
| Documents JSON mondiaux, voir ses propres écritures | **Cosmos DB for NoSQL**, cohérence **Session** |
| Écrire dans plusieurs régions, 99,999 % en écriture | **Multi-region writes** (jamais Strong) |
| Spark, ACL POSIX, data lake | **ADLS Gen2** (HNS : ni versioning, ni PITR, ni object replication) |
| Partage SMB Windows, cache en agence | **Azure Files + Azure File Sync** |
| WORM réglementaire au coût minimal | **Immutable storage verrouillé** + Archive en **LRS/GRS** |
| Lire le secondaire pendant une panne, sans failover | **RA-GRS / RA-GZRS** |
| Millions d'événements/s (Kafka) ; moyenne glissante en SQL | **Event Hubs** ; **Stream Analytics** |
| Plateforme SaaS unique ; Spark, Delta, MLflow | **Microsoft Fabric** ; **Azure Databricks** |

## Fiches détaillées par sujet
- [Relationnel](02-stockage-donnees/01-relationnel.md) — SQL Database vs Managed Instance vs SQL sur VM, elastic pools, scalabilité et sharding, PostgreSQL/MySQL
- [Tiers SQL](02-stockage-donnees/02-tiers-sql.md) — DTU vs vCore, AHB et réservations, General Purpose / Business Critical / Hyperscale, serverless
- [Protection SQL](02-stockage-donnees/03-protection-sql.md) — TDE et CMK, Always Encrypted et enclaves (pas sur MI), DDM, RLS, ledger, audit, Defender
- [Cosmos DB](02-stockage-donnees/04-cosmos-db.md) — API, cinq niveaux de cohérence, SLA par configuration, provisioned/autoscale/serverless, partitionnement, multi-tenant
- [Non structuré](02-stockage-donnees/05-non-structure.md) — Blob, ADLS Gen2, Azure Files et File Sync, NetApp Files, disques, tiers d'accès et réhydratation
- [Protection blobs](02-stockage-donnees/06-protection-blobs.md) — soft delete, versioning, PITR, WORM locked et legal hold, object replication (pas sur HNS), Azure Backup
- [Redondance](02-stockage-donnees/07-redondance.md) — LRS/ZRS/GRS/GZRS et RA, Archive et Smart tier, failover, conversion, redondance par service
- [Intégration analyse](02-stockage-donnees/08-integration-analyse.md) — Data Factory et IR, Event Hubs/IoT Hub, Stream Analytics, Fabric, Databricks, Data Explorer

## Ce qu'il faut maîtriser

> Guide d'étude consulté le 20/12/2026 : « Skills measured as of April 17, 2026 » (page mise à jour le 30/11/2026, pas de nouvelle version des compétences). Domaine 2 = 3 blocs : **relationnel** (4 puces), **semi-structuré / non structuré** (4 puces), **intégration de données** (2 puces).

### 1. Relationnel : quel service ? *(Recommend a solution for storing relational data)*
- Trois questions dans l'ordre : besoin de l'**OS** → **SQL Server sur VM** ; fonctions d'**instance** (SQL Agent, cross-database, CLR, Service Broker, Database Mail, linked servers, DTC, restore .bak) → **Managed Instance** ; sinon → **SQL Database** (single, elastic pool ou Hyperscale).
- SQL Database a des substituts : **elastic jobs** pour l'Agent, elastic query (preview) pour le cross-database, **BACPAC** au lieu des .bak. Elle a l'**active geo-replication** (4 secondaires) ; MI n'a que le **failover group**.
- Tailles max : SQL Database 4 TB (GP/BC) et **128 TB** (Hyperscale) ; MI 16 TB, **32 TB** en Next-gen GP ; VM 256 TB.
- Autour : packages SSIS → **Azure-SSIS IR** ; PostgreSQL/MySQL → **Flexible Server** ; PostgreSQL distribué → **elastic clusters** (Cosmos DB for PostgreSQL en voie de retrait) ; **SQL Data Sync** retiré le 30/09/2027.
- Matrice complète SQL Database / MI / VM : [Relationnel](02-stockage-donnees/01-relationnel.md).

### 2. Modèle d'achat et tiers *(Recommend a database service tier and compute tier)*

| | General Purpose | Business Critical | Hyperscale |
|---|---|---|---|
| Pour qui | Budget, charges courantes | Latence 1–2 ms, In-Memory OLTP | Défaut recommandé du neuf (OLTP, HTAP) |
| Stockage | Distant, 5–10 ms, 4 TB | SSD local, 4 TB | Découplé, 10 GB–128 TB |
| Lecture | Aucun réplica lisible | 1 réplica lisible gratuit | 0–4 réplicas HA + 30 named replicas |
| Serverless | Oui | **Non** | Oui (auto-pause en preview) |
| Azure Hybrid Benefit | Oui | Oui | Non (nouvelles bases) |

- **DTU** = ni AHB, ni réservation, ni serverless. **vCore** ouvre tout.
- **Serverless** = une base single intermittente (à la seconde, auto-pause dès 15 min en GP). Plusieurs bases intermittentes → **elastic pool** provisionné.
- BC + active geo-replication : **RPO 5 s, RTO 30 s**. Hyperscale → GP seulement **sous 45 jours**. MI : GP, Next-gen GP, BC ; ni serverless ni Hyperscale.
- Détail des tiers, matériel et paramètres : [Tiers SQL](02-stockage-donnees/02-tiers-sql.md).

### 3. Scalabilité *(Recommend a solution for database scalability)*
- **Scale up** en ligne ; **read scale-out** (`ApplicationIntent=ReadOnly`) en Premium, BC et Hyperscale, jamais en GP ; **named replicas** Hyperscale pour isoler des rapports lourds ; géo-secondaires pour lire dans d'autres régions.
- Une base qui grossit vite → **Hyperscale** avant tout **sharding** (Elastic Database tools : shard map manager, split-merge, elastic jobs), qui reste le dernier recours.
- PostgreSQL : read replicas ou elastic clusters. Détail : [Relationnel](02-stockage-donnees/01-relationnel.md).

### 4. Protection des données relationnelles *(Recommend a solution for data protection)*

| Exigence | Fonction |
|---|---|
| Chiffrer au repos bases, logs et sauvegardes | **TDE** (par défaut) ; « nos clés » → **CMK** dans Key Vault / Managed HSM (soft delete + purge protection) |
| Même les DBA et l'opérateur cloud ne voient pas la colonne | **Always Encrypted** (chiffrement côté client) |
| Idem + LIKE, plages, tri | **Enclaves VBS** sur **SQL Database** ; sur **MI**, pas d'enclave → égalité seulement (deterministic) |
| Masquer à l'affichage sans changer l'app | **Dynamic Data Masking** (pas du chiffrement) |
| Un tenant ne voit que ses lignes | **Row-Level Security** |
| Preuve de non-altération, même par un admin | **Ledger** |
| Tracer ; détecter injection et accès anormaux | **Auditing** ; **Defender for SQL** |
| Ni Internet ni login SQL | **Private endpoint** + **Microsoft Entra-only authentication** |

Enclaves **SGX** (DC-series) : fin de support le 31/10/2027 → VBS. Détail : [Protection SQL](02-stockage-donnees/03-protection-sql.md).

### 5. Semi-structuré : Cosmos DB *(Recommend a solution for storing semi-structured data)*
- **API** choisie à la création : **NoSQL** pour le neuf ; **Gremlin** pour un graphe ; MongoDB (RU), Cassandra, Table pour une application existante ; MongoDB en modèle vCore = **Azure DocumentDB** (ex-« Cosmos DB for MongoDB vCore », service distinct).
- **Cohérence**, de la plus forte à la plus faible : Strong (jamais de lecture périmée, interdit en multi-write), Bounded staleness (retard borné K/T), **Session** (défaut, read-your-writes), Consistent prefix (ordre respecté), Eventual (le moins cher). Strong et Bounded lisent à **2× RU**.
- **Capacité** : provisionné pour le stable, **autoscale** (10 % à 100 % du max) pour le variable, **serverless** pour l'intermittent mais **une seule région**.
- **Partition key** à forte cardinalité, présente dans les filtres ; partition logique limitée à 20 GB et 10 000 RU/s → **hierarchical partition keys** pour un gros tenant. Multi-tenant : clé par tenant (B2C) ou compte par tenant (B2B).
- **SLA** : 99,99 % en une région, 99,995 % avec zones ; en multi-région, 99,999 % en lecture, mais **99,999 % en écriture seulement avec multi-region writes**.
- Analytique sans ETL : **mirroring Fabric** (Synapse Link fermé aux nouveaux projets). Détail : [Cosmos DB](02-stockage-donnees/04-cosmos-db.md).

### 6. Non structuré : quel service ? *(Recommend a solution for storing unstructured data)*
- Objets en HTTP → **Blob** (GPv2) ; data lake, ACL POSIX → **ADLS Gen2** (HNS, irréversible) ; latence faible constante → **premium block blobs** (sans tiers).
- Partage SMB (ACL NTFS) ou NFS 4.1 → **Azure Files** ; cache en agence et cloud tiering → **Azure File Sync** ; NAS sub-ms (SAP HANA, HPC) → **Azure NetApp Files**.
- Disques de VM : **Premium SSD v2** ou **Ultra Disk** (LRS, pas OS) ; SAN iSCSI partagé → **Elastic SAN**.
- Tiers : Hot, **Cool 30 j**, **Cold 90 j**, **Archive 180 j** hors ligne (réhydratation jusqu'à 15 h ; le lifecycle ne réhydrate pas) ; **Smart tier** (GA) en ZRS/GZRS/RA-GZRS seulement.
- Redondance : LRS (rack), **ZRS** (zone), **GRS** (région, asynchrone), **GZRS** (zone et région) ; **RA-** = lecture du secondaire sans failover ; **Archive interdit en ZRS/GZRS/RA-GZRS** ; Azure Files sans RA ; données interdites hors de la région → **ZRS** ou LRS.
- Détail : [Non structuré](02-stockage-donnees/05-non-structure.md) et [Redondance](02-stockage-donnees/07-redondance.md).

### 7. Équilibrer fonctionnalités, performance et coût *(balance features, performance, and costs)*
- Rarement lu, coût minimal → **Archive** en LRS/GRS ; rarement lu mais lisible immédiatement → **Cold**.
- Clé-valeur simple au budget serré → **Table Storage** ; latence garantie ou distribution mondiale → Cosmos DB for Table.
- Cosmos DB : trafic irrégulier mono-région → **serverless** ; pics prévisibles ou multi-région → **autoscale**.
- SQL : base intermittente → **serverless GP** ; licences SQL Server existantes → **vCore + AHB** (+ réservations).
- Partage de fichiers peu sensible à la latence → Azure Files **HDD provisioned v2** ; base sur VM → Premium SSD v2.

### 8. Protection et durabilité des données non structurées *(protection and durability)*
- Socle : **resource lock**, **container soft delete**, **blob soft delete** (1–365 j) ; **versioning** contre les écrasements.
- Revenir à un instant T → **point-in-time restore** (versioning + change feed + soft delete ; Hot/Cool ; **pas sur HNS**).
- WORM réglementaire (SEC 17a-4(f)) → **time-based retention verrouillée** ; durée inconnue (litige) → **legal hold**. Compatible avec tous les tiers et toutes les redondances.
- Copie hors du compte → **Azure Backup vaulted** (10 ans) ; copie asynchrone vers un autre compte → **object replication** (versioning + change feed, **pas sur HNS**).
- « Nos clés » → **CMK** ; détection de malware → **Defender for Storage**. Détail : [Protection blobs](02-stockage-donnees/06-protection-blobs.md).

### 9. Intégration de données *(Recommend a solution for data integration)*
- Orchestration à l'usage, sources on-prem → **Azure Data Factory** + **Self-hosted IR** ; packages SSIS → **Azure-SSIS IR**. Fabric Data Factory exige une capacité Fabric.
- Réplication sans ETL de SQL DB, MI ou Cosmos DB vers l'analytique → **mirroring Fabric**.
- Millions d'événements/s, Kafka → **Event Hubs** (+ **Capture** en Avro, pas en Basic) ; identité et commandes par appareil → **IoT Hub** ; événements discrets → **Event Grid** ; catalogue et lignage → **Microsoft Purview**.

### 10. Analyse de données *(Recommend a solution for data analysis)* — ton terrain
- **Microsoft Fabric** : plateforme SaaS unifiée (OneLake, Lakehouse, Warehouse, Eventhouse, Power BI), « strategic platform » de Microsoft pour le neuf.
- **Azure Databricks** : Spark, Delta Lake, MLflow, Unity Catalog, équipe data engineering.
- **Stream Analytics** : SQL sur flux (fenêtres tumbling, hopping, sliding) ; **Azure Data Explorer / Eventhouse** : KQL interactif sur logs et séries temporelles.
- **Synapse** : supporté pour l'existant ; Synapse Data Explorer retiré le 7/10/2025, Synapse Link for Cosmos DB fermé au neuf. Hors domaine : Azure Cache for Redis → **Azure Managed Redis**.
- Détail : [Intégration analyse](02-stockage-donnees/08-integration-analyse.md).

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
      PITR et réplication sans HNS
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
- **« Qui touche l'OS prend la VM, qui veut l'Agent prend la MI, les autres prennent SQL Database. »**
  L'arbre relationnel en trois questions, dans l'ordre où il faut les poser.
- **« Le pool, c'est du covoiturage. »**
  Des bases qui ne roulent pas aux mêmes heures partagent la même voiture ; si toutes roulent en même temps, le pool ne rapporte rien.
- **« Serverless = sieste. »**
  La base s'endort quand personne ne vient (auto-pause) et se réveille à la première connexion : il faut une retry logic.
- **« Always Encrypted : le DBA est aveugle ; Masking : le DBA voit tout. »**
  Le contraste qui départage les deux réponses « confidentialité » ; TDE, lui, ne cache rien à un utilisateur autorisé.
- **« Sophie Boit Souvent des Cafés Expresso. »**
  Strong, Bounded staleness, Session, Consistent prefix, Eventual : du plus cohérent (et plus cher) au plus rapide (et moins cher).
- **« Le lac a des dossiers mais pas de mémoire. »**
  ADLS Gen2 (HNS) gagne de vrais répertoires mais perd versioning, PITR, WORM par version et object replication.
- **« Z comme Zéro Archive. »**
  Dès qu'il y a un Z (ZRS, GZRS, RA-GZRS), le tier Archive est interdit ; archiver → LRS ou GRS.
- **« Locked = loi. »**
  Seule une politique WORM verrouillée est conforme SEC 17a-4(f) ; unlocked = test.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 4 TB / 128 TB | Taille max SQL Database GP-BC / Hyperscale | Au-delà de 4 TB, Hyperscale |
| 16 TB / 32 TB | Taille max MI GP-BC / Next-gen GP | |
| 256 TB | Stockage max d'une instance SQL sur VM | |
| 100 / 500 | Bases max par MI GP-BC / Next-gen GP | |
| 2–128 / 2–192 | vCores GP-BC / Hyperscale | |
| 5–10 ms / 1–2 ms | Latence IO General Purpose / Business Critical | |
| 4 nœuds, ≈ 2,7× | Business Critical : 1 primaire + 3 secondaires, prix vs GP | Trois réplicas de plus |
| 0–4 / 30 | Réplicas HA / named replicas Hyperscale | |
| 4 | Géo-secondaires lisibles (active geo-replication, SQL DB) | |
| 5 s / 30 s | RPO / RTO garantis BC + active geo-replication | |
| 45 jours | Délai pour revenir d'Hyperscale vers GP | |
| 15 min / 60 min | Auto-pause min GP / Hyperscale (défaut 60, max 7 jours) | |
| 1–35 j, 7 par défaut | PITR Azure SQL Database (Basic : 1–7 j) ; LTR jusqu'à 10 ans | |
| 1,5× | Prix d'un eDTU de pool vs DTU single (vCore : même prix) | |
| 10 min | Délai max avant qu'une base devienne inaccessible après révocation de la CMK TDE | |
| 31/10/2027 | Fin de support des enclaves Intel SGX (DC-series) | |
| 30/09/2027 | Retraite de SQL Data Sync | |
| 2× RU | Lecture en Strong et Bounded staleness | « Ils lisent à deux » |
| 8 000 km | Distance au-delà de laquelle Strong est bloqué par défaut | |
| 100 000 écritures / 300 s | Bornes min de Bounded staleness en multi-région (10 / 5 s en mono-région) | |
| < 15 min / < 240 min | RPO Cosmos multi-région (hors Strong) / mono-région | |
| 20 GB, 10 000 RU/s, 2 MB | Partition logique (stockage, débit), taille d'item | |
| 3 niveaux | Hierarchical partition keys (API NoSQL) | |
| 10 %–100 % | Plage de l'autoscale Cosmos DB | |
| < 10 % | Ratio moyenne/pic qui justifie le serverless Cosmos DB | |
| 99,99 / 99,995 / 99,999 % | SLA Cosmos : une région / une région avec zones / multi-région (écriture 99,999 % seulement en multi-region writes) | |
| < 10 ms | Latence P99 Cosmos DB en lecture et en écriture | |
| 30 / 90 / 180 j | Durée min facturée Cool / Cold / Archive | |
| 15 h / < 1 h | Réhydratation Archive standard / haute priorité (< 10 GB) | |
| 10 GiB/h | Débit max de réhydratation haute priorité par compte | |
| 11 / 12 / 16 neuf | Durabilité LRS / ZRS / géo | |
| ≤ 15 min | RPO garanti par Geo priority replication (block blobs) | |
| 99 % en 15 min | Priority replication de l'object replication (même continent) | |
| 1–365 j | Rétention du blob soft delete (7 j min recommandés) | |
| 1–146 000 j | Time-based retention WORM ; 7 ans = 2 557 j | |
| 5 | Prolongations max d'une politique locked au niveau conteneur | |
| < 1 000 | Versions par blob recommandées au plus | |
| 360 j / 10 ans | Azure Backup for blobs operational / vaulted | |
| 256 TiB | Partage Azure Files en provisioned v2 | |
| 16 / 64 / 128 MiB/s par TiB | Azure NetApp Files Standard / Premium / Ultra | |
| 1 / 7 / 90 j | Rétention Event Hubs Basic / Standard / Premium-Dedicated | |
| 7/10/2025 | Retrait de Synapse Data Explorer | |

## Pièges d'examen
- **Managed Instance vs SQL on VM** : « minimize administrative effort » + fonctions d'instance → MI. VM seulement si OS, SSRS/SSAS local, FILESTREAM, version non supportée.
- **SQL Database + SQL Agent** : impossible → elastic jobs (SQL DB) ou MI. Une réponse « SQL Database single » avec un job Agent est fausse.
- **Serverless en Business Critical** : n'existe pas. « Latence minimale » + « intermittent » → choisir la contrainte prioritaire.
- **Serverless dans un elastic pool** : n'existe pas ; plusieurs bases intermittentes → **pool provisioned**.
- **DTU + Azure Hybrid Benefit, réservation ou serverless** : impossible. Et **nouvelle base Hyperscale + AHB** : non plus (pas de licence SQL facturée en Hyperscale).
- **Read scale-out en General Purpose** : n'existe pas → BC, Premium ou Hyperscale.
- **Hyperscale aller-retour** : retour vers GP seulement sous 45 jours ; pas de restauration d'un backup non-Hyperscale vers Hyperscale.
- **Active geo-replication sur MI** : non → failover group.
- **Dynamic Data Masking** n'empêche pas un admin de lire la donnée : « même les admins » → Always Encrypted.
- **TDE CMK ≠ Always Encrypted** : la CMK permet de révoquer l'accès au service, mais un utilisateur autorisé lit toujours en clair.
- **Enclaves sur Managed Instance** : non supportées. Sur MI, une colonne Always Encrypted n'accepte que l'égalité (deterministic) ; LIKE → SQL Database avec enclaves.
- **Enclaves SGX / DC-series** pour du neuf en 2027 : fin de support 31/10/2027 → **VBS**.
- **Strong + multi-region writes** : incompatibles. **Bounded staleness en multi-write** : anti-pattern.
- **« Cosmos DB multi-région = 99,999 % en écriture »** : faux ; avec une seule région d'écriture, l'écriture reste à 99,99 % (99,995 % avec zones). Il faut les multi-region writes.
- **Cosmos serverless + multi-région** : impossible (une seule région).
- **Archive + ZRS/GZRS** : non supporté ; « HA zonale » et « Archive » dans le même compte → GRS ou comptes séparés.
- **GRS ≠ lecture secondaire** : lire pendant une panne sans failover → RA-GRS / RA-GZRS (RA = Read Access).
- **Azure Files + RA-GRS** : non supporté ; SSD → LRS/ZRS seulement.
- **Point-in-time restore sur ADLS Gen2** : non supporté ; PITR + version-level WORM : incompatibles ; PITR ne ramène pas un conteneur supprimé (→ container soft delete).
- **Object replication sur ADLS Gen2** : non supporté → GZRS, AzCopy ou Data Factory.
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

**D8 — Chiffrement → TDE avec CMK (Key Vault, purge protection) sur MI, SQL DB et VM, CMK sur les comptes de stockage et Cosmos DB ; Always Encrypted pour les numéros de carte, avec un arbitrage sur la recherche partielle.**
- **CMK** = clés gérées par Northwind, rotation et **révocation** possibles ; Key Vault avec soft delete + **purge protection** (obligatoire pour TDE CMK).
- **Always Encrypted** : chiffrement côté client, clés hors du moteur → ni les DBA ni l'opérateur ne voient la donnée.
- Le piège du cas : la base Finance est sur **Managed Instance** (D1), et MI **ne supporte pas les secure enclaves**. Sur MI, aucun **LIKE** n'est possible sur une colonne chiffrée.
- Sur MI, le chiffrement **deterministic** permet seulement l'**égalité** : la recherche exacte d'un numéro de carte fonctionne, la recherche partielle non.
- Si la recherche partielle est obligatoire : placer la table des cartes dans **Azure SQL Database** avec **enclaves VBS** (colonne randomized, LIKE dans l'enclave). Choisir VBS : SGX/DC-series en fin de support au 31/10/2027.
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

**C.** Always Encrypted chiffre côté client : le moteur et les DBA ne voient jamais le clair. Les **enclaves** (préférer **VBS**, SGX en fin de support le 31/10/2027) permettent LIKE, comparaisons de plages et tri. Elles existent sur SQL Database et SQL Server, **pas sur Managed Instance**.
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

6. Une base sur SQL Managed Instance chiffre une colonne avec Always Encrypted ; l'application veut un LIKE sur cette colonne.
<details><summary>Réponse</summary>Impossible sur MI : <b>pas de secure enclaves</b>. Le chiffrement <b>deterministic</b> ne permet que l'égalité. Pour le LIKE, il faut <b>Azure SQL Database avec enclaves VBS</b>.</details>

7. Un compte Cosmos DB a trois régions mais une seule région d'écriture. Quel SLA prendre pour l'écriture dans un calcul composite ?
<details><summary>Réponse</summary><b>99,99 %</b> (99,995 % avec zones). Le 99,999 % en écriture exige les <b>multi-region writes</b> ; en lecture, le compte multi-région est déjà à 99,999 %.</details>

## Sources
- Guide d'étude AZ-305 (skills measured as of April 17, 2026) : https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305
- vCore purchasing model – Azure SQL Database : https://learn.microsoft.com/en-us/azure/azure-sql/database/service-tiers-sql-database-vcore
- Hyperscale service tier : https://learn.microsoft.com/en-us/azure/azure-sql/database/service-tier-hyperscale
- Serverless compute tier : https://learn.microsoft.com/en-us/azure/azure-sql/database/serverless-tier-overview
- Features comparison SQL Database vs Managed Instance : https://learn.microsoft.com/en-us/azure/azure-sql/database/features-comparison
- vCore purchasing model – SQL Managed Instance : https://learn.microsoft.com/en-us/azure/azure-sql/managed-instance/service-tiers-managed-instance-vcore
- Availability through local and zone redundancy – SQL Database : https://learn.microsoft.com/en-us/azure/azure-sql/database/high-availability-sla-local-zone-redundancy
- Always Encrypted with secure enclaves – getting started : https://learn.microsoft.com/en-us/azure/azure-sql/database/always-encrypted-enclaves-getting-started
- Always Encrypted with secure enclaves (produits supportés : SQL Server 2019+ et SQL Database) : https://learn.microsoft.com/en-us/sql/relational-databases/security/encryption/always-encrypted-enclaves
- Cosmos DB consistency levels : https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels
- Cosmos DB high availability (SLA par configuration) : https://learn.microsoft.com/en-us/azure/cosmos-db/high-availability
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
- Object replication (non supportée avec HNS) : https://learn.microsoft.com/en-us/azure/storage/blobs/object-replication-overview
- Blob Storage feature support (matrice HNS) : https://learn.microsoft.com/en-us/azure/storage/blobs/storage-feature-support-in-storage-accounts
- Plan an Azure Files deployment : https://learn.microsoft.com/en-us/azure/storage/files/storage-files-planning
- Choose an analytical data store : https://learn.microsoft.com/en-us/azure/architecture/data-guide/technology-choices/analytical-data-stores
- Choose a data pipeline orchestration technology : https://learn.microsoft.com/en-us/azure/architecture/data-guide/technology-choices/pipeline-orchestration-data-movement
- Choose a stream processing technology : https://learn.microsoft.com/en-us/azure/architecture/data-guide/technology-choices/stream-processing
- Event Hubs Capture : https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-capture-overview
- Synapse Spark 3.5 runtime (statut Synapse, Fabric stratégique) : https://learn.microsoft.com/en-us/azure/synapse-analytics/spark/apache-spark-35-runtime
- Upgrade Synapse pipelines to Fabric Data Factory : https://learn.microsoft.com/en-us/azure/data-factory/how-to-upgrade-your-azure-synapse-analytics-pipelines-to-fabric-data-factory
- Migrate Synapse Data Explorer to Fabric (retrait 7/10/2025) : https://learn.microsoft.com/en-us/fabric/real-time-intelligence/migrate-synapse-data-explorer
- Azure Cache for Redis retirement FAQ : https://learn.microsoft.com/en-us/azure/azure-cache-for-redis/retirement-faq
