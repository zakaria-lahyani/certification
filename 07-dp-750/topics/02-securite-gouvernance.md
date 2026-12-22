# 2. Sécurité et gouvernance Unity Catalog — 15–20 %
> DP-750 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-02)

Environ 8 à 10 questions. Réflexe : **Unity Catalog décide qui voit quoi, Azure décide qui s'authentifie et avec quelle identité**. Une réponse qui contourne UC (clé de stockage, mount, secret en clair, workspace ACL pour des données) est fausse.

## Le principe
- **En une phrase :** on sécurise les objets UC par des privilèges accordés à des groupes, on affine ligne par ligne et colonne par colonne (filtres, masques, ABAC), on branche Azure par des identités sans secret (managed identity, Key Vault), on documente et on trace (commentaires, lineage, audit), et on ne partage vers l'extérieur que le strict nécessaire (Delta Sharing).
- **L'image à retenir :** un **immeuble de bureaux**. Les **badges** sont les privilèges UC (`USE CATALOG` ouvre le hall, `USE SCHEMA` l'étage, `SELECT` le bureau). Les **stores** sont les row filters et column masks : on entre dans la pièce mais on ne voit pas tous les dossiers. Les **étiquettes de couleur** sur les dossiers sont les governed tags, et l'**ABAC** est le règlement « tout dossier rouge est masqué aux visiteurs ». La **clé du local technique** (stockage ADLS) n'est confiée qu'au gardien, l'**Access Connector**. Le **coffre** est Key Vault. Le **registre d'accueil** est l'audit. Le **guichet de remise de colis** est Delta Sharing : on ne donne qu'une copie de ce qui est demandé.
- **La question à se poser à l'examen :** « Est-ce une question d'**autorisation** (UC : grant, filtre, masque, ABAC), d'**authentification** (Entra ID : service principal, managed identity, Key Vault) ou de **traçabilité** (commentaires, lineage, audit) ? » Puis : la réponse est-elle **centralisée et sans secret** ? Si elle copie une clé, monte un stockage ou duplique une table par population, elle est fausse.

### Arbre de décision

| L'énoncé dit… | Réponse (pourquoi) |
|---|---|
| Un groupe d'analystes doit lire une table | `USE CATALOG` + `USE SCHEMA` + `SELECT`, accordés à un **groupe de compte** (les droits UC sont additifs et hérités vers le bas) |
| Un job doit écrire sans dépendre d'une personne | Accorder les privilèges au **service principal** (par son application ID), job en *run as* SP |
| Une même table, chaque région ne voit que ses lignes | **Row filter** (UDF booléenne + `SET ROW FILTER`), pas une table par région |
| Masquer l'e-mail sauf pour le groupe RH | **Column mask** (UDF + `ALTER COLUMN ... SET MASK`) |
| Masquer toutes les colonnes PII de tout un catalogue, y compris les futures | **ABAC** : governed tag `pii` + `CREATE POLICY ... COLUMN MASK ... MATCH COLUMNS has_tag_value(...)` sur le catalogue |
| Lire un mot de passe stocké dans Azure Key Vault depuis un notebook | **Secret scope Azure Key Vault-backed** + `dbutils.secrets.get` (Key Vault en *Vault access policy*) |
| Pipeline CI/CD (Azure DevOps, GitHub) qui déploie sur Databricks | **Service principal** + **OAuth M2M** (ou workload identity federation), pas de PAT d'utilisateur |
| Unity Catalog doit lire et écrire ADLS Gen2 sans secret | **Access Connector** (managed identity) + **Storage Blob Data Contributor** + **storage credential** + **external location** |
| Appeler un service Azure (autre que le stockage) depuis du code Python | **Service credential** UC sur un Access Connector |
| Rendre les tables trouvables par la recherche et Genie | **`COMMENT ON TABLE` / `COMMENT ON COLUMN`** + tags ; descriptions générées par IA à relire |
| Effacer définitivement des lignes (RGPD) | `DELETE` (+ `REORG ... APPLY (PURGE)` si deletion vectors) puis **`VACUUM`** après la rétention de 7 jours |
| Savoir quelles tables et quels jobs dépendent d'une table avant de la modifier | **Catalog Explorer → onglet Lineage** (ou `system.access.table_lineage`) |
| Envoyer les logs d'audit Databricks dans Microsoft Sentinel / Log Analytics | **Diagnostic settings** du workspace (Premium), catégorie `unityCatalog`, destination Log Analytics |
| Prouver qui a lu une table partagée en Delta Sharing | **`system.access.audit`** (les événements de partage ne passent pas par les diagnostic settings) |
| Partenaire Power BI hors Databricks, pas de secret longue durée | Delta Sharing **D2O avec OIDC federation** (Entra ID) |
| Partager une table qui porte un row filter | Impossible : partager une **vue dynamique** avec `CURRENT_RECIPIENT()` |

## Fiches détaillées par sujet
- [Secrets et Azure Key Vault](02-securite-gouvernance/01-secrets-key-vault.md) — trois options de stockage, scope Key Vault-backed (access policy, Get/List, firewall), ACL de scope, `dbutils.secrets`, références `{{secrets/...}}`, rédaction, secrets UC et schéma adossé à Key Vault
- [Service principals](02-securite-gouvernance/02-service-principals.md) — Databricks-managed ou Entra ID-managed, rôles Manager et User, OAuth M2M, jeton Entra, piège Contributor → admin, grants UC par application ID, ancienne config OAuth ADLS
- [Managed identities et Access Connector](02-securite-gouvernance/03-managed-identities-access-connector.md) — system-assigned ou user-assigned, rôles RBAC sur ADLS, storage credential, external location, firewall du stockage, service credentials, ADF en MSI
- [Journalisation d'audit sur Azure](02-securite-gouvernance/04-audit-logging-azure.md) — table système ou diagnostic settings, catégories et tables `Databricks*`, KQL, latence, verbose audit logs, Activity log
- [Stratégie Delta Sharing sécurisée](02-securite-gouvernance/05-strategie-delta-sharing.md) — choix D2D/D2O/Clean Rooms, privilèges délégués, minimisation par `CURRENT_RECIPIENT`, historique et cloud tokens, OIDC, IP access lists, SecureConnect, audit et révocation

## Déjà vu dans DE Associate, DE Pro ou AZ-104

| Objectif du programme | Où réviser | Ce qui change pour la DP-750 |
|---|---|---|
| Grant privileges to a principal (user, service principal, or group) for securable objects in Unity Catalog | [DE Assoc — Privilèges](../../01-databricks-de-associate/topics/07-governance-security/03-privileges.md), [DE Assoc — Hiérarchie UC](../../01-databricks-de-associate/topics/07-governance-security/01-hierarchie-uc.md), [DE Pro — Moindre privilège](../../02-databricks-de-professional/topics/06-security-compliance/01-moindre-privilege-uc.md) | Le principal peut être un **SP** (désigné par son application ID) ; les groupes viennent d'**Entra ID** (synchronisés au niveau du compte) ; privilèges `INSERT`/`UPDATE`/`DELETE` fins en Beta |
| Implement table- and column-level access control and row-level security | [DE Assoc — Masques et filtres](../../01-databricks-de-associate/topics/07-governance-security/04-masques-et-filtres.md), [DE Pro — Anonymisation](../../02-databricks-de-professional/topics/06-security-compliance/04-anonymisation.md) | Même syntaxe ; l'examen Microsoft mélange vues dynamiques, filtres et grants de colonnes dans les distracteurs |
| Configure row filters and column masks | [DE Assoc — Masques et filtres](../../01-databricks-de-associate/topics/07-governance-security/04-masques-et-filtres.md), [DE Pro — Pipeline PII](../../02-databricks-de-professional/topics/06-security-compliance/05-pipeline-pii.md) | Rien de spécifique Azure ; attention au partage (tables filtrées non partageables) |
| Configure attribute-based access control (ABAC) by using tags and policies | [DE Assoc — ABAC](../../01-databricks-de-associate/topics/07-governance-security/05-abac.md), [DE Pro — ABAC](../../02-databricks-de-professional/topics/06-security-compliance/03-abac.md), [DE Pro — Governed tags](../../02-databricks-de-professional/topics/07-governance/03-governed-tags.md) | Ne pas confondre avec l'ABAC **Azure RBAC** (conditions sur les attributs de blob) : ici ce sont les **policies UC** |
| Create, implement, and preserve table and column definitions and descriptions for data discovery | [DE Pro — Commentaires](../../02-databricks-de-professional/topics/07-governance/01-commentaires.md), [DE Pro — Tags](../../02-databricks-de-professional/topics/07-governance/02-tags.md), [DE Pro — Découverte](../../02-databricks-de-professional/topics/07-governance/04-decouverte.md) | Le verbe **preserve** : `CREATE OR REPLACE TABLE` plutôt que `DROP` + `CREATE` pour garder historique, grants, filtres et masques |
| Apply data retention policies | [DE Pro — Purge RGPD](../../02-databricks-de-professional/topics/06-security-compliance/06-purge-rgpd.md), [DE Assoc — Managée vs externe](../../01-databricks-de-associate/topics/07-governance-security/02-managee-vs-externe.md) | S'ajoutent la rétention **Log Analytics** et le **lifecycle management** du stockage Azure ([AZ-104 — Accès au stockage](../../04-az-104/topics/02-stockage/01-acces.md)) |
| Set up and manage data lineage tracking by using Catalog Explorer, including owner, history, dependencies, and lineage | [DE Assoc — Audit et lineage](../../01-databricks-de-associate/topics/07-governance-security/06-audit-et-lineage.md), [DE Pro — Propriété](../../02-databricks-de-professional/topics/07-governance/06-propriete.md), [DE Pro — Héritage](../../02-databricks-de-professional/topics/07-governance/05-heritage.md) | L'examen cite **Catalog Explorer** : connaître les onglets (Details, Permissions, History, Lineage, Insights) |
| Configure audit logging | [DE Pro — Tables système](../../02-databricks-de-professional/topics/04-monitoring-alerting/01-tables-systeme.md), [AZ-104 — Azure Monitor](../../04-az-104/topics/05-monitoring-sauvegarde/01-azure-monitor.md), [AZ-104 — Alertes](../../04-az-104/topics/05-monitoring-sauvegarde/02-alertes.md) | Nouveau : **diagnostic settings** du workspace, tables `Databricks*` ; détaillé dans la fiche 04 |
| Design and implement a secure strategy for Delta Sharing | [DE Pro — OpenSharing](../../02-databricks-de-professional/topics/02-ingestion-acquisition/05-opensharing.md) | Angle **stratégie** : minimisation, OIDC Entra, IP access lists, SecureConnect ; détaillé dans la fiche 05 |
| Authenticate data access by using service principals / Authenticate resource access by using managed identities | [AZ-104 — Entra ID](../../04-az-104/topics/01-identites-gouvernance/01-entra-id.md), [AZ-104 — Azure RBAC](../../04-az-104/topics/01-identites-gouvernance/02-azure-rbac.md), [DE Assoc — Sécurité CI](../../01-databricks-de-associate/topics/05-cicd/06-securite-ci.md), [DE Pro — ACL workspace](../../02-databricks-de-professional/topics/06-security-compliance/02-acl-workspace.md) | Le côté Databricks (Access Connector, storage credential, rôles SP) est détaillé dans les fiches 02 et 03 |
| Gouvernance Azure autour du workspace | [AZ-104 — Gouvernance](../../04-az-104/topics/01-identites-gouvernance/03-gouvernance.md) | Tags de ressources Azure ≠ tags UC ; Azure Policy ne gouverne pas les objets UC |

## Ce qu'il faut maîtriser

### 1. Accorder des privilèges dans Unity Catalog
- Modèle : **securable** (metastore → catalog → schema → table, vue, volume, fonction, modèle) + **principal** (utilisateur, **service principal**, **groupe**) + **privilège**.
- Lire une table = `USE CATALOG` sur le catalog + `USE SCHEMA` sur le schema + `SELECT` sur la table (ou plus haut, par héritage).
- Les privilèges accordés sur un catalog ou un schema **héritent** vers les objets présents et futurs. On accorde donc au **niveau le plus haut pertinent** et à des **groupes**.
- Principals :
  - utilisateur : son e-mail (`` `alice@contoso.com` ``) ;
  - service principal : son **application ID** (`` `7f3c...` ``), pas son nom affiché ;
  - groupe : un **groupe de compte** (synchronisé d'Entra ID). Les groupes locaux au workspace ne servent pas dans UC.
- `MANAGE` gère droits, propriété et suppression sans lire les données ; **`ALL PRIVILEGES` n'inclut ni `MANAGE`, ni `READ METADATA`, ni `EXTERNAL USE SCHEMA`, ni `EXTERNAL USE LOCATION`**.
- `BROWSE` sur un catalog : découvrir les objets et demander l'accès sans lire les données (recommandé pour `account users`).
- Privilèges fins `INSERT`, `UPDATE`, `DELETE` : en **Beta** (à vérifier) ; `MODIFY` reste la référence à l'examen.

```sql
GRANT USE CATALOG ON CATALOG sales TO `grp-analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA sales.gold TO `grp-analysts`;
GRANT MODIFY ON TABLE sales.silver.orders TO `7f3c2b1e-0000-0000-0000-000000000000`;  -- SP par application ID
SHOW GRANTS ON SCHEMA sales.gold;
```

### 2. Contrôle d'accès table, colonne et ligne
- **Table** : `SELECT` / `MODIFY` sur la table.
- **Colonne** : pas de `GRANT SELECT (col)` dans UC ; on passe par un **column mask**, une **vue** qui ne projette que certaines colonnes, ou une policy ABAC.
- **Ligne** : **row filter** (UDF booléenne) ou **vue dynamique** (`WHERE is_account_group_member(...)`).
- Vue dynamique : l'utilisateur n'a besoin que de `SELECT` sur la **vue**, pas sur la table sous-jacente.
- Test d'appartenance : **`is_account_group_member('grp')`** (groupes de compte).

### 3. Row filters et column masks
- Row filter = UDF `RETURNS BOOLEAN`, posée par `ALTER TABLE t SET ROW FILTER f ON (col)` ; **un seul** row filter par table.
- Column mask = UDF dont le retour est castable vers le type de la colonne, posée par `ALTER TABLE t ALTER COLUMN c SET MASK f`.
- Limites : pas sur une **vue**, pas de time travel, pas de clone, **pas de partage Delta Sharing** d'une table qui en porte.

```sql
CREATE FUNCTION sec.fn_region(region STRING) RETURNS BOOLEAN
  RETURN is_account_group_member('grp-admins') OR region = 'EU';
ALTER TABLE sales.silver.orders SET ROW FILTER sec.fn_region ON (region);

CREATE FUNCTION sec.fn_mask_email(email STRING) RETURNS STRING
  RETURN CASE WHEN is_account_group_member('grp-hr') THEN email ELSE '***' END;
ALTER TABLE sales.silver.customers ALTER COLUMN email SET MASK sec.fn_mask_email;
```

### 4. ABAC : tags et policies
- **Governed tags** : tags de niveau compte avec valeurs autorisées et permission `ASSIGN`.
- **Policies** (`CREATE POLICY`) posées sur un catalog, un schema ou une table : `ROW FILTER` ou `COLUMN MASK`, `TO` / `EXCEPT` des principals, `MATCH COLUMNS has_tag_value('pii','email')`.
- Une policy couvre les objets **futurs** dès qu'ils portent le tag : c'est la réponse « à l'échelle ».
- Créer : `MANAGE` sur l'objet + `EXECUTE` sur l'UDF. Lire une table protégée : **serverless** ou **DBR 16.4+** ; un runtime plus ancien ne lit pas la table.
- Statut : policies row filter / column mask et governed tags **GA** ; policies au niveau metastore en Beta.

### 5. Azure Key Vault depuis Azure Databricks
- **Secret scope Azure Key Vault-backed** : lecture seule ; Key Vault obligatoirement en **Vault access policy** (un vault neuf est en Azure RBAC par défaut).
- Création par l'URL `https://<workspace>#secrets/createScope` (DNS name + Resource ID) ; Databricks donne **Get** et **List** à l'application AzureDatabricks.
- Lecture : `dbutils.secrets.get(scope="kv-dp750", key="sql-password")` ; valeur affichée `[REDACTED]`.
- Références `{{secrets/<scope>/<key>}}` dans la Spark config ou les variables d'environnement d'un cluster.
- ACL de scope (READ, WRITE, MANAGE) : Premium. Un lecteur du scope lit **tous** les secrets du vault : un vault par équipe.
- Alternative récente : **secrets UC** (`catalog.schema.secret`, privilège `READ SECRET`) et schéma UC adossé à Key Vault. Détails : [fiche 01](02-securite-gouvernance/01-secrets-key-vault.md).

### 6. Service principals
- Identité applicative pour les jobs et la CI/CD. Deux sortes : **Databricks-managed** (recommandé pour Databricks seul) et **Entra ID-managed** (si le SP doit aussi accéder à d'autres ressources Azure).
- Authentification : **OAuth M2M** (client ID + secret OAuth) ou jeton Entra ID (`ARM_TENANT_ID`, `ARM_CLIENT_ID`, `ARM_CLIENT_SECRET`), jeton de 60 à 90 minutes.
- Piège : un SP **Contributor** ou **Owner** sur la ressource workspace devient **workspace admin** à sa première authentification.
- Rôles sur le SP : **Service principal Manager** (gérer) et **Service principal User** (lancer un job en tant que ce SP). Détails : [fiche 02](02-securite-gouvernance/02-service-principals.md).

### 7. Managed identities
- **Access Connector for Azure Databricks** porte une managed identity (system-assigned ou user-assigned).
- Chaîne : rôle **Storage Blob Data Contributor** sur ADLS Gen2 (HNS) → **storage credential** de type *Azure Managed Identity* → **external location** → grants UC.
- Stockage derrière firewall : règle d'instance de ressource `Microsoft.Databricks/accessConnectors`.
- **Service credentials** pour les autres services Azure (Python, DBR 16.2+).
- C'est la réponse « sans secret à faire tourner ». Détails : [fiche 03](02-securite-gouvernance/03-managed-identities-access-connector.md).

### 8. Descriptions et définitions pour la découverte
- `COMMENT ON TABLE t IS '...'`, `COMMENT ON COLUMN t.c IS '...'` (DBR 16.1+), ou `COMMENT` dans le `CREATE TABLE`.
- Droits : `MODIFY` sur la table pour ses commentaires ; propriétaire ou `MANAGE` pour catalog et schema.
- **AI-generated comments** : suggestion à accepter ou modifier, jamais appliquée seule.
- **Préserver** : `CREATE OR REPLACE TABLE` conserve l'historique, les grants, les row filters et les column masks ; un `DROP` puis `CREATE` les perd. La conservation des commentaires n'est pas listée dans la doc (à vérifier) : les remettre dans le DDL.
- Contraintes `PRIMARY KEY` / `FOREIGN KEY` informatives et tags complètent la documentation.

### 9. Politiques de rétention
| Élément | Mécanisme | Défaut |
|---|---|---|
| Fichiers de données supprimés (time travel) | `delta.deletedFileRetentionDuration` + `VACUUM` | **7 jours** |
| Historique du Delta log | `delta.logRetentionDuration` | **30 jours** |
| Table supprimée récupérable | `UNDROP TABLE` | **7 jours** |
| Lignes trop anciennes | **Auto-TTL** sur tables managées UC | Selon la règle posée |
| Tables système (audit, lineage) | Réglage du compte | **395 jours** (30 à 3 650) |
| Logs en Log Analytics | Rétention de la table ou du workspace Log Analytics | Réglage Azure Monitor |
| Fichiers bruts ADLS | **Lifecycle management** du compte de stockage | Règles Azure |

- Purge RGPD : `DELETE` → (`REORG TABLE ... APPLY (PURGE)` si deletion vectors) → `VACUUM`. Ne jamais désactiver le garde-fou `retentionDurationCheck`.
- `VACUUM` ne prend plus de clause de durée dans la référence actuelle : la rétention se règle par propriété de table.
- Predictive Optimization (actif par défaut sur les comptes créés depuis le 11 novembre 2024) lance `VACUUM` sur les tables managées.

### 10. Lineage, owner, history et dépendances dans Catalog Explorer
- Page d'une table : **Columns**, **Sample Data**, **Details**, **Permissions**, **History**, **Lineage**, **Insights**.
- **Owner** : affiché sur la page, modifiable par le propriétaire, un détenteur de `MANAGE` ou un metastore admin (`ALTER TABLE t OWNER TO grp`). Mettre un **groupe** en owner.
- **History** : versions Delta (`DESCRIBE HISTORY`) avec opération, utilisateur, horodatage.
- **Lineage** : graphe amont/aval au niveau table et colonne, plus notebooks, jobs, dashboards ; conservé **indéfiniment** dans Catalog Explorer (depuis le 1er septembre 2024) et **395 jours** dans `system.access.table_lineage` / `column_lineage`.
- Il faut au moins **`BROWSE`** sur le catalog pour voir le lineage ; les objets renommés perdent leur lineage.
- **Insights** : requêtes et utilisateurs fréquents sur **30 jours**.

### 11. Audit logging
- Deux canaux : **`system.access.audit`** (SQL, tous les workspaces de la région) et **diagnostic settings** du workspace vers **Log Analytics**, **Storage** ou **Event Hubs** (Premium requis).
- Catégories utiles : `unityCatalog` → table `DatabricksUnityCatalog`, `secrets` → `DatabricksSecrets`, `accounts`, `jobs`, `clusters`, `notebook`, `databrickssql`.
- Latence d'environ **15 minutes**, sans garantie ; événements Delta Sharing **absents** des diagnostic settings.
- **Verbose audit logs** : ajoutent le texte des commandes et des requêtes. Détails : [fiche 04](02-securite-gouvernance/04-audit-logging-azure.md).

### 12. Stratégie Delta Sharing sécurisée
- Même metastore : grants UC. Autre metastore ou partenaire Databricks : **D2D** (aucun secret). Hors Databricks : **D2O** par **OIDC federation** ou **bearer token** (1 an max).
- Minimiser : vues, partitions et vues dynamiques avec `CURRENT_RECIPIENT()` ; attention à l'historique (`WITH HISTORY` par défaut en DBR 16.2+).
- Déléguer : `CREATE SHARE`, `CREATE RECIPIENT`, `USE SHARE` + `SET SHARE PERMISSION` + `USE RECIPIENT`.
- Réseau : **IP access lists** (D2O, 100 entrées IPv4) et **SecureConnect** pour un stockage derrière firewall.
- Surveiller dans `system.access.audit`, révoquer par `REVOKE`, `rotate-token ... 0` ou `DROP RECIPIENT`. Détails : [fiche 05](02-securite-gouvernance/05-strategie-delta-sharing.md).

## Mind map
```mermaid
mindmap
  root((Sécurité et gouvernance UC))
    Privilèges UC
      USE CATALOG USE SCHEMA SELECT
      Groupes de compte Entra
      SP par application ID
      MANAGE hors ALL PRIVILEGES
    Lignes et colonnes
      Row filter
      Column mask
      Vue dynamique
      ABAC
        Governed tags
        Policies TO et EXCEPT
        Serverless ou DBR 16.4
    Identités Azure
      Key Vault
        Access policy obligatoire
        Secrets UC
      Service principals
        OAuth M2M
        Contributor devient admin
      Managed identities
        Access Connector
        Storage credential
    Découverte et rétention
      COMMENT ON
      Catalog Explorer
        Owner et History
        Lineage indéfini
      VACUUM 7 jours
      UNDROP 7 jours
    Audit
      system.access.audit
      Diagnostic settings
        Premium
        Log Analytics KQL
      Verbose audit logs
    Delta Sharing
      D2D sans secret
      D2O OIDC ou token 1 an
      CURRENT_RECIPIENT
      IP access list
      SecureConnect
```

## Cheat codes
- **« Grant to groups, run as service principals »** : les droits vont aux groupes de compte, les jobs tournent sous un SP.
- **« Ligne = filter, colonne = mask, échelle = ABAC »** : une table → row filter / column mask ; des centaines de tables taguées → policy ABAC.
- **« Key Vault scope = access policy »** : un vault en Azure RBAC ne peut pas servir de scope Key Vault-backed.
- **« Pas de secret ? Access Connector »** : UC accède à ADLS par la managed identity de l'Access Connector, jamais par clé de compte.
- **« Contributor sur le workspace = admin »** : un SP Contributor devient workspace admin à sa première connexion.
- **« Sentinel = diagnostic settings, Sharing = table système »** : l'export Azure passe par les diagnostic settings, mais les événements Delta Sharing ne sont que dans `system.access.audit`.
- **« DELETE ne suffit pas, VACUUM efface »** : sans `VACUUM` après 7 jours, les données supprimées restent lisibles en time travel.
- **« Table filtrée = vue dynamique pour partager »** : row filter et column mask bloquent le partage, `CURRENT_RECIPIENT` le permet.

### Chiffres à connaître
| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| **7 jours** | `deletedFileRetentionDuration` et fenêtre `UNDROP` | Une semaine pour changer d'avis |
| **30 jours** | `logRetentionDuration` du Delta log ; aussi fenêtre de l'onglet Insights | Un mois d'historique |
| **395 jours** | Rétention par défaut des tables système (audit, lineage) | Un an et un mois |
| **15 minutes** | Latence typique des diagnostic settings (non garantie) | Un quart d'heure |
| **100 Ko** | Troncature de `requestParams` dans les diagnostic settings | |
| **128 Ko** / **1 000** | Taille max d'un secret / secrets par scope | 128 comme la longueur max d'un nom de scope |
| **60 à 90 min** | Durée d'un jeton Entra ID d'un SP | Une réunion |
| **DBR 16.4** | Runtime minimal (hors serverless) pour lire une table sous ABAC | |
| **DBR 16.2** | `WITH HISTORY` par défaut au partage ; service credentials | |
| **1 an** | Durée max d'un bearer token Delta Sharing D2O | |
| **25/02/2027** | Expiration forcée des anciens tokens D2O sans expiration | |
| **100** | Entrées IPv4 max de l'IP access list d'un recipient | |
| **2** | Tokens actifs max par recipient pendant une rotation | Le nouveau et l'ancien |

## Pièges d'examen
- **Accorder `SELECT` sans `USE CATALOG` / `USE SCHEMA`** : l'utilisateur ne voit rien. Les trois sont nécessaires.
- **Accorder à un groupe local au workspace** : UC ne travaille qu'avec les groupes de **compte**.
- **Désigner un SP par son nom affiché** dans un `GRANT` : c'est l'**application ID**.
- **`ALL PRIVILEGES` pour déléguer la gestion des droits** : il n'inclut pas `MANAGE`.
- **Créer un scope Key Vault-backed sur un vault en Azure RBAC** : échec ; passer en *Vault access policy* avant.
- **`databricks secrets put-secret` sur un scope Key Vault-backed** : le scope est en lecture seule ; on écrit dans Azure.
- **Clé de compte de stockage dans la Spark config ou mount** : contraire à UC ; Access Connector + storage credential + external location.
- **Donner Contributor à un SP de CI sur le workspace « pour déployer »** : il devient workspace admin.
- **Row filter sur une vue** : impossible ; le poser sur la table de base ou utiliser une vue dynamique.
- **Job DBR 15.4 qui échoue sur une table ABAC** : runtime trop ancien → DBR 16.4+, serverless, ou principal du job en `EXCEPT`.
- **`DROP TABLE` puis `CREATE TABLE` pour changer le schéma** : perte de l'historique, des grants, des filtres et masques ; utiliser `CREATE OR REPLACE` ou `ALTER`.
- **Chercher les lectures Delta Sharing dans Log Analytics** : elles ne sont que dans `system.access.audit`.
- **Diagnostic settings sur un workspace Standard** : non disponibles, Premium requis.
- **Bearer token D2O pour un partenaire Entra ID qui refuse les secrets longs** : OIDC federation.

## Lab guidé
Prérequis : un abonnement Azure, droits **Owner** sur un resource group, un workspace **Azure Databricks Premium** activé pour Unity Catalog (le vôtre ou créé à l'étape 1), Azure CLI et Databricks CLI authentifiés. Durée : 75 à 90 minutes.

### A. Infrastructure Azure (15 min)
1. Variables et resource group :
```bash
RG=rg-dp750-sec; LOC=westeurope; ST=stdp750sec$RANDOM; AC=ac-dp750-sec; KV=kv-dp750-$RANDOM; LAW=law-dp750-sec
az group create -n $RG -l $LOC
```
2. Workspace Premium (sauter si vous en avez un ; l'extension `databricks` d'Azure CLI est requise) :
```bash
az extension add --name databricks
az databricks workspace create -g $RG -n dbw-dp750-sec -l $LOC --sku premium
WS_ID=$(az databricks workspace show -g $RG -n dbw-dp750-sec --query id -o tsv)
```
3. Stockage ADLS Gen2 et conteneur :
```bash
az storage account create -g $RG -n $ST -l $LOC --sku Standard_LRS --kind StorageV2 --hns true
ST_ID=$(az storage account show -g $RG -n $ST --query id -o tsv)
az storage container create --account-name $ST -n raw --auth-mode login
```
4. Access Connector et rôle sur le stockage :
```bash
az databricks access-connector create -g $RG -n $AC -l $LOC --identity-type SystemAssigned
AC_ID=$(az databricks access-connector show -g $RG -n $AC --query id -o tsv)
AC_PRINCIPAL=$(az databricks access-connector show -g $RG -n $AC --query identity.principalId -o tsv)
az role assignment create --assignee-object-id $AC_PRINCIPAL --assignee-principal-type ServicePrincipal \
  --role "Storage Blob Data Contributor" --scope $ST_ID
```
5. Key Vault en access policy et un secret :
```bash
az keyvault create -g $RG -n $KV -l $LOC --enable-rbac-authorization false
az keyvault secret set --vault-name $KV --name demo-password --value 'P@ssw0rd-demo'
az keyvault show -n $KV --query "{dns:properties.vaultUri, id:id}" -o json
```

### B. Unity Catalog : credential, location, grants (15 min)
6. Storage credential (CLI) puis external location et catalogue (SQL, warehouse serverless) :
```bash
databricks storage-credentials create --json '{"name": "cred_dp750_sec", "azure_managed_identity": {"access_connector_id": "'"$AC_ID"'"}}'
```
```sql
CREATE EXTERNAL LOCATION IF NOT EXISTS loc_dp750_raw
  URL 'abfss://raw@<storage-account>.dfs.core.windows.net/'
  WITH (STORAGE CREDENTIAL cred_dp750_sec);
CREATE CATALOG IF NOT EXISTS dp750_sec MANAGED LOCATION 'abfss://raw@<storage-account>.dfs.core.windows.net/catalog';
CREATE SCHEMA IF NOT EXISTS dp750_sec.hr;
CREATE TABLE dp750_sec.hr.employees (id INT, name STRING, email STRING, region STRING)
  COMMENT 'Employés, source SIRH, propriétaire : data-platform';
INSERT INTO dp750_sec.hr.employees VALUES (1,'Ana','ana@contoso.com','EU'), (2,'Bob','bob@contoso.com','US');
COMMENT ON COLUMN dp750_sec.hr.employees.email IS 'E-mail professionnel, donnée personnelle';
```
7. Grants à un groupe de compte (créez `grp-dp750-readers` dans l'account console s'il n'existe pas) :
```sql
GRANT USE CATALOG ON CATALOG dp750_sec TO `grp-dp750-readers`;
GRANT USE SCHEMA, SELECT ON SCHEMA dp750_sec.hr TO `grp-dp750-readers`;
SHOW GRANTS ON SCHEMA dp750_sec.hr;
```

### C. Row filter et column mask (10 min)
8. Filtre et masque, puis vérification :
```sql
CREATE FUNCTION dp750_sec.hr.fn_eu_only(region STRING) RETURNS BOOLEAN
  RETURN is_account_group_member('admins') OR region = 'EU';
ALTER TABLE dp750_sec.hr.employees SET ROW FILTER dp750_sec.hr.fn_eu_only ON (region);
CREATE FUNCTION dp750_sec.hr.fn_mask_email(email STRING) RETURNS STRING
  RETURN CASE WHEN is_account_group_member('admins') THEN email ELSE '***' END;
ALTER TABLE dp750_sec.hr.employees ALTER COLUMN email SET MASK dp750_sec.hr.fn_mask_email;
SELECT * FROM dp750_sec.hr.employees;
```
Connecté avec un compte hors `admins`, vous ne voyez que la ligne EU avec l'e-mail masqué.

### D. Secret scope Key Vault-backed (10 min)
9. Ouvrir `https://<workspace-url>#secrets/createScope`, nom `kv-dp750`, coller le **DNS name** et le **Resource ID** de l'étape 5, *Manage Principal* = *Creator*.
10. Dans un notebook :
```python
pwd = dbutils.secrets.get(scope="kv-dp750", key="demo-password")
print(pwd)          # affiche [REDACTED]
print(len(pwd))     # la valeur est bien utilisable
```

### E. Lineage et Catalog Explorer (5 min)
11. Créer une table dérivée, puis ouvrir *Catalog → dp750_sec → hr → employees_eu* et parcourir **Details**, **Permissions**, **History**, **Lineage** :
```sql
CREATE TABLE dp750_sec.hr.employees_eu AS SELECT id, name, region FROM dp750_sec.hr.employees;
```

### F. Audit vers Log Analytics (15 min, plus l'attente)
12. Workspace Log Analytics et diagnostic setting :
```bash
az monitor log-analytics workspace create -g $RG -n $LAW -l $LOC
LAW_ID=$(az monitor log-analytics workspace show -g $RG -n $LAW --query id -o tsv)
az monitor diagnostic-settings create --name diag-dp750 --resource $WS_ID --workspace $LAW_ID \
  --logs '[{"category":"unityCatalog","enabled":true},{"category":"secrets","enabled":true}]'
```
13. Refaire un `SELECT` et un `dbutils.secrets.get`, attendre au moins 15 minutes, puis dans Log Analytics :
```kusto
DatabricksSecrets
| where TimeGenerated > ago(1h)
| project TimeGenerated, ActionName, Identity, RequestParams
```
14. Comparer avec la table système (si activée) :
```sql
SELECT event_time, service_name, action_name, user_identity.email
FROM system.access.audit
WHERE event_date = current_date() AND service_name IN ('unityCatalog', 'secrets')
ORDER BY event_time DESC LIMIT 50;
```

### G. Delta Sharing sécurisé (10 min, optionnel)
15. Share, recipient D2O et IP access list (le partage hors organisation doit être activé sur le metastore par un account admin) :
```sql
CREATE SHARE IF NOT EXISTS shr_dp750_demo;
ALTER SHARE shr_dp750_demo ADD TABLE dp750_sec.hr.employees_eu WITHOUT HISTORY;
CREATE RECIPIENT IF NOT EXISTS rcp_dp750_d2o;
GRANT SELECT ON SHARE shr_dp750_demo TO RECIPIENT rcp_dp750_d2o;
```
```bash
databricks recipients update --json '{"name": "rcp_dp750_d2o", "ip_access_list": {"allowed_ip_addresses": ["203.0.113.10"]}}'
```
16. Essayer `ALTER SHARE shr_dp750_demo ADD TABLE dp750_sec.hr.employees;` : le partage est refusé car la table porte un row filter et un column mask.

### Nettoyage
```sql
DROP SHARE IF EXISTS shr_dp750_demo;
DROP RECIPIENT IF EXISTS rcp_dp750_d2o;
DROP CATALOG IF EXISTS dp750_sec CASCADE;
DROP EXTERNAL LOCATION IF EXISTS loc_dp750_raw;
```
```bash
databricks storage-credentials delete cred_dp750_sec
az group delete -n $RG --yes   # synchrone : attendre la fin avant la purge
az keyvault purge -n $KV       # le Key Vault reste en soft delete après la suppression du groupe
```
Supprimer aussi le scope `kv-dp750` (`databricks secrets delete-scope kv-dp750`) si le workspace est conservé.

### Coût estimé
Quelques euros pour la session (estimation) : le workspace Premium n'a pas de coût fixe, le coût vient surtout du SQL warehouse serverless ou du cluster (arrêter dès la fin), Log Analytics facture à l'ingestion (quelques Mo ici), stockage et Key Vault restent marginaux. Supprimer le resource group le jour même.

## Questions d'entraînement

**Q1.** *(Objective: Grant privileges to a principal (user, service principal, or group) for securable objects in Unity Catalog)*
The `grp-finance` account group must query all current and future tables in the schema `prod.finance`. No other access is needed. Which set of grants follows least privilege?
- A. `GRANT ALL PRIVILEGES ON CATALOG prod TO grp-finance`
- B. `GRANT USE CATALOG ON CATALOG prod` and `GRANT USE SCHEMA, SELECT ON SCHEMA prod.finance` to `grp-finance`
- C. `GRANT SELECT ON SCHEMA prod.finance TO grp-finance` only
- D. Add the group to the workspace admins group

<details><summary>Réponse</summary>

**B.** Lire une table demande `USE CATALOG`, `USE SCHEMA` et `SELECT` ; accordé sur le schema, `SELECT` hérite vers les tables futures.
- A donne bien trop (création, modification, tout le catalogue).
- C est incomplet : sans `USE CATALOG` et `USE SCHEMA`, le groupe ne peut rien lire.
- D est sans rapport avec UC et viole le moindre privilège.
</details>

**Q2.** *(Objective: Authenticate data access by using service principals)*
A nightly Lakeflow job must write to `prod.sales.orders` without depending on any employee account. What should you do?
- A. Run the job as its creator and grant `MODIFY` to the creator
- B. Create a service principal, grant it `USE CATALOG`, `USE SCHEMA` and `MODIFY` by its application ID, and set the job to run as the service principal
- C. Store a personal access token of an admin in a secret scope
- D. Grant `MODIFY` to the `users` workspace group

<details><summary>Réponse</summary>

**B.** Un service principal est l'identité non humaine prévue pour les jobs ; dans un `GRANT`, il est désigné par son application ID.
- A lie le job à une personne : départ ou changement de droits et le job casse.
- C utilise un secret humain à privilèges élevés, contraire à la sécurité.
- D donne l'écriture à tout le monde.
</details>

**Q3.** *(Objective: Implement table- and column-level access control and row-level security)*
Sales managers in each region must see only their region's rows in `prod.sales.orders`, using the same table name in their reports. What should you implement?
- A. One table per region with separate grants
- B. A row filter function attached with `ALTER TABLE ... SET ROW FILTER`
- C. A column mask on the `region` column
- D. Workspace object ACLs on the notebooks

<details><summary>Réponse</summary>

**B.** Le row filter s'applique à la table elle-même : chaque utilisateur interroge la même table et ne voit que ses lignes.
- A duplique les données et multiplie la gouvernance.
- C masque une valeur de colonne mais ne retire pas de lignes.
- D protège des notebooks, pas des données.
</details>

**Q4.** *(Objective: Access Azure Key Vault secrets from within Azure Databricks)*
You try to create an Azure Key Vault-backed secret scope. The vault was created last week with default settings and the operation fails. What is the most likely fix?
- A. Assign the Key Vault Secrets User role to the AzureDatabricks application
- B. Switch the vault permission model to Vault access policy, then create the scope
- C. Use `databricks secrets put-secret` to copy the secrets into the scope
- D. Enable purge protection on the vault

<details><summary>Réponse</summary>

**B.** Un scope Key Vault-backed ne supporte que le modèle **Vault access policy** ; un vault neuf est en Azure RBAC par défaut.
- A correspond au modèle RBAC, que le scope ne sait pas utiliser.
- C est impossible : le scope Key Vault-backed est en lecture seule depuis Databricks.
- D est une bonne pratique de protection, sans lien avec l'échec.
</details>

**Q5.** *(Objective: Access Azure Key Vault secrets from within Azure Databricks)*
A notebook runs `print(dbutils.secrets.get(scope="kv-prod", key="db-pwd"))`. What is displayed, and what does a user need to run this?
- A. The plaintext value; any workspace user can run it
- B. `[REDACTED]`; the user needs READ permission on the secret scope
- C. A base64 string; the user needs Key Vault Reader
- D. An error, because secrets cannot be read from notebooks

<details><summary>Réponse</summary>

**B.** La valeur est remplacée par `[REDACTED]` à l'affichage ; l'accès est contrôlé par l'ACL du scope (`READ` au minimum).
- A est faux : la rédaction s'applique à la sortie du notebook.
- C décrit la sortie de la CLI `get-secret` (base64), pas du notebook ; le rôle Azure ne remplace pas l'ACL du scope.
- D est faux : `dbutils.secrets.get` est fait pour cela.
</details>

**Q6.** *(Objective: Authenticate resource access by using managed identities)*
Unity Catalog must read and write an ADLS Gen2 account without storing any secret or key. Which configuration should you use?
- A. Storage account key in the cluster Spark configuration
- B. A service principal client secret in a Key Vault-backed scope
- C. An Access Connector for Azure Databricks with Storage Blob Data Contributor on the account, a storage credential, and an external location
- D. A SAS token mounted with `dbutils.fs.mount`

<details><summary>Réponse</summary>

**C.** La managed identity de l'Access Connector n'a aucun secret à stocker ni à faire tourner ; UC l'utilise via la storage credential et l'external location.
- A expose une clé qui donne tout le compte et contourne UC.
- B fonctionne mais impose un secret à faire tourner.
- D : les mounts sont dépréciés et contournent UC ; un SAS est un secret.
</details>

**Q7.** *(Objective: Authenticate data access by using service principals)*
A DevOps engineer grants the Contributor role on the Azure Databricks workspace resource to the CI/CD service principal so that it can deploy jobs. What is the security impact?
- A. None, Contributor only affects Azure resources
- B. The service principal becomes a workspace admin after its first authentication
- C. The service principal becomes a metastore admin
- D. The service principal can read all Key Vault secrets in the subscription

<details><summary>Réponse</summary>

**B.** Un principal Contributor ou Owner sur la ressource workspace devient workspace admin à sa première connexion : c'est bien plus que nécessaire.
- A ignore ce comportement documenté.
- C est faux : metastore admin est un rôle de compte UC distinct.
- D est faux : Contributor ne donne pas le plan de données Key Vault.
</details>

**Q8.** *(Objective: Create, implement, and preserve table and column definitions and descriptions for data discovery)*
You must add a business description to the column `email` and keep existing grants and row filters when the table schema changes next month. What should you do?
- A. `COMMENT ON COLUMN t.email IS '...'` now, and later use `CREATE OR REPLACE TABLE` or `ALTER TABLE`
- B. Add the description in a wiki, and later `DROP TABLE` then `CREATE TABLE`
- C. Add a tag `description=...` and later `DROP TABLE` then `CREATE TABLE`
- D. Rename the column to `email_business_contact`

<details><summary>Réponse</summary>

**A.** `COMMENT ON COLUMN` stocke la description dans UC (recherche, Genie, `information_schema`) ; `CREATE OR REPLACE` ou `ALTER` préservent historique, grants, filtres et masques.
- B sort la documentation de UC et `DROP` perd grants et filtres.
- C : un tag classe, il ne décrit pas ; et le `DROP` perd tout.
- D ne documente rien et casse les consommateurs.
</details>

**Q9.** *(Objective: Configure attribute-based access control (ABAC) by using tags and policies)*
Hundreds of tables in the catalog `prod` contain columns tagged `pii=email`, and new tables are added every week. Analysts must see masked e-mails, while the `grp-privacy` group sees clear values. What should you implement?
- A. A column mask on each table, added by a scheduled job
- B. A dynamic view for each table
- C. A `CREATE POLICY ... COLUMN MASK ... TO analysts EXCEPT grp-privacy ... MATCH COLUMNS has_tag_value('pii','email')` on the catalog
- D. Azure RBAC conditions on the storage account

<details><summary>Réponse</summary>

**C.** Une policy ABAC sur le catalogue s'applique à toutes les colonnes qui portent le tag, y compris dans les tables futures ; `EXCEPT` exempte le groupe privacy.
- A et B ne passent pas à l'échelle et laissent des trous entre deux exécutions.
- D agit sur les blobs, pas sur les colonnes UC, et contournerait UC.
</details>

**Q10.** *(Objective: Configure row filters and column masks)*
After you attach an ABAC column mask policy, a job running on a classic cluster with Databricks Runtime 15.4 LTS fails to read the table. What is the recommended fix?
- A. Grant `ALL PRIVILEGES` on the table to the job's service principal
- B. Run the job on serverless compute or Databricks Runtime 16.4 or later
- C. Disable the policy during the job run
- D. Convert the table to an external table

<details><summary>Réponse</summary>

**B.** Lire une table protégée par ABAC demande du serverless ou DBR 16.4+ ; un runtime plus ancien ne peut pas lire la table. Mettre le principal du job en `EXCEPT` est un contournement possible.
- A ne change rien au runtime.
- C crée une fenêtre sans protection.
- D ne change pas l'application des policies.
</details>

**Q11.** *(Objective: Apply data retention policies)*
A customer exercises the right to erasure. You run `DELETE FROM prod.crm.customers WHERE id = 42`. The table uses deletion vectors. What else is needed so the data can no longer be read?
- A. Nothing, `DELETE` removes the files immediately
- B. `REORG TABLE prod.crm.customers APPLY (PURGE)` then `VACUUM` once the retention period has passed
- C. `OPTIMIZE` only
- D. Set `delta.logRetentionDuration` to 0 days

<details><summary>Réponse</summary>

**B.** Avec des deletion vectors, `REORG ... APPLY (PURGE)` réécrit les fichiers, puis `VACUUM` supprime les anciens fichiers après la rétention (7 jours par défaut).
- A est faux : les anciennes versions restent lisibles en time travel.
- C compacte mais ne supprime pas les anciens fichiers.
- D concerne le log, pas les fichiers de données, et casse l'historique.
</details>

**Q12.** *(Objective: Set up and manage data lineage tracking by using Catalog Explorer, including owner, history, dependencies, and lineage)*
Before changing the column `amount` of `prod.sales.orders`, you need the list of downstream tables, jobs and dashboards that use it. Where do you look?
- A. The History tab of the table
- B. The Lineage tab in Catalog Explorer, including column-level lineage
- C. The Permissions tab
- D. The cluster driver logs

<details><summary>Réponse</summary>

**B.** L'onglet Lineage montre les dépendances amont et aval au niveau table et colonne, avec notebooks, jobs et dashboards.
- A liste les versions de la table (opérations, auteurs), pas ses consommateurs.
- C montre qui a quels droits.
- D ne donne aucune vue de dépendances.
</details>

**Q13.** *(Objective: Configure audit logging)*
The security team wants Unity Catalog and secret access events from one Azure Databricks workspace in Microsoft Sentinel. What should you configure?
- A. A diagnostic setting on the workspace that sends the `unityCatalog` and `secrets` categories to a Log Analytics workspace
- B. Verbose audit logs only
- C. An Azure Activity log export
- D. A cluster log delivery path to ADLS

<details><summary>Réponse</summary>

**A.** Les diagnostic settings (Premium requis) envoient les logs d'audit Databricks vers Log Analytics, sur lequel Sentinel s'appuie ; les tables sont `DatabricksUnityCatalog` et `DatabricksSecrets`.
- B ajoute le texte des commandes mais ne crée pas d'export.
- C ne contient que les opérations ARM sur la ressource, pas les accès aux données.
- D livre les logs Spark du cluster, pas l'audit.
</details>

**Q14.** *(Objective: Design and implement a secure strategy for Delta Sharing)*
A partner uses Power BI with Microsoft Entra ID and has no Databricks workspace. Their policy forbids long-lived shared secrets. How should you share a gold table?
- A. Databricks-to-Databricks sharing
- B. Open sharing with a bearer token rotated every year
- C. Open sharing with OIDC federation using their Entra ID tenant
- D. Grant `SELECT` to the partner's e-mail addresses in Unity Catalog

<details><summary>Réponse</summary>

**C.** L'OIDC federation échange un JWT émis par Entra ID contre un jeton Databricks court : aucun secret long.
- A exige un metastore UC chez le destinataire.
- B repose sur un secret valable jusqu'à un an.
- D suppose que les utilisateurs soient dans votre compte Databricks.
</details>

**Q15.** *(Objective: Design and implement a secure strategy for Delta Sharing)*
A table protected by a row filter must be shared with several recipients, each seeing only its own country. What should you do?
- A. Add the table to the share as is
- B. Create a dynamic view filtering on `CURRENT_RECIPIENT('country')`, set a `country` property on each recipient, and share the view
- C. Create one share per country containing a copy of the table
- D. Grant `SELECT` on the row filter function to each recipient

<details><summary>Réponse</summary>

**B.** Une table à row filter n'est pas partageable ; la vue dynamique avec `CURRENT_RECIPIENT` applique le filtre par destinataire à partir de ses propriétés.
- A est refusé.
- C duplique les données et la gouvernance.
- D n'a pas de sens : un recipient ne reçoit que des shares.
</details>

## Auto-test
- [ ] Je sais écrire les grants minimaux pour lire une table et pour écrire dans une table, pour un groupe et pour un SP.
- [ ] Je sais choisir entre row filter, column mask, vue dynamique et policy ABAC.
- [ ] Je sais créer un scope Key Vault-backed et expliquer pourquoi le vault doit être en access policy.
- [ ] Je sais expliquer la chaîne Access Connector → rôle RBAC → storage credential → external location.
- [ ] Je sais quand utiliser un service principal, une managed identity ou une service credential.
- [ ] Je sais documenter une table et ses colonnes, et préserver grants et filtres lors d'un changement de schéma.
- [ ] Je sais citer les rétentions par défaut (7 jours, 30 jours, `UNDROP`, tables système) et la procédure de purge RGPD.
- [ ] Je sais trouver owner, history, dépendances et lineage d'une table dans Catalog Explorer.
- [ ] Je sais configurer un diagnostic setting vers Log Analytics et dire ce qui n'y figure pas.
- [ ] Je sais concevoir un partage Delta Sharing minimal, authentifié sans secret long et révocable.

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/access-control/privileges-reference — privilèges, héritage, `MANAGE`, `ALL PRIVILEGES`, `BROWSE`
- https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/filters-and-masks/ — row filters et column masks, limites
- https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/abac/ — ABAC, policies, governed tags, compute requis
- https://learn.microsoft.com/en-us/azure/databricks/security/secrets/ — secret scopes, Key Vault-backed, ACL, rédaction
- https://learn.microsoft.com/en-us/azure/databricks/admin/users-groups/service-principals — service principals, rôles, Databricks-managed vs Entra ID-managed
- https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-storage/azure-managed-identities — Access Connector, managed identity, rôles RBAC
- https://learn.microsoft.com/en-us/azure/databricks/comments/ — commentaires et descriptions générées par IA
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-syntax-ddl-create-table-using — `CREATE OR REPLACE` préserve historique, grants, filtres et masques
- https://learn.microsoft.com/en-us/azure/databricks/delta/vacuum — `VACUUM`, rétention de 7 jours
- https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/data-lineage — lineage, rétention, droits requis
- https://learn.microsoft.com/en-us/azure/databricks/catalog-explorer/ — Catalog Explorer, onglets d'une table
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/audit-log-delivery — diagnostic settings, Premium, latence
- https://learn.microsoft.com/en-us/azure/databricks/opensharing/ — Delta Sharing (OpenSharing), D2D, D2O, sécurité
