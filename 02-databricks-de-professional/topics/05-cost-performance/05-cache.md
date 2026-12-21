# Caches : disk cache, cache Spark, caches de résultats — Databricks DE Professional
> Fiche détaillée du sujet « Cache » de la mind map de [05 — Cost & Performance Optimization](../05-cost-performance.md). Section(s) du guide officiel : **Section 5 — Cost & Performance Optimization** (objectif 3 : comprendre comment le cache — « Delta cache » — améliore les performances des lectures répétées des mêmes données).

## L'essentiel en 5 lignes
- **Disk cache** (ex-**Delta cache**, ex-**DBIO cache**) : copie **automatique**, à la première lecture, des fichiers **Parquet/Delta** distants sur les **SSD locaux** des workers, dans un format intermédiaire rapide ; invalidé automatiquement quand les fichiers changent.
- Activé par défaut sur les types d'instance compatibles (SSD, *cache-accelerated*) ; `spark.databricks.io.cache.enabled` ; utilise au plus la **moitié** du SSD local.
- **Cache Spark** (`.cache()`, `persist()`, `CACHE TABLE`) : **manuel**, en mémoire (selon le storage level), pour réutiliser un **résultat calculé** dans une session ; ne voit pas les écritures faites ensuite par d'autres.
- **`CACHE SELECT` est ignoré** sur les SQL warehouses et en **DBR 14.2+** (algorithme de cache disque amélioré).
- **SQL warehouses** : disk cache + **local result cache** (par cluster) + **remote result cache** (serverless, **24 h**, partagé dans le workspace) ; invalidés quand les tables changent ; `SET use_cached_result = false` pour un benchmark.

## Disk cache SSD auto

### Fonctionnement
- Quand un nœud lit un fichier Parquet depuis le stockage objet (S3, ADLS, GCS), il en garde une copie **locale** dans un format de décodage rapide ; les lectures suivantes du même fichier évitent l'aller-retour réseau.
- Couvre **tous les fichiers de données Parquet**, donc les tables Delta (et Iceberg, stockées en Parquet). Ne couvre pas CSV/JSON bruts.
- Évaluation **paresseuse** : rien n'est préchargé, le cache se remplit à la lecture.
- Le nom « Delta cache » prêtait à confusion (il ne fait pas partie du protocole Delta) : d'où « disk cache ». L'examen garde « Delta cache » dans le libellé de l'objectif.

### Cohérence et éviction
| Événement | Effet |
|---|---|
| Fichier créé, modifié, écrasé ou supprimé | Détecté ; entrées obsolètes **invalidées** automatiquement |
| Cache plein | Éviction **LRU** |
| Redémarrage du cluster | Cache perdu |
| Worker retiré par l'autoscaling | Son cache est perdu ; relecture depuis la source |
| `spark.databricks.io.cache.enabled = false` | Arrête d'ajouter et de lire ; ne vide pas l'existant |

- Pas d'invalidation manuelle à prévoir : c'est l'atout face au cache Spark.
- Comme Delta écrit de **nouveaux fichiers** à chaque modification, les fichiers inchangés restent en cache après un `MERGE` ; seuls les fichiers réécrits sont relus.

### Configuration (compute classique)
```text
spark.databricks.io.cache.enabled            true
spark.databricks.io.cache.maxDiskUsage       50g     # par nœud, données en cache
spark.databricks.io.cache.maxMetaDataCache   1g      # par nœud, métadonnées
spark.databricks.io.cache.compression.enabled false
```
- Les trois réglages de taille/compression se posent **à la création du cluster** (Spark config) ; les valeurs ci-dessus sont les exemples de la doc, pas des défauts.
- Le plus simple : un type de worker à **SSD local** (familles *storage optimized* / *cache-accelerated*, ex. AWS `i3`, `i4i` ; Azure `L`-series ou `*ds_v5`) : le cache est **préconfiguré** (exemples de familles à vérifier dans la liste d'instances de ton cloud).
- Activer / désactiver à chaud dans une session :
```python
spark.conf.set("spark.databricks.io.cache.enabled", "true")
spark.conf.get("spark.databricks.io.cache.enabled")
```
- Observer : Spark UI → onglet **Storage** (état du disk cache par executor) et métriques du scan (octets lus depuis le cache vs distant) (à vérifier : la page de doc actuelle ne décrit plus la surveillance).

### Ce que le cache ne remplace pas
| Problème | Le disk cache aide ? | Vraie solution |
|---|---|---|
| Requête qui lit 100 % des fichiers malgré un filtre | Un peu (lecture locale plus rapide), mais lit toujours tout | Layout + stats ([02 — Layout](02-layout.md)) |
| Premier accès à une table jamais lue | Non (cache froid) | — |
| Requête qui spille ou shuffle beaucoup | Non (le coût est après le scan) | Requête, taille du compute ([06 — Query profile](06-query-profile.md)) |
| Données relues souvent, fichiers stables | **Oui** | — |
| Petits fichiers très nombreux | Peu (le coût est l'ouverture et le listing) | Compaction / PO |

- Le cache réduit la **latence d'I/O** ; le data skipping réduit le **volume** lu. Les deux se combinent : moins de fichiers à lire, et ceux qu'on relit sont locaux.
- Les tables qui changent sans arrêt (streaming en continu, `MERGE` fréquents avec réécritures) profitent moins du cache : les fichiers réécrits sont relus depuis le stockage. Les DV limitent ces réécritures.

### Mesurer l'effet
- Lancer deux fois la même requête (en changeant un littéral pour contourner le cache de résultats sur warehouse) et comparer, dans le profil ou la Spark UI, les octets lus depuis le stockage distant et la durée du scan.
- Comparer avec `spark.databricks.io.cache.enabled = false` sur compute classique.

### CACHE SELECT
```sql
CACHE SELECT * FROM main.silver.events;                                -- ignoré sur SQL warehouse et DBR 14.2+
CACHE SELECT customer_id, amount FROM main.silver.events WHERE event_date >= '2026-12-01';
```
- Préchauffait le disk cache pour des colonnes / lignes choisies (tables Delta et Parquet, vues simples).
- Aujourd'hui : **ignoré** sur SQL warehouses et DBR 14.2+. Ne jamais le proposer comme solution moderne.

## Cache Spark manuel

### API
```python
df = spark.table("main.silver.events").filter("event_date >= '2026-12-01'")
df.cache()                       # = persist() avec le niveau par défaut (mémoire, débordement sur disque)
df.count()                       # action qui matérialise (classique : cache paresseux)
agg1 = df.groupBy("event_type").count()
agg2 = df.groupBy("customer_id").sum("amount")
df.unpersist()                   # libérer la mémoire des executors
```
```sql
CACHE TABLE recent AS SELECT * FROM main.silver.events WHERE event_date >= '2026-12-01';
UNCACHE TABLE recent;
```
- Usage légitime : un résultat **coûteux à calculer** (jointures, transformations) réutilisé plusieurs fois dans le **même** notebook/job.
- Inconvénients : mémoire des executors prise aux traitements, risque de spill, **données figées** (les écritures d'autres jobs ne sont pas vues), perdu en cas de perte d'executor, oublis d'`unpersist`.
- Les caches Spark sont **par cluster et par application** : un autre cluster ou un SQL warehouse n'en profite pas.

### Sur serverless (notebooks et jobs)
| Point | Comportement |
|---|---|
| Statut | **Public Preview**, activée par défaut (désactivable par un admin) ; environnement serverless **version 5+** |
| `df.cache()` | **Eager** : exécute la requête et matérialise un **snapshot** avant de rendre la main |
| Portée | Seuls `df` et les DataFrames **dérivés** lisent le snapshot ; la même requête réécrite à part relit les tables |
| Fraîcheur | Snapshot figé : les écritures ultérieures sur les sources ne sont pas vues |
| Durée | Jusqu'à la fin de la session, **7 jours** max |
| `persist(level)` | Alias ; le storage level est **ignoré** ; `storageLevel` renvoie `DISK_ONLY` |
| `unpersist()` | Détruit `df` : y accéder ensuite lève `CACHE_DATAFRAME_ACCESS_AFTER_UNCACHE` |
| Non supporté | `CACHE TABLE`, `UNCACHE TABLE`, `REFRESH TABLE`, `CLEAR CACHE` (exception) |

- Recommandation générique Databricks pour du réutilisable durable : **matérialiser** dans une table Delta (ou une table temporaire de session) plutôt que `cache()`.
- La doc serverless ne détaille pas de disk cache configurable : sur serverless on ne règle rien.

## Result cache warehouse

### Les caches d'un SQL warehouse
| Cache | Portée | Durée | Particularités |
|---|---|---|---|
| **Databricks SQL UI cache** | Par utilisateur, résultats et visualisations de l'éditeur SQL | **7 jours** max | Ne concerne pas les dashboards AI/BI (cache propre) |
| **Local result cache** | Par cluster du warehouse, en mémoire | **24 h** ; vidé à l'arrêt/redémarrage | Consulté en premier |
| **Remote result cache** | **Serverless uniquement**, partagé entre **tous les warehouses** du workspace, persistant | **24 h** | Clients ODBC/JDBC et **SQL Statement Execution API** ; survit à l'arrêt du warehouse (il faut un warehouse démarré pour y accéder) |
| **Disk cache** | SSD locaux du warehouse | Même cycle de vie que le local result cache | Automatique, invalidé quand les fichiers changent |

- Ordre de recherche : local → remote → exécution.
- Invalidation : les caches de résultats sont invalidés dès que les **tables sous-jacentes** sont mises à jour ; redéfinir une fonction invalide aussi.
- Non éligibles : requêtes avec des UDF Python/Scala/Java UC non déclarées `DETERMINISTIC`, UDTF Python UC ; les résultats d'UDF en cache ne sont réutilisés que **par le même utilisateur**.
- Une requête servie par le cache de résultats **n'a pas de query profile** (changer trivialement la requête, ex. la `LIMIT`, pour obtenir un profil).

### Quand le result cache ne sert pas
- Requête **différente** (autre littéral, autre `LIMIT`, autre colonne) : nouveau calcul ; le disk cache peut encore aider.
- Tables sources mises à jour depuis le calcul : résultat invalidé.
- Entrée de plus de **24 h** (local ou remote), ou warehouse pro/classic redémarré (le local est vidé, et il n'y a pas de remote).
- UDF externes non `DETERMINISTIC`, UDTF Python UC.
- Ne pas déclarer `DETERMINISTIC` une fonction qui dépend d'un état externe ou dont les appels (API, écritures, logs) doivent avoir lieu à chaque exécution.

```sql
SET use_cached_result = false;   -- tests et benchmarks uniquement
SELECT region, sum(amount) FROM main.gold.sales GROUP BY region;
```

### Où tombe chaque lecture
Requête SQL répétée sur un warehouse **serverless** :
1. **Local result cache** du cluster : résultat identique déjà calculé ? → réponse immédiate, pas de profil.
2. **Remote result cache** du workspace (24 h) : même requête lancée par un autre warehouse ou un client JDBC ? → réponse immédiate.
3. Sinon exécution : le scan lit d'abord le **disk cache** (fichiers déjà lus par ce cluster), puis le stockage objet pour le reste.
4. Une écriture sur une table source invalide les résultats en cache ; seuls les fichiers réécrits sortent du disk cache.

Notebook PySpark sur cluster **classique** à SSD :
1. Lecture d'une table Delta : disk cache automatique (fichiers Parquet).
2. `df.cache()` explicite : blocs en mémoire des executors pour le DataFrame calculé, en plus du disk cache.
3. Changement de cluster ou redémarrage : tout est perdu ; les tables restent la source de vérité.

### Scénario d'examen type
Équipe d'analystes sur un cluster all-purpose classique, 300 Go de tables Delta relues toute la journée, tables rechargées deux fois par jour par un autre job :
- **Bonne réponse** : types de workers à SSD local → disk cache automatique, cohérent après les rechargements.
- Mauvaises réponses : `df.cache()` dans chaque notebook (manuel, mémoire, figé), `CACHE SELECT` chaque matin (ignoré), copie sur le driver (non distribuée).
- Variante SQL warehouse avec dashboards identiques rafraîchis souvent : **result cache** ; avec serverless, le remote result cache est partagé entre warehouses.

## Tableaux de comparaison / de décision
| | **Disk cache** | Cache Spark | Result cache (warehouse) |
|---|---|---|---|
| Stockage | SSD locaux des workers, format intermédiaire | Mémoire (et disque selon le niveau) | Résultats de requêtes |
| Contenu | Fichiers Parquet/Delta lus | N'importe quel DataFrame/RDD | Résultat final exact |
| Déclenchement | **Automatique** à la 1re lecture | **Manuel** (code) | Automatique |
| Évaluation | Paresseuse | Paresseuse (classique) ; eager sur serverless | — |
| Éviction | LRU, changement de fichier, redémarrage | LRU, `unpersist()` | 24 h, mise à jour des tables |
| Cohérence | Détecte les changements | **Figé** | Invalidé si les tables changent |
| Gain | Requêtes **différentes** sur les **mêmes fichiers** | Réutiliser un calcul coûteux | Requête **identique** répétée |

| Situation | Réponse |
|---|---|
| Data scientists qui relancent des agrégations différentes sur les mêmes tables Delta | Workers à **SSD** → disk cache automatique |
| Dashboard SQL relancé à l'identique toutes les 5 min, tables chargées une fois par jour | **Result cache** (serverless : remote, partagé) |
| Résultat d'une jointure lourde réutilisé 5 fois dans le même job | `df.cache()` puis `unpersist()`, ou table intermédiaire |
| Mesurer le vrai temps d'une requête sur warehouse | `SET use_cached_result = false` |
| « Préchauffer » le cache le matin | Rien : `CACHE SELECT` est ignoré ; le disk cache se remplit tout seul |
| Lectures répétées sur un cluster qui autoscale fortement | Cache instable : figer la taille ou passer sur un warehouse |

## Pièges d'examen
- `.cache()` pour accélérer des dashboards SQL : c'est le disk cache et les caches de résultats qui jouent.
- `CACHE SELECT` pour préchauffer : ignoré sur SQL warehouses et en DBR 14.2+.
- Croire que le disk cache sert des données **obsolètes** après une mise à jour : il détecte les changements de fichiers.
- Croire que le cache Spark voit les écritures d'un autre job : non, il est figé.
- Copier des tables sur le disque du **driver** (`dbutils.fs.cp`) pour « cacher » : non distribué, obsolète.
- Choisir un type d'instance sans SSD local et s'étonner de ne pas avoir de disk cache.
- Penser que le remote result cache existe sur un warehouse **pro/classic** : serverless uniquement.
- Chercher le query profile d'une requête servie par le cache de résultats : il n'y en a pas.
- Utiliser `CACHE TABLE` sur serverless : exception.
- Croire que `df.cache()` sur serverless relit les tables à jour : c'est un snapshot figé, et une requête identique écrite à part ne l'utilise pas.
- Benchmarker une requête sur warehouse sans `SET use_cached_result = false` : le 2e run mesure le cache.
- Confondre « Delta cache » (disk cache, automatique) et la commande `CACHE TABLE` (cache Spark).

## Questions flash
1. Ancien nom du disk cache ?
<details><summary>Réponse</summary>

**Delta cache** (et DBIO cache).
</details>

2. Sur quel support et pour quels formats le disk cache stocke-t-il des données ?
<details><summary>Réponse</summary>

Sur les **SSD locaux** des workers, pour les fichiers **Parquet** (donc Delta) lus depuis le stockage objet.
</details>

3. Faut-il invalider le disk cache après un `MERGE` ?
<details><summary>Réponse</summary>

Non : il détecte les fichiers créés, modifiés ou supprimés et invalide les entrées obsolètes.
</details>

4. Quelle part du SSD local le disk cache utilise-t-il au maximum ?
<details><summary>Réponse</summary>

La **moitié**.
</details>

5. Que devient `CACHE SELECT` en DBR 14.2+ ?
<details><summary>Réponse</summary>

Il est **ignoré** (comme sur les SQL warehouses) ; un algorithme de cache disque amélioré le remplace.
</details>

6. Durée de vie et portée du remote result cache ?
<details><summary>Réponse</summary>

**24 h**, **serverless** uniquement, partagé entre tous les warehouses du workspace (ODBC/JDBC, Statement Execution API).
</details>

7. Comment désactiver le cache de résultats pour un benchmark ?
<details><summary>Réponse</summary>

`SET use_cached_result = false`.
</details>

8. Que fait `df.cache()` sur serverless ?
<details><summary>Réponse</summary>

Il exécute immédiatement la requête et stocke un **snapshot** figé, lisible par `df` et ses dérivés dans la session, 7 jours max (Public Preview, environnement 5+).
</details>

9. Quand préférer le cache Spark au disk cache ?
<details><summary>Réponse</summary>

Pour réutiliser plusieurs fois dans la même session un **résultat calculé** coûteux (pas de simples lectures de tables), en acceptant des données figées.
</details>

10. Qu'est-ce qui invalide les caches de résultats d'un SQL warehouse ?
<details><summary>Réponse</summary>

Toute mise à jour des tables sous-jacentes (et la redéfinition d'une fonction utilisée) ; sinon ils expirent après 24 h.
</details>

## Sources
- https://docs.databricks.com/aws/en/optimizations/disk-cache — anciens noms, fonctionnement, comparaison avec le cache Spark, configuration, moitié du SSD, `CACHE SELECT` ignoré, autoscaling
- https://docs.databricks.com/aws/en/sql/language-manual/delta-cache — syntaxe `CACHE SELECT`, ignoré sur SQL warehouses et DBR 14.2+
- https://docs.databricks.com/aws/en/sql/user/queries/query-caching — UI cache 7 jours, local et remote result cache 24 h, disk cache des warehouses, invalidation, UDF, `use_cached_result`
- https://docs.databricks.com/aws/en/compute/serverless/dataframe-cache — `df.cache()` sur serverless : snapshot, 7 jours, Public Preview, erreurs
- https://docs.databricks.com/aws/en/compute/serverless/limitations — `CACHE TABLE` & co non supportés, Spark UI absente
- https://docs.databricks.com/aws/en/sql/user/queries/query-profile — pas de profil pour une requête servie par le cache
