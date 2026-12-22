# 4. Nettoyage, transformation et qualité — part de 30–35 %
> DP-750 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-04)

Ce topic couvre deux blocs de *Prepare and process data* (30–35 % de l'examen, partagés avec le topic 03) : **Cleanse, transform, and load data into Unity Catalog** et **Implement and manage data quality constraints in Unity Catalog**. Une bonne partie a déjà été vue en DE Associate et DE Pro. Ce qui est nouveau ici : le profilage, le choix des types, les contrôles de cardinalité, le schema drift de bout en bout, la dénormalisation, et l'angle Azure (Data Factory, Purview).

## Le principe
- **En une phrase :** on **mesure** la donnée (profil), on la **corrige** (types, doublons, manquants), on la **transforme** (filtrer, joindre, pivoter, dénormaliser), on la **charge** (merge, insert, append), et des **règles** placées au bon endroit décident de ce qui passe.
- **L'image à retenir :** le **garage**. Le profil est le **diagnostic** (on mesure avant de toucher). Le nettoyage est la **réparation**. Les transformations sont le **montage** des pièces. Le chargement est la **livraison** au client. Les contraintes `CHECK` et `NOT NULL` sont le **contrôle technique** : un seul défaut et toute la voiture est refusée. Les expectations sont le **mécanicien** qui note le défaut (warn), retire la pièce (drop) ou arrête la chaîne (fail). Les clés primaires sont l'**étiquette** sur la pièce : elles informent, elles ne vérifient rien.
- **La question à se poser à l'examen :** « La règle porte-t-elle sur **une ligne** (NULL, plage, format, type) ou sur **plusieurs lignes** (unicité, orphelins, comptage) ? Et que doit-il arriver à une ligne fautive : la garder, l'écarter, ou tout arrêter ? » La réponse donne l'outil.

### Arbre de décision
| L'énoncé dit… | Réponse (pourquoi) |
|---|---|
| Statistiques et histogrammes rapides d'un DataFrame dans un notebook | `display(df)` → **+ > Data Profile**, ou `dbutils.data.summarize(df)` (profil intégré, DBR 9.1 LTS+) |
| Distincts et fréquences **exacts** avec `summarize` | `precise=True` (DBR 10.4 LTS+ ; le défaut est approché, ~5 % sur les distincts) |
| Historiser un profil chaque jour et alerter dessus | Requête SQL d'agrégats planifiée qui écrit dans une table (`summarize` ne renvoie rien) |
| Montant financier | `DECIMAL(p,s)` (exact ; `DOUBLE` est approché) |
| Colonne `INT` qui va déborder, sans réécrire la table | **Type widening** (`delta.enableTypeWidening`) puis `ALTER COLUMN ... TYPE BIGINT` |
| Valeurs présentes mais non convertibles | `c IS NOT NULL AND try_cast(c AS T) IS NULL` |
| Garder la version la plus récente de chaque clé | `QUALIFY row_number() OVER (PARTITION BY k ORDER BY ts DESC, départage) = 1` |
| Rejeter **tout le lot** si une règle de ligne est violée, table Delta | `CHECK` / `NOT NULL` (la transaction entière échoue) |
| Écarter seulement les lignes invalides, le pipeline continue | Expectation `ON VIOLATION DROP ROW` / `@dp.expect_or_drop` |
| Garantir l'unicité d'une clé | Requête `GROUP BY ... HAVING count(*) > 1` ou MV de validation + `expect_or_fail` (une `PRIMARY KEY` n'empêche rien) |
| Faits dont la dimension n'existe pas | `LEFT ANTI JOIN` (jamais `NOT IN` avec des NULL) |
| Une colonne en plus dans la source d'un `MERGE`, à ajouter à la cible | `MERGE WITH SCHEMA EVOLUTION` (DBR 15.4 LTS+) |
| Nouvelles colonnes dans les fichiers, l'ingestion doit continuer | Auto Loader `addNewColumns` + `mergeSchema` + job avec retries ; `rescue` pour ne jamais échouer |
| Rapport « un trimestre par colonne » | `PIVOT` (en retirant les colonnes en trop de l'entrée) |
| Fichier avec une colonne par mois à normaliser | `UNPIVOT` (`INCLUDE NULLS` si les vides comptent) |
| Rechargement quotidien rejouable sans doublons | `MERGE` sur la clé, ou `REPLACE WHERE` sur la plage ; jamais un simple `INSERT INTO` |

## Fiches détaillées par sujet
- [Profilage des données](04-transformation-qualite/01-profilage.md) — Data Profile du notebook, `dbutils.data.summarize` et `precise`, profil SQL (`count_if`, `histogram_numeric`, `approx_top_k`, `skewness`), `ANALYZE TABLE`, data profiling, Purview
- [Types de colonnes et contrôles de type](04-transformation-qualite/02-types-donnees.md) — catalogue des types, choix selon l'exigence, `TIMESTAMP` / `TIMESTAMP_NTZ` / `TIME`, collations, `try_cast` et `typeof`, type widening
- [Contrôles de validation](04-transformation-qualite/03-controles-validation.md) — nullabilité, manquants déguisés et imputation, doublons, trois sens de la cardinalité, orphelins, plages, `CHECK`, PK/FK/UNIQUE et `RELY`, Assert d'ADF
- [Schema enforcement et schema drift](04-transformation-qualite/04-schema-drift.md) — règles d'enforcement, quatre maillons du drift, tables Delta, streaming tables, MV, vues, stratégie par couche, schema drift dans ADF
- [Dénormaliser, pivoter, dépivoter](04-transformation-qualite/05-denormalisation-pivot.md) — table large, imbrication `ARRAY<STRUCT>`, aplatissement, `PIVOT` et son groupement implicite, `UNPIVOT` et les NULL

## Déjà vu dans DE Associate, DE Pro ou AZ-104
| Objectif du programme | Où réviser | Ce qui change pour la DP-750 |
|---|---|---|
| Profile data to generate summary statistics… | [Dédoublonnage et agrégats](../../01-databricks-de-associate/topics/03-transformation-modeling/04-dedup-et-agregats.md) (§ 7, `describe` / `summary`) | Outils du notebook, profil SQL stockable, interprétation : [fiche 01](04-transformation-qualite/01-profilage.md) |
| Choose appropriate column data types | [Bronze vers Silver](../../01-databricks-de-associate/topics/03-transformation-modeling/01-bronze-vers-silver.md) (§ 3, `cast`, ANSI, dates) | Choix selon l'exigence, collations, type widening : [fiche 02](04-transformation-qualite/02-types-donnees.md) |
| Identify and resolve duplicate, missing, and null values | [Bronze vers Silver](../../01-databricks-de-associate/topics/03-transformation-modeling/01-bronze-vers-silver.md) (§ 2) ; [Dédoublonnage et agrégats](../../01-databricks-de-associate/topics/03-transformation-modeling/04-dedup-et-agregats.md) (§ 1 à 3) | Identifier avant de résoudre, manquants déguisés, imputation tracée : [fiche 03](04-transformation-qualite/03-controles-validation.md) |
| Transform data, including filtering, grouping, and aggregating | [Colonnes et lignes](../../01-databricks-de-associate/topics/03-transformation-modeling/03-colonnes-et-lignes.md) ; [Agrégations avancées](../../02-databricks-de-professional/topics/03-data-manipulation/03-agregations.md) ; [Fonctions de fenêtre](../../02-databricks-de-professional/topics/03-data-manipulation/01-fenetres.md) | Rien de neuf : vocabulaire SQL et PySpark, `GROUP BY ALL`, `HAVING`, `QUALIFY` |
| Transform data by using join, union, intersect, and except operators | [Jointures et unions](../../01-databricks-de-associate/topics/03-transformation-modeling/02-combiner-jointures-unions.md) ; [Jointures avancées](../../02-databricks-de-professional/topics/03-data-manipulation/02-jointures.md) | Scénarios de réconciliation (présents ici, absents là) |
| Transform data by denormalizing, pivoting, and unpivoting data | [Modèle en étoile](../../02-databricks-de-professional/topics/09-data-modeling/05-etoile.md) ; [Agrégations avancées](../../02-databricks-de-professional/topics/03-data-manipulation/03-agregations.md) (PIVOT) | Table large vs imbrication, pièges `PIVOT` / `UNPIVOT` : [fiche 05](04-transformation-qualite/05-denormalisation-pivot.md) |
| Load data by using merge, insert, and append operations | [Bronze vers Silver](../../01-databricks-de-associate/topics/03-transformation-modeling/01-bronze-vers-silver.md) (§ 4) ; [Streaming avec état](../../02-databricks-de-professional/topics/01-code-python-sql/09-streaming-etat.md) (`foreachBatch` + `MERGE`) ; [Écritures](../../02-databricks-de-professional/topics/05-cost-performance/03-ecritures.md) (deletion vectors) | Choisir la méthode selon l'idempotence et le volume |
| Implement validation checks (nullability, cardinality, range) | [Qualité des données](../../01-databricks-de-associate/topics/03-transformation-modeling/07-qualite-des-donnees.md) | Cardinalité, orphelins, `RELY`, Assert d'ADF : [fiche 03](04-transformation-qualite/03-controles-validation.md) |
| Implement data type checks | [Auto Loader](../../01-databricks-de-associate/topics/02-ingestion-loading/03-auto-loader.md) (`_rescued_data`, schema hints) | `try_cast`, `typeof`, contrat de schéma en test : [fiche 02](04-transformation-qualite/02-types-donnees.md) |
| Implement schema enforcement and manage schema drift | [Delta Lake](../../01-databricks-de-associate/topics/01-platform/02-delta-lake.md) (schéma) ; [Auto Loader](../../01-databricks-de-associate/topics/02-ingestion-loading/03-auto-loader.md) (modes d'évolution) | Vue de bout en bout, ST, MV, vues, ADF : [fiche 04](04-transformation-qualite/04-schema-drift.md) |
| Manage data quality with pipeline expectations | [Qualité des données](../../01-databricks-de-associate/topics/03-transformation-modeling/07-qualite-des-donnees.md) ; [Expectations](../../02-databricks-de-professional/topics/03-data-manipulation/06-expectations.md) ; [Event log](../../02-databricks-de-professional/topics/04-monitoring-alerting/03-event-log.md) | Rien de neuf côté syntaxe : savoir choisir warn, drop ou fail, et lire les métriques |

## Ce qu'il faut maîtriser

### 1. Profiler les données
- **Notebook** : `display(df)` puis **+ > Data Profile** (DBR 9.1 LTS+) : statistiques des colonnes numériques, chaînes et dates, histogrammes. `dbutils.data.summarize(df)` (Public Preview) fait la même chose en code, sur **tout** le DataFrame.
- `precise` (DBR 10.4 LTS+) : `False` par défaut, distincts ~5 % d'erreur en forte cardinalité, percentiles et histogrammes ≤ 0,01 % ; `True` : tout exact sauf histogrammes et percentiles (≤ 0,0001 %).
- `summarize` **affiche** et ne renvoie rien : pour stocker ou alerter, une requête d'agrégats.

```sql
SELECT count(*) AS n,
       count_if(amount IS NULL)                         AS n_null,
       approx_count_distinct(customer_id)               AS n_customers,
       min(amount), max(amount), avg(amount), median(amount),
       percentile_approx(amount, array(0.25, 0.75))     AS q1_q3,
       skewness(amount)                                 AS skew,
       histogram_numeric(amount, 10)                    AS histo,
       approx_top_k(status, 5)                          AS top_status
FROM main.bronze.orders;
```
- `ANALYZE TABLE t COMPUTE STATISTICS FOR ALL COLUMNS` puis `DESC EXTENDED t col` (`num_nulls`, `distinct_count`, `min`, `max`…) : statistiques pour l'**optimiseur**, lancées automatiquement par predictive optimization sur les tables managées UC.
- Suivi dans le temps : **data profiling** (métriques de profil et de dérive) ; fraîcheur et complétude : **anomaly detection** au niveau du schéma.
- Détail : [fiche 01](04-transformation-qualite/01-profilage.md).

### 2. Choisir les types de colonnes
| Exigence | Type |
|---|---|
| Argent | `DECIMAL(p,s)` (p ≤ 38, défaut `DECIMAL(10,0)`) |
| Identifiant de gros volume, `IDENTITY` | `BIGINT` |
| Code à zéros initiaux, téléphone | `STRING` |
| Instant d'un événement | `TIMESTAMP` (fuseau de session) |
| Heure locale saisie, sans conversion | `TIMESTAMP_NTZ` |
| Heure du jour seule | `TIME` (**Beta**, DBR 18 LTS+) |
| JSON qui évolue | `VARIANT` |
| Comparaison insensible à la casse | `STRING COLLATE UTF8_LCASE` (DBR 16.1+) |

- Type widening (DBR 15.4 LTS+) : `BYTE`→`SHORT`→`INT`→`BIGINT`→`DECIMAL`, `FLOAT`→`DOUBLE`, `DECIMAL` plus large, `DATE`→`TIMESTAMP_NTZ`. Jamais de rétrécissement ni `STRING`→`INT` (réécriture `overwriteSchema`). Détail : [fiche 02](04-transformation-qualite/02-types-donnees.md).

### 3. Doublons, valeurs manquantes et NULL
- **Identifier d'abord** : `GROUP BY k HAVING count(*) > 1`, `count_if(c IS NULL)`, manquants déguisés (`''`, `'N/A'`, `0`, `1900-01-01`).
- **Résoudre ensuite** :

| Problème | Solution |
|---|---|
| Lignes identiques | `DISTINCT` / `dropDuplicates()` |
| Plusieurs versions d'une clé | `row_number()` + départage déterministe, `QUALIFY ... = 1` |
| Doublons en streaming | `withWatermark` + `dropDuplicatesWithinWatermark` |
| Clé absente | Filtrer, quarantaine, expectation `DROP ROW` |
| Attribut absent | `coalesce(c, 'UNKNOWN')`, `fillna({...})` |
| Mesure absente pour l'analyse | Imputation (médiane du segment) **+ colonne indicatrice** |
| Chaîne vide | `nullif(trim(c), '')` |

- Détail : [fiche 03](04-transformation-qualite/03-controles-validation.md) ; fonctions : [Bronze vers Silver](../../01-databricks-de-associate/topics/03-transformation-modeling/01-bronze-vers-silver.md) et [Dédoublonnage et agrégats](../../01-databricks-de-associate/topics/03-transformation-modeling/04-dedup-et-agregats.md).

### 4. Transformer : filtrer, grouper, agréger
```sql
SELECT country, status, count(*) AS n, sum(amount) AS revenue,
       sum(amount) FILTER (WHERE channel = 'web') AS web_revenue
FROM main.silver.orders
WHERE order_date >= '2027-01-01'          -- WHERE filtre AVANT l'agrégat
GROUP BY ALL
HAVING count(*) > 10;                      -- HAVING filtre APRÈS
```
- `WHERE` avant, `HAVING` après, `QUALIFY` après une fonction de fenêtre. `count(col)` ignore les NULL, `avg` divise par les non-NULL.
- `GROUP BY ROLLUP` / `CUBE` / `GROUPING SETS` pour les sous-totaux ; voir [Agrégations avancées](../../02-databricks-de-professional/topics/03-data-manipulation/03-agregations.md).

### 5. Combiner : join, union, intersect, except
| Besoin | SQL | PySpark |
|---|---|---|
| Enrichir avec une dimension | `LEFT JOIN` | `join(how="left")` |
| Lignes présentes ici et absentes là (sur une clé) | `LEFT ANTI JOIN` / `NOT EXISTS` | `join(how="left_anti")` |
| Lignes présentes des deux côtés (sur une clé) | `LEFT SEMI JOIN` | `join(how="left_semi")` |
| Empiler deux lots de même schéma | `UNION ALL` (garde les doublons) | `union` (par position), `unionByName` (par nom) |
| Empiler sans doublons | `UNION` (DISTINCT par défaut) | `union(...).distinct()` |
| Lignes **identiques** présentes dans les deux | `INTERSECT` (distinct) / `INTERSECT ALL` | `intersect` / `intersectAll` |
| Lignes **identiques** de A absentes de B | `EXCEPT` = `MINUS` (distinct) / `EXCEPT ALL` | `subtract` / `exceptAll` |

- `UNION`, `INTERSECT`, `EXCEPT` comparent des lignes **entières**, par **position** ; une jointure semi/anti compare **une clé**. Réconcilier deux extractions de même schéma : `EXCEPT` dans les deux sens.
- `union` PySpark aligne par **position** : `unionByName(..., allowMissingColumns=True)` si les colonnes diffèrent. Détail : [Jointures et unions](../../01-databricks-de-associate/topics/03-transformation-modeling/02-combiner-jointures-unions.md).

### 6. Dénormaliser, pivoter, dépivoter
- Dénormaliser : table **large** pré-jointe (MV), ou **imbrication** `collect_list(named_struct(...))`. Aplatir : `s.*`, `explode_outer`, `inline`.
- `PIVOT` : groupement **implicite** par les colonnes non citées, valeurs **littérales** ; `UNPIVOT` (DBR 12.2 LTS+) : `EXCLUDE NULLS` par défaut.

```sql
SELECT year, q1, q2, q3, q4
FROM (SELECT year, quarter, sales FROM sales)        -- retirer les colonnes en trop
PIVOT (sum(sales) FOR quarter IN (1 AS q1, 2 AS q2, 3 AS q3, 4 AS q4));

SELECT * FROM sales_wide
UNPIVOT INCLUDE NULLS (sales FOR quarter IN (q1, q2, q3, q4));
```
- Détail : [fiche 05](04-transformation-qualite/05-denormalisation-pivot.md).

### 7. Charger : merge, insert, append
| Méthode | Effet | Rejouable sans doublons ? |
|---|---|---|
| `INSERT INTO` / `mode("append")` | Ajoute | **Non** |
| `INSERT OVERWRITE` / `mode("overwrite")` | Remplace toute la table (schéma conservé) | Oui |
| `INSERT INTO ... REPLACE WHERE` / `replaceWhere` | Remplace une plage (un jour, un mois) | Oui, sur la plage |
| `CREATE OR REPLACE TABLE ... AS` | Remplace données et schéma, atomique, historique gardé | Oui |
| `MERGE INTO` | Upsert : `UPDATE`, `INSERT`, `DELETE`, `WHEN NOT MATCHED BY SOURCE` | Oui si la mise à jour **écrase** |
| `foreachBatch` + `MERGE` | Upsert en streaming | Oui (MERGE qui écrase) |

```sql
MERGE INTO main.silver.customers t
USING (SELECT * FROM main.bronze.customers_updates
       QUALIFY row_number() OVER (PARTITION BY customer_id ORDER BY updated_at DESC) = 1) s
ON t.customer_id = s.customer_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
```
- Une ligne source par ligne cible, sinon `DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE` : dédoublonner la source. `saveAsTable` en append associe **par nom**, `insertInto` **par position**.
- Détail : [Bronze vers Silver](../../01-databricks-de-associate/topics/03-transformation-modeling/01-bronze-vers-silver.md) (§ 4). Les SCD et le CDC (`AUTO CDC`) sont dans le topic 03.

### 8. Contrôles de validation et de type
| Mécanisme | Portée | Violation |
|---|---|---|
| `NOT NULL`, `CHECK` | Table Delta | **Toute la transaction échoue** ; lignes existantes vérifiées à l'ajout |
| `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE` | Table Delta UC | **Rien** (informatives) ; `RELY` = optimisations |
| Expectation | ST, MV, vue temporaire de pipeline | warn / drop / fail |
| MV de validation + `expect_or_fail` | Pipeline | Contrôles entre lignes (unicité, comptages) |
| `assert` dans une tâche de job | Notebook | Échec de la tâche |

```sql
ALTER TABLE main.silver.orders ADD CONSTRAINT amount_range CHECK (amount BETWEEN 0 AND 100000);
ALTER TABLE main.silver.orders ALTER COLUMN order_id SET NOT NULL;
ALTER TABLE main.gold.dim_customer ADD CONSTRAINT pk_cust PRIMARY KEY (customer_sk) RELY;
-- Contrôle de type : valeurs présentes mais non convertibles
SELECT * FROM main.bronze.orders WHERE amount_raw IS NOT NULL AND try_cast(amount_raw AS DECIMAL(18,2)) IS NULL;
```
- `CHECK` : fonctions déterministes, **ni agrégat, ni fenêtre, ni UDF** → l'unicité passe par une requête ou une MV de validation.
- PK/FK GA en DBR 15.2 ; `UNIQUE` en Public Preview (DBR 18.2+). `RELY` exige un warehouse pro ou serverless, ou du compute serverless ; une clé fausse donne des résultats faux.
- Détail : [fiche 03](04-transformation-qualite/03-controles-validation.md) et [fiche 02](04-transformation-qualite/02-types-donnees.md).

### 9. Schema enforcement et schema drift
- **Enforcement** (tables Delta seulement) : colonne inconnue refusée, type castable sans risque accepté ; en `MERGE ... INSERT *`, les colonnes en trop de la source sont ignorées, une colonne cible absente de la source fait échouer.
- **Évolution** par opération : `mergeSchema`, `MERGE WITH SCHEMA EVOLUTION` (DBR 15.4 LTS+), `INSERT WITH SCHEMA EVOLUTION` (DBR 18.1+) ; `autoMerge` de session = legacy. Renommer / supprimer : column mapping. Élargir : type widening. Le reste : `overwriteSchema`.
- **Drift** : chaque maillon se règle à part (Auto Loader, parseur, Structured Streaming, table). Streaming table : évolution par fusion par défaut, changement de type incompatible = full refresh. MV : recalcul complet. Vue : `WITH SCHEMA EVOLUTION` pour suivre.
- Tout changement de schéma **arrête les streams** qui lisent la table.
- Détail : [fiche 04](04-transformation-qualite/04-schema-drift.md).

### 10. Expectations des pipelines
| Action | SQL | Python | Ligne invalide | Métriques |
|---|---|---|---|---|
| warn (défaut) | `CONSTRAINT c EXPECT (cond)` | `@dp.expect` | Écrite | Oui |
| drop | `... ON VIOLATION DROP ROW` | `@dp.expect_or_drop` | Supprimée | Oui |
| fail | `... ON VIOLATION FAIL UPDATE` | `@dp.expect_or_fail` | Update en échec, rollback | **Non** |

- Groupes de règles : `expect_all`, `expect_all_or_drop`, `expect_all_or_fail` (**Python seulement**). Pas d'UDF, d'appel externe ni de sous-requête vers une autre table.
- Supportées sur streaming tables, materialized views et vues temporaires (y compris ST et MV créées en Databricks SQL) ; pas sur les sinks, `AUTO CDC FROM SNAPSHOT`, ni les cibles de flows `REPLACE WHERE`.
- Triggered : seul le flow fautif échoue. Continuous : le flow et ses dépendants s'arrêtent.
- Quarantaine : `expect_all` (warn) + flag `is_quarantined` + deux vues. Métriques : onglet *Data quality* du pipeline ou event log (`flow_progress`).
- Détail : [Expectations](../../02-databricks-de-professional/topics/03-data-manipulation/06-expectations.md) (DE Pro) et [Qualité des données](../../01-databricks-de-associate/topics/03-transformation-modeling/07-qualite-des-donnees.md) (DE Associate).

### 11. L'angle Microsoft : Data Factory et Purview
| Besoin | Azure Data Factory / Purview | Azure Databricks (réponse attendue quand la donnée est dans UC) |
|---|---|---|
| Règle par ligne | Assert *Expect true* | `CHECK`, expectation |
| Unicité | Assert *Expect unique* | Requête `GROUP BY ... HAVING`, MV de validation |
| Existence dans un autre flux | Assert *Expect exists* | `LEFT ANTI JOIN` |
| Colonnes nouvelles en source | *Allow schema drift* (colonnes en `string` par défaut) | Auto Loader, `mergeSchema` |
| Profil et règles de qualité gouvernés | Purview Unified Catalog (gouvernance en **retrait**, maintenance jusqu'au 12/11/2027) | Data Profile, profil SQL, data profiling |

- Règle de l'examen : **ADF orchestre et copie, Databricks transforme et valide**. On ne duplique pas les règles de qualité dans deux outils.

## Mind map
```mermaid
mindmap
  root((Nettoyage et qualité))
    Profilage
      Data Profile du notebook
      summarize et precise
      Profil SQL stockable
    Types
      DECIMAL pour l'argent
      TIMESTAMP ou NTZ
      Collations
      Type widening
    Nettoyage
      Doublons et row_number
      Manquants déguisés
      Imputation tracée
    Transformations
      Filtrer grouper agréger
      Jointures et ensembles
      Pivot et unpivot
      Dénormaliser
    Chargement
      MERGE idempotent
      REPLACE WHERE
      Append non rejouable
    Qualité
      CHECK et NOT NULL
      Clés informatives et RELY
      Expectations warn drop fail
      Schema drift
```

## Cheat codes
- **« Mesurer avant de réparer. »**
  Le profil (NULL, distincts, percentiles, top valeurs) dit quoi nettoyer ; sans lui, on corrige à l'aveugle.
- **« `summarize` montre, la requête garde. »**
  `dbutils.data.summarize` affiche un profil complet mais ne renvoie rien ; pour historiser ou alerter, une requête d'agrégats écrite dans une table.
- **« L'argent est décimal, le code est texte. »**
  `DECIMAL(p,s)` pour les montants, `STRING` pour tout identifiant qu'on ne calcule pas (zéros initiaux).
- **« Une ligne : CHECK ou expectation. Plusieurs lignes : requête ou MV. »**
  Un `CHECK` ne connaît pas les autres lignes : unicité, orphelins et comptages passent par une agrégation.
- **« CHECK refuse tout, DROP retire un, la PK ne fait rien. »**
  `CHECK` fait échouer la transaction, `DROP ROW` écarte la ligne, `PRIMARY KEY` est une étiquette.
- **« PIVOT groupe par tout ce que tu oublies. »**
  Toute colonne non citée devient une clé de groupement : retirer les colonnes en trop avant le pivot.
- **« UNPIVOT jette les vides. »**
  `EXCLUDE NULLS` par défaut ; `INCLUDE NULLS` pour garder les cellules vides.
- **« Bronze tolère, silver exige. »**
  Le drift est absorbé en bronze (`addNewColumns`, `_rescued_data`, `VARIANT`) ; le silver a un contrat de colonnes et de types, et évolue par décision.

### Chiffres à connaître
| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 30–35 % | Poids de *Prepare and process data*, partagé avec le topic 03 | Le plus gros domaine avec *Deploy and maintain* |
| DBR 9.1 LTS / 10.4 LTS | Data Profile du notebook / paramètre `precise` | Le profil d'abord, la précision ensuite |
| ~5 % | Erreur relative des distincts avec `summarize` par défaut | Comme le `rsd` 0,05 d'`approx_count_distinct` |
| 0,01 % / 0,0001 % | Erreur des histogrammes et percentiles : défaut / `precise=True` | Deux zéros de plus en mode précis |
| 10 000 lignes / 2 Mo | Troncature du résultat d'un `display` | Filtrer sur *Full dataset* pour tout voir |
| 38 / (10,0) | Précision maximale d'un `DECIMAL` / type par défaut | 38 chiffres, et zéro décimale si on oublie |
| DBR 15.4 LTS | Type widening ; `MERGE WITH SCHEMA EVOLUTION` en SQL | La LTS du schéma souple |
| DBR 18.1 | `INSERT WITH SCHEMA EVOLUTION` | Avant : `mergeSchema` en DataFrame |
| DBR 16.1 | Collations (`UTF8_LCASE`, `UNICODE_CI_AI`) | |
| DBR 15.2 / 18.2 | PK/FK GA / `UNIQUE` en Public Preview (et `VOID` dans Delta) | |
| DBR 12.2 LTS | `UNPIVOT` ; `WHEN NOT MATCHED BY SOURCE` | |
| DBR 15.3 | Clause `WITH SCHEMA ...` des vues | |
| 3 | Actions d'une expectation : warn, drop, fail | Seul fail n'a pas de métriques |
| 3 | Version minimale du protocole écrivain après l'ajout d'une contrainte | |
| 12/11/2027 | Fin de la maintenance des fonctions de gouvernance de Purview | Après l'examen, mais le signal est clair |

## Pièges d'examen
- **`dbutils.data.summarize` sur une très grosse table** : il analyse tout le DataFrame ; profiler un échantillon ou une partition.
- **`DOUBLE` pour des montants** : erreurs d'arrondi ; `DECIMAL(p,s)`. Et `DECIMAL` sans paramètre = `DECIMAL(10,0)`.
- **Type widening pour `STRING` → `INT`** : non supporté ; réécriture ou migration de colonne.
- **`PRIMARY KEY` pour empêcher les doublons** : informative, rien n'est bloqué ; contrôle d'unicité explicite.
- **`CHECK` pour l'unicité** : impossible, ni agrégat ni fenêtre dans un `CHECK`.
- **Croire qu'un `CHECK` rejette seulement la ligne fautive** : toute la transaction échoue. Pour écarter une ligne : expectation `DROP ROW` ou quarantaine.
- **Métriques d'une expectation `FAIL UPDATE`** : il n'y en a pas ; warn ou drop pour mesurer.
- **`expect_all` en SQL** : n'existe pas ; plusieurs `CONSTRAINT` séparées par des virgules.
- **`NOT IN` pour trouver des orphelins** alors que la sous-requête contient des NULL : résultat vide ; `LEFT ANTI JOIN`.
- **`UNION` pour empiler deux lots** dont on veut tous les doublons : `UNION` est DISTINCT ; `UNION ALL`.
- **`PIVOT` avec une colonne inutile dans l'entrée** : groupement implicite, lignes multipliées.
- **`INSERT INTO` pour un rechargement quotidien rejouable** : doublons au rejeu ; `MERGE` ou `REPLACE WHERE`.
- **`MERGE` avec une source non dédoublonnée** : erreur de correspondances multiples.
- **`INSERT WITH SCHEMA EVOLUTION` avant DBR 18.1**, ou `autoMerge` de session en production : `mergeSchema` par opération.

## Lab guidé
**Durée** : 90 min. **Environnement** : abonnement Azure, workspace **Azure Databricks Premium** rattaché à Unity Catalog, compute **serverless** (notebooks, jobs et pipelines) activé, et un catalogue où tu peux créer un schéma (noté `<catalog>` ; dans un workspace récent, le catalogue du workspace convient).

**Coût à surveiller** : le serverless est facturé en DBU pendant l'exécution. Le lab ne laisse rien tourner, à condition de supprimer le pipeline à la fin. Le lendemain, vérifier la consommation avec `SELECT sku_name, sum(usage_quantity) FROM system.billing.usage WHERE usage_date = current_date() - 1 GROUP BY 1;` (si tu as accès aux tables système), et dans **Cost Management** du portail Azure (groupe de ressources managé du workspace).

### A. Données sales (10 min)
1. Dans un notebook serverless (langage SQL), créer le schéma et un bronze volontairement sale :
```sql
CREATE SCHEMA IF NOT EXISTS <catalog>.dp750_lab04;
USE <catalog>.dp750_lab04;
CREATE OR REPLACE TABLE orders_bronze AS
SELECT CAST(id % 9000 AS STRING)                                       AS order_id,     -- doublons de clé
       CASE WHEN id % 25 = 0 THEN NULL ELSE CAST(id % 500 AS STRING) END AS customer_id,
       CASE WHEN id % 40 = 0 THEN 'N/A'
            WHEN id % 41 = 0 THEN '-5'
            ELSE CAST(round(rand() * 900, 2) AS STRING) END              AS amount_raw,
       element_at(array('NEW', 'PAID', 'paid ', 'REFUNDED'), CAST(id % 4 AS INT) + 1) AS status,
       timestampadd(MINUTE, CAST(id AS INT), TIMESTAMP'2027-07-01 00:00:00') AS ingest_ts
FROM range(10000);
CREATE OR REPLACE TABLE customers AS SELECT CAST(id AS STRING) AS customer_id, concat('C', id) AS name FROM range(450);
```

### B. Profiler (15 min)
2. Dans une cellule Python : `df = spark.table("<catalog>.dp750_lab04.orders_bronze"); display(df)`, puis **+ > Data Profile**. 👉 **Attendu** : `customer_id` ~4 % de manquants, `status` à 4 valeurs dont `paid ` (espace final).
3. `dbutils.data.summarize(df)` puis `dbutils.data.summarize(df, precise=True)`. Lire l'infobulle en haut du résultat (mode de calcul).
4. Lancer la requête « profil SQL » de la section 1 en remplaçant `amount` par `try_cast(amount_raw AS DECIMAL(18,2))`. 👉 **Attendu** : un minimum négatif (−5) et des valeurs non convertibles (`N/A`).
5. `ANALYZE TABLE orders_bronze COMPUTE STATISTICS FOR ALL COLUMNS; DESC EXTENDED orders_bronze customer_id;` 👉 **Attendu** : `num_nulls` ≈ 400.

### C. Types, doublons et manquants (15 min)
6. Repérer les anomalies de type :
```sql
SELECT count_if(amount_raw IS NOT NULL AND try_cast(amount_raw AS DECIMAL(18,2)) IS NULL) AS bad_amount,
       count(*) - count(DISTINCT order_id) AS duplicate_rows
FROM orders_bronze;
```
7. Construire le silver typé, dédoublonné, avec des manquants traités :
```sql
CREATE OR REPLACE TABLE orders_silver (
  order_id BIGINT NOT NULL, customer_id STRING, amount DECIMAL(18,2),
  status STRING COLLATE UTF8_LCASE, ingest_ts TIMESTAMP, amount_missing BOOLEAN);
INSERT INTO orders_silver
SELECT CAST(order_id AS BIGINT), coalesce(customer_id, 'UNKNOWN'),
       try_cast(nullif(amount_raw, 'N/A') AS DECIMAL(18,2)),
       trim(status), ingest_ts, try_cast(nullif(amount_raw, 'N/A') AS DECIMAL(18,2)) IS NULL
FROM orders_bronze
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY ingest_ts DESC) = 1;
SELECT status, count(*) FROM orders_silver GROUP BY ALL;
```
   👉 **Attendu** : 9 000 lignes ; `PAID` et `paid` sont regroupés par la collation `UTF8_LCASE`.

### D. Contrôles de validation (15 min)
8. Orphelins et unicité :
```sql
SELECT count(*) AS orphans FROM orders_silver o LEFT ANTI JOIN customers c ON o.customer_id = c.customer_id;
SELECT order_id, count(*) FROM orders_silver GROUP BY order_id HAVING count(*) > 1;   -- 0 ligne
```
9. Contrainte de plage : `ALTER TABLE orders_silver ADD CONSTRAINT amount_pos CHECK (amount IS NULL OR amount >= 0);` 👉 **Attendu** : **échec**, des montants à −5 existent déjà. Corriger (`UPDATE orders_silver SET amount = NULL, amount_missing = true WHERE amount < 0;`), relancer l'`ALTER`, puis tenter `INSERT INTO orders_silver VALUES (99999, 'X', -1, 'NEW', current_timestamp(), false);` 👉 **Attendu** : violation, **aucune** ligne écrite.
10. Clé informative : `ALTER TABLE orders_silver ADD CONSTRAINT pk_orders PRIMARY KEY (order_id) RELY;` puis `INSERT INTO orders_silver SELECT * FROM orders_silver WHERE order_id = 1;` 👉 **Attendu** : l'insertion **réussit** (la PK n'est pas appliquée) et le contrôle d'unicité de l'étape 8 renvoie maintenant une ligne. Revenir en arrière : `RESTORE TABLE orders_silver TO VERSION AS OF <version précédente>` (voir `DESCRIBE HISTORY orders_silver`).

### E. Chargement et schema drift (15 min)
11. Source de mise à jour avec une colonne nouvelle :
```sql
CREATE OR REPLACE TABLE orders_updates AS
SELECT order_id, customer_id, amount + 1 AS amount, status, current_timestamp() AS ingest_ts,
       false AS amount_missing, 'web' AS channel
FROM orders_silver WHERE order_id < 100;
MERGE INTO orders_silver t USING orders_updates s ON t.order_id = s.order_id
WHEN MATCHED THEN UPDATE SET *;                         -- channel ignoré, schéma inchangé
MERGE WITH SCHEMA EVOLUTION INTO orders_silver t USING orders_updates s ON t.order_id = s.order_id
WHEN MATCHED THEN UPDATE SET *;                         -- channel ajouté
DESCRIBE orders_silver;
```
12. Type widening : `CREATE OR REPLACE TABLE counters (n INT) TBLPROPERTIES ('delta.enableTypeWidening' = 'true');`, `INSERT INTO counters VALUES (1);`, puis `ALTER TABLE counters ALTER COLUMN n TYPE BIGINT;` 👉 **Attendu** : succès sans réécriture des fichiers ; `DESCRIBE counters` affiche `bigint`. Essayer ensuite `ALTER TABLE counters ALTER COLUMN n TYPE STRING;` 👉 **Attendu** : échec, ce n'est pas un élargissement supporté.

### F. Expectations et pivot (15 min)
13. **Jobs & Pipelines → ETL pipeline**, catalogue `<catalog>`, schéma `dp750_lab04`, serverless, un fichier SQL :
```sql
CREATE OR REFRESH STREAMING TABLE orders_checked (
  CONSTRAINT has_customer EXPECT (customer_id IS NOT NULL) ON VIOLATION DROP ROW,
  CONSTRAINT valid_amount EXPECT (try_cast(amount_raw AS DECIMAL(18,2)) IS NOT NULL)
) AS SELECT * FROM STREAM <catalog>.dp750_lab04.orders_bronze;
```
   Lancer l'update. 👉 **Attendu** : onglet *Tables* → **View data quality** : ~400 lignes supprimées (`has_customer`), environ 250 avertissements (`valid_amount`, `N/A`).
14. Pivot et unpivot :
```sql
CREATE OR REPLACE TEMP VIEW by_status AS
SELECT * FROM (SELECT customer_id, upper(status) AS status, amount FROM orders_silver)
PIVOT (sum(amount) FOR status IN ('NEW' AS new_amt, 'PAID' AS paid_amt, 'REFUNDED' AS refunded_amt));
SELECT * FROM by_status UNPIVOT (amount FOR status IN (new_amt, paid_amt, refunded_amt)) LIMIT 10;
```
   Puis refaire le pivot **sans** la sous-requête (`FROM orders_silver PIVOT ...`). 👉 **Attendu** : beaucoup plus de lignes, car `order_id`, `ingest_ts`… deviennent des clés de groupement.

### G. Nettoyage
15. Supprimer le pipeline (**Jobs & Pipelines** → menu → *Delete*), puis :
```sql
DROP SCHEMA <catalog>.dp750_lab04 CASCADE;
```
   Vérifier qu'aucun job ni pipeline du lab ne reste planifié.

## Questions d'entraînement

**Q1.** *(Objective: Profile data to generate summary statistics and assess data distributions)* A data engineer runs `dbutils.data.summarize(df)` on a 2-billion-row DataFrame and needs the exact number of distinct values of a high-cardinality column. What should they do?
- A. Nothing: `summarize` always computes exact distinct counts
- B. Run `dbutils.data.summarize(df, precise=True)` on Databricks Runtime 10.4 LTS or above
- C. Use `df.describe()`, which returns distinct counts for every column
- D. Run `ANALYZE TABLE ... COMPUTE STATISTICS NOSCAN`
<details><summary>Réponse</summary>

**B.** Par défaut, `summarize` approche le nombre de distincts (~5 % d'erreur en forte cardinalité). Avec `precise=True` (DBR 10.4 LTS+), toutes les statistiques sont exactes, sauf histogrammes et percentiles.
- A : faux, le mode par défaut est approché pour réduire le temps de calcul.
- C : `describe()` renvoie count, mean, stddev, min, max, pas de distincts.
- D : `NOSCAN` ne collecte que la taille en octets.
</details>

**Q2.** *(Objective: Profile data to generate summary statistics and assess data distributions)* The data team wants null rates, distinct counts and quartiles of a silver table computed every night, stored, and compared over time. Which approach fits best?
- A. Schedule a notebook that calls `dbutils.data.summarize` and keep the notebook output
- B. Schedule a job task running a SQL aggregate query (`count_if`, `approx_count_distinct`, `percentile_approx`) that appends results to a profile table
- C. Ask analysts to open the table with `display()` and click Data Profile each morning
- D. Run `DESCRIBE DETAIL` nightly
<details><summary>Réponse</summary>

**B.** Une requête d'agrégats produit un résultat tabulaire, qu'on ajoute à une table d'historique et sur lequel on pose une alerte. Le data profiling (data quality monitoring) serait une autre bonne réponse s'il était proposé.
- A : `summarize` affiche un profil mais ne renvoie aucune donnée exploitable ou stockable.
- C : manuel, non historisé, non planifié.
- D : `DESCRIBE DETAIL` donne des métadonnées (format, taille, nombre de fichiers), pas des statistiques de colonnes.
</details>

**Q3.** *(Objective: Choose appropriate column data types)* A silver table stores invoice amounts that must sum exactly to the cent, and French postal codes such as `01000`. Which types should be used?
- A. `DOUBLE` for amounts, `INT` for postal codes
- B. `DECIMAL(18,2)` for amounts, `STRING` for postal codes
- C. `FLOAT` for amounts, `STRING` for postal codes
- D. `DECIMAL` for amounts, `BIGINT` for postal codes
<details><summary>Réponse</summary>

**B.** `DECIMAL(p,s)` est exact en base 10 ; un code postal n'est pas une quantité et doit garder son zéro initial.
- A : `DOUBLE` est un flottant binaire approché ; `INT` transforme `01000` en `1000`.
- C : `FLOAT` est encore moins précis que `DOUBLE`.
- D : `DECIMAL` sans paramètre vaut `DECIMAL(10,0)`, sans centimes ; `BIGINT` perd aussi le zéro initial.
</details>

**Q4.** *(Objective: Choose appropriate column data types)* A Delta table has a `quantity INT` column that will soon exceed 2.1 billion. The table is large and must not be rewritten. Readers use Databricks Runtime 16.4 LTS. What should the engineer do?
- A. `ALTER TABLE t ALTER COLUMN quantity TYPE BIGINT` directly, without any table property
- B. Enable `delta.enableTypeWidening`, then `ALTER TABLE t ALTER COLUMN quantity TYPE BIGINT`
- C. Rewrite the table with `overwriteSchema = true` after casting the column
- D. Change the column to `STRING` with type widening
<details><summary>Réponse</summary>

**B.** Le type widening (DBR 15.4 LTS+) élargit `INT` vers `BIGINT` en métadonnées, sans réécrire les fichiers ; les lecteurs en DBR 16.4 LTS peuvent lire la table.
- A : sans la propriété de table, le changement de type n'est pas un élargissement supporté et échoue.
- C : fonctionne, mais réécrit toute la table, ce que l'énoncé exclut.
- D : `INT` vers `STRING` n'est pas un élargissement supporté.
</details>

**Q5.** *(Objective: Identify and resolve duplicate, missing, and null values)* A bronze table holds several versions of each customer, identified by `customer_id` and `updated_at`. Two versions can share the same `updated_at`. The silver table must contain exactly one row per customer, the latest one, deterministically. Which query is correct?
- A. `SELECT DISTINCT * FROM bronze`
- B. `SELECT * FROM bronze QUALIFY rank() OVER (PARTITION BY customer_id ORDER BY updated_at DESC) = 1`
- C. `SELECT * FROM bronze QUALIFY row_number() OVER (PARTITION BY customer_id ORDER BY updated_at DESC, ingest_ts DESC) = 1`
- D. `df.orderBy(F.desc("updated_at")).dropDuplicates(["customer_id"])`
<details><summary>Réponse</summary>

**C.** `row_number` garantit une seule ligne par clé, et la colonne de départage `ingest_ts` rend le choix déterministe en cas d'égalité sur `updated_at`.
- A : deux versions qui diffèrent sur une colonne restent toutes les deux.
- B : `rank` donne 1 aux ex aequo : deux lignes possibles pour un client.
- D : `dropDuplicates` ne garantit pas quelle ligne est gardée, même après un `orderBy`.
</details>

**Q6.** *(Objective: Identify and resolve duplicate, missing, and null values)* A feature table for a churn model has 3 % missing values in `monthly_spend`, a heavily right-skewed column. Analysts must still know which values were imputed. What is the best approach?
- A. `fillna(0)` on the whole DataFrame
- B. Drop every row where `monthly_spend` is NULL
- C. Replace NULLs with the median of the customer segment and add a boolean column flagging imputed rows
- D. Replace NULLs with the global mean, without any flag
<details><summary>Réponse</summary>

**C.** La médiane résiste à l'asymétrie, le segment rend l'imputation plus réaliste, et l'indicateur garde la trace de la correction.
- A : 0 est une vraie valeur de dépense : elle biaise le modèle, et `fillna(0)` toucherait toutes les colonnes numériques.
- B : on perd 3 % des clients, et des informations utiles dans les autres colonnes.
- D : la moyenne est tirée vers le haut par la queue de distribution, et sans indicateur l'imputation devient invisible.
</details>

**Q7.** *(Objective: Transform data by using join, union, intersect, and except operators)* Two daily extracts of the same table, `extract_a` and `extract_b`, have identical schemas. The engineer must list rows of `extract_a` that do not appear identically in `extract_b`, ignoring duplicates. Which statement fits?
- A. `SELECT * FROM extract_a UNION SELECT * FROM extract_b`
- B. `SELECT * FROM extract_a EXCEPT SELECT * FROM extract_b`
- C. `SELECT * FROM extract_a INTERSECT SELECT * FROM extract_b`
- D. `SELECT a.* FROM extract_a a LEFT SEMI JOIN extract_b b ON a.id = b.id`
<details><summary>Réponse</summary>

**B.** `EXCEPT` (= `MINUS`, DISTINCT par défaut) renvoie les lignes **entières** de A absentes de B, sans doublons.
- A : `UNION` fusionne les deux lots.
- C : `INTERSECT` renvoie les lignes communes, l'inverse du besoin.
- D : une semi-jointure garde les lignes de A dont l'`id` existe dans B, sans comparer les autres colonnes.
</details>

**Q8.** *(Objective: Transform data by denormalizing, pivoting, and unpivoting data)* An engineer runs this query on `sales(year, quarter, region, store_id, sales)` and expects one row per year:
```sql
SELECT * FROM sales
PIVOT (sum(sales) FOR quarter IN (1 AS q1, 2 AS q2, 3 AS q3, 4 AS q4));
```
The result has thousands of rows. What is the fix?
- A. Add `GROUP BY year` after the `PIVOT` clause
- B. Select only `year`, `quarter`, and `sales` in a subquery before applying `PIVOT`
- C. Replace the literals in `IN` with `SELECT DISTINCT quarter FROM sales`
- D. Use `UNPIVOT` instead
<details><summary>Réponse</summary>

**B.** `PIVOT` groupe implicitement par toutes les colonnes non citées (`region`, `store_id`) ; il faut les retirer de l'entrée.
- A : avec `SELECT *`, un `GROUP BY year` échoue (colonnes non agrégées). On pourrait ré-agréger chaque colonne pivotée, mais c'est un contournement : la correction documentée consiste à réduire l'entrée.
- C : les valeurs de `IN` doivent être des littéraux (`NON_LITERAL_PIVOT_VALUES`).
- D : `UNPIVOT` fait l'opération inverse (colonnes vers lignes).
</details>

**Q9.** *(Objective: Transform data by denormalizing, pivoting, and unpivoting data)* A spreadsheet table has columns `product, jan, feb, mar`. Some cells are empty (NULL). The silver table must contain one row per product and month, including empty months. Which query is correct?
- A. `SELECT * FROM t UNPIVOT (qty FOR month IN (jan, feb, mar))`
- B. `SELECT * FROM t UNPIVOT INCLUDE NULLS (qty FOR month IN (jan, feb, mar))`
- C. `SELECT * FROM t PIVOT (sum(qty) FOR month IN ('jan', 'feb', 'mar'))`
- D. `SELECT product, explode(array(jan, feb, mar)) AS qty FROM t`
<details><summary>Réponse</summary>

**B.** `UNPIVOT` passe les colonnes en lignes ; `INCLUDE NULLS` garde les cellules vides, alors que le défaut est `EXCLUDE NULLS`.
- A : les mois vides disparaissent (défaut `EXCLUDE NULLS`).
- C : `PIVOT` fait l'inverse, et `qty`/`month` n'existent pas dans la table.
- D : on obtient les quantités sans le nom du mois.
</details>

**Q10.** *(Objective: Load data by using merge, insert, and append operations)* A job reloads the last day of orders every night. When it is re-run after a failure, the silver table must not contain duplicates. Existing orders can be updated. Which load method should be used?
- A. `INSERT INTO silver SELECT * FROM staging`
- B. `df.write.mode("append").saveAsTable("silver")`
- C. `MERGE INTO silver USING (deduplicated staging) ON order_id ... WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *`
- D. `df.write.insertInto("silver")`
<details><summary>Réponse</summary>

**C.** Un `MERGE` qui écrase par clé est idempotent : le rejouer donne le même état, et il gère mises à jour et insertions. La source doit être dédoublonnée sur `order_id`.
- A et B : un append rejoué insère les lignes une deuxième fois.
- D : `insertInto` ajoute aussi, et associe les colonnes par position.
</details>

**Q11.** *(Objective: Implement validation checks, including nullability, data cardinality, and range checking)* A team declares `PRIMARY KEY (order_id)` on a silver Delta table and expects duplicate order IDs to be rejected. A week later, duplicates appear. What should they implement?
- A. Add `RELY` to the primary key so that Databricks enforces it
- B. Add `CHECK (count(order_id) = 1)`
- C. Keep the informational key, and add an explicit uniqueness check, for example a validation query `GROUP BY order_id HAVING count(*) > 1` that fails the job, or a validation materialized view with `expect_or_fail`
- D. Add `NOT NULL` on `order_id`
<details><summary>Réponse</summary>

**C.** Les clés primaires sont informatives et non appliquées : l'unicité doit être contrôlée par le pipeline, avec une agrégation.
- A : `RELY` autorise l'optimiseur à **supposer** la clé valide ; il n'applique rien et peut donner des résultats faux si la clé ne l'est pas.
- B : un `CHECK` n'accepte pas de fonction d'agrégat.
- D : `NOT NULL` interdit les NULL, pas les doublons.
</details>

**Q12.** *(Objective: Implement validation checks, including nullability, data cardinality, and range checking)* A notebook appends 50,000 rows to a Delta table that has `CHECK (amount >= 0)`. Three rows have a negative amount. What happens?
- A. The 49,997 valid rows are written and the 3 invalid rows are dropped
- B. All 50,000 rows are written and the violations are counted in the event log
- C. The write fails and no rows are written
- D. The 3 invalid rows are written to a quarantine table automatically
<details><summary>Réponse</summary>

**C.** Une contrainte `CHECK` est appliquée : une seule violation fait échouer toute la transaction.
- A : c'est le comportement d'une expectation `DROP ROW` dans un pipeline, pas d'un `CHECK`.
- B : c'est le comportement d'une expectation warn ; un `CHECK` ne produit pas de métriques.
- D : la quarantaine n'est jamais automatique, c'est un pattern à coder.
</details>

**Q13.** *(Objective: Implement data type checks)* A bronze column `amount_raw STRING` contains NULLs (missing values) and some non-numeric values such as `N/A`. The engineer must count only the values that are present but cannot be converted to `DECIMAL(18,2)`, on serverless compute. Which expression is correct?
- A. `count_if(CAST(amount_raw AS DECIMAL(18,2)) IS NULL)`
- B. `count_if(try_cast(amount_raw AS DECIMAL(18,2)) IS NULL)`
- C. `count_if(amount_raw IS NOT NULL AND try_cast(amount_raw AS DECIMAL(18,2)) IS NULL)`
- D. `count_if(typeof(amount_raw) <> 'decimal(18,2)')`
<details><summary>Réponse</summary>

**C.** `try_cast` renvoie NULL pour une valeur invalide ; en filtrant d'abord les NULL d'origine, on ne compte que les valeurs présentes mais non convertibles.
- A : sur serverless, ANSI est actif : `CAST('N/A' AS DECIMAL)` lève une erreur au lieu de renvoyer NULL.
- B : compte aussi les NULL d'origine, qui sont un problème de complétude et non de type.
- D : `typeof` renvoie le type de la colonne (`string`) pour toutes les lignes, pas la validité de la valeur.
</details>

**Q14.** *(Objective: Implement schema enforcement and manage schema drift)* A daily `MERGE` upserts a staging table into `silver.orders`. The source system added a column `channel`, which must now appear in the target. The cluster runs Databricks Runtime 16.4 LTS. What should the engineer do?
- A. Nothing: `UPDATE SET *` and `INSERT *` add new source columns automatically
- B. Use `MERGE WITH SCHEMA EVOLUTION INTO silver.orders ...`
- C. Set `spark.databricks.delta.schema.autoMerge.enabled = true` for all sessions in the workspace
- D. Use `INSERT WITH SCHEMA EVOLUTION` instead of `MERGE`
<details><summary>Réponse</summary>

**B.** `MERGE WITH SCHEMA EVOLUTION` (SQL, DBR 15.4 LTS+) ajoute à la cible les colonnes de la source utilisées par `UPDATE SET *` / `INSERT *`.
- A : sans évolution, les colonnes en trop de la source sont ignorées par le schema enforcement.
- C : la configuration de session est legacy et déconseillée en production : elle fait évoluer toutes les écritures de la session.
- D : `INSERT WITH SCHEMA EVOLUTION` exige DBR 18.1+, et un `INSERT` ne fait pas d'upsert.
</details>

**Q15.** *(Objective: Manage data quality with pipeline expectations in Lakeflow Spark Declarative Pipelines)* In a pipeline, rows without `customer_id` must be kept aside for later correction, while valid rows flow to silver. The team also wants pass/fail metrics per rule. Which design fits?
- A. `CONSTRAINT has_customer EXPECT (customer_id IS NOT NULL) ON VIOLATION FAIL UPDATE`
- B. One table with `@dp.expect_all(rules)` (warn) and an `is_quarantined` flag computed from the rules, then two views filtering valid and invalid rows
- C. `@dp.expect_or_drop("has_customer", "customer_id IS NOT NULL")` only
- D. A `CHECK (customer_id IS NOT NULL)` constraint on the streaming table
<details><summary>Réponse</summary>

**B.** C'est le pattern de quarantaine documenté : l'action warn garde toutes les lignes et mesure chaque règle, le flag sépare les deux chemins, et la source n'est lue qu'une fois.
- A : fail arrête l'update et ne produit pas de métriques ; rien n'est mis de côté.
- C : drop mesure la règle mais **supprime** les lignes : elles ne sont pas conservées pour correction.
- D : un `CHECK` ferait échouer toute l'écriture ; ce n'est pas le mécanisme de qualité des pipelines.
</details>

## Auto-test
- [ ] Je sais générer un profil dans un notebook (Data Profile, `dbutils.data.summarize`) et dire ce que change `precise=True`.
- [ ] Je sais écrire une requête SQL de profil (NULL, distincts, quartiles, histogramme, top valeurs) et l'historiser.
- [ ] Je sais choisir entre `DECIMAL`, `DOUBLE`, `STRING`, `TIMESTAMP` et `TIMESTAMP_NTZ` selon l'exigence.
- [ ] Je sais élargir un type par type widening et dire quels changements il ne couvre pas.
- [ ] Je sais distinguer valeur manquante, valeur invalide et doublon, et choisir une résolution pour chacun.
- [ ] Je sais placer une règle au bon endroit : `CHECK`, `NOT NULL`, expectation, MV de validation, tâche de job.
- [ ] Je sais pourquoi une `PRIMARY KEY` n'empêche pas les doublons et ce que permet `RELY`.
- [ ] Je sais choisir entre `UNION ALL`, `UNION`, `INTERSECT`, `EXCEPT` et les jointures semi/anti.
- [ ] Je sais écrire un `PIVOT` sans groupement parasite et un `UNPIVOT` qui garde les NULL.
- [ ] Je sais faire évoluer un schéma (`mergeSchema`, `WITH SCHEMA EVOLUTION`, column mapping) et dire comment réagissent une streaming table, une MV et une vue.

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/dp-750 — objectifs officiels *Cleanse, transform, and load data* et *Implement and manage data quality constraints*
- https://learn.microsoft.com/en-us/azure/databricks/notebooks/eda-tutorial — Data Profile du notebook (DBR 9.1 LTS+), nettoyage des doublons et des manquants
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/databricks-utils — `dbutils.data.summarize`, `precise`, marges d'erreur
- https://learn.microsoft.com/en-us/azure/databricks/notebooks/notebook-outputs — troncature des résultats (10 000 lignes, 2 Mo)
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-syntax-aux-analyze-compute-statistics — `ANALYZE TABLE`, `DESC EXTENDED` colonne, predictive optimization
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-datatypes — types de données
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/data-types/decimal-type — `DECIMAL` : précision, défauts
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-collation — collations, DBR 16.1+
- https://learn.microsoft.com/en-us/azure/databricks/tables/features/type-widening — type widening
- https://learn.microsoft.com/en-us/azure/databricks/tables/constraints — `NOT NULL`, `CHECK`, PK/FK, `UNIQUE`
- https://learn.microsoft.com/en-us/azure/databricks/sql/user/queries/query-optimization-constraints — `RELY`
- https://learn.microsoft.com/en-us/azure/databricks/tables/schema-enforcement — schema enforcement, `INSERT WITH SCHEMA EVOLUTION` DBR 18.1+
- https://learn.microsoft.com/en-us/azure/databricks/tables/update-schema — schema evolution, `MERGE WITH SCHEMA EVOLUTION`, column mapping, `overwriteSchema`
- https://learn.microsoft.com/en-us/azure/databricks/data-engineering/schema-evolution — schema evolution par composant et par dataset
- https://learn.microsoft.com/en-us/azure/databricks/ldp/streaming-table-schema-evolution — `ALTER TABLE` sur streaming table (Beta)
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-syntax-ddl-create-view — modes `WITH SCHEMA` des vues
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-syntax-qry-select-pivot — `PIVOT`
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-syntax-qry-select-unpivot — `UNPIVOT`
- https://learn.microsoft.com/en-us/azure/databricks/ldp/expectations — expectations : actions, métriques, limites, triggered vs continuous
- https://learn.microsoft.com/en-us/azure/data-factory/data-flow-assert — Assert dans les mapping data flows
- https://learn.microsoft.com/en-us/azure/data-factory/concepts-data-flow-schema-drift — schema drift dans ADF
- https://learn.microsoft.com/en-us/purview/unified-catalog-data-quality-azure-databricks-unity-catalog — qualité Purview sur UC, retrait de la gouvernance Purview
