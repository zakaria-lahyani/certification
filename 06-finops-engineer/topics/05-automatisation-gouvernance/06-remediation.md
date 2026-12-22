# Remédiation automatique — FinOps Certified Engineer
> Fiche détaillée du sujet « Remédiation » de la mind map de [05 — Automatisation et gouvernance](../05-automatisation-gouvernance.md). Domaine officiel : **Automation** (thème officiel du cours ; liens avec *Optimizations* ; capabilities *Automation, Tools & Services* et *Governance, Policy & Risk*).

## L'essentiel en 5 lignes
- **Principe** : on remédie par la voie la moins risquée : **dry-run, notifier, attendre, agir, tracer** ; stop avant delete, snapshot avant suppression.
- Cinq patterns : **événementiel**, **planifié**, **sur seuil** (budget), **politique** (remédiation `modify`, Config + SSM), **ChatOps** (approbation humaine journalisée).
- Un budget **n'arrête rien** seul : Azure → action group (subscription ou RG) ; AWS → Budgets actions ; GCP → Pub/Sub puis fonction.
- **Cloud Custodian** : règles YAML multi-cloud, modes planifiés et événementiels, `--dryrun` sans action, cycle `mark-for-op` puis `marked-for-op`.
- Risques à gouverner : faux positifs, *Service Impact*, automatisations **contradictoires** (inventaire), **alert fatigue**, identité trop privilégiée.

## Pattern événementiel : un événement déclenche une fonction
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
- Modes d'exécution de Custodian : sans `mode`, la règle tourne en `pull` (lancée par `custodian run`) ; Azure `azure-periodic` (cron) et `azure-event-grid` ; AWS `periodic`, `cloudtrail`, `config-rule`, `ec2-instance-state`… ; GCP `gcp-audit`, `gcp-periodic`.

## Pattern planifié : un job sur minuterie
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
        subject: Disque orphelin, suppression dans 7 jours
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
- `managedBy: null` reprend le filtre de l'exemple officiel *orphaned-disk*. `azure.disk` propose notamment les actions `mark-for-op`, `snapshot`, `delete`, `notify`, `logic-app`, `webhook` et les filtres `marked-for-op`, `offhour`, `cost`, `advisor-recommendation`.
- Bloc `notify` : `template`, `subject`, `to` (adresse e-mail, ou `resource-owner` = contact lu dans le tag `OwnerContact` de la ressource, ou un tag choisi via `contact_tags` du mailer), `transport` de type `asq` avec l'URL de la file Azure Storage lue par **c7n-mailer**.
- La seconde règle n'a pas de `mode` : elle tourne en **pull** (lancée par `custodian run`, par exemple depuis un pipeline planifié).

```bash
custodian validate disques.yml
custodian run --dryrun -s out disques.yml   # filtres évalués, actions NON exécutées
custodian report -s out disques.yml --format grid
```

## Sur seuil : un budget déclenche l'automatisation
Règle : un budget **n'arrête rien** et réagit avec ~24 h de retard ; il sert de **déclencheur** à une automatisation, jamais de disjoncteur temps réel. Propriétés, délais, Bicep et Terraform : [Budgets et dashboards](../04-valeur-prevision/05-budgets-dashboards.md).

| Cloud | Chaîne d'automatisation | Point propre à l'automatisation |
|---|---|---|
| Azure | Notification `Actual` / `Forecasted` → **action group** → Logic App, runbook Automation, Function | Action group seulement aux scopes subscription et RG ; scénario Microsoft : à 80 % arrêt des VM *Optional*, à 100 % toutes les VM |
| AWS | **Budgets actions** : IAM policy, SCP, instances EC2/RDS | Automatique ou *requires approval* ; rôle IAM dédié ; historique des actions 60 jours dans la console |
| GCP | Notifications programmatiques **Pub/Sub** → fonction | Livraison *at-least-once* : action **idempotente** ; couper la facturation du projet reste réservé aux bacs à sable |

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

## ChatOps : proposer, approuver, exécuter
1. Le job détecte (ex. « 12 disques orphelins dans `rg-data-dev`, 340 €/mois »).
2. Le bot poste dans le canal de l'**équipe propriétaire** (tag `team`), avec contexte et coût.
3. Boutons **Approuver / Reporter de 30 jours / Exclure** ; l'exclusion pose le tag avec une date de revue.
4. L'exécution est **journalisée** (qui a approuvé, quoi, quand, quelle règle).
- Implémentation : Custodian `logic-app` ou `webhook` vers Teams / Slack, Logic App avec carte adaptative, Lambda + Slack (pratique courante).
- Bon niveau pour : rightsizing, suppression en prod, règle récente ([02-maturite](02-maturite.md)).

## Dry-run, exclusions et maîtrise des risques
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
- Compter sur un budget comme **disjoncteur temps réel**, ou brancher un action group sur un budget de management group (non supporté).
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

3. Une AWS Budgets action configurée en *requires approval* : que se passe-t-il au seuil ?
<details><summary>Réponse</summary>

L'action passe au statut **Requires approval** et attend qu'un humain la lance (*Run action*) : c'est le palier semi-automatique.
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
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-modify — remédiation de l'existant
- https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-controls.html — budget actions
- https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-action-review.html — approbation, historique 60 jours
- https://docs.aws.amazon.com/config/latest/developerguide/remediation.html — remédiation SSM Automation
- https://docs.aws.amazon.com/config/latest/developerguide/setup-autoremediation.html — retries, instantané de conformité
- https://docs.cloud.google.com/billing/docs/how-to/budgets-programmatic-notifications — Pub/Sub, payload, at-least-once
- https://cloudcustodian.io/docs/azure/advanced/azurefunctions.html — modes `azure-periodic`, `azure-event-grid`
- https://cloudcustodian.io/docs/azure/resources/disk.html — filtres et actions `azure.disk`, exemple orphaned-disk
- https://cloudcustodian.io/docs/aws/lambda.html — modes AWS (periodic, cloudtrail, config-rule…)
