# Load balancing : Front Door, Application Gateway, Load Balancer, Traffic Manager — AZ-305
> Fiche détaillée du sujet « Load balancing » de la mind map de [05 — Infrastructure : migrations et réseau](../05-infra-migration-reseau.md). Domaine officiel : **Design infrastructure solutions (30–35 %)** → *Design network solutions* → « Recommend a load-balancing and routing solution ».

## L'essentiel en 5 lignes
- Deux axes suffisent pour 90 % des questions : **portée** (régional ou **global**) × **couche** (**HTTP(S)** L7 ou **non HTTP(S)** L4). Global + HTTP(S) → **Front Door** ; régional + HTTP(S) → **Application Gateway** ; régional + TCP/UDP → **Load Balancer** ; global + non HTTP(S) → **Global load balancer** (anycast L4) ou **Traffic Manager** (DNS).
- **Front Door** = point d'entrée **global** en edge (anycast, split TCP, cache, WAF, failover entre régions en quelques secondes) ; **Premium** ajoute **règles WAF managées**, **bot protection** et **Private Link vers l'origine**.
- **Application Gateway v2** = reverse proxy **régional** L7 (routage par chemin/hôte, terminaison et ré-chiffrement TLS, affinité par cookie, **WAF v2**, autoscaling, zones) ; il sait aussi proxifier du **TCP/TLS** (L4). La v1 est **retirée depuis le 28/04/2026**.
- **Load Balancer Standard** = L4 pass-through régional, **public ou interne**, zone-redundant, **HA ports**, **outbound rules** ; variantes **Global** (ex-*cross-region*, IP anycast devant des LB régionaux publics) et **Gateway** (chaînage transparent de NVA).
- **Traffic Manager** = **DNS** uniquement : il renvoie une adresse, le client se connecte **directement** au point de terminaison ; tout protocole, endpoints Azure **et externes**, mais failover **plus lent** (TTL et caches DNS) et ni WAF, ni cache, ni terminaison TLS.

## Front Door global L7
### Ce que fait Front Door
- Réseau **edge** Microsoft mondial : le client se connecte au **point de présence le plus proche** via une **IP anycast**, la connexion TCP/TLS est terminée en edge (**split TCP**) et le trafic vers l'origine emprunte le **backbone Microsoft**.
- **Accélération** des contenus dynamiques (split TCP, connexions réutilisées) et **cache** des contenus statiques (CDN intégré, compression).
- **Routage** vers des **origin groups** : selon la **latence** (origine la plus rapide parmi celles dans la plage de sensibilité), la **priorité** (actif/passif), le **poids** (répartition pondérée), avec **affinité de session** optionnelle. Sondes de santé par origine.
- **Rules engine** : réécriture d'URL, redirections, en-têtes, override de cache par règle.
- **WAF** intégré (politique Front Door) appliqué **en edge**, avant que le trafic n'atteigne la région.
- **Certificats TLS managés** pour les domaines personnalisés, HTTPS de bout en bout.
- Origines possibles : App Service, Storage (static website), Container Apps, Application Gateway, IP publique de LB, tout nom d'hôte public (y compris hors Azure).

### Standard ou Premium
| Fonction | Standard | Premium |
|---|---|---|
| Accélération, cache, routage global, rules engine | Oui | Oui |
| WAF : règles **personnalisées** | Oui | Oui |
| WAF : **règles managées Microsoft** (DRS) | Non | **Oui** |
| **Bot protection** | Non | **Oui** |
| **Private Link vers l'origine** (origine sans IP publique exposée) | Non | **Oui** |
| Rapports de sécurité (WAF) | Limités | Complets |

- Passage **Standard → Premium** possible sans recréer le profil ; pas d'outil de retour en arrière Premium → Standard.
- **Verrouiller l'origine** sur Front Door :
  - **Premium** : **Private Link** vers l'origine (App Service, Storage, ILB interne, etc.) → l'origine peut fermer son accès public ;
  - **Standard** : restreindre l'origine au **service tag `AzureFrontDoor.Backend`** **et** vérifier l'en-tête **`X-Azure-FDID`** (identifiant du profil), sinon n'importe quel autre profil Front Door pourrait l'atteindre.

### Retraits à connaître
- **Front Door (classic)** : plus de création de nouveaux profils depuis le **31/03/2025**, **retrait le 31/03/2027** → migrer vers Front Door **Standard/Premium** (outil de migration dans le portail).
- **Azure CDN Standard from Microsoft (classic)** : **retrait le 30/09/2027** → Front Door Standard/Premium.
- Toute réponse proposant « créer un Front Door (classic) » ou « Azure CDN classic » pour un nouveau projet est fausse.

```bash
# Profil Front Door Premium (WAF managé + Private Link vers l'origine)
az afd profile create -g rg-edge --profile-name fd-shop --sku Premium_AzureFrontDoor
az afd endpoint create -g rg-edge --profile-name fd-shop --endpoint-name shop \
  --enabled-state Enabled
```

### Quand Front Door seul ne suffit pas
- Besoin de **traitement L7 par requête dans le VNet** (routage interne par chemin vers plusieurs pools, WAF régional, terminaison TLS dans la région) → **Front Door + Application Gateway** dans chaque région.
- **APIs** à gouverner (quotas, clés, transformation, portail) → **Front Door + API Management** (voir [API Management et cache](../04-infra-compute-applicatif/06-api-cache.md)).
- **VMs IaaS** derrière → **Front Door + Load Balancer** régional ; **AKS** → **Front Door + Application Gateway for Containers / AGIC**.

## App Gateway régional L7
### Fonctions clés (v2)
- **Reverse proxy terminant** : la connexion client se termine sur la passerelle, qui en ouvre une nouvelle vers le backend.
- **Routage** : par **chemin d'URL** (`/images/*` → pool A, `/api/*` → pool B), **multi-site** (plusieurs noms d'hôte sur une même passerelle), **redirections** (HTTP → HTTPS), **réécriture** d'en-têtes et d'URL.
- **TLS** : terminaison (déchargement), **TLS de bout en bout** (ré-chiffrement vers le backend), **mutual TLS** côté client, certificats depuis **Key Vault**.
- **Affinité de session** par **cookie** géré par la passerelle, **connection draining**, WebSocket et HTTP/2.
- **WAF v2** (règles managées OWASP/DRS, règles personnalisées, bot protection) : voir [Sécurité réseau](06-securite.md).
- **Autoscaling** et **zone redundancy** sur la v2, **IP frontale statique**, frontend **public et/ou privé**.
- **Proxy L4 TCP/TLS** : la v2 sait aussi proxifier du TCP ou du TLS non HTTP (fonction plus récente, moins centrale à l'examen).
- Déployée dans un **sous-réseau dédié** du VNet → backends possibles : VMs, VMSS, App Service, IP privées (y compris on-prem via VPN/ExpressRoute), AKS.

### Variantes et retraits
| Option | Pour quoi | Remarque |
|---|---|---|
| **Application Gateway v2** (Standard_v2 / WAF_v2) | Entrée HTTP(S) régionale, WAF régional | SKU de référence |
| **Application Gateway v1** | — | **Retirée le 28/04/2026** → migrer vers v2 |
| **Application Gateway for Containers** | Ingress L7 pour **AKS** (Gateway API, trafic splitting, mises à jour rapides) | Successeur moderne d'AGIC pour les nouveaux projets |
| **AGIC** (Application Gateway Ingress Controller) | AKS derrière une App Gateway v2 existante | Pilote une App Gateway classique depuis Kubernetes |

### Points de conception
- **Régional** : une passerelle par région. Pour du multi-région, la mettre **derrière Front Door** (ou derrière Traffic Manager si l'on refuse Front Door), jamais seule devant des backends de plusieurs régions (point unique de défaillance régional + latence).
- **App Gateway et Azure Firewall** : pour inspecter à la fois en L7 (WAF) et en L3–L7 (IDPS), les deux se combinent (en parallèle ou App Gateway avant le Firewall) ; c'est **App Gateway** qui termine le TLS **entrant**.
- **Application interne** (intranet, HTTP) : App Gateway avec **frontend privé** seulement, joignable via VPN/ExpressRoute.

## Load Balancer régional L4
### Load Balancer Standard
- **Pass-through L4** (TCP/UDP) : pas de terminaison, pas de lecture HTTP, latence très faible, l'**IP du client est conservée**.
- **Public** (IP publique Standard en frontend) ou **interne** (IP privée d'un sous-réseau).
- **Zone-redundant** (frontend redondant dans les zones) ou **zonal**.
- **Distribution** : hachage **5-tuple** par défaut ; persistance de session **client IP** (2-tuple) ou **client IP + protocole** (3-tuple).
- **Sondes de santé** TCP, HTTP ou HTTPS.
- **HA ports** (LB **interne** uniquement) : une règle pour **tous les ports et protocoles** → typique devant des **NVA** en haute disponibilité.
- **Inbound NAT rules** (accès à une VM précise par port) et **outbound rules** (SNAT contrôlé pour la sortie) ; pour une sortie à grande échelle, préférer **NAT Gateway** (voir [Connectivité](05-connectivite.md)).
- **Basic** : **retiré le 30/09/2025** (comme l'IP publique Basic) → toujours **Standard**.
- Détails d'implémentation (pools, règles, sondes) : [Load Balancer (AZ-104)](../../../04-az-104/topics/04-reseau/07-load-balancer.md).

### Global load balancer (ex-cross-region)
- Le **Global tier** du Load Balancer Standard (anciennement appelé *cross-region Load Balancer*) place une **IP anycast statique** (IPv4 et IPv6) **devant des Load Balancers régionaux publics**.
- Le client est dirigé vers la **région participante la plus proche** (géo-proximité) ; si une région devient indisponible (sonde toutes les **5 secondes**), le trafic part vers la suivante **sans changer d'IP** ni dépendre d'un TTL DNS.
- **IP client préservée**, déploiement dans une **home region** (liste fixe de régions), backends dans des **régions participantes**.
- Limites à connaître : backends = **LB régionaux publics Standard** uniquement (pas de frontend **interne**), **pas d'outbound rules**, pas d'ICMP, on ne **convertit pas** un LB régional en global, même SLA que le LB Standard.

### Gateway Load Balancer
- Insère de façon **transparente** des **NVA tierces** (pare-feu, IDS, analyse) dans le chemin du trafic entrant/sortant, sans UDR.
- Frontend **privé**, règle en **HA ports**, encapsulation **VXLAN** ; on le **chaîne** au frontend d'un **LB public Standard** ou à la configuration IP publique Standard d'une VM.
- Ne peut pas servir de **next hop** dans une UDR, et ne se chaîne pas au Global load balancer.

## Traffic Manager DNS
### Principe
- Traffic Manager répond aux **requêtes DNS** avec l'endpoint choisi selon la méthode de routage ; le client se connecte ensuite **directement** à cet endpoint. Il ne voit **jamais** le trafic applicatif.
- Conséquences : **tout protocole**, coût faible, endpoints **hors Azure** possibles ; mais **pas** de WAF, de cache, de terminaison TLS, d'affinité de session, et un failover qui dépend du **TTL** et des **caches DNS** des clients (plus lent que Front Door ou que l'anycast du Global LB).
- **Surveillance** des endpoints en HTTP, HTTPS ou TCP (intervalle, nombre d'échecs tolérés et TTL réglables).

### Méthodes de routage
| Méthode | Comportement | Cas typique |
|---|---|---|
| **Priority** | Endpoint principal, les autres en secours | Actif/passif, reprise après sinistre |
| **Weighted** | Répartition selon un poids (1 à 1 000) | Montée progressive d'une nouvelle version, migration |
| **Performance** | Endpoint à la **latence réseau la plus faible** (table de latence Internet) | Utilisateurs répartis dans le monde |
| **Geographic** | Endpoint selon la **localisation géographique** de la requête DNS | Souveraineté des données, contenus localisés |
| **MultiValue** | Renvoie **plusieurs** endpoints sains | Clients qui réessaient sur une autre adresse |
| **Subnet** | Endpoint selon la **plage d'IP** source | Réseaux d'entreprise connus, tests ciblés |

- Endpoints : **Azure** (ressource avec IP publique), **External** (IP ou FQDN hors Azure, ex. datacenter on-prem), **Nested** (un autre profil Traffic Manager).
- **Profils imbriqués** (*nested*) : combiner deux méthodes, ex. **Geographic** au niveau parent puis **Priority** ou **Performance** dans chaque zone ; recommandé avec Geographic pour qu'une zone ne se retrouve pas sans endpoint sain.
- **Geographic** : une requête venant d'une zone non mappée reçoit une réponse **vide (NODATA)** → prévoir une région « World » par défaut.
- **Performance** se base sur l'IP du **résolveur DNS récursif** du client, pas sur l'IP réelle de l'utilisateur.
- **MultiValue** n'accepte que des endpoints **externes** IPv4/IPv6.

```bash
# Actif/passif entre deux régions, sondes HTTPS
az network traffic-manager profile create -g rg-global -n tm-erp \
  --routing-method Priority --unique-dns-name contoso-erp \
  --ttl 30 --protocol HTTPS --port 443 --path /health
az network traffic-manager endpoint create -g rg-global --profile-name tm-erp \
  -n weu --type azureEndpoints --target-resource-id "$PIP_WEU_ID" --priority 1
az network traffic-manager endpoint create -g rg-global --profile-name tm-erp \
  -n onprem --type externalEndpoints --target erp.contoso.com --priority 2
```

### Quand préférer Traffic Manager
- Protocole **non HTTP(S)** et besoin global, avec endpoints **hors Azure** ou backends qui ne sont pas des LB publics Standard (ce que le Global LB ne couvre pas).
- **Migration progressive** on-prem → Azure par poids (endpoint externe on-prem + endpoint Azure).
- Routage **géographique** strict pour des raisons réglementaires.
- Éviter quand la question parle de **WAF**, **cache**, **terminaison TLS** ou **failover le plus rapide possible**.

## API Management : un cas à part
- APIM n'est **pas** un load balancer généraliste : il sert à **publier et gouverner des APIs** (policies, quotas, clés, transformation, portail développeurs).
- Il peut **répartir vers des backends** (pools de backends avec répartition round-robin, pondérée ou par priorité, et circuit breaker) et se déployer en **multi-région** (niveau Premium), d'où sa présence dans le tableau de l'Architecture Center pour les **APIs HTTP(S)**.
- Combinaison classique : **Front Door → APIM** (global) ou **Application Gateway → APIM interne** (régional, WAF devant APIM).

## Tableaux de comparaison / de décision
### Les services d'un coup d'œil
| Service | Portée | Couche | Trafic | Proxy ? | Points forts |
|---|---|---|---|---|---|
| **Front Door** | Global | L7 | HTTP(S) | Oui (edge) | Accélération, cache, WAF en edge, failover rapide multi-région, Private Link (Premium) |
| **Application Gateway v2** | Régional | L7 (+ TCP/TLS) | HTTP(S) | Oui (terminant) | Routage chemin/hôte, TLS bout en bout, WAF v2, cookies d'affinité |
| **Application Gateway for Containers** | Régional | L7 | HTTP(S) | Oui | Ingress AKS (Gateway API) |
| **Load Balancer Standard** | Régional | L4 | TCP/UDP | Non (pass-through) | Interne ou public, zones, HA ports, outbound rules |
| **Global load balancer** | Global | L4 | TCP/UDP | Non | IP anycast statique devant des LB régionaux publics |
| **Gateway Load Balancer** | Régional | L3/L4 | Tout (VXLAN) | Non | Chaînage transparent de NVA |
| **Traffic Manager** | Global | DNS | Tout | **Non** (DNS seul) | Endpoints externes, 6 méthodes, profils imbriqués |
| **API Management** | Régional / global | L7 | APIs HTTP(S) | Oui | Gouvernance d'APIs, pools de backends |

### Arbre de décision (adapté de l'Architecture Center)
| Étape | Question | Oui → | Non → |
|---|---|---|---|
| 1 | Trafic **HTTP(S)** ? | Étape 2 | Étape 5 |
| 2 | Exposé à **Internet** ? | Étape 3 | **Application Gateway** (frontend privé) ou **Load Balancer interne** |
| 3 | **Global / multi-région** ou besoin d'accélération edge ? | Étape 4 | **Application Gateway** |
| 4 | Besoin de **traitement L7 par requête dans la région** (WAF régional, routage interne, TLS dans le VNet) ? | **Front Door + Application Gateway** | **Front Door** seul (PaaS) ; **+ Load Balancer** (IaaS) ; **+ AGIC / App Gateway for Containers** (AKS) |
| 5 | **Global** ? | **Global load balancer** (anycast, LB publics) ou **Traffic Manager** (DNS, endpoints externes) | **Load Balancer** (public ou interne) |

### Mot-clé → réponse
| Indice dans l'énoncé | Réponse |
|---|---|
| « routage par chemin d'URL », « multi-site », « une région » | **Application Gateway** |
| « plusieurs régions », « latence la plus faible », « HTTP », « cache » | **Front Door** |
| « règles WAF managées », « bot protection », « Private Link vers l'origine » sur l'entrée globale | **Front Door Premium** |
| « TCP/UDP », « une région », « interne » | **Load Balancer** interne Standard |
| « IP statique unique », « anycast », « TCP », « plusieurs régions » | **Global load balancer** |
| « DNS », « endpoint on-prem », « tout protocole », « répartition pondérée progressive » | **Traffic Manager** |
| « données doivent rester dans le pays de l'utilisateur » (routage) | **Traffic Manager Geographic** |
| « insérer des appliances tierces sans UDR » | **Gateway Load Balancer** |
| « NVA en haute disponibilité », « tous les ports » | **LB interne** avec **HA ports** |
| « ingress AKS », « Gateway API » | **Application Gateway for Containers** |
| « APIs », « quotas », « clés d'abonnement » | **API Management** (derrière Front Door ou App Gateway) |

### Combinaisons classiques
| Architecture | Usage |
|---|---|
| Front Door → App Service (Private Link, Premium) | Web PaaS mondial, origine sans accès public |
| Front Door → Application Gateway (WAF) → VMs / AKS | Multi-région avec routage L7 interne par région |
| Front Door → Load Balancer → VMs | Web IaaS mondial sans traitement L7 régional |
| Traffic Manager → Load Balancers régionaux | Non HTTP multi-région avec endpoints variés |
| Global load balancer → LB régionaux publics | Non HTTP multi-région, IP fixe, failover sans DNS |
| Application Gateway → APIM interne | APIs régionales protégées par WAF |
| LB public chaîné à un Gateway Load Balancer → NVA | Inspection transparente par un pare-feu tiers |

Pour la haute disponibilité de bout en bout (zones, régions, RTO), voir aussi [Haute disponibilité](../03-continuite/06-ha.md).

## Pièges d'examen
- **Traffic Manager pour du HTTP avec WAF ou cache** : il ne fait que du DNS, ne voit pas le trafic → **Front Door**.
- **Application Gateway pour du multi-région** : il est **régional** ; seul devant des backends de plusieurs régions, il devient un point unique de défaillance et ajoute de la latence → Front Door (éventuellement devant des App Gateways).
- **Front Door pour du TCP/UDP** : Front Door ne traite que du **HTTP(S)** → Global load balancer ou Traffic Manager.
- **Front Door Standard avec règles WAF managées ou Private Link** : ces fonctions exigent **Premium**.
- **Load Balancer pour du routage par URL** : il est L4, il ne lit pas le HTTP → Application Gateway.
- **Global load balancer devant des LB internes** : il n'accepte que des **LB régionaux publics Standard** en backend.
- **« Cross-region Load Balancer »** : c'est le même produit, désormais présenté comme le **Global tier** du Load Balancer Standard ; les deux noms peuvent apparaître.
- **Basic Load Balancer, App Gateway v1, Front Door (classic)** : retirés ou en fin de vie (30/09/2025, 28/04/2026, 31/03/2027) → jamais la bonne réponse pour un nouveau design.
- **Traffic Manager Geographic sans région par défaut** : les requêtes de zones non mappées reçoivent une réponse vide.
- **Failover « le plus rapide possible »** : DNS (Traffic Manager) dépend des TTL et caches → préférer Front Door (HTTP) ou Global LB (L4).

## Questions flash
1. Une application web est déployée dans trois régions ; les utilisateurs sont mondiaux ; on veut la latence la plus faible, du cache et un WAF. Quel service ?
<details><summary>Réponse</summary>

**Azure Front Door** (global, L7, edge, cache, WAF). Premium si règles WAF managées, bot protection ou Private Link vers l'origine sont demandés.
</details>

2. Une application dans une seule région doit router `/api/*` vers un pool et `/images/*` vers un autre, avec WAF. Quel service ?
<details><summary>Réponse</summary>

**Application Gateway v2 (WAF_v2)** : routage par chemin d'URL régional et WAF v2.
</details>

3. Un service de jeu en UDP tourne dans deux régions ; les clients doivent utiliser une IP fixe unique et basculer sans dépendre du DNS. Quel service ?
<details><summary>Réponse</summary>

Le **Global load balancer** (Global tier du Load Balancer Standard, ex-cross-region) : IP anycast statique devant des LB régionaux publics, failover sans changement d'IP.
</details>

4. Pendant une migration, 10 % des utilisateurs doivent aller vers Azure et 90 % vers le datacenter on-prem, protocole TCP propriétaire. Quel service et quelle méthode ?
<details><summary>Réponse</summary>

**Traffic Manager** en routage **Weighted**, avec un endpoint **externe** (on-prem) et un endpoint Azure.
</details>

5. Pourquoi Traffic Manager bascule-t-il plus lentement que Front Door ?
<details><summary>Réponse</summary>

Parce qu'il agit au niveau **DNS** : les clients et résolveurs gardent l'ancienne réponse en cache jusqu'à l'expiration du **TTL**. Front Door est un proxy et redirige immédiatement le trafic vers une origine saine.
</details>

6. Deux NVA tierces doivent être en haute disponibilité derrière un équilibreur interne, pour tous les ports et protocoles. Quelle configuration ?
<details><summary>Réponse</summary>

**Load Balancer interne Standard** avec une règle **HA ports**.
</details>

7. L'origine App Service ne doit avoir aucun accès public et n'être joignable que par l'entrée globale. Quelle option ?
<details><summary>Réponse</summary>

**Front Door Premium** avec **Private Link vers l'origine** ; l'accès public de l'App Service peut alors être désactivé.
</details>

8. Les utilisateurs européens doivent être servis exclusivement par la région Europe pour des raisons réglementaires (application non HTTP). Quel service ?
<details><summary>Réponse</summary>

**Traffic Manager** en routage **Geographic** (de préférence avec profils imbriqués pour la résilience dans chaque zone).
</details>

9. Une architecture multi-région IaaS a besoin d'un WAF régional et d'un routage interne par chemin dans chaque région, avec une entrée globale. Quelle combinaison ?
<details><summary>Réponse</summary>

**Front Door → Application Gateway (WAF v2)** dans chaque région → VMs.
</details>

10. Quel service permet d'insérer un pare-feu tiers de façon transparente devant un Load Balancer public, sans UDR ?
<details><summary>Réponse</summary>

Le **Gateway Load Balancer**, chaîné au frontend du LB public Standard.
</details>

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — objectif « Recommend a load-balancing and routing solution »
- https://learn.microsoft.com/en-us/azure/architecture/guide/technology-choices/load-balancing-overview — tableau des services (portée, HTTP(S) ou non) et arbre de décision
- https://learn.microsoft.com/en-us/azure/frontdoor/front-door-overview — fonctions de Front Door (edge, accélération, WAF, routage)
- https://learn.microsoft.com/en-us/azure/frontdoor/front-door-cdn-comparison — Standard vs Premium, retraits Front Door (classic) et CDN classic
- https://learn.microsoft.com/en-us/azure/frontdoor/origin-security — verrouillage de l'origine (Private Link, service tag, en-tête X-Azure-FDID)
- https://learn.microsoft.com/en-us/azure/application-gateway/overview — fonctions d'Application Gateway v2
- https://learn.microsoft.com/en-us/azure/application-gateway/v1-retirement — retrait d'Application Gateway v1
- https://learn.microsoft.com/en-us/azure/load-balancer/load-balancer-overview — Load Balancer Standard (L4, public/interne, zones)
- https://learn.microsoft.com/en-us/azure/load-balancer/load-balancer-ha-ports-overview — HA ports sur LB interne
- https://learn.microsoft.com/en-us/azure/load-balancer/cross-region-overview — Global load balancer (anycast, home regions, limites)
- https://learn.microsoft.com/en-us/azure/load-balancer/gateway-overview — Gateway Load Balancer (VXLAN, chaînage, limites)
- https://learn.microsoft.com/en-us/azure/traffic-manager/traffic-manager-routing-methods — six méthodes de routage, endpoints, NODATA en Geographic
- https://learn.microsoft.com/en-us/azure/traffic-manager/traffic-manager-how-it-works — fonctionnement DNS, connexion directe du client
- https://learn.microsoft.com/en-us/azure/api-management/backends — pools de backends et répartition dans API Management
