# Metric views — Databricks DE Professional
> Fiche détaillée du sujet « Metric views » de la mind map de [09 — Data Modeling](../09-data-modeling.md). Section(s) du guide officiel : **Section 9 — Data Modeling** (objectif 2 : « …Unity Catalog Metric Views for governed, reusable metric definitions… ») ; question d'exemple 10 du guide.

## L'essentiel en 5 lignes
- Principe : une metric view définit **une fois** mesures et dimensions ; on choisit le grain **à la requête**, et les ratios restent justes.
- Création : `CREATE VIEW ... WITH METRICS LANGUAGE YAML` ; **`version`** (spec, ex. `1.1`) et **`source`** obligatoires ; chaque mesure est une **fonction d'agrégation**.
- Requête : chaque mesure dans **`MEASURE()`** avec `GROUP BY` sur les fields ; **`SELECT *` est refusé** (`SELECT_STAR_NOT_SUPPORTED`).
- Versions : metric views dès **DBR 16.4** ; materialization et exemples YAML 1.1 de la doc : **DBR 17.3+** ; créer exige `CREATE TABLE` sur le schema.
- **Materialization** : `mode: relaxed`, MV gérées par un pipeline serverless, requêtes réécrites ; **interdite** avec row filter, masque, ABAC, paramètres ou `current_user()`.

## Pourquoi une metric view
- Objet Unity Catalog (cœur de « Unity Catalog semantics ») : **fields** (dimensions) et **measures** définis une fois, regroupés à la requête par n'importe quel field.

### Le problème de la question officielle
« Net revenue » calculé avec un SQL légèrement différent dans chaque dashboard, et dashboards lents. Réponse attendue : **définir la métrique une fois dans une metric view UC** (cohérence, gouvernance) **et** utiliser des **materialized views** pour les agrégats pré-calculés (vitesse).

| Mauvaise réponse | Pourquoi |
|---|---|
| Commentaire sur chaque dashboard expliquant le calcul | Ne garantit rien, chacun réécrit le SQL |
| Fichier de snippets SQL partagé en édition | Non gouverné, divergences |
| UDF Python copiée dans chaque notebook | Copies divergentes, non gouvernées, lentes |
| Vue classique avec `GROUP BY` figé | Grain fixé à la création |

### Vue classique vs metric view
- Une **vue classique** fige les regroupements et agrégations **à la création** ; pour un autre grain, il faut une autre vue (et souvent on moyenne des ratios, ce qui est faux).
- Une **metric view** sépare la **définition des mesures** des **fields** de regroupement : le moteur génère le bon calcul **au moment de la requête**.
- Exemple : panier moyen = `SUM(amount) / COUNT(DISTINCT order_id)`. Mensuel = recalculé sur le mois, **pas** moyenne des paniers journaliers.

### Consommateurs
- Éditeur SQL, notebooks, **dashboards AI/BI**, **Genie**, **alertes**, query profile.
- JDBC/ODBC (Thrift, DBR 17.3+), outils BI externes (**Power BI, Tableau, Sigma**), Excel Add-in, Google Sheets ; mode de compatibilité BI (DBR 18.0+).
- Métadonnées pour agents : `display_name`, `format`, `synonyms` (YAML 1.1).

## Définition YAML : version, source et jointures
### Structure
```sql
CREATE OR REPLACE VIEW prod.gold.sales_metrics
WITH METRICS LANGUAGE YAML AS $$
version: 1.1
comment: Métriques de ventes certifiées
source: prod.gold.fact_sales
filter: sale_date >= '2024-01-01'
joins:
  - name: customer
    source: prod.gold.dim_customer
    on: source.customer_sk = customer.customer_sk
  - name: product
    source: prod.gold.dim_product
    on: source.product_sk = product.product_sk
fields:
  - name: Sale Month
    expr: DATE_TRUNC('MONTH', sale_date)
  - name: Region
    expr: customer.region
    synonyms: [zone, territoire]
  - name: Category
    expr: product.category
measures:
  - name: Net Revenue
    expr: SUM(amount) - SUM(discount)
    format:
      type: currency
      currency_code: EUR
  - name: Order Count
    expr: COUNT(DISTINCT order_id)
  - name: Avg Order Value
    expr: SUM(amount) / COUNT(DISTINCT order_id)
$$;
```
- `format` (YAML 1.1) : `type: currency` + `currency_code` ISO-4217 obligatoire ; options `decimal_places`, `hide_group_separator`, `abbreviation`.

### Clés de premier niveau

| Clé | Règle |
|---|---|
| **`version`** | **Obligatoire** : version de la **spécification YAML** (`0.1` initiale, **`1.1`** actuelle), pas un numéro de révision de la vue |
| **`source`** | **Obligatoire** : table/vue à 3 niveaux, **requête SQL**, ou **autre metric view** (composition) |
| `fields` / `measures` | Au moins l'un des deux |
| `comment` | Description (YAML 1.1) |
| `filter` | Expression booléenne SQL appliquée à **toutes** les requêtes |
| `joins` | Tables jointes (étoile, flocon par `joins` imbriqués, DBR 17.3+) |
| `parameters` | Paramètres de requête (DBR 18.2+) : `name`, `data_type`, `default` optionnel |
| `materialization` | Pré-agrégations (voir plus bas) |

### Joins

| Clé | Règle |
|---|---|
| `name` | Alias pour référencer les colonnes jointes (`customer.region`) |
| `source` | Table à 3 niveaux ou requête SQL |
| `on` / `using` | L'un ou l'autre ; dans `on`, `source.col` = colonne de la source principale |
| `cardinality` | Défaut **`many_to_one`** ; `one_to_many` en DBR 18.1+ / YAML 1.1 (descendants aussi `one_to_many`) |
| `joins` imbriqués | Flocon (dimension → sous-dimension) |
| `rely.at_most_one_match` | Défaut `false` ; `true` = jointure **non validée** à l'exécution (résultats faux si elle n'est pas vraiment many-to-one) |
- Les tables jointes ne peuvent pas contenir de colonnes `MAP`.

## Fields et measures
### Fields (alias `dimensions`)
- `expr` obligatoire ; `name` obligatoire avant DBR 19 (dérivé de `expr` ensuite).
- Options : `comment`, `display_name` (≤ 255 caractères), `format`, `synonyms` (≤ 10, ≤ 255 caractères chacun).
- Un field peut référencer une colonne jointe (`customer.region`) ou une expression (`DATE_TRUNC('MONTH', sale_date)`).
- Les fields de type chaîne sont toujours `STRING`, même si la source est `CHAR`/`VARCHAR`.
- L'UI de Catalog Explorer génère `dimensions:` ; le SQL des exemples utilise `fields:` (synonymes).

### Measures
- `expr` **doit** utiliser des **fonctions d'agrégation** (`SUM`, `COUNT(DISTINCT ...)`, ratio de deux agrégats…).
- Une mesure peut combiner plusieurs agrégats : c'est ce qui rend les **ratios** corrects à tout grain.
- **Window measures** (`window` : `order`, `range` = `current` | `cumulative` | `trailing` | `leading` | `all`, `semiadditive` = `first` | `last`, défaut `last`, `offset`) : moyennes glissantes, comparaisons période sur période, cumuls ; soldes semi-additifs.
- **Level of detail** (`partition` avec `include` + `outer_aggregate`, ou `exclude`) : DBR 19.
- Une mesure avec `partition` ne peut pas avoir `window`.
- Noms uniques sans tenir compte de la casse ; nom avec ponctuation ou espaces → backticks à la requête.

```yaml
measures:
  - name: Trailing 7d Revenue
    expr: SUM(amount)
    window:
      - order: Sale Date
        range: trailing 7 day
        semiadditive: last
```
- `order` désigne un **field** (déterministe) ; `range` s'écrit `trailing <valeur> [<unité>] [inclusive | exclusive]`, par exemple `trailing 7 day`.

## Interroger une metric view avec MEASURE()
```sql
SELECT `Sale Month`, `Region`,
       MEASURE(`Net Revenue`),
       MEASURE(`Avg Order Value`)
FROM prod.gold.sales_metrics
WHERE `Region` = 'EU'
GROUP BY ALL
ORDER BY 1;

-- Même mesure, autre grain, sans nouvelle définition
SELECT `Category`, MEASURE(`Avg Order Value`) FROM prod.gold.sales_metrics GROUP BY ALL;

-- Résultat pré-agrégé réutilisé comme colonnes ordinaires : CTE
WITH m AS (
  SELECT `Region`, MEASURE(`Net Revenue`) AS net_revenue
  FROM prod.gold.sales_metrics GROUP BY ALL
)
SELECT * FROM m WHERE net_revenue > 1000000;
```
- Toute évaluation de mesure passe par **`MEASURE()`** ; en DBR 18.1+, `agg` est aussi accepté.
- `GROUP BY` (souvent `GROUP BY ALL`) sur les fields sélectionnés ; filtre sur un field par `WHERE`.
- `MEASURE()` ne s'appelle pas comme fonction de fenêtre (`OVER` interdit) ; `MEASURE(m) FILTER (WHERE cond)` est accepté en DBR 18.1+.
- Metric view paramétrée : appelée comme une **fonction table** avec des arguments nommés.
- **Jointures à la requête** (Beta, DBR 19) : joindre une metric view à une autre metric view, table ou vue, sur un field exposé.
- Voir la définition : `DESCRIBE TABLE EXTENDED prod.gold.sales_metrics AS JSON` (champ *View Text*).

## Pas de SELECT * sur une metric view
- `SELECT *` sur une metric view est **non supporté** (erreur `SELECT_STAR_NOT_SUPPORTED`) : lister les fields et envelopper chaque mesure dans `MEASURE()`.
- Lire une mesure **sans** `MEASURE()` : erreur.
- `spark.table("metric_view")` ou `SELECT *` dans un pipeline : méthodes non supportées ; écrire une requête explicite avec `MEASURE()`.
- Les wildcards (`source.* EXCEPT (o_comment)`, DBR 18.2+, YAML 1.1) existent **dans la définition**, pas dans les requêtes.

## Matérialisation en mode relaxed
### Bloc YAML
```yaml
materialization:
  schedule: every 6 hours
  mode: relaxed
  materialized_views:
    - name: baseline
      type: unaggregated
    - name: revenue_by_month_region
      type: aggregated
      dimensions:
        - Sale Month
        - Region
      measures:
        - Net Revenue
      cluster_by:
        - Sale Month
```

| Clé | Règle |
|---|---|
| `mode` | **Obligatoire**, seule valeur **`relaxed`** : la réécriture vérifie seulement que la MV a les fields et mesures demandés (pas la fraîcheur, ni `TIMEZONE`/`ANSI_MODE`, ni le déterminisme) |
| `materialized_views` | **Obligatoire** ; chaque entrée : `name`, `type` |
| `type: aggregated` | Combinaisons fields + mesures pré-calculées ; `dimensions:` même si la vue utilise `fields:` |
| `type: unaggregated` | Le modèle complet (source, joins, filter, fields) ; **une seule** par metric view ; les agrégées sont alors calculées à partir d'elle |
| `schedule` | Optionnel ; sans lui, seul le premier refresh a lieu ; **`TRIGGER ON UPDATE` non supporté** |
| `cluster_by` / `partition_by` | L'un ou l'autre, pas les deux |
| `refresh_policy` | `auto` (défaut), `incremental`, `incremental strict`, `full` (YAML 1.1, DBR 18 LTS+) ; échec : `METRIC_VIEW_MATERIALIZATION_NOT_INCREMENTALIZABLE` |

### Réécriture des requêtes

| Ordre | Correspondance | Condition |
|---|---|---|
| 1 | **Exacte** | Mêmes dimensions de `GROUP BY`, mesures incluses dans la MV |
| 2 | **Rollup** | Grain plus grossier ; mesures **additives** (`SUM`, `COUNT`, `MIN`, `MAX`…), filtres déterministes ; pas avec `one_to_many` |
| 3 | **Non agrégée** | Lit le jeu joint préparé ; toute forme de requête |
| 4 | **Sources** | Rien ne correspond : lecture directe |
- `COUNT(DISTINCT)`, mesures multi-agrégats (ratios) et window measures **ne sont pas** éligibles au rollup : prévoir une MV agrégée **exacte** pour eux.
- Les résultats réécrits datent du **dernier refresh** ; les requêtes non réécrites lisent les sources en direct (fraîcheur variable selon la requête).
- Vérifier : `EXPLAIN EXTENDED` (nœud `__materialization_mat_...`) ou l'insight du query profile ; les requêtes réécrites ne passent pas par le cache de résultats.
- Refresh manuel : `REFRESH MATERIALIZED VIEW prod.gold.sales_metrics` (DBR 18.0+) ou depuis la page du pipeline.

### Prérequis, limites, coûts
- **Serverless** activé (pipeline Lakeflow géré), compute DBR **17.3+**.
- **Interdit** si la metric view ou une source a un **row filter**, un **masque de colonne** ou une **policy ABAC** ; si la metric view a des **paramètres** ; avec des expressions dépendant de l'appelant comme `current_user()` et `is_member()` (`METRIC_VIEW_MATERIALIZATION_WITH_INVOKER_DEPENDENT_EXPRESSIONS_NOT_SUPPORTED`). Rappel : `current_user()` est un **alias déprécié de `session_user()`**.
- Fonctions non déterministes (`rand()`, `uuid()`) interdites dans les filtres de rollup.
- Gestion : `MANAGE` ou propriétaire ; le pipeline tourne **sous l'identité du propriétaire** ; changement de propriétaire en SQL (`ALTER VIEW ... SET OWNER TO`) sur un SQL warehouse **DBR 19.13+** (par Catalog Explorer, aucun minimum de version) ; transfert possible à un **groupe de compte** dont on est membre ou sur lequel on a *Assume* (pas `users`, `admins`, `account users`) : le pipeline tourne alors sous l'identité du groupe. Voir [07 — Propriété](../07-governance/06-propriete.md).
- Coûts : charges de pipeline Lakeflow ; tags personnalisés hérités du warehouse qui a exécuté la commande.
- Pipeline visible dans Catalog Explorer (*Refresh Schedule*), *Jobs & Pipelines* (onglet *System Managed*, Beta), `DESCRIBE EXTENDED`.
- ABAC côté sécurité : voir [06 — ABAC](../06-security-compliance/03-abac.md).

## Versions et runtimes par fonctionnalité (approfondissement)
À retenir pour l'examen : metric views dès **DBR 16.4** ; exemples de la doc (YAML 1.1) et `materialization` : **DBR 17.3+**.

| Spec | Ce qu'elle apporte |
|---|---|
| **0.1** | Version initiale |
| **1.1** | `comment`, métadonnées agents (`display_name`, `format`, `synonyms`), `cardinality` / `one_to_many`, `offset`, `inclusive`/`exclusive`, wildcards, `refresh_policy`. La doc ne donne pas de runtime minimal global pour la 1.1 : chaque ajout a le sien (tableau ci-dessous) |

| Fonctionnalité | DBR minimal |
|---|---|
| Metric views | 16.4 |
| Metric views `TEMPORARY` | 17.2 |
| Flocon, materialization, métadonnées agents (YAML 1.1), JDBC/ODBC via Thrift | 17.3 |
| `REFRESH MATERIALIZED VIEW` sur metric view | 18.0 |
| `refresh_policy` de materialization | 18 LTS |
| `one_to_many`, `rely.at_most_one_match`, `offset` daté | 18.1 |
| Paramètres, wildcards (`source.*`) | 18.2 |
| Jointures à la requête, relations entre metric views | 19 (**Beta**) |

- Les SQL warehouses sont mis à jour automatiquement : on ne fixe pas leur version.

## Gouvernance
- Créer : `SELECT` sur la source, **`CREATE TABLE`** et `USE SCHEMA` sur le schema cible, `USE CATALOG` sur le catalog, `CAN USE` sur un compute DBR 17.3+ pour les exemples de la doc (la création elle-même est supportée dès DBR 16.4).
- Même modèle de privilèges hiérarchique que les autres objets UC : `GRANT SELECT ON VIEW prod.gold.sales_metrics TO analysts` ; pas de nouveau privilège si les consommateurs lisent déjà le schema.
- Seul le **propriétaire** modifie la définition : transférer la propriété à un **groupe** pour l'édition collaborative (le groupe a besoin de `SELECT` sur les sources).
- Commentaires (clé `comment` du YAML) ; dépendances visibles dans l'onglet *Lineage* de Catalog Explorer. Angle gouvernance : voir [07 — Commentaires](../07-governance/01-commentaires.md) et [07 — Découverte](../07-governance/04-decouverte.md).

## Tableaux de comparaison / de décision

| Besoin | Objet |
|---|---|
| Une seule définition gouvernée, réutilisée à tout grain | **Metric view** |
| Dashboards lents sur grosses jointures | **Materialized view** (ou `materialization` de la metric view) |
| Les deux | Metric view **+** MV (séparées ou via `materialization`) |
| Ratio correct à tout grain | Mesure de metric view |
| Alias logique sans stockage | Vue classique |
| Sécurité ligne/colonne nécessaire + pré-calcul | Metric view **sans** materialization + MV séparées (la materialization est interdite avec filtres/masques/ABAC) |

| | Vue classique | Materialized view | Metric view |
|---|---|---|---|
| Grain | Figé | Figé | **Choisi à la requête** |
| Stockage | Non | Oui | Non (sauf `materialization`) |
| Ratios à tout grain | Non | Non | **Oui** |
| Requête | SQL normal | SQL normal | `MEASURE()`, pas de `SELECT *` |

## Pièges d'examen
- **Commentaire sur chaque dashboard** ou **UDF copiée** pour unifier une métrique : la réponse est une metric view.
- **Metric view seule pour la lenteur** : sans `materialization`, rien n'est pré-calculé → MV.
- **`SELECT *`** sur une metric view : `SELECT_STAR_NOT_SUPPORTED`.
- **Lire une mesure sans `MEASURE()`** : erreur.
- **`version` pris pour un numéro de révision**, ou **`source` oubliée** : `version` est la version de la spec (`1.1`), et les deux clés sont obligatoires.
- **Mesure sans fonction d'agrégation** (`expr: amount`) : invalide.
- **Moyenne de ratios journaliers** pour un ratio mensuel : faux.
- **Matérialiser une metric view avec masque, row filter ou ABAC** sur une source : non supporté.
- **`mode` autre que `relaxed`**, ou `TRIGGER ON UPDATE` dans `materialization` : non supportés.
- **`rely.at_most_one_match: true`** sur une jointure non many-to-one : mesures fausses.

## Questions flash
1. Quelles clés YAML sont obligatoires ?
<details><summary>Réponse</summary>

**`version`** et **`source`**, plus au moins un de `fields` / `measures`.
</details>

2. Que désigne `version: 1.1` ?
<details><summary>Réponse</summary>

La version de la **spécification YAML** des metric views, pas une révision de la vue ; les exemples 1.1 de la doc demandent DBR 17.3+.
</details>

3. Comment interroger une mesure ?
<details><summary>Réponse</summary>

``MEASURE(`Nom`)`` avec un `GROUP BY` sur les fields choisis (`agg` aussi en DBR 18.1+).
</details>

4. Que se passe-t-il avec `SELECT *` ?
<details><summary>Réponse</summary>

Erreur : non supporté (`SELECT_STAR_NOT_SUPPORTED`).
</details>

5. Différence clé entre une vue classique et une metric view ?
<details><summary>Réponse</summary>

La vue fige le grain à la création ; la metric view laisse grouper **à la requête** et recalcule correctement les ratios.
</details>

6. Cardinalité par défaut d'une jointure ?
<details><summary>Réponse</summary>

**`many_to_one`**.
</details>

7. Valeur obligatoire de `mode` dans `materialization` ?
<details><summary>Réponse</summary>

**`relaxed`**.
</details>

8. Ordre de réécriture des requêtes vers les matérialisations ?
<details><summary>Réponse</summary>

Correspondance **exacte**, puis **rollup**, puis **non agrégée**, sinon **sources**.
</details>

9. Trois cas qui interdisent la materialization ?
<details><summary>Réponse</summary>

Row filter / masque / **ABAC** sur la vue ou une source ; **paramètres** ; expressions dépendant de l'appelant (`current_user()`, alias déprécié de `session_user()`, `is_member()`).
</details>

10. Droits pour créer une metric view ?
<details><summary>Réponse</summary>

`SELECT` sur la source, **`CREATE TABLE`** et `USE SCHEMA` sur le schema cible, `USE CATALOG` ; compute DBR 17.3+ pour les exemples actuels.
</details>

## Points non confirmés
- **`SUM(MEASURE(...))`** (agrégat autour d'une mesure) : souvent présenté comme refusé, mais ni la page de requête, ni la référence de la fonction `measure`, ni la page d'erreurs `UNSUPPORTED_METRIC_VIEW_USAGE` ne le documentent. Sommer un ratio n'a de toute façon pas de sens.
- **YAML 1.1 dès DBR 17.2** : affirmé par d'anciennes versions de la doc ; la page de disponibilité actuelle ne fixe pas de minimum global pour la 1.1 (en 17.2 : seulement les metric views `TEMPORARY`).
- **`session_user()`** dans une metric view matérialisée : la doc cite `current_user()` et `is_member()` ; le blocage de `session_user()` (dont `current_user()` est l'alias) n'est pas écrit.
- **Lineage** : la doc AWS renvoie à l'onglet *Lineage*, la doc Azure a indiqué que les metric views ne le supportent pas. **Certification** des metric views : non documentée sur la page de gestion.

## Sources
- https://docs.databricks.com/aws/en/metric-views/ — définition, composants, consommateurs, vue classique vs metric view
- https://docs.databricks.com/aws/en/metric-views/data-modeling/syntax — référence YAML : clés, joins, fields, measures, window, materialization, versions
- https://docs.databricks.com/aws/en/business-semantics/metric-views/feature-availability — runtimes par fonctionnalité, spec 0.1 / 1.1, statuts Beta
- https://docs.databricks.com/aws/en/metric-views/create/sql — `CREATE VIEW ... WITH METRICS LANGUAGE YAML`, prérequis, droits
- https://docs.databricks.com/aws/en/uc-semantics/metric-views/query — `MEASURE()`, `agg`, `SELECT *` non supporté, paramètres, jointures Beta, `DESCRIBE ... AS JSON`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/measure — `MEASURE()` : pas d'`OVER`, `FILTER (WHERE ...)` en DBR 18.1+
- https://docs.databricks.com/aws/en/uc-semantics/agent-metadata — `format` (currency, `currency_code`)
- https://docs.databricks.com/aws/en/metric-views/materialization — materialization, `relaxed`, types, réécriture, limites, propriétaire, coûts
- https://docs.databricks.com/aws/en/uc-semantics/metric-views/manage — grants, propriétaire, édition collaborative, lineage
- https://docs.databricks.com/aws/en/sql/language-manual/functions/current_user — `current_user` déprécié, alias de `session_user`
- guide-officiel-oct-2026.pdf — question d'exemple 10 (metric view + materialized views)
