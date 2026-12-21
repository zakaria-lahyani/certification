# Ingestion depuis un notebook : JDBC, ODBC, REST — Databricks DE Associate
> Fiche détaillée du sujet « Notebook » de la mind map de [02 — Ingestion](../02-ingestion-loading.md). Section(s) du guide officiel : **Section 2 — Data Ingestion and Loading (21 %)**, objectif « utiliser JDBC/ODBC ou des clients REST dans un notebook pour écrire vers un stockage cloud ou une table UC, orchestré par Lakeflow Jobs » ; recoupe la Section 4 (Lakeflow Jobs).

## L'essentiel en 5 lignes
- **Principe** : sans connecteur, un notebook planifié par Lakeflow Jobs fait l'ingestion ; identifiants dans un secret, données vers un volume ou une table UC.
- **JDBC** est mono-thread par défaut ; pour paralléliser, il faut `partitionColumn`, `lowerBound`, `upperBound` et `numPartitions`. Les bornes ne filtrent aucune ligne.
- **Connexion JDBC UC** (`TYPE JDBCENVIRONMENT`) : la connexion porte les identifiants, l'utilisateur a `USE CONNECTION` et lit via `databricks.connection` ou `remote_query`.
- **ODBC** : `pyodbc` plus un driver natif installé par init script ; le code tourne sur le driver, donc non distribué, et impossible en serverless.
- **REST** : appel paginé avec retries, JSON brut écrit dans un volume UC, puis Auto Loader `availableNow` : copie rejouable et gouvernée.

## Avant d'écrire du code : la hiérarchie de la doc
1. Source couverte par un **connecteur managé** (CDC ou query-based) → le préférer.
2. Source supportée par **Lakehouse Federation** → la doc JDBC legacy dit : « *If Lakehouse Federation supports your source database, Databricks recommends using that instead* » (pour requêter sur place, ou comme base des connecteurs query-based).
3. Sinon : **connexion JDBC UC** (gouvernée), puis JDBC « brut » avec secrets.
4. API HTTP sans connecteur : client **REST** dans un notebook.

## JDBC « classique » (Spark)
```python
user = dbutils.secrets.get(scope="erp", key="jdbc_user")
pwd  = dbutils.secrets.get(scope="erp", key="jdbc_password")

df = (spark.read.format("jdbc")
        .option("url", "jdbc:postgresql://erp.example.com:5432/sales")
        .option("dbtable", "(SELECT * FROM public.orders WHERE order_date >= '2026-01-01') AS q")   # pushdown
        .option("user", user).option("password", pwd)
        .option("partitionColumn", "order_id")     # numérique, date ou timestamp ; idéalement indexée
        .option("lowerBound", "1")
        .option("upperBound", "400000000")
        .option("numPartitions", "16")             # = nb de requêtes / connexions parallèles
        .option("fetchsize", "10000")
        .load())

df.write.mode("append").saveAsTable("main.bronze.erp_orders")
```
```sql
-- Équivalent SQL legacy (vue temporaire JDBC)
CREATE TEMPORARY VIEW erp_orders_v
USING JDBC
OPTIONS (url 'jdbc:postgresql://erp.example.com:5432/sales', dbtable 'public.orders',
         user '...', password '...');
```

### Options

| Option | Rôle | À retenir |
|---|---|---|
| `url` | URL JDBC | Ne pas y mettre d'identifiants |
| `dbtable` | Table **ou sous-requête** aliasée `( … ) AS q` | Permet de pousser filtre/projection/jointure dans la base |
| `query` | Requête SQL (option Spark) | **Ne peut pas** être combinée avec `partitionColumn` (règle Spark) → utiliser `dbtable` avec sous-requête pour paralléliser |
| `user` / `password` | Identifiants | Depuis `dbutils.secrets.get` |
| `partitionColumn` | Colonne de découpage | Numérique, date ou timestamp ; bien répartie et indexée |
| `lowerBound` / `upperBound` | Bornes pour calculer le **pas** | Ne filtrent rien : les lignes hors bornes vont dans la 1re / dernière partition |
| `numPartitions` | Nombre de lectures parallèles (et max de connexions) | Doc : égal au nombre de cœurs executors sur un petit cluster ; « *Be wary of setting this value above 50* » |
| `fetchsize` | Lignes par aller-retour | Trop bas = latence ; trop haut = OOM ; Oracle défaut 10, optimum souvent en milliers |
| `batchsize` | Lignes par lot à l'**écriture** (option Spark) | Écriture JDBC |
| `pushDownPredicate`, `customSchema`, `sessionInitStatement` | Options Spark avancées | Voir la doc Apache Spark JDBC |

### Comment Spark découpe
Avec `lowerBound=1`, `upperBound=400000000`, `numPartitions=16`, le pas vaut ~25 000 000 ; Spark émet 16 requêtes du type :
```sql
SELECT ... WHERE order_id < 25000001 OR order_id IS NULL          -- 1re partition (inclut tout ce qui est sous la borne)
SELECT ... WHERE order_id >= 25000001 AND order_id < 50000001
...
SELECT ... WHERE order_id >= 375000001                             -- dernière partition (inclut tout ce qui dépasse)
```
- Colonne mal répartie (skew) → une partition énorme et des tâches vides : choisir une clé uniforme.
- `.repartition(64)` **après** `load()` ne change rien à la lecture mono-thread.
- `spark.sql.shuffle.partitions` ne concerne que les shuffles.

### Écrire vers une base (approfondissement)
```python
(df.repartition(8)                         # nb de partitions en mémoire = parallélisme d'écriture
   .write.format("jdbc")
   .option("url", url).option("dbtable", "public.orders_copy")
   .option("user", user).option("password", pwd)
   .mode("append")                          # défaut : crée la table et échoue si elle existe ; overwrite = remplace
   .save())
```
- Éviter un grand nombre de partitions sur un gros cluster : risque de saturer la base distante.

### Incrémental fait main (watermark)
```python
last = spark.sql("SELECT coalesce(max(updated_at), TIMESTAMP'1970-01-01') FROM main.bronze.erp_orders").first()[0]
inc = (spark.read.format("jdbc").option("url", url)
         .option("dbtable", f"(SELECT * FROM public.orders WHERE updated_at > '{last}') AS q")
         .option("user", user).option("password", pwd).load())
inc.createOrReplaceTempView("inc")
spark.sql("""MERGE INTO main.bronze.erp_orders t USING inc s ON t.order_id = s.order_id
             WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *""")
```
- C'est exactement ce que fait, de façon gérée, un **connecteur query-based** (colonne curseur). Les deletes ne sont pas vus.

### Réseau (approfondissement)
- Bonne pratique : **VPC/VNet peering** (ou Private Link) entre le compute et la base ; tester avec `nc -vz <host> <port>` depuis le cluster.

## Connexion JDBC Unity Catalog
```sql
-- 1. Driver JAR dans un volume (ou coordonnée Maven groupId:artifactId:version)
CREATE CONNECTION erp_jdbc TYPE JDBCENVIRONMENT (
  java_dependencies '["/Volumes/main/drivers/jars/postgresql-42.7.4.jar"]')
OPTIONS (
  url 'jdbc:postgresql://erp.example.com:5432/sales',
  user 'svc_ingest',
  password secret('erp', 'jdbc_password'),        -- peut référencer un secret UC
  externalOptionsAllowList 'dbtable,query,partitionColumn,lowerBound,upperBound,numPartitions');

-- 2. Droits des utilisateurs
GRANT USE CONNECTION ON CONNECTION erp_jdbc TO `data-engineers`;
GRANT READ VOLUME ON VOLUME main.drivers.jars TO `data-engineers`;

-- 3. Lecture en SQL (pushdown filtre/limit/offset/agrégat activé par défaut)
SELECT * FROM remote_query('erp_jdbc', query => 'SELECT * FROM public.orders WHERE status = ''OPEN''');
```
```python
df = (spark.read.format("jdbc")
        .option("databricks.connection", "erp_jdbc")      # obligatoire
        .option("query", "SELECT * FROM public.orders")   # dialecte SQL de la source
        .load())
```

| Point | Détail |
|---|---|
| Statut | **GA en DBR 19+** ; Public Preview de DBR 17.3 LTS à 18 |
| Compute | Serverless ; standard ou dedicated access mode DBR 17.3 LTS+ ; SQL warehouse **Pro ou Serverless** 2025.40+ |
| Type SQL | `JDBCENVIRONMENT` (affiché « JDBC » dans l'UI) |
| `externalOptionsAllowList` | Options que l'utilisateur peut passer ; défaut `dbtable,query,partitionColumn,lowerBound,upperBound,numPartitions` ; vide = seulement les options de la connexion ; `url`/`host` jamais modifiables |
| Privilèges | Créateur : `CREATE CONNECTION` sur le metastore (+ `CREATE`/`MANAGE` sur le volume du JAR) ; utilisateurs : **`USE CONNECTION`** + **`READ VOLUME`** ; en dedicated : owner ou manager de la connexion |
| Auth | Static credentials ou OAuth M2M ; pas de UC credentials ni service credentials |
| Écriture | Possible via Spark (append ou overwrite de tables entières), pas d'UPDATE/DELETE ligne à ligne — raison de préférer JDBC à Federation qui ne fait pas d'écriture |
| Limites | Mémoire driver JDBC 400 MiB (réduire `fetchSize`) ; options de la connexion non surchargeables ; non supporté dans Lakeflow pipelines ni foreign catalogs ; base cible et workspace pas dans le même VPC |

- Bénéfice clé : les utilisateurs **ne voient jamais** les identifiants et l'accès est **audité et gouverné** par UC.

## ODBC dans un notebook
L'objectif d'examen cite « *JDBC/ODBC or REST clients in notebooks* ». Côté Databricks, ODBC apparaît dans deux sens : depuis un notebook vers une base externe (client `pyodbc`), et depuis un outil externe vers Databricks (driver ODBC Databricks).

### Depuis un notebook vers une base externe
```python
# Prérequis : driver ODBC natif de la base installé sur le compute par un init script (compute classique)
import pyodbc
pwd = dbutils.secrets.get(scope="erp", key="odbc_password")
cn = pyodbc.connect("DRIVER={ODBC Driver 18 for SQL Server};SERVER=erp.example.com;DATABASE=sales;"
                    f"UID=svc_ingest;PWD={pwd};Encrypt=yes")
rows = cn.cursor().execute("SELECT order_id, amount FROM dbo.orders "
                           "WHERE order_date >= '2026-12-01'").fetchall()        # exécuté sur le driver
df = spark.createDataFrame([tuple(r) for r in rows], "order_id BIGINT, amount DECIMAL(10,2)")
df.write.mode("append").saveAsTable("main.bronze.erp_orders_odbc")
```
- **Deux couches à installer** : `%pip install pyodbc` n'installe que le module Python. Le **driver natif** de la base (ex. Microsoft `msodbcsql18`) s'installe par un **init script** de cluster ; sans lui, erreur du type `Can't open lib 'ODBC Driver 17 for SQL Server'`.
- **Compute standard access mode** : l'init script doit être dans l'**allowlist** (DBR 13.3 LTS+), avec le paquet `.deb` du driver déposé dans un volume (base de connaissances Databricks).
- **Serverless** : les init scripts de compute ne sont pas supportés, donc pas de driver ODBC natif. Utiliser une connexion JDBC UC ou un connecteur.
- `pyodbc` est une bibliothèque Python ordinaire : la requête s'exécute dans le **process du driver**, pas sur les executors. La lecture n'est **pas distribuée** et le résultat passe par la mémoire du driver avant `spark.createDataFrame`.
- Conséquence : ODBC est réservé aux **petits volumes** ou aux sources sans driver JDBC. Pour un gros volume, lecture JDBC Spark parallèle.

### Depuis un outil externe vers Databricks
- Le **driver ODBC Databricks** (et le driver JDBC Databricks) permet à un outil BI, ou à du code Python local avec `pyodbc`, de se connecter à un **SQL warehouse** ou à un cluster.
- Ce n'est pas de l'ingestion vers Databricks : c'est la consommation des tables par l'extérieur.

| Critère | JDBC Spark (`spark.read.format("jdbc")`) | ODBC (`pyodbc`) dans un notebook |
|---|---|---|
| Exécution | Executors, en parallèle avec les 4 options | Driver seul |
| Installation | Driver JDBC fourni ou JAR (volume, connexion UC) | Module Python + driver natif par init script |
| Serverless | Oui (connexion JDBC UC) | Non (pas d'init script) |
| Résultat | DataFrame Spark directement | Lignes Python à convertir en DataFrame |
| Usage | Ingestion de volume | Petits volumes, source sans driver JDBC |

## Client REST dans un notebook
```python
import json, time, datetime, requests

token = dbutils.secrets.get(scope="partner_api", key="token")
base  = "/Volumes/main/raw/landing/api_orders"
url   = "https://api.partner.example.com/v1/orders"
params, page = {"updated_since": dbutils.widgets.get("since"), "page_size": 500}, 0

while url:
    for attempt in range(5):                                   # retry avec backoff
        r = requests.get(url, headers={"Authorization": f"Bearer {token}"}, params=params, timeout=30)
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(2 ** attempt); continue
        r.raise_for_status(); break
    body = r.json()
    ts = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%S")
    dbutils.fs.put(f"{base}/{ts}_p{page:05d}.json",
                   "\n".join(json.dumps(x) for x in body["data"]), overwrite=True)   # JSON lines brut
    url, params, page = body.get("next"), None, page + 1        # pagination par lien "next"
```
```python
# Étape suivante (même job, tâche suivante) : ingestion incrémentale du brut
(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "json")
   .option("cloudFiles.schemaLocation", "/Volumes/main/meta/al/api_orders")
   .load("/Volumes/main/raw/landing/api_orders")
 .writeStream.option("checkpointLocation", "/Volumes/main/meta/al/api_orders")
   .trigger(availableNow=True).toTable("main.bronze.api_orders"))
```
- **Pourquoi passer par un volume** : copie brute **immuable et rejouable**, auditable, gouvernée par UC ; Auto Loader apporte l'exactly-once et l'évolution du schéma.
- Petits volumes : `spark.createDataFrame(rows)` puis `saveAsTable` directement (moins rejouable).
- Ne jamais écrire dans le disque local du driver (`/tmp`) : éphémère et non gouverné.
- Penser : pagination (lien `next`, curseur, offset), rate limits (HTTP 429), idempotence (nom de fichier déterministe), paramètre de fenêtre (`since`) passé par le job.
- Serverless / Free Edition : l'accès Internet sortant peut être restreint (politiques réseau serverless).

## Secrets
```python
pwd = dbutils.secrets.get(scope="erp", key="jdbc_password")
print(pwd)                        # affiche [REDACTED]
dbutils.secrets.list("erp")       # clés (pas les valeurs)
dbutils.secrets.listScopes()
```
```sql
SELECT secret('erp', 'jdbc_password');     -- fonction SQL ; résultat masqué [REDACTED] quand c'est possible
```
```bash
databricks secrets create-scope erp
databricks secrets put-secret --json '{"scope": "erp", "key": "jdbc_password", "string_value": "..."}'
databricks secrets put-acl erp data-engineers READ
```

| Point | Détail |
|---|---|
| Workspace secret scopes | Collections nommées dans un workspace, permissions **au niveau du scope** (pas par secret) ; nom ≤ 128 caractères |
| ACL de scope | `MANAGE` (lire, écrire, gérer les droits), `WRITE`, `READ` |
| Rédaction | Valeurs affichées remplacées par `[REDACTED]` ; ne s'applique qu'aux **valeurs littérales** (une transformation de la chaîne peut la révéler) |
| Secrets Unity Catalog | Securables `catalog.schema.secret`, partagés entre workspaces ; Databricks-managed ou AWS Secrets Manager ; `dbutils.secrets` sur serverless env v4+ ou DBR 17.3 LTS+ |
| Dans une connexion UC | Avec un secret UC, l'utilisateur a seulement besoin de `USE CONNECTION` |
| Spark config / variables d'env | Référence `{{secrets/<scope>/<key>}}` (workspace scopes) |
| API / CLI | Les valeurs renvoyées **ne sont pas** masquées |

## Orchestration avec Lakeflow Jobs

| Élément | Usage pour l'ingestion |
|---|---|
| Tâche **notebook** (ou Python script, SQL, pipeline) | Le code JDBC / REST ; tâche suivante = Auto Loader ou pipeline |
| **Planning** (cron Quartz, fuseau) | Ingestion horaire/quotidienne |
| Trigger **file arrival** | Lancer l'ingestion quand un fichier arrive dans un volume / une external location |
| Trigger **table update** | Lancer l'aval quand la table bronze change |
| **Retries** (nombre, intervalle) | Absorbe les erreurs transitoires et l'arrêt `addNewColumns` d'Auto Loader |
| **Paramètres** de job / widgets | `since`, environnement ; lus par `dbutils.widgets.get` |
| Timeout, notifications (email, webhooks) | SLA et alerting |
| Compute | Serverless jobs (`availableNow` obligatoire pour les streams) ou job compute classique |

## Tableaux de comparaison / de décision

| Situation | Choix |
|---|---|
| Base relationnelle, toutes les modifications, quasi temps réel | Connecteur managé CDC |
| Base relationnelle, sync planifiée, colonne `updated_at` | Connecteur query-based |
| Requêter la base sans copier | Lakehouse Federation |
| Lecture ponctuelle ou écriture vers la base, gouvernée | Connexion JDBC UC (`databricks.connection`, `remote_query`) |
| Driver exotique, compute classique, pas de connexion UC | JDBC Spark + secrets |
| Petite source sans driver JDBC, compute classique | `pyodbc` + driver ODBC natif (init script), lecture sur le driver |
| API HTTP sans connecteur | Notebook REST → volume → Auto Loader, planifié par Lakeflow Jobs |
| BI externe vers Databricks | Drivers JDBC/ODBC Databricks vers un SQL warehouse |

| Symptôme | Correctif |
|---|---|
| Une seule tâche JDBC pendant des heures | `partitionColumn` + `lowerBound` + `upperBound` + `numPartitions` |
| Beaucoup d'allers-retours réseau, Oracle lent | Augmenter `fetchsize` |
| OOM côté driver JDBC (connexion UC) | Réduire `fetchSize` (limite 400 MiB) |
| Base source saturée | Réduire `numPartitions` |
| Partitions déséquilibrées | Choisir une colonne uniformément répartie |

## Pièges d'examen
- Croire que `fetchsize` parallélise, ou que `lowerBound` / `upperBound` filtrent les lignes.
- Fournir seulement `numPartitions` : sans `partitionColumn` et les bornes, la lecture reste mono-thread.
- Faire `.repartition()` après la lecture pour accélérer la lecture.
- Combiner `query` et `partitionColumn`.
- Mettre un mot de passe ou un token en clair dans le notebook.
- Croire qu'avec une connexion JDBC UC il faut repasser url/user/password : la connexion les porte, `USE CONNECTION` suffit (+ `READ VOLUME` pour le driver).
- Choisir JDBC brut alors que la source a un connecteur managé ou est supportée par Federation.
- Écrire les réponses REST dans `/tmp` du driver ou dans une table en overwrite (perte du brut).
- Confondre Lakehouse Federation (lecture sur place) et ingestion.
- Croire qu'ODBC dans un notebook est distribué : `pyodbc` tourne sur le driver.
- Croire que `%pip install pyodbc` suffit : le driver ODBC natif s'installe par init script, impossible en serverless.

## Questions flash
1. Quelles options pour paralléliser une lecture JDBC ?
<details><summary>Réponse</summary>

`partitionColumn`, `lowerBound`, `upperBound`, `numPartitions`, toutes les quatre.
</details>

2. Les bornes filtrent-elles les lignes ?
<details><summary>Réponse</summary>

Non : elles calculent le pas ; les lignes hors bornes vont dans la première ou la dernière partition.
</details>

3. Quel seuil de `numPartitions` la doc invite-t-elle à surveiller ?
<details><summary>Réponse</summary>

50 (« *Be wary of setting this value above 50* »).
</details>

4. À quoi sert `fetchsize`, et quel défaut Oracle ?
<details><summary>Réponse</summary>

Nombre de lignes par aller-retour réseau ; Oracle : 10.
</details>

5. Type SQL d'une connexion JDBC UC et option Spark pour l'utiliser ?
<details><summary>Réponse</summary>

`TYPE JDBCENVIRONMENT` ; `option("databricks.connection", "<nom>")` (ou `remote_query` en SQL).
</details>

6. Quels droits pour un utilisateur de la connexion JDBC UC ?
<details><summary>Réponse</summary>

`USE CONNECTION` sur la connexion et `READ VOLUME` sur le volume du driver.
</details>

7. Pourquoi écrire le JSON d'une API dans un volume plutôt que directement en table ?
<details><summary>Réponse</summary>

Copie brute immuable, rejouable et gouvernée ; Auto Loader l'ingère ensuite en exactly-once avec évolution du schéma.
</details>

8. Que renvoie `print(dbutils.secrets.get(...))` ?
<details><summary>Réponse</summary>

`[REDACTED]`.
</details>

9. Quel trigger de job lance l'ingestion à l'arrivée d'un fichier ?
<details><summary>Réponse</summary>

Le trigger *file arrival*.
</details>

10. Quelle alternative la doc recommande-t-elle au JDBC brut ?
<details><summary>Réponse</summary>

Lakehouse Federation si la base est supportée (et, pour l'ingestion gouvernée, les connecteurs managés CDC ou query-based).
</details>

11. Pourquoi une lecture `pyodbc` dans un notebook ne passe-t-elle pas à l'échelle ?
<details><summary>Réponse</summary>

`pyodbc` s'exécute dans le process du driver : aucune lecture parallèle sur les executors. Pour du volume, il faut JDBC Spark avec les 4 options de partitionnement.
</details>

## Sources
- https://docs.databricks.com/aws/en/connect/external-systems/jdbc — options JDBC, mono-thread, `numPartitions` > 50, `fetchSize`, pushdown, écriture, secrets, VPC peering
- https://docs.databricks.com/aws/en/connect/jdbc-connection — connexion JDBC UC : `JDBCENVIRONMENT`, `externalOptionsAllowList`, privilèges, `remote_query`, compute, limites
- https://docs.databricks.com/aws/en/security/secrets/ — types de stockage de secrets, secrets UC, connexions
- https://docs.databricks.com/aws/en/security/secrets/workspace-secret-scopes — `dbutils.secrets.get`, `[REDACTED]`, ACL, CLI
- https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/query-based-overview — équivalent managé du watermark JDBC
- https://docs.databricks.com/aws/en/ingestion/file-upload/upload-to-volume — volumes comme zone d'atterrissage
- https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/production — Auto Loader planifié en job, `availableNow`
- https://docs.databricks.com/aws/en/dev-tools/pyodbc — `pyodbc` avec le driver ODBC Databricks (outil externe vers un SQL warehouse ou un cluster)
- https://kb.databricks.com/clusters/microsoft-odbc-driver-fails-to-install-on-a-shared-cluster — driver ODBC Microsoft par init script, allowlist en standard access mode, DBR 13.3 LTS+, `.deb` dans un volume
- https://kb.databricks.com/libraries/install-pyodbc-on-cluster.html — installation de `pyodbc` sur un cluster (dépendances `unixodbc-dev`)
- https://docs.databricks.com/aws/en/compute/serverless/limitations — init scripts de compute non supportés en serverless
