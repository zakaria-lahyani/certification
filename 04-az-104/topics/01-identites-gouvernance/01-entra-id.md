# Microsoft Entra ID : utilisateurs, groupes, licences, B2B et SSPR — AZ-104

> Fiche détaillée du sujet « Entra ID » de la mind map de [01 — Identités et gouvernance](../01-identites-gouvernance.md). Domaine officiel : **Manage Azure identities and governance (20–25 %)**, sous-groupe *Manage Microsoft Entra users and groups* : *Create users and groups*, *Manage user and group properties*, *Manage licenses in Microsoft Entra ID*, *Manage external users*, *Configure self-service password reset (SSPR)*. Guide d'étude vérifié le 2026-12-21 (compétences au 17 avril 2026).

## L'essentiel en 5 lignes

- Un utilisateur est **Member** (interne ou synchronisé depuis AD DS) ou **Guest** (B2B) ; supprimé, il reste restaurable **30 jours** avec ses propriétés et licences, puis disparaît de façon irréversible.
- Groupes **Security** (users, devices, service principals, groupes imbriqués) vs **Microsoft 365** (users seulement) ; la membership **dynamique** exige **Entra ID P1** pour chaque membre unique, et la règle **device** n'existe qu'en Security.
- Les licences s'attribuent désormais dans le **Microsoft 365 admin center** (ou Graph) ; le **group-based licensing** ignore les **groupes imbriqués**, et l'attribution directe échoue sans **usage location**.
- B2B : l'invité (`userType = Guest`, UPN avec `#EXT#`) s'authentifie chez **son** fournisseur d'identité ; les *External collaboration settings* règlent qui invite (rôle **Guest Inviter**) et quels domaines sont autorisés ou refusés.
- SSPR : *None / Selected (un seul groupe) / All*, **1 ou 2 méthodes** ; les admins subissent la stratégie **two-gate** (2 méthodes, pas de questions de sécurité) ; le **writeback** vers AD DS exige Entra Connect ou Cloud Sync et **P1/P2** ou Microsoft 365 Business Premium.

## Utilisateurs

### Types d'utilisateurs

| Type | `userType` | Authentification | Exemple |
|---|---|---|---|
| Internal member | Member | Dans ton tenant | Salarié créé dans le cloud ou synchronisé depuis AD DS |
| Internal guest | Guest | Dans ton tenant | Ancien compte « invité » local (cas historique) |
| External member | Member | Dans son tenant d'origine | Utilisateur d'une filiale (organisation multi-tenant) |
| External guest | Guest | Dans son tenant ou IdP d'origine | Partenaire B2B classique |

- `userType` décrit le **niveau de droits par défaut dans l'annuaire** (Member vs Guest), pas l'endroit où la personne s'authentifie.
- Un utilisateur **synchronisé** depuis AD DS (Entra Connect ou Cloud Sync) a AD DS pour source d'autorité : on modifie ses attributs **on-prem**. Supprimé dans Entra alors qu'il existe encore dans le périmètre de synchro, il peut être recréé par la synchro.

### Créer un utilisateur

Rôles minimum : **User Administrator** pour créer un utilisateur, **Guest Inviter** pour inviter un externe, **Privileged Role Administrator** pour attribuer des rôles Entra pendant la création.

Assistant *Users* > *New user* > *Create new user* :
- **Basics** : *User principal name*, *Mail nickname*, *Display name*, *Password* (généré automatiquement ou saisi), *Account enabled* (ex-*Block sign in*, attribut `accountEnabled`).
- **Properties** : *Identity* (dont *User type* Member/Guest), *Job information* (`jobTitle`, `department`, `manager`), *Contact information*, *Parental controls*, *Settings* (**usage location**).
- **Assignments** : jusqu'à **20 groupes ou rôles** à la création, et **une seule** administrative unit.

Contraintes à connaître :
- UPN : **64** caractères max avant le `@`, **48** après, **113** au total.
- Mot de passe cloud : **8 à 256** caractères, 3 types sur 4 (majuscules, minuscules, chiffres, symboles). Par défaut, **pas d'expiration** (les tenants créés avant 2021 ont pu garder 90 jours).
- Smart lockout : verrouillage **1 minute** après **10** échecs (valeurs par défaut).

```bash
az ad user create --display-name "Lab User1" \
  --user-principal-name labuser1@contoso.onmicrosoft.com \
  --password 'Lab-Passw0rd-2027!' --force-change-password-next-sign-in true
az ad user update --id labuser1@contoso.onmicrosoft.com --account-enabled false   # bloquer la connexion
az ad user list --filter "department eq 'Data'" --query "[].userPrincipalName" -o tsv
```

```powershell
Connect-MgGraph -Scopes "User.ReadWrite.All"
$pwd = @{ Password = 'Lab-Passw0rd-2027!'; ForceChangePasswordNextSignIn = $true }
New-MgUser -DisplayName "Lab User1" -UserPrincipalName "labuser1@contoso.onmicrosoft.com" `
  -MailNickname "labuser1" -AccountEnabled -PasswordProfile $pwd -UsageLocation "FR" -Department "Data"
Update-MgUser -UserId "labuser1@contoso.onmicrosoft.com" -PasswordPolicies "DisablePasswordExpiration"
```

- Les modules **MSOnline** et **AzureAD** sont retirés (2025) : on utilise **Microsoft Graph PowerShell** (`*-Mg*`) ou **Microsoft Entra PowerShell**.
- Azure AD B2C n'est plus vendu aux nouveaux clients depuis le **1er mai 2025** (remplacé par Microsoft Entra External ID) : hors sujet pour la gestion des invités B2B.

### Propriétés utiles

| Propriété | Usage à l'examen |
|---|---|
| `usageLocation` | Pays d'usage ; **obligatoire** pour une attribution **directe** de licence |
| `department`, `jobTitle`, `country`, `city` | Critères des règles de groupes dynamiques |
| `manager` | Règle `Direct Reports for "<objectId>"` |
| `accountEnabled` | *Account enabled* (Block sign-in) |
| `userType` | Member / Guest |
| `extensionAttribute1` à `15` | Attributs synchronisés depuis AD DS, utilisables dans les règles |

### Opérations en masse (*Bulk operations*)

- *Users* > *Bulk operations* : **Bulk create**, **Bulk invite** (invités B2B, avec e-mail d'invitation), **Bulk delete**, **Download users**. Côté groupes : *Import members*, *Remove members*, *Download members*.
- Rôle minimum : **User Administrator**.
- CSV de *Bulk create* : colonnes obligatoires `Name [displayName] Required`, `User name [userPrincipalName] Required`, `Initial password [passwordProfile] Required` ; les colonnes ajoutées au modèle sont **ignorées**.
- Bulk create crée des **membres internes** et **n'envoie aucun e-mail** ; pour des externes, c'est *Bulk invite*.
- Une opération en masse est limitée à environ **1 heure** : découper les gros fichiers en lots. Résultats dans *Bulk operation results*.

```powershell
Get-MgUser -Filter "UserType eq 'Member'" -All | Select-Object DisplayName, UserPrincipalName
```

### Supprimer et restaurer

- Suppression : **User Administrator** supprime les non-admins, les Helpdesk Administrators et les autres User Administrators ; **Privileged Authentication Administrator** peut supprimer n'importe qui. Les licences sont **libérées** à la suppression.
- *Deleted users* : suspension **30 jours**, propriétés comprises. À la restauration, les licences reviennent **même s'il n'en reste plus de disponibles** (risque de non-conformité de licences). Rôle : User Administrator.
- Après 30 jours, ou via **Delete permanently** : suppression **irréversible**, même par le support Microsoft.

```bash
az ad user delete --id labuser1@contoso.onmicrosoft.com      # restaurable 30 jours
```

## Groupes

### Security vs Microsoft 365

| | Security | Microsoft 365 |
|---|---|---|
| Usage | Accès aux ressources, rôles Azure, licences, SSPR | Collaboration (boîte partagée, Teams, SharePoint) |
| Membres | Users, devices, service principals, **groupes** (imbrication) | **Users uniquement** (externes possibles) |
| Owners | Users et service principals | Users |
| *Assigned* | Oui | Oui |
| *Dynamic user* | Oui | Oui |
| *Dynamic device* | Oui | **Non** |

- Les groupes **synchronisés** depuis AD DS, les *mail-enabled security groups* et les listes de distribution ne se gèrent pas dans le centre Entra : on passe par AD DS, l'Exchange admin center ou le Microsoft 365 admin center.
- Un groupe Microsoft 365 ou de sécurité cloud supprimé est restaurable **30 jours**.

### Groupes dynamiques (*dynamic membership groups*)

- Licence : **Entra ID P1** (ou Intune for Education) pour **chaque utilisateur unique** membre d'au moins un groupe dynamique. La licence n'a pas besoin d'être attribuée, il faut en **posséder** assez (1 000 users dans des groupes dynamiques = 1 000 licences P1). **Rien** pour les devices.
- **15 000** groupes dynamiques max par tenant.
- **Pas** d'ajout ni de retrait manuel ; une règle vise des users **ou** des devices, jamais les deux ; une règle device ne peut pas utiliser les attributs du propriétaire du device.
- Corps de règle : **3 072** caractères max.
- *Rule builder* : **5 expressions** max, groupes **users** seulement. Zone de texte obligatoire pour les règles device, `Direct Reports`, `-contains`/`-notContains`, la précédence explicite et les expressions complexes.

Syntaxe : `<objet>.<propriété> <opérateur> <valeur>`

| Catégorie | Opérateurs |
|---|---|
| Comparaison | `-eq -ne -startsWith -notStartsWith -endsWith -notEndsWith -contains -notContains -match -notMatch -in -notIn` |
| Dates (`employeeHireDate`) | `-le -ge` |
| Logiques | `-and -or -not` |
| Collections multivaluées | `-any -all` (avec `_`) |

Précédence : comparateurs, puis `-not`, puis `-and`, puis `-or`, puis `-any`/`-all`. Mettre des parenthèses lève toute ambiguïté.

```text
user.department -eq "Sales"
(user.department -eq "Sales") -or (user.country -eq "FR")
(user.objectId -ne null) -and (user.userType -eq "Member")      # tous les membres, sans invités
user.objectId -ne null                                          # tous les users, invités compris
user.assignedPlans -any (assignedPlan.servicePlanId -eq "<guid>" -and assignedPlan.capabilityStatus -eq "Enabled")
Direct Reports for "<objectId du manager>"                      # directs seulement, non combinable
device.deviceOSType -eq "Windows"
device.deviceOwnership -eq "Company"                            # Company / Personal / Unknown
device.deviceTrustType -eq "AzureAD"                            # AzureAD / ServerAD / Workplace
device.objectId -ne null                                        # tous les devices
```

- Attributs device utiles : `deviceOSType`, `deviceOSVersion`, `deviceOwnership`, `deviceTrustType`, `enrollmentProfileName`, `devicePhysicalIds`, `extensionAttribute1` à `15`.
- Attributs personnalisés : `user.extension_<GUID>_<Attr>`.
- L'ancienne préversion `memberOf` est dépréciée (remplacée par « MemberOf Next »).

```bash
az ad group create --display-name grp-lab-operators --mail-nickname grp-lab-operators
az ad group member add --group grp-lab-operators --member-id <objectId-user>
az ad group member list --group grp-lab-operators --query "[].userPrincipalName" -o tsv
```

```powershell
New-MgGroup -DisplayName "grp-sales-dyn" -MailEnabled:$false -MailNickname "grp-sales-dyn" `
  -SecurityEnabled -GroupTypes "DynamicMembership" `
  -MembershipRule 'user.department -eq "Sales"' -MembershipRuleProcessingState "On"
```

### Groupes role-assignable

- Option **Microsoft Entra roles can be assigned to the group** (`isAssignableToRole = true`) : permet d'attribuer des **rôles Entra** à un groupe (Security ou Microsoft 365).
- Choix **à la création seulement**, **immuable** ensuite.
- Membership **Assigned** obligatoire (pas dynamique), **pas d'imbrication** (un groupe role-assignable ne contient pas d'autres groupes).
- **500** groupes role-assignable max par tenant.
- Création par au moins un **Privileged Role Administrator** ; les membres sont gérés par un Privileged Role Administrator ou par les **owners** du groupe. Via Graph, la permission `RoleManagement.ReadWrite.Directory` est requise.
- Changer les identifiants d'un membre (mot de passe, MFA) exige **Privileged Authentication Administrator** : protection contre l'élévation de privilèges.
- Licence **P1** (P2 si on y ajoute PIM). Les groupes on-prem ne sont pas supportés.

## Licences

### Éditions Microsoft Entra ID

| Édition | Ce qu'elle apporte (vu à l'examen) |
|---|---|
| Free | Users, groupes assigned, SSPR *change* pour les users cloud, security defaults, rôles Entra intégrés |
| **P1** | Groupes dynamiques, group-based licensing (à vérifier), Conditional Access, SSPR *reset* et **writeback**, rôles Entra personnalisés, administrative units (pour les admins d'AU) |
| **P2** | P1 + **PIM**, **ID Protection** (risques), access reviews de base |
| **Microsoft Entra ID Governance** | Lifecycle Workflows, access reviews et entitlement management avancés, PIM |
| **Microsoft Entra Suite** | Exige P1 : Private Access, Internet Access, ID Governance, ID Protection, Verified ID premium |

- P1 est inclus dans Microsoft 365 E3/E5, F1/F3, EMS E3 et Microsoft 365 Business Premium ; P2 dans Microsoft 365 E5 et EMS E5.
- Rôles Entra personnalisés : P1 pour chaque utilisateur qui a une attribution custom ; les rôles intégrés sont gratuits.
- Administrative units : P1 pour l'admin de l'AU, Free pour les membres (P1 pour les membres si l'AU est dynamique).
- Si la licence Conditional Access expire, les stratégies restent actives mais ne sont plus modifiables.

### Attribuer des licences

- Depuis 2024, l'attribution aux utilisateurs et groupes se fait dans le **Microsoft 365 admin center** (*Billing* > *Licenses*) ou par Graph ; le centre Entra sert encore à consulter l'état et les erreurs.
- **Attribution directe** : `usageLocation` obligatoire, sinon erreur.

```powershell
Update-MgUser -UserId "labuser1@contoso.onmicrosoft.com" -UsageLocation "FR"
$sku = Get-MgSubscribedSku | Where-Object SkuPartNumber -eq "ENTERPRISEPACK"
Set-MgUserLicense -UserId "labuser1@contoso.onmicrosoft.com" -AddLicenses @{SkuId = $sku.SkuId} -RemoveLicenses @()
Set-MgGroupLicense -GroupId "<groupId>" -AddLicenses @{SkuId = $sku.SkuId} -RemoveLicenses @()
```

### Group-based licensing

- Groupes **Security**, **mail-enabled security** ou **Microsoft 365**.
- Rôle : **License Administrator**, **User Administrator** ou **Groups Administrator**.
- Prérequis de licence : P1 ou une offre qui l'inclut (Microsoft 365 E3, Business Premium ; Office 365 E3/A3) pour chaque utilisateur qui en bénéficie (à vérifier : la page Microsoft 365 actuelle ne mentionne plus ce prérequis).
- **Imbrication non supportée** : seuls les membres **directs** du groupe reçoivent la licence.
- Un utilisateur sans usage location **hérite de celle du tenant**.
- Limites du portail : 20 groupes sélectionnés à la fois ; *Reprocess* sur 20 utilisateurs max à la fois ; listes d'utilisateurs affichées par 999.
- Déplacer un utilisateur entre deux groupes licenciés : **l'ajouter d'abord** au groupe cible, vérifier la licence, puis le retirer de l'ancien (pas d'interruption de service).
- Erreurs typiques et réactions :

| Erreur | Cause | Correction |
|---|---|---|
| Not enough licenses | Plus de licences disponibles | Acheter ou libérer des licences, puis **Reprocess** |
| Conflicting service plans | Deux produits avec des plans incompatibles | Désactiver un plan dans l'une des attributions |
| Other products depend on this license | Dépendance entre plans | Garder le plan requis |
| Usage location isn't allowed | Service indisponible dans le pays | Changer l'usage location |
| Duplicate proxy addresses | Conflit d'adresses Exchange | Corriger les adresses |
| LicenseAssignmentAttributeConcurrencyException | Traitement concurrent | Aucune action, réessai automatique |

- Bouton **Reprocess** : Microsoft 365 admin center > *Billing* > *Licenses* > *Errors & issues* (ou fiche du groupe).

## B2B et SSPR

### Collaboration B2B (utilisateurs externes)

- Invitation : *Invite external user* (portail), **Bulk invite** (CSV), `New-MgInvitation`. Résultat : un objet `Guest` (UPN contenant `#EXT#`) ; statut **PendingAcceptance** tant que l'invitation n'est pas acceptée (*Resend invitation* possible).
- L'invité s'authentifie auprès de **son** fournisseur : tenant Entra, compte Microsoft, Google, Facebook, fédération SAML/WS-Fed, ou **e-mail OTP** (activé par défaut). Les journaux de connexion B2B apparaissent dans **les deux** tenants.
- L'invité reçoit des droits Azure comme n'importe quel principal : via **Azure RBAC** (voir [Azure RBAC](02-azure-rbac.md)).

```powershell
New-MgInvitation -InvitedUserEmailAddress "ana@fabrikam.com" `
  -InviteRedirectUrl "https://myapps.microsoft.com" -SendInvitationMessage:$true
```

**External collaboration settings** (*Entra ID* > *External Identities*), rôle **Global Administrator** ou **External Identity Provider Administrator** :

| Réglage | Valeurs |
|---|---|
| Guest user access | *Same access as members* (le plus large) / *Limited access* (**défaut**) / *Restricted to their own directory objects* (le plus restrictif) |
| Guest invite settings | *Anyone in the organization, including guests and non-admins* (**défaut**) / *Member users and users assigned to specific admin roles* / *Only users assigned to specific admin roles* (User Administrator, **Guest Inviter**) / *No one, including admins* |
| Enable guest self-service sign up via user flows | Oui / Non |
| External user leave settings | Autoriser l'invité à quitter l'organisation (exige des informations de confidentialité renseignées) |
| Collaboration restrictions | Tous domaines / liste **autorisée** / liste **refusée** (l'une ou l'autre, pas les deux) |

- **Guest Inviter** (rôle Entra) : permet d'inviter même quand seuls les rôles admin y sont autorisés.
- **Cross-tenant access settings** : règles **entrantes** et **sortantes** par organisation Entra partenaire (quels users, groupes, applications), et confiance dans le **MFA** et les claims de device du tenant partenaire.
- Interaction : la règle **la plus restrictive** l'emporte. Un domaine bloqué dans *Collaboration restrictions* empêche les **nouvelles** invitations même si le cross-tenant access l'autorise ; les invités existants continuent de fonctionner.

### SSPR (Self-Service Password Reset)

Configuration : *Entra ID* > *Password reset*, rôle minimum **Authentication Policy Administrator**.

| Page | Réglage | Valeurs |
|---|---|---|
| Properties | SSPR enabled | *None* / *Selected* (**un seul groupe** dans le portail, groupes imbriqués pris en compte) / *All* |
| Authentication methods | Number of methods required to reset | **1** ou **2** |
| Registration | Require users to register when signing in | Oui / Non |
| Registration | Days before users are asked to reconfirm | **0 à 730** (0 = jamais) |
| Notifications | Notify users on password resets ; Notify all admins when other admins reset their password | Oui / Non |
| Customization | Lien helpdesk personnalisé | URL ou e-mail |
| On-premises integration | Write back passwords to your on-premises directory ; Allow users to unlock accounts without resetting | Oui / Non |

- Méthodes : Microsoft Authenticator (notification), OATH logiciel, OATH matériel (préversion), SMS, appel vocal, e-mail OTP, questions de sécurité.
- Authenticator + OATH logiciel + OATH matériel comptent pour **une seule** méthode. Avec 1 méthode requise, Authenticator ne peut pas être la seule autorisée ; avec 2, il faut Authenticator + au moins 2 autres méthodes autorisées.
- Depuis le **30 septembre 2025**, les méthodes se gèrent dans la **Authentication methods policy** (fin de la gestion dans les anciennes stratégies MFA/SSPR) ; seules les **questions de sécurité** restent dans la stratégie SSPR.
- **Administrateurs** : stratégie **two-gate** imposée (2 méthodes, **pas** de questions de sécurité). Elle s'applique après **30 jours** d'essai, **ou** dès qu'un domaine personnalisé est configuré, **ou** avec Entra Connect ; sinon one-gate. Les admins sont activés pour SSPR par défaut ; pour l'interdire : `Update-MgPolicyAuthorizationPolicy -AllowedToUseSspr:$false` (effet sous 60 min environ).
- **Invités B2B** : le reset suit la stratégie SSPR de **leur tenant d'origine** ; les comptes Microsoft personnels invités ne peuvent pas utiliser SSPR chez toi.
- **Password writeback** : renvoie le nouveau mot de passe vers AD DS ; exige **Entra Connect** ou **Cloud Sync** et **P1/P2** ou Microsoft 365 Business Premium.

| Fonction SSPR | Licence |
|---|---|
| *Change* de mot de passe (user cloud connaissant son mot de passe) | Free |
| *Reset* (user cloud ayant oublié son mot de passe) | Microsoft 365 Business Standard ou Business Premium, Entra ID P1 ou P2 |
| *Reset/change/unlock* avec writeback (hybride) | Microsoft 365 Business Premium, Entra ID P1 ou P2 |

## Tableaux de comparaison / de décision

**Quel rôle Entra pour quel besoin ?** (moindre privilège)

| Besoin | Rôle Entra |
|---|---|
| Créer des users, gérer leurs propriétés, bulk create | User Administrator |
| Réinitialiser le mot de passe de non-admins | Helpdesk Administrator ou Password Administrator |
| Attribuer des licences | License Administrator |
| Gérer les groupes (y compris licences de groupe) | Groups Administrator |
| Inviter quand c'est restreint aux admins | Guest Inviter |
| Régler les External collaboration settings | External Identity Provider Administrator (ou Global Administrator) |
| Configurer SSPR | Authentication Policy Administrator |
| Créer un groupe role-assignable, attribuer des rôles Entra | Privileged Role Administrator |
| Supprimer ou modifier les identifiants de n'importe quel admin | Privileged Authentication Administrator |

**Quel type de groupe ?**

| Besoin | Choix |
|---|---|
| Licencier automatiquement tous les users d'un département | Security, *Dynamic user* (`user.department -eq "..."`) + group-based licensing |
| Cibler tous les devices Windows d'entreprise | Security, *Dynamic device* |
| Équipe Teams / boîte partagée | Microsoft 365 |
| Attribuer un rôle Entra à une équipe | Security ou M365 **role-assignable**, *Assigned*, créé ainsi dès le départ |
| Donner un rôle Azure à plusieurs personnes | Security (imbrication possible : RBAC est transitif) |
| Activer SSPR pour deux populations | Un seul groupe qui **imbrique** les deux |

**Free, P1 ou P2 ?**

| Fonction demandée | Minimum |
|---|---|
| Groupes dynamiques | P1 |
| Writeback SSPR | P1 (ou Business Premium) |
| Conditional Access | P1 |
| Rôles Entra personnalisés | P1 |
| PIM | P2 (ou ID Governance) |
| ID Protection (risque utilisateur / connexion) | P2 |
| Lifecycle Workflows | ID Governance |

## Pièges d'examen

- Répondre « rôle Azure » (Owner, Contributor) pour créer des utilisateurs, attribuer des licences ou inviter des externes : ce sont des **rôles Entra**.
- Choisir un groupe **Microsoft 365** pour une règle **device** : impossible, Security uniquement.
- Vouloir rendre **role-assignable** un groupe existant, ou créer un groupe role-assignable **dynamique** ou imbriqué : impossible.
- Licencier un groupe parent en pensant couvrir ses **groupes imbriqués** : seuls les membres directs sont licenciés.
- Oublier l'**usage location** pour une attribution directe ; en group-based licensing, c'est celle du tenant qui s'applique.
- Penser que *Bulk create* envoie un e-mail ou crée des invités : il crée des membres internes sans e-mail ; les externes passent par *Bulk invite*.
- Activer SSPR pour **deux groupes** dans le portail : un seul groupe possible ; créer un groupe qui imbrique les deux.
- Croire qu'un admin peut réinitialiser son mot de passe avec des **questions de sécurité**, ou avec une seule méthode quand le tenant a un domaine personnalisé : two-gate.
- Modifier dans Entra un utilisateur **synchronisé** depuis AD DS : la modification se fait on-prem.
- Croire qu'un utilisateur supprimé il y a plus de **30 jours** (ou supprimé définitivement) se restaure, même via le support : non.

## Questions flash

1. Combien de temps un utilisateur supprimé reste-t-il restaurable, et que se passe-t-il pour ses licences ?
<details><summary>Réponse</summary>

30 jours dans *Deleted users*. Ses licences sont restaurées avec lui, même si aucune licence n'est disponible (risque de non-conformité).
</details>

2. Quelle licence faut-il pour 2 000 utilisateurs membres de groupes dynamiques et 500 devices dans un groupe dynamique device ?
<details><summary>Réponse</summary>

2 000 licences Entra ID P1 (une par utilisateur unique, sans obligation de l'attribuer). Aucune licence pour les devices.
</details>

3. Un groupe Microsoft 365 peut-il utiliser une règle `device.deviceOSType -eq "Windows"` ?
<details><summary>Réponse</summary>

Non. Les règles device n'existent que pour les groupes Security.
</details>

4. Quelles sont les trois contraintes d'un groupe role-assignable ?
<details><summary>Réponse</summary>

Option choisie à la création (immuable), membership Assigned uniquement, pas d'imbrication. En plus : 500 par tenant, créé par au moins un Privileged Role Administrator.
</details>

5. Le groupe Sales est licencié ; il contient le groupe Sales-EU. Les membres de Sales-EU sont-ils licenciés ?
<details><summary>Réponse</summary>

Non. Le group-based licensing ne prend en compte que les membres directs. Il faut licencier Sales-EU ou utiliser un groupe dynamique.
</details>

6. Une attribution directe de licence échoue pour un nouvel utilisateur. Cause la plus probable ?
<details><summary>Réponse</summary>

L'attribut `usageLocation` n'est pas renseigné.
</details>

7. Seul Admin2, sans rôle d'administration, doit pouvoir inviter des invités. Que configurer ?
<details><summary>Réponse</summary>

*Guest invite settings* = *Only users assigned to specific admin roles can invite guest users*, et attribuer le rôle Entra **Guest Inviter** à Admin2.
</details>

8. Quel est le niveau par défaut de *Guest user access* ?
<details><summary>Réponse</summary>

*Guest users have limited access to properties and memberships of directory objects* (accès limité). Le plus restrictif est *restricted to their own directory objects*.
</details>

9. SSPR est activé pour tous avec 1 méthode et les questions de sécurité ; le tenant a un domaine personnalisé. Comment un User Administrator réinitialise-t-il son mot de passe ?
<details><summary>Réponse</summary>

Avec deux méthodes, sans questions de sécurité (stratégie two-gate des administrateurs).
</details>

10. Qu'exige le password writeback ?
<details><summary>Réponse</summary>

Microsoft Entra Connect ou Cloud Sync, et une licence Entra ID P1/P2 ou Microsoft 365 Business Premium.
</details>

## Sources

- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences du domaine 1 au 17 avril 2026
- https://learn.microsoft.com/en-us/entra/fundamentals/how-to-create-delete-users — rôles minimum, onglets Basics/Properties/Assignments, droits de suppression
- https://learn.microsoft.com/en-us/entra/fundamentals/users-restore — restauration 30 jours, licences, suppression définitive
- https://learn.microsoft.com/en-us/entra/identity/users/users-bulk-add — colonnes CSV, absence d'e-mail, limite d'une heure
- https://learn.microsoft.com/en-us/entra/identity/users/groups-dynamic-membership — opérateurs, précédence, règles types, attributs device, limites
- https://learn.microsoft.com/en-us/entra/identity/users/groups-create-rule — rule builder (5 expressions), cas de la zone de texte
- https://learn.microsoft.com/en-us/entra/fundamentals/how-to-manage-groups — types de groupes, membres, owners, groupes non gérables dans Entra
- https://learn.microsoft.com/en-us/entra/identity/role-based-access-control/groups-concept — groupes role-assignable (500, immuable, pas d'imbrication)
- https://learn.microsoft.com/en-us/entra/fundamentals/licensing — éditions, licences par fonction, Entra Suite
- https://learn.microsoft.com/en-us/microsoft-365/admin/manage/manage-group-licenses — group-based licensing, rôles, imbrication, Reprocess, erreurs
- https://learn.microsoft.com/en-us/entra/external-id/external-collaboration-settings-configure — Guest user access, Guest invite settings, restrictions, interaction cross-tenant
- https://learn.microsoft.com/en-us/entra/external-id/cross-tenant-access-overview — règles entrantes/sortantes, confiance MFA et device
- https://learn.microsoft.com/en-us/entra/identity/authentication/tutorial-enable-sspr — activation, rôle Authentication Policy Administrator, réglages
- https://learn.microsoft.com/en-us/entra/identity/authentication/concept-sspr-howitworks — méthodes, nombre de méthodes, invités B2B, notifications
- https://learn.microsoft.com/en-us/entra/identity/authentication/concept-sspr-policy — two-gate, longueur de mot de passe, expiration, `AllowedToUseSspr`
- https://learn.microsoft.com/en-us/entra/identity/authentication/concept-sspr-licensing — licences change/reset/writeback
- https://learn.microsoft.com/en-us/entra/identity/authentication/how-to-authentication-methods-manage — migration vers l'Authentication methods policy (30 septembre 2025), questions de sécurité
