# Stickers — AZ-305 Designing Microsoft Azure Infrastructure Solutions

> Un post-it par topic : ce qu'il y a à apprendre, ce qu'il ne faut pas oublier. Une minute par sticker. Le détail est dans chaque topic.

| # | Topic | Poids |
|---|---|---|
| [01](#topic-01) | Identité, gouvernance et monitoring | 25–30 % |
| [02](#topic-02) | Stockage des données | 20–25 % |
| [03](#topic-03) | Continuité d'activité | 15–20 % |
| [04](#topic-04) | Infrastructure : compute et architecture applicative | 30–35 %, domaine partagé avec 05 |
| [05](#topic-05) | Infrastructure : migrations et réseau | 30–35 %, domaine partagé avec 04 |

---

<a id="topic-01"></a>
## 01 · Identité, gouvernance et monitoring

> **Le principe** : Prouver qui se connecte, limiter ce qu'il peut faire, tout tracer, avec le service le plus simple qui respecte la contrainte de l'énoncé.

```mermaid
mindmap
  root((Identité gouvernance))
    Logs et monitoring
      Choisir la destination des logs
      Choisir le plan de table
      Limiter le nombre de workspaces
    Authentification
      Choisir Free, P1 ou P2
      Choisir PHS, PTA ou AD FS
    Identités
      Séparer B2B et External ID
      Choisir Cloud Sync ou Connect
    Autorisation
      Attribuer RBAC au scope minimal
      Choisir MI system ou user
      Activer PIM juste-à-temps
    Secrets
      Choisir Key Vault ou Managed HSM
      Activer purge protection pour CMK
    Gouvernance
      Distinguer RBAC, Policy et lock
      Choisir l'effet Policy
      Planifier reviews et access packages
```

**À ne pas oublier**
- **Auxiliary n'alerte jamais** : une alerte sur ces logs exige Analytics, ou Basic pour une simple log alert.
- Storage ou Event Hubs de destination **dans la région de la ressource** ; **5 diagnostic settings** au plus par ressource.
- **Conditional Access = P1** ; ID Protection et PIM = **P2** ; lifecycle workflows = **ID Governance** ; MFA à coût zéro → security defaults.
- PHS applique un compte AD désactivé en **~30 min** ; « immédiatement » ou horaires de connexion → **PTA**, avec PHS en secours.
- **B2C n'est plus vendu depuis le 1er mai 2025** → External ID ; **Blueprints retiré le 31/01/2027** → Deployment stacks.
- **Managed HSM ne stocke ni secrets ni certificats** ; **purge protection irréversible**, exigée pour la CMK.
- **Tags non hérités** : Policy Modify + remediation task ; **pas de management group par environnement**, les environnements sont des abonnements.

**Phrase-clé** : « RBAC = Qui, Policy = Quoi, Lock = Jamais. »

→ [Topic complet](topics/01-identite-gouvernance-monitoring.md)

---

<a id="topic-02"></a>
## 02 · Stockage des données

> **Le principe** : Choisir le stockage selon la forme des données et la façon d'y accéder, puis ajouter seulement la protection et la redondance exigées.

```mermaid
mindmap
  root((Stockage données))
    Relationnel
      Choisir VM, MI ou SQL Database
      Choisir GP, BC ou Hyperscale
      Placer serverless ou elastic pool
    Protection SQL
      Choisir TDE, Always Encrypted, masquage
      Vérifier les enclaves par service
    Cosmos DB
      Classer les 5 niveaux de cohérence
      Choisir provisionné, autoscale ou serverless
      Choisir la partition key
    Non structuré
      Choisir Blob, ADLS, Files, NetApp
      Placer le bon tier d'accès
    Protection et redondance
      Choisir soft delete, versioning, PITR
      Verrouiller le WORM réglementaire
      Choisir LRS, ZRS, GRS, GZRS
    Intégration analyse
      Orchestrer avec Data Factory SHIR
      Choisir Event Hubs ou Event Grid
      Choisir Fabric, Databricks ou Stream Analytics
```

**À ne pas oublier**
- **Serverless n'existe ni en Business Critical ni en elastic pool** : plusieurs bases intermittentes → pool provisionné.
- **DTU = ni Hybrid Benefit, ni réservation, ni serverless** ; read scale-out **jamais en General Purpose**.
- **Pas d'enclave sur Managed Instance** : égalité seulement ; LIKE → SQL Database avec enclaves **VBS**, SGX en fin de support le 31/10/2027.
- **Strong interdit en multi-region writes** ; **99,999 % en écriture** seulement avec multi-region writes ; Cosmos serverless = **une seule région**.
- **Archive interdit en ZRS, GZRS, RA-GZRS** ; Archive = **180 j** minimum facturés, réhydratation jusqu'à **15 h**.
- ADLS Gen2 avec HNS : **ni PITR, ni object replication, ni versioning**.
- WORM **unlocked** non conforme SEC 17a-4(f) : **verrouiller** ; un admin peut désactiver le soft delete, pas l'immuabilité verrouillée.

**Phrase-clé** : « Qui touche l'OS prend la VM, qui veut l'Agent prend la MI, les autres prennent SQL Database. »

→ [Topic complet](topics/02-stockage-donnees.md)

---

<a id="topic-03"></a>
## 03 · Continuité d'activité

> **Le principe** : On choisit la protection d'après la menace (zone, région ou erreur dans le temps) et d'après la perte et l'arrêt tolérés (RPO, RTO), au moindre coût.

```mermaid
mindmap
  root((Continuité))
    Objectifs
      Distinguer HA, DR et backup
      Traduire RPO et RTO en solution
      Calculer un SLA composite
    Site Recovery
      Répliquer VMs vers une autre région
      Ordonner la bascule en recovery plan
    Azure Backup
      Choisir Recovery Services ou Backup vault
      Choisir politique Standard ou Enhanced
      Verrouiller coffre immuable et MUA
    Bases de données
      Choisir failover group ou geo-replication
      Choisir PITR, LTR ou geo-restore
      Choisir Cosmos continuous ou periodic
    Non structuré
      Séparer redondance et sauvegarde
      Choisir operational ou vaulted
    HA
      Placer les VMs sur deux zones
      Activer la zone redundancy PaaS
```

**À ne pas oublier**
- **GRS ne protège pas d'une suppression** : la réplication recopie l'erreur → soft delete, versioning, Backup.
- **Active geo-replication impossible sur Managed Instance** ; plusieurs bases ou connection string inchangée → **failover group**.
- ASR : points **toutes les 5 min**, **15 j** de rétention au plus, **SLA de RTO 1 h** ; pas d'ASR pour les **confidential VMs**.
- **99,99 % = ≥ 2 VMs sur ≥ 2 zones** ; availability set 99,95 % ; une VM zonale seule n'est pas HA.
- **Geo-restore exige un stockage de backup géo-redondant** ; geo-redundant backup PostgreSQL **à la création seulement**.
- Cosmos : **periodic → continuous irréversible** ; restauration periodic par **ticket au support**.
- Failover client **non planifié** : perte depuis le **Last Sync Time** et compte repassé en **LRS**.

**Phrase-clé** : « RTO en heures → restaurer ; RTO en minutes → répliquer. »

→ [Topic complet](topics/03-continuite.md)

---

<a id="topic-04"></a>
## 04 · Infrastructure : compute et architecture applicative

> **Le principe** : Choisir le service le plus managé qui couvre la contrainte écrite dans l'énoncé, puis le tier le moins cher qui la satisfait.

```mermaid
mindmap
  root((Compute et applicatif))
    Compute et VM
      Choisir VM, AKS, Container Apps, ACI
      Choisir le tier App Service
      Arbitrer Spot, réservations et Hybrid Benefit
    Serverless et batch
      Choisir le plan Functions
      Choisir Durable Functions ou Logic Apps
      Paralléliser avec Azure Batch et Spot
    Messagerie
      Choisir Service Bus ou Storage Queue
      Distinguer Event Grid et Event Hubs
      Choisir le tier selon la limite
    API et cache
      Choisir le tier APIM
      Placer Front Door devant APIM
      Choisir Azure Managed Redis
    Configuration
      Séparer App Configuration et Key Vault
      Activer des feature flags
    Déploiement
      Protéger par deployment stacks
      Déployer sans coupure par slots
```

**À ne pas oublier**
- Fonction **HTTP coupée à 230 s** quel que soit le plan → Durable Functions ; Consumption : **10 min** au plus, pas de VNet.
- Message **> 64 Ko** → pas de Storage Queue ; **> 256 Ko** → Service Bus **Premium** ; file **> 80 Go** → Storage Queue.
- **Service Bus Basic** : ni topics, ni sessions, ni duplicate detection → **Standard** minimum.
- Event Hubs Standard plafonne à **40 TU ≈ 40 000 évts/s** et **7 jours** → Premium ou Dedicated au-delà ; Kafka **pas en Basic**.
- Multi-région ou self-hosted gateway → **APIM Premium classique**, pas Premium v2 ; **Developer sans SLA**.
- App Service : **Standard** minimum pour slots et autoscale ; **Premium v2 à v4, ≥ 2 instances** pour les zones.
- En retrait : **Azure Cache for Redis**, **Front Door classic**, **Spring Apps**, **Blueprints** → Managed Redis, Front Door Standard/Premium, Container Apps, deployment stacks.

**Phrase-clé** : « K8s complet → AKS, K8s caché → Container Apps, juste un conteneur → ACI. »

→ [Topic complet](topics/04-infra-compute-applicatif.md)

---

<a id="topic-05"></a>
## 05 · Infrastructure : migrations et réseau

> **Le principe** : Migrer avec le moins de changement qui tient l'échéance, puis choisir le bon chemin réseau : public ou privé, régional ou mondial, HTTP ou non.

```mermaid
mindmap
  root((Migration et réseau))
    CAF et Azure Migrate
      Trier Retire, Retain, Replace, Migrate
      Classer les 5 R
      Évaluer avec appliance et dépendances
    Bases
      Choisir la cible SQL
      Choisir MI link, DMS ou réplication
      Scripter logins et jobs Agent
    Fichiers
      Calculer le temps de transfert
      Choisir Storage Mover, AzCopy, Data Box
    Connectivité
      Choisir VPN, ExpressRoute ou Virtual WAN
      Résoudre le DNS des private endpoints
      Réduire la latence entre VMs
    Sécurité
      Choisir NSG, Firewall ou WAF
      Choisir private ou service endpoint
    Load balancing
      Croiser protocole et portée géographique
      Exiger Front Door Premium pour WAF
```

**À ne pas oublier**
- Retire, Retain, Replace = **dispositions de non-migration** ; les stratégies de migration sont **5**.
- Vers SQL Database : **DMS offline seulement**, online → réplication transactionnelle ; MI link : failback **seulement depuis SQL 2022/2025**.
- **1 To ≈ 22 h à 100 Mbit/s**, lien à 70–80 % ; Data Box Disk **~35 To** au plus ; Heavy retirée.
- **ExpressRoute non chiffré par défaut** → MACsec ou IPsec ; FastPath exige **Ultra Performance, ErGw3AZ ou ErGwScale ≥ 10**.
- Forwarder on-prem vers la **zone publique** `database.windows.net`, pas `privatelink` ; **une seule zone privatelink, dans le hub**.
- **Peering non transitif** ; **service endpoint injoignable depuis l'on-prem** → private endpoint.
- Nouveaux VNets, API après le **31/03/2026** : sous-réseaux **privés par défaut** → NAT Gateway pour sortir.

**Phrase-clé** : « Front Door ouvre la porte du monde, Application Gateway garde l'immeuble, Load Balancer aiguille les wagons, Traffic Manager tient l'annuaire. »

→ [Topic complet](topics/05-infra-migration-reseau.md)

---
