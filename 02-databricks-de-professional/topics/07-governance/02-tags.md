# Les tags Unity Catalog — Databricks DE Professional
> Fiche détaillée du sujet « Tags » de la mind map de [07 — Data Governance](../07-governance.md). Section(s) du guide officiel : **Section 7 — Data Governance** (« Demonstrate understanding of Unity Catalog tags and comments as mechanisms for adding metadata to securable objects to improve data discoverability »).

## L'essentiel en 5 lignes
- **Principe** : un tag **classe** un objet (clé, valeur optionnelle) ; il sert à la recherche et, s'il est gouverné, à ABAC.
- Droits : propriétaire, ou **`APPLY TAG`** sur l'objet + `USE CATALOG` + `USE SCHEMA` ; pour un governed tag, **`ASSIGN`** en plus.
- Syntaxe : `ALTER ... SET TAGS ('k' = 'v')` (**DBR 13.3 LTS+**) ou `SET TAG ON <objet> k = v` (**DBR 16.1+**, un seul tag).
- Limites : **50** tags par objet, **1 000** tags de colonnes par table, **256** caractères par clé ou valeur ; clés sensibles à la casse.
- Un tag de catalog ou de schema descend aux objets, **pas aux colonnes** ; même clé à deux niveaux : le plus spécifique gagne.

## Forme d'un tag et règles de nommage
### Clé et valeur

| Forme | Exemple | Usage |
|---|---|---|
| Clé = valeur | `domain = sales` | Classer selon un axe (domaine, couche, sensibilité) |
| Clé seule | `pii`, `finance_metric` | Drapeau binaire (« contient des PII ») |
| Clé gouvernée | `sensitivity = high` | Valeur imposée par une tag policy ([03](03-governed-tags.md)) |

- Dans Catalog Explorer, la clé est obligatoire ; la valeur est requise ou non selon la clé (pour un governed tag, selon sa policy).
- Un tag clé seule apparaît dans `information_schema.*_tags` avec une **valeur vide**.

### Règles de nommage
- Clés **sensibles à la casse** : `Sales` et `sales` sont deux tags distincts.
- Clé et valeur : **256 caractères** max chacune.
- Pas d'espace au **début** ni à la **fin** de la clé ou de la valeur.
- Caractères interdits dans une **clé** (page des tags UC) : `.` `,` `-` `=` `/` `:` . La page des governed tags liste pour les clés et valeurs gouvernées : `*` `.` `/` `<` `>` `%` `&` `?` `\` `=` et les caractères de contrôle (ASCII 0-31). Retenir : **pas de point, pas de `=`, pas de `/`** dans une clé.
- **Préfixes réservés** aux system tags gérés par Databricks : **`system.`** et **`class.`** (aussi `sap.` et `ai.`) ; impossible de créer ou modifier un tag sous ces préfixes. Voir [03 — Governed tags](03-governed-tags.md).
- La **recherche par tag** exige le terme **exact** (clé ou valeur).

### Tags UC, tags d'usage, propriétés : ne pas confondre

| Mécanisme | Sur quoi | Sert à |
|---|---|---|
| **Tag UC** | Securables UC (et certains objets workspace : dashboards, Genie, apps, notebooks) | Découverte, classement, ABAC (si gouverné) |
| **Custom tags / usage tags** | Clusters, SQL warehouses, jobs, pipelines | Attribution des coûts (`system.billing.usage.custom_tags`), voir [05/07 — Coûts](../05-cost-performance/07-couts.md) |
| **`TBLPROPERTIES`** | Tables Delta | Réglages Delta (`delta.*`) ou métadonnées libres non indexées |

- Les **jobs** et les ressources de calcul **ne portent pas** de tags UC ni de governed tags : ils ont leur propre mécanisme de tags.

## Droits et syntaxe pour poser un tag
### Privilèges

| Action | Il faut |
|---|---|
| Poser / retirer un tag simple sur une table | Propriétaire, **ou** `APPLY TAG` sur la table + `USE SCHEMA` + `USE CATALOG` |
| Taguer une **colonne** | `APPLY TAG` sur la **table** (ou la vue) + les 2 `USE` |
| Taguer une **version** de modèle | `APPLY TAG` sur le registered model |
| Poser un **governed tag** | Ce qui précède **+ `ASSIGN`** sur ce governed tag |
| Taguer un objet de **métadonnées externes** (Public Preview, DBR 18.2+) | `APPLY TAG` ; pas de `USE` (hors catalog/schema) |

- `APPLY TAG` est inclus dans **`ALL PRIVILEGES`** d'une table ou d'un volume (« Implies the ability to perform `SELECT`, `MODIFY`, and `APPLY TAG` »).
- `APPLY TAG` s'accorde aussi sur un **schema** ou un **catalog** : par l'héritage des privilèges, il couvre tous les objets enfants, actuels et futurs.
- `MODIFY` ne donne **pas** le droit de taguer, et `APPLY TAG` ne donne **pas** le droit de commenter (`MODIFY`).

```sql
-- Data stewards : taguer tous les objets du schema gold, sans lire les données
GRANT USE CATALOG ON CATALOG prod TO `stewards`;
GRANT USE SCHEMA, APPLY TAG ON SCHEMA prod.gold TO `stewards`;
```

### Syntaxe DBR 13.3 LTS+ : `ALTER ... SET TAGS`
```sql
ALTER CATALOG prod SET TAGS ('env' = 'prod');
ALTER SCHEMA prod.gold SET TAGS ('layer' = 'gold');
ALTER TABLE prod.gold.orders SET TAGS ('domain' = 'sales', 'owner_team' = 'data-eng');
ALTER TABLE prod.gold.orders ALTER COLUMN customer_email SET TAGS ('pii' = 'email');
ALTER TABLE prod.gold.orders UNSET TAGS ('owner_team');
ALTER TABLE prod.gold.orders ALTER COLUMN customer_email UNSET TAGS ('pii');
ALTER VOLUME prod.raw.landing SET TAGS ('source' = 'sftp');
```
- Plusieurs tags par instruction, mais **une seule colonne** par `ALTER TABLE ... ALTER COLUMN ... SET TAGS` (contrairement aux commentaires).
- Clés et valeurs entre **apostrophes** (littéraux de chaîne).

### Syntaxe DBR 16.1+ : `SET TAG ON` / `UNSET TAG ON`
```sql
SET TAG ON {
    CATALOG catalog_name
  | COLUMN relation_name . column_name
  | EXTERNAL METADATA external_metadata_name     -- Public Preview, DBR 18.2+
  | { FUNCTION | PROCEDURE } function_name       -- DBR 18.1+
  | { SCHEMA | DATABASE } schema_name
  | SECRET secret_name
  | TABLE relation_name
  | VIEW relation_name
  | VOLUME volume_name
} tag_key [ = tag_value ]

SET TAG ON CATALOG prod `cost_center` = `hr`;
SET TAG ON TABLE prod.gold.orders domain = sales;
SET TAG ON COLUMN prod.gold.orders.amount finance_metric;     -- clé seule
UNSET TAG ON COLUMN prod.gold.orders.amount finance_metric;
SET TAG ON FUNCTION prod.gold.mask_email cost_center = hr;
```
- `tag_key` et `tag_value` sont des **identifiants** (backticks si caractères spéciaux), pas des chaînes entre apostrophes.
- **Un tag par instruction**.
- Si une assignation **avec la même clé existe déjà**, `SET TAG ON` **lève une exception** : faire `UNSET TAG` puis `SET TAG` pour changer la valeur.
- Autres moyens : Catalog Explorer (*Overview* → *Tags*), MLflow Client API (modèles).

### Supprimer une colonne portant un governed tag
- `ALTER TABLE ... DROP COLUMN` **échoue** si la colonne porte des **governed tags**.
- Procédure : `UNSET TAG ON COLUMN cat.sch.tbl.col <tag_key>;` puis `ALTER TABLE ... DROP COLUMN col`. Pour effacer réellement les données, suivre la procédure de suppression (sinon le **time travel** peut les exposer, voir [06/06 — Purge RGPD](../06-security-compliance/06-purge-rgpd.md)).

## Limites et précautions

| Limite | Valeur |
|---|---|
| Tags par securable (table **ou** colonne) | **50** (tags propagés inclus) |
| Tags de colonnes, toutes colonnes d'une table | **1 000** |
| Longueur d'une clé / d'une valeur | **256** caractères |
| Colonnes par `ALTER TABLE ... SET TAGS` | **1** |
| Governed tags par compte | **1 000** ([03](03-governed-tags.md)) |
| Valeurs autorisées par governed tag | **500** |

- Conséquence de design : ne pas créer un tag par attribut technique ; garder quelques **axes stables** (`domain`, `layer`, `sensitivity`, `owner_team`, `system.certification_status`).
- **Prudence** : les tags sont stockés **en clair** et peuvent être **répliqués globalement**. Jamais de donnée personnelle ou sensible dans une clé ou une valeur (pas `contact = jean@x.com`).

## Héritage des tags : jusqu'aux objets, pas aux colonnes
### Règles
- Un tag posé sur un **catalog** s'applique aux schemas et tables qu'il contient ; un tag de **schema** aux tables, vues, volumes… du schema.
- « Tags **don't inherit to the column level** » : un tag `pii` sur la table ne tague pas ses colonnes, et un tag de schema non plus.
- L'héritage joue pour la **recherche** et pour l'**évaluation des politiques ABAC**.
- Même clé posée à plusieurs niveaux : « **the most specific assignment applies** » (la valeur de la table l'emporte sur celle du schema).
- La **recherche par tag** renvoie les objets tagués directement **et** ceux qui héritent du tag d'un catalog ou schema parent.
- L'héritage des **tags** n'est pas l'héritage des **privilèges** : un tag de catalog ne donne aucun droit ; `APPLY TAG` accordé sur un schema donne le droit de taguer les enfants.

### Exemple
```sql
ALTER SCHEMA prod.gold SET TAGS ('layer' = 'gold', 'domain' = 'shared');
ALTER TABLE prod.gold.orders SET TAGS ('domain' = 'sales');
```

| Objet | `layer` | `domain` |
|---|---|---|
| `prod.gold.orders` | `gold` (hérité) | `sales` (direct, plus spécifique) |
| `prod.gold.customers` | `gold` (hérité) | `shared` (hérité) |
| Colonne `orders.amount` | aucun | aucun |


### Tag propagation (Beta) : autre chose que l'héritage
- **Héritage** = vers le **bas** de la hiérarchie (catalog → schema → table).
- **Propagation** (Beta, activée par un workspace admin dans *Previews*) = le long du **lineage** : un governed tag d'une table source est copié sur les tables **dérivées**. Seulement les **governed tags**, réglée par tag (`MANAGE` sur le tag), voir [03 — Governed tags](03-governed-tags.md).

## Retrouver les tags : information_schema et recherche
### Les 5 vues

| Vue | Colonnes |
|---|---|
| `catalog_tags` | `catalog_name`, `tag_name`, `tag_value` |
| `schema_tags` | `catalog_name`, `schema_name`, `tag_name`, `tag_value` |
| `table_tags` | `catalog_name`, `schema_name`, `table_name`, `tag_name`, `tag_value` (tables, **vues** et **MV**) |
| `column_tags` | `catalog_name`, `schema_name`, `table_name`, `column_name`, `tag_name`, `tag_value` |
| `volume_tags` | `catalog_name`, `schema_name`, `volume_name`, `tag_name`, `tag_value` |

- Pas de vue de tags pour les **fonctions** dans la liste officielle.
- Disponibles en DBR 13.3 LTS+ et Databricks SQL, **Unity Catalog seulement**.
- `<catalog>.information_schema` = ce catalog ; **`system.information_schema`** = tous les catalogs du metastore (sans `hive_metastore`).
- Résultats **filtrés** : « Information is displayed only for catalogs the user has permission to interact with ».

```sql
-- Toutes les colonnes PII de tous les catalogs, avec la valeur du tag
SELECT catalog_name, schema_name, table_name, column_name, tag_value
FROM system.information_schema.column_tags
WHERE tag_name = 'pii';

-- Tables gold sans tag domain (gouvernance « tag obligatoire »)
SELECT t.table_schema, t.table_name
FROM prod.information_schema.tables t
LEFT JOIN prod.information_schema.table_tags g
  ON g.schema_name = t.table_schema AND g.table_name = t.table_name AND g.tag_name = 'domain'
WHERE t.table_schema = 'gold' AND g.tag_name IS NULL;

-- Tables tagées clé seule
SELECT table_name FROM prod.information_schema.table_tags
WHERE tag_name = 'deprecated_soon' AND (tag_value IS NULL OR tag_value = '');
```

### Ce qui ne marche pas pour retrouver des tags

| Outil | Pourquoi non |
|---|---|
| `SHOW TBLPROPERTIES` | Les tags UC ne sont **pas** des propriétés de table |
| `DESCRIBE HISTORY` | Liste des opérations Delta, pas l'état des tags |
| `system.access.audit` | Dit **qui** a posé ou retiré un tag et **quand**, pas l'état actuel |

### Recherche par tag
- Barre de recherche : `tag:<clé>` ou `tag:<clé>:<valeur>` (terme exact) ; filtre *Tag* dans la page de résultats.
- Objets recherchables par tag : tables, vues, modèles, volumes, fonctions, dashboards, Genie Agents, notebooks, fichiers de visual data prep. **Catalogs, schemas et colonnes** ne sont **pas** recherchables par tag (mais leur tag hérité fait remonter les tables).
- Pour voir un résultat de recherche par tag, il faut au moins **`BROWSE`** sur l'objet (ou ses parents) : voir [04 — Découverte](04-decouverte.md).

## Métadonnées dans le code
- `@dp.table` n'a **pas** de paramètre `tags` ; `table_properties` / `TBLPROPERTIES` sont des **propriétés Delta** : ni recherche par tag, ni `table_tags`, ni ABAC.
- Pattern de production : tâche SQL **après** le pipeline dans le même job, versionnée dans le bundle.
```yaml
resources:
  jobs:
    gold_refresh:
      tasks:
        - task_key: pipeline
          pipeline_task: { pipeline_id: ${resources.pipelines.gold.id} }
        - task_key: apply_tags
          depends_on: [{ task_key: pipeline }]
          sql_task:
            warehouse_id: ${var.warehouse_id}
            file: { path: ../sql/apply_tags.sql }
```
- `apply_tags.sql` contient les instructions de tag versionnées. `SET TAG ON` lève une exception si la clé existe déjà : le script doit retirer le tag (`UNSET TAG ON`) avant de le reposer.
- Le *Run as* du job doit avoir `APPLY TAG` (+ `ASSIGN` pour les governed tags).

## Tableaux de décision

| Besoin | Solution |
|---|---|
| Classer toutes les tables d'un schema | Tag sur le **schema** (hérité), pas un tag par table |
| Marquer une colonne sensible | Tag sur la **colonne** (un tag de table ne descend pas) |
| Valeur imposée dans une liste fermée | **Governed tag** |
| Piloter un masque ou un filtre ABAC | **Governed tag** (les tags simples sont ignorés) |
| Lister les colonnes taguées `pii` d'un catalog | `<cat>.information_schema.column_tags` |
| Idem sur tous les catalogs | `system.information_schema.column_tags` |
| Donner à des stewards le droit de taguer sans lire | `APPLY TAG` sur le schema/catalog + `USE` |
| Changer la valeur d'un tag posé par `SET TAG ON` | `UNSET TAG` puis `SET TAG` |

| | `ALTER ... SET TAGS` | `SET TAG ON` |
|---|---|---|
| DBR | 13.3 LTS+ | 16.1+ |
| Tags par instruction | Plusieurs | Un |
| Clé / valeur | Littéraux `'k' = 'v'` | Identifiants `k = v` (backticks) |
| Clé seule | Non : la syntaxe exige `tag_name = tag_value` | Oui (`SET TAG ON ... k`) |

- Clé déjà présente : `SET TAG ON` lève une **exception** (documenté). Pour `ALTER ... SET TAGS`, la doc n'est pas explicite : pour changer une valeur sans ambiguïté, `UNSET TAGS` puis `SET TAGS`.

## Pièges d'examen
- **`MODIFY` pour taguer** : non, c'est **`APPLY TAG`** (+ `USE CATALOG` + `USE SCHEMA`).
- **`APPLY TAG` suffit pour un governed tag** : non, il faut aussi **`ASSIGN`** sur le tag.
- **Tag de schema `pii` pour masquer des colonnes** : les tags ne descendent **pas** aux colonnes.
- **Deux colonnes dans un `ALTER TABLE ... SET TAGS`** : impossible, une colonne par instruction.
- **`Sales` et `sales` = même tag** : non, clés sensibles à la casse.
- **51ᵉ tag sur une table** : limite de **50** par objet.
- **`SHOW TBLPROPERTIES` pour lire les tags** : non, `information_schema.*_tags`.
- **Email dans une valeur de tag** : stocké en clair et répliqué.
- **Tags simples pour ABAC** : seuls les governed tags comptent ([06/03 — ABAC](../06-security-compliance/03-abac.md)).
- **Tags sur un job ou un cluster comme tags UC** : mécanisme différent (custom tags de facturation).

## Questions flash
1. Quels privilèges pour poser un tag simple sur une table dont on n'est pas propriétaire ?
<details><summary>Réponse</summary>

`APPLY TAG` sur la table + `USE SCHEMA` sur le schema parent + `USE CATALOG` sur le catalog parent.
</details>

2. Combien de tags maximum sur une table ? Et de tags de colonnes par table ?
<details><summary>Réponse</summary>

**50** par objet ; **1 000** tags de colonnes au total par table.
</details>

3. Un tag posé sur un schema est-il visible sur les colonnes de ses tables ?
<details><summary>Réponse</summary>

Non : l'héritage s'arrête au niveau objet (tables, vues, volumes), il ne descend pas aux colonnes.
</details>

4. Même clé `domain` sur le schema (`shared`) et sur la table (`sales`) : quelle valeur s'applique à la table ?
<details><summary>Réponse</summary>

`sales` : l'assignation la plus spécifique gagne.
</details>

5. Quelle version de DBR pour `SET TAG ON TABLE` ? Et pour taguer une fonction ?
<details><summary>Réponse</summary>

**DBR 16.1+** ; fonctions et procédures : **DBR 18.1+**.
</details>

6. Que se passe-t-il si on fait `SET TAG ON TABLE t domain = finance` alors que `domain` existe déjà sur `t` ?
<details><summary>Réponse</summary>

Une **exception** : il faut d'abord `UNSET TAG ON TABLE t domain`.
</details>

7. Quelle vue interroger pour lister les tags de tous les catalogs du metastore ?
<details><summary>Réponse</summary>

`system.information_schema` (`catalog_tags`, `schema_tags`, `table_tags`, `column_tags`, `volume_tags`), sans `hive_metastore`, filtrée selon les droits.
</details>

8. Pourquoi `ALTER TABLE ... DROP COLUMN` peut-il échouer sur une colonne `ssn` ?
<details><summary>Réponse</summary>

La colonne porte un **governed tag** : il faut d'abord `UNSET TAG ON COLUMN ...`.
</details>

9. `table_properties={"domain": "sales"}` dans `@dp.table` rend-il la table trouvable par `tag:domain` ?
<details><summary>Réponse</summary>

Non : c'est une propriété Delta, pas un tag UC. Poser le tag par `ALTER ... SET TAGS` dans une tâche SQL.
</details>

10. Quelle syntaxe de recherche pour trouver les tables taguées `domain = sales` ?
<details><summary>Réponse</summary>

`tag:domain:sales` (terme exact), ou le filtre *Tag* de la page de résultats.
</details>

## Points non confirmés
- `information_schema.table_tags` et les tags hérités : la doc ne mentionne aucun héritage dans les vues `*_TAGS` (« table tagging metadata within the table ») ; elle ne le cite que pour la recherche. **Position retenue** : chaque vue `*_TAGS` liste les assignations posées sur son niveau d'objet ; pour voir l'héritage, utiliser la recherche ou Catalog Explorer (à confirmer à l'étape 5 du lab du topic).
- `ALTER ... SET TAGS` sur une clé déjà présente : la page `ALTER TABLE` dit seulement que « the `tag_name` must be unique within the table or column » ; `SET TAG ON`, lui, lève une exception (documenté). **Position retenue** : ne pas compter sur un écrasement, faire `UNSET TAGS` puis `SET TAGS`.

## Sources
- https://docs.databricks.com/aws/en/database-objects/tags — objets supportés, permissions, héritage (pas aux colonnes, le plus spécifique gagne), limites 50 / 1 000 / 256, caractères interdits, drop column, information_schema, avertissement données sensibles
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-set-tag — syntaxe `SET TAG ON`, DBR 16.1 / 18.1 / 18.2, clé seule, exception si clé existante
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-alter-table — `SET TAGS` / `UNSET TAGS`, DBR 13.3 LTS
- https://docs.databricks.com/aws/en/sql/language-manual/information-schema/table_tags — colonnes, tables + vues + MV, filtrage
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-information-schema — les 5 vues `*_TAGS`, `system.information_schema`
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges — `APPLY TAG` (colonnes, versions de modèles, `USE`, `ASSIGN`), `ALL PRIVILEGES`
- https://docs.databricks.com/aws/en/search/ — `tag:<clé>:<valeur>`, objets recherchables par tag, `BROWSE`
- https://docs.databricks.com/aws/en/admin/governed-tags/ — jobs et compute hors governed tags, caractères interdits gouvernés
- https://docs.databricks.com/aws/en/admin/governed-tags/tag-propagation — propagation Beta, 50 tags propagés inclus
- https://docs.databricks.com/aws/en/ldp/developer/ldp-python-ref-table — pas de paramètre `tags`
