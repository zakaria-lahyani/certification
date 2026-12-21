# Moindre privilège sur les objets Unity Catalog — Databricks DE Professional
> Fiche détaillée du sujet « Moindre privilege UC » de la mind map de [06 — Security & Compliance](../06-security-compliance.md). Section(s) du guide officiel : **Section 6 — Ensuring Data Security and Compliance**, objectif « Apply least-privilege access control lists (ACLs) to secure Unity Catalog securable objects and workspace resources » (partie *Unity Catalog securable objects*).

## L'essentiel en 5 lignes
- **Lire = `USE CATALOG` + `USE SCHEMA` + `SELECT`** ; écrire = la même chose + `MODIFY` (qui n'inclut pas `SELECT`). Les `USE` ne donnent accès à **aucune** donnée, ils permettent seulement de traverser.
- Les grants sont **additifs** et **héritent vers le bas** (catalogue → schéma → objets **présents et futurs**) ; au niveau metastore, seul `READ METADATA` hérite. Accorder **au niveau le plus bas qui couvre exactement le besoin**.
- Accorder à des **groupes de compte** (jamais aux groupes workspace-local `users`/`admins`, éviter les utilisateurs nominatifs) ; un **service principal** se désigne par son **application ID** ; réserver `MODIFY` en prod aux service principals.
- Chaque objet a **un propriétaire** (créateur au départ) qui peut tout faire dessus : en prod, **propriétaire = groupe** (`ALTER ... OWNER TO`). `MANAGE` = gérer grants, propriété, suppression **sans** donner l'accès aux données ; `ALL PRIVILEGES` **n'inclut pas** `MANAGE`, `READ METADATA`, `EXTERNAL USE SCHEMA` ni `EXTERNAL USE LOCATION`.
- Pas de `DENY` sur les données dans UC : pour restreindre, **ne pas accorder**, `REVOKE` au bon niveau, isoler (schéma/catalogue dédié, **workspace binding**) ou filtrer/masquer. Seule exception : les **ABAC DENY policies** (Beta), limitées à `MANAGE ACCESS CONTROL`.

> Les bases (hiérarchie, liste complète des privilèges, syntaxe GRANT/REVOKE) sont dans la fiche Associate [Privilèges Unity Catalog](../../../01-databricks-de-associate/topics/07-governance-security/03-privileges.md). L'héritage en tant que mécanisme de gouvernance est traité dans [07 — Héritage](../07-governance/05-heritage.md) et la propriété dans [07 — Propriété](../07-governance/06-propriete.md). Ici : **concevoir** des grants minimaux pour des scénarios de production.

## USE CATALOG, USE SCHEMA, SELECT
### Les trois clés
| Opération | Privilèges requis (en plus de l'objet) | Remarque |
|---|---|---|
| Lire une table / vue / MV | `USE CATALOG` (catalogue) + `USE SCHEMA` (schéma) + `SELECT` | `SELECT` peut être posé sur la table, le schéma ou le catalogue (héritage) |
| Écrire (`INSERT`, `UPDATE`, `DELETE`, `MERGE`) | idem + `MODIFY` | `MODIFY` n'inclut pas `SELECT` : un `MERGE` ou un `DELETE ... WHERE` lit la table → il faut aussi `SELECT` |
| Créer une table | `USE CATALOG` + `USE SCHEMA` + `CREATE TABLE` sur le schéma | Le créateur devient propriétaire de la table |
| Créer une MV / streaming table dans un pipeline | `USE CATALOG` + `USE SCHEMA` + `CREATE MATERIALIZED VIEW` / `CREATE TABLE` | Côté identité du pipeline (run-as) |
| Appeler une UDF | `USE CATALOG` + `USE SCHEMA` + `EXECUTE` | Aussi requis pour poser une UDF en masque/filtre |
| Lire / écrire un volume | `USE CATALOG` + `USE SCHEMA` + `READ VOLUME` / `WRITE VOLUME` | |
| Poser des tags | `USE CATALOG` + `USE SCHEMA` + `APPLY TAG` (+ `ASSIGN` sur un governed tag) | Voir [07 — Tags](../07-governance/02-tags.md) |
| Découvrir sans lire | `BROWSE` sur le **catalogue** | Pas besoin des `USE` pour voir les métadonnées et demander l'accès |

- Doc : « USE CATALOG does not grant access to the catalog itself or to any specific objects within it. » Les `USE` sont des **usage privileges** : nécessaires, jamais suffisants.
- Exception utile : `BROWSE` dispense des `USE` pour **découvrir** (Catalog Explorer, lineage, demande d'accès), sans aucune lecture de données. Pour les objets de données, il ne s'accorde qu'au **niveau catalogue**.
- `INSERT`, `UPDATE` et `DELETE` existent comme privilèges séparés (**Beta**) ; à l'examen, la réponse attendue reste `MODIFY`.

### Héritage et niveau du grant
- Un grant sur un catalogue ou un schéma s'applique aux objets enfants **actuels et futurs** (pour les privilèges qui héritent).
- Au niveau **metastore**, les grants **n'héritent pas** (sauf `READ METADATA`, qui descend sur tous les objets).
- Règle de conception : **le niveau le plus bas qui couvre exactement le besoin**.

| Besoin | Niveau du grant | Pourquoi |
|---|---|---|
| Un job écrit dans **toutes les tables présentes et futures** de `prod.silver` | **Schéma** `prod.silver` | Couvre les tables futures sans maintenance |
| Un partenaire lit **une seule** table | **Table** | Ne pas exposer les voisines |
| Des analystes lisent tout le gold | **Schéma** `prod.gold` | Pas le catalogue `prod` (qui contient bronze/silver) |
| Une équipe a son bac à sable | `USE SCHEMA` + `CREATE TABLE` sur **son** schéma | Doc : un schéma par équipe |
| Lecture de tout un environnement de recette | **Catalogue** `uat` | Acceptable si le catalogue entier est dans le périmètre |

```sql
-- Job de prod : lit prod.bronze, écrit prod.silver (tables futures comprises), rien d'autre
GRANT USE CATALOG ON CATALOG prod TO `a1b2c3d4-sp-etl-appid`;
GRANT USE SCHEMA, SELECT ON SCHEMA prod.bronze TO `a1b2c3d4-sp-etl-appid`;
GRANT USE SCHEMA, SELECT, MODIFY ON SCHEMA prod.silver TO `a1b2c3d4-sp-etl-appid`;

-- Analystes : gold seulement
GRANT USE CATALOG ON CATALOG prod TO `analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA prod.gold TO `analysts`;

-- Découverte pour tous, sans lecture
GRANT BROWSE ON CATALOG prod TO `account users`;

-- Vérifier
SHOW GRANTS `analysts` ON SCHEMA prod.gold;
SHOW GRANTS ON TABLE prod.silver.orders;     -- grants directs + hérités
```

### Diagnostiquer un refus
| Symptôme | Cause probable |
|---|---|
| `SELECT` accordé sur la table mais `PERMISSION_DENIED` | Manque `USE SCHEMA` et/ou `USE CATALOG` |
| L'utilisateur voit la table dans Catalog Explorer mais ne peut pas la lire | Il a `BROWSE`, pas `SELECT` |
| `MERGE` refusé alors que `MODIFY` est accordé | Manque `SELECT` (le `MERGE` lit la cible) |
| Accès refusé malgré tous les grants | Catalogue **lié à d'autres workspaces** (workspace binding), ou table ABAC lue depuis un DBR < 16.4 |
| Le job échoue mais l'utilisateur qui a cliqué *Run now* a les droits | Les droits vérifiés sont ceux du **run-as** du job, voir [02 — ACL workspace](02-acl-workspace.md) |

### Isoler le brut sensible
- **Schéma (ou catalogue) dédié** `prod.bronze_pii` : **aucun** grant aux analystes, seulement au service principal d'ingestion et à l'équipe privacy.
- Doc : « Catalogs are the primary unit of data isolation » ; les schémas ajoutent une couche plus fine. Les metastores ne sont **pas** l'unité d'isolation par défaut (isolation régionale seulement).
- **Workspace binding** : un catalogue est ouvert par défaut à tous les workspaces du metastore. Passé en `ISOLATED`, il n'est accessible que depuis les workspaces liés : « Access from an unbound workspace is denied » **même avec des grants explicites**. Option **lecture seule** par workspace (`BINDING_TYPE_READ_ONLY`).
- Configurer le binding : metastore admin, propriétaire du catalogue ou `MANAGE` sur le catalogue. Objets « bindables » : catalogues, external locations, storage credentials, service credentials.

```bash
databricks catalogs update prod_pii --isolation-mode ISOLATED
databricks workspace-bindings update-bindings catalog prod_pii \
  --json '{"add": [{"workspace_id": 1234567890, "binding_type": "BINDING_TYPE_READ_WRITE"}]}'
databricks workspace-bindings get-bindings catalog prod_pii
```

### Restreindre sans DENY
- UC n'a pas de `DENY` sur les données (`DENY` n'existe que dans le `hive_metastore` legacy). Les privilèges sont additifs : un utilisateur qui reçoit `SELECT` via **un** de ses groupes lit la table, même si un autre groupe n'a rien.
- Les **ABAC DENY policies** (Beta) existent, mais ne refusent **que** `MANAGE ACCESS CONTROL` (empêcher quelqu'un de gérer les droits), jamais `SELECT`.
- Outils de restriction, dans l'ordre :
  1. Ne pas accorder (ou `REVOKE` **au niveau où le grant a été posé** : révoquer sur la table ne retire pas un `SELECT` hérité du schéma).
  2. Déplacer l'objet sensible dans un schéma/catalogue isolé.
  3. Row filter / column mask, ou policy ABAC à l'échelle : [03 — ABAC](03-abac.md).

```sql
-- Ce REVOKE est sans effet si SELECT vient du schéma
REVOKE SELECT ON TABLE prod.gold.salaries FROM `analysts`;
-- Il faut révoquer au niveau du grant, puis ré-accorder table par table si besoin
REVOKE SELECT ON SCHEMA prod.gold FROM `analysts`;
```

## Groupes de compte
### Qui peut recevoir un grant
| Principal | Nom dans le SQL | À retenir |
|---|---|---|
| Groupe de compte | `analysts`, `` `data-eng` `` | **La** cible recommandée ; géré dans l'IdP (SCIM au niveau compte) |
| Groupe racine | `` `account users` `` | Tous les utilisateurs du compte |
| Service principal | `` `a1b2c3d4-...` `` | **Application ID**, pas le nom d'affichage |
| Utilisateur | `` `alice@corp.com` `` | À éviter : « Avoid direct grants to users whenever possible » |
| Groupes workspace-local (`users`, `admins`) | — | **Impossible** de leur accorder des privilèges UC ; à migrer vers des groupes de compte |

- Bonnes pratiques officielles : définir les groupes dans l'**IdP**, synchroniser au niveau **compte**, éviter le provisioning SCIM au niveau workspace (sauf workspaces legacy), migrer manuellement les groupes workspace-local.
- Les groupes **imbriqués** sont pris en compte : un membre d'un sous-groupe reçoit les grants du groupe parent.
- Avantage moindre privilège : un départ ou un changement de poste = **retirer la personne du groupe** dans l'IdP, sans toucher aux grants.

### Service principals de production
- Doc : « If you use users to run jobs that write into production, you risk overwriting production data by accident. » et « Reserve direct `MODIFY` access to production tables for service principals. »
- Un SP **par application / pipeline** (pas un SP partagé « super-admin ») : le périmètre de chaque SP reste minimal et l'audit (`system.access.audit`) attribue chaque écriture.
- Les humains ont `SELECT` en prod (et éventuellement en lecture sur bronze via filtres), les SP ont `MODIFY`.

| Persona | Catalogue `prod` | Catalogue `dev` |
|---|---|---|
| Ingénieurs data (groupe) | `USE CATALOG`, `USE SCHEMA` + `SELECT` sur silver/gold | `USE CATALOG`, `CREATE SCHEMA`, droits complets sur leurs schémas |
| SP du pipeline bronze → silver | `SELECT` bronze, `SELECT` + `MODIFY` silver | — |
| SP du pipeline silver → gold | `SELECT` silver, `SELECT` + `MODIFY` gold | — |
| Analystes | `SELECT` gold | — |
| Équipe privacy | `SELECT` bronze_pii | — |
| Tous | `BROWSE` sur le catalogue | `BROWSE` |

## Propriétaire groupe
### Ce que donne la propriété
- Tout objet UC a **un** propriétaire : utilisateur, service principal ou **groupe**. Le créateur est propriétaire au départ.
- Le propriétaire a **tous les privilèges** sur l'objet et peut accorder des droits aux autres (y compris `MANAGE`).
- Risque d'un propriétaire nominatif : il peut tout faire seul (y compris retirer un masque posé à la main), et son départ laisse l'objet **orphelin** (personne d'autre ne peut gérer les droits, sauf admin).
- Doc : « Assign object ownership to groups, especially if objects are used in production. »

### Transférer la propriété
```sql
ALTER CATALOG prod OWNER TO `prod_owners`;
ALTER SCHEMA prod.silver OWNER TO `data_eng_owners`;
ALTER TABLE prod.silver.orders OWNER TO `data_eng_owners`;
DESCRIBE TABLE EXTENDED prod.silver.orders;   -- ligne Owner
```

| Qui peut transférer | Restriction |
|---|---|
| Propriétaire actuel | Vues, fonctions, modèles : seulement vers **soi-même** ou un **groupe dont il est membre** |
| Détenteur de `MANAGE` sur l'objet | Même restriction pour vues, fonctions, modèles |
| Propriétaire du conteneur (catalogue pour un schéma, schéma pour une table) | — |
| Metastore admin | Vers n'importe quel principal ; seul à pouvoir transférer un **share** OpenSharing |

- **MV et streaming tables d'un pipeline Lakeflow** : propriété **non transférable** par `ALTER` ; on change le **run-as** du pipeline et le nouveau run-as devient propriétaire au prochain refresh. (MV/ST créées en Databricks SQL : transférables.)
- Propriétaire groupe + grants minimaux : les membres du groupe propriétaire peuvent **administrer**, mais pour un usage quotidien on donne `SELECT`/`MODIFY` aux identités qui en ont besoin.
- Propriété d'une vue par un groupe : les membres peuvent éditer la définition, et l'accès aux données reste limité à ce que le groupe voit.

## MANAGE sans données
### Ce que permet MANAGE
- Gérer les privilèges (GRANT/REVOKE), **transférer la propriété**, **supprimer** l'objet sans en être propriétaire, créer/modifier des **policies ABAC** sur l'objet, configurer la data classification et le workspace binding d'un catalogue.
- Doc : « Users with MANAGE are not automatically granted all privileges on the object. » Il peut **s'accorder** `SELECT`, mais tant qu'il ne l'a pas fait, il **ne lit pas** les données.
- `MANAGE` sur un catalogue s'applique à tous les objets enfants.
- Deux privilèges « enfants » de `MANAGE` permettent un découpage plus fin :

| Privilège | Couvre |
|---|---|
| `MANAGE ACCESS CONTROL` | GRANT/REVOKE, transfert de propriété, gestion des policies ABAC ; **peut être refusé** par une ABAC DENY policy (Beta), pas accordé par elle |
| `READ METADATA` | Voir les métadonnées « réservées au propriétaire » (grants, filtres, masques, policies ABAC, définitions de vues/fonctions) sans modifier l'objet ni lire ses données ; hérite depuis le metastore |

### MANAGE vs ALL PRIVILEGES vs propriété
| | Lire les données | Écrire | Gérer les grants | Supprimer | Policies ABAC |
|---|---|---|---|---|---|
| `SELECT` | Oui | Non | Non | Non | Non |
| `MODIFY` (+ `SELECT`) | Oui | Oui | Non | Non | Non |
| `ALL PRIVILEGES` | Oui | Oui | **Non** | Non | Non |
| `MANAGE` | **Non** (sauf auto-grant) | Non | Oui | Oui | Oui |
| Propriétaire | Oui | Oui | Oui | Oui | Oui |

- `ALL PRIVILEGES` couvre tous les privilèges **sauf** `MANAGE`, `READ METADATA`, `EXTERNAL USE SCHEMA`, `EXTERNAL USE LOCATION`. Il est évalué au moment du contrôle (les nouveaux privilèges ajoutés par Databricks sont inclus automatiquement). `SHOW GRANTS` n'affiche que `ALL PRIVILEGES`, pas le détail.
- À l'examen, `ALL PRIVILEGES` est presque toujours la **mauvaise** réponse dans une question « least privilege ».

### Qui peut accorder quoi
| Privilège à accorder | Qui |
|---|---|
| `USE CATALOG` | Propriétaire du catalogue ou `MANAGE` sur le catalogue |
| `USE SCHEMA` | Propriétaire du schéma ou `MANAGE` sur le schéma |
| `EXTERNAL USE SCHEMA` | **Seul** le propriétaire du catalogue |
| Privilèges sur un objet | Propriétaire, `MANAGE`, propriétaire d'un conteneur, metastore admin |

- Persona typique : un **data steward** reçoit `MANAGE` sur un schéma pour gérer les accès de son domaine **sans voir** les données sensibles.

## Tableaux de comparaison / de décision
| Scénario d'examen | Réponse moindre privilège |
|---|---|
| Job de prod : lire bronze, écrire silver, tables futures comprises | `USE CATALOG` + `USE SCHEMA, SELECT` (bronze) + `USE SCHEMA, SELECT, MODIFY` (silver) au **SP** |
| Un steward gère les accès sans lire | `MANAGE` sur le schéma |
| Tous doivent pouvoir trouver les tables et demander l'accès | `BROWSE` sur le catalogue à `account users` |
| Une table d'un schéma ne doit pas être lue par les analystes qui ont `SELECT` sur le schéma | Sortir la table du schéma, ou retirer le grant schéma et accorder table par table, ou filtrer/masquer |
| Un catalogue PII ne doit être visible que depuis le workspace de prod | Workspace binding (`ISOLATED`) |
| Un ingénieur part : ses tables de prod deviennent ingérables | Propriété transférée à un **groupe** |
| Lire depuis un moteur externe (Iceberg REST) | `EXTERNAL USE SCHEMA` (accordé par le propriétaire du catalogue) |

| Mécanisme | Granularité | Tables futures | Retirable par le propriétaire de la table |
|---|---|---|---|
| GRANT schéma/catalogue | Objets entiers | Oui | Non (grant posé au-dessus) |
| GRANT table | Une table | Non | Oui |
| Workspace binding | Catalogue entier par workspace | Oui | Non |
| Row filter / column mask manuel | Lignes / colonnes d'une table | Non | Oui |
| Policy ABAC | Lignes / colonnes par tags | Oui | **Non** |

## Pièges d'examen
- **`ALL PRIVILEGES` au service principal** : contraire au moindre privilège, et n'inclut même pas `MANAGE`.
- **`SELECT` sur la table sans `USE SCHEMA` / `USE CATALOG`** : refus d'accès ; les trois clés sont nécessaires.
- **`MANAGE` pour lire** : `MANAGE` gère les droits, il ne donne pas `SELECT`.
- **`MODIFY` seul pour un `MERGE`** : il faut aussi `SELECT`.
- **Grant au catalogue `prod` pour des analystes du gold** : expose bronze et silver ; accorder au schéma.
- **Grant table par table pour un job qui crée des tables chaque jour** : ne couvre pas les tables futures ; accorder au schéma.
- **Grant au groupe `users` du workspace** : impossible dans UC (groupe workspace-local).
- **Utilisateur nominatif propriétaire des tables de prod** : risque d'orphelin et d'actions non contrôlées ; propriétaire = groupe.
- **`DENY SELECT`** : n'existe pas dans UC ; les ABAC DENY policies (Beta) ne visent que `MANAGE ACCESS CONTROL`.
- **`REVOKE` sur la table alors que le grant vient du schéma** : sans effet.

## Questions flash
1. Quels privilèges faut-il pour lire `prod.gold.sales` ?
<details><summary>Réponse</summary>

`USE CATALOG` sur `prod`, `USE SCHEMA` sur `prod.gold`, `SELECT` sur la table (ou sur le schéma/catalogue par héritage).
</details>

2. Un grant `SELECT` sur un schéma couvre-t-il les tables créées demain ?
<details><summary>Réponse</summary>

**Oui** : les grants sur catalogue et schéma héritent vers les objets présents et futurs.
</details>

3. Que contient `ALL PRIVILEGES` ?
<details><summary>Réponse</summary>

Tous les privilèges sur l'objet et ses enfants **sauf** `MANAGE`, `READ METADATA`, `EXTERNAL USE SCHEMA` et `EXTERNAL USE LOCATION`.
</details>

4. Un utilisateur avec `MANAGE` sur une table peut-il la lire ?
<details><summary>Réponse</summary>

Pas directement : `MANAGE` ne donne pas l'accès aux données. Il peut s'accorder `SELECT`, mais ne l'a pas par défaut.
</details>

5. Comment désigner un service principal dans un `GRANT` ?
<details><summary>Réponse</summary>

Par son **application ID**, entre backticks.
</details>

6. Peut-on accorder un privilège UC au groupe `users` du workspace ?
<details><summary>Réponse</summary>

**Non** : c'est un groupe workspace-local ; utiliser un groupe de compte (ou `account users`).
</details>

7. Qui peut transférer la propriété d'une table ?
<details><summary>Réponse</summary>

Le propriétaire actuel, un détenteur de `MANAGE` sur la table, le propriétaire du schéma ou du catalogue parent, un metastore admin. Syntaxe : `ALTER TABLE t OWNER TO <principal>`.
</details>

8. Comment changer le propriétaire d'une MV créée par un pipeline Lakeflow ?
<details><summary>Réponse</summary>

On ne peut pas via `ALTER` : on change le **run-as** du pipeline, le nouveau run-as devient propriétaire au prochain refresh.
</details>

9. Un catalogue est lié au workspace A. Un utilisateur du workspace B a `SELECT` dessus. Que se passe-t-il ?
<details><summary>Réponse</summary>

Accès **refusé** : le workspace binding prime sur les grants.
</details>

10. Quel privilège permet de voir les métadonnées et de demander l'accès sans `USE CATALOG` ?
<details><summary>Réponse</summary>

`BROWSE`, accordé au niveau catalogue (pour les objets de données).
</details>

## Sources
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges — liste des privilèges, `ALL PRIVILEGES` et exclusions, `MANAGE`, `MANAGE ACCESS CONTROL`, `READ METADATA`, `BROWSE`, `INSERT`/`UPDATE`/`DELETE` (Beta), héritage, qui peut accorder
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/ownership — propriétaires possibles, qui transfère, restrictions vues/fonctions/modèles, MV/ST de pipeline
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/best-practices — groupes, propriété par des groupes, SP pour la prod, `MODIFY` réservé aux SP, catalogue = unité d'isolation
- https://docs.databricks.com/aws/en/catalogs/binding — workspace binding, `ISOLATED`, lecture seule, commandes CLI
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/ — DENY policies (Beta) limitées à `MANAGE ACCESS CONTROL`
- https://docs.databricks.com/aws/en/ldp/unity-catalog — privilèges requis par l'identité d'un pipeline
