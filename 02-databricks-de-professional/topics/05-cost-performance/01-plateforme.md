# Ce que la plateforme fait à ta place — Databricks DE Professional
> Fiche détaillée du sujet « Plateforme » de la mind map de [05 — Cost & Performance Optimization](../05-cost-performance.md). Section(s) du guide officiel : **Section 5 — Cost & Performance Optimization** (objectif 1 : expliquer comment les tables managées Unity Catalog, Predictive Optimization et Liquid Clustering réduisent la maintenance d'une charge donnée ; objectif 2 pour `CLUSTER BY AUTO`).

## L'essentiel en 5 lignes
- **Tables managées UC** = type par défaut et recommandé (Delta, ou Iceberg avec `USING iceberg`) : fichiers, taille, stats, metadata caching et suppression après `DROP` (récupérable **7 jours** avec `UNDROP`) sont gérés par Databricks.
- **Predictive Optimization (PO)** = `OPTIMIZE`, `VACUUM`, `ANALYZE`, `REFRESH INDEX` lancés quand ça vaut le coût, sur **serverless jobs** (SKU serverless jobs), **activée par défaut**, **tables managées UC uniquement**, plan **Premium**.
- Héritage **compte → catalog → schema → table** avec `ENABLE | DISABLE | INHERIT` ; le niveau explicite le plus proche gagne.
- PO ne fait **jamais de ZORDER**, ne touche **jamais** à la rétention (`delta.deletedFileRetentionDuration`, **7 jours** par défaut), ignore les tables **externes** et celles reçues par **OpenSharing**.
- **`CLUSTER BY AUTO`** = clés de liquid choisies et ré-évaluées d'après l'historique des requêtes : table managée UC Delta, **DBR 15.4 LTS+**, **PO activée** (Iceberg v3 : DBR 18 LTS+).

## Tables managées UC

### Ce que Databricks gère
| Domaine | Ce qui est automatique | À retenir |
|---|---|---|
| Emplacement | Fichiers dans l'emplacement managé du **schema** ou du **catalog** | Pas de `LOCATION` à choisir |
| Maintenance | Compaction, collecte intelligente de stats, PO | Plus de jobs `OPTIMIZE` / `VACUUM` / `ANALYZE` |
| Taille des fichiers | Réglage **automatique** | Les réglages manuels (`targetFileSize` hors `OPTIMIZE`, `autoCompact`) ne s'appliquent pas |
| Metadata caching | Activé par défaut, **non configurable** | Moins d'appels au transaction log stocké dans le cloud |
| Background auto compaction | Déclenchée automatiquement, **ne demande pas PO** | Retirer les anciens réglages `autoCompact` |
| `CLUSTER BY AUTO` | Ajouté par défaut aux nouvelles tables via les mises à niveau automatiques | Exige PO |
| `DROP TABLE` | Fichiers supprimés du cloud après la période de récupération | **7 jours** par défaut ; `UNDROP TABLE` |

- Sans `USING iceberg`, une table managée est **Delta**. Iceberg managé : format v2 par défaut, v3 pour les tables créées par Lakeflow pipelines (ou `'format-version' = 3`).
- Période de récupération configurable (Public Preview) au niveau catalog ou schema : **0 h** (désactive la récupération) ou **7 à 30 jours** ; le réglage du schema l'emporte ; s'applique aux objets supprimés **après** le réglage.
- `UNDROP` couvre aussi volumes, schemas et catalogs.

### Accès et limites
- **Pas d'accès par chemin** : toutes les lectures et écritures passent par `catalog.schema.table` (l'accès par chemin contourne les contrôles et peut corrompre la table).
- Accès externe : **Unity REST API** (clients Delta, écriture si *catalog commits*), **Iceberg REST Catalog** (clients Iceberg ; lecture seule des tables Delta si les Iceberg reads sont activées), credential vending, Compatibility Mode (copie en lecture seule), OpenSharing.
- Clones : Delta managé = deep et shallow ; Iceberg managé = deep seulement.
- Droits : créer = `USE CATALOG` + `USE SCHEMA` + `CREATE TABLE` ; supprimer = owner ou `MANAGE`.

```sql
CREATE TABLE main.silver.orders (order_id BIGINT, customer_id BIGINT, amount DECIMAL(10,2), order_ts TIMESTAMP)
CLUSTER BY AUTO;                                   -- managée, Delta, PO + clés automatiques
DROP TABLE main.silver.orders;
UNDROP TABLE main.silver.orders;                   -- dans les 7 jours par défaut
SHOW TABLES DROPPED IN main.silver;                -- tables récupérables
```

### Convertir une table externe : `SET MANAGED`
```sql
ALTER TABLE main.raw.clicks_ext SET MANAGED;       -- pas de MOVE/COPY pour une table externe
ALTER TABLE main.raw.clicks_ext UNSET MANAGED;     -- retour arrière, dans les 14 jours
```
| Point | Valeur |
|---|---|
| Compute | **DBR 17.3 LTS+ ou serverless** |
| Format | Delta uniquement |
| Droits | `OWNER` ou `MANAGE` sur la table |
| Déroulé | Copie des données et du log pendant que la table reste lisible et inscriptible, puis commit final où les écritures sont **brièvement bloquées** |
| Interruption estimée | ~1–2 min pour ≤ 100 Go ; 1–5 min pour 10 To (copie de 10 To ≈ 1 h 30) |
| Lecteurs | DBR 16.4 LTS+ : aucune interruption ; 15.4 LTS et moins : interruption possible |
| Streams | Les streams en lecture/écriture **échouent** après conversion : les relancer avec la même config |
| Rollback | Données gardées **14 jours** dans l'emplacement externe ; ensuite PO (ou un `VACUUM` manuel) les supprime |
| Accès par chemin | Redirigé vers l'emplacement managé (surcoût de quelques centaines de ms) |

- Pendant la conversion : annuler les jobs `OPTIMIZE` en cours et ne pas en planifier.
- Tables **foreign** (HMS / Glue federation) : `SET MANAGED MOVE` ou `COPY` obligatoire.
- Après conversion, un partage D2D doit être **re-partagé**.
- Conversion depuis Catalog Explorer : **Beta**.

## Predictive Optimization

### OPTIMIZE, VACUUM, ANALYZE (et REFRESH INDEX)
| Opération | Ce que fait PO | Détail |
|---|---|---|
| `OPTIMIZE` | Compaction + **clustering incrémental** des tables liquid | **Jamais de ZORDER** ; ignore les fichiers déjà Z-ordonnés |
| `VACUUM` | Supprime les fichiers non référencés hors rétention | Respecte `delta.deletedFileRetentionDuration` (7 jours) ; sur MV/ST minimum 7 jours |
| `ANALYZE` | Statistiques (data skipping et optimiseur) | Peut indexer des colonnes au-delà des 32 premières si elles sont souvent filtrées |
| `REFRESH INDEX` | Index de *search optimization* et de *vector optimization* | — |
| Sélection de clés | Avec `CLUSTER BY AUTO`, choisit de nouvelles clés avant de clusteriser | Opération `AUTO_CLUSTERING_COLUMN_SELECTION` |

- PO collecte aussi des stats **à l'écriture** dans une table managée.
- Exécution **asynchrone** sur **serverless compute for jobs**, facturée sur un **SKU serverless jobs**. PO décide seule du moment (rapport gain / coût).
- Après activation, une table n'est prise en charge qu'après un **commit depuis un compute Databricks** ; pour une table sans nouveaux commits, lancer une fois `VACUUM`.
- Prérequis : plan **Premium** ou plus, région supportée, SQL warehouses ou **DBR 12.2 LTS+**.
- Tables écrites par des moteurs externes (Iceberg REST, Unity REST avec catalog commits) : incluses tant qu'elles sont **managées**.
- Quand PO est active : **désactiver** les jobs planifiés `OPTIMIZE` / `VACUUM` / `ANALYZE` (sinon on paie deux fois et on crée des conflits).
- Sur une table de plus de 1 To **sans** PO, la doc recommande un `OPTIMIZE` planifié.

### Héritage compte → catalog → schema → table
```sql
ALTER CATALOG main ENABLE PREDICTIVE OPTIMIZATION;
ALTER SCHEMA main.sandbox DISABLE PREDICTIVE OPTIMIZATION;
ALTER TABLE main.sandbox.t INHERIT PREDICTIVE OPTIMIZATION;   -- reprend DISABLE du schema
DESCRIBE SCHEMA EXTENDED main.sandbox;                         -- Predictive Optimization: DISABLE
DESCRIBE TABLE EXTENDED main.sandbox.t;                        -- même champ, avec l'objet d'où vient la valeur héritée
```
| Niveau | Où / comment | Droit requis |
|---|---|---|
| Compte | Account console → **Settings → Feature enablement** | Account admin |
| Catalog | `ALTER CATALOG ... {ENABLE \| DISABLE \| INHERIT} PREDICTIVE OPTIMIZATION` | Owner ou `MANAGE` |
| Schema | `ALTER SCHEMA ...` (ou `DATABASE`) | Owner ou `MANAGE` |
| Table | `ALTER TABLE ...` | Owner ou `MANAGE` |

- Règle : chaque objet prend la valeur du **parent le plus proche** qui a une valeur explicite ; `INHERIT` efface la valeur locale.
- Désactiver au niveau du compte **n'affecte pas** les catalogs ou schemas explicitement en `ENABLE`.
- DBR 18 LTS+ : `DESCRIBE TABLE EXTENDED ... AS JSON` renvoie `predictive_optimization_evaluations` (dernier résultat par type : `COMPACTION`, `CLUSTERING`, `AUTO_CLUSTERING_COLUMN_SELECTION`, `VACUUM`).
- Catalog Explorer → onglet **History** : les exécutions écartées apparaissent en *Not applied* (jusqu'à 24 h de délai).

### Observer PO
```sql
SELECT table_name, operation_type, operation_status, usage_quantity, operation_metrics
FROM system.storage.predictive_optimization_operations_history
WHERE catalog_name = 'main' AND start_time >= current_timestamp() - INTERVAL 30 DAYS
ORDER BY start_time DESC;
```
- `operation_type` : `COMPACTION`, `VACUUM`, `ANALYZE`, `CLUSTERING`, `AUTO_CLUSTERING_COLUMN_SELECTION`, `DATA_SKIPPING_COLUMN_SELECTION`, `COMPATIBILITY_MODE_REFRESH`, `DELETE`, `PURGE`, `REFRESH_INDEX`.
- `usage_unit` = `ESTIMATED_DBU` (seule valeur) ; données disponibles en général sous **12 h**.
- `FAILED: TRANSACTION_CONFLICT_ERROR` : PO réessaie plus tard. Pour réduire ces conflits : **deletion vectors** + table **non partitionnée** (row-level concurrency), et sur le liquid garder **DV + row tracking**. Voir [03 — Écritures](03-ecritures.md).

### Jamais externe, jamais ZORDER
| Ce que PO ne fait pas | Conséquence |
|---|---|
| Tables **externes** | Convertir avec `SET MANAGED`, sinon garder les jobs de maintenance |
| Tables reçues par **OpenSharing** (Delta Sharing) | Maintenance côté fournisseur |
| **ZORDER** | Une table Z-ordonnée n'est que compactée ; migrer vers le liquid |
| Changer la **rétention** | `VACUUM` suit la propriété de la table ; PO ne la raccourcit jamais |
| Remplacer `REORG ... APPLY (PURGE)` pour un effacement RGPD garanti | Voir [03 — Écritures](03-ecritures.md) et [../06-security-compliance/06-purge-rgpd.md](../06-security-compliance/06-purge-rgpd.md) |

### OPTIMIZE EXTENDED (Beta)
- `OPTIMIZE main.silver.events EXTENDED` : sur une table en `CLUSTER BY AUTO`, lance la sélection des clés puis le clustering **à la demande** ; sur une autre table, renvoie une **recommandation** de clés. Utilise par défaut le dernier jour d'historique de requêtes. Preview à activer par un admin (page *Previews*).

## CLUSTER BY AUTO

### Conditions
| Condition | Valeur |
|---|---|
| Type de table | **Managée** UC (Delta ; Iceberg **v3** seulement) |
| Runtime | Delta : **DBR 15.4 LTS+** ; Iceberg v3 : **DBR 18 LTS+** ; API Python : DBR 16.4 LTS+ |
| PO | **Obligatoire** (sélection et clustering lancés par PO, en asynchrone) |
| Objets | Tables, **materialized views**, **streaming tables** (pipelines Lakeflow ou standalone) |

### Syntaxe
```sql
CREATE OR REPLACE TABLE main.gold.sales (id BIGINT, region STRING, sale_date DATE) CLUSTER BY AUTO;
ALTER TABLE main.gold.sales CLUSTER BY (region, sale_date);   -- clés « indices » de départ...
ALTER TABLE main.gold.sales CLUSTER BY AUTO;                  -- ...puis passage en automatique
ALTER TABLE main.gold.sales CLUSTER BY NONE;                  -- désactive, ne réécrit rien
SHOW TBLPROPERTIES main.gold.sales;                           -- clusterByAuto = true
DESCRIBE TABLE main.gold.sales;                               -- clusteringColumns actuelles
```
```python
(df.write.mode("overwrite")
   .option("overwriteSchema", "true")
   .option("clusterByAuto", "true")          # + .clusterBy("region") pour des indices
   .saveAsTable("main.gold.sales"))

(stream_df.writeStream.option("clusterByAuto", "true")
   .option("checkpointLocation", "/Volumes/main/gold/chk/sales")
   .toTable("main.gold.sales_stream"))
```
```sql
-- Pipeline Lakeflow (SQL)
CREATE OR REFRESH MATERIALIZED VIEW gold_sales CLUSTER BY AUTO AS
SELECT region, sale_date, sum(amount) AS total FROM silver_sales GROUP BY ALL;
```

### Comment les clés sont choisies
- Analyse de l'**historique des requêtes** de la table → colonnes candidates.
- Re-sélection si les motifs de requêtes ou la distribution changent, **seulement si** le gain estimé de data skipping dépasse le coût du re-clustering.
- Pas de clés si : table **petite**, déjà bien clusterisée, **peu requêtée**, ou runtime < 15.4 LTS.
- Raison d'un saut : Catalog Explorer → **History** → ligne `AUTO LIQUID` en *Not applied*.

### Pièges de cycle de vie
- `CREATE OR REPLACE` **sans** `CLUSTER BY AUTO` sur une table qui l'avait : clustering automatique **désactivé** et clés **perdues**. Le remettre dans l'instruction pour garder les clés sélectionnées.
- Un append (mode `append`) ne change pas le réglage.
- Pour changer le réglage sans réécrire les données : passer par **SQL** (`ALTER TABLE`), pas par une réécriture Python.
- `ALTER TABLE ... CLUSTER BY (a, b)` sur une table AUTO : **sort** du mode automatique et fixe les clés.

### Angle modélisation
Le choix manuel des clés (cardinalité, 4 clés max, corrélation, clustering hiérarchique) et les commandes `OPTIMIZE FULL` sont détaillés dans [../09-data-modeling/02-liquid-clustering.md](../09-data-modeling/02-liquid-clustering.md) ; l'impact sur le pruning des requêtes est dans [02 — Layout](02-layout.md).

## Tableaux de comparaison / de décision
| Situation | Réponse « plateforme » |
|---|---|
| 400 tables externes avec jobs `OPTIMIZE`/`VACUUM` maison | `SET MANAGED` + PO, supprimer les jobs |
| Filtres qui changent tous les trimestres, table managée + PO | `CLUSTER BY AUTO` |
| Filtres stables et connus sur 1–4 colonnes | `CLUSTER BY (cols)` (PO fait l'`OPTIMIZE` incrémental) |
| Table externe lue par un moteur tiers qui ne parle pas Unity REST / Iceberg REST | Garder externe, maintenance manuelle |
| Schéma sandbox où l'on ne veut pas payer PO | `ALTER SCHEMA ... DISABLE PREDICTIVE OPTIMIZATION` |
| Petits fichiers sur une table managée sans PO | Background auto compaction (automatique) |
| Besoin d'un clustering immédiat sur une table AUTO | `OPTIMIZE ... EXTENDED` (Beta) ou attendre PO |

| | Tables managées | PO | Liquid manuel | `CLUSTER BY AUTO` | Background auto compaction |
|---|---|---|---|---|---|
| Supprime | Gestion des chemins, tailles, cycle de vie | Jobs de maintenance | Partition + ZORDER | Choix et évolution des clés | Compaction manuelle |
| Exige | UC | Managée UC, Premium | DBR 13.3+ pour écrire, GA 15.4 LTS | Managée + PO + 15.4 LTS | Managée UC |
| Compute | — | Serverless jobs (asynchrone) | Celui qui lance `OPTIMIZE` (ou PO) | PO | Asynchrone, en arrière-plan |

## Pièges d'examen
- Activer PO au niveau du compte en croyant qu'elle va maintenir des tables **externes** : jamais, il faut les convertir.
- Attendre de PO un **ZORDER**, ou une réduction de la rétention : jamais.
- Garder des jobs `OPTIMIZE`/`VACUUM` planifiés **en plus** de PO : coût double, conflits.
- Croire que `INHERIT` reprend toujours la valeur du **compte** : il reprend le **parent le plus proche** qui a une valeur explicite.
- Croire que désactiver PO au compte la coupe partout : les catalogs/schemas en `ENABLE` explicite restent actifs.
- `CLUSTER BY AUTO` sur une table externe, ou PO désactivée : pas de sélection de clés.
- `CREATE OR REPLACE` sans `CLUSTER BY AUTO` : mode automatique perdu.
- Confondre background auto compaction (pas besoin de PO) et PO.
- Croire que `SET MANAGED` impose un arrêt long : quelques minutes de blocage des écritures seulement ; les **streams** doivent être relancés.
- Désactiver PO « pour éviter des réécritures » : on réintroduit justement la maintenance manuelle.

## Questions flash
1. Quelles opérations lance Predictive Optimization ?
<details><summary>Réponse</summary>

`OPTIMIZE` (compaction et clustering liquid incrémental, jamais ZORDER), `VACUUM`, `ANALYZE` et `REFRESH INDEX`, plus la sélection de clés pour `CLUSTER BY AUTO`.
</details>

2. Sur quel compute et quel SKU tourne PO ?
<details><summary>Réponse</summary>

Serverless compute for jobs, de façon asynchrone, facturé sur un SKU serverless jobs.
</details>

3. Le compte est en `ENABLE`, le catalog `sales` en `DISABLE`, le schema `sales.gold` en `ENABLE`. État d'une table jamais modifiée de `sales.silver` ?
<details><summary>Réponse</summary>

**Désactivée** : elle hérite du catalog, le parent explicite le plus proche.
</details>

4. Quelles tables PO ignore-t-elle ?
<details><summary>Réponse</summary>

Les tables **externes** et les tables reçues par **OpenSharing** ; elle ne gère que les tables managées UC (Delta et Iceberg).
</details>

5. Trois conditions de `CLUSTER BY AUTO` sur Delta ?
<details><summary>Réponse</summary>

Table managée UC, **PO activée**, **DBR 15.4 LTS+**.
</details>

6. Comment vérifier que l'automatic liquid clustering est actif ?
<details><summary>Réponse</summary>

`SHOW TBLPROPERTIES` (ou `DESCRIBE TABLE`) : `clusterByAuto = true` ; `clusteringColumns` donne les clés actuelles.
</details>

7. Que se passe-t-il après un `CREATE OR REPLACE TABLE` sans `CLUSTER BY AUTO` ?
<details><summary>Réponse</summary>

Le clustering automatique est désactivé et les clés sélectionnées ne sont pas conservées.
</details>

8. Runtime requis et fenêtre de retour arrière pour `ALTER TABLE ... SET MANAGED` ?
<details><summary>Réponse</summary>

DBR **17.3 LTS+** ou serverless ; `UNSET MANAGED` possible pendant **14 jours** (données gardées dans l'emplacement externe).
</details>

9. Combien de temps une table managée supprimée est-elle récupérable par défaut, et avec quoi ?
<details><summary>Réponse</summary>

**7 jours**, avec `UNDROP TABLE` (période configurable en Preview : 0 h ou 7 à 30 jours).
</details>

10. Où lire l'historique et le coût des opérations PO ?
<details><summary>Réponse</summary>

`system.storage.predictive_optimization_operations_history` (`operation_type`, `operation_status`, `usage_quantity` en `ESTIMATED_DBU`).
</details>

## Sources
- https://docs.databricks.com/aws/en/tables/managed — avantages des tables managées, metadata caching, `UNDROP` 7 jours, période configurable, accès externe, pas d'accès par chemin
- https://docs.databricks.com/aws/en/tables/convert-external-managed — `SET MANAGED`, DBR 17.3 LTS+, interruptions estimées, rollback 14 jours, streams à relancer
- https://docs.databricks.com/aws/en/optimizations/predictive-optimization — opérations, Premium, DBR 12.2 LTS+, héritage et droits, exclusions, rétention, SKU serverless jobs, `OPTIMIZE EXTENDED`
- https://docs.databricks.com/aws/en/admin/system-tables/predictive-optimization — colonnes, `operation_type`, `ESTIMATED_DBU`, délai de 12 h
- https://docs.databricks.com/aws/en/tables/automatic-liquid-clustering — `CLUSTER BY AUTO` : conditions, syntaxes SQL/Python, choix des clés, `CREATE OR REPLACE`, MV et ST
- https://docs.databricks.com/aws/en/delta/tune-file-size — background auto compaction sans PO, taille de fichiers automatique sur tables managées
- https://docs.databricks.com/aws/en/sql/language-manual/delta-vacuum — rétention 7 jours via `delta.deletedFileRetentionDuration`
