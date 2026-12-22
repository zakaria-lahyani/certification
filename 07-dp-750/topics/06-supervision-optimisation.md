# 6. Supervision, dépannage et optimisation — part de 30–35 %
> DP-750 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-06)

Ce topic couvre la sous-partie *Monitor, troubleshoot, and optimize workloads in Azure Databricks* du domaine « Deploy and maintain data pipelines and workloads » (30–35 %, partagé avec le topic 05). Réflexe : **le plus petit geste natif qui corrige la cause**. Côté Azure, retenir : **diagnostic setting → Log Analytics → log search alert → action group**.

## Le principe
- **En une phrase :** observer (Metrics, Spark UI, query profile, tables système, Log Analytics), agir au bon niveau (run, tâche, compute, table) et prévenir par le bon canal (notification du job, alerte SQL, alerte Azure Monitor).
- **L'image à retenir :** une flotte de camions de livraison. Le **tableau de bord** de chaque camion, c'est l'onglet Metrics et la Spark UI. Le **garagiste** répare une pièce (Repair run), relance la tournée (Run now) ou redémarre le moteur (restart du compute). L'**entretien** périodique, c'est `OPTIMIZE` et `VACUUM`. La **boîte noire** envoyée au central, c'est le diagnostic setting vers Log Analytics. La **sirène du central**, c'est l'alerte Azure Monitor. La **facture de carburant** se lit par plaque d'immatriculation : les tags.
- **La question à se poser à l'examen :** « Le problème est-il de **coût**, de **run**, de **performance Spark**, de **table**, ou d'**exploitation Azure** (logs, alertes) ? » Puis : « Quel outil natif le règle sans tout relancer ni tout redimensionner ? »

### Arbre de décision
| L'énoncé dit… | Réponse (pourquoi) |
|---|---|
| « Coût total d'un cluster, VM comprises, dans le portail Azure » | **Cost analysis** groupé par tag `ClusterId` ou tag custom (seule vue avec l'infrastructure) |
| « Les VM des clusters issus d'un pool n'ont pas le tag d'équipe » | Mettre le tag sur le **pool** (les tags du compute ne vont pas sur les VM d'un pool) |
| « Empêcher les clusters chers et oubliés » | **Compute policy** : `dbus_per_hour`, `autotermination_minutes` fixe, tags obligatoires |
| « Une tâche sur cinq a échoué, bug corrigé » | **Repair run** (relance la tâche et ses dépendantes avec le code actuel) |
| « Job mono-tâche en échec » | **Run now** (le repair exige deux tâches) |
| « Stopper tous les runs d'un job, file d'attente comprise » | `databricks jobs cancel-all-runs --job-id N --all-queued-runs` |
| « Job continu bloqué en exponential backoff » | **Restart run** |
| « Nouvelle conf Spark ou compute de streaming lancé il y a des mois » | **Restart** du compute (réglages appliqués, images à jour) |
| « Un seul nœud chargé, Max ≫ médiane dans un stage » | **Skew** : AQE skew join, broadcast, salting ; pas un restart |
| « Notebook serverless lent, pas de Spark UI » | **Query profile** (*See performance*) et ses insights |
| « Milliers de petits fichiers, requêtes lentes » | `OPTIMIZE` (ou Predictive Optimization sur une table managée) |
| « Capacité ADLS qui grossit, tables externes stables » | `VACUUM` planifié (PO ne couvre pas l'externe) ; vérifier le **soft delete** |
| « Centraliser l'audit des workspaces dans Azure Monitor » | **Diagnostic setting** (plan Premium) → Log Analytics |
| « Envoyer l'audit en continu à un SIEM » | Diagnostic setting → **Event Hubs** |
| « Alerte Azure Monitor à chaque job en échec » | **Log search alert** sur `DatabricksJobs` (`runFailed`), stateless, action group |
| « Prévenir si le workspace Azure Databricks est supprimé » | **Activity log alert** `Microsoft.Databricks/workspaces/delete` |

## Fiches détaillées par sujet
- [Consommation du compute et coûts sur Azure](06-supervision-optimisation/01-consommation-couts-azure.md) — DBU et VM, onglet Metrics, tags par défaut et propagation, compute policies, auto-termination, autoscaling, spot, pools, budgets, préachat DBCU
- [Run, stop, repair, restart](06-supervision-optimisation/02-run-stop-repair-restart.md) — lire la cause, Run now, Cancel, Repair run, Restart run, restart / terminate / delete / resize d'un compute, goulots de ressources, vu d'ADF
- [OPTIMIZE et VACUUM : performance et coût du stockage ADLS](06-supervision-optimisation/03-optimize-vacuum-adls.md) — syntaxe, FULL / LITE, dimensionnement, tables managées ou externes, Predictive Optimization, soft delete et lifecycle ADLS
- [Diagnostic settings et Log Analytics](06-supervision-optimisation/04-log-analytics.md) — prérequis, portail, CLI, PowerShell, catégories et tables `Databricks*`, KQL, verbose audit logs, compute log delivery, Logs Ingestion API
- [Alertes Azure Monitor](06-supervision-optimisation/05-alertes-azure-monitor.md) — quel signal pour quel type d'alerte, log search alert pas à pas, stateful ou stateless, CLI, activity log alert, Azure Monitor ou alerte native

## Déjà vu dans DE Associate, DE Pro ou AZ-104
| Objectif du programme | Où réviser | Ce qui change pour la DP-750 |
|---|---|---|
| Monitor and manage cluster consumption | [DE Associate — Coûts](../../01-databricks-de-associate/topics/01-platform/05-couts.md), [DE Pro — Leviers de coût](../../02-databricks-de-professional/topics/05-cost-performance/07-couts.md), [DE Pro — Tables système](../../02-databricks-de-professional/topics/04-monitoring-alerting/01-tables-systeme.md) | Facture Azure (VM dans le groupe managé), tags vers Cost analysis, policies `azure_attributes`, DBCU |
| Monitor and manage cluster consumption (budgets Azure) | [AZ-104 — Coûts, budgets, Advisor](../../04-az-104/topics/01-identites-gouvernance/04-couts.md) | Budget Azure (facture réelle) ou budget Databricks (prix catalogue) |
| Troubleshoot and repair issues in Lakeflow Jobs | [DE Associate — Lakeflow Jobs UI](../../01-databricks-de-associate/topics/06-troubleshooting-optimization/01-lakeflow-jobs-ui.md), [DE Pro — Repair run](../../02-databricks-de-professional/topics/08-debugging-deploying/03-repair-run.md), [DE Pro — API, CLI, SDK](../../02-databricks-de-professional/topics/04-monitoring-alerting/02-api-cli-sdk.md) | Cancel / cancel-all, Restart run d'un job continu, rerun ADF vs repair |
| Troubleshoot and repair issues in Apache Spark jobs and notebooks | [DE Associate — Dépannage du compute](../../01-databricks-de-associate/topics/06-troubleshooting-optimization/05-troubleshooting-compute.md), [DE Pro — Diagnostic](../../02-databricks-de-professional/topics/08-debugging-deploying/01-diagnostic.md), [DE Pro — Erreurs classiques](../../02-databricks-de-professional/topics/08-debugging-deploying/02-erreurs.md) | Restart du compute (images, conf, cache), resize, quotas Azure, spot évincés |
| Investigate caching, skewing, spilling, shuffle (DAG, Spark UI, query profile) | [DE Associate — Spark UI et query profile](../../01-databricks-de-associate/topics/06-troubleshooting-optimization/02-spark-ui.md), [DE Pro — Query profile](../../02-databricks-de-professional/topics/05-cost-performance/06-query-profile.md), [DE Pro — Caches](../../02-databricks-de-professional/topics/05-cost-performance/05-cache.md) | Rien de propre à Azure : même méthode ; vocabulaire « DAG » du programme |
| Optimize Delta tables (OPTIMIZE, VACUUM) | [DE Associate — Delta Lake](../../01-databricks-de-associate/topics/01-platform/02-delta-lake.md), [DE Associate — Liquid Clustering](../../01-databricks-de-associate/topics/06-troubleshooting-optimization/03-liquid-clustering.md), [DE Associate — Predictive Optimization](../../01-databricks-de-associate/topics/06-troubleshooting-optimization/04-predictive-optimization.md), [DE Pro — Layout](../../02-databricks-de-professional/topics/05-cost-performance/02-layout.md) | Coût ADLS (soft delete, lifecycle), tables externes sans PO, dimensionner `VACUUM` |
| Implement log streaming by using Log Analytics | [AZ-104 — Azure Monitor et Log Analytics](../../04-az-104/topics/05-monitoring-sauvegarde/01-azure-monitor.md) | Catégories et tables `Databricks*`, Premium, `RequestParams` en JSON |
| Configure alerts by using Azure Monitor | [AZ-104 — Alertes et action groups](../../04-az-104/topics/05-monitoring-sauvegarde/02-alertes.md), [DE Pro — Alertes SQL](../../02-databricks-de-professional/topics/04-monitoring-alerting/04-alertes-sql.md), [DE Pro — Jobs UI et notifications](../../02-databricks-de-professional/topics/04-monitoring-alerting/05-jobs-ui.md) | Choisir entre Azure Monitor et l'alerte native ; latence des diagnostic logs |

## Ce qu'il faut maîtriser

### 1. Consommation du compute (*Monitor and manage cluster consumption*)
| Pour… | Outil | À retenir |
|---|---|---|
| Voir la charge d'un compute classique | Onglet **Metrics** | Collecte par minute, **30 jours**, vues Hardware / Spark / GPU, filtre *By node* |
| Voir la charge d'un compute serverless | **Query insights**, query profile | Pas d'onglet Metrics |
| Coût en DBU par job, tag, warehouse | `system.billing.usage` ⨝ `list_prices` | Prix catalogue ; détail DE Pro |
| Coût total Azure (DBU + VM + disques) | **Cost analysis** par tag | Tags par défaut : `Vendor`, `ClusterId`, `ClusterName`, `Creator`, `JobId`, `RunName` |
| Alerte de dépense | Budget Databricks (4 seuils, prix catalogue, délai jusqu'à 24 h) ou budget Azure | Les deux **notifient**, aucun n'arrête le compute |

- **Propagation des tags** vers les VM : workspace + compute, ou workspace + **pool** si le compute vient d'un pool. Conflit avec un tag par défaut : préfixe `x_`. **50 tags** au plus par ressource Azure. Un changement s'applique au **restart**.
- **Serverless** : pas de VM ; attribution par **serverless usage policies** (tags dans `billing.usage`).
- **Leviers** : job compute en production ; auto-termination **10 à 43 200 min** (`0` = jamais) ; autoscaling optimisé (Premium : réduction après 40 s sur un job compute, 150 s sur un all-purpose) ; spot avec **driver on-demand** ; pools (pas de DBU pour les instances inactives, **mais VM payées**) ; Photon.
- **Compute policies** : `dbus_per_hour` (plafond horaire), `autotermination_minutes`, `autoscale.max_workers`, `azure_attributes.availability` (`ON_DEMAND_AZURE`, `SPOT_AZURE`, `SPOT_WITH_FALLBACK_AZURE`), `azure_attributes.first_on_demand`, `custom_tags.*`, `cluster_type`.
- **Préachat DBCU** (1 ou 3 ans) : DBU seulement, tous workloads, ni annulation ni échange.

### 2. Lakeflow Jobs : run, stop, repair, restart
| Geste | UI | CLI | Effet |
|---|---|---|---|
| Run | Run now (with different parameters) | `databricks jobs run-now JOB_ID` | Nouveau run complet |
| Stop | Cancel | `databricks jobs cancel-run RUN_ID` | Annulation **asynchrone** |
| Stop tout | — | `databricks jobs cancel-all-runs --job-id N [--all-queued-runs]` | N'empêche pas les runs futurs |
| Repair | Repair run | `databricks jobs repair-run RUN_ID --rerun-all-failed-tasks` | Tâches non réussies + dépendantes, réglages **actuels** |
| Restart (continu) | Restart run | — | Annule, remet à zéro le backoff, relance |

- Repair : **2 tâches** minimum, graphe inchangé, pas d'itération de `For each`, chaque tâche repart **du début** (écritures idempotentes).
- `run-now`, `cancel-run`, `repair-run` attendent la fin (**20 min** par défaut) sauf `--no-wait`. `jobs submit` : run unique, non enregistré, **sans retry**.
- Lire la cause : matrix view → *Task run details* → event log du compute (60 jours) → driver logs (lisibles par **CAN MANAGE** par défaut).
- ADF : *Rerun from failed activity* relance l'activité, donc **tout** le job Databricks ; pour une seule tâche, **Repair run**. ADF garde **45 jours** de runs.

### 3. Spark : tuning, goulots de ressources, restart du compute
| Symptôme | Levier | Restart ? |
|---|---|---|
| CPU saturé partout | Plus de workers, VM plus grosses, Photon | Non |
| Skew (un nœud, Max ≫ médiane) | AQE skew join, broadcast, salting | Non |
| Spill | Plus de partitions, mémoire par cœur, filtrer tôt | Non |
| OOM du driver (`collect`, `toPandas`) | Code distribué, driver plus gros | Non |
| Nœuds perdus | Spot évincé (decommissioning) ou OOM d'executor | Non |
| Conf Spark, tags, init script modifiés | Appliquer la configuration | **Oui** |
| Compute de longue durée (streaming) | Prendre les images à jour | **Oui, planifié** |
| Données périmées après `VACUUM` (disk cache) | Vider le cache | **Oui** |

- Restart : même `cluster_id`, librairies réinstallées, notebooks rattachés ; état Spark, cache et **historique Spark UI** perdus.
- `databricks clusters delete` **termine** (config gardée 30 jours) ; `permanent-delete` supprime. **Resize** change les workers sans restart ; tout autre edit d'un compute en marche le redémarre.

### 4. DAG, Spark UI et query profile : cache, skew, spill, shuffle
- Démarche : **jobs timeline → stage le plus long → skew ou spill → I/O → autres causes**. Le **DAG** (onglet SQL / DataFrame, ou graphe du query profile) montre les `Exchange` (shuffle), le type de jointure et les nœuds AQE.
- **Skew** : Summary Metrics (Max ≫ médiane) ; AQE corrige les jointures, pas les `groupBy` (salting).
- **Spill** : colonnes *Spill (Memory / Disk)* du stage ; plus de partitions (`spark.sql.shuffle.partitions = auto`), plus de mémoire par cœur.
- **Shuffle** : broadcast de la petite table (seuil AQE 30 Mo), filtrer avant la jointure, retirer les `repartition` inutiles.
- **Cache** : disk cache automatique (SSD, invalidé si un fichier change) ≠ `df.cache()` manuel (figé, à `unpersist()`) ≠ result cache des warehouses. Sur serverless, `cache()` matérialise un snapshot.
- **Serverless et SQL warehouses** : pas de Spark UI, **query profile** et performance insights.
- Détails : fiches DE Associate (Spark UI) et DE Pro (Query profile, Caches) listées plus haut.

### 5. Optimiser les tables Delta : OPTIMIZE et VACUUM
```sql
OPTIMIZE cat.sch.orders;                          -- compaction (~1 Go par fichier), idempotente
OPTIMIZE cat.sch.orders ZORDER BY (customer_id);  -- seulement sans liquid clustering
OPTIMIZE cat.sch.events FULL;                     -- reclusterise tout (DBR 16.0+)
VACUUM cat.sch.orders DRY RUN;                    -- prévisualise
VACUUM cat.sch.orders LITE;                       -- via le journal (DBR 16.4 LTS+, Public Preview)
ALTER TABLE cat.sch.orders SET TBLPROPERTIES ('delta.deletedFileRetentionDuration' = '30 days');
```
- `OPTIMIZE` accélère la lecture mais **ajoute** des fichiers jusqu'au `VACUUM` ; `VACUUM` réduit la capacité ADLS. Rétention par défaut **7 jours** ; pas de clause `RETAIN` dans la syntaxe documentée.
- **Predictive Optimization** : `OPTIMIZE`, `VACUUM`, `ANALYZE` automatiques, **tables managées UC seulement**, jamais de `ZORDER`. Elle est activée par défaut pour les comptes créés depuis le 11 nov. 2024. Derrière un pare-feu de stockage, il faut la connectivité privée serverless (`PRIVATE_LINK_SETUP_ERROR`).
- Tables **externes** sur ADLS : job planifié. Compute `VACUUM` : 1 à 4 workers de 8 cœurs, driver de 8 à 32 cœurs ; les suppressions sont faites par le **driver**.
- ADLS : le **soft delete** garde, et facture, les fichiers supprimés pendant sa rétention. Ne jamais gérer les fichiers d'une table Delta par une règle de **lifecycle**.

### 6. Log streaming vers Log Analytics
```bash
az monitor diagnostic-settings create --name dbx-to-law \
  --resource "$DBX_ID" --workspace "$LAW_ID" \
  --logs '[{"category":"jobs","enabled":true},{"category":"clusters","enabled":true}]'
```
- Diagnostic setting sur `Microsoft.Databricks/workspaces` : plan **Premium**, rôle Owner ou Contributor. Destinations : **Log Analytics** (KQL, alertes), **Storage** (archive + lifecycle), **Event Hubs** (streaming vers un SIEM).
- Tables : `DatabricksJobs`, `DatabricksClusters`, `DatabricksUnityCatalog`, `DatabricksNotebook`, `DatabricksSecrets`, `DatabricksSQL`… `RequestParams` est une **chaîne JSON** (`parse_json`) ; les actions automatiques sont signées `System-User`.
- Latence typique **15 min**, sans garantie. Pas d'événements de **niveau compte** (account console ; la catégorie `accounts` ne couvre que les connexions et utilisateurs **du workspace**) ; Databricks recommande `system.access.audit` pour l'audit complet.
- **Verbose audit logs** (Settings → Advanced) : texte des commandes (`runCommand`, `commandSubmit`).
- Logs Spark (stdout, stderr, log4j) : **compute log delivery** vers un volume UC, toutes les **5 min**. Logs applicatifs custom : **Logs Ingestion API** (DCR, table `_CL`, rôle *Monitoring Metrics Publisher*).

```kusto
DatabricksJobs
| where TimeGenerated > ago(1h) and ActionName == "runFailed"
| extend p = parse_json(RequestParams)
| project TimeGenerated, JobId = tostring(p.jobId), TaskKey = tostring(p.taskKey), RunId = tostring(p.runId)
```

### 7. Alertes Azure Monitor
| Signal | Type d'alerte |
|---|---|
| Job, compute, droits UC (tables `Databricks*`) | **Log search alert** (KQL) |
| Suppression ou modification ARM du workspace | **Activity log alert** (stateless) |
| Panne Azure Databricks dans la région | Service Health |
| Échec du pipeline ADF qui orchestre | **Metric alert** *Failed pipeline runs* > 0 |
| Facture Azure | Budget Cost Management + action group |

- Log search alert : scope = workspace Log Analytics ; mesure *Table rows* ou colonne numérique ; **6 dimensions** au plus ; fréquence **1 min à 24 h** ; lecture limitée à **2 jours** ; Sev0 à Sev4 ; managed identity **Reader** sur le workspace.
- **Stateful** (auto-résolution, défaut) : une notification jusqu'à la résolution. **Stateless** (`--auto-mitigate false`) : une alerte à chaque évaluation qui remplit la condition.
- CLI : `az monitor scheduled-query create` (extension), `az monitor action-group create`, `az monitor activity-log alert create`.
- Choix : notification du job pour prévenir **vite** le propriétaire ; alerte SQL pour une condition sur des **données** ; Azure Monitor pour l'**exploitation centralisée** (ITSM, astreinte, corrélation avec ADF, Event Hubs, stockage).

## Mind map
```mermaid
mindmap
  root((Supervision et optimisation))
    Consommation
      Deux factures DBU et VM
      Tags par défaut et custom
        Pool sans tags du compute
      Policies dbus_per_hour
      Spot avec driver on-demand
      Onglet Metrics 30 jours
    Runs et compute
      Run now
      Cancel et cancel-all
      Repair run dès deux tâches
      Restart run du job continu
      Restart du compute
    Performance Spark
      Spark UI en classique
      Query profile en serverless
      Skew spill shuffle
      Cache disque et cache Spark
    Tables Delta
      OPTIMIZE vers 1 Go
      VACUUM 7 jours
        FULL ou LITE
      PO pour les tables managées
      Soft delete ADLS
    Log Analytics
      Diagnostic settings Premium
      Tables Databricks en KQL
      Event Hubs pour un SIEM
      Compute log delivery
      Verbose audit logs
    Alertes Azure Monitor
      Log search alert
      Action groups
      Stateless pour chaque échec
      Activity log alert
      Notification native plus rapide
```

## Cheat codes
- **« Le plus petit geste qui corrige la cause. »**
  Une tâche en échec → Repair ; un réglage à appliquer → restart ; un skew → code ; un petit fichier → `OPTIMIZE` ; jamais « plus de workers » par réflexe.
- **« DBU chez Databricks, VM chez Azure, tags pour recoller. »**
  `billing.usage` donne les DBU ; Cost analysis donne la facture complète, ventilée par tags.
- **« Pool : le tag du compute reste au vestiaire. »**
  Sur un compute issu d'un pool, seuls les tags du workspace et du pool arrivent sur les VM.
- **« `delete` termine, `permanent-delete` supprime. »**
  En CLI et API, `clusters delete` arrête le compute ; sa configuration reste 30 jours.
- **« OPTIMIZE pour lire, VACUUM pour payer moins. »**
  `OPTIMIZE` ajoute des fichiers réécrits ; seul `VACUUM` libère la capacité ADLS (après le soft delete).
- **« Externe = maintenance à la main. »**
  Predictive Optimization ne touche que les tables managées UC.
- **« Diagnostic setting d'abord, alerte ensuite. »**
  Sans diagnostic setting (Premium), les tables `Databricks*` sont vides et la log search alert ne voit rien.
- **« Un email par échec : stateless. »**
  Une règle stateful ne renotifie pas avant d'être résolue.

### Chiffres à connaître
| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 15 min | Latence typique des diagnostic logs Databricks | Un quart d'heure de retard sur la sirène |
| 5 min | Livraison de la compute log delivery (archivage horaire) | |
| 30 j | Historique de l'onglet Metrics ; configuration d'un compute arrêté | Un mois |
| 60 j | Event log du compute ; runs dans l'UI et l'API | |
| 45 j | Historique des runs dans ADF | |
| 10 à 43 200 min | Plage de l'auto-termination (`0` = désactivée) | De 10 min à 30 jours |
| 40 s / 150 s | Sous-utilisation avant réduction (autoscaling optimisé) : job compute / all-purpose | |
| 100 | Computes épinglés au plus | |
| 50 | Tags au plus par ressource Azure | |
| 1 h | Propagation d'un tag de workspace | |
| 5 To | Disque local maximal par VM (autoscaling local storage) | |
| 2 tâches | Minimum pour un Repair run | |
| 20 min | Attente par défaut de `run-now`, `cancel-run`, `repair-run` (CLI) | |
| 2 Mo | `runOutput` d'une activité ADF Notebook | |
| 1 Go | Taille cible d'`OPTIMIZE` (`maxFileSize`) | |
| 7 j / 30 j | Rétention `VACUUM` / rétention du journal (prérequis de `LITE`) | Une semaine, un mois |
| 1–4 workers, driver 8–32 cœurs | Compute recommandé pour `VACUUM` | |
| 10 000 fichiers / 30 min | Seuils au-delà desquels on agrandit le compute de `VACUUM` | |
| 100 Ko | Troncature de `RequestParams` | |
| 1 min à 24 h | Fréquence d'une log search alert | |
| 6 | Dimensions d'une log search alert | |
| 2 j | Données lues au plus par une log search alert | |
| Sev0 à Sev4 | Sévérités (défaut CLI : 2) | |
| 1 ou 3 ans | Durée d'un préachat DBCU | |
| 4 | Seuils d'un budget Databricks | |

## Pièges d'examen
- Chercher le coût des **VM** dans `system.billing.usage` : il donne des DBU ; la facture complète est dans Cost analysis.
- Croire qu'un **pool** inactif ne coûte rien : pas de DBU, mais les VM sont facturées.
- Répondre **Repair run** pour un job mono-tâche, ou croire qu'il reprend une tâche en cours de route : elle repart du début.
- Redémarrer un compute pour un **skew** ou un **spill** ; ajouter des workers pour un **OOM du driver**.
- Confondre `clusters delete` (terminer) et `permanent-delete` (supprimer).
- Chercher la Spark UI d'un notebook **serverless** : c'est le query profile.
- Attendre que Predictive Optimization maintienne une table **externe**, ou fasse un `ZORDER`.
- Croire qu'`OPTIMIZE` réduit le stockage, ou que `VACUUM` vide le `_delta_log`.
- Oublier le **soft delete** ADLS quand la capacité ne baisse pas après `VACUUM`.
- Configurer une alerte Azure Monitor sans **diagnostic setting**, ou sur un workspace **Standard**.
- Attendre des événements **de compte** dans Log Analytics : ils sont dans `system.access.audit`.
- Choisir **Storage** pour du streaming vers un SIEM : c'est Event Hubs.
- Laisser une log search alert **stateful** quand on veut un email par échec.
- Répondre « Azure Monitor » pour une condition sur une table (KPI, lignes rejetées) : c'est une alerte SQL Databricks.

## Lab guidé
**Durée** : 2 h, réparties sur deux jours (Log Analytics et Cost analysis ont du retard). **Environnement** : abonnement Azure, workspace **Azure Databricks Premium** avec Unity Catalog et serverless, Azure CLI 2.54+ et Databricks CLI authentifiés (`az login`, `databricks auth login`). Remplacer `<catalog>` par un catalogue où vous avez `CREATE SCHEMA`.

**Coût à surveiller** : un petit compute classique (le plus petit type proposé, 1 worker) pendant environ 1 h, quelques runs serverless, quelques Mo ingérés dans Log Analytics. Comptez quelques euros. Mettez l'auto-termination à 15 min et faites le nettoyage final.

### A. Log Analytics, diagnostic setting et action group (15 min)
1. Créer le groupe de ressources et le workspace Log Analytics :
```bash
az group create -n rg-dp750-lab06 -l westeurope
az monitor log-analytics workspace create -g rg-dp750-lab06 -n law-dp750-lab06
LAW_ID=$(az monitor log-analytics workspace show -g rg-dp750-lab06 -n law-dp750-lab06 --query id -o tsv)
DBX_ID=$(az resource show -g <rg-du-workspace> -n <nom-du-workspace> \
  --resource-type Microsoft.Databricks/workspaces --query id -o tsv)
```
2. Créer le diagnostic setting :
```bash
az monitor diagnostic-settings create --name dbx-to-law --resource "$DBX_ID" --workspace "$LAW_ID" \
  --logs '[{"category":"jobs","enabled":true},{"category":"clusters","enabled":true},{"category":"unityCatalog","enabled":true}]'
```
   👉 **Attendu** : le setting apparaît dans le portail (workspace → Monitoring → Diagnostic settings). En cas d'erreur `microsoft.insights` : `az provider register --namespace microsoft.insights`, puis recommencer.
3. Créer l'action group (confirmer l'email reçu) :
```bash
az monitor action-group create -g rg-dp750-lab06 -n ag-lab06 --short-name lab06 --action email moi <votre-email>
AG_ID=$(az monitor action-group show -g rg-dp750-lab06 -n ag-lab06 --query id -o tsv)
```

### B. Job en échec, Repair run, Cancel (20 min)
4. Dans le workspace, dossier `lab06`, créer deux notebooks Python :
   - `lab06_prepare` : `print("prepare OK")` ;
   - `lab06_load` :
```python
dbutils.widgets.text("fail", "false")
if dbutils.widgets.get("fail") == "true":
    raise Exception("Échec volontaire du lab 06")
print("load OK")
```
5. Créer `lab06_job.json` (tâches sans compute = serverless), puis le job :
```json
{
  "name": "lab06_job",
  "tags": {"team": "lab06"},
  "parameters": [{"name": "fail", "default": "true"}],
  "tasks": [
    {"task_key": "prepare", "notebook_task": {"notebook_path": "/Workspace/Users/<vous>/lab06/lab06_prepare"}},
    {"task_key": "load", "depends_on": [{"task_key": "prepare"}],
     "notebook_task": {"notebook_path": "/Workspace/Users/<vous>/lab06/lab06_load"}}
  ]
}
```
```bash
databricks jobs create --json @lab06_job.json          # note le job_id
databricks jobs run-now <job_id>                       # attend la fin : échec de load
databricks jobs list-runs --job-id <job_id> -o json    # note le run_id
```
   👉 **Attendu** : `prepare` réussi, `load` en échec, avec le message dans *Task run details*.
6. Réparer en surchargeant le paramètre :
```bash
databricks jobs repair-run --json '{"run_id": <run_id>, "rerun_all_failed_tasks": true, "job_parameters": {"fail": "false"}}'
```
   👉 **Attendu** : seule `load` est relancée et réussit ; la matrix view montre le même run réparé.
7. Lancer un run sans attendre, puis l'annuler : `databricks jobs run-now <job_id> --no-wait`, puis `databricks jobs cancel-all-runs --job-id <job_id> --all-queued-runs`. 👉 **Attendu** : run *Canceled*.

### C. Compute classique : Metrics, tags, restart (20 min)
8. Compute → **Create compute** : 1 worker, plus petit type proposé, auto-termination **15 min**, tag `team = lab06`. Dans un notebook attaché :
```python
spark.range(0, 200_000_000).selectExpr("id % 1000 AS k").groupBy("k").count().collect()
```
9. Onglet **Metrics** : vues Hardware puis Spark (*Total shuffle read / write*, *Active tasks*), filtre **By node**. Onglet **Spark UI** : le stage du `groupBy` et son `Exchange` dans le DAG.
10. Redémarrer et lire l'event log :
```bash
databricks clusters restart <cluster_id>
databricks clusters events <cluster_id> --order DESC --page-size 10 -o json
```
   👉 **Attendu** : événements de redémarrage ; la Spark UI ne montre plus le stage d'avant.

### D. OPTIMIZE et VACUUM (15 min)
11. Créer une table fragmentée :
```python
spark.sql("CREATE SCHEMA IF NOT EXISTS <catalog>.lab06")
for i in range(40):
    (spark.range(i * 1000, (i + 1) * 1000)
          .selectExpr("id", "CAST(id % 10 AS INT) AS k", "current_timestamp() AS ts")
          .write.mode("append").saveAsTable("<catalog>.lab06.events"))
```
12. Mesurer, compacter, mesurer :
```sql
DESCRIBE DETAIL <catalog>.lab06.events;   -- numFiles
OPTIMIZE <catalog>.lab06.events;
DESCRIBE DETAIL <catalog>.lab06.events;   -- numFiles réduit
VACUUM <catalog>.lab06.events DRY RUN;    -- rien : les fichiers retirés ont moins de 7 jours
DESCRIBE HISTORY <catalog>.lab06.events;  -- WRITE..., OPTIMIZE, opérations automatiques éventuelles
```
   👉 **Attendu** : `numFiles` passe de plusieurs dizaines à quelques fichiers. Si l'auto compaction ou Predictive Optimization est passée avant vous, l'historique le montre.

### E. KQL et alerte Azure Monitor (20 min, au moins 15 min après la partie B)
13. Portail → workspace Log Analytics → **Logs** :
```kusto
DatabricksJobs
| where TimeGenerated > ago(4h)
| summarize count() by ActionName
```
   👉 **Attendu** : `runNow`, `runStart`, `runFailed`, `repairRun`, `cancelAllRuns`, `runSucceeded`…
14. Puis la requête des échecs (section 6 ci-dessus), et `DatabricksClusters | where ActionName in ("restart", "restartResult")`.
15. Créer l'alerte, puis relancer un échec :
```bash
az monitor scheduled-query create -g rg-dp750-lab06 -n dbx-job-failed --scopes "$LAW_ID" \
  --condition "count 'Failures' > 0" \
  --condition-query Failures="DatabricksJobs | where ActionName == 'runFailed'" \
  --evaluation-frequency 5m --window-size 15m --severity 2 --auto-mitigate false \
  --action-groups "$AG_ID" --description "Lab 06 : run en échec"
databricks jobs run-now <job_id> --no-wait
```
   👉 **Attendu** : un email d'alerte dans les 15 à 30 minutes (livraison des logs + évaluation).

### F. Coûts (le lendemain, 10 min)
16. Portail → **Cost Management** → **Cost analysis**, regrouper par tag `ClusterId` puis `team`. 👉 **Attendu** : les coûts de VM du compute du lab sous `team = lab06` ; les runs serverless n'y ont pas de VM.

### G. Nettoyage
17. Supprimer les objets Databricks :
```bash
databricks jobs delete <job_id>
databricks clusters permanent-delete <cluster_id>
```
```sql
DROP SCHEMA <catalog>.lab06 CASCADE;
```
18. Supprimer les ressources Azure :
```bash
az monitor diagnostic-settings delete --name dbx-to-law --resource "$DBX_ID"
az group delete -n rg-dp750-lab06 --yes      # alerte, action group, Log Analytics
```

## Questions d'entraînement

**Q1.** *(Objective: Monitor and manage cluster consumption to optimize performance and cost)* A team attaches all job clusters to an instance pool to speed up startup. Finance reports that the Azure VMs behind these clusters no longer carry the `CostCenter` tag defined on each cluster, so Cost analysis cannot allocate them. What should the engineer do?
- A. Add the `CostCenter` tag to the instance pool (or to the workspace) instead of relying on cluster tags
- B. Enable Photon so that tags are propagated with the DBU usage
- C. Recreate the clusters with the Clusters API, which propagates custom tags to pool VMs
- D. Query `system.billing.usage` in Cost analysis to read the cluster tags
<details><summary>Réponse</summary>

**A.** Pour un compute créé depuis un pool, seuls les tags du workspace et du pool sont posés sur les VM Azure ; les tags du compute ne vont que dans les rapports d'usage DBU, pour ne pas ralentir les démarrages.
- B : Photon change le moteur et la consommation de DBU, pas la propagation des tags.
- C : la règle de propagation est la même, que le compute soit créé par l'UI ou par l'API.
- D : `system.billing.usage` est une table système Databricks, pas une source de Cost analysis ; elle contient des DBU, pas le coût des VM.
</details>

**Q2.** *(Objective: Monitor and manage cluster consumption to optimize performance and cost)* Data scientists create large all-purpose clusters and forget them overnight. The platform team must cap the hourly cost of any cluster and force clusters to stop after 30 idle minutes, without reviewing each request. What should they configure?
- A. An Azure budget on the managed resource group with an email action
- B. A compute policy with a `dbus_per_hour` range limit and a fixed `autotermination_minutes` of 30, assigned to the data scientists
- C. A Databricks SQL alert on `system.billing.usage` that emails the users every hour
- D. Spot instances with `SPOT_WITH_FALLBACK_AZURE` on every cluster
<details><summary>Réponse</summary>

**B.** La compute policy contraint la création : `dbus_per_hour` plafonne la consommation horaire (driver compris), et un `autotermination_minutes` fixe impose l'arrêt après 30 minutes d'inactivité.
- A : un budget Azure **notifie**, il n'empêche ni ne stoppe rien.
- C : une alerte SQL prévient après coup et les tables billing ont plusieurs heures de retard ; elle ne plafonne rien.
- D : le spot baisse le prix des VM, mais ne limite ni la taille ni la durée de vie des clusters.
</details>

**Q3.** *(Objective: Monitor and manage cluster consumption to optimize performance and cost)* A manager wants the total monthly Azure cost of one classic job cluster, including virtual machines and managed disks. Which source answers directly?
- A. `system.billing.usage` joined to `system.billing.list_prices`
- B. The Metrics tab of the cluster
- C. Azure Cost Management cost analysis, grouped by the `ClusterId` tag
- D. The Databricks budget page in the account console
<details><summary>Réponse</summary>

**C.** Les tags par défaut (`ClusterId`, `ClusterName`, `JobId`…) sont propagés aux ressources Azure et apparaissent dans Cost analysis, qui contient la facture réelle : DBU **et** infrastructure.
- A : on obtient des DBU au prix catalogue, sans les VM ni les disques.
- B : l'onglet Metrics montre la charge (CPU, mémoire), pas un coût.
- D : un budget Databricks suit les DBU au prix catalogue, sans les VM.
</details>

**Q4.** *(Objective: Troubleshoot and repair issues in Lakeflow Jobs, including repair, restart, stop, and run functions)* A nightly job has five tasks. Tasks 1 to 3 succeed after two hours; task 4 fails because of a bug, and task 5 depends on task 4. The engineer fixes the notebook of task 4. What is the most efficient way to complete the run?
- A. Click Run now so that all five tasks run with the fixed code
- B. Use Repair run on the failed run; it reruns task 4 and its dependent task 5 with the current notebook
- C. Restart the job cluster, which resumes task 4 from the failed cell
- D. Create a new job containing only tasks 4 and 5
<details><summary>Réponse</summary>

**B.** Repair run relance, dans le run d'origine, les tâches non réussies et leurs dépendantes, avec les réglages et le code **actuels** : les deux heures des tâches 1 à 3 ne sont pas refaites.
- A : Run now refait les cinq tâches.
- C : un restart de compute ne reprend aucune tâche, et un job compute ne se redémarre pas.
- D : on perd l'historique du run et on duplique la définition ; c'est exactement ce que le repair évite.
</details>

**Q5.** *(Objective: Troubleshoot and repair issues in Lakeflow Jobs, including repair, restart, stop, and run functions)* A misconfigured job was triggered many times by a file arrival trigger. Several runs are active and more are queued. The engineer must stop all of them from a script. Which command fits?
- A. `databricks jobs cancel-run <run_id>`
- B. `databricks jobs delete-run <run_id>`
- C. `databricks jobs cancel-all-runs --job-id <job_id> --all-queued-runs`
- D. `databricks clusters delete <cluster_id>`
<details><summary>Réponse</summary>

**C.** `cancel-all-runs` annule tous les runs actifs du job, et `--all-queued-runs` vide aussi la file d'attente. L'annulation est asynchrone et n'empêche pas de futurs runs : il faut aussi suspendre le trigger.
- A : n'annule qu'un run.
- B : `delete-run` supprime un run **non actif** ; il échoue sur un run actif.
- D : arrêter un cluster ne gère pas les runs en file d'attente et ne s'applique pas au job compute ou au serverless.
</details>

**Q6.** *(Objective: Troubleshoot and repair issues in Lakeflow Jobs, including repair, restart, stop, and run functions)* A continuous streaming job failed several times in a row while an upstream Event Hubs namespace was unavailable. The namespace is back, but the job panel shows it is waiting before the next retry. What should the engineer do to resume immediately?
- A. Use Repair run on the last failed run
- B. Click Restart run in the Job details panel
- C. Increase `max_retries` on the task
- D. Delete the job and recreate it from the bundle
<details><summary>Réponse</summary>

**B.** Après des échecs consécutifs, un job continu passe en exponential backoff. **Restart run** annule le run actif, réinitialise la période de retry et démarre un nouveau run.
- A : le repair vise les tâches non réussies d'un run multi-tâches terminé ; il ne lève pas le backoff d'un job continu.
- C : changer le nombre de retries n'annule pas l'attente en cours.
- D : recréer le job fait perdre l'historique et ne sert à rien : un bouton natif existe.
</details>

**Q7.** *(Objective: Troubleshoot and repair issues in Apache Spark jobs and notebooks, including performance tuning, resolving resource bottlenecks, and cluster restart)* An all-purpose cluster has run a Structured Streaming workload for four months. The engineer also changed a Spark configuration property on it last week, but the change is not in effect. What is the correct action?
- A. Detach and reattach the notebook
- B. Resize the cluster to one more worker
- C. Restart the cluster in a maintenance window; this applies the configuration and picks up the latest images
- D. Run `OPTIMIZE` on the streaming target table
<details><summary>Réponse</summary>

**C.** Une configuration Spark ne s'applique qu'au démarrage du compute, et c'est au client de redémarrer régulièrement les computes de longue durée pour prendre les images à jour. On planifie le redémarrage, car il interrompt le stream et les utilisateurs.
- A : détacher le notebook ne relit pas la configuration du compute.
- B : un resize ajoute un worker sans redémarrer ; la configuration ne change pas.
- D : `OPTIMIZE` agit sur la disposition de la table, pas sur la configuration du compute.
</details>

**Q8.** *(Objective: Troubleshoot and repair issues in Apache Spark jobs and notebooks, including performance tuning, resolving resource bottlenecks, and cluster restart)* A notebook fails with "The spark driver has stopped unexpectedly and is restarting" right after `pdf = big_df.toPandas()` on 300 million rows. Which change resolves the bottleneck?
- A. Double the number of workers
- B. Enable spot instances with fallback
- C. Keep the computation distributed (aggregate or write to a table) or use a larger driver
- D. Restart the cluster before each run
<details><summary>Réponse</summary>

**C.** `toPandas()` rapatrie toutes les lignes sur le **driver**, qui manque de mémoire. Il faut agréger ou écrire en table avant, ou, à défaut, prendre un driver plus gros.
- A : les workers ne soulagent pas la mémoire du driver.
- B : le spot touche le prix des workers, pas la mémoire du driver.
- D : le driver redémarre déjà seul ; le même code refera le même OOM.
</details>

**Q9.** *(Objective: Investigate and resolve caching, skewing, spilling, and shuffle issues by using a Directed Acyclic Graph (DAG), the Spark UI, and query profile)* In the Spark UI, one stage of a join runs 199 tasks in about 20 seconds and one task for 25 minutes; its Summary Metrics show Max input far above the 75th percentile. The cluster's average CPU is low. What is the issue and the first fix to try?
- A. Spill; reduce `spark.sql.shuffle.partitions`
- B. Data skew on the join key; rely on AQE skew join handling (or broadcast the small side, or salt the key)
- C. Undersized cluster; double the workers
- D. Stale disk cache; restart the cluster
<details><summary>Réponse</summary>

**B.** Une tâche démesurée face aux autres (Max ≫ P75) sur une jointure, c'est du skew. L'AQE découpe les partitions déséquilibrées des jointures ; on peut aussi diffuser la petite table ou saler la clé.
- A : le spill se voit dans les colonnes *Spill* ; baisser le nombre de partitions l'aggraverait.
- C : la CPU moyenne est basse et 199 tâches finissent vite : ajouter des workers ne raccourcit pas la tâche géante.
- D : le cache disque n'explique pas une distribution déséquilibrée.
</details>

**Q10.** *(Objective: Optimize Delta tables for performance and cost, including OPTIMIZE and VACUUM commands)* A company stores 200 external Delta tables in ADLS Gen2. Storage cost keeps growing although row counts are stable, and queries on them read thousands of small files. Predictive optimization is enabled for the account. What should the engineer do?
- A. Nothing; predictive optimization will run OPTIMIZE and VACUUM on these tables
- B. Schedule a job that runs `OPTIMIZE` and then `VACUUM` on each external table (or convert them to managed tables)
- C. Add a lifecycle management rule that deletes files older than 7 days in the table folders
- D. Run `OPTIMIZE ... ZORDER BY` only, which also removes old files
<details><summary>Réponse</summary>

**B.** Predictive Optimization ne maintient que les tables **managées** UC. Pour des tables externes, il faut planifier `OPTIMIZE` (petits fichiers) puis `VACUUM` (fichiers non référencés), ou convertir les tables en managées pour que PO s'en charge.
- A : les tables externes sont explicitement exclues de PO.
- C : une règle de lifecycle ignore le journal Delta et peut supprimer des fichiers encore référencés.
- D : `OPTIMIZE` réécrit des fichiers et en **ajoute** ; seul `VACUUM` supprime les anciens.
</details>

**Q11.** *(Objective: Optimize Delta tables for performance and cost, including OPTIMIZE and VACUUM commands)* After running `VACUUM` on large tables, `DESCRIBE HISTORY` shows millions of deleted files, but the storage account capacity does not decrease for two weeks. What is the most likely reason?
- A. `VACUUM` only marks files; `REORG TABLE ... APPLY (PURGE)` must run afterwards
- B. Blob soft delete is enabled on the storage account with a 14-day retention, and soft-deleted data is billed like active data
- C. The `_delta_log` folder still references the files
- D. The disk cache of the cluster still holds the files
<details><summary>Réponse</summary>

**B.** Avec le soft delete, un fichier supprimé reste dans le compte, facturé au même tarif, jusqu'à la fin de la rétention. La capacité ne baisse qu'ensuite.
- A : `VACUUM` supprime physiquement les fichiers ; `REORG ... APPLY (PURGE)` sert à réécrire les fichiers marqués par des deletion vectors, avant le `VACUUM`.
- C : `VACUUM` ne supprime que des fichiers qui ne sont plus référencés par les versions conservées.
- D : le disk cache est sur les SSD des VM, pas dans le compte de stockage.
</details>

**Q12.** *(Objective: Implement log streaming by using Log Analytics in Azure Monitor)* The security team wants the jobs, clusters, and Unity Catalog audit events of 15 Azure Databricks workspaces in one Log Analytics workspace, queried in KQL. Some workspaces are on the Standard plan. What is required?
- A. Install the Azure Monitor Agent on each cluster with an init script
- B. Upgrade the workspaces to Premium, then create a diagnostic setting on each Azure Databricks resource that sends the `jobs`, `clusters`, and `unityCatalog` categories to the Log Analytics workspace
- C. Configure compute log delivery to a Unity Catalog volume on every cluster
- D. Create a Log Analytics data export rule from `system.access.audit`
<details><summary>Réponse</summary>

**B.** Les diagnostic logs Azure Databricks exigent le plan Premium. Le diagnostic setting de chaque ressource envoie les catégories choisies dans les tables `DatabricksJobs`, `DatabricksClusters` et `DatabricksUnityCatalog`. Azure Policy peut l'imposer à grande échelle.
- A : l'agent sur les nœuds collecte des données d'OS, pas l'audit du workspace.
- C : la compute log delivery livre les logs Spark dans un volume, pas l'audit dans Log Analytics.
- D : une data export rule de Log Analytics exporte des tables Log Analytics ; elle ne lit pas une table système Databricks.
</details>

**Q13.** *(Objective: Implement log streaming by using Log Analytics in Azure Monitor)* A SOC uses a third-party SIEM that consumes events from a stream in near real time. Which destination of the Azure Databricks diagnostic setting should the engineer choose?
- A. Archive to a storage account
- B. Send to a Log Analytics workspace only
- C. Stream to an event hub
- D. Compute log delivery to DBFS
<details><summary>Réponse</summary>

**C.** Event Hubs est la destination de streaming des diagnostic settings : le SIEM tiers consomme le flux.
- A : le stockage archive des fichiers ; ce n'est pas un flux.
- B : Log Analytics sert au KQL et aux alertes Azure ; un SIEM tiers ne s'y abonne pas comme à un flux.
- D : la compute log delivery transporte des logs Spark, pas l'audit, et DBFS est un chemin legacy.
</details>

**Q14.** *(Objective: Configure alerts by using Azure Monitor)* Diagnostic logs of a workspace already flow to Log Analytics. The operations team wants an Azure Monitor alert that sends one notification per failed job, with the job ID in the alert, to its existing on-call action group. What should the engineer configure?
- A. A metric alert on the Azure Databricks workspace resource for failed runs
- B. A log search alert on `DatabricksJobs` filtered on `ActionName == "runFailed"`, split by a `JobId` dimension extracted from `RequestParams`, with automatic resolution disabled, linked to the action group
- C. An activity log alert on `Microsoft.Databricks/workspaces/write`
- D. A stateful log search alert on `DatabricksClusters` with a 7-day query range
<details><summary>Réponse</summary>

**B.** L'échec d'un run est un événement d'audit (`runFailed`) dans `DatabricksJobs` : une log search alert le détecte. La dimension `JobId` sépare les alertes par job, et une règle **stateless** notifie à chaque évaluation qui trouve un échec.
- A : le workspace n'expose pas de métrique d'échec de job à Azure Monitor ; le signal est dans les logs.
- C : l'Activity log ne voit que les opérations ARM sur la ressource, pas les runs.
- D : `DatabricksClusters` ne trace pas les runs, une règle stateful ne renotifie pas avant résolution, et la fenêtre lue est plafonnée à 2 jours.
</details>

**Q15.** *(Objective: Configure alerts by using Azure Monitor)* A job owner wants an email within a minute when their job fails. No other team is involved. What is the simplest solution?
- A. A diagnostic setting plus a log search alert evaluated every minute
- B. An `on_failure` email notification on the job (task-level notifications if every retry matters)
- C. An Azure Monitor activity log alert on the workspace
- D. A Databricks budget with an email threshold
<details><summary>Réponse</summary>

**B.** La notification native du job part à la fin du run en échec, sans chaîne de logs. Les notifications du job ne partent pas à chaque retry : pour chaque tentative, il faut des notifications de tâche.
- A : la livraison des diagnostic logs prend souvent jusqu'à 15 minutes, même avec une évaluation à la minute.
- C : l'Activity log ne contient pas les runs.
- D : un budget suit des dépenses, pas des échecs.
</details>

## Auto-test
- [ ] Je sais expliquer les deux composantes du coût d'un cluster classique sur Azure et où lire chacune.
- [ ] Je sais quels tags arrivent sur les VM d'un compute créé depuis un pool, et pourquoi.
- [ ] Je sais écrire une compute policy qui plafonne `dbus_per_hour`, impose l'auto-termination et un tag.
- [ ] Je sais choisir entre Run now, Cancel, cancel-all-runs, Repair run et Restart run, et citer les limites du repair.
- [ ] Je sais quand un restart de compute est utile (configuration, images, cache) et quand il ne sert à rien (skew, spill, OOM du driver).
- [ ] Je sais lire un skew, un spill et un shuffle dans la Spark UI, et où regarder en serverless.
- [ ] Je sais pourquoi `VACUUM` ne fait pas baisser tout de suite la capacité ADLS, et qui maintient une table externe.
- [ ] Je sais créer un diagnostic setting Databricks vers Log Analytics (prérequis, catégories, tables) et écrire la requête KQL des runs en échec.
- [ ] Je sais créer une log search alert stateless avec un action group, et dire quand préférer une notification native.

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/dp-750 — programme officiel, objectifs de la sous-partie *Monitor, troubleshoot, and optimize workloads*
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/usage-detail-tags — tags par défaut, propagation, pools, limites
- https://learn.microsoft.com/en-us/azure/databricks/compute/cluster-metrics — onglet Metrics, 30 jours, serverless = query insights
- https://learn.microsoft.com/en-us/azure/databricks/compute/configure — autoscaling, spot, auto-termination, compute log delivery
- https://learn.microsoft.com/en-us/azure/databricks/admin/clusters/policy-definition — attributs de policy (`dbus_per_hour`, `azure_attributes`, `custom_tags`)
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/budgets — budgets Databricks
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepay-databricks-reserved-capacity — préachat DBCU
- https://learn.microsoft.com/en-us/azure/databricks/jobs/repair-job-failures — diagnostic, Repair run, Restart run d'un job continu
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/cli/reference/jobs-commands — `run-now`, `cancel-run`, `cancel-all-runs`, `repair-run`
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/cli/reference/clusters-commands — `restart`, `delete`, `permanent-delete`, `resize`, `events`
- https://learn.microsoft.com/en-us/azure/databricks/compute/clusters-manage — restart, images à jour, 30 jours, event log, driver logs
- https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/delta-optimize — syntaxe d'`OPTIMIZE`
- https://learn.microsoft.com/en-us/azure/databricks/tables/operations/vacuum — `VACUUM`, FULL / LITE, dimensionnement
- https://learn.microsoft.com/en-us/azure/databricks/optimizations/predictive-optimization — Predictive Optimization
- https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-blob-overview — soft delete et facturation
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/audit-log-delivery — diagnostic settings Azure Databricks
- https://learn.microsoft.com/en-us/azure/azure-monitor/reference/supported-logs/microsoft-databricks-workspaces-logs — catégories et tables `Databricks*`
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/audit-logs — événements `jobs` et `clusters`
- https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-create-log-alert-rule — log search alerts
- https://learn.microsoft.com/en-us/cli/azure/monitor/scheduled-query — `az monitor scheduled-query create`
- https://learn.microsoft.com/en-us/azure/data-factory/monitor-visually — reruns ADF
- https://learn.microsoft.com/en-us/azure/data-factory/monitor-data-factory — 45 jours, alerte *Failed pipeline runs*
