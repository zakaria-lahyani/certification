# Materialized views — Databricks DE Professional
> Fiche détaillée du sujet « Materialized views » de la mind map de [09 — Data Modeling](../09-data-modeling.md). Section(s) du guide officiel : **Section 9 — Data Modeling** (objectif 2 : « …leveraging Materialized Views for pre-computed aggregation… ») ; voir aussi la question d'exemple 1 du guide (streaming table vs materialized view).

## L'essentiel en 5 lignes
- Une **materialized view** (MV) **stocke** le résultat d'une requête et le **rafraîchit** ; elle reflète les **updates et deletes** de la source (contrairement à une streaming table, qui ne traite que les ajouts) : c'est l'objet des **agrégats gold** lus par les dashboards.
- Création : SQL warehouse **pro ou serverless**, compute serverless, ou **pipeline** ; une MV autonome crée **son propre pipeline serverless** (facturé en DBU serverless Lakeflow, indépendamment de la taille du warehouse).
- Refresh **incrémental** : **serverless obligatoire**, sources Delta avec **row tracking** (deletion vectors recommandés), Iceberg managé, MV ou streaming tables ; cassé par `current_timestamp()` hors `WHERE`, CTE récursive, `SUM`/`AVG` sur `FLOAT`/`DOUBLE`, sources volumes / catalogs étrangers.
- `REFRESH POLICY` (DBR 17.3+) : **`AUTO`** (défaut, modèle de coût), `INCREMENTAL`, **`INCREMENTAL STRICT`** (le refresh **échoue** plutôt que de tout recalculer), `FULL`.
- Planification : `SCHEDULE EVERY n HOURS` (1-72) / `DAYS` (1-31) / `WEEKS` (1-8), `SCHEDULE CRON ... AT TIME ZONE`, ou `TRIGGER ON UPDATE` (≤ **10 sources**, au plus toutes les **1 min** par défaut) ; limites : pas d'identité, pas de time travel, pas d'`OPTIMIZE`/`VACUUM`.

## Pré-calcul stocké
### Rôle dans le modèle dimensionnel
- La requête coûteuse (grosses jointures fait-dimension + agrégations) est exécutée **au refresh**, pas à chaque ouverture de dashboard : les lecteurs lisent un **agrégat prêt**.
- Une MV est une **table managée UC** : elle se requête comme une table, se gouverne comme une table (grants, lineage, tags), peut être clusterisée.
- Question officielle : agrégat gold d'un pipeline qui doit refléter **toute** l'histoire, y compris les **mises à jour tardives** de jours passés, lu par des dashboards planifiés → **materialized view** (une streaming table ne recalcule pas un agrégat corrigé ; une vue temporaire recalcule tout à chaque requête).

### Syntaxe de création
```sql
CREATE OR REPLACE MATERIALIZED VIEW prod.gold.sales_daily (
  sale_date DATE NOT NULL,
  region    STRING,
  revenue   DECIMAL(28,2),
  orders    BIGINT,
  CONSTRAINT revenue_positive EXPECT (revenue >= 0) ON VIOLATION DROP ROW
)
CLUSTER BY (sale_date)
COMMENT 'Chiffre d''affaires par jour et région'
REFRESH POLICY INCREMENTAL
SCHEDULE EVERY 1 HOUR
AS SELECT f.sale_date, c.region,
          SUM(f.amount)              AS revenue,
          COUNT(DISTINCT f.order_id) AS orders
FROM prod.gold.fact_sales f
JOIN prod.gold.dim_customer c ON f.customer_sk = c.customer_sk
GROUP BY ALL;
```
| Clause | Règle |
|---|---|
| `OR REPLACE` / `IF NOT EXISTS` | Au plus l'une des deux |
| Liste de colonnes | Types, `NOT NULL`, commentaires, **masques**, expectations (`EXPECT ... ON VIOLATION { FAIL UPDATE | DROP ROW }`, défaut : warn), PK/FK **informatives** |
| `USING { DELTA | ICEBERG }` | Delta par défaut ; Iceberg en **Public Preview** (lecture seule pour les clients externes, `REPAIR TABLE ... SYNC METADATA`) |
| `PARTITIONED BY` / `CLUSTER BY` | **Pas les deux** ; la doc conseille `CLUSTER BY` ; `CLUSTER BY AUTO` possible |
| `WITH ROW FILTER` | Row filter posé **à la création** ; au refresh, la fonction s'exécute avec les droits du définisseur, `CURRENT_USER`/`IS_MEMBER` à la requête avec ceux de l'appelant |
| `DEFAULT COLLATION UTF8_BINARY` | DBR 17.1+, obligatoire si la collation par défaut du schema diffère |
| Alias | Toute expression non-colonne doit avoir un alias (`SUM(x) AS total`) |
| `TBLPROPERTIES` | `pipelines.channel` n'a plus d'effet |

- `CREATE MATERIALIZED VIEW` est **synchrone** : il bloque jusqu'au premier chargement ; le créateur devient **propriétaire**.
- `NOT NULL` doit être explicitement déclaré avec une `PRIMARY KEY`.
- Les commentaires de colonnes des tables de base ne se propagent qu'à la **création**.

### Droits
| Action | Droits |
|---|---|
| Créer | `USE CATALOG`, `USE SCHEMA`, **`CREATE MATERIALIZED VIEW`** sur le schema, `SELECT` sur les sources |
| Rafraîchir | `USE CATALOG`, `USE SCHEMA` + **propriétaire**, ou **`SELECT` + `REFRESH`** sur la MV ; le propriétaire doit garder `SELECT` sur les sources |
| Lire | `USE CATALOG`, `USE SCHEMA`, `SELECT` sur la MV |
| Supprimer | Propriétaire ou **`MANAGE`** (`DROP MATERIALIZED VIEW`) |

## Incrémental serverless
### Prérequis
- **Compute serverless** : MV de pipeline configurée en serverless ; MV autonome = pipeline serverless automatique. Sur compute classique, chaque refresh est complet.
- Sources supportées : tables **Delta**, tables **Iceberg managées UC** (v2 et v3), **materialized views**, **streaming tables**. Tables Iceberg **étrangères** : lisibles mais pas en incrémental.
- Le **CDF legacy** (`delta.enableChangeDataFeed`) n'est **pas** requis sur les sources.

### Opérateurs supportés en incrémental
| Supporté | Remarques |
|---|---|
| Expressions `SELECT` | Fonctions intégrées **déterministes**, UDF immuables |
| `WHERE`, `HAVING`, `GROUP BY`, `WITH` (CTE), `UNION ALL` | |
| Jointures `INNER`, `LEFT/RIGHT/FULL OUTER` | |
| `LEFT SEMI` / `LEFT ANTI`, `EXISTS`, `NOT EXISTS`, `IN`, `NOT IN` | Semi-jointure à condition non-égalité → recalcul complet |
| Fonctions de fenêtre (`OVER`) | Avec `PARTITION BY` ; `QUALIFY` |
| Expectations | Dans la plupart des cas |

### Ce qui casse l'incrémental
| Cause | Correction |
|---|---|
| `current_date()`, `current_timestamp()`, `now()` dans le `SELECT`, une jointure ou un agrégat | Autorisées **seulement dans un `WHERE` sur une seule table d'entrée** ; retirer `refreshed_at` du `SELECT` |
| Autres fonctions non déterministes (`rand()`, `uuid()`) | Non supportées |
| **CTE récursive** | Recalcul complet |
| `SUM`, `AVG`, covariance sur **`FLOAT`/`DOUBLE`** | `CAST(... AS DECIMAL(p,s))` |
| Sources **volumes**, external locations, **catalogs étrangers** | Ingérer d'abord dans une table Delta |
| Source sans **row tracking** | `ALTER TABLE ... SET TBLPROPERTIES (delta.enableRowTracking = true)` |
| UDF modifiée de façon indétectable | Lancer un refresh **FULL** |

### Techniques et diagnostic
```sql
-- Avant : la requête est-elle incrémentalisable ?
EXPLAIN CREATE MATERIALIZED VIEW prod.gold.sales_daily AS SELECT ...;

-- Après : quelle technique a été choisie ?
SELECT timestamp, message
FROM event_log(TABLE(prod.gold.sales_daily))
WHERE event_type = 'planning_information'
ORDER BY timestamp DESC;
```
| Techniques incrémentales | Non incrémentales |
|---|---|
| `ROW_BASED`, `PARTITION_OVERWRITE`, `WINDOW_FUNCTION`, `APPEND_ONLY`, `GROUP_AGGREGATE`, `GENERIC_AGGREGATE` | `COMPLETE_RECOMPUTE` (recalcul complet), `NO_OP` (aucun changement source) |

- Chaque événement indique pour chaque technique `is_applicable`, `is_chosen`, `incrementalization_issues`.
- Problèmes typiques : `ROW_TRACKING_NOT_ENABLED`, `PLAN_NOT_INCREMENTALIZABLE`, `INCREMENTAL_PLAN_REJECTED_BY_COST_MODEL` (sous-types : `CHANGESET_SIZE_THRESHOLD_EXCEEDED`, `TABLE_SIZE_THRESHOLD_EXCEEDED`, `SCAN_SELECTIVITY_THRESHOLD_EXCEEDED`, `NUM_JOINS_THRESHOLD_EXCEEDED`, `EXCESSIVE_OPERATOR_NESTING`).
- Event log, lecture détaillée : voir [04 — Event log](../04-monitoring-alerting/03-event-log.md).

## Row tracking des sources
- **Row tracking** donne un identifiant stable et une version de commit à chaque ligne : le moteur sait **quelles lignes** ont changé, y compris en `UPDATE`/`DELETE`/`MERGE`.
- « Certaines opérations incrémentales exigent le row tracking » : à activer sur **toutes** les sources Delta.
- **Deletion vectors** : recommandés sur les sources (meilleures performances des changements).
- Une source **recréée** (`CREATE OR REPLACE`) peut perdre la propriété : la réactiver.
```sql
ALTER TABLE prod.gold.fact_sales SET TBLPROPERTIES (
  'delta.enableRowTracking'     = 'true',
  'delta.enableDeletionVectors' = 'true'
);
```
- Iceberg managé : v2 et v3 supportés comme sources ; la v3 apporte le row lineage natif.
- Effacement définitif d'enregistrements dans une MV avec deletion vectors : `REORG TABLE <mv> APPLY (PURGE)` (Public Preview, DBR 15.4+), puis refresh après la rétention (7 jours par défaut, `delta.deletedFileRetentionDuration`) ; la maintenance (`VACUUM`) passe dans les 24 h.

## REFRESH POLICY
### Les 4 politiques (DBR 17.3+ et Databricks SQL)
| Politique | Refresh, incrémental possible | Refresh, incrémental impossible | Création / ré-initialisation |
|---|---|---|---|
| **`AUTO`** (défaut) | Modèle de coût : incrémental ou complet | Complet | Complet |
| `INCREMENTAL` | Incrémental (même si le coût estimé préfère le complet) | Complet (repli) | Complet si la requête est incrémentalisable, **sinon échec** |
| **`INCREMENTAL STRICT`** | Incrémental | **Échec** (`MATERIALIZED_VIEW_NOT_INCREMENTALIZABLE`) | Complet si incrémentalisable, sinon **échec** |
| `FULL` | Complet | Complet | Complet |

- `INCREMENTAL STRICT` = garde-fou de coût : une modification de requête ou une source sans row tracking fait **échouer** le refresh au lieu de lancer un recalcul complet coûteux.
- Causes d'échec citées : `OPERATOR_NOT_SUPPORTED` (jointure complexe), `EXPRESSION_NOT_DETERMINSTIC` (`RAND`).
- Pour changer la politique d'une MV existante : redéfinir la MV (`CREATE OR REPLACE ... REFRESH POLICY ...`) ; une forme `ALTER ... SET REFRESH POLICY` n'apparaît pas dans la référence `ALTER MATERIALIZED VIEW` actuelle (à vérifier).

### Refresh à la demande
```sql
REFRESH MATERIALIZED VIEW prod.gold.sales_daily;          -- SYNC par défaut (bloquant)
REFRESH MATERIALIZED VIEW prod.gold.sales_daily ASYNC;    -- arrière-plan, renvoie le lien du pipeline
REFRESH MATERIALIZED VIEW prod.gold.sales_daily FULL;     -- recalcul complet
```
- Une MV autonome ne tourne qu'en mode **triggered**. Les refresh `ASYNC` tournent en serverless et laissent le warehouse s'arrêter.

### Planification
```sql
CREATE OR REPLACE MATERIALIZED VIEW mv_a SCHEDULE EVERY 6 HOURS AS SELECT ...;
CREATE OR REPLACE MATERIALIZED VIEW mv_b SCHEDULE CRON '0 0 6 * * ?' AT TIME ZONE 'Europe/Paris' AS SELECT ...;
CREATE OR REPLACE MATERIALIZED VIEW mv_c TRIGGER ON UPDATE AT MOST EVERY INTERVAL 15 MINUTES AS SELECT ...;

ALTER MATERIALIZED VIEW mv_a ALTER SCHEDULE EVERY 1 HOUR;   -- modifier le planning existant
ALTER MATERIALIZED VIEW mv_a DROP SCHEDULE;                  -- retirer le planning
ALTER MATERIALIZED VIEW mv_a ADD TRIGGER ON UPDATE;          -- ajouter un déclenchement (exemple de la doc)
```
| Forme | Limites |
|---|---|
| `EVERY n HOUR(S)` | 1 ≤ n ≤ 72 |
| `EVERY n DAY(S)` | 1 ≤ n ≤ 31 |
| `EVERY n WEEK(S)` | 1 ≤ n ≤ 8 |
| `CRON` | Quartz à 6 champs (secondes en premier, `?` dans un champ jour) ; sans `AT TIME ZONE`, fuseau de session (erreur s'il n'y en a pas) ; `AT TIME ZONE LOCAL` interdit |
| `TRIGGER ON UPDATE` | ≤ **10 sources** par MV ; `AT MOST EVERY` ≥ 1 min (défaut 1 min) ; ≤ 1 000 MV/ST en trigger on update ; sources Delta (tables, MV, ST) ou vues managées sur ces tables ; pas les tables OpenSharing |

- La syntaxe exacte de l'intervalle `AT MOST EVERY` (`INTERVAL 15 MINUTES`) est à vérifier dans ta version.
- Suivi : `DESCRIBE EXTENDED` (Refresh Information), Catalog Explorer, *Jobs & Pipelines* filtré sur le type « MV/ST ».

## Limites et coûts
| Limite | Détail |
|---|---|
| Colonnes d'identité, clés de substitution | **Non supportées** |
| Time travel | Non supporté |
| `OPTIMIZE`, `VACUUM`, `CLONE` | Non supportés (maintenance automatique) |
| CDF depuis une MV | Seulement si activé sur la MV (Beta) |
| `SUM` d'une colonne nullable entièrement NULL | Renvoie **0**, pas NULL |
| Fichiers sous-jacents | Peuvent contenir des données amont hors du schéma de la MV : ne pas partager le stockage avec des consommateurs non fiables |

- Coût : DBU **serverless Lakeflow pipelines**, proportionnel aux données traitées, même si le warehouse d'origine est classic ; suivi par tables système.
- Angle coût et incrémental (topic 05) : voir [05 — Incrémental](../05-cost-performance/04-incremental.md) ; MV dans les pipelines (topic 01) : voir [01 — Pipelines](../01-code-python-sql/04-pipelines.md).

## Tableaux de comparaison / de décision
| Besoin | Objet |
|---|---|
| Agrégat gold lu souvent, doit refléter corrections et suppressions | **Materialized view** |
| Ingestion en ajout seul, faible latence, chaque ligne traitée une fois | **Streaming table** |
| Alias logique sans stockage | Vue classique |
| Définition gouvernée d'une métrique à tout grain | **Metric view** (+ MV pour la vitesse) |
| Retraiter une fenêtre de faits | Flow `REPLACE WHERE` |

| | Materialized view | Streaming table | Vue |
|---|---|---|---|
| Stockage | Oui | Oui | Non |
| Updates/deletes de la source | **Reflétés** au refresh | Ignorés (ajouts seulement) | Toujours à jour (recalcul à la requête) |
| Incrémental | Oui (serverless, row tracking) | Oui (par nature) | — |
| Coût de lecture | Faible | Faible | Requête complète à chaque lecture |

## Pièges d'examen
- **Streaming table pour un agrégat qui doit refléter des corrections tardives** : c'est une MV.
- **`current_timestamp() AS refreshed_at`** dans le `SELECT` : recalcul complet à chaque refresh.
- **Refresh incrémental attendu sur un warehouse classic / compute classique** : serverless obligatoire.
- **Source Delta sans row tracking** : incrémental impossible pour certaines opérations.
- **`SUM` sur `DOUBLE`** : cast en `DECIMAL` pour rester incrémental.
- **Désactiver les deletion vectors** pour « aider » l'incrémental : la doc les recommande.
- **`INCREMENTAL STRICT` vs `INCREMENTAL`** : seul STRICT fait échouer un refresh non incrémentalisable ; `INCREMENTAL` se replie sur un complet.
- **Colonne `IDENTITY` dans une MV** : non supporté.
- **`OPTIMIZE` ou `VACUUM` sur une MV** : non supporté.
- **`PARTITIONED BY` + `CLUSTER BY`** sur une MV : interdit.

## Questions flash
1. Pourquoi une MV plutôt qu'une streaming table pour un agrégat gold avec données tardives ?
<details><summary>Réponse</summary>

La MV reflète au refresh les **updates et deletes** de la source et maintient l'agrégat complet ; la streaming table ne traite que les **ajouts**.
</details>

2. Quels computes peuvent créer une MV ?
<details><summary>Réponse</summary>

SQL warehouse **pro ou serverless**, compute serverless, ou un **pipeline** ; une MV autonome crée son propre pipeline serverless.
</details>

3. Deux prérequis du refresh incrémental ?
<details><summary>Réponse</summary>

**Serverless** et sources avec **row tracking** (Delta) ou Iceberg managé / MV / streaming tables ; deletion vectors recommandés.
</details>

4. Où `current_date()` est-il autorisé sans casser l'incrémental ?
<details><summary>Réponse</summary>

Seulement dans un **`WHERE`** portant sur **une seule** table d'entrée.
</details>

5. Politique par défaut et politique qui échoue au lieu de tout recalculer ?
<details><summary>Réponse</summary>

**`AUTO`** par défaut ; **`INCREMENTAL STRICT`** échoue (`MATERIALIZED_VIEW_NOT_INCREMENTALIZABLE`).
</details>

6. Comment savoir avant création si une requête est incrémentalisable ?
<details><summary>Réponse</summary>

`EXPLAIN CREATE MATERIALIZED VIEW ...`.
</details>

7. Quel événement de l'event log indique la technique de refresh ?
<details><summary>Réponse</summary>

`planning_information` (ex. `ROW_BASED`, `GROUP_AGGREGATE` ou `COMPLETE_RECOMPUTE`).
</details>

8. Limites de `TRIGGER ON UPDATE` ?
<details><summary>Réponse</summary>

**10 sources** max par MV, au plus une fois par `AT MOST EVERY` (≥ 1 min, défaut 1 min), 1 000 MV/ST max avec ce trigger.
</details>

9. Droits pour rafraîchir une MV dont on n'est pas propriétaire ?
<details><summary>Réponse</summary>

`SELECT` **et** `REFRESH` sur la MV, plus `USE CATALOG` / `USE SCHEMA`.
</details>

10. Citer trois limites d'une MV.
<details><summary>Réponse</summary>

Pas de colonne d'identité / clé de substitution, pas de time travel, pas d'`OPTIMIZE`/`VACUUM`/`CLONE`.
</details>

## Sources
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-materialized-view — syntaxe complète, SCHEDULE, TRIGGER ON UPDATE, droits, limites
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-materialized-view-refresh-policy — AUTO / INCREMENTAL / INCREMENTAL STRICT / FULL, DBR 17.3+
- https://docs.databricks.com/aws/en/optimizations/incremental-refresh — serverless, sources, opérateurs, causes de recalcul, techniques, cost model
- https://docs.databricks.com/aws/en/views/materialized — pipeline serverless, refresh SYNC/ASYNC, coûts, row tracking, limites
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-alter-materialized-view — ADD / ALTER / DROP SCHEDULE
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-refresh-full — `REFRESH ... [FULL] [SYNC | ASYNC]`
- https://docs.databricks.com/aws/en/ldp/best-practices/dimensional-modeling — dimensions en MV, REPLACE WHERE
- guide-officiel-oct-2026.pdf — question d'exemple 1 (MV vs streaming table) et 10 (MV + metric view)
