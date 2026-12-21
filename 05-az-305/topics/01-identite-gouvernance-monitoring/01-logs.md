# Logs : collecte, routage et rétention — AZ-305
> Fiche détaillée du sujet « Logs » de la mind map de [01 — Identité, gouvernance et monitoring](../01-identite-gouvernance-monitoring.md). Domaine officiel : **Design identity, governance, and monitoring solutions (25–30 %)** — *Design solutions for logging and monitoring* : Recommend a logging solution · Recommend a solution for routing logs.

## L'essentiel en 5 lignes

- **Principe : chaque log a sa porte d'entrée.** **Activity log** (plan de contrôle) collecté d'office ; **resource logs** (plan de données) seulement via **diagnostic setting**.
- **Diagnostic setting** : **5 par ressource**, une destination de chaque type ; Storage et Event Hubs **dans la région** de la ressource.
- Destination : **Log Analytics** pour requêter et alerter, **Storage** pour archiver pas cher et immuable, **Event Hubs** pour streamer vers un SIEM tiers.
- Plans de table : **Analytics** alerte, **Basic** dépanne, **Auxiliary** archive l'audit verbeux sans alerte ; rétention totale jusqu'à **12 ans**.
- Topologie : **un seul workspace** par défaut ; en ajouter pour la résidence, un autre tenant ou une rétention différente de la même table.

> Prérequis AZ-104 (configuration pas à pas) : [Azure Monitor : métriques, logs et Log Analytics](../../../04-az-104/topics/05-monitoring-sauvegarde/01-azure-monitor.md). Ici, on choisit et on justifie.

## Les sources de logs et leur mécanisme de collecte

| Source | Contenu | Collecte par défaut | Pour l'exploiter / la garder |
|---|---|---|---|
| **Activity log** | Opérations du **plan de contrôle** (création, suppression, attribution de rôle, erreurs de déploiement) ; ni lectures, ni refus d'authentification ARM | Oui, **90 jours**, gratuit | **Diagnostic setting au niveau abonnement** (table `AzureActivity`) |
| **Resource logs** | Opérations du **plan de données** (lecture d'un secret, requête SQL, accès blob) | **Non** | **Diagnostic setting** par ressource |
| **Platform metrics** | Séries numériques précalculées | Oui (metrics explorer) | Diagnostic setting seulement pour les analyser en KQL |
| **Logs invités** (Event Logs, Syslog, perf, fichiers texte, IIS) | Système d'exploitation de la VM | Non | **Azure Monitor Agent** + **DCR** |
| **Logs Entra ID** (sign-in, audit, provisioning) | Annuaire | **7 jours** (Free) ou **30 jours** (P1/P2) dans le portail | Diagnostic settings d'Entra ID ; export des sign-in logs = **Entra ID P1/P2** |
| **Application** | Requêtes, dépendances, exceptions, traces | Non | **Application Insights** (OpenTelemetry), voir [02 — Monitoring](02-monitoring.md) |

Faits utiles pour éliminer des réponses :
- L'activity log est **le seul endroit** qui garde le créateur d'une ressource : pour le connaître au-delà de 90 jours, il faut l'avoir exporté.
- Un refus ARM **avant** le début de l'opération (authentification/autorisation) ne génère **aucune** entrée d'activity log : ce n'est pas un journal d'audit d'authentification (ce rôle revient aux sign-in logs d'Entra ID).
- L'ingestion de l'activity log dans Log Analytics est **gratuite** ; on ne paie que la rétention au-delà de 90 jours (jusqu'à 12 ans).
- Un diagnostic setting sur un **management group** exporte les événements de ce MG et des MG enfants, mais pas tous les événements de niveau abonnement : garder aussi un diagnostic setting **par abonnement**.

## Diagnostic settings : router les logs d'une ressource

### Règles à connaître

| Règle | Valeur |
|---|---|
| Settings par ressource | **5** max |
| Destinations par setting | Une de chaque type : Log Analytics, Storage, Event Hubs, partner solution |
| Deux workspaces pour la même ressource | Deux diagnostic settings |
| Région de la destination | **Storage et Event Hubs dans la même région** que la ressource régionale ; Log Analytics peut être ailleurs |
| Autre abonnement | Oui, si l'auteur a les droits RBAC sur les deux |
| Autre tenant | **Azure Lighthouse** |
| Pare-feu sur Storage / Event Hubs | Activer **Allow trusted Microsoft services** |
| Storage Premium comme destination | **Non** supporté (Standard seulement) |
| Event hub compacté | **Non** (pas de clé de partition) |
| Délai avant les premières données | Jusqu'à **90 minutes** |
| Filtrage fin dans une catégorie | **Impossible** → **transformations** côté workspace |

### Catégories et modes
- **Category groups** : `allLogs` (toutes les catégories, y compris celles ajoutées plus tard) ou `audit` (interactions avec les données et les paramètres). Avec un groupe, on ne coche plus de catégorie individuelle.
- Attention : la catégorie `audit` d'Azure SQL Database **n'active pas** l'audit SQL, qui s'active dans le volet Auditing de la base.
- Mode de collecte vers Log Analytics : **resource-specific** (une table par catégorie, recommandé quand le service le supporte) ou **AzureDiagnostics** (table unique historique).
- Les métriques exportées sont **aplaties** (pas de dimensions) : pour alerter sur une dimension, rester sur les métriques natives.
- Supprimer les diagnostic settings d'une ressource supprimée ou renommée : sinon ils peuvent se réappliquer à une ressource recréée sous le même nom.

### Déployer à l'échelle (angle conception)
La bonne réponse « toutes les ressources, actuelles et futures, envoient leurs logs » est une **Azure Policy `DeployIfNotExists`** (initiatives intégrées « Enable allLogs category group resource logging… ») assignée à un **management group**, avec **remediation task** pour l'existant. Voir [07 — Gouvernance](07-gouvernance.md).

## Log Analytics : requêter, alerter et organiser les workspaces

### Ce qu'apporte un workspace
- Requêtes **KQL**, workbooks, Grafana, Power BI, **log search alerts**, insights (VM, Container, réseau), Sentinel et Defender for Cloud au-dessus.
- **Rétention par table** : interactive (analytics) puis long terme, total jusqu'à **12 ans**.
- **Data export rules** : copie continue de tables vers Storage ou Event Hubs (tables Analytics et Basic, **pas Auxiliary**).
- **Workspace replication** : copie dans une autre région pour la résilience (tables Analytics et Basic, pas Auxiliary).

### Contrôle d'accès sans multiplier les workspaces

| Mécanisme | Effet | Quand |
|---|---|---|
| **Resource-context RBAC** (mode par défaut « Use resource or workspace permissions ») | Qui lit une ressource lit ses logs dans le workspace, sans droit sur le workspace | Équipes applicatives qui ne voient que leurs ressources |
| Mode **Require workspace permissions** | Accès explicite au workspace obligatoire | Tout contrôler de façon centrale |
| **Table-level RBAC** | Accorder ou refuser des tables précises | Équipe d'audit limitée aux tables Sentinel ; masquer les tables sécurité aux propriétaires de ressources |

### Topologie : combien de workspaces ?
Doctrine Microsoft : **commencer par un seul workspace**, la volumétrie n'impose aucune limite de performance, et n'ajouter un workspace que si un critère l'exige.

| Critère officiel | Un seul workspace | Plusieurs |
|---|---|---|
| Données opérationnelles et sécurité | Combinées : meilleure visibilité, aide à atteindre un commitment tier | Séparées si la sécurité l'exige ou si c'est moins cher : **toutes** les données d'un workspace Sentinel sont facturées au tarif Sentinel |
| Tenants Entra | Un tenant | **Un workspace par tenant** (la plupart des sources n'envoient qu'au tenant local ; seuls les agents de VM franchissent la frontière) |
| Régions | Pas d'exigence de localisation | **Un workspace par géographie** soumise à résidence ; éventuellement par région si la bande passante des VM coûte cher (les diagnostic settings n'ont pas de frais d'egress) |
| Propriété des données | Pas de ségrégation | Filiales, sociétés affiliées |
| Refacturation | Cost Management ou requête de volume par ressource suffit | Sinon un workspace par payeur (abonnements distincts) |
| Rétention | Même rétention par table pour tout le monde | **Rétentions différentes pour la même table** selon les ressources |
| Commitment tiers | Consolider pour atteindre le palier | — |
| Agents legacy | — | L'agent Log Analytics Linux ne se connecte qu'à un workspace (migrer vers AMA) |
| Résilience | — | Ingestion en double dans deux régions |

Chiffres liés :
- **Commitment tiers** à partir de **100 Go/jour** ; exemple de la doc : 50 Go ops + 50 Go sécurité combinés = palier 100 Go/j, remise de 15 % côté Azure Monitor.
- **Dedicated cluster** recommandé dès **100 Go/jour** au total : il permet aussi d'additionner plusieurs workspaces pour un palier.
- Requêtes inter-workspaces : lentes au-delà de quelques dizaines de workspaces, **plafond de 100 workspaces** par requête.
- Fournisseur de services : architecture **distribuée** (un workspace par tenant client, accès via Lighthouse) ou **centralisée** (VM et PaaS via Lighthouse seulement, pas de connecteurs SaaS) ou **hybride**.

## Storage : archiver longtemps au coût minimal

| Atout | Détail |
|---|---|
| Coût | Moins cher que Log Analytics au Go stocké ; tiers **cool / cold / archive** + **lifecycle management** |
| Durée | Conservation indéfinie |
| Inaltérabilité | **Immutability policy** (time-based retention, legal hold) en mode **WORM** |
| Format | Blobs `PT1H.json` horaires, chemin `resourceId=/…/y=/m=/d=/h=/m=00/` |

Limites à connaître :
- **Pas de KQL** : on ne requête pas, on n'alerte pas. Relire = télécharger, Azure Data Explorer, Synapse/Fabric, ou réingérer.
- Compte **Standard** (Premium non supporté), même région que la ressource régionale.
- Pour 90 jours ou moins d'activity log, inutile d'archiver : il est déjà gardé 90 jours.

Quand le choisir : « garder 7 ou 10 ans », « coût minimal », « inaltérable », « relu seulement en cas d'inspection ». Détail de l'immutabilité : [02 — Stockage, protection des blobs](../02-stockage-donnees/06-protection-blobs.md).

## Event Hubs : diffuser vers un SIEM tiers

- Seule destination **streaming** : Splunk, QRadar, ArcSight, Elastic, ou un traitement temps réel maison.
- **Un namespace par région** des ressources régionales (règle de même région).
- La règle d'autorisation doit avoir **Manage, Send, Listen** ; il faut `ListKey` pour configurer le setting.
- Activity log vers Event Hubs : JSON avec un élément `records`.
- Pour des données **déjà dans un workspace** (agents, Sentinel) : **data export rules** vers Event Hubs plutôt qu'un second diagnostic setting.
- **Azure Monitor partner solutions** (Azure Native ISV Services : Datadog, Elastic, Dynatrace…) : intégration native, pas de pipeline Event Hubs à maintenir.

## Choisir le plan de table : Analytics, Basic ou Auxiliary

| | **Analytics** | **Basic** | **Auxiliary** |
|---|---|---|---|
| Pour | Monitoring continu, détection temps réel, analytique de performance | Dépannage, réponse à incident | Logs verbeux, audit, conformité |
| Tables | Toutes | Tables Azure compatibles + tables custom DCR | Tables Azure compatibles + tables custom DCR |
| Ingestion | Standard | Réduite | Minimale |
| Prix des requêtes | **Inclus** | Payé au Go scanné | Payé au Go scanné |
| Performance des requêtes | Optimisée | Optimisée | **Lente** |
| KQL | Complet | Complet | Complet |
| Portée de requête | Ressource **et** workspace | Workspace seulement | Workspace seulement |
| Alertes | Oui | **Simple log alerts** | **Non** |
| Insights | Oui | Non | Non |
| Dashboards | Oui | Workbooks, Grafana (pas Azure Monitor dashboards) | Possible mais lent |
| Data export, restore, workspace replication | Oui | Oui | **Non** |
| Search jobs, summary rules, Sentinel | Oui | Oui (summary rules mono-table) | Oui (summary rules mono-table) |
| Rétention analytics | **30 j** inclus (**90 j** avec Sentinel ou Application Insights), extensible à **2 ans** | Non applicable | Non applicable |
| Rétention totale | **12 ans** | 12 ans | 12 ans |

- Lire la rétention long terme : **search job** (résultats dans une nouvelle table) ou **restore** (réhydrate une période, pas sur Auxiliary).
- **Summary rules** : agrègent les données brutes à l'arrivée dans une table résumée → dashboards rapides et moins chers.
- Basic et Auxiliary **n'existent pas** dans les workspaces en ancien niveau tarifaire (legacy pricing tiers).

**Exemple de raisonnement** : 2 To/j de logs de pare-feu, jamais d'alerte, gardés 5 ans pour l'audit, interrogeables en KQL → **Auxiliary + rétention long terme**. Si une alerte « chaque refus vers tel pays » est exigée → Basic (simple log alert) ou Analytics.

## Collecter les logs invités : Azure Monitor Agent et DCR

### Azure Monitor Agent
- Agent **unique et supporté** pour les logs invités ; l'agent Log Analytics (MMA/OMS) est **retiré depuis le 31 août 2024** (après le 2 mars 2026, son envoi de données peut s'arrêter sans préavis ; exception : agent relié uniquement à un SCOM on-prem) : ne jamais le recommander.
- Migration : workbook **AMA Migration Helper**, **DCR Config Generator**, déploiement à l'échelle par **Azure Policy** ; Update Management → **Azure Update Manager** (sans agent AMA).
- Environnements : VM et VMSS Azure, autres clouds et on-premises **via Azure Arc**, **Windows client** (installeur MSI).
- **Gratuit** ; on paie l'ingestion et la rétention.
- Installation : extension VM, **Azure Policy** (à l'échelle), activation de VM insights.
- Multi-workspace possible (contrairement à l'ancien agent Linux).

### Data Collection Rules
- Une **DCR** décrit **quoi** collecter, **comment le transformer** (KQL de transformation) et **où l'envoyer** ; associée aux machines par des **DCR associations**.
- **Transformations** : filtrer des lignes, retirer des colonnes, masquer des données personnelles, router vers une autre table (par exemple vers une table Auxiliary) → réduit le coût sans toucher aux sources.
- Fonctionnent aussi pour les diagnostic settings via la **workspace transformation DCR** (tables supportées).
- **Logs Ingestion API** : envoyer des logs applicatifs custom dans une table DCR-based.

## Tableaux de comparaison / de décision

### Quelle destination ?

| Exigence de l'énoncé | Destination | Pourquoi pas les autres |
|---|---|---|
| Analyser, corréler, alerter, workbook | **Log Analytics (Analytics)** | Storage ne se requête pas ; Event Hubs ne stocke pas |
| Années de rétention, coût minimal, rarement relu, inaltérable | **Storage** (archive/cold) + **immutabilité** | Log Analytics plus cher au Go |
| Logs verbeux à garder dans le workspace, KQL occasionnel | **Table Auxiliary** + long terme | Analytics trop cher à l'ingestion |
| Dépannage ponctuel, réponse à incident | **Table Basic** | Analytics surdimensionné |
| SIEM tiers, temps réel | **Event Hubs** (même région) | Storage = batch ; Sentinel = SIEM Microsoft |
| SIEM Microsoft | **Sentinel** sur le workspace | — |
| Outil partenaire (Datadog, Elastic…) | **Partner solutions** | Pipeline Event Hubs à maintenir |
| Copier des données déjà ingérées | **Data export rules** | Second diagnostic setting inutile |

### Quel mécanisme de collecte ?

| Donnée | Mécanisme |
|---|---|
| Qui a supprimé le RG, il y a 8 mois | Activity log exporté (diagnostic setting d'abonnement) |
| Qui a lu le secret X | Resource logs Key Vault (`AuditEvent`) |
| Événements Windows Security d'une VM on-prem | Azure Arc + AMA + DCR |
| Connexions risquées des utilisateurs | Sign-in logs Entra ID (P1/P2) |
| Toutes les ressources futures journalisées | Policy DeployIfNotExists au MG |

## Pièges d'examen
- **Storage pour « analyser » ou « alerter »** : faux, pas de KQL. Inversement, Log Analytics pour 10 ans sans requête = trop cher.
- **Auxiliary n'alerte pas** : si l'énoncé exige une alerte sur ces logs → Basic (simple log alert) ou Analytics.
- **Event Hub central dans une autre région** pour des ressources régionales : impossible, la destination doit être dans la région de la ressource.
- **Activity log pour des lectures de données** : non, ce sont des resource logs (plan de données).
- **Plusieurs workspaces « pour séparer les accès »** : faux par défaut, on utilise resource-context ou table-level RBAC.
- **Plusieurs workspaces « pour la volumétrie »** : faux, au contraire consolider (commitment tier, dedicated cluster ≥ 100 Go/j).
- **MMA / agent Log Analytics** dans une réponse : retiré le 31 août 2024 → AMA + DCR.
- **Filtrer les lignes d'une catégorie** dans le diagnostic setting : impossible, il faut une transformation.
- **Exporter les sign-in logs avec Entra ID Free** : non, P1/P2 requis.
- **Six diagnostic settings** sur une ressource : la limite est 5.

## Questions flash
1. Combien de temps l'activity log est-il conservé sans configuration ?
<details><summary>Réponse</summary>

**90 jours**, gratuitement. Au-delà : diagnostic setting d'abonnement vers un workspace (jusqu'à 12 ans) ou un Storage.
</details>

2. Les resource logs d'un compte Storage sont-ils collectés par défaut ?
<details><summary>Réponse</summary>

**Non.** Il faut un diagnostic setting.
</details>

3. Combien de diagnostic settings par ressource, et combien de workspaces par setting ?
<details><summary>Réponse</summary>

**5** settings par ressource, **une** destination de chaque type par setting (deux workspaces = deux settings).
</details>

4. Un Event Hub de destination peut-il être dans une autre région que la ressource ?
<details><summary>Réponse</summary>

**Non** pour une ressource régionale (même règle pour le Storage). Log Analytics, lui, peut être ailleurs.
</details>

5. Quel plan de table pour des logs verbeux d'audit gardés 5 ans, sans alerte, interrogeables en KQL au coût minimal ?
<details><summary>Réponse</summary>

**Auxiliary** avec rétention long terme (jusqu'à 12 ans).
</details>

6. Quel plan de table ne permet ni restore, ni data export, ni alertes ?
<details><summary>Réponse</summary>

**Auxiliary**.
</details>

7. Rétention analytics incluse d'une table Analytics dans un workspace Sentinel ?
<details><summary>Réponse</summary>

**90 jours** (30 jours sans Sentinel ni Application Insights), extensible à 2 ans, total 12 ans.
</details>

8. Citez trois critères officiels qui justifient un second workspace.
<details><summary>Réponse</summary>

Résidence des données (géographie), autre tenant Entra, rétention différente pour la même table ; aussi ségrégation de propriété, refacturation impossible autrement, résilience régionale, séparation ops/sécurité si exigée.
</details>

9. Comment garantir que toutes les ressources futures d'un MG envoient leurs logs au workspace central ?
<details><summary>Réponse</summary>

**Azure Policy DeployIfNotExists** (diagnostic settings) assignée au management group, avec remediation task pour l'existant.
</details>

10. Quel agent et quel objet pour collecter les Event Logs d'un serveur on-premises ?
<details><summary>Réponse</summary>

**Azure Arc** (onboarding), puis **Azure Monitor Agent** piloté par une **DCR**.
</details>

## Exemples CLI, PowerShell et Bicep (approfondissement)

Syntaxe de mise en œuvre : utile en lab, rarement demandée telle quelle à l'AZ-305 (examen de conception).

### Diagnostic settings : router les logs d'une ressource — Déployer à l'échelle (angle conception)

```bash
# Diagnostic setting Key Vault vers les trois destinations (resource-specific)
az monitor diagnostic-settings create --name kv-diag \
  --resource <id-key-vault> \
  --logs '[{"categoryGroup":"audit","enabled":true}]' \
  --metrics '[{"category":"AllMetrics","enabled":true}]' \
  --workspace <id-workspace> \
  --storage-account <id-storage-meme-region> \
  --event-hub-rule <id-regle-autorisation> --event-hub <nom-hub> \
  --export-to-resource-specific true

# Activity log : setting au niveau abonnement
az monitor diagnostic-settings subscription create --name sub-activity \
  --workspace <id-workspace> \
  --logs '[{"category":"Administrative","enabled":true},{"category":"Policy","enabled":true}]'
```

```bicep
resource diag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'audit-to-law'
  scope: keyVault
  properties: {
    workspaceId: workspaceId
    logs: [ { categoryGroup: 'audit', enabled: true } ]
  }
}
```

### Collecter les logs invités : Azure Monitor Agent et DCR — Data Collection Rules

```bash
# Associer une DCR existante à une VM
az monitor data-collection rule association create --name vm1-dcr \
  --rule-id <id-dcr> --resource <id-vm>
```

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — compétences « Recommend a logging solution / routing logs » (as of April 17, 2026)
- https://learn.microsoft.com/en-us/azure/azure-monitor/data-collection/diagnostic-settings — 5 settings, une destination par type, même région, Lighthouse, trusted services, Storage Standard seulement, category groups (la catégorie audit d'Azure SQL n'active pas l'audit SQL), 90 min, transformations
- https://learn.microsoft.com/en-us/azure/azure-monitor/fundamentals/activity-log — 90 jours, plan de contrôle, ingestion gratuite, 12 ans, diagnostic settings de MG, créateur de ressource
- https://learn.microsoft.com/en-us/entra/identity/monitoring-health/reference-reports-data-retention — rétention des logs Entra ID : 7 jours (Free), 30 jours (P1/P2)
- https://learn.microsoft.com/en-us/azure/azure-monitor/logs/data-platform-logs — comparaison Analytics / Basic / Auxiliary, rétentions, summary rules, legacy pricing tiers
- https://learn.microsoft.com/en-us/azure/azure-monitor/logs/workspace-design — critères de topologie, commitment tiers, dedicated cluster 100 Go/j, resource-context et table-level RBAC, stratégies multi-tenant, 100 workspaces
- https://learn.microsoft.com/en-us/azure/azure-monitor/agents/azure-monitor-agent-overview — AMA, DCR, environnements, coût nul, installation par Policy
- https://learn.microsoft.com/en-us/azure/azure-monitor/agents/azure-monitor-agent-migration — retrait de l'agent Log Analytics le 31 août 2024, arrêt possible de l'upload après le 2 mars 2026, outils de migration
