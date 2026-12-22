# SCD, tables d'historique et granularité — DP-750
> Fiche détaillée du sujet « Historique » de [03 — Modélisation et ingestion](../03-modelisation-ingestion.md). Objectif(s) officiel(s) : **Choose a slowly changing dimension (SCD) type** ; **Design and implement a temporal (history) table to record changes over time** ; **Choose granularity on a column or table based on requirements** ; **Ingest data by using a change data capture (CDC) feed**.

## L'essentiel en 5 lignes
- Principe : on choisit le traitement de chaque **attribut** (écraser, versionner, garder l'ancien) selon la question métier, puis le **grain** des tables.
- SCD 0 ne change jamais, SCD 1 écrase, SCD 2 ajoute une version (clé de substitution, `valid_from`, `valid_to`, `is_current`), SCD 3 garde la valeur précédente dans une colonne.
- SCD 2 en Databricks : `AUTO CDC … STORED AS SCD TYPE 2` dans un pipeline (recommandé), ou `MERGE` en batch avec le motif des « mises à jour préparées ».
- Table d'historique (temporelle) : **CDF** + `table_changes()`, time travel limité par la rétention (7 jours de fichiers, 30 jours de log), et copie persistée pour l'audit long.
- Granularité : déclarer le grain avant les colonnes ; le grain **atomique** est le plus sûr, les agrégats se font ensuite (materialized views).

## Choisir un type de SCD
### Les quatre types du module Microsoft

| | Type 0 | Type 1 | Type 2 | Type 3 |
|---|---|---|---|---|
| Comportement | Valeur d'origine conservée, jamais mise à jour | **Écrase** la valeur | **Nouvelle ligne** par version | Colonne `previous_*` à côté de la valeur courante |
| Historique | L'original seulement | Aucun | **Complet** | Limité (une ou quelques valeurs) |
| Stockage | Minimal | Minimal | Élevé | Modéré |
| Complexité des requêtes | Simple | Simple | Élevée | Modérée |
| Lien avec les faits | Clé naturelle | Clé naturelle | **Clé de substitution** | Clé naturelle |
| Usage typique | Date de naissance, date d'inscription, exigence d'audit | Correction d'erreur, email, téléphone | Région de vente au moment de la vente, territoires | Comparer avant / après une réorganisation |

- Le scénario fil rouge : un client passe de Seattle à Portland. Type 1 : ses ventes passées « déménagent » à Portland dans les agrégats. Type 2 : chaque vente reste attribuée à la ville du moment. Type 3 : on sait seulement qu'il était à Seattle avant.
- **Stratégie mixte** : une même dimension combine les types **par colonne**. Exemple : date d'inscription en type 0, email en type 1, région de vente en type 2.
- Réserver le type 2 aux attributs qui changent une décision métier ; un attribut qui change trop souvent (*rapidly changing*) a sa place dans la table de **faits**.
- Le type 3 est le moins utilisé : une seule valeur précédente, une colonne de plus par attribut suivi, et il est mal géré par les modèles sémantiques.

### Colonnes d'une dimension SCD 2

| Colonne | Rôle |
|---|---|
| Clé de substitution (`customer_sk`) | Identifie une **version** ; référencée par les faits |
| Clé naturelle (`customer_id`) | Identifiant de la source, répété sur chaque version |
| `valid_from` | Début de validité de la version |
| `valid_to` | Fin de validité ; une date lointaine (`9999-12-31`) ou `NULL` pour la version courante |
| `is_current` | Booléen de la version active (recherche de clé au chargement des faits) |

## Implémenter un SCD 2
### Option recommandée : AUTO CDC dans un pipeline
- `CREATE FLOW … AS AUTO CDC INTO dim FROM STREAM(src) KEYS (…) SEQUENCE BY … STORED AS SCD TYPE 2` : gère le **désordre** des événements, les deletes (`APPLY AS DELETE WHEN`) et ajoute `__START_AT` / `__END_AT`. La version courante est celle où `__END_AT IS NULL`.
- La doc Azure Databricks (page `MERGE`) renvoie explicitement vers AUTO CDC pour le SCD 1 et 2 « *to ensure that out of order records are handled correctly* ».
- Syntaxe complète et options (`TRACK HISTORY ON`, `FROM SNAPSHOT`) : fiches DE Pro listées dans la fiche de topic.

### Option batch : MERGE avec les « mises à jour préparées »
Un seul `MERGE` ne peut pas, pour la même ligne source, **fermer** l'ancienne version et **insérer** la nouvelle. Le motif classique duplique les lignes modifiées : une copie avec la clé (pour fermer), une copie avec une clé `NULL` (qui ne correspond à rien, donc insérée).

```sql
CREATE TABLE IF NOT EXISTS prod.gold.dim_customer (
  customer_sk BIGINT GENERATED ALWAYS AS IDENTITY,
  customer_id STRING NOT NULL,
  customer_name STRING,
  city STRING,
  region STRING,
  valid_from TIMESTAMP NOT NULL,
  valid_to   TIMESTAMP NOT NULL,
  is_current BOOLEAN NOT NULL
) TBLPROPERTIES (delta.enableChangeDataFeed = true);

MERGE INTO prod.gold.dim_customer AS t
USING (
  -- a) toutes les lignes source, avec leur clé : fermeture des versions modifiées, insertion des nouveaux clients
  SELECT s.customer_id AS merge_key, s.* FROM prod.silver.customers_latest s
  UNION ALL
  -- b) les lignes modifiées une seconde fois, clé NULL : elles seront insérées comme nouvelle version
  SELECT NULL AS merge_key, s.*
  FROM prod.silver.customers_latest s
  JOIN prod.gold.dim_customer t
    ON s.customer_id = t.customer_id AND t.is_current
  WHERE NOT (s.city <=> t.city) OR NOT (s.region <=> t.region)
) AS u
ON t.customer_id = u.merge_key AND t.is_current
WHEN MATCHED AND (NOT (t.city <=> u.city) OR NOT (t.region <=> u.region)) THEN
  UPDATE SET t.is_current = false, t.valid_to = u.updated_at
WHEN NOT MATCHED THEN
  INSERT (customer_id, customer_name, city, region, valid_from, valid_to, is_current)
  VALUES (u.customer_id, u.customer_name, u.city, u.region, u.updated_at,
          TIMESTAMP '9999-12-31 00:00:00', true);
```
- La source doit avoir **une seule ligne par clé** (dédupliquée, par exemple la dernière par `updated_at`) : sinon `MERGE` échoue, car une ligne cible ne peut correspondre qu'à une ligne source.
- `<=>` compare sans être piégé par les `NULL` ; `<>` renverrait `NULL` si l'une des valeurs est nulle, et la modification serait ignorée.
- La colonne `IDENTITY` se remplit seule : on ne l'écrit pas dans l'`INSERT`.
- Une modification de `customer_name` seule (attribut de type 1) demanderait une clause `WHEN MATCHED` supplémentaire qui fait un `UPDATE` sur place. C'est la stratégie mixte.
- Limite de ce motif : il suppose des lots arrivés dans l'ordre. Pour un flux CDC désordonné, AUTO CDC.

### Requêtes sur une dimension SCD 2
```sql
-- État à une date (une ligne par client)
SELECT customer_id, city FROM prod.gold.dim_customer
WHERE valid_from <= TIMESTAMP '2027-06-15 12:00:00'
  AND valid_to   >  TIMESTAMP '2027-06-15 12:00:00';

-- Jointure des faits avec la version valide au moment de l'événement
SELECT f.order_id, f.amount, d.region
FROM prod.gold.fact_orders f
JOIN prod.gold.dim_customer d
  ON f.customer_id = d.customer_id
 AND f.order_ts >= d.valid_from AND f.order_ts < d.valid_to;
```
Plus simple et plus rapide en BI : stocker `customer_sk` dans la table de faits au chargement (recherche sur `is_current`), comme le recommande la modélisation dimensionnelle.

## Concevoir une table d'historique (temporelle)
### SCD 2 ou table temporelle ?
| | SCD 2 | Table temporelle (historique technique) |
|---|---|---|
| Question | « Quelle était la région du client au moment de la vente ? » | « Quelle valeur avait cette ligne mardi à 14 h, et quel chargement l'a changée ? » |
| Public | Analystes, BI | Ingénieurs, audit, conformité |
| Versions | Significatives pour le métier, attributs choisis | **Chaque** changement de ligne, toutes colonnes |
| Outils Databricks | AUTO CDC SCD 2, `MERGE` | **CDF**, time travel, `DESCRIBE HISTORY`, table d'historique persistée |

Il n'y a pas de syntaxe de table temporelle « système » comme dans SQL Server : le module Microsoft construit l'historique technique avec les briques de Delta Lake.

### Brique 1 : le Change Data Feed
```sql
ALTER TABLE prod.bronze.sales_transactions
  SET TBLPROPERTIES (delta.enableChangeDataFeed = true);

SELECT transaction_id, amount, _change_type, _commit_version, _commit_timestamp
FROM table_changes('prod.bronze.sales_transactions', '2027-01-01', '2027-01-31')
WHERE _change_type IN ('insert', 'update_postimage', 'delete')
ORDER BY _commit_timestamp;
```
- `_change_type` : `insert`, `update_preimage`, `update_postimage`, `delete`. Plus `_commit_version` et `_commit_timestamp`.
- Le CDF est **désactivé** par défaut et n'enregistre que les changements **postérieurs** à son activation.
- C'est aussi la source d'une ingestion par **flux CDC** entre tables Delta : `readChangeFeed = true` en streaming, puis AUTO CDC ou `MERGE` (détail dans DE Pro).

### Brique 2 : le time travel (court terme)
```sql
SELECT * FROM prod.bronze.sales_transactions TIMESTAMP AS OF '2027-01-15 14:30:00';
SELECT * FROM prod.bronze.sales_transactions VERSION AS OF 42;
DESCRIBE HISTORY prod.bronze.sales_transactions;
```
| Propriété | Défaut | Rôle |
|---|---|---|
| `delta.deletedFileRetentionDuration` | **7 jours** | Âge minimal avant que `VACUUM` supprime un fichier retiré |
| `delta.logRetentionDuration` | **30 jours** | Durée du journal (historique des versions) |

- Pour allonger, régler les **deux** propriétés ensemble (le journal doit couvrir au moins la rétention des fichiers). Coût : stockage en plus.
- Le time travel n'est pas une sauvegarde ni un historique long terme.

### Brique 3 : la table d'historique persistée (long terme)
```python
(spark.readStream
   .option("readChangeFeed", "true")
   .table("prod.bronze.sales_transactions")
   .writeStream
   .option("checkpointLocation", "/Volumes/prod/audit/_checkpoints/sales_history")
   .trigger(availableNow=True)                  # lancé après chaque chargement par Lakeflow Jobs
   .toTable("prod.audit.sales_transactions_history"))
```
- La table d'audit est en **ajout seul** : chaque événement de changement y reste, au-delà de la rétention du time travel et du CDF.
- Planifier ce flux juste après le chargement de la table source (tâche dépendante dans le job).
- Pour la conformité, on gouverne cette table comme une autre : rétention, privilèges, éventuellement masques sur les colonnes sensibles.

## Choisir la granularité
### Le grain d'une table
- Le **grain** dit ce que représente **une ligne**. Il se déclare **avant** les colonnes : « une ligne par ligne de commande ».
- Dans une table de faits, le grain est fixé par la combinaison des **clés de dimension** : ajouter une clé « heure » à une table « par jour » multiplie les lignes.
- Dans une dimension, le grain dit comment l'entité est représentée : une ligne par client (type 1), une ligne par client **et par version** (type 2), une ligne par client et par période (instantanés).
- Le grain de la dimension doit correspondre à celui des faits : si un fait pointe la version 5 d'un client, cette version doit exister.

| Grain fin (atomique) | Grain grossier (agrégé) |
|---|---|
| Répond aux questions détaillées, permet de tout ré-agréger | Limité aux analyses prévues |
| Plus de lignes : stockage et compute plus chers | Moins cher, plus rapide pour les requêtes courantes |
| Indispensable pour l'audit (transactions financières, santé) | Peut ne pas satisfaire la réglementation |
| On peut agréger ensuite | **On ne peut pas désagréger** : le détail perdu l'est définitivement |

- Règle du module : en cas de doute, **commencer fin** (si le budget le permet), puis ajouter des tables agrégées. Sur Azure Databricks, les **materialized views** maintiennent ces agrégats.
- Exemple IoT : milliseconde pour détecter une vibration anormale, seconde pour la maintenance prédictive, minute pour la consommation horaire, heure pour un reporting quotidien.

### La granularité d'une colonne
| Décision | Grain fin | Grain grossier | Indice dans l'énoncé |
|---|---|---|---|
| Temps | `TIMESTAMP` (et fuseau) | `DATE`, mois | « analyse par heure », « délai entre deux événements » → timestamp |
| Montant | `DECIMAL(p, s)` adapté | Montant arrondi, `DOUBLE` | Calcul financier → `DECIMAL`, jamais `DOUBLE` (arrondis binaires) |
| Géographie | Adresse, code postal | Région | Analyse par magasin ou par code postal |
| Catégorie | Sous-catégorie | Catégorie | Drill-down attendu dans la BI |

- Conserver la colonne fine et **dériver** la grossière : une colonne générée `GENERATED ALWAYS AS (CAST(event_ts AS DATE))` évite de stocker deux sources de vérité.
- Le choix des types de colonnes (`DECIMAL`, `TIMESTAMP`…) au moment du nettoyage est détaillé dans le topic 04 de la DP-750.

## Tableaux de comparaison / de décision
| L'énoncé dit… | Réponse |
|---|---|
| « Corriger une faute de frappe dans le nom » | SCD **1** |
| « Ventes par région du commercial **au moment** de la vente » | SCD **2** (clé de substitution dans les faits) |
| « Seulement l'ancienne et la nouvelle organisation » | SCD **3** |
| « Date de création du compte, jamais modifiable » | SCD **0** |
| « Flux CDC Debezium désordonné, historique complet » | AUTO CDC `STORED AS SCD TYPE 2` |
| « Lot quotidien de la table client complète, pas de pipeline » | `MERGE` avec mises à jour préparées, ou `AUTO CDC FROM SNAPSHOT` en pipeline |
| « Voir la table telle qu'elle était hier pour déboguer » | Time travel (`TIMESTAMP AS OF`) |
| « Audit de chaque changement de ligne sur 7 ans » | CDF + table d'historique persistée (le time travel ne suffit pas) |
| « Peut-être besoin plus tard d'analyses à la minute » | Stocker l'**atomique**, agréger par materialized views |

## Pièges d'examen
- Choisir SCD 1 alors que l'énoncé parle d'analyse **historique** : le type 1 réattribue tout le passé à la nouvelle valeur.
- Joindre les faits à une dimension SCD 2 sur la **clé naturelle seule** : chaque fait se multiplie par le nombre de versions. Il faut la clé de substitution ou une condition de validité.
- Faire un SCD 2 avec un `MERGE` simple `WHEN MATCHED THEN UPDATE` : on écrase, c'est du type 1.
- Comparer les attributs avec `<>` sans gérer les `NULL` : un passage de `NULL` à une valeur n'est pas détecté. Utiliser `<=>`.
- Compter sur le time travel pour un audit d'un an : 7 jours de fichiers par défaut ; il faut une table d'historique persistée.
- Activer le CDF après coup en espérant récupérer les anciens changements : il ne capture que la suite.
- Augmenter seulement `delta.logRetentionDuration` : sans `deletedFileRetentionDuration`, `VACUUM` supprime les fichiers et le time travel échoue.
- Stocker directement des agrégats à la minute « pour économiser » alors qu'un besoin d'analyse plus fine est annoncé : le détail perdu ne revient pas.
- Mettre un attribut qui change chaque jour en SCD 2 : explosion des versions ; le placer dans la table de faits.

## Questions flash
1. Que fait chaque type de SCD 0, 1, 2 et 3 ?
<details><summary>Réponse</summary>

0 : ne change jamais. 1 : écrase. 2 : ajoute une ligne par version. 3 : garde la valeur précédente dans une colonne.
</details>

2. Quelles colonnes ajoute-t-on à une dimension SCD 2 ?
<details><summary>Réponse</summary>

Une clé de substitution, une date de début de validité, une date de fin (souvent `9999-12-31` pour la version courante) et un indicateur `is_current`.
</details>

3. Avec quelle clé les faits référencent-ils une dimension SCD 2 ?
<details><summary>Réponse</summary>

La **clé de substitution** (une valeur par version) ; les types 0, 1 et 3 se contentent de la clé naturelle.
</details>

4. Pourquoi le motif MERGE SCD 2 duplique-t-il les lignes modifiées avec une clé `NULL` ?
<details><summary>Réponse</summary>

Pour qu'une copie corresponde (fermeture de l'ancienne version) et que l'autre ne corresponde à rien (insertion de la nouvelle version), dans un seul `MERGE`.
</details>

5. Quel outil Databricks recommande-t-on pour un SCD 2 à partir d'un flux CDC désordonné ?
<details><summary>Réponse</summary>

`AUTO CDC … SEQUENCE BY … STORED AS SCD TYPE 2` dans un pipeline Lakeflow.
</details>

6. Quelles valeurs prend `_change_type` dans le CDF ?
<details><summary>Réponse</summary>

`insert`, `update_preimage`, `update_postimage`, `delete`.
</details>

7. Quelles sont les rétentions par défaut du time travel ?
<details><summary>Réponse</summary>

7 jours pour les fichiers retirés (`delta.deletedFileRetentionDuration`), 30 jours pour le journal (`delta.logRetentionDuration`).
</details>

8. Comment garder un historique de changements au-delà de la rétention ?
<details><summary>Réponse</summary>

Lire le CDF en streaming (`readChangeFeed = true`) et l'écrire en ajout dans une table d'historique persistée, après chaque chargement.
</details>

9. Qu'est-ce que le grain d'une table de faits ?
<details><summary>Réponse</summary>

Ce que représente une ligne, défini par la combinaison de ses clés de dimension (par exemple une ligne par produit, client, magasin et jour).
</details>

10. Pourquoi préférer le grain atomique en cas de doute ?
<details><summary>Réponse</summary>

On peut toujours agréger ensuite (materialized views), mais on ne peut pas retrouver un détail qui n'a pas été stocké.
</details>

## Points non confirmés
- Le module Microsoft Learn (unité « Implement a SCD type 2 ») propose un `MERGE` suivi d'un `INSERT` qui joint sur `h.valid_to = current_timestamp()`. Comme `current_timestamp()` est évalué à chaque instruction, cette jointure risque de ne trouver aucune ligne : le motif des mises à jour préparées ci-dessus évite ce problème. À garder en tête si une question reprend ce code.
- La même unité de formation lit le CDF avec une option `ignoreDeletes` ; elle n'apparaît pas dans les options CDF relues dans le dépôt, d'où son absence ici (à vérifier).
- La page `MERGE` actuelle de la doc Azure Databricks ne contient plus d'exemple SCD 2 en `MERGE` : le motif présenté est le motif classique, construit sur la sémantique documentée de `MERGE` (`WHEN MATCHED`, `WHEN NOT MATCHED`, une ligne source par ligne cible).

## Sources
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-modeling-unity-catalog/6-choose-slowly-changing-dimension-type — SCD 0 à 3, tableau comparatif, stratégie mixte
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-modeling-unity-catalog/7-implement-slowly-changing-dimension-type-2 — table SCD 2 avec `IDENTITY` et CDF, requêtes à une date, renvoi vers AUTO CDC, rétention du time travel
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-modeling-unity-catalog/8-design-temporal-history-table — temporelle vs SCD 2, CDF, `table_changes`, time travel, table d'historique persistée, réglage des deux rétentions
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-modeling-unity-catalog/9-choose-granularity — grain, atomique vs agrégé, faits et dimensions, tableau de compromis, exemple IoT
- https://learn.microsoft.com/en-us/fabric/data-warehouse/dimensional-modeling-dimension-tables — SCD 1/2/3, clé de substitution obligatoire en type 2, colonnes de suivi, dimensions à changement rapide
- https://learn.microsoft.com/en-us/azure/databricks/delta/merge — sémantique `MERGE`, une ligne source par ligne cible, `WHEN NOT MATCHED BY SOURCE`, renvoi vers AUTO CDC pour SCD 1 et 2
- https://learn.microsoft.com/en-us/azure/databricks/ldp/cdc — AUTO CDC, SCD 1 et 2, `SEQUENCE BY` (relu pour les fiches DE Pro)
