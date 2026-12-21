# Monitoring : Azure Monitor, Application Insights, Sentinel — AZ-305
> Fiche détaillée du sujet « Monitoring » de la mind map de [01 — Identité, gouvernance et monitoring](../01-identite-gouvernance-monitoring.md). Domaine officiel : **Design identity, governance, and monitoring solutions (25–30 %)** — *Design solutions for logging and monitoring* : Recommend a monitoring solution.

## L'essentiel en 5 lignes

- **Principe : l'outil dépend de la question.** **Azure Monitor** : ça fonctionne ? **Application Insights** : l'app est lente ? **Sentinel** : suis-je attaqué ?
- Type d'alerte selon la donnée : **metric** (seuil quasi temps réel), **log search** (KQL), **activity log** (opérations, Service Health), **Prometheus**.
- Toute alerte déclenche un **action group** ; les **alert processing rules** suppriment ou ajoutent des notifications (maintenance) sans modifier les règles.
- **Application Insights** : APM basé sur un workspace, instrumenté par **OpenTelemetry**, avec application map, traces distribuées et tests de disponibilité.
- **Sentinel** = SIEM + SOAR sur un workspace, playbooks **Logic Apps**, géré dans le portail **Defender** (portail Azure non supporté après le **31 mars 2027**).

> Prérequis AZ-104 (configuration pas à pas) : [Azure Monitor](../../../04-az-104/topics/05-monitoring-sauvegarde/01-azure-monitor.md) · [Alertes et action groups](../../../04-az-104/topics/05-monitoring-sauvegarde/02-alertes.md) · [Insights et réseau](../../../04-az-104/topics/05-monitoring-sauvegarde/03-insights-reseau.md) · [Network Watcher](../../../04-az-104/topics/04-reseau/08-network-watcher.md). La collecte et le routage des logs sont dans [01 — Logs](01-logs.md).

## Azure Monitor : choisir l'outil et l'alerte

### Besoin → service

| Besoin | Service | Remarque de conception |
|---|---|---|
| Métriques plateforme, graphiques, tableaux de bord | **Azure Monitor Metrics**, **Workbooks**, dashboards, **Azure Managed Grafana** | Métriques plateforme collectées d'office, gratuites, conservées **93 jours** |
| Performance applicative, traces distribuées | **Application Insights** | Voir section dédiée |
| VM : performance, processus, dépendances | **VM insights** | Repose sur **AMA + DCR** |
| AKS : nœuds, pods, conteneurs | **Container insights** + **Azure Monitor managed service for Prometheus** + **Managed Grafana** | Prometheus pour les métriques, Log Analytics pour les logs |
| Réseau : connectivité, latence, flux | **Network Watcher** : Connection Monitor, **VNet flow logs**, Traffic Analytics | NSG flow logs : **plus de création**, retrait le **30 septembre 2027** → VNet flow logs |
| Incidents et maintenances Azure dans mes régions | **Service Health** | Alerte = activity log alert de catégorie ServiceHealth |
| Disponibilité d'une ressource précise (VM arrêtée par la plateforme) | **Resource Health** | Alerte = activity log alert de catégorie ResourceHealth |
| Recommandations coût, sécurité, fiabilité, performance | **Azure Advisor** | Alertes Advisor possibles |
| Inventaire et requêtes à l'échelle du tenant | **Azure Resource Graph** | KQL sur les propriétés des ressources, pas sur les logs |
| Détection de menaces, SOAR | **Microsoft Sentinel** | Voir section dédiée |

### Types d'alertes

| Type | Signal | État | À retenir |
|---|---|---|---|
| **Metric alert** | Métrique plateforme ou custom | **Stateful** par défaut (se résout seule) | Quasi temps réel ; **dynamic thresholds** (seuils appris) ; **une règle pour plusieurs ressources** du même type dans la même région ; dimensions |
| **Log search alert** | Requête **KQL** sur Log Analytics ou Application Insights | Stateless par défaut, stateful possible | Logique complexe, corrélation ; en stateful : **300 alertes** par évaluation, **5 000 alertes déclenchées** max |
| **Simple log search alert** | Ligne à ligne | — | Évalue chaque ligne ; tables **Analytics et Basic** (seul type d'alerte possible sur Basic) |
| **Activity log alert** | Événement d'activity log, **Service Health**, **Resource Health** | **Stateless** | Opérations d'administration (suppression de RG, attribution de rôle) ; portée tenant ou MG possible pour certains signaux |
| **Smart detection** | Application Insights | — | Anomalies de performance, apprentissage initial de **24 h** |
| **Prometheus alert** | Requête **PromQL** (rule groups) | — | AKS et Azure Monitor workspace |
| **Query-based metric alert** | Requête sur métriques | — | Préversion |

Règles de choix :
- « Alerter dès que le CPU dépasse 80 % » → **metric alert** (pas de log search : plus lent et plus cher).
- « Alerter si un événement apparaît dans les logs » ou « corréler deux tables » → **log search alert**.
- « Prévenir l'équipe quand quelqu'un supprime un RG / quand Azure annonce une maintenance » → **activity log alert** (Service Health pour les incidents Azure).
- « Seuil saisonnier, difficile à fixer » → **dynamic thresholds** sur metric alert.
- Les logs envoyés vers une **table Auxiliary** ne peuvent pas porter d'alerte (voir [01 — Logs](01-logs.md)).

### Action groups et alert processing rules
- **Action group** : réutilisable entre règles, **jusqu'à 5 action groups par règle** (exécutés en parallèle) ; **notifications** (e-mail, SMS, push Azure app, voix, e-mail à un rôle Azure Resource Manager : Owner, Contributor, Reader, Monitoring Contributor, Monitoring Reader) et **actions** (Automation runbook, Azure Function, ITSM, Logic App, webhook, **secure webhook** authentifié par Entra ID, Event Hubs).
- Région de l'action group : **Global** (stocké dans au moins deux régions, obligatoire pour les **Service Health alerts**) ou **Regional** (traitement dans une frontière géographique, zone-redundant).
- L'action **Event Hubs** est la seule compatible **Private Link** et network security perimeter ; les managed identities sont supportées pour runbook, Function, Event Hubs et Logic App (préversion).
- Envoyer vers **Teams** ou un schéma spécifique : action **Logic App** (le webhook ne transforme pas le schéma).
- **Alert processing rules** (ex-« action rules ») : sur un scope **dans le même abonnement** (ressources, RG, abonnement entier) avec filtres (sévérité, type de ressource, règle…), **supprimer** les action groups (fenêtre de maintenance ponctuelle ou récurrente, hors heures ouvrées) ou **ajouter** des action groups, sans modifier chaque règle. La suppression l'emporte sur l'ajout ; jusqu'à **30 min** pour prendre effet.
- Elles ajoutent aussi des action groups aux alertes **sans règle d'alerte** (Azure Backup, VM insights guest health) ; elles **n'affectent pas** les alertes Service Health.
- Auto-remédiation : action group → **Automation runbook** ou **Logic App** (ex. redémarrer un service, ouvrir un ticket).
- Les alertes **ne basculent pas** automatiquement : en architecture multi-région de workspaces, prévoir les règles dans chaque workspace.

## Application Insights : surveiller les performances applicatives

### Ce que c'est et ce qu'on y gagne
- Fonction **APM** d'Azure Monitor : requêtes, dépendances (SQL, HTTP, files), exceptions, traces, métriques custom, **traces distribuées** entre microservices.
- Ressource **basée sur un workspace** : les données vont dans Log Analytics (même RBAC, CMK, requêtes croisées avec les logs d'infrastructure). Les ressources « classiques » sont retirées : Microsoft les migre d'office par phases depuis mai 2024, migration manuelle recommandée (continuous export → diagnostic settings).
- Configuration par **connection string** (endpoints régionaux, authentification Entra possible). Le support de l'ingestion par **instrumentation key** seule a pris fin le **31 mars 2025** : ne plus la proposer.

### Fonctionnalités à associer à un besoin

| Besoin | Fonction |
|---|---|
| Voir les composants et leurs dépendances, où sont les erreurs | **Application map** |
| Suivre la prod en temps réel pendant un déploiement | **Live metrics** |
| Vérifier qu'un site répond depuis plusieurs régions du monde | **Availability tests** (standard tests) |
| Trouver les requêtes lentes, les exceptions | **Performance** et **Failures** |
| Analyser un pic de CPU / mémoire dans le code .NET | **.NET Profiler** |
| Capturer l'état des variables lors d'une exception | **Snapshot Debugger** |
| Suivre des agents IA (appels d'outils, modèles) | **Agents view** |
| Être prévenu d'une dégradation sans fixer de seuil | **Smart detection** |
| Parcours utilisateur, usage des pages | Analyse d'usage (JavaScript SDK côté navigateur) |

### Instrumentation (angle conception)

| Situation | Recommandation |
|---|---|
| Nouvelle app .NET, Node.js, Python | **Microsoft OpenTelemetry Distro** / Azure Monitor OpenTelemetry Distro (code) |
| Java | Azure Monitor OpenTelemetry Distro (agent Java, sans modification de code) |
| App sur App Service sans toucher au code | **Autoinstrumentation** (activation dans le portail) |
| Azure Functions | Intégration native ; `"telemetryMode": "OpenTelemetry"` dans host.json pour OTel |
| AKS | Autoinstrumentation (préversion) ou distro dans le code |
| Navigateur (pages web) | **JavaScript SDK** (pas OpenTelemetry) |

- **Sampling** pour réduire le volume et le coût sans perdre les tendances (à configurer dans l'instrumentation).
- **Un Application Insights par application et par environnement** (prod séparée du test) ; tous peuvent pointer vers le même workspace ou des workspaces distincts selon les critères de [01 — Logs](01-logs.md).

## Microsoft Sentinel : détecter les menaces et y répondre

### Positionnement
- **SIEM** (collecte, corrélation, détection, investigation, chasse) + **SOAR** (orchestration et réponse automatisées), cloud-native, sans infrastructure.
- Activé **sur un workspace Log Analytics** : les données Sentinel sont des tables du workspace ; tarification Sentinel appliquée à **toutes** les données Analytics du workspace.
- Rétention analytics incluse : **90 jours** dans un workspace Sentinel (contre 30 sans).
- Portail : **Microsoft Defender portal** (expérience unifiée avec Defender XDR). Le portail Azure n'est plus supporté pour Sentinel **après le 31 mars 2027** ; les nouveaux clients sont embarqués automatiquement dans le portail Defender depuis juillet 2025 ; depuis décembre 2026, les nouveaux workspaces sont connectés automatiquement si le tenant est déjà embarqué.

### Briques et besoin associé

| Brique | Rôle |
|---|---|
| **Data connectors** | Ingestion : Entra ID, activity log, Defender XDR, Microsoft 365, pare-feu (CEF/Syslog via AMA), autres clouds |
| **Analytics rules** | Détection planifiée (KQL), near-real-time, Microsoft security, anomalies → **incidents** |
| **Incidents** | Regroupement d'alertes, attribution, investigation graphique |
| **Hunting** | Requêtes de chasse proactive, livestream, notebooks |
| **UEBA** | Comportement anormal des utilisateurs et entités |
| **Threat intelligence** | Indicateurs de compromission |
| **Workbooks** | Tableaux de bord sécurité |
| **Automation rules** | Tri centralisé des incidents (attribuer, changer la sévérité, fermer, lancer un playbook) |
| **Playbooks** | **Logic Apps** déclenchées sur incident/alerte : bloquer un compte, isoler une machine, ouvrir un ticket |
| **ASIM** | Normalisation des données de sources différentes pour des règles indépendantes de la source |
| **Content hub** | Solutions packagées (connecteurs + règles + workbooks) |

### Conception du workspace Sentinel

| Question | Réponse |
|---|---|
| Combiner logs ops et sécurité ? | Oui si l'on veut un commitment tier commun et une visibilité complète ; séparer si les données ops sont volumineuses et sans intérêt sécurité (elles seraient facturées au tarif Sentinel) |
| Plusieurs tenants Entra ? | Un workspace Sentinel par tenant, gestion centralisée via **Azure Lighthouse** et le portail Defender multi-tenant |
| Résidence des données | Un workspace par géographie |
| Logs verbeux à faible valeur de détection (pare-feu, proxy) | Tables **Basic** ou **Auxiliary** (moins chères, requêtables, mais Auxiliary sans alerte) |
| SIEM tiers déjà en place | Pas Sentinel : **Event Hubs** vers le SIEM existant |

### Sentinel vs Defender for Cloud vs Azure Monitor

| Outil | Question à laquelle il répond |
|---|---|
| **Azure Monitor** | Mon système fonctionne-t-il bien ? (performance, disponibilité) |
| **Defender for Cloud** | Mes ressources sont-elles bien configurées (CSPM) et protégées (plans Defender, alertes de sécurité) ? Voir [07 — Gouvernance](07-gouvernance.md) |
| **Sentinel** | Suis-je attaqué, sur tout mon parc (Azure, on-prem, SaaS, autres clouds), et comment réagir automatiquement ? |

## Tableaux de comparaison / de décision

### Exigence → solution de monitoring

| Exigence de l'énoncé | Réponse | Pourquoi pas les autres |
|---|---|---|
| Alerte CPU / mémoire en quasi temps réel | **Metric alert** | Log search plus lent et plus cher |
| Seuil variable selon l'heure | **Dynamic thresholds** | Seuil statique = faux positifs |
| Une règle pour 200 VM d'une région | **Metric alert multi-ressources** | Une règle par VM = maintenance lourde |
| Être prévenu d'un incident Azure dans West Europe | **Service Health alert** | Resource Health = une ressource ; Advisor = recommandations |
| Ne pas notifier pendant la maintenance du dimanche | **Alert processing rule** (suppression planifiée) | Désactiver chaque règle à la main |
| Redémarrer un service automatiquement sur alerte | **Action group → Automation runbook / Logic App** | E-mail = action humaine |
| Temps de réponse d'une API, dépendances lentes, traces entre microservices | **Application Insights** + OpenTelemetry | Metrics plateforme = pas de vue applicative |
| Tester qu'un site répond depuis plusieurs continents | **Availability tests** | — |
| Performances des VM et carte des dépendances | **VM insights** | — |
| Monitoring AKS avec Prometheus/Grafana | **Managed Prometheus + Managed Grafana + Container insights** | Prometheus auto-hébergé = à exploiter |
| Analyser le trafic réseau d'un VNet | **VNet flow logs + Traffic Analytics** | NSG flow logs en fin de vie |
| Corréler des événements de sécurité multi-sources et répondre automatiquement | **Sentinel** (analytics rules + playbooks) | Azure Monitor n'est pas un SIEM |
| Posture de sécurité et conformité des ressources | **Defender for Cloud** | Sentinel détecte, ne mesure pas la posture |

## Pièges d'examen
- **Log search alert pour un seuil de CPU** : fonctionne mais n'est pas la réponse attendue ; metric alert est plus rapide et moins chère.
- **Resource Health ≠ Service Health** : incident régional Azure = Service Health ; « ma VM est indisponible à cause de la plateforme » = Resource Health.
- **Activity log alerts sont stateless** : pas de résolution automatique, contrairement aux metric alerts.
- **Alert processing rule** est la réponse pour « suspendre les notifications pendant une maintenance » ; désactiver les règles n'est pas la bonne pratique. Elle ne s'applique pas aux alertes Service Health.
- **Sentinel est activé sur un workspace**, il ne remplace pas Log Analytics ; un SIEM **tiers** se branche via Event Hubs.
- **Playbook Sentinel = Logic App** (pas Azure Function ni runbook directement) ; l'**automation rule** trie et déclenche le playbook.
- **Portail Azure pour Sentinel** : support terminé après le 31 mars 2027, la cible est le portail Defender.
- **NSG flow logs** pour une nouvelle conception : non, plus de création possible, retrait le 30 septembre 2027 → VNet flow logs.
- **Application Insights classique / instrumentation key** : choisir une ressource basée sur un workspace et une connection string, instrumentation OpenTelemetry.
- **Smart detection** ne remplace pas une alerte métier : il détecte des anomalies génériques après 24 h d'apprentissage.

## Questions flash
1. Quel type d'alerte pour être prévenu quand Azure planifie une maintenance dans votre région ?
<details><summary>Réponse</summary>

Une **Service Health alert**, techniquement une **activity log alert** de catégorie ServiceHealth.
</details>

2. Une metric alert peut-elle couvrir plusieurs VM ?
<details><summary>Réponse</summary>

**Oui**, plusieurs ressources du **même type** dans la **même région** (scope abonnement ou RG).
</details>

3. Quel objet évite de modifier 40 règles pour couper les notifications pendant une fenêtre de maintenance ?
<details><summary>Réponse</summary>

Une **alert processing rule** avec suppression planifiée.
</details>

4. Les activity log alerts sont-elles stateful ?
<details><summary>Réponse</summary>

**Non, stateless.** Les metric alerts sont stateful par défaut ; les log search alerts peuvent l'être.
</details>

5. Instrumentation recommandée pour une nouvelle API Python envoyant sa télémétrie à Application Insights ?
<details><summary>Réponse</summary>

L'**Azure Monitor OpenTelemetry Distro** (OpenTelemetry), avec une ressource Application Insights basée sur un workspace et une connection string.
</details>

6. Quelle fonction d'Application Insights montre les composants et les appels entre eux ?
<details><summary>Réponse</summary>

L'**application map**.
</details>

7. Sur quoi s'active Microsoft Sentinel et que sont ses playbooks ?
<details><summary>Réponse</summary>

Sur un **workspace Log Analytics** ; les playbooks sont des **Logic Apps**, déclenchées par des automation rules ou manuellement.
</details>

8. Après quelle date le portail Azure n'est-il plus supporté pour Sentinel ?
<details><summary>Réponse</summary>

Après le **31 mars 2027** : la gestion se fait dans le **portail Microsoft Defender**.
</details>

9. Rétention analytics incluse dans un workspace où Sentinel est activé ?
<details><summary>Réponse</summary>

**90 jours** (30 jours sans Sentinel).
</details>

10. Que recommander pour l'analyse de flux réseau dans une nouvelle architecture ?
<details><summary>Réponse</summary>

**VNet flow logs** (+ Traffic Analytics) : les NSG flow logs ne peuvent plus être créés et sont retirés le 30 septembre 2027.
</details>

## Exemples CLI, PowerShell et Bicep (approfondissement)

Syntaxe de mise en œuvre : utile en lab, rarement demandée telle quelle à l'AZ-305 (examen de conception).

### Azure Monitor : choisir l'outil et l'alerte — Action groups et alert processing rules

```bash
# Action group + metric alert multi-ressources (toutes les VM d'un RG, même région)
az monitor action-group create -g rg-ops -n ag-oncall \
  --action email oncall ops@contoso.com

az monitor metrics alert create -g rg-ops -n cpu-high \
  --scopes /subscriptions/<sub>/resourceGroups/rg-app \
  --target-resource-type Microsoft.Compute/virtualMachines \
  --target-resource-region westeurope \
  --condition "avg Percentage CPU > 80" \
  --window-size 5m --evaluation-frequency 1m \
  --action ag-oncall

# Activity log alert : suppression d'un resource group
az monitor activity-log alert create -g rg-ops -n rg-deleted \
  --condition category=Administrative and operationName=Microsoft.Resources/subscriptions/resourceGroups/delete \
  --action-group ag-oncall

# Alert processing rule : supprimer les notifications d'un RG (extension alertsmanagement)
az monitor alert-processing-rule create -g rg-ops --name maint-rg-app \
  --rule-type RemoveAllActionGroups \
  --scopes /subscriptions/<sub>/resourceGroups/rg-app \
  --description "Fenetre de maintenance rg-app"
```

```bicep
resource svcHealth 'Microsoft.Insights/activityLogAlerts@2020-10-01' = {
  name: 'service-health-westeurope'
  location: 'global'
  properties: {
    scopes: [ subscription().id ]
    condition: {
      allOf: [
        { field: 'category', equals: 'ServiceHealth' }
      ]
    }
    actions: { actionGroups: [ { actionGroupId: actionGroupId } ] }
    enabled: true
  }
}
```

### Application Insights : surveiller les performances applicatives — Instrumentation (angle conception)

```bash
az monitor app-insights component create --app app-orders-prod \
  -g rg-app --location westeurope \
  --workspace /subscriptions/<sub>/resourceGroups/rg-ops/providers/Microsoft.OperationalInsights/workspaces/law-central
```

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — compétence « Recommend a monitoring solution » (as of April 17, 2026)
- https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-types — types d'alertes, stateful/stateless, dynamic thresholds, multi-ressources, limites 300/5 000, simple log search alerts, smart detection, Prometheus
- https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/action-groups — notifications et actions, 5 action groups par règle, Global vs Regional, Event Hubs et Private Link, Logic App pour Teams
- https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-processing-rules — suppression et ajout d'action groups, scope même abonnement, planification, priorité de la suppression, pas d'effet sur Service Health
- https://learn.microsoft.com/en-us/previous-versions/azure/azure-monitor/app/convert-classic-resource — migration des ressources Application Insights classiques vers workspace-based depuis mai 2024
- https://learn.microsoft.com/en-us/azure/azure-monitor/app/app-insights-overview — fonctionnalités APM, OpenTelemetry, JavaScript SDK, Functions, autoinstrumentation AKS
- https://learn.microsoft.com/en-us/azure/azure-monitor/metrics/data-platform-metrics — métriques plateforme gratuites, conservées 93 jours
- https://learn.microsoft.com/en-us/previous-versions/azure/azure-monitor/app/migrate-from-instrumentation-keys-to-connection-strings — passage des instrumentation keys aux connection strings (fin du support de l'ingestion par ikey le 31/03/2025)
- https://learn.microsoft.com/en-us/azure/sentinel/overview — SIEM/SOAR, playbooks Logic Apps, automation rules, ASIM, portail Defender et échéance du 31 mars 2027
- https://learn.microsoft.com/en-us/azure/azure-monitor/logs/workspace-design — workspace Sentinel, tarification de toutes les données, rétention 90 jours
- https://learn.microsoft.com/en-us/azure/network-watcher/nsg-flow-logs-overview — retrait des NSG flow logs le 30 septembre 2027, migration vers VNet flow logs
