# Fiche de synthèse — AZ-305 Designing Microsoft Azure Infrastructure Solutions (à relire à J-2)

> Le condensé des 5 [fiches topics](README.md#fiches-par-topic). Compétences évaluées au 17 avril 2026, toujours valables d'après le guide vérifié le 20 déc. 2026.
> Les bases de l'AZ-104 sont supposées acquises (voir sa [fiche de synthèse](../04-az-104/fiche-synthese.md)). À relire avec ta fiche d'erreurs ([suivi.md](suivi.md)).
> **Méthode** : repérer d'abord la **contrainte prioritaire** de la question, éliminer ce qui la viole, puis choisir la solution **la plus simple** qui la respecte.

## Les principes en une page

| Topic | Le principe | L'image à retenir |
|---|---|---|
| [01 — Identité, gouvernance et monitoring](topics/01-identite-gouvernance-monitoring.md) | Prouver qui se connecte, limiter ce qu'il peut faire, tout tracer, avec le service le plus simple qui respecte la contrainte de l'énoncé. | Un immeuble de bureaux : Entra ID est l'accueil qui contrôle les badges, RBAC distribue les clés des étages, Policy est le règlement de copropriété, un lock scelle une porte, Log Analytics est la vidéosurveillance qu'on rejoue et Storage les archives du sous-sol. |
| [02 — Stockage des données](topics/02-stockage-donnees.md) | Choisir le stockage selon la forme des données et la façon d'y accéder, puis ajouter seulement la protection et la redondance exigées. | Un déménagement : on choisit d'abord le contenant (armoire SQL, cartons JSON Cosmos DB, entrepôt Blob), puis l'assurance (chiffrement, WORM) et le nombre de garde-meubles (LRS → GZRS). |
| [03 — Continuité d'activité](topics/03-continuite.md) | On choisit la protection d'après la menace (zone, région ou erreur dans le temps) et d'après la perte et l'arrêt tolérés (RPO, RTO), au moindre coût. | Une maison : la HA est le groupe électrogène (le courant revient tout seul), le DR la résidence secondaire (on déménage), la sauvegarde l'album photo (on revient en arrière). |
| [04 — Compute et architecture applicative](topics/04-infra-compute-applicatif.md) | Choisir le service le plus managé qui couvre la contrainte écrite dans l'énoncé, puis le tier le moins cher qui la satisfait. | Une boîte à outils : on ne sort pas la grue (AKS, Premium, Dedicated) pour planter un clou, mais un mot précis de l'énoncé (« network policies », « multi-région », « FIFO ») réclame l'outil spécialisé. |
| [05 — Migrations et réseau](topics/05-infra-migration-reseau.md) | Migrer avec le moins de changement qui tient l'échéance, puis choisir le bon chemin réseau : public ou privé, régional ou mondial, HTTP ou non. | Un déménagement d'entreprise : on trie les cartons (garder, jeter, remplacer), on fait l'inventaire, on choisit camion ou tuyau (Data Box ou réseau), puis on pose routes, portes et gardiens du nouveau site. |

## 1. La contrainte décide

| Mot-clé | Ce qu'il oriente |
|---|---|
| *minimize costs* | Le service le moins cher qui remplit **juste** le besoin : PaaS, tier inférieur, serverless, LRS, restaurer plutôt que répliquer |
| *minimize administrative effort* | Managé ou PaaS plutôt qu'IaaS ; Container Apps plutôt qu'AKS ; SQL Database plutôt que SQL sur VM |
| *highly available*, *zero downtime* | Zones de disponibilité, géo-redondance, actif-actif, Front Door devant plusieurs régions |
| *RPO / RTO* | RTO en heures → **restaurer** (Backup) ; RTO en minutes → **répliquer** (ASR, failover groups, multi-région) |
| *data residency*, souveraineté | Région, Policy *Allowed locations*, pas de géo-réplication hors de la zone géographique |
| *least privilege* | RBAC à la portée la plus basse, **PIM**, managed identities |
| *lowest latency*, global | Front Door (L7), Cosmos DB multi-région, Business Critical ; entre VMs → PPG + accelerated networking |
| *compatibility*, *lift and shift* | SQL Managed Instance ou VM ; rehost |

## 2. Les réflexes par domaine

### Identité, gouvernance et monitoring (25–30 %)
| La question dit… | Réponse attendue |
|---|---|
| Logs interrogeables en KQL, alertes | **Log Analytics** (plan Analytics) |
| Logs de dépannage peu consultés | Plan **Basic** ; archives d'audit sans alertes → **Auxiliary** (KQL complet, payé au Go scanné) |
| Archiver des logs pour des années au moindre coût | **Storage** (ou rétention longue de Log Analytics, jusqu'à 12 ans) |
| Envoyer les logs à un SIEM tiers | **Event Hubs** |
| Plusieurs workspaces | Seulement pour **résidence**, **tenant** différent, **rétention** différente pour la même table ou **ségrégation** de propriété |
| Télémétrie applicative | Application Insights basé sur un workspace, **connection string** (plus d'instrumentation key seule) |
| Authentification hybride par défaut | **PHS** (avec Seamless SSO) ; **PTA** si l'AD on-prem doit valider à l'instant ; **AD FS** seulement si une MFA ou une authentification tierce l'impose |
| Plusieurs forêts déconnectées, synchro légère | **Cloud Sync** ; plus de 150 000 objets par domaine, règles complexes, device writeback → **Connect Sync** |
| Partenaires externes | **B2B** ; clients grand public → **Entra External ID** (B2C n'est plus vendu) |
| Une identité par ressource, supprimée avec elle | Managed identity **system-assigned** ; partagée ou créée avant la ressource → **user-assigned** |
| Pipeline CI/CD hors Azure sans secret | **Workload identity federation** |
| Droits d'admin juste-à-temps avec approbation | **PIM** (P2 ou ID Governance) |
| Revoir périodiquement qui a accès | **Access reviews** ; demander un ensemble d'accès → **entitlement management** (access packages) ; arrivées et départs → **lifecycle workflows** |
| App web on-prem publiée sans VPN | **Application proxy** (connecteur réseau privé) ; tout protocole → **Entra Private Access** |
| Applis on-prem qui ont besoin de LDAP ou Kerberos dans Azure sans DC | **Entra Domain Services** (exige PHS) |
| Clés dans un HSM mono-locataire, FIPS 140-3 niveau 3 | **Managed HSM** (clés seulement) ; HSM partagé → Key Vault **Premium** ; logiciel → **Standard** |
| Empêcher une purge définitive des secrets | **Purge protection** (irréversible ; le soft delete est déjà imposé) |
| Hiérarchie des abonnements | Management groups sur 3 à 4 niveaux, **landing zones** CAF (Platform : Identity, Connectivity, Management, Security ; Landing zones : Corp, Online…), pas de MG par environnement |
| Imposer ou corriger une configuration | **Policy** (Deny, Modify, DINE) ; qui peut agir → RBAC ; empêcher la suppression → lock |
| Déployer un environnement gouverné | **Deployment stacks** + template specs (Blueprints en retrait : voir [Retraits et renommages](#retraits-et-renommages)) |
| Conformité réglementaire | **Defender for Cloud**, tableau Regulatory compliance (MCSB par défaut) |
| Standards ISO/PCI, attack path ; JIT VM et FIM | **Defender CSPM** (Foundational = MCSB gratuit) ; JIT/FIM → **Defender for Servers Plan 2** |
| Conditional Access sans risque de verrouillage | Exclure les **break-glass**, tester en **report-only** ; connexion sans code sur App Service → **Easy Auth** |

### Stockage de données (20–25 %)
| La question dit… | Réponse attendue |
|---|---|
| Accès à l'OS ou au serveur | **SQL Server sur VM** |
| SQL Agent, requêtes cross-database, CLR, compatibilité d'instance | **SQL Managed Instance** |
| Nouvelle appli, effort minimal | **SQL Database** |
| Très grosse base (jusqu'à 128 To), réplicas de lecture nommés | **Hyperscale** (tier par défaut recommandé pour les nouvelles bases) |
| Latence de 1 à 2 ms, réplica de lecture inclus, In-Memory | **Business Critical** (≈ 2,7 × le prix de General Purpose) |
| Usage intermittent, coût minimal | **Serverless** (auto-pause ; pas en Business Critical, ni en pool, ni en DTU) |
| Beaucoup de petites bases aux pics décalés | **Elastic pool** |
| Azure Hybrid Benefit, réservations | **vCore** (pas en DTU) |
| Le DBA ne doit pas voir les données | **Always Encrypted** ; LIKE, plages, tri → **enclaves VBS sur SQL Database** (pas d'enclave sur Managed Instance : égalité seulement, chiffrement déterministe) ; masquer pour certains utilisateurs → **Dynamic data masking** ; filtrer les lignes → **RLS** |
| Clé de chiffrement gérée par le client | **TDE avec CMK** (Key Vault) |
| Preuve d'inaltérabilité des données | **Ledger** |
| Cohérence forte entre régions | Cosmos DB **Strong** (2× RU en lecture, pas avec multi-region writes) |
| L'utilisateur voit ses propres écritures | **Session** (défaut) |
| Données en ordre, sans trou | **Consistent prefix** ; débit maximal → **Eventual** |
| Retard borné et RPO maîtrisé | **Bounded staleness** |
| Charge Cosmos imprévisible et faible | **Serverless** ; variable → **autoscale** ; stable → provisionné |
| Data lake pour l'analytique | **ADLS Gen2** (HNS) — mais ni versioning, ni PITR, ni WORM par version, ni object replication |
| Rétention légale WORM (SEC 17a-4) | Politique d'immuabilité **verrouillée** (time-based) ou **legal hold** |
| Partages SMB à très haute performance, NFS d'entreprise | **Azure NetApp Files** |
| Orchestration ETL low-code | **Data Factory** (ou Data Factory dans Fabric) |
| Spark, data engineering avancé, ML | **Azure Databricks** |
| Plateforme analytique unifiée SaaS | **Microsoft Fabric** (Synapse reste supporté mais n'est plus la cible) |
| Flux en temps réel avec SQL simple | **Stream Analytics** ; séries temporelles et logs à requêter vite → **Azure Data Explorer** (ou Eventhouse dans Fabric) |

### Continuité d'activité (15–20 %)
| Besoin | Solution | RPO / RTO typiques |
|---|---|---|
| Revenir à un état antérieur, coût minimal | **Azure Backup** | RPO de 4 à 24 h, RTO en heures |
| VM qui doit redémarrer dans une autre région | **Azure Site Recovery** | RPO de quelques minutes (points toutes les 5 min), SLA de RTO de 1 h |
| Plusieurs bases SQL qui basculent ensemble, même chaîne de connexion | **Failover groups** (SQL DB et MI) | RTO < 60 s |
| Une seule base, réplicas de lecture dans d'autres régions | **Active geo-replication** (SQL DB seulement, 4 réplicas max) | RPO de quelques secondes |
| Survivre à la perte d'une zone sans perte de données | **Zone-redundant** SQL DB (pas en Basic/Standard DTU) | RPO 0, RTO < 30 s |
| Restaurer une base SQL à la minute près | **PITR** : 1 à 35 j, 7 par défaut ; au-delà → **LTR** (10 ans) | RPO 5–10 min |
| Cosmos DB, restauration fine | **Continuous backup** : 7 j gratuits, 30 ou 35 j payants ; le passage de periodic à continuous est **irréversible** | |
| Cosmos DB, disponibilité maximale en écriture | **Multi-region writes** (99,999 % en lecture et en écriture) ; avec une seule région d'écriture, l'écriture reste à 99,99 % (99,995 % avec zones) | |
| Blobs : restaurer après une suppression ou une corruption | Soft delete, versioning, PITR ; hors du compte → **vaulted backup** | |
| Lire dans la région secondaire pendant une panne | **RA-GRS / RA-GZRS** | |

- **Redondance ≠ sauvegarde** : une suppression est répliquée partout.
- Après un failover de stockage **non planifié**, le compte redevient **LRS**.
- **VMware ou physique vers Azure** : uniquement l'appliance de réplication ASR modernisée (l'expérience classique n'est plus supportée depuis mars 2026).
- **Recovery Services vault** : VM, SQL dans une VM, Azure Files, MARS, ASR. **Backup vault** : disques, blobs, ADLS, AKS, PostgreSQL.

**SLA composite** : en série, on **multiplie** ; pour un tier redondant, on prend **1 − (1 − SLA)ⁿ**.
- Front Door 99,99 % × App Service 99,95 % × SQL 99,99 % = **99,93 %**.
- Deux régions App Service : 1 − (0,0005)² ≈ 99,99998 %, puis × Front Door 99,99 % × Cosmos DB **multi-region writes** 99,999 % → **99,989 %**. Avec une seule région d'écriture, un chemin qui **écrit** prend le SLA d'écriture de Cosmos DB (99,99 %, 99,995 % avec zones), pas le 99,999 % de lecture.
- Exemple Fabrikam (topic 03) : Front Door × LB × VMs en zones (3 × 99,99 %) × SQL BC zone-redundant 99,995 % × Cosmos écriture avec zones 99,995 % ≈ **99,96 %**.
- Repères : VM seule 99,9 % · availability set 99,95 % · 2 zones ou plus 99,99 % (« 9-95-99 »).

### Infrastructure (30–35 %)
| La question dit… | Réponse attendue |
|---|---|
| Kubernetes complet, contrôle fin | **AKS** ; Kubernetes caché, microservices, scale to zero → **Container Apps** ; un seul conteneur ponctuel → **ACI** |
| Code déclenché par événement, serverless | **Functions**, plan **Flex Consumption** par défaut (Linux Consumption : fin le 30/09/2028, migrer vers Flex ; Windows Consumption non concerné) |
| Pas de démarrage à froid, VNet | Functions **Premium** |
| Workflow avec beaucoup de connecteurs | **Logic Apps** (Standard pour le VNet et l'hébergement dédié) |
| Calcul parallèle massif, HPC | **Azure Batch** (Spot, plus de low-priority) |
| Beaucoup de VMs identiques, mélange Spot et on-demand | **VMSS Flexible** (recommandé, 1 000 instances) ; Uniform pour AKS ou Service Fabric |
| Ordre FIFO, détection de doublons, transactions, dead-letter | **Service Bus** (sessions pour le FIFO) |
| File simple, énorme, bon marché | **Storage Queue** (64 Ko par message) |
| Réagir à un événement discret (blob créé, ressource modifiée) | **Event Grid** |
| Millions d'événements par seconde, télémétrie, Kafka | **Event Hubs** (2 M/s → Premium ou Dedicated) |
| Exposer des API avec quotas, versions, portail développeur | **API Management** ; multi-région ou self-hosted gateway → **Premium classique** |
| Cache de session ou de données | **Azure Managed Redis** (Azure Cache for Redis en retrait) |
| Feature flags, paramètres centralisés | **App Configuration** (labels par environnement, snapshots, feature flags) ; secrets → **Key Vault** (références depuis App Configuration) |
| Déployer et protéger un ensemble de ressources comme un tout | **Deployment stacks** (deny settings) + **template specs** ; sans interruption → slots, révisions Container Apps |
| Migration : premier inventaire et évaluation | **Azure Catalyst** (ex-Azure Migrate, l'examen peut dire « Azure Migrate ») |
| SQL Server vers SQL Database | **DMS hors ligne** (en ligne : réplication transactionnelle ou outils partenaires) |
| SQL Server vers Managed Instance, temps d'arrêt minimal | **MI link** (seule voie en ligne vers Business Critical) ou DMS en ligne ; jobs et logins à recréer |
| 80 To sur un lien de 200 Mbit/s | **Data Box** (1 To ≈ 22 h à 100 Mbit/s → ≈ 37 jours à pleine charge, ≈ 53 jours à 70 % d'utilisation) |
| Garder un serveur de fichiers on-prem avec cache | **Azure File Sync** ; vider le serveur → **Storage Mover** |
| Connexion privée avec SLA et bande passante garantie | **ExpressRoute** (pas chiffré par défaut) ; via Internet chiffré → **VPN Gateway** |
| Beaucoup de sites (plus de 100 tunnels), transit global | **Virtual WAN Standard** (Basic = VPN seul) |
| Relier deux sites on-prem via le backbone Microsoft | **ExpressRoute Global Reach** ; contourner la passerelle vers les VNets → **FastPath** |
| Latence minimale entre VMs | **Proximity placement group** (une seule zone) + **accelerated networking** sur les VMs des deux extrémités |
| HTTP(S) global, WAF, latence minimale | **Front Door** (WAF managé et Private Link vers l'origine → Premium) |
| HTTP(S) régional, WAF, routage par URL | **Application Gateway** |
| Non-HTTP global | IP fixe, bascule sans DNS → **Global load balancer** (ex-cross-region) ; routage DNS → **Traffic Manager** ; non-HTTP régional → **Load Balancer** |
| Inspection TLS sortante, IDPS | Azure Firewall **Premium** ; catégories web → Standard suffit |
| PaaS joignable seulement en privé, y compris depuis on-prem | **Private endpoint** + DNS privé |
| App Service : slots et autoscale / zones / isolation réseau | **Standard** (5 slots) / **Premium v2 à v4** (≥ 2 instances) / **Isolated v2** (ASE v3) |
| Événement Azure (blob créé) / MQTT ou pull | Event Grid **Basic** (system topic) / Event Grid **Standard** (namespace) |
| Bloquer l'exfiltration entre PaaS | **Network Security Perimeter** ; NVA en BGP → **Route Server** |
| DNS d'un private endpoint depuis on-prem | Zone `privatelink.*` dans le hub, liée aux VNets + **DNS Private Resolver** ; on-prem : forwarder conditionnel pour la **zone publique** (`database.windows.net`, pas `privatelink.…`) qui pointe vers l'**inbound endpoint** du resolver |
| Protection DDoS de toutes les IP d'un VNet | **DDoS Network Protection** ; quelques IP → **IP Protection** (sans Rapid Response ni protection des coûts) |

## Carte des chiffres

> Tous les « Chiffres à connaître » des 5 topics, sans doublon, triés par thème. Les dates de retrait sont dans la table [Retraits et renommages](#retraits-et-renommages).

| Chiffre | Ce que c'est | Topic |
|---|---|---|
| **SLA et latence** | | |
| 43 min / 22 min / 4,3 min / 26 s | Indisponibilité mensuelle à 99,9 / 99,95 / 99,99 / 99,999 % (`(1 − SLA) × 43 200 min`) | 03 |
| 99,9 / 99,95 / 99,99 % | VM seule Premium / availability set / ≥ 2 VMs sur ≥ 2 zones (« 9-95-99 ») | 03 |
| 99,99 / 99,995 / 99,999 % | Cosmos DB : 1 région / + zones / multi-région en lecture ; l'écriture n'atteint 99,999 % qu'en multi-region writes | 02, 03 |
| 2 instances | Minimum d'un App Service plan zone-redundant | 03 |
| < ~2 ms | Latence aller-retour visée entre zones d'une région | 05 |
| 85 ms / 17 ms | P50 aller-retour West Europe → East US / → North Europe | 05 |
| **Logs et monitoring** | | |
| 90 jours | Rétention gratuite de l'activity log | 01 |
| 7 j / 30 j | Rétention des logs Entra ID dans le portail : Free / P1-P2 | 01 |
| 93 jours | Rétention des métriques plateforme | 01 |
| 5 | Diagnostic settings par ressource (une destination de chaque type par setting) | 01 |
| 30 j / 90 j | Rétention interactive incluse d'une table Analytics : sans / avec Sentinel ou App Insights | 01 |
| 2 ans / 12 ans | Rétention interactive maximale / rétention totale d'une table | 01 |
| 100 Go/j | Seuil des commitment tiers et du dedicated cluster | 01 |
| 100 | Workspaces au plus par requête inter-workspaces | 01 |
| 5 | Action groups au plus par règle d'alerte | 01 |
| 500 Mo | Ingestion gratuite par machine et par jour avec Defender for Servers P2, mutualisée | 01 |
| 30 jours | Essai de Defender for Servers, non prolongeable | 01 |
| **Identité et autorisation** | | |
| 240 | Policies Conditional Access par tenant, tous états confondus | 01 |
| 3 | Agents PTA recommandés (sortants, hors DMZ) | 01 |
| ~30 min | Délai de PHS pour appliquer un compte désactivé dans AD (d'où PTA pour « immédiatement ») | 01 |
| ≥ 2 + ≥ 2 | Serveurs AD FS + Web Application Proxy minimum | 01 |
| 150 000 | Objets par domaine AD au-delà desquels Cloud Sync ne suffit plus | 01 |
| 50 000 / 250 000 | Membres par groupe : Cloud Sync / Connect Sync | 01 |
| 5 000 / 500 | Attributions de rôle par abonnement / par management group | 01 |
| 5 000 | Custom roles par tenant | 01 |
| 3 | Owners au plus recommandés par abonnement | 01 |
| 1 à 24 h | Durée maximale d'activation d'un rôle PIM | 01 |
| ~24 h | Cache des jetons d'une managed identity (changement de groupe lent) | 01 |
| 5 | Trusts sortants à sens unique de Domain Services (SKU Enterprise minimum) | 01 |
| **Gouvernance et secrets** | | |
| 6 / 10 000 | Niveaux de management groups sous la racine / MG par tenant | 01 |
| 3–4 | Niveaux de MG recommandés par le CAF | 01 |
| 7 à 90 j | Rétention soft delete de Key Vault (90 par défaut, fixée à la création) | 01 |
| 2026-02-01 | Version d'API à partir de laquelle RBAC est le modèle par défaut des coffres | 01 |
| **Azure SQL** | | |
| 4 To / 128 To | Taille max SQL Database GP-BC / Hyperscale | 02 |
| 16 To / 32 To | Taille max MI GP-BC / Next-gen GP | 02 |
| 256 To | Stockage max d'une instance SQL sur VM | 02 |
| 100 / 500 | Bases max par MI GP-BC / Next-gen GP | 02 |
| 2–128 / 2–192 | vCores GP-BC / Hyperscale | 02 |
| 5–10 ms / 1–2 ms | Latence IO General Purpose / Business Critical | 02 |
| 4 nœuds, ≈ 2,7× | Business Critical : 1 primaire + 3 secondaires, prix vs GP | 02 |
| 0–4 / 30 | Réplicas HA / named replicas Hyperscale | 02 |
| 45 jours | Délai pour revenir d'Hyperscale vers GP | 02 |
| 15 min / 60 min | Auto-pause serverless minimale GP / Hyperscale (défaut 60 min, max 7 jours ; Hyperscale en preview) | 02 |
| 1,5× | Prix d'un eDTU de pool vs DTU single (vCore : même prix) | 02 |
| 10 min | Délai max avant qu'une base devienne inaccessible après révocation de la CMK TDE | 02 |
| 1–35 j, 7 par défaut | PITR Azure SQL Database (Basic : 1–7 j) | 02, 03 |
| 5–10 min | Sauvegardes de log Azure SQL (RPO du PITR) | 03 |
| 10 ans | LTR SQL, LTR PostgreSQL via Azure Backup, vaulted blob et ADLS | 02, 03 |
| < 30 s, RPO 0 | SQL zone-redundant en panne de zone | 03 |
| 4 | Géo-secondaires lisibles (active geo-replication, SQL DB) | 02, 03 |
| 5 s / 30 s | RPO / RTO garantis BC + active geo-replication | 02 |
| < 60 s | RTO failover group / active geo-replication | 03 |
| 30 s | TTL DNS des listeners de failover group | 03 |
| ≥ 1 h | Grace period de la politique Microsoft-managed (toujours préférer customer-managed) | 03 |
| 7–35 j ; 1 h | PITR PostgreSQL flexible ; RPO du geo-redundant backup | 03 |
| **Cosmos DB** | | |
| 2× RU | Lecture en Strong et Bounded staleness (« ils lisent à deux ») | 02 |
| 8 000 km | Distance au-delà de laquelle Strong est bloqué par défaut | 02 |
| 100 000 écritures / 300 s | Bornes min de Bounded staleness en multi-région (mono-région : 10 / 5 s) | 02, 03 |
| < 15 min / < 240 min | RPO Cosmos multi-région hors Strong (Session, Consistent prefix, Eventual) / mono-région | 02, 03 |
| 20 Go, 10 000 RU/s, 2 Mo | Partition logique (stockage, débit), taille d'item | 02 |
| 3 niveaux | Hierarchical partition keys (API NoSQL) | 02 |
| 10 %–100 % | Plage de l'autoscale | 02 |
| < 10 % | Ratio moyenne/pic qui justifie le serverless | 02 |
| < 10 ms | Latence P99 en lecture et en écriture | 02 |
| 7 / 30 / 35 j | Tiers du continuous backup (7 j sans coût de stockage) | 03 |
| 4 h, 2 copies | Periodic backup par défaut | 03 |
| ~3 min | Bascule PPAF | 03 |
| **Stockage non structuré** | | |
| 30 / 90 / 180 j | Durée min facturée Cool / Cold / Archive | 02 |
| 15 h / < 1 h | Réhydratation Archive standard / haute priorité (< 10 Go) | 02 |
| 10 GiB/h | Débit max de réhydratation haute priorité par compte | 02 |
| 11 / 12 / 16 neuf | Durabilité LRS / ZRS / géo | 02 |
| ≤ 15 min | RPO garanti par Geo priority replication (block blobs) | 02 |
| 99 % en 15 min | Priority replication de l'object replication (même continent) | 02 |
| 1–365 j | Rétention du blob soft delete (7 j min recommandés) | 02 |
| 1–146 000 j | Time-based retention WORM ; 7 ans = 2 557 j | 02 |
| 5 | Prolongations max d'une politique locked au niveau conteneur | 02 |
| < 1 000 | Versions par blob recommandées au plus | 02 |
| 360 j / 10 ans | Azure Backup for blobs operational / vaulted | 02, 03 |
| 256 TiB | Partage Azure Files en provisioned v2 | 02 |
| 16 / 64 / 128 MiB/s par TiB | Azure NetApp Files Standard / Premium / Ultra | 02 |
| **Sauvegarde et reprise** | | |
| 5 min | Points crash-consistent ASR (non modifiable) | 03 |
| 1 h | SLA de RTO d'ASR ; fréquence app-consistent minimale | 03 |
| 1 j / 15 j | Rétention des points ASR par défaut / maximum (ASR n'est pas une archive) | 03 |
| 100 | Instances protégées par recovery plan | 03 |
| 4, 6, 8, 12, 24 h | Fréquences de la politique Enhanced (RPO minimal 4 h ; Standard = 1 par jour) | 03 |
| 1–5 j / 1–30 j | Instant restore Standard / Enhanced | 03 |
| 14 j → 180 j | Soft delete Azure Backup : gratuit / maximum (impossible à désactiver) | 03 |
| 99 ans | Rétention maximale d'une sauvegarde de VM | 03 |
| 15 min | Logs SQL Server dans une VM (Azure Backup) | 03 |
| 3 par jour | Sauvegardes MARS | 03 |
| **Compute** | | |
| 3 à 16 | Hôtes Azure VMware Solution par cluster (minimum 3) | 04 |
| 6 | Nœuds minimum d'un AKS de production (3 système + 3 utilisateur) et d'ARO (3 maîtres + 3 workers) | 04 |
| 3 / 10 / 30 / 100 | Instances max App Service : Basic / Standard / Premium v3-v4 / Isolated v2 | 04 |
| 5 / 20 | Slots App Service : Standard / Premium et Isolated (Basic : aucun) | 04 |
| 1 000 / 100 / 1 000 | VMSS : Flexible 1 000 instances ; Uniform 100 par placement group, 1 000 avec `singlePlacementGroup=false` (600 avec image custom) | 04 |
| 30 s | Préavis d'éviction d'une Spot VM (Scheduled Events) | 04 |
| 35 jours | Fenêtre de Maintenance Control d'un Dedicated Host | 04 |
| **Serverless** | | |
| 1 000 | Instances max Functions Flex Consumption (par groupe de fonctions) | 04 |
| 512 Mo / 2 Go / 4 Go | Tailles d'instance Flex Consumption | 04 |
| 5 / 10 min | Timeout Consumption par défaut / maximum (autres plans : 30 min / illimité) | 04 |
| 230 s | Réponse maximale d'une fonction HTTP, tous plans | 04 |
| 1 400+ | Connecteurs Logic Apps | 04 |
| **Messagerie et événements** | | |
| 64 Ko | Message Storage Queue (48 Ko en Base64) | 04 |
| 7 jours | TTL par défaut d'un message Storage Queue (infini possible) | 04 |
| 256 Ko / 100 Mo | Message Service Bus Standard / Premium (1 Mo par défaut en Premium) | 04 |
| 80 Go | Taille max d'une file Service Bus (au-delà → Storage Queue) | 04 |
| 1 / 7 / 90 jours | Rétention Event Hubs Basic / Standard / Premium-Dedicated | 02, 04 |
| 1 Mo/s ou 1 000 évts/s | Entrée d'une throughput unit Event Hubs | 04 |
| 40 TU | Plafond Event Hubs Standard ≈ 40 000 événements/s | 04 |
| 20 Mo | Taille d'événement Event Hubs Dedicated (1 Mo en Standard/Premium) | 04 |
| 5 Mo/s / 1 jour | Débit et rétention Event Grid Basic (Standard : 40 Mo/s, 7 jours) | 04 |
| **API, configuration, déploiement** | | |
| 12 / 30 | Unités max APIM : par région en Premium classique / Premium v2 | 04 |
| 10 Mo à 5 Go | Cache intégré APIM, du Developer au Premium (aucun en Consumption) | 04 |
| 10 Ko | Taille max d'un key-value App Configuration | 04 |
| 24 h | Délai de reprise d'un secret par une Key Vault reference sans version | 04 |
| 5 | Principals exclus au maximum des deny settings d'un deployment stack (utiliser des groupes) | 04 |
| **Migration** | | |
| 6 domaines, 8 scénarios | Fondation CAF (Strategy → Planning → Ready, puis Govern, Secure, Manage) et scénarios (dont Migration) | 05 |
| 4 dispositions, 5 stratégies | Retire/Retain/Replace/Migrate, puis Rehost, Replatform, Refactor, Rearchitect, Rebuild | 05 |
| 5 piliers | Well-Architected Framework : fiabilité, sécurité, coût, exploitation, performance | 05 |
| 10 000 serveurs, 10 vCenter | Limite d'une appliance VMware | 05 |
| 5 min | Relevé des connexions TCP (dépendances agentless) | 05 |
| SQL 2016 SP3 | Version minimale pour MI link (failback seulement 2022/2025) | 05 |
| 30 jours, SQL 2008 | Durée max d'un job LRS, source minimale LRS | 05 |
| 1 To ≈ 22 h | Transfert à 100 Mbit/s (≈ 2,2 h à 1 Gbit/s) : « un To, un jour » | 05 |
| 70–80 % | Taux d'utilisation réaliste d'un lien partagé | 05 |
| 120 / 525 To | Data Box next-gen (import et export), au-delà de 40 To | 05 |
| ~35 To | Data Box Disk : 5 disques de 8 To, import seulement | 05 |
| **Réseau** | | |
| 31/03/2026 | Version d'API après laquelle les nouveaux VNets ont des sous-réseaux privés | 05 |
| 10 Gbit/s | Débit VPN agrégé max (VpnGw5AZ) | 05 |
| 100 tunnels | Au-delà : Virtual WAN | 05 |
| 50 Mbit/s → 10 Gbit/s | Circuits ExpressRoute via fournisseur (Direct : 10/100/400 Gbit/s) | 05 |
| 4 000 → 10 000 | Routes private peering avec le Premium add-on | 05 |
| ErGw3AZ / ErGwScale ≥ 10 | Gateways ER compatibles FastPath (ou Ultra Performance) | 05 |
| 250 Mbit/s / 30 / 100 Gbit/s | Azure Firewall Basic / Standard / Premium | 05 |
| 16 pairs BGP | Azure Route Server | 05 |

## Retraits et renommages

> Table unique pour tous les fichiers de cette certification. À la date de l'examen (15 oct. 2027), tout ce qui est daté avant est déjà retiré ; dans une réponse « nouveau design », un service en retrait est toujours faux.

| Date | Service | Remplaçant ou action | Topic |
|---|---|---|---|
| Août 2024 | Agent Log Analytics (MMA) retiré | Azure Monitor Agent + DCR | 01 |
| 31/03/2025 | Fin du support de l'ingestion Application Insights par instrumentation key seule | Connection string | 01 |
| 01/05/2025 | Azure AD B2C n'est plus vendu aux nouveaux clients | Entra External ID (tenant externe) | 01 |
| 16/07/2025 | Data Migration Assistant (DMA) retiré | Assessment Azure SQL d'Azure Catalyst (ex-Azure Migrate) ou SQL Server enabled by Azure Arc | 05 |
| 30/09/2025 | VM low-priority de Batch retirées | VM Spot | 04 |
| 30/09/2025 | IP publiques et Load Balancer Basic retirés | SKU Standard | 05 |
| 07/10/2025 | Synapse Data Explorer retiré | Eventhouse (Fabric) | 02 |
| 28/02/2026 | Azure Data Studio et extension SQL Migration retirés | DMS (Azure portal) | 05 |
| 15/03/2026 | DMS (classic) pour SQL Server retiré | DMS (Azure portal), MI link, LRS | 05 |
| Mars 2026 | Expérience classic d'ASR (configuration server) retirée | Appliance de réplication modernisée | 03 |
| 01/04/2026 | Création bloquée d'Azure Cache for Redis (Enterprise ; Basic/Standard/Premium pour les nouveaux clients) | Azure Managed Redis | 04 |
| 28/04/2026 | Application Gateway v1 retirée | Application Gateway v2 | 05 |
| Novembre 2026 | **Azure Migrate renommé Azure Catalyst** (mêmes fonctions ; l'examen peut dire « Azure Migrate ») | — | 03, 05 |
| — | **Cross-region Load Balancer renommé Global load balancer** (Global tier du Load Balancer Standard) | — | 03, 05 |
| — | Data Box Heavy retirée | Data Box next-gen 525 To | 05 |
| 31/01/2027 | Azure Blueprints retiré | Deployment stacks + template specs | 01, 04 |
| 22/02/2027 | Azure Deployment Environments retiré | Voir la fiche [Déploiement](topics/04-infra-compute-applicatif/08-deploiement.md) | 04 |
| 31/03/2027 | Fin du support de Sentinel dans le portail Azure | Portail Defender | 01 |
| 31/03/2027 | Azure Cache for Redis Enterprise retiré | Azure Managed Redis | 04 |
| 31/03/2027 | Front Door (classic) retiré | Front Door Standard/Premium | 04, 05 |
| 30/09/2027 | Azure CDN Standard from Microsoft (classic) retiré | Front Door Standard/Premium | 04, 05 |
| 30/09/2027 | NSG flow logs retirés | VNet flow logs | 01 |
| 30/09/2027 | SQL Data Sync retiré | Réplication transactionnelle, ADF, Fabric mirroring | 02 |
| 31/10/2027 | Fin du support des enclaves Intel SGX (DC-series) | Enclaves VBS | 02 |
| 31/03/2028 | Azure Spring Apps retiré | Container Apps | 04 |
| 31/03/2028 | Fin de la sauvegarde des bases liées App Service | — | 03 |
| 31/03/2028 | Fin du support du provider Netherite (Durable Functions) | Durable Task Scheduler | 04 |
| 31/07/2028 | Fin du support de Dedicated HSM | Cloud HSM | 01 |
| 30/09/2028 | Azure Cache for Redis Basic/Standard/Premium retiré | Azure Managed Redis | 04 |
| 30/09/2028 | Fin du plan Functions **Linux Consumption** (Windows Consumption non concerné) | Flex Consumption | 04 |

## Les pièges qui reviennent
- **SQL Database pour une appli qui utilise SQL Agent** ou des requêtes cross-database : non, Managed Instance.
- **Always Encrypted avec LIKE sur Managed Instance** : impossible, pas d'enclave sur MI ; égalité seulement (déterministe) ou SQL Database avec enclaves VBS.
- **Serverless en Business Critical** ou dans un elastic pool : impossible.
- **Strong consistency avec multi-region writes** : incompatible.
- **99,999 % en écriture pour un Cosmos DB multi-région à une seule région d'écriture** : non, il faut les multi-region writes.
- **Cosmos DB : revenir de continuous à periodic** : impossible, le passage est irréversible.
- **ZRS + Archive** : impossible ; **ADLS Gen2 (HNS) + PITR, WORM par version ou object replication** : impossible.
- **Géo-redondance comme sauvegarde** : non, une suppression est répliquée.
- **Active geo-replication pour une Managed Instance** : non, failover groups.
- **Azure Backup pour un RTO de quelques minutes** : non, il faut répliquer.
- **Traffic Manager pour du WAF** : non, Traffic Manager ne fait que du DNS ; WAF → Front Door ou Application Gateway.
- **Load Balancer pour router par URL** : non, c'est de la couche 4.
- **Front Door pour du TCP/UDP** : non, Global load balancer ou Traffic Manager.
- **Forwarder conditionnel vers `privatelink.…`** : non, il vise la zone publique et pointe vers l'inbound endpoint du DNS Private Resolver.
- **ExpressRoute « chiffré »** : pas par défaut (MACsec sur Direct, ou VPN par-dessus).
- **Service endpoint pour un accès depuis on-prem** : non, private endpoint.
- **Copier 80 To par le réseau sur un lien lent** : faire le calcul, puis Data Box.
- **Firewall Premium pour filtrer par catégories web** : Standard suffit.
- **Proximity placement group pour la haute disponibilité** : non, il rapproche les VMs (une zone) ; résilience → plusieurs zones.
- **Services en retrait dans un nouveau design** (Azure Cache for Redis, Blueprints, Deployment Environments, Front Door classic, CDN classic, Linux Consumption, DMS classic) : voir [Retraits et renommages](#retraits-et-renommages).

## Le jour J
- Pour chaque question, **nommer la contrainte** avant de lire les réponses.
- Études de cas : lire les **exigences** business et techniques, puis les questions ; pas de retour après validation.
- Entre deux réponses valides, prendre celle qui demande **le moins d'effort** ou **le moins de coût**, selon ce que la question demande.
- Microsoft Learn est disponible, mais seulement pour vérifier un chiffre ou une capacité de tier.
