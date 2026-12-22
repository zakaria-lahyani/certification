# Leviers de coût : serverless, compute, warehouses — Databricks DE Professional
> Fiche détaillée du sujet « Couts » de la mind map de [05 — Cost & Performance Optimization](../05-cost-performance.md). Section(s) du guide officiel : **Section 5 — Cost & Performance Optimization** (coût des charges : objectifs 1 et 2) ; recoupe la **Section 1** (choisir le compute : serverless, *performance mode*) et la **Section 4** (tables système billing pour l'analyse des coûts).

Angle de cette fiche : **réduire la facture à résultat égal**. Le choix du compute pour un code donné est dans [../01-code-python-sql/07-compute.md](../01-code-python-sql/07-compute.md) ; l'analyse des coûts par requêtes SQL sur `system.billing.*` est dans [../04-monitoring-alerting/01-tables-systeme.md](../04-monitoring-alerting/01-tables-systeme.md).

## L'essentiel en 5 lignes
- Principe : on paie le compute **allumé** et les données **lues** ; éteindre ce qui attend, lire moins, prendre le compute le moins cher.
- **Serverless jobs et pipelines** : mode **standard** = moins de DBU, démarrage 4 à 6 min ; **performance optimized** (défaut) = démarrage < 1 min.
- Compute classique : **job compute** en production, **auto-termination** sur l'interactif, workers **spot** avec driver on-demand, **pools**, **compute policies**.
- **SQL warehouse** : **taille** = vitesse d'une requête (spill → plus grand) ; **max clusters** = concurrence (file d'attente → plus de clusters).
- Mesurer : `system.billing.usage` (DBU) joint à `system.billing.list_prices` avec `pricing.default` pour un coût au prix catalogue.

## Serverless : mode standard ou performance optimized

### Les deux modes

| | **Performance optimized** | **Standard** |
|---|---|---|
| Démarrage | En général **< 1 min** | En général **4 à 6 min** (pas un maximum) |
| DBU consommés | Plus | **Moins** pour la même charge |
| SKU / prix par DBU | Identiques | Identiques |
| Runtime, résultats | Identiques | Identiques |
| Pour | SLA serré, interactivité, dev | Batch planifié tolérant à la latence |

- Champ de configuration : `performance_target: STANDARD | PERFORMANCE_OPTIMIZED` (jobs, pipelines, bundles, API).
- Défaut : **performance optimized** pour les jobs et pipelines serverless, quelle que soit l'interface (UI, API, bundles, Terraform, SDK). Exceptions : les **refreshs planifiés** de materialized views et streaming tables sont en **standard** par défaut. Jusqu'en septembre 2025, les jobs créés dans l'UI étaient en standard par défaut (les anciens gardent leur mode).
- Pipelines : update déclenché à la main = performance optimized ; pipeline planifié = mode du job qui le lance ; pipeline en mode **continu intégré** = toujours performance optimized (pour du standard : job continu avec le réglage désactivé).
- Ne s'applique pas : notebooks serverless **interactifs**, tâches sur compute classique, SQL warehouses, AI Runtime. Sans rapport avec le *standard access mode* du compute classique.

### Configurer le mode : bundles, CLI, UI (approfondissement)
```yaml
# databricks.yml (Declarative Automation Bundles, CLI 0.241.0+)
resources:
  jobs:
    nightly_etl:
      name: nightly_etl
      performance_target: STANDARD
      tasks:
        - task_key: main
          notebook_task: { notebook_path: ../src/etl.py }
targets:
  dev:
    resources:
      jobs:
        nightly_etl:
          performance_target: PERFORMANCE_OPTIMIZED
```
```bash
databricks jobs update --json '{"job_id": 123, "new_settings": {"performance_target": "STANDARD"}}'
databricks jobs run-now 123 --performance-target STANDARD      # pour un run
```
- UI : job → *Job details* → décocher **Performance optimized** ; pour un pipeline, à la création du schedule.
- Lecture : `effective_performance_target` dans la réponse *Get a single job run* ; `product_features.performance_target` dans `system.billing.usage`.
- Un déploiement bundle ou Terraform **écrase** les changements faits dans l'UI.

### Autres leviers serverless
- Autoscaling et Photon **automatiques** sur les jobs serverless ; pas de cluster à dimensionner.
- `trigger(availableNow=True)` au lieu d'un stream permanent quand la fraîcheur requise est de quelques heures.
- **Serverless usage policies** pour taguer l'usage serverless (les tags de notebook ne sont pas supportés) ; à rattacher manuellement aux jobs existants.
- Pas de timeout d'exécution par défaut sur les jobs serverless ; durée max d'un compute serverless : **7 jours** → fixer des timeouts.
- Les opérations de PO sont facturées sur le **SKU serverless jobs** (estimation dans `usage_quantity`, unité `ESTIMATED_DBU`).

## Compute classique : job compute, auto-termination, spot

### Job compute vs all-purpose

| | All-purpose | **Job compute** |
|---|---|---|
| Usage | Développement interactif, notebooks partagés | Runs de production |
| Prix | Plus cher en DBU | **Nettement moins cher** pour les charges non interactives |
| Cycle de vie | Démarré/arrêté à la main ou par auto-termination | Créé pour le run, détruit à la fin |
| Partage | Plusieurs utilisateurs | Les tâches d'un même job peuvent **partager** un job cluster (un seul démarrage) |

- Faire tourner un job de production sur un cluster all-purpose : erreur de coût classique.

### Auto-termination
- À configurer sur **tout** compute interactif : arrêt après N minutes d'inactivité, entre **10 et 43 200 min** (30 jours).
- `0` (ou case décochée) désactive l'auto-termination ; par l'API, un cluster sans `autotermination_minutes` ne s'arrête jamais seul.
- Pour un usage aux heures de bureau : redémarrage planifié avant l'arrivée des utilisateurs.
- Un job cluster se termine avec le run : pas d'auto-termination à régler.

### Spot, fleet, pools et policies

| Levier | Règle | Effet |
|---|---|---|
| **Spot** | Workers en spot, **driver on-demand** (la 1re instance est toujours on-demand) | Gros rabais, risque d'éviction ; pour les charges tolérantes |
| **Fleet** instances | Databricks choisit le type le moins cher/disponible d'une famille | Prix et disponibilité |
| **Pools** | Instances inactives prêtes à l'emploi | Démarrage et scaling plus rapides ; **pas de DBU** sur les instances inactives (le cloud facture quand même) ; capacité max du pool ≥ taille max du compute |
| **Autoscaling** | Min/max workers ; *optimized autoscaling* sur Premium | Moins cher qu'un cluster statique ; pour le streaming, préférer Lakeflow pipelines avec *enhanced autoscaling* |
| **Compute policies** | Imposer auto-termination, autoscaling, types de VM, stratégie spot, tags | Gouvernance des coûts ; *Personal Compute* donné à tous par défaut |
| **Tags** | `Business Unit`, `Project`, `Environment` sur clusters, warehouses, pools | Attribution des coûts (s'appliquent à l'usage **futur**) |
| Runtime à jour | Dernière LTS | Gains de performance = moins de compute |
| Graviton (AWS) | Instances ARM récentes | Meilleur prix/performance |
| GPU | Seulement pour des bibliothèques accélérées GPU | Sinon gaspillage |

```json
{
  "spark_version": "17.3.x-scala2.13",
  "autoscale": {"min_workers": 2, "max_workers": 8},
  "aws_attributes": {"availability": "SPOT_WITH_FALLBACK", "first_on_demand": 1},
  "autotermination_minutes": 30,
  "runtime_engine": "PHOTON",
  "custom_tags": {"Project": "sales-etl", "Environment": "prod"}
}
```
- Clusters API, champs propres à AWS : `aws_attributes.availability` = `SPOT`, `ON_DEMAND` ou `SPOT_WITH_FALLBACK` (défaut) ; les `first_on_demand` premiers nœuds sont on-demand, dont le driver.

## SQL warehouses : taille ou nombre de clusters

### Réglages et valeurs par défaut

| Réglage | Valeur / règle |
|---|---|
| Type | **Serverless** par défaut si activé : démarrage en secondes, scale-down plus rapide, pas de coût à l'arrêt, *Intelligent Workload Management* |
| Taille | 2X-Small (1 worker) … 4X-Large (256) ; 5X-Large en Preview ; défaut **X-Large** |
| Auto stop | Serverless : **10 min** par défaut (min. 5 min UI, 1 min API) ; pro/classic : **45 min** (min. 10 min) |
| Scaling | Min et max **1** cluster par défaut ; pro/classic : ~1 cluster par **10 requêtes concurrentes** |
| File d'attente | **1 000** requêtes max |
| Diagnostic | *Peak Queued Queries* > 0 en continu → plus de clusters (ou taille) ; *Bytes spilled to disk* → taille |

- **Taille = vitesse d'une requête ; clusters = concurrence.**
- Pro/classic : +1 cluster pour 2–6 min de charge estimée, +2 pour 6–12, +3 pour 12–22 ; une requête en attente 5 min déclenche un scale-up ; scale-down après 15 min de faible charge.
- Les caches (disk cache, result caches) évitent de recalculer : voir [05 — Cache](05-cache.md).

## Photon et coût
- Moteur vectorisé C++ : accélère scans, jointures (hash), agrégations, écritures Delta/Parquet et `MERGE`/`UPDATE`/`DELETE`.
- Activé par défaut sur serverless, SQL warehouses, pipelines serverless, et sur le compute classique (case *Use Photon Acceleration*, `runtime_engine: PHOTON` ; pipelines : `photon: true`).
- Sur le classique, les instances Photon consomment des DBU à un **taux différent** : tester que le job est **moins cher**, pas seulement plus rapide.
- Peu de gain pour des requêtes de **moins de 2 s** ; fallback sur Spark pour UDF, RDD, Dataset, streaming **avec état**.
- Requis pour le *predictive I/O* et le *dynamic file pruning* dans `MERGE`/`UPDATE`/`DELETE`.

## Mesurer et auditer la facture

### Requêtes sur les tables système
```sql
-- DBU par job sur 30 jours, avec le mode serverless
SELECT usage_metadata.job_id,
       product_features.performance_target,
       sku_name,
       sum(usage_quantity) AS dbus
FROM system.billing.usage
WHERE usage_date >= current_date() - INTERVAL 30 DAYS
  AND usage_metadata.job_id IS NOT NULL
GROUP BY ALL
ORDER BY dbus DESC;

-- Coût estimé de Predictive Optimization par table
SELECT catalog_name, schema_name, table_name, sum(usage_quantity) AS estimated_dbus
FROM system.storage.predictive_optimization_operations_history
WHERE start_time >= current_timestamp() - INTERVAL 30 DAYS
GROUP BY ALL ORDER BY estimated_dbus DESC;
```
Coût au prix catalogue : multiplier `usage_quantity` par **`pricing.default`** de `system.billing.list_prices`, sur la période de validité du prix (modèle des exemples officiels) :
```sql
-- Coût catalogue par job sur 30 jours
SELECT u.usage_metadata.job_id,
       sum(u.usage_quantity * lp.pricing.default) AS list_cost
FROM system.billing.usage u
JOIN system.billing.list_prices lp
  ON  u.cloud = lp.cloud
  AND u.sku_name = lp.sku_name
  AND u.usage_start_time >= lp.price_start_time
  AND (lp.price_end_time IS NULL OR u.usage_end_time <= lp.price_end_time)
WHERE u.usage_date >= current_date() - INTERVAL 30 DAYS
  AND u.usage_metadata.job_id IS NOT NULL
GROUP BY ALL
ORDER BY list_cost DESC;
```
- Struct `pricing` : `default` (un prix unique, pour les estimations simples), `promotional` (prix promotionnel temporaire), `effective_list` (prix catalogue effectif, promotions résolues).
- Alternative sans jointure : la table système **cost** (Beta), avec coûts pré-calculés, add-ons compris.
- Budgets avec alertes e-mail, dashboards de coûts importables depuis l'account console.

### Méthode d'audit en 5 étapes
1. **Où part l'argent** : `system.billing.usage` agrégé par `billing_origin_product`, `sku_name`, `usage_metadata.*`, `custom_tags`.
2. **Jobs** : jobs sur all-purpose → job compute ou serverless ; jobs serverless batch sans SLA serré → `STANDARD`.
3. **Interactif** : clusters sans auto-termination, warehouses classic allumés la nuit → policies, serverless, auto stop court.
4. **Données** : tables externes maintenues à la main → managées + PO ; layout manuel (insight `MANUAL_DATA_LAYOUT`) → `CLUSTER BY AUTO` ; petits `MERGE` → DV.
5. **Requêtes** les plus chères : query profile (skipping, jointures, spill) ; une requête qui lit 10 fois moins de fichiers coûte d'autant moins.
- Moins lire = moins payer : chaque optimisation des fiches [02 — Layout](02-layout.md) et [06 — Query profile](06-query-profile.md) est aussi un levier de coût.

## Tableaux de comparaison / de décision

| Situation | Levier |
|---|---|
| Job serverless nocturne, SLA à 6 h, démarrage lent acceptable | `performance_target: STANDARD` |
| Job serverless déclenché par un événement, résultat attendu en minutes | Performance optimized (défaut) |
| Job de production sur un cluster all-purpose partagé | **Job compute** (ou serverless) |
| Cluster interactif allumé tout le week-end | **Auto-termination** + policy qui l'impose |
| Batch tolérant aux interruptions sur classique | Workers **spot**, driver on-demand |
| Démarrages de clusters trop lents | **Pools** (ou serverless) |
| Stream qui tourne 24/7 pour une fraîcheur horaire | `trigger(availableNow=True)` planifié |
| Requête lente qui spille sur un warehouse | **Taille** plus grande |
| 50 analystes en même temps, requêtes en file | **Max clusters** plus élevé |
| Warehouse classic qui coûte la nuit | Serverless + auto stop court |
| Jobs `OPTIMIZE`/`VACUUM` manuels sur tables managées | Les supprimer : PO |

## Pièges d'examen
- Croire que le mode standard change le prix par DBU ou les résultats : même SKU, même prix, **moins de DBU**, démarrage plus lent.
- Chercher le *performance mode* sur un SQL warehouse ou un notebook interactif : n'existe pas.
- Croire que le défaut actuel est standard pour un nouveau job : **performance optimized** (sauf refresh planifié de MV/ST).
- Monter le max clusters pour une requête unique qui spille.
- Mettre le **driver** en spot.
- Penser que les pools suppriment tout coût : pas de DBU, mais l'instance cloud est facturée.
- Activer Photon partout sans mesurer : sur le classique, le taux de DBU diffère et les requêtes < 2 s n'y gagnent rien.
- Laisser des jobs de maintenance en plus de PO : on paie deux fois.

## Questions flash
1. Différence de coût entre mode standard et performance optimized ?
<details><summary>Réponse</summary>

Même SKU et même prix par DBU ; le mode **standard** consomme **moins de DBU** mais démarre en 4 à 6 min au lieu de moins d'une minute.
</details>

2. Nom du champ et valeurs du mode de performance ?
<details><summary>Réponse</summary>

`performance_target` : `PERFORMANCE_OPTIMIZED` ou `STANDARD`.
</details>

3. Où le mode de performance ne s'applique-t-il pas ?
<details><summary>Réponse</summary>

Notebooks serverless interactifs, compute classique, SQL warehouses (et AI Runtime).
</details>

4. Quel mode par défaut pour un refresh planifié de materialized view ?
<details><summary>Réponse</summary>

**Standard**.
</details>

5. Pourquoi préférer le job compute à l'all-purpose en production ?
<details><summary>Réponse</summary>

Il coûte nettement moins cher en DBU pour les charges non interactives et vit le temps du run.
</details>

6. Auto stop par défaut d'un SQL warehouse serverless et d'un pro ?
<details><summary>Réponse</summary>

Serverless **10 min** (minimum 5 min en UI, 1 min par API) ; pro/classic **45 min** (minimum 10 min).
</details>

7. Requêtes en file d'attente sur un warehouse : quel réglage ?
<details><summary>Réponse</summary>

Augmenter le **max clusters** (concurrence) ; la taille sert aux requêtes individuelles lentes ou qui spillent.
</details>

8. Les instances inactives d'un pool coûtent-elles des DBU ?
<details><summary>Réponse</summary>

Non, mais le fournisseur cloud facture les instances.
</details>

9. Quelle table système pour attribuer les DBU par job, et quel champ donne le mode serverless ?
<details><summary>Réponse</summary>

`system.billing.usage` ; `usage_metadata.job_id` et `product_features.performance_target`.
</details>

10. Sur quel SKU sont facturées les opérations de Predictive Optimization ?
<details><summary>Réponse</summary>

Le SKU **serverless jobs**.
</details>

11. Quel champ de `system.billing.list_prices` multiplier par `usage_quantity` pour un coût au prix catalogue ?
<details><summary>Réponse</summary>

`pricing.default`, en joignant sur `cloud`, `sku_name` et la période de validité du prix (`price_start_time`, `price_end_time`).
</details>

## Sources
- https://docs.databricks.com/aws/en/compute/serverless/performance-modes — modes, démarrage, DBU, défauts, `performance_target`, bundles (CLI 0.241.0+), CLI, exclusions
- https://docs.databricks.com/aws/en/jobs/run-serverless-jobs — performance optimized par défaut, autoscaling et Photon automatiques, usage policies
- https://docs.databricks.com/aws/en/compute/serverless/limitations — 7 jours max, pas de timeout par défaut, tags de notebook non supportés
- https://docs.databricks.com/aws/en/lakehouse-architecture/cost-optimization/best-practices — job compute, auto-termination, pools sans DBU, policies, spot/driver on-demand, fleet, tags, budgets, `system.billing.usage`, `AvailableNow`
- https://docs.databricks.com/aws/en/compute/configure — spot (1re instance on-demand), driver on-demand, optimized autoscaling, Photon, pools, Personal Compute
- https://docs.databricks.com/aws/en/compute/cluster-config-best-practices — serverless d'abord, policies, Photon < 2 s, instances à stockage local
- https://docs.databricks.com/aws/en/compute/sql-warehouse/create — auto stop, scaling par défaut, taille X-Large
- https://docs.databricks.com/aws/en/sql/admin/warehouse-behavior — tailles, IWM, règles de scaling, 1 000 requêtes en file, spill → taille
- https://docs.databricks.com/aws/en/compute/photon — activation par défaut, taux de DBU, limites
- https://docs.databricks.com/aws/en/admin/system-tables/billing — colonnes de `system.billing.usage`, table cost (Beta)
- https://docs.databricks.com/aws/en/admin/system-tables/pricing — struct `pricing` : `default`, `promotional`, `effective_list`
- https://docs.databricks.com/aws/en/admin/system-tables/serverless-billing — exemple officiel `usage_quantity * list_prices.pricing.default` et conditions de jointure
- https://docs.databricks.com/aws/en/compute/clusters-manage — auto-termination entre 10 et 43 200 min, `0` pour désactiver
- https://docs.databricks.com/api/workspace/clusters/create — `aws_attributes.availability` (défaut `SPOT_WITH_FALLBACK`), `first_on_demand`, `autotermination_minutes`
- https://docs.databricks.com/aws/en/admin/system-tables/predictive-optimization — `ESTIMATED_DBU`, requêtes de coût PO
