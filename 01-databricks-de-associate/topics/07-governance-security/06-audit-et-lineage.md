# Audit, lineage, information schema et partage — Databricks DE Associate
> Fiche détaillée du sujet « Audit et lineage » de la mind map de [07 — Gouvernance et sécurité](../07-governance-security.md). Section(s) du guide officiel : 7 — Governance and Security (pas d'objectif dédié en août 2026 : notions d'appui pour la gouvernance ; les logs d'audit apparaissent aussi en section 6 — Troubleshooting, Monitoring & Optimization).

## L'essentiel en 5 lignes
- **Audit** : table système **`system.access.audit`** (qui a fait quoi, quand, d'où), Public Preview, rétention gratuite **395 jours** ; ou **livraison des logs en JSON** vers un stockage (fichiers **pouvant être écrasés**).
- **Lineage** : capturé **automatiquement** pour les requêtes UC (Spark DataFrame ou SQL), au niveau **table et colonne** ; onglet *Lineage* de Catalog Explorer ; tables **`system.access.table_lineage`** et **`system.access.column_lineage`**.
- **Information schema** : `<catalog>.information_schema` (un catalog) et `system.information_schema` (tout le metastore, sans `hive_metastore`), filtrés selon **tes** droits.
- Tables système : **lecture seule**, régionales pour la plupart, accessibles par défaut aux **account admins** seulement ; les autres reçoivent `USE CATALOG` + `USE SCHEMA` + `SELECT`.
- **OpenSharing** (ex-Delta Sharing) : share → recipient, lecture seule, sans copie ; pas de table avec masque/filtre au niveau table ; table ABAC seulement si le propriétaire du share est en `EXCEPT`.

## Les tables système (socle)
- Schéma `system` : `access` (audit, lineage), `billing` (usage, list_prices…), `compute`, `lakeflow` (jobs, pipelines), `query` (history), `storage`, `information_schema`, etc.
- **Activation** : il faut au moins un workspace UC dans le compte ; les schémas système s'activent par un account admin.
- **Accès** : « Account admins have access to the system tables by default. » Un metastore admin qui n'est pas account admin n'y a **pas** accès par défaut. Pour ouvrir : account admin + metastore admin (ou `MANAGE` sur le catalog `system` / le schema) qui accorde `USE CATALOG`, `USE SCHEMA`, `SELECT`.
- **Lecture seule** ; **gratuites** (on paie le compute qui les interroge) ; **pas de temps réel**.
- **Rétention** : 395 jours gratuits pour `access.audit`, `access.table_lineage`, `access.column_lineage`, `query.history` ; réglable par un account admin de 30 à 3 650 jours (au-delà de 395 : stockage facturé).
- **Régional / global** : la plupart sont **régionales** (données des workspaces de la même région) ; `access.audit` est régional pour les événements de workspace et global pour ceux de niveau compte ; `billing.usage` est global.
```sql
GRANT USE CATALOG ON CATALOG system TO `auditors`;
GRANT USE SCHEMA ON SCHEMA system.access TO `auditors`;
GRANT SELECT ON SCHEMA system.access TO `auditors`;
```

## system.access.audit
### Colonnes clés
| Colonne | Contenu |
|---|---|
| `event_time` / `event_date` | Horodatage UTC / date (**filtrer sur `event_date`** pour la performance) |
| `workspace_id` | Workspace (`0` pour les événements de niveau compte) |
| `user_identity.email` | Qui |
| `service_name` | Service : `unityCatalog` (y compris les événements de partage `deltaSharing*`), `clusters`, `jobs`, `notebook`, `databrickssql`… |
| `action_name` | Action : `getTable`, `deleteTable`, `updatePermissions`, `generateTemporaryTableCredential`, `createPolicy`… |
| `request_params` | Map des paramètres (ex. `full_name_arg`, `securable_full_name`, `changes`) |
| `response` | Code de statut, message d'erreur, résultat (exemple doc : `statusCode`, `errorMessage`, `result` ; nom exact des champs dans la table : à vérifier) |
| `source_ip_address`, `user_agent`, `session_id` | D'où |
| `identity_metadata` | `run_by`, `run_as` (ex. job exécuté sous un service principal) |
| `audit_level` | `ACCOUNT_LEVEL` ou `WORKSPACE_LEVEL` |

### Événements UC utiles
| `action_name` (service `unityCatalog`) | Signification |
|---|---|
| `getTable` | Un utilisateur demande les détails d'une table |
| `deleteTable` | Suppression d'une table |
| `updatePermissions` | Changement de permissions sur un securable (`securable_type`, `securable_full_name`, `changes`) |
| `generateTemporaryTableCredential` | Credential temporaire accordé pour une table : « who queried what and when » |
| `createPolicy` / `deletePolicy` / `getPolicy` | Création / suppression / lecture d'une policy ABAC |

- **Verbose audit logs** (option à activer) : ajoute par exemple `commandSubmit` / `commandFinish` (commandes sur SQL warehouse, avec le texte) et `runCommand` (cellule de notebook exécutée).
- Certaines clés sensibles de `request_params` (définitions de vues, de fonctions) ne sont visibles que des account admins.
- Requête depuis un compute **dedicated** : DBR 15.4 LTS+ et workspace serverless activé, sinon erreur `USE SCHEMA`.

### Requêtes d'exemple
```sql
-- Qui a modifié des permissions UC cette semaine ?
SELECT event_time, user_identity.email, request_params.securable_full_name, request_params.changes
FROM system.access.audit
WHERE event_date >= current_date() - INTERVAL 7 DAYS
  AND service_name = 'unityCatalog'
  AND action_name = 'updatePermissions'
ORDER BY event_time DESC;

-- Qui a accédé à une table sensible (30 derniers jours) ?
SELECT user_identity.email, action_name, count(*) AS n, max(event_time) AS dernier
FROM system.access.audit
WHERE event_date >= current_date() - INTERVAL 30 DAYS
  AND service_name = 'unityCatalog'
  AND action_name IN ('getTable', 'generateTemporaryTableCredential')
  AND (request_params.full_name_arg = 'prod.hr.salaries'
       OR request_params.table_full_name = 'prod.hr.salaries')
GROUP BY ALL ORDER BY n DESC;

-- Accès refusés
SELECT event_time, user_identity.email, action_name, response.error_message
FROM system.access.audit
WHERE event_date = current_date() AND response.status_code = 403;   -- nom du champ à vérifier
```
Les noms exacts des clés de `request_params` varient selon l'action (vérifier dans la référence des logs d'audit).

## Livraison des logs d'audit (JSON)
- Option historique : logs livrés en **JSON** dans un bucket / conteneur (un fichier par workspace + événements de compte dans la partition `workspaceId=0`).
- Latence : jusqu'à **1 heure** pour démarrer la livraison, puis les événements arrivent en général **sous 15 minutes**.
- **Écrasement** : « New JSON files are delivered every few minutes, potentially overwriting existing files. » Un fichier écrasé garde son contenu et peut recevoir des lignes en plus (sémantique exactly-once sans droit de lecture/suppression sur ton stockage). Retenu dans les questions officielles : les logs « peuvent être écrasés ».
- `requestParams` tronqué au-delà de 100 Ko.
- Databricks **recommande la table système** `system.access.audit` plutôt que l'export.

## Lineage
### Ce qui est capturé
- Automatiquement, pour les requêtes exécutées sur Databricks via **Spark DataFrame** ou **Databricks SQL** (notebooks, éditeur SQL, jobs, pipelines, dashboards), **jusqu'à la colonne**, agrégé sur tous les workspaces du metastore.
- Nœuds : tables, vues, MV, streaming tables, versions de modèles, chemins de fichiers, assets externes (via *external metadata*, ex. Power BI).
- Entités consommatrices : notebooks, jobs, pipelines Lakeflow, requêtes SQL, dashboards, Genie, alertes.
- UDF : lineage au niveau **table seulement**.

### Ce qui ne l'est pas
- Lineage antérieur au **1er septembre 2024**.
- Objets **renommés** (catalog, schema, table, vue, colonne) : lineage non conservé.
- **RDD**, **global temp views**, checkpointing de datasets Spark SQL, tables de `system.information_schema`.
- Requêtes qui ne passent pas par DataFrame/SQL ; JDBC et `spark-submit` sans entité (métadonnées d'entité nulles).
- Chemins : pas de lineage de colonnes pour les chemins dans Catalog Explorer (mais présent dans `column_lineage` via `source_path` / `target_path`).
- Les événements persistent même si la transaction est annulée (rollback).

### Voir le lineage
- **Catalog Explorer** → table → onglet **Lineage** → *See Lineage Graph* ; cliquer sur une arête pour les détails, sur une colonne pour ses dépendances amont/aval ; filtrer par *Jobs*, *Dashboards*.
- Droits : au moins **`BROWSE`** sur le catalog parent (et catalog accessible depuis le workspace) ; sans `BROWSE` ni `SELECT` sur une table, on ne peut pas explorer son lineage. Les notebooks/jobs/dashboards demandent aussi leurs droits workspace.
- Rétention : Catalog Explorer **indéfinie** (depuis le 1er sept. 2024 ; filtre par défaut sur 1 an) ; tables système **395 jours** glissants.
- Compute : streaming entre tables Delta DBR 11.3 LTS+ ; lineage de colonnes des pipelines DBR 13.3 LTS+.

### Tables système de lineage
| Colonne | Contenu |
|---|---|
| `source_table_full_name` / `target_table_full_name` | Nom à 3 niveaux |
| `source_path` / `target_path` | Chemin cloud (tables externes référencées par chemin) |
| `source_type` / `target_type` | `TABLE`, `PATH`, `VIEW`, `MATERIALIZED_VIEW`, `METRIC_VIEW`, `STREAMING_TABLE` |
| `entity_type`, `entity_id`, `entity_run_id` | `NOTEBOOK`, `JOB`, `PIPELINE`, `DASHBOARD_V3`, `DBSQL_QUERY`… |
| `created_by` | Utilisateur, service principal, « System-User »… |
| `event_time`, `event_date` | Horodatage / date de partition |
| `statement_id` | Jointure avec `system.query.history` |
| `source_column_name` / `target_column_name` | **column_lineage** uniquement |

- **Lecture seule** : source non nulle, cible nulle. **Écriture seule** : cible non nulle, source nulle. **Lecture + écriture** : les deux.
- `column_lineage` n'enregistre pas les événements sans source (ex. `INSERT ... VALUES`).
```sql
-- Qui alimente prod.gold.sales_daily, et avec quoi ?
SELECT DISTINCT source_table_full_name, entity_type, entity_id, created_by
FROM system.access.table_lineage
WHERE target_table_full_name = 'prod.gold.sales_daily'
  AND event_date >= current_date() - INTERVAL 30 DAYS;

-- Quelles tables en aval utilisent prod.silver.orders ? (analyse d'impact)
SELECT DISTINCT target_table_full_name
FROM system.access.table_lineage
WHERE source_table_full_name = 'prod.silver.orders' AND target_table_full_name IS NOT NULL;

-- D'où vient la colonne premium_feature_set ?
SELECT source_table_full_name, source_column_name
FROM system.access.column_lineage
WHERE target_table_full_name = 'prod.ml.car_features'
  AND target_column_name = 'premium_feature_set';
```

## Information schema
- Schéma de métadonnées **standard SQL**, **UC uniquement** (DBSQL / DBR 10.4 LTS+).
- `system.information_schema` : tous les catalogs du metastore (**sans** `hive_metastore`). `<catalog>.information_schema` : ce catalog seulement.
- **Filtré par tes droits** : « You see only the objects that you already have permission to access. » Pas besoin de grant spécifique.
- Vues principales : `catalogs`, `schemata`, `tables`, `columns`, `views`, `volumes`, `routines` ; privilèges : `catalog_privileges`, `schema_privileges`, `table_privileges`, `volume_privileges`, `routine_privileges` ; gouvernance : `row_filters`, `column_masks`, `abac_policy_definitions` ; tags : `catalog_tags`, `schema_tags`, `table_tags`, `column_tags`, `volume_tags` ; contraintes ; `shares`, `recipients`, `external_locations`…
- Identifiants stockés en **minuscules** : comparer directement, sans `lower()` ; filtrer sur `table_catalog` / `table_schema` (le `LIMIT` n'accélère pas).
```sql
SELECT table_name, table_type, last_altered
FROM system.information_schema.tables
WHERE table_catalog = 'prod' AND last_altered > current_timestamp() - INTERVAL 24 HOURS;

SELECT table_name, column_name FROM prod.information_schema.columns
WHERE table_schema = 'sales' AND data_type = 'DOUBLE';

SELECT grantee, privilege_type FROM prod.information_schema.table_privileges
WHERE table_schema = 'sales' AND table_name = 'orders';
```

## OpenSharing (ex-Delta Sharing)
- **Renommage** : Delta Sharing est devenu **OpenSharing** (juin 2026). Les deux noms peuvent apparaître.
- **Objets** (sous le metastore) : **share** (collection en **lecture seule** de tables, partitions, vues, volumes…), **recipient** (destinataire), **provider** (émetteur, côté destinataire).
- **Modèles** :
  - **Databricks-to-Databricks** : le destinataire a un workspace UC ; identifiant de partage (`USING ID`) ; supporte aussi notebooks, volumes, modèles.
  - **Open sharing** : n'importe quel client (token bearer ou fédération OIDC), activation par lien.
- **Sans copie** (pas de réplication ; frais d'egress possibles inter-cloud/région).
```sql
CREATE SHARE IF NOT EXISTS sales_share COMMENT 'Ventes pour partenaire';      -- CREATE SHARE sur le metastore
ALTER SHARE sales_share ADD TABLE prod.sales.orders AS sales.orders WITH HISTORY;
ALTER SHARE sales_share ADD SCHEMA prod.ref;                                   -- DBR 13.3 LTS+
CREATE RECIPIENT partner_dbx USING ID 'azure:westus:f12dcb34-...';             -- Databricks-to-Databricks
CREATE RECIPIENT partner_open;                                                 -- open sharing (token)
DESCRIBE RECIPIENT partner_open;                                               -- lien d'activation
GRANT SELECT ON SHARE sales_share TO RECIPIENT partner_dbx;                    -- seul privilège possible
REVOKE SELECT ON SHARE sales_share FROM RECIPIENT partner_dbx;
SHOW GRANTS ON SHARE sales_share;
SHOW GRANTS TO RECIPIENT partner_dbx;
```
- Ajouter une table au share : propriétaire du share + `USE CATALOG`, `USE SCHEMA`, `SELECT` sur la table (à conserver tant que la table est partagée).
- Créer un recipient : metastore admin ou `CREATE RECIPIENT`.
- **Limites** : pas de table avec **row filter / column mask au niveau table** ; table protégée par **ABAC** seulement si le propriétaire du share est dans `EXCEPT` ; pas de shallow clone, de colonnes `VOID`, de contraintes foreign key. Pour restreindre ce que voit un recipient : **vue dynamique** basée sur les propriétés du recipient, ou partition.
- Audit côté provider : événement `deltaSharingQueriedTable` (actions préfixées `deltaSharing`, journalisées sous le `service_name` `unityCatalog`).

## Tableaux de comparaison / de décision
| Question | Outil |
|---|---|
| Qui a lu / modifié / supprimé tel objet, qui a changé un droit ? | `system.access.audit` |
| Quelles tables en aval cassent si je modifie cette colonne ? | Lineage (`column_lineage` ou graphe) |
| D'où viennent les données de cette table gold ? | Lineage (`table_lineage`) |
| Quelles tables ont été modifiées hier ? Qui a quel droit ? | `information_schema` |
| Quelles requêtes SQL ont tourné, combien de temps ? | `system.query.history` |
| Exporter les logs vers un SIEM | Livraison des logs d'audit (JSON) |
| Partager une table avec un partenaire sans copie | OpenSharing (share + recipient) |

| | Audit | Lineage | Information schema |
|---|---|---|---|
| Répond à | Qui / quoi / quand | D'où / vers où | Quoi existe, qui a quels droits |
| Source | `system.access.audit`, logs JSON | `system.access.*_lineage`, Catalog Explorer | `information_schema` |
| Rétention | 395 j (table système) | 395 j (tables), indéfinie (UI) | État courant |
| Filtrage par droits | Accès à la table système | `BROWSE`/`SELECT` | Oui, automatique |

## Pièges d'examen
- Chercher l'historique des accès dans `information_schema` : c'est l'état courant, pas l'historique → `system.access.audit`.
- Croire que les fichiers JSON d'audit livrés sont immuables : ils peuvent être **écrasés**.
- Croire que tout metastore admin voit les tables système : par défaut seuls les **account admins**.
- Penser que le lineage survit à un renommage : non.
- Penser que le lineage couvre les RDD : non (DataFrame ou SQL).
- Interroger `system.information_schema` pour des tables `hive_metastore` : elles n'y sont pas.
- Filtrer l'audit sur `event_time` sur une longue période : préférer `event_date` (partition).
- Partager une table avec un column mask au niveau table : impossible ; ABAC seulement si le propriétaire du share est en `EXCEPT`.
- `GRANT MODIFY ON SHARE` : seul `SELECT` peut être accordé à un recipient.

## Questions flash
1. Quelle table système contient l'audit ?
<details><summary>Réponse</summary>

`system.access.audit`.
</details>

2. Rétention gratuite des tables d'audit et de lineage ?
<details><summary>Réponse</summary>

395 jours (réglable de 30 à 3 650 jours par un account admin, au-delà de 395 facturé).
</details>

3. Quelle action d'audit permet de savoir qui a interrogé quelle table ?
<details><summary>Réponse</summary>

`generateTemporaryTableCredential` (aussi `getTable`), service `unityCatalog`.
</details>

4. Les deux tables système de lineage ?
<details><summary>Réponse</summary>

`system.access.table_lineage` et `system.access.column_lineage`.
</details>

5. Dans `table_lineage`, que signifie une ligne avec `target_type` nul ?
<details><summary>Réponse</summary>

Un événement de lecture seule.
</details>

6. Quel privilège minimum pour voir le lineage dans Catalog Explorer ?
<details><summary>Réponse</summary>

`BROWSE` sur le catalog parent (et catalog accessible depuis le workspace).
</details>

7. Que voit un utilisateur dans `information_schema.tables` ?
<details><summary>Réponse</summary>

Seulement les objets sur lesquels il a déjà des droits.
</details>

8. Qui a accès aux tables système par défaut ?
<details><summary>Réponse</summary>

Les account admins. Les autres reçoivent `USE CATALOG`, `USE SCHEMA` et `SELECT`.
</details>

9. Format et particularité des logs d'audit livrés vers un stockage ?
<details><summary>Réponse</summary>

JSON ; les fichiers peuvent être écrasés (avec des lignes supplémentaires).
</details>

10. Quelle commande donne accès à un share à un recipient ?
<details><summary>Réponse</summary>

`GRANT SELECT ON SHARE <share> TO RECIPIENT <recipient>;`
</details>

## Sources
- https://docs.databricks.com/aws/en/admin/system-tables/
- https://docs.databricks.com/aws/en/admin/system-tables/audit-logs
- https://docs.databricks.com/aws/en/admin/account-settings/audit-logs
- https://docs.databricks.com/aws/en/admin/account-settings/audit-log-delivery
- https://docs.databricks.com/aws/en/admin/system-tables/lineage
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-lineage
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-information-schema
- https://docs.databricks.com/aws/en/delta-sharing/
- https://docs.databricks.com/aws/en/delta-sharing/create-share
- https://docs.databricks.com/aws/en/delta-sharing/grant-access
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-recipient
- https://www.databricks.com/blog/delta-sharing-opensharing-what-changed-whats-next
