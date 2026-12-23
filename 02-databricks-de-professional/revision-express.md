# Révision express J-1 — Databricks Certified Data Engineer Professional

> Une page à relire la veille. Le détail est dans la [fiche de synthèse](fiche-synthese.md) et les topics.

## L'examen en 3 lignes

- **60 QCM notés** (+ questions non notées) en **120 min**, soit 2 min par question. **Anglais uniquement**, en ligne surveillé ou en centre (Kryterion / Webassessor), 200 USD par tentative.
- Score de réussite **non publié** : vise ≥ 80 % à l'[examen blanc](examen-blanc.md). Programme du guide du **9 oct. 2026** (9 sections).
- Poids : S1 Code **23 %** · S2 Ingestion 12 % · S3 Manipulation 12 % · S4 Monitoring 10 % · S5 Coût & perf **15 %** · S6 Sécurité 8 % · S7 Gouvernance 5 % · S8 Debug & déploiement 10 % · S9 Modélisation 5 %.

## Les principes (un par topic)

| Topic | Le principe en une phrase | La question à se poser |
|---|---|---|
| [01 — Code Python & SQL](topics/01-code-python-sql.md) (23 %) | La réponse la plus gérée gagne : natif > UDF, pipeline déclaratif > Structured Streaming, environnement serverless > libraries/init scripts, bundle > copie manuelle ; on ne prend la main que si l'énoncé l'exige. | « Qu'est-ce que la plateforme peut gérer à ma place ? » La réponse la plus gérée et la moins codée gagne, sauf contrôle explicite exigé. |
| [02 — Ingestion & Acquisition](topics/02-ingestion-acquisition.md) (12 %) | Chaque outil répond à un verbe (regarder sur place, copier en continu, donner à lire, calculer ensemble) ; la source et la contrainte choisissent le verbe. | « Faut-il copier la donnée, et qui a le droit de la voir ? » Puis : fichiers, bus, base ou autre Databricks ? |
| [03 — Data Manipulation](topics/03-data-manipulation.md) (12 %) | La réponse correcte rend explicite ce que le défaut cache : cadre `ROWS`, `NOT EXISTS`, `grouping()`, `cast`, `try_*` / `failOnError => false`, quarantaine, streaming table pour l'inférence par ligne. | « Quelles lignes entrent dans le calcul, et que devient la ligne qui pose problème ? » |
| [04 — Monitoring & Alerting](topics/04-monitoring-alerting.md) (10 %) | Surveiller, c'est requêter en SQL des données gouvernées (tables système, event log) ; être prévenu, c'est une alerte ou une notification native, jamais du polling. | « Historique (tables système), instant présent (API, UI) ou être prévenu (alerte, health rule) ? » La donnée est-elle gouvernée et requêtable ? |
| [05 — Cost & Performance](topics/05-cost-performance.md) (15 %) | Payer moins, c'est lire moins, réécrire moins et éteindre plus tôt ; sur les tables managées, Databricks fait la maintenance, toi tu choisis la technique. | Qu'est-ce qui coûte : lire trop, réécrire trop, une mauvaise jointure, du compute allumé pour rien ? Puis la réponse la plus automatique. |
| [06 — Security & Compliance](topics/06-security-compliance.md) (8 %) | Accès : des groupes et le strict nécessaire ; à l'échelle : governed tags + ABAC ; conformité : savoir si la donnée est cachée (masque), pseudonymisée, anonymisée ou effacée (`DELETE` → `REORG ... APPLY (PURGE)` → `VACUUM`). | « Qui s'exécute vraiment, combien de tables sont concernées, et la donnée est-elle cachée, transformée ou effacée ? » |
| [07 — Data Governance](topics/07-governance.md) (5 %) | Unity Catalog gouverne avec deux leviers : des métadonnées (commentaires, tags) pour trouver les données, et des droits qui descendent la hiérarchie. | « Décrire, classer ou contrôler ? Et à quel niveau est posé ce droit ou ce tag, que reçoivent les enfants ? » |
| [08 — Debugging & Deploying](topics/08-debugging-deploying.md) (10 %) | Diagnostiquer avec l'outil adapté au compute et à la période, réparer seulement ce qui a cassé, déployer jobs et code par un bundle. | Un run ou des mois ? Classique ou serverless ? Qui exécute (`run_as`) ? Livrer du code seul, ou aussi les jobs ? |
| [09 — Data Modeling](topics/09-data-modeling.md) (5 %) | Ranger chaque table selon son accès (clustering ; partition seulement au grain grossier sur une très grosse table) et la compacter, puis servir l'analyse par une étoile gold, des materialized views pour le pré-calcul et des metric views pour définir chaque métrique une seule fois. | « Aller plus vite (layout, MV) ou avoir le même chiffre partout (metric view) ? Et la table dépasse-t-elle vraiment 1 To ? » |

## Les 20 chiffres clés

| Chiffre | Ce que c'est |
|---|---|
| < 1 To / 1 à 100 To / ≥ 100 To | Pas de partition / liquid clustering / partition envisageable ; ≥ 1 Go par partition |
| 4 | Clés de liquid clustering au maximum |
| 32 | Premières colonnes avec stats de data skipping par défaut |
| 7 jours | `delta.deletedFileRetentionDuration` : fenêtre avant `VACUUM`, et fenêtre d'`UNDROP` |
| 10 Mo / 30 Mo | Seuil broadcast statique Spark / seuil AQE à l'exécution |
| 5 × médiane et > 256 Mo | Partition skewée pour l'AQE (les deux conditions) |
| DBR 15.4 LTS | Liquid GA ; `CLUSTER BY AUTO` (exige aussi table UC managée + Predictive Optimization) |
| < 1 min / 4 à 6 min | Démarrage serverless performance optimized / standard (même prix par DBU, moins de DBU en standard) |
| 16 → 32 Go | Mémoire REPL du notebook serverless, Standard → High memory (pas celle des exécuteurs) |
| 1 | `concurrency` d'un For each et `max_concurrent_runs` d'un job, par défaut |
| 0 | `max_retries` et `timeout_seconds` par défaut (0 = pas de timeout) |
| 25 (10) | Tables max d'un table update trigger (au-delà de 10 : file events requis) |
| 1 000 | `maxFilesPerTrigger` par défaut (source Delta et Auto Loader) |
| 10 | Collaborateurs max d'une clean room, créateur inclus |
| 1 an, 2 tokens | Durée max d'un token D2O ; tokens actifs pendant une rotation |
| 12 h / 1 h | Latence de `billing.usage` / de `lakeflow.*`, `query.history`, `compute.*` |
| 60 jours | Historique des runs dans l'UI et l'API ; event log du compute |
| 395 jours | Rétention par défaut des tables système (`lakeflow.*`, lineage…) |
| 2 | Tâches minimum pour un repair (sinon Run now) ; à la 2e réparation, `latest_repair_id` obligatoire |
| ~24 h | Scan incrémental d'une nouvelle table par la data classification |

## Les 10 pièges majeurs

1. **Piège** : streaming table pour un agrégat qui doit refléter des corrections passées → **Réponse** : materialized view (incrémentale seulement en serverless).
2. **Piège** : `foreachBatch` exactly-once par défaut → **Réponse** : at-least-once ; `MERGE` par clé ou `txnAppId` / `txnVersion`.
3. **Piège** : `DELETE` (ou `VACUUM` à 0 h) suffit pour purger → **Réponse** : `DELETE` → `REORG … APPLY (PURGE)` si deletion vectors → `VACUUM` après la rétention.
4. **Piège** : `ZORDER` ou partitionnement par réflexe → **Réponse** : liquid clustering ; on ne partitionne pas sous 1 To ni sur une colonne à forte cardinalité.
5. **Piège** : `ALTER TABLE … CLUSTER BY` réorganise l'historique → **Réponse** : seulement les nouvelles écritures ; `OPTIMIZE … FULL` pour tout reclusteriser.
6. **Piège** : `SET MASK` table par table (ou tag libre) pour des centaines de tables → **Réponse** : governed tag + politique ABAC, tables futures comprises.
7. **Piège** : `REVOKE` sur une table (ou `DENY`) alors que le grant est au niveau schéma → **Réponse** : droit hérité, pas de DENY ; restructurer les grants.
8. **Piège** : l'AQE corrige tout skew → **Réponse** : pas celui d'un `groupBy` ni d'un `FULL OUTER JOIN` ; clé chaude à part ou salting.
9. **Piège** : Spark UI pour diagnostiquer un job serverless → **Réponse** : elle n'existe pas ; query profile et `system.query.history`.
10. **Piège** : alerte ou health rule qui « arrête » le run → **Réponse** : elles préviennent sans tuer (seul le timeout coupe) ; tâche d'alerte = If/else.

## Les noms qui ont changé

- DLT (Delta Live Tables) → **Lakeflow Spark Declarative Pipelines** (« Lakeflow Pipelines »)
- `APPLY CHANGES INTO` / `dlt.apply_changes` → **AUTO CDC** / `dp.create_auto_cdc_flow` (même signature)
- Databricks Asset Bundles (DABs) → **Declarative Automation Bundles**
- Delta Sharing → **OpenSharing** (renommé en juin 2026)
- Repos → **Git folders**
- `ignoreChanges` → déprécié : **`skipChangeCommits`** ou **CDF**
- Delta cache (DBIO cache) → **Disk cache** ; `CACHE SELECT` ignoré depuis DBR 14.2
- « Lakehouse alerts » (libellé du guide) → **Alertes Databricks SQL**

## Réflexes du jour J

- Lis d'abord la **question** (la dernière phrase), puis le scénario : ils sont longs et en anglais.
- Repère la contrainte : *minimal code*, *lowest cost*, *exactly-once*, *governed*, *at scale*, *without rewriting*.
- Élimine les réponses justes en 2024 : ZORDER, DLT, `APPLY CHANGES`, DBFS, partitionnement par défaut.
- Élimine le manuel et le non gouverné : polling, export, log téléchargé, masque posé table par table. La réponse la plus gérée gagne.
- 2 min par question : marque les douteuses et reviens-y à la fin.
