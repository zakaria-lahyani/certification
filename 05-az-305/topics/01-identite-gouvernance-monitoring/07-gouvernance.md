# Gouvernance : management groups, Policy, Defender for Cloud, gouvernance des identités — AZ-305
> Fiche détaillée du sujet « Gouvernance » de la mind map de [01 — Identité, gouvernance et monitoring](../01-identite-gouvernance-monitoring.md). Domaine officiel : **Design identity, governance, and monitoring solutions (25–30 %)** — *Design governance* : Recommend a structure for management groups, subscriptions, and resource groups, and a strategy for resource tagging · Recommend a solution for managing compliance · Recommend a solution for identity governance.

## L'essentiel en 5 lignes

- **Principe : RBAC dit qui agit, Policy quelles propriétés sont permises, un lock ce que personne ne supprime** ; posés sur les management groups.
- Hiérarchie : MG (**6 niveaux**, **10 000**) → abonnements → RG ; CAF : hiérarchie plate, **sans MG par environnement**, modèle Azure landing zones.
- Policy : `deny` bloque, `modify` et `deployIfNotExists` corrigent avec **managed identity + remediation task** ; les tags ne sont **pas hérités** par défaut.
- Conformité : **Defender CSPM** pour les standards (ISO, PCI) et l'attack path ; **Defender for Servers P2** pour JIT, FIM et scan agentless.
- Identités : **access reviews** recertifient, **access packages** donnent en libre-service avec expiration, **PIM** juste-à-temps, **lifecycle workflows** (ID Governance).

> Prérequis AZ-104 : [Gouvernance (Policy, locks, tags)](../../../04-az-104/topics/01-identites-gouvernance/03-gouvernance.md) · [Coûts](../../../04-az-104/topics/01-identites-gouvernance/04-couts.md) · [ARM et Bicep](../../../04-az-104/topics/03-compute/01-arm-bicep.md). Le cadre d'adoption global (CAF, landing zones) est repris dans [05 — CAF](../05-infra-migration-reseau/01-caf.md) ; PIM est détaillé dans [05 — Autorisation](05-autorisation.md).

## Organiser management groups, abonnements, RG et tags

### Règles techniques

| Règle | Valeur |
|---|---|
| MG par répertoire | **10 000** |
| Profondeur | **6 niveaux** (hors racine et hors niveau abonnement) |
| Parents | **Un seul** parent par MG ou abonnement |
| Racine | *Tenant Root Group*, ID = **ID du tenant** ; ne peut être ni déplacé ni supprimé |
| Nouveaux abonnements | Placés **sous la racine** par défaut → définir un **default management group** |
| Accès à la racine | Un **Global Administrator** doit **s'élever** (User Access Administrator) pour y accéder au départ |
| Protection de la hiérarchie | Paramètre **« Require authorization »** : créer un MG exige une permission explicite |
| Cache | ARM met en cache la hiérarchie jusqu'à **30 minutes** (un déplacement peut tarder à être reflété) |
| Diagnostic settings d'un MG | Via **REST API** (pas le portail) |

Rôles : **Management Group Contributor** (créer, déplacer, supprimer), **Management Group Reader**, **Resource Policy Contributor** (gérer les policies). Déplacer un abonnement exige des droits sur l'abonnement **et** sur le MG cible.

### Recommandations CAF
- **3 à 4 niveaux** au plus ; regrouper par **besoin de gouvernance** (policies, accès), pas par organigramme.
- **Pas de MG par environnement** (dev/test/prod) : environnements = **abonnements distincts** dans le même MG, sinon les policies divergent.
- **Pas de MG par région**, sauf exigence de résidence ou de souveraineté.
- **Peu de policies à la racine** ; les assigner à l'*intermediate root* de l'entreprise.
- **RBAC des équipes applicatives au niveau abonnement/RG**, pas au MG ; les équipes plateforme utilisent **PIM**.
- **Sandbox MG** pour l'expérimentation (policies souples, isolée du réseau d'entreprise), **default MG** pour les nouveaux abonnements.

### Hiérarchie Azure landing zones

| MG | Contenu | Exemples de policies |
|---|---|---|
| **Intermediate root** (préfixe de l'entreprise) | Tout, sous Tenant Root Group | Régions autorisées, diagnostic settings, Defender |
| **Platform** → **Security** | Sentinel, outils de sécurité | — |
| **Platform** → **Management** | Workspace Log Analytics central, Automation | — |
| **Platform** → **Connectivity** | Hub, **Virtual WAN**, Azure Firewall, DNS privé, ExpressRoute | — |
| **Platform** → **Identity** | DC **AD DS** ou **Entra Domain Services** | Pas d'IP publique |
| **Landing zones** → **Corp** | Charges reliées au réseau d'entreprise | Pas d'IP publique, private endpoints |
| **Landing zones** → **Online** | Charges exposées sur Internet | WAF, DDoS |
| **Landing zones** → **Local** | **Azure Local** (hybride) | — |
| **Sandboxes** | Expérimentation | Budget, pas de peering vers Corp |
| **Decommissioned** | Abonnements en fin de vie | Tout bloquer ; supprimés après **30 à 60 jours** |

### Abonnements, RG, tags
- **Abonnement** = unité de **facturation**, de **quotas et limites**, d'**échelle** et de frontière RBAC/Policy ; séparer par charge, environnement, exigence de conformité ; **subscription vending** pour les créer en série avec la bonne configuration.
- **Resource group** = ressources au **même cycle de vie** ; une ressource appartient à **un seul** RG ; l'emplacement du RG ne contraint pas celui des ressources (métadonnées seulement).
- **Tags** : **non hérités** par défaut. Tags typiques : `CostCenter`, `Environment`, `Owner`, `Application`, `DataClassification`.

| Besoin de tag | Policy intégrée | Effet |
|---|---|---|
| Interdire une ressource sans tag | **Require a tag on resources** / **Require a tag on resource groups** | `deny` |
| Imposer tag **et** valeur | **Require a tag and its value** | `deny` |
| Copier le tag du RG si absent | **Inherit a tag from the resource group if missing** | `modify` |
| Copier le tag de l'abonnement si absent | **Inherit a tag from the subscription if missing** | `modify` |
| Ajouter / remplacer un tag | **Add a tag to resources** / **Add or replace a tag** | `modify` |
| Ancien mécanisme | `append` | Pas de remediation task |

- Les ressources **existantes** ne sont modifiées que par une **remediation task** (`modify`).
- Pour la **seule refacturation**, **Cost Management** sait appliquer l'héritage des tags aux coûts sans toucher aux ressources.

### Outils de gouvernance : lequel ?

| Besoin | Outil | Pourquoi pas les autres |
|---|---|---|
| Qui peut faire quoi | **Azure RBAC** | Policy ne regarde pas l'identité |
| Quelles propriétés (région, SKU, tag, chiffrement, IP publique) | **Azure Policy** | RBAC ne regarde pas les propriétés |
| Empêcher suppression ou modification **même par un Owner** | **Resource lock** `CanNotDelete` / `ReadOnly`, hérité | RBAC n'arrête pas un Owner |
| Bloquer les suppressions par règle (ex. tout ce qui porte tel tag) | Policy **`denyAction`** | Lock = par scope |
| Déployer un environnement standard et le protéger | **Deployment stacks** (deny settings) + **Template specs** | **Blueprints retiré le 31/01/2027** (retrait progressif depuis le 31/07/2026) |
| Inventaire et requêtes de conformité à l'échelle du tenant | **Azure Resource Graph** | — |
| Gouvernance des **données** (catalogue, lignage, classification) | **Microsoft Purview** | Policy gouverne les ressources, pas les données |

## Azure Policy : effets, initiatives et remédiation

### Effets et ordre d'évaluation

| Effet | Comportement | Usage typique |
|---|---|---|
| `disabled` | Règle ignorée | Désactiver temporairement |
| `append` | Ajoute des champs à la requête | Legacy (préférer `modify`) |
| `modify` | Ajoute, remplace, supprime des propriétés ou tags ; **remédiable** | Tags, paramètres de sécurité |
| `deny` | Refuse la création ou la mise à jour | Régions, SKU autorisés |
| `audit` | Journalise la non-conformité | Observer avant d'imposer |
| `manual` | Conformité attestée à la main | Contrôles non techniques |
| `auditIfNotExists` | Audite l'absence d'une ressource liée | Extension absente |
| `deployIfNotExists` | Déploie la ressource liée manquante ; **remédiable** | Diagnostic settings, agents, Defender |
| `denyAction` | Bloque une **action** (ex. DELETE) | Empêcher la suppression de ressources critiques |
| `auditAction` | Audite une action | — |
| `addToNetworkGroup`, `mutate` | Ajout à un groupe AVNM ; modification de ressources Kubernetes | Cas spécialisés |

- Ordre : **disabled → append/modify → deny → audit → manual → auditIfNotExists → denyAction** ; `auditIfNotExists` et `deployIfNotExists` sont évalués **après** le succès de l'opération chez le fournisseur de ressources.
- Superposition de plusieurs assignations : **cumulative, la plus restrictive l'emporte** (un `deny` gagne).
- Effets interchangeables via un paramètre d'effet : `audit`/`deny`/`modify`/`append` ensemble ; `auditIfNotExists`/`deployIfNotExists` ensemble ; `disabled` avec tous.

### Assignations, initiatives, exceptions
- **Initiative** (policy set definition) : groupe de policies assigné en une fois (ex. ISO 27001, **Microsoft cloud security benchmark**, landing zones) ; paramètres partagés.
- **Scope d'assignation** : MG, abonnement, RG ; **exclusions** (notScopes) à l'assignation.
- **Exemptions** : catégorie *Waiver* ou *Mitigated*, avec date d'expiration ; tracées.
- **Remédiation** : `deployIfNotExists` et `modify` exigent une **managed identity** sur l'assignation (avec les rôles nécessaires) ; les nouvelles ressources sont traitées automatiquement, l'existant par **remediation task**.
- Démarche : assigner en `audit` → mesurer → passer en `deny` / `modify` ; utiliser l'**enforcement mode** *DoNotEnforce* pour tester sans bloquer.
- Policies courantes en conception : **Allowed locations**, **Allowed virtual machine size SKUs**, refus des IP publiques en Corp, diagnostic settings DINE, private endpoints, Key Vault en mode RBAC, purge protection.

## Defender for Cloud : posture et conformité réglementaire

### CSPM : gratuit ou payant ?

| Fonction | **Foundational CSPM** (gratuit) | **Defender CSPM** (payant) |
|---|---|---|
| Inventaire, recommandations, **secure score**, **MCSB** | Oui | Oui |
| Workflow automation, export continu, workbooks, remédiation | Oui | Oui |
| **Regulatory compliance assessments** (ISO 27001, PCI DSS, NIST, SOC 2…) | Non | **Oui** |
| **Attack path analysis**, **cloud security explorer**, priorisation par risque | Non | Oui |
| Scan **agentless** des VM (vulnérabilités, secrets) | Non | Oui |
| **DSPM** (données sensibles), AI-SPM, posture des API | Non | Oui |
| **CIEM** (permissions), **governance rules** (responsable + échéance), recommandations custom | Non | Oui |
| EASM, exposition Internet, actifs critiques | Non | Oui |
| Facturation | — | Par VM, compte Storage, serveur SQL, PostgreSQL, MySQL, Synapse ; serverless facturé depuis le 1er avril 2026 |

Defender for Servers P1/P2 inclut aussi la regulatory compliance assessment **pour les machines**.

### Defender for Servers

| | **Plan 1** | **Plan 2** |
|---|---|---|
| Defender for Endpoint (EDR) | Oui (capacités MDE P2) | Oui |
| Scan de vulnérabilités avec agent, inventaire logiciel | Oui | Oui |
| Regulatory compliance assessment | Oui | Oui |
| **Scan agentless** (vulnérabilités, malware, secrets) | Non | **Oui** |
| **Just-in-time VM access** (Azure et AWS) | Non | **Oui** |
| **File integrity monitoring** | Non | **Oui** |
| Defender Vulnerability Management premium, baseline OS, mises à jour OS, alertes DNS et réseau, network map | Non | **Oui** |
| **500 Mo/jour d'ingestion gratuite** dans Log Analytics | Non | **Oui** |
| Activation | Par abonnement **ou par ressource** | **Par abonnement** (désactivable par ressource) |

- **500 Mo** = par machine et par jour, **calculé sur l'ensemble des machines** de l'abonnement (non appliqué machine par machine), au niveau du workspace, pour les tables de sécurité éligibles (`SecurityEvent`, etc.), alimentées par AMA, le capteur MDE ou FIM agentless.
- Defender for Servers n'utilise plus MMA/AMA pour la plupart des fonctions (agentless + MDE) ; AMA reste utile pour l'avantage de 500 Mo.
- **Essai de 30 jours**, non prolongeable.
- Serveurs **on-prem, AWS, GCP** : **Azure Arc** + connecteurs multicloud.

### Policy, Defender for Cloud ou Purview ?

| Question | Outil |
|---|---|
| « Cette ressource respecte-t-elle la règle X ? » (règle par règle) | **Azure Policy** (compliance) |
| « Où en suis-je face à ISO 27001, contrôle par contrôle ? » | **Defender for Cloud – Regulatory compliance** (Defender CSPM) |
| « Quel chemin un attaquant prendrait-il vers ma base ? » | **Attack path analysis** (Defender CSPM) |
| « Où sont mes données personnelles, qui y accède ? » | **Purview** (et DSPM de Defender CSPM pour la posture) |

## Access reviews : recertifier les accès

### Ce qu'on recertifie

| Accès | Relecteurs possibles | Créé dans |
|---|---|---|
| Membres de groupes de sécurité ou Microsoft 365 | Relecteurs désignés, **propriétaires du groupe**, **auto-revue** | Access reviews |
| Utilisateurs d'une enterprise app | Relecteurs désignés, auto-revue | Access reviews |
| **Rôles Entra** (Global Administrator…) | Relecteurs désignés, auto-revue | **PIM** |
| **Rôles Azure** (User Access Administrator…) | Relecteurs désignés, auto-revue | **PIM** |
| Affectations d'**access packages** | Relecteurs désignés, membres du groupe, auto-revue | Entitlement management |
| Droits de sources de données custom (préversion) | Managers | Access reviews |

Le manager de l'utilisateur peut aussi être relecteur (selon le type de revue).

### Quand l'utiliser (cas officiels)
- Trop d'utilisateurs dans des **rôles privilégiés** ou des invités jamais retirés.
- Accès qu'on ne peut pas automatiser (pas de donnée RH dans Entra ID).
- Groupe réutilisé pour un **nouvel usage** à risque.
- **Applications critiques** : reconfirmer et justifier le besoin pour l'audit.
- **Liste d'exceptions** d'une policy (exclusions CA) à revoir régulièrement.
- **Invités** : les propriétaires confirment qu'ils en ont encore besoin.
- Revues **récurrentes** (hebdomadaire, mensuelle, trimestrielle, annuelle) avec **recommandations** et **application automatique** des résultats.

### Licences
- La doc exige **ID Governance** ou **Entra Suite**, certaines fonctions fonctionnant avec **P2** (revues de base : groupes, apps, invités, rôles PIM).
- **ID Governance obligatoire** : revue des **seuls utilisateurs inactifs**, recommandations d'affiliation utilisateur-groupe (ML), **revue de plusieurs ressources ensemble** (préversion), revues de PIM for Groups (préversion).

## Access packages : un lot d'accès en libre-service

### Modèle
- **Catalog** : conteneur de ressources et d'access packages ; sert à la **délégation** (propriétaires de catalogue, gestionnaires d'access packages non administrateurs).
- **Access package** : lot de ressources avec leur rôle : **groupes de sécurité**, **groupes Microsoft 365 et Teams**, **enterprise applications**, **sites SharePoint Online**, permissions d'API pour les **agent IDs** ; aussi indirectement licences (group-based licensing), **rôles Azure** et **rôles Entra** via des groupes.
- **Policy** de l'access package : **qui peut demander** (utilisateurs du tenant, **connected organizations**, tout externe), **approbation** (un ou **plusieurs niveaux**, approbateurs, sponsors), **durée et expiration**, **access reviews** récurrentes, questions au demandeur.
- Autres modes d'affectation : par un admin, **automatique selon des règles** (attributs, ID Governance), via **lifecycle workflows**.
- **Separation of duties** : empêcher de détenir deux packages incompatibles.

### Externes : le cycle de vie complet
1. Déclarer une **connected organization** (tenant Entra ou domaine partenaire).
2. Un utilisateur partenaire **demande** l'access package ; un sponsor approuve.
3. Il est **invité automatiquement** (B2B) et reçoit les accès.
4. À l'**expiration** de sa dernière affectation, son compte B2B peut être **bloqué puis supprimé automatiquement**.

### Quand l'utiliser
- Accès **limité dans le temps** pour une tâche ou un projet.
- Accès nécessitant l'**approbation** du manager ou d'un responsable.
- Départements qui gèrent **eux-mêmes** leurs politiques d'accès.
- **Collaboration inter-organisations** (B2B) à grande échelle.
- Migration d'un outil tiers de gestion des rôles vers Entra ID.

### Licences

| Fonction | P2 | ID Governance |
|---|---|---|
| Access packages, demande en libre-service, expiration, approbations multi-niveaux, cycle de vie des externes, separation of duties, sponsors | **Oui** | Oui |
| **Custom extensions** (Logic Apps), **auto-assignment policies**, demande **par le manager pour ses collaborateurs**, rôles Entra dans un package (préversion) | Non | **Oui** |

## Lifecycle workflows, licences et autres briques

| Besoin | Fonction | Licence |
|---|---|---|
| Automatiser arrivée, mobilité, départ (joiner-mover-leaver) : TAP, ajout aux groupes, désactivation, suppression | **Lifecycle workflows** (jusqu'à **50 workflows**, **100 custom task extensions**) | **ID Governance** (pas P2) |
| Accès admin juste-à-temps | **PIM** (rôles Entra, Azure, groupes) | P2 ou ID Governance |
| Faire accepter une charte avant l'accès | **Terms of use** (contrôle Conditional Access) | P1 |
| Synchroniser des groupes entre tenants | Cross-tenant sync des groupes | ID Governance |
| Repérer les invités inactifs | Inactive guest insights | ID Governance |

**Licences Entra : récapitulatif**

| Fonction | Free | P1 | P2 | ID Governance | Entra Suite |
|---|---|---|---|---|---|
| Security defaults, SSO, B2B de base | Oui | Oui | Oui | (prérequis P1/P2) | (prérequis P1/P2) |
| Conditional Access, terms of use, groupes dynamiques | | Oui | Oui | | |
| ID Protection, PIM, access reviews et entitlement de base | | | Oui | Oui | Oui |
| Lifecycle workflows, entitlement et access reviews avancés | | | | Oui | Oui |
| Private Access, Internet Access, Verified ID | | | | | Oui (ou standalone) |

- **ID Governance** est un **add-on** qui exige **P1 ou P2** (ou l'offre *Step Up for P2*) ; **aucune nouvelle fonction IGA n'arrive dans P2**.
- **Entra Suite** = Private Access + Internet Access + ID Governance + ID Protection + Verified ID.
- **Invités** : facturation **MAU** via un abonnement Azure lié. **Microsoft 365 E7** inclut l'ensemble.

## Tableaux de comparaison / de décision

### Access reviews, access packages, PIM, lifecycle workflows

| Question posée | Réponse |
|---|---|
| « Chaque trimestre, s'assurer que les invités ont encore besoin d'accès et retirer sinon » | **Access reviews** récurrentes + auto-apply |
| « Les partenaires demandent un ensemble d'accès, approuvé par un sponsor, expirant à 90 jours » | **Access package** avec connected organization |
| « Les admins ne détiennent le rôle que pendant l'intervention » | **PIM** |
| « Retirer automatiquement les accès le dernier jour d'un employé » | **Lifecycle workflows** (ID Governance) |
| « Revoir seulement les utilisateurs inactifs depuis 90 jours » | **Access reviews** sur inactifs (ID Governance) |
| « Donner automatiquement un package à tout le service Finance » | **Auto-assignment policy** (ID Governance) |

### Structure et conformité

| Exigence | Réponse |
|---|---|
| Appliquer les mêmes régions autorisées à 300 abonnements | Policy `deny` **Allowed locations** au **MG** |
| Nouveaux abonnements gouvernés dès leur création | **Default management group** + subscription vending |
| Dev, test, prod avec les mêmes policies | **Abonnements distincts dans le même MG** |
| Bac à sable isolé | **Sandbox MG** avec policies dédiées |
| Abonnement en fin de vie | **Decommissioned MG** puis suppression |
| Tag CostCenter obligatoire et hérité | `deny` Require a tag on resource groups + `modify` Inherit from RG + remediation |
| Diagnostic settings partout | Initiative `deployIfNotExists` au MG |
| Rapport ISO 27001 | **Defender CSPM – regulatory compliance** |
| Protéger un environnement déployé contre les suppressions | **Deployment stack** avec deny settings, ou lock |

## Pièges d'examen
- **MG par environnement** (dev/test/prod) : anti-pattern CAF ; utiliser des abonnements.
- **Tags hérités du RG par défaut** : faux ; Policy `modify` + remediation task (ou héritage dans Cost Management pour les coûts seulement).
- **Policy `deny` pour corriger l'existant** : elle ne touche pas les ressources existantes (elles apparaissent non conformes) ; corriger = `modify`/`deployIfNotExists` + remediation task.
- **Remédiation sans identité** : `modify` et `deployIfNotExists` exigent une managed identity sur l'assignation.
- **Blueprints** dans une nouvelle conception : retiré le 31/01/2027 → Deployment stacks + Template specs.
- **Rapport de conformité ISO avec Foundational CSPM** : non, MCSB seulement ; il faut Defender CSPM.
- **JIT VM access ou FIM avec Defender for Servers P1** : non, P2.
- **500 Mo gratuits « par machine » strictement** : non, calculés et mutualisés sur toutes les machines de l'abonnement.
- **Lifecycle workflows avec P2** : non, ID Governance.
- **Access reviews pour accorder un accès** : non, elles le recertifient ; la demande en libre-service relève des access packages.

## Questions flash
1. Combien de niveaux de management groups sous la racine, et combien de MG par tenant ?
<details><summary>Réponse</summary>

**6 niveaux** (hors racine et abonnements) et **10 000** MG par répertoire.
</details>

2. Où arrive par défaut un nouvel abonnement et comment changer ce comportement ?
<details><summary>Réponse</summary>

Sous le **Tenant Root Group** ; définir un **default management group** dans les paramètres de hiérarchie.
</details>

3. Quels MG enfants de Platform dans la hiérarchie Azure landing zones ?
<details><summary>Réponse</summary>

**Security**, **Management**, **Connectivity**, **Identity**.
</details>

4. Quel effet Policy pour ajouter un tag manquant hérité du RG, et que faut-il pour l'existant ?
<details><summary>Réponse</summary>

`modify` (Inherit a tag from the resource group if missing) avec une **managed identity**, puis une **remediation task**.
</details>

5. Deux assignations : l'une `audit`, l'autre `deny` sur la même condition. Résultat ?
<details><summary>Réponse</summary>

La requête est **refusée** : l'effet cumulé le plus restrictif l'emporte.
</details>

6. Quand Azure Blueprints est-il retiré, et par quoi le remplacer ?
<details><summary>Réponse</summary>

Le **31 janvier 2027** ; **Deployment stacks** (recommandé) et **Template specs**.
</details>

7. Quel plan Defender pour les regulatory compliance assessments ISO 27001 sur tout le parc ?
<details><summary>Réponse</summary>

**Defender CSPM** (Foundational CSPM se limite au MCSB).
</details>

8. Comment s'applique l'avantage de 500 Mo de Defender for Servers P2 ?
<details><summary>Réponse</summary>

500 Mo par machine et par jour, **mutualisés** sur toutes les machines de l'abonnement, au niveau du workspace, pour les tables de sécurité éligibles.
</details>

9. Que devient le compte B2B d'un partenaire dont la dernière affectation d'access package expire ?
<details><summary>Réponse</summary>

Il peut être **bloqué puis supprimé automatiquement** (paramètre du cycle de vie des utilisateurs externes).
</details>

10. Quelle licence minimale pour les lifecycle workflows ?
<details><summary>Réponse</summary>

**Microsoft Entra ID Governance** (add-on exigeant P1 ou P2) ou Entra Suite ; P2 ne suffit pas.
</details>

## Exemples CLI, PowerShell et Bicep (approfondissement)

Syntaxe de mise en œuvre : utile en lab, rarement demandée telle quelle à l'AZ-305 (examen de conception).

### Organiser management groups, abonnements, RG et tags — Abonnements, RG, tags

```bash
az account management-group create --name contoso --display-name "Contoso"
az account management-group create --name contoso-landingzones --display-name "Landing zones" --parent contoso
az account management-group subscription add --name contoso-landingzones --subscription <sub-id>

# Hériter le tag CostCenter du RG (modify) avec identité managée et remédiation
az policy assignment create --name inherit-costcenter \
  --scope /providers/Microsoft.Management/managementGroups/contoso \
  --policy ea3f2387-9b95-492a-a190-fcdc54f7b070 \
  --params '{"tagName":{"value":"CostCenter"}}' \
  --mi-system-assigned --location westeurope \
  --identity-scope /providers/Microsoft.Management/managementGroups/contoso \
  --role Contributor
az policy remediation create --name rem-costcenter --management-group contoso \
  --policy-assignment /providers/Microsoft.Management/managementGroups/contoso/providers/Microsoft.Authorization/policyAssignments/inherit-costcenter
```

### Organiser management groups, abonnements, RG et tags — Outils de gouvernance : lequel ?

```bash
az lock create --name no-delete --lock-type CanNotDelete -g rg-prod-core
az stack group create --name core-stack -g rg-prod-core \
  --template-file main.bicep \
  --deny-settings-mode denyDelete --action-on-unmanage detachAll
```

### Azure Policy : effets, initiatives et remédiation — Assignations, initiatives, exceptions

```bash
# Régions autorisées, en audit d'abord (enforcement mode DoNotEnforce), au MG
az policy assignment create --name allowed-locations \
  --scope /providers/Microsoft.Management/managementGroups/contoso \
  --policy e56962a6-4747-49cd-b67b-bf8b01975c4c \
  --params '{"listOfAllowedLocations":{"value":["westeurope","northeurope"]}}' \
  --enforcement-mode DoNotEnforce
```

### Defender for Cloud : posture et conformité réglementaire — Defender for Servers

```bash
az security pricing create -n CloudPosture --tier standard               # Defender CSPM
az security pricing create -n VirtualMachines --tier standard --subplan P2   # Defender for Servers P2
```

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — compétences « Design governance » (as of April 17, 2026)
- https://learn.microsoft.com/en-us/azure/governance/management-groups/overview — 10 000 MG, 6 niveaux, racine, default MG, élévation, cache 30 min, rôles
- https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/ready/landing-zone/design-area/resource-org-management-groups — recommandations CAF (3–4 niveaux, pas de MG par environnement, sandbox, default MG), hiérarchie ALZ, Local, Decommissioned
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-policies — policies de tags intégrées, modify, remediation, append legacy
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/effect-basics — 12 effets, ordre d'évaluation, superposition, effets interchangeables
- https://learn.microsoft.com/en-us/azure/governance/blueprints/overview — retrait de Blueprints au 31/01/2027, Deployment stacks et Template specs
- https://learn.microsoft.com/en-us/azure/defender-for-cloud/concept-cloud-security-posture-management — Foundational vs Defender CSPM, facturation
- https://learn.microsoft.com/en-us/azure/defender-for-cloud/defender-for-servers-overview — Plan 1 vs Plan 2, activation, essai de 30 jours
- https://learn.microsoft.com/en-us/azure/defender-for-cloud/data-ingestion-benefit — 500 Mo par machine et par jour mutualisés sur l'abonnement, tables éligibles
- https://learn.microsoft.com/en-us/entra/id-governance/access-reviews-overview — ressources revues, relecteurs, cas d'usage, licences (inactifs = ID Governance)
- https://learn.microsoft.com/en-us/entra/id-governance/entitlement-management-overview — catalogs, access packages, policies, connected organizations, suppression automatique des comptes B2B
- https://learn.microsoft.com/en-us/entra/id-governance/licensing-fundamentals — P2 vs ID Governance, lifecycle workflows (50 / 100), Entra Suite, MAU des invités
