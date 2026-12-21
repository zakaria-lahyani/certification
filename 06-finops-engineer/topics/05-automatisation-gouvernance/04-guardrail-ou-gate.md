# Guardrail ou gate — FinOps Certified Engineer
> Fiche détaillée du sujet « Guardrail ou gate » de la mind map de [05 — Automatisation et gouvernance](../05-automatisation-gouvernance.md). Domaine officiel : **Automation** (thème officiel du cours ; liens avec *The Iron Triangle* ; capability *Governance, Policy & Risk* du domaine *Manage the FinOps Practice*).

## L'essentiel en 5 lignes
- **Guardrail** : contrôle **automatique** intégré au chemin (*paved road*) qui guide, corrige ou **bloque** sans qu'un humain ait à juger ; le Framework les définit comme *« formal processes, architectural controls, and structural constraints »* qui tracent des **chemins obligatoires** (workflows d'approbation, contrôles d'accès, **blocage automatique**).
- **Gate** : **point de passage** qui exige une **décision explicite** (approbation humaine, comité, seuil) avant de continuer ; il ajoute de la **latence**.
- Choix : décision **fréquente, faible valeur, réversible, règle binaire, petit rayon d'impact** → guardrail ; décision **rare, gros montant, irréversible, contextuelle, prod multi-équipes** → gate.
- Lien *The Iron Triangle* (coût, vitesse, qualité) : trop de gates = contrôle du coût au prix de la **vitesse** ; les guardrails automatisés réduisent ce compromis.
- Toute règle bloquante a besoin d'un **chemin d'exception tracé** (demandeur, approbateur, motif, **date d'expiration**, revue) ; sinon on pousse au contournement, mesuré par *Guardrail Effectiveness*.

## Vocabulaire du Framework
| Mécanisme | Nature | Quand (Framework) |
|---|---|---|
| **Guidelines** | Bonnes pratiques **recommandées**, non obligatoires (*advisory*) | Quand la bonne approche **dépend du contexte** |
| **Guardrails** | Chemins **obligatoires** : processus formels, contrôles d'architecture, contraintes structurelles | Pour **retirer les options non conformes** et réduire le jugement sur les décisions à faible valeur |
| **Automation** | Conformité **encodée** dans les systèmes (policy as code, détection, alerte, remédiation, rapport) | Sa part **croît avec la maturité** |

- Nuance : dans le Framework, un *workflow d'approbation* peut être un guardrail (chemin obligatoire). Dans la pratique d'ingénierie et à l'examen, on oppose **guardrail automatique** (pas de jugement humain à chaque occurrence) et **gate** (jugement humain explicite). Les deux sont obligatoires ; seul le gate attend quelqu'un.
- Un guardrail peut **bloquer**, pas seulement alerter (définition du cours).

## Guardrail automatique
### Caractéristiques
- **Intégré au chemin** : le développeur le rencontre sans le chercher (module IaC, politique cloud, template).
- **Instantané** : réponse en secondes (refus de l'API, échec de CI, correction automatique).
- **Explicite** : message qui dit **quoi corriger** (`nonComplianceMessages` Azure, message Rego).
- **Préfère corriger à bloquer** quand c'est possible (héritage de tag plutôt que refus).

### Exemples par type
| Type | Exemple | Effet |
|---|---|---|
| **Correctif** | `modify` hérite `cost-center` du RG | Aucun blocage, ressource conforme |
| **Préventif** | `deny` sur une région interdite, SCP sur les types GPU en sandbox | Refus immédiat |
| **Par défaut** | Module Terraform avec auto-shutdown, tags par défaut, compute policy Databricks avec `autotermination_minutes` fixé | Le bon choix est le plus facile |
| **Plafond** | Quotas de débit à la passerelle IA, `dbus_per_hour` maximal | Limite automatique de l'emballement |
| **Détectif** | `audit`, AWS Config, Custodian en rapport | Visibilité, pas de blocage |

### Le *paved road*
- L'équipe plateforme fournit des **chemins pavés** (modules, templates, catalogues de services) déjà conformes : la conformité devient le chemin **le plus court**.
- Les politiques bloquantes servent de **bordure** pour ce qui sort du chemin.

## Gate approbation humaine
### Caractéristiques
- Une personne ou une instance **décide** : owner budgétaire, Finance, comité d'architecture, Procurement.
- **Latence** : minutes à semaines selon l'instance.
- Justifié quand l'erreur coûte cher ou ne se rattrape pas.

### Exemples
| Gate | Déclencheur | Approbateur |
|---|---|---|
| Achat de réservation ou savings plan | Recommandation d'achat | Finance + owner de la charge |
| Delta de coût élevé dans une PR | Seuil (ex. > 2 000 $/mois ou > 25 %) | Owner budgétaire |
| Nouveau service coûteux en prod | Hors catalogue approuvé | Revue d'architecture |
| Action de budget sensible | Seuil de budget atteint | Approbation dans AWS Budgets (*requires approval*) |
| Dérogation à une règle bloquante | Demande d'exception | Propriétaire de la politique |

### Outils qui implémentent un gate
| Outil | Mécanisme |
|---|---|
| **Infracost** guardrails | Sur seuil (coût mensuel ajouté, pourcentage, total), un check en échec **bloque le merge** jusqu'à revue, si le check est requis dans le dépôt (GitHub, Azure Repos, GitLab, Bitbucket) |
| **Sentinel** *soft-mandatory* | La politique doit passer **sauf override** par une personne autorisée |
| **AWS Budgets actions** | Mode *requires approval* : l'action attend un *Run action* |
| GitHub *environments* avec *required reviewers* | Le déploiement attend l'approbation (pratique courante) |
| Revue de PR obligatoire (CODEOWNERS) | Un owner FinOps doit approuver certains fichiers (pratique courante) |

### Gate ciblé plutôt que gate systématique
- Mauvais : comité qui approuve **chaque** déploiement sandbox.
- Bon : **seuil** au-dessus duquel une approbation est requise, guardrails automatiques en dessous.
- Exemple chiffré : 400 PR d'infrastructure par mois ; 95 % ajoutent moins de 200 €/mois. Gate au-delà de 2 000 €/mois → environ 5 PR/mois à approuver au lieu de 400. La vitesse est préservée, l'humain se concentre sur les décisions qui comptent.

## Exceptions tracées
### Pourquoi
- Une règle sans exception **légitime** pousse au contournement (compte hors organisation, ressource créée hors IaC).
- Une exception non tracée devient permanente et vide la règle de son sens.
- Les exceptions sont une **donnée** : leur volume et leur tendance mesurent la qualité de la règle (*Guardrail Effectiveness* : *« Volume and trend of policy exceptions, overrides, and non-compliant provisioning events »*). En Run, elles **alimentent l'évolution des standards**.

### Contenu minimal d'une exception
| Champ | Exemple |
|---|---|
| Demandeur et approbateur | `requestedBy: équipe data`, `approvedBy: FinOps lead` |
| Motif | Test de charge GPU validé |
| Périmètre | Une ressource, un RG, pas une souscription entière |
| **Expiration** | 30 jours |
| Référence | Numéro de ticket |
| Revue | Revue mensuelle des exceptions actives |

### Azure : exemption plutôt qu'exclusion
```json
{
  "properties": {
    "policyAssignmentId": "/providers/Microsoft.Management/managementGroups/mg-corp/providers/Microsoft.Authorization/policyAssignments/allowed-vm-skus",
    "exemptionCategory": "Waiver",
    "expiresOn": "2027-02-28T23:59:00.0000000Z",
    "displayName": "Test de charge GPU équipe data",
    "metadata": {
      "requestedBy": "data-platform",
      "approvedBy": "finops-lead",
      "ticketRef": "FIN-1234"
    }
  }
}
```
| | **Exemption** | **Exclusion** (`notScopes`) |
|---|---|---|
| Visibilité | Ressource comptée, statut **Exempt** (sous-état = conformité sans l'exemption) | Ressource **hors évaluation** |
| Catégories | **Waiver** (non-conformité acceptée temporairement), **Mitigated** (intention atteinte autrement) | — |
| Expiration | `expiresOn` : l'exemption n'est **plus honorée** à la date (objet conservé pour l'historique) | Aucune |
| Droits | `Microsoft.Authorization/policyExemptions/write` **et** `exempt/Action` sur l'assignation (Resource Policy Contributor, Security Admin) | Droit de modifier l'assignation |
| Usage FinOps | Dérogation tracée et datée | Périmètre structurellement hors règle |

- Exemption **par identité** possible (`userPrincipalId`, `groupPrincipalId` dans `resourceSelectors`) : un groupe autorisé peut déployer un SKU interdit aux autres.
- Requête Resource Graph sur `policyresources` pour lister les ressources **Exempt** et leur sous-état : base du rapport mensuel.

### Ailleurs
- **AWS** : SCP avec condition sur un tag de principal ou un rôle d'exception (pratique courante) ; une budget action peut être **Reversed** puis **Reset**.
- **CI** : label de PR `finops-exception` + approbation d'un owner, journalisé (pratique courante) ; Sentinel *soft-mandatory* override ; Checkov `skip_check` justifié dans le code.
- **Hotfix** : chemin d'urgence **tracé** (approbation a posteriori sous 24 h) plutôt que désactivation de la règle.

## Cas complet : GPU interdits en sandbox
1. **Politique** : pas d'instances GPU dans les comptes ou souscriptions sandbox (risque d'emballement, aucun besoin courant).
2. **Guardrail préventif** : Azure *Allowed virtual machine size SKUs* (`deny`) au management group *Sandbox* ; AWS SCP `Deny` sur `ec2:RunInstances` avec condition sur `ec2:InstanceType` (familles GPU) attachée à l'OU *Sandbox* ; GCP contrainte custom sur `resource.machineType`.
3. **Message** : `nonComplianceMessages` qui indique le formulaire d'exception et l'alternative (compte projet avec budget).
4. **Exception** : demande avec motif, durée (30 jours max), approbation de l'owner budgétaire ; Azure : exemption **Waiver** avec `expiresOn` (éventuellement par groupe d'identités).
5. **Mise en route** : `DoNotEnforce` une semaine pour mesurer, puis `Default`.
6. **Mesure** : *Violations Prevented* (refus), *Guardrail Effectiveness* (exceptions par mois), *Service Impact* (blocages contestés).

| Mois | Refus | Exceptions accordées | Lecture |
|---|---|---|---|
| 1 | 14 | 2 | Règle utile, exceptions rares |
| 2 | 6 | 2 | Les équipes ont intégré la règle |
| 3 | 5 | 9 | Hausse des exceptions : un vrai besoin GPU émerge → créer un **chemin pavé** (compte projet GPU avec budget et quotas) plutôt que multiplier les dérogations |

## Concevoir un bon guardrail
- [ ] Règle **binaire** et documentée, rattachée à une politique et à un propriétaire.
- [ ] **Corriger** plutôt que bloquer quand c'est possible (héritage, valeurs par défaut).
- [ ] Message d'erreur qui dit **comment** se mettre en conformité.
- [ ] Mise en route en **audit / warn**, puis blocage.
- [ ] **Chemin d'exception** tracé, daté, revu.
- [ ] Appliqué au **plus haut scope** pertinent, et au **runtime** en plus de la CI.
- [ ] KPIs suivis : *False Positive Rate*, *Service Impact*, *Guardrail Effectiveness*.

### Signes d'un gate mal placé
- File d'attente d'approbations qui retarde les déploiements de plusieurs jours.
- Approbations accordées à presque 100 % sans commentaire : le gate n'apporte pas d'information.
- Contournements : ressources créées hors du processus, comptes hors organisation.
- Réponse : remplacer par un guardrail automatique sous un **seuil**, garder le gate au-dessus.

## Tableaux de comparaison / de décision
| Critère | Plutôt guardrail | Plutôt gate |
|---|---|---|
| Fréquence de la décision | Élevée, répétitive | Rare |
| Valeur / montant | Faible | Élevé (engagement 3 ans, gros delta) |
| Réversibilité | Réversible | Irréversible |
| Règle | Claire, binaire | Dépend du contexte |
| Rayon d'impact | Limité (sandbox, dev) | Prod, multi-équipes |
| Exemple | Tag hérité, région interdite, auto-shutdown dev | Achat de réservation, nouveau service coûteux en prod |

| Situation | Contrôle |
|---|---|
| Empêcher les GPU en sandbox sans ralentir | **Guardrail** (`deny` / SCP) + exception tracée |
| PR qui ajoute 15 000 €/mois | **Gate** (approbation owner budgétaire) |
| PR qui ajoute 40 €/mois | Information dans la PR, pas de gate |
| Tag `cost-center` manquant sur une ressource d'un RG tagué | **Guardrail correctif** (`modify`) |
| Achat d'un savings plan 3 ans | **Gate** (Finance) |
| Une équipe a besoin d'un SKU interdit pour 3 semaines | **Exemption** Waiver avec `expiresOn` |

| Effet sur l'Iron Triangle | Coût | Vitesse | Qualité |
|---|---|---|---|
| Gate systématique | Contrôlé | **Dégradée** | Inchangée ou meilleure |
| Aucun contrôle | **Dérive** | Maximale | Risque |
| Guardrails automatiques + gates ciblés | Contrôlé | Préservée | Préservée |

Détail de l'arbitrage coût, vitesse, qualité : [01-iron-triangle](../02-optimisation-usage/01-iron-triangle.md).

## Pièges d'examen
- Croire qu'un guardrail ne fait qu'**alerter** : il peut **bloquer**.
- Répondre « comité d'approbation » pour une décision fréquente et à faible valeur : c'est un gate mal placé, la vitesse s'effondre.
- Répondre « guardrail automatique » pour l'achat d'un engagement de 3 ans : décision rare, irréversible → gate.
- **Exemption permanente** généralisée : vide la règle ; une exception est **limitée, datée, revue**.
- Utiliser `notScopes` pour une dérogation temporaire : l'exclusion n'expire pas et rend la ressource invisible ; préférer une **exemption** avec `expiresOn`.
- Un `expiresOn` atteint ne **supprime** pas l'exemption : elle n'est plus honorée, l'objet reste.
- Supprimer la règle parce qu'elle bloque des déploiements légitimes : la corriger (cause, faux positifs), repasser en audit, garder un chemin d'exception.
- Sentinel *hard-mandatory* n'a **pas d'override** : le seul recours est de retirer la politique.

## Questions flash
1. Différence essentielle entre guardrail et gate ?
<details><summary>Réponse</summary>

Le guardrail s'applique **automatiquement** sans jugement humain à chaque occurrence ; le gate exige une **décision explicite** et ajoute de la latence.
</details>

2. Un guardrail peut-il bloquer ?
<details><summary>Réponse</summary>

**Oui** (blocage automatique d'un provisionnement non conforme).
</details>

3. Trois mécanismes de gouvernance du Framework ?
<details><summary>Réponse</summary>

**Guidelines** (recommandées), **guardrails** (obligatoires), **automation** (conformité encodée dans les systèmes).
</details>

4. Quel contrôle pour interdire les GPU en sandbox sans ralentir les développeurs ?
<details><summary>Réponse</summary>

Un **guardrail** automatique (deny / SCP) avec un processus d'exception tracé.
</details>

5. Catégories d'exemption Azure Policy ?
<details><summary>Réponse</summary>

**Waiver** (non-conformité acceptée temporairement) et **Mitigated** (intention atteinte autrement).
</details>

6. Que se passe-t-il à la date `expiresOn` d'une exemption ?
<details><summary>Réponse</summary>

Elle n'est **plus honorée** ; l'objet est conservé pour l'historique.
</details>

7. Quel KPI suit le volume et la tendance des exceptions et contournements ?
<details><summary>Réponse</summary>

***Guardrail Effectiveness***.
</details>

8. Comment un gate Infracost bloque-t-il un merge ?
<details><summary>Réponse</summary>

Au-delà d'un seuil, Infracost publie un **check en échec** ; il bloque si ce check est **requis** dans le dépôt, jusqu'à revue.
</details>

9. Effet de gates systématiques sur l'Iron Triangle ?
<details><summary>Réponse</summary>

Coût mieux contrôlé mais **vitesse dégradée** ; les guardrails automatiques limitent ce compromis.
</details>

10. Droits nécessaires pour créer une exemption Azure Policy ?
<details><summary>Réponse</summary>

`policyExemptions/write` sur le scope **et** `exempt/Action` sur l'assignation visée.
</details>

## Sources
- https://www.finops.org/framework/capabilities/policy-governance/ — guidelines, guardrails (*formal processes, architectural controls, structural constraints*), automation, KPI *Guardrail Effectiveness*
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/exemption-structure — Waiver / Mitigated, expiresOn, exemption par identité, droits, compliance substate
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/assignment-structure — notScopes, nonComplianceMessages
- https://www.infracost.io/docs/infracost_cloud/guardrails/ — seuils, notification, commentaire, blocage avec approbation
- https://developer.hashicorp.com/sentinel/docs/concepts/enforcement-levels — override soft-mandatory, hard-mandatory
- https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-action-review.html — approbation, Reversed, Reset
