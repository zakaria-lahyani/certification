# Découvrir les données sans les lire — Databricks DE Professional
> Fiche détaillée du sujet « Decouverte » de la mind map de [07 — Data Governance](../07-governance.md). Section(s) du guide officiel : **Section 7 — Data Governance** (« ... adding metadata to securable objects to **improve data discoverability** » ; le modèle de privilèges pour `BROWSE`).

## L'essentiel en 5 lignes
- **`BROWSE`** sur un **catalog** : voir le nom, la description, les tags, le propriétaire et le lineage des objets et **demander l'accès**, **sans** lire les données et **sans** `USE CATALOG` / `USE SCHEMA`. Pour tables, vues, volumes, fonctions, secrets : **niveau catalog uniquement**.
- Recommandation Databricks : `` GRANT BROWSE ON CATALOG <cat> TO `account users` `` (groupe *All account users*).
- **Recherche** du workspace : indexe noms, commentaires de tables et colonnes, tags ; filtres `type:`, `owner:`, `tag:<clé>[:<valeur>]`, `certificationStatus:` ; recherche sémantique en **Public Preview** ; tables `hive_metastore` non indexées.
- **Discover** = vitrine curée par **domaines** (groupés par **governed tags**) gérés par des curateurs (`MANAGE DISCOVER` / `MANAGE DOMAIN`) ; **Catalog Explorer** = tout le catalogue, propriétés, permissions, échantillons, lineage.
- **Lineage** automatique jusqu'à la **colonne**, onglet *Lineage* (besoin de `BROWSE` au moins), tables `system.access.table_lineage` / `column_lineage` (**395 jours** glissants), lineage capturé depuis le **1er septembre 2024**.

## BROWSE sur catalog
### Ce que donne BROWSE
| L'utilisateur avec `BROWSE` peut | Il ne peut pas |
|---|---|
| Voir que l'objet existe (Catalog Explorer, recherche) | Lire les données (`SELECT`), voir un **échantillon** |
| Lire nom, **description** (commentaire), **tags** | Modifier l'objet ou ses métadonnées |
| Voir le **propriétaire** (`DESCRIBE ... EXTENDED`) | Interroger la table dans un notebook |
| Voir les **commentaires** (y compris IA) enregistrés | Accorder des droits |
| Explorer le **lineage** (nœuds inaccessibles masqués) | |
| **Demander l'accès** (*Request permissions*) | |

- **Pas besoin** de `USE CATALOG` ni de `USE SCHEMA` : c'est ce qui distingue `BROWSE` du simple « donner les `USE` pour qu'ils voient ».
- Niveau d'octroi : **catalog uniquement** pour les objets de données (tables, vues, volumes, fonctions, secrets) ; **directement sur l'objet** pour external locations, external metadata et clean rooms.
- `BROWSE` « is granted at the catalog level and applies to all objects within that catalog » : tous les objets, actuels et futurs.
- `BROWSE` n'est pas `READ METADATA` : `READ METADATA` (enfant de `MANAGE`, **exclu d'`ALL PRIVILEGES`**, à réserver à des principaux de confiance) donne **toutes** les métadonnées, permet `SHOW GRANTS` et de voir les liaisons workspace, et **descend même depuis le metastore**.

```sql
-- Vitrine pour toute l'entreprise
GRANT BROWSE ON CATALOG prod TO `account users`;

-- Vérifier
SHOW GRANTS `account users` ON CATALOG prod;
```

### Pourquoi pas les USE seuls ?
- `USE CATALOG` + `USE SCHEMA` permettent de **traverser**, pas de voir : sans privilège sur un objet (`SELECT`, `BROWSE`…), l'utilisateur ne le voit pas dans Catalog Explorer.
- Résultat : `GRANT USE CATALOG, USE SCHEMA` à tous = **rien** de visible et des droits de traversée inutiles. La bonne réponse est **`BROWSE`**.

### Demander l'accès
- Dans Catalog Explorer : sélectionner l'objet → **Request permissions** → choisir les privilèges et le(s) bénéficiaire(s) (soi-même, groupe, service principal, autre utilisateur).
- Par défaut, l'accès sur demande est **activé** sur tous les metastores, envoyé à l'**email du propriétaire** de l'objet. Si le propriétaire est un **groupe** ou un **service principal**, la résolution remonte la hiérarchie puis tombe sur la destination du metastore ; **sans destination**, l'utilisateur ne peut pas demander l'accès.
- **Destinations** : email, Slack, Microsoft Teams, webhook (destinations de notification créées par un workspace admin), ou une **URL de redirection** vers un outil externe (exclusive des autres destinations).
- Qui configure : au niveau metastore, un **metastore admin** ; sur un objet, le **propriétaire**, un détenteur de **`MANAGE`** ou un metastore admin. Un DENY de `MANAGE ACCESS CONTROL` (Beta) bloque propriétaires et `MANAGE`, pas les metastore admins.
- Utilisateur sans `BROWSE` : on peut lui envoyer l'**URL directe** de la page de l'objet pour qu'il demande l'accès.
- Suivi : page **Requests** de Catalog Explorer, demandes gardées **365 jours** (Public Preview, à vérifier).

## Recherche et Discover
### Recherche du workspace
| Indexé | Non indexé |
|---|---|
| Noms de tables, vues, modèles UC | Tables `hive_metastore` (tant que non migrées vers UC) |
| **Commentaires** de tables et vues | Modèles du workspace model registry |
| Noms et **commentaires de colonnes** | Contenu des notebooks et requêtes si **clés gérées par le client** |
| **Clés de tags** de tables et vues | Fichiers non-notebook (texte) |
| Texte des cellules de notebooks, noms de dashboards, requêtes, alertes… | |

- Syntaxe : `type:table owner:me`, `tag:domain`, `tag:domain:sales`, `certificationStatus:certified`, phrase exacte entre guillemets ; admins : `trashed:true`.
- Filtres de la page de résultats : type, owner, date de modification ; pour les tables : catalog, schema, **clé de tag**, *Certification status*.
- **Recherche par tag** : tables, vues, modèles, volumes, fonctions, dashboards, Genie Agents, notebooks ; **pas** catalogs, schemas ni colonnes (mais un tag hérité d'un schema fait remonter ses tables). Terme **exact** obligatoire.
- **Droits** : on ne voit que ce qu'on peut voir. Pour un résultat de table en recherche générale, la page cite `SELECT` + `USE SCHEMA` + `USE CATALOG` ; pour la **recherche par tag**, « at least the **`BROWSE`** privilege » sur l'objet ou ses parents.
- **Semantic search** (Public Preview) : requêtes en langage naturel (« What should I use for geographies »).
- **Intelligent search** : commentaires et tags (y compris générés par l'IA) apportent le jargon métier.
- **Popularity** : classement selon la fréquence d'usage ; tri possible. **Knowledge cards** pour le meilleur résultat (tables managées UC).
- Certification : un actif `certified` est **favorisé** dans les résultats ; `deprecated` est signalé.

### Catalog Explorer
- Montre **tout** ce que l'utilisateur peut voir : hiérarchie catalog → schema → objets, onglets *Overview* (description, colonnes, tags), *Sample Data* (exige `SELECT`), *Details*, *Permissions*, *History*, *Lineage*, *Insights* (requêtes fréquentes, utilisateurs, à vérifier).
- C'est là qu'on **génère** les commentaires IA, qu'on pose tags et certification, qu'on **demande** l'accès.

### Discover et domaines
- **Discover** : « a curated browsing experience » ; onglets **Browse** (par domaine et type d'actif, recherche) et **Ontology** (Ontology Manager).
- **Domaines** : couche métier qui « groups data products and assets **by governed tags** ». Pour ajouter un actif au domaine *Marketing*, on lui pose le governed tag `Marketing` (même nom) ; sous-domaine = tag `Finance/Tax` ; un tag de domaine sur un catalog ou schema est **hérité** par ses tables. Aussi : bouton *Add to Domain*.
- Domaine par défaut **`system.general_domain`** (*General*) : créé et géré par Databricks, ni renommable ni supprimable, sans sous-domaine, hors limite de domaines.
- Hiérarchie : jusqu'à **5 niveaux** au total (un domaine + 4 niveaux de sous-domaines).
- Rôles : **curateur** (`MANAGE DISCOVER` au niveau compte, ou `MANAGE DOMAIN` sur un domaine ; account et workspace admins ont `MANAGE DISCOVER` par défaut), **Page manager** (`MANAGE PAGES`), **consommateur**.
- Recommandations IA d'actifs populaires ; domaines suggérés par Genie à valider par un curateur ; Discover au niveau compte (multi-workspaces) en **Beta**.
- Dashboards et Genie Agents n'y apparaissent que pour les utilisateurs ayant l'entitlement *Consumer access* ou *Databricks SQL access*.

| | Catalog Explorer | Discover |
|---|---|---|
| Contenu | **Tout** le catalogue visible | **Sélection** curée par domaine |
| Public | Ingénieurs, stewards | Métiers, analystes |
| Organisation | Catalog → schema → objet | Domaine → sous-domaine, type d'actif |
| Alimenté par | Les grants | **Governed tags** de domaine + curation |
| Détail technique | Propriétés, permissions, lineage | Renvoie vers Catalog Explorer |

## Lineage
### Capture
- **Automatique** pour les requêtes exécutées sur Databricks (DataFrame Spark, Databricks SQL, notebooks, jobs, pipelines, dashboards), agrégé sur **tous les workspaces** du metastore.
- Granularité : tables, vues, **colonnes**, versions de modèles, chemins de fichiers, actifs externes, UDF, services de modèles. Traverse les tables temporaires.
- Versions : streaming entre tables Delta **DBR 11.3 LTS+** ; lineage de colonnes des pipelines Lakeflow **DBR 13.3 LTS+**.

### Consulter
- Catalog Explorer → table → onglet **Lineage** → **See Lineage Graph** : un niveau par défaut, `+` pour étendre ; clic sur une arête = *Lineage details* ; clic sur une colonne = colonnes amont/aval. Jobs et dashboards consommateurs listés dans l'onglet.
- Droits : au moins **`BROWSE`** sur le catalog parent (catalog accessible depuis le workspace). Les tables auxquelles on n'a pas accès apparaissent en **nœuds masqués** non extensibles. Notebooks, jobs, dashboards : leurs propres ACL workspace, détails visibles seulement dans leur workspace d'origine.
- Rétention UI : **indéfinie** pour le lineage capturé après le **1er septembre 2024** ; plage par défaut du sélecteur : **1 an**.

### Requêter
```sql
-- Qui consomme prod.silver.orders ? (impact d'un changement de schéma)
SELECT DISTINCT target_table_full_name, entity_type, entity_id
FROM system.access.table_lineage
WHERE source_table_full_name = 'prod.silver.orders'
  AND event_date >= current_date() - INTERVAL 90 DAYS;

-- D'où vient la colonne gold.revenue.amount ?
SELECT source_table_full_name, source_column_name
FROM system.access.column_lineage
WHERE target_table_full_name = 'prod.gold.revenue' AND target_column_name = 'amount';
```
- Colonnes clés : `source_table_full_name`, `target_table_full_name`, `source_type`, `target_type`, `entity_type` (`NOTEBOOK`, `JOB`, `PIPELINE`, `DASHBOARD_V3`, `DBSQL_QUERY`…), `entity_id`, `entity_run_id`, `created_by`, `event_time`, `event_date` (partition), `statement_id` (jointure avec l'historique des requêtes), `direct_access` ; `column_lineage` ajoute `source_column_name`, `target_column_name`.
- Rétention des tables système : **395 jours** glissants. Le schema `system.access` doit être activé. Détail des tables système : [04/01 — Tables système](../04-monitoring-alerting/01-tables-systeme.md).

### Limites à connaître
- Rien avant le **1er septembre 2024** ; lineage **perdu au renommage** d'un catalog, schema, table, vue ou colonne.
- Pas capturé : **RDD**, vues temporaires globales, tables de `system.information_schema`.
- Pas de lineage de **colonnes** à travers une **UDF** (table seulement) ni pour des références par **chemin** dans l'UI (mais présent dans `column_lineage`).
- Jobs lancés par `runs submit` ou tâche `spark submit` : pas de lien vers le run.
- Lineage capturé même pour des transactions ensuite **annulées**.
- Usages de gouvernance : analyse d'impact (Beta), traçage d'une donnée sensible vers ses dérivés, **tag propagation** (Beta, [03](03-governed-tags.md)), critère « upstream lineage tags » des automatisations de tags.

## Tableaux de comparaison / de décision
| Besoin | Réponse |
|---|---|
| Les métiers doivent voir ce qui existe et demander l'accès, sans données | `` GRANT BROWSE ON CATALOG prod TO `account users` `` |
| Un auditeur doit voir toutes les métadonnées et les grants | `READ METADATA` (catalog ou metastore) |
| Trouver les tables du domaine finance | Governed tag de domaine + Discover, ou `tag:domain:finance` |
| Pousser la table de référence en tête de recherche | `system.certification_status = certified` |
| Savoir quels jobs lisent une table avant de la modifier | Onglet *Lineage* ou `system.access.table_lineage` |
| Retrouver la source d'une colonne | `system.access.column_lineage` |
| Recherche en langage naturel | Semantic search (Public Preview) |
| Router les demandes d'accès vers ServiceNow | URL de redirection comme destination d'access request |

### Mise en place type d'un catalogue « découvrable »
Objectif : un analyste du groupe *All account users* trouve la table gold de référence, comprend ce qu'elle contient et demande l'accès, sans jamais voir les données avant validation.
```sql
-- 1. Vitrine : tout le monde voit les métadonnées de prod
GRANT BROWSE ON CATALOG prod TO `account users`;

-- 2. Description lisible (fiche 01)
COMMENT ON TABLE prod.gold.revenue IS 'CA journalier par pays, grain = jour x pays, source = ERP, MAJ 6h UTC';
COMMENT ON COLUMN prod.gold.revenue.amount IS 'CA HT en EUR';

-- 3. Classement (fiches 02-03) : tag simple hérité du schema, sensibilité gouvernée
ALTER SCHEMA prod.gold SET TAGS ('layer' = 'gold');
SET TAG ON TABLE prod.gold.revenue sensitivity = internal;
-- Domaine Finance : governed tag du domaine posé sur le schema (hérité), ou bouton Add to Domain

-- 4. Signal de confiance
SET TAG ON TABLE prod.gold.revenue `system.certification_status` = `certified`;
SET TAG ON TABLE prod.gold.revenue_v1 `system.certification_status` = `deprecated`;
```
5. Propriété de la table à un **groupe** (`data-eng`) dont l'adresse de groupe ou une destination Slack reçoit les **demandes d'accès** (sinon, pour un groupe propriétaire, la demande remonte à la destination du metastore).
6. Contrôle : chercher `tag:sensitivity:internal` ou `certificationStatus:certified` avec un compte de test qui n'a que `BROWSE`.

- Chaque brique répond à une question différente : **existe-t-elle ?** (`BROWSE`), **qu'est-ce que c'est ?** (commentaire), **où la classer ?** (tags, domaine), **puis-je m'y fier ?** (certification), **d'où vient-elle ?** (lineage), **comment l'obtenir ?** (access request).
- La forme exacte d'un tag de domaine posé en SQL (clé seule ou avec valeur) n'est pas détaillée dans la doc des domaines (à vérifier) ; l'UI *Add to Domain* évite la question.

| Privilège | Voit les métadonnées | Lit les données | Exige les `USE` | Niveau |
|---|---|---|---|---|
| `BROWSE` | Nom, description, tags, owner | Non | **Non** | Catalog |
| `READ METADATA` | **Toutes** + `SHOW GRANTS` | Non | Oui pour `SHOW GRANTS` sur un enfant | Metastore, catalog, schema, objet |
| `USE CATALOG` + `USE SCHEMA` | Non (traversée seule) | Non | — | Catalog / schema |
| `SELECT` | Oui | **Oui** | Oui | Catalog, schema, table, vue |

## Pièges d'examen
- **`USE CATALOG` + `USE SCHEMA` pour « voir ce qui existe »** : sans privilège sur les objets, rien n'apparaît ; la réponse est `BROWSE`.
- **`BROWSE` sur une table** : pour les objets de données, il s'accorde au niveau **catalog** uniquement.
- **`BROWSE` exige `USE CATALOG`** : non.
- **`BROWSE` donne un échantillon de données** : non, *Sample Data* exige `SELECT`.
- **`SELECT` pour permettre la découverte** : donne la lecture, contraire au moindre privilège.
- **Chercher `tag:pii` pour trouver des colonnes** : la recherche par tag ne couvre pas les colonnes ; utiliser `information_schema.column_tags`.
- **Tables `hive_metastore` introuvables** dans la recherche : à migrer vers UC.
- **Lineage d'une table renommée** : non conservé.
- **Lineage de 2023** : indisponible (capture depuis le 1er septembre 2024) ; tables système : 395 jours.
- **Discover montre tout le catalogue** : non, c'est Catalog Explorer ; Discover montre une sélection curée.

## Questions flash
1. Quel privilège permet de voir les tables d'un catalog et de demander l'accès sans lire les données ?
<details><summary>Réponse</summary>

**`BROWSE`** sur le catalog, sans `USE CATALOG` ni `USE SCHEMA`.
</details>

2. Peut-on accorder `BROWSE` sur une seule table ?
<details><summary>Réponse</summary>

Non : pour tables, vues, volumes, fonctions et secrets, `BROWSE` s'accorde **au niveau catalog uniquement** (directement sur l'objet pour external locations, external metadata et clean rooms).
</details>

3. À qui Databricks recommande-t-il d'accorder `BROWSE` ?
<details><summary>Réponse</summary>

Au groupe **All account users** (`` `account users` ``), sur les catalogs.
</details>

4. Où part une demande d'accès par défaut ?
<details><summary>Réponse</summary>

À l'**email du propriétaire** de l'objet ; si le propriétaire est un groupe ou un SP, vers la destination d'un parent puis du metastore ; sans destination, pas de demande possible.
</details>

5. Quelle syntaxe de recherche pour les tables certifiées dont je suis propriétaire ?
<details><summary>Réponse</summary>

`type:table owner:me certificationStatus:certified`.
</details>

6. Comment un actif entre-t-il dans un domaine Discover ?
<details><summary>Réponse</summary>

En lui posant le **governed tag** du domaine (même nom que le domaine, `Parent/Sous` pour un sous-domaine), directement ou par héritage d'un catalog/schema ; ou via *Add to Domain*.
</details>

7. Quel droit minimal pour voir le graphe de lineage d'une table ?
<details><summary>Réponse</summary>

Au moins **`BROWSE`** sur le catalog parent ; les tables inaccessibles apparaissent masquées.
</details>

8. Quelle est la rétention de `system.access.table_lineage` ?
<details><summary>Réponse</summary>

**395 jours** glissants ; l'UI et l'API gardent le lineage capturé depuis le 1er septembre 2024.
</details>

9. Pourquoi le lineage d'une table a-t-il « disparu » ?
<details><summary>Réponse</summary>

La table (ou son schema, catalog, une colonne) a été **renommée** : le lineage n'est pas conservé au renommage.
</details>

10. Différence entre `BROWSE` et `READ METADATA` ?
<details><summary>Réponse</summary>

`BROWSE` : nom, description, tags, demande d'accès, au niveau catalog, sans `USE`. `READ METADATA` : toutes les métadonnées (dont `SHOW GRANTS`), enfant de `MANAGE`, hors `ALL PRIVILEGES`, hérité même depuis le metastore.
</details>

## Sources
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges — `BROWSE` (niveau catalog, sans `USE`, demande d'accès), `READ METADATA`
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/access-control/permissions-concepts — `BROWSE` recommandé pour *All account users*, `USE` obligatoires
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/access-request-destinations — destinations, défaut email du propriétaire, qui configure
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/access-requests — *Request permissions*, page Requests, 365 jours
- https://docs.databricks.com/aws/en/search/ — contenu indexé, syntaxe, recherche par tag et `BROWSE`, semantic search, popularity
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-discovery — Discover vs Catalog Explorer, curateurs, certification dans la recherche
- https://docs.databricks.com/aws/en/discover/discover-page — onglets Browse / Ontology, rôles, Beta au niveau compte
- https://docs.databricks.com/aws/en/uc-semantics/domains — domaines par governed tags, `system.general_domain`, niveaux, `MANAGE DISCOVER` / `MANAGE DOMAIN`
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-lineage — capture, permissions, rétention, limites
- https://docs.databricks.com/aws/en/admin/system-tables/lineage — colonnes de `table_lineage` / `column_lineage`, `entity_type`, 395 jours
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/certify-deprecate-data — filtre `certificationStatus:`
