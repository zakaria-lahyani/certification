# ABAC : row filters et column masks à l'échelle — Databricks DE Professional
> Fiche détaillée du sujet « ABAC » de la mind map de [06 — Security & Compliance](../06-security-compliance.md). Section(s) du guide officiel : **Section 6 — Ensuring Data Security and Compliance**, objectif « Apply attribute-based access control (ABAC) policies with governed tags to enforce row filters and column masks at scale ».

## L'essentiel en 5 lignes
- **Principe : une policy centrale, attachée haut (catalogue, schéma), filtre ou masque toute table dont les governed tags correspondent, futures comprises.**
- `WHEN` choisit les tables par leurs tags ; `MATCH COLUMNS` choisit les colonnes ; `EXCEPT` exempte, et l'exempté voit la donnée brute.
- Créer : `MANAGE` sur l'objet + `EXECUTE` sur l'UDF. Lire : serverless ou DBR 16.4+ ; un DBR plus ancien ne lit pas la table.
- Mettre l'identité du pipeline dans `EXCEPT`, sinon la MV ou streaming table stocke des valeurs masquées pour toujours.
- Deux filtres ou masques distincts pour un même utilisateur → erreur, accès bloqué. Le propriétaire de la table ne peut pas retirer la policy.

Pour aller plus loin :
- Les bases (fonctions de filtre/masque, `ALTER TABLE ... SET ROW FILTER`, syntaxe ABAC de base) sont dans les fiches Associate [Masques et filtres](../../../01-databricks-de-associate/topics/07-governance-security/04-masques-et-filtres.md) et [ABAC](../../../01-databricks-de-associate/topics/07-governance-security/05-abac.md).
- La création, les tag policies et la gestion des governed tags sont dans [07 — Governed tags](../07-governance/03-governed-tags.md).
- Ici : concevoir et dépanner des policies **à l'échelle**.

## Statut des fonctionnalités
- **ABAC GA** (notes de version, **28 avril 2026** ; annonce blog **13 mai 2026**) pour les policies row filter / column mask attachées à un catalogue, un schéma ou une table. Attachement **au metastore : Beta**.
- **Governed tags GA** le **2 avril 2026** (notes de version) ; **data classification GA** le **20 avril 2026**. Le billet de blog du 13 mai 2026 annonce les trois ensemble.

## Trois niveaux de contrôle des lignes et colonnes

| Niveau | Mécanisme | Portée | Tables futures | Retirable par le propriétaire de la table | Quand |
|---|---|---|---|---|---|
| Vue dynamique | Vue avec `is_account_group_member()`, `session_user()` | Une vue | Non | — | Exposer une version **curée / jointe / transformée** |
| Par table | `ALTER TABLE ... SET ROW FILTER` / `ALTER COLUMN ... SET MASK` | Une table / colonne | Non | **Oui** (`DROP ROW FILTER`, `DROP MASK`) | Logique propre à quelques tables |
| **ABAC** | `CREATE POLICY` sur governed tags | Catalogue / schéma / table | **Oui** | **Non** | **Des centaines de tables** |

- Doc : « ABAC scales across catalogs and schemas and can be defined by higher-level admins, so table owners can't override or remove them. »
- Poser un filtre ou masque **manuel** sur une table existante : **propriétaire** ou `MANAGE` **+** `SELECT` sur la table, et `EXECUTE` sur la fonction.
- Limites des filtres et masques **manuels** : pas sur une **vue** (les poser sur la table de base), pas de **time travel**, pas de **clone** (deep ou shallow), pas d'accès **par chemin**, pas de partage OpenSharing d'une table qui porte un masque manuel.
- Les **vues dynamiques** ne protègent pas la table source : quiconque a `SELECT` sur la table contourne la vue.
- `current_user()` est un **alias déprécié** de `session_user()` ; `is_member()` vise les groupes **workspace** (legacy), `is_account_group_member()` les groupes **de compte** (à utiliser).

### Sémantique d'exécution des UDF
- Les UDF de filtre/masque s'exécutent avec les **droits du définisseur**, **sauf** les fonctions de contexte (`session_user()`, `is_account_group_member()`), évaluées pour **l'appelant**. Une UDF peut donc lire une **table de correspondance** que l'appelant ne voit pas.
- Un filtre renvoie un `BOOLEAN` ; un masque renvoie une valeur **du type de la colonne ou castable vers ce type** (doc : « The return type must be castable to the target column's data type ») ; pour une colonne struct, le même `STRUCT`.
- UDF Python : l'envelopper dans une UDF **SQL** (appliquer directement la Python UDF → `[ROUTINE_NOT_FOUND]`), la marquer `DETERMINISTIC`. Performance : préférer SQL, UDF simples, peu de masques distincts sur les grosses tables.

```sql
-- Table de correspondance : quelles régions chaque groupe voit
CREATE FUNCTION prod.sec.region_filter(r STRING) RETURNS BOOLEAN
RETURN EXISTS (
  SELECT 1 FROM prod.sec.region_acl a
  WHERE a.region = r AND is_account_group_member(a.group_name));
```

## Les governed tags, déclencheurs des policies
- **Governed tag** = tag de **niveau compte** avec une **tag policy** : valeurs autorisées, qui peut l'**assigner** (permission `ASSIGN`). Max **1 000** governed tags par compte, **500** valeurs par tag, clé/valeur ≤ **256** caractères.
- **Les policies ABAC n'utilisent que les governed tags** : un tag libre (non gouverné) de même nom est **ignoré**.
- **System governed tags `class.*`** (`class.email_address`, `class.phone_number`, `class.name`, `class.credit_card`, `class.us_ssn`...) : posés par la **data classification**, non modifiables ; voir [05 — Pipeline PII](05-pipeline-pii.md).
- **Héritage** : un objet hérite des governed tags de son catalogue / schéma, **sauf les colonnes**. Une condition `WHEN has_tag_value('sensitivity','high')` peut donc matcher une table via le tag de son schéma ; une condition `MATCH COLUMNS` exige le tag **sur la colonne**.
- Poser un tag : `APPLY TAG` sur l'objet + `ASSIGN` sur le governed tag. Un changement de tag peut mettre **quelques minutes** à prendre effet.

```sql
ALTER TABLE prod.crm.customers SET TAGS ('sensitivity' = 'high');
ALTER TABLE prod.crm.customers ALTER COLUMN email SET TAGS ('pii' = 'email');
ALTER TABLE prod.crm.customers ALTER COLUMN country SET TAGS ('geo_region');
```

## Syntaxe : WHEN choisit les tables, MATCH COLUMNS les colonnes
### Syntaxe complète
```sql
CREATE [OR REPLACE] POLICY policy_name
ON { METASTORE | CATALOG catalog_name | SCHEMA schema_name | TABLE table_name }
[COMMENT description]
-- row filter
ROW FILTER function_name
TO principal [, ...]
[EXCEPT principal [, ...]]
FOR TABLES
[WHEN condition]
[MATCH COLUMNS condition [[AS] alias] [, ...]]
[USING COLUMNS (function_arg [, ...])]
-- ou column mask
COLUMN MASK function_name
TO principal [, ...]
[EXCEPT principal [, ...]]
FOR TABLES
[WHEN condition]
[MATCH COLUMNS condition [[AS] alias] [, ...]]
ON COLUMN alias
[USING COLUMNS (function_arg [, ...])]
```

| Clause | Rôle | Règle |
|---|---|---|
| `ON` | Où la policy est attachée | Évaluée pour toutes les tables (vues comprises) descendantes |
| `TO` / `EXCEPT` | Qui est visé / exempté | ≤ 20 principals au total ; exemptés = données brutes |
| `FOR TABLES` | Cible les tables (et vues) | Pas de `FOR VIEWS` : pour une vue, `ON TABLE nom_de_vue` |
| `WHEN` | Condition sur les **tags de la table** | Défaut `TRUE` (toutes les tables) |
| `MATCH COLUMNS` | Condition sur les **tags des colonnes**, avec alias | ≤ 6 (filtre) / ≤ 3 (masque) ; **toutes** doivent matcher |
| `ON COLUMN` | Colonne masquée | Obligatoire pour un masque |
| `USING COLUMNS` | Arguments de l'UDF | Alias de `MATCH COLUMNS` ou **constantes littérales** |


- Fonctions de condition : `has_tag('tag')`, `has_tag_value('tag', 'valeur')`, combinables avec `AND`, `OR`, `NOT`.

### Exemples
```sql
-- Masque : 4 derniers chiffres du SSN, pour us_analysts, sauf admins
CREATE FUNCTION prod.sec.ssn_last(ssn STRING, nr INT) RETURNS STRING
RETURN right(ssn, nr);

CREATE POLICY mask_ssn
ON SCHEMA prod.customers
COLUMN MASK prod.sec.ssn_last
TO `us_analysts` EXCEPT `admins_privacy`
FOR TABLES
MATCH COLUMNS has_tag_value('pii', 'ssn') AS ssn
ON COLUMN ssn
USING COLUMNS (4);

-- Masque central sur tout le catalogue : emails tagués (manuellement ou par la classification)
CREATE POLICY mask_emails
ON CATALOG prod
COLUMN MASK prod.sec.redact_email
TO `account users`
EXCEPT `privacy_team`, `sp-silver-pipeline-appid`
FOR TABLES
MATCH COLUMNS has_tag('class.email_address') OR has_tag_value('pii', 'email') AS em
ON COLUMN em;

-- Filtre : seulement les tables sensibles, sur la colonne taguée geo_region
CREATE FUNCTION prod.sec.non_eu_region(r STRING) RETURNS BOOLEAN
RETURN r <> 'eu';

CREATE POLICY hide_eu_customers
ON SCHEMA prod.crm
COMMENT 'Exclude EU rows from sensitive tables'
ROW FILTER prod.sec.non_eu_region
TO `us_analysts`
FOR TABLES
WHEN has_tag_value('sensitivity', 'high')
MATCH COLUMNS has_tag('geo_region') AS region
USING COLUMNS (region);
```

### Gérer et inspecter
```sql
SHOW POLICIES ON SCHEMA prod.crm;                       -- policies attachées ici
SHOW EFFECTIVE POLICIES ON TABLE prod.crm.customers;    -- + héritées des parents
DESCRIBE POLICY hide_eu_customers ON SCHEMA prod.crm;
DROP POLICY hide_eu_customers ON SCHEMA prod.crm;
SELECT * FROM system.information_schema.abac_policy_definitions;
```
- **Pas d'`ALTER POLICY`** : `CREATE OR REPLACE POLICY` (même nom, même objet, toutes les clauses) ou SDK Python `update_policy` (mise à jour partielle). Dans l'UI, nom et objet ne sont pas éditables.
- Créer : `MANAGE` (ou propriété) sur l'objet d'attachement + `EXECUTE` sur l'UDF ; **metastore admin** pour `ON METASTORE` (Beta).
- Voir/décrire : `READ METADATA` ou `MANAGE` (ou propriété). Les policies effectives d'une table sont visibles **sans** droit sur le catalogue/schéma parent.
- Audit : `system.access.audit`, service `unityCatalog`, actions `createPolicy`, `deletePolicy`, `getPolicy`, `listPolicies`.

## Autres types de policies (approfondissement)

| Type | Rôle | Statut |
|---|---|---|
| Row filter / column mask | Sécurité lignes/colonnes sur tables | GA |
| GRANT policy | Accorder dynamiquement des privilèges aux objets dont les tags matchent | GA pour modèles/services, pas pour les tables |
| DENY policy | Refuser **uniquement** `MANAGE ACCESS CONTROL` ; prime sur les grants | **Beta** |
| Identity / context attributes | Conditions sur attributs de l'utilisateur ou de la requête (`user_identity_attribute_values`) | **Beta** |

## EXCEPT : exempter l'identité du pipeline
### Le problème
- Un refresh de **MV** ou de **streaming table** évalue les policies avec l'**owner / run-as du pipeline**. Si cette identité est dans `TO` (ex. `account users`), la table matérialisée contient des **valeurs masquées ou des lignes filtrées, de façon permanente** : même un lecteur exempté ne retrouvera jamais la donnée brute dans la MV.
- Correctif : ajouter l'identité du pipeline à l'`EXCEPT` des policies **de toutes les tables lues pendant le refresh**, puis **rafraîchir** (full refresh pour une ST si les données déjà écrites doivent être recalculées).
- La MV/ST reste protégée pour les lecteurs si elle porte elle-même les tags (ou si les tags sont hérités du schéma).

### Les autres usages de EXCEPT

| Cas | Pourquoi exempter |
|---|---|
| Pipeline qui alimente un vault de tokens ou calcule des hash | Doit lire la valeur brute |
| **OpenSharing** d'une table ABAC (ou d'une vue qui la lit) | Seul un share dont le **propriétaire est exempté** peut la partager ; la policy ne gouverne pas les destinataires (qui peuvent poser leurs propres policies) |
| **Clone** (deep/shallow) | Non supporté sur une table ABAC, sauf par un principal exempté de **toutes** les policies applicables |
| Workload sur un **DBR < 16.4** | Restreindre `TO` à un groupe précis et exempter le principal du workload |
| Équipe privacy / fraude | Besoin métier de la donnée réelle |

- `EXCEPT` = accès **non filtré, non masqué** : à réserver à des SP et groupes restreints, et à auditer.

## Compute requis : serverless ou DBR 16.4+

| Compute | Tables avec policies ABAC |
|---|---|
| Serverless (notebooks, jobs, pipelines, SQL warehouse) | Oui |
| Standard access mode, **DBR 16.4+** | Oui |
| Dedicated access mode, **DBR 16.4+** avec fine-grained access control (filtrage délégué au serverless) | Oui |
| Standard / dedicated **< 16.4** | **Ne peut pas accéder** à la table |

- Créer une policy exige aussi DBR 16.4+ ou serverless.
- Pour comparaison, filtres/masques **manuels** : standard **12.2 LTS+**, dedicated **15.4 LTS+** (écriture depuis dedicated : **16.3+**, `MERGE` seulement), SQL warehouse.
- Dedicated compute : le filtrage est exécuté par du **serverless** isolé (Lakeguard), facturé sous `billing_origin_product = 'FINE_GRAINED_ACCESS_CONTROL'` ; le workspace doit avoir le serverless activé. **Pas de streaming** sur des tables avec filtres/masques en dedicated.
- Les policies dont l'UDF appelle `user_identity_attribute_values` ont une exigence de compute supplémentaire, décrite sur la page *identity attributes* (Beta).

### Fonctionnalités et limites

| Sujet | Règle |
|---|---|
| Vues | GA, **DBR 19+** ; max **5** policies empilées par requête (au-delà : échec) ; metric views **non supportées** |
| `CREATE OR REPLACE VIEW` | Efface governed tags et policies directement attachées, sauf préversion qui les préserve |
| Time travel | Avec ABAC : **Beta** ; filtres/masques manuels : **non supporté** |
| Automatic CDF (DBR 19+) | Échoue (`DELTA_READ_TIME_CDC_NOT_SUPPORTED_FOR_TABLES_WITH_ACCESS_POLICIES`) sauf principal exempté |
| AI Search | Un index construit depuis la table **n'applique pas** les policies : exclure les colonnes masquées de la synchro |
| Accès par chemin | Non supporté sur une table protégée |
| Suppression de colonne taguée | Retirer d'abord le governed tag |
| Tags non gouvernés | Ignorés |
| Lecture en streaming | Standard, serverless : le filtre/masque s'applique à chaque lecture, streaming comprise ; **dedicated : streaming non supporté** (batch seulement) |
| Quotas | ≤ **20** principals (`TO` + `EXCEPT`) ; **100** policies par catalogue, **100** par schéma, **50** par table, **10 000** par metastore |

## Conflits : deux policies distinctes bloquent l'accès
- Par utilisateur et par table, **un seul** row filter distinct peut s'appliquer ; par utilisateur et par colonne, **un seul** column mask distinct.
- Si plusieurs policies **distinctes** s'appliquent (UDF différente ou arguments différents) : Databricks **bloque l'accès et renvoie une erreur** (`INVALID_PARAMETER_VALUE.UC_ABAC_MULTIPLE_ROW_FILTERS`, `COLUMN_MASKS_FEATURE_NOT_SUPPORTED.MULTIPLE_MASKS`). Ce n'est ni une union ni une priorité.
- Un filtre ou masque **manuel** « conflicts with any ABAC-defined filter or mask on the same target » : on ne combine pas les deux mécanismes sur la même table ou colonne.
- Plusieurs policies sont acceptées si elles se résolvent vers **la même UDF avec les mêmes arguments**.

| Scénario | Résultat |
|---|---|
| Policy catalogue « masque email » + policy schéma « masque email » avec une autre UDF, même utilisateur | **Erreur** à la lecture |
| Deux policies de filtre identiques (même UDF, mêmes colonnes) à deux niveaux | OK |
| Un masque ABAC et un masque manuel sur la même colonne | **Conflit**, accès bloqué : choisir un seul mécanisme |
| Utilisateur dans `TO` d'une policy et `EXCEPT` d'une autre | Chaque policy évaluée séparément ; seule celle qui le vise s'applique |

- Prévention : une **seule** policy par usage (ex. une policy de masquage par classe de donnée), attachée au **niveau le plus haut** pertinent ; des `TO` disjoints ; `SHOW EFFECTIVE POLICIES` avant de créer.
- Dépannage d'un accès bloqué : `SHOW EFFECTIVE POLICIES ON TABLE`, `DESCRIBE POLICY`, vérifier les groupes de l'utilisateur et le DBR.

## Tableaux de comparaison / de décision

| Besoin | Solution |
|---|---|
| Masquer toute colonne PII de centaines de tables, futures comprises | Policy **COLUMN MASK** sur le catalogue, `MATCH COLUMNS` sur governed tag |
| Filtrer les lignes seulement des tables sensibles d'un schéma | Policy **ROW FILTER** sur le schéma, `WHEN` (tag de table) + `MATCH COLUMNS` (colonne de région) |
| Logique unique pour 2 tables, gérée par l'équipe propriétaire | Filtre/masque **manuel** |
| Exposer une jointure curée à des partenaires | **Vue** (dynamique si besoin) |
| La MV d'un pipeline contient des `***` | Ajouter le run-as du pipeline à `EXCEPT`, rafraîchir |
| Job classique en DBR 15.4 échoue sur une table ABAC | Passer en **16.4+** ou serverless (ou exempter son principal) |
| Partager une table ABAC en OpenSharing | Propriétaire du share dans `EXCEPT` |
| Le propriétaire d'une table ne doit pas pouvoir retirer le masque | **ABAC** (pas `ALTER ... SET MASK`) |

| | Row filter | Column mask |
|---|---|---|
| Effet | Cache des **lignes** | Transforme une **valeur** |
| Retour UDF | `BOOLEAN` | Type de la colonne, ou castable vers lui |
| `MATCH COLUMNS` max | 6 | 3 |
| `ON COLUMN` | Non | Obligatoire |
| Colonnes passées | `USING COLUMNS (alias...)` | Colonne masquée = 1er argument, puis `USING COLUMNS` |

## Pièges d'examen
- **`ALTER COLUMN ... SET MASK` sur chaque table** pour des centaines de tables : pas à l'échelle, pas de tables futures, retirable par le propriétaire.
- **Vues dynamiques dupliquant chaque table** : lourd, et l'accès direct à la table contourne tout.
- **Row filter pour cacher une colonne** (ou masque pour cacher des lignes) : inverser.
- **`MATCH COLUMNS has_tag_value('sensitivity','high')`** pour choisir des tables : c'est `WHEN` qui lit les tags de **table**.
- **Tag libre** dans la condition : ignoré, la policy ne s'applique pas.
- **Policy qui vise le run-as du pipeline** : MV/ST masquée pour toujours → `EXCEPT`.
- **Job en DBR 15.4 sur une table ABAC** : il ne peut pas lire la table.
- **Croire que deux policies se combinent** : deux filtres/masques distincts → erreur, accès bloqué.
- **Croire qu'un index AI Search respecte la policy** : il synchronise toutes les lignes.
- **`ALTER POLICY`** : n'existe pas ; `CREATE OR REPLACE POLICY`.
- **Ajouter une policy ABAC sur une colonne qui a déjà un masque manuel** : conflit, accès bloqué ; retirer d'abord le masque manuel.

## Questions flash
1. Quelle clause choisit les tables, laquelle choisit les colonnes ?
<details><summary>Réponse</summary>

`WHEN` évalue les tags des **tables** ; `MATCH COLUMNS` évalue les tags des **colonnes** (avec alias réutilisé dans `ON COLUMN` / `USING COLUMNS`).
</details>

2. Quels droits pour créer une policy sur un schéma ?
<details><summary>Réponse</summary>

`MANAGE` sur le schéma (ou propriété) + `EXECUTE` sur l'UDF, depuis du serverless ou un DBR 16.4+.
</details>

3. Un job tourne en DBR 15.4 LTS standard. Que se passe-t-il sur une table ABAC ?
<details><summary>Réponse</summary>

Il **ne peut pas accéder** à la table : il faut DBR 16.4+ ou serverless.
</details>

4. Deux policies de masque avec des UDF différentes s'appliquent à la même colonne pour un utilisateur. Résultat ?
<details><summary>Réponse</summary>

**Erreur, accès bloqué**. Seules des policies résolues vers la même UDF avec les mêmes arguments coexistent.
</details>

5. Pourquoi la MV d'un pipeline contient-elle des valeurs masquées, et comment corriger ?
<details><summary>Réponse</summary>

Le refresh tourne sous le run-as du pipeline, visé par la policy. Ajouter ce run-as à `EXCEPT` des policies des tables sources, puis rafraîchir.
</details>

6. Limites de principals et de conditions ?
<details><summary>Réponse</summary>

≤ **20** principals (`TO` + `EXCEPT`) ; ≤ **6** conditions `MATCH COLUMNS` pour un filtre, ≤ **3** pour un masque.
</details>

7. Combien de policies par catalogue, schéma, table ?
<details><summary>Réponse</summary>

**100** par catalogue, **100** par schéma, **50** par table (10 000 par metastore au total).
</details>

8. Comment modifier une policy existante ?
<details><summary>Réponse</summary>

`CREATE OR REPLACE POLICY` avec toutes les clauses (même nom, même objet), ou `update_policy` du SDK Python. Pas d'`ALTER POLICY`.
</details>

9. Une colonne porte un tag `pii` créé librement (non gouverné). La policy `has_tag('pii')` la masque-t-elle ?
<details><summary>Réponse</summary>

**Non** : les policies n'utilisent que les governed tags.
</details>

10. Comment voir toutes les policies qui s'appliquent à une table, héritées comprises ?
<details><summary>Réponse</summary>

`SHOW EFFECTIVE POLICIES ON TABLE catalog.schema.table`.
</details>

## Sources
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/ — types de policies, niveaux d'attachement, statuts Beta (metastore, DENY, identity attributes)
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/policies — syntaxe `CREATE POLICY`, `WHEN`/`MATCH COLUMNS`/`USING COLUMNS`, `SHOW [EFFECTIVE] POLICIES`, `DESCRIBE POLICY`, droits, audit
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/requirements — compute 16.4+, quotas, vues DBR 19+, MV/ST et `EXCEPT`, OpenSharing, clone, AI Search, conflits
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks/ — comparaison des trois approches, propriétaire ne peut pas retirer une policy ABAC, limites, time travel ABAC Beta
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks/manually-apply — syntaxe manuelle, droits, compute, droits du définisseur, wrapper SQL d'une UDF Python
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/policy-evaluation — un seul filtre/masque distinct, codes d'erreur, conflit masque manuel + ABAC
- https://docs.databricks.com/aws/en/release-notes/product/2026/april — GA governed tags (2 avril), data classification (20 avril), ABAC (28 avril 2026)
- https://docs.databricks.com/aws/en/compute/single-user-fgac — filtrage serverless sur dedicated, facturation, pas de streaming
- https://docs.databricks.com/aws/en/admin/governed-tags/ — limites 1 000 / 500 / 256, `class.*`, héritage sauf colonnes
- https://docs.databricks.com/aws/en/delta/delta-change-data-feed — automatic CDF et tables avec policies
- https://www.databricks.com/blog/abac-row-filtering-and-column-masking-policies-governed-tags-and-data-classification-are-now — annonce commune de la GA (ABAC, governed tags, data classification), 13 mai 2026
