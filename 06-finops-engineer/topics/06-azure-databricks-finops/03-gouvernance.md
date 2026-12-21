# Gouvernance — FinOps Certified Engineer
> Fiche détaillée du sujet « Gouvernance » de la mind map de [06 — FinOps appliqué à Azure et Databricks](../06-azure-databricks-finops.md). Domaine officiel : **hors programme officiel** (fiche d'application) ; thème FCE transposé : **Automation** (policy-as-code, garde-fous), avec l'allocation par tags du thème **Data**.

## L'essentiel en 5 lignes
- **Azure Policy** : `deny` bloque à la création (*Require a tag on resources*, ne vise pas les RG), `modify` écrit le tag sur la ressource (*Inherit a tag from the resource group if missing*) et corrige l'existant par une **remediation task** ; `append` est l'ancienne génération, sans remédiation.
- **Compute policies** Databricks (compute **classic** seulement) : types `fixed`, `forbidden`, `allowlist`, `blocklist`, `regex`, `range`, `unlimited` ; un type limitant rend l'attribut **obligatoire** sauf `isOptional: true` ; `fixed` + `hidden` impose et masque ; attributs virtuels `dbus_per_hour` et `cluster_type`.
- **Serverless usage policies** (Public Preview, anciennement *serverless budget policies*) : tags appliqués à l'usage **serverless** d'un utilisateur, visibles dans `custom_tags` et dans Azure cost analysis ; rôles **User** et **Manager** ; rien sur le classic, rien de rétroactif.
- **Budgets Databricks** : account console, filtres workspaces / type de ressource / custom tags, **4 seuils mensuels** partagés, e-mail et **webhook (Beta)**, calcul au **prix catalogue** en USD, délai jusqu'à **24 h**, **1 000** budgets max ; **Block usage** seulement pour les budgets **Unity Gateway** (et Genie).
- **Tags jamais rétroactifs** (ni Azure, ni Databricks) : poser les garde-fous avant la première dépense ; limite Azure de **50 tags** par ressource ; conflit avec un tag par défaut → préfixe `x_`, sauf si le tag vient d'une compute policy (échec de création).

## Azure Policy deny modify

### Définitions intégrées pour les tags
| Besoin | Définition intégrée (nom exact) | Effet |
|---|---|---|
| Bloquer une ressource sans tag | *Require a tag on resources* / *Require a tag and its value on resources* (ne s'applique pas aux RG) | `deny` |
| Bloquer un RG sans tag | *Require a tag on resource groups* / *Require a tag and its value on resource groups* | `deny` |
| Recopier le tag du RG si absent | *Inherit a tag from the resource group if missing* | `modify` |
| Recopier le tag de la subscription si absent | *Inherit a tag from the subscription if missing* | `modify` |
| Forcer la valeur du parent (écrase) | *Inherit a tag from the resource group* / *from the subscription* | `modify` (add or replace) |
| Ajouter un tag fixe si absent | *Add a tag to resources* / *to resource groups* / *to subscriptions* | `modify` |
| Ajouter ou remplacer un tag fixe | *Add or replace a tag on resources* / *on resource groups* / *on subscriptions* | `modify` |
| Ancienne génération | *Append a tag and its value to resources*, *… from the resource group* | `append` (ne corrige que les ressources créées ou modifiées ensuite) |

### Mécanique à connaître
- Ordre d'évaluation : `disabled` → `append` et `modify` → `deny` → `audit`… : un `modify` peut **rendre conforme** une requête avant qu'un `deny` ne la refuse.
- `deny` ne corrige **pas** l'existant (marqué non conforme) ; `modify` corrige l'existant **seulement** avec une **remediation task**, exécutée par la **managed identity** de l'affectation (rôles de `roleDefinitionIds`, attribués automatiquement par le portail, pas par la CLI sans `--role`).
- Cycle de conformité standard : toutes les **24 h**.
- Détails d'administration (12 effets, exemptions, options de remédiation) : [AZ-104 — Gouvernance](../../../04-az-104/topics/01-identites-gouvernance/03-gouvernance.md) ; conception à l'échelle (initiatives, landing zones) : [AZ-305 — Gouvernance](../../../05-az-305/topics/01-identite-gouvernance-monitoring/07-gouvernance.md).

```bash
# 1) Bloquer toute ressource sans tag cost_center (deny) au scope d'une subscription
az policy assignment create --name require-cc \
  --policy 871b6d14-10aa-478d-b590-94f262ecfa99 \
  --scope /subscriptions/$SUB --params '{"tagName":{"value":"cost_center"}}'
# 2) Recopier le tag team du RG sur les ressources (modify) + remédier l'existant
az policy assignment create --name inherit-team \
  --policy ea3f2387-9b95-492a-a190-fcdc54f7b070 --scope $RG_ID \
  --params '{"tagName":{"value":"team"}}' \
  --mi-system-assigned --location westeurope --identity-scope $RG_ID --role Contributor
az policy remediation create --name rem-team --policy-assignment inherit-team -g rg-data
```

### Policy `modify` contre tag inheritance
| | Azure Policy `modify` | Tag inheritance (Cost Management) |
|---|---|---|
| Écrit où | Sur la **ressource** (ARM) | Dans les **lignes de coût** seulement |
| Passé | Remediation task sur les ressources existantes ; le coût déjà facturé garde ses anciens tags | Réécrit le **mois en cours** |
| Délai | Création / remédiation | 8 à 24 h |
| Contrats | Tous | EA, MCA, MPA |
| Effet de bord | Peut entrer en conflit avec des ressources gérées par un service | Aucun sur les ressources |

### Le managed resource group Databricks
- Les VM du compute classic sont créées par Databricks dans le **managed RG** du workspace. Des retours communautaires indiquent une **deny assignment** sur ce RG et des déploiements de workspace qui échouent face à une policy `deny` de tags au scope subscription, avec une erreur peu explicite.
- Effet exact d'un `deny` de tags sur les ressources créées par Databricks : **(à vérifier)**, aucune page officielle consultée. Tester sur une subscription hors production avant d'assigner au scope subscription, et préférer pour ces VM les **tags Databricks** (workspace, cluster, pool) qui se propagent seuls.

## Compute policies

### Types et champs
| Type | Effet | Champs |
|---|---|---|
| `fixed` | Valeur imposée | `value`, `hidden` |
| `forbidden` | Attribut interdit (attributs optionnels seulement) | — |
| `allowlist` / `blocklist` | Valeurs permises / interdites (correspondance exacte) | `values`, `defaultValue`, `isOptional` |
| `regex` | Valeur conforme à un motif (l'ancrer avec `^…$`) | `pattern`, `defaultValue`, `isOptional` |
| `range` | Bornes numériques | `minValue`, `maxValue`, `defaultValue`, `isOptional` |
| `unlimited` | Rend l'attribut **obligatoire** ou fixe un défaut | `defaultValue`, `isOptional` |

- Une seule limitation par attribut ; les attributs absents de la policy ne sont pas limités ; une policy ne gère pas les **permissions** du compute.
- Un type limitant rend l'attribut **obligatoire** sauf `isOptional: true`. Sans `defaultValue`, une allowlist propose sa première valeur : mettre un défaut invalide (« SELECT A VALUE ») pour forcer un choix.
- Les défauts ne s'appliquent par l'API qu'avec **`apply_policy_default_values: true`**.
- Sans le droit *Unrestricted cluster creation*, un utilisateur ne crée du compute que via ses policies ; tout le monde a la policy **Personal Compute** par défaut.

### Attributs utiles au FinOps
| Attribut | Usage FinOps |
|---|---|
| `autotermination_minutes` | Borner l'inactivité (`range` 10 à 60, ou `fixed` + `hidden`) ; `0` = pas d'auto-termination |
| `autoscale.min_workers` / `autoscale.max_workers`, `num_workers` | Limiter la taille |
| `node_type_id`, `driver_node_type_id` | Allowlist de types de nœuds économiques ; interdire les GPU |
| `dbus_per_hour` (virtuel) | Plafond de DBU par heure, driver compris (`range` avec `maxValue`) |
| `cluster_type` (virtuel) | `all-purpose`, `job`, `dlt` : une policy par usage |
| `azure_attributes.availability` | `SPOT_AZURE`, `ON_DEMAND_AZURE`, `SPOT_WITH_FALLBACK_AZURE` |
| `azure_attributes.first_on_demand` | Nombre de nœuds on-demand en commençant par le **driver** (`1` = driver on-demand) |
| `azure_attributes.spot_bid_max_price` | Prix max du spot ; `-1` (défaut) = éviction pour capacité seulement, jamais pour le prix (selon le SDK ; à vérifier dans la doc Azure Databricks) |
| `runtime_engine` | `STANDARD` ou `PHOTON` |
| `instance_pool_id` | `forbidden` si l'on veut que les tags du cluster atteignent les VM |
| `custom_tags.<clé>` | Rendre un tag obligatoire, borné ou fixe |
| `workload_type.clients.jobs` | `false` = compute interdit aux jobs (évite les jobs sur all-purpose) |

### Policy FinOps de la fiche parente (all-purpose)
```json
{
  "cluster_type":                     { "type": "fixed", "value": "all-purpose" },
  "autotermination_minutes":          { "type": "range", "minValue": 10, "maxValue": 60, "defaultValue": 30 },
  "autoscale.min_workers":            { "type": "fixed", "value": 1, "hidden": true },
  "autoscale.max_workers":            { "type": "range", "maxValue": 8, "defaultValue": 4 },
  "node_type_id":                     { "type": "allowlist", "values": ["Standard_D4ds_v5", "Standard_D8ds_v5", "Standard_E8ds_v5"], "defaultValue": "Standard_D4ds_v5" },
  "driver_node_type_id":              { "type": "fixed", "value": "Standard_D4ds_v5", "hidden": true },
  "azure_attributes.availability":    { "type": "fixed", "value": "SPOT_WITH_FALLBACK_AZURE", "hidden": true },
  "azure_attributes.first_on_demand": { "type": "fixed", "value": 1, "hidden": true },
  "runtime_engine":                   { "type": "allowlist", "values": ["STANDARD", "PHOTON"], "defaultValue": "STANDARD" },
  "dbus_per_hour":                    { "type": "range", "maxValue": 20 },
  "spark_version":                    { "type": "unlimited", "defaultValue": "auto:latest-lts" },
  "instance_pool_id":                 { "type": "forbidden", "hidden": true },
  "custom_tags.team":                 { "type": "allowlist", "values": ["data-eng", "analytics", "ml"] },
  "custom_tags.cost_center":          { "type": "regex", "pattern": "^CC-[0-9]{4}$" },
  "custom_tags.env":                  { "type": "fixed", "value": "dev" }
}
```
- `first_on_demand = 1` : driver on-demand, workers en spot ; le repli on-demand ne vaut que pour des spots **déjà acquis** (un spot qui échoue au démarrage n'est pas remplacé).
- Pools interdits : un cluster lancé depuis un pool ne propage **pas** ses tags aux VM.
- Vérifier les types de nœuds disponibles dans `system.compute.node_types`.
- Jobs : 2ᵉ policy avec `cluster_type` fixé à `job` (exemple doc : `dbus_per_hour` ≤ 100) ; pipelines : `cluster_type` = `dlt`, une seule policy pour le compute `default` et `maintenance`.

### Lab E (fiche parente)
1. Workspace → **Compute** → **Policies** → **Create policy** → *Edit definition as JSON* → coller le JSON → nom `finops-lab-small`.
2. Créer un compute avec cette policy sans `team` : création **refusée** tant que `team` et `cost_center` sont invalides ; spot masqué ; auto-termination bornée de 10 à 60 min.
3. Optionnel : démarrer 10 min avec `team = data-eng`. Le lendemain : `custom_tags['team']` dans `system.billing.usage` et le tag sur la VM dans cost analysis (*Group by* tag).

## Usage policies serverless

### Règles
| Élément | Valeur |
|---|---|
| Statut | **Public Preview** (ancien nom : *serverless budget policies*) |
| Nature | Objet de **compte** : nom, workspaces où elle est utilisable (aucun = tous), **custom tags** |
| Création | **Workspace admin** (Settings → Compute → *Serverless usage policies* → **Manage** → **Create**) ; voir toutes les policies du compte : rôle **Billing admin** |
| Rôles | **User** (peut choisir la policy) ; **Manager** (l'utilise, modifie définition et permissions) |
| Attribution | Une seule policy pour l'utilisateur : **automatique** ; plusieurs : il choisit, sinon la **1re par ordre alphabétique** |
| Couvre | Notebooks, jobs, pipelines, model serving endpoints, **apps**, projets Lakebase Autoscaling (serverless) |
| Où vont les tags | `system.billing.usage.custom_tags` et `usage_metadata.usage_policy_id` ; lignes de facturation d'**Azure cost analysis** |
| Ne fait pas | Rien sur le **compute classic** ; pas de rétroactivité ; pas d'effet sur un run en cours |

### Limites connues
- Les notebooks, jobs et pipelines **existants** ne reçoivent pas la policy automatiquement : mise à jour **à la main**.
- Un notebook lancé par un job : seule la policy du **job** s'applique. Un pipeline lancé par un job **n'hérite pas** de la policy du job.
- Un pipeline en mode **Development** ne voit les nouveaux tags qu'après **24 h**.
- Les tags hérités d'une usage policy n'apparaissent pas dans la liste des jobs ; une policy supprimée reste liée à l'asset sans appliquer de tags.
- `budget_policy_id` est **déprécié** dans `system.billing.usage` : utiliser `usage_policy_id`.

### Lab F (fiche parente)
1. Settings → Compute → *Serverless usage policies* → **Create** : `finops-lab`, tag `team = finops-lab` ; onglet **Permissions** : s'ajouter en **User**.
2. Notebook serverless → choisir la policy (menu compute → **More…** ou panneau **Environment**) → `spark.range(10_000_000).count()`.
3. Attendu sous environ 12 h : lignes `INTERACTIVE` avec `custom_tags['team'] = 'finops-lab'` et `usage_policy_id` renseigné.

## Budgets Databricks

### Règles
| Élément | Valeur |
|---|---|
| Où | Account console → **Usage** → **Budgets** → *Create budget* |
| Qui | **Account admin** ; **workspace admin** pour ses workspaces via **Governance Hub** ; rôles de budget (dont *Budget Manager*) pour partager |
| Filtres | Workspaces, type de ressource (**All** ou **Unity Gateway**), **custom tags** (endpoint tags pour Unity Gateway) |
| Seuils | **4 seuils partagés** max, **mensuels**, valeurs distinctes |
| Actions | E-mail (destinataires externes possibles) ; **webhook** (**Beta**, preview *Account-level Webhook Destinations*, payload `budgets.on_threshold_exceeded`) |
| Calcul | **USD au prix catalogue** du SKU, add-ons inclus ; **sans** crédits ni remises négociées (donc sans DBCU) |
| Délai | Jusqu'à **24 h** entre l'usage et l'e-mail (quasi temps réel pour Unity Gateway) |
| Limite | **1 000** budgets par compte |
| Block usage | Seulement si le type est **Unity Gateway** : un seul seuil bloquant, le plus haut ; seuils **par utilisateur** journaliers et mensuels possibles ; Genie a ses propres contrôles. Un budget **All** n'arrête jamais le compute |

- Le blocage Unity Gateway est **approximatif** (estimation quasi temps réel) : ce n'est pas un plafond absolu ; `system.billing.usage` reste la source de vérité. Les débits PTU ne sont pas suivis par un budget Unity Gateway.
- Les montants de l'e-mail, de la page du budget et de `system.billing.usage` peuvent différer à un instant donné (rythmes de mise à jour différents).

### Tags : ce qui va où
| Source du tag | `system.billing.usage` | Ressources Azure (cost analysis) |
|---|---|---|
| Tags par défaut : `Vendor`, `ClusterId`, `ClusterName`, `Creator` (+ `RunName`, `JobId` sur job compute ; `SqlEndpointId` sur warehouse ; `DatabricksInstancePoolId` sur pool) | Non | Oui (VM, disques) |
| Tags du **workspace** (portail Azure) | Oui | Oui (agrégés sur les VM) ; propagation jusqu'à **1 h**, compute existant à redémarrer |
| Custom tags d'un cluster, job cluster, warehouse | Oui | Oui, **sauf** cluster lancé depuis un **pool** (seuls workspace + pool) |
| Tags de **serverless usage policy** | Oui (`custom_tags`) | Oui (lignes de facturation) |
| **Query tags** SQL | Non → `system.billing.attributed_cost.granular_tags` | Non |

- Conflit avec un tag par défaut : le custom tag devient `x_<clé>` ; mais un tag en conflit **imposé par une compute policy** fait **échouer** la création. Conflit entre tags du cluster et du pool : création impossible.
- Au-delà de **50 tags** agrégés sur une ressource Azure : les `x_` sont écartés d'abord, par ordre alphabétique.
- Caractères autorisés (ARM) : lettres, chiffres, espace, `+ - = . _ : / @`. Un changement de tag s'applique au **redémarrage** du cluster ou à l'expansion du pool.
- Recommandation doc : taguer dès le départ, au minimum *Business Units* et *Projects*, plus `Environment` pour séparer dev, QA et prod.

## Tableaux de comparaison / de décision
| Besoin | Outil |
|---|---|
| Interdire une ressource Azure sans `cost_center` | Azure Policy `deny` |
| Taguer automatiquement les ressources Azure, y compris l'existant | Azure Policy `modify` + remediation task |
| Imposer auto-termination, taille, spot et tags au compute classic | **Compute policy** |
| Taguer l'usage serverless par équipe | **Serverless usage policy** |
| Interdire les jobs sur un cluster interactif | Compute policy `workload_type.clients.jobs` = `false` |
| Attribuer le coût d'un warehouse partagé par équipe | **Query tags** + `system.billing.attributed_cost` |
| Alerter une équipe au-delà de 5 000 $/mois de DBU | Budget Databricks filtré par tag |
| Bloquer la dépense IA d'un utilisateur | Budget **Unity Gateway** avec *Block usage* |
| Arrêter une subscription Azure au dépassement | Budget Azure + action group (runbook) ; Databricks : SQL alert → job |

| Garde-fou FCE | Préventif (bloque) | Détectif (alerte) |
|---|---|---|
| Exemples Azure | Policy `deny`, `modify` | Policy `audit`, budget, anomalie |
| Exemples Databricks | Compute policy, budget Unity Gateway bloquant | Budget « All », SQL alert, dashboard |

Concept FCE : un **guardrail** peut bloquer, pas seulement alerter (voir [FCE — Guardrail ou gate](../05-automatisation-gouvernance/04-guardrail-ou-gate.md) et [FCE — Policy as code](../05-automatisation-gouvernance/03-policy-as-code.md)).

## Pièges d'examen
- Croire que *Require a tag on resources* couvre les RG : il faut *Require a tag on resource groups*.
- Assigner un `modify` et oublier la **remediation task** pour l'existant.
- Confondre `append` (aucune remédiation) et `modify`.
- Compter sur une compute policy pour taguer le **serverless** : il faut une **usage policy**.
- Attendre d'une usage policy qu'elle tague l'usage passé ou les jobs existants.
- Autoriser les **pools** puis s'étonner que les tags du cluster manquent sur les VM.
- Imposer par compute policy un tag qui entre en conflit avec un tag par défaut : échec de création, pas de préfixe `x_`.
- Croire qu'un budget Databricks « All » coupe le compute, ou qu'il intègre le DBCU et les remises.
- Mettre le driver en spot (`first_on_demand` = 0).
- Au FCE : répondre « cluster policy » au lieu de *policy-as-code / guardrail*.

## Questions flash
1. Quel effet Azure Policy corrige les tags des ressources existantes, et à quelle condition ?
<details><summary>Réponse</summary>

`modify`, avec une remediation task exécutée par la managed identity de l'affectation.
</details>

2. *Require a tag on resources* s'applique-t-il aux resource groups ?
<details><summary>Réponse</summary>

Non ; utiliser *Require a tag on resource groups*.
</details>

3. Dans une compute policy, comment rendre un attribut limité facultatif ?
<details><summary>Réponse</summary>

`isOptional: true` ; sinon tout type limitant rend l'attribut obligatoire.
</details>

4. Quel attribut virtuel plafonne la consommation d'un cluster ?
<details><summary>Réponse</summary>

`dbus_per_hour` (DBU par heure, driver compris), avec un `range`.
</details>

5. Que signifie `first_on_demand = 1` ?
<details><summary>Réponse</summary>

Le premier nœud, le driver, est on-demand ; les workers peuvent être en spot.
</details>

6. Que se passe-t-il si un utilisateur a deux serverless usage policies et n'en choisit aucune ?
<details><summary>Réponse</summary>

La première par ordre alphabétique s'applique.
</details>

7. Où apparaissent les tags d'une serverless usage policy ?
<details><summary>Réponse</summary>

Dans `system.billing.usage.custom_tags` (avec `usage_policy_id`) et dans les lignes de facturation d'Azure cost analysis.
</details>

8. Combien de seuils dans un budget Databricks, et sur quelle base de prix ?
<details><summary>Réponse</summary>

4 seuils mensuels partagés, au prix catalogue en USD, sans remises ni crédits.
</details>

9. Quels budgets Databricks peuvent bloquer l'usage ?
<details><summary>Réponse</summary>

Les budgets Unity Gateway (un seul seuil bloquant, le plus haut) ; Genie a ses propres contrôles.
</details>

10. Pourquoi interdire les pools dans une policy de chargeback ?
<details><summary>Réponse</summary>

Un cluster lancé depuis un pool ne propage pas ses custom tags aux VM (seuls workspace et pool).
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-policies — définitions intégrées de tags, effets, remediation
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-basics — effets et ordre d'évaluation
- https://learn.microsoft.com/en-us/azure/databricks/admin/clusters/policy-definition — types, attributs, `dbus_per_hour`, `cluster_type`, spot, exemples
- https://learn.microsoft.com/en-us/azure/databricks/admin/usage/budget-policies — serverless usage policies, rôles, limites
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/budgets — budgets, seuils, webhook Beta, Unity Gateway, limites
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/usage-detail-tags — tags par défaut, propagation, pools, `x_`, 50 tags
- https://learn.microsoft.com/en-us/azure/databricks/compute/configure — spot (driver on-demand, repli), tags et pools
- https://learn.microsoft.com/en-us/answers/questions/1923228/azure-policy-does-not-work-for-resources-created-b — retour communautaire sur le managed RG (non officiel)
