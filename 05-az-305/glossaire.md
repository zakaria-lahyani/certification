# Glossaire — AZ-305 Designing Microsoft Azure Infrastructure Solutions

Complète le [glossaire AZ-104](../04-az-104/glossaire.md), qui définit déjà RBAC, Policy, redondance du stockage, NSG, peering, coffres de sauvegarde, ASR, etc. Ici, seulement les termes propres à l'AZ-305. Le numéro renvoie à la [fiche topic](README.md#fiches-par-topic). Les dates de retrait et les renommages sont regroupés dans la [fiche de synthèse](fiche-synthese.md#retraits-et-renommages).

## Cadres et méthode

| Terme | Définition courte | Fiche |
|---|---|---|
| **Well-Architected Framework (WAF)** | 5 piliers : Reliability, Security, Cost Optimization, Operational Excellence, Performance Efficiency | toutes |
| **Cloud Adoption Framework (CAF)** | Méthode d'adoption : socle Strategy, Planning, Architecture (Ready), Governance, Security, Management + scénarios (Migration, Modernization…) | 01, 05 |
| **Azure landing zone** | Environnement cible gouverné : management groups Platform (Identity, Connectivity, Management, Security) et Landing zones (Corp, Online…) | 01 |
| **Azure Architecture Center** | Arbres de décision et architectures de référence de Microsoft | toutes |
| **RPO / RTO** | Perte de données maximale acceptable / durée d'interruption maximale acceptable | 03 |
| **SLA composite** | Produit des SLA des composants en série ; 1 − produit des taux d'échec pour un tier redondant | 03 |
| **Active-active / warm standby / pilot light / cold** | Niveaux de stratégie DR, du plus cher et rapide au moins cher et lent | 03 |
| **Region pair** | Couple de régions d'une même zone géographique, utilisé par GRS et les mises à jour séquentielles | 03 |
| **Rehost / Replatform / Refactor / Rearchitect / Rebuild** | Les 5 stratégies de migration, de la moins à la plus transformante ; Retire, Retain, Replace = ne pas migrer | 05 |

## Identité, gouvernance et monitoring

| Terme | Définition courte | Fiche |
|---|---|---|
| **PHS / PTA / AD FS** | Synchro du hash du mot de passe / validation par agent on-prem / fédération | 01 |
| **Entra Connect Sync / Cloud Sync** | Moteur de synchro installé on-prem / agent léger piloté depuis le cloud | 01 |
| **Seamless SSO** | Connexion transparente des postes joints au domaine (avec PHS ou PTA) | 01 |
| **Entra External ID** | Identité des clients et partenaires externes (succède à Azure AD B2C pour les nouveaux clients) | 01 |
| **Conditional Access** | Règles si/alors sur l'accès (utilisateur, appareil, lieu, risque) ; P1 | 01 |
| **Identity Protection** | Détection des connexions et utilisateurs à risque ; P2 | 01 |
| **PIM** | Privileged Identity Management : rôles éligibles, activés juste-à-temps avec approbation ; P2 ou ID Governance | 01 |
| **Access review** | Revue périodique des accès par les managers ou les propriétaires | 01 |
| **Entitlement management / access package** | Ensemble d'accès demandable, avec approbation et expiration | 01 |
| **Lifecycle workflows** | Automatisation des arrivées, mobilités et départs (ID Governance) | 01 |
| **Workload identity federation** | Accès d'une charge externe (GitHub Actions, Kubernetes) à Entra sans secret | 01 |
| **Application proxy / Private network connector** | Publication d'applis web on-prem sans VPN | 01 |
| **Entra Private Access** | Accès zero-trust à des ressources privées, tous protocoles | 01 |
| **Entra Domain Services** | Domaine managé (LDAP, Kerberos, NTLM) sans contrôleur de domaine à gérer | 01 |
| **Managed HSM** | HSM mono-locataire pour les clés seulement, FIPS 140-3 niveau 3 | 01 |
| **Purge protection** | Interdit la suppression définitive pendant la rétention du soft delete ; irréversible | 01 |
| **Table plans (Analytics / Basic / Auxiliary)** | Niveaux de coût et de fonctionnalités des tables Log Analytics | 01 |
| **Microsoft Sentinel** | SIEM cloud construit sur Log Analytics | 01 |
| **Defender for Cloud** | Posture de sécurité, conformité réglementaire (MCSB) et protection des charges | 01 |
| **Foundational CSPM / Defender CSPM** | Posture gratuite (MCSB, secure score) / payante (standards réglementaires, attack path, agentless) | 01 |
| **Easy Auth** | Authentification intégrée d'App Service et Functions, sans code | 01 |
| **Deployment stacks / Template specs** | Ensemble de ressources géré comme une unité, protégé par des deny settings / template versionné et partagé par RBAC (remplacent Blueprints, en retrait) | 01, 04 |
| **Application Insights (connection string)** | APM d'Azure Monitor ; configuration par connection string (l'ingestion par instrumentation key seule n'est plus supportée depuis le 31/03/2025) | 01 |

## Données

| Terme | Définition courte | Fiche |
|---|---|---|
| **DTU / vCore** | Modèle d'achat groupé / modèle par cœurs (Hybrid Benefit, réservations, serverless) | 02 |
| **General Purpose / Business Critical / Hyperscale** | Tiers vCore : stockage distant / 4 nœuds en SSD local, faible latence / architecture distribuée jusqu'à 128 To | 02 |
| **Serverless (SQL)** | Calcul facturé à la seconde avec auto-pause | 02 |
| **Elastic pool** | Ressources partagées entre plusieurs bases aux pics décalés | 02 |
| **Named replica** | Réplica de lecture Hyperscale indépendant (jusqu'à 30) | 02 |
| **TDE** | Chiffrement transparent au repos ; clé gérée par le service ou par le client | 02 |
| **Always Encrypted** | Chiffrement côté client : le serveur et le DBA ne voient jamais les données en clair | 02 |
| **Enclaves sécurisées (Always Encrypted)** | Calculs sur données chiffrées (LIKE, plages, tri) : enclaves VBS sur SQL Database ; **non supportées sur Managed Instance** (égalité seulement, chiffrement déterministe) | 02 |
| **Dynamic data masking / RLS** | Masquage à l'affichage / filtrage des lignes par utilisateur | 02 |
| **Ledger** | Tables avec preuve cryptographique d'inaltérabilité | 02 |
| **Consistency levels** | Strong, Bounded staleness, Session (défaut), Consistent prefix, Eventual | 02 |
| **RU (Request Unit)** | Unité de débit Cosmos DB ; provisionné, autoscale ou serverless | 02 |
| **Partition key** | Clé qui répartit les données Cosmos DB ; 20 Go max par partition logique | 02 |
| **ADLS Gen2 (HNS)** | Blob Storage avec espace de noms hiérarchique et ACL POSIX ; ni versioning, ni PITR, ni WORM par version, ni object replication | 02 |
| **Object replication** | Copie asynchrone de block blobs vers un autre compte (versioning + change feed) ; **non supportée avec HNS** | 02 |
| **Immutable storage (WORM)** | Rétention time-based ou legal hold ; seule une politique verrouillée vaut conformité | 02 |
| **Azure NetApp Files** | Stockage de fichiers NFS/SMB haute performance de niveau entreprise | 02 |
| **Microsoft Fabric** | Plateforme analytique SaaS unifiée (OneLake, Data Factory, Spark, entrepôt, temps réel) | 02 |
| **Azure Data Explorer** | Moteur d'analyse rapide de logs et de séries temporelles (KQL) | 02 |
| **Stream Analytics** | Traitement de flux en temps réel avec un langage proche de SQL | 02 |

## Continuité

| Terme | Définition courte | Fiche |
|---|---|---|
| **Failover group** | Bascule groupée de bases SQL DB ou MI vers une autre région, avec un listener stable | 03 |
| **Active geo-replication** | Réplicas lisibles d'une base SQL DB (4 max), bascule base par base | 03 |
| **PITR / LTR** | Restauration à un instant (1 à 35 j, 7 par défaut) / rétention longue (jusqu'à 10 ans) | 03 |
| **Geo-restore** | Restauration d'une base depuis une sauvegarde géo-répliquée | 03 |
| **Continuous / periodic backup (Cosmos)** | Restauration à la seconde sur 7, 30 ou 35 j / copies toutes les 4 h, restauration par ticket ; passer de periodic à continuous est **irréversible** | 03 |
| **Multi-region writes** | Écritures acceptées dans toutes les régions Cosmos DB : 99,999 % en lecture **et** en écriture (avec une seule région d'écriture, l'écriture reste à 99,99 %) | 03 |
| **Vaulted backup** | Sauvegarde copiée hors du compte source, dans un Backup vault | 03 |
| **Immutable vault / MUA** | Coffre dont les points de récupération ne peuvent pas être modifiés / autorisation multi-utilisateur des opérations critiques | 03 |
| **Recovery plan** | Ordre de bascule ASR de plusieurs VM, avec scripts et étapes manuelles (SLA de RTO d'ASR : 1 h) | 03 |

## Infrastructure

| Terme | Définition courte | Fiche |
|---|---|---|
| **AKS / Container Apps / ACI** | Kubernetes managé / conteneurs serverless avec KEDA / conteneur à la demande | 04 |
| **Flex Consumption** | Plan Functions serverless par défaut (VNet, scale rapide, 1 000 instances) ; cible de migration du Linux Consumption, qui prend fin le 30/09/2028 | 04 |
| **VMSS Flexible / Uniform** | Scale set recommandé, jusqu'à 1 000 instances, Spot et on-demand mélangés / VMs identiques : 100 par placement group, 1 000 avec `singlePlacementGroup=false` | 04 |
| **Durable Functions** | Orchestration avec état dans Azure Functions | 04 |
| **Logic Apps Consumption / Standard** | Workflow multi-locataire à l'exécution / hébergement dédié avec VNet | 04 |
| **Azure Batch** | Planification de calcul parallèle à grande échelle | 04 |
| **Service Bus** | Courtier de messages d'entreprise : files, topics, sessions, dead-letter, transactions | 04 |
| **Event Grid** | Routage d'événements discrets (push) | 04 |
| **Event Hubs** | Ingestion de flux massifs (partitions, Kafka, capture) | 04 |
| **API Management** | Passerelle d'API : politiques, quotas, versions, portail développeur | 04 |
| **Azure Managed Redis** | Cache Redis managé qui remplace Azure Cache for Redis | 04 |
| **App Configuration** | Paramètres et feature flags centralisés : labels par environnement, snapshots immuables, Key Vault references pour les secrets | 04 |
| **Azure Catalyst** (ex-Azure Migrate) | Découverte, évaluation et migration vers Azure ; nouveau nom depuis novembre 2026 (l'examen peut dire « Azure Migrate ») | 05 |
| **Azure Database Migration Service** | Migration de bases, en ligne ou hors ligne selon la cible | 05 |
| **MI link** | Réplication Always On entre SQL Server et Managed Instance | 05 |
| **Log Replay Service** | Migration vers MI par restauration continue des journaux | 05 |
| **Data Box** | Appliance physique de transfert hors ligne (120 ou 525 To) | 05 |
| **Storage Mover / File Sync** | Migration de fichiers vers Azure / synchro hybride avec cache on-prem | 05 |
| **ExpressRoute** | Connexion privée vers Microsoft ; Direct, Metro, Global Reach, FastPath | 05 |
| **Virtual WAN** | Hub réseau managé (VPN, ExpressRoute, transit) ; Basic ou Standard | 05 |
| **Front Door** | Point d'entrée HTTP(S) global avec CDN et WAF (Standard ou Premium) | 05 |
| **Application Gateway** | Répartiteur L7 régional avec WAF | 05 |
| **Traffic Manager** | Répartition globale par DNS | 05 |
| **Global load balancer** (ex-cross-region) | Global tier du Load Balancer Standard : IP anycast statique, L4, devant des Load Balancers régionaux publics | 05 |
| **Gateway Load Balancer** | Insertion transparente d'appliances réseau dans le trafic | 05 |
| **Azure Firewall (Basic / Standard / Premium)** | Pare-feu managé ; Premium : inspection TLS, IDPS | 05 |
| **DDoS Network / IP Protection** | Protection DDoS d'un VNet entier / d'IP publiques isolées | 05 |
| **Private Link service** | Exposer son propre service en privé à d'autres VNets ou clients | 05 |
| **DNS Private Resolver** | Résolution DNS hybride sans VM : inbound endpoint (cible du forwarder conditionnel on-prem pour la zone publique) et outbound endpoint | 05 |
| **App Service Environment v3 (Isolated v2)** | App Service mono-locataire déployé dans un VNet, jusqu'à 100 instances | 04 |
| **Trusted Launch / Confidential VM** | Démarrage sécurisé (Secure Boot, vTPM) / mémoire protégée contre l'hôte (SEV-SNP, TDX) | 04 |
| **Network Security Perimeter** | Périmètre logique autour de services PaaS, anti-exfiltration | 05 |
| **Azure Route Server** | Échange de routes BGP entre NVA et VNet | 05 |
| **Accelerated networking / Proximity placement group** | Réseau SR-IOV à faible latence / VM placées physiquement proches | 05 |
