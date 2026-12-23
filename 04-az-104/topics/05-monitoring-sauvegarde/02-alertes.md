# Alertes, action groups et alert processing rules — AZ-104

> Fiche détaillée du sujet « Alertes » de la mind map de [05 — Monitoring et sauvegarde](../05-monitoring-sauvegarde.md). Domaine officiel : **Monitor and maintain Azure resources (10–15 %)**, sous-partie *Monitor resources in Azure* : « Set up alert rules, action groups, and alert processing rules in Azure Monitor ».

## L'essentiel en 5 lignes

- **Principe :** trois briques. La **règle** dit QUAND alerter, l'**action group** dit QUI prévenir et QUOI lancer, la **processing rule** dit SAUF ou EN PLUS.
- **Metric alert** : seuil numérique, rapide, **stateful** (se résout seule) ; **log search alert** : requête **KQL** exécutée à fréquence fixe, stateless ou **stateful** (option *Automatically resolve alerts*).
- **Activity log alert** : un événement du plan de contrôle (suppression, Service Health, Resource Health) ; toujours **stateless**, on la ferme à la main.
- L'**alert processing rule** agit **après** le déclenchement : elle **supprime** les notifications (maintenance) ou **ajoute** des action groups ; l'alerte reste visible.
- Sévérités **Sev0** (critique) à **Sev4** ; **5 action groups** maximum par règle ; alertes conservées **30 jours**.

## Vocabulaire et cycle de vie

| Élément | Rôle |
|---|---|
| Alert rule | Définition persistante : portée, signal, condition, fréquence, sévérité, actions |
| Alert (instance) | Créée quand la condition est vraie ; visible 30 jours dans **Monitor > Alerts** ; en lecture seule sauf la réponse utilisateur |
| Action group | Liste réutilisable de notifications et d'actions |
| Alert processing rule | Règle transverse qui modifie les actions des alertes déclenchées |

| Sévérité | Libellé |
|---|---|
| Sev0 | Critical |
| Sev1 | Error |
| Sev2 | Warning |
| Sev3 | Informational |
| Sev4 | Verbose |

- **Alert condition** : *Fired* puis *Resolved* (pour les règles stateful).
- **User response** : *New* → *Acknowledged* → *Closed* ; changer la réponse ne résout pas la condition.
- **Stateless** : une notification à **chaque** évaluation vraie ; l'alerte reste *Fired*.
- **Stateful** : une seule notification tant que la condition reste vraie, puis une notification de résolution.

Droits pour créer une règle : lecture sur la ressource cible, écriture sur le groupe de ressources qui contient la règle, lecture sur l'action group. **Monitoring Contributor** suffit (voir [Azure Monitor](01-azure-monitor.md)).

## Metric alerts : stateful et rapides

### Fonctionnement

- Évaluent une métrique à une **fréquence** (*evaluation frequency*, par exemple 1 min) sur une **fenêtre** (*window size / lookback*, par exemple 5 min) avec une **agrégation** (Average, Max, Min, Total, Count).
- **Stateful par défaut** : résolue quand la condition n'est plus vraie pendant **3 évaluations consécutives**.
- Plusieurs conditions sur **une seule ressource** : l'alerte se déclenche quand **toutes** sont vraies.
- **Dimensions** : surveiller chaque valeur séparément (par exemple chaque instance ou chaque API) avec une seule règle.

### Seuil statique ou dynamique

| Seuil | Quand l'utiliser | Réglages |
|---|---|---|
| **Static** | Limite connue (CPU > 90 %) | Opérateur + valeur |
| **Dynamic** | Comportement saisonnier, valeur « normale » inconnue | Sensibilité (High, Medium, Low), nombre de violations (*x of y*), date d'ignorance des données anciennes ; apprentissage par machine learning sur l'historique |

### Multi-ressources

- Une règle peut surveiller **plusieurs ressources du même type et de la même région** (abonnement, groupe de ressources ou liste) : VM, SQL Database, elastic pools, Key Vault, PostgreSQL Flexible Server, Data Collection Rules, Recovery Services vaults (métriques globales uniquement), etc.
- Non supporté pour les métriques **guest** de VM ni les métriques réseau de VM.
- Chaque ressource est évaluée séparément et produit sa propre alerte.

```bash
# Action group puis alerte CPU > 90 % (moyenne 5 min, évaluée chaque minute)
AGID=$(az monitor action-group show -g rg-mon -n ag-ops --query id -o tsv)
VMID=$(az vm show -g rg-app -n vm-web01 --query id -o tsv)
az monitor metrics alert create -n cpu-high -g rg-mon \
  --scopes $VMID \
  --condition "avg Percentage CPU > 90" \
  --window-size 5m --evaluation-frequency 1m \
  --severity 2 --action $AGID \
  --description "CPU moyen > 90 % sur 5 minutes"

# Seuil dynamique : sensibilité medium, 2 violations sur 4 périodes
az monitor metrics alert create -n cpu-anomaly -g rg-mon --scopes $VMID \
  --condition "avg Percentage CPU > dynamic medium 2 of 4" \
  --window-size 5m --evaluation-frequency 5m --action $AGID
```

```bicep
resource cpuAlert 'Microsoft.Insights/metricAlerts@2018-03-01' = {
  name: 'cpu-high'
  location: 'global'
  properties: {
    severity: 2
    enabled: true
    scopes: [ vmId ]
    evaluationFrequency: 'PT1M'
    windowSize: 'PT5M'
    criteria: {
      'odata.type': 'Microsoft.Azure.Monitor.SingleResourceMultipleMetricCriteria'
      allOf: [
        {
          name: 'cpu'
          criterionType: 'StaticThresholdCriterion'
          metricName: 'Percentage CPU'
          operator: 'GreaterThan'
          threshold: 90
          timeAggregation: 'Average'
        }
      ]
    }
    actions: [ { actionGroupId: agId } ]
  }
}
```

### Règles recommandées et AMBA (approfondissement)

- Pour une VM, un cluster AKS ou un workspace, le portail propose des **recommended alert rules** (CPU, mémoire disponible, disque, réseau) activables en un clic.
- À l'échelle d'une organisation : **Azure Monitor Baseline Alerts (AMBA)**, déployées par Azure Policy.

## Log search alerts : KQL

### Fonctionnement

- Exécutent une requête **KQL** sur un workspace (ou une ressource) à une fréquence donnée.
- Deux mesures possibles : le **nombre de lignes** retournées ou une **colonne numérique** calculée (`summarize avg(...)`).
- **Split by dimensions** : une alerte par valeur de colonne (par exemple par `Computer`).
- Résolution automatique (stateful) selon la fréquence : 1 min → après 10 min sans condition ; 5 à 15 min → après 3 périodes ; 15 min à 11 h → après 2 périodes ; 11 à 12 h → après 1 période.
- Limites stateful : 300 alertes par évaluation, 5 000 alertes déclenchées au total (par règle).
- Pour détecter une **absence de données** (VM silencieuse), Microsoft recommande une **metric alert** sur la métrique *Heartbeat* du workspace (agrégation Count, seuil égal à la granularité) ; une log search alert sur la table `Heartbeat` marche aussi mais réagit plus lentement.
- Seuil de silence retenu dans ces fiches : **15 minutes**. AMA envoie un heartbeat **par minute** ; 15 minutes laissent une marge pour la latence d'ingestion et évitent les fausses alertes.
- La **fenêtre** (*window size*) d'une log search alert borne les données lues : elle doit être **plus large** que le seuil, sinon une machine muette depuis toute la fenêtre n'a plus aucune ligne et ne déclenche rien.
- **Simple log search alerts** : évaluent chaque ligne, facturées comme une fréquence d'une minute, supportent les tables **Analytics et Basic**.

```kusto
// Exemple de requête d'alerte : erreurs applicatives > 10 en 15 min par machine
Event
| where EventLevelName == "Error" and Source == "MyApp"
| summarize ErrorCount = count() by Computer
| where ErrorCount > 10
```

```bash
LAWID=$(az monitor log-analytics workspace show -g rg-mon -n law-prod --query id -o tsv)
az monitor scheduled-query create -n vm-heartbeat-lost -g rg-mon \
  --scopes $LAWID \
  --condition "count 'HB' > 0" \
  --condition-query HB="Heartbeat | summarize LastSeen=max(TimeGenerated) by Computer | where LastSeen < ago(15m)" \
  --window-size 1h --evaluation-frequency 5m \
  --severity 1 --action-groups $AGID
```

Type de ressource : `Microsoft.Insights/scheduledQueryRules`.

## Activity log alerts : stateless

- Se déclenchent sur un **événement** de l'Activity log : opération administrative (suppression de VM, modification de NSG), affectation de stratégie, Autoscale, Security, Recommendation.
- **Toujours stateless** : l'alerte reste *Fired* ; on la ferme via la **user response**.
- Portée : abonnement, groupe de ressources ou ressource ; les règles au niveau tenant ou management group passent par `tenantScope`.
- Toutes les catégories sauf la catégorie *Alert* elle-même.

### Service Health et Resource Health

| Alerte | Déclencheur | Usage |
|---|---|---|
| **Service Health** | Incident Azure, maintenance planifiée, avis de santé, avis de sécurité dans vos régions et services | Être prévenu d'une panne de la plateforme |
| **Resource Health** | Changement d'état de santé d'une ressource (Available, Degraded, Unavailable, Unknown) | Savoir qu'une VM précise est indisponible pour une cause plateforme |

- Les alertes Service Health exigent un action group de région **Global**.
- Les alert processing rules **n'agissent pas** sur les alertes Service Health.

```bash
# Prévenir à chaque suppression de VM dans l'abonnement
SUB=/subscriptions/$(az account show --query id -o tsv)
az monitor activity-log alert create -n vm-deleted -g rg-mon --scope $SUB \
  --condition category=Administrative and operationName=Microsoft.Compute/virtualMachines/delete \
  --action-group $AGID --description "Suppression de VM"
```

### Autres types (à connaître de nom)

- **Smart detection** (Application Insights) : anomalies après une période d'apprentissage de 24 h.
- **Prometheus alerts** : groupes de règles PromQL sur un Azure Monitor workspace.
- **Query-based metric alerts** : en préversion publique.

## Action groups : qui prévenir et quoi faire

### Notifications (qui)

| Type | Détails |
|---|---|
| **Email Azure Resource Manager role** | Envoie aux membres d'un rôle **au niveau abonnement** : seulement Owner, Contributor, Reader, Monitoring Contributor, Monitoring Reader ; utilisateurs ou groupes Entra ; prise en compte jusqu'à 24 h |
| **Email** | Adresse saisie directement dans l'action group ; une nouvelle adresse doit être validée par un **code à usage unique (OTP) sous 30 minutes** (validation valable pour tout le tenant ; les emails « ARM role » n'en ont pas besoin) |
| **SMS** | Réponses possibles DISABLE, ENABLE, STOP, START, HELP |
| **Azure mobile app push** | Compte de l'application Azure |
| **Voice** | Appel vocal |

### Actions (quoi)

| Action | Usage typique |
|---|---|
| **Automation runbook** | Redémarrer une VM, augmenter la taille |
| **Azure Function** | Code personnalisé |
| **Logic App** | Workflow, poster dans Teams, créer un ticket |
| **Event Hubs** | Diffuser vers un SIEM ; seule action compatible Private Link / NSP |
| **ITSM** | ServiceNow et autres outils ITSM via le connecteur |
| **Webhook** | Appel HTTP POST ; nouvelles tentatives (jusqu'à 5) sur codes 408, 429, 503, 504 |
| **Secure webhook** | Webhook authentifié par Microsoft Entra ID |

### Règles à retenir

- Nom court (*short name*) : **12 caractères** maximum, affiché dans les SMS et emails.
- Région : **Global** (persisté dans au moins deux régions) ou **Regional** (pour la résidence des données).
- Jusqu'à **5 action groups** par alert rule ; les actions d'un groupe s'exécutent **en parallèle**.
- Activer le **common alert schema** pour recevoir une charge utile identique quel que soit le type d'alerte.
- Bouton **Test action group** pour valider avant la production.
- Limites de débit par destinataire (SMS, voix, email) : voir la page des limites de service.

```bash
az monitor action-group create -g rg-mon -n ag-ops --short-name ops \
  --action email admin admin@contoso.com \
  --action sms oncall 33 612345678 \
  --action webhook hook https://ops.contoso.com/alert
```

```powershell
$email = New-AzActionGroupEmailReceiverObject -Name admin -EmailAddress admin@contoso.com
New-AzActionGroup -ResourceGroupName rg-mon -Name ag-ops -Location global `
  -GroupShortName ops -EmailReceiver $email
```

## Alert processing rules : supprimer ou ajouter

### Les deux types

| Type (`--rule-type`) | Effet | Cas d'usage |
|---|---|---|
| **Suppression** (`RemoveAllActionGroups`) | Retire tous les action groups des alertes concernées ; les alertes restent créées et visibles | Fenêtre de maintenance, week-end, test |
| **Apply action group** (`AddActionGroups`) | Ajoute un ou plusieurs action groups | Un seul point de notification pour tout un abonnement ; alertes sans règle (Azure Backup, VM insights guest health, Stack Edge, Stack Hub) |

- La suppression **l'emporte** sur l'ajout si les deux s'appliquent.
- Les notifications supprimées **ne sont pas renvoyées** à la fin de la fenêtre.

### Portée, filtres, planning

- **Portée** : ressources, groupes de ressources ou abonnement, dans **un même abonnement**.
- **Filtres** (combinés en **ET**, chaque filtre jusqu'à 5 valeurs en **OU**) : alert context, alert rule ID, alert rule name, description, monitor condition, monitor service, resource, resource group, resource type, severity.
- **Planning** : toujours, une fois (début et fin), récurrent (quotidien ou hebdomadaire, avec fuseau horaire).
- Prise en compte : jusqu'à **30 minutes**.
- Type de ressource : `Microsoft.AlertsManagement/actionRules`.

```bash
az extension add --name alertsmanagement

# Couper les notifications du groupe rg-app chaque samedi et dimanche
az monitor alert-processing-rule create -n maint-weekend -g rg-mon \
  --scopes /subscriptions/<sub-id>/resourceGroups/rg-app \
  --rule-type RemoveAllActionGroups \
  --schedule-recurrence-type Weekly --schedule-recurrence Saturday Sunday \
  --schedule-time-zone "Romance Standard Time"

# Envoyer toutes les alertes Sev0 et Sev1 de l'abonnement à l'astreinte
az monitor alert-processing-rule create -n sev01-oncall -g rg-mon \
  --scopes /subscriptions/<sub-id> \
  --rule-type AddActionGroups --action-groups $AGID \
  --filter-severity Equals Sev0 Sev1
```

```powershell
Set-AzAlertProcessingRule -ResourceGroupName rg-mon -Name maint-once `
  -Scope "/subscriptions/<sub-id>/resourceGroups/rg-app" `
  -AlertProcessingRuleType RemoveAllActionGroups `
  -ScheduleStartDateTime "2026-12-24 22:00:00" -ScheduleEndDateTime "2026-12-25 06:00:00"
```

## Tableaux de comparaison / de décision

### Quel type d'alerte ?

| Besoin | Type d'alerte |
|---|---|
| CPU, mémoire, latence, seuil numérique, réaction rapide | Metric alert |
| Plusieurs VM de la même région avec une seule règle | Metric alert multi-ressources |
| Événement Windows, ligne de log, corrélation de tables | Log search alert |
| Quelqu'un supprime une ressource ou modifie un NSG | Activity log alert |
| Panne Azure dans la région | Service Health alert |
| Une ressource précise devient indisponible | Resource Health alert |
| Seuil inconnu, valeurs saisonnières | Metric alert avec dynamic threshold |

### Stateful ou stateless ?

| Type | Comportement par défaut | Résolution |
|---|---|---|
| Metric alert | Stateful | Automatique après 3 évaluations sans condition |
| Log search alert | Stateful (option *Automatically resolve alerts*) | Selon la fréquence d'évaluation |
| Activity log alert | Stateless (toujours) | Manuelle (user response *Closed*) |

### Où agir ?

| Problème | Outil |
|---|---|
| Ne plus recevoir d'emails pendant la maintenance sans toucher aux règles | Alert processing rule de suppression |
| Ajouter le même destinataire à 200 règles | Alert processing rule *Apply action group* |
| Recevoir les alertes intégrées d'Azure Backup | Alert processing rule *Apply action group* (voir [Rapports et alertes backup](07-rapports-alertes-backup.md)) |
| Lancer un script de correction | Action group → runbook ou Function |
| Poster dans Teams | Action group → Logic App |

## Pièges d'examen

- Les alertes d'**Activity log** sont **stateless** : elles ne passent jamais en *Resolved* toutes seules.
- Une alert processing rule de **suppression** n'empêche pas la création de l'alerte : seulement les notifications et actions.
- Les alert processing rules ne s'appliquent **pas** aux alertes **Service Health**.
- **Email ARM role** ne fonctionne qu'avec 5 rôles (Owner, Contributor, Reader, Monitoring Contributor, Monitoring Reader) attribués au niveau **abonnement**.
- Service Health exige un action group de région **Global**.
- Une metric alert multi-ressources exige **même type et même région** ; pas pour les métriques guest de VM.
- Nom court de l'action group : **12 caractères** maximum.
- Jusqu'à **5** action groups par règle, pas plus.
- Les instances d'alerte ne sont conservées que **30 jours** dans Monitor > Alerts.
- Détecter une VM muette avec une log search alert dont la fenêtre est plus courte que le seuil de silence : la machine disparaît des résultats et l'alerte ne part jamais.

## Questions flash

1. Vous devez être prévenu dès qu'une VM est supprimée dans l'abonnement. Quel type d'alerte ?
<details><summary>Réponse</summary>

Une activity log alert sur l'opération `Microsoft.Compute/virtualMachines/delete` (catégorie Administrative).
</details>

2. Une metric alert CPU est stateful. Quand passe-t-elle en Resolved ?
<details><summary>Réponse</summary>

Quand la condition n'est plus remplie pendant 3 évaluations consécutives.
</details>

3. Comment couper les notifications chaque dimanche de 2 h à 6 h sans désactiver les règles ?
<details><summary>Réponse</summary>

Une alert processing rule de type suppression (RemoveAllActionGroups) avec un planning récurrent hebdomadaire.
</details>

4. Combien d'action groups peut-on lier à une alert rule ?
<details><summary>Réponse</summary>

Jusqu'à 5.
</details>

5. Vous voulez notifier tous les Owners de l'abonnement sans lister leurs adresses. Quelle notification ?
<details><summary>Réponse</summary>

Email Azure Resource Manager role, rôle Owner (attribution au niveau abonnement).
</details>

6. Une seule règle doit surveiller le CPU de 40 VM de West Europe. Est-ce possible ?
<details><summary>Réponse</summary>

Oui : metric alert multi-ressources (même type, même région), avec une alerte distincte par VM.
</details>

7. Quel action permet de publier un message dans Microsoft Teams ?
<details><summary>Réponse</summary>

Une Logic App appelée par l'action group.
</details>

8. Les alertes d'Azure Backup n'ont pas de règle à modifier. Comment les envoyer par email ?
<details><summary>Réponse</summary>

Avec une alert processing rule de type Apply action group ciblant le coffre (ou l'abonnement), qui ajoute un action group email.
</details>

9. Un seuil fixe génère trop de faux positifs parce que la charge varie selon l'heure. Que faire ?
<details><summary>Réponse</summary>

Utiliser un dynamic threshold (sensibilité Medium ou Low) et/ou augmenter la fenêtre d'agrégation.
</details>

10. Une suppression et un ajout d'action group s'appliquent à la même alerte. Que se passe-t-il ?
<details><summary>Réponse</summary>

La suppression a la priorité : aucune action n'est exécutée.
</details>

## Sources

- https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-overview — alert rules, états, stateful/stateless, résolution, 30 jours
- https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-types — types d'alertes, multi-ressources, dynamic thresholds, log search, activity log
- https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/action-groups — notifications, validation OTP des emails, actions, 5 action groups, short name, Global/Regional, webhook retries
- https://learn.microsoft.com/en-us/azure/azure-monitor/vm/monitor-virtual-machine-alerts — heartbeat par minute, metric alert Heartbeat recommandée, latence d'ingestion
- https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-processing-rules — suppression vs apply, filtres, planning, 30 minutes, Service Health exclu
- https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-create-log-alert-rule — log search alerts et options
- https://learn.microsoft.com/en-us/azure/service-health/alerts-activity-log-service-notifications-portal — alertes Service Health
- https://learn.microsoft.com/en-us/cli/azure/monitor/metrics/alert — syntaxe `az monitor metrics alert create`
- https://learn.microsoft.com/en-us/cli/azure/monitor/alert-processing-rule — syntaxe `az monitor alert-processing-rule create`
