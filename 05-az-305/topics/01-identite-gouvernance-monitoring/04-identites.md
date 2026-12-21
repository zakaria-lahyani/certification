# Identités : B2B, External ID, Cloud Sync, Connect Sync — AZ-305
> Fiche détaillée du sujet « Identités » de la mind map de [01 — Identité, gouvernance et monitoring](../01-identite-gouvernance-monitoring.md). Domaine officiel : **Design identity, governance, and monitoring solutions (25–30 %)** — *Design authentication and authorization solutions* : Recommend an identity management solution.

## L'essentiel en 5 lignes

- **Principe : chaque population a son annuaire.** Employés et partenaires dans le tenant **workforce**, clients d'une app dans un tenant **externe** (**External ID**).
- Partenaires : **B2B collaboration** (objet invité, ils gardent leurs identifiants) ou **B2B direct connect** (canaux partagés Teams, sans invité).
- **Azure AD B2C** n'est plus vendu aux nouveaux clients depuis le **1er mai 2025** : un nouveau projet client part sur External ID.
- **Cloud Sync** par défaut (forêts déconnectées, agents actifs multiples) ; **Connect Sync** au-delà de **150 000 objets par domaine** ou pour des règles avancées.
- Sans secret : **managed identity** dans Azure, **workload identity federation** hors Azure (GitHub Actions, Kubernetes, autres clouds).

> Prérequis AZ-104 : [Microsoft Entra ID](../../../04-az-104/topics/01-identites-gouvernance/01-entra-id.md). L'authentification (PHS, PTA, CA) est dans [03 — Authentification](03-authentification.md) ; les managed identities et PIM dans [05 — Autorisation](05-autorisation.md) ; access reviews et access packages pour les invités dans [07 — Gouvernance](07-gouvernance.md).

## Choisir le type d'identité

| Population | Où vivent les comptes | Service |
|---|---|---|
| Employés, apps internes | Tenant **workforce** | **Microsoft Entra ID** |
| Employés issus de l'AD on-prem | AD + Entra ID | **Cloud Sync** ou **Connect Sync** |
| Partenaires, fournisseurs, consultants | Leur propre IdP, objet invité chez vous | **B2B collaboration** |
| Collaboration Teams inter-organisations | Leur tenant, pas d'objet invité | **B2B direct connect** |
| Clients d'une app grand public ou B2B | Tenant **externe** | **External ID** (CIAM) |
| Filiales avec leurs propres tenants | Tenants distincts de la même organisation | **Cross-tenant synchronization**, multitenant organization |
| App ou VM Azure vers une ressource Azure | Service principal géré par Azure | **Managed identity** |
| GitHub Actions, Kubernetes, AWS, GCP | IdP externe de confiance | **Workload identity federation** |

## Partenaires : B2B collaboration et B2B direct connect

### B2B collaboration
- Les partenaires sont invités et deviennent des **utilisateurs invités** (objet *guest*) dans le tenant workforce ; ils se connectent avec **leurs propres identifiants** : Entra ID d'une autre organisation, compte Microsoft, Google, Facebook, **one-time passcode par e-mail**, fournisseur SAML/WS-Fed.
- Accès à vos apps, SharePoint, Teams ; vos policies **Conditional Access** s'appliquent (MFA, appareil).
- **Cross-tenant access settings** : paramètres entrants et sortants par organisation partenaire ; **faire confiance à la MFA** et aux appareils conformes du tenant d'origine (évite une double inscription MFA).
- **External collaboration settings** : qui peut inviter, restrictions de domaines (allow/deny list).
- Gouverner le cycle de vie : **entitlement management** (access packages avec **connected organizations**, sponsors, expiration) et **access reviews** des invités, voir [07 — Gouvernance](07-gouvernance.md).
- Facturation des invités : modèle **MAU** via un abonnement Azure lié au tenant.

### B2B direct connect
- Relation de **confiance mutuelle** entre deux tenants Entra, configurée des **deux côtés** dans les cross-tenant access settings.
- **Pas d'objet invité** : l'utilisateur reste dans son tenant.
- Cas d'usage : **canaux partagés Microsoft Teams**.

### Cross-tenant synchronization
- Synchronise automatiquement des utilisateurs d'un tenant source vers un tenant cible (**sens unique**, en tant qu'utilisateurs B2B), sans invitation manuelle.
- Pour une **multitenant organization** (fusion-acquisition, filiales) : collaboration Teams et accès aux apps entre tenants de la même entreprise.
- La synchro inter-tenants **de groupes** relève d'ID Governance (voir [07 — Gouvernance](07-gouvernance.md)).

## Clients d'une application : External ID

### Tenant externe (CIAM)
- Tenant dédié aux **consommateurs et clients professionnels** d'une application, séparé du tenant workforce.
- **Inscription en libre-service**, méthodes : e-mail + mot de passe, **e-mail OTP**, **Google**, **Facebook**, fournisseurs OIDC personnalisés.
- **Branding** de l'expérience (pages de connexion), user flows, attributs personnalisés, extensions d'authentification.
- MFA pour les clients : e-mail OTP, SMS, TOTP, passkey.
- **SSO vers Microsoft 365 non supporté** pour les comptes d'un tenant externe (ce sont des clients, pas des collaborateurs).
- Facturation **MAU**.

### Azure AD B2C
- **Plus vendu aux nouveaux clients depuis le 1er mai 2025** ; les clients existants continuent (produit legacy).
- Pour une nouvelle conception « clients avec comptes sociaux » : **External ID dans un tenant externe**, jamais B2C.

### Workforce ou externe ?

| Question | Workforce (B2B) | Externe (External ID) |
|---|---|---|
| Qui ? | Partenaires, fournisseurs qui travaillent avec vos employés | Clients, consommateurs, utilisateurs d'une app |
| Accès | Apps internes, Microsoft 365, Teams, SharePoint | Votre application publiée |
| Inscription | Invitation (ou libre-service via access packages) | Libre-service |
| Expérience | Celle de votre organisation | **Marque personnalisée** |
| Comptes sociaux | Google, Facebook, OTP | Google, Facebook, OIDC, e-mail |

## Cloud Sync : l'outil de synchronisation recommandé

### Architecture
- **Agents de provisionnement légers** installés sur des serveurs joints au domaine ; la **configuration est stockée et gérée dans le cloud**.
- **Plusieurs agents actifs** simultanément → **haute disponibilité** sans serveur de staging.
- Supporte les **forêts AD déconnectées** (sans connectivité entre elles) : un agent par forêt.
- Synchronisation toutes les **2 minutes** ; **provisionnement à la demande** pour tester un utilisateur.
- Microsoft le présente comme la **direction stratégique** : les nouvelles fonctions arrivent dans Cloud Sync. La doc mentionne une « échéance de migration notifiée » et la possibilité de demander un délai ; un **outil de migration guidée** signale les bloqueurs (ex. synchro des appareils).

### Ce que Cloud Sync sait faire (à jour 2026)
- **PHS**, **password writeback**, **attributs Exchange hybrid**, **directory extensions**, **Seamless SSO**, **synchro des appareils pour le hybrid join**, **group writeback v1**, références entre domaines d'une même forêt.
- **Exclusif à Cloud Sync** : forêts déconnectées, agents actifs multiples, **provisionnement de groupes cloud vers l'AD**, provisionnement à la demande.
- Limites : **150 000 objets par domaine AD**, groupes jusqu'à **50 000 membres**, filtrage par attribut limité.

## Connect Sync : grands volumes et règles avancées

### Architecture
- Serveur **Windows** avec moteur de synchronisation et base SQL ; **un seul serveur actif**, un second en **staging mode** (bascule **manuelle**).
- Base **SQL Server Express LocalDB** limitée à 10 Go, soit environ 100 000 objets ; au-delà, **SQL Server complet**.
- Supervision : **Connect Health**.

### Ce qui impose encore Connect Sync

| Besoin | Pourquoi |
|---|---|
| **Plus de 150 000 objets par domaine** | Cloud Sync plafonne à 150 000 ; Connect Sync sans limite pratique documentée |
| Groupes de **50 000 à 250 000 membres** | Cloud Sync : 50 000 |
| **Règles de synchro avancées** (Synchronization Rules Editor), filtrage complexe par attribut | Non supporté ou limité dans Cloud Sync |
| **Références inter-forêts** (manager dans une autre forêt), **fusion d'attributs** de plusieurs sources, réconciliation | Connect Sync seulement |
| **Configurer PTA ou AD FS** depuis l'assistant | Avec Cloud Sync, PTA et AD FS se déploient à part |
| **Device writeback** | Abandonné au profit de **Cloud Kerberos Trust** ; seulement dans Connect Sync |

Ni l'un ni l'autre ne **provisionne des utilisateurs cloud vers l'AD**.

## Identités de charge de travail

### Workload identity federation
- Faire confiance à un **IdP externe** : l'app échange le jeton de cet IdP contre un jeton Entra, **sans secret ni certificat**.
- Se configure sur une **user-assigned managed identity** ou une **app registration** (federated identity credential).
- Scénarios : **GitHub Actions**, **Kubernetes** (AKS, EKS, GKE, on-prem), **Google Cloud**, **AWS**, SPIFFE/SPIRE, **service connections Azure Pipelines**.
- `issuer`, `subject` et `audience` doivent correspondre **exactement** (sensibles à la casse) ; un jeton émis par Entra ID ne peut pas servir de jeton externe.

### Managed identity vs app registration vs WIF

| Charge | Identité recommandée |
|---|---|
| Ressource Azure (App Service, VM, Functions, AKS) vers Storage, SQL, Key Vault | **Managed identity** (détail system vs user-assigned dans [05 — Autorisation](05-autorisation.md)) |
| Pipeline GitHub Actions / Azure Pipelines | **WIF** sur user-assigned MI ou app registration |
| Pod AKS | **Workload identity** (WIF + compte de service Kubernetes) |
| App multi-tenant, API exposée, consentement | **App registration** |
| Serveur on-prem | **Azure Arc** (managed identity du serveur Arc) |

## Tableaux de comparaison / de décision

### Cloud Sync vs Connect Sync

| Critère | Cloud Sync | Connect Sync |
|---|---|---|
| Positionnement | **Stratégique** | Historique, fonctions avancées |
| Infrastructure | Agents légers, config dans le cloud | Serveur Windows + SQL |
| Haute disponibilité | **Plusieurs agents actifs** | 1 actif + 1 staging (manuel) |
| Forêts déconnectées | **Oui** | Non |
| Objets par domaine | **150 000** | Pas de limite pratique |
| Membres par groupe | **50 000** | **250 000** |
| PHS, password writeback, Exchange hybrid, Seamless SSO, hybrid join | Oui | Oui |
| Règles avancées, fusion d'attributs, inter-forêts | Non | **Oui** |
| Configuration PTA / AD FS | Non (à part) | **Oui** |
| Device writeback | Non | Oui (abandonné → Cloud Kerberos Trust) |
| Groupes cloud vers AD | **Oui** | Non |
| Provisionnement à la demande | **Oui** | Non |

### Exigence → solution d'identité

| Exigence | Réponse | Pourquoi pas les autres |
|---|---|---|
| Partenaires accèdent à SharePoint avec leur compte Google | **B2B collaboration** | External ID = clients d'une app |
| Canaux partagés Teams sans comptes invités | **B2B direct connect** | B2B collaboration crée des invités |
| Ne pas redemander la MFA aux partenaires déjà authentifiés chez eux | **Cross-tenant access settings** : trust MFA | — |
| Clients d'une boutique en ligne, comptes Facebook, marque propre | **External ID (tenant externe)** | B2C plus vendu ; B2B = collaborateurs |
| Rachat d'une société avec une forêt AD sans lien réseau | **Cloud Sync** | Connect Sync exige la connectivité |
| Synchro qui survit à la perte d'un serveur, sans intervention | **Cloud Sync** (plusieurs agents) | Connect Sync : bascule manuelle |
| 400 000 utilisateurs dans un domaine | **Connect Sync** | Cloud Sync : 150 000 par domaine |
| Manager dans une autre forêt, règles de transformation complexes | **Connect Sync** | — |
| Trois tenants de filiales qui doivent collaborer | **Cross-tenant synchronization** / multitenant organization | Invitations manuelles = pas de cycle de vie |
| Déploiement GitHub sans secret | **WIF** | Secret client stocké dans GitHub |

### Scénario de conception commenté
Contoso (AD on-prem, 60 000 utilisateurs, un domaine) rachète Fabrikam (forêt AD isolée, 8 000 utilisateurs), ouvre un portail client et travaille avec 300 consultants externes.

| Exigence | Choix | Justification |
|---|---|---|
| Synchroniser les deux forêts vers le tenant Contoso, sans lien réseau entre forêts, HA de la synchro | **Cloud Sync**, un ou plusieurs agents par forêt | Forêts déconnectées et agents actifs multiples = Cloud Sync uniquement ; 60 000 < 150 000 par domaine |
| Consultants avec leurs comptes d'entreprise, accès limité dans le temps | **B2B collaboration** + **access packages** (connected organization, expiration) | Cycle de vie des invités gouverné |
| Portail client avec comptes Google et marque Contoso | **External ID** dans un **tenant externe** séparé | B2C plus vendu ; ne pas mélanger clients et employés |
| Pipeline de déploiement GitHub sans secret | **WIF** sur une user-assigned MI | Aucun secret à faire tourner |
| Si Fabrikam garde son propre tenant Entra | **Cross-tenant synchronization** vers Contoso | Évite les invitations manuelles |

## Pièges d'examen
- **Azure AD B2C pour un nouveau projet client** : non, plus vendu aux nouveaux clients depuis le 1er mai 2025 → External ID.
- **External ID pour des partenaires** qui travaillent dans Teams/SharePoint : non, c'est B2B dans le tenant workforce.
- **B2B direct connect crée des invités** : faux, c'est justement ce qu'il évite ; il sert aux canaux partagés Teams.
- **Cloud Sync ne fait pas PHS / password writeback / Exchange hybrid** : faux en 2026, se fier à la doc et non aux vieux examens blancs.
- **Connect Sync pour des forêts déconnectées** : impossible ; Cloud Sync.
- **HA de Connect Sync** : le serveur de staging ne bascule pas automatiquement.
- **Cross-tenant synchronization bidirectionnelle** : non, sens unique (configurer chaque direction séparément).
- **WIF avec un jeton Entra comme jeton externe** : non supporté ; et un `subject` mal cassé fait échouer l'échange.
- **Comptes d'un tenant externe et SSO Microsoft 365** : non supporté.

## Questions flash
1. Quel service pour une app grand public avec inscription libre-service et connexion Google ?
<details><summary>Réponse</summary>

**Microsoft Entra External ID** dans un **tenant externe** (CIAM).
</details>

2. Depuis quand Azure AD B2C n'est-il plus vendu aux nouveaux clients ?
<details><summary>Réponse</summary>

Depuis le **1er mai 2025**.
</details>

3. Différence principale entre B2B collaboration et B2B direct connect ?
<details><summary>Réponse</summary>

B2B collaboration crée un **objet invité** dans votre tenant ; B2B direct connect n'en crée pas (confiance mutuelle, canaux partagés Teams).
</details>

4. Comment éviter qu'un partenaire refasse une MFA chez vous ?
<details><summary>Réponse</summary>

Dans les **cross-tenant access settings** entrants, faire confiance à la **MFA** (et éventuellement aux appareils conformes) de son tenant.
</details>

5. Limite d'objets par domaine AD pour Cloud Sync ?
<details><summary>Réponse</summary>

**150 000** ; au-delà, Connect Sync.
</details>

6. Quel outil de synchronisation supporte les forêts AD déconnectées ?
<details><summary>Réponse</summary>

**Entra Cloud Sync** (un agent par forêt).
</details>

7. Taille maximale de groupe synchronisé : Cloud Sync vs Connect Sync ?
<details><summary>Réponse</summary>

**50 000** membres pour Cloud Sync, **250 000** pour Connect Sync.
</details>

8. Quelle fonction remplace le device writeback de Connect Sync ?
<details><summary>Réponse</summary>

**Cloud Kerberos Trust** (Windows Hello for Business) ; le device writeback est abandonné.
</details>

9. Sur quels objets configure-t-on une workload identity federation ?
<details><summary>Réponse</summary>

Une **user-assigned managed identity** ou une **app registration** (federated identity credential).
</details>

10. Trois tenants d'un même groupe doivent voir les utilisateurs des autres sans invitations manuelles. Que recommander ?
<details><summary>Réponse</summary>

**Cross-tenant synchronization** (dans une multitenant organization), configurée dans chaque sens nécessaire.
</details>

## Exemples CLI, PowerShell et Bicep (approfondissement)

Syntaxe de mise en œuvre : utile en lab, rarement demandée telle quelle à l'AZ-305 (examen de conception).

### Partenaires : B2B collaboration et B2B direct connect — B2B collaboration

```powershell
# Inviter un partenaire (Microsoft Graph PowerShell)
Connect-MgGraph -Scopes "User.Invite.All"
New-MgInvitation -InvitedUserEmailAddress "alice@fabrikam.com" `
  -InviteRedirectUrl "https://myapps.microsoft.com" -SendInvitationMessage:$true

# Ajouter une organisation partenaire dans les cross-tenant access settings
New-MgPolicyCrossTenantAccessPolicyPartner -TenantId "<tenant-id-fabrikam>"
```

### Identités de charge de travail — Workload identity federation

```bash
# GitHub Actions (branche main) -> user-assigned managed identity, sans secret
az identity federated-credential create --name gh-main \
  --identity-name id-deploy -g rg-cicd \
  --issuer https://token.actions.githubusercontent.com \
  --subject repo:contoso/app:ref:refs/heads/main \
  --audiences api://AzureADTokenExchange
```

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — compétence « Recommend an identity management solution » (as of April 17, 2026)
- https://learn.microsoft.com/en-us/entra/external-id/external-identities-overview — workforce vs externe, B2B collaboration, B2B direct connect, cross-tenant access settings, cross-tenant sync, External ID, fin de vente de B2C au 1er mai 2025
- https://learn.microsoft.com/en-us/entra/identity/hybrid/cloud-sync/what-is-cloud-sync — agents légers, plusieurs agents, forêts déconnectées, configuration cloud
- https://learn.microsoft.com/en-us/entra/identity/hybrid/cloud-sync/connect-to-cloud-sync-decision-guide — direction stratégique, tableau de comparaison (150 000 objets, 50 000 / 250 000 membres, fonctions exclusives), migration guidée et échéance notifiée
- https://learn.microsoft.com/en-us/entra/identity/hybrid/connect/how-to-connect-install-prerequisites — LocalDB SQL Server Express limitée à 10 Go (environ 100 000 objets), SQL Server complet au-delà
- https://learn.microsoft.com/en-us/entra/workload-id/workload-identity-federation — scénarios WIF, user-assigned MI ou app registration, correspondance exacte issuer/subject/audience
- https://learn.microsoft.com/en-us/entra/identity/managed-identities-azure-resources/managed-identity-best-practice-recommendations — choix de l'identité pour les ressources Azure
