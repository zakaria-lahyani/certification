# Tables et volumes managés vs externes — Databricks DE Associate
> Fiche détaillée du sujet « Managée vs externe » de la mind map de [07 — Gouvernance et sécurité](../07-governance-security.md). Section(s) du guide officiel : 7 — Governance and Security, objectif 1 « Differentiate between managed and external tables in Unity Catalog and perform basic operations (create, modify, delete, and convert between managed and external tables) on them ».

## L'essentiel en 5 lignes
- **Managée** = UC gère métadonnées **et** fichiers (dans le managed storage) ; **externe** = UC gère les métadonnées, les fichiers vivent à un `LOCATION` couvert par une external location.
- `DROP` d'une **managée** supprime les données (après la période de récupération) ; `DROP` d'une **externe** laisse les fichiers.
- `UNDROP TABLE` récupère une table supprimée pendant **7 jours** par défaut (réglable : 0 h ou 7 à 30 jours).
- `ALTER TABLE ... SET MANAGED` convertit externe → managée (**DBR 17.3 LTS+ ou serverless**) ; `UNSET MANAGED` annule **dans les 14 jours**. Pas de `SET EXTERNAL`.
- Même logique pour les **volumes** : managé (fichiers supprimés au `DROP`, récupérables 7 jours) vs externe (fichiers conservés).

## Tables managées
### Définition
- « Unity Catalog manages all read, write, storage, and optimization responsibilities. » C'est le **type par défaut et recommandé** pour Delta Lake et Apache Iceberg.
- Fichiers rangés dans le **managed storage** résolu **schema → catalog → metastore** (voir [Hiérarchie](01-hierarchie-uc.md)).
- Formats : **Delta** par défaut ; **Iceberg** avec `USING iceberg` (format version 2 par défaut ; v3 via `'format-version' = 3`).

### Ce que seules les tables managées obtiennent
| Fonctionnalité | Défaut |
|---|---|
| **Predictive Optimization** (`OPTIMIZE`, `VACUUM`, `ANALYZE` automatiques) | Activée par défaut |
| **Liquid clustering automatique** (choix des clés par Predictive Optimization) | Ajouté par défaut aux nouvelles tables via les mises à niveau automatiques ; exige Predictive Optimization |
| Metadata caching | Activé, non configurable |
| Catalog commits, transactions multi-instructions | Désactivés par défaut |

### Accès
- **Toujours par le nom** `catalog.schema.table`. « Path-based access to Unity Catalog managed tables isn't supported because it bypasses Unity Catalog access controls » (risque de corruption).
- Moteurs externes : via l'**Unity REST API** et l'**Iceberg REST Catalog**, avec **credential vending** (identifiants temporaires limités aux droits du principal), ou OpenSharing.

### Créer
```sql
-- Droits : USE CATALOG + USE SCHEMA + CREATE TABLE sur le schema
CREATE TABLE main.sales.orders (id BIGINT, amount DECIMAL(10,2), region STRING);
CREATE TABLE main.sales.orders_eu AS SELECT * FROM main.sales.orders WHERE region = 'EU';  -- CTAS
CREATE TABLE main.sales.ice (id BIGINT) USING iceberg;
```
```python
df.write.saveAsTable("main.sales.orders_copy")      # managée (pas d'option path)
```

## Tables externes
### Définition
- « an external table stores its data files in cloud object storage within your cloud tenant. » UC gère métadonnées et gouvernance, mais pas le cycle de vie, l'optimisation, l'emplacement ni la disposition des fichiers.
- `LOCATION` **obligatoire**, couvert par une **external location** UC.
- Formats : **DELTA, CSV, JSON, AVRO, PARQUET, ORC, TEXT**.

### Créer
```sql
-- Droits : CREATE EXTERNAL TABLE sur l'external location
--        + CREATE TABLE et USE SCHEMA sur le schema + USE CATALOG sur le catalog
CREATE TABLE main.sales.orders_ext (id BIGINT, amount DECIMAL(10,2))
LOCATION 'abfss://lake@monstockage.dfs.core.windows.net/sales/orders';

CREATE TABLE main.raw.events_json (id STRING, ts TIMESTAMP)
USING JSON
LOCATION 'abfss://lake@monstockage.dfs.core.windows.net/raw/events';
```
```python
df.write.option("path", "abfss://lake@.../sales/orders2").saveAsTable("main.sales.orders2")  # externe
```

### Règles à retenir
- **Un répertoire unique par table**.
- Les **privilèges UC ne s'appliquent pas** quand un système externe lit les fichiers directement par chemin : « Unity Catalog privileges are not enforced when users access data files from external systems. »
- Si des métadonnées sont modifiées hors UC (client non Databricks, accès par chemin) : `MSCK REPAIR TABLE <table> SYNC METADATA` (Databricks le déconseille).
- Pas de Predictive Optimization ni de liquid clustering automatique.

### Modifier (managée ou externe)
```sql
ALTER TABLE main.sales.orders ADD COLUMNS (country STRING);              -- MODIFY
ALTER TABLE main.sales.orders ALTER COLUMN amount COMMENT 'Montant TTC';  -- MODIFY
ALTER TABLE main.sales.orders SET TBLPROPERTIES ('quality' = 'silver');  -- MODIFY
ALTER TABLE main.sales.orders RENAME TO main.sales.orders_v1;            -- propriétaire
ALTER TABLE main.sales.orders OWNER TO `data_eng`;                       -- propriétaire ou MANAGE
DESCRIBE EXTENDED main.sales.orders;   -- lignes Type (MANAGED / EXTERNAL) et Location
DESCRIBE DETAIL  main.sales.orders;    -- format, location, nombre de fichiers, taille
```
- Doc `ALTER TABLE` (UC) : `MODIFY` suffit pour `ADD / ALTER / DROP COLUMN` et `SET / UNSET TBLPROPERTIES` ; `MANAGE` ou propriété pour `OWNER TO`, Predictive Optimization, `SET MANAGED`, `UNSET MANAGED` ; tout le reste exige la **propriété**.

## DROP et UNDROP
### Ce que fait DROP
| | Managée | Externe |
|---|---|---|
| Métadonnées UC | Supprimées | Supprimées |
| Fichiers | **Supprimés** par un processus asynchrone **à la fin de la période de récupération** | **Conservés** (à supprimer à la main) |
| Droits nécessaires | Propriétaire ou `MANAGE` (+ `USE CATALOG`, `USE SCHEMA`) | Idem |

### UNDROP
```sql
DROP TABLE main.sales.orders;
SHOW TABLES DROPPED IN main.sales;                  -- liste les tables supprimées + table_id
UNDROP TABLE main.sales.orders;                     -- la plus récente portant ce nom
UNDROP TABLE WITH ID '6ab2c1f0-...';                -- une version précise
UNDROP MATERIALIZED VIEW main.sales.mv_daily;       -- DBR 16.2+
```
- Syntaxe : `UNDROP { MATERIALIZED VIEW | TABLE } { relation_name | WITH ID relation_id }`.
- **Managées et externes** : les deux sont récupérables. Pour une externe, il faut en plus `CREATE EXTERNAL TABLE` sur l'external location (ou la storage credential), qui doit exister.
- **Période de récupération** : **7 jours** par défaut.
- **Compute** : Databricks SQL ou DBR **12.2 LTS+**.
- **Droits** (l'un des cas) : propriétaire de la table + `CREATE TABLE` / `USE SCHEMA` / `USE CATALOG` ; propriétaire du schema ; propriétaire du catalog ; propriétaire du metastore ; ou `MANAGE` sur la table + `CREATE TABLE` / `USE SCHEMA` / `USE CATALOG`.
- **Ce qui revient** : métadonnées, privilèges, colonnes, propriétés. **Ce qui ne revient pas** : contraintes primary/foreign key (à recréer avec `ALTER TABLE ADD CONSTRAINT`).
- **Conflit de nom** : si une table du même nom existe, la renommer d'abord (`ALTER TABLE ... RENAME TO`) ou utiliser `WITH ID`.
- **MV et streaming tables** : récupérables seulement si le **pipeline** qui les porte existe encore. Les MV créées depuis Databricks SQL ne sont pas récupérables.
- Les tables **temporaires** ne se récupèrent pas.
- `RESTORE TABLE ... VERSION AS OF` ≠ `UNDROP` : `RESTORE` agit sur une table **qui existe encore** (time travel des données).

### Régler la période de récupération (Public Preview)
```sql
-- DBR 17.3+ ou Databricks SQL ; valeurs : 0 heure (désactive) ou 7 à 30 jours
ALTER SCHEMA main.sales RETAIN DROPPED TO 14 DAYS;
ALTER SCHEMA main.tmp   RETAIN DROPPED TO 0 HOURS;   -- pas de UNDROP possible
```
- Réglable au niveau **catalog** ou **schema** ; le schema l'emporte. Défaut hérité du catalog (7 jours si rien n'est défini).
- S'applique aux tables **et volumes** supprimés **après** le réglage. Syntaxe exacte au niveau catalog : `ALTER CATALOG ... RETAIN DROPPED TO ...` (à vérifier).

## Conversion externe → managée : SET MANAGED
```sql
ALTER TABLE main.sales.orders_ext SET MANAGED;
DESCRIBE EXTENDED main.sales.orders_ext;     -- Type = MANAGED
```
| Point | Règle |
|---|---|
| Compute | **DBR 17.3 LTS+** ou **serverless** |
| Droits | Propriétaire ou `MANAGE` sur la table |
| Format | **Delta** uniquement |
| Lecteurs / écrivains | DBR 15.4 LTS+ recommandé ; les clients externes doivent savoir lire des tables managées |
| Avant | Annuler les `OPTIMIZE` en cours (liquid clustering, compaction, `ZORDER`) et ne rien planifier pendant la conversion |
| Déroulé | 1) copie des données (sans interruption) ; 2) bascule avec une **brève interruption des écritures** (≈ 1 à 5 min ; ex. 100 Go ≈ 6 min de copie) |
| Lecteurs | Aucune interruption en DBR 16.4 LTS+ ; possible en 15.4 LTS et moins |
| Streams | **Les streams existants (lecture et écriture) échouent** : les redémarrer avec la même configuration |
| Données externes | Conservées **14 jours** pour permettre le rollback, puis supprimées (automatiquement si Predictive Optimization, sinon `VACUUM`) ; seul le contenu de l'emplacement externe est supprimé |
| Predictive Optimization | La table convertie hérite du réglage de son schema / catalog |
| Time travel | Commits entre conversion et rollback : **par version seulement**, pas par timestamp |
| Partage | Open sharing OK ; le partage Databricks-to-Databricks pointe vers l'ancien emplacement tant qu'on ne repartage pas la table |
| Accès par chemin | Redirection temporaire (quelques centaines de ms par opération), prévue pour la migration seulement |

- **Foreign tables** (Hive metastore fédéré, Glue) : `ALTER TABLE ... SET MANAGED MOVE` ou `SET MANAGED COPY` (obligatoire de choisir). `MOVE` coupe l'accès à la source (exige `CREATE EXTERNAL TABLE` sur l'external location) ; `COPY` laisse deux copies. Vérifier avec `information_schema.tables`, **pas** `DESCRIBE EXTENDED`.
- Erreurs de syntaxe : `MOVE`/`COPY` sur une table externe → `DELTA_ALTER_TABLE_SET_MANAGED_UNSUPPORTED_COPY_MOVE_SYNTAX` ; foreign sans `MOVE`/`COPY` → `DELTA_ALTER_TABLE_SET_MANAGED_COPY_OR_MOVE_REQUIRED`.

## Rollback : UNSET MANAGED
```sql
ALTER TABLE main.sales.orders_ext UNSET MANAGED;
DESCRIBE EXTENDED main.sales.orders_ext;     -- Type = EXTERNAL, Location d'origine
```
- **Fenêtre** : **14 jours** après la conversion.
- **Compute** : serverless ou DBR 17.3 LTS+.
- **Écritures** faites depuis la conversion : **conservées** (« Databricks preserves all writes made to the managed location after conversion »).
- **Données managées** : supprimées automatiquement **7 jours après** le rollback.
- Redémarrer les streams après le rollback. Si la commande échoue ou est interrompue : la relancer.
- Foreign table convertie avec `MOVE` : faire `UNSET MANAGED` **avant** tout `DROP`. Convertie avec `COPY` : `UNSET MANAGED` non supporté (`MIGRATION_ROLLBACK_NOT_SUPPORTED`), on supprime la table managée.

## Managée → externe
- **Pas de commande dédiée** : `SET EXTERNAL` n'existe pas.
- Hors rollback de 14 jours : recréer une table externe puis basculer les consommateurs.
```sql
CREATE TABLE main.fin.ledger_ext
LOCATION 'abfss://lake@monstockage.dfs.core.windows.net/fin/ledger'
AS SELECT * FROM main.fin.ledger;
```
- `RESTORE TABLE ... VERSION AS OF` restaure des **données**, jamais le **type** de table.

## Volumes managés vs externes
```sql
CREATE VOLUME main.raw.landing;                                   -- managé
CREATE EXTERNAL VOLUME main.raw.landing_ext
  LOCATION 'abfss://raw@monstockage.dfs.core.windows.net/landing'; -- externe
GRANT READ VOLUME  ON VOLUME main.raw.landing TO `analysts`;
GRANT WRITE VOLUME ON VOLUME main.raw.landing TO `ingest_sp`;
DROP VOLUME IF EXISTS main.raw.landing;
```
| | Volume managé | Volume externe |
|---|---|---|
| Stockage | Dans le managed storage du schema | Chemin cloud existant (pas de copie) |
| Création | `USE CATALOG` + `USE SCHEMA` + `CREATE VOLUME` | idem + `CREATE EXTERNAL VOLUME` sur l'external location |
| `DROP` | Fichiers **marqués pour suppression** ; récupérables **7 jours** par défaut (`UNDROP VOLUME`) | **Fichiers conservés** |
| Accès | Toujours via UC | UC, mais un outil externe peut lire par URI directe (non gouverné par UC) |
| Cas d'usage | Défaut pour les workloads 100 % Databricks | Fichiers partagés avec des systèmes hors Databricks |
| Supprimer | Propriétaire ou `MANAGE` | idem |

- Chemin : `/Volumes/<catalog>/<schema>/<volume>/<chemin>` (préfixe `dbfs:/` optionnel avec Spark).
- **On ne peut pas enregistrer les fichiers d'un volume comme table UC** : les volumes servent à l'accès par chemin.
- Compute : UC, DBR **13.3 LTS+** ou SQL warehouse.
- `%sh mv` ne marche pas entre volumes : utiliser `dbutils.fs.mv` ou `%sh cp`.
- `UNDROP VOLUME` / `SHOW VOLUMES DROPPED` : compute requis récent (DBR 19+ ou Databricks SQL selon la doc ALTER SCHEMA, à vérifier).

## Lien avec Predictive Optimization
- Exécute automatiquement `OPTIMIZE`, `VACUUM`, `ANALYZE` (et choisit les clés du liquid clustering automatique) **sur les tables managées UC uniquement** (Delta et Iceberg). Pas sur les tables externes.
- Activée par défaut ; les tables héritent du réglage du compte, du catalog puis du schema.
- Prérequis : plan Premium, région supportée, SQL warehouse ou DBR 12.2 LTS+.
- Joue un rôle dans la conversion : elle supprime automatiquement les données externes conservées après 14 jours.
```sql
ALTER CATALOG main ENABLE PREDICTIVE OPTIMIZATION;
ALTER SCHEMA  main.tmp DISABLE PREDICTIVE OPTIMIZATION;
ALTER SCHEMA  main.tmp INHERIT PREDICTIVE OPTIMIZATION;
SELECT * FROM system.storage.predictive_optimization_operations_history;
```

## Tableaux de comparaison / de décision
| Critère | Managée | Externe |
|---|---|---|
| Emplacement | Managed storage (schema → catalog → metastore) | `LOCATION` explicite sous une external location |
| Formats | Delta, Iceberg | Delta, CSV, JSON, Avro, Parquet, ORC, Text |
| `DROP` | Données supprimées après la période de récupération | Fichiers conservés |
| `UNDROP` | Oui (7 jours par défaut) | Oui (+ `CREATE EXTERNAL TABLE`) |
| Optimisation automatique | Oui | Non |
| Accès par chemin | Non | Oui |
| Recommandation | **Par défaut** | Données existantes, formats non Delta, lecture directe par des outils externes |

| Situation | Choix |
|---|---|
| Nouvelle table silver/gold lue seulement dans Databricks | Managée |
| Fichiers Parquet déjà en place lus aussi par un Spark externe par chemin | Externe |
| Données JSON/Avro à enregistrer telles quelles | Externe (managée = Delta/Iceberg) |
| Migration depuis Hive metastore avec des tables externes | Externe d'abord, puis `SET MANAGED` |
| Fichiers PDF/images à lire depuis des notebooks | Volume managé |
| Dépôt de fichiers par un outil tiers hors Databricks | Volume externe |

| Commande | Fenêtre | Compute |
|---|---|---|
| `UNDROP TABLE` | 7 jours par défaut (0 h ou 7–30 j) | DBR 12.2 LTS+ / DBSQL |
| `SET MANAGED` | — | DBR 17.3 LTS+ / serverless |
| `UNSET MANAGED` | 14 jours après la conversion | DBR 17.3 LTS+ / serverless |
| Données managées après rollback | supprimées 7 jours après | — |

## Pièges d'examen
- Croire que `DROP` d'une table externe supprime les fichiers : non, seules les métadonnées partent.
- Croire qu'un `DROP` de table managée est définitif : `UNDROP` pendant 7 jours par défaut.
- Utiliser `RESTORE` pour une table supprimée : `RESTORE` exige que la table existe ; la bonne réponse est `UNDROP`.
- Recréer une table avec `LOCATION` vers l'ancien chemin managé : l'accès par chemin au stockage managé n'est pas supporté.
- Annuler une conversion avec `RESTORE` ou un `SET EXTERNAL` inventé : c'est `UNSET MANAGED`, dans les 14 jours.
- Rollback demandé après 20 jours : `UNSET MANAGED` n'est plus possible → recréer une table externe (CTAS + `LOCATION`).
- Oublier que les streams échouent après `SET MANAGED` : il faut les redémarrer.
- Tenter `SET MANAGED` sur une table Parquet ou CSV externe : Delta seulement.
- Tenter `SET MANAGED` sur un cluster DBR 15.4 : il faut 17.3 LTS+ ou serverless.
- Enregistrer les fichiers d'un volume comme table : impossible.
- Créer une table externe avec seulement `CREATE TABLE` sur le schema : il manque `CREATE EXTERNAL TABLE` sur l'external location.
- Penser que Predictive Optimization s'applique aux tables externes : managées seulement.

## Questions flash
1. Que reste-t-il après `DROP TABLE` sur une table externe ?
<details><summary>Réponse</summary>

Les fichiers de données dans l'emplacement externe ; seules les métadonnées UC sont supprimées.
</details>

2. Durée par défaut de récupération d'une table managée supprimée, et valeurs possibles ?
<details><summary>Réponse</summary>

7 jours ; réglable à 0 heure (désactivé) ou entre 7 et 30 jours, au niveau catalog ou schema.
</details>

3. Comment récupérer une table supprimée quand une autre table porte déjà ce nom ?
<details><summary>Réponse</summary>

Renommer la table existante, ou `SHOW TABLES DROPPED` puis `UNDROP TABLE WITH ID '<id>'`.
</details>

4. Quelles contraintes ne sont pas restaurées par `UNDROP` ?
<details><summary>Réponse</summary>

Les contraintes primary key et foreign key.
</details>

5. Compute et format requis pour `SET MANAGED` ?
<details><summary>Réponse</summary>

DBR 17.3 LTS+ ou serverless ; table Delta.
</details>

6. Combien de temps les fichiers externes sont-ils gardés après `SET MANAGED`, et pourquoi ?
<details><summary>Réponse</summary>

14 jours, pour permettre le rollback avec `UNSET MANAGED`.
</details>

7. Après `UNSET MANAGED`, que deviennent les écritures faites depuis la conversion ?
<details><summary>Réponse</summary>

Elles sont conservées ; les données de l'emplacement managé sont supprimées 7 jours après le rollback.
</details>

8. Quelle commande convertit une managée en externe ?
<details><summary>Réponse</summary>

Aucune : il faut recréer une table externe (`CREATE TABLE ... LOCATION ... AS SELECT`) puis basculer les consommateurs.
</details>

9. Quels privilèges pour créer un volume externe ?
<details><summary>Réponse</summary>

`USE CATALOG`, `USE SCHEMA`, `CREATE VOLUME` sur le schema, et `CREATE EXTERNAL VOLUME` sur l'external location.
</details>

10. Quels formats une table externe UC accepte-t-elle ?
<details><summary>Réponse</summary>

Delta, CSV, JSON, Avro, Parquet, ORC, Text.
</details>

## Sources
- https://docs.databricks.com/aws/en/tables/managed
- https://docs.databricks.com/aws/en/tables/external
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-undrop-table
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-alter-schema
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-alter-table
- https://docs.databricks.com/aws/en/tables/convert-external-managed
- https://docs.databricks.com/aws/en/tables/convert-to-managed-rollback
- https://docs.databricks.com/aws/en/volumes/managed-vs-external
- https://docs.databricks.com/aws/en/volumes/utility-commands
- https://docs.databricks.com/aws/en/optimizations/predictive-optimization
- https://docs.databricks.com/aws/en/connect/unity-catalog/cloud-storage/managed-storage
