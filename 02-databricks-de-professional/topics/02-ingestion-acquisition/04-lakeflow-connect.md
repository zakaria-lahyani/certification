# Lakeflow Connect pour bases relationnelles (CDC) — Databricks DE Professional
> Fiche détaillée du sujet « Lakeflow Connect » de la mind map de [02 — Data Ingestion & Acquisition](../02-ingestion-acquisition.md). Section(s) du guide officiel : **Section 2 — Data Ingestion & Acquisition** (« *Configure CDC ingestion pipelines from relational database sources, including SQL Server, MySQL, and PostgreSQL, using Lakeflow Connect* »).

## L'essentiel en 5 lignes
- **Base OLTP + inserts/updates/deletes + continu + peu de code = Lakeflow Connect** (connecteurs managés CDC) : destination = **streaming tables** Delta gouvernées par UC, **250 tables max** par pipeline, SCD 1 par défaut, SCD 2 en option.
- **Gateway-based** : connexion UC + **ingestion gateway** sur **compute classique** qui tourne **en continu** (payée même pipeline inactif) + **staging volume** UC (purgé après **30 jours**) + **ingestion pipeline serverless** planifié.
- **Integrated CDC** : **un seul pipeline** qui extrait à chaque update (pas de gateway continue), référence une connexion UC (`connection_name`) ; SQL Server et MySQL (chemin documenté pour les nouveaux clients MySQL).
- **Prérequis source** : SQL Server = **Change Tracking** (exige une **PK**, recommandé) ou **CDC** (sans PK) ; MySQL = **binlog `ROW` + `FULL`**, 5.7.44+ ; PostgreSQL (Public Preview) = **`wal_level = logical`**, `pgoutput`, **1 publication + 1 slot par base**, PostgreSQL 13+.
- **Schéma** : ajout/suppression de colonnes OK, **changement de type non supporté**, renommage = full refresh (SQL Server, PostgreSQL) ou « nouvelle colonne + colonne supprimée » (MySQL) ; un full refresh **efface l'historique SCD 2**.

## Où se place Lakeflow Connect
| Besoin | Outil |
|---|---|
| Répliquer une base en continu (CDC, deletes inclus) | **Lakeflow Connect** connecteur CDC |
| Base sans CDC activable, colonne de modification fiable | Lakeflow Connect **query-based** |
| Interroger sans copier | Lakehouse Federation ([07](07-federation.md)) |
| Le flux CDC est déjà dans Kafka (Debezium) | Structured Streaming + AUTO CDC ([03](03-cdc-pipelines.md)) |
| Recevoir les tables d'un autre compte Databricks | OpenSharing ([05](05-opensharing.md)) |

- Connecteurs de bases documentés : **MySQL**, **PostgreSQL**, **SQL Server**, **Oracle** (LogMiner). L'examen cite SQL Server, MySQL et PostgreSQL.
- Doc Federation : « *Databricks recommends Lakeflow Connect if performance on higher data volumes and lower latency are priorities* ».
- Vocabulaire de base (connexion, pipeline d'ingestion, connecteurs SaaS) : [fiche Associate Lakeflow Connect](../../../01-databricks-de-associate/topics/02-ingestion-loading/05-lakeflow-connect.md).

## Gateway classique continue
### Composants
| Composant | Rôle | Compute |
|---|---|---|
| **Connexion UC** | Securable qui porte les identifiants de la base | — |
| **Ingestion gateway** | Extrait snapshot initial, logs de changements et métadonnées ; « *runs continuously to capture changes before change logs can be truncated in the source* » | **Classique**, dans le VPC/VNet du workspace |
| **Staging volume** | Volume UC où la gateway dépose les données ; permet au pipeline de tourner à son rythme et de reprendre après panne ; purge auto après **30 jours** | — |
| **Ingestion pipeline** | Applique snapshot + changements dans les streaming tables | **Serverless** |
| **Tables de destination** | Streaming tables (Delta) | — |

- « *you provision and pay for its classic compute even when your ingestion pipeline is idle* ».
- Gateway : politique *Job Compute*, `cluster_type = dlt`, `runtime_engine = STANDARD` ; **driver ≥ 8 cœurs** ; workers petits (1 par défaut, autoscale possible). Un snapshot initial peut **échouer sur un compute sous-dimensionné**.
- **Ne jamais arrêter la gateway manuellement**. Le pipeline d'ingestion, lui, ne supporte **pas** le mode continu : on le **planifie** (job).
- Réseau : « *Any network path that allows the gateway to reach the database is supported* » (VPN, ExpressRoute, Direct Connect, peering, endpoint public), y compris **cross-cloud**. Pas en Free Edition (compute classique requis).

### Déclaration en bundle (extrait condensé de la doc)
```yaml
resources:
  pipelines:
    gw_pipeline:                         # ingestion gateway
      continuous: true                   # la gateway est continue
      catalog: ops
      schema: staging
      gateway_definition:
        connection_name: sqlserver_prod  # connexion UC de type SQLSERVER
        gateway_storage_catalog: ops
        gateway_storage_schema: staging
    ingest_pipeline:                     # ingestion pipeline
      continuous: false
      serverless: true
      catalog: main
      schema: bronze_erp
      ingestion_definition:
        ingestion_gateway_id: ${resources.pipelines.gw_pipeline.id}
        table_configuration:
          scd_type: SCD_TYPE_1           # défaut
        objects:
          - schema:                      # tout le schéma (nouvelles tables incluses)
              source_catalog: erp
              source_schema: dbo
              destination_catalog: main
              destination_schema: bronze_erp
          - table:
              source_catalog: erp
              source_schema: sales
              source_table: orders
              destination_catalog: main
              destination_schema: bronze_erp
              table_configuration:
                scd_type: SCD_TYPE_2
  jobs:
    ingest_schedule:
      schedule: { quartz_cron_expression: "0 */30 * * * ?", timezone_id: UTC }
      tasks:
        - task_key: run_ingestion
          pipeline_task: { pipeline_id: "${resources.pipelines.ingest_pipeline.id}" }
```
- Interfaces : **UI** (*Data Ingestion → SQL Server*), **API**, **Declarative Automation Bundles** (ex-Databricks Asset Bundles), notebook, Terraform. En API, créer d'abord la connexion dans Catalog Explorer. Structure des bundles : [01 — Bundles](../01-code-python-sql/01-bundles.md).
- Multi-utilisateurs : un admin crée la **connexion** ; des non-admins créent ensuite les paires gateway/pipeline.

### Full refresh et reprise
- *Auto full refresh* (défaut **off**) : tente de corriger seul les incidents (ex. logs nettoyés côté source) en rechargeant la table ; `auto_full_refresh_policy` (`enabled`, `min_interval_hours`), surchargeable par table ; fenêtre planifiée `full_refresh_window` (`start_hour`, `days_of_week`, `time_zone_id`).
- Un full refresh d'une table SCD 2 **efface son historique**.

## Integrated CDC
| | Gateway-based (« standard CDC ») | **Integrated CDC** |
|---|---|---|
| Pipelines | 2 (gateway + ingestion) | **1** |
| Extraction | Gateway continue | « *The pipeline embeds extraction in each update* » |
| Référence | `ingestion_gateway_id` | `connection_name` (connexion UC) + `connector_type: CDC` |
| Staging | Géré par la gateway | `data_staging_options` (sinon volume auto-créé dans le schéma de destination : `CREATE VOLUME` requis) |
| Compute | Gateway classique + pipeline serverless | Classique par défaut (`serverless: false`), serverless possible si le réseau serverless atteint la base |
| Mode | Pipeline planifié | Triggered par défaut ; **continu en Beta** |
| Sélection de colonnes | Oui (API) | **Non** pour SQL Server (`include_columns`/`exclude_columns`) ; oui pour MySQL |
| Tables | 250 max | SQL Server : **300 recommandées max** |
| Disponibilité | SQL Server ; PostgreSQL (Public Preview) ; MySQL : « *Public Preview and isn't available to new customers* » | SQL Server (fonctionnalité à faire activer par l'account team, création **sans UI**), MySQL |

- Intérêt de la gateway : capter les changements **avant troncature des logs source** et découpler le planning. Intérêt de l'integrated : **plus simple et moins cher** sans capture continue (attention alors à la rétention des logs côté source entre deux runs).
- `connection_name` et `connector_type` **ne se modifient plus** après création.
- La doc PostgreSQL mentionne un « *partial row update mode* » sur un pipeline integrated CDC (disponibilité PostgreSQL en integrated : à vérifier).

## SQL Server CT ou CDC
| | **Change Tracking (CT)** | **Change Data Capture (CDC)** |
|---|---|---|
| Clé primaire | **Obligatoire** | Non requise |
| Charge source | Légère | Plus lourde |
| Contenu | Dernier état (pas les états intermédiaires entre deux lectures) | Chaque opération |
| Version | SQL Server **2012+** | **2012 SP1 CU3+** ; **Enterprise** requis avant 2016 |
| Recommandation | « *for any table with a primary key* » | Tables **sans PK**, ou besoin de chaque changement (SCD 2 fin) |

- Si CT **et** CDC sont actifs sur une table : le connecteur utilise **CT**.
- Préparation : version, pare-feu, **utilisateur dédié** avec les privilèges documentés, puis **script d'objets utilitaires** fourni par Databricks (gestion des permissions, activation de CT et de CDC). Pas de read replica / secondaire pour CT et CDC.
- Authentification SQL Server : **basic** (user/password) **et OAuth U2M / M2M** (seul des trois connecteurs à accepter OAuth).
- SCD 2 + CT : les changements intermédiaires entre deux lectures ne sont pas conservés ; utiliser **CDC** pour garder chaque changement.

## MySQL binlog ROW FULL
| Paramètre | Valeur requise |
|---|---|
| Binary logging | Activé |
| `binlog_format` | **`ROW`** (pas `STATEMENT`, pas `MIXED`) |
| `binlog_row_image` | **`FULL`** |
| `binlog_row_value_options` | **Vide** (`PARTIAL_JSON` non supporté) |
| Utilisateur | Privilèges de **réplication** (liste exacte des GRANT : page dédiée, à vérifier) |

| Plateforme | Version minimale |
|---|---|
| Amazon RDS for MySQL | **5.7.44** (standalone et HA) |
| Amazon Aurora MySQL | 5.7.mysql_aurora.2.12.2 ; HA : **instance primaire seulement** |
| Aurora Serverless | Supporté |
| Azure Database for MySQL Flexible | 5.7.44 |
| MySQL sur EC2, GCP Cloud SQL | 5.7.44 |

- **Pas de proxy** qui termine les connexions (**Amazon RDS Proxy** non supporté). **Pas de read replicas Aurora** ; read replicas OK pour RDS, Azure et EC2.
- Architecture : **integrated CDC** pour les nouveaux clients (gateway-based en Public Preview fermée).
- Auth : **basic** uniquement. Renommage de colonne = nouvelle colonne + colonne supprimée. Sélection de colonnes (API) en integrated CDC.
- SCD 2 : sur une table avec PK, le champ `sequence_by` de `__END_AT` est `NULL` lors d'un delete, sauf si la colonne fait partie de la PK.
- Penser à la **rétention du binlog** côté source (si la gateway ou le pipeline prend trop de retard, les changements peuvent être perdus → full refresh).

## PostgreSQL wal logical
Connecteur en **Public Preview** (accès via l'account team), **PostgreSQL 13+**.

```sql
-- 1. Niveau WAL (puis redémarrage)
SHOW wal_level;                           -- doit valoir logical
-- RDS/Aurora : rds.logical_replication = 1 ; Azure : paramètre serveur ;
-- Cloud SQL : cloudsql.logical_decoding ; AlloyDB : alloydb.logical_decoding = on

-- 2. Utilisateur de réplication
CREATE USER databricks_replication WITH PASSWORD '<pwd>';
GRANT CONNECT ON DATABASE sales TO databricks_replication;
GRANT USAGE ON SCHEMA public TO databricks_replication;
GRANT SELECT ON TABLE public.orders TO databricks_replication;
ALTER USER databricks_replication WITH REPLICATION;
GRANT rds_replication TO databricks_replication;      -- RDS / Aurora seulement

-- 3. Replica identity
ALTER TABLE public.events REPLICA IDENTITY FULL;      -- sans PK, ou PK + grosses colonnes TOAST

-- 4. Publication (table owner ou superuser) AVANT le slot
CREATE PUBLICATION databricks_publication FOR TABLE public.orders, public.events;
-- FOR ALL TABLES : superuser ; tables partitionnées : WITH (publish_via_partition_root = true)

-- 5. Slot, en tant qu'utilisateur de réplication
SET ROLE databricks_replication;
SELECT pg_create_logical_replication_slot('databricks_slot', 'pgoutput');
RESET ROLE;
```
| Point | Règle |
|---|---|
| Plugin | **`pgoutput` uniquement** |
| Cardinalité | **1 publication + 1 slot par base** ; publication **avant** slot |
| Replica identity | PK sans TOAST : `DEFAULT` ; PK + TOAST : `FULL` (ou `DEFAULT` avec *partial row update mode* en integrated CDC) ; sans PK : **`FULL`** |
| `max_replication_slots` | ≥ nombre de bases répliquées + besoins existants |
| `max_wal_senders` | ≥ nombre de slots + existant, « *slightly higher* » |
| `max_slot_wal_keep_size` | **Ne pas laisser `-1`** (défaut = WAL illimité) ; valeur finie |
| Suppression du pipeline | **Supprimer le slot à la main** (sinon le WAL grossit) |

- Auth : **basic** uniquement. SCD 2 supporté. Renommage = full refresh. Sélection de colonnes (API) supportée.

## SCD et évolution de schéma
```yaml
table_configuration:
  scd_type: SCD_TYPE_2          # SCD_TYPE_1 (défaut), SCD_TYPE_2, APPEND_ONLY (query-based)
  sequence_by: updated_at       # optionnel, une colonne
```
- « *By default, history tracking is off (SCD type 1)* ». En UI : *History tracking = On*.
- Colonnes `__START_AT` / `__END_AT` (structs : `__cdc_internal_value`, `__cdc_timestamp_value`, colonne `sequence_by`, `__is_snapshot`) ; `__END_AT = NULL` pour la version courante.
- Supprimer une table ou une colonne côté source **ne supprime pas** les données de destination, même en SCD 1.
- Type de la colonne `sequence_by` modifié à la source : `APPLY_CHANGES_SEQUENCE_BY_TYPE_CHANGED`, full refresh nécessaire.

| Changement source | SQL Server | MySQL | PostgreSQL |
|---|---|---|---|
| Nouvelle / colonne supprimée | OK | OK | OK |
| Changement de type | **Non supporté** | **Non supporté** | **Non supporté** |
| Renommage | Full refresh | Nouvelle + supprimée | Full refresh |
| Nouvelle table | OK si schéma entier ingéré | Idem | Idem |

## Connecteurs query-based (alternative sans CDC)
- Interrogent la source avec une **colonne curseur** monotone (timestamp ou entier) : lignes > high-water mark du run précédent. Sources : Oracle, Teradata, SQL Server, MySQL, MariaDB, PostgreSQL (connexion), ou toute source Federation (foreign catalog).
- **Pas de gateway, pas de staging**, serverless par défaut. Modes `SCD_TYPE_1`, `SCD_TYPE_2`, `APPEND_ONLY`.
- Limites : ne capte pas les états intermédiaires ; deletes physiques en **Beta** (soft deletes via `deletion_condition`) ; plus de charge sur la source ; curseur `NULL` ignoré ; un curseur « date de création » rate les updates ; changer de curseur = full refresh ; indexer le curseur (B-tree).

## Tableaux de comparaison / de décision
| Énoncé | Réponse |
|---|---|
| SQL Server, tables avec PK, impact minimal sur la source | **Change Tracking** |
| SQL Server, tables legacy sans PK | **CDC** sur ces tables |
| Capturer chaque changement intermédiaire en SCD 2 (SQL Server) | CDC plutôt que CT |
| MySQL Aurora read replica comme source | Non supporté : primaire |
| MySQL derrière RDS Proxy | Non supporté : connexion directe |
| PostgreSQL sans PK | `REPLICA IDENTITY FULL` |
| Logs source purgés vite, besoin de ne rien perdre | Gateway continue |
| Coût minimal, ingestion quelques fois par jour | Integrated CDC (si dispo pour la source) |
| Base sans CDC ni binlog | Query-based avec colonne curseur |
| Workspace Free Edition | Impossible (gateway classique) |

| Alternative à éliminer | Pourquoi |
|---|---|
| JDBC nocturne en full reload | Pas de deletes propres, pas continu, lourd |
| Export CSV + Auto Loader | Perd les deletes, latence |
| OpenSharing | Ne lit pas une base OLTP |
| Federation | Ne réplique pas (lecture à la demande) |
| Debezium + Kafka maison | Fonctionne, mais pas « *minimal custom code* » |

## Pièges d'examen
- **Change Tracking sur une table sans PK** : impossible, CDC requis.
- **Croire que CDC est préféré quand il y a une PK** : Databricks recommande CT.
- **`binlog_format = MIXED`** ou `binlog_row_image = MINIMAL` : non supporté, il faut `ROW` + `FULL`.
- **Plusieurs slots par base PostgreSQL** ou slot créé avant la publication : 1 publication + 1 slot par base, publication d'abord.
- **`max_slot_wal_keep_size = -1`** : WAL illimité, disque saturé si la gateway s'arrête.
- **Arrêter la gateway la nuit pour économiser** : elle doit tourner en continu (logs tronqués sinon).
- **Mettre le pipeline d'ingestion en continu** (gateway-based) : non supporté, on le planifie.
- **Changer le type d'une colonne source** en espérant une évolution auto : non supporté.
- **Full refresh d'une table SCD 2** : l'historique est perdu.
- **OAuth pour MySQL/PostgreSQL** : basic uniquement (OAuth seulement pour SQL Server).

## Questions flash
1. Composants d'une ingestion gateway-based ?
<details><summary>Réponse</summary>

Connexion UC, ingestion gateway (compute classique, continue), staging volume UC (purge 30 jours), ingestion pipeline serverless, streaming tables de destination.
</details>

2. Pourquoi la gateway tourne-t-elle en continu ?
<details><summary>Réponse</summary>

Pour capter les changements **avant que les logs source ne soient tronqués** ; elle est facturée même quand le pipeline est inactif.
</details>

3. SQL Server : CT ou CDC pour une table avec PK ? sans PK ? les deux actifs ?
<details><summary>Réponse</summary>

Avec PK : **CT** (recommandé). Sans PK : **CDC**. Les deux actifs : le connecteur utilise **CT**.
</details>

4. Paramètres binlog MySQL requis ?
<details><summary>Réponse</summary>

Binlog activé, `binlog_format = ROW`, `binlog_row_image = FULL`, `binlog_row_value_options` vide.
</details>

5. Version MySQL minimale (RDS, Azure, EC2, Cloud SQL) et proxy ?
<details><summary>Réponse</summary>

**5.7.44** ; les proxies qui terminent les connexions (RDS Proxy) ne sont pas supportés.
</details>

6. Quel plugin de décodage pour PostgreSQL, et combien de slots ?
<details><summary>Réponse</summary>

`pgoutput` uniquement ; **une publication et un slot par base**, publication créée avant le slot.
</details>

7. Statut du connecteur PostgreSQL et version minimale ?
<details><summary>Réponse</summary>

**Public Preview** (via l'account team), PostgreSQL **13+**.
</details>

8. Nombre maximal de tables par pipeline d'ingestion ?
<details><summary>Réponse</summary>

**250** (integrated CDC SQL Server : 300 recommandées au maximum).
</details>

9. Type SCD par défaut et comment activer l'historique ?
<details><summary>Réponse</summary>

SCD type 1 ; `table_configuration.scd_type: SCD_TYPE_2` (ou *History tracking = On* en UI).
</details>

10. Différence principale integrated CDC vs gateway-based ?
<details><summary>Réponse</summary>

Integrated CDC = un seul pipeline qui extrait à chaque update, sans gateway continue, via `connection_name` ; gateway-based = gateway continue + staging + pipeline séparé.
</details>

## Sources
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/cdc-overview — architecture, gateway classique continue facturée, staging 30 jours, pipeline serverless, réseau, connecteurs (dont Oracle)
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/sql-server-overview — standard vs integrated CDC, 250 tables, schéma, authentification (basic + OAuth U2M/M2M)
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/sql-server-integrated-pipeline — integrated CDC : un pipeline, `connection_name`, continu en Beta, 300 tables, pas d'UI
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/sql-server-pipeline — YAML bundle, compute de la gateway, planification, full refresh
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/sql-server-source-setup — CT vs CDC, versions, script d'objets utilitaires
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/mysql — integrated CDC, gateway fermée aux nouveaux clients, schéma, basic auth
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/mysql-source-setup — binlog ROW/FULL, versions, RDS Proxy, read replicas
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/postgresql — Public Preview, 250 tables, schéma, basic auth
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/postgresql-source-setup — `wal_level`, user, replica identity, publication/slot `pgoutput`, paramètres WAL
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/scd — SCD 1 par défaut, SCD 2, `__START_AT`/`__END_AT`, full refresh
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/query-based-overview — connecteurs query-based, curseur, pas de gateway
- https://docs.databricks.com/aws/en/query-federation/ — recommandation Lakeflow Connect pour volumes et latence
