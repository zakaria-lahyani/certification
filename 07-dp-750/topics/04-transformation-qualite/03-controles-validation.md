# Contrôles de validation : nullabilité, cardinalité, plages, doublons — DP-750
> Fiche détaillée du sujet « Contrôles de validation » de [04 — Nettoyage, transformation et qualité](../04-transformation-qualite.md). Objectif(s) officiel(s) : **Implement validation checks, including nullability, data cardinality, and range checking** ; **Identify and resolve duplicate, missing, and null values** (texte anglais du programme).

## L'essentiel en 5 lignes
- Un contrôle a deux parties : la **règle** (ce qui est valide) et l'**emplacement** (contrainte Delta, expectation, MV de validation, tâche de job), qui décide de l'effet.
- Ligne par ligne (NULL, plage, domaine, format) : `NOT NULL`, `CHECK`, expectation. Entre lignes (unicité, comptages, orphelins) : requête d'agrégat ou MV de validation.
- `NOT NULL` et `CHECK` sont **appliqués** et rejettent toute la transaction ; `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE` sont **informatifs** et ne bloquent rien.
- « Cardinalité » a trois sens : nombre de valeurs distinctes, unicité d'une clé, cardinalité d'une relation (1-1, 1-N).
- Résoudre doublons et manquants, c'est choisir : supprimer, remplacer, imputer, signaler ou mettre en quarantaine, et le documenter.

## La carte des contrôles
| Famille | Règle type | Ligne par ligne ? | Exemple SQL |
|---|---|---|---|
| Nullabilité (complétude) | La clé et les champs obligatoires sont renseignés | Oui | `order_id IS NOT NULL` |
| Plage (range) | Valeur entre deux bornes | Oui | `amount BETWEEN 0 AND 100000` |
| Domaine | Valeur dans une liste fermée | Oui | `status IN ('NEW','PAID','REFUNDED')` |
| Format | Forme attendue | Oui | `email RLIKE '^[^@]+@[^@]+$'` |
| Type | Valeur convertible | Oui | `try_cast(qty_raw AS INT) IS NOT NULL` |
| Cohérence entre colonnes | Relation entre champs d'une même ligne | Oui | `ship_date >= order_date` |
| Unicité (cardinalité de clé) | Une ligne par clé | **Non** | `GROUP BY k HAVING count(*) > 1` |
| Intégrité référentielle | Toute FK existe dans la dimension | **Non** | `LEFT ANTI JOIN` |
| Cardinalité de relation | Chaque client a au plus une adresse principale | **Non** | `GROUP BY customer_id HAVING count(*) > 1` |
| Volume | Nombre de lignes attendu, égal à la source | **Non** | comparaison de `count(*)` |
| Fraîcheur | Données arrivées à l'heure | **Non** | anomaly detection, `max(ingest_ts)` |

- Une règle « ligne par ligne » se pose partout : contrainte `CHECK`, expectation, filtre. Une règle « entre lignes » exige une **agrégation** : ni `CHECK` (pas d'agrégat), ni expectation simple (pas de sous-requête vers une autre table).

## Nullabilité et valeurs manquantes
### Mesurer
```sql
SELECT count(*)                         AS n,
       count_if(customer_id IS NULL)    AS null_customer,
       count_if(trim(email) = '')       AS empty_email,          -- chaîne vide : un NULL déguisé
       count_if(amount = 0)             AS zero_amount,          -- 0 sentinelle ?
       count_if(birth_date = DATE'1900-01-01') AS fake_birth
FROM main.bronze.customers;
```
- Une valeur **manquante** n'est pas toujours `NULL` : chaîne vide, `'N/A'`, `0`, `1900-01-01`, `-1`. Le profil ([01 — Profilage](01-profilage.md)) les révèle ; `nullif(trim(c), '')` les ramène à `NULL`.

### Résoudre
| Stratégie | Quand | SQL / PySpark |
|---|---|---|
| Supprimer la ligne | Clé absente : la ligne est inexploitable | `WHERE k IS NOT NULL`, `dropna(subset=[k])`, expectation `DROP ROW` |
| Valeur par défaut | Attribut descriptif, valeur neutre connue | `coalesce(country, 'UNKNOWN')`, `fillna({...})` |
| Valeur d'une autre source | Une colonne de secours existe | `coalesce(email, email_crm)` |
| Imputation statistique | Mesure numérique pour l'analyse | `coalesce(x, avg(x) OVER (PARTITION BY segment))`, ou la médiane (exemple ci-dessous) |
| Report de la dernière valeur connue | Série temporelle (capteur, prix) | `last_value(x) IGNORE NULLS OVER (PARTITION BY id ORDER BY ts)` |
| Garder `NULL` + indicateur | L'absence a un sens métier | `x IS NULL AS x_missing` |
| Quarantaine | Correction manuelle ou rejeu attendu | Flag `is_quarantined` + deux vues |
| Interdire | La colonne est obligatoire en silver | `ALTER TABLE ... ALTER COLUMN c SET NOT NULL` |

```sql
-- Imputation par la médiane du segment, avec traçabilité
WITH med AS (
  SELECT segment, percentile_approx(amount, 0.5) AS median_amount
  FROM main.bronze.orders GROUP BY segment)
SELECT o.*,
       coalesce(o.amount, m.median_amount) AS amount_filled,
       o.amount IS NULL                    AS amount_imputed
FROM main.bronze.orders o LEFT JOIN med m USING (segment);
```
- Imputer une moyenne dans une table **financière** fausse les totaux : on impute pour l'analyse ou le ML, jamais pour la comptabilité. Toujours garder une colonne indicatrice.
- `fillna` ignore silencieusement les colonnes d'un autre type ; `coalesce` en PySpark veut `F.lit(...)` pour une constante. Détails : [Bronze vers Silver](../../../01-databricks-de-associate/topics/03-transformation-modeling/01-bronze-vers-silver.md).

## Doublons
| Type de doublon | Détection | Résolution |
|---|---|---|
| Ligne identique (rejeu d'un fichier) | `df.count() - df.distinct().count()`, ou `GROUP BY ALL HAVING count(*) > 1` sur toutes les colonnes | `DISTINCT`, `dropDuplicates()` |
| Plusieurs versions d'une même clé | `GROUP BY k HAVING count(*) > 1` | Garder la plus récente : `QUALIFY row_number() OVER (PARTITION BY k ORDER BY ts DESC, ingest_ts DESC) = 1` |
| Même entité, clés différentes (« J. Dupont » / « Jean Dupont ») | Normalisation (`trim`, `lower`, collation) puis regroupement | Règles de rapprochement métier, clé maîtresse |
| Doublon contre la cible (rechargement) | `LEFT SEMI JOIN` sur la cible | `MERGE` insert-only, ou `MERGE` avec mise à jour |
| Doublon en streaming | État de dédoublonnage | `withWatermark` + `dropDuplicatesWithinWatermark` |

- Le détail des fonctions (`distinct`, `dropDuplicates(subset)`, `row_number`, `rank`, watermark) est dans [Dédoublonnage et agrégats](../../../01-databricks-de-associate/topics/03-transformation-modeling/04-dedup-et-agregats.md) (DE Associate). Le point DP-750 : **identifier d'abord** (combien, quelles clés), **résoudre ensuite**, et toujours avec un critère de départage déterministe.

## Cardinalité
```sql
-- 1. Unicité d'une clé : doit renvoyer 0 ligne
SELECT order_id, count(*) AS n
FROM main.silver.orders GROUP BY order_id HAVING count(*) > 1;

-- 2. Ratio de cardinalité d'une colonne
SELECT count(DISTINCT status) AS n_distinct, count(*) AS n, count(DISTINCT status) / count(*) AS ratio
FROM main.silver.orders;

-- 3. Cardinalité d'une relation : au plus une adresse principale par client (1-1)
SELECT customer_id, count(*) AS n_primary
FROM main.silver.addresses WHERE is_primary GROUP BY customer_id HAVING count(*) > 1;

-- 4. Intégrité référentielle : commandes sans client (orphelins)
SELECT o.order_id, o.customer_id
FROM main.silver.orders o LEFT ANTI JOIN main.silver.customers c ON o.customer_id = c.customer_id;

-- 5. Réconciliation de volume source / cible
SELECT (SELECT count(*) FROM main.bronze.orders WHERE ingest_date = current_date()) AS n_src,
       (SELECT count(*) FROM main.silver.orders WHERE ingest_date = current_date()) AS n_tgt;
```
- Un `LEFT ANTI JOIN` trouve les orphelins ; `NOT IN` avec une sous-requête qui contient un `NULL` ne renvoie **rien** (voir [Jointures avancées](../../../02-databricks-de-professional/topics/03-data-manipulation/02-jointures.md), DE Pro).
- Une jointure dont la cardinalité est fausse (dimension non unique) **multiplie** les lignes de faits (fan-out) : contrôler l'unicité de la dimension **avant** de joindre.

## Plages, domaines et formats
```sql
ALTER TABLE main.silver.orders ADD CONSTRAINT amount_range CHECK (amount BETWEEN 0 AND 100000);
ALTER TABLE main.silver.orders ADD CONSTRAINT status_domain CHECK (status IN ('NEW', 'PAID', 'REFUNDED'));
ALTER TABLE main.silver.orders ADD CONSTRAINT dates_order  CHECK (ship_date IS NULL OR ship_date >= order_date);
ALTER TABLE main.silver.orders ALTER COLUMN order_id SET NOT NULL;
```
- Bornes : métier (un âge entre 0 et 120) ou statistiques (percentiles du profil). Des bornes **dynamiques** ne vont pas dans un `CHECK` : on les calcule dans la requête, puis on teste dans une expectation (pattern documenté : bornes jointes en `crossJoin`, puis `expect_or_drop("in_range", "amount BETWEEN lower AND upper")`, voir [Expectations](../../../02-databricks-de-professional/topics/03-data-manipulation/06-expectations.md)).
- Écrire des règles qui ne valent **jamais NULL** : `amount > 0` est NULL si `amount` est NULL. Préciser `amount IS NOT NULL AND amount > 0` (NULL interdit) ou `amount IS NULL OR amount > 0` (NULL toléré).

## Où implémenter le contrôle
| Mécanisme | Portée | Effet d'une violation | Mesure |
|---|---|---|---|
| `NOT NULL` (colonne) | Table Delta | **Toute la transaction échoue** | Non |
| `CHECK` (`ALTER TABLE ... ADD CONSTRAINT`) | Table Delta | **Toute la transaction échoue** | Non |
| `PRIMARY KEY` / `FOREIGN KEY` / `UNIQUE` | Table Delta UC | **Rien** : informatives, non appliquées | Non |
| Expectation warn / drop / fail | ST, MV, vue temporaire de pipeline | Garder / supprimer la ligne / échec de l'update | Oui (warn, drop) |
| MV de validation + `expect_or_fail` | Pipeline | Échec de cette MV seulement | Oui |
| Requête + `assert` dans une tâche de job | Notebook, job | Échec de la tâche, retries, notifications | Selon le code |
| Alerte SQL sur une requête de contrôle | Table quelconque | Notification, rien n'est bloqué | Historique d'alerte |
| Anomaly detection | Schéma | Table signalée *stale* ou *incomplete* | Table système |

### Contraintes Delta : les règles officielles
- `CHECK` accepte des fonctions **déterministes**, mais pas d'UDF, de fonction d'**agrégat**, de fonction de **fenêtre** ni de fonction qui renvoie plusieurs lignes : l'unicité ne peut donc pas être un `CHECK`.
- `ADD CONSTRAINT` et `SET NOT NULL` vérifient **toutes les lignes existantes** avant d'ajouter la contrainte.
- `NOT NULL` sur un champ de struct exige que la struct parente soit aussi `NOT NULL` ; pas de `NOT NULL` sur des champs dans un `ARRAY` ou une `MAP`.
- Ajouter une contrainte monte le protocole écrivain à 3 au moins (clients Delta externes) ; DBR 15.4 LTS+ : `DROP FEATURE` pour retirer les `CHECK` et rétrograder.
- `CHECK` visibles via `DESCRIBE DETAIL` et `SHOW TBLPROPERTIES`. CTAS n'accepte pas la clause de contraintes PK/FK : on les ajoute ensuite.

### Clés informatives et `RELY`
```sql
ALTER TABLE main.gold.dim_customer ADD CONSTRAINT pk_customer PRIMARY KEY (customer_sk) RELY;
ALTER TABLE main.gold.fact_sales   ADD CONSTRAINT fk_customer FOREIGN KEY (customer_sk) REFERENCES main.gold.dim_customer;
```
- PK et FK : GA depuis DBR 15.2. `UNIQUE` : **Public Preview**, DBR 18.2+ et Databricks SQL ; une colonne `UNIQUE` peut être nullable, les `NULL` étant distincts entre eux.
- `RELY` autorise l'optimiseur à **supprimer un `DISTINCT`** sur la clé et à **éliminer une jointure** inutile (left join sur la clé de la dimension). Il faut un SQL warehouse **pro ou serverless**, ou du compute serverless ; pas un warehouse classic.
- La doc est explicite : vérifier la contrainte est la **responsabilité de l'utilisateur** ; un `RELY` sur une clé non unique donne des **résultats faux**. Donc : contrôle d'unicité dans le pipeline, **puis** `RELY`.

### Un contrôle hors pipeline : la tâche de validation d'un job
```python
# Tâche « validate » placée entre « load_silver » et « publish_gold » dans un job Lakeflow
from pyspark.sql import functions as F
t = spark.read.table("main.silver.orders")
checks = {
    "null_keys":  t.filter(F.col("order_id").isNull()).count(),
    "dup_keys":   t.groupBy("order_id").count().filter("count > 1").count(),
    "neg_amount": t.filter(F.col("amount") < 0).count(),
    "orphans":    t.join(spark.read.table("main.silver.customers"), "customer_id", "left_anti").count(),
}
spark.createDataFrame([(k, v) for k, v in checks.items()], "check STRING, failures BIGINT") \
     .withColumn("run_ts", F.current_timestamp()) \
     .write.mode("append").saveAsTable("main.ops.dq_results")          # historique des contrôles
failed = {k: v for k, v in checks.items() if v > 0}
assert not failed, f"Contrôles en échec : {failed}"                     # la tâche échoue, publish_gold ne tourne pas
```
- La tâche en échec bloque les tâches dépendantes, déclenche retries et notifications ; la table `dq_results` alimente un tableau de bord ou une alerte SQL.
- Dans un pipeline, l'équivalent est une **MV de validation** avec `expect_or_fail` ; pour bloquer l'aval, validation et aval doivent être dans deux pipelines (ou tâches) reliés par une dépendance de job.

## L'angle Azure : Data Factory et Databricks
| Besoin | Azure Data Factory (mapping data flow) | Azure Databricks |
|---|---|---|
| Règle booléenne par ligne | Assert **Expect true** | `CHECK`, expectation |
| Unicité | Assert **Expect unique** | Requête `GROUP BY ... HAVING`, MV de validation |
| Existence dans un autre flux | Assert **Expect exists** (second flux) | `LEFT ANTI JOIN`, MV de validation |
| Arrêter tout en cas d'échec | Option **Fail data flow** | `ON VIOLATION FAIL UPDATE`, `CHECK`, `assert` |
| Isoler les lignes en erreur | `isError()` / `hasError()`, onglet *Errors* du sink | Quarantaine (flag + vues), expectation `DROP ROW` |
| Traitement des NULL | Inclus par défaut, option *Ignore NULLs* | Règles NULL-safe explicites |

- Quand les données sont déjà dans Unity Catalog et transformées par Databricks, la réponse attendue est un contrôle **dans Databricks** (contrainte, expectation, job) : ADF orchestre, Databricks transforme et valide. L'Assert d'ADF sert les flux qui passent par un mapping data flow.

## Tableaux de comparaison / de décision
| L'énoncé dit… | Réponse |
|---|---|
| Rejeter tout le lot si un montant est négatif, table Delta hors pipeline | `CHECK (amount >= 0)` |
| Écarter seulement les lignes sans clé et continuer | Expectation `ON VIOLATION DROP ROW` (ou filtre + quarantaine) |
| Garantir l'unicité de `order_id` dans un pipeline | MV de validation `GROUP BY order_id` + `expect_or_fail("unique", "n = 1")` |
| Empêcher les doublons avec une `PRIMARY KEY` | Impossible : informative. Dédoublonner + contrôle d'unicité |
| Laisser l'optimiseur supprimer une jointure inutile | PK vérifiée + `RELY`, sur warehouse pro ou serverless |
| Trouver les ventes dont le client n'existe pas | `LEFT ANTI JOIN` sur la dimension |
| Montant manquant dans un jeu destiné au ML | Imputation (médiane du segment) + colonne indicatrice |
| Valeur `'N/A'` dans un champ texte | `nullif(trim(c), 'N/A')` puis règle de complétude |
| Ajouter un `CHECK` sur une table qui contient déjà des lignes invalides | Nettoyer d'abord : l'ajout échoue sinon |

## Pièges d'examen
- `PRIMARY KEY` ou `UNIQUE` « pour empêcher les doublons » : informatives, rien n'est bloqué.
- `CHECK` pour l'unicité ou un comptage : interdit, pas d'agrégat ni de fenêtre dans un `CHECK`.
- Croire qu'un `CHECK` rejette seulement la ligne fautive : toute la transaction échoue.
- `RELY` posé sur une clé non vérifiée : l'optimiseur peut rendre des résultats faux.
- `RELY` attendu sur un SQL warehouse classic : non supporté (pro ou serverless).
- `NOT IN (SELECT fk ...)` pour les orphelins avec des `NULL` : résultat vide ; utiliser `LEFT ANTI JOIN` ou `NOT EXISTS`.
- Règle `amount > 0` sur une colonne nullable : la condition vaut NULL ; écrire une règle NULL-safe.
- Imputer une moyenne dans des données comptables : les totaux deviennent faux.
- Traiter `''` ou `'N/A'` comme renseignés : ce sont des manquants déguisés.
- Dédoublonner avec `rank() = 1` : les ex aequo restent ; `row_number` avec départage.

## Questions flash
1. Quelle différence d'effet entre un `CHECK` et une expectation `DROP ROW` ?
<details><summary>Réponse</summary>

`CHECK` fait échouer toute la transaction ; `DROP ROW` supprime seulement la ligne invalide et compte la violation.
</details>

2. Pourquoi l'unicité ne peut-elle pas être un `CHECK` ?
<details><summary>Réponse</summary>

Un `CHECK` n'accepte ni agrégat ni fonction de fenêtre : il évalue chaque ligne seule.
</details>

3. Quelles sont les trois lectures du mot « cardinalité » ?
<details><summary>Réponse</summary>

Nombre de valeurs distinctes d'une colonne ; unicité d'une clé ; cardinalité d'une relation (1-1, 1-N).
</details>

4. Comment trouver les clés étrangères orphelines ?
<details><summary>Réponse</summary>

`fact LEFT ANTI JOIN dim ON fact.fk = dim.pk`.
</details>

5. Que permet `RELY` sur une clé primaire ?
<details><summary>Réponse</summary>

À l'optimiseur de supprimer un `DISTINCT` sur la clé et d'éliminer une jointure inutile ; warehouse pro ou serverless, ou compute serverless.
</details>

6. Quel est le statut de la contrainte `UNIQUE` ?
<details><summary>Réponse</summary>

Public Preview, DBR 18.2+ et Databricks SQL ; informative, colonnes nullables autorisées.
</details>

7. Que se passe-t-il si on ajoute `SET NOT NULL` sur une colonne qui contient des NULL ?
<details><summary>Réponse</summary>

La commande échoue : toutes les lignes existantes sont vérifiées avant l'ajout.
</details>

8. Comment imputer une valeur manquante sans perdre l'information qu'elle manquait ?
<details><summary>Réponse</summary>

`coalesce(x, valeur_imputée)` **et** une colonne `x IS NULL AS x_imputed`.
</details>

9. Quel est l'équivalent Databricks de l'Assert *Expect unique* d'ADF ?
<details><summary>Réponse</summary>

Une requête `GROUP BY k HAVING count(*) > 1` (ou une MV de validation avec `expect_or_fail`).
</details>

10. Pourquoi écrire `amount IS NOT NULL AND amount > 0` plutôt que `amount > 0` ?
<details><summary>Réponse</summary>

Pour que la règle vaille vrai ou faux, jamais NULL, et décide explicitement du sort des NULL.
</details>

## Points non confirmés
- Le sort d'une ligne dont l'expression `CHECK` vaut NULL (acceptée ou rejetée) n'est pas décrit sur la page *Constraints* de Microsoft Learn (à vérifier). D'où la règle : écrire des conditions NULL-safe.

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/tables/constraints — `NOT NULL`, `CHECK` (fonctions interdites, vérification des lignes existantes, protocole, `DROP FEATURE`), PK/FK GA DBR 15.2, `UNIQUE` Public Preview DBR 18.2, CTAS
- https://learn.microsoft.com/en-us/azure/databricks/sql/user/queries/query-optimization-constraints — `RELY`, suppression de `DISTINCT` et de jointure, warehouses pro/serverless, risque de résultats faux
- https://learn.microsoft.com/en-us/azure/databricks/ldp/expectations — actions warn/drop/fail, condition vraie ou fausse, MV de validation et contrôle de flux
- https://learn.microsoft.com/en-us/azure/data-factory/data-flow-assert — Assert : Expect true / unique / exists, Fail data flow, `isError()` / `hasError()`, Ignore NULLs
- https://learn.microsoft.com/en-us/azure/databricks/notebooks/eda-tutorial — identifier et supprimer les doublons, traiter les valeurs manquantes
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-functions-builtin — `count_if`, `percentile_approx`, `last_value`
