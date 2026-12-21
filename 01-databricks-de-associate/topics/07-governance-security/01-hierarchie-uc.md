# Hiérarchie Unity Catalog — Databricks DE Associate
> Fiche détaillée du sujet « Hiérarchie » de la mind map de [07 — Gouvernance et sécurité](../07-governance-security.md). Section(s) du guide officiel : 7 — Governance and Security (sert de socle aux 4 objectifs : tables managées/externes, GRANT/REVOKE/DENY « at appropriate levels of the security hierarchy », masques/filtres, ABAC).

## L'essentiel en 5 lignes
- **Principe** : UC est un arbre `catalog.schema.objet` sous un metastore régional ; droits et stockage se règlent à chaque niveau et descendent.
- **Un metastore par région** et par compte, partagé par les workspaces rattachés ; l'unité d'isolation recommandée est le **catalog**.
- Les privilèges **héritent vers le bas** depuis le catalog, objets présents **et futurs** ; un grant sur le metastore n'hérite pas, sauf `READ METADATA`.
- Stockage cloud : **storage credential** (identité) → **external location** (identité + chemin), deux objets placés directement sous le metastore.
- **Managed storage** résolu schema → catalog → metastore ; un **binding** limite un catalog à certains workspaces ; chaque workspace a un **catalog par défaut**.

## Le metastore
- **Définition** : conteneur de plus haut niveau des métadonnées Unity Catalog (UC). Il enregistre les objets (catalogs, schemas, tables…) et les permissions qui les gouvernent.
- **Un seul metastore par région** : « You can have only one metastore per region. » Tous les workspaces d'une région qui utilisent UC partagent ce metastore.
- **Niveau compte** : il est créé et rattaché aux workspaces depuis la console du compte (account console). Un workspace n'est rattaché qu'à un seul metastore.
- **Isolation** : le metastore isole par **région**, mais ce n'est **pas** l'unité d'isolation recommandée des données : « Metastores provide regional isolation but are not intended as default units of data isolation. » L'unité d'isolation recommandée est le **catalog**.
- **Activation automatique** : UC est activé automatiquement pour les workspaces créés **après le 8 novembre 2023** ; les plus anciens doivent être migrés (upgrade).
- **Metastore storage optionnel** : les nouveaux metastores (activation automatique) sont créés **sans** emplacement de stockage managé au niveau metastore ; un account admin peut en ajouter un plus tard.
- **Metastore admin** : rôle **optionnel** (voir plus bas). Les metastores provisionnés par activation automatique démarrent sans metastore admin.

## Catalog → schema → objets
```
Metastore (1 par région, niveau compte)
└── Catalog                         ← unité d'isolation recommandée (environnement, BU, équipe)
    └── Schema (= database)         ← souvent une par équipe / domaine
        ├── Table (managée ou externe)
        ├── View · Materialized view · Streaming table · Metric view
        ├── Volume (managé ou externe) ← fichiers non tabulaires
        ├── Function (UDF)
        └── Model (registered model, techniquement un type de function)
Directement sous le metastore :
  Storage credential · External location · Service credential · Connection
  Share · Recipient · Provider · Clean room
```
- **Nom à 3 niveaux** : `catalog.schema.objet`. Ex. `prod.sales.orders`.
- **Containers vs non-containers** : catalogs et schemas sont des *container objects* ; tables, vues, volumes, fonctions sont des *non-container objects*. « Every object in this hierarchy is a securable object » : chaque objet peut recevoir des privilèges.
- **Volume** : chemin d'accès `/Volumes/<catalog>/<schema>/<volume>/<chemin>/<fichier>`. Les répertoires catalog/schema/volume sont gérés par UC (lecture seule) ; lister `/Volumes/<catalog>` seul n'est pas supporté.
- **Catalogs particuliers** :
  - `hive_metastore` : le metastore Hive **legacy** du workspace, exposé comme un catalog. Pas gouverné par UC (table ACLs legacy, seul endroit où `DENY` existe).
  - **Workspace catalog** : catalog créé automatiquement pour un nouveau workspace, **lié à ce seul workspace** par défaut, possédé par les workspace admins.
  - `system` : tables système (audit, lineage, billing…), en lecture seule.
  - `samples` : jeux de données d'exemple, lecture seule (on ne peut pas le modifier).
- **Foreign catalog** : catalog créé à partir d'une **connection** (Lakehouse Federation) pour interroger une base externe (PostgreSQL, Snowflake, Hive metastore fédéré, Glue…).

```sql
CREATE CATALOG IF NOT EXISTS dev;
CREATE SCHEMA IF NOT EXISTS dev.sales COMMENT 'Ventes';
USE CATALOG dev;            -- catalog courant de la session
USE SCHEMA sales;           -- ou : USE dev.sales
SELECT current_catalog(), current_schema();
SHOW CATALOGS; SHOW SCHEMAS IN dev; SHOW TABLES IN dev.sales;
DESCRIBE CATALOG EXTENDED dev;
```

## Héritage vers le bas
- **Règle** : un privilège accordé sur un **catalog** ou un **schema** s'applique à tous ses enfants, **présents et futurs**. Ex. `SELECT` sur un schema = lecture de toutes ses tables et vues, y compris celles créées demain.
- **Le metastore est l'exception** : les privilèges de niveau metastore (`CREATE CATALOG`, `CREATE EXTERNAL LOCATION`…) **ne suivent pas l'héritage** ; ils autorisent des opérations au niveau metastore. Seul `READ METADATA` accordé sur le metastore hérite vers tous les objets.
- **La propriété n'hérite pas** : le propriétaire d'un catalog n'est pas propriétaire des tables, mais il peut gérer les objets enfants (accorder des droits dessus, transférer leur propriété).
- **Les refus hérités** : les refus des policies ABAC DENY (Beta) héritent vers le bas de la même façon que les grants.
- **Usage privileges** : l'héritage ne dispense pas de `USE CATALOG` et `USE SCHEMA`. Pour lire une table, il faut les trois : `USE CATALOG` + `USE SCHEMA` + `SELECT` (voir [Privilèges](03-privileges.md)).
- **Tags** : les governed tags posés sur un catalog ou un schema sont hérités par les objets enfants, **sauf par les colonnes** (voir [ABAC](05-abac.md)).

```sql
-- Un grant au niveau schema couvre toutes les tables présentes et futures
GRANT USE CATALOG ON CATALOG prod TO `analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA prod.sales TO `analysts`;
SHOW GRANTS `analysts` ON TABLE prod.sales.orders;   -- objectType = SCHEMA : droit hérité
```

## Objets hors namespace (sous le metastore)

| Objet | Rôle | Privilèges typiques |
|---|---|---|
| **Storage credential** | Identité cloud longue durée : rôle IAM (AWS), managed identity via access connector (Azure), service account (GCP) | `CREATE EXTERNAL LOCATION`, `CREATE EXTERNAL TABLE` |
| **External location** | Chemin cloud + storage credential | `READ FILES`, `WRITE FILES`, `CREATE EXTERNAL TABLE`, `CREATE EXTERNAL VOLUME`, `CREATE MANAGED STORAGE`, `BROWSE` |
| **Service credential** | Identité cloud pour appeler des **services** cloud (pas du stockage) | `ACCESS`, `CREATE CONNECTION` |
| **Connection** | Accès à un système externe (Lakehouse Federation, Lakeflow Connect) | `USE CONNECTION`, `CREATE FOREIGN CATALOG` |
| **Share / Recipient / Provider** | Partage OpenSharing (ex-Delta Sharing) | `CREATE SHARE`, `CREATE RECIPIENT`, `USE SHARE`, `SET SHARE PERMISSION` |
| **Clean room** | Collaboration sur données sans les exposer | `CREATE CLEAN ROOM`, `MODIFY CLEAN ROOM` |

## Storage credentials et external locations
### Fonctionnement
1. Un admin crée une **storage credential** qui encapsule une identité cloud ayant accès au stockage (ex. bucket S3, conteneur ADLS Gen2).
2. Il crée une **external location** = **chemin cloud + credential**. Plusieurs external locations peuvent partager une même credential.
3. Les utilisateurs référencent un chemin **couvert** par l'external location (le chemin exact ou un sous-chemin) pour créer des **tables externes**, des **volumes externes** ou des **managed storage locations**.

```sql
-- Créer une external location (metastore admin, ou CREATE EXTERNAL LOCATION
-- sur le metastore ET sur la storage credential)
CREATE EXTERNAL LOCATION IF NOT EXISTS lake_raw
  URL 'abfss://raw@monstockage.dfs.core.windows.net/'
  WITH (STORAGE CREDENTIAL azure_mi_cred)
  COMMENT 'Zone brute';

-- Droits sur le chemin
GRANT CREATE EXTERNAL TABLE  ON EXTERNAL LOCATION lake_raw TO `data_eng`;
GRANT CREATE EXTERNAL VOLUME ON EXTERNAL LOCATION lake_raw TO `data_eng`;
GRANT CREATE MANAGED STORAGE ON EXTERNAL LOCATION lake_raw TO `platform_admins`;
GRANT READ FILES ON EXTERNAL LOCATION lake_raw TO `ingest_sp`;   -- à limiter

SHOW EXTERNAL LOCATIONS;
DESCRIBE EXTERNAL LOCATION lake_raw;
```

### Privilèges détaillés

| Privilège | Sur | Permet |
|---|---|---|
| `CREATE STORAGE CREDENTIAL` | Metastore | Créer une storage credential |
| `CREATE EXTERNAL LOCATION` | Metastore **et** storage credential | Créer une external location (il faut les deux) |
| `CREATE EXTERNAL TABLE` | External location (recommandé) ou storage credential | Créer une table externe sur ce chemin |
| `CREATE EXTERNAL VOLUME` | External location | Créer un volume externe |
| `CREATE MANAGED STORAGE` | External location | Utiliser ce chemin comme managed location d'un catalog ou d'un schema |
| `READ FILES` / `WRITE FILES` | External location | Lire / écrire **directement** des fichiers par chemin (`WRITE FILES` exige aussi `READ FILES`) |
| `BROWSE` | External location | Voir les métadonnées sans accès aux données |

### Recommandations et règles
- **Ne pas accorder `READ FILES` / `WRITE FILES` aux utilisateurs finaux** : « Don't grant general READ FILES or WRITE FILES permissions on external locations to end users. » Pour les fichiers non tabulaires, utiliser des **volumes**.
- Créer et utiliser des credentials / external locations : réservé aux personnes qui doivent créer des external locations / tables externes.
- **Ne jamais donner à une identité hors UC un accès direct** au stockage des tables ou volumes **managés** : cela contourne les contrôles, l'audit et le lineage, et peut corrompre les données.
- **Pas de chevauchement** : UC empêche le recouvrement de gouvernance. « Managed storage locations cannot overlap with external tables or external volumes. » Le managed storage du metastore ne peut pas chevaucher une external location.
- **Un répertoire par table externe** : « Use a unique directory for each table. »
- **Workspace binding** possible aussi pour les external locations, storage credentials et service credentials (limiter quels workspaces peuvent les utiliser).

## Managed storage locations (metastore / catalog / schema)
- **Définition** : emplacement cloud où UC range les fichiers des **tables et volumes managés**.
- **Trois niveaux** : metastore (optionnel), catalog, schema. **Le plus spécifique gagne** : schema → catalog → metastore.
- **Recommandation** : « Databricks recommends that you assign managed storage at the catalog level for logical data isolation. »
- **Contraintes** :
  - Le chemin doit être **contenu dans une external location** (pour catalog et schema).
  - Chaîne de 150 caractères max (schéma d'URI compris).
  - UC crée des sous-répertoires hachés sous `__unitystorage/catalogs/...` ou `__unitystorage/schemas/...` : chaque objet managé a un chemin unique. Une même managed location peut servir plusieurs catalogs/schemas.
  - Modifier la managed location **n'affecte que les nouveaux** tables et volumes managés ; les existants ne bougent pas.

```sql
-- Exige CREATE MANAGED STORAGE sur l'external location qui couvre le chemin
CREATE CATALOG prod MANAGED LOCATION 'abfss://prod@monstockage.dfs.core.windows.net/uc';
CREATE SCHEMA prod.finance MANAGED LOCATION 'abfss://fin@monstockage.dfs.core.windows.net/uc';

-- Changer après coup (DBR 18.1+ ou Databricks SQL ; propriétaire ou MANAGE
-- + CREATE MANAGED STORAGE sur l'external location cible)
ALTER CATALOG prod SET MANAGED LOCATION 'abfss://prod2@monstockage.dfs.core.windows.net/uc';
ALTER SCHEMA prod.finance SET MANAGED LOCATION 'abfss://fin2@monstockage.dfs.core.windows.net/uc';
```

| Niveau | Qui le définit | Quand l'utiliser |
|---|---|---|
| Metastore | Account admin | Optionnel, défaut global (absent sur les nouveaux metastores) |
| Catalog | Créateur du catalog avec `CREATE MANAGED STORAGE` | **Recommandé** : isolation par environnement / BU |
| Schema | Créateur du schema avec `CREATE MANAGED STORAGE` | Isolation plus fine (ex. données réglementées d'un domaine) |

## Liaison catalog-workspaces (workspace-catalog binding)
- **Défaut** : « all catalogs are accessible by default from any workspace attached to the same metastore ». Mode d'isolation `OPEN`.
- **Binding** : passer le catalog en `ISOLATED` puis l'assigner à une liste de workspaces. Depuis un workspace non lié, l'accès est **refusé, même avec des grants explicites**.
- **Lecture seule** : on peut lier un workspace en **read-only** (`BINDING_TYPE_READ_ONLY`) ; toutes les écritures depuis ce workspace vers le catalog sont bloquées. Usage typique : le workspace de dev lit le catalog `prod` sans pouvoir y écrire.
- **Effets** : information schema, lineage et Catalog Explorer ne montrent que les catalogs accessibles depuis le workspace courant. Les metastore admins et propriétaires voient leurs catalogs non liés **grisés**, sans accès aux enfants.
- **Qui** : metastore admin, propriétaire du catalog, ou `MANAGE` sur le catalog. Voir les bindings : `READ METADATA`.
- **Comment** :
  - Catalog Explorer → catalog → onglet **Workspaces** → décocher *All workspaces have access* → *Assign to workspaces* (option *read-only*).
  - CLI : `databricks catalogs update <catalog> --isolation-mode ISOLATED`, puis `databricks workspace-bindings update-bindings catalog <catalog>` (listes `add` / `remove`).
- **Workspace catalog** : lié à son seul workspace par défaut ; ses droits sont donnés au groupe workspace-local des admins. Si on le lie ailleurs, il faut accorder les droits à la main.
- **Autres objets liables** : external locations, storage credentials, service credentials.

## Catalog par défaut (approfondissement)
- **Définition** : catalog utilisé quand une requête ne précise pas le catalog (`SELECT * FROM sales.orders`).
- **Valeur initiale** : le **workspace catalog** pour certains workspaces activés automatiquement ; `hive_metastore` pour les autres (utile pour ne pas casser le code existant pendant une migration).
- **Changer au niveau workspace** (admin) : *Admin Settings → Advanced → Default catalog for the workspace*, puis redémarrer warehouses et clusters.
- **Ordre de priorité** pour une commande sans catalog :
  1. `USE CATALOG` de la session (ou paramètre JDBC) ;
  2. Spark config du cluster `spark.databricks.sql.initial.catalog.namespace` (indisponible sur SQL warehouse) ;
  3. catalog par défaut du workspace.
- **Exception** : la configuration d'un **pipeline Lakeflow** (Spark Declarative Pipelines) fixe son propre catalog par défaut, qui l'emporte sur celui du workspace.
- Les computes non compatibles UC utilisent `hive_metastore` par défaut.
- Vérifier : `SELECT current_catalog();`.

## Rôles d'administration

| Rôle | Portée | Points clés |
|---|---|---|
| **Account admin** | Tout le compte | Crée les metastores, les rattache aux workspaces, nomme les admins, active les tables système et OpenSharing ; devient metastore admin initial du metastore qu'il crée |
| **Metastore admin** | Un metastore, **optionnel** | Recommandé : un **groupe**. `CREATE CATALOG`, `CREATE EXTERNAL LOCATION`, `CREATE STORAGE CREDENTIAL`, `CREATE SHARE`… ; peut gérer les droits et la propriété de **tout** objet du metastore |
| **Workspace admin** | Un workspace | Workspaces créés après le 8 nov. 2023 : privilèges metastore par défaut (`CREATE CATALOG`, `CREATE EXTERNAL LOCATION`…) via un groupe système ; propriétaire du workspace catalog ; **ne peut pas** accorder de droits ni changer la propriété d'objets existants qu'il ne possède pas |

- Droits par défaut des utilisateurs sur le **workspace catalog** : `USE CATALOG` sur le catalog ; `USE SCHEMA`, `CREATE TABLE`, `CREATE VOLUME`, `CREATE MODEL`, `CREATE FUNCTION`, `CREATE MATERIALIZED VIEW` sur le schema `default`.

## Tableaux de comparaison / de décision

| Besoin | Où agir |
|---|---|
| Isoler prod / dev / test | Un **catalog** par environnement (+ managed storage par catalog, + binding) |
| Empêcher le workspace de dev d'écrire en prod | **Binding read-only** du catalog `prod` sur le workspace dev |
| Ranger les données managées d'un domaine dans un compte de stockage dédié | `MANAGED LOCATION` au niveau **schema** (ou catalog) |
| Donner accès à un chemin cloud pour des tables externes | External location + `CREATE EXTERNAL TABLE` |
| Lire des fichiers bruts non tabulaires | **Volume** + `READ VOLUME` (plutôt que `READ FILES`) |
| Interroger une base PostgreSQL sans copie | Connection + foreign catalog (Lakehouse Federation) |
| Partager des tables avec un partenaire | Share + recipient (OpenSharing) |

| Confusion fréquente | Correct |
|---|---|
| « Un metastore par workspace » | **Un par région**, partagé par les workspaces de la région |
| « Grant sur le metastore = accès à tout » | Pas d'héritage depuis le metastore (sauf `READ METADATA`) |
| « La storage credential suffit pour créer une table externe » | Il faut une **external location** couvrant le chemin + `CREATE EXTERNAL TABLE` |
| « Managed storage : le metastore gagne » | **Schema → catalog → metastore** : le plus spécifique gagne |
| « Un grant explicite ouvre l'accès depuis n'importe quel workspace » | Non si le catalog est lié à d'autres workspaces |

## Pièges d'examen
- Croire qu'il faut un metastore par workspace ou par environnement : **un par région** ; on isole avec des **catalogs**.
- Accorder un privilège sur le metastore en pensant qu'il descend aux tables : seul `READ METADATA` hérite.
- Oublier que l'héritage couvre les objets **futurs** : c'est l'argument pour accorder au niveau schema.
- Confondre storage credential (identité) et external location (identité + chemin) : les droits sur fichiers et tables externes se donnent sur l'**external location**.
- Accorder `READ FILES` à des analystes pour lire des fichiers : préférer un **volume** avec `READ VOLUME`.
- Penser que le managed storage du metastore est obligatoire : il est **optionnel** et absent des nouveaux metastores ; la recommandation est le niveau **catalog**.
- Croire qu'un `ALTER CATALOG ... SET MANAGED LOCATION` déplace les tables existantes : seules les **nouvelles** tables sont concernées.
- Utiliser un chemin de managed storage qui chevauche une table externe : interdit.
- Répondre « grant explicite » à un utilisateur qui ne voit pas un catalog depuis un autre workspace : vérifier le **binding**.
- Oublier qu'un pipeline Lakeflow a son propre catalog par défaut.

## Questions flash
1. Combien de metastores par région et par compte ?
<details><summary>Réponse</summary>

Un seul, partagé par tous les workspaces UC de la région.
</details>

2. Quelle est l'unité d'isolation des données recommandée par Databricks ?
<details><summary>Réponse</summary>

Le **catalog** (le metastore n'isole que par région).
</details>

3. Un grant `SELECT` sur un schema couvre-t-il une table créée la semaine prochaine ?
<details><summary>Réponse</summary>

Oui : l'héritage couvre les objets présents et futurs.
</details>

4. Quel privilège de metastore hérite vers les objets enfants ?
<details><summary>Réponse</summary>

`READ METADATA` uniquement.
</details>

5. Dans quel ordre le managed storage est-il résolu ?
<details><summary>Réponse</summary>

Schema, puis catalog, puis metastore (le plus spécifique gagne).
</details>

6. Quel privilège faut-il sur l'external location pour créer un catalog avec `MANAGED LOCATION` ?
<details><summary>Réponse</summary>

`CREATE MANAGED STORAGE`.
</details>

7. Qu'est-ce qu'une external location ?
<details><summary>Réponse</summary>

Un chemin de stockage cloud associé à une storage credential qui autorise l'accès à ce chemin.
</details>

8. Un utilisateur a `SELECT` sur `prod.sales.orders` mais l'accès est refusé depuis le workspace `dev`. Cause probable ?
<details><summary>Réponse</summary>

Le catalog `prod` est en mode `ISOLATED` et n'est pas lié au workspace `dev` (workspace-catalog binding).
</details>

9. Quelle est la priorité entre `USE CATALOG`, la Spark config du cluster et le catalog par défaut du workspace ?
<details><summary>Réponse</summary>

`USE CATALOG` (session) > `spark.databricks.sql.initial.catalog.namespace` (cluster) > défaut du workspace.
</details>

10. Le workspace admin peut-il accorder des droits sur une table qu'il ne possède pas, hors workspace catalog ?
<details><summary>Réponse</summary>

Non : il peut créer des objets, mais pas accorder de droits ni changer la propriété d'objets existants qu'il ne possède pas.
</details>

## Sources
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/best-practices
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/access-control/permissions-concepts
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/admin-privileges
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/
- https://docs.databricks.com/aws/en/connect/unity-catalog/cloud-storage/
- https://docs.databricks.com/aws/en/connect/unity-catalog/cloud-storage/managed-storage
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-location
- https://docs.databricks.com/aws/en/catalogs/binding
- https://docs.databricks.com/aws/en/catalogs/default
- https://docs.databricks.com/aws/en/volumes/managed-vs-external
