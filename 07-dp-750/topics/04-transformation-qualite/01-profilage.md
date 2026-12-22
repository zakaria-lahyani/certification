# Profilage des données : statistiques et distributions — DP-750
> Fiche détaillée du sujet « Profilage » de [04 — Nettoyage, transformation et qualité](../04-transformation-qualite.md). Objectif(s) officiel(s) : **Profile data to generate summary statistics and assess data distributions** (texte anglais du programme).

## L'essentiel en 5 lignes
- Profiler, c'est mesurer avant de corriger : taux de NULL, cardinalité, min/max, percentiles et forme de la distribution, colonne par colonne.
- Notebook : `display(df)` puis **+ > Data Profile** (DBR 9.1 LTS+), ou `dbutils.data.summarize(df)` qui analyse **tout** le DataFrame.
- `summarize` est **approché** par défaut ; `precise=True` (DBR 10.4 LTS+) rend tout exact, sauf histogrammes et percentiles.
- SQL : `count_if`, `approx_count_distinct`, `percentile_approx`, `histogram_numeric`, `skewness`, `approx_top_k` construisent un profil réutilisable et planifiable.
- `ANALYZE TABLE ... FOR ALL COLUMNS` sert l'**optimiseur** ; le **data profiling** (data quality monitoring) suit la distribution **dans le temps**.

## Ce que veut dire « profiler » à l'examen
Le programme parle de **summary statistics** et de **data distributions**. Une question de profilage cherche presque toujours l'une de ces mesures :

| Mesure | Question métier | Fonction typique |
|---|---|---|
| Volume | Combien de lignes ? Le lot est-il complet ? | `count(*)` |
| Complétude | Quel pourcentage de valeurs manque ? | `count_if(c IS NULL) / count(*)` |
| Cardinalité | Combien de valeurs distinctes ? La colonne est-elle une clé ? | `count(DISTINCT c)`, `approx_count_distinct(c)` |
| Tendance centrale | Valeur typique ? | `avg`, `median`, `mode` |
| Dispersion | Écart des valeurs ? | `stddev`, `min`, `max`, percentiles |
| Forme | Distribution symétrique, queue longue, pics ? | `skewness`, `kurtosis`, `histogram_numeric` |
| Valeurs fréquentes | Valeurs dominantes, codes « poubelle » (`N/A`, `0`, `1900-01-01`) ? | `approx_top_k`, `GROUP BY ... ORDER BY count DESC` |
| Longueur et format | Les codes ont-ils tous la même forme ? | `length`, `rlike` |

- **Ratio de cardinalité** = distincts / lignes. Proche de 1 : candidate de clé (à confirmer par un contrôle d'unicité, voir [03 — Contrôles de validation](03-controles-validation.md)). Très faible : colonne catégorielle (statut, pays).
- **Moyenne très différente de la médiane** : distribution asymétrique ou valeurs aberrantes ; la médiane résiste mieux aux extrêmes.
- **Valeurs aberrantes** : règle classique de l'écart interquartile, valeur hors de `[Q1 − 1,5 × IQR ; Q3 + 1,5 × IQR]` avec `IQR = Q3 − Q1`.

## Les outils du notebook
### Data Profile depuis le résultat d'un `display`
```python
df = spark.read.table("main.bronze.orders")
display(df)          # puis, dans la sortie : + > Data Profile
```
- Disponible en **Databricks Runtime 9.1 LTS et plus**. Le clic lance une **nouvelle commande** qui calcule le profil du DataFrame.
- Le profil donne des statistiques pour les colonnes **numériques, chaînes et dates**, et un **histogramme** de distribution par colonne.
- Plus léger : dans un tableau de résultats, sélectionner des en-têtes de colonnes puis **Open selection details** affiche des statistiques de profilage dans un panneau latéral.
- Le tableau de résultats d'un `display` est **tronqué** (plus de 10 000 lignes ou plus de 2 Mo) : un tri ou un filtre dans l'UI ne s'applique qu'aux lignes renvoyées, sauf si l'on choisit **Full dataset**.

### `dbutils.data.summarize`
```python
dbutils.data.summarize(df)                 # statistiques approchées (défaut)
dbutils.data.summarize(df, precise=True)   # DBR 10.4 LTS+ : plus précis, plus lent
```
- Statut : **Public Preview** ; signature `summarize(df: Object, precise: boolean): void`. Accepte un DataFrame Spark ou pandas, en Python, Scala et R.
- Le résultat est **affiché**, pas renvoyé : la fonction ne produit pas de DataFrame réutilisable. Pour stocker un profil, écrire sa propre requête d'agrégats (section suivante).
- La commande **analyse tout le contenu** du DataFrame : sur une très grosse table, c'est coûteux. On profile alors un échantillon (`df.sample(0.01)`) ou une partition récente.

| `precise` | Comportement documenté |
|---|---|
| `False` (défaut) | Distincts des colonnes catégorielles : **~5 %** d'erreur relative en forte cardinalité. Fréquences des valeurs : jusqu'à **0,01 %** d'erreur au-delà de 10 000 valeurs distinctes. Histogrammes et percentiles : jusqu'à **0,01 %** d'erreur rapportée au nombre de lignes. |
| `True` | Toutes les statistiques sont **exactes**, sauf histogrammes et percentiles des colonnes numériques (jusqu'à **0,0001 %**). |

- L'affichage utilise la notation SI pour les valeurs < 0,01 ou > 10 000 (`1.25e-15` s'affiche `1.25f`), avec `B` pour 10⁹.

### `describe()` et `summary()`
Déjà détaillés dans la fiche DE Associate [Dédoublonnage et agrégats](../../../01-databricks-de-associate/topics/03-transformation-modeling/04-dedup-et-agregats.md) : `describe()` donne count, mean, stddev, min, max ; `summary()` ajoute 25 %, 50 %, 75 % (approchés) ; les deux renvoient des colonnes **string**. Avantage par rapport à `summarize` : ce sont des **DataFrames**, donc enregistrables.

### Genie Code
Le tutoriel EDA de Microsoft Learn propose d'utiliser **Genie Code**, l'assistant de code du notebook, pour générer du code de profilage et de nettoyage à partir d'un prompt. À l'examen, ce n'est jamais la réponse à « calculer des statistiques fiables » : il **écrit** du code, il ne remplace pas une mesure.

## Un profil SQL réutilisable
```sql
-- Profil d'une colonne numérique, une ligne de résultat
SELECT
  count(*)                                   AS n_rows,
  count_if(amount IS NULL)                   AS n_null,
  round(100 * count_if(amount IS NULL) / count(*), 2) AS pct_null,
  approx_count_distinct(amount)              AS n_distinct_approx,
  min(amount) AS min_v, max(amount) AS max_v,
  avg(amount) AS mean_v, median(amount) AS median_v, stddev(amount) AS std_v,
  percentile_approx(amount, array(0.25, 0.5, 0.75)) AS quartiles,
  skewness(amount)                           AS skew,
  kurtosis(amount)                           AS kurt,
  histogram_numeric(amount, 10)              AS histo_10_bins
FROM main.bronze.orders;
```
```sql
-- Profil d'une colonne catégorielle
SELECT count(*) AS n, count(DISTINCT status) AS n_distinct,
       mode(status) AS most_frequent,
       approx_top_k(status, 5) AS top5            -- valeurs et comptages approchés
FROM main.bronze.orders;
```
```python
# Taux de NULL de toutes les colonnes (F.count_if : Spark 3.5+)
from pyspark.sql import functions as F
df = spark.read.table("main.bronze.orders")
display(df.select([ (F.count_if(F.col(c).isNull()) / F.count(F.lit(1))).alias(c) for c in df.columns ]))
```

| Fonction | Ce qu'elle renvoie | Remarque |
|---|---|---|
| `count_if(expr)` | Nombre de lignes où `expr` est vraie | Plus lisible que `sum(CASE WHEN ...)` |
| `approx_count_distinct(c [, rsd])` | Distincts estimés (HyperLogLog++) | `rsd` 0,05 par défaut |
| `percentile(c, p)` | Percentile **exact** | Coûteux en forte volumétrie |
| `percentile_approx(c, p [, accuracy])` = `approx_percentile` | Percentile approché | `p` peut être un tableau |
| `median(c)` | Médiane | |
| `mode(c)` | Valeur la plus fréquente, **non NULL** | |
| `approx_top_k(c [, k])` | Les `k` valeurs les plus fréquentes et leurs comptages approchés | |
| `histogram_numeric(c, nb)` | Tableau de paires (centre du bin, hauteur) | Pour une distribution numérique |
| `skewness(c)` / `kurtosis(c)` | Asymétrie / aplatissement | Skewness > 0 : queue à droite |

- Un profil SQL s'enregistre dans une table (`INSERT INTO main.ops.profiles SELECT current_timestamp(), ...`) et se **planifie** dans un job : c'est la réponse quand l'énoncé veut **historiser** les statistiques ou **alerter** dessus.

## Lire un profil : exemple commenté
Profil de `amount` sur 1 000 000 de lignes de commandes :

| Statistique | Valeur | Lecture |
|---|---|---|
| `n_null` | 31 200 (3,1 %) | Complétude à surveiller ; vérifier si c'est un statut (commande annulée) ou une perte à l'ingestion |
| `min` | −5 | Valeur impossible pour un montant de commande : contrôle de plage à poser |
| `max` | 1 250 000 | Aberrant probable (saisie en centimes ?) : comparer au P99 |
| `median` / `mean` | 42 / 96 | Moyenne tirée par la queue : distribution asymétrique |
| `percentile_approx(amount, 0.99)` | 610 | Le maximum est 2 000 fois le P99 : quelques valeurs extrêmes |
| `skewness` | 38,4 | Forte asymétrie à droite |
| `approx_top_k(amount, 3)` | `0` (18 000), `9.99`, `19.99` | `0` est-il un vrai montant ou un manquant déguisé ? |

Décisions qui en découlent : règle `amount IS NULL OR amount >= 0`, investigation des montants > P99 × 100, `nullif(amount, 0)` si `0` signifie « inconnu », et médiane plutôt que moyenne dans les rapports. Le profil ne corrige rien : il **justifie** les règles de la [fiche 03](03-controles-validation.md).

## Les statistiques de table : `ANALYZE TABLE`
```sql
ANALYZE TABLE main.silver.orders COMPUTE STATISTICS;                    -- lignes + taille
ANALYZE TABLE main.silver.orders COMPUTE STATISTICS NOSCAN;             -- taille seule, sans scan
ANALYZE TABLE main.silver.orders COMPUTE STATISTICS FOR COLUMNS amount, status;
ANALYZE TABLE main.silver.orders COMPUTE STATISTICS FOR ALL COLUMNS;
ANALYZE TABLES IN main.silver COMPUTE STATISTICS NOSCAN;                -- tout un schéma

DESC EXTENDED main.silver.orders amount;
-- col_name, data_type, comment, min, max, num_nulls, distinct_count, avg_col_len, max_col_len, histogram
```
- Rôle : des statistiques **estimées** pour l'**optimiseur** (choix du plan de jointure, etc.). Ce n'est pas un outil d'analyse métier, mais `DESC EXTENDED t col` permet de lire `num_nulls` et `distinct_count` sans scanner soi-même.
- **Predictive optimization** lance `ANALYZE` automatiquement sur les **tables managées Unity Catalog** ; Databricks recommande de l'activer.
- `COMPUTE DELTA STATISTICS` (DBR 14.3 LTS+) recalcule les statistiques du **journal Delta** (data skipping) ; avec `DELTA`, les statistiques de l'optimiseur ne sont pas collectées.
- La clause `PARTITION` n'est **pas supportée** pour les tables Delta.

## Suivre le profil dans le temps : data profiling
- Le **data profiling** (ex-Lakehouse Monitoring, famille *data quality monitoring*) calcule à chaque rafraîchissement des tables de **métriques de profil** et de **dérive** (drift), avec un dashboard et des alertes possibles. Profils : *Snapshot*, *Time series*, *Inference*.
- L'**anomaly detection**, activée par **schéma**, surveille la fraîcheur et la complétude sans règle à écrire.
- Détail : [Qualité des données](../../../01-databricks-de-associate/topics/03-transformation-modeling/07-qualite-des-donnees.md) (DE Associate) et [Alertes SQL](../../../02-databricks-de-professional/topics/04-monitoring-alerting/04-alertes-sql.md) (DE Pro).
- Règle : profil **ponctuel** pour explorer (notebook) ; profil **récurrent** pour détecter une dérive (data profiling ou requête planifiée).

## L'angle Azure : Microsoft Purview
- Microsoft Purview Unified Catalog sait **profiler** et lancer des **data quality scans** sur des tables Azure Databricks Unity Catalog. La connexion passe par un **access token** stocké dans **Azure Key Vault** (pas de managed identity pour Databricks) et par un **SQL warehouse** du workspace.
- Mais les fonctions de **data governance** de Purview sont en **retrait** : plus de nouveaux comptes, maintenance jusqu'au **12 novembre 2027**, consolidation dans Microsoft Fabric. Les fonctions de sécurité et conformité de Purview ne sont pas concernées.
- Pour un scénario DP-750 centré sur l'ingénierie Databricks, la réponse attendue est un outil **natif** (data profile, requête de profil, data profiling). Purview n'a de sens que si l'énoncé parle d'une gouvernance déjà centralisée dans Purview.

## Tableaux de comparaison / de décision

| Besoin | Outil | Pourquoi pas l'autre |
|---|---|---|
| Premier coup d'œil, interactif, histogrammes | `display(df)` → **Data Profile** | `describe()` n'a ni histogramme ni percentile |
| Profil complet en une commande, dans un notebook | `dbutils.data.summarize(df)` | Résultat affiché seulement, pas de DataFrame |
| Statistiques **exactes** de distincts et de fréquences | `summarize(df, precise=True)` | Le défaut est approché (~5 % sur les distincts) |
| Profil stocké, comparé d'un jour à l'autre, alertable | Requête SQL d'agrégats planifiée dans un job, écrite dans une table | `summarize` ne renvoie rien |
| Quartiles dans un DataFrame | `df.summary()` | `describe()` n'a pas les quartiles |
| Distribution numérique en N classes | `histogram_numeric(c, N)` | `approx_top_k` vise les valeurs fréquentes |
| Statistiques pour l'optimiseur | `ANALYZE TABLE ... FOR ALL COLUMNS` (ou predictive optimization) | Ce n'est pas un rapport de qualité |
| Dérive d'une distribution dans le temps | **Data profiling** (tables de métriques de dérive) | Un profil ponctuel ne compare pas deux périodes |
| Table qui n'est plus alimentée | **Anomaly detection** (fraîcheur) | Le profil décrit le contenu, pas le rythme d'arrivée |

| Signal du profil | Interprétation | Action probable |
|---|---|---|
| `pct_null` élevé sur une clé | Lignes inexploitables | Filtrer, mettre en quarantaine, `NOT NULL` en silver |
| `n_distinct` = `n_rows` | Candidate de clé | Contrôle d'unicité, PK informative |
| `n_distinct` < `n_rows` sur un identifiant | Doublons | Dédoublonnage par `row_number` |
| Valeur sentinelle dominante (`0`, `N/A`, `1900-01-01`) | NULL déguisé | `nullif`, règle de qualité |
| `skewness` fort, moyenne ≫ médiane | Queue longue, aberrants | Contrôle de plage, médiane plutôt que moyenne |
| Une valeur de clé très fréquente | Skew de jointure ou d'agrégation | Voir le topic 06 (optimisation) |

## Pièges d'examen
- Croire que `dbutils.data.summarize` travaille sur un échantillon : il analyse **tout** le DataFrame, d'où le coût.
- Croire que `precise=True` rend **tout** exact : histogrammes et percentiles restent approchés (0,0001 %).
- Chercher à enregistrer le résultat de `summarize` dans une table : il ne renvoie rien, il faut une requête d'agrégats.
- Utiliser `ANALYZE TABLE` pour « produire un rapport de qualité » : il alimente l'optimiseur, il ne remplace pas un profil.
- Oublier que la Data Profile d'un notebook demande DBR 9.1 LTS+, et `precise` DBR 10.4 LTS+.
- Prendre `count(c)` pour le nombre de lignes : il ignore les NULL ; le taux de NULL se calcule avec `count_if(c IS NULL)` ou `count(*) - count(c)`.
- Lire un tri ou un filtre de l'UI comme valable sur toute la table : le résultat d'un `display` est tronqué (10 000 lignes ou 2 Mo).
- Choisir un profil ponctuel quand l'énoncé parle de **dérive** dans le temps : c'est le data profiling.
- Proposer Microsoft Purview par réflexe « Azure » : ses fonctions de gouvernance sont en retrait, l'outil natif Databricks est attendu.
- Confondre `mode` (valeur la plus fréquente) et `median` (valeur centrale).

## Questions flash
1. Comment générer un profil de données depuis la sortie d'un notebook ?
<details><summary>Réponse</summary>

`display(df)`, puis **+ > Data Profile** à côté de l'onglet *Table* (DBR 9.1 LTS+).
</details>

2. Que change `precise=True` dans `dbutils.data.summarize` ?
<details><summary>Réponse</summary>

Les statistiques deviennent exactes, sauf les histogrammes et percentiles numériques (erreur ≤ 0,0001 % au lieu de 0,01 %). Disponible en DBR 10.4 LTS+.
</details>

3. Quelle erreur relative sur les distincts en mode par défaut ?
<details><summary>Réponse</summary>

Environ 5 % pour les colonnes catégorielles à forte cardinalité.
</details>

4. Pourquoi `summarize` est-il coûteux sur une grosse table ?
<details><summary>Réponse</summary>

Il analyse le contenu **complet** du DataFrame ; on profile alors un échantillon ou une partition récente.
</details>

5. Quelle fonction SQL renvoie un histogramme d'une colonne numérique ?
<details><summary>Réponse</summary>

`histogram_numeric(expr, numBins)` : un tableau de paires (centre de classe, hauteur).
</details>

6. Comment obtenir les 5 valeurs les plus fréquentes d'une colonne en une passe ?
<details><summary>Réponse</summary>

`approx_top_k(c, 5)` (comptages approchés) ; en exact, `GROUP BY c ORDER BY count(*) DESC LIMIT 5`.
</details>

7. Quels champs affiche `DESC EXTENDED t col` après `ANALYZE ... FOR COLUMNS col` ?
<details><summary>Réponse</summary>

`min`, `max`, `num_nulls`, `distinct_count`, `avg_col_len`, `max_col_len`, `histogram`.
</details>

8. Que fait `ANALYZE TABLE t COMPUTE STATISTICS NOSCAN` ?
<details><summary>Réponse</summary>

Il collecte seulement la taille en octets, sans scanner la table.
</details>

9. Quel outil pour détecter qu'une distribution dérive d'une semaine à l'autre ?
<details><summary>Réponse</summary>

Le **data profiling** (data quality monitoring), qui produit des métriques de profil et de dérive à chaque rafraîchissement.
</details>

10. Une moyenne de 900 et une médiane de 40 : que conclure ?
<details><summary>Réponse</summary>

Distribution très asymétrique à droite (queue longue ou valeurs aberrantes) : vérifier `skewness`, les percentiles hauts et poser un contrôle de plage.
</details>

## Points non confirmés
- La liste exacte des statistiques affichées par la Data Profile du notebook (zéros, manquants, etc.) n'est pas détaillée dans la page Microsoft Learn actuelle, qui dit seulement « summary statistics for numeric, string, and date columns as well as histograms » (à vérifier dans l'UI).

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/notebooks/eda-tutorial — Generate a data profile (DBR 9.1 LTS+, + > Data Profile, colonnes numériques, chaînes, dates, histogrammes), Genie Code
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/databricks-utils — `dbutils.data.summarize` : Public Preview, analyse complète, `precise` (DBR 10.4 LTS+), marges d'erreur, notation SI
- https://learn.microsoft.com/en-us/azure/databricks/notebooks/notebook-outputs — selection details, troncature 10 000 lignes / 2 Mo, filtre sur Full dataset
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-functions-builtin — `count_if`, `approx_top_k`, `histogram_numeric`, `skewness`, `kurtosis`, `median`, `mode`, `percentile`, `percentile_approx`
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-syntax-aux-analyze-compute-statistics — syntaxe `ANALYZE TABLE`, NOSCAN, FOR COLUMNS, DELTA, sortie `DESC EXTENDED`, predictive optimization
- https://learn.microsoft.com/en-us/purview/unified-catalog-data-quality-azure-databricks-unity-catalog — profilage Purview sur UC, access token dans Key Vault, retrait de la gouvernance Purview (maintenance jusqu'au 12/11/2027)
