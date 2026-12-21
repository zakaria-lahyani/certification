# ABAC (Attribute-Based Access Control) — Databricks DE Associate
> Fiche détaillée du sujet « ABAC » de la mind map de [07 — Gouvernance et sécurité](../07-governance-security.md). Section(s) du guide officiel : 7 — Governance and Security, objectif 4 « Understand Unity Catalog ABAC policies to centrally control row-level filtering and column masking for sensitive data ».

## L'essentiel en 5 lignes
- **Principe** : on décrit les données par des **governed tags**, puis une **policy** écrite une fois en haut s'applique à tout ce qui est tagué, futur compris.
- Deux types au programme : **`ROW FILTER`** et **`COLUMN MASK`** ; `WHEN` choisit les tables, `MATCH COLUMNS` choisit les colonnes.
- `TO` = principals visés, `EXCEPT` = principals exemptés ; 20 principals au plus par policy.
- Compute : **serverless**, ou standard / dedicated en **DBR 16.4+** ; un runtime plus ancien **ne peut pas lire** une table protégée.
- Gérée **centralement** : le **propriétaire de la table ne peut ni la modifier ni la retirer**, contrairement à un masque posé table par table.

## Pourquoi ABAC
- **Problème** des masques/filtres table par table : il faut configurer chaque table, les nouvelles tables ne sont pas couvertes, et le propriétaire de la table peut retirer la protection (`DROP MASK`).
- **Solution** : décrire la donnée par des **attributs** (tags), écrire la règle **une fois** au niveau haut ; « When a securable object has the attributes targeted by a policy, that policy takes effect automatically. »
- Databricks présente ABAC comme **l'approche recommandée** pour un filtrage/masquage cohérent sur de nombreuses tables ; la logique de policy est aussi évaluée plus efficacement que des UDF par table.
- **Statut** (fin 2026) : policies row filter / column mask et governed tags **GA** (notes de version : governed tags le 2 avril 2026, ABAC le 28 avril 2026 ; annonce commune sur le blog Databricks le 13 mai 2026). **Beta** : policies au niveau **metastore**, **DENY policies**, **attributs d'identité** (et de contexte). Les **GRANT policies** sont GA pour les modèles et services IA (août 2026), Beta pour agent services et skills.

## Governed tags
### Définition
- « Governed tags are account-level tags with built-in rules for consistency and control. » Définis **au niveau compte**, avec une **liste de valeurs autorisées** ; appliqués à travers tous les workspaces du compte.
- Applicables aux objets UC (catalogs, schemas, tables, colonnes, volumes…) et à des objets workspace (dashboards, notebooks, apps…).
- Icône **cadenas** dans l'UI ; les tags **non gouvernés** (libres) restent possibles mais **sont ignorés par les policies ABAC** : « ABAC policies use governed tags, not ungoverned tags. »
- Créer un governed tag avec une clé déjà utilisée : toutes les affectations existantes de cette clé deviennent gouvernées.
- **System governed tags** : prédéfinis par Databricks (préfixes `system.`, `class.`, `sap.`, `ai.`), non modifiables. Ex. `system.certification_status`, `class.email_address` (posé par la **Data Classification** automatique).

### Permissions sur les governed tags

| Permission | Portée | Permet |
|---|---|---|
| `CREATE` | Compte | Créer des governed tags (account admins et, par défaut, workspace admins) |
| `MANAGE` | Compte ou tag | Modifier, supprimer, gérer les permissions du tag |
| `ASSIGN` | Compte ou tag | Affecter le tag à des objets UC |

- Affecter un governed tag = **`ASSIGN` sur le tag** + **`APPLY TAG` sur l'objet** (+ `USE CATALOG`/`USE SCHEMA`), ou être propriétaire de l'objet + `ASSIGN`.
- UI : *Catalog → Govern → Governed tags* (onglets *Account Permissions* / *Permissions*).
- Propagation des changements de permissions : jusqu'à ~30 s ; l'effet d'un tag nouvellement affecté sur les policies : quelques minutes.

### Poser des tags
```sql
-- DBR 13.3+ : ALTER ... SET TAGS / UNSET TAGS
ALTER TABLE prod.customers.people ALTER COLUMN ssn SET TAGS ('pii' = 'ssn');
ALTER TABLE prod.customers.people SET TAGS ('sensitivity' = 'high');
ALTER SCHEMA prod.customers SET TAGS ('domain' = 'crm');
ALTER TABLE prod.customers.people ALTER COLUMN ssn UNSET TAGS ('pii');

-- DBR 16.1+ : SET TAG / UNSET TAG ON <objet>
SET TAG ON CATALOG prod `cost_center` = `hr`;
UNSET TAG ON COLUMN prod.customers.people.ssn pii;

-- Voir les tags
SELECT * FROM prod.information_schema.column_tags WHERE tag_name = 'pii';
SELECT * FROM prod.information_schema.table_tags;
```

| Limite | Valeur |
|---|---|
| Tags par objet (table ou colonne) | 50 |
| Tags de colonne par table | 1 000 |
| Longueur clé / valeur | 256 caractères ; clés sensibles à la casse |
| Governed tags par compte | 1 000 |
| Valeurs autorisées par governed tag | 500 |
| Un `ALTER TABLE` | Une seule colonne taguée par commande |

- **Héritage des tags** : les tables héritent des tags de leur catalog/schema ; **les colonnes n'héritent pas** (« column tags do not inherit from the parent table and must be applied directly »).
- Une colonne portant un governed tag ne peut pas être supprimée tant que le tag n'est pas retiré.
- Les tags sont stockés en clair : ne pas y mettre de données sensibles.

## Les UDF des policies
- Row filter et column mask policies s'appuient sur une **UDF UC** (SQL ou Python enregistrée dans UC) ou sur une fonction SQL **définie inline** dans le `CREATE POLICY`.
- L'auteur de la policy doit avoir **`EXECUTE`** sur l'UDF. Le nom est **pleinement qualifié** (`catalog.schema.fonction`).
- Filtre : renvoie `BOOLEAN`. Masque : type de retour castable vers le type de la colonne ciblée.
- Exemples doc :
```sql
CREATE FUNCTION prod.sec.ssn_to_last_nr(ssn STRING, nr INT) RETURNS STRING
RETURN right(ssn, nr);
CREATE FUNCTION prod.sec.non_eu_region(geo_region STRING) RETURNS BOOLEAN
RETURN geo_region <> 'eu';
```
- Pas besoin de tester le groupe dans l'UDF : le ciblage des utilisateurs se fait par `TO` / `EXCEPT`.

## CREATE POLICY : grammaire complète
```sql
CREATE [OR REPLACE] POLICY policy_name
ON { METASTORE | CATALOG catalog_name | SCHEMA schema_name | TABLE table_name }
[COMMENT description]
-- corps row filter
ROW FILTER function_name
TO principal [, ...]
[EXCEPT principal [, ...]]
FOR TABLES
[WHEN condition]
[MATCH COLUMNS condition [[AS] alias] [, ...]]
[USING COLUMNS (function_arg [, ...])]
-- ou corps column mask
COLUMN MASK function_name
TO principal [, ...]
[EXCEPT principal [, ...]]
FOR TABLES
[WHEN condition]
[MATCH COLUMNS condition [[AS] alias] [, ...]]
ON COLUMN alias
[USING COLUMNS (function_arg [, ...])]
```

| Clause | Rôle | Obligatoire ? |
|---|---|---|
| `ON CATALOG / SCHEMA / TABLE` | Scope : tous les descendants, **vues comprises** | Oui (`ON METASTORE` = Beta, metastore admin) |
| `ROW FILTER f` / `COLUMN MASK f` | UDF à appliquer | Oui |
| `TO ...` | Principals auxquels la policy s'applique | Oui |
| `EXCEPT ...` | Principals exemptés : voient les données **non modifiées** | Non |
| `FOR TABLES` | Type ciblé (couvre aussi les vues ; pas de `FOR VIEWS`) | Oui |
| `WHEN cond` | Filtre les **tables** du scope selon leurs tags (défaut `TRUE`) | Non |
| `MATCH COLUMNS cond AS alias` | Repère les **colonnes** par tag ; **toutes** les expressions doivent matcher | Non (en pratique oui) |
| `ON COLUMN alias` | Colonne masquée | **Oui pour un masque** |
| `USING COLUMNS (...)` | Arguments supplémentaires de l'UDF (alias ou constantes) | Non |

- Conditions : `has_tag('k')` (la clé existe) et `has_tag_value('k', 'v')` (paire clé/valeur), combinables avec `AND`, `OR`, `NOT`.
- Nom de policy **unique par objet** sur lequel elle est attachée.
- **Recommandation** : attacher la policy **au niveau le plus haut** possible (catalog plutôt que table) pour couvrir automatiquement les nouvelles tables taguées.

### Exemples
```sql
-- Masque : les SSN ne montrent que les 4 derniers chiffres, sauf pour les admins
CREATE POLICY mask_ssn
ON SCHEMA prod.customers
COMMENT 'Masque les SSN sauf 4 derniers chiffres'
COLUMN MASK prod.sec.ssn_to_last_nr
TO `us_analysts` EXCEPT `admins`
FOR TABLES
MATCH COLUMNS has_tag_value('pii', 'ssn') AS ssn
ON COLUMN ssn
USING COLUMNS (4);

-- Filtre : dans les tables très sensibles, cacher les clients EU aux analystes US
CREATE POLICY hide_eu_customers
ON SCHEMA prod.customers
ROW FILTER prod.sec.non_eu_region
TO `us_analysts`
FOR TABLES
WHEN has_tag_value('sensitivity', 'high')
MATCH COLUMNS has_tag('geo_region') AS region
USING COLUMNS (region);

-- Masquer toutes les colonnes email d'un catalog pour tout le monde sauf la conformité
CREATE POLICY mask_emails
ON CATALOG prod
COLUMN MASK prod.sec.mask_email
TO `account users` EXCEPT `compliance`, `<application-id-du-SP-ETL>`
FOR TABLES
MATCH COLUMNS has_tag_value('pii', 'email') AS em
ON COLUMN em;
```

## Gérer les policies
```sql
SHOW POLICIES ON SCHEMA prod.customers;                   -- attachées directement
SHOW EFFECTIVE POLICIES ON TABLE prod.customers.people;   -- + héritées des parents
DESCRIBE POLICY mask_ssn ON SCHEMA prod.customers;
CREATE OR REPLACE POLICY mask_ssn ON SCHEMA prod.customers ...;  -- même nom, même objet, toutes les clauses
DROP POLICY mask_ssn ON SCHEMA prod.customers;
```
- **Pas de `ALTER POLICY`** : on remplace avec `CREATE OR REPLACE POLICY` (ou mise à jour partielle via SDK `update_policy`).
- UI : Catalog Explorer → catalog/schema/table → onglet **Policies** → *New policy* (nom, principals visés et exemptés, condition sur les tables, type row filter ou column mask, fonction) → *Create policy*.
- Lister en SQL : `information_schema.abac_policy_definitions`.
- Audit : événements `createPolicy`, `deletePolicy`, `getPolicy` du service `unityCatalog` dans `system.access.audit`.

### Privilèges

| Action | Privilèges |
|---|---|
| Créer / modifier / supprimer une policy | `MANAGE` sur l'objet (ou propriété) + `EXECUTE` sur l'UDF |
| Voir (`SHOW`, `DESCRIBE`) | `READ METADATA` ou `MANAGE` (ou propriété) |
| Attacher au metastore | Metastore admin |
| Lire une table protégée | Toujours `USE CATALOG` + `USE SCHEMA` + `SELECT` : une policy **n'accorde rien** |

## Prérequis et quotas

| Compute | ABAC |
|---|---|
| Serverless (SQL warehouse, notebooks, jobs) | Oui |
| Standard DBR **16.4+** | Oui |
| Dedicated DBR **16.4+** avec fine-grained access control activé | Oui |
| Standard / dedicated **< 16.4** | **Ne peut pas accéder** aux tables protégées |

- Contournement pour un vieux runtime : cibler la policy sur un groupe précis et mettre le **principal du job dans `EXCEPT`**.
- **Policies sur des vues** : DBR **19+** ; pas sur les metric views ; au plus **5 policies empilées** par requête (table + vues), sinon échec.

| Quota | Limite |
|---|---|
| Policies par metastore (tous objets) | 10 000 |
| Policies attachées directement au metastore (Beta) | 100 |
| Par catalog / par schema | 100 |
| Par table | 50 |
| Principals par policy (`TO` + `EXCEPT`) | 20 |
| Conditions `MATCH COLUMNS` | 6 (row filter) / 3 (column mask) |

## Conflits et coexistence
- Pour un utilisateur et une table : **un seul row filter distinct** ; pour une colonne : **un seul masque distinct**.
- Plusieurs policies (ou policy + masque table) qui résolvent vers **la même UDF avec les mêmes arguments** : OK.
- **UDF différentes** : « Databricks blocks access and returns an error », même si le résultat serait identique.
- ABAC et masques/filtres au niveau table **peuvent coexister** sur une même table, avec cette règle de conflit.

## Limitations à connaître
- **MV et streaming tables** : le refresh évalue les policies sous l'identité du pipeline (owner / run-as). Si elle est visée, les données **stockées** sont définitivement masquées/filtrées → mettre cette identité dans `EXCEPT`.
- **OpenSharing** : une table (ou une vue qui la référence) protégée par ABAC ne se partage que si le **propriétaire du share est dans `EXCEPT`**. Les recipients peuvent appliquer leurs propres policies.
- **Clones** (deep/shallow) non supportés, sauf par un principal exempté de toutes les policies.
- **AI Search** : les policies de la table source ne s'appliquent pas à l'index ; exclure les colonnes masquées de la synchronisation.
- `CREATE OR REPLACE VIEW` efface les governed tags et policies attachées à la vue (sauf preview qui les préserve).
- Time travel sur tables ABAC : Beta.

## Les autres types de policies (approfondissement)

| Type | Rôle | Statut |
|---|---|---|
| **GRANT policies** | Accorder dynamiquement des privilèges selon les tags, sur **modèles et services IA** (pas sur les tables) ; n'apparaissent pas dans `SHOW GRANTS` ; ne peuvent qu'ajouter | GA (modèles, model services, MCP) ; Beta (agent services, skills) |
| **DENY policies** | Refuser `MANAGE ACCESS CONTROL` ; priment sur tout grant | Beta |
| **Identity attributes** | Filtrer/masquer selon des attributs IdP de l'utilisateur (département, pays) | Beta |
| **Service policies** | Garde-fous IA sur model/MCP services | — |

## Tableaux de comparaison / de décision

| | Masque / filtre **table** | **ABAC** | Vue dynamique |
|---|---|---|---|
| Scope | Une table | Catalog / schema / table + descendants | Une vue |
| Ciblage | Colonnes nommées | Colonnes **taguées** (dynamique) | Code de la vue |
| Tables futures | Non | **Oui** si taguées | Non |
| Qui gère | Propriétaire de la table / `MANAGE` | Propriétaire du catalog/schema / `MANAGE` | Propriétaire de la vue |
| Le propriétaire de la table peut retirer | Oui | **Non** | — |
| Exemptions | Logique dans l'UDF | Clause `EXCEPT` | Logique dans la vue |
| Compute | DBR 12.2+ (dedicated 15.4+) | Serverless ou DBR 16.4+ | Warehouse, standard, dedicated 15.4+ |

| Mot-clé dans l'énoncé | Réponse |
|---|---|
| « centralement », « à l'échelle », « toutes les colonnes PII », « tables futures », « les propriétaires ne doivent pas pouvoir retirer » | **ABAC** |
| « une table », « logique propre à cette table » | Masque / filtre table |
| « version transformée », « plusieurs tables sources », « partager » | Vue dynamique |

## Pièges d'examen
- Policy avec un tag **non gouverné** : ignorée.
- Job en DBR 15.4 qui échoue sur une table ABAC : runtime trop ancien → 16.4+, serverless ou `EXCEPT`.
- Penser que l'`EXECUTE` sur l'UDF est requis pour **lire** : il est requis pour **créer** la policy.
- Confondre `WHEN` (choisit les **tables**) et `MATCH COLUMNS` (choisit les **colonnes**).
- Oublier `ON COLUMN alias` dans un masque.
- Croire que `ALTER TABLE ... DROP MASK` retire une policy ABAC : la policy n'est pas sur la colonne, elle reste.
- Croire qu'une policy donne l'accès : il faut toujours `SELECT` + usage privileges.
- Deux policies avec des UDF différentes sur la même colonne pour un même utilisateur : accès **bloqué** (erreur), pas « la plus restrictive gagne ».
- MV rafraîchie par un pipeline dont l'identité est visée : données stockées masquées → `EXCEPT`.
- Penser que les DENY policies refusent `SELECT` : seulement `MANAGE ACCESS CONTROL` (Beta).
- Chercher un `ALTER POLICY` : remplacer avec `CREATE OR REPLACE POLICY`.

## Questions flash
1. Quels sont les deux ingrédients d'ABAC ?
<details><summary>Réponse</summary>

Des **governed tags** posés sur les objets/colonnes et une **policy** (`CREATE POLICY`) attachée à un catalog, un schema ou une table.
</details>

2. Différence entre `has_tag` et `has_tag_value` ?
<details><summary>Réponse</summary>

`has_tag('k')` : la clé est présente ; `has_tag_value('k','v')` : la paire clé/valeur exacte.
</details>

3. Quelle clause choisit les tables, laquelle choisit les colonnes ?
<details><summary>Réponse</summary>

`WHEN` filtre les tables ; `MATCH COLUMNS` repère les colonnes.
</details>

4. Quelle clause est obligatoire pour un masque mais pas pour un filtre ?
<details><summary>Réponse</summary>

`ON COLUMN alias`.
</details>

5. Combien de principals au maximum dans `TO` + `EXCEPT` ?
<details><summary>Réponse</summary>

20.
</details>

6. Quel compute faut-il pour lire une table protégée par ABAC ?
<details><summary>Réponse</summary>

Serverless, ou standard / dedicated en DBR 16.4+.
</details>

7. Quels privilèges pour créer une policy sur un schema ?
<details><summary>Réponse</summary>

`MANAGE` sur le schema (ou en être propriétaire) et `EXECUTE` sur l'UDF.
</details>

8. Les tags de table sont-ils hérités par les colonnes ?
<details><summary>Réponse</summary>

Non : les tables héritent des tags du catalog/schema, mais les tags de colonne doivent être posés directement.
</details>

9. Comment voir les policies héritées des parents sur une table ?
<details><summary>Réponse</summary>

`SHOW EFFECTIVE POLICIES ON TABLE <table>`.
</details>

10. Comment partager via OpenSharing une table protégée par ABAC ?
<details><summary>Réponse</summary>

Le propriétaire du share doit figurer dans la clause `EXCEPT` des policies concernées.
</details>

## Sources
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/core-concepts
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/policies
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/requirements
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/abac-vs-rls-cm
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/grant-policies
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/deny-policies
- https://docs.databricks.com/aws/en/admin/governed-tags/
- https://docs.databricks.com/aws/en/admin/governed-tags/manage-permissions
- https://docs.databricks.com/aws/en/database-objects/tags
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-aux-show-policies
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-drop-policy
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-information-schema
- https://www.databricks.com/blog/abac-row-filtering-and-column-masking-policies-governed-tags-and-data-classification-are-now
