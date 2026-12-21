# Privilèges Unity Catalog (GRANT / REVOKE / DENY) — Databricks DE Associate
> Fiche détaillée du sujet « Privilèges » de la mind map de [07 — Gouvernance et sécurité](../07-governance-security.md). Section(s) du guide officiel : 7 — Governance and Security, objectif 2 « Configure access controls using the UI and SQL by applying GRANT, REVOKE, and DENY privileges to principals (users, groups, and service principals) at appropriate levels of the security hierarchy ».

## L'essentiel en 5 lignes
- **Principe** : les droits UC sont **additifs** et **héritent vers le bas** ; sans grant pas d'accès, et **pas de `DENY`** : on n'accorde pas, on `REVOKE`, on filtre.
- **Lire une table = `USE CATALOG` + `USE SCHEMA` + `SELECT`** ; écrire = la même chose + `MODIFY`.
- Principals : utilisateur (email), **groupe de compte**, **service principal** (application ID) ; les groupes workspace-local, dont `users`, ne reçoivent rien.
- `MANAGE` gère droits, propriété et suppression **sans lire les données** ; **`ALL PRIVILEGES` n'inclut pas `MANAGE`**.
- Chaque objet a **un propriétaire** (le créateur au départ) ; transfert : `ALTER <type> <nom> OWNER TO <principal>`.

## Le modèle
- **Securable** : tout objet de la hiérarchie (metastore, catalog, schema, table, vue, volume, function, model, external location…).
- **Principal** : qui reçoit le droit (utilisateur, service principal, groupe).
- **Privilège** : ce qui est autorisé (`SELECT`, `MODIFY`, `CREATE TABLE`…).
- **Additif** : sans grant, pas d'accès. Les droits effectifs = grants directs + grants hérités des parents + grants reçus via les groupes (y compris imbriqués).
- **Usage privileges** : `USE CATALOG` et `USE SCHEMA` ne donnent **aucun accès aux données** (« USE CATALOG does not grant access to the catalog itself or to any specific objects within it ») mais sont **obligatoires** pour atteindre les objets.
- Exception : `MANAGE` n'exige pas les usage privileges **sur l'objet où il est accordé**, mais exige ceux des containers au-dessus. Les droits de lecture/écriture restent soumis aux usage privileges, même pour un détenteur de `MANAGE`.

## Les principals

| Principal | Comment le nommer dans le SQL | Remarques |
|---|---|---|
| Utilisateur | `` `alice@corp.com` `` | Backticks à cause du `@` |
| Service principal | `` `fab9e00e-ca35-11ec-9d64-0242ac120002` `` | **Application ID**, pas le nom d'affichage ; backticks à cause des tirets |
| Groupe de compte | `analysts` ou `` `data-eng` `` | Backticks si caractères spéciaux (tiret, espace) ; underscore OK sans |
| Tous les utilisateurs du compte | `` `account users` `` | Groupe racine du compte (espace → backticks) |
| `users`, `admins` | — | Groupes **workspace-local** : **impossible** de leur accorder des droits UC |

- « Workspace-local groups cannot be assigned to additional workspaces or granted privileges to securable objects. » Toujours utiliser des **groupes de compte** (créés dans la console du compte ou via SCIM/IdP).
- **Service principal** : identité non humaine pour les jobs, pipelines et outils CI/CD. Bonne pratique : les jobs de prod tournent sous un SP, et seules ces identités écrivent dans les tables de prod.
- **Bonne pratique** : accorder aux **groupes**, pas aux utilisateurs nominatifs ; confier la **propriété** des catalogs et schemas de prod à des groupes.

## Les privilèges à connaître
### Accès et lecture/écriture

| Privilège | Sur | Permet |
|---|---|---|
| `USE CATALOG` | Catalog | Traverser le catalog (obligatoire, pas d'accès aux données) |
| `USE SCHEMA` | Schema, catalog | Traverser le schema (obligatoire, pas d'accès aux données) |
| `BROWSE` | Catalog (pour les objets de données), external location | Découvrir les objets, voir leurs métadonnées et demander l'accès **sans** `USE CATALOG`/`USE SCHEMA` ni accès aux données. À accorder au niveau catalog ; Databricks recommande de le donner à `account users` |
| `SELECT` | Table, vue, MV (ou schema/catalog par héritage), share | Lire ; exige aussi `USE CATALOG` et `USE SCHEMA` |
| `MODIFY` | Table | `INSERT`, `UPDATE`, `DELETE`, `MERGE`, `ADD/ALTER/DROP COLUMN`, `SET TBLPROPERTIES`, `OPTIMIZE`, `VACUUM`, `MSCK` ; exige aussi **`SELECT`**, `USE SCHEMA`, `USE CATALOG` |
| `INSERT` / `UPDATE` / `DELETE` | Table | Variantes fines de `MODIFY` (**Beta**) ; ne couvrent pas `OPTIMIZE` ni `VACUUM` |
| `REFRESH` | Materialized view | Rafraîchir manuellement une MV |
| `READ VOLUME` / `WRITE VOLUME` | Volume (ou schema/catalog) | Lire / ajouter, modifier, supprimer des fichiers d'un volume |
| `EXECUTE` | Function, model (ou schema/catalog) | Appeler une UDF, charger un modèle ; voir leur définition |
| `APPLY TAG` | Table, vue, volume, MV, model, schema, catalog… | Poser et modifier des tags (+ `USE CATALOG`/`USE SCHEMA`) |

### Création

| Privilège | Sur | Permet |
|---|---|---|
| `CREATE CATALOG` | Metastore | Créer un catalog |
| `CREATE SCHEMA` | Catalog | Créer un schema (+ `USE CATALOG`) |
| `CREATE TABLE` | Schema, catalog | Créer une table **ou une vue** (+ `USE CATALOG`, `USE SCHEMA`) |
| `CREATE MATERIALIZED VIEW` | Schema, catalog | Créer une MV |
| `CREATE VOLUME` | Schema, catalog | Créer un volume |
| `CREATE FUNCTION` / `CREATE MODEL` | Schema, catalog | Créer une UDF / un registered model |
| `CREATE EXTERNAL TABLE` / `CREATE EXTERNAL VOLUME` / `CREATE MANAGED STORAGE` | External location | Voir [Hiérarchie](01-hierarchie-uc.md) |
| `READ FILES` / `WRITE FILES` | External location | Accès direct par chemin (à éviter pour les utilisateurs finaux) |

### Administration

| Privilège | Points clés |
|---|---|
| `MANAGE` | Gérer les privilèges, **transférer la propriété**, **renommer**, **supprimer** l'objet sans en être propriétaire. Hérité vers les enfants s'il est donné sur un catalog/schema. **Ne donne pas** les autres privilèges (pour lire, il faut s'accorder `SELECT`). **Pas inclus** dans `ALL PRIVILEGES` |
| `READ METADATA` | Voir les métadonnées réservées au propriétaire (grants, row filters, column masks, policies ABAC, définitions) sans lire les données. Enfant de `MANAGE`. Hérite depuis le metastore |
| `MANAGE ACCESS CONTROL` | Enfant de `MANAGE` ; ne peut pas être accordé seul, seulement **refusé** par une policy ABAC DENY (Beta) |
| `ALL PRIVILEGES` | Tous les privilèges applicables à l'objet et à ses enfants, évalués **au moment du contrôle**, **sauf** `MANAGE`, `READ METADATA`, `EXTERNAL USE SCHEMA`, `EXTERNAL USE LOCATION`. Ce n'est **pas** la propriété |
| `EXTERNAL USE SCHEMA` | Obtenir des identifiants temporaires pour lire les tables depuis un moteur externe (Unity REST / Iceberg REST). Hors `ALL PRIVILEGES` ; le propriétaire du schema ne l'a pas par défaut |

## Propriété (ownership)
- **Un seul propriétaire par objet** : utilisateur, service principal ou groupe. Le **créateur** est le propriétaire initial.
- Le propriétaire a **toutes les capacités** sur l'objet : lire, modifier, accorder/révoquer, transférer, supprimer. Il n'est pas pour autant marqué comme détenteur de `ALL PRIVILEGES` ou `MANAGE`.
- **La propriété n'hérite pas** : le propriétaire d'un schema n'est pas propriétaire des tables, mais il peut gérer leurs droits (et ceux du catalog peuvent gérer tout le contenu).
- **Transfert** : `ALTER <type> <nom> OWNER TO <principal>` par le propriétaire actuel, le propriétaire du container parent, un détenteur de `MANAGE`, ou un metastore admin.
- **Vues, fonctions, modèles** : seul un **metastore admin** peut transférer leur propriété à n'importe quel principal ; les autres ne peuvent la transférer qu'à eux-mêmes ou à un groupe dont ils sont membres (anti-escalade de privilèges).
- MV et streaming tables créées par un pipeline Lakeflow : on ne transfère pas leur propriété directement, on change le **run-as** du pipeline.
- Voir le propriétaire : `DESCRIBE <type> EXTENDED <nom>`.
```sql
ALTER CATALOG prod OWNER TO `platform_admins`;
ALTER SCHEMA prod.sales OWNER TO `sales_data_owners`;
ALTER TABLE prod.sales.orders OWNER TO `data_eng`;
ALTER VOLUME prod.raw.landing OWNER TO `data_eng`;
```

## Héritage : ce qui descend et ce qui ne descend pas

| Élément | Hérite vers les enfants ? |
|---|---|
| Privilège sur un **catalog** ou un **schema** (`SELECT`, `MODIFY`, `USE SCHEMA`, `READ VOLUME`, `EXECUTE`, `MANAGE`…) | **Oui**, objets présents et futurs |
| Privilège sur le **metastore** (`CREATE CATALOG`…) | **Non** (sauf `READ METADATA`) |
| Propriété | **Non** |
| Grant sur une table | Ne remonte pas vers le schema |
| Governed tags d'un catalog/schema | Oui, sauf vers les colonnes |

- **Choisir le bon niveau** : le niveau le plus haut qui correspond **exactement** au besoin. « Toutes les tables, y compris futures » → schema. Une table isolée → table. Jamais `ALL PRIVILEGES` sur un catalog pour lire.

## Syntaxe GRANT / REVOKE / SHOW GRANTS
```sql
-- GRANT privilege_types ON securable_object TO principal
GRANT USE CATALOG ON CATALOG main TO `analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA main.sales TO `analysts`;        -- tables présentes et futures
GRANT SELECT ON TABLE main.sales.orders TO `bi-team`;
GRANT SELECT ON VIEW main.sales.v_orders TO `bi-team`;              -- une vue : mot-clé VIEW
GRANT SELECT ON MATERIALIZED VIEW main.sales.mv_daily TO `bi-team`;
GRANT USE SCHEMA, SELECT, MODIFY ON SCHEMA main.silver
  TO `fab9e00e-ca35-11ec-9d64-0242ac120002`;                        -- service principal
GRANT CREATE TABLE ON SCHEMA main.sales TO `data_eng`;
GRANT READ VOLUME ON VOLUME main.raw.landing TO `data_eng`;
GRANT EXECUTE ON FUNCTION main.sec.mask_cc TO `data_eng`;
GRANT EXECUTE ON FUNCTION prod.ml.iris_model TO `ml-team`;          -- un modèle : syntaxe FUNCTION
GRANT MANAGE ON SCHEMA main.sales TO `sales_stewards`;
GRANT BROWSE ON CATALOG main TO `account users`;
GRANT CREATE CATALOG ON METASTORE TO `platform_admins`;

-- REVOKE privilege_types ON securable_object FROM principal
REVOKE SELECT ON TABLE main.sales.orders FROM `bi-team`;
REVOKE ALL PRIVILEGES ON SCHEMA main.sales FROM `old_team`;

-- SHOW GRANTS [principal] ON securable_object
SHOW GRANTS ON TABLE main.sales.orders;            -- tous les principals, droits hérités inclus
SHOW GRANTS `analysts` ON SCHEMA main.sales;       -- filtré sur un principal
```
- Formes de `securable_object` : `CATALOG`, `SCHEMA`, `[TABLE]` (mot-clé optionnel pour une table), `VIEW`, `MATERIALIZED VIEW`, `VOLUME`, `FUNCTION`, `EXTERNAL LOCATION`, `STORAGE CREDENTIAL`, `CONNECTION`, `METASTORE`… Pour une vue, écrire `ON VIEW`.
- `GRANT ALL PRIVILEGES ON TABLE t TO finance;` est valide mais rarement la bonne réponse.
- **`REVOKE` est idempotent** : il réussit même si le privilège n'avait pas été accordé.
- **`REVOKE` ne retire que ce qui a été accordé à ce principal, sur cet objet.** Un droit hérité du schema ou reçu via un groupe reste actif.
- **`SHOW GRANTS`** affiche les privilèges « inherited, denied, and granted » qui affectent l'objet. Colonnes : `principal`, `actionType`, `objectType` (où le droit est attaché, ex. `SCHEMA`/`DATABASE` pour un droit hérité), `objectKey`.
- Qui peut voir tous les grants : metastore admin, propriétaire de l'objet ou de son parent, `READ METADATA` ou `MANAGE`. Les autres ne voient que leurs propres droits.
- **Qui peut accorder** : propriétaire de l'objet, propriétaire du catalog/schema parent, détenteur de `MANAGE`, metastore admin.
- Partage : `GRANT SELECT ON SHARE s TO RECIPIENT r` (syntaxe distincte, voir [Audit et lineage](06-audit-et-lineage.md)).
- Le catalog `samples` est en lecture seule : aucun grant possible.

## Même chose dans l'UI
- Catalog Explorer → objet → onglet **Permissions** → *Grant* → principal (email ou groupe) → privilèges → *OK*. *Revoke* : sélectionner le privilège → *Revoke*.
- Grants au niveau metastore : icône engrenage → *Metastore* → *Permissions*.
- Même effet que le SQL ; `SHOW GRANTS` permet de vérifier.

## Privilèges par scénario

| Action | Privilèges minimum |
|---|---|
| Lire une table | `USE CATALOG` + `USE SCHEMA` + `SELECT` |
| Écrire (`INSERT`, `MERGE`…) | Les mêmes + `MODIFY` |
| Créer une table managée | `USE CATALOG` + `USE SCHEMA` + `CREATE TABLE` sur le schema |
| Créer une table externe | Les mêmes + `CREATE EXTERNAL TABLE` sur l'external location |
| Créer une vue | `USE CATALOG` + `USE SCHEMA` + `CREATE TABLE` + `SELECT` sur les tables sources |
| Interroger une vue | `SELECT` sur la vue + `USE CATALOG` + `USE SCHEMA` ; le **propriétaire de la vue** doit garder l'accès aux sources |
| Lire des fichiers d'un volume | `USE CATALOG` + `USE SCHEMA` + `READ VOLUME` |
| Appeler une UDF | `USE CATALOG` + `USE SCHEMA` + `EXECUTE` |
| Supprimer une table | Propriétaire ou `MANAGE` |
| Poser un row filter / masque sur une table existante | `EXECUTE` sur la fonction + usage privileges + propriétaire (ou `MANAGE` **et** `SELECT`) |
| Créer une policy ABAC | `MANAGE` (ou propriété) sur le catalog/schema/table + `EXECUTE` sur l'UDF |

## Les vues et les droits
- Interroger une vue : `SELECT` sur la vue + `USE CATALOG` + `USE SCHEMA`. Les contrôles portent sur la vue **et** sur ses sources.
- **Quels droits sur les sources ?** Sur SQL warehouse, compute standard, et compute dedicated DBR 15.4 LTS+ (avec fine-grained access control), UC vérifie les droits **du propriétaire de la vue** sur les sources. Sur dedicated DBR 15.3 et moins : propriétaire **et** utilisateur.
- Conséquence : on accorde `SELECT` sur la vue **sans** `SELECT` sur la table source (base des vues dynamiques). Si le propriétaire de la vue perd l'accès aux sources, la vue casse pour tout le monde.
- Créer une vue : `USE CATALOG` + `USE SCHEMA` + `CREATE TABLE` sur le schema, et `SELECT` (+ usage privileges) sur **chaque** table ou vue référencée.
- Modifier la définition d'une vue : **propriétaire** uniquement (`MANAGE` ne suffit pas). Supprimer une vue : propriétaire ou `MANAGE`.
- Transférer la propriété d'une vue à un groupe permet l'édition collaborative de sa définition.

## Le cas DENY

| Contexte | `DENY` ? |
|---|---|
| **Unity Catalog** | **Non supporté**. Modèle additif : ne pas accorder, `REVOKE`, row filter / column mask, ABAC |
| **Hive metastore legacy** (`hive_metastore`, table ACLs) | `DENY privilege ON objet TO principal` existe et **prime sur tout GRANT** (explicite ou hérité) ; s'annule par `REVOKE` |
| **Policies ABAC DENY** (UC, **Beta**) | Refusent uniquement `MANAGE ACCESS CONTROL` ; elles l'emportent sur tout grant, mais ne refusent ni `SELECT` ni `MODIFY` |

Réflexes d'examen :
- **Règle : si une option propose `DENY` en Unity Catalog, elle est fausse.** Pour restreindre : **ne pas accorder**, **`REVOKE`** (au niveau où le droit a été accordé), **row filter** ou **column mask**.
- « Empêcher Alice de lire une table alors que son groupe a `SELECT` sur le schema » → la sortir du groupe (ou restructurer les grants au niveau table), pas `DENY`, pas `REVOKE` au niveau table.
- « Cacher une colonne / des lignes » → column mask / row filter (voir [Masques et filtres](04-masques-et-filtres.md)).
- Question explicitement sur `hive_metastore` → `DENY` l'emporte.

## Rôles d'admin et droits implicites (rappel)
- **Metastore admin** : gère droits et propriété de **tout** objet du metastore (recommandé : un groupe).
- **Workspace admin** : propriétaire du workspace catalog ; peut créer des objets mais **pas** accorder de droits sur des objets existants qu'il ne possède pas (hors workspace catalog).
- **Account admin** : accède aux tables système par défaut ; nomme les metastore admins.
- Détails : [Hiérarchie](01-hierarchie-uc.md#rôles-dadministration).

## Voir les droits en SQL avec information_schema (approfondissement)
```sql
SELECT grantee, privilege_type, table_schema, table_name
FROM main.information_schema.table_privileges
WHERE table_schema = 'sales';
SELECT * FROM main.information_schema.schema_privileges;
SELECT * FROM system.information_schema.catalog_privileges;
```
- Limite connue : un détenteur de `MANAGE` ne voit pas tous les grants de l'objet dans `INFORMATION_SCHEMA`.

## Tableaux de comparaison / de décision

| Besoin | Bon grant |
|---|---|
| Un groupe lit toutes les tables d'un schema, y compris futures | `USE CATALOG` (catalog) + `USE SCHEMA, SELECT` (schema) |
| Un job écrit dans toutes les tables d'un schema | SP (application ID) : `USE CATALOG` + `USE SCHEMA, SELECT, MODIFY` sur le schema |
| Un groupe voit l'existence des tables sans les lire | `BROWSE` sur le catalog |
| Un steward gère les droits d'un schema sans lire les données | `MANAGE` sur le schema |
| Un analyste lit une vue sans voir la table source | `SELECT` sur la vue seulement (+ USE) |
| Une équipe crée ses tables dans un schema | `USE CATALOG` + `USE SCHEMA, CREATE TABLE` |

| | Propriétaire | `MANAGE` | `ALL PRIVILEGES` |
|---|---|---|---|
| Lire / écrire | Oui | **Non** (doit s'accorder `SELECT`) | Oui |
| Accorder des droits | Oui | Oui | Non |
| Transférer la propriété | Oui | Oui | Non |
| Supprimer l'objet | Oui | Oui | Non (sauf via `MANAGE`/propriété) |
| Combien par objet | Un seul | Plusieurs | Plusieurs |

## Pièges d'examen
- `SELECT` seul sans `USE CATALOG` et `USE SCHEMA` : `PERMISSION_DENIED`.
- `ALL PRIVILEGES` sur le catalog pour un besoin de lecture : viole le moindre privilège.
- Accorder à `users` (groupe workspace) : impossible dans UC ; utiliser un groupe de compte ou `account users`.
- Référencer un service principal par son nom d'affichage : il faut l'**application ID**.
- `REVOKE` au niveau table alors que le droit vient du schema ou d'un groupe : sans effet.
- `GRANT SELECT ... WHERE region = 'EU'` : `GRANT` n'a pas de clause `WHERE` → row filter.
- Croire que `MANAGE` permet de lire : non. Croire que `ALL PRIVILEGES` contient `MANAGE` : non.
- `DENY` dans UC : non supporté (hors policies ABAC DENY limitées à `MANAGE ACCESS CONTROL`).
- Oublier `SELECT` pour un job qui fait `MERGE` : `MODIFY` exige aussi `SELECT`.
- Accorder table par table quand le besoin dit « tables futures » : au niveau schema.
- Croire que `BROWSE` donne accès aux données : métadonnées seulement.

## Questions flash
1. Les trois privilèges minimum pour lire `main.sales.orders` ?
<details><summary>Réponse</summary>

`USE CATALOG` sur `main`, `USE SCHEMA` sur `main.sales`, `SELECT` sur la table (ou le schema).
</details>

2. Quels privilèges `ALL PRIVILEGES` exclut-il ?
<details><summary>Réponse</summary>

`MANAGE`, `READ METADATA`, `EXTERNAL USE SCHEMA`, `EXTERNAL USE LOCATION`.
</details>

3. Comment désigner un service principal dans un `GRANT` ?
<details><summary>Réponse</summary>

Par son application ID, entre backticks.
</details>

4. Peut-on accorder un privilège UC au groupe `users` ?
<details><summary>Réponse</summary>

Non : c'est un groupe workspace-local. Utiliser un groupe de compte ou `account users`.
</details>

5. Un groupe a `SELECT` sur le schema ; on fait `REVOKE SELECT ON TABLE` pour ce groupe. Lit-il encore la table ?
<details><summary>Réponse</summary>

Oui : le droit hérité du schema n'est pas touché.
</details>

6. Que permet `MANAGE` ?
<details><summary>Réponse</summary>

Gérer les privilèges, transférer la propriété, renommer et supprimer l'objet sans en être propriétaire. Pas d'accès aux données.
</details>

7. Quel privilège pour créer une vue dans un schema ?
<details><summary>Réponse</summary>

`CREATE TABLE` (couvre tables et vues), plus `USE CATALOG`, `USE SCHEMA` et `SELECT` sur les sources.
</details>

8. Qui peut transférer la propriété d'une vue à n'importe quel principal ?
<details><summary>Réponse</summary>

Seulement un metastore admin. Les autres ne peuvent la transférer qu'à eux-mêmes ou à un groupe dont ils sont membres.
</details>

9. Où `DENY` existe-t-il vraiment ?
<details><summary>Réponse</summary>

Dans le Hive metastore legacy (table ACLs), où il prime sur les GRANT. Dans UC, seules les policies ABAC DENY (Beta) refusent `MANAGE ACCESS CONTROL`.
</details>

10. `MODIFY` exige-t-il `SELECT` ?
<details><summary>Réponse</summary>

Oui : `MODIFY` exige aussi `SELECT` sur la table, `USE SCHEMA` et `USE CATALOG`.
</details>

## Points non confirmés
- Le mot-clé `TABLE` accepte-t-il aussi une vue (`GRANT SELECT ON TABLE <vue>`) ? La doc de `GRANT` n'a que des exemples `ON TABLE` sur des tables et ne le dit pas ; écrire `ON VIEW` pour une vue.

## Sources
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/ownership
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/admin-privileges
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/access-control/permissions-concepts
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/access-control/fine-grained-dml-privileges
- https://docs.databricks.com/aws/en/sql/language-manual/security-grant
- https://docs.databricks.com/aws/en/sql/language-manual/security-show-grant
- https://docs.databricks.com/aws/en/sql/language-manual/security-deny
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-principal
- https://docs.databricks.com/aws/en/views/
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/deny-policies
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/best-practices
- https://docs.databricks.com/aws/en/admin/users-groups/groups
