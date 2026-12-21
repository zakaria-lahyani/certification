# Gouvernance : Azure Policy, locks, tags, management groups — AZ-104

> Fiche détaillée du sujet « Gouvernance » de la mind map de [01 — Identités et gouvernance](../01-identites-gouvernance.md). Domaine officiel : **Manage Azure identities and governance (20–25 %)**, sous-groupe *Manage Azure subscriptions and governance* : *Implement and manage Azure Policy*, *Configure resource locks*, *Apply and manage tags on resources*, *Manage resource groups*, *Manage subscriptions*, *Configure management groups*. Guide d'étude vérifié le 2026-12-21 (compétences au 17 avril 2026). Les coûts sont dans [Coûts](04-couts.md).

## L'essentiel en 5 lignes

- Gouverner, c'est trois outils : **Policy** dit quelles configurations sont permises, le **lock** empêche de toucher, le **tag** étiquette ; RBAC reste « qui ».
- Policy : `deny` bloque le nouveau ; `modify` et `deployIfNotExists` corrigent l'existant par **remediation task** ; plusieurs affectations se cumulent, la plus restrictive gagne.
- Locks `CanNotDelete` ou `ReadOnly` sur abonnement, RG ou ressource, valables pour tous, Owner compris ; `ReadOnly` bloque aussi les **POST** (`listKeys`, start de VM).
- Tags : **50** max, **non hérités**, jamais sur un MG ; déplacer une ressource change son **ID**, jamais sa **région**, et perd ses attributions.
- Abonnement : frontière de facturation et de quotas, lié à **un** tenant ; en changer efface le RBAC, casse identités managées et Key Vault.

## Azure Policy

### Vocabulaire et fonctionnement

- *Definition* (règle `if`/`then` + effet) → *Initiative* (*policy set*, groupe de définitions) → *Assignment* (portée + paramètres + exclusions) → évaluation de conformité → *Remediation task*.
- Policy est un système de **deny explicite** : plusieurs affectations sont évaluées indépendamment, le résultat est **cumulatif et le plus restrictif**. Pour autoriser plus bas ce qu'un parent interdit, il faut **exclure** la sous-portée.
- Sur une affectation au MG, seules les ressources sous les abonnements et RG sont évaluées. Les ressources `Microsoft.Resources` sont exemptées, sauf abonnements et RG.
- Recommandations Microsoft : commencer par `audit`/`auditIfNotExists` ; placer les **définitions** haut (MG ou abonnement) et les **affectations** au niveau utile ; utiliser des **initiatives**, même pour une seule policy.

```json
{
  "mode": "Indexed",
  "parameters": { "tagName": { "type": "String" } },
  "policyRule": {
    "if": { "field": "[concat('tags[', parameters('tagName'), ']')]", "exists": "false" },
    "then": { "effect": "deny" }
  }
}
```

Lecture : *si le tag `tagName` n'existe pas sur la ressource, refuser*. `mode: Indexed` = ressources qui ont des tags et une location ; `All` inclut aussi les RG et abonnements.

### Les effets et leur ordre d'évaluation

| Effet | Comportement | Ressources existantes |
|---|---|---|
| `deny` | Bloque la création ou mise à jour non conforme (`RequestDisallowedByPolicy`) | Marquées non conformes, **pas** modifiées |
| `audit` | Laisse passer, écrit un warning dans l'Activity log | Non conformes |
| `append` | Ajoute des champs à la requête (ex. règle IP, tag) | Pas de remédiation |
| `modify` | Ajoute, remplace, supprime des propriétés ou **tags** (`add`, `addOrReplace`, `remove`) | **Remediation task** |
| `auditIfNotExists` | Audite si une ressource **liée** manque (extension, diagnostic setting) | Non conformes |
| `deployIfNotExists` | Déploie un template si la ressource liée manque | **Remediation task** |
| `denyAction` / `auditAction` | Bloque / audite une **action** (ex. DELETE) | — |
| `disabled` | Désactive la règle (utile en paramètre) | — |
| `manual` | Attestation manuelle | — |
| `addToNetworkGroup`, `mutate` | Virtual Network Manager, AKS | — |

Soit **12 effets**. Ordre d'évaluation (mode Resource Manager) : `disabled` → `append` et `modify` → `deny` → `audit` → `manual` → `auditIfNotExists` → `denyAction` ; puis, **après** la réponse OK du resource provider : `auditIfNotExists` et `deployIfNotExists`.
- `modify` passe avant `deny` : il peut rendre une requête conforme et éviter le refus.
- Un PATCH qui ne modifie que des tags n'est évalué que par les policies qui inspectent des tags.
- Effets interchangeables dans un paramètre : `audit`/`deny`/`modify` ou `append` ; `auditIfNotExists`/`deployIfNotExists` ; `disabled` avec tous ; `manual` avec aucun autre.

Built-ins à connaître : *Allowed locations*, *Allowed virtual machine size SKUs*, *Allowed storage account SKUs*, *Allowed resource types*, *Not allowed resource types*.

### Remédiation : modify et deployIfNotExists

- Seuls `modify` et `deployIfNotExists` se remédient. L'affectation porte **une** managed identity (system- ou user-assigned) qui reçoit les rôles listés dans `roleDefinitionIds` de la définition.
- Le **portail** attribue ces rôles automatiquement ; CLI, PowerShell et SDK **non** (sauf `--role` + `--identity-scope` en CLI). Si `roleDefinitionIds` change ensuite, les droits sont à ajouter à la main.
- Une identité **system-assigned** exige une `location` (pas `global`, non modifiable).
- La remediation task utilise l'identité de l'affectation pour déployer ; l'évaluation, elle, se fait avec l'identité de l'appelant.
- Création : page *Remediation*, depuis la conformité d'une policy, ou pendant l'affectation (case *Create a remediation task* ; pour un MG, après la première évaluation).
- Options : `ResourceCount` (défaut 500, max **50 000**), `ParallelDeploymentCount` (1 à 30, défaut 10), `FailureThreshold` (défaut 100 %).

```bash
DEF=ea3f2387-9b95-492a-a190-fcdc54f7b070     # Inherit a tag from the resource group if missing
az policy assignment create --name inherit-env --policy $DEF --scope $RG_ID \
  --params '{"tagName":{"value":"env"}}' \
  --mi-system-assigned --location westeurope --identity-scope $RG_ID --role Contributor
az policy remediation create --name rem-env --policy-assignment inherit-env -g rg-app
az policy remediation show --name rem-env -g rg-app --query provisioningState
```

```powershell
$def = Get-AzPolicyDefinition -Name "ea3f2387-9b95-492a-a190-fcdc54f7b070"
New-AzPolicyAssignment -Name inherit-env -PolicyDefinition $def -Scope $rgId `
  -PolicyParameterObject @{tagName="env"} -IdentityType SystemAssigned -Location westeurope
Start-AzPolicyRemediation -Name rem-env -PolicyAssignmentId "<assignmentId>" -ResourceGroupName rg-app
```

Built-ins de tags (GUID utiles en lab) :

| Built-in | Effet | Remarque |
|---|---|---|
| Require a tag on resources (`871b6d14…`) | deny | Ne s'applique pas aux RG |
| Require a tag on resource groups (`96670d01…`) | deny | |
| Require a tag and its value on resources (`1e30110a…`) / on RG (`8ce3da23…`) | deny | |
| Add a tag to resources / RG / subscriptions | modify | N'écrase pas une valeur existante |
| Add or replace a tag on resources / RG / subscriptions | modify | Remplace la valeur |
| Inherit a tag from the resource group if missing (`ea3f2387…`) | modify | Seulement si absent |
| Inherit a tag from the resource group (`cd3aa116…`) | modify | `addOrReplace` |
| Inherit a tag from the subscription (if missing) (`b27a0cbd…`, `40df99da…`) | modify | |
| Append a tag and its value from the resource group | append | Pas de remédiation |

### Exclusion ou exemption ?

| | Exclusion (`notScopes`) | Exemption |
|---|---|---|
| Où | Propriété de l'affectation | Objet séparé (`Microsoft.Authorization/policyExemptions`) |
| Effet | Sous-portée **non évaluée** | Ressource évaluée, état **Exempt** |
| Traçabilité | Aucune justification | Catégorie **Waiver** (non-conformité acceptée) ou **Mitigated** (exigence couverte autrement), description, `expiresOn` |
| Granularité | Portée entière | Une affectation, ou une seule policy d'une initiative (`policyDefinitionReferenceIds`), `resourceSelectors` |
| Droits | Écriture sur l'affectation | `policyExemptions/write` + `Microsoft.Authorization/policyAssignments/exempt/action` (Resource Policy Contributor, Security Admin) |

- Une exemption expirée reste en place mais n'est plus honorée. Le mode `assignmentScopeValidation = DoNotValidate` (préversion) permet d'exempter une portée hors de l'affectation (ex. ressource déplacée).

### Propriétés d'une affectation et limites

- `enforcementMode` : `Default` (appliqué), `DoNotEnforce` (évalué, rien de bloqué, pas d'entrée dans l'Activity log, remédiation `deployIfNotExists` toujours possible), `Enroll`.
- `nonComplianceMessages` : message affiché lors d'un refus (modes Resource Manager seulement).
- `resourceSelectors` (10 max) : déploiement progressif par `resourceLocation`, `resourceType`, `resourceWithoutLocation` ; `overrides` (10 max) : changer l'effet ou la version de définition sans toucher à la définition.
- `definitionVersion` (ex. `1.*.*`), `displayName` (128 caractères), `description` (512).
- Limites : 500 définitions et 200 initiatives par portée, 2 500 initiatives par tenant, 200 affectations par portée, 1 000 exemptions par portée, 400 `notScopes` par affectation, 1 000 policies par initiative, 20 paramètres par définition.
- Rôles : **Resource Policy Contributor** pour tout gérer ; Owner tout ; Contributor et Reader en lecture (Contributor peut lancer une remédiation) ; donner des droits à la managed identity demande Owner ou UAA.

### Quand l'évaluation a lieu

| Déclencheur | Délai |
|---|---|
| Nouvelle affectation ou mise à jour | ≈ 5 min pour s'appliquer, puis évaluation |
| Création ou mise à jour d'une ressource | Résultat ≈ 15 min |
| Abonnement créé ou déplacé dans un MG | ≈ 30 min |
| Exemption créée ou modifiée | Réévaluation de la portée |
| Cycle standard | Toutes les **24 h** |
| Scan à la demande | `az policy state trigger-scan`, `Start-AzPolicyComplianceScan` |

```bash
az policy definition list --query "[?displayName=='Allowed locations'].name" -o tsv
az policy assignment create --name allowed-loc --policy <def-name-or-id> \
  --scope /subscriptions/<sub-id> --params '{"listOfAllowedLocations":{"value":["westeurope"]}}' \
  --enforcement-mode DoNotEnforce
az policy assignment update --name allowed-loc --not-scopes /subscriptions/<sub-id>/resourceGroups/rg-sandbox
az policy exemption create --name exm-legacy --policy-assignment <assignmentId> \
  --exemption-category Waiver --expires-on 2027-06-30T00:00:00Z -g rg-legacy
az policy state trigger-scan --resource-group rg-app
az policy state list --resource-group rg-app --filter "complianceState eq 'NonCompliant'"
az policy state summarize --resource-group rg-app
```

```powershell
Start-AzPolicyComplianceScan -ResourceGroupName rg-app -AsJob
Get-AzPolicyState -ResourceGroupName rg-app -Filter "ComplianceState eq 'NonCompliant'"
```

## Verrous (locks)

### Les deux niveaux et leurs règles

| Verrou (CLI / portail) | Lire | Modifier | Supprimer |
|---|---|---|---|
| `CanNotDelete` / *Delete* | Oui | Oui | **Non** |
| `ReadOnly` / *Read-only* | Oui | **Non** | **Non** |

- Portées : **abonnement, RG, ressource**. Pas de lock sur un management group.
- Hérités par toutes les ressources enfants, y compris celles ajoutées plus tard et les extension resources ; si plusieurs s'appliquent, le **plus restrictif** gagne. Ils s'imposent à **tout le monde**, Owner compris : il faut supprimer le lock avant l'opération.
- Un `CanNotDelete` sur **une** ressource bloque la suppression de **tout son RG** (pas de suppression partielle). Il n'empêche pas la **résiliation** de l'abonnement.
- `CanNotDelete` sur un RG ou une ressource : empêche aussi la suppression des **attributions RBAC** et, sur un RG, le nettoyage automatique de l'historique des déploiements (blocage à **800** déploiements).
- Azure Backup : un `CanNotDelete` sur le RG des points de restauration fait échouer les sauvegardes (limite de 18 points).
- Droits : `Microsoft.Authorization/locks/*` (ou `Microsoft.Authorization/*`) → **Owner** ou **User Access Administrator**, pas Contributor.
- Managed applications (ex. Azure Databricks) : le RG d'infrastructure est verrouillé par le service ; on supprime le service, pas le lock.

### Effets de bord de ReadOnly

ReadOnly équivaut à donner le rôle Reader à tout le monde sur le plan de contrôle (`management.azure.com`). Les opérations de **données** restent possibles.

| Cible en ReadOnly | Ce qui casse |
|---|---|
| Compte de stockage | `listKeys`, création de conteneur **via ARM**, attributions RBAC sur le compte ou ses conteneurs ; *File Shares – Delete* (contrôle) échoue, *Delete Share* (données) réussit |
| RG | Scale d'un App Service plan, **start/restart** de VM, **déplacement** de ressources vers ou hors du RG, runbooks Automation |
| NSG | Création d'un flow log |
| Abonnement | **Azure Advisor** ne produit plus de recommandations |
| Application Gateway / AKS | Pas de backend health / vue des ressources limitée |
| Log Analytics | UEBA bloqué (et `CanNotDelete` n'empêche pas une purge) |

```bash
az lock create --name no-delete --lock-type CanNotDelete --resource-group rg-prod
az lock create --name ro --lock-type ReadOnly -g rg-prod --resource-name st01 \
  --resource-type Microsoft.Storage/storageAccounts
az lock list -g rg-prod -o table
az lock delete --ids <lockId>
```

```powershell
New-AzResourceLock -LockName no-delete -LockLevel CanNotDelete -ResourceGroupName rg-prod -Force
Get-AzResourceLock -ResourceGroupName rg-prod
Remove-AzResourceLock -LockId <lockId> -Force
```

```bicep
resource rgLock 'Microsoft.Authorization/locks@2016-09-01' = {
  name: 'no-delete'
  properties: {
    level: 'CanNotDelete'
    notes: 'Production'
  }
}
```

(Pour une ressource précise, ajouter `scope: <ressource>` à la déclaration du lock.)

## Tags

### Limites, caractères et droits

- Paires nom/valeur sur **ressources, RG et abonnements** ; pas sur les management groups ni les Cloud Services classiques.
- **50** paires max par entité (au-delà : regrouper plusieurs valeurs dans une chaîne JSON). Nom **512** caractères, valeur **256** ; compte de stockage : nom **128**.
- Certaines ressources n'acceptent que **15** tags : Automation, CDN, zones DNS publiques et privées (et enregistrements A), recherches enregistrées Log Analytics.
- Caractères interdits dans le nom : `<` `>` `%` `&` `\` `?` `/`. Nom **insensible** à la casse, valeur **sensible** à la casse. Stockés **en clair** : rien de sensible.
- Droits : écriture sur la ressource (Contributor, VM Contributor pour une VM) **ou** `Microsoft.Resources/tags/write` via **Tag Contributor**, sans accès à la ressource. Tag Contributor ne peut pas taguer ressources et RG **depuis le portail** (il le fait via PowerShell, CLI ou REST) mais peut taguer un abonnement dans le portail.
- Les tags apparaissent dans les données de coût (colonne *Tags*, *Group by* tag dans Cost analysis) ; le tag `cm-resource-parent` regroupe les coûts de ressources enfants (voir [Coûts](04-couts.md)).

```bash
az tag update --resource-id <id> --operation Merge --tags env=prod     # Merge | Replace | Delete
az group update -n rg-app --tags env=prod costCenter=CC42              # remplace les tags du RG
az resource tag --ids <id> --tags env=prod -i                          # -i : incrémental
az tag list --resource-id /subscriptions/<sub-id>
```

```powershell
Update-AzTag -ResourceId $id -Tag @{env="prod"} -Operation Merge
New-AzTag -ResourceId $id -Tag @{env="prod"; costCenter="CC42"}      # remplace tout
Get-AzTag -ResourceId $id
```

### Propager un tag : rien n'est hérité par défaut

- Un tag sur un RG ou un abonnement **ne descend pas** sur les ressources. Pour propager : Policy *Inherit a tag from the resource group (if missing)* ou *from the subscription* (modify) + **remediation task** pour l'existant.
- Pour imposer un tag : *Require a tag on resources* (deny), qui ne regarde pas le tag du RG.

## Groupes de ressources et déplacements

### Groupes de ressources

- Une ressource appartient à **un seul** RG ; le RG a une région (stockage de ses métadonnées), ses ressources peuvent être dans d'autres régions.
- Supprimer un RG supprime tout son contenu. Un RG ne se **renomme** pas et ne change **pas d'abonnement** : on déplace ses ressources ; ses tags, rôles et policies ne suivent pas.

```bash
az group create -n rg-app -l westeurope --tags env=dev
az group delete -n rg-app --yes --no-wait
az group exists -n rg-app
```

### Déplacer des ressources

- Abonnements source et cible **actifs**, dans le **même tenant** ; provider **enregistré** dans l'abonnement cible (`az provider register --namespace Microsoft.Compute`) ; quotas suffisants.
- Droits : `Microsoft.Resources/subscriptions/resourceGroups/moveResources/action` sur le RG source et `Microsoft.Resources/subscriptions/resourceGroups/write` sur le RG cible.
- RG source et cible **verrouillés** pendant l'opération (jusqu'à **4 h**) : pas de création, modification ni suppression ; les ressources continuent de tourner.
- Seules les ressources **parentes** se déplacent (les enfants suivent). En inter-abonnements, les dépendances (VM + disques + NIC…) doivent être dans le même RG et partir **ensemble**.
- **L'ID change** (scripts, alertes, tableaux de bord à mettre à jour) ; la **région ne change pas** (changer de région = **Azure Resource Mover**). Les **attributions de rôle** de la ressource deviennent orphelines.
- Bloquants : lock `ReadOnly` sur le RG source ou cible, policy `deny` dans la cible (`RequestDisallowedByPolicy`), dépendance manquante (`MissingMoveDependentResources`), ressource pas en état *Succeeded*, type non supporté, plus de 800 ressources.

```bash
az resource invoke-action --action validateMoveResources \
  --ids "/subscriptions/<sub-id>/resourceGroups/rg1" \
  --request-body '{"resources":["<id1>","<id2>"],"targetResourceGroup":"/subscriptions/<sub2>/resourceGroups/rg5"}'
az resource move --destination-group rg5 --ids <id1> <id2> --destination-subscription-id <sub2>
```

```powershell
Move-AzResource -DestinationResourceGroupName rg5 -DestinationSubscriptionId <sub2> -ResourceId $id1, $id2
```

Le déplacement de VM (disques, NIC, IP publiques) est détaillé côté compute dans [Machines virtuelles](../03-compute/02-vm.md).

## Gérer les abonnements

### Abonnement, tenant et hiérarchie

- Un abonnement fait confiance à **un seul** tenant Entra (un tenant peut porter plusieurs abonnements) ; c'est une frontière de facturation, de quotas et d'accès.
- Un nouvel abonnement atterrit sous le *Tenant Root Group* ou sous le MG par défaut configuré (voir [Management groups](#management-groups)).
- Trois opérations distinctes, à ne pas confondre :

| Opération | Où | Change le tenant ? | Change qui paie ? | Attributions RBAC |
|---|---|---|---|---|
| Placer l'abonnement sous un autre **management group** | *Management groups*, `az account management-group subscription add` | Non | Non | Conservées ; héritage du nouveau MG parent |
| **Changer de tenant** | *Subscriptions* > abonnement > **Change directory** | Oui | Non | **Supprimées définitivement** |
| **Transférer la facturation** | *Subscriptions* > abonnement > **Transfer billing ownership** | Seulement si *Move subscription tenant* est coché | Oui | Conservées si le tenant ne change pas |

### Changer de tenant (*Change directory*)

- Prérequis : rôle **Owner** sur l'abonnement, attribué **directement** (ni via un groupe, ni via PIM, sans condition), et un compte présent dans **les deux** annuaires.
- Impossible pour les abonnements **CSP**, Microsoft Internal et Azure for Students Starter.
- Depuis le **1er mai 2026**, les *subscription policies* bloquent par défaut les abonnements qui **sortent** du tenant et ceux qui y **entrent** (*Allow no users*). Seul un **Global Administrator** (attribution directe, accès élevé) peut passer un sens à *Allow all users* ou ajouter des *exempted users* (*Subscriptions* > *Manage Policies*).
- L'opération est **irréversible** pour le RBAC ; l'affichage complet dans le nouveau tenant peut prendre plusieurs heures. L'Owner ne devient pas Global Administrator du tenant cible.
- Changer de tenant ne change **pas** la propriété de facturation.

Ce qui se perd au changement de tenant :

| Élément | Effet | Que faire |
|---|---|---|
| Attributions de rôle | **Supprimées définitivement** | Les exporter avant (`az role assignment list --all --include-inherited`), puis les recréer |
| Rôles personnalisés | **Supprimés définitivement** | Les exporter en JSON, puis les recréer |
| Managed identity system-assigned | Cassée | La désactiver puis la réactiver ; recréer ses attributions |
| Managed identity user-assigned | Cassée | La supprimer, la recréer, la rattacher ; recréer ses attributions |
| Key Vault | Inaccessible | Changer son **tenant ID**, supprimer puis recréer les access policies |
| Azure Policy | Définitions custom, affectations, exemptions et conformité perdues | Exporter, réimporter, réaffecter |
| ACL ADLS Gen2 et Azure Files | Plus valables | Les recréer |
| Locks | À reposer | Les exporter avant (portail ou CLI) |
| Service Administrator, Co-Administrators | Perdent l'accès | Passer par RBAC |
| SQL ou MySQL avec authentification Entra, AKS, Azure Databricks, Entra Domain Services | **Non transférables** | Recréer, ou désactiver la fonction avant le transfert |

- Les clés d'accès (stockage, Service Bus), certificats de gestion et identifiants de VM **continuent de fonctionner** : les faire tourner si les anciens utilisateurs ne doivent plus accéder.
- Chiffrement par clé client (CMK) dans un Key Vault transféré : risque de situation irrécupérable ; changer de coffre ou désactiver la CMK avant.
- Alternative sans transfert : **Azure Lighthouse** délègue l'accès aux utilisateurs de l'autre tenant.

### Transférer la propriété de facturation

- *Transfer billing ownership* : seul l'**administrateur du compte de facturation** l'initie (en Enterprise Agreement, c'est l'enterprise administrator). Le destinataire accepte via l'e-mail reçu et choisit son moyen de paiement.
- Offres concernées : pay-as-you-go (MOSP), Visual Studio, Pay-as-you-go Dev/Test, Azure Plan créé en ligne.
- Une seule demande active à la fois, valable **15 jours**.
- Case **Move subscription tenant** cochée : l'abonnement change aussi de tenant (RBAC perdu, comme *Change directory*). Décochée : les attributions de rôle sont conservées.
- Les crédits mensuels (Visual Studio) ne suivent pas : l'abonnement consomme le crédit du compte destinataire.
- Transfert impossible vers un tenant Entra B2B ou Azure AD B2C.

### Quotas et demandes d'augmentation

- Un **quota** (anciennement *limit*) est le nombre d'une ressource autorisé par abonnement (et par région pour le compute). Chaque abonnement a une valeur par défaut.
- Demander une augmentation est **gratuit** (on paie l'usage, pas le quota) ; un quota ne **réserve pas** de capacité.
- vCPU standard : deux niveaux, **par abonnement et par région** : le **total régional** et le quota **par famille de VM** (ex. série D). Les deux doivent suffire.
- Augmenter une famille augmente le total régional du même montant ; augmenter le total d'une région ne change pas les autres régions. Les vCPU **Spot** ont leur propre quota.
- Où : *Quotas* > *Compute* > *My quotas* > **New Quota Request** (nouvelle limite ou pourcentage d'usage) ; *Subscriptions* > *Quotas + usage* ; lien *Request quota* à la création d'une VM (*Insufficient quota - family limit*).
- Rôle : **Contributor** (ou un rôle qui l'inclut). Réponse en général en quelques minutes ; refus ou quota **non ajustable** → **demande de support**.
- La page *Quotas* permet aussi de créer des **alertes d'usage** sur un quota.

```bash
az vm list-usage --location westeurope -o table      # usage et limite des vCPU par famille
```

## Management groups

- **10 000** MG par annuaire ; **6 niveaux** de profondeur sous la racine (sans compter la racine ni le niveau abonnement) ; **un seul parent** par MG ou abonnement.
- *Tenant Root Group* : ID = ID du tenant ; ne se déplace pas, ne se supprime pas ; **personne** n'y a accès par défaut (élévation du Global Administrator, voir [Azure RBAC](02-azure-rbac.md)).
- RBAC et Policy affectés à un MG s'héritent sur tous les abonnements en dessous, y compris ceux ajoutés plus tard. Budgets possibles à la portée MG. **Pas de locks ni de tags** sur un MG.
- La hiérarchie est mise en cache jusqu'à **30 min** dans ARM. Les opérations sont tracées dans l'Activity log du MG.

| Rôle sur un MG | Créer | Renommer | Déplacer | Supprimer | Attribuer des accès | Affecter des policies | Lire |
|---|---|---|---|---|---|---|---|
| Owner | Oui | Oui | Oui | Oui | Oui | Oui | Oui |
| Contributor | Oui | Oui | Oui | Oui | Non | Non | Oui |
| Management Group Contributor | Oui | Oui | Oui | Oui | Non | Non | Oui |
| Reader / MG Reader | Non | Non | Non | Non | Non | Non | Oui |
| Resource Policy Contributor | Non | Non | Non | Non | Non | Oui | Non |
| User Access Administrator | Non | Non | Non | Non | Oui | Oui | Non |

- **Déplacer** un abonnement ou un MG : droits d'écriture MG et d'attribution de rôles sur l'**enfant** (ex. Owner), écriture sur le **parent cible** et sur le **parent actuel** (Owner, Contributor ou MG Contributor) ; exception : aucun droit requis si le parent est la racine. Si l'Owner de l'abonnement est hérité du MG actuel, on ne peut déplacer que vers un MG où l'on est aussi Owner.
- **Supprimer** un MG : il ne doit avoir **aucun enfant** (MG ou abonnement) ; droits d'écriture (Owner, Contributor, MG Contributor).
- **Réglages de hiérarchie** (rôle **Hierarchy Settings Administrator**, sur la racine) : MG par défaut pour les nouveaux abonnements ; *Require write permissions for creating new management groups*. Pas de cmdlet Az dédiée : API REST `settings/default`.

```bash
az account management-group create --name mg-finance --display-name "Finance" --parent mg-corp
az account management-group update --name mg-finance --parent mg-root2
az account management-group subscription add --name mg-finance --subscription <sub-id>
az account management-group show --name mg-finance -e -r
az account management-group delete --name mg-finance
```

```powershell
New-AzManagementGroup -GroupName mg-finance -DisplayName "Finance" -ParentId "/providers/Microsoft.Management/managementGroups/mg-corp"
New-AzManagementGroupSubscription -GroupName mg-finance -SubscriptionId <sub-id>
Update-AzManagementGroup -GroupName mg-finance -ParentId "/providers/Microsoft.Management/managementGroups/mg-root2"
Remove-AzManagementGroup -GroupName mg-finance
```

## Tableaux de comparaison / de décision

**Lock, RBAC ou Policy ?**

| Question posée | Outil |
|---|---|
| *Qui* peut créer ou modifier ? | RBAC |
| Empêcher **tout le monde** (Owner compris) de supprimer *cette* ressource | Lock `CanNotDelete` |
| Figer une configuration | Lock `ReadOnly` |
| *Quelles* configurations sont autorisées (région, SKU, tag) | Policy `deny` |
| Corriger automatiquement l'existant | Policy `modify` / `deployIfNotExists` + remediation |
| Interdire la suppression d'un type de ressource partout | Policy `denyAction` |
| Mesurer l'impact d'une règle avant de bloquer | Affectation en `DoNotEnforce` ou effet `audit` |

**Quel effet Policy ?**

| Besoin | Effet |
|---|---|
| Interdire une région ou une taille de VM | `deny` (*Allowed locations*, *Allowed virtual machine size SKUs*) |
| Mesurer sans bloquer | `audit` / `auditIfNotExists` |
| Ajouter un tag manquant, y compris sur l'existant | `modify` + remediation task |
| Déployer un agent ou un diagnostic setting manquant | `deployIfNotExists` + remediation task |
| Vérifier qu'une ressource liée existe | `auditIfNotExists` |

**Où placer la règle ?**

| Besoin | Portée |
|---|---|
| Lire tous les abonnements finance, y compris les futurs | Reader au **MG** finance |
| Interdire une région pour toute l'entreprise sauf un bac à sable | Policy au MG racine de l'entreprise + `notScopes` sur le bac à sable |
| Protéger un seul compte de stockage de la suppression | Lock sur la ressource |
| Imposer un tag sur un projet | Policy à la portée du RG ou de l'abonnement |

**Abonnement : quelle opération ?**

| Besoin | Opération |
|---|---|
| Appliquer les règles d'un autre département à l'abonnement | Le déplacer sous un autre management group |
| Rattacher l'abonnement à l'annuaire d'une société rachetée | *Change directory* (préparer la recréation du RBAC) |
| Faire payer l'abonnement par un autre compte | *Transfer billing ownership* |
| Déployer plus de vCPU que la limite | Demande d'augmentation de quota (*Quotas*) |

## Pièges d'examen

- Croire qu'une Policy `deny` corrige l'existant, ou oublier la **remediation task** après `modify`/`deployIfNotExists`.
- Confondre `audit` (propriétés de la ressource) et `auditIfNotExists` (ressource **liée** manquante).
- Choisir une exemption quand il faut sortir toute une sous-portée sans justification (exclusion), ou l'inverse quand on demande une dérogation tracée et datée.
- Croire qu'un lock `ReadOnly` sur un compte de stockage bloque l'écriture de blobs : il bloque le plan de contrôle, dont `listKeys`.
- Demander à un **Contributor** de poser un lock : il faut Owner ou User Access Administrator.
- Vouloir poser un lock ou un tag sur un **management group** : impossible.
- Croire qu'un tag de RG se propage aux ressources : non, Policy *Inherit a tag…*.
- Oublier que déplacer une ressource **change son ID**, garde sa **région** et casse ses **attributions de rôle**.
- Vouloir déplacer un **RG** vers un autre abonnement, ou des ressources entre deux **tenants** : impossible.
- Croire que transférer un abonnement vers un autre tenant conserve le RBAC ou les policies : tout est perdu.
- Confondre *Change directory* (change le tenant, pas qui paie ; RBAC perdu) et *Transfer billing ownership* (change qui paie ; RBAC conservé si la case *Move subscription tenant* reste décochée).
- Croire qu'un Owner obtenu via un **groupe** ou **PIM** suffit pour changer de tenant : il faut un Owner attribué directement.
- Augmenter le quota d'une famille de VM alors que c'est le **total régional** qui bloque (ou l'inverse), ou croire qu'une demande d'augmentation de quota est payante.

## Questions flash

1. Dans quel ordre Azure Policy évalue-t-il `deny`, `modify`, `disabled`, `audit` et `deployIfNotExists` ?
<details><summary>Réponse</summary>

`disabled` → `modify` (avec `append`) → `deny` → `audit` → puis, après la réponse OK du resource provider, `deployIfNotExists`.
</details>

2. Quels effets supportent une remediation task, et de quoi ont-ils besoin ?
<details><summary>Réponse</summary>

`modify` et `deployIfNotExists`, avec une managed identity sur l'affectation qui détient les rôles de `roleDefinitionIds` (attribués automatiquement par le portail seulement).
</details>

3. Différence entre `notScopes` et une exemption ?
<details><summary>Réponse</summary>

`notScopes` retire une sous-portée de l'évaluation, sans trace ; l'exemption est un objet séparé (Waiver ou Mitigated, expiration possible) qui laisse la ressource évaluée avec l'état Exempt.
</details>

4. À quoi sert `enforcementMode = DoNotEnforce` ?
<details><summary>Réponse</summary>

À évaluer la conformité sans bloquer ni modifier les requêtes (test d'impact) ; la remédiation `deployIfNotExists` reste possible manuellement.
</details>

5. Un `CanNotDelete` est posé sur un seul compte de stockage de RG1. Peut-on supprimer RG1 ?
<details><summary>Réponse</summary>

Non : la suppression du RG échoue entièrement, sans suppression partielle.
</details>

6. Citez trois opérations qui échouent sous un lock `ReadOnly` au niveau du RG.
<details><summary>Réponse</summary>

Start/restart d'une VM, scale d'un App Service plan, déplacement de ressources vers ou hors du RG (et `listKeys` sur un compte de stockage du RG).
</details>

7. Combien de tags par ressource, et quelles exceptions ?
<details><summary>Réponse</summary>

50 paires nom/valeur ; 15 pour Automation, CDN, zones DNS et recherches enregistrées Log Analytics. Nom 512 caractères (128 pour un compte de stockage), valeur 256.
</details>

8. Quels prérequis pour déplacer des ressources vers un autre abonnement ?
<details><summary>Réponse</summary>

Même tenant, abonnements actifs, provider enregistré dans la cible, quotas suffisants, `moveResources/action` sur le RG source et `resourceGroups/write` sur la cible, dépendances déplacées ensemble, aucun lock ReadOnly.
</details>

9. Combien de niveaux de management groups, et qu'est-ce qui est interdit sur un MG ?
<details><summary>Réponse</summary>

6 niveaux sous la racine (10 000 MG par annuaire, un seul parent). Pas de locks ni de tags sur un MG.
</details>

10. Que perd un abonnement transféré vers un autre tenant ?
<details><summary>Réponse</summary>

Toutes ses attributions de rôle et rôles personnalisés (définitivement), ses objets Azure Policy ; les managed identities, Key Vault et ACL de stockage sont à reconfigurer.
</details>

11. Quelle différence entre *Change directory* et *Transfer billing ownership* ?
<details><summary>Réponse</summary>

*Change directory* associe l'abonnement à un autre tenant sans changer qui paie (toutes les attributions RBAC sont supprimées). *Transfer billing ownership* change le compte qui paie ; le tenant ne change que si *Move subscription tenant* est coché.
</details>

12. Un déploiement échoue faute de vCPU de série D en West Europe. Que demander, et avec quel rôle ?
<details><summary>Réponse</summary>

Une augmentation du quota vCPU de la famille D dans West Europe (*Quotas* > *My quotas* > *New Quota Request*), avec au moins Contributor. Le total régional augmente du même montant ; la demande est gratuite, et passe par le support si elle est refusée.
</details>

## Sources

- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences *Manage Azure subscriptions and governance*
- https://learn.microsoft.com/en-us/azure/governance/policy/overview — principes, rôles, recommandations, évaluation au MG
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-basics — 12 effets, ordre d'évaluation, effets interchangeables, cumul
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/assignment-structure — enforcementMode, notScopes, resourceSelectors, overrides, identité
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/exemption-structure — Waiver/Mitigated, expiresOn, permissions, DoNotValidate
- https://learn.microsoft.com/en-us/azure/governance/policy/how-to/remediate-resources — remediation, identité, options ResourceCount/Parallel/FailureThreshold
- https://learn.microsoft.com/en-us/azure/governance/policy/how-to/get-compliance-data — déclencheurs et délais d'évaluation, scan à la demande
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits — limites Azure Policy et tags
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/lock-resources — portées, héritage, effets de bord, droits, commandes
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-resources — limites, caractères, droits, Tag Contributor
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-policies — built-ins de tags et héritage
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/move-resource-group-and-subscription — prérequis, verrouillage 4 h, ID, erreurs
- https://learn.microsoft.com/en-us/azure/role-based-access-control/transfer-subscription — transfert vers un autre tenant : éléments perdus, prérequis (Owner direct), CSP
- https://learn.microsoft.com/en-us/entra/fundamentals/how-subscriptions-associated-directory — *Change directory*, compte dans les deux annuaires, facturation inchangée
- https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/manage-azure-subscription-policy — subscription policies (blocage par défaut depuis le 1er mai 2026)
- https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/billing-subscription-transfer — *Transfer billing ownership*, 15 jours, *Move subscription tenant*
- https://learn.microsoft.com/en-us/azure/quotas/quotas-overview — quotas ajustables ou non, gratuité, alertes d'usage
- https://learn.microsoft.com/en-us/azure/quotas/per-vm-quota-requests — quotas vCPU par famille, Contributor, demande de support
- https://learn.microsoft.com/en-us/azure/quotas/regional-quota-requests — quota vCPU régional
- https://learn.microsoft.com/en-us/azure/governance/management-groups/overview — limites, racine, rôles, déplacement, cache 30 min
- https://learn.microsoft.com/en-us/azure/governance/management-groups/how-to/protect-resource-hierarchy — réglages de hiérarchie, Hierarchy Settings Administrator
