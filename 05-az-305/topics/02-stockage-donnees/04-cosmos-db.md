# Azure Cosmos DB : API, cohérence, capacité — AZ-305
> Fiche détaillée du sujet « Cosmos DB » de la mind map de [02 — Stockage des données](../02-stockage-donnees.md). Domaine officiel : **Design data storage solutions (20–25 %)** — *Recommend a solution for storing semi-structured data* (et l'équilibre fonctionnalités / performance / coût).

## L'essentiel en 5 lignes
- Principe : Cosmos DB échange cohérence contre latence et coût ; Session, le défaut, suffit presque toujours et reste compatible avec les multi-region writes.
- API choisie à la création : NoSQL pour le neuf ; MongoDB, Cassandra, Gremlin, Table pour l'existant ; MongoDB vCore s'appelle désormais Azure DocumentDB.
- Cinq niveaux : Strong, Bounded staleness, Session, Consistent prefix, Eventual ; Strong et Bounded lisent à 2× RU ; Strong est interdit en multi-write.
- Capacité : provisionné pour le trafic stable, autoscale de 10 % à 100 % du max, serverless pour l'intermittent mais une seule région.
- Partition key à forte cardinalité ; partition logique limitée à 20 GB et 10 000 RU/s ; hierarchical partition keys pour un gros tenant.

## Choisir l'API : NoSQL native par défaut
### Choisir l'API

| Charge | API / service | Pourquoi |
|---|---|---|
| Nouvelle application, documents JSON, schéma variable, **vector search**, intégration Functions/Fabric | **Cosmos DB for NoSQL** | API native, toutes les nouveautés y arrivent d'abord |
| Application **MongoDB existante** qui veut distribution globale, RU, serverless, multi-region writes | **Cosmos DB for MongoDB (RU)** | Compatibilité wire protocol + moteur Cosmos |
| Application MongoDB, modèle **cluster vCore**, compatibilité maximale, agrégations longues | **Azure DocumentDB** | vCores et stockage facturés séparément, SLA **99,995 %**, moteur open source DocumentDB (Linux Foundation, licence MIT), wire protocol 5.0 à 8.0 |
| Application **Cassandra** (CQL) | **Cosmos DB for Apache Cassandra** (ou **Azure Managed Instance for Apache Cassandra** pour garder le contrôle du cluster) | Pas de réécriture |
| **Graphe** (relations, recommandations, fraude) | **Cosmos DB for Apache Gremlin** | Traversées ; aucune annonce de retrait, mais Microsoft oriente l'OLAP graphe vers Graph in Microsoft Fabric |
| Application **Azure Table Storage** qui veut latence garantie, global, index secondaires | **Cosmos DB for Table** | Migration sans changement de code |
| PostgreSQL distribué | **PostgreSQL Flexible Server elastic clusters** | Cosmos DB for PostgreSQL : « no longer recommended for new projects » |

### Table Storage ou Cosmos DB for Table ?

| | Azure Table Storage | Cosmos DB for Table |
|---|---|---|
| Latence | Rapide, sans borne supérieure | **< 10 ms** en lecture, **< 15 ms** en écriture au P99 |
| Débit | **20 000 opérations/s** par compte | > 10 millions d'opérations/s par table (provisionné) |
| Distribution | Une région + un secondaire en lecture optionnel | 1 à 30+ régions |
| Index | PartitionKey + RowKey seulement | **Indexation automatique de toutes les propriétés** |
| SLA | 99,99 % | 99,99 % mono-région, 99,999 % en lecture multi-région |
| Coût | Faible (stockage) | RU/s + stockage |

Règle : clé-valeur simple et budget serré → **Table Storage** ; latence garantie, global, requêtes sur d'autres propriétés → **Cosmos DB for Table**.

### Fonctions de conception de l'API NoSQL
- Latence garantie : lectures et écritures **< 10 ms au P99** dans la région locale.
- **Vector search** intégré (index `flat` jusqu'à 505 dimensions, `quantizedFlat` et `diskANN` jusqu'à 4 096), activé par défaut, pour des scénarios RAG.
- **Change feed** : flux des modifications, base des architectures événementielles (Functions, matérialisation de vues).
- **Indexation automatique** de toutes les propriétés (politique d'indexation personnalisable pour réduire les RU d'écriture).
- Transactions ACID **dans une partition logique** (procédures stockées, transactional batch).

## Niveaux de cohérence : Session par défaut
### Les cinq niveaux

| Niveau | Garantie | Coût en lecture | Cas typique |
|---|---|---|---|
| **Strong** | Linéarisable : toujours la dernière écriture validée | **2×** RU (quorum local minoritaire) | Solde, stock, réservation |
| **Bounded staleness** | Retard borné par **K versions** ou **T secondes** (le premier atteint) | **2×** RU | Mono-écriture multi-région « quasi forte » |
| **Session** (défaut) | Dans une session : *read-your-writes*, *write-follows-reads*, lectures monotones (session token) | 1 réplica | Panier, profil, la majorité des apps |
| **Consistent prefix** | Jamais d'ordre inversé ; les écritures d'une transaction batch sont vues ensemble | 1 réplica | Fil d'actualité, statuts |
| **Eventual** | Aucune garantie d'ordre, convergence à terme | 1 réplica, le moins cher | Likes, compteurs |

- Bornes minimales de Bounded staleness : **10 écritures ou 5 s** en mono-région ; **100 000 écritures ou 300 s** en multi-région.
- **Surcharge par requête** : on peut seulement **relâcher** (vers plus faible) au niveau SDK ou requête ; lire plus fort que le défaut n'est possible qu'avec `ReadConsistencyStrategy`, en **preview** (SDK Java et .NET récents, mode direct).

### RPO selon le niveau

| Configuration | Strong | Bounded staleness | Session / Consistent prefix / Eventual |
|---|---|---|---|
| Une seule région | < 240 min | < 240 min | < 240 min |
| Multi-région, une région d'écriture | **0** | K & T | < 15 min |
| Multi-région, écritures multiples | Non autorisé | K & T (anti-pattern) | < 15 min |

### Pourquoi Session est presque toujours la bonne réponse
- L'utilisateur voit **ses propres** écritures immédiatement, les autres peuvent voir un léger retard.
- Latence et débit proches d'Eventual, lectures sur un seul réplica.
- Compatible avec **multi-region writes**.
- Défaut du compte ; aucune configuration à faire.

## Strong, multi-region writes et disponibilité
- **Interdit** avec plusieurs régions d'écriture : « accounts with multiple write regions can't use strong consistency ».
- Bloqué par défaut si les régions sont distantes de plus de **5 000 miles (8 000 km)** (latence d'écriture) ; déblocage par le support.
- Latence d'écriture ≈ **2× le RTT** entre les deux régions les plus éloignées (+ 10 ms au P99) ; lectures à 2× RU.
- Seul niveau avec **RPO 0** en multi-région (une région d'écriture).
- Mot-clé d'énoncé : « never read stale data », « RPO of zero » → Strong + **une** région d'écriture.

### Multi-region writes
- Écrire dans la région la plus proche de chaque utilisateur ; c'est la **seule** configuration où l'**écriture** atteint **99,999 %** (lecture et écriture).
- Multi-région avec **une seule** région d'écriture : **99,999 % en lecture**, mais l'écriture reste à **99,99 %** (99,995 % avec zones).
- Conflits : **Last Write Wins** par défaut (horodatage `_ts`, ou une propriété numérique choisie en API NoSQL) ; **Custom** = procédure stockée de fusion (API NoSQL seulement, à la création du conteneur), les conflits non résolus vont dans le **conflicts feed**. En cas de suppression concurrente, la suppression gagne.
- Cohérences compatibles : Session, Consistent prefix, Eventual (Bounded staleness déconseillé).
- Coût : RU/s facturées dans chaque région ; le mirroring Fabric ne supporte pas les comptes multi-write.

### Disponibilité

| Configuration | Ce que dit la doc |
|---|---|
| Une région, sans zones | **99,99 %** en lecture et en écriture |
| Une région, avec zones (zone redundancy) | **99,995 %** en lecture et en écriture ; pas de perte de données sur panne de zone |
| Multi-région, une région d'écriture | **99,999 %** en lecture ; écriture **99,99 %** (99,995 % avec zones) |
| Multi-région, **multi-region writes** | **99,999 %** en lecture **et** en écriture |
| Failover régional | Service-managed failover décidé par Microsoft, peut prendre **une heure ou plus** ; per-partition automatic failover (PPAF) typiquement **≈ 3 min** |

Calcul de SLA composite : prendre **99,999 %** pour Cosmos DB seulement si le compte est en **multi-region writes** (ou si l'énoncé ne parle que de lectures) ; avec une seule région d'écriture, l'écriture compte pour **99,99 %**. Continuité détaillée : [Continuité des bases](../03-continuite/04-bases-de-donnees.md).

## Modes de capacité : provisionné, autoscale, serverless
### Les trois modes de capacité

| Mode | Facturation | Quand | Limites |
|---|---|---|---|
| **Provisioned manuel** | RU/s réservées à l'heure | Trafic stable et prévisible | Payé même inutilisé ; min **400 RU/s** par conteneur |
| **Autoscale** | Plus haut RU/s atteint **chaque heure**, entre **10 % et 100 % de Tmax** | Variable, imprévisible, pics prévisibles, nouvelles apps, dev/test | Tmax min **1 000 RU/s** (donc 100–1 000), par incréments de 1 000 ; rentable si Tmax est utilisé **66 % des heures ou moins** |
| **Serverless** | RU consommées + stockage | Intermittent, moyenne/pic **< 10 %**, dev/test, couplage Functions | **Une seule région** (aucune région ajoutable), **5 000 RU/s** par partition physique, conteneur démarre à 5 000 RU/s |

- **Dynamic scaling** (autoscale par région et par partition) : activé par défaut pour les comptes créés après le **25 septembre 2024**.
- Serverless : pour l'utiliser, il faut **créer un nouveau compte** serverless ; zone redundancy à définir à la création.
- Exemple de coût autoscale : Tmax = 4 000 RU/s → le compte paie au moins **400 RU/s** chaque heure, même sans trafic.

## Partitionnement et modèle de données
### Choisir la partition key
- **Forte cardinalité** (beaucoup de valeurs distinctes).
- Répartir **uniformément** RU et stockage entre partitions logiques (éviter les partitions chaudes).
- Pour un conteneur orienté lecture : une propriété **souvent utilisée en filtre** (sinon requêtes cross-partition coûteuses).
- **Synthetic key** si aucune propriété ne convient (ex. `CustomerId-OrderDate`).
- Valeur de clé **immuable** ; changer de clé = nouveau conteneur (container copy jobs).

### Limites

| Élément | Limite |
|---|---|
| Stockage d'une partition logique | **20 GB** |
| Débit d'une partition (logique et physique) | **10 000 RU/s** (hausse temporaire par ticket possible, **sans SLA**) |
| Stockage d'une partition physique | 50 GB |
| Taille d'un item | **2 MB** |
| Valeur de partition key | 2 048 octets (101 sans *large partition keys*) |
| Régions | Illimité en provisionné, **1** en serverless |

### Hierarchical partition keys
- Jusqu'à **3 niveaux** (ex. `/tenantId`, `/userId`, `/sessionId`).
- Un préfixe (ex. un gros tenant) peut **dépasser 20 GB et 10 000 RU/s**.
- API **NoSQL** seulement (pas MongoDB ni Cassandra) ; défini à la création du conteneur, non modifiable.

### Multi-tenant

| Modèle | Isolation | Quand |
|---|---|---|
| **Partition key par tenant** | Faible, densité élevée | B2C, beaucoup de petits tenants similaires ; HPK si un tenant dépasse 20 GB |
| **Compte par tenant** | Maximale (géo-réplication, PITR, **CMK** par client) | B2B, exigences contractuelles ; plus cher |
| Conteneur ou base par tenant | Intermédiaire | À éviter (« Avoid designing multi-tenant applications with a container-per-tenant or database-per-tenant approach ») |

## Analytique et sécurité
- **Cosmos DB Mirroring for Microsoft Fabric** : **GA** ; réplique sans ETL vers OneLake ; NoSQL seulement, **continuous backup** requis, pas de comptes multi-write.
- **Synapse Link for Cosmos DB** : « no longer supported for new projects. Don't use this feature. »
- Chiffrement au repos par défaut ; **CMK** possible (Key Vault) ; accès par **Microsoft Entra ID + RBAC data plane** de préférence aux clés ; **private endpoint**.
- Sauvegardes (périodiques ou continuous / PITR) : voir [Continuité des bases](../03-continuite/04-bases-de-donnees.md).

## Exemples CLI et Bicep (approfondissement)

Syntaxe utile pour un lab, hors du périmètre d'AZ-305 (l'examen ne teste pas la syntaxe).

**Compte NoSQL multi-région, multi-write, cohérence Session**

```bash
# Compte NoSQL multi-région, multi-write, cohérence Session
az cosmosdb create -g rg-cat -n cosmos-catalog --kind GlobalDocumentDB \
  --default-consistency-level Session --enable-multiple-write-locations true \
  --locations regionName=westeurope failoverPriority=0 isZoneRedundant=true \
  --locations regionName=eastus failoverPriority=1 isZoneRedundant=true
az cosmosdb sql container create -g rg-cat -a cosmos-catalog -d catalog -n products \
  --partition-key-path /productId --max-throughput 4000
```

## Tableaux de comparaison / de décision

| Exigence | Choix |
|---|---|
| Lire ses propres écritures, coût minimal | **Session** |
| Jamais de lecture périmée, RPO 0 | **Strong** + une région d'écriture |
| Écritures dans plusieurs régions | Multi-region writes + Session / Consistent prefix / Eventual |
| Ordre des mises à jour respecté, sans read-your-writes | **Consistent prefix** |
| Compteurs, likes, coût minimal | **Eventual** |
| Trafic sporadique, une région | **Serverless** |
| Trafic variable, multi-région | **Autoscale** |
| Trafic stable 24/7 | **Provisioned manuel** (+ réservation) |
| Un tenant dépasse 20 GB | **Hierarchical partition keys** |
| Analytique sans ETL | **Mirroring Fabric** |
| App MongoDB, agrégations lourdes, modèle vCore | **Azure DocumentDB** |

## Pièges d'examen
- **Strong + multi-region writes** : incompatible.
- **« Multi-région = 99,999 % en écriture »** : faux ; sans multi-region writes, l'écriture reste à 99,99 % (99,995 % avec zones).
- **Bounded staleness en multi-write** : anti-pattern, et 2× RU en lecture.
- **Eventual** quand l'énoncé exige que l'utilisateur voie ses modifications : non, Session.
- **Serverless + plusieurs régions** : impossible.
- **Autoscale = 0 € au repos** : faux, plancher de 10 % de Tmax.
- **Clé de partition à faible cardinalité** (`/country`, `/category`) : partitions chaudes et plafond de 20 GB.
- **Changer la clé de partition** d'un conteneur : impossible, il faut copier vers un nouveau conteneur.
- **Synapse Link** pour un nouveau projet : non, mirroring Fabric.
- **Cosmos DB for MongoDB vCore** : le nom actuel est **Azure DocumentDB**.
- **Conteneur par tenant** pour des milliers de tenants : déconseillé.

## Questions flash
1. Quel est le niveau de cohérence par défaut d'un compte Cosmos DB ?
<details><summary>Réponse</summary>

**Session**.
</details>

2. Quels niveaux coûtent deux fois plus de RU en lecture ?
<details><summary>Réponse</summary>

**Strong** et **Bounded staleness** (lecture au quorum local minoritaire).
</details>

3. Peut-on surcharger la cohérence par requête vers un niveau plus fort ?
<details><summary>Réponse</summary>

En standard, non : seulement plus faible. `ReadConsistencyStrategy` (preview) permet de lire plus fort.
</details>

4. RPO d'un compte mono-région, quel que soit le niveau ?
<details><summary>Réponse</summary>

**< 240 minutes**.
</details>

5. Limites d'une partition logique ?
<details><summary>Réponse</summary>

**20 GB** et **10 000 RU/s**.
</details>

6. Plage de scaling de l'autoscale et base de facturation ?
<details><summary>Réponse</summary>

De **10 % à 100 % de Tmax** ; facturé au **plus haut RU/s atteint dans l'heure**.
</details>

7. Quand le serverless est-il recommandé et quelle est sa principale limite ?
<details><summary>Réponse</summary>

Trafic intermittent, ratio moyenne/pic **< 10 %** ; limité à **une seule région**.
</details>

8. Combien de niveaux pour une hierarchical partition key et pour quelle API ?
<details><summary>Réponse</summary>

**3 niveaux**, API **NoSQL** uniquement.
</details>

9. Quel est le nouveau nom de Cosmos DB for MongoDB vCore ?
<details><summary>Réponse</summary>

**Azure DocumentDB** (with MongoDB compatibility).
</details>

10. Strong est-il possible entre l'Europe de l'Ouest et l'Australie ?
<details><summary>Réponse</summary>

Bloqué par défaut au-delà de **8 000 km** (débloquable via le support), et seulement avec une seule région d'écriture.
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels — 5 niveaux, Strong/multi-write, 8 000 km, bornes K/T, 2× RU, RPO, anti-pattern
- https://learn.microsoft.com/en-us/azure/cosmos-db/how-to-manage-consistency — Session par défaut, surcharge seulement vers plus faible, ReadConsistencyStrategy (preview)
- https://learn.microsoft.com/en-us/azure/cosmos-db/serverless — une région, 5 000 RU/s par partition, ratio < 10 %
- https://learn.microsoft.com/en-us/azure/cosmos-db/provision-throughput-autoscale — 10 %–100 % Tmax, facturation horaire, Tmax 1 000, 66 %, dynamic scaling
- https://learn.microsoft.com/en-us/azure/cosmos-db/concepts-limits — 20 GB, 10 000 RU/s, 2 MB, 400 RU/s, régions
- https://learn.microsoft.com/en-us/azure/cosmos-db/partitioning-overview — choix de la clé, synthetic key, immuabilité, 50 GB
- https://learn.microsoft.com/en-us/azure/cosmos-db/hierarchical-partition-keys — 3 niveaux, NoSQL seulement
- https://learn.microsoft.com/en-us/azure/cosmos-db/multi-tenancy-vector-search — modèles multi-tenant
- https://learn.microsoft.com/en-us/azure/documentdb/overview — Azure DocumentDB, ancien nom, SLA 99,995 %
- https://learn.microsoft.com/en-us/azure/cosmos-db/table/support — Table Storage vs Cosmos DB for Table
- https://learn.microsoft.com/en-us/azure/cosmos-db/distribute-data-globally — 99,999 % en lecture et écriture grâce aux multi-region writes, < 10 ms au P99
- https://learn.microsoft.com/en-us/azure/cosmos-db/high-availability — tableau des SLA par configuration (99,99 / 99,995 / 99,999 %)
- https://learn.microsoft.com/en-us/azure/cosmos-db/conflict-resolution-policies — Last Write Wins, Custom, conflicts feed
- https://learn.microsoft.com/en-us/azure/reliability/reliability-cosmos-db — zones, failover service-managed, per-partition failover
- https://learn.microsoft.com/en-us/azure/cosmos-db/analytics-and-business-intelligence-overview — mirroring GA, Synapse Link fermé
- https://learn.microsoft.com/en-us/fabric/mirroring/azure-cosmos-db — prérequis du mirroring
- https://learn.microsoft.com/en-us/azure/cosmos-db/nosql/vector-search — index vectoriels
- https://learn.microsoft.com/en-us/azure/cosmos-db/gremlin/overview — Gremlin, pas d'avis de retrait
- https://learn.microsoft.com/en-us/azure/cosmos-db/postgresql/introduction — Cosmos DB for PostgreSQL en voie de retrait
