# Azure RBAC : rôles, portées et deny assignments — AZ-104

> Fiche détaillée du sujet « Azure RBAC » de la mind map de [01 — Identités et gouvernance](../01-identites-gouvernance.md). Domaine officiel : **Manage Azure identities and governance (20–25 %)**, sous-groupe *Manage access to Azure resources* : *Manage built-in Azure roles*, *Assign roles at different scopes*, *Interpret access assignments*. Guide d'étude vérifié le 2026-12-21 (compétences au 17 avril 2026).

## L'essentiel en 5 lignes

- Une attribution de rôle (*role assignment*) = **principal** (user, groupe, service principal, managed identity) + **role definition** + **portée** (management group, abonnement, groupe de ressources, ressource).
- **Owner** fait tout ; **Contributor** gère tout sauf les accès (`Microsoft.Authorization/*/Write` et `*/Delete` exclus, donc ni rôles ni locks) ; **User Access Administrator** et **Role Based Access Control Administrator** attribuent des rôles sans gérer les ressources.
- Les droits **héritent vers le bas** (MG > abonnement > RG > ressource) et sont **additifs** : droits effectifs = union de toutes les attributions, directes, via groupes (transitives) et héritées.
- Un **deny assignment** est évalué **avant** les attributions et l'emporte, même sur un Owner ; on ne le crée pas soi-même en GA (Azure le pose pour les deployment stacks et les managed applications).
- Rôles **Entra** (annuaire) ≠ rôles **Azure** (ressources) ; seul pont : un Global Administrator qui active *Access management for Azure resources* reçoit **User Access Administrator à la racine `/`**.

## Rôles intégrés

### Owner fait tout

| Rôle | `Actions` | `NotActions` | Gérer les ressources | Attribuer des rôles |
|---|---|---|---|---|
| **Owner** | `*` | — | Oui | Oui (tous les rôles) |
| **Contributor** | `*` | `Microsoft.Authorization/*/Delete`, `Microsoft.Authorization/*/Write`, `Microsoft.Authorization/elevateAccess/Action`, attributions Blueprint, `deploymentStacks/manageDenySetting/action`, `Subscription/cancel` et `enable`… | Oui | **Non** |
| **Reader** | `*/read` | — | Lecture seule | Non |
| **User Access Administrator** | `*/read`, `Microsoft.Authorization/*`, `Microsoft.Support/*` | — | Non (lecture) | Oui (y compris Owner), plus les **locks** |
| **Role Based Access Control Administrator** | `*/read`, `roleAssignments/write`, `roleAssignments/delete`, `Microsoft.Support/*` | — | Non | Oui, restreignable par **conditions** ; ne gère pas l'accès par Azure Policy |

- Plus de **100** rôles intégrés, dont ces 5 fondamentaux. Owner, Contributor, UAA, RBAC Administrator (et Reservations Administrator) sont classés **rôles privilégiés** dans le portail.
- UAA et RBAC Administrator peuvent tous deux attribuer **Owner** : d'où l'intérêt des conditions sur RBAC Administrator.

### Contributor sans attribution

Le Contributor ne peut ni attribuer de rôles, ni créer ou supprimer des **locks** (`Microsoft.Authorization/locks/*`), ni élever l'accès. Il peut en revanche :
- créer une remediation task Azure Policy, mais **pas** créer de définitions ou d'affectations de policy (droits `Microsoft.Authorization/policy*/write`) ;
- appeler `listKeys` sur un compte de stockage (action de gestion), donc lire les données **via la clé partagée**, sans avoir aucun `DataAction`.

### UAA et RBAC Admin

| Besoin | UAA | RBAC Administrator | RBAC Administrator avec condition |
|---|---|---|---|
| Attribuer n'importe quel rôle | Oui | Oui | Non (limité) |
| Limiter les rôles attribuables (ex. Reader, VM Contributor) | Non | Non | Oui |
| Limiter les types de principaux (users, groupes, SP) ou des principaux précis | Non | Non | Oui |
| Poser des locks | Oui (`Microsoft.Authorization/*`) | Non | Non |
| Gérer l'accès via Azure Policy | Oui | Non | Non |

- Conditions de délégation (ABAC, gratuites) : conditions distinctes pour l'**ajout** et la **suppression** d'attributions ; modèles proposés dans le portail (*Constrain roles*, *Constrain roles and principal types*, *Constrain roles and principals*).

```bash
az role assignment create --assignee helpdesk@contoso.com \
  --role "Role Based Access Control Administrator" \
  --scope /subscriptions/<sub-id>/resourceGroups/rg1 \
  --condition "((!(ActionMatches{'Microsoft.Authorization/roleAssignments/write'})) OR (@Request[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {acdd72a7-3385-48ef-bd42-f606fba81ae7, 9980e02c-c2be-4d73-94e8-173b1dc7cf3c}))" \
  --condition-version "2.0"
```

(Ici, les GUID sont ceux de Reader et de Virtual Machine Contributor : le helpdesk ne peut attribuer que ces deux rôles.)

### Autres rôles intégrés à connaître

| Rôle | Ce qu'il permet | Remarque |
|---|---|---|
| Virtual Machine Contributor | Gérer les VM | Pas d'accès au VNet ni au compte de stockage connectés, pas de connexion à la VM |
| Virtual Machine Administrator Login / User Login | Se connecter à la VM avec Entra ID (admin ou standard) | `DataActions` |
| Network Contributor | Gérer les réseaux | Pas d'accès aux ressources connectées |
| Storage Account Contributor | Gérer les comptes de stockage | Donne accès à la **clé** du compte |
| Storage Blob Data Owner / Contributor / Reader | Plan **données** blob (Owner : ACL POSIX) | `DataActions` |
| Backup Contributor | Gérer la sauvegarde (pas l'accès au coffre) | |
| Tag Contributor | `Microsoft.Resources/tags/*` + lectures | Pas d'accès à la ressource elle-même |
| Resource Policy Contributor | Définitions, affectations, exemptions, `PolicyInsights/*` | |
| Management Group Contributor / Reader | Gérer / lire les MG | |
| Cost Management Contributor / Reader | Budgets, exports, vues / lecture des coûts | |
| Hierarchy Settings Administrator | Réglages de hiérarchie des MG | |

Les angles « données de stockage » et « connexion aux VM » sont développés dans [Accès au stockage](../02-stockage/01-acces.md) et [Machines virtuelles](../03-compute/02-vm.md).

## Portées

### MG abonnement RG ressource

| Portée | Format |
|---|---|
| Management group | `/providers/Microsoft.Management/managementGroups/<mg-id>` |
| Abonnement | `/subscriptions/<sub-id>` |
| Groupe de ressources | `/subscriptions/<sub-id>/resourceGroups/<rg>` |
| Ressource | `/subscriptions/<sub-id>/resourceGroups/<rg>/providers/Microsoft.Storage/storageAccounts/<nom>` |

- Racine `/` : seulement via l'élévation d'accès d'un Global Administrator.
- Limites : **5 000** attributions par abonnement (fixe ; les attributions à la portée MG, les attributions éligibles et planifiées PIM n'en font pas partie), **500** par management group (fixe), **5 000** rôles personnalisés par tenant. Erreurs : `RoleAssignmentLimitExceeded`, `RoleDefinitionLimitExceeded`.
- Les données RBAC sont **globales** (répliquées dans toutes les régions) et Azure RBAC est **gratuit**.

```bash
az role assignment create --assignee alice@contoso.com --role "Reader" \
  --scope /subscriptions/<sub-id>/resourceGroups/rg-data
az role assignment create --assignee-object-id <groupObjectId> --assignee-principal-type Group \
  --role "Contributor" --scope /providers/Microsoft.Management/managementGroups/mg-finance
az role assignment delete --assignee alice@contoso.com --role "Reader" --resource-group rg-data
```

```powershell
New-AzRoleAssignment -SignInName alice@contoso.com -RoleDefinitionName "Contributor" -ResourceGroupName rg-data
New-AzRoleAssignment -ObjectId <groupObjectId> -RoleDefinitionName "Reader" `
  -Scope "/providers/Microsoft.Management/managementGroups/mg-finance"
Remove-AzRoleAssignment -SignInName alice@contoso.com -RoleDefinitionName "Contributor" -ResourceGroupName rg-data
```

```bicep
targetScope = 'resourceGroup'
param principalId string
var readerId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'acdd72a7-3385-48ef-bd42-f606fba81ae7')

resource ra 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(resourceGroup().id, principalId, readerId)
  properties: {
    roleDefinitionId: readerId
    principalId: principalId
    principalType: 'Group'
  }
}
```

Bonnes pratiques : attribuer à des **groupes** plutôt qu'à des users, à la portée la plus étroite qui suffit, et limiter le nombre d'Owners d'abonnement.

### Héritage vers le bas

- Une attribution au MG couvre tous ses abonnements, présents et **futurs** ; une attribution au RG couvre toutes ses ressources, jamais l'abonnement au-dessus.
- RBAC est **additif** : Reader à l'abonnement + Contributor sur `rg-app` = Contributor sur `rg-app`, Reader ailleurs.
- Les attributions à des groupes sont **transitives** : un membre d'un groupe imbriqué hérite des rôles du groupe parent.
- `NotActions` n'est **pas** un deny : il soustrait des actions d'**un** rôle, mais un autre rôle peut les redonner.
- `Actions − NotActions` = droits de **gestion** (plan de contrôle) ; `DataActions − NotDataActions` = droits sur les **données**.

### Interpréter les droits effectifs

Ordre d'évaluation d'une requête ARM :
1. Le token du principal (avec ses appartenances aux groupes).
2. **Deny assignments** : si l'un s'applique, accès **refusé**.
3. Attributions applicables à la portée (directes, héritées, via groupes).
4. `Actions`/`NotActions` et `DataActions`/`NotDataActions` du rôle.
5. **Conditions** éventuelles (ABAC).

Outils :
- *Access control (IAM)* > **Check access** : droits d'un principal à cette portée.
- Onglet *Role assignments* : colonne *Scope* (*This resource* ou *Inherited*).
- Onglet **Deny assignments**.

```bash
az role assignment list --assignee alice@contoso.com --all --include-inherited --include-groups -o table
az role assignment list --scope /subscriptions/<sub-id>/resourceGroups/rg-data -o table
az role definition list --name "Contributor" --query "[].permissions[].notActions"
```

```powershell
Get-AzRoleAssignment -SignInName alice@contoso.com -ExpandPrincipalGroups
Get-AzRoleAssignment -ResourceGroupName rg-data
Get-AzRoleDefinition -Name "Contributor" | Select-Object -ExpandProperty NotActions
```

- Une ressource **déplacée** perd ses attributions directes (elles deviennent orphelines) ; un abonnement **transféré** vers un autre tenant perd **toutes** ses attributions et ses rôles personnalisés (voir [Gouvernance](03-gouvernance.md)).

## Deny assignment prioritaire

- Bloque des actions pour des principaux, **même s'ils ont un rôle** qui les autorise, et même pour un Owner.
- **Pas de création directe** en GA : Azure les crée pour les **deny settings** des **deployment stacks** et pour les **managed applications** (ex. RG managé d'Azure Databricks). Les deny assignments gérés par le client existent en **préversion privée**.
- Propriétés : `Permissions` (Actions, NotActions, DataActions, NotDataActions), `Principals` (souvent « All Principals », GUID `00000000-0000-0000-0000-000000000000`, type `SystemDefined`), `ExcludePrincipals` (exceptions), `DoNotApplyToChildScopes`, `IsSystemProtected` (toujours `true`).
- Consultation : *Access control (IAM)* > **Deny assignments**, `Get-AzDenyAssignment`, API REST (`api-version=2022-04-01`).

```powershell
Get-AzDenyAssignment -ResourceGroupName rg-data
Get-AzDenyAssignment -Scope "/subscriptions/<sub-id>"
```

```bash
az stack group create --name stack-app -g rg-app --template-file main.bicep \
  --deny-settings-mode denyDelete --action-on-unmanage detachAll
```

Les deployment stacks sont traités dans [ARM et Bicep](../03-compute/01-arm-bicep.md) ; ici, retenir qu'un *deny setting* `denyDelete` ou `denyWriteAndDelete` se traduit par un deny assignment visible dans l'IAM.

## Rôles Entra vs rôles Azure et élévation d'accès

| | Rôles Microsoft Entra | Rôles Azure (RBAC) |
|---|---|---|
| Gère | L'annuaire : users, groupes, licences, apps, domaines | Les ressources Azure (ARM) |
| Exemples | Global Administrator, User Administrator, Groups Administrator, License Administrator, Helpdesk Administrator, Guest Inviter, Billing Administrator | Owner, Contributor, Reader, User Access Administrator, RBAC Administrator |
| Portée | Tenant, administrative unit, objet (une app) | MG, abonnement, RG, ressource |
| Outils | Entra admin center, Microsoft 365 admin center, Graph | Azure portal (*Access control (IAM)*), CLI, PowerShell, ARM/Bicep |
| Personnalisés | Oui (P1) | Oui (gratuit, 5 000 par tenant) |

**Élever l'accès d'un Global Administrator**
- *Microsoft Entra ID* > *Manage* > *Properties* > **Access management for Azure resources** = *Yes* : le GA reçoit **User Access Administrator à la portée `/`** (tous les MG et abonnements du tenant).
- Réglage **par utilisateur** ; se déconnecter puis se reconnecter pour l'actualiser ; le remettre à *No* après usage (cela retire l'attribution). Désactiver un rôle GA activé par PIM ne remet **pas** le bouton à *No*.
- Visibilité : bannière « users with elevated access » dans le portail, journaux d'audit Entra et Activity log (*Directory Activity*).

```bash
az rest --method post --url "/providers/Microsoft.Authorization/elevateAccess?api-version=2016-07-01"
az role assignment list --role "User Access Administrator" --scope "/" -o table
az role assignment delete --assignee admin@contoso.com --role "User Access Administrator" --scope "/"
```

**Rôles d'administrateur classiques** (Account Administrator, Service Administrator, Co-Administrator) : fin du support au **31 août 2024** ; depuis décembre 2025, les Co-Admins et Service Admins restants ont reçu **Owner** automatiquement ; retrait complet en **mai 2026**. Tout passe désormais par Azure RBAC.

## Rôles personnalisés

```json
{
  "Name": "VM Operator", "IsCustom": true, "Description": "Start, restart and read VMs",
  "Actions": ["Microsoft.Compute/virtualMachines/read",
              "Microsoft.Compute/virtualMachines/start/action",
              "Microsoft.Compute/virtualMachines/restart/action",
              "Microsoft.Resources/subscriptions/resourceGroups/read"],
  "NotActions": [], "DataActions": [], "NotDataActions": [],
  "AssignableScopes": ["/subscriptions/<sub-id>"]
}
```

- `AssignableScopes` : portées MG, abonnement ou RG ; **2 000** max ; **pas** la racine `/`, **pas** de wildcard ; **un seul** management group. L'existence du MG n'est pas vérifiée à la création.
- Un seul wildcard `*` par chaîne d'action (`Microsoft.Compute/*/read` est valide).
- Un rôle avec `DataActions` **ne s'attribue pas** à une portée MG (il s'attribue aux abonnements sous ce MG).
- Créer, modifier, supprimer : `Microsoft.Authorization/roleDefinitions/write` (ou `delete`) sur **toutes** les portées assignables → Owner ou UAA.
- Supprimer d'abord toutes les attributions du rôle, sinon erreur `RoleDefinitionHasAssignments`. Renommer ne change pas l'ID. Nom : 512 caractères max.

```bash
az role definition create --role-definition @vm-operator.json
az role definition update --role-definition @vm-operator.json
az role definition list --custom-role-only true -o table
az role definition delete --name "VM Operator"
```

```powershell
New-AzRoleDefinition -InputFile .\vm-operator.json
$r = Get-AzRoleDefinition -Name "VM Operator"; $r.Actions.Add("Microsoft.Compute/virtualMachines/deallocate/action")
Set-AzRoleDefinition -Role $r
Remove-AzRoleDefinition -Name "VM Operator"
```

## Tableaux de comparaison / de décision

**Qui peut faire quoi ?**

| Action | Owner | Contributor | Reader | UAA | RBAC Admin |
|---|---|---|---|---|---|
| Créer/modifier une VM | Oui | Oui | Non | Non | Non |
| Attribuer un rôle | Oui | Non | Non | Oui | Oui |
| Créer/supprimer un lock | Oui | Non | Non | Oui | Non |
| Créer une affectation Azure Policy | Oui | Non | Non | Oui (`Microsoft.Authorization/*`) | Non |
| Lancer une remediation task | Oui | Oui | Non | Non | Non |
| `listKeys` sur un compte de stockage | Oui | Oui | Non | Non | Non |
| Lire des blobs avec son identité Entra | Non | Non | Non | Non | Non |

(Lire des blobs avec l'identité Entra exige un rôle *Storage Blob Data …* : aucun de ces rôles de gestion n'a de `DataActions`.)

**Quel rôle Azure pour quel besoin ?** (moindre privilège)

| Besoin | Rôle |
|---|---|
| Gérer toutes les ressources d'un RG sans donner d'accès | Contributor (portée RG) |
| Donner des accès sans gérer les ressources | User Access Administrator ou RBAC Administrator |
| Donner des accès, mais seulement Reader ou VM Contributor | RBAC Administrator **avec condition** |
| Démarrer/redémarrer des VM, rien d'autre | Rôle personnalisé |
| Lire les blobs avec son identité Entra | Storage Blob Data Reader |
| Taguer sans modifier la ressource | Tag Contributor |
| Affecter des policies | Resource Policy Contributor |
| Créer des budgets | Cost Management Contributor |
| Lire tous les abonnements d'un département, y compris les futurs | Reader au **management group** |

**NotActions ou deny assignment ?**

| | `NotActions` | Deny assignment |
|---|---|---|
| Nature | Soustraction dans **un** rôle | Interdiction explicite |
| Un autre rôle peut redonner l'action | Oui | Non |
| Créé par | Toi (rôle personnalisé) | Azure (deployment stacks, managed apps) |
| Évalué | Avec le rôle | **Avant** les attributions |

## Pièges d'examen

- Donner **Contributor** à quelqu'un qui doit attribuer des rôles ou poser un lock : il faut Owner, UAA (ou RBAC Administrator pour les rôles seulement).
- Choisir UAA quand l'énoncé exige de **limiter** les rôles attribuables : c'est RBAC Administrator **avec condition**.
- Penser qu'un **Global Administrator** a automatiquement accès aux abonnements : il doit d'abord élever son accès.
- Croire qu'un `NotActions` bloque une action accordée par un autre rôle : non, seul un deny assignment le fait.
- Croire qu'une attribution au RG donne des droits sur l'abonnement : l'héritage descend seulement.
- Oublier que Contributor sur un compte de stockage peut lire les données via `listKeys`, mais ne peut **pas** les lire avec son identité Entra.
- Vouloir attribuer un rôle custom avec `DataActions` à un **management group**, ou mettre `/` ou deux MG dans `AssignableScopes`.
- Supprimer un rôle personnalisé encore attribué : erreur `RoleDefinitionHasAssignments`.
- Croire qu'on peut créer soi-même un deny assignment (hors préversion privée) : on passe par les deny settings d'un deployment stack.

## Questions flash

1. Quelles actions le rôle Contributor exclut-il en priorité ?
<details><summary>Réponse</summary>

`Microsoft.Authorization/*/Write`, `Microsoft.Authorization/*/Delete` et `Microsoft.Authorization/elevateAccess/Action` : ni attribution de rôles, ni locks, ni élévation.
</details>

2. Quelle différence entre User Access Administrator et Role Based Access Control Administrator ?
<details><summary>Réponse</summary>

UAA a `Microsoft.Authorization/*` (rôles, locks, policy) sans restriction ; RBAC Administrator n'a que l'écriture et la suppression d'attributions, et peut être restreint par des conditions.
</details>

3. User1 a Reader sur l'abonnement et Contributor sur RG1. Que peut-il faire dans RG2 ?
<details><summary>Réponse</summary>

Seulement lire (Reader hérité de l'abonnement). Contributor ne vaut que pour RG1.
</details>

4. Dans quel ordre ARM évalue-t-il l'accès ?
<details><summary>Réponse</summary>

Token avec groupes → deny assignments → attributions applicables → actions du rôle (Actions moins NotActions, DataActions moins NotDataActions) → conditions.
</details>

5. Un Owner reçoit « denied » sur la suppression d'une ressource gérée par un deployment stack. Pourquoi ?
<details><summary>Réponse</summary>

Le stack a un deny setting (`denyDelete` ou `denyWriteAndDelete`) qui crée un deny assignment, évalué avant les attributions et prioritaire même sur Owner.
</details>

6. Comment un Global Administrator obtient-il l'accès à tous les abonnements du tenant ?
<details><summary>Réponse</summary>

En activant *Access management for Azure resources* dans les propriétés d'Entra ID : il reçoit User Access Administrator à la portée `/`, puis s'attribue les rôles nécessaires. Remettre à *No* après usage.
</details>

7. Combien d'attributions de rôle par abonnement et par management group ?
<details><summary>Réponse</summary>

5 000 par abonnement et 500 par management group (limites fixes).
</details>

8. Quelles contraintes s'appliquent aux `AssignableScopes` d'un rôle personnalisé ?
<details><summary>Réponse</summary>

Pas la racine `/`, pas de wildcard, un seul management group au maximum, 2 000 portées au plus ; et pas de portée MG si le rôle a des `DataActions`.
</details>

9. Le helpdesk doit pouvoir attribuer seulement Reader sur RG1, sans modifier les ressources. Quel rôle ?
<details><summary>Réponse</summary>

Role Based Access Control Administrator sur RG1, avec une condition qui limite les rôles attribuables à Reader.
</details>

10. Où voir si l'accès d'un utilisateur est hérité ou direct ?
<details><summary>Réponse</summary>

*Access control (IAM)* > *Role assignments*, colonne *Scope* (*This resource* ou *Inherited*), ou *Check access* ; en CLI `az role assignment list --assignee <upn> --all --include-inherited --include-groups`.
</details>

## Sources

- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences *Manage access to Azure resources*
- https://learn.microsoft.com/en-us/azure/role-based-access-control/overview — attribution = principal + rôle + portée, additivité, ordre d'évaluation, gratuité
- https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles — Actions/NotActions de Owner, Contributor, Reader, UAA, RBAC Administrator, rôles privilégiés
- https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles/general — définition JSON des rôles fondamentaux
- https://learn.microsoft.com/en-us/azure/role-based-access-control/scope-overview — formats de portée, héritage
- https://learn.microsoft.com/en-us/azure/role-based-access-control/troubleshoot-limits — 5 000 attributions par abonnement, 500 par MG, 5 000 rôles custom
- https://learn.microsoft.com/en-us/azure/role-based-access-control/rbac-and-directory-admin-roles — rôles Entra vs Azure, rôles classiques
- https://learn.microsoft.com/en-us/azure/role-based-access-control/elevate-access-global-admin — élévation d'accès, `elevateAccess`, retrait
- https://learn.microsoft.com/en-us/azure/role-based-access-control/deny-assignments — propriétés, création par Azure, préversion privée
- https://learn.microsoft.com/en-us/azure/role-based-access-control/custom-roles — AssignableScopes, DataActions et MG, droits de création
- https://learn.microsoft.com/en-us/azure/role-based-access-control/delegate-role-assignments-portal — RBAC Administrator avec conditions, modèles
- https://learn.microsoft.com/en-us/azure/role-based-access-control/check-access — Check access dans l'IAM
- https://learn.microsoft.com/en-us/azure/role-based-access-control/role-assignments-cli — `az role assignment create/list/delete`
- https://learn.microsoft.com/en-us/azure/role-based-access-control/classic-administrators — calendrier de retrait des rôles classiques
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/deployment-stacks — deny settings et deny assignments
