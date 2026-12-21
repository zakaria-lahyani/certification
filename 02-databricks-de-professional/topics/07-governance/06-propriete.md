# Propriété et MANAGE — Databricks DE Professional
> Fiche détaillée du sujet « Propriete » de la mind map de [07 — Data Governance](../07-governance.md). Section(s) du guide officiel : **Section 7 — Data Governance** (« ... the Unity Catalog permission inheritance model as a mechanism for managing access control across catalogs, schemas, and objects »).

## L'essentiel en 5 lignes
- Tout securable UC a **un seul propriétaire** ; « The principal that creates an object becomes its initial owner ». Le propriétaire a **tous les privilèges** sur l'objet (sans `ALL PRIVILEGES` explicite) et peut accorder des droits.
- « **Ownership doesn't inherit downward** » : posséder le catalog ne rend pas propriétaire des schemas ou tables ; mais le propriétaire d'un conteneur reçoit **`MANAGE` sur tous les enfants**, actuels et futurs.
- **`MANAGE`** : gérer les droits, **transférer la propriété**, **supprimer** l'objet sans en être propriétaire ; **hérité** depuis un catalog ou schema ; **aucun accès aux données** (il peut s'accorder `SELECT`) ; **hors `ALL PRIVILEGES`**.
- Transfert : `` ALTER <type> <nom> OWNER TO `groupe` `` par le propriétaire, le propriétaire du conteneur, un détenteur de `MANAGE` ou un metastore admin. **Vue, fonction, modèle** : seul un **metastore admin** transfère vers n'importe qui ; les autres seulement vers **eux-mêmes ou un groupe dont ils sont membres**. **Share** : metastore admin seulement.
- Bonne pratique : propriété à un **groupe** ou à un **service principal** pour éviter les objets orphelins et les vues cassées ; MV/ST de **pipelines** : changer le **run-as** du pipeline (pas d'`OWNER TO`).

## Créateur propriétaire
### Qui possède quoi
| Objet | Propriétaire initial |
|---|---|
| Table, vue, volume, fonction, schema, catalog… | Le principal qui l'a **créé** (utilisateur, SP) |
| Table créée par un **job** | Le *Run as* du job (utilisateur ou service principal) |
| MV / streaming table d'un **pipeline Lakeflow** | Le **run-as** du pipeline (devient propriétaire à la prochaine mise à jour s'il change) |
| MV / ST créée en **Databricks SQL** | Le créateur ; transférable |
| **Workspace catalog** | Les **workspace admins** (groupe local du workspace) |
| Metastore | Metastore admin(s) ; `OWNER TO` non supporté pour `METASTORE` |

- Voir le propriétaire : `DESCRIBE <type> EXTENDED <nom>` (ligne *Owner*), Catalog Explorer, `information_schema` (`tables.table_owner`, `schemata.schema_owner`, `volumes.volume_owner`). « Any user with the `BROWSE` privilege on the object or a parent of the object can view the object owner. »

### Ce que donne la propriété
- « Object owners have all privileges on that object, including the ability to grant privileges to other principals. »
- Actions réservées au propriétaire (ou `MANAGE`) : `GRANT` / `REVOKE`, `ALTER ... OWNER TO`, `DROP`, configurer les destinations d'access request, row filters / column masks (à vérifier selon l'objet).
- Actions **réservées au propriétaire** (pas `MANAGE`) : commenter une **vue** ou une **MV**, modifier la définition d'une vue (`CREATE OR REPLACE VIEW`), commentaires IA sur vue/MV ([01 — Commentaires](01-commentaires.md)), commenter un share, recipient ou provider.
- La propriété **ne contourne pas** :
  - le **workspace binding** d'un catalog ;
  - `ASSIGN` pour poser un governed tag ([03](03-governed-tags.md)) ;
  - les privilèges exclus par nature : les propriétaires de schema n'ont **pas** `EXTERNAL USE SCHEMA` par défaut, ceux d'external location pas `EXTERNAL USE LOCATION`.
- Owning a **catalog** « requires no usage privileges » ; mais pour **lire** une table d'un schema qu'on ne possède pas, le propriétaire du catalog doit s'accorder `SELECT` (il a `MANAGE` sur les enfants, pas leurs données, à vérifier pour le détail des `USE`).

## Non héritée
- « Ownership doesn't inherit downward in Unity Catalog. For example, if you own a catalog, you don't automatically own the child schemas within the catalog. »
- Mais : « you do automatically get the **`MANAGE` privilege on all new and existing child objects** » : le propriétaire d'un catalog ou d'un schema peut **gérer** (accorder, transférer, supprimer) les objets enfants **sans en être propriétaire**.
- Qui peut accorder des privilèges sur un objet : son **propriétaire**, le **propriétaire du catalog ou schema** qui le contient, un détenteur de **`MANAGE`**, un **metastore admin**.
- Scénario type :
```sql
-- Alice possède le catalog sandbox ; Bob (CREATE TABLE sur sandbox.exp) crée t1
DESCRIBE TABLE EXTENDED sandbox.exp.t1;            -- Owner = bob@x.com
-- Bob quitte l'entreprise : Alice, propriétaire du catalog, peut agir
ALTER TABLE sandbox.exp.t1 OWNER TO `data-eng`;     -- autorisé (MANAGE hérité)
```
- Un grant au niveau catalog (`ALL PRIVILEGES`, `CREATE TABLE`…) ne rend **jamais** propriétaire des nouvelles tables : c'est le **créateur** qui l'est.

## MANAGE hérité sans données
### Owner contre MANAGE
| | Owner | `MANAGE` |
|---|---|---|
| Nombre par objet | **Un seul** | Autant de principaux que voulu |
| Hérité vers les enfants | **Non** (mais donne `MANAGE` sur les enfants) | **Oui** |
| Accès aux données | **Oui** (tous les privilèges sur l'objet) | **Non** : doit s'accorder `SELECT` / `MODIFY` |
| Gérer les grants | Oui | Oui |
| Transférer la propriété | Oui | Oui (vue/fonction/modèle : vers soi ou un de ses groupes) |
| Supprimer l'objet | Oui | Oui |
| Inclus dans `ALL PRIVILEGES` | Sans objet | **Non** |
| Usages requis | Catalog : aucun | Catalog : **aucun** ; schema : `USE CATALOG` ; objet : `USE CATALOG` + `USE SCHEMA` |

- « If `MANAGE` is granted on a container object, the user also gets `MANAGE` on all child objects. »
- « Users with `MANAGE` can explicitly grant themselves data access privileges such as `SELECT` » : `MANAGE` n'est pas une barrière de sécurité contre la lecture, c'est une **délégation d'administration**, tracée dans l'audit.
- `MANAGE` est **composite** : enfants **`READ METADATA`** (voir toutes les métadonnées, `SHOW GRANTS`) et **`MANAGE ACCESS CONTROL`** (gérer droits, propriété, politiques ABAC, destinations d'access request, workspace bindings sur un catalog). `MANAGE ACCESS CONTROL` peut être **refusé** par une DENY policy (Beta), pas accordé.
- Les données d'accès (`SELECT`, `MODIFY`) exigent toujours `USE CATALOG` + `USE SCHEMA`, même pour un détenteur de `MANAGE`.

```sql
-- Les leads gèrent les droits du schema gold sans lire les données par défaut
GRANT USE CATALOG ON CATALOG prod TO `gold_leads`;
GRANT MANAGE ON SCHEMA prod.gold TO `gold_leads`;
SHOW GRANTS `gold_leads` ON TABLE prod.gold.orders;   -- MANAGE, objectType = SCHEMA
```

### Quand préférer MANAGE à un transfert de propriété
| Besoin | Choix |
|---|---|
| Plusieurs équipes doivent administrer les droits d'un schema | `MANAGE` sur le schema à chaque groupe |
| Une équipe doit « posséder » durablement un objet | Transférer la propriété à **son groupe** |
| Un admin de plateforme doit pouvoir nettoyer partout | `MANAGE` sur le catalog (ou metastore admin) |
| Un auditeur doit voir les droits sans pouvoir les changer | `READ METADATA`, pas `MANAGE` |
| Un lead doit lire **et** administrer | `MANAGE` + `SELECT` (ou il s'accorde `SELECT`) |

## Transfert à un groupe
### Syntaxe
```sql
ALTER <securable-type> <securable-name> OWNER TO <principal>;

ALTER CATALOG prod OWNER TO `platform-admins`;
ALTER SCHEMA prod.gold OWNER TO `data-eng`;
ALTER TABLE prod.gold.orders OWNER TO `data-eng`;          -- DBR 11.3 LTS+
ALTER VIEW prod.gold.v_sales OWNER TO `data-eng`;
ALTER VOLUME prod.raw.landing OWNER TO `ingestion-sp`;     -- service principal (application ID)
```
- `METASTORE` non supporté par cette commande.
- Principal : utilisateur (email), **groupe de compte**, **service principal** (application ID), entre backticks.

### Qui peut transférer
| Objet | Qui | Vers qui |
|---|---|---|
| Table, schema, catalog, volume… | Propriétaire actuel, **propriétaire du conteneur** (catalog pour un schema, schema pour une table), détenteur de **`MANAGE`**, **metastore admin** | N'importe quel principal |
| **Vue, fonction, modèle** | **Metastore admin** | N'importe quel utilisateur, SP ou groupe |
| Vue, fonction, modèle | Propriétaire actuel ou `MANAGE` | **Soi-même** ou un **groupe dont on est membre** (anti-escalade de privilèges) |
| **Share** (OpenSharing) | **Metastore admin** seulement | — |
| MV / ST de **pipeline Lakeflow** | Pas d'`OWNER TO` | Changer le **run-as** du pipeline ; il devient propriétaire à la prochaine mise à jour |
| Metric view **matérialisée** | Tous, **metastore admins compris** | Soi-même, un groupe dont on est membre (ou avec *Assume*), un SP dont on a le rôle *Service Principal User* |

- Pourquoi la restriction sur les vues et fonctions : une vue s'exécute avec les droits de son **propriétaire** ([05 — Héritage](05-heritage.md)) ; transférer une vue à un principal très privilégié reviendrait à lui emprunter ses droits.

### Pourquoi un groupe ou un service principal
- **Objets orphelins** : quand un utilisateur part, ses objets gardent un propriétaire inactif (à vérifier : comportement exact à la suppression de l'utilisateur) ; seul un propriétaire de conteneur, un `MANAGE` ou un metastore admin peut alors les reprendre.
- **Vues cassées** : la vue se lit avec les droits du propriétaire ; s'il perd l'accès aux tables, la vue casse pour tous.
- **Édition collaborative** : « Transferring ownership of a view or metric view to a group enables collaborative editing », tandis que l'accès aux données reste limité à ce que le **groupe** peut voir.
- **Production** : jobs et pipelines en *Run as* **service principal** → les tables créées appartiennent au SP, stable et non nominatif ([01/06 — Jobs](../01-code-python-sql/06-jobs.md), [06/01 — Moindre privilège UC](../06-security-compliance/01-moindre-privilege-uc.md)).
- Utiliser des **groupes de compte** (pas des groupes locaux de workspace) pour les grants et la propriété UC.

### Gouverner la propriété à l'échelle
```sql
-- Objets de prod encore possédés par des personnes (emails)
SELECT table_schema, table_name, table_owner
FROM prod.information_schema.tables
WHERE table_owner LIKE '%@%';

SELECT schema_name, schema_owner
FROM prod.information_schema.schemata
WHERE schema_owner LIKE '%@%';
```
```sql
-- Vues possédées par des personnes : risque de vue cassée au départ du propriétaire
SELECT table_schema, table_name, table_owner
FROM prod.information_schema.tables
WHERE table_type = 'VIEW' AND table_owner LIKE '%@%';

-- Tous les catalogs du metastore d'un coup
SELECT table_catalog, count(*) AS objets_nominatifs
FROM system.information_schema.tables
WHERE table_owner LIKE '%@%'
GROUP BY table_catalog;
```

### Cas de production : reprendre les objets d'un partant
1. **Inventaire** : requêtes ci-dessus filtrées sur `table_owner = 'bob@x.com'` (et `schema_owner`, `volume_owner`).
2. **Qui agit** : le propriétaire du schema ou du catalog (il a `MANAGE` sur les enfants), un détenteur de `MANAGE`, ou un metastore admin.
3. **Tables, volumes, schemas** : `` ALTER TABLE ... OWNER TO `data-eng` `` par lot (script SQL ou notebook qui boucle sur l'inventaire).
4. **Vues, fonctions, modèles** : si l'acteur n'est pas metastore admin, il ne peut transférer que vers **lui-même** ou un **groupe dont il est membre** : choisir un groupe dont il fait partie, ou passer par un metastore admin.
5. **MV / ST de pipelines** : changer le **run-as** du pipeline (idéalement un SP), puis lancer une mise à jour.
6. **Jobs** : basculer leur *Run as* vers un SP pour que les futures tables naissent avec un propriétaire stable.
7. **Vérifier** : `DESCRIBE TABLE EXTENDED`, puis tester une vue avec un compte lecteur.

- Les automatisations de governed tags (Beta) ont le critère *owner* : ex. signaler les tables possédées par un individu ([03](03-governed-tags.md)).
- Audit : `system.access.audit` trace les changements de propriété et de grants (à vérifier pour le nom exact des actions).

## Tableaux de comparaison / de décision
| Situation | Action |
|---|---|
| Un ingénieur part, ses 200 tables en prod lui appartiennent | Le propriétaire du schema/catalog, un `MANAGE` ou un metastore admin transfère à un groupe |
| Éviter ce problème à l'avenir | Jobs en *Run as* SP ; `ALTER ... OWNER TO` un groupe après création |
| Changer le propriétaire d'une MV de pipeline | Changer le **run-as** du pipeline |
| Donner une vue à l'équipe BI pour qu'elle l'édite | Transférer au **groupe** BI (le transféreur doit en être membre, sinon metastore admin) |
| Un lead doit gérer les droits sans être propriétaire | `MANAGE` sur le schema |
| Supprimer un objet sans en être propriétaire | `MANAGE` (ou propriétaire du conteneur) |
| Empêcher propriétaires et `MANAGE` de changer les droits des tables `restricted` | DENY policy sur `MANAGE ACCESS CONTROL` (Beta, [05](05-heritage.md)) |

| Question | Réponse courte |
|---|---|
| Combien de propriétaires ? | Un |
| Propriété héritée ? | Non |
| `MANAGE` hérité ? | Oui |
| `MANAGE` lit les données ? | Non (mais peut s'accorder `SELECT`) |
| `ALL PRIVILEGES` contient `MANAGE` ? | Non |
| Propriétaire de catalog = `MANAGE` sur les enfants ? | Oui |

## Pièges d'examen
- **« Un grant sur le catalog rend propriétaire des nouvelles tables »** : non, le créateur est propriétaire.
- **« Le propriétaire du catalog est propriétaire de toutes les tables »** : non, mais il a `MANAGE` sur elles.
- **`MANAGE` pour un lead qui doit lire** : `MANAGE` ne donne pas `SELECT`.
- **`ALL PRIVILEGES` pour déléguer l'administration** : n'inclut pas `MANAGE`.
- **`ALTER MATERIALIZED VIEW ... OWNER TO` sur une MV de pipeline** : impossible ; changer le run-as.
- **Un détenteur de `MANAGE` transfère une vue à un groupe dont il n'est pas membre** : refusé ; seul un metastore admin le peut.
- **Transférer un share** sans être metastore admin : refusé.
- **Propriété nominative en production** : objets orphelins et vues cassées au départ de la personne.
- **« Supprimer l'utilisateur supprime ses tables »** : non, les objets restent (propriétaire à réattribuer, à vérifier).
- **Propriétaire d'une table qui pose un governed tag sans `ASSIGN`** : refusé.

## Questions flash
1. Qui est propriétaire d'une table créée par un job en *Run as* service principal ?
<details><summary>Réponse</summary>

Le **service principal** : le créateur devient propriétaire.
</details>

2. La propriété d'un schema est-elle héritée par ses tables ?
<details><summary>Réponse</summary>

Non ; le propriétaire du schema reçoit toutefois **`MANAGE`** sur toutes les tables, actuelles et futures.
</details>

3. Un détenteur de `MANAGE` sur un schema peut-il lire les tables ?
<details><summary>Réponse</summary>

Pas par défaut : `MANAGE` ne donne pas d'accès aux données, mais il peut **s'accorder** `SELECT` (avec `USE CATALOG` + `USE SCHEMA`).
</details>

4. `ALL PRIVILEGES` inclut-il `MANAGE` ?
<details><summary>Réponse</summary>

Non (ni `READ METADATA`, ni `EXTERNAL USE SCHEMA`, ni `EXTERNAL USE LOCATION`).
</details>

5. Qui peut transférer la propriété d'une table ?
<details><summary>Réponse</summary>

Le propriétaire actuel, le propriétaire du conteneur (schema ; le propriétaire du catalog via son `MANAGE` hérité), un détenteur de `MANAGE`, un metastore admin.
</details>

6. Un propriétaire de vue peut-il la transférer à un groupe dont il n'est pas membre ?
<details><summary>Réponse</summary>

Non : seulement à lui-même ou à un groupe dont il est membre ; un **metastore admin** peut la transférer à n'importe qui.
</details>

7. Comment changer le propriétaire d'une streaming table créée par un pipeline ?
<details><summary>Réponse</summary>

Changer le **run-as** du pipeline ; il devient propriétaire à la **prochaine mise à jour**.
</details>

8. Quelle syntaxe pour donner une table au groupe `data-eng` ?
<details><summary>Réponse</summary>

``ALTER TABLE prod.gold.orders OWNER TO `data-eng`;``
</details>

9. Pourquoi donner la propriété d'une vue à un groupe ?
<details><summary>Réponse</summary>

La vue est évaluée avec les droits du **propriétaire** : un groupe stable évite qu'elle casse au départ d'une personne, et permet l'**édition collaborative** de sa définition.
</details>

10. Quel privilège minimal permet de voir le propriétaire d'une table ?
<details><summary>Réponse</summary>

**`BROWSE`** sur l'objet ou un parent (en pratique, sur le catalog).
</details>

## Sources
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/access-control/permissions-concepts — créateur propriétaire, propriété non héritée, `MANAGE` automatique sur les enfants, `MANAGE` composite, usages réduits, s'accorder `SELECT`
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/ownership — qui transfère, restrictions vues/fonctions/modèles et shares, pipelines, metric views matérialisées, groupe pour l'édition collaborative, `BROWSE` pour voir le propriétaire
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges — `MANAGE`, `READ METADATA`, `MANAGE ACCESS CONTROL`, exclusions d'`ALL PRIVILEGES`
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/ — qui peut accorder, workspace admins propriétaires du workspace catalog
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-alter-table — `OWNER TO` (DBR 11.3 LTS+, `MANAGE` ou propriétaire, pas sur datasets de pipeline)
- https://docs.databricks.com/aws/en/views/ — le propriétaire de la vue doit garder ses droits sur les données sous-jacentes
- https://docs.databricks.com/aws/en/sql/language-manual/information-schema/tables — `TABLE_OWNER`
