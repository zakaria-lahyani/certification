# Autorisation : RBAC, PIM, managed identities, accès on-premises — AZ-305
> Fiche détaillée du sujet « Autorisation » de la mind map de [01 — Identité, gouvernance et monitoring](../01-identite-gouvernance-monitoring.md). Domaine officiel : **Design identity, governance, and monitoring solutions (25–30 %)** — *Design authentication and authorization solutions* : Recommend a solution for authorizing access to Azure resources · Recommend a solution for authorizing access to on-premises resources.

## L'essentiel en 5 lignes

- **Principe : moindre privilège.** Rôle intégré au plus petit **scope**, attribué à un groupe, et activé seulement quand il sert (**PIM**).
- Plan de contrôle ≠ plan de données : Owner ne lit ni blobs ni secrets sans rôle **data plane** (Storage Blob Data Reader…).
- **PIM** (P2 ou ID Governance) : attribution **éligible**, activation juste-à-temps avec MFA, justification, approbation et durée limitée.
- Managed identity **system-assigned** : liée à sa ressource ; **user-assigned** : partagée, droits donnés **avant** le déploiement, créations en masse.
- On-premises : **application proxy** pour le web, **Private Access** pour tout TCP/UDP, **Domain Services** pour LDAP/Kerberos sans DC (**exige PHS**).

> Prérequis AZ-104 (attribuer, créer un custom role) : [Azure RBAC](../../../04-az-104/topics/01-identites-gouvernance/02-azure-rbac.md) · [Entra ID](../../../04-az-104/topics/01-identites-gouvernance/01-entra-id.md). L'accès aux secrets est dans [06 — Secrets](06-secrets.md), les management groups dans [07 — Gouvernance](07-gouvernance.md).

## Azure RBAC : le bon rôle au plus petit scope

### Modèle et règles de conception
- **Rôle** = actions (plan de contrôle) et **DataActions** (plan de données) ; **attribution** = rôle + principal + scope ; héritage vers le bas, **cumulatif** (pas de « deny » via un rôle).
- **Deny assignments** : posés par Azure (Deployment stacks avec deny settings, managed applications), ils l'emportent sur les attributions.
- Bonnes pratiques : attribuer à des **groupes** Entra, au **scope le plus bas** utile, limiter les **Owner** (**3 au plus** par abonnement recommandés), préférer un rôle de **fonction** à Owner/Contributor.

### Rôles à connaître

| Rôle | Peut | Ne peut pas |
|---|---|---|
| **Owner** | Tout, y compris attribuer des rôles | — |
| **Contributor** | Gérer toutes les ressources | Attribuer des rôles (`Microsoft.Authorization/*/Write` exclu) |
| **Reader** | Lire | Modifier |
| **User Access Administrator** | Gérer les accès (attributions) | Gérer les ressources |
| **Role Based Access Control Administrator** | Créer/supprimer des attributions, **limitable par conditions** | Gérer les ressources |
| Rôles data plane (Storage Blob Data *, Key Vault Secrets User/Officer, Key Vault Crypto *) | Accéder aux données | — |

### Déléguer la gestion des accès avec conditions
- **Role Based Access Control Administrator** + **condition** : limiter **quels rôles** le délégué peut attribuer, **à quels types de principaux** (ex. service principals seulement) ou **à quels principaux**.
- Exemple de rôle intégré déjà contraint : **Key Vault Data Access Administrator** (ne peut attribuer que des rôles Key Vault).
- Les conditions de délégation sont **gratuites**.

### Custom roles et limites

| Élément | Limite / règle |
|---|---|
| Custom roles par tenant | **5 000** (2 000 dans Azure opéré par 21Vianet) |
| AssignableScopes | Abonnements, RG, ou **un seul management group** ; pas la racine `/`, pas de jokers ; 2 000 scopes max |
| Custom role avec `DataActions` | **Non attribuable au scope management group** |
| Attributions par abonnement | **5 000** (limite fixe ; attributions éligibles PIM et celles au scope MG non comptées) |
| Attributions par management group | **500** |

Réduire le nombre d'attributions : attribuer à des **groupes**, monter au scope supérieur, supprimer les attributions orphelines (« Identity not found »).

### ABAC et rôles Entra
- **ABAC** : conditions sur attributs (tags d'index blob, préfixe de chemin, conteneur) pour affiner un rôle Storage → éviter de multiplier les comptes Storage.
- **Rôles Entra** (Global Administrator, User Administrator, Application Administrator…) administrent l'**annuaire** ; **rôles Azure** administrent les **ressources**. Un Global Administrator peut **s'élever** en User Access Administrator sur la racine `/` (à réserver aux urgences).

## PIM : des droits privilégiés juste-à-temps

### Fonctions
- Accès **just-in-time** et **time-bound** (dates de début et fin), **approbation**, **MFA** à l'activation, **justification**, **notifications**, **access reviews** des rôles, **historique d'audit**.
- Garde-fous : impossible de retirer la **dernière** attribution active Global Administrator ou Privileged Role Administrator.
- **Éligible** : le rôle doit être activé avant usage ; **actif** : utilisable immédiatement (permanent ou time-bound).
- Durée maximale d'activation configurable de **1 à 24 heures**.

### Ce que PIM couvre

| Fournisseur | Exemples |
|---|---|
| **Rôles Entra** | Global Administrator, Security Administrator |
| **Rôles Azure** | Owner, Contributor, User Access Administrator sur MG/abonnement/RG/ressource |
| **PIM for Groups** | Rendre JIT l'appartenance ou la propriété d'un groupe (qui porte plusieurs rôles ou accès) |
| **App roles** | Préversion (Microsoft 365 E7) |

Licence : **Entra ID P2** ou **ID Governance**. Si la licence expire : attributions éligibles **supprimées**, attributions actives time-bound deviennent **permanentes**.

### Décision PIM vs permanent

| Situation | Choix |
|---|---|
| Owner prod, Global Admin, accès rare et privilégié | **PIM éligible** + approbation + MFA |
| Prestataire 3 mois | Attribution **active time-bound** |
| Plusieurs rôles à activer ensemble | **PIM for Groups** |
| Comptes d'urgence (break-glass) | **Permanent** actif, exclus du CA, surveillés par alerte |
| Identité de service | **Managed identity**, rôle permanent au scope minimal |
| Lecture quotidienne non sensible | Permanent, scope minimal |

## Managed identities : system-assigned ou user-assigned

### System-assigned vs user-assigned

| Exigence | Choix | Raison officielle |
|---|---|---|
| Audit « quelle ressource a fait l'action » | **System-assigned** | Une identité par ressource |
| Permissions supprimées avec la ressource | **System-assigned** | Cycle de vie lié |
| Plusieurs ressources (même de **types différents**) avec les mêmes droits | **User-assigned** | Une attribution au lieu de N |
| **Rôle attribué avant le déploiement** | **User-assigned** | L'identité existe avant la ressource |
| Créations rapides en masse (scale-out, éphémères) | **User-assigned** | Limite de création d'objets Entra (**429**) ; une system-assigned supprimée compte jusqu'à sa purge (**30 jours**) |
| Processus d'approbation pour chaque nouvelle identité | **User-assigned** | Moins d'identités à approuver |

### Points de conception
- Les **attributions de rôle ne sont pas supprimées** avec l'identité : nettoyer les « Identity not found ».
- Jetons mis en cache ~**24 h** : un changement d'**appartenance à un groupe** peut mettre des heures à s'appliquer → attribuer le rôle **directement** à une user-assigned MI.
- Rôles de gestion : **Managed Identity Contributor** (créer, modifier, supprimer des user-assigned) et **Managed Identity Operator** (assigner une MI à une ressource).
- Hors Azure : **workload identity federation** sur la user-assigned MI (voir [04 — Identités](04-identites.md)).

## Application proxy : publier une app web on-premises

- **Microsoft Entra application proxy** = service cloud + **private network connector** installé sur un Windows Server on-prem ; connexions **sortantes** uniquement (80/443), **aucun port entrant**, pas de DMZ.
- **Pré-authentification** Entra ID : Conditional Access, MFA, appareil conforme avant d'atteindre l'app.
- SSO vers l'app : **IWA via Kerberos Constrained Delegation (KCD)**, **header-based** (PingAccess), formulaires, **SAML / WS-Fed**, coffre de mots de passe, **Remote Desktop Gateway**, clients riches MSAL, API REST, WebSockets.
- Même connecteur que **Private Access** (Global Secure Access).
- Destiné aux **utilisateurs distants** ; pas pour l'accès des utilisateurs internes sur le LAN.
- Licence : **Entra ID P1** (ou P2).

## Private Access : remplacer le VPN
- **Microsoft Entra Private Access** (Global Secure Access) : accès Zero Trust à **toute app TCP/UDP** (RDP, SSH, SMB, client lourd) sans VPN, avec Conditional Access par app.
- **Client Global Secure Access** requis sur l'appareil.
- **Quick Access** (remplacement rapide du VPN, plages larges) puis **apps Global Secure Access** par application (segmentation fine).
- Licence : **Entra Suite** ou Private Access standalone (avec P1/P2).

## Entra Domain Services : LDAP et Kerberos sans DC à gérer

### Ce que c'est
- Domaine AD **managé** : **deux contrôleurs de domaine** gérés par Microsoft (patch, sauvegarde), jonction de domaine, **GPO**, **LDAP / LDAPS**, **Kerberos**, **NTLM**.
- Synchronisation **à sens unique** depuis Entra ID (pas d'écriture vers Entra).
- **Exige PHS** pour les utilisateurs synchronisés (les anciens hashs NTLM/Kerberos ne sont synchronisés qu'une fois Domain Services activé) ; les utilisateurs **cloud-only** doivent **changer leur mot de passe** avant de pouvoir se connecter.
- Pas de **Domain Admins** ni **Enterprise Admins** : groupe *AAD DC Administrators* aux droits limités.
- Connectivité vers l'on-prem : **VPN** ou **ExpressRoute**.

### SKU

| SKU | Objets | Authentifications/heure | Sauvegarde | Forest trusts |
|---|---|---|---|---|
| **Standard** | jusqu'à 25 000 | 3 000 | tous les 5 jours | Non |
| **Enterprise** | 25 001 à 100 000 | 10 000 | tous les 3 jours | **Oui (minimum)** |
| **Premium** | 100 001 à 500 000 | 70 000 | quotidienne | Oui |

SKU modifiable après création. RPO 5 jours ; RTO de 2 heures à 4 jours selon le scénario.

### Forest trusts
- Trusts **sortants à sens unique** vers des forêts on-prem : jusqu'à **5** (créés dans l'Entra admin center, le trust entrant étant créé côté on-prem par un admin AD).
- En **préversion** : trusts **bidirectionnels** et trusts à sens unique **entrants**. En production, retenir les trusts sortants à sens unique.
- DNS : **conditional forwarders** obligatoires ; si le domaine on-prem utilise le même suffixe UPN, connexion en **sAMAccountName**.

### Domain Services vs AD DS sur VM

| Exigence | Domain Services | AD DS sur VM Azure |
|---|---|---|
| Pas de DC à patcher, sauvegarder | **Oui** | Non |
| Domain Admins, schéma, trusts complexes, extensions | Non | **Oui** |
| Prolonger le domaine on-prem existant dans Azure | Non (domaine distinct) | **Oui** (DC supplémentaires, abonnement *Identity* des landing zones) |
| App legacy LDAP/Kerberos migrée, utilisateurs Entra | **Oui** | Possible mais plus lourd |

**Azure Arc** complète l'ensemble : gérer des serveurs on-prem avec RBAC, Policy, Defender, managed identity.

## Tableaux de comparaison / de décision

### Accéder à une ressource on-prem

| Exigence | Choix | Pourquoi pas les autres |
|---|---|---|
| App web interne (IWA) pour télétravailleurs, sans VPN, sans port entrant, MFA | **Application proxy** + KCD | Private Access : plus large et licence en plus ; VPN : accès réseau complet |
| RDP, SSH, partages SMB, client lourd, remplacer le VPN | **Private Access** | App proxy = web (et RD Gateway) |
| App migrée sur VM Azure qui exige LDAP/Kerberos, sans DC à gérer | **Entra Domain Services** | AD DS sur VM : DC à exploiter |
| Domain Admins requis, extension du domaine existant | **AD DS sur VM Azure** | Domain Services ne donne pas ces droits |
| Gérer des serveurs on-prem comme des ressources Azure | **Azure Arc** | — |

### Accéder à une ressource Azure

| Exigence | Choix |
|---|---|
| L'équipe app gère ses ressources mais pas les accès | **Contributor** sur son RG |
| L'équipe app attribue des rôles mais seulement certains rôles data | **RBAC Administrator + condition** |
| Lecture des blobs d'un seul conteneur ou préfixe | **Storage Blob Data Reader + condition ABAC** |
| Owner prod rare | **PIM éligible** |
| App App Service vers SQL et Key Vault | **Managed identity** + rôles data plane |
| 50 instances éphémères avec les mêmes droits | **User-assigned MI** |

## Pièges d'examen
- **Contributor pour donner des accès** : non, il faut Owner, User Access Administrator ou RBAC Administrator.
- **Owner peut lire les blobs** via Entra : non, pas sans rôle data plane (il peut seulement lire les clés d'accès s'il y en a).
- **Custom role avec DataActions au scope MG** : impossible ; et AssignableScopes ne peut contenir qu'**un** MG.
- **Changer le groupe d'une managed identity** et s'attendre à un effet immédiat : jusqu'à ~24 h (cache de jetons).
- **System-assigned MI pour des droits nécessaires pendant le déploiement** : impossible, l'identité n'existe pas encore → user-assigned.
- **App proxy pour RDP/SSH génériques** : c'est Private Access (app proxy publie le web et RD Gateway).
- **Entra Domain Services sans PHS** : les utilisateurs synchronisés ne peuvent pas s'authentifier.
- **Forest trust en SKU Standard** : non, **Enterprise minimum**.
- **Domain Services = extension de l'AD on-prem** : faux, c'est un domaine distinct relié par trust ; pour étendre le domaine, AD DS sur VM.
- **PIM avec P1** : non, P2 ou ID Governance.

## Questions flash
1. Combien d'attributions de rôle Azure par abonnement et par management group ?
<details><summary>Réponse</summary>

**5 000** par abonnement (limite fixe) et **500** par management group.
</details>

2. Comment permettre à une équipe d'attribuer uniquement des rôles Storage Blob Data sur son RG ?
<details><summary>Réponse</summary>

**Role Based Access Control Administrator** avec une **condition** limitant les rôles attribuables.
</details>

3. Un custom role contenant des DataActions peut-il être attribué à un management group ?
<details><summary>Réponse</summary>

**Non.**
</details>

4. Que deviennent les attributions éligibles si la licence P2 expire ?
<details><summary>Réponse</summary>

Elles sont **supprimées** ; les attributions actives time-bound deviennent **permanentes**.
</details>

5. Quel type de managed identity pour 200 VM éphémères créées en rafale avec les mêmes droits ?
<details><summary>Réponse</summary>

**User-assigned** : une seule attribution, pas de création massive d'objets Entra (erreurs 429).
</details>

6. Pourquoi un ajout de MI à un groupe Entra ne donne-t-il pas l'accès immédiatement ?
<details><summary>Réponse</summary>

Les jetons des managed identities sont mis en cache environ **24 h** ; attribuer le rôle directement à la MI.
</details>

7. Quel composant installer on-prem pour application proxy, et quels flux ouvrir ?
<details><summary>Réponse</summary>

Le **private network connector** sur Windows Server, flux **sortants** 80/443 seulement, aucun port entrant.
</details>

8. Quel SSO application proxy utilise-t-il pour une app IWA ?
<details><summary>Réponse</summary>

**Kerberos Constrained Delegation (KCD)**.
</details>

9. Quelle SKU minimale de Domain Services pour un forest trust, et combien de trusts sortants ?
<details><summary>Réponse</summary>

**Enterprise** ; jusqu'à **5** trusts sortants à sens unique.
</details>

10. Que doit faire un utilisateur cloud-only avant d'utiliser Entra Domain Services ?
<details><summary>Réponse</summary>

**Changer son mot de passe** pour générer les hashs NTLM/Kerberos ; les utilisateurs synchronisés exigent PHS.
</details>

## Exemples CLI, PowerShell et Bicep (approfondissement)

Syntaxe de mise en œuvre : utile en lab, rarement demandée telle quelle à l'AZ-305 (examen de conception).

### Azure RBAC : le bon rôle au plus petit scope — Déléguer la gestion des accès avec conditions

```bash
# Le délégué ne peut attribuer QUE Storage Blob Data Reader / Contributor sur le RG
az role assignment create --assignee <id-groupe-equipe-app> \
  --role "Role Based Access Control Administrator" \
  --scope /subscriptions/<sub>/resourceGroups/rg-app \
  --condition-version "2.0" \
  --condition "((!(ActionMatches{'Microsoft.Authorization/roleAssignments/write'})) OR (@Request[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {2a2b9908-6ea1-4ae2-8e65-a410df84e7d1, ba92f5b4-2d11-453d-a403-e96b0029c9fe}))"
```

### Azure RBAC : le bon rôle au plus petit scope — ABAC et rôles Entra

```bicep
// Donner à une user-assigned MI la lecture des blobs d'un compte (scope minimal)
resource ra 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storage.id, uami.id, 'blob-reader')
  scope: storage
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1')
    principalId: uami.properties.principalId
    principalType: 'ServicePrincipal'
  }
}
```

### Managed identities : system-assigned ou user-assigned — Points de conception

```bash
az identity create -g rg-app -n id-orders
az webapp identity assign -g rg-app -n app-orders \
  --identities /subscriptions/<sub>/resourceGroups/rg-app/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-orders
```

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — compétences « authorizing access to Azure resources / on-premises resources » (as of April 17, 2026)
- https://learn.microsoft.com/en-us/azure/role-based-access-control/best-practices — limiter le nombre d'Owner (3 au plus par abonnement)
- https://learn.microsoft.com/en-us/azure/role-based-access-control/troubleshoot-limits — 5 000 attributions par abonnement, 500 par MG, réduction du nombre d'attributions
- https://learn.microsoft.com/en-us/azure/role-based-access-control/custom-roles — 5 000 custom roles, AssignableScopes, DataActions et MG
- https://learn.microsoft.com/en-us/azure/role-based-access-control/delegate-role-assignments-overview — RBAC Administrator, conditions de délégation, Key Vault Data Access Administrator
- https://learn.microsoft.com/en-us/entra/id-governance/privileged-identity-management/pim-configure — fonctions PIM, éligible/actif, fournisseurs, licence et expiration, durée d'activation 1 à 24 h
- https://learn.microsoft.com/en-us/entra/identity/managed-identities-azure-resources/managed-identity-best-practice-recommendations — system vs user-assigned, 429, purge 30 jours, cache 24 h, rôles orphelins
- https://learn.microsoft.com/en-us/entra/identity/app-proxy/overview-what-is-app-proxy — connecteur sortant, préauthentification, méthodes de SSO, licence P1
- https://learn.microsoft.com/en-us/entra/global-secure-access/concept-private-access — Private Access, client GSA, Quick Access, apps par application
- https://learn.microsoft.com/en-us/entra/identity/domain-services/administration-concepts — SKU (objets, authentifications, sauvegardes), PHS, mots de passe cloud-only
- https://learn.microsoft.com/en-us/entra/identity/domain-services/tutorial-create-forest-trust — Enterprise minimum pour les forest trusts
- https://learn.microsoft.com/en-us/entra/identity/domain-services/concepts-forest-trust — 5 trusts sortants, préversion des autres directions, conditional forwarders, sAMAccountName
