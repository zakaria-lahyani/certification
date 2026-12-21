# Remédiation automatique — FinOps Certified Engineer
> Fiche détaillée du sujet « Remédiation » de la mind map de [05 — Automatisation et gouvernance](../05-automatisation-gouvernance.md). Domaine officiel : **Automation** (thème officiel du cours ; liens avec *Optimizations* ; capabilities *Automation, Tools & Services* et *Governance, Policy & Risk*).

## L'essentiel en 5 lignes
- Cinq patterns : **événementiel** (création → bus d'événements → fonction), **planifié** (timer → requête → action), **sur seuil** (budget → action group / budget action), **politique** (`modify` / `deployIfNotExists` + tâche de remédiation, AWS Config + SSM), **ChatOps** (proposition → approbation → exécution journalisée).
- Un budget **n'arrête rien** seul : Azure = budget → **action group** (scopes **subscription et resource group** seulement) → Logic App / runbook / Function ; AWS = **Budgets actions** (IAM policy, SCP, EC2/RDS, automatique ou après approbation) ; GCP = budget → **Pub/Sub** → fonction.
- **Cloud Custodian** : règles YAML multi-cloud ; Azure `azure-periodic` (cron) et `azure-event-grid` (événements `write`/`delete`) ; AWS `periodic`, `cloudtrail`, `config-rule`… ; `--dryrun` évalue sans agir ; cycle `mark-for-op` → `marked-for-op`.
- Séquence sûre : **dry-run, notifier, attendre, agir, tracer** ; préférer **stop / scale down** à **delete**, **snapshot** avant suppression, **tag d'exclusion** revu, **plafond d'actions** par exécution.
- Risques à gouverner : faux positifs, *Service Impact*, **automatisations qui se contredisent** (inventaire et propriétaires), **alert fatigue**, identité d'automatisation trop privilégiée.

## Événement vers fonction
### Chaîne type
| Cloud | Source de l'événement | Bus | Exécution |
|---|---|---|---|
| Azure | Activity Log (écriture ARM) | **Event Grid** (événements de souscription) | Function, Logic App |
| AWS | **CloudTrail** (appel API) | **EventBridge** | Lambda ; SSM Automation |
| GCP | Cloud Audit Logs | **Eventarc** / Pub/Sub | Cloud Run functions |

- Usage : **auto-tag `created-by`** (l'identité du créateur est dans l'événement), refus ou correction immédiate, notification du propriétaire.
- Latence : secondes à minutes, contre 24 h pour un job quotidien.

### Exemple Custodian événementiel (Azure)
Adapté de l'exemple officiel `azure-event-grid` :
```yaml
policies:
  - name: tag-vm-creator
    resource: azure.vm
    mode:
      type: azure-event-grid
      events:
        - resourceProvider: Microsoft.Compute/virtualMachines
          event: write
    filters:
      - "tag:CreatorEmail": null
    actions:
      - type: auto-tag-user
        tag: CreatorEmail
```
- Custodian déploie lui-même la fonction Azure et l'abonnement Event Grid ; les fonctions Event Grid écoutent les événements **write** et **delete**.
- Équivalent AWS : mode `cloudtrail` (événement `RunInstances`, par exemple) avec action de tag.

## Job planifié
### Chaîne type
Timer (cron) → requête d'inventaire (Resource Graph, Custodian, tables système, AWS Config) → filtre → action (tag, stop, notify, delete) → rapport.

| Usage | Exemple |
|---|---|
| Arrêts nocturnes | VM `env=dev` arrêtées à 19 h, redémarrées à 7 h (filtres Custodian `offhour` / `onhour` sur `azure.vm`) |
| Nettoyage d'orphelins | Disques non attachés, IP libres, snapshots hors rétention |
| Rapport de conformité | Ressources sans `owner`, par équipe |
| Rightsizing | Analyse de métriques → ticket ou PR |

### Exemple Custodian planifié : marquer, attendre, supprimer
```yaml
policies:
  - name: disques-orphelins-marquer
    resource: azure.disk
    mode:
      type: azure-periodic
      schedule: '0 0 6 * * *'       # cron à 6 champs (secondes en premier)
    filters:
      - type: value
        key: managedBy              # null = attaché à aucune VM
        value: null
      - type: value
        key: properties.timeCreated
        value_type: age
        op: greater-than
        value: 14
      - "tag:finops-exclude": absent
    actions:
      - type: mark-for-op           # tag avec la date d'action prévue
        op: delete
        days: 7                     # délai de grâce
      - type: notify                # message au propriétaire (via c7n-mailer)
        template: default
        to: [ resource-owner ]
        transport:
          type: asq
          queue: https://STORAGE.queue.core.windows.net/c7n-mailer

  - name: disques-orphelins-supprimer
    resource: azure.disk
    filters:
      - type: marked-for-op         # délai écoulé
        op: delete
      - type: value
        key: managedBy              # toujours orphelin
        value: null
    actions:
      - type: snapshot              # filet de sécurité
      - type: delete
```
- `managedBy: null` = filtre de l'exemple officiel *orphaned-disk* ; actions et filtres de `azure.disk` vérifiés (`mark-for-op`, `marked-for-op`, `snapshot`, `delete`, `notify`, `logic-app`, `webhook`, `offhour`, `cost`, `advisor-recommendation`).
- Format exact du bloc `notify` / `transport` : à vérifier dans la doc c7n-mailer.
- La seconde règle n'a pas de `mode` : elle tourne en **pull** (lancée par `custodian run`, par exemple depuis un pipeline planifié).

```bash
custodian validate disques.yml
custodian run --dryrun -s out disques.yml   # filtres évalués, actions NON exécutées
custodian report -s out disques.yml --format grid
```

## Sur seuil : budgets et alertes as code
### Azure : budget → action group → automatisation
```bicep
targetScope = 'resourceGroup'

param alertEmail string
param amount int = 1000
param startDate string = utcNow('yyyy-MM-01')   // 1er du mois courant
param logicAppId string
param logicAppCallbackUrl string

resource ag 'Microsoft.Insights/actionGroups@2023-01-01' = {
  name: 'ag-finops-budget'
  location: 'global'
  properties: {
    groupShortName: 'finopsbud'          // 12 caractères max
    enabled: true
    logicAppReceivers: [
      {
        name: 'stop-dev-vms'
        resourceId: logicAppId
        callbackUrl: logicAppCallbackUrl
        useCommonAlertSchema: false
      }
    ]
  }
}

resource budget 'Microsoft.Consumption/budgets@2026-06-01' = {
  name: 'budget-dev'
  properties: {
    category: 'Cost'
    amount: amount
    timeGrain: 'Monthly'
    timePeriod: { startDate: startDate }
    notifications: {
      actual80: {
        enabled: true
        operator: 'GreaterThanOrEqualTo'
        threshold: 80
        thresholdType: 'Actual'
        contactEmails: [ alertEmail ]
        contactGroups: [ ag.id ]
      }
      forecast100: {
        enabled: true
        operator: 'GreaterThan'
        threshold: 100
        thresholdType: 'Forecasted'
        contactEmails: [ alertEmail ]
        contactGroups: [ ag.id ]
      }
    }
  }
}
```
| Propriété | Règle (doc) |
|---|---|
| `timePeriod.startDate` | **1er du mois**, au plus 12 mois dans le futur ; `endDate` par défaut à 10 ans |
| `timeGrain` | `Monthly`, `Quarterly`, `Annually` ; `BillingMonth`, `BillingQuarter`, `BillingAnnual` pour certains contrats |
| `threshold` | Toujours un **pourcentage**, entre 0 et 1000 |
| `thresholdType` | `Actual` ou `Forecasted` |
| `operator` | `EqualTo`, `GreaterThan`, `GreaterThanOrEqualTo` |
| `notifications` | **5** au plus par budget |
| `contactGroups` | Action groups, **uniquement** aux scopes subscription et resource group |

- Scénario officiel Microsoft : budget mensuel de 1 000 $ ; à **80 %**, une Logic App appelle un **runbook Azure Automation** qui arrête les VM du RG *Optional* ; à **100 %**, toutes les VM. L'action group peut aussi appeler directement le runbook si un seul seuil suffit.
- Limites : *« Resources aren't affected, and your consumption isn't stopped »* ; données disponibles en **8 à 24 h**, budgets évalués **toutes les 24 h**, e-mail en général dans l'heure qui suit : ce n'est **pas** un disjoncteur temps réel. Les budgets évaluent le **coût réel**, **sans amortissement** (achats de réservation inclus, filtrables).
- Équivalent Terraform : ressources budget du provider `azurerm` (noms selon la version du provider, à vérifier) ou `azapi_resource` sur `Microsoft.Consumption/budgets`. Bases des budgets Azure : fiche AZ-104 [Coûts](../../../04-az-104/topics/01-identites-gouvernance/04-couts.md) ; budgets comme outil de pilotage : [05-budgets-dashboards](../04-valeur-prevision/05-budgets-dashboards.md).

### AWS Budgets actions
- Actions : appliquer une **IAM policy** ou une **SCP**, cibler des **instances EC2 ou RDS** ; exécution **automatique** ou **après approbation**.
- Plusieurs actions possibles au même seuil (ex. à 90 % du prévisionnel : IAM `Deny` sur la création d'EC2 + arrêt d'instances ciblées).
- Depuis le compte de management : SCP sur un autre compte possible, mais **pas** de ciblage EC2/RDS d'un autre compte.
- Rôle IAM dédié pour que Budgets exécute l'action ; historique des actions sur 60 jours dans la console (CloudTrail au-delà).

### GCP
- Budget → **notifications programmatiques** sur un topic **Pub/Sub** (plusieurs messages par jour, `costAmount`, `budgetAmount`, `alertThresholdExceeded`, `forecastThresholdExceeded`) → fonction.
- Livraison *at-least-once* : doublons et désordre possibles, l'action doit être **idempotente**. Un exemple officiel coupe la facturation du projet : radical, réservé aux bacs à sable.

## Politique : remédier à l'échelle
| Cloud | Mécanisme | Point clé |
|---|---|---|
| Azure | `modify` / `deployIfNotExists` + **tâche de remédiation** | Identité managée de l'assignation ; sans tâche, l'existant reste non conforme |
| AWS | **AWS Config** rule + **SSM Automation** (manuelle ou automatique) | Retries configurables (ex. 5 en 300 s) ; auto-remédiation basée sur un instantané de conformité périodique, elle peut viser une ressource déjà corrigée |
| GCP | Pas de remédiation native des org policies | Fonction sur Eventarc, ou IaC |

```bash
az policy remediation create -n rem-cost-center -g rg-data \
  --policy-assignment inherit-cost-center
az policy remediation show -n rem-cost-center -g rg-data --query provisioningState
```

## ChatOps approbation
1. Le job détecte (ex. « 12 disques orphelins dans `rg-data-dev`, 340 €/mois »).
2. Le bot poste dans le canal de l'**équipe propriétaire** (tag `team`), avec contexte et coût.
3. Boutons **Approuver / Reporter de 30 jours / Exclure** ; l'exclusion pose le tag avec une date de revue.
4. L'exécution est **journalisée** (qui a approuvé, quoi, quand, quelle règle).
- Implémentation : Custodian `logic-app` ou `webhook` vers Teams / Slack, Logic App avec carte adaptative, Lambda + Slack (pratique courante).
- Bon niveau pour : rightsizing, suppression en prod, règle récente ([02-maturite](02-maturite.md)).

## Dry run et exclusions
### Checklist de mitigation des risques
- [ ] **Dry-run / report-only** d'abord, avec mesure des faux positifs.
- [ ] **Hors-prod d'abord**, puis élargir par scope (resource selectors Azure, OU AWS).
- [ ] **Propriétaire** identifié (tag `owner`) et **notifié avant** l'action ; **délai de grâce**.
- [ ] **Tag d'exclusion** documenté (`finops-exclude`, `schedule=off`) et revu périodiquement (pas d'exclusion « pour toujours »).
- [ ] Préférer **stop / scale down** à **delete** ; **snapshot / backup** avant suppression ; rollback testé.
- [ ] **Rayon d'impact limité** : plafond d'actions par exécution (ex. 20 ressources), arrêt si dépassé.
- [ ] **Journalisation** de chaque action (qui, quoi, pourquoi, règle) et rapport.
- [ ] **Identité à moindre privilège** pour l'automatisation (pas Owner partout).
- [ ] **Inventaire des automatisations** avec propriétaires : éviter les **conflits** (un scheduler arrête, un autre redémarre ; un outil tague, un autre retire).
- [ ] **Alertes utiles** : regrouper, router vers le propriétaire, seuils pertinents (éviter l'**alert fatigue**).
- [ ] Revue régulière des règles (KPI *False Positive Rate*, *Service Impact*).

### Le cas des automatisations qui se contredisent
- Symptôme : un scheduler arrête les VM dev à 19 h, une automatisation d'auto-réparation les redémarre.
- Cause : pas d'**inventaire** ni de **propriétaire** par automatisation, pas de convention commune.
- Correctif : inventaire, tag de planification partagé lu par les deux outils, exclusions, tests avant déploiement. Ce n'est pas un problème d'outil mais de **gouvernance**.

## Tableaux de comparaison / de décision
| Pattern | Chaîne type | Latence | Usage |
|---|---|---|---|
| **Événementiel** | Activity Log / CloudTrail / Audit Logs → Event Grid / EventBridge / Eventarc → fonction | Secondes à minutes | Auto-tag `created-by`, correction immédiate |
| **Planifié** | Timer → requête → action | Heures (fréquence du job) | Arrêts nocturnes, nettoyage |
| **Sur seuil** | Budget → action group / budget action / Pub/Sub | **Jusqu'à ~24 h+** | Freiner le hors-prod |
| **Politique** | `modify` / DINE + remédiation ; Config + SSM | Minutes à 24 h | Tags et configs à l'échelle |
| **ChatOps** | Bot → approbation → exécution journalisée | Temps humain | Semi-automatique, prod |

| Besoin | Pattern |
|---|---|
| Tag `created-by` en quelques minutes | Événementiel |
| Stopper le dev chaque soir | Planifié |
| Freiner une souscription dev qui dépasse son budget | Sur seuil |
| Corriger 5 000 ressources sans tag hérité | Politique + remédiation |
| Supprimer des snapshots en prod | ChatOps (approbation) |

## Pièges d'examen
- Croire qu'un budget Azure ou GCP **arrête** les ressources : il notifie ; l'action se branche (action group, Pub/Sub).
- Action group sur un budget de **management group** : non supporté (subscription et RG seulement).
- Compter sur un budget comme **disjoncteur temps réel** : données à 8–24 h, évaluation toutes les 24 h.
- AWS Budgets actions n'agissent **que si elles sont configurées** ; depuis le management account, pas de ciblage EC2/RDS d'un autre compte.
- Supprimer directement sans **snapshot**, sans délai de grâce, sans notification.
- Pattern **mensuel** pour un besoin quasi temps réel (`created-by`) : il faut l'événementiel.
- Ajouter des alertes pour résoudre un conflit d'automatisations : c'est l'**inventaire** qui manque.
- `modify` sans **tâche de remédiation** : l'existant reste non conforme.
- Action GCP non idempotente sur Pub/Sub (*at-least-once*) : doublons.

## Questions flash
1. Chaîne Azure pour arrêter des VM dev quand le prévisionnel dépasse 100 % ?
<details><summary>Réponse</summary>

Budget (subscription ou RG) avec notification `Forecasted` → `contactGroups` = **action group** → Logic App / runbook / Function qui arrête les VM taguées dev.
</details>

2. À quels scopes un budget Azure peut-il appeler un action group ?
<details><summary>Réponse</summary>

**Subscription** et **resource group** uniquement.
</details>

3. Combien de notifications par budget Azure ?
<details><summary>Réponse</summary>

**5** au plus.
</details>

4. Quelles actions AWS Budgets peut-il exécuter ?
<details><summary>Réponse</summary>

Appliquer une **IAM policy** ou une **SCP**, cibler des instances **EC2 / RDS** ; automatiquement ou après approbation.
</details>

5. Modes Custodian Azure pour le planifié et l'événementiel ?
<details><summary>Réponse</summary>

**`azure-periodic`** (cron) et **`azure-event-grid`** (événements write / delete).
</details>

6. Que fait `custodian run --dryrun` ?
<details><summary>Réponse</summary>

Évalue les filtres et produit le rapport **sans exécuter** les actions.
</details>

7. Pattern pour taguer le créateur d'une VM en quelques minutes ?
<details><summary>Réponse</summary>

**Événementiel** : événement de création → bus → fonction qui lit l'identité dans l'événement.
</details>

8. Comment AWS Config corrige-t-il une ressource non conforme ?
<details><summary>Réponse</summary>

Par un document **SSM Automation** associé à la règle, en remédiation manuelle ou automatique (avec retries).
</details>

9. Pourquoi l'action déclenchée par Pub/Sub doit-elle être idempotente ?
<details><summary>Réponse</summary>

Livraison **at-least-once** : messages dupliqués ou désordonnés possibles.
</details>

10. Un scheduler arrête des VM qu'une autre automatisation redémarre : correctif ?
<details><summary>Réponse</summary>

**Inventaire** des automatisations avec propriétaires, convention commune (tag de planification), exclusions et tests avant déploiement.
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets — budget qui n'arrête rien, 8–24 h, 24 h, action groups subscription/RG, coût réel sans amortissement
- https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/cost-management-budget-scenario — scénario 80 % / 100 %, Logic App, runbook Automation
- https://learn.microsoft.com/en-us/azure/templates/microsoft.consumption/budgets?pivots=deployment-language-bicep — API 2026-06-01, 5 notifications, threshold 0–1000, startDate, contactGroups
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-modify — remédiation de l'existant
- https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-controls.html — budget actions
- https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-action-review.html — approbation, historique 60 jours
- https://docs.aws.amazon.com/config/latest/developerguide/remediation.html — remédiation SSM Automation
- https://docs.aws.amazon.com/config/latest/developerguide/setup-autoremediation.html — retries, instantané de conformité
- https://docs.cloud.google.com/billing/docs/how-to/budgets-programmatic-notifications — Pub/Sub, payload, at-least-once
- https://cloudcustodian.io/docs/azure/advanced/azurefunctions.html — modes `azure-periodic`, `azure-event-grid`
- https://cloudcustodian.io/docs/azure/resources/disk.html — filtres et actions `azure.disk`, exemple orphaned-disk
- https://cloudcustodian.io/docs/aws/lambda.html — modes AWS (periodic, cloudtrail, config-rule…)
