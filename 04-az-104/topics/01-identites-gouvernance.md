# 1. Identités et gouvernance — 20–25 %
> AZ-104 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-01)

> Guide d'étude vérifié le 2026-12-20 : compétences **au 17 avril 2026**, inchangées pour ce domaine (le change log ne mentionne aucune modification du domaine 1).

## Le principe
- **En une phrase :** Entra ID dit qui est qui, RBAC qui peut faire quoi et où, Policy et locks ce qui est permis, budgets ce que ça coûte.
- **L'image à retenir :** un immeuble de bureaux. Entra ID est l'accueil qui délivre les badges ; RBAC, les droits d'accès par étage (ils descendent du bâtiment vers chaque bureau) ; Policy, le règlement intérieur ; le lock, un scellé posé sur le mobilier (*CanNotDelete* = on peut s'en servir et le modifier, mais pas le jeter ; *ReadOnly* = on ne touche à rien), que même le directeur doit retirer, et le travail fait avec ce mobilier (plan de données) continue ; le budget, le compteur qui sonne mais ne coupe jamais le courant.
- **La question à se poser à l'examen :** la demande porte-t-elle sur l'annuaire (rôle Entra), sur *qui* agit sur une ressource (RBAC), sur *quelle* configuration est permise (Policy), sur « personne ne supprime » (lock) ou sur l'argent (budget, Advisor) ?

### Arbre de décision

| L'énoncé dit… | Réponse (pourquoi) |
|---|---|
| Créer des users, attribuer des licences, réinitialiser des mots de passe, inviter | Rôle **Entra** : User Admin, License Admin, Helpdesk Admin, Guest Inviter (c'est l'annuaire, pas Azure) |
| Licencier automatiquement tous les users d'un département | Groupe **dynamique** users (P1), Security en général (un groupe Microsoft 365 est aussi possible), + group-based licensing (l'imbrication est ignorée) |
| Gérer les ressources sans pouvoir donner d'accès | **Contributor** (pas de `Microsoft.Authorization` en écriture) |
| Donner des accès sans gérer les ressources, limités à certains rôles | **RBAC Administrator avec condition** (UAA ne restreint rien) |
| Couvrir aussi les futurs abonnements d'un département | Attribution ou policy au **management group** (l'héritage descend) |
| Interdire une région ou une taille de VM | Policy **deny** (bloque le nouveau, ne corrige rien) |
| Corriger l'existant : tag manquant, agent absent | Policy **modify** ou **deployIfNotExists** + **remediation task** |
| Empêcher tout le monde, Owner compris, de supprimer | Lock **CanNotDelete** (posé par Owner ou UAA) |
| Déplacer une ressource vers une autre région | **Azure Resource Mover** (un *move* ne change jamais la région) |
| Rattacher l'abonnement à un autre tenant | **Change directory** : RBAC, rôles custom, identités managées et Key Vault à refaire |
| Faire payer l'abonnement par un autre compte | **Transfer billing ownership** (le tenant reste, sauf case cochée) |
| Plus de vCPU dans une région | **Demande d'augmentation de quota** (Contributor, gratuite) |
| Désallouer des VM quand le coût dépasse un seuil | Budget + **action group** + runbook ou Logic App (le budget seul ne fait que notifier) |
| Être prévenu avant de dépasser, ou savoir quoi redimensionner | Seuil **Forecasted** ; **Advisor** catégorie Cost |
| Policy qui ne doit pas s'appliquer à un RG, sans trace ni date de fin | **`notScopes`** (exclusion de l'affectation) ; avec justification et expiration : **exemption** (*Waiver* ou *Mitigated*) |
| Laisser quelqu'un taguer sans lui donner accès aux ressources | Rôle **Tag Contributor** |
| Figer la configuration d'une ressource (aucune modification, aucune suppression) | Lock **ReadOnly** (plan de contrôle seulement) |

## Fiches détaillées par sujet

- [Microsoft Entra ID : utilisateurs, groupes, licences, B2B et SSPR](01-identites-gouvernance/01-entra-id.md) — types d'utilisateurs, bulk, restauration, groupes dynamiques et role-assignable, éditions et group-based licensing, collaboration externe, SSPR et two-gate
- [Azure RBAC : rôles, portées et deny assignments](01-identites-gouvernance/02-azure-rbac.md) — rôles intégrés (Owner, Contributor, UAA, RBAC Administrator avec conditions), portées et héritage, droits effectifs, deny assignments, élévation d'accès, rôles personnalisés
- [Gouvernance : Azure Policy, locks, tags, abonnements, management groups](01-identites-gouvernance/03-gouvernance.md) — effets et ordre d'évaluation, remédiation, exclusions et exemptions, locks et effets de bord, tags, RG, déplacements, changement de tenant, transfert de facturation, quotas, management groups
- [Coûts : budgets, alertes, action groups et Azure Advisor](01-identites-gouvernance/04-couts.md) — budgets et seuils, action groups pour automatiser, cost alerts et anomalies, Cost analysis et exports, Advisor et ses alertes

## Ce qu'il faut maîtriser

### 1. Utilisateurs et groupes Microsoft Entra
Détail : [Microsoft Entra ID](01-identites-gouvernance/01-entra-id.md).
- **Utilisateurs** : *Member* ou *Guest* (`userType`). Création au portail, `az ad user create` ou `New-MgUser` (MSOnline et AzureAD sont retirés). *Bulk create* (CSV, sans e-mail) crée des membres ; *Bulk invite* invite des externes. Rôle minimum : User Administrator.
- Supprimé = restaurable **30 jours**, licences comprises, puis perdu. Un user **synchronisé** depuis AD DS se modifie **on-prem**.
- **Groupes** : Security (users, devices, service principals, groupes imbriqués) ou Microsoft 365 (users seulement). Membership *Assigned*, *Dynamic user* (Security ou Microsoft 365) ou *Dynamic device* (**Security seulement**).
- **Dynamique** : Entra ID **P1** par utilisateur membre, rien pour les devices ; pas d'ajout manuel ; syntaxe `user.department -eq "Sales"`.
- **Role-assignable** : choisi à la création, *Assigned* seulement, sans imbrication, 500 par tenant, créé par un Privileged Role Administrator.
- **Licences** : Free / **P1** (dynamique, Conditional Access, writeback, rôles Entra custom) / **P2** (PIM, ID Protection) / ID Governance. Attribution dans le **Microsoft 365 admin center** ; usage location obligatoire en direct ; le group-based licensing ignore les groupes imbriqués (**Reprocess** après correction).
- **B2B** : l'invité s'authentifie chez son fournisseur ; *External collaboration settings* : accès des invités (*limited* par défaut), qui invite (rôle **Guest Inviter**), domaines autorisés **ou** refusés.
- **SSPR** : *None / Selected (un seul groupe) / All*, 1 ou 2 méthodes ; admins en **two-gate** (2 méthodes, pas de questions de sécurité) ; writeback = Entra Connect ou Cloud Sync + P1.

### 2. Accès aux ressources Azure (RBAC)
Détail : [Azure RBAC](01-identites-gouvernance/02-azure-rbac.md).
- **Rôle Entra ≠ rôle Azure** : les rôles Entra gèrent l'annuaire, les rôles Azure les ressources. Un Global Administrator n'a rien sur Azure tant qu'il n'a pas activé *Access management for Azure resources* (il reçoit alors UAA à la racine `/`). Les rôles classiques (Co-Admin, Service Admin) sont retirés.
- **Rôles fondamentaux** : Owner (tout), Contributor (tout sauf rôles, locks et affectations de policy), Reader (lecture), User Access Administrator (rôles, locks et affectations de policy), RBAC Administrator (rôles, restreignables par conditions). Rôles de données : *Storage Blob Data …* (`DataActions`).
- **Attribution** = principal + rôle + portée (MG, abonnement, RG, ressource). Attribuer à des **groupes** ; héritage **vers le bas** ; droits **additifs**.
- `NotActions` n'est pas un refus ; seul un **deny assignment** (créé par Azure) bloque, et il est évalué en premier.
- Outils : *Access control (IAM)* > **Check access**, onglets *Role assignments* (*Inherited*) et *Deny assignments*.
- **Rôle custom** : JSON `Actions` / `NotActions` / `DataActions` / `AssignableScopes` (pas `/`, un seul MG, pas de MG si `DataActions`) ; créé par Owner ou UAA.

### 3. Abonnements et gouvernance
Détail : [Gouvernance](01-identites-gouvernance/03-gouvernance.md).
- **Azure Policy** : définition → initiative → affectation (portée, paramètres, `notScopes`) → conformité → remédiation. Les affectations se cumulent, la plus restrictive gagne ; un Owner est bloqué par un `deny`. Affecter une policy demande `Microsoft.Authorization/policyAssignments/write` : **Owner**, **Resource Policy Contributor** ou **UAA**, pas Contributor.
- Effets : `deny` bloque, `audit` journalise, `auditIfNotExists` signale une ressource dont une ressource **liée** manque (exemple : VM sans extension de supervision), sans rien bloquer ; `modify`/`deployIfNotExists` corrigent l'existant via **remediation task** et managed identity. Exclusion = hors périmètre ; exemption = dérogation tracée (*Waiver* ou *Mitigated*). `DoNotEnforce` évalue sans bloquer.
- **Locks** `CanNotDelete` / `ReadOnly` sur abonnement, RG ou ressource (pas MG) : hérités, valables pour tous, plan de contrôle seulement. Posés par Owner ou UAA.
- **Tags** : 50 max, non hérités (Policy *Inherit a tag…* + remédiation), pas sur un MG ; Tag Contributor tague sans toucher la ressource.
- **RG et déplacements** : un RG ne se renomme pas et ne change pas d'abonnement ; un *move* (même tenant) change l'ID, garde la région, perd les attributions de la ressource et verrouille les RG jusqu'à 4 h.
- **Abonnements** :
  - *Change directory* : nouveau tenant, RBAC supprimé, Owner direct requis, transferts bloqués par défaut depuis le 1er mai 2026.
  - *Transfer billing ownership* : change qui paie.
  - **Quotas** : vCPU par région et par famille, demande gratuite.
- **Management groups** : 10 000 par tenant, 6 niveaux sous la racine, un seul parent ; RBAC et Policy descendent sur tous les abonnements.

### 4. Coûts
Détail : [Coûts](01-identites-gouvernance/04-couts.md).
- **Budgets** (MG, abonnement, RG, portées de facturation) : seuils *Actual* ou *Forecasted*, 5 seuils et 5 e-mails ; ils **notifient** seulement. Créés par Owner, Contributor ou Cost Management Contributor.
- Pour **agir** : **action group** (abonnement et RG seulement) → runbook, Function, Logic App, webhook.
- Délais : données sous 8–24 h, évaluation toutes les 24 h, nouvel abonnement sous 48 h.
- **Cost alerts** (budget, crédit et quota de département EA, anomalie) ; **Cost analysis** par service, RG, région, tag ; exports planifiés.
- **Advisor** (gratuit, 5 catégories) : redimensionner ou arrêter les VM sous-utilisées, réservations ; règles de right sizing modifiables par l'Owner de l'abonnement ; **Advisor alerts** (Activity log + action group) pour les catégories **Reliability, Performance et Cost** seulement (ni Security, ni Operational excellence).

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
      Utilisateurs restaurables 30 jours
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
      Héritage vers le bas
      Droits additifs
      Deny assignment prioritaire
    Gouvernance
      Azure Policy
        Deny bloque le nouveau
        Modify plus remediation
        Exclusion ou exemption
      Locks
        CanNotDelete bloque le RG
        ReadOnly bloque les POST
      Tags
        Cinquante maximum
        Non hérités
      Abonnements
        Changer de tenant efface RBAC
        Quotas par région et famille
      Management groups six niveaux
    Coûts
      Budgets notifient seulement
      Action group pour agir
      Advisor cinq catégories
```

## Cheat codes
- **« Entra gère les gens, RBAC gère les ressources »**
  Licences, groupes, invités, mots de passe = rôle Entra ; VM, RG, stockage = rôle Azure.
- **« L'héritage coule vers le bas comme l'eau »**
  Une attribution au RG couvre ses ressources, jamais l'abonnement au-dessus.
- **« NotActions n'est pas un non »**
  Il retire une action d'un rôle, mais un autre rôle peut la redonner ; seul un deny assignment interdit.
- **« Policy = QUOI, RBAC = QUI, Lock = PAS TOUCHE »**
  Choisis l'outil selon la question posée.
- **« Deny protège demain, la remédiation répare hier »**
  L'existant se corrige avec `modify` ou `deployIfNotExists` + remediation task, jamais avec `deny`.
- **« ReadOnly fait de tout le monde un Reader »**
  Et un Reader ne poste rien : `listKeys`, start de VM, scale, *move* échouent ; les données restent accessibles.
- **« Changer de tenant, c'est déménager sans ses clés »**
  Attributions, rôles custom, identités managées, Key Vault et policies restent derrière.
- **« Un budget aboie, il ne mord pas »**
  Il notifie ; pour agir, action group + automatisation.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 30 jours | Restauration d'un user ou d'un groupe supprimé | Un mois de corbeille |
| 15 000 | Groupes dynamiques par tenant | |
| 500 | Groupes role-assignable par tenant ; attributions de rôle par MG | |
| 5 | Expressions max dans le *rule builder* | |
| 1 ou 2 | Méthodes requises pour SSPR (admins : 2, two-gate) | |
| 0 à 730 jours | Reconfirmation des méthodes SSPR (0 = jamais) | Deux ans |
| 5 000 | Attributions par abonnement ; rôles custom par tenant | |
| 50 | Tags par ressource, RG ou abonnement (15 pour certaines ressources) | |
| 512 / 256 / 128 | Longueur nom de tag / valeur / nom sur un compte de stockage | |
| 10 000 et 6 | Management groups par tenant ; niveaux sous la racine | |
| 30 min | Cache de la hiérarchie des MG dans ARM | |
| 4 h | Verrouillage max des RG pendant un *move* | |
| 800 | Déploiements dans l'historique d'un RG | |
| 5 min / 15 min / 24 h | Policy : affectation active / résultat après création / cycle standard | |
| 15 jours | Validité d'une demande de transfert de facturation | |
| 5 et 5 | Seuils et e-mails par budget | |
| 0,01 à 1 000 % | Plage d'un seuil de budget | |
| 8–24 h / 24 h / 48 h | Données de coût / évaluation des budgets / nouvel abonnement | |
| 5 | Catégories Advisor : Reliability, Security, Performance, Cost, Operational excellence | |

## Pièges d'examen
- Donner **Contributor** à quelqu'un qui doit attribuer des rôles ou poser un lock : il faut Owner ou User Access Administrator (RBAC Administrator pour les rôles seulement). Qui peut attribuer ? Owner, UAA, RBAC Administrator.
- Penser qu'un **Global Administrator** a automatiquement accès aux abonnements : non, il doit élever son accès.
- Répondre « rôle Azure » pour réinitialiser des mots de passe ou attribuer des licences : ce sont des **rôles Entra**.
- Choisir un **groupe Microsoft 365** pour des devices dynamiques : impossible, Security uniquement.
- Vouloir rendre un groupe existant *role-assignable*, ou créer un groupe role-assignable **dynamique** : impossible.
- Attribuer une licence à un groupe parent en pensant couvrir les **groupes imbriqués** : non. Et sans usage location, une attribution **directe** échoue (en group-based, celle du tenant s'applique).
- Activer SSPR pour **deux groupes** dans le portail : un seul groupe ; crée un groupe qui imbrique les deux.
- Croire qu'un admin peut utiliser les **questions de sécurité** pour SSPR (two-gate), ou que le **writeback** marche sans Entra Connect/Cloud Sync et P1/Business Premium.
- Oublier que le **deny assignment** est évalué avant toute attribution : même un Owner est bloqué.
- Confondre l'**ordre d'évaluation** Policy : `disabled` → `append`/`modify` → `deny` → `audit` → `manual` → `auditIfNotExists` → `denyAction`, puis `auditIfNotExists` et `deployIfNotExists` après la réponse du resource provider.
- Croire qu'un lock **ReadOnly** sur un compte de stockage bloque l'écriture de blobs : non, il bloque le plan de contrôle (dont `listKeys`).
- Oublier qu'un `CanNotDelete` sur **une** ressource empêche de supprimer **tout son RG**.
- Vouloir poser un lock ou un tag sur un **management group** : impossible.
- Croire qu'un tag de RG se propage, qu'une Policy `deny` corrige l'existant, ou oublier la **remediation task** après `modify`/`deployIfNotExists`.
- Confondre `audit` (propriétés de la ressource) et `auditIfNotExists` (ressource liée manquante) ; ou **exclusion** (hors périmètre, sans trace) et **exemption** (dérogation tracée, *Waiver* ou *Mitigated*).
- Modifier dans Entra un utilisateur **synchronisé** depuis AD DS : la modification se fait on-prem.
- Oublier que déplacer une ressource **change son ID**, ne change **pas sa région** et perd ses attributions de rôle.
- Croire qu'on peut déplacer un **RG** vers un autre abonnement, ou des ressources entre deux **tenants**.
- Confondre *Change directory* (tenant, RBAC supprimé, facturation inchangée) et *Transfer billing ownership* (qui paie) ; oublier que le changement de tenant exige un **Owner direct** (ni groupe, ni PIM).
- Croire qu'un **budget** arrête les VM tout seul, ou que l'alerte est instantanée.
- Croire qu'un rôle custom avec `DataActions` peut être attribué à un **MG**.
- Être prévenu des nouvelles recommandations Advisor : **Advisor alert** (activity log + action group, catégories Reliability, Performance et Cost seulement), pas un budget ; et modifier les règles de right sizing exige **Owner** de l'abonnement.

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
Portail (le plus simple) : RG > *Budgets* > *Add* → montant **5**, *Reset period* Monthly, expiration fin avril 2027 (fin de ta préparation) ; alertes **Actual 80 %** et **Forecasted 100 %**, ton e-mail. Ou en CLI via l'API REST :
```bash
START=$(date -u +%Y-%m-01)
az rest --method put \
  --url "$RG_ID/providers/Microsoft.Consumption/budgets/bdg-lab?api-version=2023-05-01" \
  --body "{\"properties\":{\"category\":\"Cost\",\"amount\":5,\"timeGrain\":\"Monthly\",
  \"timePeriod\":{\"startDate\":\"${START}T00:00:00Z\",\"endDate\":\"2027-04-30T00:00:00Z\"},
  \"notifications\":{\"actual80\":{\"enabled\":true,\"operator\":\"GreaterThanOrEqualTo\",\"threshold\":80,
  \"thresholdType\":\"Actual\",\"contactEmails\":[\"toi@example.com\"]},
  \"forecast100\":{\"enabled\":true,\"operator\":\"GreaterThan\",\"threshold\":100,
  \"thresholdType\":\"Forecasted\",\"contactEmails\":[\"toi@example.com\"]}}}}"
az consumption budget list --resource-group $RG -o table
```
Résultat attendu : budget `bdg-lab` listé. `2023-05-01` est une version supportée de l'API Budgets (la plus récente est `2026-06-01`). Sur un abonnement de moins de 48 h, Cost Management peut ne pas être encore disponible.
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

**B.** Un groupe dynamique users (P1) suit automatiquement l'attribut `department`, et le group-based licensing licencie ses membres directs. Un groupe Security est le choix habituel ; un groupe Microsoft 365 dynamique *users* fonctionnerait aussi, mais C propose une appartenance *device*, impossible pour un groupe M365 et inutile pour licencier des users.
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

**Q13** — *Objectif : Manage subscriptions*
Contoso acquires Fabrikam. You must associate Fabrikam's Azure subscription Sub2 with the Contoso Microsoft Entra tenant. Sub2 contains VMs that use system-assigned managed identities to read secrets from a key vault, and Fabrikam will keep paying for Sub2. Which two statements are true? (Choose two.)
- A. You must use *Transfer billing ownership* to change the tenant
- B. All Azure role assignments and custom roles in Sub2 are permanently deleted
- C. The managed identities must be disabled and re-enabled, and the key vault tenant ID updated
- D. An Owner role inherited from a group is enough to perform the change
- E. Azure Policy assignments in Sub2 are kept

<details><summary>Réponse</summary>

**B et C.** *Change directory* supprime définitivement attributions et rôles personnalisés, casse les managed identities (system-assigned : désactiver puis réactiver) et rend le key vault inaccessible tant que son tenant ID et ses access policies ne sont pas refaits.
- A : *Change directory* suffit et ne change pas qui paie ; le transfert de facturation sert à changer de payeur.
- D : il faut un Owner attribué **directement** (ni via groupe, ni via PIM), présent dans les deux annuaires.
- E : les objets Azure Policy sont perdus ; il faut les exporter puis les réaffecter.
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

6. Une équipe ne peut pas déployer de VM de série D en West Europe : « quota exceeded ». Que faire ?
<details><summary>Réponse</summary>Demander une augmentation du quota vCPU de la famille D dans cette région (<em>Quotas</em> &gt; <em>My quotas</em>, rôle Contributor, gratuit) ; le total régional augmente d'autant. Si la demande est refusée, ouvrir une demande de support.</details>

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
- Abonnements et quotas : https://learn.microsoft.com/en-us/entra/fundamentals/how-subscriptions-associated-directory · https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/billing-subscription-transfer · https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/manage-azure-subscription-policy · https://learn.microsoft.com/en-us/azure/quotas/quotas-overview · https://learn.microsoft.com/en-us/azure/quotas/per-vm-quota-requests
- Coûts : https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets · https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/cost-mgt-alerts-monitor-usage-spending · https://learn.microsoft.com/en-us/azure/advisor/advisor-overview
- Advisor (configuration, alertes) : https://learn.microsoft.com/en-us/azure/advisor/advisor-get-started · https://learn.microsoft.com/en-us/azure/advisor/advisor-alerts-portal
