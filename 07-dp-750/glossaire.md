# Glossaire — DP-750 Azure Databricks Data Engineer Associate

Ce glossaire complète ceux du [DE Associate](../01-databricks-de-associate/glossaire.md) et du [DE Pro](../02-databricks-de-professional/glossaire.md), où sont définis Delta, Unity Catalog, Auto Loader, les streaming tables et les bundles. Ici, seulement les termes propres au DP-750 : intégration Azure, vocabulaire Microsoft du programme, et les notions que l'examen reformule. La colonne « Microsoft ↔ Databricks » donne l'équivalent quand il existe. Le numéro renvoie à la fiche topic. Les anciens noms sont dans [Retraits et renommages](fiche-synthese.md#retraits-et-renommages).

| Terme | Définition courte | Microsoft ↔ Databricks | Topic |
|---|---|---|---|
| **ABAC (policy UC)** | `CREATE POLICY` sur un catalog, un schema ou une table : row filter ou column mask appliqué selon des governed tags, objets futurs compris. Lecture en serverless ou DBR 16.4+ | ≠ ABAC d'Azure RBAC (conditions sur les attributs de blob) | 02 |
| **Access Connector for Azure Databricks** | Ressource Azure qui porte une managed identity (system- ou user-assigned) utilisée par UC pour le stockage et les services Azure | *Managed identity* ↔ storage credential ou service credential | 02 |
| **Action group** | Destinataires et actions (email, ITSM, runbook, Logic App) déclenchés par une alerte Azure Monitor | — | 06 |
| **Activity log alert** | Alerte Azure Monitor sur une opération ARM (suppression ou modification du workspace) ; ne voit pas les runs | — | 06 |
| **Activité Job (ADF)** | Activité `DatabricksJob` : lance un job Lakeflow existant (`jobId`, `jobParameters`), en serverless | — | 03, 05 |
| **Activité Notebook (ADF)** | Activité `DatabricksNotebook` : `notebookPath` absolu, `baseParameters` ; retour lu par `@activity('X').output.runOutput` (2 Mo max) | Widgets ↔ `baseParameters` ; `dbutils.notebook.exit()` ↔ `runOutput` | 03 |
| **Allowlist (metastore)** | Liste des JAR, coordonnées Maven et init scripts autorisés sur un compute Standard ; privilège `MANAGE ALLOWLIST` | — | 01 |
| **Auto termination** | Arrêt d'un compute après inactivité, 10 à 43 200 min ; `0` le désactive | ≠ auto stop (warehouse) ≠ timeout (tâche) | 01, 06 |
| **Azure Data Factory (ADF)** | Service Azure d'orchestration et de copie. Il dépose et orchestre, Databricks transforme | — | 03, 05 |
| **Binding (workspace-catalog)** | Lien qui limite l'accès à un catalogue aux workspaces choisis (`ISOLATED`, lecture-écriture ou lecture seule) | — | 01 |
| **BROWSE** | Privilège UC qui permet de voir les métadonnées et le lineage d'un catalogue sans lire les données | — | 02 |
| **CAN ATTACH TO / CAN RESTART / CAN MANAGE** | ACL d'un compute : exécuter du code / démarrer et arrêter / éditer, installer une bibliothèque, gérer les droits | — | 01 |
| **Capture (Event Hubs)** | Écriture automatique des événements en fichiers **Avro** dans ADLS, puis Auto Loader ; rejouable au-delà de la rétention | — | 03 |
| **Catalog Explorer** | UI d'UC : onglets Columns, Sample Data, Details, Permissions, History, Lineage, Insights | — | 02 |
| **Catalog federation (OneLake)** | Lecture d'un Lakehouse ou Warehouse Fabric par un foreign catalog `onelake`, via Access Connector ou SP ; DBR 18.0+, mode Standard | Fabric OneLake ↔ foreign catalog | 01 |
| **CDC (change data capture)** | Extraction des inserts, updates **et deletes**, ordonnés par une colonne de séquence | — | 03 |
| **CDF (Change Data Feed)** | Journal des changements d'une table Delta (`delta.enableChangeDataFeed`), lu par `table_changes()` ou `readChangeFeed` | Brique de la *temporal (history) table* | 03 |
| **CHECK / NOT NULL** | Contraintes Delta appliquées : une ligne fautive fait échouer toute la transaction | ≈ Assert *Expect true* d'ADF | 04 |
| **Classic compute** | All-purpose ou job compute dont les VM tournent dans l'abonnement Azure ; le job compute, créé pour un run puis arrêté, est le moins cher en production | Terme du programme ↔ compute non serverless | 01 |
| **Column mask** | UDF posée par `ALTER COLUMN ... SET MASK` qui remplace la valeur selon l'utilisateur | — | 02 |
| **Compute log delivery** | Livraison des logs Spark (driver, workers, événements) vers un volume UC toutes les 5 min | ≠ diagnostic setting (audit) | 06 |
| **Compute policy** | Règles imposées à la création d'un compute : `dbus_per_hour`, `autotermination_minutes`, `azure_attributes`, tags obligatoires | Shared Compute, Personal Compute… = policies par défaut | 01, 06 |
| **Connection (UC)** | Objet UC qui porte l'adresse et les identifiants d'une source externe (`TYPE sqlserver`, `sqldw`…) | — | 01 |
| **Cost analysis** | Vue de la facture Azure (DBU, VM, disques) ventilée par tags | ≠ `system.billing.usage` (DBU seulement) | 06 |
| **CURRENT_RECIPIENT()** | Fonction d'une vue dynamique partagée qui filtre selon le destinataire Delta Sharing | — | 02 |
| **D2D / D2O** | Delta Sharing vers une organisation Databricks (sans secret) / vers un outil hors Databricks (OIDC federation ou bearer token d'1 an max) | — | 02 |
| **Data Profile** | Profil d'un DataFrame dans un notebook (`display` → + Data Profile, ou `dbutils.data.summarize`) ; `precise=True` pour les distincts exacts | — | 04 |
| **DBU / DBCU** | Unité de facturation Databricks / préachat de DBU sur 1 ou 3 ans, sans les VM | — | 06 |
| **Declarative Automation Bundles** | Projet `databricks.yml` (resources, variables, targets) déployé par `databricks bundle deploy` | Ex-Databricks Asset Bundles (DABs) | 05 |
| **Dedicated (mode d'accès)** | Compute réservé à un utilisateur ou un groupe ; seul mode qui accepte GPU, runtime ML, R et RDD | — | 01 |
| **Delta Sharing** | Partage de tables, vues et volumes avec un destinataire externe (share, recipient) | Nom du programme ↔ **OpenSharing** dans la doc | 02 |
| **Diagnostic setting** | Réglage Azure Monitor du workspace (plan Premium) qui envoie l'audit vers Log Analytics, Storage ou Event Hubs ; latence ~15 min | ≈ `system.access.audit` (recommandée par Databricks) | 02, 06 |
| **Entitlement** | Droit d'un utilisateur dans le workspace : *Unrestricted cluster creation*, Databricks SQL access, Consumer access | — | 01 |
| **Event Hubs** | Bus d'événements Azure, lu par l'endpoint Kafka `<ns>.servicebus.windows.net:9093` (Standard, Premium, Dedicated) | Namespace = cluster Kafka ; event hub = topic | 03 |
| **Expectation** | Règle de qualité d'un pipeline : warn (défaut), `DROP ROW`, `FAIL UPDATE` (sans métriques) | ≈ Assert d'ADF | 04 |
| **External location** | Chemin `abfss://` + storage credential, base des tables et volumes externes | — | 02 |
| **Foreign catalog** | Catalogue UC qui reflète une base externe, en lecture seule (DBR 13.3 LTS+ ou warehouse pro/serverless) | — | 01 |
| **Genie Agents** | Espaces Genie configurés par les data teams : tables, exemples SQL, 100 instructions, 200 snippets | Ex-Genie Spaces | 01 |
| **Genie One** | Interface métier en langage naturel ; consignes dans `/Workspace/.genie_workspace_instructions.md` (chat seulement) | Ex-Databricks One ; Genie Code = assistant des développeurs | 01 |
| **Git folder** | Dossier du workspace relié à un dépôt Git ; un par développeur, PR chez le provider | — | 05 |
| **Governed tag** | Tag de niveau compte avec valeurs autorisées et permission `ASSIGN`, utilisé par les policies ABAC | ≠ tag de ressource Azure | 02 |
| **Integration runtime (ADF)** | Moteur d'exécution d'ADF : Azure IR (dispatch des activités Databricks), self-hosted IR (copie depuis un réseau privé), Azure-SSIS IR | — | 03 |
| **is_account_group_member()** | Test d'appartenance à un groupe de compte dans un filtre, un masque ou une vue dynamique | — | 02 |
| **Key Vault-backed secret scope** | Secret scope en lecture seule adossé à un Azure Key Vault en *Vault access policy* ; un lecteur lit tout le coffre | Azure Key Vault ↔ secret scope | 02 |
| **Lakeflow Connect** | Connecteurs managés (SaaS, bases) vers des streaming tables UC ; query-based ou CDC | — | 03 |
| **Lakeflow Jobs** | Orchestrateur Databricks : tâches, dépendances, triggers, retries, notifications | — | 05 |
| **Lakeflow Spark Declarative Pipelines** | Pipelines déclaratifs (streaming tables, MV, flows, expectations) | Ex-DLT | 03, 05 |
| **Liquid clustering** | Layout recommandé (`CLUSTER BY`, 4 clés max), clés modifiables sans réécriture ; remplace Z-order et partitions | — | 03 |
| **Log Analytics** | Workspace Azure Monitor qui stocke les logs ; les diagnostic settings y créent les tables `Databricks*`, interrogées en **KQL** (`RequestParams` à lire par `parse_json`) | — | 06 |
| **Log search alert** | Alerte Azure Monitor sur une requête KQL (fréquence 1 min à 24 h, 6 dimensions, 2 jours lus) | Alternative native : alerte SQL Databricks (condition sur des données) | 06 |
| **Managed identity** | Identité Entra sans secret gérée par Azure ; passe le pare-feu du stockage | Côté Databricks : Access Connector | 02 |
| **Managed location** | Emplacement ADLS d'un catalogue ou schéma où UC range ses tables managées ; exige `CREATE MANAGED STORAGE` | — | 01 |
| **OAuth M2M** | Authentification d'un service principal par client ID et secret OAuth ; recommandée pour la CI | — | 02, 05 |
| **OPTIMIZE** | Compaction d'une table Delta vers ~1 Go par fichier ; `FULL` reclusterise tout | — | 06 |
| **PIVOT / UNPIVOT** | Lignes → colonnes (groupement implicite, valeurs littérales) / colonnes → lignes (`EXCLUDE NULLS` par défaut) | — | 04 |
| **Pool** | VM idle préchauffées : pas de DBU, mais VM facturées par Azure ; les tags du pool vont sur les VM | — | 01, 06 |
| **Precedence constraints** | Dépendances entre tâches et leurs conditions d'exécution | Mot SSIS / ADF ↔ `depends_on` + Run if | 05 |
| **Predictive Optimization** | `OPTIMIZE`, `VACUUM`, `ANALYZE` automatiques, tables managées UC seulement, jamais de `ZORDER` | — | 03, 06 |
| **PRIMARY KEY / FOREIGN KEY** | Contraintes informatives (rien n'est bloqué) ; `RELY` active des optimisations | — | 04 |
| **Query profile** | Plan et métriques d'une requête ; seul outil sur serverless et SQL warehouses (pas de Spark UI) | — | 06 |
| **Repair run** | Relance des tâches non réussies et de leurs dépendantes (2 tâches min., chaque tâche repart du début) | ≠ *Rerun from failed activity* d'ADF (relance tout le job) | 06 |
| **Row filter** | UDF booléenne posée par `SET ROW FILTER` ; une par table, table non partageable | — | 02 |
| **Run if** | Condition d'une tâche selon le statut des amonts (6 valeurs, `ALL_SUCCESS` par défaut) | Upon Success / Failure / Completion d'ADF | 05 |
| **SCD (slowly changing dimension)** | 0 garde, 1 écrase, 2 ajoute une version (clé de substitution), 3 garde la valeur précédente | — | 03 |
| **Schema drift** | Changement de forme de la source, subi ; à distinguer de l'évolution de schéma, voulue côté cible | *Allow schema drift* (ADF) ↔ Auto Loader, `mergeSchema` | 04 |
| **SecureConnect** | Accès d'un destinataire Delta Sharing à un stockage derrière pare-feu (NSP ou NCC) | — | 02 |
| **Service credential** | Objet UC qui donne accès à un service Azure (Event Hubs, Key Vault…) par l'Access Connector, sans secret | — | 02, 03 |
| **Service principal** | Identité applicative (Databricks-managed ou Entra ID-managed) pour jobs et CI ; désignée par son application ID | Entra ID SP ↔ principal UC | 02 |
| **Shared compute** | Compute partagé par plusieurs utilisateurs | Terme du programme ↔ mode d'accès **Standard** (ex-Shared) | 01 |
| **Soft delete (ADLS)** | Rétention des blobs supprimés par le compte de stockage : la capacité ne baisse qu'après | — | 06 |
| **Spot (Azure)** | VM à prix réduit, évinçables ; `SPOT_WITH_FALLBACK_AZURE`, driver on-demand (`first_on_demand = 1`) | — | 01, 06 |
| **Stateful / stateless (alerte)** | Une notification jusqu'à la résolution / une notification à chaque évaluation vraie | — | 06 |
| **Storage credential** | Objet UC qui encapsule l'identité d'accès au stockage (managed identity de l'Access Connector) | — | 02 |
| **system.access.audit** | Table système d'audit de tous les workspaces de la région, seule source des événements Delta Sharing et de compte | ≈ tables `Databricks*` de Log Analytics | 02, 06 |
| **Type widening** | Élargissement d'un type sans réécriture (`INT` → `BIGINT`…), DBR 15.4 LTS+ ; jamais `STRING` → `INT` | — | 04 |
| **UAT (user acceptance testing)** | Validation par les métiers, en staging, sur des critères définis avant le développement | — | 05 |
| **VACUUM** | Supprime les fichiers non référencés après 7 jours (`DRY RUN`, `LITE`) ; seul moyen de réduire la capacité ADLS | — | 02, 06 |
| **Verbose audit logs** | Option admin du workspace qui ajoute le texte des commandes et requêtes à l'audit | — | 02, 06 |
| **Workload identity federation** | Authentification sans secret d'une service connection Azure DevOps (ARM) vers Azure | — | 05 |
