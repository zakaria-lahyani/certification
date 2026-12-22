# Identité, gouvernance et monitoring — 25–30 %
> AZ-305 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-01)

> Guide d'étude vérifié le 20/12/2026 : compétences toujours « as of April 17, 2026 » (page mise à jour le 30/11/2026, seul changement : profil d'audience, mineur). Rien ne change pour ce domaine. Nouveau : le practice assessment officiel passe sur AI Skills Navigator (aka.ms/AZ305-PA) ; l'ancien sur Learn n'est plus mis à jour.

## Le principe
- **En une phrase :** prouver qui se connecte, limiter ce qu'il peut faire, tout tracer, avec le service le plus simple qui respecte la contrainte de l'énoncé.
- **L'image à retenir :** un immeuble de bureaux. Entra ID est l'accueil qui contrôle les badges, RBAC distribue les clés des étages, Policy est le règlement de copropriété, un lock scelle une porte, Log Analytics est la vidéosurveillance qu'on rejoue et Storage les archives du sous-sol.
- **La question à se poser à l'examen :** quel mot de l'énoncé (coût minimal, sans secret, juste-à-temps, résidence, « minimize administrative effort ») élimine les autres réponses, et quelle licence impose-t-il ?

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| « analyser », « alerter », requêtes KQL | **Log Analytics** (seul à requêter et alerter) |
| « SIEM tiers », Splunk, QRadar, temps réel | **Event Hubs** dans la région de la ressource (seul flux streaming) |
| Garder 7 ou 10 ans, coût minimal, inaltérable, jamais requêté | **Storage** archive + immutabilité (le moins cher au Go) |
| MFA pour tous au coût zéro, sans exception | **Security defaults** (gratuits, non personnalisables) |
| Exception selon le lieu, l'appareil, l'app | **Conditional Access**, P1 (conditions de contexte) |
| Connexion à risque, identifiants fuités | **ID Protection** + CA de risque, P2 (signal de risque) |
| Hybride, « minimize administrative effort » | **PHS** + Seamless SSO (aucun serveur en plus) |
| Horaires de connexion AD, verrouillage immédiat | **PTA** + PHS en secours (validation par les DC) |
| Forêt AD rachetée sans lien réseau, HA de la synchro | **Cloud Sync** (agents légers, actifs multiples) |
| Clients qui s'inscrivent avec Google, marque propre | **External ID**, tenant externe (B2C n'est plus vendu) |
| Rôle privilégié seulement pendant l'intervention, approbation | **PIM**, attribution éligible (juste-à-temps, approuvé, limité) |
| Droits nécessaires avant le déploiement, partagés | **User-assigned managed identity** (existe avant la ressource) |
| App web on-prem, sans VPN ni port entrant | **Application proxy** (connecteur sortant, pré-authentification Entra) |
| Régions ou SKU autorisés sur tous les abonnements | **Policy Deny au management group** (héritée par les abonnements futurs) |

## Fiches détaillées par sujet
- [Logs : collecte, routage et rétention](01-identite-gouvernance-monitoring/01-logs.md) — activity log, resource logs, diagnostic settings, destinations, plans Analytics/Basic/Auxiliary, topologie des workspaces, AMA et DCR
- [Monitoring : Azure Monitor, Application Insights, Sentinel](01-identite-gouvernance-monitoring/02-monitoring.md) — types d'alertes, action groups, alert processing rules, insights, APM OpenTelemetry, SIEM/SOAR Sentinel
- [Authentification](01-identite-gouvernance-monitoring/03-authentification.md) — security defaults, Conditional Access, ID Protection, passkeys, PHS/PTA/AD FS, Easy Auth
- [Identités](01-identite-gouvernance-monitoring/04-identites.md) — B2B collaboration et direct connect, External ID, Cloud Sync vs Connect Sync, cross-tenant sync, workload identity federation
- [Autorisation](01-identite-gouvernance-monitoring/05-autorisation.md) — RBAC et limites, délégation par conditions, PIM, managed identities, application proxy, Private Access, Entra Domain Services
- [Secrets, certificats et clés](01-identite-gouvernance-monitoring/06-secrets.md) — Key Vault Standard/Premium, Managed HSM, Cloud HSM, RBAC vs access policies, soft delete et purge protection, rotation
- [Gouvernance](01-identite-gouvernance-monitoring/07-gouvernance.md) — management groups et landing zones, tags, Policy, locks et deployment stacks, Defender for Cloud, access reviews, access packages, licences

## Ce qu'il faut maîtriser

Le guide officiel découpe ce domaine en 11 compétences, toutes formulées « Recommend… » :
**Logging & monitoring** : logging solution · routing logs · monitoring solution.
**Authentication & authorization** : authentication · identity management · authorizing access to Azure resources · authorizing access to on-premises resources · secrets, certificates and keys.
**Governance** : management groups / subscriptions / RG + tagging · compliance · identity governance.

Chaque section donne la règle de décision ; les limites, tableaux complets et exemples sont dans la fiche détaillée liée.

### 1. Logs : quoi collecter, où l'envoyer

- **Activity log** = plan de contrôle (qui a créé ou supprimé quoi), collecté d'office, gardé **90 jours** ; au-delà, **diagnostic setting au niveau abonnement**.
- **Resource logs** = plan de données (lecture de blob, requête SQL, accès Key Vault) : **rien n'est collecté sans diagnostic setting**.
- **Logs invités** des VM et serveurs Arc : **Azure Monitor Agent (AMA) + Data Collection Rules (DCR)** ; l'agent Log Analytics (MMA) est retiré depuis août 2024. Exporter les sign-in logs Entra ID exige **P1/P2**.
- Diagnostic setting : **5 par ressource**, une destination de chaque type ; **Storage et Event Hubs dans la région** de la ressource ; autre tenant → **Azure Lighthouse** ; pas de filtrage fin → **transformations** (DCR).

**Décision : destination selon le besoin**

| Besoin | Destination | Pourquoi pas les autres |
|---|---|---|
| Requêter en KQL, corréler, alerter, workbooks | **Log Analytics workspace** | Storage ne se requête pas ; Event Hubs ne stocke pas |
| Archiver des années au coût minimal, rarement relu, inaltérable | **Storage account** (cool/cold/archive + **immutabilité WORM**) | Log Analytics plus cher par Go stocké |
| Logs verbeux peu consultés (audit) à garder dans le workspace | **Table Auxiliary** + rétention long terme (jusqu'à 12 ans) | Analytics trop cher à l'ingestion ; Storage = pas de KQL |
| SIEM tiers (Splunk, QRadar, ArcSight) ou traitement temps réel | **Event Hubs** | Seul flux streaming consommable par tout outil |
| SIEM/SOAR Microsoft | **Microsoft Sentinel** (activé sur un workspace) | — |
| Outil d'observabilité partenaire (Datadog, Elastic…) | **Azure Monitor partner solutions** | Intégration native, pas de pipeline à maintenir |
| Logs déjà dans un workspace, à copier en continu | **Data export rules** (vers Storage ou Event Hubs) | — |

- **Plans de table** : **Analytics** (alertes, insights, requêtes incluses ; 30 jours inclus, 90 avec Sentinel) · **Basic** (dépannage, requêtes payantes, simple log alerts) · **Auxiliary** (audit verbeux, ingestion minimale, requêtes lentes, **aucune alerte**). Rétention totale **12 ans** ; relire le long terme par **search job** ou **restore**.
- **Topologie** : **commencer par un seul workspace**. En ajouter seulement pour la **résidence** (un par géographie), un **autre tenant**, une **rétention différente pour la même table**, une ségrégation de propriété ou une refacturation impossible autrement. Séparer les accès se fait par **resource-context** ou **table-level RBAC** ; un gros volume plaide pour consolider (commitment tier, dedicated cluster ≥ 100 Go/j).
- Détail : [01 — Logs](01-identite-gouvernance-monitoring/01-logs.md).

### 2. Monitoring

| Besoin | Service |
|---|---|
| Métriques plateforme, alertes, tableaux de bord | **Azure Monitor** (Metrics, Alerts, Workbooks, dashboards, Managed Grafana) |
| Performance applicative, traces distribuées, dépendances, carte d'application | **Application Insights** (basé sur un workspace, instrumentation **OpenTelemetry**) |
| VM : perf, processus, dépendances | **VM insights** (AMA + DCR) |
| AKS : nœuds, pods, conteneurs | **Container insights** + **managed Prometheus** + **Azure Managed Grafana** |
| Réseau : latence, connectivité, flux | **Network Watcher** (Connection Monitor, VNet flow logs) |
| Incidents/maintenances Azure dans ma région | **Service Health** (alertes = activity log alerts) |
| Santé d'une ressource précise | **Resource Health** |
| Recommandations coût, sécurité, fiabilité | **Azure Advisor** |
| Détection et chasse aux menaces, SOAR | **Microsoft Sentinel** (sur Log Analytics ; portail **Defender**, portail Azure non supporté après le 31/03/2027) |
| Inventaire et requêtes à grande échelle | **Azure Resource Graph** |

Types d'alertes : **metric alert** (quasi temps réel, seuils, dimensions) · **log search alert** (requête KQL) · **activity log alert** (opération, Service Health, Resource Health) · **Prometheus alert**. Toutes déclenchent un **action group** (mail, SMS, webhook, Logic App, Function, runbook, ITSM). Les **alert processing rules** suppriment ou redirigent les notifications (fenêtre de maintenance). Détail : [02 — Monitoring](01-identite-gouvernance-monitoring/02-monitoring.md).

### 3. Authentification

| Besoin | Recommandation | Licence |
|---|---|---|
| MFA pour tous, coût zéro, pas de personnalisation | **Security defaults** | Free |
| Accès selon utilisateur, appareil conforme, lieu, app | **Conditional Access** | **P1** |
| Accès selon le **risque** de connexion ou d'utilisateur, identifiants fuités | **ID Protection** + Conditional Access basé sur le risque | **P2** |
| Résister au phishing, supprimer le mot de passe | **Passkeys** (FIDO2, y compris dans Authenticator), **Windows Hello for Business**, **CBA** | Free (méthodes) ; P1 pour les imposer (authentication strengths) |
| Une connexion pour toutes les apps (SaaS, internes) | **SSO** Entra ID (SAML, OIDC/OAuth 2.0) via Enterprise applications | Free |

**Décision : authentification hybride** (quel que soit l'outil de synchro)

| Exigence | Choix | Pourquoi pas les autres |
|---|---|---|
| Le moins d'infrastructure, survivre à une panne on-prem, rapport d'identifiants fuités | **Password Hash Sync (PHS)** | PTA et AD FS dépendent des serveurs on-prem |
| Appliquer **immédiatement** l'état du compte AD (désactivé, verrouillé, expiré) et les **horaires de connexion** | **Pass-through Authentication (PTA)**, 3 agents sortants, pas en DMZ | PHS : jusqu'à ~30 min de délai, pas d'horaires ; AD FS : plus lourd |
| MFA tierce qui exige la fédération, connexion en **sAMAccountName**, AD FS existant | **Fédération AD FS** : ≥ 2 serveurs AD FS + ≥ 2 WAP en DMZ | Le plus complexe ; à éviter si « minimize administrative effort » |
| Postes non joints Entra qui doivent faire du SSO | **Seamless SSO** avec PHS ou PTA | — |

- Activer **PHS en plus** de PTA ou AD FS (secours en cas de panne on-prem, leaked credentials). Exception : « les hashs ne quittent jamais l'on-prem » → PTA **sans** PHS.
- **Carte à puce ≠ fédération** : **Entra CBA** fonctionne avec PHS et PTA. **Entra Domain Services exige PHS**.
- **Applications** : connexion sans code sur App Service/Functions → **Easy Auth** (302 pour un site, 401 pour une API ; il authentifie mais n'autorise pas) ; app Azure vers une ressource → **managed identity** ; app hors Azure → **workload identity federation** ; une **app registration par slot**.
- **Conditional Access** : exclure les **break-glass**, passer par **report-only**, une policy par groupe d'apps (limite **240** par tenant), déployer par phases (bloquer la legacy auth, MFA résistante au phishing pour les admins, MFA pour tous, risque en P2). Les service principals relèvent de **CA for workload identities**. Incompatible avec les security defaults.
- Détail : [03 — Authentification](01-identite-gouvernance-monitoring/03-authentification.md).

### 4. Gestion des identités

| Scénario | Service |
|---|---|
| Employés, apps internes | **Microsoft Entra ID** (tenant *workforce*) |
| Partenaires qui gardent leur compte (Entra, Microsoft, Google, OTP mail) | **B2B collaboration** + **cross-tenant access settings** |
| Canaux partagés Teams entre deux organisations, sans compte invité | **B2B direct connect** |
| Clients d'une app (inscription libre-service, comptes sociaux, branding) | **External ID** dans un **tenant externe** ; **Azure AD B2C n'est plus vendu aux nouveaux clients depuis le 1er mai 2025** |
| Plusieurs tenants de la même entreprise, sans invitation | **Cross-tenant synchronization** / multitenant organization |
| Identité d'une app ou VM vers une ressource Azure | **Managed identity** |
| GitHub Actions, Kubernetes, autre cloud, sans secret | **Workload identity federation** (app registration ou user-assigned MI) |

- **Cloud Sync** (« direction stratégique ») : nouvelle installation, **forêts déconnectées**, **HA** par plusieurs agents actifs, groupes cloud provisionnés vers l'AD. En 2026, il fait aussi PHS, password writeback, Exchange hybrid, Seamless SSO et hybrid join (les vieux examens blancs disent le contraire).
- **Connect Sync** : plus de **150 000 objets par domaine**, groupes de plus de **50 000 membres** (jusqu'à 250 000), règles de synchro avancées, références inter-forêts, configuration PTA/AD FS, device writeback.
- Détail : [04 — Identités](01-identite-gouvernance-monitoring/04-identites.md).

### 5. Autorisation sur les ressources Azure

- **Azure RBAC** = principal + rôle + **scope** (MG > abonnement > RG > ressource), hérité et cumulatif ; les **deny assignments** (Deployment stacks, managed apps) passent avant. **Contributor** gère tout sauf les accès ; **RBAC Administrator** délègue l'attribution, limitée par **conditions**.
- **Plan de données** : Owner et Contributor ne lisent pas les blobs ni les secrets sans rôle data plane. **Custom role** seulement si aucun rôle intégré ne colle (un seul MG en AssignableScopes, pas de DataActions au scope MG). **ABAC** affine un rôle Storage. Rôles Entra (annuaire) ≠ rôles Azure (ressources).
- **PIM** (P2 ou ID Governance) : attribution **éligible** et activation juste-à-temps pour l'accès privilégié rare ; **time-bound** pour un prestataire ; **PIM for Groups** pour plusieurs rôles ; comptes break-glass permanents.
- **Managed identity** : **system-assigned** si les droits doivent mourir avec la ressource ou pour auditer par ressource ; **user-assigned** si plusieurs ressources partagent les droits, si le rôle doit exister **avant** le déploiement, ou pour des créations en masse (erreurs 429). Un changement de groupe d'une MI peut prendre ~24 h.
- Détail : [05 — Autorisation](01-identite-gouvernance-monitoring/05-autorisation.md).

### 6. Autorisation sur des ressources on-premises

| Besoin | Service | Pourquoi pas les autres |
|---|---|---|
| Publier une **app web** on-prem (IWA, en-têtes, RD Gateway) pour des utilisateurs distants, sans VPN ni port entrant | **Entra application proxy** : private network connector sortant, SSO **KCD**, P1 | Private Access : plus large et licence en plus ; VPN : accès réseau complet |
| Remplacer le VPN pour **tout TCP/UDP** (RDP, SSH, SMB, client lourd) | **Entra Private Access** (client Global Secure Access ; Entra Suite ou standalone) | App proxy = web seulement |
| App legacy sur VM Azure qui exige **LDAP, Kerberos, NTLM, GPO**, sans DC à gérer | **Entra Domain Services** (2 DC managés, **exige PHS**) | AD DS sur VM = DC à patcher et sauvegarder |
| Contrôle total du domaine (Domain Admins, schéma, trusts complexes) | **AD DS sur VM Azure** (abonnement Identity) | Domain Services ne donne pas Domain Admin |
| Gérer des serveurs on-prem avec RBAC, Policy, Defender | **Azure Arc** | — |

Domain Services : jusqu'à **5 trusts sortants à sens unique** vers l'AD on-prem (bidirectionnels et entrants en préversion), SKU **Enterprise minimum**.

### 7. Secrets, certificats et clés

| Exigence | Choix | Objets | Conformité |
|---|---|---|---|
| Secrets, certificats, clés logicielles, petit budget | **Key Vault Standard** | Clés asym., secrets, certificats | FIPS 140-2 L1 |
| Clés protégées par HSM (CMK : Storage, SQL TDE, disques), minimum recommandé pour la CMK | **Key Vault Premium** | + clés HSM | FIPS 140-3 L3 (Platform 2) |
| HSM **mono-tenant**, **souveraineté** (security domain client, local RBAC hors de portée des admins Azure) | **Managed HSM** | **Clés uniquement** | FIPS 140-3 L3 |
| Lift and shift d'apps **PKCS#11 / JCE / CNG** sur VM | **Azure Cloud HSM** (successeur de Dedicated HSM, pas d'intégration PaaS) | Clés, certificats | FIPS 140-3 L3 |
| Traitement de PIN de paiement | **Azure Payment HSM** | Clés | PCI PIN |
| KEK qui doit physiquement rester hors de Microsoft | Managed HSM **external key management** (dernier recours, hors SLA) | — | — |

- Accès : **Azure RBAC** (défaut des nouveaux coffres depuis l'API 2026-02-01) ; les **access policies** sont legacy (un Contributor peut s'auto-attribuer l'accès, pas de PIM).
- **Soft delete** toujours actif (7–90 j) ; **purge protection** désactivée par défaut, **irréversible**, exigée par la plupart des CMK.
- **Un coffre par application, environnement et région** ; managed identity + Key Vault references ; private endpoint ; autorotation des clés et certificats, Event Grid pour les secrets ; `AuditEvent` vers Log Analytics. Pas de configuration ni de données client dans Key Vault (App Configuration, Storage).
- Détail : [06 — Secrets](01-identite-gouvernance-monitoring/06-secrets.md).

### 8. Management groups, abonnements, RG, tags

- **Management groups** : **6 niveaux** sous la racine, 10 000 par tenant, un seul parent. Le CAF veut une hiérarchie **plate (3–4 niveaux)**, **pas de MG par environnement** (dev/test/prod = abonnements dans le même MG), un **MG par défaut** pour les nouveaux abonnements.
- Hiérarchie **Azure landing zones** : *intermediate root* → **Platform** (Security, Management, Connectivity, Identity) · **Landing zones** (Corp, Online, Local) · **Sandboxes** · **Decommissioned**.
- **Abonnement** = frontière de facturation, quotas et RBAC (**subscription vending** pour les créer en série) ; **RG** = même cycle de vie.
- **Tags non hérités** : imposer par Policy `Deny` ; hériter par Policy `Modify` (« Inherit a tag from the resource group if missing ») + remediation task ; Cost Management suffit pour la seule refacturation.

| Besoin | Outil | Pourquoi pas les autres |
|---|---|---|
| Qui peut faire quoi | **Azure RBAC** | Policy ne regarde pas l'identité |
| Quelles **propriétés** une ressource peut avoir (région, SKU, tag) | **Azure Policy** | RBAC ne regarde pas les propriétés |
| Empêcher la suppression **même par un Owner** | **Resource lock** (CanNotDelete, ReadOnly) | Policy `DenyAction` bloque par règle ; RBAC n'arrête pas un Owner |
| Déployer un environnement standard et le protéger | **Deployment stacks** + **Template specs** | **Azure Blueprints est retiré le 31/01/2027** |
| Prouver la conformité à ISO 27001, PCI DSS, NIST… | **Defender for Cloud – Regulatory compliance** | Policy évalue règle par règle, sans rapport par contrôle |

Détail : [07 — Gouvernance](01-identite-gouvernance-monitoring/07-gouvernance.md).

### 9. Conformité

- **Azure Policy** : `deny` bloque, `audit` observe, `modify` et `deployIfNotExists` corrigent (avec **managed identity** de l'assignation + **remediation task** pour l'existant), `denyAction` bloque une action. Superposition : **le plus restrictif l'emporte**. **Initiatives** pour grouper, **exemptions** et **exclusions** pour les exceptions.
- **Defender for Cloud** : **Foundational CSPM** (gratuit : secure score, recommandations, MCSB) · **Defender CSPM** (payant : regulatory compliance au-delà du MCSB, attack path, scan agentless, DSPM).
- **Defender for Servers** : **Plan 1** (Defender for Endpoint, activable par ressource) · **Plan 2** (+ JIT VM access, FIM, scan agentless, 500 Mo/jour d'ingestion gratuite par machine mutualisés, activé par abonnement). On-prem et autres clouds via **Azure Arc**.
- **Microsoft Purview** gouverne les **données** (catalogue, lignage, classification) ; **Azure Resource Graph** inventorie les ressources.

### 10. Gouvernance des identités

| Besoin | Fonction | Licence minimale |
|---|---|---|
| Recertifier périodiquement les accès (invités, groupes, apps, rôles) | **Access reviews** | P2 ; ID Governance pour les seuls inactifs, les suggestions ML |
| Lot d'accès en **libre-service**, avec approbation et **expiration**, y compris pour des **externes** | **Entitlement management** (access packages) | P2 ; ID Governance pour custom extensions, auto-assignment |
| Accès admin juste-à-temps | **PIM** (rôles Entra, rôles Azure, PIM for Groups) | P2 ou ID Governance |
| Automatiser arrivée, mobilité, départ (joiner-mover-leaver) | **Lifecycle workflows** | **ID Governance** (pas P2) |
| Faire accepter une charte avant l'accès | **Terms of use** (via CA) | P1 |

Licences en une ligne : **Free** (security defaults, SSO, B2B) · **P1** (Conditional Access, app proxy, groupes dynamiques) · **P2** (ID Protection, PIM, reviews et packages de base) · **ID Governance** (add-on sur P1/P2 : lifecycle workflows et fonctions avancées ; plus aucune nouvelle fonction IGA dans P2) · **Entra Suite** (+ Private Access, Internet Access, Verified ID). Les invités sont facturés en **MAU**.

### 11. Autres mots-clés de l'énoncé

| Mot-clé dans la question | Réponse attendue |
|---|---|
| « verbose logs », « rarely queried », « audit » dans le workspace | Table Auxiliary + long-term retention |
| « data must stay in the EU » (logs) | Un workspace par géographie |
| « third-party MFA », « existing AD FS », « sAMAccountName » | Fédération AD FS |
| « 200,000 objects », « custom sync rules », « cross-forest references » | Connect Sync |
| « partners use their own credentials » | B2B collaboration |
| « removed when the resource is deleted » | System-assigned MI |
| « GitHub Actions without secrets » | Workload identity federation |
| « RDP/SSH/any TCP », « replace VPN » | Private Access |
| « LDAP », « Kerberos », « NTLM », « no domain controllers to manage » | Entra Domain Services |
| « single-tenant HSM », « key sovereignty », « security domain » | Managed HSM |
| « PKCS#11 », « lift and shift HSM » | Azure Cloud HSM |
| « prevent accidental deletion even by owners » | Resource lock CanNotDelete |
| « automatically deploy agent / diagnostic setting » | Policy DeployIfNotExists |
| « ISO 27001 compliance report » | Defender for Cloud regulatory compliance (Defender CSPM) |
| « recertify », « quarterly review » | Access reviews |
| « self-service request + expiration » | Entitlement management |
| « automate leaver tasks » | Lifecycle workflows (ID Governance) |

## Mind map
```mermaid
mindmap
  root((Identité Gouvernance Monitoring))
    Logs
      Diagnostic settings
      Log Analytics KQL alertes
      Storage archive immuable
      Event Hubs SIEM tiers
      Plans Analytics Basic Auxiliary
      AMA et DCR
    Monitoring
      Azure Monitor alertes
      Application Insights
      Sentinel SIEM SOAR
    Authentification
      Conditional Access P1
      ID Protection P2
      Passkeys FIDO2
      PHS par défaut
      PTA horaires AD
    Identités
      B2B partenaires
      External ID clients
      Cloud Sync stratégique
      Connect Sync grands volumes
    Autorisation
      RBAC scope minimal
      PIM juste-à-temps
      Managed identities
      App proxy web on-prem
      Domain Services LDAP Kerberos
    Secrets
      Key Vault RBAC
      Purge protection CMK
      Managed HSM mono-tenant
    Gouvernance
      Management groups ALZ
      Policy et initiatives
      Defender for Cloud conformité
      Access reviews
      Access packages
```

## Cheat codes
- **« Log Analytics Lit, Storage Stocke, Event Hubs Expédie. »**
  Lire = requêter en KQL et alerter ; Stocker = archiver au coût minimal ; Expédier = streamer vers un SIEM tiers.
- **« Analytics Alerte, Auxiliary Archive. »**
  Auxiliary est le seul plan qui n'alerte jamais ; entre les deux, Basic sert au dépannage.
- **« PHS d'abord, PTA si l'AD doit dire non à l'instant, AD FS si une MFA tierce l'impose. »**
  Et PHS reste activé en secours dans tous les cas.
- **« Cloud Sync pour les forêts Coupées, Connect pour les Comptes en masse et les règles Complexes. »**
  Coupées = sans lien réseau ; en masse = plus de 150 000 objets par domaine.
- **« System meurt avec sa ressource, User vit sa vie et naît avant elle. »**
  La user-assigned MI existe avant le déploiement et se partage entre ressources.
- **« Le proxy ouvre une page, Private Access ouvre un tuyau. »**
  Application proxy publie du web ; Private Access transporte tout TCP/UDP (RDP, SSH, SMB).
- **« RBAC = Qui, Policy = Quoi, Lock = Jamais. »**
  L'identité, les propriétés de la ressource, la suppression interdite même à un Owner.
- **« Deny bloque, Modify corrige, DINE déploie, Audit observe. »**
  Seuls Modify et DINE remédient, avec une managed identity et une remediation task.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 90 jours | Rétention gratuite de l'activity log | Un trimestre de traces, puis exporter |
| 7 j / 30 j | Rétention des logs Entra ID dans le portail : Free / P1-P2 | Une semaine gratuite, un mois payant |
| 93 jours | Rétention des métriques plateforme | Un peu plus qu'un trimestre |
| 5 | Diagnostic settings par ressource (une destination de chaque type par setting) | Les doigts d'une main |
| 30 j / 90 j | Rétention interactive incluse d'une table Analytics : sans / avec Sentinel ou App Insights | Sentinel triple la mise |
| 2 ans / 12 ans | Rétention interactive maximale / rétention totale d'une table | — |
| 100 Go/j | Seuil des commitment tiers et du dedicated cluster | Consolider plutôt que multiplier |
| 100 | Workspaces au plus par requête inter-workspaces | — |
| 5 | Action groups au plus par règle d'alerte | — |
| 31/03/2027 | Fin du support de Sentinel dans le portail Azure (portail Defender) | — |
| 30/09/2027 | Retrait des NSG flow logs (VNet flow logs) | — |
| 240 | Policies Conditional Access par tenant, tous états confondus | — |
| 3 | Agents PTA recommandés (sortants, hors DMZ) | — |
| ~30 min | Délai de PHS pour appliquer un compte désactivé dans AD | D'où PTA pour « immédiatement » |
| ≥ 2 + ≥ 2 | Serveurs AD FS + Web Application Proxy minimum | Le prix de la fédération |
| 150 000 | Objets par domaine AD au-delà desquels Cloud Sync ne suffit plus | — |
| 50 000 / 250 000 | Membres par groupe : Cloud Sync / Connect Sync | — |
| 1er mai 2025 | Fin de vente d'Azure AD B2C aux nouveaux clients | — |
| 5 000 / 500 | Attributions de rôle par abonnement / par management group | — |
| 5 000 | Custom roles par tenant | — |
| 3 | Owners au plus recommandés par abonnement | — |
| 1 à 24 h | Durée maximale d'activation d'un rôle PIM | — |
| ~24 h | Cache des jetons d'une managed identity (changement de groupe lent) | — |
| 5 | Trusts sortants à sens unique de Domain Services (SKU Enterprise minimum) | — |
| 7 à 90 j | Rétention soft delete de Key Vault (90 par défaut, fixée à la création) | — |
| 2026-02-01 | Version d'API à partir de laquelle RBAC est le modèle par défaut des coffres | — |
| 31/07/2028 | Fin du support de Dedicated HSM (successeur : Cloud HSM) | — |
| 6 / 10 000 | Niveaux de management groups sous la racine / MG par tenant | — |
| 3–4 | Niveaux de MG recommandés par le CAF | Plat |
| 31/01/2027 | Retrait d'Azure Blueprints | — |
| 500 Mo | Ingestion gratuite par machine et par jour avec Defender for Servers P2, mutualisée | — |
| 30 jours | Essai de Defender for Servers, non prolongeable | — |

## Pièges d'examen
- **Log Analytics vs Storage** : « analyser » ou « alerter » → Storage est faux ; « coût minimal » pour de la rétention sans requête → Log Analytics est trop cher.
- **Auxiliary ne déclenche pas d'alertes** : si la question exige une alerte sur ces logs → Analytics (ou Basic pour une simple log alert).
- **Activity log ≠ resource logs** : les lectures de blob ou requêtes SQL ne sont pas dans l'activity log.
- **Storage/Event Hubs de destination dans la même région** que la ressource : une réponse « un Event Hub central dans une autre région » pour des ressources régionales est fausse.
- **Plusieurs workspaces « pour séparer les accès »** : faux par défaut, on utilise resource-context ou table-level RBAC.
- **Conditional Access exige P1** ; risque, ID Protection, PIM exigent **P2** ; **lifecycle workflows exigent ID Governance**. « Coût minimal » + simple MFA → security defaults.
- **Carte à puce ≠ fédération** : Entra CBA fonctionne sans AD FS.
- **PTA seul = dépendance on-prem** : si l'énoncé veut aussi survivre à une panne on-prem ou les leaked credentials → PTA + PHS.
- **Cloud Sync en 2026** gère Exchange hybrid, password writeback et le hybrid join des appareils ; ce qui reste à Connect : volumes, règles avancées, références inter-forêts, configuration PTA/AD FS, device writeback.
- **Azure AD B2C** dans une réponse pour un **nouveau** projet client → piège : External ID (tenant externe).
- **Owner vs User Access Administrator vs RBAC Administrator** : pour seulement déléguer l'attribution de rôles (en limitant lesquels) → RBAC Administrator avec conditions (least privilege).
- **Custom role** quand un rôle intégré suffit → mauvaise réponse (plus d'admin).
- **Entra Domain Services ≠ AD DS sur VM** : pas de Domain Admin, exige PHS, trusts limités ; si contrôle total → AD DS sur VM.
- **Application proxy n'est que pour le web** (et RD Gateway) : SSH/SMB/client lourd → Private Access.
- **Managed HSM ne stocke pas de secrets ni de certificats** : « secrets + HSM » → Key Vault Premium.
- **Key Vault access policies** : réponse datée ; « least privilege par secret », « PIM » ou « séparation des tâches » → RBAC.
- **Purge protection est irréversible** et **exigée pour la CMK** ; soft delete seul ne suffit pas.
- **Blueprints** : retiré le 31/01/2027, donc avant ton examen → Deployment stacks + Template specs + Policy.
- **Management group par environnement** : contraire au CAF (environnements = abonnements).
- **Tags hérités du RG par défaut** : faux ; Policy `Modify` (« Inherit a tag from the resource group if missing ») + remediation task pour l'existant.
- **Un workspace par équipe ou « pour la volumétrie »** : faux ; un seul workspace sauf résidence, autre tenant ou rétention différente pour la même table.
- **Resource lock ReadOnly** peut casser des opérations qui sont des POST (lister les clés d'un Storage) ; pour « empêcher la suppression » → CanNotDelete.
- **Defender for Cloud vs Policy** : Policy impose/évalue ; le **rapport de conformité réglementaire** (ISO, PCI) est dans Defender for Cloud.
- **JIT VM access ou FIM avec Defender for Servers Plan 1** : non, ces fonctions exigent le **Plan 2**. **Rapport ISO 27001 ou attack path avec Foundational CSPM** : non, il se limite au MCSB ; il faut **Defender CSPM**.
- **Policy Conditional Access « Block all » sans exclure les comptes d'urgence** : risque de verrouillage du tenant → toujours exclure les break-glass et passer par report-only.
- **Easy Auth = autorisation complète** : faux, par défaut il authentifie seulement ; les rôles se vérifient dans l'app ou via l'app registration (assignation requise).

## Exercice d'architecture

**Durée : 45–60 min.** Lis l'étude de cas, note ta décision et sa justification pour chaque point, puis ouvre la solution.

### Étude de cas : Litware Pharma

**Environnement actuel**
- Siège à Lyon (UE), filiale à Boston (US) ; 18 000 employés.
- Forêt AD `litware.local` : 90 000 objets, un seul domaine. Litware vient d'acheter **Tailspin Bio** (forêt AD `tailspin.local`, 6 000 utilisateurs), **sans aucune connectivité réseau** entre les deux forêts ; la fusion des forêts n'est pas prévue avant 2 ans.
- Tenant Entra existant avec licences **Microsoft 365 E3** (inclut Entra ID P1).
- 40 abonnements Azure créés au fil de l'eau, tous sous Tenant Root Group ; pas de tags homogènes.
- Applications : **LIMS** (app web ASP.NET on-prem, authentification Windows intégrée) ; **QC-Legacy**, une app client-serveur qui interroge l'annuaire en **LDAP** et sera migrée sur VM Azure ; un portail **patients** à créer pour les participants aux essais cliniques.
- Splunk on-prem utilisé par le SOC actuel.

**Exigences métier**
1. Les participants aux essais doivent pouvoir s'inscrire au portail avec un e-mail ou un compte Google, avec la marque Litware.
2. Les chercheurs de CRO partenaires utilisent leur compte d'entreprise ; leurs accès (Teams, LIMS, site SharePoint) sont demandés, approuvés par un sponsor Litware et **expirent au bout de 6 mois**, puis sont recertifiés.
3. Les logs des ressources de l'UE doivent **rester dans l'UE** ; ceux des US aux US.
4. Les journaux d'audit des systèmes GxP doivent être conservés **10 ans**, inaltérables, au coût minimal ; ils ne sont relus qu'en cas d'inspection.

**Exigences techniques**
5. Les comptes Tailspin doivent pouvoir se connecter à Microsoft 365 dès le mois prochain. La synchronisation doit continuer si un serveur tombe.
6. Les techniciens de laboratoire n'ont le droit de se connecter qu'aux **horaires définis dans AD** ; l'entreprise doit aussi pouvoir se connecter au cloud en cas d'attaque ransomware sur les DC.
7. L'équipe plateforme ne doit avoir **Owner** sur la production que pendant ses interventions, avec approbation.
8. 30 Function Apps de traitement de données doivent lire le même compte Storage ; le droit doit être en place **avant** leur déploiement par le pipeline **GitHub Actions**, qui ne doit stocker **aucun secret**.
9. Les clés de chiffrement (CMK) des comptes Storage de données d'essais doivent être dans un **HSM mono-tenant** dont Litware détient seul le domaine de sécurité.
10. Le LIMS doit être accessible aux chercheurs en déplacement avec MFA, **sans VPN ni port entrant**.
11. Toute ressource doit être déployée dans une région UE ou US-East autorisée et porter le tag `CostCenter` de son RG ; la direction qualité veut un rapport de conformité **ISO 27001**.

**Contraintes** : minimiser l'administration ; least privilege ; pas de nouveaux serveurs on-prem au-delà d'agents légers.

**Décisions à prendre**
- D1. Synchronisation des deux forêts vers Entra ID.
- D2. Méthode d'authentification hybride.
- D3. Identités externes (patients et CRO) et gouvernance des accès partenaires, licences.
- D4. Accès privilégié et identités des workloads.
- D5. Accès au LIMS et à QC-Legacy.
- D6. Gestion des clés et des secrets.
- D7. Architecture de logs (résidence, SOC, rétention 10 ans).
- D8. Hiérarchie de gouvernance, Policy et conformité.

<details><summary>Solution commentée</summary>

**D1 — Microsoft Entra Cloud Sync pour Tailspin ; litware.local : Cloud Sync aussi**
- Tailspin est une **forêt déconnectée** : seul Cloud Sync sait la synchroniser sans connectivité inter-forêts (un agent léger dans chaque forêt). Plusieurs agents actifs = **HA** exigée (exigence 5).
- `litware.local` : 90 000 objets < 150 000 par domaine, pas de règles avancées citées → Cloud Sync convient et réduit l'administration. Connect Sync reste possible pour cette forêt (coexistence supportée) mais n'apporte rien ici.
- Pourquoi pas Connect Sync seul : ne gère pas les forêts déconnectées, un seul serveur actif (staging manuel).

**D2 — PTA (3 agents par forêt) + PHS activé en secours**
- Les **horaires de connexion AD** ne sont appliqués qu'avec PTA ou AD FS (exigence 6).
- « Se connecter en cas de ransomware sur les DC » → **PHS activé** en plus, pour basculer (manuellement) ; il apporte aussi les leaked credentials si P2 un jour.
- Pourquoi pas PHS seul : n'applique pas les horaires. Pourquoi pas AD FS : serveurs + WAP en DMZ, contraire à « pas de nouveaux serveurs » et « minimiser l'administration ».
- Note : pour Tailspin, PTA se configure à part de Cloud Sync (agents PTA dédiés).

**D3 — External ID (tenant externe) pour les patients ; B2B + entitlement management + access reviews pour les CRO ; licences P2**
- Patients : inscription libre-service, Google, branding → **Microsoft Entra External ID** dans un **tenant externe** séparé du personnel. Azure AD B2C n'est plus vendu aux nouveaux clients.
- CRO : **B2B collaboration** (leur propre compte) + **access package** (Teams, app LIMS, site SharePoint) demandé via une **connected organization**, approbation par un sponsor, **expiration à 6 mois** ; **access reviews** pour la recertification.
- Licences : ces fonctions de base sont dans **Entra ID P2** (M365 E3 ne contient que P1) ; les invités gouvernés sont facturés en **MAU**. ID Governance n'est nécessaire que pour les fonctions avancées (custom extensions, lifecycle workflows).
- Pourquoi pas inviter manuellement : pas d'expiration ni d'approbation. Pourquoi pas des comptes locaux : contraire à « leur compte d'entreprise ».

**D4 — PIM pour Owner ; user-assigned managed identity ; workload identity federation**
- Exigence 7 → **PIM** (P2) : attribution **éligible** d'Owner sur les abonnements de production, activation avec **approbation**, MFA, durée max. Pourquoi pas Conditional Access : contrôle la connexion, pas la détention du rôle.
- Exigence 8 → **une user-assigned MI** partagée par les 30 Function Apps, rôle **Storage Blob Data Reader** attribué **avant** le déploiement (scope : le compte Storage). Pourquoi pas system-assigned : 30 identités, rôle impossible à pré-attribuer.
- Pipeline → **workload identity federation** entre GitHub Actions et une app registration (ou une user-assigned MI) : aucun secret stocké. Pourquoi pas un service principal avec secret client : secret à stocker et faire tourner.

**D5 — Application proxy + KCD pour le LIMS ; Entra Domain Services pour QC-Legacy**
- LIMS = app web IWA → **Microsoft Entra application proxy** (private network connector sortant), SSO par **Kerberos Constrained Delegation**, Conditional Access avec MFA. Pourquoi pas Private Access : plus large et licence supplémentaire alors que l'app est web ; pourquoi pas VPN : interdit.
- QC-Legacy sur VM Azure, LDAP, aucun DC à gérer → **Microsoft Entra Domain Services** dans l'abonnement Identity ; **PHS est obligatoire** pour que les utilisateurs s'y authentifient (déjà activé en D2). Pourquoi pas AD DS sur VM : DC à patcher et sauvegarder.

**D6 — Managed HSM pour les CMK ; Key Vault Standard (RBAC) pour les secrets applicatifs**
- HSM mono-tenant + domaine de sécurité détenu par Litware → **Key Vault Managed HSM**, **purge protection** activée (exigée par la CMK Storage), local RBAC, private endpoint. Pourquoi pas Premium : multi-tenant, pas de souveraineté ; pourquoi pas Cloud HSM : pas d'intégration CMK avec les services PaaS.
- Secrets applicatifs (chaînes de connexion, certificats) : Managed HSM ne les stocke pas → **Key Vault** (Standard suffit), **un coffre par app / environnement / région**, **modèle RBAC**, Key Vault references + managed identity, autorotation.

**D7 — Un workspace UE + un workspace US ; Sentinel ; Storage immuable pour 10 ans ; Event Hubs pour Splunk pendant la transition**
- Résidence (exigence 3) → **deux workspaces** dans l'abonnement *Management* (un par géographie), diagnostic settings imposés par **Policy DeployIfNotExists**.
- SOC : **Microsoft Sentinel** sur ces workspaces (combinés ops + sécurité, table-level RBAC si besoin, ou workspaces sécurité séparés dans l'abonnement *Security* si le SOC l'exige). Tant que Splunk reste en service : diagnostic settings ou data export vers **Event Hubs** (un namespace par région, car la destination doit être dans la région de la ressource).
- GxP 10 ans inaltérables au coût minimal, relus rarement → **Storage account** avec **immutabilité (time-based retention)** et tier archive/cold. L'alternative table Auxiliary + long-term retention (jusqu'à 12 ans) est valable si l'on veut garder le KQL, mais l'inaltérabilité WORM et le coût minimal pointent vers Storage.
- Pourquoi pas un workspace unique : viole la résidence. Pourquoi pas Analytics 10 ans : trop cher.

**D8 — Hiérarchie Azure landing zones ; Policy au MG ; Defender for Cloud**
- Créer un *intermediate root* `Litware`, puis **Platform** (Security, Management, Connectivity, Identity), **Landing zones** (Corp pour LIMS/QC-Legacy, Online pour le portail patients), **Sandboxes**, **Decommissioned** ; définir Sandboxes comme **MG par défaut**. Environnements = abonnements, pas de MG.
- Initiative assignée à `Litware` : **Allowed locations** (Deny), **Require a tag on resource groups** (Deny) + **Inherit a tag from the resource group if missing** (Modify, remédiation pour l'existant).
- **Defender for Cloud** : ajouter le standard **ISO/IEC 27001:2022** au regulatory compliance dashboard.
- Pas de Blueprints (retiré le 31/01/2027) : environnements standard via **Deployment stacks** ; **lock CanNotDelete** sur le hub réseau.

</details>

**Pour aller plus loin en lab** (sandbox perso, ~1 h) : créer un workspace, poser un diagnostic setting Key Vault vers Log Analytics + Storage, passer une table custom en Auxiliary ; assigner la policy « Inherit a tag from the resource group if missing » et lancer une remediation task ; créer une user-assigned MI avec un rôle Storage puis l'attacher à une Function.

## Questions d'entraînement

**Q1.** *(Recommend a solution for routing logs)* Your company uses IBM QRadar on-premises as its SIEM. You need to send Azure SQL Database audit logs and Key Vault logs from the West Europe region to QRadar in near real time. The solution must minimize development effort. What should you include in the solution?
- A. A Log Analytics workspace and a scheduled query exported by Logic Apps
- B. Diagnostic settings that stream to an Azure Event Hubs namespace in West Europe
- C. Diagnostic settings that send logs to a storage account, read by QRadar every hour
- D. Microsoft Sentinel with a QRadar data connector

<details><summary>Réponse</summary>

**B.** Event Hubs est la destination de streaming prévue pour les SIEM tiers, et le namespace doit être dans la même région que les ressources régionales.
- A : pipeline à développer et pas du temps réel.
- C : batch horaire, pas du quasi temps réel.
- D : Sentinel est le SIEM Microsoft, il n'envoie pas les logs vers QRadar.
</details>

**Q2.** *(Recommend a logging solution)* You are designing Log Analytics workspaces for a company with one Microsoft Entra tenant and resources in France and the United States. Which **two** requirements justify deploying more than one workspace? Each correct answer presents a complete solution.
- A. Logs from French resources must be stored in the EU.
- B. Application teams must only see logs of the resources they manage.
- C. The same table must have 30-day retention for test resources and 2-year retention for production resources.
- D. The security team needs to query both operational and security data.
- E. Ingestion is expected to reach 150 GB per day.

<details><summary>Réponse</summary>

**A et C.** La résidence des données et une rétention différente pour la même table sont deux critères officiels pour ajouter un workspace.
- B : se règle avec le **resource-context RBAC** (accès par défaut) ou le table-level RBAC dans un seul workspace.
- D : plaide pour un workspace **combiné**.
- E : un gros volume plaide pour **consolider** (commitment tier, dedicated cluster ≥ 100 Go/j).
</details>

**Q3.** *(Recommend a logging solution)* A company ingests 2 TB per day of verbose firewall and proxy logs into Log Analytics. The logs are rarely queried, are needed only for audits for 5 years, and never trigger alerts. You need to minimize cost while keeping the data queryable with KQL in the workspace. Which table plan should you use?
- A. Analytics with 2-year interactive retention
- B. Basic
- C. Auxiliary with long-term retention
- D. Analytics with a data export rule to a storage account

<details><summary>Réponse</summary>

**C.** Auxiliary a l'ingestion la moins chère, il est prévu pour les logs verbeux d'audit peu consultés, se requête en KQL (lentement) et se garde jusqu'à 12 ans.
- A : ingestion au tarif standard, très cher à 2 To/j.
- B : moins cher qu'Analytics mais plus cher qu'Auxiliary ; on paie pour l'optimisation des requêtes, inutile ici.
- D : on paie quand même l'ingestion Analytics, et les données exportées ne se requêtent plus en KQL dans le workspace.
</details>

**Q4.** *(Recommend a monitoring solution)* Operations must receive an SMS when Azure schedules planned maintenance or reports a service incident that affects the regions and services used by their subscriptions. The solution must minimize administrative effort. What should you use?
- A. A metric alert on each virtual machine
- B. A Service Health alert (activity log alert) with an action group
- C. Resource Health for each resource
- D. An Application Insights availability test

<details><summary>Réponse</summary>

**B.** Service Health couvre les incidents, maintenances planifiées et avis de santé par région et service ; l'alerte est une activity log alert reliée à un action group (SMS).
- A : mesure les métriques de la VM, pas les incidents Azure.
- C : santé d'une ressource donnée, à configurer ressource par ressource, et pas les maintenances planifiées de la plateforme.
- D : teste la disponibilité d'une URL d'application.
</details>

**Q5–Q7 — Série oui/non.** *(Recommend an authentication solution)* Contoso has an on-premises AD DS forest synchronized to Microsoft Entra ID. Security requires that sign-in hours and account lockout configured in AD DS be enforced immediately when users sign in to Microsoft 365. The solution must minimize the number of on-premises servers.

**Q5.** Solution: You configure password hash synchronization with Seamless SSO. Does this meet the goal?

<details><summary>Réponse</summary>

**Non.** PHS valide le mot de passe dans le cloud : il n'applique pas les horaires de connexion, et l'état du compte arrive avec un délai (jusqu'à ~30 min pour un compte désactivé, verrouillage non synchronisé). Seamless SSO améliore seulement le confort de connexion.
</details>

**Q6.** Solution: You configure pass-through authentication and deploy three authentication agents. Does this meet the goal?

<details><summary>Réponse</summary>

**Oui.** PTA valide le mot de passe sur les DC au moment de la connexion : il applique compte désactivé, verrouillé, expiré et horaires. Il ne faut que des agents légers (3 recommandés pour la HA, possibles sur des serveurs existants).
</details>

**Q7.** Solution: You deploy an AD FS farm with Web Application Proxy servers and federate the domain. Does this meet the goal?

<details><summary>Réponse</summary>

**Non.** AD FS applique bien les règles du compte, mais il exige au moins 2 serveurs AD FS + 2 WAP en DMZ, des certificats et un load balancer : cela viole « minimize the number of on-premises servers ». C'est le piège classique « fonctionne mais ne respecte pas la contrainte ».
</details>

**Q8.** *(Recommend an identity management solution / authorizing access to on-premises resources — glisser-déposer)* Match each requirement to the most appropriate service. Each service may be used once, more than once, or not at all.

| Requirement | Services |
|---|---|
| 1. Consumers sign up to a new retail app with Facebook or email OTP | Microsoft Entra External ID (external tenant) |
| 2. Supplier staff access a SharePoint site with their own Microsoft Entra accounts | B2B collaboration |
| 3. Remote employees access an on-premises intranet web app with MFA, no inbound ports | Microsoft Entra application proxy |
| 4. Developers reach on-premises Linux servers over SSH without a VPN | Microsoft Entra Private Access |
| 5. A legacy app moved to an Azure VM requires LDAP binds and Kerberos, no DCs to manage | Microsoft Entra Domain Services |
| 6. Synchronize a newly acquired AD forest that has no network connectivity to the main forest | Microsoft Entra Cloud Sync |
| | Azure AD B2C · Microsoft Entra Connect Sync · AD DS on Azure VMs |

<details><summary>Réponse</summary>

1 → **External ID (tenant externe)** : CIAM pour les nouveaux clients ; B2C n'est plus vendu aux nouveaux clients.
2 → **B2B collaboration** : invités qui gardent leur identité.
3 → **Application proxy** : app web, connecteur sortant, Conditional Access.
4 → **Private Access** : SSH n'est pas du web, app proxy ne sait pas faire ; remplace le VPN pour tout TCP/UDP.
5 → **Entra Domain Services** : LDAP/Kerberos managés (AD DS sur VM = DC à gérer).
6 → **Cloud Sync** : seul outil qui gère les forêts déconnectées (Connect Sync non).
Distracteurs inutilisés : Azure AD B2C (legacy), Connect Sync, AD DS sur VM.
</details>

**Q9.** *(Recommend a solution for authorizing access to Azure resources)* You plan to deploy 25 Azure Container Apps and 5 virtual machines that must all read secrets from the same key vault. The role assignment must exist before the resources are deployed, and the number of role assignments must be minimized. What should you use?
- A. A system-assigned managed identity for each resource and an access policy on the vault
- B. One user-assigned managed identity assigned the Key Vault Secrets User role on the vault
- C. A service principal with a client secret stored in App Configuration
- D. A Microsoft Entra security group containing the system-assigned identities

<details><summary>Réponse</summary>

**B.** Une user-assigned MI existe indépendamment des ressources, se pré-autorise et se partage entre types de ressources différents : une seule attribution de rôle, en RBAC.
- A : 30 identités, impossible avant le déploiement, et access policies = legacy.
- C : un secret à gérer et faire tourner.
- D : moins d'attributions, mais les identités n'existent qu'après le déploiement, et les changements de groupe d'une MI mettent des heures à s'appliquer.
</details>

**Q10.** *(Recommend a solution to manage secrets, certificates, and keys)* A bank needs customer-managed keys for Azure Storage and Azure SQL Database. Keys must be stored in FIPS 140-3 Level 3 validated HSMs in a single-tenant service, and only the bank's security officers, not subscription owners, can control key access. The solution must minimize operational overhead. What should you recommend?
- A. Azure Key Vault Standard with RBAC
- B. Azure Key Vault Premium with access policies
- C. Azure Key Vault Managed HSM with purge protection
- D. Azure Cloud HSM

<details><summary>Réponse</summary>

**C.** Managed HSM est mono-tenant, FIPS 140-3 L3, PaaS intégré aux CMK Storage/SQL ; son **local RBAC** et le **security domain** détenu par le client empêchent les admins d'abonnement de contourner les contrôles. La purge protection est exigée pour la CMK.
- A : clés logicielles (FIPS 140-2 L1).
- B : HSM multi-tenant, et access policies = legacy (un Contributor peut s'auto-attribuer l'accès).
- D : mono-tenant mais pensé pour les apps IaaS (PKCS#11) : pas d'intégration CMK avec les services PaaS, plus d'exploitation.
</details>

**Q11.** *(Recommend a structure for management groups, subscriptions, and resource groups / managing compliance)* A company has 60 subscriptions. New resources must be deployed only to approved EU regions, existing non-compliant resources must be reported, and the solution must apply automatically to future subscriptions with minimal administrative effort. What should you do?
- A. Create an Azure Blueprint per subscription that contains an allowed-locations policy
- B. Assign the built-in Allowed locations policy with the Deny effect to a management group that contains all subscriptions
- C. Apply a ReadOnly resource lock to each subscription outside the EU
- D. Create a custom RBAC role with NotActions for non-EU regions

<details><summary>Réponse</summary>

**B.** Une assignation Policy à un management group s'hérite par tous les abonnements actuels et futurs ; Deny bloque les nouveaux déploiements et l'évaluation de conformité signale l'existant.
- A : Blueprints est retiré le 31/01/2027, et une assignation par abonnement = beaucoup d'administration.
- C : un lock empêche la modification/suppression, il ne filtre pas les régions.
- D : RBAC contrôle des actions, pas des propriétés comme la région (on ne peut pas exprimer « région » dans NotActions).
</details>

**Q12.** *(Recommend a solution for identity governance)* Contoso has Microsoft Entra ID P2. HR wants employee access to be removed automatically on the employee's last day, with tasks such as disabling the account and removing group memberships triggered by the employeeLeaveDateTime attribute. Guests must also be reviewed every quarter. Which **two** statements are correct?
- A. Lifecycle workflows can automate the leaver tasks, but require Microsoft Entra ID Governance licenses.
- B. Lifecycle workflows are included in Microsoft Entra ID P2.
- C. Quarterly access reviews of guest users are available with Microsoft Entra ID P2.
- D. Entitlement management access reviews require Microsoft Entra ID P1 only.
- E. PIM for Groups can automatically disable accounts on the leave date.

<details><summary>Réponse</summary>

**A et C.** Les lifecycle workflows (joiner/mover/leaver, déclencheur employeeLeaveDateTime) sont réservés à **ID Governance** (add-on sur P1/P2) ; les access reviews de base (dont les invités) font partie de **P2**.
- B : faux, P2 ne reçoit plus de nouvelles fonctions IGA.
- D : faux, access reviews et entitlement management exigent au moins P2.
- E : PIM for Groups donne une appartenance juste-à-temps, il n'automatise pas les départs.
</details>

## Auto-test
1. Une entreprise veut envoyer les logs de toutes ses ressources vers Splunk on-prem en quasi temps réel. Que recommander ?
<details><summary>Réponse</summary>Diagnostic settings vers <b>Event Hubs</b> (un namespace par région des ressources), consommé par Splunk.</details>

2. Des admins doivent avoir le rôle Owner sur la production seulement quand ils en ont besoin, avec approbation et pour 4 h max.
<details><summary>Réponse</summary><b>PIM</b> : attribution éligible, activation juste-à-temps avec approbation et durée maximale (Entra ID P2 ou ID Governance).</details>

3. 50 instances d'une Function doivent accéder au même compte Storage, l'autorisation doit exister avant le déploiement.
<details><summary>Réponse</summary>Une <b>user-assigned managed identity</b> partagée, avec un rôle RBAC Storage (data plane) attribué à l'avance.</details>

4. Une app ASP.NET on-prem doit être accessible aux employés en télétravail avec MFA, sans VPN ni ouverture de port entrant.
<details><summary>Réponse</summary><b>Microsoft Entra application proxy</b> (private network connector sortant, SSO KCD si IWA) + Conditional Access (P1).</details>

5. Chaque ressource doit porter le tag CostCenter de son resource group, automatiquement.
<details><summary>Réponse</summary><b>Azure Policy</b> avec l'effet <b>Modify</b> (« Inherit a tag from the resource group if missing ») + tâche de remédiation pour l'existant.</details>

## Sources
- AZ-305 study guide (skills measured as of April 17, 2026) : https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305
- Azure Monitor Logs, table plans : https://learn.microsoft.com/en-us/azure/azure-monitor/logs/data-platform-logs
- Design a Log Analytics workspace architecture : https://learn.microsoft.com/en-us/azure/azure-monitor/logs/workspace-design
- Diagnostic settings : https://learn.microsoft.com/en-us/azure/azure-monitor/data-collection/diagnostic-settings
- Microsoft Sentinel overview (Defender portal, retrait du portail Azure) : https://learn.microsoft.com/en-us/azure/sentinel/overview
- Choose hybrid authentication (PHS / PTA / federation) : https://learn.microsoft.com/en-us/entra/identity/hybrid/connect/choose-ad-authn
- What is Microsoft Entra Cloud Sync : https://learn.microsoft.com/en-us/entra/identity/hybrid/cloud-sync/what-is-cloud-sync
- Cloud Sync vs Connect Sync decision guide : https://learn.microsoft.com/en-us/entra/identity/hybrid/cloud-sync/connect-to-cloud-sync-decision-guide
- External ID overview (B2B, tenant externe, B2C legacy) : https://learn.microsoft.com/en-us/entra/external-id/external-identities-overview
- Azure AD B2C overview (fin de vente au 1er mai 2025) : https://learn.microsoft.com/en-us/azure/active-directory-b2c/overview
- Managed identities best practices : https://learn.microsoft.com/en-us/entra/identity/managed-identities-azure-resources/managed-identity-best-practice-recommendations
- Azure custom roles : https://learn.microsoft.com/en-us/azure/role-based-access-control/custom-roles
- Microsoft Entra application proxy : https://learn.microsoft.com/en-us/entra/identity/app-proxy/overview-what-is-app-proxy
- Global Secure Access / Private Access : https://learn.microsoft.com/en-us/entra/global-secure-access/overview-what-is-global-secure-access
- Entra Domain Services trusts : https://learn.microsoft.com/en-us/entra/identity/domain-services/concepts-forest-trust
- Choose a key management solution : https://learn.microsoft.com/en-us/azure/security/fundamentals/key-management-choose
- Managed HSM overview : https://learn.microsoft.com/en-us/azure/key-vault/managed-hsm/overview
- Dedicated HSM (retrait, Cloud HSM successeur) : https://learn.microsoft.com/en-us/azure/dedicated-hsm/overview
- Key Vault RBAC vs access policies (défaut API 2026-02-01) : https://learn.microsoft.com/en-us/azure/key-vault/general/rbac-access-policy
- Key Vault soft delete & purge protection : https://learn.microsoft.com/en-us/azure/key-vault/general/soft-delete-overview
- Secure your Azure Key Vault (un coffre par app/env/région, rotation) : https://learn.microsoft.com/en-us/azure/key-vault/general/secure-key-vault
- Management groups : https://learn.microsoft.com/en-us/azure/governance/management-groups/overview
- CAF – management groups / Azure landing zones : https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/ready/landing-zone/design-area/resource-org-management-groups
- Azure Policy effects : https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-basics
- Azure Blueprints (retrait 31/01/2027) : https://learn.microsoft.com/en-us/azure/governance/blueprints/overview
- Defender for Cloud regulatory compliance : https://learn.microsoft.com/en-us/azure/defender-for-cloud/concept-regulatory-compliance-standards
- Entra ID Governance licensing : https://learn.microsoft.com/en-us/entra/id-governance/licensing-fundamentals
- Plan a Conditional Access deployment : https://learn.microsoft.com/en-us/entra/identity/conditional-access/plan-conditional-access
- App Service built-in authentication (Easy Auth) : https://learn.microsoft.com/en-us/azure/app-service/overview-authentication-authorization
- Defender for Cloud, Foundational CSPM vs Defender CSPM : https://learn.microsoft.com/en-us/azure/defender-for-cloud/concept-cloud-security-posture-management
- Defender for Servers, Plan 1 vs Plan 2 : https://learn.microsoft.com/en-us/azure/defender-for-cloud/defender-for-servers-overview
