# Journalisation d'audit sur Azure — DP-750
> Fiche détaillée du sujet « Audit » de [02 — Sécurité et gouvernance Unity Catalog](../02-securite-gouvernance.md). Objectif(s) officiel(s) : **Configure audit logging**.

## L'essentiel en 5 lignes
- Principe : deux canaux pour les mêmes événements, la table système **`system.access.audit`** (recommandée) et les **diagnostic settings** Azure Monitor du workspace.
- Diagnostic settings : **Premium plan**, une configuration **par workspace**, destinations **Log Analytics**, **Storage account**, **Event Hubs**, une catégorie par service.
- Tables Log Analytics `Databricks*` : `DatabricksUnityCatalog`, `DatabricksSecrets`, `DatabricksJobs`, `DatabricksClusters`, `DatabricksAccounts`…
- Latence typique **15 minutes**, sans garantie ; `requestParams` tronqué au-delà de **100 Ko** ; actions automatiques signées `System-User`.
- **Verbose audit logs** (workspace admin, onglet *Advanced*) ajoutent le **texte** des commandes de notebook et des requêtes SQL.

## Deux canaux, un même contenu
| | `system.access.audit` | Diagnostic settings (Azure Monitor) |
|---|---|---|
| Où | Table système UC, requêtable en SQL | Log Analytics (KQL), Storage (JSON), Event Hubs (flux) |
| Périmètre | Tous les workspaces du compte dans la région + événements de compte | **Un workspace** par configuration |
| Activation | Schéma système à activer par un account admin, puis grants `SELECT` | Portail Azure → workspace → *Monitoring → Diagnostic settings* |
| Rétention | **395 jours** par défaut (réglable par un account admin) | Celle de la destination : rétention de table Log Analytics, *lifecycle management* du stockage |
| Statut | Public Preview (relevé du dépôt, décembre 2026) | Fonction Azure Monitor standard |
| Recommandé pour | Analyse dans Databricks, alertes SQL, dashboards | **SIEM** (Microsoft Sentinel via Log Analytics, outil tiers via Event Hubs), alertes Azure Monitor, conformité centralisée Azure |

- Databricks **recommande la table système** et « déconseille fortement » de sortir les logs d'audit de la plateforme : ils contiennent des données sensibles. Si on les exporte, leur sécurité est à notre charge.
- Le schéma, les colonnes et les requêtes de `system.access.audit` sont détaillés dans [DE Associate — Audit et lineage](../../../01-databricks-de-associate/topics/07-governance-security/06-audit-et-lineage.md) et [DE Pro — Tables système](../../../02-databricks-de-professional/topics/04-monitoring-alerting/01-tables-systeme.md).

## Configurer les diagnostic settings du workspace
### Prérequis
- Workspace en **Premium**.
- Être **Owner**, **Contributor**, ou avoir un rôle personnalisé avec `Microsoft.Databricks/workspaces/assignWorkspaceAdmin/action` sur la ressource workspace.
- Destination existante : workspace Log Analytics, compte de stockage (Resource Manager, general-purpose), ou namespace Event Hubs + event hub.
- Si l'abonnement n'a jamais utilisé Azure Monitor, l'erreur « *not registered to use microsoft.insights* » impose d'enregistrer le resource provider `Microsoft.Insights`.

### Portail
1. Ressource Azure Databricks → *Monitoring* → **Diagnostic settings** → **Turn on diagnostics** (ou *Add diagnostic setting*).
2. Nom, catégories (services) à journaliser, destinations : *Send to Log Analytics*, *Archive to a storage account*, *Stream to an event hub* (plusieurs destinations possibles dans un même setting).
3. *Save*. Les logs arrivent en général sous **15 minutes**.

### CLI et PowerShell
```bash
WS_ID=$(az databricks workspace show -g rg-dp750 -n dbw-dp750 --query id -o tsv)
LAW_ID=$(az monitor log-analytics workspace show -g rg-dp750 -n law-dp750 --query id -o tsv)

az monitor diagnostic-settings create --name diag-audit-dp750 \
  --resource $WS_ID --workspace $LAW_ID \
  --logs '[{"category":"unityCatalog","enabled":true},
           {"category":"secrets","enabled":true},
           {"category":"accounts","enabled":true},
           {"category":"jobs","enabled":true},
           {"category":"clusters","enabled":true}]'

az monitor diagnostic-settings list --resource $WS_ID -o table
```
```powershell
$databricks = Get-AzResource -ResourceGroupName rg-dp750 -ResourceName dbw-dp750 -ResourceType "Microsoft.Databricks/workspaces"
$law = Get-AzResource -ResourceGroupName rg-dp750 -ResourceName law-dp750 -ResourceType "Microsoft.OperationalInsights/workspaces"
New-AzDiagnosticSetting -ResourceId $databricks.ResourceId -WorkspaceId $law.ResourceId -Enabled $true -Name "diag-audit" -Category unityCatalog,secrets
```
- API : `PUT https://management.azure.com/{resourceUri}/providers/microsoft.insights/diagnosticSettings/{name}`.
- Le mécanisme général (destinations, catégories, *category groups*, rétention Log Analytics, KQL) est vu dans [AZ-104 — Azure Monitor](../../../04-az-104/topics/05-monitoring-sauvegarde/01-azure-monitor.md) ; ici on ne retient que ce qui est propre à Databricks.

### Choisir la destination
| Destination | Forme des données | Usage type | Rétention |
|---|---|---|---|
| **Log Analytics workspace** | Tables `Databricks*` requêtables en **KQL** | Investigation, Microsoft Sentinel, alertes Azure Monitor, workbooks | Rétention de la table ou du workspace Log Analytics |
| **Storage account** | Fichiers JSON par catégorie et par heure | Archivage long et peu coûteux, conformité | *Lifecycle management* du compte (tiers cool, archive, suppression) |
| **Event Hubs** | Flux d'événements | SIEM tiers (Splunk, QRadar…) ou traitement en flux | Celle du consommateur |

- Un même diagnostic setting peut viser plusieurs destinations ; on peut aussi créer plusieurs settings par workspace (par exemple un vers Sentinel, un vers l'archive).

### Catégories utiles et tables Log Analytics
| Catégorie | Table Log Analytics | Ce qu'on y voit |
|---|---|---|
| `unityCatalog` | `DatabricksUnityCatalog` | Grants (`updatePermissions`), accès aux tables (`getTable`, `generateTemporaryTableCredential`), policies ABAC |
| `secrets` | `DatabricksSecrets` | `createScope`, `putSecret`, `getSecret`, `putAcl`, `deleteAcl`, `listSecrets`… |
| `accounts` | `DatabricksAccounts` | Connexions, gestion des utilisateurs et des groupes |
| `jobs` | `DatabricksJobs` | Création, modification, lancement de jobs |
| `clusters` | `DatabricksClusters` | Création, démarrage, redimensionnement, suppression de clusters |
| `notebook` | `DatabricksNotebook` | Actions sur les notebooks (`runCommand` si verbose) |
| `databrickssql` | `DatabricksSQL` | SQL warehouses (`commandSubmit` / `commandFinish` si verbose) |
| `workspace` | `DatabricksWorkspace` | Paramètres du workspace (dont l'activation des verbose logs) |
| `deltaPipelines` | `DatabricksDeltaPipelines` | Pipelines Lakeflow (ex-DLT) |
| `sqlPermissions` | `DatabricksSQLPermissions` | Table ACL du Hive metastore legacy |
| `dbfs`, `repos`, `gitCredentials`, `globalInitScripts`, `instancePools`, `ssh`, `webTerminal`… | `DatabricksDBFS`, `DatabricksRepos`… | Autres services |

- La référence Azure Monitor liste aussi des catégories **sans table dédiée** (`Apps`, `LineageTracking`, `PredictiveOptimization`, `VectorSearch`…) ; et une colonne *Costs to export* : certaines catégories (dont `unityCatalog`, `databrickssql`) ont un coût d'export, d'autres non (`accounts`, `clusters`, `jobs`, `notebook`, `secrets`, `workspace`).
- Format : JSON avec `ServiceName` et `ActionName` (nommés comme l'API REST), `Identity` (email), `SourceIPAddress`, `RequestParams`, `Response` (`statusCode`, `result`), `RequestId`, `Category`, `OperationName` (ex. `Microsoft.Databricks/jobs/create`).
- Une action longue produit une ligne de requête et une ligne de réponse avec le **même `requestId`**.

### Exemples KQL (Log Analytics)
```kusto
// Qui a modifié des grants Unity Catalog ces 7 derniers jours ?
DatabricksUnityCatalog
| where TimeGenerated > ago(7d)
| where ActionName == "updatePermissions"
| project TimeGenerated, User = tostring(parse_json(Identity).email), SourceIPAddress, RequestParams
| order by TimeGenerated desc

// Lectures de secrets par utilisateur
DatabricksSecrets
| where TimeGenerated > ago(1d) and ActionName == "getSecret"
| summarize n = count() by User = tostring(parse_json(Identity).email)

// Requêtes refusées
DatabricksUnityCatalog
| where tostring(parse_json(Response).statusCode) == "403"
| summarize n = count() by ActionName, bin(TimeGenerated, 1h)
```
- Sur ces requêtes, une **alerte Azure Monitor** (log search alert + action group) prévient l'équipe sécurité ; la configuration des alertes est traitée dans le topic 06.
- Noms de colonnes exacts et type de `Identity` (chaîne JSON ou dynamique) : à vérifier dans le schéma de la table avant d'écrire une alerte.

## Verbose audit logs
- Désactivés par défaut. **Workspace admin** → *Settings* (admin settings) → onglet **Advanced** → **Verbose Audit Logs**.
- Le changement est lui-même audité : catégorie `workspace`, action `workspaceConfKeys`, paramètre `enableVerboseAuditLogs`, valeur `true` / `false`.

| Service | Action | Ajoute |
|---|---|---|
| `notebook` | `runCommand` | Cellule exécutée par un utilisateur : `commandText`, `executionTime`, `status` |
| `jobs` | `runCommand` | Cellule exécutée par un run de job : `jobId`, `runId`, `commandText` |
| `databrickssql` | `commandSubmit` | Requête soumise à un warehouse : `commandText`, `warehouseId` |
| `databrickssql` | `commandFinish` | Requête terminée ou annulée |

- `notebook` / `submitCommand` ne contient `commandText` qu'avec les verbose logs.
- Contrepartie : le texte des requêtes peut contenir des données sensibles (valeurs littérales) ; prévoir l'accès restreint aux logs.

## Ce que l'audit couvre aussi sur Azure
- **Secrets UC** : `getSecret` dans `system.access.audit` (`service_name = 'unityCatalog'`) ; pour un schéma adossé à Key Vault, le **diagnostic setting du Key Vault** (catégorie `AuditEvent`) attribue la lecture au **service credential**, pas à l'utilisateur.
- **OpenSharing** (ex-Delta Sharing) : événements `deltaSharing*`, `createShare`, `updateSharePermissions`, `rotateRecipientToken`… sous `service_name = 'unityCatalog'`. Une table partagée avec historique vers un destinataire Databricks est lue par cloud token : l'événement est alors `generateTemporaryTableCredential`, pas `deltaSharingQueriedTable`. La référence d'audit précise qu'ils **ne sont pas disponibles via les diagnostic settings Azure** : il faut la table système `system.access.audit`. Voir [05 — Stratégie Delta Sharing](05-strategie-delta-sharing.md).
- **Activity log Azure** (plan de contrôle) : création ou suppression de la ressource workspace, changement de SKU, attribution de rôles RBAC. Il ne contient **pas** les actions dans Databricks (lecture d'une table, grant UC).
- **Logs d'accès du stockage ADLS** (`StorageBlobLogs`) : qui a lu les fichiers au niveau Azure, mais l'identité vue est celle de l'access connector, pas de l'utilisateur UC.

## Mettre en place l'audit d'un workspace : ordre recommandé
1. **Account admin** : activer le schéma système `access` et accorder `USE CATALOG system`, `USE SCHEMA system.access` et `SELECT` sur `system.access.audit` au seul groupe sécurité (les logs contiennent des données sensibles).
2. Décider de la rétention : 395 jours par défaut dans la table système ; au-delà, régler la rétention du compte ou exporter.
3. Si l'entreprise centralise dans Azure (Sentinel, alertes Azure Monitor) : créer un **diagnostic setting par workspace** vers un Log Analytics commun, avec au minimum `unityCatalog`, `secrets`, `accounts`, `workspace`, `jobs`, `clusters`.
4. Régler la **rétention des tables** `Databricks*` dans Log Analytics, ou ajouter une destination Storage avec *lifecycle management* pour l'archivage long.
5. Activer les **verbose audit logs** si l'on doit prouver quel code ou quelle requête a tourné, en sachant que le texte peut contenir des données.
6. Restreindre l'accès aux destinations : RBAC sur le workspace Log Analytics et le compte de stockage, comme pour toute donnée sensible.
7. Créer les alertes (Azure Monitor sur Log Analytics, ou alertes SQL sur la table système) : voir [AZ-104 — Alertes](../../../04-az-104/topics/05-monitoring-sauvegarde/02-alertes.md) et le topic 06.
8. Tester : provoquer un `getSecret` et une modification de grant, puis vérifier leur arrivée (compter environ 15 minutes côté Azure).

## Question d'audit → où chercher
| Question | Canal | Service / catégorie | Action |
|---|---|---|---|
| Qui a modifié les droits d'une table ? | Les deux | `unityCatalog` | `updatePermissions` |
| Qui a lu un secret d'un scope ? | Les deux | `secrets` | `getSecret` |
| Qui a changé l'ACL d'un scope ? | Les deux | `secrets` | `putAcl`, `deleteAcl` |
| Qui a créé ou supprimé un scope ? | Les deux | `secrets` | `createScope`, `deleteScope` |
| Quel code a été exécuté dans ce notebook ? | Les deux, verbose activé | `notebook` | `runCommand` |
| Quelle requête SQL a été soumise ? | Les deux, verbose activé | `databrickssql` | `commandSubmit` |
| Qui a activé ou coupé les verbose logs ? | Les deux | `workspace` | `workspaceConfKeys` (`enableVerboseAuditLogs`) |
| Quel destinataire a lu une table partagée ? | **Table système seulement** | `unityCatalog` | `deltaSharingQueriedTable` ou `generateTemporaryTableCredential` |
| Qui a supprimé la ressource workspace ? | **Activity log** Azure | Plan de contrôle | Opération ARM `Microsoft.Databricks/workspaces/delete` (à vérifier) |

## Tableaux de comparaison / de décision

| L'énoncé dit… | Réponse |
|---|---|
| Envoyer l'audit Databricks à Microsoft Sentinel | Diagnostic settings → **Log Analytics** |
| Diffuser l'audit vers un SIEM tiers en quasi temps réel | Diagnostic settings → **Event Hubs** |
| Archiver l'audit 7 ans au moindre coût | Diagnostic settings → **Storage account** + *lifecycle management* |
| Analyser l'audit en SQL dans Databricks, sur tout le compte | `system.access.audit` |
| Savoir quelle requête SQL exacte a tourné | **Verbose audit logs** (`commandSubmit`) ou `system.query.history` |
| Qui a supprimé le workspace ou changé son SKU | **Activity log** Azure |
| Option « Diagnostic settings » absente ou refusée | Workspace en **Standard** : passer en **Premium** |
| Qui a lu le secret X dans un scope | Catégorie `secrets` / table `DatabricksSecrets` |

## Pièges d'examen
- Chercher les grants UC dans l'**Activity log** Azure : il ne voit que le plan de contrôle Azure.
- Configurer un seul diagnostic setting en pensant couvrir **tous** les workspaces : c'est par ressource workspace.
- Oublier que les diagnostic settings exigent le **Premium plan**.
- Croire que la livraison est instantanée : 15 minutes en général, **sans garantie**.
- Activer les verbose logs depuis le portail Azure : c'est un paramètre **admin du workspace** (onglet *Advanced*).
- Penser qu'un log de stockage ADLS montre l'utilisateur final : il montre l'identité du connector.
- Exporter les logs d'audit hors de la plateforme sans protéger la destination : Databricks le déconseille.
- Croire que **toutes** les lectures OpenSharing s'appellent `deltaSharingQueriedTable` : une table partagée avec historique vers un destinataire Databricks produit `generateTemporaryTableCredential`.
- Supposer que `requestParams` est toujours complet : tronqué au-delà de 100 Ko.
- Chercher les requêtes des destinataires d'un share dans Log Analytics : les événements OpenSharing ne passent **pas** par les diagnostic settings, seulement par `system.access.audit`.

## Questions flash
1. Quel canal d'audit Databricks recommande-t-il ?
<details><summary>Réponse</summary>

La table système **`system.access.audit`**.
</details>

2. Quelles sont les trois destinations d'un diagnostic setting ?
<details><summary>Réponse</summary>

**Log Analytics**, **Storage account**, **Event Hubs**.
</details>

3. Quel plan Azure Databricks faut-il pour les diagnostic logs ?
<details><summary>Réponse</summary>

Le **Premium plan**.
</details>

4. Dans quelle table Log Analytics trouver les changements de grants UC ?
<details><summary>Réponse</summary>

`DatabricksUnityCatalog` (catégorie `unityCatalog`), `ActionName == "updatePermissions"`.
</details>

5. Quelle est la latence typique des diagnostic logs ?
<details><summary>Réponse</summary>

Environ **15 minutes**, sans garantie.
</details>

6. Qui active les verbose audit logs, et où ?
<details><summary>Réponse</summary>

Un **workspace admin**, dans les admin settings, onglet **Advanced**.
</details>

7. Quels événements ajoutent les verbose logs côté SQL ?
<details><summary>Réponse</summary>

`commandSubmit` et `commandFinish` (service `databrickssql`), avec `commandText`.
</details>

8. Quel utilisateur signe les actions automatiques (autoscaling, run planifié) ?
<details><summary>Réponse</summary>

`System-User`.
</details>

9. Quels rôles Azure permettent de créer le diagnostic setting du workspace ?
<details><summary>Réponse</summary>

**Owner** ou **Contributor** sur le workspace, ou un rôle personnalisé avec `Microsoft.Databricks/workspaces/assignWorkspaceAdmin/action`.
</details>

10. Que contient l'Activity log Azure pour un workspace Databricks ?
<details><summary>Réponse</summary>

Les opérations du **plan de contrôle Azure** (création, mise à jour, suppression de la ressource, RBAC), pas les actions dans Databricks.
</details>

## Points non confirmés
- Statut de `system.access.audit` : Public Preview selon les fiches DE du dépôt (décembre 2026) ; non revérifié sur learn.microsoft.com (à vérifier).
- Noms exacts des colonnes des tables `Databricks*` dans Log Analytics (type de `Identity`, `Response`) : déduits de l'exemple JSON de la doc (à vérifier).
- Indisponibilité des événements OpenSharing via les diagnostic settings : lue dans la référence d'audit (page très longue, extrait résumé) ; à reconfirmer sur la section *OpenSharing events*.
- Nombre maximal de diagnostic settings par ressource et format exact des fichiers JSON dans le Storage : non relus dans la doc Databricks, relèvent d'Azure Monitor (à vérifier).
- Nom exact de l'opération ARM de suppression d'un workspace dans l'Activity log (`Microsoft.Databricks/workspaces/delete`) : déduit de la convention ARM (à vérifier).

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/audit-log-delivery — diagnostic settings, Premium, rôles, destinations, PowerShell, CLI, REST, latence, schéma
- https://learn.microsoft.com/en-us/azure/azure-monitor/reference/supported-logs/microsoft-databricks-workspaces-logs — catégories, tables `Databricks*`, coût d'export
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/verbose-logs — verbose audit logs, `workspaceConfKeys`, `runCommand`, `commandSubmit`
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/audit-logs — référence des événements d'audit
- https://learn.microsoft.com/en-us/azure/databricks/opensharing/audit-logs — événements de lecture OpenSharing selon le mode d'accès (`generateTemporaryTableCredential`)
- https://learn.microsoft.com/en-us/azure/databricks/security/secrets/unity-catalog-secrets — audit `getSecret` des secrets UC
- https://learn.microsoft.com/en-us/azure/databricks/security/secrets/external-secrets — double journalisation UC et Key Vault
