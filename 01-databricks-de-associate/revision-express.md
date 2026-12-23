# Révision express J-1 — Databricks Certified Data Engineer Associate

> Une page à relire la veille. Le détail est dans la [fiche de synthèse](fiche-synthese.md) et les topics.

## L'examen en 3 lignes

- **45 QCM notés** (+ jusqu'à 10 non notés, non identifiés) en **90 min**, soit 2 min par question. Score de réussite non publié. Aucun document.
- Pondération : Plateforme 6 % · Ingestion 21 % · Transformation 22 % · Lakeflow Jobs 16 % · CI/CD 10 % · Troubleshooting 10 % · Gouvernance 15 %.
- Soit ≈ 3 / 9 / 10 / 7 / 5 / 4 / 7 questions : Ingestion + Transformation = presque la moitié de l'examen.

## Les principes (un par topic)

| Topic | Le principe en une phrase | La question à se poser |
|---|---|---|
| [01 — Plateforme (6 %)](topics/01-platform.md) | Les données restent dans ton stockage en Delta, Unity Catalog les gouverne, et tu loues le compute adapté à chaque usage. | Faut-il ce que le serverless refuse (R, RDD/`sparkContext`, init script, type d'instance, Spark Submit, réseau privé non configuré) ? Non → serverless (SQL warehouse si SQL). Oui → classique. Table : managée sauf raison explicite. |
| [02 — Ingestion (21 %)](topics/02-ingestion-loading.md) | Ingérer, c'est copier une source dans des tables Delta UC en ne traitant que le nouveau, avec l'outil le plus managé qui couvre la source. | D'où viennent les données (fichiers, SaaS, base, bus, API) et combien ? Quelle est la couche la plus managée qui couvre ce cas ? |
| [03 — Transformation (22 %)](topics/03-transformation-modeling.md) | Silver = typer, nettoyer et dédoublonner par clé (`row_number`) ; gold = choisir quand le calcul a lieu (view, MV, ST ou table) ; toujours vérifier la sémantique par défaut de l'opération. | Quelle est la sémantique par défaut (position ou nom, ALL ou DISTINCT, base 0 ou 1, NULL ignoré ou non) et quand le calcul a-t-il lieu ? |
| [04 — Lakeflow Jobs (16 %)](topics/04-lakeflow-jobs.md) | Un job est un DAG de tâches : la tâche dit quoi exécuter et où, le DAG dans quel ordre, le trigger quand démarrer. | Qu'est-ce qui fait partir le traitement : l'heure, l'arrivée de la donnée ou l'issue de la tâche d'avant ? En cas de souci : relancer, prévenir ou arrêter ? |
| [05 — CI/CD (10 %)](topics/05-cicd.md) | Le code vit dans Git ; un bundle YAML décrit jobs et pipelines ; le CLI redéploie le même commit vers chaque environnement. | Versionne-t-on du code (Git folder), décrit-on et déploie-t-on des ressources (bundle), ou automatise-t-on sans humain (CLI + service principal) ? |
| [06 — Troubleshooting (10 %)](topics/06-troubleshooting-optimization.md) | Comparer à la baseline, ouvrir le bon outil, trouver la première cause, puis corriger données, code ou config plutôt qu'ajouter des workers. | Quel outil montre ce symptôme, et le correctif agit-il sur la cause (données, code, config) ou seulement sur la taille du cluster ? |
| [07 — Gouvernance (15 %)](topics/07-governance-security.md) | Unity Catalog range chaque donnée sous `catalog.schema.objet` ; les GRANT sont additifs et hérités vers le bas, il n'existe pas de DENY : ce qui n'est pas accordé est refusé ; filtres et masques réduisent ensuite ce qu'on voit. | Parle-t-on de fichiers (managée ou externe), d'accès à un objet (quel GRANT, à quel niveau), de lignes ou valeurs à cacher (filtre, masque) ou d'échelle par tags (ABAC) ? |

## Les 20 chiffres clés

| Chiffre | Ce que c'est |
|---|---|
| 3 | Niveaux du namespace `catalog.schema.objet` |
| 1 | Metastore UC par région et par compte |
| 7 jours | `delta.deletedFileRetentionDuration` : seuil de `VACUUM`, au-delà plus de time travel |
| 7 jours | `UNDROP` d'une table managée supprimée (réglable : 0 h ou 7 à 30 j) |
| 14 jours | Fenêtre du rollback `UNSET MANAGED` après un `SET MANAGED` |
| Milliers / millions | De fichiers : `COPY INTO` / Auto Loader |
| 1 000 | Fichiers max dans `FILES = (...)` de `COPY INTO` |
| 200 / `auto` | `spark.sql.shuffle.partitions` par défaut : classique / serverless |
| 10 Mo / 30 Mo | `autoBroadcastJoinThreshold` décidé au plan (`-1` désactive) / seuil de broadcast de l'AQE à l'exécution |
| 5 et 8 | Statistiques de `describe()` (5) et de `summary()` (8, avec 25/50/75 %) |
| Base 0 / base 1 | `[0]`, `getItem`, `posexplode`, `col:chemin[0]` / `element_at`, `substring`, `slice`, `split_part` |
| 0 / -1 | `max_retries` : défaut (pas de retry) / infini |
| 0 | `timeout_seconds` par défaut = aucun timeout |
| 1 / 100 | `concurrency` d'un For each : défaut / max API |
| ≥ 60 s | *Minimum time between triggers* et *Wait after last change* |
| 60 jours / 395 jours | Historique des runs dans l'UI (matrix view) / rétention des tables `system.lakeflow.*` |
| 5 | Niveaux de priorité d'une variable de bundle : `--var` > `BUNDLE_VAR_` > `variable-overrides.json` > target > `default` |
| Max ≫ Médiane (1,5 × P75) | Skew dans les Summary Metrics d'un stage : règle d'examen (seuil de la doc) |
| 4 clés | Maximum de clés de liquid clustering |
| DBR 16.4+ | ABAC sur compute standard ou dedicated (sinon serverless) |

## Les 10 pièges majeurs

1. **Piège** : une option propose `DENY` sur une table UC → **Réponse** : fausse ; ne pas accorder, `REVOKE` au bon niveau (un `REVOKE` sur la table ne retire pas un droit hérité du schema), row filter ou column mask.
2. **Piège** : `SELECT` accordé sur la table suffit pour lire → **Réponse** : il faut aussi `USE CATALOG` + `USE SCHEMA` ; « tables futures » → GRANT au niveau schema, à un groupe.
3. **Piège** : l'AQE ou plus de workers corrigent une tâche skewée → **Réponse** : AQE = skew des jointures seulement ; pour un `groupBy`, *salting* ; ajouter des machines ne raccourcit pas la tâche géante.
4. **Piège** : un run *Timed Out* se règle avec l'auto-termination du cluster → **Réponse** : augmenter le **timeout de la tâche** (avec de la marge), ou optimiser.
5. **Piège** : fichiers à intervalles imprévisibles → cron toutes les 5 min → **Réponse** : **file arrival trigger** (pas de run à vide) ; tables UC amont → table update (Any / All).
6. **Piège** : le PySpark `union` dédoublonne comme le SQL `UNION` → **Réponse** : non (= `UNION ALL`) et il aligne **par position** ; `unionByName` si l'ordre des colonnes diffère.
7. **Piège** : `COPY INTO` recharge un fichier déjà chargé ou modifié → **Réponse** : il est idempotent et l'ignore ; `COPY_OPTIONS ('force' = 'true')` pour recharger.
8. **Piège** : `dropDuplicates` ou `DISTINCT` pour garder la dernière version par clé → **Réponse** : `row_number()` sur une fenêtre triée + `rn = 1` (ou `QUALIFY`).
9. **Piège** : streaming table pour un agrégat qui doit refléter des updates/deletes, ou view pour un agrégat lourd → **Réponse** : **materialized view** (ST = append-only, view = recalcul à chaque lecture).
10. **Piège** : Auto Loader (`addNewColumns`) s'arrête sur une nouvelle colonne = panne → **Réponse** : c'est voulu ; le stream repart avec le nouveau schéma, dans un job avec retries.

## Les noms qui ont changé

Un ancien nom dans une option ne la rend pas fausse. Table complète : [Retraits et renommages](fiche-synthese.md#3-retraits-et-renommages).

- Delta Live Tables (DLT) → **Lakeflow Declarative Pipelines** (nom du guide d'examen)
- `APPLY CHANGES INTO` → **AUTO CDC**
- Workflows / Jobs → **Lakeflow Jobs**
- Databricks Asset Bundles (DABs) → **Declarative Automation Bundles**
- Repos → **Databricks Git folders**
- SQL endpoint → **SQL warehouse**
- Access modes Shared / Single user → **Standard** / **Dedicated**
- `trigger(once=True)` → `trigger(availableNow=True)`

## Réflexes du jour J

- Premier passage rapide en marquant les questions douteuses, puis un second passage : 2 min par question.
- Lis la **contrainte** avant les réponses : coût minimal ? minimum de code ? latence ? gouvernance ?
- Choisis l'outil **le plus managé** qui couvre le cas (connecteur managé, serverless, file events, ABAC).
- Élimine les vieux patterns : DBFS, copie manuelle, CSV versionné à la main, cluster all-purpose pour un job planifié.
- Face à un problème de performance, cherche la cause (skew, spill, `collect()`) avant d'ajouter des workers.
