# 7. Governance and Security — 15 %
> Databricks DE Associate · [Programme](../README.md) · [Suivi](../suivi.md)

≈ 7 questions sur 45. Vérifié sur docs.databricks.com en décembre 2026.

## Fiches détaillées par sujet
- [Hiérarchie Unity Catalog](07-governance-security/01-hierarchie-uc.md) — metastore par région, catalog → schema → objets, héritage, external locations, managed storage, bindings, catalog par défaut
- [Tables et volumes managés vs externes](07-governance-security/02-managee-vs-externe.md) — DROP, UNDROP 7 jours, SET MANAGED / UNSET MANAGED 14 jours, volumes, Predictive Optimization
- [Privilèges (GRANT / REVOKE / DENY)](07-governance-security/03-privileges.md) — U-U-S, MANAGE vs ALL PRIVILEGES, propriété, principals, héritage, vues, DENY hors UC
- [Masques de colonnes et filtres de lignes](07-governance-security/04-masques-et-filtres.md) — SET ROW FILTER, SET MASK, is_account_group_member, limites, vues dynamiques
- [ABAC](07-governance-security/05-abac.md) — governed tags, CREATE POLICY clause par clause, TO / EXCEPT, DBR 16.4+, quotas, conflits
- [Audit, lineage, information schema et partage](07-governance-security/06-audit-et-lineage.md) — system.access.audit, tables de lineage, information_schema, OpenSharing

## Ce qu'il faut maîtriser

### 1. Hiérarchie Unity Catalog et securables
```
Metastore (1 par région et par compte, niveau compte)
└── Catalog                      ← managed storage recommandé ici
    └── Schema
        └── Table · View · Materialized view · Streaming table · Volume · Function · Model
Hors namespace (niveau metastore) :
  Storage credential → External location (chemin cloud)    ← accès au stockage
  Connection (Lakehouse Federation, Lakeflow Connect)      ← sources externes
  Share / Recipient / Provider (OpenSharing, ex-Delta Sharing)
```
- Nom à 3 niveaux : `catalog.schema.objet`. Les fichiers d'un volume : `/Volumes/<catalog>/<schema>/<volume>/<chemin>`.
- **Storage credential** = identité cloud (managed identity Azure, rôle IAM AWS). **External location** = credential + chemin. On accorde les droits de fichiers sur l'external location (`READ FILES`, `WRITE FILES`, `CREATE EXTERNAL TABLE`, `CREATE EXTERNAL VOLUME`, `CREATE MANAGED STORAGE`).
- Les privilèges **héritent vers le bas** : `GRANT SELECT ON SCHEMA` couvre toutes les tables et vues du schema, **présentes et futures**. L'héritage commence au **catalog** : un grant sur le metastore n'est pas hérité (sauf `READ METADATA`).
- **Workspace bindings** : on peut limiter un catalog (ou une external location) à certains workspaces. Par défaut, tous les workspaces rattachés au metastore y ont accès.

### 2. Tables managées vs externes
| | **Managée** | **Externe** |
|---|---|---|
| Emplacement | Managed storage résolu **schema → catalog → metastore** (le plus spécifique gagne) | `LOCATION` explicite, couvert par une **external location** |
| Formats | Delta (défaut) ou Iceberg | Delta, CSV, JSON, Avro, Parquet, ORC, Text |
| `DROP TABLE` | Métadonnées **et données** (fichiers supprimés après la période de récupération) | Métadonnées seulement : **les fichiers restent** |
| `UNDROP` | Oui, **7 jours** par défaut (réglable : 0 h ou 7 à 30 jours, au niveau catalog/schema) | Oui (ré-enregistre la table ; exige aussi `CREATE EXTERNAL TABLE`) |
| Predictive Optimization, liquid clustering auto | Oui, activés par défaut | Non |
| Accès par chemin | **Non** : toujours par le nom `catalog.schema.table` | Oui (outils externes) |
| Recommandé | **Oui, par défaut** | Données déjà en place, formats non Delta, lecture directe par des outils hors Databricks |

- **Metastore storage optionnel** : les nouveaux workspaces n'en ont pas. Databricks recommande un managed storage **au niveau catalog** (`CREATE CATALOG c MANAGED LOCATION '...'`, exige `CREATE MANAGED STORAGE` sur l'external location).
- Créer une table externe exige : `CREATE EXTERNAL TABLE` sur l'external location **+** `CREATE TABLE` sur le schema **+** `USE CATALOG` **+** `USE SCHEMA`.
- `DROP` d'une table (managée ou externe) : propriétaire ou `MANAGE`.

```sql
-- Managée
CREATE TABLE main.sales.orders (id BIGINT, amount DECIMAL(10,2), region STRING);
-- Externe
CREATE TABLE main.sales.orders_ext (id BIGINT, amount DECIMAL(10,2))
LOCATION 'abfss://lake@monstockage.dfs.core.windows.net/sales/orders';
-- Modifier
ALTER TABLE main.sales.orders ADD COLUMNS (country STRING);
ALTER TABLE main.sales.orders SET TBLPROPERTIES ('quality' = 'silver');
-- Type et emplacement
DESCRIBE EXTENDED main.sales.orders;        -- ligne Type : MANAGED / EXTERNAL
-- Supprimer / récupérer
DROP TABLE main.sales.orders;
SHOW TABLES DROPPED IN main.sales;          -- liste + table_id
UNDROP TABLE main.sales.orders;             -- ou UNDROP TABLE WITH ID '<uuid>'
```

#### Conversion externe → managée (`SET MANAGED`) et retour (`UNSET MANAGED`)
```sql
ALTER TABLE main.sales.orders_ext SET MANAGED;     -- externe → managée
ALTER TABLE main.sales.orders_ext UNSET MANAGED;   -- rollback, dans les 14 jours
```
| Point | Règle |
|---|---|
| Compute | **DBR 17.3 LTS+** ou **serverless** (conversion et rollback) |
| Droits | Propriétaire de la table ou `MANAGE` |
| Format | **Delta** uniquement |
| Pendant | Arrêter les `OPTIMIZE` en cours ; les **streams existants échouent** → les redémarrer |
| Données externes | Conservées **14 jours** pour permettre le rollback, puis supprimées (auto si Predictive Optimization, sinon `VACUUM` manuel) |
| Rollback | `UNSET MANAGED` : la table repointe sur l'emplacement externe ; **les écritures faites depuis la conversion sont conservées** ; données managées supprimées 7 jours après |
| Time travel | Commits entre conversion et rollback : **par version seulement**, pas par timestamp |
| Vérifier | `DESCRIBE EXTENDED` → Type |

- **Managée → externe** : aucune commande dédiée (`SET EXTERNAL` n'existe pas). Hors rollback de 14 jours, on **recrée** une table externe (`CREATE TABLE ... LOCATION ... AS SELECT`), puis on bascule les consommateurs.
- `RESTORE TABLE ... VERSION AS OF` restaure des **données**, jamais le type de table.
- Variante pour les **foreign tables** (Hive metastore fédéré, Glue) : `SET MANAGED MOVE | COPY`. `COPY` ne permet pas `UNSET MANAGED`.

#### Volumes managés vs externes
| | Managé | Externe |
|---|---|---|
| Création | `CREATE VOLUME main.raw.landing` | `CREATE EXTERNAL VOLUME main.raw.landing_ext LOCATION 'abfss://...'` |
| `DROP` | Fichiers supprimés (récupération 7 jours par défaut) | Fichiers conservés |
| Droits | `READ VOLUME`, `WRITE VOLUME` | idem |
- Un volume = fichiers **non tabulaires** (ou bruts avant ingestion). On ne peut **pas** enregistrer des fichiers d'un volume comme table UC.

### 3. Privilèges : GRANT / REVOKE (et DENY)
```sql
GRANT USE CATALOG ON CATALOG main TO `analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA main.sales TO `analysts`;          -- toutes les tables, y compris futures
GRANT SELECT ON TABLE main.sales.orders TO `bi-team`;                 -- backticks : tiret dans le nom
GRANT USE SCHEMA, SELECT, MODIFY ON SCHEMA main.sales
  TO `fab9e00e-ca35-11ec-9d64-0242ac120002`;                          -- service principal = application ID
GRANT CREATE TABLE ON SCHEMA main.sales TO `data_eng`;
GRANT READ VOLUME ON VOLUME main.raw.landing TO `data_eng`;
GRANT EXECUTE ON FUNCTION main.sec.mask_cc TO `data_eng`;
REVOKE SELECT ON TABLE main.sales.orders FROM `bi-team`;
ALTER TABLE main.sales.orders OWNER TO `data_eng`;                    -- transfert de propriété
SHOW GRANTS ON TABLE main.sales.orders;                               -- inclut les droits hérités
SHOW GRANTS `analysts` ON SCHEMA main.sales;                          -- filtré sur un principal
```

| Privilège | Sur | Permet |
|---|---|---|
| `USE CATALOG` / `USE SCHEMA` | Catalog / schema | **Traverser** jusqu'aux objets. Obligatoire, ne donne aucune lecture |
| `BROWSE` | Catalog (pour les objets de données) | Voir les **métadonnées** (Catalog Explorer, lineage) sans lire les données |
| `SELECT` | Table, vue, MV (ou schema/catalog par héritage) | Lire |
| `MODIFY` | Table | `INSERT`, `UPDATE`, `DELETE`, `MERGE`, `ALTER ... ADD COLUMN`, `OPTIMIZE`. Variantes fines `INSERT`/`UPDATE`/`DELETE` en Beta |
| `CREATE SCHEMA` / `CREATE TABLE` / `CREATE VOLUME` / `CREATE FUNCTION` | Catalog / schema | Créer des objets |
| `READ VOLUME` / `WRITE VOLUME` | Volume | Lire / écrire des fichiers |
| `EXECUTE` | Function, model | Appeler une UDF (aussi requis pour poser un masque ou un filtre) |
| `APPLY TAG` | Catalog, schema, table, volume… | Poser des tags sur l'objet |
| `MANAGE` | La plupart des objets | Gérer les droits, **transférer la propriété**, **supprimer**, sans être propriétaire. Hérité vers les enfants. **Ne donne pas** l'accès aux données (il faut s'accorder `SELECT`) |
| `ALL PRIVILEGES` | Tout | Tous les privilèges applicables, **sauf** `MANAGE`, `READ METADATA`, `EXTERNAL USE SCHEMA`, `EXTERNAL USE LOCATION`. Ce n'est pas la propriété |
| Owner | Un seul par objet | Tous les privilèges sur l'objet + les accorder. Transfert : `ALTER <type> <nom> OWNER TO <principal>` |

- **Lire une table = `USE CATALOG` + `USE SCHEMA` + `SELECT`**. Écrire = la même chose + `MODIFY`.
- **Bon niveau de la hiérarchie** : accorder au niveau le plus haut qui couvre **exactement** le besoin (schema pour « toutes les tables, y compris futures » ; table pour un objet isolé). Pas de `ALL PRIVILEGES` sur un catalog pour un besoin de lecture.
- **Principals** : utilisateur (email, en backticks), **groupe de compte**, **service principal (application ID, en backticks)**. Groupe spécial : `` `account users` `` (tous les utilisateurs du compte).
- **Groupes de workspace (workspace-local, dont `users`)** : legacy, **impossible de leur accorder des droits UC**. Toujours des groupes **de compte**.
- Les jobs de prod tournent sous un **service principal** ; on lui accorde des droits comme à un groupe.
- **`REVOKE` ne retire que ce qui a été accordé à ce principal, sur cet objet.** Un droit hérité du schema, ou reçu via un groupe, reste actif après un `REVOKE` au niveau table.
- **UI** : Catalog Explorer → objet → onglet **Permissions** → *Grant* / *Revoke* (même effet que le SQL).

#### Le cas DENY (au programme officiel, mais piège)
| Contexte | DENY ? |
|---|---|
| **Unity Catalog** | La commande SQL `DENY` **n'est pas supportée**. Modèle **additif** : on n'accorde pas, ou on `REVOKE`, ou on filtre / masque |
| **Hive metastore legacy** (`hive_metastore`, table ACLs) | `DENY privilege ON objet TO principal` existe, **prime sur tout GRANT** (explicite ou hérité), s'annule par `REVOKE` |
| **ABAC DENY policies** (UC, **Beta**) | `CREATE POLICY ... DENY MANAGE ACCESS CONTROL` : ne refuse **que** `MANAGE ACCESS CONTROL`, pas `SELECT` ni `MODIFY` |

Comment répondre à l'examen :
- Une option « DENY sur une colonne / une table » pour cacher des données UC → **fausse**. La bonne réponse est un **column mask**, un **row filter** ou **ne pas accorder**.
- « Retirer un accès » dans UC → `REVOKE`, au niveau où le droit a été accordé (ou retirer l'utilisateur du groupe).
- Une question explicitement sur `hive_metastore` → `DENY` l'emporte sur les `GRANT`.

### 4. Masquage de colonnes et filtres de lignes (niveau table)
```sql
-- Masque : seule la finance voit le numéro complet
CREATE FUNCTION main.sec.mask_cc(cc STRING) RETURNS STRING
RETURN CASE WHEN is_account_group_member('finance_team') THEN cc
            ELSE concat('****-', right(cc, 4)) END;
ALTER TABLE main.sales.payments ALTER COLUMN credit_card_number SET MASK main.sec.mask_cc;
-- Masque qui dépend d'une autre colonne
ALTER TABLE main.sales.payments ALTER COLUMN iban SET MASK main.sec.mask_iban USING COLUMNS (country);

-- Filtre de lignes : les admins voient tout, les autres seulement l'Europe
CREATE FUNCTION main.sec.eu_only(region STRING) RETURNS BOOLEAN
RETURN is_account_group_member('admins') OR region = 'EU';
ALTER TABLE main.sales.orders SET ROW FILTER main.sec.eu_only ON (region);

-- À la création
CREATE TABLE main.sales.t (region STRING, ssn STRING MASK main.sec.mask_ssn)
WITH ROW FILTER main.sec.eu_only ON (region);

-- Retirer (toujours AVANT de supprimer la fonction)
ALTER TABLE main.sales.orders DROP ROW FILTER;
ALTER TABLE main.sales.payments ALTER COLUMN credit_card_number DROP MASK;
```
- Filtre = UDF SQL qui renvoie **BOOLEAN** (ligne gardée si `TRUE`). Masque = UDF qui renvoie le **même type** que la colonne.
- **Un seul row filter par table** ; un masque par colonne.
- Droits pour poser : `EXECUTE` sur la fonction + `USE CATALOG`/`USE SCHEMA` + **propriétaire** de la table (ou `MANAGE` **et** `SELECT`).
- Limites : **pas sur une vue**, pas de time travel, pas de clone (shallow/deep). Compute : DBR 12.2 LTS+ ; dedicated 15.4 LTS+ (écritures 16.3+) ; serverless OK.
- Une seule table, des résultats différents selon l'utilisateur. **Pas de copies par groupe.**

| Fonction | Teste | À l'examen |
|---|---|---|
| `current_user()` / `session_user()` | L'email de l'utilisateur courant (`current_user` est un alias **déprécié** de `session_user`) | Filtre « chacun voit ses lignes » (`owner_email = session_user()`) |
| `is_account_group_member('g')` | Appartenance à un **groupe de compte** | **La bonne réponse** pour UC |
| `is_member('g')` | Groupe de workspace (local ou de compte assigné au workspace) | Legacy ; la doc recommande `is_account_group_member` |

#### Vues dynamiques (alternative historique)
```sql
CREATE VIEW main.sales.v_payments AS
SELECT id, region,
       CASE WHEN is_account_group_member('finance_team') THEN credit_card_number
            ELSE '****' END AS credit_card_number
FROM main.sales.payments
WHERE is_account_group_member('admins') OR region = 'EU';
GRANT SELECT ON TABLE main.sales.v_payments TO `analysts`;   -- PAS de SELECT sur la table source
```
- Utile pour exposer une **version transformée / curée** (ou partager). Défaut : les utilisateurs doivent passer par la vue ; un accès à la table source contourne tout.

### 5. ABAC (Attribute-Based Access Control)
- **Problème** : poser un masque table par table ne passe pas à l'échelle, et le propriétaire de la table peut l'enlever.
- **Solution** : des **governed tags** (définis au niveau compte, valeurs autorisées contrôlées) posés sur tables et colonnes + une **policy** créée **une fois** sur un catalog, un schema ou une table, qui s'applique à **tous les descendants tagués, y compris futurs**.
- **Statut fin 2026** : policies row filter / column mask et governed tags **GA depuis mai 2026**. En **Beta** : policies au niveau metastore, DENY policies, attributs d'identité. Les **GRANT policies** (privilèges accordés par tags, sur modèles et services IA, pas sur les tables) sont GA pour les modèles, model services et MCP services, Beta pour agent services et skills.

```sql
-- Tags (exige APPLY TAG sur l'objet + ASSIGN sur le governed tag)
ALTER TABLE prod.customers.people ALTER COLUMN ssn SET TAGS ('pii' = 'ssn');
ALTER TABLE prod.customers.people SET TAGS ('sensitivity' = 'high');

-- UDF : ssn_to_last_nr(ssn STRING, nr INT) RETURNS STRING RETURN right(ssn, nr)
CREATE POLICY mask_ssn
ON SCHEMA prod.customers
COMMENT 'Masque les SSN sauf 4 derniers chiffres'
COLUMN MASK ssn_to_last_nr
TO `us_analysts` EXCEPT `admins`
FOR TABLES
MATCH COLUMNS has_tag_value('pii', 'ssn') AS ssn
ON COLUMN ssn
USING COLUMNS (4);                 -- argument supplémentaire passé à l'UDF

-- UDF : non_eu_region(geo_region STRING) RETURNS BOOLEAN RETURN geo_region <> 'eu'
CREATE POLICY hide_eu_customers
ON SCHEMA prod.customers
ROW FILTER non_eu_region
TO `us_analysts`
FOR TABLES
WHEN has_tag_value('sensitivity', 'high')      -- quelles tables du scope
MATCH COLUMNS has_tag('geo_region') AS region  -- quelles colonnes
USING COLUMNS (region);

SHOW POLICIES ON SCHEMA prod.customers;            -- attachées directement
SHOW EFFECTIVE POLICIES ON TABLE prod.customers.people;  -- inclut celles héritées des parents
DROP POLICY mask_ssn ON SCHEMA prod.customers;
```
| Clause | Rôle |
|---|---|
| `ON CATALOG / SCHEMA / TABLE` | Scope (tous les descendants, vues comprises). `ON METASTORE` = Beta |
| `ROW FILTER f` / `COLUMN MASK f` | L'UDF à appliquer |
| `TO ... EXCEPT ...` | Principals visés / exemptés (≤ 20 par policy) |
| `FOR TABLES` | Obligatoire (couvre aussi les vues) |
| `WHEN cond` | Filtre les **tables** selon leurs tags (défaut `TRUE`) |
| `MATCH COLUMNS cond AS alias` | Repère les **colonnes** par tag (≤ 6 pour un filtre, ≤ 3 pour un masque) |
| `ON COLUMN alias` | Obligatoire pour un masque |
| `USING COLUMNS (...)` | Arguments de l'UDF (colonnes ou constantes) |
- `has_tag('k')` = la clé existe ; `has_tag_value('k','v')` = paire clé/valeur. Combinables avec `AND`, `OR`, `NOT`.
- **Droits** : `MANAGE` sur l'objet (ou propriétaire) + `EXECUTE` sur l'UDF. Voir les policies : `MANAGE` ou `READ METADATA`.
- **Compute** : serverless, ou standard / dedicated en **DBR 16.4+**. Les runtimes plus anciens **ne peuvent pas lire** une table protégée par ABAC (contournement : mettre le principal du job dans `EXCEPT`).
- **Tags non gouvernés** ignorés : une policy n'utilise que des **governed tags**.
- **Conflit** : deux filtres (ou deux masques) **différents** pour un même utilisateur/table/colonne → **erreur, accès bloqué**.
- Pipelines (MV, streaming tables) : si l'identité du pipeline est visée, les données stockées sont masquées → la mettre dans `EXCEPT`.
- Recommandation : attacher la policy **au niveau le plus haut** possible.

| | Masque / filtre **table** | **ABAC** |
|---|---|---|
| Scope | Une table | Catalog / schema / table + descendants |
| Ciblage | Colonnes nommées | Colonnes **taguées** (dynamique) |
| Qui gère | Propriétaire de la table | Propriétaire du catalog/schema ; **le propriétaire de la table ne peut pas l'enlever** |
| Quand | Logique propre à une table | « Centralement », « toutes les colonnes PII », « tables futures » |

### 6. Lineage, audit, partage (bref)
- **Lineage** : capturé automatiquement pour les requêtes UC, au niveau table **et colonne** ; onglet *Lineage* de Catalog Explorer ; tables système `system.access.table_lineage` et `system.access.column_lineage`.
- **Audit** : `system.access.audit` (qui a fait quoi, quand) ; livraison des logs d'audit en JSON vers un stockage.
- **Information schema** : `<catalog>.information_schema` (tables, colonnes, privilèges).
- **OpenSharing** (nouveau nom de **Delta Sharing** depuis juin 2026) : partager des tables sans copie via share → recipient. Une table avec policy ABAC ne se partage que si le propriétaire du share est dans `EXCEPT`.

## Mind map
```mermaid
mindmap
  root((Gouvernance UC))
    Hierarchie
      Metastore par region
      Catalog puis Schema
      Table vue volume fonction
      Heritage vers le bas
      External location
    Managee vs externe
      DROP managee efface donnees
      DROP externe garde fichiers
      UNDROP 7 jours
      SET MANAGED DBR 17.3
      UNSET MANAGED 14 jours
    Privileges
      USE CATALOG USE SCHEMA SELECT
      MODIFY pour ecrire
      MANAGE hors ALL PRIVILEGES
      Groupes de compte
      Service principal application ID
      DENY hors UC
    Masques et filtres
      SET ROW FILTER
      ALTER COLUMN SET MASK
      is account group member
      Vues dynamiques
    ABAC
      Governed tags
      CREATE POLICY
      MATCH COLUMNS has tag
      TO et EXCEPT
      DBR 16.4 ou serverless
    Audit et lineage
      system access audit
      Lineage table et colonne
```

## Cheat codes
- **« U-U-S » = USE CATALOG, USE SCHEMA, SELECT** : les 3 clés pour lire une table. Sans les deux USE, le `SELECT` seul ne sert à rien.
- **« Managée = Mort des données ; Externe = Encore là ».** Ce qu'un `DROP` laisse derrière lui.
- **« SET pour y aller, UNSET pour revenir, 14 jours ».** Externe → managée, puis rollback (17.3 LTS+ ou serverless).
- **« 7 pour UNDROP, 14 pour UNSET ».**
- **« Pas de SET EXTERNAL ».** Managée → externe = recréer (CTAS + `LOCATION`).
- **« S-C-M » = Schema, Catalog, Metastore** : l'ordre de résolution du managed storage (le plus proche gagne).
- **« Voir mais masqué → MASK. Ne pas voir la ligne → ROW FILTER ».**
- **« Groupe dans la fonction → is_account_group_member ».** `is_member` = legacy workspace.
- **« UC ne dit jamais DENY ».** Droits additifs : pour restreindre, ne pas accorder, REVOKE, filtre ou masque. DENY = `hive_metastore` seulement.
- **« REVOKE vise la cible exacte ».** Un droit hérité du schema ou d'un groupe survit à un REVOKE sur la table.
- **« MANAGE gère, ne lit pas ».** Et `ALL PRIVILEGES` n'inclut pas `MANAGE`.
- **« Tag + Policy = ABAC ».** « Centralement », « toutes les colonnes PII », « à l'échelle », « tables futures » → ABAC.
- **« WHEN choisit les tables, MATCH choisit les colonnes ».**
- **« ABAC = 16.4 ».** Plus vieux runtime = accès bloqué.
- **« Service principal = ID d'application ».** C'est l'identité d'un job, et son identifiant dans un `GRANT`.

## Pièges d'examen
- Répondre `DENY` sur une colonne pour cacher une donnée : non supporté dans UC → **column mask**.
- Créer une table par groupe avec des valeurs expurgées : duplication et dérive.
- Activer des rôles IAM du cloud « sur une colonne » : le contrôle fin, c'est UC.
- Annuler une conversion avec `RESTORE ... VERSION AS OF` ou un inexistant `SET EXTERNAL` → **`UNSET MANAGED`**, dans les 14 jours.
- Croire que `DROP` d'une table externe supprime les fichiers (ou qu'un `DROP` de table managée est irréversible : `UNDROP` 7 jours).
- Accorder `SELECT` sur la table en oubliant `USE CATALOG` et `USE SCHEMA`.
- Accorder `ALL PRIVILEGES` sur le catalog pour un simple besoin de lecture (pas le moindre privilège).
- Accorder les droits à des utilisateurs nominatifs, ou au groupe workspace `users`, plutôt qu'à des **groupes de compte**.
- Référencer un service principal par son nom d'affichage au lieu de son **application ID**.
- Faire `REVOKE` sur une table alors que le droit vient du schema : l'utilisateur lit toujours.
- Accorder `SELECT` table par table quand le besoin dit « tables futures » → au niveau **schema**.
- Poser un row filter / masque **sur une vue** : impossible ; sur la table de base, ou vue dynamique.
- Supprimer la fonction de masque avant le `DROP MASK` : la table devient inaccessible.
- Utiliser `is_member()` alors que le groupe est un groupe de compte.
- Confondre ABAC (policy centrale par tags) et un masque posé table par table.
- Policy ABAC avec un tag **non gouverné** : ignorée.
- Un job en DBR 15.4 échoue sur une table ABAC : runtime trop ancien (16.4+ ou serverless).
- Penser que les policies ABAC DENY peuvent refuser `SELECT` : seulement `MANAGE ACCESS CONTROL` (Beta).

## Lab guidé
**Durée : 60 min.** Prérequis :
- **Workspace payant** (Azure Databricks Premium, ou équivalent AWS/GCP) avec Unity Catalog, une **storage credential** et une **external location** créées par un admin (ex. `abfss://lab@<compte>.dfs.core.windows.net/`), et le droit `CREATE EXTERNAL TABLE` dessus.
- Compute : **SQL warehouse serverless** ou cluster **DBR 17.3 LTS+** (requis pour `SET MANAGED` ; couvre aussi le 16.4+ d'ABAC).
- **Free Edition** : faire les étapes 1, 2, 4, 5, 6, 8 (tables managées, droits, filtres et masques). Pas d'external location sur ton propre stockage → sauter 3 et 7. ABAC (étape 9) : possible seulement si l'UI *Governed tags* est disponible (à vérifier sur ton workspace).
- Remplace `<moi>` par ton email et `<ext>` par le chemin de ton external location.

**1. Catalog et schema (3 min)**
```sql
CREATE CATALOG IF NOT EXISTS lab_gov;          -- Free Edition : si refusé, utilise le catalog workspace
CREATE SCHEMA IF NOT EXISTS lab_gov.sales;
USE CATALOG lab_gov; USE SCHEMA sales;
```

**2. Table managée (5 min)**
```sql
CREATE TABLE customers (id INT, name STRING, email STRING, region STRING, card STRING);
INSERT INTO customers VALUES
 (1,'Ana','ana@x.com','EU','4111-1111-1111-1234'),
 (2,'Bob','bob@x.com','US','5500-0000-0000-9876'),
 (3,'Chen','chen@x.com','EU','3400-0000-0000-5555');
DESCRIBE EXTENDED customers;
```
✅ Attendu : `Type = MANAGED`, `Location` sous le managed storage du catalog (ou du metastore).

**3. Table externe (5 min, workspace payant)**
```sql
CREATE TABLE orders_ext (order_id INT, customer_id INT, amount DECIMAL(10,2))
LOCATION '<ext>/lab_gov/orders_ext';
INSERT INTO orders_ext VALUES (100,1,50.00),(101,2,75.50);
DESCRIBE EXTENDED orders_ext;
```
✅ Attendu : `Type = EXTERNAL`, `Location = <ext>/lab_gov/orders_ext`. Dans le portail cloud, un dossier `_delta_log` est apparu.

**4. DROP / UNDROP (4 min)**
```sql
DROP TABLE customers;
SHOW TABLES DROPPED IN lab_gov.sales;
UNDROP TABLE lab_gov.sales.customers;
SELECT count(*) FROM customers;
```
✅ Attendu : la table réapparaît avec ses 3 lignes (fenêtre de 7 jours).

**5. GRANT / REVOKE / SHOW GRANTS (10 min)**
Dans *Settings → Identity and access → Groups*, crée le groupe de compte `lab_analysts` (ajoute un collègue ou un service principal de test).
```sql
GRANT USE CATALOG ON CATALOG lab_gov TO `lab_analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA lab_gov.sales TO `lab_analysts`;
SHOW GRANTS ON TABLE lab_gov.sales.customers;
```
✅ Attendu : `lab_analysts` a `SELECT` sur la table **alors qu'aucun GRANT n'a été fait sur elle** (objectType = SCHEMA : héritage).
```sql
REVOKE SELECT ON TABLE lab_gov.sales.customers FROM `lab_analysts`;
SHOW GRANTS `lab_analysts` ON TABLE lab_gov.sales.customers;
```
✅ Attendu : le `SELECT` hérité est **toujours là** (rien n'avait été accordé au niveau table).
```sql
REVOKE SELECT ON SCHEMA lab_gov.sales FROM `lab_analysts`;
GRANT SELECT ON TABLE lab_gov.sales.customers TO `lab_analysts`;
SHOW GRANTS `lab_analysts` ON SCHEMA lab_gov.sales;
```
✅ Attendu : il ne reste que `USE SCHEMA` sur le schema ; le `SELECT` est maintenant au niveau table. Si le collègue crée une nouvelle table, `lab_analysts` ne la voit pas.

**6. Même chose dans l'UI (3 min)**
Catalog Explorer → `lab_gov.sales.customers` → onglet **Permissions** → *Grant* → `lab_analysts` → `MODIFY` → puis *Revoke*. Vérifie avec `SHOW GRANTS`.

**7. Conversion externe → managée, puis rollback (10 min, workspace payant)**
```sql
ALTER TABLE orders_ext SET MANAGED;
DESCRIBE EXTENDED orders_ext;
```
✅ Attendu : `Type = MANAGED`, `Location` sous le managed storage. Les fichiers de `<ext>/lab_gov/orders_ext` sont **toujours là** (gardés 14 jours).
```sql
INSERT INTO orders_ext VALUES (102,3,20.00);
DESCRIBE HISTORY orders_ext;
ALTER TABLE orders_ext UNSET MANAGED;
DESCRIBE EXTENDED orders_ext;
SELECT * FROM orders_ext ORDER BY order_id;
```
✅ Attendu : `Type = EXTERNAL`, retour au chemin d'origine, et la ligne 102 écrite **après** la conversion est conservée.

**8. Row filter + column mask (12 min)**
Crée le groupe de compte `lab_finance` et **ajoute-toi dedans**.
```sql
CREATE FUNCTION lab_gov.sales.mask_card(card STRING) RETURNS STRING
RETURN CASE WHEN is_account_group_member('lab_finance') THEN card
            ELSE concat('****-****-****-', right(card, 4)) END;
CREATE FUNCTION lab_gov.sales.eu_or_finance(region STRING) RETURNS BOOLEAN
RETURN is_account_group_member('lab_finance') OR region = 'EU';

ALTER TABLE customers ALTER COLUMN card SET MASK lab_gov.sales.mask_card;
ALTER TABLE customers SET ROW FILTER lab_gov.sales.eu_or_finance ON (region);
SELECT * FROM customers;
```
✅ Attendu (membre) : 3 lignes, numéros complets.
Retire-toi de `lab_finance`, attends 1 à 2 minutes, relance le `SELECT`.
✅ Attendu (non-membre) : 2 lignes (EU seulement), cartes en `****-****-****-1234`. Essaie `SELECT * FROM customers VERSION AS OF 0` : refusé (pas de time travel avec filtre/masque).
```sql
ALTER TABLE customers DROP ROW FILTER;
ALTER TABLE customers ALTER COLUMN card DROP MASK;     -- avant toute suppression de fonction
```

**9. ABAC avec un governed tag (8 min)**
Prérequis : droit de créer un governed tag (admin de compte ou permission sur les governed tags), `MANAGE` sur le schema, serverless ou DBR 16.4+.
1. *Catalog → Govern → Governed tags* → créer `lab_pii` avec la valeur autorisée `email`.
2. Taguer la colonne et créer la policy :
```sql
ALTER TABLE customers ALTER COLUMN email SET TAGS ('lab_pii' = 'email');
CREATE FUNCTION lab_gov.sales.mask_email(e STRING) RETURNS STRING
RETURN concat('***@', split_part(e, '@', 2));

CREATE POLICY lab_mask_email
ON SCHEMA lab_gov.sales
COLUMN MASK lab_gov.sales.mask_email
TO `account users` EXCEPT `lab_finance`
FOR TABLES
MATCH COLUMNS has_tag_value('lab_pii', 'email') AS em
ON COLUMN em;

SELECT name, email FROM customers;
SHOW POLICIES ON SCHEMA lab_gov.sales;
```
✅ Attendu : hors `lab_finance`, emails en `***@x.com`. Crée une 2ᵉ table avec une colonne taguée `lab_pii = email` : elle est masquée **sans nouvelle policy**. Essaie `ALTER TABLE customers ALTER COLUMN email DROP MASK` : la policy reste (elle n'est pas posée sur la table).

**10. Nettoyage (2 min)**
```sql
DROP POLICY lab_mask_email ON SCHEMA lab_gov.sales;
DROP CATALOG lab_gov CASCADE;     -- les fichiers de orders_ext restent dans <ext> : à supprimer à la main
```

## Questions d'entraînement

**Q1.** *(Objectif : managed vs external tables)*
A data engineer must register 2 TB of Parquet files that an external Spark cluster outside Databricks also reads directly by path. Dropping the table in Unity Catalog must never delete the files. What should the engineer create?
- A. A managed table created with `CREATE TABLE ... AS SELECT` from the Parquet files
- B. An external table with a `LOCATION` covered by a Unity Catalog external location
- C. A managed volume, then register the Parquet files of the volume as a table
- D. A view over `read_files()` on the cloud path

<details><summary>Réponse</summary>

**B.** Une table externe garde les fichiers à leur emplacement, reste lisible par chemin par l'outil externe, et un `DROP` ne supprime que les métadonnées.
- A : une table managée est copiée dans le stockage managé ; pas d'accès par chemin, et un `DROP` supprime les données.
- C : on ne peut pas enregistrer les fichiers d'un volume comme table UC.
- D : une vue n'est pas une table gouvernée sur ces fichiers ; elle relit tout à chaque requête et ne répond pas au besoin d'enregistrement.
</details>

**Q2.** *(Objectif : managed vs external tables)*
Yesterday, a data engineer accidentally ran `DROP TABLE prod.sales.orders` on a Unity Catalog managed table. No retention settings were changed. How can the table be recovered with the least effort?
- A. `RESTORE TABLE prod.sales.orders TO VERSION AS OF 42`
- B. `UNDROP TABLE prod.sales.orders`
- C. `ALTER TABLE prod.sales.orders UNSET MANAGED`
- D. Recreate the table with `LOCATION` pointing to the old managed storage path

<details><summary>Réponse</summary>

**B.** `UNDROP` récupère une table UC supprimée pendant la période de récupération (7 jours par défaut).
- A : `RESTORE` agit sur une table **existante** ; la table n'existe plus.
- C : `UNSET MANAGED` annule une conversion externe → managée ; aucun rapport.
- D : l'accès par chemin au stockage managé n'est pas supporté, et c'est une manipulation risquée.
</details>

**Q3.** *(Objectif : managed vs external tables — conversion)*
Twenty days ago, a team ran `ALTER TABLE main.fin.ledger SET MANAGED` on an external table. An external reporting tool now requires the table to be external again at its original path. What is the correct approach?
- A. Run `ALTER TABLE main.fin.ledger UNSET MANAGED`
- B. Run `ALTER TABLE main.fin.ledger SET EXTERNAL LOCATION '<path>'`
- C. Create a new external table at the target path with `CREATE TABLE ... LOCATION ... AS SELECT` from the managed table, then repoint consumers
- D. Run `RESTORE TABLE main.fin.ledger TO VERSION AS OF` the version before the conversion

<details><summary>Réponse</summary>

**C.** Le rollback `UNSET MANAGED` n'est possible que **dans les 14 jours** ; les fichiers externes d'origine ont ensuite été supprimés. Il faut recréer une table externe.
- A : correct dans les 14 jours, plus après 20 jours.
- B : `SET EXTERNAL` n'existe pas.
- D : `RESTORE` restaure des données, pas le type de table.
</details>

**Q4.** *(Objectif : access controls)*
The group `analysts` was granted `SELECT` on `main.sales.orders`. Queries fail with a `PERMISSION_DENIED` error. Following least privilege, what should be granted?
- A. `ALL PRIVILEGES` on catalog `main`
- B. `USE CATALOG` on `main` and `USE SCHEMA` on `main.sales`
- C. `BROWSE` on catalog `main`
- D. Ownership of `main.sales.orders` to `analysts`

<details><summary>Réponse</summary>

**B.** Lire une table exige `USE CATALOG` + `USE SCHEMA` + `SELECT`. Seuls les deux `USE` manquent.
- A : beaucoup trop large (création, modification de tous les objets du catalog).
- C : `BROWSE` montre les métadonnées, pas les données, et ne remplace pas les `USE`.
- D : la propriété donne tous les droits sur la table, bien au-delà de la lecture.
</details>

**Q5.** *(Objectif : access controls — principals and level)*
A production Lakeflow job runs as a service principal. It must insert into all current **and future** tables in schema `prod.silver`, and nothing else. Which grants are correct?
- A. `GRANT MODIFY` on each existing table of `prod.silver` to the service principal's display name
- B. `GRANT USE CATALOG ON CATALOG prod` and `GRANT USE SCHEMA, SELECT, MODIFY ON SCHEMA prod.silver` to the service principal's application ID
- C. `GRANT ALL PRIVILEGES ON CATALOG prod` to the workspace group `users`
- D. `GRANT MODIFY ON SCHEMA prod.silver` to the service principal's application ID

<details><summary>Réponse</summary>

**B.** Un grant au niveau schema hérite vers les tables présentes et futures ; un service principal se désigne par son application ID ; il faut les deux `USE` (et `SELECT` pour un `MERGE`/lecture).
- A : ne couvre pas les tables futures, et un service principal ne se référence pas par son nom d'affichage.
- C : trop large, et le groupe workspace `users` ne peut pas recevoir de droits UC.
- D : sans `USE CATALOG` ni `USE SCHEMA`, le job ne peut pas atteindre les tables.
</details>

**Q6.** *(Objectif : access controls — DENY)*
In Unity Catalog, group `analysts` has `USE SCHEMA` and `SELECT` on schema `hr`. Security now requires that one member, Alice, can no longer read `hr.salaries`, while still reading the other `hr` tables. What should the data engineer do?
- A. `DENY SELECT ON TABLE hr.salaries TO alice@corp.com`
- B. `REVOKE SELECT ON TABLE hr.salaries FROM alice@corp.com`
- C. Remove Alice from `analysts` and grant her (or a new group) `SELECT` only on the other `hr` tables
- D. Create an ABAC DENY policy that denies `SELECT` on `hr.salaries` to Alice

<details><summary>Réponse</summary>

**C.** UC est additif : pour retirer un droit hérité via un groupe, on revoit la structure des grants (retirer du groupe, accorder au niveau table).
- A : `DENY` n'est pas supporté par Unity Catalog (Hive metastore seulement).
- B : rien n'a été accordé à Alice sur la table ; elle garde le `SELECT` hérité du schema via son groupe.
- D : les policies ABAC DENY (Beta) ne refusent que `MANAGE ACCESS CONTROL`, pas `SELECT`.
</details>

**Q7.** *(Objectif : row-level security and column masking)*
A single `sales` table must return only `region = 'EU'` rows to everyone, except members of the account group `managers`, who see all rows. Which solution meets this?
- A. `ALTER TABLE sales ALTER COLUMN region SET MASK` with a function that returns NULL for non-EU regions
- B. A SQL UDF returning `is_account_group_member('managers') OR region = 'EU'`, applied with `ALTER TABLE sales SET ROW FILTER ... ON (region)`
- C. ``GRANT SELECT ON TABLE sales TO `account users` WHERE region = 'EU'``
- D. Create one table per region and grant each to the matching group

<details><summary>Réponse</summary>

**B.** Un row filter (UDF booléenne) masque des **lignes** selon l'appartenance à un groupe de compte, sur une table unique.
- A : un masque change la **valeur** d'une colonne ; les lignes restent visibles.
- C : `GRANT` n'accepte pas de clause `WHERE`.
- D : duplication des données et dérive ; à éviter.
</details>

**Q8.** *(Objectif : row-level security and column masking)*
A data engineer tries to run `ALTER TABLE ... ALTER COLUMN ssn SET MASK` on `v_customers`, which is a view. The statement fails. What is the best fix?
- A. Grant `MANAGE` on the view to the engineer
- B. Apply the mask on the base table, or implement the masking logic inside a dynamic view
- C. Upgrade to Databricks Runtime 12.2 LTS
- D. Use `is_member()` instead of `is_account_group_member()` in the mask function

<details><summary>Réponse</summary>

**B.** Les row filters et column masks ne s'appliquent **pas aux vues** : on les pose sur la table de base, ou on écrit la logique (`CASE WHEN is_account_group_member(...)`) dans une vue dynamique.
- A : ce n'est pas une question de droits.
- C : 12.2 LTS est le minimum pour les filtres et masques, mais ne lève pas la limite sur les vues.
- D : la fonction utilisée dans l'UDF n'est pas la cause ; et `is_member` est legacy.
</details>

**Q9.** *(Objectif : ABAC policies)*
A governance team must mask every column containing email addresses across ~300 tables in catalog `prod`, including tables created in the future. Table owners must not be able to remove the masking. What should they implement?
- A. Apply `ALTER COLUMN ... SET MASK` on every email column, scheduled by a Lakeflow job
- B. Tag email columns with the governed tag `pii = email` and create a `COLUMN MASK` policy on catalog `prod` with `MATCH COLUMNS has_tag_value('pii', 'email')`
- C. Create a dynamic view for each table and revoke `SELECT` on the base tables
- D. Add a free-form (ungoverned) tag `pii = email` and create the same ABAC policy

<details><summary>Réponse</summary>

**B.** ABAC : une policy unique au niveau catalog, ciblant les colonnes par governed tag, s'applique aux tables futures et ne peut pas être retirée par les propriétaires de table.
- A : ne passe pas à l'échelle, rate les tables entre deux runs, et le propriétaire peut faire `DROP MASK`.
- C : 300 vues à maintenir, et les tables futures ne sont pas couvertes.
- D : les policies ABAC n'utilisent que des **governed tags** ; un tag libre est ignoré.
</details>

**Q10.** *(Objectif : ABAC policies)*
After a column mask policy was attached to schema `prod.crm`, a nightly job running on a dedicated cluster with Databricks Runtime 15.4 LTS fails when reading `prod.crm.contacts`. Interactive users on serverless SQL warehouses have no issue. What is the most likely cause and fix?
- A. The job's service principal lacks `EXECUTE` on the mask function; grant it
- B. Runtimes earlier than 16.4 cannot access ABAC-secured tables; move the job to DBR 16.4+ or serverless (or exempt its principal with `EXCEPT`)
- C. The policy should be attached at the table level instead of the schema level
- D. The table must be converted to external for ABAC to work on dedicated compute

<details><summary>Réponse</summary>

**B.** Le compute standard ou dedicated sous DBR 16.4 ne peut pas lire une table protégée par ABAC. Il faut serverless ou 16.4+, ou exempter le principal avec `EXCEPT`.
- A : l'`EXECUTE` sur l'UDF est requis pour **créer** la policy, pas pour lire la table.
- C : le niveau d'attachement ne change rien au runtime ; Databricks recommande même le niveau le plus haut.
- D : ABAC ne dépend pas du type managé / externe.
</details>

## Auto-test
1. Seul le groupe `finance_team` doit voir le numéro de carte complet, tous les autres une version masquée. Quelle solution ?
<details><summary>Réponse</summary>

Une fonction de masque avec `is_account_group_member('finance_team')`, appliquée par `ALTER TABLE ... ALTER COLUMN ... SET MASK`.
</details>

2. Une table externe vient d'être convertie en managée, et on veut revenir en arrière. Quelle commande, quel compute, et quelle limite ?
<details><summary>Réponse</summary>

`ALTER TABLE ... UNSET MANAGED`, sur serverless ou DBR 17.3 LTS+, dans les 14 jours suivant la conversion. Les écritures faites entre-temps sont conservées.
</details>

3. Quels privilèges minimum faut-il pour qu'un groupe puisse lire `main.sales.orders` ?
<details><summary>Réponse</summary>

`USE CATALOG` sur `main`, `USE SCHEMA` sur `main.sales`, et `SELECT` sur la table (ou sur le schema pour couvrir aussi les tables futures).
</details>

4. On exécute `DROP TABLE` sur une table externe. Que deviennent les fichiers ?
<details><summary>Réponse</summary>

Ils restent dans l'emplacement externe : seules les métadonnées UC sont supprimées.
</details>

5. Il faut masquer toutes les colonnes taguées `pii = email` dans 300 tables d'un catalog, y compris les tables futures. Quelle approche ?
<details><summary>Réponse</summary>

Une policy **ABAC** (`CREATE POLICY ... COLUMN MASK ... FOR TABLES MATCH COLUMNS has_tag_value('pii','email') AS c ON COLUMN c`) au niveau du catalog, avec un **governed tag** sur les colonnes ; compute serverless ou DBR 16.4+.
</details>

## Sources
- https://docs.databricks.com/aws/en/tables/convert-external-managed
- https://docs.databricks.com/aws/en/tables/convert-to-managed-rollback
- https://docs.databricks.com/aws/en/tables/managed
- https://docs.databricks.com/aws/en/tables/external
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-undrop-table
- https://docs.databricks.com/aws/en/connect/unity-catalog/cloud-storage/managed-storage
- https://docs.databricks.com/aws/en/volumes/managed-vs-external
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/ownership
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/access-control/fine-grained-dml-privileges
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-principal
- https://docs.databricks.com/aws/en/sql/language-manual/security-show-grant
- https://docs.databricks.com/aws/en/sql/language-manual/security-deny
- https://docs.databricks.com/aws/en/admin/users-groups/groups
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks/
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks/manually-apply
- https://docs.databricks.com/aws/en/sql/language-manual/functions/is_member
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/policies
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/requirements
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/abac-vs-rls-cm
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/deny-policies
- https://docs.databricks.com/aws/en/admin/governed-tags/manage-permissions
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-aux-show-policies
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-drop-policy
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations
- https://www.databricks.com/blog/abac-row-filtering-and-column-masking-policies-governed-tags-and-data-classification-are-now
- https://www.databricks.com/blog/delta-sharing-opensharing-what-changed-whats-next
