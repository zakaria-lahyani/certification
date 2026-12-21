# Relationnel : quel service SQL choisir — AZ-305
> Fiche détaillée du sujet « Relationnel » de la mind map de [02 — Stockage des données](../02-stockage-donnees.md). Domaine officiel : **Design data storage solutions (20–25 %)** — *Recommend a solution for storing relational data* et *Recommend a solution for database scalability*.

## L'essentiel en 5 lignes
- Principe : plus on dépend de l'instance ou de l'OS, plus on descend vers l'IaaS ; sinon, SQL Database, le PaaS le plus géré.
- Besoin de l'OS (agent tiers, SSRS sur le serveur, FILESTREAM) → SQL Server sur VM ; fonctions d'instance (Agent, cross-database, CLR) → Managed Instance.
- Elastic pool : des bases aux pics non simultanés partagent eDTU ou vCores, facturés au pool ; pas de serverless dans un pool.
- Scalabilité : scale up, read scale-out (pas en GP), 4 géo-secondaires, 30 named replicas Hyperscale ; le sharding reste le dernier recours.
- Open source : PostgreSQL et MySQL Flexible Server ; PostgreSQL distribué → elastic clusters, car Cosmos DB for PostgreSQL est en voie de retrait.

## Vue d'ensemble : les trois produits Azure SQL

Positionnement Microsoft : SQL Database apporte les « latest stable SQL Server features » ; Managed Instance offre « almost 100% feature parity » et convient « best for most migrations » ; SQL Server sur VM garantit « 100% SQL Server compatibility and operating system-level access ».

| Critère | SQL Database | SQL Managed Instance | SQL Server on Azure VM |
|---|---|---|---|
| Modèle | PaaS (DBaaS) | PaaS « lift-and-shift ready » | IaaS |
| Périmètre | Base (contained database) via un **logical server** | **Instance** complète (bases système + utilisateur) | Serveur entier + OS |
| Compatibilité | Fonctions de niveau base | « Almost all » instance + base | 100 % (toutes versions : 2016, 2017, 2019, 2022, 2025) |
| Accès OS | Non | Non | **Oui** |
| Taille max | **128 TB** (Hyperscale) | **16 TB** (32 TB en Next-gen GP) | **256 TB** de stockage par instance SQL |
| Réseau | Endpoint public + firewall, **Private Link**, service endpoint | **Injectée dans un subnet** (IP privée), endpoint public optionnel (port 3342) | VNet de la VM |
| HA | Intégrée (SLA entreprise, plus élevé avec zone redundancy) | Intégrée | À construire (**Always On AG**, FCI) ; SLA sur l'infra VM seulement |
| Patchs, sauvegardes | Automatiques | Automatiques | Via **SQL IaaS Agent extension** (automated backup, automated patching) |
| Pause | Serverless (auto-pause) | **Stop / start** | Arrêt de la VM |
| AHB (licences SQL) | Oui (vCore) | Oui | Oui |
| Sécurité et sauvegardes communes | TDE, Always Encrypted, DDM, RLS, Ledger, Auditing, Defender for SQL, LTR 10 ans, PITR 1–35 j (7 par défaut) | Idem | Fonctions SQL Server présentes ; sauvegardes via l'extension SQL IaaS Agent |

Phrase clé Microsoft : « do you want to manage your database, apply patches, and take backups - or do you want to delegate these operations to Azure? ». Dans un énoncé AZ-305, **« minimize administrative effort »** élimine la VM dès qu'une option PaaS couvre les fonctions.

## Azure SQL Database : le PaaS par défaut
### Quand le recommander
- Nouvelle application cloud, développement rapide, « latest stable SQL Server features ».
- Une base par application ou par tenant, sans dépendance à l'instance (pas de job Agent, pas de requête à trois parties vers une autre base).
- Très grande base OLTP (jusqu'à 128 TB) → **Hyperscale** (voir [Tiers SQL](02-tiers-sql.md)).
- Charge intermittente d'une base seule → **serverless** (GP ou Hyperscale).

### Options de déploiement

| Option | Description | Cas typique |
|---|---|---|
| **Single database** | Ressources dédiées, gérée via un logical server | App moderne, une base |
| **Elastic pool** | Ressources partagées entre bases du même logical server | SaaS multi-tenant, une base par client |
| **Hyperscale** (single ou pool) | Architecture découplée compute/stockage | Grosse base, croissance rapide, restauration rapide |

### Ce que SQL Database ne fait pas (et l'alternative)

| Fonction SQL Server | SQL Database | Alternative côté SQL DB |
|---|---|---|
| SQL Server Agent | Non | **Elastic jobs** (job database recommandée en DTU **S1** ou plus ; ni Hyperscale ni serverless avec auto-pause comme job database) |
| Requêtes cross-database (3 parties) | Non | **Elastic query** (preview) |
| Transactions cross-database / MS DTC | Non | **Elastic transactions** (.NET, `System.Transactions`) |
| CLR, Service Broker, Database Mail | Non | Refonte applicative ou MI |
| Linked servers | Non | Elastic query |
| `BACKUP` / `RESTORE` natifs | Non (sauvegardes automatiques seulement) | **BACPAC**, BCP |
| Authentification Windows | Non | Microsoft Entra ID |
| Filegroups | Primary seulement | — |
| SSRS / SSAS | Non | Power BI, Azure Analysis Services |
| SQL Data Sync | Oui, mais **retraite le 30 septembre 2027** | Transactional replication, ADF, Fabric mirroring… |

### Atouts propres à SQL Database
- **Active geo-replication** : jusqu'à **4 géo-secondaires** lisibles, par base (MI ne l'a pas → failover group).
- **Serverless**, **Hyperscale**, **automatic tuning (indexes)**, **Query editor** dans le portail.
- **Database mirroring in Microsoft Fabric** (comme MI).

## SQL Managed Instance : la compatibilité d'instance
### Quand la recommander
- **Migration** d'une instance SQL Server avec **dépendances d'instance** et peu ou pas de modification de code.
- Exigence de **réseau privé natif** (IP privée dans un subnet dédié).
- Besoin de **SQL Agent**, **cross-database queries / transactions** dans l'instance, **CLR** (sans accès fichier), **Service Broker**, **Database Mail**, **linked servers** (vers SQL Server / SQL Database, sans transactions distribuées), **DTC** pour MI, **Machine Learning Services** (avec la politique de mise à jour SQL Server 2022), **authentification Windows** pour principaux Microsoft Entra (Kerberos).
- Restauration de **.bak natifs** depuis Blob (`RESTORE ... FROM URL`) ; sauvegardes **copy-only** initiées par l'utilisateur.

### Tiers et limites MI (vCore uniquement)

| | General Purpose | Next-gen General Purpose | Business Critical |
|---|---|---|---|
| vCores max | 80 | 128 | 128 |
| Stockage max de l'instance | 16 TB | **32 TB** | 16 TB |
| Bases max par instance | 100 | **500** | 100 |
| Réplica lisible | 0 | 0 | **1** (read scale-out toujours actif) |
| Stockage | Distant (page blobs) | **Elastic SAN**, IOPS réglables (3 IOPS gratuites par GB) | SSD local |
| Latence IO | 5–10 ms | Améliorée | 1–2 ms |
| In-Memory OLTP | Non | Non | Oui |

- Prix BC ≈ **2,7×** GP (trois réplicas supplémentaires).
- **Pas de Hyperscale, pas de serverless** sur MI. Économie possible avec **stop/start** (General Purpose).
- **Instance pools** : plusieurs instances GP sur une même VM de cluster virtuel, instances de **2 vCores** possibles seulement en pool, jusqu'à **40 instances** par pool → migration d'un parc de petites instances.
- **Update policy** : SQL Server 2022, SQL Server 2025 ou **Always-up-to-date** (nouvelles fonctions en continu, mais restauration vers SQL Server impossible).
- **Managed Instance link** : groupe de disponibilité distribué entre SQL Server et MI (migration en ligne, DR hybride).
- DR : **failover group** (un secondaire MI dans une autre région, lisible via le listener read-only). SQL Server et SQL Database ne peuvent pas être secondaires d'une MI.

### Ce que MI ne fait pas
- Pas d'accès OS, pas de **FILESTREAM / FileTable**, pas d'**SSRS / SSAS / MDS** comme service (MI peut seulement **héberger les bases catalogue** SSRS ou MDS d'un serveur installé sur une VM).
- Pas d'active geo-replication (→ failover group), pas d'elastic jobs (→ SQL Agent ou Azure Automation).
- Pas de SQL Data Sync (→ transactional replication).

## SQL Server sur VM : quand il faut l'OS
### Quand la recommander
- L'éditeur exige un **agent** ou un logiciel **sur le serveur** de base de données.
- **SSRS, SSAS, MDS** installés sur la même machine, **FILESTREAM/FileTable**, modèle de récupération **simple ou bulk-logged**, trace flags arbitraires.
- Version de SQL Server que l'éditeur certifie seulement en IaaS ; contrôle des fenêtres de patch.
- Instance au-delà de 16 TB (jusqu'à 256 TB de stockage).

### SQL IaaS Agent extension
Gratuite. Apporte : gestion dans le portail, **automated backup**, **automatic patching**, intégration **Azure Key Vault**, configuration tempdb, intégration Defender for Cloud, **Extended Security Updates**, licence flexible (PAYG ↔ AHB), changement d'édition, évaluation des bonnes pratiques, authentification Microsoft Entra.

### HA à concevoir soi-même
- Le SLA couvre **la VM** (deux VM en availability set, plus élevé en availability zones), pas le processus SQL Server.
- HA de base de données : **Always On availability groups** ou **failover cluster instance** (détails dans [Haute disponibilité](../03-continuite/06-ha.md) et [Continuité des bases](../03-continuite/04-bases-de-donnees.md)).
- Disques : **Premium SSD v2** ou **Ultra Disk** pour IOPS/débit réglables (voir [Non structuré](05-non-structure.md)).

## Elastic pools : mutualiser des bases SaaS
### Le profil qui justifie un pool
- « Large number of databases » avec **utilisation moyenne faible** et **pics peu fréquents**, à des **moments différents**.
- Microsoft : des économies sont possibles « with as few as two S3 databases ».
- À ne pas faire : regrouper des bases à **utilisation moyenne-haute persistante** dans un même pool.

### Dimensionner (formule officielle)
`Ressources du pool = MAX(nb total de bases × utilisation moyenne par base, nb de bases en pic simultané × pic par base)`, puis ajouter le stockage total.

Exemple chiffré (modèle DTU, données de la doc) : 20 bases dont chacune pique à 90 DTU (S3 requis seule) mais avec une moyenne < 5 DTU ; l'agrégat ne dépasse jamais 100 DTU → un pool de **100 eDTU** remplace 20 × S3, soit « a 20-time reduction in DTUs and a 13-time price reduction ».

### Règles de facturation et de fonctionnement
- **Pas de coût par base** : le pool est facturé à l'heure sur ses eDTU / vCores, même s'il est inactif.
- eDTU d'un pool = **1,5×** le prix d'un DTU single ; vCore pool = même prix unitaire que vCore single.
- Réglages **min/max par base** pour éviter qu'une base monopolise le pool.
- Toutes les bases d'un pool sont sur le **même logical server**.
- Entrée/sortie d'un pool : quelques secondes de coupure en fin d'opération.

### Limites DTU des pools

| | Basic | Standard | Premium |
|---|---|---|---|
| Stockage max par base | 2 GB | 1 TB | 1 TB |
| Stockage max par pool | 156 GB | 4 TB | 4 TB |
| eDTU max par pool | 1 600 | 3 000 | 4 000 |
| Bases max par pool | 500 | 500 | 100 |

- Pools vCore : General Purpose, Business Critical et **Hyperscale elastic pools** (GA ; jusqu'à **4** pools réplicas HA ; zone redundancy choisie à la création ; 100 TB par pool).
- Continuité : PITR, geo-restore, active geo-replication et failover groups fonctionnent pour les bases en pool.

### Pool, serverless ou instance pool ?

| Situation | Choix |
|---|---|
| Une base intermittente | **Serverless** (single database) |
| Beaucoup de bases intermittentes aux pics décalés | **Elastic pool** provisionné |
| Plusieurs petites **instances** SQL Server à migrer avec fonctions d'instance | **MI instance pool** |
| Bases à charge élevée et régulière | Single databases provisionnées |

## Scalabilité des bases relationnelles

| Besoin | Solution | Limites |
|---|---|---|
| Plus de CPU/mémoire pour une base | **Scale up** vCores ou DTU, en ligne | Coupure brève en fin d'opération → retry logic |
| Décharger les rapports gratuitement | **Read scale-out** (`ApplicationIntent=ReadOnly`) | Premium, Business Critical, Hyperscale (≥ 1 réplica) ; **pas** Basic/Standard/GP ; un seul réplica accessible à la fois en Premium/BC |
| Rapports lourds isolés, taille de compute propre | **Hyperscale named replicas** (jusqu'à 30) | Hyperscale seulement |
| Lecture dans d'autres régions | **Active geo-replication** (jusqu'à 4 géo-secondaires lisibles) | SQL Database ; MI → failover group (0–1 géo-réplica) |
| Lecture sur GP sans read scale-out | Un **geo-replica** (même région possible) | Payant |
| Beaucoup de bases | **Elastic pool** | Pas de serverless en pool |
| Au-delà d'une base (taille, débit, isolation par tenant, résidence par géographie) | **Sharding** avec les Elastic Database tools | Complexité côté application |

### Sharding : les Elastic Database tools
- **Elastic Database client library** : **shard map manager**, **data-dependent routing** (envoyer une requête au bon shard), requêtes multi-shards.
- **Split-merge tool** : déplacer des données entre shards (ex. d'une base multi-tenant vers une base mono-tenant quand un client d'essai devient client).
- **Elastic query** (preview) : une requête T-SQL sur plusieurs bases.
- **Elastic transactions** : transactions sur plusieurs bases (.NET).
- **Elastic jobs** : exécuter des scripts T-SQL sur des bases, des serveurs entiers ou des pools.
- Patterns : **single-tenant sharding** (une base par tenant, la clé n'est pas forcément dans les données) vs **multitenant sharding** (clé tenant dans chaque ligne, **Row-Level Security** pour filtrer).
- Définitions : **horizontal scaling** = ajouter/retirer des bases (scale out) ; **vertical scaling** = changer la taille d'une base (scale up).
- Avant de sharder : vérifier si **Hyperscale** (128 TB, scale en minutes) suffit.

### Cohérence des réplicas en lecture
Les lectures sur réplica sont **asynchrones** par rapport au primaire (latence de quelques dizaines de ms à quelques secondes, **sans borne garantie**). Une application qui doit relire immédiatement ce qu'elle vient d'écrire doit lire sur le primaire.

## Open source et cas particuliers

| Exigence | Service | Points de conception |
|---|---|---|
| PostgreSQL managé | **Azure Database for PostgreSQL – Flexible Server** | Tiers **Burstable / General Purpose / Memory Optimized** ; HA **zone-redundant** (standby chaud synchrone) ou **same-zone** ; **read replicas** pour décharger les lectures ; stop/start (reste arrêté **7 jours** max) |
| PostgreSQL distribué (sharding Citus) | **Elastic clusters** de PostgreSQL Flexible Server | Sharding **row-based** ou **schema-based** |
| MySQL managé | **Azure Database for MySQL – Flexible Server** | Versions 5.7, 8.0, 8.4 ; HA zone-redundant ou locale ; jusqu'à **10 read replicas** ; arrêt jusqu'à 30 jours |
| Packages SSIS sans serveur | **Azure-SSIS Integration Runtime** dans Data Factory | SSISDB hébergée par SQL Database ou MI |
| Base SQL intégrée à l'analytique SaaS | **SQL database in Microsoft Fabric** | Distincte d'Azure SQL Database ; mise en miroir automatique dans OneLake |

- **Azure Cosmos DB for PostgreSQL** : sur un chemin de retraite. Pour du PostgreSQL → elastic clusters ; pour du NoSQL → Cosmos DB for NoSQL.

## Exemples CLI et Bicep (approfondissement)

Syntaxe utile pour un lab, hors du périmètre d'AZ-305 (l'examen ne teste pas la syntaxe).

**Créer une base single vCore General Purpose zone-redundant**

```bash
# Base single vCore General Purpose, zone redundant
az sql db create -g rg-data -s sql-app01 -n db-orders \
  --edition GeneralPurpose --family Gen5 --capacity 4 \
  --zone-redundant true --backup-storage-redundancy Zone
```

**Créer une Managed Instance General Purpose avec Azure Hybrid Benefit**

```bash
# MI General Purpose avec Azure Hybrid Benefit (license-type BasePrice)
az sql mi create -g rg-data -n sqlmi-erp --subnet <subnet-id> \
  --edition GeneralPurpose --family Gen5 --capacity 8 --storage 512GB \
  --license-type BasePrice
```

**Enregistrer une VM SQL et passer en Azure Hybrid Benefit**

```bash
# Enregistrer une VM SQL existante et basculer sur Azure Hybrid Benefit
az sql vm create --name vm-wms01 --resource-group rg-wms --license-type AHUB
```

**Créer un elastic pool et y placer une base**

```bash
az sql elastic-pool create -g rg-saas -s sql-saas01 -n pool-tenants \
  --edition GeneralPurpose --family Gen5 --capacity 8 \
  --db-min-capacity 0 --db-max-capacity 2
az sql db create -g rg-saas -s sql-saas01 -n tenant-042 --elastic-pool pool-tenants
```

## Tableaux de comparaison / de décision
### Arbre de décision relationnel

| Question | Oui | Non |
|---|---|---|
| 1. Faut-il l'OS, un agent tiers, SSRS/SSAS local, FILESTREAM ? | **SQL Server on Azure VM** | Question 2 |
| 2. Faut-il des fonctions d'instance (Agent, cross-DB, CLR, Service Broker, DB Mail, linked server, .bak) ? | **SQL Managed Instance** | Question 3 |
| 3. Beaucoup de bases aux pics décalés ? | **SQL Database elastic pool** | Question 4 |
| 4. Base > 4 TB, croissance rapide, restauration rapide, nombreux lecteurs ? | **SQL Database Hyperscale** | **SQL Database** single (GP, BC ou serverless) |

### Mot-clé → réponse

| Mot-clé | Réponse |
|---|---|
| « SQL Agent », « cross-database », « CLR », « Service Broker », « linked server » | Managed Instance |
| « operating system access », « third-party agent on the server », « SSRS on the same server » | SQL Server on Azure VM |
| « hundreds of databases », « unpredictable, non-overlapping peaks » | Elastic pool |
| « minimize administrative effort » + aucune fonction d'instance | SQL Database |
| « native virtual network », « private IP only » | Managed Instance (ou SQL DB + private endpoint) |
| « Citus », « distributed PostgreSQL » | PostgreSQL Flexible Server elastic clusters |
| « many small SQL Server instances » | MI instance pool |

## Pièges d'examen
- **SQL Database + job SQL Agent** : impossible ; la bonne réponse est elastic jobs (si on garde SQL DB) ou Managed Instance.
- **VM quand MI suffit** : la VM fonctionne, mais « minimize administrative effort » désigne MI.
- **MI pour un agent installé sur le serveur** : MI ne donne pas accès à l'OS ; seule la VM convient.
- **Serverless dans un elastic pool** : n'existe pas.
- **Elastic pool pour des bases à forte charge permanente** : contre-indiqué, la mutualisation ne rapporte rien.
- **Read scale-out en General Purpose** : n'existe pas ; utiliser un geo-replica, passer en BC ou Hyperscale.
- **Active geo-replication sur MI** : non, failover group.
- **SSRS sur MI** : MI héberge seulement les bases catalogue, le serveur de rapports reste sur une VM (ou Power BI paginated reports).
- **SQL Data Sync pour un nouveau design** : retraite le 30/09/2027 et non supporté sur MI.
- **Cosmos DB for PostgreSQL pour du neuf** : non recommandé, elastic clusters.

## Questions flash
1. Une application utilise des jobs SQL Agent et des requêtes à trois parties entre deux bases. Quel service PaaS ?
<details><summary>Réponse</summary>

**Azure SQL Managed Instance** (fonctions d'instance supportées nativement).
</details>

2. Quel est l'équivalent de SQL Agent pour Azure SQL Database ?
<details><summary>Réponse</summary>

Les **elastic jobs** (cibles : bases, serveurs entiers, pools ; job database recommandée en S1 ou plus).
</details>

3. Combien de bases au maximum dans une MI Next-gen General Purpose ? Et en General Purpose classique ?
<details><summary>Réponse</summary>

**500** en Next-gen GP, **100** en GP (et en BC).
</details>

4. Quelle formule pour estimer la taille d'un elastic pool ?
<details><summary>Réponse</summary>

MAX(nb de bases × utilisation moyenne, nb de bases en pic simultané × pic par base), puis vérifier le stockage total.
</details>

5. Dans le modèle DTU, le prix unitaire d'un eDTU de pool est-il identique à celui d'un DTU single ?
<details><summary>Réponse</summary>

Non, **1,5×** plus cher, mais les eDTU sont partagés donc il en faut beaucoup moins. En vCore, le prix unitaire est identique.
</details>

6. Combien de géo-secondaires lisibles avec active geo-replication ?
<details><summary>Réponse</summary>

Jusqu'à **4** par base primaire (SQL Database uniquement).
</details>

7. Un éditeur exige que son agent de supervision soit installé sur le serveur de base de données. Quelle option ?
<details><summary>Réponse</summary>

**SQL Server on Azure VM** (+ SQL IaaS Agent extension pour automatiser patchs et sauvegardes).
</details>

8. Quel outil des Elastic Database tools route une requête vers le bon shard ?
<details><summary>Réponse</summary>

L'**Elastic Database client library** (shard map manager, data-dependent routing).
</details>

9. Quel service recommander pour du PostgreSQL distribué (Citus) en 2027 ?
<details><summary>Réponse</summary>

**Azure Database for PostgreSQL Flexible Server – elastic clusters** ; Cosmos DB for PostgreSQL est en voie de retrait.
</details>

10. Quelle est la taille maximale d'une base Azure SQL Database, d'une MI, d'une instance SQL sur VM ?
<details><summary>Réponse</summary>

**128 TB** (Hyperscale), **16 TB** (32 TB en Next-gen GP), **256 TB** de stockage pour SQL sur VM.
</details>

## Prérequis et liens
- Bases d'administration (comptes, réseau privé) : [AZ-104 accès privé](../../../04-az-104/topics/04-reseau/05-acces-prive.md).
- Tiers, serverless, Hyperscale : [Tiers SQL](02-tiers-sql.md). Chiffrement et sécurité : [Protection SQL](03-protection-sql.md).
- Migration des bases (DMS, MI link, LRS) : [Migration des bases](../05-infra-migration-reseau/03-bases.md).

## Sources
- https://learn.microsoft.com/en-us/azure/azure-sql/azure-sql-iaas-vs-paas-what-is-overview — positionnement des trois produits, tailles max (128 TB, 16 TB, 256 TB), SLA, SQL IaaS Agent
- https://learn.microsoft.com/en-us/azure/azure-sql/database/features-comparison — matrice SQL DB vs MI (Agent, CLR, cross-DB, DTC, linked servers, BACKUP/RESTORE, Data Sync 2027, SSRS, VNet)
- https://learn.microsoft.com/en-us/azure/azure-sql/managed-instance/service-tiers-managed-instance-vcore — GP / Next-gen GP / BC (vCores, stockage, bases, réplicas, 2,7×, stop/start)
- https://learn.microsoft.com/en-us/azure/azure-sql/managed-instance/instance-pools-overview — instance pools (2 vCores, 40 instances, GP)
- https://learn.microsoft.com/en-us/azure/azure-sql/managed-instance/sql-managed-instance-paas-overview — VNet native, link, update policy
- https://learn.microsoft.com/en-us/azure/azure-sql/virtual-machines/windows/sql-server-iaas-agent-extension-automate-management — fonctions et gratuité de l'extension
- https://learn.microsoft.com/en-us/azure/azure-sql/database/elastic-pool-overview — profil d'usage, formule, exemple 20 bases, 1,5×, facturation
- https://learn.microsoft.com/en-us/azure/azure-sql/database/service-tiers-dtu — limites DTU des pools
- https://learn.microsoft.com/en-us/azure/azure-sql/database/hyperscale-elastic-pool-overview — Hyperscale elastic pools
- https://learn.microsoft.com/en-us/azure/azure-sql/database/read-scale-out — tiers supportés, ApplicationIntent, cohérence
- https://learn.microsoft.com/en-us/azure/azure-sql/database/active-geo-replication-overview — 4 géo-secondaires, failover groups
- https://learn.microsoft.com/en-us/azure/azure-sql/database/elastic-scale-introduction — Elastic Database tools, sharding
- https://learn.microsoft.com/en-us/azure/azure-sql/database/elastic-jobs-overview — elastic jobs, job database
- https://learn.microsoft.com/en-us/azure/azure-sql/database/sql-data-sync-retirement-migration — retraite au 30 septembre 2027
- https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/overview — tiers, HA, stop/start
- https://learn.microsoft.com/en-us/azure/postgresql/elastic-clusters/concepts-elastic-clusters — elastic clusters (Citus)
- https://learn.microsoft.com/en-us/azure/mysql/flexible-server/overview — MySQL Flexible Server
- https://learn.microsoft.com/en-us/azure/cosmos-db/postgresql/introduction — Cosmos DB for PostgreSQL en voie de retrait
