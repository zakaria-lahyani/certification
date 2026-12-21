# 7. Data Governance — 5 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md)

~3 questions. Deux objectifs seulement : **métadonnées pour trouver** (tags, commentaires) et **héritage des permissions**. Vérifié sur docs.databricks.com en décembre 2026. Les GRANT de base, ABAC et les masques sont dans la fiche 06 et dans la fiche Associate 07.

## Fiches détaillées par sujet
- [Commentaires](07-governance/01-commentaires.md) — `COMMENT ON` (versions DBR), droits par objet (`MODIFY`, propriétaire, `MANAGE`), commentaires IA, `information_schema`, commentaires dans le code
- [Tags](07-governance/02-tags.md) — clé/valeur, `APPLY TAG` + `USE`, deux syntaxes SQL, limites 50 / 1 000 / 256, héritage sauf colonnes, vues `*_tags`, recherche par tag
- [Governed tags](07-governance/03-governed-tags.md) — tag policy au niveau compte, valeurs autorisées, `CREATE` / `MANAGE` / `ASSIGN`, SQL `CREATE GOVERNED TAG`, lien ABAC, certification, system tags, automatisation
- [Découverte](07-governance/04-decouverte.md) — `BROWSE` sur catalog, demandes d'accès, recherche, Discover et domaines, lineage (UI et tables système)
- [Héritage](07-governance/05-heritage.md) — catalog → schema → objet, objets futurs, metastore non hérité, pas de `DENY` (sauf DENY policies Beta), `REVOKE` et `SHOW GRANTS`, workspace binding, vues
- [Propriété](07-governance/06-propriete.md) — créateur propriétaire, propriété non héritée, `MANAGE` hérité sans données, règles de transfert, groupes et service principals

## Ce qu'il faut maîtriser

### 1. Hiérarchie Unity Catalog
```text
Metastore (un par région, rattaché au compte)    ← grants ici NON hérités (sauf READ METADATA)
└── Catalog            ex. prod, dev              ← plus haut niveau d'héritage
    └── Schema         ex. prod.gold
        ├── Table / View / Materialized view / Streaming table / Metric view
        ├── Volume     (fichiers)
        ├── Function   (UDF UC)
        └── Model
Hors namespace : storage credentials, external locations, connections, shares, recipients, clean rooms
```
- Nom à 3 niveaux : `catalog.schema.objet`.
- **Workspace binding** : un catalog est ouvert par défaut à tous les workspaces du metastore. S'il est lié à certains workspaces seulement, l'accès depuis un workspace non lié est **refusé, même avec des grants explicites**. La liaison peut être en lecture seule.

### 2. Commentaires : décrire
| Point | Règle |
|---|---|
| Objets | Catalog, schema, table, vue, MV, colonne, volume, connection, share, recipient, provider |
| Syntaxe | `COMMENT ON TABLE t IS '...'`, `COMMENT ON COLUMN t.c IS '...'` (DBR 16.1+), `ALTER TABLE t ALTER COLUMN c COMMENT '...'`, ou `COMMENT` dans le `CREATE` |
| Retirer | `COMMENT ON TABLE t IS NULL` |
| Droits | Table et colonnes de table : **`MODIFY`**. Vue : **propriétaire**. Catalog, schema, volume, connection : propriétaire ou **`MANAGE`**. Share, recipient, provider : propriétaire |
| Lu par | Catalog Explorer, recherche, Genie et l'assistant, `information_schema` (colonne `comment` de `tables` et `columns`) |

**Commentaires générés par l'IA** (Catalog Explorer → *AI generate*) :
- Objets : catalogs, schemas, tables, vues, MV, colonnes, fonctions, modèles, volumes.
- Toujours une **suggestion à relire** : *Accept* ou *Edit*. Rien n'est appliqué automatiquement, et aucun réglage ne l'active au niveau du workspace ou du catalog.
- Générer ou modifier : propriétaire ou `MODIFY` (vue et MV : propriétaire seulement). Voir les commentaires enregistrés : `BROWSE` sur le catalog.
- Enregistrer lance un `ALTER`, ce qui peut perturber un pipeline ou un job en cours.
- **Ne pas s'en servir pour détecter des PII** : c'est le rôle de Data Classification (tags `class.*`).

### 3. Tags : classer
| Point | Règle |
|---|---|
| Forme | Clé, valeur **optionnelle** (tag « clé seule » possible) |
| Objets | Catalog, schema, table, vue, MV, **colonne**, volume, function, model, secret… |
| Syntaxe DBR 13.3+ | `ALTER <objet> ... SET TAGS ('k' = 'v')` / `UNSET TAGS ('k')` ; colonne : `ALTER TABLE t ALTER COLUMN c SET TAGS (...)` |
| Syntaxe DBR 16.1+ | `SET TAG ON TABLE t k = v` / `UNSET TAG ON TABLE t k` (aussi `ON CATALOG`, `SCHEMA`, `COLUMN t.c`, `VOLUME`…) |
| Droits | Propriétaire, **ou** `APPLY TAG` sur l'objet + `USE CATALOG` + `USE SCHEMA`. Governed tag : en plus **`ASSIGN`** sur ce tag |
| Héritage | Un tag posé sur un catalog ou un schema est hérité par les objets enfants, **pas par les colonnes**. La recherche par tag renvoie aussi les objets hérités. Même clé à deux niveaux : le plus spécifique gagne |
| Limites | **50 tags** par objet ; **1 000** tags de colonnes par table ; clé et valeur ≤ **256** caractères ; clés **sensibles à la casse** ; un seul nom de colonne par `ALTER TABLE ... SET TAGS` |
| Requêter | `<catalog>.information_schema` : `catalog_tags`, `schema_tags`, `table_tags` (tables, vues, MV), `column_tags`, `volume_tags`. Pour **tous les catalogs** du metastore d'un coup : `system.information_schema` (sans `hive_metastore`). Résultats filtrés selon les droits de celui qui interroge |
| Prudence | Tags stockés en clair et répliqués : jamais de donnée sensible dans une clé ou une valeur |

`APPLY TAG` s'accorde aussi au niveau du schema ou du catalog : il est alors hérité par les objets enfants.

### 4. Governed tags et system tags
| Type | Défini par | Ce qui change |
|---|---|---|
| **Tag simple** | N'importe qui ayant `APPLY TAG` | Clé et valeur libres. **Ignoré par ABAC** |
| **Governed tag** | Admin, au niveau du **compte**, avec une **tag policy** | Valeurs autorisées (≤ 500), qui peut l'assigner (`ASSIGN`), cadenas dans l'UI. Base d'**ABAC**. ≤ 1 000 par compte |
| **System tag** | Databricks (non modifiable) | Icône de clé à molette. `system.certification_status`, `class.*` (Data Classification), `system.general_domain` |

- Créer un governed tag sur une clé déjà utilisée rend les assignations existantes gouvernées. Supprimer le governed tag les rend libres.
- **Certification** : `` SET TAG ON TABLE t `system.certification_status` = `certified` `` (ou `deprecated`). Coche verte (certified) ou icône d'interdiction (deprecated) dans l'espace de travail ; filtre de recherche `certificationStatus:certified`. Exige `ASSIGN` sur ce system tag.
- **Discover page** et **domains** : vue organisée des données par domaine métier, alimentée par des governed tags. Catalog Explorer montre tout ; Discover montre une sélection.

### 5. Découvrir sans lire : `BROWSE`
- `BROWSE` sur un **catalog** : voir le nom, la description, les tags des objets et **demander l'accès**, sans lire les données.
- Pas besoin de `USE CATALOG` ni de `USE SCHEMA` pour en profiter.
- Pour les tables, vues, volumes, fonctions : s'accorde **uniquement au niveau catalog**.
- Recommandation Databricks : `` GRANT BROWSE ON CATALOG ... TO `account users` ``.
- Le **lineage** (table et colonne, automatique, onglet *Lineage* et `system.access.table_lineage` / `column_lineage`) aide aussi à découvrir : d'où vient une table, qui la consomme.

### 6. Héritage des permissions
- Un privilège accordé sur un **catalog** ou un **schema** s'applique à **tous les objets enfants, actuels et futurs**.
- **Metastore** : les privilèges accordés à ce niveau **ne sont pas hérités** (seule exception : `READ METADATA`). Le catalog est le plus haut niveau d'héritage.
- `USE CATALOG` et `USE SCHEMA` restent obligatoires pour atteindre un objet (`USE SCHEMA` peut être hérité d'un grant sur le catalog).
- **Pas de `DENY` sur les privilèges de données dans UC.** On ne retire pas au niveau enfant un droit hérité du parent. Seule exception (Beta) : les DENY policies ABAC, qui ne refusent que `MANAGE ACCESS CONTROL`.
- **`REVOKE` réussit même si rien n'avait été accordé** : sur une table, il ne touche pas au droit hérité du schema ou du catalog, ni à celui reçu via un groupe.
- `SHOW GRANTS ON TABLE t` affiche aussi les droits hérités ; la colonne **`objectType`** indique où le droit est posé (`CATALOG`, `SCHEMA`, `TABLE`).
- Exécuter `SHOW GRANTS` : propriétaire, admin, `MANAGE` ou `READ METADATA` sur l'objet ; sinon on ne voit que ses propres droits.

| Grant | Effet |
|---|---|
| `GRANT USE CATALOG, USE SCHEMA, SELECT ON CATALOG prod TO analysts` | Lecture de toutes les tables et vues de tous les schemas de `prod`, actuels et futurs |
| `GRANT USE SCHEMA, SELECT ON SCHEMA prod.gold TO analysts` (+ `USE CATALOG`) | Toutes les tables de `prod.gold`, actuelles et futures |
| `GRANT SELECT ON TABLE prod.gold.sales TO analysts` | Cette table seulement (`USE` requis au-dessus) |
| `GRANT CREATE TABLE ON SCHEMA prod.sandbox TO data_eng` | Peut créer ; le créateur devient **propriétaire** de ses tables |
| `GRANT MANAGE ON SCHEMA prod.gold TO leads` | Gérer les droits de tous les objets du schema, **sans** accès aux données |
| `` GRANT BROWSE ON CATALOG prod TO `account users` `` | Voir les métadonnées de tout le catalog |
| `GRANT APPLY TAG ON SCHEMA prod.gold TO stewards` | Poser des tags sur tous les objets du schema (+ `USE`) |

**Exclure une table d'un grant hérité** : ne pas accorder au niveau parent (accorder table par table), ou déplacer la table dans un autre schema, ou la protéger par un filtre ou un masque.

**Quels privilèges descendent ?**
| Accordé sur un catalog ou un schema | S'applique à |
|---|---|
| `SELECT` | Tables **et vues** (actuelles et futures) |
| `MODIFY` | Tables |
| `EXECUTE` | Fonctions (« *all current and future functions* ») |
| `READ VOLUME` / `WRITE VOLUME` | Volumes |
| `REFRESH` | **Materialized views** (rafraîchir sans en être propriétaire, + `USE CATALOG` / `USE SCHEMA`) |
| `USE SCHEMA` (sur un catalog) | Tous les schemas du catalog |
| `READ METADATA` | Tous les objets contenus (seul privilège qui descend aussi depuis le **metastore**) |
| `MANAGE` | Tous les objets enfants |
| `CREATE TABLE`, `CREATE VOLUME`, `CREATE FUNCTION`, `CREATE MATERIALIZED VIEW`… | **Créer** dans le conteneur. Ce n'est **pas** un accès aux objets existants |
| `BROWSE` | Catalog **seulement** ; n'apparaît pas comme privilège hérité sur les enfants |

- `EXTERNAL USE SCHEMA` (lecture par un moteur externe via credential temporaire) : **exclu d'`ALL PRIVILEGES`**, les propriétaires de schema ne l'ont pas par défaut, seul le **propriétaire du catalog** peut l'accorder.

**Vues : on ne remonte pas jusqu'aux tables**
- Pour lire une vue : `SELECT` sur la **vue** + `USE CATALOG` + `USE SCHEMA`. L'utilisateur n'a besoin d'**aucun** droit sur les tables sous-jacentes.
- Ce sont les droits du **propriétaire de la vue** qui sont vérifiés sur les tables sous-jacentes (SQL warehouse, compute standard). Si le propriétaire perd son accès, la vue casse pour tout le monde → propriété à un groupe ou un SP.
- Exception : compute **dedicated en DBR 15.3 et moins** vérifie aussi les droits du lecteur sur les tables sous-jacentes.
- Conséquence pour la gouvernance : exposer une vue gold à des analystes sans leur ouvrir les tables silver ; l'héritage d'un `SELECT` sur le schema de la vue ne leur donne rien sur le schema des tables.

### 7. Propriété et `MANAGE`
| | Owner | `MANAGE` |
|---|---|---|
| Combien | Un seul par objet | Autant que voulu |
| Hérité vers les enfants | **Non** | **Oui** |
| Accès aux données | Oui, tous les privilèges sur l'objet | **Non** : il faut s'accorder `SELECT` |
| Gérer les grants, transférer la propriété, supprimer | Oui | Oui |
| Inclus dans `ALL PRIVILEGES` | Sans objet | **Non** |

- Le créateur d'un objet en est propriétaire. Le propriétaire d'un **catalog** ou d'un **schema** peut **gérer** les objets enfants (accorder des droits, transférer leur propriété) sans en être propriétaire.
- Transfert : ``ALTER TABLE t OWNER TO `data-eng` ``. Possible pour le propriétaire actuel, le propriétaire du conteneur, un admin du metastore ou un détenteur de `MANAGE`. Vue, fonction, modèle : seul un admin du metastore transfère vers n'importe qui ; les autres seulement vers eux-mêmes ou un groupe dont ils sont membres.
- Bonne pratique : propriété à un **groupe** ou à un **service principal**, pour éviter les objets orphelins quand quelqu'un part.

### 8. Métadonnées dans le code
Définir tags et commentaires **dans le DDL, le pipeline ou le bundle** : ils sont versionnés et redéployés à l'identique.
```python
@dp.table(comment="Commandes nettoyées, grain = 1 ligne par commande",
          table_properties={"quality": "silver"})
def silver_orders(): ...
```
- ⚠️ `table_properties` / `TBLPROPERTIES` sont des **propriétés Delta**, pas des **tags UC** : elles n'apparaissent ni dans la recherche par tag, ni dans `information_schema.table_tags`, et ABAC les ignore. Les tags se posent avec `ALTER ... SET TAGS` / `SET TAG ON` (par exemple dans une tâche SQL du job, après le pipeline).
- Le `comment` du décorateur ou du `CREATE ... COMMENT` devient bien le commentaire UC de la table (visible dans Catalog Explorer et `information_schema`).

## Mind map
```mermaid
mindmap
  root((Gouvernance UC))
    Commentaires
      COMMENT ON objet
      MODIFY sur table
      AI generate a relire
      information schema comment
    Tags
      cle valeur optionnelle
      APPLY TAG plus USE
      50 par objet
      herites sauf colonnes
      information schema tags
    Governed tags
      niveau compte
      valeurs autorisees
      ASSIGN requis
      base ABAC
      certified deprecated
    Decouverte
      BROWSE sur catalog
      recherche et Discover
      lineage
    Heritage
      catalog vers schema vers objet
      objets futurs inclus
      metastore non herite
      pas de DENY
      REVOKE cible exacte
      workspace binding
      vue droits du proprietaire
    Propriete
      createur proprietaire
      non heritee
      MANAGE herite sans donnees
      transfert a un groupe
```

## Cheat codes
- **« Grant en haut, ça coule en bas, même demain »** : l'héritage couvre les objets créés après le grant.
- **« Le metastore ne coule pas »** : un grant sur le metastore n'est pas hérité (sauf `READ METADATA`). L'héritage commence au catalog.
- **« Pas de deny dans UC »** : on n'enlève pas un droit hérité au niveau enfant ; on restructure les grants ou les schemas.
- **« REVOKE vise la cible exacte »** : un `REVOKE` sur la table ne touche pas au droit du schema ; il réussit quand même, sans rien changer.
- **« objectType dit d'où ça vient »** : dans `SHOW GRANTS`, `CATALOG` ou `SCHEMA` = hérité.
- **« Commentaire = ce que c'est, tag = comment je le classe »** : les deux servent la recherche, seul le governed tag sert ABAC.
- **« Tag = APPLY TAG + 2 USE ; gouverné = + ASSIGN »**.
- **« Commenter une table = MODIFY ; une vue = owner »**.
- **« 50 / 256 / 1 000 »** : 50 tags par objet, 256 caractères par clé ou valeur, 1 000 tags de colonnes par table.
- **« Le tag descend, sauf aux colonnes »**.
- **« BROWSE = vitrine »** : voir et demander l'accès, sans lire, sans `USE`. Au niveau catalog.
- **« Owner ne descend pas, MANAGE descend mais ne lit pas »**.
- **« Pour trouver par tag → information_schema »** : `table_tags`, `column_tags`.
- **« Certifié = system tag »** : `system.certification_status` = `certified` / `deprecated`.
- **« Catalog lié = workspace filtré »** : le binding prime sur les grants.
- **« La vue lit avec les droits de son propriétaire »** : le lecteur a besoin de `SELECT` sur la vue (+ 2 `USE`), rien sur les tables.
- **« CREATE = construire, pas lire »** : `CREATE TABLE` sur un schema ne donne aucun accès aux tables existantes.
- **« Tous les catalogs d'un coup → system.information_schema »**.

## Pièges d'examen
- **« Les analystes ne voient que les tables existantes au moment du grant »** : faux, les objets futurs héritent.
- **« Il faut re-granter chaque nouvelle table »** : faux pour la même raison.
- **« Un grant sur le catalog rend propriétaire des nouvelles tables »** : faux, la propriété ne s'hérite pas.
- **Révoquer `SELECT` sur une seule table alors que le grant est au niveau du schema** : le droit hérité reste, et le `REVOKE` ne renvoie pas d'erreur.
- **Accorder `SELECT` sur le metastore pour couvrir tous les catalogs** : les grants de metastore ne sont pas hérités.
- **`MANAGE` sur un schema pour un lead qui doit lire les données** : il peut gérer les droits, pas lire ; il doit s'accorder `SELECT`.
- **Croire qu'`ALL PRIVILEGES` inclut `MANAGE`** : non.
- **Accès refusé malgré des grants corrects** depuis un autre workspace : regarder le **workspace binding** du catalog.
- **`USE CATALOG` + `USE SCHEMA` pour que les métiers « voient ce qui existe »** : sans privilège sur les objets, ils ne voient rien. La réponse est `BROWSE` sur le catalog.
- **Documenter dans un wiki externe plutôt qu'en commentaires UC** : non découvrable dans la plateforme, ni par Genie.
- **Accepter les commentaires IA sans relecture**, ou s'en servir pour repérer les PII : non.
- **Tags libres pour piloter ABAC** : ABAC n'utilise que des governed tags.
- **Taguer une colonne avec un tag simple quand la valeur doit venir d'une liste fermée** : c'est un governed tag.
- **Mettre une donnée sensible dans un tag** (ex. un email en valeur) : les tags sont en clair.
- **Penser qu'un tag de schema s'applique aux colonnes** : l'héritage s'arrête au niveau objet.
- **`SELECT` sur la table suffit pour la commenter** : non, `MODIFY` (ou propriétaire).
- **Accorder `SELECT` sur les tables silver pour qu'un analyste lise une vue gold** : inutile, `SELECT` sur la vue suffit (droits du propriétaire de la vue).
- **Croire que `CREATE TABLE` sur un schema permet de lire ses tables** : c'est un droit de création, pas d'accès.
- **Prendre `table_properties` / `TBLPROPERTIES` pour des tags** : ni recherche par tag, ni ABAC.

## Lab guidé
**Durée : 50 min.** Free Edition ou workspace payant, SQL warehouse serverless (DBR 16.1+ pour `SET TAG ON` et `COMMENT ON COLUMN`).
Prérequis : pouvoir créer un catalog (sinon utilise ton catalog workspace et adapte les noms) et un groupe de compte `lab_readers` (*Settings → Identity and access → Groups* ; il peut rester vide). Remplace `<moi>` par ton email.

**1. Mise en place (3 min)**
```sql
CREATE CATALOG IF NOT EXISTS lab_gov7;
CREATE SCHEMA IF NOT EXISTS lab_gov7.gold;
USE CATALOG lab_gov7; USE SCHEMA gold;
CREATE TABLE orders (order_id BIGINT, customer_email STRING, amount DECIMAL(10,2), order_date DATE);
INSERT INTO orders VALUES (1,'a@x.com',10.00,'2026-12-01'),(2,'b@x.com',25.50,'2026-12-02');
```

**2. Commentaires (6 min)**
```sql
COMMENT ON SCHEMA lab_gov7.gold IS 'Couche gold : tables prêtes pour la BI';
COMMENT ON TABLE orders IS 'Commandes, grain = 1 ligne par commande, source = ERP';
COMMENT ON COLUMN orders.amount IS 'Montant TTC en EUR';
ALTER TABLE orders ALTER COLUMN order_date COMMENT 'Date de commande (UTC)';
DESCRIBE TABLE EXTENDED orders;
SELECT table_name, comment FROM lab_gov7.information_schema.tables WHERE table_schema = 'gold';
SELECT column_name, comment FROM lab_gov7.information_schema.columns
WHERE table_schema = 'gold' AND table_name = 'orders';
```
✅ Attendu : les commentaires apparaissent dans `DESCRIBE` et dans la colonne `comment` de `information_schema`.

**3. Commentaires générés par l'IA (5 min)**
Catalog Explorer → `lab_gov7.gold.orders` → *AI generate* (description), puis *AI generate* au-dessus des colonnes.
✅ Attendu : des suggestions à **accepter ou modifier** une par une. Accepte celle de `customer_email`, puis regarde `DESCRIBE HISTORY orders` : une opération de mise à jour des commentaires apparaît.

**4. Tags (8 min)**
```sql
ALTER CATALOG lab_gov7 SET TAGS ('env' = 'lab');
ALTER SCHEMA lab_gov7.gold SET TAGS ('layer' = 'gold');
ALTER TABLE orders SET TAGS ('domain' = 'sales', 'owner_team' = 'data-eng');
ALTER TABLE orders ALTER COLUMN customer_email SET TAGS ('pii' = 'email');
SET TAG ON COLUMN orders.amount finance_metric;      -- tag clé seule
ALTER TABLE orders UNSET TAGS ('owner_team');
```
Essaie aussi de poser deux colonnes dans un seul `ALTER TABLE ... SET TAGS` : ce n'est pas possible.

**5. Interroger les tags (6 min)**
```sql
SELECT * FROM lab_gov7.information_schema.catalog_tags;
SELECT * FROM lab_gov7.information_schema.schema_tags;
SELECT * FROM lab_gov7.information_schema.table_tags;
SELECT * FROM lab_gov7.information_schema.column_tags;
-- Toutes les colonnes PII du catalog
SELECT schema_name, table_name, column_name, tag_value
FROM lab_gov7.information_schema.column_tags WHERE tag_name = 'pii';
```
✅ Attendu : une ligne par assignation. `finance_metric` a une valeur vide. Note si les tags hérités du schema apparaissent dans `table_tags` ou seulement les tags posés directement.

**6. Recherche et certification (5 min)**
Barre de recherche du workspace : tape `layer` ou `gold`.
✅ Attendu : `orders` sort aussi, par héritage du tag du schema.
```sql
SET TAG ON TABLE orders `system.certification_status` = `certified`;
```
Recherche `certificationStatus:certified` (quelques minutes de délai). Si refusé : il te manque `ASSIGN` sur ce system tag.

**7. Héritage : grant sur le catalog, table créée après (8 min)**
```sql
GRANT USE CATALOG, USE SCHEMA, SELECT ON CATALOG lab_gov7 TO `lab_readers`;
CREATE TABLE lab_gov7.gold.refunds (refund_id BIGINT, amount DECIMAL(10,2));   -- créée APRÈS le grant
SHOW GRANTS `lab_readers` ON TABLE lab_gov7.gold.refunds;
```
✅ Attendu : `SELECT`, `USE SCHEMA`, `USE CATALOG` avec `objectType = CATALOG` : hérités, rien n'a été accordé sur la table.
```sql
REVOKE SELECT ON TABLE lab_gov7.gold.refunds FROM `lab_readers`;
SHOW GRANTS `lab_readers` ON TABLE lab_gov7.gold.refunds;
```
✅ Attendu : le `REVOKE` réussit, et le `SELECT` hérité est **toujours là**.

**8. Propriété, MANAGE, BROWSE (6 min)**
```sql
DESCRIBE TABLE EXTENDED refunds;                       -- Owner = <moi>
GRANT MANAGE ON SCHEMA lab_gov7.gold TO `lab_readers`;
SHOW GRANTS `lab_readers` ON TABLE lab_gov7.gold.orders;   -- MANAGE hérité, objectType = SCHEMA
GRANT BROWSE ON CATALOG lab_gov7 TO `account users`;
ALTER TABLE refunds OWNER TO `lab_readers`;
DESCRIBE TABLE EXTENDED refunds;                       -- Owner = lab_readers
SHOW GRANTS ON SCHEMA lab_gov7.gold;
```
✅ Attendu : le propriétaire de `refunds` change, mais celui du schema reste toi (la propriété ne descend pas). `MANAGE` apparaît sur les tables par héritage.

**9. Nettoyage (2 min)**
```sql
DROP CATALOG lab_gov7 CASCADE;
```

## Questions d'entraînement

**Q1.** *(Objectif : tags and comments for discoverability)*
A data steward must produce, with SQL, a list of every column tagged `pii` across all tables of catalog `prod`, including the tag value. What should they query?
- A. `DESCRIBE HISTORY` on each table of `prod`
- B. `prod.information_schema.column_tags` filtered on `tag_name = 'pii'`
- C. `system.access.audit` filtered on `SET TAGS` actions
- D. `SHOW TBLPROPERTIES` on each table of `prod`

<details><summary>Réponse</summary>

**B.** Chaque catalog expose ses tags dans `information_schema` (`catalog_tags`, `schema_tags`, `table_tags`, `column_tags`, `volume_tags`). `column_tags` donne table, colonne, clé et valeur.
- A : l'historique Delta liste des opérations, pas l'état des tags, et il faudrait boucler sur chaque table.
- C : l'audit montre qui a posé un tag et quand, pas l'état actuel (un tag peut avoir été retiré depuis).
- D : les tags UC ne sont pas des propriétés de table (`TBLPROPERTIES`).
</details>

**Q2.** *(Objectif : tags and comments for discoverability)*
An engineer has `USE CATALOG`, `USE SCHEMA` and `APPLY TAG` on table `prod.crm.contacts`. `ALTER TABLE prod.crm.contacts SET TAGS ('data_domain' = 'marketing')` fails, while setting a free-form tag `team = crm` succeeds. `data_domain` is a governed tag whose allowed values include `marketing`. What is missing?
- A. `MODIFY` on the table
- B. Ownership of the schema `prod.crm`
- C. The `ASSIGN` permission on the governed tag `data_domain`
- D. `MANAGE` on the catalog `prod`

<details><summary>Réponse</summary>

**C.** Un governed tag exige, en plus d'`APPLY TAG` et des deux `USE`, la permission `ASSIGN` sur ce tag, définie dans sa tag policy au niveau du compte.
- A : `MODIFY` sert aux données (et aux commentaires de table), pas aux tags.
- B : la propriété du schema n'est pas requise : `APPLY TAG` suffit pour un tag simple, comme le montre le succès de `team = crm`.
- D : `MANAGE` sert à gérer les droits ; il ne remplace pas `ASSIGN` sur un governed tag.
</details>

**Q3.** *(Objectif : tags and comments for discoverability)*
A team wants to document 40 columns of a new gold table quickly in Catalog Explorer. Which statement about AI-generated comments is correct?
- A. They are applied automatically to every table once enabled at the catalog level
- B. They are suggestions that a user with `MODIFY` on the table (or the owner) reviews, then accepts or edits
- C. They are the recommended way to detect PII columns
- D. Any user with `SELECT` on the table can generate and save them

<details><summary>Réponse</summary>

**B.** *AI generate* propose une description par objet ou par colonne ; l'utilisateur accepte ou modifie. Il faut être propriétaire ou avoir `MODIFY` (propriétaire seulement pour une vue ou une MV).
- A : il n'existe pas de réglage au niveau du workspace ou du catalog, et rien n'est appliqué sans revue.
- C : la doc déconseille de s'y fier pour classer des PII ; c'est le rôle de Data Classification.
- D : `SELECT` ne permet pas d'écrire des métadonnées.
</details>

**Q4.** *(Objectif : tags and comments for discoverability)*
Business users must be able to find which tables exist in catalog `prod`, read their descriptions and tags, and request access, without being able to read any data. Which grant meets this with least privilege?
- A. `` GRANT USE CATALOG, USE SCHEMA ON CATALOG prod TO `account users` ``
- B. `` GRANT SELECT ON CATALOG prod TO `account users` ``
- C. `` GRANT BROWSE ON CATALOG prod TO `account users` ``
- D. `` GRANT MANAGE ON CATALOG prod TO `account users` ``

<details><summary>Réponse</summary>

**C.** `BROWSE` sur le catalog permet de voir les métadonnées (nom, description, tags) et de demander l'accès, sans données et sans `USE CATALOG` / `USE SCHEMA`. C'est la recommandation Databricks.
- A : les `USE` permettent de traverser, mais sans privilège sur les objets les utilisateurs ne voient pas les tables.
- B : donne la lecture des données.
- D : permet de gérer les droits et de supprimer des objets : beaucoup trop large.
</details>

**Q5.** *(Objectif : tags and comments for discoverability)*
Analysts keep using an old summary table instead of its validated replacement. The governance team wants the trusted table flagged as trusted and the old one flagged as outdated directly in search results and Catalog Explorer. What should they do?
- A. Add the word "CERTIFIED" or "DEPRECATED" at the start of each table comment
- B. Set the system governed tag `system.certification_status` to `certified` on the new table and `deprecated` on the old one
- C. Set a table property `quality = certified` with `ALTER TABLE ... SET TBLPROPERTIES`
- D. Rename the old table with a `_deprecated` suffix

<details><summary>Réponse</summary>

**B.** `system.certification_status` est un system tag gouverné : coche pour `certified`, icône d'interdiction pour `deprecated`, filtre de recherche `certificationStatus:`. Il faut `ASSIGN` sur ce tag.
- A : un commentaire n'est ni contrôlé ni affiché comme signal de confiance.
- C : une propriété de table n'est pas un signal de certification reconnu par la recherche.
- D : renommer casse les requêtes et les jobs existants, sans signal standard.
</details>

**Q6.** *(Objectif : permission inheritance model)*
Group `analysts` has `USE CATALOG`, `USE SCHEMA` and `SELECT` granted on catalog `prod`. An admin runs `REVOKE SELECT ON TABLE prod.hr.salaries FROM analysts`. What is the result?
- A. The statement fails because `SELECT` was never granted on that table
- B. The statement succeeds and `analysts` can no longer read `prod.hr.salaries`
- C. The statement succeeds but `analysts` can still read `prod.hr.salaries` through the catalog-level grant
- D. The statement converts the catalog grant into table-level grants on every other table

<details><summary>Réponse</summary>

**C.** `REVOKE` réussit même si rien n'avait été accordé à ce niveau ; il ne retire que les droits posés sur cette table. Le `SELECT` hérité du catalog reste.
- A : la doc précise que `REVOKE` réussit même si le privilège n'avait pas été accordé.
- B : il n'y a pas de `DENY` dans UC ; un droit hérité ne se retire pas au niveau enfant.
- D : aucun mécanisme ne transforme un grant parent en grants enfants.
</details>

**Q7.** *(Objectif : permission inheritance model)*
Alice owns catalog `sandbox`. Bob has `USE CATALOG`, `USE SCHEMA` and `CREATE TABLE` on `sandbox.exp` and creates table `sandbox.exp.t1`. Bob then leaves the company. Which statement is correct?
- A. Alice owns `t1` automatically because ownership is inherited from the catalog
- B. Bob owns `t1`; as owner of the parent catalog, Alice can transfer its ownership, for example to a group
- C. Only an account admin can do anything with `t1`
- D. `t1` is dropped automatically when Bob's user is removed

<details><summary>Réponse</summary>

**B.** Le créateur devient propriétaire. La propriété ne s'hérite pas, mais le propriétaire d'un conteneur peut gérer les objets enfants, dont le transfert de propriété (``ALTER TABLE ... OWNER TO `group` ``).
- A : la propriété ne descend pas dans la hiérarchie.
- C : le propriétaire du catalog, un admin du metastore ou un détenteur de `MANAGE` peuvent aussi agir.
- D : supprimer un utilisateur ne supprime pas ses objets ; ils deviennent orphelins, d'où la bonne pratique de propriété par un groupe.
</details>

**Q8.** *(Objectif : permission inheritance model)*
Group `bi_users` has `USE CATALOG`, `USE SCHEMA` and `SELECT` on catalog `finance`. Their queries work in workspace `ws-prod` but fail with an access error in workspace `ws-analytics`, which is attached to the same metastore. What is the most likely cause?
- A. Privileges are not inherited across workspaces; grants must be repeated in each workspace
- B. Catalog `finance` is bound to `ws-prod` only; access from an unbound workspace is denied even with valid grants
- C. `bi_users` needs `ALL PRIVILEGES` on `finance` to query from a second workspace
- D. The grants were made on the metastore instead of the catalog

<details><summary>Réponse</summary>

**B.** Un catalog lié à certains workspaces est inaccessible depuis les autres, quels que soient les grants. Il faut ajouter `ws-analytics` à la liaison (éventuellement en lecture seule).
- A : les grants UC sont au niveau du metastore, valables dans tous les workspaces rattachés quand le catalog est ouvert.
- C : `ALL PRIVILEGES` ne contourne pas un binding, et serait contraire au moindre privilège.
- D : l'énoncé précise que les grants sont sur le catalog, et les requêtes marchent dans `ws-prod`.
</details>

**Q9.** *(Objectif : permission inheritance model)*
Group `data_eng_owners` owns view `prod.gold.v_sales`, which selects from `prod.silver.orders`. Group `analysts` has `USE CATALOG` on `prod` and `USE SCHEMA, SELECT` on schema `prod.gold`, and no privilege on schema `prod.silver`. Queries run on a serverless SQL warehouse. What happens when an analyst queries `v_sales`?
- A. The query fails: analysts also need `SELECT` on `prod.silver.orders`
- B. The query succeeds: `SELECT` on the view is inherited from the schema grant, and the underlying table is checked with the privileges of the view owner
- C. The query fails: `SELECT` granted on a schema applies to tables only, not to views
- D. The query succeeds only if analysts also have `BROWSE` on catalog `prod`
<details><summary>Réponse</summary>

**B.** Un `SELECT` sur le schema s'applique aux tables **et aux vues**, actuelles et futures. Pour lire une vue, il faut `SELECT` sur la vue + les deux `USE` ; les tables sous-jacentes sont résolues avec les droits du **propriétaire** de la vue (ici le groupe, qui doit garder `SELECT` sur `prod.silver.orders`).
- A : le lecteur n'a besoin d'aucun droit sur les tables sous-jacentes (sauf sur compute dedicated en DBR 15.3 et moins, pas sur un SQL warehouse).
- C : le `SELECT` hérité couvre aussi les vues.
- D : `BROWSE` sert à voir les métadonnées, il n'est pas nécessaire pour lire.
</details>

## Auto-test
1. SELECT is granted on a catalog to analysts. New schemas and tables are created later. What access do analysts have?
<details><summary>Réponse</summary>Ils peuvent lire les nouvelles tables : le privilège est hérité par les schemas et objets du catalog, y compris ceux créés après le grant (avec <code>USE CATALOG</code> / <code>USE SCHEMA</code>).</details>

2. You granted SELECT on schema prod.gold and want to exclude one table. Can you deny it at table level?
<details><summary>Réponse</summary>Non, UC n'a pas de <code>DENY</code>, et un <code>REVOKE</code> sur la table ne retire pas le droit hérité. Il faut déplacer la table dans un autre schema, ou accorder table par table au lieu du schema.</details>

3. Which mechanism helps users find all tables of the finance domain in Catalog Explorer?
<details><summary>Réponse</summary>Un tag (idéalement un governed tag, ex. <code>domain = finance</code>) sur les tables ou sur leur schema (hérité par les tables), interrogeable par la recherche ou <code>information_schema.table_tags</code>.</details>

4. An engineer who created many production tables leaves the company. How should this have been prevented, and who can fix it now?
<details><summary>Réponse</summary>Donner la propriété des objets à un groupe ou un service principal (<code>ALTER ... OWNER TO</code>). Pour corriger : le propriétaire du schema ou du catalog, un admin du metastore ou un détenteur de <code>MANAGE</code> peut transférer la propriété.</details>

5. What is the difference between a tag and a governed tag?
<details><summary>Réponse</summary>Un governed tag est défini au niveau du compte avec une tag policy (valeurs autorisées, permission <code>ASSIGN</code> pour l'assigner) et peut piloter ABAC. Un tag simple est une paire clé/valeur libre, posée avec <code>APPLY TAG</code>, ignorée par ABAC.</details>

## Sources
- https://docs.databricks.com/aws/en/database-objects/tags
- https://docs.databricks.com/aws/en/admin/governed-tags/
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-set-tag
- https://docs.databricks.com/aws/en/sql/language-manual/information-schema/table_tags
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-comment
- https://docs.databricks.com/aws/en/comments/ai-comments
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/certify-deprecate-data
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-discovery
- https://docs.databricks.com/aws/en/discover/discover-page
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/access-control/permissions-concepts
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/ownership
- https://docs.databricks.com/aws/en/sql/language-manual/security-show-grant
- https://docs.databricks.com/aws/en/catalogs/binding
- https://docs.databricks.com/aws/en/views/ — droits pour lire une vue, droits du propriétaire vérifiés sur les tables sous-jacentes
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-information-schema — `system.information_schema` (tous les catalogs du metastore)
