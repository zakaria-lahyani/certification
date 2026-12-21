# Automatisation et gouvernance (FinOps as code)
> FinOps Certified Engineer · [Programme](../README.md) · [Suivi](../suivi.md)

Topic officiel du cours : **Automation** (+ liens avec *Data-Driven Decision Making*, *Partnerships*, *FOCUS*, *The Iron Triangle*).
Capabilities : **Automation, Tools & Services** et **Governance, Policy & Risk** (domaine *Manage the FinOps Practice*). Les bases (définitions, 3 volets, guidelines/guardrails/automation) sont dans la fiche FOCP [06 — Manage the FinOps Practice](../../03-finops-practitioner/topics/06-manage-finops-practice.md) ; ici on descend au niveau **ingénieur**.
Objectif : que la conformité ne dépende **pas** de la bonne volonté individuelle ; le coût est contrôlé **avant** d'être engagé, et ce qui passe quand même est détecté et corrigé automatiquement.

## Fiches détaillées par sujet
- [Quoi automatiser](05-automatisation-gouvernance/01-quoi-automatiser.md) — grille réversible/fréquent/petit, ingestion FOCUS, tagging et anomalies, planification et nettoyage, engagements avec humain, plafonds IA, SaaS
- [Maturité](05-automatisation-gouvernance/02-maturite.md) — manuel, semi-automatique, full auto encadré ; crawl/walk/run des deux capabilities et écart shift-left vs grille
- [Policy as code](05-automatisation-gouvernance/03-policy-as-code.md) — effets et assignations Azure Policy, SCP, tag policies et AWS Config, org policies GCP, OPA/Conftest, Checkov, Sentinel
- [Guardrail ou gate](05-automatisation-gouvernance/04-guardrail-ou-gate.md) — guardrail automatique, gate d'approbation ciblé, exceptions tracées (exemptions Azure), Iron Triangle
- [CI CD](05-automatisation-gouvernance/05-ci-cd.md) — policy check IaC, coût dans la PR (Infracost, guardrails), warn ou fail, runtime comme filet
- [Remédiation](05-automatisation-gouvernance/06-remediation.md) — patterns événementiel, planifié, sur seuil (budgets as code), politique, ChatOps ; Cloud Custodian ; checklist de risques
- [Outillage](05-automatisation-gouvernance/07-outillage.md) — natif, tiers, open source, interne ; OpenCost, Custodian, Infracost ; critères officiels et FOCUS ; ROI
- [Mesure](05-automatisation-gouvernance/08-mesure.md) — KPIs Governance et Tools avec formules et calculs, FPR, Service Impact, culture d'ingénierie

## Ce qu'il faut maîtriser

### 1. Rappels du Framework utiles pour l'ingénieur

- **FinOps Automation Solution** : *« scripting, workflows, APIs, or other programmatic approaches »* pour automatiser des activités FinOps répétables.
- **Shift-Left FinOps** : l'outil affiche un signal de coût ou **bloque** une action *« before the cost is incurred, not after »*.
- **Guardrails** : *« mandatory pathways »* (workflows d'approbation, contrôles d'architecture, blocage automatique). **Automation** : *« encodes policy compliance directly into systems »* (policy as code, détection et remédiation automatiques) ; sa part **croît avec la maturité**.
- **Policy as code** : les règles sont versionnées, revues (PR), testées et déployées comme du code, avec un historique et un rollback.

Maturité (les deux capabilities, formulations officielles résumées) :

| | Crawl | Walk | Run |
|---|---|---|---|
| Automation, Tools & Services | Script ou dashboard **lancé à la main** qui repère le gaspillage **après coup** ; pas d'analyse build/buy | Script **planifié** (ex. chaque nuit) mais **pas encore** dans la CI/CD ni le flux de PR ; analyse build/buy de base | Analyse build/buy **documentée**, ROI réel comparé au projeté, réévaluation continue face au marché |
| Governance, Policy & Risk | Politiques **réactives et manuelles**, conformité vérifiée à la main en revue de design | Politiques standardisées, revues régulières, monitoring outillé, **application encore manuelle** | Conformité **surveillée automatiquement** avec analyse de tendance ; guardrails et automation couvrent la plupart des décisions de routine ; politique appliquée **dans les outils de build et de déploiement** |

> ⚠️ Nuance du Framework : la définition *Shift-Left FinOps* donne comme exemples Crawl = script manuel, **Walk = coût en CI/CD avec delta affiché dans la PR**, **Run = application en direct** (throttling, chemins de repli, arrêts planifiés). La grille de maturité, elle, place le nightly hors CI/CD en Walk. À l'examen : **manuel après coup → planifié → intégré au pipeline et appliqué en direct**.

### 2. Quoi automatiser : table des candidats

| Tâche | Déclencheur | Action automatique | Humain dans la boucle ? |
|---|---|---|---|
| **Ingestion des données** de coût | Planifié (quotidien) | Export FOCUS (Azure Cost Management exports, AWS Data Exports, export BigQuery GCP) → lakehouse → modèles | Non (surveiller la fraîcheur et les échecs) |
| **Tagging à la création** | Événement de création | Hériter du tag du RG/compte (Azure `modify`), ou fonction qui ajoute `created-by` | Non |
| **Tags manquants / invalides** | Planifié ou politique | Rapport + ticket au propriétaire ; blocage pour le neuf | Oui pour corriger la valeur métier (`cost-center`) |
| **Alertes d'anomalie** | Détection (quotidienne) | Notifier l'**équipe propriétaire** (ChatOps, ITSM) avec le contexte | Oui : l'humain qualifie l'anomalie |
| **Budget dépassé / prévu** | Seuil réel ou prévisionnel | Notifier ; en hors-prod : scale down, stop, refus de nouvelles créations | Oui en prod ; peut être automatique en sandbox |
| **Planification** (dev/test la nuit, week-end) | Horaire | Stop/désallocation, scale-to-zero, redémarrage le matin | Non, avec tag d'exclusion (`schedule=off`) |
| **Nettoyage** (disques non attachés, IP publiques libres, snapshots anciens) | Planifié | Marquer → notifier → délai de grâce → snapshot → supprimer | Approbation implicite (délai) ou explicite en prod |
| **Rightsizing** | Planifié (analyse de métriques sur 2–4 semaines) | Recommandation → ticket/PR IaC générée | **Oui** (risque de performance) ; auto possible en hors-prod |
| **Gestion des engagements** (réservations, savings plans) | Planifié (couverture, utilisation, échéances) | Rapport de couverture, alerte d'expiration, recommandation d'achat | **Oui** pour l'achat (engagement financier **irréversible**) ; renouvellement auto possible si la politique l'autorise |
| **Plafonds de consommation IA** (tokens, débit) | Par clé d'API / équipe, en continu | Quotas et limites de débit à la passerelle IA, alerte puis throttling au seuil ; une clé d'API par équipe / application pour l'allocation | Oui pour relever un plafond ; limites automatiques contre l'« usage qui s'emballe » (paper *AI FinOps Overview*) |
| **Récupération de sièges SaaS** | Seuil d'inactivité (ex. 90 jours) | Notifier l'utilisateur puis retirer la licence ; rapport avant renouvellement | Délai de grâce ; critère *Run* de Licensing & SaaS (reclamation automatisée) |
| **Reporting / showback** | Planifié (mensuel, aligné sur la clôture) | Génération et diffusion des rapports par équipe | Non (revue humaine du contenu) |

Règle : **plus l'action est réversible, fréquente, à faible valeur et à faible rayon d'impact, plus on peut l'automatiser complètement**. Achats d'engagements, suppression en prod, rightsizing en prod → humain.

### 3. Maturité de l'automatisation (manuel → semi → full)

| Niveau | Fonctionnement | Exemple | Quand |
|---|---|---|---|
| **Manuel** | Un humain détecte et agit | Requête Resource Graph lancée à la main | Découverte, règle encore floue |
| **Semi-automatisé** (*human-in-the-loop*) | L'outil détecte, propose, **un humain approuve** (bouton ChatOps, ticket, PR) | Bot qui poste « 12 disques orphelins, supprimer ? » | Action risquée, règle récente, faux positifs à mesurer |
| **Entièrement automatisé** | Détection + action sans approbation, avec garde-fous (exclusions, journal, rollback) | Arrêt nocturne des VM taguées `env=dev` | Règle stable, faux positifs faibles, action réversible |

Progression recommandée (pratique courante) : **notification seule / dry-run → approbation → automatique**, en commençant par le hors-prod.

### 4. Policy as code : équivalences entre fournisseurs

| Besoin | Azure | AWS | GCP | IaC / multi-cloud |
|---|---|---|---|---|
| **Exiger un tag** à la création | Azure Policy `deny` (built-in *Require a tag on resources*) | **SCP** `Deny` avec condition `Null` sur `aws:RequestTag/<clé>` ; tag policies avec *required tag keys* contrôlées dans CloudFormation/Terraform/Pulumi (nov. 2025 ; hook CloudFormation en mode WARN ou FAIL, provider Terraform AWS ≥ 6.22.0, policy pack Pulumi) | Contrainte d'org policy **custom** sur les labels (ex. `'cost_center' in resource.labels`, dry-run via `dryRunSpec`) ; sinon contrôle IaC | Checkov, OPA/Conftest, Sentinel, PSRule |
| **Standardiser** clés/valeurs/casse | `deny` avec `allowedValues` | **Tag policies** (AWS Organizations) ; *enforced* = bloque les opérations de tagging non conformes | Contraintes custom (à vérifier) | Règles IaC |
| **Corriger / hériter** un tag | `modify` (built-in *Inherit a tag from the resource group if missing*) + remédiation | Pas d'héritage natif : tags de stack CloudFormation, ou EventBridge → Lambda | Labels par IaC, ou Eventarc → fonction | Modules IaC avec tags par défaut |
| **Régions autorisées** | *Allowed locations* (`deny`) | SCP sur `aws:RequestedRegion` | `constraints/gcp.resourceLocations` | Règle IaC |
| **Tailles / SKU autorisés** | *Allowed virtual machine size SKUs* | SCP sur `ec2:InstanceType` | Contrainte custom (à vérifier) | Règle IaC |
| **Mode audit sans bloquer** | `audit`, `auditIfNotExists`, `auditAction`, assignation en `enforcementMode: DoNotEnforce` | Rapport de conformité des tag policies, AWS Config rules | **Dry-run** des org policies (violations journalisées, pas bloquées) | `soft_fail` / warn dans la CI |
| **Protéger de la suppression** | `denyAction` (seule action : `delete`), resource locks | SCP `Deny` sur `*:Delete*` ciblé | — (à vérifier) | — |
| **Action sur budget** | Budget → **action group** → Function / Logic App / runbook | **AWS Budgets actions** : appliquer une IAM policy ou une **SCP**, cibler des instances EC2/RDS, **automatique ou après approbation** | Budget → **Pub/Sub** → Cloud Function | — |
| **Remédiation événementielle** | Event Grid / Activity Log → Function | EventBridge (CloudTrail) → Lambda ; Config + SSM Automation | Eventarc / Pub/Sub → Cloud Run functions | Cloud Custodian (mode `event` / `periodic`) |

À retenir :
- **AWS tag policies n'exigent pas la présence d'un tag** : *« Untagged resources… aren't evaluated for compliance »*. Pour exiger un tag à la création → **SCP** (ou *required tag keys* côté IaC).
- Les SCP **n'accordent aucun droit** : elles plafonnent les permissions des comptes membres (pas le compte de management).
- GCP : une org policy = **une contrainte** (list ou boolean, managed ou custom), **héritée** dans la hiérarchie org → folders → projects.
- Azure Policy : superposition = **« cumulative most restrictive »** ; gouverner au **management group** plutôt que subscription par subscription.

### 5. Azure Policy en détail

| Effet | Rôle FinOps | Note ingénieur |
|---|---|---|
| `audit` / `auditIfNotExists` | Mesurer la non-conformité | Première étape d'un déploiement de règle |
| `deny` | Bloquer le neuf non conforme | Ne touche pas l'existant (seulement marqué non conforme) |
| `modify` | Ajouter / remplacer un tag | Évalué **avant** `deny` ; identité managée + `roleDefinitionIds` ; **tâche de remédiation** pour l'existant |
| `append` | Ajouter un champ | Ancêtre de `modify` pour certains cas |
| `deployIfNotExists` | Déployer une config manquante (diagnostics, export…) | Évalué **après** la création ; remédiation pour l'existant |
| `denyAction` / `auditAction` | Empêcher / journaliser une suppression | Seule action supportée : `delete` |
| `manual` | Attestation manuelle | Conformité déclarée par un humain |
| `disabled` | Désactiver sans supprimer | Interchangeable avec tout effet |

**Ordre d'évaluation** à la création : `disabled` → `append`/`modify` → `deny` → `audit` → `manual` → `auditIfNotExists` → `denyAction` ; puis, après succès du resource provider, `auditIfNotExists`/`deployIfNotExists`. Conséquence : un `modify` qui **hérite** le tag peut **éviter** qu'un `deny` sur ce même tag se déclenche (c'est voulu, voir le lab).

Exemple de définition custom (mode `Indexed`) : hériter `cost-center` du RG **seulement s'il manque** :
```json
{
  "mode": "Indexed",
  "parameters": {
    "tagName": { "type": "String", "defaultValue": "cost-center" }
  },
  "policyRule": {
    "if": {
      "allOf": [
        { "field": "[concat('tags[', parameters('tagName'), ']')]", "exists": "false" },
        { "value": "[resourceGroup().tags[parameters('tagName')]]", "notEquals": "" }
      ]
    },
    "then": {
      "effect": "modify",
      "details": {
        "roleDefinitionIds": [
          "/providers/Microsoft.Authorization/roleDefinitions/b24988ac-6180-42a0-ab88-20f7382dd24c"
        ],
        "operations": [
          { "operation": "add",
            "field": "[concat('tags[', parameters('tagName'), ']')]",
            "value": "[resourceGroup().tags[parameters('tagName')]]" }
        ]
      }
    }
  }
}
```
- `Indexed` : ne cible que les ressources qui supportent tags et location (ignore les RG) ; une règle qui vise les **RG** doit être en mode `All`.
- `add` (et non `addOrReplace`) : ne réécrit pas une valeur déjà posée sur la ressource.
- La 2e condition évite d'écrire une valeur vide si le RG n'a pas le tag.
- `b24988ac…` = rôle **Contributor** donné à l'identité managée de l'assignation.

Même logique pour les tailles de VM : `deny` si `Microsoft.Compute/virtualMachines/sku.name` n'est pas `in` la liste `allowedSkus` (built-in *Allowed virtual machine size SKUs*).

### 6. Budgets et alertes as code

Exemple Bicep complet (action group + budget avec alerte réelle et prévisionnelle) : voir le **Lab guidé, étape 1**. Points clés de `Microsoft.Consumption/budgets` :
- `timePeriod.startDate` = **1er du mois**, au plus 12 mois dans le futur ; `timeGrain` : `Monthly`, `Quarterly`, `Annually` (+ `Billing*` pour certains contrats) ; `category: 'Cost'`.
- `thresholdType` : `Actual` ou `Forecasted`.
- `threshold` = **pourcentage** du montant (0–1000) ; **5 notifications** max par budget.
- `contactGroups` = action groups, **uniquement** aux scopes subscription et resource group : c'est le point d'entrée de l'automatisation.
- Un budget **n'arrête rien** : *« Resources aren't affected, and your consumption isn't stopped »*. Données de coût disponibles en **8–24 h**, budgets évalués **toutes les 24 h** : ce n'est pas un disjoncteur temps réel.
- Les budgets Azure évaluent le **coût réel** (actual), **sans amortissement** des réservations.
- Équivalent Terraform : `azurerm_consumption_budget_subscription` / `_resource_group` (à vérifier selon la version du provider).

### 7. Garde-fous Databricks (rappel, détail en fiche 06)

**Compute policies** : types `fixed`, `forbidden`, `allowlist`, `blocklist`, `regex`, `range`, `unlimited`.
```json
{
  "autotermination_minutes": { "type": "fixed", "value": 30, "hidden": true },
  "autoscale.max_workers":   { "type": "range", "maxValue": 8, "defaultValue": 2 },
  "dbus_per_hour":           { "type": "range", "maxValue": 20 },
  "custom_tags.CostCenter":  { "type": "allowlist", "values": ["DATA-01", "DATA-02"] },
  "node_type_id":            { "type": "allowlist", "values": ["Standard_D4ds_v5", "Standard_D8ds_v5"] }
}
```
- `dbus_per_hour` = attribut **virtuel** qui plafonne le coût horaire (DBU) du cluster. Un utilisateur avec la permission **unrestricted cluster creation** a accès à la politique *Unrestricted* (compute entièrement configurable) : la retirer pour que les politiques s'appliquent vraiment.
- Nombre max de computes par utilisateur configurable par politique ; déploiement via Terraform/API = versionné.

### 8. CI/CD : garde-fous avant le merge

Pipeline type pour une PR d'infrastructure :
1. **Policy check** du code IaC : PSRule for Azure (Bicep/ARM), Checkov, OPA/Conftest (Rego), Sentinel (Terraform Cloud/Enterprise) → tag manquant, SKU ou région interdits.
2. **Estimation du delta de coût** sur le diff (ex. Infracost pour Terraform/CloudFormation) → commentaire dans la PR.
3. **Seuil** : delta > X €/mois → approbation d'un owner budgétaire (gate ciblé).
4. `what-if` (Bicep) / `plan` (Terraform) relu avant déploiement.
5. Après déploiement : la politique **runtime** (Azure Policy, SCP, org policy) reste le **filet** : tout ne passe pas par la CI (portail, scripts, console).

**Fail vs warn** :

| Situation | Choix | Pourquoi |
|---|---|---|
| Règle nouvelle, faux positifs inconnus | **Warn** (`soft_fail`, commentaire) | Mesurer avant de bloquer |
| Violation claire et peu coûteuse à corriger (tag manquant, région interdite) | **Fail** | Corrigé en 1 min par le développeur |
| Delta de coût faible, dans le budget | Warn / information | Ne pas freiner pour du bruit |
| Delta de coût élevé | **Gate** : approbation requise | Décision à forte valeur, humaine |
| Urgence (hotfix) | Chemin d'exception **tracé** (label, approbation) | Ne pas pousser au contournement |

### 9. Guardrail vs gate

- **Guardrail** : contrôle **automatique** intégré au chemin (*paved road*) : il guide, corrige ou bloque sans qu'un humain doive juger. Préserve la vitesse.
- **Gate** : **point de passage** qui exige une décision explicite (approbation humaine, comité, seuil) avant de continuer. Ajoute de la latence.

| Critère | Plutôt guardrail | Plutôt gate |
|---|---|---|
| Fréquence de la décision | Élevée, répétitive | Rare |
| Valeur / montant | Faible | Élevé (engagement 3 ans, gros delta) |
| Réversibilité | Réversible | Irréversible |
| Règle | Claire, binaire | Dépend du contexte |
| Rayon d'impact | Limité (sandbox, dev) | Prod, multi-équipes |
| Exemple | Tag hérité, région interdite, auto-shutdown dev | Achat de réservation, nouveau service coûteux en prod |

Lien avec *The Iron Triangle* (coût / vitesse / qualité) : trop de gates = on gagne en contrôle des coûts, on perd en vitesse ; les guardrails automatisés limitent ce compromis.

### 10. Remédiation automatique : patterns

| Pattern | Chaîne type | Usage |
|---|---|---|
| **Événementiel** | Création de ressource (Activity Log / CloudTrail / Audit Logs) → **Event Grid / EventBridge / Eventarc** → Function / Lambda / Cloud Run | Auto-tag `created-by`, refus ou correction immédiate |
| **Planifié** | Timer → requête (Resource Graph, Custodian, system tables) → action | Arrêts nocturnes, nettoyage d'orphelins |
| **Sur seuil** | Budget / alerte → action group → runbook, Logic App, Function ; AWS Budgets actions | Freiner le hors-prod |
| **Politique** | `modify` / `deployIfNotExists` + tâche de remédiation | Corriger tags et configs à l'échelle |
| **ChatOps** | Bot (Teams/Slack) propose l'action → bouton approuver/refuser → exécution journalisée | Semi-automatisé, rightsizing, suppression en prod |

Exemple **Cloud Custodian** (c7n-azure) : cycle de vie « marquer → attendre → supprimer » des disques orphelins :
```yaml
policies:
  - name: disques-orphelins-marquer
    resource: azure.disk
    filters:
      - type: value
        key: managedBy          # null = attaché à aucune VM
        value: null
      - type: value
        key: properties.timeCreated
        value_type: age         # âge en jours
        op: greater-than
        value: 14
      - "tag:finops-exclude": absent   # tag d'exclusion
    actions:
      - type: mark-for-op       # pose un tag avec la date d'action
        op: delete
        days: 7                 # délai de grâce

  - name: disques-orphelins-supprimer
    resource: azure.disk
    filters:
      - type: marked-for-op     # délai écoulé et toujours orphelin
        op: delete
      - type: value
        key: managedBy
        value: null
    actions:
      - type: snapshot          # filet de sécurité avant suppression
      - type: delete
```
- `custodian run --dryrun` : évalue les filtres **sans exécuter** les actions (rapport seul).
- Modes d'exécution : `pull` (à la demande / planifié), `azure-periodic`, `azure-event-grid` (événementiel) ; AWS : `periodic`, `cloudtrail`, `config-rule` ; GCP : `gcp-audit`, `gcp-periodic`.
- Notification du propriétaire : action `notify` + c7n-mailer (file Azure Storage), ou `logic-app` / `webhook` vers ChatOps.

**Checklist de mitigation des risques de l'auto-remédiation** :
- [ ] **Dry-run / report-only** d'abord, avec mesure des faux positifs.
- [ ] **Hors-prod d'abord**, puis élargir par scope.
- [ ] **Propriétaire** identifié (tag `owner`) et **notifié avant** l'action ; **délai de grâce**.
- [ ] **Tag d'exclusion** documenté (`finops-exclude`, `schedule=off`) et revu périodiquement (éviter l'exclusion « pour toujours »).
- [ ] Préférer **stop / scale down** à **delete** ; **snapshot / backup** avant suppression ; rollback testé.
- [ ] **Rayon d'impact limité** : plafond d'actions par exécution (ex. pas plus de 20 ressources), arrêt si dépassé.
- [ ] **Journalisation** de chaque action (qui, quoi, pourquoi, règle) + rapport.
- [ ] **Identité à moindre privilège** pour l'automatisation (pas Owner partout).
- [ ] **Inventaire des automatisations** : éviter les **conflits** (un scheduler arrête, un autre redémarre ; un outil tag, un autre retire).
- [ ] **Alertes utiles** : regrouper, router vers le propriétaire, seuils pertinents (éviter l'**alert fatigue**).
- [ ] Revue régulière des règles (KPI faux positifs, *Service Impact*).

### 11. Outillage : natif, tiers, open source

| Catégorie | Exemples | Forces | Limites |
|---|---|---|---|
| **Natif fournisseur** | Azure Cost Management + Advisor + Policy ; AWS Cost Explorer, Budgets, Organizations ; GCP Billing, Recommender, org policies | Gratuit ou inclus, intégré, données à jour | Vue mono-cloud, peu de SaaS |
| **Tiers commercial** | Plateformes du *FinOps Landscape* (finops.org/landscape) | Multi-cloud + SaaS, fonctions avancées, support | Coût, **lock-in** → clauses de sortie et d'accès aux données |
| **Open source** | **OpenCost** (allocation de coûts Kubernetes, projet CNCF **incubating** depuis oct. 2024, issu de Kubecost) ; **Cloud Custodian** (policy as code multi-cloud, règles YAML, projet CNCF) ; **Infracost** (estimation de coût des changements IaC dans la PR) | Gratuit, extensible, pas de lock-in de licence | Coût d'exploitation et de maintenance interne |
| **Interne (build)** | Scripts, Functions, notebooks, dashboards maison | Besoin très spécifique, maîtrise totale | Dette, dépendance à quelques personnes, *time to value* |

Critères officiels : *functionality, integration complexity, cost, scalability, sustainability* + **interoperability and open standards** (ex. **FOCUS**) ; Procurement : accès aux données, interopérabilité, **exit strategies** ; Finance : **coût complet de possession** ; Engineering : faisabilité, intégration, sécurité, conformité.

| Situation | Choix probable |
|---|---|
| Mono-cloud, démarrage, peu de budget outil | **Natif** |
| Multi-cloud + SaaS, besoin de vue unifiée rapide | **Buy** (après analyse documentée) |
| Kubernetes multi-tenant à répartir par namespace | **OpenCost** (ou tiers qui l'intègre) |
| Politiques de nettoyage multi-cloud en YAML | **Cloud Custodian** |
| Coût visible dans la PR Terraform | **Infracost** |
| Besoin unique, compétences data internes (ex. lakehouse FOCUS) | **Build** sur standards ouverts |
| Dans tous les cas | Décision **documentée**, ROI projeté puis réel, réévaluée |

### 12. Mesurer l'automatisation et la gouvernance (KPIs du Framework)

| KPI | Définition |
|---|---|
| Policy Adherence Rate | Part de la dépense portée par des ressources conformes aux politiques actives |
| Governance Automation Coverage | Part des politiques appliquées par des contrôles automatisés vs manuels |
| Violations Prevented | Violations stoppées **avant** mise en œuvre (+ taux d'exception) |
| Breach Rate | % de déploiements/changements qui violent une politique au moment du contrôle |
| False Positive Rate | Part des violations signalées qui n'en étaient pas |
| **Service Impact** | Fréquence à laquelle les actions d'application (blocages, throttling, rollbacks) ont **perturbé des déploiements légitimes** |
| Guardrail Effectiveness | Volume et tendance des exceptions, contournements et provisionnements non conformes |
| Zero-Utilization Remediation Rate | % de ressources à utilisation nulle traitées dans la fenêtre de gouvernance |
| Time to Policy Response | Délai entre l'identification d'un manque et la mise en place du contrôle |
| *Tools & Services* : Automation coverage, cost savings or avoidance vs investment | Part des activités manuelles répétables automatisées ; économies / coûts évités vs coût total de l'outil |
| *Tools & Services* : idle cost avoided, persona adoption rate, time to value | Coût inactif évité ; adoption par persona ; délai avant la première valeur |

### 13. Culture d'ingénierie

- Principe *Everyone takes ownership for their technology usage* : l'automatisation **route** vers le propriétaire, elle ne remplace pas sa responsabilité.
- Tag `owner` / `team` obligatoire = condition pour notifier, escalader et refacturer.
- Les exceptions sont **tracées, datées et revues** ; elles alimentent l'évolution des standards (critère Run).
- Pas de blâme : un blocage injustifié est un bug de la règle (*False Positive Rate*, *Service Impact*), pas une faute du développeur.

## Mind map
```mermaid
mindmap
  root((FinOps as code))
    Quoi automatiser
      Ingestion FOCUS
      Tagging et anomalies
      Planification et nettoyage
      Engagements avec humain
    Maturité
      Manuel
      Semi auto approbation
      Full auto encadré
    Policy as code
      Azure Policy effets
      SCP et tag policies
      GCP org policies
      OPA Checkov Sentinel
    Guardrail ou gate
      Guardrail automatique
      Gate approbation humaine
      Exceptions tracées
    CI CD
      Policy check IaC
      Coût dans la PR
      Warn ou fail
    Remédiation
      Événement vers fonction
      Job planifié
      ChatOps approbation
      Dry run et exclusions
    Outillage
      Natif tiers open source
      OpenCost Custodian Infracost
      Critères et FOCUS
    Mesure
      Automation coverage
      False positive rate
      Service impact
```

## Cheat codes
- **« Script → nuit → pipeline → en direct »** : crawl, walk, run de l'automatisation (shift-left).
- **« Réversible, fréquent, petit = auto ; irréversible, rare, gros = humain »** : qui automatiser complètement.
- **« Dry-run, notifier, attendre, agir, tracer »** : remédiation sûre.
- **« Audit mesure, Deny bloque, Modify corrige, DINE déploie, denyAction protège »** (DINE = deployIfNotExists).
- **« Modify passe avant Deny »** : l'héritage de tag évite le blocage.
- **« Budget alerte, action group agit »** : le budget seul n'arrête rien (et il a jusqu'à ~24 h de retard).
- **« Tag policy standardise, SCP exige »** (AWS) ; **« une org policy = une contrainte, héritée »** (GCP).
- **« Policy en CI = tôt, policy runtime = filet »** : les deux sont nécessaires.
- **« Warn pour mesurer, fail pour le clair, gate pour le gros »**.
- **« Guardrail = route pavée, gate = barrière »**.
- **« OpenCost = K8s, Custodian = règles YAML, Infracost = coût en PR »**.
- **« FFIC-SS + FOCUS »** : Functionality, Fit (integration), Investment (cost), Capacity (scalability), Sustainability, Standards ouverts.

## Pièges d'examen
- L'automatisation **la plus agressive** n'est pas la meilleure réponse : chemin d'exception, faux positifs, délai de grâce, hors-prod d'abord.
- « Automatiser l'achat de réservations sans validation » → **non** : engagement financier irréversible, humain dans la boucle.
- Une alerte de budget **n'arrête rien** (Azure, GCP) ; AWS Budgets actions peuvent agir, mais seulement si elles sont **configurées** (automatiques ou après approbation).
- Sur Azure, les action groups sur budget ne sont supportés qu'aux scopes **subscription et resource group**.
- AWS **tag policies** n'évaluent pas les ressources **non taguées** : pour exiger un tag, SCP (ou *required tag keys* pour l'IaC).
- `deny` ne corrige pas l'existant ; `modify` ne corrige l'existant **qu'avec** une tâche de remédiation.
- Gouverner **au plus haut scope pertinent** (management group, OU, organisation/folder) plutôt que compte par compte.
- Les contrôles CI/CD ne couvrent que ce qui passe par la CI : garder la politique runtime.
- **Bloquer** une nouvelle règle dès le premier jour → risque de *Service Impact* ; commencer en audit/warn.
- Deux automatisations qui se contredisent (arrêt vs redémarrage) : problème d'**inventaire et de propriété** des automatisations, pas d'outil.
- Trop d'alertes non routées → **alert fatigue** : router vers le propriétaire, regrouper, prioriser.
- Databricks : les compute policies sont contournées par ceux qui ont **unrestricted cluster creation**.
- *Run* = application **dans le pipeline et en direct**, pas un meilleur dashboard.
- Choix d'outil : ni « toujours acheter » ni « toujours construire » ; critères documentés, standards ouverts (FOCUS), clauses de sortie.

## Lab guidé
**Durée : 60–90 min · Coût : ~0 €** (budgets, action group e-mail, Azure Policy et Resource Graph gratuits ; un disque Standard HDD de 4 GiB supprimé dans l'heure coûte quelques centimes au plus).
**Prérequis** : une subscription où vous êtes Owner (ou Contributor + Resource Policy Contributor + User Access Administrator), **Azure Cloud Shell (Bash)** recommandé (az, Bicep et Python déjà installés).

### Étape 0 — Variables et resource group (5 min)
```bash
RG=rg-finops-lab
LOC=westeurope
EMAIL="vous@exemple.com"
az group create -n $RG -l $LOC --tags cost-center=DATA-01 env=lab
RG_ID=$(az group show -n $RG --query id -o tsv)
# Disque "ancien" NON tagué, créé AVANT les politiques (servira à la remédiation)
az disk create -g $RG -n disk-old --size-gb 4 --sku Standard_LRS --tags env=lab
```

### Étape 1 — Budget + alerte + action group en Bicep (15 min)
Fichier `budget.bicep` :
```bicep
targetScope = 'resourceGroup'

param alertEmail string
param amount int = 10
param startDate string = utcNow('yyyy-MM-01')   // 1er du mois courant

resource ag 'Microsoft.Insights/actionGroups@2023-01-01' = {
  name: 'ag-finops-lab'
  location: 'global'
  properties: {
    groupShortName: 'finopslab'                  // 12 caractères max
    enabled: true
    emailReceivers: [
      {
        name: 'finops'
        emailAddress: alertEmail
        useCommonAlertSchema: true
      }
    ]
  }
}

resource budget 'Microsoft.Consumption/budgets@2023-11-01' = {
  name: 'budget-finops-lab'
  properties: {
    category: 'Cost'
    amount: amount
    timeGrain: 'Monthly'
    timePeriod: {
      startDate: startDate
    }
    notifications: {
      actual50: {
        enabled: true
        operator: 'GreaterThan'
        threshold: 50
        thresholdType: 'Actual'
        contactEmails: [ alertEmail ]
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
```bash
az deployment group what-if -g $RG -f budget.bicep -p alertEmail=$EMAIL   # relire
az deployment group create  -g $RG -f budget.bicep -p alertEmail=$EMAIL
az consumption budget list --resource-group $RG -o table
```
✅ Vérifier dans le portail : *Cost Management > Budgets* (scope = RG) ; l'action group est lié à l'alerte `forecast100`.
💡 Pour aller plus loin (optionnel) : ajouter à l'action group un `automationRunbookReceivers` ou `azureFunctionReceivers` qui arrête les VM taguées `env=dev`.

### Étape 2 — Azure Policy : deny + modify + remédiation (25 min)
```bash
# Récupérer les built-ins par leur nom affiché (évite de recopier des GUID)
REQ=$(az policy definition list --query "[?displayName=='Require a tag on resources'].name" -o tsv)
INH=$(az policy definition list --query "[?displayName=='Inherit a tag from the resource group if missing'].name" -o tsv)
echo $REQ $INH

# 1) DENY : toute nouvelle ressource sans cost-center est refusée
az policy assignment create -n deny-cost-center --scope $RG_ID \
  --policy $REQ -p '{"tagName":{"value":"cost-center"}}'

# 2) MODIFY : hériter cost-center du RG s'il manque (identité managée + rôle)
az policy assignment create -n inherit-cost-center --scope $RG_ID \
  --policy $INH -p '{"tagName":{"value":"cost-center"}}' \
  --mi-system-assigned --location $LOC --role Contributor --identity-scope $RG_ID
```
Attendre que les assignations prennent effet (quelques minutes, jusqu'à ~30 min selon la doc, à vérifier), puis :
```bash
# Test A : nouveau disque sans tag -> modify ajoute cost-center (pas de deny, car modify passe avant)
az disk create -g $RG -n disk-new --size-gb 4 --sku Standard_LRS
az disk show -g $RG -n disk-new --query tags

# Remédiation de l'existant (disk-old)
az policy state trigger-scan -g $RG            # quelques minutes
az policy state list -g $RG --filter "complianceState eq 'NonCompliant'" \
  --query "[].{res:resourceId, policy:policyAssignmentName}" -o table
az policy remediation create -n rem-cost-center -g $RG --policy-assignment inherit-cost-center
az policy remediation show   -n rem-cost-center -g $RG --query provisioningState
az disk show -g $RG -n disk-old --query tags

# Test B : retirer le tag du RG -> plus rien à hériter -> le deny bloque
az tag update --resource-id $RG_ID --operation Delete --tags cost-center=DATA-01
az disk create -g $RG -n disk-denied --size-gb 4 --sku Standard_LRS   # attendu : RequestDisallowedByPolicy
az tag update --resource-id $RG_ID --operation Merge --tags cost-center=DATA-01
```
À observer : `deny` **ne touche pas** `disk-old` (il est juste non conforme) ; seule la **remédiation** `modify` le corrige.

### Étape 3 — Cloud Custodian en dry-run : disques non attachés (20 min)
```bash
python3 -m venv ~/c7n && source ~/c7n/bin/activate
pip install c7n c7n-azure        # c7n-azure utilise la session `az login` de Cloud Shell
```
Fichier `unattached-disks.yml` (N = 0 pour voir les disques du lab, 14 en vrai) :
```yaml
policies:
  - name: unattached-disks-report
    resource: azure.disk
    filters:
      - type: value
        key: properties.diskState
        value: Unattached
      - type: value
        key: properties.timeCreated
        value_type: age
        op: greater-than
        value: 0          # N jours
      - "tag:finops-exclude": absent
    actions:
      - type: tag         # NON exécuté en dry-run
        tag: finops-candidate
        value: unattached
```
```bash
custodian validate unattached-disks.yml
custodian run --dryrun -s out unattached-disks.yml
custodian report -s out unattached-disks.yml --format grid   # détail dans out/<policy>/resources.json
```
✅ `disk-old` et `disk-new` apparaissent ; aucun tag `finops-candidate` n'a été posé (dry-run).

**Alternative sans installation** : Azure Resource Graph (portail *Resource Graph Explorer* ou CLI) :
```bash
az extension add --name resource-graph
az graph query -q "
Resources
| where type =~ 'microsoft.compute/disks'
| where tostring(properties.diskState) =~ 'Unattached'
| extend created = todatetime(properties.timeCreated)
| where created < ago(0d)
| project name, resourceGroup, sku = tostring(sku.name),
          sizeGB = toint(properties.diskSizeGB), created,
          costCenter = tostring(tags['cost-center'])" -o table
```

### Étape 4 — Contrôle en PR (montré, exécution optionnelle) (10 min)
`.github/workflows/finops-guardrails.yml` :
```yaml
name: finops-guardrails
on:
  pull_request:
    paths: [ 'infra/**' ]
jobs:
  policy-and-cost:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      # WARN : nouvelles règles, on mesure les faux positifs
      - name: Checkov (Bicep) - warn
        uses: bridgecrewio/checkov-action@v12
        with:
          directory: infra
          framework: bicep
          soft_fail: true

      # FAIL : règles Azure stables (PSRule for Azure, avec ps-rule.yaml
      # contenant configuration: AZURE_BICEP_FILE_EXPANSION: true)
      - name: PSRule for Azure - fail
        uses: microsoft/ps-rule@v2
        with:
          modules: PSRule.Rules.Azure
          inputPath: infra/

      # Coût dans la PR : Infracost (Terraform) commente le delta ; au-delà
      # d'un seuil, approbation d'un owner budgétaire (environment reviewers).
```
Versions des actions et clé de configuration PSRule : à vérifier au moment du lab. Équivalent Azure DevOps : mêmes outils en tâches de script, avec `continueOnError: true` pour le mode warn.

### Étape 5 — Nettoyage (5 min)
```bash
az policy assignment delete -n deny-cost-center    --scope $RG_ID
az policy assignment delete -n inherit-cost-center --scope $RG_ID
az consumption budget delete --budget-name budget-finops-lab --resource-group $RG
az group delete -n $RG --yes --no-wait   # supprime disques, action group et l'attribution de rôle au scope du RG
deactivate; rm -rf ~/c7n out
```
Vérifier qu'il ne reste pas d'attribution de rôle orpheline de l'identité managée (*Access control (IAM)* de la subscription si vous aviez élargi `--identity-scope`).

## Questions d'entraînement

**Q1.** *[Automation]* A team wants to automatically delete unattached storage volumes across all environments. What is the BEST way to introduce this automation?
- A. Delete all unattached volumes nightly in every environment starting tomorrow
- B. Run the rule in report-only mode, notify owners, apply a grace period and an exclusion tag, snapshot before deletion, and start with non-production
- C. Ask Finance to flag unattached volumes in the monthly invoice review
- D. Purchase reserved capacity for storage to reduce the cost of unattached volumes

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : progression sûre (dry-run → notification → délai → action réversible), hors-prod d'abord, faux positifs mesurés.
- **A** : risque de supprimer des données utiles en prod, aucun chemin d'exception.
- **C** : manuel, tardif (après coup), pas d'automatisation.
- **D** : on optimise le tarif d'un gaspillage au lieu de supprimer le gaspillage ; l'usage d'abord.
</details>

**Q2.** *[Automation]* Which activity is LEAST suitable for full automation without human approval?
- A. Inheriting a missing cost-center tag from the parent resource group or account
- B. Stopping development VMs outside business hours, with an opt-out tag
- C. Purchasing three-year compute commitments based on recommendations
- D. Routing anomaly alerts to the owning team's channel

<details><summary>Réponse</summary>

**C.**
- **Pourquoi C** : engagement financier élevé et **irréversible** ; l'humain doit valider (Finance, owner).
- **A** : réversible, règle simple et fréquente, automatisable.
- **B** : réversible, encadré par un tag d'exclusion.
- **D** : simple routage d'information, sans risque.
</details>

**Q3.** *[Automation]* A new policy blocks deployments missing a required cost-allocation tag. In the first week, 12% of legitimate deployments fail because a pipeline creates resources first and tags them in a second step. What should the engineer do?
- A. Remove the policy permanently
- B. Grant every team a permanent exemption
- C. Fix the pipeline to tag at creation, run the policy in audit/warn mode while measuring false positives, and keep a documented exception path
- D. Keep blocking; teams will adapt eventually

<details><summary>Réponse</summary>

**C.**
- **Pourquoi C** : on corrige la cause (tag à la création), on mesure avant de rebloquer, on trace les exceptions : KPIs *False Positive Rate* et *Service Impact*.
- **A** : abandonne l'objectif d'allocation.
- **B** : une exemption permanente généralisée vide la politique de son sens.
- **D** : ignore l'impact sur les déploiements légitimes et pousse au contournement.
</details>

**Q4.** *[Data-Driven Decision Making]* Which KPI BEST shows whether enforcement actions are disrupting legitimate engineering work?
- A. Policy Adherence Rate
- B. Service Impact
- C. Commitment Coverage
- D. Time to Policy Response

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : *Service Impact* mesure la fréquence à laquelle blocages, throttling ou rollbacks ont perturbé des déploiements ou services légitimes.
- **A** : mesure la part de dépense conforme, pas la gêne causée.
- **C** : couverture des engagements, sans rapport.
- **D** : délai pour créer un contrôle après identification d'un manque.
</details>

**Q5.** *[The Iron Triangle]* A platform team must prevent expensive GPU instances in sandbox accounts without slowing developers. Which control fits BEST?
- A. A weekly architecture review board that approves every sandbox deployment
- B. An automated policy that denies GPU instance types in sandbox accounts, with a tracked exception request process
- C. A monthly report of GPU spend sent to managers
- D. No control; rely on chargeback at month end

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : **guardrail** automatique, règle binaire, décision fréquente à faible valeur ; la vitesse est préservée et les vrais besoins passent par l'exception.
- **A** : **gate** humain systématique, fort coût en vitesse (le triangle coût/vitesse/qualité penche trop).
- **C** : détection tardive, après la dépense.
- **D** : aucune prévention ; le chargeback ne bloque rien.
</details>

**Q6.** *[Automation]* A cost estimation step runs on every infrastructure pull request. How should results be used?
- A. Fail every pull request that increases cost
- B. Post the cost delta as a comment, and require budget-owner approval only above a defined threshold
- C. Skip estimation and rely on the monthly invoice
- D. Automatically merge pull requests that reduce cost without review

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : *shift-left* : signal de coût pour tous, **gate** humain seulement pour les gros écarts.
- **A** : bloque des changements à valeur positive ; l'objectif est la valeur, pas le coût minimal.
- **C** : retour d'information trop tardif.
- **D** : une baisse de coût ne dispense pas de la revue (qualité, sécurité).
</details>

**Q7.** *[Partnerships]* An organization using two clouds, several SaaS products and Kubernetes is choosing a FinOps tool. Which evaluation approach aligns with the FinOps Framework?
- A. Choose the tool with the lowest license price
- B. Assess functionality, integration complexity, cost, scalability, sustainability and interoperability/open standards, with data-access and exit provisions in the contract
- C. Choose the tool most popular on social media
- D. Let each engineering team pick its own tool

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : critères officiels de *Automation, Tools & Services* + clauses Procurement contre le lock-in.
- **A** : le prix seul ignore intégration, coût complet et adéquation.
- **C** : pas un critère.
- **D** : fragmentation, données incohérentes, coûts dupliqués.
</details>

**Q8.** *[FOCUS]* Why should FOCUS support be a selection criterion for FinOps tooling and automation?
- A. FOCUS guarantees lower cloud prices
- B. It normalizes billing data across providers, which reduces integration effort and vendor lock-in
- C. It removes the need for a tagging strategy
- D. Cloud providers require FOCUS to grant access to billing data

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : schéma commun multi-fournisseurs = automatisations et rapports réutilisables, changement d'outil facilité (*open standards*).
- **A** : FOCUS est un format de données, pas un levier tarifaire.
- **C** : l'allocation reste nécessaire ; FOCUS transporte les tags, il ne les crée pas.
- **D** : faux, les exports natifs non-FOCUS existent toujours.
</details>

**Q9.** *[Optimizations]* Every new VM must get a `created-by` tag within minutes of creation. Which pattern fits BEST?
- A. A monthly script that tags resources from the invoice
- B. An event-driven flow: resource-creation event from the activity/audit log → event bus → function that adds the creator's identity
- C. A nightly job that deletes untagged VMs
- D. Ask engineers to add the tag manually

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : le besoin est quasi temps réel et l'identité du créateur est dans l'événement : pattern **événementiel**.
- **A** : trop tard, et la facture ne contient pas l'identité du créateur.
- **C** : destructeur et disproportionné.
- **D** : dépend de la bonne volonté, précisément ce que l'automatisation évite.
</details>

**Q10.** *[Automation]* A scheduler stops development VMs at 19:00, but a separate self-healing automation restarts any stopped VM. What is the BEST fix?
- A. Disable all automation
- B. Maintain an inventory with owners for each automation and coordinate them (shared schedule tag, exclusions, testing before rollout)
- C. Add more alerts about restarted VMs
- D. Let both run; costs will average out

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : **conflit d'automatisations** = problème de gouvernance (inventaire, propriété, règles communes).
- **A** : perd tous les bénéfices.
- **C** : ajoute du bruit (*alert fatigue*) sans régler la cause.
- **D** : gaspillage et comportement imprévisible.
</details>

**Q11.** *[Cloud Journey for Organizations]* Which statement describes **Run** maturity for FinOps governance automation?
- A. A script is run manually to find waste after the fact
- B. A nightly job flags violations but is not part of CI/CD
- C. Policies are enforced in build and deployment tooling, compliance is monitored automatically with trend analysis, and exceptions feed back into standards
- D. Policies are documented in a wiki and checked during design reviews

<details><summary>Réponse</summary>

**C.**
- **Pourquoi C** : critères Run de *Governance, Policy & Risk* (application dans les outils de build/déploiement, monitoring automatisé, boucle de retour).
- **A** : Crawl.
- **B** : Walk.
- **D** : Crawl/Walk (contrôle manuel).
</details>

**Q12.** *[Automation]* A forecasted-cost budget threshold of 100% is crossed for a development subscription. What happens by default?
- A. The cloud provider stops all resources in the scope
- B. A notification is sent; any corrective action must be configured separately (action group, function, budget action)
- C. The billing account is suspended
- D. Commitments are automatically purchased to absorb the overrun

<details><summary>Réponse</summary>

**B.**
- **Pourquoi B** : un budget alerte ; l'action (arrêt, refus de création) passe par une automatisation explicitement configurée (action group Azure, Pub/Sub GCP, Budgets actions AWS).
- **A** : faux par défaut ; la consommation n'est pas arrêtée.
- **C** : aucun lien entre budget et suspension.
- **D** : absurde ; on n'achète pas d'engagement en réaction à un dépassement.
</details>

## Auto-test
1. Quelle chaîne Azure permet d'arrêter automatiquement des VM de dev quand le budget prévisionnel dépasse 100 % ?
<details><summary>Réponse</summary>Budget (scope subscription ou RG) avec notification `thresholdType: Forecasted` → `contactGroups` = action group → runbook Automation / Function / Logic App qui désalloue les VM taguées dev. Garder en tête le délai d'évaluation (données 8–24 h, évaluation toutes les 24 h).</details>

2. Quel effet Azure Policy pour imposer un tag sans bloquer les déploiements, et que faut-il pour l'existant ?
<details><summary>Réponse</summary>`modify` (ajout ou héritage du tag depuis le RG), avec identité managée ; une **tâche de remédiation** corrige les ressources existantes. Il est évalué avant `deny`.</details>

3. Sur AWS, une tag policy suffit-elle à exiger qu'une ressource soit taguée à la création ?
<details><summary>Réponse</summary>Non : les tag policies standardisent les tags et peuvent bloquer des opérations de tagging non conformes, mais les ressources non taguées ne sont pas évaluées. Pour exiger un tag : SCP `Deny` avec condition `Null` sur `aws:RequestTag/<clé>` (ou *required tag keys* contrôlées dans l'IaC).</details>

4. Différence Walk / Run pour l'automatisation FinOps ?
<details><summary>Réponse</summary>Walk : contrôles planifiés (ex. nightly), pas encore dans la CI/CD ni les PR ; application encore manuelle. Run : politique appliquée dans les outils de build et de déploiement et en direct (throttling, arrêts planifiés), monitoring automatisé, exceptions réinjectées dans les standards. (La définition Shift-Left place le coût en PR dès Walk : retenir la progression manuel → planifié → pipeline → en direct.)</details>

5. Un contrôle bloque 15 % de déploiements légitimes. Quels KPIs se dégradent, que faire ?
<details><summary>Réponse</summary>*False Positive Rate* et *Service Impact* (et souvent *Guardrail Effectiveness* via les contournements). Repasser la règle en audit/warn, l'affiner, corriger la cause (ex. tag à la création), offrir un chemin d'exception tracé.</details>

## Sources
Contenu FinOps Foundation sous licence CC BY 4.0, paraphrasé.
- https://www.finops.org/framework/capabilities/automation-tools-services/
- https://www.finops.org/framework/capabilities/policy-governance/
- https://www.finops.org/landscape/ (référencé par la page Automation, Tools & Services)
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-basics
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-deny-action
- https://learn.microsoft.com/en-us/azure/governance/policy/tutorials/govern-tags
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-policies
- https://learn.microsoft.com/en-us/azure/templates/microsoft.consumption/budgets?pivots=deployment-language-bicep
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets
- https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/cost-management-budget-scenario
- https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_tag-policies.html
- https://docs.aws.amazon.com/organizations/latest/userguide/enforce-required-tag-keys-iac.html
- https://aws.amazon.com/about-aws/whats-new/2025/11/validate-enforce-required-tags-cloudformation-terraform-pulumi/
- https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-controls.html
- https://docs.cloud.google.com/resource-manager/docs/organization-policy/overview
- https://cloudcustodian.io/docs/azure/resources/disk.html
- https://www.opencost.io/docs/ · https://www.cncf.io/blog/2024/10/31/opencost-advances-to-the-cncf-incubator/
- https://www.infracost.io/docs/
- https://docs.databricks.com/aws/en/admin/clusters/policies
- https://www.finops.org/wg/finops-for-ai-overview/ (limites d'usage IA, clés d'API par équipe)
- https://www.finops.org/framework/capabilities/licensing-saas/ (reclamation automatisée, niveau Run)
