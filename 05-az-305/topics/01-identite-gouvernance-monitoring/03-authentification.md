# Authentification : Conditional Access, ID Protection, passwordless, auth hybride — AZ-305
> Fiche détaillée du sujet « Authentification » de la mind map de [01 — Identité, gouvernance et monitoring](../01-identite-gouvernance-monitoring.md). Domaine officiel : **Design identity, governance, and monitoring solutions (25–30 %)** — *Design authentication and authorization solutions* : Recommend an authentication solution.

## L'essentiel en 5 lignes

- **Principe : la protection monte avec la licence.** **Security defaults** (gratuit), **Conditional Access** (**P1**, contexte), **ID Protection** (**P2**, risque).
- Conditional Access : **report-only** d'abord, **break-glass exclus**, déploiement par phases jusqu'aux policies de risque, **240 policies** au plus par tenant.
- Résister au phishing : **passkeys FIDO2**, **Windows Hello for Business**, **CBA**, imposés par les **authentication strengths** de Conditional Access.
- Hybride : **PHS** par défaut ; **PTA** pour appliquer immédiatement état du compte et horaires AD ; **AD FS** si fédération imposée.
- Activer **PHS en plus** de PTA ou AD FS (secours, leaked credentials) ; une carte à puce ne justifie plus AD FS (**Entra CBA**).

> Prérequis AZ-104 : [Microsoft Entra ID (utilisateurs, groupes, licences, SSPR)](../../../04-az-104/topics/01-identites-gouvernance/01-entra-id.md). Les identités (B2B, External ID, synchro) sont dans [04 — Identités](04-identites.md) ; les managed identities et l'accès aux ressources dans [05 — Autorisation](05-autorisation.md).

## Point de départ : security defaults

| Élément | Détail |
|---|---|
| Coût | **Gratuit**, toutes éditions |
| Activés d'office | Tenants créés **à partir du 22 octobre 2019** |
| Ce qu'ils imposent | Enregistrement MFA pour tous ; **MFA pour 14 rôles d'administration** (+ 2) ; MFA pour l'accès au portail Azure, Azure CLI, PowerShell et Entra admin center ; **blocage de la legacy authentication** ; blocage du **device code flow** (tous les nouveaux tenants depuis le 1er juillet 2026) |
| Méthodes | Microsoft Authenticator (notifications) ou jetons OATH TOTP |
| Délai d'enregistrement | Le délai de grâce de 14 jours a été supprimé le **29 juillet 2024** |
| Limites | **Aucune personnalisation** (pas d'exclusion d'app, pas de lieu de confiance) ; comptes de synchro exclus |
| Incompatibilité | Security defaults et Conditional Access **ne se combinent pas** : créer des policies CA impose de les désactiver |

Quand le recommander : petite organisation, **Entra ID Free**, « protéger au coût minimal ». Dès qu'une exigence parle d'**exception**, de **lieu**, d'**appareil conforme** ou d'**app précise** → Conditional Access (P1). Microsoft recommande deux comptes d'urgence **cloud-only** Global Administrator.

## Conditional Access : contrôler l'accès selon le contexte (P1)

### Le modèle
- Une policy = **assignations** (utilisateurs/groupes/rôles ou **workload identities** ; ressources cibles ; conditions : risque, plateformes, **named locations**, client apps, filtre d'appareils) → **contrôles** (bloquer, ou accorder avec MFA, **authentication strength**, appareil conforme, hybrid joined, app approuvée, app protection policy, terms of use) + **session** (sign-in frequency, persistance du navigateur, Defender for Cloud Apps, token protection).
- Évaluation **après** l'authentification primaire ; toutes les policies applicables s'additionnent (un bloc l'emporte).

### Règles de conception (plan de déploiement Microsoft)

| Règle | Pourquoi |
|---|---|
| **Exclure les comptes d'urgence (break-glass)** de toutes les policies | Ne jamais se verrouiller hors du tenant |
| Remplacer les comptes de service par des **managed identities** | Les service principals **ne sont pas visés** par les policies « utilisateurs » → **Conditional Access for workload identities** |
| Cibler **All resources** plutôt qu'une liste d'apps | Les nouvelles apps sont couvertes ; **filter for applications** pour cibler par attribut |
| **Une policy par ensemble d'apps aux mêmes exigences** | Moins de policies, limite de **240 par tenant** (tous états confondus) |
| **Report-only** au moins une semaine, puis On | Mesurer l'impact ; workbook **Insights and Reporting** (P1 + sign-in logs dans Log Analytics) |
| Outil **What If** | Dépanner : quelles policies s'appliquent à tel utilisateur dans tel contexte |
| **Named locations** | Bloquer les pays d'où personne ne se connecte ; lieux de confiance |
| **Protected actions** | Exiger une MFA fraîche ou résistante au phishing pour modifier une policy CA, etc. |
| Convention de nommage, restauration | Les policies supprimées restent restaurables **30 jours** (soft delete) |

Rôles : **Conditional Access Administrator** (créer et modifier, rôle le moins privilégié), **Security Reader** (lecture).

### Phases recommandées

| Phase | Policies | Licence |
|---|---|---|
| 1 — Fondations | **Bloquer la legacy authentication** ; sécuriser l'**enregistrement des infos de sécurité** ; **MFA résistante au phishing** pour les rôles privilégiés | P1 |
| 2 — Authentification forte pour tous | MFA pour tous les utilisateurs ; MFA pour les **invités** ; **app approuvée / app protection policy** sur mobile ; MFA pour joindre un appareil | P1 |
| 3 — Risque et durcissement | Policies **user risk** et **sign-in risk** ; **token protection** ; **restreindre le device code flow** ; bloquer l'**authentication transfer** ; accès admin depuis des postes privilégiés (PAW) | P2 pour le risque, P1 sinon |

## ID Protection : réagir au risque de connexion (P2)

### Ce qu'il détecte
- Analyse de très nombreux signaux (Entra, comptes Microsoft, Xbox) pour calculer :
  - **Sign-in risk** (risque de la connexion, en temps réel) : adresse IP anonyme, **password spray**, voyage impossible, token anormal…
  - **User risk** (probabilité que le compte soit compromis) : **leaked credentials** (identifiants fuités), risque cumulé de connexions.
- Rapports : **risk detections**, **risky sign-ins**, **risky users** ; export via diagnostic settings d'Entra ID (Log Analytics, Storage, Event Hubs), Microsoft Graph, connecteur **Sentinel**.
- **Leaked credentials** pour les comptes hybrides exige **Password Hash Sync**.
- Certaines détections dépendent de licences Defender (Defender for Cloud Apps, Office 365, Endpoint ; couvertes par Microsoft 365 E5).

### Policies de risque recommandées

| Policy | Niveau | Contrôle |
|---|---|---|
| **User risk** | **High** | **Require risk remediation** : changement de mot de passe sécurisé après MFA, ou révocation des sessions pour un utilisateur passwordless (impose authentication strength et sign-in frequency « Every time ») |
| **Sign-in risk** | **Medium et High** | **MFA** (authentication strength) + sign-in frequency « Every time » ; pour les utilisateurs passwordless : strength *Passwordless MFA* ou *Phishing-resistant MFA* |

- Ne **jamais combiner** user risk et sign-in risk dans la même policy.
- Prérequis à l'auto-remédiation : utilisateurs **déjà enregistrés en MFA** ; pour les comptes synchronisés, **password writeback** activé. Sinon : blocage et intervention d'un admin.
- Les **policies de risque « legacy »** configurées dans ID Protection sont **retirées depuis le 1er octobre 2026** : les risk policies se configurent **dans Conditional Access**.
- Préversion : contrôle **Require identity verification** (Verified ID) comme remédiation du risque.

### Licences ID Protection

| Fonction | Free | P1 | P2 / Entra Suite |
|---|---|---|---|
| Policies de risque (via CA) | Non | Non | **Oui** |
| Rapport risky users | Partiel (medium/high, sans détail) | Partiel | Complet |
| Rapport risk detections | Non | Partiel | Complet |
| Policy d'enregistrement MFA | Non | Non | Oui |
| Notifications, weekly digest, API Graph complète | Non | Non | Oui |

Workload identities risquées : licence **Workload Identities Premium**. Rôles : Security Administrator (complet), Security Operator (rejeter ou confirmer le risque), Security Reader (lecture).

## Supprimer le mot de passe : passkeys et méthodes résistantes au phishing

### Méthodes et résistance au phishing

| Méthode | Phishing-resistant | Quand |
|---|---|---|
| **Passkeys device-bound** : clé de sécurité FIDO2, **Microsoft Authenticator** | Oui | Clés matérielles recommandées pour les **comptes privilégiés** et les secteurs très régulés |
| **Passkeys synchronisées** (iCloud Keychain, Google Password Manager) | Oui | La plupart des utilisateurs ; **pas d'attestation** possible |
| **Windows Hello for Business** | Oui | Postes Windows dédiés |
| **Certificate-based authentication (CBA)** | Oui | Smart cards, PIV/CAC ; fonctionne nativement avec PHS et PTA, **sans AD FS** |
| Authenticator (notification avec number matching), OATH, SMS, voix | Non | MFA de base ; SMS/voix à éviter |

- Contrôle via les **passkey profiles** de la policy des méthodes d'authentification : exiger l'**attestation** exclut les passkeys synchronisées.
- Chiffres publiés par Microsoft pour les passkeys : 99 % des utilisateurs s'enregistrent, connexion **14 fois plus rapide** (3 s contre 69 s), 95 % de réussite contre 30 % pour le mot de passe + MFA.
- Imposer : **authentication strengths** dans Conditional Access (*Multifactor authentication*, *Passwordless MFA*, *Phishing-resistant MFA*, ou personnalisée) ; P1.

### SSO
- **SSO Entra ID** via enterprise applications : SAML, OpenID Connect / OAuth 2.0, password-based, linked ; gratuit.
- **Seamless SSO** : SSO pour des postes **joints au domaine mais pas Entra (hybrid) joined**, avec PHS ou PTA ; préférer des postes Entra joined ou hybrid joined (Primary Refresh Token).

## Password Hash Sync : le choix hybride par défaut

| Caractéristique | Détail |
|---|---|
| Principe | Hash du hash du mot de passe AD synchronisé vers Entra ID ; la validation se fait **dans le cloud** |
| Fréquence | Synchronisation des changements de mot de passe environ **toutes les 2 minutes** |
| Infrastructure | **Aucune** en plus de l'outil de synchro (Connect Sync ou Cloud Sync) |
| Panne on-prem | Les utilisateurs **continuent de se connecter** |
| Débloque | **Leaked credentials** (ID Protection), **Entra Domain Services** (exige PHS) |
| Limites | Compte désactivé dans AD : jusqu'à **30 minutes** de délai ; état **verrouillé** ou **expiré** et **horaires de connexion** non appliqués |

Microsoft recommande d'activer PHS **quelle que soit** la méthode choisie : secours (bascule manuelle) si PTA ou AD FS tombent, et rapport d'identifiants fuités. Exception à connaître : « les hashs ne doivent jamais quitter l'on-prem » → PTA **sans** PHS, en acceptant de perdre ces deux bénéfices.

## Pass-through Authentication : appliquer l'état du compte AD à la connexion

| Caractéristique | Détail |
|---|---|
| Principe | Le mot de passe est **validé par un DC on-prem** via des agents d'authentification |
| Agents | Un ou plusieurs ; **trois recommandés** pour la haute disponibilité ; connexions **sortantes uniquement**, **pas dans le réseau périmétrique (DMZ)** |
| Applique immédiatement | Compte **désactivé**, **verrouillé**, **expiré**, **mot de passe expiré**, **horaires de connexion** (*sign-in hours*) |
| Dépendance | Si les agents ou les DC sont indisponibles, **personne ne se connecte** ; bascule vers PHS **manuelle** |
| MFA, CA, ID Protection | Fonctionnent (les fonctions cloud s'appliquent après la validation du mot de passe) |

### Fédération (AD FS), troisième option
- Infrastructure : **au moins 2 serveurs AD FS + 2 Web Application Proxy** en DMZ, certificat TLS, ports entrants depuis Internet, supervision **Connect Health**.
- Justifications encore valables : **MFA tierce exigeant la fédération**, solution d'authentification tierce, connexion avec **sAMAccountName** (DOMAIN\user), exigences multisites.
- Sortir de la fédération : **staged rollout** (bascule de groupes pilotes vers PHS ou PTA) puis conversion des domaines.

## Authentifier une application

| Exigence | Choix | Pourquoi pas les autres |
|---|---|---|
| Ajouter la connexion à une app **App Service / Functions** sans code | **Built-in authentication (« Easy Auth »)** : fournisseurs Entra, Google, Facebook, X, GitHub, Apple (préversion), **tout fournisseur OpenID Connect** ; middleware séparé du code, HTTPS forcé, **token store** | MSAL dans le code seulement pour les scénarios complexes |
| Site web : utilisateur non authentifié | **302** vers la page de connexion (recommandé) | — |
| API : appel non authentifié | **401** (ou 403 / 404) | Une redirection 302 casse les clients d'API |
| Isoler production et slots de test | **Une app registration par slot** | Permissions partagées entre environnements |
| App multi-tenant, API exposée | **App registration** (un service principal par tenant), scopes OAuth 2.0, app roles | — |
| Autoriser par rôle dans l'app | Lire les **claims/roles** du jeton | Easy Auth **authentifie** mais n'**autorise** pas par défaut |
| App Azure qui appelle Storage, SQL, Key Vault | **Managed identity** (voir [05 — Autorisation](05-autorisation.md)) | Secret à stocker et faire tourner |
| Pipeline ou charge hors Azure | **Workload identity federation** (voir [04 — Identités](04-identites.md)) | Secret client exposé |

## Tableaux de comparaison / de décision

### Exigence → solution d'authentification

| Exigence | Réponse | Licence |
|---|---|---|
| MFA pour tous, coût nul, aucune exception | **Security defaults** | Free |
| MFA sauf depuis le réseau de l'entreprise ; appareil conforme ; bloquer des pays | **Conditional Access** + named locations / compliant device | P1 |
| Forcer le changement de mot de passe si identifiants fuités ; MFA si connexion risquée | **ID Protection** + risk policies dans CA | P2 |
| Admins : méthode résistante au phishing | **Authentication strength** *Phishing-resistant MFA* (clés FIDO2, WHfB, CBA) | P1 |
| Utilisateurs sans mot de passe, la majorité sur smartphones personnels | **Passkeys** (synchronisées ou Authenticator) | Free (méthode) |
| Exiger l'attestation des authentificateurs | Passkey profile avec **attestation** (exclut les synchronisées) | — |
| Smart cards PIV sans AD FS | **Entra CBA** | Free |
| Comptes de service qui se connectent avec un mot de passe | Remplacer par **managed identities** ; CA for workload identities | Workload Identities Premium pour CA des SP |

### Authentification hybride

| Exigence | PHS | PTA | AD FS |
|---|---|---|---|
| Effort minimal, aucune infra en plus | **Oui** | Agents (3) | Fermes AD FS + WAP |
| Connexion possible si l'on-prem est en panne | **Oui** | Non (bascule manuelle vers PHS) | Non |
| Leaked credentials (ID Protection) | **Oui** | Seulement si PHS activé en plus | Seulement si PHS activé en plus |
| Compte désactivé / verrouillé appliqué immédiatement | Non (≤ 30 min pour désactivé) | **Oui** | **Oui** |
| Horaires de connexion AD | Non | **Oui** | Oui |
| MFA tierce exigeant la fédération, sAMAccountName | Non | Non | **Oui** |
| Ports entrants depuis Internet | Non | Non (sortant) | **Oui** (WAP) |
| Entra Domain Services | **Requis** | PHS requis en plus | PHS requis en plus |

## Pièges d'examen
- **Security defaults + Conditional Access** : impossible ensemble ; « une exception pour un lieu » exclut les security defaults.
- **Risk-based CA avec P1** : faux, les conditions de risque exigent **P2** (ou Entra Suite) ; Conditional Access seul = P1.
- **Policies de risque dans ID Protection** : legacy, retirées depuis le 1er octobre 2026 → les configurer dans Conditional Access.
- **Policy CA « All users »** sans exclure les **break-glass** : risque de verrouillage total, toujours les exclure.
- **Service principal non bloqué** par une policy « All users » : normal, il faut Conditional Access for workload identities.
- **PTA « pour survivre à une panne de l'AD »** : c'est l'inverse, PTA dépend des DC ; c'est PHS qui survit.
- **AD FS pour les smart cards** : plus nécessaire, Entra CBA fonctionne avec PHS et PTA.
- **Agent PTA en DMZ** ou ouverture de ports entrants : non, agent sortant uniquement, sur le réseau interne.
- **Passkeys synchronisées + attestation exigée** : incompatible, les passkeys synchronisées ne supportent pas l'attestation.
- **Easy Auth = autorisation** : faux, elle authentifie ; l'app doit vérifier rôles et claims.

## Questions flash
1. Quelle licence pour une policy Conditional Access qui exige la MFA quand la connexion est à risque moyen ?
<details><summary>Réponse</summary>

**Entra ID P2** (ou Entra Suite) : les conditions de risque viennent d'ID Protection. Conditional Access sans risque = P1.
</details>

2. Combien de policies Conditional Access au maximum par tenant ?
<details><summary>Réponse</summary>

**240**, tous états confondus (On, Off, report-only).
</details>

3. Quelle configuration Microsoft recommande-t-il pour la user risk policy ?
<details><summary>Réponse</summary>

Niveau **High** → **Require risk remediation** (changement de mot de passe sécurisé après MFA, ou révocation de session pour un utilisateur passwordless).
</details>

4. Quels prérequis pour que les utilisateurs synchronisés puissent s'auto-remédier d'un risque utilisateur ?
<details><summary>Réponse</summary>

Être **enregistrés en MFA** au préalable et avoir le **password writeback** activé.
</details>

5. Pourquoi une policy CA ciblant « All users » ne bloque-t-elle pas un script qui utilise un service principal ?
<details><summary>Réponse</summary>

Les service principals ne sont pas visés par les policies utilisateurs : il faut **Conditional Access for workload identities**, ou mieux, une managed identity.
</details>

6. Quelle méthode d'authentification hybride applique les horaires de connexion AD ?
<details><summary>Réponse</summary>

**Pass-through Authentication** (aussi AD FS) ; PHS ne les applique pas.
</details>

7. Combien d'agents PTA Microsoft recommande-t-il, et où les placer ?
<details><summary>Réponse</summary>

**Trois**, sur le réseau interne (connexions **sortantes** seulement), **pas en DMZ**.
</details>

8. Pourquoi activer PHS même quand on a choisi PTA ?
<details><summary>Réponse</summary>

Secours (bascule manuelle) en cas de panne on-prem et rapport **leaked credentials** d'ID Protection ; PHS est aussi exigé par Entra Domain Services.
</details>

9. Les security defaults sont-ils activés pour un tenant créé en 2024 ?
<details><summary>Réponse</summary>

**Oui**, ils sont activés d'office pour les tenants créés à partir du 22 octobre 2019 (sauf désactivation).
</details>

10. Quel code HTTP configurer dans Easy Auth pour une API appelée sans jeton ?
<details><summary>Réponse</summary>

**401 Unauthorized** (302 est recommandé pour un site web, pas pour une API).
</details>

## Exemples CLI, PowerShell et Bicep (approfondissement)

Syntaxe de mise en œuvre : utile en lab, rarement demandée telle quelle à l'AZ-305 (examen de conception).

### Conditional Access : contrôler l'accès selon le contexte (P1) — Phases recommandées

```powershell
# Bloquer la legacy authentication en report-only (Microsoft Graph PowerShell)
Connect-MgGraph -Scopes "Policy.ReadWrite.ConditionalAccess"
$params = @{
  displayName = "CA001 - Block legacy authentication"
  state       = "enabledForReportingButNotEnforced"
  conditions  = @{
    users          = @{ includeUsers = @("All"); excludeUsers = @("<id-break-glass-1>","<id-break-glass-2>") }
    applications   = @{ includeApplications = @("All") }
    clientAppTypes = @("exchangeActiveSync","other")
  }
  grantControls = @{ operator = "OR"; builtInControls = @("block") }
}
New-MgIdentityConditionalAccessPolicy -BodyParameter $params
```

### Authentifier une application

```bash
# Activer Easy Auth (Entra ID) en redirigeant les visiteurs non authentifiés
az webapp auth microsoft update -g rg-app -n app-portal \
  --client-id <app-id> --issuer https://login.microsoftonline.com/<tenant-id>/v2.0
az webapp auth update -g rg-app -n app-portal --enabled true \
  --unauthenticated-client-action RedirectToLoginPage --redirect-provider AzureActiveDirectory
```

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — compétence « Recommend an authentication solution » (as of April 17, 2026)
- https://learn.microsoft.com/en-us/entra/fundamentals/security-defaults — contenu des security defaults, tenants depuis le 22/10/2019, device code flow, suppression du délai de 14 jours, incompatibilité avec CA
- https://learn.microsoft.com/en-us/entra/identity/conditional-access/plan-conditional-access — 240 policies, break-glass, workload identities, report-only, What If, phases, protected actions
- https://learn.microsoft.com/en-us/entra/id-protection/overview-identity-protection — détections, rapports, rôles, licences par fonction
- https://learn.microsoft.com/en-us/entra/id-protection/howto-identity-protection-configure-risk-policies — recommandations user risk High / sign-in risk Medium+, Require risk remediation, prérequis MFA et writeback, retrait des policies legacy au 1er octobre 2026
- https://learn.microsoft.com/en-us/entra/identity/authentication/concept-authentication-passwordless — méthodes passwordless, passkeys device-bound vs synchronisées, attestation, statistiques
- https://learn.microsoft.com/en-us/entra/identity/hybrid/connect/choose-ad-authn — PHS, PTA, fédération, recommandation d'activer PHS, CBA, staged rollout, Seamless SSO
- https://learn.microsoft.com/en-us/azure/app-service/overview-authentication-authorization — Easy Auth, fournisseurs, 302/401, token store, une app registration par slot
