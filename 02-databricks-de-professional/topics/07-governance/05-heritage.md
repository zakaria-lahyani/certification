# L'héritage des permissions Unity Catalog — Databricks DE Professional
> Fiche détaillée du sujet « Heritage » de la mind map de [07 — Data Governance](../07-governance.md). Section(s) du guide officiel : **Section 7 — Data Governance** (« Demonstrate understanding of the Unity Catalog **permission inheritance model** as a mechanism for managing access control across catalogs, schemas, and objects »).

## L'essentiel en 5 lignes
- Un privilège accordé sur un **catalog** s'applique à tous ses schemas ; sur un **schema**, à toutes ses tables, vues, volumes, fonctions : **actuels et futurs**. Il faut toujours `USE CATALOG` + `USE SCHEMA` + le privilège objet (« All three are required »).
- **Metastore** : les grants **ne sont pas hérités** (ils servent à `CREATE CATALOG`…), sauf **`READ METADATA`**. Le catalog est le plus haut niveau d'héritage.
- **Pas de `DENY` sur les privilèges de données** : un droit hérité ne s'enlève pas au niveau enfant. Seule exception, en **Beta** : les **DENY policies** ABAC, limitées à `MANAGE ACCESS CONTROL`.
- **`REVOKE` vise la cible exacte** : il réussit même si rien n'avait été accordé, et ne touche ni au droit hérité du parent ni à celui reçu via un groupe. `SHOW GRANTS` montre les droits hérités ; `objectType` dit où ils sont posés.
- **Workspace binding** : un catalog lié à certains workspaces est refusé ailleurs **même avec des grants** ; une **vue** se lit avec `SELECT` sur la vue (+ 2 `USE`), les tables sous-jacentes étant vérifiées avec les droits du **propriétaire** de la vue (sauf compute dedicated **DBR ≤ 15.3**).

## Catalog vers schema vers objet
### La hiérarchie
```text
Metastore (un par région, rattaché au compte)     <- grants NON hérités (sauf READ METADATA)
└── Catalog                                       <- plus haut niveau d'héritage
    └── Schema
        ├── Table / View / Materialized view / Streaming table / Metric view
        ├── Volume
        ├── Function
        └── Model
Hors namespace : storage credentials, external locations, connections, shares, recipients, clean rooms
```
- « Privileges inherit downward through the object model hierarchy » : catalog → schemas → objets.
- Les objets hors namespace (external locations, storage credentials…) ont leurs propres grants, sans héritage depuis un catalog.

### Les 3 niveaux obligatoires
```sql
GRANT USE CATALOG ON CATALOG prod TO `analysts`;
GRANT USE SCHEMA  ON SCHEMA prod.gold TO `analysts`;
GRANT SELECT      ON TABLE prod.gold.sales TO `analysts`;
-- ou, en une instruction, par héritage :
GRANT USE CATALOG, USE SCHEMA, SELECT ON CATALOG prod TO `analysts`;
```
- « Having only the `SELECT` privilege on a table is not sufficient to read it. »
- `USE SCHEMA` accordé sur un **catalog** descend sur **tous les schemas**, actuels et futurs.
- Seuls les propriétaires de catalog/schema ou les détenteurs de `MANAGE` peuvent accorder les privilèges d'usage.
- Exceptions aux `USE` : **`BROWSE`** (aucun `USE` requis), **`MANAGE` sur un catalog** (aucun usage requis), propriétaire d'un catalog (aucun usage requis).

### Quels privilèges descendent ?
| Accordé sur un catalog ou un schema | S'applique à |
|---|---|
| `SELECT` | Tables **et vues** (actuelles et futures) |
| `MODIFY` | Tables |
| `EXECUTE` | Fonctions (et chargement de modèles) |
| `READ VOLUME` / `WRITE VOLUME` | Volumes |
| `REFRESH` | Materialized views (+ `USE CATALOG` / `USE SCHEMA`) |
| `APPLY TAG` | Tous les objets taguables du conteneur |
| `USE SCHEMA` (sur un catalog) | Tous les schemas du catalog |
| `READ METADATA` | Tous les objets contenus ; **descend aussi depuis le metastore** |
| `MANAGE` | Tous les objets enfants |
| `CREATE TABLE`, `CREATE VOLUME`, `CREATE FUNCTION`, `CREATE MATERIALIZED VIEW`, `CREATE SCHEMA`… | **Créer** dans le conteneur ; **aucun** accès aux objets existants |
| `BROWSE` | Accordé au catalog, couvre tous ses objets ; non accordable sur une table |

- `ALL PRIVILEGES` sur un catalog = tous les privilèges applicables, hérités ; il **exclut** `MANAGE`, `READ METADATA`, `EXTERNAL USE SCHEMA`, `EXTERNAL USE LOCATION`.
- **`EXTERNAL USE SCHEMA`** (credential temporaire pour un moteur externe) : hors `ALL PRIVILEGES`, absent par défaut chez les propriétaires de schema, accordable **seulement par le propriétaire du catalog**.
- **Privilèges composites** : `MANAGE` a pour enfants `READ METADATA` et `MANAGE ACCESS CONTROL`. « Composite and child privileges are granted and revoked independently » : révoquer `MANAGE` ne retire pas un `READ METADATA` accordé explicitement.

## Objets futurs inclus
- « that privilege automatically applies to **all current and future child objects** ».
- Une table créée **après** un `GRANT SELECT ON SCHEMA` est lisible immédiatement par le bénéficiaire, sans nouveau grant.
- Conséquence production : accorder au **schema** (ou au catalog) plutôt que table par table évite les oublis quand un pipeline crée une nouvelle table.
- Revers : un `GRANT SELECT ON CATALOG prod` donne accès à toute table future de `prod`, y compris une table sensible ajoutée plus tard. Isoler les données sensibles dans un **schema** (ou catalog) dédié.
- Les refus des **DENY policies** héritent de la même façon (« Denials inherit downward the same way ») ; même règle pour les droits donnés par des **ABAC GRANT policies** (à vérifier).

```sql
GRANT USE CATALOG, USE SCHEMA, SELECT ON CATALOG lab TO `lab_readers`;
CREATE TABLE lab.gold.refunds (refund_id BIGINT, amount DECIMAL(10,2));  -- créée APRÈS
SHOW GRANTS `lab_readers` ON TABLE lab.gold.refunds;
-- principal     actionType   objectType  objectKey
-- lab_readers   SELECT       CATALOG     lab
-- lab_readers   USE SCHEMA   CATALOG     lab
-- lab_readers   USE CATALOG  CATALOG     lab
```

## Metastore non hérité
- « Privileges granted on a metastore **do not inherit** to child objects. » Ils contrôlent des opérations du metastore : `CREATE CATALOG`, `CREATE EXTERNAL LOCATION`, `CREATE CONNECTION`, `CREATE SHARE`…
- **Exception** : « When granted on a metastore, `READ METADATA` inherits down to all objects in the metastore. »
- Accorder ou révoquer sur le metastore : **metastore admin** ou **account admin** ; syntaxe sans nom (`GRANT CREATE CATALOG ON METASTORE TO ...`).
- Piège classique : `GRANT SELECT ON METASTORE` pour couvrir tous les catalogs → ne donne rien sur les tables. Accorder catalog par catalog.

## Pas de DENY
### Le modèle de GRANT est additif
- Les droits effectifs = **union** des grants directs, hérités (catalog, schema) et reçus via les **groupes** (y compris imbriqués), plus la propriété.
- Il n'existe **pas** de `DENY SELECT` : on ne peut pas « soustraire » une table d'un grant de schema.
- Exclure une table d'un grant hérité :
  1. Ne pas accorder au niveau parent : accorder **table par table** (ou vue par vue).
  2. **Déplacer** la table dans un autre schema (ou catalog) sans le grant.
  3. Protéger les lignes/colonnes par un **row filter** / **column mask** ou une politique ABAC ([06/03](../06-security-compliance/03-abac.md)).

### Les DENY policies (Beta) : l'exception
- « A DENY policy explicitly denies Unity Catalog privileges to principals on securable objects whose governed tags match a condition. »
- **Un seul privilège refusable** : **`MANAGE ACCESS CONTROL`** (« can be denied, but not granted »). Pas de DENY de `SELECT` ou `MODIFY`.
- Prime sur tout grant (hérité, de groupe, propriété) ; **hérité vers le bas** ; ne dépend pas d'un grant existant ; **metastore admins exemptés**.
- SQL : DBR **18 LTS+** ; aussi REST API, Catalog Explorer, Terraform, SDK.
```sql
CREATE POLICY no_acl_on_pii
ON CATALOG prod
TO `data_eng`
DENY MANAGE ACCESS CONTROL
FOR TABLE
WHEN has_tag_value('sensitivity', 'restricted');
```
- Effet : les détenteurs de `MANAGE` (ou propriétaires) ne peuvent plus accorder de droits, transférer la propriété ni régler les destinations d'access request sur les tables `restricted`.

## REVOKE cible exacte
- « A `REVOKE` statement **succeeds even if the specified privileges were not granted** in the first place. »
- `REVOKE` retire un privilège **posé explicitement** sur **cet objet** pour **ce principal**. Il ne touche pas :
  - au privilège hérité d'un **schema** ou d'un **catalog** ;
  - au privilège reçu via un **groupe** dont l'utilisateur est membre ;
  - à la **propriété**.

```sql
-- analysts a SELECT sur le catalog prod
REVOKE SELECT ON TABLE prod.hr.salaries FROM `analysts`;   -- succès, sans effet
SHOW GRANTS `analysts` ON TABLE prod.hr.salaries;          -- SELECT toujours là, objectType = CATALOG
```
- Diagnostic d'un droit « fantôme » : `SHOW GRANTS ON TABLE t` puis lire **`objectType`** / **`objectKey`** pour trouver où le droit est posé, et révoquer **à ce niveau**.
- Pour un utilisateur dans un groupe : `SHOW GRANTS` sans principal liste les groupes ; retirer l'utilisateur du groupe ou révoquer au groupe.

### SHOW GRANTS
```sql
SHOW GRANTS [ principal ] ON securable_object
-- colonnes : principal, actionType, objectType, objectKey
```
- « Displays all privileges (**inherited, denied, and granted**) that affect the securable object. »
- Qui peut l'exécuter : **workspace admin**, **propriétaire**, détenteur de **`READ METADATA`** ou **`MANAGE`** (avec les usages sur les parents), ou l'utilisateur nommé dans `principal` (ses propres droits).
- `objectType` = `CATALOG`, `SCHEMA`, `TABLE`… : si différent de l'objet interrogé, le droit est **hérité**.

## Workspace binding
- Par défaut, un catalog est **`OPEN`** : accessible depuis **tous** les workspaces rattachés au metastore.
- `ISOLATED` + liaisons : « Access from an unbound workspace is **denied, even for users with explicit privilege grants** on the catalog. » Le binding **prime** sur les grants.
- Liaison **en lecture seule** possible (`BINDING_TYPE_READ_ONLY`) : toutes les écritures depuis ce workspace sont bloquées.
- Le **workspace catalog** créé avec un nouveau workspace est lié **à ce seul workspace** par défaut.
- Objets liables : **catalogs**, **external locations**, **storage credentials**, **service credentials**.
- Configurer : metastore admin, propriétaire du catalog ou **`MANAGE`** sur le catalog (`MANAGE ACCESS CONTROL` couvre les bindings) ; voir les liaisons : `READ METADATA`.
```bash
databricks catalogs update prod --isolation-mode ISOLATED
databricks workspace-bindings update-bindings catalog prod --json '{
  "add": [{"workspace_id": 1234567890, "binding_type": "BINDING_TYPE_READ_ONLY"}]}'
databricks workspace-bindings get-bindings catalog prod
```
- UI : catalog → onglet **Workspaces** → décocher *All workspaces have access* → **Assign to workspaces**.
- Cas d'usage : catalog `prod` accessible en écriture depuis le workspace de prod, en lecture seule depuis celui des analystes, invisible depuis dev.

## Vue : droits du propriétaire
- Lire une vue : **`SELECT` sur la vue** + `USE CATALOG` + `USE SCHEMA` de la vue. **Aucun** droit requis sur les tables sous-jacentes.
- Sur SQL warehouse, compute **standard**, compute dedicated **DBR 15.4 LTS+** (fine-grained access control) : UC vérifie les droits du **propriétaire de la vue** sur les données sous-jacentes.
- Exception : compute **dedicated en DBR 15.3 et moins** : le lecteur doit aussi avoir `SELECT` sur toutes les tables et vues référencées.
- « The view owner must maintain permissions on the underlying data » : si le propriétaire perd son `SELECT` (départ, retrait d'un groupe), la vue **casse pour tous**. D'où la propriété à un **groupe** ou un **service principal** ([06 — Propriété](06-propriete.md)).
- Conséquence d'héritage : `SELECT` sur le schema `gold` couvre les **vues** de `gold` ; il ne donne **rien** sur le schema `silver` des tables sources, et n'en a pas besoin.
- Pattern : exposer des **vues gold** aux analystes, garder `silver` fermé.

## Tableaux de comparaison / de décision
| Grant | Effet |
|---|---|
| `GRANT USE CATALOG, USE SCHEMA, SELECT ON CATALOG prod TO analysts` | Toutes les tables et vues de tous les schemas de `prod`, actuels et futurs |
| `GRANT USE SCHEMA, SELECT ON SCHEMA prod.gold TO analysts` (+ `USE CATALOG`) | Toutes les tables et vues de `prod.gold`, actuelles et futures |
| `GRANT SELECT ON TABLE prod.gold.sales TO analysts` | Cette table seulement (`USE` requis au-dessus) |
| `GRANT CREATE TABLE ON SCHEMA prod.sandbox TO data_eng` | Créer ; le créateur devient propriétaire de ses tables |
| `GRANT MANAGE ON SCHEMA prod.gold TO leads` | Gérer les droits de tous les objets du schema, sans données |
| `` GRANT BROWSE ON CATALOG prod TO `account users` `` | Métadonnées de tout le catalog |
| `GRANT READ METADATA ON METASTORE TO auditors` | Métadonnées de **tout** le metastore (seul grant de metastore hérité) |
| `GRANT SELECT ON METASTORE ...` | Rien sur les tables |

| Symptôme | Cause probable |
|---|---|
| Accès refusé depuis un workspace, OK depuis un autre | **Workspace binding** |
| `REVOKE` sur une table sans effet | Droit hérité ou via un groupe |
| Nouvelle table lisible sans grant | Héritage du schema/catalog (objets futurs) |
| Vue cassée pour tous les lecteurs | Le propriétaire a perdu l'accès aux tables sources |
| `SELECT` sur la table mais requête refusée | Manque `USE SCHEMA` / `USE CATALOG` |
| Analyste sur cluster dedicated DBR 14.3 refusé sur une vue | Doit aussi avoir `SELECT` sur les tables sous-jacentes |

## Pièges d'examen
- **« Le grant ne couvre que les tables existantes »** : faux, objets futurs inclus.
- **`SELECT` sur le metastore** pour tous les catalogs : non hérité.
- **`REVOKE` table pour exclure une table d'un grant de schema** : réussit sans effet.
- **« Le `REVOKE` échoue car rien n'était accordé »** : non, il réussit.
- **« UC a un `DENY SELECT` »** : non ; les DENY policies (Beta) ne refusent que `MANAGE ACCESS CONTROL`.
- **`ALL PRIVILEGES` inclut `MANAGE`** : non (ni `READ METADATA`, ni `EXTERNAL USE SCHEMA`).
- **`CREATE TABLE` sur un schema permet de lire ses tables** : non.
- **Ajouter des grants pour résoudre un refus depuis un workspace non lié** : le binding prime.
- **Donner `SELECT` sur silver pour lire une vue gold** : inutile (sauf dedicated DBR ≤ 15.3).
- **Révoquer `MANAGE` retire le `READ METADATA` accordé explicitement** : non, composite et enfants sont indépendants.

## Questions flash
1. Un `GRANT SELECT ON SCHEMA s` couvre-t-il une table créée demain dans `s` ?
<details><summary>Réponse</summary>

Oui : l'héritage couvre les objets **actuels et futurs**.
</details>

2. Quel est le seul privilège accordé sur le metastore qui descend vers les objets ?
<details><summary>Réponse</summary>

**`READ METADATA`**.
</details>

3. `REVOKE SELECT ON TABLE t FROM g` alors que `g` a `SELECT` sur le catalog : résultat ?
<details><summary>Réponse</summary>

L'instruction **réussit**, et `g` peut **toujours** lire `t` par héritage.
</details>

4. Dans `SHOW GRANTS ON TABLE t`, comment savoir qu'un droit est hérité ?
<details><summary>Réponse</summary>

La colonne **`objectType`** vaut `CATALOG` ou `SCHEMA` (et `objectKey` nomme le parent).
</details>

5. Comment exclure une table sensible d'un `SELECT` accordé sur son schema ?
<details><summary>Réponse</summary>

Pas de DENY : la déplacer dans un autre schema, ou accorder table par table au lieu du schema, ou la protéger par filtre/masque.
</details>

6. Quel privilège une DENY policy peut-elle refuser ?
<details><summary>Réponse</summary>

Seulement **`MANAGE ACCESS CONTROL`** (Beta, DBR 18 LTS+ en SQL), selon une condition sur des governed tags.
</details>

7. Un utilisateur a `SELECT` sur le catalog `finance` mais est refusé depuis le workspace `ws-bi`. Pourquoi ?
<details><summary>Réponse</summary>

Le catalog est **`ISOLATED`** et non lié à `ws-bi` : le binding prime sur les grants.
</details>

8. Quels droits pour lire une vue gold sur un SQL warehouse ?
<details><summary>Réponse</summary>

`SELECT` sur la vue + `USE CATALOG` + `USE SCHEMA` ; les tables sources sont vérifiées avec les droits du **propriétaire** de la vue.
</details>

9. Sur quel compute le lecteur d'une vue doit-il aussi avoir `SELECT` sur les tables sous-jacentes ?
<details><summary>Réponse</summary>

Compute **dedicated** en **DBR 15.3 et moins**.
</details>

10. Qui peut exécuter `SHOW GRANTS ON TABLE t` pour voir tous les droits ?
<details><summary>Réponse</summary>

Workspace admin, propriétaire, ou détenteur de `MANAGE` ou `READ METADATA` sur l'objet (avec les usages sur les parents) ; sinon on ne voit que ses propres droits.
</details>

## Sources
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/access-control/permissions-concepts — héritage actuel et futur, metastore non hérité sauf `READ METADATA`, denials héritées, composite/enfants, 3 niveaux requis, `MANAGE`
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges — description des privilèges, exclusions d'`ALL PRIVILEGES`, `EXTERNAL USE SCHEMA`, `REFRESH`, `USE SCHEMA` sur catalog
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/ — qui accorde, grants de metastore
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/deny-policies — DENY policies Beta, `MANAGE ACCESS CONTROL`, syntaxe, DBR 18 LTS
- https://docs.databricks.com/aws/en/sql/language-manual/security-revoke — `REVOKE` réussit même sans grant préalable
- https://docs.databricks.com/aws/en/sql/language-manual/security-show-grant — colonnes, droits hérités affichés, qui peut l'exécuter
- https://docs.databricks.com/aws/en/catalogs/binding — `OPEN` / `ISOLATED`, refus malgré grants, lecture seule, CLI, objets liables
- https://docs.databricks.com/aws/en/views/ — droits pour lire une vue, propriétaire vérifié, exception dedicated DBR 15.3
