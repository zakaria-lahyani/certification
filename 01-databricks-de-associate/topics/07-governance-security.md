# 7. Governance and Security — 15 %
> Databricks DE Associate · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-07)

≈ 7 questions sur 45. Faits contrôlés sur docs.databricks.com en décembre 2026 ; les rares détails que la doc ne tranche pas sont isolés dans la section « Points non confirmés » des fiches détaillées (aucun n'est utile pour répondre à l'examen).

## Le principe
- **En une phrase :** Unity Catalog range chaque donnée sous `catalog.schema.objet` ; les GRANT sont additifs et hérités vers le bas, il n'existe pas de DENY : ce qui n'est pas accordé est refusé ; filtres et masques réduisent ensuite ce qu'on voit.
- **L'image à retenir :** un immeuble de bureaux où chaque porte est fermée par défaut. Ton badge doit ouvrir le bâtiment (`USE CATALOG`), puis l'étage (`USE SCHEMA`), puis le bureau (`SELECT`) ; une clé d'étage ouvre tous ses bureaux, même ceux construits demain (héritage). Il n'existe pas de badge « interdit » : pour retirer un accès, on reprend la clé (`REVOKE`). Une fois dans le bureau, certains dossiers ont des pages retirées (row filter) ou des mots floutés (column mask).
- **La question à se poser à l'examen :** l'énoncé parle-t-il de **fichiers** (managée ou externe), d'**accès à un objet** (quel GRANT, à quel niveau), de **lignes ou valeurs à cacher** (filtre, masque) ou d'**échelle par tags** (ABAC) ?

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| « Les fichiers doivent rester après un DROP », « lus aussi par un outil externe par chemin », CSV/JSON/Parquet à enregistrer tels quels | **Table externe** (`LOCATION` sous une external location) |
| Nouvelle table lue seulement dans Databricks, optimisation automatique | **Table managée** (le défaut recommandé) |
| Table supprimée hier par erreur | **`UNDROP TABLE`** (7 jours par défaut) ; pas `RESTORE` |
| Externe → managée / annuler la conversion / managée → externe | **`SET MANAGED`** / **`UNSET MANAGED`** sous 14 jours / **recréer** (CTAS + `LOCATION`) |
| `PERMISSION_DENIED` alors que le groupe a `SELECT` | Il manque **`USE CATALOG` + `USE SCHEMA`** |
| « Toutes les tables, y compris futures » | GRANT **au niveau schema** |
| Une option propose `DENY` dans Unity Catalog | **Fausse** : ne pas accorder, `REVOKE`, row filter ou column mask |
| Le droit vient du schema ou d'un groupe | `REVOKE` sur la table est sans effet : sortir du groupe, déplacer le grant |
| Cacher des **lignes** selon le groupe | **Row filter** (UDF qui renvoie `BOOLEAN`) |
| Montrer la colonne mais **masquée** | **Column mask** (`ALTER COLUMN ... SET MASK`) |
| Protéger une **vue**, ou exposer une version transformée de plusieurs tables | Masque/filtre sur la **table de base**, ou **vue dynamique** |
| « Centralement », « des centaines de tables », « tables futures », « le propriétaire ne doit pas pouvoir retirer » | **ABAC** : governed tags + `CREATE POLICY` |
| « Qui a fait quoi, quand » / « d'où viennent les données » | `system.access.audit` / **lineage** |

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
- Nom à 3 niveaux : `catalog.schema.objet` ; fichiers d'un volume : `/Volumes/<catalog>/<schema>/<volume>/<chemin>`.
- **Storage credential** = identité cloud ; **external location** = credential + chemin. Les droits sur fichiers et tables externes se donnent sur l'external location (`READ FILES`, `CREATE EXTERNAL TABLE`, `CREATE MANAGED STORAGE`…).
- Les privilèges **héritent vers le bas**, objets **présents et futurs**, à partir du **catalog** (un grant sur le metastore n'hérite pas, sauf `READ METADATA`).
- **Workspace bindings** : un catalog peut être limité à certains workspaces (par défaut, tous les workspaces du metastore y ont accès).
- Détail : [Hiérarchie Unity Catalog](07-governance-security/01-hierarchie-uc.md).

### 2. Tables managées vs externes

| | **Managée** | **Externe** |
|---|---|---|
| Emplacement | Managed storage résolu **schema → catalog → metastore** (le plus spécifique gagne) | `LOCATION` explicite, couvert par une **external location** |
| Formats | Delta (défaut) ou Iceberg | Delta, CSV, JSON, Avro, Parquet, ORC, Text |
| `DROP TABLE` | Métadonnées **et données** (après la période de récupération) | Métadonnées seulement : **les fichiers restent** |
| `UNDROP` | Oui, **7 jours** par défaut (0 h ou 7 à 30 jours) | Oui (+ `CREATE EXTERNAL TABLE`) |
| Predictive Optimization | Oui, par défaut | Non |
| Accès par chemin | **Non** : toujours par le nom | Oui (outils externes) |
| Recommandé | **Oui, par défaut** | Données déjà en place, formats non Delta, lecture directe hors Databricks |

```sql
CREATE TABLE main.sales.orders (id BIGINT, amount DECIMAL(10,2));            -- managée
CREATE TABLE main.sales.orders_ext (id BIGINT, amount DECIMAL(10,2))
LOCATION 'abfss://lake@monstockage.dfs.core.windows.net/sales/orders';        -- externe
DESCRIBE EXTENDED main.sales.orders;          -- ligne Type : MANAGED / EXTERNAL
DROP TABLE main.sales.orders;
UNDROP TABLE main.sales.orders;               -- ou UNDROP TABLE WITH ID '<uuid>'
ALTER TABLE main.sales.orders_ext SET MANAGED;     -- externe → managée
ALTER TABLE main.sales.orders_ext UNSET MANAGED;   -- retour, dans les 14 jours
```
- Créer une table externe : `CREATE EXTERNAL TABLE` sur l'external location **+** `CREATE TABLE`, `USE SCHEMA`, `USE CATALOG`. `DROP` : propriétaire ou `MANAGE`.
- **`SET MANAGED`** : Delta seulement, **DBR 17.3 LTS+ ou serverless**, propriétaire ou `MANAGE` ; les streams en cours échouent (les redémarrer). Les fichiers externes sont gardés **14 jours** pour le rollback `UNSET MANAGED`, qui conserve les écritures faites entre-temps.
- **Managée → externe** : pas de `SET EXTERNAL` ; on recrée (`CREATE TABLE ... LOCATION ... AS SELECT`). `RESTORE` restaure des données, jamais le type de table.
- **Volumes** : même logique (managé : fichiers supprimés au `DROP`, récupérables 7 jours ; externe : fichiers conservés). Droits `READ VOLUME` / `WRITE VOLUME`. On ne peut **pas** enregistrer les fichiers d'un volume comme table.
- Détail (déroulé de la conversion, foreign tables, `RETAIN DROPPED`) : [Tables et volumes managés vs externes](07-governance-security/02-managee-vs-externe.md).

### 3. Privilèges : GRANT / REVOKE (et DENY)
```sql
GRANT USE CATALOG ON CATALOG main TO `analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA main.sales TO `analysts`;          -- tables présentes et futures
GRANT MODIFY ON SCHEMA main.silver TO `fab9e00e-ca35-11ec-9d64-0242ac120002`;  -- service principal = application ID
REVOKE SELECT ON TABLE main.sales.orders FROM `bi-team`;              -- backticks : tiret dans le nom
ALTER TABLE main.sales.orders OWNER TO `data_eng`;                    -- transfert de propriété
SHOW GRANTS ON TABLE main.sales.orders;                               -- inclut les droits hérités
```

| Privilège | Permet |
|---|---|
| `USE CATALOG` / `USE SCHEMA` | **Traverser** jusqu'aux objets. Obligatoire, ne donne aucune lecture |
| `BROWSE` (catalog) | Voir les **métadonnées** (Catalog Explorer, lineage) sans lire les données |
| `SELECT` | Lire une table, une vue, une MV |
| `MODIFY` | `INSERT`, `UPDATE`, `DELETE`, `MERGE`, `ALTER ... ADD COLUMN`, `OPTIMIZE` (exige aussi `SELECT`) |
| `CREATE TABLE`, `CREATE SCHEMA`, `CREATE VOLUME`, `CREATE FUNCTION` | Créer des objets (`CREATE TABLE` couvre aussi les vues) |
| `READ VOLUME` / `WRITE VOLUME` | Lire / écrire des fichiers d'un volume |
| `EXECUTE` | Appeler une UDF (requis aussi pour poser un masque ou un filtre) |
| `MANAGE` | Gérer les droits, transférer la propriété, supprimer, **sans lire les données** |
| `ALL PRIVILEGES` | Tout, **sauf** `MANAGE`, `READ METADATA`, `EXTERNAL USE SCHEMA`, `EXTERNAL USE LOCATION`. Ce n'est pas la propriété |
| Owner | Un seul par objet ; tous les droits sur l'objet + les accorder |

- **Lire = `USE CATALOG` + `USE SCHEMA` + `SELECT`** ; écrire = la même chose + `MODIFY`. Accorder au niveau le plus haut qui couvre **exactement** le besoin.
- **Principals** : utilisateur (email), **groupe de compte**, **service principal (application ID)**, tous en backticks si besoin ; `` `account users` `` = tout le compte. Les groupes **workspace-local** (dont `users`) ne reçoivent aucun droit UC.
- **`REVOKE` ne retire que ce qui a été accordé à ce principal, sur cet objet** : un droit hérité du schema ou reçu via un groupe survit.
- UI : Catalog Explorer → objet → onglet **Permissions** → *Grant* / *Revoke* (même effet que le SQL).
- **DENY** : la commande `DENY` **n'existe pas dans Unity Catalog** (modèle additif). Elle n'existe que dans le `hive_metastore` legacy, où elle prime sur tout GRANT. Les policies ABAC DENY (Beta) ne refusent que `MANAGE ACCESS CONTROL`. **Une option « DENY » pour UC est donc fausse** : pour restreindre, ne pas accorder, `REVOKE`, row filter ou column mask.
- Détail (propriété, vues, droits par scénario) : [Privilèges](07-governance-security/03-privileges.md).

### 4. Masques de colonnes et filtres de lignes (niveau table)
```sql
CREATE FUNCTION main.sec.mask_cc(cc STRING) RETURNS STRING
RETURN CASE WHEN is_account_group_member('finance_team') THEN cc
            ELSE concat('****-', right(cc, 4)) END;
ALTER TABLE main.sales.payments ALTER COLUMN credit_card_number SET MASK main.sec.mask_cc;

CREATE FUNCTION main.sec.eu_only(region STRING) RETURNS BOOLEAN
RETURN is_account_group_member('admins') OR region = 'EU';
ALTER TABLE main.sales.orders SET ROW FILTER main.sec.eu_only ON (region);

ALTER TABLE main.sales.orders DROP ROW FILTER;                              -- AVANT de supprimer la fonction
ALTER TABLE main.sales.payments ALTER COLUMN credit_card_number DROP MASK;
```
- **Filtre** = UDF qui renvoie un **`BOOLEAN`** : la ligne reste si `TRUE`, disparaît si `FALSE` ou `NULL`. **Masque** = UDF dont le type de retour doit être **castable vers le type de la colonne** (en pratique, le même type) ; d'autres colonnes passent par `USING COLUMNS`.
- **Un seul row filter par table**, un masque par colonne. Une seule table, des résultats différents selon l'utilisateur : **pas de copies par groupe**.
- Poser : `EXECUTE` sur la fonction + `USE CATALOG`/`USE SCHEMA` + **propriétaire** de la table (ou `MANAGE` **et** `SELECT`).
- Limites : **pas sur une vue**, pas de time travel, pas de clone. Compute : DBR 12.2 LTS+ ; dedicated 15.4 LTS+ (écritures 16.3+) ; serverless OK.
- Dans la fonction : **`is_account_group_member('g')`** (groupe de compte, la bonne réponse) ; `is_member` = legacy workspace ; `session_user()` (ou son alias déprécié `current_user()`) pour « chacun voit ses lignes ».
- **Vue dynamique** (alternative historique) : la même logique `CASE WHEN is_account_group_member(...)` dans une vue ; `GRANT SELECT ON VIEW` **sans** `SELECT` sur la table source, sinon la vue est contournée. Utile pour une version transformée ou multi-tables.
- Détail : [Masques de colonnes et filtres de lignes](07-governance-security/04-masques-et-filtres.md).

### 5. ABAC (Attribute-Based Access Control)
- **Problème** : un masque posé table par table ne passe pas à l'échelle, rate les tables futures, et le propriétaire de la table peut l'enlever.
- **Solution** : des **governed tags** (niveau compte, valeurs contrôlées) sur tables et colonnes + une **policy** créée **une fois** sur un catalog, un schema ou une table, appliquée à tous les descendants tagués, **y compris futurs**.
- **Statut fin 2026** : policies row filter / column mask et governed tags **GA depuis avril 2026** (annonce commune le 13 mai 2026) ; policies au niveau metastore, DENY policies et attributs d'identité en Beta.

```sql
ALTER TABLE prod.customers.people ALTER COLUMN ssn SET TAGS ('pii' = 'ssn');   -- governed tag
CREATE POLICY mask_ssn
ON SCHEMA prod.customers
COLUMN MASK prod.sec.ssn_to_last_nr          -- l'UDF
TO `us_analysts` EXCEPT `admins`             -- visés / exemptés
FOR TABLES
MATCH COLUMNS has_tag_value('pii', 'ssn') AS ssn
ON COLUMN ssn
USING COLUMNS (4);                           -- argument supplémentaire de l'UDF
```
- `WHEN` choisit les **tables** par tags ; `MATCH COLUMNS` choisit les **colonnes** ; `ON COLUMN` est obligatoire pour un masque.
- **Droits** : `MANAGE` (ou propriété) sur l'objet + `EXECUTE` sur l'UDF. Une policy **n'accorde rien** : il faut toujours `SELECT` + usage privileges.
- **Compute** : serverless, ou standard / dedicated **DBR 16.4+** ; un runtime plus ancien **ne peut pas lire** la table (contournement : principal du job dans `EXCEPT`).
- Tags **non gouvernés** ignorés. Deux UDF différentes pour la même colonne et le même utilisateur → **erreur, accès bloqué**.
- Détail (grammaire, quotas, MV et pipelines, partage) : [ABAC](07-governance-security/05-abac.md).

| | Masque / filtre **table** | **ABAC** | Vue dynamique |
|---|---|---|---|
| Scope | Une table | Catalog / schema / table + descendants | Une vue |
| Ciblage | Colonnes nommées | Colonnes **taguées** | Code SQL de la vue |
| Tables futures | Non | **Oui** si taguées | Non |
| Retirable par le propriétaire de la table | Oui (`DROP MASK`) | **Non** | Contournable par un accès direct à la table |

### 6. Lineage, audit, partage (bref)
- **Audit** : `system.access.audit` (qui a fait quoi, quand) ; ou livraison des logs en JSON vers un stockage.
- **Lineage** : automatique pour les requêtes UC, niveau table **et colonne** ; onglet *Lineage* de Catalog Explorer ; `system.access.table_lineage` et `system.access.column_lineage`.
- **Information schema** : `<catalog>.information_schema` (tables, colonnes, privilèges) : l'état courant, pas l'historique.
- **OpenSharing** (nouveau nom de Delta Sharing depuis juin 2026) : share → recipient, sans copie. Une table ABAC ne se partage que si le propriétaire du share est dans `EXCEPT`.
- Détail : [Audit, lineage, information schema et partage](07-governance-security/06-audit-et-lineage.md).

## Mind map
```mermaid
mindmap
  root((Gouvernance UC))
    Hiérarchie
      Metastore un par région
      Catalog puis schema puis objet
      Héritage vers le bas et le futur
      External location credential plus chemin
      Managed storage le plus proche gagne
    Managée vs externe
      DROP managée efface les données
      DROP externe garde les fichiers
      UNDROP sous 7 jours
      SET MANAGED externe vers managée
      UNSET MANAGED retour sous 14 jours
      Pas de SET EXTERNAL
    Privilèges
      USE CATALOG USE SCHEMA SELECT
      MODIFY pour écrire
      Grant au schema pour le futur
      Groupes de compte et service principal
      MANAGE gère sans lire
      Pas de DENY dans UC
    Masques et filtres
      Row filter cache les lignes
      Column mask cache la valeur
      is account group member
      Pas sur une vue
      Vue dynamique en alternative
    ABAC
      Governed tags
      CREATE POLICY une fois en haut
      WHEN tables MATCH colonnes
      TO visés EXCEPT exemptés
      DBR 16.4 ou serverless
    Audit et lineage
      Audit qui fait quoi
      Lineage table et colonne
      Information schema état courant
      OpenSharing sans copie
```

## Cheat codes
- **« U-U-S » : USE, USE, SELECT**, dans l'ordre de la descente catalog → schema → table.
  Sans les deux `USE`, le `SELECT` seul ne sert à rien (`PERMISSION_DENIED`).
- **« Managée = Mort des données ; Externe = Encore là ».**
  Ce qu'un `DROP` laisse derrière lui (la managée reste récupérable par `UNDROP` pendant la période de récupération).
- **« SET pour y aller, UNSET pour revenir ».**
  `SET MANAGED` convertit, `UNSET MANAGED` annule ; il n'y a pas de `SET EXTERNAL`, donc pas d'aller simple vers l'externe.
- **« Le masque floute la valeur, le filtre arrache la ligne ».**
  Voir la colonne mais masquée → `SET MASK` ; ne pas voir la ligne du tout → `SET ROW FILTER`.
- **« UC ne dit jamais DENY ».**
  Droits additifs : pour restreindre, on n'accorde pas, on `REVOKE`, on filtre ou on masque. `DENY` = `hive_metastore` seulement.
- **« On ne reprend une clé qu'à la porte où on l'a donnée ».**
  `REVOKE` vise le principal et l'objet exacts : un droit hérité du schema ou d'un groupe survit à un `REVOKE` sur la table.
- **« MANAGE gère, SELECT lit ».**
  `MANAGE` accorde, transfère, supprime, mais ne lit pas ; et `ALL PRIVILEGES` n'inclut pas `MANAGE`.
- **« Tag + Policy = ABAC ; WHEN choisit les tables, MATCH choisit les colonnes ».**
  Dès que l'énoncé dit « centralement », « toutes les colonnes PII » ou « tables futures », pense ABAC.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| ≈ 7 sur 45 | Questions de ce domaine (15 %) | |
| 1 | Metastore par région et par compte | Une région, un registre |
| 7 jours | Récupération `UNDROP` par défaut (réglable : 0 h ou 7 à 30 jours, au niveau catalog ou schema) | Une semaine pour regretter |
| 14 jours | Fenêtre du rollback `UNSET MANAGED` (fichiers externes gardés) | Deux semaines pour revenir |
| 7 jours | Après un `UNSET MANAGED`, la copie managée est supprimée 7 jours plus tard (la table repart sur ses fichiers externes) | |
| DBR 17.3 LTS+ | `SET MANAGED` / `UNSET MANAGED` (ou serverless) ; `RETAIN DROPPED` | |
| DBR 12.2 LTS+ | `UNDROP TABLE` ; filtres et masques au niveau table | |
| DBR 15.4 LTS+ / 16.3+ | Filtres et masques sur compute dedicated : lecture / écriture | |
| DBR 16.4+ | ABAC sur compute standard ou dedicated (sinon serverless) | « ABAC = 16.4 » |
| 1 et 1 | Un row filter par table, un masque par colonne | |
| 20 | Principals au plus par policy ABAC (`TO` + `EXCEPT`) | |
| 6 / 3 | Conditions `MATCH COLUMNS` au plus : row filter / column mask | |
| 395 jours | Rétention gratuite de l'audit et du lineage dans les tables système | Un an et un mois |
| Avril 2026 | GA des policies ABAC row filter / column mask (28 avril) et des governed tags (2 avril) ; annonce sur le blog le 13 mai | |
| Juin 2026 | Delta Sharing renommé OpenSharing | |

## Pièges d'examen
- **Une option `DENY` dans Unity Catalog est fausse** (colonne, table, schema) : non supporté → ne pas accorder, `REVOKE`, **column mask** ou **row filter**.
- Créer une table par groupe avec des valeurs expurgées : duplication et dérive.
- Activer des rôles IAM du cloud « sur une colonne » : le contrôle fin, c'est UC.
- Annuler une conversion avec `RESTORE ... VERSION AS OF` ou un inexistant `SET EXTERNAL` → **`UNSET MANAGED`**, dans les 14 jours ; au-delà, recréer une table externe.
- Croire que `DROP` d'une table externe supprime les fichiers (ou qu'un `DROP` de table managée est irréversible : `UNDROP` 7 jours).
- Croire que le managed storage du metastore l'emporte : **schema → catalog → metastore**, le plus proche gagne.
- Accorder `SELECT` sur la table en oubliant `USE CATALOG` et `USE SCHEMA`.
- Accorder `ALL PRIVILEGES` sur le catalog pour un simple besoin de lecture (pas le moindre privilège).
- Accorder les droits à des utilisateurs nominatifs, ou au groupe workspace `users`, plutôt qu'à des **groupes de compte**.
- Référencer un service principal par son nom d'affichage au lieu de son **application ID**.
- Faire `REVOKE` sur une table alors que le droit vient du schema : l'utilisateur lit toujours.
- Accorder `SELECT` table par table quand le besoin dit « tables futures » → au niveau **schema**.
- Poser un row filter / masque **sur une vue** : impossible ; sur la table de base, ou vue dynamique.
- Supprimer la fonction de masque avant le `DROP MASK` : la table devient inaccessible.
- Fonction de masque dont le type de retour n'est pas castable vers celui de la colonne.
- Utiliser `is_member()` alors que le groupe est un groupe de compte → `is_account_group_member()`.
- Confondre ABAC (policy centrale par tags) et un masque posé table par table.
- Confondre `WHEN` (choisit les tables) et `MATCH COLUMNS` (choisit les colonnes).
- Policy ABAC avec un tag **non gouverné** : ignorée.
- Un job en DBR 15.4 échoue sur une table ABAC : runtime trop ancien (16.4+ ou serverless).
- Penser que les policies ABAC DENY peuvent refuser `SELECT` : seulement `MANAGE ACCESS CONTROL` (Beta).

## Lab guidé
**Durée : 60 min.** Prérequis :
- **Workspace payant** (Azure Databricks Premium, ou équivalent AWS/GCP) avec Unity Catalog, une **storage credential** et une **external location** créées par un admin (ex. `abfss://lab@<compte>.dfs.core.windows.net/`), et le droit `CREATE EXTERNAL TABLE` dessus.
- Compute : **SQL warehouse serverless** ou cluster **DBR 17.3 LTS+** (requis pour `SET MANAGED` ; couvre aussi le 16.4+ d'ABAC).
- **Free Edition** : faire les étapes 1, 2, 4, 5, 6, 8 (tables managées, droits, filtres et masques). Pas d'external location sur ton propre stockage → sauter 3 et 7. ABAC (étape 9) : seulement si ton workspace propose l'UI *Governed tags* (sinon, saute l'étape).
- Remplace `<moi>` par ton email et `<ext>` par le chemin de ton external location.

**1-2. Catalog, schema et table managée (8 min)**
```sql
CREATE CATALOG IF NOT EXISTS lab_gov;          -- Free Edition : si refusé, utilise le catalog workspace
CREATE SCHEMA IF NOT EXISTS lab_gov.sales;
USE CATALOG lab_gov; USE SCHEMA sales;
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

**6. Même chose dans l'UI (3 min)** : Catalog Explorer → `lab_gov.sales.customers` → onglet **Permissions** → *Grant* → `lab_analysts` → `MODIFY` → puis *Revoke*. Vérifie avec `SHOW GRANTS`.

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
*Catalog → Govern → Governed tags* → créer `lab_pii` avec la valeur autorisée `email`, puis taguer la colonne et créer la policy :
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
A production Lakeflow job runs as a service principal. It must insert into all current **and future** tables in schema `prod.silver` (the job also reads the tables), and nothing else. Which grants are correct?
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
Chaque fiche détaillée liste ses propres sources ; les pages de référence du topic :
- https://docs.databricks.com/aws/en/tables/managed
- https://docs.databricks.com/aws/en/tables/external
- https://docs.databricks.com/aws/en/tables/convert-external-managed
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges
- https://docs.databricks.com/aws/en/sql/language-manual/security-deny
- https://docs.databricks.com/aws/en/admin/users-groups/groups
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks/manually-apply
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-column-mask
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/policies
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/requirements
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations
- https://www.databricks.com/blog/abac-row-filtering-and-column-masking-policies-governed-tags-and-data-classification-are-now
- https://www.databricks.com/blog/delta-sharing-opensharing-what-changed-whats-next
