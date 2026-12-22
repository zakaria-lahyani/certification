# Organiser Unity Catalog sur Azure : nommage, catalogues, schémas, volumes — DP-750
> Fiche détaillée du sujet « Objets UC » de [01 — Environnement Azure Databricks](../01-environnement-compute-uc.md). Objectif(s) officiel(s) : **Apply naming conventions based on requirements, including isolation, development environment, and external sharing** ; **Create a catalog based on requirements** ; **Create a schema based on requirements** ; **Create volumes based on requirements** ; **Create tables, views, and materialized views** ; **Implement data definition language (DDL) operations on managed and external tables**.

## L'essentiel en 5 lignes
- Principe : le **catalogue** est l'unité d'isolation (environnement, domaine) ; le schéma organise ; le metastore (un par région) n'isole pas.
- Nommage : 255 caractères au plus, ni point, ni espace, ni `/` ; tout est stocké en **minuscules** ; backticks pour un tiret.
- Isolation : **workspace-catalog binding** (`ISOLATED`, lecture seule possible) + **managed location** dédiée sur un compte **ADLS Gen2** par catalogue.
- Stockage Azure : chemin `abfss://<conteneur>@<compte>.dfs.core.windows.net/...`, déclaré dans une **external location** (storage credential = **Access Connector**).
- Volumes : `CREATE VOLUME` (managé) ou `CREATE EXTERNAL VOLUME ... LOCATION 'abfss://...'` ; chemin d'accès `/Volumes/<catalogue>/<schéma>/<volume>/`.

## Règles de nommage imposées par Unity Catalog

| Règle | Détail |
|---|---|
| Longueur | 255 caractères au plus |
| Caractères interdits | Point `.`, espace, barre oblique `/`, caractères de contrôle ASCII (00-1F) et DELETE (7F) |
| Casse | UC stocke les noms d'objets en **minuscules** ; les noms de colonnes gardent leur casse, mais les requêtes sont insensibles à la casse |
| Échappement | Backticks pour un nom avec tiret ou caractères non ASCII : ``CREATE CATALOG `sales-prod` `` |
| Hive metastore | Schémas et tables de `hive_metastore` : lettres ASCII, chiffres et `_` seulement |
| Réservé | `__databricks_internal` (créé par la plateforme), schéma `information_schema` |
| Colonnes Delta | Sans column mapping (`delta.columnMapping.mode = 'name'`), pas d'espace ni de `, ; { } ( ) = \n \t` |

- Une espace reste interdite **même avec des backticks** dans un nom de catalogue (``CREATE CATALOG `cat a log` `` échoue). Les noms de **share**, **recipient** et **provider** sont des identifiants non qualifiés : la doc montre ``public info`` entre backticks.
- Convention pratique : `snake_case` en minuscules, sans tiret, pour ne jamais avoir besoin de backticks.

## Conventions de nommage selon le besoin
### Les motifs de catalogues documentés

| Motif | Exemples de la doc | Quand |
|---|---|---|
| Par environnement (SDLC) | `dev`, `staging`, `prod` | Défaut recommandé pour la plupart des organisations ; promotion dev → prod |
| Par domaine | `sales`, `marketing`, `finance` | Data mesh, gouvernance fédérée |
| Hybride | `sales_dev`, `sales_prod`, `finance_prod` | Isolation **et** propriété claire |
| Cycle de vie | `raw`, `curated`, `analytics` | Médaillon au niveau catalogue |
| Hub-and-spoke | `prod_hub` + `sales_prod`, `engineering_prod` | Données partagées de référence + domaines |

- Le guide de déploiement conseille **3 à 10 catalogues** par metastore, des noms cohérents, la description de chaque catalogue en **commentaire**, et des **schémas** (pas des catalogues) pour les équipes ou projets.
- **Bacs à sable** : un schéma par personne ou équipe, dans un catalogue qu'elle ne possède pas, pour qu'elle ne puisse pas partager en dehors de son équipe.
- Le choix exact du schéma de noms appartient à l'équipe d'architecture : la doc donne des exemples, pas une norme.

### Nommer selon trois exigences du programme

| Exigence | Ce que le nom doit porter | Exemple |
|---|---|---|
| **Isolation** (domaine, données sensibles) | Le domaine ou le niveau de sensibilité ; une managed location et un binding propres | `hr_prod` lié au seul workspace RH |
| **Environnement de développement** | Le suffixe ou préfixe d'environnement, identique partout | `sales_dev`, `sales_test`, `sales_prod` ; bundle qui substitue `${var.catalog}` |
| **Partage externe** (Delta Sharing, appelé OpenSharing dans la doc actuelle) | Un périmètre explicitement « exposé » : share et recipient nommés par partenaire et contenu | Share `sales_partner_contoso`, recipient `contoso_analytics`, schéma `sales_prod.shared` |

- Côté **destinataire**, un share devient un catalogue : `CREATE CATALOG contoso_sales USING SHARE <provider>.<share>`. Nommer ce catalogue d'après le fournisseur évite de le confondre avec un catalogue interne.
- Pour le partage : une table avec **row filter ou column mask ne se partage pas** ; on partage une **vue dynamique** ou une table dédiée. D'où l'intérêt d'un schéma explicitement réservé au partage.
- Nommer aussi les objets Azure : un Access Connector par environnement ou domaine (`uc-prod-sales-connector`), des external locations parlantes (`adls-finance-reports-dev`).

## Créer un catalogue selon le besoin
### Trois types de catalogues

| Type | Création | Prérequis |
|---|---|---|
| **Standard** | `CREATE CATALOG ... [MANAGED LOCATION '...']` | `CREATE CATALOG` sur le metastore ; `CREATE MANAGED STORAGE` sur l'external location si on précise un emplacement |
| **Foreign** (Lakehouse Federation) | `CREATE FOREIGN CATALOG ... USING CONNECTION ...` | Propriétaire de la connexion ou `CREATE FOREIGN CATALOG` dessus ; voir [04 — Foreign catalog](04-foreign-catalog-azure.md) |
| **Shared** (share reçu) | `CREATE CATALOG ... USING SHARE <provider>.<share>` | `USE PROVIDER` sur le metastore ou propriété du provider |

```sql
-- Catalogue de production d'un domaine, données sur un compte ADLS Gen2 dédié
CREATE CATALOG IF NOT EXISTS sales_prod
  MANAGED LOCATION 'abfss://uc-sales-prod@stsalesprod.dfs.core.windows.net/managed'
  COMMENT 'Ventes - production. Propriétaire : grp-sales-data-owners';

ALTER CATALOG sales_prod OWNER TO `grp-sales-data-owners`;
GRANT USE CATALOG, BROWSE ON CATALOG sales_prod TO `grp-sales-readers`;
```

- Le calcul doit être UC-compatible : DBR 11.3+ en mode Standard ou Dedicated, ou un SQL warehouse.
- Chaque catalogue reçoit deux schémas automatiques : `default` et `information_schema`.
- **MANAGED LOCATION** : optionnelle mais **fortement recommandée** ; **obligatoire** s'il n'existe pas de stockage au niveau du metastore. Le chemin doit appartenir à une external location déclarée (le chemin de la location ou un sous-chemin).
- Le stockage managé se résout au niveau le plus bas : **schéma > catalogue > metastore**. La doc privilégie le **catalogue** comme unité d'isolation du stockage.
- Bonnes pratiques Azure : un conteneur dédié, jamais accessible hors d'UC, jamais l'ancien conteneur racine DBFS. Un compte ADLS supporte **20 000 requêtes/s** par défaut : pour des charges lourdes, répartir sur **plusieurs comptes** (ajouter des conteneurs dans le même compte ne change pas la limite).
- Assistant de Catalog Explorer : *View catalog* laisse le catalogue ouvert à tous les workspaces et donne **`BROWSE` à tous les utilisateurs du compte** ; *Configure catalog* (recommandé) permet de régler bindings, droits et métadonnées.

### Isoler un catalogue : workspace-catalog binding
- Par défaut, un catalogue est **OPEN** : visible depuis tous les workspaces du metastore. Un binding le limite à certains workspaces ; depuis un workspace non lié, l'accès est **refusé même avec un `SELECT`**.
- Accès **Read & Write** (défaut) ou **Read Only** par workspace. Exemple : `prod` en lecture seule depuis le workspace d'analyse, en lecture-écriture depuis le workspace de production.
- Droits : metastore admin, propriétaire du catalogue ou `MANAGE` (`READ METADATA` suffit pour consulter).
- Le **workspace catalog** créé automatiquement (activation automatique d'UC, workspaces créés après le 9 novembre 2023) est **lié à son seul workspace** par défaut ; les workspace admins en sont propriétaires dans ce workspace.
- Le binding s'applique aussi aux **external locations**, **storage credentials** et **service credentials**.

```bash
databricks catalogs update sales_prod --isolation-mode ISOLATED
databricks workspace-bindings update-bindings catalog sales_prod --json '{
  "add": [
    {"workspace_id": 1111111111111111, "binding_type": "BINDING_TYPE_READ_WRITE"},
    {"workspace_id": 2222222222222222, "binding_type": "BINDING_TYPE_READ_ONLY"}
  ]
}'
databricks workspace-bindings get-bindings catalog sales_prod
```

### Le catalogue par défaut
- Ordre de résolution d'un nom sans catalogue : `USE CATALOG` de la session (ou réglage JDBC) → `spark.databricks.sql.initial.catalog.namespace` du cluster → catalogue par défaut du workspace (*Admin Settings* → *Advanced*).
- Un compute non UC-compatible utilise `hive_metastore`. Un pipeline Lakeflow impose son propre catalogue par défaut.
- Après changement du défaut du workspace : redémarrer warehouses et clusters.

## Créer un schéma selon le besoin

```sql
CREATE SCHEMA IF NOT EXISTS sales_prod.silver
  MANAGED LOCATION 'abfss://uc-sales-prod@stsalesprod.dfs.core.windows.net/silver'
  COMMENT 'Couche silver des ventes';

-- Un schéma par équipe : seule l'équipe y crée des tables
GRANT USE SCHEMA, CREATE TABLE ON SCHEMA sales_prod.silver TO `grp-sales-engineers`;
```

- Prérequis : `USE CATALOG` et `CREATE SCHEMA` sur le catalogue.
- `MANAGED LOCATION` au niveau du schéma : quand ce schéma doit avoir son propre stockage (données sensibles, facturation séparée).
- `USE CATALOG` et `USE SCHEMA` sont les portes d'entrée : sans elles, un propriétaire de table ne peut pas exposer sa table par erreur.
- Bonne pratique des external locations : **une external location par schéma** pour les tables externes, et jamais de table ou volume externe à la **racine** d'une external location.

## Créer des volumes selon le besoin

```sql
-- Volume managé : fichiers dans la managed location du schéma
CREATE VOLUME sales_prod.bronze.checkpoints COMMENT 'Checkpoints Auto Loader';

-- Volume externe : zone d'atterrissage déposée par Azure Data Factory
CREATE EXTERNAL VOLUME sales_prod.bronze.landing
  LOCATION 'abfss://landing@stsalesprod.dfs.core.windows.net/erp/orders'
  COMMENT 'Fichiers ERP déposés par ADF';

GRANT READ VOLUME ON VOLUME sales_prod.bronze.landing TO `grp-sales-engineers`;
LIST '/Volumes/sales_prod/bronze/landing/';
```

| Privilège requis | Volume managé | Volume externe |
|---|---|---|
| Catalogue | `USE CATALOG` | `USE CATALOG` |
| Schéma | `USE SCHEMA`, `CREATE VOLUME` | `USE SCHEMA`, `CREATE VOLUME` |
| External location | — | `CREATE EXTERNAL VOLUME` |

- **Volume managé** : la plupart des cas, fichiers gouvernés de bout en bout. `DROP VOLUME` marque les fichiers pour suppression ; récupérable 7 jours par défaut avec `UNDROP VOLUME`.
- **Volume externe** : zones d'atterrissage écrites par d'autres systèmes (ADF, IoT, applications), staging pour Auto Loader ou `COPY INTO`, fichiers non structurés. `DROP` laisse les fichiers.
- L'accès par URI cloud sous un volume externe est gouverné par les privilèges **du volume**, pas par ceux de l'external location.
- Règle de la doc : **volume externe** si les données sont **copiées** ailleurs (Auto Loader, `COPY INTO`) ; **table externe** si on veut les **interroger sur place**.
- Ne pas donner `READ FILES` / `WRITE FILES` sur une external location aux utilisateurs finaux : leur donner un volume.

## Créer des tables, des vues et des vues matérialisées

| Objet | Syntaxe minimale | À retenir pour la DP-750 |
|---|---|---|
| Table managée | `CREATE TABLE sales_prod.silver.orders (...)` | Défaut recommandé ; Delta ou Iceberg ; maintenance par Predictive Optimization |
| Table externe | `CREATE TABLE ... LOCATION 'abfss://...'` | Seulement pour lecteurs ou écrivains hors Databricks, formats non Delta, migration HMS, exigences de DR |
| Vue | `CREATE VIEW ... AS SELECT ...` | Seul le propriétaire édite la définition ; propriété à un **groupe** pour l'édition collaborative |
| Vue matérialisée | `CREATE MATERIALIZED VIEW ... AS SELECT ...`, avec `SCHEDULE` ou `TRIGGER ON UPDATE` en option | SQL warehouse **pro ou serverless**, ou notebook serverless (DBR 18.1+) ; workspace serverless + UC |

```sql
CREATE OR REPLACE MATERIALIZED VIEW sales_prod.gold.daily_revenue
  SCHEDULE CRON '0 30 3 * * ?' AT TIME ZONE 'UTC'
AS SELECT date_trunc('day', order_ts) AS sales_date, region,
          sum(amount) AS revenue
   FROM sales_prod.silver.orders
   GROUP BY ALL;
```

- Créer une MV : `CREATE MATERIALIZED VIEW` sur le schéma (et `USE CATALOG`, `USE SCHEMA`, `SELECT` sur les sources). Rafraîchir : propriétaire, ou `SELECT` + `REFRESH`.
- Une MV autonome crée un **pipeline serverless** facturé en DBU de pipelines serverless, indépendant de la taille du warehouse.
- Le détail (refresh incrémental, `REFRESH POLICY`, limites) est dans [DE Pro — Materialized views](../../../02-databricks-de-professional/topics/09-data-modeling/06-materialized-views.md).

## Opérations DDL sur tables managées et externes (rappel ciblé)

| Opération | Table managée | Table externe |
|---|---|---|
| `DROP TABLE` | Fichiers supprimés après la période de récupération (7 jours par défaut), `UNDROP TABLE` possible | Métadonnées seules ; fichiers restent sur ADLS |
| Changer de stockage | Non (UC gère l'emplacement) | `LOCATION` sous une external location |
| Convertir | — | `ALTER TABLE ... SET MANAGED` (DBR 17.3 LTS+ ou serverless) ; `UNSET MANAGED` sous 14 jours |
| Colonnes, propriétés, propriétaire | `ALTER TABLE ... ADD COLUMN / SET TBLPROPERTIES / OWNER TO` | Idem |

Toutes les variantes (`UNDROP`, recovery period, `SET MANAGED`) : [DE Associate — Managée vs externe](../../../01-databricks-de-associate/topics/07-governance-security/02-managee-vs-externe.md).

## Tableaux de comparaison / de décision

| Scénario | Réponse |
|---|---|
| Interdire tout accès aux données de prod depuis le workspace de dev | Catalogue `*_prod` en `ISOLATED`, lié aux seuls workspaces de prod |
| Les analystes lisent la prod depuis leur workspace sans pouvoir écrire | Binding **Read Only** pour leur workspace |
| Stockage physique séparé pour les RH | Catalogue `hr_prod` avec `MANAGED LOCATION` sur un conteneur ou compte dédié |
| Une équipe veut un espace temporaire | Schéma bac à sable dans un catalogue qu'elle ne possède pas |
| Fichiers CSV déposés chaque nuit par ADF | **Volume externe** sur le conteneur d'atterrissage |
| Checkpoints et fichiers intermédiaires gérés par Databricks | **Volume managé** |
| Créer un catalogue alors que le metastore n'a pas de stockage racine | `MANAGED LOCATION` obligatoire |
| Partager des tables de vente avec un partenaire | Schéma dédié, share nommé par partenaire ; vue dynamique au lieu d'une table filtrée |

## Pièges d'examen
- Utiliser le **metastore** comme unité d'isolation : un seul par région ; c'est le **catalogue** qu'on isole.
- Croire qu'un `GRANT SELECT` suffit depuis n'importe quel workspace : un binding `ISOLATED` refuse l'accès depuis un workspace non lié.
- Nommer un catalogue avec une espace ou un point, même entre backticks.
- Créer un catalogue sans `MANAGED LOCATION` quand le metastore n'a pas de stockage racine.
- Pointer une managed location sur l'ancien conteneur DBFS root, ou sur un conteneur lu directement par d'autres outils.
- Créer une table ou un volume externe à la **racine** d'une external location : plus aucun autre objet externe possible dessus.
- Créer un catalogue par équipe : la doc recommande des **schémas** pour les équipes et projets.
- Partager une table qui porte un row filter ou un column mask via Delta Sharing : non supporté.
- Croire qu'une MV autonome consomme le compute du warehouse : elle tourne sur un pipeline serverless.
- Ajouter des conteneurs au même compte ADLS pour dépasser 20 000 requêtes/s : la limite est par compte.

## Questions flash
1. Quels caractères sont interdits dans un nom d'objet Unity Catalog ?
<details><summary>Réponse</summary>

Le point, l'espace, la barre oblique, les caractères de contrôle ASCII et DELETE ; 255 caractères au plus.
</details>

2. Quelle est l'unité d'isolation recommandée dans Unity Catalog ?
<details><summary>Réponse</summary>

Le catalogue (le metastore isole seulement la région).
</details>

3. Quand `MANAGED LOCATION` est-elle obligatoire sur `CREATE CATALOG` ?
<details><summary>Réponse</summary>

Quand le metastore n'a pas de stockage managé (cas courant aujourd'hui) ; il faut alors `CREATE MANAGED STORAGE` sur l'external location.
</details>

4. Quelles sont les deux valeurs d'`isolation-mode` d'un catalogue ?
<details><summary>Réponse</summary>

`OPEN` (défaut, tous les workspaces du metastore) et `ISOLATED` (seulement les workspaces liés).
</details>

5. Quels types de binding peut-on donner à un workspace ?
<details><summary>Réponse</summary>

`BINDING_TYPE_READ_WRITE` (défaut) ou `BINDING_TYPE_READ_ONLY`.
</details>

6. Quels privilèges faut-il pour créer un volume externe ?
<details><summary>Réponse</summary>

`USE CATALOG`, `USE SCHEMA` et `CREATE VOLUME` sur le parent, plus `CREATE EXTERNAL VOLUME` sur l'external location.
</details>

7. Volume externe ou table externe pour des fichiers ingérés ensuite par Auto Loader ?
<details><summary>Réponse</summary>

Volume externe (les données sont copiées) ; la table externe sert à interroger sur place.
</details>

8. Quel compute peut créer une vue matérialisée autonome ?
<details><summary>Réponse</summary>

Un SQL warehouse pro ou serverless, ou un notebook sur serverless general compute (DBR 18.1+).
</details>

9. Combien de catalogues par metastore le guide de déploiement suggère-t-il ?
<details><summary>Réponse</summary>

Typiquement 3 à 10.
</details>

10. Comment un destinataire nomme-t-il un share reçu ?
<details><summary>Réponse</summary>

Il crée un catalogue avec `CREATE CATALOG <nom> USING SHARE <provider>.<share>` ; le nom du catalogue est libre.
</details>

## Points non confirmés
- Les noms `sales_partner_contoso`, `uc-sales-prod`, `stsalesprod` sont des conventions d'exemple, pas des règles de la doc.
- Le programme dit « Delta Sharing » ; la doc Azure Databricks de décembre 2026 dit « OpenSharing » sans écrire explicitement « anciennement Delta Sharing » (à vérifier dans la terminologie des questions).

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-names — règles de nommage UC, minuscules, backticks, noms de share et de recipient
- https://learn.microsoft.com/en-us/azure/databricks/lakehouse-architecture/deployment-guide/unity-catalog — motifs de catalogues, 3 à 10 catalogues, bacs à sable, hub-and-spoke, noms d'Access Connectors et d'external locations
- https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/best-practices — catalogue = unité d'isolation, managed storage, 20 000 requêtes/s par compte ADLS, volumes et tables externes, external locations
- https://learn.microsoft.com/en-us/azure/databricks/catalogs/create-catalog — types de catalogues, prérequis, `CREATE CATALOG`, `MANAGED LOCATION`, `BROWSE` par défaut
- https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/access-control/workspace-catalog-binding — `ISOLATED`, binding read-only, workspace catalog, CLI
- https://learn.microsoft.com/en-us/azure/databricks/catalogs/default — catalogue par défaut, ordre de résolution
- https://learn.microsoft.com/en-us/azure/databricks/volumes/utility-commands — `CREATE VOLUME`, `CREATE EXTERNAL VOLUME`, privilèges, `UNDROP VOLUME`
- https://learn.microsoft.com/en-us/azure/databricks/sql/mv-st/materialized — MV autonomes, pipeline serverless, coûts, refresh
- https://learn.microsoft.com/en-us/azure/databricks/sql/mv-st/compute — compute et privilèges des MV et streaming tables
- https://learn.microsoft.com/en-us/azure/databricks/opensharing/ — shares, recipients, tables avec row filter ou column mask non partageables
