# 1. Identités et gouvernance — 20–25 %
> AZ-104 · [Programme](../README.md) · [Suivi](../suivi.md)

> Guide d'étude vérifié le 2026-12-20 : compétences **au 17 avril 2026**, inchangées pour ce domaine (le change log ne mentionne aucune modification du domaine 1).

## Fiches détaillées par sujet

- [Microsoft Entra ID : utilisateurs, groupes, licences, B2B et SSPR](01-identites-gouvernance/01-entra-id.md) — types d'utilisateurs, bulk, restauration, groupes dynamiques et role-assignable, éditions et group-based licensing, collaboration externe, SSPR et two-gate
- [Azure RBAC : rôles, portées et deny assignments](01-identites-gouvernance/02-azure-rbac.md) — rôles intégrés (Owner, Contributor, UAA, RBAC Administrator avec conditions), portées et héritage, droits effectifs, deny assignments, élévation d'accès, rôles personnalisés
- [Gouvernance : Azure Policy, locks, tags, management groups](01-identites-gouvernance/03-gouvernance.md) — effets et ordre d'évaluation, remédiation, exclusions et exemptions, locks et effets de bord, tags, RG, déplacements, transfert d'abonnement, management groups
- [Coûts : budgets, alertes, action groups et Azure Advisor](01-identites-gouvernance/04-couts.md) — budgets et seuils, action groups pour automatiser, cost alerts et anomalies, Cost analysis et exports, Advisor et ses alertes

## Ce qu'il faut maîtriser

### 1. Utilisateurs et groupes Microsoft Entra

**Utilisateurs (créer, gérer les propriétés)**
- Types : *Member* (interne, ou synchronisé depuis AD DS) et *Guest* (B2B). Attribut `userType` (`Member` / `Guest`).
- Création : portail (Microsoft Entra admin center ou Azure portal), `az ad user create`, Microsoft Graph PowerShell (`New-MgUser`). Les modules **MSOnline et AzureAD sont retirés (2025)** : on utilise Microsoft Graph PowerShell ou Microsoft Entra PowerShell.
- **Opérations en masse** (*Users* > *Bulk operations*) : *Bulk create* (CSV : `displayName`, `userPrincipalName`, `passwordProfile` obligatoires ; aucun e-mail envoyé), *Bulk invite* (invités B2B, avec e-mail d'invitation), *Bulk delete*, *Download users*. Groupes : *Import members*, *Remove members*, *Download members*. Rôle minimum : **User Administrator**.
- Propriétés à connaître : `usageLocation` (pays, nécessaire aux licences), `jobTitle`, `department`, `manager` (sert aux règles dynamiques), *Block sign-in* (`accountEnabled`).
- Utilisateur supprimé : restaurable pendant **30 jours** (*Deleted users*), licences comprises ; ensuite suppression définitive irréversible (même par le support Microsoft).
- Utilisateur **synchronisé** depuis AD DS : la source d'autorité est AD DS, donc on le modifie **on-prem**. Si on le supprime dans Entra, la synchro peut le recréer.

**Groupes**

| | Security | Microsoft 365 |
|---|---|---|
| Usage | Accès aux ressources, rôles Azure, licences, SSPR | Collaboration (boîte partagée, Teams, SharePoint) |
| Membres | Users, devices, service principals, **groupes** (imbrication) | **Users uniquement** |
| Membership *Assigned* | Oui | Oui |
| *Dynamic user* | Oui | Oui |
| *Dynamic device* | Oui | **Non** |

- **Groupes dynamiques** (*dynamic membership groups*) : licence **Entra ID P1** (ou Intune for Education) pour **chaque utilisateur unique** membre d'au moins un groupe dynamique (pas besoin de l'attribuer, il faut en posséder assez). Aucune licence pour les devices. **15 000** groupes dynamiques max par tenant.
- On ne peut **pas** ajouter/retirer un membre à la main dans un groupe dynamique. Une règle vise des users **ou** des devices, jamais les deux.
- Syntaxe `<object>.<property> <operator> <value>` : `user.department -eq "Sales"`, `(user.department -eq "Sales") -or (user.country -eq "FR")`, `device.deviceOSType -eq "Windows"`, membres sans invités `(user.objectId -ne null) -and (user.userType -eq "Member")`, `Direct Reports for "<objectId du manager>"` (non combinable).
- Opérateurs : `-eq -ne -startsWith -notStartsWith -endsWith -contains -notContains -match -notMatch -in -notIn`, logiques `-and -or -not`, collections `-any -all`.
- *Rule builder* du portail : 5 expressions max, groupes **users** seulement ; règles device = zone de texte.
- **Role-assignable group** (`isAssignableToRole`, *Microsoft Entra roles can be assigned to the group*) : pour attribuer des **rôles Entra** à un groupe. Choix **à la création seulement** (immuable), membership **Assigned** obligatoire (pas dynamique), **pas d'imbrication**, **500** max par tenant, créé par au moins un **Privileged Role Administrator**, licence P1.
- Groupe supprimé (Microsoft 365 ou sécurité cloud) : restaurable 30 jours.

**Licences Microsoft Entra ID**

| Édition | Ce qu'elle apporte (examen) |
|---|---|
| Free | Users, groupes assigned, SSPR *change* pour cloud users, security defaults |
| **P1** | Groupes dynamiques, group-based licensing, Conditional Access, SSPR avec **writeback**, rôles Entra personnalisés, administrative units (pour les admins d'AU) |
| **P2** | P1 + **PIM**, **ID Protection** (risques), access reviews de base |
| **Microsoft Entra ID Governance** | Lifecycle Workflows, access reviews et entitlement management avancés (PIM aussi inclus) |

- P1 est inclus dans Microsoft 365 E3/Business Premium ; P2 dans Microsoft 365 E5.
- **Attribution des licences** : depuis 2024, l'attribution aux users et groupes se fait dans le **Microsoft 365 admin center** (*Billing* > *Licenses*) ou par Graph (`Set-MgUserLicense`, `Set-MgGroupLicense`). Le centre Entra sert encore à voir les erreurs de licences.
- **Group-based licensing** : licence P1 ou offre qui l'inclut (Microsoft 365 E3, Business Premium ; Office 365 E3/A3 *(à vérifier)*) pour chaque utilisateur qui en bénéficie. Rôle : License Administrator, User Administrator ou Groups Administrator. Groupes Security, mail-enabled ou Microsoft 365.
  - **Groupes imbriqués non pris en compte** : seuls les membres directs du groupe reçoivent la licence.
  - Erreurs fréquentes : pas assez de licences, plans en conflit, usage location non autorisé ; bouton **Reprocess** après correction.
  - Pour déplacer un user entre deux groupes licenciés : **ajouter d'abord** au nouveau groupe, puis retirer de l'ancien.
- **Usage location** : obligatoire pour une attribution **directe** (sinon erreur). En **group-based licensing**, un user sans usage location **hérite de celle du tenant**.

**Utilisateurs externes (B2B collaboration)**
- Invitation : *Invite external user* (portail), *Bulk invite* (CSV), `New-MgInvitation` → objet `Guest` dans ton tenant ; l'invité s'authentifie auprès de **son** fournisseur d'identité (son tenant Entra, compte Microsoft, Google, e-mail OTP…).
- *External collaboration settings* (*Entra ID* > *External Identities*) — rôle Global Administrator ou External Identity Provider Administrator :
  - **Guest user access** : *same access as members* / *limited access* (défaut) / *restricted to their own directory objects* (le plus restrictif).
  - **Guest invite settings** : n'importe qui (invités compris) / membres + rôles admin / **seulement les rôles admin** (User Administrator, **Guest Inviter**) / personne.
  - **Collaboration restrictions** : liste **autorisée** OU liste **refusée** de domaines.
  - *External user leave settings*, *self-service sign up via user flows*.
- **Guest Inviter** (rôle Entra) : peut inviter même si seuls les rôles admin sont autorisés.
- *Cross-tenant access settings* : règles entrantes/sortantes **par organisation Entra partenaire** (quels users, groupes, apps ; confiance MFA et devices).
- Un invité reçoit des droits Azure comme tout utilisateur : via **Azure RBAC**.

**SSPR (Self-Service Password Reset)**
- Configuration : *Entra ID* > *Password reset*, rôle minimum **Authentication Policy Administrator**.
- Activation : *None* / *Selected* (**un seul groupe** dans le portail, groupes imbriqués supportés) / *All*.
- *Number of methods required to reset* : **1 ou 2**. Les méthodes se gèrent dans la **Authentication methods policy** : depuis le **30 septembre 2025**, plus de gestion des méthodes dans les anciennes stratégies MFA/SSPR, sauf les **questions de sécurité** (toujours dans la stratégie SSPR).
- Méthodes : Microsoft Authenticator (notification), OATH logiciel/matériel, SMS, appel vocal (mobile ou bureau), e-mail OTP, questions de sécurité. Authenticator + OATH comptent pour **une seule** méthode.
- *Registration* : *Require users to register when signing in* ; reconfirmation tous les 0–730 jours (0 = jamais).
- *Notifications* : prévenir l'utilisateur ; prévenir les admins quand un admin réinitialise son mot de passe.
- **Administrateurs** : stratégie **two-gate** imposée (2 méthodes, **pas de questions de sécurité**), dès qu'il y a un domaine personnalisé ou Entra Connect, ou après 30 jours d'essai ; sinon one-gate.
- **Password writeback** (renvoyer le nouveau mot de passe vers AD DS) : Entra Connect ou Cloud Sync + **P1/P2** ou Microsoft 365 Business Premium.
- Licences : *change* de mot de passe (cloud) = gratuit ; *reset* (cloud) = Microsoft 365 Business Standard ou plus, ou P1/P2 ; writeback = P1/P2 ou Business Premium.
- Invités B2B : le reset suit la stratégie SSPR de **leur** tenant d'origine.

### 2. Accès aux ressources Azure (RBAC)

**Rôle Entra ≠ rôle Azure**

| | Rôles Microsoft Entra | Rôles Azure (RBAC) |
|---|---|---|
| Gère | L'annuaire : users, groupes, licences, apps, domaines | Les ressources Azure (ARM) |
| Exemples | Global Administrator, User Administrator, Groups Administrator, License Administrator, Helpdesk Administrator, Guest Inviter, Billing Administrator | Owner, Contributor, Reader, User Access Administrator, Role Based Access Control Administrator |
| Portée | Tenant, administrative unit, ou objet (une app) | Management group → abonnement → RG → ressource |
| Outils | Entra admin center, Microsoft 365 admin center, Graph | Azure portal (*Access control (IAM)*), CLI, PowerShell, ARM/Bicep |
| Personnalisés | Oui (licence P1) | Oui (gratuit, 5 000 par tenant) |

- Par défaut, aucun pont entre les deux. Exception : un **Global Administrator** peut basculer *Entra ID* > *Properties* > **Access management for Azure resources** = *Yes* → il reçoit **User Access Administrator à la portée racine `/`** (tous les abonnements et MG). Réglage par utilisateur, à remettre à *No* après usage.
- Les **rôles d'administrateur classiques** (Account Administrator, Service Administrator, Co-Administrator) sont **retirés** (fin du support au 31 août 2024, retrait complet en mai 2026) : tout passe par Azure RBAC.

**Rôles intégrés à connaître**

| Rôle | Gérer les ressources | Attribuer des rôles | À retenir |
|---|---|---|---|
| Owner | Oui | Oui | Tout |
| Contributor | Oui | **Non** | Pas de `Microsoft.Authorization/*/write` ni delete → ni rôles, ni **locks** |
| Reader | Lecture seule | Non | Voit tout, ne change rien |
| User Access Administrator | Non (lecture) | Oui | `*/read` + `Microsoft.Authorization/*` → rôles **et** locks |
| Role Based Access Control Administrator | Non | Oui | Peut être restreint par **conditions** (ex. seulement Reader) ; ne gère pas Azure Policy |
| Virtual Machine Contributor / Network Contributor / Storage Account Contributor | Leur type de ressource | Non | Pas d'accès login VM ni données |
| Storage Blob Data Reader / Contributor / Owner | **Plan données** (blobs) | Non | `DataActions` |
| Tag Contributor | Non | Non | Gère les **tags** sans accès à la ressource |
| Resource Policy Contributor | Non | Non | Crée/attribue des **policies** et exemptions |
| Cost Management Reader / Contributor | Non | Non | Voir les coûts / gérer budgets et exports |
| Management Group Contributor / Reader | Non | Non | Gère les MG (créer, renommer, supprimer) |

**Quel rôle pour quel besoin ?**

| Besoin | Rôle (moindre privilège) | Type |
|---|---|---|
| Créer des users, réinitialiser des mots de passe | User Administrator | Entra |
| Réinitialiser le mot de passe d'utilisateurs non-admins | Helpdesk Administrator (ou Password Administrator) | Entra |
| Attribuer des licences | License Administrator | Entra |
| Inviter des externes quand c'est restreint aux admins | Guest Inviter | Entra |
| Gérer les groupes | Groups Administrator | Entra |
| Créer un groupe role-assignable, attribuer des rôles Entra | Privileged Role Administrator | Entra |
| Gérer toutes les ressources d'un RG sans donner d'accès | Contributor (portée RG) | Azure |
| Donner des accès sans gérer les ressources | User Access Administrator ou RBAC Administrator | Azure |
| Donner des accès, mais seulement Reader/Contributor | RBAC Administrator **avec condition** | Azure |
| Créer/supprimer des locks | Owner ou User Access Administrator | Azure |
| Lire les blobs avec son identité Entra | Storage Blob Data Reader | Azure (données) |
| Taguer sans pouvoir modifier la ressource | Tag Contributor | Azure |
| Créer des budgets | Cost Management Contributor (ou Contributor/Owner) | Azure |
| Attribuer des policies | Resource Policy Contributor | Azure |

**Attribuer des rôles à différentes portées**
- Une attribution = **principal** (user, groupe, service principal, managed identity) + **rôle** + **portée**.
- Portées : MG `/providers/Microsoft.Management/managementGroups/<mg-id>` · abonnement `/subscriptions/<sub-id>` · RG `/subscriptions/<sub-id>/resourceGroups/<rg>` · ressource `.../resourceGroups/<rg>/providers/Microsoft.Storage/storageAccounts/<nom>`.
- Attribuer à un **groupe** plutôt qu'aux users ; les attributions sont **transitives** pour les groupes imbriqués.
- Limites : 5 000 rôles personnalisés par tenant ; un rôle custom avec `DataActions` **ne s'attribue pas** à une portée MG.

**Interpréter les attributions (droits effectifs)**
- **Héritage vers le bas** uniquement : MG > abonnement > RG > ressource.
- RBAC est **additif** : droits effectifs = union de toutes les attributions (directes, via groupes, héritées). Contributor à l'abonnement + Reader sur un RG = Contributor sur ce RG.
- `Actions − NotActions` = droits de gestion ; `DataActions − NotDataActions` = droits sur les données. `NotActions` n'est **pas** un deny : un autre rôle peut redonner l'action.
- **Deny assignments** : évalués **avant** les attributions ; s'ils s'appliquent, accès refusé même pour un Owner. On **ne peut pas** les créer soi-même (en GA) : Azure les crée (ex. *deny settings* d'un **deployment stack**, managed applications comme Azure Databricks). Onglet *Access control (IAM)* > **Deny assignments**.
- Ordre d'évaluation ARM : token (avec groupes) → **deny assignments** → attributions applicables → actions du rôle → **conditions** éventuelles.
- Outils : *Access control (IAM)* > **Check access** (droits d'un principal à cette portée), onglet *Role assignments* (colonne *Scope* : *This resource* ou *Inherited*), `az role assignment list --assignee <upn> --all --include-inherited --include-groups`.
- Plan de contrôle ≠ plan de données : un Contributor sur un compte de stockage peut faire `listKeys` (action de gestion) et donc lire les données **via la clé partagée**, mais il n'a **aucun DataAction** : sans rôle *Storage Blob Data …*, il ne lit pas les blobs avec son identité Entra.

**Rôle personnalisé** (à savoir **lire**)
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
- `AssignableScopes` : pas la racine `/`, pas de wildcard, **un seul MG** max. Créer/modifier un rôle custom demande `Microsoft.Authorization/roleDefinitions/write` sur toutes ses portées (Owner, UAA).
- Avant de supprimer un rôle custom, supprimer ses attributions.

```bash
az role assignment create --assignee alice@contoso.com --role "Reader" \
  --scope /subscriptions/<sub-id>/resourceGroups/rg-data
az role assignment list --assignee alice@contoso.com --all --include-inherited -o table
az role definition create --role-definition @vm-operator.json
az role definition list --custom-role-only true -o table
```
```powershell
New-AzRoleAssignment -SignInName alice@contoso.com -RoleDefinitionName "Contributor" -ResourceGroupName rg-data
Get-AzRoleAssignment -ResourceGroupName rg-data
New-AzRoleDefinition -InputFile .\vm-operator.json
Get-AzDenyAssignment -ResourceGroupName rg-data
```

### 3. Abonnements et gouvernance

**Azure Policy**
- *Definition* (règle `if` / `then` + effet) → *Initiative* (*policy set*, groupe de définitions) → *Assignment* (portée + paramètres + exclusions) → évaluation de conformité → *Remediation task*.
- Policy contrôle **l'état** des ressources ; RBAC contrôle **qui** agit. Les deux s'appliquent : un Owner est bloqué par un Deny.
- Plusieurs affectations se cumulent : le résultat est le **plus restrictif** (chaque affectation est évaluée indépendamment).

| Effet | Comportement | Ressources existantes |
|---|---|---|
| `deny` | Bloque la création/mise à jour non conforme (`RequestDisallowedByPolicy`) | Marquées non conformes, **pas** modifiées |
| `audit` | Laisse passer, journalise un warning dans l'Activity log | Non conformes |
| `append` | Ajoute des champs à la requête (ex. règle IP) | Pas de remédiation |
| `modify` | Ajoute/remplace/supprime des propriétés ou **tags** (`addOrReplace`, `add`, `remove`) | **Remediation task** ; managed identity |
| `auditIfNotExists` | Audite si une ressource **liée** manque (extension, diagnostic setting) | Non conformes |
| `deployIfNotExists` | Déploie un template ARM si la ressource liée manque | **Remediation task** ; managed identity |
| `denyAction` / `auditAction` | Bloque / audite une **action** (ex. DELETE) | — |
| `disabled` | Désactive la règle (utile en paramètre) | — |
| `manual` | Attestation manuelle de conformité | — |
| `addToNetworkGroup`, `mutate` | Cas spécifiques (Virtual Network Manager, AKS) | — |

- **Ordre d'évaluation** (mode Resource Manager) : `disabled` → `append` et `modify` → `deny` → `audit` → `manual` → `auditIfNotExists` → `denyAction` ; puis, **après** la réponse OK du resource provider : `auditIfNotExists` et `deployIfNotExists`.

**Quel effet choisir ?**

| Besoin | Effet |
|---|---|
| Interdire une région ou une taille de VM | `deny` (*Allowed locations*, *Allowed virtual machine size SKUs*) |
| Mesurer la conformité sans bloquer | `audit` / `auditIfNotExists`, ou affectation en `DoNotEnforce` |
| Ajouter un tag manquant, y compris sur l'existant | `modify` + remediation task |
| Déployer automatiquement un agent ou un diagnostic setting | `deployIfNotExists` + remediation task |
| Empêcher la suppression d'un type de ressource à grande échelle | `denyAction` (ou un lock pour une ressource précise) |

- **Remediation** : seuls `modify` et `deployIfNotExists`. L'affectation porte **une** managed identity (system- ou user-assigned) avec les rôles listés dans `roleDefinitionIds` ; le portail les attribue automatiquement, CLI/SDK non (sauf `--role` + `--identity-scope`). Une system-assigned identity exige une `location`.
- **Exclusions** (`notScopes`) : sous-portées retirées de l'évaluation. **Exemptions** : objet séparé, catégorie **Waiver** (non-conformité acceptée temporairement) ou **Mitigated** (exigence couverte autrement), `expiresOn` optionnel, état **Exempt** visible dans la conformité.
- `enforcementMode` : `Default` (appliqué) / `DoNotEnforce` (évalué, rien de bloqué ; test d'impact) / `Enroll` (déploiement progressif).
- `nonComplianceMessages` : message personnalisé affiché lors d'un refus.
- **Quand l'évaluation a lieu** : nouvelle affectation (≈ 5 min pour s'appliquer, puis évaluation), création/mise à jour d'une ressource (résultat ≈ 15 min), cycle standard **toutes les 24 h**, scan à la demande (`az policy state trigger-scan`, `Start-AzPolicyComplianceScan`).
- Built-in à connaître : *Allowed locations*, *Allowed virtual machine size SKUs*, *Require a tag on resources* (deny ; ne s'applique pas aux RG), *Require a tag on resource groups*, *Require a tag and its value on resources*, *Inherit a tag from the resource group if missing* (modify), *Inherit a tag from the subscription*, *Add or replace a tag on resources*.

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
- Lecture : *si le tag `tagName` n'existe pas sur la ressource, alors refuser*. `mode: Indexed` = ressources qui ont tags et location (`All` inclut aussi les RG et abonnements).

```bash
az policy definition list --query "[?displayName=='Allowed locations'].name" -o tsv
az policy assignment create --name allowed-loc --policy <def-name-or-id> \
  --scope /subscriptions/<sub-id> --params '{"listOfAllowedLocations":{"value":["westeurope"]}}'
az policy assignment create --name inherit-env --policy <def-id> -g rg-app \
  --mi-system-assigned --location westeurope --role Contributor --identity-scope <rg-id>
az policy remediation create --name rem-env --policy-assignment inherit-env -g rg-app
az policy state trigger-scan --resource-group rg-app
az policy state list --resource-group rg-app --filter "complianceState eq 'NonCompliant'"
```

**Verrous (locks)**

| Verrou (CLI / portail) | Lire | Modifier | Supprimer |
|---|---|---|---|
| `CanNotDelete` / *Delete* | Oui | Oui | **Non** |
| `ReadOnly` / *Read-only* | Oui | **Non** | **Non** |

- Portées : abonnement, RG, ressource. **Pas sur un management group.**
- Hérités par toutes les ressources enfants (même ajoutées plus tard) ; le plus restrictif gagne ; s'appliquent **à tout le monde, Owner compris**.
- Un `CanNotDelete` sur une ressource bloque la suppression de **tout son RG** (pas de suppression partielle).
- Ils protègent le **plan de contrôle** (`management.azure.com`), pas les données : on peut toujours écrire/supprimer des blobs ou des lignes SQL.
- Effets de bord de `ReadOnly` (il bloque les **POST**) : compte de stockage → plus de **list keys**, de création de conteneur via ARM ni d'attribution RBAC sur le compte ; RG → plus de **start/restart** de VM, de scale d'App Service plan, ni de **déplacement** de ressources ; abonnement → Advisor ne fonctionne plus.
- `CanNotDelete` sur un RG : empêche la suppression des attributions RBAC et le nettoyage auto de l'historique des déploiements (800 max).
- Créer/supprimer : `Microsoft.Authorization/locks/*` → **Owner** ou **User Access Administrator** (pas Contributor).
- RG managé d'Azure Databricks : verrou posé par l'application système, non supprimable ; on supprime le service.
```bash
az lock create --name no-delete --lock-type CanNotDelete --resource-group rg-prod
az lock create --name ro --lock-type ReadOnly -g rg-prod --resource-name st01 \
  --resource-type Microsoft.Storage/storageAccounts
az lock list -g rg-prod -o table
```

**Lock, RBAC ou Policy ?**

| Question posée | Outil |
|---|---|
| *Qui* peut créer/modifier ? | RBAC |
| Empêcher **tout le monde** (Owner compris) de supprimer *cette* ressource | Lock `CanNotDelete` |
| Figer une configuration (aucune modification) | Lock `ReadOnly` |
| *Quelles* configurations sont autorisées (région, SKU, tag) | Policy `deny` |
| Corriger automatiquement l'existant | Policy `modify` / `deployIfNotExists` + remediation |
| Interdire la suppression d'un type de ressource partout | Policy `denyAction` |

**Tags**
- Paires nom/valeur sur ressources, RG et abonnements, **pas** sur les management groups.
- **50 max** par ressource, RG ou abonnement (au-delà : une valeur JSON). Nom 512 caractères, valeur 256 (compte de stockage : nom **128**). Certaines ressources : 15 tags max (DNS, Automation…).
- Caractères interdits dans le nom : `<` `>` `%` `&` `\` `?` `/`. Nom insensible à la casse, valeur sensible à la casse. Stockés **en clair** : rien de sensible.
- **Non hérités** : un tag sur un RG ou un abonnement ne descend pas sur les ressources → Policy *Inherit a tag from the resource group (if missing)* (modify) + remediation.
- Droits : écriture sur la ressource (Contributor) **ou** `Microsoft.Resources/tags/write` (**Tag Contributor**, sans accès à la ressource).
- Les tags servent à filtrer et grouper les coûts (*Cost analysis* > *Group by* tag).
```bash
az tag update --resource-id <id> --operation Merge --tags env=prod   # Merge | Replace | Delete
az group update -n rg-app --tags env=prod costCenter=CC42            # remplace les tags du RG
```

**Groupes de ressources**
- Une ressource appartient à **un seul** RG ; le RG a une région (où sont stockées ses métadonnées), ses ressources peuvent être ailleurs.
- Supprimer le RG supprime tout son contenu (`az group delete -n rg --yes`). Un RG ne se renomme pas.
- Un RG **ne se déplace pas** vers un autre abonnement : on déplace ses ressources. Tags, rôles et policies du RG ne suivent pas.

**Déplacer des ressources (RG ou abonnement)**
- Abonnements source et cible **actifs**, dans le **même tenant Entra** ; resource provider **enregistré** dans l'abonnement cible ; quotas suffisants.
- Droits : `Microsoft.Resources/subscriptions/resourceGroups/moveResources/action` sur le RG source, `.../resourceGroups/write` sur le RG cible.
- **L'ID de ressource change** (scripts, tableaux de bord, alertes à mettre à jour). La **région ne change pas** (changer de région = **Azure Resource Mover**).
- RG source et cible **verrouillés** pendant l'opération (jusqu'à **4 h**) : pas de création, modification ni suppression ; les ressources continuent de tourner.
- Inter-abonnements : la ressource et ses dépendances (VM + disques + NIC…) doivent être dans le même RG et partir **ensemble**. Seules les ressources parentes se déplacent (les enfants suivent).
- Les **attributions de rôle** sur la ressource déplacée **ne suivent pas** (à recréer).
- Bloquants : lock `ReadOnly` sur la source ou la cible, policy `deny` dans la cible (`RequestDisallowedByPolicy`), type non supporté (voir *move-support-resources*).
```bash
az resource invoke-action --action validateMoveResources --ids <source-rg-id> --request-body '{...}'
az resource move --destination-group rg2 --ids <id1> <id2> [--destination-subscription-id <sub>]
```

**Abonnements**
- Un abonnement fait confiance à **un seul** tenant Entra ; c'est une frontière de facturation, de quotas et d'accès.
- Le transférer vers un **autre tenant** : toutes les **attributions de rôle et rôles personnalisés sont supprimés définitivement**, les managed identities cassées, les objets Azure Policy perdus, les access policies Key Vault à refaire. Prérequis : Owner direct (sans groupe ni PIM).
- Transférer la **facturation** (*billing ownership*) est une opération distincte.
- Un **nouvel abonnement** atterrit sous le *Tenant Root Group* (ou le MG par défaut configuré).

**Management groups**
- **10 000** MG par tenant ; **6 niveaux** de profondeur max (sans compter la racine ni le niveau abonnement) ; un seul parent par MG ou abonnement.
- *Tenant Root Group* : ID = ID du tenant, ne se déplace pas et ne se supprime pas ; **personne** n'y a accès par défaut (élévation du Global Administrator).
- RBAC et Policy affectés à un MG s'héritent sur tous les abonnements en dessous. Budgets possibles à la portée MG. Pas de locks ni de tags sur un MG.
- Déplacer un abonnement : écriture MG + attribution de rôles sur l'abonnement (Owner) et écriture sur l'ancien et le nouveau parent (Owner, Contributor ou Management Group Contributor). Pas de droit requis sur la racine.
- La hiérarchie est mise en cache jusqu'à 30 min dans ARM.

**Coûts : budgets, alertes, Advisor**
- **Budgets** (Cost Management) : portées **MG, abonnement, RG** (et portées de facturation EA/MCA) ; période mensuelle, trimestrielle ou annuelle ; date d'expiration.
  - Seuils en % du budget sur le coût **réel** (*Actual*) ou **prévu** (*Forecasted*) ; **5 seuils et 5 e-mails** max par budget.
  - **Action group** possible (abonnement et RG seulement) → runbook Automation, Function, Logic App, webhook.
  - Un budget **n'arrête rien** : les ressources continuent de tourner.
  - Données de coût disponibles sous **8–24 h**, budgets évalués **toutes les 24 h** : l'alerte n'est pas temps réel. Nouvel abonnement : jusqu'à 48 h avant les fonctions Cost Management.
  - Droits : Owner, Contributor ou **Cost Management Contributor** pour créer ; Reader ou Cost Management Reader pour voir.
- **Cost alerts** : budget, crédit (Azure Prepayment, EA), quota de département (EA), plus les alertes d'**anomalie** de coût.
- **Cost analysis** : vues par service, RG, région, **tag** ; coût réel vs amorti ; prévisions ; exports planifiés vers un compte de stockage.
- **Azure Advisor** (gratuit) : 5 catégories — **Reliability, Security, Performance, Cost, Operational excellence**. Côté coûts : VM sous-utilisées (redimensionner/arrêter), réservations, savings plans, ressources inutilisées. Statuts : *Postponed*, *Dismissed*, *Completed*. Accès : Owner, Contributor ou Reader.
  - **Configuration** (*Advisor* > *Configuration*) : onglet *Resources* (inclure/exclure des abonnements ou RG) et **VM/VMSS right sizing** (seuil de CPU moyen par abonnement : filtre les recommandations de redimensionnement). Modifier ces règles exige d'être **Owner de l'abonnement** ; effet sous **24 h** (comme pour les nouvelles ressources).
  - **Advisor alerts** : chaque nouvelle recommandation écrit un événement dans l'**activity log** (catégorie *Recommendation*) → alerte filtrée par **catégorie, niveau d'impact ou type de recommandation**, avec un **action group**. Disponible seulement pour les recommandations **High Availability (Reliability), Performance et Cost** (pas Security).
  - Export des recommandations en **CSV ou PDF** ; **Advisor score** par catégorie.

### Commandes à reconnaître (récap)

| Tâche | Azure CLI | PowerShell |
|---|---|---|
| Créer un user | `az ad user create` | `New-MgUser` |
| Créer un groupe / ajouter un membre | `az ad group create` / `az ad group member add` | `New-MgGroup` / `New-MgGroupMember` |
| Inviter un externe | — | `New-MgInvitation` |
| Attribuer un rôle Azure | `az role assignment create` | `New-AzRoleAssignment` |
| Lister les attributions | `az role assignment list` | `Get-AzRoleAssignment` |
| Créer un rôle custom | `az role definition create` | `New-AzRoleDefinition` |
| Affecter une policy | `az policy assignment create` | `New-AzPolicyAssignment` |
| Remédier | `az policy remediation create` | `Start-AzPolicyRemediation` |
| Poser un lock | `az lock create` | `New-AzResourceLock` |
| Taguer | `az tag update` / `az resource tag` | `Update-AzTag` |
| Créer/supprimer un RG | `az group create` / `az group delete` | `New-AzResourceGroup` / `Remove-AzResourceGroup` |
| Déplacer | `az resource move` | `Move-AzResource` |
| Créer un MG / y placer un abonnement | `az account management-group create` / `... subscription add` | `New-AzManagementGroup` / `New-AzManagementGroupSubscription` |
| Budget | `az consumption budget create` | `New-AzConsumptionBudget` |

## Mind map
```mermaid
mindmap
  root((Identités et gouvernance))
    Entra ID
      Utilisateurs
        Member ou Guest
        Restauration 30 jours
      Groupes
        Dynamique exige P1
        Device en Security seulement
      Licences
        Par groupe sans imbrication
        Usage location requis
      B2B et SSPR
        Guest Inviter
        Writeback exige P1
    Azure RBAC
      Rôles intégrés
        Owner fait tout
        Contributor sans attribution
        UAA et RBAC Admin
      Portées
        MG abonnement RG ressource
        Héritage vers le bas
      Deny assignment prioritaire
    Gouvernance
      Azure Policy
        Deny bloque le nouveau
        Modify plus remediation
        Exclusion ou exemption
      Locks
        CanNotDelete
        ReadOnly bloque les POST
      Tags
        Cinquante maximum
        Non hérités
      Management groups six niveaux
    Coûts
      Budgets notifient seulement
      Action group pour agir
      Advisor cinq catégories
```

## Cheat codes
- **« O-C-R-U »** = Owner (tout), Contributor (tout sauf droits), Reader (voir), UAA (droits seulement). → Qui peut *attribuer* ? Owner, UAA, RBAC Administrator.
- **« Entra gère les gens, RBAC gère les ressources »** → licences, groupes, invités, mots de passe = rôle Entra ; VM, RG, stockage = rôle Azure.
- **« GA + bouton = UAA à la racine »** → un Global Administrator n'a rien sur Azure tant qu'il n'a pas basculé *Access management for Azure resources*.
- **« L'héritage coule vers le bas comme l'eau »** → une attribution au RG couvre ses ressources, jamais l'abonnement.
- **« Deny d'abord, puis la somme »** → deny assignment évalué en premier ; sinon union des rôles.
- **« NotActions n'est pas un non »** → il soustrait d'un rôle, il ne bloque pas un autre rôle.
- **« Policy = QUOI, RBAC = QUI, Lock = PAS TOUCHE »** → choisis l'outil selon la question.
- **« Deny protège demain, Remediation répare hier »** → l'existant se corrige avec `modify`/`deployIfNotExists` + remediation task.
- **« D-AM-D-A »** = ordre d'évaluation : Disabled → Append/Modify → Deny → Audit (puis AINE/DINE après le RP).
- **« Exclusion = hors périmètre, Exemption = dérogation tracée »** (Waiver ou Mitigated).
- **« Tags ne descendent pas »** → propager un tag du RG = Policy Modify.
- **« ReadOnly casse les POST »** → `listKeys`, start/restart VM, scale, move : tout échoue.
- **« Un lock bloque tout le RG »** → un CanNotDelete sur une ressource empêche de supprimer le RG entier.
- **« Déplacer = nouvel ID, même région, rôles perdus »**.
- **« Changer de tenant = RBAC à la poubelle »**.
- **« Un budget aboie, il ne mord pas »** → il notifie ; pour agir, action group + automatisation.
- **« Pas d'usage location, pas de licence directe »** (en group-based : celle du tenant).
- **« Groupe dans un groupe = pas de licence »** (group-based licensing ignore l'imbrication).

## Pièges d'examen
- Donner **Contributor** à quelqu'un qui doit attribuer des rôles ou poser un lock : faux, il faut Owner ou User Access Administrator (RBAC Administrator pour les rôles seulement).
- Penser qu'un **Global Administrator** a automatiquement accès aux abonnements : non, il doit élever son accès.
- Répondre « rôle Azure » pour réinitialiser des mots de passe ou attribuer des licences : ce sont des **rôles Entra**.
- Choisir un **groupe Microsoft 365** pour des devices dynamiques : impossible, Security uniquement.
- Vouloir rendre un groupe existant *role-assignable*, ou créer un groupe role-assignable **dynamique** : impossible.
- Attribuer une licence à un groupe parent en pensant couvrir les **groupes imbriqués** : non.
- Activer SSPR pour **deux groupes** dans le portail : un seul groupe ; crée un groupe qui imbrique les deux.
- Croire qu'un admin peut utiliser les **questions de sécurité** pour SSPR (two-gate), ou que le **writeback** marche sans Entra Connect/Cloud Sync et P1/Business Premium.
- Croire qu'un lock **ReadOnly** sur un compte de stockage bloque l'écriture de blobs : non, il bloque le plan de contrôle (dont `listKeys`).
- Vouloir poser un lock ou un tag sur un **management group** : impossible.
- Croire qu'un tag de RG se propage, qu'une Policy `deny` corrige l'existant, ou oublier la **remediation task** après `modify`/`deployIfNotExists`.
- Confondre `audit` (propriétés de la ressource) et `auditIfNotExists` (ressource liée manquante).
- Modifier dans Entra un utilisateur **synchronisé** depuis AD DS : la modification se fait on-prem.
- Oublier que déplacer une ressource **change son ID** et ne change **pas sa région**.
- Croire qu'on peut déplacer un **RG** vers un autre abonnement, ou des ressources entre deux **tenants**.
- Croire qu'un **budget** arrête les VM tout seul, ou que l'alerte est instantanée.
- Croire qu'un rôle custom avec `DataActions` peut être attribué à un **MG**.
- Être prévenu des nouvelles recommandations Advisor : **Advisor alert** (activity log + action group), pas un budget ; et modifier les règles de right sizing exige **Owner** de l'abonnement.

## Lab guidé

**Objectif** (60–90 min) : manipuler users/groupes, rôle custom + attribution à un RG, policy *deny* puis *modify* + remediation, locks, budget. **Prérequis** : abonnement personnel (compte gratuit ou pay-as-you-go) dont tu es Owner, Azure Cloud Shell en **Bash**. **Coût estimé** : ≈ 0 € (compte de stockage LRS vide, managed identity, policies, locks et budgets gratuits). Pense au **nettoyage** (étape 8).

**Étape 0 — Variables et RG (2 min)**
```bash
SUB=$(az account show --query id -o tsv)
LOC=westeurope
RG=rg-az104-lab01
az group create -n $RG -l $LOC --tags env=lab costCenter=CC-104
RG_ID=$(az group show -n $RG --query id -o tsv)
```
Résultat attendu : JSON du RG avec `provisioningState: Succeeded` et les deux tags.

**Étape 1 — Utilisateur et groupe Entra (10 min)**
Sur un compte gratuit, tu es Global Administrator de l'annuaire par défaut. En tenant d'entreprise sans rôle Entra, lis seulement les commandes et passe à l'étape 2 (on utilisera une managed identity comme principal).
```bash
DOMAIN=$(az rest --method get --url https://graph.microsoft.com/v1.0/domains \
  --query "value[?isDefault].id" -o tsv)
az ad user create --display-name "Lab User1" --user-principal-name labuser1@$DOMAIN \
  --password 'Lab-Passw0rd-2027!' --force-change-password-next-sign-in true
az rest --method patch --url https://graph.microsoft.com/v1.0/users/labuser1@$DOMAIN \
  --body '{"usageLocation":"FR","department":"Data"}'
az ad group create --display-name grp-lab-operators --mail-nickname grp-lab-operators
USER_ID=$(az ad user show --id labuser1@$DOMAIN --query id -o tsv)
GRP_ID=$(az ad group show --group grp-lab-operators --query id -o tsv)
az ad group member add --group grp-lab-operators --member-id $USER_ID
az ad group member list --group grp-lab-operators --query "[].userPrincipalName" -o tsv
```
Résultat attendu : `labuser1@<domaine>` listé comme membre.
- Portail (lecture) : *Entra ID* > *Groups* > *New group* (*Dynamic User* grisé sans P1 ; *Microsoft Entra roles can be assigned to the group* proposé seulement à la création) ; *Entra ID* > *Password reset* (*Properties* : None/Selected/All).

**Étape 2 — Rôle personnalisé + attribution à la portée RG (15 min)**
```bash
az identity create -g $RG -n id-lab-fallback        # principal de secours, gratuit
MI_ID=$(az identity show -g $RG -n id-lab-fallback --query principalId -o tsv)
cat > role.json <<EOF
{
  "Name": "Lab Storage Reader Plus",
  "IsCustom": true,
  "Description": "Read storage accounts and manage tags in the lab RG",
  "Actions": [
    "Microsoft.Resources/subscriptions/resourceGroups/read",
    "Microsoft.Storage/storageAccounts/read",
    "Microsoft.Resources/tags/*"
  ],
  "NotActions": [],
  "DataActions": ["Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read"],
  "NotDataActions": [],
  "AssignableScopes": ["$RG_ID"]
}
EOF
az role definition create --role-definition @role.json
PRINCIPAL=${GRP_ID:-$MI_ID}; PTYPE=$([ -n "$GRP_ID" ] && echo Group || echo ServicePrincipal)
az role assignment create --assignee-object-id $PRINCIPAL --assignee-principal-type $PTYPE \
  --role "Lab Storage Reader Plus" --scope $RG_ID
az role assignment list --scope $RG_ID -o table
```
Résultat attendu : le rôle apparaît (si erreur « role not found », attends 1–2 min : propagation). L'attribution est listée avec la portée du RG.
- Vérifie l'**accès effectif** : portail > RG > *Access control (IAM)* > **Check access** > choisis `labuser1` → il hérite du rôle via le groupe. Ouvre aussi l'onglet **Deny assignments** (vide).
- Observe : `labuser1` n'a **rien** au niveau abonnement (`az role assignment list --assignee $USER_ID --all --include-groups -o table`).

**Étape 3 — Policy deny : tag obligatoire (15 min)**
```bash
az policy assignment create --name req-costcenter --display-name "Require costCenter tag" \
  --policy 871b6d14-10aa-478d-b590-94f262ecfa99 --scope $RG_ID \
  --params '{"tagName":{"value":"costCenter"}}'
sleep 600   # ~5 min d'application, parfois plus
SA=stlab$RANDOM$RANDOM
az storage account create -n $SA -g $RG -l $LOC --sku Standard_LRS --kind StorageV2
```
Résultat attendu : échec `RequestDisallowedByPolicy` (le tag du RG n'est pas hérité !). Si la création passe, l'affectation n'était pas encore active : supprime le compte et réessaie quelques minutes plus tard.
```bash
az storage account create -n $SA -g $RG -l $LOC --sku Standard_LRS --kind StorageV2 \
  --tags costCenter=CC-104
SA_ID=$(az storage account show -n $SA -g $RG --query id -o tsv)
az policy assignment delete --name req-costcenter --scope $RG_ID
```
Résultat attendu : compte créé avec le seul tag `costCenter` (pas de tag `env`).

**Étape 4 — Policy modify + remediation : hériter du tag du RG (15 min)**
```bash
DEF=ea3f2387-9b95-492a-a190-fcdc54f7b070   # Inherit a tag from the resource group if missing
az policy definition show --name $DEF --query "policyRule.then.details.roleDefinitionIds"
az policy assignment create --name inherit-env --display-name "Inherit env tag from RG" \
  --policy $DEF --scope $RG_ID --params '{"tagName":{"value":"env"}}' \
  --mi-system-assigned --location $LOC --identity-scope $RG_ID --role Contributor
az policy state trigger-scan --resource-group $RG          # quelques minutes
az policy state list --resource-group $RG --query "[?policyAssignmentName=='inherit-env'].{res:resourceId,state:complianceState}" -o table
az policy remediation create --name rem-env --policy-assignment inherit-env --resource-group $RG
az policy remediation show --name rem-env --resource-group $RG --query provisioningState
az resource show --ids $SA_ID --query tags
```
Résultat attendu : la première commande renvoie l'ID du rôle Contributor (`b24988ac-…`), sinon utilise le rôle renvoyé dans `--role`. Le compte est `NonCompliant`, puis la remédiation passe à `Succeeded` et les tags contiennent `env: lab`.

**Étape 5 — Locks (10 min)**
```bash
az lock create --name lock-nodelete --lock-type CanNotDelete --resource-group $RG
az storage account delete -n $SA -g $RG --yes          # attendu : échec ScopeLocked
az lock create --name lock-ro --lock-type ReadOnly -g $RG \
  --resource-name $SA --resource-type Microsoft.Storage/storageAccounts
az storage account keys list -n $SA -g $RG             # attendu : échec (POST bloqué)
az storage account update -n $SA -g $RG --tags env=lab costCenter=CC-104 owner=me   # attendu : échec
az lock delete --name lock-ro -g $RG --resource-name $SA --resource-type Microsoft.Storage/storageAccounts
az lock delete --name lock-nodelete -g $RG
az lock list -g $RG -o table                            # attendu : vide
```
Résultat attendu : messages `ScopeLocked` tant que les verrous existent, toi Owner compris.

**Étape 6 — Budget avec alertes (10 min)**
Portail (le plus simple) : RG > *Budgets* > *Add* → montant **5**, *Reset period* Monthly, expiration fin juillet 2027 ; alertes **Actual 80 %** et **Forecasted 100 %**, ton e-mail. Ou en CLI via l'API REST :
```bash
START=$(date -u +%Y-%m-01)
az rest --method put \
  --url "$RG_ID/providers/Microsoft.Consumption/budgets/bdg-lab?api-version=2023-05-01" \
  --body "{\"properties\":{\"category\":\"Cost\",\"amount\":5,\"timeGrain\":\"Monthly\",
  \"timePeriod\":{\"startDate\":\"${START}T00:00:00Z\",\"endDate\":\"2027-07-31T00:00:00Z\"},
  \"notifications\":{\"actual80\":{\"enabled\":true,\"operator\":\"GreaterThanOrEqualTo\",\"threshold\":80,
  \"thresholdType\":\"Actual\",\"contactEmails\":[\"toi@example.com\"]},
  \"forecast100\":{\"enabled\":true,\"operator\":\"GreaterThan\",\"threshold\":100,
  \"thresholdType\":\"Forecasted\",\"contactEmails\":[\"toi@example.com\"]}}}}"
az consumption budget list --resource-group $RG -o table
```
Résultat attendu : budget `bdg-lab` listé. Version d'API `2023-05-01` *(à vérifier ; en cas d'erreur, utilise le portail)*. Sur un abonnement de moins de 48 h, Cost Management peut ne pas être encore disponible.
- Bonus (2 min) : *Cost Management* > *Cost analysis* > *Group by* : *Tag* `costCenter` ; `az advisor recommendation list --category Cost -o table`.

**Étape 7 — Interpréter (5 min)** : pourquoi l'étape 3 a échoué alors que le RG portait `costCenter` (tags non hérités) ? Comment la remédiation a-t-elle modifié le compte (managed identity de l'affectation + Contributor) ? Qu'aurait-elle donné sous lock ReadOnly (échec) ? `az resource list -g $RG -o table` ne doit montrer que le compte de stockage et la managed identity.

**Étape 8 — Nettoyage (obligatoire, 5 min)**
```bash
az lock list -g $RG -o table                                  # doit être vide, sinon az lock delete
az rest --method delete --url "$RG_ID/providers/Microsoft.Consumption/budgets/bdg-lab?api-version=2023-05-01"
az policy assignment delete --name inherit-env --scope $RG_ID
az role assignment delete --scope $RG_ID --role "Lab Storage Reader Plus"
az group delete -n $RG --yes
az role definition delete --name "Lab Storage Reader Plus"
az ad group delete --group grp-lab-operators
az ad user delete --id labuser1@$DOMAIN                       # restaurable 30 jours
rm -f role.json
az group exists -n $RG                                        # attendu : false
```
Résultat attendu : `false`, plus de rôle custom (`az role definition list --custom-role-only true -o table` vide), user dans *Deleted users* (purge auto après 30 jours, ou *Delete permanently*).

## Questions d'entraînement

**Q1** — *Objectif : Interpret access assignments*
User1 is assigned the Reader role on Subscription1 and the Contributor role on RG1 (in Subscription1). User1 is also a member of Group1, which is assigned the Virtual Machine Contributor role on VM2 in RG2. What can User1 do?
- A. Delete VM2 and create a storage account in RG2
- B. Create a storage account in RG1 and restart VM2
- C. Assign the Reader role to another user on RG1
- D. Create a storage account in RG2

<details><summary>Réponse</summary>

**B.** RBAC est additif : Contributor sur RG1 permet de créer un compte de stockage dans RG1 ; Virtual Machine Contributor (via Group1) permet de gérer VM2, donc de la redémarrer.
- A : VM Contributor permet de supprimer VM2, mais rien n'autorise la création d'un compte de stockage dans RG2 (seulement Reader hérité).
- C : Contributor ne peut pas attribuer de rôles (`Microsoft.Authorization/*/write` exclu).
- D : sur RG2, User1 n'a que Reader (hérité) + VM Contributor limité à VM2.
</details>

**Q2** — *Objectif : Manage built-in Azure roles*
The help desk must be able to grant other users access to resources in RG1, but only by assigning the Reader or Virtual Machine Contributor roles. Help desk members must not be able to modify resources. Which role should you assign at RG1, following the principle of least privilege?
- A. Owner
- B. User Access Administrator
- C. Role Based Access Control Administrator with a condition
- D. Contributor

<details><summary>Réponse</summary>

**C.** RBAC Administrator gère les attributions de rôles sans gérer les ressources, et une **condition** peut limiter les rôles attribuables (Reader, VM Contributor).
- A : Owner peut aussi modifier les ressources, trop de droits.
- B : UAA peut attribuer n'importe quel rôle, Owner compris : pas de restriction.
- D : Contributor ne peut pas attribuer de rôles.
</details>

**Q3** — *Objectif : Assign roles at different scopes / Configure management groups*
Your tenant has 40 subscriptions. Twelve of them belong to the finance department. The finance auditors group must be able to read all resources in the finance subscriptions, including subscriptions created later for finance. What should you do with the least administrative effort?
- A. Assign the Reader role to the group on each of the twelve subscriptions
- B. Move the finance subscriptions into a management group and assign the Reader role to the group at that management group
- C. Assign the Reader role to the group at the Tenant Root Group
- D. Create an Azure Policy initiative that grants Reader access

<details><summary>Réponse</summary>

**B.** Une attribution au management group est héritée par tous ses abonnements, y compris ceux ajoutés ensuite au MG.
- A : fonctionne mais demande 12 attributions et ne couvre pas les futurs abonnements automatiquement.
- C : donnerait accès aux 40 abonnements, trop large.
- D : Azure Policy ne donne pas d'accès ; c'est le rôle de RBAC.
</details>

**Q4** — *Objectif : Implement and manage Azure Policy*
All resources in RG1 must have a `Department` tag that matches the tag on RG1. Several existing resources don't have the tag. Which two actions should you perform? Each correct answer presents part of the solution. (Choose two.)
- A. Assign the *Inherit a tag from the resource group if missing* policy to RG1
- B. Assign the *Require a tag on resources* policy with the deny effect
- C. Create a remediation task for the policy assignment
- D. Apply a CanNotDelete lock to RG1
- E. Run `az tag update --operation Merge` on RG1

<details><summary>Réponse</summary>

**A et C.** La policy *Inherit a tag…* (effet **modify**, avec managed identity) corrige les ressources créées ou mises à jour ; la **remediation task** applique la modification aux ressources existantes.
- B : `deny` bloque les nouvelles ressources sans tag mais ne corrige pas l'existant, et n'apporte pas la valeur du RG.
- D : un lock n'a aucun rapport avec les tags.
- E : taguer le RG ne propage rien aux ressources (tags non hérités).
</details>

**Q5** — *Objectif : Implement and manage Azure Policy (ordering)*
A user creates a resource in a scope with several policy assignments. Put the policy effects in the order Azure Policy evaluates them for a Resource Manager mode request.
1. `deny`
2. `deployIfNotExists` (after the resource provider returns success)
3. `disabled`
4. `audit`
5. `append` and `modify`

<details><summary>Réponse</summary>

**3 → 5 → 1 → 4 → 2.** `disabled` décide d'abord si la règle s'applique ; `append`/`modify` peuvent changer la requête (et éviter un deny) ; `deny` passe avant `audit` pour éviter une double journalisation ; `auditIfNotExists`/`deployIfNotExists` s'exécutent après la réponse OK du resource provider, car ils regardent des ressources liées.
- Mettre `deny` en premier serait faux : un `modify` pourrait rendre la requête conforme.
- Mettre `deployIfNotExists` avant la création n'a pas de sens : la ressource liée se déploie une fois la ressource principale créée.
</details>

**Q6** — *Objectif : Configure resource locks*
A ReadOnly lock is applied to storage account st1. Which two operations will fail? (Choose two.)
- A. Uploading a blob to an existing container by using a SAS token
- B. Listing the storage account access keys by using `az storage account keys list`
- C. Reading the storage account properties in the Azure portal
- D. Changing the redundancy of st1 from LRS to ZRS
- E. Deleting a blob by using Microsoft Entra authentication and the Storage Blob Data Contributor role

<details><summary>Réponse</summary>

**B et D.** Le lock protège le plan de contrôle : `listKeys` est un POST bloqué, et changer la redondance est une modification de la ressource.
- A et E : opérations du **plan de données** (endpoint `blob.core.windows.net`), non concernées par les locks.
- C : la lecture reste autorisée (ReadOnly ≈ Reader).
</details>

**Q7** — *Objectif : Apply and manage tags on resources* (série Yes/No, sans retour en arrière)
RG1 has the tag `CostCenter=CC42`. No policy is assigned. For each statement, select Yes or No.
1. A virtual machine created in RG1 automatically receives the `CostCenter=CC42` tag.
2. A user assigned the Tag Contributor role on RG1 can add a tag to a VM in RG1 without being able to resize the VM.
3. You can apply 60 tags to a storage account in RG1.

<details><summary>Réponse</summary>

**1 : No. 2 : Yes. 3 : No.**
1. Les tags ne sont pas hérités ; il faudrait une policy *Inherit a tag…*.
2. Tag Contributor donne `Microsoft.Resources/tags/*` sans accès en écriture à la ressource elle-même.
3. Limite : 50 paires nom/valeur par ressource (au-delà, regrouper plusieurs valeurs dans un JSON).
</details>

**Q8** — *Objectif : Manage subscriptions / Manage resource groups*
You plan to move VM1, its managed disk, and its NIC from RG1 in Subscription1 to RG5 in Subscription2. Both subscriptions are in the same Microsoft Entra tenant. Which statement is true?
- A. VM1 keeps the same resource ID after the move
- B. VM1 is moved to the region of RG5
- C. The role assignments scoped to VM1 must be re-created after the move
- D. You can move only VM1; the disk and NIC follow automatically

<details><summary>Réponse</summary>

**C.** Les attributions de rôle sur une ressource déplacée ne suivent pas : elles deviennent orphelines et sont à recréer.
- A : l'ID change (abonnement et RG font partie de l'ID).
- B : un déplacement ne change jamais la région (pour ça : Azure Resource Mover).
- D : en inter-abonnements, la VM et ses dépendances (disques, NIC) doivent être déplacées **ensemble** dans la même opération ; seules les ressources enfants (extensions) suivent automatiquement.
</details>

**Q9** — *Objectif : Manage licenses in Microsoft Entra ID / Create users and groups*
You must automatically license all users whose department is Sales. Group SalesAll is an assigned security group that contains the nested groups SalesEU and SalesUS. The tenant has Microsoft Entra ID P1. What should you do?
- A. Assign the license to SalesAll
- B. Create a security group with dynamic user membership `user.department -eq "Sales"` and assign the license to it
- C. Create a Microsoft 365 group with dynamic device membership and assign the license to it
- D. Assign the license to SalesAll and enable *Include nested groups*

<details><summary>Réponse</summary>

**B.** Un groupe dynamique users (P1) suit automatiquement l'attribut `department`, et le group-based licensing licencie ses membres directs.
- A : le group-based licensing ignore les groupes imbriqués ; les membres de SalesEU/SalesUS ne seraient pas licenciés.
- C : un groupe Microsoft 365 ne peut pas avoir de règle device, et on licencie des users, pas des devices.
- D : cette option n'existe pas.
</details>

**Q10** — *Objectif : Manage costs by using alerts, budgets, and Azure Advisor recommendations*
You create a monthly budget of 1,000 EUR on Subscription1. When forecasted spending reaches 100 % of the budget, the development VMs must be deallocated automatically. What should you configure?
- A. A budget alert with an email recipient only
- B. A budget alert on forecasted cost that triggers an action group running an Automation runbook
- C. An Azure Advisor cost recommendation
- D. A spending limit on the subscription

<details><summary>Réponse</summary>

**B.** Un budget ne fait que notifier ; pour agir, l'alerte (ici sur le coût **prévu**) déclenche un **action group** qui lance un runbook, une Function ou une Logic App qui désalloue les VM.
- A : un e-mail ne désalloue rien.
- C : Advisor recommande (ex. redimensionner) mais n'agit pas sur un seuil de budget.
- D : la spending limit existe sur certaines offres (crédits) et désactive l'abonnement entier : elle ne cible pas les VM de dev et ne se règle pas sur un budget.
</details>

**Q11** — *Objectif : Manage external users*
Your company must collaborate only with users from fabrikam.com. Only the user Admin2, who has no administrative role, must be able to send invitations. Which two actions should you perform? (Choose two.)
- A. In *Collaboration restrictions*, allow invitations only to fabrikam.com
- B. Set *Guest invite settings* to *Only users assigned to specific admin roles can invite guest users*, and assign Admin2 the Guest Inviter role
- C. Assign Admin2 the Owner role on the subscription
- D. Configure a Conditional Access policy for guests
- E. Set *Guest user access* to *Guest users have the same access as members*

<details><summary>Réponse</summary>

**A et B.** La liste autorisée limite les domaines invitables ; restreindre les invitations aux rôles admin puis donner **Guest Inviter** (rôle Entra) à Admin2 lui permet d'inviter sans autre privilège.
- C : Owner est un rôle Azure, il ne donne aucun droit d'inviter dans Entra.
- D : l'accès conditionnel contrôle la connexion, pas qui peut être invité.
- E : ce réglage concerne ce que voient les invités dans l'annuaire, et il élargit leurs droits.
</details>

**Q12** — *Objectif : Configure self-service password reset (SSPR)*
SSPR is enabled for all users with one required method, and security questions are among the allowed methods. The tenant uses a custom domain. Admin1 holds the User Administrator role. Which statement is true for Admin1?
- A. Admin1 can reset the password by answering security questions only
- B. Admin1 must use two methods and cannot use security questions
- C. Admin1 cannot use SSPR because administrators are always excluded
- D. Admin1 uses the same policy as other users

<details><summary>Réponse</summary>

**B.** Les comptes avec un rôle d'administrateur Entra (User Administrator compris) subissent la stratégie **two-gate** : deux méthodes, questions de sécurité interdites. Elle s'applique ici car le tenant a un domaine personnalisé.
- A et D : la stratégie des utilisateurs (1 méthode, questions) ne s'applique pas aux admins.
- C : les admins sont activés pour SSPR par défaut (on peut le désactiver via `AllowedToUseSspr`), ils ne sont pas exclus d'office.
</details>

## Auto-test
1. Alice a Reader sur l'abonnement et Contributor sur `rg-app`. Peut-elle supprimer une VM de `rg-app` ? Et une VM d'un autre RG ?
<details><summary>Réponse</summary>Oui dans <code>rg-app</code> (RBAC additif, Contributor y suffit). Non ailleurs : elle n'a que Reader hérité de l'abonnement.</details>

2. Il faut que toute ressource sans tag `costCenter` récupère celui de son RG, y compris les ressources existantes. Quoi faire ?
<details><summary>Réponse</summary>Affecter la Policy <em>Inherit a tag from the resource group if missing</em> (effet Modify, avec managed identity) puis lancer une <strong>remediation task</strong> pour l'existant.</details>

3. Pourquoi l'attribution **directe** d'une licence échoue-t-elle pour un nouvel utilisateur ?
<details><summary>Réponse</summary>Son attribut <strong>Usage location</strong> n'est pas renseigné. (En group-based licensing, un utilisateur sans usage location reçoit celle du tenant.)</details>

4. Un Owner essaie de supprimer un RG qui porte un verrou CanNotDelete. Résultat ?
<details><summary>Réponse</summary>Échec. Le verrou s'applique à tout le monde ; il doit d'abord supprimer le lock (il en a le droit en tant qu'Owner).</details>

5. Quel prérequis de licence pour les groupes dynamiques et pour le password writeback SSPR ?
<details><summary>Réponse</summary>Microsoft Entra ID <strong>P1</strong> (ou P2) dans les deux cas (P1 pour chaque membre unique des groupes dynamiques) ; le writeback est aussi inclus dans Microsoft 365 Business Premium et demande Entra Connect ou Cloud Sync.</details>

## Sources
- Guide d'étude AZ-104 : https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104
- Users et groupes : https://learn.microsoft.com/en-us/entra/fundamentals/users-restore · https://learn.microsoft.com/en-us/entra/identity/users/users-bulk-add · https://learn.microsoft.com/en-us/entra/identity/users/groups-dynamic-membership · https://learn.microsoft.com/en-us/entra/identity/role-based-access-control/groups-concept
- Licences : https://learn.microsoft.com/en-us/entra/fundamentals/licensing · https://learn.microsoft.com/en-us/microsoft-365/admin/manage/manage-group-licenses
- B2B : https://learn.microsoft.com/en-us/entra/external-id/external-collaboration-settings-configure
- SSPR : https://learn.microsoft.com/en-us/entra/identity/authentication/concept-sspr-howitworks · https://learn.microsoft.com/en-us/entra/identity/authentication/concept-sspr-policy · https://learn.microsoft.com/en-us/entra/identity/authentication/concept-sspr-licensing · https://learn.microsoft.com/en-us/entra/identity/authentication/tutorial-enable-sspr · https://learn.microsoft.com/en-us/entra/identity/authentication/how-to-authentication-methods-manage
- Azure RBAC : https://learn.microsoft.com/en-us/azure/role-based-access-control/overview · https://learn.microsoft.com/en-us/azure/role-based-access-control/rbac-and-directory-admin-roles · https://learn.microsoft.com/en-us/azure/role-based-access-control/elevate-access-global-admin · https://learn.microsoft.com/en-us/azure/role-based-access-control/deny-assignments · https://learn.microsoft.com/en-us/azure/role-based-access-control/custom-roles · https://learn.microsoft.com/en-us/azure/role-based-access-control/transfer-subscription
- Azure Policy : https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-basics · https://learn.microsoft.com/en-us/azure/governance/policy/concepts/assignment-structure · https://learn.microsoft.com/en-us/azure/governance/policy/concepts/exemption-structure · https://learn.microsoft.com/en-us/azure/governance/policy/how-to/remediate-resources · https://learn.microsoft.com/en-us/azure/governance/policy/how-to/get-compliance-data · https://learn.microsoft.com/en-us/cli/azure/policy/assignment
- Locks, tags, déplacements : https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/lock-resources · https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-resources · https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-policies · https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/move-resource-group-and-subscription
- Management groups : https://learn.microsoft.com/en-us/azure/governance/management-groups/overview
- Coûts : https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets · https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/cost-mgt-alerts-monitor-usage-spending · https://learn.microsoft.com/en-us/azure/advisor/advisor-overview
- Advisor (configuration, alertes) : https://learn.microsoft.com/en-us/azure/advisor/advisor-get-started · https://learn.microsoft.com/en-us/azure/advisor/advisor-alerts-portal
