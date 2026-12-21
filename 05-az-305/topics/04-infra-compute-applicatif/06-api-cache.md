# Intégration d'API et cache — AZ-305
> Fiche détaillée du sujet « API et cache » de la mind map de [04 — Infrastructure : compute et architecture applicative](../04-infra-compute-applicatif.md). Domaine officiel : **Design infrastructure solutions (30–35 %)**, objectifs *Recommend an API integration solution* et *Recommend a caching solution for applications*.

## L'essentiel en 5 lignes
- **API Management** (APIM) = façade unique de gestion d'API : **policies** (rate-limit, quota, validate-jwt, transformation, cache), **products** + **subscriptions** (clés), **developer portal**, **versions** et **revisions**, devant Functions, App Service, AKS, Logic Apps.
- **Multi-région** (gateways dans plusieurs régions, une seule instance) et **self-hosted gateway** en production → **Premium classique** uniquement ; **injection VNet** → Premium ou Premium v2 ; **intégration VNet sortante** vers des backends privés → **Standard v2** (ou Premium/Premium v2).
- **Developer** n'a **pas de SLA** ; **Consumption** n'a ni developer portal, ni VNet, ni cache intégré (cache **externe** Redis à la place) ; cache intégré de 10 Mo (Developer) à 5 Go (Premium/Premium v2).
- **Azure Managed Redis** (base Redis Enterprise) est le cache recommandé : tiers **Memory Optimized** (8:1), **Balanced** (4:1), **Compute Optimized** (2:1), **Flash Optimized** (RAM + NVMe) ; HA par défaut sur des zones ; **active geo-replication** (sauf Flash et B0/B1). Azure Cache for Redis est en **retrait** (Enterprise le 31/03/2027, Basic/Standard/Premium le 30/09/2028).
- **Front Door Standard/Premium** = point d'entrée global L7 avec **CDN intégré** (cache en périphérie) ; Premium ajoute WAF managé, protection bots et **Private Link** vers l'origine ; Front Door classic (31/03/2027) et CDN Standard from Microsoft classic (30/09/2027) sont retirés.

## API Management : rôle et concepts
| Concept | Rôle | Exemple d'examen |
|---|---|---|
| **Gateway** | Reçoit les appels, applique les policies, route vers le backend | Point d'entrée unique devant 30 microservices |
| **Policies** | XML exécuté en `inbound` / `backend` / `outbound` / `on-error` | `rate-limit-by-key`, `quota`, `validate-jwt`, `set-header`, `rewrite-uri`, `mock-response`, `cache-lookup` / `cache-store` |
| **Products** | Regroupent des API exposées aux consommateurs, avec conditions d'usage | Produit « Partenaires » limité à 1 000 appels/jour |
| **Subscriptions** | Clé d'abonnement (`Ocp-Apim-Subscription-Key`) attachée à un produit, une API ou toutes les API | Identifier et limiter chaque partenaire |
| **Developer portal** | Site généré : documentation, test des API, obtention des clés | « Self-service onboarding for external developers » |
| **Versions** | Changements **cassants** exposés en parallèle (v1, v2) via chemin, en-tête ou query string | Garder v1 pour les anciens clients |
| **Revisions** | Changements **non cassants**, testés hors ligne puis rendus courants | Corriger une policy sans impacter les clients |
| **Backends** | Définition réutilisable des services cibles (load balancing, circuit breaker) | Pool de backends Azure OpenAI |
| **Workspaces** | Isoler les API de plusieurs équipes dans une instance (fédération) | Basic v2, Standard v2, Premium, Premium v2 |
| **Self-hosted gateway** | Conteneur gateway déployé on-premises ou dans un autre cloud, géré depuis Azure | Developer (1 nœud) et Premium uniquement |

## APIM Premium multi-région
Le tier **Premium classique** est le seul qui déploie des **unités de gateway dans plusieurs régions** pour une même instance (plan de gestion dans la région primaire) : latence réduite pour des consommateurs dispersés et continuité si une région tombe.

- Ajouter une région = ajouter des unités (jusqu'à **12 unités par région**) ; facturation par unité.
- Chaque région expose une URL régionale ; l'URL globale route vers la gateway la plus proche (routage basé sur la latence).
- Le plan de gestion et le developer portal restent dans la **région primaire** : panne de celle-ci = pas de modification de configuration, mais les gateways régionales continuent à servir le trafic.
- **Availability zones** : Premium et Premium v2.
- **Self-hosted gateway** (hybride, autre cloud, on-premises) : Premium en production.
- **Premium v2** : injection VNet, zones, jusqu'à **30 unités**, mais **pas de multi-région** ni de self-hosted gateway.

```bicep
// Instance Premium dans West Europe + région additionnelle North Europe, zones activées
resource apim 'Microsoft.ApiManagement/service@2024-05-01' = {
  name: 'apim-contoso'
  location: 'westeurope'
  sku: { name: 'Premium', capacity: 2 }
  zones: [ '1', '2' ]
  properties: {
    publisherName: 'Contoso'
    publisherEmail: 'api@contoso.com'
    additionalLocations: [
      { location: 'northeurope', sku: { name: 'Premium', capacity: 1 } }
    ]
  }
}
```

## APIM Standard v2 VNet
Les tiers **v2** (Basic v2, Standard v2, Premium v2) se provisionnent rapidement et intègrent l'**autoscaling**. Côté réseau, deux notions à ne pas confondre :

| Capacité | Sens | Tiers |
|---|---|---|
| **Private endpoint entrant** | Les clients atteignent la gateway par une IP privée | Developer, Basic, Standard, Standard v2, Premium, Premium v2 (pas Consumption ni Basic v2) |
| **Intégration VNet sortante** (connect to backends in VNet) | La gateway, restée publique, atteint des backends privés | Developer, **Standard v2**, Premium, Premium v2 |
| **Injection VNet** (mode externe ou **interne**) | La gateway elle-même vit dans le VNet ; en mode interne, aucune exposition publique | Developer, **Premium**, **Premium v2** |

Raisonnement : « API publique, backends dans un VNet » → **Standard v2** suffit. « Gateway accessible uniquement depuis le réseau interne » → injection **Premium / Premium v2** (ou private endpoint entrant). Developer offre tout mais **sans SLA**.

### Tiers APIM en bref
| Tier | Unités max | Cache intégré | Points clés |
|---|---|---|---|
| **Consumption** | Automatique | **Aucun** (Redis externe) | Serverless, paiement à l'appel ; pas de developer portal ni de VNet |
| **Developer** | 1 | 10 Mo | Toutes les fonctionnalités Premium sauf multi-région/zones ; **pas de SLA** |
| **Basic** | 2 | 50 Mo | Production d'entrée de gamme classique |
| **Basic v2** | 10 | 250 Mo | Autoscaling, workspaces ; pas de private endpoint entrant |
| **Standard** | 4 | 1 Go | Classique ; private endpoint entrant, pas d'accès VNet sortant |
| **Standard v2** | 10 | 1 Go | **Intégration VNet sortante**, private endpoint, Entra ID |
| **Premium** | 12 par région | 5 Go | **Multi-région**, **self-hosted gateway**, injection VNet, zones |
| **Premium v2** | 30 | 5 Go | Injection VNet, zones, une seule région |

- Entra ID pour le developer portal : pas en Consumption ni en Basic classique.
- **Backup/restore** et **IP statique** : tiers classiques seulement (pas v2, pas Consumption).
- **Cache externe** (Redis compatible) : tous les tiers ; seul choix en Consumption.

### Policy de cache et de limitation
```xml
<policies>
  <inbound>
    <base />
    <cache-lookup vary-by-developer="false" vary-by-developer-groups="false" downstream-caching-type="none" />
    <rate-limit-by-key calls="100" renewal-period="60" counter-key="@(context.Subscription.Id)" />
  </inbound>
  <outbound>
    <cache-store duration="3600" />
    <base />
  </outbound>
</policies>
```
Placer la limitation **après** `cache-lookup` : un appel servi depuis le cache ne consomme pas le quota du backend.

## Azure Managed Redis
Service Redis managé basé sur la pile **Redis Enterprise** : remplaçant recommandé d'Azure Cache for Redis.

| Tier | Ratio mémoire/vCPU | Tailles | Usage |
|---|---|---|---|
| **Memory Optimized** | 8:1 | 12 à 1 920 Go | Beaucoup de données, peu de calcul ; dev/test |
| **Balanced** | 4:1 | 0,5 à 960 Go | Choix standard de production |
| **Compute Optimized** | 2:1 | 3 à 720 Go | Débit maximal, beaucoup d'opérations |
| **Flash Optimized** | RAM + **NVMe** | 250 à 4 500 Go | Très gros jeux de données à coût réduit (clés et valeurs chaudes en RAM) |

- **Haute disponibilité** : primaire/réplica sur au moins deux nœuds, répartis sur des **zones** par défaut.
- **Active geo-replication** (actif-actif multi-région) : tous les tiers sauf **Flash Optimized** et les tailles **B0/B1** ; Redis 7.4.
- Modules : **RediSearch**, Bloom, TimeSeries (pas en Flash), **JSON** (tous) ; recherche vectorielle via RediSearch.
- Sécurité : authentification **Entra ID**, Private Link, persistance des données (RDB/AOF).
- Clustering : politique **OSS** par défaut ; mode non clusterisé jusqu'à 25 Go (pas en Flash).
- Redis 7.4 par défaut, 8.2 en préversion ; tailles > 350 Go en mémoire en préversion.

### Retrait d'Azure Cache for Redis
| Offre | Création bloquée | Retrait |
|---|---|---|
| **Enterprise / Enterprise Flash** | Depuis le **01/04/2026** | **31/03/2027** (désactivé le 01/04/2027) |
| **Basic / Standard / Premium** | **Nouveaux clients** depuis le 01/04/2026 ; le blocage prévu en octobre 2026 pour les clients existants a été **annulé** (juillet 2026) | **30/09/2028** (désactivé le 01/10/2028) |

### Patterns de cache
| Pattern | Principe | Cas |
|---|---|---|
| **Cache-aside** | L'application lit le cache ; en cas d'absence, lit la base puis remplit le cache avec un TTL | Catalogue produits, données de référence |
| **Content cache** | Fragments statiques (en-têtes, pieds de page) servis depuis Redis | Pages web |
| **Session store** | État de session ou panier hors du serveur web | Fermes web sans affinité |
| **Output cache** | Réponse HTTP entière mise en cache | ASP.NET, APIM |
| **Write-through / write-behind** | Écriture dans le cache propagée vers la base (synchrone / asynchrone) | Données très lues et écrites |
| **Déduplication, leaderboards, files, transactions** | Structures Redis (sets, sorted sets, listes) | Classement de jeu, file de jobs |

```bash
# Azure Managed Redis Balanced, zones par défaut, accès Entra ID
az redisenterprise create --resource-group rg-cache --name amr-contoso \
  --location westeurope --sku Balanced_B5
```

## Front Door cache
**Azure Front Door Standard/Premium** = point d'entrée **global** HTTP(S) (anycast, réseau périphérique Microsoft) combinant load balancing L7 entre régions, **CDN** (cache des contenus statiques et dynamiques en périphérie), terminaison TLS et **WAF**.

| | **Standard** | **Premium** |
|---|---|---|
| Cache, compression, rules engine | Oui | Oui |
| WAF règles personnalisées | Oui | Oui |
| WAF **règles managées** (DRS) + **protection bots** | Non | **Oui** |
| **Private Link** vers l'origine (App Service, Storage, ILB…) | Non | **Oui** |

- Cache : durée pilotée par les en-têtes de l'origine ou par le rules engine ; comportement des query strings configurable ; purge à la demande.
- Origines privées sans exposition publique → **Premium** + Private Link.
- **Front Door (classic)** : retrait le **31/03/2027** ; **Azure CDN Standard from Microsoft (classic)** : retrait le **30/09/2027** → migrer vers Front Door Standard/Premium.
- Architecture type : **Front Door** (WAF, cache) → **APIM** (gestion d'API) → backends ; ou Front Door → **Application Gateway** régional → AKS.

```bash
az afd profile create --resource-group rg-edge --profile-name afd-contoso --sku Premium_AzureFrontDoor
```

Pour le choix détaillé Front Door / Traffic Manager / Application Gateway / Load Balancer, voir [Load balancing](../05-infra-migration-reseau/07-load-balancing.md).

## Tableaux de comparaison / de décision
| Besoin | Service | Pourquoi pas … |
|---|---|---|
| Throttling, clés, versions, portail développeur | **API Management** | Front Door / App Gateway : pas de gestion d'API |
| API serverless à faible trafic, paiement à l'appel | APIM **Consumption** | Pas de portail ni de VNet |
| Dev/test d'APIM | **Developer** | Pas de SLA → jamais en prod |
| API publique, backends dans un VNet | APIM **Standard v2** | Basic v2 / Standard classique : pas d'accès VNet sortant |
| Gateway uniquement interne | APIM **Premium / Premium v2** (injection, mode interne) | Standard v2 : intégration sortante seulement |
| Gateways dans plusieurs régions | APIM **Premium classique** | Premium v2 : une seule région |
| Gateway on-premises / autre cloud | **Self-hosted gateway** (Premium) | v2 et Consumption : non |
| Cache applicatif, sessions | **Azure Managed Redis** | Azure Cache for Redis : en retrait |
| Cache actif-actif multi-région | Managed Redis + **active geo-replication** | Flash Optimized, B0/B1 : non |
| Très gros cache à coût réduit | Managed Redis **Flash Optimized** | Memory Optimized : tout en RAM |
| Contenu statique pour des utilisateurs mondiaux | **Front Door** Standard/Premium | CDN classic / Front Door classic : retirés |
| Mettre en cache des réponses d'API | APIM `cache-lookup` / `cache-store` (Redis externe en Consumption) | — |

| Service | Couche | Portée | Rôle principal |
|---|---|---|---|
| **APIM** | L7 API | Régionale (multi-région en Premium) | Gestion d'API |
| **Front Door** | L7 HTTP | **Globale** | Entrée globale, CDN, WAF |
| **Application Gateway** | L7 HTTP | **Régionale** | Load balancer + WAF |

## Pièges d'examen
- Choisir **Premium v2** pour un déploiement multi-région d'APIM : seul le **Premium classique** le permet.
- Choisir **Developer** pour la production « parce qu'il a toutes les fonctionnalités » : **pas de SLA**.
- Confondre **intégration VNet** (sortante, Standard v2) et **injection VNet** (la gateway dans le VNet, Premium/Premium v2).
- Proposer le cache intégré en **Consumption** : il n'existe pas, il faut un **cache externe** Redis.
- Confondre **versions** (changement cassant, visible des clients) et **revisions** (changement non cassant, testable avant mise en service).
- Recommander **Azure Cache for Redis** Enterprise pour un nouveau projet : création bloquée, retrait le 31/03/2027 → **Azure Managed Redis**.
- Exiger **active geo-replication** sur **Flash Optimized** : non supporté.
- Utiliser **Front Door Standard** pour joindre une origine via **Private Link** : Premium requis.
- Proposer Front Door à la place d'APIM pour des **clés d'abonnement et quotas** : Front Door ne gère pas les API.

## Questions flash
1. Quel tier APIM permet des gateways dans plusieurs régions ?
<details><summary>Réponse</summary>

**Premium classique** uniquement (jusqu'à 12 unités par région).
</details>

2. Une API publique doit appeler des backends privés dans un VNet, au moindre coût en tier v2. Quel tier ?
<details><summary>Réponse</summary>

**Standard v2** (intégration VNet sortante).
</details>

3. Quels tiers APIM supportent l'injection VNet ?
<details><summary>Réponse</summary>

**Developer**, **Premium** et **Premium v2**.
</details>

4. Où déployer une gateway APIM on-premises, et avec quel tier en production ?
<details><summary>Réponse</summary>

**Self-hosted gateway** (conteneur), tier **Premium** (Developer limité à 1 nœud, hors production).
</details>

5. Pourquoi le tier Developer est-il exclu de la production ?
<details><summary>Réponse</summary>

Il n'a **pas de SLA**.
</details>

6. Comment mettre en cache des réponses avec APIM Consumption ?
<details><summary>Réponse</summary>

Avec un **cache externe** compatible Redis (Azure Managed Redis), Consumption n'ayant pas de cache intégré.
</details>

7. Version ou revision pour un changement non cassant à tester avant publication ?
<details><summary>Réponse</summary>

**Revision**.
</details>

8. Quel tier Azure Managed Redis pour un très gros cache au coût le plus bas ?
<details><summary>Réponse</summary>

**Flash Optimized** (RAM + NVMe), sans active geo-replication.
</details>

9. Date de retrait d'Azure Cache for Redis Basic/Standard/Premium ?
<details><summary>Réponse</summary>

**30/09/2028** (Enterprise : 31/03/2027).
</details>

10. Quel tier Front Door pour atteindre une origine via Private Link avec WAF managé ?
<details><summary>Réponse</summary>

**Premium**.
</details>

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — objectifs « Recommend an API integration solution » et « Recommend a caching solution »
- https://learn.microsoft.com/en-us/azure/api-management/api-management-features — fonctionnalités par tier (VNet, private endpoint, multi-région, zones, cache, unités, self-hosted gateway, workspaces)
- https://learn.microsoft.com/en-us/azure/api-management/api-management-key-concepts — gateway, policies, products, subscriptions, developer portal
- https://learn.microsoft.com/en-us/azure/api-management/api-management-versions — versions et revisions
- https://learn.microsoft.com/en-us/azure/api-management/api-management-howto-deploy-multi-region — déploiement multi-région Premium
- https://learn.microsoft.com/en-us/azure/api-management/api-management-howto-cache — policies cache-lookup / cache-store, placement du rate-limit
- https://learn.microsoft.com/en-us/azure/redis/overview — Azure Managed Redis : tiers, tailles, geo-replication, modules, patterns
- https://learn.microsoft.com/en-us/azure/azure-cache-for-redis/retirement-faq — calendrier de retrait d'Azure Cache for Redis
- https://learn.microsoft.com/en-us/azure/frontdoor/standard-premium/tier-comparison — Front Door Standard vs Premium
- https://learn.microsoft.com/en-us/azure/frontdoor/tier-migration — retrait de Front Door classic et CDN classic
- https://learn.microsoft.com/en-us/azure/architecture/best-practices/caching — patterns de cache (cache-aside, write-through)
