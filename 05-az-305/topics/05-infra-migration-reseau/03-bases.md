# Migration des bases de données — AZ-305
> Fiche détaillée du sujet « Bases » de la mind map de [05 — Infrastructure : migrations et réseau](../05-infra-migration-reseau.md). Domaine officiel : **Design infrastructure solutions (30–35 %)** → *Design migrations* → « Recommend a solution for migrating databases ».

## L'essentiel en 5 lignes
- Choisir la cible d'abord (Managed Instance, SQL Server sur VM ou SQL Database), puis le mode selon l'arrêt toléré, puis l'outil.
- Offline : écritures arrêtées pendant toute la copie ; online : copie initiale, synchronisation continue, puis cutover court.
- Vers Managed Instance : MI link offre le plus faible downtime (cutover < 1 min) ; sinon LRS, DMS online ou offline, RESTORE FROM URL.
- Vers Azure SQL Database : DMS seulement hors ligne ; pour rester disponible en écriture, réplication transactionnelle ou partenaire Striim.
- Logins, jobs SQL Agent, opérateurs et triggers serveur ne suivent pas la base : les scripter ; DMA, Azure Data Studio et DMS classic sont retirés.

## Choisir la cible avant la méthode

| Indice dans l'énoncé | Cible | Pourquoi |
|---|---|---|
| SQL Agent, requêtes **cross-database**, CLR, Service Broker, linked servers, Database Mail + « minimiser l'administration » | **Azure SQL Managed Instance** | Compatibilité d'instance quasi totale, PaaS (patching, sauvegardes, HA intégrés) |
| Accès à l'**OS**, fonctions non supportées en PaaS (FILESTREAM/FileTable, version spécifique, logiciel tiers sur le serveur) | **SQL Server on Azure VM** | Contrôle total ; rehost |
| Nouvelle app, base isolée sans dépendance d'instance, scalabilité serverless/Hyperscale | **Azure SQL Database** | PaaS le plus managé |
| PostgreSQL / MySQL | **Azure Database for PostgreSQL / MySQL flexible server** | Moteurs open source managés |

- Le guide Microsoft : MI est « le choix optimal pour un lift-and-shift du back-end d'applications qui utilisent régulièrement des fonctions **d'instance** et **cross-database** ».
- Choix des tiers (General Purpose, Business Critical, Hyperscale, serverless) : voir [01 — Relationnel](../02-stockage-donnees/01-relationnel.md) et [02 — Tiers SQL](../02-stockage-donnees/02-tiers-sql.md).
- Évaluation : assessment **Azure SQL** dans [Azure Migrate](02-azure-migrate.md) ou **migration assessment** de SQL Server enabled by Azure Arc (même technologie sous-jacente que DMS).

## Online ou offline

| | **Offline** | **Online** (minimal downtime) |
|---|---|---|
| Source pendant la migration | Plus d'écritures | Lecture et écriture |
| Downtime | Toute la durée de la migration | Seulement le **cutover** |
| Complexité | Simple, peu d'échecs | Plus complexe (synchro, surveillance) |
| Quand | Fenêtre de maintenance suffisante, petites bases | Grosses bases, exigence « quelques minutes d'arrêt » |

Ordre de grandeur pour justifier l'online : 2 To à 1 Gbit/s ≈ 4,4 h de seule copie (2 × 8×10¹² bits ÷ 10⁹ bit/s = 16 000 s), sans compter sauvegarde et restauration ; une exigence « ≤ 15 min d'arrêt » impose donc une méthode online.

## Managed Instance link : migration quasi sans arrêt
### Principe
- Le **Managed Instance link** crée un **distributed availability group** entre SQL Server (n'importe où) et SQL MI, et réplique les journaux en **quasi temps réel**.
- Migration : créer la MI → préparer l'environnement → configurer le link (assistant **SSMS** ou scripts) → **arrêter la charge** → valider les données → **failover du link** (bascule en quelques secondes).
- Pendant la réplication, la base sur MI est **lisible** (tests, déport de lecture) : impossible avec LRS (base en *restoring*).
- Le link peut tourner **des mois ou des années** : aussi un usage DR, déport analytique, lecture seule.

### Versions et sens de réplication

| SQL Server source | Sens | Prérequis minimal |
|---|---|---|
| **2016** (Windows uniquement) | SQL Server → MI seulement | SP3 + **Azure Connect pack** |
| **2017** | SQL Server → MI seulement | CU31 + Azure Connect pack |
| **2019** | SQL Server → MI seulement | CU20 |
| **2022** | **Bidirectionnel** (DR, failback) avec la *update policy* SQL Server 2022 de la MI | RTM (CU10 pour un link initié depuis MI) |
| **2025** | **Bidirectionnel** avec l'update policy SQL Server 2025 | RTM |
| 2014 et avant | **Non supporté** (pas de distributed AG) | — |

- **Failback** vers SQL Server = seulement **2022/2025** avec version de moteur correspondante ; avec 2016–2019, revenir en arrière passe par réplication transactionnelle ou BACPAC.
- Une MI avec l'update policy **Always-up-to-date** ne peut pas revenir vers SQL Server 2022/2025.

### Exigences et limites à retenir
- Connectivité **privée** : **VPN ou ExpressRoute** depuis on-prem ; peering si SQL Server est sur une VM Azure. Le link utilise le **VNet-local endpoint** de la MI, **ni l'endpoint public ni un private endpoint**.
- Éditions : Enterprise, Developer, **Standard** ; tiers MI : General Purpose et Business Critical.
- Authentification par **certificats** (pas de Windows auth entre SQL Server et MI).
- **Jusqu'à 100 links** par MI General Purpose / Business Critical (500 en Next-gen General Purpose) ; taille de base illimitée si elle tient dans le stockage de la MI.
- Ne réplique **que les bases utilisateur** : pas de bases système, **ni objets serveur, ni agent jobs, ni logins**.
- Pas de **failover group** sur une MI qui a un link ; pas de bases à plusieurs fichiers journaux ; FILESTREAM/FileTable non supportés ; In-Memory OLTP seulement vers **Business Critical**.
- TDE : exporter la clé vers **Key Vault** et configurer **BYOK TDE** sur la MI avant le link.
- Mode **multiple-database** (2022 CU28+ / 2025 CU11+, Enterprise ou Developer) : étend un availability group existant entier vers MI par un seul link.

## DMS, LRS et autres méthodes vers Managed Instance
### Azure Database Migration Service (version actuelle)

| Scénario | Online | Offline |
|---|---|---|
| SQL Server → **SQL Managed Instance** | Oui | Oui |
| SQL Server → **SQL Server on Azure VM** | Oui | Oui |
| SQL Server → **Azure SQL Database** | **Non** | Oui (+ migration du **schéma**) |

- Interfaces : **portail Azure**, **PowerShell**, **Azure CLI** ; supporte les **private endpoints**.
- Ce que DMS ne fait **pas** : assessment ni recommandation de SKU (→ Azure Migrate / Arc), migration des **logins**, bases **TDE** (selon le tableau officiel).
- Sauvegardes : sur **Azure Blob** ou sur un **partage SMB** on-prem, lu par un **self-hosted integration runtime**.
- Cutover online : arrêter les transactions, prendre une **tail-log backup**, vérifier que toutes les sauvegardes sont *Restored*, **Complete cutover**.
- DMS crée une ressource de suivi « SQL Server enabled by Azure Arc » gratuite (fournisseur `Microsoft.AzureArcData`).

### Log Replay Service (LRS)

| Critère | **MI link** | **LRS** |
|---|---|---|
| Technologie | Distributed AG | Log shipping (sauvegardes sur Blob) |
| Source minimale | SQL Server **2016** | SQL Server **2008** |
| Réplication | Quasi temps réel | Restaurations toutes les quelques minutes |
| Lecture sur la cible pendant la migration | **Oui** | Non (base en restoring) |
| Réseau | VPN/ExpressRoute, ports ouverts | **Endpoint public** par défaut (Blob), private endpoint possible |
| Durée max | Illimitée | **30 jours** par job |
| Cutover vers Business Critical | < 1 min | Peut prendre **des heures** (réplication vers les nœuds secondaires) |
| Retour arrière | Vers SQL 2022/2025 | Non |
| Maintenance source | Sauvegardes de log régulières | Aucune |

- LRS : mode **autocomplete** (s'arrête seul après le dernier fichier indiqué) ou **continuous** (cutover déclenché manuellement).
- Choix : **MI link** pour le plus faible downtime et Business Critical ; **LRS** pour une source ancienne (2008–2014), une mise en place rapide sans VPN, ou un tier General Purpose.

### SQL Server migration in Azure Arc
- Pour des SQL Server **Arc-enabled** (SQL 2012 et plus) : évaluation de readiness, choix de cible, puis migration vers MI par **MI link** ou **LRS** depuis le portail, avec Copilot ; c'est le remplaçant principal de l'extension Azure Data Studio pour MI.

### Sauvegarde / restauration native (offline)
```sql
-- Source (SQL Server 2016+) : sauvegarde directe vers Blob avec SAS
CREATE CREDENTIAL [https://compte.blob.core.windows.net/sauvegardes]
WITH IDENTITY = 'SHARED ACCESS SIGNATURE', SECRET = '<jeton SAS>';
BACKUP DATABASE [ERP] TO URL = 'https://compte.blob.core.windows.net/sauvegardes/ERP.bak'
WITH COMPRESSION, CHECKSUM;

-- Cible (SQL Managed Instance) : même credential, puis restauration
RESTORE DATABASE [ERP]
FROM URL = 'https://compte.blob.core.windows.net/sauvegardes/ERP.bak';
```
- Downtime = sauvegarde + upload + restauration. Les bases **système** ne se restaurent pas : scripter les objets de `master` et `msdb`.
- Base **TDE** : migrer le **certificat** TDE avant la restauration.

## Vers Azure SQL Database : DMS hors ligne, réplication en ligne

| Méthode vers Azure SQL Database | Mode | À retenir |
|---|---|---|
| **DMS** (portail, PowerShell, CLI) | **Offline** | Déployer le **schéma** d'abord (DMS sait le migrer) |
| **Réplication transactionnelle** | **Online** | SQL Database = **abonné push** uniquement ; SSMS récent ; snapshot qui verrouille les tables ; permet aussi de migrer un **sous-ensemble** de tables, lignes ou colonnes |
| **Striim** (partenaire) | Online | Citée par Microsoft comme option « zero downtime » |
| BACPAC (export/import, SqlPackage) | Offline | Lent pour les grosses bases |

- Débit côté cible : SQL Database plafonne la **génération de log à 96 Mo/s** (Business Critical Gen5 8 vCores) ; **Hyperscale** donne **100 Mo/s** quel que soit le niveau. Astuce Microsoft : migrer sur un tier élevé puis **redescendre** après.
- Réseau nécessaire pour suivre 96 Mo/s ≈ **768 Mbit/s** → souvent ExpressRoute.
- Bonnes pratiques : désactiver la mise à jour auto des statistiques pendant la migration, partitionner, supprimer puis recréer les vues indexées, puis **UPDATE STATISTICS** en full scan après.

## Objets d'instance à scripter : logins et jobs SQL Agent

| Objet | Migré par DMS ? | Migré par MI link ? | Que faire |
|---|---|---|---|
| Bases utilisateur | Oui | Oui | — |
| **Logins** SQL / Windows | Non | Non | Scripter, attention aux **utilisateurs orphelins** (SID) |
| **SQL Agent jobs**, alertes, **opérateurs** | Non | Non | Scripter et rejouer sur MI / SQL VM ; sur SQL Database → **elastic jobs** |
| Credentials, triggers serveur | Non | Non | Scripter |
| Bases système (`master`, `msdb`) | Non | Non | Scripter les objets |
| Packages SSIS | Non | Non | Azure-SSIS IR (Data Factory) ou redéploiement |

- Ce qu'on **n'a pas** à migrer vers MI : les jobs de **sauvegarde** et la configuration **Always On** (sauvegardes et HA intégrées).
- Haute disponibilité après migration : [04 — Continuité des bases](../03-continuite/04-bases-de-donnees.md).

## Autres moteurs

| Source → cible | Outil | Modes |
|---|---|---|
| PostgreSQL (on-prem, VM, AWS RDS, Aurora, Cloud SQL) → **Azure Database for PostgreSQL flexible server** | **Migration service** intégré (portail, CLI, basé sur pgcopydb) | Online et offline (online : clés primaires requises) |
| MySQL, Oracle, MongoDB… | Outils natifs ou partenaires, assessments Azure Migrate (MongoDB, MySQL en preview) | Selon l'outil : consulter le guide de migration du couple source/cible |

## Outils retirés et remplaçants

| Outil retiré | Date | Remplaçant |
|---|---|---|
| **Data Migration Assistant (DMA)** | 16/07/2025 | Assessment **Azure SQL** d'Azure Migrate (Azure Catalyst) ou de **SQL Server enabled by Azure Arc** |
| **Azure Data Studio** + extension **Azure SQL Migration** | 28/02/2026 | **SQL Server migration in Azure Arc** (vers MI), **DMS** (portail, PowerShell, CLI), **composant de migration de SSMS** (vers SQL VM) |
| **DMS (classic)** pour SQL Server | 15/03/2026 | **DMS** actuel (portail, PowerShell, CLI) |

## Lire la contrainte de l'énoncé

| Phrase de l'énoncé | Direction de réponse |
|---|---|
| « temps d'arrêt minimal », « quasi nul », cible **Managed Instance** | **MI link** (SQL 2016 SP3+ avec Azure Connect pack ; 2019+) |
| « temps d'arrêt minimal », source **SQL Server 2008 à 2014** vers MI | **DMS online** ou **LRS** (sauvegardes de log continues, 30 jours max) |
| « temps d'arrêt minimal » vers **Azure SQL Database** | **Réplication transactionnelle** (SQL Database abonné push) ou partenaire ; **pas** DMS online |
| « fenêtre de maintenance acceptée », cible SQL Database | **DMS offline** (schéma déployé d'abord) ou BACPAC pour une petite base |
| « pouvoir revenir sur l'on-prem » après bascule | **MI link** avec failback, seulement vers **SQL Server 2022 / 2025** |
| « garder l'accès au système d'exploitation », composants non supportés en PaaS | **SQL Server sur VM Azure** (sauvegarde/restauration ou DMS) |
| « des centaines de bases à évaluer » | **Azure Migrate** ou **SQL Server enabled by Azure Arc** (DMA est retiré) |
| « débit d'écriture élevé pendant la migration » vers SQL Database | Tier élevé ou **Hyperscale** pendant la migration, puis redescendre |
| « PostgreSQL depuis AWS RDS vers Azure » | **Migration service** d'Azure Database for PostgreSQL flexible server |

- Réflexe : **cible d'abord** (compatibilité, OS, fonctions d'instance), **mode ensuite** (online/offline selon l'arrêt toléré), **outil en dernier** (selon le couple source/cible et la version).

## Tableaux de comparaison / de décision

| Exigence | Réponse |
|---|---|
| SQL Server → MI, downtime minimal, ExpressRoute en place | **MI link** |
| SQL Server → MI **Business Critical**, vraie migration online | **MI link** (LRS : cutover long) |
| SQL Server **2012** → MI, quelques minutes d'arrêt | **LRS** ou **DMS online** (MI link exige 2016+) |
| Pouvoir revenir sur SQL Server après la bascule | MI link avec **SQL Server 2022/2025** |
| SQL Server → SQL Database, appli disponible en écriture | **Réplication transactionnelle** (ou Striim) |
| SQL Server → SQL Database, fenêtre d'arrêt acceptée | **DMS offline** |
| SQL Server → SQL VM, minimal downtime | **DMS online** (ou Always On AG, ou rehost de la VM par Azure Migrate) |
| Migration simple d'une petite base vers MI | **Backup / RESTORE FROM URL** |
| Évaluer la compatibilité et le SKU en 2026 | **Azure Migrate** ou **Azure Arc** (pas DMA) |

## Pièges d'examen
- **DMS online vers Azure SQL Database** : n'existe pas.
- **MI link ou LRS vers SQL Database** : ces deux méthodes ciblent **uniquement SQL Managed Instance**.
- **MI link depuis SQL Server 2014** : non supporté (distributed AG à partir de 2016).
- **Failback** après MI link depuis 2016/2019 : impossible, la réplication est à sens unique.
- **MI link via private endpoint ou endpoint public** : non, seulement le VNet-local endpoint via VPN/ExpressRoute.
- **LRS** pour Business Critical « sans downtime » : le cutover peut durer des heures → MI link.
- « DMS migre les **logins et SQL Agent jobs** » : faux, à scripter.
- **SQL Agent sur SQL Database** : n'existe pas → elastic jobs ; besoin de SQL Agent → MI ou SQL VM.
- **Azure Data Studio**, **DMS (classic)**, **DMA** comme outil recommandé en 2026 : tous retirés.
- Restaurer `master`/`msdb` sur MI : impossible, scripter les objets.

## Questions flash
1. Quelle méthode offre le plus faible downtime vers SQL Managed Instance ?
<details><summary>Réponse</summary>

Le **Managed Instance link** (cutover de l'ordre de la seconde à < 1 min).
</details>

2. Quelle est la version minimale de SQL Server pour MI link, et à quelles conditions ?
<details><summary>Réponse</summary>

**SQL Server 2016** SP3 + Azure Connect pack, sur Windows uniquement.
</details>

3. Avec quelles versions le MI link permet-il le failback vers SQL Server ?
<details><summary>Réponse</summary>

**SQL Server 2022 et 2025**, avec la MI configurée sur l'update policy correspondante.
</details>

4. Quels modes DMS supporte-t-il vers Azure SQL Database ?
<details><summary>Réponse</summary>

**Offline uniquement** (avec migration du schéma).
</details>

5. Comment migrer vers SQL Database en gardant l'application disponible en écriture ?
<details><summary>Réponse</summary>

**Réplication transactionnelle** avec SQL Database en abonné push (ou le partenaire Striim).
</details>

6. Durée maximale d'un job LRS ?
<details><summary>Réponse</summary>

**30 jours** ; au-delà la migration s'arrête et doit repartir de zéro.
</details>

7. Quelle source minimale pour LRS ?
<details><summary>Réponse</summary>

**SQL Server 2008**.
</details>

8. Quels objets faut-il scripter après une migration vers MI ?
<details><summary>Réponse</summary>

**Logins**, **SQL Agent jobs**, alertes, opérateurs, credentials, triggers serveur (objets de `master` et `msdb`).
</details>

9. Quand Azure Data Studio et son extension de migration ont-ils été retirés ?
<details><summary>Réponse</summary>

Le **28 février 2026** ; DMS (classic) pour SQL Server l'a été le 15 mars 2026.
</details>

10. Quel débit de log maximal SQL Database offre-t-il pendant une migration ?
<details><summary>Réponse</summary>

**96 Mo/s** (Business Critical Gen5 8 vCores) ; **100 Mo/s** en Hyperscale.
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/azure-sql/managed-instance/managed-instance-link-feature-overview — versions, sens de réplication, limites, seule migration online vers Business Critical
- https://learn.microsoft.com/en-us/azure/azure-sql/managed-instance/log-replay-service-compare-mi-link — comparaison MI link / LRS (2008, 30 jours, cutover)
- https://learn.microsoft.com/en-us/data-migration/sql-server/managed-instance/guide — options vers MI, Arc, DMS, LRS, RESTORE FROM URL, objets d'instance
- https://learn.microsoft.com/en-us/data-migration/sql-server/database/guide — DMS offline, réplication transactionnelle, 96 Mo/s, Hyperscale 100 Mo/s
- https://learn.microsoft.com/en-us/azure/dms/dms-overview — modes supportés par DMS, interfaces, ce qui n'est pas migré
- https://learn.microsoft.com/en-us/azure-data-studio/extensions/azure-sql-migration-extension — retrait au 28/02/2026, alternatives (Arc, DMS, SSMS, Striim)
- https://learn.microsoft.com/en-us/answers/questions/1190831/retirement-notice-database-migration-service-(clas — retrait de DMS (classic) pour SQL Server au 15/03/2026
- https://learn.microsoft.com/en-us/sql/dma/dma-overview — retrait de DMA le 16/07/2025
- https://learn.microsoft.com/en-us/azure/postgresql/migrate/migration-service/overview-migration-service-postgresql — migration service PostgreSQL, online/offline
