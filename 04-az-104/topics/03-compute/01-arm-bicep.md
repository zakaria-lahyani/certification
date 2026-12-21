# ARM et Bicep — AZ-104
> Fiche détaillée du sujet « ARM et Bicep » de la mind map de [03 — Compute](../03-compute.md). Domaine officiel : **Deploy and manage Azure compute resources (20–25 %)** — sous-partie *Automate deployment of resources by using Azure Resource Manager (ARM) templates or Bicep files* (interpréter, modifier un template ARM ou un fichier Bicep, déployer, exporter un déploiement en template ARM, convertir ARM en Bicep).

## L'essentiel en 5 lignes
- Un template (ARM JSON ou Bicep) décrit l'**état voulu** ; Resource Manager crée, met à jour ou supprime pour l'atteindre.
- Briques : **parameters**, **variables**, **resources**, **outputs** ; Bicep, plus concis, est compilé en JSON ARM et se déploie avec les mêmes commandes.
- **Incremental** (défaut) garde les ressources absentes du template, mais réapplique toute la définition des ressources présentes : un tag manuel disparaît.
- **Complete** supprime ce qui manque au template ; groupe de ressources seulement, jamais dans le portail ; lancer **what-if** avant, ou préférer les deployment stacks.
- Export du **groupe** = état actuel (JSON ou Bicep) ; **historique** = template exact envoyé (JSON) ; `az bicep decompile` convertit JSON en Bicep.

## Lire un template ARM ou un fichier Bicep

### Les sections d'un template ARM JSON

| Section | Obligatoire | Rôle | À retenir |
|---|---|---|---|
| `$schema` | Oui | Version du langage selon le scope | groupe de ressources : `deploymentTemplate.json`, abonnement : `subscriptionDeploymentTemplate.json` |
| `contentVersion` | Oui | Version libre du template | souvent `1.0.0.0` |
| `parameters` | Non | Valeurs fournies au déploiement | type, `defaultValue`, `allowedValues`, `minLength`, `maxValue`… |
| `variables` | Non | Valeurs calculées une fois | `reference()` interdit dans une variable |
| `functions` | Non | Fonctions utilisateur | rarement à l'examen |
| `resources` | Oui | Ressources à déployer | `type`, `apiVersion`, `name`, `location`, `properties`, `dependsOn` |
| `outputs` | Non | Valeurs retournées | 64 sorties max |

Points de lecture qui tombent à l'examen :
- `[...]` entre crochets = expression ARM (`[parameters('x')]`, `[variables('y')]`, `[resourceGroup().location]`, `[concat()]` / `[format()]`, `[uniqueString(resourceGroup().id)]`, `[resourceId('Microsoft.Network/virtualNetworks', 'vnet1')]`, `[copyIndex()]`, `[if(cond, a, b)]`, `[equals(a, b)]`).
- `dependsOn` impose l'ordre ; une ressource avec `condition` à `false` est retirée de l'ordre des dépendances.
- `apiVersion` doit être écrit en dur : Microsoft déconseille de le passer par paramètre ou variable.
- Secrets : type **`securestring`** ou **`secureObject`**, sans valeur par défaut pour un mot de passe ; mettre les secrets d'une extension Custom Script dans **`protectedSettings`**.

### Limites d'un template, ARM et Bicep compilé (approfondissement)

| Élément | Limite |
|---|---|
| Taille du template final (après expansion des boucles) | 4 Mo |
| Définition d'une ressource | 1 Mo |
| Fichier de paramètres | 4 Mo |
| Paramètres | 256 |
| Variables | 512 |
| Ressources (comptes de boucles inclus) | 800 |
| Outputs | 64 |
| Emplacements uniques par scope | 10 |
| Caractères par expression | 24 576 |
| Déploiements dans l'historique d'un scope | 800 (nettoyage automatique au-delà de 700, retour à 600) |

### Boucles `copy` (ARM) et `for` (Bicep)
- ARM : `"copy": { "name": "storagecopy", "count": 3, "mode": "serial", "batchSize": 1 }` ; `copyIndex()` commence à **0**, `copyIndex(1)` décale de 1.
- `count` : 800 max, jamais négatif, **0 autorisé** (API 2019-05-10 et plus).
- Mode par défaut **parallel** ; `serial` + `batchSize` (≤ `count`) pour déployer par lots.
- Pas de `copy` sur une ressource enfant **imbriquée** : la déclarer au niveau racine avec `type` `ns/parent/enfant` et `name` `parent/enfant`.

```json
{
  "type": "Microsoft.Storage/storageAccounts",
  "apiVersion": "2023-05-01",
  "name": "[format('{0}{1}', copyIndex(), uniqueString(resourceGroup().id))]",
  "location": "[parameters('location')]",
  "sku": { "name": "Standard_LRS" },
  "kind": "StorageV2",
  "copy": { "name": "storagecopy", "count": "[parameters('storageCount')]" }
}
```

### Le même modèle en Bicep

| ARM JSON | Bicep |
|---|---|
| `"parameters": { "env": { "type": "string" } }` | `param env string` |
| `"allowedValues": [...]` | décorateur `@allowed([...])` |
| `"type": "securestring"` | `@secure() param adminPassword string` |
| `"variables": { ... }` | `var prefix = 'app${uniqueString(resourceGroup().id)}'` |
| `"resources": [ ... ]` | `resource sa 'Microsoft.Storage/storageAccounts@2023-05-01' = { ... }` |
| `"dependsOn"` | implicite via `sa.id`, `sa.name` (explicite rarement utile) |
| `"condition": "[...]"` | `resource x '...' = if (deployPlan) { ... }` |
| `"copy"` | `[for i in range(0, count): { ... }]` |
| ressource existante | `resource vnet '...' existing = { name: 'vnet-hub' }` |
| template lié ou imbriqué | `module web './webapp.bicep' = { name: 'web', params: { ... } }` |
| `"outputs"` | `output webUrl string = web.outputs.url` |
| scope | `targetScope = 'subscription'` (défaut : `resourceGroup`) |

```bicep
targetScope = 'resourceGroup'

@description('Environnement cible')
@allowed([ 'dev', 'prod' ])
param env string = 'dev'
param location string = resourceGroup().location
@minValue(1)
@maxValue(5)
param storageCount int = 2
@secure()
param adminPassword string

var prefix = 'st${env}${uniqueString(resourceGroup().id)}'
var skuName = env == 'prod' ? 'Standard_GRS' : 'Standard_LRS'

// Boucle : N comptes de stockage
resource stg 'Microsoft.Storage/storageAccounts@2023-05-01' = [for i in range(0, storageCount): {
  name: take('${prefix}${i}', 24)
  location: location
  sku: { name: skuName }
  kind: 'StorageV2'
  properties: { minimumTlsVersion: 'TLS1_2' }
}]

// Ressource existante : référencée, jamais redéployée
resource vnet 'Microsoft.Network/virtualNetworks@2024-05-01' existing = {
  name: 'vnet-hub'
}

// Condition : le plan n'est créé qu'en prod
resource plan 'Microsoft.Web/serverfarms@2023-12-01' = if (env == 'prod') {
  name: 'plan-${env}'
  location: location
  sku: { name: 'S1' }
}

// Module : autre fichier Bicep, déployé comme un déploiement imbriqué
module web 'modules/webapp.bicep' = {
  name: 'webappDeploy'
  params: {
    location: location
    subnetId: '${vnet.id}/subnets/snet-app'
  }
}

output storageNames array = [for i in range(0, storageCount): stg[i].name]
output vnetId string = vnet.id
```

- Dépendances **implicites** : référencer `plan.id` ou `vnet.id` suffit, pas de `dependsOn`. En ARM JSON, il faut un `dependsOn` explicite.

Équivalent ARM JSON (squelette, sans le VNet ni le module) :

```json
{
  "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
  "contentVersion": "1.0.0.0",
  "parameters": {
    "env": { "type": "string", "defaultValue": "dev", "allowedValues": [ "dev", "prod" ] },
    "location": { "type": "string", "defaultValue": "[resourceGroup().location]" },
    "storageCount": { "type": "int", "defaultValue": 2, "minValue": 1, "maxValue": 5 }
  },
  "variables": {
    "prefix": "[format('st{0}{1}', parameters('env'), uniqueString(resourceGroup().id))]",
    "skuName": "[if(equals(parameters('env'), 'prod'), 'Standard_GRS', 'Standard_LRS')]"
  },
  "resources": [
    {
      "copy": { "name": "stgLoop", "count": "[parameters('storageCount')]" },
      "type": "Microsoft.Storage/storageAccounts",
      "apiVersion": "2023-05-01",
      "name": "[take(format('{0}{1}', variables('prefix'), copyIndex()), 24)]",
      "location": "[parameters('location')]",
      "sku": { "name": "[variables('skuName')]" },
      "kind": "StorageV2"
    },
    {
      "condition": "[equals(parameters('env'), 'prod')]",
      "type": "Microsoft.Web/serverfarms",
      "apiVersion": "2023-12-01",
      "name": "[format('plan-{0}', parameters('env'))]",
      "location": "[parameters('location')]",
      "sku": { "name": "S1" }
    }
  ],
  "outputs": {
    "firstStorageName": {
      "type": "string",
      "value": "[take(format('{0}0', variables('prefix')), 24)]"
    }
  }
}
```

Décorateurs de paramètres Bicep : `@allowed`, `@description`, `@minLength`/`@maxLength`, `@minValue`/`@maxValue`, `@metadata`, `@secure` (string et object seulement : valeur ni stockée dans l'historique ni affichée), `@sealed`, `@discriminator`. Une valeur par défaut peut être une expression et référencer un autre paramètre, pas une variable ; `reference()` et `list*()` sont interdits dans un paramètre.

### Fichiers de paramètres

| Format | Contenu | Particularités |
|---|---|---|
| JSON (`azuredeploy.parameters.json`) | `"$schema": ".../2019-04-01/deploymentParameters.json#"`, `"parameters": { "env": { "value": "prod" } }` | même schéma pour tous les scopes ; référence Key Vault possible |
| `.bicepparam` | `using 'main.bicep'` puis `param env = 'prod'` | `getSecret()` pour Key Vault, `readEnvironmentVariable()`, `var` ; CLI 2.53+ : pas besoin de `--template-file` |

- Les paramètres passés en ligne **écrasent** ceux du fichier (sauf avec un fichier de paramètres externe par URI : alors les valeurs en ligne sont ignorées).
- Un paramètre présent dans le `.bicepparam` mais absent du Bicep = erreur.
- Un fichier de paramètres est du texte clair : secrets dans Key Vault, jamais en dur.

### Modifier un template ou un fichier Bicep existant

| Besoin | Ce qu'on change |
|---|---|
| Rendre une valeur configurable | remplacer la valeur en dur par `[parameters('x')]` / `param x` |
| Limiter les choix | `allowedValues` / `@allowed([...])` |
| Changer la région partout | `location` → `[resourceGroup().location]` ou paramètre `location` |
| Créer N ressources | `copy` / boucle `for` |
| Créer une ressource selon un environnement | `condition` / `if (...)` |
| Imposer l'ordre | `dependsOn` (ARM) ; en Bicep, référencer la propriété de l'autre ressource |
| Réutiliser une ressource déjà là | `existing` (Bicep), `reference()`/`resourceId()` (ARM) |
| Exposer un résultat | `outputs` / `output` |
| Protéger un mot de passe | `securestring` / `@secure()`, sans valeur par défaut, Key Vault |

### Exercices « qu'est-ce qu'il faut changer ? »
C'est le format typique des questions *Modify an existing template* :

| Exigence | Dans ARM JSON | Dans Bicep |
|---|---|---|
| Autoriser `Standard_ZRS` | ajouter la valeur à `allowedValues` | ajouter la valeur à `@allowed([...])` |
| Déployer dans la région du groupe | `"defaultValue": "[resourceGroup().location]"` | `param location string = resourceGroup().location` |
| Créer 3 comptes au lieu d'un | bloc `copy` avec `count: 3` + `copyIndex()` dans le nom | `[for i in range(0, 3): {...}]` |
| Ne créer le plan qu'en prod | `"condition": "[equals(parameters('env'),'prod')]"` | `= if (env == 'prod') {...}` |
| La web app échoue car le plan n'existe pas encore | `"dependsOn": [ "[resourceId('Microsoft.Web/serverfarms', 'plan-prod')]" ]` | `serverFarmId: plan.id` (dépendance implicite) |
| Mot de passe admin invisible dans l'historique | `"type": "securestring"` | `@secure() param adminPassword string` |
| Réutiliser un VNet existant sans le recréer | construire l'ID avec `resourceId(...)` | `resource vnet '...' existing = { name: 'vnet-hub' }` |
| Récupérer l'ID après déploiement | section `outputs` | `output saId string = sa.id` |

### Scopes de déploiement

| Scope | CLI | PowerShell | Exemples de ressources |
|---|---|---|---|
| Groupe de ressources | `az deployment group create` | `New-AzResourceGroupDeployment` | VM, VNet, compte de stockage, Web App |
| Abonnement | `az deployment sub create --location` | `New-AzSubscriptionDeployment` (alias `New-AzDeployment`) | groupes de ressources, Policy, RBAC, budgets, verrous, tags |
| Groupe d'administration | `az deployment mg create` | `New-AzManagementGroupDeployment` | Policy, RBAC |
| Tenant | `az deployment tenant create` | `New-AzTenantDeployment` | groupes d'administration, abonnements |

- Aux niveaux abonnement, groupe d'administration et tenant, `--location` est **obligatoire** : il indique où stocker les données du déploiement ; réutiliser un nom de déploiement avec une autre région donne `InvalidDeploymentLocation`.
- Un déploiement d'abonnement peut viser jusqu'à **800 groupes de ressources**.
- Nom par défaut du déploiement : le nom du fichier de template.

## Mode Incremental (par défaut)

### Ce que fait le mode Incremental
- Les ressources du groupe **absentes** du template restent **inchangées**.
- Les ressources **présentes** dans le template sont créées ou mises à jour.
- La mise à jour se fait **par ressource, pas par propriété** : Resource Manager réapplique la définition complète. Une propriété non spécifiée revient en général à la valeur par défaut du fournisseur.
  - Exemple Microsoft : un tag `costCenter` ajouté à la main dans le portail disparaît si le template redéployé ne le contient pas.
- Les **données** ne sont pas supprimées (contenu d'une base, blobs).
- Changer la **région** (`location`) ou le **type** d'une ressource existante échoue : il faut une nouvelle ressource.

### Cas piège : les sous-réseaux d'un VNet
- Redéployer un VNet sans son tableau `subnets` tente de supprimer les sous-réseaux existants (échec s'ils sont utilisés).
- Recommandation : déclarer les sous-réseaux **dans** la ressource VNet (propriété `subnets`), pas comme ressources enfants séparées seulement.
- Lien : [VNet et sous-réseaux](../04-reseau/01-vnet-sous-reseaux.md).

### Déployer
```bash
az group create --name rg-app --location francecentral

az deployment group create \
  --resource-group rg-app \
  --template-file main.bicep \
  --parameters env=prod storageCount=3

# Avec un fichier .bicepparam (CLI 2.53+)
az deployment group create --resource-group rg-app --parameters main.bicepparam

# Template JSON + fichier de paramètres
az deployment group create -g rg-app \
  --template-file azuredeploy.json \
  --parameters @azuredeploy.parameters.json

# Template distant
az deployment group create -g rg-app \
  --template-uri "https://raw.githubusercontent.com/<org>/<repo>/main/azuredeploy.json"
```

```powershell
New-AzResourceGroupDeployment -ResourceGroupName rg-app `
  -TemplateFile ./main.bicep `
  -TemplateParameterFile ./main.parameters.json `
  -env prod
```

- En PowerShell, un paramètre du template dont le nom entre en conflit avec un paramètre de la cmdlet reçoit le suffixe **`FromTemplate`**.
- Le portail permet aussi le déploiement : **Deploy a custom template** (*Build your own template in the editor*, modèles de démarrage rapide).

### What-if avant de déployer

| Type de changement | Signification |
|---|---|
| Create | la ressource n'existe pas, elle sera créée |
| Delete | la ressource sera supprimée (mode **Complete** uniquement) |
| Ignore | la ressource existe mais n'est pas dans le template (Incremental) ou dépasse les limites d'analyse |
| NoChange | la ressource existe, définition identique |
| NoEffect | propriété prête mais sans effet |
| Modify | la ressource existe, des propriétés changent |
| Deploy | format `ResourceIdOnly` : sera redéployée, sans détail |

```bash
az deployment group what-if -g rg-app --template-file main.bicep --parameters env=prod

# Déployer après confirmation interactive du what-if
az deployment group create -g rg-app --template-file main.bicep --confirm-with-what-if
```

```powershell
New-AzResourceGroupDeployment -ResourceGroupName rg-app -TemplateFile ./main.bicep -WhatIf
New-AzResourceGroupDeployment -ResourceGroupName rg-app -TemplateFile ./main.bicep -Confirm
```

- Format : `FullResourcePayloads` (défaut) ou `ResourceIdOnly` (`--result-format`, `-WhatIfResultFormat`).
- What-if ne résout pas `reference()` : il peut afficher du **bruit** (changements qui n'auront pas lieu).
- Limites : 500 templates imbriqués, 800 groupes de ressources, 5 minutes ; au-delà, les ressources passent en **Ignore**.
- Permissions : les mêmes que pour déployer (`Microsoft.Resources/deployments/*` + écriture sur les ressources).

## Mode Complete : supprimer ce qui manque au template

### Comportement
- Resource Manager **supprime** les ressources du groupe qui **ne sont pas** dans le template.
- Une ressource avec `condition` évaluée à `false` est **supprimée** (API 2019-05-10 et plus, versions récentes de CLI/PowerShell).
- Attention aux boucles `copy` : si `count` diminue, les ressources en trop sont supprimées.
- Template qui vise plusieurs groupes de ressources : seules les ressources du groupe **cible** sont candidates à la suppression.
- Ressources parentes supprimées, certaines ressources enfants non (exemple Microsoft : zone DNS et enregistrement CNAME).
- Un groupe de ressources **verrouillé** (`CanNotDelete`) : Resource Manager ne supprime rien. Lien : [Gouvernance et verrous](../01-identites-gouvernance/03-gouvernance.md).

### Restrictions

| Restriction | Détail |
|---|---|
| Scope | uniquement les déploiements **au niveau groupe de ressources** ; pas au niveau abonnement |
| Template | uniquement le template **racine** ; les templates liés ou imbriqués doivent être en Incremental |
| Portail | **ne supporte pas** le mode Complete |
| Avenir | Microsoft annonce une **dépréciation progressive** : utiliser les deployment stacks |

```bash
az deployment group what-if -g rg-app --template-file main.bicep --mode Complete
az deployment group create  -g rg-app --template-file main.bicep --mode Complete
```

```powershell
New-AzResourceGroupDeployment -ResourceGroupName rg-app -TemplateFile ./main.bicep -Mode Complete
```

### Deployment stacks : le remplaçant
- Ressource `Microsoft.Resources/deploymentStacks` ; scopes groupe de ressources, abonnement, groupe d'administration.
- `az stack group create` crée ou met à jour la pile ; `--action-on-unmanage` décide du sort des ressources retirées du template : `detachAll` (comportement par défaut : elles restent), `deleteResources`, `deleteAll`.
- `--deny-settings-mode none | denyDelete | denyWriteAndDelete` protège les ressources gérées (plan de contrôle uniquement), avec principaux exclus (5 max) et actions exclues (200 max).
- Rôles intégrés : **Azure Deployment Stack Contributor** et **Azure Deployment Stack Owner**.
- Prérequis : CLI 2.61+ ou Az PowerShell 12+ ; le portail sait lister et supprimer une pile, pas tout gérer.

```bash
az stack group create \
  --name stack-app \
  --resource-group rg-app \
  --template-file main.bicep \
  --action-on-unmanage deleteResources \
  --deny-settings-mode denyDelete
```

## Exporter un template : groupe de ressources ou historique

### Deux façons d'obtenir un template depuis Azure

| | Export du groupe de ressources ou d'une ressource | Save from history (historique de déploiement) |
|---|---|---|
| Point d'entrée portail | RG ou ressource > **Automation** > **Export template** | RG > **Deployments** > déploiement > **Template** |
| Contenu | **état actuel** des ressources, modifications manuelles incluses | **copie exacte** du template envoyé |
| Formats | JSON ou **Bicep** | JSON seulement |
| Choix des ressources | oui (une, plusieurs, tout le groupe) | non : toutes les ressources du déploiement |
| Paramètres | valeurs souvent en dur ; option *Include parameters* cochée par défaut | paramètres d'origine conservés |
| Changements faits après coup | inclus | absents |
| Limite | **200 ressources** par groupe | — |
| Réutilisabilité | à nettoyer avant réutilisation | prête à redéployer |

- L'export n'est **pas garanti** : certains types ne sont pas exportables, certains paramètres de mot de passe manquent (exemple cité : Data Factory non pris en charge).
- Le template exporté ne contient pas les secrets : il faut les redonner au déploiement.

```bash
# Export de tout le groupe de ressources
az group export --name rg-app > rg-app.json

# Export de ressources choisies, sans paramétrer les noms
az group export --name rg-app \
  --resource-ids "/subscriptions/<sub>/resourceGroups/rg-app/providers/Microsoft.Storage/storageAccounts/stapp01" \
  --skip-resource-name-params

# Template d'un déploiement de l'historique
az deployment group export --resource-group rg-app --name main > deployed.json
```

```powershell
Export-AzResourceGroup -ResourceGroupName rg-app -Path ./rg-app.json
Save-AzResourceGroupDeploymentTemplate -ResourceGroupName rg-app -DeploymentName main
```

### Historique de déploiement (approfondissement)
- Chaque scope garde **800** déploiements au plus ; au-delà de **700**, Azure supprime automatiquement les plus anciens jusqu'à **600**.
- Supprimer un déploiement de l'historique n'efface **aucune ressource**.
- Le nettoyage exige `Microsoft.Resources/deployments/delete` ; un verrou `CanNotDelete` l'empêche.
- Un paramètre `@secure()` n'apparaît pas dans l'historique.

## Convertir ARM en Bicep

### Convertir du JSON ARM en Bicep
```bash
# Crée main.bicep à côté de main.json
az bicep decompile --file main.json

# Écraser un main.bicep existant
az bicep decompile --file main.json --force

# Sens inverse : Bicep -> JSON ARM
az bicep build --file main.bicep

# Fichier de paramètres
az bicep decompile-params --file main.parameters.json
```

- Outil autonome : `bicep decompile main.json` ; VS Code : **Decompile into Bicep** ou **Paste JSON as Bicep** ; Bicep Playground en ligne.
- Principe : « exactitude plutôt qu'exhaustivité » : la décompilation **échoue** plutôt que de produire un Bicep faux.
- Résultat **fonctionnellement équivalent**, pas identique : noms symboliques à revoir, avertissements du linter à corriger.
- Usage prévu : **migration ponctuelle**, pas un aller-retour permanent JSON ↔ Bicep.
- Identifiants avec un point (`.`) : remplacés par `_`.
- L'extension VS Code **ARM Tools** est dépréciée : Microsoft pousse vers l'extension Bicep.

### Chaîne type « exporter puis convertir »
1. Exporter le groupe (`az group export` ou portail, choisir **Bicep** directement si proposé).
2. Ou récupérer le JSON de l'historique (`az deployment group export`).
3. `az bicep decompile --file template.json`.
4. Nettoyer : paramètres au lieu des valeurs en dur, `@secure()` pour les secrets, suppression des propriétés en lecture seule.
5. Vérifier avec `az deployment group what-if`.

## Tableaux de comparaison / de décision

### ARM JSON ou Bicep

| Critère | ARM JSON | Bicep |
|---|---|---|
| Syntaxe | verbeuse, expressions entre `[ ]` | déclarative concise |
| Dépendances | `dependsOn` manuel | implicites |
| Modularité | templates liés/imbriqués | `module` |
| Déploiement | natif | compilé en JSON, mêmes commandes |
| Préversion | aucune | aucune : Bicep est GA |
| Recommandation Microsoft | maintenu | **langage recommandé** |

### Quel mode, quel outil ?

| Besoin | Réponse |
|---|---|
| Ajouter une ressource sans toucher au reste | Incremental (défaut) |
| Le groupe doit refléter exactement le template | Complete (avec what-if avant) ou deployment stack `deleteResources` |
| Voir l'effet d'un déploiement sans rien changer | what-if |
| Empêcher la suppression des ressources déployées | deployment stack `--deny-settings-mode denyDelete` ou verrou |
| Template d'un environnement créé à la main | Export du groupe de ressources |
| Template exact d'un déploiement passé | Save from history / `az deployment group export` |
| Passer d'un JSON à Bicep | `az bicep decompile` |
| Créer des groupes de ressources par template | déploiement au niveau abonnement (`az deployment sub create --location`) |

## Pièges d'examen
- « Incremental ne touche à rien » : faux pour une ressource **présente** dans le template ; ses propriétés omises reviennent aux valeurs par défaut (tag manuel perdu).
- Mode **Complete** : ressource absente du template = supprimée, y compris une ressource avec `condition` fausse ; jamais disponible dans le **portail** ni au niveau abonnement.
- Templates liés ou imbriqués : toujours **Incremental**, même si le template racine est en Complete.
- Export du groupe = **état actuel** et Bicep possible ; Save from history = **template d'origine**, JSON seulement ; 200 ressources max à l'export.
- `az bicep decompile` part d'un **JSON** ; `az bicep build` fait l'inverse.
- `az deployment sub create` sans `--location` échoue : la région est obligatoire au niveau abonnement.
- `copyIndex()` commence à **0** ; `count` à 0 est valide.
- Changer `location` d'une ressource existante dans le template échoue : un déploiement ne déplace pas une ressource.
- Un mot de passe en paramètre : `securestring` / `@secure()` sans valeur par défaut, sinon le linter lève `secure-parameter-default`.

## Questions flash
1. Un template redéployé en mode Incremental ne contient pas le tag `costCenter` ajouté à la main sur un compte de stockage qu'il décrit. Que devient le tag ?
<details><summary>Réponse</summary>

Il est supprimé : la mise à jour se fait par ressource, pas par propriété ; la définition du template remplace celle en place.
</details>

2. Quelle commande montre les ressources qui seraient supprimées par un déploiement en mode Complete ?
<details><summary>Réponse</summary>

`az deployment group what-if --mode Complete` (ou `New-AzResourceGroupDeployment -Mode Complete -WhatIf`) ; les suppressions apparaissent en **Delete**.
</details>

3. Peut-on choisir le mode Complete dans le portail Azure ?
<details><summary>Réponse</summary>

Non. Le portail ne le supporte pas : il faut CLI (`--mode Complete`), PowerShell (`-Mode Complete`) ou REST.
</details>

4. Un template racine en Complete appelle un template lié. Dans quel mode s'exécute le template lié ?
<details><summary>Réponse</summary>

En Incremental : seuls les templates racine peuvent être en mode Complete.
</details>

5. Vous voulez le template d'un environnement créé à la main dans le portail, au format Bicep. Quelle option ?
<details><summary>Réponse</summary>

Export du groupe de ressources (Automation > Export template), format Bicep ; l'historique de déploiement ne donne que du JSON et ignore les changements manuels.
</details>

6. Quelle commande convertit `azuredeploy.json` en Bicep ?
<details><summary>Réponse</summary>

`az bicep decompile --file azuredeploy.json` (ajouter `--force` pour écraser un fichier `.bicep` existant).
</details>

7. Que manque-t-il à `az deployment sub create --template-file rg.bicep` ?
<details><summary>Réponse</summary>

`--location` : obligatoire pour un déploiement au niveau abonnement (région de stockage des données du déploiement).
</details>

8. Dans une boucle `copy` de 3 ressources, quelles valeurs prend `copyIndex()` ?
<details><summary>Réponse</summary>

0, 1 et 2 ; `copyIndex(1)` donnerait 1, 2 et 3.
</details>

9. Quel décorateur Bicep empêche d'afficher la valeur d'un mot de passe dans l'historique de déploiement ?
<details><summary>Réponse</summary>

`@secure()`, sur un paramètre `string` ou `object`.
</details>

10. Par quoi Microsoft recommande-t-il de remplacer le mode Complete ?
<details><summary>Réponse</summary>

Les **deployment stacks** (`az stack group create --action-on-unmanage deleteResources`), qui suppriment les ressources retirées et peuvent bloquer leur suppression (`--deny-settings-mode`).
</details>

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences au 17 avril 2026, sous-partie ARM/Bicep
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/templates/syntax — sections d'un template ARM
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/templates/best-practices — limites (4 Mo, 256 paramètres, 800 ressources, 64 outputs), apiVersion, secrets
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/templates/copy-resources — boucles copy, copyIndex, count 0, serial/batchSize
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/parameters — décorateurs, @secure, limites des paramètres
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/parameter-files — fichiers .bicepparam, using, getSecret, priorité des valeurs en ligne
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/templates/deployment-modes — Incremental, Complete, dépréciation, restrictions, sous-réseaux
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/templates/deploy-what-if — types de changements, formats, limites, permissions
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/deployment-stacks — deployment stacks, action-on-unmanage, deny settings, rôles
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/templates/deploy-to-subscription — déploiement d'abonnement, --location, 800 groupes de ressources
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/templates/export-template-portal — export du groupe vs historique, 200 ressources, limites
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/templates/export-template-cli — az group export, az deployment group export
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/templates/deployment-history-deletions — 800 déploiements, nettoyage 700 → 600
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/decompile — az bicep decompile, --force, exactitude plutôt qu'exhaustivité
