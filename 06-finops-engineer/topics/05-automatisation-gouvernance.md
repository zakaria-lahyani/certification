# Automatisation et gouvernance (FinOps as code)
> FinOps Certified Engineer · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-05)

Topic officiel du cours : **Automation** (+ liens avec *Data-Driven Decision Making*, *Partnerships*, *FOCUS*, *The Iron Triangle*).
Capabilities : **Automation, Tools & Services** et **Governance, Policy & Risk** (domaine *Manage the FinOps Practice*). Les bases (définitions, 3 volets, guidelines/guardrails/automation) sont dans la fiche FOCP [06 — Manage the FinOps Practice](../../03-finops-practitioner/topics/06-manage-finops-practice.md) ; ici on descend au niveau **ingénieur**.
Objectif : que la conformité ne dépende **pas** de la bonne volonté individuelle ; le coût est contrôlé **avant** d'être engagé, et ce qui passe quand même est détecté et corrigé automatiquement.

## Le principe
- **En une phrase :** coder les règles FinOps pour que le coût soit contrôlé avant d'être engagé, et que ce qui passe quand même soit détecté et corrigé automatiquement.
- **L'image à retenir :** une autoroute. Des glissières partout (guardrails : on roule sans s'arrêter), un péage seulement aux grosses sorties (gates : quelqu'un valide), une dépanneuse pour ce qui sort quand même (remédiation).
- **La question à se poser à l'examen :** l'action est-elle réversible, fréquente et petite (→ automatique, guardrail) ou irréversible, rare et coûteuse (→ humain, gate) ?

### Arbre de décision

| L'énoncé dit… | Réponse (pourquoi) |
|---|---|
| « engagement 3 ans », « achat », « irréversible » | Humain dans la boucle, gate Finance (engagement financier irréversible) |
| « dev », « sandbox », « opt-out », « réversible » | Automatisation complète encadrée (erreur peu coûteuse, rattrapable) |
| « nouvelle règle », « faux positifs inconnus » | Rapport / dry-run ou warn d'abord (mesurer avant de bloquer) |
| « bloque des déploiements légitimes » | Repasser en audit/warn, corriger la cause, exception tracée (*Service Impact*) |
| « sans ralentir les développeurs » | Guardrail automatique + exception tracée (vitesse préservée) |
| « gros delta de coût dans la PR » | Gate : approbation au-dessus d'un seuil (décision rare et chère) |
| « en quelques minutes », « identité du créateur » | Pattern événementiel (l'identité est dans l'événement) |
| « chaque nuit », « disques orphelins » | Job planifié : marquer, notifier, attendre, supprimer |
| « le budget est dépassé » | Le budget notifie seulement ; l'action passe par action group ou Budgets actions |
| « exiger un tag » sur AWS | SCP (la tag policy n'évalue pas le non-tagué) |
| « hériter un tag manquant » sur Azure | `modify` + tâche de remédiation pour l'existant |
| « deux automatisations se contredisent » | Inventaire et propriétaires des automatisations (gouvernance, pas outil) |
| « choisir un outil » | Critères écrits, FOCUS, clauses de sortie, décision documentée |
| « niveau Run » | Politique dans le pipeline et appliquée en direct, pas un meilleur dashboard |

## Fiches détaillées par sujet
- [Quoi automatiser](05-automatisation-gouvernance/01-quoi-automatiser.md) — grille réversible/fréquent/petit, ingestion FOCUS, tagging et anomalies, planification et nettoyage, engagements avec humain, plafonds IA, SaaS
- [Maturité](05-automatisation-gouvernance/02-maturite.md) — manuel, semi-automatique, full auto encadré ; crawl/walk/run des deux capabilities et écart shift-left vs grille
- [Policy as code](05-automatisation-gouvernance/03-policy-as-code.md) — effets et assignations Azure Policy, SCP, tag policies et AWS Config, org policies GCP, OPA/Conftest, Checkov, Sentinel
- [Guardrail ou gate](05-automatisation-gouvernance/04-guardrail-ou-gate.md) — guardrail automatique, gate d'approbation ciblé, exceptions tracées (exemptions Azure), Iron Triangle
- [CI CD](05-automatisation-gouvernance/05-ci-cd.md) — policy check IaC, coût dans la PR (Infracost, guardrails), warn ou fail, runtime comme filet
- [Remédiation](05-automatisation-gouvernance/06-remediation.md) — patterns événementiel, planifié, sur seuil (le budget comme déclencheur), politique, ChatOps ; Cloud Custodian ; checklist de risques
- [Outillage](05-automatisation-gouvernance/07-outillage.md) — natif, tiers, open source, interne ; OpenCost, Custodian, Infracost ; critères officiels et FOCUS ; ROI
- [Mesure](05-automatisation-gouvernance/08-mesure.md) — KPIs Governance et Tools avec formules et calculs, FPR, Service Impact, culture d'ingénierie

## Ce qu'il faut maîtriser

### 1. Rappels du Framework utiles pour l'ingénieur

- **FinOps Automation Solution** : *« scripting, workflows, APIs, or other programmatic approaches »* pour automatiser des activités FinOps répétables.
- **Shift-Left FinOps** : l'outil affiche un signal de coût ou **bloque** une action *« before the cost is incurred, not after »*.
- **Guardrails** : *« mandatory pathways »* (workflows d'approbation, contrôles d'architecture, blocage automatique). **Automation** : *« encodes policy compliance directly into systems »* (policy as code, détection et remédiation automatiques) ; sa part **croît avec la maturité**.
- **Policy as code** : les règles sont versionnées, revues (PR), testées et déployées comme du code, avec un historique et un rollback.

### 2. Maturité : du script manuel à l'application en direct

| | Crawl | Walk | Run |
|---|---|---|---|
| Automation, Tools & Services | Script ou dashboard **lancé à la main**, gaspillage vu **après coup** ; pas d'analyse build/buy | Script **planifié** (nightly), **pas encore** dans la CI/CD ; build/buy de base | Build/buy **documenté**, ROI réel comparé au projeté, réévaluation continue |
| Governance, Policy & Risk | Politique documentée, conformité vérifiée **à la main** en revue de design | Politiques standardisées, monitoring outillé, **application encore manuelle** | Politique **dans les outils de build et de déploiement**, conformité surveillée automatiquement |

- Nuance : la définition *Shift-Left FinOps* place le **delta de coût dans la PR** dès Walk et l'**application en direct** (throttling, arrêts planifiés) en Run. Retenir l'ordre : **manuel après coup → planifié → pipeline → en direct**.
- Trois niveaux opérationnels : **manuel**, **semi-automatisé** (un humain approuve), **entièrement automatisé** encadré. Une règle monte d'un palier à la fois : **rapport / dry-run → approbation → automatique**, hors-prod d'abord. Détail : [Maturité](05-automatisation-gouvernance/02-maturite.md).

### 3. Quoi automatiser

Règle : **plus l'action est réversible, fréquente, à faible valeur et à faible rayon d'impact, plus on peut l'automatiser complètement**.
- Automatique : ingestion des exports FOCUS (fraîcheur surveillée), héritage de tag, `created-by`, routage des anomalies, arrêts nocturnes avec opt-out, plafonds IA, reporting.
- Semi-automatique : nettoyage des orphelins (délai de grâce), valeur métier d'un tag manquant, rightsizing (PR ou ticket).
- Humain : **achat d'engagements** (irréversible), suppression et rightsizing **en prod**, qualification d'une anomalie, relèvement d'un plafond IA.
- Grille, calculs et table complète des candidats : [Quoi automatiser](05-automatisation-gouvernance/01-quoi-automatiser.md).

### 4. Policy as code : un mécanisme par fournisseur

| Besoin | Azure | AWS | GCP |
|---|---|---|---|
| Exiger un tag à la création | `deny` (*Require a tag on resources*) | **SCP** (`Null` sur `aws:RequestTag/<clé>`) ; *required tag keys* pour l'IaC | Contrainte custom (`'cost_center' in resource.labels`) |
| Standardiser clés et valeurs | `deny` + `allowedValues` | **Tag policies** (*enforced*) | Contrainte custom (condition CEL) |
| Corriger ou hériter | `modify` + tâche de remédiation | Config + SSM, EventBridge → Lambda | Eventarc → fonction, IaC |
| Tester sans bloquer | `audit`, `DoNotEnforce` | Rapport tag policies, AWS Config | **Dry-run** (`dryRunSpec`) |

- **AWS tag policies n'exigent pas la présence d'un tag** : *« Untagged resources… aren't evaluated for compliance »*. Les SCP **n'accordent aucun droit** et ne touchent pas le compte de management.
- **GCP** : une org policy = **une contrainte**, **héritée** org → folders → projects.
- **Azure** : `modify` est évalué **avant** `deny` (ordre complet et assignations : [Policy as code](05-automatisation-gouvernance/03-policy-as-code.md)) ; superposition = **« cumulative most restrictive »** ; gouverner au **management group**.
- Côté IaC : OPA/Conftest, Checkov, Sentinel, PSRule. Côté plateforme data : compute policies Databricks (`dbus_per_hour`, contournées par *unrestricted cluster creation*), détail en [fiche 06](06-azure-databricks-finops/03-gouvernance.md).

### 5. Budgets : un déclencheur lent pour l'automatisation

- Un budget **n'arrête rien** et réagit avec ~24 h de retard : on y branche une automatisation (Azure action group, AWS Budgets actions, GCP Pub/Sub). Référence budgets : [Budgets et dashboards](04-valeur-prevision/05-budgets-dashboards.md) ; chaînes d'automatisation : [Remédiation](05-automatisation-gouvernance/06-remediation.md).

### 6. CI/CD : garde-fous avant le merge

- Pipeline d'une PR d'infrastructure : **policy check IaC** → **delta de coût** commenté (Infracost) → **seuil** d'approbation → `what-if` / `plan` relu → déploiement.
- **Warn** pour une règle nouvelle, **fail** pour une violation claire, **gate** pour un gros delta, **exception tracée** pour l'urgence.
- La politique **runtime** (Azure Policy, SCP, org policy) reste le **filet** : portail, console et scripts échappent à la CI. Détail : [CI CD](05-automatisation-gouvernance/05-ci-cd.md).

### 7. Guardrail ou gate

- **Guardrail** : contrôle **automatique** sur le chemin (*paved road*) qui guide, corrige ou bloque sans jugement humain. **Gate** : point de passage qui exige une **décision explicite** et ajoute de la latence.
- Décision fréquente, petite, réversible, binaire → guardrail ; rare, grosse, irréversible, contextuelle → gate. Toute règle bloquante a un **chemin d'exception** tracé et daté (Azure : exemption *Waiver* avec `expiresOn`).
- *The Iron Triangle* : trop de gates protège le coût au prix de la vitesse. Détail : [Guardrail ou gate](05-automatisation-gouvernance/04-guardrail-ou-gate.md).

### 8. Remédiation automatique

| Pattern | Chaîne type | Usage |
|---|---|---|
| **Événementiel** | Activity Log / CloudTrail / Audit Logs → Event Grid / EventBridge / Eventarc → fonction | `created-by`, correction immédiate |
| **Planifié** | Timer → requête → action | Arrêts nocturnes, orphelins |
| **Sur seuil** | Budget → action group / Budgets actions / Pub/Sub | Freiner le hors-prod |
| **Politique** | `modify` / `deployIfNotExists` + remédiation ; Config + SSM | Tags et configs à l'échelle |
| **ChatOps** | Bot → approuver / refuser → exécution journalisée | Semi-automatique, prod |

- **Cloud Custodian** : règles YAML multi-cloud, `--dryrun` (filtres sans actions), cycle `mark-for-op` → `marked-for-op`.
- Garde-fous : dry-run, hors-prod d'abord, propriétaire notifié, délai de grâce, tag d'exclusion revu, stop avant delete, snapshot, plafond d'actions, journal, moindre privilège, **inventaire** des automatisations. Exemples et checklist : [Remédiation](05-automatisation-gouvernance/06-remediation.md).

### 9. Outillage

- Quatre familles : **natif** (gratuit, runtime, mono-cloud), **tiers** (multi-cloud, lock-in à contractualiser), **open source** (pas de licence, coût d'exploitation), **interne** (sur mesure, dette).
- Critères officiels : *functionality, integration complexity, cost, scalability, sustainability* + **interoperability and open standards** (FOCUS) ; Procurement : accès aux données, **exit strategies** ; Finance : coût complet.
- **OpenCost** = coûts Kubernetes (CNCF Incubating) ; **Cloud Custodian** = règles YAML ; **Infracost** = coût des changements IaC dans la PR. Détail : [Outillage](05-automatisation-gouvernance/07-outillage.md).

### 10. Mesurer l'automatisation et la gouvernance (KPIs du Framework)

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
| *Tools & Services* : couverture et valeur | Part des activités répétables automatisées ; économies ou coûts évités vs investissement total |
| *Tools & Services* : usage | Coût inactif évité, adoption par persona, *time to value* |

- Culture : l'automatisation **route** vers le propriétaire (tag `owner`), les exceptions sont tracées et revues, et un blocage injustifié est un **bug de la règle**, pas une faute du développeur. Calculs : [Mesure](05-automatisation-gouvernance/08-mesure.md).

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
- **« Script → nuit → pipeline → en direct »**
  Crawl, Walk, Run de l'automatisation : le coût est vu après coup, puis le lendemain, puis avant le merge, puis pendant l'exécution.
- **« Réversible, fréquent, petit = auto ; irréversible, rare, gros = humain »**
  Le tri de ce qu'on automatise complètement ; l'achat d'engagement reste toujours humain.
- **« Glissière ou péage »**
  Guardrail = glissière : automatique, on roule sans s'arrêter. Gate = péage : on s'arrête, quelqu'un valide. Le péage se réserve aux grosses sorties.
- **« Dry-run, notifier, attendre, agir, tracer »**
  L'ordre d'une remédiation sûre : rapport sans action, propriétaire prévenu, délai de grâce, action réversible de préférence, journal.
- **« Éteint ? Corrige, bloque, note, protège… puis déploie »**
  Ordre Azure Policy : `disabled`, puis `append`/`modify`, `deny`, `audit`/`manual`/`auditIfNotExists`, `denyAction` ; après la création, `deployIfNotExists`. D'où : l'héritage de tag passe avant le blocage.
- **« Tag policy standardise, SCP exige »**
  Sur AWS, la tag policy uniformise clés et valeurs mais ignore le non-tagué ; seule la SCP refuse une création sans tag.
- **« Le budget sonne, l'action group agit »**
  Un budget notifie, jamais il n'arrête ; l'arrêt passe par une automatisation branchée dessus (action group, Budgets actions, Pub/Sub).
- **« Warn pour mesurer, fail pour le clair, gate pour le gros »**
  Le réglage d'un contrôle en CI : règle neuve en avertissement, violation évidente bloquée, gros delta soumis à approbation.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 8–24 h | Délai de disponibilité des données de coût Azure | Un budget a un jour de retard |
| 24 h | Évaluation des budgets Azure ; cycle de réévaluation complet d'Azure Policy | Une fois par jour |
| ~5 min / ~15 min | Délai d'application d'une assignation Azure Policy / résultat de conformité d'une ressource créée | |
| 1 | Contrainte par organization policy GCP | Une policy, une contrainte |
| 6 | Tags max vérifiés par la règle AWS Config `required-tags` | `tag1Key` à `tag6Key` |
| 6.22.0 | Version minimale du provider Terraform AWS pour les *required tag keys* | |
| 60 jours | Historique des AWS Budgets actions dans la console | |
| Oct. 2024 | OpenCost passe CNCF **Incubating** | |
| 2–4 semaines | Fenêtre de métriques usuelle pour une analyse de rightsizing | |
| 90 jours | Exemple de seuil d'inactivité pour récupérer un siège SaaS | |
| 168 h → 60 h | VM dev allumée 12 h × 5 j au lieu de 24 × 7 : **64 %** d'économie | (168 − 60) / 168 |
| FPR | Faux positifs / violations signalées (ex. 30 / 200 = 15 %) | |
| ROI | (bénéfices − coût) / coût (ex. (330 − 160) / 160 ≈ 106 %) | |

## Pièges d'examen
- L'automatisation **la plus agressive** n'est pas la meilleure réponse : chemin d'exception, faux positifs, délai de grâce, hors-prod d'abord.
- « Automatiser l'achat de réservations sans validation » → **non** : engagement financier irréversible, humain dans la boucle.
- Une alerte de budget **n'arrête rien** : l'arrêt exige une automatisation configurée (action group Azure aux scopes subscription/RG, Budgets actions AWS, Pub/Sub GCP). Détail : [Budgets et dashboards](04-valeur-prevision/05-budgets-dashboards.md).
- AWS **tag policies** n'évaluent pas les ressources **non taguées** : pour exiger un tag, SCP (ou *required tag keys* pour l'IaC).
- `deny` ne corrige pas l'existant ; `modify` ne corrige l'existant **qu'avec** une tâche de remédiation ; `modify` passe **avant** `deny`, donc un tag hérité évite le blocage (c'est voulu).
- GCP : une org policy applique **une seule contrainte**, héritée ; le **dry-run** journalise les violations sans les refuser.
- Gouverner **au plus haut scope pertinent** (management group, OU, organisation/folder) plutôt que compte par compte.
- Les contrôles CI/CD ne couvrent que ce qui passe par la CI : garder la politique runtime.
- **Bloquer** une nouvelle règle dès le premier jour → risque de *Service Impact* ; commencer en audit/warn.
- Deux automatisations qui se contredisent (arrêt vs redémarrage) : problème d'**inventaire et de propriété** des automatisations, pas d'outil.
- Trop d'alertes non routées → **alert fatigue** : router vers le propriétaire, regrouper, prioriser.
- Databricks : les compute policies sont contournées par ceux qui ont **unrestricted cluster creation**.
- *Run* = application **dans le pipeline et en direct**, pas un meilleur dashboard.
- Choix d'outil : ni « toujours acheter » ni « toujours construire » ; critères documentés (fonctionnalité, intégration, coût, scalabilité, durabilité, standards ouverts comme FOCUS), clauses de sortie.
- Confondre **OpenCost** (coûts Kubernetes), **Cloud Custodian** (règles YAML de nettoyage) et **Infracost** (coût des changements IaC dans la PR).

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
Attendre que les assignations prennent effet (environ 5 minutes selon la doc Azure Policy), puis :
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

**Alternative sans installation** : la requête Azure Resource Graph de la fiche [Maturité](05-automatisation-gouvernance/02-maturite.md) (disques `Unattached`), dans *Resource Graph Explorer* ou avec `az graph query` (extension `resource-graph`).

### Étape 4 — Contrôle en PR (lecture, 10 min)
Ouvrir le workflow GitHub Actions de la fiche [CI CD](05-automatisation-gouvernance/05-ci-cd.md) (section « Exemples de pipelines ») et y repérer les trois réglages :
- **warn** : Checkov avec `soft_fail: true` (pour du Bicep, `framework: bicep`) ;
- **fail** : PSRule for Azure (`microsoft/ps-rule`, module `PSRule.Rules.Azure`, et `AZURE_BICEP_FILE_EXPANSION: true` dans `ps-rule.yaml` pour lire le Bicep) ou Conftest sur le plan Terraform ;
- **gate** : Infracost commente le delta ; au-delà du seuil, check requis et approbation d'un owner budgétaire.
Pour passer une étape en avertissement : `continue-on-error: true` (GitHub), `continueOnError: true` (Azure DevOps) ou, pour PSRule, `execution.break: Never`.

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
- https://www.finops.org/framework/capabilities/governance-policy-risk/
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
