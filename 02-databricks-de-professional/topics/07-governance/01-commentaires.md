# Les commentaires Unity Catalog — Databricks DE Professional
> Fiche détaillée du sujet « Commentaires » de la mind map de [07 — Data Governance](../07-governance.md). Section(s) du guide officiel : **Section 7 — Data Governance** (« Demonstrate understanding of Unity Catalog tags and comments as mechanisms for adding metadata to securable objects to improve data discoverability »).

## L'essentiel en 5 lignes
- Un **commentaire** décrit *ce qu'est* un objet (table, colonne, schema…) ; il est indexé par la recherche, lu par Genie et l'assistant, et exposé dans la colonne `comment` d'`information_schema`.
- Syntaxe : `COMMENT ON <objet> IS '...'` ; `COMMENT ON COLUMN t.c` exige **DBR 16.1+**, la forme multi-colonnes `COMMENT ON TABLE t COLUMN (...)` **DBR 16.4 LTS+**, une **MV** **DBR 16.3+** ; retirer = `IS NULL`.
- Droits : table et ses colonnes = **`MODIFY`** (ou propriétaire) ; **vue** (et ses colonnes) = **propriétaire** seulement ; catalog, schema, volume, connection = propriétaire ou **`MANAGE`** ; share, recipient, provider = propriétaire.
- **AI generate** (Catalog Explorer) : **suggestion** à accepter ou modifier, jamais appliquée seule, **aucun réglage** workspace ou catalog ; vue et MV = propriétaire seulement ; à ne **pas** utiliser pour détecter des PII.
- Les commentaires se définissent **dans le code** (DDL `COMMENT`, `@dp.table(comment=...)`, `schema="c INT COMMENT '...'"`) pour être versionnés et redéployés à l'identique.

## COMMENT ON objet
### Syntaxe complète
```sql
COMMENT ON
  { CATALOG catalog_name
  | COLUMN relation_name . column_name          -- DBR 16.1+
  | CONNECTION connection_name                  -- DBR 13.3 LTS+, UC only
  | PROVIDER provider_name                      -- DBR 11.3 LTS+, UC only
  | RECIPIENT recipient_name                    -- DBR 11.3 LTS+, UC only
  | { SCHEMA | DATABASE } schema_name
  | SHARE share_name                            -- DBR 11.3 LTS+, UC only
  | TABLE relation_name                         -- table, streaming table, vue, MV (MV : DBR 16.3+)
  | VOLUME volume_name }                        -- DBR 13.3 LTS+
  IS comment                                    -- littéral STRING ou NULL

-- Plusieurs colonnes d'un coup (DBR 16.4 LTS+, Databricks SQL)
COMMENT ON TABLE relation_name COLUMN ( { column_name IS comment } [, ...] )
```
- `comment` est un **littéral `STRING`** ou **`NULL`** : pas d'expression, pas de variable.
- `relation_name` ne doit pas contenir de spécification temporelle (`VERSION AS OF`) ni d'options.
- Catalogs, shares, recipients et providers : **Unity Catalog uniquement**.
- Forme multi-colonnes : référencer deux fois la même colonne lève `NOT_SUPPORTED_CHANGE_SAME_COLUMN`.

### Exemples
```sql
COMMENT ON CATALOG prod IS 'Données de production, propriétaire : data-platform';
COMMENT ON SCHEMA prod.gold IS 'Couche gold : tables prêtes pour la BI';
COMMENT ON TABLE prod.gold.orders IS 'Commandes, grain = 1 ligne par commande, source = ERP';
COMMENT ON COLUMN prod.gold.orders.amount IS 'Montant TTC en EUR';
COMMENT ON TABLE prod.gold.orders COLUMN (
  order_id   IS 'Identifiant ERP, unique',
  order_date IS 'Date de commande (UTC)');
COMMENT ON VOLUME prod.raw.landing IS 'Dépôt des fichiers fournisseurs';
COMMENT ON CONNECTION pg_crm IS 'Connexion Lakehouse Federation vers le CRM PostgreSQL';
COMMENT ON TABLE prod.gold.orders IS NULL;     -- retire le commentaire
```

### Les autres manières de poser un commentaire
| Moyen | Exemple | Remarque |
|---|---|---|
| Dans le `CREATE` | `CREATE TABLE t (id BIGINT COMMENT 'clé') COMMENT 'Ma table'` | Le plus sûr : versionné avec le DDL |
| `ALTER TABLE ... ALTER COLUMN` | `ALTER TABLE t ALTER COLUMN c COMMENT 'Montant TTC'` | Exige `MODIFY` ; plusieurs colonnes : `ALTER COLUMN a COMMENT '..', b COMMENT '..'` |
| Catalog Explorer | Onglet *Overview* → *Description* ; crayon sur une colonne | Lance un `ALTER` en coulisse |
| Pipeline Python | `@dp.table(comment="...", schema="id INT COMMENT 'ID client'")` | Le `comment` devient le commentaire UC |
| Pipeline SQL | `CREATE OR REFRESH STREAMING TABLE t (id INT COMMENT '...') COMMENT '...' AS ...` | Idem |

- Différence de forme : `COMMENT ON COLUMN` s'applique **une colonne par instruction** (ou la forme `COMMENT ON TABLE ... COLUMN (...)` en DBR 16.4 LTS+), alors que `ALTER TABLE ... ALTER COLUMN` accepte plusieurs colonnes séparées par des virgules.
- Contraste avec les tags : on peut commenter plusieurs colonnes en une instruction, mais **pas** taguer plusieurs colonnes dans un même `ALTER TABLE ... SET TAGS` (voir [02 — Tags](02-tags.md)).
- Vue créée `WITH SCHEMA EVOLUTION` : ses commentaires de colonnes sont **re-remplis depuis la requête** de la vue à la prochaine référence. Un commentaire posé à la main peut donc être écrasé.

### Ce qui se passe à l'enregistrement
- Un commentaire est une **modification de métadonnées** : l'opération apparaît dans `DESCRIBE HISTORY` de la table Delta (mise à jour du schéma ou des métadonnées).
- Comme tout `ALTER`, il peut entrer en conflit avec un **pipeline** ou un **job** qui écrit dans la table au même moment (la doc des commentaires IA le signale explicitement).
- Sur une table produite par un **pipeline Lakeflow**, le pipeline redéfinit la table à chaque mise à jour : un commentaire posé à la main par `COMMENT ON` peut être remplacé par celui du code au prochain run (à vérifier). Règle pratique : commenter **dans la définition du pipeline**.

## MODIFY sur table
### Qui peut commenter quoi
| Objet | Privilège requis (UC) |
|---|---|
| **Table** (et streaming table) | **`MODIFY`** sur la table, ou propriétaire |
| **Colonne d'une table** | **`MODIFY`** sur la table, ou propriétaire |
| **Vue** et colonnes de vue | **Propriétaire** de la vue |
| **Materialized view** | Propriétaire (`COMMENT ON TABLE` sur une MV : DBR 16.3+) |
| **Catalog** | Propriétaire ou **`MANAGE`** |
| **Schema** | Propriétaire ou **`MANAGE`** |
| **Volume** | Propriétaire ou **`MANAGE`** |
| **Connection** | Propriétaire ou **`MANAGE`** |
| **Share, recipient, provider** | **Propriétaire** seulement |

- Pour une table ou une colonne, il faut aussi atteindre l'objet : **`USE CATALOG`** + **`USE SCHEMA`** (règle générale de UC).
- **`SELECT`** ne suffit **jamais** pour commenter : c'est un droit de lecture.
- **`APPLY TAG`** ne suffit pas non plus : il sert aux tags, pas aux commentaires.
- Pourquoi `MODIFY` sur une table mais **propriétaire** sur une vue ? Une vue n'a pas de `MODIFY` (pas de données propres à modifier) ; toute modification de sa définition ou de ses métadonnées revient au propriétaire. Pour qu'une équipe puisse documenter ses vues, donner la **propriété de la vue à un groupe** (voir [06 — Propriété](06-propriete.md)).
- `MANAGE` sur un schema ne donne pas `MODIFY` sur ses tables : un détenteur de `MANAGE` peut commenter le schema, mais doit s'accorder `MODIFY` (ce qu'il peut faire) pour commenter une table.

### Arbre de décision « peut-il commenter ? »
1. Est-il propriétaire de l'objet ? → oui.
2. L'objet est une table / streaming table ? → `MODIFY` (direct ou hérité du schema / catalog) + 2 `USE`.
3. L'objet est une vue ou une MV ? → seulement s'il est propriétaire (ou membre du groupe propriétaire).
4. Catalog, schema, volume, connection ? → `MANAGE` suffit.
5. Share, recipient, provider ? → propriétaire uniquement.

## AI generate à relire
### Fonctionnement
- Dans **Catalog Explorer**, sur la page d'un objet : bouton **AI generate** pour la description, et **AI generate** au-dessus des colonnes pour proposer un commentaire **pour chaque colonne** de la table.
- Objets supportés : **catalogs, schemas, tables, vues, materialized views, colonnes de table, fonctions, modèles, volumes**.
- Le commentaire est produit par un **LLM** à partir des métadonnées (schéma, noms de colonnes…). Il s'affiche dans une carte *AI Suggested Description* : **Accept** ou **Edit**, puis enregistrement.
- **Rien n'est appliqué automatiquement**. « There is no workspace-level or catalog-level toggle to enable or disable AI-generated comments » : on ne peut pas « activer les commentaires IA sur tout un catalog ».
- Génération **objet par objet**, à la demande, uniquement dans Catalog Explorer (pas de SQL pour générer). La génération en masse se limite aux **colonnes d'une table**.
- Aides d'édition : assistant en ligne **Shorten text** et **Translate text**.
- **Langue** : celle des paramètres d'interface du workspace par défaut ; sélecteur de langue dans la carte *AI Suggested Description* (choix gardé dans le stockage local du navigateur, ajouté en avril 2026).

### Permissions
| Action | Qui |
|---|---|
| Générer et enregistrer (la plupart des objets) | Propriétaire ou **`MODIFY`** |
| Générer et enregistrer (**vue**, **MV**) | **Propriétaire** seulement |
| Modifier ensuite | Propriétaire ou `MODIFY` ; ou SQL `COMMENT ON` / `ALTER` |
| Voir les commentaires enregistrés | **`BROWSE`** sur le catalog suffit (sans `USE CATALOG` / `USE SCHEMA`) |

### Limites et avertissements officiels
- « **AI models are not always accurate** » : relecture humaine avant d'enregistrer.
- « Saving comments triggers an `ALTER` SQL command, which can **disrupt Databricks pipelines and jobs** » : éviter d'enregistrer pendant une écriture de production.
- « The model should **not be relied on for data classification tasks such as detecting columns with PII** » : pour les PII, c'est **Data Classification** (tags système `class.*`, voir [03 — Governed tags](03-governed-tags.md) et [06/04 — Anonymisation](../06-security-compliance/04-anonymisation.md)).
- Le modèle n'est pas nommé dans la doc (fonctionnalité « partner-powered AI » possible selon le workspace, à vérifier).
- Les commentaires IA nourrissent ensuite la **recherche intelligente** : ils donnent du contexte au jargon de l'entreprise.

### Usage en production
- Bon usage : amorcer la documentation de dizaines de colonnes, puis faire relire par le **data owner**.
- Mauvais usage : accepter en bloc, documenter une vue dont on n'est pas propriétaire, compter dessus pour la conformité.
- Pour que la doc reste vraie après redéploiement : **reporter** les commentaires acceptés dans le DDL ou le code du pipeline.

## information_schema : la colonne comment
### Où lire les commentaires
| Objet | Vue `information_schema` | Colonne |
|---|---|---|
| Catalog | `CATALOGS` | `COMMENT` |
| Schema | `SCHEMATA` | `COMMENT` (affiché comme *Description* dans Catalog Explorer) |
| Table, vue, MV, streaming table | `TABLES` | `COMMENT` (« An optional comment that describes the relation ») |
| Colonne | `COLUMNS` | `COMMENT` (« Optional description of the column », hors standard SQL) |
| Volume | `VOLUMES` | `COMMENT` (et `VOLUME_OWNER`) |

```sql
-- Tables sans description dans le catalog prod (dette de documentation)
SELECT table_schema, table_name, table_type, table_owner
FROM prod.information_schema.tables
WHERE comment IS NULL AND table_schema <> 'information_schema';

-- Colonnes non documentées des tables gold
SELECT table_name, column_name
FROM prod.information_schema.columns
WHERE table_schema = 'gold' AND comment IS NULL;

-- Tous les catalogs du metastore d'un coup (hors hive_metastore)
SELECT table_catalog, table_schema, table_name, comment
FROM system.information_schema.tables
WHERE comment ILIKE '%client%';
```
- `<catalog>.information_schema` couvre **ce catalog** ; `system.information_schema` couvre **tous les catalogs du metastore**, **sans** `hive_metastore`.
- Résultats **filtrés selon les privilèges** de celui qui interroge ; pas besoin d'un `SELECT` explicite sur `information_schema`.
- Autres moyens : `DESCRIBE TABLE EXTENDED t` (commentaires de table et colonnes), `DESCRIBE SCHEMA EXTENDED s`, `DESCRIBE CATALOG EXTENDED c`, Catalog Explorer, REST API Unity Catalog (champ `comment`).

### Qui consomme les commentaires
- **Recherche du workspace** : indexe les commentaires de tables et vues, les noms et commentaires de colonnes.
- **Catalog Explorer** : *Description* de l'objet et des colonnes.
- **Genie** et l'**assistant** : les commentaires de tables et colonnes servent de contexte pour générer du SQL juste.
- Utilisateurs avec seulement **`BROWSE`** : voient la description pour décider de **demander l'accès**.

## Métadonnées dans le code
```python
from pyspark import pipelines as dp

@dp.table(
    comment="Commandes nettoyées, grain = 1 ligne par commande",
    schema="""order_id BIGINT COMMENT 'Identifiant ERP',
              amount DECIMAL(10,2) COMMENT 'Montant TTC en EUR',
              order_date DATE COMMENT 'Date de commande (UTC)'""",
    table_properties={"quality": "silver"})
def silver_orders():
    return spark.readStream.table("prod.bronze.orders")
```
- Le `comment` du décorateur et les `COMMENT` du `schema` deviennent les **commentaires UC** (Catalog Explorer, `information_schema`).
- `table_properties` = **propriétés Delta**, ni commentaires ni tags UC.
- `@dp.table` n'a **pas** de paramètre `tags` : les tags se posent par une tâche SQL après le pipeline (voir [02 — Tags](02-tags.md)).
- Dans un bundle, le DDL versionné (fichiers `.sql` des tâches ou du pipeline) garantit qu'un redéploiement remet la documentation à l'identique ([01/01 — Bundles](../01-code-python-sql/01-bundles.md)).

## Tableaux de comparaison / de décision
### Commentaire, tag, propriété de table
| | Commentaire | Tag UC | `TBLPROPERTIES` |
|---|---|---|---|
| Rôle | Décrire en langage naturel | Classer (clé / valeur) | Régler le comportement Delta |
| Indexé par la recherche | Oui | Oui (`tag:`) | Non |
| `information_schema` | Colonne `comment` | `*_tags` | Non (`SHOW TBLPROPERTIES`) |
| Utilisé par ABAC | Non | Governed tags seulement | Non |
| Droit (table) | `MODIFY` | `APPLY TAG` (+ `ASSIGN` si gouverné) | Modifier la table (à vérifier) |
| Plusieurs colonnes par instruction | Oui | Non | Sans objet |

### Quel outil pour documenter ?
| Besoin | Réponse |
|---|---|
| Décrire 40 colonnes vite | **AI generate** au-dessus des colonnes, puis relecture |
| Doc qui survit aux redéploiements | `COMMENT` dans le DDL ou le pipeline |
| Liste des tables non documentées | `information_schema.tables WHERE comment IS NULL` |
| Commenter une vue d'une autre équipe | Impossible sans propriété : demander au propriétaire ou transférer à un groupe |
| Repérer les colonnes PII | **Data Classification**, pas les commentaires IA |
| Rendre une table trouvable par les métiers | Commentaire + tags + `BROWSE` sur le catalog |

## Pièges d'examen
- **`SELECT` sur la table pour la commenter** : non, il faut **`MODIFY`** (ou être propriétaire).
- **`MODIFY` pour commenter une vue** : une vue se commente par son **propriétaire** uniquement.
- **`COMMENT ON COLUMN` sur un cluster DBR 15.4** : il faut **DBR 16.1+** (ou `ALTER TABLE ... ALTER COLUMN ... COMMENT`, plus ancien).
- **Retirer un commentaire avec `IS ''`** : la doc documente **`IS NULL`**.
- **« Activer les commentaires IA au niveau du catalog »** : il n'existe aucun réglage ; ce sont des suggestions à relire, objet par objet.
- **Se servir des commentaires IA pour trouver les PII** : la doc l'exclut explicitement.
- **Enregistrer des commentaires IA pendant un job d'écriture** : l'`ALTER` peut perturber le job.
- **Documenter dans un wiki externe** : non découvrable par la recherche, Genie ou `BROWSE`.
- **Croire que `table_properties={"comment": ...}` remplace le paramètre `comment`** : utiliser le paramètre `comment` du décorateur.
- **Penser que `system.information_schema` inclut `hive_metastore`** : non.

## Questions flash
1. Quel privilège faut-il pour commenter une colonne d'une table UC ?
<details><summary>Réponse</summary>

**`MODIFY`** sur la table (ou en être propriétaire), plus `USE CATALOG` et `USE SCHEMA`.
</details>

2. Et pour commenter une vue ?
<details><summary>Réponse</summary>

Être **propriétaire** de la vue (ou membre du groupe propriétaire).
</details>

3. Quelle version de DBR pour `COMMENT ON COLUMN` ? Et pour `COMMENT ON TABLE t COLUMN (a IS '..', b IS '..')` ?
<details><summary>Réponse</summary>

**DBR 16.1+** pour `COMMENT ON COLUMN` ; **DBR 16.4 LTS+** pour la forme multi-colonnes. Databricks SQL supporte les deux.
</details>

4. Comment retirer le commentaire d'une table ?
<details><summary>Réponse</summary>

`COMMENT ON TABLE t IS NULL;`
</details>

5. Qui peut commenter un schema ?
<details><summary>Réponse</summary>

Son propriétaire ou un détenteur de **`MANAGE`** sur le schema.
</details>

6. Les commentaires générés par l'IA sont-ils appliqués automatiquement si on l'active pour le catalog ?
<details><summary>Réponse</summary>

Non : il n'existe **aucun réglage** workspace ou catalog ; ce sont des **suggestions** à accepter ou modifier, objet par objet, dans Catalog Explorer.
</details>

7. Quel privilège minimal pour **voir** les commentaires enregistrés d'une table sans lire ses données ?
<details><summary>Réponse</summary>

**`BROWSE`** sur le catalog, sans `USE CATALOG` ni `USE SCHEMA`.
</details>

8. Comment lister toutes les tables sans description de tous les catalogs du metastore ?
<details><summary>Réponse</summary>

`SELECT ... FROM system.information_schema.tables WHERE comment IS NULL` (résultats filtrés selon tes droits, sans `hive_metastore`).
</details>

9. Pourquoi ne pas enregistrer des commentaires IA pendant qu'un pipeline écrit dans la table ?
<details><summary>Réponse</summary>

L'enregistrement lance un **`ALTER`**, qui peut **perturber** les pipelines et jobs en cours.
</details>

10. Comment commenter une colonne d'une table de pipeline Python ?
<details><summary>Réponse</summary>

Dans le paramètre `schema` du décorateur : `schema="id INT COMMENT 'ID client'"` ; le paramètre `comment` décrit la table.
</details>

## Sources
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-comment — syntaxe `COMMENT ON`, versions DBR (16.1, 16.3, 16.4 LTS), privilèges par objet, `IS NULL`
- https://docs.databricks.com/aws/en/comments/ai-comments — objets supportés, permissions, aucun réglage global, avertissements `ALTER` et PII, langue
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-alter-table — `ALTER COLUMN ... COMMENT`, `MODIFY`
- https://docs.databricks.com/aws/en/sql/language-manual/information-schema/tables — colonne `COMMENT`, `TABLE_OWNER`, `TABLE_TYPE`
- https://docs.databricks.com/aws/en/sql/language-manual/information-schema/columns — colonne `COMMENT`
- https://docs.databricks.com/aws/en/sql/language-manual/information-schema/schemata — `COMMENT` affiché comme *Description*
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-information-schema — `system.information_schema`, sans `hive_metastore`, filtrage par privilèges
- https://docs.databricks.com/aws/en/search/ — commentaires et colonnes indexés par la recherche
- https://docs.databricks.com/aws/en/ldp/developer/ldp-python-ref-table — paramètres `comment`, `schema`, `table_properties`, pas de `tags`
- https://docs.databricks.com/aws/en/release-notes/product/2026/april — sélecteur de langue des commentaires IA
