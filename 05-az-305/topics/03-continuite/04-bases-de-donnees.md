# Sauvegarde et reprise des bases de données — AZ-305

> Fiche détaillée du sujet « Bases de données » de la mind map de [03 — Continuité d'activité](../03-continuite.md). Domaine officiel : **Design business continuity solutions (15–20 %)**, compétence « Recommend a backup and recovery solution for databases ».

## L'essentiel en 5 lignes

- **Principe** : les bases PaaS se sauvegardent seules ; on choisit la **durée de rétention** et le **mode de reprise régionale** selon le RTO et le budget.
- **Azure SQL** : **PITR** de 1 à 35 jours (7 par défaut) dans une nouvelle base ; **LTR** jusqu'à 10 ans, qui survit au serveur.
- **Failover group** : plusieurs bases basculent ensemble vers une autre région, derrière des **listeners** stables ; RTO < 60 s ; politique customer managed.
- **Geo-restore** : la DR la moins chère, depuis des sauvegardes GRS ou GZRS ; RTO et RPO de quelques minutes à quelques heures.
- **Cosmos DB** : continuous (à la seconde, 7, 30 ou 35 jours) ou periodic (4 h, via le support) ; passer en continuous est **irréversible**.

## Restaurer une base Azure SQL à un instant précis (PITR)

### Sauvegardes automatiques Azure SQL

| Type | Fréquence | Rôle |
|---|---|---|
| Full | Hebdomadaire | Base de la chaîne |
| Différentielle | Toutes les 12 ou 24 h | Accélère la restauration |
| Log de transactions | Toutes les 5 à 10 min environ | Donne la granularité PITR |

- Rétention PITR : **7 jours par défaut**, de **1 à 35 jours** (Basic : 1 à 7 jours).
- La restauration PITR crée une **nouvelle base** sur le **même serveur** (ou la même instance pour MI). On ne restaure jamais « par-dessus » la base existante : il faut ensuite renommer ou rediriger l'application.
- Une base **supprimée** reste restaurable pendant sa période de rétention PITR, tant que le serveur existe.
- Le stockage des sauvegardes est **gratuit jusqu'à la taille maximale** des données de la base ; au-delà, il est facturé.

### Redondance du stockage des sauvegardes

| Option | Protège contre | Geo-restore possible ? |
|---|---|---|
| LRS | Panne matérielle | Non |
| ZRS | Panne de zone | Non |
| **GRS** (par défaut) | Panne régionale | Oui |
| GZRS | Zone + région | Oui |

- Passer en LRS ou ZRS (souvent imposé par la **résidence des données**) **désactive le geo-restore**.
- **Hyperscale** : la redondance des sauvegardes se choisit **uniquement à la création**.

## Conserver des sauvegardes pendant des années (LTR)

### Politique W / M / Y

- **W** : nombre de semaines de conservation des sauvegardes hebdomadaires ; **M** : mois de conservation de la première sauvegarde de chaque mois ; **Y** : années de conservation de la sauvegarde annuelle, choisie par **WeekOfYear**.
- Exemple : `W=6, M=12, Y=10, WeekOfYear=20` conserve 6 sauvegardes hebdomadaires, 12 mensuelles et 10 annuelles (semaine 20).
- La première sauvegarde LTR peut prendre **jusqu'à 7 jours** à apparaître.
- Les sauvegardes LTR peuvent être rendues **immuables** (WORM) : GA pour SQL Database, en préversion pour Managed Instance.
- Les sauvegardes LTR **survivent à la suppression du serveur** (les sauvegardes PITR, elles, sont perdues).
- Restauration dans le **même abonnement**.

### LTR et géo-réplication

Avec un failover group ou une geo-replication, les sauvegardes LTR ne sont produites **que par le primaire**. Il faut configurer **la même politique LTR sur le secondaire**, sans coût supplémentaire tant qu'il est secondaire, pour qu'elle s'applique après une bascule.

## Basculer plusieurs bases ensemble : failover groups et listeners

### Fonctionnement

- Le nom « **auto-failover groups** » est devenu « **failover groups** » dans la documentation.
- Groupe **une ou plusieurs bases** d'un serveur (SQL Database) ou **toutes les bases utilisateur** d'une instance (Managed Instance), répliquées de façon asynchrone vers un serveur partenaire dans une **autre région** (la même région est interdite).
- **Listeners** :
  - lecture-écriture `<fog>.database.windows.net`, qui pointe toujours vers le primaire ;
  - lecture seule `<fog>.secondary.database.windows.net`.
  - TTL DNS de 30 s. La bascule du listener lecture seule est **désactivée par défaut**.
- L'application garde la **même chaîne de connexion** après la bascule.

### Politiques de bascule

| Politique | Valeur API | Comportement | Recommandation |
|---|---|---|---|
| **Customer managed** | `manual` | Vous déclenchez la bascule | **Recommandée** : vous maîtrisez le RTO |
| Microsoft managed | `automatic` | Microsoft bascule **tous** les failover groups de la région après une grace period (`GracePeriodWithDataLossHours`, au moins 1 h) | Uniquement si vous acceptez ce délai et cette perte |

- **Failover** (planifié) : synchronise avant de basculer, **sans perte de données**.
- **Forced failover** : bascule immédiate en cas de panne, avec **perte possible** des dernières transactions.

### Points de conception

- Le secondaire n'est **pas zone-redundant par défaut** (sauf Hyperscale, qui hérite) : à configurer si la région de secours doit aussi résister à une panne de zone.
- Utiliser de préférence la **région appairée**. Le seeding initial atteint jusqu'à 500 Go/h (SQL Database) ou 360 Go/h (Managed Instance).
- Les secondaires multiples dans un failover group sont en **préversion** (jusqu'à 4).
- Un secondaire **uniquement de DR** (sans lecture) peut être déclaré **standby replica** sans frais de licence.
- **Managed Instance** : un seul failover group par instance ; zone DNS partagée (`DNSZonePartner`) ; **global VNet peering** recommandé ; listener `<fog>.<zone_id>.database.windows.net` ; bases système **non répliquées** (logins et jobs à recréer). Les API REST de bascule de geo-replication ne s'appliquent pas à MI.

### Active geo-replication

| Critère | Active geo-replication | Failover group |
|---|---|---|
| Plusieurs bases basculées ensemble | Non | Oui |
| Chaîne de connexion inchangée après bascule | Non | Oui (listener) |
| Lecture sur le secondaire | Oui | Oui |
| Plusieurs secondaires | Oui (jusqu'à 4, chaînage possible) | Préversion |
| Secondaire dans la même région | Oui (lecture, pas DR) | Non |
| Managed Instance | Non | Oui |

Le secondaire doit avoir le **même service tier** que le primaire, et sa rétention PITR est de 7 jours par défaut. Pour des écritures critiques, `sp_wait_for_database_copy_sync` force la synchronisation d'une transaction ; la vue `sys.dm_geo_replication_link_status` (`replication_lag_sec`) mesure le retard, donc le RPO réel.

## Reprise régionale au moindre coût : le geo-restore

### Principe

- Restaure une base depuis la **dernière sauvegarde géo-répliquée** vers **n'importe quelle région**.
- Nécessite une redondance de sauvegarde **GRS ou GZRS**.
- Aucun coût de réplique en attente : seul le stockage géo-redondant des sauvegardes est payé.
- RTO **et** RPO « généralement de quelques minutes à quelques heures » selon la documentation Azure SQL : le RTO dépend de la réplication du stockage et de la charge de la région, le RPO de la taille des sauvegardes. Rien n'est garanti sous l'heure.
- Lors d'une panne régionale, de nombreux clients restaurent en même temps : la capacité n'est pas réservée.

### Comparatif des options de DR Azure SQL

| Option | RPO | RTO | Coût | Effort applicatif |
|---|---|---|---|---|
| Zone redundancy (HA) | 0 | < 30 s | Gratuit en BC/Premium, supplément en GP/Hyperscale | Aucun |
| Failover group | > 0, secondes | < 60 s | Secondaire facturé (sauf standby replica) | Aucun (listener) |
| Active geo-replication | > 0, secondes | < 60 s | Secondaire(s) facturé(s) | Changer la chaîne de connexion |
| Geo-restore | Minutes à heures | Minutes à heures | Stockage GRS seulement | Recréer la configuration |

## PostgreSQL, MySQL et SQL Server dans une VM

### Azure Database for PostgreSQL flexible server

- Sauvegardes snapshot + WAL, rétention **7 jours par défaut, de 7 à 35 jours**, PITR avec un RPO de l'ordre de **5 min**.
- Stockage des sauvegardes ZRS (ou LRS si la région n'a pas de zones).
- **Geo-redundant backup** : à activer **à la création du serveur seulement** ; copie vers la **région appairée** ; RPO jusqu'à **1 h** ; pas de PITR dans la région distante ; attendre 1 h après la création.
- **Read replicas géographiques + virtual endpoints** : DR vers n'importe quelle région, avec un endpoint stable.
- **LTR via Azure Backup** (Backup vault) jusqu'à **10 ans** : v1 logique (pg_dump, 1 Tio max, restauration sous forme de fichiers) ; v2 physique en préversion (PostgreSQL 15 et plus). L'immutabilité des sauvegardes natives est en préversion.

### SQL Server dans une VM

- **Sauvegarde** : Azure Backup pour SQL dans une VM (logs toutes les 15 min, restauration à la seconde ; voir [03 — Azure Backup](03-azure-backup.md)), ou sauvegarde native SQL Server vers une URL (Blob Storage), éventuellement dans une autre région.
- **HA et DR** : **Always On availability groups** (réplica synchrone dans une autre zone, réplica asynchrone dans une autre région), failover cluster instance ou log shipping ; ASR pour les tiers applicatifs autour.
- **Coût** : un réplica **passif** réservé à la DR ne coûte pas de licence SQL Server avec la **Software Assurance** ; en **paiement à l'usage**, c'est aussi le cas quand tous les réplicas sont dans Azure (type de licence **HA/DR** sur la ressource SQL virtual machine).

## Sauvegarde de Cosmos DB : continuous ou periodic

### Continuous backup

| Tier | Fenêtre de restauration | Coût du stockage des sauvegardes |
|---|---|---|
| Continuous7Days | 7 jours | Aucun |
| Continuous30Days | 30 jours | Facturé |
| Continuous35Days | 35 jours | Facturé |

- Restauration **à la seconde**, toujours facturée à l'opération.
- Cibles : un **nouveau compte** (compte entier, bases ou conteneurs choisis), ou le **compte existant** pour une base ou un conteneur **supprimé**.
- **Non restauré** : firewall, VNet, RBAC, private endpoints, régions, procédures stockées, triggers, UDF. À reprendre par IaC.
- API prises en charge : NoSQL, MongoDB, Gremlin, Table. **Pas Cassandra**.
- Les sauvegardes sont stockées en LRS ou ZRS **dans chaque région** du compte : elles ne sont pas géo-redondantes par elles-mêmes. C'est l'ajout de régions qui apporte la géo-résilience.
- **Migration** de periodic vers continuous : **à sens unique et irréversible** (« Once you migrate from periodic mode to continuous mode, you can't switch back »). Tier par défaut après migration : 30 jours. Le passage d'un tier continu à un autre (7, 30, 35 jours) reste libre dans les deux sens ; raccourcir la fenêtre fait perdre immédiatement les points plus anciens.

### Periodic backup

- Sauvegarde **complète toutes les 4 h** par défaut, **2 copies** conservées gratuitement (intervalle et rétention configurables, copies supplémentaires facturées).
- Stockage **GRS** vers la région appairée par défaut (LRS ou ZRS possibles).
- Restauration **par demande au support**, dans un **nouveau compte** mono-région. Un conteneur supprimé reste récupérable 30 jours.
- Rôle utile : **CosmosBackupOperator** (peut lancer une restauration sans pouvoir modifier le compte).

### Continuous ou periodic ?

| Critère | Continuous | Periodic |
|---|---|---|
| Granularité | Seconde | Intervalle (4 h par défaut) |
| Restauration | Libre-service (portail, CLI, PowerShell) | Ticket au support |
| Restauration dans le compte existant | Oui (bases ou conteneurs supprimés) | Non |
| Coût | 7 jours sans frais de stockage ; 30 et 35 jours facturés | 2 copies gratuites |
| Cassandra | Non | Oui |
| Changement de mode | Pas de retour vers periodic | Migration vers continuous possible (irréversible) |

La HA et la DR multi-région de Cosmos DB (cohérence, PPAF, multi-region writes) sont traitées dans [06 — HA](06-ha.md).

## Commandes de mise en œuvre (approfondissement)

Azure SQL : rétention PITR, redondance des sauvegardes, LTR et failover group.

```bash
# Rétention PITR de 28 jours et différentielle toutes les 24 h
az sql db str-policy set --resource-group rg-data --server sql-weu --name orders \
  --retention-days 28 --diffbackup-hours 24

# Sauvegardes géo-zone-redondantes pour garder le geo-restore
az sql db update --resource-group rg-data --server sql-weu --name orders \
  --backup-storage-redundancy GeoZone

# LTR : 6 semaines, 12 mois, 10 ans (sauvegarde annuelle de la semaine 20)
az sql db ltr-policy set --resource-group rg-data --server sql-weu --database orders \
  --weekly-retention "P6W" --monthly-retention "P12M" \
  --yearly-retention "P10Y" --week-of-year 20

# Failover group, politique customer managed (Manual)
az sql failover-group create --name fog-orders --resource-group rg-data \
  --server sql-weu --partner-server sql-neu --add-db orders billing \
  --failover-policy Manual

# Bascule planifiée (exécutée sur le serveur secondaire)
az sql failover-group set-primary --name fog-orders --resource-group rg-data --server sql-neu

# Bascule forcée pendant une panne
az sql failover-group set-primary --name fog-orders --resource-group rg-data \
  --server sql-neu --allow-data-loss
```

PostgreSQL flexible server et Cosmos DB :

```bash
# PostgreSQL : rétention 35 jours, geo-redundant backup (à la création seulement), HA zone-redundant
az postgres flexible-server create --resource-group rg-data --name pg-orders \
  --location westeurope --tier GeneralPurpose --sku-name Standard_D4ds_v5 \
  --backup-retention 35 --geo-redundant-backup Enabled --high-availability ZoneRedundant

# Cosmos DB : migration de periodic vers continuous (irréversible ; tier par défaut : 30 jours)
az cosmosdb update --resource-group rg-data --name cosmos-orders \
  --backup-policy-type Continuous --continuous-tier Continuous7Days

# Cosmos DB : restauration à la seconde dans un nouveau compte
az cosmosdb restore --resource-group rg-data --account-name cosmos-orders \
  --target-database-account-name cosmos-orders-restored \
  --restore-timestamp "2026-12-20T09:15:00Z" --location westeurope
```

## Tableaux de comparaison / de décision

### Exigence → solution

| Exigence | Solution |
|---|---|
| Annuler une mise à jour erronée d'hier sur Azure SQL | PITR (nouvelle base) |
| Conserver une sauvegarde annuelle 10 ans, non modifiable | LTR `Y=10` + immutabilité |
| Basculer 5 bases ensemble sans changer la chaîne de connexion | Failover group |
| DR SQL au coût minimal, RTO de quelques heures accepté | Geo-restore (sauvegardes GRS) |
| Résidence stricte des données dans un pays sans paire | Sauvegardes ZRS/LRS + réplication applicative vers une région du même pays (geo-restore désactivé) |
| Lecture analytique dans une autre région | Active geo-replication (secondaire lisible) |
| Restaurer à la seconde un conteneur Cosmos DB supprimé | Continuous backup, restauration dans le compte existant |
| Rétention 10 ans pour PostgreSQL flexible server | Azure Backup (Backup vault) LTR |
| Bases système et jobs SQL Agent à reprendre sur MI | Recréer par script : non répliqués par le failover group |

### Où se trouve la base restaurée ?

| Mécanisme | Cible |
|---|---|
| PITR SQL | Nouvelle base, même serveur |
| Geo-restore SQL | Nouvelle base, n'importe quel serveur, n'importe quelle région |
| LTR SQL | Nouvelle base, même abonnement |
| Cosmos continuous | Nouveau compte, ou compte existant (ressources supprimées) |
| Cosmos periodic | Nouveau compte (via le support) |
| PostgreSQL PITR | Nouveau serveur |

## Pièges d'examen

- Croire que PITR restaure « sur place » : il crée toujours une nouvelle base.
- Utiliser PITR pour une conservation de 7 ans : le maximum est 35 jours, il faut LTR.
- Choisir la redondance de sauvegarde LRS/ZRS et compter sur le geo-restore : il est désactivé.
- Recommander l'active geo-replication quand l'énoncé exige que la chaîne de connexion ne change pas : il faut un failover group.
- Mettre le secondaire d'un failover group dans la même région : interdit.
- Choisir la politique Microsoft managed pour un RTO de quelques minutes : la grace period est d'au moins 1 h.
- Oublier de configurer la politique LTR sur le secondaire d'un failover group.
- Penser que le continuous backup de Cosmos DB restaure aussi les règles réseau et le RBAC : non.
- Vouloir revenir de continuous à periodic sur Cosmos DB : impossible.
- Activer le geo-redundant backup PostgreSQL sur un serveur existant : il ne se configure qu'à la création.

## Questions flash

1. Quelle est la plage de rétention PITR d'Azure SQL Database, et sa valeur par défaut ?
<details><summary>Réponse</summary>

1 à 35 jours (1 à 7 en Basic), 7 jours par défaut.
</details>

2. Que devient une sauvegarde LTR si le serveur logique est supprimé ?
<details><summary>Réponse</summary>

Elle est conservée jusqu'à son expiration. Les sauvegardes PITR, elles, sont perdues avec le serveur.
</details>

3. Que signifie `W=6, M=12, Y=10, WeekOfYear=20` ?
<details><summary>Réponse</summary>

6 sauvegardes hebdomadaires, 12 mensuelles et 10 annuelles, la sauvegarde annuelle étant celle de la semaine 20.
</details>

4. Quel est l'intérêt du listener d'un failover group ?
<details><summary>Réponse</summary>

L'application garde la même chaîne de connexion : le listener lecture-écriture pointe toujours vers le primaire, même après une bascule.
</details>

5. Pourquoi préférer la politique customer managed à Microsoft managed ?
<details><summary>Réponse</summary>

Microsoft managed n'agit qu'après une grace period d'au moins 1 h et bascule tous les failover groups de la région ; customer managed laisse le client décider et maîtriser son RTO.
</details>

6. Quelle condition faut-il pour pouvoir faire un geo-restore ?
<details><summary>Réponse</summary>

Une redondance de stockage des sauvegardes GRS ou GZRS. Avec LRS ou ZRS, le geo-restore est désactivé.
</details>

7. Quels sont les tiers de continuous backup Cosmos DB, et lequel n'a pas de coût de stockage ?
<details><summary>Réponse</summary>

7, 30 et 35 jours. Le tier 7 jours n'a pas de coût de stockage des sauvegardes (la restauration reste facturée).
</details>

8. Comment restaurer une sauvegarde Cosmos DB en mode periodic ?
<details><summary>Réponse</summary>

Par une demande au support, vers un nouveau compte.
</details>

9. Quand activer la sauvegarde géo-redondante d'un PostgreSQL flexible server ?
<details><summary>Réponse</summary>

À la création du serveur seulement. Elle copie vers la région appairée avec un RPO pouvant atteindre 1 h.
</details>

10. Un failover group SQL Managed Instance réplique-t-il les logins et les jobs SQL Agent ?
<details><summary>Réponse</summary>

Non : les bases système ne sont pas répliquées. Il faut recréer logins et jobs sur le secondaire.
</details>

## Sources

- https://learn.microsoft.com/en-us/azure/azure-sql/database/automated-backups-overview — fréquences des sauvegardes, PITR 1 à 35 jours, redondance du stockage, geo-restore, Hyperscale
- https://learn.microsoft.com/en-us/azure/azure-sql/database/long-term-retention-overview — politique W/M/Y, délai de 7 jours, LTR sur le secondaire, immutabilité
- https://learn.microsoft.com/en-us/azure/azure-sql/database/failover-group-sql-db — listeners, politiques de bascule, grace period, zone redundancy du secondaire, seeding
- https://learn.microsoft.com/en-us/azure/azure-sql/database/active-geo-replication-overview — 4 secondaires, même tier, standby replica, synchronisation et retard
- https://learn.microsoft.com/en-us/azure/azure-sql/database/business-continuity-high-availability-disaster-recover-hadr-overview — RTO/RPO par mécanisme, tableau geo-replication vs failover group
- https://learn.microsoft.com/en-us/azure/azure-sql/managed-instance/failover-group-sql-mi — failover group MI, DNS zone partner, bases système, seeding 360 Go/h
- https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/concepts-backup-restore — rétention 7 à 35 jours, geo-redundant backup à la création, RPO 1 h
- https://learn.microsoft.com/en-us/azure/backup/backup-azure-database-postgresql-flex-overview — LTR PostgreSQL via Azure Backup jusqu'à 10 ans
- https://learn.microsoft.com/en-us/azure/cosmos-db/continuous-backup-restore-introduction — tiers 7/30/35 jours, éléments non restaurés, API prises en charge
- https://learn.microsoft.com/en-us/azure/cosmos-db/periodic-backup-restore-introduction — sauvegarde toutes les 4 h, 2 copies, restauration via le support
- https://learn.microsoft.com/en-us/azure/cosmos-db/migrate-continuous-backup — migration « one-way and isn't reversible », tier par défaut de 30 jours, changement libre entre tiers continus, commandes CLI
- https://learn.microsoft.com/en-us/azure/azure-sql/virtual-machines/windows/business-continuity-high-availability-disaster-recovery-hadr-overview — options HADR de SQL Server dans une VM, réplica de DR gratuit (Software Assurance ou paiement à l'usage tout-Azure)
