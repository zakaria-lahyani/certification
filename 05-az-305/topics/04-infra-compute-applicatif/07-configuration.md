# Gestion de la configuration applicative — AZ-305
> Fiche détaillée du sujet « Configuration » de la mind map de [04 — Infrastructure : compute et architecture applicative](../04-infra-compute-applicatif.md). Domaine officiel : **Design infrastructure solutions (30–35 %)**, objectif *Recommend an application configuration management solution*.

## L'essentiel en 5 lignes
- **Chaque donnée a sa place** : un paramètre partagé va dans App Configuration, un secret dans Key Vault, un accès Azure passe par une identité managée.
- **App Configuration** : clés, labels par environnement, snapshots immuables, rafraîchissement dynamique sans redéployer ; les **app settings** restent propres à une seule application.
- **Feature flags** : activer une fonctionnalité pour un pourcentage, un groupe ou une période (Targeting, Time Window), sans redéploiement ; **variant flags** pour l'A/B testing.
- **Key Vault reference** : l'application ou la plateforme lit le secret avec son identité (rôle **Key Vault Secrets User**) ; sans version, nouvelle valeur sous **24 h**.
- Tiers : **Free** et **Developer** sans SLA ; **Standard** 99,9 % (99,95 % avec geo-replication) ; **Premium** sans quota de requêtes, **99,99 %** avec geo-replication.

## App Configuration : paramètres partagés et feature flags

### Modèle de données

| Élément | Rôle | Exemple |
|---|---|---|
| **Clé** | Nom hiérarchique (séparateur libre `:` ou `/`) | `Checkout:PaymentTimeout` |
| **Label** | Variante d'une même clé (environnement, région, version) | `prod`, `staging`, `v2.1` |
| **Valeur** | Chaîne, JSON avec content type ; **10 Ko** max par key-value (clé + label + valeur + attributs) | `30` |
| **Feature flag** | Clé spéciale `.appconfig.featureflag/<nom>` avec état et filtres | `.appconfig.featureflag/NewCheckout` |
| **Key Vault reference** | Pointeur vers un secret Key Vault (content type dédié) | URI du secret |
| **Snapshot** | Ensemble **immuable** de key-values, composé par filtres clé/label | Configuration de la release 2.1 |
| **Révisions** | Historique des valeurs : 7 jours (Free/Developer), 30 jours (Standard/Premium) ; **point-in-time replay** | Revenir à la configuration d'hier |

### Séparer les environnements
- **Isolation forte** (accès, réseau, quotas, blast radius) → **un store par environnement** (dev, test, prod), recommandation de la FAQ.
- Sinon, un store unique avec des **labels** par environnement (`prod`, `dev`) : l'application charge les clés sans label puis celles de son label (le dernier chargé gagne).
- Configuration figée pour une release → **snapshot** (immuable, référencé par nom au démarrage).

### Rafraîchissement dynamique
- Le provider recharge la configuration à intervalle (**30 s** par défaut dans le provider .NET, réglable par `SetRefreshInterval`), soit en surveillant une **sentinel key** (on modifie toutes les clés puis la sentinelle pour un rechargement cohérent), soit en surveillant **toutes** les clés sélectionnées.
- Mode **push** : App Configuration publie des événements (key-value modifié/supprimé) vers **Event Grid**, qui peut déclencher le rafraîchissement.
- Les requêtes de lecture renvoient jusqu'à 100 key-values par page : charger seulement les clés utiles (filtres clé/label).

### Feature flags

| Filtre | Comportement |
|---|---|
| **Targeting** | Utilisateurs ou groupes nommés, et **pourcentage** du reste de l'audience (déploiement progressif, ring) |
| **Time Window** | Activation entre deux dates, avec récurrence possible (ex. chaque week-end) |
| **Personnalisé** | Code propre (navigateur, région, en-tête…) |
| **Requirement type** | Combinaison des filtres : **Any** (OR) ou **All** (AND) |
| **Variant feature flags** | Plusieurs variantes (A/B/C) avec allocation par pourcentage ou par groupe, + **télémétrie** vers Application Insights pour mesurer l'impact |

Feature flag ≠ deployment slot : le slot **déploie** une nouvelle version de l'application ; le flag **active** une fonctionnalité déjà déployée pour une audience, réversible en un clic, sans redéploiement.

### Tiers App Configuration

| | **Free** | **Developer** | **Standard** | **Premium** |
|---|---|---|---|---|
| Stockage | 10 Mo (+ 10 Mo snapshots) | 500 Mo | 1 Go | 4 Go |
| Quota de requêtes | 1 000 / jour | 6 000 / heure | 30 000 / heure | **Aucun** |
| Débit indicatif | — | — | 300 RPS lecture / 60 écriture | 450 RPS lecture / 100 écriture |
| SLA | Aucun | Aucun | **99,9 %** (99,95 % avec geo-replication) | **99,9 %** (**99,99 %** avec geo-replication) |
| Stores | 3 par région et abonnement | — | — | — |
| Private Link | Non | Oui | Oui | Oui |
| **Geo-replication** | Non | Non | Oui | Oui (un réplica inclus) |
| **CMK**, soft delete / purge protection | Non | — | Oui | Oui |
| Historique des révisions | 7 jours | 7 jours | 30 jours | 30 jours |

- Tous les tiers : feature flags, Key Vault references, snapshots, redondance de zone, identités managées.
- Changement de tier : montée possible ; descente **Premium → Standard** seulement.
- Données conservées dans la région du store, sauf si on active la **geo-replication** (réplicas en lecture/écriture dans d'autres régions, bascule côté client).

### Sécurité d'accès
- **Identité managée** de l'application + rôle **App Configuration Data Reader** (lecture) ou **Data Owner** (écriture) ; désactiver les **access keys** (`disableLocalAuth`) pour imposer Entra ID.
- **Private endpoint** pour sortir le store d'Internet (Developer et au-dessus).
- Le plan de contrôle (création du store) et le plan de données (lecture des clés) ont des rôles distincts : voir [Autorisation](../01-identite-gouvernance-monitoring/05-autorisation.md).

## Key Vault references : les secrets hors de la configuration

### Deux mécanismes

| Mécanisme | Qui lit le secret ? | Syntaxe / usage |
|---|---|---|
| **Key Vault reference dans App Configuration** | L'**application** (provider App Configuration) avec **son identité**, directement dans Key Vault ; App Configuration ne voit jamais la valeur | Key-value de content type Key Vault reference, pointant l'URI du secret |
| **Key Vault reference dans App Service / Functions / Logic Apps Standard** | La **plateforme** App Service, avec l'identité de l'app, puis l'expose comme variable d'environnement | Valeur d'app setting `@Microsoft.KeyVault(...)` |

### Key Vault references dans App Service
- Syntaxe : `@Microsoft.KeyVault(SecretUri=https://myvault.vault.azure.net/secrets/mysecret)` ou `@Microsoft.KeyVault(VaultName=myvault;SecretName=mysecret)` (version facultative).
- Identité : **system-assigned** par défaut ; une **user-assigned** via la propriété `keyVaultReferenceIdentity`.
- Autorisation : rôle RBAC **Key Vault Secrets User** sur le coffre (ou access policy `Get` en modèle legacy).
- **Rotation** : référence **sans version** → la plateforme récupère la dernière version **dans les 24 h** (cache rafraîchi toutes les 24 h) ; toute modification de configuration de l'app force une relecture ; une API de rafraîchissement existe.
- **Coffre restreint par réseau** : router le trafic de l'app via son intégration VNet (`outboundVnetRouting` / routage applicatif ; automatique sur Flex Consumption) et autoriser le subnet ou un private endpoint.
- Marquer les références comme **slot settings** si chaque slot doit garder son propre secret lors d'un swap.
- Si la référence ne se résout pas, l'app reçoit la **chaîne littérale** `@Microsoft.KeyVault(...)` : surveiller le statut dans le portail (diagnostic « Key Vault Application Settings Diagnostics »).

### Key Vault reference dans App Configuration : deux autorisations
Une Key Vault reference stockée dans App Configuration demande à l'application **deux** autorisations : **App Configuration Data Reader** sur le store et **Key Vault Secrets User** sur le coffre ; le provider doit être configuré pour résoudre les références (identité fournie au client Key Vault).

### Scénario type
Vingt microservices sur Container Apps et App Service, trois environnements, exigence « zéro secret dans le code, activation progressive des fonctionnalités, haute disponibilité de la configuration » :
1. Un store App Configuration **par environnement** ; **Standard** en dev/test, **Premium** + **geo-replication** en production (SLA 99,99 %).
2. Clés communes sans label, surcharges par service avec des préfixes (`Orders:*`, `Billing:*`) ; **snapshot** par release.
3. Secrets dans **Key Vault** (un coffre par environnement), exposés par **Key Vault references** ; accès aux bases et files par **identité managée** quand c'est possible.
4. **Feature flags** Targeting pour les nouvelles fonctionnalités, Time Window pour les promotions.
5. Accès réseau par **private endpoints** ; access keys désactivées ; rôles Data Reader attribués aux identités des services.

### Ce qui va où

| Donnée | Emplacement | Raison |
|---|---|---|
| Timeout, URL d'API publique, taille de page | **App Configuration** | Non sensible, partagé, modifiable à chaud |
| Activation d'une fonctionnalité | **Feature flag** App Configuration | Audience ciblée, sans redéploiement |
| Mot de passe, chaîne de connexion, clé d'API tierce | **Key Vault** (+ reference) | Chiffrement, RBAC, audit, rotation |
| Certificat TLS | **Key Vault** (certificats) | Renouvellement automatique |
| Accès aux ressources Azure (SQL, Storage, Service Bus) | **Identité managée** + RBAC | **Aucun secret** à stocker ni faire tourner |
| Paramètre propre à une seule app | **App settings** App Service | Simple, mais pas partagé ni versionné |

Rappel sur les **app settings** App Service / Functions :
- exposés à l'application comme **variables d'environnement**, chiffrés au repos ;
- modifiables sans redéployer, mais avec **redémarrage** de l'app ;
- ils peuvent contenir des Key Vault references, ou pointer vers le endpoint App Configuration (le provider fait le reste) ;
- ils conviennent à une application isolée ; dès que plusieurs applications partagent la configuration, App Configuration évite la duplication et la dérive entre services.

Le meilleur secret est celui qui n'existe pas : préférer l'identité managée (Entra ID) partout où le service cible la supporte, puis Key Vault pour le reste. Détails sur les coffres (tiers, purge protection, rotation) dans [Secrets](../01-identite-gouvernance-monitoring/06-secrets.md) et sur les identités dans [Identités](../01-identite-gouvernance-monitoring/04-identites.md).

## Tableaux de décision

| Besoin | Service | Pourquoi pas … |
|---|---|---|
| Paramètres partagés par plusieurs apps, par environnement, rafraîchis à chaud | **App Configuration** | App settings : par app |
| Activer une fonctionnalité pour 10 % des utilisateurs | **Feature flag** (Targeting) | Slot : déploiement, pas activation fine |
| Activer une promo chaque week-end | **Feature flag** (Time Window récurrent) | Redéploiement : lourd |
| A/B testing mesuré | **Variant feature flags** + télémétrie | Flag booléen : une seule variante |
| Mots de passe, certificats | **Key Vault** + references | App Configuration n'est pas un coffre |
| Accès sans secret | **Identité managée** + RBAC | Clés à faire tourner |
| Figer la configuration d'une release | **Snapshot** App Configuration | Labels : modifiables |
| Isolation stricte prod / hors prod | **Un store par environnement** | Labels : même store, mêmes accès |
| SLA 99,99 % sur la configuration | App Configuration **Premium** + **geo-replication** | Standard : 99,95 % max |
| Store App Configuration privé | **Private endpoint** (Developer et +) | Free : non |

| Exigence | Tier App Configuration minimal |
|---|---|
| Essai, pas de SLA | Free |
| Private Link sans SLA (dev) | Developer |
| SLA, geo-replication, CMK | Standard |
| Gros volume de requêtes sans quota, 99,99 % | Premium |
| Clés chiffrées avec une clé gérée par le client | Standard |
| Configuration lisible dans plusieurs régions | Standard (geo-replication) |

| Exigence | Où la satisfaire |
|---|---|
| Changer une valeur sans redémarrer l'app | App Configuration + rafraîchissement dynamique (les app settings redémarrent l'app) |
| Revenir à la configuration d'hier | Historique des révisions / point-in-time replay |

## Pièges d'examen
- Stocker des **secrets** dans App Configuration : non, **Key Vault** + Key Vault reference.
- Croire qu'App Configuration lit le secret pour l'application : c'est l'**application** qui le lit dans Key Vault avec son identité (elle a donc besoin d'un rôle sur le coffre).
- Utiliser des **deployment slots** pour exposer une fonctionnalité à 10 % des utilisateurs : c'est un **feature flag** (le traffic routing des slots répartit des requêtes, pas des utilisateurs ciblés).
- Recommander les **app settings** pour une configuration commune à 20 microservices : pas centralisés → App Configuration.
- Choisir **Free** ou **Developer** pour la production : **pas de SLA**.
- Oublier que la référence Key Vault **sans version** n'est reprise qu'**sous 24 h** : forcer une relecture (modification de configuration ou API de rafraîchissement) après une rotation urgente.
- Accorder **Key Vault Contributor** pour lire un secret : ce rôle gère le coffre (plan de contrôle) ; la lecture des secrets demande **Key Vault Secrets User**.
- Compter sur les **labels** pour isoler la prod quand l'énoncé exige des accès séparés : stores distincts.

## Questions flash
1. Où stocker une chaîne de connexion utilisée par une app App Service ?
<details><summary>Réponse</summary>

Dans **Key Vault**, référencée par `@Microsoft.KeyVault(...)` dans les app settings, lue avec l'identité managée de l'app ; mieux encore : remplacer la chaîne par une identité managée si le service le permet.
</details>

2. Quel rôle RBAC l'identité d'une app doit-elle avoir pour résoudre une Key Vault reference ?
<details><summary>Réponse</summary>

**Key Vault Secrets User**.
</details>

3. Délai de prise en compte d'une nouvelle version de secret avec une référence sans version ?
<details><summary>Réponse</summary>

**24 h** au maximum (ou immédiatement en modifiant la configuration de l'app / via l'API de rafraîchissement).
</details>

4. Quel filtre de feature flag pour activer une fonctionnalité pour 10 % des utilisateurs plus le groupe « bêta » ?
<details><summary>Réponse</summary>

**Targeting** (groupe nommé + pourcentage par défaut).
</details>

5. Comment séparer dev et prod quand l'énoncé exige des droits d'accès distincts ?
<details><summary>Réponse</summary>

**Un store App Configuration par environnement** (les labels ne séparent pas les accès).
</details>

6. Taille maximale d'un key-value App Configuration ?
<details><summary>Réponse</summary>

**10 Ko**.
</details>

7. Quel tier App Configuration offre un SLA de 99,99 % ?
<details><summary>Réponse</summary>

**Premium** avec **geo-replication** (Standard : 99,95 % avec geo-replication).
</details>

8. Comment recharger une configuration de manière cohérente après modification de plusieurs clés ?
<details><summary>Réponse</summary>

Mettre à jour une **sentinel key** en dernier : le provider ne recharge qu'au changement de la sentinelle.
</details>

9. Quel objet App Configuration fige un ensemble de clés pour une release ?
<details><summary>Réponse</summary>

Un **snapshot** (immuable).
</details>

10. Quels services supportent la syntaxe `@Microsoft.KeyVault(...)` dans leurs paramètres ?
<details><summary>Réponse</summary>

**App Service**, **Azure Functions** et **Logic Apps Standard**.
</details>

## Syntaxe de référence (approfondissement)
Commandes et modèles pour se représenter la mise en œuvre. L'examen AZ-305 teste la décision d'architecture, pas la syntaxe.

### Store, clé, feature flag et snapshot en CLI

```bash
# Store Standard avec protection contre la purge, une clé par environnement et un flag
az appconfig create --resource-group rg-config --name appcs-contoso --location westeurope \
  --sku Standard --enable-purge-protection true --disable-local-auth true
az appconfig kv set --name appcs-contoso --key Checkout:PaymentTimeout --value 30 --label prod --auth-mode login
az appconfig feature set --name appcs-contoso --feature NewCheckout --label prod --auth-mode login
az appconfig feature filter add --name appcs-contoso --feature NewCheckout --label prod \
  --filter-name Microsoft.Targeting \
  --filter-parameters Audience={\"DefaultRolloutPercentage\":10} --auth-mode login
az appconfig snapshot create --name appcs-contoso --snapshot-name release-2-1 \
  --filters '{"key":"Checkout:*","label":"prod"}' --auth-mode login
```

### Key Vault reference dans App Service en CLI

```bash
# Identité managée + rôle sur le coffre + app setting qui référence le secret
az webapp identity assign --resource-group rg-web --name app-contoso
principalId=$(az webapp identity show --resource-group rg-web --name app-contoso --query principalId -o tsv)
az role assignment create --assignee-object-id $principalId --assignee-principal-type ServicePrincipal \
  --role "Key Vault Secrets User" \
  --scope /subscriptions/<sub>/resourceGroups/rg-sec/providers/Microsoft.KeyVault/vaults/kv-contoso
az webapp config appsettings set --resource-group rg-web --name app-contoso \
  --settings "DbPassword=@Microsoft.KeyVault(VaultName=kv-contoso;SecretName=db-password)"
```

### Key Vault reference dans App Configuration en Bicep

```bicep
// Key-value App Configuration qui pointe vers un secret Key Vault (la valeur ne contient que l'URI)
resource appcs 'Microsoft.AppConfiguration/configurationStores@2024-05-01' existing = {
  name: 'appcs-contoso'
}
resource dbSecretRef 'Microsoft.AppConfiguration/configurationStores/keyValues@2024-05-01' = {
  parent: appcs
  name: 'Checkout:DbPassword$prod'   // clé$label
  properties: {
    contentType: 'application/vnd.microsoft.appconfig.keyvaultref+json;charset=utf-8'
    value: '{"uri":"https://kv-contoso.vault.azure.net/secrets/db-password"}'
  }
}
```

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — objectif « Recommend an application configuration management solution »
- https://learn.microsoft.com/en-us/azure/azure-app-configuration/overview — rôle, labels, point-in-time replay, feature flags, rafraîchissement dynamique
- https://learn.microsoft.com/en-us/azure/azure-app-configuration/faq — App Configuration vs Key Vault vs app settings, 10 Ko, stores par environnement, tiers, SLA, quotas
- https://learn.microsoft.com/en-us/azure/azure-app-configuration/feature-management-overview — Targeting, Time Window, filtres, variant flags, télémétrie
- https://learn.microsoft.com/en-us/azure/azure-app-configuration/concept-snapshots — snapshots immuables
- https://learn.microsoft.com/en-us/azure/azure-app-configuration/use-key-vault-references-dotnet-core — Key Vault references résolues par l'application
- https://learn.microsoft.com/en-us/azure/azure-app-configuration/concept-geo-replication — geo-replication des stores
- https://learn.microsoft.com/en-us/azure/azure-app-configuration/enable-dynamic-configuration-aspnet-core — rafraîchissement dynamique, intervalle de 30 s par défaut
- https://learn.microsoft.com/en-us/azure/app-service/app-service-key-vault-references — syntaxe, identité, rôle, rotation 24 h, coffres restreints, slot settings
