# CI/CD : garde-fous avant le merge — FinOps Certified Engineer
> Fiche détaillée du sujet « CI CD » de la mind map de [05 — Automatisation et gouvernance](../05-automatisation-gouvernance.md). Domaine officiel : **Automation** (thème officiel du cours ; capabilities *Automation, Tools & Services* et *Governance, Policy & Risk*).

## L'essentiel en 5 lignes
- **Principe** : la CI/CD est le lieu du **shift-left** : le coût s'affiche, ou l'action est bloquée, **avant** l'engagement (Walk = delta en PR).
- Pipeline d'une PR d'infra : **policy check IaC** → **delta de coût** commenté → **seuil** d'approbation → `what-if` / `plan` relu → déploiement.
- **Warn** pour mesurer une règle nouvelle, **fail** pour une violation claire, **gate** pour un gros delta, **exception tracée** pour l'urgence.
- La CI ne voit que ce qui passe par elle : portail, console et scripts y échappent ; la politique **runtime** reste le **filet**.
- Le delta de coût est un **signal de valeur**, pas un veto : une hausse peut être juste, une baisse exige quand même une revue.

## Contrôle de politique sur le code IaC
- Définition officielle du *Shift-Left FinOps* : *« the tooling surfaces a cost signal or blocks an action before the cost is incurred, not after »*. Le Framework cite en Walk des **pull requests qui affichent le delta de coût**.

### Où et quoi vérifier

| Étape | Outil | Exemples de règles FinOps |
|---|---|---|
| Pré-commit / IDE | Checkov, extension Infracost, linters | Tag manquant, SKU hors catalogue, avant même la PR |
| PR : analyse statique | **Checkov** (Terraform, CloudFormation, Bicep, Kubernetes), **PSRule for Azure** (ARM, Bicep) | Tags obligatoires, régions autorisées, auto-shutdown sur les VM dev |
| PR : analyse du **plan** | **OPA / Conftest** sur `terraform show -json`, **Sentinel** (HCP Terraform) | Nombre de ressources créées, types d'instance, delta de capacité |
| Avant déploiement | `az deployment ... what-if`, `terraform plan` relu | Changements réels, suppressions inattendues |
| Après déploiement | Politique runtime + scan de conformité | Ce qui a échappé à la CI |

- Analyser le **plan** plutôt que le code source : le plan résout variables, modules et valeurs par défaut (une taille de VM venue d'une variable n'apparaît qu'au plan).
- Détail des moteurs et exemples Rego : [03-policy-as-code](03-policy-as-code.md).

### AWS : contrôle des tags requis par les outils IaC
- Tag policies avec *required tag keys* contrôlées **avant création** : hook CloudFormation `AWS::TagPolicies::TaggingComplianceValidator` en `FailureMode` **WARN** ou **FAIL**, provider Terraform AWS ≥ 6.22.0, policy pack Pulumi.
- Avantage : **une seule définition** (la tag policy) pour tous les outils IaC.

### Azure : conformité comme étape de pipeline
- Action GitHub `azure/policy-compliance-scan` : lance un scan de conformité sur des scopes et peut **conditionner le workflow** à l'état de conformité (utile après déploiement ou en planifié).

## Le coût dans la pull request
### Infracost

| Élément | Détail (doc actuelle) |
|---|---|
| Rôle | *« shifts cloud costs left—into your engineering workflow »* : coût des changements IaC visible dans la PR |
| IaC supportés | **Terraform**, **CloudFormation**, **AWS CDK** ; clouds AWS, Azure, Google Cloud |
| Fonctionnement | Analyse **locale** du projet pour les types et quantités, prix via l'API Infracost ; *« No cloud credentials or secrets are sent to the API »* |
| CLI actuelle | `infracost setup`, `infracost scan ./terraform` (coût, violations de politiques FinOps, tags), `infracost policies`, `infracost guardrails`, `infracost price < snippet.tf` |
| Anciennes commandes | `infracost breakdown`, `infracost diff`, `infracost comment` : CLI historique, absentes de la référence actuelle des commandes |
| Commentaire de PR | *« the cost diff, FinOps policy violations, and tagging issues »* introduits par le changement |
| Intégrations | GitHub Actions, GitLab CI, Azure DevOps, et d'autres |

### Guardrails de coût Infracost (Infracost Cloud)

| Déclencheur | Exemple | Remarque |
|---|---|---|
| **Cost change** | PR qui ajoute > 2 000 $/mois | Montant absolu |
| **Cost change percentage** | Hausse > 25 % | S'adapte à la dépense actuelle |
| **Monthly cost threshold** | Coût total qui **franchit** 10 000 $/mois | Unidirectionnel : 9 500 → 10 500 déclenche, 10 500 → 11 000 non |

Actions : **notifier** (e-mail, Slack, Teams), **commentaire de PR** (recommandé), **bloquer / exiger une approbation** (check requis dans GitHub, Azure Repos, GitLab ou Bitbucket). Infracost suit aussi le **coût évité** : écart entre le coût maximal atteint par une PR et son coût final mergé.

### Exemple chiffré
- PR : passage d'un cluster de 3 à 6 nœuds D8s à 280 €/mois chacun, ajout d'un disque premium de 1 To à 120 €/mois.
- Delta = 3 × 280 + 120 = **960 €/mois**, soit 11 520 €/an.
- Règles : < 500 €/mois → information ; 500 à 2 000 €/mois → **warn** + mention de l'owner ; > 2 000 €/mois → **gate**. Ici : warn, l'owner est notifié, pas de blocage.
- Lecture **valeur** : si la PR absorbe une hausse de trafic de 2×, le coût unitaire peut baisser. Le delta s'interprète avec l'unit economics ([01-unit-economics](../04-valeur-prevision/01-unit-economics.md)).

### Hors Infracost
- Bicep / ARM : `what-if` montre les changements mais **pas le coût** ; estimation via l'**Azure Retail Prices API** ou la calculatrice (pratique courante).
- Estimation avant déploiement plus largement (revue d'architecture, calculateur) : [03-shift-left](../04-valeur-prevision/03-shift-left.md).

## Avertir ou bloquer : warn ou fail
### Les interrupteurs par outil

| Outil | Avertir (non bloquant) | Bloquer |
|---|---|---|
| Checkov | `soft_fail: true` (*« do not return an error code if there are failed checks »*) | Par défaut (code d'erreur) |
| PSRule for Azure | Option `execution.break: Never` (dans `ps-rule.yaml`) | Par défaut (`OnError` : une règle de sévérité Error en échec) |
| GitHub Actions (toute étape) | `continue-on-error: true` | Étape en échec |
| Conftest | Règle `warn` | Règle `deny` / `violation` |
| Sentinel | *advisory* | *soft-mandatory* (override possible), *hard-mandatory* |
| Hook CloudFormation tag policies | `FailureMode: WARN` | `FailureMode: FAIL` |
| Infracost guardrails | Notification, commentaire | Check requis en échec |
| Azure DevOps | `continueOnError: true` sur l'étape | Étape en échec |
| Azure Policy (runtime) | `audit`, `DoNotEnforce` | `deny` |

### Décider

| Situation | Choix | Pourquoi |
|---|---|---|
| Règle nouvelle, faux positifs inconnus | **Warn** | Mesurer avant de bloquer |
| Violation claire et peu coûteuse à corriger (tag manquant, région interdite) | **Fail** | Corrigé en une minute par le développeur |
| Delta de coût faible, dans le budget | Warn / information | Ne pas freiner pour du bruit |
| Delta de coût élevé | **Gate** : approbation requise | Décision à forte valeur, humaine ([04-guardrail-ou-gate](04-guardrail-ou-gate.md)) |
| Urgence (hotfix) | Chemin d'exception **tracé** (label, approbation) | Ne pas pousser au contournement |

- Progression type d'une règle : warn 2 à 4 semaines → mesure du *False Positive Rate* et du nombre de PR touchées → correction des faux positifs → fail.
- Un fail doit dire **comment corriger** (message explicite, lien vers le module conforme).

### Faire respecter les checks
- **Protection de branche** : checks marqués **requis**, revue obligatoire, pas de push direct sur `main`.
- **CODEOWNERS** : les fichiers de politique (`policy/`, définitions Azure Policy) exigent l'approbation de l'équipe plateforme ou FinOps.
- Les **politiques elles-mêmes** passent par le pipeline : test des règles Rego, déploiement des définitions et assignations Azure Policy en Bicep, d'abord en `DoNotEnforce`.

### Scénario de déploiement d'une nouvelle règle CI

| Semaine | Mode | Mesure | Décision |
|---|---|---|---|
| 1–2 | Warn sur tous les dépôts | 180 PR analysées, 27 signalées, 6 faux positifs (FPR = 22 %) | Corriger la règle (exclure les modules de test) |
| 3 | Warn | 160 PR, 14 signalées, 1 faux positif (7 %) | Préparer le passage en fail, communiquer |
| 4+ | **Fail** + chemin d'exception (label + approbation) | *Breach Rate* au premier passage en baisse | Revue mensuelle |

### Après le merge
1. `what-if` / `plan` relu dans la PR ou à l'étape de déploiement.
2. Déploiement par identité de pipeline à moindre privilège.
3. Politique **runtime** : refuse ce qui aurait contourné la CI.
4. Scan de conformité planifié et rapport (KPI *Breach Rate*, [08-mesure](08-mesure.md)).

## Exemples de pipelines (approfondissement)
### Workflow GitHub Actions (Terraform et Bicep)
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

      # WARN : règles récentes, on mesure les faux positifs
      - name: Checkov - warn
        uses: bridgecrewio/checkov-action@v12
        with:
          directory: infra
          soft_fail: true

      # FAIL : règles stables sur le plan Terraform
      - name: Plan JSON
        run: |
          terraform -chdir=infra init -input=false
          terraform -chdir=infra plan -out tfplan.binary -input=false
          terraform -chdir=infra show -json tfplan.binary > tfplan.json
      - name: Conftest - fail sur deny
        run: conftest test tfplan.json --policy policy/

      # FAIL : règles Azure stables sur le Bicep (PSRule for Azure ;
      # ps-rule.yaml : configuration: AZURE_BICEP_FILE_EXPANSION: true)
      - name: PSRule for Azure - fail
        uses: microsoft/ps-rule@v2
        with:
          modules: PSRule.Rules.Azure
          inputPath: infra/

      # COÛT : commentaire Infracost ; au-delà du seuil, check requis
      # en échec -> approbation d'un owner budgétaire (guardrail Infracost)
```
- Épingler une version précise de chaque action ; l'installation de Terraform, Conftest et Infracost dans le job n'est pas montrée.
- Pour du Bicep, Checkov prend `framework: bicep`.
- La protection de branche doit rendre les checks **requis**, sinon un fail n'empêche pas le merge.

### Équivalent Azure DevOps
```yaml
trigger: none
pr:
  paths:
    include: [ infra/* ]
pool:
  vmImage: ubuntu-latest
steps:
  - script: pip install checkov && checkov -d infra --soft-fail
    displayName: Checkov (warn)
  - script: |
      az bicep build --file infra/main.bicep
      az deployment group what-if -g rg-app-dev -f infra/main.bicep
    displayName: What-if (changements, pas de coût)
  - script: conftest test infra/tfplan.json --policy policy/
    displayName: Conftest (fail sur deny)
    continueOnError: false
```
- `--soft-fail` côté CLI Checkov équivaut à `soft_fail: true` de l'action GitHub ; `continueOnError: true` rendrait une étape non bloquante.
- Le `what-if` exige une session Azure : dans Azure DevOps, tâche `AzureCLI@2` avec une service connection ; l'étape `script` ci-dessus suppose une session déjà ouverte.

## Tableaux de comparaison / de décision

| | Contrôle CI/CD | Politique runtime |
|---|---|---|
| Quand | Avant le merge / déploiement | À l'appel API de création ou modification |
| Couvre | Changements passés par le dépôt | **Tout** (portail, CLI, IaC, SDK) |
| Retour | Dans la PR, au développeur | Erreur de l'API, état de conformité |
| Coût visible | **Oui** (delta) | Non |
| Contournable | Oui (hors CI) | Non (sauf exemption) |
| Rôle | Signal **tôt** | **Filet** |

| Besoin | Outil |
|---|---|
| Delta de coût dans une PR Terraform | **Infracost** |
| Bloquer les PR au-delà d'un seuil de coût | Infracost guardrails (check requis) |
| Règle multi-cloud sur le plan | **OPA / Conftest** |
| Contrôles intégrés sans écrire de règles | **Checkov** |
| Politique dans HCP Terraform avec override | **Sentinel** soft-mandatory |
| Bicep / ARM Azure | **PSRule for Azure**, `what-if` |
| Tags requis AWS identiques pour CFN, Terraform, Pulumi | Tag policies *required tag keys* |

## Pièges d'examen
- **Bloquer toute PR qui augmente le coût** : l'objectif est la valeur, pas le coût minimal ; information sous le seuil, gate au-dessus.
- Fusionner **automatiquement** une PR qui baisse le coût sans revue : la qualité et la sécurité comptent toujours.
- Compter sur la CI seule : ce qui est créé dans le portail ou la console y échappe → politique runtime.
- Passer une règle neuve directement en **fail** : risque de *Service Impact* ; warn d'abord.
- Un check en échec **non requis** dans la protection de branche ne bloque rien.
- Analyser seulement le code source : les variables et modules se résolvent au **plan**.
- Attendre la facture mensuelle pour connaître le coût d'un changement : c'est l'inverse du shift-left.
- Croire que `what-if` Azure donne le coût : il donne les **changements**, pas le prix.

## Questions flash
1. Définition officielle du Shift-Left FinOps ?
<details><summary>Réponse</summary>

L'outil affiche un signal de coût ou **bloque** une action **avant** que le coût soit engagé, pas après.
</details>

2. Les quatre étapes d'une PR d'infrastructure outillée ?
<details><summary>Réponse</summary>

Policy check IaC → estimation du delta de coût dans la PR → seuil avec approbation → `what-if` / `plan` relu avant déploiement.
</details>

3. Option Checkov pour ne pas échouer ?
<details><summary>Réponse</summary>

**`soft_fail: true`**.
</details>

4. IaC pris en charge par Infracost selon sa doc ?
<details><summary>Réponse</summary>

**Terraform**, **CloudFormation**, **AWS CDK**.
</details>

5. Trois déclencheurs de guardrail Infracost ?
<details><summary>Réponse</summary>

Hausse en **montant**, hausse en **pourcentage**, franchissement d'un **seuil de coût mensuel total**.
</details>

6. Pourquoi garder la politique runtime si la CI contrôle déjà ?
<details><summary>Réponse</summary>

Tout ne passe pas par la CI (portail, console, scripts) : la politique runtime est le **filet**.
</details>

7. Warn ou fail pour un tag manquant sur une règle stable ?
<details><summary>Réponse</summary>

**Fail** : violation claire, corrigée en une minute.
</details>

8. Pourquoi analyser le plan Terraform plutôt que le code ?
<details><summary>Réponse</summary>

Le plan **résout** variables, modules et valeurs par défaut : il montre ce qui sera vraiment créé.
</details>

9. PR à +960 €/mois avec des seuils 500 / 2 000 € : quel traitement ?
<details><summary>Réponse</summary>

**Warn** avec notification de l'owner, pas de gate.
</details>

10. Le hook CloudFormation des tag policies a quels modes ?
<details><summary>Réponse</summary>

**WARN** (déploiement autorisé avec avertissement) et **FAIL** (déploiement bloqué).
</details>

## Sources
- https://www.finops.org/framework/capabilities/automation-tools-services/ — Shift-Left FinOps, Walk = coût en CI/CD avec delta dans la PR
- https://www.finops.org/framework/capabilities/governance-policy-risk/ — politique dans le pipeline avant merge ou déploiement
- https://www.infracost.io/docs/ — IaC supportés, analyse locale, commentaire de PR, intégrations CI
- https://www.infracost.io/docs/features/cli_commands/ — commandes `scan`, `policies`, `guardrails`, `price`
- https://www.infracost.io/docs/infracost_cloud/guardrails/ — déclencheurs, actions, blocage, coût évité
- https://github.com/bridgecrewio/checkov-action — `soft_fail`, `framework`, `skip_check`
- https://www.conftest.dev/ — deny / warn
- https://developer.hashicorp.com/sentinel/docs/concepts/enforcement-levels — niveaux Sentinel
- https://docs.aws.amazon.com/organizations/latest/userguide/enforce-required-tag-keys-iac.html — hook WARN/FAIL, Terraform, Pulumi
- https://learn.microsoft.com/en-us/azure/governance/policy/how-to/get-compliance-data — action GitHub de scan de conformité
- https://www.openpolicyagent.org/docs/terraform — plan JSON
