# 5. Cost & Performance Optimization — 15 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-05)

Environ 9 questions. C'est la section où les examens blancs d'avant oct. 2026 induisent le plus en erreur (ZORDER, partitionnement, `OPTIMIZE` manuel, `CACHE SELECT`).

## Le principe
- **En une phrase :** payer moins, c'est lire moins, réécrire moins et éteindre plus tôt ; sur les tables managées, Databricks fait la maintenance, toi tu choisis la technique.
- **L'image à retenir :** une bibliothèque. Le liquid clustering range les livres par rayon (on ouvre peu d'étagères), les deletion vectors collent un post-it « retiré » au lieu de réimprimer le livre, le Change Data Feed est le journal des modifications (chaque ajout, retrait ou correction de fiche, avec sa date), le disk cache la pile de livres posée sur ton bureau, et Predictive Optimization le bibliothécaire de nuit.
- **La question à se poser à l'examen :** qu'est-ce qui coûte ici : lire trop de fichiers, réécrire trop de fichiers, une mauvaise jointure, ou du compute allumé pour rien ? Puis choisir la réponse la plus automatique et la plus récente (table managée + PO + liquid), jamais ZORDER ni partition par réflexe.

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Petits `MERGE` / `UPDATE` fréquents, fichiers entiers réécrits | **Deletion vectors** (pas de réécriture complète) |
| Filtres connus et stables sur 1 à 4 colonnes | **`CLUSTER BY (cols)`** (liquid, clés modifiables) |
| Filtres changeants ou mal connus, table managée, PO active | **`CLUSTER BY AUTO`** (clés tirées de l'historique) |
| Table < 1 To partitionnée, ou `ZORDER` lancé chaque nuit | **Liquid** sans partition ni ZORDER |
| Table partitionnée par date, mais les requêtes filtrent surtout sur `customer_id` | **Liquid** (`CLUSTER BY (date, customer_id)` ou `AUTO`) : la partition n'élague rien sur `customer_id` |
| Tables externes et jobs `OPTIMIZE` / `VACUUM` maison | **`SET MANAGED`** + PO, supprimer les jobs |
| Effacement RGPD garanti sur une table à DV | `REORG ... APPLY (PURGE)`, puis `VACUUM` après rétention |
| L'aval doit refléter updates et deletes | **Change Data Feed** (`readChangeFeed`, `table_changes`) |
| Stream cassé par des `MERGE`, l'aval ne veut que les ajouts | **`skipChangeCommits`** (ignore les changements) |
| Mêmes fichiers relus par des requêtes différentes / même requête répétée | **Disk cache** (workers à SSD) / **result cache** du warehouse |
| Scan : fichiers lus ≈ fichiers totaux | Clustering sur la colonne filtrée, ou stats au-delà de 32 colonnes |
| Sort-merge alors qu'un côté est petit | Hint **`BROADCAST`** ou `ANALYZE ... COMPUTE STATISTICS` |
| Une tâche bien plus longue que les autres | **Skew** : AQE (jamais en `FULL OUTER`), sinon clé chaude à part ou salting |
| Warehouse : spill / requêtes en file d'attente | Plus grande **taille** / plus de **max clusters** |
| Job serverless batch, démarrage lent acceptable | `performance_target: STANDARD` (moins de DBU) |

## Fiches détaillées par sujet
- [Ce que la plateforme fait à ta place](05-cost-performance/01-plateforme.md) — tables managées UC, `SET MANAGED`, Predictive Optimization (opérations, héritage, exclusions, table système), `CLUSTER BY AUTO`
- [Layout et data skipping](05-cost-performance/02-layout.md) — liquid clustering vu côté requêtes, seuils de partitionnement, stats sur 32 colonnes, taille de fichiers et auto compaction
- [Écritures : deletion vectors et row-level concurrency](05-cost-performance/03-ecritures.md) — DV et petits `MERGE`, versions DBR, `REORG ... APPLY (PURGE)` puis `VACUUM`, conflits et isolation
- [Traitement incrémental : CDF et skipChangeCommits](05-cost-performance/04-incremental.md) — activation, `table_changes`, preimage/postimage, stream CDF + `MERGE`, `skipChangeCommits`, CDF automatique
- [Caches](05-cost-performance/05-cache.md) — disk cache (ex-Delta cache) : nom, activation par défaut, différence avec le cache Spark ; cache serverless ; caches de résultats des SQL warehouses ; `CACHE SELECT` ignoré
- [Query profile](05-cost-performance/06-query-profile.md) — accès et droits, pruning du scan, broadcast vs sort-merge, AQE et skew par type de jointure, shuffle, spill, performance insights
- [Leviers de coût](05-cost-performance/07-couts.md) — serverless standard vs performance optimized, job compute, auto-termination, spot, pools, policies, SQL warehouses, `system.billing.usage` et `pricing.default`

## Ce qu'il faut maîtriser

### 1. Ce que la plateforme fait à ta place (objectif 1)
- **Tables managées UC** : chemins, taille des fichiers, stats, metadata caching et fichiers après `DROP` (`UNDROP` 7 jours) sont gérés par Databricks. Prérequis de PO et de `CLUSTER BY AUTO`.
- **Predictive Optimization (PO)** : lance `OPTIMIZE`, `VACUUM`, `ANALYZE`, `REFRESH INDEX` sur serverless jobs, activée par défaut, plan Premium, **tables managées UC seulement**. Jamais de ZORDER, jamais de changement de rétention.
- Héritage **compte → catalog → schema → table** (`ENABLE`, `DISABLE`, `INHERIT`) : le parent explicite le plus proche gagne.
- Table externe → `ALTER TABLE ... SET MANAGED` (DBR 17.3 LTS+ ou serverless), puis supprimer les jobs de maintenance.
- Détail : [01 — Plateforme](05-cost-performance/01-plateforme.md).

### 2. Choisir la technique selon le profil d'accès (objectif 2)

| Profil d'accès | Technique |
|---|---|
| Nombreux petits `MERGE` / `UPDATE` / `DELETE` | **Deletion vectors** |
| Filtres stables sur 1 à 4 colonnes | **Liquid** `CLUSTER BY (a, b)` |
| Filtres qui évoluent, table managée + PO | **`CLUSTER BY AUTO`** |
| Écritures concurrentes | Table **non partitionnée** + DV (row-level concurrency) |
| Table externe ou client Delta ancien | Prudence : DV et liquid upgradent le protocole |
| Exposer les changements à l'aval | **Change Data Feed** (pas une technique de layout) |

### 3. Deletion vectors
- Un `DELETE` / `UPDATE` / `MERGE` **marque** les lignes dans un DV au lieu de réécrire le Parquet ; la lecture applique les DV (*merge-on-read*).
- Photon n'est pas obligatoire (`MERGE` sans Photon : DBR 14.3 LTS). Effacement physique : `REORG ... APPLY (PURGE)` puis `VACUUM`.
- Sur une table partitionnée, `MERGE` peut réécrire au lieu d'écrire des DV : convertir en liquid. Détail : [03 — Écritures](05-cost-performance/03-ecritures.md).

### 4. Liquid Clustering vs partitionnement et ZORDER (objectif 6)
- Liquid : **4 clés max**, clés modifiables par `ALTER TABLE ... CLUSTER BY` sans réécriture, `OPTIMIZE` incrémental, `OPTIMIZE FULL` (DBR 16.0+) après un changement de clés. Incompatible avec partitionnement **et** ZORDER.
- Partitionnement : **< 1 To** jamais, **1–100 To** liquid, **≥ 100 To** possible, partitions **≥ 1 Go**. Conversion : `REPLACE PARTITIONED BY WITH CLUSTER BY` (DBR 18.1+).
- `CLUSTER BY AUTO` : table managée, PO, DBR 15.4 LTS+ ; un `CREATE OR REPLACE` sans `CLUSTER BY AUTO` le perd.
- Détail : [02 — Layout](05-cost-performance/02-layout.md) et [01 — Plateforme](05-cost-performance/01-plateforme.md).

### 5. Data skipping et taille des fichiers
- Stats min/max/nulls par fichier sur les **32 premières colonnes**. Au-delà : `delta.dataSkippingStatsColumns`, puis `ANALYZE TABLE ... COMPUTE DELTA STATISTICS` pour les fichiers existants.
- Filtrer sur la colonne brute ; le skipping n'aide pas `LIKE '%x%'`.
- Taille de fichiers automatique sur table managée UC : ne pas la surcharger. Détail : [02 — Layout](05-cost-performance/02-layout.md).

### 6. Caches (objectif 3)
- **Disk cache** (ex-« Delta cache ») : copie automatique des fichiers Parquet/Delta sur les SSD locaux, actif par défaut sur les workers à SSD (*cache-accelerated*) et sur les SQL warehouses, invalidé si un fichier change.
- **Cache Spark** (`.cache()`, `CACHE TABLE`) : manuel, en mémoire, figé. `CACHE SELECT` est **ignoré** (SQL warehouses, DBR 14.2+).
- SQL warehouses : caches de résultats local et **remote** (serverless, 24 h). Détail : [05 — Caches](05-cost-performance/05-cache.md).

### 7. Change Data Feed (objectif 4)
- `delta.enableChangeDataFeed = true`, lisible depuis l'activation et dans la rétention ; `table_changes(t, début [, fin])` ou `readChangeFeed`.
- `_change_type` : `insert`, `update_preimage`, `update_postimage`, `delete` ; un `UPDATE` = **2 lignes**.
- Stream direct + `MERGE` amont : échec. `skipChangeCommits` ignore les changements, le CDF les propage. Détail : [04 — Incrémental](05-cost-performance/04-incremental.md).

### 8. Query profile (objectif 5)
- Ouvrir : Query History, *See performance*, ou **Timeline** d'un job serverless (pas de Spark UI sur serverless). Droit : CAN MONITOR.
- Lire dans l'ordre : insights, top operators, **Scan** (pruning), **Join / Exchange** (stratégie, shuffle), mémoire (spill, skew).
- Broadcast si un côté est petit (10 Mo statique, 30 Mo AQE). AQE découpe le skew des jointures par shuffle : les deux côtés en `INNER`, gauche en `LEFT`, droite en `RIGHT`, **aucun en `FULL OUTER`**.
- Détail et table symptôme → remède : [06 — Query profile](05-cost-performance/06-query-profile.md).

### 9. Photon, serverless et leviers de coût
- Serverless jobs et pipelines : **performance optimized** (défaut, < 1 min) ou **standard** (4 à 6 min, moins de DBU, même prix par DBU). Exception : le **refresh planifié** d'une MV ou d'une streaming table (planning posé dans sa définition) tourne en **standard** par défaut.
- Classique : job compute, auto-termination (10 à 43 200 min), spot pour les workers, pools, policies. Photon : peu de gain sous 2 s.
- SQL warehouse : taille = vitesse, max clusters = concurrence.
- Facture : `system.billing.usage` × `pricing.default` de `system.billing.list_prices`. Détail : [07 — Coûts](05-cost-performance/07-couts.md).

## Mind map
```mermaid
mindmap
  root((Coût et performance))
    Plateforme
      Tables managées UC
      Predictive Optimization
        OPTIMIZE VACUUM ANALYZE
        Héritage du compte à la table
        Jamais externe ni ZORDER
      CLUSTER BY AUTO
    Layout
      Liquid Clustering
        Quatre clés au plus
        OPTIMIZE FULL après changement
        Ni partition ni ZORDER
      Partition au-delà de 100 To
      Stats sur 32 colonnes
      Taille de fichiers automatique
    Écritures
      Deletion vectors
        Petits MERGE
        REORG PURGE puis VACUUM
      Row-level concurrency
    Incrémental
      Change Data Feed
        table_changes
        Avant et après un UPDATE
      skipChangeCommits
    Cache
      Disk cache SSD automatique
      Cache Spark manuel et figé
      Result cache des warehouses
    Query profile
      Pruning du scan
      Broadcast ou sort-merge
      Shuffle spill et skew
      Performance insights
    Coûts
      Serverless mode standard
      Job compute et auto-termination
      Taille ou max clusters
      Billing et pricing.default
```

## Cheat codes
- **« PO, c'est l'agent d'entretien de nuit »** : il range (`OPTIMIZE`), sort les poubelles (`VACUUM`) et fait l'inventaire (`ANALYZE`), mais ne change pas le règlement (rétention), ne touche pas au vieux mobilier (ZORDER) et ne va pas chez les voisins (tables externes).
- **« Je sais filtrer → je nomme les colonnes ; je ne sais pas → AUTO »** : `CLUSTER BY (cols)` pour des filtres stables, `CLUSTER BY AUTO` pour des filtres changeants (table managée + PO).
- **« DV = gomme, PURGE + VACUUM = broyeuse »** : le `DELETE` avec DV masque la ligne ; seuls `REORG ... APPLY (PURGE)` puis `VACUUM` après rétention la détruisent.
- **« DV écrit, CDF raconte »** : les DV rendent l'écriture moins chère, le CDF publie les changements à l'aval ; l'un ne remplace jamais l'autre.
- **« Photo avant, photo après »** : un `UPDATE` laisse deux lignes dans le CDF ; pour l'état courant, ne garder que la photo après (`update_postimage`).
- **« Fichiers, calcul, réponse »** : le disk cache se souvient des fichiers, le cache Spark d'un calcul, le result cache d'une réponse.
- **« Taille = vitesse, clusters = concurrence »** : une requête qui spille veut un warehouse plus grand ; une file d'attente veut plus de clusters.
- **« Couper un côté, c'est dupliquer l'autre »** : AQE ne découpe un côté skewé que si l'autre peut être dupliqué sans doublon en sortie ; en `FULL OUTER`, les deux côtés sont conservés, donc rien n'est coupé.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 7 jours | Rétention par défaut (`delta.deletedFileRetentionDuration`) et fenêtre d'`UNDROP` | Une semaine de corbeille |
| 14 jours | Retour arrière possible après `SET MANAGED` (`UNSET MANAGED`) | Deux semaines |
| 4 | Clés de liquid clustering au maximum | — |
| 10 To | En dessous, trop de clés dégrade les filtres sur une seule colonne | — |
| 1 To / 100 To / 1 Go | Pas de partition sous 1 To ; partition possible vers 100 To ; chaque partition ≥ 1 Go | « 1 / 100 / 1 » |
| 32 | Colonnes avec stats de data skipping par défaut | — |
| 16 × | Taille de transaction (× taille cible) pour le clustering à l'écriture | — |
| 256 Mo → 1 Go | Taille de fichier autotunée (< 2,56 To → > 10 To) | — |
| 128 Mo | Cible fixe de l'auto compaction en mode `true` / `legacy` | — |
| DBR 12.2 LTS | DV avec Photon (`DELETE`, `UPDATE`, `MERGE`) et lecture des DV ; PO | — |
| DBR 13.3 LTS | `dataSkippingStatsColumns` ; écrire dans une table liquid | — |
| DBR 14.3 LTS | `MERGE` avec DV sans Photon ; row-level concurrency ; `ANALYZE ... COMPUTE DELTA STATISTICS` | — |
| DBR 14.2 | `CACHE SELECT` ignoré à partir de cette version | — |
| DBR 15.4 LTS | Liquid GA ; `CLUSTER BY AUTO` | « AUTO = managé + PO + 15.4 » |
| DBR 16.0 | `OPTIMIZE ... FULL` | — |
| DBR 16.4 LTS | `DROP FEATURE deletionVectors` | — |
| DBR 17.3 LTS | `ALTER TABLE ... SET MANAGED` (ou serverless) | — |
| DBR 18.1 | `REPLACE PARTITIONED BY WITH CLUSTER BY` | — |
| DBR 19 | CDF automatique (row tracking) | — |
| ½ | Part maximale du SSD local utilisée par le disk cache | — |
| 24 h | Durée des caches de résultats local et remote | — |
| 7 jours | Durée max d'un `df.cache()` serverless et du cache de l'éditeur SQL | — |
| 10 Mo / 30 Mo | Seuil broadcast statique Spark / seuil AQE à l'exécution | — |
| 5 × et 256 Mo | Partition skewée pour AQE : > 5 × la médiane **et** > 256 Mo | — |
| 200 / 64 Mo | `spark.sql.shuffle.partitions` par défaut / taille conseillée après fusion AQE | — |
| < 1 min / 4–6 min | Démarrage serverless performance optimized / standard | — |
| 2 s | En dessous, Photon apporte peu | — |
| 10 min / 45 min | Auto stop par défaut : warehouse serverless / pro et classic | — |
| 10 à 43 200 min | Plage de l'auto-termination d'un cluster ; `0` = désactivée | — |
| 1 000 | Requêtes max dans la file d'un SQL warehouse | — |

## Pièges d'examen
- **`ZORDER BY` comme réponse par défaut** : courant dans les anciens examens blancs. Le liquid est la réponse attendue, et il est incompatible avec ZORDER.
- **Partitionner par clé primaire** ou par colonne à forte cardinalité : des millions de petits fichiers.
- **Partitionner une table de 300 Go** : moins de 1 To, on ne partitionne pas.
- **Rétention à 0 h après chaque MERGE** (désactiver `spark.databricks.delta.retentionDurationCheck.enabled`, `delta.deletedFileRetentionDuration` à 0, puis `VACUUM`) : casse le time travel et les lecteurs en cours, et ne réduit pas la write amplification. La syntaxe actuelle de `VACUUM` n'a d'ailleurs plus de clause `RETAIN n HOURS` : la durée vient de la propriété.
- **Désactiver Predictive Optimization pour « éviter des réécritures »** : elle réduit justement la maintenance.
- **Predictive Optimization sur une table externe** : tables managées UC uniquement. Convertir avec `SET MANAGED`.
- **Attendre de PO qu'elle fasse du ZORDER** ou qu'elle raccourcisse la rétention : jamais.
- **Croire que `INHERIT` reprend la valeur du compte** : il reprend le parent le plus proche qui a une valeur explicite.
- **Croire qu'un `DELETE` avec DV efface physiquement la donnée** : il faut `REORG ... APPLY (PURGE)`, puis `VACUUM`.
- **Croire que les DV exigent Photon** : non, le support des écritures dépend de la version du DBR.
- **Confondre CDF et deletion vectors** : le CDF ne réduit pas le coût des MERGE, les DV n'exposent pas les changements.
- **Lire le CDF d'avant l'activation**, ou au-delà de la rétention : impossible.
- **Agréger `update_preimage` et `update_postimage`** : double comptage.
- **Streamer une table qui reçoit des `MERGE`** sans CDF ni `skipChangeCommits` : le stream échoue.
- **Changer les clés de clustering et attendre une réorganisation immédiate** : seulement les nouvelles écritures, ou `OPTIMIZE FULL`.
- **`CREATE OR REPLACE` sans `CLUSTER BY AUTO`** : le clustering automatique est perdu.
- **`CLUSTER BY AUTO` sur une table externe ou avec PO désactivée** : il en dépend.
- **Plus de 4 clés de clustering**, ou une colonne `MAP`/`ARRAY` comme clé.
- **`.cache()` pour accélérer des dashboards SQL** : c'est le disk cache (automatique) et les caches de résultats.
- **`CACHE SELECT` pour préchauffer** : ignoré sur SQL warehouses et en DBR 14.2+.
- **Croire que le disk cache n'existe que sur le compute classique** : les SQL warehouses l'ont aussi, automatiquement.
- **Compter sur AQE pour le skew d'un `FULL OUTER JOIN`** ou d'un broadcast join : il ne découpe rien dans ces cas.
- **Monter le max clusters d'un warehouse pour une requête lente qui spille** : c'est la **taille** qui compte ; le max clusters gère la concurrence.
- **Croire que le mode serverless standard change le prix par DBU** : même prix, moins de DBU, démarrage plus lent.
- **Chercher la Spark UI sur serverless** : il faut le query profile.

## Lab guidé
**Durée** : 75–90 min. **Environnement** : Databricks **Free Edition** (serverless uniquement, catalog `workspace`). Limites :
- Pas de compute classique → **pas de démonstration contrôlée du cache disque** (partie F, à faire sur un workspace d'essai Azure/AWS).
- PO et les tables `system.storage.*` ne sont pas garanties en Free Edition : si la requête de la partie G échoue ou ne renvoie rien, passer. PO agit de façon asynchrone.
- Les volumes sont modestes : les écarts de pruning sont nets, les écarts de temps beaucoup moins.

### A. Préparer les données (10 min)
1. Créer le schéma et un volume pour les checkpoints :
```sql
CREATE SCHEMA IF NOT EXISTS workspace.lab05;
CREATE VOLUME IF NOT EXISTS workspace.lab05.chk;
```
2. Générer 20 M de lignes (ordre aléatoire, pour ne pas profiter de l'ingestion time clustering) :
```python
from pyspark.sql import functions as F
src = (spark.range(20_000_000)
  .withColumn("customer_id", (F.rand(1) * 200_000).cast("int"))
  .withColumn("event_date", F.expr("date_add('2026-01-01', cast(rand(2) * 365 as int))"))
  .withColumn("device_id", (F.rand(3) * 5_000).cast("int"))
  .withColumn("amount", F.round(F.rand(4) * 100, 2))
  .withColumn("payload", F.md5(F.col("id").cast("string")))
  .orderBy(F.rand(5)))
src.write.mode("overwrite").saveAsTable("workspace.lab05.src")
```

### B. Partitionné vs ZORDER vs liquid dans le query profile (25 min)
3. Créer trois copies, avec la même taille cible de fichiers pour comparer :
```sql
CREATE OR REPLACE TABLE workspace.lab05.ev_part PARTITIONED BY (event_date)
  TBLPROPERTIES ('delta.targetFileSize' = '16mb') AS SELECT * FROM workspace.lab05.src;

CREATE OR REPLACE TABLE workspace.lab05.ev_z
  TBLPROPERTIES ('delta.targetFileSize' = '16mb') AS SELECT * FROM workspace.lab05.src;
OPTIMIZE workspace.lab05.ev_z ZORDER BY (customer_id);

CREATE OR REPLACE TABLE workspace.lab05.ev_lc CLUSTER BY (customer_id)
  TBLPROPERTIES ('delta.targetFileSize' = '16mb') AS SELECT * FROM workspace.lab05.src;
OPTIMIZE workspace.lab05.ev_lc;
```
4. Comparer la structure :
```sql
DESCRIBE DETAIL workspace.lab05.ev_part;  -- numFiles, partitionColumns
DESCRIBE DETAIL workspace.lab05.ev_z;
DESCRIBE DETAIL workspace.lab05.ev_lc;    -- clusteringColumns = ["customer_id"]
```
   👉 **Attendu** : `ev_part` a au moins 365 fichiers d'environ 2–3 Mo (une partition par jour, bien en dessous de 1 Go par partition). `ev_z` et `ev_lc` ont moins de fichiers, plus gros.
5. Lancer la même requête filtrée sur `customer_id` sur chaque table (changer la valeur à chaque fois pour éviter tout cache de résultats) :
```sql
SELECT count(*), sum(amount) FROM workspace.lab05.ev_part WHERE customer_id = 4242;
SELECT count(*), sum(amount) FROM workspace.lab05.ev_z    WHERE customer_id = 4243;
SELECT count(*), sum(amount) FROM workspace.lab05.ev_lc   WHERE customer_id = 4244;
```
6. Pour chaque cellule : *See performance* → requête → *See query profile* → nœud **Scan** → fichiers lus / élagués, octets lus.
   👉 **Attendu** : `ev_part` lit presque **tous** les fichiers (pruning ≈ 0 %, la partition ne sert à rien pour ce filtre). `ev_z` et `ev_lc` élaguent la grande majorité des fichiers.
7. Refaire avec un filtre sur la date (`WHERE event_date = '2026-03-01'`).
   👉 **Attendu** : `ev_part` élague par partition (1 seule lue). `ev_z` et `ev_lc` lisent presque tout. C'est le cas d'usage du changement de clés.
8. Changer les clés du liquid sans réécrire, puis reclusteriser :
```sql
ALTER TABLE workspace.lab05.ev_lc CLUSTER BY (customer_id, event_date);
SELECT count(*) FROM workspace.lab05.ev_lc WHERE event_date = '2026-03-02';  -- profil : peu de pruning
OPTIMIZE workspace.lab05.ev_lc FULL;
SELECT count(*) FROM workspace.lab05.ev_lc WHERE event_date = '2026-03-03';  -- profil : pruning en hausse
DESCRIBE HISTORY workspace.lab05.ev_lc;  -- CLUSTER BY, puis OPTIMIZE avec ses métriques
```
   👉 **Attendu** : avant `FULL`, les données existantes gardent l'ancien layout (peu de pruning sur la date). Après, le filtre sur la date élague nettement plus, mais moins qu'avec une seule clé : deux clés se partagent le layout (sur une table < 10 To, plus de clés = filtres mono-colonne moins efficaces).
9. Vérifier les incompatibilités (une **erreur** attendue à chaque commande) :
```sql
OPTIMIZE workspace.lab05.ev_lc ZORDER BY (device_id);
CREATE TABLE workspace.lab05.bad (a INT, d DATE) PARTITIONED BY (d) CLUSTER BY (a);
```
10. Optionnel (exige DBR 18.1+ ; si la commande est refusée sur ton serverless, passer) : convertir la table partitionnée.
```sql
ALTER TABLE workspace.lab05.ev_part REPLACE PARTITIONED BY WITH CLUSTER BY (event_date, customer_id);
```

### C. Deletion vectors avec MERGE (15 min)
11. Deux tables identiques, avec et sans DV :
```sql
CREATE OR REPLACE TABLE workspace.lab05.cust_dv  TBLPROPERTIES ('delta.enableDeletionVectors' = true)
  AS SELECT customer_id, max(amount) AS amount FROM workspace.lab05.src GROUP BY customer_id;
CREATE OR REPLACE TABLE workspace.lab05.cust_nodv TBLPROPERTIES ('delta.enableDeletionVectors' = false)
  AS SELECT * FROM workspace.lab05.cust_dv;
```
12. Appliquer un petit MERGE (environ 100 lignes touchées) sur chacune :
```sql
CREATE OR REPLACE TEMP VIEW upd AS
SELECT customer_id, amount + 1 AS amount FROM workspace.lab05.cust_dv WHERE customer_id % 2000 = 0;

MERGE INTO workspace.lab05.cust_dv t USING upd s ON t.customer_id = s.customer_id
WHEN MATCHED THEN UPDATE SET t.amount = s.amount;
MERGE INTO workspace.lab05.cust_nodv t USING upd s ON t.customer_id = s.customer_id
WHEN MATCHED THEN UPDATE SET t.amount = s.amount;
```
13. Comparer les métriques :
```sql
DESCRIBE HISTORY workspace.lab05.cust_dv LIMIT 1;     -- colonne operationMetrics
DESCRIBE HISTORY workspace.lab05.cust_nodv LIMIT 1;
```
   👉 **Attendu** : sur `cust_dv`, des deletion vectors ajoutés (`numTargetDeletionVectorsAdded` > 0) et `numTargetRowsCopied` proche de 0. Sur `cust_nodv`, `numTargetRowsCopied` élevé : les lignes non modifiées des fichiers touchés sont **recopiées**. (Les noms exacts des métriques peuvent varier selon la version.)
14. Supprimer puis purger :
```sql
DELETE FROM workspace.lab05.cust_dv WHERE customer_id = 42;
REORG TABLE workspace.lab05.cust_dv APPLY (PURGE);
DESCRIBE HISTORY workspace.lab05.cust_dv;   -- opération REORG
VACUUM workspace.lab05.cust_dv;             -- rien ne part avant 7 jours : la rétention s'applique
SELECT * FROM workspace.lab05.cust_dv VERSION AS OF 1 WHERE customer_id = 42;  -- encore visible (time travel)
```
   👉 **Attendu** : après `PURGE`, la version courante n'a plus de DV, mais les anciens fichiers restent tant que la rétention n'est pas écoulée : le time travel montre encore la ligne.

### D. Change Data Feed (15 min)
15. Activer le CDF et noter la version :
```sql
ALTER TABLE workspace.lab05.cust_dv SET TBLPROPERTIES (delta.enableChangeDataFeed = true);
DESCRIBE HISTORY workspace.lab05.cust_dv LIMIT 1;   -- noter la version v0 (SET TBLPROPERTIES)
```
16. Lancer un stream **direct** sur la table, une première fois (il lit le snapshot courant) :
```python
def plain_copy():
    (spark.readStream.table("workspace.lab05.cust_dv")
       .writeStream.option("checkpointLocation", "/Volumes/workspace/lab05/chk/plain")
       .trigger(availableNow=True).toTable("workspace.lab05.cust_copy")
       .awaitTermination())
plain_copy()   # OK : snapshot initial
```
17. Modifier la table :
```sql
INSERT INTO workspace.lab05.cust_dv VALUES (999999, 10.0);
UPDATE workspace.lab05.cust_dv SET amount = 20.0 WHERE customer_id = 999999;
DELETE FROM workspace.lab05.cust_dv WHERE customer_id = 999999;
```
18. Lire les changements (remplacer `<v0>`) :
```sql
SELECT customer_id, amount, _change_type, _commit_version, _commit_timestamp
FROM table_changes('workspace.lab05.cust_dv', <v0>) ORDER BY _commit_version;
```
   👉 **Attendu** : 4 lignes : `insert`, `update_preimage` (10.0), `update_postimage` (20.0), `delete`, chacune avec sa `_commit_version`.
19. Lire avant `<v0>` : `SELECT * FROM table_changes('workspace.lab05.cust_dv', 0)`. 👉 **Attendu** : erreur, le CDF n'était pas actif à ces versions.
20. Relancer `plain_copy()`. 👉 **Attendu** : **erreur**, car la source contient maintenant des commits `UPDATE` / `DELETE` (une source de streaming Delta n'accepte que les ajouts). Avec `.option("skipChangeCommits", "true")`, le stream repartirait, mais en **ignorant** l'update et le delete.
21. Remplacer par un stream sur le CDF :
```python
V0 = 3   # remplacer par la version notée à l'étape 15
(spark.readStream.option("readChangeFeed", "true").option("startingVersion", V0)
   .table("workspace.lab05.cust_dv")
   .filter("_change_type != 'update_preimage'")
   .writeStream.option("checkpointLocation", "/Volumes/workspace/lab05/chk/cdf")
   .trigger(availableNow=True).toTable("workspace.lab05.cust_changes")
   .awaitTermination())
display(spark.table("workspace.lab05.cust_changes"))
```
   👉 **Attendu** : `insert`, `update_postimage`, `delete`. En production, on applique ces lignes au gold avec un `MERGE` dans `foreachBatch`, ou avec AUTO CDC.

### E. Jointures et shuffle dans le query profile (10 min)
22. Petite dimension et jointure :
```sql
CREATE OR REPLACE TABLE workspace.lab05.dim_device AS
SELECT id AS device_id, concat('model_', id % 50) AS model FROM range(5000);

SELECT d.model, sum(e.amount) FROM workspace.lab05.src e
JOIN workspace.lab05.dim_device d ON e.device_id = d.device_id GROUP BY d.model;
```
   👉 **Attendu** : jointure **broadcast** (pas de shuffle du côté `src`). Shuffle seulement pour l'agrégation.
23. Forcer une jointure par shuffle et comparer :
```sql
SELECT /*+ SHUFFLE_HASH(d) */ d.model, sum(e.amount) FROM workspace.lab05.src e
JOIN workspace.lab05.dim_device d ON e.device_id = d.device_id GROUP BY d.model;
```
   👉 **Attendu** : un **Shuffle/Exchange** sur les deux côtés, plus d'octets échangés et un temps plus long (le moteur peut ignorer le hint). Sous Photon, on voit des *hash joins* plutôt que des sort-merge.

### F. Cache disque (hors Free Edition, 10 min, optionnel)
24. Sur un cluster classique avec des workers à **SSD local** (type d'instance *cache-accelerated* dans la liste de ton cloud), vérifier : `spark.conf.get("spark.databricks.io.cache.enabled")` → `true`.
25. Lancer deux fois `SELECT sum(amount) FROM <table> WHERE customer_id = 4242` sur une table Delta de quelques Go. Comparer la durée des deux exécutions. 👉 **Attendu** : la 2ᵉ exécution lit depuis le cache local et va plus vite.
26. `spark.conf.set("spark.databricks.io.cache.enabled", "false")`, puis relancer. 👉 **Attendu** : retour à la durée de la première exécution (lecture distante). Mettre à jour une ligne de la table, réactiver le cache et relancer : les fichiers modifiés sont relus (invalidation automatique).

### G. Predictive Optimization et nettoyage (5 min)
27. Vérifier PO :
```sql
DESCRIBE SCHEMA EXTENDED workspace.lab05;   -- Predictive Optimization : ENABLE (inherited from ...)
ALTER TABLE workspace.lab05.ev_lc CLUSTER BY AUTO;
SHOW TBLPROPERTIES workspace.lab05.ev_lc;   -- clusterByAuto = true
SELECT operation_type, operation_status, start_time
FROM system.storage.predictive_optimization_operations_history
WHERE schema_name = 'lab05' ORDER BY start_time DESC;
```
   👉 **Attendu** : `clusterByAuto = true`. Des lignes PO n'apparaissent qu'après plusieurs heures, et seulement si PO est disponible sur le compte.
28. Nettoyage : `DROP SCHEMA workspace.lab05 CASCADE;`

## Questions d'entraînement

**Q1.** *(Objective: UC managed tables, Predictive Optimization — maintenance overhead)* A team owns 400 external Delta tables registered in Unity Catalog. They maintain nightly jobs running `OPTIMIZE` and weekly jobs running `VACUUM` and `ANALYZE`, and tune file sizes per table. They want to remove this operational work with minimal risk. What should they do?
- A. Enable predictive optimization at the account level; it will start maintaining the external tables
- B. Replace the nightly jobs with `OPTIMIZE ... ZORDER BY` on every table, scheduled by predictive optimization
- C. Convert the tables to Unity Catalog managed tables (for example with `ALTER TABLE ... SET MANAGED`), keep predictive optimization enabled, and decommission the maintenance jobs
- D. Set `delta.autoOptimize.autoCompact = true` on every table and drop `VACUUM`, since compaction deletes old files
<details><summary>Réponse</summary>

**C.** PO ne s'applique qu'aux tables **managées** UC. Une fois converties, elles bénéficient de PO (`OPTIMIZE`, `VACUUM`, `ANALYZE`), du réglage automatique de la taille des fichiers et du metadata caching. Les jobs manuels deviennent inutiles.
- A : PO ignore les tables externes, même activée au niveau du compte.
- B : PO ne fait jamais de ZORDER, et on garderait une maintenance manuelle.
- D : l'auto compaction ne supprime pas les anciens fichiers ; seul `VACUUM` le fait. Sans lui, le stockage grossit.
</details>

**Q2.** *(Objective: Predictive Optimization — inheritance)* Predictive optimization is enabled at the account level. An admin runs `ALTER CATALOG sales DISABLE PREDICTIVE OPTIMIZATION`, then `ALTER SCHEMA sales.gold ENABLE PREDICTIVE OPTIMIZATION`. Table `sales.silver.orders` has never been altered. Table `sales.gold.kpis` was set with `ALTER TABLE ... INHERIT PREDICTIVE OPTIMIZATION`. Both are managed tables. What is the effective state?
- A. Both tables are enabled, because the account-level setting always wins
- B. `sales.silver.orders` is disabled (inherits from the catalog) and `sales.gold.kpis` is enabled (inherits from the schema)
- C. Both tables are disabled, because the catalog setting overrides lower levels
- D. `sales.silver.orders` is enabled and `sales.gold.kpis` is disabled
<details><summary>Réponse</summary>

**B.** Chaque objet hérite du parent **le plus proche** qui a une valeur explicite. `silver` n'a rien de défini, donc il prend la valeur du catalog (`DISABLE`). `gold` est en `ENABLE`, et `kpis` en `INHERIT` reprend cette valeur. Vérification : `DESCRIBE TABLE EXTENDED`.
- A : le compte n'est que la valeur par défaut ; un niveau inférieur explicite l'emporte.
- C : un schéma peut surcharger son catalog.
- D : c'est l'inverse de la règle d'héritage.
</details>

**Q3.** *(Objective: choose Delta optimization technique)* A managed Unity Catalog table receives hourly appends of web events (about 3 TB today, growing quickly). Analysts and new dashboards filter on columns that change every quarter: first `country`, now `campaign_id` and `device_type`. Predictive optimization is enabled and the team does not want to track query patterns manually. Which layout should they choose?
- A. Partition by `country` and Z-order by `campaign_id`
- B. Enable deletion vectors only; they speed up selective reads
- C. `CLUSTER BY (country, campaign_id, device_type, event_date, user_id)` to cover every possible filter
- D. `CLUSTER BY AUTO`, letting Databricks select and evolve clustering keys from the query history
<details><summary>Réponse</summary>

**D.** L'automatic liquid clustering choisit les clés à partir de l'historique des requêtes et ne les change que si le gain dépasse le coût. Les conditions sont remplies : table managée UC, PO activée.
- A : le partitionnement et le ZORDER sont figés et demandent une maintenance manuelle ; ils ne suivent pas l'évolution des filtres.
- B : les DV accélèrent les écritures (`MERGE`, `UPDATE`, `DELETE`), pas le data skipping.
- C : 5 clés dépassent le maximum de 4, et trop de clés dégrade les filtres sur une seule colonne.
</details>

**Q4.** *(Objective: choose Delta optimization technique — deletion vectors)* A table has deletion vectors enabled. To honor a GDPR erasure request, an engineer runs `DELETE FROM customers WHERE customer_id = 42`. An auditor shows the row's values are still present in the table's Parquet files in cloud storage. What sequence physically removes them while respecting table retention?
- A. Run `REORG TABLE customers APPLY (PURGE)`, then run `VACUUM` after the retention period has passed
- B. Disable the retention duration check, set `delta.deletedFileRetentionDuration` to `'interval 0 hours'` and run `VACUUM customers` immediately after the `DELETE`
- C. Disable deletion vectors; existing soft-deleted rows are then rewritten automatically
- D. Run `OPTIMIZE customers ZORDER BY (customer_id)`; Z-ordering rewrites every file
<details><summary>Réponse</summary>

**A.** Avec les DV, un `DELETE` est un *soft delete* : la ligne reste dans le fichier, marquée dans un DV. `REORG ... APPLY (PURGE)` réécrit les fichiers qui portent des DV. Les anciens fichiers restent référencés par l'historique : un `VACUUM` après la rétention les supprime.
- B : sans `PURGE`, le fichier qui contient la ligne est toujours actif, donc `VACUUM` ne le supprime pas. Et une rétention à 0 h exige de désactiver le garde-fou `retentionDurationCheck` et casse le time travel et les lecteurs en cours.
- C : désactiver la fonctionnalité ne réécrit pas les fichiers existants.
- D : ZORDER n'a pas pour but de purger et ne garantit pas d'appliquer tous les DV ; c'est aussi une maintenance manuelle dépassée.
</details>

**Q5.** *(Objective: choose Delta optimization technique / Liquid vs partitioning)* A 2 TB Delta table partitioned by `region` (8 values) receives hundreds of small `MERGE` operations per hour, each touching a few rows across many files. Deletion vectors are enabled, yet `DESCRIBE HISTORY` shows many files rewritten per `MERGE`, and concurrent merges often fail with conflicts. What is the best change?
- A. Add `ZORDER BY (customer_id)` within each partition
- B. Increase `delta.deletedFileRetentionDuration` to 30 days
- C. Convert the table to liquid clustering without partitioning (for example `CLUSTER BY (region, customer_id)`), keeping deletion vectors enabled
- D. Partition by `customer_id` so each merge touches a single partition
<details><summary>Réponse</summary>

**C.** Sur une table partitionnée, `MERGE` peut réécrire les fichiers touchés au lieu d'écrire des DV, et la row-level concurrency n'existe pas. Une table liquid non partitionnée écrit des DV, et la row-level concurrency (DBR 14.3 LTS+, DV activés) limite les conflits aux mêmes lignes. Avec 2 To, la doc recommande déjà le liquid plutôt que le partitionnement.
- A : ZORDER ne change rien à la write amplification et provoque lui-même des conflits avec les écritures.
- B : la rétention concerne `VACUUM` et le time travel, pas le coût des MERGE.
- D : partitionner par une clé à forte cardinalité crée des millions de petits fichiers.
</details>

**Q6.** *(Objective: caching)* On a classic all-purpose cluster, data scientists repeatedly run different aggregations over the same three Delta tables (about 300 GB) during the day. Each query re-reads data from cloud storage. Tables are updated twice a day by a separate job. Which approach best improves repeated read performance with the least code and no stale results?
- A. Call `df.cache()` on each table at the start of every notebook
- B. Use worker instance types with local SSDs so the disk cache is enabled automatically
- C. Run `CACHE SELECT * FROM` each table every morning
- D. Copy the tables to the driver's local disk with `dbutils.fs.cp`
<details><summary>Réponse</summary>

**B.** Le cache disque (ex-« Delta cache ») copie automatiquement les fichiers Parquet/Delta lus sur les SSD locaux, et invalide les entrées quand les fichiers changent : pas de résultat obsolète après les mises à jour. Il est activé par défaut sur les instances compatibles.
- A : `.cache()` est manuel, consomme la mémoire des executors et ne voit pas les mises à jour faites par l'autre job.
- C : `CACHE SELECT` est ignoré en DBR 14.2+ et sur les SQL warehouses.
- D : le driver n'est pas distribué ; cela ne profite pas aux executors et les copies deviennent obsolètes.
</details>

**Q7.** *(Objective: Change Data Feed)* A streaming job reads `silver.customers` with `spark.readStream.table(...)` to maintain `gold.customer_summary`. Since the silver table started receiving `MERGE` upserts and GDPR deletes, the stream fails. The gold table must reflect updates and deletes incrementally. What should the engineer do?
- A. Enable Change Data Feed on `silver.customers` and read it with `readChangeFeed = true` from a starting version, handling each `_change_type` downstream
- B. Set `skipChangeCommits = true` on the stream
- C. Set `ignoreChanges = true` on the stream
- D. Replace the stream with a nightly full overwrite of the gold table
<details><summary>Réponse</summary>

**A.** Un stream direct sur une table Delta n'accepte que les ajouts. Le CDF expose chaque changement de ligne (`insert`, `update_preimage`/`update_postimage`, `delete`), avec `_commit_version`, pour un traitement incrémental en aval.
- B : `skipChangeCommits` fait repartir le stream, mais **ignore** les updates et deletes : le gold serait faux.
- C : `ignoreChanges` est déprécié, réémet des lignes inchangées (doublons) et ne propage pas les deletes.
- D : une réécriture complète fonctionne, mais elle n'est pas incrémentale et coûte cher.
</details>

**Q8.** *(Objective: Change Data Feed — semantics)* A gold job computes the total `credit_limit` change per day from `table_changes('silver.accounts', 120)`. Over a day with 1,000 updates and no inserts or deletes, the job reports roughly twice the expected number of changed rows and wrong totals. What is the most likely cause?
- A. The CDF retention expired, so the function returned duplicate files
- B. `table_changes` must be called with a timestamp, not a version
- C. Deletion vectors duplicate rows in the change feed
- D. Each update emits both an `update_preimage` and an `update_postimage` row, and the job did not filter or pair them
<details><summary>Réponse</summary>

**D.** Un `UPDATE` produit **deux** lignes dans le CDF : l'image avant et l'image après. Pour connaître le nouvel état, garder `update_postimage` ; pour un delta, faire postimage − preimage.
- A : une rétention expirée provoque une erreur, pas des doublons.
- B : `table_changes` accepte une version ou un timestamp.
- C : les DV n'ont aucun effet sur le contenu du CDF ; ils ne concernent que le stockage.
</details>

**Q9.** *(Objective: query profile — data skipping)* A table has 60 columns. Queries filter on `order_status`, the 45th column. Liquid clustering is not possible yet because the table is read by an older external client. The query profile shows the scan reading nearly all files, and a `COVERAGE_STATS_DELTA` insight reports statistics as Unavailable for the filtered column. What fixes data skipping on this column?
- A. Increase the SQL warehouse size
- B. Run `OPTIMIZE` with the default settings
- C. Set `delta.dataSkippingStatsColumns` to include `order_status`, then run `ANALYZE TABLE ... COMPUTE DELTA STATISTICS` to recompute stats for existing files
- D. Enable the disk cache on the warehouse
<details><summary>Réponse</summary>

**C.** Par défaut, les stats ne couvrent que les **32 premières colonnes** : sans min/max sur `order_status`, aucun fichier ne peut être ignoré. `dataSkippingStatsColumns` ajoute la colonne pour les écritures futures, et `ANALYZE ... COMPUTE DELTA STATISTICS` (DBR 14.3 LTS+) recalcule les stats des fichiers existants.
- A : un warehouse plus grand lit plus vite, mais lit toujours tout.
- B : `OPTIMIZE` compacte les fichiers sans ajouter de stats sur cette colonne.
- D : le cache accélère les relectures, pas l'élagage des fichiers.
</details>

**Q10.** *(Objective: query profile — join strategy)* A nightly query joins a 4 TB fact table to a 25 MB `dim_store` table. The query profile shows the join with a large Shuffle (Exchange) on both inputs, and most of the time spent in the shuffle of the fact side. Task durations are balanced. `dim_store` was recently recreated and has no table statistics. What should the engineer do first?
- A. Salt the join key on both tables
- B. Add a `BROADCAST(dim_store)` hint (or compute statistics so the optimizer can choose a broadcast join)
- C. Increase `spark.sql.shuffle.partitions` to 10,000
- D. Partition the fact table by `store_id`
<details><summary>Réponse</summary>

**B.** Une dimension de 25 Mo tient en broadcast : chaque executor la reçoit, et le shuffle de la table de faits disparaît. Sans stats, l'optimiseur ne sait pas que la table est petite ; `ANALYZE TABLE ... COMPUTE STATISTICS` ou le hint corrige le choix.
- A : le salting traite un skew ; ici les tâches sont équilibrées.
- C : plus de partitions ne supprime pas le shuffle de 4 To.
- D : partitionner par `store_id` ne change pas la stratégie de jointure et crée des petits fichiers.
</details>

**Q11.** *(Objective: query profile — shuffle and spill)* A query on a Medium serverless SQL warehouse aggregates 1.5 billion rows with `SELECT *` from a wide table before grouping. The profile shows high Memory peak on the aggregation, a `DATA_SPILL` insight, a `WIDE_PROJECTION` insight, and no queue time. Which combination is most appropriate?
- A. Select only the needed columns before aggregating, and use a larger warehouse size if spill remains
- B. Increase the warehouse maximum number of clusters
- C. Run `OPTIMIZE ... FULL` on the source table
- D. Disable Photon to reduce memory usage
<details><summary>Réponse</summary>

**A.** Le spill vient d'un manque de mémoire par requête. Lire moins de colonnes réduit le volume en mémoire et dans le shuffle ; si le spill persiste, il faut un warehouse plus **grand** (taille = ressources par requête).
- B : le max clusters gère la **concurrence** (file d'attente), absente ici.
- C : reclusteriser n'enlève pas le `SELECT *` ni le volume agrégé.
- D : Photon accélère les agrégations ; le désactiver ralentit sans régler la mémoire.
</details>

**Q12.** *(Objective: Liquid Clustering vs partitioning/ZORDER)* A 600 GB table is partitioned by `event_date` (about 1,100 partitions of roughly 550 MB) and Z-ordered by `device_id` in a nightly job. Queries filter on `event_date` ranges and on `device_id`. The team wants fewer files, less maintenance and the ability to change keys later. What should they recommend?
- A. Keep date partitioning but switch the nightly job to `OPTIMIZE` without ZORDER
- B. Partition by `device_id` and Z-order by `event_date`
- C. Add `CLUSTER BY (event_date, device_id)` on top of the existing partitioning
- D. Replace partitioning and ZORDER with liquid clustering on `(event_date, device_id)`, and let predictive optimization run incremental clustering
<details><summary>Réponse</summary>

**D.** À moins de 1 To, la doc dit de ne pas partitionner, et ces partitions sont sous le seuil de 1 Go. Le liquid couvre les deux filtres, s'entretient de façon incrémentale (par PO sur une table managée), et les clés restent modifiables. Conversion : `REPLACE PARTITIONED BY WITH CLUSTER BY` (DBR 18.1+) ou recréation de la table.
- A : garde des partitions trop petites et perd le skipping sur `device_id`.
- B : partitionner par une colonne à forte cardinalité multiplie les petits fichiers.
- C : le liquid est incompatible avec le partitionnement sur la même table.
</details>

## Auto-test
1. A large Delta table gets frequent small MERGEs touching a few rows each. What reduces write amplification, and what is the trade-off on reads?
<details><summary>Réponse</summary>Activer les <b>deletion vectors</b> : les lignes modifiées ou supprimées sont marquées sans réécrire tout le fichier (merge-on-read). Contrepartie : la lecture doit appliquer les DV, jusqu'à ce qu'un <code>OPTIMIZE</code>, une auto compaction ou un <code>REORG ... APPLY (PURGE)</code> réécrive les fichiers. Préférer une table non partitionnée (liquid) pour que <code>MERGE</code> écrive bien des DV.</details>

2. A 400 GB table is partitioned by date and Z-ordered by customer_id. Queries filter on customer_id and region. What should you recommend?
<details><summary>Réponse</summary>Passer en Liquid Clustering (ex. <code>CLUSTER BY (customer_id, region)</code>), sans partitionnement ni ZORDER : moins de 1 To ne se partitionne pas, les clés restent modifiables et PO entretient le clustering. Sur une table managée avec PO et des filtres changeants : <code>CLUSTER BY AUTO</code>.</details>

3. Downstream gold tables must process only rows updated or deleted in silver. Which feature, and which rows do you keep for an upsert?
<details><summary>Réponse</summary>Change Data Feed sur la table silver (<code>delta.enableChangeDataFeed = true</code>), lu avec <code>readChangeFeed</code> ou <code>table_changes()</code>. Pour un upsert, garder <code>insert</code>, <code>update_postimage</code> et <code>delete</code>, et ignorer <code>update_preimage</code>. Le CDF n'est lisible qu'à partir de son activation et dans la limite de la rétention.</details>

4. The query profile shows almost no files pruned on a filter by event_date. Name two possible causes and their fixes.
<details><summary>Réponse</summary>1) Les données ne sont pas organisées sur event_date : clusteriser dessus (liquid ou <code>CLUSTER BY AUTO</code>), puis <code>OPTIMIZE</code> (<code>FULL</code> si les clés viennent de changer). 2) Pas de stats sur la colonne (au-delà des 32 premières, insight <code>COVERAGE_STATS_DELTA</code>) : <code>delta.dataSkippingStatsColumns</code> puis <code>ANALYZE TABLE ... COMPUTE DELTA STATISTICS</code>. Vérifier aussi que le filtre porte sur la colonne brute.</details>

5. What does Predictive Optimization run, on which tables, and with which requirements?
<details><summary>Réponse</summary><code>OPTIMIZE</code> (clustering liquid incrémental, jamais de ZORDER), <code>VACUUM</code> (avec la rétention de la table, 7 jours par défaut), <code>ANALYZE</code> et <code>REFRESH INDEX</code>. Uniquement sur les tables <b>managées</b> Unity Catalog (Delta et Iceberg), jamais les tables externes ni celles reçues par OpenSharing. Plan Premium, région supportée, exécution sur serverless jobs. Activée par défaut, héritage compte → catalog → schema → table.</details>

6. A sort-merge FULL OUTER JOIN shows one task reading 60 GB while the median is 300 MB, with AQE enabled. Why doesn't AQE fix it, and what do you do?
<details><summary>Réponse</summary>AQE découpe une partition skewée en dupliquant la partition de l'autre côté ; c'est impossible quand l'autre côté doit être conservé en entier. Côtés découpables : les deux en <code>INNER</code>, gauche en <code>LEFT</code>, droite en <code>RIGHT</code>, <b>aucun en <code>FULL OUTER</code></b>. Traiter la clé chaude à part (filtre, jointure séparée, <code>UNION ALL</code>) ou saler la clé.</details>

## Sources
- https://docs.databricks.com/aws/en/tables/managed — avantages des tables managées UC, metadata caching, `UNDROP`
- https://docs.databricks.com/aws/en/tables/convert-external-managed — `ALTER TABLE ... SET MANAGED` (DBR 17.3 LTS+ ou serverless)
- https://docs.databricks.com/aws/en/optimizations/predictive-optimization — opérations, héritage, Premium, history table, rétention
- https://docs.databricks.com/aws/en/tables/clustering — liquid clustering : clés, `OPTIMIZE FULL`, clustering on write, `REPLACE PARTITIONED BY`
- https://docs.databricks.com/aws/en/tables/automatic-liquid-clustering — `CLUSTER BY AUTO`
- https://docs.databricks.com/aws/en/tables/partitions — seuils 1 To / 100 To / 1 Go, ingestion time clustering
- https://docs.databricks.com/aws/en/delta/deletion-vectors — DV, versions par opération, `REORG ... APPLY (PURGE)`, VACUUM
- https://docs.databricks.com/aws/en/optimizations/isolation/row-level-concurrency — conditions de la row-level concurrency
- https://docs.databricks.com/aws/en/delta/data-skipping — stats sur 32 colonnes, `dataSkippingStatsColumns`, ZORDER
- https://docs.databricks.com/aws/en/delta/tune-file-size — auto compaction, optimized writes, `targetFileSize`, autotuning
- https://docs.databricks.com/aws/en/optimizations/disk-cache — disk cache (ex-Delta cache, ex-DBIO cache), activé par défaut sur certains types de nœuds, différence avec le cache Spark, `CACHE SELECT` ignoré
- https://docs.databricks.com/aws/en/sql/user/queries/query-caching — caches des SQL warehouses
- https://docs.databricks.com/aws/en/delta/delta-change-data-feed — CDF : activation, colonnes, `table_changes`, rétention, limites
- https://docs.databricks.com/aws/en/structured-streaming/delta-lake — stream Delta, `skipChangeCommits`, `ignoreChanges` déprécié
- https://docs.databricks.com/aws/en/sql/user/queries/query-profile — accès et lecture du query profile
- https://docs.databricks.com/aws/en/sql/user/queries/performance-insights — liste des performance insights
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-hints — hints de jointure et priorité
- https://docs.databricks.com/aws/en/optimizations/aqe — AQE : broadcast 30 Mo, skew 5 × / 256 Mo, côtés découpables par type de jointure (aucun en `FULL OUTER`)
- https://docs.databricks.com/aws/en/compute/photon — Photon : périmètre, limites
- https://docs.databricks.com/aws/en/compute/serverless/performance-modes — mode performance vs standard
- https://docs.databricks.com/aws/en/jobs/run-serverless-jobs — query profile des jobs serverless, mode par défaut
- https://docs.databricks.com/aws/en/admin/system-tables/pricing — `system.billing.list_prices`, `pricing.default`
- https://docs.databricks.com/aws/en/compute/clusters-manage — auto-termination 10 à 43 200 min
