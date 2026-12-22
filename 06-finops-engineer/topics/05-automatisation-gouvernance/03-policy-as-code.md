# Policy as code — FinOps Certified Engineer
> Fiche détaillée du sujet « Policy as code » de la mind map de [05 — Automatisation et gouvernance](../05-automatisation-gouvernance.md). Domaine officiel : **Automation** (thème officiel du cours ; capability *Governance, Policy & Risk* du domaine *Manage the FinOps Practice*).

## L'essentiel en 5 lignes
- **Principe** : une règle de gouvernance devient du code **versionné, revu, testé et déployé**, avec historique et rollback (mécanisme *Automation* du Framework).
- **Azure Policy** : `modify` passe **avant** `deny` (l'héritage de tag évite le blocage) ; `deny` ne corrige pas l'existant ; cumul « most restrictive ».
- **AWS** : la **SCP** exige un tag à la création ; la **tag policy** standardise mais ignore le non-tagué ; **AWS Config** détecte après coup.
- **GCP** : une organization policy applique **une contrainte**, héritée ; le **dry-run** journalise sans bloquer ; une contrainte custom peut exiger un label.
- **IaC** : OPA/Conftest, Checkov, Sentinel et PSRule contrôlent **avant** le déploiement ; la politique **runtime** du fournisseur reste le filet.

## Pourquoi « as code »

| Propriété | Ce que ça apporte | Exemple |
|---|---|---|
| Versionnée | Historique, qui a changé quoi | Dépôt Git `policies/` |
| Revue | Quatre yeux avant d'activer un blocage | PR approuvée par l'équipe plateforme + FinOps |
| Testée | Pas de *Service Impact* surprise | Jeux de tests Rego, assignation en `DoNotEnforce` |
| Déployée par pipeline | Même règle dans tous les environnements | Bicep / Terraform des définitions et assignations |
| Réversible | Rollback en un revert | Retour à l'effet `audit` |

- Gouverner au **plus haut scope pertinent** : management group (Azure), OU ou racine (AWS), organisation ou folder (GCP), plutôt que compte par compte.
- Rappel du cadre (guidelines / guardrails / automation) : fiche FOCP [Règles et argent](../../../03-finops-practitioner/topics/06-manage-finops-practice/03-rules-and-money.md) ; bases Azure Policy : fiche AZ-104 [Gouvernance](../../../04-az-104/topics/01-identites-gouvernance/03-gouvernance.md).

## Azure Policy : effets et ordre d'évaluation
### Les effets et leur rôle FinOps

| Effet | Rôle FinOps | Note ingénieur |
|---|---|---|
| `audit` | Mesurer la non-conformité | Première étape d'une nouvelle règle |
| `auditIfNotExists` | Mesurer l'absence d'une config liée (diagnostics, export) | Évalue une ressource enfant ou d'extension |
| `deny` | Bloquer le **neuf** non conforme | L'existant est seulement marqué non conforme |
| `modify` | Ajouter, remplacer, retirer un **tag** (ou certains alias) | Identité managée + `roleDefinitionIds` ; **tâche de remédiation** pour l'existant |
| `append` | Ajouter un champ | Préférer `modify` pour les tags (plus d'opérations, remédiation) |
| `deployIfNotExists` | Déployer une config manquante | Évalué après le succès de la création ; remédiation pour l'existant |
| `denyAction` | Empêcher une **suppression** | Seule action supportée : `delete` ; `cascadeBehaviors` pour la suppression du RG |
| `auditAction` | Journaliser une suppression | Forme audit de `denyAction` |
| `manual` | Attestation par un humain | Non interchangeable |
| `disabled` | Désactiver sans supprimer | Interchangeable avec tout effet |

Effets plus récents ou spécialisés : `addToNetworkGroup`, `mutate` (hors périmètre FinOps courant).

### Ordre d'évaluation (requête de création ou de mise à jour)
Azure Policy évalue toutes les assignations qui s'appliquent à la ressource, en deux temps (mode Resource Manager).

**Avant** de transmettre la requête au resource provider :
1. `disabled` : la règle doit-elle être évaluée ?
2. `append` et `modify` : ils peuvent modifier la requête, donc empêcher un `audit` ou un `deny` de se déclencher.
3. `deny` : évalué avant `audit` pour ne pas journaliser deux fois une ressource refusée.
4. `audit`.
5. `manual`.
6. `auditIfNotExists`.
7. `denyAction`, en dernier.

**Après** le code de succès du resource provider : `auditIfNotExists` et `deployIfNotExists` déterminent s'il faut journaliser davantage ou agir (DINE ne peut déployer qu'une fois la ressource créée).

Conséquence : un `modify` qui **hérite** `cost-center` du RG **évite** qu'un `deny` sur ce même tag bloque la création. C'est voulu : la correction passe avant le blocage.

- Built-ins utiles : *Require a tag on resources* (`deny`), *Inherit a tag from the resource group if missing* (`modify`), *Allowed locations*, *Allowed virtual machine size SKUs* (`deny` si `Microsoft.Compute/virtualMachines/sku.name` hors liste).
- Pour tester une règle sans bloquer : effet `audit` ou assignation en `enforcementMode: DoNotEnforce` (détail plus bas).

## Azure Policy : définition custom et assignations (approfondissement)
### Définition custom : hériter un tag seulement s'il manque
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
- `Indexed` : pour les tags, `modify` doit être en mode `indexed` **sauf** si la cible est un resource group (mode `All`).
- `add` ne réécrit pas une valeur déjà posée ; `addOrReplace` écrase ; `remove` (tags seulement) retire.
- La 2e condition (`notEquals: ""`) évite d'écrire une valeur vide quand le RG n'a pas le tag.
- `b24988ac…` = **Contributor** ; le rôle doit inclure les opérations de Contributor ou **Tag Contributor**.
- `conflictEffect` (défaut `deny`) : arbitre quand deux `modify` touchent la même propriété ou quand l'alias n'est pas modifiable.

### Assignation : déployer une règle sans casser

| Propriété | Valeurs | Usage FinOps |
|---|---|---|
| `enforcementMode` | `Default` (appliqué), **`DoNotEnforce`** (évalué, pas appliqué, pas d'entrée d'activity log), `Enroll` (appliqué aux seuls scopes inscrits) | Tester l'impact avant de bloquer ; déploiement progressif |
| `resourceSelectors` | Par `resourceLocation`, `resourceType`… (10 sélecteurs max, 50 valeurs par liste) | *Safe deployment* : une région d'abord |
| `overrides` | `policyEffect`, `definitionVersion` (10 max par assignation) | Passer un effet d'`audit` à `disabled` ou `deny` sans toucher la définition |
| `notScopes` | Scopes exclus | Exclusion **permanente** (≠ exemption tracée, voir [04-guardrail-ou-gate](04-guardrail-ou-gate.md)) |
| `nonComplianceMessages` | Texte libre | Expliquer **comment** se mettre en conformité |
| `identity` + `location` | Identité managée | Obligatoire pour `modify` et `deployIfNotExists` |

```bash
# Assigner au management group, d'abord sans appliquer
az policy assignment create -n deny-cost-center \
  --scope "/providers/Microsoft.Management/managementGroups/mg-corp" \
  --policy "$REQ" -p '{"tagName":{"value":"cost-center"}}' \
  --enforcement-mode DoNotEnforce
```
- Délais : une nouvelle assignation s'applique en **environ 5 minutes** ; le résultat d'une ressource créée apparaît **environ 15 minutes** plus tard ; cycle de réévaluation complet **toutes les 24 h** ; scan à la demande : `az policy state trigger-scan`.

## AWS : SCP, tag policies et AWS Config
### SCP : exiger un tag à la création
Adapté de l'exemple officiel *Require a tag on specified created resources* :
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyCreateSecretWithNoCostCenterTag",
      "Effect": "Deny",
      "Action": "secretsmanager:CreateSecret",
      "Resource": "*",
      "Condition": { "Null": { "aws:RequestTag/CostCenter": "true" } }
    },
    {
      "Sid": "DenyRunInstanceWithNoCostCenterTag",
      "Effect": "Deny",
      "Action": "ec2:RunInstances",
      "Resource": [ "arn:aws:ec2:*:*:instance/*", "arn:aws:ec2:*:*:volume/*" ],
      "Condition": { "Null": { "aws:RequestTag/CostCenter": "true" } }
    }
  ]
}
```
- `Null` = `"true"` → la clé est **absente** de la requête → `Deny`.
- Tous les appels ne supportent pas `aws:RequestTag` : vérifier action par action ; les clés de tag sont **sensibles à la casse**.
- Autres SCP FinOps : régions autorisées (`aws:RequestedRegion`), types d'instance (`ec2:InstanceType`), protection contre la suppression (`Deny` ciblé sur `*:Delete*`).

### Ce qu'il faut savoir des SCP
- Elles **n'accordent aucune permission** : elles fixent le **maximum** ; les permissions viennent toujours des politiques IAM.
- Elles n'affectent **pas le compte de management** ni les **service-linked roles** ; elles s'appliquent au root user des comptes membres.
- Un compte n'a que ce que **chaque parent** autorise (racine → OU → compte).
- AWS recommande de **tester** sur une OU d'essai avant d'attacher à la racine (risque de blocage général).

### Tag policies
- Standardisent **clés, valeurs, casse** ; en mode *enforced*, bloquent les **opérations de tagging** non conformes sur les types de ressources listés.
- *« Untagged resources or tags that aren't defined in the tag policy aren't evaluated for compliance »* : une tag policy **n'exige pas** la présence d'un tag.
- **Required tag keys pour l'IaC** (annoncé en novembre 2025) : contrôle avant création pour **CloudFormation** (hook `AWS::TagPolicies::TaggingComplianceValidator`, mode **WARN** ou **FAIL**), **Terraform** (provider AWS ≥ 6.22.0) et **Pulumi** (policy pack).

### AWS Config : détecter et corriger l'existant

| Élément | Valeur |
|---|---|
| Règle managée | `required-tags` (identifiant `REQUIRED_TAGS`), déclenchée sur **changement de configuration** |
| Paramètres | `tag1Key` (défaut `CostCenter`) à `tag6Key`, valeurs optionnelles en CSV : **6 tags** max par règle |
| Limite | *« this rule does not prevent you from creating resources with incorrect tags »* : détection, pas prévention |
| Remédiation | Documents **SSM Automation**, manuelle ou **automatique** (retries, ex. 5 en 300 s) ; le document managé `AWS-SetRequiredTags` **ne fonctionne pas** avec cette règle |

## GCP : organization policies
- **Organization Policy Service** : une policy applique **exactement une contrainte**, en mode actif, **dry-run** ou les deux.
- Contraintes **managed** (Google, anciennes en list ou boolean) ou **custom** (définies par l'organisation, conditions CEL sur les champs de la ressource).
- **Héritage** : les descendants (folders, projets) héritent par défaut ; un descendant peut surcharger.
- Exemples FinOps : `constraints/gcp.resourceLocations` (régions), contraintes custom sur le type de machine ou les labels.

```yaml
# Contrainte custom : exiger le label cost_center sur les nouvelles VM
name: organizations/ORGANIZATION_ID/customConstraints/custom.requireCostCenterLabel
resourceTypes:
- compute.googleapis.com/Instance
methodTypes:
- CREATE
- UPDATE
condition: "'cost_center' in resource.labels"
actionType: ALLOW
displayName: Exiger le label cost_center
```
```bash
gcloud org-policies set-custom-constraint constraint.yaml
# Policy en dry-run d'abord (dryRunSpec), puis en actif (spec)
gcloud org-policies set-policy policy.yaml --update-mask=dryRunSpec
gcloud org-policies set-policy policy.yaml --update-mask=spec
```
- **Dry-run** : *« violations of the policy are audit-logged, but the violating actions aren't denied »*. **Policy Simulator** pour tester l'effet avant d'appliquer.
- Une contrainte custom nouvellement appliquée ne touche pas l'**existant** (comme `deny` Azure).
- Protéger un projet de la suppression : poser un *lien* (terme anglais : verrou de protection, pas un « lien » hypertexte) avec la restriction `resourcemanager.projects.delete` (`gcloud alpha resource-manager liens create`). La suppression est bloquée tant que le *lien* n'est pas retiré.

## Contrôles IaC : OPA, Checkov, Sentinel (approfondissement)
### OPA / Rego sur un plan Terraform
```bash
terraform plan --out tfplan.binary
terraform show -json tfplan.binary > tfplan.json
```
```rego
package main

allowed_sizes := {"Standard_D2s_v5", "Standard_D4s_v5"}

deny contains msg if {
  some rc in input.resource_changes
  rc.type == "azurerm_linux_virtual_machine"
  "create" in rc.change.actions
  not rc.change.after.tags["cost-center"]
  msg := sprintf("%s : tag cost-center manquant", [rc.address])
}

warn contains msg if {
  some rc in input.resource_changes
  rc.type == "azurerm_linux_virtual_machine"
  not rc.change.after.size in allowed_sizes
  msg := sprintf("%s : taille %s hors catalogue", [rc.address, rc.change.after.size])
}
```
```bash
conftest test tfplan.json        # deny = échec, warn = avertissement
```
- Champs utiles du plan JSON : `resource_changes[].type`, `.change.actions`, `.change.after`.
- **Conftest** lit par défaut le dossier `policy/` et le package `main` ; règles `deny`, `violation` (données structurées) et `warn`. Syntaxe Rego v1 : `contains` et `if`.
- OPA seul : `opa exec --decision <chemin> --bundle policy/ tfplan.json` (exemple officiel : score de *blast radius* d'un plan).

### Autres moteurs

| Outil | Cible | Mode « warn » | Particularité |
|---|---|---|---|
| **Checkov** | Terraform, CloudFormation, Bicep, Kubernetes… | `soft_fail` (pas de code d'erreur) | Checks intégrés + custom |
| **Sentinel** | HCP Terraform / Terraform Enterprise | **advisory** | *soft-mandatory* (passe sauf **override**), *hard-mandatory* (seul moyen : retirer la politique) |
| **PSRule for Azure** | ARM, Bicep | Option `execution.break: Never` (ou `continue-on-error` sur l'étape) | Règles alignées sur le Well-Architected Framework |
| **Infracost** policies | IaC + prix | Commentaire de PR | Politiques FinOps (régions, types préférés) et de tagging, voir [05-ci-cd](05-ci-cd.md) |

## Garde-fous de plateforme : exemple Databricks
- **Compute policies** : types `fixed`, `forbidden`, `allowlist`, `blocklist`, `regex`, `range`, `unlimited` ; `dbus_per_hour` (attribut virtuel) plafonne le coût horaire en DBU ; `autotermination_minutes` fixé ; `custom_tags.*` en allowlist.
- Contournées par qui a la permission **unrestricted cluster creation** (accès à du compute entièrement configurable) : la retirer pour que les politiques s'appliquent.
- Une politique peut aussi limiter le **nombre de computes par utilisateur** ; déployées par Terraform ou API, les politiques sont versionnées. Détail : [03-gouvernance](../06-azure-databricks-finops/03-gouvernance.md).

## Tableaux de comparaison / de décision

| Besoin | Azure | AWS | GCP | IaC / multi-cloud |
|---|---|---|---|---|
| **Exiger un tag** à la création | `deny` (*Require a tag on resources*) | **SCP** `Null` sur `aws:RequestTag/<clé>` ; required tag keys (IaC) | Contrainte custom `'k' in resource.labels` | OPA/Conftest, Checkov, Sentinel, PSRule |
| **Standardiser** valeurs et casse | `deny` + `allowedValues` | **Tag policies** (*enforced*) | Contrainte custom | Règles IaC |
| **Corriger / hériter** un tag | `modify` + remédiation | Pas d'héritage natif : tags de stack, EventBridge → Lambda, Config + SSM | IaC, Eventarc → fonction | Tags par défaut des modules |
| **Régions** | *Allowed locations* | SCP `aws:RequestedRegion` | `gcp.resourceLocations` | Règle IaC |
| **SKU / tailles** | *Allowed virtual machine size SKUs* | SCP `ec2:InstanceType` | Contrainte custom `resource.machineType` | Règle IaC |
| **Audit sans bloquer** | `audit`, `auditIfNotExists`, `auditAction`, `DoNotEnforce` | Rapport tag policies, AWS Config, hook en WARN | **Dry-run** | `warn`, `soft_fail`, *advisory* |
| **Protéger de la suppression** | `denyAction`, verrous | SCP `Deny` ciblé *Lien* (verrou) de projet sur `resourcemanager.projects.delete` | — |
| **Détecter l'existant** | Évaluation de conformité (24 h) | AWS Config rules | Dry-run, Policy Simulator | Cloud Custodian |

| Question | Réponse |
|---|---|
| Bloquer le neuf **et** corriger l'existant (Azure) | `deny` pour le neuf + `modify` avec **tâche de remédiation** pour l'existant |
| Exiger un tag sur AWS | **SCP** (ou required tag keys côté IaC), pas une tag policy seule |
| Tester une règle GCP | **Dry-run** |
| Tester une règle Azure | `audit` ou `DoNotEnforce` |
| Une seule langue pour plusieurs clouds en CI | **OPA/Rego** (Conftest) |

## Pièges d'examen
- « Une tag policy AWS garantit que tout est tagué » : **faux**, les ressources non taguées ne sont pas évaluées.
- Les SCP **n'accordent** pas de droits et ne touchent pas le **compte de management**.
- `deny` ne corrige pas l'existant ; `modify` ne le corrige **qu'avec une tâche de remédiation** (et une identité managée).
- Oublier que `modify` passe **avant** `deny` : l'héritage peut éviter un blocage, c'est voulu.
- Deux assignations contradictoires Azure : résultat **cumulative most restrictive**, pas « la plus proche gagne ».
- AWS Config `required-tags` **détecte**, il n'empêche pas la création.
- Activer une règle bloquante à la **racine** de l'organisation sans test (AWS le déconseille explicitement).
- Croire que les contrôles IaC suffisent : tout ne passe pas par la CI (portail, console, scripts) → garder la politique **runtime**.
- Sentinel *soft-mandatory* ≠ *hard-mandatory* : seul le premier accepte un **override**.

## Questions flash
1. Ordre d'évaluation de `modify` et `deny` ?
<details><summary>Réponse</summary>

`modify` (et `append`) **avant** `deny`.
</details>

2. Que faut-il pour qu'un `modify` corrige les ressources existantes ?
<details><summary>Réponse</summary>

Une **tâche de remédiation**, exécutée par l'**identité managée** de l'assignation (avec un rôle incluant Contributor ou Tag Contributor).
</details>

3. Valeur d'`enforcementMode` pour évaluer sans appliquer ?
<details><summary>Réponse</summary>

**`DoNotEnforce`**.
</details>

4. Condition SCP pour exiger le tag `CostCenter` à la création ?
<details><summary>Réponse</summary>

`"Null": { "aws:RequestTag/CostCenter": "true" }` dans un statement `Deny`.
</details>

5. Qui n'est pas affecté par les SCP ?
<details><summary>Réponse</summary>

Le **compte de management** et les **service-linked roles**.
</details>

6. Une tag policy évalue-t-elle une ressource sans tag ?
<details><summary>Réponse</summary>

**Non**.
</details>

7. Combien de tags la règle AWS Config `required-tags` vérifie-t-elle au plus ?
<details><summary>Réponse</summary>

**6**.
</details>

8. Que fait le dry-run d'une organization policy GCP ?
<details><summary>Réponse</summary>

Il **journalise** les violations sans **refuser** les actions.
</details>

9. Règles reconnues par Conftest ?
<details><summary>Réponse</summary>

`deny`, `violation` et `warn` (package `main` par défaut).
</details>

10. Les trois niveaux Sentinel ?
<details><summary>Réponse</summary>

*Advisory* (avertit), *soft-mandatory* (bloque sauf override), *hard-mandatory* (bloque, seul recours : retirer la politique).
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-basics — liste des effets, ordre d'évaluation, cumulative most restrictive
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-modify — opérations, mode indexed, roleDefinitionIds, conflictEffect, existant non modifié sans remédiation
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-deny-action — `delete` seul, cascadeBehaviors, auditAction
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/assignment-structure — enforcementMode (Default, DoNotEnforce, Enroll), resourceSelectors, overrides, notScopes, identity
- https://learn.microsoft.com/en-us/azure/governance/policy/how-to/get-compliance-data — délais (5 min, 15 min, 24 h), trigger-scan
- https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html — SCP sans octroi de droits, compte de management, service-linked roles, test sur OU
- https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps_examples_tagging.html — exemple *Require a tag on specified created resources*
- https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_tag-policies.html — tag policies, ressources non taguées non évaluées
- https://docs.aws.amazon.com/organizations/latest/userguide/enforce-required-tag-keys-iac.html — hook CloudFormation WARN/FAIL, Terraform ≥ 6.22.0, Pulumi
- https://docs.aws.amazon.com/config/latest/developerguide/required-tags.html — règle `required-tags`, 6 tags, pas de prévention
- https://docs.aws.amazon.com/config/latest/developerguide/setup-autoremediation.html — remédiation SSM automatique, retries
- https://docs.cloud.google.com/resource-manager/docs/organization-policy/overview — une contrainte par policy, héritage, dry-run, Policy Simulator
- https://docs.cloud.google.com/resource-manager/docs/project-liens — liens contre la suppression d'un projet
- https://microsoft.github.io/PSRule/v3/concepts/PSRule/en-US/about_PSRule_Options — `execution.break`
- https://docs.cloud.google.com/compute/docs/access/custom-constraints — YAML de contrainte custom, `resource.labels`, `--update-mask=dryRunSpec`
- https://www.openpolicyagent.org/docs/terraform — plan JSON, `opa exec`
- https://www.conftest.dev/ — règles deny/warn/violation, package main
- https://github.com/bridgecrewio/checkov-action — `soft_fail`
- https://developer.hashicorp.com/sentinel/docs/concepts/enforcement-levels — advisory, soft-mandatory, hard-mandatory
- https://docs.databricks.com/aws/en/admin/clusters/policies — compute policies
