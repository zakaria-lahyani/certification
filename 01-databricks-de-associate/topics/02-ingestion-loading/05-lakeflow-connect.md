# Lakeflow Connect — Databricks DE Associate
> Fiche détaillée du sujet « Lakeflow Connect » de la mind map de [02 — Ingestion](../02-ingestion-loading.md). Section(s) du guide officiel : **Section 2 — Data Ingestion and Loading (21 %)**, objectifs « connecteurs Lakeflow Connect standard et managés », « configurer Lakeflow Connect pour des sources d'entreprise » et « choisir entre Auto Loader, Lakeflow Connect, connecteurs partenaires… selon le volume, la fréquence, les types et la gouvernance ».

## L'essentiel en 5 lignes
- **Principe** : plus la couche est managée, moins tu maintiens. Commence par un connecteur managé, et descends aux API SQL/Spark seulement si besoin.
- **Standard** (examen) = *SQL and Spark APIs* (doc) : Auto Loader, `read_files`, `COPY INTO`, Kafka. Tu écris et maintiens le pipeline.
- **Managé** : SaaS, bases CDC, fichiers, message buses, query-based. Databricks gère auth, incrémental, retries et schéma, et écrit des streaming tables UC.
- Briques : connection UC puis pipeline serverless. Bases CDC : plus une gateway continue (compute classique) et un staging purgé à 30 jours.
- Historique : SCD type 1 par défaut, SCD type 2 en option. Partner Connect provisionne SQL warehouse, service principal et token (Premium, admin).

## Vocabulaire : standard, managé, partenaire, community, custom

| Terme de l'examen | Terme dans la doc actuelle | Contenu | Qui maintient |
|---|---|---|---|
| **Connecteurs standard** | *Ingest with SQL and Spark APIs* (Structured Streaming, Lakeflow pipelines, Databricks SQL) | Stockage objet (Auto Loader, `read_files`, `COPY INTO`), SFTP, Kafka, Kinesis, Pub/Sub, Pulsar, SQS, SharePoint (accès fichiers) | Toi |
| **Connecteurs managés** | *Managed connectors* | SaaS, bases CDC, fichiers d'entreprise, message buses, query-based | Databricks |
| Connecteurs partenaires | *Ingestion partners* (Fivetran…, certains via Partner Connect) | Outils tiers validés | Le partenaire |
| — | *Community connectors* | Open source, « *not backed by Databricks SLAs* » | La communauté |
| — | *Custom connectors* / DIY | Connecteur maison déployé dans ton workspace | Toi |
| — | *Direct write* (Zerobus Ingest API) | Écriture directe d'événements dans une table | — |

- Les 3 couches (plus personnalisable → plus automatisée) : **Structured Streaming → Lakeflow pipelines → managed connectors**. Règle : **commencer par la plus managée**.
- Un même produit peut exister sur deux couches : SharePoint a un connecteur managé (recommandé, gère aussi les **listes** SharePoint) et un accès standard (Auto Loader, `read_files`, `COPY INTO` avec `databricks.connection`, DBR 17.3 LTS+, pas de listes, pas de `cleanSource`).
- Pas de copie voulue → **Lakehouse Federation** ou Delta Sharing / OpenSharing : ce n'est pas de l'ingestion.

## Connecteurs managés : les types

| Type | Exemples (doc) | Mécanique |
|---|---|---|
| **SaaS** | Salesforce, Workday (Reports), ServiceNow, HubSpot, Jira, Google Analytics, Zendesk Support, Confluence, Meta Ads, Google Ads, TikTok Ads, Slack… | Appels d'API depuis le serverless ; incrémental via curseur (ex. Salesforce : colonne curseur choisie dans une liste fixe) |
| **Bases de données (CDC)** | MySQL, PostgreSQL, SQL Server, Oracle | Gateway + staging + pipeline ; SQL Server propose aussi l'*integrated CDC* ; Oracle (Beta) = integrated CDC via **LogMiner**, sans gateway séparée |
| **Query-based** | Oracle, Teradata, SQL Server, MySQL, MariaDB, PostgreSQL (foreign connection) ; toute source Lakehouse Federation (foreign catalog) | Requête planifiée sur une colonne curseur, pas de gateway |
| **Fichiers** | SharePoint, Google Drive | Non structuré : **une ligne par fichier** (`BINARYFILE` + métadonnées) |
| **Streaming** | Apache Kafka, RabbitMQ | Pipelines serverless ; la connection stocke endpoint et credentials |

- Connecteurs à **OAuth navigateur (U2M) uniquement** (Confluence, Google Ads, HubSpot, Meta Ads, Slack, Slack Audit Logs, TikTok Ads, Zendesk Support) : **pas de création programmatique**.
- Statuts variés (Beta, Public Preview, GA) selon le connecteur : la page de chaque connecteur donne le sien.

## Les briques

| Brique | Rôle | Compute | Détails |
|---|---|---|---|
| **Connection** (securable UC) | Stocke l'authentification (et l'endpoint) | — | `CREATE CONNECTION` exige le privilège **`CREATE CONNECTION` sur le metastore** ; réutiliser : **`USE CONNECTION`** (ou `ALL PRIVILEGES`) |
| **Ingestion gateway** | Extrait snapshots, journaux de changements et métadonnées | **Classique**, dans le VPC/VNet du workspace, **continu** (facturé même si le pipeline est idle) | Bases CDC « standard » uniquement ; tourne dans son **propre job** en tâche continue ; doit être bien dimensionnée (le snapshot initial peut échouer sinon) |
| **Staging storage** | Volume UC tampon entre gateway et pipeline | — | Créé automatiquement (catalog/schéma personnalisables), **purgé après 30 jours** ; découple le rythme de la gateway de celui du pipeline |
| **Ingestion pipeline** | Lit la source (ou le staging) et applique dans les tables | **Serverless** | Écrit des streaming tables ; event log dans un catalog/schéma choisi |
| **Destination tables** | Streaming tables UC | — | Delta + support incrémental |
| **Job** | Chaque planning ajouté crée un **job Lakeflow Jobs** avec le pipeline comme tâche | — | On peut y ajouter des tâches en aval |

### Unity Catalog connections
```sql
-- Exemple générique (les options dépendent du TYPE ; souvent créé dans l'UI pour l'OAuth)
CREATE CONNECTION sqlserver_erp TYPE sqlserver
OPTIONS (host 'erp.example.com', port '1433',
         user secret('erp', 'user'), password secret('erp', 'pwd'));

GRANT USE CONNECTION ON CONNECTION sqlserver_erp TO `data-engineers`;
```
- Une connection sert à Lakeflow Connect, à Lakehouse Federation (foreign catalog) et aux connexions JDBC UC (`TYPE JDBCENVIRONMENT`, voir [fiche 06](06-ingestion-notebook-jdbc-rest.md)).
- Les utilisateurs avec `USE CONNECTION` **ne voient jamais** les identifiants. Avec des **secrets UC**, il leur faut seulement `USE CONNECTION`, aucun privilège sur le secret.
- Création : UI (Catalog Explorer, page *Data Ingestion*), Connections API depuis un notebook, CLI `databricks connections create --json …`.
- Modèle de rôles typique (SQL Server) : un **admin** crée la connection ; des **non-admins** créent les paires gateway/pipeline qui l'utilisent.

## Configurer un connecteur managé (ex. Salesforce)
**Prérequis** : workspace **Unity Catalog**, **serverless activé**, `CREATE CONNECTION` sur le metastore (ou `USE CONNECTION` sur une connection existante), `USE CATALOG` sur le catalog cible, `USE SCHEMA` + `CREATE TABLE` sur un schéma existant (ou `CREATE SCHEMA` sur le catalog). Côté Salesforce : utilisateur dédié avec accès API.

**UI** (*Data Ingestion → Add data → Databricks connectors → Salesforce*) :
1. **Connection** : choisir ou créer.
2. **Ingestion setup** : nom du pipeline + catalog/schéma des **event logs** → *Create pipeline and continue*.
3. **Source** : objets à ingérer (tout sélectionner un schéma inclut les **tables futures**) ; option *History tracking* (SCD2).
4. **Destination** : catalog et schéma.
5. **Schedules and notifications** (optionnel) → *Save and run pipeline*.

**Declarative Automation Bundles** (ex-DABs) :
```yaml
resources:
  pipelines:
    pipeline_sfdc:
      name: salesforce_pipeline
      catalog: main                 # emplacement de l'event log
      schema: ingest_logs
      ingestion_definition:
        connection_name: sfdc_conn
        objects:
          - table:
              source_schema: objects
              source_table: Account
              destination_catalog: main
              destination_schema: bronze_sfdc
              table_configuration:
                scd_type: SCD_TYPE_2      # optionnel ; défaut SCD type 1
  jobs:
    sfdc_job:
      name: sfdc_daily
      trigger:
        periodic: { interval: 1, unit: DAYS }
      tasks:
        - task_key: refresh_pipeline
          pipeline_task:
            pipeline_id: ${resources.pipelines.pipeline_sfdc.id}
```
```bash
databricks bundle validate && databricks bundle deploy -t prod
```
- Ingérer deux fois le même objet exige des tables de destination distinctes (`destination_table`).

## Comportement à l'exécution
- **1er run** : charge tout ce qui est sélectionné ; runs suivants : **seulement les changements** quand la source le permet (SQL Server : change tracking ou CDC ; Salesforce : curseur). Certaines tables ne supportent pas l'incrémental.
- **Échecs** : retries automatiques avec **backoff exponentiel** ; pour un problème nécessitant une action (credentials expirés), reprise depuis la dernière position de curseur.
- **Réseau** : SaaS appelé depuis le serverless (ajouter les domaines d'API aux allow-lists si politique restrictive) ; bases cloud via Private Link ou VNet/VPC peering pour la gateway ; on-prem via Direct Connect / ExpressRoute / VPN.
- **Monitoring** : event logs, métriques de santé du pipeline, qualité ; pour les bases : event log de la gateway, fraîcheur CDC, statut snapshot/CDC. **Coût** : table système `system.billing.usage`.
- **Pas de logique de transformation** sur mesure dans un connecteur managé : transformer en aval (Lakeflow pipelines) ou descendre aux SQL/Spark APIs.

### Évolution du schéma, exemple SQL Server (approfondissement)

| Changement source | Supporté ? |
|---|---|
| Nouvelle colonne, colonne supprimée | Oui |
| Changement de type | Non |
| Renommage de colonne | Non → **full refresh** |
| Nouvelle table | Oui si tout le schéma est ingéré |

- Limite SQL Server et Oracle : **250 tables par pipeline**. Oracle : seulement les élargissements de type ; renommages non supportés.

## Bases CDC : gateway vs integrated CDC (approfondissement)

| Critère | Gateway (« standard CDC ») | Integrated CDC |
|---|---|---|
| Pipelines | 2 : gateway (continue) + ingestion pipeline (`ingestion_gateway_id`) | 1 : le pipeline embarque l'extraction à chaque update |
| Compute | Gateway sur compute classique, toujours allumée | Pas de gateway séparée : l'extraction se fait à chaque update du pipeline |
| Staging | Géré par la gateway | `data_staging_options` (créé auto si absent) — SQL Server |
| Connecteurs | MySQL, PostgreSQL, SQL Server | SQL Server (`connector_type: CDC`), **Oracle** (Beta, LogMiner) |
| Sélection de colonnes | Oui | Non (SQL Server) |

- Pourquoi une gateway continue ? Pour capter les changements « *before change logs can be truncated in the source* ».
- Oracle : prérequis archive log mode, supplemental logging, utilisateur de réplication ; Oracle 12c+, pas de RAC, auth user/password uniquement.
- **Free Edition** : pas de compute classique → pas de connecteur à gateway.

## Connecteurs query-based
- Requêtent directement la source **selon un planning** (jamais en continu) et récupèrent les lignes dont le **curseur** dépasse le **high-water mark** du run précédent (stocké après chaque run réussi).
- **Colonne curseur** : « *a monotonically increasing timestamp or integer column* », **une seule** (curseur composite → échec `INVALID_CURSOR_COLUMNS`) ; les lignes au curseur **NULL** ne sont **pas** ingérées.
- Fenêtre de relecture juste sous le high-water mark pour les retardataires (SCD1/SCD2 avec curseur timestamp ; pas en `APPEND_ONLY`).
- Deux approches : *foreign connection* (`connection_name`, `source_catalog`, `source_schema`, `source_table`, `cursor_column`) ou *foreign catalog* Lakehouse Federation (`ingest_from_uc_foreign_catalog: true`, `cursor_columns`, `primary_keys`).
- **Suppressions** : soft delete via `deletion_condition` (API uniquement) ; hard delete tracking en **Beta** (API).
- Compute : **serverless par défaut** (classique en Beta via API) ; réseau vers la source requis.
- Limites : ne capte que le **dernier état** (pas les états intermédiaires entre deux runs), charge les tables source (requêtes directes, pas de lecture du binlog).

## Historique (SCD)

| Mode | Effet | Disponibilité |
|---|---|---|
| **SCD type 1** (défaut, « *history tracking is off* ») | Écrase les lignes modifiées/supprimées | Tous |
| **SCD type 2** (`scd_type: SCD_TYPE_2`) | Garde l'ancienne version (inactive) + ajoute la nouvelle ; colonnes `__START_AT` / `__END_AT` (`__END_AT` NULL = version courante) | Pas tous les connecteurs (voir *Feature availability*) |
| `APPEND_ONLY` | Ajoute chaque ligne ingérée, sans merge | **Query-based uniquement** (curseur requis, pas de clé primaire) |

- `__START_AT` / `__END_AT` sont des **structs** (`__cdc_internal_value`, `__cdc_timestamp_value`, colonne `sequence_by` éventuelle, `__is_snapshot`). Au plus **un** `sequence_by` pour les connecteurs de bases.
- Supprimer une table ou une colonne à la source **ne supprime pas** les données de la destination, même en SCD1.
- Un **full refresh** remplace toute la table et **efface l'historique SCD2**.

## Partner Connect et connecteurs partenaires
- Crée depuis l'UI un **compte d'essai** chez un partenaire (ex. **Fivetran**) et **provisionne** côté Databricks un **SQL warehouse**, un **service principal** et un **personal access token** transmis au partenaire.
- Exige le plan **Premium** (ou supérieur) et un **workspace admin** pour créer la connexion. Pas disponible en AWS GovCloud.
- Les bases et tables créées par un partenaire d'ingestion **appartiennent à son service principal** ; par défaut seuls ce SP et les admins y accèdent → `GRANT`.
- Optimisé pour les **nouveaux** comptes partenaires ; compte existant → connexion manuelle selon le guide du partenaire.
- À choisir quand la source n'a **pas de connecteur managé** mais qu'un outil partenaire la couvre, ou que l'entreprise utilise déjà cet outil.

## Tableaux de comparaison / de décision
**Choisir la méthode d'ingestion**

| Besoin | Choix |
|---|---|
| Salesforce, Workday, ServiceNow… vers UC, peu de code, maintenance minimale | **Connecteur managé SaaS** |
| SQL Server / MySQL / PostgreSQL, **toutes** les modifications (y compris deletes), quasi temps réel | **Connecteur managé CDC** (gateway) |
| Base sans CDC activable, sync planifiée, dernier état suffit | **Query-based** (colonne curseur) |
| Fichiers S3/ADLS/GCS, **millions**, schéma évolutif | Auto Loader / streaming table + `STREAM read_files` |
| **Milliers** de fichiers, SQL, rechargement ciblé | `COPY INTO` |
| Kafka, Kinesis, transformations sur mesure | Structured Streaming / Lakeflow pipelines (standard), ou connecteur managé Kafka |
| PDF/DOCX dans SharePoint ou Google Drive (RAG) | Connecteur managé **fichiers** |
| Source sans connecteur, outil déjà en place | **Partner Connect** / partenaire ; sinon community, custom, ou notebook REST/JDBC + Lakeflow Jobs |
| Interroger sans copier | **Lakehouse Federation** (pas de l'ingestion) |

Critères de l'examen : **volume** (milliers / millions), **fréquence** (ponctuel, planifié, continu), **type de données** (structuré, JSON, binaire), **gouvernance UC** (tables UC, connection et external location = securables).

**CDC vs query-based**

| Critère | CDC (gateway) | Query-based |
|---|---|---|
| Lecture | Journal de transactions | Requête SQL sur la table |
| Deletes | Captés | Soft delete (`deletion_condition`), hard delete Beta |
| États intermédiaires | Tous | Dernier état seulement |
| Fréquence | Continue (gateway) + pipeline planifiable | Planifiée |
| Infra | Gateway classique + staging | Aucune (serverless) |
| Prérequis source | CDC / change tracking / binlog activés | Une colonne curseur monotone |

## Pièges d'examen
- Écrire un JDBC maison pour Salesforce alors qu'un **connecteur managé** existe.
- Croire qu'un connecteur managé accepte une logique de transformation à l'ingestion.
- Oublier la **gateway** des bases CDC (compute classique, continue, facturée) ; croire que les query-based en ont une.
- Croire que la gateway tourne en serverless.
- Attendre de l'historique par défaut : défaut **SCD type 1**.
- Choisir `APPEND_ONLY` pour un connecteur SaaS ou CDC : réservé aux query-based.
- Croire qu'un query-based capte toutes les modifications intermédiaires ou les hard deletes nativement.
- Mettre un curseur composite ou une colonne avec des NULL.
- Croire qu'un full refresh conserve l'historique SCD2.
- Confondre `CREATE CONNECTION` (sur le **metastore**) et `USE CONNECTION` (sur la connection).
- Proposer Partner Connect sur un plan Standard ou sans admin.
- Croire que les tables créées par Fivetran via Partner Connect sont visibles de tous : elles appartiennent au service principal.
- Confondre Lakehouse Federation (lecture sur place) et ingestion.

## Questions flash
1. Quelles briques pour un connecteur SQL Server en CDC « standard » ?
<details><summary>Réponse</summary>

Connection UC, ingestion gateway (compute classique, continue) + staging (volume), ingestion pipeline serverless vers des streaming tables, et un job par planning.
</details>

2. Quel privilège pour créer une connection, et où ?
<details><summary>Réponse</summary>

`CREATE CONNECTION` sur le metastore. Les utilisateurs ont ensuite besoin de `USE CONNECTION`.
</details>

3. Combien de temps les données restent-elles dans le staging ?
<details><summary>Réponse</summary>

30 jours, puis purge automatique.
</details>

4. Qu'est-ce qu'une colonne curseur, et quelles contraintes ?
<details><summary>Réponse</summary>

Une colonne timestamp ou entière monotone croissante, unique ; les lignes à curseur NULL ne sont pas ingérées.
</details>

5. Mode d'historique par défaut ?
<details><summary>Réponse</summary>

SCD type 1 (history tracking off).
</details>

6. Quelles colonnes ajoute le SCD type 2 ?
<details><summary>Réponse</summary>

`__START_AT` et `__END_AT` (structs) ; `__END_AT` NULL = version courante.
</details>

7. Que provisionne Partner Connect ?
<details><summary>Réponse</summary>

Un compte d'essai partenaire et, côté Databricks, un SQL warehouse, un service principal et un personal access token. Premium + workspace admin.
</details>

8. Oracle en managé : gateway ou non ?
<details><summary>Réponse</summary>

Non : integrated CDC (Beta) via LogMiner, un seul pipeline sans gateway séparée.
</details>

9. Un planning ajouté à un pipeline d'ingestion crée quoi ?
<details><summary>Réponse</summary>

Un job Lakeflow Jobs dont le pipeline est une tâche.
</details>

10. Pourquoi « standard » ne se trouve plus tel quel dans la doc ?
<details><summary>Réponse</summary>

La page a été renommée « Ingest with SQL and Spark APIs » : ce sont les API Auto Loader, `read_files`, `COPY INTO`, Kafka, etc.
</details>

## Points non confirmés
- Type de compute de l'*integrated CDC* (serverless ou classique) : les pages SQL Server et Oracle ne le précisent pas. Règle ferme : pas de gateway séparée, extraction intégrée à chaque update du pipeline.

## Sources
- https://docs.databricks.com/aws/en/ingestion/ — SQL and Spark APIs, 3 couches, règle de la couche la plus managée
- https://docs.databricks.com/aws/en/ingestion/overview — catégories (managed, community, custom, partners, Zerobus)
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/ — briques, types, interfaces, incrémental, retries, réseau, monitoring, limites
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/cdc-overview — connecteurs de bases, gateway classique continue, staging 30 jours
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/sql-server-overview — gateway vs integrated CDC, 250 tables, évolution du schéma
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/oracle-integrated-overview — Oracle integrated CDC (Beta), LogMiner, limites
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/query-based-overview — query-based, curseur, high-water mark, deletes
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/query-based-reference — `cursor_column` unique, NULL non ingérés, serverless par défaut
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/scd — SCD1 défaut, SCD2, `APPEND_ONLY`, full refresh
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/salesforce-pipeline — prérequis, étapes UI, YAML bundle
- https://docs.databricks.com/aws/en/ingestion/sharepoint — SharePoint en API standard vs connecteur managé
- https://docs.databricks.com/aws/en/partner-connect/ — Partner Connect : Premium, admin, ressources provisionnées, propriété des tables
- https://docs.databricks.com/aws/en/security/secrets/ — secrets UC dans les connections (`USE CONNECTION` suffit)
