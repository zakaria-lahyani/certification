# Masques de colonnes et filtres de lignes — Databricks DE Associate
> Fiche détaillée du sujet « Masques et filtres » de la mind map de [07 — Gouvernance et sécurité](../07-governance-security.md). Section(s) du guide officiel : 7 — Governance and Security, objectif 3 « Understand column-level masking and row-level security to restrict data visibility based on user groups ».

## L'essentiel en 5 lignes
- **Principe** : **une seule table**, des résultats différents selon l'utilisateur ; une UDF décide, à la lecture, quelles lignes et quelles valeurs il voit.
- **Row filter** = UDF qui renvoie un `BOOLEAN`, posée par `SET ROW FILTER f ON (col)` ; `FALSE` ou `NULL` → ligne exclue.
- **Column mask** = UDF dont le retour est **castable vers le type de la colonne**, posée par `ALTER COLUMN c SET MASK f`.
- Tester le groupe avec **`is_account_group_member('g')`** ; impossible **sur une vue**, pas de time travel, pas de clone.
- Alternative historique : la **vue dynamique** (`CASE WHEN is_account_group_member(...)`), avec `SELECT` sur la vue seulement.

## Row filters (filtres de lignes)
### Principe
- Fonction SQL (UDF UC) dont les **paramètres** sont liés à des colonnes de la table (ou à des constantes). Évaluée pour chaque ligne au moment de la requête.
- La ligne reste si la fonction renvoie `TRUE` ; elle est exclue si elle renvoie `FALSE` **ou `NULL`**. Le type de retour doit être `BOOLEAN`.
- Pas de copies par groupe : une seule table sert tout le monde.
- Au niveau table : **un seul row filter par table**. Pour changer de filtre : `DROP ROW FILTER` puis `SET ROW FILTER`, ou modifier la logique de la fonction. Avec ABAC : un seul filtre **distinct** peut s'appliquer à un utilisateur pour une table, sinon erreur.

### Syntaxe
```sql
-- 1. La fonction (renvoie BOOLEAN)
CREATE FUNCTION main.sec.eu_only(region STRING)
RETURN is_account_group_member('admins') OR region = 'EU';
-- Variante doc : RETURN IF(IS_ACCOUNT_GROUP_MEMBER('admin'), true, region = 'US');

-- 2. L'attacher à une table existante (paramètres liés aux colonnes)
ALTER TABLE main.sales.orders SET ROW FILTER main.sec.eu_only ON (region);

-- 3. Ou à la création
CREATE TABLE main.sales.orders2 (id INT, region STRING)
WITH ROW FILTER main.sec.eu_only ON (region);

-- Filtre sans colonne (ex. basé uniquement sur l'utilisateur)
CREATE TABLE main.sales.data_table (x INT, y INT, z INT)
WITH ROW FILTER main.sec.row_filter ON ();

-- Paramètres constants
ALTER TABLE main.sales.orders SET ROW FILTER main.sec.region_is ON ('EU');

-- 4. Retirer
ALTER TABLE main.sales.orders DROP ROW FILTER;
```
- Modifier la logique : `CREATE OR REPLACE FUNCTION` (la table garde le lien).
- **Ordre de suppression** : `ALTER TABLE ... DROP ROW FILTER` **avant** `DROP FUNCTION`. Dans l'autre ordre, la table devient **inaccessible**.

### Filtre avec table de correspondance (mapping table)
```sql
CREATE TABLE main.sec.valid_users (username STRING);
CREATE FUNCTION main.sec.allowed_user()
RETURN EXISTS (SELECT 1 FROM main.sec.valid_users v WHERE v.username = session_user());

CREATE TABLE main.sec.region_access (grp STRING, region STRING);
CREATE FUNCTION main.sec.region_filter(r STRING)
RETURN EXISTS (SELECT 1 FROM main.sec.region_access a
               WHERE a.region = r AND is_account_group_member(a.grp));
ALTER TABLE main.sales.orders SET ROW FILTER main.sec.region_filter ON (region);
```
- Pratique pour gérer les droits « par données » sans modifier la fonction, mais **plus lent** qu'un simple `CASE` (voir performances).
- Contrainte : un filtre ou un masque ne peut pas référencer une table qui a elle-même un filtre ou un masque actif.

## Column masks (masques de colonnes)
### Principe
- UDF dont le **premier paramètre** reçoit la valeur de la colonne ; elle renvoie la valeur ou une version masquée.
- **Type de retour** : il doit être **castable vers le type de la colonne** masquée (« The return type of the function must be castable to the data type of the masked column »). En pratique, on renvoie le même type. Dans l'autre sens, la valeur de la colonne est castée implicitement vers le type du paramètre.
- **Un masque par colonne** ; plusieurs colonnes d'une table peuvent avoir chacune un masque.
- Le masque peut prendre **d'autres colonnes** en entrée (`USING COLUMNS`) et des constantes.

### Syntaxe
```sql
-- 1. La fonction (retour castable vers le type de la colonne ; ici STRING → STRING)
CREATE FUNCTION main.sec.mask_cc(cc STRING) RETURNS STRING
RETURN CASE WHEN is_account_group_member('finance_team') THEN cc
            ELSE concat('****-', right(cc, 4)) END;

-- 2. L'attacher
ALTER TABLE main.sales.payments ALTER COLUMN credit_card_number SET MASK main.sec.mask_cc;

-- Masque qui dépend d'une autre colonne
CREATE FUNCTION main.sec.mask_iban(iban STRING, country STRING) RETURNS STRING
RETURN CASE WHEN is_account_group_member('finance_' || lower(country)) THEN iban
            ELSE '****' END;
ALTER TABLE main.sales.payments ALTER COLUMN iban
  SET MASK main.sec.mask_iban USING COLUMNS (country);

-- Constantes dans USING COLUMNS (exemple doc : suffixe de groupe)
-- ... SET MASK mask_address_by_country USING COLUMNS (country, '_address_viewers')

-- 3. À la création
CREATE TABLE main.hr.users (name STRING, ssn STRING MASK main.sec.ssn_mask);

-- 4. Retirer
ALTER TABLE main.sales.payments ALTER COLUMN credit_card_number DROP MASK;
```
- **UDF Python** : on ne l'attache pas directement ; on l'enveloppe dans une **fonction SQL** et on attache le wrapper SQL.
- Les masques ne peuvent pas porter sur une colonne référencée par une **colonne générée**.

## Les fonctions d'identité

| Fonction | Renvoie / teste | Usage |
|---|---|---|
| `is_account_group_member('g')` | `TRUE` si l'utilisateur de la session est membre **direct ou indirect** d'un **groupe de compte** | **La bonne réponse** dans UC (« Unity Catalog only ») |
| `is_member('g')` | Groupe **workspace-local** ou groupe de compte **assigné au workspace** | Legacy (compatibilité Hive metastore). La doc : « In most cases you should use is_account_group_member » |
| `session_user()` | Email de l'utilisateur connecté (UUID pour un service principal) | « Chacun voit ses lignes » : `owner_email = session_user()` |
| `current_user()` | **Alias de `session_user`**, **déprécié** | Encore fréquent dans les questions ; même résultat |

```sql
-- Chacun ne voit que ses propres lignes, sauf les managers
CREATE FUNCTION main.sec.own_rows(owner_email STRING)
RETURN is_account_group_member('managers') OR owner_email = session_user();
ALTER TABLE main.crm.leads SET ROW FILTER main.sec.own_rows ON (owner_email);
```

## Privilèges requis

| Action | Privilèges |
|---|---|
| Attacher un filtre / masque | `EXECUTE` sur la fonction + `USE SCHEMA` + `USE CATALOG` |
| … sur une **nouvelle** table | + `CREATE TABLE` sur le schema |
| … sur une table **existante** | + **propriétaire** de la table, **ou** `MANAGE` **et** `SELECT` sur la table |
| … avec un changement de schéma dans la même instruction | + `MODIFY` |
| Voir les filtres/masques posés | Propriétaire, `MANAGE` ou `READ METADATA` |

- Le propriétaire de la table (ou un détenteur de `MANAGE`) peut **retirer** le masque : c'est la limite des masques table par table, que l'ABAC corrige (voir [ABAC](05-abac.md)).
- Les filtres et masques **ne donnent aucun accès** : l'utilisateur a toujours besoin de `USE CATALOG` + `USE SCHEMA` + `SELECT`.

## Compute requis

| Compute | Support |
|---|---|
| DBR < 12.2 LTS | **Non supporté** ; échoue de façon sûre : aucune donnée renvoyée |
| SQL warehouse, serverless | Oui |
| Standard (ex-shared) DBR 12.2 LTS+ | Oui |
| Dedicated (ex-single user) DBR ≤ 15.3 | **Pas d'accès** aux tables filtrées/masquées |
| Dedicated DBR 15.4 LTS+ | Lecture OK si le workspace est activé pour le **serverless** (le filtrage est délégué à du compute serverless, coût associé) |
| Écritures (`INSERT`, `UPDATE`, `DELETE`) sur dedicated | DBR **16.3+** (lecture seule jusqu'à 16.2) ; privilégier `MERGE INTO` |

## Limitations
- **Pas sur une vue** : « You cannot apply row filters or column masks to a view. » → poser sur la table de base, ou vue dynamique.
- **Pas de time travel** avec les filtres/masques au niveau table (`VERSION AS OF` refusé). Pour l'ABAC, le time travel est en Beta.
- **Pas de clone** (deep ou shallow).
- **Pas d'accès par chemin** aux fichiers ; pas d'API Delta Lake ; pas d'accès par Iceberg REST / Unity REST (sauf lectures ABAC cross-engine).
- **OpenSharing** : un provider ne peut pas partager une table avec row filter ou column mask au niveau table.
- `MERGE` : pas de policies avec imbrication, agrégations, fenêtres, `LIMIT` ou fonctions non déterministes.
- Pas d'index AI Search (ex-Vector Search) sur une table filtrée/masquée.
- Pas de dépendances circulaires ; un filtre/masque ne peut pas référencer une table filtrée/masquée.

## Performances (approfondissement)
- Fonctions **simples** : préférer un `CASE` à des sous-requêtes ou mapping tables.
- Limiter le nombre de masques distincts sur les grosses tables ; **réutiliser** les fonctions.
- Peu d'arguments (les colonnes référencées ne peuvent pas être élaguées).
- Éviter les longues chaînes de `AND` dans un filtre ; expressions **déterministes** et sans erreur (`try_divide`) pour permettre le pushdown.
- SQL UDF plutôt que Python UDF (marquer `DETERMINISTIC` si possible).
- Activer le **mode ANSI** : sans lui, une valeur non castable devient `NULL` silencieusement et peut fausser le filtrage.

## Vues dynamiques (alternative historique)
- **Définition** : vue SQL dont le résultat dépend de l'utilisateur, via `is_account_group_member()` / `session_user()`. Permet sécurité au niveau ligne, colonne et masquage.
```sql
-- Niveau colonne
CREATE VIEW main.sales.sales_redacted AS
SELECT user_id,
       CASE WHEN is_account_group_member('auditors') THEN email ELSE 'REDACTED' END AS email,
       country, product, total
FROM main.sales.sales_raw;

-- Niveau ligne
CREATE OR REPLACE VIEW main.sales.sales_redacted AS
SELECT user_id, country, product, total
FROM main.sales.sales_raw
WHERE CASE WHEN is_account_group_member('managers') THEN TRUE
           ELSE total <= 1000000 END;

-- Masquage partiel : tout le monde voit le domaine
CREATE OR REPLACE VIEW main.sales.sales_redacted AS
SELECT user_id, region,
       CASE WHEN is_account_group_member('auditors') THEN email
            ELSE regexp_extract(email, '^.*@(.*)$', 1) END AS email
FROM main.sales.sales_raw;

GRANT SELECT ON VIEW main.sales.sales_redacted TO `analysts`;   -- PAS de SELECT sur sales_raw
```
- Compute : SQL warehouse, standard, ou dedicated **DBR 15.4 LTS+** (workspace serverless activé) ; illisible en dedicated ≤ 15.3.
- La doc recommande de **ne pas** accorder aux utilisateurs la lecture des tables sources : un accès direct à la table contourne la vue.
- Utile pour : exposer une version **transformée/curée**, combiner **plusieurs tables sources**, partager des données (vue dynamique filtrée selon les propriétés du recipient).
- Faiblesses : il faut forcer le passage par la vue, audit moins fin, pas de barrière `SecureView` contre le « probing ».

## Inspecter les filtres et masques (approfondissement)
```sql
DESCRIBE TABLE EXTENDED main.sales.payments AS JSON;  -- champs row_filter et column_masks (DBR 17.0+)
SELECT * FROM main.information_schema.row_filters;
SELECT * FROM main.information_schema.column_masks;
```
- Dans Catalog Explorer, la table affiche des entrées **fx Row filter** et **fx Column mask**, cliquables pour voir ou retirer.

## Tableaux de comparaison / de décision

| Besoin | Solution |
|---|---|
| Masquer la **valeur** d'une colonne pour certains groupes | Column mask |
| Cacher des **lignes** selon le groupe | Row filter |
| Chaque utilisateur ne voit que ses lignes | Row filter avec `session_user()` (ou `current_user()`) |
| Même règle sur des centaines de tables, tables futures, non retirable par le propriétaire | ABAC |
| Exposer une version transformée / jointe de plusieurs tables | Vue dynamique |
| Protéger une **vue** existante | Masque/filtre sur la **table de base** ou vue dynamique |

| | Row filter / column mask (table) | Vue dynamique | ABAC |
|---|---|---|---|
| Où | Sur la table | Nouvel objet vue | Policy sur catalog/schema/table |
| Utilisateurs interrogent | La table elle-même | La vue (pas la table) | La table elle-même |
| Ciblage | Colonnes nommées | Code SQL de la vue | Colonnes par governed tag |
| Qui gère | Propriétaire de la table / `MANAGE` | Propriétaire de la vue | Propriétaire du catalog/schema / `MANAGE` |
| Contournable | Par le propriétaire (`DROP MASK`) | Par un accès direct à la table | Non par le propriétaire de la table |

## Pièges d'examen
- Utiliser un masque pour cacher des **lignes** : un masque change une valeur, les lignes restent.
- Poser un masque / filtre **sur une vue** : impossible.
- Créer une table par groupe avec des valeurs expurgées : duplication et dérive.
- `is_member()` avec un groupe de compte non assigné au workspace : renvoie `FALSE` → `is_account_group_member()`.
- `DROP FUNCTION` avant `DROP MASK` / `DROP ROW FILTER` : table inaccessible.
- Fonction de masque qui renvoie un type incompatible : le type doit être castable vers celui de la colonne.
- Job sur cluster dedicated DBR 15.3 qui lit une table masquée : échec ; passer en 15.4 LTS+ (serverless activé) ou serverless.
- `VERSION AS OF` ou `SHALLOW CLONE` sur une table filtrée : refusés.
- Vue dynamique accordée **en plus** d'un `SELECT` sur la table source : la protection est contournée.
- Penser qu'un filtre accorde l'accès : il faut toujours `USE CATALOG` + `USE SCHEMA` + `SELECT`.

## Questions flash
1. Quel type doit renvoyer une fonction de row filter ?
<details><summary>Réponse</summary>

`BOOLEAN` : la ligne est gardée si `TRUE`, exclue si `FALSE`.
</details>

2. Commande pour attacher un masque à la colonne `ssn` ?
<details><summary>Réponse</summary>

`ALTER TABLE t ALTER COLUMN ssn SET MASK catalog.schema.fonction;`
</details>

3. Comment passer une autre colonne en argument à un masque ?
<details><summary>Réponse</summary>

`SET MASK f USING COLUMNS (autre_colonne)`.
</details>

4. `is_account_group_member` ou `is_member` dans UC ?
<details><summary>Réponse</summary>

`is_account_group_member` : il teste les groupes de compte. `is_member` ne voit que les groupes workspace-local ou les groupes de compte assignés au workspace.
</details>

5. Quels privilèges pour poser un masque sur une table existante ?
<details><summary>Réponse</summary>

`EXECUTE` sur la fonction, `USE CATALOG`, `USE SCHEMA`, et être propriétaire de la table (ou avoir `MANAGE` et `SELECT`).
</details>

6. Peut-on faire du time travel sur une table avec row filter ?
<details><summary>Réponse</summary>

Non, pas avec un filtre ou un masque posé au niveau table.
</details>

7. Dans quel ordre supprimer un masque et sa fonction ?
<details><summary>Réponse</summary>

D'abord `ALTER TABLE ... ALTER COLUMN ... DROP MASK`, ensuite `DROP FUNCTION`.
</details>

8. Runtime minimum pour les filtres et masques, et pour les écritures sur dedicated ?
<details><summary>Réponse</summary>

DBR 12.2 LTS ; sur dedicated, lecture en 15.4 LTS+ et écritures en 16.3+.
</details>

9. Que renvoie `current_user()` et quelle fonction la doc recommande-t-elle ?
<details><summary>Réponse</summary>

L'utilisateur qui exécute la requête ; c'est un alias déprécié de `session_user()`, qui est recommandée.
</details>

10. Pourquoi une vue dynamique peut-elle être contournée ?
<details><summary>Réponse</summary>

Si l'utilisateur a aussi `SELECT` sur la table source, il la lit directement sans passer par la logique de la vue.
</details>

## Points non confirmés
- Second `SET ROW FILTER` sur une table qui a déjà un filtre : la doc (`ALTER TABLE`, `ROW FILTER`) ne dit pas s'il remplace le premier ou renvoie une erreur. D'où la règle sûre : `DROP ROW FILTER` d'abord.

## Sources
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks/
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks/manually-apply
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-column-mask
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-row-filter
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-aux-describe-table
- https://docs.databricks.com/aws/en/sql/language-manual/functions/is_account_group_member
- https://docs.databricks.com/aws/en/sql/language-manual/functions/is_member
- https://docs.databricks.com/aws/en/sql/language-manual/functions/current_user
- https://docs.databricks.com/aws/en/views/dynamic
- https://docs.databricks.com/aws/en/views/
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/abac-vs-rls-cm
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-information-schema
