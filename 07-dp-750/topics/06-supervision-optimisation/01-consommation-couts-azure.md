# Consommation du compute et coûts sur Azure — DP-750
> Fiche détaillée du sujet « Consommation » de [06 — Supervision, dépannage et optimisation](../06-supervision-optimisation.md). Objectif(s) officiel(s) : **Monitor and manage cluster consumption to optimize performance and cost**.

## L'essentiel en 5 lignes
- Principe : sur Azure, un cluster classique coûte deux fois : des **DBU** (ligne Azure Databricks) et l'**infrastructure** (VM, disques, IP) facturée par Azure.
- Les **tags** relient les deux : tags par défaut (`Vendor`, `ClusterId`, `ClusterName`, `Creator`, `JobId`) et tags custom propagés aux VM, visibles dans **Cost analysis**.
- Pour **voir** la consommation : onglet **Metrics** du compute (30 jours), tables système `billing`, Cost analysis Azure, budgets Databricks ou Azure.
- Pour la **piloter** : compute policies (`dbus_per_hour`, auto-termination imposée, tags obligatoires), job compute, autoscaling, spot avec driver on-demand, pools.
- Le préachat **DBCU** (1 ou 3 ans) réduit seulement les DBU, jamais les VM ; il n'est ni annulable ni échangeable.

## Ce que l'on paie sur Azure

| Composante | Où elle apparaît | Ce qui la fait varier |
|---|---|---|
| DBU du compute classique (all-purpose, jobs, pipelines) | Ligne **Azure Databricks** de la facture Azure ; `system.billing.usage` | Type de compute (jobs < all-purpose), taille, durée allumée, Photon |
| VM, disques managés, IP du compute classique | Ressources du **groupe de ressources managé** du workspace, facturées par Azure | Type de VM, nombre de nœuds, spot ou on-demand, disques ajoutés |
| Serverless (notebooks, jobs, pipelines, SQL serverless) | DBU seulement : l'infrastructure est **incluse** dans le prix du DBU | Durée, mode *performance optimized* ou *standard* |
| Stockage des tables | Compte **ADLS Gen2** (capacité, transactions) | Fichiers conservés (rétention `VACUUM`, soft delete), petits fichiers |
| Logs exportés | Log Analytics (ingestion, rétention), stockage ou Event Hubs | Catégories activées, plan de table |

- Une instance **inactive dans un pool** ne consomme **pas de DBU**, mais la VM reste facturée par Azure.
- Un compute inactif **avant** son auto-termination continue de coûter des DBU **et** des VM.
- Le **disque local** s'agrandit seul (*autoscaling local storage*, activé sur tout compute Azure Databricks) jusqu'à **5 To par VM** ; les disques ajoutés ne sont détachés qu'au retour de la VM à Azure. Autoscaling ou auto-termination limitent donc la facture disque.

## Observer la consommation

### Onglet Metrics du compute (classique)
- Compute → le compute → onglet **Metrics**. Disponible pour l'all-purpose et le job compute ; le **serverless** utilise les **query insights** à la place.
- Collecte **toutes les minutes**, délai normal **inférieur à une minute**, historique sur **30 jours** (sélecteur de dates).
- Vue **Hardware** (par défaut) : *CPU utilization and active nodes*, *Container memory usage*, *JVM heap usage*, réseau, *Free filesystem space*. Vue **Spark** : *Server load distribution*, *Active tasks*, *Total failed tasks*, *Total shuffle read / write*, *Total task duration*. Vue **GPU** sur les instances GPU (DBR ML 13.3+).
- Filtre **All nodes** → **By node** : repère un nœud aberrant (un seul nœud chargé = skew probable).
- Export **CSV** ou **Excel** de chaque graphique (sauf la vue *By node*).

### Lire un graphique de consommation

| Ce que montre l'onglet Metrics | Lecture | Action coût / performance |
|---|---|---|
| CPU `idle` élevé, peu de tâches actives, nœuds allumés | Compute surdimensionné ou inactif | Réduire `max_workers`, auto-termination plus courte, job compute |
| CPU à 100 % sur tous les nœuds, durée qui monte avec le volume | Compute sous-dimensionné | Plus de workers ou des VM plus grosses, Photon |
| Un seul nœud chargé (*Server load distribution*) | Skew | Voir la Spark UI (stage, Summary Metrics), AQE, salting |
| `iowait` élevé | Stage limité par les I/O | Layout des tables (`OPTIMIZE`, clustering), filtres sélectifs |
| *Free filesystem space* qui chute | Spill ou shuffle massif sur disque | Plus de partitions, mémoire par cœur, filtrer tôt |
| *JVM heap usage* proche de la limite, tâches en échec | Pression mémoire, OOM | VM à plus de mémoire, traiter le skew |

### Les autres sources

| Question | Outil | Remarque |
|---|---|---|
| Coût en DBU ou en $ par job, warehouse, tag, sur des mois | `system.billing.usage` ⨝ `list_prices` | Prix catalogue ; détail dans les fiches DE Pro |
| Coût Azure total (DBU + VM + disques) par cluster ou par équipe | **Cost Management → Cost analysis**, regroupé par tag (`ClusterId`, `team`…) | Seule vue qui inclut l'infrastructure |
| Être prévenu d'un dépassement mensuel en $ au prix catalogue | **Budget Databricks** (console de compte → Usage → Budgets) | Jusqu'à 4 seuils mensuels, email, délai jusqu'à 24 h |
| Être prévenu sur la facture Azure réelle | **Budget Azure** (Cost Management) + action group | Notifie seulement, n'arrête rien |
| Vue de synthèse des dépenses taguées et des budgets | Page **Cost** de Governance Hub | Account admins et workspace admins |
| CPU et mémoire par nœud, en SQL, sur l'historique | `system.compute.node_timeline` | Compute classique seulement |

## Les tags : relier la facture Azure aux workloads

### Tags par défaut

| Ressource | Tags par défaut |
|---|---|
| All-purpose et job compute | `Vendor` = `Databricks`, `ClusterId`, `ClusterName`, `Creator` ; `RunName` et `JobId` sur le **job compute** seulement |
| SQL warehouse | `Vendor`, `ClusterId` (cluster sous-jacent), `SqlEndpointId`, `Creator` |
| Pool et compute créé depuis un pool | `Vendor`, `DatabricksInstancePoolCreatorId`, `DatabricksInstancePoolId` |
| Compute du data profiling | `LakehouseMonitoring` = `true` et les ids de la table, du workspace et du metastore |

- Les tags par défaut se propagent automatiquement aux rapports **Cost analysis** du portail Azure.

### Tags custom et propagation
- On pose des tags custom sur le **workspace** (portail Azure), le **pool**, le **compute** et le **SQL warehouse** (UI ou API).
- Propagation vers les VM Azure :
  - compute **sans pool** : tags du workspace + tags du compute ;
  - compute **depuis un pool** : tags du workspace + tags du **pool** seulement. Les tags du compute ne vont **pas** sur les VM (pour garder des démarrages rapides) ; ils restent dans les rapports d'usage DBU.
- **Conflit** avec un tag par défaut : le tag custom est préfixé `x_` (par exemple `x_vendor`). Un conflit introduit par une **compute policy** fait échouer le compute (*invalid settings*).
- **Serverless** : pas de VM à taguer. On attribue la consommation avec les **serverless usage policies** (Public Preview), dont les tags arrivent dans `system.billing.usage` (`custom_tags`).

### Limites à connaître
- Au plus **50 tags** par ressource Azure : au-delà, les tags `x_` sont ignorés en premier, par ordre alphabétique.
- Caractères permis : lettres, chiffres, espaces et `+ - = . _ : / @` (contrainte Azure Resource Manager).
- Un changement de tag ne s'applique qu'au **redémarrage** du compute ou à l'expansion du pool. Un nouveau tag de workspace met jusqu'à **1 h** à se propager, et ne touche les computes existants qu'après **Edit → Confirm and restart**.
- Ne jamais mettre de donnée personnelle dans un tag : il est stocké en clair et peut être répliqué globalement.

## Piloter la consommation

### Compute policies : le garde-fou des admins
Une policy limite ce qu'un utilisateur peut configurer. Les attributs utiles pour le coût :

| Attribut | Usage coût |
|---|---|
| `dbus_per_hour` (virtuel) | Plafond de DBU par heure du compute, driver compris (limitation `range`) |
| `autotermination_minutes` | Imposer une auto-termination (`0` = aucune) |
| `autoscale.max_workers`, `num_workers` | Plafonner la taille |
| `node_type_id` | Liste blanche de types de VM |
| `azure_attributes.availability` | `ON_DEMAND_AZURE`, `SPOT_AZURE` ou `SPOT_WITH_FALLBACK_AZURE` |
| `azure_attributes.first_on_demand` | Nombre de nœuds on-demand en commençant par le driver (`1` = driver on-demand) |
| `azure_attributes.spot_bid_max_price` | Prix maximal des VM spot |
| `custom_tags.<nom>` | Rendre un tag obligatoire ou en fixer la valeur |
| `cluster_type` (virtuel) | `all-purpose`, `job` ou `dlt` : réserver une policy aux jobs |

```json
{
  "cluster_type":            { "type": "fixed", "value": "job" },
  "dbus_per_hour":           { "type": "range", "maxValue": 100 },
  "autoscale.max_workers":   { "type": "range", "maxValue": 10, "defaultValue": 4 },
  "azure_attributes.availability":    { "type": "fixed", "value": "SPOT_WITH_FALLBACK_AZURE" },
  "azure_attributes.first_on_demand": { "type": "fixed", "value": 1 },
  "custom_tags.CostCenter":  { "type": "allowlist", "values": ["FIN-01", "MKT-02"] }
}
```
- Les valeurs par défaut d'une policy ne s'appliquent pas toutes seules par l'API : il faut `apply_policy_default_values = true`.

### Auto-termination
- Plage : **10 à 43 200 minutes** (30 jours), dans l'UI comme dans `autotermination_minutes` ; `0` désactive.
- Un compute est inactif quand toutes les commandes sont finies (Spark, Structured Streaming, JDBC, web terminal). Exception : les **DStreams** ne déclarent pas d'activité, donc un compute qui les exécute peut être arrêté en plein travail.
- Le **job compute** s'arrête à la fin du job : pas besoin d'auto-termination.

### Autoscaling
- Workspace **Premium** : *optimized autoscaling*. Il monte de min à max en **2 étapes** au plus, et peut descendre même si le compute n'est pas inactif. Il réduit après **40 s** de sous-utilisation sur un job compute, **150 s** sur un all-purpose. Le réglage `spark.databricks.aggressiveWindowDownS` vaut au plus 600.
- Workspace Standard : *standard autoscaling* (commence par ajouter 8 nœuds, réduit après 10 min avec 90 % des nœuds inactifs).
- Ne pas activer `spark.dynamicAllocation.enabled` en plus : décisions contradictoires, `NODES_LOST`.
- Structured Streaming : l'autoscaling classique descend mal. Databricks recommande un pipeline Lakeflow avec **enhanced autoscaling**.
- Pas d'autoscaling pour les jobs `spark-submit`.

### Spot (Azure Spot VMs)
- Case **Spot instances** : le **driver est toujours on-demand**, les workers suivants sont spot.
- Éviction : Databricks tente de reprendre des VM spot, puis bascule sur des VM **on-demand** (seulement pour des VM spot déjà acquises et en marche).
- Contre les pertes de shuffle à l'éviction : **decommissioning** (`spark.decommission.enabled true`, migration du shuffle avec `spark.storage.decommission.*`). Préavis typique de 30 s à 2 min ; les échecs dus à la préemption ne comptent pas dans les tentatives.
- Pas de spot pour le driver d'un pool, ni avec un *capacity reservation group* (on-demand obligatoire).

### Pools
- Instances prêtes : démarrage et scale-up plus rapides. Pas de DBU pour les instances inactives, mais les **VM sont facturées**.
- Taille demandée ≤ instances inactives minimales, sinon démarrage à froid ; max du compute ≤ capacité max du pool, sinon échec.
- Si le workload le permet, Databricks recommande le **serverless** plutôt que les pools.

### Préachat Azure Databricks (DBCU)
- **Databricks commit units** achetés pour **1 ou 3 ans** dans le portail Azure (rôle Owner ou *Reservation purchaser*). Ils sont consommables à tout moment pendant la durée.
- Toute consommation de DBU puise dans le pool, quel que soit le workload ou le tier, au ratio du prix catalogue (exemple de la doc : 0,55 unité par DBU all-purpose Premium, 0,30 par DBU jobs Premium).
- Ne couvre **que les DBU** : VM, stockage et réseau restent facturés à part. Ni annulation, ni échange, ni split ou merge.

## Tableaux de comparaison / de décision

| L'énoncé dit… | Réponse |
|---|---|
| « Coût total d'un cluster, VM comprises, dans le portail Azure » | Cost analysis groupé par le tag `ClusterId` (ou un tag custom) |
| « Les VM des clusters créés depuis un pool n'ont pas le tag `team` » | Tags de compute non propagés avec un pool : mettre le tag sur le **pool** (ou le workspace) |
| « Imposer un tag `CostCenter` à tous les clusters » | Compute policy `custom_tags.CostCenter` |
| « Attribuer le coût des notebooks serverless par équipe » | Serverless usage policy (tags dans `billing.usage`) |
| « Plafonner le coût horaire d'un cluster » | Policy `dbus_per_hour` |
| « Clusters interactifs oubliés le week-end » | Auto-termination imposée par policy |
| « Réduire le coût des workers d'un batch tolérant » | Spot avec fallback, driver on-demand (`first_on_demand = 1`) |
| « Démarrages lents des jobs courts » | Serverless, sinon pool avec instances inactives |
| « Remise sur 3 ans pour une consommation stable » | Préachat DBCU (DBU seulement) |
| « Prévenir la finance à 80 % du budget mensuel Databricks » | Budget Databricks (seuil + email) ou budget Azure + action group |
| « Le serverless n'a pas d'onglet Metrics » | Query insights, tables système |
| « Coût en DBU d'un job précis sur le mois » | `system.billing.usage` filtré sur `usage_metadata.job_id`, joint à `system.billing.list_prices` |
| « Coût VM comprises d'un job précis » | Cost analysis groupé par le tag par défaut `JobId` (compute de job) |

| Vue | Données | Inclut les VM ? | Historique |
|---|---|---|---|
| Onglet Metrics | CPU, mémoire, Spark | Non (charge, pas coût) | 30 jours |
| `system.billing.usage` | DBU, tags, ids | Non | Indéfini (tables billing) |
| Cost analysis Azure | Coût facturé | **Oui** | Selon Cost Management |
| Budget Databricks | $ au prix catalogue | Non | Mois en cours |

## Pièges d'examen
- Chercher le coût des **VM** dans `system.billing.usage` : on y trouve des DBU. Les VM sont dans la facture Azure (Cost analysis).
- Ajouter des tags au **cluster** créé depuis un **pool** et les attendre sur les VM : seuls les tags du workspace et du pool y vont.
- Croire qu'un pool est gratuit tant qu'il est inactif : pas de DBU, mais les VM sont payées.
- Mettre le driver en **spot** : il doit rester on-demand (`first_on_demand ≥ 1`).
- Croire qu'un budget Databricks ou Azure **arrête** le compute : il notifie (le blocage n'existe que pour certains budgets Unity Gateway).
- Penser qu'un préachat DBCU réduit la facture des VM : il ne couvre que les DBU.
- Taguer un cluster pour attribuer du **serverless** : pas de cluster, il faut une usage policy.
- Attendre qu'un nouveau tag apparaisse sur un compute **en marche** : il faut le redémarrer.
- Activer la dynamic allocation Spark avec l'autoscaling Databricks.
- Chercher l'onglet Metrics d'un notebook serverless : ce sont les query insights.

## Questions flash
1. Quelles sont les deux composantes du coût d'un cluster classique sur Azure ?
<details><summary>Réponse</summary>

Les DBU (ligne Azure Databricks) et l'infrastructure Azure (VM, disques managés, IP) du groupe de ressources managé.
</details>

2. Quels tags par défaut ne sont posés que sur le job compute ?
<details><summary>Réponse</summary>

`RunName` et `JobId`.
</details>

3. Un compute est créé depuis un pool : quels tags arrivent sur ses VM ?
<details><summary>Réponse</summary>

Les tags du workspace et ceux du pool. Les tags du compute ne sont pas propagés aux VM.
</details>

4. Que devient un tag custom `vendor` qui entre en conflit avec le tag par défaut `Vendor` ?
<details><summary>Réponse</summary>

Il est propagé sous le nom `x_vendor` ; le tag par défaut garde son nom.
</details>

5. Quelle plage accepte l'auto-termination ?
<details><summary>Réponse</summary>

De 10 à 43 200 minutes (30 jours) ; `0` la désactive.
</details>

6. Quel attribut de policy plafonne le coût horaire d'un compute ?
<details><summary>Réponse</summary>

L'attribut virtuel `dbus_per_hour`, avec une limitation `range` (driver compris).
</details>

7. Sur combien de jours l'onglet Metrics garde-t-il l'historique, et à quelle fréquence collecte-t-il ?
<details><summary>Réponse</summary>

30 jours, une mesure par minute ; il ne couvre que le compute classique.
</details>

8. Une instance inactive dans un pool coûte-t-elle quelque chose ?
<details><summary>Réponse</summary>

Pas de DBU, mais la VM Azure est facturée.
</details>

9. Que couvre le préachat DBCU ?
<details><summary>Réponse</summary>

Uniquement les DBU, tous workloads et tiers confondus, pendant 1 ou 3 ans ; ni les VM, ni le stockage, ni le réseau. Pas d'annulation ni d'échange.
</details>

10. Avec la case Spot cochée, quel nœud reste on-demand ?
<details><summary>Réponse</summary>

Le driver (la première instance). Les workers évincés sont remplacés par du spot, puis par de l'on-demand si besoin.
</details>

## Points non confirmés
- Le nom exact du groupe de ressources managé et le mécanisme qui empêche de modifier ses ressources ne sont pas décrits dans les pages consultées (à vérifier).
- Les ratios DBCU (0,55 et 0,30) sont ceux de l'exemple de la page de préachat ; ils suivent les prix catalogue et peuvent changer.

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/usage-detail-tags — tags par défaut, propagation pools / compute, préfixe `x_`, 50 tags, caractères, délai d'1 h
- https://learn.microsoft.com/en-us/azure/databricks/compute/cluster-metrics — onglet Metrics : 30 jours, collecte par minute, vues Hardware / Spark / GPU, serverless = query insights
- https://learn.microsoft.com/en-us/azure/databricks/compute/configure — autoscaling optimisé (40 s / 150 s), spot, driver on-demand, autoscaling local storage (5 To), tags
- https://learn.microsoft.com/en-us/azure/databricks/compute/clusters-manage — auto-termination 10 à 43 200 min, DStreams, decommissioning des VM spot
- https://learn.microsoft.com/en-us/azure/databricks/admin/clusters/policy-definition — `dbus_per_hour`, `cluster_type`, `azure_attributes.*`, `custom_tags.*`
- https://learn.microsoft.com/en-us/azure/databricks/compute/pool-index — pas de DBU pour les instances inactives, VM facturées
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/budgets — budgets Databricks : 4 seuils, prix catalogue, délai de 24 h
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepay-databricks-reserved-capacity — préachat DBCU 1 ou 3 ans, DBU seulement, ni annulation ni échange
