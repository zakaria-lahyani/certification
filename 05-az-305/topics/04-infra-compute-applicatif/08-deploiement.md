# Solutions de déploiement automatisé — AZ-305
> Fiche détaillée du sujet « Déploiement » de la mind map de [04 — Infrastructure : compute et architecture applicative](../04-infra-compute-applicatif.md). Domaine officiel : **Design infrastructure solutions (30–35 %)**, objectif *Recommend an automated deployment solution for applications*.

## L'essentiel en 5 lignes
- **Bicep décrit l'infrastructure, les template specs la partagent, les deployment stacks la protègent** ; slots et révisions déploient l'application sans interruption.
- **Bicep** = IaC native Azure, transpilée en ARM JSON, sans fichier d'état ; **Terraform** dès que l'énoncé dit multi-cloud.
- **Deployment stacks** : deny settings (`denyDelete`, `denyWriteAndDelete`) et `actionOnUnmanage` pour nettoyer ; ils remplacent **Azure Blueprints** (retrait le 31/01/2027).
- **Slots** App Service (Standard minimum) pour swap et rollback ; **révisions** Container Apps pour canary et blue-green ; **GitOps Flux** pour une flotte AKS.
- Pipelines **GitHub Actions** ou **Azure Pipelines** authentifiés par **workload identity federation (OIDC)**, sans secret ; **Azure Deployment Environments** : retrait le 22/02/2027.

## Bicep et template specs : écrire et partager les modèles

### Choisir l'outil d'IaC

| Outil | Quand | Limites |
|---|---|---|
| **Bicep** | IaC Azure native ; syntaxe concise ; support immédiat des nouvelles versions d'API ; pas de fichier d'état (l'état est Azure) | Azure uniquement |
| **ARM JSON** | Existant, outillage qui génère du JSON | Verbeux, peu lisible |
| **Terraform** (provider AzureRM / AzAPI) | **Multi-cloud**, équipes déjà Terraform, plan/apply | Fichier d'état à stocker et protéger (backend Storage) |
| **Azure Verified Modules** (AVM) | Modules officiels Bicep et Terraform conformes aux bonnes pratiques (WAF) | À versionner et suivre |
| **Azure CLI / PowerShell** scripts | Tâches impératives ponctuelles | Pas déclaratif, pas idempotent par défaut |

Rappels Bicep (prérequis AZ-104 : [ARM et Bicep](../../../04-az-104/topics/03-compute/01-arm-bicep.md)) :
- **Modules** locaux, depuis un **registre privé** (ACR, `br:`), le registre public AVM (`br/public:avm/...`) ou un **template spec** (`ts:`).
- **What-if** avant déploiement : prévisualise créations, modifications, suppressions.
- Modes ARM : **Incremental** (défaut, n'efface rien) et **Complete** (supprime ce qui n'est pas dans le modèle, au niveau groupe de ressources) ; pour gérer le cycle de vie proprement, préférer les **deployment stacks**.
- Portées : groupe de ressources, abonnement, management group, tenant.

### Template specs

| Caractéristique | Détail |
|---|---|
| Ressource | `Microsoft.Resources/templateSpecs` (+ `versions`), stockée dans un **groupe de ressources** |
| Contenu | Modèle ARM JSON ou Bicep (compilé) ; les modèles liés sont empaquetés via `relativePath` |
| Versionnement | Versions nommées (`1.0`, `2.0`…), nombre illimité |
| Partage | **RBAC Azure** : **Template Spec Reader** pour déployer, **Template Spec Contributor** pour publier |
| Déploiement | Vers n'importe quelle portée ; l'utilisateur doit avoir la **lecture** sur le template spec et les droits de déploiement sur la cible |
| Limite | Environ **2 Mo** par template spec (erreur `TemplateSpecTooLarge`) |
| Intérêt vs dépôt Git | Pas d'accès au dépôt ni de SAS sur un blob : gouvernance par Entra ID, utilisable depuis le portail |

## Deployment stacks : gérer et protéger un ensemble de ressources
Un **deployment stack** (`Microsoft.Resources/deploymentStacks`) déploie un modèle et **garde la liste des ressources managées**, pour les gérer comme un tout.

| Paramètre | Valeurs | Effet |
|---|---|---|
| Portée | Groupe de ressources, **abonnement**, **management group** | Le stack peut créer des ressources dans des portées enfants |
| **Deny settings** | `none` / **`denyDelete`** / **`denyWriteAndDelete`** | Crée des **deny assignments** sur les ressources managées : personne (même Owner) ne peut les supprimer / modifier hors du stack |
| Exclusions | Jusqu'à **5 principals** exclus (utiliser des groupes), jusqu'à **200 actions** exclues ; option *apply to child scopes* | Laisser un compte de break-glass ou des actions précises |
| **actionOnUnmanage** | **`detachAll`** (défaut) / **`deleteResources`** / **`deleteAll`** | Sort du modèle → ressource détachée, ou supprimée (avec ou sans les groupes de ressources) |
| Rôles | **Azure Deployment Stack Contributor** (gère les stacks mais pas les deny settings) / **Owner** (tout) | Séparer gestion du stack et pouvoir de verrouillage |

- Les deny settings ne portent que sur le **plan de contrôle** et sur les ressources **explicitement créées** par le stack.
- Placer le stack à la **portée parente** (ex. un stack d'abonnement qui crée des groupes de ressources) pour une gestion complète du cycle de vie.
- **What-if** pris en charge ; export du modèle du stack (`az stack ... export`).
- Versions minimales : Azure CLI **2.61.0**, Azure PowerShell **12.0.0**.

### Stacks, locks, Policy, Blueprints

| Mécanisme | Ce qu'il fait | Limites |
|---|---|---|
| **Deployment stack** | Cycle de vie (création, mise à jour, nettoyage) + **deny settings** ciblés | Ressources du stack uniquement |
| **Resource lock** (`CanNotDelete`, `ReadOnly`) | Bloque la suppression / modification d'une portée | Pas de cycle de vie ; un Owner peut retirer le lock |
| **Azure Policy** | Règles de conformité (deny, audit, modify, deployIfNotExists) sur toutes les ressources | Ne déploie pas une application |
| **Azure Blueprints** | (Historique) package modèles + policies + rôles | **Retrait le 31/01/2027** (désactivation progressive depuis le 31/07/2026) → **Deployment stacks** + **Template specs** |

Gouvernance complète : [Gouvernance](../01-identite-gouvernance-monitoring/07-gouvernance.md).

## Slots et révisions : déployer sans interruption

### Deployment slots (App Service, Functions)

| Plan | Slots (en plus de la production) |
|---|---|
| App Service **Free / Basic** | Aucun |
| App Service **Standard** | **5** |
| App Service **Premium** / **Isolated** | **20** |
| Functions **Premium** | 3 |
| Functions **Consumption** | 2 |
| Functions **Flex Consumption** | Non supporté |

- **Swap** : la version du slot `staging` (déjà démarrée et préchauffée) devient la production, sans interruption ; **rollback** = swap inverse.
- **Swap with preview** (multi-phase) : applique la configuration de production au slot source, attend la validation, puis termine.
- **Auto swap** : déploiement continu vers un slot puis swap automatique.
- **Slot settings** (sticky) : chaînes de connexion, Key Vault references, paramètres propres à chaque slot, qui ne suivent pas le swap.
- **Traffic routing** (*testing in production*) : envoyer un pourcentage des requêtes vers un slot (cookie `x-ms-routing-name`).
- Prérequis AZ-104 : [App Service](../../../04-az-104/topics/03-compute/04-app-service.md).

### Révisions Container Apps
- Chaque changement de la section *template* (image, variables, scale) crée une **révision** immuable.
- **Single revision mode** (défaut) : la nouvelle révision remplace l'ancienne une fois prête.
- **Multiple revision mode** : plusieurs révisions actives, **traffic splitting** par pourcentage (canary 90/10, blue-green 100/0 puis bascule), **labels** de révision pour une URL de test dédiée.

### AKS et GitOps
- **Rolling update** natif des Deployments Kubernetes (`maxSurge`, `maxUnavailable`) ; blue-green ou canary via deux déploiements et l'ingress / service mesh.
- **GitOps avec Flux** (extension `microsoft.flux` pour AKS et Kubernetes Arc) : l'état désiré vit dans Git, le cluster se réconcilie seul ; idéal pour des dizaines de clusters.

### Stratégies de déploiement

| Stratégie | Principe | Service Azure |
|---|---|---|
| **Blue-green** | Deux environnements, bascule instantanée, retour arrière immédiat | Slots + swap ; révisions 100/0 ; Front Door entre deux stamps |
| **Canary** | Petit pourcentage du trafic vers la nouvelle version, puis augmentation | Traffic routing des slots ; révisions pondérées ; ingress AKS |
| **Rolling** | Remplacement progressif des instances | AKS, VMSS (rolling upgrade) |
| **Rings / safe deployment** | Déploiement par vagues (interne, région pilote, puis toutes) | Pipelines multi-étapes avec approbations |
| **Feature flags** | Déployer éteint, activer ensuite | App Configuration (voir [Configuration](07-configuration.md)) |

## Pipelines CI/CD et environnements

| Besoin | Recommandation |
|---|---|
| CI/CD avec code sur GitHub | **GitHub Actions** (`azure/login` en OIDC) |
| CI/CD d'entreprise, approbations, Azure Repos / Boards | **Azure Pipelines** (service connection en workload identity federation) |
| Authentification du pipeline vers Azure **sans secret** | **Workload identity federation (OIDC)** sur une app registration ou une identité managée user-assigned |
| Agents dans un VNet | Agents self-hosted ou **Managed DevOps Pools** |
| Environnements dev/test en libre-service | **Azure Deployment Environments** : **retrait le 22/02/2027** → modèles Bicep/ARM + Azure Verified Modules déployés par pipelines (ou template specs + stacks) |

## Tableaux de décision

| Besoin | Recommandation | Pourquoi pas … |
|---|---|---|
| IaC Azure native, lisible | **Bicep** | ARM JSON : verbeux |
| IaC multi-cloud | **Terraform** | Bicep : Azure seulement |
| Partager des modèles versionnés avec RBAC | **Template specs** | Dépôt Git : pas de RBAC Azure |
| Empêcher la suppression/modification des ressources déployées | **Deployment stacks** (`denyDelete` / `denyWriteAndDelete`) | Locks : pas de cycle de vie, retirables par un Owner |
| Supprimer automatiquement ce qui sort du modèle | Stack avec `actionOnUnmanage` **deleteResources** | Mode Complete : groupe de ressources seulement, sans protection |
| Remplacer Azure Blueprints | **Deployment stacks** + **Template specs** (+ Azure Policy) | Blueprints : retrait le 31/01/2027 |
| Zéro interruption App Service | **Deployment slots** + swap | Redéploiement direct : coupure, pas de rollback rapide |
| Canary sur conteneurs serverless | **Container Apps** multiple revision mode | Single revision : pas de split |
| Flotte de clusters Kubernetes | **GitOps Flux** | Pipelines push vers chaque cluster |
| Pipeline sans secret | **OIDC / workload identity federation** | Secret client : expiration, fuite |
| Libre-service dev/test | Modèles Bicep + pipelines (ADE : retrait le 22/02/2027) | Abonnement libre : aucun garde-fou |

## Pièges d'examen
- Proposer **Azure Blueprints** dans un nouveau design : retrait le 31/01/2027 → **Deployment stacks** (+ template specs, Policy).
- Confondre **template spec** (partager un modèle) et **deployment stack** (gérer et protéger les ressources déployées) : « Stack protège, Spec partage ».
- Croire qu'un **resource lock** fait le travail d'un stack : il n'apporte ni nettoyage ni suivi des ressources.
- Penser que les deny settings bloquent aussi le **plan de données** (lire un blob, écrire en base) : non, plan de contrôle seulement.
- Utiliser `detachAll` en croyant supprimer les ressources retirées du modèle : il faut **deleteResources** ou **deleteAll**.
- Choisir des slots en **Basic** ou en **Flex Consumption** : non supportés (Standard minimum ; Functions Premium/Consumption).
- Oublier de marquer les secrets et chaînes propres à un slot comme **slot settings** : ils partiraient en production au swap.
- Stocker un secret client dans GitHub pour se connecter à Azure alors que l'énoncé demande d'éliminer les secrets : **OIDC**.
- Recommander **Azure Deployment Environments** pour un nouveau projet : retrait le 22/02/2027.

## Questions flash
1. Quel service permet de partager des modèles versionnés via RBAC dans toute l'organisation ?
<details><summary>Réponse</summary>

Les **template specs** (Template Spec Reader suffit pour déployer).
</details>

2. Quels deny settings existent pour un deployment stack ?
<details><summary>Réponse</summary>

`none`, **`denyDelete`** et **`denyWriteAndDelete`**.
</details>

3. Quelle valeur d'`actionOnUnmanage` supprime les ressources retirées du modèle mais garde les groupes de ressources ?
<details><summary>Réponse</summary>

**`deleteResources`** (`deleteAll` supprime aussi les groupes de ressources et management groups).
</details>

4. Combien de principals peut-on exclure des deny settings ?
<details><summary>Réponse</summary>

**5** au maximum : utiliser des groupes.
</details>

5. Que recommander à la place d'Azure Blueprints (retrait le 31/01/2027) ?
<details><summary>Réponse</summary>

**Deployment stacks** (recommandé) associés aux **template specs** (et Azure Policy).
</details>

6. Combien de slots en App Service Standard ? Premium ?
<details><summary>Réponse</summary>

**5** ; **20**.
</details>

7. Comment faire un canary 90/10 sur Azure Container Apps ?
<details><summary>Réponse</summary>

Passer en **multiple revision mode** puis pondérer le trafic entre révisions.
</details>

8. Comment un pipeline GitHub s'authentifie-t-il à Azure sans secret ?
<details><summary>Réponse</summary>

Par **workload identity federation (OIDC)** : `azure/login` avec client-id, tenant-id, subscription-id et `id-token: write`.
</details>

9. Bicep ou Terraform pour une infrastructure Azure + AWS ?
<details><summary>Réponse</summary>

**Terraform** (multi-cloud).
</details>

10. Quelle approche pour synchroniser la configuration de 40 clusters AKS depuis Git ?
<details><summary>Réponse</summary>

**GitOps avec Flux** (extension `microsoft.flux`).
</details>

## Syntaxe de référence (approfondissement)
Commandes et modèles pour se représenter la mise en œuvre. L'examen AZ-305 teste la décision d'architecture, pas la syntaxe.

### Publier et consommer un template spec

```bash
# Publier une version, puis la déployer dans un autre groupe de ressources
az ts create --resource-group rg-templates --name ts-landing-vnet --version 1.0 \
  --location westeurope --template-file vnet.bicep
id=$(az ts show --resource-group rg-templates --name ts-landing-vnet --version 1.0 --query id -o tsv)
az deployment group create --resource-group rg-app --template-spec $id --parameters vnetName=vnet-app
```

```bicep
// Consommer le template spec comme module Bicep
module vnet 'ts:<subscription-id>/rg-templates/ts-landing-vnet:1.0' = {
  name: 'vnet'
  params: { vnetName: 'vnet-app' }
}
```

### Créer et supprimer un deployment stack

```bash
# Stack de groupe de ressources : suppression des ressources retirées du modèle, blocage écriture/suppression
az stack group create --name stack-app --resource-group rg-app \
  --template-file main.bicep \
  --action-on-unmanage deleteResources \
  --deny-settings-mode denyWriteAndDelete \
  --deny-settings-excluded-principals <objectId-groupe-ops>
az stack group list --resource-group rg-app -o table
az stack group delete --name stack-app --resource-group rg-app --action-on-unmanage deleteAll
```

### Slots : créer, router 10 %, permuter

```bash
az webapp deployment slot create --resource-group rg-web --name app-contoso --slot staging
az webapp traffic-routing set --resource-group rg-web --name app-contoso --distribution staging=10
az webapp deployment slot swap --resource-group rg-web --name app-contoso --slot staging --target-slot production
```

### Révisions : canary 90/10

```bash
az containerapp revision set-mode --resource-group rg-ca --name ca-api --mode multiple
az containerapp ingress traffic set --resource-group rg-ca --name ca-api \
  --revision-weight ca-api--v1=90 ca-api--v2=10
```

### GitHub Actions avec OIDC

```yaml
# GitHub Actions : connexion OIDC, sans secret client
permissions:
  id-token: write
  contents: read
steps:
  - uses: azure/login@v2
    with:
      client-id: ${{ vars.AZURE_CLIENT_ID }}
      tenant-id: ${{ vars.AZURE_TENANT_ID }}
      subscription-id: ${{ vars.AZURE_SUBSCRIPTION_ID }}
  - run: az stack group create --name stack-app --resource-group rg-app --template-file main.bicep --action-on-unmanage detachAll --deny-settings-mode none
```

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — objectif « Recommend an automated deployment solution for applications »
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/overview — Bicep, modules, support day-0
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/deployment-stacks — portées, deny settings, actionOnUnmanage, exclusions, rôles, versions CLI/PowerShell
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/template-specs — template specs, versions, RBAC, limite 2 Mo, module `ts:`
- https://learn.microsoft.com/en-us/azure/governance/blueprints/overview — retrait d'Azure Blueprints et migration vers deployment stacks / template specs
- https://learn.microsoft.com/en-us/azure/deployment-environments/deployment-environments-retirement-guide — retrait d'Azure Deployment Environments le 22/02/2027 et alternatives
- https://learn.microsoft.com/en-us/azure/app-service/deploy-staging-slots — slots, swap, swap with preview, slot settings, traffic routing
- https://learn.microsoft.com/en-us/azure/azure-functions/functions-deployment-slots — slots Functions par plan
- https://learn.microsoft.com/en-us/azure/container-apps/revisions — révisions, modes, traffic splitting, labels
- https://learn.microsoft.com/en-us/azure/azure-arc/kubernetes/conceptual-gitops-flux2 — GitOps Flux pour AKS et Arc
- https://learn.microsoft.com/en-us/azure/developer/github/connect-from-azure-openid-connect — GitHub Actions et OIDC
